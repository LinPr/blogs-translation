# Logs 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/logs/

## 核心理念

OpenTelemetry 对日志的处理方式与对追踪和指标的处理不同。它不是定义一个全新的 API，而是"拥抱现有的日志解决方案"，确保与已建立的日志库和基础设施的兼容性。

## 解决的核心问题

当前的日志解决方案与其他可观测性信号的集成较弱。日志缺乏与追踪和指标的标准化关联，通常只能依靠时间戳和不完整的属性进行脆弱的连接。没有统一的方式来包含来源信息或在分布式系统中传播执行上下文。

## OpenTelemetry 解决方案

该规范定义了几个核心组件：

### 日志数据模型（Log Data Model）

对 LogRecords（日志记录）的通用理解，包括需要记录、传输、存储和解释的数据。

### 日志 API（Logs API）

主要为库作者设计，用于构建将现有日志库桥接到 OTEL 数据模型的日志附加器。也可直接用于应用程序：

- 避免与特定日志库耦合的仪表化库
- 遵循语义约定发出结构化事件
- 需要直接控制日志发射的场景

### SDK 实现

启用对 LogRecords 处理和导出的配置。

## 日志关联的三个维度

日志与可观测性数据在三个维度上关联：

1. **执行时间**：记录执行发生的时刻或时间范围
2. **执行上下文**（追踪上下文）：在 LogRecords 中包含 TraceId 和 SpanId，与 span 关联
3. **来源**（资源上下文）：包含日志来源的资源信息

## 日志来源分类

规范根据可控制程度对日志来源进行分类：

### 系统日志（System Logs）

操作系统生成的日志（Syslog、Windows 事件日志），对格式没有控制权。可以在收集期间使用主机的资源上下文进行丰富。

### 基础设施日志（Infrastructure Logs）

由 Kubernetes 等组件生成。缺少追踪上下文，但可以使用节点、Pod、容器信息进行丰富。

### 第三方应用程序日志（Third-Party Application Logs）

从自由格式文本到结构化格式（JSON、RFC5424）不等。收集系统需要常见格式的解析器。可以使用资源和应用程序级属性进行丰富。

### 遗留的第一方应用程序（Legacy First-Party Applications）

可以修改的内部应用程序。关键机会："自动仪表化解决方案"可以修改日志库，在不手动更改代码的情况下自动输出追踪上下文。

### 新的第一方应用程序（New First-Party Applications）

两个推荐选项：
1. 使用带有 OTEL 日志附加器的现有日志库
2. 直接使用 Logs API 进行结构化日志和事件记录

## 收集方法

### 通过文件或标准输出

应用程序写入文件/stdout，然后收集代理读取、跟踪和解析日志。支持日志轮转和各种格式（CSV、JSON、LTSV 等）。Collector 的 filelog 接收器或 FluentBit 等代理处理此操作。

**优点**：应用程序更改最少  
**缺点**：复杂的解析，潜在的可靠性问题

### 直接发送到 Collector

应用程序通过网络协议（OTLP）发送日志。需要对日志库进行扩展。

**优点**：定义良好的结构化格式，消除文件复杂性，直接交付到后端  
**缺点**：失去本地文件的简单性，需要完全采用 OTEL

## OpenTelemetry Collector 能力

Collector 提供：

- 基于日志数据模型的日志数据管道
- 文件读取，支持跟踪、轮转处理、检查点
- 常见文本格式的解析，支持自定义选项
- 通过网络协议接收（Syslog 等）
- 通过常见协议或供应商特定格式导出

## 自动仪表化

对于流行的日志库，自动仪表化可以：

- 读取传入的追踪上下文
- 配置库以包含来自请求上下文的追踪 ID 和 span ID
- 可选地通过 OTLP 直接发送日志

## 统一收集模型

统一收集模型通过 OTel Collector 路由日志、追踪和指标，实现统一丰富。例如，Kubernetes pod 的属性可以通过 `k8sattributesprocessor` 自动添加到所有三个信号，确保精确关联。

---

# 日志数据模型

> 原文: https://opentelemetry.io/docs/specs/otel/logs/data-model/

## 目的

为来自任何来源（应用程序日志、机器事件、系统日志）的日志记录提供通用数据模型。实现现有格式与此模型之间的明确映射，并可以反向映射。

## 设计目标

- **无损往返**：将格式 A → 此模型 → 格式 B 的转换应该不比直接 A→B 转换差
- **高效序列化**（CPU 和空间，例如 Protocol Buffers）
- **涵盖三种日志来源类型**：
  - 系统格式（如 Syslog）— 无法控制格式
  - 第三方应用程序（如 Apache）— 控制有限
  - 第一方应用程序 — 完全控制

## 字段类型

两类字段：

1. **命名的顶级字段** — 固定类型，始终或经常存在，跨格式语义相同
2. **属性集合** — 使用 `AnyValue` 的灵活键/值对，用于不太频繁或自定义数据

## 日志记录字段

| 字段 | 类型 | 说明 |
|---|---|---|
| Timestamp | uint64 ns（自 UNIX 纪元） | 事件在源处发生的时间；可选 |
| ObservedTimestamp | uint64 ns（自 UNIX 纪元） | OTel 观察到事件的时间；应该设置 |
| TraceId | 字节序列 | W3C Trace Context 追踪 ID；可选 |
| SpanId | 字节序列 | 如果存在，TraceId 也应该存在；可选 |
| TraceFlags | 字节 | W3C SAMPLED 标志；可选 |
| SeverityText | 字符串 | 原始日志级别字符串；可选 |
| SeverityNumber | 整数 | 规范化的严重性 1–24；可选 |
| Body | AnyValue | 人类可读或结构化的日志正文；可选 |
| Resource | Resource | 描述日志源实体；可选 |
| InstrumentationScope | Instrumentation Scope | 发出日志的作用域；可选 |
| Attributes | Attribute Collection | 每次出现的上下文数据；可选 |
| EventName | 字符串 | 标识事件类/类型；非空值使其成为事件 |

## 时间戳处理

当目标格式仅支持一个时间戳时：如果存在则使用 `Timestamp`，否则回退到 `ObservedTimestamp`。

## 严重性等级范围

| 范围 | 名称 | 含义 |
|---|---|---|
| 1–4 | TRACE | 细粒度调试；通常默认禁用 |
| 5–8 | DEBUG | 调试事件 |
| 9–12 | INFO | 信息性的；表示发生了某事 |
| 13–16 | WARN | 警告；不是错误但值得注意 |
| 17–20 | ERROR | "出了问题" |
| 21–24 | FATAL | 应用程序或系统崩溃 |

- `SeverityNumber=0` 可以表示未指定的严重性
- 值 ≥ 17 表示错误情况

### 短名称（用于 UI 显示）

每个整数 1–24 映射到短名称：`TRACE`、`TRACE2`…`TRACE4`、`DEBUG`…`DEBUG4`、`INFO`…`INFO4`、`WARN`…`WARN4`、`ERROR`…`ERROR4`、`FATAL`…`FATAL4`。

推荐显示格式：短名称后跟括号中的 SeverityText — 例如 **INFO (Informational)**。

### 映射指南

- **源格式在一个范围内有多个严重性**：按严重性重要性分配升序数字（例如 Error→17，Critical→18）
- **每个范围单一匹配**：使用该范围内的最低数字（例如 "Informational"→9）
- **反向映射**：在目标格式中选择相同范围内最接近的值
- **严重性之间的比较**应使用 `SeverityNumber`，而不是 `SeverityText`

## Body

类型 `AnyValue` — 支持字符串、数组、映射等。"对于来自同一源的事件的每次出现，可以变化。"

## Resource

描述原始实体。对于来自同一源的所有记录都相同。应遵循 OTel 资源语义约定。

## Attributes

每次出现的数据，与静态的 `Resource` 不同。错误和异常可以包含在此处，如果包含则必须遵循 OTel 异常语义约定。

## 事件（Events）

具有非空 `EventName` 的日志记录是事件。事件是 OTel 的标准化 LogRecord 格式；所有语义约定都应该使用事件。仪表化库是主要的预期消费者。

---

# 日志 SDK

> 原文: https://opentelemetry.io/docs/specs/otel/logs/sdk/

## 概述

Logs SDK 实现 OpenTelemetry Logging API，使仪表化实际产生遥测数据。OpenTelemetry 的每个语言实现都必须提供 SDK。

## LoggerProvider

- 必须接受一个 Resource，与所有生成的 LogRecords 关联
- 必须支持创建多个独立的 LoggerProvider 实例
- Logger 应该只通过 LoggerProvider 创建
- 无效名称（null/空）必须仍然返回一个工作的 Logger 回退，保留错误名称并记录警告
- 配置（处理器、LoggerConfigurator）由提供者拥有。更新会追溯应用到已发出的 Loggers

### Shutdown（关闭）

- 只调用一次。关闭后的 Logger 请求应返回无操作 Logger
- 必须对每个注册的 LogRecordProcessor 调用 Shutdown
- "应该提供一种方式让调用者知道它是成功、失败还是超时"

### ForceFlush（强制刷新）

- 触发所有注册处理器的立即导出
- 必须对每个注册的 LogRecordProcessor 调用 ForceFlush

## LoggerConfigurator（开发中）

一个函数，根据 Logger 的 InstrumentationScope 为给定 Logger 计算 LoggerConfig。在 Logger 创建时和配置器更新时调用。必须快速返回。常见的辅助模式包括名称匹配、禁用记录器、严重性过滤和基于追踪的过滤。

## LoggerConfig（开发中）

三个参数控制 Logger 的行为：

| 参数 | 默认值 | 效果 |
|---|---|---|
| `enabled` | `true` | 如果为 false，Logger 充当无操作 |
| `minimum_severity` | `0` | 具有较低（非零）严重性的记录被丢弃 |
| `trace_based` | `false` | 如果为 true，丢弃与未采样追踪相关的记录 |

这些参数的更改必须最终可见；不需要立即可见。

## 发出日志记录

- 如果未指定，ObservedTimestamp 默认为当前时间
- 异常导致 SDK 填充标准语义约定属性；用户提供的属性优先
- 过滤顺序：首先检查最小严重性，然后检查基于追踪

## Logger.Enabled

在以下情况下返回 `false`：

- 未注册处理器
- Logger 通过 LoggerConfig 被禁用
- 提供的严重性低于 `minimum_severity`
- `trace_based` 为 true 且当前上下文未采样
- 所有处理器都实现了 Enabled 并且都返回 false

否则应该返回 `true`。

## ReadableLogRecord vs ReadWriteLogRecord

### ReadableLogRecord

对所有 LogRecord 字段以及 InstrumentationScope 和 Resource 的读访问。追踪上下文字段必须在发出时从解析的 Context 中填充。

### ReadWriteLogRecord

ReadableLogRecord 的超集；还允许修改 Timestamp、ObservedTimestamp、SeverityText、SeverityNumber、Body、Attributes（添加/修改/删除）、TraceId、SpanId、TraceFlags 和 EventName。SDK 可以提供深度克隆操作以帮助异步处理器避免竞争条件。

## 日志记录限制

属性必须遵循通用属性限制规则。提供者必须允许配置：

- `getAttributeCountLimit()`
- `getAttributeValueLengthLimit()`

当由于限制而丢弃属性时，每个 LogRecord 最多应发出一次日志消息（而不是每个丢弃的属性一次）。

## LogRecordProcessor

提供围绕 LogRecord 发出的钩子的接口。处理器按注册顺序调用。每个都是管道的一部分，以可选的导出器结束。

### 操作

**OnEmit** — 在发出线程上同步调用。不应阻塞或抛出异常。接收 ReadWriteLogRecord 和解析的 Context。修改对后续注册的处理器可见。

**Enabled**（可选）— 支持发出前过滤。不得修改其参数。在任何不确定状态下应返回 `true`。

**Shutdown** — 只调用一次；后续的 OnEmit 调用应被忽略。必须包括 ForceFlush 的效果。

**ForceFlush** — 提示挂起的导出应尽快完成；必须遵守任何指定的超时。

## 内置处理器

### 简单处理器（Simple Processor）

将每个完成的日志同步传递给配置的导出器。可配置参数：`exporter`。

### 批处理处理器（Batching Processor）

在导出之前将记录分组为批次。参数：

| 参数 | 默认值 |
|---|---|
| `maxQueueSize` | 2048 |
| `scheduledDelayMillis` | 1000 ms |
| `exportTimeoutMillis` | 30000 ms |
| `maxExportBatchSize` | 512 |

### 事件到 Span 事件桥接器（Event to Span Event Bridge）（开发中）

当满足以下条件时，将 LogRecord 桥接到 span 事件：

1. 记录具有非空 EventName
2. 它具有有效的 TraceId 和 SpanId
3. 解析的 Context 包含记录 span
4. 记录的 TraceId/SpanId 与当前 span 的匹配

映射：span 事件名称 = EventName；时间戳来自 Timestamp 或 ObservedTimestamp；所有日志属性作为 span 事件属性复制。桥接不会阻止正常的日志管道处理。无可配置参数。

## LogRecordExporter

协议特定的导出接口。必须记录其并发特性。

**Export** — 接收一批 ReadableLogRecords；不应为同一实例并发调用。不得无限期阻塞。返回 `Success` 或 `Failure`。重试逻辑是导出器的责任，而不是默认 SDK 处理器的责任。

**ForceFlush** — 与处理器级别的 ForceFlush 语义相同。

**Shutdown** — 只调用一次。关闭后的 Export 调用应返回 Failure。不应无限期阻塞。

## 并发要求（稳定）

- **LoggerProvider**：Logger 创建、ForceFlush 和 Shutdown 必须是并发安全的
- **Logger**：所有方法必须是并发安全的
- **LogRecordExporter**：ForceFlush 和 Shutdown 必须是并发安全的

## 自我可观测性（开发中）

Logs SDK 应该支持 SDK 自我可观测性，如更广泛的 OpenTelemetry 自我可观测性规范中定义的。

---

# 日志 API

> 原文: https://opentelemetry.io/docs/specs/otel/logs/api/

日志 API 主要为日志库作者设计，用于构建日志附加器，将现有日志库桥接到 OpenTelemetry 数据模型。它也可以由仪表化库或应用程序直接调用。

## 核心组件

### LoggerProvider

入口点。应该可以访问全局默认实例。其单一操作是"获取 Logger"，它接受：

- `name`（必需）— 仪表化作用域名称（例如库或模块）
- `version`、`schema_url`、`attributes` — 都是可选的

### Logger

负责发出 `LogRecord`。两个关键操作：

#### 发出日志记录（Emit a LogRecord）

将记录发送到处理管道。必须接受：Timestamp、ObservedTimestamp、Context、SeverityNumber、SeverityText、Body、Attributes、EventName（都是可选的）。还允许异常参数。

#### Enabled

一个检查 API，用于在发出之前避免昂贵的工作。接受 Context、SeverityNumber 和 EventName；返回布尔值。结果"并不总是静态的，它可以随时间变化"，因此应该在每次发出之前调用。

## 关键规则

- 可选参数必须在结构上接受，但绝不强加给调用者
- 必需参数必须在结构上强制执行
- `LoggerProvider` 和 `Logger` 方法默认情况下必须对并发使用是安全的

## 符合人体工程学的 API（开发状态）

语言可以在核心之上提供更高级别的、惯用的日志 API，面向按照事件语义发出事件记录。设计留给每种语言。

---

## 参考规范

- [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api/)
- [Logs SDK](https://opentelemetry.io/docs/specs/otel/logs/sdk/)
- [Logs Data Model](https://opentelemetry.io/docs/specs/otel/logs/data-model/)
- [Data Model Appendix](https://opentelemetry.io/docs/specs/otel/logs/data-model-appendix/)
- [Logs Exporters](https://opentelemetry.io/docs/specs/otel/logs/exporters/)
- [No-Op Implementation](https://opentelemetry.io/docs/specs/otel/logs/noop/)
- [Supplementary Guidelines](https://opentelemetry.io/docs/specs/otel/logs/supplementary-guidelines/)
- [Trace Context in non-OTLP Log Formats](https://opentelemetry.io/docs/specs/otel/logs/trace-context/)

## 相关 OTEP

- [OTEP 0091: Logs Vocabulary](https://github.com/open-telemetry/oteps/blob/main/text/logs/0091-logs-vocabulary.md)
- [OTEP 0092: Logs Vision](https://github.com/open-telemetry/oteps/blob/main/text/logs/0092-logs-vision.md)
- [OTEP 0097: Log Data Model](https://github.com/open-telemetry/oteps/blob/main/text/logs/0097-log-data-model.md)

## 日志来源分类总结

| 来源类型 | 追踪上下文 | 资源丰富 | 推荐方法 |
|---|---|---|---|
| 系统日志（syslog、Windows 事件） | 不可行 | 是，通过 resourcedetection | 收集器处理 |
| 基础设施日志（k8s 事件） | 否 | 是 | 收集器处理 |
| 第三方应用日志 | 有限 | 是 | 文件收集 + 解析 |
| 遗留第一方应用 | 通过日志附加器 | 是 | 自动仪表化 |
| 新第一方应用 | 完全 | 是 | Logs API 或附加器 |

## 新应用程序建议

对于新开发的应用程序，有两条路径：

1. **使用带有 OTel 日志附加器的现有日志库**（最简单，自动使用追踪上下文丰富）
2. **直接使用 Logs API** 进行遵循语义约定的结构化事件

两种方法都会自动添加资源上下文，实现完整的跨信号关联。
