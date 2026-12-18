# Grafana Labs 的 2023：年度十大时刻

> 原文标题：Grafana Labs in 2023: Top 10 moments of the year
> 原文链接：https://grafana.com/blog/grafana-labs-in-2023-top-10-moments-of-the-year/
> 发布日期：2023-12-20

---


## 核心要点

- 见过 PB 级别的摄取速率，剖析了来自全球 5 万多个应用实例、每秒 6,000 多个唯一 profile
- 现在全球有 2,000 万用户和 150 个数据源，既有开源的也有商业的
- 不仅因为我们发布了 Grafana 10，并通过首届 Golden Grot Awards 与一部四集纪录片系列庆祝了 Grafana 项目的十周年
- 所以 Grafana 也随之扩展是理所当然的：Grafana 10.0 发布
- Grafana Cloud k6，用于性能测试

## 导读

见过 PB 级别的摄取速率，剖析了来自全球 5 万多个应用实例、每秒 6,000 多个唯一 profile；现在全球有 2,000 万用户和 150 个数据源，既有开源的也有商业的；不仅因为我们发布了 Grafana 10，并通过首届 Golden Grot Awards 与一部四集纪录片系列庆祝了 Grafana 项目的十周年。全文分 10 个小节展开。

---

如果你让我们给 2023 打个分，我们会给 10 分（满分 10 分）。

不仅因为我们发布了 Grafana 10，并通过首届 Golden Grot Awards 与一部四集纪录片系列庆祝了 Grafana 项目的十周年。更因为我们扩展了 OSS 产品线（欢迎加入这个大家庭，Grafana Pyroscope 与 Grafana Beyla！），也扩展了全托管的 Grafana Cloud 方案 —— 它现在包含 Frontend Observability、Application Observability、成本管理工具等等。

「从我们做出的创新数量来看，这是一段相当令人印象深刻的旅程。」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [ObservabilityCON 2023 开场主题演讲](https://grafana.com/about/events/observabilitycon/2023/opening-keynote-event/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)中说，「我为 Grafana Labs 的创新方式感到极其自豪。它不是自上而下的，而是非常有机的。它发生在边缘，来自我们极具创新精神与才华的工程团队；也来自我们从社区获得的反馈。」

下面回顾社区与公司如何共同把 2023 变成充满难忘里程碑的一年。

## 1. 发布 Grafana 10.0

十年下来，Grafana 生态只会越来越大。现在全球有 2,000 万用户和 150 个数据源，既有开源的也有商业的。

所以 Grafana 也随之扩展是理所当然的：[Grafana 10.0 发布](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)。除了像 [datagrid panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/datagrid/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)与 [trend panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/trend/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)这样的[新可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)，还有 Grafana UI 的增强，以及连接（correlations！）、组织（subfolders！）与分享（public dashboards！）全部数据的新方式。

我们还推出了 Grafana Scenes —— 一个新的前端库，让你直接把漂亮的 dashboard 体验构建到自己的应用插件里。更多信息请查看 [GitHub 上的 Grafana Scenes](https://grafana.github.io/scenes/)，或观看 GrafanaCON 演讲[《如何用 Grafana Scenes 构建动态、可定制的 dashboard》](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

*你也可以查看我们的* *[Grafana 博客文章](https://grafana.com/tags/grafana/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)* *与* *[Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)* *，进一步了解 Grafana 10、最新的小版本发布，以及我们全年推出的新特性。*

## 2. 推出 Grafana Tempo 2.0

今年迎来了 Grafana Tempo 的最新大版本发布 —— 它是开源、易用、高可扩展的分布式追踪后端。Tempo 2.0 中，我们推出了 [Apache Parquet](https://parquet.apache.org/) trace 存储后端，并引入了 [TraceQL](https://grafana.com/blog/2023/02/07/get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text) —— 一门为在 Grafana Tempo 中发现 trace 而设计的新语言。TraceQL 受 LogQL 与 PromQL 启发，赋予 Tempo 其他任何开源追踪方案都没有的能力，让你以最快的方式在 trace 中精确找到你要的东西。

*详见我们的* *[Tempo 2.0 博文](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)* *与* *[Tempo 文档](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt)**。*

## 3. 庆祝 Grafana Loki 五周年

在 [KubeConNA 2018](https://www.forbes.com/sites/oracle/2018/12/27/at-kubecon-2018-kubernetes-lifts-cloud-native-coders-to-new-heights/) 上，现任 Grafana Labs 工程高级总监 David Kaltschmidt 在座无虚席的观众面前当场点击按钮，把 [Grafana Loki 仓库公开](https://github.com/grafana/loki)。

五年后，这个项目已在 [GitHub 上突破 20,000 颗星](https://grafana.com/blog/2023/09/11/grafana-loki-hits-20k-github-stars-20-fun-facts-about-the-open-source-logging-project/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)。如今还有远超 10 万个活跃的 Loki 集群，我们在各种场景中都看到 Loki 的身影 —— 无论是跑在 homelab 的树莓派上，还是跑在拥有数万 CPU 核心的大规模多租户集群上。最重要的是，我们感激近 900 名贡献者组成的社区，是他们把一个原型演进成了这件令人印象深刻、能力极强的软件。

%3Aquality(90)%2F&w=3840&q=75)

*想进一步了解这个项目以及 Loki 3.0 的后续规划，* *[请读我们的 Loki 简明指南](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)**。*

## 4. 推出 Grafana Beyla

对于那些想用 Grafana 做应用可观测性、却没时间改造应用的人，我们做了一款自动插桩工具来解决这个问题。11 月，我们宣布 [Grafana Beyla](https://github.com/grafana/beyla) 正式可用 —— 它是一款厂商无关的开源 eBPF 自动插桩工具，兼容 OpenTelemetry 与 Prometheus 应用。Beyla 会为基础事务上报 span 信息，也会为 Linux 上的 HTTP/S 与 gRPC 服务上报 [RED 指标](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)（Rate-Errors-Duration）—— 全程无需修改任何代码来手工插入探针。

*想了解更多，可以看* *[GitHub 上的 Grafana Beyla](https://github.com/grafana/beyla)* *，并查阅我们的* *[Grafana Beyla 文档](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt)**，其中包含* *[在 Kubernetes 中部署 Beyla](https://grafana.com/docs/beyla/v1.0.x/setup/kubernetes/?pg=blog&plcmt=body-txt)* *的指南等等。*

## 5. 推出 Grafana Pyroscope

3 月，[Grafana Labs 收购了 Pyroscope](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt) —— 这家公司创造了同名且广受欢迎的开源持续剖析项目。五个月内，我们宣布 [Grafana Pyroscope 1.0](https://grafana.com/blog/2023/08/29/grafana-pyroscope-1.0-release-continuous-profiling/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text) 正式可用，这是该持续剖析工具的首个版本，它把 Pyroscope 与 Grafana Phlare 合并 —— 后者是一个水平可扩展、高可用的开源剖析方案。（Pyroscope 同样为 Grafana Cloud Profiles 提供动力。）

%3Aquality(90)%2F&w=3840&q=75)

Grafana Pyroscope 1.0 被构建为可摄取、存储并查询任意规模项目的负载。我们做过充分测试，见过 PB 级别的摄取速率，剖析了来自全球 5 万多个应用实例、每秒 6,000 多个唯一 profile。

借助 Pyroscope，开发者能更深入地看到代码的资源使用情况，精度细到行号。一个典型例子：Grafana Labs 的一位工程师用持续剖析帮助[找出某个 Grafana Loki 特性的资源消耗](https://grafana.com/blog/2023/10/03/how-continuous-profiling-improved-code-performance-for-a-new-grafana-loki-feature/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)，并学会了如何让自己的代码更高效。

*详见我们的* *[Grafana Pyroscope 网页](https://grafana.com/oss/pyroscope/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)* *与* *[Pyroscope 文档](https://grafana.com/docs/pyroscope/latest/?pg=blog&plcmt=body-txt)**。*

## 6. 收购 [Asserts.ai](http://Asserts.ai)

最近我们从客户那里听到的最大需求是：让他们更容易理解自己的可观测性数据，把可观测性延伸到应用层，并获得更深入、更有上下文的 analytics。

为此，Grafana Labs 收购了 [Asserts.ai](http://Asserts.ai) —— 这家初创公司致力于提供更轻松探索遥测数据、并从中得出新洞察的方式，从而实现更高效的根因分析与更快的问题解决。Asserts 充当 Prometheus 指标的上下文层，开箱即可提供各种系统组件之间随时间演变的关系洞察（例如哪个应用跑在哪个 pod、node、namespace 上等等），让用户更好地理解并浏览自己的应用与基础设施。这一层还被用来构建复杂而好用体验，用于故障排查告警、查询数据以及自动基线化。

「这有点不真实，因为一年前在纽约，我就坐在下面像你们一样，了解 Grafana Labs 的新东西。」[Asserts.ai](http://Asserts.ai) 创始人 Manoj Acharya 在 ObservabilityCON 2023 上说。如今 Asserts 已成为 Grafana Labs 的一部分，并将被整合进 Grafana Cloud，让用户更好地理解自己的可观测性数据、更快发现问题 —— 从基础设施层到应用层。

*Grafana Cloud 中的 Asserts 很快就会以 private preview 形式提供。更多信息请读我们* *[关于收购 Asserts.ai 的博文](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)**。*

## 7. 扩展 Grafana Cloud 技术栈

在核心 Grafana LGTM Stack 之外，客户可以用我们今年推出的一批新方案扩展自己的可观测性策略，包括：

- [Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt)，用于真实用户监控
- [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)，用于性能测试
- [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)，用于监控应用并最小化 MTTR
- [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt)，用于规模化持续剖析
- [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt)，用于创建与管理 SLO

我们还推出了[在提升效率的同时降低账单的方式](https://grafana.com/blog/2023/11/14/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/?pg=grafana-labs-in-2023-top-10-moments-of-the-year&plcmt=in-text)。Adaptive Metrics（GA）是一款把未被使用或部分使用的指标聚合为更低基数版本的工具。还有 [Log Volume Explorer](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/analyze-log-ingestion-log-volume-explorer/?pg=blog&plcmt=body-txt)（public preview），用于追查高日志量的来源。最后，我们加入了 [Usage Attribution Report](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/generate-usage-attribution-report/?pg=blog&plcmt=body-txt)（public preview），用于按团队分析每月指标用量。所有这些工具都可以通过 Grafana Cloud 中新增的成本管理 hub 访问。

*更多信息请查看我们的* *[Grafana Cloud 网页](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。*

## 8. 推出 Golden Grot Awards

我们发起了首个奖项计划，用来表彰 Grafana 社区成员、他们惊艳的 dashboard，以及全世界对一座闪亮 Grot 形奖杯的普遍需求。

在 6 月的 GrafanaCON 2023 上，我们颁发了首届 Golden Grot Awards 获奖者：个人 dashboard 类别是 Nicky Sonnemans；专业类别是 Raymond Sowden —— RadixTrie PTY LTD 的 CNC 团队负责人，他构建了一个 Grafana dashboard 来监控 Oracle 的 JD Edwards EnterpriseOne ERP（JDE）。

%3Aquality(90)%2F&w=3840&q=75)

「被 Grafana 和评委认可让人非常谦逊，」Sowden 说，他把自己的胜出很大程度归功于 Grafana 社区。「我能做成的大部分事情都要感谢社区。如果没有一群人经历过同样的挑战，我就只能不停提工单、在 GitHub 站点上开 issue。」

*更多关于* *[Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)* *的内容。*

## 9. 登上 Forbes Cloud 100 榜单等等

每年除夕，人群聚集到纽约时代广场还有一个理由：看 Forbes Cloud 100 榜单的名字在 Nasdaq Tower 上闪现。

我们非常高兴在颇具声望的 Cloud 100 榜单上上升 11 位来到第 18 名 —— 该榜单表彰杰出的私有云公司。Grafana Labs 还登上了 Forbes 的[美国最佳创业雇主](https://www.forbes.com/lists/americas-best-startup-employers/)榜单，并入围 [InfoWorld 2023 年度技术](https://www.globenewswire.com/en/news-release/2023/10/17/2761564/0/en/InfoWorld-Releases-Finalists-in-the-2023-Technology-of-the-Year-Awards.html)大奖。

## 10. 首映《The Story of Grafana》纪录片系列

历时一年打造的《The Story of Grafana》是一部四集纪录片，深入 Grafana 的起源故事 —— 它始于一位工程师想可视化时间序列数据，最终成长为一个拥有全球 2,000 多万用户的繁荣开源社区。

这部 Grafana 纪录片包含 20 多场访谈，包括与 Grafana Labs 联合创始人、早期 Grafana 工程师 Carl Bergquist 与 Daniel Lee 的对话，以及来自全球开源社区其他声音的分享 —— 他们做出过贡献，并持续塑造着 Grafana。

你现在可以在 [YouTube](https://www.youtube.com/channel/UCYCwgQAMm9sTJv0rgwQLCxw) 上观看前两集《Democratize Metrics》与《Community》。更多剧集将在新一年上线，聚焦开源这门生意，以及驱动未来十年乃至更久的创新。（附注：你还会学到一些 Grafana 民间传说，比如 Grafana 这个名字的由来，以及「深夜三明治」背后的故事。）

「过去十年里，社区中有一批人在很多意义上都处于核心圈内，尽管他们并不在 Grafana Labs 工作。」Grafana Labs CEO 兼联合创始人 Raj Dutt 在片中说道，「我希望他们能为自己参与其中的一切感到自豪。」

下图按月份把十个时刻排在一条时间轴上：

```
 2023 时间轴 ─────────────────────────────────────────────────────▶
   │
   ├─ 02 月  Tempo 2.0（Parquet 存储 + TraceQL）
   ├─ 03 月  收购 Pyroscope
   ├─ 06 月  Grafana 10.0 发布 ──┐
   │             Golden Grot 首届颁奖 ──┤── GrafanaCON 2023
   │             《The Story of Grafana》前两集
   ├─ 08 月  Grafana Pyroscope 1.0 GA
   ├─ 09 月  Loki GitHub 20,000 stars
   ├─ 11 月  Beyla GA / Asserts.ai 收购
   │         Application Observability、SLO、Adaptive Metrics GA
   │         ObservabilityCON 2023
   └─ 12 月  Loki 五周年回顾 / Forbes Cloud 100 第 18 名
```

可以看出节奏上的规律：上半年以产品大版本为主线，下半年则集中在 ObservabilityCON 前后发布 GA 与收购消息。

> 💡 **译注**：文中反复出现的「GA」是 General Availability 的缩写，指功能已正式可用、纳入正式 SLA 与支持范围，与 public preview（公开预览，可能有破坏性变更、不在 SLA 内）和 private preview（定向邀请试用）区分开。这也是为什么第 7 节里 Log Volume Explorer、Usage Attribution Report 标注为 public preview，而 Adaptive Metrics 标注为 GA —— 后者可以放心用于生产计费决策。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 见过 PB 级别的摄取速率，剖析了来自全球 5 万多个应用实例、每秒 6,000 多个唯一 profile
- 现在全球有 2,000 万用户和 150 个数据源，既有开源的也有商业的
- 不仅因为我们发布了 Grafana 10，并通过首届 Golden Grot Awards 与一部四集纪录片系列庆祝了 Grafana 项目的十周年

**行文脉络**

- 1. 发布 Grafana 10.0
- 2. 推出 Grafana Tempo 2.0
- 3. 庆祝 Grafana Loki 五周年
- 4. 推出 Grafana Beyla
- 5. 推出 Grafana Pyroscope
- 6. 收购 [Asserts.ai](http://Asserts.ai)
- 7. 扩展 Grafana Cloud 技术栈
- 8. 推出 Golden Grot Awards

*（本段由正文结构与核心要点自动整理。）*
