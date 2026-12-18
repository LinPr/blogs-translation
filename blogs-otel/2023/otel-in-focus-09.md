# OpenTelemetry in Focus：2023 年 9 月

> 原文标题：OpenTelemetry in Focus, September 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-09/
> 发布日期：2023-09

---

## 核心要点

- 指标名最大长度从 63 个字符增加到 255 个字符
- 新增了一条规定：SimpleFixedSizeExemplarReservoir 的默认大小为 1
- 不再保证 Go 1.20 之前版本的兼容性
- 在 OpenTelemetry Collector（v0.86.0）的最新发布中，做了若干重要更新
- Operator v0.85.0 已发布

## 导读

欢迎回到 2023 年 9 月的 **OpenTelemetry in Focus**！秋风为项目带来了一阵忙碌的气息，我们正在为 KubeCon 和 Observability Day 做准备。你会参加吗？我们希望在那里见到你，参加我们的首届 OpenTelemetry Contribfest、项目馆以及更多活动！（全文分 2 个小节展开。）

---

你是维护者，并且希望在这里展示些什么？请通过 [邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道联系我们。

## 发布与更新

以下是部分核心仓库的最新动态。

<!-- markdownlint-disable heading-increment -->

##### [规范](https://opentelemetry.io/docs/specs/otel/)

最新更新（v1.25.0）主要对 Metrics 和 Logs 带来了若干改动。指标名最大长度从 63 个字符增加到 255 个字符。`MetricProducer` 规范已进入特性冻结并稳定化。新增了同步式 gauge 仪表并对指标点持久化做了澄清，并将 “advice” 一词替换为 “advisory parameters”。新增了一条规定：`SimpleFixedSizeExemplarReservoir` 的默认大小为 1。Logs 方面，GCP 数据模型已更新为使用 `TraceFlags` 而非 `gcp.trace_sampled`。此外，OpenTelemetry Protocol 中的一项修改修正并澄清了 OTLP exporter 规范中 “transient error” 的定义。

> 💡 **译注**：Exemplar 是一种把指标采样点与对应的 trace 关联起来的机制，便于从指标下钻到具体的请求链路；`SimpleFixedSizeExemplarReservoir` 即“简单定长样本蓄水池”，是 OTel SDK 中用于决定保留哪些 exemplar 的组件。

兼容性更新包括 OpenTracing Shim 和 Prometheus 的改动——后者在把 Prometheus 转换为 OpenTelemetry 时默认允许更改指标名。

完整详情请见 [v1.24.0 与 v1.25.0 之间的变更](https://github.com/open-telemetry/opentelemetry-specification/compare/v1.24.0...v1.25.0)。

##### [Collector](https://opentelemetry.io/docs/collector/)

在 OpenTelemetry Collector（v0.86.0）的最新发布中，做了若干重要更新。logging exporter 已被弃用，并由新增的 debug exporter 取代。此外，linux/s390x 架构现已纳入交叉构建测试。

本次发布有重要的 API 变更。`service.PipelineConfig` 已被移除，这是一项破坏性变更。若干 `obsreport` 模块的函数和 struct 被弃用，主要涉及 Exporter、Processor、Receiver 和 Scraper 相关功能。这些功能已被迁移到各个 helper 模块。

详细描述以及相应的迁移和弃用链接，可在[发布页面](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.86.0)查看。

[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.86.0) 也包含许多更新。重要的破坏性变更包括移除已弃用的 `jaeger` 和 `jaegerthrifthttp` exporter，以及对 `pkg/ottl`、`pkg/stanza`、mongoDb receiver、Azure Monitor exporter、`tailsampling` processor 等多个包的改动，以符合 `checkapi`。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在 transform processor 里编辑遥测数据的一种表达式语言；`pkg/ottl` 是其实现包。

增强包括：`tailsampling` processor 支持亚秒级决策等待时间、`resourcedetection` processor 支持 host 的 cpuinfo 属性、`split.Config` 新增 `omit_pattern` 设置，以及 `pkg/ottl` 包的若干更新（如新增 `TruncateTime` 函数、支持函数调用中的命名参数等）。

bug 修复包括：`tailsampling` processor 接受重复策略名的问题、AWS EMF Exporter 中含 NaN 值指标的 JSON 序列化错误、导出时 AWS X-Ray 元数据结构的恢复，以及对各组件的其他多项 bug 修复。

v0.85.0 中也有若干破坏性变更：

- 移除已弃用的 Kubernetes API 资源（如 HorizontalPodAutoscaler v2beta2 和 CronJob v1beta1），意味着这些资源的指标将不再在 Kubernetes 1.22 及更早版本上输出。
- Prometheus exporter 现在默认附加类型和单位后缀，可通过将 `add_metric_suffixes` 设为 false 禁用。
- 将 `attributesprocessor` 和 `resourceprocessor` 的 feature gate `coreinternal.attraction.hash.sha256` 过渡为稳定。

再次提醒，升级前请仔细阅读发布说明。

[Operator v0.85.0](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.85.0) 已发布。增强包括：autoinstrumentation 中为基于 Alpine 镜像的 .NET 自动插桩增加支持，Go 自动插桩支持升级到 v0.3.0-alpha。此外，Operator 现在允许 collector CRD 指定要挂载的 configmap 列表，并引入了新的协调方法以减少复杂性和重复。还修复了一个 bug：确保在实例变化时升级机制运行，尤其适用于 operator 升级时实例从非受管转为受管的场景。组件更新包括 OpenTelemetry Collector、Contrib 以及若干语言特定的自动插桩。

重要变更：Operator 现在引入了可靠的升级机制来处理实例变化。

破坏性变更：Go 自动插桩支持从之前版本大幅升级到 v0.3.0-alpha，可能包含重大变化。

本次发布也包含 v0.84.0 的破坏性变更：

- Target allocator 不再有默认内存和 CPU 限制，以匹配 collector 默认值。
- 使用 Prometheus exporter 时会创建 ServiceMonitors。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[版本 1.30](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.30.1) 包含许多对 incubating API 和 SDK 的更新。在 API incubator 中新增了实验性同步 gauge。SDK Metric System 通过新增属性 advice API、`AttributesProcessor.toString`、属性过滤 helper 增强了功能，并把指标名最大长度从 63 增加到 255 字符。Prometheus exporter 对非 UCUM 单位及其在 TYPE 和 HELP 注释中的单位附加做了改动。

> 💡 **译注**：UCUM（Unified Code for Units of Measure）是统一的单位度量编码，用于在指标中规范表达单位。

在 SDK Extensions 中，incubator 新增了基于文件的配置支持。Autoconfigure 的 `ConfigProperties#getMap` 过滤器更新以处理空值条目。

开发者需注意一个关键弃用：`io.opentelemetry:opentelemetry-semconv` 已被标记为待移除；现已从新仓库引入替代的 `io.opentelemetry.semconv:opentelemetry-semconv:1.21.0-alpha`。

[Java Instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.30.0) 带来了重要变化，包括新增 Java agent 插桩、增强和 bug 修复。重要变更包括：将实验性 HTTP server metrics 拆分到单独的类、将 `HttpClientResend` 和 `HttpRouteHolder` 重命名为 `HttpClientResendCount` 和 `HttpServerRoute`，以及移除一个已弃用的配置。

新增了 hibernate reactive 的 Java agent 插桩。增强包括支持 AWS Secrets Manager JDBC URL、改进对语义约定变更的支持、将 `javaagent` 加入插桩 BOM 等。还修复了若干 bug，例如 OpenJ9 的 `getDefinedPackage` 查找问题、Lettuce 插桩中的 key 序列化问题、JMX 自动插桩在无触发时不工作的问题等。

#### [Go](https://opentelemetry.io/docs/languages/go/)

[版本 1.19.0](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.19.0) 是 Metrics 的首个稳定版本，标准项目稳定性保证现已适用于 `go.opentelemetry.io/otel/sdk/metric` 包。

新增功能包括一个新的 “Roll the Dice” 应用示例，以及 `WithWriter` 和 `WithPrettyPrint` 选项，用于自定义 `io.Writer` 并以人类可读的 JSON 格式输出。

值得注意的变更包括：允许指标仪表名中包含 `/` 字符，以及 exporter 默认输出格式更改为更紧凑的形式。

修复的问题包括：SDK 在每次 Collect 时尝试创建 Prometheus 指标（即使已知 scope 无效）的反复问题。移除方面，`go.opentelemetry.io/otel/bridge/opencensus.NewMetricExporter` 已被 `NewMetricProducer` 取代。

由于内容较多，详细信息建议参考[完整 Changelog](https://github.com/open-telemetry/opentelemetry-go/compare/v1.18.0...v1.19.0)。

请注意 v1.18.0 包含若干弃用和移除：

- Jaeger exporter 和示例已被移除，因为 Jaeger 现在原生支持 OTLP。
- 不再保证 Go 1.20 之前版本的兼容性。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[版本 1.17.0](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.17.0) 修复了之前版本中一个意外的破坏性变更。

实验包中有若干重要变更，包括弃用旧版配置 API。

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[版本 1.6.0](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.6.0) 包含对 metrics 的小幅更新。

## 新闻与即将到来的活动

KubeCon North America 即将在芝加哥举行，日程已公布！[查看可观测性专场](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)，了解关于 OpenTelemetry、Prometheus 等的演讲。

[Observability Day](https://colocatedeventsna2023.sched.com/overview/type/Observability+Day) 也将回归，并且看起来会很棒！可在上述链接查看已公布的日程。

我们还很高兴地宣布首届 [Contribfest](https://kccncna2023.sched.com/event/1R2rQ)！你将有机会与 Collector 和 JavaScript SIG 的维护者一起处理 issue 和 PR，并进一步了解如何为 OpenTelemetry 贡献。

请继续关注本周博客，我们将全面介绍今年 11 月 KubeCon 期间的所有活动！

---

## 总结

**关键结论**

- 指标名最大长度从 63 个字符增加到 255 个字符
- 新增了一条规定：SimpleFixedSizeExemplarReservoir 的默认大小为 1
- 不再保证 Go 1.20 之前版本的兼容性

**行文脉络**

- 发布与更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
