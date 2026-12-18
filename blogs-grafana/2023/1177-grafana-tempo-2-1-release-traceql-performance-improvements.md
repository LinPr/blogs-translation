# Grafana Tempo 2.1 发布：TraceQL 性能改进

> 原文标题：Grafana Tempo 2.1 release: TraceQL performance improvements
> 原文链接：https://grafana.com/blog/grafana-tempo-2-1-release-traceql-performance-improvements/
> 发布日期：2023-05-03

---


## 核心要点

- 2219 只要已有命中就不再搜索虚拟标签。这避免了像 status 这样的内建属性出现非法值
- 2139 修复 TraceQL 中 float 与 int 的比较问题。修复了 { 1 = 1.0 } 的情况
- 很高兴我们这次交付的发布周期比上次短得多——Tempo 2.0 发布大约在八周前
- 本次发布还包含一些不错的性能改进，以及实验性的 vParquet2，它为 TraceQL 中的结构化操作符（structural operators）铺路
- 2204 所有以 cortex_ 为前缀的指标都已改为以 tempo_ 为前缀

## 导读

[Grafana Tempo 2.1](http://github.com/grafana/tempo) 已发布，带来大量 TraceQL 改进。Tempo 2.1 对 TraceQL 做了一些不错的渐进式增强，也可能包含一些破坏性变更。下文会有一节专门说明。（全文分 4 个小节展开。）

---

很高兴我们这次交付的发布周期比上次短得多——[Tempo 2.0 发布](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text)大约在八周前。我们希望在接下来的几个版本中继续保持这个节奏。在此之前，先快速了解 Tempo 的最新进展。如果你想看更深入的内容，别犹豫，直接去看 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v211--2023-04-28) 或我们的 [Grafana Tempo 2.1 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-1/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text)。

你也可以看看我们的网络研讨会「[tracing 与 Grafana Tempo 入门](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-amer/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text)」，现可点播观看。

## TraceQL 新特性与更新

准备好迎接 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text) 的新增内容吧——这是为在 Tempo 中选择 trace 而设计的查询语言。首先是语言中新增了 [kind](https://github.com/open-telemetry/opentelemetry-proto/blob/main/opentelemetry/proto/trace/v1/trace.proto#L152) 内建属性。现在这样一个查询可以帮你找出任何响应耗时超过 1s 的端点：

`{ kind = server && duration > 1s }`

接着，我们新增了三个聚合函数（min、max 与 sum）。比如我们想找出某个查询在数据库上累计耗时超过 1s 的 trace：

`{ span.db.statement != "" } | sum(duration) > 1s`

最后，现在可以在查询中做任意算术运算。这让你能写出更接近人类直觉的查询：

`{ span.bytesProcessed > 10 * 1024 * 1024 }`

或者计算并过滤一个比值：

`{ span.bytesProcessed / span.jobs > 10 }`

每个 Tempo 版本都将持续带来新的 TraceQL 特性与改进。本次发布还包含一些不错的[性能改进](https://github.com/grafana/tempo/pull/2119)，以及实验性的 [vParquet2](https://github.com/grafana/tempo/pull/2244)，它为 TraceQL 中的结构化操作符（structural operators）铺路。

> 💡 **译注**：TraceQL 是 Tempo 的 trace 查询语言，语法风格类似 PromQL，但以 span 为过滤单位。`{ }` 内是 span 属性条件，`|` 之后是管道阶段（聚合、结构化操作）。`kind` 对应 OpenTelemetry 的 SpanKind（server、client、producer、consumer、internal）。结构化操作符用于表达「父 span 满足 A 且子 span 满足 B」这类跨 span 的父子/兄弟关系。

## 缺陷修复

- [2139](https://github.com/grafana/tempo/pull/2139) 修复 TraceQL 中 float 与 int 的比较问题。修复了 `{ 1 = 1.0 }` 的情况
- [2152](https://github.com/grafana/tempo/pull/2152) 修复在尝试删除文件夹前未关闭 WAL block 文件的问题。
- [2219](https://github.com/grafana/tempo/pull/2219) 只要已有命中就不再搜索虚拟标签。这避免了像 status 这样的内建属性出现非法值
- [2254](https://github.com/grafana/tempo/pull/2254) 在对 spanset 做 && 与 || 运算时正确返回去重后的 span。
- [2289](https://github.com/grafana/tempo/pull/2289) 支持聚合过滤条件上的负值，如 `count() > -1`。
- [2304](https://github.com/grafana/tempo/pull/2304) 支持以浮点数表示时长，如 `{duration > 1.5s}`

## 破坏性变更

- [2159](https://github.com/grafana/tempo/pull/2159) 如之前承诺，移除了对 v2 block 的搜索支持。这包括移除三个相关配置项：overrides 下的 `max_search_bytes_per_trace:`、`search_tags_allow_list:`、`search_tags_deny_list:`
- [2204](https://github.com/grafana/tempo/pull/2204) 所有以 `cortex_` 为前缀的指标都已改为以 `tempo_` 为前缀
- [2008](https://github.com/grafana/tempo/pull/2008) 新增 SLO 指标，让 Tempo 运维者能更好地服务其用户；同时移除了 `query_frontend_result_metrics_inspected_bytes` 指标，改用 `query_frontend_bytes_processed_per_second`

下图示意 Tempo 中一次 TraceQL 查询的执行路径：

```
   Grafana/TraceQL 查询
        │
        ▼
  ┌────────────────┐    ┌────────────────┐    ┌──────────────────┐
  │ query-frontend │───▶│ querier        │───▶│ ingester（近期） │
  │ 解析/切分/缓存 │    │ 并行取数+合并  │    ├──────────────────┤
  └────────────────┘    └────────────────┘───▶│ backend store    │
                                               │ (Parquet blocks) │
                                               └──────────────────┘
```

2.1 的性能改进主要落在 querier 的并行取数与 block 内属性检索上。

## Grafana Tempo 的下一步

如果我说 TraceQL，你会意外吗？我们致力于持续充实这门语言并改善性能。可以预期每个版本都会继续扩展语言能力、降低延迟。

不过，Tempo 还有一些与 TraceQL 无关的激动人心的计划：streaming search API、从 trace 派生的指标（metrics from traces），以及 metrics generator 的改进。可能还有更多我一时想不起来的。敬请期待！

如果你想了解更多 Grafana Tempo 动态或搜索进展，欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text) 的 #tempo 频道，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text)提问，在 [Twitter](https://twitter.com/actually_chores) 上联系我们，或参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想更贴近「魔法发生的地方」，为什么不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-1-release-traceql-performance-improvements&plcmt=in-text)呢？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最便捷的方式是使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费方案现在包含 50GB traces、50GB logs 与 10K series metrics。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)！*

---

## 总结

**关键结论**

- 2219 只要已有命中就不再搜索虚拟标签。这避免了像 status 这样的内建属性出现非法值
- 2139 修复 TraceQL 中 float 与 int 的比较问题。修复了 { 1 = 1.0 } 的情况
- 很高兴我们这次交付的发布周期比上次短得多——Tempo 2.0 发布大约在八周前

**行文脉络**

- TraceQL 新特性与更新
- 缺陷修复
- 破坏性变更
- Grafana Tempo 的下一步

*（本段由正文结构与核心要点自动整理。）*
