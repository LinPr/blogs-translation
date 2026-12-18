# VictoriaMetrics 在 FOSDEM、Cloud Native Days France 与 CfgMgmtCamp Ghent

> 原文标题：VictoriaMetrics at FOSDEM, Cloud Native Days France, and CfgMgmtCamp Ghent
> 原文链接：https://victoriametrics.com/blog/victoriametrics-fosdem-cloud-native-days-france-cfgmgmtcamp-ghent/
> 发布日期：2026-02-11

---


## 核心要点

- 我的分享把这些决策与 Green Software Foundation 提倡的原则联系起来，并展示了更谨慎的可观测性设计如何在降低数据量的同时提升系统可靠性
- 它不把复杂度推给用户，而是致力于提供快速的全文检索、实时跟踪（live tailing），以及开箱即用的历史数据回填（backfilling）支持
- 正是我们当下在解决的问题的快照：可靠地扩展时序存储、降低可观测性的成本与环境影响、简化日志管理，以及探索新的交互模型（例如 AI 助手）如何改善工程师与数据打交道的方式
- OpenTelemetry 已成为插桩（instrumentation）的标准，但它的效果在很大程度上取决于存储与提供数据的后端
- 文件系统行为、写放大（write amplification）、快照策略、崩溃安全性都不是抽象概念；它们决定了一个系统在负载下是否还能保持可预测

## 导读

上周，VictoriaMetrics 团队的成员（包括我自己）在三个风格迥异但同样重要的社区活动上做了分享：[FOSDEM](https://fosdem.org/2026/)（布鲁塞尔）、[Cloud Native Days France](https://www.cloudnativedays.fr/programme)（巴黎）与 [CfgMgmtCamp](https://cfp.cfgmgmtcamp.org/ghent2026/schedule/)（根特）。每个活动吸引的人群与期待都不同，因此也是观察「开源可观测性今天处于什么位置」以及 [VictoriaMetrics](https://victoriametrics.com/products/) 如何适配真实需求的好窗口。（全文分 5 个小节展开。）

---

我们分享的内容，正是我们当下在解决的问题的快照：可靠地扩展时序存储、降低可观测性的成本与环境影响、简化日志管理，以及探索新的交互模型（例如 AI 助手）如何改善工程师与数据打交道的方式。

## FOSDEM：数据库内部机制与负责任的可观测性

FOSDEM 主要是一个面向开发者的会议，聚焦开源与自由软件。虽然今年没有专门的可观测性 dev room，但在[其他 track](https://fosdem.org/2026/schedule/tracks/)（网络、数据库、能源、eBPF 等）里出现了很多与可观测性从业者高度相关的分享。

其中一场分享聚焦于构建一个能长时间支撑极高写入速率的时序数据库的内部机制。我们的 CTO Aliaksandr Valialkin 介绍了 [VictoriaMetrics](https://github.com/VictoriaMetrics/VictoriaMetrics) —— 一个用 Go 从零编写、针对写密集负载优化的数据库。VictoriaMetrics 的部署常态是每秒写入数百万样本，更大的集群则远超这个量级。

在这个量级上，性能与存储设计不可分割。文件系统行为、写放大（write amplification）、快照策略、崩溃安全性都不是抽象概念；它们决定了一个系统在负载下是否还能保持可预测。

该演讲直接基于生产代码，讲述了 VictoriaMetrics 如何应对这些问题。诸如「不停止写入的前提下创建快照」「断电后保护数据完整性」「write-ahead logging 的取舍」等话题，都放在我们在真实场景中见过的失效模式里讨论。目的不是推销某个具体实现，而是分享那些适用于任何持续写入海量数据的系统的模式。完整录像见[此处](https://fosdem.org/2026/schedule/event/GVR7L8-working_with_filesystem_in_time_series_database/)。

FOSDEM 的第二场分享从一个非常不同的角度切入可观测性：可持续性与碳足迹。

作为 Developer Advocate，我指出问题不在于我们能采集多少数据，而在于我们真正需要多少。可观测性栈常常被设计成「可见性最大化」，但在规模化之后，这经常导致过度写入、过长 retention 与低效查询。这些都会直接转化为更高的能耗。

我指出，可观测性的可持续性首先是一个工程问题。指标 cardinality、聚合、retention 与查询模式上的选择，不仅决定成本与性能，也决定环境影响。我的分享把这些决策与 [Green Software Foundation](https://greensoftware.foundation/) 提倡的原则联系起来，并展示了更谨慎的可观测性设计如何在降低数据量的同时提升系统可靠性。演讲的 demo 演示了这样一个有用的功能：Cardinality Explorer，它能帮助识别昂贵的指标并降低 high cardinality，在 VictoriaMetrics [vmui](https://play.victoriametrics.com/select/0/prometheus/graph/#/cardinality) 中即可使用。

完整录像见[此处](https://fosdem.org/2026/schedule/event/8BYQKZ-green_observability_unleashed/)。

下图示意「Green Observability」的核心逻辑：把数据量当作一等工程变量来治理。

```
┌──────────────────────────────┐
│ 采集侧：降低 cardinality     │
│  · 只保留高价值指标          │
│  · 丢弃无人查询的 label      │
│ 存储侧：缩短 retention       │
│  · 按需降采样（downsampling）│
│  · 冷热分层，过冷即删        │
│ 查询侧：优化查询模式         │
│  · 缩小时间范围，避免全量扫描│
│  · 用 recording rule 预聚合  │
└──────────────────────────────┘
    ▼
   更少的数据量 → 更低的能耗
   同时保持甚至提升可靠性
```

> 💡 **译注**：**Green Software Foundation** 提出的核心原则之一是「能耗效率（energy efficiency）」与「硬件效率（hardware efficiency）」，而可观测性领域的对应实践就是「减少不必要的样本、缩短不必要的保留期」。换句话说，指标治理（cardinality control、downsampling、retention 分级）既省钱也减碳，二者并不冲突。

## Cloud Native Days France：没有运维负担的日志

Cloud Native Days France 吸引的是更偏实践的人群，许多开发者与 SRE 每天都在处理云原生系统的运维现实。除了演讲之外，我们还以 Gold Sponsor 身份参与，这让我们有更多时间在演讲厅之外与参会者交流。

我们借这个机会介绍了 [VictoriaLogs](https://github.com/VictoriaMetrics/VictoriaLogs)，并解释了为什么我们这样设计它。在很多组织里，日志管道会演变成需要持续调优、消耗大量基础设施资源的重量级系统。我们运营大规模可观测性平台的经验，让我们形成了另一套优先级：最小配置、可预测的性能，以及 CPU、内存与磁盘的高效利用。

本次 session 展示了 [VictoriaLogs 如何在上述约束下处理日志写入](https://docs.victoriametrics.com/victorialogs/)与查询。它不把复杂度推给用户，而是致力于提供快速的全文检索、实时跟踪（live tailing），以及开箱即用的历史数据回填（backfilling）支持。相当一部分讨论集中在资源效率上，用具体例子说明更低的内存与磁盘占用如何改变大规模日志系统的经济性。

另一个重要方面是查询的易用性。High cardinality 的日志字段在现代系统中很常见，但出于性能顾虑，人们常常回避它们。通过实际演示 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/)，该分享展示了如何在没有常见代价的情况下即时探索这类字段。与 Grafana 等既有工具的集成，进一步强化了这样一个观点：日志应当自然融入工程师的工作流，而不是迫使他们接受一整套全新的心智模型。

那些对话和 session 本身一样有价值。在展台与茶歇期间，我们讨论了真实的生产环境搭建、从既有日志栈迁移的路径，以及当日志开始主导基础设施成本时团队面临的运维痛点。很多讨论集中在可预测的性能、内存占用，以及长期维护复杂日志管道的难度上。

## CfgMgmtCamp Ghent：新的交互模型与全信号可观测性

这场会议上的一场分享探讨了 AI 助手如何成为可观测性系统的新界面。我们的软件工程师 Dmytro Kozlov 解释了这样一件事：与其把大语言模型当作专业知识的替代品，不如把它们当作既有知识的放大器。通过引入 MCP（Model Context Protocol）server，AI 助手可以以可控、明确的方式与可观测性后端交互。

以 VictoriaMetrics 的 [MCP server](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly) 为例，该 session 演示了工程师如何用自然语言查询指标、日志与 trace，请求解释复杂查询，或探索 cardinality 与告警规则，而无需记住查询语言的每一个细节。

CfgMgmtCamp 的第二场 session 回到更经典的可观测性话题：在云原生环境中采集并关联 metrics、logs 与 traces。OpenTelemetry 已成为插桩（instrumentation）的标准，但它的效果在很大程度上取决于存储与提供数据的后端。

通过讲解一个[基于 OpenTelemetry 的 demo](https://github.com/VictoriaMetrics-Community/opentelemetry-demo)，我们展示了 VictoriaMetrics 如何作为三种信号（signals）统一的单机开源后端。与 Prometheus 生态的指标兼容性仍是核心优势，而把同样的性能与效率原则延伸到日志与 trace，则让团队可以简化架构。你可以在我们的 Grafana [playground](https://play-grafana.victoriametrics.com/d/febljk0a32qyoa/3e68cf3?orgId=1&from=now-1h&to=now&timezone=browser&var-prometheus_datasource=P4169E866C3094E38&var-jaeger_datasource=P14D5514F5CCC0D1C&var-victorialogs_datasource=PD775F2863313E6C7&var-service_namespace=__all&var-service_name=checkout&refresh=5m) 中查看关联后的可观测性信号，体会在保持对分布式系统深度可见性的同时，运维开销可以降到多低。

```
┌────────────────────────────────┐
│ OpenTelemetry（统一插桩）      │
│  metrics / logs / traces 三信号│
└────────────────────────────────┘
    ▼
┌────────────────────────────────┐
│ metrics   logs   traces        │
│ 同一套 SDK、同一套 Collector   │
└────────────────────────────────┘
    ▼
┌────────────────────────────────┐
│ VictoriaMetrics                │
│ VictoriaLogs                   │
│ VictoriaTraces                 │
│ 三种信号，同一套性能与效率原则 │
└────────────────────────────────┘
    ▼
┌────────────────────────────────┐
│ Grafana：关联查看              │
│ 指标 ↔ 日志 ↔ trace            │
└────────────────────────────────┘
```

## 回顾

这三场活动提供了来自真实系统建设者与运维者的宝贵反馈。在 Cloud Native Days France，参会者尤其想听 VictoriaMetrics 如何从基于时序的监控方案演进为覆盖 metrics、logs、traces 的完整可观测性栈。我们的日志方案反响强烈，很多人好奇地得知 [tracing](https://github.com/VictoriaMetrics/VictoriaTraces) 能力现在也已成为这套栈的一部分。[异常检测](https://docs.victoriametrics.com/anomaly-detection/)等特性引来大量兴趣，安全方面的议题也激起了许多技术问题，这些都反映了在大规模运营可观测性时的实际关切。

除了展示技术工作，我们也借这些活动积极支持更广泛的云原生社区。通过演讲与交流，我们介绍了 CNCF [Merge-Forward](https://community.cncf.io/merge-forward/) 等项目，它致力于欢迎并支持科技领域中代表性不足的群体。这些讨论再次印证：可观测性并不孤立存在，而是一个更大生态的一部分，而这个生态依赖于共享标准、开放治理与持续的社区投入。

更多细节请看 [VictoriaMetrics](https://victoriametrics.com/products/victoriametrics/)、[VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 与 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)，并加入我们的[社区](https://victoriametrics.com/community/)。如果你发现任何过时内容或有疑问，欢迎随时联系我 —— 可以在 [LinkedIn](https://www.linkedin.com/in/diana-todea-b2a79968/) 上给我发私信。

## 延伸阅读：

1. [VictoriaMetrics 官方文档](https://docs.victoriametrics.com/)
2. [VictoriaMetrics 的可持续性使命](https://victoriametrics.com/sustainability/)
3. [VictoriaMetrics 用 OpenTelemetry demo 实现全栈可观测性](https://victoriametrics.com/blog/victoriametrics-full-stack-observability-otel-demo/)
4. [VictoriaMetrics 异常检测](https://victoriametrics.com/products/enterprise/anomaly-detection/)

---

## 总结

**关键结论**

- 我的分享把这些决策与 Green Software Foundation 提倡的原则联系起来，并展示了更谨慎的可观测性设计如何在降低数据量的同时提升系统可靠性
- 它不把复杂度推给用户，而是致力于提供快速的全文检索、实时跟踪（live tailing），以及开箱即用的历史数据回填（backfilling）支持
- 正是我们当下在解决的问题的快照：可靠地扩展时序存储、降低可观测性的成本与环境影响、简化日志管理，以及探索新的交互模型（例如 AI 助手）如何改善工程师与数据打交道的方式

**行文脉络**

- FOSDEM：数据库内部机制与负责任的可观测性
- Cloud Native Days France：没有运维负担的日志
- CfgMgmtCamp Ghent：新的交互模型与全信号可观测性
- 回顾
- 延伸阅读：

*（本段由正文结构与核心要点自动整理。）*
