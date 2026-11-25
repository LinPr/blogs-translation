# OTel SDK 通用配置

> 原文: https://opentelemetry.io/docs/languages/sdk-configuration/

本文档涵盖 OpenTelemetry SDK 的三大配置模块：通用 SDK 环境变量配置、OTLP 导出器配置，以及声明式配置（YAML 文件方式）。

---

## 目录

1. [通用 SDK 配置（环境变量）](#通用-sdk-配置环境变量)
2. [OTLP 导出器配置](#otlp-导出器配置)
3. [声明式配置](#声明式配置)

---

## 通用 SDK 配置（环境变量）

> 原文子页: https://opentelemetry.io/docs/languages/sdk-configuration/general/

各语言 SDK 对环境变量的支持程度不同，请参阅 [环境变量合规性矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md#environment-variables) 了解各 SDK 的具体支持情况。

---

### `OTEL_SERVICE_NAME`

设置资源属性 `service.name`，用于标识服务名称。

- **默认值：** `unknown_service`
- **优先级：** 若 `OTEL_RESOURCE_ATTRIBUTES` 中也设置了 `service.name`，则 `OTEL_SERVICE_NAME` 的值优先生效。

```sh
export OTEL_SERVICE_NAME="your-service-name"
```

---

### `OTEL_RESOURCE_ATTRIBUTES`

以键值对形式设置任意资源属性，多个属性用逗号分隔。

- **默认值：** 空

```sh
export OTEL_RESOURCE_ATTRIBUTES="key1=value1,key2=value2"
```

---

### `OTEL_TRACES_SAMPLER`

选择链路追踪的采样策略。

- **默认值：** `parentbased_always_on`

| 值 | 对应采样器 |
|---|---|
| `always_on` | AlwaysOnSampler（始终采样） |
| `always_off` | AlwaysOffSampler（从不采样） |
| `traceidratio` | TraceIdRatioBased（基于 Trace ID 的比例采样） |
| `parentbased_always_on` | ParentBased(root=AlwaysOnSampler) |
| `parentbased_always_off` | ParentBased(root=AlwaysOffSampler) |
| `parentbased_traceidratio` | ParentBased(root=TraceIdRatioBased) |
| `parentbased_jaeger_remote` | ParentBased(root=JaegerRemoteSampler) |
| `jaeger_remote` | JaegerRemoteSampler |
| `xray` | AWS X-Ray 集中式采样（第三方） |

---

### `OTEL_TRACES_SAMPLER_ARG`

向 `OTEL_TRACES_SAMPLER` 所选择的采样器传递参数。

- **默认值：** 空
- **注意：** 若未设置 `OTEL_TRACES_SAMPLER`，则此变量被忽略；传入无效值时将记录错误日志。

各采样器的参数格式：

| 采样器 | 参数格式 | 说明 |
|---|---|---|
| `traceidratio` / `parentbased_traceidratio` | `[0..1]` 之间的浮点数 | 采样概率，默认为 `1.0` |
| `jaeger_remote` / `parentbased_jaeger_remote` | 逗号分隔的 `endpoint`、`pollingIntervalMs`、`initialSamplingRate` | Jaeger 远程采样配置 |

```sh
export OTEL_TRACES_SAMPLER="traceidratio"
export OTEL_TRACES_SAMPLER_ARG="0.5"
```

---

### `OTEL_PROPAGATORS`

以逗号分隔的列表指定上下文传播器。

- **默认值：** `tracecontext,baggage`

| 值 | 格式/协议 |
|---|---|
| `tracecontext` | W3C Trace Context |
| `baggage` | W3C Baggage |
| `b3` | B3 单头格式 |
| `b3multi` | B3 多头格式 |
| `jaeger` | Jaeger 格式 |
| `xray` | AWS X-Ray（第三方） |
| `ottrace` | OT Trace（第三方） |
| `none` | 不配置任何传播器 |

---

### `OTEL_TRACES_EXPORTER`

选择链路追踪数据的导出器（部分实现支持逗号分隔的多个值）。

- **默认值：** `otlp`
- **可选值：** `otlp`、`jaeger`、`zipkin`、`console`、`none`

---

### `OTEL_METRICS_EXPORTER`

选择指标数据的导出器。

- **默认值：** `otlp`
- **可选值：** `otlp`、`prometheus`、`console`、`none`

---

### `OTEL_LOGS_EXPORTER`

选择日志数据的导出器。

- **默认值：** `otlp`
- **可选值：** `otlp`、`console`、`none`

---

## OTLP 导出器配置

> 原文子页: https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/

各语言 SDK 对以下环境变量的支持程度不同，请参阅 [合规性矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md#environment-variables) 确认。

---

### 端点（Endpoint）配置

#### 全局端点

`OTEL_EXPORTER_OTLP_ENDPOINT` 设置所有信号（traces、metrics、logs）的基础 URL。

- gRPC 默认值：`localhost:4317`
- HTTP 默认值：`localhost:4318`

**重要说明：**

- 使用 HTTP 协议时，SDK 会自动在基础 URL 后追加信号路径，例如 `/v1/traces`；
- 使用 gRPC 协议时，**不要**手动追加信号路径。

#### 按信号配置端点

| 环境变量 | 说明 |
|---|---|
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | 仅用于链路追踪的端点 |
| `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` | 仅用于指标的端点 |
| `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` | 仅用于日志的端点 |
| `OTEL_EXPORTER_OTLP_PROFILES_ENDPOINT` | 仅用于性能分析的端点 |

---

### 请求头（Headers）配置

请求头以逗号分隔的 `key=value` 格式传入，例如：

```
api-key=key,other-config-value=value
```

| 环境变量 | 说明 |
|---|---|
| `OTEL_EXPORTER_OTLP_HEADERS` | 所有信号的全局请求头 |
| `OTEL_EXPORTER_OTLP_TRACES_HEADERS` | 仅用于链路追踪的请求头 |
| `OTEL_EXPORTER_OTLP_METRICS_HEADERS` | 仅用于指标的请求头 |
| `OTEL_EXPORTER_OTLP_LOGS_HEADERS` | 仅用于日志的请求头 |
| `OTEL_EXPORTER_OTLP_PROFILES_HEADERS` | 仅用于性能分析的请求头 |

---

### 超时（Timeout）配置

所有超时值以 **毫秒** 为单位。

- **默认值：** `10000`（即 10 秒）

| 环境变量 | 说明 |
|---|---|
| `OTEL_EXPORTER_OTLP_TIMEOUT` | 所有信号的全局超时 |
| `OTEL_EXPORTER_OTLP_TRACES_TIMEOUT` | 仅用于链路追踪的超时 |
| `OTEL_EXPORTER_OTLP_METRICS_TIMEOUT` | 仅用于指标的超时 |
| `OTEL_EXPORTER_OTLP_LOGS_TIMEOUT` | 仅用于日志的超时 |
| `OTEL_EXPORTER_OTLP_PROFILES_TIMEOUT` | 仅用于性能分析的超时 |

---

### 传输协议（Protocol）配置

`OTEL_EXPORTER_OTLP_PROTOCOL` 为所有信号选择传输协议，同样支持按信号单独配置。

- **默认值：** 取决于具体 SDK，通常为 `http/protobuf` 或 `grpc`

| 值 | 说明 |
|---|---|
| `grpc` | 使用 gRPC 传输 OTLP 数据 |
| `http/protobuf` | 使用 HTTP + Protobuf 编码传输 OTLP 数据 |
| `http/json` | 使用 HTTP + JSON 编码传输 OTLP 数据 |

按信号配置的协议变量：

| 环境变量 | 说明 |
|---|---|
| `OTEL_EXPORTER_OTLP_PROTOCOL` | 所有信号的全局协议 |
| `OTEL_EXPORTER_OTLP_TRACES_PROTOCOL` | 仅用于链路追踪的协议 |
| `OTEL_EXPORTER_OTLP_METRICS_PROTOCOL` | 仅用于指标的协议 |
| `OTEL_EXPORTER_OTLP_LOGS_PROTOCOL` | 仅用于日志的协议 |
| `OTEL_EXPORTER_OTLP_PROFILES_PROTOCOL` | 仅用于性能分析的协议 |

---

## 声明式配置

> 原文子页: https://opentelemetry.io/docs/languages/sdk-configuration/declarative-configuration/

声明式配置使用 YAML 文件替代环境变量进行 SDK 配置，适合以下场景：

- 需要设置大量配置选项时；
- 需要配置环境变量所不支持的选项时。

**Schema 状态：** Schema 本身已稳定，实验性部分带有 `/development` 后缀。SDK 层面的整体支持仍处于实验阶段。目前 Java 是主要支持的语言，其他语言请参阅合规性矩阵。

---

### 快速入门

通过以下环境变量指定配置文件路径：

```
OTEL_CONFIG_FILE=/path/to/otel-config.yaml
```

一个基础配置文件示例，通过 OTLP HTTP 协议将 traces、metrics、logs 数据发送至默认的 `localhost:4318`，端点可通过 `OTEL_EXPORTER_OTLP_ENDPOINT` 环境变量覆盖：

```yaml
file_format: "1.1"
resource:
  attributes:
    service.name: my-service

propagator:
  composite:
    - tracecontext
    - baggage

tracer_provider:
  sampler:
    parent_based:
      root:
        always_on: {}
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT:-http://localhost:4318}

meter_provider:
  readers:
    - periodic:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT:-http://localhost:4318}

logger_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT:-http://localhost:4318}
```

---

### 环境变量行为

**关键区别：** 使用声明式配置时，**所有环境变量默认被忽略**，除非在配置文件中显式引用。

引入环境变量需使用以下替换语法：

- `${MY_VAR}` — 读取环境变量 `MY_VAR` 的值
- `${MY_VAR:-default}` — 读取 `MY_VAR`，若未设置则使用 `default` 作为默认值

这是与标准环境变量驱动 SDK 行为的重大差异，需特别注意。

---

### 主要配置区域

#### Resource（资源）

支持通过探测器自动获取属性，或直接在配置文件中内联设置，也可从环境变量读取属性列表。

```yaml
resource:
  # 通过探测器自动发现
  detectors:
    - service
    - host
    - process
    - container
  # 直接内联设置
  attributes:
    service.name: my-service
    deployment.environment: production
  # 从环境变量读取属性列表
  attributes_list: ${OTEL_RESOURCE_ATTRIBUTES}
```

#### Propagator（传播器）

使用复合传播器组合多种传播格式：

```yaml
propagator:
  composite:
    - tracecontext
    - baggage
```

#### Tracer Provider（链路追踪提供者）

配置采样器和批量处理器：

```yaml
tracer_provider:
  sampler:
    parent_based:
      root:
        always_on: 
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318
```

#### Meter Provider（指标提供者）

配置周期性读取器和导出器：

```yaml
meter_provider:
  readers:
    - periodic:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318
```

#### Logger Provider（日志提供者）

配置批量处理器和导出器：

```yaml
logger_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318
```

---

### 导出器（Exporters）

#### OTLP HTTP

使用 `otlp_http`，可为各信号分别配置端点：

```yaml
tracer_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318/v1/traces

meter_provider:
  readers:
    - periodic:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318/v1/metrics

logger_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: http://localhost:4318/v1/logs
```

#### OTLP gRPC

使用 `otlp_grpc`，默认端口为 `4317`：

```yaml
tracer_provider:
  processors:
    - batch:
        exporter:
          otlp_grpc:
            endpoint: http://localhost:4317
```

---

### 从环境变量迁移

OpenTelemetry 官方提供了一个 [迁移配置文件](https://github.com/open-telemetry/opentelemetry-configuration/blob/main/examples/otel-sdk-migration-config.yaml) 作为过渡桥梁，适合当前依赖环境变量配置的项目平滑迁移到声明式配置。

---

## 参考链接

- [环境变量合规性矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md#environment-variables) — 各语言 SDK 对环境变量的支持情况
- [OpenTelemetry 声明式配置 Schema](https://github.com/open-telemetry/opentelemetry-configuration) — YAML 配置文件的完整 Schema 定义
- [迁移配置示例](https://github.com/open-telemetry/opentelemetry-configuration/blob/main/examples/otel-sdk-migration-config.yaml) — 从环境变量迁移到声明式配置的参考文件
