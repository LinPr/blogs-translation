# Upstream Clusters Configuration

Envoy 的 **upstream clusters**（上游集群）是 Envoy 代理的核心抽象之一。每个 cluster 代表一组逻辑上等价的上游主机（endpoint），Envoy 通过 Cluster Manager 统一管理这些集群的服务发现、负载均衡、健康检查、熔断等行为。理解 upstream clusters 的配置与工作原理，是掌握 Envoy 流量管理的关键。

---

## Cluster Manager 架构概述

Cluster Manager 是 Envoy 内部负责管理所有上游集群的核心组件，向过滤器（filter stack）暴露 API，使其可以获取 L3/L4 连接句柄或抽象的 HTTP 连接池句柄。

**核心职责包括：**
- 追踪各上游主机的可用性与健康状态
- 跨上游主机的负载均衡
- 维护线程本地（thread-local）的上游连接数据
- 管理上游连接类型（TCP/IP、Unix Domain Socket）
- 协商上游协议（HTTP/1.1、HTTP/2、HTTP/3）

**两种集群配置方式：**
1. **Static（静态）**：直接在 Envoy 启动配置文件中定义，简单直接，适合不需要动态更新的场景。
2. **Dynamic（动态）**：通过 CDS（Cluster Discovery Service）API 动态获取，支持集中化存储、无需重启即可更新，适合大规模部署场景。

### 集群预热（Cluster Warming）

集群预热发生在两个时机：**服务器启动时**和 **CDS 更新时**。集群在以下条件满足前不会被认为可用：
1. 初始服务发现完成（DNS 解析、EDS 更新等）
2. 活跃健康检查通过（如果已配置）——Envoy 会探测每个发现的主机以确认初始健康状态

**两种场景下预热行为不同：**
- 新集群：在预热完成前对 Envoy 其余部分不可见（路由返回 404/503）
- 更新集群：旧集群继续服务流量；"当新集群完成预热后，将原子性地切换"——确保零流量中断

---

## 集群配置核心字段

Envoy 集群通过 `config.cluster.v3.Cluster` proto 定义，以下是主要配置字段说明。

### 基础标识

```yaml
name: my_service          # 必填，集群唯一标识符，用于统计指标名称（冒号转换为下划线）
alt_stat_name: my_svc     # 可选，用于可观测性的替代名称，出现在配置转储和 tracing 的 upstream_cluster.name 标签中
```

### 服务发现类型（type）

```yaml
type: STATIC              # 静态配置的端点
# type: STRICT_DNS        # 严格 DNS：持续解析，所有 IP 均作为端点
# type: LOGICAL_DNS       # 逻辑 DNS：仅使用 DNS 返回的第一个 IP
# type: EDS               # 通过 xDS EDS API 动态发现
# type: ORIGINAL_DST      # 使用连接原始目标地址（透明代理场景）
```

**类型说明：**
- `STATIC`：适合已知固定 IP 的场景，无 DNS 开销
- `STRICT_DNS`：持续解析域名，所有返回的 A 记录都作为端点，适合后端节点数量动态变化的场景
- `LOGICAL_DNS`：只取第一个 DNS 结果，连接不因 DNS 变化而断开，适合大型后端（如 CDN）
- `EDS`：最灵活的动态发现方式，通过 xDS 控制平面推送端点列表
- `ORIGINAL_DST`：用于透明代理，连接被转发到原始目标地址

### 连接设置

```yaml
connect_timeout: 5s                          # 新上游连接超时，默认 5s
per_connection_buffer_limit_bytes: 1048576   # 连接缓冲区软限制，默认 1MiB
                                             # 注：存在不受信任上游时应显式配置
```

`per_connection_buffer_high_watermark_timeout` 控制上游连接在缓冲区水位线以上停留的最长时间。

### DNS 配置

```yaml
dns_refresh_rate: 5s             # STRICT_DNS/LOGICAL_DNS 的 DNS 刷新间隔，最小 1ms，默认 5000ms
dns_lookup_family: V4_ONLY       # IP 解析策略：AUTO、V4_ONLY、V6_ONLY、V4_PREFERRED、ALL
dns_resolvers:                   # 自定义解析器地址，默认使用 /etc/resolv.conf
  - socket_address:
      address: "8.8.8.8"
      port_value: 53
```

---

## 负载均衡配置

### lb_policy — 负载均衡算法

```yaml
lb_policy: ROUND_ROBIN           # 轮询（默认）
# lb_policy: LEAST_REQUEST       # 最少请求数
# lb_policy: RING_HASH           # 一致性哈希（环哈希）
# lb_policy: RANDOM              # 随机
# lb_policy: MAGLEV              # Maglev 一致性哈希
# lb_policy: CLUSTER_PROVIDED    # 由集群类型自身提供
```

### Ring Hash 配置

```yaml
ring_hash_lb_config:
  minimum_ring_size: 1024         # 最小环大小
  maximum_ring_size: 8388608      # 最大环大小
  hash_function: XX_HASH          # 哈希函数：XX_HASH 或 MURMUR_HASH_2
```

### Maglev 配置

```yaml
maglev_lb_config:
  table_size: 65537               # 表大小，必须为质数，最大 5000011
```

### Least Request 配置

```yaml
least_request_lb_config:
  choice_count: 2                 # 随机选择的候选主机数（Power of Two Choices）
```

### 通用负载均衡配置

```yaml
common_lb_config:
  healthy_panic_threshold:
    value: 50.0                   # 健康主机百分比低于此阈值时启用 panic 模式（向所有主机发送流量）
  zone_aware_lb_config:
    routing_enabled:
      value: 98.0                 # 启用区域感知路由的流量百分比
    min_cluster_size: 6           # 启用区域感知的最小集群大小
  update_merge_window: 100ms      # 合并端点更新的时间窗口，减少频繁更新开销
```

### Subset 负载均衡

subset 负载均衡允许将请求路由到具有特定 metadata 标签的端点子集：

```yaml
lb_subset_config:
  fallback_policy: DEFAULT_SUBSET
  default_subset:
    version: "v1"
  subset_selectors:
    - keys: ["version"]
    - keys: ["version", "region"]
```

---

## 端点配置（load_assignment）

对于 STATIC、STRICT_DNS、LOGICAL_DNS 类型，需通过 `load_assignment` 直接指定端点：

```yaml
load_assignment:
  cluster_name: my_service
  endpoints:
    - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 127.0.0.1
                port_value: 8080
            health_check_config:
              port_value: 8081    # 覆盖健康检查使用的端口
```

---

## 协议配置

### HTTP/2 配置

```yaml
typed_extension_protocol_options:
  envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
    "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
    explicit_http_config:
      http2_protocol_options: {}   # 必须设置，以使 Envoy 假定上游支持 HTTP/2
```

**重要**：必须显式设置 `http2_protocol_options`，Envoy 才会对上游使用 HTTP/2。

### TLS 配置

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
    sni: example.com
```

也可使用 `transport_socket_matches` 根据端点 metadata 条件性地选择不同传输层配置（例如，部分端点使用 TLS，部分不使用）。

---

## 健康检查配置

Envoy 支持主动健康检查（active health checking），在每个上游集群上独立配置。主动健康检查与被动健康检查（outlier detection）互补，推荐配合使用。

### 健康检查类型

| 类型 | 机制 | 适用场景 |
|------|------|----------|
| HTTP | 发送 HTTP 请求，期望特定状态码（默认 200） | HTTP 服务 |
| gRPC | 发送 gRPC 健康检查请求 | gRPC 服务 |
| TCP (L3/L4) | 发送字节缓冲，期望回显；或纯连接模式 | 通用 TCP 服务 |
| Redis | 发送 `PING`，期望 `PONG` | Redis 实例 |
| Thrift | 发送 Thrift 请求，期望成功响应 | Thrift 服务 |

### HTTP 健康检查配置示例

```yaml
health_checks:
  - timeout: 1s
    interval: 10s
    unhealthy_threshold: 3        # 连续失败 3 次标记为不健康
    healthy_threshold: 2          # 连续成功 2 次标记为健康
    http_health_check:
      path: /healthz
      expected_statuses:
        - start: 200
          end: 299
    always_log_health_check_failures: true
```

### TCP 健康检查配置示例

```yaml
health_checks:
  - timeout: 1s
    interval: 10s
    unhealthy_threshold: 3
    healthy_threshold: 2
    tcp_health_check:
      send: {text: '0101'}
      receive: [{text: '02'}, {text: '03'}]
      # receive: []    # 纯连接模式：仅验证 TCP 连接可以建立
```

**TCP 健康检查匹配规则：**
- 模糊匹配：`receive` 中的每个块必须按顺序出现，但允许块之间存在间隙
- 适合协议响应中包含非确定性数据（如时间戳）的情况
- 不支持复杂的多步骤交互模式（send → receive → send → receive）

### 每端点健康检查地址覆盖

```yaml
health_check_config:
  port_value: 8080
  address:
    socket_address:
      address: 127.0.0.1
      port_value: 80
```

### 健康检查传输层

健康检查运行在集群配置的传输层之上：TLS 集群的健康检查也通过 TLS 进行。TLS 选项可单独配置，适用于上游使用基于 ALPN 的 `FilterChainMatch` 的情况。

### 健康状态特殊机制

**降级健康（Degraded Health）：** 上游可以返回 `x-envoy-degraded` 响应头来标记自身为降级状态，这会影响负载均衡行为，但不会将主机标记为完全不健康。

**立即失败（Fast Failure）：** 路由过滤器和 HTTP 健康检查器都会响应 `x-envoy-immediate-health-check-fail` 响应头，立即将主机标记为失败并从负载均衡中排除。也可通过 `/healthcheck/fail` admin 端点手动触发。

**健康检查身份验证（Health Check Identity）：** 在动态云/容器环境中（IP 可能被重用于不同服务），HTTP 健康检查器支持 `service_name_matcher`，将其与上游返回的 `x-envoy-upstream-healthchecked-cluster` 响应头比对。不匹配则判定检查失败，防止误将不同服务类型的主机认定为健康。

### 事件日志

```yaml
event_logger:
  name: envoy.health_check.event_sinks.file
  typed_config:
    "@type": ...
    path: /var/log/envoy/health_check_events.log
```

推荐使用 `event_logger` 扩展，而非已弃用的 `event_log_path` 字段。设置 `always_log_health_check_failures: true` 可捕获每次失败事件。

### HTTP 健康检查过滤器

安装在 listener 上，用于减少健康检查流量负载，支持四种模式：

| 模式 | 行为 |
|------|------|
| 无透传 | Envoy 根据自身 drain 状态直接返回 200/503 |
| 基于上游健康的无透传 | 根据最小健康主机百分比返回 200/503 |
| 透传 | 将每个健康检查请求转发到本地服务 |
| 带缓存的透传 | 转发请求但缓存结果，**大规模网格推荐使用此模式** |

---

## 熔断配置（Circuit Breakers）

熔断器保护上游服务免受过载，所有阈值均支持运行时动态调整。

```yaml
circuit_breakers:
  thresholds:
    - priority: DEFAULT
      max_connections: 1024        # 最大活跃连接数
      max_pending_requests: 1024   # 最大等待请求数
      max_requests: 75             # 最大活跃请求数
      max_retries: 3               # 最大并发重试数
      retry_budget:
        budget_percent:
          value: 25.0              # 活跃请求中重试请求的最大百分比
        min_retry_concurrency: 10  # 最小重试并发数（不受 budget_percent 限制）
    - priority: HIGH               # 高优先级流量的单独阈值配置
      max_connections: 2048
      max_requests: 150
```

**优先级说明：** `DEFAULT` 适用于普通流量，`HIGH` 适用于标记为高优先级的流量（如重试请求）。

**运行时覆盖命名模式：**
```
circuit_breakers.<cluster_name>.<priority>.<setting>
```

运行时值优先于静态配置文件中的值。

---

## 异常检测（Outlier Detection）

异常检测是被动健康检查机制，监控上游响应以识别表现异常的主机：

```yaml
outlier_detection:
  consecutive_5xx: 5                    # 连续 5xx 错误触发弹出的阈值
  interval: 10s                         # 分析间隔
  base_ejection_time: 30s               # 基础弹出时长
  max_ejection_percent: 10              # 集群中可被弹出的最大主机百分比
  consecutive_gateway_failure: 5        # 连续网关失败触发弹出
  consecutive_local_origin_failure: 5   # 连续本地源失败触发弹出
```

**最佳实践：** 将主动健康检查（较长间隔）与异常检测配合使用，既能减少健康检查流量，又能快速响应异常。

---

## 动态集群发现（CDS）

CDS（Cluster Discovery Service）是可选的 xDS API，允许 Envoy 动态获取集群配置。

**关键约束：** 在 Envoy 静态配置中定义的集群**无法通过 CDS API 修改或删除**。

```yaml
dynamic_resources:
  cds_config:
    resource_api_version: V3
    api_config_source:
      api_type: GRPC
      transport_api_version: V3
      grpc_services:
        - envoy_grpc:
            cluster_name: xds_cluster
```

CDS 统计指标以 `cluster_manager.cds.*` 为前缀。

---

## 高级配置

### 连接预建立（Preconnect）

```yaml
preconnect_policy:
  per_upstream_preconnect_ratio: 1.1    # 预建立连接比例（相对于当前需求）
  predictive_preconnect_ratio: 1.5      # 基于预测的预建立比例
```

### 每下游连接独立连接池

```yaml
connection_pool_per_downstream_connection: true
# 为每个下游连接创建独立的上游连接池（适合需要连接隔离的场景）
```

### 元数据（Metadata）

```yaml
metadata:
  filter_metadata:
    com.example.my_extension:
      key1: value1
# 使用反向 DNS 命名空间，为集群提供额外信息，用于统计、日志和过滤器行为
```

### 移除时忽略健康状态

```yaml
ignore_health_on_host_removal: true
# 服务发现更新删除端点时，Envoy 不等待其变为不健康即立即移除
```

### 失败时关闭连接

```yaml
close_connections_on_host_health_failure: true
# 主机变为不健康时，立即关闭该主机上的所有连接
```

### 集群预热等待

```yaml
wait_for_warm_on_init: true
# 集群就绪等待预热完成（适用于 STRICT_DNS、LOGICAL_DNS 和 Redis 集群）
```

### 统计过滤

```yaml
stats_matcher:
  inclusion_list:
    patterns:
      - exact: "upstream_rq_total"
      - prefix: "health_check"
# 控制哪些统计指标会被实例化，减少指标基数
```

---

## 网络过滤器链

集群支持为出站连接配置网络过滤器链：

```yaml
filters:
  - name: envoy.filters.network.upstream.metadata_exchange
    typed_config:
      "@type": ...
```

---

## 最佳实践

1. **主动健康检查 + 异常检测配合使用**：设置较长的健康检查间隔（减少流量），依靠异常检测快速响应运行时故障。

2. **大规模网格使用带缓存的透传健康检查过滤器**：避免压倒本地服务，同时维持健康状态的最终一致性视图。

3. **动态环境使用 `service_name_matcher`**：云/容器环境中 IP 可能被重用，此机制防止错误地将其他服务类型认定为健康。

4. **优先使用 `event_logger` 扩展**：而非已弃用的 `event_log_path` 字段进行健康检查事件记录。

5. **为不受信任的上游明确配置 `per_connection_buffer_limit_bytes`**：防止恶意上游消耗过多缓冲区内存。

6. **HTTP/2 上游需显式配置**：`http2_protocol_options: {}` 必须设置，Envoy 默认不假定上游支持 HTTP/2。

7. **熔断阈值通过运行时动态调整**：无需重启即可调整 `circuit_breakers.<cluster_name>.<priority>.<setting>`，便于生产环境的渐进式调优。

8. **合理设置 `update_merge_window`**：在端点频繁变化时，合并更新可以减少不必要的负载均衡重新计算开销。

---

## 相关主题

- [Cluster Manager 统计指标](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster_stats) — cluster_manager 和各 cluster 暴露的 stats
- [CDS（Cluster Discovery Service）](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cds) — 动态集群发现 API
- [熔断器架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking) — 熔断机制详解
- [健康检查架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/health_checking) — 主动/被动健康检查原理
- [异常检测架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier) — 被动健康检查与 outlier detection
- [负载均衡架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing) — 负载均衡算法与策略
- [服务发现架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/service_discovery) — EDS、DNS、STATIC 等发现机制
- [Cluster v3 API Proto 参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/cluster/v3/cluster.proto) — 完整字段定义
- [HealthCheck v3 API Proto 参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/health_check.proto) — 完整健康检查字段定义
- [Redis 健康检查器](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/health_checkers/redis) — Redis 专用健康检查配置
- [Thrift 健康检查器](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/health_checkers/thrift) — Thrift 专用健康检查配置
- [运行时配置（Runtime）](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster_runtime) — 运行时动态覆盖选项
