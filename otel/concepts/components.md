# OTel 核心组件

> 原文: https://opentelemetry.io/docs/concepts/components/

OpenTelemetry 由多个核心组件构成，这些组件共同替代了各厂商私有的可观测性工具链，提供统一的遥测数据生成与导出标准。

---

## 目录

- [规范（Specification）](#规范specification)
- [采集器（Collector）](#采集器collector)
- [语言 SDK（Language SDKs）](#语言-sdklanguage-sdks)
  - [仪表化库（Instrumentation Libraries）](#仪表化库instrumentation-libraries)
  - [导出器（Exporters）](#导出器exporters)
  - [零代码仪表化（Zero-Code Instrumentation）](#零代码仪表化zero-code-instrumentation)
  - [资源探测器（Resource Detectors）](#资源探测器resource-detectors)
  - [跨服务传播器（Cross-Service Propagators）](#跨服务传播器cross-service-propagators)
  - [采样器（Samplers）](#采样器samplers)
- [Kubernetes Operator](#kubernetes-operator)
- [FaaS 资产（FaaS Assets）](#faas-资产faas-assets)

---

## 规范（Specification）

OpenTelemetry 规范定义了跨语言的需求，涵盖三个主要领域：

| 领域 | 说明 |
|------|------|
| **API** | 定义用于追踪（Tracing）、指标（Metrics）和日志（Logging）的数据类型与操作接口 |
| **SDK** | 定义语言特定的实现要求、配置规范以及导出概念 |
| **数据（Data）** | 定义 OpenTelemetry 协议（OTLP）以及厂商无关的语义约定（Semantic Conventions） |

### 规范版本与合规性

- 当前版本：**OpenTelemetry Specification 1.59.0**
- 合规性定义严格：若实现未满足任何 "MUST"、"MUST NOT" 或 "REQUIRED" 要求，则视为不合规
- 官方项目缩写为 **"OTel"**，而非单独的 "OT"
- 子项目命名遵循 "OpenTelemetry {语言/运行时}" 的格式，例如 "OpenTelemetry Python"

### 规范结构

**API 规范**涵盖以下内容：
- Context（上下文）：包含传播器（Propagators）和环境变量 Carrier
- Baggage（行李数据）
- Tracing（追踪）
- Metrics（指标）
- Logs（日志）

**SDK 规范**涵盖以下内容：
- Tracing（追踪）
- Metrics（指标）
- Logs（日志）
- Resource（资源）
- Configuration（配置）

**数据规范**涵盖以下内容：
- 语义约定（Semantic Conventions）
- OTLP 协议（含指标、日志和 Profile 的数据模型）
- 兼容层：OpenCensus、OpenTracing、Prometheus/OpenMetrics、非 OTLP 日志格式中的 Trace Context

### 规范原则与指导

规范还包含原则/指导章节，涵盖：
- 版本控制
- 库布局
- 错误处理
- 自观测性（Self-Observability）
- 性能

> 源代码仓库：`github.com/open-telemetry/opentelemetry-specification`

---

## 采集器（Collector）

OpenTelemetry Collector 是一个**厂商无关的代理**，能够接收、处理和导出遥测数据（追踪、指标、日志）。它消除了为每个后端单独运行代理的需求，支持 Jaeger、Prometheus、Fluent Bit 等多种格式。

### 核心目标

| 目标 | 说明 |
|------|------|
| 可用性 | 易于部署和使用 |
| 性能 | 高效处理大规模遥测数据 |
| 可观测性 | 自身具备可观测性能力 |
| 可扩展性 | 支持插件式扩展 |
| 统一性 | 统一多种遥测格式的处理 |

### 何时使用 Collector

- **开发/小规模场景**：直接向后端导出数据即可，无需 Collector
- **生产环境**：强烈推荐使用 Collector，原因如下：
  - 服务可以快速卸载数据（offload data quickly）
  - Collector 负责处理重试、批处理、加密和敏感数据过滤
  - 解耦应用与后端，便于切换后端

### 架构

Collector 的核心数据流如下：

```
Receivers  →  Processors  →  Exporters
                ↕
           Connectors
                ↕
           Extensions
```

| 组件 | 功能 |
|------|------|
| **Receivers（接收器）** | 负责数据摄入，支持 OTLP、Jaeger、Prometheus 等多种格式 |
| **Processors（处理器）** | 对数据进行转换、过滤、批处理等操作 |
| **Exporters（导出器）** | 将数据发送到一个或多个后端 |
| **Connectors（连接器）** | 连接两条 Pipeline，既是导出器又是接收器 |
| **Extensions（扩展）** | 提供附加功能，不直接处理遥测数据 |

### 部署模式

- **Agent 模式（Sidecar）**：每个主机或 Pod 旁运行一个 Collector 实例
- **Gateway 模式（集中式）**：运行中央化的 Collector 集群，接收多个服务的数据

### 配置示例

仪表化库中默认的 OTLP 导出器指向本地 Collector 端点，因此启动 Collector 即可自动开始接收遥测数据：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  memory_limiter:
    check_interval: 1s
    limit_percentage: 75
    spike_limit_percentage: 15
  batch:

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [debug]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [debug]
```

### 稳定性

各组件具有各自的成熟度级别，详见每个组件的 README。关键 Bug 修复和安全修复按支持策略保证提供。

---

## 语言 SDK（Language SDKs）

语言 SDK 是 OpenTelemetry API 的语言特定实现，允许开发者以其所选语言生成和导出遥测数据。每个 SDK 包含以下子组件：

| 子组件 | 功能简述 |
|--------|----------|
| 仪表化库 | 自动从流行框架生成遥测数据 |
| 导出器 | 将数据发送到各类后端 |
| 零代码仪表化 | 无需修改源代码即可添加 OTel 能力 |
| 资源探测器 | 捕获生成遥测数据的实体属性 |
| 跨服务传播器 | 跨进程/网络边界序列化/反序列化 Span 上下文 |
| 采样器 | 通过头部采样控制追踪数据量 |

---

### 仪表化库（Instrumentation Libraries）

仪表化库为流行框架和库自动生成遥测数据。OpenTelemetry 项目的目标是让所有流行库**默认具备可观测性（observable by default）**。

#### 工作原理

仪表化库通过原生集成或包装方式，在不修改用户代码的情况下为库添加 OTel 能力。例如，HTTP 库的仪表化库可以自动捕获每次请求的追踪数据。

#### 核心设计原则

**库应仅依赖 OTel API，而非 SDK**

> "Unless your application imports the OpenTelemetry SDK, your instrumentation does nothing."

这意味着 API 在没有配置 SDK 的情况下是零成本的空操作（no-op）。

#### 仪表化内容

重点仪表化以下内容：
- 发起网络调用的公共方法
- 执行重要本地 I/O 的方法
- 请求/消息处理器

序列化或次要活动应建模为 **Span Events**，而非独立的 Span。

#### 语义约定（Semantic Conventions）

语义约定定义了 Span 应携带的数据，适用于：
- Web 框架
- 数据库
- 消息客户端
- 等

库应设置 `schema_url` 属性，记录其目标的约定版本，并注意 Span 命名和基数（Cardinality）。

#### 何时跳过仪表化

若满足以下条件，可跳过仪表化：
- 库是对已有文档 API 的轻薄代理
- OTel 已覆盖底层网络调用
- 没有适用的语义约定来丰富遥测数据

#### 上下文传播

- **入站（Inbound）**：使用 `Propagator` API 从传入请求中提取上下文，然后在启动 Span 前将其设为父级
- **出站（Outbound）**：创建 Span，然后将上下文注入到传出消息或传输层
- **进程内（In-process）**：保持 Span 处于活跃状态，以便日志和嵌套自动仪表化正确关联

#### 性能注意事项

- 在计算高成本属性前检查 `span.isRecording()`
- "Sampled-out spans are affordable"，但在热路径上不必要的内存分配仍会累积

#### 测试

单元测试可使用模拟 `SpanExporter` 来捕获和验证导出的 Span，无需完整后端。

---

### 导出器（Exporters）

导出器是将遥测数据发送到目标后端的组件。

#### 推荐做法

生产环境中推荐先将数据路由到 OpenTelemetry Collector，再到达后端，这被认为是最佳实践。

#### 支持的后端

| 后端 | 类型 |
|------|------|
| Jaeger | 分布式追踪 |
| Zipkin | 分布式追踪 |
| Prometheus | 指标 |
| 各厂商特定后端 | 多类型 |

#### OTLP 导出器（推荐）

OTLP 导出器是**首选方案**，原因如下：
- 基于 OTel 数据模型构建，**不会丢失任何信息**（"without any loss of information"）
- 协议获得广泛的生态支持

> "Many tools that operate on telemetry data support OTLP (such as Prometheus, Jaeger, and most vendors)."

#### 查找导出器

OTel 生态注册表维护了每种支持语言的导出器列表，可在 [opentelemetry.io/registry](https://opentelemetry.io/ecosystem/registry/) 查询。

---

### 零代码仪表化（Zero-Code Instrumentation）

零代码仪表化允许运维团队在**不修改源代码**的情况下为应用添加可观测性能力。

#### 工作原理

根据语言不同，通过以下技术实现：
- **字节码操作（Bytecode Manipulation）**：Java 等 JVM 语言
- **猴子补丁（Monkey Patching）**：Python 等动态语言
- **eBPF**：内核级别的无侵入式仪表化

#### 覆盖范围

零代码仪表化覆盖**库级别**的活动：
- HTTP 请求/响应
- 数据库调用
- 消息队列交互

> **注意**：应用自身的业务逻辑**不在覆盖范围内**，如需仪表化业务逻辑，需使用代码级仪表化。

#### 配置方式

主要通过**环境变量**（以及语言特定机制，如 Java 系统属性）进行配置。

最低配置要求：设置服务名称（service name），以便在可观测性后端中识别服务。

其他配置选项包括：

| 配置类别 | 说明 |
|----------|------|
| 数据源配置 | 配置追踪、指标、日志的数据源 |
| 导出器设置 | 配置数据导出目标 |
| 传播器配置 | 配置上下文传播方式 |
| 资源配置 | 配置资源属性 |
| 仪表化库选择 | 配置加载哪些仪表化库 |

#### 支持的语言

| 语言 | 支持状态 |
|------|----------|
| .NET | 支持 |
| Go | 支持 |
| Java | 支持 |
| JavaScript | 支持 |
| PHP | 支持 |
| Python | 支持 |

---

### 资源探测器（Resource Detectors）

资源探测器用于识别生成遥测数据的**实体（Entity）**，捕获其环境属性。

#### 探测来源

资源属性可通过以下方式获取：
- **环境变量**：通过 `OTEL_RESOURCE_ATTRIBUTES` 环境变量配置
- **运行时探测**：自动从运行环境中检测

#### 可捕获的属性示例

| 属性类别 | 示例属性 |
|----------|----------|
| 主机信息 | 主机名、IP 地址 |
| 操作系统 | OS 类型、版本 |
| 服务信息 | 服务名称、版本、实例 ID |
| 进程信息 | 进程 ID、运行时版本 |
| 容器信息 | 容器 ID、镜像名称 |
| Kubernetes | Pod 名称、命名空间、节点名称 |
| 云平台 | 云提供商、区域、可用区 |

#### 环境变量配置示例

```bash
OTEL_RESOURCE_ATTRIBUTES="service.name=my-service,service.version=1.0.0,deployment.environment=production"
```

---

### 跨服务传播器（Cross-Service Propagators）

跨服务传播器负责在进程和网络边界之间**序列化/反序列化** Span 上下文和 Baggage，从而构建完整的分布式追踪链路。

#### 核心功能

- **注入（Inject）**：将 Span 上下文编码到传出请求的 Header 中
- **提取（Extract）**：从传入请求的 Header 中解码 Span 上下文

#### 传播格式

OTel 支持多种传播格式：

| 格式 | 说明 |
|------|------|
| **W3C TraceContext** | 标准 HTTP Header（`traceparent`, `tracestate`），推荐使用 |
| **W3C Baggage** | 键值对形式传递业务数据 |
| **B3（Single/Multi）** | Zipkin 使用的格式 |
| **Jaeger** | Jaeger 使用的传播格式 |

#### 配置示例

```bash
# 通过环境变量配置传播器
OTEL_PROPAGATORS="tracecontext,baggage"
```

#### Baggage 说明

Baggage 允许在整个追踪链路中传递任意键值对数据，可用于关联业务信息，但需注意：
- Baggage 在整个链路中可见，应避免包含敏感信息
- Baggage 会增加请求头大小，不宜传递大量数据

---

### 采样器（Samplers）

采样器通过**头部采样（Head Sampling）**策略控制生成的追踪数据量，每个语言 SDK 内置了多种采样选项。

#### 采样策略对比

| 策略 | 决策时机 | 优点 | 缺点 |
|------|----------|------|------|
| **头部采样（Head Sampling）** | 追踪开始时（早期决策） | 开销低，决策快 | 无法基于完整追踪数据决策 |
| **尾部采样（Tail Sampling）** | 收集完所有/大部分 Span 后 | 可基于错误、延迟等条件决策 | 需要在内存中保留完整追踪，开销较高 |

#### 头部采样详解

最常见的形式是**一致性概率采样（Consistent Probability Sampling）**，也称为确定性采样（Deterministic Sampling）：
- 使用 Trace ID 和目标百分比
- 确保以一致的比率完整捕获追踪（保证同一追踪的所有 Span 要么全部采样，要么全部丢弃）

#### SDK 内置采样器

各语言 SDK 提供了以下内置采样器（以常见实现为例）：

```
AlwaysOnSampler     - 始终采样（100%）
AlwaysOffSampler    - 从不采样（0%）
TraceIdRatioBased   - 基于 Trace ID 的比率采样
ParentBased         - 基于父 Span 的采样决策
```

#### Collector 中的采样处理器

OpenTelemetry Collector 提供两种采样处理器：

| 处理器 | 类型 | 说明 |
|--------|------|------|
| `probabilistic_sampler` | 头部采样 | 基于概率的采样处理器 |
| `tail_sampling` | 尾部采样 | 支持基于错误、延迟、属性值等条件的采样 |

#### 语言 SDK 采样支持

以下语言的 SDK 支持采样配置：
- .NET
- Erlang/Elixir
- Go
- JavaScript
- Ruby
- Java
- Python

#### 采样配置示例（环境变量）

```bash
# 设置采样率为 10%
OTEL_TRACES_SAMPLER="traceidratio"
OTEL_TRACES_SAMPLER_ARG="0.1"

# 基于父 Span 决策，根节点使用 10% 采样率
OTEL_TRACES_SAMPLER="parentbased_traceidratio"
OTEL_TRACES_SAMPLER_ARG="0.1"
```

---

## Kubernetes Operator

OpenTelemetry Operator 是一个 **Kubernetes Operator 实现**，管理以下两个主要关切点：

1. **OpenTelemetry Collector** 的部署和生命周期管理
2. 通过 OpenTelemetry 仪表化库对工作负载进行**自动仪表化注入**

### 安装

**前置条件**：集群中必须已安装 `cert-manager`。

```bash
kubectl apply -f https://github.com/open-telemetry/opentelemetry-operator/releases/latest/download/opentelemetry-operator.yaml
```

### Collector 配置

Operator 运行后，通过创建 `OpenTelemetryCollector` 自定义资源（CRD）来配置 Collector：

- API 版本：`opentelemetry.io/v1beta1`

最小配置示例：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector
spec:
  config:
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
          http:
            endpoint: 0.0.0.0:4318
    processors:
      memory_limiter:
        check_interval: 1s
        limit_percentage: 75
        spike_limit_percentage: 15
    exporters:
      # 对于 v0.86.0 之前的版本，使用 'logging' 替代 'debug'
      debug:
        verbosity: detailed
    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [memory_limiter]
          exporters: [debug]
```

### 镜像说明

| 部署方式 | 默认镜像 |
|----------|----------|
| 直接部署 | `opentelemetry-collector` |
| Helm 部署 | `opentelemetry-collector-k8s` |

若需要默认镜像中不包含的组件，可以构建自定义 Collector 镜像。

### 功能特性

| 功能 | 说明 |
|------|------|
| **Auto-instrumentation** | 自动向工作负载注入仪表化代码 |
| **Horizontal Pod Autoscaling** | 支持 Collector 实例的水平自动扩缩容 |
| **Target Allocator** | 在多个 Collector 实例间分配 Prometheus 抓取目标 |
| **故障排查** | 提供常见问题的排查指导 |

### 自动仪表化注入

Operator 可以通过注解（Annotation）的方式，自动向 Pod 注入仪表化库：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  template:
    metadata:
      annotations:
        instrumentation.opentelemetry.io/inject-java: "true"
        # 其他语言：inject-python, inject-nodejs, inject-dotnet, inject-go
```

---

## FaaS 资产（FaaS Assets）

OpenTelemetry 为无服务器（Serverless）环境提供了预构建的 FaaS（Function as a Service）资产，专门针对云函数监控场景。

### Lambda 层（Lambda Layers）

针对 AWS Lambda 等无服务器函数，OTel 提供以下资产：

| 资产类型 | 说明 |
|----------|------|
| **自动仪表化 Lambda 层** | 预构建的 Lambda 层，无需修改代码即可自动仪表化函数 |
| **独立 Collector Lambda 层** | 独立运行的 Collector 层，支持手动或自动仪表化方式 |

### 支持的云平台

FaaS 资产支持跨云厂商的函数监控，包括主要的云提供商。

### 部署模式

**自动仪表化模式**：
```
Lambda Function
    └── OTel Auto-Instrumentation Layer
            └── 自动捕获追踪数据并导出
```

**手动仪表化 + Collector 模式**：
```
Lambda Function
    ├── 手动 OTel SDK 代码
    └── OTel Collector Lambda Layer
            └── 接收、处理并导出数据到后端
```

---

## 组件关系总览

以下表格展示了 OTel 各核心组件的关系和职责：

| 组件 | 角色 | 主要功能 |
|------|------|----------|
| 规范 | 标准定义 | 定义 API、SDK、数据格式的跨语言标准 |
| Collector | 数据管道 | 接收、处理、路由遥测数据 |
| 语言 SDK | 数据生成 | 在应用中生成符合规范的遥测数据 |
| 仪表化库 | 自动集成 | 为流行框架自动添加遥测数据生成 |
| 导出器 | 数据输出 | 将数据发送到 Collector 或直接发送到后端 |
| 零代码仪表化 | 无侵入集成 | 无需修改代码即可添加仪表化能力 |
| 资源探测器 | 环境感知 | 自动捕获运行环境的上下文属性 |
| 跨服务传播器 | 链路关联 | 跨服务边界传递追踪上下文 |
| 采样器 | 流量控制 | 控制追踪数据的采集比例 |
| Kubernetes Operator | K8s 集成 | 在 Kubernetes 中管理 Collector 和自动仪表化 |
| FaaS 资产 | Serverless 集成 | 为无服务器函数提供仪表化能力 |

---

## 数据流示意

```
应用程序
  │
  ├── 语言 SDK（API + 仪表化库 + 零代码仪表化）
  │     │
  │     ├── 资源探测器（附加环境属性）
  │     ├── 采样器（决定是否采样）
  │     └── 跨服务传播器（传递上下文）
  │
  └── 导出器（OTLP）
        │
        └── OpenTelemetry Collector
              ├── Receivers（接收）
              ├── Processors（处理：批处理、过滤、转换）
              └── Exporters（导出到后端）
                    ├── Jaeger
                    ├── Prometheus
                    ├── Zipkin
                    └── 各厂商后端
```
