# 用 Grafana Drilldown 新增的一键集成，快速从探索走向行动

> 原文标题：Quickly go from exploration to action with new one-click integrations in Grafana Drilldown
> 原文链接：https://grafana.com/blog/quickly-go-from-exploration-to-action-with-new-one-click-integrations-in-grafana-drilldown/
> 发布日期：2026-03-16

---


## 核心要点

- 降低新团队上手 PromQL/LogQL/TraceQL 的门槛
- 减少配置时间，让用户专注于重要的事，而不是每次都要定制体验
- Grafana Drilldown 系列应用提供了一种免查询（queryless）、点击式的 metrics、logs、traces 与 profiles 探索方式
- 这些集成的设计目标，是让 Drilldown 应用成为你 Grafana 可观测性工作流的"连接组织"
- 无论你是 PromQL 新手还是资深 SRE，这些一键动作都降低了"对你发现的东西采取行动"的门槛

## 导读

Grafana Drilldown 系列应用提供了一种免查询（queryless）、点击式的 metrics、logs、traces 与 profiles 探索方式。但找到洞察只是工作的一半——你还需要对它采取行动。（全文分 2 个小节展开。）

---

以前，这意味着离开 Drilldown、手动复制查询、在 Grafana 的 dashboard、Alerting 与 "Explore" 界面之间来回跳转，才能接着往下做。但我们很高兴地告诉你，这一点已经改变：现在这些 [Drilldown 应用](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/?pg=quickly-go-from-exploration-to-action-with-new-one-click-integrations-in-grafana-drilldown&plcmt=in-text) 直接与 Grafana 的核心功能集成，让你一键从探索走向行动。

通过消除上下文切换和手动复制查询，你在 Grafana 里导航的时间更少，解决问题的时间更多。要讲的内容很多，我们把每个新功能逐一拆解：先回顾改了什么，再补充一些如何最大化利用这些更新的背景。

## 为什么这些新的 Drilldown 集成很重要

这些集成的设计目标，是让 Drilldown 应用成为你 Grafana 可观测性工作流的"连接组织"。概括来说，它们有助于：

- 缩短从洞察到行动的时间
- 消除上下文切换与手动复制查询
- 降低新团队上手 PromQL/LogQL/TraceQL 的门槛
- 改善跨团队协作
- 减少配置时间，让用户专注于重要的事，而不是每次都要定制体验

无论你是 PromQL 新手还是资深 SRE，这些一键动作都降低了"对你发现的东西采取行动"的门槛。再加上共享保存搜索（shared saved searches）与预配置日志列等能力，整个团队从打开应用的那一刻起，就能享受更一致、更协作的体验。

## 把面板添加到仪表盘

- **它是什么**：Metrics Drilldown 与 Logs Drilldown 中的 "Add to dashboard" 功能
- **它做什么**：从 Drilldown 应用直接把面板添加到仪表盘
- **旧做法**：前往 Explore → **Add to dashboard** → **Save**
- **新做法**：点击 **Add to dashboard** → 选择仪表盘（新建或已有）→ **Save**
- **为什么重要**：在几秒内把探索性视图变成永久的仪表盘面板，无需上下文切换

当你发现一个值得长期跟踪的指标或日志模式时，你会想把它放到仪表盘上。以前这需要大量手工输入，但现在 Metrics Drilldown 与 Logs Drilldown 都在面板头部直接提供了 "Add to dashboard" 按钮。点击它，选择新建或已有仪表盘，面板就会被添加进去，查询与时间范围都已配置好。

例如，假设你正在调查请求延迟的尖峰，并希望在往后持续关注它。与其在仪表盘里从头重建那个视图，你可以在几秒内添加它，然后继续手头的事。

下图对比旧流程与新流程的步骤差异：

```
  旧流程（跨界面、需复制）
     Drilldown ──▶ Explore ──▶ Add to dashboard ──▶ Save ──▶ 仪表盘
        ①发现        ②切换       ③手工输入            ④保存
     └────────── 上下文切换 + 查询复制 ──────────┘

  新流程（面板头部一键）
     Drilldown ──▶ [Add to dashboard] ──▶ 选择 dashboard ──▶ Save
        ①发现              ②一键                ③新建/已有      ④完成
     └────── 查询与时间范围自动带入，无复制 ──────┘
```

> 💡 **译注**：这里的价值不只是"少点几次"，而是**探索与固化之间缺少了断点**。可观测性工作流里有个反复出现的损耗：在 Explore/Drilldown 这类临时视图里找到有价值的东西，但把它变成长期资产（dashboard 面板、告警规则）需要手工搬运查询语句，搬运过程中容易出错、也容易因为麻烦而干脆放弃——结果"发现"没有沉淀。把 "Add to dashboard" 放进面板头部，等于承认探索视图本身就是仪表盘面板的一个来源形态，查询与时间范围原样带过去。对不熟悉 PromQL/LogQL/TraceQL 的团队来说，这一点尤其关键：他们可以在不写查询的前提下产出正式面板。

---

## 总结

**关键结论**

- 降低新团队上手 PromQL/LogQL/TraceQL 的门槛
- 减少配置时间，让用户专注于重要的事，而不是每次都要定制体验
- Grafana Drilldown 系列应用提供了一种免查询（queryless）、点击式的 metrics、logs、traces 与 profiles 探索方式

**行文脉络**

- 为什么这些新的 Drilldown 集成很重要
- 把面板添加到仪表盘

*（本段由正文结构与核心要点自动整理。）*
