# OpenTelemetry in Focus：2023 年 8 月

> 原文标题：OpenTelemetry in Focus, August 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-08/
> 发布日期：2023-08

---

## 核心要点

- 亮点包括新增对指数直方图聚合（exponential histogram aggregation）的支持、对语义约定 1.21 的支持以及 bug 修复
- 版本 1.6.0-rc.1 已发布，带来 metrics 和 export 的小幅变更，以及 Log Bridge 的实验性实现
- 版本 0.84.0 已发布，同时还有 0.83
- 版本 1.15.2 修复了若干 bug
- 欢迎回到 2023 年 8 月的 OpenTelemetry in Focus！

## 导读

欢迎回到 2023 年 8 月的 **OpenTelemetry in Focus**！这个夏天很忙碌，让我们直接进入更新。（全文分 2 个小节展开。）

---

你是维护者，并且希望在这里展示些什么？请通过 [邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道联系我们。

## 发布与更新

以下是部分核心仓库的最新动态。

<!-- markdownlint-disable heading-increment -->

##### [规范](https://opentelemetry.io/docs/specs/otel/)

[版本 1.24](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.24.0) 包含 metrics 和 logs 方面的更新。

##### [Collector](https://opentelemetry.io/docs/collector/)

[版本 0.84.0](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.84.0) 已发布，同时还有 0.83。

值得关注的用户侧变更包括：

- `loggingexporter` 现在在 verbosity level 设为 detailed 时支持 exemplar 日志记录。
- `configgrpc` 现在允许使用任何已注册的 gRPC 负载均衡器名称。
- 内部 traces 现在可以通过 OTLP 导出。
- `configgrpc` 现在支持 gRPC client 中的 `:authority` 伪头部。

此外，还有若干 bug 修复和 Collector API 中针对 exporter 的变更。

[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.84.0) 包含许多更新——请务必查看发布说明。

有若干用户侧变更，包括破坏性变更：

- `jaegerreceiver` 已弃用 remote_sampling 配置。如果指定了该配置，现在将启动失败。在未来的版本中，此功能将被移除，receiver 在指定该配置时将始终失败。
- `googlecloudexporter` 已移除 retry_on_failure 配置，因为该配置在处理重试时引起了问题。
- Datadog processor 已被弃用，取而代之的是 Datadog connector。
- Tanzu Observability（Wavefront）Exporter 已被弃用，取而代之的是原生 OTLP 摄取。
- redisreceiver 现在支持添加 username 参数用于连接 Redis。
- `postgresqlreceiver` 新增了 postgresql.temp_files 指标。
- `receiver/azuremonitor` 为指标新增了 name、type 和 resource_group 等属性。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[版本 1.29](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.29.0) 包含 tracing 和 metrics 的 API 和 SDK 更新。请注意 `zpages` 扩展已被移除。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.29.0) 包含对 Ktor 和 ElasticSearch Rest Client 的支持。

#### [Python](https://opentelemetry.io/docs/languages/python/)

[版本 1.20](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.20.0) 修改了 Prometheus exporter，将非单调 Sum 转换为 Gauge。

#### [Go](https://opentelemetry.io/docs/languages/go/)

[版本 1.17.0](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.17.0) 包含 API 和 SDK 的更新。亮点包括新增对指数直方图聚合（exponential histogram aggregation）的支持、对语义约定 1.21 的支持以及 bug 修复。请注意 Jaeger exporter 已被弃用，取而代之的是 OTLP exporter。

> 💡 **译注**：指数直方图（Exponential Histogram）是一种高效的直方图聚合方式，相比传统固定边界直方图，它使用指数增长的桶边界，能在更低的内存开销下提供更高的分辨率，特别适合表示长尾延迟分布。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[版本 1.15.2](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.15.1) 修复了若干 bug。

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[版本 1.6.0-rc.1](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.6.0-rc.1) 已发布，带来 metrics 和 export 的小幅变更，以及 Log Bridge 的实验性实现。

## 新闻与即将到来的活动

KubeCon North America 将在八周多后于芝加哥举行，日程已公布！[查看可观测性专场](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)，了解关于 OpenTelemetry、Prometheus 等的演讲。

Observability Day 的演讲也即将公布。

如果你计划参加 KubeCon，我们希望为你提供多种与 OpenTelemetry 贡献者和维护者见面、交流和互动的机会。请关注我们的博客获取更多信息。

---

## 总结

**关键结论**

- 亮点包括新增对指数直方图聚合（exponential histogram aggregation）的支持、对语义约定 1.21 的支持以及 bug 修复
- 版本 1.6.0-rc.1 已发布，带来 metrics 和 export 的小幅变更，以及 Log Bridge 的实验性实现
- 版本 0.84.0 已发布，同时还有 0.83

**行文脉络**

- 发布与更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
