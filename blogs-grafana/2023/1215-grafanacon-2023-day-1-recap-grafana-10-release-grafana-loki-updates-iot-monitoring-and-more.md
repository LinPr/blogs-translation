# GrafanaCON 2023 第一天回顾：Grafana 10 发布、Grafana Loki 更新、IoT 监控等

> 原文标题：GrafanaCON 2023 Day 1 Recap: Grafana 10 release, Grafana Loki updates, IoT monitoring, and more
> 原文链接：https://grafana.com/blog/grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more/
> 发布日期：2023-06-14

---


## 核心要点

- 在这场议程中，Sentry CEO Bertrand Martin 分享了 Grafana 如何帮助公司把数据中心用电量降低 15%
- 从 IoT 监控到绿色 IT，GrafanaCON 2023 的第一个完整日程覆盖了很广的领域
- 团队成功把机房温度从 18°C 提升到 27°C，同时仍维持最佳运行条件，从而带来显著的节能效果
- 如果你没来得及看 GrafanaCON 2023 第一天，这里快速回顾一下你错过了什么
- 周二上午的主题演讲标志着 GrafanaCON 2023 正式开始，直播地点正是 Grafana 的诞生地斯德哥尔摩

## 导读

从 IoT 监控到绿色 IT，GrafanaCON 2023 的第一个完整日程覆盖了很广的领域。（全文分 1 个小节展开。）

---

一切从[主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)开始：Grafana Labs CGO、联合创始人、Grafana 的创造者 Torkel Ödegaard 与工程总监 Mihaela Maior 一起，正式揭晓了我们的最新大版本 [Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more&plcmt=in-text)。Grafana Labs CEO、联合创始人 Raj Dutt 与联合创始人 Anthony Woods 也登台展示了一些[令人兴奋的 Grafana Cloud 新公告](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more&plcmt=in-text)。

但精彩不止于此。一系列线上直播议程覆盖了 Grafana Loki 与 Grafana Agent 的最新更新、Grafana Pyroscope 的项目路线图细节，并展示了社区成员用 Grafana 仪表盘监控其最关键数据源的独特创意方式——甚至包括外太空里的数据源。

如果你没来得及看 GrafanaCON 2023 第一天，这里快速回顾一下你错过了什么。你也可以[按需获取议程录像](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)。

### [开幕主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)

周二上午的主题演讲标志着 GrafanaCON 2023 正式开始，直播地点正是 Grafana 的诞生地斯德哥尔摩。Raj Dutt 回顾了过去一年的开源进展，公布了首届 [Golden Grot 社区仪表盘大奖](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more&plcmt=in-text)的得主，并预览了 Grafana 与 Grafana Cloud 的后续规划。随后 Torkel Ödegaard 与 Mihaela Maior 揭晓了 Grafana 10 中一些最新可用的功能。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)。

### [用 Grafana 与 Libre Space Foundation 追踪卫星](https://grafana.com/about/events/grafanacon/2023/session/satellite-tracking-dashboards-at-libre-space-foundation/?pg=blog&plcmt=body-txt)

Libre Space Foundation 是一个为非营利组织，为太空任务开发并支持开源技术。在这场议程中，LSF 核心贡献者 Patrick Dohmen 讲述了 SatNOGS——最大的开源卫星地面站网络——如何使用 Grafana 仪表盘帮助科研与学术团队识别、追踪他们的卫星并利用采集到的数据。Grafana 仪表盘是社区的关键连接点，Patrick 展示了你也可以如何用 Grafana 参与到「猎星」行动中。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/satellite-tracking-dashboards-at-libre-space-foundation/?pg=blog&plcmt=body-txt)。

### [Loki 的新 TSDB 索引如何与 Grafana 配合，提升性能、降低成本](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)

在这场议程中，Grafana Loki 贡献者 Kavi Kanagaraj 与 Travis Patterson 探讨了团队把 Grafana Cloud Logs（Grafana Labs 全托管的 Loki-as-a-service 产品）全部切换到 Loki 新 TSDB 索引之后，在成本与性能上看到的改进。

「TSDB 索引格式给我们带来一个非常好的特性——它实际上就是为类似 Loki 的数据模型而构建的，」Kanagaraj 在议程中解释道。「也就是说，进入 Loki 索引的一切内容——基本上就是所有标签、键值对——TSDB 正是为此目的而生。所以用 TSDB，我们能尽可能高效地存储这些标签。」

Kanagaraj 与 Patterson 还讨论了 Grafana 中查询渲染方式的一些令人兴奋的新更新。剧透一下：等结果的时间更短了！

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：Loki 的「索引」只存**标签（label）到 chunk 的映射**，日志正文本身压缩后存在 chunk 里（通常落在对象存储）。所以一条 LogQL 查询是两段式：先用索引把「哪些 chunk 可能匹配 `{app="api", level="error"}`」筛出来，再去 chunk 里做真正的文本过滤（`|=`、`|~`）。TSDB 索引相比 Loki 早期的 bolt/cassandra/bigtable 等通用 KV 索引，优势在于它原生就按「series + label 键值」组织，不必再自行编码解码，因此索引更小、查询更快——这也是「提升性能、降低成本」的由来。

下图示意 Loki 从标签到日志正文的两段式查询路径：

```
  标签集 {app="api", namespace="prod", level="error"}
        │
        ▼
  ┌──────────────────┐        查询：{app="api"} |= "timeout"
  │   索引 index     │◀────── ① 用索引筛出候选 series / chunk
  │  label → chunk   │
  └────────┬─────────┘
           │ ② 定位 chunk
           ▼
  ┌──────────────────┐
  │ chunk（对象存储）│  ③ 在 chunk 内做文本过滤、解压、取时间窗
  └──────────────────┘
```

理解这个两段式结构很关键：索引只负责「缩小范围」，日志内容永远不在索引里，所以**标签的基数**直接决定了索引的体积与查询的选择性。

### [用 Grafana、k6 与 Prometheus 重塑 DHL Express 的 IT 与业务流程](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=blog&plcmt=body-txt)

在国际物流与航运公司 DHL 的瑞士分部（DHL Express Switzerland），传统的 IT 与业务支持既笨重、分散，又只能被动响应——相关成本还很高。在这场议程中，应用开发与集成负责人 Djamel Djedid 与首席架构师 Michael Lerch 讲述了：选择开源 Grafana 可观测性栈与 Prometheus，以及性能测试工具 Grafana k6，如何帮助 DHL Express Switzerland 把支持问题转化为巨大的业务与 IT 收益。

「Grafana 的可观测性栈确实带来了很多好处——更快解决问题、最小化整体处置工作量，而且还真正把我们的可观测性扩展到传统 IT 监控之外，」Djedid 对与会者说。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=blog&plcmt=body-txt)。

### [极客自建实验室：把 Grafana 搬到 LED 点阵屏上](https://grafana.com/about/events/grafanacon/2023/session/time-series-visualization-on-led-display/?pg=blog&plcmt=body-txt)

这场议程的开头，Grafana Labs 高级软件工程师 Kristina Durivage 向 GrafanaCON 与会者抛出一个有趣的问题：「如果我们想让最喜爱的数据以环境化的方式呈现，像欣赏一幅画那样欣赏它的美呢？」

随后，Durivage 与她的同事、Grafana Labs 首席软件工程师 Ed Welch 讲解了具体怎么做。这场议程面向真正的仪表盘爱好者，演示了如何构建一个 IoT 项目，把数据显示在一块由 esp32 驱动的 LED 点阵屏上。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/time-series-visualization-on-led-display/?pg=blog&plcmt=body-txt)。

### [用 Grafana 降低数据中心能耗：一个绿色 IT 的成功案例](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)

Sentry Software 的业务之一是为企业提供 IT 监控方案，公司自营一座数据中心。在这场议程中，Sentry CEO Bertrand Martin 分享了 Grafana 如何帮助公司把数据中心用电量降低 15%。

面对欧洲的能源危机，Sentry Software 决定借助 Grafana 与 OpenTelemetry 分析自身的能耗足迹，找出优化机会。团队成功把机房温度从 18°C 提升到 27°C，同时仍维持最佳运行条件，从而带来显著的节能效果。在这场议程中，与会者学到了如何复制 Sentry Software 的成功，去实现自己组织的可持续发展目标。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)。

### [用 Grafana Pyroscope 做持续剖析：开发者体验、火焰图等](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)

你听说了吗？Grafana Phlare 与 Pyroscope 正在合并，形成一个全新的开源持续剖析项目，名为 Grafana Pyroscope。在这场议程中，[项目负责人](https://grafana.com/blog/2023/03/23/meet-the-minds-behind-grafana-pyroscope-christian-cyril-dmitry-and-ryan/?pg=grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more&plcmt=in-text)分享了他们的理念：持续剖析如何改善开发者体验，帮助工程师更深入地理解自己的系统、快速定位并解决问题，最终更快交付更好的软件。

「有了持续剖析，你可以回到过去、走向未来，还能把不同时间段互相比较。这让它更加强大，」Grafana Labs 首席软件工程师 Christian Simon 解释道。「你能在不曾预期的地方发现资源消耗问题，从而更快地定位与调试它们。」

讲者还介绍了新项目的路线图与目前的进展，包括持续剖析数据库在性能与规模上的近期改进、Grafana 中剖析数据的火焰图可视化，以及 profile 采集的易用性提升。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)。

### [用 Grafana 打造高性能的数据文化](https://grafana.com/about/events/grafanacon/2023/session/how-high-performance-grafana-data-saves-millions/?pg=blog&plcmt=body-txt)

那么你正坐在 Grafana 前面。然后呢？Grafana 能做的远不止提供可行动的洞察；它还能围绕这些数据以及由此产生的可行动洞察，营造一种高绩效文化。

「我非常想倡导一种可观测性策略与仪表盘设计：在你打开那张仪表盘的那一刻，就把重要的数据凸显出来，」Grafana Labs 解决方案工程师 Stephanie Closson 说。

在这场议程中，Closson 探讨了 Grafana 更柔软的一面：人们如何与数据互动、数据激发的好奇心，以及这种天然的好奇心如何为一种能省下数百万美元的高绩效文化奠定基础。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/how-high-performance-grafana-data-saves-millions/?pg=blog&plcmt=body-txt)。

### [用 Grafana Agent 扩展 Grafana 的「大帐篷」](https://grafana.com/about/events/grafanacon/2023/session/oss-telemetry-collector-grafana-agent/?pg=blog&plcmt=body-txt)

Grafana Agent 是为把指标、日志与 trace 数据发送到 Grafana 栈而构建的开源遥测采集器，让你能在 Grafana 仪表盘中可视化并关联所有分散的数据。正因如此，它是 Grafana「大帐篷」（big tent）理念的重要组成部分。

在今年晚些时候 Grafana Agent 1.0 发布之前，团队已推出 Grafana Agent Flow——一种配置 Agent 的新方式，它支持更快的迭代，并能轻松添加组件来处理不同的信号类型与厂商。在这场议程中，与会者了解了 Agent Flow，以及 Agent 团队正在采取的方法，以确保 Agent 无论面对何种厂商或平台，都是最佳的信号采集器。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/oss-telemetry-collector-grafana-agent/?pg=blog&plcmt=body-txt)。

### [NVIDIA 的威胁狩猎流程如何用 Grafana 与 Loki 做大规模日志分析](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)

作为 GPU 与 AI 软硬件领域的领先厂商，NVIDIA 的安全团队开发了一套强大的威胁检测系统（TDS），用于大规模分析安全日志以发现恶意活动。团队依赖 Grafana 与 Grafana Loki 提供一个健壮的平台，用来分析不同数据类型，从而快速识别并响应任何可疑活动。

在这场议程中，NVIDIA 高级软件工程师 Singh Hora 与 Pradeep Thalasta 讨论了 NVIDIA Grafana-Loki 栈的当前架构，并分享了为规模与多租户而部署、管理该栈的最佳实践。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)。

### [ESnet 如何构建 Grafana 插件来可视化网络数据](https://grafana.com/about/events/grafanacon/2023/session/visualize-telemetry-data-at-berkeley-national-lab-esnet/?pg=blog&plcmt=body-txt)

位于伯克利国家实验室的 ESnet（Energy Sciences Network）是一条为支撑科学研究而建的高性能网络骨干，让科学家无需担心距离与位置就能协作与研究。为了确保网络尽可能顺畅运行，ESnet 团队用 Grafana 可视化并理解其 Stardust 环境中采集的遥测数据，从而预测容量需求、轻松查看基础设施上的流量高峰。团队还构建了若干针对 ESnet 网络分析用例的可视化，并贡献给 Grafana 社区：Sankey Diagram、Slope Graph、Bump Chart、Chord Diagram 与 Matrix 面板。

「我们很喜欢很多内置的 Grafana 可视化，但也有一些场景我们希望略有不同——而我们在写自己的可视化上取得了一些成果，」ESnet 网络软件工程师 Andy Lake 说。

在这场议程中，Lake 与同事、同为工程师的 Katrina Turner 和 Dan Doyle 一起探讨了 ESnet 为什么需要这些新可视化、他们如何构建，以及社区中其他人如何使用它们。团队近期部署了 Grafana Enterprise，因此也谈到了未来的工作，包括利用新的授权与团队功能，在单一实例上为 ESnet 用户提供定制化的登录与仪表盘体验。

按需观看议程请[点击这里](https://grafana.com/about/events/grafanacon/2023/session/visualize-telemetry-data-at-berkeley-national-lab-esnet/?pg=blog&plcmt=body-txt)。

## GrafanaCON 2023 更多内容

不要错过接下来这些议程，它们聚焦 Grafana 10 的全部主要功能、Grafana k6 与 Grafana Mimir 的解读，以及从 NASA 到某位 Grafanista 的家庭安防系统等各种 Grafana 用例。

[深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)周三 6 月 14 日 07:00 PDT、16:00 CEST、14:00 UTC

[用 Grafana 栈监控 Daimler Truck 的高吞吐实时遥测数据](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)周三 6 月 14 日 08:00 PDT、17:00 CEST、15:00 UTC

[文档有什么新东西：改进、如何贡献等](https://grafana.com/about/events/grafanacon/2023/session/grafana-docs-whats-new/?pg=grafanacon-2023-day-1-recap-grafana-10-release-grafana-loki-updates-iot-monitoring-and-more&plcmt=in-text)周三 6 月 14 日 08:30 PDT、17:30 CEST、15:30 UTC

[如何用 Grafana Scenes 构建动态、可自定义的仪表盘](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)周三 6 月 14 日 09:15 PDT、18:15 CEST、16:15 UTC

[Grafana 与 Tempo 2.0 如何让探索分布式 trace 更简单](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt)周三 6 月 14 日 09:45 PDT、18:45 CEST、16:45 UTC

[Grafana k6 如何帮你「打破」自己的 API 让它更强壮](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)周三 6 月 14 日 10:15 PDT、19:15 CEST、17:15 UTC

[Grafana 的新导航：一段用户体验、设计与持续改进之旅](https://grafana.com/about/events/grafanacon/2023/session/new-grafana-10-product-navigation/?pg=blog&plcmt=body-txt)周三 6 月 14 日 11:00 PDT、20:00 CEST、18:00 UTC

[为什么 Grafana Mimir 对各种形态与规模的时间序列数据都前所未有地合适](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt)周三 6 月 14 日 11:30 PDT、20:30 CEST、18:30 UTC

[用 NASA Open MCT、Grafana Cloud 与 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)周三 6 月 14 日 12:00 PDT、21:00 CEST、19:00 UTC

[用 Raspberry Pi 与 Grafana Cloud 入门家庭自动化](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)周三 6 月 14 日 12:30 PDT、21:30 CEST、19:30 UTC

[用 Prometheus、Python 与 Grafana Cloud 做数据驱动的铁人三项训练](https://grafana.com/about/events/grafanacon/2023/session/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)周三 6 月 14 日 13:00 PDT、22:00 CEST、20:00 UTC

*每天结束时，按需议程录像都会发布在 [GrafanaCON 2023 活动页](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)上。另外，如果你想与其他 Grafana 社区成员线下交流，请报名参加一场 [GrafanaCON 2023 本地聚会](https://grafana.com/about/events/grafanacon/2023/local/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 在这场议程中，Sentry CEO Bertrand Martin 分享了 Grafana 如何帮助公司把数据中心用电量降低 15%
- 从 IoT 监控到绿色 IT，GrafanaCON 2023 的第一个完整日程覆盖了很广的领域
- 团队成功把机房温度从 18°C 提升到 27°C，同时仍维持最佳运行条件，从而带来显著的节能效果

**行文脉络**

- GrafanaCON 2023 更多内容

*（本段由正文结构与核心要点自动整理。）*
