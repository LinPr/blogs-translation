# 非 OTLP 日志格式中的 Trace Context

> 原文: https://opentelemetry.io/docs/specs/otel/compatibility/logging_trace_context/

**规范状态:** Stable

---

## 概述

OTLP Log Record 数据模型在顶层字段中原生携带 trace context（`TraceId`、`SpanId`、`TraceFlags`）。但对于非 OTLP 的传统日志格式，需要一套统一的字段命名约定，以便在这些格式中嵌入 trace context 信息。

本规范定义了在非 OTLP 日志格式中记录 trace context 时所使用的标准字段名称，以及针对若干常见日志格式的具体指导。

---

## 字段定义

以下三个字段名称被标准化用于在非 OTLP 日志格式中嵌入 trace context：

| 字段名称 | 映射目标 | 编码格式 |
|---|---|---|
| `trace_id` | TraceId | 小写十六进制编码（lowercase hex-encoded） |
| `span_id` | SpanId | 小写十六进制编码（lowercase hex-encoded） |
| `trace_flags` | Trace Flags | W3C traceflags 格式 |

**重要说明：** 上述三个字段均为**可选（optional）**，实现方无需全部提供。

---

## 各格式的具体指导

### Syslog RFC5424

对于符合 [RFC5424](https://tools.ietf.org/html/rfc5424) 的 Syslog 格式，trace context 字段 SHOULD 通过 SD-ID `"opentelemetry"` 进行记录。

示例（Syslog RFC5424 结构化数据部分）：

```
[opentelemetry trace_id="102981abcd2901" span_id="abcdef1010" trace_flags="01"]
```

完整的 Syslog RFC5424 消息示例：

```
<13>1 2020-02-11T20:11:02.357442+00:00 - - - - [opentelemetry trace_id="102981abcd2901" span_id="abcdef1010" trace_flags="01"] Incoming request
```

**规范要求：**

- Trace ID、Span ID 和 Trace Flags SHOULD 通过 SD-ID `"opentelemetry"` 进行记录。
- SD-ID 名称为 `opentelemetry`（全小写）。
- `trace_id`、`span_id`、`trace_flags` 作为该 SD-ID 下的 SD-PARAM 键值对出现。

---

### 纯文本格式（Plain Text Formats）

对于纯文本日志格式（例如 LTSV — Labeled Tab-separated Values），trace context 字段 SHOULD 遵循该格式惯用的字段表示方式。

以 LTSV 格式为例，使用 `field:value` 的键值对风格，字段之间以 Tab 分隔：

```
host:192.168.0.1	trace_id:102981abcd2901	span_id:abcdef1010	trace_flags:01	...
```

**规范要求：**

- 字段 SHOULD 按照该纯文本格式惯用的 `field:value` 风格进行记录。

---

### JSON 格式

对于 JSON 日志格式，trace context 字段 SHOULD 作为 JSON 对象的顶层字段（top-level fields）进行记录。

示例：

```json
{
  "timestamp": 1581385157.14429,
  "body": "Incoming request",
  "trace_id": "102981abcd2901",
  "span_id": "abcdef1010",
  "trace_flags": "01"
}
```

**规范要求：**

- `trace_id`、`span_id`、`trace_flags` SHOULD 作为 JSON 结构中的顶层字段（top-level fields in the JSON structure）进行记录。
- 不应将这些字段嵌套在子对象中。

---

### 其他结构化格式（Other Structured Formats）

对于其他结构化日志格式，trace context 字段 SHOULD 按照该特定格式的惯例，作为日志记录的顶层结构化属性（top-level structured attributes of the log record）进行记录。

**规范要求：**

- 字段 SHOULD 作为日志记录的顶层结构化属性记录，并遵循该特定格式的惯用约定（as it is customary for the particular format）。

---

## 字段格式规范

### `trace_id`

- **类型：** 字符串
- **编码：** 十六进制编码，小写（lowercase hex-encoded）
- **映射：** 对应 OTLP Log Record 的 `TraceId` 字段
- **是否必需：** 可选（optional）

### `span_id`

- **类型：** 字符串
- **编码：** 十六进制编码，小写（lowercase hex-encoded）
- **映射：** 对应 OTLP Log Record 的 `SpanId` 字段
- **是否必需：** 可选（optional）

### `trace_flags`

- **类型：** 字符串
- **编码：** W3C traceflags 格式
- **映射：** 对应 OTLP Log Record 的 `TraceFlags` 字段
- **是否必需：** 可选（optional）
- **说明：** W3C traceflags 是一个 8 位字段，以十六进制表示，例如 `"01"` 表示 sampled 标志位已设置。

---

## 合规级别说明

本规范中使用的关键字遵循 [RFC 2119](https://www.ietf.org/rfc/rfc2119.txt) 定义的语义：

| 关键字 | 含义 |
|---|---|
| MUST | 绝对要求，实现方必须遵守 |
| MUST NOT | 绝对禁止，实现方不得违反 |
| SHOULD | 强烈建议，除非有充分理由，否则应遵守 |
| SHOULD NOT | 强烈不建议，除非有充分理由，否则应避免 |
| MAY | 可选，允许但不强制要求 |

本规范中关于各日志格式的字段记录方式均使用 SHOULD 级别要求。

---

## 与 OTLP Log Record 的关系

OTLP（OpenTelemetry Protocol）的 Log Record 数据模型原生包含以下顶层字段：

- `TraceId`：与追踪关联的 Trace ID
- `SpanId`：产生该日志时的当前 Span ID
- `TraceFlags`：W3C 追踪标志位

本规范所定义的非 OTLP 字段名称（`trace_id`、`span_id`、`trace_flags`）是对上述 OTLP 顶层字段的映射，确保在将传统日志格式数据转换为 OTLP 格式时能够正确关联 trace context。

---

## 参考资料

- [OpenTelemetry Logs Data Model](https://opentelemetry.io/docs/specs/otel/logs/data-model/)
- [W3C Trace Context 规范](https://www.w3.org/TR/trace-context/)
- [RFC5424 - The Syslog Protocol](https://tools.ietf.org/html/rfc5424)
- [RFC 2119 - 关键字规范级别定义](https://www.ietf.org/rfc/rfc2119.txt)
- [LTSV（Labeled Tab-separated Values）格式](http://ltsv.org/)
