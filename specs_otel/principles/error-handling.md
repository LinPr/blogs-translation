# 错误处理规范

> 原文: https://opentelemetry.io/docs/specs/otel/error-handling/

OpenTelemetry 生成遥测数据以帮助用户监控应用代码。在大多数情况下，该库所执行的工作从应用业务逻辑的角度来看并非必不可少。我们假设用户宁愿丢失遥测数据，也不愿让该库显著改变已插桩应用的行为。

OpenTelemetry 可能通过平台扩展机制启用，或在运行时动态加载。这使得该库的使用对最终用户而言并不明显，甚至可能超出应用开发者的控制范围。这对错误处理提出了一些独特的要求。

---

## 基本错误处理原则

OpenTelemetry 实现 **MUST NOT** 在运行时抛出未处理的异常。

1. API 方法在被最终用户错误使用时 **MUST NOT** 抛出未处理的异常。API 与 SDK **SHOULD** 为缺失或无效的参数提供安全的默认值。例如，如果用户在构造 `Span` 时传入 `null` 作为 span 名称参数，则可以使用 `empty` 之类的名称作为回退值。

2. API 或 SDK **MAY** 在初始化时 *快速失败（fail fast）* 并导致应用程序失败，例如由于用户配置错误或环境问题，但 **MUST NOT** 导致应用程序在运行时之后失败，例如由于从 Collector 接收到的动态配置设置。

3. SDK **MUST NOT** 为其自身操作中的错误抛出未处理的异常。例如，当 exporter 无法连接到其发送遥测数据的端点时，不应抛出异常。

---

## 指导原则

1. 接受外部回调的 API 方法 **MUST** 处理所有错误。

2. 后台任务（如线程、异步任务和派生进程）应在全局错误处理器的上下文中运行，以确保异常不会影响最终用户应用程序。

3. 长时间运行的后台任务不应因内部错误而永久失败。通常，内部异常应仅影响导致该异常的请求的执行上下文。

4. 内部错误处理应遵循特定语言的约定。通常，开发者应尽量缩小错误处理器的作用范围，并为预期的异常添加特殊处理。

5. 注意外部回调和可覆盖的接口：预期它们会抛出异常。

6. 注意调用任何并非由 API 和 SDK 用户明确作为回调提供的方法。SDK 可能决定对用户对象调用的 `ToString` 方法可能实现很差，并导致堆栈溢出。应用程序通常从不调用此方法，因此这种糟糕的实现可能永远不会被应用程序所有者发现。

7. 每当 API 调用返回预期为非 `null` 的值时——在处理逻辑出现错误的情况下——SDK **MUST** 返回一个"无操作（no-op）"或任何其他"默认"对象，该对象（_理想情况下_）已预先分配且随时可用。这样，API 调用点在尝试访问 `null` 对象的方法和属性时就不会崩溃。

---

## 错误处理与性能

错误处理和大量的输入验证可能导致性能下降，尤其是在动态语言中，输入对象类型在编译时无法保证。运行时类型检查会影响性能且容易出错，即使尽了最大努力，异常仍可能发生。

建议使用全局异常处理逻辑，以保证异常不会泄漏到用户代码中。并在 SDK 性能与类型检查的完整性之间做出合理的权衡，以提供更好的错误行为和 SDK 错误排查能力。

---

## 自诊断（Self-Diagnostics）

所有 OpenTelemetry 库——包括 API、SDK、exporter、instrumentation 等——都被鼓励暴露自排查（self-troubleshooting）的指标、span 和其他遥测数据，这些数据可以轻松启用，并在默认情况下过滤掉。

此类遥测的一个好例子是 `Span` exporter，它指示 exporter 花费多少时间上传遥测数据。另一个例子可能是由 `SpanProcessor` 暴露的指标，描述待上传遥测数据的当前队列大小。

每当库抑制了原本会暴露给用户的错误时，库 **SHOULD** 使用特定语言的约定记录该错误。SDK **MAY** 暴露回调，允许最终用户将自诊断与应用代码分开处理。

有关遥测 SDK 关于自身行为的遥测指导，包括 SDK 自可观测性指标，请参阅 [Self-Observability](self-observability.md)。

---

## 配置错误处理器（Configuring Error Handlers）

SDK 实现 **MUST** 允许最终用户更改库对相关错误的默认错误处理行为。应用开发者可能希望在预发布环境中以严格的错误处理方式运行，以捕获 API 的无效使用或格式错误的配置。请注意，以这种方式配置自定义错误处理器是上述基本错误处理原则的唯一例外。最终用户设置或注册自定义错误处理器的机制应遵循特定语言的约定。

### 示例

以下是最终用户注册自定义错误处理器的示例。示例仅供说明目的。OpenTelemetry 客户端作者可以自由偏离这些示例，只要其设计符合上述要求即可。

#### Go

```go
// 基本 Error Handler 接口
type ErrorHandler interface {
  Handle(err error)
}

func Handler() ErrorHandler
func SetHandler(handler ErrorHandler)
```

```go
// 注册自定义 Error Handler
type IgnoreExporterErrorsHandler struct{}

func (IgnoreExporterErrorsHandler) Handle(err error) {
    switch err.(type) {
    case *SpanExporterError:
    default:
        fmt.Println(err)
    }
}

func main() {
    // 其他初始化 ...
    opentelemetrysdk.SetHandler(IgnoreExporterErrorsHandler{})
}
```

#### Java

OpenTelemetry Java 使用 [java.util.logging](https://docs.oracle.com/javase/7/docs/api/java/util/logging/package-summary.html) 来输出和处理所有日志，包括错误。自定义处理器和过滤器可以在代码中注册，也可以使用 Java 日志配置文件注册。

```properties
## 关闭所有错误日志
io.opentelemetry.level = OFF
```

```java
// 创建一个自定义过滤器，不记录来自 exporter 的错误
public class IgnoreExportErrorsFilter implements Filter {

 public boolean isLoggable(LogRecord record) {
    return !record.getMessage().contains("Exception thrown by the export");
 }
}
```

```properties
## 在 BatchSpanProcessor 上注册自定义过滤器
io.opentelemetry.sdk.trace.export.BatchSpanProcessor = io.opentelemetry.extensions.logging.IgnoreExportErrorsFilter
```
