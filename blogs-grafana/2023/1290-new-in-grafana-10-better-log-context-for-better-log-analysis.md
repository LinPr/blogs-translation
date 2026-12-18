# Grafana 10 新功能：更好的日志上下文，更好的日志分析

> 原文标题：New in Grafana 10: Better log context for better log analysis
> 原文链接：https://grafana.com/blog/new-in-grafana-10-better-log-context-for-better-log-analysis/
> 发布日期：2023-09-13

---


## 核心要点

- 而且现在不再是只显示匹配日志前后各 10 行，下拉菜单允许你查看多达 50 行，在查询语境下给你更开阔的日志流视野
- 为了减少手动关联日志的负担，我们在 Grafana 10 中升级了日志上下文（log context）功能
- 借助 Grafana 10 中增强的日志上下文功能，你会体验到更好的导航，以及一套与 Explore 中日志可视化更一致的 UI
- %3Aquality(90)%2F&w=3840&q=75)
- 尽管我们对 Grafana 10 中日志上下文的改进很满意，但我们不会止步于此

## 导读

这是一个常见（也很烦人）的场景：有个事故要排查，或者应用出了点问题，你发现自己只能手动翻日志定位元凶，用 `grep -c` 之流去数模式出现了多少次 —— 只有计数，既没有上下文，也没有任何关联。（全文分 3 个小节展开。）

---

为了减少手动关联日志的负担，我们在 [Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=new-in-grafana-10-better-log-context-for-better-log-analysis&plcmt=in-text) 中升级了[日志上下文（log context）](https://grafana.com/docs/grafana/latest/explore/logs-integration/?pg=new-in-grafana-10-better-log-context-for-better-log-analysis&plcmt=in-text#log-context)功能。日志上下文让你能看到匹配查询的那条日志前后的额外若干行，从而更细致地了解某条错误日志因何而起、之后又发生了什么。（毕竟，多元宇宙中最惨的日志行是什么？是那条没有上下文的日志行 —— 至少 Grafana Labs 软件工程师、Grafana Loki Tech Lead Ed Welch 在 [Grafana Labs Big Tent 播客](https://grafana.com/blog/2022/05/16/all-things-logs-best-practices-for-logging-and-grafana-loki/?pg=new-in-grafana-10-better-log-context-for-better-log-analysis&plcmt=in-text)上是这么说的。）

本文将介绍重新设计的 UI，以及一个用于日志查询的新工具。凭借 Grafana 日志上下文的最新改进，你不再局限于查看单个日志行关联的 traceID 或 header；相反，你可以围绕目标日志行前后多行日志去识别模式与关联 —— 最终获得对全局更完整的把握。

## Grafana 中全新升级的日志上下文体验

借助 Grafana 10 中增强的日志上下文功能，你会体验到更好的导航，以及一套与 Explore 中日志可视化更一致的 UI。我们为日志行做了配色，并把时间戳内嵌到每条日志条目中，你可以点击单条日志行查看详细信息，甚至可以选择性展示某些标签，聚焦真正重要的内容。

%3Aquality(90)%2F&w=3840&q=75)

此外，日志上下文改用模态视图，为日志分析提供了更专注的环境。当你把鼠标悬停在每条日志行右侧、点击弹出的 **Show context** 按钮时，该日志行会被置于屏幕中央，前后日志条目一并展示，从而凸显导致该事件的前序动作。

%3Aquality(90)%2F&w=3840&q=75)

原始日志行在可滚动的模态框中会保持「粘性」固定，确保你始终有一个参照点。而且现在不再是只显示匹配日志前后各 10 行，下拉菜单允许你查看多达 50 行，在查询语境下给你更开阔的日志流视野。

我们现在还会在日志行上方直接显示实际执行的 context 查询，消除任何关于「到底跑了什么查询」的困惑。这确保你始终清楚自己所处的具体上下文。

## 认识 Loki 日志上下文查询编辑器

为了让你能修改日志上下文查询，我们引入了一个强大的新工具 —— Loki 日志上下文查询编辑器。点击日志上下文查询预览即可激活它。在编辑器里，你可以从日志流中移除一个或多个标签过滤器，从而修改搜索条件。如果原查询用了 parser，你还可以利用解析出的标签过滤器来细化搜索。

%3Aquality(90)%2F&w=3840&q=75)

假设你碰到一条含有 traceId 的错误日志，想看看共享同一个 traceId 的其他日志行。这正是日志上下文查询编辑器的用武之地：对于结构化日志，如果你的原查询用了 parser，例如 `{compose_project="docker-compose"} | logfmt`，你就可以选中 traceID 来细化搜索，查看共享该 traceID 的所有日志行。

此外，**Widen the search** 选项允许你移除 `job`、`host` 之类的标签过滤器。这样你就能跨所有 job、所有 host 查找带有指定 traceID 的日志，从而灵活地按自己的需要定制日志分析。

## Grafana 日志上下文的下一步

尽管我们对 Grafana 10 中日志上下文的改进很满意，但我们不会止步于此。我们已经在展望如何让日志分析过程更高效、更直观。

在我们的规划中，正在探索让日志上下文记住 context 视图中已选中与已移除标签的能力。这样你就不必每次发起新查询都重复同样的选择。

我们也考虑引入无限滚动，让浏览日志行更顺畅。

最后，我们正考虑把日志上下文集成进 Grafana 看板，让你在一个地方获得日志的完整视图。

我们很想听听你对日志上下文改进的看法，以及你希望 Grafana 接下来做什么。请访问 [GitHub 上的 Grafana](https://github.com/grafana/grafana)，或在 [Grafana Labs Community Slack](https://grafana.slack.com/) 的 #grafana 频道联系团队。

下图对比新旧日志上下文体验：

```
  旧版（Grafana 9.x）                 新版（Grafana 10）
  ┌──────────────────────┐          ┌────────────────────────┐
  │ 匹配行前后各 10 行   │          │ 模态视图，居中展示     │
  │ 无时间戳配色         │          │ 前后最多 50 行（可选） │
  │ 查询不可见           │          │ 顶部展示执行的查询     │
  │ 无法改过滤条件       │   ───▶   │ Query editor：可删标签 │
  └──────────────────────┘          │ / 用解析出的字段过滤   │
                                    └────────────────────────┘
```

从「只能看」到「可以改」，日志上下文查询编辑器把排查从被动阅读变成了主动搜索。

> 💡 **译注**：log context 查询本质上是以原日志行的**标签集**（如 `job`、`host`、`traceID`）为线索，拉取同一日志流附近的若干行。由于 Loki 只索引标签，能拿到多少上下文取决于你在标签/解析字段上保留了多少维度 —— 这也是为什么「Widen the search」（放宽标签过滤）在跨服务排查时特别有用。

*上手 Grafana 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们有慷慨的永久免费套餐，也有覆盖各种场景的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 而且现在不再是只显示匹配日志前后各 10 行，下拉菜单允许你查看多达 50 行，在查询语境下给你更开阔的日志流视野
- 为了减少手动关联日志的负担，我们在 Grafana 10 中升级了日志上下文（log context）功能
- 借助 Grafana 10 中增强的日志上下文功能，你会体验到更好的导航，以及一套与 Explore 中日志可视化更一致的 UI

**行文脉络**

- Grafana 中全新升级的日志上下文体验
- 认识 Loki 日志上下文查询编辑器
- Grafana 日志上下文的下一步

*（本段由正文结构与核心要点自动整理。）*
