# ClickHouse 25.1 版本发布

> 原文标题：ClickHouse Release 25.1
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-01
> 发布日期：2025-02-07
> 原文作者：ClickHouse

---

## 核心要点

- 25.1 共包含 **15 项新功能、36 项性能优化、77 个 bug 修复**。
- 并行 hash join 的 **probe 阶段改用单一共享两级哈希表**：合成查询从 0.521 s 降到 0.330 s（**快 36.66%**），TPC-H 的 `lineitem JOIN orders` 从 3.100 s 降到 2.112 s（**快 31.87%**），内存基本持平。
- 新增 `add_minmax_index_for_numeric_columns` 设置，一次性给表里所有数值列加 MinMax 跳过索引；实例里自动生成 9 个 `auto_minmax_index_*`，`CommentCount` 的索引把待扫 granule 从 3192 降到 **82**。
- 新增 `generateSerialID('name')` 实现分布式自增计数器（状态存在 Keeper 中），可批量取值，可并行、可跨节点使用，甚至能写进表定义的 `DEFAULT`。
- `Merge` 表引擎与 `merge` 表函数不再直接沿用第一张表的结构，而是把同名列**归一化成 `Variant` 类型**（如 `Variant(Array(String), String)`）。
- 两处易用性改动：向终端输出二进制格式（如 `FORMAT Parquet`）前会先询问 `[y/N]`；pretty 格式下过长的列名会自动截断显示。

## 导读

25.1 的主线是把上一版才默认化的并行 hash join 再往深处挖一层：这次动的是 probe 阶段，把「按线程散列到 N 张哈希表」改成「先并行填 N 张两级哈希表、再零成本合并成一张共享表」，从而省掉了 probe 时每个块都要重新路由的开销。第二个值得关注的是表级的 MinMax 索引开关，它把「逐列手写索引」变成一条表设置，代价是索引数量随数值列数线性增长。其余几项偏使用体验：分布式自增、Merge 表的 `Variant` 归一化、二进制格式的终端保护、列名截断。文中的性能数字都基于 32 vCPU / 128 GiB 的 m6i.8xlarge。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 25.1 包含 **15 项新功能** 🦃 **36 项性能优化** ⛸️ **77 个 bug 修复** 🏕️

在这个版本里，我们用两级哈希表加速了并行 hash join 算法，引入了表级的 MinMax 索引，改进了 Merge 表，加入了自增功能，以及更多内容！

## 新贡献者

特别欢迎 25.1 中所有的新贡献者！ClickHouse 社区的增长令人心生敬意，我们始终感谢那些让 ClickHouse 如此受欢迎的贡献。

以下是新贡献者的名字：

*Artem Yurov, Gamezardashvili George, Garrett Thomas, Ivan Nesterov, Jesse Grodman, Jony Mohajan, Juan A. Pedreira, Julian Meyers, Kai Zhu, Manish Gill, Michael Anastasakis, Olli Draese, Pete Hampton, RinChanNOWWW, Sameer Tamsekar, Sante Allegrini, Sergey, Vladimir Zhirov, Yutong Xiao, heymind, jonymohajanGmail, mkalfon, ollidraese*

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/4w7zWG7NoSY?si=7M9rgFGSW2vb6OXO" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_25.1/)。

## 更快的并行 hash join

### 由 Nikita Taranov 贡献

[并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join) 自 24.11 版本起就是[默认 join 策略](https://clickhouse.com/blog/clickhouse-release-24-11#parallel-hash-join-is-the-default-join-strategy)，并且已经是 ClickHouse [最快的](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5#imdb-large-join-runs)内存[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions) join 算法。不过，[正如承诺的那样](https://clickhouse.com/blog/clickhouse-release-24-05#cross-join-improvements)，我们在每个版本里都在用[一丝不苟的](https://clickhouse.com/docs/en/concepts/why-clickhouse-is-so-fast#meticulous-attention-to-detail)底层优化继续推进 join 性能。

在 24.7 版本中，我们改进了并行 hash join 的[哈希表内存分配](https://clickhouse.com/blog/clickhouse-release-24-07#faster-parallel-hash-join)。从 24.12 版本起，ClickHouse 能[自动判断](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering) join 查询中哪张表应该用于并行 hash join 的 `build 阶段`。在 25.1 中，我们还加速了该算法的 `probe 阶段`。

要理解这项改进，我们先简单解释一下 `build 阶段`和 `probe 阶段`过去是怎么工作的。下图说明了 ClickHouse 中并行 hash join 之前的机制（点击放大）：

<a href="/uploads/25_01_01_8cfbd11186.png" target="_blank"><img src="/uploads/25_01_01_8cfbd11186.png"/></a>

在算法的 ① **build 阶段**，右表的数据被切分，由 `N` 个处理线程并行处理，以并行填充 `N` 个哈希表实例。`N` 由 `max_threads` 设置控制，在我们的例子里是 `4`。每个处理线程运行一个循环：

1. 从右表加载下一个尚未处理的块。
2. 对每一行的 join key 应用 `instance hash function`（图中蓝色），再把结果对线程数取模，确定目标哈希表实例。
3. 对 join key 应用 `insert hash function`（图中黄色），把结果作为键，② 把行数据插入选中的哈希表实例。
4. 从第 1 步重复。

在算法的 ③ **probe 阶段**，左表的数据被切分，由 `N` 个处理线程并行处理（同样，`N` 由 `max_threads` 设置控制）。每个处理线程运行一个循环：

1. 从左表加载下一个尚未处理的块。
2. 对每一行的 join key 应用 build 阶段用过的同一个 `instance hash function`（图中蓝色），再把结果对线程数取模，确定要查找的哈希表实例。
3. 对 join key 应用 build 阶段用过的同一个 `insert hash function`（图中黄色），用结果在选中的哈希表实例里 ④ 查找。
4. 如果查找成功且 join key 值匹配，⑤ 返回 join 后的行。
5. 从第 1 步重复。

上面描述的并行 hash join `build 阶段`通过并发填充多个哈希表来加速处理，使它比[非并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#hash-join) 更快——后者[依赖](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description)单个哈希表。

由于哈希表在并发插入时不是[线程安全](https://en.wikipedia.org/wiki/Thread_safety)的，非并行 hash join 会把所有插入操作[放在单线程上执行](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description)，当 join 查询涉及较大表时这会成为瓶颈。不过，哈希表在并发读取时是线程安全的，所以非并行 hash join 的 `probe 阶段`可以高效地并行读取单个哈希表。

相比之下，并行 hash join 的并发 `build 阶段`给上述 `probe 阶段`引入了额外开销：来自左表的输入块必须先被切分并路由到对应的哈希表实例。

为了解决这个问题，`probe 阶段`现在改用一个所有处理线程都能并发访问的共享哈希表，就像非并行 hash join 那样。这消除了切分输入块的需要，减少了开销，提高了效率。

下一张图说明了 ClickHouse 中并行 hash join 改进后的机制（点击放大）：

<a href="/uploads/25_01_02_cb04311596.png" target="_blank"><img src="/uploads/25_01_02_cb04311596.png"/></a>

① **build 阶段**仍然是并发执行的。但当 `max_threads` 设为 `N` 时，不再是并行填充 `N` 个独立的哈希表实例，而是改用 `N` 个[两级哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)实例。它们的 256 个 bucket 由 `N` 个处理线程并发填充，但方式是互不重叠的：

* 对**哈希表实例 #0**，线程只填 **bucket #0**、**bucket #`N`**、**bucket #(`N` * 2)**、……
* 对**哈希表实例 #1**，线程只填 **bucket #1**、**bucket #`N` + 1**、**bucket #(`N` * 2 + 1)**、……
* 对**哈希表实例 #2**，线程只填 **bucket #2**、**bucket #`N` + 2**、**bucket #(`N` * 2 + 2)**、……
* 对**哈希表实例 #3**，线程只填 **bucket #3**、**bucket #`N` + 3**、**bucket #(`N` * 2 + 3)**、……
* 以此类推……

为了实现这一点，每个处理线程运行一个循环：

1. 从右表加载下一个尚未处理的块。
2. 对每一行的 join key 应用 `insert hash function`（图中黄色），再把结果对 `256` 取模，确定目标 bucket 编号。
3. 把第 2 步得到的目标 bucket 编号对线程数取模，确定目标两级哈希表实例。
4. 用第 1 步 `insert hash function` 的结果作为键，② 把行数据插入选中两级哈希表实例的选中 bucket。
5. 从第 1 步重复。

在 build 阶段无重叠地填充 `N` 个两级哈希表实例的 bucket，使得之后能以常数时间 ③ 把这 `N` 个实例合并成一个共享的两级哈希表。之所以高效，是因为合并只需要把所有已填充的 bucket 放进一个新的两级哈希表容器，不需要跨 bucket 合并条目。

在 ④ **probe 阶段**，所有 `N` 个处理线程就可以像非并行 hash join 那样，并发地从这张共享两级哈希表读取。每个处理线程运行一个循环：

1. 从左表加载下一个尚未处理的块。
2. 对每一行的 join key 应用 build 阶段用过的同一个 `insert hash function`（图中黄色），再把结果对 256 取模，确定在共享两级哈希表中查找的 bucket 编号。
3. 在选中的 bucket 里执行 ⑤ 查找。
4. 如果查找成功且 join key 值匹配，⑥ 返回 join 后的行。
5. 从第 1 步重复。

注意，与之前的实现相比，build 和 probe 两个阶段现在各只用**一个**哈希函数，而不是两个。两级哈希表带来的间接寻址只需要轻量的取模运算。

为了展示新并行 hash join 的速度提升，我们先在一台 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存）上跑一个合成测试。

我们在 ClickHouse 24.12 上运行这条查询：

```sql
SELECT
    count(c),
    version()
FROM numbers_mt(100000000) AS a
INNER JOIN
(
    SELECT
        number,
        toString(number) AS c
    FROM numbers(2000000)
) AS b ON (a.number % 10000000) = b.number
SETTINGS join_algorithm = 'parallel_hash';
```

```
   ┌─count(c)─┬─version()──┐
1. │ 20000000 │ 24.12.1.27 │
   └──────────┴────────────┘

1 row in set. Elapsed: 0.521 sec. Processed 102.00 million rows, 816.00 MB (195.83 million rows/s., 1.57 GB/s.)
Peak memory usage: 259.52 MiB.
```

然后在 ClickHouse 25.1 上：

```sql
SELECT
    count(c),
    version()
FROM numbers_mt(100000000) AS a
INNER JOIN
(
    SELECT
        number,
        toString(number) AS c
    FROM numbers(2000000)
) AS b ON (a.number % 10000000) = b.number
SETTINGS join_algorithm = 'parallel_hash';
```

```
   ┌─count(c)─┬─version()─┐
1. │ 20000000 │ 25.1.3.23 │
   └──────────┴───────────┘

1 row in set. Elapsed: 0.330 sec. Processed 102.00 million rows, 816.00 MB (309.09 million rows/s., 2.47 GB/s.)
Peak memory usage: 284.96 MiB.
```

0.330 秒比 0.521 秒大约**快 36.66%**。

我们还在同一台机器上用 scaling factor 为 100 的 [TPC-H 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch)测试了速度提升。这些模拟批发供应商数据仓库的表是[按照官方文档](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch#data-generation-and-import)创建并加载的。

一条典型查询在 ClickHouse 24.12 上用 `lineitem` 和 `orders` 两表做 join。下面是热运行结果，其中热运行指连续三次运行中最快的一次：

```sql
SELECT
    count(),
    version()
FROM lineitem AS li
INNER JOIN orders AS o ON li.l_orderkey = o.o_orderkey
SETTINGS join_algorithm = 'parallel_hash';
```

```
   ┌───count()─┬─version()──┐
1. │ 600037902 │ 24.12.1.27 │
   └───────────┴────────────┘

1 row in set. Elapsed: 3.100 sec. Processed 750.04 million rows, 3.00 GB (241.97 million rows/s., 967.89 MB/s.)
Peak memory usage: 16.79 GiB.
```

现在换到 ClickHouse 25.1：

```sql
SELECT
    count(),
    version()
FROM lineitem AS li
INNER JOIN orders AS o ON li.l_orderkey = o.o_orderkey
SETTINGS join_algorithm = 'parallel_hash';
```

```
   ┌───count()─┬─version()─┐
1. │ 600037902 │ 25.1.3.23 │
   └───────────┴───────────┘

1 row in set. Elapsed: 2.112 sec. Processed 750.04 million rows, 3.00 GB (355.15 million rows/s., 1.42 GB/s.)
Peak memory usage: 16.19 GiB.
```

2.112 秒比 3.100 秒大约**快 31.87%**。

**敬请期待下一个版本以及再下一个版本中更多的 join 性能改进（你懂这个节奏的）！**

> 💡 **译注**：这次优化的核心是「让 probe 阶段不用再散列」。旧设计里 build 并行、probe 也得并行，但两者共享同一个前提——数据必须按线程归属被路由到对应的哈希表实例，于是左表的每个块都要先算一遍 `instance hash function` 再分发。新设计把这个路由**提前到写入时**：build 时线程按 bucket 编号认领互不重叠的 bucket，所以合并 N 张实例只需要把 bucket 原样搬过去，不需要跨桶归并；合并之后 probe 面对的是一张普通的两级哈希表，谁都能直接读。用常数时间合并换掉每个块的散列开销，这就是 30%+ 的来源。顺带一提，把两个哈希函数减到一个也是收益的一部分：两级结构本身提供了桶内再定位，外层那一次 `instance hash function` 就多余了。

## 表级别的 MinMax 索引

### 由 Smita Kulkarni 贡献

[MinMax 索引](https://clickhouse.com/docs/en/optimize/skipping-indexes#minmax)为每个块存储索引表达式的最小值和最大值。它对那些数据在某种程度上已排序的列很有用——[如果数据完全随机，它不会有效果](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#note-about-data-skipping-index)。

在 25.1 版本之前，我们需要为每一列单独指定这种索引类型。25.1 引入了 `add_minmax_index_for_numeric_columns` 设置，它会把索引应用到所有数值列。

我们用包含 5000 多万条问题、回答、标签等内容的 [StackOverflow 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/stackoverflow)来学习这个设置的用法。先创建一个叫 `stackoverflow` 的数据库：

```sql
CREATE DATABASE stackoverflow;
```

下面是没有应用 MinMax 索引的建表语句：

```sql
CREATE TABLE stackoverflow.posts
(
    `Id` Int32 CODEC(Delta(4), ZSTD(1)),
    `PostTypeId` Enum8('Question' = 1, 'Answer' = 2, 'Wiki' = 3, 'TagWikiExcerpt' = 4, 'TagWiki' = 5, 'ModeratorNomination' = 6, 'WikiPlaceholder' = 7, 'PrivilegeWiki' = 8),
    `AcceptedAnswerId` UInt32,
    `CreationDate` DateTime64(3, 'UTC'),
    `Score` Int32,
    `ViewCount` UInt32 CODEC(Delta(4), ZSTD(1)),
    `Body` String,
    `OwnerUserId` Int32,
    `OwnerDisplayName` String,
    `LastEditorUserId` Int32,
    `LastEditorDisplayName` String,
    `LastEditDate` DateTime64(3, 'UTC') CODEC(Delta(8), ZSTD(1)),
    `LastActivityDate` DateTime64(3, 'UTC'),
    `Title` String,
    `Tags` String,
    `AnswerCount` UInt16 CODEC(Delta(2), ZSTD(1)),
    `CommentCount` UInt8,
    `FavoriteCount` UInt8,
    `ContentLicense` LowCardinality(String),
    `ParentId` String,
    `CommunityOwnedDate` DateTime64(3, 'UTC'),
    `ClosedDate` DateTime64(3, 'UTC')
)
ENGINE = MergeTree
ORDER BY (PostTypeId, toDate(CreationDate), CreationDate);
```

现在来看一个给所有列都应用了 MinMax 索引的表。

```sql
CREATE TABLE stackoverflow.posts_min_max
(
   `Id` Int32 CODEC(Delta(4), ZSTD(1)),
   `PostTypeId` Enum8('Question' = 1, 'Answer' = 2, 'Wiki' = 3, 'TagWikiExcerpt' = 4, 'TagWiki' = 5, 'ModeratorNomination' = 6, 'WikiPlaceholder' = 7, 'PrivilegeWiki' = 8),
   `AcceptedAnswerId` UInt32,
   `CreationDate` DateTime64(3, 'UTC'),
   `Score` Int32,
   `ViewCount` UInt32 CODEC(Delta(4), ZSTD(1)),
   `Body` String,
   `OwnerUserId` Int32,
   `OwnerDisplayName` String,
   `LastEditorUserId` Int32,
   `LastEditorDisplayName` String,
   `LastEditDate` DateTime64(3, 'UTC') CODEC(Delta(8), ZSTD(1)),
   `LastActivityDate` DateTime64(3, 'UTC'),
   `Title` String,
   `Tags` String,
   `AnswerCount` UInt16 CODEC(Delta(2), ZSTD(1)),
   `CommentCount` UInt8,
   `FavoriteCount` UInt8,
   `ContentLicense` LowCardinality(String),
   `ParentId` String,
   `CommunityOwnedDate` DateTime64(3, 'UTC'),
   `ClosedDate` DateTime64(3, 'UTC')
)
ENGINE = MergeTree
PRIMARY KEY (PostTypeId, toDate(CreationDate), CreationDate)
ORDER BY (PostTypeId, toDate(CreationDate), CreationDate, CommentCount)
SETTINGS add_minmax_index_for_numeric_columns=1;
```

第一张表里，主键与排序键相同（未显式提供主键时主键默认取排序键）。这张表里我们用同样的主键，但把 `CommentCount` 加进了排序键，好让 MinMax 索引更有效。

这样我们就能写出更高效的查询，去过滤 `CommentCount`，以及和 `CommentCount` 相关的 `FavoriteCount` 和 `AnswerCount`。

我们可以通过运行下面这条查询来确认所有数值字段上都建了 MinMax 索引：

```sql
SELECT name, type, granularity
FROM system.data_skipping_indices
WHERE (database = 'stackoverflow') AND (`table` = 'posts_min_max');
```

```
┌─name───────────────────────────────┬─type───┬─granularity─┐
│ auto_minmax_index_Id               │ minmax │           1 │
│ auto_minmax_index_AcceptedAnswerId │ minmax │           1 │
│ auto_minmax_index_Score            │ minmax │           1 │
│ auto_minmax_index_ViewCount        │ minmax │           1 │
│ auto_minmax_index_OwnerUserId      │ minmax │           1 │
│ auto_minmax_index_LastEditorUserId │ minmax │           1 │
│ auto_minmax_index_AnswerCount      │ minmax │           1 │
│ auto_minmax_index_CommentCount     │ minmax │           1 │
│ auto_minmax_index_FavoriteCount    │ minmax │           1 │
└────────────────────────────────────┴────────┴─────────────┘
```

粒度值为 `1` 说明 ClickHouse 正在为每一列的每个 granule 创建 MinMax 索引。

现在该往两张表里插数据了，先从 `posts` 开始：

```sql
INSERT INTO stackoverflow.posts
SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/stackoverflow/parquet/posts/*.parquet');
```

然后我们把 `posts` 的数据读进 `posts_min_max`：

```sql
INSERT INTO stackoverflow.posts_min_max
SELECT *
FROM stackoverflow.posts;
```

完成后，我们分别对两张表写查询。这条查询返回评论数超过 50 且浏览量超过 10000 的问题：

```sql
SELECT Id, ViewCount, CommentCount
FROM stackoverflow.posts
WHERE PostTypeId = 'Question'
AND CommentCount > 50 AND ViewCount > 10000;
```

```sql
SELECT Id, ViewCount, CommentCount
FROM stackoverflow.posts_min_max
WHERE PostTypeId = 'Question'
AND CommentCount > 50 AND ViewCount > 10000;
```

运行这条查询的结果如下：

```
┌───────Id─┬─ViewCount─┬─CommentCount─┐
│ 44796613 │     40560 │           61 │
│  3538156 │     89863 │           57 │
│ 33762339 │     12104 │           55 │
│  5797014 │     82433 │           55 │
│ 37629745 │     43433 │           89 │
│ 16209819 │     12343 │           54 │
│ 57726401 │     23950 │           51 │
│ 24203940 │     11403 │           56 │
│ 43343231 │     32926 │           51 │
│ 48729384 │     26346 │           56 │
└──────────┴───────────┴──────────────┘
```

在我的笔记本上，这条查询在两张表上都大约 20 毫秒跑完。数据量小，所以 MinMax 索引带来的差别很小。我们可以通过查看查询计划来看每次执行时发生了什么，办法是给每条查询加上 `EXPLAIN indexes=1` 前缀。对 `posts` 表：

```
┌─explain─────────────────────────────────────┐
│ Expression ((Project names + Projection))   │
│   Expression                                │
│     ReadFromMergeTree (stackoverflow.posts) │
│     Indexes:                                │
│       PrimaryKey                            │
│         Keys:                               │
│           PostTypeId                        │
│         Condition: (PostTypeId in [1, 1])   │
│         Parts: 3/4                          │
│         Granules: 3046/7552                 │
└─────────────────────────────────────────────┘
```

输出说明主索引把要扫描的 granule 数量从 `7552` 降到了 `3046`。

现在看看 `posts_min_max` 表的查询计划：

```
┌─explain─────────────────────────────────────────────┐
│ Expression ((Project names + Projection))           │
│   Expression                                        │
│     ReadFromMergeTree (stackoverflow.posts_min_max) │
│     Indexes:                                        │
│       PrimaryKey                                    │
│         Keys:                                       │
│           PostTypeId                                │
│         Condition: (PostTypeId in [1, 1])           │
│         Parts: 2/9                                  │
│         Granules: 3206/7682                         │
│       Skip                                          │
│         Name: auto_minmax_index_ViewCount           │
│         Description: minmax GRANULARITY 1           │
│         Parts: 2/2                                  │
│         Granules: 3192/3206                         │
│       Skip                                          │
│         Name: auto_minmax_index_CommentCount        │
│         Description: minmax GRANULARITY 1           │
│         Parts: 2/2                                  │
│         Granules: 82/3192                           │
└─────────────────────────────────────────────────────┘
```

这张表的 granule 总数与另一张略有不同，但主索引把我们从 `7682` 个 granule 降到 `3206` 个。`ViewCount` 上的 MinMax 索引没能过滤掉多少 granule，只从 `3206` 降到 `3192`。`CommentCount` 上的 MinMax 索引更有效，把我们从 `3192` 个 granule 降到 `82` 个。

> 💡 **译注**：`add_minmax_index_for_numeric_columns` 是「一条设置换 N 个索引」的便利功能，但索引不是免费的——每个 MinMax 索引都要为每个 granule 存一对 min/max，还要在每次 merge 时重算。所以真正的判断标准是**列与排序键的相关性**：`CommentCount` 之所以能把 3192 个 granule 砍到 82 个，是因为它被加进了排序键，同一 granule 内的值高度接近，min/max 区间自然收得很窄；而 `ViewCount` 与排序键无关，每个 granule 里既有 1 次浏览也有百万次浏览，min/max 区间几乎是全值域，索引等于摆设。这也解释了官方为什么特意在示例里改排序键——不是 `CommentCount > 50` 这个谓词有多特殊，而是排序键决定了它是「窄区间」还是「宽区间」。

## 写二进制格式前先询问

### 由 Alexey Milovidov 贡献

ClickHouse 现在会先确认你真的想把二进制格式写到终端，然后再动手。例如下面这条查询会以 Parquet 格式写出 `posts` 表中的所有记录：

```sql
SELECT *
FROM stackoverflow.posts
FORMAT Parquet;
```

运行这条查询时，我们会看到这样的输出：

```text
The requested output format `Parquet` is binary and could produce side-effects when output directly into the terminal.
If you want to output it into a file, use the "INTO OUTFILE" modifier in the query or redirect the output of the shell command.
Do you want to output it anyway? [y/N]
```

我大概并不想往终端里写 5000 万条记录的 Parquet，所以按 `N`。查询会执行，但不会输出任何内容。

## 缩短列名

### 由 Alexey Milovidov 贡献

另一个不错的易用性特性是：在使用 pretty 格式时自动缩短列名。考虑下面这条我写的、用于计算 StackOverflow 数据集中各列分位数的查询：

```sql
SELECT
    quantiles(0.5, 0.9, 0.99)(ViewCount),
    quantiles(0.5, 0.9, 0.99)(CommentCount)
FROM stackoverflow.posts;
```

两列的名字都被缩短了：

```text
┌─quantiles(0.⋯)(ViewCount)─┬─quantiles(0.⋯mmentCount)─┐
│ [0,1559,22827.5500000001] │ [1,4,11]                 │
└───────────────────────────┴──────────────────────────┘
```

## 自增

### 由 Danila Puzov / Alexey Milovidov 贡献

`generateSerialID` 函数实现了具名分布式计数器（存储在 Keeper 中），可用于表的自增。这个新函数很快（得益于批量化），并且对并行和分布式操作是安全的。

该函数接收一个 `name` 参数，可以像这样当作函数使用：

```sql
select number, generateSerialID('MyCounter')
FROM numbers(10);
```

```text
┌─number─┬─generateSeri⋯MyCounter')─┐
│      0 │                        0 │
│      1 │                        1 │
│      2 │                        2 │
│      3 │                        3 │
│      4 │                        4 │
│      5 │                        5 │
│      6 │                        6 │
│      7 │                        7 │
│      8 │                        8 │
│      9 │                        9 │
└────────┴──────────────────────────┘
```

如果我们重跑这条查询，值会从 10 继续：

```text
┌─number─┬─generateSeri⋯MyCounter')─┐
│      0 │                       10 │
│      1 │                       11 │
│      2 │                       12 │
│      3 │                       13 │
│      4 │                       14 │
│      5 │                       15 │
│      6 │                       16 │
│      7 │                       17 │
│      8 │                       18 │
│      9 │                       19 │
└────────┴──────────────────────────┘
```

我们也可以把这个函数用在表结构里：

```sql
CREATE TABLE test
(
  id UInt64 DEFAULT generateSerialID('MyCounter'),
  data String
)
ORDER BY id;
```

我们灌一些数据：

```sql
INSERT INTO test (data)
VALUES ('Hello'), ('World');
```

然后查询这张表：

```sql
SELECT *
FROM test;
```

```text
┌─id─┬─data──┐
│ 20 │ Hello │
│ 21 │ World │
└────┴───────┘
```

> 💡 **译注**：自增在分布式数据库里历来是个麻烦事——单机序列在多个节点、多个 `INSERT` 时无法保证唯一，而「先 SELECT max() 再 +1」在并发下必然重号。这里把计数器放到 Keeper 上，并且**按批取号**（一次向 Keeper 申请一段区间，本地分配完再申请下一段），所以热点不在 Keeper 而在批量大小上：批越大，Keeper 往返越少、速度越快，但节点崩溃时浪费的号段也越多。同理，`INSERT` 时插入 2 行的 `id` 是 20、21 而不是 18、19，说明前面那些号被别的批消耗掉了——**自增只保证单调唯一，不保证连续**，把 `id` 当业务编号（比如发票号）用会踩坑。

## 更好的 Merge 表

### 由 Alexey Milovidov 贡献

`Merge` 表引擎让我们可以把多张表组合成一张表。此外，这个功能也可以通过 `merge` 表函数使用。

在 25.1 版本之前，除非显式指定另一个表结构，该函数默认采用第一张表的结构。从 25.1 版本开始，列会被统一成公共类型或 `Variant` 数据类型。

我们建几张表来看看它是怎么工作的：

```sql
CREATE TABLE players (
  name String,
  team String
)
ORDER BY name;
CREATE TABLE players_new (
  name String,
  team Array(String)
)
ORDER BY name;
```

我们插一些数据：

```sql
INSERT INTO players VALUES ('Player1', 'Team1');
INSERT INTO players_new VALUES ('Player2', ['Team2', 'Team3']);
```

接下来用 `merge` 表函数查询这两张表：

```sql
SELECT *, * APPLY(toTypeName)
FROM merge('players*')
FORMAT Vertical;
```

```text
Row 1:
──────
name:             Player1
team:             Team1
toTypeName(name): String
toTypeName(team): Variant(Array(String), String)

Row 2:
──────
name:             Player2
team:             ['Team2','Team3']
toTypeName(name): String
toTypeName(team): Variant(Array(String), String)

2 rows in set. Elapsed: 0.001 sec.
```

可以看到 `team` 列是一个 `Variant` 类型，合并了 `players` 表中的 `String` 数据类型和 `players_new` 表中的 `Array(String)` 数据类型。

我们也可以用 `Merge` 表引擎做类似的事：

```sql
CREATE TABLE players_merged
ENGINE = Merge(currentDatabase(), 'players*');
```

如果我们描述一下这张新表：

```sql
DESCRIBE TABLE players_merged
SETTINGS describe_compact_output = 1;
```

```text
┌─name─┬─type───────────────────────────┐
│ name │ String                         │
│ team │ Variant(Array(String), String) │
└──────┴────────────────────────────────┘
```

我们再次看到 `team` 列现在是一个 `Variant` 类型。

---

## 总结

- **probe 阶段的瓶颈是「块要重新路由」**：新实现把路由提前到写入时（按 bucket 认领），换来常数时间合并和免路由的 probe，合成查询快 36.66%、TPC-H 快 31.87%，内存只涨约 10%（259 MiB → 285 MiB）。
- **MinMax 索引的收益取决于它与排序键的相关性，而不是列的数据类型**：9 个自动索引里只有 `CommentCount`（已加入排序键）真正生效，`ViewCount` 几乎没起作用。
- **`add_minmax_index_for_numeric_columns` 有存储和 merge 开销**：它给每个数值列 × 每个 granule 存一对 min/max，并在每次 merge 时重算；宽表上要算清楚这笔账。
- **`generateSerialID` 只保证单调唯一，不保证连续**：它按批向 Keeper 取号，崩溃或并发都会留下空洞；不要拿它当业务单号。
- **Merge 表的 `Variant` 归一化是行为变更**：以前静默沿用第一张表的结构（可能丢列、可能类型不匹配），现在同名列会变成 `Variant`，查询里需要按 `Variant` 处理或显式转换。
- 两处易用性改动（二进制格式的 `[y/N]` 确认、pretty 格式截断长列名）都会影响脚本：前者在管道里可能卡住等输入，后者会让 `--format Pretty` 输出的列名不再是完整表达式，解析输出时要小心。
