# FAQ - Configuration

本文档汇总了 Envoy 官方文档中配置类常见问题的核心知识点，涵盖超时（Timeouts）、链路追踪（Tracing）、SNI、区域感知路由（Zone-aware Routing）、流控（Flow Control）以及配置弃用（Deprecation）六个主题。每个主题均包含工作原理、配置示例和最佳实践，帮助运维和开发人员快速定位并解决配置问题。

---

## Timeouts（超时配置）

超时配置是 Envoy 中最复杂也最容易出错的部分之一。超时分布在多个层次：连接层、HTTP 流层、路由层以及 TCP 层，需要根据业务场景合理组合使用。

### HTTP/gRPC 连接级超时

**idle_timeout**（`common_http_protocol_options`）

- 触发条件：在 HTTP 层没有活跃请求/流时计时。与 TCP keepalive 互相独立，两者不能互相替代。
- 默认值：**1 小时**。
- 对于 HTTP/2，达到 idle timeout 后会触发连接排空（drain）序列，再关闭连接。
- 下行（downstream）通过 HCM（HttpConnectionManager）的 `common_http_protocol_options` 配置；上行（upstream）通过 cluster 的 `typed_extension_protocol_options` 配置。

**max_connection_duration**（`common_http_protocol_options`）

- 从连接建立起计时，到期后连接被排空并关闭。
- 默认值：**0（无限制）**。
- 适用场景：边缘代理连接池，防止连接过于"黏性"，提升负载均衡效果。
- 支持 `max_connection_duration_jitter`（仅下行）抖动配置，防止大量连接同时重连（thundering herd）。

**drain_timeout**（HTTP Connection Manager）

- HTTP/2 场景下，介于第一个 GOAWAY 帧（携带最大 stream ID）与最终 GOAWAY 帧之间的宽限时间。
- 默认值：**5000ms**。宽限期内仍接受新 stream；最终 GOAWAY 后拒绝新 stream。
- 支持 `drain_timeout_jitter` 抖动，分散同时排空的连接触发最终 GOAWAY 的时机。

### HTTP/gRPC 流级超时

| 超时字段 | 默认值 | 说明 |
|---|---|---|
| `request_timeout` | 禁用 | 整个请求体接收完成的超时；不兼容流式请求，仅配合 buffer filter 使用 |
| `request_headers_timeout` | 禁用 | 仅针对请求头接收阶段，防止空流积压 |
| `stream_idle_timeout` | **5 分钟** | 上下行均无活动时触发；**强烈建议对所有请求启用** |
| `max_stream_duration` | 无 | 流的绝对生命周期上限；与 `request_timeout` 不同，响应头到达后仍继续计时 |

### 路由级超时

- **`timeout`**：等待完整上游响应的超时，从下游请求完全接收后开始计时。默认 **15 秒**。流式响应**必须**将其设为 `0` 以禁用。
- **`idle_timeout`**：路由级别对 HCM `stream_idle_timeout` 的覆盖。
- **`per_try_timeout`**：每次重试尝试的超时，仅在响应数据到达下游之前生效。
- **`per_try_idle_timeout`**：确保每次重试尝试持续有进展，防止重试卡死。
- **`MaxStreamDuration` proto**：路由级别覆盖 HCM 的 `max_stream_duration`；还可控制 grpc-timeout 头的偏移量。

> **关键交互**：`timeout` 会在收到响应头后被解除（disarmed），因此对于流式响应，官方建议禁用 `timeout`，改用 `max_stream_duration` 或 `idle_timeout`。

### TCP 超时

- **`connect_timeout`**（cluster）：建立上游 TCP 连接（含 TLS 握手）的超时。默认 **5 秒**。
- **TCP proxy `idle_timeout`**：上下行均无活动。默认 **1 小时**。
- **TCP 协议 `idle_timeout`**（`TcpProtocolOptions`）：针对连接池中未关联下游连接的上游连接。默认 **10 分钟**；设为 `0` 禁用。

### Transport Socket 超时

- **`transport_socket_connect_timeout`**（filter chain）：TCP 连接建立后，允许下游客户端完成 TLS/ALTS 握手的时间。

### Scaled Timeouts（Overload Manager 动态缩减）

在高负载场景下，Overload Manager 可根据资源监控（如堆内存大小）动态缩短超时。`reduce_timeouts` overload action 会将支持的计时器（如 `HTTP_DOWNSTREAM_CONNECTION_IDLE`）在超过 `scaling_threshold` 后缩减至 `min_timeout`。

### 超时配置最佳实践

- 流式 API：禁用路由 `timeout`（设为 `0`），依赖 `idle_timeout` 或 `max_stream_duration`。
- 所有请求：启用 `stream_idle_timeout` 防御无响应对端。
- 使用动态 DNS 的上游：设置 `max_connection_duration` 强制定期重连，拾取新解析的地址。
- 大型连接池同时建立时：使用抖动字段（jitter）避免重连风暴。

---

## Tracing（链路追踪）

Envoy 的链路追踪配置相对简洁，官方 FAQ 页面指向两个核心资源：

1. **架构概览**（arch-overview-tracing）：提供链路追踪的概念性背景，解释 Envoy 如何在请求链路中传播 trace context、生成 span 以及与外部追踪后端集成。
2. **沙盒示例**（sandboxes）：演示多种追踪提供方（如 Zipkin、Jaeger、OpenTelemetry）的完整配置示例。

> **注意**：Tracing 配置本身在 HCM 的 `tracing` 字段中完成，需结合具体追踪后端（provider）的配置。详细的 provider 配置请参考对应扩展文档。

---

## SNI（服务器名称指示）

SNI（Server Name Indication）允许单个 TLS 监听器根据客户端请求的域名选择不同的证书，实现多域名共享同一端口。

### 核心要求

**SNI 仅支持 v3 配置/API。**

### 下行 SNI（Listener 配置）

**必要条件**：监听器上必须存在 `tls_inspector` listener filter，否则 Envoy 无法从连接中检测 SNI 值。

```yaml
listener_filters:
- name: "envoy.filters.listener.tls_inspector"
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector
```

SNI 路由通过 `filter_chain_match.server_names` 驱动。每个 filter chain 声明其处理的域名，匹配的 chain 通过 `transport_socket` 提供对应的 TLS 证书：

```yaml
filter_chains:
- filter_chain_match:
    server_names: ["example.com", "www.example.com"]
  transport_socket:
    name: envoy.transport_sockets.tls
    typed_config:
      "@type": ...DownstreamTlsContext
      common_tls_context:
        tls_certificates:
        - certificate_chain: { filename: "example_com_cert.pem" }
          private_key: { filename: "example_com_key.pem" }
- filter_chain_match:
    server_names: ["api.example.com"]
  transport_socket:
    name: envoy.transport_sockets.tls
    typed_config:
      "@type": ...DownstreamTlsContext
      common_tls_context:
        tls_certificates:
        - certificate_chain: { filename: "api_example_com_cert.pem" }
          private_key: { filename: "api_example_com_key.pem" }
```

**关键概念**：
- 单个监听器端口可托管多个 filter chain，每个 chain 匹配不同的 SNI 值。
- `server_names` 接受列表（每个 chain 多个域名）或单个字符串。
- 每个 chain 独立配置其证书、网络过滤器和路由规则。

### 上行 SNI（Cluster 配置）

对于上游侧的 SNI——控制 Envoy 连接后端时提供的服务器名——需要在 cluster 的 `transport_socket` 中配置 `UpstreamTlsContext`，设置 `sni` 字段以及相应的证书验证规则。详细配置参考官方安全快速入门指南（securing quick-start guide）。

---

## Zone-Aware Routing（区域感知路由）

区域感知路由将流量优先转发至与源服务相同可用区（zone）的端点，从而降低跨区延迟和费用。

### 源服务 Envoy 配置要求

需要同时满足三个条件：

**1. 服务区域标志**

启动 Envoy 时通过 `--service-zone` 标志指定当前主机所在区域。

**2. EDS cluster 类型**

源服务和目标服务的 cluster 都必须使用 EDS（Endpoint Discovery Service）类型。

**3. 本地 cluster 名称**

cluster manager 必须通过 `local_cluster_name` 标识哪个 cluster 是"本地"cluster：

```yaml
cluster_manager:
  local_cluster_name: cluster_a
static_resources:
  clusters:
  - name: cluster_a
    type: EDS
    eds_cluster_config: ...
  - name: cluster_b
    type: EDS
    eds_cluster_config: ...
```

### 目标服务要求

目标服务上运行 Envoy 是可选的，但**每个目标端点必须在服务发现中注册时携带 locality 数据**：

```yaml
locality:
  zone: us-east-1d
```

EDS 响应中缺少 zone 信息，区域感知路由将无法工作。

### 基础设施前提条件

即使配置正确，区域感知路由仍有若干前提条件（在架构概览中单独说明），配置本身是必要条件但不充分。例如，每个区域的端点数量比例需达到一定阈值，路由才会真正"局限"在本区域。

### 验证方式

通过监控**每区域 cluster 统计指标**（`cluster_manager.cluster.<name>.<zone>.*`）来确认跨区流量是否发生，验证区域感知路由是否实际生效。

---

## Flow Control（流量控制）

流量控制（Flow Control）处理的是 Envoy 在缓冲请求/响应体时遇到的大小限制问题，主要影响需要完整缓冲 body 的非流式 L7 过滤器。

### 问题场景

非流式 L7 过滤器（如 transcoder、buffer filter）需要将请求/响应体完整缓冲到内存中，如果 body 超出限制：

- **请求体过大** → Envoy 返回 `413`，并递增 `downstream_rq_too_large` 计数器。
- **响应体过大** → 递增 `rs_too_large` 计数器，然后要么在流中途丢弃，要么返回 `500`。

### 三个核心配置项

| 配置项 | 作用范围 | 效果 |
|---|---|---|
| `listener.per_connection_buffer_limit_bytes` | 下行（Downstream） | 控制每次 `read()` 调用读取的原始字节数 + Envoy 与下行之间的用户空间缓冲区 |
| `cluster.per_connection_buffer_limit_bytes` | 上行（Upstream） | 同上，但针对上游方向 |
| `http2_protocol_options.initial_stream_window_size` | HTTP/2 L7 | 多路复用 HTTP/2 和 HTTP/3 的每流缓冲限制 |

### 关键行为

- Listener 限制会传播到 `HttpConnectionManager`，对 HTTP/1.1 充当每流 L7 缓冲上限。
- 对于 HTTP/2 和 HTTP/3，由于多个流共享一个连接，L4 和 L7 限制可以独立调整。
- 当路由上所有 L7 过滤器都是流式处理时，Envoy 可以代理任意大小的 body——限制只在过滤器需要完整缓冲 body 时才会触发。
- 实践中，通常只需要修改 `listener.per_connection_buffer_limit_bytes`。

### 配置示例

```yaml
static_resources:
  listeners:
    per_connection_buffer_limit_bytes: 1024
    filter_chains:
      filters:
        typed_config:
          http2_protocol_options:
            initial_stream_window_size: 65535
  clusters:
    name: cluster_0
    per_connection_buffer_limit_bytes: 1024
```

> `initial_stream_window_size` 的值 `65535` 是 HTTP/2 规范规定的默认最小值；对于有大型流式负载的场景，应适当调大。

---

## Deprecation（配置弃用机制）

### 弃用策略基础

弃用可以在任何时间点发生，前提是存在替代方案。每个被弃用的字段都会直接在 API proto 中添加注解，并记录在版本历史中。

### 两阶段生命周期

**阶段一：警告期（弃用后 3 个月内）**

- 使用被弃用字段会记录警告日志。
- 递增 `deprecated_feature_use` runtime 计数器（位于 `/configuration/operations/runtime`）。
- 配置仍然正常生效。

**阶段二：默认致命（3 个月后）**

- 字段被标注为 `fatal-by-default`。
- 使用该字段被视为无效配置，Envoy 将拒绝加载。
- 可通过 runtime 覆盖标志（`config-runtime-deprecation`）临时重新启用，作为迁移窗口的应急手段。

### 关键概念

- `deprecated_feature_use` 计数器可追踪已暴露的弃用使用量，帮助评估迁移优先级。
- Runtime 覆盖标志提供了一个"逃生通道"，在字段进入 fatal 阶段后仍可临时恢复——但这**只是临时措施**，不是永久方案。
- 该机制完全由 runtime 标志驱动，无需修改 YAML/JSON 配置文件本身。

### 实践建议

- 3 个月窗口是硬性时钟，一旦字段进入 `fatal-by-default` 状态，唯一不破坏性的路径是：
  1. 迁移到替代字段（推荐），或
  2. 通过 runtime 配置临时重新启用（仅作过渡）。
- 建议在升级 Envoy 版本时，主动检查 `deprecated_feature_use` 计数器，提前规划迁移。

---

## 相关主题

- [Envoy 架构概览 - 链路追踪](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/tracing)
- [Envoy 架构概览 - 区域感知负载均衡](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/zone_aware)
- [Envoy 安全快速入门（TLS/SNI 上行配置）](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/securing)
- [Envoy Operations - Runtime 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/runtime)
- [Envoy Overload Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/overload_manager/overload_manager)
- [HttpConnectionManager 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [Cluster 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster)
- [FAQ - 构建（Build）](https://www.envoyproxy.io/docs/envoy/latest/faq/build/binaries)
- [FAQ - 调试（Debugging）](https://www.envoyproxy.io/docs/envoy/latest/faq/debugging/why_is_envoy_sending_internal_responses)
