# 我们如何让 ClickStack 的 ClickHouse 可观测性查询快 5 倍

> 原文标题：How we made ClickStack 5x faster for ClickHouse observability
> 原文链接：https://clickhouse.com/blog/making-clickstack-5x-faster-clickhouse-observability
> 发布日期：2026-07-02

---

## 核心要点

- 通过主键重设计、text index、查询改写、物化视图和新特性，ClickStack 代表性查询延迟降低 **5 倍以上**，同时保持写入、存储与运维的整体平衡。
- 主键从 `(ServiceName, TimestampTime)` 改为 `(toStartOfFiveMinutes(Timestamp), ServiceName, Timestamp)`，目的是让 `read_in_order` 优化能够短路 Top N 查询——这类查询正是日志搜索页的主力。
- 时间桶选 **5 分钟**而不是 1 分钟：1 分钟粒度虽然能激活 `read_in_order`，却因 granule 范围过碎导致搜索与聚合双双变慢，时间范围越大退化越明显。
- `TraceId` 的 Bloom filter 换成 `text(tokenizer='array')` 后，精确 ID 查找在基准里提升最多 **22%**，且随数据量增长扩展性更好。
- 开启 `enable_block_number_column` 与 `enable_block_offset_column` 后，单行回查不再需要把所有返回列都当谓词，直接定位 `_block_number` + `_block_offset`。
- 把 Map 的每个 key/value 拼成 `k=v` 存成 `ALIAS Array(String)` 列并建 text index，可走 `direct_read` 优化，严格等值查询在基准里部分场景提升 **10 倍**。

## 导读

ClickStack 的默认 schema 最初继承自 OpenTelemetry Collector 的 ClickHouse exporter，它在 PB 级数据上开始出现慢查询、Top N 超时和聚合超时。这篇文章记录了团队今年如何用「先固定基准环境、再逐项改 schema、每步用五项指标复核」的闭环，把日志查询的代表性工作负载整体提速 5 倍以上。读完你能拿到每一个改动的 SQL 前后对比、每次改动带来的回归，以及为什么他们最终选择 5 分钟时间桶、为什么删掉 `TimestampTime`、为什么用 ALIAS 列而不是 JSON 类型。

---

## TLDR; {#tldr}

我们用一套基准驱动的流程重做了 ClickStack 的可观测性 schema，其中结合了主键重新设计、text index、查询改写、物化视图以及 ClickHouse 的新特性。通过针对用户最依赖的查询模式做优化，并用贴近真实的生产工作负载验证每一项改动，我们把代表性查询延迟降低了 5 倍以上，同时保持了写入、存储和运维效率上的均衡表现。

## 引言 {#introduction}

Managed ClickStack [近期已正式 GA](https://staging.clickhouse.com/blog/observability-mcp-server-ai-notebooks#user-content-managed-clickstack-is-generally-available)，此前经历了去年的 private preview 和二月份的 beta 发布。走到 GA 的这段路涉及全栈的大量产品开发，从用户体验改进到运维成熟度。然而有一个挑战格外突出：如何把 ClickStack 扩展到足以承载越来越大的可观测性负载，同时保持用户期待的快速、可交互体验。

ClickStack 性能的核心是它的日志与 trace schema。这些 schema 决定了数据如何存储、压缩和索引，直接影响写入效率与查询速度。同样重要的是，ClickStack 的 UI 是围绕这些 schema 优化来设计的，它生成的查询会主动利用底层存储布局和索引。因此性能是 schema 设计与查询设计共同的产物，两者互相演进。

本文会剖析在 GA 之前重塑 ClickStack 性能的那些日志 schema 与查询优化。通过重新思考遥测数据如何存储、索引和查询，并确保 UI 能充分吃到这些改进，我们把代表性可观测性工作流的查询延迟降低了 5 倍以上。

## 继承来的默认 schema {#inheriting_a_default_schema}

ClickStack 的默认 schema 最初继承自 [OpenTelemetry Collector 的 ClickHouse exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/README.md)，后者也是 ClickStack 首选的写入管道。它提供了扎实的基础，并与 OpenTelemetry 数据广泛兼容，但它是社区贡献的，并没有演进到充分利用 ClickHouse 的较新能力。

在 PB 级规模下，任何人都会撞上一些根本性挑战。在 private preview 和 beta 期间服务大客户时，慢查询、短时间范围内的 Top N 查询、以及搜索或聚合查询超时变得越来越常见。

针对具体客户回应这些挑战，意味着大量被动的、临时的优化。其中一些改动只是产品更新，略微改变了查询的构造方式。但潜在的 schema 优化清单却越滚越长。也许更重要的是，这份 schema 从未经受过严格的基准测试与工作负载分析——而只有这种分析才能判断它是否对大多数工作负载仍然最优、以及它在不同 ClickHouse 版本上的表现如何。

## 找出可改进之处 {#identifying_areas_for_improvement}

针对这些挑战，我们今年早些时候发起了一项集中攻坚，解决查询性能问题，并提升所有用户的开箱即用性能。

这个小组的任务是：找出产品中的常见查询模式、找出可以被利用的 ClickHouse 优化点，并以「ClickHouse 内核工程师」的心态去优化 ClickHouse。

调研揭示了几类对用户体验影响最大的常见查询模式，因此被优先优化：

| 查询名称 | 访问模式 | 用途 |
| :---- | :---- | :---- |
| 12_trace_id, 04_rare_body_text_term | 带精确属性的 Top N 大海捞针查询 | 搜索，例如按 user id 搜索 |
| 02_map_high_freq_search, 03_map_high_freq_search | 在属性列上做高频词的 Top N 查询 | 搜索，例如按 Kubernetes namespace 搜索 |
| 01_high_freq_servicename_body_search, 04_rare_body_text_term | 在 Body 表达式上做 Top N 查询 | 搜索日志正文 |
| 06_map_low_freq_histogram, 08_rare_body_text_histogram | 在带精确属性的大海捞针查询上做聚合 | 搜索页直方图，例如按已知 user id 计数并按 SeverityText 分组 |
| 07_map_high_freq_histogram | 在高频词查询上做聚合 | 搜索页直方图，例如按 Kubernetes namespace 计数并按 SeverityText 分组 |
| 05_high_freq_servicename_body_histogram, 08_rare_body_text_histogram | 在 Body 短语查询上做聚合 | 搜索页直方图，例如按 Body 中的短语计数并按 SeverityText 分组 |
| 09_specific_log_lookup | 特定日志回查 | 查看单条日志 |
| 10_distinct_keys | 非结构化 key 去重探查 | 提供自动补全的 key |
| 11_distinct_values, 13_distinct_column_values | 非结构化 value 去重探查 | 提供自动补全 / 过滤值 |

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image10_8072bfcc3c.png)
*按 Kubernetes namespace 搜索与画图*

其中有些类别看起来相当相似。搜索与聚合虽然被分成 3 类，但实际被列为 6 个独立问题去攻。然而它们要解决的问题其实差异很大，有些 schema 更新只服务于单一查询模式。

## 为什么需要一个基准 {#the_need_for_a_benchmark}

凭理论被动地做改动可能带来改进，但需要一个验证层。[科学方法](https://en.wikipedia.org/wiki/Scientific_method)的迭代特性值得效仿，以驱动真实、可度量的产品改进。

当时已经有一项并行的基准工作在用新工具 ClickCannon 进行，用来确定维持负载所需的资源——从而帮助回答「运行 ClickStack 到底需要多少资源？」这个问题。

ClickCannon 是一个可以用 OpenTelemetry 日志与 trace 对 ClickHouse 实例做可调写入和基准测试的程序，它让我们通过定义测试参数、反复运行迭代测试来模拟真实负载。关于 ClickCannon 的更多信息，见[这里](https://clickhouse.com/blog/building-clickcannon-a-tool-for-benchmark-clickhouse#intro)。

> **schema 优化与容量规划是互补的两件事。** 基准测试帮我们理解在给定规模下运行 ClickStack 需要多少资源，而 schema 优化关注的是提升我们所交付产品的性能与效率。两者持续互相影响：schema 改动会改变资源需求，而基准测试又常常暴露出瓶颈和进一步优化 schema 的机会。因此现在每一次重大的 schema 迭代都会伴随新一轮基准，既验证性能收益，也验证基础设施影响。

除了 ClickCannon，还需要一套正式的测试框架和实例管理系统。这花了些功夫，但我们做出了一套程序：驱动一个 Kubernetes 环境跑测试、拉起临时 ClickHouse Cloud 实例，并管理其生命周期。

有了这些基础设施，我们就能快速评估 schema 改动、跨迭代比较结果，并在可控、可重复的条件下度量它们的影响。

{{< figure src="/images/posts/clickhouse/blog-0638-making-clickstack-5x-faster-clickhouse-observability/01-flow.svg" caption="ClickStack 的 schema 优化闭环：热点查询模式先被枚举成固定工作负载，任何 schema 改动都要在同一套基准环境里过五项指标，任一项回退就放弃或改写方案。" >}}

## 测试方法 {#testing_approach}

刚开始要建立一个能代表用户的测试负载时，可调的旋钮几乎是无限的。写入吞吐、实例规格、副本数、数据规模、预期测试时长、每行平均大小、Map 里的元素个数，这些只是其中几项。

最终我们固定了一套测试配置，只让 schema、查询负载和 ClickHouse 版本这三个量变化。吞吐固定在 640 MiB/s（约 1.5 PB/月），部署为三个副本、每个 24 核，所有测试都使用一个按时间戳排序的代表性数据集，以模拟真实世界的写入形态。

> 这代表了一个真实的生产环境，为评估 schema 改动提供了强基线。虽然个别部署可能会根据自己的特定需求做进一步调优，但由此得到的优化会在我们用户群中看到的广泛可观测性负载上都有效。

最初聚焦日志 schema 时，我们决定使用与 [ClickCannon 基准工作](https://clickhouse.com/blog/building-clickcannon-a-tool-for-benchmark-clickhouse#intro)中同一份 OpenTelemetry 语料派生出的数据集。该数据集经过调整，加入了诸如 `ResourceAttributes` 中 key 的个数等特征，使其更接近生产中看到的平均遥测画像。我们会持续演进这个数据集，用来自匿名化平台遥测的洞察来保证它始终能代表生产负载和用户最依赖的查询模式。

## 评估改进 {#evaluating_improvements}

衡量一次 schema 改动是否成功，比只看查询延迟要微妙得多。每个优化都会引入取舍，某个领域的改进可能在别处造成回退。我们的目标不是为单条查询跑出最快的基准成绩，而是提升 ClickStack 的整体效率，也就是在提升查询性能的同时保持均衡的运维画像。为此，每一次 schema 迭代在考虑采纳之前，都要针对一套固定的指标和准入标准做评估。

> 所有基准测试都使用 [ClickHouse Cloud warehouse](https://clickhouse.com/docs/cloud/reference/warehouses) 执行。写入指向父服务，查询在专用的子服务上执行，从而让写入负载和查询负载彼此隔离、分别评估。

我们总是先评估写入性能：度量吞吐、写入服务的 CPU 利用率、写入服务的内存消耗，以及 `MaxPartCountForPartition`——这个指标能反映 ClickHouse 平衡插入与合并的效果。根据优化的性质，这些指标上的一些退化是可以接受的，**前提是它在别处带来了有意义的收益**。

然后我们评估对 compute-compute 分离的读服务的影响，把 CPU 和内存需求的变化也算进去。同样，如果这些指标受到明显影响，就要和查询性能的收益做对照评估。

假设额外开销可以接受，我们才评估单条查询的性能。虽然大多数优化只针对某个特定查询模式，但每次基准运行都会带上更广的工作负载，以确保改进不是以产品其他部分的退化为代价换来的。

## schema 优化 {#schema_optimizations}

我们探索了大量潜在优化，但影响最大的改动集中在五类：主键改动、索引更新、新增索引、查询改写和表设置。

提醒一下，这是我们原来的 schema：

```sql
CREATE TABLE IF NOT EXISTS ${DATABASE}.otel_logs (
  `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
  `TimestampTime` DateTime DEFAULT toDateTime(Timestamp),
  `TraceId` String CODEC(ZSTD(1)),
  `SpanId` String CODEC(ZSTD(1)),
  `TraceFlags` UInt8,
  `SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
  `SeverityNumber` UInt8,
  `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
  `Body` String CODEC(ZSTD(1)),
  `ResourceSchemaUrl` LowCardinality(String) CODEC(ZSTD(1)),
  `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `ScopeSchemaUrl` LowCardinality(String) CODEC(ZSTD(1)),
  `ScopeName` String CODEC(ZSTD(1)),
  `ScopeVersion` LowCardinality(String) CODEC(ZSTD(1)),
  `ScopeAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `LogAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.cluster.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.cluster.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.container.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.container.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.deployment.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.deployment.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.namespace.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.namespace.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.node.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.node.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.pod.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.pod.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.pod.uid` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.pod.uid'] CODEC(ZSTD(1)),
  `__hdx_materialized_deployment.environment.name` LowCardinality(String) MATERIALIZED ResourceAttributes['deployment.environment.name'] CODEC(ZSTD(1)),
  INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
  INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_scope_attr_key mapKeys(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_scope_attr_value mapValues(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_log_attr_key mapKeys(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_log_attr_value mapValues(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
  INDEX idx_lower_body lower(Body) TYPE tokenbf_v1(32768, 3, 0) GRANULARITY 8
)
ENGINE = MergeTree
PARTITION BY toDate(TimestampTime)
PRIMARY KEY (ServiceName, TimestampTime)
ORDER BY (ServiceName, TimestampTime, Timestamp)
TTL TimestampTime + ${TABLES_TTL}
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1;
```

这份 schema 里有几个值得注意的设计决策。OpenTelemetry 的动态属性（例如 `ResourceAttributes`）用 ClickHouse 的 `Map` 类型存储，这样任意 resource、scope 和 log 属性都能写入而无需改 schema。为了加速对常用属性的过滤，一小批 Kubernetes 与部署相关字段被物化到专用列。这避免了在查询时反复从 map 里抽取值，提升了常见搜索与聚合的性能。UI 会自动识别这些已抽取的列并在可能的地方使用它们。

这份 schema 还大量使用了数据跳过索引。Bloom filter 同时作用于 map key 和 map value，让 ClickHouse 能快速排除掉不可能包含目标属性或值的 granule。类似地，日志正文用 `tokenbf_v1` 索引，使对非结构化日志内容的 token 级搜索更高效。

排序策略同样重要。数据按 `(ServiceName, TimestampTime, Timestamp)` 排序，而主键只包含 `(ServiceName, TimestampTime)`。把 `ServiceName` 放在最前面能确保同一服务的遥测在磁盘上相邻，使按服务过滤非常高效。`TimestampTime` 是纳秒精度的 `Timestamp` 列的分钟级表示，加入它是为了提升局部性、为时间范围查询形成更连续的范围。值得注意的是，稀疏主键索引（由 `PRIMARY KEY` 子句控制）并不包含完整的 `Timestamp` 列。因为大部分过滤收益已经由 `TimestampTime` 拿到了，把更高基数的 timestamp 放进去带来的额外裁剪很有限，却会增加主键索引的内存占用。

### 给主键做时间分桶 {#time_bucketing_the_primary_key}

在 ClickHouse 里定义主键，就定义了两件事：数据在磁盘上如何排序，以及稀疏索引里放什么。之前的主键是 `(ServiceName, TimestampTime)`。`ServiceName` 是发出遥测的服务名，`TimestampTime` 是 `Timestamp` 向下取整到秒的结果。

如果结构合适，主键可以被 [read_in_order](https://clickhouse.com/docs/knowledgebase/async_vs_optimize_read_in_order#what-about-optimize_read_in_order) 优化利用，从而在 `LIMIT` 满足后短路 Top N 查询——ClickStack UI 在搜索日志时正是用这个模式。但这要求主键的顺序与查询的时间排序对齐，在 ClickStack 里通常是 `Timestamp`。这个优化是修改主键的主要动因。

挑战在于选择合适的时间分桶粒度。用高基数的值（比如原始 timestamp）会把数据切成太多小范围，降低压缩效率、让扫描更低效。这正是原 schema 用 `ServiceName` 打头的主要原因——它把相似数据在磁盘上聚在一起，提升了局部性。

我们最初的实验用 `toStartOfMinute(Timestamp)`。它确实成功激活了 `read_in_order` 优化，但基准显示搜索和聚合查询都变差了，因为过细的粒度会产生太多需要从磁盘读取的 granule 范围。随着搜索的时间范围变大，这个效应越来越明显。

```sql
-- Before
PRIMARY KEY (ServiceName, TimestampTime)
ORDER BY (ServiceName, TimestampTime, Timestamp)

-- After
PRIMARY KEY (toStartOfFiveMinutes(TimestampTime), ServiceName, TimestampTime)
```

经过大量测试，我们最终选定 `toStartOfFiveMinutes(Timestamp)`。5 分钟桶既保留了 `read_in_order` 的收益，又在磁盘上维持了更大、更连续的数据范围。它没有给以时间戳为驱动的查询带来可测量的退化，改善了压缩特性，也避免了 1 分钟分桶看到的回退。对那些依赖其他谓词（例如 `ServiceName`）的查询，它也证明更有利——这些查询在 1 分钟方案下因基数升高而受到负面影响。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image11_fc3daccaeb.png)
*这里的绿色柱代表旧 schema，黄色柱代表拟议改动。查询 1 和 2 延迟上升，查询 3 和 4 下降。下一项优化把这些回退拉回正轨。*

> 💡 **译注**：`read_in_order` 能让 Top N 查询提前结束，是因为它沿主键顺序扫描，一旦读够 `LIMIT` 条就停。前提是查询的 `ORDER BY` 排序键必须是主键的**前缀**。旧主键以 `ServiceName` 打头，而搜索按 `Timestamp` 排序，两者顺序不一致，优化根本不会触发；把 `toStartOfFiveMinutes(Timestamp)` 提到最前，排序与查询顺序才对齐。但桶不能太细：每个桶值在稀疏索引里占一条记录，桶越细索引项越多、granule 范围越碎，扫描时打开的范围也越多，聚合反而更慢。5 分钟是在「对齐顺序」与「别把索引撑爆」之间试出来的平衡点。

### 从主键中去掉 TimestampTime {#dropping_timestamptime_from_the_primary_key}

`TimestampTime` 列以前是基于 `DateTime64` 类型的 `Timestamp` 的 `DateTime` 列。也就是说它是 32 字节而不是 64 字节，精度到秒。这缩小了稀疏主键索引的体积和裁剪时需要读取的数据量，同时仍能用更低基数的 timestamp 做有效的时间裁剪。

```sql
-- Before
`TimestampTime` DateTime DEFAULT toDateTime(Timestamp),
PARTITION BY toDate(TimestampTime)
PRIMARY KEY (toStartOfFiveMinutes(TimestampTime), ServiceName, TimestampTime)

-- After
PARTITION BY toDate(Timestamp)
PRIMARY KEY (toStartOfFiveMinutes(Timestamp), ServiceName, Timestamp)
```

一旦主键围绕 `toStartOfFiveMinutes(Timestamp)` 重组，这个收益基本就消失了。5 分钟桶已经建立了想要的时间局部性，而 `Timestamp` 天然在每个桶内排序行。基准显示保留中间层 `TimestampTime` 列没有带来可测量的改进，所以我们把它删掉了。这简化了 schema，略微降低了主键内存占用，消除了很多查询里多余的时间戳谓词，也不用再维护两份时间戳表示。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image6_eedc8c391d.png)
*绿色柱代表带 TimestampTime 的旧 schema，黄色柱是移除它之后的 schema。图中只展示受影响的查询。*

### 给 Body 用 text index {#using_text_index_for_the_body}

日志的 `Body` 列以前用的是 `tokenbf`，它对字符串的 token 应用 Bloom filter。Bloom filter 是概率数据结构，能确定性地排除掉不含匹配的 granule，但带有假阳率（旧 schema 里是 1%）。这让很多 granule 可以被整段跳过，但剩下的 granule 仍然要读出来并验证匹配行。由于 Bloom filter 有假阳性，其中一部分 granule 可能最终一行都不匹配。

今年早些时候，我们宣布 [ClickHouse 的 text index 正式 GA](https://clickhouse.com/blog/full-text-search-ga-release)。它使用倒排索引提供更优的 granule 裁剪，而且是确定性的（没有假阳性）。

```sql
-- Before
INDEX idx_lower_body lower(Body) TYPE tokenbf_v1(32768, 3, 0) GRANULARITY 8

-- After
INDEX idx_lower_body lower(Body) TYPE text(tokenizer = 'splitByNonAlpha')
```

我们应用了这个新的 text index，tokenizer 用 `splitByNonAlpha`——与 `tokenbf` 类似。测试显示，虽然它带来了写入时间的额外开销和一些索引存储占用，读性能保持不降或有所提升。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image7_19a2aa5571.png)
*这里的绿色柱代表 Bloom filter，黄色柱代表全文搜索。使用全文索引的查询由于索引评估有更高的地板，但随数据量增长扩展得更好。评估开销的上升在特定日志回查查询上很明显——后续的 block offset 优化会缓解这个回退。*

`09_specific_log_lookup` 现在因为这个 text index 的评估开销比 Bloom filter 大而退化了。这个回退说明了 schema 改动有多棘手，也说明了为什么有代表性的查询对优化如此重要。它现在表现为回退，但后面提到的 block offset 与 block number 优化会解决它。

此外，如果 text index 判定某个词存在于某行，ClickHouse 常常能通过 `direct_read` 优化直接从索引满足查询的一部分。对高选择性的搜索，这避免了读取和解压底层列数据的大片区域，同时降低 I/O 与 CPU 开销。这与基于 Bloom filter 的方案不同：后者只能说明某个 granule 里「可能」有匹配，仍然需要读数据再验证。因此 text index 对「大海捞针」式搜索特别有效——只有一小部分行含目标词——任何在 Body 上带聚合（例如搜索页直方图的计数）的查询同样受益。

### 把 TraceId 也做成 text index {#traceid_as_text_index}

前面提到，Bloom filter 有假阳率，text index 没有，这让它对高选择性搜索格外有效。`TraceId` 查找就是个好例子：查询通常要在极大体量的数据里找一个精确标识符。因此我们决定评估一下，把 `TraceId` 列上的 Bloom filter 去掉、换成 text index。

```sql
-- Before
INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,

-- After
INDEX idx_trace_id TraceId TYPE text(tokenizer='array'),
```

如下面的基准结果所示，用 text index 替换 Bloom filter 后，`TraceId` 查找在基准里最多提升 22%，并且随数据量增长扩展良好。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image5_2c3676b63e.png)

这确实增加了索引存储，但由于索引存放在对象存储里，额外的成本通常被查询性能的提升所抵消。

### block offset 与 block number 设置 {#block_offset_and_block_number_settings}

ClickStack 里很多工作流最终都要加载单行。查看单条日志就是常见例子。搜索结果通常只返回部分列以降低传输量和查询成本，所以当用户下钻到某条结果时，我们需要取出完整的行和所有相关列值。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image3_ca65b2b40f.png)

高效地定位那一行并不像看起来那么直接。ClickHouse 的主键是为数据局部性和裁剪设计的，而不是为唯一性设计的，这意味着可能存在多行共享初次搜索返回的那些列值。历史上 ClickStack 在重新加载行时会把所有返回列值都用作谓词。例如如果搜索返回了 `Timestamp`、`ServiceName`、`SeverityText` 和 `Body`，这些值都会被放进后续的查找查询。这能工作，但需要对更多列做过滤，也可能读到不必要的数据。

> 引入 text index 后，这条查询的性能也因索引评估开销而退化了。这促使我们尽可能消除那部分开销。

ClickHouse 通过 `_block_number` 和 `_block_offset` 虚拟列提供了更好的机制。每个插入的行都属于某个 block（由 `_block_number` 标识），并在该 block 内有唯一位置（由 `_block_offset` 标识）。

```sql
-- Before
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1;

-- After
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1, enable_block_number_column = 1, enable_block_offset_column = 1;
```

开启让这些值持久化所需的[表设置](https://clickhouse.com/docs/operations/settings/merge-tree-settings#enable_block_number_column)之后，ClickStack 就能把它们和搜索结果一起返回，并在取整行时使用。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image9_cf879ccc59.png)

这显著简化了查找查询。ClickStack 不再需要在一堆可能很大的列上过滤，只需主键列加 `_block_number` 和 `_block_offset` 就能唯一定位这一行。由于查找主要由主键和一个精确的行位置驱动，被检查的行更少，整条记录取回也更高效。

### 用物化视图改善列自动补全 {#materialized_views_for_better_column_autocomplete}

去年我们[在 ClickStack 中引入了物化视图支持](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views)。用户可以针对自己的工作负载创建物化视图、把它注册到一个 source，然后 ClickStack 会在查询能被视图满足时自动使用视图而不是底层遥测表。这让用户可以把工作从查询时挪到写入时，常常带来可观的性能提升。

随着我们对该特性经验的积累，我们开始在产品其他部位寻找应用同样思路的机会。有一个区域立刻脱颖而出：自动补全和过滤值建议。搜索侧边栏和查询构建器这类功能依赖对底层遥测数据的探查来发现可用的属性 key 和 value。历史上这需要直接查询线上的 `otel_logs` 和 `otel_traces` 表。做法虽然简单，但随着数据集增长扩展性很差。用户往往被迫在「慢的探查查询」和「采样结果太少、不够有用」之间二选一。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/autocomplete_v2_8759ebcc76.mp4" type="video/mp4" />
</video>

为解决这个问题，我们开始把物化视图作为默认 ClickStack schema 的一部分交付。ClickStack 不再在查询时扫描遥测表，而是维护专门用于元数据发现的紧凑汇总表。这些视图使用 [`AggregatingMergeTree`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 引擎，在写入时就以 15 分钟为桶预聚合属性 key、value 及其频次。

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS otel_logs_attr_kv_rollup_15m_mv
TO otel_logs_kv_rollup_15m
AS WITH elements AS (
    SELECT 'NativeColumn' AS ColumnIdentifier,
        toStartOfFifteenMinutes(Timestamp) AS Timestamp,
        'SeverityText' AS Key,
        CAST(SeverityText AS String) AS Value
    FROM otel_logs
    UNION ALL
    -- similar UNION ALL branches for ServiceName, ScopeName, etc.
)
SELECT Timestamp, ColumnIdentifier, Key, Value, count() AS count
FROM elements
GROUP BY Timestamp, ColumnIdentifier, Key, Value;
```

在 source 发现过程中，ClickStack 会自动检测这些汇总表，并在可用时把自动补全请求路由过去。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image13_bc96331304.png)
*汇总表在 source 级别配置。*

结果是，自动补全查询不再和正常搜索负载抢资源。建议可以从一个小得多的预聚合数据集里取出，在较大的部署上显著降低延迟。由于频次在汇总时一并被记录下来，结果还能按热度排序，在不额外引入缓存层的情况下给出更相关的建议。一个原本用户可选的优化，现在已成为默认 ClickStack 体验的核心部分。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image4_62b27ef4a7.png)

### 给 map 加 ALIAS 列以启用 direct_read {#alias_columns_for_maps_to_enable_direct_read}

这是一篇把最好的留到了最后的博客。

关于可观测性 schema 最常见也最合理的抱怨之一，是访问动态属性可能很慢。OpenTelemetry 鼓励用任意元数据丰富遥测，这使得无法预知用户可能想查询的每一个属性。因此 ClickStack 用 ClickHouse 的 `Map` 类型存储 resource 属性、scope 属性和 log 属性。这提供了可观测性负载所需的灵活性，但有一个代价：查询单个 key 需要读取并解析整个 map。

我们评估过替代方案。JSON 类型特别有意思，因为它能自动把高频访问的路径物化成专用子列，减少查询时必须读取的数据量。但在实践中，额外的写入开销[对可观测性负载来说很少值得](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schema/map-vs-json)，因为这里的属性往往稀疏、高度可变且不断演进。目前来看，map 仍是动态遥测属性最实用的表示方式。

> 最近，[分片 map（sharded maps）](https://clickhouse.com/docs/sql-reference/data-types/map#bucketed-map-serialization)作为另一种降低单个 map value 访问成本的有前途方案出现了。该特性与下面的优化互补——后者聚焦于加速对 map 属性的搜索，而不是降低读取它们的成本。

前面展示的原始 schema 已经在 map key 和 map value 上都用了 Bloom filter。这可以在对 map 求条件时使用。

```sql
INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1
```

例如在搜索 `LogAttributes['foo'] = 'bar'` 时，一个 Bloom filter 可以排除掉 key `foo` 不存在的 granule，另一个可以排除掉 value `bar` 不存在的 granule。这工作得相当不错，但 Bloom filter 是概率性的、且工作在 granule 级别。即便裁剪之后 ClickHouse 仍需读取并验证剩余数据，而假阳性意味着有些 granule 会被不必要地读取。

日志正文上 text index 的成功，让我们思考能否把同样的方法用到 map 上。与 Bloom filter 不同，text index 是精确的，而且能参与 `direct_read` 优化，让 ClickHouse 直接从索引满足高选择性搜索——完全不必读列。

难点在于，分别作用于 map key 和 map value 的两个 text index 只能告诉我们 `foo` 和 `bar` 存在于某行，但无法告诉我们它们是否属于同一个键值对。

我们的做法是把每个 key 和它的 value 拼成一个字符串，存成 Array。这个语义看起来有点怪，我们来拆解一下。

```sql
ResourceAttributeItems Array(String) ALIAS arrayMap((arr) -> concat(arr.1, '=', arr.2), ResourceAttributes::Array(Tuple(String, String)))
```

这里用 `ALIAS` 列是为了不在磁盘上存任何数据。我们真正想要的只是它上面的索引，而不是数组值本身。`arrayMap` 函数把提供的 lambda 应用到 `ResourceAttributes` 的每个元素上，而 `ResourceAttributes` 内部就是 tuple 数组。在 lambda 里，key 和 value 用 `=` 分隔符拼接。

查询时，我们把等值查询转换成对 text index 的操作。例如 `ResourceAttributes['foo']='bar'` 变成 `has(ResourceAttributeItems, concat('foo', '=', 'bar'))`。这让我们能用上 text index，最重要的是能用上 [`direct_read`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes#direct-read) 优化。对任何严格等值操作，查询时加载 map 的痛苦基本消失了。所有查询都从中大幅受益，其中一些在基准里提升最多 10 倍。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image12_715d184dff.png)
*绿色柱代表 Bloom filter，黄色柱代表使用 direct_read 优化的 text index。*

额外的好处是，text index 本身是可搜索的。由于索引按 token 组织，它能高效支持用 `startsWith` 做前缀查找。这为探查打开了新的可能。例如把拼接后的键值对索引起来后，我们可以通过查询以 `foo=` 开头的 token 快速发现某个 key 下的不同 value。ClickStack 用这些能力支撑自动补全、过滤建议以及其他整个应用中的元数据驱动功能，全部无需扫描底层遥测数据。key 与 value 探查查询的改进，让一些此前不切实际的产品功能成为可能。

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image1_3ba5976db0.png)
*绿色柱代表 ClickStack 之前的探查查询，黄色柱代表由同一批 text index 支撑的探查。*

> 💡 **译注**：`ALIAS` 列不落盘，但它的索引会。这是这套方案能成立的关键：把 key/value 拼成 `k=v` 只是为了让 text index 有一个「既含 key 又含 value、且两者绑定」的 token 来源。如果分别对 key 和 value 建索引，`foo` 和 `bar` 出现在同一行不同键值对里就会误判为命中；拼在一起后，只有 `foo=bar` 这个完整 token 存在才算命中，这就恢复了精确性。而 `direct_read` 让 ClickHouse 在索引层就判定「这个 granule 没有命中」，连列都不用解压——这也是为什么它比 Bloom filter 少了假阳性带来的无效读取。

## 结论 {#conclusion}

上面描述的优化都已并入默认的 ClickStack schema。它们合在一起覆盖了最常见的可观测性查询模式，同时平衡了查询性能、写入效率、存储开销和运维复杂度。最终的 schema 与最初的版本已经有显著差别，反映了数月的基准测试、迭代和针对真实负载的验证。

```sql
CREATE TABLE IF NOT EXISTS ${DATABASE}.otel_logs (
  `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
  `TraceId` String CODEC(ZSTD(1)),
  `SpanId` String CODEC(ZSTD(1)),
  `TraceFlags` UInt8,
  `SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
  `SeverityNumber` UInt8,
  `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
  `Body` String CODEC(ZSTD(1)),
  `ResourceSchemaUrl` LowCardinality(String) CODEC(ZSTD(1)),
  `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `ScopeSchemaUrl` LowCardinality(String) CODEC(ZSTD(1)),
  `ScopeName` String CODEC(ZSTD(1)),
  `ScopeVersion` LowCardinality(String) CODEC(ZSTD(1)),
  `ScopeAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `LogAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
  `EventName` String CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.cluster.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.cluster.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.container.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.container.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.deployment.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.deployment.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.namespace.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.namespace.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.node.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.node.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.pod.name` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.pod.name'] CODEC(ZSTD(1)),
  `__hdx_materialized_k8s.pod.uid` LowCardinality(String) MATERIALIZED ResourceAttributes['k8s.pod.uid'] CODEC(ZSTD(1)),
  `__hdx_materialized_deployment.environment.name` LowCardinality(String) MATERIALIZED ResourceAttributes['deployment.environment.name'] CODEC(ZSTD(1)),
  `ResourceAttributeItems` Array(String) ALIAS arrayMap((arr) -> concat(arr.1, '=', arr.2), ResourceAttributes::Array(Tuple(String, String))),
  `ScopeAttributeItems` Array(String) ALIAS arrayMap((arr) -> concat(arr.1, '=', arr.2), ScopeAttributes::Array(Tuple(String, String))),
  `LogAttributeItems` Array(String) ALIAS arrayMap((arr) -> concat(arr.1, '=', arr.2), LogAttributes::Array(Tuple(String, String))),
  INDEX idx_trace_id TraceId TYPE text(tokenizer = 'array'),
  INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE text(tokenizer = 'array'),
  INDEX idx_res_attr_items ResourceAttributeItems TYPE text(tokenizer = 'array'),
  INDEX idx_scope_attr_key mapKeys(ScopeAttributes) TYPE text(tokenizer = 'array'),
  INDEX idx_scope_attr_items ScopeAttributeItems TYPE text(tokenizer = 'array'),
  INDEX idx_log_attr_key mapKeys(LogAttributes) TYPE text(tokenizer = 'array'),
  INDEX idx_log_attr_items LogAttributeItems TYPE text(tokenizer = 'array'),
  INDEX idx_lower_body lower(Body) TYPE text(tokenizer = 'splitByNonAlpha')
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (toStartOfFiveMinutes(Timestamp), ServiceName, Timestamp)
TTL toDateTime(Timestamp) + ${TABLES_TTL}
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1, enable_block_number_column = 1, enable_block_offset_column = 1;
```

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image14_ae58510e68.png)

![](https://clickhouse.com/uploads/clickstack_perf_jul2026_image8_124b1be29c.png)
*绿色柱代表旧 schema，黄色柱代表优化后的 schema。查询 11 因量级更大而单独展示。*

结果已经见到了回报。以前在规模上挣扎的查询，现在从技术栈多个层面受益，从主键设计和 text index 到别名列和物化视图。schema 不再依赖针对特定负载的孤立优化，而是提供了强大的通用基础。同样重要的是，这里描述的许多技术都建立在 ClickHouse 原生特性之上，让我们能随着新版本发布持续享受数据库本身的改进。

这项工作只是故事的一部分。在本系列的下一篇里，我们会讲如何使用 ClickCannon 和这套演进后的 schema 为 ClickStack 构建一套全面的基准框架。我们会看到如何对可观测性负载建模、如何把吞吐换算成基础设施需求，以及由此得到的基准告诉我们在大规模运行 ClickStack 的成本是多少。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1195-get-started-today-sign-up&utm_blogctaid=1195)

---

## 总结

- **优化对象是查询模式，不是单条查询**：先枚举 9 类真实 UI 会产生的查询模式（Top N、直方图、单行回查、key/value 探查），再逐个针对性改 schema，最后用全负载回归验证，避免「单查询变快、整体变慢」。
- **主键改动是量级最大的一步**：`(ServiceName, TimestampTime)` → `(toStartOfFiveMinutes(Timestamp), ServiceName, Timestamp)`，让排序顺序与查询的时间排序对齐，从而激活 `read_in_order` 的早期短路。1 分钟桶实测不如 5 分钟桶，因为 granule 范围过碎。
- **text index 全面取代 Bloom filter 是主旋律**：`Body` 用 `splitByNonAlpha`，`TraceId` 和 map key 用 `array`，收益来自「确定性裁剪 + 可参与 `direct_read`」。代价是写入时的索引构建开销、索引存储占用，以及 `09_specific_log_lookup` 这类查询短暂的回归。
- **两个「不用存数据」的技巧最值得借鉴**：`_block_number`/`_block_offset` 让单行回查从「多列谓词过滤」变成「主键 + 精确行号」；`ALIAS` 列把 map 的 `k=v` 拼成 Array 但不落盘，只为了给它建 text index。
- **适用边界**：这套 schema 是为可观测性负载（属性稀疏、高基数、持续演进）定制的，基准环境固定为 640 MiB/s、3 副本 × 24 核。如果你的属性结构稳定且查询集中在少数固定路径，JSON 类型的自动子列物化可能更划算；如果主要负载不是时间范围 + Top N，5 分钟桶的收益也会减弱。
- **方法论比结论更可复用**：固定除 schema 以外的所有变量、每次改动都过五项指标（写入吞吐、写服务 CPU、写服务内存、`MaxPartCountForPartition`、读服务 CPU/内存）、并始终带上全负载做回归——这才是「5 倍」可复现的原因。
