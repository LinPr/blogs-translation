# Configuration Best Practices

本文档汇总了 Envoy 官方推荐的配置最佳实践，涵盖边缘代理（Edge Proxy / L1）与内部二级代理（Level Two Proxy / L2）两种典型部署场景。Envoy 的默认参数针对服务网格（Service Mesh）场景优化，在作为边缘代理或多层代理内节点使用时，必须根据实际拓扑对关键参数进行显式调整，以保证安全性、稳定性与性能。

---

## 边缘代理（Edge Proxy）最佳实践

边缘代理直接暴露于外部流量，需要比内部代理更严格的配置。以下内容来源于 Envoy 官方文档中的 Edge 最佳实践页面。

### TCP 代理基础要求

即使只做 TCP 透传，边缘代理也应满足以下最低要求：

- **限制 Admin 端点访问**：将 admin 接口绑定到回环地址（`127.0.0.1`），避免从外部网络直接访问管理 API，防止配置泄露或被恶意操控。
- **配置 Overload Manager**：启用过载管理器，对堆内存使用进行监控，在资源不足时主动采取限流或停止接受新请求等保护动作。
- **设置监听器和集群的缓冲区上限**：建议将 listener 和 cluster 的缓冲区均限制为 **32 KiB**，防止单个连接占用过多内存资源。

### HTTP 代理额外要求

在 TCP 要求基础上，HTTP 代理还需要关注以下配置项：

#### 1. `use_remote_address: true`

启用此项后，Envoy 会将客户端的真实 IP 作为远端地址来源，而不是信任从外部客户端传入的 `X-Forwarded-For` 等头部字段。这可以防止外部恶意客户端伪造内部 IP 地址欺骗上游服务。

#### 2. 连接与流超时（Timeouts）

必须显式配置连接级别和流级别的超时，避免空闲连接长期占用资源：

```yaml
common_http_protocol_options:
  idle_timeout: 3600s           # 连接空闲超时
stream_idle_timeout: 300s        # 流空闲超时（长连接/流式请求需禁用）
request_timeout: 300s            # 请求总超时（长连接/流式请求需禁用）
```

路由级别超时（同样需对长连接/流式请求禁用）：

```yaml
timeout: 15s
idle_timeout: 15s
```

> **注意**：对于长连接（long-lived connections）和流式请求（streaming requests），必须禁用 `stream_idle_timeout`、`request_timeout` 以及路由级别的 `timeout` 和 `idle_timeout`，否则会导致正常的长期请求被强制中断。

#### 3. HTTP/2 并发流与窗口大小

```yaml
http2_protocol_options:
  max_concurrent_streams: 100          # 单连接最大并发流数
  initial_stream_window_size: 65536    # 初始流窗口：64 KiB
  initial_connection_window_size: 1048576  # 初始连接窗口：1 MiB
```

限制并发流数量（建议 100）是防止单个 HTTP/2 连接被滥用的重要手段。

#### 4. `headers_with_underscores_action: REJECT_REQUEST`

部分上游服务（如 Python/CGI 框架）会将 HTTP header 名称中的连字符（`-`）与下划线（`_`）视为等价。攻击者可通过发送带下划线的 header 绕过安全检查（例如 `X_Forwarded_For` 绕过对 `X-Forwarded-For` 的过滤）。将此项设置为 `REJECT_REQUEST` 可在边缘直接拒绝包含下划线 header 的请求，保护上游服务。

#### 5. 监听器与全局下游连接数限制

通过 `layered_runtime` 配置监听器连接数上限与全局下游连接数上限：

```yaml
layered_runtime:
  layers:
  - name: static_layer_0
    static_layer:
      envoy:
        resource_limits:
          listener:
            example_listener_name:
              connection_limit: 10000
        overload:
          global_downstream_max_connections: 50000
```

---

### 路径规范化（Path Normalization）

当使用基于路径的路由（path-based routing）或 RBAC 访问控制时，**强烈建议启用路径规范化**，以防止路径混淆攻击（path confusion vulnerabilities）——即不同组件对同一路径字符串的解释不一致，导致安全绕过。

#### 推荐配置

```yaml
normalize_path: true
merge_slashes: true
path_with_escaped_slashes_action: UNESCAPE_AND_REDIRECT  # 根据客户端类型选择
```

#### `path_with_escaped_slashes_action` 选项说明

| 客户端类型 | 推荐设置 |
|---|---|
| gRPC 或严格符合 RFC 3986 的客户端 | `REJECT_REQUEST` |
| 浏览器（支持重定向） | `UNESCAPE_AND_REDIRECT` |
| 不符合 RFC 3986 的服务端 | `KEEP_UNCHANGED` |
| 上游服务将转义/非转义斜杠视为等价 | `UNESCAPE_AND_FORWARD` |

> **警告**：`UNESCAPE_AND_FORWARD` 可能会增加路径混淆漏洞的风险，尤其是当中间件基于路径进行访问控制时，应谨慎使用。

---

### Overload Manager 完整配置示例

以下为 Google VRP（漏洞赏金）项目中使用的 Overload Manager 配置参考：

```yaml
overload_manager:
  refresh_interval: 0.25s
  resource_monitors:
  - name: "envoy.resource_monitors.fixed_heap"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.fixed_heap.v3.FixedHeapConfig
      max_heap_size_bytes: 2147483648  # 2 GiB（需根据实际系统调整）
  actions:
  - name: "envoy.overload_actions.shrink_heap"
    triggers:
    - name: "envoy.resource_monitors.fixed_heap"
      threshold:
        value: 0.95
  - name: "envoy.overload_actions.stop_accepting_requests"
    triggers:
    - name: "envoy.resource_monitors.fixed_heap"
      threshold:
        value: 0.98
```

- 当堆内存使用率达到 **95%** 时，触发堆收缩（shrink heap）动作。
- 当堆内存使用率达到 **98%** 时，停止接受新请求（stop accepting requests），防止 OOM 崩溃。

> `max_heap_size_bytes` 中标注有 TODO，提醒用户根据实际系统容量进行调整，切勿直接照搬。

---

### Admin 端点安全配置

```yaml
admin:
  address:
    socket_address:
      address: 127.0.0.1  # 绑定到回环地址，禁止外部访问
      port_value: 9090
```

将 admin 绑定到 `127.0.0.1` 而非 `0.0.0.0`，是防止管理接口被外部直接访问的关键措施。

---

### HttpConnectionManager 核心配置汇总

```yaml
use_remote_address: true
normalize_path: true
merge_slashes: true
path_with_escaped_slashes_action: UNESCAPE_AND_REDIRECT
common_http_protocol_options:
  idle_timeout: 3600s
  headers_with_underscores_action: REJECT_REQUEST
http2_protocol_options:
  max_concurrent_streams: 100
  initial_stream_window_size: 65536    # 64 KiB
  initial_connection_window_size: 1048576  # 1 MiB
stream_idle_timeout: 300s   # 长连接/流式请求需禁用
request_timeout: 300s       # 长连接/流式请求需禁用
```

---

## 二级代理（Level Two Proxy）最佳实践

在多层代理拓扑（multi-level deployment）中，L2（内部）代理与 L1（边缘）代理之间存在本质差异，需要专门的配置调整。

### 多层拓扑的问题背景

在典型的两层代理架构中：

```
外部客户端 → L1 边缘代理 → L2 内部代理 → 上游服务
```

L1 与 L2 之间通常维护着**多路复用的共享连接**（multiplexed upstream connections），这些连接同时承载多个客户端的请求流（streams）。

**问题**：Envoy 1.11.1 引入了一项安全加固措施：当收到无效 HTTP 请求时，默认会**重置整个连接**（connection reset）。这在边缘代理场景下是合理的，但在 L2 场景中会造成严重的附带损害：

- 若 L1 将一个无效请求转发给 L2，L2 默认行为会关闭整个 HTTP/2 连接；
- 该连接上承载的**所有其他客户端的流**也会随之被中断，即使这些请求本身是合法的；
- 恶意攻击者若了解 L1 的验证逻辑，可故意构造能通过 L1 但被 L2 认为无效的请求，大量发送以造成大范围服务中断（DoS 放大攻击）。

### 核心解决方案：`stream_error_on_invalid_http_message`

**适用版本**：Envoy v1.11.1 及以上。

在 L2 实例的 `HttpConnectionManager` 配置中，将此参数设置为 `true`：

```yaml
stream_error_on_invalid_http_message: true
```

**效果**：无效请求仅在**流（stream）级别**失败并重置，不会影响同一连接上的其他流，从根本上消除了上述附带损害问题。

### HTTP/1.1 的影响

虽然 HTTP/1.1 不支持多路复用，但此配置同样有益：

- **未设置**（默认）：收到无效 HTTP/1.1 请求时，整个连接被重置，连接无法复用。
- **设置为 `true`**：连接在处理完错误请求后仍然存活，可继续被复用，减少连接重建开销。

### 设计原则说明

| 代理层级 | 推荐行为 | 原因 |
|---|---|---|
| L1 边缘代理 | 保持默认（连接级重置） | 对外部恶意请求采取严格措施是正确的安全策略 |
| L2 内部代理 | 设置 `stream_error_on_invalid_http_message: true` | 内部连接是共享的，连接级重置会造成无辜客户端受损 |

此配置**不适用于 L1 边缘代理**——边缘层的严格连接重置是有意为之的安全措施，不应修改。

---

## 配置对比：边缘代理 vs 二级代理

| 配置项 | 边缘代理（L1） | 二级代理（L2） |
|---|---|---|
| `use_remote_address` | `true` | 通常 `false` 或按需设置 |
| `stream_error_on_invalid_http_message` | 默认（`false`）| `true` |
| 连接超时 | 需显式配置 | 按需配置 |
| 路径规范化 | 强烈推荐 | 视情况而定 |
| `headers_with_underscores_action` | `REJECT_REQUEST` | 视上游情况 |
| Admin 访问限制 | 必须（绑定 `127.0.0.1`） | 必须 |
| Overload Manager | 必须配置 | 推荐配置 |

---

## 重要注意事项汇总

1. **长连接与流式请求**：`stream_idle_timeout`、`request_timeout`，以及路由级别的 `timeout` 和 `idle_timeout`，对于 WebSocket、gRPC 流、SSE 等长连接场景**必须禁用**（设置为 `0` 或不设置）。

2. **堆内存阈值调整**：Overload Manager 中的 `max_heap_size_bytes` 示例值（2 GiB）仅为参考，需根据实际部署环境的内存配置进行调整。

3. **路径混淆防御**：使用路径路由或 RBAC 时，路径规范化（`normalize_path`、`merge_slashes`）是防御路径混淆攻击的必要手段，不可忽视。

4. **版本要求**：`stream_error_on_invalid_http_message` 参数需要 Envoy v1.11.1 或更高版本。

5. **Envoy 默认值面向服务网格**：所有边缘代理的安全加固配置均需**显式声明**，不能依赖默认值。

---

## 相关主题

- [Envoy 边缘代理最佳实践（官方文档）](https://www.envoyproxy.io/docs/envoy/latest/configuration/best_practices/edge)
- [Envoy 二级代理最佳实践（官方文档）](https://www.envoyproxy.io/docs/envoy/latest/configuration/best_practices/level_two)
- [HttpConnectionManager 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [Overload Manager 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/overload_manager/overload_manager)
- [路径归一化（Path Normalization）文档](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/filters/http/router/v3/router.proto)
- [HTTP/2 协议选项](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto#envoy-v3-api-msg-config-core-v3-http2protocoloptions)
- [Admin 接口配置](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Listener 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listeners)
- [安全配置最佳实践](https://www.envoyproxy.io/docs/envoy/latest/configuration/best_practices/local_reply)
