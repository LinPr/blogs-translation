# OpenTelemetry .NET 自动插桩达到 1.0.0 版本

> 原文标题：OpenTelemetry .NET Automatic Instrumentation reaches version 1.0.0
> 原文链接：https://opentelemetry.io/blog/2023/otel-dotnet-auto-instrumentation/
> 发布日期：2023-10

---

## 核心要点

- OpenTelemetry .NET SIG 宣布 .NET 自动插桩（Automatic Instrumentation）达到 v1.0.0 稳定版本
- 这是 .NET 生态系统的重要里程碑，意味着 .NET 应用可以无需修改源代码即可发送 traces、metrics 和 logs 到可观测性后端
- 自动插桩提供了安装脚本和 NuGet 包，简化了遥测采集的部署和配置，并与手动插桩完全兼容

## 导读

OpenTelemetry .NET SIG 很高兴地宣布 OpenTelemetry .NET 自动插桩的[首个稳定版本](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/tag/v1.0.0)。

---

你可以使用 OpenTelemetry .NET 自动插桩，在不修改源代码的情况下，将 .NET 应用与服务的 traces、metrics 和 logs 发送到可观测性后端，包括部署在 IIS 上的 ASP.NET 应用以及运行 .NET 应用的 Windows 服务。

.NET 自动插桩包含安装脚本和 NuGet 包，简化了部署和配置遥测采集的工作。自动插桩与手动插桩完全兼容，方便你在需要时发送自定义 span 或指标。

> 💡 **译注**：自动插桩（Auto-Instrumentation）指无需修改业务代码即可为应用生成 traces/metrics/logs 的能力，通常通过 agent 或字节码注入实现；手动插桩（Manual Instrumentation）则是开发者在代码中显式调用 OTel API 来产生遥测数据。

要开始使用，请[阅读文档](https://opentelemetry.io/docs/zero-code/dotnet)或浏览[示例](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/tree/8b0d32d5fc7b809a264ea1d70b69c8d3c32fb297/examples?from_branch=main)，了解 OpenTelemetry .NET 自动插桩覆盖的不同插桩场景。

欢迎反馈：

- [提交 GitHub issue](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/issues/new)。
- 在 [Slack](https://cloud-native.slack.com/archives/C01NR1YLSE7) 上联系我们。如果你是新用户，可以[创建 CNCF Slack 账号](https://slack.cncf.io/)。

---

## 总结

**关键结论**

- OpenTelemetry .NET SIG 宣布 .NET 自动插桩（Automatic Instrumentation）达到 v1.0.0 稳定版本
- 这是 .NET 生态系统的重要里程碑，意味着 .NET 应用可以无需修改源代码即可发送 traces、metrics 和 logs 到可观测性后端
- 自动插桩提供了安装脚本和 NuGet 包，简化了遥测采集的部署和配置，并与手动插桩完全兼容

*（本段由正文结构与核心要点自动整理。）*
