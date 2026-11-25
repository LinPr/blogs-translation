# Trace 异常规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/exceptions/

**状态**: [稳定 (Stable)](https://opentelemetry.io/docs/specs/otel/document-status/)，除非另有说明。

本文档定义了如何记录异常及其相关属性。

---

## 目录

- [记录异常 (Recording an Exception)](#记录异常)
- [属性 (Attributes)](#属性)

---

## 记录异常

异常 SHOULD 在其发生的 span 上作为 `Event` 进行记录，且仅当该异常在 span 结束时仍未被处理，并导致 span 状态被设置为 `ERROR` 时，才进行记录。

事件的名称 MUST 为 `"exception"`。

> **状态说明**: [开发中 (Development)](https://opentelemetry.io/docs/specs/otel/document-status/) — 关于如何跨信号 (signals) 报告错误的详细信息，请参阅 [Recording Errors](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/general/recording-errors.md) 文档。

### 典型实现模板

以下是使用 [API 提供的 `recordException` 方法](https://opentelemetry.io/docs/specs/otel/trace/api/#record-exception) 实现此语义约定的自动插桩 (auto-instrumentation) 的典型模板（伪 Java 代码）：

```java
Span span = myTracer.startSpan(/*...*/);
try {
  // Code that does the actual work which the Span represents
} catch (Throwable e) {
  span.recordException(e);
  span.setAttribute(AttributeKey.stringKey("error.type"), e.getClass().getCanonicalName());
  span.setStatus(StatusCode.ERROR, e.getMessage());
  throw e;
} finally {
  span.end();
}
```

**模板说明：**

1. 通过 `myTracer.startSpan(...)` 启动一个 span。
2. 在 `try` 块中执行该 span 所代表的实际工作代码。
3. 在 `catch` 块中：
   - 调用 `span.recordException(e)` 将异常记录为 span 上的事件。
   - 通过 `span.setAttribute(AttributeKey.stringKey("error.type"), e.getClass().getCanonicalName())` 设置 `error.type` 属性为异常类的规范名称 (canonical name)。
   - 通过 `span.setStatus(StatusCode.ERROR, e.getMessage())` 将 span 状态设置为 `ERROR`，并将异常消息作为状态描述。
   - 重新抛出 (re-throw) 异常。
4. 在 `finally` 块中调用 `span.end()` 结束 span，确保无论是否发生异常，span 都会被正确关闭。

---

## 属性

表示异常的事件 MUST 具有事件名称 `exception`。

此外，以下属性 SHOULD 被填充：

| 属性名                  | 说明                           |
|-------------------------|-------------------------------|
| `exception.message`     | 异常消息 (exception message)   |
| `exception.stacktrace`  | 异常堆栈跟踪 (stack trace)     |
| `exception.type`        | 异常类型 (exception type)      |

这些属性的格式与语义定义于 [语义约定 (semantic conventions)](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/exceptions/exceptions-spans.md) 文档中。
