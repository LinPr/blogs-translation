# 如何把 Grafana Drilldown 与 Loki 搭配使用，更快获得日志洞察

> 原文标题：How to pair Grafana Drilldown with Loki for faster logging insights
> 原文链接：https://grafana.com/blog/how-to-pair-grafana-drilldown-with-loki-for-faster-logging-insights/
> 发布日期：2025-11-18

---


## 核心要点

- 同一主题的片段，提供更多背景
- 所以，无论你是刚接触 Loki，还是已经精通 LogQL，我们都来展示一下如何加速排障、降低基础设施与应用上的 MTTR
- 本质上，它把一条查询拆成多条独立查询，依次执行；当你面对海量数据、又希望避免对单个字符串触发限流时，这一点尤其重要
- 日志能告诉我们大量关于系统状态的信息，但也可能让人有点招架不住
- 没人愿意把时间浪费在无穷无尽的日志行里翻找，这也是我们持续投入 Grafana Logs Drilldown 的原因——它是一个帮你更快找到所需信息的工具

## 导读

日志能告诉我们大量关于系统状态的信息，但也可能让人有点招架不住。没错，Grafana Loki——以及由 Loki 驱动的 Grafana Cloud Logs——重新构想了日志聚合系统满足现代工程需求的方式，但日志本身的性质决定了它的体量依然巨大。（全文分 1 个小节展开。）

---

没人愿意把时间浪费在无穷无尽的日志行里翻找，这也是我们持续投入 [Grafana Logs Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt) 的原因——它是一个帮你更快找到所需信息的工具。借助 Logs Drilldown，你可以轻松过滤日志，用 volumes 与文本模式深入挖掘数据，获得自动生成的可视化，并发现相关联的日志——全程都不用写查询。

自[去年推出该应用](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=blog&plcmt=body-txt)以来，我们做了大量改进，所以想分享一些我们最喜欢的技巧，帮你把 Logs Drilldown 用到位。我们也会附上 [GrafanaCON 2025 演讲](https://grafana.com/events/grafanacon/2025/logs-drilldown-grafana-loki/?pg=blog&plcmt=body-txt)中同一主题的片段，提供更多背景。

所以，无论你是刚接触 Loki，还是已经精通 LogQL，我们都来展示一下如何加速排障、降低基础设施与应用上的 MTTR。

下图示意 Drilldown 与 Loki 的关系：

```
   ┌────────────────────────────────────────┐
   │        Grafana Logs Drilldown          │
   │  labels → patterns → fields → 日志行   │
   └───────────────┬────────────────────────┘
                   │ 自动生成 LogQL（用户不写查询）
                   ▼
   ┌────────────────────────────────────────┐
   │              Grafana Loki              │
   │  querier → ingester / store → chunks   │
   └───────────────┬────────────────────────┘
                   ▼
              object storage
```

用户只需点选 labels 与 pattern，Drilldown 把它们翻译成 LogQL 再下发到 Loki，逐层收窄数据范围。

## 分片（shard）你的查询

取数是 Drilldown 体验中必不可少的一环，而[自动流分片（automatic stream sharding）](https://grafana.com/docs/loki/latest/operations/automatic-stream-sharding/?pg=blog&plcmt=body-txt)确实能帮助更快拿到结果。本质上，它把一条查询拆成多条独立查询，依次执行；当你面对海量数据、又希望避免对单个字符串触发限流时，这一点尤其重要。

一旦启用自动流分片，Drilldown 会向 Loki 询问 `__stream_shard__` 的取值；如果返回了值，它就会据此分组，以更小的顺序片段执行当前查询。想快速看看实际效果，请看下面的片段：

> 💡 **译注**：`__stream_shard__` 是 Loki 在查询期内动态生成的虚拟 label，用来把一个大的 stream 拆成若干可并行的分片。它与 `split_by_interval` 等 query frontend 能力配合，主要解决"单条查询过大被限流、或 querier 内存打爆"的问题，而不是改变最终结果集。

---

## 总结

**关键结论**

- 同一主题的片段，提供更多背景
- 所以，无论你是刚接触 Loki，还是已经精通 LogQL，我们都来展示一下如何加速排障、降低基础设施与应用上的 MTTR
- 本质上，它把一条查询拆成多条独立查询，依次执行；当你面对海量数据、又希望避免对单个字符串触发限流时，这一点尤其重要

**行文脉络**

- 分片（shard）你的查询

*（本段由正文结构与核心要点自动整理。）*
