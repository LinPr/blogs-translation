# Grafana Tempo 2.6 发布：性能改进与新的 TraceQL 特性

> 原文标题：Grafana Tempo 2.6 release: performance improvements and new TraceQL features
> 原文链接：https://grafana.com/blog/grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features/
> 发布日期：2024-09-06

---


## 核心要点

- Tempo 2.6 中我们正在移除 RF3（Replication Factor 3，三副本）指标，并用性能更好的 RF1 实现替代
- 如果你想更深入，别犹豫，直接跳到 Grafana Tempo 2.6 发布说明或 changelog
- 全部构建在 vParquet4 后端之上——它已升级为 Tempo 中的默认块格式
- vParquet4 原生、无缝地支持数组
- 迁移到 RF1 TraceQL metrics 需要多花一点时间，但我们知道这份等待是值得的

## 导读

[Grafana Tempo 2.6](https://github.com/grafana/tempo/releases/tag/v2.6.0) 来了，带来性能改进与一箩筐新的 TraceQL 特性！（全文分 4 个小节展开。）

---

观看上方视频了解新 TraceQL 特性的概览，或者继续阅读，快速了解 Tempo 的最新更新。如果你想更深入，别犹豫，直接跳到 [Grafana Tempo 2.6 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-6/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)或 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v260)。

## TraceQL 特性

[TraceQL 的脚步停不下来](https://grafana.com/docs/tempo/latest/traceql/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)！我们有一大批新特性，全部构建在 vParquet4 后端之上——它已升级为 Tempo 中的默认块格式。

### 事件（Events）

[Span 事件](https://grafana.com/blog/2024/08/15/all-about-span-events-what-they-are-and-how-to-query-them/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)是传达 span 期间发生值得注意事件的重要方式。Span 事件的常见用途是记录网络连接建立、或锁被获取的时刻。

TraceQL 现在支持按名称、自定义属性、或距 span 开始的时间来发现事件。用这条简单查询，你就能找到数据库中的任何事件：

```traceql
{ event:name != "" }
```

再看看这条查询，它在我们的 Trace 中发现异常并快速暴露细节：

### 链接（Links）

[Span 链接](https://opentelemetry.io/docs/concepts/signals/traces/#span-links)是让一条 Trace 链接到其他 Trace 的方式。Grafana 长期支持 span 链接，但现在你可以直接用 TraceQL 查询它们。这条简单的查询会找到你数据库中的所有 span 链接：

```traceql
{ link:traceID != "" }
```

TraceQL 支持根据 span 链接所指向的 Trace 与 Span，或你附加到链接上的任何自定义属性来查询 span 链接。

### 数组（Arrays）

vParquet4 原生、无缝地支持数组。例如，如果你的 OpenTelemetry 插桩把 HTTP 头存进数组，下面这条查询现在会正确地搜索数组中的所有值，并在 `http.request.header.Accept-Encoding` 数组包含 `gzip` 时匹配到该 span。

```traceql
{ span.http.request.header.Accept-Encoding = "gzip" }
```

我们计划在未来更显式地支持数组，但这是一个很好的开始，已覆盖大多数用例。

## 新的运维模式

Tempo 2.6 中我们正在移除 RF3（Replication Factor 3，三副本）指标，并用性能更好的 RF1 实现替代。如下文所述，我们打算先将该实现生产化，再把 TraceQL metrics 标记为 GA。

如果你正在运行 TraceQL metrics 并希望在 Tempo 2.6 中继续，你需要配置 metrics-generator 为近期数据生成本地块，并将这些块刷写到后端以形成历史数据。详情请参阅[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-6/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)。

迁移到 RF1 TraceQL metrics 需要多花一点时间，但我们知道这份等待是值得的。

我们团队的首要关注点是确定一种满足我们性能、持久性与可用性目标的运维模式。完成后，我们预期整体 TCO 更低、指标可生产可用、TraceQL 搜索性能更好。敬请期待好消息！

## 天啊！

这次发布里内容太多了，我都不确定接下来该重点提什么。要不聊聊 metrics-generator 中的[原生直方图支持](https://github.com/grafana/tempo/pull/3789)、TraceQL metrics 中的 [exemplars](https://github.com/grafana/tempo/pull/3824)，还是那个超级神秘的 [compare 函数](https://github.com/grafana/tempo/pull/3695)——它跟某个即将宣布的应用毫无关系？

也许我该提一下那些影响搜索与轮询（polling）性能的[多得](https://github.com/grafana/tempo/pull/3719)[离谱](https://github.com/grafana/tempo/pull/3920)[的性能](https://github.com/grafana/tempo/pull/3713)[改进](https://github.com/grafana/tempo/pull/3952)。或者，如果你运营的是多租户集群，你可能对[阻断危险查询](https://github.com/grafana/tempo/pull/3963)或[并发轮询](https://github.com/grafana/tempo/pull/3647)的选项更感兴趣！

特别是，我想提请注意在轮询与维护 blocklist 的内存消耗方面的改进。这部分额外资源消耗，一部分来自 RF1 带来的块数量增加，另一部分来自[专用列（dedicated columns）](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)引入的额外复杂度。[连续三个 PR](https://grafana.com/docs/tempo/latest/release-notes/v2-6/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text#performance-improvements)大幅降低了 blocklist 轮询的稳态消耗，而且我们还在做更多改进！

想获得 Tempo 2.6 所有好东西的深入总结，请查看[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-6/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)！

## Grafana Tempo 接下来有什么？

Tempo 目前有两个主要计划。第一个是让 TraceQL metrics 达到 GA，这又依赖第二个计划：RF1 重构。

我们未能在存储层对指标做 RF3 去重并达成性能目标。于是我们决定把 RF1 架构生产化。这次重构很可能需要一个队列，并可能增加运维复杂度，以换取更低的 TCO 与更高的性能。如果你有兴趣影响这场讨论，请加入[每月 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。这是我们的首要关注点！

如果你想听到更多 Grafana Tempo 新闻或搜索进展，请在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text) 的 #tempo 频道加入我们、在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)提问、在 [X（原 Twitter）](https://twitter.com/actually_chores)上联系我们，或加入我们的[每月 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想更接近奇迹发生的地方，何不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-6-release-performance-improvements-and-new-traceql-features&plcmt=in-text)？

*上手* *[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)* *最简单的方式是用* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)**, 我们的永久免费套餐现在包含 50GB traces、50GB 日志与 10K 序列指标。* *[今天就免费注册！](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)*

下图示意 Tempo 2.6 的 TraceQL 查询能力扩展与 RF3 → RF1 的架构演进：

```
  TraceQL 2.6 可查询的对象
  ┌───────────────────────────────────────────────────────────────┐
  │  一个 Span                                                     │
  │  ┌─────────────────────────────────────────────────────────┐  │
  │  │ 属性（attributes）  span.http.status_code 等            │  │
  │  │ 事件（events）      event:name / event 自定义属性       │  │
  │  │                     { event:name != "" }                │  │
  │  │ 链接（links）       link:traceID / link:traceID 等      │  │
  │  │                     { link:traceID != "" }              │  │
  │  │ 数组（arrays）      vParquet4 原生支持                  │  │
  │  │                     { span.http.request.header.         │  │
  │  │                       Accept-Encoding = "gzip" }        │  │
  │  └─────────────────────────────────────────────────────────┘  │
  └───────────────────────────────────────────────────────────────┘

  存储格式默认值变化
  ┌──────────────┐        ┌──────────────────┐
  │  旧默认格式  │──────▶ │ vParquet4（新默认）│
  └──────────────┘        └──────────────────┘
                          · 原生数组支持
                          · dedicated columns
                          · 事件 / 链接可检索

  TraceQL metrics 的副本策略演进
  ┌────────────────────────────┐      ┌────────────────────────────┐
  │  RF3（ReplicationFactor=3）│      │  RF1（单副本 + 队列）      │
  │  在 2.6 中移除             │─────▶│  · 更低 TCO                │
  │  存储层无法去重            │      │  · 更高性能               │
  │  → 达不到性能目标          │      │  · 运维复杂度上升（队列）  │
  └────────────────────────────┘      └──────────────┬─────────────┘
                                                     │
                                      ┌──────────────▼─────────────┐
                                      │  前置条件：metrics-generator│
                                      │  · 为近期数据生成 local block│
                                      │  · 刷写块到后端形成历史数据 │
                                      └──────────────┬─────────────┘
                                                     ▼
                                      ┌────────────────────────────┐
                                      │ 目标：TraceQL metrics GA   │
                                      └────────────────────────────┘

  副作用与应对
  RF1 → 块数量↑  ┐
  dedicated columns → 复杂度↑ ┴─▶ blocklist 轮询内存↑
                                  └─▶ 三个连续 PR 大幅降低稳态消耗
```

> 💡 **译注**：**RF3 → RF1** 是这版里最有分量的架构变动。RF（Replication Factor）指副本数，RF3 是为每份指标数据保留三个副本以提高耐久性，代价是存储与计算成本翻倍；Grafana 原本希望让 RF3 在存储层做去重来压住成本，但没达到性能目标，于是转为 RF1（单副本）并在写入路径上引入队列来保证可靠性——本质上是用「运维复杂度」换「TCO 与性能」。因此如果你在用 TraceQL metrics，**升级到 2.6 前必须先配好 metrics-generator 的本地块与刷写**，否则指标查询会没有数据。另外文中那句「compare 函数跟某个即将宣布的应用毫无关系」是明显的玩笑——当时正在预告 Grafana Traces Drilldown/Explore Traces 类应用。查询示例里的 `event:name` 和 `link:traceID` 是 TraceQL 的**特殊作用域前缀**，与普通 `span.` 前缀的属性属于不同命名空间，这也是为什么 span 事件与链接能被单独检索。

---

## 总结

**关键结论**

- Tempo 2.6 中我们正在移除 RF3（Replication Factor 3，三副本）指标，并用性能更好的 RF1 实现替代
- 如果你想更深入，别犹豫，直接跳到 Grafana Tempo 2.6 发布说明或 changelog
- 全部构建在 vParquet4 后端之上——它已升级为 Tempo 中的默认块格式

**行文脉络**

- TraceQL 特性
- 新的运维模式
- 天啊！
- Grafana Tempo 接下来有什么？

*（本段由正文结构与核心要点自动整理。）*
