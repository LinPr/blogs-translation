# OTLP 协议规范详细

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/otlp/

## 概述

OTLP（OpenTelemetry Protocol）是一种通用遥测数据传输协议，用于在遥测数据源、中间采集器（Collector）和后端系统之间交换数据。

**当前版本：** 1.11.0

**稳定性状态：**
- Traces（链路追踪）：Stable（稳定）
- Metrics（指标）：Stable（稳定）
- Logs（日志）：Stable（稳定）
- Profiles（性能剖析）：Development（开发中）

OTLP 通过 gRPC 和 HTTP 两种传输方式定义了编码和传输规范，使用 Protocol Buffers 模式。它是一种请求/响应协议，只有一种操作类型：`Export`（导出）。

---

## 术语定义

| 术语 | 说明 |
|------|------|
| **Client（客户端）** | 遥测数据的来源方，例如已插桩的应用程序或 Collector 的发送端 |
| **Server（服务端）** | 遥测数据的目的方，例如后端系统或 Collector 的接收端 |
| **Node（节点）** | 客户端或服务端的统称 |

注意：一个 Collector 通常同时充当客户端和服务端角色，取决于观察视角。

---

## 压缩支持

所有服务端组件 MUST 支持以下压缩算法：
- `none`（不压缩）
- `gzip`

---

## OTLP/gRPC

### 概述

客户端通过发送单向（unary）请求来导出信号数据，使用信号专用的服务请求消息：

| 信号类型 | 请求消息类型 |
|---------|------------|
| Traces | `ExportTraceServiceRequest` |
| Metrics | `ExportMetricsServiceRequest` |
| Logs | `ExportLogsServiceRequest` |
| Profiles | `ExportProfilesServiceRequest` |

### 默认端口

OTLP/gRPC 默认端口：**4317**

### Proto 服务定义

- Collector 服务定义：`opentelemetry-proto/tree/v1.11.0/opentelemetry/proto/collector`
- 所有 proto 消息定义：`opentelemetry-proto/tree/v1.11.0/opentelemetry/proto`

---

### 请求大小限制

- 服务端 MUST 在解压缩后对传入消息大小进行限制，以防止内存滥用攻击
- RECOMMENDED：使用 **64 MiB** 作为默认限制
- 如果消息大小超过限制，服务端 MUST 返回 gRPC 状态码 `RESOURCE_EXHAUSTED`，且该错误为**不可重试**错误
- 客户端 SHOULD 将传出消息大小限制在 **64 MiB** 以内
- 如果消息大小超过限制，客户端 MUST NOT 发送该消息，SHOULD 记录丢弃事件

---

### 并发请求

客户端可以采用两种请求模式：

**顺序模式（Sequential）：**
- 一次只有一个正在传输的请求
- 等待服务端响应后再发送下一个请求
- RECOMMENDED 用于低延迟的本地连接

**并发模式（Concurrent / Pipelined）：**
- 客户端 MAY 在不等待前序请求确认的情况下发送多个请求
- RECOMMENDED 用于高吞吐量场景

**最大吞吐量公式：**

```
max_concurrent_requests * max_request_size / (network_latency + server_response_time)
```

- 并发请求数 SHOULD 是可配置的
- 在关闭时，客户端 SHOULD 可选择等待所有待处理的确认，或等到超时后再退出

---

### 响应规范

响应 MUST 使用对应的 `Export<Signal>ServiceResponse` 消息。

#### 完全成功（Full Success）

- 服务端 MUST 将 `partial_success` 字段保持**未设置**状态

#### 部分成功（Partial Success）

服务端 MUST 在响应中填充 `partial_success` 字段，包含：

| 字段 | 说明 |
|------|------|
| `rejected_spans` | 拒绝的 span 数量（Traces 信号） |
| `rejected_data_points` | 拒绝的数据点数量（Metrics 信号） |
| `rejected_log_records` | 拒绝的日志记录数量（Logs 信号） |
| `rejected_profiles` | 拒绝的 profile 数量（Profiles 信号） |
| `error_message` | SHOULD 包含对拒绝原因的说明（面向开发者的描述） |

- 客户端 MUST NOT 在收到部分成功响应后重试该请求
- 服务端 MAY 将 `partial_success` 用于警告，即使数据全部被接受：此时 `rejected_*` MUST 为 `0`，`error_message` MUST 非空

#### 失败（Failure）

失败响应分两类：

**可重试（Retryable）：**
- 客户端 SHOULD 记录该错误，MAY 进行重试
- 服务端 SHOULD 使用 gRPC `Unavailable` 状态码，并可附带 `RetryInfo` 详情

**不可重试（Non-retryable）：**
- 客户端 MUST 丢弃数据
- 服务端 SHOULD 使用 gRPC `InvalidArgument` 状态码，并可附带 `BadRequest` 详情

#### 响应大小限制

- 推荐服务端响应大小限制：**4 MiB**
- 服务端 MAY 裁减部分成功响应中的可选诊断字段以满足大小限制
- 如果仍然超过限制，服务端 MUST 返回 `RESOURCE_EXHAUSTED` 错误
- 客户端 MUST 对响应大小设置 **4 MiB** 的限制；超出则视为不可重试错误

---

### gRPC 状态码重试策略

| gRPC 状态码 | 是否可重试 |
|-----------|-----------|
| `CANCELLED` | 是 |
| `UNKNOWN` | 否 |
| `INVALID_ARGUMENT` | 否 |
| `DEADLINE_EXCEEDED` | 是 |
| `NOT_FOUND` | 否 |
| `ALREADY_EXISTS` | 否 |
| `PERMISSION_DENIED` | 否 |
| `UNAUTHENTICATED` | 否 |
| `RESOURCE_EXHAUSTED` | 仅当服务端通过 `RetryInfo` 明确表示可恢复时 |
| `FAILED_PRECONDITION` | 否 |
| `ABORTED` | 是 |
| `OUT_OF_RANGE` | 是 |
| `UNIMPLEMENTED` | 否 |
| `INTERNAL` | 否 |
| `UNAVAILABLE` | 是 |
| `DATA_LOSS` | 是 |

可重试的错误 SHOULD 使用指数退避（exponential backoff）策略，除非有明确的限流指令。

---

### 限流（Throttling）

当服务端过载时：
- 服务端 SHOULD 返回 `Unavailable` 状态，并附带包含 `retry_delay` 的 `RetryInfo` 详情
- 客户端 MUST 按 `retry_delay` 限速，等待至少指定时间后再重试
- 后续重试 SHOULD 采用指数退避策略

**服务端 Go 示例 - 可重试错误（带 RetryInfo）：**

```go
st, err := status.New(codes.Unavailable, "Server is unavailable").WithDetails(
    &errdetails.RetryInfo{
        RetryDelay: &duration.Duration{Seconds: 30},
    },
)
```

**服务端 Go 示例 - 不可重试错误（带 BadRequest）：**

```go
st, err := status.New(codes.InvalidArgument, "Invalid Argument").WithDetails(
    &errdetails.BadRequest{},
)
```

---

## OTLP/HTTP

### 概述

使用 HTTP POST 请求传输二进制 Protobuf 或 JSON Protobuf 格式的数据。支持 HTTP/1.1 和 HTTP/2（如果无法建立 HTTP/2 连接，则回退到 HTTP/1.1）。

### 默认端口

OTLP/HTTP 默认端口：**4318**

---

### HTTP 端点（Endpoints）

| 信号类型 | 默认路径 | 请求消息类型 |
|---------|---------|------------|
| Traces | `/v1/traces` | `ExportTraceServiceRequest` |
| Metrics | `/v1/metrics` | `ExportMetricsServiceRequest` |
| Logs | `/v1/logs` | `ExportLogsServiceRequest` |
| Profiles | `/v1development/profiles` | `ExportProfilesServiceRequest` |

- 非默认路径 MAY 通过配置指定

---

### 二进制 Protobuf 编码

- 使用 proto3 编码规范
- 客户端和服务端 MUST 设置 `Content-Type: application/x-protobuf`

---

### JSON Protobuf 编码

`Content-Type: application/json`

#### 与标准 proto3 JSON 映射的偏差

1. `traceId` 和 `spanId` 字段编码为**十六进制字符串**，而非 base64 编码
2. 枚举（Enum）字段 MUST 使用整数值，而不是名称字符串
3. 接收方 MUST 忽略未知字段
4. JSON 键名 MUST 使用 lowerCamelCase（小驼峰）格式，例如 `droppedAttributesCount`，而非 `dropped_attributes_count`（下划线格式无效）
5. 64 位整数编码为十进制字符串；解码时字符串和数字格式均应被接受

---

### 压缩

- 客户端 MAY 对请求体进行 gzip 压缩，压缩时 MUST 设置 `Content-Encoding: gzip`
- 服务端 MAY 对响应进行 gzip 编码，前提是客户端请求中包含 `Accept-Encoding: gzip`

---

### HTTP 请求大小限制

- 服务端 MUST 限制请求体大小（包括解压缩后的大小）
- RECOMMENDED：使用 **64 MiB** 作为默认限制
- 超过限制 MUST 返回 `HTTP 413 Content Too Large`
- 客户端 SHOULD 将请求大小自限制在 **64 MiB** 以内；如果超过，MUST NOT 发送该请求

---

### HTTP 响应规范

- 响应体 MUST 是对应信号的序列化 Protobuf 消息
- 响应的 `Content-Type` MUST 与请求的 `Content-Type` 匹配
- 客户端响应大小限制：RECOMMENDED **4 MiB**；超出则为不可重试错误
- 服务端响应大小限制：RECOMMENDED **4 MiB**
- 如果部分成功响应超过大小限制且无法裁减，服务端 MUST 返回 `HTTP 500 Internal Server Error`

#### 完全成功（Full Success）

- `HTTP 200 OK`
- `partial_success` MUST 保持未设置状态

#### 部分成功（Partial Success）

- `HTTP 200 OK`
- `partial_success` MUST 填充拒绝数量和错误消息

#### 失败响应

失败响应体 MUST 是 Protobuf 编码的 `Status` 消息：
- `Status.code` 字段在本规范中不使用
- `Status.message` SHOULD 包含面向开发者的描述信息

---

### HTTP 状态码重试策略

| HTTP 状态码 | 是否可重试 |
|-----------|-----------|
| `429 Too Many Requests` | 是 |
| `502 Bad Gateway` | 是 |
| `503 Service Unavailable` | 是 |
| `504 Gateway Timeout` | 是 |
| 其他所有 `4xx`/`5xx` | 否，MUST NOT 重试 |

---

### HTTP 限流（Throttling）

- 服务端过载时，SHOULD 返回 `429` 或 `503`
- MAY 包含 `Retry-After` 响应头（HTTP 日期格式或秒数）
- 客户端 SHOULD 遵守 `Retry-After` 指定的等待时间
- 如果没有 `Retry-After` 头，SHOULD 使用指数退避策略

---

### HTTP 错误数据（Bad Data）

- 对于永久性解码失败，服务端 MUST 返回 `HTTP 400 Bad Request`，并附带 `BadRequest` 状态详情
- 客户端 MUST NOT 重试此类请求

---

### HTTP 连接管理

- 连接失败时，客户端 SHOULD 使用指数退避和随机抖动（jitter）进行重试
- 客户端 SHOULD 在请求之间保持长连接（keep-alive）
- 服务端 SHOULD 根据 `Content-Type` 在同一端口上多路复用二进制 Protobuf 和 JSON 请求
- 服务端 MAY 在同一端口上同时处理 gRPC 和 HTTP 请求

---

### HTTP 并发请求

- 可使用多个并行连接
- 最大并发数 SHOULD 是可配置的

---

## 部分成功（Partial Success）详细规范

- 客户端 MUST NOT 在收到带有已填充 `partial_success` 字段的部分成功响应后重试该请求
- 服务端 MAY 将 `partial_success` 用于完全接受时的**警告**场景：
  - `rejected_<signal>` 字段 MUST 为 `0`
  - `error_message` MUST 非空

---

## 实现建议

### 多目标导出

当向多个目标发送数据时：
- 客户端 SHOULD 为每个目标独立实现排队（queuing）、确认处理（acknowledgement handling）和重试逻辑（retry logic）
- 防止某个服务端阻塞其他服务端
- 队列 SHOULD 引用共享的不可变数据（immutable data），以减少内存开销

### 空遥测信封（Empty Telemetry Envelopes）

- 发送方 SHOULD NOT 创建空信封（零个 span、metric 或 log record）
- 接收方 MAY 忽略空信封
- 转发实现 MAY 丢弃空信封

---

## 已知限制

### 重复数据（Duplicate Data）

在重新连接或网络中断且没有收到确认的情况下，客户端通常会重发未确认的数据，这可能导致服务端出现重复数据。

> 这是一个经过深思熟虑的设计选择，被认为是遥测数据的正确权衡方案。

---

## 版本兼容性与互操作性

OTLP 不使用显式版本号。互操作性依赖于以下机制：

1. **必选 vs 可选能力区分**：通过强制与可选能力模型区分
2. **向后兼容的 Protobuf 模式演化**：较旧节点会忽略新字段
3. **新可选能力的发现**：通过 OTEP 定义，在传输建立后通过请求/响应交换进行发现

支持新能力的实现在对端不支持时 MUST 优雅降级。

---

## 参考规范

| 规范 | 说明 |
|------|------|
| [OTEP 0035](https://github.com/open-telemetry/oteps/blob/main/text/0035-opentelemetry-protocol.md) | OpenTelemetry 协议规范 |
| [OTEP 0099](https://github.com/open-telemetry/oteps/blob/main/text/0099-otlp-http.md) | OTLP/HTTP 传输扩展 |
| [OTEP 0122](https://github.com/open-telemetry/oteps/blob/main/text/0122-otlp-http-json.md) | OTLP/HTTP 的 JSON 编码 |

---

## 附录：配置快速参考

| 参数 | gRPC | HTTP |
|------|------|------|
| 默认端口 | 4317 | 4318 |
| 最大请求大小（推荐） | 64 MiB | 64 MiB |
| 最大响应大小（推荐） | 4 MiB | 4 MiB |
| 支持的压缩 | none, gzip | none, gzip |
| 支持的编码 | Binary Protobuf | Binary Protobuf, JSON |
| 并发请求 | SHOULD 可配置 | SHOULD 可配置 |
