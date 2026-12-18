# GrafanaCONline 2022 第三天回顾：Grafana 9 的告警、Loki 的新进展、漂亮的 dashboard，还有更多

> 原文标题：GrafanaCONline 2022 Day 3 recap: Alerting in Grafana 9, Loki developments, dashing dashboards, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-2022-day-3-recap-alerting-in-grafana-9-loki-developments-dashing-dashboards-and-more/
> 发布日期：2022-06-18

---

## 核心要点

- Grafana 统一告警（unified alerting）基于 Prometheus 多维标签数据模型，**一条告警规则可以产生多条通知**；Grafana 9 扩展了通过 Terraform、API 等方式创建告警的能力，以便配置多联系点、多数据源。
- Torqata 用 Grafana 统一告警搭建面向轮胎行业的客户数据健康「记分卡」，把自动化客户接入流程跑通，缩短上线时间，并能按客户、供应商、应用三个维度看数据质量。
- Loki 四年间的主要进展是**新存储层与新存储 schema、simple scalable 部署模式、更多日志来源接入**；维护者还给了用 LogQL 加速查询的最佳实践。
- Fuelics 选择 Loki 作为可观测性核心组件的原因是「与部署方式无关」且足够灵活；他们用 Loki 解析传感器日志、调整时间戳。
- Formula 1 每辆车有 **300 个传感器**，每秒产生约 **110 万**个遥测数据点，每个比赛周末约产生 **160 TB** 数据；Microsoft 用 Azure Data Explorer（ADX）加 Grafana 做近实时分析。
- Medallia 把 Grafana 与 Grafana Loki 当作唯一可观测性界面，关键原因是团队已在用 Grafana 看指标、熟悉 PromQL 因此上手 LogQL 的学习曲线极小。

## 导读

这是 GrafanaCONline 2022 第三天的议程回顾，也是这三天里「工作流」味道最重的一天：告警怎么配、告警怎么变成业务系统的一部分、日志怎么在规模和延迟之间取舍、dashboard 的 UX 为什么值得单独讲一场。与前两天偏产品发布不同，这一天的案例都在回答「真实组织里这套东西怎么落地」——从轮胎行业的数据质量记分卡，到电池供电的 NB-IoT 传感器，再到 F1 车队每周末 160 TB 的遥测数据。读完你大概能看出：Grafana 栈在 2022 年卖的已经不是「能画图」，而是「不同信号能落在同一块面板上」。

---

GrafanaCONline 2022 依旧势头强劲，今天的演讲覆盖了 [Grafana 9](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 中的告警、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的进展，以及几个出色的 Loki 用例。此外还有一场演讲讲如何构建一个使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的 F1 遥测分析方案，以及大量关于 dashboard 的讨论。

你依然可以[免费观看 GrafanaCONline 2022 直播](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)，收看今天的精彩演讲阵容；也可以注册以便在 GrafanaCONline 于 6 月 17 日结束后收到全部会议录播的点播通知。

如果你没能看全 GrafanaCONline 2022 第三天，下面是你要点。

## [Grafana 9 中的告警：有什么新东西、改进了什么](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)

Grafana 的统一告警提供了一些目前最强大的告警能力。得益于 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 多维的、基于标签的数据模型，一条统一一致的告警规则就能产生多条通知。

在这场演讲中，Grafana Labs 的 Farhan Manjiyani 和 Gilles De Mey 展示了我们为 Grafana 9 的统一告警所做的一些重大改进，比如扩展创建告警的方式（Terraform、API 等），让配置多联系点、多数据源的告警变得更容易。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Grafana 统一告警如何支撑 Torqata 的数据健康记分卡系统](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt)

在如何利用数据、以及从数据中获取洞察来驱动效率这件事上，轮胎行业的思路相当陈旧。结果就是产能过剩与不足、产品分销、物流等方面都存在各种问题。Torqata 是一家服务于轮胎和汽车行业的分析软件公司，正着手改变这一现状。公司的目标是摄取、处理并评估来自大量销售终端（POS）系统的数据，从而向行业伙伴提供 SaaS 方案与分析能力。

Torqata 工作中一个关键部分，是能够理解客户数据的健康状况，因此公司需要一个可伸缩、健壮、易扩展（extensible）的「记分卡」系统，既能理解已有的数据源，也能发现新的数据源。在这场演讲中，Torqata CTO AJ Pryor 和首席数据工程师 Marie-Claire Kore 讨论了 Grafana 的统一告警如何在 Torqata 的自动化客户接入记分卡中扮演特殊角色。借助 Grafana，公司缩短了客户上线时间；按客户、供应商和应用提供了数据质量的全景视图；并帮助快速发现和定位数据质量问题的修复目标。Pryor 还重点讲了他们过去一年踩过的坑和总结的最佳实践。

[注册](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Grafana Loki：通往更大规模、更低延迟的日志之路](https://grafana.com/go/grafanaconline/2022/grafana-loki-recent-developments-and-features/?pg=blog&plcmt=body-txt)

过去四年里，Grafana Loki——「像 Prometheus，但是为日志而生」——已经成长起来，在性能、易用性以及与更多日志源的互操作性上都有大量改进。在这场演讲中，Loki 维护者 Owen Diehl 和 Cyril Tovena 讨论了近期最重要的若干进展，包括新的存储层与存储 schema、simple scalable 部署模式，以及从不同来源向 Loki 发送日志的新方式。他们甚至分享了用 LogQL 加速查询的最佳实践。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-loki-recent-developments-and-features/?pg=blog&plcmt=body-txt)以获取点播观看权限。

> 💡 **译注**：Loki 的「新存储层 + 新 schema」值得单独说一下为什么重要。Loki 早期把索引存在单独的后端里，索引规模会随标签基数膨胀，是运维里最容易出事的部分；后续的 TSDB 索引与 index-shipper 设计，把索引也变成按周期写入对象存储的不可变块，等于让单集群能扛的日志量抬了一个量级。而 simple scalable 部署模式解决的是「不想为了跑 Loki 就上 Kubernetes」——把组件压到 read/write/backend 三个角色，几百 GB 到几 TB 一天的日志量不必再上微服务模式。

## [用 Grafana 与 Grafana Loki 监控电池供电的 NB-IoT 传感器](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)

总部位于雅典的 Fuelics PC 是一家研发公司，制造、部署并运营面向工业与智慧城市应用的电池供电窄带物联网（NB-IoT）传感器装置。该公司开发的设备用于储罐液位监控、水流量测量和停车位容量等场景。

在演讲中，Fuelics 云与平台负责人 Ioannis Nikolaou 与运维工程师 Marios Klavdianos 介绍了电池供电超声波 NB-IoT 传感器的基础知识与优势，并解释了数据如何从边缘传到云端。这些传感器采集设备可观测性所需的关键数据——设备健康（温度与电池寿命）、设备所在位置的网络状态，以及传感器测量值。Nikolaou 解释说，他们选择 Grafana Loki 作为可观测性核心组件，是因为他们在找一种与部署方式无关、同时足够灵活以支撑业务需求的信息采集方式。随后他重点介绍了 Loki 中他们觉得最有用的功能，比如解析传感器日志、调整时间戳。Klavdianos 接着分享了一些公司的 Grafana dashboard，他称其为「频繁检查传感器测量值是否正确、准确，以及整体观察每个传感器行为的非常有用的方式」。

[注册](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [漂亮 dashboard 的 UX 最佳实践](https://grafana.com/go/grafanaconline/2022/dashboard-ux-best-practices/?pg=blog&plcmt=body-txt)

来自 Grafana 用户体验团队的 Joe Kim、Pauric O'Callaghan 和 Leah Ujda 分享了如何运用若干关键的 UX 研究与设计活动的心得——其中一些就实际用在 Grafana Labs 自己的产品设计与开发中——这些活动能帮你确认自己确实满足了用户需求，并为他们提供有用、令人愉悦的体验。

[注册](https://grafana.com/go/grafanaconline/2022/dashboard-ux-best-practices/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [用 Microsoft Azure Data Explorer（ADX）和 Grafana Cloud 做 Formula 1 遥测分析](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=blog&plcmt=body-txt)

你知道 Formula 1 是数据驱动程度最高的运动之一吗？据 Microsoft 负责 Azure Data Explorer（ADX）的高级产品经理 Anshul Sharma 说，每辆 F1 赛车装有 300 个传感器，每秒产生约 110 万个遥测数据点。每个比赛周末大约产生 160 TB 数据。这些数据不仅能让车队了解赛车和车手表现如何，也是他们分析过往比赛、持续改进的最佳途径。

在演讲中，Sharma 讲解了如何选择并搭建一套由 ADX（一个支持近实时流式处理的时间序列交互式分析平台）与 Grafana 组成的技术栈，来监控 F1 遥测数据从摄取一直到工程师 dashboard 的全过程。他用一款竞速电子游戏做了演示，展示在 Grafana 里以近实时方式分析比赛数据是什么样子，并深入解释了为什么 Grafana 对于需要可视化遥测数据的比赛工程师或车队经理来说是理想选择。Sharma 还展示了跟踪赛车、车手、比赛等信息的 dashboard 面板。最后他举例说明了零售、医疗健康、安全等其他近实时分析场景也可以采用类似的技术栈。

[注册](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Medallia 走向集中式可观测性的旅程中，Grafana dashboard 把一切统合起来](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=blog&plcmt=body-txt)

Medallia 是体验管理领域的先驱与市场领导者。公司通过捕捉人与人、虚拟、视频和社交媒体等不同类型的交互中的反馈信号来获取洞察。

近年来，随着 Medallia 公司规模增长、摄入数据增多，公司内部各个工程团队为可观测性的不同支柱各自构建了互不相通的方案。结果？不必要的混乱与复杂度。在这场演讲中，Medallia 性能与可观测性工程（POE）团队的成员——该团队成立于 2020 年，目的就是把一切理顺——讨论了为什么他们选择 Grafana 和 Grafana Loki 作为唯一的可观测性用户界面。两个关键原因是：团队已经在用 Grafana 看指标，而熟悉 PromQL 意味着上手 LogQL 的学习曲线极小。「能让指标、日志和追踪出现在同一块 dashboard 上，就是我们一直追求的金标准，」Medallia 高级经理 David Howard 说。「Loki 赢了。」如今，他们的排查工作被简化了，也能向工程管理层交付过去无法提供的洞察。

[注册](https://grafana.com/go/grafanaconline/2022/medallia-centralized-observability-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## 别错过今天的 GrafanaCONline 2022 演讲！

[What's up, Docs? A look at the new and improved Grafana Labs technical documentation](https://grafana.com/go/grafanaconline/2022/grafana-documentation-improvements/?pg=blog&plcmt=body-txt)

8:00 PDT、17:00 CEST、15:00 UTC，讲者：Grafana Labs 的 Fiona Peers Artiaga、Jack Baldry 和 Eve Meelan

[Inspiring activist engineering to improve global air quality with citizen science and Grafana Cloud](https://grafana.com/go/grafanaconline/2022/design-spark-air-quality-monitoring-use-case/?pg=blog&plcmt=body-txt)

8:30 PDT、17:30 CEST、15:30 UTC，讲者：DesignSpark Experience 的 Pete Wood

[Grafana k6: Testing without limits](https://grafana.com/go/grafanaconline/2022/demo-load-testing-with-k6/?pg=blog&plcmt=body-txt)

9:00 PDT、18:00 CEST、16:00 UTC，讲者：Grafana Labs 的 Paul Balogh 和 Nicole van der Hoeven

[With Grafana, KCB Bank Uganda improved service uptime and has the tools to scale](https://grafana.com/go/grafanaconline/2022/kcb-bank-monitoring-automation-use-case/?pg=blog&plcmt=body-txt)

9:30 PDT、18:30 CEST、16:30 UTC，讲者：KCB Bank 的 Fauzi Lutaaya

完整 GrafanaCONline 2022 日程见[这里](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)。

另外别忘了，活动期间你可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。加入 #grafanacon 频道。

---

## 总结

- **统一告警的核心不是「规则」，而是「多对多」**：一条基于标签的规则可以打到多个联系点、跨多个数据源，所以 Grafana 9 才要补上 Terraform 与 API 这类可编程创建方式——靠 UI 手点根本管不住规模。
- **Loki 的能力边界在往上抬**：新存储层与 schema 换来更大规模，simple scalable 模式换来更低的部署门槛，两者一起才让「像 Prometheus 一样，但是给日志」这句话在小团队也成立。
- **选型的真实理由往往很土**：Fuelics 选 Loki 是因为「与部署方式无关」，Medallia 选它是因为「PromQL 到 LogQL 学习曲线小」，都不是因为功能列表比较。
- **UX 是被当成工程问题对待的**：单独一场 dashboard UX 演讲，说明「图能画出来」和「人看得懂」之间有明显距离，后者需要研究方法而不是审美偏好。
- **F1 那组数字是最好的量级参照**：300 个传感器 × 每秒 110 万点 × 每周末 160 TB，这类数据量下「先存下来再说」不可行，ADX 这类分析引擎与 Grafana 的组合才有意义。
