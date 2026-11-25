# GrafanaCONline 回顾：Grafana 7.0、Prometheus 深度专场、Loki 的未来、电动车与葡萄酒废料，等等

> 原文标题：GrafanaCONline recap: Grafana 7.0, Prometheus deep dives, Loki future, electric cars, wine waste, and more
> 原文链接：https://grafana.com/blog/grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more/
> 发布日期：2020-06-02

---

## 核心要点

- 首届 GrafanaCONline 办了 11 天（三周），闭幕日两场是「社区与文档」和「Grafana Labs 的人与业务」。
- 技术内容的主力是 Prometheus 与 Loki 两个项目的 maintainer 亲自讲路线图，以及 Grafana 7.0 的现场演示。
- Grafana 7.0 的插件新包也在会上单独讲了一场，面向插件开发者。
- Bloomberg 的案例给出了一个可参照的规模数字：说服 6,000+ 工程师采纳统一的遥测方案。
- 所有场次都已开放点播，讲者名单里既有 Grafana Labs 联创，也有 Prometheus、Loki 的 maintainer。

## 导读

这是 GrafanaCONline 的收官回顾，回答的是「三周下来到底讲了什么、哪些值得补看」。它本身不是技术文章，而是一份带链接的索引：16 场技术分享按主题排列，从 Grafana 7.0 新特性到 Prometheus、Loki 的路线图，再到几个把 Grafana 用到奇怪场景的案例（用树莓派监控电动车、用 ML 减少酒庄浪费、把 Chrome 浏览记录实时画进面板）。读完你能快速判断哪些场次需要点进去看，也能看出 2020 年 Grafana 生态的重心在哪——Prometheus 兼容性与可视化能力，而不是日志或追踪。

---

GrafanaCONline 于上周五落幕，过去三周里有这么多朋友参与各场次，我们非常激动。感谢你们收看、提问、在 Slack 上聊天，让这场重新构想的大会成为一次成功。

也要特别感谢所有讲者，以及在幕后促成这一切的 Grafanistas。

如果你没来得及看周五的场次（或者想再看一遍），以下是大会第十一天你错过的东西：

## [社区与文档](https://grafana.com/go/grafanaconline/community-and-documentation/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)

Grafana Labs 高级技术文档工程师 [Diana Payton](https://grafana.com/author/diana_payton/?pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text) 谈了为什么需要单一事实来源——也就是文档。互相竞争的多个信息源会造成混淆，还意味着重复劳动。而开源的好处在于，我们的文档就是你的文档：如果哪里错了或者缺了，你可以提 issue；如果你看到可以改进的地方，可以提 PR 帮忙修。团队感谢你愿意付出的任何帮助，未来遇到同样问题的用户也会感激你。

完整场次看[这里](https://grafana.com/go/grafanaconline/community-and-documentation/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)。

## [Grafana Labs 的人与业务，暨闭幕](https://grafana.com/go/grafanaconline/the-business-of-grafana-labs-conference-closing/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)

Grafana Labs 联合创始人兼 CEO Raj Dutt 与人事运营副总裁 Alice Farrell 以「Grafana Labs 的人与业务」这场分享为 GrafanaCONline 收官。延续公司对透明度的承诺，Raj 分享了采用量和营收数字，Alice 则谈了这家 remote-first 的公司的文化。

完整场次看[这里](https://grafana.com/go/grafanaconline/the-business-of-grafana-labs-conference-closing/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)。

## 大会亮点

如果你错过了什么，或者想再看一遍，请记得所有场次都可[点播](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text#schedule)。以下是亮点：

- [开幕主题演讲](https://grafana.com/go/grafanaconline/opening-keynote-yesterday-today-and-tomorrow/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：联合创始人 Raj Dutt、Torkel Ödegaard 与产品副总裁 Tom Wilkie 为 GrafanaCONline 开场。
- [worldPing](https://grafana.com/go/grafanaconline/worldping/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：联合创始人兼 CTO Anthony Woods 讨论 worldPing 的未来。
- [用 Grafana 处理鲱鱼：工业 4.0 的开源实现](https://grafana.com/go/grafanaconline/fillet-your-herrings-using-grafana-an-open-source-implementation-for-industry-40/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：René de Theije 讲如何用 Grafana 监控荷兰最大渔业公司之一的生产实时结果。
- [Prometheus：未来会怎样](https://grafana.com/go/grafanaconline/prometheus-what-the-future-holds/?pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Prometheus maintainer Goutham Veeramachaneni 讨论项目的下一步。
- [Strava：可观测性的维恩图](https://grafana.com/go/grafanaconline/strava-the-venn-diagram-of-observability/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Strava 的 David Worth 谈在服务化架构、可靠性工程与容器编排的时代，可观测性究竟意味着什么。
- [Grafana 7.0](https://grafana.com/go/grafanaconline/grafana-7.0-release/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Torkel Ödegaard 演示新版本。
- [工业过程监控：石油与天然气行业](https://grafana.com/go/grafanaconline/industrial-process-monitoring-oil-and-gas-industry/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Jeremy Blevens 与 Damien Clark 讲 Whiting Oil and Gas 如何通过 Grafana 面板与告警改变了现场资产的管理方式。
- [Nissan Leaf → 把一切上云](https://grafana.com/go/grafanaconline/nissan-leaf-cloud-all-the-things/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：高级软件工程师 Ed Welch 展示他如何在 35 美元的 Raspberry Pi 上使用 Grafana、Cortex、Loki 等开源技术，改进自己的驾驶习惯和路线，让纯电 Nissan Leaf 跑出最大续航。
- [切分 Kubernetes：树莓派、监控与混沌](https://grafana.com/go/grafanaconline/slicing-kubernetes-raspberry-pis-monitoring-and-chaos/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Jonan Scheffler 展示如何搭一个基于树莓派的桌面级 Kubernetes 集群。
- [Tanka：为声明式集群做声明式面板](https://grafana.com/go/grafanaconline/tanka-declarative-dashboards-for-declarative-clusters/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Malcolm Holmes 介绍 Tanka，一个用 Jsonnet 语言管理 Kubernetes 资源的强力工具。
- [蜜蜂天气如何，以及如何校正颗粒物读数（当然是在 Grafana 里）](https://grafana.com/go/grafanaconline/whats-the-bee-weather-how-to-correct-particulate-matter-readings-in-grafana-of-course/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：数据艺术家 Matthias Mehldau 讲如何用变量把天气记录与预报结合起来，测量一个蜂箱。
- [Loki 的未来](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：maintainer Ed Welch 与 Cyril Tovena 讨论 Loki 项目的下一步。
- [Grafana 里强大的图形表达](https://grafana.com/go/grafanaconline/powerful-graph-representations-in-grafana/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：[Prometheus](https://grafana.com/oss/prometheus/?pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text) maintainer Julien Pivotto 分享如何用 Grafana 的高级功能把不同类型的状况可视化出来，并让人一眼读懂。
- [Grafana 插件](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Grafana Labs 软件工程师 Dominik Prokop 讲解 Grafana 7.0 为插件开发者引入的新包。
- [Chrome 浏览数据实时进 Grafana](https://grafana.com/go/grafanaconline/chrome-browsing-data-to-grafana-as-you-browse/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：[supervisor.com](http://supervisor.com) 的 CTO Matti Paksula 演示如何完全不用打开 Devtools，就把 Chrome 的浏览数据近乎实时地（延迟 1s）可视化到 Grafana 里。
- [Grafana 里的 Prometheus rate 查询](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Prometheus maintainer Björn “Beorn” Rabenstein 讲清改善 rate 可视化需要知道的一切。
- [如何让一个组织采纳统一遥测方案](https://grafana.com/go/grafanaconline/how-to-get-an-organization-to-adopt-a-central-telemetry-solution/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Bloomberg 的 Stig Sorensen 揭示他们如何说服 Bloomberg 的 6,000+ 工程师采纳一套基于开源软件自建的统一遥测方案。
- [Grafana Cloud Graphite 和 Metrictank 有什么新东西](https://grafana.com/go/grafanaconline/whats-new-with-graphite-and-metrictank/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：Grafana Labs 首席软件工程师 Dieter Plaetinck 介绍 Grafana Cloud Graphite（以及 Metrictank）的重要新特性。
- [用 Grafana 和机器学习减少葡萄酒浪费](https://grafana.com/go/grafanaconline/reducing-wine-waste-with-grafana-and-machine-learning/?isource=blog&pg=grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more&plcmt=in-text)：ML6 的 Rebecca Brooke 与 Jeffrey Hagen 讲述他们如何用 Grafana 和机器学习减少葡萄酒浪费，为 Accolade Wines 带来 200% 的投资回报。

> 💡 **译注**：这份清单里值得留意的不是案例多有趣，而是讲者的构成——Prometheus 与 Loki 的 maintainer 亲自讲路线图，说明 2020 年 Grafana Labs 与这两个 CNCF 项目的关系已经从「提供一个好看的 UI」变成「共同定义方向」。也正因为如此，后面几年 Grafana 生态押注的三条线（Mimir 对应 Prometheus 长期存储、Loki 对应日志、Tempo 对应追踪）在这份 2020 年的清单里已经全部出现，只是当时还叫 Cortex。

## 说说你的看法

希望你喜欢我们首次举办的 GrafanaCONline。请填写我们的[参会者问卷](https://docs.google.com/forms/d/e/1FAIpQLSfRsqXt7qTvaRkFbsY00wm4-NpOXTFKh7mgqomlsvm8-nV-Gw/viewform)，我们很期待你的反馈！

---

## 总结

- **这是一份索引，不是一篇技术文**：价值在于按主题把 16 场分享排好序并给出点播链接，技术细节要点进去看原视频。
- **2020 年的技术重心是「Prometheus 兼容 + 可视化」**：Loki 有专场但仍在讲未来，追踪（Tempo）尚未成为独立主角，与今天的「三件套」格局有明显时间差。
- **规模化的组织问题比工具问题更难**：Bloomberg 那场（6,000+ 工程师统一遥测）和 Hiya 的迁移案例都指向同一件事——选型容易，推动全公司换掉旧方案难。
- **案例类分享的数字要谨慎引用**：200% ROI 这类数字来自讲者自述，没有披露测算口径。
- 一句话：三周的大会浓缩成一句话——Grafana 想做的不是一个面板工具，而是所有指标的统一入口。
