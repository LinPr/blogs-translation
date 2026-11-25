# OTLP 协议需求规范

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/requirements/

---

## 目录

1. [术语定义](#术语定义)
2. [现有协议的已知问题](#现有协议的已知问题)
3. [协议需求](#协议需求)
   - [支持的节点类型](#支持的节点类型)
   - [支持的数据类型](#支持的数据类型)
   - [交付可靠性](#交付可靠性)
   - [吞吐量](#吞吐量)
   - [压缩](#压缩)
   - [加密](#加密)
   - [背压信令与限流](#背压信令与限流)
   - [序列化性能](#序列化性能)
   - [内存使用特征](#内存使用特征)
   - [Level 7 负载均衡兼容性](#level-7-负载均衡兼容性)
   - [向后兼容性](#向后兼容性)
   - [通用需求](#通用需求)
4. [OTLP 规范详细说明](#otlp-规范详细说明)
   - [OTLP/gRPC](#otlpgrpc)
   - [OTLP/HTTP](#otlphttp)
   - [实现指南](#实现指南)
   - [互操作性](#互操作性)

---

## 术语定义

本规范中涉及两个主要参与方：

- **Client（客户端）**：数据源，例如被插桩的应用程序（instrumented application）或 Collector 的发送端（send-side）。
- **Server（服务端）**：数据目标，例如可观测性后端（observability backend）或 Collector 的接收端（receive-side）。

> 注意：一个 Collector 组件可以同时扮演 Client 和 Server 两种角色（例如作为中间转发节点）。

本规范中关键词 **MUST**（必须）、**MUST NOT**（禁止）、**REQUIRED**（要求）、**SHOULD**（应该）、**SHOULD NOT**（不应该）、**RECOMMENDED**（推荐）、**NOT RECOMMENDED**（不推荐）、**MAY**（可以）和 **OPTIONAL**（可选），依照 BCP 14 [RFC2119] [RFC8174] 进行解释，且仅在以全大写形式出现时适用。

---

## 现有协议的已知问题

本节描述了在 OpenCensus 等现有协议中观察到的问题，这些问题驱动了 OTLP 协议的设计目标：

1. **高 CPU 开销**：序列化（serialization）与反序列化（deserialization）的 CPU 成本过高。
2. **GC 压力大**：频繁的内存分配与回收导致垃圾回收（GC）压力，影响性能。
3. **缺乏交付保证**：基于流式（stream-based）gRPC 的协议缺乏消息交付保证（delivery guarantees），可能导致数据丢失。
4. **负载均衡不友好**：现有协议对 L7 负载均衡器不友好，导致后端节点之间的流量不均衡。
5. **单一数据类型支持**：仅支持 Traces 或 Metrics 中的一种，无法同时支持多种遥测数据类型。

---

## 协议需求

### 支持的节点类型

该协议 **MUST** 支持以下节点类型之间的通信：

- 被插桩的应用程序（instrumented applications）
- 可观测性后端（observability backends）
- 本地守护进程代理（local daemon agents）
- 独立的 Collector/Forwarder 服务（standalone collector/forwarder services）

### 支持的数据类型

该协议 **MUST** 同时支持以下遥测数据类型：

- **Traces**（链路追踪数据）
- **Metrics**（指标数据）

> 当前 OTLP 1.11.0 规范已扩展，额外支持：
> - **Logs**（日志数据，已稳定 stable）
> - **Profiles**（性能剖析数据，处于 development 阶段）

### 交付可靠性

该协议 **MUST** 确保可靠的数据交付，并在数据无法交付时提供清晰的可见性。

- 可靠性 **SHOULD** 通过 Server 向 Client 发送数据确认（acknowledgements）来实现。
- 在边缘情况下（如重连、中断），设计上接受可能出现重复数据（duplicate data），而非冒着数据丢失的风险。正式表述为：**"通常情况下，遥测数据重复比数据丢失更可取（it is usually preferable for telemetry data to be duplicated than to lose it）"**。
- 确认机制可帮助保证**不丢失（no loss）**，但无法保证**不重复（no duplication）**。
- 交付保证的范围仅限于**单个 Client/Server 跳（single client/server hop）**，不覆盖多节点管道（multi-node pipelines）中的端到端（end-to-end）保证。

> **重要**：跨多跳管道（例如：app → agent → collector → backend）的端到端交付保证超出了本协议的范围。

### 吞吐量

该协议 **MUST** 在高延迟网络（high-latency networks）和跨数据中心（cross-datacenter）的场景下维持高吞吐量。

- 半双工（half-duplex）协议很可能被排除，因为其吞吐量高度依赖于往返时间（round-trip time，RTT）。

### 压缩

该协议 **MUST** 实现高压缩比（high compression ratios）。

- 设计 **SHOULD** 考虑对相似数据进行批处理（batching）和分组（grouping），以帮助压缩算法获得更好的效果。
- 所有 Server 组件 **MUST** 支持 `none`（不压缩）和 `gzip` 压缩方式。

### 加密

- 工业标准加密（industry standard encryption），例如 **TLS/HTTPS**，**MUST** 被支持。

### 背压信令与限流

Server **MUST** 能够向 Client 显式发出信号，要求其限制发送速率（throttle）。

- 显式的背压信令（explicit backpressure signalling）是必要的，隐式的传输层流量控制（implicit transport flow control）是不够的，因为隐式信令难以区分是**服务器过载（server overload）**还是**网络延迟（network delay）**导致的速度降低。
- 背压信号中 **SHOULD** 包含期望降低发送速率的提示（hint about a desirable reduced send rate）。

### 序列化性能

序列化（serialization）与反序列化（deserialization）**MUST** 快速。

理想情况下，协议设计应支持：

1. **直通转发（pass-through）**：在不修改数据的情况下直接转发，无需完整反序列化再序列化。
2. **快速标记/扩充（fast tagging/augmenting）**：在数据上快速添加标签或附加元数据。
3. **局部数据检查（partial data inspection）**：例如，仅检查特定字段（tag）而不需解析整个消息。

> 这些特性对于处于管道中间（middle of a pipeline）的 Agent 和 Collector 尤其重要。

### 内存使用特征

该协议 **MUST** 最小化序列化/反序列化过程中的内存分配（allocations）与释放（deallocations），并最小化 GC 压力。

- 这对于转发（forwarder）场景尤其重要，在这些场景中数据生命周期短暂，以高频率被丢弃（discarded at high frequency）。

### Level 7 负载均衡兼容性

该协议 **MUST** 允许 L7 负载均衡器（如 Envoy）按批次（per batch）重新均衡流量。

- 流量 **MUST NOT** 在整个会话（session）期间被固定（pinned）到单个后端服务器。
- 这要求协议在负载均衡器层面对批次边界具有可见性，而不是使用长期连接（long-lived connections）传输所有数据。

### 向后兼容性

该协议 **SHOULD** 具有可演进性（evolvable）。

- 运行不同协议版本（protocol versions）的节点 **SHOULD** 能够互操作（interoperate）。
- 互操作时，节点可能降级到最低公共分母功能（lowest common denominator functionality）。

### 通用需求

该协议 **MUST** 使用以下特征的编码与传输机制：

- **知名（well-known）**：广泛认可的技术标准。
- **成熟（mature）**：经过生产验证的。
- **实现普遍可用（ubiquitous availability of implementations）**：在 OpenTelemetry 所支持的所有编程语言中都有可用的实现。

> 注意：通过唯一 ID 实现的重复数据删除（de-duplication）明确超出（explicitly out of scope）本协议层的范围，属于更高层（layer above）的职责。

---

## OTLP 规范详细说明

以下内容基于 OTLP 1.11.0 规范，描述了协议的具体实现要求。

### OTLP/gRPC

OTLP/gRPC 使用 Protocol Buffers 编码，通过 gRPC 传输遥测数据。

#### 消息大小限制

- Server **MUST** 在接收到请求时（包括解压缩后）强制执行消息大小限制，以防止由于配置错误或恶意 Client 发送过大请求（oversized request）导致的内存使用过度。
- Server 实现通常强制默认的入站消息大小限制为 **4 MiB**。
- 推荐的实际默认值为 **64 MiB**；超过该限制时，Server **MUST** 返回 `RESOURCE_EXHAUSTED` 状态码，该错误为不可重试错误（non-retryable error）。
- Client **SHOULD** 将出站请求上限设置为 **64 MiB**，且 **MUST NOT** 发送超出该限制的请求。
- Client 处理响应时，推荐响应大小限制为 **4 MiB**；超过该限制视为不可重试错误。

#### 并发请求

- 对于低延迟链路，顺序处理（sequential，即每次只有一个在途请求）是可以接受的。
- 为了提高吞吐量，实现 **SHOULD** 支持并发的 Unary 调用（concurrent Unary calls）。
- 并发请求数量 **SHOULD** 可配置（configurable）。
- 吞吐量上限计算公式：

```
throughput_ceiling = max_concurrent_requests × max_request_size / (network_latency + server_response_time)
```

#### 响应类型

**完全成功（Full Success）**：
- Server 返回特定信号的响应消息 `Export<Signal>ServiceResponse`。
- `partial_success` 字段 **MUST** 留空（unset）。

**部分成功（Partial Success）**：
- Server 返回相同的响应类型，但 `partial_success` 字段 **MUST** 被填充（populated）。
- `partial_success` 中包含 `rejected_<signal>` 计数，表示被拒绝的数据点数量。
- Client **MUST NOT** 对部分成功的响应进行重试（retry）。

**警告（Warnings）**：
- Server **MAY** 使用 `partial_success`（其中 `rejected_<signal> = 0`）加上非空的 `error_message` 字段来向 Client 传递警告信息。

#### 错误处理与重试策略（gRPC）

| gRPC 状态码 | 是否可重试 |
|---|---|
| `CANCELLED` | 是（Yes） |
| `UNKNOWN` | 否（No） |
| `INVALID_ARGUMENT` | 否（No） |
| `DEADLINE_EXCEEDED` | 是（Yes） |
| `NOT_FOUND` | 否（No） |
| `PERMISSION_DENIED` | 否（No） |
| `UNAUTHENTICATED` | 否（No） |
| `RESOURCE_EXHAUSTED` | 仅当 Server 返回 `RetryInfo` 时（Only if server returns `RetryInfo`） |
| `ABORTED` | 是（Yes） |
| `OUT_OF_RANGE` | 是（Yes） |
| `UNIMPLEMENTED` | 否（No） |
| `INTERNAL` | 否（No） |
| `UNAVAILABLE` | 是（Yes） |
| `DATA_LOSS` | 是（Yes） |

- 重试 **SHOULD** 使用指数退避（exponential backoff）策略，除非限流信息（throttling）提供了明确的延迟时间。

#### 限流（Throttling）

- Server 通过返回 `Unavailable` 状态码并附带 `RetryInfo` 来发出背压（backpressure）信号。
- Client **MUST** 相应地进行限流，并在 `retry_delay` 时间内不进行重试，且 **MUST** 等待至少 `retry_delay` 所指定的时间。

#### 默认端口

- gRPC 默认端口：**4317**

---

### OTLP/HTTP

OTLP/HTTP 支持 HTTP/1.1 和 HTTP/2，使用以下编码格式：

- **Binary Protobuf**：`Content-Type: application/x-protobuf`
- **JSON Protobuf**：`Content-Type: application/json`

#### 端点（Endpoints）

| 信号类型 | HTTP 方法 | 路径 |
|---|---|---|
| Traces | `POST` | `/v1/traces` |
| Metrics | `POST` | `/v1/metrics` |
| Logs | `POST` | `/v1/logs` |
| Profiles（开发中） | `POST` | `/v1development/profiles` |

#### JSON 格式与标准 proto3 映射的差异

使用 JSON 格式时，以下规则与标准 proto3 JSON 映射存在差异，**MUST** 遵守：

1. **`traceId` 和 `spanId`**：使用十六进制字符串（hex strings），而非 base64 编码。
2. **枚举字段（Enum fields）**：**MUST** 使用整数值（integers）；字符串名称（string names）是禁止的（forbidden）。
3. **未知字段（Unknown fields）**：接收方 **MUST** 忽略（ignore）未知字段，以保证前向兼容性。
4. **键名（Keys）**：使用 lowerCamelCase 格式；原始 snake_case 名称是无效的（invalid）。

#### 消息大小限制

与 OTLP/gRPC 相同：
- 推荐请求大小上限：**64 MiB**。
- 推荐响应大小上限：**4 MiB**。

#### 响应类型

**完全成功（Full Success）**：
- Server 返回 `HTTP 200 OK`，响应体中 `partial_success` 字段为空。

**部分成功（Partial Success）**：
- Server 返回 `HTTP 200 OK`，但响应体中 `partial_success` 字段被填充。
- Client **MUST NOT** 对部分成功进行重试。

**失败（Failures）**：
- Server 返回适当的 `4xx` 或 `5xx` 状态码。
- 响应体使用 Protobuf 编码的 `Status` 消息。

#### 错误处理与重试策略（HTTP）

**可重试的 HTTP 状态码**：

| HTTP 状态码 | 说明 |
|---|---|
| `429 Too Many Requests` | 请求过多 |
| `502 Bad Gateway` | 错误的网关 |
| `503 Service Unavailable` | 服务不可用 |
| `504 Gateway Timeout` | 网关超时 |

- 除上述列举的状态码之外，所有其他 `4xx` 和 `5xx` 状态码 **MUST NOT** 被重试。
- 对于 `HTTP 400 Bad Request`（永久性无效载荷），Client **MUST NOT** 重试。

#### 限流（Throttling）

- Server **MAY** 返回 `HTTP 429` 或 `503`，并附带 `Retry-After` 响应头。
- Client **SHOULD** 遵守 `Retry-After` 头中指定的等待时间。
- 如果没有 `Retry-After` 头，Client **SHOULD** 使用指数退避（exponential backoff）策略。

#### 默认端口

- HTTP 默认端口：**4318**

---

### 实现指南

#### 多目标导出（Multi-Destination Export）

- 应为每个目标使用独立的队列（per-destination queues），并实现确认（acknowledgment）与重试（retry）逻辑。
- 队列 **SHOULD** 引用共享的不可变数据（shared immutable data），以减少内存开销（memory overhead）。

#### 空数据包（Empty Envelopes）

- 发送方 **SHOULD NOT** 生成包含零个数据点（zero data points）的载荷（payloads）。
- 接收方 **MAY** 丢弃（discard）这类空的数据包。

#### 重复数据（Duplicate Data）

- 在重连（reconnect）或超时（timeout）后，Client **MAY** 重新发送（re-send）未被确认的数据。
- 这在协议设计上有意接受服务端可能出现的数据重复（duplication），以换取数据不丢失的保证。

---

### 互操作性

OTLP 没有显式的版本号（explicit version number）。前向和后向兼容性依赖于以下机制：

1. **强制 vs 可选能力（Mandatory vs Optional Capabilities）**：明确区分必须实现和可选实现的功能。
2. **Protobuf 的 Schema 演进（Protobuf Schema Evolution）**：旧版本节点会忽略新字段（new fields ignored by older nodes）。
3. **能力发现（Capability Discovery）**：对于重大变更，在传输连接建立后进行协商（negotiated after transport setup）。

---

## 附录：规范一致性级别汇总

| 关键词 | 含义 |
|---|---|
| **MUST** / **REQUIRED** | 绝对要求（absolute requirement），不符合则视为违规实现 |
| **MUST NOT** | 绝对禁止，不符合则视为违规实现 |
| **SHOULD** / **RECOMMENDED** | 强烈推荐；在特定场景下可有例外，但需充分理解并权衡影响 |
| **SHOULD NOT** / **NOT RECOMMENDED** | 强烈不推荐；在特定场景下可有例外，但需充分理解并权衡影响 |
| **MAY** / **OPTIONAL** | 可选功能，由实现者自行决定是否支持 |

---

*本文档基于 OpenTelemetry Protocol (OTLP) 需求规范编写，原始内容已迁移至 [GitHub: open-telemetry/opentelemetry-proto](https://github.com/open-telemetry/opentelemetry-proto/blob/main/docs/requirements.md)，OTLP 详细规范见 [OTLP Specification 1.11.0](https://opentelemetry.io/docs/specs/otlp/)。*
