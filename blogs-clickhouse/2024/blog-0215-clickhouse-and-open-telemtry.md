# ClickHouse 与 OpenTelemetry

> 原文标题：ClickHouse and OpenTelemetry
> 原文链接：https://clickhouse.com/blog/clickhouse-and-open-telemtry
> 发布日期：2024-11-07

---

## 核心要点

- ClickHouse 团队正式支持并参与 OpenTelemetry 的 ClickHouse exporter 开发，该组件在日志与追踪两条链路上都已晋升至 **beta**，这是目前 OTel exporter 生态中的最高稳定级别。
- exporter 提供 logs / traces / metrics 的**默认 schema**，定位是「one size fits most」而不是「one size fits all」——性能取决于你是否按自己的查询模式调整排序键。
- 生产环境应**关闭自动建表**：多个 exporter 进程会竞争建表，甚至可能建出不同版本的表结构。
- ClickHouse 自家日志平台 LogHouse 以 `(PodName, Timestamp)` 作为排序键、对基数低于 10000 的字符串列使用 `LowCardinality(String)`、全列 ZSTD(1)，截至 2024 年 10 月存储了超过 **43 PB** 的 OTel 数据。
- 下一个关键改进是 ClickHouse 的[新 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)，它将简化 logs 与 traces 中 attributes 的存储与检索。

## 导读

这篇文章回答的是：ClickHouse 在 OpenTelemetry 生态里到底扮演什么角色，以及用官方的 ClickHouse exporter 把遥测数据写进来时该注意什么。作者借 exporter 晋升 beta 这个节点，复盘了「默认 schema 为什么不可能通用」——因为每支团队的日志检索方式、保留时长、分区标识都不一样。文中给了 LogHouse 生产环境在用的建表语句，并逐条解释了排序键、`LowCardinality`、ZSTD、Bloom filter 四个选择背后的取舍。读完你会知道默认 schema 能直接用在哪、生产的表该怎么自己建，以及哪些索引其实被滥用了。

---

今年早些时候，ClickHouse 团队决定开始正式支持并参与 OpenTelemetry 的 ClickHouse exporter 的开发。该组件最近在日志与追踪两条链路上都晋升至 [beta](https://github.com/open-telemetry/opentelemetry-collector/blob/main/docs/component-stability.md#beta)（这是目前 OTel exporter 生态中的最高级别）。在这篇文章里，我们想借这个里程碑来介绍 OpenTelemetry 与 ClickHouse 的集成——这也是评估[主流 OpenTelemetry 兼容平台](https://clickhouse.com/engineering-resources/top-opentelemetry-compatible-platforms/)时的一个关键考量。

## 什么是 OpenTelemetry？

[OpenTelemetry](https://clickhouse.com/engineering-resources/opentelemetry-otel)（简称 OTel）是 Cloud Native Computing Foundation（CNCF）旗下的开源框架，用于标准化地采集、处理和导出遥测数据。它围绕可观测性的几大支柱（traces、metrics、logs）组织，提供的是埋点（instrumentation）标准；而数据**如何存储与查询**，才是[最好的开源可观测性方案](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)与传统烟囱式技术栈之间的分水岭。

OTel 还为多种语言提供埋点库，能以极少的代码改动实现数据自动采集。OTel Collector 负责管理这条数据流，充当把遥测数据导出到各种后端平台的网关。通过提供一致的可观测性标准，OTel 帮助团队高效地采集遥测数据，并洞察复杂系统的运行状况。

{{< figure src="/images/posts/clickhouse/blog-0215-clickhouse-and-open-telemtry/01-flow.svg" caption="OTel 到 ClickHouse 的完整链路：SDK 产出遥测，Collector 接收处理后交给 clickhouseexporter，exporter 负责解析属性并批量写入，最终由 SQL 查询。" >}}

## 为什么 OpenTelemetry 重要？

在碎片化且由厂商主导的可观测性领域，OTel 带来了一种标准化、灵活且开放的路径。随着软件应用日益复杂、横跨微服务与云端架构，要弄清系统内部以及系统之间发生了什么变得越来越难。OTel 通过让关键遥测数据得以一致地采集与分析，来应对这一问题。

厂商中立的做法尤其有价值，它让团队得以避开专有平台（例如 [New Relic](https://clickhouse.com/resources/engineering/new-relic-alternatives/)）常见的那种锁定。使用 OTel，组织可以按需在多个可观测性后端之间切换或组合，从而降低成本、提升灵活性。遥测数据的标准化格式则简化了跨系统集成，即使在多云与混合环境中也是如此。

> 💡 **译注**：这里说的「厂商中立」不是一句空话，它的实际含义是**采集层与存储层解耦**。埋点写在 SDK 侧，数据经 OTLP 交给 Collector，再由不同的 exporter 分发到不同后端——换后端只需要改 Collector 配置，不用重埋一遍代码。这也正是 ClickHouse 这类开源存储能被纳入 OTel 生态的前提：协议是公共的，谁都可以写一个 exporter。

## OpenTelemetry + ClickHouse

在之前的一篇[博客](https://clickhouse.com/blog/the-state-of-sql-based-observability)中，我们解释了 ClickHouse 这类工具如何支撑海量可观测性数据，从而成为专有系统的可行开源替代。基于 SQL 的可观测性对那些熟悉 SQL 的团队效果很好，能同时提供成本控制与可扩展性。随着 OTel 这类开源工具持续演进，这条路径对数据量大的组织正变得越来越实用。

基于 SQL 的可观测性技术栈的一个关键组件就是 OpenTelemetry Collector。OTel Collector 从 SDK 或其他来源采集遥测数据，并转发到受支持的后端。它充当接收、处理和导出遥测数据的中心枢纽。OTel Collector 既可以作为单个应用的本地 collector（agent），也可以作为服务多个应用的集中式 collector（gateway）。

Collector 内置了一系列支持不同数据格式的 exporter。exporter 把数据发送到选定的后端或可观测性平台，比如 ClickHouse。开发者可以配置多个 exporter，按需把遥测数据路由到不同目的地。

由于 ClickHouse 自己在用 OpenTelemetry，并且看到许多用户成功采用它，我们决定正式支持 OTel 的 ClickHouse Exporter 并参与该组件的开发。得益于其维护者（[@hanjm](https://www.github.com/hanjm)、[@dmitryax](https://www.github.com/dmitryax)、[@Frapschen](https://www.github.com/Frapschen)）的出色工作与社区贡献，ClickHouse 的 OTel exporter 已经相当成熟，因此对我们而言，重点在于确保它能在大规模场景下支撑关键用例。

## 一套 schema 打天下

schema 问题是我们决定最先处理的问题。这里没有「一套通用方案（one size fits all）」。在为 ClickHouse 设计 exporter 时，这是一个很难接受的现实。和任何大规模数据库一样，你需要清楚自己要写入什么、以及打算怎么读回来。ClickHouse 在**你为自己的用例优化自己的 schema** 时表现最好。

对 OpenTelemetry 数据来说，这一点更加重要。就连 OpenTelemetry 的设计者在编写 SDK 时也遇到了这个问题：如何把如此庞大的语言与工具生态装进一条遥测流水线？每支团队检索日志与追踪的方式各不相同，建表时就必须考虑这一点。数据要保留多久？你的架构更习惯按服务名过滤，还是有别的标识必须用来分区？是否需要按 Kubernetes pod 名过滤的列？不可能兼顾所有人，而我们也不能为了兼顾而牺牲性能与易用性。

**「one size fits most」（适配大多数人）** 是我们能指望的最好结果，ClickHouse exporter 也正如此。它为 logs、traces、metrics 各提供了一套默认 schema。默认 schema 在大多数常见遥测场景下表现不错，但如果你要构建大规模日志方案，我们建议花时间弄清数据在 ClickHouse 中如何存储、如何被访问，并挑一个[合适的主键](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)——就像我们为自己的[内部日志方案](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)所做的那样，该方案存储了超过 43 PB 的 OTel 数据（截至 2024 年 10 月）。

![log_house_43pb.png](https://cms.clickhouse-dev.com:1337/uploads/log_house_43pb_1d229d40b9.png)

*数据来自 [LogHouse](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)，即 ClickHouse Cloud 基于 OTel 的日志平台*

exporter 默认会为你创建所需的表，但这不推荐用于生产负载。如果你想在不改 exporter 代码的前提下替换表结构，直接自己建表即可。配置文件只负责定义数据要发往哪些表名。这要求列名与 exporter 插入的列名一致，且类型与底层数据兼容。

```json
{
  "Timestamp": "2024-06-15 21:48:06.207795400",
  "TraceId": "10c0fcd202c978d6400aaa24f3810514",
  "SpanId": "60e8560ae018fc6e",
  "TraceFlags": 1,
  "SeverityText": "Information",
  "SeverityNumber": 9,
  "ServiceName": "cartservice",
  "Body": "GetCartAsync called with userId={userId}",
  "ResourceAttributes": {
    "container.id": "4ef56d8f15da5f46f3828283af8507ee8dc782e0bd971ae38892a2133a3f3318",
    "docker.cli.cobra.command_path": "docker%20compose",
    "host.arch": "",
    "host.name": "4ef56d8f15da",
    "telemetry.sdk.language": "dotnet",
    "telemetry.sdk.name": "opentelemetry",
    "telemetry.sdk.version": "1.8.0"
  },
  "ScopeName": "cartservice.cartstore.RedisCartStore",
  "ScopeAttributes": {},
  "LogAttributes": {
    "userId": "71155994-7b72-428a-9d51-43962a82ae43"
  }
}
```

*一条 OpenTelemetry 生成的日志事件示例*

如果你需要的 schema 与默认提供的差异很大，可以用 ClickHouse 的[物化视图](https://clickhouse.com/docs/en/observability/schema-design#materialized-views)。默认表结构提供了可用的起点，同时也可以把它看作一份说明——告诉你 exporter 能暴露哪些数据。如果你自己建模，可以选择包含或排除某些列，甚至改变它们的类型。在我们的内部日志场景里，我们借这个机会把与 Kubernetes 相关的列（比如 pod 名）抽了出来，然后把它们放进表的主键，以针对我们自己的查询模式优化性能。

生产部署最好默认关闭建表。如果你有多个 exporter 进程在跑，它们会竞争建表（而且可能建出不同版本的表！）。在这份[用户指南](https://clickhouse.com/docs/en/observability)里，我们列出了把 ClickHouse 用作可观测性存储的最佳实践。

下面是我们为 LogHouse（ClickHouse Cloud 的日志方案）使用的自定义 schema：

```sql
CREATE TABLE otel.server_text_log_0
(
	`Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	`EventDate` Date,
	`EventTime` DateTime,
	`TraceId` String CODEC(ZSTD(1)),
	`SpanId` String CODEC(ZSTD(1)),
	`TraceFlags` UInt32 CODEC(ZSTD(1)),
	`SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
	`SeverityNumber` Int32 CODEC(ZSTD(1)),
	`ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
	`Body` String CODEC(ZSTD(1)),
	`Namespace` LowCardinality(String),
	`Cell` LowCardinality(String),
	`CloudProvider` LowCardinality(String),
	`Region` LowCardinality(String),
	`ContainerName` LowCardinality(String),
	`PodName` LowCardinality(String),
	`query_id` String CODEC(ZSTD(1)),
	`logger_name` LowCardinality(String),
	`source_file` LowCardinality(String),
	`source_line` LowCardinality(String),
	`level` LowCardinality(String),
	`thread_name` LowCardinality(String),
	`thread_id` LowCardinality(String),
	`ResourceSchemaUrl` String CODEC(ZSTD(1)),
	`ScopeSchemaUrl` String CODEC(ZSTD(1)),
	`ScopeName` String CODEC(ZSTD(1)),
	`ScopeVersion` String CODEC(ZSTD(1)),
	`ScopeAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`LogAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_thread_id thread_id TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_thread_name thread_name TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_Namespace Namespace TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_source_file source_file TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_scope_attr_key mapKeys(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_scope_attr_value mapValues(ScopeAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_log_attr_key mapKeys(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_log_attr_value mapValues(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_body Body TYPE tokenbf_v1(32768, 3, 0) GRANULARITY 1
)
ENGINE = SharedMergeTree
PARTITION BY EventDate
ORDER BY (PodName, Timestamp)
TTL EventTime + toIntervalDay(180)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1;
```

*LogHouse（ClickHouse Cloud 的日志方案）所用的 OTel schema*

关于 LogHouse 的 schema，有几点观察：

* 我们使用的排序键是 `(PodName, Timestamp)`。它针对我们的查询访问模式做了优化——用户通常按这些列过滤。使用者应当根据自己的预期工作流来调整。
* 除了基数极高的列之外，所有 String 列我们都用 `LowCardinality(String)` 类型。这个字典编码会为字符串值建立编码表，事实证明它能提升压缩率，进而提升读取性能。我们目前的经验法则是：唯一值数量低于 10000 的字符串列都应用这种编码。
* 所有列的默认压缩编解码器是级别 1 的 ZSTD。这是由我们的数据存放在 S3 这一事实决定的。与 LZ4 等替代方案相比，ZSTD 压缩速度可能更慢，但更好的压缩比与始终如一的快速解压（[波动约 20%](https://engineering.fb.com/2016/08/31/core-data/smaller-and-faster-data-compression-with-zstandard/)）弥补了这一点。用 S3 做存储时，这些是更可取的特性。
* 继承自 [OTel schema](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/c008f8feb719b30d997bd529bb7360372d4a7161/exporter/clickhouseexporter/exporter_logs.go#L144)，我们为所有 map 的键和值都用了 `bloom_filters`。这在 map 的键与值之上提供了一种基于 Bloom filter 数据结构的二级索引。Bloom filter 是一种能以空间高效的方式测试集合成员关系的数据结构，代价是存在很小的误报概率。理论上，这让我们可以快速判断[磁盘上的 granule](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#mark-files-are-used-for-locating-granules) 中是否包含某个特定的 map 键或值。从逻辑上讲，这个过滤器可能对某些 map 键值有意义——某些 map 键值应当与 pod 名、时间戳这些排序键相关，即特定 pod 会有特定属性。但另一些属性对每个 pod 都存在——对于按这些值查询的场景，我们并不指望得到加速，因为一个 granule 中至少有一行满足过滤条件的概率非常高（在这个配置下，由于 `GRANULARITY=1`，一个 block 就是一个 granule）。关于为什么排序键与列/表达式之间需要存在相关性，详见[这里](https://clickhouse.com/docs/en/optimize/skipping-indexes#skip-best-practices)。这条通用规则也被考虑用于 Namespace 等其他列。总体而言，这些 Bloom filter 的应用偏于随意，还需要优化——这是待办事项。0.01 的误报率同样没有经过调优。

## 下一步

ClickHouse exporter 仍有改进空间。我们的目标是让 exporter 始终跟进 ClickHouse server 的最新进展。随着新优化的发现与新的性能基准的测试，我们可以找到改进 logs、traces、metrics 默认 schema 的方法。

对许多可观测性用例都会产生重大影响的关键特性之一，是 ClickHouse 最近对[新 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)的支持，它将简化 logs 与 traces 中 attributes 的存储与检索方式。除了新特性之外，OTel + ClickHouse 的用户经常在仓库中提交反馈，这在过去一年里促成了大量功能改进与缺陷修复。

## 附录：为 OpenTelemetry 做贡献

开源的神奇之处在于社区的协作力量：通过为 OpenTelemetry 做贡献，你可以直接影响并塑造可观测性的未来。无论是改进代码、完善文档，还是提供反馈，每一份贡献都会放大项目的影响力，并惠及全球开发者。本节我们分享一些建议。

![society_oss.png](https://cms.clickhouse-dev.com:1337/uploads/society_oss_4277f26f41.png)

为 OpenTelemetry 做贡献与大多数其他开源项目类似：你不需要成为成员才能贡献。无论是在 issue 里表达看法，还是提交 pull request，所有贡献都欢迎。

作为组件维护者，别人能贡献的最有价值的东西其实也最容易：反馈。了解用户正面临哪些缺陷，或者得知某个功能缺口会改善许多用户的体验，这极其宝贵。虽然我们在内部确实在用 ClickHouse exporter，但我们的用法与别人并不相同，我们从社区有太多可学。

当然，也有既熟悉 OpenTelemetry 又熟悉 ClickHouse 的用户，能够为 exporter 做出巧妙的贡献。我们想强调的一个例子，是最近一项[在把 map 属性插入 ClickHouse 之前先对其排序](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/33634)的工作。在之前的版本中，日志与追踪属性是按接收顺序原样插入的。这并不总能带来最好的压缩率，因为属性可能表达相同的数据、但顺序不同。通过按 key 排序 map 属性，我们得以享受 ClickHouse 出色的压缩能力。这个想法在外部 issue 中被提到过，但一直没有实现。一位社区用户发现了它，并提交了包含其实现的 [pull request](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/35725)。

如果你发现自己频繁地与某个 OpenTelemetry 项目打交道，成为其组织的成员或许是个好主意。社区仓库里有完整的[流程指南](https://github.com/open-telemetry/community/blob/main/guides/contributor/membership.md#member)，但整体思路是：证明你在实践中已经是一名成员。成员申请通过在 GitHub 上创建 issue 并附上你的贡献清单（issues、pull requests 等）来提交。如果现有成员同意，你的成员资格就会获批，随后你可以在组织中承担更大的角色。这不是贡献的必要条件，但它向其他成员和访客表明你正在积极参与 OTel 生态。

---

## 总结

- **exporter 已可用，但默认 schema 只是起点**：logs 与 traces 的 exporter 均已到 beta，「one size fits most」意味着生产环境应当自己建表、自己定排序键。
- **生产环境务必关闭自动建表**：多个 exporter 进程会竞争建表，甚至建出不同版本的表，这是典型的隐蔽故障源。
- **排序键要跟着查询走**：LogHouse 用 `(PodName, Timestamp)`，是因为用户习惯按 pod 名和时间过滤；照抄别人的主键而不看自己的查询模式，等于白调。
- **三件压缩相关的惯例**：基数低于 10000 的字符串列用 `LowCardinality(String)`，全列 ZSTD(1)（尤其是数据在 S3 上时），Bloom filter 只对与排序键有相关性的列才真正有效。
- **下一步看 JSON 类型**：attributes 目前存在 `Map(LowCardinality(String), String)` 里，新 JSON 数据类型会显著简化这类半结构化数据的存储与检索。
- **社区反馈是最高杠杆的贡献**：按 key 排序 map 属性以提升压缩率这个优化，就是用户提 issue、再提 PR 落地的。
