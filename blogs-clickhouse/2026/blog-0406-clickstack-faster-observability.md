# ClickStack 如何让 ClickHouse 在可观测性场景更快

> 原文标题：How ClickStack makes ClickHouse faster for observability
> 原文链接：https://clickhouse.com/blog/clickstack-faster-observability
> 发布日期：2026-03-18
> 原文作者：Mike Shi

---

## 核心要点

- **数据库快 ≠ 可观测性快**：在高基数、高并发负载下，查询必须贴合存储引擎的内部结构，否则再快的 ClickHouse 也会被写坏的 SQL 拖慢。
- ClickStack 不做「SQL 透传」，而是把查询当成需要编译的中间产物：拆阶段、改写成可裁剪的形式、按成本选表、调对 setting 之后才发给 ClickHouse。
- 搜索走**渐进式时间窗分页**，先查最近 6 小时、不够再往前扩，实测把「首条结果时间」压到最低，而不是等 30 天全量扫完。
- 物化视图加速是**自动**的：注册到 source 后，ClickStack 用 `EXPLAIN ESTIMATE` 估算候选视图的行数，选扫描量最小的那个执行；官方示例中 30 天 p95 聚合从 0.790 秒 / 598 MiB 降到 0.027 秒 / 21 MiB，约 **30 倍提速、28 倍省内存**。
- 索引要生效，查询表达式必须与索引定义**逐字对齐**。ClickStack 会自动把 `ILIKE '% error %'` 改写成 `hasAllTokens(Body, 'error')`，示例查询从 0.708 秒 / 14.91 GB 降到 0.029 秒 / 22.92 MB。
- 主键感知改写把带 `toStartOfMinute(Timestamp)` 的表达式补进过滤条件，官方内部测试延迟降低约 **25%**；配合 `use_skip_indexes_for_top_k` 等 setting，典型日志搜索再提 **2–3 倍**。

## 导读

这篇是 ClickStack 团队对「为什么同一个 ClickHouse，通过 ClickStack 查会比手写 SQL 快」的一次完整拆解。作者把优化分成三类：改写查询形态（渐进分页、分块、索引表达式对齐、主键对齐）、把成本前移到写入侧（物化列、增量物化视图 + 成本模型选表）、以及减少扫描量（三种针对性采样）。每一类都给了改写前后的 SQL 对照和真实耗时数字，读者可以直接对照自己在 ClickHouse 上写的可观测性查询，找出哪些写法绕过了裁剪。文中还交代了长期方向：把这些策略包装成面向任务的 API，而不是继续暴露裸 SQL。

---

## 引言 {#introduction}

ClickHouse 已经成为现代可观测性场景的首选存储引擎。它的列式架构与执行模型，让它在海量日志、链路追踪和宽事件数据上都快得异常。Netflix、Tesla、Anthropic、OpenAI 等公司都依赖它支撑要求苛刻的遥测负载。

但数据库本身快，并不等于可观测性查询就快。要在高基数、高压力的负载下稳定交付低延迟，查询必须按照引擎内部的工作方式来构造。ClickStack 补上的正是这一段差距：它把 UI 与 ClickHouse 紧密集成，将优化最佳实践直接嵌入查询的生成与执行过程。

本文探讨这种集成今天如何加速可观测性，以及我们计划如何进一步扩展这些优化。

## 真正的速度需要规划 {#true-speed-requires-planning}

ClickHouse 的快是设计出来的。它的性能来自存储层与查询处理层的一系列创新。

[观看讲解视频](https://www.youtube.com/embed/vsykFYns0Ws)

然而，这些架构优势只有在查询写法能利用它们时，才会转化为真实世界的速度。可观测性负载很挑剔：形态不佳的查询会绕过数据裁剪（pruning）、放大中间状态、白白消耗 CPU 与内存。在 ClickHouse 之上构建可观测性方案，远不只是把任意 SQL 暴露出来那么简单。查询必须与引擎存储、裁剪和处理数据的方式对齐。

即便已经有成熟的查询分析器，优化依然重要。我们**还没有**走到「每条查询都会被自动改写成最高效形式」的那一步。

ClickStack 的应对方式是把可观测性 UI 与 ClickHouse 本身紧耦合。它不是简单地把用户生成的 SQL 透传下去，而是精心构造并改写查询，确保以尽可能高效的方式执行。这包括把复杂查询拆成更小的阶段、重塑查询以最大化裁剪、在关注 CPU 与内存用量的前提下最小化读取的数据量。目标是让查询形态持续落在引擎的强项区间。

下面我们逐项拆解其中几种优化，以及我们计划如何随着时间推移把它们固化为有主张的 API，让 ClickStack 界面之外的人也能复用同一套查询构造策略。

## 搜索的渐进式时间窗分页 {#progressive-time-window-pagination-for-search}

ClickStack 里最常见的访问模式之一就是简单搜索。用户打开搜索面板浏览日志或链路，通常看最近 15 分钟或最近 1 小时，偶尔把范围扩到几天甚至几周。其意图很少是「取回全部数据」，而是在扫视，寻找信号、模式或特定事件。

![](https://clickhouse.com/uploads/clickstack_mar2026_image4_c0ef3da65b.png)

关键洞察是：我们不需要完整的结果集才能返回数据，只要够填满第一页就行。通过增量交付结果，用户几乎立刻就能看到数据并开始排查。实践中，大多数用户在对历史数据深翻之前就已经改写了查询。这个行为让我们可以优化「首条结果的到达时间」，而不是「全范围完整性」。一个朴素实现可能会对请求的整个范围发一条查询：

```sql
SELECT *
FROM logs
WHERE timestamp BETWEEN now() - INTERVAL 30 DAY AND now()
ORDER BY timestamp DESC
LIMIT 500;
```

这会迫使 ClickHouse 先扫描并排序完整的 30 天范围，再应用 offset，可能读取远超必要的数据量。

ClickStack 改为渐进搜索，从最近的窗口开始：

```sql
SELECT *
FROM logs
WHERE timestamp >= now() - INTERVAL 6 HOUR
ORDER BY timestamp DESC
LIMIT 500;
```

如果行数不够，就向更早的窗口扩展，例如前 6 小时、再前 12 小时、再前 24 小时，只在每个有界窗口内应用分页。一旦累积到足够结果，就可以终止后续扫描。

这个做法与 ClickHouse 的 `optimize_read_in_order` 能力天然契合。当 `ORDER BY` 子句与表的主键对齐时，ClickHouse 能按主键顺序读取数据，无需额外的全局排序。在 ClickStack 中，OpenTelemetry 系列表可以按基于时间的键排序，例如 `toStartOfMinute(timestamp)`，于是按时间倒序的查询就与物理布局对齐了。再叠加有界时间窗口，ClickHouse 就能以最少的额外排序或扫描快速返回最新的行。

{{< figure src="/images/posts/clickhouse/blog-0406-clickstack-faster-observability/01-flow.svg" caption="ClickStack 的查询优化链路：UI 生成查询后先做形态改写与裁剪对齐，再用成本模型在基表与物化视图之间选源，最后配上合适的 setting 交给 ClickHouse 执行。" >}}

## 分块查询 {#chunked-queries}

图表场景用的是类似技术，但目标不同。搜索优化的是「首条结果尽快到达」，并且可以提前终止；而图表要求完整覆盖整个时间范围的可视化结果。于是我们不用一条大聚合查询，而是把范围切成与粒度对齐的窗口，独立执行。

例如一张 30 天、5 分钟粒度的图表，如果用单条查询实现，可能要在数十亿行上做一次聚合。ClickStack 把整个时间范围切成与聚合桶对齐的窗口，每个窗口成为独立查询，只扫描更小的分区切片。

![](https://clickhouse.com/uploads/clickstack_mar2026_image5_173d4da4d4.gif)

这些查询可以并行执行，结果在客户端按序拼接。窗口与聚合桶边界对齐，确保聚合桶不会被切开。最终呈现为渐进式加载的效果。

![](https://clickhouse.com/uploads/clickstack_mar2026_image3_4b3edfa904.gif)

这一点很重要：单条覆盖数十亿行的大聚合可能独占集群资源，甚至超时。分块把每次扫描的规模约束住，降低内存消耗，也让渐进渲染成为可能。

## 自动使用物化列 {#automatic-use-of-materialized-columns}

ClickStack 早期另一项优化是自动使用针对 map 属性的物化列。

可观测性数据本质上是半结构化的。Kubernetes 标签、span 属性这类资源属性通常用 Map 类型以任意键值对的形式存储，这允许灵活写入，而不必让用户预先定义所有可能的列。但在运行时查询 map 的键代价很高：ClickHouse 必须读取 map 结构、处理其中所有键，IO 与 CPU 开销都会上升。

> 最近有用户开始改用 JSON 类型，它为每个属性创建独立的带类型子列。这缓解了 Map 类型的缺点，但也带来了自己的写入开销。

考虑一个简化的 trace 表 schema：

```sql
CREATE TABLE otel.otel_traces
(
    `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
    `TraceId` String CODEC(ZSTD(1)),
    `SpanId` String CODEC(ZSTD(1)),
    `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
    `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
    `SpanAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
    `Duration` UInt64 CODEC(ZSTD(1)),
    -- 写入时抽取的物化列
    `PodName` String MATERIALIZED ResourceAttributes['k8s.pod.name'],
    INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_duration Duration TYPE minmax GRANULARITY 1
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, SpanName, toDateTime(Timestamp));
```

没有物化时，过滤条件会写成：

```sql
ResourceAttributes['k8s.pod.name'] = 'payments-7f9d8c'
```

有了物化，查询变成：

```sql
PodName = 'payments-7f9d8c'
```

通过在写入时把属性抽取成物理列，我们避免了运行时的 map 解析。ClickHouse 只需读取所需的列，而不必扫描并解码整个 map 结构。普通列还能受益于更好的压缩与更有效的裁剪。

ClickStack 会自动检测某个常用属性是否已被物化。如果用户按 `k8s.pod.name` 过滤，生成的查询会透明地指向 `PodName` 列。用户因此能在常用属性上获得快速过滤，并在大数据量下保持稳定性能，而不必自己去管理 schema 优化。

> 💡 **译注**：物化列在这里之所以划算，是因为代价被挪到了写入侧：map 里每个键的解码是「每读一次就要付一次」的运行时开销，而物化列是「写一次、读多次就摊薄」。所以只有**高频查询的属性**值得物化——低基数且偶发查询的键物化后反而只增加了写入与存储成本。

## 带成本选择的自动物化视图 {#automatic-use-of-materialized-views-with-cost-selection}

ClickStack 中较新的一项优化是自动使用物化视图。在 ClickStack 里，用户基于 source 构建看板、图表、搜索体验、会话回放与服务地图，每个 source 映射到一张底层 ClickHouse 表。从今年年初开始，source 还可以挂上一个或多个增量物化视图，专门用来预聚合那些最常见、聚合最重的可视化。

在 ClickHouse 中，增量物化视图不是静态快照，它更像一个常驻触发器：当新数据写入源表时，视图对每个被插入的 block 执行一次聚合并把聚合状态写入单独的目标表。随着时间推移，这些部分状态会在后台被合并，最终产出与在查询时聚合原始数据相同的结果，但成本只是后者的一小部分。

![](https://clickhouse.com/uploads/clickstack_mar2026_image9_7c80bfa1f3.png)

实际上用户是把查询成本从查询时转移到了写入时，并把它摊到所有写入上，于是读取阶段变得轻量而快速。

看一个具体例子。假设某个常见可视化需要「每分钟的请求数与平均耗时，按服务和状态码分组」：

```sql
SELECT
    toStartOfMinute(Timestamp) AS time,
    ServiceName,
    StatusCode,
    count() AS count,
    avg(Duration) AS avg_duration
FROM otel.otel_traces
WHERE Timestamp >= now() - INTERVAL 24 HOUR
GROUP BY time, ServiceName, StatusCode
ORDER BY time;
```

```shell
-- 结果略
38210 rows in set. Elapsed: 0.790 sec. Processed 166.45 million rows, 2.99 GB (210.65 million rows/s., 3.79 GB/s.) Peak memory usage: 598.18 MiB.
```

与其每次看板加载都重新在原始 trace 上计算，我们可以建一张存储聚合状态的目标表：

```sql
CREATE TABLE otel.otel_traces_1m
(
    `Timestamp` DateTime,
    `ServiceName` LowCardinality(String),
    `StatusCode` LowCardinality(String),
    `count` SimpleAggregateFunction(sum, UInt64),
    `avg__Duration` AggregateFunction(avg, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (Timestamp, ServiceName, StatusCode);
```

然后定义增量物化视图，在数据写入时持续维护这些状态：

```sql
CREATE MATERIALIZED VIEW otel_v2.otel_traces_1m_mv
TO otel.otel_traces_1m
AS
SELECT
    toStartOfMinute(Timestamp) AS Timestamp,
    ServiceName,
    StatusCode,
    count() AS count__,
    avgState(Duration) AS avg__Duration
FROM otel.otel_traces
GROUP BY Timestamp, ServiceName, StatusCode;
```

再查询这张预聚合表就轻量得多，资源占用也更低：

```sql
SELECT
    toStartOfMinute(Timestamp) AS time,
    ServiceName,
    StatusCode,
    sum(count) AS count,
    avgMerge(avg__Duration) AS avg_duration
FROM otel_v2.otel_traces_1m
WHERE Timestamp >= now() - INTERVAL 24 HOUR
GROUP BY time, ServiceName, StatusCode
ORDER BY time;
```

```shell
38246 rows in set. Elapsed: 0.027 sec. Processed 41.22 thousand rows, 1.57 MB (1.52 million rows/s., 57.80 MB/s.) Peak memory usage: 21.34 MiB.
```

在这个例子里，查询快了 30 倍，内存占用少了 28 倍。

物化视图建好之后，用户只需把它们注册到某个 source：

![](https://clickhouse.com/uploads/clickstack_mar2026_image6_a5473bd3d5.png)

当某个可视化或告警执行时，ClickStack 会评估基表以及所有已注册的视图，为每个兼容的候选重写查询，然后用一套由 ClickHouse `EXPLAIN ESTIMATE` 驱动的成本模型挑出最优选项。`EXPLAIN ESTIMATE` 会给出查询需要读取的行数：

```sql
EXPLAIN ESTIMATE
SELECT
    toStartOfMinute(Timestamp) AS time,
    ServiceName,
    StatusCode,
    sum(count) AS count,
    avgMerge(avg__Duration) AS avg_duration
FROM otel.otel_traces_1m
WHERE Timestamp >= (now() - toIntervalHour(24))
GROUP BY
    time,
    ServiceName,
    StatusCode
ORDER BY time ASC
```

```shell
   ┌─database─┬─table──────────┬─parts─┬──rows─┬─marks─┐
1. │ otel_v2  │ otel_traces_1m │     1 │ 41220 │     5 │
   └──────────┴────────────────┴───────┴───────┴───────┘
1 row in set. Elapsed: 0.006 sec.
```

如果有多张物化视图都能满足这条查询，ClickStack 会自动选择扫描行数与 granule 数最少的那个。若没有兼容视图，则回退到源表，于是看板无需任何改动就能继续工作，同时仍能在条件允许时享受加速。

从最终用户的视角看，这种加速完全是自动的：他们照旧搭建看板、探索数据，不需要重写查询、改图表定义或指定某张表。只要存在兼容的物化视图，ClickStack 就会透明地把查询路由过去。

[观看演示视频](https://clickhouse.com/uploads/Click_Stack_Product_Video_3fc96b5f89.mp4)

唯一可见的差别是性能变好，以及 UI 上一个细微的加速标记。一个闪电图标表示该可视化由物化视图提供结果。用户点这个图标就能看到选中的是哪个视图，确认查询确实被加速了。除此之外体验不变，只是在大规模下更快了。

## 改写查询以利用索引 {#query-rewriting-to-exploit-indices}

ClickHouse 提供多种数据跳过索引，包括 MinMax、set、Text 和 Bloom filter。这些索引在 granule 级别存储元数据，通常每个 granule 约 8192 行。它们不为单行建索引，而是让 ClickHouse 在读取某个 granule 之前就判断出它可以被整体跳过。处理起来最快的数据，是你根本没读的数据。

用户可以给数值列挂 MinMax 索引、给字符串列挂 Bloom filter，或者用 text 索引做分词全文搜索。但这些索引要被有效利用，查询写法必须与索引表达式匹配。并非所有函数都能利用所有索引类型——这是 ClickHouse 为了正确性与行为可预测而做的刻意设计。

ClickStack 会检测表上定义的跳过索引，并改写查询，确保 analyzer 能正确推断出它们的使用，从而保证调用到正确的、索引友好的函数，最小化 IO 并避免不必要的 granule 扫描。

考虑一个常见场景：用户用 Lucene 风格的查询串搜索日志，他们并没有在写 SQL。

[观看演示视频](https://clickhouse.com/uploads/Click_Stack_Lucene_800d47a4c0.mp4)

假设全文日志表的 schema 是：

```sql
CREATE TABLE otel_logs (
    Body String,
    ...
    INDEX idx_body_text Body TYPE text(tokenizer = splitByNonAlpha)
)
```

现在用户在给定时间段内搜索 "error"。朴素实现可能发出：

```sql
SELECT *
FROM otel_logs
WHERE (Timestamp >= '2026-01-01')
  AND (Timestamp < '2026-03-14')
  AND (Body ILIKE '% error %');
```

```shell
1 row in set. Elapsed: 0.708 sec. Processed 91.56 million rows, 14.91 GB (129.37 million rows/s., 21.06 GB/s.)
```

这能跑通，但完全没有利用 text 索引。ClickStack 则会检测到索引可用，改用专为利用 text 索引而设计的 `hasAllTokens()` 函数：

```sql
SELECT *
FROM otel_logs
WHERE (Timestamp >= '2026-01-01')
  AND (Timestamp < '2026-03-14')
  AND hasAllTokens(Body, 'error');
```

```shell
1 row in set. Elapsed: 0.029 sec. Processed 2.86 million rows, 22.92 MB (97.87 million rows/s., 784.96 MB/s.)
```

对于 "connection refused" 这类多词短语，ClickStack 会把索引利用与一个确认过滤条件组合起来，以保留顺序语义：

```sql
SELECT *
FROM otel_logs
WHERE (Timestamp >= '2026-01-01')
  AND (Timestamp < '2026-03-14')
  AND hasAllTokens(Body, 'connection refused')
  AND (lower(Body) LIKE lower('%connection refused%'));
```

结果是对 text 索引做一次多 token 查找，扫描的 granule 数量大幅减少。

想利用 Bloom filter 时需要同样的小心。此时 ClickStack 会检测 Bloom filter 索引使用的表达式，并确保用合适的匹配函数与之组合。考虑下面（简化的）日志表 schema：

```sql
CREATE TABLE otel_logs (
    Body String,
    INDEX idx_body_bloom tokens(lower(Body))
        TYPE bloom_filter(0.001)
        GRANULARITY 8
)
```

> **Note**：我们对 body 做了小写化，以实现大小写不敏感的匹配。

假设用户搜索 "error"，这需要用到 `hasToken` 函数，但同时必须与 `lower` 函数组合，索引才会被用上。ClickStack 检测到该表达式，并在最终转译出的 SQL 中体现出来：

```sql
SELECT *
FROM otel_logs
WHERE (Timestamp >= '2026-01-01')
  AND (Timestamp < '2026-03-14')
  AND hasAll(
      tokens(lower(Body)),
      tokens(lower('error'))
  );
```

要点在于左侧必须与存储的索引表达式完全一致。这样 ClickHouse 才能激活 Bloom filter，跳过那些肯定不含该 token 的 granule。

同样的原则适用于基于 Map 的列，例如默认 OTel 表里的 `LogAttributes` 和 `ResourceAttributes`。它们通常在 `mapKeys(...)` 和 `mapValues(...)` 上带 Bloom filter 索引，用来在某个属性键或值不存在时跳过整个 granule。

当用户搜索：

```sql
LogAttributes.error.message:"Failed"
```

ClickStack 不能只把它翻译成：

```sql
LogAttributes['error.message'] ILIKE '%Failed%'
```

为了激活 `mapKeys(LogAttributes)` 上的 Bloom filter，ClickStack 会追加一个索引提示，告诉 planner 这里正在访问该键：

```sql
AND indexHint(mapContains(LogAttributes, 'error.message'))
```

这个提示不改变查询的正确性——它只是告诉 ClickHouse 返回匹配该过滤条件的 granule，但**不要**读取它们（省掉 Map 的 IO 访问）。这让 ClickHouse 能够完全跳过那些根本不含该键的 granule。对高基数半结构化数据来说，这可以在做任何行级判断之前就排除掉数据集中的一大片。

ClickHouse 的跳过索引很强大，但只有在查询精确匹配索引定义时才生效。函数用法上的细微差异，可能就是「跳过 granule」与「扫描 granule」之间、也就是「快查询」与「慢查询」之间的差别。

通过检查 schema 并把查询改写成与索引表达式完全镜像，ClickStack 确保已定义的索引真的被用上，在不要求用户手工调优 SQL 的前提下交付可预测的性能。

## 主键感知 {#primary-key-awareness}

在 ClickHouse 中，主键在数据裁剪中扮演核心角色。与用主键强制唯一性的传统数据库不同，ClickHouse 的主键定义的是数据的物理排序顺序。当查询的过滤或排序使用了与主键对齐的表达式，引擎就能迅速排除大段数据而无需扫描。

在 ClickStack 里，用户可以自由定义自己的 schema 与主键，并让它们与自己的访问模式对齐。同时我们也为 OpenTelemetry 的日志、链路和指标提供了针对常见可观测性负载优化过的合理默认值。这些默认值通常把时间组件与 Timestamp 组合起来。例如一个常见的键可能是：

```sql
ORDER BY (toStartOfMinute(Timestamp), ServiceName)
```

这种结构让查询能同时按时间和服务高效裁剪数据。

为了确保主键被充分利用，ClickStack 会改写时间戳过滤条件，使其与键中使用的表达式对齐。例如用户按时间范围过滤时，朴素查询可能是：

```sql
SELECT *
FROM otel_logs
WHERE Timestamp >= '2026-03-14 10:00:00'
  AND Timestamp < '2026-03-14 11:00:00'
ORDER BY Timestamp DESC;
```

如果表按 `toStartOfMinute(Timestamp)` 排序，ClickStack 会把过滤条件增补成与键表达式匹配的形式：

```sql
SELECT *
FROM otel_logs
WHERE toStartOfMinute(Timestamp) >= toStartOfMinute('2026-03-14 10:00:00')
  AND toStartOfMinute(Timestamp) < toStartOfMinute('2026-03-14 11:00:00')
  AND Timestamp >= '2026-03-14 10:00:00'
  AND Timestamp < '2026-03-14 11:00:00'
ORDER BY toStartOfMinute(Timestamp) DESC;
```

把主键表达式包含进过滤条件后，ClickHouse 能更激进地裁剪分区与 granule。实践中这可以显著减少扫描的数据量。

当主键使用更粗的表达式（如 `toStartOfDay(Timestamp)`）时，同样的优化同样适用。ClickStack 会自动在派生表达式与原始时间戳上同时加过滤条件，既保证窄时间窗口内的精确过滤，又保留高效的索引裁剪。在内部测试中，这一做法把查询延迟降低了约 25%，对复杂查询收益更大。

## 智能采样 {#intelligent-sampling}

ClickStack 的一些功能需要分析非常大的数据集才能给出可视化洞察。直接在数十亿行上跑这些查询，计算开销极高，延迟与资源消耗都会显著增加。为了在保持界面响应性的同时仍给出准确的洞察，ClickStack 采用了**智能采样**技术：减少读取的数据量，同时保持结果具有代表性。

采样的目标不只是缩小数据集，它还必须保证在需要时样本是确定性的，并且在统计上能代表更大的数据集。针对不同功能，ClickStack 采用不同的采样策略，在准确性与性能之间取平衡。

下面是采样在 ClickStack 中若干用法的示例。

### Event Deltas：确定性的 part-offset 采样 {#event-deltas-deterministic-part-offset-sampling}

Event Deltas 功能比较选定时间序列区域内部事件（"outliers"）与区域外部事件（"inliers"）的属性分布。这需要从每组中取少量有代表性事件的完整行。

![](https://clickhouse.com/uploads/clickstack_mar2026_image1_7659047573.png)

例如，假设用户把 inliers 定义为某个日期区间内 Duration 介于 500 与 1000 之间的子集。朴素的采样做法可能是这样取行：

```sql
SELECT *
FROM otel_traces
WHERE Timestamp >= 1700000000
  AND Timestamp <= 1700003600
  AND Duration >= 500
  AND Duration <= 1000
ORDER BY rand()
LIMIT 1000;
```

然而在 ClickHouse 中，LIMIT 是在行被读取并过滤之后才应用的。与 `ORDER BY rand()` 组合时，这会导致全表扫描加全局排序。

ClickStack 改为使用基于内部行地址的两遍确定性采样：

```sql
WITH PartIds AS (
    SELECT tuple(_part, _part_offset)
    FROM otel_traces
    WHERE Timestamp >= 1700000000
      AND Timestamp <= 1700003600
      AND Duration >= 500
      AND Duration <= 1000
    ORDER BY cityHash64(SpanId) DESC
    LIMIT 1000
)
```

`_part` 与 `_part_offset` 两列表示行在 ClickHouse part 内部的存储位置。为了让样本在多次查询之间保持稳定，ClickStack 用 `cityHash64(SpanId)` 对行排序。由于 span ID 是随机生成的标识符，其哈希会把行均匀分布，从而在不依赖 `rand()` 的情况下得到稳定样本。有效样本量也是自适应的，即 `sampleSize = clamp(500, ceil(totalRows * 0.01), 5000)`。

这条查询返回的 offset 随后被用来挑选一个行子集：

```sql
SELECT *
FROM otel_traces
WHERE Timestamp >= 1700000000
  AND Timestamp <= 1700003600
  AND Duration >= 500
  AND Duration <= 1000
  AND indexHint((_part, _part_offset) IN PartIds)
ORDER BY cityHash64(SpanId) DESC
LIMIT 1000;
```

把这些地址包进 `indexHint()` 后，planner 能在不读取任何数据的情况下裁掉不包含所选行的 granule。结果是一个确定性的样本，且无需扫描整个数据集。

### facets 的值分布采样 {#value-distribution-sampling-for-facets}

另一个常见工作流是展示过滤后数据集里取值最高的属性。在 ClickStack 中搜索时，结果旁边会出现 facets，显示存在哪些字段，并给出这些字段取值的代表性样本。这帮助用户快速理解数据的形状，引导他们进一步收窄过滤条件。

![](https://clickhouse.com/uploads/clickstack_mar2026_image2_1036405e6d.png)

在数十亿行上计算精确分布代价高昂。ClickStack 改为执行自适应取模采样。例如，假设我们要为资源属性 `http.status_code` 生成取值：

```sql
WITH tableStats AS (
    SELECT
        count() AS total,
        greatest(CAST(total / 100000 AS UInt32), 1) AS sample_factor
    FROM otel_logs
    WHERE Timestamp >= '2024-01-01'
      AND Timestamp < '2024-03-01'
)
SELECT
    SpanAttributes['http.status_code'] AS value,
    count() AS count
FROM otel_logs
WHERE Timestamp >= '2026-01-01'
  AND Timestamp < '2026-03-01'
  AND cityHash64(Timestamp, rand()) %
      (SELECT sample_factor FROM tableStats) = 0
GROUP BY value
ORDER BY count DESC
LIMIT 100;
```

`sample_factor` 会动态调整采样率，使无论数据集多大，都只处理大约 10 万行。这保证了查询保持快速，同时仍产出有代表性的分布。

与 delta 采样技术不同，这条查询仍会扫描匹配的行，但它大幅减少了进入 `GROUP BY` 的行数——而计算成本主要就发生在那里。

> **Note**：如果用户想拿到某列完整的取值集合，可以点击 "Show More" 对数据集做完整分析。

### Event Patterns 的采样 {#sampling-for-event-patterns}

ClickStack 还提供 Event Patterns 功能，让用户识别重复出现的日志模板与异常。

![](https://clickhouse.com/uploads/clickstack_mar2026_image8_9a054085d6.png)

在底层，这个功能使用 Drain3——一个高性能的日志模板挖掘算法。Drain3 用固定深度的解析树增量地构建相似日志消息的聚类，即使在大数据集上也能快速识别模式。

ClickStack 不在写入时运行聚类，而在查询时执行。这让用户可以在任意过滤后的数据子集上动态分析模式。考虑到 ClickStack 的写入速率——在海量数据上可达每秒数 GB——在写入时做聚类会引入显著开销。

> 想更多了解 Event Patterns，请阅读我们的[专门博文](https://clickhouse.com/blog/event-patterns-clickstack)。

为了让分析保持交互性，ClickStack 在聚类之前先对事件做代表性采样：

```sql
WITH
    now64(3) AS ts_to,
    ts_to - INTERVAL 900 SECOND AS ts_from,
    tableStats AS (
        SELECT count() AS total
        FROM otel_logs
        WHERE TimestampTime >= ts_from
          AND TimestampTime <= ts_to
    )
SELECT
    Body,
    TimestampTime,
    SeverityText,
    ServiceName
FROM otel_logs
WHERE TimestampTime >= ts_from
  AND TimestampTime <= ts_to
  AND if(
      (SELECT total FROM tableStats) <= 10000,
      1,
      cityHash64(TimestampTime, rand()) % greatest(CAST((SELECT total FROM tableStats) / 10000, 'UInt32'), 1) = 0
  )
LIMIT 10000;
```

这条查询会自适应地采样至多 10000 个事件，确保聚类在几秒内完成，同时仍能捕获主要模式和异常模式。

这些采样策略体现了 ClickStack 设计中反复出现的一个主题：交互式可观测性需要在准确性、性能和资源占用之间取得平衡，许多功能都依赖对底层数据库引擎的精细运用。

## setting 的重要性 {#importance-of-settings}

上述许多优化涉及刻意的查询改写或算法技巧。但 ClickStack 的性能中有相当一部分，来自确保对 ClickHouse 使用了正确的 setting。

ClickHouse 是一个持续演进的系统，几乎每个版本都会引入新的性能特性和执行优化。要利用这些改进，必须理解它们何时适用，并开启正确的 setting 以确保它们被有效使用。ClickStack 持续跟踪这些进展并相应调整查询 setting，让新优化惠及可观测性负载，而无需用户做任何手动配置。

一个例子是 **Top-N 查询优化**。"显示最新日志"、"错误最多的消息"、"最慢的请求"这类查询通常都是 `ORDER BY … LIMIT N` 的形态。近期的 ClickHouse 版本通过 `use_skip_indexes_for_top_k` setting 引入了由跳过索引驱动的 Top-N 过滤。这让引擎能在读取任何行之前，用跳过索引的元数据排除整个 granule。这样 ClickHouse 不必先扫描整表再排序，而是可以提前裁掉大段数据。在 ClickStack 典型日志搜索负载的测试中，仅这一项就带来了 **2–3 倍的性能提升**，具体收益取决于数据分布。

另一个近期改进是**跳过索引的流式求值**。以前 ClickHouse 在读取表数据之前就完成跳过索引的求值，这可能引入启动延迟，尤其是当索引本身很大时。现代版本把索引求值与数据读取交错进行，让引擎能在执行过程中动态跳过 granule。

> ① 索引扫描、granule 选取，与 ② 查询执行是并发的。

这显著缩短了查询启动时间，也提升了带 LIMIT 的查询性能——因为一旦取到足够的行，引擎可以同时停止索引求值和数据读取。更多细节见此处。

最后，ClickStack 还利用了**惰性物化**——一项较新的优化，把非必要列的加载推迟到查询计划真正需要它们的时候。例如执行这样的查询：

```sql
ORDER BY Timestamp DESC
LIMIT 100;
```

ClickHouse 可以先只用排序列确定前 N 行，再为这些行取回其余的列。这减少了 IO 与内存占用，对包含大量属性的宽可观测性表尤其明显。

默认情况下，ClickHouse 只在结果集相对较小时应用这一优化。基于 ClickStack 的典型访问模式，我们发现明显更大的结果集同样能从中受益。因此 ClickStack 调高了阈值（`query_plan_max_limit_for_lazy_materialization`），让惰性物化覆盖更广的查询范围。

单看每一项，这些改进似乎都很小。合在一起，它们体现了构建高性能可观测性平台的一条重要原则：性能来自在整个链路上持续利用那一堆小优化。

## 通过 ClickStack API 把速度开放给所有人 {#exposing-clickstack-apis-for-faster-observability-for-all}

上面描述的这些优化之所以存在，原因很简单：用户不该为了分析可观测性数据而去思考怎样写出完美的 SQL。ClickStack 把这些细节抽象掉了。

今天，上述所有优化主要通过 ClickStack 界面本身来提供：UI 生成查询、应用合适的 setting、改写谓词、选择最高效的执行策略，用户只管向自己的数据提问。

我们的长期目标是通过一组**面向具体用途的 API**，让这些优化走出 UI。这些 API 不会暴露裸 SQL 端点，而是把常见的可观测性任务表达为聚焦的操作。例如某个端点可能用于「取回某个服务最近的错误」、「找出异常链路」，或「计算一段时间内的延迟趋势」。在内部，这些操作可能涉及多条查询、优化过的执行策略和精心调过的 setting，但在外部它们看起来只是简单的高层函数。

这种做法有几点好处：它让开发者能把 ClickStack 直接嵌入自己的可观测性工作流和应用，而不需要深厚的 ClickHouse 专业知识；它也为自动化和 AI 驱动的分析提供了更可靠的接口。

我们最近推出的 **Notebooks 体验**（目前处于 private preview）已经在使用这些内部工具。它不依赖 LLM 生成复杂 SQL，而是调用为特定分析任务设计的专用端点。这些端点封装了 ClickStack 的最佳查询策略，带来更好的性能和更可预测的结果。实践中这也提升了可靠性，因为大语言模型目前还不擅长稳定地生成高度优化的 ClickHouse SQL。

随着时间推移，我们计划把这些工具公开。外部应用将能直接调用它们，或者通过 **Model Context Protocol（MCP）**之类的协议接入，驱动 AI 化的可观测性体验。这将让开发者构建的自定义工具、助手和工作流，继承与 ClickStack 界面相同的性能特征。

这是一段持续的旅程，涉及定义正确的抽象、构建稳定的 API，以及引入认证与访问控制。但目标是清晰的：让 ClickStack 的性能优势随处可用，使任何人都能在 ClickHouse 之上构建快速、可扩展的可观测性方案。

---

## 总结

- **优化发生在查询「生成」而不是「执行」阶段**。ClickStack 的价值不在于 SQL 引擎更强，而在于它知道该写出什么形态的 SQL：先切片、再对齐索引与主键、最后才交给 ClickHouse。
- **三种改写最通用**：搜索用渐进时间窗（首屏优先）；图表用分块查询（避免单条大聚合拖垮集群）；过滤条件补上索引表达式与主键表达式（`hasAllTokens`、`toStartOfMinute`）。
- **把成本前移到写入侧**是加速聚合的主线：物化列解决 map 解包的读放大，增量物化视图 + `AggregatingMergeTree` 把 24 小时聚合压到千级行读取，`EXPLAIN ESTIMATE` 保证在多视图候选间选对。
- **采样不是「少查点」而是「查得有代表性」**：part-offset + `cityHash64` 保证跨查询稳定的确定性样本，`sample_factor` 把处理量固定在 10 万行量级，Event Patterns 上限 10000 条事件。
- **别忽视 setting**：`use_skip_indexes_for_top_k`、跳过索引的流式求值、`query_plan_max_limit_for_lazy_materialization` 三项合起来在典型搜索上就有数倍收益，而这些只有平台层统一调整才靠得住。
- 边界也很清楚：这些优化目前绑定在 ClickStack UI 内。想在自己应用里享受同等性能，要么走 Notebooks 用的内部端点，要么等面向任务的 API / MCP 公开——**不要指望把优化交给 LLM 自动生成 SQL**。
