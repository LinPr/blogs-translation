# GrafanaCONline 第三、四天回顾：Grafana v7.0 全面解读、Prometheus 的未来，以及每家公司都需要的可观测性工具

> 原文标题：GrafanaCONline Days 3 & 4 recap: All about Grafana v7.0, the future of Prometheus, and the observability tools every company needs
> 原文链接：https://grafana.com/blog/grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs/
> 发布日期：2020-05-20

---

## 核心要点

- 大会第三天最重的一场是 Grafana 创造者 Torkel Ödegaard 对 v7.0 的完整拆解，四个抓手：UX 增强、统一数据模型、新插件平台、data transformations。
- Whiting Petroleum 用 Grafana dashboard 与告警管理偏远地区油气井，规模是 300 多个 dashboard、200 名活跃用户，且资产增长没有带来管理成本的同步增长。
- Prometheus 的近期节点是 2.17 引入的 isolation；路线图上明确列了服务端 metric metadata、时序回填（backfilling time series）和采纳 Open Metrics。
- Strava 工程经理 David Worth 讲的是「四个可观测性概念与工具」如何重叠配合，落点在「每家公司都需要」，而不是工具选型清单。
- 这两天共四场正式演讲，全部点播只需用邮箱登录一次即可访问。

## 导读

这是 GrafanaCONline 第三、四天的日程回顾，作用是给没跟上直播的人一份「错过了什么」的索引。四场里三场有实质信息：Grafana 7.0 的新特性清单、Whiting Petroleum 的工业场景落地规模、Prometheus 的版本节点与路线图；第四场（Strava）只给了论点、没给内容，真正的干货在录像里。读完你会知道 7.0 的四个卖点分别是什么，也能判断哪几场值得花时间去看点播。

---

GrafanaCONline 正在直播！希望你赶上了我们为接下来几周安排的这些精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text#schedule)。

如果你最近没来得及收看，下面是大会第三、四天你错过的内容：

## Grafana 7.0 发布！

Grafana 创造者 Torkel Ödegaard 完整拆解了 [Grafana v7.0](https://grafana.com/get?utm_source=blog&utm_campaign=v70%2F&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text) 中你需要了解的全部新特性，包括 UX 增强与统一数据模型、新的插件平台、data transformations 等等。

想看 Grafana 7.0 的完整 demo，点[这里](https://grafana.com/go/grafanaconline/grafana-7.0-release/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)。（用邮箱登录一次之后，你就可以访问全部 GrafanaCONline 演讲。）

> 💡 **译注**：「统一数据模型」指的是 7.0 引入的 DataFrame——在此之前，每个数据源插件各自决定把查询结果塞进什么结构（Graphite 返回 series 列表，Prometheus 返回 matrix，SQL 返回行集），面板因此只能认某几种形状的数据，想加工数据就得在数据源侧想办法。DataFrame 把「列式、带类型、带元信息」的表格定为唯一交换格式，于是 data transformations 才有可能做成一条与数据源无关的处理链（Join、Outer join、Filter、Organize fields……），后端插件也才有稳定的输出契约。这是 7.0 里其他改动的地基，不是并列的第四个功能。

## Grafana 如何颠覆油气行业

油气行业的 SCADA 主管 Jeremy Blevens，与 Whiting Petroleum 的 SCADA 系统分析师 Damien Clark，一起展示了 Grafana 如何彻底改变 Whiting Oil and Gas 在偏远地区监控油气井的方式。现场资产现在通过 Grafana dashboard 与告警来管理与监控，这让公司可以在资产持续扩张的同时，不增加管理这些资产所需的成本。Whiting 目前拥有 300 多个 dashboard，以及 200 名活跃用户，他们依赖这些数据做出更好的决策、安排工作的优先级。

完整演讲看[这里](https://grafana.com/go/grafanaconline/industrial-process-monitoring-oil-and-gas-industry/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)。

## Prometheus 的未来

Grafana Labs 软件工程师 [Goutham Veeramachaneni](https://grafana.com/blog/2019/09/13/meet-the-grafana-labs-team-goutham-veeramachaneni/?pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text) 梳理了 Prometheus 的演进历程，其中包括 2.17 版本引入 [isolation](https://grafana.com/blog/2020/05/05/how-isolation-improves-queries-in-prometheus-2.17/?pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text) 这类近期进展。如今开发者社区比以往任何时候都更活跃，Veeramachaneni 也重点谈到了前方的路线图：它承诺带来服务端 metric metadata 支持、时序回填（backfilling time series）、采纳 Open Metrics，以及更多内容。

这场演讲的点播看[这里](https://grafana.com/go/grafanaconline/prometheus-what-the-future-holds/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)。

> 💡 **译注**：isolation 解决的是一个很具体的老问题——查询和写入共用同一份内存中的 head block。持续摄入新样本时，长查询要么被新数据干扰（结果里混进边界之外的样本），要么为了保持一致视图而付出额外的锁与拷贝代价。2.17 的做法是让查询看到一份被「隔离」的稳定视图，把读写解耦；所以它的收益主要体现在高摄入率、长 range query 的场景，而不是所有查询都变快。至于路线图上的「时序回填」，痛点在别处：Prometheus 历来只能追加、不能改写历史，补数据只能靠 `--storage.tsdb.retention` 之外的工具链折腾，服务端支持之后才能真正补上「设备断连一段时间、事后回灌」这类需求。

## 「可观测性」到底指什么？

在服务化架构、可靠性工程与容器编排的时代，Strava 工程经理 David Worth 概括了每家公司都必须采纳的四个可观测性概念与工具，以及它们如何重叠、如何协同工作。

如果你错过了，可以看这场演讲的点播[这里](https://grafana.com/go/grafanaconline/strava-the-venn-diagram-of-observability/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)。

## 今天的场次

- [Nissan Leaf -> cloud of all things](https://grafana.com/go/grafanaconline/nissan-leaf-cloud-all-the-things/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)，演讲者 **Ed Welch**
- [Slicing Kubernetes: Raspberry Pis, monitoring, and chaos](https://grafana.com/go/grafanaconline/slicing-kubernetes-raspberry-pis-monitoring-and-chaos/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)，演讲者 **Jonan Scheffler**

别忘了，活动期间你可以在 Slack 上与 Grafana 社区交流，并从 Grafana Labs 团队获取最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text)注册，并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-days-3-4-recap-all-about-grafana-v7-0-the-future-of-prometheus-and-the-observability-tools-every-company-needs&plcmt=in-text#schedule)。

---

## 总结

- **7.0 的四个卖点里只有一个是地基**：统一数据模型（DataFrame）支撑了 data transformations，也支撑了后端插件；UX 与插件平台是它的应用层表现。看 7.0 的发布内容时按这个依赖顺序理解，比逐条记功能清单有效。
- **工业场景的规模数字比技术栈更值得记**：300 多个 dashboard、200 名活跃用户、资产增长而管理成本不增——这是 Grafana 在 SCADA 这类非云原生场景的典型价值主张。
- **Prometheus 的路线图要按「缺什么」来读**：服务端 metric metadata 补的是元信息可查，backfilling 补的是只能追加不能回灌，Open Metrics 补的是与 OTel 生态的互操作。
- **这篇里 Strava 那场只有论点没有内容**：想看「四个概念如何重叠」必须去看录像，不要指望从这段摘要里推断出结论。
- **全部点播需要邮箱登录一次**：链接本身不会失效，但首次访问会被要求留下邮箱。
