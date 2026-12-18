# VictoriaMetrics 正在北美扩张

> 原文标题：VictoriaMetrics Is Expanding in North America
> 原文链接：https://victoriametrics.com/blog/victoriametrics-is-expanding-in-north-america/
> 发布日期：2026-11-05

---


## 核心要点

- Grammarly（现已更名为 Superhuman）报告迁移后成本降低 10 倍，其工程团队称这次迁移是公司历史上最顺利的过渡之一
- Enterprise 客户还能获得 VictoriaMetrics 的长期支持版本线，包含 12 个月的 bug 和安全修复，所以升级可以按你的节奏来
- 000 个 GitHub star，2026 年上半年团队发布了 70 多个版本、合并了 1,715 个 pull request（不含机器人）
- 宣布 10 亿+ 下载量，以及 logs、traces、metrics 的产品进展
- Spotify、MongoDB 和 Grammarly 在我们的开源技术栈上大规模运行可观测性，我们的开源组件下载量已超过 10 亿次

## 导读

我们为基础设施、应用和 AI 负载提供开源与 Enterprise 可观测性方案，目标是让工程团队用更少的基础设施、更少的运维负担获得更多可见性。（全文分 7 个小节展开。）

---

Spotify、MongoDB 和 Grammarly 在我们的开源技术栈上大规模运行可观测性，我们的开源组件下载量已超过 10 亿次。

我们总部在美国，自力更生（bootstrapped）并且盈利，今天我们宣布对北美团队做更大投入。

VictoriaMetrics 始于 2018 年，创始人是四位工程师，他们此前运营的可观测性系统在规模面前撑不住了。他们写了一个 time series 数据库，用更少内存、更少磁盘、更少的活动部件，并以 Apache 2.0 发布。我们今天还是这样构建产品。我们交付的每个产品都必须易于运行、在流量尖峰时可靠，并且对你付费购买的硬件足够高效。

## 谁在生产环境跑它：当 Enterprise 与开源互补

最清楚的证明，是把自家可观测性数据迁到它上面的那些公司。Spotify 研发部门用 VictoriaMetrics Enterprise 替换了自研的 time series 数据库，并记录下约[每秒 7800 万个数据点](https://victoriametrics.com/case-studies/spotify)的写入量，仪表盘和查询快了最多 10 倍。Grammarly（现已更名为 Superhuman）[报告迁移后成本降低 10 倍](https://www.grammarly.com/blog/engineering/monitoring-with-victoriametrics/)，其工程团队称这次迁移是公司历史上最顺利的过渡之一。DreamHost [在跑 7600 万条活跃 time series 的同时把内存用量削减了 80%](https://victoriametrics.com/blog/dreamhost-case-study/)。

MongoDB 运行 VictoriaMetrics Enterprise，自托管在自己的基础设施上，用于跨 AWS、Google Cloud 和 Microsoft Azure 的全球 [metrics 可观测性](https://victoriametrics.com/case-studies/mongodb/)。数据留在其所在区域，而工程师可以跨三朵云查询，团队在迁移期间保持 Grafana 仪表盘、告警规则和记录规则不变。

*「VictoriaMetrics Enterprise 给了我们所需的可见性和灵活性，让我们能自信地运营一个全球分布式平台。我们得以在工程师已经熟悉的工具和工作流之上构建，同时获得支撑下一阶段增长、并持续交付客户所期待体验所需的可扩展性和查询性能。」——MongoDB 可观测性经理 persephone thorn*

实践者在 [PeerSpot 上报告了同样的模式](https://www.peerspot.com/products/victoriametrics-reviews)。一位用 VictoriaMetrics 替换 Prometheus 的软件工程师测到内存少约 70%、磁盘少 75%、写入快 3 倍、p95 查询延迟快 7 倍。一家员工超过 10,000 人的金融服务公司的 SRE 负责人已经把它当作跨数据中心的高可用集群跑了四年，给了 10 分满分。另一位评价者把它当作一个拥有大量 GPU 节点的 AI 平台的长期 metric 存储。

## 开源优先

上面的一切都始于开源。我们的仓库已经超过 21,000 个 GitHub star，2026 年上半年团队发布了 70 多个版本、合并了 1,715 个 pull request（不含机器人）。你可以读每一行代码、在没有合同的情况下把它跑在生产里，并提交一个会由核心工程师回复的 issue。

同一个引擎有三种运行方式。开源是大多数团队的起点，也是很多人留下的地方，可以自托管在任何地方。Enterprise 增加了长期支持版本、高级功能，以及直接接触写下这些代码的工程师，可自托管在本地，或在你自己的 AWS、Google Cloud、Azure 账号里。[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 面向那些更希望由我们运维基础设施的团队。你选择运营模式，而在任何一种模式下软件都不会变差。

下图示意这三种运行方式共用同一套核心引擎：

```
  ┌─────────────────────────────────────────────────────────────┐
  │                   同一个核心引擎 (Apache 2.0)                 │
  │   storage · ingestion · query · 列式/索引/压缩               │
  └───────────────┬──────────────────┬──────────────────────────┘
                  │                  │
   ┌──────────────┴─────┐  ┌─────────┴──────────┐  ┌────────────────────┐
   │   Open Source      │  │     Enterprise     │  │ VictoriaMetrics    │
   │                    │  │                    │  │ Cloud              │
   │ 自托管，任意环境     │  │ 自托管 / 自有云账号 │  │ 我们托管            │
   │ 社区支持            │  │ LTS 版本           │  │ 按计算单元计费       │
   │                    │  │ 高级功能            │  │ 备份 / 支持 / API   │
   │                    │  │ 直接对接核心工程师  │  │                    │
   └────────────────────┘  └────────────────────┘  └────────────────────┘
        你选运营模式，引擎本身不缩水
```

## 不只是 metrics

Metrics 是我们赢得信任的地方，而我们把同样的方法应用到了 logs 和 traces 上。[VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 已在开源、Enterprise 和 VictoriaMetrics Cloud 中正式可用，可以以单二进制或集群方式运行。[VictoriaTraces](https://victoriametrics.com/products/victoriatraces/) 在 VictoriaLogs 引擎上存储分布式 traces，所以已经在跑 VictoriaLogs 的团队可以复用同一个引擎和同一种查询语言 LogsQL。VictoriaTraces 是开源的，Enterprise 版本以及现在 VictoriaMetrics Cloud 的支持也都有了，与 metrics、logs 并列，通过 OTLP/HTTP 写入 OpenTelemetry 数据。你不需要三者全上。从最痛的那个信号开始，然后再加下一个，而不必动你其余的环境。

> 💡 **译注**：VictoriaTraces 复用 VictoriaLogs 引擎这一点值得留意——在存储模型上，一条 span 就是一条「结构极其规整的日志」，字段固定（`trace_id`、`span_id`、`parent_span_id`、`duration` 等）且基数可控。这带来一个直接好处：LogsQL 可以直接用来查 span，不需要再学一门 TraceQL 式的方言。

## 在北美扩张

我们的全球员工今年增长了 50%，且没有拿风险投资，我们也不打算融资。很多 Enterprise 客户从开源起步，而他们的合同资助着每个版本背后的工程工作，包括开源部分。

2026 年我们扩充了美国员工，覆盖销售、客户成功和开发者关系。我们仍在[北美招聘](https://careers.victoriametrics.com/)，包括在北美工作时段工作的支持和工程人员。

*「随着开源采用不断增长、我们的方案从 metrics 扩展到 logs 和 traces，我们正在投入于人、技术和社区，以支持处于任何规模阶段的工程团队。」——VictoriaMetrics CEO 兼联合创始人 Artem Navoiev*

## 如果你已经在跑 VictoriaMetrics

对已经在跑 VictoriaMetrics 的团队来说，这次扩张意味着有更多人按北美时段工作，所以你更多的问题能在你自己的工作日里得到答复。Enterprise 客户还能获得 VictoriaMetrics 的长期支持版本线，包含 12 个月的 bug 和安全修复，所以升级可以按你的节奏来。

[我们也很想听听你是怎么跑它的](https://www.peerspot.com/interviews/new?product_id=41853)。如果你有迁移故事、让你自豪的规模数字，或者想吐槽，来[社区 Slack](https://slack.victoriametrics.com/) 或到展台告诉我们。

## 下周 KubeCon 见

下周我们会在盐湖城的 KubeCon + CloudNativeCon North America，展位 #218。把你那块拖慢仪表盘的查询带来，让工程师跑一遍，或者来见见我们正在组建的北美团队。如果你想在那之前先试试，[快速开始](https://docs.victoriametrics.com/victoriametrics/quick-start/)只需几分钟，[VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp) 有免费试用。

Simple, reliable & efficient observability for everyone. By engineers, for engineers.

## 延伸阅读

- [VictoriaLogs vs Loki、Elasticsearch、OpenSearch、SigNoz 和 ClickStack：结构化日志写入对比](https://victoriametrics.com/blog/structured-log-ingestion-benchmark/)
- [Kubernetes 日志采集器基准测试：vlagent、Vector、Fluent Bit、OpenTelemetry Collector 等](https://victoriametrics.com/blog/log-collectors-benchmark-2026/)
- [宣布 10 亿+ 下载量，以及 logs、traces、metrics 的产品进展](https://victoriametrics.com/blog/announcing-1b-downloads-and-product-development-with-logs-traces-metrics)

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [observability](https://victoriametrics.com/blog/tags/observability/)

---

## 总结

**关键结论**

- Grammarly（现已更名为 Superhuman）报告迁移后成本降低 10 倍，其工程团队称这次迁移是公司历史上最顺利的过渡之一
- Enterprise 客户还能获得 VictoriaMetrics 的长期支持版本线，包含 12 个月的 bug 和安全修复，所以升级可以按你的节奏来
- 000 个 GitHub star，2026 年上半年团队发布了 70 多个版本、合并了 1,715 个 pull request（不含机器人）

**行文脉络**

- 谁在生产环境跑它：当 Enterprise 与开源互补
- 开源优先
- 不只是 metrics
- 在北美扩张
- 如果你已经在跑 VictoriaMetrics
- 下周 KubeCon 见
- 延伸阅读

*（本段由正文结构与核心要点自动整理。）*
