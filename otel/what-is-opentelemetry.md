# OpenTelemetry 是什么

> 原文: https://opentelemetry.io/docs/what-is-opentelemetry/

OpenTelemetry 是一个可观测性框架和工具包，用于生成、导出和收集遥测数据——包括追踪（traces）、指标（metrics）和日志（logs）。它是开源的，且"与供应商和工具无关"，这意味着它可以与 Jaeger、Prometheus 等后端配合使用，但它本身并不是一个可观测性后端。

OpenTelemetry 不提供存储和可视化功能，这些由其他工具负责。

---

## 什么是可观测性（Observability）

**可观测性**是指通过检查系统的输出来理解系统内部状态的能力。

在软件领域，可观测性通常通过分析遥测数据（如追踪、指标和日志）来实现。要使系统具备可观测性，必须对其进行**插桩（instrument）**，即让系统发出信号，例如追踪、指标和日志。当插桩完成后，插桩数据将被发送到可观测性后端进行分析。

### 可观测性与可靠性

值得注意的是，一个服务的正常运行时间（uptime）可以达到 100%，但仍然可能是不可靠的——如果它的行为不符合用户的预期，就无法称之为可靠。可观测性帮助团队了解系统是否如预期运行，而不仅仅是是否在运行。

### 可靠性指标

- **SLI（服务水平指标）**：从用户视角衡量服务行为的指标（例如页面加载速度）。
- **SLO（服务水平目标）**：通过将 SLI 与业务价值挂钩，向组织传达可靠性目标。

---

## 遥测数据信号（Signals）

系统通过发出以下三种核心信号来实现可观测性：

### 追踪（Traces）

追踪记录了一个请求在多个服务中传播的完整路径。追踪由一个或多个 **Span** 组成，形成请求的完整链路。

- **第一个 Span 称为根 Span（Root Span）**，涵盖请求从开始到结束的全过程。
- 追踪通常以**瀑布图**的形式可视化，展示父子 Span 的关系，便于定位分布式系统中的性能瓶颈。
- 在分布式系统中，问题通常是不确定的且难以在本地复现，追踪正是为此而生。

#### Span

Span 是追踪中的单个工作单元，包含以下信息：

- **名称（Name）**
- **时间信息（Timing）**：开始时间与结束时间
- **结构化事件（Structured Events）**
- **属性（Attributes）**：元数据，例如 `http.request.method`、HTTP 状态码、客户端地址等

### 指标（Metrics）

指标是随时间聚合的数值型测量数据，例如：

- 错误率（error rate）
- CPU 使用率（CPU usage）
- 请求速率（request rate）

指标数据是时序性的，适合于监控、告警和容量规划。

### 日志（Logs）

日志是带时间戳的消息，由服务发出。日志通常**缺乏上下文信息**，例如不包含调用来源信息。结合追踪后，日志可以与特定请求关联，从而大幅提升排障能力。

---

## 为什么选择 OpenTelemetry

OpenTelemetry 的存在基于两个核心原则：

1. **数据所有权（Data Ownership）**：你拥有自己的数据，没有供应商锁定（vendor lock-in）。
2. **统一的 API 与规范**：你只需要学习一套 API 和约定，无需针对不同工具学习不同的接口。

在 OpenTelemetry 出现之前，两个项目——**OpenTracing**（2016 年，仅覆盖追踪 API）和 **OpenCensus**（2018 年，由 Google 主导，覆盖追踪和指标）——各自独立尝试解决插桩标准化问题，但都无法完全解决这一问题。2019 年 5 月，这两个项目合并，形成了 OpenTelemetry。两个前身项目现已停止维护，OTel 是其继任标准。

---

## OpenTelemetry 能做什么

OpenTelemetry 被设计为可在任何语言、基础设施或运行时环境中工作，并得到众多商业供应商的支持和贡献。

通过 OpenTelemetry，你可以：

- 使用**统一的标准 API** 对应用进行插桩，切换后端时只需修改导出器（exporter）配置，应用代码无需改动。
- 替换**供应商专有的 SDK 和工具**，通过标准化的方式生成和导出遥测数据。
- 将遥测数据发送到**任意后端**，例如 Jaeger、Prometheus、商业 APM 工具等。
- 利用**自动插桩（Auto-instrumentation）**，无需修改源代码即可获得遥测数据。

---

## 主要组件（Main Components）

OpenTelemetry 由以下几个关键组件组成：

### 1. 规范（Specification）

规范定义了跨语言的需求，涵盖三个领域：

- **API**：定义追踪、指标、日志的数据类型和操作接口。
- **SDK**：定义特定语言实现的要求，是 API 的具体实现，由应用所有者安装和管理。SDK 包含一些公共接口，这些接口不属于 API 包，因为它们不是横切关注点（cross-cutting concerns）。
- **数据（Data）**：定义 OTLP 协议和语义约定（Semantic Conventions）。

规范的合规性要求：若实现不满足规范中 `MUST`、`MUST NOT`、`REQUIRED`、`SHALL`、`SHALL NOT` 中的任意一项，则视为不合规；若满足所有这些要求，则视为合规。

### 2. OTLP 协议（OpenTelemetry Protocol）

OTLP（OpenTelemetry Protocol）规范描述了遥测数据在遥测源（telemetry sources）、中间节点（如 Collector）和遥测后端之间的**编码、传输和交付机制**。

- 支持 **gRPC** 和 **HTTP** 两种传输方式。
- OTLP 导出器是首选，因为它在发送数据时**不会丢失任何信息**。

### 3. 语义约定（Semantic Conventions）

语义约定定义了一套通用的（语义性）属性（attributes），为数据在收集、生产和消费时提供统一的含义。具体包括：

- **Span 名称和类型（Span names and kind）**
- **指标工具和单位（Metric instruments and units）**
- **属性名称、类型、含义及有效值**

属性按其描述概念的类型进行逻辑分组，同组属性有共同的前缀（以 `.` 结尾）。例如，所有描述 Kubernetes 属性的键均以 `k8s.` 开头。

语义约定还定义了跨各种领域（如 HTTP、数据库、消息系统等）中常见的协议和操作的键和值。

### 4. 语言 SDK（Language SDKs）

OpenTelemetry 提供面向多种编程语言的 SDK，包括：Python、Java、.NET、Go、JavaScript/Node.js、Ruby、Rust、PHP、Erlang/Elixir 等。

每个语言 SDK 包含以下子组件：

#### 插桩库（Instrumentation Libraries）

针对流行框架和库的插桩实现，目标是让这些库**默认即可观测（observable by default）**。

#### 导出器（Exporters）

用于将数据发送到后端的组件。OTLP 导出器是首选，不会造成信息损失。导出器将数据发送到 Collector 或直接发送到后端。

#### 零代码插桩（Zero-code Instrumentation）

无需修改源代码，即可为应用添加 OpenTelemetry 能力。它从你使用的库和/或应用运行的环境中提供遥测数据，适合快速入门或无法修改源代码的场景。

#### 资源探测器（Resource Detectors）

捕获实体属性（entity attributes），例如主机、服务、操作系统、Kubernetes 集群等信息。

#### 跨服务传播器（Cross-service Propagators）

用于在进程边界和网络边界之间传递上下文（context），实现跨服务的信号关联，无论信号在哪里生成。

#### 采样器（Samplers）

通过**头部采样（head sampling）**控制追踪数据量，避免数据过多导致存储和处理压力。

### 5. OpenTelemetry Collector

Collector 是一个**与供应商无关的代理（vendor-agnostic proxy）**，可以接收、处理和导出遥测数据。

**设计目标：**
- 易用性（Usability）
- 高性能（Performance）
- 可观测性（Observability）
- 可扩展性（Extensibility）
- 统一性（Unification）——作为单一可部署的二进制文件

**支持的格式：**
- OTLP
- Jaeger
- Prometheus
- 众多商业/专有工具格式

**Pipeline 组件：**

Collector 的 Pipeline 由以下组件构成：

| 组件 | 说明 |
|------|------|
| **接收器（Receivers）** | 接收遥测数据，支持多种格式和协议 |
| **处理器（Processors）** | 对数据进行过滤、转换、批处理等操作 |
| **导出器（Exporters）** | 将处理后的数据发送到一个或多个后端 |
| **连接器（Connectors）** | 连接两个 Pipeline |
| **扩展（Extensions）** | 提供额外能力，如健康检查、pprof 等 |

**何时使用 Collector：**

- 快速入门阶段：可以直接从应用发送数据到后端，无需 Collector。
- **生产环境推荐使用 Collector**，因为它可以：
  - 让服务快速卸载数据（offload data quickly）
  - 处理重试（retries）
  - 批处理（batching）
  - 加密（encryption）
  - 敏感数据过滤

**部署方式：**

- **Sidecar 模式**：与应用运行在同一 Pod/容器组中
- **独立 Collector 模式**：作为独立服务部署

所有语言 SDK 中的默认 OTLP 导出器指向本地 Collector 端点，因此部署 Collector 只需最小的配置变更。

**安全性：**

有专门的最佳实践指南，涵盖 Collector 的托管和配置加固。

**发行版（Distributions）：**

存在多个发行版，包括 Collector Contrib 发行版，可查看 releases 页面获取最新版本。

### 6. Kubernetes Operator

OpenTelemetry Kubernetes Operator 用于：

- 管理 Collector 的生命周期
- 在 Kubernetes 环境中处理工作负载的**自动插桩（auto-instrumentation）**

### 7. FaaS 资源

针对云函数（Function as a Service）环境提供的预构建 Lambda 层，支持**自动插桩**和**手动插桩**两种方式。

---

## 插桩（Instrumentation）

插桩是指向系统组件添加信号发射能力（traces、metrics、logs），使其具备可观测性。

### 两种主要插桩方式

#### 基于代码的插桩（Code-based Instrumentation）

使用官方的 OTel API 和 SDK，直接在代码中编写插桩逻辑。

**优点：** 提供"来自应用程序本身更深层的洞察和丰富的遥测数据"。

```python
# Python 示例：手动创建 Span
from opentelemetry import trace

tracer = trace.get_tracer("my-service")

with tracer.start_as_current_span("my-operation") as span:
    span.set_attribute("http.method", "GET")
    span.set_attribute("http.url", "https://example.com")
    # 执行实际工作
    do_work()
```

#### 零代码插桩（Zero-code Instrumentation）

无需修改源代码。从你使用的库和/或应用运行的环境中提供遥测数据。

**适用场景：**
- 快速入门，希望尽快获得遥测数据
- 无法访问或修改源代码

两种方式可以**同时使用**。

### 插桩的其他关键能力

- **库作为依赖**：库可以将 OTel API 作为依赖，不影响应用（除非同时导入了 SDK）。
- **上下文传播（Context Propagation）**：无论信号在哪里生成，都能将其关联起来。
- **资源与插桩作用域（Resources and Instrumentation Scopes）**：按实体（主机、操作系统、Kubernetes 集群等）对信号进行分组。
- **语义约定（Semantic Conventions）**：提供跨平台和代码库的统一命名模式，确保一致性。
- **规范合规性**：所有语言实现都符合 OpenTelemetry 规范。

---

## 可扩展性（Extensibility）

OpenTelemetry 被设计为几乎在每个层面都可以扩展：

| 扩展点 | 说明 |
|--------|------|
| **自定义接收器（Custom Receivers）** | 接收特定格式的遥测数据 |
| **自定义导出器（Custom Exporters）** | 将数据发送到特定后端 |
| **自定义传播器（Custom Propagators）** | 实现自定义的上下文传播协议 |
| **自定义插桩库（Custom Instrumentation Libraries）** | 为特定框架或库添加插桩 |
| **SDK 发行版（SDK Distributions）** | 基于官方 SDK 构建定制化发行版 |
| **Collector 发行版（Collector Distributions）** | 基于官方 Collector 构建定制化发行版 |

---

## 与其他工具的关系

### OpenTelemetry vs. Prometheus / Jaeger

- OpenTelemetry 是**插桩管道（instrumentation plumbing）**，而非存储后端。
- Prometheus 和 Jaeger 是**数据目标（destinations）**。
- 可以将 OTel 收集的数据发送到 Prometheus 或 Jaeger 等后端进行存储和可视化。
- Jaeger 自身的客户端库现已**弃用**，推荐使用 OpenTelemetry SDK 替代。

### 供应商中立性

> "使用标准 API 进行一次插桩。要切换后端，只需更改导出器配置。" 应用代码无论使用哪个后端，都保持不变。

---

## 历史背景（History）

OpenTelemetry 是 **CNCF（云原生计算基金会）** 孵化的项目，由两个早期项目合并而来：

| 项目 | 年份 | 特点 |
|------|------|------|
| **OpenTracing** | 2016 年 | 仅覆盖追踪 API |
| **OpenCensus** | 2018 年 | 由 Google 主导，覆盖追踪和指标 |

这两个项目各自独立地尝试解决插桩标准化问题，但都无法单独完全解决这一问题。**2019 年 5 月**，两个项目合并，通过结合各自优势形成了 OpenTelemetry，提供单一的解决方案。

两个前身项目现已停止维护，OpenTelemetry 是其继任标准。

### CNCF 地位

按项目活跃度排名，OpenTelemetry 在 CNCF 项目中通常位居**第二**，仅次于 Kubernetes。

### 信号成熟度

OpenTelemetry 按信号逐步开发，信号构建于上下文传播（context propagation）之上——这是一种跨分布式系统关联数据的共享机制：

- **追踪（Tracing）**：已稳定（Stable）
- **指标（Metrics）**：已稳定（Stable）
- **日志（Logs）**：已稳定（Stable）
- **Baggage**：已稳定（Stable）
- **Profiling（性能分析）**：2026 年初进入 Alpha 阶段

---

## 项目命名规范

- 官方项目名称为 **"OpenTelemetry"**（Open 和 Telemetry 之间没有空格）。
- 官方缩写为 **"OTel"**。避免使用 "OT"，以免与已弃用的 "OpenTracing" 项目混淆。
- 子项目的官方命名遵循 **"OpenTelemetry {编程语言、运行时或组件名称}"** 的格式，例如：
  - "OpenTelemetry Python"
  - "OpenTelemetry .NET"
  - "OpenTelemetry Collector"

---

## 下一步（What's Next）

如果你想深入了解 OpenTelemetry，可以参考以下资源：

- **入门文档（Getting Started）**：针对不同语言和平台的快速入门指南
- **概念指南（Concepts）**：深入理解 OTel 各个概念和组件
- **初学者视频播放列表**：适合刚接触 OpenTelemetry 的开发者
- **免费培训课程**：CNCF 提供的"Getting Started with OpenTelemetry"免费培训
- **Collector 文档**：涵盖配置、扩缩容、遥测数据转换、架构、自定义扩展和弹性模式

---

## 总结

OpenTelemetry 提供了一套统一的、供应商无关的可观测性解决方案，其核心价值在于：

1. **标准化**：通过规范、OTLP 协议和语义约定，定义遥测数据的统一标准。
2. **灵活性**：支持多种语言、框架和后端，且具备高度可扩展性。
3. **无锁定**：一次插桩，随时切换后端，不受任何供应商限制。
4. **完整性**：覆盖追踪、指标、日志三大信号，并持续扩展新信号（如 Profiling）。
5. **社区驱动**：作为 CNCF 顶级项目，拥有活跃的社区和广泛的商业支持。
