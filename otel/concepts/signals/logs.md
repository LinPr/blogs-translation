# Logs（日志）

> 原文: https://opentelemetry.io/docs/concepts/signals/logs/

日志（Log）是一条带时间戳的文本记录，可以是结构化的（推荐）或非结构化的，并附带可选的元数据。在所有遥测信号中，日志拥有最丰富的历史积累。

---

## OpenTelemetry 日志简介

OpenTelemetry 提供了日志 API 和 SDK，同时也为现有日志框架提供桥接支持。通过日志提供者（Logging Provider）发送的任何内容都属于日志；事件（Event）是日志的一种特殊子类型——所有事件都是日志，但并非所有日志都是事件。

OTel Collector 通过接收器（receivers，包括 `filelogreceiver`）、处理器（如 `transformprocessor`）以及各类导出器来支持日志处理。对于应用程序而言，自动插桩（autoinstrumentation）会自动将日志与活跃的追踪（traces）和跨度（spans）关联起来。

---

## 日志格式类型

### 结构化日志（Structured Logs）

结构化日志拥有稳定的模式（schema），具有一致的字段名称、类型和语义。**使日志成为结构化日志的是稳定模式的存在，而不仅仅是它是否为有效的 JSON**。结构化日志是生产环境的首选格式，便于机器解析和下游分析。

### 非结构化日志（Unstructured Logs）

非结构化日志是自由格式的文本，便于人类阅读，常见于开发环境。但在大规模场景下，解析非结构化日志需要正则表达式或自定义解析器，分析成本较高。

### 半结构化日志（Semistructured Logs）

半结构化日志具有机器可读的键值对（例如 `level=ERROR service=auth ...`），但不同来源之间无法保证模式的一致性。在进行可靠的下游分析之前，需要进行规范化处理。

---

## 日志记录字段（Log Record Fields）

每条日志记录包含以下顶级字段：

| 字段名 | 说明 |
|---|---|
| `Timestamp` | 事件发生的时间 |
| `ObservedTimestamp` | 事件被观测到的时间 |
| `TraceId` | 关联的追踪 ID（W3C 标准） |
| `SpanId` | 关联的跨度 ID（W3C 标准） |
| `TraceFlags` | 追踪标志（W3C 标准） |
| `SeverityText` | 日志级别文本（如 `ERROR`、`INFO`） |
| `SeverityNumber` | 日志级别对应的数字编码 |
| `Body` | 日志消息的主体内容 |
| `Resource` | 描述日志来源的资源信息 |
| `InstrumentationScope` | 发出日志的插桩作用域 |
| `Attributes` | 任意的附加元数据 |
| `EventName` | 事件的类别/类型标识符（仅适用于事件类型日志） |

> 更多字段详情，请参阅 [日志数据模型规范（Logs Data Model）](https://opentelemetry.io/docs/specs/otel/logs/data-model/)。

---

## 核心组件

### 日志追加器 / 桥接器（Log Appender / Bridge）

日志追加器或桥接器是应用程序开发者在其日志库中配置的组件，**不由应用代码直接调用**。它专为日志库作者设计，用于将现有日志框架接入 OpenTelemetry 的日志管道。

日志桥接 API（Logs Bridge API）明确面向日志库作者，而非应用程序开发者。

### 日志提供者（Logger Provider）

日志提供者是 `Logger` 的工厂，在应用启动时初始化一次，与 Resource 和 Exporter 的设置一并完成。它是整个日志管道的入口点。

### Logger

`Logger` 负责创建日志记录（Log Records），通过日志提供者获取。

### 日志记录导出器（Log Record Exporter）

日志记录导出器负责将日志记录发送到消费端，支持以下目标：
- 标准输出（stdout）
- OpenTelemetry Collector
- 任意后端系统

---

## OTel Collector 与日志处理

OTel Collector 是采用 OpenTelemetry 进行日志处理时常见的"通用日志代理"。它提供以下能力：

- **Source-specific receivers（特定来源接收器）**：支持已知日志格式的接收器
- **`filelogreceiver`**：用于读取任意文件，支持正则表达式或格式化解析
- **`transformprocessor`**：用于解析嵌套数据、扁平化结构、字段操作等转换处理
- **Exporters（导出器）**：支持将日志导出为非 OTel 格式的输出

将 Collector 作为通用日志代理部署，是采用 OTel 的常见第一步。

---

## 自动关联追踪与日志

当 SDK 或自动插桩（autoinstrumentation）处于活动状态时，日志会自动与当前活跃的追踪（traces）和跨度（spans）进行关联。这意味着日志记录中会自动填充 `TraceId`、`SpanId` 和 `TraceFlags` 字段，从而实现日志与分布式追踪的统一视图。

---

## 事件（Events）

事件是日志的一种特殊子集。根据规范的表述：

> "所有事件都是日志，但并非所有日志都是事件。"

事件通过 `EventName` 字段进行标识，代表某种特定类别或类型的发生情况。

---

## 各语言 SDK 支持状态

| 状态 | 语言 |
|---|---|
| 稳定（Stable） | C++、C#/.NET、Java、PHP |
| Beta | Go、Rust |
| 开发中（Development） | Erlang/Elixir、JavaScript、Python、Ruby、Swift |

> 各语言的最新状态请以 [OpenTelemetry 官方文档](https://opentelemetry.io/docs/languages/) 为准。

---

## 相关规范与参考资料

- [日志数据模型规范（Logs Data Model）](https://opentelemetry.io/docs/specs/otel/logs/data-model/)
- [日志规范（Logs Specification）](https://opentelemetry.io/docs/specs/otel/logs/)
- [日志桥接 API（Logs Bridge API）](https://opentelemetry.io/docs/specs/otel/logs/bridge-api/)
- [OpenTelemetry Collector filelogreceiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/filelogreceiver)
- [OpenTelemetry Collector transformprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/transformprocessor)
