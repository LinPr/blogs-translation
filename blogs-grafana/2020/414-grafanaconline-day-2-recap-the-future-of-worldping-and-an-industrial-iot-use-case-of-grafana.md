# GrafanaCONline 第二天回顾：worldPing 的未来，以及 Grafana 的一个工业 IoT 用例

> 原文标题：GrafanaCONline Day 2 recap: The future of worldPing and an industrial IoT use case of Grafana
> 原文链接：https://grafana.com/blog/grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana/
> 发布日期：2020-05-16

---

## 核心要点

- worldPing v2 的关键变化是「每次探测都产出指标和日志」，而不只是延迟与可用性数字，这让单次失败可以被追到具体原因。
- worldPing 是 Grafana Labs 的开源插件，功能是持续测试、存储并告警互联网应用的全球性能与可用性。
- Anthony Woods 在演讲中指出，worldPing 历史上反过来推动了 Grafana 与 Grafana Cloud 的多项重要功能。
- 第二个案例来自荷兰咨询公司 Datask：用 Grafana 监控鱼肉切片机的实时生产状态，设备服务于荷兰最大的渔业企业之一并销往全球。
- 当天剩下的两场是 Prometheus 的未来（Goutham Veeramachaneni）与 Strava 的可观测性（David Worth）。

## 导读

这是 GrafanaCONline 第二天的回顾，内容由两条互不相干的线组成：一条是产品线——worldPing 从「只测可用性」走向「每次探测产出完整的指标与日志」；另一条是用户案例——一家荷兰咨询公司把 Grafana 用在鱼肉切片机的产线监控上。两条线的共同点是都在回答「Grafana 除了看服务器指标还能干什么」，一条往全球黑盒探测走，一条往工业设备走。读完你会知道 worldPing v2 的定位变化，以及工业 IoT 场景里 Grafana 扮演的到底是什么角色。

---

GrafanaCONline 正在直播！希望你能赶上我们接下来几周安排的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text#schedule)。

在 Grafana 创造者 Torkel Ödegaard、Grafana Labs CEO Raj Dutt 以及产品副总裁（也是 Cortex 联合创造者）Tom Wilkie 以一场讨论 [Grafana 的未来](https://grafana.com/go/grafanaconline/opening-keynote-yesterday-today-and-tomorrow/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)和即将到来的 [Grafana 7.0](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text) 的主题演讲为会议开场之后，[GrafanaCONline](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text) 继续把焦点放在 Grafana 的全球覆盖能力上。

首先是对 [worldPing](https://worldping.raintank.io/?isource=blog) 的深入讲解。这是 Grafana Labs 的开源插件，持续测试、存储并告警互联网应用的全球性能与可用性。演讲者是 Grafana Labs 联合创始人兼 CTO [Anthony Woods](https://www.linkedin.com/in/anthonywoods1/)，他展示了 worldPing 如何成为 Grafana 与 [Grafana Cloud](https://grafana.com/products/cloud/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text) 一系列重要功能的驱动力。Woods 还透露了 worldPing v2 的规划，例如能够为每一次探测运行收集指标和日志。

点播完整场次在[这里](https://grafana.com/go/grafanaconline/worldping/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)。（用邮箱登录一次之后，你就能访问 GrafanaCONline 的全部演讲。）

接着我们发现 Grafana 还挺「有鱼味」：Datask 是一家专注工业自动化、能源系统与 OEM 方案的咨询机构，它用 Grafana 监控鱼肉切片机的实时生产——这些设备由荷兰最大的渔业企业之一制造，并在全球使用。Datask 联合创始人 René de Theije 展示了 Datask 如何让工业 IoT 技术与 Grafana 大规模协同工作。

如果你错过了，可以在[这里](https://grafana.com/go/grafanaconline/fillet-your-herrings-using-grafana-an-open-source-implementation-for-industry-40/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)看点播。

敬请关注今天的场次：-[Prometheus: what the future holds](https://grafana.com/go/grafanaconline/prometheus-what-the-future-holds/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)，演讲者是 Grafana Labs 软件工程师 **Goutham Veeramachaneni** -[Strava: the Venn diagram of observability](https://grafana.com/go/grafanaconline/strava-the-venn-diagram-of-observability/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)，演讲者是 **David Worth**

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-2-recap-the-future-of-worldping-and-an-industrial-iot-use-case-of-grafana&plcmt=in-text#schedule)。

> 💡 **译注**：worldPing v2 从「每次探测只产出延迟和 up/down」变成「每次探测还产出指标和日志」，这个改动看似只是多存两种信号，实际改变的是排障路径。黑盒探测的固有短板是只知道「失败了」，不知道「为什么失败」——DNS 解析慢了、TLS 握手超时、还是对方返回 503，三者在上层看到的都是同一次失败。把每次探测也当作一次可观测事件的载体，意味着失败的那一次探测会自动带上它当时的上下文（解析耗时、握手耗时、状态码、响应体片段），排查就从「换个工具再复现一次」变成「直接打开那一次探测的记录」。这也是 Grafana 后续把 metrics、logs、traces 用 traceID 串起来这条主线的早期版本：单次事件的完整上下文，比聚合后的数字更有诊断价值。

---

## 总结

- **worldPing 的定位是黑盒可用性探测**：从全球探针持续测试应用的可达性与延迟，与自托管 Agent 的白盒指标采集是互补而非重复。
- **v2 的核心增量是「探测即事件」**：每次探测产出指标和日志，把「失败」从一个布尔值变成一段可回溯的上下文。
- **这个插件是 Grafana 功能的试验田**：Anthony Woods 明确说 worldPing 历史上驱动了 Grafana 与 Grafana Cloud 的多项重要功能，理解这一点有助于解释某些 Cloud 功能为何长成现在这样。
- **工业 IoT 案例的重点不是 Grafana，而是数据接入方式**：Datask 的价值在于把产线设备的数据接进时序系统，Grafana 在其中承担可视化与告警，不承担协议转换。
- 一句话：第二天的两场，一场讲 Grafana 怎么往外探测世界，一场讲世界怎么把产线数据塞进 Grafana。
