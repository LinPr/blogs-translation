# Trace Exporters 规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/sdk_exporters/

本文档定义了 OpenTelemetry Trace SDK Exporters 的规范要求。

---

## 标准输出 Span Exporter

> 原文: https://opentelemetry.io/docs/specs/otel/trace/sdk_exporters/stdout/

**状态**: Stable（稳定）

这是一个将 spans 输出到 stdout/console 的 Span Exporter。输出格式未指定，依赖于具体实现。

### 关键要求

#### 输出格式

- **格式规范**: 输出格式未指定，可能在不同实现之间有所差异。
- **文档警告要求**: 文档 SHOULD 警告用户"不建议在生产环境中使用。输出格式未标准化，可能随时更改。"

#### 命名约定

SDK 作者 MAY 为其语言选择惯用的名称，示例包括：
- `ConsoleExporter`
- `StdoutExporter`
- `StreamExporter`
- `LoggingExporter`

#### 默认配置

当支持自动配置时（例如通过 `OTEL_TRACES_EXPORTER` 环境变量），stdout exporter SHOULD 默认与 **simple processor**（简单处理器）配对使用。

### 预期用途

**仅用于调试和学习**。对于需要标准化 stdout 格式的生产环境场景，建议使用 File Exporter 作为替代方案——但用户应在采用前验证其稳定性状态。

### 需求级别总结

| 关键词 | 适用于 |
|---------|-----------|
| SHOULD  | 警告用户格式非标准化；与 simple processor 配对 |
| MAY     | 根据语言选择惯用的 exporter 名称 |

---

## OpenTelemetry 到 Zipkin 转换规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/sdk_exporters/zipkin/

**状态**: Deprecated（已弃用）

Zipkin exporter 支持将于 2026 年 12 月从 OTel 规范中移除。现有的稳定 exporters MUST 在弃用后至少继续支持一年。

---

### 核心字段映射

| OTel 字段 | Zipkin 字段 | 说明 |
|---|---|---|
| Span.TraceId | trace_id | |
| Span.ParentId | parent_id | |
| Span.SpanId | id | |
| Span.Name | name | |
| Span.Kind | kind | 参见 SpanKind 映射表 |
| Span.StartTime | timestamp | 微秒为单位 |
| Span.EndTime | duration | 从 start/end 时间差派生 |
| Span.Attributes | tags | 所有 attributes 转换为 tags |
| Span.Events | annotations | 与 attributes 一起序列化 |
| Span.Status | tags | 参见状态规则 |
| Span.Dropped*Count | tags | 按照非 OTLP 映射文档 |

**待定字段**: TraceState, Links, Resource attributes, `local_endpoint`, `debug`, `shared`

---

### SpanKind 映射

| OTel | Zipkin |
|---|---|
| CLIENT | CLIENT |
| SERVER | SERVER |
| CONSUMER | CONSUMER |
| PRODUCER | PRODUCER |
| INTERNAL | `null` — MUST 省略此字段 |

---

### Service Name（服务名称）

Zipkin service name MUST 来自 `service.name` resource attribute，回退到 SDK 默认 resource。

`service.namespace` attribute MUST NEVER 用作 service name——它应该放入 tags 中。

---

### Remote Endpoint（远程端点）（OTLP → Zipkin）

对于 CLIENT 或 PRODUCER spans，SHOULD 设置 `remoteEndpoint`。Attribute 选择遵循以下优先级：

1. `peer.service`
2. `server.address`
3. `net.peer.name`（遗留）
4. `network.peer.address` + `network.peer.port`
5. `server.socket.domain`（遗留）
6. `server.socket.address` + `server.socket.port`（遗留）
7. `net.sock.peer.name`（遗留）
8. `net.sock.peer.addr` + `net.sock.peer.port`（遗留）
9. `peer.hostname`（OpenTracing）
10. `peer.address`（OpenTracing）
11. `db.name`

`network.peer.address` MAY 单独使用，但当 `network.peer.port` 可用时 SHOULD 配对使用。

**Zipkin → OTLP**: 从 `remoteEndpoint` 设置 `peer.service` tag，除非已明确定义 `peer.service` tag。

---

### Attributes（属性）

所有 span attributes 都转换为 Zipkin tags。类型转换规则：

- **基本类型** → 使用 en-US locale 转换为字符串
- **布尔值** → `"true"` / `"false"`（小写）
- **数组** → JSON 列表格式

---

### Status（状态）

仅当状态不是 `UNSET` 时才写入 tags。

| Status | Tag Key | Tag Value |
|---|---|---|
| OK 或 ERROR code | `otel.status_code` | `"OK"` 或 `"ERROR"` |
| ERROR description | `error` | 描述字符串，如果没有则为空字符串 |

`error` tag MUST NEVER 出现在 OK 或 UNSET 状态中。任何布尔形式如 `{"error": false}` "SHOULD be removed"（应该被移除）。Zipkin 将任何带有 `error` tag 的 span 视为失败。

---

### Events（事件）

Events 映射到 annotations。事件上的任何 attributes 都以 JSON 结构折叠到 annotation name 中：

```
"my-event-name": { "key1" : "value1", "key2": "value2" }
```

---

### 时间单位

所有时间值——`timestamp`、`duration`、`annotation.timestamp`——MUST 使用整数微秒。1234 ns 的 duration 转换为 1 µs。

---

### Payload 优化

OTel span 中为空或不存在的字段 SHOULD 从 Zipkin payload 中完全省略（例如，如果没有 events 则不包含 `annotations` 字段）。

---

### Legacy v1 格式

Zipkin v1（Thrift/JSON，2017 年之前）使用 "Binary Annotation" 术语，并在每个 attribute 中重复 endpoint 数据。参考转换器是 openzipkin/zipkin 仓库中的 `V1SpanConverter.java`。Timestamp 和 duration 是后期添加到 v1 的，当缺失时可以从 annotations 启发式派生。

---

## 需求级别术语

本规范使用 RFC 2119 定义的关键词：

- **MUST** / **MUST NOT**: 绝对要求
- **SHOULD** / **SHOULD NOT**: 强烈建议但在特定情况下可以忽略
- **MAY**: 可选项