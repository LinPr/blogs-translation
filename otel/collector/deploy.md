# Collector 部署模式

> 原文: https://opentelemetry.io/docs/collector/deploy/

OpenTelemetry Collector 以单一二进制文件的形式发布，根据不同的使用场景提供多种部署模式。

## 概述

OpenTelemetry Collector 是一个与厂商无关的工具，用于接收、处理和导出遥测数据。它通过将采集整合到一个可扩展的服务中，消除了运行多个 Agent 的需求。

**核心目标：** 易用性、高性能、可观测性、可扩展性，以及"统一化"——可作为 Agent 或 Collector 部署，支持链路追踪（Traces）、指标（Metrics）和日志（Logs）。

**何时使用：** 对于开发环境或小型环境，直接导出到后端即可。对于生产环境，推荐使用 Collector，因为它可以让服务"快速卸载数据"，同时代为处理重试、批处理、加密和敏感数据过滤。

**稳定性：** Collector 的状态为"混合"——核心组件的成熟度各异。每个组件在其 README 中记录了自身的稳定性级别。

**发行版：** 存在多个发行版；最新版本在 GitHub 的 `opentelemetry-collector-releases` 仓库中跟踪。

---

主要部署模式包括：

- **[Agent](#agent-部署模式)** — 将信号发送到本地 Collector，再由其导出到后端
- **[Gateway](#gateway-部署模式)** — 通过单一 OTLP 端点路由信号，再转发到后端
- **其他** — 超出上述两种主要模式之外的附加模式

> 部署相关的安全注意事项，请参阅"Collector 托管最佳实践"章节。更多内容可参考 KubeCon NA 2021 演讲及配套 GitHub 仓库中的示例部署模式。

---

## Agent 部署模式

> 原文: https://opentelemetry.io/docs/collector/deploy/agent/

Agent 模式是指在每个应用程序旁边运行一个 Collector 实例——以 Sidecar 或 DaemonSet 的形式——应用程序通过 OTLP 发送遥测数据，Collector 再将其转发到一个或多个后端。

### 工作原理

每个 SDK 或下游 Collector 都指向本地的 Collector 实例。该 Collector 再将数据转发到一个或多个后端。数据流向为：

```
应用程序 → 本地 Collector → 后端
```

**信号来源：**
- 通过 OpenTelemetry SDK 发送 OTLP 的应用程序
- 使用 OTLP Exporter 的下游 Collector

SDK 通过环境变量指向本地 Collector，例如：

```
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector.example.com:4318
```

### 配置示例

Collector 在端口 4318（HTTP）上接收数据，并导出到后端（如 Jaeger 用于链路追踪、Prometheus Remote Write 用于指标、本地文件用于日志）。各 Pipeline 在 Collector 配置的 `service.pipelines` 下定义。

**指标 Pipeline 配置示例：**

```yaml
receivers:
  otlp:
    protocols:
      http:
        endpoint: 0.0.0.0:4318
exporters:
  prometheusremotewrite:
    endpoint: https://prw.example.com/v1/api/remote_write
service:
  pipelines:
    metrics/prod:
      receivers: [otlp]
      exporters: [prometheusremotewrite]
```

类似的 Pipeline 配置同样适用于：
- **链路追踪**：通过 OTLP 导出到 Jaeger
- **日志**：导出到支持轮转的本地文件

### 优缺点

| 类型 | 说明 |
|------|------|
| **优点** | 上手简单，"应用程序和 Collector 之间有清晰的一对一映射关系" |
| **缺点** | "对团队和基础设施资源的可扩展性有限"，"对复杂或不断演进的部署缺乏灵活性" |

**适用场景：** 最适合每个应用程序都有专属 Collector 实例的简单部署场景。

---

## Gateway 部署模式

> 原文: https://opentelemetry.io/docs/collector/deploy/gateway/

Gateway 模式将所有遥测数据通过集中式 OTLP 端点路由，再转发到后端。应用程序将数据发送到一个统一入口，由 Collector 负责分发。

### 工作原理

应用程序或下游 Collector 将遥测数据发送到一个中央 Gateway Collector（或 Collector 集群），再由其转发到各个后端。

### 两种主要架构

#### 1. 简单网关（标准负载均衡）

对于大多数场景，使用现成的负载均衡器（如 NGINX）将流量分散到多个 Collector 实例即可。

- gRPC 端口：`4317`
- HTTP 端口：`4318`

#### 2. 两层架构（需要特定路由时）

当遥测数据必须到达**特定** Collector 时（例如尾部采样需要一条链路的所有 Span 都命中同一个 Collector），需要使用两层架构：

- **第一层**：使用负载均衡 Exporter（Load-balancing Exporter），通过 `static`（硬编码主机名列表）或 `dns`（定期解析）解析器将流量智能路由到第二层 Collector
- **第二层**：执行实际处理（如尾部采样）的 Collector 实例

### 负载均衡 Exporter 关键配置字段

| 字段 | 说明 |
|------|------|
| `resolver` | `static`（静态主机名列表）或 `dns`（周期性解析） |
| `routing_key` | `traceID`（按链路 ID 路由，保证同一链路的所有 Span 到同一 Collector）或 `service`（"确保某服务的所有 Span 发送到同一下游 Collector"） |

### 监控指标

负载均衡 Exporter 暴露以下指标用于健康监控：

- `otelcol_loadbalancer_num_backends` — 当前后端数量
- `otelcol_loadbalancer_backend_latency` — 各后端延迟

### 优缺点

| 优点 | 缺点 |
|------|------|
| 集中化凭证和策略管理 | 增加运维复杂度 |
| 统一的过滤和采样 | 额外延迟（级联跳数） |
| 易于统一治理 | 更高的资源成本 |

### 单写者原则（Single-Writer Principle）

**重要约束：** 每个指标流必须有且仅有一个写入方。多个 Collector 写入同一指标流会导致数据质量问题——数据缺口、跳变，或 Prometheus 报错：

```
Error on ingesting out-of-order samples
```

**缓解方案：** 使用以下处理器确保全局唯一的资源标识：
- **Kubernetes 属性处理器（Kubernetes Attributes Processor）**
- **资源探测处理器（Resource Detector Processor）**

---

## 附加资源

- [KubeCon NA 2021 演讲：OpenTelemetry Collector 部署模式](https://www.youtube.com/watch?v=WhRkS5YMNOE)（英文）
- [配套 GitHub 仓库：部署模式示例](https://github.com/open-telemetry/opentelemetry-demo)
- [Collector 托管最佳实践（安全注意事项）](https://opentelemetry.io/docs/collector/best-practices/security/)
- [Collector 配置文档](https://opentelemetry.io/docs/collector/configuration/)
- [Collector 扩缩容文档](https://opentelemetry.io/docs/collector/scaling/)
