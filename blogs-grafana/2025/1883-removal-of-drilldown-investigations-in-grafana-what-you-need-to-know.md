# Grafana 移除 Drilldown Investigations：你需要知道的事

> 原文标题：Removal of Drilldown Investigations in Grafana: What you need to know
> 原文链接：https://grafana.com/blog/removal-of-drilldown-investigations-in-grafana-what-you-need-to-know/
> 发布日期：2025-12-04

---


## 核心要点

- 1 月 5 日当周： 移除并下线 Grafana Drilldown Investigations 应用
- 现在，随着新年的临近，我们做出了一个艰难的决定：在 OSS 中弃用该功能，并从 Grafana Cloud 中下线它
- 尽管这个功能从未正式 GA，我们还是希望对这个决定保持透明
- 但在实践中，与我们的核心 Drilldown 应用和仪表盘相比，采用率偏低，而额外的侧边面板/UI 面积增加了复杂度，却没有为多数团队带来足够的日常价值
- 经典 Explore 继续保留。 如果你更喜欢手写查询，这条工作流不会消失

## 导读

早在五月，我们推出了 [Grafana Drilldown Investigations 的公开预览](https://grafana.com/whats-new/2025-05-04-introducing-investigations/?pg=blog&plcmt=body-txt)，这个新功能旨在帮助 Grafana OSS 和 Grafana Cloud 用户加速事故响应。（全文分 2 个小节展开。）

---

现在，随着新年的临近，我们做出了一个艰难的决定：在 OSS 中弃用该功能，并从 Grafana Cloud 中下线它。

说明一下，你的 [Drilldown 应用](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/?pg=blog&plcmt=body-txt)（logs、metrics、traces、profiles）不会受影响，经典 Explore 也不会。另外，Drilldown Investigations 不应与 [Grafana Assistant Investigations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/introduction/investigations/?pg=blog&plcmt=body-txt) 混淆，后者对所有 Grafana Cloud 用户仍然可用。

尽管这个功能从未正式 GA，我们还是希望对这个决定保持透明。下面给出时间线、变化内容，以及如何保留你已保存的笔记与链接的策略。

## 背景

Drilldown Investigations 的目标，是给你一个地方去收集并关联来自不同信号——metrics、logs、traces、profiles——的关键发现，让你在处理事故或棘手的性能排查时更快。

听起来很棒，对吧？但在实践中，与我们的核心 Drilldown 应用和仪表盘相比，采用率偏低，而额外的侧边面板/UI 面积增加了复杂度，却没有为多数团队带来足够的日常价值。

与其把 Investigations 推到 GA，我们做了这个艰难的决定：弃用它，并把精力重新投入到你花时间最多的地方——Drilldown 应用、仪表盘，以及信号之间的引导式跳转。（如果你是 Drilldown 新手，想了解它与经典 Explore 的区别，[这里有背景介绍](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=removal-of-drilldown-investigations-in-grafana-what-you-need-to-know&plcmt=in-text)。）

下图示意本次变更的边界：

```
     保留 unchanged                    移除 removed
  ┌────────────────────────┐    ┌────────────────────────────┐
  │ Metrics / Logs /       │    │ Drilldown Investigations   │
  │ Traces / Profiles      │    │  （侧边面板 + 收集项）     │
  │ Drilldown 应用         │    │ · Cloud：下线              │
  │                        │    │ · OSS：标记 deprecated     │
  │ 经典 Explore           │    └────────────────────────────┘
  │                        │    ┌────────────────────────────┐
  │ Grafana Assistant      │    │ 已保存的 investigation      │
  │ Investigations         │    │ 笔记/条目（Cloud 不再可用） │
  └────────────────────────┘    └────────────────────────────┘
```

关键点：底层遥测数据完全不动，受影响的只是"收集与备注"这一层。

### **不变的部分**

- **Metrics Drilldown、Logs Drilldown、Traces Drilldown 和 Profiles Drilldown 继续保留。** 这些是你们许多人每天依赖的无查询、点选式体验。它们仍然是让你从"好像有点不对"最快走到相关服务、Pod、Span 或 Profile 的方式。
- **经典 Explore 继续保留。** 如果你更喜欢手写查询，这条工作流不会消失。

### **变化的部分（Grafana Cloud）**

- Drilldown Investigations 应用（那个让你跨 Drilldown 应用收集条目、添加笔记/markdown、查看时间线或时间段对比的侧边栏体验）将从 Grafana Cloud 中移除。已存在的 "investigations" 产物（你的笔记与条目列表）在移除后将不再可用。

### **变化的部分（Grafana OSS）**

- Drilldown Investigations 应用插件将在 Plugin Catalog 中被标记为 deprecated，并最终移除，未来无法在 OSS Grafana 中安装。

### **时间安排**

- **1 月 5 日当周：** 移除并下线 Grafana Drilldown Investigations 应用
- **1 月 5 日当周：** 移除 Grafana Drilldown Investigations 文档

## 你现在该做什么（迁移选项）

如果你目前正在使用 Drilldown Investigations 应用，接下来有几种选择。若有其他问题，请联系你的 Grafana Cloud 客户经理。如果你在 OSS 中使用该功能，请在 [Grafana 社区 Slack](https://slack.grafana.com/?pg=removal-of-drilldown-investigations-in-grafana-what-you-need-to-know&plcmt=in-text) 里提出。

### 把 investigation 转成仪表盘

如果某个 investigation 已经收集了对味的面板与评论，[从 investigation 创建仪表盘](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/investigations/investigations/?pg=blog&plcmt=body-txt)，即可把它的结构保留在一个标准仪表盘里。这是一键保留"活文档"的最佳方式，你的团队可以继续迭代它。

### 复制你想保留的笔记与链接

Investigations 的主体其实是"指针"和 markdown，用来给你的遥测数据补充上下文。如果你在某个 Grafana Drilldown Investigation 中存了重要信息，请在移除日期之前，把你关心的评论复制到 runbook、工单或仪表盘中。（你底层的遥测数据不会改变。）

### 使用 Assistant Investigations（Grafana Assistant 的一部分）

[Grafana Assistant Investigations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/introduction/investigations/?pg=blog&plcmt=body-txt) 不是 Drilldown Investigations 的替代品；它是一个全新的功能，支持运行 investigation。

该功能让你可以自主、异步地调查事故。并且得益于与我们 AI 驱动的聊天机器人 Grafana Assistant 的紧密集成，你还可以执行一系列后续动作（构建仪表盘、创建查询、创建告警等）。

> 💡 **译注**：注意"investigation"这个词在此处有三层含义容易混淆——Drilldown Investigations 是待下线的侧边栏收集器；Assistant Investigations 是 AI 驱动的异步调查；而"底层遥测数据"（metrics/logs/traces/profiles）始终保存在 Mimir/Loki/Tempo/Pyroscope 中，三者互不依赖。

---

## 总结

**关键结论**

- 1 月 5 日当周： 移除并下线 Grafana Drilldown Investigations 应用
- 现在，随着新年的临近，我们做出了一个艰难的决定：在 OSS 中弃用该功能，并从 Grafana Cloud 中下线它
- 尽管这个功能从未正式 GA，我们还是希望对这个决定保持透明

**行文脉络**

- 背景
- 你现在该做什么（迁移选项）

*（本段由正文结构与核心要点自动整理。）*
