# Other Features

本章介绍 Envoy 的四项高级特性：**Internal Listener（内部监听器）**、**Rate Limit（限流服务）**、**Wasm（WebAssembly 运行时）** 和 **Reverse Tunnel（反向隧道）**。这些特性涵盖了 Envoy 在流量路由扩展、全局限流决策、动态插件执行以及 NAT 穿透等场景下的核心能力，是构建复杂代理拓扑和可扩展服务网格的重要基础。

---

## Internal Listener（内部监听器）

### 概念

Internal Listener（内部监听器）是一种**用户态 socket 机制**，允许 Envoy 在不经过操作系统网络栈的情况下，将上游集群的 TCP 流直接连接到某个监听器。这与普通的 TCP 连接不同——连接完全在进程内完成，避免了系统调用和内核协议栈开销。

### 工作原理

实现内部监听器需要三个组件协同工作：

1. **Bootstrap 扩展（客户端连接工厂）**
   注册 `extensions.bootstrap.internal_listener`，为 Envoy 进程提供内部连接能力。

2. **Internal Listener 定义**
   监听器配置中使用 `internal_listener: {}` 标记，并指定一个名称供上游集群引用。

3. **上游集群端点配置**
   集群端点使用 `envoy_internal_address.server_listener_name` 字段，指向上述监听器的名称。

### Internal Upstream Transport（内部上游传输）

这是一个可选扩展（`extensions.transport_sockets.internal_upstream`），用于在下游监听器和内部监听器之间通过用户态 socket 传递**过滤器状态（filter state）**或**资源元数据（resource metadata）**。

统计指标：
| 指标名 | 类型 | 含义 |
|--------|------|------|
| `no_metadata` | Counter | 从导入位置未找到元数据 key 时递增 |

### 端点去重（Endpoint Disambiguation）

当一个集群中多个端点引用同一个内部监听器时，需要用 `endpoint_id` 字段结合监听器名称来唯一标识连接池中的每个端点。推荐的 `endpoint_id` 取值：
- 主机元数据的哈希值
- 隧道场景下的实际目标地址

### 典型使用场景

1. **简单链式代理（Simple Chaining）**
   将两个 TCP Proxy 串联，通过内部监听器在端口之间转发连接。

2. **HTTP GET 封装进 CONNECT 隧道**
   由于 HTTP Connection Manager 无法直接将 GET 请求代理到上游 HTTP CONNECT 请求中，需要通过内部监听器配合 TCP Proxy 的隧道配置来实现。

3. **CONNECT 解封装**
   使用两层叠加的 HTTP Connection Manager：第一层从 CONNECT 中提取 TCP 流，第二层解析内部的 GET 请求。

---

## Rate Limit（限流服务）

### 概念

Envoy 支持两种限流机制：**全局限流服务（Rate Limit Service，RLS）** 和 **限流配额服务（Rate Limit Quota Service，RLQS）**，分别对应不同的使用场景和设计目标。

### Rate Limit Service（全局限流服务）

全局限流服务用于在集群范围内做出限流决策，确保分布式部署中各节点的限流策略保持一致。

- **配置参考**：`config/ratelimit/v3/rls.proto`（v3 API）
- **通信协议**：Envoy 通过 gRPC 与限流服务通信，IDL 定义在 `rls.proto`
- **参考实现**：[github.com/envoyproxy/ratelimit](https://github.com/envoyproxy/ratelimit)

> **重要说明**：如果未配置限流服务，Envoy 将使用内置的 "null" 服务，该服务对所有请求始终返回 OK（即不做任何限流）。这在生产环境中需要特别注意。

### Rate Limit Quota Service（限流配额服务）

配额服务是一种基于 bucket（桶）的限流机制。Envoy 对每个入站请求获取限流配额分配，而不是逐请求做放行/拒绝决策。

- **配置参考**：`extensions/filters/http/rate_limit_quota/v3/rate_limit_quota.proto`
- **gRPC IDL**：`service/rate_limit_quota/v3/rlqs.proto`
- **兼容云服务**：目前可与 Google Cloud Rate Limit Service 配合使用
- **开源实现**：目前**暂无**开源参考实现

#### 容错行为

当配额服务不可达时，Envoy 会按照 filter proto 中配置的 `no_assignment_behavior` 进行降级处理，避免因服务中断导致所有请求被阻断。

### 两者的关键区别

| 维度 | Rate Limit Service | Rate Limit Quota Service |
|------|-------------------|--------------------------|
| 决策粒度 | 逐请求放行/拒绝 | 基于 bucket 的配额分配 |
| 容错机制 | 无服务时全部放行 | 可配置 `no_assignment_behavior` |
| 开源实现 | 有（envoyproxy/ratelimit）| 暂无 |
| 适用场景 | 全局统一限流 | 配额管理、多租户场景 |

---

## Wasm（WebAssembly 运行时）

### 概念

Envoy 支持通过 WebAssembly（Wasm）扩展其功能，允许开发者使用多种编程语言编写自定义过滤器逻辑，并在运行时动态加载。Wasm 插件在沙箱环境中执行，与宿主进程隔离，具备良好的安全性。

### 支持的运行时

Envoy 内置四种 Wasm 运行时：

| 运行时名称 | 描述 |
|-----------|------|
| `envoy.wasm.runtime.v8` | 基于 V8 引擎的运行时 |
| `envoy.wasm.runtime.wamr` | WASM Micro-Runtime（WAMR） |
| `envoy.wasm.runtime.wasmtime` | Wasmtime 运行时 |
| `envoy.wasm.runtime.null` | 直接链接到 Envoy 二进制的已编译模块 |

> **注意**：WAMR 和 Wasmtime **未内置**在标准 Envoy 发行镜像中，需要单独包含。如果使用官方镜像，仅 V8 和 null 运行时可直接使用。

### null 运行时的设计意图

`null` 运行时允许将 Wasm 模块直接编译链接到 Envoy 二进制中，绕过运行时解释开销，适用于性能敏感场景或需要静态部署的环境。

### 统计指标

Envoy 为 Wasm 运行时暴露以下统计指标（`<runtime>` 替换为具体运行时名称，如 `v8`）：

| 指标名 | 类型 | 含义 |
|--------|------|------|
| `wasm.<runtime>.created` | Counter | 已创建的执行实例总数 |
| `wasm.<runtime>.active` | Gauge | 当前活跃的执行实例数 |
| `wasm.wasm_vm_count` | Gauge | 进程范围内所有运行时的活跃 Wasm VM 总数 |

---

## Reverse Tunnel（反向隧道）

### 概念

反向隧道（Reverse Tunnel）颠覆了传统的连接模型：下游（initiator）主动向上游（responder）建立持久 TCP 连接，并保持这些连接供复用。这使得上游能够通过这些已建立的隧道，向原本无法直接访问（位于 NAT 或防火墙后面）的下游服务发送请求。

**核心价值**：解决 NAT 穿透问题——让上游可以主动向下游发送请求，即使下游没有公网可达地址。

### 必需的扩展组件

| 组件 | 角色 | 说明 |
|------|------|------|
| Downstream socket interface | Initiator（发起方）Bootstrap 扩展 | 下游 Envoy 注册 |
| Upstream socket interface | Responder（响应方）Bootstrap 扩展 | 上游 Envoy 注册 |
| Reverse tunnel network filter | Responder 网络过滤器 | 握手验证 |
| Reverse connection cluster | Responder 集群配置 | 通过隧道路由流量 |

> **重要约束**：反向连接**仅支持 HTTP/2**。

### Initiator（下游发起方）配置

#### Bootstrap 扩展

```yaml
- name: envoy.bootstrap.reverse_tunnel.downstream_socket_interface
  typed_config:
    "@type": >-
      type.googleapis.com/envoy.extensions.bootstrap.reverse_tunnel.downstream_socket_interface.v3.DownstreamReverseConnectionSocketInterface
    stat_prefix: "downstream_reverse_connection"
```

#### 反向隧道监听器地址格式

监听器地址使用特殊的 `rc://` 格式编码连接元数据：

```yaml
address:
  socket_address:
    address: "rc://downstream-node:downstream-cluster:downstream-tenant@upstream-cluster:1"
    port_value: 0
    resolver_name: "envoy.resolvers.reverse_connection"
```

**格式说明**：`rc://src_node_id:src_cluster_id:src_tenant_id@remote_cluster:connection_count`

| 字段 | 含义 |
|------|------|
| `src_node_id` | 当前 Envoy 实例的唯一标识符 |
| `src_cluster_id` | 逻辑分组标识（多节点可共享） |
| `src_tenant_id` | 多租户隔离的租户标识 |
| `remote_cluster` | 目标上游集群名称 |
| `connection_count` | **每个已解析端点（host）**的连接数，而非每个集群 |

> **重要**：`connection_count` 是针对每个已解析端点生效的。例如，集群有 2 个端点且 `connection_count: 4`，则总共会建立 **8** 条连接。

#### 多集群支持

```yaml
additional_addresses:
- address:
    socket_address:
      address: "rc://node-1:downstream-cluster:tenant-a@cluster-b:3"
      port_value: 0
```

#### TLS 配置示例

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
    common_tls_context:
      tls_certificates:
      - certificate_chain:
          filename: "/etc/ssl/certs/client-cert.pem"
        private_key:
          filename: "/etc/ssl/private/client-key.pem"
      validation_context:
        filename: "/etc/ssl/certs/ca-cert.pem"
        verify_certificate_spki:
        - "NdQcW/8B5PcygH/5tnDNXeA2WS/2JzV3K1PKz7xQlKo="
      alpn_protocols: ["h2", "http/1.1"]
```

### Responder（上游响应方）配置

#### Bootstrap 扩展

```yaml
- name: envoy.bootstrap.reverse_tunnel.upstream_socket_interface
  typed_config:
    "@type": >-
      type.googleapis.com/envoy.extensions.bootstrap.reverse_tunnel.upstream_socket_interface.v3.UpstreamReverseConnectionSocketInterface
    stat_prefix: "upstream_reverse_connection"
    enable_tenant_isolation: true
```

#### 反向隧道网络过滤器

```yaml
- name: envoy.filters.network.reverse_tunnel
  typed_config:
    "@type": >-
      type.googleapis.com/envoy.extensions.filters.network.reverse_tunnel.v3.ReverseTunnel
    ping_interval: 2s
    auto_close_connections: true
```

#### 反向连接集群

```yaml
- name: reverse_connection_cluster
  connect_timeout: 200s
  lb_policy: CLUSTER_PROVIDED
  cluster_type:
    name: envoy.clusters.reverse_connection
    typed_config:
      "@type": >-
        type.googleapis.com/envoy.extensions.clusters.reverse_connection.v3.ReverseConnectionClusterConfig
      cleanup_interval: 60s
      host_id_format: "%REQ(x-computed-host-id)%"
  typed_extension_protocol_options:
    envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
      "@type": >-
        type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
      explicit_http_config:
        http2_protocol_options: {}
```

### 租户隔离（Tenant Isolation）

启用租户隔离后，Envoy 会按租户对缓存的反向隧道 socket 进行作用域限定。内部标识符拼接格式为 `tenant:cluster:node`。

> **严重警告**：当启用租户隔离时，**所有反向连接集群都必须配置 `tenant_id_format`**，否则 Envoy 将无法启动。

> 请求头中包含 `:` 字符的请求会被拒绝并返回 400，以防止模糊查找。

### Host ID 格式化器

`host_id_format` 使用 Envoy 的格式化系统提取目标节点标识：

| 格式 | 说明 |
|------|------|
| `%REQ(header-name)%` | 从请求头提取 |
| `%DYNAMIC_METADATA(namespace:key)%` | 从动态元数据提取 |
| `%FILTER_STATE(key)%` | 从过滤器状态提取 |

### Egress 监听器中使用 Lua 设置 Host ID

```yaml
- name: envoy.filters.http.lua
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.lua.v3.Lua
    inline_code: |
      function envoy_on_request(request_handle)
        local headers = request_handle:headers()
        local node_id = headers:get("x-node-id")
        local cluster_id = headers:get("x-cluster-id")
        local host_id = ""
        if node_id then
          host_id = node_id
        elseif cluster_id then
          host_id = cluster_id
        else
          return
        end
        headers:add("x-computed-host-id", host_id)
      end
```

### Access Log 事件

反向隧道产生以下访问日志生命周期事件：

**核心事件（Responder 侧）**

| 事件名 | 含义 |
|--------|------|
| `tunnel_setup` | 新的反向隧道已缓存 |
| `socket_handoff` | Socket 已移交给连接池 |
| `tunnel_closed` | 连接已关闭 |
| `http2_keepalive_timeout` | HTTP/2 keepalive 超时 |

**空闲阶段 Ping 事件**

| 事件名 | 含义 |
|--------|------|
| `idle_ping_sent` | 空闲 ping 已发送 |
| `idle_ping_ack` | 收到 ping ACK |
| `idle_ping_miss` | Ping 未收到响应 |
| `idle_ping_timeout` | Ping 超时 |

**Initiator 侧事件**（动态元数据命名空间：`envoy.reverse_tunnel.initiator`）

| 事件名 | 含义 |
|--------|------|
| `handshake_success` | 握手成功 |
| `handshake_failure` | 握手失败 |
| `connection_closed` | 连接关闭 |

### 安全最佳实践

- 为握手验证实现身份认证机制
- 验证下游到上游连接的授权
- 为每个上游集群配置 TLS
- 在适当场景使用证书固定（certificate pinning）

---

## 相关主题

- [Listeners（监听器配置）](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listeners)
- [Clusters（集群配置）](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster)
- [HTTP Connection Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [TCP Proxy Filter](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/network_filters/tcp_proxy_filter)
- [Rate Limit Filter（HTTP）](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/rate_limit_filter)
- [Wasm HTTP Filter](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/wasm_filter)
- [Bootstrap 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/bootstrap)
- [Transport Sockets](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listener_filters/tls_inspector)
- [Access Logging](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/usage)
- [envoyproxy/ratelimit（参考实现）](https://github.com/envoyproxy/ratelimit)
