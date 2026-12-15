# 在 Dash0 用 ClickHouse 搭一套可观测性方案

> 原文标题：Building an Observability Solution with ClickHouse at Dash0
> 原文链接：https://clickhouse.com/blog/building-an-observability-solution-with-clickhouse-at-dash0
> 发布日期：2025-04-07
> 原文作者：Miel Donkers

---

## 核心要点

- Dash0 把 Metrics、Logs、Spans 三类 OpenTelemetry 信号全部放进 ClickHouse，PostgreSQL 只存客户级配置，因此跨信号关联可以靠 `JOIN` 直接在表之间完成。
- 存储分三级：本地盘保留 **1–2 天**热数据，`TTL` 到 25 小时后迁到 AWS S3，再给 S3 挂一层本地缓存盘承接查询回读，兼顾成本与延迟。
- 主键用 `ResourceHash`（所有属性的哈希）而非 `service.name`，配合按天 `PARTITION BY`，既改善过滤又显著提升压缩率。
- 指标元数据单独建表并用 `AggregatingMergeTree` 去重，避免每个数据点重复写 `MetricName`、`MetricDescription` 等不变字段。
- 集群目前是**多副本 + 单分片**：多分片会让每次表迁移都要逐分片执行，复杂度上升，暂时不值。
- 采样（`SAMPLE`）的采样列必须在排序键里，且列类型决定最小采样率——`UInt8` 的下限约为 **0.003**，再低 ClickHouse 会放弃采样直接全表扫。

## 导读

这是一篇工程实践复盘：一个 OpenTelemetry 原生的可观测性平台，从选型、存储分层、表结构设计一直讲到采样和 JOIN 优化的具体取舍。Dash0 的创始团队出身 Instana，早期用 Cassandra 和 ElasticSearch，后来把 ClickHouse 变成核心存储，所以文中大量决策都带着「我们踩过」的痕迹。最值得看的是三处细节：为什么用 `ResourceHash` 而不是 `service.name` 做主键前缀、`AggregatingMergeTree` 在查询前不保证合并所带来的正确性陷阱、以及 Bloom Filter 索引为什么对 `Attributes['k'] = ''` 这种写法无效。读完你能拿到一套可以直接对照的 ClickHouse 可观测性建表方法论。

---

Dash0 的创始团队来自 Instana——一家以可观测性工具创新著称的公司。Instana 早期重度依赖 Cassandra 和 ElasticSearch 作为存储方案，随着平台演进，团队转向把 ClickHouse 作为核心数据库技术之一。这次转变解决了客户需求和功能需求同时增长时，我们对效率与可扩展性的要求。

![dash0_dashboard.png](https://clickhouse.com/uploads/dash0_dashboard_7bd7a80c83.png)

我们创立 Dash0 时，把 ClickHouse 作为主存储来评估是很自然的第一步，尤其是因为有两位创始人曾在 ClickHouse 参与构建其云产品。快进到今天，ClickHouse 是我们所有 OpenTelemetry 数据的主存储，PostgreSQL 是唯一另一个数据库，只负责客户特定的设置及相关数据。

这篇文章里，我会分享我们的 ClickHouse 之旅——从最初的评估到技术实现细节——重点讲那些让 Dash0 得以成立的关键特性。

## 决策阶段

Dash0 的目标是做[OpenTelemetry 原生](https://www.dash0.com/blog/opentelemetry-native-the-future-of-observability#what-does-an-open-telemetry-native-observability-tool-look-like)的平台，完整利用 OpenTelemetry 各信号所提供的信息广度：

* **跨信号关联**：工程师可以从指标出发，下钻到相关 trace，再在同一个工作流里查看关联的日志
* **服务健康监控**：平台保留 OpenTelemetry 的语义约定（semantic conventions），自动生成有意义的仪表盘或可执行的告警
* **简化排障**：通过维护信号之间的关联关系，Dash0 显著缩短故障期间的平均恢复时间

这些特性自然会往下传导到存储层，带来若干硬性要求：

* 处理并存储所有种类的信号：Metrics、Logs 和 Spans
* 能通过一个信号引用另一个信号，方式可以是 Resource 属性，也可以是 `TraceId`、`SpanId` 这类字段（日志侧的关联见 [https://opentelemetry.io/docs/specs/otel/logs/#log-correlation](https://opentelemetry.io/docs/specs/otel/logs/#log-correlation)）
* 要能承受高基数数据，因为属性既存在于 Resource 层级，也存在于单个信号层级

把这些要求合起来看，把数据统一到一个系统里是最合理的。这样可以直接在表上做 `JOIN` 来组合不同信号，也能利用 ClickHouse 在监控类负载上已被验证的可扩展性。

ClickHouse 的列式架构非常擅长处理 OpenTelemetry 属性带来的高基数数据（属性就是给遥测数据补充上下文和元数据的键值对）。属性可以存成 `Map(String, String)` 类型，而[物化列（materialized column）](https://clickhouse.com/docs/en/sql-reference/statements/alter/column#materialize-column)能把[高频查询的属性](https://opentelemetry.io/docs/specs/semconv/)（比如 `service.name`）抽取到专用列，加快查找。此外，随着[原生 JSON 支持](https://clickhouse.com/docs/sql-reference/data-types/newjson)的加入，ClickHouse 现在能更高效地存储复杂的动态结构——它承诺兼得 `Map` 的灵活性与物化列的性能，进一步简化配置。

ClickHouse 还为 [Java 和 Golang 提供了健壮的客户端库](https://clickhouse.com/docs/en/integrations/language-clients)，这两种语言对我们的技术栈都至关重要。Dash0 工程团队精通 Java，而 Golang 也是自然之选，因为大量 OpenTelemetry 及相关库和集成都是用这门语言写的。举例来说，我们打算用来处理入站数据的 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 就是 Go 写的，而且其贡献仓库里已经包含了一个 [ClickHouse exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/)。

## 运营 ClickHouse

除了支撑 Dash0 功能所需的表结构（后文会详细展开），我们还基于自身经验仔细优化了 ClickHouse 的运维层面。这些优化在可维护性、性能和成本效率之间取得平衡。当然，我们也会持续[通过 Dash0 自身来监控 ClickHouse](https://www.dash0.com/hub/integrations/int_clickhouse_cloud/overview)，确保它自己也跑得顺畅。

### 存储

对任何可观测性平台来说，数据量都会随客户账户规模快速膨胀，存储成本因此成为关键考量，而这又与查询性能要求天然存在张力。日志和 span 也许几周后就失去相关性，但在 Dash0，我们希望指标能保留一年以上，以支持季节性趋势分析。

结合我们在 ClickHouse 工作期间积累的经验，我们实现了混合存储方案：AWS S3 存储加临时本地存储。这套配置[ClickHouse 原生支持](https://clickhouse.com/docs/en/operations/storing-data)。客户使用模式表明，最近 1–2 天的数据被查询得最频繁——这与查看仪表盘、或基于 [trace 信号](https://www.dash0.com/distributed-tracing)做故障排查的场景吻合。

得益于 ClickHouse 能做到的高压缩率，把数据从热存储搬到冷存储的紧迫性被推迟了，因此 1–2 天的热存储完全可行。

我们的多级磁盘配置由以下部分组成：

* 1–2 天本地存储
* 数据迁移到 AWS S3
* 用于查询缓存的本地存储

这个查询缓存让从 S3 取回的数据在本地保留一段时间，加速对同一数据的后续查询，同时减少 S3 的 GET 请求成本。

磁盘配置大致如下：

```xml
<clickhouse>
   <storage_configuration>
       <disks>
           <default>
               <keep_free_space_bytes>536870912</keep_free_space_bytes>
           </default>
           <disk_s3>
               <data_cache_enabled>true</data_cache_enabled>
               <endpoint>...s3 endpoint...</endpoint>
               <type>s3</type>
           </disk_s3>
           <disk_s3_cache>
               <disk>disk_s3</disk>
               <path>/mnt/cache-disk/</path>
               <type>cache</type>
           </disk_s3_cache>
       </disks>
       <policies>
           <s3tiered>
               <move_factor>0.100000</move_factor>
               <volumes>
                   <n_1_hot>
                       <disk>default</disk>
                   </n_1_hot>
                   <n_2_cold>
                       <disk>disk_s3_cache</disk>
                   </n_2_cold>
               </volumes>
           </s3tiered>
       </policies>
   </storage_configuration>
</clickhouse>
```

{{< figure src="/images/posts/clickhouse/blog-0135-building-an-observability-solution-with-clickhouse-at-dash0/01-storage-tiers.svg" caption="Dash0 的三级存储：写入落本地热卷，`TTL` 到 25 小时后迁往 S3 冷卷，S3 读回的数据再落到本地缓存盘，避免重复的远端读取。" >}}

![Blog_BuildingAnObservabilitySolutionDiagram_202504_V1.0_1 of 4.png](https://clickhouse.com/uploads/Blog_Building_An_Observability_Solution_Diagram_202504_V1_0_1_of_4_894f9553b6.png)

### 表结构中的排序

这里不展开完整表结构，但 `ORDER BY`、`PARTITION BY` 和 `TTL` 的定义都与存储相关。

`TTL` 子句确保 ClickHouse 把数据正确地搬到 S3 磁盘：

```sql
TTL toDateTime(Timestamp) + INTERVAL 25 HOUR TO VOLUME 'n_2_cold',
   toDateTime(Timestamp) + INTERVAL 13 MONTH DELETE
```

`ORDER BY` 子句之所以重要，有两个原因：

- 查询数据
- 压缩数据

设计 ClickHouse 表结构时，我们在主键选择上做了有策略的取舍。与 [ClickHouse Exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/bb534937e13c605cb3bf3e90c5358d859c5c7b5a/exporter/clickhouseexporter/exporter_logs.go#L160) 对所有信号都在主键里使用 `service.name` 不同，我们生成所有属性的哈希，称为 `ResourceHash`，起到类似作用。我们的主键由 `ResourceHash` 加 `Timestamp` 字段组成。

把 `ResourceHash` / `service.name` 放在 `Timestamp` 之前，带来两个关键优势：

* **过滤优化**：在 OpenTelemetry 数据里，关联信号时按资源属性（也就是 `ResourceHash`）过滤非常常见。这个顺序让 ClickHouse 能选中更少的 mark，减少需要处理的记录数。
* **压缩更好**：来自同一服务或进程的信号通常具有相似特征——尤其是资源属性，也包括日志正文、span 名称等。按 `ResourceHash` 排序把相似数据聚在一起，相比 `Timestamp` 在前的顺序，显著提升 ClickHouse 的压缩效率。

反过来也有一套说法：先 `Timestamp` 再 `ResourceHash`。由于 Dash0 的所有查询都带时间范围，把 `Timestamp` 放前面能高效收窄需要读取的记录数，而 `ResourceHash` / `service.name` 未必总用于过滤。不过我们用「按天（从 `Timestamp` 取出）做 `PARTITION BY` 键」缓解了这个顾虑——这确保 ClickHouse 只读取指定时间范围内的 part。

虽然 ClickHouse 通过[projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection)支持为同一张表定义多个主键，我们因为存储成本上升而放弃了这个方案。

{{< figure src="/images/posts/clickhouse/blog-0135-building-an-observability-solution-with-clickhouse-at-dash0/02-orderby-tradeoff.svg" caption="排序键的两种排法各自的得失：Dash0 选择 `ResourceHash` 在前的顺序，再把时间过滤交给按天分区来兜住。" >}}

### 副本与分片

在我们的 ClickHouse 集群配置里，至少目前，我们选择多副本加单分片。虽然未来某个时点仍可能转向多分片，但眼下这套配置更简单，也足够满足需求。

多分片意味着[表迁移需要对每个分片单独执行](https://clickhouse.com/docs/architecture/cluster-deployment)，集群的其他变更也更复杂。

## 基于 ClickHouse 的 Dash0 功能

这一节展开讲表结构，以及我们用来支撑 Dash0 功能的其他 ClickHouse 特性。

### 指标元数据

OpenTelemetry Collector 的标准 ClickHouse Exporter 会[按记录、并按指标类型分表](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/d1d4d693eee7f81752c8270f8777fa585a480579/exporter/clickhouseexporter/internal/gauge_metrics.go#L20)存储所有指标信息。这种做法效率不高，原因有三：

1. `MetricName`、`MetricDescription`、`MetricUnit` 这类元数据在各个数据点之间保持一致。为每个数据点重复这些数据会造成显著的数据冗余。即便是每个数据点的属性，也常常共享相同或相似的值（例如 `http.response.status_code` 的 `200` 与 `500`），因此本可以去做重。
2. 用 Map 类型列存属性处理起来慢，作为主键组成部分也不理想。
3. 在不了解指标类型（sum、gauge、histogram 等）的情况下查询某个指标，需要在五张不同的表里搜索。

为解决这些问题，我们采用了 ClickHouse 的 Prometheus Remote Write 库已经在用、ClickHouse 自己的 [Time-Series 引擎](https://clickhouse.com/docs/en/engines/table-engines/special/time_series#target-tables)也已实现的策略：把元数据存到单独的表中，用一个 ID 引用实际的数值。

虽然我们仍然为不同指标类型维护不同的表（它们的列结构不同），但这一策略极大改善了压缩。我们 gauge 表的简化版本如下：

```sql
CREATE TABLE IF NOT EXISTS otel.otel_metrics_gauge
(
 `MetricHash` UInt64 Codec(LZ4),
 `StartTimeUnix` DateTime64(9) CODEC(Delta, LZ4),
 `TimeUnix` DateTime64(9) CODEC(Delta, LZ4),
 `Value` Float64 CODEC(LZ4),
)
ENGINE MergeTree
PARTITION BY toDate(TimeUnix)
ORDER BY (MetricHash, TimeUnix)
```

`MetricHash` 作为与元数据表关联的 join 列，下面会进一步说明。

由于指标通常以固定频率采集——比如每 15 秒一次——`TimeUnix` 列上的 `Delta` 压缩效果非常好。数值本身通常也不会有太大变化，保证变化量很小，因此压缩效果同样不错。

指标元数据表长这样：

```sql
CREATE TABLE IF NOT EXISTS otel.otel_metrics_metadata
(
 `TimeUnix` Date CODEC(Delta, LZ4),
 `MetricName` LowCardinality(String) CODEC(LZ4),
 `MetricHash` UInt64 CODEC(LZ4),
 `FirstSeen` SimpleAggregateFunction(min, DateTime64(9)) CODEC(T64, LZ4),
 `LastSeen` SimpleAggregateFunction(max, DateTime64(9)) CODEC(T64, LZ4),
 `ResourceAttributes` SimpleAggregateFunction(anyLast, Map(String, String)) CODEC(LZ4),
 `ResourceSchemaUrl` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `ScopeName` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `ScopeVersion` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `ScopeAttributes` SimpleAggregateFunction(anyLast, Map(String, String)) CODEC(LZ4),
 `ScopeDroppedAttrCount` SimpleAggregateFunction(anyLast, UInt32) CODEC(LZ4),
 `ScopeSchemaUrl` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `MetricDescription` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `MetricUnit` SimpleAggregateFunction(anyLast, String) CODEC(LZ4),
 `MetricAttributes` SimpleAggregateFunction(anyLast, Map(String, String)) CODEC(LZ4),
 `MetricType` SimpleAggregateFunction(anyLast, Enum8('MetricTypeEmpty' = 0, 'MetricTypeGauge' = 1, 'MetricTypeSum' = 2, 'MetricTypeHistogram' = 3, 'MetricTypeExponentialHistogram' = 4, 'MetricTypeSummary' = 5)) CODEC(LZ4),
 `SumAggTemp` SimpleAggregateFunction(anyLast, Enum8('AggregationTemporalityUnspecified' = 0, 'AggregationTemporalityDelta' = 1, 'AggregationTemporalityCumulative' = 2)) CODEC(LZ4),
 `SumIsMonotonic` SimpleAggregateFunction(anyLast, Boolean) CODEC(LZ4),
)
ENGINE = AggregatingMergeTree() PARTITION BY toYYYYMM(TimeUnix)
ORDER BY (TimeUnix, MetricName, MetricHash)
```

这张表里有几处大概需要解释一下 :)

我们最重要的设计决策之一，是给指标元数据表用 `AggregatingMergeTree`——这和 ClickHouse 为其 [Tags 表（TimeSeries 表引擎的一部分）](https://clickhouse.com/docs/en/engines/table-engines/special/time_series#inner-table-engines)采用的做法相同。该引擎保证在表持续写入的情况下数据会被持续去重。由于 `Resource`、`Scope`、`Metric` 属性在数据点之间很少变化，对这些信息去重能显著减少 ClickHouse 按这些属性检索时必须处理的数据量。

`MetricHash` 字段封装了最关键的属性与字段，让我们可以安全地应用 [`anyLast` 聚合](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/anylast)函数，因为我们知道某些属性（如 `ResourceAttributes`）对同一 `MetricHash` 值不可能发生变化。

我们的 `FirstSeen` 与 `LastSeen` 列使用 `min`、`max` 聚合函数来跟踪某个时间序列的活跃区间。这个信息帮我们过滤掉在查询时间段内并不存在的指标，同样提升了查询效率。

同样的道理也适用于把 `TimeUnix` 字段放进 `ORDER BY` 子句的选择——这个设计乍看可能违反直觉。由于我们按月对元数据分区，以便让这些信息在热存储里留得更久，如果主键里没有任何时间字段，查询可能会扫整月的指标。把 `TimeUnix`（`Date` 类型，粒度到天）加入主键，就减少了匹配的行数。因为我们的所有查询都带时间范围，可以很容易地在这个 `TimeUnix` 列上额外加显式过滤，与 `FirstSeen`、`LastSeen` 一起使用。

使用 `AggregatingMergeTree` 在查询上有一个重要前提：数据合并不保证在查询执行前完成。这个细节很容易被忽略，但若查询没有相应调整，就会导致结果错误。举例来说，当某个时间序列一段时间没有收到数据时，未合并记录的 `FirstSeen` / `LastSeen` 区间可能看起来是这样：

![Blog_BuildingAnObservabilitySolutionDiagram_202504_V1.0_2 of 4.png](https://clickhouse.com/uploads/Blog_Building_An_Observability_Solution_Diagram_202504_V1_0_2_of_4_f750fab2b6.png)

显然，在记录未合并的情况下，*Time Series A* 永远不会被选中，即便它在查询范围之前和之后都存在。因此，在 `AggregatedMergeTree` 上跑查询时，要么用与表定义中相同合并函数的 `GROUP BY`，要么对表使用 [FINAL 关键字](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier)（通常更推荐简单的 `GROUP BY`）。

> 💡 **译注**：这里说的「合并不保证在查询前完成」是 `AggregatingMergeTree` 的正确性关键，而不只是性能问题。`FirstSeen`/`LastSeen` 的语义是「这条时间序列的活跃区间」，一旦数据被拆在多个未合并的 part 里，每个 part 只知道自己那一段，于是「查询窗口内是否存在」这个判断就会被切碎成若干互不相交的片段，看起来像序列消失了。ClickHouse 的合并是后台异步的，写入侧无法控制它何时发生，所以必须靠 `GROUP BY` + 合并函数（把 `min`/`max`/`anyLast` 跨 part 再聚合一次）或 `FINAL`（在读取时强制合并）把语义补回来。选 `GROUP BY` 通常更好，因为它只对参与聚合的列做合并，不像 `FINAL` 那样对整行去重。

### 采样

在 Dash0，我们把数据正确性放在首位，只选择性地使用采样。我们主要用采样为客户在长查询上先快速返回初步结果，同时在后台执行完整查询——我们最近发布的[分诊（triage）功能](https://www.dash0.com/blog/triage-the-quickest-way-to-finding-the-needle-in-the-haystack)就是这么用的。

要在 ClickHouse 查询里使用 [`SAMPLE` 子句](https://clickhouse.com/docs/sql-reference/statements/select/sample)，表结构必须专门设计来支持它。而由于采样列必须属于排序键，这通常意味着要新建表，而不是修改已有表。这也正是使用采样的主要挑战：找到既适合普通查询又适合采样查询的最优 `ORDER BY` 子句。

实现采样时我们建议：

1. 对各种方案做充分基准测试，确保现有性能不退化
2. 用 `EXPLAIN indexes=1 <query>` 分析不同表排序键和二级索引如何影响 part 与 granule 的选择

另一件值得注意的事：可用的采样率取决于所选类型。类型可以是 `UInt8` 到 `UInt64` 之间的任意一种。这也意味着，为了更好的排序而减少「组」的数量——比如用 `xxh3(SpanId) % 10` 只造 10 组——是不行的。即便用 `UInt8`，ClickHouse 也假定有 256 个「组」，选 0.1 的采样率会生成 `WHERE <sample_column> < 26` 这样的条件，结果仍然会选中 100% 的记录。

因此，列的选型也决定了可选的最大采样比。用 `UInt8` 时，最低采样率约为 0.003。如果想更低，ClickHouse 会判定无法采样，直接扫描全部记录。

#### 我们的做法

结合我们已有的排序键和上面关于采样的信息（其中一部分是我们在基准测试中才发现的），我们有几个候选排序键想评估。我们 spans 表原本的排序键是 `ORDER BY (ResourceHash, Timestamp)`。

我们认为可能可行的 `ORDER BY` 子句：

* （traces2）`toStartOfHour(Timestamp), ResourceHash, xxh3(SpanId)`
* （traces3）`ResourceHash, SpanName, xxh3(SpanId)`
* （traces4）`ResourceHash, toStartOfHour(Timestamp), xxh3(SpanId)`
* （traces5）`xxh3(SpanId) % 256, ResourceHash, Timestamp`

针对每个排序键，我们各建一张表并加载了 3 天数据。我们确定要验证几件事：

* 压缩率，确保新表结构的存储成本不会大幅上升
* 现有（非采样）查询的耗时
* 使用采样时的查询耗时
* 验证主索引和二级（data-skipping）索引的使用情况，交叉核对前面查询得到的数字是否合理

为了便于跑基准测试（[clickhouse-benchmark](https://clickhouse.com/docs/operations/utilities/clickhouse-benchmark) 在这方面很好用），我们收集了一些常用查询，放进单独的 SQL 文件，比如下面这个（按时间戳取一批 span）：

```sql
WITH subtractHours(toDateTime('${QUERY_TS}'), ${QUERY_DURATION} + 1) AS startTime, subtractHours(toDateTime('${QUERY_TS}'), 1) AS endTime
SELECT
    ResourceHash,
    Timestamp,
    SpanAttributes,
    SpanName
FROM ${QUERY_TABLE} ${QUERY_SAMPLE}
WHERE (Timestamp >= startTime) AND (Timestamp <= endTime) AND (ParentSpanId = '')
ORDER BY
    Timestamp ASC
LIMIT 50
FORMAT Null
SETTINGS use_query_cache=false;
```

通过变量（我们用脚本替换，见下），可以方便地对不同时长、不同表等跑同一脚本。

另外，用了 `FORMAT Null`，查询实际不返回数据。这确保基准测试不把回传数据给客户端的开销算进去，让查询耗时保持「纯净」——在对比采样与非采样查询时这一点至关重要。

我们用来触发这些查询的脚本：

```bash
#!/usr/bin/env bash

TIMESTAMP=$(date +%Y-%m-%d-%H-%M)
RESULTS_FOLDER="results"
mkdir -p ${RESULTS_FOLDER}

# Some fields replaced in the scripts
QUERY_TS=$(date --utc +'%F %H:%M:%S')

for DURATION in "1" "12" "24" "72"; do

  for FILE in *.sql; do

	for TABLE in traces traces2 "traces2 SAMPLE 0.01"; do

	  OUTPUT_FILENAME="${FILE#queries/}"
	  OUTPUT_FILENAME="${OUTPUT_FILENAME%.sql}"
	  OUTPUT_FILENAME="${RESULTS_FOLDER}/${TIMESTAMP}-${OUTPUT_FILENAME}-${DURATION}h-${TABLE}.txt"

	  echo "##################################################"
	  echo "Running benchmark for ${FILE} and table ${TABLE}"

	  # Need to export the template variables otherwise not available in the subshell
	  export QUERY_TABLE=${TABLE%%SAMPLE*}
	  export QUERY_SAMPLE=${TABLE#$QUERY_TABLE}
	  export QUERY_DURATION=${DURATION}
	  export QUERY_TS
	  QUERY=$(envsubst < ${FILE})

	  # Print the query also to the OUT_FILE to have it for reference
	  echo -e "Query:\n\n${QUERY}\n\n" | tee "${OUTPUT_FILENAME}"

	  # Remove all linebreaks from the query, but add one at the end for ClickHouse
	  echo "${QUERY}" | tr '\n' ' ' | xargs -0 printf '%s\n' | clickhouse-benchmark --cumulative --user otel --password otel  --host localhost --port 9000 -i 10 2>&1 | tee --append "${OUTPUT_FILENAME}"

	  sleep 5
	done
  done
done
```

跑完这些基准测试后，我们观察到几件值得注意的事：

* 「traces2」「traces3」「traces4」三张表的压缩率都很接近，但都不如原表
* 「traces5」表（`ORDER BY (xxh3(SpanId) % 256, ResourceHash, Timestamp)`）在采样上远远最快，因为它能高效跳过大量 granule 不扫。但相比原「traces」表，它在任何不采样的普通查询上表现都非常差
* 「traces4」表略胜「traces2」和「traces3」两种方案，但优势不大
* 视具体查询而定，在 12–24 小时以下的时间范围上做采样，并没有明显减少查询耗时

基于这些结果，我们最终选定的排序键是 `ResourceHash, toStartOfHour(Timestamp), xxh3(SpanId)`。我们还发现 `Timestamp` 上的二级 `minmax` 索引对查询性能影响最大。这也解释了为什么普通表表现这么好，同时也解释了「traces5」为什么表现这么差——时间戳被打得太散了。

### 其他经验

最后，我们简要过几条不那么显然、但可能带来实质差别的经验。

#### 索引的使用

Data skipping 索引能显著减少 ClickHouse 需要读取的 granule 数，但它们的效力取决于是否使用了兼容的子句和函数。更具体地说，不同 Bloom Filter 类型[支持不同的函数](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#functions-support)。而且 Bloom Filter 擅长优化正向匹配，不能用来优化反向匹配。

给 `Map` 内容建索引时，可以这样写：

```sql
INDEX idx_attr_key mapKeys(Attributes) TYPE bloom_filter(0.01) GRANULARITY 1
```

然而查询语法影响巨大——尤其在 `Map` 类型上测试键是否存在时：

* `has(Attributes, 'some_key')` 会正确利用这个 Bloom Filter
* `Attributes['some_key'] = ''`（空字符串）不会使用索引。一个有意写入的空值与键不存在在语义上相同，这两种情况无法区分，而 Bloom Filter 无法用于后者。

为确保查询用上可用索引，在查询前面加上 `EXPLAIN indexes=1 <query>`。下面的输出清楚展示了哪些索引被使用、查询的哪些部分没有利用上可用的优化。

这是一个只查 `Attributes['error']` 且值非空（效果等同于键存在性检查）时的 `EXPLAIN` 结果：

```sql
EXPLAIN indexes = 1
SELECT Attributes['error']
FROM logs
WHERE (toDateTime(Timestamp) >= subtractMinutes(now(), 10)) AND (NOT ((Attributes['error']) = ''))

Query id: 6b792380-5937-4cb7-9617-c846a4543895

┌─explain──────────────────────────────────────────────────────────────────────┐
│ Expression ((Project names + Projection))                                    │
│   Expression                                                                 │
│     ReadFromMergeTree (logs)                                                 │
│       PrimaryKey                                                             │
│         Keys:                                                                │
│           Timestamp                                                          │
│         Condition: and((toDateTime(Timestamp) in [1741693620, +Inf)))        │
│         Parts: 11/11                                                         │
│         Granules: 3030/6868                                                  │
│       Skip                                                                   │
│         Name: idx_timestamp                                                  │
│         Description: minmax GRANULARITY 1                                    │
│         Parts: 9/11                                                          │
│         Granules: 1715/3030                                                  │
└──────────────────────────────────────────────────────────────────────────────┘
```

这里 `idx_attr_key` 并没有被使用。反过来，如果我们在查询里额外加上 `has(Attributes, 'error')` 条件，索引就会被利用：

```sql
EXPLAIN indexes = 1
SELECT Attributes['error']
FROM logs
WHERE (toDateTime(Timestamp) >= subtractMinutes(now(), 10))
  AND (NOT ((Attributes['error']) = ''))
  AND has(Attributes, 'error')

Query id: a5a6181f-9359-49d7-ab78-921e1cc64c86

┌─explain──────────────────────────────────────────────────────────────────────┐
│ Expression ((Project names + Projection))                                    │
│   Expression                                                                 │
│     ReadFromMergeTree (logs)                                                 │
│       PrimaryKey                                                             │
│         Keys:                                                                │
│           Timestamp                                                          │
│         Condition: and((toDateTime(Timestamp) in [1741693620, +Inf)))        │
│         Parts: 11/11                                                         │
│         Granules: 3030/6868                                                  │
│       Skip                                                                   │
│         Name: idx_timestamp                                                  │
│         Description: minmax GRANULARITY 1                                    │
│         Parts: 9/11                                                          │
│         Granules: 1715/3030                                                  │
│       Skip                                                                   │
│         Name: idx_attr_key                                                   │
│         Description: bloom_filter GRANULARITY 1                              │
│         Parts: 8/9                                                           │
│         Granules: 279/1715                                                   │
└──────────────────────────────────────────────────────────────────────────────┘
```

随着表结构和访问模式演进，定期检查索引使用情况有助于维持查询性能。

#### JOIN 与子查询

在 ClickHouse 上工作时（至少撰写本文时），通常最好尽可能减少 JOIN（不过 ClickHouse 团队正在这个方向大力投入，敬请期待！）。大多数场景下，ClickHouse 用子查询比用 JOIN 表现更好。不过当确实需要 JOIN 时，可以考虑以下建议：

* **用对 JOIN 类型**。如果左侧的一个值匹配右侧的多个值，JOIN 会返回多行——也就是所谓的笛卡尔积。如果你的场景不需要右侧的全部匹配、只要任意一个，可以用 `ANY` JOIN（例如 `LEFT ANY JOIN`）。它们比普通 JOIN 更快、占用内存更少。选择最优 JOIN 类型时请参考 ClickHouse 的文档和博客文章。
* **缩小参与 JOIN 的表**。JOIN 的运行时间和内存消耗与左右表的大小成正比。为了减少 JOIN 处理的数据量，在查询的 `WHERE` 或 `JOIN ON` 子句里加额外过滤条件。ClickHouse 会尽可能把过滤条件下推到查询计划的深处，通常在 JOIN 之前。如果过滤没有被自动下推（用 `EXPLAIN` 确认），可以把 JOIN 的一侧改写成子查询来强制下推。也可以尝试把相关过滤直接写进 JOIN 条件以减少数据量，例如 `JOIN … ON a.ServiceName = b.ServiceName AND b.Timestamp > startTime AND b.Timestamp < endTime`。ClickHouse 团队正在投入支持自动谓词下推，所以这条建议之后可能过时。
* **用默认值作为外连接的无匹配标记**。左/右/全外连接会包含左表/右表/两表的全部值。如果某个值在另一张表里找不到连接对象，ClickHouse 会用特殊标记替代连接对象。SQL 标准要求数据库用 NULL 作为这个标记。在 ClickHouse 里，这需要把结果列包成 `Nullable`，带来额外的内存和性能开销。作为替代，可以设置 `join_use_nulls = 0`，用结果列数据类型的默认值作为标记。

> ClickHouse 团队在 JOIN 性能上投入巨大，我们预计上述建议会变化甚至变得多余。请始终查阅文档和发布说明以获取最新改进。

## 结论

Dash0 把 ClickHouse 作为 OpenTelemetry 原生可观测性平台的基础存储层，这体现了深思熟虑的数据库架构设计的力量。借助 ClickHouse 的列式结构、压缩能力和灵活的 schema 设计，我们构建了一套系统，能在高效处理高基数遥测数据的同时保持规模化的性能。我们采用策略性主键、并精心设计聚合策略的做法，被证明对同时达成速度与存储效率至关重要。

围绕存储分层的运维决策，以及在实现层面对采样策略、索引技术和 JOIN 优化的选择，反映了我们「性能与支撑高数据量、高基数并重」的取舍。这些工程选择来自我们对可观测性系统与 ClickHouse 本身的深入经验。随着 Dash0 持续演进，ClickHouse 打下的基础让我们有信心：平台能随客户不断增长的可观测性需求一同扩展，同时保持有效系统监控与排障所需的查询性能。

## 总结

- **统一存储换关联能力**：三类信号同库，跨信号关联可以直接 `JOIN`，代价是要为高基数属性设计好物化列或 `Map` 的处理方式。
- **存储分层是成本的主开关**：1–2 天本地热数据 + S3 冷数据 + 本地查询缓存，把「数据量增长」和「查询延迟」解耦；`TTL ... TO VOLUME` 就够用，不需要自己写迁移任务。
- **主键顺序没有免费答案**：`ResourceHash` 在前优化属性过滤与压缩，`Timestamp` 在前优化时间收窄；用按天 `PARTITION BY` 补上时间维度是这次的关键取巧。
- **`AggregatingMergeTree` 要配套查询写法**：后台合并不保证在查询前发生，`FirstSeen`/`LastSeen` 这类区间状态必须靠 `GROUP BY` 加合并函数或 `FINAL` 才正确。
- **索引不是建了就生效**：Bloom Filter 只对 `has()` 这类函数生效，`Attributes['k'] = ''` 用不上；上线前用 `EXPLAIN indexes=1` 逐条确认。
- **单分片是刻意的简化**：多分片会让表迁移与集群变更复杂化，在副本已经能解决可用性的前提下，先不引入分片是合理的工程判断。
