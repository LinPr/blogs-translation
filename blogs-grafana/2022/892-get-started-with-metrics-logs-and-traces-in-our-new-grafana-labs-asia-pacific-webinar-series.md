# 从 metrics、logs 到 traces：Grafana Labs 全新亚太区网络研讨会系列

> 原文标题：Get started with metrics, logs, and traces in our new Grafana Labs Asia Pacific webinar series
> 原文链接：https://grafana.com/blog/get-started-with-metrics-logs-and-traces-in-our-new-grafana-labs-asia-pacific-webinar-series/
> 发布日期：2022-04-02

---

## 核心要点

- Grafana Labs 首次开设专门面向亚太时区的网络研讨会系列，4 月连续四周，每周一场，全部免费注册。
- 四场依次覆盖：Grafana 入门（4 月 5 日）、metrics 与 Prometheus/Graphite（4 月 12 日）、日志与 Grafana Loki（4 月 19 日）、链路追踪与 Grafana Tempo（4 月 26 日）。
- 统一时间：SGT 11:00 / AEST 13:00 / UTC 03:00，即北京时间上午 11 点。
- 每场都包含最新特性介绍、Grafana Labs 技术专家的现场 demo，以及针对具体问题的答疑。
- 内容按「入门到深入单信号」组织：第一场打通 metrics + logs + traces 的关联，后三场分别下钻一种信号。
- 背景是 Grafana Labs 正在新加坡、澳大利亚、印度等地扩编团队，因而把 live session 带到亚太。

## 导读

这不是一篇技术文章，而是一份面向亚太读者的活动说明：Grafana Labs 把原本偏向美洲/欧洲时区的 webinar 搬到了 SGT 上午 11 点，用四周时间把 Grafana Stack 的入门路径讲一遍。对刚接触 Grafana 的人，第一场给出「用 Prometheus 存 metrics、用 Loki 存 logs、再在 Grafana 里做关联」的完整起步路径；对已经上手的人，后三场分别深入 metrics、logs、traces 的具体工具与查询语言。文章把每场的时间、时区、内容要点都列清楚了。

---

很多公司提供的是「一套配置适配多数场景」的可观测性方案，Grafana Labs 的做法很不一样：我们想*帮助*你做好可观测性，而不是占有它。

我们不仅提供最好的[开源产品](https://grafana.com/oss/?pg=blog&plcmt=body-txt)和[服务](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)来处理 metrics、logs、traces 等等；我们还致力于帮你用好**整个技术栈**、优化你的产出——无论你用的是哪些工具、身处世界哪个角落。

因此，我们很高兴推出首个专门讲解 Grafana Stack 入门的[网络研讨会系列](https://grafana.com/go/webinar/getting-started-with-grafana-apac/?pg=get-started-with-metrics-logs-and-traces-in-our-new-grafana-labs-asia-pacific-webinar-series&plcmt=in-text)：整个 4 月，以亚太时区直播。无论你是刚接触 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)，还是已经用得很熟，这些每周一场的研讨会都有适合你的内容——包括我们工具的最新特性、来自 Grafana Labs 技术专家的现场 demo，以及提出你具体问题的机会。

具体安排见下，欢迎（免费）注册其中任意一场或全部场次。随着 Grafana Labs 在新加坡、澳大利亚、印度等地扩充团队，我们也希望能尽快在亚太地区提供更多直播场次。

## [Grafana 入门](https://grafana.com/go/webinar/getting-started-with-grafana-apac/?pg=blog&plcmt=body-txt)

**4 月 5 日，星期二，11:00 SGT / 13:00 AEST / 03:00 UTC**

这一场我们会演示如何轻松上手 Grafana，同时展示如何为一个使用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 分别存储 metrics 与 logs 的 Web 服务搭建监控。你会看到如何把分散的数据源聚合起来、用我们新推出和更新过的可视化与主题、以及[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=get-started-with-metrics-logs-and-traces-in-our-new-grafana-labs-asia-pacific-webinar-series&plcmt=in-text)方面的改进来构建动态的 Grafana dashboard。我们还会 demo 如何在 Grafana 里关联 metrics、logs 和 traces，以缩短 MTTR/MTTI，把精力放回业务本身。

## [Grafana metrics 入门：Prometheus、Graphite 及更多](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-apac/?pg=blog&plcmt=body-txt)

**4 月 12 日，星期二，11:00 SGT / 13:00 AEST / 03:00 UTC**

Prometheus 已经成为现代与云原生应用的 metrics 管理标准。然而，大规模使用 Prometheus 的企业会面临可扩展性、可用性、遗留系统和安全性方面的挑战。Grafana Labs 提供了一个简单且可扩展的方案，把多个系统中的 metrics 统一起来，在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 或你自己的基础设施自托管环境中同时支持实时与历史分析。

这一场你会学到如何用现有的 metrics 系统开始使用 Grafana，并通过 demo 看到 Grafana 的实际操作：从数据写入到查询，再到创建 dashboard。此外还有一个额外福利——我们会带你初步了解 [Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=get-started-with-metrics-logs-and-traces-in-our-new-grafana-labs-asia-pacific-webinar-series&plcmt=in-text)，世界上可扩展性最好的开源时间序列数据库。

## [日志入门与 Grafana Loki](https://grafana.com/go/webinar/getting-started-with-logging-with-loki-apac/?pg=blog&plcmt=body-txt)

**4 月 19 日，星期二，11:00 SGT / 13:00 AEST / 03:00 UTC**

向云原生与微服务架构的迁移带来了日志量的爆炸。在 Grafana 亚太研讨会系列的第三场中，你会了解 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——一个只对日志的元数据建索引、而不对日志行本身建索引的日志系统，因此它快、成本低、而且高度可扩展。Loki 使用与 Prometheus 相同的服务发现机制，让你能轻松关联 metrics 和 logs。Grafana Labs 的技术专家将通过现场 demo 展示 LogQL 查询语言的能力，以及如何把它用在调试、监控、分析和告警管理等场景中。

> 💡 **译注**：为什么「只索引元数据」这件事值得单独讲一场？因为日志系统的成本几乎全在索引上——对每一行日志做全文倒排索引，写入和存储开销都会随日志量线性甚至超线性增长。Loki 只把标签（service、pod、level 这类）建索引，日志正文压成 chunk 直接进对象存储，查询时先靠标签缩小范围再顺序扫描。代价是「按内容搜索」比全文索引慢，收益是成本能低一个数量级——这也是它需要 LogQL 而不是 SQL 的原因。

## [链路追踪入门与 Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-tempo-apac/?pg=blog&plcmt=body-txt)

**4 月 26 日，星期二，11:00 SGT / 13:00 AEST / 03:00 UTC**

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 是一个高吞吐的分布式追踪后端，它唯一的依赖是对象存储。与其他追踪后端不同，Tempo 能达到极大的规模，而不需要维护一个难以管理的 Elasticsearch 或 Cassandra 集群。Tempo 只支持按 trace ID 搜索。这一场我们会用一个已插桩的应用，演示如何借助 logs 和 [Prometheus exemplars](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/?pg=blog&plcmt=body-txt) 在 Tempo 中高效地找到想要的 trace。demo 还会涉及 Tempo 的运维基础，并说明 Tempo 如何在运维成本和复杂度都比以往更低的前提下，把追踪做到尽可能大的规模。

*想看得更深入？去我们的[网络研讨会与点播会议视频](https://grafana.com/videos/?pg=blog&plcmt=body-txt)页面，有深度 demo、技术深潜讨论和实用问答。*

## 总结

- **这是一条按信号组织的入门路径**：先在一场里打通 metrics + logs + traces 的关联，再用三场分别深入 metrics、logs、traces 的对应工具。
- **每场都对应一个具体工具**：Prometheus/Graphite → Grafana Loki → Grafana Tempo，形成 Grafana Stack 的「三大支柱」。
- **时间固定，便于排期**：4 月 5/12/19/26 日，SGT 11:00，即北京时间上午 11 点，AEST 13:00，UTC 03:00。
- **适合两类人**：新用户从 4 月 5 日那场获得完整起步路径；已有经验的用户可直接看后三场，重点在数据源配置、查询语言与规模化的取舍。
- **信息边界**：本文只给活动与内容概要，不含具体技术细节；真正有操作价值的内容要等各场 demo。
