# Signals 概览

> 原文: https://opentelemetry.io/docs/concepts/signals/

OpenTelemetry 信号（Signals）是描述操作系统及其应用程序底层活动的系统输出。它们大致分为两类：某一时间点的测量值（如内存使用量）以及需要跨服务追踪的分布式事件。

## 当前支持的信号

| 信号 | 说明 |
|---|---|
| **Traces（追踪）** | 请求在应用中经过的完整路径 |
| **Metrics（指标）** | 运行时捕获的度量值 |
| **Logs（日志）** | 事件的记录 |
| **Baggage（行李）** | 在信号之间传递的上下文信息 |

## 开发中或提案阶段的信号

| 信号 | 说明 |
|---|---|
| **Events（事件）** | 日志的一种特化子类型 |
| **Profiles（性能分析）** | 在代码层面记录的资源使用情况 |

核心思想：不同的信号让你从不同角度观察同一个系统，从而对其行为有更完整的了解。

---

# Traces（追踪）

> 原文: https://opentelemetry.io/docs/concepts/signals/traces/

追踪（Traces）表示一个请求在应用中经过的完整路径——从简单的单体服务到复杂的服务网格都适用。追踪由多个 **Span（跨度）** 构成。

如文档所述，追踪本质上是"带有上下文、关联关系和层级结构的结构化日志集合"。

## Span（跨度）

Span 是工作的基本单元。每个 Span 包含以下信息：

| 字段 | 说明 |
|---|---|
| Name | Span 名称 |
| Parent Span ID | 父 Span 的 ID（根 Span 无此字段） |
| Start/End Timestamps | 开始和结束时间戳 |
| Span Context | 包含 Trace ID、Span ID、Trace Flags、Trace State |
| Attributes | 键值对形式的元数据 |
| Events | 时间点注解 |
| Links | 跨不同追踪的因果关联 |
| Status | Span 的状态 |

所有 Span 共享同一个 `trace_id`，并通过 `parent_id` 相互关联。没有 `parent_id` 的 Span 即为根 Span（root span）。

### Span Context（跨度上下文）

Span Context 是随 Span 传播的不可变对象，包含：

- **Trace ID**：追踪的唯一标识
- **Span ID**：当前 Span 的唯一标识
- **Trace Flags**：W3C 追踪标志
- **Trace State**：供应商特定的追踪状态信息

### Attributes（属性）

Attributes 是键值对形式的元数据，附加在 Span 上：

- **键**：必须为非空字符串
- **值**：可以是 string、bool、float、int 或对应类型的数组

建议尽可能使用[语义属性（Semantic Attributes）](https://opentelemetry.io/docs/specs/semconv/general/trace/)中定义的标准命名约定，以保持跨系统的元数据一致性。

最佳实践：在 Span 创建时添加属性，以便 SDK 采样器能够使用这些属性做决策。

### Events（事件）

Events 是 Span 上的时间点注解，适用于需要记录特定时间戳的场景。如果时间戳不重要，应优先使用 Attributes 而非 Events。

### Links（链接）

Links 用于关联不同追踪中因果相关的 Span，尤其适合异步工作流场景（例如，消息队列中的生产者和消费者分属不同追踪）。

### Span Status（跨度状态）

| 状态 | 说明 |
|---|---|
| `Unset` | 默认状态，表示操作正常完成（无错误） |
| `Error` | 操作发生错误 |
| `Ok` | 开发者显式标记的成功状态 |

注意：`Unset` 和 `Ok` 都表示非错误状态，但 `Ok` 是开发者的显式声明。在大多数情况下，不需要将 Span 显式标记为 `Ok`——`Unset` 已经隐含了操作正常完成的含义。

## Span Kind（跨度类型）

| 类型 | 说明 |
|---|---|
| `Client` | 同步出站调用（如 HTTP 请求、数据库查询） |
| `Server` | 同步入站调用 |
| `Internal` | 保持在单个进程边界内的操作 |
| `Producer` | 创建异步任务（如向消息队列投递消息） |
| `Consumer` | 处理由 Producer 创建的异步任务 |

## 核心组件

### TracerProvider（追踪器提供者）

TracerProvider 是 Tracer 的工厂，通常初始化一次，生命周期与应用程序一致。它同时负责初始化 Resource（资源）和 Exporter（导出器）。

### Tracer（追踪器）

Tracer 用于为给定操作创建 Span，从 TracerProvider 获取。

### Trace Exporters（追踪导出器）

Trace Exporters 负责将追踪数据发送到目标，支持以下输出：
- 标准输出（stdout）
- OpenTelemetry Collector
- 任意追踪后端

### Context Propagation（上下文传播）

Context Propagation 是一种机制，允许来自不同服务、虚拟机或数据中心的 Span 被关联成一条完整的端到端追踪。它是分布式追踪的核心基础。

---

# Metrics（指标）

> 原文: https://opentelemetry.io/docs/concepts/signals/metrics/

指标（Metric）是对服务的运行时测量。每次捕获被称为一个**指标事件（metric event）**，包含测量值、时间戳以及相关元数据。

与追踪不同，指标天然具有统计/聚合特性。

## 核心组件

### MeterProvider（计量器提供者）

MeterProvider 是 Meter 的工厂，通常初始化一次，生命周期与应用程序一致，负责 Resource 和 Exporter 的设置。

### Meter（计量器）

Meter 从 MeterProvider 获取，用于创建各种度量仪器（instruments）。

### Metric Exporter（指标导出器）

Metric Exporter 负责将指标数据发送到消费方（stdout、OTel Collector 或后端系统）。

## Instrument Kinds（仪器类型）

| 类型 | 行为 |
|---|---|
| `Counter` | 单调递增计数器 |
| `Async Counter` | 同上，但采用轮询方式（每次导出时采样一次） |
| `UpDownCounter` | 可增可减（如队列深度） |
| `Async UpDownCounter` | 同上，采用轮询方式 |
| `Gauge` | 当前读取时的值（同步） |
| `Async Gauge` | 同上，采用轮询方式 |
| `Histogram` | 客户端聚合，用于分布统计（如延迟） |

## Aggregation（聚合）

聚合在一个时间窗口内将多个测量值合并为统计信息。每种仪器类型都有默认的聚合方式，可通过 Views 进行覆盖。

## Views（视图）

Views 允许 SDK 用户：
- 过滤仪器
- 替换聚合策略
- 选择要上报的属性

## Cardinality Limits（基数限制）

**基数（Cardinality）** = 每个指标流中唯一属性组合的数量。SDK 为内存中的每个属性组合维护一个聚合状态，因此高基数属性（如用户 ID、原始 URL 路径）可能导致内存无限增长。

**默认限制：2000 个属性组合**（可通过 View 覆盖）。

### 超出限制时的行为

当超出基数限制时，溢出的测量值会折叠到一个标记了 `otel.metric.overflow=true` 的单一数据点中。

关键特性：
- **不丢失测量值**：数值被保留，只是属性标签被丢弃
- **内存有界**：内存占用保持可控
- **溢出可观测**：所有 SDK 均使用统一的溢出标记，便于监控

**重要注意事项**：溢出会丢弃**整个**属性组合。一个低基数属性（如 `success=true/false`）若与高基数属性配对，也会被一并丢弃，可能导致基于该属性的查询或告警静默失效。

**限制不覆盖的范围**：Resource 属性（如 `service.name` 等）和 instrumentation scope 属性不受基数限制——它们出现在每个数据点上，包括溢出数据点。

## Temporality（时间性）

| 模式 | 说明 |
|---|---|
| **Delta（增量）** | 每个采集周期结束后状态重置；限制仅在单个周期内生效 |
| **Cumulative（累积）** | 状态跨周期持久保存；一旦达到限制，新属性组合将持续溢出，直到重启 |

## 语言支持状态

| 语言 | 状态 |
|---|---|
| C++, C#/.NET, Go, Java, JavaScript, PHP, Python | Stable（稳定） |
| Rust | Beta（测试版） |
| Erlang/Elixir, Ruby, Swift | Development（开发中） |

---

# Logs（日志）

> 原文: https://opentelemetry.io/docs/concepts/signals/logs/

日志（Log）是带有时间戳的文本记录——可以是结构化或非结构化的——并可携带可选的元数据。日志是最古老、支持最广泛的遥测信号，几乎在所有语言和框架中都有原生支持。

## OpenTelemetry 如何处理日志

OpenTelemetry 被设计为与已有的日志系统协同工作，而不是取代它们。它的作用是：

- 将日志与追踪和 Span 关联
- 添加上下文属性
- 将来自不同来源的日志规范化为统一表示

当你添加自动插桩（autoinstrumentation）或激活 SDK 时，OTel 会自动在日志体中附加当前活跃的 Trace ID 和 Span ID。

## 日志类型

### 结构化日志（Structured）

拥有稳定的 schema，字段有类型和名称。JSON、protobuf 或 CLF 格式都可以是结构化的——前提是 schema 一致。

适合生产环境，易于验证、解析和大规模分析。

**重要说明**："编码为 JSON 的日志不等于结构化日志"——关键在于稳定一致的 schema，而不是编码格式。

### 非结构化日志（Unstructured）

无固定格式，适合人类阅读，但难以大规模解析。时间戳和字段通常需要自定义正则表达式或解析器。

### 半结构化日志（Semistructured）

包含机器可读的键值对或分隔字段，但跨不同发送方没有保证稳定的 schema（如 `key=value` 风格或可变的 JSON blob）。比非结构化日志易处理，但可能需要规范化。

## Collector 工具支持

OTel Collector 提供：
- 能够解析已知来源日志的 Receiver
- `filelogreceiver`：用于读取任意文件，支持正则/格式解析
- `transformprocessor`：用于操作嵌套/扁平结构
- 支持非 OTel 输出格式的 Exporter

将 Collector 作为通用日志代理部署，通常是 OTel 采用的第一步。

## 核心组件

| 组件 | 作用 |
|---|---|
| Logger Provider | Logger 的工厂；初始化一次，生命周期与应用绑定 |
| Logger | 创建日志记录；从 Logger Provider 获取 |
| Log Record Exporter | 将日志记录发送到 stdout、Collector 或后端 |
| Log Appender / Bridge | 连接现有 Logger 与 OTel Exporter 的库级组件 |

## Log Record 字段

每条日志记录包含以下命名顶级字段，以及任意的 Resource/Attribute 字段：

| 字段 | 用途 |
|---|---|
| `Timestamp` | 事件发生的时间 |
| `ObservedTimestamp` | 系统观察到事件的时间 |
| `TraceId` | 与分布式追踪关联的 Trace ID |
| `SpanId` | 与分布式追踪关联的 Span ID |
| `TraceFlags` | W3C 追踪标志 |
| `SeverityText` | 日志级别文本（如 `INFO`、`ERROR`） |
| `SeverityNumber` | 日志级别数值 |
| `Body` | 日志消息内容 |
| `Resource` | 来源描述 |
| `InstrumentationScope` | 发出日志的 instrumentation scope |
| `Attributes` | 任意附加元数据 |
| `EventName` | 标识事件的类/类型 |

## 语言支持状态

| 语言 | 状态 |
|---|---|
| C++, C#/.NET, Java, PHP | Stable（稳定） |
| Go, Rust | Beta（测试版） |
| Erlang/Elixir, JavaScript, Python, Ruby, Swift | Development（开发中） |

## 应用开发者指引

应用开发者**不应直接调用 Logs Bridge API**——该 API 面向日志库作者。

正确做法：使用你偏好的日志库，并为其配置一个将日志输出到 `OpenTelemetry LogRecordExporter` 的 Log Appender。OTel 各语言 SDK 均开箱即用地提供了这一功能。

---

# Baggage（行李/上下文传播数据）

> 原文: https://opentelemetry.io/docs/concepts/signals/baggage/

Baggage 是一个键值存储，与上下文一起在 OpenTelemetry 中传播，实现跨服务和跨进程的数据传递。它允许你将任意信息附加到下游服务的追踪、指标和日志中。

## 主要使用场景

Baggage 适用于携带那些**只在请求生命周期早期可用**的数据——如用户 ID、账户 ID、产品 ID 或来源 IP——以便在调用链更深处也能访问这些数据。

这样可以进行更丰富的分析，例如将慢速数据库调用与特定用户关联起来。

## 工作原理

Baggage 随上下文传播一同传递。Instrumentation 会自动处理传播，无需手动在每个服务边界传递值。

## 安全注意事项

- Baggage 在 HTTP 头中传递，因此对任何检查网络流量的人都是**可见的**
- 自动 instrumentation 会将 Baggage 包含在"大多数服务的网络请求"中，这意味着**第三方 API 也可能收到 Baggage**
- **不存在内置的完整性验证机制**，因此应以适当的怀疑态度对待接收到的 Baggage

## Baggage 与 Attributes 的关键区别

**Baggage 不等于 Attributes。**

Baggage 是一个独立的存储。它**不会自动出现**在 Span 属性、指标或日志中。你必须显式地读取 Baggage 值，然后将其写入目标信号。

部分语言提供了 **Baggage Span Processors**，可以自动将 Baggage 写入 Span 属性。

## 规范参考

完整技术细节参见 [Baggage 规范](https://opentelemetry.io/docs/specs/otel/overview/#baggage-signal)。
