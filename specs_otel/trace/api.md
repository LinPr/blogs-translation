# Tracing API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/api/

## 概述

OpenTelemetry Tracing API 由三个核心组件构成，共同提供分布式追踪能力：

- **TracerProvider**：API 的入口点，负责创建和管理 `Tracer` 实例。
- **Tracer**：负责创建 `Span`，代表一个具体的追踪检测作用域（instrumentation scope）。
- **Span**：表示一次操作的执行过程，是追踪数据的基本单元。

API 设计遵循以下原则：
- 所有接口 MUST 对并发访问安全。
- 当未安装 SDK 时，API MUST 作为 no-op 实现，同时保持上下文传播正常工作。
- 参数设计 MUST 保持向前兼容，以便未来扩展。

---

## TracerProvider 接口

`TracerProvider` 是创建 `Tracer` 的工厂，是整个 Tracing API 的入口点。
每个 `TracerProvider` 实例代表一个独立的追踪配置（采样器、导出器等）。

### Get a Tracer（获取 Tracer）

**要求级别**：MUST 提供此操作。

通过此方法获取与特定 **instrumentation scope** 关联的 `Tracer` 实例。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `name` | 是 | 标识 instrumentation scope（例如库名、包名、模块名）。用于区分不同来源的追踪数据。 |
| `version` | 否 | instrumentation scope 的版本号，例如 `"1.0.0"`。 |
| `schema_url` | 否 | Telemetry Schema 的 URL（自 1.4.0 起支持）。 |
| `attributes` | 否 | 与该 instrumentation scope 关联的属性集合（自 1.13.0 起支持）。 |

#### MUST/SHOULD/MAY 要求

- 若 `name` 为空字符串、null 或其他无效值：MUST 返回一个可正常工作的 `Tracer`，其 `name` 为空字符串，同时记录一条警告日志。MUST NOT 返回 null，MUST NOT 抛出异常。
- 使用相同参数多次调用 SHOULD 返回同一个 `Tracer` 实例（或功能等价的实例）。
- `TracerProvider` 的所有方法 MUST 对并发调用安全。

---

## Tracer 接口

`Tracer` 负责创建 `Span`，代表一个特定的 instrumentation scope（例如某个库或模块）。

### CreateSpan（创建 Span）

**要求级别**：MUST 提供此操作（在部分语言 API 中也称为 `StartSpan`）。

创建一个新的 `Span`。详细参数见下文「Span 创建参数」章节。

#### MUST/SHOULD/MAY 要求

- 每个被创建的 `Span` MUST 最终被结束（调用 `End`），否则会造成资源泄漏。
- 若该 `Tracer` 不支持采样（non-recording），创建的 `Span` MUST 仍为合法的 `Span` 对象（non-recording span），而非 null。
- 新创建的 `Span` MUST NOT 自动成为当前活跃 `Span`（除非通过 Context API 显式激活）。

### Enabled（是否启用）

**要求级别**：SHOULD 提供此操作。

返回一个布尔值，指示该 `Tracer` 当前是否处于活跃/启用状态（即是否会产生有效的追踪数据）。

#### MUST/SHOULD/MAY 要求

- API MUST 设计为允许未来添加参数（向前兼容）。
- 调用方 SHOULD 在每次创建 `Span` 之前调用此方法，因为其返回值可能随时间变化。
- 若返回 `false`，调用方 MAY 跳过构造 `Span` 所需的昂贵计算，以提高性能。

#### MUST/SHOULD/MAY 要求（通用）

- `Tracer` 的所有方法 MUST 对并发调用安全。

---

## Span 创建参数

以下参数在调用 `Tracer.CreateSpan`（或等价方法）时使用。

### Span name（Span 名称）

**是否必需**：必需。

`Span` 名称是人类可读的字符串，用于标识该操作。
SHOULD 使用简短、固定的名称（避免将动态数据放入名称，应使用属性）。

### Parent Context（父上下文）

**是否必需**：可选。

指定该 `Span` 的父级 `Context`，或显式标记为根 `Span`（root span）。

- 若提供了有效的父 `Context`（包含一个有效的 `SpanContext`），新 `Span` MUST 继承父 `Span` 的 `TraceId` 和 `TraceState`。
- 若标记为根 `Span`（或无有效父级），MUST 为该 `Span` 生成新的 `TraceId`。

### SpanKind（Span 类型）

**是否必需**：可选，默认值为 `INTERNAL`。

标识该 `Span` 在分布式系统中的角色。详见「SpanKind 枚举」章节。

### Attributes（属性）

**是否必需**：可选。

与该 `Span` 关联的键值对属性集合。

- 推荐在创建 `Span` 时即传入属性，而非创建后再调用 `SetAttribute`，因为采样器可以在创建阶段读取属性。
- 属性值类型：字符串、布尔值、数值，以及这些类型的数组。

### Links（链接）

**是否必需**：可选。

与其他 `Span` 建立因果关联的有序链接列表。详见「Link 结构」章节。

- SHOULD 在创建 `Span` 时传入 `Links`（而非创建后调用 `AddLink`），以便采样器可见。

### Start timestamp（开始时间戳）

**是否必需**：可选，默认为当前时间。

- SHOULD 仅在 `Span` 的创建时间早于实际调用时间时才显式设置（例如，对历史数据进行检测）。
- 若在追踪实时操作，MUST NOT 显式设置开始时间戳（使用默认当前时间）。

---

## Span 接口

`Span` 表示一次操作的执行过程。所有方法 MUST 对并发调用安全。

### GetContext

**要求级别**：MUST 提供。

返回与该 `Span` 关联的不可变 `SpanContext`。

- 该方法 MUST 在 `Span` 结束（`End` 调用）之后仍可调用，且返回相同的 `SpanContext`。
- 返回值 MUST 是不可变对象。

### IsRecording

**要求级别**：MUST 提供。

返回布尔值，指示该 `Span` 当前是否处于记录状态（即是否会记录事件、属性等数据）。

- 在调用 `End` 之后，MUST 返回 `false`。
- 不接受任何参数。
- no-op `Span` MUST 返回 `false`。

### SetAttribute

**要求级别**：MUST 提供。

为该 `Span` 设置键值对属性。

#### 参数

| 参数名 | 类型 | 说明 |
|--------|------|------|
| `key` | 字符串 | 属性名，MUST NOT 为空。 |
| `value` | 字符串/布尔/数值/数组 | 属性值。 |

#### MUST/SHOULD/MAY 要求

- 使用相同的 `key` 调用时，MUST 覆盖之前设置的值。
- 若 `Span` 已结束，调用 SHOULD 被忽略（no-op）。
- 若 `Span` 为 non-recording，该调用 MUST 为 no-op。
- 若 `value` 为 null 或无效类型，SHOULD 被忽略或删除该属性。

### AddEvent

**要求级别**：MUST 提供。

向 `Span` 添加一个时间戳事件（point-in-time event）。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `name` | 是 | 事件名称，人类可读字符串。 |
| `attributes` | 否 | 与该事件关联的属性集合。 |
| `timestamp` | 否 | 事件发生时间，默认为当前时间。 |

#### MUST/SHOULD/MAY 要求

- 多次调用 MUST 按调用顺序保留事件顺序。
- 若提供了自定义 `timestamp`，SHOULD 使用该时间戳而非当前时间。
- 若 `Span` 已结束或为 non-recording，该调用 MUST 为 no-op。

### AddLink

**要求级别**：MUST 提供（自规范某版本起）。

在 `Span` 创建之后动态添加指向其他 `Span` 的链接。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `SpanContext` | 是 | 目标 `Span` 的上下文。 |
| `attributes` | 否 | 与该链接关联的属性集合。 |

#### MUST/SHOULD/MAY 要求

- 通过 `AddLink` 添加的链接对**头部采样器（head sampler）不可见**，因为采样决策在 `Span` 创建时已做出。
- 若需要采样器可见，SHOULD 在创建 `Span` 时通过 `Links` 参数传入。
- 若 `Span` 已结束或为 non-recording，该调用 MUST 为 no-op。

### SetStatus

**要求级别**：MUST 提供。

设置该 `Span` 的状态码，用于指示操作的最终结果。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `StatusCode` | 是 | 状态码枚举值：`Unset`、`Ok`、`Error`。 |
| `description` | 否 | 状态描述，仅在 `StatusCode` 为 `Error` 时有意义。 |

#### MUST/SHOULD/MAY 要求

- 若 `StatusCode` 为 `Ok` 或 `Unset`，`description` 参数 MUST 被忽略。
- 一旦状态被设为 `Ok`，后续任何修改状态的尝试 SHOULD 被忽略（`Ok` 被视为最终状态）。
- 尝试将状态从 `Ok` 或 `Error` 设回 `Unset` 的操作 SHOULD 被忽略。
- 若 `Span` 已结束或为 non-recording，该调用 MUST 为 no-op。
- 状态具有全序关系：`Ok > Error > Unset`，低优先级的状态无法覆盖高优先级。

### UpdateName

**要求级别**：MUST 提供。

更新该 `Span` 的名称。

#### 参数

| 参数名 | 类型 | 说明 |
|--------|------|------|
| `name` | 字符串 | 新的 `Span` 名称。 |

#### MUST/SHOULD/MAY 要求

- 调用 `UpdateName` 不会影响在 `Span` 创建时已做出的采样决策（采样器不受影响）。
- 若 `Span` 已结束或为 non-recording，该调用 MUST 为 no-op。

### End

**要求级别**：MUST 提供。

标记该 `Span` 结束，记录结束时间戳，并触发数据导出流程。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `timestamp` | 否 | 自定义结束时间戳，默认为当前时间。 |

#### MUST/SHOULD/MAY 要求

- `End` MUST 是非阻塞操作，MUST NOT 在调用线程上执行阻塞 I/O。
- `End` MUST NOT 影响任何子 `Span`（子 `Span` 的生命周期独立于父 `Span`）。
- `End` MUST NOT 自动从当前 `Context` 中移除该 `Span`（上下文管理由 Context API 负责）。
- 在 `End` 调用之后，对该 `Span` 的任何修改操作（`SetAttribute`、`AddEvent` 等）MUST 为 no-op。
- 重复调用 `End` 的行为未定义（实现 MAY 忽略后续调用）。
- 每个被创建的 `Span` MUST 最终调用 `End`，否则会造成资源泄漏。

### RecordException

**要求级别**：SHOULD 提供。

记录异常信息，是 `AddEvent` 的特化版本，专门用于记录异常/错误事件。

#### 参数

| 参数名 | 是否必需 | 说明 |
|--------|----------|------|
| `exception` | 是 | 被捕获的异常对象。 |
| `attributes` | 否 | 附加属性，会与异常的标准属性合并。 |
| `timestamp` | 否 | 事件时间戳，默认为当前时间。 |

#### MUST/SHOULD/MAY 要求

- 调用此方法会创建一个名为 `"exception"` 的事件，并自动填充标准异常属性（如 `exception.type`、`exception.message`、`exception.stacktrace`）。
- 若 `Span` 已结束或为 non-recording，该调用 MUST 为 no-op。
- 此方法 SHOULD NOT 自动将 `Span` 状态设为 `Error`，状态设置由调用方决定。

---

## SpanContext 字段与不可变性规则

`SpanContext` 是 `Span` 的标识信息载体，在分布式系统中用于跨进程传播追踪上下文。`SpanContext` MUST 是不可变对象。

### 字段说明

#### TraceId

- **类型**：16 字节（128 位）数组。
- **有效性**：至少包含一个非零字节。
- **十六进制表示**：32 个小写十六进制字符（例如：`4bf92f3577b34da6a3ce929d0e0e4736`）。
- 根 `Span` MUST 生成全局唯一的新 `TraceId`。
- 子 `Span` MUST 从父 `Span` 继承 `TraceId`。

#### SpanId

- **类型**：8 字节（64 位）数组。
- **有效性**：至少包含一个非零字节。
- **十六进制表示**：16 个小写十六进制字符（例如：`00f067aa0ba902b7`）。
- 每个新创建的 `Span` MUST 生成唯一的 `SpanId`。

#### TraceFlags

- **类型**：1 字节位标志，出现在所有 trace 中。
- **Sampled 标志（bit 0）**：若置位，表示该 `Span` 被采样器选中，应被记录和导出。
- **Random 标志（bit 1）**：若置位，表示 `TraceId` 是随机生成的（而非确定性生成），可用于基于 `TraceId` 的一致性采样。

#### TraceState

- **类型**：遵循 W3C TraceContext 规范的键值对列表。
- 用于在分布式系统中携带供应商特定的追踪信息。
- 子 `Span` MUST 继承父 `Span` 的 `TraceState`。
- `TraceState` 的所有变更操作（get、add、update、delete）MUST 返回新实例，不可修改原始对象。
- 无效输入 MUST 被拒绝（不修改现有 `TraceState`）。

#### IsRemote

- **类型**：布尔值。
- 若该 `SpanContext` 是通过 Propagator（传播器）从远程提取的，则为 `true`。
- 本地创建的子 `Span` 的 `IsRemote` MUST 为 `false`。

### IsValid（有效性判断）

一个 `SpanContext` 满足以下全部条件时为有效（IsValid = true）：

1. `TraceId` 不全为零（至少一个非零字节）。
2. `SpanId` 不全为零（至少一个非零字节）。

### 不可变性规则

- `SpanContext` 对象 MUST 是不可变的：一旦创建，其所有字段均不可更改。
- 任何看似"修改" `SpanContext` 的操作（如修改 `TraceState`）MUST 返回包含新值的全新 `SpanContext` 实例。
- `GetContext` 方法返回的 `SpanContext` 在 `Span` 结束后仍然有效，且值不变。

---

## SpanKind 枚举值与语义

`SpanKind` 描述该 `Span` 在请求/响应链路或消息传递系统中扮演的角色，有助于后端系统推断拓扑关系。

| 枚举值 | 方向 | 通信模式 | 语义说明 |
|--------|------|----------|----------|
| `CLIENT` | 出向 | 请求/响应 | 表示对远程服务的同步调用（如 HTTP 请求、RPC 调用）。通常与对端的 `SERVER` Span 配对。 |
| `SERVER` | 入向 | 请求/响应 | 表示处理来自远程客户端的同步请求（如处理 HTTP 请求、RPC 服务端）。通常与对端的 `CLIENT` Span 配对。 |
| `PRODUCER` | 出向 | 延迟执行 | 表示向消息队列或任务队列发送消息。消息的实际处理可能发生在未来某个时间。通常与对端的 `CONSUMER` Span 配对。 |
| `CONSUMER` | 入向 | 延迟执行 | 表示从消息队列或任务队列接收并处理消息。通常与对端的 `PRODUCER` Span 配对，可能在不同的时间和进程中发生。 |
| `INTERNAL` | — | — | 默认值。表示内部操作，不涉及远程调用或消息传递（如函数调用、数据库内部查询等）。 |

### 使用建议

- `SpanKind` 的默认值为 `INTERNAL`，若不确定请使用此值。
- `CLIENT` 和 `SERVER` 用于同步通信场景（调用方等待响应）。
- `PRODUCER` 和 `CONSUMER` 用于异步消息场景（消息发送和消费可能在不同时间、不同进程中发生）。
- 正确设置 `SpanKind` 有助于追踪后端（如 Jaeger、Zipkin）正确展示调用拓扑图。

---

## StatusCode 枚举

`StatusCode` 表示 `Span` 所代表操作的最终结果状态。

| 枚举值 | 优先级 | 说明 |
|--------|--------|------|
| `Unset` | 最低（0） | 默认状态。操作结果未被明确设置，不代表成功或失败。 |
| `Error` | 中（1） | 操作失败。表示该 `Span` 所代表的操作遇到了错误。 |
| `Ok` | 最高（2） | 操作成功完成。该状态被视为最终状态，不可被覆盖。 |

### 全序关系

`StatusCode` 具有明确的全序关系：`Ok > Error > Unset`。

这意味着：
- 一旦状态被设为 `Ok`，后续任何尝试修改状态的操作 SHOULD 被忽略。
- 尝试将状态设为 `Unset` 的操作 SHOULD 被忽略。

### MUST/SHOULD/MAY 要求

- Instrumentation 库（Library）SHOULD 将状态保持为 `Unset`，除非操作确实遇到了错误。
- 只有应用开发者或运维人员 SHOULD 将状态设为 `Ok`（用于明确标记操作成功）。
- `Error` 状态的 `description` SHOULD 有文档说明，且其内容 SHOULD 是可预测的固定字符串（不应是动态消息）。
- 对 `Ok` 或 `Unset` 状态设置 `description` 时，`description` MUST 被忽略。

---

## Link 结构

`Link` 用于表示当前 `Span` 与其他 `Span` 之间的因果或关联关系，支持在不同 Trace 之间建立跨 Trace 的链接。

### 字段

| 字段 | 是否必需 | 说明 |
|------|----------|------|
| `SpanContext` | 是 | 目标 `Span` 的上下文（包含 `TraceId`、`SpanId`、`TraceFlags` 等）。 |
| `attributes` | 否 | 与该链接关联的零个或多个属性，用于描述链接的上下文信息。 |

### 语义说明

`Link` 适用于以下场景：

1. **批处理操作**：一个 `Span` 处理了多个消息，每个消息来自不同的 `Trace`，可通过 `Link` 引用各消息的原始 `Span`。
2. **延迟消费**：消费者 `Span` 需要同时引用 `Producer` `Span` 和触发消费的外部事件 `Span`。
3. **跨 Trace 依赖**：当操作依赖于来自不同 `Trace` 的结果时，使用 `Link` 而非父子关系建立关联。

### MUST/SHOULD/MAY 要求

- 实现 SHOULD 保留 `Link` 的顺序（按添加顺序）。
- 在创建 `Span` 时传入 `Links`（通过 `StartSpan` 参数）是**首选方式**，因为此时采样器可见。
- 通过 `AddLink` 方法（`Span` 创建后）添加的链接对**头部采样器不可见**，因为采样决策已在 `Span` 创建时做出。
- `Link` 中的 `attributes` 与 `AddEvent` 中的属性类型规则相同。

---

## 并发要求

OpenTelemetry Tracing API 的所有接口均 MUST 满足以下并发安全要求：

### TracerProvider

- `TracerProvider` 的所有方法（包括 `Get a Tracer`）MUST 对并发调用安全，无需外部同步。

### Tracer

- `Tracer` 的所有方法（包括 `CreateSpan`、`Enabled`）MUST 对并发调用安全。

### Span

- `Span` 的所有方法（包括 `SetAttribute`、`AddEvent`、`AddLink`、`SetStatus`、`UpdateName`、`End` 等）MUST 对并发调用安全。
- 具体而言：
  - Events（事件）是不可变的，MUST 对并发访问安全。
  - Links（链接）SHOULD 对并发访问安全。

### 实现指导

- SDK 实现 MUST 使用适当的线程安全机制（如锁、原子操作）来保证并发安全。
- no-op 实现通过其空操作的性质自然满足并发安全要求（无状态或无副作用）。

---

## No-op 实现规则

当应用程序未安装 OpenTelemetry SDK 时，Tracing API MUST 提供 no-op（空操作）实现，以确保：
1. 应用程序代码无需修改即可在有/无 SDK 的情况下运行。
2. 上下文传播（Context Propagation）在无 SDK 时仍然正常工作。

### TracerProvider no-op 行为

- no-op `TracerProvider` MUST 返回一个合法的 no-op `Tracer` 实例。
- MUST NOT 返回 null，MUST NOT 抛出异常。

### Tracer no-op 行为

- no-op `Tracer` 的 `CreateSpan` MUST 返回一个合法的 non-recording `Span` 对象。
- MUST NOT 返回 null，MUST NOT 抛出异常。

### Span no-op 行为

no-op `Span`（non-recording span）的行为规则：

| 方法 | no-op 行为 |
|------|-----------|
| `GetContext` | MUST 返回合法的 `SpanContext`。若存在父 `Span`，MUST 返回父 `Span` 的 `SpanContext`；若无父 `Span`，MUST 返回全零 ID、未采样标志的无效 `SpanContext`。 |
| `IsRecording` | MUST 返回 `false`。 |
| `SetAttribute` | MUST 为 no-op，不存储任何数据。 |
| `AddEvent` | MUST 为 no-op，不存储任何数据。 |
| `AddLink` | MUST 为 no-op，不存储任何数据。 |
| `SetStatus` | MUST 为 no-op，不存储任何数据。 |
| `UpdateName` | MUST 为 no-op，不存储任何数据。 |
| `End` | MUST 为 no-op，不执行任何导出操作。 |
| `RecordException` | MUST 为 no-op，不存储任何数据。 |

### 上下文传播规则（无 SDK 时）

- API MUST 从父 `Context` 中提取 `SpanContext`，并将其作为 non-recording `Span` 的上下文返回。
  即：`Span.GetContext()` 返回的 `SpanContext` 与父 `Context` 中的 `SpanContext` 相同。
- 这确保了即使在无 SDK 的情况下，已传播的 `TraceId`、`SpanId`、`TraceState` 等信息仍能继续在系统中流动。
- 若当前 `Context` 中没有父 `Span`，则返回一个空的 non-recording `Span`（`TraceId` 和 `SpanId` 全为零，`TraceFlags` 为未采样）。

---

## MUST/SHOULD/MAY 要求汇总

本节汇总规范中所有重要的合规性要求，按组件分类。

### TracerProvider

| 要求级别 | 要求描述 |
|----------|----------|
| MUST | 提供 `Get a Tracer` 操作。 |
| MUST | 当 `name` 参数无效时，返回可工作的 `Tracer`（name 为空字符串），并记录警告。 |
| MUST NOT | 在任何情况下返回 null 或抛出异常。 |
| MUST | 所有方法对并发调用安全。 |
| SHOULD | 使用相同参数多次调用时返回同一 `Tracer` 实例（或等价实例）。 |

### Tracer

| 要求级别 | 要求描述 |
|----------|----------|
| MUST | 提供 `CreateSpan` 操作。 |
| SHOULD | 提供 `Enabled` 操作。 |
| MUST | 所有方法对并发调用安全。 |
| MUST | `CreateSpan` 返回合法 `Span` 对象（non-recording 时也不返回 null）。 |

### Span 创建

| 要求级别 | 要求描述 |
|----------|----------|
| MUST | 根 `Span` 生成新的全局唯一 `TraceId`。 |
| MUST | 子 `Span` 继承父 `Span` 的 `TraceId` 和 `TraceState`。 |
| MUST | 每个被创建的 `Span` 最终必须被结束（调用 `End`）。 |
| SHOULD | 优先在创建时传入属性，而非之后调用 `SetAttribute`。 |
| SHOULD | 优先在创建时传入 `Links`，而非之后调用 `AddLink`。 |
| SHOULD NOT | 在实时操作中显式设置开始时间戳（应使用默认当前时间）。 |

### Span 方法

| 要求级别 | 方法 | 要求描述 |
|----------|------|----------|
| MUST | `GetContext` | 提供此方法；`Span` 结束后仍可调用。 |
| MUST | `IsRecording` | 提供此方法；`Span` 结束后 MUST 返回 `false`。 |
| MUST | `SetAttribute` | 提供此方法；相同 key 覆盖旧值。 |
| MUST | `AddEvent` | 提供此方法；保留事件顺序。 |
| MUST | `AddLink` | 提供此方法。 |
| MUST | `SetStatus` | 提供此方法；`Ok`/`Unset` 时 MUST 忽略 `description`。 |
| MUST | `UpdateName` | 提供此方法。 |
| MUST | `End` | 提供此方法；MUST 为非阻塞；MUST NOT 影响子 `Span` 或修改 `Context`。 |
| SHOULD | `RecordException` | 提供此方法。 |
| MUST | 所有方法 | 对 `Span` 结束后的调用 MUST 为 no-op（`End` 除外）。 |

### SpanContext

| 要求级别 | 要求描述 |
|----------|----------|
| MUST | `SpanContext` 为不可变对象。 |
| MUST | `TraceState` 的所有修改操作返回新实例。 |
| MUST | 拒绝无效的 `TraceState` 输入。 |
| MUST | `IsRemote` 对本地子 `Span` 为 `false`，对从 Propagator 提取的上下文为 `true`。 |

### StatusCode

| 要求级别 | 要求描述 |
|----------|----------|
| SHOULD | `Ok` 状态一旦设置，后续修改 SHOULD 被忽略（视为最终状态）。 |
| SHOULD | Instrumentation 库 SHOULD 保持状态为 `Unset`，除非操作遇到错误。 |
| SHOULD | 只有应用开发者/运维人员 SHOULD 将状态设为 `Ok`。 |

---

## 快速参考

### 接口继承关系图

```
TracerProvider
    └── Get a Tracer(name, version?, schema_url?, attributes?) → Tracer

Tracer
    ├── CreateSpan(name, context?, kind?, attributes?, links?, start_timestamp?) → Span
    └── Enabled() → bool

Span
    ├── GetContext() → SpanContext
    ├── IsRecording() → bool
    ├── SetAttribute(key, value)
    ├── AddEvent(name, attributes?, timestamp?)
    ├── AddLink(SpanContext, attributes?)
    ├── SetStatus(StatusCode, description?)
    ├── UpdateName(name)
    ├── End(timestamp?)
    └── RecordException(exception, attributes?, timestamp?)

SpanContext [不可变]
    ├── TraceId: [16]byte
    ├── SpanId: [8]byte
    ├── TraceFlags: byte (Sampled bit, Random bit)
    ├── TraceState: W3C key-value list
    └── IsRemote: bool
```

### SpanKind 选择指南

```
同步 RPC/HTTP 调用方  → CLIENT
同步 RPC/HTTP 服务方  → SERVER
异步消息生产者        → PRODUCER
异步消息消费者        → CONSUMER
内部操作（默认）      → INTERNAL
```

### StatusCode 设置指南

```
操作成功（应用/运维明确标记）  → Ok    （最终状态，不可覆盖）
操作失败                       → Error （可附加 description）
未明确结果（Instrumentation库） → Unset （默认值，无需主动设置）
```





