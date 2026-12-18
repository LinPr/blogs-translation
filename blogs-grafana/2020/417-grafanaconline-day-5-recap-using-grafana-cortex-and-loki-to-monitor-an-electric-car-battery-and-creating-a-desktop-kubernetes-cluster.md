# GrafanaCONline 第五天回顾：用 Grafana、Cortex 和 Loki 监控电动车电池，以及搭一个桌面级 Kubernetes 集群

> 原文标题：GrafanaCONline Day 5 recap: Using Grafana, Cortex and Loki to monitor an electric car battery, and creating a desktop Kubernetes cluster
> 原文链接：https://grafana.com/blog/grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster/
> 发布日期：2020-05-21

---

## 核心要点

- Grafana Labs 高级工程师 Ed Welch 在一台 35 美元的 Raspberry Pi 上，用 Grafana、Cortex、Loki 等开源技术处理并存储车辆 CAN bus 每秒 1000 条以上的消息，外加 GPS 数据与摄像头图像。
- 这套系统能在驾驶过程中把数据实时推到 dashboard 上做即时反馈，同一批数据事后还用于离线分析与事件回放（event playback）。
- Jonan Scheffler 那场讲的是在 Raspberry Pi 上装 Kubernetes 拼一个桌面集群，中间把 container、pod、node 讲清楚，并用 `k3sup` 做引导。
- 当天剩余两场是 Tanka（Malcolm Holmes，声明式集群的声明式 dashboard）与 Hiveeyes 项目的空气质量测量修正（Matthias Mehldau）。

## 导读

这是 GrafanaCONline 第五天的回顾，两场主演讲的共同点是「小硬件 + 大数据量」：一场把整条遥测链路塞进一块树莓派去监控电动车，另一场在树莓派上拼一个能放在桌上的 Kubernetes。这篇回答的是「树莓派这种资源到底能扛多少」，以及 2020 年用一套开源组件从 CAN bus 做到 dashboard 需要哪些环节。读完你会知道 1000 msg/s 这个数字背后用的是什么存储组合，也能判断桌面级集群适合拿来做什么。

---

GrafanaCONline 正在直播！希望你能赶上我们安排的那些精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text#schedule)。

如果你还没跟上这些演讲，下面是大会第五天你错过的内容：

## 驾驶课

Grafana Labs 高级软件工程师、也是一台纯电 Nissan Leaf 车主的 Ed Welch，讲了他如何通过分析和改进自己的驾驶行为与行驶路线，把这块车用电池的续航榨到最大。他的做法是在一台 35 美元的 Raspberry Pi 上运行 Grafana、Cortex、Loki 以及其他开源技术，处理并存储来自车辆 CAN bus 的每秒 1000 条以上的消息，连同 GPS 数据与摄像头图像。他演示了如何把数据实时流到一个 dashboard 上，在驾驶过程中提供即时反馈。他还解释了事后如何用同一批数据做进一步分析，以及如何做事件回放（event playback）。Welch 提到，将来他想把这个项目扩展到其他车辆，也可能把这些思路用于监控非电动车的燃油消耗。

完整演讲看[这里](https://grafana.com/go/grafanaconline/nissan-leaf-cloud-all-the-things/?isource=blog&pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text)。

> 💡 **译注**：这里的分工值得留意——Cortex 存指标、Loki 存日志、Grafana 负责查询与展示，三者都跑在同一块树莓派上。之所以能这么干，是因为 Loki 只索引标签、正文以压缩块存对象存储（此处即本地 `filesystem`），索引体量远小于「全文倒排」的方案；而 Cortex 在这个规模下是单进程模式，把 distributor、ingester、querier 塞进一个二进制。1000 msg/s 听起来吓人，但 CAN bus 的信号是**低基数、高频率**：车速、电池温度、单体电压这些 series 数量有限，真正吃资源的是写入频率与 chunk 刷盘，正好落在 Loki/Cortex 擅长的「按标签分片、按时间切片」模式上。换成高基数标签（比如把每帧消息 ID 当标签），这块树莓派撑不了几分钟。

## 创建一个桌面 Kubernetes 集群

开发者关系布道师 Jonan Scheffler 详细讲了要在 Raspberry Pi 上装 Kubernetes、拼出一个桌面集群需要做哪些事。在这个过程中，他解释了 container、pod 与 node，讨论了如何用 `k3sup` 引导 Kubernetes，并给出了若干技巧、窍门与潜在的坑。

点播看[这里](https://grafana.com/go/grafanaconline/slicing-kubernetes-raspberry-pis-monitoring-and-chaos/?isource=blog&pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text)。

## 今天的场次

- [Tanka: Declarative Dashboards for Declarative Clusters](https://grafana.com/go/grafanaconline/tanka-declarative-dashboards-for-declarative-clusters/?isource=blog&pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text)，演讲者是 Grafana Labs 软件工程师 **Malcolm Holmes**
- [What's the bee-weather & how to correct particulate-matter readings (in Grafana, of course)](https://grafana.com/go/grafanaconline/whats-the-bee-weather-how-to-correct-particulate-matter-readings-in-grafana-of-course/?isource=blog&pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text)，演讲者是 The Hiveeyes Project 的数据艺术家 **Matthias Mehldau**

别忘了，活动期间你可以在 Slack 上与 Grafana 社区交流，并从 Grafana Labs 团队获取最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text)注册，并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-day-5-recap-using-grafana-cortex-and-loki-to-monitor-an-electric-car-battery-and-creating-a-desktop-kubernetes-cluster&plcmt=in-text#schedule)。

---

## 总结

- **这篇是日程回顾，技术细节都在录像里**：正文能拿到的硬信息只有「1000 msg/s、35 美元树莓派、CAN bus + GPS + 摄像头」这几个数字。
- **树莓派方案成立的前提是数据形状友好**：低基数标签、高写入频率、按时间切片查询，这三点同时满足时 Loki + Cortex 单机就能扛；一旦标签基数失控，结论立刻反转。
- **实时反馈与事后回放用的是同一批数据**：这一点比「能看实时 dashboard」更有价值——采集链路只需要一条，分析口径因此天然一致。
- **桌面级 Kubernetes 属于教学与实验用途**：`k3sup` 把引导步骤压到一条命令，适合理解 container / pod / node 的关系，不要指望它承载生产负载。
- 一句话：第五天两场演讲都在回答「几十美元的硬件能走多远」，答案取决于你怎么设计标签和分片。
