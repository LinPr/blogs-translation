# Grafana Labs 收购 Logline，加速"大海捞针"式日志查询

> 原文标题：Grafana Labs acquires Logline to accelerate needle-in-the-haystack log queries
> 原文链接：https://grafana.com/blog/grafana-labs-acquires-logline/
> 发布日期：2026-04-21

---


## 核心要点

- 这就是为什么今天在 GrafanaCON 2026 上，我们很高兴分享：Grafana Labs 已收购 Logline，一家专注于"大海捞针"式查询与全文搜索执行的公司
- 想了解更多关于大海捞针式查询与 Loki 新架构的信息，请务必查看 GrafanaCON 2026 开幕主题演讲与 Loki 深潜会议的点播回放
- 这些改进，加上即将进入 Loki 的其它重大架构变更，可以支持更快的大规模扫描、把 stream 基数的影响降到最低，并提升分析型工作负载的性能
- 但在大规模场景下，涉及高度唯一值的搜索——比如 request ID 或 job ID——会变得更困难，查询返回结果需要更长时间
- 最终结果是，在不改变 Loki 核心设计的前提下，从大型数据集中找出具体的、高度唯一的值变得快得多

## 导读

从一开始，Loki 就围绕一个简单的目标设计：让日志管理在规模上成本高效、更易运维。正是这一专注，让团队一次又一次地转向这个开源、可水平扩展、高可用的日志聚合系统——它也是 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=grafana-labs-acquires-logline&plcmt=in-text) 的引擎。

---

[Loki](https://grafana.com/docs/loki/latest/?pg=grafana-labs-acquires-logline&plcmt=in-text) 由基于 label 的索引方式驱动，这让存储成本保持低廉、运维保持轻量。对大多数用例而言，这种设计效果极佳。但在大规模场景下，涉及高度唯一值的搜索——比如 request ID 或 job ID——会变得更困难，查询返回结果需要更长时间。

随着用户推进到更大的数据集和更苛刻的用例，我们希望扩展 Loki 的能力，同时不牺牲让它如此有效的成本与简洁。

这就是为什么今天在 [GrafanaCON 2026](https://grafana.com/events/grafanacon/?pg=grafana-labs-acquires-logline&plcmt=in-text) 上，我们很高兴分享：Grafana Labs 已收购 Logline，一家专注于"大海捞针"式查询与全文搜索执行的公司。

Logline 由 Jason Nochlin 创立，他是一位创业者与工程领导者，此前曾是 Teleport Data 的 CEO，该公司于 2021 年 5 月被 Fivetran 收购。机缘巧合下，Jason 两年前在一个行业活动上遇到了 Grafana Labs 企业业务发展高级总监 Logan Smith，一次关于 Loki 成长阵痛的对话埋下了种子。

正如 Jason 所说："那次对话之后，我开始思考在对象存储之上做索引的新方法。花了不少时间，但最终我有了突破，并想，'哇，我可能摸到了什么——也许 Grafana Labs 会有兴趣。'"

通过这次收购，Logline 为 Loki 带来了一种新的索引方式，专门为对象存储之上的高基数属性设计。最终结果是，在不改变 Loki 核心设计的前提下，从大型数据集中找出具体的、高度唯一的值变得快得多。

"我们希望缩短执行这些搜索所需的时间，而不必引入计算代价高得多的技术，"Jason 说。"所以 Logline 是两全其美：我们用比市面上任何方案都简单得多的索引来加速那些大海捞针式的搜索。"

本周在 GrafanaCON 上分享的早期基准显示：在 Loki 中查询一个全局唯一标识符（UUID），此前要扫描 3.5 TB 数据且没有返回结果，现在用 Logline 只扫描 8 GB——**扫描数据量减少 99.7%**。

这些改进，加上即将进入 Loki 的[其它重大架构变更](https://grafana.com/events/grafanacon/agenda/loki-petabyte-scale-logging-architecture/?pg=grafana-labs-acquires-logline&plcmt=in-text)，可以支持更快的大规模扫描、把 stream 基数的影响降到最低，并提升分析型工作负载的性能。

Grafana Labs 与 Logline 的契合远不止技术层面。除了我们对开源社区共同的承诺与珍视，Jason 对 Logline 的模式也与我们让可观测性对每个人都更简单、更易得、更成本高效的目标一致。

"让可观测性无处不在、同时把成本控制住，这个使命真正打动了我，"Jason 回忆道。"在这个领域里你通常看不到这种组合。"

大海捞针式日志查询目前已在 Grafana Cloud Logs 中以受限私有预览形式提供；请联系你的销售代表了解更多。我们正努力在来年随 Loki 的下一个重大版本把它们带给 Loki OSS 用户。

想了解更多关于大海捞针式查询与 Loki 新架构的信息，请务必查看 [GrafanaCON 2026 开幕主题演讲](https://grafana.com/events/grafanacon/agenda/keynote/?pg=grafana-labs-acquires-logline&plcmt=in-text)与 [Loki 深潜会议](https://grafana.com/events/grafanacon/agenda/loki-petabyte-scale-logging-architecture/?pg=grafana-labs-acquires-logline&plcmt=in-text)的点播回放。

同时，我们欢迎 Jason 加入 Grafana Labs 以及我们更广泛的开源社区。

*想了解本次以及 GrafanaCON 2026 所有其它激动人心的更新，请查看我们的* *[公告博客文章](https://grafana.com/blog/grafanacon-2026-announcements?pg=grafana-labs-acquires-logline&plcmt=in-text)**。*

下图对比传统 label 索引与 Logline 的索引路径：

```
  查询：找到一个特定 UUID 的那几行日志

  ① Loki 传统 label 索引（无该 UUID 的 label）
     ┌────────────────────────────────────────────┐
     │ label 索引只能定位到 stream（如 job=api）  │
     │ → 该 stream 内全部 chunk 必须解压 + 扫描   │
     │ → 扫描 3.5 TB，且可能压根没有结果          │
     └────────────────────────────────────────────┘

  ② Logline：面向高基数属性的索引（仍在对象存储上）
     ┌────────────────────────────────────────────┐
     │ 为高唯一值建立轻量索引                     │
     │ → 先按索引把候选集缩到极小                 │
     │ → 只解压需要的那部分 chunk                 │
     │ → 扫描 8 GB（-99.7%）                      │
     └────────────────────────────────────────────┘

  关键约束：不改变 Loki 的核心设计
            （对象存储为底、label 索引、无全量倒排）
```

> 💡 **译注**："大海捞针"是 Loki 这套设计的**结构性代价**，不是 bug。Loki 之所以便宜，正是因为它只索引 label 而不索引内容——所以当你要找的恰好是 label 里没有的高度唯一值（UUID、request ID、trace ID），它就退化成暴力全扫。而这类查询恰恰是排障时最常发的：拿到一个错误日志里的 trace ID，想回溯所有相关日志。Logline 的思路很聪明：**不推翻"对象存储 + 无全量倒排"这个成本前提，只针对高基数属性加一层轻量索引**，把"先缩候选集、再解压扫描"两步分开。99.7%（3.5 TB → 8 GB）这个数字要谨慎看待——它是针对"扫了一大片却没有结果"这种最坏情况的，普通查询不会有这种量级的改善。另外注意交付节奏：**先私有预览（Cloud），再随下一个 Loki 大版本给 OSS**，这是 Grafana Labs 一贯的先云后开源的路径，也解释了为什么它同时强调"不改变核心设计"——保证 OSS 版最终能拿到同样的能力。

---

## 总结

**关键结论**

- 这就是为什么今天在 GrafanaCON 2026 上，我们很高兴分享：Grafana Labs 已收购 Logline，一家专注于"大海捞针"式查询与全文搜索执行的公司
- 想了解更多关于大海捞针式查询与 Loki 新架构的信息，请务必查看 GrafanaCON 2026 开幕主题演讲与 Loki 深潜会议的点播回放
- 这些改进，加上即将进入 Loki 的其它重大架构变更，可以支持更快的大规模扫描、把 stream 基数的影响降到最低，并提升分析型工作负载的性能

*（本段由正文结构与核心要点自动整理。）*
