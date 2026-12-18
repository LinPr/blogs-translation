# Grafana Tempo 2.4 发布：TraceQL metrics、分层缓存与 TCO 改进

> 原文标题：Grafana Tempo 2.4 release: TraceQL metrics, tiered caching, and TCO improvements
> 原文链接：https://grafana.com/blog/grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements/
> 发布日期：2024-03-01

---


## 核心要点

- vParquet3 在 Tempo 2.3 中引入，现在已被提升为默认的 Tempo 存储后端
- Grafana Tempo 2.4 来了，带来一大堆新特性与增强，帮助提升性能与运维能力
- 如果你想要更深入的内容，请毫不犹豫地跳到 Grafana Tempo 2.4 发布说明或 changelog
- 从 Tempo 2.4 起，Tempo 支持 frontend search、bloom、parquet footer 与 parquet page 缓存，未来还会有更多选项
- 如果你曾手动配置过 vParquet3，我们建议去掉这个配置，这样 Tempo 未来会自动升级

## 导读

[Grafana Tempo 2.4](https://github.com/grafana/tempo/releases/tag/v2.4.0) 来了，带来一大堆新特性与增强，帮助提升性能与运维能力。（全文分 6 个小节展开。）

---

先看上面的视频，它重点展示了新的实验性 TraceQL metrics 特性 —— 从 trace 生成指标；然后继续阅读，快速了解 Tempo 中所有最新更新。如果你想要更深入的内容，请毫不犹豫地跳到 [Grafana Tempo 2.4 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-4/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text)或 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v240)。

## TraceQL metrics

我们很高兴宣布为 TraceQL 语言增加指标查询能力。[TraceQL metrics](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text) 是 Grafana Tempo 中的实验性特性，用于从 trace 生成指标。

指标查询通过把函数应用到 trace 查询结果上来扩展 trace 查询。这一强大特性让你可以对任意已有的 TraceQL 查询，按 trace 中任意可用维度做临时聚合 —— 这与 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text) 指标查询从日志生成指标的方式非常相似。

Trace 是一种独特的可观测性信号，它包含系统中各组件之间的因果关系。你想知道所有系统中位于你应用下游的数据库调用有多少次吗？某个 endpoint 下面有哪些服务正在失败？某个 endpoint 下面有哪些服务当前很慢？TraceQL metrics 通过对 trace 做聚合解析来回答所有这些问题。来看看下面的示例！

目前我们只支持 `rate()` 函数，它可以作为操作符加在任何 TraceQL 查询的末尾。下面的查询会展示按 service 与 span name 分组的错误速率。

`{ status = error } | rate() by (resource.service.name, name)`

%3Aquality(90)%2F&w=3840&q=75)

再看这个巧妙的查询，它会展示某个服务之下的后代错误按失败数据库分组的速率。在这个例子里，工程师想快速找出他所维护应用下游的任何数据库问题。

`{ resource.service.name = "mythical-requester" } >> { status = error } | rate() by (span.db.name)`

%3Aquality(90)%2F&w=3840&q=75)

TraceQL metrics 的第一版最容易通过 Grafana 10.4（3 月 5 日发布！）或更高版本使用。使用任意 Tempo 数据源，再配合几处 [Tempo 配置改动](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text)，你就可以写出像上面那样的指标查询。未来它会开箱即用，但目前还需要几处调整。这些 endpoint 与 Explore 体验目前都被视为实验性，但我们正加紧把它们做到 GA。

TraceQL metrics 才刚刚开始。未来版本中我们会支持更多函数、为 Grafana 消费创建流式 gRPC endpoint，并继续在性能上大力投入。

## 分层缓存

Tempo 现在提供更先进、也更易用的缓存配置。现在可以在配置文件中把缓存配置为[单个区块](https://grafana.com/docs/tempo/latest/configuration/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text#cache)，并为每个缓存附上角色（role）。从 Tempo 2.4 起，Tempo 支持 frontend search、bloom、parquet footer 与 parquet page 缓存，未来还会有更多选项。

大概是这样：


```
cache:
  caches:
  - memcached:
      host:
    roles:
    - bloom
    - parquet-footer
  - memcached:
      host:
    roles:
    - frontend-search
   …
```

此外，Tempo 现在会按 role 提供缓存指标，让你能更好地观察每个缓存的运行情况。

`sum(rate(tempo_memcache_request_duration_seconds_count{status_code="500"}[1m])) by (name)`

%3Aquality(90)%2F&w=3840&q=75)

## 轮询与 TCO 改进

以前 Tempo 会每隔可配置的分钟数轮询后端。这涉及列出所有 tenant 下的所有 block，然后逐个请求它们的 meta.json 文件。Tempo 2.4 现在只会为那些它当前还没有信息的 block 请求 meta.json。这大幅减少了对对象存储的调用次数，是一项不错的 TCO（总拥有成本）改进。

%3Aquality(90)%2F&w=3840&q=75)

## 跨 tenant 查询

Tempo 现在在所有主要 endpoint 上支持跨 tenant 查询。对于以多 tenant 模式运行 Tempo 的人来说，跨多个 tenant 执行一些查询会很有用。这可以通过[设置一个简单的 feature flag 并传入正确的 header](https://grafana.com/docs/tempo/latest/operations/cross_tenant_query/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text) 实现。

## vParquet3 成为默认

vParquet3 在 [Tempo 2.3](https://grafana.com/blog/2023/11/01/grafana-tempo-2.3-release-faster-trace-queries-traceql-upgrades/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text) 中引入，现在已被提升为默认的 Tempo 存储后端。如果你曾手动配置过 vParquet3，我们建议去掉这个配置，这样 Tempo 未来会自动升级。请查看这些[精彩细节](https://grafana.com/blog/2024/01/22/accelerate-traceql-queries-at-scale-with-dedicated-attribute-columns-in-grafana-tempo/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text)，了解如何用 vParquet3 获得最佳性能。

## Grafana Tempo 的下一步

答案是：TraceQL metrics、把一切流式化，以及继续扩展 TraceQL 语言。

TraceQL metrics 是我们的头号重点，我们正全力推进以确保持续交付这套特性。请期待分位数（quantiles）以及你能想到的、一个「从 trace 生成指标」的语言该有的一切好东西。

另外，我们此前已在 Tempo 中为搜索添加了 [gRPC 流式](https://grafana.com/docs/tempo/latest/api_docs/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text#tempo-grpc-api)支持，在大查询上的效果让我们非常满意。我们打算把这套 gRPC 流式 API 扩展到覆盖所有主要 endpoint。这项工作始于一次[规模不小的重构](https://github.com/grafana/tempo/pull/3400)。有人愿意来 review 吗？

最后，我们仍在为 TraceQL 支持 list 与其他复杂类型。我们最近合并了 [TraceQL 语言扩展](https://github.com/grafana/tempo/blob/main/docs/design-proposals/2023-11%20TraceQL%20Extensions.md)文档，详细说明这些能力会以什么形式出现。不过，支持这些扩展的新 Parquet 版本（vParquet4）刚好没赶上 2.4。坦白说，这些特性为了优先交付 TraceQL metrics 而被往后排了，但它们仍在路线图上！

Tempo 2.5 见！😃

如果你想了解更多 Grafana Tempo 新闻或搜索进展，请加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text) 的 #tempo channel，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text)提问，在 [X（前 Twitter）](https://twitter.com/actually_chores)上联系我们，或加入我们[每月的 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

如果你想离「魔法发生的地方」更近一些，为什么不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-4-release-traceql-metrics-tiered-caching-and-tco-improvements&plcmt=in-text)呢？

下图把 Tempo 2.4 的几个改动放在一次查询的数据路径上：

```
 TraceQL 指标查询：{ status = error } | rate() by (...)
        │
        ▼
 ┌──────────────────┐
 │ querier          │  解析 TraceQL，按维度聚合
 │  从 blocks 里扫   │
 └────────┬─────────┘
          │ 需要读 block 的元信息
          ▼
 ┌──────────────────┐        ┌─────────────────────────┐
 │ 轮询后端          │───────▶│ 对象存储                 │
 │ 2.3：列出所有 block│        │  · 2.3：每个 block 都拉  │
 │      再逐个拉 meta│        │    meta.json            │
 │ 2.4：只为「还不  │        │  · 2.4：只拉缺的那部分   │
 │      知道」的拉   │        │    → 调用量大幅下降      │
 └──────────────────┘        └─────────────────────────┘

 缓存侧（分层，按 role 绑定）
 ┌──────────────┬──────────────┬──────────────┬──────────────┐
 │ frontend-    │ bloom        │ parquet-     │ parquet-     │
 │ search       │              │ footer       │ page         │
 └──────────────┴──────────────┴──────────────┴──────────────┘
   同一个 cache 区块里声明，按 role 挂载；并可按 role 出指标
```

注意 TCO 那一条的因果链：不是「省了磁盘」，而是「省了对象存储的 API 调用」—— 在大规模 Tempo 集群里，后者往往才是账单上的主要项。

> 💡 **译注**：理解 TraceQL metrics 的关键是分清它和「普通指标」的来源差异。传统指标是应用侧计数器上报的，你只能问「已经埋过点的问题」；TraceQL metrics 是查询时从已存储的 trace 里现场聚合出来的，因此可以对**任何** trace 属性（`span.db.name`、`resource.service.name` 等）做 adhoc 聚合，代价是每次都要扫 block。文中 `>>` 是 TraceQL 的结构操作符，表示「左侧 span 的 descendant（后代）中包含右侧条件」，第二个示例就是在问「在我这个服务之下、由数据库产生的错误有多少」。另外 `rate()` 目前只能放在查询末尾且只支持这一个函数，所以它还算实验性 —— 真正可用要等分位数、`quantile_over_time` 之类的函数补齐。

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最简单的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费套餐现在包含 50GB traces、50GB logs 与 10K series metrics。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)**！*

---

## 总结

**关键结论**

- vParquet3 在 Tempo 2.3 中引入，现在已被提升为默认的 Tempo 存储后端
- Grafana Tempo 2.4 来了，带来一大堆新特性与增强，帮助提升性能与运维能力
- 如果你想要更深入的内容，请毫不犹豫地跳到 Grafana Tempo 2.4 发布说明或 changelog

**行文脉络**

- TraceQL metrics
- 分层缓存
- 轮询与 TCO 改进
- 跨 tenant 查询
- vParquet3 成为默认
- Grafana Tempo 的下一步

*（本段由正文结构与核心要点自动整理。）*
