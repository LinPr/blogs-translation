# OTLP Exporter 规范

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/exporter/

## 状态

**Stable（稳定）**

---

## 概述

OTLP Exporter 规范定义了用于通过 OpenTelemetry Protocol（OTLP）导出遥测数据（traces、metrics、logs）的 exporter 的配置选项、重试行为和 User-Agent 要求。

支持三种传输协议：

| 协议值 | 传输方式 |
|--------|----------|
| `grpc` | Protobuf over gRPC wire format（HTTP/2） |
| `http/protobuf` | Protobuf over HTTP |
| `http/json` | JSON over HTTP |

---

## 配置选项

每个配置选项都 **MUST** 可用，并且 **MUST** 可通过信号特定（signal-specific）选项覆盖。每个选项均有通用环境变量和信号特定环境变量两种形式，信号特定变量优先级更高。

### Endpoint（端点）

#### OTLP/HTTP

- **默认值**: `http://localhost:4318`
- **类型**: String
- **通用环境变量**: `OTEL_EXPORTER_OTLP_ENDPOINT`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`
  - `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT`
  - `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`

端点 URL **MUST** 包含 scheme（`http` 或 `https`）、host、port 和 path 组件。实现 **MAY** 忽略其他 URL 组件。使用 `https` scheme 表示安全连接。默认端口：`http` 为 80，`https` 为 443。

#### OTLP/gRPC

- **默认值**: `http://localhost:4317`
- **类型**: String
- **通用环境变量**: `OTEL_EXPORTER_OTLP_ENDPOINT`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`
  - `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT`
  - `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`

端点 **MUST** 接受 `http` 或 `https` scheme 的 URL。scheme 优先级高于 `insecure` 设置。

---

### Insecure（不安全模式）

- **默认值**: `false`
- **类型**: Boolean
- **通用环境变量**: `OTEL_EXPORTER_OTLP_INSECURE`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_INSECURE`
  - `OTEL_EXPORTER_OTLP_METRICS_INSECURE`
  - `OTEL_EXPORTER_OTLP_LOGS_INSECURE`

此选项仅适用于 **OTLP/gRPC**，且仅在 endpoint 没有 `http`/`https` scheme 时生效。若实现不支持此选项，**MAY** 省略。

> **注意**: 已废弃的环境变量 `OTEL_EXPORTER_OTLP_SPAN_INSECURE` 和 `OTEL_EXPORTER_OTLP_METRIC_INSECURE`，若已实现则 **SHOULD** 继续支持。

---

### Certificate File（证书文件）

- **默认值**: 无
- **类型**: String（文件路径）
- **通用环境变量**: `OTEL_EXPORTER_OTLP_CERTIFICATE`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_CERTIFICATE`
  - `OTEL_EXPORTER_OTLP_METRICS_CERTIFICATE`
  - `OTEL_EXPORTER_OTLP_LOGS_CERTIFICATE`

指向受信任证书的文件路径，用于验证 TLS 凭证。

---

### Client Key File（客户端私钥文件）

- **默认值**: 无
- **类型**: String（文件路径）
- **通用环境变量**: `OTEL_EXPORTER_OTLP_CLIENT_KEY`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_CLIENT_KEY`
  - `OTEL_EXPORTER_OTLP_METRICS_CLIENT_KEY`
  - `OTEL_EXPORTER_OTLP_LOGS_CLIENT_KEY`

PEM 格式的私钥文件路径，用于 mTLS（双向 TLS）。

---

### Client Certificate File（客户端证书文件）

- **默认值**: 无
- **类型**: String（文件路径）
- **通用环境变量**: `OTEL_EXPORTER_OTLP_CLIENT_CERTIFICATE`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_CLIENT_CERTIFICATE`
  - `OTEL_EXPORTER_OTLP_METRICS_CLIENT_CERTIFICATE`
  - `OTEL_EXPORTER_OTLP_LOGS_CLIENT_CERTIFICATE`

PEM 格式的证书/证书链文件路径，用于 mTLS。

---

### Headers（请求头）

- **默认值**: 无
- **类型**: String（W3C Baggage 格式）
- **通用环境变量**: `OTEL_EXPORTER_OTLP_HEADERS`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_HEADERS`
  - `OTEL_EXPORTER_OTLP_METRICS_HEADERS`
  - `OTEL_EXPORTER_OTLP_LOGS_HEADERS`

发送到 gRPC 或 HTTP 请求的额外键值对。格式遵循 W3C Baggage 规范：

```
key1=value1,key2=value2
```

**不支持**分号分隔的元数据。所有属性值 **MUST** 视为字符串类型。

---

### Compression（压缩）

- **默认值**: 由具体实现决定（无强制默认值）
- **类型**: Enum
- **通用环境变量**: `OTEL_EXPORTER_OTLP_COMPRESSION`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_COMPRESSION`
  - `OTEL_EXPORTER_OTLP_METRICS_COMPRESSION`
  - `OTEL_EXPORTER_OTLP_LOGS_COMPRESSION`

**有效值**:

| 值 | 说明 |
|----|------|
| `none` | 不压缩 |
| `gzip` | 使用 gzip 压缩 |

---

### Timeout（超时）

- **默认值**: `10s`（10 秒）
- **类型**: Timeout（时长）
- **通用环境变量**: `OTEL_EXPORTER_OTLP_TIMEOUT`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_TIMEOUT`
  - `OTEL_EXPORTER_OTLP_METRICS_TIMEOUT`
  - `OTEL_EXPORTER_OTLP_LOGS_TIMEOUT`

每批次导出操作的最大等待时间。

---

### Protocol（传输协议）

- **默认值**: `http/protobuf`
- **类型**: Enum
- **通用环境变量**: `OTEL_EXPORTER_OTLP_PROTOCOL`
- **信号特定环境变量**:
  - `OTEL_EXPORTER_OTLP_TRACES_PROTOCOL`
  - `OTEL_EXPORTER_OTLP_METRICS_PROTOCOL`
  - `OTEL_EXPORTER_OTLP_LOGS_PROTOCOL`

**有效值**: `grpc`、`http/protobuf`、`http/json`

---

## 完整配置选项速查表

| 选项 | 通用环境变量 | Traces 环境变量 | Metrics 环境变量 | Logs 环境变量 | 默认值 |
|------|-------------|----------------|-----------------|---------------|--------|
| Endpoint | `OTEL_EXPORTER_OTLP_ENDPOINT` | `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` | `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` | HTTP: `http://localhost:4318`; gRPC: `http://localhost:4317` |
| Insecure | `OTEL_EXPORTER_OTLP_INSECURE` | `OTEL_EXPORTER_OTLP_TRACES_INSECURE` | `OTEL_EXPORTER_OTLP_METRICS_INSECURE` | `OTEL_EXPORTER_OTLP_LOGS_INSECURE` | `false` |
| Certificate | `OTEL_EXPORTER_OTLP_CERTIFICATE` | `OTEL_EXPORTER_OTLP_TRACES_CERTIFICATE` | `OTEL_EXPORTER_OTLP_METRICS_CERTIFICATE` | `OTEL_EXPORTER_OTLP_LOGS_CERTIFICATE` | 无 |
| Client Key | `OTEL_EXPORTER_OTLP_CLIENT_KEY` | `OTEL_EXPORTER_OTLP_TRACES_CLIENT_KEY` | `OTEL_EXPORTER_OTLP_METRICS_CLIENT_KEY` | `OTEL_EXPORTER_OTLP_LOGS_CLIENT_KEY` | 无 |
| Client Certificate | `OTEL_EXPORTER_OTLP_CLIENT_CERTIFICATE` | `OTEL_EXPORTER_OTLP_TRACES_CLIENT_CERTIFICATE` | `OTEL_EXPORTER_OTLP_METRICS_CLIENT_CERTIFICATE` | `OTEL_EXPORTER_OTLP_LOGS_CLIENT_CERTIFICATE` | 无 |
| Headers | `OTEL_EXPORTER_OTLP_HEADERS` | `OTEL_EXPORTER_OTLP_TRACES_HEADERS` | `OTEL_EXPORTER_OTLP_METRICS_HEADERS` | `OTEL_EXPORTER_OTLP_LOGS_HEADERS` | 无 |
| Compression | `OTEL_EXPORTER_OTLP_COMPRESSION` | `OTEL_EXPORTER_OTLP_TRACES_COMPRESSION` | `OTEL_EXPORTER_OTLP_METRICS_COMPRESSION` | `OTEL_EXPORTER_OTLP_LOGS_COMPRESSION` | 实现定义 |
| Timeout | `OTEL_EXPORTER_OTLP_TIMEOUT` | `OTEL_EXPORTER_OTLP_TRACES_TIMEOUT` | `OTEL_EXPORTER_OTLP_METRICS_TIMEOUT` | `OTEL_EXPORTER_OTLP_LOGS_TIMEOUT` | `10s` |
| Protocol | `OTEL_EXPORTER_OTLP_PROTOCOL` | `OTEL_EXPORTER_OTLP_TRACES_PROTOCOL` | `OTEL_EXPORTER_OTLP_METRICS_PROTOCOL` | `OTEL_EXPORTER_OTLP_LOGS_PROTOCOL` | `http/protobuf` |

---

## OTLP/HTTP 端点 URL 构造规则

OTLP/HTTP exporter 构造信号端点 URL 时遵循以下两条规则：

### 规则一：使用信号特定环境变量

当配置了信号特定的端点变量（如 `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`）时：

- 该 URL **MUST** 原样使用，**不得**做任何修改。
- 唯一例外：若 URL 没有 path 部分，则 **MUST** 使用根路径 `/`。

### 规则二：使用基础端点环境变量（fallback）

当使用通用环境变量 `OTEL_EXPORTER_OTLP_ENDPOINT` 时，将其作为基础 URL，并追加对应信号的路径：

| 信号 | 追加路径 | 示例结果 |
|------|----------|----------|
| Traces | `v1/traces` | `http://collector:4318/v1/traces` |
| Metrics | `v1/metrics` | `http://collector:4318/v1/metrics` |
| Logs | `v1/logs` | `http://collector:4318/v1/logs` |

> **实现提示**: 在追加相对路径前，确保基础 URL 以 `/` 结尾。

SDK **MUST NOT** 以超出上述规定方式修改 URL。

### URL 构造示例

| 配置 | Traces 发送至 | Metrics 发送至 | Logs 发送至 |
|------|--------------|----------------|-------------|
| `OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318` | `http://collector:4318/v1/traces` | `http://collector:4318/v1/metrics` | `http://collector:4318/v1/logs` |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://collector:4318` | `http://collector:4318/`（原样使用，不追加路径） | — | — |
| `OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/mycollector/` | `http://collector:4318/mycollector/v1/traces` | `http://collector:4318/mycollector/v1/metrics` | `http://collector:4318/mycollector/v1/logs` |

---

## 传输协议要求

- SDK **SHOULD** 同时支持 `grpc` 和 `http/protobuf` 两种传输协议。
- SDK **MUST** 至少支持其中一种；若只支持一种，**SHOULD** 选择 `http/protobuf`。
- SDK **MAY** 支持 `http/json`（可选）。
- 默认协议 **SHOULD** 为 `http/protobuf`，除非向后兼容性要求使用 `grpc`。
- 默认端点 scheme **SHOULD** 为 `http`，除非向后兼容性要求使用 `https`。

---

## 重试行为

瞬时错误（transient errors）**MUST** 通过重试策略处理。重试策略 **MUST** 实现带抖动（jitter）的指数退避（exponential back-off），以避免对目标造成过载。

瞬时错误的定义来自 OTLP 协议规范：

- **OTLP/gRPC**: 由 OTLP 规范中定义的可重试 gRPC 状态码集合决定（参见 OTLP 规范 `/docs/specs/otlp/#failures`）。
- **OTLP/HTTP**: 由可重试的 HTTP 状态码，以及 OTLP 规范中"All other responses"和"OTLP/HTTP Connection"章节描述的连接场景决定（参见 OTLP 规范 `/docs/specs/otlp/#failures-1`）。

---

## User-Agent 请求头

Exporter **SHOULD** 发送 `User-Agent` 请求头，至少标识 exporter 名称、实现语言和版本。格式遵循 RFC 7231。

### 标准格式

```
OTel-OTLP-Exporter-{Language}/{Version}
```

**示例**:

```
OTel-OTLP-Exporter-Python/1.2.3
```

### Distribution 扩展格式

Exporter **MAY** 允许在标准标识符前追加产品标识符，用于标识 distribution：

```
{Distribution}/{Version} OTel-OTLP-Exporter-{Language}/{Version}
```

**示例**:

```
MyDistribution/x.y.z OTel-OTLP-Exporter-Python/1.2.3
```

---

## 规范要求汇总（MUST / SHOULD / MAY）

### MUST（强制要求）

- 每个配置选项 **MUST** 可用。
- 每个配置选项 **MUST** 可被信号特定选项覆盖。
- OTLP/HTTP 端点 **MUST** 遵循 URL 的 scheme、host、port、path 组件。
- 使用基础端点环境变量时，exporter **MUST** 通过追加信号路径来构造各信号的 URL。
- 信号特定端点 URL **MUST** 原样使用（唯一例外：空路径使用 `/`）。
- SDK **MUST NOT** 以超出规范规定方式修改 URL。
- 瞬时错误 **MUST** 使用指数退避加抖动重试策略处理。
- SDK **MUST** 至少支持 `grpc` 或 `http/protobuf` 之一。
- 请求头的所有属性值 **MUST** 视为字符串类型处理。

### SHOULD（建议要求）

- SDK **SHOULD** 同时支持 `grpc` 和 `http/protobuf`。
- 若只支持一种协议，**SHOULD** 选择 `http/protobuf`。
- 默认协议 **SHOULD** 为 `http/protobuf`（向后兼容情况除外）。
- 默认端点 scheme **SHOULD** 为 `http`（向后兼容情况除外）。
- Exporter **SHOULD** 发送带有语言和版本信息的 `User-Agent` 请求头。
- 已废弃的 `OTEL_EXPORTER_OTLP_SPAN_INSECURE` 和 `OTEL_EXPORTER_OTLP_METRIC_INSECURE` 若已实现，**SHOULD** 继续支持。

### MAY（可选）

- OTLP/HTTP 端点实现 **MAY** 忽略 URL 中 scheme、host、port、path 之外的组件。
- 若不支持 `insecure` 选项，实现 **MAY** 省略该选项。
- SDK **MAY** 支持 `http/json` 协议。
- Exporter **MAY** 允许配置 distribution 产品标识符，以便在 `User-Agent` 头中前置自定义标识。
