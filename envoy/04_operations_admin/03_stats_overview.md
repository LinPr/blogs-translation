# Statistics Overview

Envoy 内置了完善的统计（Statistics）子系统，可根据服务器配置输出大量运行时指标。这些指标覆盖连接、请求、负载均衡、健康检查、熔断、TLS 等各个维度，是 Envoy 可观测性架构的核心组成部分。统计数据既可通过本地 Admin 接口实时查询，也可通过多种 Sink 推送到外部监控后端（如 statsd、DogStatsD、Prometheus/OpenTelemetry 等）。

---

## 访问统计数据

### Admin 接口

最简单的查看方式是通过 Envoy 内置的 Admin 接口：

```
GET /stats
```

返回所有当前可用的统计项及其当前值，格式为 `name: value`（或 Prometheus 格式，使用 `/stats?format=prometheus`）。

### 远程推送（Stat Sinks）

生产环境中通常将统计数据推送到集中式监控系统。Envoy 在 `stats_sinks` 字段中配置一个或多个 Sink：

```yaml
stats_sinks:
  - name: envoy.stat_sinks.statsd
    typed_config:
      "@type": type.googleapis.com/envoy.config.metrics.v3.StatsdSink
      tcp_cluster_name: my-statsd-cluster
      prefix: envoy-prod
```

---

## 统计类型

Envoy 的所有统计项属于以下四种类型之一：

| 类型 | 说明 |
|------|------|
| **Counter** | 单调递增计数器，只增不减，如总请求数、错误数 |
| **Gauge** | 可增可减的瞬时值，如当前活跃连接数、当前等待请求数 |
| **Histogram** | 值分布统计（延迟、大小等），输出百分位数（p50/p75/p99/p99.9） |
| **Text Readout** | 纯文本统计，用于记录版本号、构建信息等字符串值 |

Counter 和 Gauge 的区别体现了"累积值 vs 当前状态"的设计哲学：Counter 适合通过差值计算速率（rate），Gauge 适合直接反映系统当前状态。

---

## 统计命名规范

统计名称采用点分层级结构，冒号（`:`）会被替换为下划线（`_`）。常见的命名根（root）如下：

| 范围 | 根前缀 |
|------|--------|
| 全局 Cluster Manager | `cluster_manager.` |
| 每个 Cluster | `cluster.<name>.` |
| 健康检查 | `cluster.<name>.health_check.` |
| 异常点检测 | `cluster.<name>.outlier_detection.` |
| 熔断器 | `cluster.<name>.circuit_breakers.<priority>.` |
| TLS | `cluster.<name>.ssl.` |
| HTTP 连接管理器 | `http.<stat_prefix>.` |
| HTTP/2 编解码器 | `http2.` |
| 区域感知路由 | `cluster.<name>.zone.<from_zone>.<to_zone>.` |

---

## Stat Sinks 配置详解

### StatsdSink（UDP/TCP statsd）

标准 statsd 协议，不支持 Tag，适合传统 statsd 架构：

```json
{
  "name": "envoy.stat_sinks.statsd",
  "typed_config": {
    "@type": "type.googleapis.com/envoy.config.metrics.v3.StatsdSink",
    "address": {
      "socket_address": {
        "address": "127.0.0.1",
        "port_value": 8125
      }
    },
    "prefix": "envoy-prod"
  }
}
```

- `address` 与 `tcp_cluster_name` 互斥，二选一
- 默认前缀为 `envoy`，自定义前缀示例：`envoy-prod.test_counter:1|c`

### DogStatsdSink（DogStatsD 带 Tag）

DogStatsD 格式支持标签（Tag），与 Datadog 等监控平台兼容：

```json
{
  "name": "envoy.stat_sinks.dog_statsd",
  "typed_config": {
    "@type": "type.googleapis.com/envoy.config.metrics.v3.DogStatsdSink",
    "address": {
      "socket_address": { "address": "127.0.0.1", "port_value": 8125 }
    },
    "prefix": "my-service",
    "max_bytes_per_datagram": 1432
  }
}
```

`max_bytes_per_datagram` 控制每个 UDP 数据报的最大字节数，**不应超过网络 MTU**，支持将多个指标批量打包发送。

### HystrixSink

通过 SSE（Server-Sent Events）推送流式数据，用于 Hystrix Dashboard 可视化：

```json
{
  "name": "envoy.stat_sinks.hystrix",
  "typed_config": {
    "@type": "type.googleapis.com/envoy.config.metrics.v3.HystrixSink",
    "num_buckets": 10
  }
}
```

- 通过 Admin 接口 `GET /hystrix_event_stream` 访问
- 滚动窗口：`rolling_window(ms) = stats_flush_interval(ms) * num_of_buckets`
- **注意**：一个 Envoy 实例只能配置一个 HystrixSink

### 其他内置 Sink

| Sink 名称 | 说明 |
|-----------|------|
| `envoy.stat_sinks.graphite_statsd` | Graphite 兼容格式 |
| `envoy.stat_sinks.metrics_service` | gRPC MetricsService |
| `envoy.stat_sinks.open_telemetry` | OTLP 协议 |
| `envoy.stat_sinks.wasm` | Wasm 自定义导出 |

---

## 标签提取（Tag Extraction）

标签提取是 Envoy 统计系统的关键设计：从层级化 stat 名称中提取维度信息，将扁平的点分名称转化为带 Tag 的多维指标，便于在 DogStatsD / Prometheus 等系统中按维度聚合查询。

### 工作原理

Tag Specifier 使用正则表达式匹配 stat 名称：
- 第一个捕获组（outer group）标记**从名称中删除**的部分
- 第二个捕获组（inner group，嵌套在第一个内）成为 **Tag 的值**
- 若只有一个捕获组，则同时用作被删除的部分和 Tag 值

### 配置示例

```json
{
  "stats_config": {
    "use_all_default_tags": true,
    "allow_default_tag_overrides": false,
    "stats_tags": [
      {
        "tag_name": "envoy.cluster_name",
        "regex": "^cluster\\.((.+?)\\.)"
      },
      {
        "tag_name": "my.fixed.tag",
        "fixed_value": "production"
      }
    ]
  }
}
```

### 提取示例

**示例 1**：从 `cluster.foo_cluster.upstream_rq_timeout` 提取集群名：
- 正则：`^cluster\\.((.+?)\\.)`
- 提取后 stat 名称：`cluster.upstream_rq_timeout`
- Tag：`envoy.cluster_name=foo_cluster`

**示例 2**：从 `http.connection_manager_1.user_agent.ios.downstream_cx_total` 提取多个 Tag：
- 第一个 specifier 提取 `ios` → Tag `envoy.http_user_agent`
- 第二个 specifier 提取 `connection_manager_1` → Tag `envoy.http_conn_manager_prefix`
- 最终 stat 名称：`http.user_agent.downstream_cx_total`

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `use_all_default_tags` | `true` | 应用内置默认正则（`well_known_names.h`） |
| `allow_default_tag_overrides` | `false` | 自定义与内置同名时是否覆盖内置 |

---

## 统计过滤（StatsMatcher）

通过 `stats_matcher` 控制哪些统计项被实际创建，**减少内存占用**：

```json
{
  "stats_config": {
    "stats_matcher": {
      "inclusion_list": {
        "patterns": [
          {"prefix": "cluster."},
          {"prefix": "http."},
          {"exact": "server.live"}
        ]
      }
    }
  }
}
```

三种模式互斥，只能选一：

| 模式 | 说明 |
|------|------|
| `reject_all` | 拒绝所有统计项（通常用于调试） |
| `exclusion_list` | 黑名单：拒绝匹配的统计项 |
| `inclusion_list` | 白名单：只保留匹配的统计项 |

> **警告**：排除统计项可降低内存占用，但**可能以未记录的方式影响 Envoy 行为**，使用前需充分测试。

---

## Histogram Bucket 配置

Histogram 桶边界决定延迟/大小分布的精度，可针对特定 stat 单独配置：

```json
{
  "stats_config": {
    "histogram_bucket_settings": [
      {
        "match": {"prefix": "cluster.my-service.upstream_rq_time"},
        "buckets": [1, 5, 10, 25, 50, 100, 250, 500, 1000, 5000]
      }
    ]
  }
}
```

- `match` 对**标签提取前**的原始 stat 名称进行匹配
- 默认桶边界（毫秒）：`[0.5, 1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 30000, 60000, 300000, 600000, 1800000, 3600000]`
- `bins` 参数控制 circllhist 每个时间序列的 thread-local histogram bins，默认 100

---

## HTTP 连接管理器统计（`http.<stat_prefix>.`）

### 连接统计

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `downstream_cx_total` | Counter | 总连接数 |
| `downstream_cx_ssl_total` | Counter | TLS 连接总数 |
| `downstream_cx_http1_total` | Counter | HTTP/1.1 连接总数 |
| `downstream_cx_http2_total` | Counter | HTTP/2 连接总数 |
| `downstream_cx_http3_total` | Counter | HTTP/3 连接总数 |
| `downstream_cx_active` | Gauge | 当前活跃连接数 |
| `downstream_cx_destroy` | Counter | 已销毁连接总数 |
| `downstream_cx_destroy_remote` | Counter | 因远端关闭而销毁的连接数 |
| `downstream_cx_destroy_local` | Counter | 因本端关闭而销毁的连接数 |
| `downstream_cx_protocol_error` | Counter | 协议错误总数 |
| `downstream_cx_length_ms` | Histogram | 连接持续时间（毫秒） |
| `downstream_cx_drain_close` | Counter | 因 drain 而关闭的连接数 |
| `downstream_cx_idle_timeout` | Counter | 因空闲超时关闭的连接数 |
| `downstream_cx_max_duration_reached` | Counter | 因达到最大连接时长而关闭的连接数 |
| `downstream_cx_overload_disable_keepalive` | Counter | 因过载禁用 HTTP/1.x keepalive 的连接数 |
| `downstream_cx_upgrades_total` | Counter | 成功升级的连接数（如 WebSocket） |

### 请求统计

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `downstream_rq_total` | Counter | 总请求数 |
| `downstream_rq_active` | Gauge | 当前活跃请求数 |
| `downstream_rq_completed` | Counter | 已完成（有响应）的请求数 |
| `downstream_rq_1xx` | Counter | 1xx 响应数 |
| `downstream_rq_2xx` | Counter | 2xx 响应数 |
| `downstream_rq_3xx` | Counter | 3xx 响应数 |
| `downstream_rq_4xx` | Counter | 4xx 响应数 |
| `downstream_rq_5xx` | Counter | 5xx 响应数 |
| `downstream_rq_time` | Histogram | 请求/响应完整时间（毫秒） |
| `downstream_rq_idle_timeout` | Counter | 因空闲超时关闭的请求数 |
| `downstream_rq_timeout` | Counter | 因请求路径超时关闭的请求数 |
| `downstream_rq_overload_close` | Counter | 因 Envoy 过载关闭的请求数 |
| `downstream_rq_too_large` | Counter | 因 body 过大返回 413 的请求数 |
| `downstream_rq_rx_reset` | Counter | 收到的请求 reset 数 |
| `downstream_rq_tx_reset` | Counter | 发送的请求 reset 数 |

### HTTP/2 编解码器统计（`http2.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `header_overflow` | Counter | 因请求头超限 reset 的连接数 |
| `rx_reset` / `tx_reset` | Counter | 收到/发出的 RST_STREAM 帧数 |
| `streams_active` | Gauge | 编解码器层面的活跃流数 |
| `inbound_empty_frames_flood` | Counter | 因连续空负载帧超限终止的连接数 |
| `outbound_flood` | Counter | 因出站帧超限终止的连接数 |
| `pending_send_bytes` | Gauge | 等待窗口打开的缓冲 body 字节数 |

### 追踪统计（`http.<stat_prefix>.tracing.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `random_sampling` | Counter | 随机采样决策为可追踪的次数 |
| `client_enabled` | Counter | 因 `x-envoy-force-trace` 头决策为可追踪的次数 |
| `not_traceable` | Counter | 因 request ID 决策为不可追踪的次数 |
| `health_check` | Counter | 因健康检查决策为不可追踪的次数 |

---

## 上游集群统计（`cluster.<name>.`）

### 连接统计

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `upstream_cx_total` | Counter | 总连接数 |
| `upstream_cx_active` | Gauge | 当前活跃连接数 |
| `upstream_cx_http1_total` | Counter | HTTP/1.1 连接总数 |
| `upstream_cx_http2_total` | Counter | HTTP/2 连接总数 |
| `upstream_cx_http3_total` | Counter | HTTP/3 连接总数 |
| `upstream_cx_connect_fail` | Counter | 连接失败总数 |
| `upstream_cx_connect_timeout` | Counter | 连接超时总数 |
| `upstream_cx_idle_timeout` | Counter | 空闲超时总数 |
| `upstream_cx_max_duration_reached` | Counter | 达到最大连接时长而关闭的连接数 |
| `upstream_cx_overflow` | Counter | 连接熔断器溢出次数 |
| `upstream_cx_connect_ms` | Histogram | 连接建立耗时（毫秒） |
| `upstream_cx_length_ms` | Histogram | 连接生命周期（毫秒） |
| `upstream_cx_destroy` | Counter | 已销毁连接总数 |
| `upstream_cx_destroy_local` | Counter | 本端销毁的连接数 |
| `upstream_cx_destroy_remote` | Counter | 远端销毁的连接数 |
| `upstream_cx_destroy_with_active_rq` | Counter | 销毁时有 1+ 活跃请求的连接数 |
| `upstream_cx_rx_bytes_total` | Counter | 接收字节总数 |
| `upstream_cx_tx_bytes_total` | Counter | 发送字节总数 |
| `upstream_cx_protocol_error` | Counter | 连接协议错误总数 |
| `upstream_cx_none_healthy` | Counter | 尝试连接时无健康主机的次数 |

### 请求统计

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `upstream_rq_total` | Counter | 总请求数 |
| `upstream_rq_active` | Gauge | 当前活跃请求数 |
| `upstream_rq_pending_total` | Counter | 等待连接池分配连接的请求数 |
| `upstream_rq_pending_overflow` | Counter | 连接池或请求熔断器溢出的请求数 |
| `upstream_rq_per_cx` | Histogram | 每个上游连接处理的请求数 |
| `upstream_rq_cancelled` | Counter | 获取连接前被取消的请求数 |
| `upstream_rq_timeout` | Counter | 等待响应超时的请求数 |
| `upstream_rq_max_duration_reached` | Counter | 达到最大请求时长而关闭的请求数 |
| `upstream_rq_per_try_timeout` | Counter | 达到 per-try 超时的请求数 |
| `upstream_rq_rx_reset` | Counter | 远端 reset 的请求数（带错误） |
| `upstream_rq_tx_reset` | Counter | 本端 reset 的请求数 |
| `upstream_rq_retry` | Counter | 重试总次数 |
| `upstream_rq_retry_success` | Counter | 重试成功次数 |
| `upstream_rq_retry_overflow` | Counter | 因熔断或重试预算耗尽未重试的请求数 |

### 动态 HTTP 统计

这些统计由内部系统和过滤器（如 router filter）发出，只统计**最终下发给下游的响应**：

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `upstream_rq_completed` | Counter | 完成的上游请求总数 |
| `upstream_rq_2xx` / `upstream_rq_3xx` / `upstream_rq_4xx` / `upstream_rq_5xx` | Counter | 聚合响应码统计 |
| `upstream_rq_200` / `upstream_rq_404` / `upstream_rq_503` | Counter | 具体响应码统计 |
| `upstream_rq_time` | Histogram | 请求耗时（毫秒） |

**重要区别**：触发重试的响应计入 `retry.*`，不计入此处。例如 `503 → 503 → 200` 序列：`retry.upstream_rq_503 = 2`，`upstream_rq_503 = 0`，`upstream_rq_200 = 1`。

### 重试统计（`cluster.<name>.retry.`）

追踪触发重试但**未下发给下游**的响应：

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `upstream_rq_2xx` / `5xx` | Counter | 触发重试的聚合响应码 |
| `upstream_rq_503` | Counter | 触发重试的具体响应码 |

### 成员统计

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `membership_change` | Counter | 集群成员变更总次数 |
| `membership_healthy` | Gauge | 健康成员数（health check + outlier detection） |
| `membership_degraded` | Gauge | 降级成员数 |
| `membership_total` | Gauge | 成员总数 |

---

## 健康检查统计（`cluster.<name>.health_check.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `attempt` | Counter | 尝试健康检查次数 |
| `success` | Counter | 成功的健康检查次数 |
| `failure` | Counter | 失败的健康检查次数（含立即失败和网络失败） |
| `passive_failure` | Counter | 被动事件导致的失败（如 `x-envoy-immediate-health-check-fail`） |
| `network_failure` | Counter | 网络错误导致的失败 |
| `healthy` | Gauge | 当前健康成员数 |

---

## 异常点检测统计（`cluster.<name>.outlier_detection.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `ejections_enforced_total` | Counter | 所有类型的强制驱逐总数 |
| `ejections_active` | Gauge | 当前被驱逐的主机数 |
| `ejections_overflow` | Counter | 因超过最大驱逐百分比而中止的驱逐数 |
| `ejections_enforced_consecutive_5xx` | Counter | 强制连续 5xx 驱逐数 |
| `ejections_detected_consecutive_5xx` | Counter | 检测到连续 5xx 驱逐数（含未强制执行） |
| `ejections_enforced_success_rate` | Counter | 强制成功率异常驱逐数 |
| `ejections_detected_success_rate` | Counter | 检测到成功率异常驱逐数（含未强制执行） |

---

## 熔断器统计（`cluster.<name>.circuit_breakers.<priority>.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `cx_open` | Gauge | 连接熔断器状态（0=未达上限, 1=已达上限） |
| `cx_pool_open` | Gauge | 连接池熔断器状态 |
| `rq_pending_open` | Gauge | 等待请求熔断器状态 |
| `rq_open` | Gauge | 请求熔断器状态 |
| `rq_retry_open` | Gauge | 重试熔断器状态 |
| `remaining_cx` | Gauge | 距离限制的剩余连接数（需 `track_remaining: true`） |
| `remaining_pending` | Gauge | 距离限制的剩余等待请求数 |
| `remaining_rq` | Gauge | 距离限制的剩余请求数 |
| `remaining_retries` | Gauge | 距离限制的剩余重试数 |

> **注意**：`remaining_*` 指标默认不生成，需在熔断器配置中设置 `track_remaining: true`。

---

## TLS 统计（`cluster.<name>.ssl.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `connection_error` | Counter | TLS 连接错误（不含证书验证失败） |
| `handshake` | Counter | 成功的 TLS 握手数 |
| `session_reused` | Counter | 成功的 TLS 会话复用数 |
| `fail_verify_no_cert` | Counter | 因缺少客户端证书失败的次数 |
| `fail_verify_error` | Counter | 因 CA 验证失败的次数 |
| `fail_verify_san` | Counter | 因 SAN 验证失败的次数 |
| `fail_verify_cert_hash` | Counter | 因证书 pinning 验证失败的次数 |
| `ciphers.<cipher>` | Counter | 各加密套件的成功连接数 |
| `versions.<version>` | Counter | 各 TLS 协议版本的成功连接数 |

---

## 负载均衡统计

### 通用负载均衡统计（`cluster.<name>.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `lb_healthy_panic` | Counter | LB 处于 panic 模式时的请求数 |
| `lb_zone_routing_all_directly` | Counter | 所有请求发往同一区域的次数 |
| `lb_zone_routing_sampled` | Counter | 部分请求发往同一区域的次数 |
| `lb_zone_routing_cross_zone` | Counter | 需要跨区路由的次数 |
| `lb_local_cluster_not_ok` | Counter | 本地主机集不可用或处于 panic 的次数 |

### Ring Hash LB 统计（`cluster.<name>.ring_hash_lb.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `size` | Gauge | 哈希环上的总主机哈希数 |
| `min_hashes_per_host` | Gauge | 单个主机的最小哈希数 |
| `max_hashes_per_host` | Gauge | 单个主机的最大哈希数 |

### Maglev LB 统计（`cluster.<name>.maglev_lb.`）

| 统计名称 | 类型 | 说明 |
|----------|------|------|
| `min_entries_per_host` | Gauge | 单个主机的最小表条目数 |
| `max_entries_per_host` | Gauge | 单个主机的最大表条目数 |

---

## 设计原则与最佳实践

### 为什么区分 Counter 和 Gauge？

Counter 和 Gauge 的设计体现了不同的监控哲学：
- **Counter**：记录"发生了多少次"，适合计算速率（rate）和增量（delta）。监控系统通过对 Counter 求导获得 QPS、错误率等。
- **Gauge**：记录"当前是什么"，适合告警和容量规划。如 `active_connections` 高表示负载高，`healthy` 为 0 表示服务不可用。

### 统计命名的层级化设计

Envoy 统计名采用点分层级结构，这使得：
1. **易于过滤**：通过前缀匹配快速找到相关指标（如 `cluster.my-service.*`）
2. **支持 Tag 提取**：通过正则从层级名称中提取维度，转换为多维时序数据
3. **namespace 隔离**：不同组件的统计项通过根前缀自然隔离（`http.` vs `cluster.`）

### 标签提取的权衡

标签提取将扁平的统计名转换为多维时序数据，有利于灵活聚合查询，但也带来权衡：
- **优点**：可按集群、区域、响应码等维度任意聚合；单个指标名更简洁
- **缺点**：高基数 Tag（如 user_id）会导致时序数量爆炸；部分存储后端（如 Graphite）不支持 Tag

建议只提取低基数、有业务意义的维度（集群名、服务版本、区域等），避免提取请求级别的唯一标识。

### 统计过滤的使用场景

在以下场景考虑使用 `stats_matcher`：
- **内存受限环境**：Envoy 每个统计项都占用内存，禁用不需要的统计可显著降低内存占用
- **高基数场景**：动态生成大量集群/路由时，统计项数量可能达到数万甚至数十万
- **合规要求**：某些敏感环境可能禁止导出特定指标

但需注意，排除统计项可能影响 Envoy 内部逻辑（如自适应并发控制、过载保护等依赖统计），生产环境使用前需充分测试。

---

## 相关主题

- **HTTP Connection Manager 配置**：详细的 HTTP 连接管理器配置选项和行为
- **Cluster Manager 配置**：上游集群管理、服务发现、负载均衡配置
- **Health Checking**：主动健康检查和被动健康检查（异常点检测）配置
- **Circuit Breaking**：熔断器配置、阈值设置、降级策略
- **Observability 最佳实践**：如何构建基于 Envoy 统计的完整可观测性体系
- **Admin Interface**：Admin API 的其他端点和管理功能
- **Runtime Configuration**：运行时动态配置和特性开关
- **Metrics Sinks**：各种 Sink 的详细配置（Prometheus、OpenTelemetry、StatsD 等）
- **Tracing**：分布式追踪配置和集成（Jaeger、Zipkin、OpenTelemetry）
- **Access Logging**：访问日志配置、格式化、过滤
