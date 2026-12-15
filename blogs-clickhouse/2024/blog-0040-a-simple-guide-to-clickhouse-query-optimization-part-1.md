# ClickHouse 查询优化简明指南（上）

> 原文标题：A simple guide to ClickHouse query optimization: part 1
> 原文链接：https://clickhouse.com/blog/a-simple-guide-to-clickhouse-query-optimization-part-1
> 发布日期：2024-12-11
> 原文作者：Lionel Palacin

---

## 核心要点

- 排查慢查询的起点是 `system.query_log`：`query_duration_ms` 看耗时，`read_rows` 看扫描量，`memory_usage` 与 `ProfileEvents` 看资源消耗。
- NYC Taxi 数据集 3.29 亿行，三条样例查询全都跑满全表扫描、每条耗时 1.4–1.7 秒、峰值内存 400 MiB 以上——慢的根因是建表时让 ClickHouse 自动推断 schema 且没有主键。
- 只做基础 schema 优化（去掉不必要的 `Nullable`、改用 `LowCardinality`、缩小数值类型），三条查询分别降到 **1.353 / 1.171 / 1.188 秒**，表从 **7.38 GiB 压到 4.89 GiB**（省约 34%）。
- 再加上主键 `(passenger_count, pickup_datetime, dropoff_datetime)` 后，Query 2 从 1.419 秒降到 **0.248 秒**，扫描行数从 3.29 亿降到 **4146 万**，峰值内存从 546.75 MiB 降到 173.50 MiB。
- ClickHouse 的主键不保证唯一性、不做完整性约束，它是**稀疏索引 + 磁盘排序**，作用是让查询少读数据——这是它与传统关系库最根本的分歧。
- 默认 granule 是 **8192 行**（由 `index_granularity` 决定），主键索引只存每个 granule 首行的指针。

## 导读

这篇文章回答一个很实际的问题：手上有一套已经跑起来的 ClickHouse 部署，查询慢得不对劲，应该按什么顺序去查、去改。作者给出一条可操作的路：先用 `query_log` 找出慢查询并用 `EXPLAIN` 看清它在做什么，然后从 schema 层面做零风险的改造，最后才动主键。文中所有数字都来自同一个 3.29 亿行的 NYC Taxi 数据集，改造前后可以直接对比，因此「改哪一层、能拿回多少」是量化过的。读完你能带走一套排查流程，以及一个容易被忽略的判断：ClickHouse 里的主键不是用来约束数据的，而是用来决定读取顺序的。

---

> ClickHouse 查询优化的最新指引（面向 2026 及以后）见 [The definitive guide to ClickHouse query optimization](https://clickhouse.com/resources/engineering/clickhouse-query-optimisation-definitive-guide?utm_medium=clickhouse&utm_source=blog&ref=a-simple-guide-to-clickhouse-query-optimization-part-1)

几个月前我开始在 ClickHouse 的产品市场工程团队工作。我来自 Elastic，那边我专注搜索解决方案，所以关于 ClickHouse 和 OLAP 数据库总体上有很多要学。

在 ClickHouse 的头几个项目之一，是参与把新的 [ClickHouse Playground](https://sql.clickhouse.com/) 做出来。Playground 里有很多不同的数据集，对学习 ClickHouse 来说再合适不过。

在发布 ClickHouse Playground 的过程中，我对用户体验产生了好奇，也想知道我们提供的一些示例查询是不是还有优化空间。多亏了随处可见的学习材料——[点播课程](https://clickhouse.com/learn)、[视频](https://www.youtube.com/@ClickHouseDB/videos)、[文档](https://clickhouse.com/docs)和[博客](https://clickhouse.com/blog)——我学到了不少优化 ClickHouse 查询的方法。这是两篇系列文章的第一篇，我会分享一些技巧。

上篇先介绍 ClickHouse 提供的、用来排查慢查询的工具，然后讨论基础优化与主键的重要性。下一篇会讲更进阶的优化手段，比如 [projection](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection)、[materialized view](https://clickhouse.com/docs/en/materialized-view) 和[数据跳过索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)。

## 理解查询性能

考虑性能优化的最佳时机，是在你第一次往 ClickHouse 灌数据之前设计[数据 schema](https://clickhouse.com/docs/en/data-modeling/schema-design)的时候。

但说实话，很难预测数据会涨到多大、会跑哪些类型的查询。

所以，如果你还没开始用 ClickHouse，也许可以跳过这一节，直接到下一节看基础优化和主键的重要性。

但如果你已经有一套部署、手上有些想改进的查询，第一步就是搞清这些查询实际表现如何，以及为什么有的几毫秒就返回、有的要慢得多。

ClickHouse 提供了一整套丰富的工具，帮你理解查询是怎么被执行的、执行过程中消耗了哪些资源。

本节我们就来看这些工具以及怎么用。

## 总体考虑

要理解查询性能，先看看 ClickHouse 执行一条查询时发生了什么。

下面这段刻意做了简化、也走了一些捷径；目的不是用细节淹没你，而是让你快速建立基本概念。更多信息可以查阅[查询分析器文档](https://clickhouse.com/docs/en/guides/developer/understanding-query-execution-with-the-analyzer)。

从很高的层面看，ClickHouse 执行查询时会经历这些阶段：

{{< figure src="/images/posts/clickhouse/blog-0040-a-simple-guide-to-clickhouse-query-optimization-part-1/01-flow.svg" caption="查询执行的四个阶段：解析与分析产出通用执行计划，优化阶段裁剪数据并构建查询管道，管道阶段并行执行过滤/聚合/排序，最终处理把结果合并排序后返回。" >}}

  - **查询解析与分析**

查询被解析和分析，并生成一个通用的查询执行计划。

  - **查询优化**

查询执行计划被优化，不必要的数据被裁掉，然后从查询计划构建出查询管道。

  - **查询管道执行**

数据被并行读取与处理。这个阶段 ClickHouse 真正执行过滤、聚合、排序等查询操作。

  - **最终处理**

结果被合并、排序、格式化成最终结果，再发给客户端。

现实中发生的[优化](https://clickhouse.com/docs/en/concepts/why-clickhouse-is-so-fast)很多，本指南后面还会讨论一些，但现在这些核心概念已经足以让我们理解 ClickHouse 执行查询时后台在干什么。

有了这个高层理解，接下来看看 ClickHouse 提供了哪些工具、如何用它们追踪影响查询性能的指标。

## 演示环境

如引言所述，我们最近部署了 [ClickHouse Playground](https://sql.clickhouse.com/) 演示环境，任何人都可以用它在不同数据集上玩 ClickHouse。这个环境跑在 ClickHouse Cloud 上，有几百个用户在用。

![clickhouse-playground.png](https://clickhouse.com/uploads/clickhouse_playground_0600aa3c0e.png)

我会用这个环境来演示我优化查询性能的思路。

### 数据集

ClickHouse Playground 提供的数据集之一是 NYC Taxi，包含纽约市的出租车行程数据。我们把 NYC taxi 数据集**未做任何优化**地灌了进去。

下面是把数据从 S3 桶建表并插入的命令。注意我们**故意**让 schema 从数据里推断。

```sql
-- 用推断出的 schema 建表
CREATE TABLE trips_small_inferred
ORDER BY () EMPTY
AS SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/clickhouse-academy/nyc_taxi_2009-2010.parquet');

-- 把数据插入到推断 schema 的表
INSERT INTO trips_small_inferred
SELECT *
FROM s3Cluster
('default','https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/clickhouse-academy/nyc_taxi_2009-2010.parquet');
```

来看看从数据自动推断出的表 schema。

```sql
--- 显示推断出的表 schema
SHOW CREATE TABLE trips_small_inferred

Query id: d97361fd-c050-478e-b831-369469f0784d

CREATE TABLE nyc_taxi.trips_small_inferred
(
    `vendor_id` Nullable(String),
    `pickup_datetime` Nullable(DateTime64(6, 'UTC')),
    `dropoff_datetime` Nullable(DateTime64(6, 'UTC')),
    `passenger_count` Nullable(Int64),
    `trip_distance` Nullable(Float64),
    `ratecode_id` Nullable(String),
    `pickup_location_id` Nullable(String),
    `dropoff_location_id` Nullable(String),
    `payment_type` Nullable(Int64),
    `fare_amount` Nullable(Float64),
    `extra` Nullable(Float64),
    `mta_tax` Nullable(Float64),
    `tip_amount` Nullable(Float64),
    `tolls_amount` Nullable(Float64),
    `total_amount` Nullable(Float64)
)
ORDER BY tuple()
```

## 找出慢查询

### 查询日志

默认情况下，ClickHouse 把每条已执行查询的信息收集并记录在[查询日志](https://clickhouse.com/docs/en/operations/system-tables/query_log)里。这些数据存放在 `system.query_log` 表中。

> 本节展示的查询是在 ClickHouse Cloud 上执行的。`FROM` 部分用了 `clusterAllReplicas(default, system.query_log)`，因为 ClickHouse Cloud 里 query_log 表分布在多个节点上。本地运行时，可以替换为 `FROM system.query_log`。

对每条已执行的查询，ClickHouse 会记录查询执行时间、读取行数，以及 CPU、内存占用、文件系统缓存命中之类的资源使用统计。

因此，查询日志是排查慢查询的好起点。你可以轻松找出执行很久的查询，并查看每条的资源使用信息。

来找出 NYC taxi 数据集上耗时最长的五个查询。

```sql
-- 找出 nyc_taxi 数据库最近 1 小时耗时最长的 5 个查询
SELECT
    type,
    event_time,
    query_duration_ms,
    query,
    read_rows,
    tables
FROM clusterAllReplicas(default, system.query_log)
WHERE has(databases, 'nyc_taxi') AND (event_time >= (now() - toIntervalMinute(60))) AND type='QueryFinish'
ORDER BY query_duration_ms DESC
LIMIT 5
FORMAT VERTICAL

Query id: e3d48c9f-32bb-49a4-8303-080f59ed1835

Row 1:
──────
type:              QueryFinish
event_time:        2024-11-27 11:12:36
query_duration_ms: 2967
query:             WITH
  dateDiff('s', pickup_datetime, dropoff_datetime) as trip_time,
  trip_distance / trip_time * 3600 AS speed_mph
SELECT
  quantiles(0.5, 0.75, 0.9, 0.99)(trip_distance)
FROM
  nyc_taxi.trips_small_inferred
WHERE
  speed_mph > 30
FORMAT JSON
read_rows:         329044175
tables:            ['nyc_taxi.trips_small_inferred']

Row 2:
──────
type:              QueryFinish
event_time:        2024-11-27 11:11:33
query_duration_ms: 2026
query:             SELECT
    payment_type,
    COUNT() AS trip_count,
    formatReadableQuantity(SUM(trip_distance)) AS total_distance,
    AVG(total_amount) AS total_amount_avg,
    AVG(tip_amount) AS tip_amount_avg
FROM
    nyc_taxi.trips_small_inferred
WHERE
    pickup_datetime >= '2009-01-01' AND pickup_datetime < '2009-04-01'
GROUP BY
    payment_type
ORDER BY
    trip_count DESC;

read_rows:         329044175
tables:            ['nyc_taxi.trips_small_inferred']

Row 3:
──────
type:              QueryFinish
event_time:        2024-11-27 11:12:17
query_duration_ms: 1860
query:             SELECT
  avg(dateDiff('s', pickup_datetime, dropoff_datetime))
FROM nyc_taxi.trips_small_inferred
WHERE passenger_count = 1 or passenger_count = 2
FORMAT JSON
read_rows:         329044175
tables:            ['nyc_taxi.trips_small_inferred']

Row 4:
──────
type:              QueryFinish
event_time:        2024-11-27 11:12:31
query_duration_ms: 690
query:             SELECT avg(total_amount) FROM nyc_taxi.trips_small_inferred WHERE trip_distance > 5
FORMAT JSON
read_rows:         329044175
tables:            ['nyc_taxi.trips_small_inferred']

Row 5:
──────
type:              QueryFinish
event_time:        2024-11-27 11:12:44
query_duration_ms: 634
query:             SELECT
vendor_id,
avg(total_amount),
avg(trip_distance),
FROM
nyc_taxi.trips_small_inferred
GROUP BY vendor_id
ORDER BY 1 DESC
FORMAT JSON
read_rows:         329044175
tables:            ['nyc_taxi.trips_small_inferred']
```

字段 `query_duration_ms` 表示那条查询执行了多久。看查询日志的结果，第一条查询跑了 2967ms，可以改进。

你可能还想知道哪些查询在压榨系统，那就去看内存或 CPU 消耗最多的查询。

```sql
-- 按内存用量排出的 top 查询
SELECT
    type,
    event_time,
    query_id,
    formatReadableSize(memory_usage) AS memory,
    ProfileEvents.Values[indexOf(ProfileEvents.Names, 'UserTimeMicroseconds')] AS userCPU,
    ProfileEvents.Values[indexOf(ProfileEvents.Names, 'SystemTimeMicroseconds')] AS systemCPU,
    (ProfileEvents['CachedReadBufferReadFromCacheMicroseconds']) / 1000000 AS FromCacheSeconds,
    (ProfileEvents['CachedReadBufferReadFromSourceMicroseconds']) / 1000000 AS FromSourceSeconds,
    normalized_query_hash
FROM clusterAllReplicas(default, system.query_log)
WHERE has(databases, 'nyc_taxi') AND (type='QueryFinish') AND ((event_time >= (now() - toIntervalDay(2))) AND (event_time <= now())) AND (user NOT ILIKE '%internal%')
ORDER BY memory_usage DESC
LIMIT 30
```

把我们找出的耗时查询单独拎出来，多跑几次以理解其响应时间。

此时必须把文件系统缓存关掉，也就是把 `enable_filesystem_cache` 设为 0，以提高可复现性。


```sql
-- 关闭文件系统缓存
set enable_filesystem_cache = 0;

-- 跑查询 1
WITH
  dateDiff('s', pickup_datetime, dropoff_datetime) as trip_time,
  trip_distance / trip_time * 3600 AS speed_mph
SELECT
  quantiles(0.5, 0.75, 0.9, 0.99)(trip_distance)
FROM
  nyc_taxi.trips_small_inferred
WHERE
  speed_mph > 30
FORMAT JSON

----
1 row in set. Elapsed: 1.699 sec. Processed 329.04 million rows, 8.88 GB (193.72 million rows/s., 5.23 GB/s.)
Peak memory usage: 440.24 MiB.

-- 跑查询 2
SELECT
    payment_type,
    COUNT() AS trip_count,
    formatReadableQuantity(SUM(trip_distance)) AS total_distance,
    AVG(total_amount) AS total_amount_avg,
    AVG(tip_amount) AS tip_amount_avg
FROM
    nyc_taxi.trips_small_inferred
WHERE
    pickup_datetime >= '2009-01-01' AND pickup_datetime < '2009-04-01'
GROUP BY
    payment_type
ORDER BY
    trip_count DESC;

---
4 rows in set. Elapsed: 1.419 sec. Processed 329.04 million rows, 5.72 GB (231.86 million rows/s., 4.03 GB/s.)
Peak memory usage: 546.75 MiB.

-- 跑查询 3
SELECT
  avg(dateDiff('s', pickup_datetime, dropoff_datetime))
FROM nyc_taxi.trips_small_inferred
WHERE passenger_count = 1 or passenger_count = 2
FORMAT JSON

---
1 row in set. Elapsed: 1.414 sec. Processed 329.04 million rows, 8.88 GB (232.63 million rows/s., 6.28 GB/s.)
Peak memory usage: 451.53 MiB.
```

汇总成表格方便阅读。

| 名称    | 耗时      | 处理行数       | 峰值内存    |
| ------- | --------- | -------------- | ----------- |
| Query 1 | 1.699 sec | 329.04 million | 440.24 MiB  |
| Query 2 | 1.419 sec | 329.04 million | 546.75 MiB  |
| Query 3 | 1.414 sec | 329.04 million | 451.53 MiB  |

先稍微理解一下这些查询在做什么。

-   查询 1 计算平均时速超过 30 英里的行程的距离分布。
-   查询 2 按周找出行程数量和平均费用。
-   查询 3 计算数据集中每趟行程的平均时长。

这些查询都没做什么复杂处理，除了第一条要在每次执行时现场计算行程时间。但每条都要花一秒以上，在 ClickHouse 的世界里这已经非常长了。还可以注意它们的内存占用：每条 400 MB 上下，是相当大的内存。而且每条似乎都读了相同数量的行（3.29 亿）。快速确认一下这张表到底有多少行。

```sql
-- 统计表中行数
SELECT count()
FROM nyc_taxi.trips_small_inferred

Query id: 733372c5-deaf-4719-94e3-261540933b23

   ┌───count()─┐
1. │ 329044175 │ -- 3.29 亿
   └───────────┘
```

表里有 3.29 亿行，所以每条查询都在做全表扫描。

_另外，ClickHouse Cloud 还提供了一套丰富的 UI 叫 Query insight，通过多种可视化和表格展示查询日志。_

![cloud-query-insight.png](https://cms.clickhouse-dev.com:1337/uploads/cloud_query_insight_65ba345736.png)

### Explain 语句

现在我们有了一些耗时查询，来理解它们如何被执行。ClickHouse 为此提供了 [EXPLAIN 语句](https://clickhouse.com/docs/en/sql-reference/statements/explain)。这是个非常有用的工具，能在不真正运行查询的前提下，给出查询执行各阶段的详细视图。对非 ClickHouse 专家来说它可能有点难以直视，但仍是洞察查询执行方式的基本工具。

文档里有一篇详细[指南](https://clickhouse.com/docs/en/guides/developer/understanding-query-execution-with-the-analyzer)讲 EXPLAIN 语句是什么、怎么用它分析查询执行。与其重复那篇指南，我们聚焦几个能帮忙找性能瓶颈的命令。

**Explain indexes = 1**

先从 EXPLAIN indexes = 1 开始看查询计划。查询计划是一棵树，展示查询将如何被执行，你能从中看出查询里各子句的执行顺序。EXPLAIN 返回的查询计划要**从下往上**读。

拿我们的第一条耗时查询试试。

```sql
EXPLAIN indexes = 1
WITH
    dateDiff('s', pickup_datetime, dropoff_datetime) AS trip_time,
    (trip_distance / trip_time) * 3600 AS speed_mph
SELECT quantiles(0.5, 0.75, 0.9, 0.99)(trip_distance)
FROM nyc_taxi.trips_small_inferred
WHERE speed_mph > 30

Query id: f35c412a-edda-4089-914b-fa1622d69868

   ┌─explain─────────────────────────────────────────────┐
1. │ Expression ((Projection + Before ORDER BY))         │
2. │   Aggregating                                       │
3. │     Expression (Before GROUP BY)                    │
4. │       Filter (WHERE)                                │
5. │         ReadFromMergeTree (nyc_taxi.trips_small_inferred) │
   └─────────────────────────────────────────────────────┘
```

输出很直白。查询从读取 `nyc_taxi.trips_small_inferred` 表开始，然后应用 WHERE 子句按计算出的值过滤行。过滤后的数据为聚合做准备，分位数被计算出来，最后结果排序并输出。

这里可以注意到没有任何主键被使用——这很合理，因为我们建表时没定义主键。结果就是 ClickHouse 为这条查询做了全表扫描。

**Explain Pipeline**

EXPLAIN PIPELINE 展示查询的具体执行策略，你能看到 ClickHouse 实际是如何执行刚才那份通用查询计划的。

```sql
EXPLAIN PIPELINE
WITH
    dateDiff('s', pickup_datetime, dropoff_datetime) AS trip_time,
    (trip_distance / trip_time) * 3600 AS speed_mph
SELECT quantiles(0.5, 0.75, 0.9, 0.99)(trip_distance)
FROM nyc_taxi.trips_small_inferred
WHERE speed_mph > 30

Query id: c7e11e7b-d970-4e35-936c-ecfc24e3b879

    ┌─explain─────────────────────────────────────────────────────────────────────────────┐
 1. │ (Expression)                                                                        │
 2. │ ExpressionTransform × 59                                                            │
 3. │   (Aggregating)                                                                     │
 4. │   Resize 59 → 59                                                                    │
 5. │     AggregatingTransform × 59                                                       │
 6. │       StrictResize 59 → 59                                                          │
 7. │         (Expression)                                                                │
 8. │         ExpressionTransform × 59                                                    │
 9. │           (Filter)                                                                  │
10. │           FilterTransform × 59                                                      │
11. │             (ReadFromMergeTree)                                                     │
12. │             MergeTreeSelect(pool: PrefetchedReadPool, algorithm: Thread) × 59 0 → 1 │
```

这里可以注意到执行查询所用的线程数：59 个线程，说明并行度很高。这加快了查询，换到小一点的机器上会跑得更久。并行运行的线程数也解释了查询为何占用那么多内存。

理想情况下，你应该用同样的方式排查所有慢查询，找出不必要的复杂查询计划，理解每条查询读取的行数和消耗的资源。

## 方法论

在生产部署上识别有问题的查询可能很难，因为任何时刻你的 ClickHouse 部署上都可能有大量查询在执行。

如果你知道是哪个用户、数据库或表出了问题，可以用 `system.query_logs` 里的 `user`、`tables`、`databases` 字段缩小范围。

一旦确定了想优化的查询，就可以动手了。开发者在这个阶段常犯的一个错误是同时改动多个地方、做临时实验，结果往往是好坏参半，更重要的是——你并没有真正搞清是什么让查询变快了。

查询优化需要结构。我说的不是高级基准测试，而是有一个简单的流程来理解你的改动如何影响查询性能，这已经能带来很大帮助。

先从查询日志里找出慢查询，然后**单独隔离**地研究潜在改进。测试查询时，务必关掉文件系统缓存。

> ClickHouse 在多个阶段利用[缓存](https://clickhouse.com/docs/en/operations/caches)来加速查询。这对查询性能是好事，但在排障时，它可能掩盖潜在的 I/O 瓶颈或糟糕的表 schema。所以我建议关掉文件系统缓存。

确定潜在优化点后，建议**一个一个**实施，以便更好地追踪每个改动对性能的影响。下面是描述这套通用方法的示意图。

![diagram-query-optimization-1.png](https://cms.clickhouse-dev.com:1337/uploads/diagram_query_optimization_1_328894ecdf.png)

_最后，要当心离群值；一条查询跑得慢很常见，可能只是某个用户试了一条昂贵的临时查询，或者系统当时因为别的原因在承压。可以按 `normalized_query_hash` 分组，找出那些被**规律性**执行的昂贵查询，那才是你真正想查的。_

## 基础优化

现在我们有测试框架了，可以开始优化。

最好的起点是看数据是怎么存的。对任何数据库都一样：读的数据越少，查询执行越快。

根据你导入数据的方式，你可能用过 ClickHouse 的[能力](https://clickhouse.com/docs/en/interfaces/schema-inference)来根据导入数据推断表 schema。这对快速起步非常实用，但若想优化查询性能，就需要重新审视数据 schema，使其最贴合你的场景。

### Nullable

正如[最佳实践文档](https://clickhouse.com/docs/en/cloud/bestpractices/avoid-nullable-columns)所说，尽可能避免 nullable 列。人们很容易频繁使用它，因为它让数据导入机制更灵活，但它会拖累性能——每次都要多处理一个列。

跑一条统计 NULL 值行数的 SQL，就能轻松看出表里哪些列真的需要 Nullable。

```sql
-- 找出有非空值的列
SELECT
    countIf(vendor_id IS NULL) AS vendor_id_nulls,
    countIf(pickup_datetime IS NULL) AS pickup_datetime_nulls,
    countIf(dropoff_datetime IS NULL) AS dropoff_datetime_nulls,
    countIf(passenger_count IS NULL) AS passenger_count_nulls,
    countIf(trip_distance IS NULL) AS trip_distance_nulls,
    countIf(fare_amount IS NULL) AS fare_amount_nulls,
    countIf(mta_tax IS NULL) AS mta_tax_nulls,
    countIf(tip_amount IS NULL) AS tip_amount_nulls,
    countIf(tolls_amount IS NULL) AS tolls_amount_nulls,
    countIf(total_amount IS NULL) AS total_amount_nulls,
    countIf(payment_type IS NULL) AS payment_type_nulls,
    countIf(pickup_location_id IS NULL) AS pickup_location_id_nulls,
    countIf(dropoff_location_id IS NULL) AS dropoff_location_id_nulls
FROM trips_small_inferred
FORMAT VERTICAL

Query id: 4a70fc5b-2501-41c8-813c-45ce241d85ae

Row 1:
──────
vendor_id_nulls:           0
pickup_datetime_nulls:     0
dropoff_datetime_nulls:    0
passenger_count_nulls:     0
trip_distance_nulls:       0
fare_amount_nulls:         0
mta_tax_nulls:             137946731
tip_amount_nulls:          0
tolls_amount_nulls:        0
total_amount_nulls:        0
payment_type_nulls:        69305
pickup_location_id_nulls:  0
dropoff_location_id_nulls: 0
```

只有两列存在 null 值：`mta_tax` 和 `payment_type`。其余字段都不该用 `Nullable` 列。

### 低基数

对 String 来说一个简单的优化是充分利用 LowCardinality 数据类型。正如低基数[文档](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality)所述，ClickHouse 对 LowCardinality 列应用字典编码，能显著提升查询性能。

判断哪些列适合 LowCardinality 有个简单的经验法则：**唯一值少于 10,000 个**的列都是完美候选。

可以用下面这条 SQL 找出唯一值数量很少的列。

```sql
-- 识别低基数列
SELECT
    uniq(ratecode_id),
    uniq(pickup_location_id),
    uniq(dropoff_location_id),
    uniq(vendor_id)
FROM trips_small_inferred
FORMAT VERTICAL

Query id: d502c6a1-c9bc-4415-9d86-5de74dd6d932

Row 1:
──────
uniq(ratecode_id):         6
uniq(pickup_location_id):  260
uniq(dropoff_location_id): 260
uniq(vendor_id):           3
```

基数都很低，这四个列——`ratecode_id`、`pickup_location_id`、`dropoff_location_id`、`vendor_id`——都是 LowCardinality 字段类型的好候选。

### 优化数据类型

ClickHouse 支持大量数据类型。务必选择能满足场景的**最小**数据类型，以优化性能并减少磁盘占用。

对数值，可以检查数据集里的 min/max 值，看当前精度是否与数据的实际情况匹配。

```sql
-- 找出 payment_type 字段的 min/max 值
SELECT
    min(payment_type),max(payment_type),
    min(passenger_count), max(passenger_count)
FROM trips_small_inferred

Query id: 4306a8e1-2a9c-4b06-97b4-4d902d2233eb

   ┌─min(payment_type)─┬─max(payment_type)─┐
1. │                 1 │                 4 │
   └───────────────────┴───────────────────┘
```

对日期，应选择与数据集匹配、并且最适合你计划运行的查询的精度。

### 应用优化

新建一张表使用优化后的 schema，重新导入数据。

```sql
-- 用优化后的数据建表
CREATE TABLE trips_small_no_pk
(
    `vendor_id` LowCardinality(String),
    `pickup_datetime` DateTime,
    `dropoff_datetime` DateTime,
    `passenger_count` UInt8,
    `trip_distance` Float32,
    `ratecode_id` LowCardinality(String),
    `pickup_location_id` LowCardinality(String),
    `dropoff_location_id` LowCardinality(String),
    `payment_type` Nullable(UInt8),
    `fare_amount` Decimal32(2),
    `extra` Decimal32(2),
    `mta_tax` Nullable(Decimal32(2)),
    `tip_amount` Decimal32(2),
    `tolls_amount` Decimal32(2),
    `total_amount` Decimal32(2)
)
ORDER BY tuple();

-- 插入数据
INSERT INTO trips_small_no_pk SELECT * FROM trips_small_inferred
```

用新表再跑一遍查询，看是否有改善。

| 名称    | 第 1 次耗时     | 耗时      | 处理行数       | 峰值内存    |
| ------- | --------------- | --------- | -------------- | ----------- |
| Query 1 | 1.699 sec       | 1.353 sec | 329.04 million | 337.12 MiB  |
| Query 2 | 1.419 sec       | 1.171 sec | 329.04 million | 531.09 MiB  |
| Query 3 | 1.414 sec       | 1.188 sec | 329.04 million | 265.05 MiB  |

我们看到查询时间和内存占用都有改善。得益于 schema 的优化，数据的总体积变小了，从而带来更好的内存消耗和更短的处理时间。

再来看看两张表的大小差异。

```sql
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes) AS size) AS compressed,
    formatReadableSize(sum(data_uncompressed_bytes) AS usize) AS uncompressed,
    sum(rows) AS rows
FROM system.parts
WHERE (active = 1) AND ((`table` = 'trips_small_no_pk') OR (`table` = 'trips_small_inferred'))
GROUP BY
    database,
    `table`
ORDER BY size DESC

Query id: 72b5eb1c-ff33-4fdb-9d29-dd076ac6f532

   ┌─table────────────────┬─compressed─┬─uncompressed─┬──────rows─┐
1. │ trips_small_inferred │ 7.38 GiB   │ 37.41 GiB    │ 329044175 │
2. │ trips_small_no_pk    │ 4.89 GiB   │ 15.31 GiB    │ 329044175 │
   └──────────────────────┴────────────┴──────────────┴───────────┘
```

新表比原来的表小了不少。磁盘占用下降约 **34%**（7.38 GiB vs 4.89 GiB）。

## 主键的重要性

ClickHouse 里的主键与多数传统数据库系统的工作方式不同。在那些系统里，主键用来保证唯一性和数据完整性：任何插入重复主键值的尝试都会被拒绝，并且通常会建一个 B-tree 或哈希索引用于快速查找。

在 ClickHouse 里，主键的[目标](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#a-table-with-a-primary-key)不同：它不保证唯一，也不帮助数据完整性，而是为了优化查询性能。主键定义了数据在磁盘上的存储顺序，实现为一种**稀疏索引**，只存指向每个 granule 首行的指针。

> ClickHouse 里的 granule 是查询执行时读取数据的最小单位。每个 granule 包含固定数量的行，由 `index_granularity` 决定，默认值是 **8192 行**。granule 按主键排序并连续存储。

选择一组好的主键对性能很重要，而且「把同一份数据存到不同表、用不同的主键集合来加速特定查询」在实践中相当常见。

ClickHouse 还支持其他选项，比如 Projection 或 Materialized view，让你在同一份数据上使用不同的主键集合。本系列第二篇会更详细地讲这些。

### 选择主键

选对主键是个复杂话题，可能需要权衡和实验才能找到最佳组合。

目前我们先遵循这几条简单实践：

-   使用在多数查询里用于过滤的字段
-   基数低的列排在前面
-   考虑在主键中加入时间成分，因为在时间戳数据集上按时间过滤非常常见

在我们的例子里，我们用这些主键做实验：`passenger_count`、`pickup_datetime`、`dropoff_datetime`。

`passenger_count` 的基数很小（24 个唯一值），且出现在我们的慢查询里。我们还加上了时间戳字段（`pickup_datetime` 与 `dropoff_datetime`），因为它们经常被过滤。

带着主键新建一张表并重新导入数据。

```sql
CREATE TABLE trips_small_pk
(
    `vendor_id` UInt8,
    `pickup_datetime` DateTime,
    `dropoff_datetime` DateTime,
    `passenger_count` UInt8,
    `trip_distance` Float32,
    `ratecode_id` LowCardinality(String),
    `pickup_location_id` UInt16,
    `dropoff_location_id` UInt16,
    `payment_type` Nullable(UInt8),
    `fare_amount` Decimal32(2),
    `extra` Decimal32(2),
    `mta_tax` Nullable(Decimal32(2)),
    `tip_amount` Decimal32(2),
    `tolls_amount` Decimal32(2),
    `total_amount` Decimal32(2)
)
PRIMARY KEY (passenger_count, pickup_datetime, dropoff_datetime);

-- 插入数据
INSERT INTO trips_small_pk SELECT * FROM trips_small_inferred
```

然后重跑查询。把三次实验的结果汇总起来，看耗时、处理行数和内存消耗的改善。

<table>
  <thead>
    <tr>
      <th colspan="4" style="text-align: center;">Query 1</th>
    </tr>
    <tr>
      <th></th>
      <th>第 1 次</th>
      <th>第 2 次</th>
      <th>第 3 次</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>耗时</td>
      <td>1.699 sec</td>
      <td>1.353 sec</td>
      <td style="background-color: 	#023020;">0.765 sec</td>
    </tr>
    <tr>
      <td>处理行数</td>
      <td>329.04 million</td>
      <td>329.04 million</td>
      <td style="background-color: 	#023020;">329.04 million</td>
    </tr>
    <tr>
      <td>峰值内存</td>
      <td>440.24 MiB</td>
      <td>337.12 MiB</td>
      <td style="background-color:	#023020;">444.19 MiB</td>
    </tr>
  </tbody>
</table>

<table>
  <thead>
    <tr>
      <th colspan="4" style="text-align: center;">Query 2</th>
    </tr>
    <tr>
      <th></th>
      <th>第 1 次</th>
      <th>第 2 次</th>
      <th>第 3 次</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>耗时</td>
      <td>1.419 sec</td>
      <td>1.171 sec</td>
      <td style="background-color:	#023020;">0.248 sec</td>
    </tr>
    <tr>
      <td>处理行数</td>
      <td>329.04 million</td>
      <td>329.04 million</td>
      <td style="background-color: 	#023020;">41.46 million</td>
    </tr>
    <tr>
      <td>峰值内存</td>
      <td>546.75 MiB</td>
      <td>531.09 MiB</td>
      <td style="background-color: 	#023020;">173.50 MiB</td>
    </tr>
  </tbody>
</table>

<table>
  <thead>
    <tr>
      <th colspan="4" style="text-align: center;">Query 3</th>
    </tr>
    <tr>
      <th></th>
      <th>第 1 次</th>
      <th>第 2 次</th>
      <th>第 3 次</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>耗时</td>
      <td>1.414 sec</td>
      <td>1.188 sec</td>
      <td style="background-color: 	#023020;">0.431 sec</td>
    </tr>
    <tr>
      <td>处理行数</td>
      <td>329.04 million</td>
      <td>329.04 million</td>
      <td style="background-color: 	#023020;">276.99 million</td>
    </tr>
    <tr>
      <td>峰值内存</td>
      <td>451.53 MiB</td>
      <td>265.05 MiB</td>
      <td style="background-color: #023020;">197.38 MiB</td>
    </tr>
  </tbody>
</table>

可以看到执行时间和内存占用全面显著改善。

Query 2 从主键获益最多。来看看它生成的查询计划与之前有何不同。

```sql
EXPLAIN indexes = 1
SELECT
    payment_type,
    COUNT() AS trip_count,
    formatReadableQuantity(SUM(trip_distance)) AS total_distance,
    AVG(total_amount) AS total_amount_avg,
    AVG(tip_amount) AS tip_amount_avg
FROM nyc_taxi.trips_small_pk
WHERE (pickup_datetime >= '2009-01-01') AND (pickup_datetime < '2009-04-01')
GROUP BY payment_type
ORDER BY trip_count DESC

Query id: 30116a77-ba86-4e9f-a9a2-a01670ad2e15

    ┌─explain──────────────────────────────────────────────────────────────────────────────────────────────────────────┐
 1. │ Expression ((Projection + Before ORDER BY [lifted up part]))                                                     │
 2. │   Sorting (Sorting for ORDER BY)                                                                                 │
 3. │     Expression (Before ORDER BY)                                                                                 │
 4. │       Aggregating                                                                                                │
 5. │         Expression (Before GROUP BY)                                                                             │
 6. │           Expression                                                                                             │
 7. │             ReadFromMergeTree (nyc_taxi.trips_small_pk)                                                          │
 8. │             Indexes:                                                                                             │
 9. │               PrimaryKey                                                                                         │
10. │                 Keys:                                                                                            │
11. │                   pickup_datetime                                                                                │
12. │                 Condition: and((pickup_datetime in (-Inf, 1238543999]), (pickup_datetime in [1230768000, +Inf))) │
13. │                 Parts: 9/9                                                                                       │
14. │                 Granules: 5061/40167                                                                             │
    └──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

得益于主键，只有一部分 granule 被选中。仅这一点就大幅提升了查询性能，因为 ClickHouse 要处理的数据少多了。

> 💡 **译注**：为什么 `Granules: 5061/40167` 这一行比 `Parts: 9/9` 重要得多？因为 ClickHouse 的读取单位是 granule 而不是 part——一个 part 里可能有上千个 granule。主键裁剪生效时，`Parts` 往往是满的（所有 part 都含目标时间范围的数据），但真正被读的 granule 只有八分之一。评判主键选得好不好，就看这个分母收缩了多少，而不是 part 剪掉了几个。

## 结论

ClickHouse 是非常高性能的分析型数据库，为了实现这一点它内置了大量性能优化。但要释放 ClickHouse 性能的全部威力，有必要理解这个数据库如何工作、以及怎样才能用得最好。运用本文学到的内容——识别性能不佳的查询，并通过给数据 schema 做基础但有力的改动来优化它们——你会看到查询性能的显著提升。

如果你不熟悉 ClickHouse，这是个很好的起点。不过如果你是经验丰富的 ClickHouse 用户，本文讨论的一些话题对你可能不算新鲜。下一篇我们会讲更进阶的主题，比如 projection、materialized view 和数据跳过索引。敬请期待。

---

## 总结

- **排查顺序不能颠倒。** 先 `system.query_log` 定位（`query_duration_ms` + `read_rows`），再 `EXPLAIN indexes = 1` 看计划、`EXPLAIN PIPELINE` 看并行度，最后才动 schema——跳过前两步直接改表，等于不知道自己在改什么。
- **测性能必须关文件系统缓存。** `set enable_filesystem_cache = 0`，否则缓存会把真实的 I/O 瓶颈和糟糕的 schema 一起藏起来，改完看着变快、上线又变慢。
- **schema 优化是零风险的收益。** 去掉不必要的 `Nullable`、把低基数字符串换成 `LowCardinality`、选最小够用的数值类型，这一轮不需要动查询也不需要动主键，磁盘就省了 34%（7.38 GiB → 4.89 GiB），三条查询一致变快。
- **主键在 ClickHouse 里只负责读取顺序。** 它不保证唯一、不做完整性约束，是「排序 + 稀疏索引 + 每 granule 一个指针」，默认 `index_granularity = 8192` 行一个 granule。
- **主键的收益要看 granule 收缩比。** Query 2 加上 `(passenger_count, pickup_datetime, dropoff_datetime)` 后从 1.419 秒降到 0.248 秒、扫描行数从 3.29 亿降到 4146 万，原因就是 `Granules: 5061/40167`——不是 part 被剪掉了，是 granule 被剪掉了。
- **同一份数据可以有多套主键。** 用不同表、Projection 或 Materialized view 承载不同主键集合是常规做法，代价是存储与写入放大——这也是下一篇要展开的内容。
