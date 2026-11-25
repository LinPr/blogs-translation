# OpenTelemetry .NET 自动插桩的指标信号支持

> 原文标题：OpenTelemetry .NET Automatic Instrumentation metric signal support
> 原文链接：<https://opentelemetry.io/blog/2022/dotnet-instrumentation-metrics/>
> 发布日期：文中未注明

---

## 核心要点

- T Automatic Instrumentation 的 0.2.0-beta.1 版本 发布，新增了指标（metric）信号支持！
- 在接下来的几个月里，我们计划支持
- .NET Runtime
- ASP.NET Core
- ASP.NET Framework

## 导读

我们很高兴地宣布 [OpenTelemetry .NET Automatic Instrumentation](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation) 的 [0.2.0-beta.1 版本](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/tag/v0.2.0-beta.1) 发布，新增了指标（metric）信号支持！

---

> 💡 **译注**：OpenTelemetry 的三大信号为 trace（追踪）、metric（指标）和 log（日志）。此次发布为 .NET 自动插桩补上了 metric 信号的支持，使其不再只覆盖 trace。

现在你可以轻松地从以下来源导出指标：

- .NET Runtime
- ASP.NET Core
- ASP.NET Framework
- HTTP 客户端（`System.Net.Http.HttpClient` 和 `System.Net.HttpWebRequest`）
- 使用 [`System.Diagnostics.Metrics`](https://docs.microsoft.com/dotnet/core/diagnostics/metrics-instrumentation) 创建的测量值

在接下来的几个月里，我们计划支持：

- 更多[插桩库](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/v0.2.0-beta.1/docs/config.md#instrumentations)
- 日志（log）信号

请通过你偏好的方式给我们反馈：

- [提交 GitHub issue](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/issues/new)
- 在 [Slack](https://cloud-native.slack.com/archives/C01NR1YLSE7) 上联系我们。如果你是新人，可以[创建 CNCF Slack 账号](https://slack.cncf.io/)。

---

## 总结

**关键结论**

- T Automatic Instrumentation 的 0.2.0-beta.1 版本 发布，新增了指标（metric）信号支持！
- 在接下来的几个月里，我们计划支持
- .NET Runtime

*（本段由正文结构与核心要点自动整理。）*
