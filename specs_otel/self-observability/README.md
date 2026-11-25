# 自监控规范

> 原文: https://opentelemetry.io/docs/specs/otel/self-observability/

**状态:** 开发中（Development）

---

## 概述

OpenTelemetry SDK SHOULD 发出关于自身行为的自监控（"内部"）遥测数据，涵盖指标（metrics）、日志（logs）及其他信号，用于描述处理器（processors）、导出器（exporters）和指标读取器（metric readers）的状态。

### 指标约定

SDK 自监控指标的名称、属性和取值定义在 OpenTelemetry 语义约定的 *SDK Metrics* 部分。实现这些指标的 SDK SHOULD 遵循这些约定。

### 启动/关闭期间的注意事项

在 SDK 启动和关闭期间发出的自监控遥测数据属于"尽力而为"（best-effort），因为记录该数据的 SDK 可能尚未初始化，或已经关闭。

---

## 错误处理与自诊断

> 参考: https://opentelemetry.io/docs/specs/otel/error-handling/#self-diagnostics

所有 OpenTelemetry 库（API、SDK、导出器、插桩库）都被鼓励暴露自排查遥测数据——包括指标、spans 等信号——这些数据可以按需启用，并在默认情况下被过滤掉。

**自诊断遥测示例：**
- 一个 span 导出器，追踪上传遥测数据所花费的时间
- 一个 `SpanProcessor` 指标，报告待上传遥测数据的当前队列大小

**错误抑制要求：** 每当库抑制一个本应浮现给用户的错误时，它 SHOULD 使用语言特定的约定记录该错误。

**自定义回调：** SDK MAY 暴露回调，允许终端用户独立于应用代码处理自诊断数据。

---

## 自监控补充指南

> 参考: https://opentelemetry.io/docs/specs/otel/self-observability-supplementary-guidelines/

本节补充（而非扩展）自监控规范。当前自监控主要基于指标，但设计是信号无关的——未来的约定可能会增加描述 SDK 内部状态的 events 或 spans。

### 生命周期排序问题

当涉及多个信号 provider 时，存在一个基本的排序缺口：

- `MeterProvider`、`LoggerProvider`、`TracerProvider` 是独立构建和关闭的。
- 第二个启动的 provider 会错过第一个 provider 设置窗口中的遥测数据。
- 第一个关闭的 provider 会错过其余 provider 拆解窗口中的遥测数据。

因此，生命周期边界处的自监控遥测数据本质上是尽力而为的。对于在 `LoggerProvider` 可用之前或其关闭之后发出的事件，推荐的回退方案是使用语言的原生日志工具、常见生态系统库（如 Rust 中的 `tracing`），或直接写入 stdout/stderr——这些在整个进程生命周期内都可用，且故障模式最少。

### 获取 Meter / Logger

用于发出自监控数据的 provider 有两种获取方式：

#### 方式一：来自 global provider

- 实现最简单；无需额外配置。
- 自监控数据流经用户自己的 pipeline。
- 难以单独路由；增加遥测诱发遥测（telemetry-induced-telemetry）的风险。

#### 方式二：来自显式提供的 provider

- 允许独立的 pipeline 路由和独立的后端/采样配置。
- 引入额外的配置面；当未提供时需要回退决策。

#### 推荐模式（组合方式）

接受显式 provider，当未提供时回退到 global。这与常见的插桩库模式一致，在不强制用户额外配置的情况下给操作员提供灵活性。

### 避免遥测诱发遥测循环

当 SDK 向自身 pipeline 发出数据时，处理过程可能递归触发更多遥测。指标受影响较小；events 和 spans 是主要风险。

两种缓解模式：

#### 1. 专用 provider 隔离

使用独立的 `LoggerProvider` / `TracerProvider` 处理自监控数据，使其永远不会反馈到用户的 pipeline 中。

#### 2. Context flag 抑制

使用 OpenTelemetry `Context` 携带抑制标志，当该标志激活时跳过自监控记录。目前尚无标准化规范（追踪于 [opentelemetry-specification#530](https://github.com/open-telemetry/opentelemetry-specification/issues/530)），但多个 SDK 已独立实现：

| SDK | 实现方式 |
|-----|---------|
| .NET | `SuppressInstrumentationScope` |
| Rust | `Context::enter_telemetry_suppressed_scope` |
| Python | `_SUPPRESS_INSTRUMENTATION_KEY` |
| Java | `InstrumentationUtil.suppressInstrumentation` |

### 稳定性要求

自监控数据受与任何其他 SDK 功能相同的 SDK 稳定性保证约束——"不弱、不例外"。三项推论：

1. 开发中或实验性的指标/属性 MUST 通过 opt-in 方式提供。
2. 当稳定版和实验版共存时，默认只启用稳定部分。
3. 自监控数据不因"只是诊断数据"而豁免稳定性规则。

Opt-in 机制因 SDK 而异：
- 遵循 SDK 实验性功能命名约定的环境变量（如 Go 的 `OTEL_GO_X_OBSERVABILITY`）。
- 编译时 feature flag（如 Rust SDK 中的实验性 Cargo feature）。

---

## SDK 指标语义约定

> 参考: https://opentelemetry.io/docs/specs/semconv/otel/sdk-metrics/

**状态:** 开发中（Development）

这些指标由 SDK 自身发出，用于暴露其内部运行状态。除非另有说明，所有指标均为 **推荐（recommended）** 级别。

---

### Span 指标

#### `otel.sdk.span.live`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{span}` |
| 描述 | 追踪尚未结束的记录中（recording）spans 数量 |

非记录（non-recording）spans 被排除在外，因此 `otel.span.sampling_result` 仅取 `RECORD_ONLY` 或 `RECORD_AND_SAMPLE`。

**属性：**

| 属性名 | 类型 | 要求级别 | 可取值 |
|--------|------|----------|--------|
| `otel.span.sampling_result` | string | Recommended | `DROP` \| `RECORD_ONLY` \| `RECORD_AND_SAMPLE` |

---

#### `otel.sdk.span.started`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{span}` |
| 描述 | 已创建的 span 总数 |

**规范要求：** 实现 MUST 为所有 spans 记录此指标，包括非记录（non-recording）spans。

**属性：**

| 属性名 | 类型 | 要求级别 | 可取值 |
|--------|------|----------|--------|
| `otel.span.parent.origin` | string | Recommended | `none`（根 span）\| `local`（父级 isRemote=false）\| `remote`（父级 isRemote=true）|
| `otel.span.sampling_result` | string | Recommended | `DROP` \| `RECORD_ONLY` \| `RECORD_AND_SAMPLE` |

---

#### `otel.sdk.processor.span.queue.size`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{span}` |
| 描述 | 处理器实例中当前排队的 span 数量 |

仅适用于基于队列的处理器（如 Batching Span Processor）。

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.processor.span.queue.capacity`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{span}` |
| 描述 | 处理器实例的最大队列深度 |

适用性和属性与 `queue.size` 相同。

---

#### `otel.sdk.processor.span.processed`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{span}` |
| 描述 | 完成处理（成功或失败）的 span 数量 |

**规则：**
- 成功时 → `error.type` MUST NOT 设置
- 失败时 → `error.type` MUST 设置
- 队列溢出 → `error.type` = `queue_full`
- 关闭后丢弃 → `error.type` = `already_shutdown`
- span 在提交给导出器时被视为"已处理"，而非在导出完成时

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.exporter.span.inflight`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{span}` |
| 描述 | 已传递给导出器但尚未完成的 span 数量 |

在重试和退避期间，span 持续保持 inflight 状态。

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended（适用时）|
| `server.port` | int | Recommended（适用时）|

---

#### `otel.sdk.exporter.span.exported`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{span}` |
| 描述 | 导出操作已结束（成功或失败）的 span 数量 |

**规则：**
- 重试：仅在最终尝试时计数；中间失败 MUST NOT 递增计数器
- 部分成功（如 OTLP `rejected_spans`）：被拒绝的 spans 计为失败
- 无拒绝原因可用时 → 使用 `rejected` 作为 `error.type`

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

### Log 指标

#### `otel.sdk.log.created`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{log_record}` |
| 描述 | 提交给已启用 SDK Logger 的日志记录数量 |

无额外属性。

---

#### `otel.sdk.processor.log.queue.size`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{log_record}` |
| 描述 | 处理器实例中当前排队的日志记录数量（仅限基于队列的处理器）|

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.processor.log.queue.capacity`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{log_record}` |
| 描述 | 每个处理器实例的最大日志记录队列深度 |

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.processor.log.processed`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{log_record}` |
| 描述 | 已完成处理的日志记录数量 |

镜像 span 处理器规则：
- 队列溢出丢弃 → `queue_full`
- 关闭后丢弃 → `already_shutdown`
- 记录在提交给导出器时视为"已处理"

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.exporter.log.inflight`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{log_record}` |
| 描述 | 已传递给导出器但尚未结束的日志记录数量。在重试期间持续保持 inflight 状态 |

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

#### `otel.sdk.exporter.log.exported`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{log_record}` |
| 描述 | 导出已完成的日志记录数量 |

部分成功语义（`rejected_log_records`）将被拒绝的记录计为失败。

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

### 指标数据点（Metric Data Point）指标

#### `otel.sdk.exporter.metric_data_point.inflight`

| 属性 | 值 |
|------|-----|
| 类型 | UpDownCounter |
| 单位 | `{data_point}` |
| 描述 | 已传递给导出器但尚未完成的数据点数量。在重试期间持续保持 inflight 状态 |

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

#### `otel.sdk.exporter.metric_data_point.exported`

| 属性 | 值 |
|------|-----|
| 类型 | Counter |
| 单位 | `{data_point}` |
| 描述 | 导出操作已结束的数据点数量 |

部分成功（`rejected_data_points`）→ 被拒绝的数据点计为失败。每个数据点每次导出操作 MUST 恰好计数一次。

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

### 操作（Operation）指标

#### `otel.sdk.metric_reader.collection.duration`

| 属性 | 值 |
|------|-----|
| 类型 | Histogram |
| 单位 | `s` |
| 描述 | 指标读取器 collect 操作的持续时间 |

SHOULD 使用 `ExplicitBucketBoundaries` 建议值配置，使用无边界（no boundaries）的单个桶。

**规则：**
- 成功时 → `error.type` MUST NOT 设置
- 失败时 → `error.type` SHOULD 反映原因
- 当部分 MetricProducers 成功、部分失败时 → `error.type` SHOULD 设置为任意一个失败原因

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |

---

#### `otel.sdk.exporter.operation.duration`

| 属性 | 值 |
|------|-----|
| 类型 | Histogram |
| 单位 | `s` |
| 描述 | 导出器操作的持续时间 |

遵循与 `error.type` 和组件属性相同的模式。

**属性：**

| 属性名 | 类型 | 要求级别 |
|--------|------|----------|
| `error.type` | string | Conditionally Required |
| `otel.component.name` | string | Recommended |
| `otel.component.type` | string | Recommended |
| `server.address` | string | Recommended |
| `server.port` | int | Recommended |

---

## 共享属性定义

### `otel.component.name`

- 格式：`<otel.component.type>/<instance-counter>`（如 `batching_span_processor/0`）
- 计数器从 `0` 开始，每创建该类型的新实例递增
- MUST 在 SDK 实例内唯一；MUST NOT 使用 UUID
- 应用重启后 MAY 复用取值

**示例：** `batching_span_processor/0`、`otlp_grpc_span_exporter/1`

### `otel.component.type`

标准化取值列表：

| 取值 | 描述 |
|------|------|
| `batching_span_processor` | SDK 内置批处理 span 处理器 |
| `batching_log_processor` | SDK 内置批处理 log 处理器 |
| `simple_span_processor` | SDK 内置简单 span 处理器 |
| `simple_log_processor` | SDK 内置简单 log 处理器 |
| `periodic_metric_reader` | SDK 内置周期性导出指标读取器 |
| `otlp_grpc_span_exporter` | 通过 gRPC/protobuf 导出 OTLP spans |
| `otlp_grpc_log_exporter` | 通过 gRPC/protobuf 导出 OTLP logs |
| `otlp_grpc_metric_exporter` | 通过 gRPC/protobuf 导出 OTLP metrics |
| `otlp_http_span_exporter` | 通过 HTTP/protobuf 导出 OTLP spans |
| `otlp_http_log_exporter` | 通过 HTTP/protobuf 导出 OTLP logs |
| `otlp_http_metric_exporter` | 通过 HTTP/protobuf 导出 OTLP metrics |
| `otlp_http_json_span_exporter` | 通过 HTTP/JSON 导出 OTLP spans |
| `otlp_http_json_log_exporter` | 通过 HTTP/JSON 导出 OTLP logs |
| `otlp_http_json_metric_exporter` | 通过 HTTP/JSON 导出 OTLP metrics |
| `prometheus_http_text_metric_exporter` | 通过 HTTP text 格式导出 Prometheus metrics |
| `zipkin_http_span_exporter` | 通过 HTTP 导出 Zipkin spans |

### `error.type`

- 回退值：`_OTHER`（稳定）
- SHOULD 具有低基数（low cardinality）
- 成功时 SHOULD NOT 设置

### `server.address` / `server.port`

- 位于代理后方时，这些属性 SHOULD 表示目标服务器，而非中间代理。

---

## 规范要求总结

| 要求 | 级别 | 所在章节 |
|------|------|----------|
| SDK SHOULD 发出自监控遥测数据 | SHOULD | 概述 |
| SDK 实现指标时 SHOULD 遵循语义约定 | SHOULD | 指标约定 |
| 库抑制错误时 SHOULD 记录日志 | SHOULD | 自诊断 |
| SDK MAY 暴露自诊断回调 | MAY | 自诊断 |
| 生命周期边界处为尽力而为 | best-effort | 补充指南 |
| 推荐组合方式获取 provider | 推荐模式 | 补充指南 |
| 实验性指标 MUST 通过 opt-in 提供 | MUST | 稳定性 |
| `otel.sdk.span.started` MUST 记录所有 spans | MUST | Span 指标 |
| 成功时 `error.type` MUST NOT 设置 | MUST NOT | 处理器/导出器指标 |
| 失败时 `error.type` MUST 设置 | MUST | 处理器/导出器指标 |
| 重试时 MUST NOT 多次计数 | MUST NOT | 导出器 span 指标 |
| 每个数据点每次操作 MUST 恰好计数一次 | MUST | 数据点导出指标 |
| `otel.component.name` MUST 在 SDK 实例内唯一 | MUST | 共享属性 |
| `otel.component.name` MUST NOT 使用 UUID | MUST NOT | 共享属性 |
