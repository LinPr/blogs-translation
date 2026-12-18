# 如何用 LaunchDarkly 与 Grafana 监控你的功能开关

> 原文标题：How to monitor your feature flags with LaunchDarkly and Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-your-feature-flags-with-launchdarkly-and-grafana/
> 发布日期：2023-08-01

---


## 核心要点

- 财富 500 强中有 20% 在使用 LaunchDarkly，它能帮公司渐进式地推出新的应用组件，避开「大爆炸式」技术迁移的噩梦
- 1. 登录你的 Grafana Cloud
- 2. 在 LaunchDarkly 中安装 Grafana 集成
- 功能管理（feature management）是一套围绕功能开关（feature flag）来开发和测试软件的新兴工具与技术，旨在提升生产力与性能，并改善软件质量
- Grafana Cloud 的 LaunchDarkly 集成把这两个强大平台的优势结合起来，让开发者与团队能够把功能管理与可观测性数据结合，从而对发布流程获得更深层的可见性

## 导读

*本文由 LaunchDarkly 产品经理 Tim Cook 与 Grafana Labs 全球生态与 ISV 合作业务发展总监 Logan Smith 共同撰写。*（全文分 3 个小节展开。）

---

[功能管理（feature management）](https://launchdarkly.com/feature-management/)是一套围绕功能开关（feature flag）来开发和测试软件的新兴工具与技术，旨在提升生产力与性能，并改善软件质量。当然，你也需要持续盯住所有这些功能开关，所以把功能管理与可观测性配对起来、以获得对软件开发周期更整体的视角是理所当然的。

为了帮助你管理和维护产品的快速迭代，我们很高兴宣布 Grafana Labs 与 [LaunchDarkly](https://launchdarkly.com/)——一个功能开关与开关管理平台——合作开发了一个集成，帮助你无缝地把 LaunchDarkly 数据接入 Grafana。

本文中，我们会仔细看看这个新的 LaunchDarkly 集成，并演示如何上手，以便你今天就能开始监控你的功能管理框架。

## 什么是 LaunchDarkly？

LaunchDarkly 是一个功能管理平台，帮助开发者更快地创新新功能，同时用「出问题可即时回退」的能力来保护他们。开发者还可以把产品体验定向到任何客户分群，最大化每个功能的商业影响。财富 500 强中有 20% 在使用 LaunchDarkly，它能帮公司渐进式地推出新的应用组件，避开「大爆炸式」技术迁移的噩梦。

> 💡 **译注**：功能开关的价值常被理解为「不用重新部署就能关掉某功能」，但真正让它成为一门「管理」学问的是另外两点：
>
> | 能力 | 朴素理解 | 实际价值 |
> |------|---------|---------|
> | 开关 | 关掉出问题的功能 | 把「回滚」从「重新部署 + 等 CI」缩短到「秒级」，即文中的 instant rewind |
> | 定向（targeting） | 按用户 ID 放开 | 按分群灰度，把爆炸半径从「全量用户」收窄到「1% 内部员工」 |
> | 审计与清理 | —— | 开关会累积成技术债（`if (flag)` 遍布代码），需要平台统一治理 |
>
> 因此「功能开关 + 可观测性」这个组合才有意义：开关决定了**某一刻哪个版本的代码在哪群人身上生效**，而可观测性告诉你**那一刻指标有没有变坏**。两者对齐之后，灰度发布才有判据——否则你只是在盲目地放量。文中把这个对齐落到了具体机制上：LaunchDarkly 把开关变更作为 **annotation** 打进 Grafana，于是指标曲线上会多出竖线，一眼就能看出「变化发生在这个点之后」。

## 为什么是 Grafana + LaunchDarkly？

Grafana Cloud 的 LaunchDarkly 集成把这两个强大平台的优势结合起来，让开发者与团队能够把功能管理与可观测性数据结合，从而对发布流程获得更深层的可见性。

你可以从 LaunchDarkly 集成中获得这些：

1. **实时功能开关监控。** 直接在你的 Grafana 仪表盘中，实时看到功能开关的性能与使用情况。
2. **数据驱动的决策。** 利用 Grafana 强大的可视化能力，把功能开关数据与其他相关指标、日志或事件关联起来。分析功能发布如何影响用户参与度、转化率或任何其他关键绩效指标，让你能基于数据做出明智决策。
3. **顺畅的协作。** 借助一个同时服务于功能管理与可观测性的统一平台，与组织内的干系人分享洞察、仪表盘与报告。
4. **更强的排障能力。** 借助 LaunchDarkly 的 Grafana 集成，你可以轻松调查并排查与功能相关的问题。把性能指标与功能发布关联起来，识别任何可能影响用户体验的异常或回归。

## 如何开始用 Grafana 监控 LaunchDarkly 功能开关

要开始把 LaunchDarkly 与 Grafana 搭配使用，按以下简单步骤操作：

1. 登录你的 Grafana Cloud。你还需要一个拥有 **Annotation writer** 角色的 Grafana [服务账户](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt#service-accounts)及对应的服务账户 token。如果你还没有 Grafana Cloud 账户，可以今天就[注册一个永久免费账户](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。
2. 在 LaunchDarkly 中安装 Grafana 集成。访问 [LaunchDarkly 文档](https://docs.launchdarkly.com/integrations/grafana)了解如何安装与配置。请注意：此功能仅对 LaunchDarkly 的 Pro 或 Enterprise 客户可用。

LaunchDarkly 的 Grafana 集成是这样工作的：它通过 Grafana 的 annotations API 向 Grafana 发送带有事件专属标签的 annotation 事件。Annotation 提供了一种[在可视化上标注事件发生点](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations?pg=blog&plcmt=body-txt)的方式。它们会以竖线和图标的形式展示在图表面板上（例如[时间序列](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)、[状态时间线](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=blog&plcmt=body-txt)或[蜡烛图](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/candlestick/?pg=blog&plcmt=body-txt)）。当你把鼠标悬停在某个 annotation 上时，会看到事件描述与事件标签。文本字段里还可以包含指向其他系统、提供更多细节的链接。

整条链路是这样的：

```
  ┌──────────────┐                     ┌──────────────────────────┐
  │ LaunchDarkly │  功能开关发生变更   │  Grafana annotations API │
  │  （控制面）  │────────────────────▶│  （服务账户 + token）    │
  │              │  携带事件专属 tags  └────────────┬─────────────┘
  └──────────────┘                                  │ 写入 annotation
                                                    ▼
  ┌──────────────┐  指标 / 日志 / 追踪   ┌──────────────────────────┐
  │ 你的应用     │──────────────────────▶│  Grafana 仪表盘          │
  │ 与后端系统   │                       │                          │
  └──────────────┘                       │  │  ← 竖线 = 开关变更   │
                                         │  │                      │
                                         │  ╱╲   ← 指标曲线          │
                                         │ ╱  ╲╱                    │
                                         └──────────────────────────┘

  悬停竖线 → 看到「谁在什么时候改了哪个开关」+ tags + 外链
  → 指标异常与开关变更在同一条时间轴上对上
```

在 LaunchDarkly 中设置好集成后，你就可以开始把 Grafana 连接到偏好的数据源。这正是 Grafana Labs 真正出彩的地方。Grafana Cloud [可连接数百个](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)[最流行的数据源](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，包括数据库、日志管理系统或指标采集器，帮助你在功能管理工作流中充分释放可观测性数据的潜力。

随后，LaunchDarkly 会就任何功能开关、环境或项目的变更向 Grafana 发送事件。如果你希望限制所监控的范围，也可以在 LaunchDarkly 中使用过滤器，限定哪些数据被发送到 Grafana。

从那里，你可以创建自定义 Grafana 仪表盘，把来自 LaunchDarkly 的功能开关数据与其他相关指标、日志或事件结合起来。你还可以把仪表盘、报告与洞察分享给团队与干系人，这能促进协作，改善功能发布、优化用户体验并推动持续改进。

我们希望这个集成对我们的共同用户有价值。试一试，告诉我们你的想法！如果你有任何问题或想分享反馈，可以在 [Grafana Labs 社区 Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #integrations 频道找到我们。

---

## 总结

**关键结论**

- 财富 500 强中有 20% 在使用 LaunchDarkly，它能帮公司渐进式地推出新的应用组件，避开「大爆炸式」技术迁移的噩梦
- 1. 登录你的 Grafana Cloud
- 2. 在 LaunchDarkly 中安装 Grafana 集成

**行文脉络**

- 什么是 LaunchDarkly？
- 为什么是 Grafana + LaunchDarkly？
- 如何开始用 Grafana 监控 LaunchDarkly 功能开关

*（本段由正文结构与核心要点自动整理。）*
