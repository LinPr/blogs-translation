# GrafanaCONline 2022 第二天回顾：Grafana 9、Grafana Mimir、Grafana Tempo 演示，新黑客松项目，还有更多

> 原文标题：GrafanaCONline 2022 Day 2 recap: Grafana 9, Grafana Mimir, Grafana Tempo demos, new hackathon projects, and more
> 原文链接：https://grafana.com/blog/grafanaconline-2022-day-2-recap-grafana-9-grafana-mimir-grafana-tempo-demos-new-hackathon-projects-and-more/
> 发布日期：2022-06-17

---

## 核心要点

- Grafana 9.0 的四大支柱被明确列出：易用性、可视化、报表、安全；Torkel Ödegaard 的整场演示都是直接在 Grafana 里做的。
- Tempo 长期以来只能「按 trace ID 取回」，浪费了 trace 里自带的大量应用状态信息；这次公布的三个方向是：从 trace 派生指标（构建服务图）、基于 Apache Parquet 的列式存储、以及检索 trace 并派生指标的**新查询语言**。
- Theia Scientific 把 ML 模型部署到边缘计算设备做实时显微图像分析（Balena 管远程设备、Grafana 管应用控制与可视化），人工成本下降 **80%**，出结果时间从年/月/天压缩到**秒级**。
- Grafana Mimir 定位为面向 Prometheus 的开源分布式 TSDB，可扩展到 **10 亿活跃序列**以上，提供高可用、水平扩展、多租户、持久存储与长时间范围的高性能查询。
- Optum 的门户网站必须在 **3 秒**内加载完页面，否则就会流失用户、拉低满意度评分；他们用 Grafana Enterprise 加 Datadog、New Relic、Elasticsearch、ServiceNow、Splunk 等企业数据源插件做「从页面级用户体验一路到基础设施」的分层视图。
- 黑客松展示三个项目：让 Grafana 跑 Doom、基于 Grafana Live 的无人机实时追踪、以及地理空间数据增强的面板插件。

## 导读

这是 GrafanaCONline 2022 第二天的议程回顾，主线很清楚：Grafana 9.0 正式发布之后，团队紧接着用一整天的演示把「新版本能干什么」摊开讲。内容跨度从产品自身（Grafana 9 的搜索、导航、查询构建器）到三个后端（Mimir 的十亿级扩展、Tempo 从追踪仓库走向可分析的数据源），再到三个风格迥异的用户案例（科研显微图像、医疗门户性能、把身体成分秤接进 Grafana）。读完之后你大概能判断：2022 年年中，Grafana 栈想解决的是「数据进来了却只能按 ID 捞」的问题，而不是再堆一个可视化面板。

---

GrafanaCONline 2022 的热度继续攀升，又一天满满的演示，涵盖了 [Grafana 9](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的新功能与新特性。此外我们还了解到一台迷你街机如何变成 Grafana 显示屏；Grafana 如何变身健康追踪器；以及，没错，[Grafana 确实能跑 Doom](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt)。

你依然可以[免费观看 GrafanaCONline 2022 直播](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)，收看今天的精彩演讲阵容；也可以注册以便在 GrafanaCONline 结束后收到全部会议录播的点播通知。

如果你没能看全 GrafanaCONline 2022 第二天的精彩演讲，下面是你要点。

## [Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)

在 GrafanaCONline 2022 [开幕主题演讲](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)上 [Grafana 9.0 正式发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt)之后，Grafana 创造者、Grafana Labs CGO 兼联合创始人 Torkel Ödegaard 再次登台，展示 [Grafana 9.0](https://github.com/grafana/grafana) 里所有最新最强的功能。（他甚至把整场演示都做在了 Grafana 里面！）他与 Ivana Huckova、Giordano Ricci 一起，逐一讲了这个版本背后的四大支柱：易用性、可视化、报表和安全。

在这场 Grafana 9 演讲中，你会看到最新的搜索、导航与无障碍改进如何让监控、可观测性和数据可视化对更多用户更容易、更可及。可视化建议以及新的 Prometheus 与 Grafana Loki 查询构建器，会帮你构建更好、更有影响力的 dashboard。演讲还演示了命令面板（command palette）、全范围日志量（full-range log volumes）以及更多内容。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [用 Grafana 与机器学习做实时显微图像分析](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)

Theia Scientific 为那些在网络受限、时间受限的环境里使用光学、电子和 X 射线显微仪器做研究的科学家与工程师，提供[实时图像与数据分析自动化技术](https://grafana.com/blog/2022/04/29/how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/?pg=blog&plcmt=body-txt)。

在这场演讲中，Theia 的生产团队演示了如何把机器学习（ML）模型部署到边缘计算设备上做实时显微图像分析，用 Balena 做远程设备管理、用 Grafana 做应用控制与可视化。以 Grafana 应用形式打包的自定义面板插件和 dashboard，与基于容器的多服务架构结合，为使用电子显微镜的科学家和工程师提供了一个连贯、可定制的自动化图像分析平台。借助 Grafana，这个项目把人工成本降低了 80%，减少了所需的培训时间和操作专业门槛，并把交付无偏差结果的时间从数年、数月、数天压缩到几秒。

[注册](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [不管是十亿序列规模还是家用 IoT 项目，几分钟上手 Grafana Mimir](https://grafana.com/go/grafanaconline/2022/grafana-mimir-migrate-your-metrics-in-minutes/?pg=blog&plcmt=body-txt)

Grafana Mimir 是面向 Prometheus 的新[开源分布式 TSDB](https://github.com/grafana/mimir)，可把你的指标扩展到 10 亿活跃序列乃至更高。[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 提供高可用、水平扩展、多租户、持久存储，以及在长时间范围上的极快查询性能。在这场演讲中，项目维护者会演示如何上手 Mimir、几分钟内迁移你的指标，并介绍为保证 Mimir 易于运维所做的工程与文档工作。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-mimir-migrate-your-metrics-in-minutes/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [把电子设备改造成 Grafana 显示屏的新手指南](https://grafana.com/go/grafanaconline/2022/wix-electronics-hacking-to-display-grafana-dashboards-use-case/?pg=blog&plcmt=body-txt)

你永远不知道自己会从会议上带回家什么周边。在一次 Wix 内部会议上，员工们拿到了一台迷你街机，此后它一直在 Wix 基础设施团队负责人 Yonatan Mevorach 的桌上积灰。

疫情期间在家办公时，[Wix.com](http://Wix.com) 团队上线了一个新服务，Yonatan 需要盯住它的指标。问题在于，他家里没有像办公室那样专门放 Grafana dashboard 的第二块显示器。解决方案？Yonatan 决定把迷你街机改造成 Grafana 显示器。尽管他对电子、焊接、硬件折腾一窍不通，Yonatan 还是转型成了硬件黑客，做出了一台树莓派 Grafana 街机——他还分享了你该怎么复刻这套东西的技巧。开玩！

[注册](https://grafana.com/go/grafanaconline/2022/wix-electronics-hacking-to-display-grafana-dashboards-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [超越追踪的 Grafana Tempo：这么多数据我们拿来干什么？](https://grafana.com/go/grafanaconline/2022/grafana-tempo-new-distributed-tracking-features/?pg=blog&plcmt=body-txt)

从一开始，[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 就把自己定位成大容量、低成本的追踪存储。但它的局限在于只能按 ID 取回 trace。trace 本身富含关于应用状态的数据，而 Tempo 过去基本忽略了这些。今天，这一切改变了！

看这场演讲，你会看到一批新的 [Tempo OSS](https://github.com/grafana/tempo) 功能，它们深入挖掘这些数据，给你只有分布式追踪才能带来的应用洞察。你还能看到以下演示：

- 从 trace 派生指标，用来构建服务图并驱动新的 Grafana 可视化。
- 深入介绍即将推出的、基于 Apache Parquet 的列式格式，它将让用 Tempo 及其他工具做丰富的 trace 分析成为可能。
- 一种新的查询语言，用来检索 trace 并从中派生指标。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-tempo-new-distributed-tracking-features/?pg=blog&plcmt=body-txt)以获取点播观看权限。

> 💡 **译注**：「只能按 ID 取回」是可观测性里一个很典型的死胡同：你已经知道某次请求出错了，还需要从浏览器或日志里翻出那个 trace ID，才能把链路调出来。问题是你不知道 ID 的时候就完全没法用 trace 做探索式分析。从 trace 派生指标（如每个服务的调用次数、错误率、耗时分布），本质是把 trace 数据「降维」成可以用 PromQL 随便切的标签序列，服务图就是这么长出来的——这也是后来 Tempo 引入 metrics-generator 与 TraceQL 的动机。

## [Optum 如何用 Grafana Enterprise 端到端查看它的医疗健康网站](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt)

不到 3 秒。这是 Optum 门户监控团队加载一个页面、避免在其医疗健康网站上流失用户并拖累客户满意度评分所拥有的全部时间。

在这场演讲中，Optum 门户监控团队负责人 Mark Smith 展示了他的团队如何使用 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 以及多种[企业数据源插件](https://grafana.com/grafana/plugins/?enterprise=1&pg=grafanaconline-2022-day-2-recap-grafana-9-grafana-mimir-grafana-tempo-demos-new-hackathon-projects-and-more&plcmt=in-text)（Datadog、New Relic、Elasticsearch、ServiceNow、Splunk 等）来做这样一个项目：从用户体验（页面级）一路向下看到基础设施，把网站的不同性能指标在 Grafana 里可视化。Mark 还讲了技术能力和业务成功之间的直接相关性，以及他如何证明公司内部的技术投入带来了可观的价值。「如果你的客户满意度评分高，公司的财务表现就会更好，」Mark 说。

[注册](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Grafana 如何帮我变得更健康](https://grafana.com/go/grafanaconline/2022/physical-fitness-metrics-monitoring/?pg=blog&plcmt=body-txt)

既然你能用 Grafana 监控网站上的指标，为什么不把它用在自己身上的指标？高级软件工程师 Kristina Durivage 介绍了如何用一台体成分秤做一个 IoT 项目，把数据接入 Grafana 并展示出来，这样你就能跟踪自己朝任何健身目标前进的进度。

[注册](https://grafana.com/go/grafanaconline/2022/physical-fitness-metrics-monitoring/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Grafana Labs 黑客松展示：Doomfana、实时无人机追踪，以及一个地理空间数据面板插件](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt)

过去一年里，Grafana Labs 举办了[多次全公司范围的黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=blog&plcmt=body-txt)：用一周时间让 Grafanista 们释放创造力、跳出框框思考（但往往还是在面板里）。黑客松期间，来自全组织各处的 Grafanista 组队去发明、构建并解决与我们的产品、社区和业务相关的有挑战性的技术问题。在这场演讲中，三个团队分享了他们精彩的黑客松项目演示：

- Grafana 能跑 Doom 吗？当然能！（[Grafana 博客](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt)能为此写一篇报道吗？是的，我们写了。）
- 基于 Grafana Live 的实时[无人机追踪与管理](https://grafana.com/blog/2022/02/09/real-time-drone-tracking-and-management-with-grafana/?pg=blog&plcmt=body-txt)。
- 用于富化地理空间数据的面板插件。

[注册](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## 别错过今天的 GrafanaCONline 2022 演讲！

[Alerting in Grafana 9: What's new and improved](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt) 8:00 PDT、17:00 CEST、15:00 UTC，讲者：Grafana Labs 的 Farhan Manjiyani 和 Gilles De Mey

[How Grafana unified alerting powers Torqata's data health scorecard system](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt) 8:30 PDT、17:30 CEST、15:30 UTC，讲者：Torqata 的 Marie-Claire Kore 和 AJ Pryor

[Grafana Loki: The road to higher scales and lower latencies for logs](https://grafana.com/go/grafanaconline/2022/grafana-loki-recent-developments-and-features/?pg=blog&plcmt=body-txt) 9:00 PDT、18:00 CEST、16:00 UTC，讲者：Grafana Labs 的 Owen Diehl 和 Cyril Tovena

[Monitoring battery-operated NBIoT sensors with Grafana and Grafana Loki](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt) 9:30 PDT、18:30 CEST、16:30 UTC，讲者：Fuelics 的 Ioannis Nikolaou 和 Marios Klavdianos

[UX best practices for a dashing dashboard](https://grafana.com/go/grafanaconline/2022/dashboard-ux-best-practices/?pg=blog&plcmt=body-txt) 10:45 PDT、19:45 CEST、17:45 UTC，讲者：Grafana Labs 的 Joe Kim、Pauric O'Callaghan 和 Leah Ujda

[Formula 1 telemetry analysis with Microsoft Azure Data Explorer (ADX) and Grafana Cloud](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=blog&plcmt=body-txt) 11:15 PDT、20:15 CEST、18:15 UTC，讲者：Microsoft 的 Anshul Sharma

[On Medallia's journey to centralized observability, Grafana dashboards united it all](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=blog&plcmt=body-txt) 11:45 PDT、20:45 CEST、18:45 UTC，讲者：Medallia 的 David Howard、Vic Thomas 和 Anugrah Vijay

完整 GrafanaCONline 2022 日程见[这里](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)。

另外别忘了，活动期间你可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。加入 #grafanacon 频道。

---

## 总结

- **Grafana 9.0 的关键词是「降低门槛」**：搜索、导航、无障碍、可视化建议、Prometheus 与 Loki 查询构建器，都在把「会不会写查询」从使用 Grafana 的前置条件里拿掉。
- **Tempo 的方向转变最值得关注**：从单纯按 ID 取 trace，转向「从 trace 派生指标 + 列式（Parquet）存储 + 新查询语言」，等于承认了 trace 数据本身需要被聚合分析，而不只是被点查。
- **Mimir 的卖点是可运维性而非单纯规模**：10 亿活跃序列当然吓人，但维护者专门讲了为了让人「几分钟上手、几分钟迁移」所做的工程与文档投入。
- **用户案例的共同点是「延迟即业务」**：Theia 把出结果时间从年级压到秒级、Optum 的页面只有 3 秒预算、Cisco Live 现场靠 dashboard 看住几千台设备。
- **黑客松项目的信号价值**：Doom、无人机、地理空间插件看着是玩，但它们往往提前一两年试探了 Grafana 的扩展点（Live、面板插件、Grafana 应用打包）。
