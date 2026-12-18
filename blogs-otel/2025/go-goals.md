# OpenTelemetry Go 2025 年目标

> 原文标题：OpenTelemetry Go 2025 Goals
> 原文链接：<https://opentelemetry.io/blog/2025/go-goals/>
> 发布日期：2025-01-14

---

## 核心要点

- OpenTelemetry Go 团队公布了 2025 年的发展路线图，包含六个核心目标，旨在推动项目发展并加强与 OpenTelemetry 生态系统的集成
- 这些目标涵盖了语义约定升级、SDK 自观测性、运行时指标稳定化、日志 API 稳定化、HTTP 仪表化稳定化以及基于文件的配置支持
- 路线图反映了 Go SIG 对数据质量、开发者体验和生态系统兼容性的重视
- 部分目标（如新语义约定）计划在第一季度完成，其他则作为全年持续推进的工作

## 导读

OpenTelemetry Go 团队公布了 2025 年的发展路线图，包含六个核心目标，旨在推动项目发展并加强与 OpenTelemetry 生态系统的集成；这些目标涵盖了语义约定升级、SDK 自观测性、运行时指标稳定化、日志 API 稳定化、HTTP 仪表化稳定化以及基于文件的配置支持；路线图反映了 Go SIG 对数据质量、开发者体验和生态系统兼容性的重视。全文分 2 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

随着 2025 年的开启，[OpenTelemetry Go](https://github.com/open-telemetry/opentelemetry-go) 团队齐聚一堂，制定今年的路线图。我们的重点是推动 OpenTelemetry Go 项目前进，同时加强与更广泛的 OpenTelemetry 生态的集成。

## 目标

以下是我们目标的概览、预期时间线，以及支持各项倡议的关键贡献者。

### 新的语义约定（Weaver）

- 优先级：第一季度目标
- 跟踪 issue：[#5668](https://github.com/open-telemetry/opentelemetry-go/issues/5668)
- 赞助人：[@MrAlias](https://github.com/MrAlias)

语义约定是 OpenTelemetry 的基础，也是整个生态数据质量的基石。OpenTelemetry 社区最近更新了用于将这些约定生成为可用代码的工具，引入了 [weaver](https://github.com/open-telemetry/weaver) 项目。我们计划将这一新工具集成到 OpenTelemetry Go 项目中，并提供到最新版本语义约定的更新。

> 💡 **译注**：Weaver 是 OpenTelemetry 社区推出的语义约定代码生成工具，能从 SemConv 的 YAML 定义自动生成各语言的类型化常量与工具代码，避免手工维护易出错的字符串字面量。

### SDK 自观测信号

- 优先级：全年目标
- 跟踪 issue：[#2547](https://github.com/open-telemetry/opentelemetry-go/issues/2547)
- 赞助人：[@dashpole](https://github.com/dashpole)

该目标旨在增强 OpenTelemetry Go SDK 本身的可观测性。我们计划首先添加关于 SDK 中 tracing 部分的指标，并希望扩展到衡量 SDK 所有领域的更多信号。跨所有 OpenTelemetry 语言的统一语义约定对实现这一目标至关重要。

### Go 运行时指标稳定化

- 优先级：全年目标
- 跟踪 issue：[#5655](https://github.com/open-telemetry/opentelemetry-go-contrib/issues/5655)
- 赞助人：[@dashpole](https://github.com/dashpole)

Go 团队最近[更新了 Go 语言内的运行时指标](https://github.com/golang/go/issues/67120)。这些更新已[编入 OpenTelemetry 语义约定](https://github.com/open-telemetry/semantic-conventions/pull/981)，并以可选指标形式在 [`runtime` 包](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/runtime#pkg-overview)中提供。Go SIG 计划收集社区反馈，并将这些指标转为 opt-out 模式，以提供更好的 Go 运行时可观测性。

### Logs API 稳定性

- 优先级：全年目标
- 跟踪项目：[Go: Logs (GA)](https://github.com/orgs/open-telemetry/projects/43)
- 赞助人：[@pellared](https://github.com/pellared)

稳定 Logs API 对提供与 OpenTelemetry 总体目标一致的日志解决方案至关重要。目前，该 API 的非稳定 "beta" 实现在 [`log` 包](https://pkg.go.dev/go.opentelemetry.io/otel/log)中提供，并有到多个流行日志包的桥接：

- [`otellogr`](https://pkg.go.dev/go.opentelemetry.io/contrib/bridges/otellogr)
- [`otellogrus`](https://pkg.go.dev/go.opentelemetry.io/contrib/bridges/otellogrus)
- [`otelslog`](https://pkg.go.dev/go.opentelemetry.io/contrib/bridges/otelslog)
- [`otelzap`](https://pkg.go.dev/go.opentelemetry.io/contrib/bridges/otelzap)
- [`otelzerolog`](https://pkg.go.dev/go.opentelemetry.io/contrib/bridges/otelzerolog)

Go SIG 计划继续推进上游规范的开发。稳定 OpenTelemetry Go 实现的工作依赖于此上游开发，包括 Events 的添加。

### `otelhttp` 稳定化

- 优先级：全年目标
- 跟踪项目：[Go: HTTP Semconv Migration](https://github.com/orgs/open-telemetry/projects/87)
- 赞助人：[@dmathieu](https://github.com/dmathieu)

稳定 [`otelhttp` 插桩包](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp)将确保无缝的 HTTP 可观测性并改进与 OpenTelemetry 生态的集成。在此之前，需要将插桩升级到使用最新稳定版本的语义约定。目前，在向新版本过渡期间，`otelhttp` 包支持语义约定的重复。我们计划在所有 HTTP 插桩中完成对这种重复的支持，然后在所有插桩包中过渡到最新语义约定的 opt-out 模式。

### 基于文件的配置

- 优先级：全年目标
- 跟踪标签：[File-Based Configuration](https://github.com/open-telemetry/opentelemetry-go-contrib/labels/area%3A%20config)
- 赞助人：[@MrAlias](https://github.com/MrAlias)、[@codeboten](https://github.com/codeboten)

这项工作聚焦于支持使用 YAML 和 JSON 文件配置 SDK，让用户更易采用和定制 OpenTelemetry，而不必仅依赖环境变量或代码改动。目前，[`config` 包](https://pkg.go.dev/go.opentelemetry.io/contrib/config)提供了该功能的实现。随着[基于文件的配置在上游规范中走向稳定](https://github.com/orgs/open-telemetry/projects/38)，我们计划让 `config` 保持与这些变更同步，并向其开发提供反馈。

## 结语

OpenTelemetry Go 团队为 2025 年设定了一组有雄心但聚焦的目标。这些倡议将提升可观测性格局、改善开发者体验，并加强 OpenTelemetry 在更广泛生态中的集成。我们期待与社区合作，将这些目标变为现实！

我们想听到你的声音！请在[我们的跟踪 GitHub issue](https://github.com/open-telemetry/opentelemetry-go/issues/6175) 上评论，告诉我们缺失了什么或你希望优先考虑什么。

如果你想参与我们的任何工作并成为 OpenTelemetry Go SIG 的贡献者，请加入我们每周四的 SIG 会议（在 09:00 PT 和 10:00 PT 之间交替），以及 [CNCF Slack](https://slack.cncf.io) 上的 [#otel-go](https://cloud-native.slack.com/archives/C01NPAXACKT) 频道。

---

## 总结

**关键结论**

- OpenTelemetry Go 团队公布了 2025 年的发展路线图，包含六个核心目标，旨在推动项目发展并加强与 OpenTelemetry 生态系统的集成
- 这些目标涵盖了语义约定升级、SDK 自观测性、运行时指标稳定化、日志 API 稳定化、HTTP 仪表化稳定化以及基于文件的配置支持
- 路线图反映了 Go SIG 对数据质量、开发者体验和生态系统兼容性的重视

**行文脉络**

- 目标
- 结语

*（本段由正文结构与核心要点自动整理。）*
