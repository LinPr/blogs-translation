# OpenTelemetry Demo 正式 GA！

> 原文标题：OpenTelemetry Demo now Generally Available!
> 原文链接：<https://opentelemetry.io/blog/2022/announcing-opentelemetry-demo-release/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Demo 应用正式发布 v1.0 版本，达到 General Availability（正式可用）状态
- 默认使用 Jaeger（traces）和 Prometheus（metrics）
- 多语言微服务：C++、.NET、Erlang、Go、Node.js、PHP、Python、Ruby、Rust
- 完整 OTel 覆盖：所有服务使用 OpenTelemetry SDK 插桩
- 三大信号：Traces（完整）、Metrics（部分服务）、Logs（规划中）

## 导读

今年早些时候，我们宣布了一个构建 [OpenTelemetry Demo](https://opentelemetry.io/blog/2022/demo-announcement/) 的项目，以呈现 OpenTelemetry 特性与语言的广度。今天，[Demo SIG](https://cloud-native.slack.com/archives/C03B4CWV4DA) 骄傲地宣布 [OpenTelemetry Demo v1.0](https://github.com/open-telemetry/opentelemetry-demo/tree/v1.0.0)！借助这个 demo，你将能快速运行一个用 100% OpenTelemetry Traces 和 Metrics 插桩的完整端到端分布式系统。

---

![The system architecture of the demo application represented as directed acyclic graph in Jaeger UI](<https://opentelemetry.io/blog/2022/announcing-opentelemetry-demo-release/system-architecture.png)

该项目的一个主要目标是为开发者创建一个健壮的示例应用以学习 OpenTelemetry，我们很自豪地说我们做到了。除 Swift 外，每个 OpenTelemetry 语言 SDK 都在本版本中[得到体现](https://opentelemetry.io/docs/demo/services/)——没错，连 PHP 也有！我们构建了完整的[追踪流程](https://opentelemetry.io/docs/demo/telemetry-features/trace-coverage/)，展示一系列常见插桩任务，例如：

- 从自动插桩中丰富 span。
- 创建自定义 span 以生成更丰富、更有用的 trace。
- 自动和手动传播 trace context。
- 处理可观测性 baggage 以在服务间传递属性。
- 创建 attribute、event 和其他遥测元数据。

> 💡 **译注**：
> - **Span**：trace 中的一条工作单元记录，包含操作名、起止时间、attribute、event、状态等。一条 trace 由若干 span 组成树状结构。
> - **Baggage**：跨服务传播的键值对，与 trace context 一并传递，用于在服务间共享业务上下文属性。
> - **Context Propagation（上下文传播）**：将 trace ID / span ID（及 baggage）随请求跨进程注入与提取，使各服务产生的 span 能拼接成完整调用链。

我们还在[多个服务](https://opentelemetry.io/docs/demo/telemetry-features/metric-coverage/)中集成了 OpenTelemetry Metrics，以覆盖运行时和业务指标用例。

仅提供一个出色的 OpenTelemetry 演示就够了，但我们 1.0 版本想聚焦的不仅是 "怎么做"，还有 "为什么"。为此，我们构建了一个框架，用于实现由 feature flag 控制的[故障场景](https://opentelemetry.io/docs/demo/#scenarios)。此外，我们在文档中包含预配置的 dashboard 和 walkthrough，讲解如何读取和解读每个服务发射的遥测数据，以发现应用中性能回退的根因。

> 💡 **译注**：Feature Flag（特性开关）是一种在不改代码的前提下动态启用/关闭功能的实践。这里用 feature flag 触发故障场景，让用户能人为注入故障，再通过遥测数据练习排查，是可观测性学习的有效手段。

此 demo 的另一个目标是让 OpenTelemetry 的厂商和商业实现者拥有一个标准化目标，围绕它构建各自的 demo。我们已看到相当多的采纳，包括 Datadog、Dynatrace、Honeycomb、Lightstep 和 New Relic 在内的五家公司已将社区 demo 应用集成到其[产品 demo](https://github.com/open-telemetry/opentelemetry-demo#demos-featuring-the-astronomy-shop) 中。我们希望鼓励沿此方向进一步贡献与合作。

然而，达到 1.0 并不意味着我们停下——这个 demo 是一个活的产物，我们打算持续改进。未来数月我们计划随着更多 SDK 趋于成熟，继续迭代并改善 metrics 和 logs 的覆盖。

我们也希望通过扩展应用功能来添加新的插桩场景与模式——请求的队列与异步处理、一个零配置即可探索 demo 的托管版本、添加对 Swift 的支持等等。

我们很乐意你试试这个 demo 并告诉我们你的想法！查看[文档](https://github.com/open-telemetry/opentelemetry-demo/tree/06aa374799319143c15bf7add18a5f056a2c4504/docs?from_branch=main#opentelemetry-demo-documentation)，或用 [Docker](https://opentelemetry.io/docs/demo/docker-deployment/) 或 [Kubernetes](https://opentelemetry.io/docs/demo/kubernetes-deployment/) 运行 demo，并告诉我们你的想法。如想贡献，请在 [GitHub 上提 issue](https://github.com/open-telemetry/opentelemetry-demo/issues) 或加入 CNCF Slack 的 [#otel-community-demo](https://cloud-native.slack.com/archives/C03B4CWV4DA)。

---

## 总结

**关键结论**

- OpenTelemetry Demo 应用正式发布 v1.0 版本，达到 General Availability（正式可用）状态
- 默认使用 Jaeger（traces）和 Prometheus（metrics）
- 多语言微服务：C++、.NET、Erlang、Go、Node.js、PHP、Python、Ruby、Rust

*（本段由正文结构与核心要点自动整理。）*
