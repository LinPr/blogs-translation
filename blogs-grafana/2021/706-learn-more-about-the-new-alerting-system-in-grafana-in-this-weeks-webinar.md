# 本周网络研讨会：深入了解 Grafana 全新的告警系统

> 原文标题：Learn more about the new alerting system in Grafana in this week’s webinar
> 原文链接：https://grafana.com/blog/learn-more-about-the-new-alerting-system-in-grafana-in-this-weeks-webinar/
> 发布日期：2021-07-22

---

## 核心要点

- Grafana 8.0 的最大变化之一是**统一告警（unified alerting）**：把 Prometheus 告警与 Grafana 告警合并到同一个界面里查看和编辑。
- 该能力对 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 三套发行形态一致，用户无论用哪种数据源都是同一套告警体验。
- 配套网络研讨会 "Intro to unified alerting in Grafana" 的时间是 2021 年 7 月 22 日 9:30 PT / 12:30 ET / 16:30 UTC。
- 主讲人是工程总监 Dee Kitchen 与高级产品经理 Richard Lam，现场逐步演示如何创建告警并与告警交互。
- 传统 dashboard 告警用户会听到迁移时的预期变化，Prometheus 风格告警与 Grafana Cloud 告警用户会看到在 Grafana 内直接管理这些告警的演示。

## 导读

这篇短文是为一场网络研讨会做的预告：Grafana 8.0 把长期分裂的两套告警——dashboard 告警与 Prometheus 告警——收进了同一个 UI，读者需要知道这次改版对自己意味着什么。文章给出的答案是：无论你用的是 OSS、Enterprise 还是 Cloud，无论后端是 Prometheus 还是别的数据源，创建、查看、编辑告警的路径都统一了。读完之后你能确认研讨会的时间、主讲人、以及两场演示分别面向哪类用户，从而判断自己该不该去看回放。

---

上月发布的 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=learn-more-about-the-new-alerting-system-in-grafana-in-this-weeks-webinar&plcmt=in-text) 有几个重大新闻，其中之一就是 Grafana 全新的统一告警系统。长期以来，告警一直是 Grafana 项目里呼声最高的功能需求之一；在 8.0 中我们完成了一次彻底的改造，把 Prometheus 告警和 Grafana 告警统一到同一个用户界面里查看与编辑。这让所有 Grafana 用户和所有数据源都拥有了同一套告警体验——不管你用的是开源版本，还是 [Enterprise](https://grafana.com/products/enterprise/?pg=learn-more-about-the-new-alerting-system-in-grafana-in-this-weeks-webinar&plcmt=in-text) 与 [Cloud](https://grafana.com/products/cloud/?pg=learn-more-about-the-new-alerting-system-in-grafana-in-this-weeks-webinar&plcmt=in-text) 这两套技术栈。

> 💡 **译注**：这里说的「统一」并不是把两套告警引擎合并成一个，而是把两套告警的**管理入口**合并。Grafana 8.0 之前，dashboard 告警由 Grafana 自己的 scheduler 评估，Prometheus 告警则留在 Prometheus server 侧、由 Alertmanager 负责路由与通知，用户在两个完全不同的界面里操作；统一之后，Prometheus 风格的告警规则可以由 Grafana 的 ruler 评估，但存储位置和评估位置仍需按实际部署确认——这正是迁移时最容易踩坑的地方。

那么这对你意味着什么？请参加我们的 [「Intro to unified alerting in Grafana」网络研讨会](https://grafana.com/go/webinar/intro-to-unified-alerting-in-grafana/?pg=blog&plcmt=in-text)，时间是明天，7 月 22 日，9:30 PT / 12:30 ET / 16:30 UTC，届时会有新告警系统的完整演示。

在这场研讨会上，工程总监 Dee Kitchen 和高级产品经理 Richard Lam 将一步步演示如何在新系统里创建一条告警、以及如何与告警交互。

如果你用的是传统的 Grafana dashboard 告警，你会了解到迁移到新系统时可以预期什么，以及我们在这个过程中做的一些改进。

如果你用的是 Prometheus 风格的告警和 Grafana Cloud 告警，你会看到一段演示：新系统如何让这些告警的管理变得前所未有的简单，而且全部都在 Grafana 之内完成。

希望你能来参加！

---

## 总结

- **改版的重心是入口而非引擎**：统一告警把 Prometheus 与 Grafana 两套告警的创建、查看、编辑收进同一 UI，OSS / Enterprise / Cloud 表现一致。
- **两类用户各有看点**：dashboard 告警用户关心迁移，Prometheus 风格告警与 Cloud 告警用户关心本地化管理能力。
- **研讨会有回放价值**：现场演示了建告警与交互的完整流程，比自己翻文档快。
- **注意时间口径**：文中时间均为 2021-07-22，PT/ET/UTC 三种时区并列，换算时别搞错。
