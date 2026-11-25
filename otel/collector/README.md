# OTel Collector 概览

> 原文: https://opentelemetry.io/docs/collector/

OpenTelemetry Collector 是一个与厂商无关的工具，用于接收、处理和导出遥测数据。它无需运行多个代理，通过整合为单个可部署的二进制文件来简化基础设施。

---

## 核心目标

- **可用性（Usability）**：开箱即用，合理的默认配置
- **性能（Performance）**：在默认配置下，单个 Collector 实例可处理高吞吐量遥测数据
- **可观测性（Observability）**：Collector 本身也可观测，提供内部指标
- **可扩展性（Extensibility）**：可通过自定义组件进行扩展
- **统一性（Unification）**：统一处理 Traces（链路追踪）、Metrics（指标）和 Logs（日志）

---

## 何时使用 Collector

### 不需要 Collector 的场景

对于开发环境或小规模部署，直接将遥测数据发送到后端即可：

```
应用 --OTLP--> 后端（Jaeger、Prometheus 等）
```

### 推荐在生产环境使用 Collector

在生产环境中，推荐使用 Collector，原因如下：

- **快速卸载数据**：服务可以迅速将数据发送给 Collector，无需等待后端响应
- **自动重试（Retries）**：Collector 负责处理后端不可用时的重试逻辑
- **批量处理（Batching）**：将多个请求合并，提升传输效率
- **加密（Encryption）**：在 Collector 层统一处理 TLS/mTLS
- **敏感数据过滤（Sensitive data filtering）**：在数据离开基础设施之前进行脱敏处理

### 默认配置优势

所有语言 SDK 中的默认 OTLP Exporter 均指向本地 Collector 端点（`localhost:4317`），因此将 Collector 部署到环境中后，无需重新配置应用程序即可自动开始接收遥测数据。

---

## 稳定性说明

Collector 整体状态为 **"混合（mixed）"**，即各个组件的成熟度不同。每个组件在其 README 中记录了各自的稳定性级别。关键的 bug 修复和安全修复会按照支持策略得到保障。


---

## 架构概览

### 核心概念

Collector 是一个可执行文件，通过可配置的管道（Pipelines）来接收、处理和导出遥测数据。每条管道由以下部分组成：

```
Receivers --> Processors（可选，按顺序执行）--> Exporters
```

数据通过 **fanout consumer** 从 Receivers 流向多个 Exporters。

### 管道（Pipelines）

管道处理三种信号类型之一：

| 类型 | 说明 |
|------|------|
| `traces` | 链路追踪数据 |
| `metrics` | 指标数据 |
| `logs` | 日志数据 |

**管道配置示例：**

```yaml
service:
  pipelines:
    traces:
      receivers: [otlp, zipkin]
      processors: [memory_limiter]
      exporters: [otlp, zipkin]
    metrics:
      receivers: [otlp, prometheus]
      processors: [batch]
      exporters: [otlp, prometheus]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp]
```

### 组件关系说明

**Receivers（接收器）**

- 通常监听网络端口，接收推送或拉取的遥测数据
- 同一个 Receiver 可以向多条管道提供数据
- 注意：如果某条管道的 Processor 发生阻塞，连接到该 Receiver 的其他管道也会被阻塞

**Processors（处理器）**

- 按顺序执行
- 当同一个 Processor 名称出现在多条管道中时，**每条管道始终获得该 Processor 的独立实例**，各自维护独立状态

**Exporters（导出器）**

- 将数据转发到目标后端
- 多条管道可以共享同一个 Exporter
- 支持同一类型的多个实例，使用复合键标识，例如：`otlp/1`、`otlp/2`

### 部署模式图示

#### Agent 模式（代理模式）

Collector 作为守护进程或 Sidecar 与应用程序并行运行，将遥测数据采集与应用代码解耦。

```
[应用程序]
    |
    v (OTLP localhost)
[Collector Agent（本地守护进程/Sidecar）]
    |
    v
[后端 / Gateway Collector]
```

#### Gateway 模式（网关模式）

集中式 Collector 服务，从多个 Agent 或应用库接收数据，并路由到配置的后端。

```
[Collector Agent 1]  \
[Collector Agent 2]   --> [Gateway Collector] --> [Jaeger / Prometheus / Loki / ...]
[App（直接发送）]    /
```

---

## 组件详解

Collector 由五种组件类型构成，每种组件在管道中承担不同角色。

### 1. Receivers（接收器）

接收器从各种来源和格式收集遥测数据，支持推送（push）和拉取（pull）模式。

**常见 Receiver 列表：**

| Receiver | 协议/格式 | 默认端口 |
|----------|-----------|---------|
| `otlp` | OTLP gRPC | 4317 |
| `otlp` | OTLP HTTP | 4318 |
| `jaeger` | Jaeger gRPC/Thrift | 14250/14268 |
| `prometheus` | Prometheus pull | 9090 |
| `zipkin` | Zipkin HTTP | 9411 |
| `fluent_forward` | Fluent Bit/Fluentd | 8006 |

**OTLP Receiver 配置示例：**

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
  prometheus:
    config:
      scrape_configs:
        - job_name: 'my-service'
          scrape_interval: 10s
          static_configs:
            - targets: ['localhost:8080']
```

### 2. Processors（处理器）

处理器在数据传输过程中进行转换、过滤和丰富操作。处理器在管道中的**顺序至关重要**。

**常用 Processor 说明：**

| Processor | 作用 |
|-----------|------|
| `batch` | 批量聚合数据，减少导出请求次数，提升性能 |
| `memory_limiter` | 限制内存使用，防止 OOM（内存溢出）|
| `filter` | 根据属性过滤 spans/metrics/logs |
| `attributes` | 添加、修改、删除或哈希属性 |
| `resource` | 修改资源属性 |
| `transform` | 使用 OTTL（OTel Transform Language）进行复杂转换 |
| `tail_sampling` | 基于完整 trace 结果进行采样（仅 contrib）|
| `spanmetrics` | 从 spans 生成 metrics（connector 模式）|

**推荐的 Processor 顺序：**

```yaml
processors:
  # 1. 首先限制内存，防止过载
  memory_limiter:
    check_interval: 1s
    limit_mib: 400
    spike_limit_mib: 100
  # 2. 然后进行数据转换/过滤
  filter:
    error_mode: ignore
    traces:
      span:
        - 'attributes["http.route"] == "/healthz"'
  # 3. 最后批量处理，提升导出效率
  batch:
    send_batch_size: 10000
    timeout: 10s
```

### 3. Exporters（导出器）

导出器将数据发送到可观测性后端，大多数需要配置目标端点。

**常见 Exporter：**

| Exporter | 目标后端 |
|----------|---------|
| `otlp` | 任意支持 OTLP 的后端 |
| `otlphttp` | 任意支持 OTLP/HTTP 的后端 |
| `jaeger` | Jaeger |
| `prometheus` | Prometheus（暴露 /metrics 端点）|
| `prometheusremotewrite` | Prometheus Remote Write 兼容后端 |
| `zipkin` | Zipkin |
| `logging` | 标准输出（调试用）|
| `debug` | 调试输出（详细）|

**OTLP Exporter 配置示例：**

```yaml
exporters:
  otlp:
    endpoint: "otelcol2:4317"
    tls:
      cert_file: file.cert
      key_file: file.key
  otlp/2:
    endpoint: "otelcol3:4317"
    tls:
      insecure: true
  prometheusremotewrite:
    endpoint: "http://prometheus:9090/api/v1/write"
```

### 4. Connectors（连接器）

连接器**同时充当 Exporter 和 Receiver**，用于桥接两条管道，可以跨管道类型传递或转换数据。

**常见使用场景：**
- 从 traces 管道生成 metrics（如 span metrics）
- 统计管道中的数据量

**连接器配置示例：**

```yaml
connectors:
  spanmetrics:
    histogram:
      explicit:
        buckets: [100us, 1ms, 2ms, 6ms, 10ms, 100ms, 250ms]
    dimensions:
      - name: http.method
        default: GET
      - name: http.status_code
    dimensions_cache_size: 1000
    aggregation_temporality: AGGREGATION_TEMPORALITY_CUMULATIVE

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [spanmetrics]  # 作为 Exporter
    metrics:
      receivers: [spanmetrics]  # 作为 Receiver
      exporters: [prometheus]
```

### 5. Extensions（扩展）

扩展添加管道之外的辅助能力，如健康检查、性能分析、调试 UI 等。默认情况下**不启用任何扩展**。

**常用扩展：**

| Extension | 功能 |
|-----------|------|
| `health_check` | HTTP 健康检查端点 |
| `pprof` | Go pprof 性能分析端点 |
| `zpages` | zPages 调试界面（traces、metrics 可视化）|
| `basicauth` | 基本认证 |
| `oauth2client` | OAuth2 客户端认证 |
| `oidc` | OIDC 认证 |

**扩展配置示例：**

```yaml
extensions:
  health_check:
    endpoint: 0.0.0.0:13133
  pprof:
    endpoint: 0.0.0.0:1888
  zpages:
    endpoint: 0.0.0.0:55679

service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp]
```

---

## 配置详解

### 配置文件位置与加载

默认配置文件路径为 `/etc/<otel-directory>/config.yaml`。可通过 `--config` 标志指定配置文件路径或 URI。

**支持的 URI 方案：**

| 方案 | 示例 |
|------|------|
| `file:` | `--config file:/path/to/config.yaml` |
| `env:` | `--config env:MY_CONFIG_VAR` |
| `yaml:` | `--config "yaml:exporters::debug: {}"` |
| `http:` | `--config http://server/config.yaml` |
| `https:` | `--config https://server/config.yaml` |

**合并多个配置文件：**

```bash
otelcol --config file:/path/config1.yaml --config file:/path/config2.yaml
```

**验证配置（不运行）：**

```bash
otelcol validate --config config.yaml
```

### 配置结构

一个完整的配置文件包含以下顶层部分：

```yaml
# 接收器定义
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

# 处理器定义
processors:
  batch: {}

# 导出器定义
exporters:
  debug:
    verbosity: detailed

# 连接器定义（可选）
connectors:
  spanmetrics: {}

# 扩展定义（可选）
extensions:
  health_check: 

# Service 部分激活组件（必须）
service:
  extensions: [health_check]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [debug]
```

> 重要：任何已定义但未出现在 `service.pipelines`（或 `service.extensions`）中的组件是**无效的**，不会被加载。

### 组件标识符语法

组件使用 `type[/name]` 语法，允许同一类型存在多个实例：

```yaml
exporters:
  otlp:           # type = otlp, name = (默认)
    endpoint: "backend1:4317"
  otlp/dev:       # type = otlp, name = dev
    endpoint: "backend2:4317"
  otlp/prod:      # type = otlp, name = prod
    endpoint: "backend3:4317"
    tls:
      cert_file: prod.cert
      key_file: prod.key
```

### 环境变量

配置文件支持通过 `${env:VAR_NAME}` 语法引用环境变量，并支持默认值：

```yaml
exporters:
  otlp:
    endpoint: "${env:OTLP_ENDPOINT}"
    headers:
      authorization: "Bearer ${env:API_TOKEN}"
  prometheus:
    endpoint: "${env:PROM_ENDPOINT:-0.0.0.0:8888}"
```

**命令行覆盖（`--set` 标志）：**

在所有配置合并后，可通过 `--set` 进行覆盖：

```bash
otelcol --config config.yaml --set "exporters::otlp::endpoint=newhost:4317"
```

### TLS / mTLS 配置

**Receiver 侧（服务端）TLS：**

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        tls:
          cert_file: server.crt
          key_file: server.key
          client_ca_file: ca.crt  # mTLS：验证客户端证书
```

**Exporter 侧（客户端）TLS：**

```yaml
exporters:
  otlp:
    endpoint: "secure-backend:4317"
    tls:
      ca_file: ca.crt
      cert_file: client.crt
      key_file: client.key
```

**跳过 TLS 验证（仅用于开发）：**

```yaml
exporters:
  otlp:
    endpoint: "localhost:4317"
    tls:
      insecure: true
```

### 认证配置

通过扩展实现认证（Exporter 和 Receiver 均支持）：

```yaml
extensions:
  basicauth/server:
    htpasswd:
      inline: |
        user1:$2y$10$...
  oauth2client:
    client_id: my-client
    client_secret: ${env:OAUTH_SECRET}
    token_url: https://auth.example.com/oauth2/token
    scopes: ["api.metrics"]

receivers:
  otlp:
    protocols:
      http:
        auth:
          authenticator: basicauth/server

exporters:
  otlp:
    endpoint: "backend:4317"
    auth:
      authenticator: oauth2client
```

### 查看可用组件和解析后的配置

```bash
# 列出所有可用组件
otelcol components

# 打印解析后的最终配置（实验性功能）
otelcol print-config --config config.yaml
```

---

## 快速入门

### 前提条件

- Docker（用于拉取 Collector 镜像）
- Go（最新两个次要版本之一）
- 设置 `GOBIN` 环境变量并加入 `PATH`

### 步骤 1：拉取 Collector 镜像

```bash
docker pull otel/opentelemetry-collector:0.157.0
```

### 步骤 2：安装 Trace 生成器

```bash
go install github.com/open-telemetry/opentelemetry-collector-contrib/cmd/telemetrygen@latest
```

### 步骤 3：启动 Collector

暴露三个端口：
- `4317`：OTLP/gRPC
- `4318`：OTLP/HTTP
- `55679`：ZPages 调试 UI

```bash
docker run \
  -p 4317:4317 \
  -p 4318:4318 \
  -p 55679:55679 \
  otel/opentelemetry-collector:0.157.0 \
  2>&1 | tee collector-output.txt
```

### 步骤 4：发送测试 Traces

在另一个终端中执行：

```bash
$GOBIN/telemetrygen traces --otlp-insecure --traces 3
```

### 步骤 5：验证数据接收

```bash
grep -E "TraceID|SpanID|Name|Kind|Status" collector-output.txt
```

预期输出示例：

```
TraceID       : 7e965e5e2a...
SpanID        : 5fdbfc2a10...
Name          : otelcol/traces
Kind          : SPAN_KIND_CLIENT
Status        : STATUS_CODE_UNSET
```

### 步骤 6：浏览调试 UI

打开浏览器访问：`http://localhost:55679/debug/tracez`

可视化查看接收到的 traces 数据。

### 步骤 7：停止

按 `Ctrl-C` 停止 Collector。

> 注意：这是基本的本地设置，不适用于生产环境。

---

## 扩缩容

### 何时需要扩缩容

**需要扩容的信号：**

| 指标 | 说明 |
|------|------|
| `otelcol_processor_refused_spans` 持续升高 | 内存压力过大，数据被拒绝进入管道 |
| `otelcol_exporter_queue_size` 接近 `otelcol_exporter_queue_capacity` 的 60-70% | 导出队列快满，需要扩容 |

**不应扩容的信号：**

| 情况 | 说明 |
|------|------|
| `otelcol_exporter_send_failed_spans` 持续升高 | 后端是瓶颈，扩容 Collector 会使情况更糟 |
| 队列大小随容量增加成比例增长 | 问题在 Collector 外部 |

**最小副本建议：**

建议维持至少 **3 个副本**以保证弹性。

### 不同组件的扩容策略

#### 无状态组件（Stateless）

最简单的扩容方式：在负载均衡器后面添加副本。

- gRPC/OTLP 使用 L7 负载均衡器
- Kubernetes 上使用 DaemonSet 或 Sidecar
- OTel Operator 可自动注入 Sidecar

```yaml
# Kubernetes DaemonSet 示例
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: otel-collector-agent
spec:
  selector:
    matchLabels:
      app: otel-collector
  template:
    spec:
      containers:
        - name: otel-collector
          image: otel/opentelemetry-collector:0.157.0
```

#### 数据抓取组件（Scrapers，如 Prometheus）

需要在多个实例之间分片端点，避免重复抓取。

使用 **Target Allocator**（OTel Operator 提供）自动将抓取目标分配到集群中的各个 Collector 实例：

```yaml
# OpenTelemetryCollector CR 示例
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
spec:
  mode: statefulset
  targetAllocator:
    enabled: true
    allocationStrategy: consistent-hashing
  config: |
    receivers:
      prometheus:
        config:
          scrape_configs:
            - job_name: 'auto-discovered'
              http_sd_configs:
                - url: http://targetallocator:80/jobs/auto-discovered/targets
```

#### 有状态组件（Stateful，如 Tail Sampling）

有状态处理（如 tail sampling、span-to-metrics）需要同一 trace 的所有 spans 路由到同一个 Collector 实例。

解决方案：在前面加一层 **Load Balancing Exporter**：

```yaml
# 第一层：路由层
exporters:
  loadbalancing:
    protocol:
      otlp:
        tls:
          insecure: true
    resolver:
      dns:
        hostname: otelcol-backend.default.svc.cluster.local
        port: 4317

# Load Balancing Exporter 根据 Trace ID 或 Service Name 进行一致性哈希路由
# 确保同一 trace 的所有 spans 发送到同一后端 Collector 实例
```

---

## 安全最佳实践

### 主机安全

- 以最小权限用户运行 Collector
- 限制对配置文件的文件系统访问权限
- 使用容器时，避免以 root 身份运行

### 配置安全

- 不要在配置文件中硬编码密钥，使用环境变量（`${env:SECRET}`）
- 为所有网络通信启用 TLS/mTLS
- 使用认证扩展保护 Receiver 端点
- 定期轮换证书和密钥

### 数据安全

- 使用 `filter` Processor 移除不必要的敏感属性
- 使用 `attributes` Processor 对敏感字段进行哈希处理

```yaml
processors:
  attributes:
    actions:
      - key: user.password
        action: delete
      - key: credit_card_number
        action: hash
  filter:
    error_mode: ignore
    traces:
      span:
        - 'attributes["http.url"] contains "token="'
```

---

## 发行版

### Core vs Contrib

| 发行版 | 说明 |
|--------|------|
| **opentelemetry-collector** (Core) | 仅包含核心稳定组件，二进制体积小 |
| **opentelemetry-collector-contrib** | 包含所有社区贡献组件，功能最全 |

### 自定义发行版（OCB）

使用 **OpenTelemetry Collector Builder (ocb)** 工具构建仅包含所需组件的自定义发行版：

```bash
# 安装 ocb
go install go.opentelemetry.io/collector/cmd/builder@latest

# builder 配置文件 (otelcol-builder.yaml)
```

```yaml
dist:
  name: otelcol-custom
  description: Custom OTel Collector
  output_path: ./dist

extensions:
  - gomod: go.opentelemetry.io/collector/extension/zpagesextension v0.157.0

receivers:
  - gomod: go.opentelemetry.io/collector/receiver/otlpreceiver v0.157.0

processors:
  - gomod: go.opentelemetry.io/collector/processor/batchprocessor v0.157.0

exporters:
  - gomod: go.opentelemetry.io/collector/exporter/otlpexporter v0.157.0
  - gomod: go.opentelemetry.io/collector/exporter/debugexporter v0.157.0
```

```bash
# 构建自定义 Collector
builder --config otelcol-builder.yaml
```

---

## 管理与运维

### 内部遥测

Collector 本身会暴露内部指标，用于监控其健康状态：

**关键指标：**

| 指标 | 说明 |
|------|------|
| `otelcol_receiver_accepted_spans` | 成功接收的 spans 数量 |
| `otelcol_receiver_refused_spans` | 被拒绝的 spans 数量 |
| `otelcol_processor_refused_spans` | Processor 拒绝的 spans |
| `otelcol_exporter_sent_spans` | 成功导出的 spans 数量 |
| `otelcol_exporter_send_failed_spans` | 导出失败的 spans |
| `otelcol_exporter_queue_size` | 导出队列当前大小 |
| `otelcol_exporter_queue_capacity` | 导出队列最大容量 |

**启用内部指标暴露（Prometheus 格式）：**

```yaml
service:
  telemetry:
    metrics:
      level: detailed
      address: 0.0.0.0:8888
    logs:
      level: info
      output_paths: [stdout]
```

### 弹性与容错

**队列与重试配置：**

```yaml
exporters:
  otlp:
    endpoint: "backend:4317"
    retry_on_failure:
      enabled: true
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 300s
    sending_queue:
      enabled: true
      num_consumers: 10
      queue_size: 1000
      storage: file_storage  # 持久化队列（需要 file_storage 扩展）

extensions:
  file_storage:
    directory: /var/lib/otelcol/queue
```

---

## 组件注册表

官方维护了一个包含所有社区和 contrib 组件的注册表，可在以下地址查询：

- **官方注册表**：https://opentelemetry.io/ecosystem/registry/
- **Contrib 仓库**：https://github.com/open-telemetry/opentelemetry-collector-contrib

通过注册表可以查找：
- 特定厂商的 Exporter（Datadog、New Relic、Grafana 等）
- 专用 Receiver（AWS、GCP、Azure 等云平台）
- 社区贡献的 Processor 和 Extension

---

## 相关文档链接

| 主题 | 链接 |
|------|------|
| 快速入门 | https://opentelemetry.io/docs/collector/quick-start/ |
| 安装指南 | https://opentelemetry.io/docs/collector/installation/ |
| 配置参考 | https://opentelemetry.io/docs/collector/configuration/ |
| 架构详解 | https://opentelemetry.io/docs/collector/architecture/ |
| 组件概览 | https://opentelemetry.io/docs/collector/components/ |
| 扩缩容指南 | https://opentelemetry.io/docs/collector/scaling/ |
| 内部遥测 | https://opentelemetry.io/docs/collector/internal-telemetry/ |
| 弹性机制 | https://opentelemetry.io/docs/collector/resiliency/ |
| 故障排查 | https://opentelemetry.io/docs/collector/troubleshooting/ |
| 自定义组件开发 | https://opentelemetry.io/docs/collector/custom-components/ |
| 组件注册表 | https://opentelemetry.io/ecosystem/registry/ |
