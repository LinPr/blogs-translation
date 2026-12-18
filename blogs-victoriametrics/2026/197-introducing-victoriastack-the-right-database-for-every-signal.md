# 介绍 VictoriaStack：为每种信号选择合适的数据库

> 原文标题：Introducing VictoriaStack: The Right Database for Every Signal
> 原文链接：https://victoriametrics.com/blog/introducing-victoriastack-the-right-database-for-every-signal/
> 发布日期：2026-11-10

---


## 核心要点

- 这个设计正是 DreamHost 从 Prometheus 迁移之后在跑 7600 万条活跃 time series 的同时把内存用量削减 80%的原因
- 这里查询速度同样重要：一次需要 20 个 agent 查询的调查，只有在每个查询都快速返回时才保持可交互
- Agent 负责查询、解释和提议，工程师决定采用什么
- 你会在内存、磁盘和查询延迟上付出代价，而且你必须按增长最快的那个信号来扩展整个部署
- 三个引擎都完整支持 OpenTelemetry（OTLP）——写入协议的细节见：VictoriaStack 写入文档

## 导读

*为 metrics、logs 和 traces 专门构建的数据库，用同一种方式部署与写入。*（全文分 5 个小节展开。）

---

我们聊过的大多数团队都在跑三个可观测性后端：一个给 metrics，一个给 logs，一个给 traces。每个都有自己的存储模型、扩缩容行为和升级周期，每个都需要团队里有人知道怎么把它养活。账单随遥测体量增长，而工程师花在运维工具而不是使用工具上的时间也在增长。

今天我们介绍 VictoriaStack——一个面向 metrics、logs 和 traces 的开源可观测性技术栈。VictoriaStack 把 VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 结合为一个协同的技术栈。每种信号都保留一个为它自己的工作负载构建的数据库。三者共享相似的设计、相同的写入与查询路径，你可以只跑其中一个、两个，或者全部三个。

## 为什么每种信号要有自己的数据库

Metrics、logs 和 traces 都以带时间戳的遥测形式到达，这让「用一个数据库装下所有东西」听起来很高效。一旦你尝试存储和查询它们，它们的行为差异极大。Metrics 是以稳定速率到达的小型数值样本，难点在于 high cardinality 以及短命 Kubernetes pod 带来的 label churn。Logs 是体量大、基本无结构的文本，难点在于写入吞吐量和跨数周数据的快速全文搜索。Traces 是散布在服务之间的 span 树，难点在于巨大的写入量和快速检索——既要按 trace ID 查，也要按服务名、延迟之类的过滤条件查。

把三者放进一个通用数据库，意味着存储格式对谁都不够贴合。你会在内存、磁盘和查询延迟上付出代价，而且你必须按增长最快的那个信号来扩展整个部署。多年前我们用 VictoriaMetrics 采取了相反的做法，并在加入 logs 和 traces 时保持了下来：每种信号都得到一个围绕其数据如何写入、如何读取而设计的存储与查询引擎。

这个设计正是 DreamHost 从 Prometheus 迁移之后[在跑 7600 万条活跃 time series 的同时把内存用量削减 80%](https://victoriametrics.com/blog/dreamhost-case-study/)的原因。VictoriaStack 把同样的设计应用到三种信号上。

下图示意「一个通用库」与「三个专用库」在读写路径上的差异：

```
  通用数据库方案
  ┌────────┐ ┌────────┐ ┌────────┐
  │ metrics│ │  logs  │ │ traces │
  └───┬────┘ └───┬────┘ └───┬────┘
      └──────────┼──────────┘
                 ▼
        ┌──────────────────┐
        │ 一套通用存储格式   │  ← 对三类数据都不最优
        │ 统一扩缩容        │  ← 按增长最快的信号扩容
        └──────────────────┘
        代价: 内存/磁盘/查询延迟都吃亏

  VictoriaStack
  ┌────────┐ ┌────────┐ ┌────────┐
  │ metrics│ │  logs  │ │ traces │
  └───┬────┘ └───┬────┘ └───┬────┘
      ▼          ▼          ▼
  ┌────────┐ ┌────────┐ ┌────────────┐
  │Victoria│ │Victoria│ │VictoriaTraces│
  │Metrics │ │ Logs   │ │(基于 Logs 引擎)│
  │MetricsQL│ │ LogsQL │ │   LogsQL    │
  └────────┘ └────────┘ └────────────┘
   独立扩缩容，各自贴合自己的负载
```

## 一个技术栈，三个专用数据库

VictoriaStack 结合了三个开源产品。VictoriaMetrics 已经在 Spotify、Roblox 和 Grammarly 等公司生产运行多年，而 VictoriaLogs 和 VictoriaTraces 更新一些，用户和客户的采用也在增长。三个引擎都完整支持 OpenTelemetry（OTLP）——写入协议的细节见：[VictoriaStack 写入文档](https://docs.victoriametrics.com/victoriastack/ingestion/)

| Component | Signal | Query language | Ingestion | Query and visualization |
| --- | --- | --- | --- | --- |
| [VictoriaMetrics](https://victoriametrics.com/products/victoriametrics/) | Metrics | MetricsQL (PromQL-compatible) | OTLP, Prometheus remote write, InfluxDB, Graphite, OpenTSDB, Datadog agent | Grafana, Perses; vmalert for alerting and recording rules |
| [VictoriaLogs](https://victoriametrics.com/products/victorialogs/) | Logs | LogsQL | OTLP, popular log shippers | Grafana, Perses; vmalert for alerting and recording rules |
| [VictoriaTraces](https://victoriametrics.com/products/victoriatraces/) | Traces | LogsQL | OTLP | Grafana, Perses; vmalert for alerting and recording rules |

VictoriaTraces 构建在 VictoriaLogs 之上。它把 span 存成结构化日志条目，让你用 LogsQL 查询它们，所以已经在跑 VictoriaLogs 的团队加上追踪时不用学一门新的查询语言。

三个组件都用 [Helm chart](https://docs.victoriametrics.com/helm) 和 VictoriaMetrics [Kubernetes Operator](https://docs.victoriametrics.com/operator) 部署到 Kubernetes，并且各自独立扩缩容。如果你的日志体量下个季度翻三倍，你扩 VictoriaLogs，而 metrics 和 traces 不用动。

> 💡 **译注**：MetricsQL 是 VictoriaMetrics 对 PromQL 的向后兼容扩展，它在 PromQL 的基础上补了 `rollup_*`、`WITH` 表达式、更聪明的 `rate`/`increase` 处理，以及更宽松的 lookbehind 窗口语义。实践中这意味着现有的 PromQL 告警规则和仪表盘基本可以直接搬过来，不需要重写。

## 一条 OpenTelemetry 管道，三个目的地

如果你的应用已经用 OpenTelemetry 插桩，你不需要一个新的厂商专用 agent。继续用你已经在跑的 OpenTelemetry Collector，或者部署一个。然后把它的 exporter 通过 OTLP/HTTP 指向 VictoriaStack：metrics 发往 VictoriaMetrics，logs 发往 VictoriaLogs，traces 发往 VictoriaTraces。

你的应用继续像今天一样把 OTLP 发给 Collector，所以以后换后端只是改一个 exporter 块，而不是改你的插桩。如果你已经通过 remote\_write 发送 Prometheus metrics，或者用现有的 agent 投递日志，那些路径对 metrics 和 logs 依然有效。我们先写 OpenTelemetry，是因为三个方案都支持它。

下图示意这条共用管道的形状——注意「换后端」的成本被压在了最下面一层：

```
  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
  │ 应用 A        │  │ 应用 B        │  │ 应用 C        │
  │ OTel SDK     │  │ OTel SDK     │  │ Prometheus   │
  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
         │ OTLP            │ OTLP            │ remote_write
         └─────────────────┼─────────────────┘
                           ▼
                 ┌────────────────────┐
                 │ OpenTelemetry      │
                 │ Collector          │  ← 你原有的，不用换
                 │ (receivers →       │
                 │  processors →      │
                 │  exporters)        │
                 └─────────┬──────────┘
                           │ OTLP/HTTP
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
  ┌────────────┐    ┌────────────┐    ┌──────────────┐
  │VictoriaMetrics│ │VictoriaLogs│    │VictoriaTraces│
  │ metrics    │    │ logs       │    │ traces       │
  └────────────┘    └────────────┘    └──────────────┘
        ▲                  ▲                  ▲
        └──── 换后端 = 只改这一层的一个 exporter 块 ────┘
```

> 💡 **译注**：把「插桩 → Collector → 后端」分成三段，本质是在把三个变化频率不同的东西解耦。插桩代码变化最慢（改一次要重新发布应用），Collector 配置变化中等，后端选型可能随时变。所有可变性都堆在 Collector 那一层，是这类架构最核心的收益。

## 用 AI agent 调查事故

我们合作的一些团队，现在会在打开仪表盘之前，先在 Claude Code 或 Cursor 里开始一次事故调查。一个 agent 的价值取决于它能触达的数据，而它还会快速连续发出很多探索性查询，这会给后端带来真实负载。

VictoriaMetrics 为 VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 发布了官方 MCP server。它们是独立开源项目，与这套技术栈一起安装，可以使用 [AI tools 页面](https://docs.victoriametrics.com/ai-tools/)上的任意部署方式。一旦把它们接到 Claude Code、Cursor 或你自己的内部 agent 上，agent 就能沿着一次事故从 metrics 里的延迟尖峰，追到受影响服务的错误日志，再到 trace 里的慢 span。用同样方式安装的 agent skills 会为这些多信号调查加上现成的工作流。

三种信号的 MCP server 都通过只读 API 查询。Agent 负责查询、解释和提议，工程师决定采用什么。这里查询速度同样重要：一次需要 20 个 agent 查询的调查，只有在每个查询都快速返回时才保持可交互。

## 从一种信号开始

你不必一次性采用整个 VictoriaStack。大多数团队从当前最花钱的那个信号开始。对很多人来说，那是一套内存预算已经撑不住的 Prometheus、Thanos 或 Mimir；对另一些人来说，那是不断上涨的日志账单。先让那个组件跑一阵，等下一个组件挣得它的位置再加进来。[VictoriaStack 的任何组件都不要求另外两个必须存在](https://victoriametrics.com/products/victoriastack/)。

VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 都是开源的，你可以读、可以跑、可以贡献，完全不需要和我们联系。想要商业支持、长期支持版本和额外能力的团队，可以在自己的基础设施上以 [VictoriaMetrics Enterprise](https://victoriametrics.com/products/enterprise/) 运行 VictoriaMetrics 和 VictoriaLogs。完全不想运维后端的团队可以使用 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)，由我们负责开通、升级、监控和备份。选适合你团队的运营模式。

VictoriaStack 的代码在 [GitHub](https://github.com/VictoriaMetrics) 上，[快速开始](https://docs.victoriametrics.com/victoriastack/quick-start/) 和[部署文档](https://docs.victoriametrics.com/victoriastack/deployment/)覆盖了在 Kubernetes 或裸金属上安装每个方案。欢迎提问、提交 bug 报告和 pull request，正如自 VictoriaMetrics 第一个版本发布以来一直如此。

By engineers, for engineers.

- [victoriastack](https://victoriametrics.com/blog/tags/victoriastack/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [victoriatraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)

---

## 总结

**关键结论**

- 这个设计正是 DreamHost 从 Prometheus 迁移之后在跑 7600 万条活跃 time series 的同时把内存用量削减 80%的原因
- 这里查询速度同样重要：一次需要 20 个 agent 查询的调查，只有在每个查询都快速返回时才保持可交互
- Agent 负责查询、解释和提议，工程师决定采用什么

**行文脉络**

- 为什么每种信号要有自己的数据库
- 一个技术栈，三个专用数据库
- 一条 OpenTelemetry 管道，三个目的地
- 用 AI agent 调查事故
- 从一种信号开始

*（本段由正文结构与核心要点自动整理。）*
