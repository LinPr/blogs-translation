# ObservabilityCON 2023 即将来到伦敦！

> 原文标题：ObservabilityCON 2023 is coming to London!
> 原文链接：https://grafana.com/blog/observabilitycon-2023-is-coming-to-london/
> 发布日期：2023-08-23

---


## 核心要点

- ObservabilityCON 2023——Grafana Labs 一年一度的开源可观测性大会——将于 11 月 14-15 日在伦敦线下现场举办
- 可以看看点播的 ObservabilityCON 2022 演讲
- Grafana LGTM Stack 最新更新的概览，包括降低成本与深入了解应用性能的新特性
- 一场开幕主题演讲，探讨可观测性市场的现状，以及开放、可组合的可观测性模型的价值
- 动手实操的技术工作坊，教你构建漂亮而动态的 Grafana 仪表盘

## 导读

ObservabilityCON 2023——Grafana Labs 一年一度的开源可观测性大会——将于 11 月 14-15 日在伦敦线下现场举办；可以看看点播的 ObservabilityCON 2022 演讲；Grafana LGTM Stack 最新更新的概览，包括降低成本与深入了解应用性能的新特性。全文分 2 个小节展开。

---

大本钟，来认识一下 Grafana 的「大帐篷」。

我们很高兴地宣布，[ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)——Grafana Labs 一年一度的开源可观测性大会——将于 11 月 14-15 日在伦敦线下现场举办。

ObservabilityCON 是展示最前沿可观测性趋势的行业盛会，不容错过。我们还将带来令人兴奋的消息，介绍我们如何扩展 Grafana 的「大帐篷（big tent）」理念，延伸 Grafana LGTM Stack 的能力（[Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt) 负责追踪、[Mimir](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt) 负责指标）。

今年这场为期两天、日程满档的活动包括：

- 一场开幕主题演讲，探讨可观测性市场的现状，以及开放、可组合的可观测性模型的价值。
- 动手实操的技术工作坊，教你构建漂亮而动态的 Grafana 仪表盘。
- Grafana LGTM Stack 最新更新的概览，包括[降低成本](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=observabilitycon-2023-is-coming-to-london&plcmt=in-text)与深入了解应用性能的新特性。
- 演示，以及极受欢迎的 "Ask the Experts" 展台，帮助与会者攻克最难的可观测性挑战。
- 来自社区的可观测性成功案例与经验技巧。

这场大会也是与其他 Grafana 社区成员建立联系、交流的绝佳方式（再次强调，是**面对面**的！）。

## 如何注册 ObservabilityCON 2023

ObservabilityCON 2023 的注册将于 9 月中旬开始，完整大会议程将于 10 月初发布。你可以[登记以获得通知](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)，在注册开放时第一时间知道，并锁定早鸟价。（注意：动手工作坊需要额外购票。）

座位有限，今天就登记通知吧！

[登记以获得通知](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)

## 演讲与赞助机会

我们非常喜欢把聚光灯打向社区成员——以及他们在可观测性上的胜利。ObservabilityCON 2023 的嘉宾演讲征集（CFP）现已开放，你有到 9 月 15 日的时间申请伦敦议程上的一个席位。[在此提交你的故事](https://grafana-labs.typeform.com/to/IEUhDaFW#src=stdb)。需要一些灵感？可以看看[点播的 ObservabilityCON 2022 演讲](https://grafana.com/about/events/observabilitycon/2022/?pg=observabilitycon-2023-is-coming-to-london&plcmt=in-text)。

本次大会也有有限的赞助机会。想了解更多，请联系 [sponsors@grafana.com](mailto:sponsors@grafana.com)。

> 💡 **译注**：文中反复出现的「**big tent**（大帐篷）」是 Grafana Labs 用来描述自身产品定位的一个比喻，值得单独说明，因为它决定了 LGTM Stack 的设计取向：
>
> ```
>        传统"一体化平台"的帐篷             Grafana 的"大帐篷"
>
>        ┌─────────────────────┐          ┌─────────────────────────────┐
>        │                     │          │  ┌───┐ ┌───┐ ┌───┐ ┌───┐    │
>        │   一个后端           │          │  │Loki│ │Graf│ │Temp│ │Mimir│ │
>        │   一个存储           │          │  └───┘ └───┘ └───┘ └───┘    │
>        │   一个 agent         │          │  各自独立、可单独替换         │
>        │   一个查询语言        │          │                             │
>        │                     │          │  ┌───────────────────────┐  │
>        │  "都用我的"          │          │  │ 统一的门：Grafana 前端 │  │
>        └─────────────────────┘          │  │ 统一的接入：OTLP/Agent │  │
>                                         │  └───────────────────────┘  │
>                                         │                             │
>                                         │  "你可以只带一件进来"        │
>                                         └─────────────────────────────┘
> ```
>
> 关键在于「帐篷」这个词的两面性：
>
> | 面向 | 含义 |
> |------|------|
> | 对用户 | 不必全量迁移。可以只用 Grafana 可视化 + 现有的 Prometheus，也可以只用 Loki 收日志——帐篷是**开放入口**，不是围墙 |
> | 对生态 | 支持多种数据源（Prometheus、Elasticsearch、Postgres、CloudWatch……），不要求你换成 Mimir 才能用 Grafana |
> | 对自家产品 | LGTM 四个组件各自可独立部署、独立扩展，但共享同一套查询体验与告警体系 |
>
> 这也是为什么本文的日程里既有「LGTM Stack 的最新更新」，又有「开放、可组合的可观测性模型的价值」——后者是理念，前者是理念的落地物。对比那些要求「四信号必须都进同一个后端」的方案，大帐篷的取舍是：**牺牲一部分开箱即用的整合度，换取用户不被锁定**。对一个靠开源社区成长起来的公司来说，这个取舍几乎是必然的。

*敬请期待 ObservabilityCON 2023 的更多信息！如果你想了解其他即将举办的活动——线上线下都有——请查看 Grafana Labs 的* *[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)**。*

---

## 总结

**关键结论**

- ObservabilityCON 2023——Grafana Labs 一年一度的开源可观测性大会——将于 11 月 14-15 日在伦敦线下现场举办
- 可以看看点播的 ObservabilityCON 2022 演讲
- Grafana LGTM Stack 最新更新的概览，包括降低成本与深入了解应用性能的新特性

**行文脉络**

- 如何注册 ObservabilityCON 2023
- 演讲与赞助机会

*（本段由正文结构与核心要点自动整理。）*
