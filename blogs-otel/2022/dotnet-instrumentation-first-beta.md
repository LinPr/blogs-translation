# OpenTelemetry .NET 自动插桩发布首个 Beta 版

> 原文标题：OpenTelemetry .NET Automatic Instrumentation Releases its first Beta
> 原文链接：<https://opentelemetry.io/blog/2022/dotnet-instrumentation-first-beta/>
> 发布日期：文中未注明

---

## 核心要点

- 通过字节码插桩为自动插桩提供了一条技术路径，相比仅依赖已发布的插桩库，可以支持更多的自动插桩场景
- T Automatic Instrumentation 项目的首个 beta 版本发布！
- 现在，开发者可以使用自动插桩来初始化信号提供者，并为受支持的已插桩库生成遥测数据
- 从 SDK 原生不支持的 .NET 库中采集 trace 数据[^librarysupport]
- 启用指标（metrics）支持

## 导读

我们很高兴地宣布 [OpenTelemetry .NET Automatic Instrumentation](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation) 项目的[首个 beta 版本](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/tag/v0.1.0-beta.1)发布！

---

> 💡 **译注**：**自动插桩（automatic instrumentation）** 指无需手动修改应用代码即可为应用添加遥测数据采集能力。对于 .NET，本项目通过在运行时注入来初始化 OTel SDK 并为受支持的库自动生成遥测数据，开发者无需自行安装和初始化各插桩库。

如果没有这个项目，.NET 开发者需要使用插桩库来自动生成遥测数据。例如，要为入站 ASP.NET Core 请求做插桩，你需要使用 ASP.NET Core 插桩库并用 OpenTelemetry SDK 初始化它。

现在，开发者可以使用[自动插桩](https://opentelemetry.io/docs/specs/otel/glossary/#automatic-instrumentation)来初始化[信号](https://opentelemetry.io/docs/specs/otel/glossary/#signals)提供者，并为受支持的[已插桩库](https://opentelemetry.io/docs/specs/otel/glossary/#instrumented-library)生成遥测数据。这种方式有以下几个好处：

- 通过[字节码插桩](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/v0.1.0-beta.1/docs/design.md#bytecode-instrumentations)为自动插桩提供了一条技术路径，相比仅依赖已发布的插桩库，可以支持更多的自动插桩场景
- 无需安装和初始化插桩库
- 无需修改和重新构建应用即可添加自动插桩
- 入门所需代码更少

首个 beta 版本是一个重要的里程碑，因为它奠定了技术基础，在此之上可以构建丰富的自动插桩能力。此版本包括对以下功能的支持：

- 无需修改代码即可从 .NET 应用采集 trace 数据[^devopsnote]
- 从 SDK 原生不支持的 .NET 库中采集 trace 数据[^librarysupport]

请参阅[示例](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/tree/v0.1.0-beta.1/examples)，了解 OpenTelemetry .NET 自动插桩所涵盖的不同插桩场景的演示。

在接下来的几个月里，我们计划：

- 支持更多[插桩库](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/v0.1.0-beta.1/docs/config.md#instrumented-libraries-and-frameworks)
- 改进依赖管理
- 启用指标（metrics）支持

请通过你偏好的方式给我们**反馈**：

- [提交 GitHub issue](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/issues/new)
- 在 [Slack](https://cloud-native.slack.com/archives/C01NR1YLSE7) 上联系我们。如果你是新人，可以[创建 CNCF Slack 账号](https://slack.cncf.io/)。

[^devopsnote]:
    [支持和不支持场景的文档](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/v0.1.0-beta.1/docs/design.md#supported-and-unsupported-scenarios)描述了当前的限制。

[^librarysupport]:
    [插桩库文档](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/v0.1.0-beta.1/docs/config.md#instrumented-libraries-and-frameworks)包含我们可以从中采集遥测数据的库列表。

---

## 总结

**关键结论**

- 通过字节码插桩为自动插桩提供了一条技术路径，相比仅依赖已发布的插桩库，可以支持更多的自动插桩场景
- T Automatic Instrumentation 项目的首个 beta 版本发布！
- 现在，开发者可以使用自动插桩来初始化信号提供者，并为受支持的已插桩库生成遥测数据

*（本段由正文结构与核心要点自动整理。）*
