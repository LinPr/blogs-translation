# OpenTelemetry in Focus：2023 年 6 月

> 原文标题：OpenTelemetry in Focus, June 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-06/
> 发布日期：2023-06

---

## 核心要点

- 修复了 1.5.0-rc.1 中引入的导致 "Build" 扩展返回 null 的 bug
- Exemplars 功能已标记为内部，将在 1.6.x 预发布版本中重新添加
- 1.5.1 修复了 1.5.0 中引入的问题，1.5.0 包含以下主要变更
- 请记住，规范和协议达到 1.0 并不意味着所有 OpenTelemetry SIG 都已采用或发布了它
- 版本 0.80.0 已发布，同时还有 0.79

## 导读

欢迎回到 2023 年 6 月的 **OpenTelemetry in Focus**！夏天正式开始了，但外面不只是天气热——这个月我们有一些重大公告和发布。（全文分 3 个小节展开。）

---

你是维护者，并且希望在这里展示些什么？请通过 [邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道联系我们。

## 发布与更新

以下是部分核心仓库的最新动态。

<!-- markdownlint-disable heading-increment -->

##### [规范](https://opentelemetry.io/docs/specs/otel/)

[版本 1.22](https://github.com/open-telemetry/opentelemetry-specification/releases/tag/v1.22.0) 包含一项关于为 metrics 保留 aggregator 规范的建议、将 OTLP 规范迁移到 opentelemetry-proto 仓库，以及解释为什么不建议将自定义属性放在 OTel 命名空间中。

其他领域无变更。

##### [Collector](https://opentelemetry.io/docs/collector/)

[版本 0.80.0](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.80.0) 已发布，同时还有 0.79。

0.80.0 包含一项弃用、增强和模块拆分。弃用的是 `service.PipelineConfig`，取而代之的是 `pipelines.Config`。增强包括新增 dry run 标志、允许在内存中提供 TLS 设置、更新 connector 节点以及各种模块的更新。

0.79.0 包含弃用、增强和 bug 修复。该版本弃用了 `Host.GetExporters` 函数，在 components 命令的输出中添加了 connectors，改进了 scraperhelper 的行为，优化了 multiBatcher 以避免全局锁，并修复了一个与 connectors 中数据复制相关的 bug。

此外，[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.80.0) 也已发布。一些值得关注的变更包括新增 WebSocket processor、各种 receiver 中 metric 单位的更新，以及 SumoLogic exporter 中选项的弃用。更多详情请查看发布说明。

0.79.0 包含若干 bug 修复和增强，包括哈希算法的破坏性变更和端点要求的变更。增强包括改进的 metric 检索和新的配置选项，bug 修复则解决了子进程取消和日志流过滤不正确的问题。

[Operator](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.80.0) 在 6 月发布了三个版本。最新的 v0.80.0 引入了增强，如添加 Skywalking parser 和为 Prometheus CR scrape 配置填充凭证。Bug 修复包括修复升级机制和空的全局 scrape 间隔，并为 operator 中的 NGINX 自动插桩添加了新组件。

Operator 的 0.79.0 包含增强，如为 Node.js 自动插桩提供 Prometheus metric exporter 支持以及将服务版本注入被插桩应用环境的能力。还有一个关于 OpenTelemetry Collector 版本在 status 字段中显示不正确的 bug 修复。

0.78.0 包含增强，如更新各种包、支持基于 Pod 自定义指标的扩缩容，以及改进的配置验证。Bug 修复包括解决 prometheus relabel 配置相关问题和正确设置默认 go 自动插桩版本。更新的组件包括 OpenTelemetry Collector、OpenTelemetry Contrib、Java 自动插桩、.NET 自动插桩、Node.js、Python、Go 和 Apache HTTP Server。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[版本 1.27](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.27.0) 已将 Log Bridge API 和 SDK 标记为稳定。重要变更包括将日志相关内容合并到相应的 artifact 中、将 log SDK artifact 标记为稳定，以及更改 opentelemetry-sdk-extension-autoconfigure 中 otel.logs.exporter 的默认值。该版本还包含 API、SDK、metrics、exporter、测试、SDK 扩展和语义约定方面的各种 bug 修复和改进。

请记住——Log Bridge API 不是面向终端用户的。它用于将现有的 appender（如 Log4j、SLf4J、Logback、JUL）桥接到 OpenTelemetry。

> 💡 **译注**：Log Bridge API 是 OTel 中用于将传统日志框架（如 Log4j、Logback、JUL 等）的日志桥接到 OTel 日志体系的适配层 API，面向库/工具开发者而非终端用户。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.27.0) 已发布，需要进行一些迁移。

- 迁移说明：Jersey 3.0 插桩抑制键的变更、opentelemetry-runtime-metrics artifact 的重命名和拆分、InetSocketAddressNetServerAttributesGetter 和 InetSocketAddressNetClientAttributesGetter 的弃用，以及新的 HTTP 和网络语义约定的引入。
- 新增 Quarkus RESTEasy Reactive 和 Reactor Kafka 的 Java agent 插桩。
- 增强包括 Micrometer bridge、Ktor 插桩、AWS SDK 支持、OkHttp 3、Jetty 11、Spring Boot、AWS Lambda tracing 和类型匹配方面的改进。
- Bug 修复涉及 Logback MDC 插桩、Kafka metrics reporter、Jetty context leak、scalar Mono/Flux 实例过滤等。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[版本 1.14](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.14.0) 为 `SpanExporter` 接口新增了可选的 `forceFlush` 方法。

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[版本 1.5.1](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.5.1) 已发布，同时还有 1.5.0。1.5.1 修复了 1.5.0 中引入的问题，1.5.0 包含以下主要变更：

- 修复了 1.5.0-rc.1 中引入的导致 "Build" 扩展返回 null 的 bug。
- Exemplars 功能已标记为内部，将在 1.6.x 预发布版本中重新添加。
- 新增了一个在 IServiceCollection 可修改时配置 MeterProviderBuilder 的重载。
- Console 和 OpenTelemetryProtocol exporter 不再支持导出 Exemplars。
- ASP.NET Core 插桩已更新，修复了 Activity 停止时 baggage 被清除的问题，并添加了对 System.Text.Encodings.Web 的直接引用。
- HTTP 插桩已更新，修复了网络故障时 metric 数据缺失的问题，并通过避免常见状态码值的装箱来提高性能。

## 项目与社区更新

### OTLP 1.0 来了

OTLP 1.0 已发布（或即将发布）！我们稍后会在博客上发布更多关于这意味着什么的详情。请记住，规范和协议达到 1.0 并不意味着所有 OpenTelemetry SIG 都已采用或发布了它。请留意后续信息。

这仍然是一个重大成就，值得向所有贡献者致以热烈的祝贺。谢谢你们！

### 来自博客

以下是最新的博客文章。想贡献？联系我们！

- [End-User Q&A: OTel at Farfetch](https://opentelemetry.io/blog/2023/end-user-q-and-a-03/) 是 End-User Q&A 系列的最新一篇，嘉宾是 Farfetch 的 Iris Dyrmishi。

- [Creating a Kubernetes Cluster with Runtime Observability](https://opentelemetry.io/blog/2023/k8s-runtime-observability/) 讨论了如何使用 Kubernetes 组件中最近的 tracing 功能来更好地了解你的 K8s 集群。

## 新闻与即将到来的活动

Observability Day 即将来到芝加哥的 KubeCon North America！CFP 开放至 8 月 6 日。[立即提交你的演讲！](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/cfp-colocated-events/)

---

## 总结

**关键结论**

- 修复了 1.5.0-rc.1 中引入的导致 "Build" 扩展返回 null 的 bug
- Exemplars 功能已标记为内部，将在 1.6.x 预发布版本中重新添加
- 1.5.1 修复了 1.5.0 中引入的问题，1.5.0 包含以下主要变更

**行文脉络**

- 发布与更新
- 项目与社区更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
