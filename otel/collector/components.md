# Collector 组件总览

> 原文: https://opentelemetry.io/docs/collector/components/

OpenTelemetry Collector 由五种组件类型构成，形成完整的遥测数据处理流水线：

| 组件类型 | 作用 |
|---------|------|
| **Receivers（接收器）** | 从各种来源摄取遥测数据，是数据进入流水线的入口 |
| **Processors（处理器）** | 在数据传输过程中进行转换、过滤和富化 |
| **Exporters（导出器）** | 将数据转发到可观测性后端 |
| **Connectors（连接器）** | 同时充当导出器和接收器，连接两条流水线 |
| **Extensions（扩展）** | 提供健康检查等辅助能力，不直接参与遥测数据流 |

> 当前版本：v0.157.0

---

## 目录

1. [Receivers 接收器](#receivers-接收器)
2. [Processors 处理器](#processors-处理器)
3. [Exporters 导出器](#exporters-导出器)
4. [Connectors 连接器](#connectors-连接器)
5. [Extensions 扩展](#extensions-扩展)
6. [配置说明](#配置说明)
7. [TLS 与认证](#tls-与认证)

---

## Receivers 接收器

接收器从一个或多个来源采集遥测数据，可以是拉取（pull）或推送（push）模式，支持一种或多种信号类型（traces/metrics/logs）。

在配置文件的 `receivers:` 段定义，但定义后必须在 `service.pipelines` 中引用才会生效。

### 稳定性说明

| 稳定性级别 | 说明 |
|-----------|------|
| stable | 生产就绪，向后兼容 |
| beta | 功能完整，API 可能调整 |
| alpha | 早期阶段，可能有破坏性变更 |
| development | 实验性，不建议生产使用 |
| deprecated | 已废弃，建议迁移 |

### Stable 稳定级别

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| OTLP Receiver | traces, metrics, logs | contrib, core, K8s, otlp | OpenTelemetry 标准协议接收器，支持 gRPC 和 HTTP，是生态系统的标准入口点 |

### Beta 级别（生产可用）

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| Apache Web Server Receiver | metrics | contrib | 采集 Apache httpd 指标 |
| AWS Container Insights Receiver | metrics | contrib | 采集 AWS 容器洞察指标 |
| AWS ECS Container Metrics Receiver | metrics | contrib | 采集 ECS 容器指标 |
| AWS X-Ray Receiver | traces | contrib | 接收 AWS X-Ray 格式追踪数据 |
| Azure Event Hub Receiver | traces, metrics, logs | contrib | 从 Azure Event Hub 接收数据 |
| Chrony Receiver | metrics | contrib | 采集 NTP 同步指标 |
| CouchDB Receiver | metrics | contrib | 采集 CouchDB 数据库指标 |
| Elasticsearch Receiver | metrics | contrib | 采集 Elasticsearch 指标 |
| File Log Receiver | logs | contrib, K8s | 从文件读取日志，支持多种格式和尾随模式 |
| Fluent Forward Receiver | logs | contrib, K8s | 接收 Fluent Bit/Fluentd 转发的日志 |
| Google Pub/Sub Receiver | traces, metrics, logs | contrib | 从 Google Cloud Pub/Sub 接收数据 |
| HAProxy Receiver | metrics | contrib | 采集 HAProxy 负载均衡器指标 |
| Host Metrics Receiver | metrics | contrib, K8s | 采集主机级别指标（CPU、内存、磁盘等） |
| Jaeger Receiver | traces | contrib, K8s | 接收 Jaeger 格式追踪（gRPC/Thrift HTTP/Thrift Binary/Thrift Compact） |
| Kafka Receiver | traces, metrics, logs | contrib | 从 Kafka 消费遥测数据 |
| Kafka Metrics Receiver | metrics | contrib | 采集 Kafka 集群指标 |
| Kubelet Stats Receiver | metrics | contrib, K8s | 从 Kubernetes kubelet API 采集 Pod/节点指标 |
| Memcached Receiver | metrics | contrib | 采集 Memcached 指标 |
| Microsoft IIS Receiver | metrics | contrib | 采集 Windows IIS 服务器指标 |
| MongoDB Atlas Receiver | metrics | contrib | 采集 MongoDB Atlas 云数据库指标 |
| MySQL Receiver | metrics | contrib | 采集 MySQL 数据库指标 |
| NGINX Receiver | metrics | contrib | 采集 NGINX 服务器指标 |
| No-op Receiver | traces, metrics, logs | contrib | 空实现，用于测试 |
| NTP Receiver | metrics | contrib | 采集 NTP 时间同步指标 |
| PostgreSQL Receiver | metrics | contrib | 采集 PostgreSQL 数据库指标 |
| Prometheus Receiver | metrics | contrib, K8s | 抓取 Prometheus 格式指标，兼容 scrape_configs 配置 |
| RabbitMQ Receiver | metrics | contrib | 采集 RabbitMQ 消息队列指标 |
| Redis Receiver | metrics | contrib | 采集 Redis 缓存指标 |
| Riak Receiver | metrics | contrib | 采集 Riak 分布式数据库指标 |
| SkyWalking Receiver | traces | contrib | 接收 Apache SkyWalking 格式追踪数据 |
| Splunk HEC Receiver | logs | contrib | 接收 Splunk HTTP Event Collector 格式数据 |
| SQL Server Receiver | metrics | contrib | 采集 Microsoft SQL Server 指标 |
| SSH Check Receiver | metrics | contrib | 通过 SSH 检查远程主机可用性 |
| StatsD Receiver | metrics | contrib | 接收 StatsD 格式指标 |
| Syslog Receiver | logs | contrib | 接收 Syslog 格式日志（RFC3164/RFC5424） |
| Windows Performance Counters Receiver | metrics | contrib | 采集 Windows 性能计数器 |
| Zipkin Receiver | traces | contrib, K8s | 接收 Zipkin v1/v2 格式追踪数据 |

### Alpha 级别（早期阶段）

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| Aerospike Receiver | metrics | contrib | 采集 Aerospike 数据库指标 |
| AWS CloudWatch Receiver | metrics | contrib | 从 AWS CloudWatch 拉取指标 |
| AWS Firehose Receiver | traces, metrics, logs | contrib | 接收 AWS Kinesis Firehose 数据 |
| Azure Monitor Receiver | metrics | contrib | 从 Azure Monitor 拉取指标 |
| Cloudflare Receiver | logs | contrib | 接收 Cloudflare 日志 |
| Datadog Receiver | traces, metrics | contrib | 接收 Datadog Agent 发送的数据 |
| Docker Stats Receiver | metrics | contrib | 采集 Docker 容器统计指标 |
| Faro Receiver | traces, logs | contrib | 接收 Grafana Faro Web SDK 数据 |
| GitHub Receiver | metrics | contrib | 采集 GitHub 仓库指标 |
| GitLab Receiver | metrics | contrib | 采集 GitLab 指标 |
| HTTP Check Receiver | metrics | contrib | 通过 HTTP 请求检查端点可用性 |
| Journald Receiver | logs | contrib | 从 systemd Journal 读取日志 |
| K8s Events Receiver | logs | contrib | 采集 Kubernetes 事件 |
| Loki Receiver | logs | contrib | 接收 Grafana Loki 格式日志 |
| SNMP Receiver | metrics | contrib | 通过 SNMP 协议采集网络设备指标 |
| Snowflake Receiver | metrics | contrib | 采集 Snowflake 数仓指标 |
| vCenter Receiver | metrics | contrib | 采集 VMware vCenter 虚拟化指标 |
| Zookeeper Receiver | metrics | contrib | 采集 Apache ZooKeeper 指标 |

### Development 实验级别

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| Azure Functions Receiver | logs | contrib | 接收 Azure Functions 日志 |
| ICMP Check Receiver | metrics | contrib | 通过 ICMP ping 检查网络连通性 |
| Redfish Receiver | metrics | contrib | 通过 DMTF Redfish API 采集服务器指标 |
| VCR Receiver | traces, metrics, logs | contrib | 录制/回放遥测数据（用于测试） |

### 已废弃 (Deprecated)

| 组件名称 | 信号类型 | 说明 |
|---------|---------|------|
| SignalFx Receiver | metrics, logs | 已废弃，建议迁移至其他接收器 |
| Wavefront Receiver | metrics | 已废弃 |
| Simple Prometheus Receiver | metrics | 无维护者 (⚠️ 无人维护) |

### 配置示例

```yaml
receivers:
  # OTLP 接收器（gRPC + HTTP）
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

  # Host Metrics 主机指标
  hostmetrics:
    scrapers:
      cpu:
      disk:
      filesystem:
      load:
      memory:
      network:
      process:
      processes:
      paging:

  # Jaeger 接收器
  jaeger:
    protocols:
      grpc:
      thrift_binary:
      thrift_compact:
      thrift_http:

  # Prometheus 抓取
  prometheus:
    config:
      scrape_configs:
        - job_name: 'otel-collector'
          scrape_interval: 10s
          static_configs:
            - targets: ['0.0.0.0:8888']

  # Filelog 日志读取
  filelog:
    include: [/var/log/app/*.log]
    start_at: beginning
```

---

## Processors 处理器

处理器在接收器和导出器之间对数据进行修改或转换，支持过滤、删除、重命名、重新计算等操作。在流水线中，处理器的顺序决定了处理的先后顺序。

处理器是可选的，但某些处理器（如 `memory_limiter`、`batch`）强烈建议在生产环境中使用。

在配置文件的 `processors:` 段定义，必须在 `service.pipelines` 中引用才会生效。

### 全信号处理器（Stable/Beta，支持 traces、metrics、logs）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Attributes Processor | beta | contrib, core, K8s | 插入、更新、删除或哈希化属性值 |
| Batch Processor | beta | contrib, core, K8s | 将数据批量打包后发送，减少导出调用次数，提升吞吐量 |
| Memory Limiter Processor | beta | contrib, core, K8s | 限制 Collector 内存使用，防止 OOM；通过 check_interval、limit_mib、spike_limit_mib 配置 |
| Resource Processor | beta | contrib, core, K8s | 对资源属性（resource attributes）执行 upsert、insert、delete 操作 |
| Group by Attributes Processor | beta | contrib, K8s | 按属性分组，将属性从数据点移动到资源级别 |
| Kubernetes Attributes Processor | beta | contrib, K8s | 自动为遥测数据添加 Kubernetes Pod/节点/命名空间等元数据 |
| Resource Detection Processor | beta | contrib, K8s | 自动检测并添加运行环境（云厂商、主机、K8s 等）的资源属性 |
| Transform Processor | beta | contrib, K8s | 使用 OTTL（OpenTelemetry Transformation Language）表达式转换遥测数据 |
| Sumo Logic Processor | beta | contrib | Sumo Logic 专用数据处理 |
| Filter Processor | alpha | contrib, K8s | 使用 OTTL 表达式过滤 span、span event、metric、datapoint 或 log record；支持 error_mode 配置 |
| GeoIP Processor | alpha | contrib | 根据 IP 地址添加地理位置属性 |
| Isolation Forest Processor | alpha | contrib | 基于孤立森林算法的异常检测 |
| Redaction Processor | alpha | contrib | 对敏感数据进行脱敏处理 |
| Remote Tap Processor | alpha | contrib | 远程遥测数据采样和调试 |
| Schema Processor | alpha | contrib | 按 OpenTelemetry Schema URL 进行模式转换 |

### 仅指标处理器（Metrics-only）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Cumulative to Delta Processor | beta | contrib | 将累积指标转换为 delta（增量）指标 |
| Metrics Transform Processor | beta | contrib | 重命名指标、添加/重命名标签、汇总数据点 |
| Metric Start Time Processor | beta | contrib | 设置单调指标的起始时间戳 |
| Cardinality Guardian Processor | alpha | contrib | 限制指标基数，防止高基数导致性能问题 |
| Delta to Cumulative Processor | alpha | contrib | 将 delta 指标转换为累积指标 |
| Delta to Rate Processor | alpha | contrib | 将 delta 指标转换为速率指标 |
| Interval Processor | alpha | contrib | 将数据点聚合到固定时间间隔 |
| Metrics Generation Processor | alpha | contrib | 从已有指标生成新指标（如计算比例、加减法） |

### 仅追踪处理器（Traces-only）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Group by Trace Processor | beta | contrib | 在内存中将同一 TraceID 的 span 聚合后再处理，用于尾部采样 |
| Tail Sampling Processor | beta | contrib | 基于整条 trace 的属性进行尾部采样，支持多种采样策略 |
| Span Processor | alpha | contrib | 重命名 span 名称（通过属性值或正则表达式） |
| Span Pruning Processor | alpha | contrib | 删除 span 上不需要的属性 |
| Coralogix Processor | alpha | contrib | Coralogix 平台专用处理 |
| GenAI Normalizer Processor | alpha | contrib | 归一化 GenAI（大模型）相关的 span 语义属性 |
| Dynamic Sampling Processor | development | contrib | 基于运行时规则动态调整采样率 |

### 仅日志处理器（Logs-only）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Log DeDuplication Processor | alpha | contrib | 对重复日志记录进行去重 |
| Drain Processor | alpha | contrib | 优雅关闭时排空队列中的日志 |
| Unroll Processor | alpha | contrib | 将包含数组的日志记录展开为多条记录 |
| Logs Transform Processor | development | contrib | 使用 Stanza 操作符转换日志（已有 Transform Processor 替代方案） |

### AWS ECS 处理器

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| AWS ECS Attributes Processor | development | contrib | 为 ECS 容器任务添加元数据属性 |

### 配置示例

```yaml
processors:
  # 内存限制（强烈推荐生产使用）
  memory_limiter:
    check_interval: 1s
    limit_mib: 1000
    spike_limit_mib: 200

  # 批量处理（提升吞吐量）
  batch:
    send_batch_size: 1000
    timeout: 10s

  # 属性操作
  attributes:
    actions:
      - key: environment
        value: production
        action: insert
      - key: sensitive_field
        action: delete
      - key: user_id
        action: hash

  # 资源检测（自动添加云/主机元数据）
  resourcedetection:
    detectors: [env, system, gcp, aws, azure]
    timeout: 5s

  # K8s 元数据注入
  k8sattributes:
    auth_type: serviceAccount
    extract:
      metadata:
        - k8s.pod.name
        - k8s.namespace.name
        - k8s.node.name

  # 过滤（使用 OTTL）
  filter:
    error_mode: ignore
    traces:
      span:
        - 'attributes["http.route"] == "/healthz"'
    metrics:
      metric:
        - 'name == "system.memory.usage" and resource.attributes["env"] == "dev"'

  # 尾部采样
  tail_sampling:
    decision_wait: 10s
    num_traces: 100
    policies:
      - name: errors-policy
        type: status_code
        status_code: {status_codes: [ERROR]}
      - name: slow-traces
        type: latency
        latency: {threshold_ms: 5000}
      - name: sample-10pct
        type: probabilistic
        probabilistic: {sampling_percentage: 10}
```

---

## Exporters 导出器

导出器将遥测数据发送到一个或多个后端系统，可以是推送（push）或拉取（pull）模式。

在配置文件的 `exporters:` 段定义，必须在 `service.pipelines` 中引用才会生效。多数导出器至少需要配置目标地址和安全设置。

### Stable 稳定级别

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| OTLP gRPC Exporter | traces, metrics, logs | contrib, core, K8s, otlp | 通过 gRPC 发送 OTLP 格式数据，支持 TLS，是生产环境首选 |
| OTLP HTTP Exporter | traces, metrics, logs | contrib, core, K8s, otlp | 通过 HTTP 发送 OTLP 格式数据，支持 TLS |

### Beta 级别（生产可用）

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| AlibabaCloud LogService Exporter | traces, metrics, logs | contrib | 发送数据到阿里云日志服务 |
| AWS Kinesis Exporter | traces, metrics, logs | contrib | 发送数据到 AWS Kinesis Data Streams |
| AWS X-Ray Exporter | traces | contrib | 发送追踪数据到 AWS X-Ray |
| Azure Data Explorer Exporter | traces, metrics, logs | contrib | 发送数据到 Azure Data Explorer (Kusto) |
| Azure Monitor Exporter | traces, metrics, logs | contrib | 发送数据到 Azure Monitor / Application Insights |
| ClickHouse Exporter | traces, metrics, logs | contrib | 发送数据到 ClickHouse 列式数据库 |
| Coralogix Exporter | traces, metrics, logs | contrib | 发送数据到 Coralogix 可观测平台 |
| Datadog Exporter | traces, metrics, logs | contrib | 发送数据到 Datadog APM/Metrics/Logs |
| Debug Exporter | traces, metrics, logs | contrib, core, K8s | 输出详细调试信息到控制台（v0.86.0 前称为 logging exporter） |
| Elasticsearch Exporter | traces, logs | contrib | 发送数据到 Elasticsearch |
| File Exporter | traces, metrics, logs | contrib, core, K8s | 将遥测数据写入本地文件 |
| Google Cloud Exporter | traces, metrics, logs | contrib | 发送数据到 Google Cloud Monitoring/Trace/Logging |
| Google Cloud Pub/Sub Exporter | traces, metrics, logs | contrib | 发布数据到 Google Cloud Pub/Sub |
| InfluxDB Exporter | metrics | contrib | 发送指标到 InfluxDB 时序数据库 |
| Kafka Exporter | traces, metrics, logs | contrib | 将遥测数据发布到 Kafka |
| Load Balancing Exporter | traces, logs | contrib, K8s | 基于 TraceID/Service 进行负载均衡，常用于尾部采样场景 |
| Logz.io Exporter | traces, logs | contrib | 发送数据到 Logz.io |
| No-op Exporter | traces, metrics, logs | contrib, K8s | 空实现，丢弃所有数据（用于测试） |
| OpenTelemetry Arrow Exporter | traces, metrics, logs | contrib, K8s | 使用 Apache Arrow 格式传输，高效压缩大批量数据 |
| Prometheus Exporter | metrics | contrib, core, K8s | 暴露 Prometheus scrape 端点，供 Prometheus 拉取 |
| Prometheus Remote Write Exporter | metrics | contrib, K8s | 推送指标到支持 Prometheus Remote Write 的后端 |
| SignalFx Exporter | metrics, logs | contrib | 发送数据到 Splunk SignalFx（traces 已废弃） |
| Splunk HEC Exporter | traces, logs | contrib | 发送数据到 Splunk HTTP Event Collector |
| Sumo Logic Exporter | traces, metrics, logs | contrib | 发送数据到 Sumo Logic |
| Zipkin Exporter | traces | contrib | 发送追踪数据到 Zipkin |

### Alpha 级别

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| AWS CloudWatch Logs Exporter | logs | contrib | 发送日志到 AWS CloudWatch Logs |
| AWS S3 Exporter | traces, metrics, logs | contrib | 将遥测数据存储到 AWS S3 |
| Azure Blob Storage Exporter | traces, metrics, logs | contrib | 将数据存储到 Azure Blob Storage |
| BMC Helix Exporter | metrics | contrib | 发送指标到 BMC Helix Operations Management |
| Cassandra Exporter | traces | contrib | 存储追踪数据到 Apache Cassandra |
| DataSet Exporter | traces, metrics, logs | contrib | 发送数据到 Scalyr/DataSet |
| Apache Doris Exporter | traces, metrics, logs | contrib | 存储数据到 Apache Doris |
| Faro Exporter | traces, logs | contrib | 发送数据到 Grafana Faro |
| Google Cloud Storage Exporter | traces, metrics, logs | contrib | 将数据存储到 Google Cloud Storage |
| Honeycomb Marker Exporter | logs | contrib | 在 Honeycomb 中创建 Marker 标记事件 |
| LogicMonitor Exporter | metrics, logs | contrib | 发送数据到 LogicMonitor |
| OpenSearch Exporter | traces, logs | contrib | 发送数据到 OpenSearch |
| Pulsar Exporter | traces, metrics, logs | contrib | 发布数据到 Apache Pulsar |
| RabbitMQ Exporter | traces, metrics, logs | contrib | 发布数据到 RabbitMQ |
| Sentry Exporter | traces | contrib | 发送追踪数据到 Sentry |
| STEF Exporter | metrics | contrib | 使用 Streaming Telemetry Exchange Format 传输指标 |
| Syslog Exporter | logs | contrib | 转发日志到 Syslog 服务器 |
| Tinybird Exporter | traces, metrics, logs | contrib | 发送数据到 Tinybird 实时分析平台 |
| TencentCloud LogService Exporter | logs | contrib | 发送日志到腾讯云日志服务 (CLS) |

### Development 实验级别

| 组件名称 | 信号类型 | 发行版 | 说明 |
|---------|---------|--------|------|
| Alertmanager Exporter | traces, logs | contrib | 发送告警到 Prometheus Alertmanager |
| Google Cloud Storage Exporter (traces) | traces | contrib | 存储追踪数据到 GCS（实验版本） |
| Sematext Exporter | metrics, logs | contrib | 发送数据到 Sematext Cloud |

### 配置示例

```yaml
exporters:
  # OTLP gRPC（推荐）
  otlp:
    endpoint: otelcol:4317
    tls:
      ca_file: /etc/ssl/ca.pem

  # OTLP HTTP
  otlphttp:
    endpoint: https://otelcol:4318

  # 调试输出（本地开发用）
  debug:
    verbosity: detailed

  # Prometheus 暴露端点
  prometheus:
    endpoint: "0.0.0.0:8889"
    namespace: "myapp"

  # Prometheus Remote Write
  prometheusremotewrite:
    endpoint: "http://prometheus:9090/api/v1/write"

  # Kafka
  kafka:
    protocol_version: 2.6.0
    brokers: [kafka:9092]
    topic: otlp_spans

  # 写入本地文件
  file:
    path: /var/log/otel/traces.json

  # Jaeger（通过 OTLP gRPC）
  otlp/jaeger:
    endpoint: jaeger-collector:4317
    tls:
      insecure: true

  # Zipkin
  zipkin:
    endpoint: "http://zipkin:9411/api/v2/spans"
    format: proto
```

---

## Connectors 连接器

连接器是 Collector 中一种特殊组件，同时扮演两个角色：
- 作为一条流水线的**导出器**（消费数据）
- 作为另一条流水线的**接收器**（产生数据）

连接器使得不同类型的遥测数据可以相互转换和路由。例如：从 traces 中提取指标、将一种信号类型路由到另一种类型。

在配置文件的 `connectors:` 段定义，必须同时在两个流水线中引用（一个作为 exporter，一个作为 receiver）。

### 可用连接器（v0.157.0）

#### 核心/全平台可用（contrib + core + K8s）

| 组件名称 | 说明 |
|---------|------|
| Forward Connector | 最简单的连接器，将一条流水线的数据直接转发到另一条同类型流水线，用于扇出（fan-out）场景 |

#### Contrib + K8s 可用

| 组件名称 | 说明 |
|---------|------|
| Count Connector | 统计 span/span event/metric 数据点/日志的数量，并以指标形式输出；支持按 OTTL 条件分类计数 |
| Exceptions Connector | 从 trace span 中检测异常，将异常事件转换为指标 |
| Failover Connector | 在多个流水线之间提供故障转移（主备切换）能力 |
| OTLP JSON Connector | 将 OTLP JSON 格式的日志转换为结构化遥测数据 |
| Round-Robin Connector | 在多个下游流水线之间轮询分发数据，实现负载均衡 |
| Routing Connector | 根据属性或 OTTL 表达式将数据路由到不同的流水线 |
| Service Graph Connector | 从 traces 中生成服务依赖图指标（请求率、错误率、延迟等），转换为 metrics |

#### 仅 Contrib 可用

| 组件名称 | 说明 |
|---------|------|
| Datadog Connector | 将 Datadog 格式 traces 转换为 Datadog 格式 metrics（APM Stats） |
| Grafana Cloud Connector | 为 Grafana Cloud 生成优化的遥测数据摘要 |
| Metrics as Logs Connector | 将指标数据以日志格式输出，用于特殊集成场景 |
| Signal to Metrics Connector | 从任意信号类型（traces/logs/metrics）生成新的指标 |
| Slow SQL Connector | 从数据库 span 中识别慢查询并生成专项指标 |
| Span Metrics Connector | 从 trace span 中生成 RED（请求率、错误率、延迟）指标，是 Service Graph 的前身 |
| Sum Connector | 对数值属性求和并以指标形式输出 |

### 配置示例

```yaml
connectors:
  # Forward Connector：将 traces 流水线数据转发到另一条 traces 流水线
  forward:

  # Count Connector：统计 span 数量，输出为 metrics
  count:
    spanevents:
      my.exception.count:
        description: "Number of exception span events"
        conditions:
          - 'name == "exception"'

  # Span Metrics Connector：从 traces 生成 RED 指标
  spanmetrics:
    namespace: span.metrics
    exemplars:
      enabled: true
    dimensions:
      - name: http.method
      - name: http.status_code

  # Service Graph Connector：生成服务依赖关系图
  servicegraph:
    latency_histogram_buckets: [100ms, 250ms, 1s, 5s, 10s]
    dimensions:
      - dimension1
      - dimension2

  # Routing Connector：按属性路由
  routing:
    table:
      - statement: route() where attributes["env"] == "dev"
        pipelines: [traces/dev]
      - statement: route() where attributes["env"] == "prod"
        pipelines: [traces/prod]

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [spanmetrics, otlp]   # spanmetrics 充当导出器
    metrics:
      receivers: [spanmetrics]         # spanmetrics 充当接收器
      exporters: [prometheus]
```

---

## Extensions 扩展

扩展提供遥测处理流水线以外的辅助能力，例如健康检查、性能分析、认证、服务发现和存储等。

扩展不直接处理遥测数据，在配置文件的 `extensions:` 段定义，必须在 `service.extensions` 列表中添加才会生效。

### 通用扩展（General Extensions）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Health Check Extension | beta | contrib, core, K8s | 暴露 HTTP 健康检查端点（`/`），供 K8s liveness/readiness probe 使用 |
| Health Check V2 Extension | development | contrib | 下一代健康检查，支持更细粒度的组件级健康状态 |
| HTTP Forwarder Extension | beta | contrib | 将 HTTP 请求转发到指定后端，可用于反向代理场景 |
| Performance Profiler (pprof) | beta | contrib, core, K8s | 暴露 Go pprof 端点，用于性能分析和调试 |
| zPages Extension | beta | contrib, core, K8s | 提供内置 Web 调试页面，展示 pipeline 状态、Span 样本等 |
| Memory Limiter Extension | development | contrib | 扩展形式的内存限制器（不同于处理器形式） |
| MCP Server Extension | development | contrib | 提供 Model Context Protocol 服务器，支持 AI 工具集成 |
| Remote Tap Extension | development | contrib | 允许远程动态采样和查看遥测数据 |

### 认证扩展（Auth Extensions）

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Basic Auth Extension | beta | contrib, K8s | 为接收器提供 HTTP Basic 认证（服务端），或为导出器添加 Basic Auth 请求头 |
| Bearer Token Auth Extension | beta | contrib, K8s | 为 HTTP/gRPC 请求添加 Bearer Token 认证头 |
| Headers Setter Extension | alpha | contrib, K8s | 动态设置 HTTP 请求头，用于导出器认证 |
| Jaeger Remote Sampling Extension | alpha | contrib, K8s | 实现 Jaeger 远程采样策略 API |
| OIDC Auth Extension | beta | contrib, K8s | 为接收器提供 OpenID Connect JWT 令牌验证（服务端） |
| OAuth2 Client Extension | beta | contrib, K8s | 为导出器提供 OAuth2 Client Credentials 认证 |
| SigV4 Auth Extension | beta | contrib, K8s | 为 AWS 服务请求添加 Signature Version 4 签名 |
| ACK Extension | alpha | contrib | Amazon Acknowledge 认证支持 |
| Datadog Auth Extension | alpha | contrib | Datadog API Key 认证 |

### 编码扩展（Encoding Extensions）

用于在不同格式间转换日志、追踪或指标数据。

| 组件名称 | 稳定性 | 说明 |
|---------|--------|------|
| OTLP Encoding Extension | beta | 标准 OTLP protobuf 编码/解码 |
| Text Encoding Extension | beta | 纯文本格式编码/解码 |
| AVRO Encoding Extension | alpha | Apache Avro 格式编码 |
| AWS CloudWatch Encoding Extension | alpha | AWS CloudWatch 日志格式 |
| Jaeger Encoding Extension | alpha | Jaeger 格式编码 |
| JSON Log Encoding Extension | alpha | JSON 格式日志编码 |
| Zipkin Encoding Extension | alpha | Zipkin 格式编码 |
| Azure Monitor Encoding Extension | alpha | Azure Monitor 格式编码 |
| Google Cloud LogEntry Encoding Extension | alpha | Google Cloud Logging 格式 |
| Skywalking Encoding Extension | alpha | Apache SkyWalking 格式 |

### 服务发现/观察者扩展（Observer Extensions）

用于动态发现服务端点，常与 Receiver Creator 配合使用。

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| Docker Observer | beta | contrib | 监听 Docker 容器启停，动态发现服务端点 |
| ECS Observer | beta | contrib | 监听 AWS ECS 任务，动态发现服务端点 |
| Host Observer | beta | contrib | 发现本机监听的端口和进程 |
| Kubernetes Observer | alpha | contrib, K8s | 监听 K8s Pod/Endpoint 变化，动态发现服务 |
| Cloud Foundry Garden Observer | alpha | contrib | 监听 Cloud Foundry 容器 |
| Kafka Topics Observer | deprecated | contrib | 已废弃：监听 Kafka Topics |

### 存储扩展（Storage Extensions）

为需要持久化状态的组件（如 Filelog Receiver、Tail Sampling Processor）提供存储后端。

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| File Storage Extension | beta | contrib, K8s | 将状态持久化到本地文件系统（如保存日志读取位置） |
| Database Storage Extension | alpha | contrib | 将状态持久化到关系型数据库 |
| Redis Storage Extension | alpha | contrib | 将状态持久化到 Redis |

### K8s Leader Elector 扩展

| 组件名称 | 稳定性 | 发行版 | 说明 |
|---------|--------|--------|------|
| K8s LeaderElector Extension | alpha | contrib, K8s | 在多副本 Collector 部署中选举 Leader，确保只有一个实例执行特定任务 |

### 配置示例

```yaml
extensions:
  # 健康检查
  health_check:
    endpoint: "0.0.0.0:13133"

  # pprof 性能分析
  pprof:
    endpoint: "0.0.0.0:1777"

  # zPages 调试页面
  zpages:
    endpoint: "0.0.0.0:55679"

  # Bearer Token 认证
  bearertokenauth:
    token: "my-secret-token"

  # OAuth2 客户端（用于导出器认证）
  oauth2client:
    client_id: my-client-id
    client_secret: my-client-secret
    token_url: https://auth.example.com/oauth2/token
    scopes: ["api.write"]

  # 文件存储（用于 filelog 持久化）
  file_storage:
    directory: /var/lib/otelcol/file_storage
    timeout: 10s

  # OIDC 认证（用于接收器服务端验证）
  oidc:
    issuer_url: https://accounts.google.com
    audience: my-collector

service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    # ...
```

---

## 配置说明

### 完整配置结构

```yaml
# 接收器定义
receivers:
  otlp:
    protocols:
      grpc:
      http:

# 处理器定义
processors:
  memory_limiter:
    limit_mib: 1000
  batch:

# 导出器定义
exporters:
  otlp:
    endpoint: backend:4317
  debug:

# 连接器定义
connectors:
  spanmetrics:

# 扩展定义
extensions:
  health_check:

# 服务配置（决定哪些组件真正生效）
service:
  extensions: [health_check]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp, spanmetrics]
    metrics:
      receivers: [otlp, spanmetrics]
      processors: [memory_limiter, batch]
      exporters: [otlp]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp]
```

### 组件标识符格式

```
type[/name]
```

同一类型可以定义多个实例，名称须唯一：

```yaml
exporters:
  otlp:                    # 标识符: otlp
    endpoint: backend1:4317
  otlp/secondary:          # 标识符: otlp/secondary
    endpoint: backup:4317
  otlp/jaeger:             # 标识符: otlp/jaeger
    endpoint: jaeger:4317
```

### 环境变量替换

```yaml
exporters:
  otlp:
    endpoint: ${env:OTEL_EXPORTER_ENDPOINT}
    headers:
      api-key: ${env:API_KEY:-default-key}   # 支持默认值
```

字面 `$` 符号用 `$$` 表示。

### 配置文件引用

```yaml
# 主配置引用子配置文件
receivers:
  ${file:receivers.yaml}

exporters:
  ${file:exporters.yaml}
```

### 多配置文件合并

```bash
otelcol --config=base.yaml --config=overrides.yaml
```

### 验证配置

```bash
otelcol validate --config=myconfig.yaml
```

### 查看可用组件

```bash
otelcol components
```

### 动态覆盖配置

```bash
otelcol --config=config.yaml \
  --set="exporters::otlp::endpoint=new-backend:4317" \
  --set="processors::batch::timeout=5s"
```

---

## TLS 与认证

### TLS 配置参数

| 参数 | 说明 |
|-----|------|
| `ca_file` | CA 证书路径，用于验证对端证书 |
| `cert_file` | TLS 证书路径 |
| `key_file` | TLS 私钥路径 |
| `client_ca_file` | 用于验证客户端证书的 CA 路径（服务端 mTLS） |
| `insecure` | 禁用 TLS（仅用于开发，不可用于生产） |
| `insecure_skip_verify` | 跳过服务端证书验证（不推荐） |
| `min_version` | 最低 TLS 版本（如 `1.2`、`1.3`） |
| `max_version` | 最高 TLS 版本 |
| `reload_interval` | 证书自动重载间隔 |

### 单向 TLS 示例

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        tls:
          cert_file: /etc/ssl/server.crt
          key_file: /etc/ssl/server.key

exporters:
  otlp:
    endpoint: backend:4317
    tls:
      ca_file: /etc/ssl/ca.pem
```

### 双向 TLS（mTLS）示例

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        tls:
          cert_file: /etc/ssl/server.crt
          key_file: /etc/ssl/server.key
          client_ca_file: /etc/ssl/ca.pem   # 验证客户端证书

exporters:
  otlp:
    endpoint: backend:4317
    tls:
      ca_file: /etc/ssl/ca.pem
      cert_file: /etc/ssl/client.crt        # 客户端证书
      key_file: /etc/ssl/client.key
```

### 代理支持

导出器使用 Go `net/http` 包的遵循以下环境变量：

```bash
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=https://proxy.example.com:8443
export NO_PROXY=localhost,127.0.0.1
```

---

## 发行版说明

| 发行版 | 说明 |
|--------|------|
| **core** | 官方核心发行版，仅包含最稳定的基础组件 |
| **contrib** | 社区贡献版，包含 core 的所有组件 + 大量第三方集成组件 |
| **K8s** | Kubernetes 专用发行版，预置 K8s 环境常用组件 |
| **otlp** | 极简发行版，仅包含 OTLP 接收器和导出器 |

> 推荐大多数用户使用 **contrib** 发行版，它涵盖了最广泛的集成支持。如需自定义，可使用 [OpenTelemetry Collector Builder (ocb)](https://github.com/open-telemetry/opentelemetry-collector/tree/main/cmd/builder) 构建自定义发行版。
