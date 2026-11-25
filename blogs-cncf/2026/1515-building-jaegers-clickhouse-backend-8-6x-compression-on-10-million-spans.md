# 构建 Jaeger 的 ClickHouse 后端：1000 万 span 上实现 8.6 倍压缩

> 原文标题：Building Jaeger’s ClickHouse backend: 8.6× compression on 10 million spans
> 原文链接：https://www.cncf.io/blog/2026/06/23/building-jaegers-clickhouse-backend-8-6x-compression-on-10-million-spans/
> 发布日期：2026-06-23
> 原文作者：Mahad Zaryab（CNCF Jaeger 项目维护者、Meta 软件工程师）

---

## 核心要点

- Jaeger v2.18.0 正式提供 ClickHouse 存储后端（alpha），这是社区呼吁了数年的能力；v2 采用 OpenTelemetry 数据模型，因此不能照搬 v1 的 schema 结论。
- 基准测试（单节点、1000 万 span / 100 万 trace）结果：写入吞吐超过 50k spans/sec，spans 表压缩比 8.6×，近 6 GiB 的 span 数据在磁盘上只占约 722 MiB。
- 主键选择了 `(service_name, name, start_time)` 而不是 `trace_id`：前者让多维搜索直接走主键；按 `trace_id` 排序时检索约 27 ms、搜索约 880 ms，换序后检索约 100 ms、搜索降到约 140 ms，**不对称的代价**是这次决策的关键。
- 丢掉的 trace 检索性能用两个便宜机制补回来：`trace_id` 上的 bloom_filter skip index，以及记录每个 trace 时间边界的 `trace_id_timestamps` 物化视图。
- 属性按类型分列（Bool / Int64 / Float64 / String / 复杂类型），在 resource、scope、span、event、link **五个层级**各存一份 Nested 列；纯属性查询无法用主键，必须和 service / operation / time 组合使用以避免重列扫描。
- Jaeger v2.18 内置 ClickHouse 原生的 SPM 方法，可以直接从 span 数据算出服务级延迟、调用速率与错误率，不再需要额外一条指标流水线。

## 导读

这篇文章由 Jaeger 维护者撰写，讲的是把 ClickHouse 接进 Jaeger v2 的完整设计过程：为什么列式存储在追踪场景里占优、schema 是怎么一步步定下来的、以及哪些取舍是被基准数据逼出来的。最有价值的部分不是「压缩比 8.6 倍」这个结果，而是作者展示的决策方法——先用基准暴露不对称的代价，再用两个低成本机制（skip index 与物化视图）把弱侧补回来。如果你正在为高基数、大批量的可观测性数据选存储，这篇的推理路径比结论更值得看。

---

作为一个长期维护 [Jaeger](https://www.jaegertracing.io/) 的人，过去几年里我不断看到用户请求支持 [ClickHouse](https://clickhouse.com/)。在 Jaeger v2.18.0 里，我们终于交付了它。最让我兴奋的不只是「ClickHouse 可用了」，而是它的架构简直像是为大规模遥测量身定做的。它能吞下巨大的、只追加的写入流，又能在毫秒级完成复杂的分析聚合，为团队提供了一个高效、生产级的存储后端。

对刚接触这个项目的人来说：Jaeger 是一个已毕业的云原生计算基金会（CNCF）分布式追踪平台，用于监控和排查复杂的微服务。它跟踪跨服务边界的请求，暴露延迟瓶颈与根因，最终降低团队的平均修复时间（MTTR）。通过原生集成 ClickHouse，Jaeger 现在可以利用列式存储，为数以十亿计的 span 提供极快的查询性能和高比例的数据压缩。

本文会解释为什么 ClickHouse 是存储 traces 的一个强选择、schema 在底层是怎么设计的，以及你今天就可以怎样在 Jaeger 里用上它。

## 为什么列式存储胜出

追踪问题本质上包含两件事：存储海量半结构化事件数据，然后跨多个维度——服务、操作、tag、耗时、时间范围、trace ID——快速搜索这些数据。Cassandra 和 Elasticsearch 服务 Jaeger 社区很久了，但它们带有运维成本：索引开销会带来延迟和费用，扩缩容变得复杂，保留策略的决策被迫做痛苦的取舍。

### 高吞吐写入与低延迟查询

ClickHouse 是一个列式 [OLAP 数据库](https://thenewstack.io/how-to-run-olap-and-oltp-together-without-resource-contention/)，专为这类约束而设计：高吞吐摄入、激进压缩、快速分析查询。对追踪来说，这几乎就是理想匹配。trace 数据天生高度重复——同样的服务名、操作名、状态码和 tag 一遍又一遍地出现。列式布局恰恰靠这种重复吃饭。

> 「trace 数据天生高度重复——同样的服务名、操作名、状态码和 tag 一遍又一遍地出现。列式布局恰恰靠这种重复吃饭。」

### 真正有意义的压缩

我们测量到 trace 数据上显著的压缩收益。像 `auth-service` 或 `payment-gateway` 这样的服务名会出现几十万次，操作名、tag key、状态码同理。在行式数据库里，这种冗余不会被压缩掉；在列式数据库里，ClickHouse 把相同的值聚在一起，压缩就变得轻而易举。结果？在我们的基准中，spans 表上达到 **8.6× 的压缩比**。

> 💡 **译注**：为什么列式布局能把「重复」变成「压缩」？因为列存把同一列的所有值连续排在一起，相同的服务名会形成一长串几乎相同的字节，通用的编码与压缩算法（字典编码、RLE、LZ4/ZSTD）在这类输入上效率极高。行存则把不同列混在一行里，相同值被其他字段隔开，压缩器看到的是一团噪声。这也是为什么「trace 数据重复度高」这个特性本身，只有在列式布局下才真正变成钱。

### 实时分析

ClickHouse 还打开了在 trace 数据上做更复杂分析查询的大门。由于列式存储上的聚合极为高效，Jaeger v2.18 内置了 ClickHouse 原生的 SPM 方法，可以直接从已存储的 span 算出服务级延迟、调用速率和错误率。这让团队能直接从追踪数据生成微服务的核心健康与性能指标，而不需要额外的指标流水线。

## 设计 schema

schema 设计才是真正棘手的地方。我们需要针对 Jaeger 的核心查询模式做优化：按 trace ID、服务、操作查找 trace；按属性过滤；时间范围查询；以及支撑 [Service Performance Monitoring（SPM）](https://www.jaegertracing.io/docs/2.17/architecture/spm/) 功能的聚合。这些约束并不都朝同一个方向拉。

Ha Anh Vu 早前有一篇[很好的文章](https://medium.com/jaegertracing/making-design-decisions-for-clickhouse-as-a-core-storage-backend-in-jaeger-62bf90a979d)，为 Jaeger v1 对 ClickHouse schema 做了基准测试，那项工作奠定了地基。但 Jaeger v2 采用 OpenTelemetry 数据模型，这迫使我们重新审视若干决策。

设计空间在一份[架构决策记录（ADR）](https://github.com/jaegertracing/jaeger/blob/v2.18.0/docs/adr/008-clickhouse-storage-schema.md)里有详细记载。下面几节走过一些值得理解的关键决策。

### 主键上的取舍

在 ClickHouse 里，主键不是唯一性约束。它定义的是磁盘上的排序顺序，并支撑一个稀疏索引（每 8192 行构成一个 granule，一个 granule 一条索引项）。选主键是 schema 里影响最大的单个决策。

我们有两个候选：

1. **为 trace 检索优化：** 按 `trace_id` 排序。一条 trace 的所有 span 落在同一个连续块里，GetTrace 就是一次寻道加顺序读。但搜索查询要为这个优化付代价：`service_name` 和 `operation_name` 过滤完全用不上主键索引。
2. **为搜索优化（最终选择）：** 按 `(service_name, name, start_time)` 排序。按服务、操作加时间窗口过滤的搜索查询，变成直接的主键查找。

决定落在一次**不对称的取舍**上。按 `trace_id` 排序会让搜索性能变得很糟，而按 `(service_name, name, start_time)` 排序对 trace 检索的伤害小得多，因为我们能用两个便宜机制把失去的性能大部分找回来：

1. 在 `trace_id` 上建一个 `bloom_filter` skip index，让引擎在不读取某个 granule 的情况下就能证明它不可能包含指定 ID。
2. 一个 `trace_id_timestamps` 物化视图，告诉搜索路径每条匹配 trace 的时间边界，使后续的 GetTraces 调用能够裁剪分区和 granule。

早前用 `trace_id` 排序 schema 跑的一次基准清楚地展示了这种不对称：trace 检索约 27 ms，但一次搜索查询要花约 880 ms。改按（`service_name`、`name`、`start_time`）排序后，trace 检索升到约 100 ms（变慢了，但远在可交互阈值之内），而多条件过滤搜索降到约 140 ms。

下图把两种排序顺序的代价并排放在一起，注意「变慢的那一侧」只慢了一个数量级里的一小段，而「变快的那一侧」快了六倍多：

{{< figure src="/images/posts/cncf/1515-building-jaegers-clickhouse-backend-8-6x-compression-on-10-million-spans/01-primary-key-tradeoff.svg"
    caption="主键取舍：按 trace_id 排序时 GetTrace 只需一次寻道，但多维搜索必须全表扫 granule；改按 (service_name, name, start_time) 排序后搜索走主键，trace 检索的损失由 trace_id 上的 bloom_filter skip index 与 trace_id_timestamps 物化视图补回。" >}}

### 存储带类型的属性

在 Jaeger v1 里，tag 永远是字符串。v2 的 reader API 接受带类型的 map，属性的值可以是 Bool、Int64、Float64、String，或者复杂类型（Bytes、Slice、Map）中的一种。我们需要跨这些类型做查询，所以存储层不能把所有东西都塌成字符串。

schema 利用 ClickHouse 的 [Nested](https://clickhouse.com/docs/sql-reference/data-types/nested-data-structures/nested) 列，为每种原始类型各建一份，并在 span、event、link、resource、scope 五个层级上重复。可以把它想成每一行内部的一张小表；每张小表都可以有自己的一组属性名和值。这种方式让属性过滤能使用与查询普通表相同的查询语义。

不过值得指出：**纯属性搜索天然更贵**，因为它们无法充分利用 ClickHouse 的主索引。表的索引是围绕顶层结构字段——具体说就是 `service`、`operation`、`time`——优化的。为了获得最佳查询性能并避免沉重的列扫描，用户应当始终把属性过滤与这些字段组合使用，以限制 ClickHouse 需要扫描的数据量。

### 物化视图

Jaeger 有一些查询不符合 spans 表的排序顺序。例如 Jaeger UI 需要快速加载已知服务名和操作的完整列表，而 trace 搜索常常需要高效访问 trace 的时间范围。

与其用昂贵的全表扫描来回答这些查询，我们用物化视图预先计算数据。在 ClickHouse 中，[物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)会自动把写入源表的插入做变换，并把结果写进经过优化的目标表。

这条路径被用来加速服务名、操作，以及 trace ID 时间范围的查询。

### 属性的五个层级

有一个技术挑战从 span 的 schema 上不那么容易看出来：存储层如何解释属性查找。举例来说，当搜索 `http.status_code=200` 时，系统本身无法区分这个「200」是字符串还是整数，是 span 级属性还是 resource 级属性。取决于具体服务，同一个逻辑 key 可能被归类在 `str_attributes` 或 `int_attributes` 下，而且它可能存在于五个数据层级中的任意一个：resource、scope、span、event、link。

为了解决这个问题，我们维护一张专门的 [`attribute_metadata`](https://github.com/jaegertracing/jaeger/blob/v2.18.0/internal/storage/v2/clickhouse/sql/create_attribute_metadata_table.sql) 表，由 spans 表上的物化视图填充。这让 reader 在查询时能查到过滤 key，并且只查询那些确实被观测到过的类型与层级对应的列。

下图是这条查询路径的展开：一次属性过滤如何借助元数据表收敛到少数几列：

{{< figure src="/images/posts/cncf/1515-building-jaegers-clickhouse-backend-8-6x-compression-on-10-million-spans/02-attribute-lookup.svg"
    caption="属性查找路径：查询里的 http.status_code=200 先经 attribute_metadata 物化视图解析出「它是 Int64、出现在 span 与 resource 层级」，reader 于是只扫描 int_attributes 的对应列，而不是在五层四类型的所有列上盲扫。" >}}

### 规模化的 span 吞吐

我们在单节点部署上，用跨 100 万条 trace 的 1000 万个 span 对 ClickHouse 后端做了基准测试。基准测量了摄入吞吐、压缩、trace 检索和过滤搜索延迟。

后端在摄入期间持续超过 **50k spans/sec**，在 spans 表上实现 **8.6× 压缩比**，把近 **6 GiB** 的 span 数据在磁盘上压到约 **722 MiB**。trace 检索平均约 **100 ms**，而大多数搜索查询保持在 **50 ms** 以内。更复杂的过滤查询约 **140 ms** 完成。

> 「后端在摄入期间持续超过 50k spans/sec，在 spans 表上实现 8.6× 压缩比，把近 6 GiB 的 span 数据在磁盘上压到约 722 MiB。」

这些数字令人鼓舞，但应该放在基准环境和数据集的语境里读。完整的方法论、配置与查询细节都在[基准报告](https://github.com/jaegertracing/jaeger/blob/main/internal/storage/v2/clickhouse/BENCHMARKING.md)里。

### 开始使用

从 Jaeger v2.18.0 起，ClickHouse 支持以 alpha 形态作为存储后端提供。你需要一个运行中的 ClickHouse 实例，以及 ClickHouse 后端的 Jaeger v2 配置。完整步骤见[安装指南](https://www.jaegertracing.io/docs/2.18/storage/clickhouse/)。

作为 Jaeger 维护者，是我职业生涯到目前为止最有回报的经历之一。如果你想聊这项工作、想贡献、或者要报问题，请在 [GitHub](https://github.com/jaegertracing/jaeger/issues) 上开一个 issue，或者在 CNCF #jaeger Slack 频道找我们。

---

## 总结

**1. 8.6× 压缩不是调参调出来的，是列式布局的必然结果。**服务名、操作名、状态码这些高重复字段在列存里连续排列，压缩算法才有东西可压；换成行存，同样的数据几乎压不动。选存储类型时，先看数据的重复结构，再看功能列表。

**2. 主键在 ClickHouse 里定的是物理顺序，不是唯一性。**这一点决定了主键选择的本质：你在选「哪些查询走索引、哪些查询全扫」，而不是在选「哪些数据合法、哪些数据重复」。理解这一点，schema 讨论才不会跑偏。

**3. 好的架构决策往往是被「不对称」推出来的。**按 trace_id 排序是 27 ms vs 880 ms，换序是 100 ms vs 140 ms——两侧代价量级完全不同。如果只看「trace 检索变慢了 4 倍」就否决，就会错过整体上更优的解。

**4. 补弱侧要用便宜的机制。**bloom_filter skip index 让引擎在读取前就排除 granule，物化视图把时间边界预先算好。两者都不改变写入语义、都不需要额外组件，却把被牺牲的那一侧拉回可交互范围。这比「两个都排序」或「上双表」务实得多。

**5. 属性的复杂度在层级，不在类型。**同一个逻辑 key 可能出现在 resource、scope、span、event、link 五层中的任意一层，可能是五种类型中的任意一种。`attribute_metadata` 表的作用就是把这层不确定性在查询前解析掉，避免盲目扫描所有列。

**6. 纯属性查询永远比组合查询贵，这是设计使然而非缺陷。**索引围绕 `service`、`operation`、`time` 建，所以最佳实践是把属性过滤挂在这三个字段上。文档里那句「始终组合使用」不是风格建议，而是性能上的硬约束。

一句话概括：**ClickHouse 给 Jaeger 带来的不只是更快的查询和更小的磁盘占用，而是一种「把取舍量化、再用便宜机制补弱侧」的 schema 设计方法。**
