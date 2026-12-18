# Loki 3.0 发布：Bloom filter、原生 OpenTelemetry 支持，以及更多！

> 原文标题：Loki 3.0 release: Bloom filters, native OpenTelemetry support, and more!
> 原文链接：https://grafana.com/blog/grafana-loki-3-0-release-all-the-new-features/
> 发布日期：2024-04-10

---


## 核心要点

- 过去一年里，我们达成并远远超越了一些很酷的里程碑 —— 20,000 个 GitHub star、超过 100,000 个活跃集群，诸如此类
- 我们如今能过滤掉此前查询需要处理的 70% 到 90% 的 chunk
- 在我们的 2024 可观测性调查里，54% 的受访者表示他们使用 OpenTelemetry 比去年更多
- 经过五年的专注开发、无数小时的打磨，以及一个了不起的社区的支持，我们很高兴宣布 Grafana Loki 3.0 现已正式可用
- 为了给选择 OpenTelemetry 的用户提供原生的 OTel 日志体验，我们在 Loki 3.0 里加入了原生 OpenTelemetry 摄取支持

## 导读

欢迎来到 Grafana Loki 的下一章！经过[五年的专注开发](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text)、无数小时的打磨，以及一个了不起的社区的支持，我们很高兴宣布 [Grafana Loki 3.0](https://github.com/grafana/loki) 现已正式可用。（全文分 6 个小节展开。）

---

从 2.0 到 3.0 的旅程里，Loki 发生了许多令人印象深刻的变化。Loki 现在性能更好，能处理更大的规模 —— 同时依然忠于它高效与简单的本源。

%3Aquality(90)%2F&w=3840&q=75)

这些进展受到了社区极为热烈的欢迎（顺便说一句，我们对他们帮助我们走到这里感激不尽！）。过去一年里，我们达成并远远超越了一些很酷的里程碑 —— [20,000 个 GitHub star](https://grafana.com/blog/2023/09/11/grafana-loki-hits-20k-github-stars-20-fun-facts-about-the-open-source-logging-project/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text)、超过 100,000 个活跃集群，诸如此类。

%3Aquality(90)%2F&w=3840&q=75)

在 Loki 3.0 里，我们很兴奋能在项目成功的基础上引入一些非常酷的功能。继续读下去，你会看到我们如何坚守 Loki 的本源 —— 规模化下的简单，以及为开发者做出正确的取舍 —— 同时进一步把 Loki 打造成对开发者（乃至更多人！）最易用的日志聚合平台。

让我们开始吧！

## 用 Bloom filter 加速查询

我们很高兴分享 Loki 3.0 里最酷的新增功能之一：**用 Bloom filter 加速查询**。这是一个实验性功能，让你能比以往更快地找到你想要的特定日志数据。

想象一下，你要在数百万条消息里找一条特定的消息 —— 就像大海捞针。当你大致知道该去哪里找时（换句话说，有一些 label selector 用来过滤），Loki 本来就能很快找到你的日志数据；而现在，有了 Bloom filter 带来的查询加速，我们能更好地支撑这种「大海捞针」的用例。

在 Bloom filter 之前，Loki 必须在所有匹配的 stream 里查看每、一、条、日志行来找到你要的东西。如果你想从昨天的数据里找到一条信息，Loki 就得把那天的一切都加载进来，逐行检查。随着存储的日志数据量增加，Loki 在查询时处理这些数据就需要更多算力。因为 Grafana Labs 在规模化地运营 Loki，我们看到了在汪洋大海般的数据里优化「过滤特定数据」的机会。

这就是 Bloom filter 登场的地方 —— 它让 Loki 在搜索日志数据时聪明得多、高效得多。Bloom filter 让 Loki 不必检查每一条日志，而是可以搜索字符串（例如 order ID 或 user ID），跳过那些不包含你所找信息的大块数据。这就像有一张地图告诉你针可能在哪里，于是你不必把整个草堆翻一遍。

种种迹象都表明 Bloom filter 真的有效。早期内部测试显示，有了 Bloom filter，Loki 在跑查询时可以跳过相当大比例的日志数据。我们的开发环境测试显示，我们如今能过滤掉此前查询需要处理的 70% 到 90% 的 chunk。

下面是一个例子，展示我们用 Bloom filter 跑这类「大海捞针」搜索时看到的结果。这条查询包含若干过滤条件，代表了我们看到客户在 Grafana Cloud Logs（由 Loki 驱动）上运行的一类典型用例。你会看到我们绕过了多少个 chunk 与 stream：

%3Aquality(90)%2F&w=3840&q=75)

结果非常棒！碰更少的数据意味着更快的搜索返回时间，以及对资源更小的压力。

这是一个极具前景的实验性功能，而随着我们让它在 Loki 里更简单、更快，它的未来更值得期待！想进一步了解查询加速，以及如何在你自己的 Loki 集群里启用 Bloom filter，请查阅我们的[加速查询文档](https://grafana.com/docs/loki/latest/operations/query-acceleration-blooms/?pg=blog&plcmt=body-txt)。

## 原生 OpenTelemetry 支持

Loki 团队认识到 OpenTelemetry 正在迅速被采用。在我们的 [2024 可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt#oss-is-the-de-facto-approach-to-observability)里，54% 的受访者表示他们使用 OpenTelemetry 比去年更多。OpenTelemetry 的目标是提供一种厂商无关的方式，无论应用或系统的语言、基础设施或运行时环境如何，都能轻松插桩。这个愿景与 Loki「在用户所在的地方去满足他们」的原则高度一致。

虽然此前已经可以用 [Loki Exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/lokiexporter/README.md) 把 OTel 日志写入 Loki，但它的查询体验并不理想。此前那种方式把数据序列化成 JSON，查询时又需要反序列化，才能操作日志记录里的 OTel 属性与元数据。可行，但不简单。

为了给选择 OpenTelemetry 的用户提供原生的 OTel 日志体验，我们在 Loki 3.0 里加入了原生 OpenTelemetry 摄取支持。

以下是 Loki 的原生 OpenTelemetry endpoint 相较 Loki Exporter 带来的一些好处：

- **简化的摄取管道：** 不再需要在 OpenTelemetry collector（例如 [Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text)）与 Grafana Cloud 之间放一个 Loki Exporter，你的日志摄取管道看起来简化得多。你可以通过仅仅更新 endpoint，就从任何其他兼容 OTel 的日志存储切换到 Loki。
- **改进的查询体验：** 借助[结构化元数据（structured metadata）](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)，Loki 的原生 OpenTelemetry 实现让你在查询时能操作所有 OpenTelemetry 属性与日志事件元数据，而无需任何反序列化。下面是几组截图，展示了通过 Loki 原生 OTel 摄取端点写入的 OTel 日志，相比 Loki Exporter 写入的日志，查询起来容易多少：

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

下面是 OpenTelemetry 日志在 Loki 里的存储方式：

- **Index：** resource attributes 与 Loki 里的 index label 对应得很好，因为两者通常都标识日志的来源。由于 Loki 在有限的 index label 集合下工作得最好，Loki 默认只会挑选少量关键属性存为 index label，其余 resource attribute 则以[结构化元数据](https://grafana.com/docs/loki/next/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)形式随每条日志条目一起存储。
- **Timestamp：** 取 `LogRecord.TimeUnixNano` 或 `LogRecord.ObservedTimestamp` 之一，以设置了哪个为准。如果两者都没设置，则使用摄取时间戳。
- **LogLine：**`LogRecord.Body` 保存日志正文。不过由于 Loki 只支持字符串格式的日志正文，我们会用 [OTEL collector 库里的 AsString 方法](https://github.com/open-telemetry/opentelemetry-collector/blob/ab3d6c5b64701e690aaa340b0a63f443ff22c1f0/pdata/pcommon/value.go#L353)把非字符串值字符串化。
- **[结构化元数据](https://grafana.com/docs/loki/next/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)****：** 凡是不能存进 index label 与 LogLine 的东西，都会存为结构化元数据。

想了解[OTel 日志在 Loki 里如何存储](https://grafana.com/docs/loki/latest/send-data/otel/?pg=blog&plcmt=body-txt#format-considerations)，以及[如何用按租户的 OTLP 配置改变数据在 Loki 里的存储方式](https://grafana.com/docs/loki/latest/send-data/otel/?pg=blog&plcmt=body-txt#changing-the-default-mapping-of-otlp-to-loki-format)的更多细节，请查阅我们的文档。

## Loki 文档改进

Loki 讲的就是简单，我们相信更好的文档能让产品更易用。文档团队与工程团队都在努力更新 [Loki 文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)，让新用户更容易上手。

除了刷新[入门章节](https://grafana.com/docs/loki/latest/get-started/?pg=blog&plcmt=body-txt)的内容，我们还引入了一个新的[快速开始](https://grafana.com/docs/loki/latest/get-started/quick-start/?pg=blog&plcmt=body-txt)主题，带你走一遍若干示例查询，让你能在 Grafana 里看到自己的日志数据。我们还打磨了几个访问量最高的章节：[API](https://grafana.com/docs/loki/latest/reference/api/?pg=blog&plcmt=body-txt) 文档、[配置](https://grafana.com/docs/loki/latest/configure/?pg=blog&plcmt=body-txt)参考，以及[存储](https://grafana.com/docs/loki/latest/operations/storage/?pg=blog&plcmt=body-txt)文档都做了更新，以反映各项弃用，并移除了过时的配置选项。

[Grafana Enterprise Logs（GEL）文档](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=body-txt)也做了重新组织，陈旧的 Loki 内容得到了更新。

## 「我不想学 LogQL」

哎呀……走错博客了！你得去看看我们[另一篇关于 Explore Logs 的文章](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text)，了解这到底是怎么回事。

> 注意：截至 2025 年 2 月 20 日，Explore apps（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 Drilldown apps（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

## 清理营地，以及关于升级的几句话

我们借这次大版本发布的机会，为用户和维护者都做了一些提升体验的改进，让 Loki 更易用。这其中包括对 Helm chart 的改进，让运行 Loki 比以往更容易。在你亲自试用 Loki 3.0 时，请仔细阅读我们的[发布说明](https://grafana.com/docs/loki/latest/release-notes/v3-0/?pg=blog&plcmt=body-txt)与[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=blog&plcmt=body-txt#300)！

我们还借 Loki 3.0 这次发布，统一了 Loki（我们的开源产品）与 Grafana Enterprise Logs（GEL，我们由 Loki 驱动的企业产品）的语义化版本号。GEL 3.0 将于 4 月 11 日发布。如果你在使用 Grafana Enterprise Logs（GEL），请同样在升级到 GEL 3.0 之前查看届时可用的发布说明与相关[文档](https://grafana.com/docs/enterprise-logs/latest/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text)。

下图对比了「有/无 Bloom filter」的查询路径，以及原生 OTel 摄取与 Loki Exporter 的区别：

```
  ① 查询路径：Bloom filter 做了什么

   查询：在 1 天的数据里找一个 order ID
   ┌─────────────────────────────────────────────────────────┐
   │ 没有 Bloom filter                                        │
   │  匹配的 stream ─▶ 加载全部 chunk ─▶ 逐行扫描 ─▶ 命中        │
   │                  （100% 数据都要碰）                       │
   └─────────────────────────────────────────────────────────┘
   ┌─────────────────────────────────────────────────────────┐
   │ 有 Bloom filter                                          │
   │  匹配的 stream ─▶ 查 bloom（这个 chunk 可能含该字符串吗？） │
   │                     │ 否 ──▶ 整块跳过（70%–90% 的 chunk） │
   │                     │ 是 ──▶ 加载该 chunk ─▶ 扫描 ─▶ 命中  │
   └─────────────────────────────────────────────────────────┘

  ② 摄取路径：Loki Exporter vs 原生 OTLP

   OTel Collector ─ loki exporter ─▶ JSON 序列化 ─▶ Loki
                                        │
                          查询时还要反序列化才能用 OTel 属性
                                        ▼
                                  体验「可行但不简单」

   OTel Collector ─ OTLP ─────────▶ Loki 原生 /otlp 端点
                                        │
                       resource attr ──┼──▶ 少量进 index label
                       log body ───────┼──▶ LogLine（字符串化）
                       其余属性 ───────┴──▶ structured metadata
                                        ▼
                              查询时直接可用，无需反序列化
```

两个改进方向其实是一回事：**让「数据在写入时就被组织好」**，这样查询时才不用把整堆原始数据翻一遍。

> 💡 **译注**：几个要点。第一，**Bloom filter 是概率型数据结构**。它能确定地告诉你「某个字符串一定不在这个 chunk 里」，但只能概率性地告诉你「可能在」。这意味着它只会漏判（假阳性），不会误判——所以用它跳过数据是安全的，被拦下来的 chunk 还得再实际扫一遍。这正是它能「skip 70%–90% 的 chunk」而不影响正确性的原因。第二，**Loki 的查询模型决定了 Bloom filter 的价值**。Loki 只索引 label 不索引正文，所以按内容搜（如 order ID）必须暴力扫描；Bloom filter 正好补上这块短板，让「高基数内容检索」不必读全量。第三，**resource attributes 映射到 index label 是有选择的**：index label 基数必须低（否则会产生海量 stream），所以 Loki 默认只挑少量关键属性（如 `service.name`），其余全丢进 structured metadata —— 后者不进索引、随日志行一起存，因此可以有高基数，但查询时得靠 Bloom filter 或扫描。第四，**`LogRecord.Body` 的字符串化**是个易被忽略的细节：OTel 的 body 可以是任意类型（map、int、bytes），而 Loki 的行必须是字符串，所以非字符串值会被 `AsString` 转换。第五，**版本对齐**：Loki 3.0 与 GEL 3.0 从此版本号一致，但这不意味着功能集相同 —— GEL 是商业版，额外有租户管理、集群化运维等能力。

## 感谢 Grafana Loki 社区！

走到 Loki 3.0 是社区的共同努力。我们代表 Grafana Labs 与 Loki 团队，真诚感谢所有用户与贡献者的付出与投入。

我们很想听听你的反馈！来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-loki-3-0-release-all-the-new-features&plcmt=in-text) 的 [#loki-3](https://grafana.slack.com/archives/C06RUQJHTHQ) 频道，或者在 GitHub 上找到 Loki，告诉我们你的想法。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 过去一年里，我们达成并远远超越了一些很酷的里程碑 —— 20,000 个 GitHub star、超过 100,000 个活跃集群，诸如此类
- 我们如今能过滤掉此前查询需要处理的 70% 到 90% 的 chunk
- 在我们的 2024 可观测性调查里，54% 的受访者表示他们使用 OpenTelemetry 比去年更多

**行文脉络**

- 用 Bloom filter 加速查询
- 原生 OpenTelemetry 支持
- Loki 文档改进
- 「我不想学 LogQL」
- 清理营地，以及关于升级的几句话
- 感谢 Grafana Loki 社区！

*（本段由正文结构与核心要点自动整理。）*
