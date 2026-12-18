# 基于 SQL 的可观测性这一年：JSON 类型、OTel 生态与 Prometheus 存储引擎

> 原文标题：The evolution of SQL-based observability
> 原文链接：https://clickhouse.com/blog/evolution-of-sql-based-observability-with-clickhouse
> 发布日期：2024-11-11
> 原文作者：Dale McDiarmid and Ryadh Dahimene

---

## 核心要点

- 相比一年前的[《基于 SQL 的可观测性现状》](https://clickhouse.com/blog/the-state-of-sql-based-observability)，2024 年 ClickHouse 补齐了三块短板：**新的 `JSON` 类型**、**OTel exporter 的 logs/traces 支持进入 beta**、**24.8 引入实验性的 `TimeSeries` 表引擎**。
- `JSON` 类型把每个唯一 JSON 路径 + 类型对拆成独立子列，配合 offsets 保持子列稠密，既避免了类型统一带来的精度损失，也让单路径查询不必扫描整个 Map；超过 `max_dynamic_paths` 的路径会落到共享数据列，而不会丢数据。
- 旧的 `Map(String, String)` 方案有四个硬伤：类型精度丢失、单列线性扫描、可用 key 无法枚举、不支持嵌套；新 `JSON` 类型逐条解决了它们。
- `TimeSeries` 引擎通过 Prometheus 的 remote-write / remote-read 协议把 ClickHouse 当作指标存储后端，`CREATE TABLE ... ENGINE=TimeSeries` 会自动生成 `metrics`、`tags`、`data` 三张目标表；但当前 remote-read 仍需在查询时做 join，且 Prometheus 不做聚合下推，属于高度实验性能力。
- Exabeam 式的规模化经验可以复用到 OTel 接入：主键要按过滤模式排列，物化视图承担「转换 / 另一套排序键 / 过滤子集 / 预聚合」四种职责，把开销从查询挪到写入。
- 官方明确否定把 ClickHouse 做成搜索引擎：倒排索引只作为加速 `LIKE` 与 token 匹配的二级索引，不做相关性统计。

## 导读

一年前 ClickHouse 提出「可观测性只是一个数据问题」，并用 SQL + OLAP 来回答它；这一年里真正改变判断的，是几个具体能力的落地。本文先回顾当年那套判断与适用性清单，再逐一交代 `JSON` 类型为什么必须重写、它如何用「一路径一类型一子列」的布局解决类型漂移，随后讲到 OpenTelemetry exporter 与 Grafana 插件 4.x 的成熟、部署 OTel + ClickHouse 组合时反复被验证的四条经验，最后给出 Prometheus 指标存储这个尚未攻下的堡垒的现状。读完你能判断自己该不该选这条路，也能拿到 schema 设计与性能调优上最省事的几个抓手。

## 引言

差不多一年前，我们写过一篇关于[基于 SQL 的可观测性现状](https://clickhouse.com/blog/the-state-of-sql-based-observability)的文章，探讨了 SQL 与可观测性这两个成熟范式各自的背景。我们解释了它们如何相撞、又如何在可观测性领域共同创造出新的机会，同时试图回答一个问题：「基于 SQL 的可观测性什么时候适用于我的场景？」那篇博客获得了相当多的关注，在向新用户解释 ClickHouse 以及它在可观测性领域的定位时一直很有用。

尽管那篇原文的总体论点今天依然成立，但一年在 ClickHouse 的开发节奏里是很长的时间！除了多项我们相信会进一步把 ClickHouse 推向「可观测性数据事实标准数据库」位置的新特性之外，ClickHouse 周边的生态也成熟了，让新用户更容易上手。

本文中，我们会逐一探讨其中一些新特性，并顺带展示一些实验性工作——我们希望它们能成为 ClickHouse 在可观测性里相对冷清的那根支柱，也就是 metrics（指标）上发挥作用的基础。

## 2023 年时基于 SQL 的可观测性处于什么状态

原文提出：可观测性不过是另一类数据问题，而 SQL 与 [OLAP 系统](https://clickhouse.com/engineering-resources/oltp-vs-olap)（例如 ClickHouse）非常擅长处理这类问题。我们回顾了集中式日志的历史，以及 Splunk 和 ELK 这样的方案是如何从 syslog 时代与 NoSQL 时代中浮现出来的。尽管后者被广泛接受，SQL 独有的优势仍然维持着它的相关性——即便在 NoSQL 热潮之中，它依然是[结构化数据管理领域采用率第三高的语言](https://survey.stackoverflow.co/2023/#most-popular-technologies-language-prof)。

把可观测性重新理解为数据问题之后，我们就能把 OLAP 原则和 SQL 应用到存储层，从而不必采用[激进的日志采样](https://clickhouse.com/resources/engineering/managing-petabyte-scale-logs-without-sampling)这类最终会损害可见性的降本手段。这个思路带来几项关键收益：高效压缩降低存储需求、加速数据写入与检索、以及借助对象存储实现近乎无限的存储容量。SQL 基于可观测性的通用性还被互操作性放大——以 ClickHouse 为例，它支持非常多的数据格式和集成引擎，很容易被纳入各类可观测性管道。SQL 庞大的函数库提供了无可比拟的分析表达力，这些特性合起来[降低了可观测性数据的总拥有成本（TCO）](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)。

![img08_9763861f2e](https://clickhouse.com/uploads/img08_9763861f2e.png)

这场转变的一个重要推手是 OpenTelemetry，它把跨平台的数据采集标准化，让数据采集从差异化优势变成了通用 commodity（商品）。一年之后我们可以有把握地说，[OTel](https://clickhouse.com/engineering-resources/opentelemetry-otel) 在「采集器之战」中已经胜券在握。

这种全行业的采纳[降低了厂商锁定](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)，也让可观测性数据更容易与基于 SQL 的存储方案集成。

![img09_4566662115](https://clickhouse.com/uploads/img09_4566662115.png)

我们的结论是：由此形成的基于 SQL 的可观测性技术栈很简单且不带强观点，给用户留出大量空间去个性化、适配并集成进既有的 IT 环境。

正因如此，也为了让用户真正成功，我们给了一份简单清单，帮用户判断基于 SQL 的可观测性是否适合自己。具体来说：

如果你符合下面这些情况，基于 SQL 的可观测性就是为你准备的：

- 你或你的团队熟悉 SQL（或者愿意学）。
- 你倾向遵循 OpenTelemetry 这类开放标准，以避免锁定并获得可扩展性。
- 你愿意运营一套从采集到存储再到可视化都由开源创新驱动的生态。
- 你预计自己的可观测性数据会增长到中等或较大规模（甚至极大）。
- 你想掌控 TCO（总拥有成本），[摆脱](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)传统按席位收费平台常见的成本上涨。
- 你无法接受、或不愿意为了控制成本而把可观测性数据的保留期压得很短。

如果你符合下面这些情况，基于 SQL 的可观测性可能不适合你：

- 学习（或者让 AI 生成！）SQL 对你或你的团队没有吸引力。
- 你在找一个打包好、端到端的可观测性体验。
- 你的可观测性数据量太小，用什么都差别不大（例如小于 150 GiB），并且预计不会增长。
- 你的场景以指标为主、需要 PromQL。这种情况下你仍然可以用 ClickHouse 存日志与链路，用 Prometheus 存指标，并在展示层用 Grafana 统一起来。
- 你更愿意等生态再成熟一些、等基于 SQL 的可观测性更开箱即用。

**问题在于：到了 2024 年岁末，考虑到 ClickHouse 的这些进展，上面这些判断改变了吗？**

## JSON 支持！可观测性的游戏规则改变者？

在讨论 JSON 支持的最新进展之前，有必要先说清楚三件事：我们说的「JSON 支持」指什么、它为什么对可观测性重要、以及用户目前遇到的挑战是什么。

### 我们说的「JSON 支持」指什么？

ClickHouse 长期以来都把 JSON 同时支持为输入和输出格式，这为它早期被集成进可观测性工具铺平了道路。JSON 数据可以通过 ClickHouse 的原生接口和 HTTP 接口发送，并有[多种输出格式满足特定需求](https://clickhouse.com/docs/en/interfaces/formats)。这种灵活性让它很容易与 OpenTelemetry、Grafana 这类工具集成，实现顺畅的数据写入与可视化。此外，它还让用户能够[轻松构建自定义界面](https://clickhouse.com/blog/building-single-page-applications-with-clickhouse-and-http)，使 ClickHouse 可以适配多种可观测性场景。

![Blog_SQLObservabilityDiagrams_202411_V1.0-01.png](https://clickhouse.com/uploads/Blog_SQL_Observability_Diagrams_202411_V1_0_01_ae31271ea9.png)

然而，「JSON 集成」与[「完整支持 JSON 作为一种列类型」](https://clickhouse.com/engineering-resources/json-database)是两回事——后者在可观测性里正变得越来越重要。所谓完整支持，指的是能把某一列声明为 JSON，从而存储嵌套的动态结构，并且同一路径上的值可能具有（事先未知、甚至互不兼容的）不同类型。

![Blog_SQLObservabilityDiagrams_202411_V1.0-02.png](https://clickhouse.com/uploads/Blog_SQL_Observability_Diagrams_202411_V1_0_02_e85e272b8e.png)

### JSON 支持为什么重要？

部署可观测性方案的用户需要一种能力：只管「把事件发过来」，不必操心 schema 的精修与优化。即便有时间精心定义 schema，集中式可观测性系统通常也要聚合来自多种来源的数据，而每个来源的数据结构都是独特的、还在演进。这些数据可能来自不同应用、不同团队，甚至完全不同的组织——在 SaaS 场景里尤其如此。在这种情形下，为所有数据设计一套统一的命名约定或 schema 极其困难。

结构化日志、OpenTelemetry 的 schema 标准与[语义约定](https://opentelemetry.io/docs/concepts/semantic-conventions/)能缓解这个问题，但用户仍然需要捕获任意标签和字段。这些字段在数量、类型和嵌套层级上会因来源不同而差异巨大。为此，专门留一列来放「非结构化 JSON」数据非常有价值，它能灵活存储 Kubernetes label、应用自定义元数据这类动态属性。

理想情况下，ClickHouse 应当支持 `JSON` 列类型，让用户直接发送半结构化数据。这样就能提供与传统数据类型同等的能力、压缩率和性能，同时减少 schema 管理与定义的工作量。

### 现有做法的挑战

目前，ClickHouse 的 OTel exporter 为 logs、traces、metrics 提供了默认 schema。正如下面的 logs schema 所示，它们主要依赖 `DateTime`、`String` 这类传统类型（再加上 [LowCardinality 与 codec](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 之类的优化）：

```sql
CREATE TABLE otel.otel_log (
	Timestamp DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	TimestampTime DateTime DEFAULT toDateTime(Timestamp),
	TraceId String CODEC(ZSTD(1)),
	SpanId String CODEC(ZSTD(1)),
	TraceFlags UInt8,
	SeverityText LowCardinality(String) CODEC(ZSTD(1)),
	SeverityNumber UInt8,
	ServiceName LowCardinality(String) CODEC(ZSTD(1)),
	Body String CODEC(ZSTD(1)),
	ResourceSchemaUrl LowCardinality(String) CODEC(ZSTD(1)),
	ResourceAttributes Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	ScopeSchemaUrl LowCardinality(String) CODEC(ZSTD(1)),
	ScopeName String CODEC(ZSTD(1)),
	ScopeVersion LowCardinality(String) CODEC(ZSTD(1)),
	ScopeAttributes Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	LogAttributes Map(LowCardinality(String), String) CODEC(ZSTD(1)),
       --indexes omitted
) ENGINE = MergeTree
PARTITION BY toDate(TimestampTime)
PRIMARY KEY (ServiceName, TimestampTime)
ORDER BY (ServiceName, TimestampTime, Timestamp)
```

但请注意 `LogAttributes`、`ResourceAttributes` 和 `ScopeAttributes` 这三列用了 `Map` 类型。它们在 OpenTelemetry 里分别捕获不同层级的元数据：`LogAttributes` 保存单条日志事件特有的细节，`ResourceAttributes` 保存产生数据的来源信息，`ScopeAttributes` 保存应用代码或埋点所在上下文的元信息。三者合起来为过滤与分组提供了关键上下文。重要的是，它们完全取决于使用场景，会随来源和应用大幅变化，还可能随时间改变。

`Map` 类型确实让用户能通过动态添加 key 来存这些字段，但它有几个明显的劣势：

- **类型精度丢失** —— 这种表示中字段名和值都以 `String` 保存，因为 `Map` 的值只支持单一类型（现在可以用 [Variant](https://clickhouse.com/docs/en/sql-reference/data-types/variant) 作为 `Map` 的值）。这里把 `String` 当作「统一」类型使用。这意味着对数值做稍复杂的比较都需要在查询时 cast。这既啰嗦又低效，会影响查询延迟与内存开销。
- **单列实现、线性复杂度** —— 所有嵌套 JSON 路径都存放在单个列值里。当访问 `Map` 中某个已知 key 时，ClickHouse 必须[加载 `Map` 里的所有值并线性扫描](https://clickhouse.com/docs/knowledgebase/improve-map-performance)。这带来显著的 IO 开销，而当你只读一个路径时这部分开销基本是白费的，使得在 key 数量很多的 `Map` 上查询效率低下、比用户预期的更慢。为缓解这个问题，用户会在[写入时用物化列](https://clickhouse.com/docs/en/observability/schema-design#materialized-columns)从 `Map` 中把值抽出来。
- **可用 key 不可枚举** —— 由于 JSON 路径被存成 map 的 key，用户不发起查询就无法知道有哪些可用路径。虽然[理论上可行，但那需要一次昂贵的线性扫描](https://clickhouse.com/docs/en/observability/schema-design#using-maps)才能枚举出所有可用 key。用物化视图在写入时算出这个集合可以解决，但会增加额外复杂度，还需要 UI 工具把这个输出接进去才能真正提供有用的查询提示功能。
- **不支持嵌套结构** —— 用 `String` 作为 `Map` 的值类型把它限制在一层。ClickHouse 里的 `Tuple` 和 [Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested) 等类型是支持嵌套结构的，但要求在接受数据之前就指定好结构。

新的 `JSON` 类型解决了上述全部挑战，它提供了一种高效支持动态嵌套结构的手段，同时保留静态类型列所具有的精度与性能。

![两种 JSON 布局的对照：Map 把所有路径塞进一个列值、值统一成字符串，所以取值要扫全表且丢类型；JSON 类型为每个「路径 + 类型」组合单独开子列，读哪条路径就只解哪条。](/images/posts/clickhouse/blog-0466-evolution-of-sql-based-observability-with-clickhouse/01-layout.svg)

> 💡 **译注**：`Map` 慢在「物理布局」而不是「算法」——它在磁盘上就是一组 key 数组 + 一组 value 数组，要取某一个 key 必须把整段 key/value 都解出来再逐个比对，无法像独立列那样只读目标子列。这也是为什么「把每个路径拆成独立子列」这件事对列式数据库如此关键：它把一次线性扫描换成了按路径的定向读取，路径越多收益越大。

### 高效的 JSON 支持

我们最初那篇博客发布时，ClickHouse 的 JSON 支持还处在婴儿期。这个特性以实验形态存在了一段时间，但有明显的问题。其中大部分来自它既无法高效处理大量 JSON 路径，又试图通过动态统一类型来处理同一路径上的不同类型。回头看这是个根本性的设计缺陷，迫使我们把这个特性推倒重写。[在 24.8 中我们宣布](https://clickhouse.com/blog/clickhouse-release-24-08)重写已基本完成，正走向 beta，并且我们有很高把握认为它的实现已经达到了理论上的最优。

[正如近期一篇博客详细说明的](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)，ClickHouse 里[这套新的 JSON 实现](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)是专门为应对列式数据库中处理 JSON 的独特挑战而构建的，同时避开了类型统一或类型强制的陷阱——那些做法会扭曲数据或让查询更困难。

许多[其他数据存储](https://www.elastic.co/guide/en/elasticsearch/reference/current/dynamic-mapping.html)通过「从首次遇到该路径的事件推断类型」来应对这些挑战——这也是我们最初的 JSON 实现采用的做法。后续事件若在同一路径上出现不同类型，要么被强制转换，要么被拒绝。这对可观测性并不理想，因为很难保证事件始终干净一致。结果要么是查询性能差，要么是给用户暴露的算子集合变少——除非在查询时做 cast。

如下图所示，ClickHouse 以真正的列式格式存储每个唯一 JSON 路径的值，甚至支持同一路径存在不同类型的场景。做法是为每一个「唯一路径 + 类型」的组合创建一个独立子列。

![json_column_per_type.png](https://clickhouse.com/uploads/json_column_per_type_ec55df6761.png)

例如，当两个 JSON 路径以不同类型插入时，ClickHouse 会把每种具体类型的值[存进不同的子列](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#storage-extension-for-dynamically-changing-data)。这些子列可以被独立访问，从而把不必要的 IO 降到最低。注意：查询一个含多种类型的列时，它的值仍然以单列式的响应返回。

此外，通过[利用 offsets](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#dense-data-storage)，ClickHouse 保证这些子列保持稠密，不会为不存在的 JSON 路径写入默认值。这最大化了压缩率并进一步减少 IO。

![json_offsets_column.png](https://clickhouse.com/uploads/json_overflow_column_8c25f051d9.png)

把每个唯一 JSON 路径捕获为独立子列，还让 ClickHouse 能高效地给出可用路径列表，使 UI 可以实现自动补全之类的功能。

更进一步，这个类型不会因为唯一 JSON 路径数量增多而出现「子列爆炸」问题。注意这并不会阻止这些路径被存储；只是在超过限额后，新路径会被放进一个共享数据列（并带有加速查询的统计信息）。

![json_overflow.png](https://cms.clickhouse-dev.com:1337/uploads/json_overflow_669080ab2f.png)

有了这个增强的 JSON 数据类型，用户可以在复杂的嵌套 JSON 结构上获得可扩展的高性能分析——ClickHouse 的 JSON 支持因此与系统中的任何传统数据类型一样高效、一样快。

对这个新列类型的实现细节感兴趣的用户，我们推荐阅读[这篇详细的博客](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

### 面向 OTel 的 JSON

我们预计这个特性会体现在 ClickHouse 的 OpenTelemetry schema 中。例如看下面这份 logs schema，它把非结构化列换成了 `JSON` 类型（省略了 `JSON` 类型的配置项）：

```sql
CREATE TABLE otel_log (
	Timestamp DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	TimestampTime DateTime DEFAULT toDateTime(Timestamp),
	TraceId String CODEC(ZSTD(1)),
	SpanId String CODEC(ZSTD(1)),
	TraceFlags UInt8,
	SeverityText LowCardinality(String) CODEC(ZSTD(1)),
	SeverityNumber UInt8,
	ServiceName LowCardinality(String) CODEC(ZSTD(1)),
	Body String CODEC(ZSTD(1)),
	ResourceSchemaUrl LowCardinality(String) CODEC(ZSTD(1)),
	ResourceAttributes JSON,
	ScopeSchemaUrl LowCardinality(String) CODEC(ZSTD(1)),
	ScopeName String CODEC(ZSTD(1)),
	ScopeVersion LowCardinality(String) CODEC(ZSTD(1)),
	ScopeAttributes JSON,
	LogAttributes JSON,
       --indexes omitted
) ENGINE = MergeTree
PARTITION BY toDate(TimestampTime)
PRIMARY KEY (ServiceName, TimestampTime)
ORDER BY (ServiceName, TimestampTime, Timestamp)
```

这意味着用户可以在上述 OTel 列里发送任意数据，并确信它们会被高效存储、方便查询。

> **Note**
> 我们仍然建议遵循更广泛的 OTel schema，把列放在根层级，而不是只用单个 JSON 列！这些更明确的列能享受 ClickHouse 更多特性，比如支持 codec 和二级索引。因此把常用查询列抽取到根层级仍然可能是有意义的。

### 示例

考虑一个结构化日志数据集。

```json
{"remote_addr":"40.77.167.129","remote_user":"-","run_time":0,"time_local":"2019-01-22 00:26:17.000","request_type":"GET","request_path":"\/image\/14925\/productModel\/100x100","request_protocol":"HTTP\/1.1","status":"500","size":1696.22,"referer":"-","user_agent":"Mozilla\/5.0 (compatible; bingbot\/2.0; +http:\/\/www.bing.com\/bingbot.htm)","response_time":23.2}
{"remote_addr":"91.99.72.15","remote_user":"-","run_time":"0","time_local":"2019-01-22 00:26:17.000","request_type":"GET","request_path":"\/product\/31893\/62100\/----PR257AT","request_protocol":"HTTP\/1.1","status":200,"size":"41483","referer":"-","user_agent":"Mozilla\/5.0 (Windows NT 6.2; Win64; x64; rv:16.0)Gecko\/16.0 Firefox\/16.0","response_time":""}
```

数据整体结构良好，但列的类型存在差异——`status`、`response_time`、`size`、`run_time` 既有数值也有 `String`。用[一份 OTel collector 配置](https://www.otelbin.io/#config=receivers%3A*N_filelog%3A*N___include%3A*N_____-_%2Fopt%2Fdata%2Flogs%2Faccess-structured.log*N___start*_at%3A_beginning*N___operators%3A*N_____-_type%3A_json*_parser*N_______timestamp%3A*N_________parse*_from%3A_attributes.time*_local*N_________layout%3A_*%22*.Y-*.m-*.d_*.H%3A*.M%3A*.S*%22*N*N*Nprocessors%3A*N__batch%3A*N____timeout%3A_5s*N____send*_batch*_size%3A_1*N*N*Nexporters%3A*N_logging%3A*N___loglevel%3A_debug*N*N*Nservice%3A*N_pipelines%3A*N___logs%3A*N_____receivers%3A_%5Bfilelog%5D*N_____processors%3A_%5Bbatch%5D*N_____exporters%3A_%5Blogging%5D%7E)从这个文件写入，会得到如下结果：

```sql
SELECT
	Timestamp,
	LogAttributes
FROM otel_logs
FORMAT Vertical

Row 1:
──────
Timestamp: 	2019-01-22 00:26:17.000000000
LogAttributes: {'response_time':'23.2','remote_addr':'40.77.167.129','remote_user':'-','request_path':'/image/14925/productModel/100x100','size':'1696.22','request_type':'GET','run_time':'0','referer':'-','user_agent':'Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)','time_local':'2019-01-22 00:26:17.000','request_protocol':'HTTP/1.1','status':'500','log.file.name':'simple.log'}

Row 2:
──────
Timestamp: 	2019-01-22 00:26:17.000000000
LogAttributes: {'request_protocol':'HTTP/1.1','status':'200','user_agent':'Mozilla/5.0 (Windows NT 6.2; Win64; x64; rv:16.0)Gecko/16.0 Firefox/16.0','size':'41483','run_time':'0','remote_addr':'91.99.72.15','request_type':'GET','referer':'-','log.file.name':'simple.log','remote_user':'-','time_local':'2019-01-22 00:26:17.000','response_time':'','request_path':'/product/31893/62100/----PR257AT'}

2 rows in set. Elapsed: 0.003 sec.
```

OTel collector 把我们的列放进了 `LogAttributes`，导致所有列值都被映射成 `String`。结果即便是简单查询，语法也变得复杂，例如：

```sql
SELECT LogAttributes['status'] AS status,
	max(if((LogAttributes['response_time']) != '',
	  LogAttributes['response_time']::Float32, 0)) AS max
FROM otel_logs
GROUP BY status

┌─status─┬──max─┐
│ 500	│ 23.2 │
│ 200	│	0 │
└────────┴──────┘

2 rows in set. Elapsed: 0.016 sec.
```

如果[同样的数据改用 OTel schema 写入](https://pastila.nl/?01f88fd7/553c960d083e0afc2080bf337a3ca1d0#Qg05Ld/o86RiWUI8y2j/+w==)、`LogAttributes` 列使用 `JSON` 类型，可以看到类型被保留了下来。

```sql
SELECT
	Timestamp,
	LogAttributes
FROM otel_logs
FORMAT Vertical
SETTINGS output_format_json_quote_64bit_integers = 0

Row 1:
──────
Timestamp: 	2019-01-22 00:26:17.000000000
LogAttributes: {"referer":"-","remote_addr":"91.99.72.15","remote_user":"-","request_path":"\/product\/31893\/62100\/----PR257AT","request_protocol":"HTTP\/1.1","request_type":"GET","response_time":"","run_time":"0","size":"41483","status":200,"time_local":"2019-01-22 00:26:17.000000000","user_agent":"Mozilla\/5.0 (Windows NT 6.2; Win64; x64; rv:16.0)Gecko\/16.0 Firefox\/16.0"}

Row 2:
──────
Timestamp: 	2019-01-22 00:26:17.000000000
LogAttributes: {"referer":"-","remote_addr":"40.77.167.129","remote_user":"-","request_path":"\/image\/14925\/productModel\/100x100","request_protocol":"HTTP\/1.1","request_type":"GET","response_time":23.2,"run_time":0,"size":1696.22,"status":"500","time_local":"2019-01-22 00:26:17.000000000","user_agent":"Mozilla\/5.0 (compatible; bingbot\/2.0; +http:\/\/www.bing.com\/bingbot.htm)"}

2 rows in set. Elapsed: 0.012 sec.
```

> **Note**
> 默认情况下，64 位整数在输出时会被加引号（为了兼容 JavaScript）。这里为了演示用设置 `output_format_json_quote_64bit_integers=0` 关掉了这个行为。

之前那个查询现在变得更自然，也尊重了数据的类型差异：

```sql
SELECT LogAttributes.status as status, max(LogAttributes.response_time.:Float64) as max FROM otel_logs GROUP BY status

┌─status─┬──max─┐
│ 200	│ ᴺᵁᴸᴸ │
│ 500	│ 23.2 │
└────────┴──────┘

2 rows in set. Elapsed: 0.006 sec.
```

除了显式访问 `response_time` 列的 `Float64` 变体之外，结果还有一处细微差别：空值被当作 `NULL` 而不是 `0`。最后，我们可以用 `distinctJSONPathsAndTypes` 函数看到这一列存在多种类型：

```sql
SELECT distinctJSONPathsAndTypes(LogAttributes)
FROM otel_logs
FORMAT Vertical

Row 1:
──────
distinctJSONPathsAndTypes(LogAttributes): {'referer':['String'],'remote_addr':['String'],'remote_user':['String'],'request_path':['String'],'request_protocol':['String'],'request_type':['String'],'response_time':['Float64','String'],'run_time':['Int64','String'],'size':['Float64','String'],'status':['Int64','String'],'time_local':['DateTime64(9)'],'user_agent':['String']}

1 row in set. Elapsed: 0.008 sec.
```

## 可观测性生态日益成熟

ClickHouse 内核里 JSON 特性的开发会简化接入并加速查询，但我们同时也在持续投入更广阔的可观测性生态。投入集中在两件事上：OpenTelemetry Collector 中对 ClickHouse 的支持，以及 [ClickHouse 的 Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)的增强。

### OpenTelemetry

在 OpenTelemetry 侧，我们[重点解决了为 ClickHouse 设计开源 schema 的挑战](https://clickhouse.com/blog/clickhouse-and-open-telemtry)——要在通用性与性能之间取得平衡。可观测性数据在结构和用途上差异巨大，而为 ClickHouse 优化 schema 必须结合具体场景。我们投入精力为 OpenTelemetry Collector 提供了默认 schema，它们按「一套适配大多数」的思路优化，便于快速起步。

更值得强调的是，这些 schema 的定位是起点，而不是生产级实现。有特殊需求的用户（比如要按特定 service 或 Kubernetes pod 名过滤）应当为自己的性能目标定制 schema。为支持这种灵活性，exporter 允许用户创建符合自身数据需求的自定义表，而无需修改 exporter 代码。此外，可以用物化视图改造默认 schema 以支持自定义属性，得到更贴合特定查询模式的表结构。

随着对「起步」schema 的信心增强，**ClickHouse 面向日志与链路的 exporter 现已进入 beta。**这一成熟度水平已经与 Elasticsearch、Datadog 等其他 exporter 对齐。

### Grafana

自 2022 年 5 月 ClickHouse 的 Grafana 插件首次发布以来，两个平台都成熟了许多。在[今年早些时候的一篇博客](https://staging.clickhouse.com/blog/clickhouse-grafana-plugin-4-0)里，我们承认了在可观测性中使用 SQL 对新用户的门槛。作为回应，4.x 版本引入了新的查询构建器体验，把日志与链路当作一等公民。这个重新设计的界面减少了手写 SQL 的需要，让基于 SQL 的可观测性对 SRE 和工程师更友好。

![traces_to_logs_f56012eeed](https://clickhouse.com/uploads/traces_to_logs_f56012eeed.gif)

此外，4.0 版本强调对 OpenTelemetry 的支持，允许用户指定符合 OTel 标准的日志与链路配置。有了这种转变，新插件为 OTel 采纳者提供了更顺畅、更直观的体验。

![logs_config_94ddef3f4a](https://clickhouse.com/uploads/logs_config_94ddef3f4a.png)

自 4.0 发布以来，工作重点一直是丰富用户体验，最近新增了对 Log Context（日志上下文）的支持。这个特性让用户查看与某一行日志相关的其他日志，从而快速在上下文中排查事件。

它的实现方式是：改写基础日志查询，去掉所有现有过滤条件和 `ORDER BY` 子句；然后施加上下文过滤，用所选日志行在数据源配置中定义的关键列（如 service 名、主机名、容器 ID）上匹配值。同时基于该日志的时间戳加上时间范围过滤，并配上 `ORDER BY` 和 `LIMIT` 控制展示。最终生成两个查询，分别对应上下两个方向，使用户能向上或向下滚动，加载初始行附近的更多日志。

![log_context.png](https://clickhouse.com/uploads/log_context_1c067e63ad.png)

结果是用户可以快速判断一条错误日志的成因，而不必手工删掉现有过滤条件、再去原始日志流里把那条日志找出来。

![show_log_context.png](https://clickhouse.com/uploads/show_log_context_c9020e806f.png)

## 经验教训

在帮助用户部署 OTel + ClickHouse 技术栈的过程中，我们积累了不少有价值的经验。

最重要的一条是：用户应当尽早识别自己的查询访问模式，从而为表选择合理的主键/排序键。ClickHouse 的线性扫描虽快，但在较大的部署里，如果用户期望亚秒级响应，这就变得不现实。通常被过滤的列应当始终[位于主键中，并按与下钻行为一致的方式合理排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)——也就是说，最常见、最先被过滤的列要放在最前面。这与我们此前为用户打造更好的起步 schema 的努力方向一致。

此外，物化视图对于达成性能预期、以及把 OTel 数据改造成符合用户访问模式的形式，已经被证明是不可或缺的。我们越来越多地看到用户先把数据写入 `Null` 表引擎，再由物化视图对插入的行执行查询。视图的结果写入目标表，由目标表负责响应用户查询。

![materialized_views.png](https://clickhouse.com/uploads/materialized_views_361c981679.png)

这样做有几个明显好处：

- **转换** —— 允许用户在存储之前修改数据结构。OTel schema 虽然通用，但用户常常需要从非结构化数据（例如 `Body`）里抽出字段，以便高效查询或用于主键。虽然在 OTel collector 里也能做解析字符串、处理 JSON 这类转换，但在 ClickHouse 内做更高效：资源占用更少、速度更快。示例见 schema 设计指南的 [Extracting structure with SQL](https://clickhouse.com/docs/en/observability/schema-design#extracting-structure-with-sql) 一节。

- **另一套排序键** —— 用户的访问模式往往差异太大，无法对齐到单一主键。这时我们会看到用户要么利用[投影（projection）](https://clickhouse.com/docs/en/observability/schema-design#using-projections)，要么用物化视图把数据的子集复制到使用不同排序键的表里。这些独立表随后服务于子团队或工作流已知的特定看板。另一种常见做法是用这些子表作为快速查找表，查出的值再用来过滤主表。示例见 schema 设计指南的 [Using Materialized views (incremental) for fast lookups](https://clickhouse.com/docs/en/observability/schema-design#using-materialized-views-incremental--for-fast-lookups) 一节。

- **过滤子集** —— 物化视图越来越多地被用于过滤子集，并把结果送入用于生成告警的表。这可以把这些查询的成本从查询时挪到写入时。

- **预计算聚合** —— 与过滤类似，在物化视图中预计算聚合（例如按时间的错误计数），可以把计算开销从写入时挪到查询时。示例见 schema 设计指南的 [Using Materialized views (incremental) for aggregations](https://clickhouse.com/docs/en/observability/schema-design#using-materialized-views-incremental-for-aggregations) 一节。

最后，我们发现用户[在利用 ClickHouse 的列别名](https://clickhouse.com/docs/en/observability/schema-design#using-aliases)——在前面提到的 key 很多的 map 列上尤其如此。这简化了用户的查询，也省去了记住可用 key 的负担。虽然我们预计随着 JSON 支持的发展这个问题会变轻，但我们认为别名仍会继续有用。因此，ClickHouse 的 Grafana 插件也[支持别名](https://clickhouse.com/docs/en/integrations/grafana/config#column-aliases)，方便偏好在界面层管理这些别名的用户。

> **Note**
> 我们已把这些经验反映在今年早些时候发布的 [Observability 指南](https://clickhouse.com/docs/en/observability)中。

### 一套方案不能满足所有人，也不是只有 OTel

OpenTelemetry 为遥测数据带来了标准化、灵活、开放的方案；而用一个强大的强[实时分析](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)数据库（如 ClickHouse）来承接，则能高效存储 OTel 范式之外的遥测数据。把不同的数据集集中到同一处，用户就能获得对复杂系统内部状态的整体视角。

一个很好的例子是 ClickHouse 内部的日志场景。我们已经在[另一篇博客 LogHouse 中记录了我们基于 OTel 的日志平台](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)，它管理着超过 43 PB 的数据（截至 2024 年 10 月）。今年早些时候，我们还上线了 LogHouse 的另一个配套系统：SysEx（Systems Tables Exporter 的缩写），这是一个专用 collector，把所有 ClickHouse Cloud 数据库服务的信号集中起来，基础是采集 ClickHouse `system` 库里的 `_log` 表。截至今天（2024 年 11 月），SysEx 管理着接近 100 万亿行数据，帮助我们的团队高效运营 ClickHouse Cloud。

![syslog.png](https://clickhouse.com/uploads/syslog_2ed4260ce1.png)

## 时序引擎——把 ClickHouse 当作 Prometheus 数据的存储引擎

作为采集、存储和分析时序指标的工具箱，Prometheus 在各行各业追踪应用与基础设施性能方面已无处不在。它凭借灵活的数据模型、强大的查询语言（PromQL）以及与 Kubernetes 等现代容器化环境的无缝集成而受到青睐，其拉取模型把依赖降到最低，在可靠性与简洁性上表现出色。尽管被广泛采用并取得成功，它也有公认的局限：[不支持多节点](https://prometheus.io/docs/introduction/overview/)，只能垂直扩展，实现上还非常吃内存。此外，它在大基数（high cardinality）数据上表现糟糕，多租户支持也很有限。

[ClickHouse 24.8 以实验特性引入了 Timeseries 表引擎](https://clickhouse.com/blog/clickhouse-release-24-08)。这个表引擎让 ClickHouse 可以作为 Prometheus 指标的存储层。目标是在直接解决 Prometheus 局限的同时，让用户继续享受 Prometheus 的收益与体验：可扩展的高性能存储、原生多节点支持、内存高效的架构，以及对大基数数据的支持。以 ClickHouse 作为存储后端，用户可以保留熟悉的 Prometheus 界面与功能，同时受益于 ClickHouse 的横向扩展能力、高效数据压缩和查询性能。

这是通过 remote-write 与 remote-read 协议实现的。

![5_24_8blog_d62da0e02b](https://clickhouse.com/uploads/5_24_8blog_d62da0e02b.png)

我们在[近期的发布博客](https://clickhouse.com/blog/clickhouse-release-24-08#timeseries-table-engine)里给出了配置该表引擎的完整示例。它要求[在 ClickHouse 配置文件中指定一个读写端点](https://clickhouse.com/docs/en/interfaces/prometheus#remote-write)，然后在 Prometheus 配置中使用同样的端点。这样就能[创建一张 `Timeseries` 引擎类型的表](https://clickhouse.com/docs/en/engines/table-engines/special/time_series#usage)。

```sql
CREATE TABLE test_time_series ENGINE=TimeSeries
```

这会创建三张目标表，分别负责存储指标、tag/label 和数据点。

```sql
SHOW TABLES LIKE '.inner%'

┌─name───────────────────────────────────────────────────┐
│ .inner_id.data.c23c3075-5e00-498a-b7a0-08fc0c9e32e9	│
│ .inner_id.metrics.c23c3075-5e00-498a-b7a0-08fc0c9e32e9 │
│ .inner_id.tags.c23c3075-5e00-498a-b7a0-08fc0c9e32e9	│
└────────────────────────────────────────────────────────┘

3 rows in set. Elapsed: 0.002 sec.
```

这样做的目的是把 Prometheus 数据规范化，减少（例如 tag 的）重复存储并最大化压缩。然而，当（通过 remote-read 协议）取回某个指标时，这个 [schema 需要在查询时做一次 join](https://clickhouse.com/docs/en/engines/table-engines/special/time_series#target-tables)——通常是在一个生成的标识符上 join。按[发布博客](https://clickhouse.com/blog/clickhouse-release-24-08#timeseries-table-engine)中的说明操作过的用户，可以通过简单的 Prometheus UI 或 Grafana 来可视化指标。

![grafana_timeseries_engine.png](https://clickhouse.com/uploads/grafana_timeseries_engine_f7dfff28e6.png)

*默认情况下 Prometheus 会生成内部指标，方便用户做功能性验证。上图可视化了与 Prometheus 的 Go 进程有关的指标。*

上图绘制的是 `go_memstats_heap_alloc_bytes` 指标，它描述了 Prometheus Go 堆中分配的字节数。这需要[在我们的 data 表与 tags 表之间做 `SEMI LEFT JOIN`](https://pastila.nl/?0037c79c/a973f60423dc6fe2c9f765c3a95f7ccf#3EG9VKX644zqT9SrSW5+Nw==)，并按 `metric_name` 和 tags 字段分组。

借助 Prometheus 到 ClickHouse 的 remote-read 集成，用户可以直接在 Prometheus 里用 PromQL 查询存储在 ClickHouse 中的历史数据。这个集成支持时序查询，让用户在一处同时访问近期与更早的数据。不过当前实现意味着 Prometheus 会把所有原始数据从 ClickHouse 拉过来，在本地完成过滤、聚合和 PromQL 运算。这对小规模或短时间范围的查询没问题，但在更大范围的数据集上查询很快就变得低效。Prometheus 不会把聚合下推，无法充分利用 ClickHouse，因此长时间范围上的复杂查询或大基数查询目前还不理想。

总结一下：时序表引擎为存储和查询 Prometheus 数据提供了基础能力。需要强调这个集成高度实验性，它是未来工作的基础。随着接下来几个月计划中的持续改进，我们希望在 Prometheus 中释放 ClickHouse 更多的性能潜力，为稳健的长期指标存储与分析提供更高效、更可扩展的方案。

## 展望与结语

在 2024 年剩余时间和 2025 年初，我们的可观测性工作将聚焦三大方向：生产可用的 JSON、倒排索引、以及时序表引擎。

把 JSON 推进到生产可用、并让它成为 OTel Collector schema 中的默认选项，仍然是我们的首要任务。这需要在底层 Go 客户端上做大量开发才能高效支持。Grafana 也使用这个客户端，所以这项工作同样让我们能可视化这种列类型。

[ClickHouse 支持倒排索引](https://clickhouse.com/blog/clickhouse-search-with-inverted-indices)已有相当一段时间，但一直是实验形态。虽然我们并不指望用户在所有数据上都用这个特性，但倒排索引对近期数据上的快速文本查询至关重要。它避免了线性扫描，并且[与跳过索引类似](https://clickhouse.com/docs/en/optimize/skipping-indexes)，能帮我们[把需要读取的 granule 数量降到最少](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#the-primary-index-has-one-entry-per-granule)（对稀有词尤其明显）。和 JSON 一样，我们认为这个特性需要显著改进才能生产可用，但预期在新的一年里会看到进展。

> **Note**
> 请注意我们完全没有支持相关性统计、变成搜索引擎的打算！可观测性场景并不需要这些特性，用户通常按时间排序。倒排索引将始终是一种二级索引，纯粹用于加速字符串上的 `LIKE` 与 token 匹配查询。

总结一下：最近的进展是否改变了「ClickHouse 是否适合你的可观测性方案」的判断标准？答案是「是，也不是」。

用户仍然可以沿用本文开头给出的决策流程，只是现在可以更有信心地走完它。最近的进展解决了最后一条标准：「你更愿意等生态再成熟一些、等基于 SQL 的可观测性更开箱即用。」

随着 JSON 支持的加入、OTel 的日益健壮和 Grafana 的易用性提升，我们觉得 ClickHouse 的可观测性故事在管道的两端都被抬高了一级。这些特性虽然没有改变根本性的决策，但确保 ClickHouse 对可观测性负载来说比以往更易用、更易采纳、也更健壮。

## 总结

- **判断标准没变，但最后一条被补上了。** 一年前那份适用性清单今天仍然有效，变化在于「等生态成熟」不再是合理的推迟理由：JSON 类型、OTel exporter beta、Grafana 插件 4.x 都已经可用了。
- **`JSON` 类型解决的是布局问题，而不是解析问题。** 每个「路径 + 类型」组合一个子列、用 offsets 保持稠密、超限路径进共享列，这三点合起来才能同时做到类型不丢失、单路径读取不扫全表、路径数量爆炸时不爆文件描述符。
- **不要因为有了 `JSON` 类型就把所有列都塞进去。** 官方仍然建议把高频过滤列放在根层级——只有根层级的独立列才能用 codec 和二级索引，`JSON` 内部子列享受不到这些。
- **物化视图是 OTel 接入的性能主开关。** 转换、换一套排序键、过滤子集、预聚合这四种用法，本质都是把开销从查询时搬到写入时；配合 `Null` 引擎的表，就是标准的 OTel 落地模式。
- **Prometheus 指标存储仍是实验性能力，且有硬限制。** `TimeSeries` 引擎能写入、能查询，但 remote-read 需要在查询时 join，且 PromQL 的聚合全在 Prometheus 本地执行，长时间范围的大基数查询目前不划算。
- 一句话概括：ClickHouse 在这一年里补的不是新功能清单，而是「让 SQL 派可观测性真正可以交付生产」所缺的那几块地基。
