# Context 传播

> 原文: https://opentelemetry.io/docs/concepts/context-propagation/

Context 传播是通过关联跨服务边界、进程和网络的信号（traces、metrics、logs）来实现分布式追踪的机制。

---

## 核心概念

### Context（上下文）

**Context** 是一个携带信息的对象，使服务能够相互关联信号。当服务 A 调用服务 B 时，它会传递一个 trace ID 和 span ID。服务 B 使用这些信息创建子 span，建立父子关系，从而重建完整的请求路径。

### Propagation（传播）

**Propagation** 负责对 context 进行序列化/反序列化，并在服务之间传递。Instrumentation 库通常会透明地处理这一过程。对于需要手动处理的场景，可以使用 Propagators API。

默认传播器使用 W3C TraceContext 规范，将 ID 嵌入 HTTP 头中：

```text
<version>-<trace-id>-<parent-id>-<trace-flags>
```

示例头部值：

```text
00-a0892f3577b34da6a3ce929d0e0e4736-f03067aa0ba902b7-01
```

字段说明：

| 字段 | 描述 |
|---|---|
| `version` | 规范版本，当前固定为 `00` |
| `trace-id` | 16 字节的追踪标识符（32 位十六进制字符串） |
| `parent-id` | 8 字节的父 span 标识符（16 位十六进制字符串） |
| `trace-flags` | 追踪标志，例如采样标志（`01` 表示已采样） |

---

## 各信号类型中的应用

### Traces（追踪）

下游 span 通过提取 `traceparent` 头并将其注入到本地 context 中，与上游调用关联起来。这使得多个调用在 Jaeger 等后端中作为单个 trace 的 span 可见。

**工作流程：**
1. 上游服务在发出 HTTP 请求时，将当前 context 中的 trace ID 和 span ID **注入（inject）** 到请求头中。
2. 下游服务在接收请求时，从请求头中**提取（extract）** trace ID 和 span ID，并将其设置为当前 context。
3. 下游服务基于提取到的 context 创建子 span，从而形成完整的调用链路。

### Logs（日志）

SDK 会自动将 trace ID 和 span ID 注入日志记录中，让你能够将日志与其父 span 关联起来，并跨服务边界进行关联。这样，当出现问题时，可以通过日志快速定位到对应的 trace。

### Metrics（指标）

Context 允许你按因果链对测量值进行切片分析。

示例：`GET /product` 响应时间按上游调用方分解：

| 调用路径 | 调用次数/秒 | 平均响应时间 |
|---|---|---|
| `* > GET /product` | 370 | 300ms |
| `POST /cart/add > GET /product` | 330 | 130ms |
| `GET /checkout > GET /product` | 40 | 1703ms |

通过上表可以看出，虽然整体 `GET /product` 的平均响应时间为 300ms，但从 `GET /checkout` 发起的调用平均响应时间高达 1703ms，这表明结账流程中存在严重的性能问题，而这一问题在没有 context 传播的情况下很难被发现。

---

## 自定义 Context 传播

当没有库支持时，可以通过 Propagators API 手动实现：

### 发送方（Sender）

**注入（Inject）** context 到载体（carrier）中，例如 HTTP 请求头。

```python
# 示例：手动注入 context 到 HTTP 请求头（Python）
from opentelemetry import propagate

headers = {}
propagate.inject(headers)
# headers 现在包含 'traceparent' 等传播头
```

### 接收方（Receiver）

在处理之前，从同一载体中**提取（Extract）** context。

```python
# 示例：手动从 HTTP 请求头提取 context（Python）
from opentelemetry import propagate

context = propagate.extract(request.headers)
# 使用提取的 context 创建 span
with tracer.start_as_current_span("my-span", context=context):
    # 处理请求
    pass
```

### 注意事项

对于没有专用元数据字段的协议，context 仍然可以传播，但必须在数据处理之前移除提取的值，以避免未定义行为。

### 语言特定教程

以下语言提供了手动 context 传播的分步教程：

- Erlang
- JavaScript
- PHP
- Python

---

## 安全注意事项

### 来自外部/不可信来源的传入 context

伪造的 trace 头可能会操纵追踪数据或利用解析漏洞。对于来自外部或不可信来源的 context，应考虑：

- **忽略**外部来源的 context，不建立父子关系。
- **清理（Sanitize）** 传入的 context 值，防止注入攻击。
- 在边界处配置传播器，对公网入口的请求不提取外部 context。

### 传出给外部服务的 context

Trace ID 和 span ID 可能会暴露内部架构信息。应配置传播器以在以下情况下抑制 context 的传出：

- **公开面向的端点**（面向终端用户的 API）
- **第三方服务**（外部合作伙伴、第三方 SaaS 等）

```yaml
# 示例配置：对特定出站请求禁用 context 传播（概念示意）
propagators:
  outbound:
    suppress_for:
      - "external-api.example.com"
      - "third-party-service.io"
```

### Baggage（行李）安全

**Baggage** 在服务边界之间传播任意键值对。

> **重要警告**：避免将敏感信息（如用户凭据、API 密钥或个人可识别信息 PII）放入 baggage 中，因为这些信息可能被记录或转发给不可信服务。

Baggage 的潜在风险：

| 风险类型 | 描述 |
|---|---|
| 数据泄露 | Baggage 内容可能被中间服务记录到日志中 |
| 信息暴露 | 不可信的下游服务可能读取 baggage 中的敏感数据 |
| 数据篡改 | 不可信的上游来源可能注入恶意 baggage 值 |

---

## 语言 SDK 支持

Context 传播在以下语言 SDK 中受支持：

| 语言 | 支持状态 |
|---|---|
| C++ | 支持 |
| .NET | 支持（文档待完善，欢迎贡献） |
| Erlang | 支持 |
| Go | 支持 |
| Java | 支持 |
| JavaScript | 支持 |
| PHP | 支持 |
| Python | 支持 |
| Ruby | 支持 |
| Rust | 支持（文档待完善，欢迎贡献） |
| Swift | 支持（文档待完善，欢迎贡献） |

> 注意：`.NET`、`Rust` 和 `Swift` 的文档目前缺失，欢迎社区贡献。

---

## 延伸阅读

- [Context 规范](https://opentelemetry.io/docs/specs/otel/context/) — OpenTelemetry 官方 Context 规范文档，详细描述了 Context 的数据模型和 API 语义。
- [W3C TraceContext 规范](https://www.w3.org/TR/trace-context/) — 定义了 `traceparent` 和 `tracestate` HTTP 头的标准格式。
- [Baggage 规范](https://opentelemetry.io/docs/specs/otel/baggage/) — OpenTelemetry Baggage API 的详细规范。
