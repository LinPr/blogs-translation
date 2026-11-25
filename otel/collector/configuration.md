# Collector 配置详解

> 原文: https://opentelemetry.io/docs/collector/configuration/

## 目录

1. [配置文件位置与加载方式](#配置文件位置与加载方式)
2. [配置结构概览](#配置结构概览)
3. [Receivers（接收器）](#receivers接收器)
4. [Processors（处理器）](#processors处理器)
5. [Exporters（导出器）](#exporters导出器)
6. [Connectors（连接器）](#connectors连接器)
7. [Extensions（扩展）](#extensions扩展)
8. [Service（服务）](#service服务)
9. [环境变量](#环境变量)
10. [代理支持](#代理支持)
11. [认证](#认证)
12. [TLS 与证书](#tls-与证书)
13. [使用 --set 覆盖配置](#使用---set-覆盖配置)
14. [嵌入其他配置文件](#嵌入其他配置文件)
15. [查看发行版中可用的组件](#查看发行版中可用的组件)
16. [打印最终配置（实验性功能）](#打印最终配置实验性功能)

---

## 配置文件位置与加载方式

默认配置文件路径为 `/etc/<otel-directory>/config.yaml`，其中目录名因发行版不同而异（例如 `otelcol`、`otelcol-contrib`）。

### 使用 `--config` 标志

`--config` 标志接受文件路径或 URI 格式字符串，支持以下格式：

| URI 格式 | 说明 |
|---|---|
| `file:path/to/config.yaml` | 从文件加载配置 |
| `env:MY_ENV_VAR` | 从环境变量加载配置 |
| `yaml:exporters::debug::verbosity: detailed` | 直接内联 YAML 内容 |
| `http://...` 或 `https://...` | 从 HTTP/HTTPS URL 加载配置 |

```shell
# 从文件加载
otelcol --config=customconfig.yaml

# 合并多个配置文件
otelcol --config=file:/path/to/first/file --config=file:/path/to/second/file

# 从环境变量和 HTTPS URL 加载
otelcol --config=env:MY_CONFIG_IN_AN_ENVVAR --config=https://server/config.yaml

# 直接内联 YAML
otelcol --config="yaml:exporters::debug::verbosity: normal"
```

> **注意**：URI 格式中使用 `::` 作为嵌套 YAML 键的分隔符，以避免点号（`.`）的歧义。例如：`receivers::docker_stats::metrics::container.cpu.utilization::enabled: false`

### 验证配置文件

```shell
otelcol validate --config=customconfig.yaml
```

---

## 配置结构概览

OpenTelemetry Collector 配置由以下四种 Pipeline 组件类型和一种辅助组件类型构成：

| 组件类型 | 说明 |
|---|---|
| **Receivers（接收器）** | 负责将遥测数据摄入到 Collector |
| **Processors（处理器）** | 对数据进行转换或过滤 |
| **Exporters（导出器）** | 将数据发送到后端系统 |
| **Connectors（连接器）** | 连接两条 Pipeline，充当桥梁 |
| **Extensions（扩展）** | 提供辅助能力（健康检查、服务发现等），不直接处理遥测数据 |

> **重要**：组件必须同时满足两个条件才能生效：
> 1. 在其对应的配置节（如 `receivers:`）中**配置**
> 2. 在 `service.pipelines`（或 `service.extensions`）中**启用/引用**

### 组件标识符格式

组件标识符遵循 `type[/name]` 格式，例如 `otlp` 或 `otlp/2`。这允许同一类型的组件有多个实例。

### 完整配置文件示例

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  otlp_grpc:
    endpoint: otelcol:4317
    sending_queue:
      batch:

extensions:
  health_check:
    endpoint: 0.0.0.0:13133
  pprof:
    endpoint: 0.0.0.0:1777
  zpages:
    endpoint: 0.0.0.0:55679

service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp_grpc]
    metrics:
      receivers: [otlp]
      exporters: [otlp_grpc]
    logs:
      receivers: [otlp]
      exporters: [otlp_grpc]
```

### 同类型组件的多实例配置示例

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
  otlp/2:
    protocols:
      grpc:
        endpoint: 0.0.0.0:55690

exporters:
  otlp_grpc:
    endpoint: otelcol:4317
    sending_queue:
      batch:
  otlp_grpc/2:
    endpoint: otelcol2:4317
    sending_queue:
      batch:

extensions:
  health_check:
    endpoint: 0.0.0.0:13133
  pprof:
    endpoint: 0.0.0.0:1777
  zpages:
    endpoint: 0.0.0.0:55679

service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp_grpc]
    traces/2:
      receivers: [otlp/2]
      exporters: [otlp_grpc/2]
    metrics:
      receivers: [otlp]
      exporters: [otlp_grpc]
    logs:
      receivers: [otlp]
      exporters: [otlp_grpc]
```

---

## Receivers（接收器）

接收器在 `receivers:` 节下定义。配置接收器并不会自动启用它——必须将其添加到 Pipeline 中才能生效。

接收器负责将数据摄入 Collector，支持推送（push）和拉取（pull）两种模式。

```yaml
receivers:
  # 数据来源: logs（日志）
  fluentforward:
    endpoint: 0.0.0.0:8006

  # 数据来源: metrics（指标）
  host_metrics:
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

  # 数据来源: traces（链路追踪）
  jaeger:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      thrift_binary:
      thrift_compact:
      thrift_http:

  # 数据来源: traces, metrics, logs
  kafka:
    protocol_version: 2.0.0

  # 数据来源: traces, metrics
  opencensus:

  # 数据来源: traces, metrics, logs
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        tls:
          cert_file: cert.pem
          key_file: cert-key.pem
      http:
        endpoint: 0.0.0.0:4318

  # 数据来源: metrics（指标）
  prometheus:
    config:
      scrape_configs:
        - job_name: otel-collector
          scrape_interval: 5s
          static_configs:
            - targets: [localhost:8888]

  # 数据来源: traces（链路追踪）
  zipkin:
```

---

## Processors（处理器）

处理器在 `processors:` 节下定义，是可选的，但官方推荐使用部分处理器。Pipeline 中处理器的顺序决定了数据的处理顺序。

```yaml
processors:
  # 数据来源: traces（链路追踪）
  # 对 Span 属性进行增删改操作
  attributes:
    actions:
      - key: environment
        value: production
        action: insert        # 插入新属性
      - key: db.statement
        action: delete        # 删除属性
      - key: email
        action: hash          # 对属性值进行哈希处理

  # 数据来源: traces, metrics, logs
  # 使用 OTTL 表达式过滤数据
  filter:
    error_mode: ignore
    traces:
      span:
        - 'attributes["container.name"] == "app_container_1"'
        - 'resource.attributes["host.name"] == "localhost"'
        - 'name == "app_3"'
      spanevent:
        - 'attributes["grpc"] == true'
        - 'IsMatch(name, ".*grpc.*")'
    metrics:
      metric:
        - 'name == "my.metric" and resource.attributes["my_label"] == "abc123"'
        - 'type == METRIC_DATA_TYPE_HISTOGRAM'
      datapoint:
        - 'metric.type == METRIC_DATA_TYPE_SUMMARY'
        - 'resource.attributes["service.name"] == "my_service_name"'
    logs:
      log_record:
        - 'IsMatch(body, ".*password.*")'
        - 'severity_number < SEVERITY_NUMBER_WARN'

  # 数据来源: traces, metrics, logs
  # 限制内存使用
  memory_limiter:
    check_interval: 5s
    limit_mib: 4000
    spike_limit_mib: 500

  # 数据来源: traces（链路追踪）
  # 对资源属性进行增删改操作
  resource:
    attributes:
      - key: cloud.zone
        value: zone-1
        action: upsert        # 更新或插入属性
      - key: k8s.cluster.name
        from_attribute: k8s-cluster
        action: insert
      - key: redundant-attribute
        action: delete

  # 数据来源: traces（链路追踪）
  # 概率采样
  probabilistic_sampler:
    hash_seed: 22
    sampling_percentage: 15   # 采样 15% 的 Trace

  # 数据来源: traces（链路追踪）
  # 重命名 Span 或从 Span 名称中提取属性
  span:
    name:
      to_attributes:
        rules:
          - ^\/api\/v1\/document\/(?P<documentId>.*)\/update$
      from_attributes: [db.svc, operation]
      separator: '::'
```

---

## Exporters（导出器）

导出器在 `exporters:` 节下定义，负责将数据发送到一个或多个后端系统。同一类型的导出器可以使用 `type/name` 格式创建多个实例。

```yaml
exporters:
  # 数据来源: traces, metrics, logs
  # 写入 JSON 文件
  file:
    path: ./filename.json

  # 数据来源: traces（链路追踪）
  # 通过 OTLP gRPC 发送到 Jaeger
  otlp_grpc/jaeger:
    endpoint: jaeger-server:4317
    tls:
      cert_file: cert.pem
      key_file: cert-key.pem

  # 数据来源: traces, metrics, logs
  kafka:
    protocol_version: 2.0.0

  # 数据来源: traces, metrics, logs
  # 注意：v0.86.0 之前的版本使用 `logging` 而非 `debug`
  debug:
    verbosity: detailed

  # 数据来源: traces, metrics
  opencensus:
    endpoint: otelcol2:55678

  # 数据来源: traces, metrics, logs
  # 通过 OTLP gRPC 发送
  otlp_grpc:
    endpoint: otelcol2:4317
    tls:
      cert_file: cert.pem
      key_file: cert-key.pem

  # 数据来源: traces, metrics
  # 通过 OTLP HTTP 发送
  otlp_http:
    endpoint: https://otlp.example.com:4318

  # 数据来源: metrics（指标）
  # 以 Prometheus 格式暴露指标
  prometheus:
    endpoint: 0.0.0.0:8889
    namespace: default

  # 数据来源: metrics（指标）
  # 推送到 Prometheus Remote Write 端点
  prometheusremotewrite:
    endpoint: http://prometheus.example.com:9411/api/prom/push

  # 数据来源: traces（链路追踪）
  zipkin:
    endpoint: http://zipkin.example.com:9411/api/v2/spans
```

---

## Connectors（连接器）

连接器在 `connectors:` 节下定义。连接器同时充当一条 Pipeline 的**导出器**（Exporter）和另一条 Pipeline 的**接收器**（Receiver），可以在不同信号类型之间进行桥接。

**典型用例**：`count` 连接器消费 Traces 并生成 Metrics。

```yaml
receivers:
  foo:

exporters:
  bar:

connectors:
  count:
    spanevents:
      my.prod.event.count:
        description: The number of span events from my prod environment.
        conditions:
          - 'attributes["env"] == "prod"'
          - 'name == "prodevent"'

service:
  pipelines:
    traces:
      receivers: [foo]
      exporters: [count]   # count 在此充当导出器
    metrics:
      receivers: [count]   # count 在此充当接收器
      exporters: [bar]
```

---

## Extensions（扩展）

扩展在 `extensions:` 节下定义。扩展不直接与遥测数据交互，而是提供辅助功能。必须在 `service.extensions` 中列出才能激活。

```yaml
extensions:
  # 暴露健康检查 HTTP 端点
  health_check:
    endpoint: 0.0.0.0:13133

  # Go pprof 性能分析端点
  pprof:
    endpoint: 0.0.0.0:1777

  # zPages 诊断页面
  zpages:
    endpoint: 0.0.0.0:55679
```

---

## Service（服务）

`service:` 节是将所有组件组合起来的关键部分，包含三个子节：

### service.extensions

列出需要激活的扩展：

```yaml
service:
  extensions: [health_check, pprof, zpages]
```

### service.pipelines

定义数据处理管道。Pipeline 类型包括 `traces`、`metrics`、`logs`。每个 Pipeline 包含：
- `receivers`：接收器列表（必填）
- `processors`：处理器列表（可选，顺序影响处理顺序）
- `exporters`：导出器列表（必填）

同一组件可以出现在多条 Pipeline 中；处理器在每条 Pipeline 中获得独立实例。额外的 Pipeline 使用 `type/name` 语法（例如 `traces/2`）。

```yaml
service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    metrics:
      receivers: [opencensus, prometheus]
      exporters: [opencensus, prometheus]
    traces:
      receivers: [opencensus, jaeger]
      processors: [memory_limiter]
      exporters: [opencensus, zipkin]
    traces/2:
      receivers: [opencensus]
      exporters: [zipkin]
```

### service.telemetry

配置 Collector 自身的内部日志和指标。详情参见内部遥测文档。

---

## 环境变量

在配置文件中通过 `${env:VAR_NAME}` 格式引用环境变量。

### 基本用法

```yaml
processors:
  attributes/example:
    actions:
      - key: ${env:DB_KEY}
        action: ${env:OPERATION}
```

### 带默认值（bash 风格回退）

```yaml
processors:
  attributes/example:
    actions:
      - key: ${env:DB_KEY:-mydefault}
        action: ${env:OPERATION:-}
```

### 转义字面量美元符号

使用 `$$` 来表示字面量的 `$` 符号：

```yaml
exporters:
  prometheus:
    endpoint: prometheus:8889
    namespace: $$DataVisualization
```

---

## 代理支持

使用 Go `net/http` 包的导出器会自动遵循在 Collector 启动时设置的以下环境变量：

| 环境变量 | 说明 |
|---|---|
| `HTTP_PROXY` | HTTP 代理地址 |
| `HTTPS_PROXY` | HTTPS 代理地址 |
| `NO_PROXY` | 不通过代理的地址列表 |

---

## 认证

认证功能通过扩展机制实现。认证器可以扮演两种角色：

- **服务端认证器（Server Authenticator）**：作用于接收器（Receiver），用于验证入站请求
- **客户端认证器（Client Authenticator）**：作用于导出器（Exporter），为出站请求附加认证信息

### 配置步骤

1. 在 `extensions:` 下添加认证扩展
2. 在 `service.extensions` 中引用该扩展
3. 在接收器或导出器的 `auth.authenticator` 字段中引用该扩展

### OIDC 认证示例（接收器端）

```yaml
extensions:
  oidc:
    issuer_url: http://localhost:8080/auth/realms/opentelemetry
    audience: collector

receivers:
  otlp/auth:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        auth:
          authenticator: oidc

processors:

exporters:
  debug:

service:
  extensions:
    - oidc
  pipelines:
    traces:
      receivers:
        - otlp/auth
      processors: []
      exporters:
        - debug
```

### OAuth2 认证示例（导出器/Agent 端）

```yaml
extensions:
  oauth2client:
    client_id: agent
    client_secret: some-secret
    token_url: http://localhost:8080/auth/realms/opentelemetry/protocol/openid-connect/token

receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

processors:

exporters:
  otlp_grpc/auth:
    endpoint: remote-collector:4317
    auth:
      authenticator: oauth2client

service:
  extensions:
    - oauth2client
  pipelines:
    traces:
      receivers:
        - otlp
      processors: []
      exporters:
        - otlp_grpc/auth
```

---

## TLS 与证书

### TLS 配置项说明

| 配置项 | 说明 |
|---|---|
| `ca_file` | 用于验证对端证书的 CA 证书路径 |
| `cert_file` | TLS 证书路径（服务端或客户端） |
| `key_file` | TLS 私钥路径 |
| `client_ca_file` | 用于验证客户端证书的 CA 证书路径（用于 mTLS） |
| `insecure` | 禁用 TLS 验证（仅用于开发环境，**生产环境禁止使用**） |
| `insecure_skip_verify` | 跳过服务器证书验证（不推荐） |
| `min_version` | 最低 TLS 版本（如 `1.2` 或 `1.3`） |
| `max_version` | 最高 TLS 版本 |
| `reload_interval` | 证书自动重新加载的时间间隔 |

### 生成自签名证书（使用 cfssl）

`csr.json` 证书签名请求配置：

```json
{
  "hosts": ["localhost", "127.0.0.1"],
  "key": {
    "algo": "rsa",
    "size": 2048
  },
  "names": [
    {
      "O": "OpenTelemetry Example"
    }
  ]
}
```

生成 CA 和证书：

```sh
cfssl genkey -initca csr.json | cfssljson -bare ca
cfssl gencert -ca ca.pem -ca-key ca-key.pem csr.json | cfssljson -bare cert
```

### TLS — 接收器（服务端）配置

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        tls:
          cert_file: /path/to/cert.pem
          key_file: /path/to/cert-key.pem
      http:
        endpoint: 0.0.0.0:4318
        tls:
          cert_file: /path/to/cert.pem
          key_file: /path/to/cert-key.pem
```

### TLS — 导出器（客户端）配置

仅验证服务端证书：

```yaml
exporters:
  otlp_grpc:
    endpoint: otelcol2:4317
    tls:
      ca_file: /path/to/ca.pem
```

同时提供客户端证书：

```yaml
exporters:
  otlp_grpc:
    endpoint: otelcol2:4317
    tls:
      ca_file: /path/to/ca.pem
      cert_file: /path/to/cert.pem
      key_file: /path/to/cert-key.pem
```

### 双向 TLS（mTLS）配置

**接收器端（服务端）**：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        tls:
          cert_file: /path/to/server-cert.pem
          key_file: /path/to/server-key.pem
          client_ca_file: /path/to/ca.pem   # 验证客户端证书
```

**导出器端（客户端）**：

```yaml
exporters:
  otlp_grpc:
    endpoint: remote-collector:4317
    tls:
      ca_file: /path/to/ca.pem
      cert_file: /path/to/client-cert.pem
      key_file: /path/to/client-key.pem
```

---

## 使用 `--set` 覆盖配置

`--set` 标志在所有 `--config` 源解析完成后合并到最终配置中。使用 `::` 作为嵌套键的分隔符。

### 简单键值对

```shell
--set key=value
```

等效于：

```yaml
key: value
```

### 嵌套键（使用 `::` 分隔符）

```shell
--set outer::inner=value
```

等效于：

```yaml
outer:
  inner: value
```

### 多个值

```shell
--set a=b --set c=d
```

等效于：

```yaml
a: b
c: d
```

### 数组值

```shell
--set "key=[a, b, c]"
```

等效于：

```yaml
key:
  - a
  - b
  - c
```

### 限制

- 键名中不能包含 `.`（点号）
- 键名中不能包含 `=`（等号）
- 值部分的分隔符为 `::`，例如 `--set "name={a::b: c}"` 等价于 `--set name::a::b=c`

---

## 嵌入其他配置文件

配置文件可以使用 `${file:other.yaml}` 引用其他配置提供者，这些内容会在加载时合并到内存中。

主配置文件：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

exporters: ${file:exporters.yaml}

service:
  extensions: []
  pipelines:
    traces:
      receivers: [otlp]
      processors: []
      exporters: [otlp_grpc]
```

`exporters.yaml` 文件：

```yaml
otlp_grpc:
  endpoint: otelcol.observability.svc.cluster.local:443
```

合并后的结果：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

exporters:
  otlp_grpc:
    endpoint: otelcol.observability.svc.cluster.local:443

service:
  extensions: []
  pipelines:
    traces:
      receivers: [otlp]
      processors: []
      exporters: [otlp_grpc]
```

---

## 查看发行版中可用的组件

运行以下命令列出当前 Collector 发行版中可用的接收器、处理器、导出器和扩展，以及版本信息：

```bash
otelcol components
```

示例输出：

```yaml
buildinfo:
  command: otelcol
  description: OpenTelemetry Collector
  version: 0.143.0
receivers:
  - otlp
processors:
  - memory_limiter
exporters:
  - otlp_grpc
  - otlp_http
  - debug
extensions:
  - zpages
```

---

## 打印最终配置（实验性功能）

可以打印 Collector 解析后的最终配置（包括所有合并、环境变量替换等处理结果）：

```bash
otelcol print-config --config=file:examples/local/otel-config.yaml
```

### 可用选项

| 选项 | 说明 |
|---|---|
| `--mode=redacted`（默认） | 对敏感值进行脱敏处理 |
| `--mode=unredacted` | 显示所有原始值（包括敏感信息） |
| `--format=json` | 以 JSON 格式输出（不稳定，可能变更） |
| `--validate=false` | 即使配置无效也打印输出 |

```bash
# 显示未脱敏的完整配置
otelcol print-config --mode=unredacted --config=file:examples/local/otel-config.yaml

# 以 JSON 格式输出
otelcol print-config --format=json --config=file:examples/local/otel-config.yaml
```

> **注意**：此功能需要启用特性门控（feature gate）：
> ```
> --feature-gates=otelcol.printInitialConfig
> ```
