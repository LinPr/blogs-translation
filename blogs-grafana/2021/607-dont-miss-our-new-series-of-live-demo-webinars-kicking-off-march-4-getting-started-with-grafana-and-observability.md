# 别错过我们全新的线上 demo 系列：3 月 4 日首场《Grafana 与可观测性入门》

> 原文标题：Don’t miss our new series of live demo webinars kicking off March 4: Getting started with Grafana and observability
> 原文链接：https://grafana.com/blog/dont-miss-our-new-series-of-live-demo-webinars-kicking-off-march-4-getting-started-with-grafana-and-observability/
> 发布日期：2021-03-02

---

## 核心要点

- Grafana Labs 推出**每月一次**的线上 demo 系列，每场 **30 分钟**，由 solutions engineering 团队成员主讲。
- 首场在 **3 月 4 日 17:30 UTC**，主题《Live demo: Getting started with Grafana and observability》，讲者是 Vijay Tolani 与 John O’Brien。
- 现场演示覆盖三件事：用 **Prometheus + Loki** 存储指标与日志并监控一个 Web 服务、在 Grafana 里连接/探索/关联数据、以及对数据设置告警。
- 定位是「从零到可观测性只需几分钟」——面向第一次搭 Grafana 栈的人，而不是已有体系调优。
- 官方同时征集后续场次想看的 demo 内容。

## 导读

这是一篇活动预告，回答的是「3 月 4 日那场 demo 值不值得花 30 分钟」。值得——前提是你正要第一次把 Grafana、Prometheus、Loki 搭起来：流程会从界面走一遍，到 Web 服务监控、数据关联、再到告警，是官方给出的最短上手路径。如果你已经有成熟的可观测性体系，这篇只有一条信息有用：Grafana Labs 从此每月固定有一场 demo，可以按主题蹲后续场次。

---

本周，我们启动一个每月一次的 webinar 系列，由 Grafana Labs solutions engineering 团队的成员带来 30 分钟的线上 demo。3 月 4 日 17:30 UTC，Vijay Tolani 和 John O’Brien 将演示[如何上手 Grafana 栈](https://grafana.com/go/webinar/march-live-demo-days/?pg=blog&plcmt=in-text)，让你在几分钟内就从零走到可观测性。

Vijay 和 John 会带你过一遍 Grafana 的用户界面，并演示如何：

- 为一个使用 [Prometheus](https://grafana.com/oss/prometheus/?pg=dont-miss-our-new-series-of-live-demo-webinars-kicking-off-march-4-getting-started-with-grafana-and-observability&plcmt=in-text) 存指标、[Loki](https://grafana.com/oss/loki/?pg=dont-miss-our-new-series-of-live-demo-webinars-kicking-off-march-4-getting-started-with-grafana-and-observability&plcmt=in-text) 存日志的 Web 服务搭起监控，
- 在 Grafana 里连接、探索并关联数据，从而获得对应用的有价值洞察，
- 以及对数据设置告警。

[现在就报名](https://grafana.com/go/webinar/march-live-demo-days/?pg=blog&plcmt=in-text) 3 月 4 日的《Live demo: Getting started with Grafana and observability》。也欢迎告诉我们，你希望我们的 solutions engineer 在后续 webinar 里演示什么！

> 💡 **译注**：为什么这场 demo 特意把 Prometheus 和 Loki 放在一起讲？因为「入门可观测性」最容易卡住的地方不是装 Grafana，而是让指标和日志**能互相对上**——同一次请求在 Prometheus 里是一个时间点，在 Loki 里是一行日志，只有标签（label）对齐了，才能从曲线直接跳到日志。所以官方 demo 的路径是「先建两个数据源，再演示关联」，而不是逐个产品介绍功能。

*上手 Grafana、Prometheus、Loki 和 [Tempo](https://grafana.com/oss/tempo/?pg=dont-miss-our-new-series-of-live-demo-webinars-kicking-off-march-4-getting-started-with-grafana-and-observability&plcmt=in-text)（链路追踪）最省事的方式是 Grafana Cloud，[我们最近还新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=dont-miss-our-new-series-of-live-demo-webinars-kicking-off-march-4-getting-started-with-grafana-and-observability&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个套餐适合你的场景。*

---

## 总结

- **这是一条活动预告，不是教程**：全文没有配置细节，价值在于时间、讲者与演示范围三件事。
- **30 分钟里能拿到什么**：一条从零搭起 Prometheus + Loki + Grafana 并加告警的最短路径，适合当作自己动手前的预演。
- **谁不必看**：已经有成熟可观测性体系、或只想了解 Grafana 新功能的人——这场是入门向，不会涉及高级调优。
- **后续场次的用法**：这是月度系列，主题会变；把它当成固定节奏的官方 demo 渠道，比临时找文档更省事。
