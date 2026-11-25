# Observability Configuration

Envoy 提供了完整的可观测性体系，涵盖统计指标（Statistics）、指标导出（Stat Sinks）、应用日志（Application Logging）和访问日志（Access Logging）四个核心维度。这四个维度协同工作，使运维人员能够全面了解 Envoy 的运行状态、流量特征和异常情况，是生产环境中诊断问题、监控性能的基础设施。

---

## Statistics（统计指标）

### 概述

Envoy 内部维护着大量统计指标，用于反映服务器和各子系统的运行状态。所有服务器级别的指标以 `server.` 为前缀，指标类型分为三种：

- **Gauge**：当前状态值，可升可降（如连接数、内存使用量）
- **Counter**：累计计数，只增不减（如请求总数、错误次数）
- **Histogram**：分布统计（如初始化耗时）

### 核心 Gauge 指标

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `server.uptime` | Gauge | 服务器启动后经过的秒数 |
| `server.concurrency` | Gauge | 当前活跃 worker 线程数 |
| `server.live` | Gauge | 服务状态：`1` 表示正在服务，`0` 表示正在 drain |
| `server.state` | Gauge | 映射到 admin API 中的 ServerInfo State 枚举值 |
| `server.version` | Gauge | SCM 派生的整数版本号，可通过 bootstrap config 覆盖 |

### 内存相关 Gauge

热重启（hot restart）期间，内存统计的语义有所不同：

| 指标名 | 说明 |
|--------|------|
| `server.memory_allocated` | 实际已分配字节数（热重启时包括新旧两个进程） |
| `server.memory_heap_size` | 已预留堆内存（热重启时仅统计新进程） |
| `server.memory_physical_size` | 估算的物理内存占用（热重启时仅统计新进程） |

> **设计说明**：热重启期间 `memory_allocated` 故意包含新旧两个进程的数据，以反映系统真实内存压力；而 `memory_heap_size` 和 `memory_physical_size` 只反映新进程，用于评估新进程本身的内存健康状况。

### 热重启相关 Gauge

| 指标名 | 说明 |
|--------|------|
| `server.hot_restart_epoch` | 通过 `--restart-epoch` CLI 参数传入 |
| `server.hot_restart_generation` | 自动从父进程递增，无需手动指定 |
| `server.parent_connections` | 旧进程的连接数 |
| `server.total_connections` | 新旧进程的总连接数 |

### 证书与 OCSP Gauge

| 指标名 | 说明 |
|--------|------|
| `server.days_until_first_cert_expiring` | 最早过期的受管证书的剩余天数 |
| `server.seconds_until_first_ocsp_response_expiring` | 最早过期的 OCSP 响应的剩余秒数 |

### 初始化 Histogram

- `server.initialization_time_ms`（Histogram）：从服务器启动到 worker 线程准备好接受连接的耗时（毫秒）。

### Bug 与配置问题 Counter

| 指标名 | 说明 |
|--------|------|
| `server.debug_assertion_failures` | 仅在编译时开启 `--define log_debug_assert_in_release=enabled` 时才会非零 |
| `server.envoy_bug_failures` | **严重**——若此值递增，应立即提交 Issue |
| `server.envoy_notifications` | **严重**——上报问题时应附带 `notification` 组件的 debug 日志 |
| `server.static_unknown_fields` | 静态配置中出现了未知字段 |
| `server.dynamic_unknown_fields` | 动态配置中出现了未知字段 |
| `server.wip_protos` | 使用了标记为 work-in-progress 的字段或消息 |

> **最佳实践**：持续监控 `server.envoy_bug_failures` 和 `server.envoy_notifications`，任何非零值都意味着需要立即关注的内部错误。

### 统计溢出 Counter

当标签基数（label cardinality）达到配置上限时，后续的指标创建和查找会被丢弃并记录：

| 指标名 | 说明 |
|--------|------|
| `server.stats_overflow.counter` | Counter 类型指标溢出次数 |
| `server.stats_overflow.gauge` | Gauge 类型指标溢出次数 |
| `server.stats_overflow.histogram` | Histogram 类型指标溢出次数 |

> **调优建议**：若 `stats_overflow.*` 持续增长，应调整 `max_obj_name_length` 或减少标签维度。

### 编译设置指标

以 `server.compilation_settings.` 为前缀：

- `fips_mode`（Gauge）：指示当前构建是否符合 FIPS 合规要求的整数值。

---

## Stat Sinks（指标导出）

### 概述

Stat Sinks 是 Envoy 将内部统计指标导出到外部系统的机制。不同的 Sink 类型支持不同的目标系统，可以根据监控架构需求灵活选择。Envoy 当前支持以下六种 Sink 类型：

### 1. Dynamic Modules Stats Sink

通过动态加载的模块实现自定义指标导出逻辑。适合需要特定导出格式或特殊处理逻辑的场景，具备高度可扩展性。

### 2. Graphite + StatsD Stat Sink

以 Graphite 或 StatsD 格式导出指标，适用于使用 Graphite、InfluxDB 或兼容 StatsD 协议的监控系统。这是最常见的 Sink 类型之一，适合大多数传统监控基础设施。

典型的 bootstrap 配置示例：

```yaml
stats_sinks:
  - name: envoy.stat_sinks.statsd
    typed_config:
      "@type": type.googleapis.com/envoy.config.metrics.v3.StatsdSink
      address:
        socket_address:
          address: 127.0.0.1
          port_value: 8125
```

### 3. Kafka Stat Sink

将统计指标发送到 Kafka Topic，支持多种序列化格式，并支持连接到需要认证的 Kafka 集群。主要文档覆盖：
- 序列化格式（指标数据的编码方式）
- 配置示例
- 认证配置（连接到安全 Broker）

### 4. OpenTelemetry Stat Sink

与 OpenTelemetry 生态系统集成，通过 OTel Metrics API 导出指标，适合采用现代可观测性标准（如 OTLP）的环境。

```yaml
stats_sinks:
  - name: envoy.stat_sinks.open_telemetry
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.stat_sinks.open_telemetry.v3.SinkConfig
      grpc_service:
        envoy_grpc:
          cluster_name: otel_collector
```

### 5. Wasm Stat Sink

允许使用 WebAssembly 模块消费统计指标，为自定义逻辑提供沙盒化的执行环境。

### 6. Wasm Stats Filter Sink

这是文档最详尽的 Sink 类型，是 Filter 层级的 Wasm Sink 变体。主要特性包括：
- 工作原理说明
- 能力边界
- 配置示例
- Wire 格式参考
- 读取节点元数据
- 性能考量
- 当前限制

---

## Application Logging（应用日志）

### 概述

应用日志是 Envoy 本身及其各过滤器输出的调试日志，与访问日志（记录每次请求/连接）不同。应用日志主要用于调试 Envoy 内部行为，可配置格式和输出目标。

### Stackdriver 集成（GKE 环境）

在 GKE 上，Stackdriver 从容器的 stderr 读取日志。为使 Stackdriver 能正确解析日志的严重级别和时间戳，需要使用 glog 格式：

```bash
envoy \
  --log-format '%L%m%d %T.%e %t envoy/%@] [%t][%n]%v' \
  --log-format-escaped \
  --log-level warn
```

关键 CLI 参数说明：

| 参数 | 说明 |
|------|------|
| `--log-format` | 设置日志格式字符串，使用 glog 风格可被 Stackdriver 解析 |
| `--log-format-escaped` | 每条日志输出为单行，C 风格转义序列（如 `\n`）会被转义，保持 glog 前缀结构完整 |
| `--log-path` | 非必须；Stackdriver 直接从 stderr 读取 |
| `--log-level` | 控制转发到 Stackdriver 的日志级别 |

### JSON 格式日志

通过 bootstrap 配置的 `application_log_config.log_format.json_format` 字段，可以启用自定义结构化 JSON 输出，便于对接日志分析系统（如 ELK Stack、Loki 等）。

支持所有标准格式化标志，**但 `%v` 和 `%_` 除外**（这两个标志会破坏 JSON 结构）。消息正文应使用 `%j` 代替 `%v`。

```yaml
application_log_config:
  log_format:
    json_format:
      Timestamp: "%Y-%m-%dT%T.%F"
      ThreadId: "%t"
      SourceLine: "%s:%#"
      Level: "%l"
      Message: "%j"
      FixedValue: "SomeFixedValue"
```

### 重要约束

> **Warning**：`application_log_config.log_format` 和 CLI 参数 `--log-format` 控制同一配置项，**不能同时使用**。若同时配置，启动时会报 bootstrap 错误。

---

## Access Logging（访问日志）

### 架构概述

访问日志记录每次请求或连接的详细信息，是流量分析和审计的核心工具。Envoy 访问日志系统的架构设计遵循以下原则：

- **可组合性**：每个连接流可以挂载多个访问日志
- **独立过滤**：不同请求可根据过滤规则路由到不同的日志 Sink
- **解耦性**：Listener 级别访问日志与 Filter 级别访问日志相互独立，可分别启用
- **可扩展性**：支持内置和自定义扩展的 `AccessLogFilter` 类型

访问日志可附加到以下四种代理：
- HTTP Connection Manager
- TCP Proxy
- UDP Proxy
- Thrift Proxy

### 日志记录时机（Logging Timing Modes）

Envoy 支持三种日志触发时机，可以组合使用：

#### 1. End-of-session（默认）

在连接或流关闭时输出日志。这是最常见的模式，日志包含完整的请求/响应信息。

#### 2. Start-of-session

在连接建立时输出一次日志，不同组件的触发点略有差异：

| 组件 | 触发时机 |
|------|---------|
| UDP Proxy | 成功建立上游 tunnel 连接后 |
| TCP Proxy | 成功建立上游连接后立即触发 |
| HTTP Connection Manager | 每次新 HTTP 请求到达时，filter chain 处理之前 |
| HTTP Router Filter | 每次新上游流与下游流关联时 |

> **注意**：HTTP Connection Manager 的 start 日志中不包含上游 host 信息（此时尚未选择上游）。对于 HTTP Router，每次重试请求都会触发一次 start 日志。

#### 3. Periodic（周期性）

在连接生命周期内按固定间隔持续输出日志，适用于长连接监控。

> **注意**：周期性日志的第一条记录在连接/请求到达后**经过一个间隔**才生成，与上游连接状态无关。Start-of-session 和 Periodic 模式相互独立，启用一个不会影响另一个。

### 配置入口

不同组件的访问日志配置选项：

```yaml
# Listener 级别
config.listener.v3.Listener:
  access_log: [...]

# TCP Proxy
TcpProxy:
  access_log: [...]
  access_log_options:  # TcpAccessLogOptions
    flush_access_log_on_connected: true
    access_log_flush_interval: "1s"

# HTTP Connection Manager
HttpConnectionManager:
  access_log: [...]
  access_log_options:  # HcmAccessLogOptions
    flush_access_log_on_new_request: true
    access_log_flush_interval: "1s"

# HTTP Router Filter
Router:
  upstream_log: [...]
  upstream_log_options:  # UpstreamAccessLogOptions
    flush_upstream_log_on_upstream_stream: true
    upstream_log_flush_interval: "1s"

# UDP Proxy
UdpProxyConfig:
  access_log: [...]
  access_log_options:  # UdpAccessLogOptions
    flush_access_log_on_tunnel_connected: true
    access_log_flush_interval: "1s"
```

### 访问日志 Sink 类型

| Sink 类型 | 传输方式 | 说明 |
|-----------|---------|------|
| File | 本地文件系统 | 异步 I/O，支持自定义格式，可记录任意 HTTP 头 |
| Stdout | 进程标准输出 | 异步 I/O，格式灵活性与 File 相同，跨平台 |
| Stderr | 进程标准错误 | 异步 I/O，格式灵活性与 File 相同，跨平台 |
| gRPC (ALS) | gRPC | 发送日志消息到 gRPC Access Log Service |
| OpenTelemetry | gRPC | 对接 OTel LogsService |
| Fluentd | TCP | 流式传输 Fluentd Forward Mode 事件，根据 flush interval 批量发送 |

> **设计说明**：File、Stdout 和 Stderr 均使用异步 I/O，确保网络主线程不会被日志 I/O 阻塞，从而保证代理性能不受日志写入的影响。

### 日志格式类型

访问日志支持两种互斥的格式配置，每次只能启用其中一种：

#### 1. Format Strings（格式字符串）

使用 `format` 键，将命令操作符（command operators）与字面文本混合。

- 默认日志行示例：
  ```
  [2016-04-15T20:17:00.310Z] "POST /api/v1/locations HTTP/2" 204 - 154 0 226 100 ...
  ```
- 常用命令操作符：`%START_TIME%`、`%RESPONSE_CODE%`、`%DURATION%`、`%UPSTREAM_HOST%` 等
- **注意**：格式字符串不会自动添加换行符，必须显式包含 `\n`

#### 2. Format Dictionaries（格式字典）

使用 `json_format` 或 `typed_json_format` 键，输出结构化 JSON，适合 JSON 日志管道。

```yaml
# json_format 示例
log_format:
  json_format:
    protocol: "%PROTOCOL%"
    duration: "%DURATION%"
    my_custom_header: "%REQUEST_HEADER(MY_CUSTOM_HEADER)%"
```

输出结果：`{"protocol": "HTTP/1.1", "duration": "123", "my_custom_header": "value_of_MY_CUSTOM_HEADER"}`

#### `json_format` vs `typed_json_format` 对比

| 特性 | `json_format` | `typed_json_format` |
|------|--------------|---------------------|
| Duration 输出 | 字符串 `"123"` | 数字 `123` |
| 布尔值/嵌套对象 | 不支持 | 支持 |
| 大整数精度问题 | 无 | 超过 2^53 的整数会因转换为 float 而丢失精度 |

> **注意**：`typed_json_format` 的类型化输出仅在命令操作符是字段的**唯一值**时才生效——`"%DURATION%"` 输出数字，但 `"%DURATION%.0"` 输出字符串。

### 命令操作符（Command Operators）

命令操作符用于从运行时上下文提取值并注入日志输出，在 HTTP 和 TCP 日志类型中均可使用（部分字段含义随上下文略有不同）。

- 未设置或空值：在纯文本日志中渲染为 `-`，JSON 中为 `"-"`，typed JSON 中为 `null`（空字符串渲染为 `""`）
- 使用 `omit_empty_values: true` 可完全忽略空字段

### 访问日志过滤器（Access Log Filters）

Envoy 提供内置的 `AccessLogFilter` 类型和运行时注册的扩展过滤器机制。过滤器控制哪些请求/响应会路由到哪个日志 Sink，实现精细化的日志策略。

### 访问日志统计指标

#### gRPC 访问日志统计（前缀：`access_logs.grpc_access_log.*`）

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `logs_written` | Counter | 被 logger 接受的条目数（不一定已刷新到 gRPC 端点） |
| `logs_dropped` | Counter | 因网络或应用层背压而丢弃的条目数 |
| `grpc_entries_flushed` | Counter | 已提交到 gRPC 发送缓冲区的条目数 |
| `grpc_entries_flush_failed` | Counter | 发送尝试失败的条目数（后续可能重试成功） |

#### 文件访问日志统计（前缀：`filesystem.*`）

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `write_buffered` | Counter | 数据移入 Envoy 内部刷新缓冲区的次数 |
| `write_completed` | Counter | 成功写入文件的操作次数 |
| `write_failed` | Counter | 文件写入错误次数 |
| `flushed_by_timer` | Counter | 由超时触发的缓冲区刷新写入次数 |
| `reopen_failed` | Counter | 文件打开失败次数 |
| `write_total_buffered` | Gauge | 当前内部刷新缓冲区大小（字节） |

#### Fluentd 访问日志统计（前缀：`access_logs.fluentd.<stat_prefix>.*`）

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `entries_lost` | Counter | 因无可用连接而丢弃的条目数 |
| `entries_buffered` | Counter | 保留在缓冲区中的记录数 |
| `events_sent` | Counter | 已发送的 Fluentd Forward Mode 事件数 |
| `reconnect_attempts` | Counter | 上游重连尝试次数 |
| `connections_closed` | Counter | 上游连接关闭次数 |

---

## 最佳实践与注意事项

1. **监控关键指标**：持续关注 `server.envoy_bug_failures` 和 `server.envoy_notifications`，任何非零值都需要立即调查。

2. **统计溢出处理**：若 `stats_overflow.*` 增长，应审查标签基数，通过调整配置减少指标维度。

3. **应用日志格式唯一性**：`application_log_config.log_format` 与 CLI `--log-format` 只能选其一，避免启动错误。

4. **JSON 日志中禁用 `%v` 和 `%_`**：在应用日志的 JSON 格式中，这两个格式化标志会破坏 JSON 结构，应使用 `%j` 代替。

5. **访问日志异步 I/O**：File/Stdout/Stderr Sink 使用异步 I/O，不会阻塞网络线程，是高吞吐场景的推荐选择。

6. **typed_json_format 的精度风险**：超过 2^53 的整数值（如某些 trace ID）在 `typed_json_format` 中会丢失精度，需特别注意。

7. **热重启内存统计**：热重启期间 `memory_allocated` 包含新旧两个进程数据，监控时需注意避免误判内存泄漏。

8. **Fluentd 批量延迟**：Fluentd Sink 的日志投递延迟由 flush interval 控制，根据实时性需求合理调整。

---

## 相关主题

- [Envoy 统计架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/statistics)
- [访问日志架构概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/access_logging)
- [访问日志配置使用指南](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/usage)
- [访问日志统计指标](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/stats)
- [Stat Sinks 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/stat_sinks/stat_sinks)
- [应用日志配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/application_logging)
- [Admin API（指标查询端点）](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Bootstrap 配置参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/bootstrap/v3/bootstrap.proto)
- [HTTP Connection Manager 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [OpenTelemetry 集成](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/stat_sinks/open_telemetry/v3/open_telemetry.proto)
