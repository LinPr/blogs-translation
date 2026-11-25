# OpenTracing 兼容性规范

> 原文: https://opentelemetry.io/docs/specs/otel/compatibility/opentracing/

**状态**: [已弃用](../document-status.md)

> **注意**
> OpenTracing 兼容性要求已被弃用。
> 现有 OpenTracing shim 实现 MAY 继续为向后兼容而提供支持，但本规范不再要求实现新的 OpenTracing 兼容性。
>
> OpenTracing 兼容性要求自 2026 年 3 月起弃用。
> 本规范中的 OpenTracing 兼容性要求将不早于 2027 年 3 月移除。

---

## 目录

- [摘要](#摘要)
- [语言版本支持](#语言版本支持)
- [创建 OpenTracing Tracer Shim](#创建-opentracing-tracer-shim)
- [Tracer Shim](#tracer-shim)
  - [启动新的 Span](#启动新的-span)
  - [Inject](#inject)
  - [Extract](#extract)
  - [Close](#close)
- [Span Shim 与 SpanContext Shim 的关系](#span-shim-与-spancontext-shim-的关系)
- [Span Shim](#span-shim)
  - [Get Context](#get-context)
  - [Get Baggage Item](#get-baggage-item)
  - [Set Baggage Item](#set-baggage-item)
  - [Set Tag](#set-tag)
  - [Log](#log)
  - [Finish](#finish)
- [SpanContext Shim](#spancontext-shim)
  - [Get Baggage Items](#get-baggage-items)
- [ScopeManager Shim](#scopemanager-shim)
  - [激活 Span](#激活-span)
  - [获取活跃 Span](#获取活跃-span)
- [Span References](#span-references)
- [进程内传播异常](#进程内传播异常)
  - [隐式与显式支持不匹配](#隐式与显式支持不匹配)

---

## 摘要

OpenTelemetry 项目旨在提供与 [OpenTracing](https://opentracing.io) 项目的向后兼容性，以简化已插桩代码库的迁移。

该功能将以桥接层的形式提供，使用 OpenTelemetry API 实现 [OpenTracing API](https://github.com/opentracing/specification)。该层 MUST NOT 依赖任何 SDK 的具体实现细节。

更具体地说，其目的是允许 OpenTracing 插桩数据使用 OpenTelemetry 进行记录。该 Shim 层 MUST NOT 公开暴露任何上游的 OpenTelemetry API。

从历史上看，该功能定义在独立的 OpenTracing Shim 层中，而不是在 OpenTracing 或 OpenTelemetry API 或 SDK 中。由于此兼容性已被弃用，新实现不再被要求。

除了 `error` 映射（如 [Set Tag](#set-tag) 和 [Log](#log) 部分所述）之外，SHOULD NOT 执行语义约定映射。

在以下场景中，不建议在同一代码库中同时使用 OpenTracing Shim 和 OpenTelemetry API：

- 如果 OpenTracing 插桩代码消费 baggage，因为 `Baggage` 本身可能无法正确传播。
  参见 [Span Shim 与 SpanContext Shim 的关系](#span-shim-与-spancontext-shim-的关系)。
- 对于 OpenTelemetry 中支持**隐式**进程内传播而 OpenTracing 中不支持的语言（如 JavaScript），因为这会破坏预期的传播语义，可能导致 `Context` 使用不正确和 trace 错误。
  参见 [隐式与显式支持不匹配](#隐式与显式支持不匹配)。

本节保留用于迁移和向后兼容性指导。

---

## 语言版本支持

鼓励用户在使用 Shim 层之前检查并更新其语言和运行时组件，因为 OpenTelemetry API 和 SDK 的版本要求可能高于对应的 OpenTracing 版本。

详细信息请参见 [从 OpenTracing 迁移](https://opentelemetry.io/docs/compatibility/migration/opentracing/) 中的 [语言版本支持](https://opentelemetry.io/docs/compatibility/migration/opentracing/#language-version-support) 部分。

---

## 创建 OpenTracing Tracer Shim

此操作用于创建一个新的 OpenTracing `Tracer`。

此操作 MUST 接受以下参数：

- 一个 OpenTelemetry `TracerProvider`。此操作 MUST 使用该 `TracerProvider` 获取名为 `opentracing-shim` 的 `Tracer`，并附带当前 shim 库版本。
- 用于执行 OpenTracing `TextMap` 和 `HTTPHeaders` 格式的注入和提取的 OpenTelemetry `Propagator`。
  如果未指定，Shim 中不会存储任何 `Propagator` 值，全局 OpenTelemetry `TextMap` propagator 将用于 OpenTracing 的 `TextMap` 和 `HTTPHeaders` 两种格式。

该 API MUST 返回一个 OpenTracing `Tracer`。

```java
// 使用全局 propagator 创建 Tracer Shim。
createTracerShim(tracerProvider);

// 创建 Tracer Shim，使用：
// 1) TraceContext propagator 用于 TextMap
// 2) Jaeger propagator 用于 HttpHeaders。
createTracerShim(tracerProvider, OTPropagatorsBuilder()
  .setTextMap(W3CTraceContextPropagator.getInstance())
  .setHttpHeaders(JaegerPropagator.getInstance())
  .build());
```

参见 OpenTracing 传播 [格式](https://github.com/opentracing/specification/blob/master/specification.md#extract-a-spancontext-from-a-carrier)。

---

## Tracer Shim

### 启动新的 Span

参数：

- 操作名称，字符串类型。
- 可选的 [Span references](#span-references) 列表。
- 可选的 [tags](#set-tag) 列表。
- 可选的显式开始时间戳，数值类型。

对于实现了 [ScopeManager](#scopemanager-shim) 接口的 OpenTracing 语言，还定义了以下参数：

- 可选的布尔值，指定是否应将当前 `Span` 忽略作为自动父级。

如果指定了 `Span` references 列表，则列表中第一个 **Child Of** 类型的 `SpanContext` 将作为父级；若无 Child Of 类型，则使用第一个 `SpanContext` 作为父级。列表中的所有值 MUST 以引用类型值作为 `Link` 属性添加为 [Link](../trace/api.md)，即 [opentracing.ref_type](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/general/trace-compatibility.md#opentracing) 设置为 `follows_from` 或 `child_of`。

如果指定了 `Span` references 列表，其 `Baggage` 值的并集 MUST 作为新创建 `Span` 的初始 `Baggage`。对于重复的键，使用哪个 `Baggage` 值是未规定的。如果未指定 references 列表，当前 `Baggage` MUST 作为新创建 `Span` 的初始值。

如果指定了初始 tags 集合，这些值 MUST 在创建 OpenTelemetry `Span` 时设置，而不是在 `Span` 创建后再设置。这样做是为了使这些值对任何 `Span` 创建前的钩子可用，例如，参考 SDK 执行的 [采样](../trace/sdk.md#sampling) 步骤会参考 `Span` 信息（包括初始 tags/attributes）来决定是否采样。

如果指定了初始 tags 集合且包含 OpenTracing `error` tag，在创建 OpenTelemetry `Span` 后，Shim 层 MUST 执行与 [Set Tag](#set-tag) 操作中描述的相同 error 处理。

如果指定了显式开始时间戳，MUST 进行转换以匹配 OpenTracing 和 OpenTelemetry 的单位。

该 API MUST 返回一个 OpenTracing `Span`。

### Inject

参数：

- 一个 `SpanContext`。
- 一个 `Format` 描述符。
- 一个 carrier。

使用构建时配置的显式注册或全局 OpenTelemetry `Propagator` 注入底层 OpenTelemetry `Span` 和 `Baggage`。

- `TextMap` 和 `HttpHeaders` 格式 MUST 使用其显式指定的 `TextMapPropagator`（如有），否则使用全局 `TextMapPropagator`。

即使没有有效的 `SpanContext`，也 MUST 注入任何非空的 `Baggage`。

如果指定的 `Format` 无法识别，MAY 抛出错误，具体取决于特定的 OpenTracing 语言 API（例如 Go 和 Python 会，但 Java 可能不会）。

### Extract

参数：

- 一个 `Format` 描述符。
- 一个 carrier。

使用构建时配置的显式注册或全局 OpenTelemetry `Propagator` 提取底层 OpenTelemetry `Span` 和 `Baggage`。

- `TextMap` 和 `HttpHeaders` 格式 MUST 使用其显式指定的 `TextMapPropagator`（如有），否则使用全局 `TextMapPropagator`。

如果满足以下任意条件，该操作 MUST 返回带有提取值的 `SpanContext` Shim 实例：

- `SpanContext` 有效。
- `SpanContext` 已采样（sampled）。
- `SpanContext` 包含非空的提取 `Baggage`。

否则，该操作 MUST 返回 null 或空值。

```java
if (!extractedSpanContext.isValid()
    && !extractedSpanContext.isSampled()
    && extractedBaggage.isEmpty()) {
  return null;
}

return SpanContextShim(extractedSpanContext, extractedBaggage);
```

如果 `Format` 无法识别或无法提取到值，MAY 抛出错误，具体取决于特定的 OpenTracing 语言 API（例如 Go 和 Python 会，但 Java 可能不会）。

**注意**：返回无效但已采样的 `SpanContext` 实例是为了支持 `jaeger-debug-id` [headers](https://github.com/jaegertracing/jaeger-client-java#via-http-headers)，这些 headers 用于强制传播调试信息。

### Close

OPTIONAL 操作。如果针对特定 OpenTracing 语言实现了此操作，则 MUST 关闭底层 `TracerProvider`（如果它实现了 "closeable" 接口或方法）；否则 MUST 定义为 no-op 操作。

Shim 层 MUST 防止关闭底层 `TracerProvider` 时抛出的错误或异常。

**注意**：不建议用户对同一个 `TracerProvider` 多次调用此操作，因为这可能产生意外副作用、限制或竞争条件，例如单个 Shim `Tracer` 被多次关闭，或多个 Shim `Tracer` 的关闭操作被调用。

---

## Span Shim 与 SpanContext Shim 的关系

根据 OpenTracing 规范，OpenTracing `SpanContext` Shim MUST 包含 `Baggage` 数据，且 MUST 是不可变的。

反过来，OpenTracing `Span` Shim MUST 包含一个 `SpanContext` Shim。当更新关联的 baggage 时，OpenTracing `Span` MUST 将其 OpenTracing `SpanContext` Shim 设置为包含更新后 `Baggage` 的新实例。

以下是上述对象的简要图示：

```
  Span Shim
  +- OpenTelemetry Span (read-only)
  +- SpanContext Shim
        +- OpenTelemetry SpanContext (read-only)
        +- OpenTelemetry Baggage (read-only)
```

OpenTracing Shim 利用上述对象层次结构，正确执行 OpenTelemetry `Span` 及其关联 `Baggage` 的进程内和进程间传播。

由于 OpenTelemetry 不了解此关联，如果在同一代码库中同时使用 OpenTelemetry API 和 OpenTracing Shim，相关 `Baggage` 可能无法正确传播，如下面示例所示：

```java
// methodOne 使用 OpenTelemetry API。
void methodOne(Span span) {
  try (Scope scope = span.makeCurrent()) {
    methodTwo();
  }
}

// methodTwo 使用 OpenTracing Shim。
void methodTwo() {
  io.opentracing.Span span = io.opentracing.util.GlobalTracer.get()
    .activeSpan();

  // 正确设置在底层 io.opentelemetry.api.trace.Span 上
  span.setTag("tag", "value");

  // 值设置在 Shim 层 —— 可能不会被后续传播，
  // 因为 OpenTelemetry 不知道与此 Span 关联的 Baggage。
  span.setBaggageItem("baggage", "item");
}
```

访问关联 `Baggage` 的操作 MUST 对并发调用是安全的。

---

## Span Shim

OpenTracing `Span` 操作 MUST 借助 `SpanContext` Shim 对象，使用底层 OpenTelemetry `Span` 和 `Baggage` 值来实现。

`Log` 操作 MUST 使用 OpenTelemetry `Span` 的 `Add Events` 操作实现。

`Set Tag` 操作 MUST 使用 OpenTelemetry `Span` 的 `Set Attributes` 操作实现。

### Get Context

返回当前的 `SpanContext` Shim。

此操作 MUST 对并发调用是安全的。

### Get Baggage Item

参数：

- baggage 键，字符串类型。

返回当前 `SpanContext` Shim 的 OpenTelemetry `Baggage` 中指定键的值，若不存在则返回 null。

此操作 MUST 对并发调用是安全的。

```java
String getBaggageItem(String key) {
  synchronized(this) {
    // 获取当前 SpanContext 的 Baggage。
    io.opentelemetry.baggage.Baggage baggage = this.spanContextShim.getBaggage();

    // 返回 key 对应的值。
    return baggage.getEntryValue(key);
  }
}
```

### Set Baggage Item

参数：

- baggage 键，字符串类型。
- baggage 值，字符串类型。

创建一个新的 `SpanContext` Shim，其中包含带有指定 `Baggage` 键值对的新 OpenTelemetry `Baggage`，并将其设置为此 `Span` Shim 的当前实例。

此操作 MUST 对并发调用是安全的。

```java
void setBaggageItem(String key, String value) {
  synchronized(this) {
    // 将 value/key 添加到现有 Baggage 中。
    Baggage newBaggage = this.spanContextShim.getBaggage().toBuilder()
      .put(key, value)
      .build();

    // 使用更新后的 Baggage 创建新的 SpanContext。
    SpanContextShim newSpanContextShim = this.spanContextShim
      .newWithBaggage(newBaggage);

    // 更新我们的 SpanContext 实例。
    this.spanContextShim = newSpanContextShim;
  }
}
```

### Set Tag

参数：

- tag 键，字符串类型。
- tag 值，必须是字符串、布尔值或数值类型之一。

在底层 OpenTelemetry `Span` 上调用 `Set Attribute`，传入指定的键值对。

`error` tag MUST [映射](https://github.com/opentracing/specification/blob/master/semantic_conventions.md#standard-span-tags-and-log-fields)到 [StatusCode](../trace/api.md#set-status)：

- `true` 映射为 `Error`。
- `false` 映射为 `Ok`。
- 未设置值时映射为 `Unset`。

如果指定值的类型不被 OTel API 支持，则该值 MUST 转换为字符串。

### Log

参数：

- 一组键值对，其中键必须是字符串，值可以是任意类型。

在底层 OpenTelemetry `Span` 上调用 `Add Events`，传入指定的键值对集合。

`Add Event` 的 `name` 参数 MUST 为键值对集合中 `event` 键对应的值，否则回退使用字面字符串 `log`。

如果键值对集合包含 `event=error` 条目，这些值 MUST [映射](https://github.com/opentracing/specification/blob/master/semantic_conventions.md#log-fields-table)到遵循 [异常语义约定](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/exceptions/exceptions-spans.md) 文档中规定的 `Event`：

- 如果存在键为 `error.object` 的条目且其值是语言特定的 error 对象，则调用 `RecordException(e)`，并将其余的键值对集合作为附加事件属性。
- 否则，调用 `AddEvent`，将 `name` 设置为 `exception`，并将指定键值对集合作为附加事件属性，包括以下键值对的映射：
  - `error.kind` 映射为 `exception.type`。
  - `message` 映射为 `exception.message`。
  - `stack` 映射为 `exception.stacktrace`。

如果指定了显式时间戳，MUST 进行转换以匹配 OpenTracing 和 OpenTelemetry 的单位。

### Finish

在底层 OpenTelemetry `Span` 上调用 `End`。

如果指定了显式时间戳，MUST 进行转换以匹配 OpenTracing 和 OpenTelemetry 的单位。

---

## SpanContext Shim

`SpanContext` Shim MUST 是不可变的，且 MUST 包含关联的 `SpanContext` 和 `Baggage` 值。

### Get Baggage Items

返回一个字典、集合或迭代器（取决于特定语言的 OpenTracing API 要求），由关联的 OpenTelemetry `Baggage` 值支撑。

---

## ScopeManager Shim

对于实现了 `ScopeManager` 接口的 OpenTracing 语言，其操作 MUST 使用 OpenTelemetry Context Propagation API 实现，以获取和设置活跃的 `Context` 实例。

### 激活 Span

参数：

- 一个 `Span`。

将 `Span` Shim 及其底层 `Span` 和 `Baggage` 存储在新的 `Context` 中，然后将其设置为当前活跃实例。

如果指定的 `Span` 为 null，MUST 将其设置为包装无效 `SpanContext` 的 [NonRecordableSpan](../trace/api.md#wrapping-a-spancontext-in-a-span)，以表示没有活跃的 `Span` 或 `Baggage`。

```java
Scope activate(Span span) {
  if (span == null) {
    span = new SpanShim(io.opentelemetry.api.trace.Span.getInvalid());
  }

  SpanShim spanShim = (SpanShim)span;

  // 将关联的 Span 和 Baggage 放入新的 Context 中。
  Context context = Context.current()
    .withValue(spanShim)
    .withValue(spanShim.getSpan())
    .withValue(spanShim.getBaggage());

  // 将 context 设置为当前实例。
  return context.makeCurrent();
}
```

未采样的 OpenTelemetry `Span` 可以正常激活，因为它们具有有效的 `SpanContext`（尽管 `sampled` 标志设置为 `false`）：

```java
// 底层 OpenTelemetry TracerProvider 的 Sampler
// 决定不采样此 Span，因此
// io.opentelemetry.api.trace.Span.getSpanContext().isSampled() == false。
Span span = tracer.buildSpan("operationName").start();

try (Scope scope = tracer.scopeManager().activate(span)) {
  // tracer.scopeManager().activeSpan() == span
}
```

### 获取活跃 Span

返回一个包装当前活跃 OpenTelemetry `Span` 的 `Span` Shim。

如果当前 OpenTelemetry `Span` 的 `SpanContext` 无效且当前 `Baggage` 为空，此操作 MUST 立即返回 null，以表示没有活跃的 `Span` 或 `Baggage`。

如果当前 OpenTelemetry `Span` 的 `SpanContext` 无效但当前 `Baggage` 非空，此操作 MUST 返回一个新的 `Span` Shim，其中包含一个 no-op OpenTelemetry `Span` 和非空的 `Baggage`。

如果当前 `Context` 中存在**匹配的** OpenTelemetry `Span` 和 `Span` Shim 对象，则 MUST 返回该 `Span` Shim。否则，MUST 返回一个包含当前 OpenTelemetry `Span` 和 `Baggage` 的新 `Span` Shim。

```java
Span active() {
  io.opentelemetry.api.trace.Span span = Span.fromContext(Context.current());
  io.opentelemetry.api.baggage.Baggage baggage = Baggage.fromContext(Context.current());
  SpanShim spanShim = SpanShim.fromContext(Context.current());

  // 当前没有真正活跃的 Span。
  if (!span.getSpanContext().isValid()) {
    // 如果没有 Baggage，立即返回 null。
    if (baggage.isEmpty()) {
      return null;
    }

    // 否则返回携带 Baggage 的 no-op Span。
    return SpanShim(baggage);
  }

  // Span 通过 Shim 层激活，复用它。
  if (spanShim != null && spanShim.getSpan() == span) {
    return spanShim;
  }

  // Span 不是通过 Shim 层激活的，
  // 尽力使用当前值。
  new SpanShim(span, baggage);
}
```

---

## Span References

根据 [OpenTracing 规范](https://github.com/opentracing/specification/blob/master/specification.md#references-between-spans) 的定义，一个 `Span` 可以引用零个或多个存在因果关系的 `SpanContext`。引用信息本身由一个 `SpanContext` 和引用类型组成。

OpenTracing 定义了两种引用类型：

- **Child Of**：父 `Span` 在某种程度上依赖子 `Span`。
- **Follows From**：父 `Span` 不以任何方式依赖其子 `Span` 的结果。

OpenTelemetry 没有为这些引用定义严格等价的语义。这些引用类型不应与 [Link](../trace/api.md#link) 功能混淆。但是，此信息会作为 `opentracing.ref_type` 属性保留。

---

## 进程内传播异常

### 隐式与显式支持不匹配

对于 OpenTelemetry 中支持**隐式**进程内传播而 OpenTracing 中不支持（即没有 [ScopeManager](#scopemanager-shim) 支持）的语言，Shim MUST 在其操作中仅使用**显式**上下文传播（例如启动新的 `Span` 时）。这样做是为了轻松符合 OpenTracing API 的显式唯一传播语义：

```ts
// Tracer Shim
startSpan(name: string, options: SpanOptions = {}): Span {
  const otelSpanOptions = ...;

  if (!options.childOf && !options.references) {
    // 不获取也不设置当前 Context/Span，
    // 因为它是隐式传播支持的一部分。
    otelSpanOptions.root = true;
  }
  ...
}
```

在同一代码库中同时使用 OpenTracing Shim 和 OpenTelemetry API 可能导致 trace 使用错误的父 `Span`，这是由于隐式/显式传播期望不同。对于这种情况，Shim MAY 通过**显式**设置提供与 OpenTelemetry 隐式进程内传播的**开发中**集成，并警告用户可能消费到错误的父值：

```ts
// Tracer Shim
startSpan(name: string, options: SpanOptions = {}): Span {
  const otelSpanOptions = ...;

  if (!options.childOf && !options.references) {
    if (otShimOptions.supportImplicitPropagation) {
      // 允许 OpenTelemetry 消费当前 Context
      // 以获取父 Span。
      otelSpanOptions.root = false;
    }
    ...
  }
  ...
}
```
