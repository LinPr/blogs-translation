# GrafanaCONline 2022 第四天回顾：Grafana Labs 技术文档、用 Grafana Cloud 做公民科学、用 Grafana k6 做负载测试

> 原文标题：GrafanaCONline 2022 Day 4 recap: Grafana Labs technical docs, citizen science with Grafana Cloud, load testing with Grafana k6, and more
> 原文链接：https://grafana.com/blog/grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more/
> 发布日期：2022-06-21

---

## 核心要点

- GrafanaCONline 2022 于周五落幕，全部场次录播从 6 月 21 日（周二）起开放点播。
- 技术文档专场由 Fiona Peers Artiaga、Jack Baldry、Eve Meelan 讲解文档改进、反馈渠道与社区可用工具。
- DesignSpark 用基于 Raspberry Pi 的开源传感器套件监测颗粒物、挥发性气体与二氧化碳，靠 Grafana Cloud 收集并公开数据。
- Grafana k6 已有 50 多个扩展，覆盖 Kubernetes 环境准备、数据库专项压测、向 Kafka 灌事件、把压测指标推到各类可观测性平台。
- KCB Bank Uganda 的监控从 Excel 表格起步，自研工具只覆盖了 55% 的需求，改用 Grafana 后交易服务监控改进 96%。
- Optum 的页面必须在 3 秒内加载完成，其监控用 Grafana Enterprise 加上 Datadog、New Relic、Splunk 等企业数据源插件做从页面到基础设施的分层视图。

## 导读

这是 GrafanaCONline 2022 第四天的会议纪要，一行一场，每场都带点播链接。它本身没有技术深度，价值在于信息密度：你可以从这 9 个场次里挑出与自己相关的那个，直接跳到录播。文中同时附了几场其他天的摘要——Apeel Sciences 的食品保鲜流程监控、Cisco Live 的 28,000 人会场网络、Medallia 的统一可观测性界面——作为选片参考。

---

[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 已于周五落幕，压轴环节的场次覆盖了 Grafana Labs 技术文档的重要变化、[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 在行动主义工程项目中的角色，以及用 [k6](https://k6.io/) 做负载测试的好处。此外还有一个来自东非的成功案例：一家大型银行转向基于 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 的业务监控系统，客户满意度和营收都有提升。

感谢所有参与者，也感谢在这四天里收看演讲的每一位。错过了？好消息是：你仍然可以[注册](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)，以便在录播开放时收到通知——所有场次录播将从明天，也就是 6 月 21 日周二起可点播。

如果你没能看 GrafanaCONline 2022 第四天的直播，这里是错过的内容。（如果你还没补上其他天的亮点，我们也附了几场值得一看的场次。）

## [What's up, Docs? 全新升级的 Grafana 文档一览](https://grafana.com/go/grafanaconline/2022/grafana-documentation-improvements/?pg=blog&plcmt=body-txt)

Grafana Labs 的技术写作团队在过去一年里花了大量精力改进公司各处的文档。团队的三位成员——Fiona Peers Artiaga、Jack Baldry 和 Eve Meelan——讨论了开发与反馈渠道，以及面向社区的工具与资源。他们还讲了你可以如何提供反馈、帮助我们改进文档。毕竟，一套丰富的文档对项目的成功至关重要。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-documentation-improvements/?pg=blog&plcmt=body-txt)以获取点播。

## [用公民科学与 Grafana Cloud 推动改善全球空气质量的行动主义工程](https://grafana.com/go/grafanaconline/2022/design-spark-air-quality-monitoring-use-case/?pg=blog&plcmt=body-txt)

DesignSpark 是知名 RS Components 集团旗下的品牌，是一个面向设计工程师的全球平台，拥有 120 万会员。通过其 Activist Engineering 计划，DesignSpark 旨在帮助教育、影响、推广并赋能设计工程师，让他们以更可持续的方式思考和设计。

在这场演讲中，DesignSpark Experience 负责人 Pete Wood 介绍了该品牌的空气质量项目：围绕一套基于 Raspberry Pi 的开源传感器套件展开，人们可以用它监测颗粒物、挥发性空气化合物和二氧化碳，然后尝试解决自己发现的问题。他重点展示了一些专业创客/设计工程师使用这套套件的酷炫方式，并解释了 DesignSpark 为什么依赖 Grafana Cloud 来收集、可视化和共享项目数据。原因包括：快速搭建、低成本、时序数据库，以及想要「非常棒」的 dashboard。

## [Grafana k6：不受限制的测试](https://grafana.com/go/grafanaconline/2022/demo-load-testing-with-k6/?pg=blog&plcmt=body-txt)

如今，随着软件变得越来越分布、越来越复杂，性能测试正在往开发生命周期的更早阶段迁移。这意味着开发者和测试工程师必须能把自动化测试快速接入自己的工作流。

Grafana Labs 的开发者布道师 Paul Balogh 和 Nicole van der Hoeven 在这场演讲中概述了负载测试工具 Grafana k6 的可扩展性。它有一个包含 50 多个扩展的生态，其中包括：为部署在 Kubernetes 上的应用准备环境；针对后端数据库做专项负载测试；通过向 Kafka 或基于队列的系统发布事件来模拟负载；把负载测试指标发布到各类可观测性平台。两人还演示了几个扩展，展示为满足自己的需求扩展 k6 有多容易。

> 💡 **译注**：k6 的扩展机制值得单独理解一下。脚本层是 JavaScript（ES6 模块），跑在 Go 写的运行时里，但**扩展不是运行时加载的插件，而是编译期链接进去的 Go 模块**——通过 `xk6 build` 把选定的扩展和 k6 主程序一起编译成单个二进制。这条设计选择直接决定了它的形态：你没法像 Grafana 装面板插件那样在 UI 里装一个 k6 扩展，但换来的是一份可复现、无运行时依赖的压测二进制，可以直接塞进 CI 流水线。50 多个扩展里有一大半是社区贡献的，原因也在这里：加扩展只需要实现 Go 接口，不需要改 k6 核心。

## [KCB Bank Uganda 用 Grafana 提升服务可用性，并拿到了可扩展的工具](https://grafana.com/go/grafanaconline/2022/kcb-bank-monitoring-automation-use-case/?pg=blog&plcmt=body-txt)

2019 年，东非大型银行 KCB Bank Uganda 把交易系统从肯尼亚内罗毕的数据中心迁移到了乌干达坎帕拉的数据中心。这次变更的目标是提升系统可靠性、更快解决问题，并满足新的监管要求。

在这场演讲中，KCB 的系统与软件工程师 Fauzi Lutaaya 讲述了这家银行如何从用电子表格监控系统（显然不适合准确汇报服务状态或发现服务停机），到从零开发监控工具（最终只覆盖了所需能力的 55%），再到借助 Grafana 采用最先进的能力。他讨论了他们在 Grafana 里搭建的一些关键特性，比如预警 dashboard 和告警。结果是，这家银行的交易服务监控改进了 96%，服务可用性保持稳定，营收也有所增长。Lutaaya 说，银行现在已准备好按需扩展，并把 Grafana 扩展到新的主机和服务上。

[注册](https://grafana.com/go/grafanaconline/2022/kcb-bank-monitoring-automation-use-case/?pg=blog&plcmt=body-txt)以获取点播。

**也别忘了看看这几场同样精彩的 GrafanaCONline 2022 场次：**

## [Apeel Sciences 如何用 Grafana 优化处理流程、减少食物浪费](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)

农业科技公司 Apeel Sciences 的使命是与自然合作，减少食物浪费，为所有人创造丰盛。它有一系列植物提取的涂层，用于新鲜水果和蔬菜，帮助强化表皮、延缓腐坏。在这场演讲中，你会看到这家公司如何利用 Grafana 的低代码平台，实时监控全球各地的食品处理流程，并在分散的运营团队之间建立协作。

[注册](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)以获取点播。

## [28,000 人、2300 个无线接入点、650 台网络交换机，还有超大 dashboard：Grafana 如何为 Cisco Live 提供数据可见性](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)

每年，Cisco Live 会在美国聚集超过 28,000 名参会者、在欧洲聚集 17,000 名，办一场为期一周的活动，包含培训、新产品发布、现场实验室、主题演讲、合作伙伴产品展示、娱乐活动——以及超过 2,300 个无线接入点和 650 台网络交换机。

在这场演讲中，Cisco 杰出工程师、网络运营中心（NOC）负责人 Jason Davis 解释了公司如何把 Cisco 的商业管理产品与开源方案结合，收集网络统计数据并展示关于这场大会的有趣指标，以及 Grafana 在可视化跨网络、无线、计算、存储和参会者指标的可观测数据与 instrumentation 中扮演的重要角色。

[注册](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)以获取点播。

## [Optum 如何用 Grafana Enterprise 端到端查看其医疗健康网站](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)

Optum 的 portal 监控团队只有不到 3 秒的时间来加载一个页面，否则就会在其医疗健康网站上流失客户，客户满意度评分也会受损。在这场演讲中，Optum 的 Mark Smith 展示了他们团队如何使用 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 以及多种[企业数据源插件](https://grafana.com/grafana/plugins/?enterprise=1&pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)（Datadog、New Relic、Elasticsearch、ServiceNow、Splunk 等）来做这个项目：从用户体验（页面层）一路看到基础设施层，并用 Grafana 可视化各种性能指标。

[注册](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt)以获取点播。

## [Grafana Labs 黑客松展示：Doomfana、实时无人机追踪，以及一个地理空间感知数据的面板插件](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)

三个 Grafana Labs 团队分享了他们从今年[全公司黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=blog&plcmt=body-txt)中诞生的精彩项目 demo。看视频可以了解如何在 Grafana 上跑 Doom（然后把这篇[博客](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt)存进书签）；利用 Grafana Live 做实时[无人机追踪与管理](https://grafana.com/blog/2022/02/09/real-time-drone-tracking-and-management-with-grafana/?pg=blog&plcmt=body-txt)；以及一个用于富化地理空间感知数据的面板插件。

[注册](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt)以获取点播。

## [Medallia 的集中式可观测性之旅：由 Grafana dashboard 把一切串起来](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=grafanaconline-2022-day-4-recap-grafana-labs-technical-docs-citizen-science-with-grafana-cloud-load-testing-with-grafana-k6-and-more&plcmt=in-text)

体验管理公司 Medallia 通过不同类型的交互捕获反馈信号——人工、虚拟、视频和社交媒体——并从中获得洞察。在这场演讲中，Medallia 性能与可观测性工程（POE）团队的成员讨论了他们把 Grafana（搭配 Grafana Loki）作为唯一的可观测性用户界面的决定，并解释了为什么这件事收益如此之大。

[注册](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=blog&plcmt=body-txt)以获取点播。

GrafanaCONline 2022 全部场次的完整列表在[这里](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)。

---

## 总结

- **这是一份选片索引，不是技术文章**。9 场各有独立的点播入口，先扫小标题再决定看哪一场，比从头读更快。
- **文档专场值得优先看**。Grafana Labs 用一年时间重构了全公司文档，讲的是反馈渠道和社区可用工具——这类内容在其他会议上很少讲，且对写文档的人直接可用。
- **k6 的 50 多个扩展是理解它定位的关键**。它不是单纯的 HTTP 压测器，而是可以给 Kubernetes 应用准备环境、给数据库做专项压测、往 Kafka 灌事件、把指标推到任意可观测性平台的可编程测试运行时。
- **两个数字最值得记**：KCB Bank Uganda 自研监控只覆盖 55% 需求、改用 Grafana 后交易服务监控改进 96%；Optum 的页面加载预算只有 3 秒。前者说明「自研监控」的真实成本，后者说明性能预算如何直接转成告警阈值。
- **统一 UI 是被反复提到的收益**。Medallia 把 Grafana（配 Loki）定成唯一可观测性界面，Optum 用企业数据源插件把 Datadog、New Relic、Splunk 等拉进同一块玻璃面板——两者的动机是同一个：减少在不同工具间跳转的认知开销。
