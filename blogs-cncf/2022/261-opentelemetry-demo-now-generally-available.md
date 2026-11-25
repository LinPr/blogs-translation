# OpenTelemetry Demo 正式发布

> 原文标题：OpenTelemetry demo now generally available!
> 原文链接：https://www.cncf.io/blog/2022/10/25/opentelemetry-demo-now-generally-available/
> 发布日期：2022-10-25

---

## 核心要点

- OpenTelemetry Demo v1.0 正式发布，可快速跑起一个 100% 由 OpenTelemetry Traces 与 Metrics 插桩的端到端分布式系统。
- 覆盖除 Swift 之外的所有 OpenTelemetry 语言 SDK，包含 PHP，用来展示多语言混合系统里的完整 trace 链路。
- 演示范围包含自动插桩的 span 增强、自定义 span、上下文自动与手动传播、Baggage 透传、attributes/events 等常见插桩任务。
- 1.0 的重点从「怎么做」转向「为什么」：内置由 feature flag 控制的故障场景，并配套预置 dashboard 与排查文档。
- Datadog、Dynatrace、Honeycomb、Lightstep、New Relic 五家厂商已把社区 demo 集成进各自的产品演示。
- 1.0 不是终点：后续将扩展 metrics/logs 覆盖、增加队列与异步处理场景、提供免安装的托管版本，并补上 Swift 支持。

## 导读

这是一篇项目发布公告，讲的是 OpenTelemetry Demo 从年初立项到 v1.0 的过程与内容边界。它的价值在于给出了一个「官方认可的参考实现」：如果你想学 OTel 该怎么插桩、或者想把自家产品的 demo 对齐到一个中立标准，这个仓库就是答案。文章也交代了 1.0 之后的方向，以及为什么厂商愿意围绕它做集成。读完后你至少知道这个 demo 覆盖了什么、没覆盖什么。

---

今年早些时候，我们宣布了一个构建 [OpenTelemetry Demo](https://opentelemetry.io/blog/2022/demo-announcement/) 的项目，用来展现 OpenTelemetry 各项特性和语言的广度。今天，[Demo SIG](https://cloud-native.slack.com/archives/C03B4CWV4DA) 很自豪地宣布 [OpenTelemetry Demo v1.0](https://github.com/open-telemetry/opentelemetry-demo/tree/v1.0.0)！借助这个 demo，你可以快速跑起一个完整的端到端分布式系统，它 100% 由 OpenTelemetry 的 Traces 与 Metrics 插桩。

这个项目的首要目标之一，是为开发者提供一个健壮的示例应用来学习 OpenTelemetry，我们很自豪地说我们做到了。除 Swift 之外，每一个 OpenTelemetry 语言 SDK 都在这个版本中有体现——是的，连 PHP 都有！我们构建了完整的 trace 链路，用来展示各类常见插桩任务，例如：

- 对自动插桩产生的 span 做信息增强。
- 创建自定义 span，让 trace 更丰富、更有用。
- 自动与手动传播 trace context。
- 处理可观测性 baggage，以便在服务之间传递属性。
- 创建 attributes、events 以及其他遥测元数据。

我们还在多个服务中集成了 OpenTelemetry Metrics，用来覆盖运行时指标与业务指标的用例。

只提供一个出色的 OpenTelemetry 演示本身已经够了，但我们为 1.0 版本特别想强调的，是不只展示「怎么做」，还要展示「为什么」。为此，我们构建了一套由 feature flag 控制的故障场景实现框架。此外，我们在文档中提供了预配置的 dashboard 和操作指引，讲解如何阅读和解读每个服务发出的遥测数据，从而定位应用中性能回退的根本原因。

这个 demo 的另一个目标，是让 OpenTelemetry 的厂商与商业实现方能更顺畅地拥有一个标准化的 demo 构建目标。我们已看到相当多的采用：包括 Datadog、Dynatrace、Honeycomb、Lightstep 和 New Relic 在内的五家公司，已将社区 demo 应用集成进他们的产品演示（列表见[这里](https://github.com/open-telemetry/opentelemetry-demo#demos-featuring-online-boutique)）。我们希望能沿着这条路线鼓励更多贡献与协作。

> 💡 **译注**：为什么厂商愿意围绕一个社区 demo 做集成？因为可观测性厂商的 demo 长期各说各话，客户无法横向比较——每个 demo 的拓扑、语言、故障注入方式都不同，最后比较的其实变成了演示脚本的说服力。有了一个中立、可复现、覆盖多语言的参考应用，厂商的差异就回落到了「同样的数据，你的产品能多快定位到根因」，这才是真正该被比较的东西。

不过，达到 1.0 并不意味着我们停下了——这个 demo 是一个活的产物，我们打算持续改进它。未来几个月，我们计划继续迭代，随着更多 SDK 走向成熟，扩大 metrics 和 logs 的覆盖范围。

我们还希望通过扩展应用的功能来增加新的插桩场景与模式——请求的队列与异步处理、一个无需任何配置即可体验 demo 的托管版本、增加对 Swift 的支持，等等。

我们非常希望你能把这个 demo 跑起来，并告诉我们你的想法！看看文档，或者用 Docker 或 Kubernetes 运行它，然后把你的想法告诉我们。如果你想贡献，请在 GitHub 上[提交 issue](https://github.com/open-telemetry/opentelemetry-demo/issues)，或者到 CNCF Slack 的 [#otel-community-demo](https://cloud-native.slack.com/archives/C03B4CWV4DA) 找我们。

---

## 总结

- **它是什么**：一个官方维护的端到端示例系统（Online Boutique），全部遥测由 OpenTelemetry 产生，用来演示真实的 traces + metrics 链路，而不是玩具级单服务示例。
- **覆盖面**：除 Swift 外的全部 OTel 语言 SDK，重点演示 span 增强、自定义 span、context 传播、baggage、attributes/events 这几类日常插桩动作。
- **1.0 的真正增量**：故障场景框架 + 预置 dashboard。前者回答「出了问题长什么样」，后者回答「怎么从数据读到根因」——这是从教学 demo 走向可演练环境的分界线。
- **生态意义**：五家商业厂商已集成，意味着它事实上成了一个中立的对比基准；对想评估 OTel 落地成本的团队，这是最省事的起点。
- **边界**：1.0 时 metrics/logs 的覆盖仍不完整，异步/队列类场景尚未建模，Swift 缺席。要学这些部分，得等后续版本。
