# ClickHouse 引入倒排索引

> 原文标题：Introducing Inverted Indices in ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-search-with-inverted-indices
> 发布日期：2023-02-02

---

## 核心要点

- ClickHouse v23.1 引入倒排索引的实验性支持（`allow_experimental_inverted_index = true`），代码由 IBM 在约六个月里开发并贡献。
- 倒排索引把文本切成词元，为每个词元维护「包含它的行号列表」（posting list），从而把 `LIKE '%wind%'`、`hasToken()` 这类搜索从全表扫描变成按词定位。
- 字典用最小化的 FST（有限状态转换器）存储以压掉公共前缀，倒排表用 roaring bitmap 压缩；两者都是为了让索引本身足够小、常驻 CPU cache。
- 在 2870 万条 Hacker News 评论上，`hasToken` 查询耗时从 0.843 秒降到 0.248 秒，约 3.4 倍加速，扫过的 granule 从 3528 个降到 554 个。
- 倒排索引实现为二级索引、粒度是 part；两个 part 合并时会为新 part 从头重建索引，因此写入与合并会承担额外的建索引开销。
- 当前版本还没有停用词、词干还原、TF-IDF 排序和位置信息，因此短语查询与相关性排序暂不可用。

## 导读

全文检索向来是 ClickHouse 的短板：像 `LIKE '%wind%'` 这样的查询只能逐行比对，耗时随表大小线性增长。v23.1 引入的倒排索引改变了这一点——它在写入时把文本切成词元并建立「词→行号」的映射，查询时先用索引跳到可能命中的 granule，再回表验证。这篇文章从一张四行的小表讲起，逐层拆开字典（FST）、倒排表（roaring bitmap）和磁盘布局三块设计，最后用 2870 万条 Hacker News 评论实测加速效果。读完你能判断倒排索引适合什么查询、什么时候用不上它，以及实验阶段需要注意哪些限制。

---

## 引言

经过长时间的开发，ClickHouse v23.1 交付了一个备受期待的特性——[倒排索引的实验性支持](https://github.com/ClickHouse/ClickHouse/pull/38667)。这篇博客不仅会探讨社区为何对倒排索引如此兴奋，也会详细讨论倒排索引在 ClickHouse 中是如何工作的。特别感谢 IBM，他们在过去六个月里开发并贡献了倒排索引的代码。

## 倒排索引

倒排索引是几十年前发明的，但正是因为 Google 这样的搜索引擎，大多数人才会每天多次与倒排索引打交道——通常并不知道它的存在。倒排索引是那个核心数据结构，让在海量文本文档集合中进行快速而强大的搜索成为可能。倒排索引的基本思想是：建立一份「词项」的数据库，并为每个词项记录包含它的文档指针。

我们来看一个只有四篇文档的小例子，以便更好地理解倒排索引如何工作。

```sql
CREATE TABLE docs
(
    `key` UInt64,
    `doc` String
)
ENGINE = MergeTree()
ORDER BY key;

INSERT INTO docs VALUES
    (0, 'Sail against the wind'),
    (1, 'Wait and see'),
    (2, 'Sail the seven seas'),
    (3, 'See how the wind blows');
```

要找出所有包含词项 "wind" 的文档，我们可以写下面这条 SQL：

```sql
SELECT *
FROM docs
WHERE doc LIKE '%wind%';

┌─key─┬─doc────────────────────┐
│   0 │ Sail against the wind  │
│   3 │ See how the wind blows │
└─────┴────────────────────────┘

2 rows in set. Elapsed: 0.006 sec.
```

正如预期，这条查询返回了第一篇和最后一篇文档。但它很快就会变得昂贵：我们必须检查 "doc" 列的每一行是否匹配搜索词，这意味着搜索的运行时随表大小成正比增长。为了避免这一点，我们在 `doc` 列上创建一个倒排索引。由于倒排索引仍处于实验状态，我们先要启用它。等倒排索引 GA 之后，这一步就会变得多余。

```sql
SET allow_experimental_inverted_index = true;

ALTER TABLE docs ADD INDEX inv_idx(doc) TYPE inverted;

ALTER TABLE docs MATERIALIZE INDEX inv_idx;
```

创建索引时，ClickHouse 会把 "docs" 列里的每篇文档切分成一组词项。默认按空白字符切分，也可以把文本切分成 [n-gram](https://clickhouse.com/docs/en/sql-reference/functions/splitting-merging-functions/#ngrams)。生成的索引在概念上大致如下：

| 字典（词项） | 倒排表（Posting Lists） |
| --- | --- |
| and | 1 |
| against | 0 |
| blows | 3 |
| how | 3 |
| Sail | 0, 2 |
| See | 3 |
| see | 1 |
| seas | 1 |
| seven | 2 |
| the | 0, 2, 3 |
| Wait | 1 |
| wind | 0, 3 |

可以看到，倒排索引把每个词项与「postings」（即包含该词项的文档所在行的位置）关联起来。

> 💡 **译注**：注意表里 `Sail` 和 `see`/`See` 是分开的两条——默认切分只按空白字符，不做大小写归一。所以原例子中 `'Sail'` 首字母大写只匹配到第 0、2 篇，而 `see` 只因出现在 `'Wait and see'` 的句尾才成为独立词项。想做到大小写无关，得在索引列上套 `lower()`，这正是后面 Hacker News 例子里 `comment_idx(lower(comment))` 的写法。

倒排索引里的字典通常会以某种方式组织，以便能快速找到词项。最简单的做法是按字母序存储词项并对查找使用二分搜索。与此不同，ClickHouse 把字典存储为有限状态转换器（FST）。我们下面会详细讨论 FST。它们的主要优势是能轻易去掉冗余，例如相邻词项之间共享的前缀。这既减少了字典的内存占用，也提升了整体吞吐。

字典还有一些目前尚不支持、但未来可能加入的有趣扩展：

- 去除没有语义权重的停用词，例如 "a"、"and"、"the" 等；
- 词形还原与词干提取，这类语言相关技术可以把单词归约到语言学上的词根，例如 "walking" 变成 "walk"，"went" 变成 "go"，"driving" 变成 "drive" 等。

ClickHouse 还以压缩格式（更具体地说是 "roaring bitmap"）存储倒排表，目的是降低它们的内存消耗。我们下面会深入一点讨论倒排表的压缩。在最初的倒排索引版本里，倒排表指向的是文档所在的行位置。未来可能会扩展出额外的元数据，例如：

- 给每条 posting 附带文档频率计数，表示该词项在文档中出现了多少次。这类信息能让我们计算词频/逆文档频率（TF-IDF），它对[搜索结果排序](https://monkeylearn.com/blog/what-is-tf-idf/)很有用。
- 词级 posting，即词项在文档内的精确位置。这类数据可以回答短语查询——用户搜的不是单个词项，而是多个连续词项（一个「短语」）。

如果我们重新执行查询，它会自动使用索引：

```sql
SELECT * from docs WHERE doc LIKE '%wind%';

┌─key─┬─doc────────────────────┐
│   0 │ Sail against the wind  │
│   3 │ See how the wind blows │
└─────┴────────────────────────┘

2 rows in set. Elapsed: 0.007 sec.
```

我们可以用 `EXPLAIN indexes = 1` 确认索引确实被用上了：

```sql
EXPLAIN indexes = 1
SELECT * from docs WHERE doc LIKE '%wind%';

┌─explain─────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY)) │
│   ReadFromMergeTree (default.docs)          │
│   Indexes:                                  │
│     PrimaryKey                              │
│       Condition: true                       │
│       Parts: 1/1                            │
│       Granules: 1/1                         │
│     Skip                                    │
│       Name: inv_idx                         │
│       Description: inverted GRANULARITY 1   │
│       Parts: 1/1                            │
│       Granules: 1/1                         │
└─────────────────────────────────────────────┘

12 rows in set. Elapsed: 0.006 sec.
```

## 倒排表

我们先讨论倒排表是怎么存的。从上面的例子可以看到，一个倒排表内部的 postings（行号）是单调递增的。此外，真实世界数据里的词项分布通常高度倾斜：大多数词项只出现在少量文档中，而少数词项出现在大量文档里。传统的倒排索引实现利用这两个性质，把倒排表用[增量编码](https://en.wikipedia.org/wiki/Delta_encoding)与 [Golomb（或 Golomb-Rice）编码](https://en.wikipedia.org/wiki/Golomb_coding)结合起来压缩。这种压缩能获得极高的压缩率，但压缩与解压会变得[相当慢](https://dl.acm.org/doi/10.5555/1012294.1012301)。

[现代倒排表压缩格式](https://dl.acm.org/doi/10.1145/3035918.3064007)能在压缩/解压性能与压缩率之间取得更好的平衡。ClickHouse 的倒排索引用的是目前最先进的 [roaring bitmaps](https://roaringbitmap.org/) 格式来压缩倒排表。这个格式的核心思想是把 postings 表示成一个位图（例如 `[3, 4, 7]` 变成 `[00011001]`），再把这些位图切成块，存进专门的容器里。

Roaring bitmaps 存储的是排好序的 32 位整数列表，即最大值约为 42 亿。所有可能整数的范围会被切成等长的、每段 `2^16` 个整数的区间。同一个块里的所有整数共享高 16 位，而低 16 位则依据该区间内数值分布情况存进专门的容器。可用的容器类型包括数组（用于稀疏分布的值）、位图（用于稠密分布的值）和游程编码（RLE，用于存在长连续值区段的数据）。一个按高 16 位排序的「容器数组」充当进入容器列表的入口。这个结构通常小到足以放进 CPU cache。

在倒排索引的语境下，能快速合并与求交两个倒排表也很重要。当用户搜索多个词项的析取（OR）或合取（AND）时就需要它，例如 `SELECT * from docs WHERE doc IN ('wind', 'blows', 'sail')`。roaring bitmaps 在这方面特别擅长，因为它为任意两种容器类型的组合都提供了优化过的并集与交集算法。关于 roaring bitmaps 的更多细节，可参阅[这篇论文](https://dl.acm.org/doi/10.1002/spe.2402)。

## 字典压缩

既然我们已经仔细看过倒排表，接下来把注意力转向字典的压缩。ClickHouse 中的倒排索引用有限状态转换器（FST）来表示字典。大多数人可能对 FST 并不熟悉，但很多人知道[有限状态机](https://en.wikipedia.org/wiki/Finite-state_machine)。这类自动机有一组状态和一组状态之间的转移，根据最终落在接受状态还是非接受状态，它接受或拒绝一个输入。FST 的工作方式类似，区别在于状态转移不仅消耗输入，还会产生输出。正因如此，FST 成了计算语言学中在两种语言之间做转换的常用工具。

在 ClickHouse 的倒排索引里，FST 把词项「转换」为倒排表的偏移量。上例中的 FST 接受词项 "See"、"see"、"seas"、"seven" 和 "wind"。倒排表偏移量通过累加每次转移的输出算出。例如词项 "seas" 产生偏移 4 + 5 = 9。图中展示的是一个压缩后的 FST，其中公共子串已用[这里](https://link.springer.com/chapter/10.1007/3-540-44674-5_18)介绍的技术去掉。

## 磁盘布局

在真实数据集上演示倒排索引之前，我们先快速讨论一下它的构建过程与磁盘布局。

倒排索引的构建又叫「inversion」，是一个 CPU 密集、耗时的操作。ClickHouse 中的倒排索引实现为二级索引，因此它以 part 为粒度存在。在当前实现下，合并两个 part 时会在新 part 上从头重建倒排索引。未来也许可以用更轻量的增量索引维护来优化——直接合并两个已有索引。目前，代码在限制索引创建成本上是花了心思的。在各种可能的[索引构建方法](https://onlinelibrary.wiley.com/doi/10.1002/asi.10268)中，ClickHouse 采用的策略（"single-pass in-memory inversion"，单遍内存内倒排）具有以下特点：

- 单遍迭代底层列数据（而不是需要两遍）；
- 处理数据的一个可配置块（而不是按底层列大小分配内存）；
- 直接构建索引（而不是先写中间文件到磁盘、再在后处理步骤里合并）。

生成的倒排索引是分段的，即由多个更小的子索引组成。每个段对应原始列中一段连续的行范围。行范围可以大小不同，但其大致大小可以通过参数 `max_digestion_size_per_segment` 控制。

一个 part 的索引存为三个文件。

元数据文件是一个段描述符数组，每个描述符包含唯一的段 id、起始行 id、字典偏移量和倒排表偏移量。起始行 id 表示该段的起始行，而字典偏移量与倒排表偏移量则指向当前段在倒排表文件和字典文件中各部分的起始位置。

倒排表文件包含所有段的倒排表。一个段可以有多个倒排表，因为它可以有多个词项。从元数据文件出发，我们可以用倒排表偏移量跳到某个段的第一张倒排表。但由于段内可能有多个词项，我们还需要在段内找到正确的那一张倒排表。

这正是字典文件的用途。它以最小化 FST 的形式保存每个段的字典（以及字典大小）。索引查找时，ClickHouse 会用字典和元数据文件里的倒排表偏移量跳到正确的 FST 和该段倒排表的起点，然后用字典文件里的 FST 算出从该段倒排表起点到实际那张倒排表的偏移量，最后把它解压。由于这种架构，倒排索引从不会被完整读入内存；每次只读取元数据文件、字典文件和倒排表文件的一小部分。

{{< figure src="/images/posts/clickhouse/blog-0356-clickhouse-search-with-inverted-indices/01-flow.svg" caption="一次倒排索引查找的四步：SQL 里的词元先经最简化 FST 换成偏移量，再用偏移量定位到 roaring bitmap 压缩的倒排表解出行号，最后折成 granule 掩码，只读少数 granule。" >}}

## 一个真实世界的例子

最后，是时候演示倒排索引了。我们使用 Hacker News 数据集，其中包含发布在 [Hacker News](https://news.ycombinator.com/) 上的 2870 万条评论。先导入数据：

```sql
CREATE TABLE hackernews
(
    `id` UInt64,
    `deleted` UInt8,
    `type` String,
    `author` String,
    `timestamp` DateTime,
    `comment` String,
    `dead` UInt8,
    `parent` UInt64,
    `poll` UInt64,
    `children` Array(UInt32),
    `url` String,
    `score` UInt32,
    `title` String,
    `parts` Array(UInt32),
    `descendants` UInt32
)
ENGINE = MergeTree
ORDER BY (type, author);

INSERT INTO hackernews
    SELECT * FROM s3(
        'https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.parquet',
        'Parquet',
        'id UInt64,
         deleted UInt8,
         type String,
         by String,
         time DateTime,
         text String,
         dead UInt8,
         parent UInt64,
         poll UInt64,
         kids Array(UInt32),
         url String,
         score UInt32,
         title String,
         parts Array(UInt32),
         descendants UInt32');
```

要找出有多少条评论提到 "ClickHouse"，我们可以执行：

```sql
SELECT count(*)
FROM hackernews
WHERE hasToken(lower(comment), 'ClickHouse');

┌─count()─┐
│     516 │
└─────────┘

1 row in set. Elapsed: 0.843 sec. Processed 28.74 million rows, 9.75 GB (34.08 million rows/s., 11.57 GB/s.)
```

在我的机器上，这条查询耗时 0.843 秒完成。现在我们在 "comment" 列上创建一个倒排索引。注意我们是对小写后的评论建索引，以便找到与大小写无关的词项。

```sql
ALTER TABLE hackernews ADD INDEX comment_idx(lower(comment)) TYPE inverted;
ALTER TABLE hackernews MATERIALIZE INDEX comment_idx;
```

索引的物化会花上一段时间（要确认索引是否已创建，可以查系统表 `system.data_skipping_indices`）。我们再次执行查询：

```sql
SELECT count(*)
FROM hackernews
WHERE hasToken(lower(comment), 'clickhouse');

┌─count()─┐
│    1145 │
└─────────┘

1 row in set. Elapsed: 0.248 sec. Processed 4.54 million rows, 1.79 GB (18.34 million rows/s., 7.24 GB/s.)

EXPLAIN indexes = 1
SELECT count(*)
FROM hackernews
WHERE hasToken(lower(comment), 'clickhouse')

┌─explain─────────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY))     │
│   Aggregating                                   │
│     Expression (Before GROUP BY)                │
│       Filter (WHERE)                            │
│         ReadFromMergeTree (default.hackernews)  │
│         Indexes:                                │
│           PrimaryKey                            │
│             Condition: true                     │
│             Parts: 4/4                          │
│             Granules: 3528/3528                 │
│           Skip                                  │
│             Name: comment_idx                   │
│             Description: inverted GRANULARITY 1 │
│             Parts: 4/4                          │
│             Granules: 554/3528                  │
└─────────────────────────────────────────────────┘
```

这比没有索引时快了约 3.4 倍！我们也可以搜索多个词项中的一个或全部，即析取或合取：

```sql
SELECT count(*)
FROM hackernews
WHERE multiSearchAny(lower(comment), ['oltp', 'olap']);

┌─count()─┐
│    2177 │
└─────────┘

1 row in set. Elapsed: 0.482 sec. Processed 8.84 million rows, 3.47 GB (18.34 million rows/s., 7.19 GB/s.)

SELECT count(*)
FROM hackernews
WHERE hasToken(lower(comment), 'avx') AND hasToken(lower(comment), 'sve');

┌─count()─┐
│      22 │
└─────────┘

1 row in set. Elapsed: 0.240 sec. Processed 663.55 thousand rows, 272.44 MB (2.77 million rows/s., 1.14 GB/s.)
```

希望将来会有一个专门的函数，类似 `multiSearchAny()`，可以一次搜索多个用 AND 连接的词项。

至此，我们结束了这篇关于 ClickHouse 倒排索引的博客。我们很乐意听到你的反馈，例如你使用倒排索引的经验，或对未来扩展的想法。

## 总结

- **倒排索引解决的是「子串/词元搜索要扫全表」的问题。** 没有索引时 `LIKE '%wind%'` 必须逐行比对，耗时随表大小线性增长；有了索引，查询先用字典定位词项、再按行号跳到可能的 granule，扫描量从 3528/3528 降到 554/3528。
- **两处压缩各司其职。** 字典用最小化 FST 压掉相邻词项的公共前缀，倒排表用 roaring bitmap 按分布选数组/位图/RLE 容器；目的都是让索引本身小到能放进 CPU cache，而不是追求极致压缩率（Golomb 系列压缩率更高但太慢）。
- **它是二级索引，粒度是 part。** 建索引要 `MATERIALIZE INDEX` 并等待完成，合并 part 时会在新 part 上重建而不是增量合并，因此写入和后台合并都有额外 CPU 开销。
- **默认切分不归一。** 切分只按空白字符，`Sail` 与 `sail` 是两个词项；要做大小写无关的搜索，索引表达式上必须套 `lower()`，查询侧同样要 `lower()`（如 `hasToken(lower(comment), 'clickhouse')`）。
- **当前版本的边界：** 没有停用词表、没有词干提取、没有词频（所以做不了 TF-IDF 排序）、没有词位置（所以做不了短语查询）；多词项 AND 只能写成多个 `hasToken()` 串联，尚无类似 `multiSearchAny()` 的合并函数。
- **实验阶段需显式开启。** v23.1 起要 `SET allow_experimental_inverted_index = true`（该开关在 GA 后会取消），索引可用 `system.data_skipping_indices` 确认是否存在。
