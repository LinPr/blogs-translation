# OTLP 协议规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/

---

## 目录

1. [概述](#概述)
2. [术语表](#术语表)
3. [OTLP/gRPC](#otlpgrpc)
4. [OTLP/HTTP](#otlphttp)
5. [实现建议](#实现建议)
6. [已知限制](#已知限制)
7. [互操作性与版本控制](#互操作性与版本控制)
8. [OTLP Exporter 规范](#otlp-exporter-规范)
9. [OTLP File Exporter 规范](#otlp-file-exporter-规范)

---

## 概述

OTLP（OpenTelemetry Protocol）是一个通用遥测数据传输协议，涵盖编码、传输以及数据源、采集器（Collector）与后端（Backend）之间的投递机制。OTLP 是一个请求/响应协议，只有一种操作类型：`Export`。

**信号成熟度：**

| 信号类型 | 成熟度 |
|---------|--------|
| Traces（链路追踪） | Stable（稳定） |
| Metrics（指标） | Stable（稳定） |
| Logs（日志） | Stable（稳定） |
| Profiles（性能剖析） | Development（开发中） |

---

## 术语表

| 术语 | 定义 |
|------|------|
| **Client** | 遥测数据来源，例如被插桩的应用程序，或 Collector 的发送端 |
| **Server** | 遥测数据目标，例如后端系统，或 Collector 的接收端 |
| **Node** | Client 或 Server 任意一方 |

> 注意：Collector 通常同时充当 Client（转发时）和 Server（接收时）两种角色。

---

## 传输通用要求

所有服务端组件 MUST 支持以下压缩方式：

- 无压缩：`none`
- Gzip 压缩：`gzip`

---

## OTLP/gRPC

**默认端口：** `4317`

使用 Unary（一元）请求模式，消息类型如下：

| 信号 | 请求类型 | 响应类型 |
|------|---------|---------|
| Logs | `ExportLogsServiceRequest` | `ExportLogsServiceResponse` |
| Metrics | `ExportMetricsServiceRequest` | `ExportMetricsServiceResponse` |
| Traces | `ExportTraceServiceRequest` | `ExportTraceServiceResponse` |
| Profiles | `ExportProfilesServiceRequest` | `ExportProfilesServiceResponse` |

### 消息大小限制

#### 服务端（接收请求）

- MUST 在解压后执行大小限制检查
- 典型默认值：4 MiB；RECOMMENDED 默认值：64 MiB
- 实现 SHOULD 允许通过配置调整该限制
- 超出限制时：MUST 返回 `RESOURCE_EXHAUSTED`（不可重试）

#### 客户端（发送请求）

- SHOULD 在压缩前限制请求大小；RECOMMENDED 上限：64 MiB
- 超出限制时：MUST NOT 发送该请求；SHOULD 记录丢弃事件

#### 服务端（发送响应）

- MUST 在压缩前限制响应大小；RECOMMENDED 上限：4 MiB
- 当部分成功（partial success）响应超出限制时：MAY 减少可选字段的详细程度，若仍超出则 MUST 以 `RESOURCE_EXHAUSTED` 失败

#### 客户端（接收响应）

- MUST 在解压后执行大小限制检查；默认 4 MiB 可接受
- 超出限制时：MUST 视为不可重试错误

### 并发请求

- **顺序模式（Sequential mode）：** 最多同时有一个在途请求；适合低延迟本地场景
- **并发模式（Concurrent mode，用于提升吞吐量）：** 客户端 SHOULD 无需等待先前响应即可发送新请求
- 并发请求数 SHOULD 可配置
- 吞吐量估算公式：

```
max_concurrent_requests × max_request_size / (network_latency + server_response_time)
```

**关机（Shutdown）行为：**

- 客户端 SHOULD 等待所有在途确认完成，或直至超时
- SHOULD 提供该行为的配置选项

### 响应语义

#### 全部成功（Full Success）

- 服务端 MUST 返回对应信号的 `Export<Signal>ServiceResponse`
- `partial_success` 字段 MUST 保持未设置（unset）

#### 部分成功（Partial Success）

- 响应消息类型与全部成功相同
- 服务端 MUST 设置 `partial_success` 字段，并填入对应信号的拒绝计数：
  - `rejected_spans`
  - `rejected_data_points`
  - `rejected_log_records`
  - `rejected_profiles`
- 服务端 SHOULD 在 `error_message` 中填写面向人类的英文说明
- 当用于警告（零拒绝）时：`rejected_<signal>` MUST 为 `0`；`error_message` MUST 非空
- 客户端收到非空 `partial_success` 后 MUST NOT 重试该请求

#### 失败（Failures）

**gRPC 错误码与重试策略：**

| gRPC 状态码 | 可重试 |
|------------|--------|
| `CANCELLED` | 是 |
| `UNKNOWN` | 否 |
| `INVALID_ARGUMENT` | 否 |
| `DEADLINE_EXCEEDED` | 是 |
| `NOT_FOUND` | 否 |
| `ALREADY_EXISTS` | 否 |
| `PERMISSION_DENIED` | 否 |
| `UNAUTHENTICATED` | 否 |
| `RESOURCE_EXHAUSTED` | 仅当服务端包含 `RetryInfo` 时 |
| `FAILED_PRECONDITION` | 否 |
| `ABORTED` | 是 |
| `OUT_OF_RANGE` | 是 |
| `UNIMPLEMENTED` | 否 |
| `INTERNAL` | 否 |
| `UNAVAILABLE` | 是 |
| `DATA_LOSS` | 是 |

- 可重试错误：使用 `Unavailable` + 可选 `RetryInfo` 详情
- 不可重试错误：使用 `InvalidArgument` + 可选 `BadRequest` 详情
- 重试时：SHOULD 使用指数退避（exponential backoff），除非 `RetryInfo` 提供了明确的延迟时间

### 限流（Throttling）—— gRPC

- 服务端通过 `Unavailable` + `RetryInfo` 传递背压（backpressure）信号
- 客户端收到该信号 MUST 自行限流
- 客户端 SHOULD 至少等待 `retry_delay` 后再重试，并对后续失败使用指数退避，直至达到最大延迟上限

---

## OTLP/HTTP

**默认端口：** `4318`

- Payload 格式：二进制 Protobuf 或 JSON Protobuf；使用与 gRPC 相同的 Protobuf schema
- 传输方式：HTTP POST
- MAY 使用 HTTP/1.1 或 HTTP/2；若 HTTP/2 连接失败，SHOULD 回退至 HTTP/1.1

### 默认 URL 路径

| 信号 | 路径 | Body 类型 |
|------|------|----------|
| Traces | `/v1/traces` | `ExportTraceServiceRequest` |
| Metrics | `/v1/metrics` | `ExportMetricsServiceRequest` |
| Logs | `/v1/logs` | `ExportLogsServiceRequest` |
| Profiles | `/v1development/profiles` | `ExportProfilesServiceRequest` |

> 客户端和服务端 MAY 配置非默认路径。

### 编码格式

#### 二进制 Protobuf

- Content-Type：`application/x-protobuf`
- 客户端和服务端 MUST 设置此 Content-Type

#### JSON Protobuf

- Content-Type：`application/json`
- 客户端和服务端 MUST 设置此 Content-Type

**JSON 与标准 proto3 JSON 映射的差异：**

- `traceId` 和 `spanId` 为大小写不敏感的十六进制字符串（非 base64）
- 枚举字段 MUST 使用整数值，不得使用名称字符串
- 接收方 MUST 忽略未知字段
- 对象键 MUST 使用 lowerCamelCase 形式；原始 snake_case 形式无效

### 压缩

- 客户端 MAY 对 body 进行 gzip 压缩；MUST 包含 `Content-Encoding: gzip` 请求头
- 客户端 MAY 包含 `Accept-Encoding: gzip`
- 服务端在收到 `Accept-Encoding: gzip` 时 MAY 对响应进行 gzip 编码，且 MUST 设置 `Content-Encoding: gzip`
- 服务端 MUST 在响应中使用与请求相同的 Content-Type

### 消息大小限制

#### 服务端（接收请求）

- MUST 在解压后执行限制；RECOMMENDED 上限：64 MiB
- 超出时 MUST 响应 `HTTP 413 Content Too Large`

#### 客户端（发送请求）

- SHOULD 在压缩前限制；RECOMMENDED 上限：64 MiB
- 超出时 MUST NOT 发送，且 SHOULD 记录丢弃事件

#### 客户端（接收响应）

- MUST 在解压后执行限制；RECOMMENDED 上限：4 MiB
- 超出时 MUST 视为不可重试错误，SHOULD 记录丢弃事件

#### 服务端（发送响应）

- MUST 在压缩前执行限制；RECOMMENDED 上限：4 MiB
- 部分成功响应超限时：MAY 减少可选字段详细程度，若仍超限 MUST 以 `HTTP 500 Internal Server Error` 失败

### HTTP 响应码

| 场景 | HTTP 状态码 |
|------|------------|
| 全部成功（Full Success） | `200 OK` |
| 部分成功（Partial Success） | `200 OK`（携带已填充的 `partial_success`） |

- 客户端收到非空 `partial_success` 后 MUST NOT 重试

**错误响应 body（所有 4xx/5xx）：**

- Protobuf 编码的 `Status` 消息
- `Status.code` 未被规范使用
- `Status.message` SHOULD 包含面向开发者的详细信息

**可重试 HTTP 状态码：**

| 状态码 | 描述 |
|--------|------|
| `429` | Too Many Requests |
| `502` | Bad Gateway |
| `503` | Service Unavailable |
| `504` | Gateway Timeout |

- 其他所有 4xx/5xx MUST NOT 重试
- 坏数据：服务端 MUST 响应 `HTTP 400 Bad Request`；`Status.details` SHOULD 包含 `BadRequest`；客户端 MUST NOT 重试

### 限流（Throttling）—— HTTP

- 服务端 SHOULD 响应 `HTTP 429` 或 `HTTP 503`
- MAY 包含 `Retry-After` 头（HTTP-date 格式或延迟秒数）
- 客户端 SHOULD 遵守 `Retry-After` 头；若缺失且状态码可重试，SHOULD 使用指数退避

### 连接行为

- 客户端 SHOULD 在多次请求间保持连接（keep-alive）
- 连接失败时：SHOULD 使用指数退避 + 随机抖动（random jitter）进行重试
- 服务端 SHOULD 在同一端口接受二进制和 JSON 格式，通过 `Content-Type` 多路复用
- 服务端 MAY 在同一端口同时接受 gRPC 和 HTTP，通过 `Content-Type` 多路复用
- 客户端 MAY 使用并行连接；最大并发数 SHOULD 可配置
- 服务端断开连接且无响应时：客户端 SHOULD 使用指数退避重试

---

## 实现建议

### 多目标导出（Multi-Destination Exporting）

向多个后端发送数据时，客户端 SHOULD 为每个目标独立实现队列、确认和重试逻辑，避免不同服务端互相阻塞。队列 SHOULD 引用共享的不可变数据以最小化内存开销。

### 空 Envelope

- 发送方 SHOULD NOT 创建空 envelope（零 span、零 metric point 或零 log record）
- 接收方 MAY 忽略空 envelope
- 转发方 MAY 丢弃空 envelope

---

## 已知限制

**数据重复（Duplicate Data）：**

在重新连接或网络中断且无确认的情况下，客户端通常会重新发送数据，可能在服务端产生重复记录。这是为遥测投递保证所做的已知权衡。

---

## 互操作性与版本控制

OTLP 不使用显式版本号。互操作性通过以下机制维护：

1. **强制 vs. 可选能力集** —— 实现必须支持强制能力集，可从可选能力集中选择子集
2. **向后兼容的 Protobuf schema 演进** —— 用于次要变更；旧实现会忽略新字段
3. **新重要能力通过 OTEP 定义为可选扩展** —— 在传输建立后发现

**版本兼容性要求：**

- 旧版客户端 MUST 能与新版服务端通信
- 新版客户端 MUST 能与旧版服务端通信

---

## OTLP Exporter 规范

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/exporter/

所有配置选项 MUST 可用，且 MUST 支持按信号（traces、metrics、logs）单独覆盖。

### 配置选项

#### Endpoint（端点）

| 配置项 | 默认值 | 环境变量 |
|--------|--------|---------|
| OTLP/HTTP 端点 | `http://localhost:4318` | `OTEL_EXPORTER_OTLP_ENDPOINT` |
| OTLP/gRPC 端点 | `http://localhost:4317` | `OTEL_EXPORTER_OTLP_ENDPOINT` |
| Traces 专用端点 | — | `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` |
| Metrics 专用端点 | — | `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` |
| Logs 专用端点 | — | `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` |

- 支持的 URL 组成部分：scheme、host、port、path
- `https` scheme 表示安全连接

#### Insecure（不安全模式，仅 gRPC）

| 配置项 | 默认值 | 环境变量 |
|--------|--------|---------|
| 是否使用不安全连接 | `false` | `OTEL_EXPORTER_OTLP_INSECURE` |

- 按信号变体：`OTEL_EXPORTER_OTLP_TRACES_INSECURE`、`OTEL_EXPORTER_OTLP_METRICS_INSECURE`、`OTEL_EXPORTER_OTLP_LOGS_INSECURE`
- 仅在未提供 scheme 时生效

#### TLS/mTLS 证书文件

| 配置项 | 环境变量 |
|--------|---------|
| CA 证书文件 | `OTEL_EXPORTER_OTLP_CERTIFICATE` |
| 客户端私钥文件 | `OTEL_EXPORTER_OTLP_CLIENT_KEY` |
| 客户端证书文件 | `OTEL_EXPORTER_OTLP_CLIENT_CERTIFICATE` |

> 以上均有对应的按信号变体环境变量（`_TRACES_`、`_METRICS_`、`_LOGS_`）。

#### Headers（请求头）

- 格式：W3C Baggage 风格 —— `key1=value1,key2=value2`
- 不支持分号分隔的元数据；所有值为字符串类型

| 环境变量 |
|---------|
| `OTEL_EXPORTER_OTLP_HEADERS` |
| `OTEL_EXPORTER_OTLP_TRACES_HEADERS` |
| `OTEL_EXPORTER_OTLP_METRICS_HEADERS` |
| `OTEL_EXPORTER_OTLP_LOGS_HEADERS` |

#### Compression（压缩）

| 可选值 | 环境变量 |
|--------|---------|
| `gzip` 或 `none` | `OTEL_EXPORTER_OTLP_COMPRESSION` |

- 默认值：规范未强制规定，由各信号实现自行选择
- 按信号变体：`OTEL_EXPORTER_OTLP_TRACES_COMPRESSION`、`OTEL_EXPORTER_OTLP_METRICS_COMPRESSION`、`OTEL_EXPORTER_OTLP_LOGS_COMPRESSION`

#### Timeout（超时）

| 默认值 | 环境变量 |
|--------|---------|
| 10 秒 | `OTEL_EXPORTER_OTLP_TIMEOUT` |

- 按信号变体：`OTEL_EXPORTER_OTLP_TRACES_TIMEOUT`、`OTEL_EXPORTER_OTLP_METRICS_TIMEOUT`、`OTEL_EXPORTER_OTLP_LOGS_TIMEOUT`

#### Protocol（协议）

| 可选值 | 默认值 | 环境变量 |
|--------|--------|---------|
| `grpc`、`http/protobuf`、`http/json` | `http/protobuf`（向后兼容时可能为 `grpc`） | `OTEL_EXPORTER_OTLP_PROTOCOL` |

- SDK MUST 至少支持 `grpc` 或 `http/protobuf` 其中之一
- 若只支持一种，SHOULD 选择 `http/protobuf`
- 按信号变体：`OTEL_EXPORTER_OTLP_TRACES_PROTOCOL`、`OTEL_EXPORTER_OTLP_METRICS_PROTOCOL`、`OTEL_EXPORTER_OTLP_LOGS_PROTOCOL`

### OTLP/HTTP 端点 URL 构建规则

**规则 1：使用按信号环境变量（`OTEL_EXPORTER_OTLP_<SIGNAL>_ENDPOINT`）**
- URL 直接使用；若路径为空，使用 `/`

**规则 2：使用基础环境变量（`OTEL_EXPORTER_OTLP_ENDPOINT`）**
- 自动追加信号路径：
  - Traces → `v1/traces`
  - Metrics → `v1/metrics`
  - Logs → `v1/logs`

SDK MUST NOT 在这些规则之外修改 URL。默认端口遵循标准 HTTP/HTTPS 规则（80/443）。

**示例：**

```
# 基础端点配置
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318
# 结果：
#   traces  → http://collector:4318/v1/traces
#   metrics → http://collector:4318/v1/metrics
#   logs    → http://collector:4318/v1/logs

# 带自定义路径的基础端点
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/mycollector/
# 结果：
#   traces  → http://collector:4318/mycollector/v1/traces

# 按信号端点覆盖（不追加路径）
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://collector:4318/custom/traces
# 结果：
#   traces  → http://collector:4318/custom/traces（直接使用）
```

### 重试行为

瞬时错误 MUST 使用带抖动的指数退避（exponential back-off with jitter）进行重试：

- gRPC：重试可重试的 gRPC 状态码
- HTTP：重试可重试的 HTTP 状态码以及 OTLP 规范定义的连接级失败

### User-Agent 请求头

Exporter SHOULD 发送 `User-Agent` 请求头，标识 exporter、语言及版本。格式示例：

```
OTel-OTLP-Exporter-Python/1.2.3
```

发行版（Distributions）MAY 在前面追加自身标识符：

```
MyDistribution/x.y.z OTel-OTLP-Exporter-Python/1.2.3
```

格式遵循 RFC 7231。自定义 `User-Agent` 的配置支持为可选（MAY）。

---

## OTLP File Exporter 规范

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/file-exporter/

**状态：** Development（开发中）

### 使用场景

| 场景 | 说明 |
|------|------|
| FaaS（函数即服务） | 函数运行环境中可能无法使用基于网络的 OTLP 导出 |
| Kubernetes 日志抓取 | 写入 stdout 可与现有 Pod 日志抓取器集成，无需手动配置 trace ID 元数据 |
| 可靠性 | 文件写入比网络传输更具持久性 |

### Exporter 配置

**环境变量：** File Exporter MUST 支持 OTLP Exporter 规范中定义的所有环境变量。

**Processor 配对：** 若语言支持自动 Processor 配置（例如通过 `OTEL_TRACES_EXPORTER`），File Exporter SHOULD 默认与批处理 Processor（batching processor）配对使用。

**程序化配置：**

| 要求级别 | 配置名 | 描述 | 默认值 |
|---------|--------|------|--------|
| MUST | output stream（或类似配置） | 配置输出流；SHOULD 包含配置为文件输出流的可能性 | stdout |

### JSON 文件序列化

#### 文件存储要求

采用 **JSON Lines 格式**（遵循 [jsonlines.org](https://jsonlines.org) 规范）：

- 编码：UTF-8
- 每行为一个有效的 JSON 值
- 行分隔符：`\n`
- 推荐文件扩展名：`.jsonl`
- **不保证**数据顺序或单调递增时间戳

#### 遥测数据要求

- 按 OTLP JSON Protobuf 编码规范进行编码
- 仅支持以下顶层对象：`TracesData`、`MetricsData`、`LogsData`
- 每个文件 MUST 只包含一种数据类型（traces、metrics 或 logs 之一）

### 数据结构示例

#### Traces 数据结构

顶层键：`resourceSpans`

```json
{
  "resourceSpans": [
    {
      "resource": {
        "attributes": [
          { "key": "...", "value": { "stringValue": "..." } }
        ]
      },
      "scopeSpans": [
        {
          "scope": { "name": "...", "version": "..." },
          "spans": [
            {
              "traceId": "<hex string>",
              "spanId": "<hex string>",
              "parentSpanId": "<hex string>",
              "name": "...",
              "startTimeUnixNano": "...",
              "endTimeUnixNano": "...",
              "droppedAttributesCount": 0,
              "events": [],
              "droppedEventsCount": 0,
              "links": [],
              "droppedLinksCount": 0,
              "status": {
                "message": "...",
                "code": 0
              }
            }
          ]
        }
      ]
    }
  ]
}
```

#### Metrics 数据结构

顶层键：`resourceMetrics`

```json
{
  "resourceMetrics": [
    {
      "scopeMetrics": [
        {
          "metrics": [
            {
              "name": "...",
              "unit": "...",
              "sum": {
                "dataPoints": [
                  {
                    "attributes": [],
                    "startTimeUnixNano": "...",
                    "timeUnixNano": "...",
                    "asInt": "...",
                    "aggregationTemporality": 1,
                    "isMonotonic": true
                  }
                ]
              }
            }
          ]
        }
      ]
    }
  ]
}
```

#### Logs 数据结构

顶层键：`resourceLogs`

```json
{
  "resourceLogs": [
    {
      "scopeLogs": [
        {
          "logRecords": [
            {
              "timeUnixNano": "...",
              "severityNumber": 9,
              "severityText": "INFO",
              "body": { "stringValue": "..." },
              "attributes": [],
              "droppedAttributesCount": 0,
              "traceId": "<hex string>",
              "spanId": "<hex string>"
            }
          ]
        }
      ]
    }
  ]
}
```
