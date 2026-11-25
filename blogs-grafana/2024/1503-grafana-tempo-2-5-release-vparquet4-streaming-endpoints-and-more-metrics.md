# Grafana Tempo 2.5 发布：vParquet4、流式端点与更多指标能力

> 原文标题：Grafana Tempo 2.5 release: vParquet4, streaming endpoints, and more metrics
> 原文链接：https://grafana.com/blog/grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics/
> 发布日期：2024-06-04

---


## 核心要点

- 它在 Tempo 2.5 中已可用，但要到下一个版本才会成为默认
- 如果想更加深入，请直接跳到 Grafana Tempo 2.5 发布说明或 changelog
- 在 Tempo 2.4 中，我们引入了基础的 rate() 方法
- vParquet4 增加了新列，以支持对 event、link、数组等做查询
- Grafana Tempo 2.5 来了，带来性能改进、为新 TraceQL 特性打下基础的 vParquet4，以及额外的指标能力！

## 导读

[Grafana Tempo 2.5](https://github.com/grafana/tempo/releases/tag/v2.5.0) 来了，带来性能改进、为新 TraceQL 特性打下基础的 vParquet4，以及额外的指标能力！（全文分 5 个小节展开。）

---

上方视频是 TraceQL metrics 的亮点演示，你也可以继续阅读，快速了解 Tempo 的最新更新。如果想更加深入，请直接跳到 [Grafana Tempo 2.5 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-5/?pg=blog&plcmt=body-txt)或 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v250)。

## 更多 TraceQL metrics

[TraceQL metrics](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=blog&plcmt=body-txt) 是 Grafana Tempo 中的实验性功能，它能从 trace 动态生成指标。我们正努力推进 GA，敬请期待。

在 [Tempo 2.4](https://grafana.com/blog/2024/02/29/grafana-tempo-2.4-release-traceql-metrics-tiered-caching-and-tco-improvements/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text) 中，我们引入了基础的 `rate()` 方法。现在，2.5 新增了 `quantile_over_time()` 与 `histogram_over_time()`，让用户可以对数值做聚合，例如至关重要的 span duration。注意，你可以在同一个查询中指定多个分位数。

`{ name = "GET /:endpoint" } | quantile_over_time(duration, .99, .9, .5)`

你可以按任意 span 属性或 resource 属性分组。

`{ name = "GET /:endpoint" } | quantile_over_time(duration, .99) by (span.http.target)`

此外，分位数并不局限于 span duration；span 上任何数值属性都可以用。为了展示这种灵活性，来看这个对 `span.http.status_code` 做的完全没意义的分位数：

`{ name = "GET /:endpoint" } | quantile_over_time(span.http.status_code, .99, .9, .5)`

这些特性非常前沿，和以往一样，我们建议 Tempo 搭配最新版 Grafana 使用，以获得最佳体验。

下图示意 TraceQL metrics 的查询执行路径：

```
  TraceQL 查询
  { status = error } | rate() by (name)
        │
        ▼
  ┌───────────────────────┐
  │ query frontend        │  规划、切分（streaming gRPC）
  └──────────┬────────────┘
             ▼
  ┌───────────────────────┐
  │ querier               │  扫描 vParquet4 block
  │ 逐 span 提取属性      │
  └──────────┬────────────┘
             ▼
  ┌───────────────────────────────┐
  │ 聚合：rate() / quantile_...   │
  └──────────┬────────────────────┘
             ▼
  ┌───────────────────────────────┐
  │ 结果流式返回 → Grafana 绘图   │
  └───────────────────────────────┘
```

## 更多流式端点

在 2.5 中，我们对 Tempo 的 query frontend 组件做了一次大重构。这次重构包含多项性能改进，但我们主要目的是全面加入[流式 gRPC 端点](https://github.com/grafana/tempo/blob/main/pkg/tempopb/tempo.proto#L34-L41)。

目前 Grafana 只支持 TraceQL 流式搜索端点，但我们很快会支持其他端点。我尤其期待 Grafana 支持流式 metrics 端点，这样就能在 Tempo 取数的过程中，看到漂亮的指标曲线一点点画在屏幕上。

尽管 Grafana 尚未支持所有这些端点，但可以用适当构建的 gRPC 客户端调用它们，我们的 [Tempo CLI 工具](https://grafana.com/docs/tempo/latest/operations/tempo_cli/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text)也支持。例如，你可以这样查询流式 metrics：

`./tempo-cli query api metrics localhost:3200 '{ status = error } | rate() by (name)' –use-grpc`

## vParquet4 为新特性铺路

vParquet4 是我们最新的 Parquet 版本。它在 Tempo 2.5 中已可用，但要到下一个版本才会成为默认。vParquet4 增加了新列，以支持对 event、link、数组等做查询。这些特性很快就会加入 TraceQL！

想试验 vParquet4 并为新特性做好准备，你现在就可以[配置 Tempo](https://grafana.com/docs/tempo/latest/configuration/parquet/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text#choose-a-different-block-format) 使用它。我们要感谢 Red Hat 的 [Andreas Gerstmayr](https://github.com/andreasgerstmayr)，他贡献了相关列与代码，使搜索结果能返回[每个服务的 span 数与错误数](https://github.com/grafana/tempo/blob/main/pkg/tempopb/tempo.proto#L121-L127)。我们预计很快会在 Grafana 中支持。

## 重要的破坏性变更

Tempo 2.5 中有两处破坏性变更值得特别指出。

第一，[官方 Docker 镜像](https://hub.docker.com/r/grafana/tempo/tags)里的 Tempo 进程过去以 `root` 运行。在这个版本中，我们改为以 `UID 10001` 运行（这是一次受欢迎的安全更新）。这意味着 ingester、metrics generator 等在磁盘上维护文件的组件，如果不做处理就无法正常启动——新用户 `10001` 无法访问 `root` 创建的旧文件。升级方法请见[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-5/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text)。

第二，原始 vParquet 格式[已被移除](https://github.com/grafana/tempo/pull/3663)于 Tempo 2.5。这意味着无法从 Tempo 2.1 直接升级到 2.5。运维人员需要先升级到某个中间版本，等旧的 vParquet block 全部超出保留期（retention）后，再升级到 2.5。

完整的破坏性变更列表，请查看 [Grafana Tempo 2.5 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-5/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text)或 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v250)。

## Grafana Tempo 的下一步

Tempo 目前有两项主要工作。第一是让 TraceQL metrics GA，第二是继续扩展 TraceQL 语言。

由于 vParquet4 已正式进入代码库，接下来的版本中会持续推出一系列详见 [TraceQL 语言扩展](https://github.com/grafana/tempo/blob/main/docs/design-proposals/2023-11%20TraceQL%20Extensions.md)文档的特性。

经过大量努力，我们确定：为 metrics 对 RF3 trace 做去重无法达到我们期望的性能目标。因此，我们正在讨论 Tempo 的架构调整，以便让 RF1 数据也能写入对象存储，同时维持当前的可用性与持久性水平。如果你想参与这个讨论，请参加[每月 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。我们正在抛出很多想法。

这将是 Tempo 运维方式的重大转变，我们预计它会带来更低的 TCO、更快的 TraceQL，以及规模化的 TraceQL metrics。敬请期待这里的重大变化！

如果你想了解更多 Grafana Tempo 新闻或搜索进展，欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text) 的 #tempo 频道，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text)提问，在 [X（原 Twitter）](https://twitter.com/actually_chores)上联系我们，或参加[每月 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想更贴近「魔法发生的地方」，何不看看我们 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics&plcmt=in-text)？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最简单的方式是使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费额度现在包含 50GB trace、50GB 日志与 10K series 指标。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)**！*

> 💡 **译注**：RF3 指 replication factor 3——同一份 trace block 在三个 ingester 上各存一份。查询时三份数据需要去重，这在 metrics 聚合路径上代价很高，所以才有了「改为 RF1 写入对象存储 + 依赖对象存储自身冗余」的架构讨论。另外，Docker 镜像从 `root` 改为 `UID 10001` 是个容易被忽略的升级陷阱：即便 Kubernetes 里有 `fsGroup`，直接用 `emptyDir` 或宿主目录时仍需手动 `chown`。

---

## 总结

**关键结论**

- 它在 Tempo 2.5 中已可用，但要到下一个版本才会成为默认
- 如果想更加深入，请直接跳到 Grafana Tempo 2.5 发布说明或 changelog
- 在 Tempo 2.4 中，我们引入了基础的 rate() 方法

**行文脉络**

- 更多 TraceQL metrics
- 更多流式端点
- vParquet4 为新特性铺路
- 重要的破坏性变更
- Grafana Tempo 的下一步

*（本段由正文结构与核心要点自动整理。）*
