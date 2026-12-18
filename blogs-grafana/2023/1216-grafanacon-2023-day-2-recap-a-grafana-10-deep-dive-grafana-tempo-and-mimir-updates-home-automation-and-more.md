# GrafanaCON 2023 第二天回顾：Grafana 10 深入解析、Grafana Tempo 与 Mimir 更新、家庭自动化等

> 原文标题：GrafanaCON 2023 Day 2 Recap: A Grafana 10 deep-dive, Grafana Tempo and Mimir updates, home automation, and more
> 原文链接：https://grafana.com/blog/grafanacon-2023-day-2-recap-a-grafana-10-deep-dive-grafana-tempo-and-mimir-updates-home-automation-and-more/
> 发布日期：2023-06-15

---


## 核心要点

- 系统吞吐约为每秒 30 万条消息，峰值约 7MB，从车辆到数据可供消费的平均延迟约 5 秒
- 与会者和讲者都在继续热议 Grafana 10 的发布——以及更多内容
- 所有 GrafanaCON 2023 议程也都会提供按需回放
- 这场议程为 GrafanaCON 2023 与会者提供了对 Grafana 10 的深度剖析
- 为了向客户提供最先进的数字化服务，Daimler Truck 通过 cTP 管理来自欧洲 8000 多辆联网巴士的匿名化数据

## 导读

今天是 GrafanaCON 2023 的第二个完整日程，而[昨天的兴奋](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=grafanacon-2023-day-2-recap-a-grafana-10-deep-dive-grafana-tempo-and-mimir-updates-home-automation-and-more&plcmt=in-text)当然毫无消退。与会者和讲者都在继续热议 [Grafana 10 的发布](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=grafanacon-2023-day-2-recap-a-grafana-10-deep-dive-grafana-tempo-and-mimir-updates-home-automation-and-more&plcmt=in-text)——以及更多内容。

---

除了对我们最新大版本的详细演示，GrafanaCON 第二天还覆盖了 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 与 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 的近期更新，更近距离地介绍了 [Grafana Scenes](https://grafana.github.io/scenes/)，甚至探讨了如何用 Grafana 仪表盘优化家庭自动化，或在你下一场铁人三项中拿下好成绩。

如果你没能收听，这里回顾第二天全部内容。所有 GrafanaCON 2023 议程也都会[提供按需回放](https://grafana.com/about/events/grafanacon/2023/?pg=grafanacon-2023-day-2-recap-a-grafana-10-deep-dive-grafana-tempo-and-mimir-updates-home-automation-and-more&plcmt=in-text)。

### [深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)

这场议程为 GrafanaCON 2023 与会者提供了对 Grafana 10 的深度剖析。

「我们很高兴与你分享 Grafana 10，」Grafana Labs 高级产品营销经理 Quynton Johnson 在开场时说。「这次发布凝聚了我们团队的努力工作、创新思考与对持续改进的不懈追求。它标志着 Grafana 的一次演进，我们相信它将为你可视化数据打开更多可能。」

与 Johnson 同台的还有 Grafana Labs 团队的高级产品经理 Fabrizia Rossano、高级软件工程师 Kristina Durivage 与产品总监 Mitch Seaman，他们探讨了最新大版本中的新特性、功能与易用性改进。这些令人兴奋的新增与增强包括 Grafana as code 体验的更新、事件响应与数据关联的新能力，以及 Grafana Scenes——一个比以往更灵活、更可交互的仪表盘前端框架。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)。

### [用 Grafana 栈监控 Daimler Truck 的高吞吐实时遥测数据](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)

为了向客户提供最先进的数字化服务，Daimler Truck 通过 cTP 管理来自欧洲 8000 多辆联网巴士的匿名化数据。cTP 是一套已安装的技术，用于流式传输遥测数据（例如车速、GPS 位置、加速度值与制动力）。系统吞吐约为每秒 30 万条消息，峰值约 7MB，从车辆到数据可供消费的平均延迟约 5 秒。

这整片数据宝库需要一系列服务来摄取、存储、处理、分析，并喂给各类互联服务（如车队管理系统、车辆洞察与驾驶员评分）。

这些服务运行在 Kubernetes 环境中，并通过一套由 Grafana、Grafana Loki、Prometheus（借助 Grafana Mimir）与 Pyrra 构建的栈进行近实时监控。不用说，这些服务都必须高可用，且自身的响应时间与延迟必须尽可能低。

在这场议程中，tb.lx by Daimler Truck 首席工程师 Adrien Bestel 演示了他们如何在三个环境（dev / int / prod）中运行，使用三个独立的 Grafana 实例，并通过 Grafana API 驱动自动化，以同步仪表盘并在环境之间晋升（promote）。此外，他们还讨论了如何利用 Grafana 中的 SLI 与 SLO 指标来跟踪团队的可用性与服务水平。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这里提到的 **SLI**（Service Level Indicator，服务水平指标）与 **SLO**（Service Level Objective，服务水平目标）是一对必须区分清楚的概念。SLI 是**实际测量出来的数字**，例如「过去 30 天请求成功率 = 99.93%」；SLO 是**你给自己定的目标线**，例如「成功率 ≥ 99.9%」。两者相减就是 **Error Budget（错误预算）**：`1 - 99.9% = 0.1%` 的请求允许失败。当预算快耗尽时，团队通常暂停新功能发布、优先修可靠性——这就是所谓「错误预算驱动发布节奏」。Daimler Truck 在 Grafana 里直接看这些指标，等于把 SLO 变成了一块可以随时盯着的看板，而不是季度复盘时才想起的 PPT。

下图示意 SLI / SLO / Error Budget 三者的关系：

```
   实际测量（SLI）                       目标（SLO）
 ┌───────────────────┐              ┌──────────────────┐
 │ 成功 99.93%       │              │ ≥ 99.9%          │
 │ 失败  0.07%       │              └──────────────────┘
 └─────────┬─────────┘                       │
           │            相减                 │
           ▼                                 ▼
 ┌────────────────────────────────────────────────────┐
 │ Error Budget 剩余 = 0.1% - 0.07% = 0.03%           │
 │                                                    │
 │  预算充足 ──▶ 可继续发布新功能                     │
 │  预算耗尽 ──▶ 冻结发布，优先修复可靠性             │
 └────────────────────────────────────────────────────┘
```

### [文档有什么新东西：改进、如何贡献等](https://grafana.com/about/events/grafanacon/2023/session/grafana-docs-whats-new/?pg=blog&plcmt=body-txt)

在这场议程中，Grafana Labs 技术写作团队成员探索了文档的世界，包括用于贡献内容的 Writers' Toolkit、文档站点设计的改进、过去一年的更新以及未来规划等亮点。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/grafana-docs-whats-new/?pg=grafanacon-2023-day-2-recap-a-grafana-10-deep-dive-grafana-tempo-and-mimir-updates-home-automation-and-more&plcmt=in-text)。

### [如何用 Grafana Scenes 构建动态、可自定义的仪表盘](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)

在这场议程中，Grafana Labs 工程师 Bogdan Matei 与 Dominik Prokop 演示了 Grafana 10 的新特性 Scenes 如何改变他们构建 Grafana Cloud Application Observability 应用的方式。这个应用起初只是一个常规 Grafana 插件，提供若干为用户应用定制的仪表盘与面板，但 Grafana Scenes 把它提升到另一个层次，让团队能够构建具备更高灵活性与控制力的仪表盘体验。

「Scenes 是一个新库，它把大家喜爱的仪表盘功能开放给插件开发者，」Prokop 说。「Grafana Scenes 开箱即支持人们熟悉的东西，例如面板渲染与网格布局、数据查询与转换、变量与时间范围。只需几行代码，你就能把类仪表盘体验直接带进你的应用。」

在这场议程中，与会者了解了 Scenes 究竟如何简化「类仪表盘」应用的创建，让他们能更专注于自己想可视化的数据。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)。

### [Grafana 与 Tempo 2.0 如何让探索分布式 trace 更简单](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt)

Tempo 2.0 来了，还带来了全新的 TraceQL 查询语言！在这场议程中，与会者学习了如何最大化利用这个开源分布式追踪项目的最新大版本。

首先，软件工程师 Zach Leslie 分享了团队在超大规模运行 Grafana Tempo 以支撑 Grafana Cloud Traces 过程中学到的东西——以及如何把这些经验转化为运维者的最佳实践。

随后，Tempo 维护者 Joe Elliott 分享了用 TraceQL 查找并可视化「大海捞针」式 trace 的技巧，并解释了 Tempo 2.0 如何借助 Apache Parquet 与大规模并行处理来极快地回答查询。与会者带走了有助于写出更高效 TraceQL 查询的基础知识。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：**TraceQL** 是 Tempo 2.0 引入的、面向 trace 的查询语言，语法形态上刻意贴近 PromQL/LogQL 的直觉。它的核心是「按 span 的属性来筛整条 trace」，例如 `{ span.http.status_code >= 500 && resource.service.name = "api" }` 会返回**包含**这类 span 的完整 trace。文中提到的 **Apache Parquet** 是 Tempo 2.0 的底层存储格式——它按列存储并支持谓词下推（predicate pushdown），配合分片并行扫描，才能做到「不用把所有数据读一遍就能回答查询」。这也是为什么 Tempo 敢把「查询速度」当作卖点。

### [Grafana k6 如何帮你「打破」自己的 API 让它更强壮](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)

在这场议程中，SwissLife AG 软件架构师兼开发者社区负责人 Jose Luis Latorre Millas 解释了为什么定期「打破」自己的 API 是让它更强壮的最佳方式。

「打破你的 API 是发现软件中那些只有在生产环境才会暴露的问题的最佳方式，」Latorre Millas 说。「这是什么意思？如果你不用正确的方式测试——做压力测试或性能测试——你就不会发现某些类别的问题，或者会非常非常难发现。」

借助 Grafana k6 做性能测试，Latorre Millas 讨论了该看哪些指标、该测什么，以及把它做完的最佳实践。与会者学习了如何实现 k6 测试、针对托管在 Azure App Service 上的可测 API 运行它们、从简单的 k6 测试扩展为完整的性能测试，然后用 k6 Cloud 内置的可视化解读结果。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)。

### [Grafana 的新导航：一段用户体验、设计与持续改进之旅](https://grafana.com/about/events/grafanacon/2023/session/new-grafana-10-product-navigation/?pg=blog&plcmt=body-txt)

这场议程涵盖了 Grafana 导航的演进历程：从用户研究到设计再到发布。与会者深入了解了 Grafana Labs 工程师为提升新导航体验的可用性与可扩展性所采取的重要措施。

「相似的功能被归到一组，所以你可以快速在 Grafana OnCall 值班表、告警与事件之间切换，」Grafana Labs 工程经理 Yaëlle Chaudy 解释道。「导航还会记住你展开了哪些区块、没展开哪些，因此菜单能适应你的具体使用习惯。」

Chaudy 谈到了团队对持续改进与以用户为中心的设计的坚持，以及他们如何把这些努力结合起来，交付了 Grafana 10。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/new-grafana-10-product-navigation/?pg=blog&plcmt=body-txt)。

### [为什么 Grafana Mimir 对各种形态与规模的时间序列数据都前所未有地合适](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt)

自开源 TSDB Grafana Mimir 发布一年多以来，发生了很多事。在这场议程中，Grafana Labs 软件工程师 Felix Beuke 与 Ying Wang 梳理了主要进展——历史数据回填（backfill）、原生直方图、Helm chart 投入、内存与性能优化等——这些让 Mimir 既适合你的 DIY 项目，也适合工业级数据中心。

Beuke 与 Wang 还谈到了他们持续把 Mimir 与开源可观测性生态对齐的努力，并以原生 OpenTelemetry 摄取能力作为一个近期例证。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt)。

### [用 NASA Open MCT、Grafana Cloud 与 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)

在底层系统性能问题上，前端历来是坏消息的承受方：后端的修复刚刚落地，前端又把球门挪走了。使用 k6 与 k6-browser 这类工具，可以让你的前端性能工具链与后端性能保持同步，并与功能开发节奏一致。

在这场现场演示中，NASA Ames 研究中心 KBR Inc. 的 Web UI 测试工程师 John Hill 用 Grafana k6、k6-browser 与 NASA Open MCT 展示了如何把前端与后端性能建模工具结合起来。他详细讲解了前端性能建模策略，以让功能开发团队与性能测试保持同步。最后，他讨论了如何用 Grafana 与 k6 生态来确保 NASA Open MCT 这类关键任务应用的性能。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)。

### [用 Raspberry Pi 与 Grafana Cloud 入门家庭自动化](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)

家庭自动化的宇宙不断扩张，这场议程将帮你迈出小小的第一步：用几台智能设备——有些可能你家里已经有了——开始可视化并监控你的家。首席解决方案工程师 Navish Bahl 演示了他用 Raspberry Pi、Grafana Cloud、一套 Ring 家庭安防系统、一台 Ecobee 恒温器、两个智能插座（供电给电视）、一台家用路由器、一台 HP 打印机、一台 MacBook，甚至他妻子的血糖仪所实现的效果。他向与会者讲解了创建这些独特家庭自动化可视化所需的硬件前提，以及重要的架构考量。

「我带你从零开始搭建，一路走到拥有漂亮的 Grafana 仪表盘，」Bahl 对与会者说。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)。

### [用 Prometheus、Python 与 Grafana Cloud 做数据驱动的铁人三项训练](https://grafana.com/about/events/grafanacon/2023/session/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)

Toyota Racing Development 的高级 DevOps 工程师 Kyle Shelton 白天是工程师，业余时间是铁人三项选手，他深知 Grafana 的力量。他依靠数据驱动，在赛道上与赛道外都保持表现。

在这场议程中，Kyle 演示了他如何用生成式 AI 编写 Python 脚本，从 trainingpeaks 这类健身 API 拉取数据，以及如何用 Grafana Cloud 与 Prometheus 创建自定义仪表盘来监控自己的进度。他分享了利用 Grafana 可组合特性为个人与专业项目构建有用仪表盘的技巧。

无论你是老练的运动员还是刚刚起步，这场议程都一定能让你的仪表盘水平再上一个档。

---

## 总结

**关键结论**

- 系统吞吐约为每秒 30 万条消息，峰值约 7MB，从车辆到数据可供消费的平均延迟约 5 秒
- 与会者和讲者都在继续热议 Grafana 10 的发布——以及更多内容
- 所有 GrafanaCON 2023 议程也都会提供按需回放

*（本段由正文结构与核心要点自动整理。）*
