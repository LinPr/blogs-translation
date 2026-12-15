# ClickHouse 连接算法内幕 —— 全排序归并连接、部分归并连接

> 原文标题：ClickHouse Joins Under the Hood - Full Sorting Merge Join, Partial Merge Join - MergingSortedTransform
> 原文链接：https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3
> 发布日期：2023-05-25
> 原文作者：Tom Schreiber

---

## 核心要点

- 这两种算法都基于[外部排序](https://en.wikipedia.org/wiki/External_sorting)，**不受内存约束**，共同前提是待连接数据必须先按 join key 排序。
- **全排序归并连接**能把 join 性能做到与哈希 join 竞争，靠的是两个优化：用 `max_rows_in_set_to_optimize_join`（默认 **100,000**）做连接前的双向预过滤，以及利用表的物理行序**跳过排序阶段**。
- 预过滤的实测效果：同一查询下 `max_rows_in_set_to_optimize_join=200_000` 让执行时间从 **11.6 秒降到 2.16 秒**、峰值内存从 **4.71 GiB 降到 793.30 MiB**（约 5 倍快、6 倍省内存）。
- 物理行序优化的效果更明显：join key 是排序键前缀时，查询从 11.6 秒降到 **7.28 秒**，峰值内存从 4.71 GiB 降到 **497.88 MiB**。注意「顺序读优化」与「预过滤」**不能同时生效**，当前需要把 `max_rows_in_set_to_optimize_join` 设为 0。
- **部分归并连接**专注省内存：右表总是完整外部排序并附带 **min-max 索引**，左表总是按块在内存中排序。100M 行的查询里它用 2.20 GiB 内存，比全排序归并连接（3.54 GiB）少，但耗时 44.8 秒 vs 7.38 秒。
- 部分归并连接的最坏情况是**左表 join key 呈一般分布**：此时 min-max 索引失去剪枝能力，两个表的块之间实际退化成笛卡尔积。实测左表乱序时从 33.8 秒劣化到 44.9 秒（慢 **36%**）。

## 导读

这是 ClickHouse join 系列的第三篇，讲六种算法里基于外部排序的那两种。前一篇的哈希类算法快但受内存约束，这一篇的两种算法则是「内存不够时怎么办」的答案——它们都先把数据排序，再靠归并扫描找匹配。文章的重点不在算法本身（sort-merge 是经典做法），而在 ClickHouse 给它加的两个工程优化：能不能在做昂贵排序之前，先用对方表的 join key 把两边都剪一遍；以及如果表在磁盘上本来就已经按 join key 排好了，那排序这一步是不是可以整个跳过。这两个优化把全排序归并连接从「省内存但慢」推到了「既省内存又能打」。随后文章用同一份 IMDb 数据对比了部分归并连接，说清它为什么内存最省、又为什么在某些分布下会慢得厉害。读完你能判断什么情况下该选哪一个，以及那些设置项为什么互相排斥。

![header.png](https://clickhouse.com/uploads/header_5a87a1a6dd.png)

本文是一个系列的一部分：

* [ClickHouse 支持的 Join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)
* [ClickHouse 连接算法内幕 —— Hash Join、Parallel Hash Join、Grace Hash Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)
* [ClickHouse 连接算法内幕 —— Direct Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)
* [如何选择合适的 Join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5)

在[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)文章里，我们开始了对 ClickHouse 六种 join 算法的探索。作为提醒：这些算法决定了 join 查询如何被规划与执行。ClickHouse 可以配置为根据资源可用性与使用情况[自适应地](https://clickhouse.com/docs/en/about-us/distinctive-features#adaptive-join-algorithm)选择并在运行时动态切换所用的 join 算法。不过 ClickHouse 也允许用户自己[指定](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)想要的算法。下面这张图按相对内存消耗与执行时间概览了这些算法：

![algorithms.png](https://clickhouse.com/uploads/algorithms_199193002c.png)

在[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)文章里，我们详细描述并[对比](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#summary)了上图中三个基于内存[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)的 join 算法：

* [Hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)
* [Parallel hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join)
* [Grace hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)

作为提醒：**Hash join** 与 **parallel hash join** 很快但受内存约束。右表被连接的数据必须能放进内存。**Grace hash join** 是前者不受内存约束的版本，它把数据临时溢写到磁盘，且不需要对数据做任何排序，因此克服了其他溢写磁盘且需要预先排序的 join 算法的一部分性能难题。这就把我们带到了本文。

本文继续探索 ClickHouse 的 join 算法，描述上图中两个基于[外部排序](https://en.wikipedia.org/wiki/External_sorting)的算法：

* [全排序归并连接](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join)
* [部分归并连接](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#partial-merge-join)

这两种算法都不受内存约束，并且使用的 join 策略要求待连接数据先按 join key 排序，之后才能识别出匹配。

使用**全排序归并连接**时，两个表的行随后通过对两个表的已排序块流做交错的线性扫描与归并来连接：

![full_sorting_merge_abstract.png](https://clickhouse.com/uploads/full_sorting_merge_abstract_d0cda56e1d.png)

使用**部分归并连接**时，两个表的行通过把左表每个已排序的块与右表的已排序块归并来匹配：

![partial_merge_abstract.png](https://clickhouse.com/uploads/partial_merge_abstract_11706c66c7.png)

全排序归并连接可以利用一个或两个表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)，从而跳过排序。这种情况下，join 性能可以与上图中[哈希 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)竞争，同时通常显著少用主内存。否则，全排序归并连接需要先对表的行完整排序，才能识别 join 匹配。排序可以在内存中进行（如果数据放得下），也可以在磁盘上外部进行。

部分归并连接针对大表 join 时的内存最小化做了优化。右表总是先通过外部排序完整排序。为了在识别 join 匹配时最小化内存中处理的数据量，会在磁盘上创建特殊的索引结构。左表总是按块在内存中排序。但如果左表的物理行序与 join key 排序顺序一致，那么内存中识别 join 匹配会更高效。

我们将在下一篇[文章](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)里完成 ClickHouse join 算法的探索，那里会描述上图中 ClickHouse 最快的 join 算法：

* [Direct join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join)

## 测试环境

我们使用与[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)文章相同的两张表和同一个 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务实例。

所有示例查询运行都使用 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_threads) 的默认设置。执行查询的节点有 30 个 CPU 核，因此 `max_threads` 默认为 30。对于所有[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)可视化，为了保持简洁可读，我们通过设置 `max_threads = 2` 人为限制 ClickHouse 查询流水线内部的并行度。

现在我们继续探索 ClickHouse 的 join 算法。

## 全排序归并连接

### 描述

全排序归并连接算法是经典的 [sort-merge join](https://en.wikipedia.org/wiki/Sort-merge_join) 集成进 ClickHouse [查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)的实现。

ClickHouse 版本的 sort-merge join 提供了若干性能优化。

* 两张被连接的表可以在任何排序与归并操作之前用彼此的 join key 互相过滤，以最小化处理的数据量。
* 并且，如果一个或两个表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)与 join key 的排序顺序一致，那么对应表的排序阶段会被跳过。

这些优化我们稍后会详细讨论。

下图展示未应用任何优化的全排序归并连接算法的一般版本：

![full_sorting_merge_1.png](https://clickhouse.com/uploads/full_sorting_merge_1_ff88fa186c.png)

{{< figure src="/images/posts/clickhouse/blog-0269-clickhouse-fully-supports-joins-full-sort-partial-merge-part3/01-flow.svg" caption="全排序归并连接的两阶段结构：先并行流入、按块排序、溢写磁盘，再单流归并两条有序流并识别匹配。" >}}

① 右表的所有数据被 2 个流阶段（因为 `max_threads = 2`）[按块](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)并行流式读入内存。两个并行排序阶段按 join key 列的值对每个流入块内部的行排序。这些已排序的块被两个并行溢写阶段写到[临时存储](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#tmp-path)。

② 与 ① 同时，左表的所有数据被 2 个线程（`max_threads = 2`）按块并行流入，与 ① 类似，每个块被排序并溢写到磁盘。

③ 每个表一个流，从磁盘读取已排序的块并归并排序，通过对两条有序流做归并（交错扫描）识别 join 匹配。

### 支持的 join 类型

INNER、LEFT、RIGHT、FULL 四种 join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)，配合 ALL 与 ANY 两种 [strictness](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)，都[受支持](https://github.com/ClickHouse/ClickHouse/blob/512b27ef27ffa5950406e3450047366b35d849cb/src/Interpreters/MergeJoin.cpp#L1147-L1160)。

### 示例

为了先演示未应用任何优化的全排序归并连接一般版本，我们用一个 join 查询找出所有其名字被用作电影角色名的演员。通过设置 `max_rows_in_set_to_optimize_join=0`，我们禁用了「join 之前用彼此 join key 过滤两张表」的优化：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0;

0 rows in set. Elapsed: 11.559 sec. Processed 101.00 million rows, 3.67 GB (8.74 million rows/s., 317.15 MB/s.)
```

如往常一样，我们可以查询 [query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 系统表来查看上次查询运行的运行时统计。注意我们用了 [ProfileEvents](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Common/ProfileEvents.cpp) 列里[一些](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Common/ProfileEvents.cpp#L147)键，用来检查 join 处理期间外部排序溢写到磁盘的数据量：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data,
    formatReadableSize(ProfileEvents['ExternalProcessingUncompressedBytesTotal']) AS data_spilled_to_disk_uncompressed,
    formatReadableSize(ProfileEvents['ExternalProcessingCompressedBytesTotal']) AS data_spilled_to_disk_compressed
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 1
FORMAT Vertical;


Row 1:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.first_name = r.role
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_rows_in_set_to_optimize_join = 0;
query_duration:                    11 seconds
memory_usage:                      4.71 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B
```

可以看到 ClickHouse 没有溢写任何数据到磁盘，完全在内存中完成 join，峰值使用 4.71 GiB。

执行上面查询的 ClickHouse 节点有 120 GiB 主内存可用：

```sql
SELECT formatReadableSize(getSetting('max_memory_usage'));


┌─formatReadableSize(getSetting('max_memory_usage'))─┐
│ 120.00 GiB                                         │
└────────────────────────────────────────────────────┘
```

并且 ClickHouse [被配置为](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Core/Settings.h#L346)在待排序数据量超过可用主内存一半时[使用](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by#implementation-details)外部排序：

```sql
SELECT formatReadableSize(getSetting('max_bytes_before_external_sort'));


┌─formatReadableSize(getSetting('max_bytes_before_external_sort'))─┐
│ 60.00 GiB                                                        │
└──────────────────────────────────────────────────────────────────┘
```

我们通过查询的 `SETTINGS` 子句把 `max_bytes_before_external_sort` 设成更低阈值，来为上面的 join 示例查询触发外部排序：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0, max_bytes_before_external_sort = '100M';


0 rows in set. Elapsed: 12.267 sec. Processed 132.92 million rows, 4.82 GB (10.84 million rows/s., 393.25 MB/s.)
```

我们检查最近两次 join 示例的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data,
    formatReadableSize(ProfileEvents['ExternalProcessingUncompressedBytesTotal']) AS data_spilled_to_disk_uncompressed,
    formatReadableSize(ProfileEvents['ExternalProcessingCompressedBytesTotal']) AS data_spilled_to_disk_compressed
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;


Row 1:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.first_name = r.role
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_rows_in_set_to_optimize_join = 0,
                                   max_bytes_before_external_sort = '100M'
query_duration:                    12 seconds
memory_usage:                      3.49 GiB
read_rows:                         132.92 million
read_data:                         4.49 GiB
data_spilled_to_disk_uncompressed: 1.79 GiB
data_spilled_to_disk_compressed:   866.36 MiB

Row 2:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.first_name = r.role
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_rows_in_set_to_optimize_join = 0
query_duration:                    11 seconds
memory_usage:                      4.71 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B
```

可以看到，对于降低了 `max_bytes_before_external_sort` 设置的那次查询运行，用的内存更少，并且有数据溢写到磁盘，说明使用了外部排序。

注意这条查询的 `read_rows` 指标在带外部处理的流水线上目前并不精确。

### 查询流水线与 trace 日志

与这个博客系列的[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)一样，我们可以用 [ClickHouse 命令行客户端](https://clickhouse.com/docs/en/interfaces/cli)（快速安装说明在[这里](https://clickhouse.com/docs/en/install#quick-install)）审视示例 join 查询（`max_threads` 设为 2）的 ClickHouse 查询流水线。我们用 [EXPLAIN](https://clickhouse.com/docs/en/sql-reference/statements/explain) 语句打印用 [DOT](https://en.wikipedia.org/wiki/DOT_(graph_description_language)) 图描述语言表达的查询流水线图，并用 [Graphviz](https://en.wikipedia.org/wiki/Graphviz) dot 把图渲染成 pdf：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
SETTINGS max_threads = 2, join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0
;" | dot -Tpdf > pipeline.pdf
```

我们用与上面抽象图相同的圈号标注了流水线，稍微简化了主要阶段的名称，并加上了两张被连接的表，以便让两张图对齐：

![full_sorting_merge_2.png](https://clickhouse.com/uploads/full_sorting_merge_2_93d2cf5470.png)

可以看到查询流水线与我们的抽象版本一致。

注意，如果待排序块数据的内存峰值体积低于[配置的](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Core/Settings.h#L346)外部排序阈值，溢写阶段会被忽略，已排序的块会立即被归并排序并连接。

另外注意，待排序块数据的内存峰值体积与两张被连接表的整体数据量关系不大，更多取决于查询流水线内[配置的](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_threads)[并行度](https://youtu.be/hP6G2Nlz_cA)。一般而言，ClickHouse 里的数据是[流式处理](https://clickhouse.com/docs/en/sql-reference/statements/select#implementation-details)的：数据被并行、按块地流入（内存中的）查询引擎。流入的数据块被特定查询流水线阶段顺序并行地处理，因此一旦代表查询结果（某部分）的某些块可用，它们就会被流出内存、回送给查询的发起方。

为了观察外部排序与数据溢写磁盘，我们让 ClickHouse 在执行期间向命令行客户端发送 trace 级日志，以审视两次示例 join 查询运行的实际执行。

首先，我们获取降低了外部排序阈值的那个查询运行的 trace 日志：

```bash
clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0, max_bytes_before_external_sort = '100M';"

    ...
... imdb_large.actors ... : Reading approx. 1000000 rows with 6 streams
    ...
... imdb_large.roles ... : Reading approx. 100000000 rows with 30 streams
    ...
... MergeSortingTransform: ... writing part of data into temporary file …
    ...
... MergingSortedTransform: Merge sorted … blocks, … rows in … sec., … rows/sec., … MiB/sec
    ...
... MergeJoinAlgorithm: Finished processing in … seconds, left: 16 blocks, 1000000 rows; right: 1529 blocks, 100000000 rows, max blocks loaded to memory: 3
    ...
```

在分析上面的 trace 日志条目之前，快速提醒一下：所有示例查询运行我们用 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_threads) 的默认设置。该设置控制[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#query-pipeline)内的[并行度](https://youtu.be/hP6G2Nlz_cA)。执行查询的节点有 30 个 CPU 核，因此 `max_threads` 默认为 30。对于所有查询流水线可视化，为了保持简洁可读，我们用设置 `max_threads = 2` 人为限制 ClickHouse 查询流水线内部的并行度。

我们可以看到两个表的数据分别用了 6 个和 30 个并行流，按块流入查询引擎。因为 `max_threads` 设为 30。注意包含 100 万行的 `actors` 表只用了 6 个而非 30 个并行流。原因在于设置 [merge_tree_min_rows_for_concurrent_read_for_remote_filesystem](https://clickhouse.com/docs/en/operations/settings/settings#merge-tree-min-rows-for-concurrent-read-for-remote-filesystem)（对 cloud；对 OSS 是设置 [merge_tree_min_rows_for_concurrent_read](https://clickhouse.com/docs/en/operations/settings/settings#setting-merge-tree-min-rows-for-concurrent-read)）。这个设置配置单个查询执行线程至少应读取/处理的最少行数，默认值为 163,840 行。而 100 万行 / 163,840 行 = 6 个线程。对于 1 亿行的 `roles` 表，结果会是 610 个线程，超过我们配置的上限 30 线程。

此外，我们看到 MergeSortingTransform 流水线阶段的条目（在上图中名称简化为 'spill'），表示（已排序块的）数据被溢写到磁盘上的临时存储。MergingSortedTransform 阶段（上图中的 'merge sort'）的条目汇总了已排序块从临时存储读出后的归并排序。

最后一条 MergeJoinAlgorithm 条目汇总了 join 处理：左表的 100 万行被（6 个并行流）以 16 个块的形式按块流入（每块约 62500 行——接近[默认块大小](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)）。右表的 1 亿行被（30 个并行流）以 1529 个块的形式按块流入（每块约 65400 行）。流式处理期间，在 `merge join` 阶段同时驻留内存的最多只有 3 个含相同 join key 行的块。我们示例查询的 INNER join 的 [ALL strictness](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness) 需要这些行的[笛卡尔积](https://en.wikipedia.org/wiki/Cartesian_product)，这一步在内存中完成。

接下来我们获取没有降低外部排序阈值的那个查询运行的 trace 日志：

```bash
clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0;"

    ...
... imdb_large.actors ... : Reading approx. 1000000 rows with 6 streams
    ...
... imdb_large.roles ... : Reading approx. 100000000 rows with 30 streams
    ...
... MergingSortedTransform: Merge sorted … blocks, … rows in … sec., … rows/sec., … MiB/sec
    ...
... MergeJoinAlgorithm: Finished processing in … seconds, left: 16 blocks, 1000000 rows; right: 1529 blocks, 100000000 rows, max blocks loaded to memory: 3
    ...
```

日志条目看起来与上一次降低了外部排序阈值的运行相似。

区别在于缺少 MergeSortingTransform（'spill'）阶段的条目，因为待排序块数据的内存峰值体积低于外部排序的默认阈值。因此溢写阶段被忽略，已排序的块立即被归并排序并连接。

### 扩展性

在[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)文章里我们解释过，`max_threads` 设置控制查询流水线内的并行度。为了可读性，我们在查询流水线可视化里用设置 `max_threads=2` 人为限制并行度。

现在我们审视 `max_threads` 设为 4 时全排序归并连接查询的查询流水线：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
SETTINGS max_threads = 4, join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0
;" | dot -Tpdf > pipeline.pdf
```

![full_sorting_merge_3.png](https://clickhouse.com/uploads/full_sorting_merge_3_28d3848970.png)

现在每个表使用四个并行的流入、排序与溢写阶段。这加速了数据块的（外部）排序。但每个表的归并排序阶段以及最终的归并 join 阶段为了正确工作必须保持单线程。不过 ClickHouse 为 sort-merge join 提供了一些额外的性能优化。我们接下来讨论这些。

### 优化

#### 在 join 之前用彼此的 join key 值过滤表

两张被连接的表可以在任何排序与归并操作之前用彼此的 join key 互相过滤，以最小化需要排序与归并的数据量。为此，只要可能（见下文），ClickHouse 会构建一个内存[集合](https://en.wikipedia.org/wiki/Set_(mathematics))，包含右表 join key 列的（唯一）值，并用这个集合过滤掉左表中所有不可能有 join 匹配的行；反过来也一样。当一个表远小于另一个表、且该表唯一的 join key 列值能放进内存时，这个做法效果特别好。

[Hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2) 在这种场景下也会表现良好。但全排序归并连接对左表和右表是同一种处理方式，而且在两个表都大于可用内存的情况下，它会自动回退到外部排序。这个优化是试图把哈希 join 的性能带给全排序归并连接在这个特定用例上的尝试。[max_rows_in_set_to_optimize_join](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Core/Settings.h#L389) 设置控制这个优化。设为 0 即禁用它。默认值是 100,000。该值指定两个表集合加在一起允许的最大规模（按条目计）。这意味着如果两个集合加起来低于阈值，优化会应用到两个表。如果两个集合加起来高于阈值，仍可能其中一个集合低于阈值，此时优化只应用到一个表。我们会在下面的 trace 日志里看到，ClickHouse 会依次尝试为两个表构建集合，并在超过限制时回退、跳过构建该集合。

我们的示例 join 查询通过 `first_name` 与 `role` 列连接两张表：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge';
```

我们检查（较小的）左表中唯一 join key 列值的数量：

```sql
SELECT countDistinct(first_name)
FROM actors;


┌─uniqExact(first_name)─┐
│                109993 │
└───────────────────────┘
```

再检查（较大的）右表中唯一 join key 列值的数量：

```sql
SELECT countDistinct(role)
FROM roles;


┌─uniqExact(role)─┐
│          999999 │
└─────────────────┘
```

在 `max_rows_in_set_to_optimize_join` 默认值 100,000 下，这个优化对两张表都不会生效。

作为演示，我们用 `max_rows_in_set_to_optimize_join` 的默认值执行示例查询：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge';


0 rows in set. Elapsed: 11.602 sec. Processed 101.00 million rows, 3.67 GB (8.71 million rows/s., 315.97 MB/s.)
```

现在用 `max_rows_in_set_to_optimize_join` 为 `200,000` 执行同一个示例查询。注意这个限制对「为两个表都构建集合」而言仍然太低，但它允许为较小的左表构建集合——这正是该优化的核心思路，即当一个表远小于另一个表、且该表唯一的 join key 列值能放进内存时效果特别好：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 200_000;


0 rows in set. Elapsed: 2.156 sec. Processed 101.00 million rows, 3.67 GB (46.84 million rows/s., 1.70 GB/s.)
```

已经能看到执行时间快得多。我们检查两次查询运行的运行时统计以看更多细节：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data,
    formatReadableSize(ProfileEvents['ExternalProcessingUncompressedBytesTotal']) AS data_spilled_to_disk_uncompressed,
    formatReadableSize(ProfileEvents['ExternalProcessingCompressedBytesTotal']) AS data_spilled_to_disk_compressed
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;


Row 1:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.first_name = r.role
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_rows_in_set_to_optimize_join = 200_000;
query_duration:                    2 seconds
memory_usage:                      793.30 MiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B


Row 2:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.first_name = r.role
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge';
query_duration:                    11 seconds
memory_usage:                      4.71 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B
```

可以看到预过滤优化的效果：执行时间快 5 倍，峰值内存约少 6 倍。

现在我们审视启用该优化后的查询流水线：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
SETTINGS max_threads = 2, join_algorithm = 'full_sorting_merge';" | dot -Tpdf > pipeline.pdf
```

![full_sorting_merge_4.png](https://clickhouse.com/uploads/full_sorting_merge_4_abd50971e4.png)

与未应用任何优化的全排序归并连接一般版本流水线相比，我们可以看到额外的阶段（上图中蓝色与绿色标出）。它们负责在 join 之前用彼此的 join key 值过滤两张表：

两个并行的蓝色 `CreatingSetsOnTheFlyTransform` 阶段被用于（如果[可能](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Core/Settings.h#L389)）构建一个内存集合，包含右表 join key 列的（唯一）值。

这个集合随后被两个（因为 `max_threads` 设为 2）并行的蓝色 `FilterBySetOnTheFlyTransform` 阶段用来过滤掉左表中所有不可能有 join 匹配的行。

两个并行的绿色 `CreatingSetsOnTheFlyTransform` 阶段被用于（如果可能）构建一个内存集合，包含左表 join key 列的（唯一）值。

这个集合随后被两个并行的绿色 `FilterBySetOnTheFlyTransform` 阶段用来过滤掉右表中所有不可能有 join 匹配的行。

在这些集合从 join key 列完整构建出来之前，含有全部所需列的行块会被并行流入，绕过过滤优化，以便按 join key 对这些块内部的行排序并（可能）溢写到磁盘。过滤器只有在集合就绪后才开始工作。这就是为什么还有两个 `ReadHeadBalancedProcessor` 阶段。这些阶段确保在开始时（集合就绪之前）两个表的数据按各自总大小成比例地流入，以避免出现「大表的数据大部分都处理完了、小表却还没能用来过滤它」的情况。

为了审视这些额外阶段的执行，我们查看查询执行的 trace 日志：

```bash
clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 200_000;"


    ...
... imdb_large.actors ... : Reading approx. 1000000 rows with 6 streams
    ...
... imdb_large.roles ... : Reading approx. 100000000 rows with 30 streams
    ...
... CreatingSetsOnTheFlyTransform: Create set and filter Right joined stream: set limit exceeded, give up building set, after reading 577468 rows and using 96.00 MiB
    ...
... CreatingSetsOnTheFlyTransform: Create set and filter Left joined stream: finish building set for [first_name] with 109993 rows, set size is 6.00 MiB
    ...
... FilterBySetOnTheFlyTransform: Finished create set and filter right joined stream by [role]: consumed 3334144 rows in total, 573440 rows bypassed, result 642125 rows, 80.74% filtered
... FilterBySetOnTheFlyTransform: Finished create set and filter right joined stream by [role]: consumed 3334144 rows in total, 573440 rows bypassed, result 642125 rows, 80.74% filtered
    ...
... MergingSortedTransform: Merge sorted … blocks, … rows in … sec., … rows/sec., … MiB/sec
    ...
... MergeJoinAlgorithm: Finished processing in 3.140038835 seconds, left: 16 blocks, 1000000 rows; right: 207 blocks, 13480274 rows, max blocks loaded to memory: 3
    ...
```

可以看到两个表的数据分别用了 6 个和 30 个并行流流入查询引擎。

接着我们看到一条 `CreatingSetsOnTheFlyTransform` 阶段的条目，表示包含右表 join key 列（唯一）值的内存集合无法构建，因为条目数会超过 `max_rows_in_set_to_optimize_join` 设置的 200000 阈值。

另一条 `CreatingSetsOnTheFlyTransform` 阶段的条目表明，包含左表 join key 列（唯一）值的集合构建成功。这个集合被用来过滤右表的行，表现为 `FilterBySetOnTheFlyTransform` 阶段的 30 条条目（我们只展示前两条，省略其余）。之所以是 30 条，是因为 ClickHouse 用 30 个并行流阶段流入右表的行，并用 30 个并行的 `FilterBySetOnTheFlyTransform` 阶段过滤这 30 个流。

#### 利用物理行序

如果一个或两个被连接表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)与 join key 排序顺序一致，那么全排序归并连接算法对相应表的排序阶段会被跳过。

我们可以通过审视一个 join key 与两个表排序键都匹配的 join 查询的查询流水线来验证。先检查两张被连接表的排序键：

```sql
SELECT
    name AS table,
    sorting_key
FROM system.tables
WHERE database = 'imdb_large';


┌─table───────┬─sorting_key───────────────────────┐
│ actors      │ id, first_name, last_name, gender │
│ roles       │ actor_id, movie_id                │
└─────────────┴───────────────────────────────────┘
```

我们用一个 join 查询找出每个演员的所有角色，通过 `actors` 表的 `id` 与 roles 表的 `actor_id` 连接两张示例表。这些 join key 是表排序键的前缀，使 ClickHouse 能按行在磁盘上的存储顺序读取两个表，从而跳过全排序归并算法的排序阶段。

我们审视这个查询的查询流水线：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
SETTINGS max_threads = 2, join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0, max_bytes_before_external_sort = '100M';" | dot -Tpdf > pipeline.pdf
```

![full_sorting_merge_5.png](https://clickhouse.com/uploads/full_sorting_merge_5_735b527fb6.png)

可以看到查询流水线 ① ② 以每个表两个并行流阶段开头（因为 `max_threads` 设为 2），它们把两个表的行**按序**、按块流入查询引擎。

注意排序与溢写阶段不见了。已有序的块按表归并排序，然后 ③ 通过归并（交错扫描）两条有序流识别 join 匹配。

我们运行这个没有排序与溢写阶段的查询。注意这种「按序读」优化目前只在 `max_rows_in_set_to_optimize_join` 设置被禁用时生效。有一个进行中的 [PR](https://github.com/ClickHouse/ClickHouse/pull/45909)，会在 ClickHouse 能按序读数据时自动禁用该设置。ClickHouse 目前不支持同时使用「按序优化」与预过滤。有了上面提到的 PR，「按序优化」会被优先选择：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0;

0 rows in set. Elapsed: 7.280 sec. Processed 101.00 million rows, 3.67 GB (13.87 million rows/s., 503.56 MB/s.)
```

作为对比，我们运行同一个查询但强制排序——不把 `max_rows_in_set_to_optimize_join` 设为 0：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge';

0 rows in set. Elapsed: 7.542 sec. Processed 101.00 million rows, 3.67 GB (13.39 million rows/s., 486.09 MB/s.)
```

为了进一步对比，我们运行同一个查询但强制外部排序——不把 `max_rows_in_set_to_optimize_join` 设为 0，同时降低 `max_bytes_before_external_sort` 的值：

```sql
SELECT *
FROM actors AS a
INNER JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_bytes_before_external_sort = '100M';

0 rows in set. Elapsed: 8.332 sec. Processed 139.35 million rows, 5.06 GB (16.72 million rows/s., 606.93 MB/s.)
```

我们检查最近三次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data,
    formatReadableSize(ProfileEvents['ExternalProcessingUncompressedBytesTotal']) AS data_spilled_to_disk_uncompressed,
    formatReadableSize(ProfileEvents['ExternalProcessingCompressedBytesTotal']) AS data_spilled_to_disk_compressed
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 3
FORMAT Vertical;


Row 1:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   INNER JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_bytes_before_external_sort = '100M';
query_duration:                    8 seconds
memory_usage:                      3.56 GiB
read_rows:                         139.35 million
read_data:                         4.71 GiB
data_spilled_to_disk_uncompressed: 1.62 GiB
data_spilled_to_disk_compressed:   1.09 GiB


Row 2:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge';
query_duration:                    7 seconds
memory_usage:                      5.07 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B


Row 3:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_rows_in_set_to_optimize_join = 0;
query_duration:                    7 seconds
memory_usage:                      497.88 MiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 0.00 B
data_spilled_to_disk_compressed:   0.00 B
```

Row 3 的查询运行跳过了排序与溢写阶段，执行时间最快、内存使用极低。因为两个表的数据按块、按序流经查询引擎，同时只有少数几个数据块在内存中，只需要被归并并[流出](https://clickhouse.com/docs/en/sql-reference/statements/select#implementation-details)给查询的发起方。

可以看到 Row 2 中强制排序的查询运行，排序是在内存中进行的，因为没有数据溢写到磁盘。这次运行用的内存是 Row 3 无排序运行的 10 倍。

而 Row 1 中强制外部排序的查询运行执行时间最慢，但内存使用比 Row 2 强制内存排序的运行更低。

当只有一个表的物理行序与 join key 排序顺序一致时，「按序流式」优化同样会生效。我们可以通过审视一个 join 查询的查询流水线来演示：左表按与其磁盘物理行序一致的列连接，而右表不是这种情况：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.movie_id
SETTINGS max_threads = 2, join_algorithm = 'full_sorting_merge', max_rows_in_set_to_optimize_join = 0;" | dot -Tpdf > pipeline.pdf
```

![full_sorting_merge_6.png](https://clickhouse.com/uploads/full_sorting_merge_6_34a2e6473a.png)

左表的行被两个流**按序**并行流入查询引擎。这些已有序流的排序与溢写阶段不见了。相反，右表的阶段仍然表示排序和（可能的）溢写。

## 部分归并连接

### 描述

部分归并连接是 [sort-merge join](https://en.wikipedia.org/wiki/Sort-merge_join) 的一个变体，集成进 ClickHouse [查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)。经典 sort-merge join 先按 join key 把两张表完整排序，然后归并排序结果。ClickHouse 的部分归并连接针对大表 join 时的内存最小化做了优化，只通过外部排序完整排序右表。为了最小化内存中处理的数据量，它在磁盘上创建 min-max 索引。左表总是被排序，按块在内存中完成。但如果左表的物理行序与 join key 排序顺序一致，那么内存中识别 join 匹配会更高效。

下图勾勒了 ClickHouse 实现部分归并连接的细节：

![partial_merge_1.png](https://clickhouse.com/uploads/partial_merge_1_077d65a57c.png)

查询流水线看起来与 ClickHouse [哈希 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join)的流水线非常相似。这不是巧合。部分归并连接复用了哈希 join 的流水线，因为它和哈希 join 一样有 build 与 scan 两个阶段。记住哈希 join 先从右表构建哈希表，然后扫描左表。类似地，部分归并连接先构建右表的排序版本，然后扫描左表：

① 首先，右表的所有数据被 2 个流（因为 `max_threads = 2`）[按块](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)并行流式读入内存。通过 fill 阶段，每个流入块内部的行按 join key 列的值排序，并与每个已排序块的 min-max 索引一起溢写到[临时存储](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#tmp-path)。min-max 索引为每个已排序块保存该块所含 join key 的最小值与最大值。这些 min-max 索引在第 ② 步用于最小化识别 join 匹配时内存中处理的数据量。

② 然后左表的所有数据被 2 个流（`max_threads = 2`）按块并行流入。每个块在流内经 join key 排序，然后 ③ 与磁盘上右表的已排序块做匹配。min-max 索引用于只从磁盘加载可能包含 join 匹配的右表块。

这种 join 处理策略非常省内存。无论被连接表的大小与物理行序如何都是如此。在上面的第 ① 步中，同一时刻只有少数几个右表块流经内存然后写入临时存储。在第 ② 步中，同一时刻只有少数几个左表块流经内存。第 ① 步创建的 min-max 索引有助于最小化为了识别 join 匹配而从临时存储加载进内存的右表块数量。

注意如果左表的[物理行序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)与 join key 排序顺序一致，那么这种基于 min-max 索引跳过不匹配右表块的做法最为有效。

{{< figure src="/images/posts/clickhouse/blog-0269-clickhouse-fully-supports-joins-full-sort-partial-merge-part3/02-partial.svg" caption="部分归并连接的 build/scan 两阶段：右表整体外部排序并附带 min-max 索引落盘，左表按块在内存排序后逐块与右表块归并匹配。" >}}

然而，当左表的数据块中 join key 值呈某种一般分布时，使用部分归并连接算法的代价最高。因为如果左表每个块都包含一般分布的 join key 值的一大子集，那么右表已排序块的 min-max 索引就帮不上忙，两个表的块之间实际上形成笛卡尔积：左表每个块都要从磁盘加载一大批右表已排序块。

### 支持的 join 类型

INNER、LEFT、RIGHT、FULL join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)配 ALL [strictness](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)，以及 INNER、LEFT join 类型配 ANY 与 SEMI strictness，都[受支持](https://github.com/ClickHouse/ClickHouse/blob/512b27ef27ffa5950406e3450047366b35d849cb/src/Interpreters/MergeJoin.cpp#L1147-L1160)。

### 示例

我们用部分归并算法运行示例 join 查询（join key 用被连接表排序键的前缀，以受益于上述基于 min-max 索引的性能优化）：

```sql
SELECT *
FROM actors AS a
INNER JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'partial_merge';

0 rows in set. Elapsed: 33.796 sec. Processed 101.00 million rows, 3.67 GB (2.99 million rows/s., 108.47 MB/s.)
```

现在我们运行同一个查询，但左表在磁盘上使用不同的物理顺序。我们[创建](https://pastebin.com/G6XDueBR)了一个按非 join key 列排序的 actors 表副本。也就是说行处于随机的 join key 顺序。如上所述，这是部分归并连接执行时间的最坏场景：

```sql
SELECT *
FROM actors_unsorted AS a
INNER JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'partial_merge';


0 rows in set. Elapsed: 44.872 sec. Processed 101.00 million rows, 3.67 GB (2.25 million rows/s., 81.70 MB/s.)
```

与上一次运行相比执行时间慢了 36%。

为了进一步对比，我们用全排序归并算法运行同一个查询。为了与部分归并算法公平比较，我们强制外部排序：禁用全排序归并算法的「按序流式优化」（不把 `max_rows_in_set_to_optimize_join` 设为 0），并降低 `max_bytes_before_external_sort` 的值：

```sql
SELECT *
FROM actors AS a
INNER JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'full_sorting_merge', max_bytes_before_external_sort = '100M';

0 rows in set. Elapsed: 7.381 sec. Processed 139.35 million rows, 5.06 GB (18.88 million rows/s., 685.11 MB/s.)
```

我们检查最近三次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data,
    formatReadableSize(ProfileEvents['ExternalProcessingUncompressedBytesTotal']) AS data_spilled_to_disk_uncompressed,
    formatReadableSize(ProfileEvents['ExternalProcessingCompressedBytesTotal']) AS data_spilled_to_disk_compressed
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND (hasAll(tables, ['imdb_large.actors', 'imdb_large.roles']) OR hasAll(tables, ['imdb_large.actors_unsorted', 'imdb_large.roles']))
ORDER BY initial_query_start_time DESC
LIMIT 3
FORMAT Vertical;


Row 1:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   INNER JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'full_sorting_merge',
                                   max_bytes_before_external_sort = '100M';
query_duration:                    7 seconds
memory_usage:                      3.54 GiB
read_rows:                         139.35 million
read_data:                         4.71 GiB
data_spilled_to_disk_uncompressed: 1.62 GiB
data_spilled_to_disk_compressed:   1.09 GiB

Row 2:
──────
query:                             SELECT *
                                   FROM actors_unsorted AS a
                                   INNER JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'partial_merge';
query_duration:                    44 seconds
memory_usage:                      2.20 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 5.27 GiB
data_spilled_to_disk_compressed:   3.52 GiB

Row 3:
──────
query:                             SELECT *
                                   FROM actors AS a
                                   INNER JOIN roles AS r ON a.id = r.actor_id
                                   FORMAT `Null`
                                   SETTINGS join_algorithm = 'partial_merge';
query_duration:                    33 seconds
memory_usage:                      2.21 GiB
read_rows:                         101.00 million
read_data:                         3.41 GiB
data_spilled_to_disk_uncompressed: 5.27 GiB
data_spilled_to_disk_compressed:   3.52 GiB
```

可以看到在 Row 2 与 Row 3 中，部分归并连接的两次运行使用了相同的内存和磁盘溢写数据量。然而如上面详细解释的，Row 3 中左表物理行序与 join key 顺序一致的那次运行速度更快。

即使对连接表施加了（人为强制的）全外部排序，Row 1 中全排序归并连接的执行速度仍然几乎是 Row 3 中部分归并连接执行速度的 5 倍。不过按其设计意图，部分归并连接用的内存更少。

### 查询流水线与 trace 日志

我们审视 `max_threads` 设为 2 时部分归并连接示例的查询流水线：

```bash
clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
SETTINGS max_threads = 2, join_algorithm = 'partial_merge';" | dot -Tpdf > pipeline.pdf
```

圈号、略作简化的主要阶段名称，以及加上两张被连接的表，都是为了让图与上面的抽象图对齐：

![partial_merge_2.png](https://clickhouse.com/uploads/partial_merge_2_849fdc50e7.png)

真实的查询流水线反映了我们上面的抽象版本。如前所述，部分排序归并连接复用了[哈希 join 流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#query-pipeline-1)，因为它和哈希 join 一样有 build 与 scan 阶段：部分归并连接先构建右表的排序版本，然后扫描左表。

右表块的排序，以及与左表块的归并排序，由于上述流水线复用，不会直接显示在流水线里。

为了审视这些阶段的执行，我们查看查询执行的 trace 日志：

```bash
clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.first_name = r.role
FORMAT `Null`
SETTINGS join_algorithm = 'partial_merge';"


    ...
... imdb_large.actors ... : Reading approx. 1000000 rows with 6 streams
    ...
... imdb_large.roles ... : Reading approx. 100000000 rows with 30 streams
    ...
... MergingSortedTransform: Merge sorted 1528 blocks, 100000000 rows …
    ...
```

可以看到两个表的数据分别用了 6 个和 30 个并行流，按块流入查询引擎。

一条 MergingSortedTransform 条目汇总了 join 处理：右表的 1528 个数据块、共 1 亿行被排序，随后与左表的块做归并 join。注意 1 亿行对应 1528 个数据块，相当于每块约 65445 行，这与[默认块大小](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)相符。

> 💡 **译注**：为什么「按序读」和「预过滤」这两个优化不能同时开？因为它们走的是相反的数据路径。预过滤要求先把对方表的 join key 读出来构建成集合，再回头过滤本表——这必然打乱「边读边排边流」的流水线，数据流已经被 set 的存在与否切成了两段。而按序优化恰恰要求数据从磁盘出来就直接是排好序的、可以立刻进入归并，中间不能插入任何需要「全表读完才能决定」的步骤。所以这是一个二选一：要么用集合把数据量砍掉（省的是后续排序与归并的量），要么完全不做排序（省的是排序本身）。默认情况下 ClickHouse 选择了预过滤，因为它的收益更容易泛化——毕竟大多数表在磁盘上并不是按 join key 排的。

## 小结

本文详细描述并对比了 ClickHouse 两种基于外部排序的 join 算法。

**全排序归并连接**不受内存约束，基于内存排序或外部排序，并且能利用被连接表的物理行序跳过排序阶段。这种情况下它的 join 性能可以与[哈希 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2)竞争，同时通常显著少用主内存。

**部分归并连接**针对大表 join 时的内存最小化做了优化，且总是先通过外部排序把右表完整排序。左表也总是被排序，按块在内存中完成。如果左表的物理行序与 join key 排序顺序一致，匹配过程会更高效。

下图总结并对比了本文部分 join 查询运行的内存使用与执行时间。我们始终运行同一个 join 查询、连接同一批数据，较大表在右侧，节点有 30 个 CPU 核（因此 `max_threads` 为 30）：

![comparison.png](https://clickhouse.com/uploads/comparison_0078943d0f.png)

① 这次运行中全排序归并连接跳过了排序与溢写阶段，因为两个被连接表的物理行序都与 join key 排序顺序一致。结果是执行时间最快、内存使用显著最低。

② 在两个表都做内存排序时，全排序归并连接的内存消耗最高；而 ③ 用外部排序替代内存排序后，内存消耗降低，代价是执行速度下降。

④ 部分归并连接总是通过外部排序对右表数据排序。可以看到在所有使用外部排序的 join 查询运行中，这个算法的内存使用最低。这正是它被优化的方向，代价是执行速度相对较低。左表数据也总是按块在内存中排序。但 ⑤ 可以看到，当左表的物理行序与 join key 顺序不一致时执行速度最差。

在下一篇里，我们会描述 ClickHouse 最快的 join 算法：Direct join。

敬请期待！

## 总结

- **两种算法的分野在「谁排序」**：全排序归并连接可能两个表都要排序（除非物理行序恰好匹配），部分归并连接只完整排序右表、左表按块在内存中排。这决定了后者内存更低、前者更快。
- **预过滤是最划算的一步**：默认 `max_rows_in_set_to_optimize_join=100000`，实测调到 `200000` 后 11.6 秒 → 2.16 秒、4.71 GiB → 793.30 MiB。它的适用前提是「一张表明显更小、且其 join key 唯一值能放进内存」。
- **物理行序能直接跳过排序**：join key 是排序键前缀时，7.28 秒 / 497.88 MiB，比强制排序的 7.54 秒 / 5.07 GiB 省约 10 倍内存。这与表的 `ORDER BY` 设计直接相关，是建表时就应该考虑的。
- **按序优化与预过滤互斥**：目前需要 `max_rows_in_set_to_optimize_join=0` 才能启用按序读。规划查询时要明确自己优化的是哪一项，不能既想砍数据量又想免排序。
- **部分归并连接的软肋是左表乱序**：左表 join key 呈一般分布时 min-max 索引失效，块与块之间退化成笛卡尔积，33.8 秒劣化到 44.9 秒。它是「内存最省」的选择，不是「最快」的选择。
