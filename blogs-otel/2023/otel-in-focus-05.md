# OpenTelemetry 焦点：2023 年 5 月

> 原文标题：OpenTelemetry in Focus, May 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-05/
> 发布日期：2023-05-31

---

## 核心要点

- 这是 OpenTelemetry 项目 2023 年 5 月的月度汇总，涵盖各语言 SDK、Collector 和规范的重要更新
- 此外，Collector 0.78.0 版本带来了按属性键批处理的能力和性能优化
- 在 Specification v1.21 中，Log Bridge API 被标记为稳定，意味着接口不再有破坏性变更
- 与 Trace 和 Metrics 关联，实现完整的可观测性
- 保留现有应用的日志代码不变
- 通过 Log Appender/Handler 将日志统一发送到 OTel Collector

## 导读

欢迎回到 2023 年 5 月的 **OpenTelemetry in Focus**（OpenTelemetry 焦点）！阳光灿烂，天空湛蓝，又到了盘点 OpenTelemetry 项目最新进展的时候！（全文分 3 个小节展开。）

---

你是 maintainer，有想在这里被推荐的内容吗？请通过[邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack 的 #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道留言。

## 版本发布与更新

下面是一些核心仓库的最新更新。

<!-- markdownlint-disable heading-increment -->

##### [规范（Specification）](https://opentelemetry.io/docs/specs/otel/)

[1.21 版本](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.21.0)已发布，包含若干重要变更：

- Log Bridge API 和 SDK 已标记为 stable（稳定）。
- 为基于文件的 OpenTelemetry 配置奠定基础。
- OpenCensus 兼容性规范已标记为 stable。

##### [Collector](https://opentelemetry.io/docs/collector/)

[0.78.0 版本](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.78.0)已发布，连同 0.77 一起。这些版本解决了若干重要的核心问题：

- Batch processor 现在可以按属性键（attribute keys）进行批处理。
- 初步支持内部使用 OpenTelemetry SDK。
- exporter 的默认队列大小从 5000 降到 1000。
- 新增特性门控（feature gate），可关闭高基数（cardinality）的内部指标。

> 💡 **译注**：cardinality（基数）指指标标签（label/attribute）取值组合的数量。高基数会显著增加存储与查询成本，是可观测性系统的常见痛点。

此外，[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.78.0) 也做了若干改动与增强。[Operator](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.77.0) 现在除 Python、Java、Node.js 和 .NET 之外，还支持 Golang 和 Apache HTTP server 的自动插桩（auto-instrumentation）。

##### [Go](https://opentelemetry.io/docs/languages/go/)

[1.16.0/0.39.0 版本](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.16.0)标志着 Go 中的 OpenTelemetry Metric API 进入 stable 发布。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[1.26 版本](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.26.0)是 Log Bridge 的发布候选版本（Release Candidate）。该版本允许 log appender 把现有日志框架的日志桥接进来，使用户可以配置 Log SDK 并决定日志如何被处理和导出。此外，opentelemetry-opentracing-shim 现已 stable，同时还有其他若干 bug 修复与改进。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.26.0) 新增了对 vertx-sql-client 的插桩支持，并修复了若干 bug。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[1.13 版本](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.13.0)已发布，新增了对 gRPC 日志导出的支持，并修复了若干 bug。

#### [Python](https://opentelemetry.io/docs/languages/python/)

[1.18 版本](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.18.0)新增了一项允许通过环境变量设置直方图聚合（histogram aggregation）的特性，并修复了若干与资源探测（resource detection）、导出以及抑制插桩相关的 bug。

- 新增通过环境变量选择直方图聚合方式的能力
- 将 protobuf 编码移到独立的包
- 新增自动插桩中探测 resource detector 的实验性特性
- 修复 `opentelemetry.sdk.metrics.view` 中 ExponentialBucketHistogramAggregation 的导出问题
- 修复 OTLP Exporter 的 headers 类型不匹配问题

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[1.5.0-rc1 版本](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.5.0-rc.1)在多个包上包含大量 bug 修复。

## 项目与社区更新

### YouTube 与会议录像

最近你可能注意到 OpenTelemetry YouTube 频道停止发布会议录像。今后，你将可以通过 Zoom 云端访问会议的录像、文字记录和聊天记录。更多信息请参见[这个 issue](https://github.com/open-telemetry/community/pull/1431)。

从 6 月起，我们会在 OpenTelemetry 频道发布更多精选内容，包括对终端用户的访谈等。请持续关注 OpenTelemetry 博客获取更新。

### 来自博客……

[OpenTelemetry Lambda Layers](https://opentelemetry.io/blog/2023/lambda-release/)现已可用。祝贺 Functions-as-a-Service SIG 完成这次发布！

博客上新了一批讨论 [Histograms vs. Summaries](https://opentelemetry.io/blog/2023/histograms-vs-summaries/) 与 [Exponential Histograms](https://opentelemetry.io/blog/2023/exponential-histograms/) 的系列文章，对这一重要话题做了概览。

## 新闻与即将到来的活动

OpenTelemetry in Practice 将于 6 月 8 日 10:00 PT/13:00 ET/19:00 CET 举行，嘉宾是来自 Farfetch 的 Iris Dyrmishi。更多信息请见 CNCF Slack 上的 #otel-comms 频道。

Observability Day 将登陆在芝加哥举办的 KubeCon North America！请留意 [KubeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 页面获取更多信息。征稿（Call for Proposals）预计 6 月初开放。

---

## 总结

**关键结论**

- 这是 OpenTelemetry 项目 2023 年 5 月的月度汇总，涵盖各语言 SDK、Collector 和规范的重要更新
- 此外，Collector 0.78.0 版本带来了按属性键批处理的能力和性能优化
- 在 Specification v1.21 中，Log Bridge API 被标记为稳定，意味着接口不再有破坏性变更

**行文脉络**

- 版本发布与更新
- 项目与社区更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
