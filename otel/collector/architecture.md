# Collector 架构

> 原文: https://opentelemetry.io/docs/collector/architecture/

OpenTelemetry Collector 是一个可执行程序，负责接收、处理并将遥测数据导出到可观测性后端。它支持开源协议，并具有高度可扩展性。

---

## 流水线（Pipelines）

数据通过**流水线（Pipeline）**流动。每条流水线由信号类型（traces、metrics 或 logs）定义，由三个阶段组成：

| 阶段 | 说明 |
|------|------|
| **Receivers（接收器）** | 通过网络监听器或抓取器收集数据 |
| **Processors（处理器）** | 可选地按顺序转换、过滤或丢弃数据 |
| **Exporters（导出器）** | 将数据转发到外部目标 |

数据流向：多个 Receiver 扇入到第一个 Processor；最后一个 Processor 通过 `fanoutconsumer` 扇出到所有 Exporter，并向每个 Exporter 发送数据副本。

### 最小配置示例

```yaml
service:
  pipelines:
    traces:
      receivers: [otlp, zipkin]
      processors: [memory_limiter]
      exporters: [otlp, zipkin]
```

---

## Receivers（接收器）

Receiver 在网络端口上监听，或主动抓取数据。

**关键特性：**

- 同一个 Receiver 可以同时为**多条流水线**提供数据。
- 在运行时，一个 Receiver 只会创建**一个实例**，该实例以**同步扇出**的方式将数据分发给每条流水线的第一个 Processor。

**重要注意事项：**

> 如果某条流水线中的 Processor 发生阻塞，将会**阻塞所有共享该 Receiver 的其他流水线**。这是一个关键的运维问题，在设计流水线时需要特别关注。

---

## Processors（处理器）

Processor 在流水线内**顺序执行**。

**关键特性：**

- 当同一个 Processor 名称出现在多条流水线中时，每条流水线都会获得该 Processor **独立的实例**。
- Processor 的状态**不会跨流水线共享**，每条流水线始终拥有自己独立的 Processor 实例。

---

## Exporters（导出器）

Exporter 将数据转发到后端系统。

**关键特性：**

- 可以使用**复合键（composite keys）**（如 `otlp/1`、`otlp/2`）创建同类型的多个 Exporter 实例，使其指向不同的端点。
- 多条流水线可以**共享同一个 Exporter 实例**。

### 多 Exporter 配置示例

```yaml
exporters:
  otlp/1:
    endpoint: "backend1.example.com:4317"
  otlp/2:
    endpoint: "backend2.example.com:4317"

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter]
      exporters: [otlp/1, otlp/2]
```

---

## 多流水线配置

通过复合键 `type[/name]` 可以定义同一信号类型的多条流水线。例如：

```yaml
service:
  pipelines:
    traces/frontend:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp/1]
    traces/backend:
      receivers: [zipkin]
      processors: [memory_limiter]
      exporters: [otlp/2]
    metrics:
      receivers: [prometheus]
      processors: []
      exporters: [prometheusremotewrite]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [loki]
```

---

## 部署模式（Deployment Modes）

OpenTelemetry Collector 支持两种主要的部署模式：

### Agent 模式（代理模式）

Collector 作为**守护进程（daemon）**运行在应用进程旁边，在 Kubernetes 中以 **sidecar** 或 **DaemonSet** 的形式部署。

**工作方式：**
- 应用程序将 span/metrics 推送到本地 Agent。
- Agent 将数据转发到上游（可以是 Gateway 或直接到后端）。

**优势：**
- 将导出逻辑、聚合和配置从应用程序库中剥离出来，降低应用程序复杂度。
- 应用程序只需与本地 Agent 通信，无需关心后端地址和认证信息。

```
[Application] --> [Local Collector Agent] --> [Backend / Gateway]
```

### Gateway 模式（网关模式）

一个**集中式 Collector 服务**，从多个 Agent 或应用库接收数据，并将其路由到一个或多个后端（如 Jaeger、Prometheus 等）。

**工作方式：**
- Agent 模式下的 Collector 不直接与后端通信，而是将数据转发给 Gateway。
- Gateway 汇聚来自多个来源的数据，统一处理后扇出到多个后端。

**优势：**
- 集中管理认证、重试、批处理等逻辑。
- 减少与后端之间的连接数量。
- 提供全局视角的流量控制和策略管理。

```
[App 1] --> [Agent 1] --|
[App 2] --> [Agent 2] --|--> [Collector Gateway] --> [Jaeger]
[App 3] --> [Agent 3] --|                        --> [Prometheus]
                                                 --> [Other Backend]
```

---

## 架构总结

| 概念 | 关键点 |
|------|--------|
| Pipeline | 以信号类型（traces/metrics/logs）为单位，链式组合 Receiver → Processor → Exporter |
| Receiver | 单实例，同步扇出；一个 Receiver 阻塞会影响所有共享它的流水线 |
| Processor | 每条流水线拥有独立实例，状态不共享 |
| Exporter | 可多实例（通过复合键），可被多条流水线共享 |
| Agent 模式 | 本地部署，与应用进程共存，负责就近采集和转发 |
| Gateway 模式 | 集中部署，汇聚多路数据，统一路由到后端 |
