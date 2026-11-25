# Network Filters

Envoy 的 Network Filter（网络过滤器）运行在 TCP 连接层，负责在数据到达应用层之前进行认证鉴权、速率限制、协议代理、路由转发等处理。每个 Listener 的 filter chain 可以串联多个 network filter，按顺序依次执行。与 HTTP filter 不同，network filter 在 L4（TCP/UDP）层工作，既可以透传原始字节，也可以理解特定协议（Redis、MySQL、Mongo 等）。Envoy 内置了丰富的 network filter，并支持通过 Go、Wasm 和 External Processing 进行自定义扩展。

---

## 过滤器分类概览

Envoy 内置 network filter 按功能分为以下几大类：

| 类别 | 代表过滤器 |
|------|-----------|
| 认证与授权 | ext_authz、RBAC、Client TLS authentication |
| 速率限制与连接控制 | Connection Limit、Local Rate Limit、Rate Limit、TCP Bandwidth Limit |
| 协议代理 | TCP Proxy、Redis Proxy、Mongo Proxy、MySQL Proxy、Postgres Proxy、Kafka Broker/Mesh、Thrift Proxy、ZooKeeper Proxy、Dubbo Proxy、RocketMQ Proxy |
| 路由与转发 | SNI Dynamic Forward Proxy、Upstream Cluster from SNI、Generic Proxy |
| 地理位置与可观测性 | IP Geolocation、Set-Filter-State |
| 可扩展性 | Golang、Wasm、External Processing |
| 工具类 | Echo、Direct Response、Reverse Tunnel |

---

## 认证与授权过滤器

### External Authorization（ext_authz）

**功能**：将连接的授权决策委托给外部 gRPC 服务。未授权的连接将被关闭。

**设计原则**：ext_authz 应放在 filter chain 的**第一位**，确保其他过滤器处理请求之前先完成授权检查。

**基本配置示例**：

```yaml
filters:
  - name: envoy.filters.network.ext_authz
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.ext_authz.v3.ExtAuthz
      stat_prefix: ext_authz
      grpc_service:
        envoy_grpc:
          cluster_name: ext-authz
      include_peer_certificate: true
      send_tls_alert_on_denial: true
```

**后端 cluster 需要开启 HTTP/2**：

```yaml
clusters:
  - name: ext-authz
    type: static
    typed_extension_protocol_options:
      envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
        "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
        explicit_http_config:
          http2_protocol_options: {}
    load_assignment:
      cluster_name: ext-authz
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 127.0.0.1
                port_value: 10003
```

**授权服务收到的 CheckRequest 示例（JSON）**：

```json
{
  "source": {
    "address": {
      "socket_address": { "address": "172.17.0.1", "port_value": 56746 }
    }
  },
  "destination": {
    "service": "www.bing.com",
    "address": {
      "socket_address": { "address": "127.0.0.1", "port_value": 10003 }
    }
  }
}
```

**TLS 拒绝告警**：配置 `send_tls_alert_on_denial: true` 后，TLS 连接被拒绝时会发送 `access_denied(49)` alert，普通 TCP 连接静默关闭。

**与 TCP Proxy 联动**：默认情况下，downstream 连接被接受后立即建立 upstream 连接，可能在授权完成之前已建立。通过配置 TCP Proxy 的 `upstream_connect_mode` 可延迟 upstream 连接：

```yaml
filter_chains:
- filters:
  - name: envoy.filters.network.ext_authz
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.ext_authz.v3.ExtAuthz
      stat_prefix: ext_authz
      grpc_service:
        envoy_grpc:
          cluster_name: ext-authz
      include_peer_certificate: true
  - name: envoy.filters.network.tcp_proxy
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy
      stat_prefix: tcp
      cluster: backend
      upstream_connect_mode: ON_DOWNSTREAM_DATA
      max_early_data_bytes: 8192
```

**统计指标**（命名空间 `config.ext_authz.*`）：

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `total` | Counter | 过滤器处理的所有响应 |
| `ok` | Counter | 授权通过 |
| `denied` | Counter | 明确拒绝 |
| `error` | Counter | 无法联系外部服务 |
| `failure_mode_allowed` | Counter | 错误被 failure_mode_allow 放行 |
| `cx_closed` | Counter | 被该过滤器关闭的连接 |
| `active` | Gauge | 正在进行中的授权请求 |

**Metadata Context**：可将其他过滤器产生的动态元数据传递给授权服务：

```yaml
metadata_context_namespaces:
  - envoy.filters.listener.proxy_protocol
typed_metadata_context_namespaces:
  - envoy.filters.listener.proxy_protocol
```

### RBAC Network Filter

**功能**：在网络层实施基于角色的访问控制（RBAC），根据连接属性（IP、端口、TLS subject 等）决定是否允许连接。

**支持模式**：
- **ALLOW 模式（白名单）**：只允许匹配策略的连接
- **DENY 模式（黑名单）**：拒绝匹配策略的连接
- **Shadow 模式**：仅统计，不真正执行，用于测试新策略

**配置示例（mTLS 主体匹配）**：

```yaml
filter_chains:
- filters:
  - name: envoy.filters.network.rbac
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.rbac.v3.RBAC
      stat_prefix: tcp
      rules:
        policies:
          "require-mtls":
            permissions:
            - any: true
            principals:
            - authenticated:
                principal_name:
                  exact: "spiffe://cluster.local/ns/default/sa/frontend"
```

**统计指标**（命名空间 `<stat_prefix>.rbac.*`）：

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `allowed` | Counter | 授权通过的请求 |
| `denied` | Counter | 授权拒绝的请求 |
| `shadow_allowed` | Counter | Shadow 规则下的模拟通过 |
| `shadow_denied` | Counter | Shadow 规则下的模拟拒绝 |
| `logged` / `not_logged` | Counter | 日志记录决策 |

**动态 Metadata 输出**：
- `shadow_effective_policy_id`：匹配的 shadow 策略 ID
- `shadow_engine_result`：`allowed` 或 `denied`
- `access_log_hint`（`envoy.common` 命名空间）：日志记录建议

> **注意**：与 ext_authz 一样，RBAC 也存在 upstream 连接时序问题。需配合 TCP Proxy 的 `upstream_connect_mode` 使用，确保 RBAC 执行完成后再建立 upstream 连接。拒绝时连接关闭消息格式为 `rbac_access_denied_matched_policy[policy_name]`。

---

## 速率限制与连接控制过滤器

### Connection Limit Filter（连接数限制）

**功能**：限制每个 filter chain 上的最大活跃连接数（并发连接上限）。

**工作机制**：
- 维护一个原子计数器，连接建立时 +1，关闭时 -1
- 计数达到上限时，新连接被接受后立即关闭（在后续过滤器处理之前）
- 支持**慢速拒绝**（slow rejection）：暂停读取后延迟关闭，消耗攻击者资源
- 每个 filter chain 维护独立的计数器和上限

**Type URL**：`type.googleapis.com/envoy.extensions.filters.network.connection_limit.v3.ConnectionLimit`

**统计指标**（命名空间 `connection_limit.<stat_prefix>.*`）：

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `limited_connections` | Counter | 因超限被拒绝的连接数 |
| `active_connections` | Gauge | 当前活跃连接数 |

**与 Local Rate Limit 的区别**：

| 方面 | Connection Limit Filter | Local Rate Limit Filter |
|------|------------------------|------------------------|
| 度量对象 | 活跃连接总数（并发） | 新建连接速率（时间窗口） |
| 执行目标 | 并发上限 | 吞吐量上限 |

### Local Rate Limit Filter（本地速率限制）

**功能**：在单个 Envoy 进程内，基于令牌桶算法对新建连接进行速率限制，无需外部服务。

**工作机制**：
- 每个新建连接消耗一个令牌
- 令牌桶跨所有 worker 共享（进程级别，不是 per-worker）
- 令牌耗尽时，连接立即关闭，不进行后续过滤器迭代
- 每个 filter chain 维护独立的令牌桶

**Type URL**：`type.googleapis.com/envoy.extensions.filters.network.local_ratelimit.v3.LocalRateLimit`

**关键配置字段**：
- `token_bucket`：定义补充速率和突发容量
- `runtime_enabled`：运行时开关

**统计指标**（命名空间 `local_rate_limit.<stat_prefix>.*`）：

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `rate_limited` | Counter | 因速率限制被关闭的连接 |

> **注意**：Local Rate Limit 是进程级别限制，不是 Pod 级或集群级。如需分布式全局速率限制，请使用全局 Rate Limit Filter（需外部服务）。

### TCP Bandwidth Limit Filter（带宽限制）

**功能**：对每个连接的吞吐量进行限流，防止单个连接消耗过多带宽。与连接数限制和速率限制互补，专注于数据传输带宽维度的控制。

---

## TCP 代理过滤器

### TCP Proxy

TCP Proxy 是 Envoy 最核心的网络过滤器之一，负责将 TCP 连接转发到 upstream cluster。

**Type URL**：`type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy`

#### 动态 Cluster 选择

通过设置 filter state key `envoy.tcp_proxy.cluster`，网络过滤器可以为每个连接动态指定 upstream cluster，实现灵活路由。

#### Subset Routing（子集路由）

通过 metadata 匹配将连接路由到 cluster 内的特定主机子集：
- `TcpProxy.metadata_match`：单 cluster 场景
- `ClusterWeight.metadata_match`：加权 cluster 场景

> 前置过滤器设置的动态 metadata 必须在 `onNewConnection()` 之前完成，才能影响负载均衡决策。

#### 延迟 Upstream 连接（upstream_connect_mode）

控制何时建立 upstream 连接，三种模式：

| 模式 | 说明 | 适用场景 |
|------|------|----------|
| `IMMEDIATE`（默认） | downstream 接受后立即连接 | 通用 |
| `ON_DOWNSTREAM_DATA` | 等待第一个 downstream 数据字节 | 配合 ext_authz/RBAC 使用 |
| `ON_DOWNSTREAM_TLS_HANDSHAKE` | 等待 TLS 握手完成 | 需要客户端证书的授权场景 |

**配置示例**：

```yaml
name: envoy.filters.network.tcp_proxy
typed_config:
  "@type": type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy
  stat_prefix: tcp
  cluster: upstream_cluster
  upstream_connect_mode: ON_DOWNSTREAM_DATA
  max_early_data_bytes: 8192
```

> **警告**：`ON_DOWNSTREAM_DATA` 不适用于服务端优先协议（Server-First Protocols），如 SMTP、MySQL、POP3——这类协议在握手阶段由服务端先发数据，使用此模式会导致连接挂起。

#### PROXY Protocol TLV

支持向 upstream PROXY 协议头添加自定义 TLV（Type-Length-Value），值可以是静态字符串或动态格式化：

```yaml
proxy_protocol_tlvs:
  - type: 0xE0
    value: "static_value"
  - type: 0xE1
    format_string:
      text_format_source:
        inline_string: "%DYNAMIC_METADATA(envoy.some_filter:some_key)%"
```

#### TCP-over-HTTP 隧道

通过 `tunneling_config` 将原始 TCP 流量封装在 HTTP CONNECT 或 POST 请求中传输。可通过设置 filter state `envoy.tcp_proxy.disable_tunneling` 为每个连接动态禁用隧道。

**统计指标**（命名空间 `tcp.<stat_prefix>.*`）：

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `downstream_cx_total` | Counter | 处理的总连接数 |
| `downstream_cx_no_route` | Counter | 未匹配路由的连接 |
| `downstream_cx_tx_bytes_total` | Counter | 写出字节数 |
| `downstream_cx_rx_bytes_total` | Counter | 读入字节数 |
| `early_data_received_count_total` | Counter | 包含 early data 的连接 |
| `idle_timeout` | Counter | 因空闲超时关闭的连接 |
| `upstream_flush_total` | Counter | downstream 关闭后继续 flush 的连接 |

---

## 协议代理过滤器

Envoy 内置了多种七层协议感知的代理过滤器，支持深度协议解析、故障注入、统计采集等能力。

### Redis Proxy

**功能**：完整的 Redis 协议代理，支持连接管理、命令拆分、故障注入、upstream 认证等。

**Type URL**：`type.googleapis.com/envoy.extensions.filters.network.redis_proxy.v3.RedisProxy`

#### RESP 协议版本控制

通过 `protocol_version` 配置，统一控制 downstream 和所有 upstream 连接池的协议版本：

- **RESP2（默认）**：不向 upstream 发送 `HELLO 3`，downstream 发来的 `HELLO 3` 被拒绝（`-NOPROTO`）
- **RESP3 模式**：所有 upstream 必须支持 `HELLO 3`（Redis 6.0+）；代理在每个新连接上发送 `HELLO 3`（可与 `AUTH` 合并）；请求在协商完成前缓冲

> **注意**：代理构造 HELLO 响应时使用固定字段（`server: envoy-redis-proxy`，`version: 6.0.0`），客户端不应依赖这些值反映真实的 upstream Redis 实例。

#### 故障注入

支持 DELAY（延迟）和 ERROR（返回错误）两种故障类型，可按命令粒度和百分比配置：

```yaml
faults:
- fault_type: ERROR
  fault_enabled:
    default_value:
      numerator: 10
      denominator: HUNDRED
    runtime_key: "bogus_key"
  commands:
  - GET
- fault_type: DELAY
  fault_enabled:
    default_value:
      numerator: 10
      denominator: HUNDRED
    runtime_key: "bogus_key"
  delay: 2s
```

> **注意**：延迟具有叠加效应——400ms 的请求加上 100ms 注入延迟共耗时 500ms。延迟会阻塞后续 pipeline 中的所有命令（代理必须保证命令顺序）。Envoy 不校验多个故障百分比之和是否超过 100%，需运维人员自行保证。

#### DNS 解析重定向

默认情况下，MOVED/ASK 响应中的 hostname 直接透传给客户端，不进行 DNS 解析。要让 Envoy 内部解析并跟随重定向：

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.filters.network.redis_proxy.v3.RedisProxy
  stat_prefix: redis_stats
  prefix_routes:
    catch_all_route:
      cluster: redis_cluster
  settings:
    op_timeout: 5s
    enable_redirection: true
    dns_cache_config:
      name: dns_cache_for_redis
      dns_lookup_family: V4_ONLY
      max_hosts: 100
```

#### AWS IAM 认证（ElastiCache/MemoryDB）

```yaml
typed_extension_protocol_options:
  envoy.filters.network.redis_proxy:
    "@type": type.googleapis.com/envoy.extensions.filters.network.redis_proxy.v3.RedisProtocolOptions
    auth_username:
      inline_string: test
    aws_iam:
      region: ap-southeast-2
      service_name: elasticache
      cache_name: testcache
      expiration_time: 900s
```

`auth_password` 不使用——Envoy 自动计算 IAM token。`service_name` 必须为 `elasticache` 或 `memorydb`。

### Mongo Proxy

**功能**：MongoDB 协议代理，支持故障注入、访问日志格式化和 Dynamic Metadata 输出。

### MySQL Proxy

**功能**：MySQL 协议感知代理，支持基于表访问的 RBAC 执行。

### Postgres Proxy

**功能**：PostgreSQL 协议代理，提供统计采集和 Dynamic Metadata 输出。

### Kafka Broker / Kafka Mesh

**Kafka Broker**：支持流量变更（mutation）、请求过滤和调试功能。  
**Kafka Mesh**：支持 Producer 和 Consumer 两种代理模式。

### Thrift Proxy

**功能**：Thrift 协议代理，支持 cluster 协议选项配置和 downstream 请求数量限制。

### ZooKeeper Proxy

**功能**：ZooKeeper 协议代理，提供每个操作码（per-opcode）的延迟统计和 Dynamic Metadata 输出。

### Dubbo Proxy

**功能**：Dubbo RPC 协议代理，提供统计采集和自定义过滤器扩展点。

### RocketMQ Proxy

**功能**：RocketMQ 消息协议代理，提供统计采集能力。

---

## SNI 路由过滤器

### SNI Dynamic Forward Proxy

**功能**：从 TLS SNI 扩展中动态提取 host/port，无需预先配置目标地址，实现透明的动态转发代理。包含统计指标采集。

### Upstream Cluster from SNI

**功能**：将 TLS SNI 值直接映射为 upstream cluster 名称，根据 SNI 动态选择目标 cluster，无需额外的路由配置。

---

## 通用代理（Generic Proxy）

**功能**：可扩展的通用代理过滤器，具有抽象的请求/响应模型，支持异步 codec API 和访问日志。适用于自定义协议场景，提供类似 HTTP Connection Manager 的可扩展框架。

---

## 地理位置与可观测性过滤器

### IP Geolocation Filter

**功能**：通过可插拔的 GeoIP 提供商，为请求附加地理位置信息（国家、城市、ASN 等）。支持动态客户端 IP 覆盖，适用于需要基于地理位置进行路由或访问控制的场景。

### Set-Filter-State Filter

**功能**：将静态或动态值写入 filter state，供后续过滤器读取使用。支持通过 object/factory key 机制写入结构化对象。适用于在过滤器之间传递元数据、影响后续过滤器行为的场景。

---

## 可扩展性过滤器

### Golang Network Filter

**功能**：允许使用 Go 语言编写自定义 network filter 插件，无需修改 Envoy 源码即可扩展网络层处理逻辑。

### Wasm Network Filter

**功能**：在网络过滤器链中嵌入 WebAssembly 插件，实现多语言扩展能力，同时保持沙箱隔离。

**配置示例**：

```yaml
filters:
  - name: envoy.filters.network.wasm
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.wasm.v3.Wasm
      config:
        vm_config:
          runtime: "envoy.wasm.runtime.v8"
          code:
            local:
              filename: "/etc/envoy/filter.wasm"
```

### External Processing Filter

**功能**：将流量数据流式发送到外部处理器服务，支持故障处理模式（fail-open/fail-closed）和 metadata 转发。与 Wasm 不同，外部处理器在独立进程中运行，可使用任意语言实现。

---

## 工具类过滤器

### Echo Filter

**功能**：将接收到的所有数据原样反射回客户端（Echo）。主要用于网络连通性测试和调试场景。

### Direct Response Filter

**功能**：直接返回静态响应，不建立任何 upstream 连接。适用于健康检查 endpoint、临时维护页面等场景。

### Reverse Tunnel Filter

**功能**：支持反向隧道拓扑，允许服务端主动向代理建立出站连接，反转传统的客户端发起连接模型。适用于防火墙后的服务暴露场景。

---

## 重要设计原则与最佳实践

### Filter Chain 顺序

Network filter 的执行顺序与在 filter chain 中的配置顺序一致：

1. **认证/授权过滤器**（ext_authz、RBAC）应置于链的**最前面**，尽早拒绝未授权连接
2. **限速过滤器**（Connection Limit、Local Rate Limit）应在授权之后，协议代理之前
3. **协议代理/TCP Proxy** 通常是链中的最后一个 filter

### Upstream 连接时序问题

**问题**：默认情况下（`IMMEDIATE` 模式），Envoy 在 downstream 连接建立后立即发起 upstream 连接，此时 ext_authz 或 RBAC 等授权检查可能尚未完成。

**解决方案**：使用 TCP Proxy 的 `upstream_connect_mode` 字段：
- `ON_DOWNSTREAM_DATA`：等待 downstream 第一个数据字节，适合大多数授权场景
- `ON_DOWNSTREAM_TLS_HANDSHAKE`：等待 TLS 握手完成，适合需要客户端证书的场景

**服务端优先协议的限制**：SMTP、MySQL、POP3 等协议在握手阶段由服务端先发数据，**不能**使用 `ON_DOWNSTREAM_DATA`，必须使用 `IMMEDIATE` 模式。

### Dynamic Metadata 的作用

多个过滤器通过 Dynamic Metadata 机制在过滤器之间共享数据：
- 前置过滤器（如 PROXY Protocol listener filter）将元数据写入 Dynamic Metadata
- 后置过滤器（如 ext_authz、RBAC）读取这些元数据用于决策
- TCP Proxy 的动态 cluster 选择也依赖于此机制

> **重要**：影响负载均衡的动态 metadata 必须在 `onNewConnection()` 之前由前置过滤器设置完成。

### 速率限制的层次选择

- **进程级并发限制**：使用 Connection Limit Filter
- **进程级速率限制**：使用 Local Rate Limit Filter（无需外部服务，低延迟）
- **集群级全局限速**：使用全局 Rate Limit Filter（需要外部 rate limit 服务，如 Envoy's rate limit service）
- **带宽限制**：使用 TCP Bandwidth Limit Filter

---

## 相关主题

- [Listeners 配置](./03_listeners.md) — filter chain 的宿主，network filter 的上层配置
- [HTTP Connection Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man) — 最重要的 network filter，专门处理 HTTP/1.1 和 HTTP/2
- [Listener Filters](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listener_filters/listener_filters) — 在 network filter 之前运行，用于检测协议、提取 PROXY Protocol 等
- [Dynamic Metadata](https://www.envoyproxy.io/docs/envoy/latest/configuration/advanced/well_known_dynamic_metadata) — 过滤器间数据共享机制
- [Rate Limit Service](https://www.envoyproxy.io/docs/envoy/latest/configuration/other_features/rate_limit) — 全局速率限制服务配置
- [Access Logging](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/access_log) — network filter 产生的访问日志
- [PROXY Protocol](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listener_filters/proxy_protocol) — TCP Proxy TLV 相关的 listener filter
- [Wasm 插件开发](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/wasm/v3/wasm.proto) — Wasm network filter 的 API 参考
- [Generic Proxy](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/network_filters/generic_proxy/generic_proxy) — 自定义协议扩展框架
