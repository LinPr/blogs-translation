# Collector 可靠性

> 原文: https://opentelemetry.io/docs/collector/resiliency/

OpenTelemetry Collector 在设计上通过组件和配置来最大限度地减少遥测数据在处理和导出过程中的丢失。了解可能导致数据丢失的场景以及如何缓解这些问题，对于构建可靠的可观测性管道至关重要。

---

## 了解 Collector 的可靠性

Collector 的可靠性主要围绕如何在目标端点不可用或 Collector 本身发生故障时处理数据。Collector 提供了多层次的弹性机制，从简单的内存缓冲区到持久化磁盘存储，再到外部消息队列。

---

## 发送队列（内存缓冲区）

Exporter 最基础的弹性形式是**发送队列（sending queue）**。当端点不可用时，数据会在内存中排队，而不是立即被丢弃。

### 重试机制

Collector 使用带有**指数退避（exponential backoff）和抖动（jitter）**的重试机制，在等待间隔后反复尝试重新发送已缓冲的数据。默认情况下，重试持续最多 **5 分钟**。

数据丢失发生在以下情况：
- 队列达到其容量上限（默认：**1000 个批次**）
- 最大重试时间窗口过期

### 配置示例

```yaml
exporters:
  otlp:
    endpoint: otlp.example.com:4317
    sending_queue:
      queue_size: 5_000
    retry_on_failure:
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 10m
```

### `retry_on_failure` 配置参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `enabled` | `true` | 是否启用重试 |
| `initial_interval` | `5s` | 首次失败后的等待时间 |
| `max_interval` | `30s` | 退避间隔的上限 |
| `max_elapsed_time` | `300s`（5 分钟）| 最大重试时长，设为 `0` 则无限重试 |
| `multiplier` | `1.5` | 每次重试时间间隔的倍增系数 |

### `sending_queue` 配置参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `enabled` | `true` | 是否启用发送队列 |
| `num_consumers` | `10` | 从队列中出队的工作线程数 |
| `queue_size` | `1000` | 队列最大容量，单位由 `sizer` 决定 |
| `wait_for_result` | `false` | 是否阻塞调用方直到请求完成 |
| `block_on_overflow` | `false` | 队列满时等待空间而非丢弃数据 |
| `sizer` | `requests` | 可选值：`requests`、`items`、`bytes` |
| `storage` | 无 | 通过存储扩展启用持久化队列 |

> **提示：** 为所有通过网络传输数据的 exporter 启用发送队列。通过 `otelcol_exporter_queue_size` 和 `otelcol_exporter_queue_capacity` 指标主动监控队列状态。

---

## 持久化存储（Write-Ahead Log）

为了防止 Collector 崩溃或重启时的数据丢失，可以使用 `file_storage` 扩展，它在尝试导出之前将队列数据写入磁盘（Write-Ahead Log，预写日志）。

这对于**网关（Gateway）或代理（Agent）实例**特别有用，在这些场景中，Collector 重启导致的数据丢失是不可接受的。

### 工作原理

`file_storage` 扩展将发送队列的内容持久化到磁盘。即使 Collector 进程崩溃并重启，队列中的数据也会在重启后被重新处理和发送。

### 配置示例

```yaml
extensions:
  file_storage:
    directory: /var/lib/otelcol/storage

exporters:
  otlp:
    endpoint: otlp.example.com:4317
    sending_queue:
      storage: file_storage

service:
  extensions: [file_storage]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp]
```

### 包含完整参数的配置示例

```yaml
extensions:
  file_storage/checkpoint:
    directory: ./checkpoint-dir
    create_directory: true
    timeout: 1s
    compaction:
      on_start: true
      directory: ./checkpoint-dir/tmp
      max_transaction_size: 65536

exporters:
  otlphttp:
    endpoint: http://gateway:4318
    retry_on_failure:
      enabled: true
    sending_queue:
      enabled: true
      num_consumers: 10
      queue_size: 10000
      storage: file_storage/checkpoint

service:
  extensions:
    - health_check
    - file_storage/checkpoint
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlphttp]
```

### 最简配置示例

```yaml
exporters:
  otlp_grpc:
    endpoint: <ENDPOINT>
    sending_queue:
      storage: file_storage/otc

extensions:
  file_storage/otc:
    directory: /var/lib/storage/otc
    timeout: 10s
```

### 持久化存储的注意事项

- **认证扩展上下文不会被持久化**：只有请求元数据和 span 上下文会被传播，认证信息不会在持久化过程中保留。
- **仍然存在的风险**：磁盘故障、磁盘空间耗尽，或端点长时间不可用超过重试限制。

> **提示：** 在关键 Collector 实例上使用持久化存储，以确保重启不会导致数据丢失。

---

## 消息队列（如 Kafka）

对于最高级别的可靠性，可以在 Collector 的不同层级之间引入专用的消息队列（如 Kafka）。

### 架构模式

典型的架构是 **Agent（代理）→ Kafka → Gateway（网关）** 模式：

- **Agent Collector** 将数据生产（produce）到 Kafka topic
- **Gateway Collector** 从 Kafka topic 消费（consume）数据
- 两个层级相互解耦：如果 Gateway 宕机，消息会在 Kafka topic 中积累；如果 Agent 宕机，Gateway 在 Agent 恢复后会处理积压的消息

### Agent（生产者）配置

```yaml
exporters:
  kafka:
    brokers:
      - kafka-broker1:9092
      - kafka-broker2:9092
    topic: otlp_traces

receivers:
  otlp:
    protocols:
      grpc:

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [kafka]
```

### Gateway（消费者）配置

```yaml
receivers:
  kafka:
    brokers:
      - kafka-broker1:9092
      - kafka-broker2:9092
    topic: otlp_traces
    initial_offset: earliest

exporters:
  otlp:
    endpoint: otlp.example.com:4317

service:
  pipelines:
    traces:
      receivers: [kafka]
      exporters: [otlp]
```

> **重要：** Gateway 配置中使用 `initial_offset: earliest`，以确保在 Gateway 宕机期间积累在 Kafka 中的消息在恢复后能够被处理。

### 使用消息队列的注意事项

- **解耦性**：如果消费方 Collector（Gateway）宕机，消息只会在 Kafka topic 中积累，不会丢失。
- **操作复杂性**：引入 Kafka 会增加运维复杂度，需要维护额外的基础设施。
- **生产者侧缓冲**：Kafka 本身仍需要足够的生产者侧缓冲来应对 broker 中断。

> **提示：** 在高可靠性要求的关键网络路径上使用消息队列，特别是跨可用区或面向云端后端的场景。

---

## 批处理设置（sending_queue.batch）

批处理默认关闭，可通过 `batch: {}` 启用。

| 参数 | 默认值 | 说明 |
|---|---|---|
| `flush_timeout` | `200ms` | 必须为非零值 |
| `min_size` | `8192` | 当单位匹配时，应 ≤ `queue_size` |
| `max_size` | `0` | `0` 表示无限制；设置后可启用拆分 |
| `sizer` | 继承父级 | 回退到父级，默认为 `items` |
| `partition.metadata_keys` | 空 | 每个唯一键组合拥有独立的批处理器 |

---

## 超时设置

`timeout`（默认 `5s`）是每次向后端发送请求的超时时间。支持 Go duration 字符串格式：`ns`、`us`、`ms`、`s`、`m`、`h`。

---

## 数据丢失场景

以下是可能导致数据丢失的常见场景：

| 场景 | 描述 |
|---|---|
| 1. 端点不可用超过重试时间 | 端点宕机时间超过配置的 `max_elapsed_time` |
| 2. 端点恢复前队列已满 | 内存队列达到容量上限，新数据被丢弃 |
| 3. 仅使用内存缓冲时 Collector 崩溃 | 未配置持久化存储，重启后内存中的数据丢失 |
| 4. WAL 存储的磁盘故障或磁盘空间耗尽 | 即使使用 `file_storage`，磁盘问题仍可能导致丢失 |
| 5. 外部消息队列故障且无本地缓冲 | Kafka 等消息队列中断，且生产者无足够本地缓冲 |
| 6. 配置错误阻塞数据流 | 错误的 exporter 或 receiver 配置导致数据无法流转 |
| 7. 发送队列或重试机制被显式禁用 | 主动关闭了队列或重试功能 |

---

## 避免数据丢失的建议

1. **始终为网络 exporter 启用 `sending_queue`**：对所有通过网络传输数据的 exporter 开启发送队列。

2. **主动监控 Collector 指标**：
   - `otelcol_exporter_queue_size`：当前队列大小
   - `otelcol_exporter_queue_capacity`：队列容量
   - `otelcol_exporter_send_failed_spans`：发送失败的 span 数量
   - `otelcol_exporter_enqueue_failed_*`：入队失败的数据量

3. **根据预期负载调整 `queue_size` 和 `retry_on_failure` 参数**：确保队列足够大，重试时间足够长，以覆盖正常的端点中断时间。

4. **在不允许重启丢失数据的 Collector 上使用 `file_storage`**：对关键的 Agent 和 Gateway 实例启用持久化存储。

5. **在关键网络路径上考虑使用 Kafka 实现最高可靠性**：特别是 Agent → Gateway 和 Gateway → Backend 之间的跳转。

6. **采用 Agent + Gateway 架构**：将可靠性工作集中在网络跳转上（Agent→Gateway、Gateway→Backend），而非本地 SDK 到 Agent 的通信（该路径通常由于本地网络的可靠性而不那么关键）。

---

## 可靠性层级总结

| 层级 | 机制 | 防护范围 | 局限性 |
|---|---|---|---|
| 基础 | 发送队列（内存） | 短暂的端点中断 | 队列满或超时后丢失；Collector 重启后丢失 |
| 中级 | 持久化存储（WAL） | Collector 崩溃/重启 | 磁盘故障；长时间端点中断 |
| 高级 | 消息队列（Kafka） | 跨层级的长时间中断 | 运维复杂度增加；需要额外基础设施 |

---

## 监控关键指标

| 指标名称 | 说明 |
|---|---|
| `otelcol_exporter_queue_size` | 当前排队等待发送的批次数量 |
| `otelcol_exporter_queue_capacity` | 队列的最大容量 |
| `otelcol_exporter_send_failed_spans` | 发送失败的 span 数量 |
| `otelcol_exporter_send_failed_metric_points` | 发送失败的指标点数量 |
| `otelcol_exporter_send_failed_log_records` | 发送失败的日志记录数量 |
| `otelcol_exporter_enqueue_failed_spans` | 入队失败的 span 数量（队列满时触发）|
| `otelcol_exporter_enqueue_failed_metric_points` | 入队失败的指标点数量（队列满时触发）|
| `otelcol_exporter_enqueue_failed_log_records` | 入队失败的日志记录数量（队列满时触发）|

---

## 完整配置示例

以下是一个综合使用发送队列、持久化存储和批处理的完整 Collector 配置示例：

```yaml
extensions:
  file_storage:
    directory: /var/lib/otelcol/storage
    timeout: 10s
    compaction:
      on_start: true
      directory: /var/lib/otelcol/storage/tmp
      max_transaction_size: 65536

exporters:
  otlp:
    endpoint: otlp.example.com:4317
    timeout: 5s
    retry_on_failure:
      enabled: true
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 10m
    sending_queue:
      enabled: true
      num_consumers: 10
      queue_size: 5000
      storage: file_storage

service:
  extensions: [file_storage]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp]
    metrics:
      receivers: [otlp]
      exporters: [otlp]
    logs:
      receivers: [otlp]
      exporters: [otlp]
```

---

## 参考资料

- [OpenTelemetry Collector Resiliency（官方文档）](https://opentelemetry.io/docs/collector/resiliency/)
- [exporterhelper README（GitHub）](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/exporterhelper/README.md)
- [Kafka Exporter README（GitHub）](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/kafkaexporter/README.md)
- [File Storage 配置示例（Splunk Workshop）](https://splunk.github.io/observability-workshop/en/conf/1-advanced-collector/2-building-resilience/2-1-configuration/)
