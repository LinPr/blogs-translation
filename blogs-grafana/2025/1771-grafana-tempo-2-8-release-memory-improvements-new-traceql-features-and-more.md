# Grafana Tempo 2.8 发布：内存改进、新 TraceQL 特性等

> 原文标题：Grafana Tempo 2.8 release: memory improvements, new TraceQL features, and more
> 原文链接：https://grafana.com/blog/grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more/
> 发布日期：2025-06-13

---


## 核心要点

- Grafana Tempo 2.8 正式发布，带来新的 TraceQL 特性、性能改进与缺陷修复，以及一些破坏性变更
- 看一下 compactor 在 OOM 之前的 Grafana Pyroscope 火焰图，可以看到 vParquet4 的 row pool 占了在用内存的 85%
- 如果你想深入了解本次发布所有变更，可以前往 Grafana Tempo 2.8 发布说明或变更日志
- 想看到这些函数的实际效果，请看下方视频，以及完整的 Tempo 2.8 发布视频
- Tempo 2.8 发布中我们最兴奋的性能增强之一与 compactor pooling 有关

## 导读

[Grafana Tempo 2.8](https://github.com/grafana/tempo/releases/tag/v2.8.0) 正式发布，带来新的 TraceQL 特性、性能改进与缺陷修复，以及一些破坏性变更。（全文分 4 个小节展开。）

---

观看下方视频了解这些 TraceQL 特性的更多细节，或继续阅读以快速概览这些更新和其它更新。如果你想深入了解本次发布所有变更，可以前往 [Grafana Tempo 2.8 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-8/?pg=blog&plcmt=body-txt)或[变更日志](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v280)。

## TraceQL 特性

每个 Tempo 版本都少不了新的 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 特性。以下是 2.8 中我们很乐意分享的几个。如果你想运行本文中相同的查询，可以到我们的[本地 Docker Compose 示例](https://github.com/grafana/tempo/tree/main/example/docker-compose/local)按说明操作。然后访问 [localhost:3000](http://localhost:3000/)，点击 **Explore**，就应该进入 Tempo。

### 展示最近的结果

默认情况下，TraceQL 搜索是非确定性的——它返回找到的第一批匹配结果，不一定是最新的。

社区长期以来的一个诉求是总是返回最近的结果。现在，在 Tempo 2.8 中我们把这个特性[作为查询提示（query hint）](https://github.com/grafana/tempo/pull/4238)加上了，用来改变查询行为。如果你明确想要最新的 trace，使用带 `(most_recent=true)` 的 TraceQL 查询提示。更多示例查询见我们的[文档](https://grafana.com/docs/tempo/latest/traceql/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text#retrieving-most-recent-results-experimental)。

```traceql
{ resource.service.name="article-service" } with (most_recent=true)
```

最终我们希望把它变成 TraceQL 的默认行为，但由于某些查询会出现性能退化，我们决定暂时把它做成查询提示。随着我们持续改进 Tempo 性能，会重新评估这件事！

### 按 parent span ID 搜索

如果你有 parent span ID，现在可以用[新增](https://github.com/grafana/tempo/pull/4692)的 [`span:parentID`](https://github.com/grafana/tempo/pull/4692) [intrinsic](https://github.com/grafana/tempo/pull/4692) 查出关联的子 span。

例如，我们看一个 `list-articles` span 的 span ID：

我们可以这样写查询：

```traceql
{ span:parentID = "cb3557c2873e9e07" }
```

可以看到，我们的父 span `list-articles (cb3557c2873e9e07)` 有两个子 span，分别是 `fetch-articles (1420e572dec5a4d1)` 与 `authenticate (8c3c32d2f25bb86b)`。

想进一步了解 intrinsic，请访问我们的[技术文档](https://grafana.com/docs/tempo/latest/traceql/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text#selecting-spans)。

### 指标：sum over time

在 [2.7 版本](https://grafana.com/blog/2025/01/16/grafana-tempo-2.7-release-new-traceql-metrics-functions-operational-improvements-and-more/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text)中，我们加了三个新的 [TraceQL 指标](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=blog&plcmt=body-txt)函数：`avg_over_time`、`min_over_time` 与 `max_over_time`。这一次我们[加上了](https://github.com/grafana/tempo/pull/4786) `sum_over_time`，让你可以在 TraceQL 内直接计算累计和，比如总传输字节数、总错误数，或者随时间变化的资源消耗。

示例：

```traceql
{ span:name = "foo" } | sum_over_time(span:duration)
```

### 指标：topk 与 bottomk

我们还[加入](https://github.com/grafana/tempo/pull/4646/)了 `topk` 与 `bottomk` 函数，让你对基数有更多控制。它们的行为与 [Prometheus 中同名函数](https://prometheus.io/docs/prometheus/latest/querying/operators/#aggregation-operators)一致，让你能在一条高效查询里立刻把注意力收窄到排名最高或最低的 span。

想象一个返回了太多序列、根本没用的查询，例如：

```traceql
{} | rate() by (span:name)
```

我们可以用 `topk(N)` 这样的函数更好地聚焦到我们关心的序列：

```traceql
{} | rate() by (span:name) | topk(2)
```

类似地，可以用 `bottomk(N)` 关注数值最低的序列：

```traceql
{} | rate() by (span:name) | bottomk(10)
```

想看到这些函数的实际效果，请看下方视频，以及完整的 [Tempo 2.8 发布视频](https://www.youtube.com/watch?v=cI2rmWl8ag0)。

如果你想进一步了解 TraceQL 指标查询，请查看我们的[技术文档](https://grafana.com/docs/tempo/latest/traceql/metrics-queries/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text)。

想进一步了解本节提到的新 TraceQL 特性，请看我们的[新特性文章](https://grafana.com/whats-new/2025-05-08-powerful-new-language-features-for-traceql/?pg=blog&plcmt=body-txt)。

## 性能增强：compactor 内存占用

Tempo 2.8 发布中我们最兴奋的性能增强之一与 compactor pooling 有关。

我们注意到 [compactor](https://grafana.com/docs/tempo/latest/operations/architecture/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text#compactor) 的内存占用出现尖峰，并且随时间推移 Out of Memory（OOM）错误越来越频繁。看一下 compactor 在 OOM 之前的 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text) 火焰图，可以看到 vParquet4 的 row pool 占了在用内存的 85%。这是由于 compactor 中的 pooling 过于激进，而流量模式的变化导致越来越大 trace 被存储与合并，从而暴露了这个问题。

在 2.8 版本中，我们在 compactor 里减少了 pooling 的激进程度，转而依赖垃圾回收来清理 trace。[这个改动](https://github.com/grafana/tempo/pull/4985)已显示出巨大的内存改善：在高流量/多租户的安装中，把内存峰值削到了不到一半。

话虽如此，如果我们继续看到 compactor 内存问题，可能会继续调整这个 pooling 参数。

要了解 2.8 中的其它性能改进，请参考[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-8/?pg=blog&plcmt=body-txt)。

## 破坏性变更

Tempo 2.8 中我们做了几处破坏性变更。这里我们深入讲几处，完整清单请看[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-8/?pg=blog&plcmt=body-txt)与[升级指南](https://grafana.com/docs/tempo/latest/setup/upgrade/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text)。

### 移除 Tempo serverless 特性

在 Tempo 2.7 中我们[弃用了 serverless 特性](https://github.com/grafana/tempo/releases/tag/v2.7.0)。在 2.8 中我们[把它们完全移除](https://github.com/grafana/tempo/pull/4599/)了。

因此，`querier.search` 下的以下配置项不再有效。如果你在 Tempo 配置中使用了它们，请删除：

```yaml
querier:
      search:
          prefer_self:
          external_hedge_requests_at:
          external_hedge_requests_up_to:
          external_backend:
          google_cloud_run:
          external_endpoints:
```

此外，以下与 serverless 相关的指标已被移除：

- `tempo_querier_external_endpoint_duration_seconds`
- `tempo_querier_external_endpoint_hedged_roundtrips_total`
- `tempo_feature_enabled`

关于这一变更，可以在 [GitHub 上](https://github.com/grafana/tempo/issues/4014)阅读更多。

### 默认 http-listen-port 从 80 改为 3200

用户[提出](https://github.com/grafana/tempo/discussions/4945)说端口 80 通常被视为特权端口，而 Tempo 的大部分配置（比如[我们的 docker-compose 示例](https://github.com/grafana/tempo/blob/main/example/docker-compose/shared/tempo.yaml#L3)）与软件包都使用 3200。因此，我们[把代码中](https://github.com/grafana/tempo/pull/4960)的默认 `http-list-port` 也改成了 3200。

### 最大属性字节数

在 Tempo 配置中，你可以用 `max_span_attr_byte` 设置 span 的最大属性大小（字节数）以避免内存溢出崩溃。该配置参数现在重命名为 `max_attribute_bytes`。

此前你只能用这个参数限制 span 与 resource 的最大属性大小，现在[它也用于 events、links 与 instrumentation](https://github.com/grafana/tempo/pull/4633)。

## Grafana Tempo 的下一步

展望未来，我们现在正把新的 [RF1 重构（rearchitecture）](https://github.com/grafana/tempo/issues/4077)推向生产！等我们开始掌握 TCO 节省情况，会逐步分享出来。

我们还在为 query frontend 添加 [Tempo MCP server](https://github.com/grafana/tempo/pull/5212)，好让 LLM agent 能直接利用 Tempo，做诸如修正查询语法错误之类有意思的事。敬请期待！

如果你想了解更多 Grafana Tempo 新闻或搜索进展，欢迎加入 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text) 的 #tempo 频道，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text)提问，在 [X（原 Twitter）](https://twitter.com/actually_chores)上找我们，或加入我们[每月一次的 Tempo 社区电话会](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

如果你想更贴近"魔法发生的地方"，何不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-8-release-memory-improvements-new-traceql-features-and-more&plcmt=in-text)？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最简单的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费额度现在包含 50GB trace，以及 50GB 日志与 10K 序列指标。[今天就免费注册！](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)*

---

下图示意 compactor 内存问题的根因与 2.8 的改进：

```
 根因链：流量变化 → trace 变大 → pooling 过度 → 内存占比 85% → OOM

 ┌──────────────────────────────────────────────────────────────┐
 │ 1. 流量模式变化                                              │
 │    → 单条 trace 的 span 数量与属性体积越来越大                │
 │                              │                                │
 │                              ▼                                │
 │ 2. compactor 合并（compact）大 trace                          │
 │    vParquet4 row pool 持有 85% 在用内存（Pyroscope 火焰图确认）│
 │    因为 pool 分配过激，对象长期不释放                          │
 │                              │                                │
 │                              ▼                                │
 │ 3. OOM 频率随时间上升                                        │
 └──────────────────────────────────────────────────────────────┘

 2.8 的改动：降低 pooling 激进程度 → 交给 GC 回收
 ┌─────────────────────────┬─────────────────────────┐
 │ 改动前                   │ 改动后                   │
 ├─────────────────────────┼─────────────────────────┤
 │ row pool 复用对象        │ 减少复用，依赖 GC        │
 │ 高水位 ≈ 基准             │ 高水位 < 50%（高流量/多租户）│
 │ OOM 频发                 │ OOM 显著减少             │
 └─────────────────────────┴─────────────────────────┘
```

> 💡 **译注**：TraceQL 默认"非确定性"这件事值得理解透：Tempo 把 trace 按 block 存储，查询会并行扫多个 block，谁先返回就先返回谁。所以同一查询在不同时间可能给出不同结果集——这在"看看有哪些数据"时无所谓，但在"必须找到最近这次失败的 trace"时就会出问题。`most_recent=true` 正是为这个场景设计的。

> 💡 **译注**：`topk` / `bottomk` 在 **TraceQL 指标查询**里的意义比在 PromQL 里更大：TraceQL 的 `by (span:name)` 很容易生成成百上千条序列（span 名本身就可能是高基数的），而 Tempo 的指标查询是**在扫描 trace 时实时估算**的，序列越多越慢。用 `topk(2)` 收窄，既是可读性问题，也是性能问题。

> 💡 **译注**：`max_span_attr_byte` → `max_attribute_bytes` 这个重命名不只是改名：作用范围从"span 与 resource"扩大到"events、links、instrumentation"。升级时如果你依赖旧名字，配置会静默失效——**升级 Tempo 前务必检查所有自定义配置项是否仍被识别**，这类"改名 + 扩大适用范围"的变更是最容易被漏掉的破坏性变更。

> 💡 **译注**：默认端口 80 → 3200 是个看似琐碎但会影响部署的变更。如果你之前没显式配置 `http_listen_port`，升级后容器端口映射、Kubernetes Service、健康检查探针全都会失效。建议在升级前显式写上端口，不要依赖默认值——这是所有"默认值变更"类破坏性改动的通用防御手段。

---

## 总结

**关键结论**

- Grafana Tempo 2.8 正式发布，带来新的 TraceQL 特性、性能改进与缺陷修复，以及一些破坏性变更
- 看一下 compactor 在 OOM 之前的 Grafana Pyroscope 火焰图，可以看到 vParquet4 的 row pool 占了在用内存的 85%
- 如果你想深入了解本次发布所有变更，可以前往 Grafana Tempo 2.8 发布说明或变更日志

**行文脉络**

- TraceQL 特性
- 性能增强：compactor 内存占用
- 破坏性变更
- Grafana Tempo 的下一步

*（本段由正文结构与核心要点自动整理。）*
