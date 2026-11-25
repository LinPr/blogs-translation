# Collector 自监控

> 原文: https://opentelemetry.io/docs/collector/internal-telemetry/

## 概述

Collector 通过内部遥测对外暴露自身的健康状态 —— 指标数据通过 Prometheus 端点（默认端口 `8888`）提供，日志输出到 `stderr`。需要注意的是，此处使用的声明式配置 schema 仍处于 1.0 之前的版本，可能存在破坏性变更。

---

## 资源属性

Collector 会自动将 `service.name`、`service.version` 以及一个随机生成的 `service.instance.id` 附加到所有内部信号上。将其中任意属性设置为 `null` 可禁用该属性。自定义属性配置在 `service::telemetry::resource` 下。

---

## 内部指标配置

### 通过 OTLP 推送指标

```yaml
service:
  telemetry:
    metrics:
      readers:
        - periodic:
            exporter:
              otlp:
                protocol: http/protobuf
                endpoint: https://backend:4318
```

### Prometheus 拉取模式（公开绑定）

```yaml
service:
  telemetry:
    metrics:
      readers:
        - pull:
            exporter:
              prometheus:
                host: '0.0.0.0'
                port: 8888
```

额外的 Prometheus 标签通过 `with_resource_constant_labels::included` 指定，引用 `service::telemetry::resource` 下定义的键。

### 详细程度级别（Verbosity Level）

通过 `service::telemetry::metrics::level` 配置，可选值如下：

| 级别 | 说明 |
|---|---|
| `none` | 不输出任何指标 |
| `basic` | 基础的服务遥测指标 |
| `normal` | 默认值；在 basic 基础上增加标准指示器 |
| `detailed` | 最详细，包含维度和视图信息 |

### 指标视图（Metric Views）

通过视图可以对任意指标进行重命名、重新描述或更改聚合方式：

```yaml
views:
  - selector:
      instrument_name: otelcol_process_uptime
    stream:
      name: process_uptime
      description: The amount of time the Collector has been up
```

> 注意：自 v0.123.0 起，旧版 `service::telemetry::metrics::address` 字段已被忽略。

---

## 内部日志配置

日志默认输出到 `stderr`。主要配置字段位于 `service::telemetry::logs` 下：

| 字段 | 默认值 | 说明 |
|---|---|---|
| `level` | `INFO` | 可选值：`DEBUG`、`WARN`、`ERROR` |
| `encoding` | `console` | 可选值：`json` |
| `sampling::enabled` | `true` | 日志采样策略开关 |
| `sampling::tick` | `10s` | 采样时间间隔 |
| `sampling::initial` | `10` | 每个采样间隔内开始采样前记录的消息数 |
| `sampling::thereafter` | `100` | 初始阶段之后每第 N 条消息被记录 |
| `output_paths` | `["stderr"]` | 文件路径或 URL |
| `initial_fields` | — | 附加到每条日志条目的静态键值对 |

### 通过 OTLP 推送日志

```yaml
service:
  telemetry:
    logs:
      processors:
        - batch:
            exporter:
              otlp:
                protocol: http/protobuf
                endpoint: https://backend:4318
```

在 Linux systemd 环境下，可使用以下命令查看日志：

```bash
journalctl | grep otelcol
# 仅查看错误日志
journalctl | grep otelcol | grep Error
```

---

## 内部追踪配置

内部追踪默认禁用，当前标记为实验性功能，不对 span 名称稳定性作任何保证。

```yaml
service:
  telemetry:
    traces:
      processors:
        - batch:
            exporter:
              otlp:
                protocol: http/protobuf
                endpoint: https://backend:4318
```

---

## OTLP 导出器选项（所有信号通用）

| 字段 | 默认值 | 说明 |
|---|---|---|
| `endpoint` | `localhost:4317`（gRPC）/ `localhost:4318`（http） | 目标后端 URL |
| `protocol` | 必填 | `grpc` 或 `http/protobuf` |
| `compression` | — | `gzip` 或 `none` |
| `timeout` | `10000` | 每次导出尝试的超时时间（毫秒） |
| `headers` / `headers_list` | — | 请求头；`headers` 优先级更高 |
| `certificate` | — | PEM CA 证书路径 |
| `client_certificate` / `client_key` | — | mTLS 证书对 |
| `insecure` | `false` | 仅 gRPC；禁用 TLS |

指标专用附加选项：

- `temporality_preference`：`cumulative`（默认）、`delta` 或 `lowmemory`

---

## 指标命名规范

- **`otelcol_` 前缀**：自 v0.106.1 起，只有 Collector 自身生成的指标才携带此前缀；来自仪表库的指标不包含此前缀（除非显式加前缀）。
- **`_total` 后缀**：Prometheus 默认对计数器类型指标追加此后缀。可通过 `without_type_suffix: true` 禁用。
- **单位后缀**（如 `_seconds`）：由 Prometheus 导出器自动添加，除非设置 `without_units: true`。默认（不配置 `readers`）时两者均为 `true`，以保持向后兼容；手动配置的导出器不具备此行为。
- **点号与下划线**：自 v0.120.0（Prometheus 3.0 采集器）起，`http.*` 和 `rpc.*` 指标保留其原始点号命名。

---

## 各详细程度级别的内部指标

### `basic` 级别

涵盖进程基础信息及各组件计数：

**进程指标：**
- `otelcol_process_uptime` — Collector 运行时长
- `otelcol_process_cpu_seconds` — CPU 使用时间
- `otelcol_process_memory_rss` — 常驻内存大小

**堆内存指标：**
- `otelcol_process_runtime_heap_alloc_bytes` — 当前堆分配字节数
- `otelcol_process_runtime_total_alloc_bytes` — 累计堆分配字节数
- `otelcol_process_runtime_total_sys_memory_bytes` — 系统总内存字节数

**接收器（Receiver）指标：**
- `otelcol_receiver_accepted_*` — 接收成功的数据点数（spans、metric_points、log_records）
- `otelcol_receiver_refused_*` — 被拒绝的数据点数

**处理器（Processor）指标：**
- `otelcol_processor_incoming_items` — 进入处理器的数据项数
- `otelcol_processor_outgoing_items` — 从处理器输出的数据项数

**导出器（Exporter）指标：**
- `otelcol_exporter_sent_*` — 成功发送的数据点数
- `otelcol_exporter_send_failed_*` — 发送失败的数据点数
- `otelcol_exporter_enqueue_failed_*` — 入队失败的数据点数
- `otelcol_exporter_queue_size` — 当前队列大小
- `otelcol_exporter_queue_capacity` — 队列容量
- `otelcol_exporter_in_flight_requests` — 正在进行中的请求数

**采集器（Scraper）指标：**
- `otelcol_scraper_scraped_metric_points` — 成功采集的指标点数
- `otelcol_scraper_errored_metric_points` — 采集失败的指标点数

### `normal` 级别（在 basic 基础上新增）

批处理器指标：
- `otelcol_processor_batch_batch_send_size` — 批次发送大小
- `otelcol_processor_batch_batch_size_trigger_send` — 触发发送的批次大小
- `otelcol_processor_batch_metadata_cardinality` — 元数据基数
- `otelcol_processor_batch_timeout_trigger_send` — 超时触发发送次数

> 注意：这些指标在 v0.99.0 中从 `basic` 升级到 `normal`，但在 v0.109.0 至 v0.121.0 之间无意间被回退到 `basic`。

### `detailed` 级别（在 normal 基础上新增）

HTTP 和 RPC 仪表指标：

**HTTP 客户端指标：**
- `http.client.request.body.size` — 请求体大小
- `http.client.request.duration` — 请求持续时间

**HTTP 服务端指标：**
- `http.server.request.body.size` — 请求体大小
- `http.server.request.duration` — 请求持续时间
- `http.server.response.body.size` — 响应体大小

**RPC 指标：**
- `rpc.client.call.duration` — 客户端调用持续时间
- `rpc.server.call.duration` — 服务端调用持续时间

**批处理器附加指标：**
- `otelcol_processor_batch_batch_send_size_bytes` — 批次发送字节数

#### RPC 指标演变历史

| 版本 | 输出的指标 |
|---|---|
| ≤ v0.146.x | `rpc.*.duration`、`rpc.*.request.size`、`rpc.*.response.size`、`rpc.*.*_per_rpc` |
| v0.147.0 | `rpc.*.call.duration`、`rpc.*.request.size`、`rpc.*.response.size` |
| ≥ v0.148.0 | 仅 `rpc.client.call.duration` 和 `rpc.server.call.duration` |

---

## Collector 内部记录的事件

Collector 会记录以下事件的日志：

- Collector 的启动与停止
- 因限流导致数据丢弃（开始/结束）
- 因数据无效导致数据丢弃（附带样本数据）
- 崩溃检测

---

## 监控最佳实践

### 队列健康状况

- 将 `otelcol_exporter_queue_size` 与 `otelcol_exporter_queue_capacity` 进行对比，监控队列使用率。
- 关注三个 `enqueue_failed_*` 计数器；失败表明队列已满。
- 日志中出现 `"Dropping data because sending_queue is full"` 消息也是队列满的信号。

### 接收失败

- 持续的 `receiver_refused_*` 速率可能意味着客户端数据丢失。
- 持续的 `exporter_send_failed_*` 速率表明存在网络或后端问题，但不一定意味着数据丢失，因为可能存在重试。

### 数据流监控

- 使用 `receiver_accepted_*` 指标追踪数据入口量。
- 使用 `exporter_sent_*` 指标追踪数据出口量。

---

## 遥测成熟度级别

以下内容仅适用于 Collector 第一方遥测；不涵盖第三方遥测（如 OTel Go 库）。

### 追踪（Traces）

实验性功能，不提供向后兼容性保证。

### 指标生命周期

指标状态按以下顺序演进：

**开发中（In Development）→ Alpha → Beta → 稳定（Stable）→ 已弃用（Deprecated）→ 已删除（Deleted）**

- **稳定**指标不会被重命名、更改类型或修改其属性。
- **已弃用**指标会在其 `HELP` 文本中包含版本注释，例如：`"(Deprecated since 1.15.0)"`。

### 日志（Logs）

不提供稳定性保证；日志格式可能在每个版本之间发生变化。
