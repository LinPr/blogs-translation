# Go 库插桩

> 原文: https://opentelemetry.io/docs/languages/go/libraries/

## 使用原生插桩库

如果某个库默认内置了 OpenTelemetry 支持，只需在应用中添加并设置 OpenTelemetry SDK，即可从该库获得链路追踪（traces）、指标（metrics）和日志（logs）数据。

> **注意:** 目前我们尚未了解到任何原生集成了 OpenTelemetry 的 Go 库。如果你知道有这样的库，欢迎在 GitHub 上提交 issue 告知我们。

## 使用插桩库

如果某个库没有内置 OpenTelemetry 支持，你可以使用[插桩库（instrumentation libraries）](https://opentelemetry.io/docs/specs/otel/glossary/#instrumentation-library)来为该库或框架生成遥测数据。

例如，[`net/http` 的插桩库](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp)会根据 HTTP 请求自动创建 [span](https://opentelemetry.io/docs/concepts/signals/traces/#spans) 和[指标（metrics）](https://opentelemetry.io/docs/concepts/signals/metrics)。

## 配置

每个插桩库都是一个独立的 Go 包。通常情况下，你需要通过 `go get` 获取对应的包。例如，要获取 [Contrib 仓库](https://github.com/open-telemetry/opentelemetry-go-contrib)中维护的插桩库，可执行以下命令：

```shell
go get go.opentelemetry.io/contrib/instrumentation/{import-path}/otel{package-name}
```

然后根据该库要求的激活方式，在代码中进行配置。

[入门指南（Getting Started）](https://opentelemetry.io/docs/languages/go/getting-started/)提供了一个为 `net/http` 服务器配置插桩的完整示例。

## 可用包

所有可用的 Go 插桩库完整列表可在 [OpenTelemetry 注册表](https://opentelemetry.io/ecosystem/registry/?language=go&component=instrumentation)中查找（按语言 `go` 和组件类型 `instrumentation` 筛选）。

## 后续步骤

插桩库可以为入站和出站 HTTP 请求等场景生成遥测数据，但它们并不会对你的实际应用逻辑进行插桩。

通过在代码中集成[自定义插桩（custom instrumentation）](https://opentelemetry.io/docs/languages/go/instrumentation/)来丰富你的遥测数据。自定义插桩是对标准库遥测的补充，可以为你的运行中应用提供更深层次的洞察。