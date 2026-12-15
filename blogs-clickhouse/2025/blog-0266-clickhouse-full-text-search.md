# 深入 ClickHouse 全文搜索：快、原生、列式

> 原文标题：Inside ClickHouse full-text search: fast, native, and columnar
> 原文链接：https://clickhouse.com/blog/clickhouse-full-text-search
> 发布日期：2025-08-14
> 原文作者：Jimmy Aguilar, Elmi Ahmadov, and Robert Schulze

---

## 核心要点

- ClickHouse 把全文搜索（FTS）从基于 Bloom filter 的近似实现换成了**原生倒排索引（text index）**，字典用 **FST**、posting list 用 **Roaring bitmap**，解决了旧方案难调参、有假阳性、表达式支持窄三个问题。
- 索引在磁盘上由 **5 个文件**组成（ID、metadata、bloom filter、dictionary、posting list），按 part 构建、随 merge 重建；内部再切成 **segment**，segment 按字典大小而非行数切分，避免大表建索引 OOM。
- 存储体积优化：posting list 改用 **PFOR + Delta** 编码，体积最多降低 **30%**；FST 落盘时做 **Zstd** 压缩，再省平均 **10%**。
- 默认索引粒度从 **1 提到 64**，在典型与边缘负载上都给出更好的性能/内存平衡。
- 新增 `searchAny` / `searchAll` 两个函数，用索引自己的 tokenizer 处理查询词，去掉了 `hasToken` 需要在词两侧有非字母数字分隔符的限制。
- 最关键的优化是**行级直接过滤**：不再读文本列，仅用索引里的行号就把结果算出来。Hacker News 数据集（约 2700 万行）上高频词查询从 1.6–2.2 秒降到 0.43–0.6 秒（冷）或 0.026–0.06 秒（热），官方称高频词场景可省掉 **90%+** 查询时间。

## 导读

全文搜索看起来只是「把文档拆成词、记住每个词出现在哪一行」，但要在列式存储里做到毫秒级，真正的难点在数据结构选型和 I/O 路径。这篇文章先解释倒排索引为什么比 Bloom filter 更可靠，再逐层拆开 ClickHouse 的新实现：用 FST 压缩字典、用 Roaring bitmap 压缩行号集合、用 bloom filter 做查找前的预过滤，最后讲一个把性能再上一个台阶的改动——既然索引里已经有精确的行号，为什么还要回头读一遍文本列。读完你能判断自己的表该不该加文本索引、该选哪种 tokenizer，以及为什么 `searchAny` 比 `hasToken` 更不容易踩坑。

---

> **Note**
>
> 本文描述的实现在 2026 年 3 月已被全新的全文搜索实现取代，新实现已 **GA 并可用于生产**，详见 [全文搜索 GA 公告](https://clickhouse.com/blog/full-text-search-ga-release)。

## 从旧实现到光速：ClickHouse 全文搜索的演进

全文搜索（FTS）对 ClickHouse 来说并不新鲜，但直到现在它跑在一套较旧的实现上，在性能和灵活性上都有局限。我们回到设计起点、从头重写了它，让搜索更快、更省空间，并且与 ClickHouse 的列式设计深度集成。

> 你可以通过[这个链接](https://clickhouse.com/cloud/inverted-index-waitlist)注册重写版全文搜索的 private preview。

这是一次**深入内部的导览**，会展示核心数据结构——倒排索引、有限状态转换器（finite state transducer）、posting list——以及查询流水线是如何被重新设计以削减 I/O、加速搜索的。

如果你曾经需要：

* 直接在 ClickHouse 里做类似搜索的分析，
* 避免额外维护一个搜索引擎，或者
* 理解现代文本索引在列式存储里是怎么工作的，

……那么你在这里既能拿到**为什么**，也能拿到**怎么做**，并且有真实示例和可度量的性能收益做支撑。

我们先从新索引如何存储与组织文本看起，这是后面一切的基础。

## 是什么让全文搜索变快？

设想你在 ClickHouse 里存产品评论、日志消息或用户留言。每一行包含一篇自然语言文档，也就是人或机器按照自然语言语法写出的文本（不是随机 ID，也不是哈希值）。

因为 ClickHouse 是**列式数据库**，这些文档会一条接一条地存在一个 [String](https://clickhouse.com/docs/en/sql-reference/data-types/string/) 类型的列里。每行一篇文档，之后可以再对它做搜索。

为了能搜索内容，我们把每篇文档切分成一系列 **token**，通常就是词。例如句子：

`All cats like mice`

……会被分词成：

`[All, cats, like, mice]`

默认 tokenizer 按空格或标点切分字符串。更高级的 tokenizer 能把日志消息拆成它的各个组成部分，比如时间戳、严重级别和消息体，甚至能提取 **n-gram** 来做模糊搜索。

**全文搜索**随后检索包含特定 token 的文档。例如要找出提到 `cat` 的行，我们可能会跑：

```sql
SELECT [...] FROM [...] WHERE documents LIKE '% cat %'
```

（注意这里两侧的空格——没有它们，可能意外匹配到 “edu**cat**e” 或 “multipli**cat**ion”。）

全文搜索可以用两种方式实现：

* **全表扫描** —— 扫描每一行（慢）
* **倒排索引** —— 把每个 token 映射到包含它的行（快）

倒排索引让在超大数据集上做毫秒级搜索成为可能，而这正是 ClickHouse 现在原生支持的东西，并且在设计时就考虑了规模与性能。

在深入细节之前，先解开「倒排索引」这个名字：这个简单的想法把通常的「文档 → 词项」映射翻了个面，但如果你没接触过搜索引擎，它可能会显得反直觉。

### 为什么叫倒排索引？

当你从头到尾读过多篇文档，你可以在心里记住每篇文档包含哪些（唯一的）词项。这种 `文档 → 词项` 的映射有时被称为正排索引（forward index）。

**倒排索引**把它翻过来：它存的是**词项 → 文档的映射**。给定一个词项，你就能找到所有包含它的文档。

就像书的索引页：你不是逐页翻找某个词，而是查这个词，看它出现在哪些页。正是这种反向查找让搜索引擎变快，而它现在内建在 ClickHouse 里。

既然知道了倒排索引是什么，就值得看看 ClickHouse 是从哪里出发的。ClickHouse 一直有加速文本查找的手段，但那些都是近似方案。要理解为什么需要真正的倒排索引，我们得追溯从早期基于 Bloom filter 的方案到新设计的演变。

## 从 Bloom filter 到真正的索引

在引入原生文本索引之前，ClickHouse 已经能借助 `bloom_filter`、`tokenbf_v1` 和 `ngrambf_v1` 索引做全文搜索。它们基于 Bloom filter，一种用来判断被索引的文档是否包含某个值的概率性数据结构。

与倒排索引相比，Bloom filter 有几个关键局限：

* **难调参：** 使用 Bloom filter 需要手动调字节大小、哈希函数数量，并理解它们如何影响假阳性率。这往往需要很深的专业经验。
* **假阳性：** Bloom filter 可能回答某个值*可能*存在，即使它其实不存在。这意味着必须额外扫描一些行，降低搜索效率。
* **功能有限：** Bloom filter 索引只支持 `WHERE` 子句中很小一部分表达式，而倒排索引原则上要通用得多。

倒排索引解决了上述全部三个问题，这就是为什么它如今成为 ClickHouse 全文搜索的底座。

## 新文本索引如何工作

要理解新引擎如何做到既快又准，先得看索引在磁盘上如何组织，以及查询如何与它的各个积木块交互。

### 索引结构：字典 + posting list

ClickHouse 的全文搜索由一个**原生倒排索引**驱动，也叫 *text index*。概念上，这个索引由两个关键部件组成：

1. **一个字典**，存放所有文档中出现过的唯一 token。
2. **Posting list**，记录包含每个 token 的文档行号。

它的工作方式如下：

* 当你搜索一个 token，ClickHouse 在字典里查它。
* 如果找到了，字典返回对应 posting list 的位置。
* **Posting list** 就是一串行号——也就是包含该 token 的文档。

    举例：

* token `wind` 可能出现在文档 12、15、99、100 和 141 里。
* token `winter` 可能出现在文档 12、514、678 和 2583 里。

这种索引设计让 token 查找又快又省——即便在极大规模下也是如此。

下面是这个结构的简化示意：

![Full-text search 16.png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_16_77b912e274.png)

在底层，ClickHouse 用更高级的数据结构来存储和压缩字典与 posting list，下面继续探讨。

{{< figure src="/images/posts/clickhouse/blog-0266-clickhouse-full-text-search/01-flow.svg" caption="一次 token 查找的路径：先在 FST 字典里定位，累加路径输出得到 posting list 的字节偏移，再读出由 Roaring bitmap 编码的行号集合。" >}}

### FST：空间高效的字典

要快速找到一个 token，我们需要一个高效的字典结构。

最基础的做法是一份排好序的（token → posting list）对列表，这样可以做快速二分查找。若假设文档由自然语言写成，这里还能利用另一个有用的优化机会：**前缀共享**。

例如，很多 token 共享相同前缀：

* “**win**d”、“**win**ter”
* “**click**”、“**click**house”

普通列表不会利用这一点，而**有限状态转换器（Finite State Transducer，FST）**会。

#### **什么是 FST？**

FST 是一个紧凑的自动机——本质上是一张字符图——以高度压缩的方式编码字典。它最初是为跨语言字符串转换而设计的，但也非常适合文本索引。[Lucene](https://burntsushi.net/transducers/) 和 ClickHouse 这类系统都用 FST 来表示有序字典。

FST 不把每个 token 存成一个字符串，而是：

* 只表示一次共享的前缀和后缀
* 把每个 token 编码成图里的一条路径
* 当路径走到某个终态（accepting state）时*输出*一个值（例如某个 posting list 的地址）

这让字典极其紧凑，尤其在 token 共享大量公共部分时。

#### **把 token 映射到 posting list**

FST 本身不存 posting list，只存怎么找到它们。为此我们给每个 token 关联一个 **posting list 偏移量**：它在另一个文件里的起始字节位置。

要取某个 token 的偏移量，我们从起始状态沿 FST 走到终态。每条转移可能输出一个整数，把它们全部加起来就得到最终偏移量。听起来有点魔法，但这正是标准 FST 构造算法的工作方式（[参考](https://link.springer.com/chapter/10.1007/3-540-44674-5_18)）。

#### **示例**

假设我们有三个 token：

`ClickBench`、`ClickHouse`、`JSONBench`

我们为下面这个小字典构建 FST，看看它在视觉上长什么样。

![Full-text search 17.png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_17_84233af09d.png)

FST 把 token 编码成字符之间的转移。像 “Click” 这样的共享前缀复用同一条路径。在每个 token 结尾，FST 输出它对应的偏移量（10、20、30）：

![Full-text search 18.png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_18_4c25ecaaec.png)

所以 FST 承担两个角色：

* 让我们**快速判断**某个 token 是否存在。
* 让我们**算出**该 token 的 posting list 的字节偏移。

两者合起来，使 ClickHouse 能以紧凑且可搜索的方式存放庞大的 token 字典。

### Roaring bitmap：快速集合运算

每个 **posting list** 存放包含某个 token 的文档行号。

我们希望这些行号既能：

* **紧凑** —— 省空间。
* **高效** —— 能快速算出 posting list 之间的交集与并集。

当查询涉及**多个 token** 并用逻辑运算符组合时，posting list 的交并与并集就很重要，例如：

```sql
LIKE '% cat %' AND LIKE '% dog %'
```

#### 为什么压缩很重要

压缩 posting list 的传统做法是组合使用：

* **Delta 编码** —— 计算相邻值的差值。
* **Golomb-Rice 编码** —— 高效压缩这些差值。

这套方案对典型的自然语言文档（少数高频词 + 大量低频词）压缩效果极好。但它是**逐比特**处理的，对依赖流水线和 SIMD 指令的现代 CPU 并不理想。

#### 登场：roaring bitmap

为了保持速度，ClickHouse 使用 [Roaring bitmap](https://roaringbitmap.org/)，一种现代、高性能的大整数集合存储格式。

思路很简单：

* 把 posting list 想成一个**位图**，例如 `[3, 5, 8]` → `000101001`
* 把位图切成 65,536 个值（2¹⁶）一块的**块（chunk）**
* 按每块的内容，把它存进一种专门的**容器（container）**：
    * **Array** —— 用于稀疏数据（值很少）
    * **Bitmap** —— 用于稠密数据
    * **Run-length encoding** —— 用于长连续序列

这种设计既让存储紧凑，也让集合运算极快——包括 posting list 之间 AND、OR、NOT 的所有组合。Roaring bitmap 还走专门的 SIMD 加速代码路径，把速度拉满。

#### 可视化拆解

Roaring bitmap 把每个 32 位行号拆成两个 16 位部分：

* **高 16 位** 选择容器。
* **低 16 位** 存放在容器内。

例如：

* 行号：`124586`
* 二进制：`00000000 00000001 11100110 11101010`
* 高 16 位：`00000000 00000001` → 选择容器
* 低 16 位：`11100110 11101010` → 存进容器的值

![Full-text search 19.png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_19_01a4f43a5a.png)

每个容器负责某个特定区间内的值，并用最省空间的格式存储。这使得扫描、合并、过滤数十亿行号都能以极快速度完成。

现在我们已经有了 ClickHouse 文本索引的两块核心积木：

* FST —— 紧凑、可前缀共享的 token 字典
* Roaring bitmap —— 快速、压缩的 posting list

我们已经覆盖了两个核心结构——字典与 posting list——以及它们如何被高效存储。接下来把这些零件拼起来，看索引在磁盘上如何组织。

## 存储布局：segment、granule 与文件

把所有零件拼起来。

一个倒排索引在磁盘上由五个文件组成：

1. 一个 **ID** 文件 —— 存放 segment ID 和版本。（“segment” 的含义见下文）
2. 一个 **metadata** 文件 —— 跟踪所有 segment。
3. 一个 **bloom filter** 文件 —— 存放 bloom filter，用来避免加载字典与 posting list 文件。
4. 一个 **dictionary** 文件 —— 把所有 segment 字典以 FST 形式存放。
5. 一个 **posting list** 文件 —— 把所有 posting list 以压缩整数序列存放。

*这些零件在磁盘上的排布概览见下一张图。*

#### 数据如何组织

索引按 [part](https://clickhouse.com/docs/parts) 构建，并在 [merge](https://clickhouse.com/docs/merges) 过程中重建。内部又被切成 **segment**，每个 segment 包含：

* 一个字典（FST 形式）
* Posting list（roaring bitmap 形式），每个 token 一个

metadata 文件跟踪：

* segment ID
* 起始行 ID
* 指向 bloom filter 文件、字典文件、posting list 文件的偏移量

![Full-text search 20.png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_20_25cba11855.png)

上图中标为 **①**、**②**、**③** 的箭头表示查找时文件的加载顺序。

我们让文件大小与其内容规模相匹配：

* **Bloom filter** 最小，
* **字典** 居中，
* **posting list** 最大。

#### 什么是 segment？什么是 index granule？

要理解 segment，需要先介绍**索引 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)**。

* **索引 granule** 是 ClickHouse 的索引单位（通常是 8192 行）。
* **segment** 是 granule 内部的子结构，目的是让建索引更省内存。

segment 是按**字典大小**切的，不是按行数。这保证每个 segment 里的 FST 字典大小大致相当，从而避免在大数据集上建索引时 OOM。

每个 segment 是自包含的，包含：

* 一段行 ID 范围
* 一个 FST 字典
* 一组 posting list

更小的 segment 降低内存压力，但因为 token 会在多个 segment 字典里重复存储，存储占用可能更高。切分 segment 默认关闭，高级负载可以打开。

#### 索引查找时发生了什么？

ClickHouse 为一个搜索 token 找行的过程如下：

1. **遍历所有字典**：

   该 token 会在每个 segment 的 FST 里被搜索。当 FST 走到终态，我们就知道这个 token 存在于该 segment。

2. **累加 FST 的输出值**：

   这些值给出 posting list 文件中的偏移量。

3. **加载 posting list**：

    * 冷启动时，从磁盘读 posting list。
    * 热启动时，它已经在内存缓存里。

    *注：posting list 里存的行 ID 是**相对于** segment 起始行的。查找时会把它们换算成 granule 级别的完整行号。（更多细节见下文「直接索引使用」优化部分。）*

基础讲完了，接下来看这次发布里我们对文本索引做的主要改进，从 API 设计到内存占用、再到更聪明的粒度。

## 近期改进

过去三个月里我们对 ClickHouse 的全文搜索做了大量改进，从用户可见的改动到深层的存储优化。以下是新东西（以及即将到来的东西）：

### 1. 更干净的 API

我们把索引从 “inverted” 改名为 “text”，并重做了语法让它更直观。

现在你可以在 `INDEX` 子句里直接把参数作为键值对传入。这让索引既更好用也更灵活。

```sql
CREATE TABLE tab
(
    [...],
    documents String,
    INDEX document_index(documents) TYPE text(tokenizer = 'default')
)
ENGINE = MergeTree
ORDER BY [...];
```

这会用默认 tokenizer（按非字母数字字符切分文本）创建一个文本索引。你也可以指定替代 tokenizer，如 `'ngram'`、`'split'`、`'no_op'`，并提供 n-gram 长度等额外设置。

### 2. 新的 split 分词器

我们新增了一种叫 **split** 的 tokenizer，专为半结构化文本（如日志或 CSV 风格数据）设计。

默认 tokenizer 会尝试按通用规则识别单词；split tokenizer 则**只**在你自己指定的分隔符处断开文本（默认是 `,`、`;`、` `、`\n` 和 `\\`）。

这使它非常适合：

* CSV 风格输入
* 分隔符一致的日志消息
* 任何你想精确控制 token 边界的场景

#### 示例：CSV 风格输入

我们用一个 CSV 风格的字符串对比默认 tokenizer 与新的 split tokenizer。

```sql
SET allow_experimental_full_text_index = 1;

CREATE TABLE tab_csv_default (
  id Int64,
  str String,
  INDEX idx_str(str) TYPE text(tokenizer = 'default')
)
ENGINE = MergeTree()
ORDER BY id;

CREATE TABLE tab_csv_split (
  id Int64,
  str String,
  INDEX idx_str(str) TYPE text(tokenizer = 'split', separators = [',', ';', '$'])
)
ENGINE = MergeTree()
ORDER BY id;
```

插入一个多行 CSV 风格的值：

```sql
INSERT INTO tab_csv_default (id, str) VALUES
(1,
'Click
House,ClickHouse,JSONBench'
);

INSERT INTO tab_csv_split SELECT * FROM tab_csv_default;
```

#### split 带来的变化

默认 tokenizer 把上面的值看成这些 token：

```sql
['Click', 'House', 'ClickHouse', 'JSONBench']
```

它忽略了 “Click” 和 “House” 之间的换行，所以 “Click\nHouse” 不会被当成一个 token。

而 split tokenizer **只**在分隔符精确匹配处切分，因此它会把 “Click\nHouse” 保持在一起。

#### 搜索

默认 tokenizer **→** 对多行 token **无匹配**：

```sql
SELECT * FROM tab_csv_default WHERE searchAny(str, ['Click\nHouse'])

Ok.

0 rows in set. Elapsed: 0.001 sec.
```

split tokenizer **→** 正确找到它：

```sql
SELECT * FROM tab_split WHERE searchAny(str, ['Click\nHouse'])


┌─id─┬─str────────────────────────┐
│  1 │ Click                     ↴│
│    │↳House,ClickBench,JSONBench │
└────┴────────────────────────────┘

1 row in set. Elapsed: 0.003 sec.
```

**关键结论：**

当你需要**基于分隔符的精确分词**、并希望保留多行或非常规 token 边界时，就用 split tokenizer。

### 3. 更小的索引体积

我们做了大量改进来降低文本索引的内存与磁盘占用：

* **posting list 使用 PFOR 压缩** posting list 上的快速交并运算只在内存中的 posting list 上执行。对于存在磁盘上的 posting list，我们可以放弃这个要求以换取更高压缩率。因此我们现在在 Delta 编码之上再叠加 PFOR（Patched Frame of Reference）。仅这一项改动就让它们的存储占用最多降低 **30%**。
* **FST 使用 Zstd 压缩** FST 写到磁盘时现在会用 Zstd 压缩，平均体积再降 **10%**。

### 4. 云兼容

文本索引现在与 ClickHouse Cloud 完全兼容，包括对云存储所用 packed part 格式的支持。

### 5. 更聪明的粒度

我们把**默认索引粒度**从 **1** 提高到 **64**。

索引粒度决定了每个索引 granule 覆盖多少行：

[粒度文档 →](https://clickhouse.com/docs/optimize/skipping-indexes)

* **更小的粒度**：过滤更精确，但因为 token 会在多个 FST 中重复存储，内存占用与 I/O 更高。
* **更大的粒度**：开销更小，对大多数词性能更好，但对极罕见或聚集出现的 token 精度略低。

经过大量实验，64 这个设置在典型与边缘负载上都给出了很强的性能，因此成为新默认值。

除了这些核心改进，我们还加了新能力，让查找更快、更轻，先从把 bloom filter 当作预过滤层开始。

### 6. Bloom filter 作为预过滤

Bloom filter 是轻量的概率性数据结构，支持高效的「单向」集合成员判断。它们能快速告诉你：

* **肯定不在集合里**，或
* **可能在集合里**（假阳性率可调）

因为 Bloom filter 从不产生假阴性，所以很适合在更昂贵的操作之前先廉价地排除掉一批。

在 ClickHouse 里，我们把 bloom filter 加为文本索引的**预过滤**层。这意味着我们可以在扫描 FST **之前**就判断某个 token *肯定不在*字典里，从而减少磁盘 I/O 与 CPU 开销。由于 bloom filter 很小，可以常驻内存。

#### 文本索引 vs bloom filter 索引：区别在哪？

在全文搜索里使用 bloom filter 有两种方式：

1. 一个 **bloom filter 文本索引**，token 直接插进 bloom filter
2. 一个 **建在文本索引 segment 之上的 bloom filter**，从 segment 字典初始化

上面已经提过基于 bloom filter 的索引的缺点——最重要的短板是它们需要手动调参。

第二种方式完全自动：基于被索引的数据和一个可配置的假阳性率（默认 0.1%）——不需要手动调参，易用且适用于大多数场景。

> 总体上，**我们推荐用文本索引而不是 bloom filter**，除非你有特定的精度需求。

Bloom filter 加速了「要不要去查字典」这个判断，同时我们也用新的搜索函数改进了你查询索引的方式。

### 7. 新搜索函数：searchAny 和 searchAll

**新问题需要新解法。**

随着 ClickHouse 增加了更多 tokenizer 和 tokenizer 专属参数，现有的 `hasToken` 函数暴露了局限：它总是用**默认 tokenizer** 去切分搜索词，而不是建索引时用的那个 tokenizer。这很不直观，我们修掉了它。

我们引入了两个用于全文搜索的新函数：`searchAny` 和 `searchAll`。

#### **一个简单例子**

假设我们建这样一张表：

```sql
SET allow_experimental_full_text_index = 1;

CREATE TABLE tab (
  id Int64,
  str String,
  INDEX idx_str(str) TYPE text(tokenizer = 'ngram', ngram_size = 5)
)
ENGINE = MergeTree()
ORDER BY id;

INSERT INTO tab (id, str) VALUES
  (1, 'Click House'),
  (2, 'ClickHouse');
```

现在用旧的 `hasToken` 函数：

```sql
SELECT * FROM tab WHERE hasToken(str, 'Click');
┌─id─┬─str─────────┐
│  1 │ Click House │
└────┴─────────────┘
```

为什么？

`hasToken` 要求 token 前后都有非字母数字的分隔符。因为 “ClickHouse” 没有分隔符，所以不被匹配。

换成 `searchAny`：

```sql
SELECT * FROM tab WHERE searchAny(str, ['Click']);
```

两行都会返回：

```sql
┌─id─┬─str─────────┐
│  1 │ Click House │
│  2 │ ClickHouse  │
└────┴─────────────┘
```

在这个例子里 `searchAll` 的行为相同。

#### 为什么它们更好？

**不要求分隔符**

新函数不要求 token 两侧有特殊字符。它们直接使用索引自己的 tokenizer。

**支持多个 token**

不用再写：

```sql
SELECT * FROM tab WHERE hasToken(str, 'Click') AND hasToken(str, 'House');

SELECT * FROM tab WHERE hasToken(str, 'Click') OR hasToken(str, 'House');
```

现在可以写：

```sql
SELECT * FROM tab WHERE searchAll(str, ['Click', 'House']);

SELECT * FROM tab WHERE searchAny(str, ['Click', 'House']);
```

**语法更干净、意外更少**

这些函数总是使用索引里定义的 tokenizer 与设置。

> `searchAny` 和 `searchAll` 只对建有全文索引的列有效。更多内容见 [searchAny 文档](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions#searchany) 与 [searchAll 文档](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions#searchall)。

这些新函数让搜索更灵活、更直观，但最大的性能飞跃来自一项干脆不读文本列的新优化。

## 不读文本列的快速行级搜索

ClickHouse 的倒排索引本质上是一个跳数索引（skip index）。因此它在搜索开始时用于滤掉不匹配的 granule，「幸存」的、可能匹配的 granule 会在第二步从磁盘加载并逐行过滤。对倒排索引来说，如果用户搜的是罕见词，这套流程工作得很好。但高频词会导致大量——甚至全部——granule 幸存，第二步实际上退化成全表扫描。

### 新在哪？

我们现在消除了这个瓶颈。

倒排索引现在可以**只用索引直接过滤，一直到行级别**。

这意味着我们根本不需要读文本列。

它建立在已有的 granule 级过滤逻辑之上，并引入了一个对用户完全透明的**新匹配引擎**。

### **示例**

看这个查询：

```sql
SELECT col1, col2 FROM table WHERE searchAny(col3, ['hello'])
```

#### **之前：读文本列来匹配行**

* 引擎必须**读 col3**（被索引的文本列）来逐行过滤幸存的 granule。
* 即使有 granule 级的索引过滤，这仍然涉及读取和扫描很多行。
* 这很慢，尤其文本列很大，而且缺少行级过滤。

#### **之后：只用索引 —— 最高快 10 倍**

* 现在我们**只读索引**。
* 引擎用索引取出匹配的**行 ID**，完全跳过 col3。
* 只读取被请求的列（col1、col2）。
* 对高频词而言，这砍掉了 **90%+ 的查询时间**。

为了让变化可见，下面是新旧执行路径的并排示意。

这张图展示优化**之前**查询是如何执行的。

![Full-text search 13 (compact).png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_13_compact_fca1fe67ed.png)

为了求值 `hasToken(col3, 'hello')`，ClickHouse 必须：

* 从 col3 文本列读取 granule 来找出匹配行。
* 同时读取 col1 和 col2 以返回完整结果。

虽然索引已经被用来跳过 granule，但它无法在行级别完成过滤。

结果是，我们仍然要**逐行扫描并解析文本**来应用匹配逻辑——尽管索引其实已经拥有这些信息。

这很低效，尤其对大文本列，因为：

* 文本列往往很大，读取代价高。
* 索引已经以**小得多、高效得多**的格式存了必要的匹配数据。

下一张图展示我们如何修掉它。

![Full-text search 12 (compact).png](https://cms.clickhouse-dev.com:1337/uploads/Full_text_search_12_compact_c3e543b153.png)

新实现完全用索引过滤——**无需读取文本**。

这就去掉了全文搜索性能的最后一个瓶颈。

### 实际收益

我们用 [Hacker News 数据集](https://github.com/ClickHouse/ClickHouse/issues/29693)（约 2700 万行）对这个优化做了基准测试。

token 从罕见一直到非常高频：

| token 频率（%） | 旧实现（秒） | 优化后冷启动（秒） | 优化后热启动（秒） |
|-------------------------|-------------------------------|--------------------------|-------------------------|
| 90                      | 1.6 - 2.2                     | 0.43 - 0.6               | 0.026 - 0.06            |
| 50                      | 1.4 - 2.0                     | 0.18 - 0.3               | 0.03 - 0.05             |
| ~1                      | 1.4 - 1.8                     | 0.11 - 0.2               | 0.015 - 0.026           |
| ~0（约 10 个匹配）        | 0.2 - 0.5                     | 0.11 - 0.15              | 0.008 - 0.012           |

（*基准测试在 m6i.8xlarge 实例上运行（32 vCPU、128 GiB 内存、Xeon 8375C @ 3.5GHz）*）

### 对用户透明

这个优化**完全自动**，你不需要改查询。我们还在继续改进**冷启动性能**，并会很快让该特性正式可用。

{{< figure src="/images/posts/clickhouse/blog-0266-clickhouse-full-text-search/02-row-level.svg" caption="行级过滤的关键差异：旧路径读完 granule 还要解压文本列再逐行判断，新路径直接把 posting list 变成虚拟布尔列，只读被查询的列。" >}}

> 💡 **译注**：这里的「行级直接过滤」之所以成立，是因为文本索引的 posting list 存的是**精确**行号——不像 minmax、bloom filter 那类跳数索引只给出「这批行可能不匹配」的粗粒度提示，所以它天然可以跳过「读列再逐行确认」这一步。索引粒度默认从 1 调到 64 是同一个权衡的另一面：粒度越小，索引定位越精确，但索引本身要重复存更多 token；粒度越大则索引体积小、写入快，代价是偶尔多读一点数据。理解了这一点，就能明白为什么这个优化对高频词收益最大——频率越高，旧路径第二步要解压的文本列就越多。

这些改动合起来，让 ClickHouse 的全文搜索更快，并且无缝融入你的分析工作流。

## 你的搜索到此为止

从分词到纯索引访问路径，新的原生文本索引让 ClickHouse 里的搜索既快、又准、且完全集成。有了模糊匹配、灵活的分析器和从不触碰文本列的行级过滤，你可以用和分析查询同样的效率来跑复杂搜索。

它建立在数月工程、调参与对「全文搜索在列式存储中应当如何工作」的重新思考之上，现在已准备好让你上手检验。

> 你现在可以注册重写版全文搜索的 private preview，我们正在积极寻找早期采用者提供反馈。**[申请早期访问](https://clickhouse.com/cloud/inverted-index-waitlist)**，一起塑造下一步。

## 总结

- **倒排索引替代 Bloom filter 是必然的**：Bloom filter 需要手调字节数、哈希函数数量，还会产生假阳性导致额外扫描，且只支持 `WHERE` 中很小的表达式子集。文本索引三项全解。
- **FST 负责「找得准」，Roaring bitmap 负责「存得省」**：FST 把前缀共享的字典压成字符图，路径上输出的整数之和即 posting list 偏移；Roaring bitmap 按块自适应选择 array / bitmap / run-length 容器，让行号集合的交并极快。
- **segment 按字典大小切分是防 OOM 的关键**：大表建索引时若按行数切，单个 FST 可能撑爆内存；按字典大小切保证每个 segment 内存量级相当，代价是 token 在多个 segment 中重复存储、磁盘占用上升，因此默认关闭。
- **`searchAny` / `searchAll` 是首选，`hasToken` 是历史包袱**：前者使用索引自己的 tokenizer 与 preprocessor，支持多 token 与大小写不敏感等预处理；后者固定用默认 tokenizer 且要求 token 两侧有分隔符。
- **升级到 2026 年的新实现时注意行为差异**：本文写的 API（`allow_experimental_full_text_index`、`searchAny`）属于过渡版本，后续实现已 GA 并改动了索引文件布局与配置项，迁移前请对照最新文档确认。
