# 如何在 Grafana 中不写 PromQL 也能探索指标

> 原文标题：How to explore metrics without PromQL queries in Grafana
> 原文链接：https://grafana.com/blog/how-to-explore-metrics-without-promql-queries-in-grafana/
> 发布日期：2024-05-15

---


## 核心要点

- 用 transformations 更充分利用数据的 10 种方式
- 今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案
- Explore Metrics 在 Grafana 11 中处于公开预览阶段，它消除了这道门槛，让用户无需编写 PromQL 查询就能轻松浏览指标
- Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展
- 想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的「Grafana 11 Deep Dive」场次，现已可按需观看

## 导读

用 transformations 更充分利用数据的 10 种方式；今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案；Explore Metrics 在 Grafana 11 中处于公开预览阶段，它消除了这道门槛，让用户无需编写 PromQL 查询就能轻松浏览指标。全文分 6 个小节展开。

---

> 注：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

在 GrafanaCON 2024 上，Grafana 创始人 Torkel Ödegaard 介绍了 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)，其功能集与我们自 [2013 年 OSS 项目发布](https://grafana.com/blog/2023/12/05/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)以来一直坚持的目标一致。

「Grafana 从最初到现在的核心使命，是通过良好的 UX 设计、对易用性的关注，以及给用户的灵活性与自由，让可观测性变得简单而强大。」Torkel 说。

这些年来，我们以各种方式朝这个方向努力——[创造更易用的强大查询编辑器](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)；改进[构建面板与仪表盘](https://grafana.com/blog/2024/01/23/grafana-10.3-release-canvas-panel-updates-multi-stack-data-sources-and-more/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text#improved-tooltips-for-data-visualization)的方式；更新你[浏览数据](https://youtu.be/IhpghtVykLc)的方式；或通过[数据链接](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)让探索、串联仪表盘更简单。

但我们总会问：Grafana 怎样才能做得更好？学习搭建仪表盘需要一些时间，而即便最先进的仪表盘有时也可能过于静态。那么，如果 Grafana 能动态地、即时地为你完成这一切呢？

在 [Grafana 11](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)——现已正式可用的最新大版本——中，我们很高兴推出 Explore Metrics：一种无需查询的体验，让你轻松浏览 Prometheus 兼容指标、识别异常，只需点几下就能发现洞察——而且完全不用写 PromQL。

## Explore Metrics 如何工作

在 Grafana Labs，我们热爱指标，花大量时间精心编写 [PromQL 查询](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)来回答问题、构建精美的 Grafana 仪表盘。然而，并非人人都是 PromQL 高手，而在事故处理最紧张的时候，你最不想做的事就是*再一次*去搜索那条能把热力图画出来的正确查询。

Explore Metrics 在 Grafana 11 中处于公开预览阶段，它消除了这道门槛，让用户无需编写 PromQL 查询就能轻松浏览指标。因此，你不再需要管理 label，Explore Metrics 让你立刻潜入数据，其功能会为你展示：

- **指标细分（Metrics breakdown）：** 按 label 轻松切分指标，快速识别异常并排查问题。
- **智能可视化：** 自动为你的指标类型选择正确的可视化方式，省时省力，不必猜。
- **相关指标：** 呈现与你当前选择相关的其他指标，为你的分析提供更广阔的上下文。
- **抽屉中的附加数据：** Explore in a drawer 功能让你在覆盖于仪表盘之上的抽屉里查看指标，在不丢失当前位置的情况下获得额外内容。
- **用户步骤历史：** 查看你在指标及其过滤条件中的浏览历史，便于回溯并引用你分析过程中的某些环节。

下图示意 Explore Metrics 从「选指标」到「看细分」的探索路径：

```
  ┌──────────────────────────────────────────────────────────────┐
  │  Explore > Metrics                                           │
  └───────────────────────────────┬──────────────────────────────┘
                                  ▼
                    ┌──────────────────────────┐
                    │ 1. 列出可用指标          │
                    │    (无需写 PromQL)       │
                    └────────────┬─────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │ 2. 选中某指标            │
                    │    → 自动选择可视化类型  │
                    └────────────┬─────────────┘
                                 ▼
        ┌────────────────────────┴────────────────────────┐
        ▼                        ▼                        ▼
┌───────────────┐      ┌──────────────────┐      ┌──────────────────┐
│ 按 label 细分 │      │ 相关指标推荐     │      │ 步骤历史回溯     │
│ 定位异常维度  │      │ 扩大分析上下文   │      │ 回到某一步       │
└───────────────┘      └──────────────────┘      └──────────────────┘
        └────────────────────────┬────────────────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │ 抽屉中查看 (不离开仪表盘)│
                    └──────────────────────────┘
```

下面是 Explore Metrics 上手的演示，以及如何下钻指标查看细分和相关指标。

## 在 Grafana 11 中开始使用 Explore Metrics

Explore Metrics 在 Grafana 11 中处于公开预览阶段。你可以从 Grafana 菜单的 **Explore** > **Metrics** 进入。想了解更多，请查阅我们的 [Explore Metrics 文档](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=blog&plcmt=body-txt)。

或者，你也可以在 [Grafana Play 环境](https://play.grafana.org/explore/metrics)里试试 Explore Metrics。

## 进一步了解 Grafana 11

Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展。进一步了解有哪些新东西，包括

- [用 transformations 更充分利用数据的 10 种方式](https://grafana.com/blog/2024/05/14/grafana-transformations-10-new-ways-to-get-more-out-of-your-data/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)
- [Grafana Alerting 中用于更快事故响应的最新工具](https://grafana.com/blog/2024/05/14/grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)
- [如何用 Canvas 面板中的新特性构建自定义可视化](https://grafana.com/blog/2024/05/14/canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)

想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的[「Grafana 11 Deep Dive」](https://grafana.com/about/events/grafanacon/2024/grafana-11-deep-dive/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)场次，现已可按需观看。

Grafana 11 全部新特性的详尽清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

## 升级到 Grafana 11

[今天下载 Grafana 11](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号吧。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从更早版本升级的用户提供了分步说明，以确保平滑过渡。

## 加入 Grafana Labs 社区

一如往常，我们很乐意听到 Grafana 社区的声音。我们想知道你如何使用 Explore Metrics，也欢迎任何反馈。你可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text) 的 #grafana 频道找到团队。

我们也邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你对新特性的体验、讨论最佳实践，并探索把这些更新整合进你工作流的创意方式。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=how-to-explore-metrics-without-promql-queries-in-grafana&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵反馈，你们的贡献对持续改进 Grafana 至关重要。你们的热情与投入，激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

*上手 Grafana 11 最简单的方式是用*[*Grafana Cloud*](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)*。我们提供慷慨的 Cloud Free 套餐，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Explore Metrics 并不是把 PromQL 藏起来，而是在后台按指标的 metadata（类型、label 集合、单位）自动组合出常见查询：counter 类型套 `rate()` 画折线，直方图类型选 heatmap，并按 label 值生成细分筛选。因此它的定位是「探索与定位」——先用它快速找到可疑指标和维度，再回到 PromQL/查询编辑器把它固化成仪表盘与告警。

---

## 总结

**关键结论**

- 用 transformations 更充分利用数据的 10 种方式
- 今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案
- Explore Metrics 在 Grafana 11 中处于公开预览阶段，它消除了这道门槛，让用户无需编写 PromQL 查询就能轻松浏览指标

**行文脉络**

- Explore Metrics 如何工作
- 在 Grafana 11 中开始使用 Explore Metrics
- 进一步了解 Grafana 11
- 升级到 Grafana 11
- 加入 Grafana Labs 社区
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
