# ClickHouse join 内部机制：Hash Join、Parallel Hash Join、Grace Hash Join

> 原文标题：ClickHouse Joins Under the Hood - Hash Join, Parallel Hash Join, Grace Hash Join
> 原文链接：https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2
> 发布日期：2023-04-20
> 原文作者：Tom Schreiber

---

## 核心要点

- **Hash join 最通用**：支持全部 join 类型与严格度设置，且目前只有它支持 ON 子句里用 `OR` 组合多个 join key；但它的哈希表填充阶段是**单线程**的。
- 右表大小决定性能与内存：同一个 join，把小表 `actors`（100 万行）放右侧耗时 **0.817 秒 / 716 MiB**，把大表 `roles`（1 亿行）放右侧变成 **5.063 秒 / 8.95 GiB**，慢了 5 倍、内存涨 12 倍。
- **Parallel hash join** 用 `max_threads` 个并发哈希表把填充阶段并行化，实测从 5.385 秒降到 **2.639 秒**（约快 100%），但峰值内存从 8.86 GiB 涨到 **18.29 GiB**（翻了倍）。
- **Grace hash join** 是 ClickHouse 22.12 引入的非内存受限算法：按 bucket 哈希把数据切分、把暂时用不到的 bucket 溢写到临时存储，**完全不需要排序**。
- `grace_hash_join_initial_buckets = 3` 时内存 3.72 GiB（13.1 秒），改成 8 后内存降到 **2.10 GiB**（16.4 秒）——内存与速度近似线性的可调换档。
- 两个设置细节：`grace_hash_join_initial_buckets` 的值会被**向上取整到最近的 2 的幂**（写 3 实际用 4）；`memory_usage` 统计的是哈希表*预留*的内存，不等于实际填满的部分。

## 导读

上一篇讲清了 ClickHouse 支持哪些 JOIN 类型，这一篇开始拆内部：一个 join 到底在查询流水线里被拆成哪几个 stage、每个 stage 开几个线程、内存在哪一步涨上去的。作者先给出 Query Pipeline 的整体模型（数据按 block 流式进入，stage 数取决于 `max_threads`），然后逐一剖析三个基于内存哈希表的算法——Hash、Parallel Hash、Grace Hash。关键结论不是「哪个更快」，而是**每个算法的瓶颈在哪**：hash join 慢在填充哈希表只能单线程，parallel hash 用内存换掉了这个瓶颈，grace hash 用磁盘换掉了内存上限。文中所有实测数字都来自 30 核的 ClickHouse Cloud 节点，并且配了 `EXPLAIN pipeline` 生成的真实流水线图来交叉验证。读完你能看懂一条 join 查询的 EXPLAIN pipeline，并据此判断该调哪个设置。

---

## 本文是系列文章的一部分

- [Join Types supported in ClickHouse](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)
- [ClickHouse Joins Under the Hood - Full Sorting Merge Join, Partial Merge Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)
- [ClickHouse Joins Under the Hood - Direct Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)
- [Choosing the Right Join Algorithm](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5)

![join_algorithms.png](https://clickhouse.com/uploads/join_algorithms_25ae9dfa5e.png)

在[上一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins)中，我们回顾了 ClickHouse 里可用的 SQL JOIN 类型。重申一下：ClickHouse 提供完整的 SQL Join 支持。

本文开始探索 ClickHouse 中 join 执行的内部机制，好让你能为应用使用的查询优化 join。你会看到 ClickHouse 如何把这些[经典的 join 算法](https://en.wikipedia.org/wiki/Category:Join_algorithms)接到自己的查询流水线上，从而尽可能快地执行各类 join。

## 查询流水线（Query Pipeline）

ClickHouse [的设计目标就是快](https://clickhouse.com/docs/en/concepts/why-clickhouse-is-so-fast)。ClickHouse 中的查询以高度[并行](https://clickhouse.com/docs/en/about-us/distinctive-features#parallel-processing-on-multiple-cores)的方式处理，会吃掉当前服务器上所有可用资源，很多时候能把硬件推到理论极限。服务器的 CPU 核数与主存越大，查询从并行执行中获得的性能收益就越多。

[查询流水线](https://youtu.be/hP6G2Nlz_cA)决定了查询执行每个阶段的并行度。

下图展示了 ClickHouse 查询流水线在一台 4 核服务器上如何处理一个查询：

![query_pipeline.png](https://clickhouse.com/uploads/query_pipeline_5b4d07c2f6.png)

被查询的[表数据](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)会动态分散到 4 个独立并行的 stream stage 上，这些 stage 按 [block](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 为单位把数据[流式](https://clickhouse.com/docs/en/sql-reference/statements/select#implementation-details)送入 ClickHouse。因为服务器有 4 个 CPU 核，查询流水线里大多数处理阶段都由 4 个线程并行执行。

使用的线程数取决于 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 设置，它的默认值等于 ClickHouse 在其运行的机器上看到的 CPU 核数。

对**所有**查询——包括 join——查询流水线都保证表数据以高度并行、可扩展的方式被处理。

## 深入 join 算法

为了最大化资源利用率，ClickHouse 开发了 6 种不同的 join 算法。这些算法决定了一条 join 查询如何被规划与执行。ClickHouse 可以配置成在运行时[自适应](https://clickhouse.com/docs/en/about-us/distinctive-features#adaptive-join-algorithm)地选择并动态切换所使用的 join 算法，依据是资源的可用性与占用情况。不过 ClickHouse 也允许用户自己[指定](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)想要的 join 算法。下面这张图按相对内存消耗与执行时间给出了这些算法的概览：

![algorithms.png](https://clickhouse.com/uploads/algorithms_199193002c.png)

本文会详细描述并比较上图中基于内存[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)的三种 ClickHouse join 算法：

- [Hash join](#hash-join)
- [Parallel hash join](#parallel-hash-join)
- [Grace hash join](#grace-hash-join)

本文会说明 **Hash join** 算法为什么既快又最通用。**Parallel hash join** 算法在右侧表很大时可以更快，但需要更多内存。Hash join 和 parallel hash join 都是内存受限的。而 **Grace hash join** 是一个非内存受限的版本，会把数据临时溢写到磁盘。Grace hash join 不需要对数据做任何排序，因此绕开了其他同样溢写磁盘的 join 算法（例如 (partial) merge join，我们会在第二部分讲到）的一些性能挑战。

在[下一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)中，我们会看上面那两张基于[外部排序](https://en.wikipedia.org/wiki/External_sorting)的算法：

- [Full sorting merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join)
- [Partial merge join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#partial-merge-join)

好东西留到最后：我们会在另一篇[文章](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4)里结束对 ClickHouse join 算法的探索，那一篇描述上图中 ClickHouse 最快的 join 算法：

- [Direct join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join)

## 测试数据与资源

所有示例查询都使用上一篇介绍过的规范化 [IMDB](https://en.wikipedia.org/wiki/IMDb) 数据集中的两张表：

![schema.png](https://clickhouse.com/uploads/schema_c476eca99a.png)

为了有足够大的数据可测，我们在新库 `imdb_large` 中[生成](https://gist.github.com/tom-clickhouse/5d391b45a1c19948ed6d43c87cf7e788)了这两张表的大号版本。

下面的查询列出示例表的行数与未压缩数据量：

```sql
SELECT
    table,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_uncompressed
FROM system.parts
WHERE (database = 'imdb_large') AND active
GROUP BY table
ORDER BY table ASC;

┌─table──┬─rows───────────┬─data_uncompressed─┐
│ actors │ 1.00 million   │ 21.81 MiB         │
│ roles  │ 100.00 million │ 2.63 GiB          │
└────────┴────────────────┴───────────────────┘
```

所有示意图为了保持简洁易读，都用设置 `max_threads = 2` 人为压低了 ClickHouse 查询流水线内部的并行度。

但在所有示例查询的实际运行中，我们用的是 `max_threads` 的默认值。

如前所述，`max_threads` 默认被设为 ClickHouse 在其运行的机器上看到的 CPU 核数。这些示例使用一个 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务，其中单个节点有 30 个 CPU 核：

```sql
SELECT getSetting('max_threads');

┌─getSetting('max_threads')─┐
│                        30 │
└───────────────────────────┘
```

现在开始探索 ClickHouse 的 join 算法。我们从最通用的一个开始：hash join。

## Hash join

### 说明

一个内存[哈希表](https://en.wikipedia.org/wiki/Hash_table)每秒[可以](https://github.com/ClickHouse/ClickHouse/issues/33582)处理 2.5 亿次完全随机的查找（如果哈希表能装进 CPU 缓存，则超过 10 亿次）。这种极快的查找能力，使得在无法或不便利用表排序的场景下，内存哈希表成为 ClickHouse 中[实现 join 的天然通用选择](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)。

在 ClickHouse 可用的 join 实现中，hash join 算法是最通用的一个。下图展示接入 ClickHouse [查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)的 [hash join 算法](https://en.wikipedia.org/wiki/Hash_join)：

![hash.png](https://clickhouse.com/uploads/hash_4131734f7e.png)

我们可以看到：

① 右侧表的全部数据被流式（因为 `max_threads = 2`，由 2 个线程并行）读入内存，然后 ClickHouse 用这些数据填充一个内存哈希表。

② 左侧表的数据被流式（同样由 2 个线程并行）读入，③ 通过查询哈希表完成 join。

注意，因为 ClickHouse 是拿右侧表在内存里建哈希表，所以**把小表放在 JOIN 右侧更省内存**。下面我们会演示这一点。

还要注意，[哈希表](https://en.wikipedia.org/wiki/Hash_table)是 ClickHouse 的[关键数据结构](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)。根据每个具体查询，特别地根据 join key 列的类型与 join [严格度](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)，ClickHouse 会自动[选择](https://clickhouse.com/docs/en/concepts/why-clickhouse-is-so-fast#attention-to-low-level-details) 30 多种变体中的一种。

### 支持的 join 类型

支持所有 join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)与[严格度](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)设置。另外，目前只有 hash join 支持在 ON 子句里用 `OR` 组合多个 join key。

想更深入一层的读者可以看源码，那里对这些类型与设置如何被 hash join 算法实现有非常[详细的描述](https://github.com/ClickHouse/ClickHouse/blob/23.3/src/Interpreters/HashJoin.h#L79)。

### 示例

我们用两次查询运行来演示 hash join 算法。

较小的表在右侧：

```sql
SELECT *
FROM roles AS r
JOIN actors AS a ON r.actor_id = a.id
FORMAT `Null`
SETTINGS join_algorithm = 'hash';

0 rows in set. Elapsed: 0.817 sec. Processed 101.00 million rows, 3.67 GB (123.57 million rows/s., 4.49 GB/s.)
```

较大的表在右侧：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'hash';

0 rows in set. Elapsed: 5.063 sec. Processed 101.00 million rows, 3.67 GB (19.95 million rows/s., 724.03 MB/s.)
```

我们可以查询 [query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) [系统表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)来查看最近两次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;

Row 1:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'hash'
query_duration: 5 seconds
memory_usage:   8.95 GiB
read_rows:      101.00 million
read_data:      3.41 GiB

Row 2:
──────
query:          SELECT *
                FROM roles AS r
                JOIN actors AS a ON r.actor_id = a.id
                FORMAT `Null`
                SETTINGS join_algorithm = 'hash'
query_duration: 0 seconds
memory_usage:   716.44 MiB
read_rows:      101.00 million
read_data:      3.41 GiB
```

正如预期，把小表 `actors` 放在右侧的 join 查询，内存消耗明显低于把大表 `roles` 放在右侧的那个。

注意上面标出的峰值内存 8.95 GiB 与 716.44 MiB，都大于对应右侧表的未压缩大小 2.63 GiB 与 21.81 MiB。原因是哈希表的大小是先按 join key 列的类型选定的，然后按某个内部哈希表缓冲大小的整数倍[动态](https://github.com/ClickHouse/ClickHouse/blob/23.3/src/Common/HashTable/HashTable.h#L234)[增长](https://godbolt.org/z/cKjaTe3Mf)。`memory_usage` 指标统计的是为哈希表预留的总内存，尽管它可能并没有被完全填满。

两次查询执行中，ClickHouse 读取的总行数（与数据量）是一样的：从 roles 表读 1 亿行 + 从 actors 表读 100 万行。然而把较大的 roles 表放在右侧的那个 join 查询慢了 **5 倍**。这是因为默认的 hash join 在「把右侧表的行插入哈希表」这一步**不是线程安全**的，所以哈希表的填充阶段只用一个线程跑。我们可以通过检查真实的查询流水线来复核这一点。

### 查询流水线

我们可以用 [ClickHouse 命令行客户端](https://clickhouse.com/docs/en/interfaces/cli)（快速安装说明在[这里](https://clickhouse.com/docs/en/install#quick-install)）来检查一条 hash join 查询的 ClickHouse 查询流水线。我们用 [EXPLAIN](https://clickhouse.com/docs/en/sql-reference/statements/explain) 语句把查询流水线打印成 [DOT](https://en.wikipedia.org/wiki/DOT_(graph_description_language)) 图描述语言，再用 [Graphviz](https://en.wikipedia.org/wiki/Graphviz) dot 渲染成 pdf：

```sql
./clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors a
JOIN roles r ON a.id = r.actor_id
SETTINGS max_threads = 2, join_algorithm = 'hash';" | dot -Tpdf > pipeline.pdf
```

我们用上面抽象示意图里同样的圈号标注了流水线，略微简化了主要 stage 的名字，并加上了被 join 的两张表，好让两张图对齐：

![hash_pipeline.png](https://clickhouse.com/uploads/hash_pipeline_cc4f2381f2.png)

可以看到查询流水线 ① 以两个并行的 stream stage 开头（因为 `max_threads` 设为 2），用于流式读取右侧表的数据，随后是一个单一的 fill stage 用于填充哈希表。另外两个并行 stream stage ② 与两个并行 join stage ③ 用于流式读取并 join 左侧表的数据。

如前所述，默认的 hash join 算法在把右侧表的行插入哈希表时不是线程安全的。因此上面的流水线里用一个 resize stage 把两个负责读取右侧表数据的线程收敛成单线程的 fill stage。这会成为查询运行时的瓶颈。如果右侧表很大——就像上面两次查询运行中，把大 `roles` 表放在右侧的那个慢了 5 倍。

{{< figure src="/images/posts/clickhouse/blog-0270-clickhouse-fully-supports-joins-hash-joins-part2/01-flow.svg" caption="hash join 的 query pipeline：右侧表由 2 个 stream stage 并行读入，经 resize 收敛成单线程的 fill stage 建表，左侧表再以 2 个 stream stage 读入并做哈希查找。瓶颈就在中间那一个 fill stage。" >}}

不过[从](https://presentations.clickhouse.com/release_22.7/#14) ClickHouse 22.7 版本起，对于大表，从右侧表构建哈希表的过程可以用 parallel hash 算法显著加速。

## Parallel hash join

### 说明

parallel hash join 算法是 hash join 的一个变体：它把输入数据切分，以便并发构建多个哈希表，用更高的内存开销换取 join 加速。下图勾勒了这个算法的[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)：

![parallel_hash.png](https://clickhouse.com/uploads/parallel_hash_6e944127fa.png)

上图表明：

① 右侧表的全部数据被流式（因为 `max_threads = 2`，由 2 个线程并行）读入内存。数据是[按 block](https://www.youtube.com/watch?v=hP6G2Nlz_cA&feature=youtu.be) 流式进入的。对每个流式 block 中的行，按每行 join key 施加哈希函数，把它们切分到 2 个 bucket（`max_threads = 2`）中。上图中用橙色与蓝色示意了这一点。与此同时，每个 bucket 用一个线程填充一个内存哈希表。注意，用于把行切分到 bucket 的哈希函数，与哈希表内部使用的哈希函数**不是**同一个。

② 左侧表的数据被流式（由 2 个线程并行）读入，对每行的 join key 施加与步骤 ① 相同的「bucket 哈希函数」以确定对应的哈希表，然后 ③ 通过查询对应哈希表完成 join。

注意 `max_threads` 设置决定并发哈希表的数量。稍后我们会通过检查真实查询流水线来演示这一点。

### 支持的 join 类型

支持 INNER 与 LEFT 两种 join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)，以及除 ASOF 之外的所有[严格度](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)设置（见[源码](https://github.com/ClickHouse/ClickHouse/blob/23.3/src/Interpreters/TableJoin.cpp#L745)）。

### 示例

下面我们来比较同一条查询下 hash 与 parallel hash 两种算法的运行时间和峰值内存消耗。

hash join，较大的表在右侧：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'hash';

0 rows in set. Elapsed: 5.385 sec. Processed 101.00 million rows, 3.67 GB (18.76 million rows/s., 680.77 MB/s.)
```

parallel hash join，较大的表在右侧：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'parallel_hash';

0 rows in set. Elapsed: 2.639 sec. Processed 101.00 million rows, 3.67 GB (38.28 million rows/s., 1.39 GB/s.)
```

查看最近两次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;

Row 1:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'parallel_hash'
query_duration: 2 seconds
memory_usage:   18.29 GiB
read_rows:      101.00 million
read_data:      3.41 GiB

Row 2:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'hash'
query_duration: 5 seconds
memory_usage:   8.86 GiB
read_rows:      101.00 million
read_data:      3.41 GiB
```

parallel hash join 比标准 hash join 大约快了 100%，但峰值内存消耗翻了一倍多——尽管两次查询读取的行数与数据量、以及右侧表的大小完全相同。

内存消耗高这么多的原因是：这条查询跑在一个 30 核节点上，因此 `max_threads` 设置是 30。这意味着（如下文所示）用了 30 个并发哈希表。如前所述，每个哈希表的大小是先按 join key 列的类型选定的，然后按某个内部哈希表缓冲大小的整数倍动态增长。这些哈希表很可能并没有被完全填满，但 `memory_usage` 指标统计的是为它们预留的总内存。

### 查询流水线

我们提到 `max_threads` 设置决定并发哈希表的数量。可以通过检查真实查询流水线来验证。

首先，检查 `max_threads` 设为 2 时 parallel hash join 查询的流水线：

```sql
./clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors a
JOIN roles r ON a.id = r.actor_id
SETTINGS max_threads = 2, join_algorithm = 'parallel_hash';" | dot -Tpdf > pipeline.pdf
```

照例，我们用上面抽象示意图里同样的圈号标注了流水线，略微简化了主要 stage 名字，并加上被 join 的两张表以对齐两张图：

![parallel_hash_pipeline_1.png](https://clickhouse.com/uploads/parallel_hash_pipeline_1_2f1c9a0007.png)

可以看到存在两个并发 fill stage，并行地用右侧表的数据填充两个哈希表。此外还有两个并发 join stage，用于 join（以查询哈希表的形式）左侧表的数据。

注意上面的查询流水线里用 resize stage 在所有 fill stage 与所有 join stage 之间建立了显式连接：所有 join stage 都应等到所有 fill stage 完成。

接下来，检查 `max_threads` 设为 4 时 parallel hash join 查询的流水线：

```sql
./clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors a
JOIN roles r ON a.id = r.actor_id
SETTINGS max_threads = 4, join_algorithm = 'parallel_hash';" | dot -Tpdf > pipeline.pdf
```

![parallel_hash_pipeline_2.png](https://clickhouse.com/uploads/parallel_hash_pipeline_2_9475d24433.png)

现在变成四个并发 fill stage，并行地用右侧表的数据填充四个哈希表；也有四个并发 join stage 用于 join 左侧表的数据。

原始 [PR](https://github.com/ClickHouse/ClickHouse/pull/36415) 中的测量表明，加速比与并行度几乎呈线性关系。

## Grace hash join

### 说明

上面描述的 hash 与 parallel hash 两种算法都很快，但都是内存受限的。如果右侧表装不进主存，ClickHouse 会抛出 OOM 异常。这种情况下，ClickHouse 用户可以牺牲性能，改用 (partial) merge 算法（在[下一篇](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3)描述），它会把表数据（部分）排序后写入外部存储，再做归并。

幸运的是，ClickHouse 22.12 [引入](https://clickhouse.com/blog/clickhouse-release-22-12)了另一种 join 算法「grace hash」，它非内存受限、但仍基于哈希表，因此不需要对数据做任何排序。这绕开了 (partial) merge 算法的一些性能挑战。

该算法用两阶段的方式来完成数据 join。我们的实现与[经典算法描述](https://www.youtube.com/watch?v=GRONctC_Uh0)略有差异，以便契合我们的[查询流水线](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)。下图展示第一阶段：

![grace_hash_1.png](https://clickhouse.com/uploads/grace_hash_1_97a605582f.png)

① 右侧表的全部数据按 block 流式（由 2 个线程并行）读入内存。对每个流式 block 中的行，按每行 join key 施加哈希函数，把它们切分到 3 个 bucket（因为 `grace_hash_join_initial_buckets = 3`）中。上图中用橙色、蓝色、绿色示意。用第一个（橙色）bucket 的行填充一个内存哈希表。右侧表另外两个（绿色与蓝色）bucket 的 join 被延迟，做法是把它们存入[临时存储](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#tmp-path)。

注意，如果内存中的哈希表增长超过内存上限（由 `max_bytes_in_join` 设定），ClickHouse 会动态增加 bucket 数量并重算每一行所属的 bucket；不属于当前 bucket 的行会被刷出并重新分配。

另请注意，ClickHouse 会把 `grace_hash_join_initial_buckets` 的设置值[向上取整](https://github.com/ClickHouse/ClickHouse/blob/23.3/src/Interpreters/GraceHashJoin.cpp#L289)到最近的 2 的幂。因此 3 被向上取整为 4，实际用了 4 个初始 bucket。我们的示意图里用 3 个 bucket 只是为了易读，与 4 个 bucket 的内部行为没有关键差别。

② 左侧表的数据由 2 个线程并行流式读取（`max_threads = 2`），对每行 join key 施加与步骤 ① 相同的「bucket 哈希函数」以确定对应的 bucket。属于第一个 bucket 的行被 ③ join（因为对应的哈希表就在内存里）；其他 bucket 的 join 同样被延迟，先存入临时存储。

步骤 ① 与 ② 的关键在于：「bucket 哈希函数」会把相同的值**一致地**分配到同一个 bucket，从而有效地对数据分区，靠[分解](https://en.wikipedia.org/wiki/Lossless_join_decomposition)把问题解决掉。

在第二阶段，ClickHouse 处理落在磁盘上的剩余 bucket。这些剩余 bucket **顺序**处理。下面两张图示意这个过程：第一张图展示蓝色 bucket 先被处理，第二张图展示最后一个绿色 bucket 的处理。

![grace_hash_2.png](https://clickhouse.com/uploads/grace_hash_2_633536e992.png)

![grace_hash_3.png](https://clickhouse.com/uploads/grace_hash_3_723d5b5030.png)

① ClickHouse 用右侧表的数据为每个 bucket 构建哈希表。

同样地，如果 ClickHouse 内存耗尽，它会动态增加 bucket 数量。

② 一旦某个右侧表 bucket 的哈希表建好，ClickHouse 就流式读取对应的左侧表 bucket 的数据，③ 完成这一对的 join。

注意在这一阶段，可能会有一些行属于当前 bucket 之外的其它 bucket——因为它们在 bucket 数被动态增加之前就已经被存入临时存储了。这种情况下，ClickHouse 会把它们存进新的实际 bucket 并继续处理。

这个过程对所有剩余 bucket 重复进行。

### 支持的 join 类型

支持 INNER 与 LEFT 两种 join [类型](https://clickhouse.com/docs/en/sql-reference/statements/select/join#supported-types-of-join)，以及除 ASOF 之外的所有[严格度](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_default_strictness)设置（见[源码](https://github.com/ClickHouse/ClickHouse/blob/23.3/src/Interpreters/GraceHashJoin.cpp#L305)）。

### 示例

下面比较同一条 join 查询分别用 hash join 与 grace hash join 算法运行的时间和峰值内存消耗。

hash join，较大的表在右侧：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'hash';

0 rows in set. Elapsed: 5.038 sec. Processed 101.00 million rows, 3.67 GB (20.05 million rows/s., 727.61 MB/s.)
```

grace hash join，较大的表在右侧：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 3;

0 rows in set. Elapsed: 13.117 sec. Processed 101.00 million rows, 3.67 GB (7.70 million rows/s., 279.48 MB/s.)
```

取最近两次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;

Row 1:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 3
query_duration: 13 seconds
memory_usage:   3.72 GiB
read_rows:      101.00 million
read_data:      3.41 GiB

Row 2:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'hash'
query_duration: 5 seconds
memory_usage:   8.96 GiB
read_rows:      101.00 million
read_data:      3.41 GiB
```

正如预期，hash join 更快。不过 grace hash join 只消耗了一半的峰值主存。

grace hash join 的主存消耗还可以通过增大 `grace_hash_join_initial_buckets` 设置进一步降低。下面把该设置设为 8 重跑查询来演示：

```sql
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 8;

0 rows in set. Elapsed: 16.366 sec. Processed 101.00 million rows, 3.67 GB (6.17 million rows/s., 224.00 MB/s.)
```

查一下最近两次查询运行的运行时统计：

```sql
SELECT
    query,
    formatReadableTimeDelta(query_duration_ms / 1000) AS query_duration,
    formatReadableSize(memory_usage) AS memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) AS read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND hasAll(tables, ['imdb_large.actors', 'imdb_large.roles'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical;

Row 1:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 8
query_duration: 16 seconds
memory_usage:   2.10 GiB
read_rows:      101.00 million
read_data:      3.41 GiB

Row 2:
──────
query:          SELECT *
                FROM actors AS a
                JOIN roles AS r ON a.id = r.actor_id
                FORMAT `Null`
                SETTINGS join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 3
query_duration: 13 seconds
memory_usage:   3.72 GiB
read_rows:      101.00 million
read_data:      3.41 GiB
```

用 8 个初始 bucket 的 grace hash join 运行，主存消耗比 3 个初始 bucket 的运行少了约 **70%**。以更高的执行时间为代价，内存消耗可以随着 bucket 数量的增加而相当线性地下降。

注意，如前所述并在下面演示：ClickHouse 总是把 `grace_hash_join_initial_buckets` 的设置值向上取整到最近的 2 的幂。因此把 `grace_hash_join_initial_buckets` 设为 3 的那次查询运行，实际用的是 4 个初始 bucket。

> 💡 **译注**：为什么取整到 2 的幂而不是随便一个值？bucket 数是靠哈希值的低位比特（`hash & (n-1)`）来映射的，只有 2 的幂才能用位与运算替代取模，且能保证哈希值均匀落桶。grace hash 的分配函数在运行中还要被重复调用（动态加 bucket 时重算），所以这个操作必须在每条行上都足够廉价。理解这一点也能解释为什么「3 个 bucket」和「4 个 bucket」在示意图上看起来一样快——实际跑的一直是 4 个。

### 查询流水线

我们检查一条 `max_threads` 设为 2、`grace_hash_join_initial_buckets` 设为 3 的 grace hash join 查询的流水线：

```sql
./clickhouse client --host ekyyw56ard.us-west-2.aws.clickhouse.cloud --secure --port 9440 --password <PASSWORD> --database=imdb_large --query "
EXPLAIN pipeline graph=1, compact=0
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT `Null`
SETTINGS max_threads = 2, join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 3';" | dot -Tpdf > pipeline.pdf
```

加上的圈号、略微简化的主要 stage 名字，以及补上的两张被 join 的表，都是为了与上面的抽象示意图对齐：

![grace_hash_pipeline.png](https://clickhouse.com/uploads/grace_hash_pipeline_ce93ef41d6.png)

可以看到 ① 用两个并行 stream stage（`max_threads=2`）把右侧表的数据流式读入内存；也能看到两个并行 fill stage 用于填充一个内存哈希表。另外两个并行 stream stage ② 与两个并行 join stage ③ 用于读取并 join 左侧表的数据。一个 delay stage 表示部分 join stage 被推迟。

不过我们在流水线里看不到 bucket 的数量，因为 bucket 的创建是动态的、取决于内存压力，ClickHouse 会在需要时动态增加数量。所有 bucket 都在 `Delayed…Transform` 这些 stage 里处理。

要查看创建与处理的 bucket 数量，我们需要检查 grace hash join 查询的**实际执行**，做法是让 ClickHouse 在执行期间把 trace 级别日志送给命令行客户端。

我们执行这条 grace hash join 查询，`max_threads` 设为 2、`grace_hash_join_initial_buckets` 设为 3（注意 `send_logs_level='trace'` 设置）：

```sql
./clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT Null
SETTINGS max_threads = 2, join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 3;"

    ...
... GraceHashJoin: Initialize 4 buckets
... GraceHashJoin: Joining file bucket 0
    ...
... imdb_large.actors ...: Reading approx. 1000000 rows with 2 streams
    ...
... imdb_large.roles ...: Reading approx. 100000000 rows with 2 streams
    ...
... GraceHashJoin: Joining file bucket 1
... GraceHashJoin: Loaded bucket 1 with 250000(/25000823) rows
    ...
... GraceHashJoin: Joining file bucket 2
... GraceHashJoin: Loaded bucket 2 with 250000(/24996460) rows
    ...
... GraceHashJoin: Joining file bucket 3
... GraceHashJoin: Loaded bucket 3 with 250000(/25000742) rows
    ...
... GraceHashJoin: Finished loading all 4 buckets
    ...
```

现在可以看到创建的是 4 个（而不是 3 个）初始 bucket。因为如前所述，ClickHouse 总是把 `grace_hash_join_initial_buckets` 的设置值向上取整到最近的 2 的幂。我们还能看到每张表用 2 个并行 stream stage 读取该表的行，两张表对应的第一个 bucket（上面 trace 日志里的 bucket 0）被立即 join。

其余 3 个 bucket 被写入磁盘，之后顺序加载以完成 join。可以看到两张表的 100 万行与 1 亿行被**均匀**切分——每个 bucket 分别是 25 万行与约 2500 万行。

作为对比，我们执行 `max_threads` 设为 4、`grace_hash_join_initial_buckets` 设为 8 的 grace hash join 查询：

```sql
./clickhouse client --host ea3kq2u4fm.eu-west-1.aws.clickhouse.cloud --secure --password <PASSWORD> --database=imdb_large --send_logs_level='trace' --query "
SELECT *
FROM actors AS a
JOIN roles AS r ON a.id = r.actor_id
FORMAT Null
SETTINGS max_threads = 4, join_algorithm = 'grace_hash', grace_hash_join_initial_buckets = 8;"

    ...
... GraceHashJoin: Initialize 8 buckets
... GraceHashJoin: Joining file bucket 0
    ...
... imdb_large.actors ...: Reading approx. 1000000 rows with 4 streams
    ...
... imdb_large.roles ...: Reading approx. 100000000 rows with 4 streams
    ...
...  GraceHashJoin: Joining file bucket 1
...  GraceHashJoin: Loaded bucket 1 with 125000(/12502068) rows
    ...
...  GraceHashJoin: Joining file bucket 2
...  GraceHashJoin: Loaded bucket 2 with 125000(/12498406) rows
    ...
...  GraceHashJoin: Joining file bucket 3
...  GraceHashJoin: Loaded bucket 3 with 125000(/12502699) rows
    ...
...  GraceHashJoin: Joining file bucket 4
...  GraceHashJoin: Loaded bucket 4 with 125000(/12498074) rows
    ...
...  GraceHashJoin: Joining file bucket 5
...  GraceHashJoin: Loaded bucket 5 with 125000(/12498755) rows
    ...
...  GraceHashJoin: Joining file bucket 6
...  GraceHashJoin: Loaded bucket 6 with 125000(/12498054) rows
    ...
...  GraceHashJoin: Joining file bucket 7
...  GraceHashJoin: Loaded bucket 7 with 125000(/12498043) rows
    ...
...  GraceHashJoin: Finished loading all 8 buckets
    ...
```

可以看到创建了 8 个初始 bucket，并且每张表用 4 个并行 stream stage 读取该表的行。

## 小结

本文详细描述并比较了 3 种基于内存哈希表的 ClickHouse join 算法。

**Hash join** 算法快且最通用，支持所有 join 类型与严格度设置，但内存哈希表的构建是单线程的，如果右侧表非常大就会成为瓶颈。

**Parallel hash join** 算法通过并发构建多个哈希表，在右侧表很大时可以更快，但需要更多内存。

**Grace hash join** 算法是非内存受限的版本，它把输入数据切成 bucket，其中一些被卸载到磁盘，之后再顺序地在内存中处理。

下图汇总了本文所有 join 查询运行（`max_threads` 设为 30、较大的表在右侧）的内存消耗与执行时间：

![summary.png](https://clickhouse.com/uploads/summary_3a1012bede.png)

在本系列的后续部分，我们会探索 ClickHouse 中剩余的 3 种 join 算法：

- Full sorting merge join
- Partial merge join
- Direct join

敬请期待！

---

## 总结

- **一条 join 查询的执行结构是固定的**：右侧表 → stream stage → （可能经过 resize 收敛）→ fill stage 建哈希表 → 左侧表 stream stage → join stage 查表。看懂 `EXPLAIN pipeline` 上 stage 的个数与连接关系，就能直接读出瓶颈在哪。
- **hash join 的瓶颈是那一个 fill stage**：因为插入哈希表不是线程安全的，两个 stream 线程被 resize 收敛成一个。右侧表越大，这段串行时间越长——这就是 1 亿行放右侧慢 5 倍的唯一原因。
- **parallel hash 是拿内存换这个瓶颈**：`max_threads=30` 意味着 30 个哈希表，每个都按自己的 key 类型预留缓冲，所以峰值内存从 8.86 GiB 涨到 18.29 GiB。内存预算紧的时候不要盲目开它。
- **grace hash 是内存不够时的正解**：`grace_hash_join_initial_buckets` 是一个可以在「内存」和「时间」之间连续调节的旋钮，而且不要求数据有序。相比 (partial) merge 类算法，省掉了排序这一步。
- **实测数字要标注上下文**：文中 5 秒 vs 2.6 秒、8.86 GiB vs 18.29 GiB 都是在 30 核 / 大表在右侧的条件下测的。换硬件、换数据分布，结论的倍率会变，但「谁受内存限制、谁受线程限制」的定性判断不变。
- 一句话概括：三种算法解决的是同一个问题的三个不同约束版本——通用与快（hash）、更快但更吃内存（parallel hash）、省内存但要落盘（grace hash）。
