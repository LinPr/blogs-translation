# Listeners Configuration

Envoy 的 Listener 是其网络代理能力的核心入口。每个 Listener 绑定在一个特定的 IP 地址和端口上，负责接收来自下游客户端的连接（TCP）或数据报（UDP），并通过可配置的 Filter Chain 对流量进行处理。Envoy 支持在单个进程中运行任意数量的 Listener，同时也支持通过 Listener Discovery Service（LDS）在运行时动态增删改 Listener，无需重启进程。这使得 Envoy 能够在不中断已有连接的情况下完成配置的热更新，是其高可用架构的重要组成部分。

---

## Listener 基本概念

Envoy 的顶层配置中包含一个 Listener 列表，每个 Listener 遵循 v3 API schema，定义于 `config/listener/v3/listener.proto`。

一个 Listener 的核心要素包括：

- **地址（address）**：监听的 IP + 端口，或 Unix Domain Socket 路径。
- **Filter Chains**：一组过滤器链，每条链包含匹配条件和一组 L3/L4 网络过滤器。
- **Listener Filters**：在 Network Filter 之前运行，可读取或修改连接元数据（如 TLS SNI、原始目标地址等）。
- **名称（name）**：Listener 的唯一标识符。如果未配置，Envoy 会自动生成 UUID；但对于需要通过 LDS 动态管理的 Listener，建议显式指定名称。

官方建议每台机器运行一个 Envoy 进程，这样做的好处是运维更简单，所有统计指标也能统一汇聚，便于监控。

---

## TCP Listener 与 Filter Chain 机制

TCP Listener 是最常用的 Listener 类型。当新连接到来时，Envoy 按以下流程处理：

1. 根据 `filter_chain_match` 中定义的条件（如目标端口、源 IP、SNI、应用协议 ALPN 等）选择匹配的 Filter Chain。
2. 实例化该 Filter Chain 对应的连接级别的过滤器栈（filter stack）。
3. 过滤器栈开始处理后续的网络事件（数据读写、连接关闭等）。

Filter Chain 的设计使得同一个 Listener 可以根据连接的不同属性（如 TLS SNI 不同）路由到不同的处理逻辑，这在多租户场景或 TLS 终止场景中非常有用。

每条 Filter Chain 由 `filter_chain_components.proto` 定义，支持的匹配维度包括：

- `destination_port`：目标端口
- `prefix_ranges`：源/目标 IP 前缀
- `server_names`：TLS SNI 名称
- `transport_protocol`：传输层协议（如 `tls`、`raw_buffer`）
- `application_protocols`：ALPN 协议列表（如 `h2`、`http/1.1`）

网络过滤器（Network Filters）运行在 L3/L4 层，典型例子包括：

- `envoy.filters.network.http_connection_manager`（HTTP 代理）
- `envoy.filters.network.tcp_proxy`（TCP 代理）
- `envoy.filters.network.mongo_proxy`（MongoDB 协议嗅探）
- `envoy.filters.network.ratelimit`（速率限制）

---

## Listener Filters

Listener Filters 在 Network Filters 之前运行，主要作用是在连接建立初期读取或修改连接的元数据，从而影响后续 Filter Chain 的匹配和处理行为。

常见 Listener Filters：

- `envoy.filters.listener.tls_inspector`：检测连接是否使用 TLS，并提取 SNI 和 ALPN 信息，供 Filter Chain 匹配使用。
- `envoy.filters.listener.http_inspector`：检测连接使用的 HTTP 版本（HTTP/1.x 或 HTTP/2）。
- `envoy.filters.listener.original_dst`：恢复连接的原始目标地址（适用于透明代理场景）。
- `envoy.filters.listener.proxy_protocol`：解析 PROXY protocol 头，提取真实客户端地址。

> **设计思路**：将元数据提取逻辑独立成 Listener Filters，而非嵌入 Network Filters，保持了职责分离，也允许在 Filter Chain 匹配阶段使用这些元数据，而不仅仅是在连接处理阶段使用。

---

## UDP Listener

UDP Listener 与 TCP Listener 在架构上有显著区别：

- UDP Listener Filters 是**每个 worker 实例化一次**，并对该 worker 接收到的所有 UDP 数据报全局生效（而 TCP 的 filter stack 是每连接独立实例化）。
- Envoy 通常为 UDP Listener 启用 `SO_REUSEPORT`，让操作系统内核基于 UDP 四元组（源IP、源端口、目标IP、目标端口）一致性哈希到同一个 worker，从而支持基于会话的处理逻辑（如内置的 UDP proxy filter）。
- UDP 过滤器通过 `udp_filters` 配置项定义。

---

## Listener Discovery Service (LDS)

LDS 是 Envoy xDS API 体系中负责 Listener 动态管理的组件。通过 LDS，管理平面（如 Istio control plane、自定义 xDS server）可以在 Envoy 运行时动态增加、修改或删除 Listener，无需重启进程。

### LDS 工作原理

LDS 使用 v3 gRPC 流式接口（xDS streaming API）。Envoy 作为客户端与管理服务器建立长连接，管理服务器推送 Listener 配置变更。

**关键行为：**

1. **Warming（预热）**：新 Listener 在正式接收流量之前会先进入 warming 状态，等待所有依赖配置（如 RDS 路由规则）就绪后才开始生效。这避免了配置不完整时提前接收流量造成的错误。

2. **更新语义**：更新 Listener 会创建一个全新的 Listener 对象。如果新旧 Listener 的地址相同，新 Listener 会复用现有的 socket（不会重新 bind/listen），减少了连接中断风险。

3. **Draining（排水）**：被删除的 Listener 不会立即关闭，而是进入 draining 状态：
   - 新连接不再被接受。
   - 已有连接继续处理，直到 `--drain-time-s` 参数指定的优雅关闭时间到期。
   - 超时后仍存活的连接被强制关闭。

4. **TCP Filter Chain 细粒度更新**：对 TCP Listener 进行更新时，如果只有部分 Filter Chain 发生变化：
   - 未改变的 Filter Chain 继续保持其连接，不受影响。
   - 被删除的 Filter Chain 进入 draining 状态。
   - 只有 Listener 全局属性（如地址、监听选项）发生变化时，才会触发整个 Listener 的全量 drain。

5. **静态 Listener 的不可变性**：在 Envoy 静态配置文件（`static_resources`）中定义的 Listener **无法通过 LDS API 修改或删除**。LDS 只能管理动态 Listener。

### LDS 统计指标

LDS 相关的统计指标挂载在 `listener_manager.lds.*` 下，遵循标准的 xDS subscription 统计命名规范，包括：

- `listener_manager.lds.update_success`：成功应用的 LDS 更新次数
- `listener_manager.lds.update_failure`：失败的 LDS 更新次数
- `listener_manager.lds.update_rejected`：被拒绝的 LDS 更新次数（通常因配置校验失败）
- `listener_manager.lds.version`：当前生效的 LDS 配置版本

---

## Listener 统计指标

Envoy 为 Listener 提供了丰富的统计指标，便于监控连接状态、性能问题和配置错误。

### 统计命名规则

- 核心指标根路径：`listener.<address>.` 或 `listener.<stat_prefix>.`（如配置了 `stat_prefix`）
- 协议子树：
  - TLS：`listener.<address>.ssl.*`
  - TCP（内核级）：`listener.<address>.tcp_stats.*`
  - UDP：`listener.<address>.udp.*`
  - QUIC：`listener.<address>.quic_stats.*`
  - Per-worker：`listener.<address>.<handler>.*`
  - 管理平面：`listener_manager.*`

---

### 核心连接统计

| 指标名 | 类型 | 含义 |
|---|---|---|
| `downstream_cx_total` | Counter | 累计接受的连接总数 |
| `downstream_cx_active` | Gauge | 当前活跃连接数 |
| `downstream_cx_length_ms` | Histogram | 连接持续时长分布（毫秒） |
| `downstream_cx_overflow` | Counter | 因单 Listener 连接数限制被拒绝的连接数 |
| `downstream_global_cx_overflow` | Counter | 因全局连接数限制被拒绝的连接数 |
| `downstream_cx_overload_reject` | Counter | 因过载动作（overload action）被拒绝的连接数 |
| `no_filter_chain_match` | Counter | 无法匹配任何 Filter Chain 的连接数 |
| `downstream_pre_cx_timeout` | Counter | 在 Listener Filter 处理阶段超时的连接数 |

---

### TLS 统计（`ssl.*`）

追踪 TLS 握手结果和各类失败原因：

| 指标名 | 含义 |
|---|---|
| `ssl.handshake` | 成功完成 TLS 握手的次数 |
| `ssl.session_reused` | TLS session 复用次数（影响性能调优） |
| `ssl.fail_verify_error` | 证书验证失败次数（通用错误） |
| `ssl.fail_verify_san` | SAN（Subject Alternative Name）验证失败 |
| `ssl.fail_verify_no_cert` | 客户端未提供证书 |
| `ssl.fail_verify_cert_hash` | 证书 pinning 验证失败 |
| `ssl.ocsp_staple_failed` | OCSP stapling 验证失败 |
| `ssl.ocsp_staple_omitted` | OCSP staple 缺失 |
| `ssl.ciphers.<cipher>` | 各加密套件的使用计数（动态标签） |
| `ssl.curves.<curve>` | 各椭圆曲线算法的使用计数 |
| `ssl.sigalgs.<sigalg>` | 各签名算法的使用计数 |
| `ssl.versions.<version>` | 各 TLS 版本的使用计数（如 TLSv1.2、TLSv1.3） |
| `ssl.certificate.<cert_name>.expiration_unix_time_seconds` | 证书过期时间（Unix timestamp，Gauge） |

> **最佳实践**：通过 `ssl.versions.<version>` 和 `ssl.ciphers.<cipher>` 可以审计生产环境中实际使用的加密配置，帮助识别仍在使用弱加密的客户端。

---

### TCP 内核统计（`tcp_stats.*`）

这些指标来自操作系统内核，仅在使用 TCP stats transport socket 时可用。

| 指标名 | 含义 |
|---|---|
| `cx_tx_retransmitted_segments` | 重传的 TCP 段数量 |
| `cx_tx_percent_retransmitted_segments` | 重传率（百分比） |
| `cx_rtt_us` | 往返时延（微秒，Histogram） |
| `cx_rtt_variance_us` | RTT 方差（衡量延迟抖动） |
| `cx_tx_unsent_bytes` | 发送缓冲区中未发出的字节数 |
| `cx_tx_unacked_segments` | 已发送但未收到 ACK 的 TCP 段数 |

> **注意**：TCP 内核统计数据由操作系统提供，"may not be consistent across different operating systems or versions"——在跨平台部署时需注意指标的可比性。

---

### UDP 与 QUIC 统计

**UDP：**

| 指标名 | 含义 |
|---|---|
| `udp.downstream_rx_datagram_dropped` | 因内核缓冲区溢出或数据报被截断而丢弃的数据报数 |

**QUIC（需启用 QUIC stats debug visitor）：**

| 指标名 | 含义 |
|---|---|
| `quic_stats.cx_tx_amplification_throttling_total` | 握手期间因放大攻击防护被限速的数据包数。频繁出现通常意味着 TLS 证书链过长。 |
| `quic_stats.cx_path_degrading_total` | 网络路径质量下降的次数 |
| `quic_stats.cx_forward_progress_after_path_degrading_total` | 路径下降后成功恢复进展的次数 |
| `quic_stats.cx_tx_estimated_bandwidth` | 每连接的估算带宽（Histogram） |

---

### Per-Handler 统计（按 Worker 线程）

挂载路径：`listener.<address>.<handler>.`，其中 `<handler>` 为 `main_thread`、`worker_0`、`worker_1` 等（数量由 `--concurrency` 参数控制）。

每个 handler 只暴露两个指标：

| 指标名 | 含义 |
|---|---|
| `downstream_cx_total` | 该 worker 累计处理的连接数 |
| `downstream_cx_active` | 该 worker 当前活跃的连接数 |

> **用途**：比较各 worker 的 `downstream_cx_active`，可以发现连接分配是否均衡。若某个 worker 承载的连接数远高于其他 worker，说明负载不均，可能需要排查 SO_REUSEPORT 配置或连接来源的规律性。

---

### Listener Manager 统计（`listener_manager.*`）

追踪 Listener 的控制平面生命周期：

| 指标名 | 含义 |
|---|---|
| `listener_added` | 新增 Listener 的次数 |
| `listener_modified` | 修改 Listener 的次数 |
| `listener_removed` | 删除 Listener 的次数 |
| `listener_stopped` | 停止（但未删除）的 Listener 次数 |
| `listener_create_success` | 成功将 Listener 传播到所有 worker 的次数 |
| `listener_create_failure` | 传播失败的次数 |
| `total_listeners_warming` | 当前处于 warming 状态的 Listener 数量（Gauge） |
| `total_listeners_active` | 当前处于活跃状态的 Listener 数量（Gauge） |
| `total_listeners_draining` | 当前处于 draining 状态的 Listener 数量（Gauge） |
| `total_filter_chains_draining` | 当前处于 draining 状态的 Filter Chain 数量（Gauge） |
| `workers_started` | 标志位（1/0），表示 Listener 是否已完成在所有 worker 上的初始化 |

---

## 监控最佳实践

基于上述统计指标，以下是监控 Envoy Listener 的关键建议：

1. **连接限制监控**：持续观察 `downstream_cx_overflow` 和 `downstream_global_cx_overflow`。若这些计数器持续增长，说明连接上限配置过低或下游流量异常，需要调整 `max_connections` 或扩容。

2. **配置错误检测**：`no_filter_chain_match` 增长意味着有连接无法匹配任何 Filter Chain，通常是配置错误的信号（如 SNI 不匹配、ALPN 协议列表遗漏等）。

3. **滚动更新监控**：在通过 LDS 执行配置更新时，监控 `total_listeners_draining` 和 `total_filter_chains_draining` 可以确认旧 Listener/Chain 的排水是否按预期完成，避免长时间 drain 导致资源占用。

4. **Worker 负载均衡**：比较各 `listener.<address>.worker_N.downstream_cx_active`，确保各 worker 线程负载均衡。

5. **TLS 审计**：定期检查 `ssl.versions.<version>` 计数器，确保没有客户端仍在使用 TLSv1.0 或 TLSv1.1 等不安全版本。`ssl.session_reused` 比率低时，可考虑优化 TLS session cache 配置以提升性能。

6. **证书过期告警**：为 `ssl.certificate.<cert_name>.expiration_unix_time_seconds` 设置告警，在证书到期前及时触发续期流程。

---

## 相关主题

- [Listener Discovery Service (LDS)](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/lds) — 动态 Listener 管理 API
- [Listener Statistics](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/stats) — 完整统计指标参考
- [Listener Filters](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listener_filters/listener_filters) — Listener 层过滤器（TLS Inspector、HTTP Inspector 等）
- [Network Filters](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/network_filters/network_filters) — L3/L4 网络过滤器
- [UDP Listener Filters](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/udp_filters/udp_filters) — UDP 协议过滤器
- [Listeners Architecture Overview](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/listeners/listeners) — 架构概览
- [Cluster Configuration](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster_manager) — 与 Listener 配合使用的上游集群配置
- [xDS API](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol) — Envoy 动态配置协议总览（包含 LDS、RDS、CDS、EDS）
- [Overload Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/overload_manager/overload_manager) — 过载保护，与 `downstream_cx_overload_reject` 指标相关
