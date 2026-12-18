# Grafana Tempo 1.5 发布：OpenTelemetry 新指标能力、Parquet 支持，以及通往 2.0 的路

> 原文标题：Grafana Tempo 1.5 release: New metrics features with OpenTelemetry, Parquet support, and the path to 2.0
> 原文链接：https://grafana.com/blog/grafana-tempo-1-5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2-0/
> 发布日期：2022-08-23

---

## 核心要点

- Tempo 1.5 首次提供基于 Parquet 的列式存储实验性支持，查询时只读需要的列，从后端拉取的数据量降至原来的 1/5 到 1/10。
- 旧格式的扫描吞吐上限约 40–50 GB/s，Parquet 在常见查询下已接近 300 GB/s，且资源消耗更少。
- 列式存储是 TraceQL 的前置条件——这门新的 trace 查询语言直接建立在 Parquet 之上。
- 新增匿名使用量上报，默认开启，可用 `usage_report.reporting_enabled: false` 关闭；开启后 distributor 与 metrics-generator 需要与 compactor、ingester 同等水平的对象存储权限。
- metrics-generator 的服务图指标新增队列与数据库节点，依据 OpenTelemetry 语义约定生成。
- 破坏性变更：span metrics 指标名从 `traces_spanmetrics_duration_seconds_*` 改为 `traces_spanmetrics_latency_*`，以对齐 OTel 约定。

## 导读

这是 Tempo 1.5 的发布说明，主线只有一条：把存储格式从自定义的 proto 块换成 Parquet 列式块。为什么值得单独写一篇博客？因为它同时改变了三件事——查询时从对象存储拉多少数据、TraceQL 能不能落地、以及 WAL 要不要重写。文章很短，但给出了可用的配置片段、实测的吞吐对比，以及作者自己承认的代价（compactor 和 ingester 更吃 CPU 和内存、压缩变慢）。如果你正在评估要不要尝鲜 `vParquet`，这篇能给出判断依据。

Tempo 1.5 的写入与查询两侧在 Parquet 上汇合：

![Tempo 1.5 的分层：trace 经 distributor 写入 ingester 与 WAL，由 compactor 压成 vParquet 列式块落到对象存储；查询侧由 query-frontend 切分作业、querier 并发扫描。](/images/posts/grafana/994-grafana-tempo-1-5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2-0/01-parquet.svg)

[Grafana Tempo 1.5](https://github.com/grafana/tempo/releases/tag/v1.5.0) 已经发布，带来了一批新特性。其中我们尤其兴奋的是：这是第一个实验性支持全新 Parquet 列式存储的版本。

继续往下读，可以快速了解 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的所有新变化！如果你是个喜欢自虐的人，也可以去啃 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v150--2022-08-17) 里那些琐碎的细节。

## Grafana Tempo 1.5 的新特性

### Parquet 支持（实验性）

Grafana Tempo 1.5 最受关注的功能是对 Parquet 的实验性支持。这种新的列式格式开启了 Tempo 作为分布式追踪后端的下一代演进。它让我们可以在每次查询时只关注查询中指定的列，从而把从后端拉取的数据量减少到原来的 1/5 到 1/10。此外，这种格式也让我们可以继续推进 [TraceQL](https://github.com/grafana/tempo/blob/main/docs/design-proposals/2022-04%20TraceQL%20Concepts.md) 的计划——那是为 Grafana Tempo 设计的、基于 Parquet 的新 trace 查询语言。

在 Parquet 的优化和性能提升方面，我们还有很长的路要走。但有一个指标很有说服力：此前在旧格式上，我们的扫描吞吐大约在 40 到 50 GB/s 就到顶了；换成 Parquet 之后，在常见查询上我们目前看到的数字接近 300 GB/s，而且使用的资源更少。

如果你想自己试一试，可以启用这个新格式，并把遇到的问题或顾虑发到我们的 [GitHub issues](https://github.com/grafana/tempo/issues) 页面。我们目前已经在若干内部集群上运行新格式。眼下最大的顾虑是 compactor 和 ingester 的 CPU 与内存占用上升，以及压缩速度变慢。

让我们一起为即将到来的 2.0 把这个格式做得更好！

```
storage:
    trace:
        block:
            version: vParquet
```

> 💡 **译注**：列式存储之所以能把读取量砍到 1/5–1/10，关键在于 trace 块里每行是一个 span、每列是一个属性（traceID、时间、时长、status、各种 resource/span attribute）。按行存储时，要按某个属性筛选就得把整块数据读进来；按列存储时，查询计划只挑被 WHERE 命中的列去读，其余列的数据根本不会离开对象存储。代价转移到了写入侧：compactor 要把行式的写入数据重排成列，于是 CPU、内存和压缩时间都上涨——这正是作者列出的「最大顾虑」。

为了最大化 Parquet 的查询效果，我们建议对查询侧配置也做些调整：

```
querier:
  max_concurrent_queries: 100
  search:
    prefer_self: 50   # only if you're using external endpoints

query_frontend:
  max_outstanding_per_tenant: 2000
  search:
    concurrent_jobs: 2000
    target_bytes_per_job: 400_000_000

storage:
  trace:
    <gcs|s3|azure>:
      hedge_requests_at: 1s
      hedge_requests_up_to: 2
```

### 使用量上报

接下来要提一下 Grafana Tempo 中新增的使用量上报。这个功能让我们能更好地了解大家是怎样使用 Tempo 的。有了这些信息，我们就能把开发精力更集中地投向社区使用最多、规模最大的那些功能和场景。我们也理解，不是所有人都愿意把这些数据回报给「母舰」。关闭使用量上报非常简单，只需在配置文件中设置：

```
usage_report:
  reporting_enabled: false
```

> 💡 **译注**：注意这里有一处容易被忽略的连带影响：一旦开启上报，distributor 和 metrics-generator 也需要具备与 compactor、ingester 相同级别的对象存储权限。原因是上报本身要把统计信息写进对象存储，而这件事原先只由后两类组件做。所以如果你用最小权限的 IAM 策略，升级到 1.5 后要么补权限，要么按上面的配置直接关掉上报。

### 扩展 metrics-generator

Grafana Tempo 1.5 中我要提醒大家注意的最后一个重要特性，是服务图指标里新增了队列和数据库。Tempo 使用 OpenTelemetry [语义约定](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/semantic_conventions/database.md)（[messaging 部分](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/semantic_conventions/messaging.md)）中定义的标准标签，来生成反映队列和数据库在你的服务图中扮演何种角色的指标。

另外，既然聊到服务图，也请看看 Grafana 团队利用 Tempo 服务端指标做出的[最新成果](https://grafana.com/docs/tempo/latest/metrics-generator/app-performance-mgmt/?pg=blog&plcmt=body-txt)。

## 缺陷修复

软件不可能一个 bug 都没有。

- [PR 1441](https://github.com/grafana/tempo/pull/1441) 修复按 id 查 trace 的路径出错时的空指针 panic。
- [PR 1468](https://github.com/grafana/tempo/pull/1468) 修复 forwarder overrides 循环中的竞态条件。
- [PR 1548](https://github.com/grafana/tempo/pull/1548)、[PR 1538](https://github.com/grafana/tempo/pull/1538)、[PR 1589](https://github.com/grafana/tempo/pull/1589)，修复若干后端与 WAL 搜索问题。
- [PR 1258](https://github.com/grafana/tempo/issues/1258) 防止 ingester 出现「cannot grow buffer」panic。
- [PR 1554](https://github.com/grafana/tempo/pull/1554) metrics-generator：单租户模式下不再移除 x-scope-orgid 头。
- [PR 1603](https://github.com/grafana/tempo/issues/1603) 修复块回放出错后 ingester 无法继续启动的问题。

## 破坏性变更

Grafana Tempo 1.5 包含若干破坏性变更。

- [PR 1478](https://github.com/grafana/tempo/pull/1478) 为了把高级可视化功能做进 Grafana，我们决定修改 span 指标名以匹配 OTel 约定。这样无论你用的是 Grafana Tempo、Grafana Agent 还是 OTel Collector 来生成指标，加到 Grafana 里的功能都能正常工作。细节见 [span metrics 文档](https://grafana.com/docs/tempo/latest/metrics-generator/span_metrics/?pg=grafana-tempo-1-5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2-0&plcmt=in-text)。

  `traces_spanmetrics_duration_seconds_{sum,count,bucket}`

  变为

  ```
  traces_spanmetrics_latency_{sum,count,bucket}
  ```

- [PR 1556](https://github.com/grafana/tempo/pull/1556) Jsonnet 用户需要为 metrics generator 指定临时存储（ephemeral storage）的 requests 与 limits。
- [PR 1481](https://github.com/grafana/tempo/pull/1481) 新增匿名使用量上报。distributor 和 metrics generator 现在需要与 compactor、ingester 相同级别的对象存储权限。该功能默认启用，但可以轻松关闭。
- [PR 1558](https://github.com/grafana/tempo/pull/1558) 移除已废弃的指标 `tempodb_(gcs|s3|azure)_request_duration_seconds`，改用 `tempodb_backend_request_duration_seconds`。

## Grafana Tempo 接下来是什么？

Grafana Tempo 2.0，大概吧？我们已经找不出什么借口不切 2.0 了，那就干吧！我们的工程师正在几条战线上努力。首先，我们要把 [TraceQL 解析器](https://github.com/grafana/tempo/tree/main/pkg/traceql) 和 [Parquet 格式](https://github.com/grafana/tempo/blob/main/tempodb/encoding/vparquet/schema.go) 撮合到一起。其次，我们要重写 WAL 代码，让它用 Parquet 而不是当前的 proto 格式，这样 TraceQL 搜索才能打到 WAL 上。这在我的待办清单里，所以我想我该把这篇文章收尾、放点[音乐](https://en.wikipedia.org/wiki/Ramble_On)，然后回去干活了！

Happy tracing!

如果你对更多 Grafana Tempo 动态或搜索进展感兴趣，欢迎来 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-tempo-1-5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2-0&plcmt=in-text) 的 #tempo 频道找我们，在[社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-1-5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2-0&plcmt=in-text)提问，在 [Twitter](https://twitter.com/actually_chores) 上找我们，或者参加我们的[月度社区电话会](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想离「魔法发生的地方」更近一些，为什么不看看我们 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，我们的永久免费套餐现在包含 50GB traces、50GB logs 和 10K series 的 metrics。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=body-txt)。*

---

## 总结

- **1.5 的主线是存储格式换代**：功能列表看着零散，但 Parquet、TraceQL、WAL 重写三件事其实是一条线的前后段，2.0 才是这条线收口的位置。
- **列式收益在查询侧，成本在写入侧**：读取量降到 1/5–1/10、扫描吞吐接近 300 GB/s，代价是 compactor 与 ingester 更吃 CPU 和内存、压缩更慢。评估时要两边一起算。
- **升级前必查两项**：span metrics 的指标名变更会让既有看板和告警断掉，需要同步改 `traces_spanmetrics_latency_*`；使用量上报带来的对象存储权限要求会让最小权限 IAM 策略失效。
- **调参不是可选项**：作者明确给出了 querier / query_frontend / storage 的建议值，说明默认配置面向旧格式，换 Parquet 后并发度与单作业字节数都需要重新设定。
- **实验性仍是实验性**：1.5 里的 Parquet 只建议在可接受重压缩与资源波动的集群上试，作者自己说还在若干内部集群跑，问题请报到 GitHub issues。
- **别忽略小变更**：`tempodb_backend_request_duration_seconds` 替换旧指标、Jsonnet 需要补 ephemeral storage，这类改动不会报错，只会让面板变空或 Pod 起不来。

一句话概括：Tempo 1.5 用 Parquet 换来了查询效率，而真正的兑现要等 2.0 把 TraceQL 和 WAL 一起接上。
