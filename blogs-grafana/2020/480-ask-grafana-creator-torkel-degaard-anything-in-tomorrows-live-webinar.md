# 明天直播随便问：Grafana 创作者 Torkel Ödegaard 在线答疑

> 原文标题：Ask Grafana creator Torkel Ödegaard anything in tomorrow’s live webinar
> 原文链接：https://grafana.com/blog/ask-grafana-creator-torkel-degaard-anything-in-tomorrows-live-webinar/
> 发布日期：2020-08-19

---

## 核心要点

- Grafana 创作者 Torkel Ödegaard 在 2020-08-20 主持一场 live AMA（Ask Me Anything）直播，技术问题、UX 问题、Grafana 项目掌故都可以问。
- 参会需要先在活动页注册，注册完成后会被引导到提问表单；表单在 2020-08-19 8:00 CET / 6:00 UTC 关闭。
- 官方提前公开的三个问题分别是：查询结果迟迟不返回怎么办、近期与计划中的插件、以及大量设备上报数据时如何用模板批量管理 dashboard。
- 这是一篇活动公告，不含版本号、新功能或路线图信息。

## 导读

这篇公告只回答一个问题：明天有一场可以当面问 Torkel 的直播，怎么参加、什么时候截止提问。它没有透露任何产品计划，价值主要在「问题清单」——官方挑出来预热的三问，恰好是 2020 年 Grafana 用户最常卡住的三件事：慢查询、插件生态、以及设备数量一多就失控的 dashboard 复制粘贴。读完你会知道该在表单关闭前提交什么，也能从这三个问题反推当时产品的短板在哪。

---

明天我们和 Grafana 的创作者 Torkel Ödegaard 有一场 [live "Ask Me Anything" 直播](https://grafana.com/go/webinar/ama-session-torkel/?pg=blog&plcmt=body-txt)。关于 Grafana，你想知道的一切都可以借这个机会问出来——不管是技术问题、UX 问题，还是 Grafana 的项目掌故，真的，随便问！（只是别嚷嚷，谢谢……）

以下是到目前为止我们收到的一些问题：

- 查询要等很久才出结果，这种情况有什么解法？
- Grafana 真的很棒……想了解一下最近收录或计划中的新插件。
- 如果我有很多设备在往云端发送和存储数据（比如温度、压力等），用模板有哪些最佳实践，可以让我方便地为每台设备创建和管理 dashboard？

明天来听 Torkel 怎么回答这些问题以及其他提问。[在这里报名](https://grafana.com/go/webinar/ama-session-torkel/?pg=blog&plcmt=body-txt)。注册后你会被引导到一个表单去提交问题。表单将在 8 月 19 日 8:00 CET / 6:00 UTC 关闭，所以今天就把问题交上来。

> 💡 **译注**：这三条预热问题不是随手挑的，它们分别指向 2020 年 Grafana 三个真实的架构约束。第一条是慢查询：当时 Grafana 只是查询前端，慢的根因在数据源（Graphite、Prometheus、InfluxDB 各自的查询引擎），Grafana 侧能做的只有超时、缓存和减少面板数量，所以答案必然是「先定位是哪一层慢」。第二条是插件：2020 年 7 月 Grafana 刚刚引入签名插件体系，社区最关心的其实不是「有没有新插件」，而是自建插件还能不能免签名加载。第三条是设备模板：在还没有 dashboard-as-code、没有 Grafana Cloud 托管告警的年代，为上百台设备维护面板只能靠模板变量加重复面板（repeating rows/panels），这也解释了为什么「模板最佳实践」会被单独提出来问。

---

## 总结

- **这是一条时效性极强的通知**：真正有截止时间的是提问表单（8 月 19 日 8:00 CET），直播本身在次日，误过表单就只能现场听别人的问题。
- **公告里没有产品信息**：不要把预热问题当成路线图，官方没有承诺任何功能或时间点。
- **三个预热问题可以当需求侧切片看**：慢查询、插件治理、设备规模化管理，正是随后一两年 Grafana 投入最多的三个方向。
- 一句话：想影响 Grafana 的方向，这是成本最低的一次机会——把问题写进表单，而不是等版本发布后再抱怨。
