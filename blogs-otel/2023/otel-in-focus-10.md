# OpenTelemetry in Focus：2023 年 10 月

> 原文标题：OpenTelemetry in Focus, October 2023
> 原文链接：https://opentelemetry.io/blog/2023/otel-in-focus-10/
> 发布日期：2023-10

---

## 核心要点

- OpenTelemetry Specification 发布了 1.26.0 版本
- Semantic Conventions v1.22.0 对 JVM、HTTP、System 和 Messaging 命名空间引入了关键性变更
- 和往常一样，10 月 Collector 有两个版本发布
- k8sclusterreceiver：移除 opencensus.resourcetype 属性
- 所需的最低 Kubernetes 版本现为 1.23

## 导读

欢迎回到 2023 年 10 月的 **OpenTelemetry in Focus**！在为芝加哥的 KubeCon North America 做准备之际，这又是忙碌的一个月。到那里之后我们有很多话题要聊，也很期待能与大家面对面交流！（全文分 2 个小节展开。）

---

你是维护者，并且希望在这里展示些什么？请通过 [邮件联系 Austin Parker](mailto:austin+otel@ap2.io)，或在 [CNCF Slack #otel-comms](https://cloud-native.slack.com/archives/C02UN96HZH6) 频道联系我们。

## 发布与更新

以下是部分核心仓库的最新动态。

<!-- markdownlint-disable heading-increment -->

##### [规范与语义约定](https://opentelemetry.io/docs/specs/otel/)

OpenTelemetry Specification 发布了 1.26.0 版本。本次发布包含若干小改动，并新增了一个章节，解释 OpenTelemetry 如何处理组件的升级与版本管理。完整详情请查看 [v1.25.0 与 v1.26.0 之间的变更](https://github.com/open-telemetry/opentelemetry-specification/compare/v1.25.0...v1.26.0)。

Semantic Conventions v1.22.0 对 JVM、HTTP、System 和 Messaging 命名空间引入了关键性变更。

主要破坏性变更与亮点：

- 所有 JVM 指标已从 `process.runtime.jvm.*` 重命名为 `jvm.*`。
- 为 JVM 指标属性新增了命名空间。
- 将 `http.client.duration` 和 `http.server.duration` 指标分别重命名为 `http.client.request.duration` 和 `http.server.request.duration`。
- 将 `jvm.classes.current_loaded` 指标重命名为 `jvm.classes.count`。
- 移除 JVM 指标命名空间中的复数形式。
- 重命名了 `system.cpu.`、`system.memory.`、`system.paging.`、`system.disk.`、`system.filesystem.` 和 `system.network.` 指标下的若干属性。

> 💡 **译注**：Semantic Conventions（语义约定，SemConv）是 OpenTelemetry 对指标、Span、日志等遥测数据的属性名称与取值所做的标准化约定，保证不同语言、不同实现产生的数据可被统一查询与分析。命名空间（namespace）则是把相关属性归类到某个前缀下的组织方式。

HTTP 指标的重要变更包括：将 `http.server.request.size` 指标重命名为 `http.server.request.body.size`，将 `http.server.response.size` 指标重命名为 `http.server.response.body.size`。Messaging 指标的重要变更包括：将 `messaging.message.payload_size_bytes` 重命名为 `messaging.message.body.size`，并移除 `messaging.message.payload_compressed_size_bytes`。此外对 telemetry 指标也做了关键更新，例如将 `telemetry.auto.version` 资源属性重命名为 `telemetry.distro.version`。

本次还引入了多项非破坏性变更，包括新增属性指标、更新命名约定，以及为某些指标引入新的方案。

完整发布说明请见 [此链接](https://github.com/open-telemetry/semantic-conventions/releases/tag/v1.22.0)。在升级 OpenTelemetry SDK 时，请注意这些变化。

##### [Collector](https://opentelemetry.io/docs/collector/)

和往常一样，10 月 Collector 有两个版本发布。发布说明可在 [此处](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.88.0) 查看。

这些版本包含两项主要功能增强，以及少量弃用。新增了用于控制 `pdata` 可变性的 API。此外，所有组件的日志默认切换为采样日志模式。在早期版本中标记为弃用的部分 struct 和方法现已移除。

[collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.88.0) 也发布了多个版本。值得注意的弃用与破坏性变更包括：

- `k8sclusterreceiver`：移除 `opencensus.resourcetype` 属性。
- `splunkhecexporter` 和 `signalfxexporter`：移除 `max_connections` 配置字段，改用 `max_idle_conns` 或 `max_idle_conns_per_host`。
- `dockerstatsreceiver`：`cpu.container.percent` 弃用，推荐使用 `container.cpu.utilization`。
- `parquetexporter` 已被移除。

此外，多种 processor、receiver 和 exporter 都做了改动与增强。

Operator 也多次更新，亮点包括：

- 所需的最低 Kubernetes 版本现为 1.23。
- 支持 NGINX pod 的自动插桩。
- 改进 OpAMP bridge。
- 全面更新各插桩库。

更多详情请见 [发布说明](https://github.com/open-telemetry/opentelemetry-operator/releases/tag/v0.88.0)。

##### [Java](https://opentelemetry.io/docs/languages/java/)

[版本 1.31.0](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.31.0) 包含多项小改动。值得注意的是，语义约定包有一个破坏性变更：已发布一个与语义约定版本对齐的新模块。

[JavaInstrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v1.31.0) 新增了对 Apache Pekko 的插桩，以及大量增强与 bug 修复。

#### [JavaScript](https://opentelemetry.io/docs/languages/js/)

[版本 1.17.1](https://github.com/open-telemetry/opentelemetry-js/releases/tag/v1.17.1) 修复了 tracing 和 metrics 中的若干 bug。实验版本包含若干 bug 修复与对 logging exporter 的增强、直接 Jaeger 导出的弃用等。

#### [.NET](https://opentelemetry.io/docs/languages/dotnet/)

[版本 1.7.0-alpha](https://github.com/open-telemetry/opentelemetry-dotnet/releases/tag/core-1.7.0-alpha.1) 包含多项 bug 修复与更新，其中包括一些破坏性变更。

## 新闻与即将到来的活动

KubeCon North America 即将在芝加哥举行，日程已公布！[查看可观测性专场](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)，了解关于 OpenTelemetry、Prometheus 等的演讲。

[Observability Day](https://colocatedeventsna2023.sched.com/overview/type/Observability+Day) 也将回归，并且看起来会很棒！可在上述链接查看已公布的日程。

我们还很高兴地宣布首届 [Contribfest](https://kccncna2023.sched.com/event/1R2rQ)！你将有机会与 Collector 和 JavaScript SIG 的维护者一起处理 issue 和 PR，并进一步了解如何为 OpenTelemetry 贡献。

最后，记得在 expo 区的 OpenTelemetry Observatory 找到我们，那里有各类 meetup、问答以及与贡献者和用户交流的机会。

---

## 总结

**关键结论**

- OpenTelemetry Specification 发布了 1.26.0 版本
- Semantic Conventions v1.22.0 对 JVM、HTTP、System 和 Messaging 命名空间引入了关键性变更
- 和往常一样，10 月 Collector 有两个版本发布

**行文脉络**

- 发布与更新
- 新闻与即将到来的活动

*（本段由正文结构与核心要点自动整理。）*
