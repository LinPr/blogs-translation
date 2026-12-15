# 为对象存储构建高性能全文搜索

> 原文标题：Building high-performance full-text search for object storage
> 原文链接：https://clickhouse.com/blog/clickhouse-full-text-search-object-storage
> 发布日期：2026-03-25
> 原文作者：Elmi Ahmadov, Jimmy Aguilar, and George Larionov

---

## 核心要点

- ClickHouse 重新设计了全文索引，使其在**对象存储**上同样高效：数据在 ClickHouse Cloud 上放在 S3 这类远端存储里，随机小读会被延迟放大，所以旧版 FST 布局成了瓶颈。
- 新布局把字典改成**分块 + 稀疏索引**：token 按字母序切成固定大小的块（`dictionary_block_size` 默认 **512**），块内用 **front-coding** 压缩，稀疏索引只记录每块首 token 与偏移，且体量小到可常驻内存。
- Posting list 按规模分三种表示：超过 **12** 个行号用 **Roaring bitmap**，**7–12** 个用 **VarInt** 编码，**≤6** 个直接**内联**进字典项——依据是实测中 **90.2%–94.5%** 的 token 只出现在 ≤6 行。
- 执行阶段有三种模式：**direct read**（`hasToken`/`hasAnyTokens`/`hasAllTokens`，完全不读文本列）、**direct read with hint**（`LIKE`/`startsWith` 等，靠基数估算决定是否用索引）、**skipping index 回退模式**（`match`/`multiSearch*`）。
- Hint 模式的门槛是 `text_index_hint_max_selectivity` × N，默认占 part 总行数的 **20%**；超出就丢弃索引，另有两个 profile event `TextIndexUseHint` / `TextIndexDiscardHint` 用来观测决策。
- 合并也变轻了：字典块本身有序，merge 时只需顺扫并交错归并，**不必重读原始文本列**，索引合并代价随索引大小而非原始数据量增长。

## 导读

全文索引在本地 SSD 上最自然的实现是「用前缀树把字典压到最小，然后随机跳转」，但对象存储把这条路的成本结构彻底改了——带宽很便宜，延迟很贵，每一次几字节的随机读都要付一次 RTT。这篇文章讲 ClickHouse 如何为此重做文本索引：把字典从 FST 换成有序分块、把 posting list 按基数分成三档表示、把查找路径尽量变成顺序扫描。后半部分转向用户视角，说明三种执行模式的适用边界、文本索引支持的列类型与 tokenizer/preprocessor 组合，以及一组可复现的实测数据（1000 万行数组列上加了索引后从 0.198 秒降到 0.027 秒）。读完你能判断自己的查询会走哪条执行路径，以及为什么某些谓词注定要回退。

---

> **TL;DR**
>
> 我们重新设计了 ClickHouse 全文索引，让它在对象存储上也能高效工作。
>
> 新布局偏好顺序访问，许多查询可以直接用索引回答，根本不用读被索引的文本列。
>
> 本文是对新设计的深度剖析，由构建它的工程师撰写。

## 重新思考面向对象存储的全文搜索

ClickHouse 的全文搜索经历过若干次迭代，我们一直在努力把快速、原生的文本索引带给一个列式分析数据库。每一次迭代都在性能、易用性和与查询引擎的集成上有所改进。

到了 ClickHouse Cloud，一个新的约束出现了。

> 即使数据存放在对象存储而不是本地磁盘上，文本索引也必须交付同样高的性能。

远端对象存储上的数据读写有着根本不同的性能特征。那些依赖随机读、或需要频繁读取几个字节的设计，在规模上来之后就会成为瓶颈。

我们就是带着这些约束重新设计新文本索引的。

本文前半部分走一遍新文本索引的内部设计，以及查询引擎在全文搜索时如何使用它。后半部分从实现细节转向配置与用法。

*如果你想先看一份高层次的 ClickHouse 全文搜索概览与使用建议，请参阅我们的 [GA 公告](https://clickhouse.com/blog/full-text-search-ga-release)。*

## 新文本索引的设计

正如我们在早前关于 ClickHouse Cloud 缓存的工作中[讨论过的](https://clickhouse.com/blog/building-a-distributed-cache-for-s3#the-real-bottleneck-of-object-storage-latency)，当数据住在远端对象存储上时，实践中真正的瓶颈是**延迟**而不是带宽。

> 对象存储提供高吞吐，但访问延迟显著高于本地磁盘。

[上一版文本索引](https://clickhouse.com/blog/clickhouse-full-text-search)依赖**分散的查找模式**，这在本地磁盘上很高效，放到对象存储上就变慢了——大量小的、不连续的查找会把延迟放大。

为了在对象存储上保持高性能，我们把文本索引重设计为偏好**顺序访问模式**，从而在不牺牲本地磁盘上全文搜索性能的前提下，高效利用对象存储。

> 💡 **译注**：为什么「顺序访问」这一个偏好能决定整个索引结构？对象存储按请求计延迟：一个 4 KB 的 GET 和一个 64 KB 的 GET 花的时间几乎一样，都是要等一次往返。FST 在本地 SSD 上之所以快，是因为它把字典压得极小，代价是查一个 token 要走一条路径、触发一些零散的页访问——在本地这几乎是免费的，在对象存储上每一次都是一个 RTT。所以新设计宁可让字典占更多字节（分块 + front-coding 比纯 FST 大），也要让「找到 token」这件事变成「二分一次稀疏索引 + 顺扫一个块」两次请求就能完成。理解这个成本模型，也就能理解为什么 `text_index_hint_max_selectivity` 要对高频词主动放弃索引：读 posting list 要先 seek 再解压，当它几乎覆盖全表时，这笔 I/O 换不来任何行数削减。

为了看到它是怎么实现的，我们先从索引在磁盘上的存储讲起，逐个走完所有相关的索引数据结构。

作为提醒，ClickHouse 把表数据以一组 [data part](https://clickhouse.com/docs/parts) 的形式存在磁盘上。

每个 data part 包含一个用于范围剪枝的稀疏[主索引](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)，还可能包含额外的二级[数据跳数索引](https://clickhouse.com/docs/optimize/skipping-indexes)，例如 minmax、set 或 bloom filter 索引。

文本索引属于第二类索引。与其他数据跳数索引一样，它定义在某个列上（该列的文本内容需要被索引以支持快速全文搜索），并和列文件、主索引一起存放在每个 data part 内部，如下图所示。

![Blog-FTS_v3.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_FTS_v3_001_52473058de.png)

如上图所示，文本索引内部由三个主要部分组成，每个部分在每个 part 里都存为独立文件：

① **字典**文件（`text_idx.dct.idx`）
② **稀疏字典索引**文件（`text_idx.idx`）
③ **posting list** 文件（`text_idx.pst.idx`）

下文为了清晰会直接用这些文件名指代。

接下来的几节我们逐个过一遍这些索引组成部分。

### ① 面向对象存储的字典布局

字典是文本索引中存放所有被索引 token 的部分，并为每个 token 保存一个指向对应 posting list 的引用，后者表示包含该 token 的所有行位置。

早期版本的文本索引中，字典基于一种叫[有限状态转换器（FST）](https://en.wikipedia.org/wiki/Finite-state_transducer)的数据结构——本质上就是一棵带前后缀压缩的 trie。FST 在本地 SSD 上提供紧凑存储与快速查找。但 FST 也依赖大量小的随机读，当索引被放到对象存储上时，这会变得极其低效。

这促使我们重新设计字典布局，目标有两个：第一，我们希望**偏好顺序访问模式**而非随机读；第二，由于索引查找中随机查找无法完全避免，我们希望把每次查询的随机查找次数压到尽可能少。这能保证端到端查询延迟在索引数据增长时仍然小且可预测。

为此，新文本索引的字典采用**基于块的布局**：token 按字母序排序，并被分组进固定大小的块，每块含 `dictionary_block_size` 个条目（默认 512）。

这就带来了**顺序读**、**高效压缩**与**快速访问 posting list**，如下几节所述。

#### 从字典块顺序读取

下图展示了位于同一字典文件（`text_idx.dct.idx`）内不同偏移处的多个字典块。

![Rethinking full-text search for object storage #1514 Open.png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_e0eee154ef.png)

> 每个块都是一段自包含的有序 token，可以被顺序读取。

顺序读取块避免了分散的随机访问，即使索引文件落在对象存储上，也能保持查找高效。

#### 块内的 front-coding 压缩

看这些块就能立刻发现，相邻 token 常常共享前缀——比如 “algo”、“algorithm”、“algorithmic”。为每个 token 存完整字符串会很浪费。

为了在不放弃顺序布局的前提下保持字典块紧凑，新设计用 front-coding 压缩 token。这种方法把每块里的第一个 token 原样存储，后续每个 token 都替换成它与前一个 token 共享前缀的长度加上自己的后缀。

front-coding 显著降低块在磁盘上的大小。

下图中 token 列只是为了可读性才画出来；磁盘上只存编码后的（前缀长度, 后缀）值（用紫色标出）。

![Rethinking full-text search for object storage #1514 Open (1).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_1_32c15c69a7.png)

#### 字典块中的 posting list 偏移

文本搜索时，一旦在字典里找到某个 token，引擎必须定位该 token 出现的行。每个 token 的这些行位置存在 posting list 里。

因此每个字典条目都存一个指向 posting list 文件（`text_idx.pst.idx`）的字节偏移，使 ClickHouse 能直接跳到该 token 的 posting list。

![Rethinking full-text search for object storage #1514 Open (2).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_2_5ce960efd9.png)

为简洁起见，图中只做概念性展示；我们为实际存储 posting list 实现了一些特殊情形，稍后会更详细描述。

到这儿我们看完了字典布局——新文本索引三个主要组成部分中的第一个。接下来看稀疏索引，它让 ClickHouse 无需扫描整个字典文件就能快速找到正确的字典块。

### ② 用于快速字典查找的稀疏索引

当可能有上百万个 token 分散在数千个字典块中时，我们需要一条快速找到包含目标 token 的字典块的路径。

当然，我们可以加载或扫描所有字典块（或在其中做二分查找），但那会慢到不可接受。

稀疏索引的解决办法是：记录每个字典块的**第一个 token**，以及该块在字典文件（`text_idx.dct.idx`）中的字节偏移。

稀疏索引本身存在独立文件（`text_idx.idx`）里。与字典块和 posting list 相比，稀疏索引小到可以一直常驻内存。

下图展示稀疏索引文件（`text_idx.idx`）指向字典文件中不同偏移处的字典块。

![Rethinking full-text search for object storage #1514 Open (3).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_3_4426fabc31.png)

如果你了解 ClickHouse [主键索引](https://clickhouse.com/docs/primary-indexes)的工作方式，这个设计会很熟悉——事实上两种索引都做这种「稀疏索引」：为每个块存一个入口点，让你跳到正确的邻域，然后从那里顺序扫描。区别在于，这里的块里装的是字典 token 而不是行值。

> 稀疏索引加字典块把随机 I/O 降到最低，并让查找基本以顺序方式推进，从而使字典访问在本地磁盘和对象存储上都高效。

有了字典块和稀疏索引，引擎就能高效定位一个 token。

下一步是读 posting list，它存的是 token 出现的行位置。

### ③ Posting list：把 token 映射到行位置

上一节我们用简化布局展示了字典条目如何引用磁盘上的 posting list。

实践中，posting list 的大小差异极大。有些 token 在数据集里只出现一两次，另一些可能出现在几百万行里。

为了高效表示各种规模的 posting list，ClickHouse 的新文本索引按 posting list 大小采用不同的表示：

* **Roaring bitmap** posting list —— 用于超过 **12** 个行号的 posting list
* **VarInt 编码** 的 posting list —— 用于 **7 到 12** 个行号的 posting list
* **内联（embedded）** posting list —— 用于 **6 个或更少**行号的 posting list

下面逐一说明。

#### Roaring bitmap posting list（> 12 个行号）

包含超过 12 行的 posting list 会存成所谓的 Roaring Bitmap。

Roaring Bitmap 是一种压缩位图，能装下大量 32 位整数，同时仍支持快速的交集与并集。这两个操作对 `hasAnyTokens()` 和 `hasAllTokens()` 这类需要组合多个 posting list 的 SQL 函数很重要。

**内部布局**

Roaring Bitmap 把 32 位整数空间切成两半。上半部分基于行 ID 的高 16 位，代表 65,536 个可能取值。

下半部分存在三种不同容器之一里。容器按所含行 ID 的数量选择最紧凑的内部表示：

* Array 容器 —— 用于稀疏块
* Bitmap 容器 —— 用于稠密块
* Run-length 容器 —— 用于包含很多连续段的块

这种自适应布局让 Roaring Bitmap 能高效压缩内部数据分布差异极大的 posting list，同时仍支持快速集合运算。

**示例**

要理解这件事为什么重要，考虑一个大型文本数据集里的 token `connect`。假设 `connect` 出现在行 ID 65,536、65,538、65,539、65,542，以及另外数万个散布在表中的行 ID 里。把这些数字存成普通的 32 位整数有序数组，每项要 4 字节，仅存 5 万个匹配行就要约 200 KB。

用 Roaring Bitmap 时，每个值的高 16 位（`0x0001`）标识容器——一个负责 65,536–131,071 区间行 ID 的桶。低 16 位（`0x0006`）是存在该容器内的值。这个例子里四个行 ID 都落在同一个容器。

每个容器根据自己的行 ID 分布独立选择内部布局：

![Rethinking full-text search for object storage #1514 Open (4).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_4_8b12a7766b.png)

**磁盘布局**

对大 posting list 来说 Roaring Bitmap 表现极好：它提供不错的压缩率，并让搜索期间对多个 posting list 求交这类查询操作变得高效。

在内部，Roaring Bitmap 的 posting list 还会进一步分块（由 `posting_list_block_size` 控制）。每个块记录它所含的最小与最大行 ID。这些元数据让查询引擎可以跳过那些行范围已被其他谓词排除的块，从而减少搜索期间的无效工作。

**局限**

然而由于强制的元数据，Roaring bitmap 有一个不可忽略的最小体积。这份开销对大 posting list 可以忽略，但对小 posting list 就是浪费。因此必须为稀疏 token 引入专门表示——自然语言与文本数据集里这类 token 非常常见。ClickHouse 的倒排索引为此使用了另外两种表示。

#### VarInt 编码的 posting list（7–12 个行号）

对于包含 7 到 12 个行号的小 posting list，文本索引把行号存成一串普通的 VarInt 压缩整数。

VarInt 把每个字节拆成 7 位数据「载荷」位和一个延续位。结果就是：小于 128 的值只需一个字节，小于 16,384 的值需要两个字节，以此类推。

![Rethinking full-text search for object storage #1514 Open (5).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_5_7d53933506.png)

因为小 posting list 里的行 ID 往往是比较小的整数，这种 VarInt 编码平均压缩效果很好。例如一个含 12 个行号的 posting list 通常只占几十字节。

**为什么这里不用 Roaring**

对这类 posting list 用 Roaring 会很低效：由于头部和容器元数据，序列化结构的最小体积约为 48 字节。因此一串简单的 VarInt 是更小也更简单的替代方案。

#### 内联 posting list（≤ 6 个行号）

在开发文本索引的过程中，我们发现真实数据集里绝大多数不同 token 的基数都极低。我们看了两个很大且差异极大的数据集：

* 一个内部日志文件数据集，有 **217.9 亿**个不同 token
* 一个自然语言网页语料（Fineweb，https://huggingface.co/datasets/HuggingFaceFW/fineweb），有 **255.1 亿**个不同 token

  两个数据集的结果是一致的：

1. 分别有 **94.5%** 和 **90.2%** 的 token 只出现在六行或更少行里。
2. token 基数中位数分别是 **2** 和 **1**。
3. 只有 **3%** 和 **6.1%** 的 token 基数大于 12，也就是超过 Roaring Bitmap 会带来固定开销的那个阈值。
4. 为内存布局原因选定的「六」这个内联阈值，恰好覆盖了两个数据集中 P90 位置 90% 的 token（一次偶然但近乎完美的经验拟合）。

**为什么单独存小 posting list 是浪费**

对大多数 token 而言，Roaring Bitmap 的整套机制——容器元数据加上独立的文件条目——构成了显著开销。对六个或更少元素的 posting list，索引可以完全不写进 posting list 文件。

**内联布局**

于是，如果某个 token 出现在六行或更少行里，行 ID 会被直接内联进字典条目，取代原本指向 posting list 文件的字节偏移。结果就是整条 posting list 可以读到，不需要额外的间接寻址和磁盘访问。

**与小对象优化的关系**

这个想法受系统编程中所谓小对象优化（例如 SSO，Short String Optimization）启发——很小的值内联存储而不是放到独立位置。对罕见 token——在自然语言数据集里极其常见——这种做法同时消除了存储开销与额外 I/O。

![Rethinking full-text search for object storage #1514 Open (6).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_6_78f9df3f3e.png)

现在我们已经覆盖了新文本索引的三个主要数据结构：字典块、稀疏索引和 posting list。

在讲这些零件在查询执行时如何协同之前，先简要绕道 part merge——文本索引布局在那里同样扮演重要角色。

{{< figure src="/images/posts/clickhouse/blog-0267-clickhouse-full-text-search-object-storage/01-layout.svg" caption="新文本索引的三文件布局与查找顺序：稀疏索引常驻内存定位块，顺扫块内 token 拿到偏移，再读 posting list 得到行号。" >}}

## 文本索引的高效合并

前面提到，文本索引在每个 data part 内部存为三个独立文件：字典、稀疏索引和 posting list。

ClickHouse 会在后台持续把较小的 data part [合并](https://clickhouse.com/docs/merges)成更大的，并重写被合并 part 的所有文件。当这些文件位于对象存储上时，合并性能高度依赖访问模式。

新文本索引布局的设计目标就是在合并期间支持高效的顺序访问。因为字典块本身已按序存储，文本索引不需要从头重建。ClickHouse 可以用与处理表行数据相同的[单趟合并](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#merges-are-fast-thanks-to-sorted-parts)来合并它们。

合并期间，两个 part 的字典被顺序读取并交错归并成一个新的有序字典，避免了随机 I/O，使索引合并在索引文件位于对象存储上时也高效。

下面的动画展示了两个 data part 的合并。为了让图示聚焦，我们只展示字典文件的合并，而 [data part 的其他文件](https://clickhouse.com/docs/parts)在同一趟里也被合并，只是没有画出来。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/Blog_FTS_v3_Animation_01_d05ca39b00.mp4" type="video/mp4" />
</video>

动画里没有展示的是——posting list 文件（`text_idx.pst.idx`）中的 posting list 也在同一趟中更新：它们用主 part 合并期间产生的行 ID 映射重写行号，因此原始文本列不需要再被读一遍。

结果是，合并文本索引很轻量，其代价随索引本身的大小增长，而不是随原始文本数据的大小增长。

动画里同样没有展示——稀疏索引文件（`text_idx.idx`）会根据合并后的字典块为合并后的 part 重建。

part merge 讲完了，现在回到查询执行，看字典块、稀疏索引和 posting list 在搜索过程中如何协同。

## 查询引擎如何使用文本索引

考虑下面这张带文本索引的表

```sql
CREATE TABLE docs
(
    `key` UInt64,
    `doc` String,
    INDEX idx(doc) TYPE text(tokenizer = splitByNonAlpha)
)
ENGINE = MergeTree()
ORDER BY key;
```

以及下面这个查询

```sql
SELECT count() FROM docs WHERE hasToken(doc, 'clickhouse');
```

这里我们在搜索 token `clickhouse`。

下面走一遍这个查询运行时的内部过程。

### 第 1 步 —— 找出匹配的行号

首先需要确定哪个字典块包含 token `clickhouse`。

顺序扫描所有块代价太高。我们改用稀疏索引找到正确的块。

由于稀疏索引只保存每块的第一个 token，我们用 upper bound 做二分查找来定位候选块。搜索的 token 通常并不出现在稀疏索引本身里，但 upper bound 会告诉我们：如果它被索引了，它会落在哪个块中。

注意稀疏索引相对很小，并且一直保存在主内存里。因此二分查找本身只需几微秒。

下图中，稀疏索引查找返回了其字典块可能包含 `clickhouse` 的那一条目。它的偏移告诉我们该从字典文件读哪个块。

![Rethinking full-text search for object storage #1514 Open (7).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_7_5a031aa537.png)

接下来我们顺序读取找到的字典块并扫描其中的 token。

> 由于字典存在对象存储上，扫描一个块的耗时与在块内做一次点查差不多——运行时间主要由发起请求并取回结果的延迟决定。

下图中，稀疏索引给出了候选字典块在字典文件里的偏移。我们顺序读这个块并扫描，直到找到 `clickhouse`。

![Rethinking full-text search for object storage #1514 Open (8).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_8_dc22ad458c.png)

一旦在字典块里找到 `clickhouse`，我们就从 posting list 文件读出关联的 posting list。

下图中，候选字典块给出了 posting list 在 posting list 文件里的偏移，然后我们取出那条 posting list。

![Rethinking full-text search for object storage #1514 Open (9).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_9_82cf0a82e3.png)

取出的 posting list 包含匹配的行号。

引擎现在要决定在执行期间如何应用它们。

### 第 2 步 —— 选择执行模式

索引查找返回的匹配行号，是 data part 各列内部的行偏移。

根据查询形态和所用的文本搜索函数，ClickHouse 可以用三种方式应用这些偏移，从最高效到最低效。

* 引擎可以基于这些偏移构建一个虚拟列，然后
    * 完全避免读取被索引的文本列，或者
    * 用虚拟列收窄候选集，再检查剩余行。
* 对更复杂的搜索模式，它回退到经典的跳数索引求值——索引只用于跳过不可能包含匹配的 granule。

下面三节分别描述这三种方式。

### 第 2A 步 —— Direct read 模式

文本索引在 ClickHouse 的跳数索引里很特殊：它的 posting list 包含与查询匹配的*精确*行号——没有假阳性，不需要进一步过滤。

既然我们已知精确的行，就可以跳过常规过滤步骤，直接做行级掩码。

**用虚拟列做行级掩码**

我们用 posting list 里的行 ID 构造一个虚拟布尔列（只在查询期间存在的内部列），把匹配行置为 `1`，其他行置为 `0`。

![Rethinking full-text search for object storage #1514 Open (10).png](https://cms.clickhouse-dev.com:1337/uploads/Rethinking_full_text_search_for_object_storage_1514_Open_10_5373ab657b.png)

**PREWHERE 查询改写**

ClickHouse 然后自动改写查询来过滤这个虚拟列。例如查询

```sql
SELECT count() FROM docs WHERE hasToken(doc, 'clickhouse');
```

会被改写成

```sql
SELECT count() FROM docs PREWHERE _text_index_virtual_idx = 1;
```

**PREWHERE 求值**

[PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 子句在其他 `WHERE` 条件之前求值它的条件，这意味着只有匹配的行会被传给下一步处理（`WHERE`）。不匹配的行尽早被消除，从而同时减少 I/O 和后续算子处理的行数。

**多个 token**

当查询涉及多个 token——例如多个 `hasToken` 条件，或一次多 token 的 `hasAnyTokens`/`hasAllTokens` 调用——每个 token 都独立走同样的查找过程，产生各自的 posting list。虚拟列随后用这些 posting list 之间的按位运算填充：合取条件（所有 token 都要匹配）用 `AND`，析取条件（任一 token 匹配即可）用 `OR`。这让行过滤保持快速，避免逐行做字符串求值。

**为什么叫 direct read 模式**

上面描述的这套在 ClickHouse 内部叫 “direct read” 模式。它是使用文本索引最自然、最高效的方式。

> 被索引的文本列完全不被读取，因为查询仅靠文本索引里存的行级信息就能被回答。

**局限与支持的函数**

只有在索引里的 token 与搜索值完全对应、且不可能有假阳性时，direct read 才是安全的。对 SQL 函数 `hasToken`、`hasAnyTokens` 和 `hasAllTokens` 这是成立的。

### 第 2B 步 —— 带提示的 direct read

对某些谓词，普通的 direct read 不可行。例如考虑这个查询

```sql
SELECT col1, col2 FROM table WHERE col3 LIKE '%clickhouse performance%'
```

**把索引用作提示**

为了在这里用上文本索引，ClickHouse 会对搜索模式分词，并在索引里查 `clickhouse` 和 `performance` 这两个 token。但包含这两个 token 的行并不保证匹配整个模式。这两个词可能相距很远（`clickhouse has great performance`），也可能顺序不同（`the performance of clickhouse`）。换句话说，仅靠索引可能产生假阳性。不过我们仍可以把索引当作「提示」，先排除掉不包含 `clickhouse` 和 `performance` 这两个 token 的行。

> 如果某个 part 里大多数行都不包含这两个 token，索引就能在昂贵的 `LIKE` 求值于列上运行之前，淘汰掉大部分候选。

**带提示的 direct read 模式**

我们把这个叫 “direct read with hint” 模式——虚拟列先收窄候选集，随后在幸存的行上对原始 `LIKE` 谓词求值。

**读 posting list 的代价**

这个技巧带来一个挑战：读 posting list 不是免费的，它需要寻址和解压。例如，如果 token “clickhouse” 出现在 80% 的行里，索引只能淘汰相对很少的行，却仍要为所有行支付 I/O 代价。那种情况下，不如完全避开索引读取，直接在列上求值 `LIKE` 谓词。

**基于选择率的决策**

为了做这个决定，ClickHouse 用字典里已有的**每个 token 的基数**来估算匹配集合的基数，而不读取任何 posting list 载荷。如果估算值落在或低于 **`text_index_hint_max_selectivity` × N**（默认：该 part 总行数的 **20%**），提示就被接受：读取 posting list、填充虚拟列，并在 `LIKE` 检查运行前过滤掉不匹配的行。反之，如果估算超过阈值，提示被丢弃：虚拟列置成全 1，不产生索引 I/O，由原始谓词承担全部过滤负载。

**可观测性**

两种结果都以 profile event 暴露——`TextIndexUseHint` 和 `TextIndexDiscardHint`——可以在查询日志里观察，以理解索引是否对某个查询有贡献。

**支持的函数**

支持的 SQL 函数：`like`、`startsWith`、`endsWith`、`mapContainsKeyLike`/`ValueLike`

### 第 2C 步 —— 跳数索引模式

当一个谓词既无法利用 direct read 优化、也无法利用 hint 模式时，优化器会把它分配为使用 ClickHouse 跳数索引基础设施的回退读模式，谓词按常规方式在列上求值。

这类技术用于更复杂的模式，例如：`match`、`multiSearchAll`、`multiSearchAny`。

看这个查询：

```sql
SELECT col1, col2 FROM table WHERE match(col3, 'connect.*timeout')
```

像这样的正则谓词无法分解成一组可靠的 token——这个模式表达的是顺序与邻近约束，索引没有能力验证它。优化器于是按经典读模式求值：

> 文本索引在 granule 级别使用：检查每个 granule 是否含有可能满足该模式的 token，跳过那些不可能的。

**为什么这比 direct read 慢**

对于通过这层粗过滤的每一个 granule，引擎必须完整解压 col3 并逐行扫描，在实际字符串数据上求值正则。文本列通常很宽、解压代价高，而一个匹配常见词的模式可能让大多数 granule 都成为候选。索引减少了 granule 边界上的 I/O，但主要成本（解压并扫描列）仍然存在。

这正是 direct read 对支持的谓词所填补的差距：与其解压列来确认索引已经知道的事，不如直接使用 posting list 的结果。

到这里我们讲完了文本索引的内部设计以及查询如何在其上执行。

下一节我们从实现细节转向配置与用法。

{{< figure src="/images/posts/clickhouse/blog-0267-clickhouse-full-text-search-object-storage/02-exec.svg" caption="三种执行模式的分流：能精确确定行号的谓词走 direct read，只需收窄候选的走 hint，正则类只能退回 granule 级跳过。" >}}

## 定义文本索引

*如果你想在深入下面的细节前先看一个快速的实践入门，下面的短视频演示了如何在 ClickHouse 中创建与使用文本索引。*

<iframe width="768" height="432" src="https://www.youtube.com/embed/9zPmf1a_heU" frameborder="0" allowfullscreen></iframe>

在看如何创建文本索引之前，先看看哪些列类型可以被索引。

文本索引可以定义在 [String](https://clickhouse.com/docs/sql-reference/data-types/string) 和 [FixedString](https://clickhouse.com/docs/sql-reference/data-types/fixedstring) 类型的列上，也可以定义在包含字符串的 [Array](https://clickhouse.com/docs/sql-reference/data-types/array) 和 [Map](https://clickhouse.com/docs/sql-reference/data-types/map) 列上。

[Nullable](https://clickhouse.com/docs/sql-reference/data-types/nullable) 与 [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality) 字符串也支持，并且上述类型可以混合搭配，例如 `Array(Nullable(FixedString))`。

现在看看如何创建文本索引。

### 创建文本索引

给表加索引有两种方式：建表时作为 `CREATE TABLE` 查询的一部分，或在已有表上执行 `ALTER` 查询。两种方式的索引参数相同。更多细节见[文档](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes#creating-a-text-index)。

语法：

```sql
CREATE/ALTER TABLE <table-name>
...
   INDEX text_idx(str) TYPE text(
                               -- Mandatory parameters:
                               tokenizer = splitByNonAlpha
                                           | splitByString[(S)]
                                           | ngrams[(N)]
                                           | sparseGrams[(min_length[, max_length[, min_cutoff_length]])]
                                           | array
                               -- Optional parameters:
                               [, preprocessor = expression(str)]
                               -- See documentation for optional advanced parameters
				    ...
                           )
...
```

例如：

```sql
CREATE TABLE my_table
(
   key UInt64,
   str String,
   INDEX text_idx(str) TYPE text(tokenizer = 'splitByNonAlpha',
preprocessor = lower(str))
)
ENGINE = MergeTree
ORDER BY key
```

这会创建一个文本索引：先对插入 `str` 列的字符串做小写化，然后按非字母数字字符切分，并把它们存进上面描述的、面向搜索优化的文本索引结构里。例如 `'HeLlo my1!!!NAME&is,234234'` 会被切分成 `['hello', 'my1', 'name', 'is', '234234']`，从而能快速搜索这些 token。

在开始搜索之前，先看看索引参数，特别是 tokenizer 和 preprocessor。

### 索引参数与分词

分词与预处理是文本索引两个关键方面，正是它们让文本索引区别于其他索引，并能对含噪文本数据做简单快速的搜索。合在一起，这两个组件让 `INSERT` 时能自动完成强大的数据变换，也能带来直观的搜索结果——例如搜索 `cafe` 时匹配到 ‘cafe’、‘café’、‘Café’、‘CAFÉ’ 等等！

我们来更仔细地看它们。

#### 预处理

preprocessor 在分词之前、在输入列上执行。与建索引时直接作用于输入列的函数（例如 `INDEX idx(lower(col))`）不同，ClickHouse 还会自动把 preprocessor 表达式应用到专门的文本搜索函数的入参上（当它们跑在同一个被索引的列上时）：[hasToken](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasToken)、[hasAllTokens](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasAllTokens) 和 [hasAnyTokens](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasAnyTokens)。结合 ClickHouse [丰富的字符串函数列表](https://clickhouse.com/docs/sql-reference/functions/string-functions)，我们就得到一条强大的预处理流水线，可以[转小写](https://clickhouse.com/docs/sql-reference/functions/string-functions#lower)、[去变音符号](https://clickhouse.com/docs/sql-reference/functions/string-functions#removeDiacriticsUTF8)、[处理 HTML](https://clickhouse.com/docs/sql-reference/functions/string-functions#extractTextFromHTML)、[做 UTF8 归一化](https://clickhouse.com/docs/sql-reference/functions/string-functions#normalizeUTF8NFC)等等！

preprocessor 的语法如下：

```sql
preprocessor = expression(<column-name>)
```

几点说明：

* `expression()` 可以任意简单或复杂，可以包含任意层嵌套函数（但要记住它们会在每个插入行上执行）。
* 表达式中的函数**必须**是确定性的。
* `<column-name>` 必须与索引定义一致，也就是说如果你的索引定义为 `INDEX <idx-name>(lower(col1))`，那么 preprocessor 表达式也必须作用在 `lower(col1)` 上，这一点是强制校验的。

###### 示例

场景 1：输入是人工生成的文本，含大小写混合字符和标点。索引把文本转小写，从而在搜索时能大小写不敏感地匹配。

```sql
preprocessor = lower(col)

Input:       'Hello World! My_Name IS John123'
Preprocessed: 'hello world! my_name is john123'
```

场景 2：输入包含多行字符串，但只有第一行对搜索有意义。

```sql
preprocessor = substringIndex(col, '\n', 1)

Input:       'Hello World\nSecond Line\nThird Line'
Preprocessed: 'Hello World'
```

场景 3：输入由 HTML 字符串构成，preprocessor 先去掉 HTML 元素（用空白替换），再转小写。

```sql
preprocessor = lower(extractTextFromHTML(col))

Input: '<h1>Hello World</h1><p>My <b>Name</b> IS Sarah456</p>'
Preprocessed: 'hello world my name is sarah456'
```

场景 4：输入是大小写混合、带重音的文本（例如法语、德语等）。先对文本做 [case folding](https://unicode-org.github.io/icu/userguide/transforms/casemappings.html#case-folding)，再把结果去掉变音符号（重音）。

```sql
preprocessor = removeDiacriticsUTF8(caseFoldUTF8(col))

Input:       'Héllo Wörld ÑOÑO Ångström'
Preprocessed: 'hello world nono angstrom'
```

预处理讲完了，现在看分词——它定义输入文本如何被切成用于索引的 token。

#### 分词

这是拼图的最后一块：tokenizer 指定列中的行应如何被切分成 token。这是一个关键决策，因为它会影响哪些查询能命中索引、哪些不能。例如，按空白切分的索引无法匹配词的一部分（`'caf'` 不会匹配 `'cafe'`），而使用长度为 3 的 ngram tokenizer 的索引**会**让 `'caf'` 匹配上 `'cafe'`。

tokenizer 大致有几类：

##### splitBy 系列 tokenizer

`splitByNonAlpha` 和 `splitByString` 这两个 tokenizer 正如其名：按非字母数字字符或自定义分隔符切分输入。这适合大多数自然语言文本（如产品评论），也适合切分带一致分隔符的领域特定字符串。

示例：

```sql
-- splitByNonAlpha
'hello my1!!!name&is,234234' -> ['hello', 'my1', 'name', 'is', '234234']

-- splitByString with default ' ' separator
'hello my name is John' -> ['hello', 'my', 'name', 'is', 'John']

-- splitByString with custom separators [', ', '; ', '\n']
'apples, oranges; bananas\npears' -> ['apples', 'oranges', 'bananas', 'pears']

-- splitting csv data (custom separator ',')
'hello,world,foo,bar' -> ['hello', 'world', 'foo', 'bar']
```

##### *-gram 系列 tokenizer

`ngrams` 和 `sparseGrams` 分别把字符串切成定长与变长 token。`ngrams` 的 ngram 长度可以用 1 到 8 之间的可选整数参数指定，例如 `tokenizer = ngrams(3)`。如果没有显式指定，默认 ngram 大小为 3。`sparseGrams` 使用一种特殊算法输出变长 ngram，由 `min_ngram_length` 和 `max_ngram_length` 参数控制，详见 [sparseGrams 函数文档](https://clickhouse.com/docs/sql-reference/functions/string-functions#sparseGrams)。

示例：

```sql
-- ngrams (default size 3)
'hello' -> ['hel', 'ell', 'llo']

-- ngrams (size 4)
'hello' -> ['hell', 'ello']

-- sparseGrams (default min_length=3, max_length=100)
'hello' -> ['hel', 'hell', 'hello', 'ell', 'ello', 'llo']
```

##### 其他 tokenizer

`array` tokenizer 不做任何分词，即每个行值被当作一个 token（见 [array](https://clickhouse.com/docs/sql-reference/functions/array-functions#array) 函数）。

```sql
'hello my name is John' -> ['hello my name is John']
```

[即将推出](https://github.com/ClickHouse/ClickHouse/pull/99357)的 `unicodeWord` tokenizer 会以一致、默认的方式切分 ASCII 字符，并把每个非 ASCII 的 Unicode 字符切成独立 token。这为不以空白分隔的词的语言（如中文、日文、韩文等）提供了基础分词支持。

```sql
'Hello世界' -> ['Hello', '世', '界']
```

所有可用的 tokenizer 都列在 [system.tokenizers](https://clickhouse.com/docs/operations/system-tables/tokenizers) 里，不过该表也列出了现已弃用的 bloom filter 索引 `tokenbf_v1` 和 `ngrambf_v1`——由于它们不如文本索引通用、性能更差、也更难用，已不再推荐。

索引已就绪，现在看如何在搜索查询里使用它。

## 在查询中使用文本索引

大家一直在等的部分！既然已经在某列上建好索引，就灌一些数据进去，试着搜点文本吧！

虽然 `=`、`IN`、`LIKE` 这类常见字符串搜索函数（完整列表在后面）会默认利用文本索引，但我们推荐使用新的文本搜索函数 `hasAnyTokens` 和 `hasAllTokens` 以获得最佳结果。

### 使用推荐的搜索函数

[hasAnyTokens](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasAnyTokens) 与 [hasAllTokens](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasAllTokens) 分别对给定 token 中的任一个或全部进行匹配。这两个函数是为文本索引量身定制的，而且因为它们没有需要维护的遗留行为，默认就能使用文本索引的全部新特性，例如 preprocessor。

这两个函数接受搜索 token 的方式有两种：作为字符串时，会用与索引列相同的 preprocessor 和 tokenizer 做预处理与分词；作为已处理 token 的数组时，搜索前不会再做预处理/分词。

### 示例 —— token 搜索

建表、灌数据并建索引。

```sql
CREATE TABLE articles
(
    key    UInt64,
    str    String,
    INDEX  text_idx(str) TYPE text(tokenizer = 'splitByNonAlpha', preprocessor = lower(str))
)
ENGINE = MergeTree
ORDER BY key;

INSERT INTO articles VALUES
    (1, 'ClickHouse is FAST'),
    (2, 'fast cars and SLOW trains'),
    (3, 'The Quick Brown Fox'),
    (4, 'CLICKHOUSE is Scalable');
```

以字符串形式传入时，`hasAny/AllTokens` 会先做预处理与分词再搜索。

```sql
SELECT key, str
FROM articles
WHERE hasAnyTokens(str, 'ClickHouse');

-- Result:
-- ┌─key─┬─str───────────────────┐
-- │   1 │ ClickHouse is FAST    │
-- │   4 │ CLICKHOUSE is Scalable│
-- └─────┴───────────────────────┘

SELECT key, str
FROM articles
WHERE hasAllTokens(str, 'clickhouse FaSt');

-- Result:
-- ┌─key─┬─str────────────────┐
-- │   1 │ ClickHouse is FAST │
-- └─────┴────────────────────┘
```

使用数组重载时，token **不会**被预处理、**不会**被分词，搜索直接用数组里的字符串原样进行。

```sql
-- Notice that while 'slow' matches (since 'SLOW' was stored as 'slow' in the index), 'FAST' in row 1 does not match, despite matching the un-pre-processed text in the column, since it was stored in the index as 'fast' and 'FAST' != 'fast'.
SELECT key, str
FROM articles
WHERE hasAnyTokens(str, ['FAST', 'slow']);

-- Result:
-- ┌─key─┬─str───────────────────────┐
-- │   2 │ fast cars and SLOW trains │
-- └─────┴───────────────────────────┘

-- The below example only matches because the format of the input tokens is the same as that of the preprocessed and tokenized index rows.
SELECT key, str
FROM articles
WHERE hasAllTokens(str, ['quick', 'fox']);

-- Result:
-- ┌─key─┬─str─────────────────┐
-- │   3 │ The Quick Brown Fox │
-- └─────┴─────────────────────┘
```

上面这些例子的 fiddle 链接：[https://fiddle.clickhouse.com/6bde1e09-4ef7-41f6-844f-7c2386a48399](https://fiddle.clickhouse.com/6bde1e09-4ef7-41f6-844f-7c2386a48399)

注意，以字符串形式提供时，搜索 token 不必与原始列中的文本格式相同——这允许大小写与重音不敏感的搜索、对 HTML 做搜索而不必处理标签，以及许多其他灵活的搜索方式，而且都不需要修改原始数据，返回的仍是最初的形态！

### 示例 —— 部分匹配

`ngrams` tokenizer 在建索引时把文本拆成重叠的字符序列，从而支持部分词与子串匹配。这在搜索技术术语、产品名或标识符时特别有用——用户可能只知道词的一部分。

建表、灌数据并建索引。

```sql
CREATE TABLE packages
(
    key    UInt64,
    str    String,
    INDEX  text_idx(str) TYPE text(tokenizer = 'ngrams', preprocessor = lower(str))
)
ENGINE = MergeTree
ORDER BY key;
INSERT INTO packages VALUES
    (1, 'ClickHouse - fast OLAP database'),
    (2, 'PostgreSQL - advanced relational database'),
    (3, 'Elasticsearch - distributed search engine'),
    (4, 'ClickHouse Cloud - serverless ClickHouse');
```

搜索包含部分词的行 —— `'elastic'` 会匹配 `'Elasticsearch'`，`'house'` 会匹配两行 `'ClickHouse'`。

```sql
SELECT key, str
FROM packages
WHERE hasAnyTokens(str, 'elastic house');
-- Result:
-- ┌─key─┬─str───────────────────────────────────────┐
-- │   1 │ ClickHouse - fast OLAP database           │
-- │   3 │ Elasticsearch - distributed search engine │
-- │   4 │ ClickHouse Cloud - serverless ClickHouse  │
-- └─────┴───────────────────────────────────────────┘
```

用 `hasAllTokens` 要求多个部分 token 同时存在。

```sql
SELECT key, str
FROM packages
WHERE hasAllTokens(str, 'postgres sql');
-- Result:
-- ┌─key─┬─str─────────────────────────────────────────┐
-- │   2 │ PostgreSQL - advanced relational database   │
-- └─────┴─────────────────────────────────────────────┘
```

注意 ngrams 索引比 `splitByNonAlpha` 这类基于词的索引更大，在索引扫描阶段也可能产生更多假阳性（尽管查询结果始终精确）。最好只在确实需要部分词匹配时使用，而不是把它当默认选择。

### 示例 —— 数组数据

`array` tokenizer 对本身就是 `Array(String)` 类型的列是天然之选——每个数组元素变成一个 token，不需要 preprocessor。这对以规范数组形式存储的标签类数据是理想选择，而且重要的是，它把 `'machine learning'`、`'distributed systems'` 这类多词标签保留为原子 token，而 `splitByNonAlpha` 这类基于空白的 tokenizer 会把它们拆散。

建表、灌数据并建索引。

```sql
CREATE TABLE job_listings
(
    key  UInt64,
    tags Array(String),
    INDEX text_idx(tags) TYPE text(tokenizer = 'array')
)
ENGINE = MergeTree
ORDER BY key;
INSERT INTO job_listings VALUES
    (1, ['rust', 'distributed systems', 'database']),
    (2, ['golang', 'machine learning', 'distributed systems']),
    (3, ['rust', 'machine learning', 'data engineering']),
    (4, ['python', 'data engineering', 'database']);
```

用 `hasAnyTokens` 找出带有任意一个指定标签的职位。

```sql
SELECT key, tags
FROM job_listings
WHERE hasAnyTokens(tags, ['rust', 'golang']);
```

```shell
-- Result:
-- ┌─key─┬─tags───────────────────────────────────────────────┐
-- │   1 │ ['rust','distributed systems','database']          │
-- │   2 │ ['golang','machine learning','distributed systems']│
-- │   3 │ ['rust','machine learning','data engineering'].    │
-- └─────┴────────────────────────────────────────────────────┘
```

用 `hasAllTokens` 找出必须同时具备全部指定标签的职位。

```sql
SELECT key, tags
FROM job_listings
WHERE hasAllTokens(tags, ['machine learning', 'distributed systems']);
```

```shell
-- Result:
-- ┌─key─┬─tags───────────────────────────────────────────────┐
-- │   2 │ ['golang','machine learning','distributed systems']│
-- └─────┴────────────────────────────────────────────────────┘
```

因为这些标签本来就是规范组织成数组的，`hasAnyTokens` 和 `hasAllTokens` 的数组重载在这里是自然选择——搜索 token 直接以数组传入，不做预处理也不做分词，与被索引的元素精确匹配。但要留意搜索 token 的大小写：由于我们完全没有对列数据做预处理，只有与输入大小写一致的 token 才会匹配。如果你知道数据已经是小写，那没问题，但仍要小心只搜小写的标签。

看完上面的例子，可能会有一个问题：既然数据已经是数组且已分好词，为什么还要费力加文本索引？答案当然是性能。下面是在一张相对较小的 1000 万行表上加文本索引所获得加速的例子。

```sql
-- Create table
CREATE TABLE job_listings
(
    `key` UInt64,
    `tags` Array(String)
)
ENGINE = MergeTree
ORDER BY key;
```

```sql
-- Insert 10 million rows of random arrays of 5 strings
INSERT INTO job_listings SELECT
    number,
    arrayMap(x -> (['rust', 'distributed systems', 'database', 'golang', 'machine learning', 'data engineering', 'python'][(rand((number * 7) + x) % 7) + 1]), range(5))
FROM numbers(10000000);

10000000 rows in set. Elapsed: 13.501 sec. Processed 10.00 million rows, 80.00 MB (740.71 thousand rows/s., 5.93 MB/s.)
Peak memory usage: 383.27 MiB.
```

```sql
-- Search without an index
SELECT count()
FROM job_listings
WHERE has(tags, 'machine learning');

   ┌─count()─┐
1. │ 5373152 │ -- 5.37 million
   └─────────┘

1 row in set. Elapsed: 0.198 sec. Processed 10.00 million rows, 1.02 GB (50.49 million rows/s., 5.13 GB/s.)
Peak memory usage: 50.27 MiB.
```

```sql
-- Add an index using ALTER TABLE
ALTER TABLE job_listings
    (ADD INDEX text_idx tags TYPE text(tokenizer = 'array') GRANULARITY 100000000);
```

```sql
-- Materialize the index on existing data, this takes a while but is a one-time op
ALTER TABLE job_listings
    (MATERIALIZE INDEX text_idx)
SETTINGS mutations_sync = 2;
```

```sql
-- Search with the index, achieving a speedup of more than 7x!
SELECT count()
FROM job_listings
WHERE hasAllTokens(tags, ['machine learning']);

   ┌─count()─┐
1. │ 5373152 │ -- 5.37 million
   └─────────┘

1 row in set. Elapsed: 0.027 sec. Processed 10.00 million rows, 10.00 MB (368.23 million rows/s., 368.23 MB/s.)
Peak memory usage: 5.42 MiB.
```

### 其他支持的函数

除了 `hasAnyTokens` 和 `hasAllTokens`，文本索引还能加速不少其他函数，不过这些函数早于索引出现，且不支持 preprocessor 表达式：

* **`=`** —— 整值精确匹配；只在 `array` tokenizer 下有用
* **`IN`** —— 同上，但支持多个词项
* **`LIKE` / `match`** —— 模式匹配；只在 `splitByNonAlpha`、`ngrams` 或 `sparseGrams` 下工作，且仅在能从模式中抽出完整 token 时有效（例如 `'% clickhouse %'` 可以，而 `'%clickhouse%'` 不行；`'%word1 word2 word3%'` 这种查询会用索引搜 `'word2'`，然后对匹配行回退到暴力搜索来匹配模式的其余部分。）
* **`startsWith` / `endsWith`** —— 与 `LIKE` 相同的 token 抽取要求，如果函数能抽出完整词就能受益于索引，例如 `startsWith(col, word1, word2)` 会用索引搜 `word1`，然后对模式其余部分回退到暴力搜索。不过 `startsWith(col, word1 word2)`（注意中间是空格！）两个词都会用索引。
* **`hasToken` / `hasTokenOrNull`** —— 匹配单个已分好词的 token；不会对 needle 分词，也不支持 preprocessor
* **`has`** —— 匹配 `Array(String)` 列中的单个 token
* **`mapContains` / `mapContainsKey`** —— 匹配 map 的键；需要在 `mapKeys(map)` 上建索引
* **`mapContainsValue`** —— 匹配 map 的值；需要在 `mapValues(map)` 上建索引
* **`mapContainsKeyLike` / `mapContainsValueLike`** —— 对 map 的键/值做模式匹配
* **`map['key'] = value`** —— 如果索引定义在 `mapKeys` 或 `mapValues` 上则会被使用

完整细节见[文档](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes#using-a-text-index)。函数与索引支持关系的图见[这一页](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#functions-support)。注意取反类函数（`!=`、`NOT IN`、`NOT LIKE`）不被文本索引支持，因为它只跟踪表中确实存在的词/posting list。

现有功能就讲到这里，接下来看看文本索引的后续计划。

## 接下来

我们还没做完。我们正在做的工作包括：支持对 JSON 列建索引、更快的 `LIKE` 与正则模式求值、改进的文本处理，以及短语搜索——那时索引不仅知道某个 token 是否出现在某行，还知道它出现在哪里。

看完了后续计划，再看看新文本索引现在就能交付什么，以及它对 ClickHouse Cloud 用户意味着什么。

## 这对 ClickHouse Cloud 用户意味着什么

经过多轮迭代和大量性能工作，ClickHouse 中的文本索引现在无论数据存在本地磁盘还是对象存储上，都能交付同样高性能的全文搜索。

新索引布局偏好顺序访问模式，并让许多谓词可以直接由索引解答，而不需要从磁盘读取被索引的文本列。

在 ClickHouse Cloud 里，新索引受益于支撑其他大规模负载的同一套架构。[Parallel replicas](https://clickhouse.com/blog/clickhouse-parallel-replicas) 可以把全文查询扇出到许多节点，[分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)把热点索引数据留在计算节点附近，共享对象存储则让所有节点访问同一批索引文件，无需重排数据。

结果是，全文搜索的扩展方式和 ClickHouse Cloud 的其他部分一样：加节点，查询就变快。

敬请期待基准测试文章——我们会把新文本索引与传统文本搜索引擎对比，并说明它为什么能在文本密集负载上取代旧的基于 Bloom filter 的方案。

## 总结

- **瓶颈是延迟不是带宽**：对象存储的吞吐很好，但每次访问都要付一次往返。设计目标因此从「索引尽量小」变成「每次查找的随机访问次数尽量少」——这也是 FST 被有序分块 + sparse index 取代的根本原因。
- **三个文件各司其职**：`text_idx.idx`（稀疏索引，常驻内存）、`text_idx.dct.idx`（字典块，front-coding 压缩）、`text_idx.pst.idx`（posting list）。查找就是「内存二分 → 顺扫一块 → 读一条 posting list」三跳。
- **posting list 分三档表示**：>12 行用 Roaring bitmap，7–12 行用 VarInt，≤6 行直接内联进字典项。这不是微优化——真实语料里 90%+ 的 token 落在最后一档，直接省掉了文件间接寻址。
- **direct read 的适用面比想象中窄**：只有 `hasToken`、`hasAnyTokens`、`hasAllTokens` 能保证「索引 token 与搜索值精确对应」。`LIKE` 之类会退回 hint 模式，且是否用索引由基数估算（默认阈值 20%）决定，可以通过 `TextIndexUseHint` / `TextIndexDiscardHint` 观察。
- **容易踩的坑**：`text_idx` 只跟踪「存在」的关系，所以 `!=`、`NOT IN`、`NOT LIKE` 用不上索引；数组重载不做预处理，大小写必须自己对齐；`ngrams` 索引更大、假阳性更多，别当默认选择。
