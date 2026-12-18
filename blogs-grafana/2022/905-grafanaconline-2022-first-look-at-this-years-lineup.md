# GrafanaCONline 2022：抢先看今年的议程

> 原文标题：GrafanaCONline 2022: First look at this year’s lineup
> 原文链接：https://grafana.com/blog/grafanaconline-2022-first-look-at-this-years-lineup/
> 发布日期：2022-04-21

---

## 核心要点

- GrafanaCONline 2022 于 6 月 13–17 日举行，共 30 多场演讲，同时发布 Grafana 9.0。
- 官方场次覆盖 Grafana 9 深度解析、看板 UX 最佳实践，以及公司黑客松的三个项目展示（含把 Doom 跑进 Grafana）。
- 社区场次全部是落地案例：Dish Network 用 Grafana + Loki 监控地球站，Apeel Sciences 用 Grafana 优化果蔬涂层工艺。
- F1 案例的量级最惊人：每辆赛车 300 个传感器、每秒 110 万个遥测点、20 辆车同时在赛道，每个比赛周末产生 160 TB 数据。
- 另有两个非典型用法：Fuelics 用 Loki 看电池供电的 NB-IoT 超声波液位传感器，Torqata 用统一告警做数据健康度记分卡。

## 导读

这是一篇活动预告，但它同时是一份"Grafana 能用在什么地方"的清单。除了官方团队的 Grafana 9 新功能与看板 UX 分享，社区议程覆盖了航天地面站、农业科技、F1 遥测、城市级物联网和汽车行业 SaaS 五个完全不同的领域。读完你可以判断哪些场次与自己的场景最接近，也能从这些案例里看到 Grafana + Loki + 统一告警这套组合的边界在哪里。

---

休斯顿，我们有议程了！

[GrafanaCONline 2022 的完整议程](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)已经上线，这场我们年度最大的 Grafana 社区活动安排了 30 多场精彩演讲。除了发布 Grafana 9.0，GrafanaCONline 2022 还会带来来自全球社区的一些了不起的项目——从[太空中的 Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，到用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 分析 F1 赛车的遥测数据，再到部署在全美众多销售终端系统上的 [Grafana 统一告警](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafanaconline-2022-first-look-at-this-years-lineup&plcmt=in-text)。

GrafanaCONline 2022 将于 6 月 13 日启程，持续到 6 月 17 日。先来看看我们将在 Grafana 宇宙里探索什么。

## 来自 Grafana Labs 团队

### [深入解析 Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)

第一批看到 Grafana 最新大版本更新内容的人里就有你。项目维护者将现场演示这个你最爱的可视化与看板工具的新功能、新特性和各项改进。

### [让看板更出彩的 UX 最佳实践](https://grafana.com/go/grafanaconline/2022/dashboard-ux-best-practices/?pg=blog&plcmt=body-txt)

你在 Grafana 里做看板、告警、可视化……任何会被别人使用的东西吗？恭喜，你已经在做 UX 了！在这场演讲中，Grafana 用户体验团队的成员会分享几个关键 UX 研究与设计活动的使用技巧，帮你确认自己确实在满足用户需求、提供有用且令人愉悦的体验。无论你是在规划要做什么、在把想法落地，还是在评估已完成工作的成效，总有一种 UX 方法能帮上忙。我们会教你如何在日常工作里使用我们在 Grafana Labs 设计与开发产品时用的同一批活动！

### [Grafana Labs 黑客松展示](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt)

过去一年里，Grafana Labs 定期举办[全公司范围的黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=grafanaconline-2022-first-look-at-this-years-lineup&plcmt=in-text)：用一周时间让 Grafanista 们释放创造力、跳出框框思考（但往往还是在某个 panel 里）。黑客松期间，来自公司各部门的 Grafanista 组队去发明、构建并解决与产品、社区和业务相关的技术难题。在这场演讲中，三个团队将展示他们出色的黑客松项目：

- [Grafana 能跑 Doom 吗？](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt) 当然能！
- [实时无人机追踪与管理](https://grafana.com/blog/2022/02/09/real-time-drone-tracking-and-management-with-grafana/?pg=blog&plcmt=body-txt)，基于 [Grafana Live](https://grafana.com/blog/2021/06/28/new-in-grafana-8.0-streaming-real-time-events-and-data-to-dashboards/?pg=grafanaconline-2022-first-look-at-this-years-lineup&plcmt=in-text)
- 用于富化、带地理空间感知的 panel 插件

## 来自 Grafana 社区

### [太空中的 Grafana 与 Grafana Loki：为 Dish Network 监控地球站运营](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)

在 Dish Network 的地球站运营部门，团队用 Grafana 和 Grafana Loki 监控物理部件——天线运动、射频信号电平、正在使用的频率、发射机输出功率——覆盖 Dish Network 所有上行链路设施。除此之外，他们还在监控 Dish Network 客户每天观看的全部内容。在这场演讲中，你会看到 Grafana 如何帮助地球站团队把本已出色的在线率再提高一步，以及它的易用性如何帮到业务的日常运营。

### [Apeel Sciences 如何用 Grafana 优化处理工艺、减少食物浪费](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)

Apeel Sciences 是一家位于圣巴巴拉的农业科技公司，使命是借助自然的力量减少食物浪费、为所有人创造丰盛。Apeel 是一系列植物来源的涂层，用于新鲜果蔬。这些涂层由你每天吃的果蔬每一口里都能找到的材料制成，在新鲜农产品的表面形成一层可食用的"果皮"，帮助强化原有表皮、延缓变质。你将看到幕后画面：Apeel Sciences 团队如何用 Grafana 监控并优化全球各地包装厂里的涂层工艺。

### [用 Microsoft Azure Data Explorer（ADX）和 Grafana Cloud 做 F1 遥测分析](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=blog&plcmt=body-txt)

Azure Data Explorer（ADX）是一个支持近实时流式处理的时间序列交互分析平台。Grafana 先进的观测看板能力，加上 ADX 强大的分析引擎，让理解遥测数据变得容易得多。每辆 F1 赛车装有 300 个传感器，每秒产生 110 万个遥测数据点，并把这些数据从车上传到维修区——而赛道上任何时刻都有 20 辆车在跑。每个比赛周末会产生 160 TB 数据。这场演讲将讨论如何用 ADX 与 Grafana Cloud 构建一套 F1 遥测分析方案。

> 💡 **译注**：F1 这个案例是"可观测性"与"时序分析"边界最模糊的一类场景——数据不是来自你自己的服务，而是来自一堆物理传感器的遥测流。它之所以值得关注，不是因为数字大，而是因为它把 Grafana 用在了"探索性分析"而不是"故障定位"上：赛车工程师看的是圈速、轮胎温度、燃油负载之间的相关性，这要求查询引擎能在高基数指标上做低延迟聚合，而不是做简单的阈值告警。

### [用 Grafana 与 Grafana Loki 监控电池供电的 NB-IoT 传感器](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)

IoT 是推动组织与社会转型的关键使能技术之一。IoT 应用的范围从传统产业的数字化，一直延伸到智慧城市的感知层。Fuelics 设计、制造、部署并运营都市规模的电池供电窄带物联网（NB-IoT）传感器设施。Grafana 和 Grafana Loki 帮他们洞察自己的传感器网络，提供性能测量值以及健康状态与网络状态的信息。在这场演讲中，你会看到 Fuelics 如何用由 Loki 驱动的 Grafana 看板，监控用于柴油储罐液位监测的超声波液位传感器。

### [Grafana 统一告警如何支撑 Torqata 的数据健康度记分卡系统](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt)

Torqata 是一家服务轮胎与汽车行业的软件公司，它摄入、处理并评估来自大量销售终端系统的数据，从而向客户回馈 SaaS 解决方案与分析能力。数据是脏且复杂的，尤其是在管理来自多个独立数据源的输入时。他们迫切需要在多个数据属性上做实时记分卡，这些属性来自不同地点，以便动态创建并跟踪新旧数据流的健康度。为满足这些需求，Torqata 团队试验并成功落地了一套实时客户数据记分卡系统，用的是去年[在 Grafana 8 中引入](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=blog&plcmt=body-txt)的统一告警。借助 Grafana 持续监控的特性，他们的团队如今已经建成了一套有效、动态的数据健康度管理方案——它同时也是一次"典型"告警的非典型应用，相当有意思。

## GrafanaCONline 2022 见！

GrafanaCONline 2022 的倒计时已经开始！查看[完整的 GrafanaCONline 2022 日程](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)！如果还没[免费注册](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)，现在就行动。

---

## 总结

- **这是一份场景清单，而非技术文档。** 五个社区案例横跨航天地面站、果蔬涂层、F1、城市 IoT、汽车 SaaS，用来说明同一套 Grafana 栈能覆盖多大的问题域。
- **Grafana 9.0 是本次活动的发布重点。** 官方场次里的"Grafana 9 深度解析"是唯一能第一时间看到新版本细节的窗口。
- **看板 UX 是最被低估的场次。** 只要你做的东西会被别人打开，"你没在做 UX"这个前提就不成立，这场讲的是可直接复用的研究方法。
- **F1 案例的量级值得记住**：300 传感器/车、110 万点/秒、20 辆车、每周末 160 TB——它衡量的是查询引擎在高基数遥测上的聚合能力。
- **非典型用法往往更有启发**：Torqata 用告警系统做数据健康度记分卡，把"阈值触发"变成了"持续评估"。
