# GrafanaCONline 2021 第五天回顾：Grafana 告警、dashboard 即代码、Grafana Cloud 中的 synthetic monitoring，还有更多

> 原文标题：GrafanaCONline 2021 Day 5 recap: Grafana alerting, dashboards as code, synthetic monitoring in Grafana Cloud, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more/
> 发布日期：2021-06-18

---

## 核心要点

- Grafana 8.0 的统一告警系统意味着 Grafana OSS、Grafana Cloud、Grafana Enterprise 三个产品共用同一套告警行为；后端为统一所有 API 做了大规模改造，并引入了一个完整集成的 Prometheus Alertmanager。
- 告警的下一步是 multi-dimensional alerting（多维告警）、跨数据源混算，以及让通知本身更有信息量的工作流改进。
- dashboard 即代码方向给出了三样东西：去除「逆向工程」需求的新 dashboard schema、把 dashboard 与告警打包成单一单元安装升级的打包方式，以及把 dashboard 存进 GitHub 同时仍能享受 Grafana UI 的新工具。
- Grofers 的 Yashvardhan Kukreja 演示了如何用 Kubernetes、Grafana Loki 和 Grafana Cloud 的 synthetic monitoring 把检查铺到多个国家与大洲，并从零搭一个 synthetic monitoring 插件，耗时不到 5 分钟。
- SOFIA 空中天文台在每次飞行中产生约 2GB 数据，机上的 Grafana 部署把飞机、望远镜、天文仪器、科学数据、计算机网络五个子系统以及飞行数据质量监控统一到一处展示。
- KKR 用 Grafana Enterprise、Grafana Enterprise Logs 和 Grafana Enterprise Metrics 搭起 360 度可观测性体系，覆盖基础设施与应用服务的监控和事件通知。

## 导读

这篇是 GrafanaCONline 2021 第五天的会议回顾，回答的是「Grafana 8.0 之后，告警和 dashboard 管理这两个最日常的环节要往哪走」。六场演讲可以归成三组：告警从「每个产品各有一套」收敛成统一系统并继续往多维告警演进；dashboard 从「手写 JSON、反向推导 schema」转向真正的工程化交付；剩下几场是极端场景下的落地——SOFIA 天文台、KKR 的金融基础设施、罗马尼亚的公共疫情看板。读完你能拿到 Grafana 8.x 在告警与 as-code 两条主线上的路线图，以及几个说明「这套东西能撑住多大场面」的实例。

---

GrafanaCONline 2021 仍在火热进行中，你可以[免费看直播](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)，也可以注册以便在 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 结束后收到全部演讲录像点播的通知。

以下是大会第五天你错过的东西：

## [Grafana 告警的下一步](https://grafana.com/go/grafanaconline/2021/alerting/?pg=blog&plcmt=in-text)

[Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text) 引入的最重要功能之一是[统一告警系统](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)：这意味着无论你用的是 [Grafana OSS](https://grafana.com/oss/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)、[Grafana Cloud](https://grafana.com/products/cloud/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text) 还是 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)，你拿到的都是同一套告警系统，行为在各产品之间完全一致。在这场分享中，Grafana 团队用一次完整的演示展示了新的告警系统，并梳理了后端为统一所有 API、引入一个完整集成的 [Prometheus Alertmanager](https://grafana.com/blog/2020/02/25/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text) 所经历的巨大改造。随后团队还预告了 Grafana 告警的未来：多维告警、混合使用多个数据源的能力，以及让告警更有信息量、更直观的工作流改进。

> 💡 **译注**：这里说的「统一」不只是 UI 合并，而是把三条原本独立演化的代码路径收敛成一条。Grafana 8.0 之前，面板告警（dashboard alerting）是 Grafana 自己实现的一套规则引擎，而 Prometheus 风格告警是另一套；两套规则的数据模型、评估周期、状态机都不一样，用户在 OSS 和 Cloud 之间迁移时行为会变。8.0 的做法是把评估与通知拆开：规则评估交给内置的 Grafana 告警引擎（可以横向扩展成多个 scheduler），通知路由则直接复用 Prometheus Alertmanager 的模型——silence、grouping、inhibition 这些概念因此原封不动地搬了过来。理解这个拆分，就能理解为什么「统一」之后告警配置既能像面板一样点出来，又能像 Alertmanager 一样配路由树。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/alerting/?pg=blog&plcmt=in-text)。

## [把 dashboard 代码化，简化版](https://grafana.com/go/grafanaconline/2021/dashboards-as-code/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)

Grafana Labs 工程经理 Jessica Brown、高级软件工程师 Malcolm Holmes、首席工程师 Sam Boyer 和软件工程师 Ying Wang 一起介绍了简化「as code」工作方式的最新进展。首先，他们展示了一套新的 Grafana dashboard schema，它消除了此前必须做的逆向工程。随后几位 Grafanista 分享了现有工具与手法的改进，比如一种新的可观测性资源打包方式，让 dashboard 和告警能作为一个整体单元来安装和升级。还有新工具让你可以把 dashboard 存进 GitHub，同时仍能享受 Grafana UI 的灵活顺手，从而让 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text)、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 等工具成为 DevOps 自动化工作流里的一等公民。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/dashboards-as-code/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)。

## [如何用 Grafana Cloud 大规模搭建并可视化 synthetic monitoring](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)

Grofers 的软件开发工程师（也是 Grafana Labs 技术的老用户）Yashvardhan Kukreja 上台解释了 synthetic monitoring 如何通过主动监控你的服务，帮你理解用户的实际体验并改善网站性能。

随后他概述了如何用 Kubernetes、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 的 synthetic monitoring 功能，为你的基础设施搭建可跨越多个国家与大洲的检查。这场分享还包含一个动手演示：从零开始，用不到五分钟在 Grafana 里配好一个 synthetic monitoring 插件。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=blog&plcmt=in-text)。

## [用 Grafana 近乎实时地向公众通报 COVID 的经济影响](https://grafana.com/go/grafanaconline/2021/covid-public-dashboard/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)

新冠疫情来袭时，罗马尼亚克卢日-纳波卡的 Babes-Bolyai 大学数据可视化访问助理教授 Dénes Csala 决定做一个全面的信息看板，用来追踪这场不可预测、史无前例的疫情在罗马尼亚造成的较长期经济影响。在这场演讲中，同时也在兰卡斯特大学担任助理教授的 Dénes 剖析了为什么 Grafana 是 [COVID-19 Romanian Economic Impact Monitor](https://econ.ubbcluj.ro/coronavirus/?fbclid=IwAR0kpMa1TsJrRQm9d4jWHX3iCHnr1543rSgHcJPYDtJgSdpOg5Am99ssPT4) 的最佳工具——这个站点在一年多时间里是罗马尼亚公众获取疫情信息的主要来源之一。该站点把政府举措与疫情演变关联起来，并近乎实时地追踪相关经济健康指标，比如全国范围内的人员流动和房地产市场的变化。Dénes 带大家过了一遍 Impact Monitor 的 Grafana 前端，它被高度定制（站点支持三种语言——罗马尼亚语、匈牙利语和英语，并提供深色与浅色主题），使用了 Grafana 内置插件（可以看点播里的 [GrafanaCONline 插件展示](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=blog&plcmt=in-text)）、社区插件以及若干自定义可视化。所有服务都集成在 Docker 容器里，全部源代码都可以在 [GitHub](https://github.com/denesdata/roeim/wiki) 上 fork。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/covid-public-dashboard/?pg=blog&plcmt=in-text)。

## [SOFIA 空中天文台上的 Grafana](https://grafana.com/go/grafanaconline/2021/airborne-astronomical-observatory/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)

SOFIA 空中天文台是 NASA 与德国航空航天中心的合作项目，主体是一架经过大幅改装的波音 747SP，机上搭载一台 2.7 米反射望远镜。科隆大学的天文学家 Ronan Higgins 用一段介绍开场：SOFIA 天文台上的 Grafana 部署如何简化每次飞行中约 2GB 数据的展示，并在同一个地方监控多个子系统（飞机、望远镜、天文仪器、天文数据、计算机网络）。演讲涵盖了 SOFIA 上的天文学家如何使用 Grafana——它作为 upGREAT 仪器软件栈的一部分部署——来制作飞行数据、数据质量监控和子系统监控的 dashboard。这些 dashboard 让飞行途中可以快速比对数据流，并帮助关联数据质量问题。最后 Ronan 谈到了 Grafana 与 SOFIA 的未来，比如计划利用告警处理飞行中的数据质量问题，以及开发一套交互式的归算流水线（reduction pipeline），以便基于 Grafana 里的时序数据在飞行中做出调整。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/airborne-astronomical-observatory/?pg=blog&plcmt=in-text)。

## [用 Grafana Stack 搭建 360 度可观测性平台](https://grafana.com/go/grafanaconline/2021/360-observability-grafana-stack/?pg=grafanaconline-2021-day-5-recap-grafana-alerting-dashboards-as-code-synthetic-monitoring-in-grafana-cloud-and-more&plcmt=in-text)

全球投资公司 KKR 的可观测性与事件管理负责人 Boris Gdalevich 深入介绍了他的团队如何构建公司的可观测性基础设施。他完整的演示包括团队如何引入 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text)、[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=in-text) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text) 来支撑一个 360 度可观测性生态，其中包括对各种基础设施与应用服务的监控和事件通知。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/360-observability-grafana-stack/?pg=blog&plcmt=in-text)。

## 今天的议程

- [用 Grafana Loki 做日志：花得更少，得到更多](https://grafana.com/go/grafanaconline/2021/loki/?pg=blog&plcmt=in-text)，PT 9:00 / ET 12:00 / UTC 16:00，讲者 Jen Villa、Cyril Tovena、Danny Kopping、Levente Balogh（Grafana Labs）
- [用 Grafana 可视化开源云原生 CI/CD 项目 Jenkins X 中的持续交付指标](https://grafana.com/go/grafanaconline/2021/jenkinsx-grafana/?pg=blog&plcmt=in-text)，PT 9:45 / ET 12:45 / UTC 16:45，讲者 Vincent Behar（Dailymotion 首席工程师）
- [用 Grafana 增强高性能计算基础设施的可观测性](https://grafana.com/go/grafanaconline/2021/hpc-grafana/?pg=blog&plcmt=in-text)，PT 10:10 / ET 13:10 / UTC 17:10，讲者 J.D. Maloney（美国国家超级计算应用中心 HPC 存储工程师）
- [用 Grafana Stack 可视化并管理整体服务健康与告警](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=blog&plcmt=in-text)，PT 10:35 / ET 13:35 / UTC 17:35，讲者 Joe Pallotta（Salesforce 软件工程经理）
- [Grafana Labs 的生意](https://grafana.com/go/grafanaconline/2021/business-of-grafana-labs/?pg=blog&plcmt=in-text)，PT 11:20 / ET 14:20 / UTC 18:20，讲者 Raj Dutt（Grafana Labs CEO 兼联合创始人）

完整的 GrafanaCONline 2021 日程看[这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

另外别忘了，你可以在活动期间通过 Slack 与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。[在这里注册](https://slack.grafana.com/?pg=blog&plcmt=in-text)并加入 #grafanaconline 频道。

---

## 总结

- **统一告警的真正难点在后端**：用户看到的是「三个产品行为一致」，背后是把两套规则引擎与状态机合并、并把通知路由交给内置的 Prometheus Alertmanager 的改造。
- **as-code 的三项进展是一条链**：新 schema 解决「怎么写」，打包机制解决「怎么一起装」，GitHub 同步工具解决「在 UI 里改完怎么回到仓库」——缺任何一环，声明式交付都跑不通。
- **synthetic monitoring 的看点是覆盖面**：把检查点铺到多个国家与洲，量的是「用户从哪儿访问」，这是服务端指标看不到的那部分体验。
- **SOFIA 是「极端环境」的证明题**：飞机上没有稳定的数据中心，Grafana 仍要在飞行中把五个子系统的数据摆在一起，还要支持飞行中改归算参数。
- **长篇回顾只能当索引读**：每场演讲这里只有一段摘要，真正的配置细节、代码和取舍都在各自的点播链接里。
- 一句话：第五天讲的是 Grafana 从「看图工具」变成「可编程的观测平台」——告警可编排、dashboard 可交付、检查点可全球部署。
