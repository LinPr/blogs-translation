# GrafanaCONline 第六天回顾：Tanka 的威力，以及用 Grafana dashboard 监控蜂箱的世界

> 原文标题：GrafanaCONline Day 6 recap: The power of Tanka, and a peek into the world of beehive monitoring with Grafana dashboards
> 原文链接：https://grafana.com/blog/grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards/
> 发布日期：2020-05-22

---

## 核心要点

- Grafana Labs 软件工程师 Malcolm Holmes 演示了用 Tanka + Jsonnet 管理 Kubernetes 资源，部署一个 Grafana dashboard 只要五行代码。
- 这场演讲的主张是把 dashboard 和它所描述的服务代码放在同一个仓库、走同一条交付流水线。
- Hiveeyes Project 的 Matthias Mehldau 展示了 Grafana dashboard 如何帮养蜂人看蜂箱、天气记录与预报。
- 同一个 dashboard 体系还被用来横向比较不同网络的颗粒物（PM）传感器读数，并用校正面板补偿低成本湿度传感器的偏差。
- 当天接下来的两场是 Ed Welch 与 Cyril Tovena 的 Loki Future，以及 Julien Pivotto 的 Powerful graph representations in Grafana。

## 导读

这是 GrafanaCONline 第六天的议程回顾，两场已完成演讲分别落在「工程侧」和「田野侧」。工程侧讲的是交付方式：把 dashboard 当成代码，用 Tanka 和 Jsonnet 生成并随服务一起部署，而不是在 UI 里点出来再手工导出 JSON。田野侧讲的是数据质量：养蜂人拿到的传感器读数并不天然可信，低成本湿度传感器有系统性偏差，需要用参照站点的数据做校正，才谈得上跨网络比较。读完你会知道 Tanka 在 2020 年想解决的具体痛点，以及「仪表盘」在 citizen science 场景里承担的不只是展示、还有数据校验。

---

GrafanaCONline 正在直播！希望你能赶上我们安排的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text#schedule)。

如果你还没跟上这些演讲，这里是会议第六天你错过内容：

## Tanka 的威力

想看看只用五行代码部署一个 Grafana dashboard 吗？这是 Grafana Labs 软件工程师 Malcolm Holmes 关于 Tanka 的演讲亮点之一——Tanka 是一个用 Jsonnet 语言管理 Kubernetes 资源的强大工具。他的演讲还解释了把 dashboard 和代码一起部署的好处，讨论了如何用 Tanka 和 Jsonnet 管理 Kubernetes 资源，以及更多内容。

完整演讲在[这里](https://grafana.com/go/grafanaconline/tanka-declarative-dashboards-for-declarative-clusters/?isource=blog&pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text)。

> 💡 **译注**：为什么非要把 dashboard 塞进代码仓库？因为 Grafana 的 dashboard 本质是一份 JSON，在 UI 里改完再导出、再想办法塞回仓库，中间一定会漂移：线上那份被谁顺手改了一个阈值，仓库里的副本完全不知情，下一个环境部署时又把它覆盖回去。Tanka 的解法不是在 Grafana 侧加功能，而是在交付侧换工具——Jsonnet 是一门把 JSON 当程序写的配置语言（可复用函数、可 import、可拼装），Tanka 则在它之上封装了 `kubectl apply` 那套流程。dashboard 变成 Jsonnet 里的一次函数调用之后，它就能和 Deployment、Service 一起被 diff、被 review、被同一个 CI 推送，「五行代码」的意义不在短，而在于它是一段可版本化、可参数化的代码，而不是一份只能被 UI 改动的数据。

## 蜂巢动态

Hiveeyes Project 的数据艺术家 Matthias Mehldau 展示了 Grafana dashboard 如何帮助养蜂人监控蜂箱、天气记录与预报。他还谈到用 dashboard 比较来自不同网络的颗粒物（PM）传感器测量值，以及开发一个校正 dashboard 来补偿低成本湿度传感器。

点播这场演讲在[这里](https://grafana.com/go/grafanaconline/whats-the-bee-weather-how-to-correct-particulate-matter-readings-in-grafana-of-course/?isource=blog&pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text)。

## 今天的场次

- [Loki Future](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text)，演讲者是 Grafana Labs 高级软件工程师 **Ed Welch** 与 **Cyril Tovena**

- [Powerful graph representations in Grafana](https://grafana.com/go/grafanaconline/powerful-graph-representations-in-grafana/?isource=blog&pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text)，演讲者是 **Julien Pivotto**

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-day-6-recap-the-power-of-tanka-and-a-peek-into-the-world-of-beehive-monitoring-with-grafana-dashboards&plcmt=in-text#schedule)。

---

## 总结

- **Tanka 的卖点是交付一致性，不是画图更漂亮**：dashboard 由 Jsonnet 生成、随服务一起 apply，收益体现在「线上配置和仓库配置能对齐」这件事上。
- **代价是引入一门新语言**：Jsonnet 有学习曲线，团队里没人会写就只是把手工点选换成了手工写配置，这也是 Tanka 类工具落地的真正门槛。
- **传感器数据先校正、再比较**：Mehldau 的案例里，低成本湿度传感器存在系统性偏差，跨网络比较 PM 读数之前必须先做校正，否则比的是设备差异而不是空气质量差异。
- **dashboard 的用途被拓宽了**：在 Hiveeyes 这类 citizen science 项目里，它同时承担可视化、数据质量校验和公众沟通三种角色。
- 一句话：第六天的两场，一场讲怎么把 dashboard 变成可交付的代码，一场讲 dashboard 后面那批数据本身有多不可靠。

