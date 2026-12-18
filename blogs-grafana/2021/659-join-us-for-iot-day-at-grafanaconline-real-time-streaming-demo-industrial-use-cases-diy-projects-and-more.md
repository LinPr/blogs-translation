# 来 GrafanaCONline 的 IoT Day：实时流演示、工业场景、DIY 项目，还有更多

> 原文标题：Join us for IoT Day at GrafanaCONline: Real-time streaming demo, industrial use cases, DIY projects, and more
> 原文链接：https://grafana.com/blog/join-us-for-iot-day-at-grafanaconline-real-time-streaming-demo-industrial-use-cases-diy-projects-and-more/
> 发布日期：2021-05-15

---

## 核心要点

- GrafanaCONline 把 6 月 15 日（周二）整天的五场分享定为 IoT Day。
- 开场演示的是 Grafana 为工业/IoT 场景做的改动：实时流、新的实时可视化，以及能把控制指令发回系统的运维看板。
- 会上还会预告 Grafana 8.1+ 的部分功能。
- 五个案例覆盖四个层次：DIY 入门（找狗、防蜡烛烧房子）、铁路客运的准实时传感器可观测性门户、75 年历史的金属加工厂把 Grafana 搬上车间、Safecast 用全球自定义传感器网络提供实时辐射与空气质量数据。
- 活动免费注册，全部议程已公布。

## 导读

这是一篇会议议程公告，回答的是「IoT Day 那天值得看什么」。它列出的五场分享恰好构成一条从个人项目到工业产线的光谱：一边是能在家复现的动手 demo，另一边是 Siemens Mobility 的铁路传感器数据和 American Metal Processing 的车间改造。读完你会知道这五场各自讲什么问题、Grafana 在这个方向上当时补了哪些能力（实时流、实时可视化、反向控制），以及哪些议题属于「预告」而非已发布功能。

---

记好日历！6 月 15 日（周二）是 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/?pg=join-us-for-iot-day-at-grafanaconline-real-time-streaming-demo-industrial-use-cases-diy-projects-and-more&plcmt=in-text) 的 IoT Day。我们很兴奋能把当天的五场分享都献给[一个我心里特别在意的话题](https://grafana.com/blog/2018/06/20/running-a-power-plant-with-grafana/?pg=join-us-for-iot-day-at-grafanaconline-real-time-streaming-demo-industrial-use-cases-diy-projects-and-more&plcmt=in-text)。

Atif Ali 和我会用一场演示开场，讲 Grafana 团队为支持工业/IoT 场景所做的改动，包括实时流、新的实时可视化，以及能把控制指令发回系统的运维看板。另外，我们还会让大家提前看一眼 Grafana 8.1+ 里将要到来的一些功能。

接下来，Ed Welch 和 Ivana Huckova 会带来一场必定有趣的分享，讲任何人都能上手、用来踏入 Grafana IoT 世界的 DIY 项目。记得收看，看看怎么找到你的狗，或者怎么让蜡烛不把房子点着！

> 💡 **译注**：「把控制指令发回系统」是这届 IoT Day 最值得注意的一点。传统上 Grafana 是只读的展示层——查询、画图、告警，数据单向从被监控系统流向看板。工业场景要求闭环：操作员在面板上按下按钮，指令要回到 PLC 或设备端。这需要在数据源之外引入可写的通道（当时的做法是基于 Grafana 的 data source plugin 提供「写」能力，再配合 alerting 与 webhook 触发），也意味着权限、审计和失败重试从「可观测性」问题变成了「控制系统」问题。

换个方向，Siemens Mobility 团队会讲他们如何用 Grafana 加上准实时的列车传感器数据构建创新的可观测性门户，为铁路乘客提供支持和可见性。

下一场，来自 American Metal Processing 的 Grant Pinkos 会展示一家有 75 年历史、工艺流程非常成熟的制造企业，如何因为把 Grafana 搬上车间而「重新变得年轻，甚至有点令人兴奋」——用他自己的话说。

最后，我们会用非营利环保组织 Safecast 的 Mat Schaffer 的分享为 IoT Day 收尾。Safecast 的成立源于 2011 年日本福岛第一核电站事故后可信辐射数据的匮乏。今天，Safecast 用 Grafana 看板呈现来自全球各地一支自定义辐射与空气质量传感器网络的实时数据。

我们希望你来参加这一系列关于 Grafana 与 IoT 的精彩分享。现在就可以[免费注册 GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/?pg=join-us-for-iot-day-at-grafanaconline-real-time-streaming-demo-industrial-use-cases-diy-projects-and-more&plcmt=in-text)，也可以[在这里查看完整议程](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

---

## 总结

- **五场分享按「离你多远」排序**：从家里能复现的 DIY，到工厂车间，到铁路运营，最后到全球传感器网络；越靠后的场景对数据实时性和可靠性的要求越高。
- **当天真正的新东西是「双向」**：实时流和实时可视化只是让数据更快到达屏幕，把控制指令发回系统才改变了 Grafana 在 IoT 架构里的位置。
- **区分「已发布」和「预告」**：8.1+ 的功能只是提前看一眼，评估方案时不要按预告的功能做规划。
- **工业案例的共同点是数据源不在 Grafana 里**：PLC、列车传感器、自制辐射计各有自己的采集链路，Grafana 承担的是聚合、可视化与告警层。
- 一句话：这场 IoT Day 想说明的是，Grafana 已经不只是一个看图的地方，它正在往「操作台」的位置挪。
