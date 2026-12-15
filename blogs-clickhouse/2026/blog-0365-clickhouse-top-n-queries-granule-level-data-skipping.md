# ClickHouse 如何用 granule 级数据跳过让 Top-N 查询更快

> 原文标题：How ClickHouse makes Top-N queries faster with granule-level data skipping
> 原文链接：https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping
> 发布日期：2026-01-19

---

## 核心要点

- ClickHouse 把 Top-N 当成一等查询模式：除了已有的流式执行、read-in-order、lazy reading，现在还能用 **data skipping index 的 min/max 元数据在读取任何数据之前就跳过整块 granule**。
- 静态场景（`ORDER BY c LIMIT 3`，无谓词）只需打开 `use_skip_indexes_for_top_k = 1`：实测 1 亿行的 `hits` 表从 **0.044 秒**降到 **0.009 秒**（约 5×），读行数从 **100.08 million** 降到 **163.84 thousand**，读取量从 **1.20 GB** 降到 **4.95 MB**。
- 动态场景（带谓词）需要同时打开 `use_skip_indexes_on_data_read` 与 `use_top_k_dynamic_filtering`：同表带 `URL LIKE '%google%'` 的查询从 **0.325 秒**降到 **0.033 秒**（约 10×），读行数从 **100 million** 降到 **7.66 million**，读取量从 **9.42 GB** 降到 **520.58 MB**。
- 动态裁剪的机制是：执行过程中持续维护当前 Top-N，**第 N 名的值本身就是一个会不断收紧的动态阈值**，与每个 granule 的 min/max 比较后立即丢弃不可能改进结果的 granule。
- 这套机制建立在 ClickHouse **25.9** 引入的「二级索引流式执行」之上（`use_skip_indexes_on_data_read`），本优化在 **25.12** 上做基准对比。
- 生产规模的验证：在一张 **500 亿行**的表上，使用跳过索引过滤的 Top-N 查询在 **0.2 秒以内**完成。

## 导读

`ORDER BY ... LIMIT 10` 是分析系统里最常见也最容易被忽视代价的查询：结果只有 10 行，扫描却可能覆盖整张表。ClickHouse 此前已经用流式 Top-N、read-in-order 和 lazy reading 从三个角度优化它，但都绕不开「至少要扫一遍所有相关 granule」。这篇文章讲的是补齐的第四块拼图——用 granule 的 min/max 元数据把 Top-N 变成一个**元数据裁剪问题**：无谓词时在读取前静态选定要读的 granule，有谓词时在读取过程中用不断收紧的第 N 名阈值动态丢弃。文中给出两组在 1 亿行真实数据集上的对照基准，以及一张 500 亿行表上的生产验证。

---

> **TL;DR**
>
> ClickHouse 把 Top-N 当成一等的查询模式。借助 data-skipping index 的 min/max 元数据，它可以在读取任何数据之前跳过整个 granule。在我们的例子里，这让 Top-N 查询快了 **5–10 倍**、读取的数据量少了 **10–100 倍**，在大表和冷缓存上尤其有效。

**想先看一段讲解？** 看 Mark 解释 ClickHouse 如何优化 Top-N 查询：

<iframe width="768" height="432" src="https://www.youtube.com/embed/SyayPSrsAhI?si=6xrsWPFtFlOaz5q7" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 优化常见查询模式

ClickHouse 的性能[领先](https://benchmark.clickhouse.com/)来自一件事：系统性地找出**常见的分析查询模式**，然后在引擎层**逐个**激进地优化。

Top-N 查询是其中最重要的一类模式。

它们频繁出现在真实的查询负载、仪表盘、监控查询、排行榜报表和探索性分析里。

「把最新的事件给我看看。」

「按营收排，哪些客户排在最前？」

「今天最贵的订单是哪些？」

```sql
SELECT *
FROM orders
ORDER BY total_amount DESC
LIMIT 3;
```

随着时间推移，引擎已经积累了大量专门为让 Top-N 查询变快而设计的底层优化：流式执行、read-in-order、lazy reading 等等。

本文聚焦这个工具箱里的一项额外优化：一种**利用 data skipping index 在读取任何数据之前就消除工作量**的新方式，随着数据规模增长进一步加速 Top-N 查询。

## ClickHouse 原本如何优化 Top-N 查询

ClickHouse 已经应用了若干优化，让 Top-N 查询跑得高效又快速：

1. [流式](https://clickhouse.com/docs/sql-reference/statements/select#implementation-details) Top-N（内存有界）：
   ClickHouse 不会一次把所有行排序。它流式处理数据，只保留当前的 Top-N 候选，因此内存占用与 N 成正比，而不是与表大小成正比。

2. [按序读取](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes#utilize-indexes-for-preventing-resorting-and-enabling-short-circuiting)（完全避免排序）：
   如果磁盘上的数据已经按 `ORDER BY` 的列有序，或者能通过[投影](https://clickhouse.com/docs/sql-reference/statements/alter/projection)按该顺序读取，ClickHouse 就可以跳过排序，直接按顺序读前几行。

3. [惰性读取](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)（推迟读取非排序列）：
   即使查询要选很多列，ClickHouse 也可以先只用排序所需的列确定 Top-N 行，然后才去读这些行剩下的列。这能大幅减少 I/O。

这些优化彼此**正交**：它们解决的是 Top-N 查询执行的不同侧面，可以独立应用，也可以在一条查询里组合使用。

但即便有这些优化，Top-N 查询仍然需要扫描所有相关的 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)，哪怕最终只返回寥寥几行。

## 缺失的那一块：在数据被读取之前就跳过它

ClickHouse 通过 [data skipping index](https://clickhouse.com/docs/optimize/skipping-indexes/examples) 为静态和动态的 Top-N 过滤增加了额外的、正交的优化，**显著减少了需要处理的行数**。

本文接下来的部分讲它在实践中如何工作，从最简单的情形开始。

## 静态 Top-N 过滤（无谓词）

从最简单的情形开始：没有任何谓词或过滤条件的 Top-N 查询。

```sql
SELECT * FROM T ORDER BY c ASC LIMIT 3;
```

即使没有 `WHERE` 子句，只要 `ORDER BY` 的列 `c` 上存在 [minmax data skipping index](https://clickhouse.com/docs/optimize/skipping-indexes/examples)，ClickHouse 也能减少读取的数据量。

为了说明这一点，假设表 T 由五个 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing) 组成（granule 是 ClickHouse 中最小的处理单元，默认每个覆盖 8,192 行）。每个 granule 上，列 `c` 的 min 和 max 都存在 minmax data skipping index 里，如下表：

| Granule | min(c) | max(c) |
|---------|--------|--------|
| 1       | 40     | 90     |
| 2       | 10     | 30     |
| 3       | 5      | 25     |
| 4       | 60     | 110    |
| 5       | 1      | 15     |

对于 `ORDER BY c LIMIT 3`，ClickHouse 做的是：

* 只看 minmax 索引里的 `min(c)` 值。
  最小的几个 min 是：
  * Granule 5 → min = 1
  * Granule 3 → min = 5
  * Granule 2 → min = 10

* 只从磁盘读 granule 5、3、2
* 合并它们的行 → 返回前 3 个值

其余 granule 全部被跳过。

*（注意实践中可能读取超过三个 granule，因为数据是按 block 处理的，而一个 block 可能跨越多个相邻 granule；并且[多个线程会并行处理数据](https://clickhouse.com/docs/optimize/query-parallelism#distributing-work-across-processing-lanes)。）*

{{< figure src="/images/posts/clickhouse/blog-0365-clickhouse-top-n-queries-granule-level-data-skipping/01-compare.svg" caption="两种裁剪的决策时机不同：无谓词时在读取前用 minmax 静态选定 granule；带谓词时先由主索引筛掉不可能命中的块，再在读取过程中用当前第 N 名作阈值逐个剪掉。" >}}

### 基准：静态 Top-N

为了展示效果，我们使用[匿名的 Web 分析示例数据](https://clickhouse.com/docs/getting-started/example-datasets/metrica)。我们在一台 AWS m6i.8xlarge EC2 实例（32 核、128 GB 内存）上，配合一块 gp3 EBS 卷（16k IOPS、最高 1000 MiB/s 吞吐）[建表并导入了数据](https://pastila.nl/?000d9e4d/048b6bdf283322bef6dc9bba561215c6#VWIpCGN9UO1RrWi2ilL5eA==GCM)。

这是我们不带任何谓词的 Top-N 示例查询：

```sql
SELECT URL, EventTime
FROM hits
ORDER BY EventTime
LIMIT 10;
```

在 25.12 上，**不使用**这项基于 data skipping index 的新优化，三次运行中最快的一次耗时 0.044 秒：

```shell
10 rows in set. Elapsed: 0.044 sec. Processed 100.08 million rows, 1.20 GB (2.27 billion rows/s., 27.26 GB/s.)
Peak memory usage: 2.23 MiB.

10 rows in set. Elapsed: 0.044 sec. Processed 100.08 million rows, 1.20 GB (2.29 billion rows/s., 27.56 GB/s.)
Peak memory usage: 2.25 MiB.

10 rows in set. Elapsed: 0.044 sec. Processed 100.08 million rows, 1.20 GB (2.27 billion rows/s., 27.33 GB/s.)
Peak memory usage: 2.24 MiB.

```

注意 `hits` 表约 1 亿行全部被处理了。

现在我们打开新的 [use_skip_indexes_for_top_k](https://clickhouse.com/docs/operations/settings/settings#use_skip_indexes_for_top_k) 设置，**使用**这项基于 data skipping index 的新优化再跑同一条查询。注意该表在 `EventTime` 列上有 [minmax data skipping index](https://pastila.nl/?000d9e4d/048b6bdf283322bef6dc9bba561215c6#VWIpCGN9UO1RrWi2ilL5eA==GCM)。

```sql
SELECT URL, EventTime
FROM hits
ORDER BY EventTime
LIMIT 10
SETTINGS use_skip_indexes_for_top_k = 1;
```

这次三次运行中最快的一次用了 0.009 秒：

```shell
10 rows in set. Elapsed: 0.009 sec. Processed 163.84 thousand rows, 4.95 MB (17.48 million rows/s., 528.35 MB/s.)
Peak memory usage: 917.51 KiB.

10 rows in set. Elapsed: 0.009 sec. Processed 163.84 thousand rows, 4.95 MB (18.03 million rows/s., 544.98 MB/s.)
Peak memory usage: 198.47 KiB.

10 rows in set. Elapsed: 0.009 sec. Processed 163.84 thousand rows, 4.95 MB (18.19 million rows/s., 549.68 MB/s.)
Peak memory usage: 198.47 KiB.
```

这大约是之前的 **5 倍**。ClickHouse 没有处理全表的约 **1 亿行**，而只处理了约 **16.3 万行**，把读取的数据量从大约 **1.2 GB** 降到 **4.95 MB**。

这项 I/O 收益会随表变大而增长：当表大到数十亿甚至数万亿行，尤其是缓存冷的时候，在 granule 层面避免不必要的读取会越来越有价值。

> 重要的是，这种削减发生在读取任何行**之前**，纯粹基于 granule 级元数据。

> 💡 **译注**：为什么「只读 min(c) 最小的几个 granule」这个结论是对的，而不是碰巧？因为 `ORDER BY c ASC LIMIT 3` 要的全局最小值，必然落在某个 granule 的 min 上——若某个 granule 的 `min(c)` 大于已选出的三个最小值，那么这个 granule 里的每一行都大于它们，不可能进入结果。这就是 minmax 元数据能当裁剪依据的全部原因：它给出的是**区间下界**，而下界单调可比。反过来说，如果排序列不是 `c` 而是 `c` 上的某个表达式，或者索引类型换成 bloom filter 这类无法给出区间的东西，这套推理立刻失效。
>
> 另一处容易误解的是「只读三个 granule」：文中原文自己也补了一句，实践中会读到更多。原因是 ClickHouse 按 block 读，一个 block 可能横跨多个相邻 granule；而多线程并行时，每个处理通道都在跑自己的 Top-N，最终再归并。所以这条优化的收益量级来自「少读一个数量级」，而不是精确等于「只读 N 个 granule」。

## 动态 Top-N 阈值过滤（带谓词）

到这里我们看的是无谓词的 Top-N 查询，此时可以用 `ORDER BY` 列上的静态 min/max 元数据预先选定 granule。

当 Top-N 查询同时带上谓词时，数据跳过就变成*动态*的。

随着查询执行，ClickHouse 持续维护当前的 Top-N 结果集。**当前的第 N 个值实际上就成了一个动态阈值。**

这个机制建立在 ClickHouse 25.9 引入的[二级索引流式执行](https://clickhouse.com/blog/clickhouse-release-25-09#streaming-for-secondary-indices)之上：ClickHouse 不再在开头一次性评估 data skipping index，而是把索引检查与数据读取交错进行。一旦某个 granule 变得可以读取（在针对谓词求值的[主索引分析](https://clickhouse.com/docs/primary-indexes)之后），它就立刻去查该 granule 对应的 minmax 索引项。

此时，当前的 Top-N 阈值会与这个 granule 的 min/max 元数据做比较。如果这个 granule 不可能含有能改进 Top-N 结果的值，它会被立刻跳过，永远不会被读取。

随着执行推进、找到更好的 Top-N 候选，阈值会进一步收紧，从而让 ClickHouse 在查询执行期间动态剪掉越来越多的 granule。由于查询在 Top-N 结果凑满时就停止，阈值越紧，ClickHouse 就能越早停止读取与跳过 granule。

### 基准：动态 Top-N

我们用另一个 Top-N 查询来演示这套机制的效果，这次带谓词：

```sql
SELECT URL,EventTime
FROM hits
WHERE URL LIKE '%google%'
ORDER BY EventTime
LIMIT 10;
```

在 25.12 上，**不使用**这项基于 data skipping index 的动态 Top-N 阈值过滤，三次运行中最快的一次耗时 0.325 秒。我们在所有运行中都关掉了[查询条件缓存](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)，以便每次都拿到原始的数据处理行为。

```shell
10 rows in set. Elapsed: 0.333 sec. Processed 100.00 million rows, 9.42 GB (299.96 million rows/s., 28.26 GB/s.)
Peak memory usage: 143.92 MiB.

10 rows in set. Elapsed: 0.325 sec. Processed 100.00 million rows, 9.42 GB (307.37 million rows/s., 28.95 GB/s.)
Peak memory usage: 138.46 MiB.

10 rows in set. Elapsed: 0.334 sec. Processed 100.00 million rows, 9.42 GB (299.55 million rows/s., 28.22 GB/s.)
Peak memory usage: 147.47 MiB.
```

注意 `hits` 表的 1 亿行全部被处理了。

现在我们打开[二级索引流式执行](https://clickhouse.com/blog/clickhouse-release-25-09#streaming-for-secondary-indices)以及新的 [use_top_k_dynamic_filtering](https://clickhouse.com/docs/operations/settings/settings#use_top_k_dynamic_filtering) 设置，**使用**这项基于 data skipping index 的动态 Top-N 阈值过滤再跑同一条查询。注意该表在 `EventTime` 列上有 [minmax data skipping index](https://pastila.nl/?000d9e4d/048b6bdf283322bef6dc9bba561215c6#VWIpCGN9UO1RrWi2ilL5eA==GCM)，并且我们在所有运行中都关掉了[查询条件缓存](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)，以便完全隔离出动态 Top-N 阈值过滤的效果。

```sql
SELECT URL,EventTime
FROM hits
WHERE URL LIKE '%google%'
ORDER BY EventTime
LIMIT 10
SETTINGS
  use_query_condition_cache = 0,
  use_skip_indexes_on_data_read = 1,
  use_skip_indexes_for_top_k = 1,
  use_top_k_dynamic_filtering = 1;
```

这次三次运行中最快的一次用了 0.033 秒：

```shell
10 rows in set. Elapsed: 0.034 sec. Processed 7.66 million rows, 515.98 MB (227.36 million rows/s., 15.32 GB/s.)
Peak memory usage: 51.30 MiB.

10 rows in set. Elapsed: 0.034 sec. Processed 7.59 million rows, 509.67 MB (224.45 million rows/s., 15.08 GB/s.)
Peak memory usage: 51.29 MiB.

10 rows in set. Elapsed: 0.033 sec. Processed 7.67 million rows, 520.58 MB (234.95 million rows/s., 15.96 GB/s.)
Peak memory usage: 47.28 MiB.
```

这大约是之前的 **10 倍**。ClickHouse 没有处理全表的约 **1 亿行**，而只处理了约 **700 万行**，把读取的数据量从大约 **9.42 GB** 降到约 **520.58 MB**。

和上一个例子一样，这项 I/O 收益随表变大而增长：当表大到数十亿甚至数万亿行（尤其是缓存冷的时候），动态跳过那些无法改进当前 Top-N 结果的 granule 会越来越有价值。

如上所述，ClickHouse 做到这一点的方式，是在查询执行*过程中*持续维护当前 Top-N 阈值，并用 minmax data skipping index 动态跳过那些取值无法改进 Top-10 结果的 granule。

{{< figure src="/images/posts/clickhouse/blog-0365-clickhouse-top-n-queries-granule-level-data-skipping/02-loop.svg" caption="动态阈值是一个闭环：每读到新的候选就重算第 N 名，阈值只会变紧不会变松，因此可剪掉的 granule 单调增多，结果凑满即可停止读取。" >}}

## 生产规模验证

这套机制也在非常大的生产表上验证过。

在[早期测试](https://github.com/ClickHouse/ClickHouse/pull/89835#issuecomment-3566807610)中，在一张 **500 亿行**的表上，使用跳过索引过滤的 Top-N 查询在 **0.2 秒以内**完成，证实了 granule 级裁剪在极端规模下依然有效。后续的改进预计会让它更快。

## 把 Top-N 变成一个元数据问题

借助基于数据跳过的 Top-N 过滤，ClickHouse 把 Top-N 查询变成了一个**元数据驱动的裁剪问题**。

通过把当前 Top-N 阈值与 granule 级 min/max 元数据比较，ClickHouse 可以在不读任何一行的情况下跳过表的大部分。对于简单的 Top-N 查询，这种裁剪在开头一次性完成；对于带谓词的查询，它随着执行推进、阈值收紧而动态发生。

这类元数据驱动的裁剪在**对象存储或计算存储分离的现代架构**里尤其强大，因为避免不必要的读取不只省 CPU，还省网络 I/O 和延迟。

在我们的例子里，这种做法让 Top-N 查询快了 **5 到 10 倍**，读取的数据量减少了一到两个数量级——纯粹靠跳过那些无法改进结果的 granule 实现。

关键在于，这项优化与已有的 Top-N 技术（流式执行、read-in-order、惰性读取）可以组合。每项优化针对不同的瓶颈，合在一起让 ClickHouse 能高效地把 Top-N 查询从数百万行扩展到数十亿行。

对用户来说，这意味着熟悉的查询模式 `ORDER BY … LIMIT N` 会随着数据增长获得越来越激进的裁剪——办法是把常见查询模式当成一类「往往可以在完全不碰数据之前就解决」的问题。

## 总结

- **Top-N 的成本从来不在返回行数，而在扫描的 granule 数。** 最终只返回 10 行，但如果查询要读遍全部 1 亿行，代价就是全表扫描；这项优化把决策点从「读完之后排序」前移到「读之前就决定不读」。
- **静态与动态的分界是「有没有谓词」。** 无谓词时 `ORDER BY` 列的 minmax 元数据足够在开头选定 granule，只要 `use_skip_indexes_for_top_k = 1`；带谓词时必须先做主索引分析才知道哪些 granule 够格，于是裁剪只能在读取过程中进行。
- **动态阈值是第 N 名的值，而不是某个百分比。** 它随执行推进单调收紧（只会变小或变大，取决于排序方向），所以越到后面跳得越狠；这也解释了为什么结果凑满就停能进一步省时间。
- **收益是 5×–10× 的耗时与 10×–100× 的读取量，且随规模放大。** 1 亿行上 5×／10× 的耗时改善，到 500 亿行时体现为亚 0.2 秒完成；对象存储或存算分离的架构里还要额外算上省掉的网络 I/O。
- **它和既有优化正交，不是替代。** 流式执行管内存、read-in-order 管跳过排序、惰性读取管延迟读列、granule 裁剪管减少扫描，四项针对不同瓶颈，可以在一条查询里同时生效。
- **别把它当成默认行为来假设。** 文中的加速都要显式打开对应设置（`use_skip_indexes_for_top_k`、`use_skip_indexes_on_data_read`、`use_top_k_dynamic_filtering`），并且前提是排序列上真的有 minmax 跳过索引；没有索引时这套机制无从下手。
