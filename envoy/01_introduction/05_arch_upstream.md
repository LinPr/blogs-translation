# Architecture - Upstream Clusters

上游集群（Upstream Clusters）是 Envoy 连接外部服务的核心抽象。Cluster Manager 统一管理所有上游集群，向 filter 提供获取连接的 API，屏蔽了服务发现、健康检查、负载均衡、连接池等底层复杂性。

---

## Cluster Manager

### 职责

- 提供 L3/L4 连接或 HTTP 连接池句柄给 filter 使用
- 透明地管理 HTTP/1.1、HTTP/2、HTTP/3 协议选择
- 处理主机可用性、健康状态、负载均衡、线程本地存储、连接类型（TCP/UDS）

### 配置方式

- **静态配置**：在初始配置文件中定义
- **动态 CDS**：通过 Cluster Discovery Service API 获取，支持集中管理、减少重启

### Cluster Warming（集群预热）

集群在可用前须完成"预热"：

1. 初始服务发现加载（DNS 解析、EDS 更新等）
2. 初始主动健康检查（如已配置）

**预热期间行为：**
- 新集群：对 Envoy 不可见，HTTP 路由返回 404/503
- 更新集群：旧集群继续服务，新集群预热完成后原子切换，无中断

---

## 服务发现（Service Discovery）

Envoy 设计基于最终一致性（eventual consistency），与主动健康检查配合做路由决策。

### 发现类型

| 类型 | 特点 |
|------|------|
| **Static** | 直接在配置中写明 IP/端口或 Unix socket |
| **Strict DNS** | 持续异步解析 DNS，每个返回的 IP 成为一个 host；0个结果=集群无 host |
| **Logical DNS** | 只使用 DNS 返回的第一个 IP 建立新连接，连接不会因解析变化而断开；适合大规模 Web 服务 |
| **Original Destination** | 用于 iptables REDIRECT/TPROXY 或 Proxy Protocol 重定向连接，路由到连接元数据中的目标地址 |
| **EDS (Endpoint Discovery Service)** | 通过 xDS gRPC/REST API 获取；支持负载均衡权重、canary 状态、zone 等丰富属性，是推荐方式 |
| **Custom Cluster** | 通过 `cluster_type` 字段指定自定义发现逻辑 |

### 最终一致性路由决策矩阵

| 发现状态 | 健康检查通过 | 健康检查失败 |
|----------|-------------|-------------|
| **已发现** | 路由 | 不路由 |
| **未发现** | 路由 | 不路由 / 删除 |

即：发现服务失败不会立即剔除通过健康检查的主机，系统在发现服务故障时仍能继续工作。

### 关键配置字段

- `respect_dns_ttl` — 基于 TTL 控制刷新
- `dns_refresh_rate` — DNS 刷新间隔（默认 5000ms）
- `dns_failure_refresh_rate` — 故障时的刷新率
- `cleanup_interval` — Original Destination 模式下未使用 host 的清理间隔（默认 5000ms）

---

## 健康检查（Health Checking）

### 主动健康检查协议

| 协议 | 机制 |
|------|------|
| HTTP | 发送 HTTP 请求，期望返回特定状态码（默认200） |
| gRPC | 发送 gRPC 请求，期望200响应 |
| L3/L4 TCP | 发送可配置字节缓冲区，主机须回显 |
| Redis | 发送 PING，期望 PONG；可选 `EXISTS <key>` |
| Thrift | 发送 Thrift 请求，期望成功响应 |

健康检查通过集群配置的 transport socket 运行（TLS 集群使用 TLS 健康检查）。

### Per-Member 健康检查配置

单个 endpoint 可覆盖健康检查目标地址/端口：

```yaml
load_assignment:
  endpoints:
  - lb_endpoints:
    - endpoint:
        health_check_config:
          port_value: 8080
        address:
          socket_address:
            address: localhost
            port_value: 80
```

### HTTP 健康检查过滤器

在大规模 mesh 中减少健康检查扇出（fan-out）。四种操作模式：

| 模式 | 行为 |
|------|------|
| No pass-through | Envoy 根据自身 drain 状态返回 200/503 |
| No pass-through (upstream-based) | 基于上游集群最小健康百分比 |
| Pass-through | 每个请求转发给本地服务 |
| Pass-through with caching | 转发并缓存结果（推荐大规模场景） |

### 快速失败

`/healthcheck/fail` admin endpoint 可触发立即 drain。上游返回 `x-envoy-immediate-health-check-fail` header 时，Envoy 立即将该主机标记为失败。

### 健康检查身份验证

`service_name_matcher` 配置：Envoy 将响应中的 `x-envoy-upstream-healthchecked-cluster` header 与配置的 matcher 比对，不匹配则视为检查失败。防止 IP 复用导致错误通过。

### 降级健康（Degraded Health）

上游响应 `x-envoy-degraded` header 表示降级状态。降级主机留在轮转中但优先级降低，仅在健康主机不足时接受流量。

---

## 连接池（Connection Pooling）

Envoy 在各协议之上构建**抽象连接池**，filter 代码无需感知底层是否支持多路复用。

### 各协议行为

| 协议 | 特点 |
|------|------|
| HTTP/1.1 | 无管道化（no pipelining），每连接一次一请求 |
| HTTP/2 | 单连接多路复用；理想情况单连接；GOAWAY 或达到 max_requests_per_connection 时连接 drain |
| HTTP/3 | 类似 HTTP/2，运行在 UDP/QUIC |

HTTP/2 是反向代理场景下**推荐的通信协议**。

### 自动协议选择

正向代理场景使用 `AutoHttpConfig`（通过 `http_protocol_options`）：
- 默认：TCP + ALPN 选择 HTTP/2 或 HTTP/1.1
- HTTP/3 需配置 `alternate_protocols_cache_options`
- HTTP/3 仅在服务端通过 HTTP Alternative Services 广播支持时尝试
- 回退：先尝试 QUIC，300ms 后如未建立则切换 TCP

### Happy Eyeballs（RFC 8305）

- LOGICAL_DNS 集群：设置 `DnsLookupFamily` 为 `ALL`
- EDS 集群：通过 `additional_addresses` 指定额外 IP
- 按 Happy Eyeballs 规范排序地址，首地址立即尝试，300ms 后向下一地址发起备用连接

### 连接池分配

每个主机可能有**多个连接池**，基于：
- 路由优先级
- Socket 选项
- Transport socket（TLS）选项
- 下游 filter state 对象

每个 worker 线程维护独立的连接池。例：2 worker 线程 + 支持 HTTP/1 和 HTTP/2 的集群 = 至少4个连接池。

---

## 负载均衡（Load Balancing）

### 支持的负载均衡算法

**加权轮询（Weighted Round Robin）**
按顺序遍历上游 host，根据权重调整频率。

**客户端侧加权轮询（Client-Side Weighted Round Robin）**
从上游的 ORCA 负载报告中导出 endpoint 权重：
```
weight = qps / (utilization + eps/qps × error_utilization_penalty)
```

**加权最少请求（Weighted Least Request）**
- 等权重：P2C（Power of Two Choices），从随机选出的N个host（默认2）中选活跃请求最少的
- 不等权重：动态权重 = `load_balancing_weight / (active_requests + 1)^active_request_bias`

**Ring Hash（Ketama 一致性哈希）**
将每个 host 按地址哈希映射到虚拟环，请求路由到顺时针最近的 host。权重影响环上的占比。可通过 endpoint 元数据覆盖哈希键：
```yaml
filter_metadata:
  envoy.lb:
    hash_key: "YOUR HASH KEY"
```

**Maglev（Google Maglev 一致性哈希）**
固定表大小 65,537。比 Ring Hash 构建和选择更快（约10×/5×），但 host 变化时更多 key 迁移（约2×）。

**Random（随机）**
在未配置健康检查时优于轮询，避免对故障 host 相邻主机的偏向。

### 优先级与降级端点

- 支持多优先级，流量先路由到高优先级
- 降级端点（degraded endpoints）：健康但标记为降级，仅在健康端点不足时使用

### Locality 感知路由

基于地理位置/zone 的权重路由，配合过度提供因子（Overprovisioning Factor）处理 zone 级故障转移。

### Panic 阈值

当健康主机比例低于阈值（默认50%）时，进入 panic 模式，对所有主机进行负载均衡（忽略健康状态），防止过度路由到少数健康主机导致雪崩。

---

## 异常检测（Outlier Detection）

被动健康检查：动态识别表现不佳的上游 host 并将其从负载均衡池中移除。

### 错误分类

- **外部错误（transaction errors）**：上游返回错误（HTTP 500、Redis 错误响应等）
- **本地来源错误（local origin errors）**：Envoy 侧失败（超时、TCP reset、连接拒绝）

默认两类共用一个计数桶；设置 `split_external_local_origin_errors=true` 可独立追踪和执行。

### 检测类型

| 类型 | 触发条件 | 关键配置 |
|------|----------|----------|
| Consecutive 5xx | N个连续错误 | `consecutive_5xx` |
| Consecutive Gateway Failure | N个连续 502/503/504+本地失败 | `consecutive_gateway_failure` |
| Consecutive Local Origin Failure | N个本地失败（仅 split 模式） | `consecutive_local_origin_failure` |
| Success Rate | 统计异常值（与集群均值比较） | `success_rate_stdev_factor` |
| Failure Percentage | host 失败率超过阈值 | `failure_percentage_threshold` |
| Degraded Host | 返回 `x-envoy-degraded` header | `detect_degraded_hosts: true` |

### 驱逐算法

1. 识别为异常 host
2. 检查已驱逐数量是否低于 `max_ejection_percent`，否则跳过
3. 驱逐时长 = `base_ejection_time × ejection_count`，上限 `max_ejection_time`
4. 每个 `interval` 检查时递减倍数；完全恢复约需 `(max_ejection_time / base_ejection_time) × interval` 秒
5. 驱逐期满自动重新加入轮转

### 降级 vs 驱逐

- **降级**：留在轮转中但优先级低，仅在健康 host 不足时使用
- **驱逐**：完全从负载均衡中移除（panic 阈值场景除外）

主动健康检查成功可解除驱逐并清除计数器。

---

## 熔断（Circuit Breaking）

在网络层面强制执行失败快速（fast failure）和下游背压（back pressure），无需各应用单独配置。

### 熔断类型

| 类型 | 限制对象 | 溢出计数器 |
|------|----------|------------|
| Max connections | 到所有集群 host 的总连接数 | `upstream_cx_overflow` |
| Max pending requests | 等待连接的排队请求 | `upstream_rq_pending_overflow` |
| Max requests | 所有 host 上的进行中请求 | `upstream_rq_active_overflow` |
| Max active retries | 并发重试数 | `upstream_rq_retry_overflow` |
| Max concurrent connection pools | 同时实例化的连接池数 | `upstream_cx_pool_overflow` |

### 关键行为

- **连接数**：即使超限，Envoy 保证选定 host 至少获得一个连接
- **HTTP/2 Pending**：无 `max_concurrent_streams` 限制时，所有请求复用单连接，pending breaker 只在无连接时才触发
- **重试**：应激进设置重试熔断，防止重试风暴；推荐使用 retry budgets 替代静态限制
- **实现一致性**：Worker 共享熔断限制，多线程竞争可能导致轻微超出

### 默认值与配置

- 默认启用；默认值适中（如每集群1024个连接）
- 禁用方法：将阈值设为最大允许值
- 触发熔断的 HTTP 请求会收到 `x-envoy-overloaded` 响应头（由 router filter 设置）
- 剩余容量可通过集群统计指标观测

---

## 聚合集群（Aggregate Cluster）与复合集群（Composite Cluster）

### Aggregate Cluster
将多个集群的优先级集合线性化，实现跨集群的优先级路由和故障转移。

### Composite Cluster
用于特定场景（如按内容路由到不同上游），支持集群选择、重试策略协调，与 Aggregate Cluster 的主要区别在于选择逻辑不同。

---

## 相关主题

- `03_configuration/08_upstream_clusters.md` — 上游集群配置参考
- `05_faq/06_load_balancing.md` — 负载均衡常见问题
- `01_introduction/09_life_of_a_request.md` — 请求完整生命周期
