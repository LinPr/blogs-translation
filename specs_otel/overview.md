# OpenTelemetry 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/overview/

---

## 目录

1. [规范合规性说明](#规范合规性说明)
2. [OpenTelemetry 客户端架构](#opentelemetry-客户端架构)
3. [Tracing 信号](#tracing-信号)
4. [Metric 信号](#metric-信号)
5. [Log 信号](#log-信号)
6. [Baggage 信号](#baggage-信号)
7. [Resources（资源）](#resources资源)
8. [Context Propagation（上下文传播）](#context-propagation上下文传播)
9. [Propagators（传播器）](#propagators传播器)
10. [Collector（采集器）](#collector采集器)
11. [Instrumentation Libraries（插桩库）](#instrumentation-libraries插桩库)

---

## 规范合规性说明

关键字 `MUST`、`MUST NOT`、`REQUIRED`、`SHOULD`、`SHOULD NOT`、`RECOMMENDED`、`NOT RECOMMENDED`、`MAY`、`OPTIONAL` 在本规范中的含义，遵循 BCP 14 [RFC2119] [RFC8174] 的解释，当且仅当这些关键字以**全大写**形式出现时生效。

- **MUST / MUST NOT / REQUIRED**：强制要求。未满足此类要求的实现视为**不合规**。
- **SHOULD / SHOULD NOT / RECOMMENDED**：强烈建议，但在有充分理由的情况下可以偏离。
- **MAY / OPTIONAL**：可选特性，实现可自行决定是否支持。

---

## OpenTelemetry 客户端架构

### 设计原则

OpenTelemetry 客户端被设计为将每个信号中**必须作为横切关注点（cross-cutting concerns）导入**的部分，与**可以独立管理**的部分分离开来。OpenTelemetry 客户端同时也被设计为一个**可扩展框架**。

由于插桩代码混入到其他代码库中，OpenTelemetry 本质上是一个横切关注点——这有意地违反了关注点分离原则，因此需要仔细的 API 设计。

### 信号（Signals）

OTel 客户端围绕**信号（signals）**组织——即各种专门的可观测性形式（tracing、metrics、baggage、logs），它们共享一个公共的**上下文传播（context propagation）**子系统，但彼此独立运行。

### 包类型

每个信号由以下四种包类型组成：

| 包类型 | 说明 |
|---|---|
| **API** | 公开的横切接口，用于插桩；第三方库所导入的内容 |
| **SDK** | OTel 提供的 API 实现，由应用程序所有者管理 |
| **Semantic Conventions** | 描述常见概念、协议和操作的标准化键/值（现已移至独立仓库） |
| **Contrib** | OTel 项目维护的可选插件/插桩，与 Core 包分离 |

#### API

API 包含用于插桩的公开横切接口。这是第三方库所导入的内容。

#### SDK

SDK 是 OTel 提供的 API 实现，由**应用程序所有者**管理。

> **MUST NOT**：插桩代码的作者 **MUST NOT** 直接引用任何 SDK 包，只能引用 API 包。

#### Semantic Conventions（语义约定）

Semantic Conventions 定义了描述常见观测概念、协议和操作的键和值。这些值 SHOULD 通过 Weaver 代码生成器从 YAML 源文件自动生成。

#### Core 包 与 Contrib 包

- **Core 包**：实现规范定义组件的包，包括 API、SDK、标准导出器（exporters）、传播器（propagators）。
- **Contrib 包**：专指 OTel 项目维护的可选集成（与流行开源项目的集成），**不包括**第三方插件。

---

## Tracing 信号

### 概述

**Trace（追踪）** 是一个**有向无环图（DAG）**，由多个 **Span** 组成，表示跨进程/网络边界的单个逻辑操作。Span 之间通过父子边（parent/child edges）关联。

### Span

**Span** 表示一个工作单元或操作，是 Trace 的基本构成单元。每个 Span 封装了以下信息：

| 字段 | 说明 |
|---|---|
| Operation Name | 操作名称 |
| Start Timestamp | 开始时间戳 |
| Finish Timestamp | 结束时间戳 |
| Attributes | 键值对形式的属性集合 |
| Events | 带时间戳的事件列表（每个事件包含名称和属性） |
| Parent Span ID | 父 Span 的标识符（可选） |
| Links | 与其他因果相关 Span 的链接 |
| **SpanContext** | Span 的上下文信息（见下表） |

### SpanContext

`SpanContext` 包含所有需要跨越进程边界传播的信息，以便将 Span 关联到一个 Trace 中。

| 字段 | 类型/长度 | 说明 |
|---|---|---|
| `TraceId` | 16 字节随机数 | 全局唯一的 Trace 标识符 |
| `SpanId` | 8 字节随机数 | 全局唯一的 Span 标识符 |
| `TraceFlags` | 1 字节位图 | 采样标志等；第 `0x1` 位为采样标志（sampling flag） |
| `Tracestate` | 键值对字符串 | 厂商特定的追踪信息（遵循 W3C trace-context 规范） |

### Attributes（属性）

Attributes 是键值对形式的元数据，用于描述 Span 所代表的操作。

### Events（事件）

Events 是 Span 生命周期中带时间戳的结构化日志点，每个事件包含：
- 时间戳（timestamp）
- 名称（name）
- 可选属性（optional attributes）

### Links（链接）

Links 使得 Span 能够关联到零个或多个其他 Span（这些 Span 可以属于同一个 Trace，也可以属于不同的 Trace）。Links 用于建模以下场景：

- **批处理（Batch processing）**：一个操作被多个独立请求初始化（Span 有多个因果父节点）。
- **Scatter/gather 模式**：一个操作分散到多个下游，再汇聚结果。
- **新 Trace 策略**：当服务策略要求基于传入请求创建新 Trace 而非直接信任传入 TraceContext 时，使用 Link 保留与原 Trace 的因果关系。

> **注意**：当一个 Span 存在多个因果父节点时，不建议直接设置 `parent` 字段，因为 `parent` 字段表示单一父节点场景。Links 是处理多父节点关系的正确方式。

---

## Metric 信号

### 架构概述

Metric 信号的数据流如下：

```
Measurement → Instrument → Meter (来自 MeterProvider) → 内存状态 → MetricReader → Exporter
```

### 核心组件

| 组件 | 说明 |
|---|---|
| `MeterProvider` | 创建和管理 `Meter` 实例；持有所有 metrics 配置（MetricReaders、Views 等） |
| `Meter` | 创建 Instrument；与检测库关联 |
| `Instrument` | 记录原始测量值（Measurement）的对象；由 `Meter` 创建 |
| `Measurement` | 通过 Instrument 记录的单个原始数据点 |
| `MetricReader` | 从内存状态读取聚合后的 Metric 数据 |
| `View` | 配置如何聚合、变换和过滤 Instrument 数据 |

### MeterProvider

> **SHOULD**：API SHOULD 提供设置/注册全局默认 `MeterProvider` 的方式。

> **MUST**：`MeterProvider` MUST 提供指定 `Resource` 的方式。若指定了 `Resource`，SHOULD 将其与该 `MeterProvider` 下所有 `Meter` 产生的 metrics 关联。

> **MUST**：若配置更新（如添加新组件），更新后的配置 MUST 同样适用于所有已返回的 `Meter` 实例。

### Instrument（仪器）

Instrument 分为两类：

| 类型 | 说明 |
|---|---|
| **Synchronous（同步）** | 与业务操作内联调用，在请求处理过程中直接记录 |
| **Asynchronous（异步）** | 基于回调（callback），在数据采集时由 SDK 调用 |

Instrument 覆盖的测量类型：

| 仪器类型 | 说明 |
|---|---|
| **Counter（计数器）** | 只能递增的累计值 |
| **Gauge（仪表）** | 记录当前瞬时值 |
| **Histogram（直方图）** | 记录值的分布情况 |

### Views（视图）

Views 通过 `MeterProvider` 配置，允许对 Instrument 数据进行超出默认行为的聚合（aggregation）、变换（transformation）和过滤（filtering）。

### Metrics 数据模型分层

Metrics 数据模型定义了三个概念层次：

| 层次 | 描述 |
|---|---|
| **Event 模型** | API 层，记录原始测量事件 |
| **In-flight 模型** | SDK/OTLP 传输层，数据在内存或传输中 |
| **TimeSeries 模型** | Exporter 层，最终输出为时序数据 |

> Metrics 有意对数据施加最少的约束——数据验证委托给后端系统执行。该模型支持可靠性和无状态控制，通过选择累计（cumulative）和增量（delta）传输方式实现。

---

## Log 信号

Log 信号由 **Log Data Model** 规范定义。Log Data Model 将日志和事件（events）在 OpenTelemetry 框架内统一建模。

Logs 可通过 exemplars 与 Traces 关联，并可通过 Baggage 和 Context 丰富属性内容。Resource 可以一致地应用于 logs/metrics/traces。

---

## Baggage 信号

### 概述

`Baggage` 是一种在服务边界之间传播**名称/值对（name/value pairs）**的机制。其主要目的是：使用事务中上游服务提供的属性，对下游服务中的可观测性事件进行索引，从而建立这些事件之间的因果关系。

### 用途

Baggage 的值可以被消费，并用作以下用途：
- 作为 Metrics 的额外属性（extra attributes）
- 作为 Logs 的附加上下文
- 作为 Traces 的附加上下文

### 典型使用场景

- 传递关于哪个上游服务发送了请求的上下文信息
- 从 SaaS 提供商传播 API 用户或 Token 身份信息
- 将浏览器版本与下游服务的故障进行关联

### 与 OpenTracing 的兼容性

为与 OpenTracing 兼容，Baggage 通过 OpenTracing bridge 以 `Baggage` 形式传播。

### 注意事项

> 新的横切关注点（cross-cutting concerns）SHOULD 考虑使用专用机制，而不是过度使用 Baggage。

---

## Resources（资源）

### 概述

`Resource` 捕获关于被观测实体的元数据（metadata），这些元数据与产生的遥测数据相关联。

### 示例

例如，Kubernetes 容器的 Metrics 可以链接到一个描述以下内容的 Resource：

```
cluster name: my-cluster
namespace: production
pod name: my-app-pod-xyz
container name: my-app
```

Resource 可以表示从云主机到特定进程的整个层次结构，例如：

- 云提供商（Cloud Provider）
- 可用区（Availability Zone）
- Kubernetes 集群（Cluster）
- Kubernetes 命名空间（Namespace）
- Pod
- 容器（Container）
- 进程（Process）

### 自动填充

某些进程标识数据（process identification data）由 SDK **自动附加**。

---

## Context Propagation（上下文传播）

### 概述

所有横切关注点（cross-cutting concerns）共享一个底层的 `Context` 机制，用于在分布式事务生命周期内**存储状态**和**跨进程访问数据**。

Context 是所有信号的共用状态机制，是整个 OpenTelemetry 框架中跨切面关注点的基础。

### Context 的作用

- 存储 `SpanContext`、`Baggage` 等横切关注点的状态
- 在分布式事务的各个阶段之间传递状态
- 为所有信号提供统一的状态访问机制

---

## Propagators（传播器）

### 概述

Propagators 负责**序列化（serialize）**和**反序列化（deserialize）**横切关注点的值（如 `SpanContext`、`Baggage`），以便通过应用程序之间交换的消息进行传输。

每个关注点（concern）为每种支持的 Propagator 类型创建一组 Propagators。

### TextMapPropagator

当前规范定义的 Propagator 类型为 `TextMapPropagator`：

| 属性 | 说明 |
|---|---|
| **类型** | `TextMapPropagator` |
| **功能** | 将值作为文本注入（inject）到载体（carrier）中，以及从载体中提取（extract）值 |
| **传输格式** | 基于文本（text-based）的载体，如 HTTP 头部（headers） |

### Inject / Extract 操作

- **Inject**：将横切关注点的状态（如 `TraceId`、`SpanId`、`Baggage`）写入出站消息的载体。
- **Extract**：从入站消息的载体中读取横切关注点的状态。

---

## Collector（采集器）

### 概述

OpenTelemetry Collector 是一组组件，用于接收、聚合、处理和导出遥测数据。它支持接收来自 OpenTelemetry 插桩进程或其他库（如 Jaeger、Prometheus）的数据。

### 功能

Collector 可以执行以下操作：

- **收集（Collect）**：从 OpenTelemetry 插桩进程、Jaeger、Prometheus 等来源收集 traces、metrics 和 logs
- **聚合（Aggregate）**：对遥测数据进行聚合处理
- **智能采样（Smart Sampling）**：基于策略对数据进行采样
- **导出（Export）**：将遥测数据导出到一个或多个后端系统
- **数据丰富（Enrich）**：添加属性、关联上下文等
- **数据转换（Transform）**：过滤、屏蔽个人信息（PII scrubbing）等

### 部署模式

Collector 支持两种运行模式：

| 模式 | 说明 | 特点 |
|---|---|---|
| **Agent（代理模式）** | 与应用程序共同部署的本地守护进程（daemon） | 低延迟、本地处理 |
| **Collector（独立服务模式）** | 作为独立服务运行的 Collector 实例 | 集中管理、可扩展 |

### 典型部署架构

```
[Application + OTel SDK]
         ↓ (OTLP / Jaeger / Prometheus)
   [OTel Collector Agent]   ← 本地守护进程
         ↓
  [OTel Collector Service]  ← 中央服务
         ↓
    [Backend / Storage]     ← Jaeger / Prometheus / etc.
```

---

## Instrumentation Libraries（插桩库）

### 概述

当一个库本身没有内置 OpenTelemetry 集成时，可以通过一个独立的库来注入 OTel 可观测性支持。这类库称为 **Instrumentation Library（插桩库）**。

### 实现技术

Instrumentation Library 可以使用以下技术注入可观测性：

- **接口包装（Wrapping interfaces）**：对原始库的接口进行包装
- **回调订阅（Subscribing to callbacks）**：订阅原始库提供的钩子/回调
- **现有遥测转换（Translating existing telemetry）**：将原始库已有的监控数据转换为 OTel 格式

### 命名规范

#### OTel 官方托管包

OTel 官方托管的 Instrumentation Library 使用以下命名约定：

```
opentelemetry-instrumentation-{library}
```

例如：
- `opentelemetry-instrumentation-flask`
- `opentelemetry-instrumentation-django`
- `opentelemetry-instrumentation-requests`

#### 第三方包

第三方包 SHOULD 通过添加公司/项目名称前缀来避免命名冲突：

```
{company}-opentelemetry-instrumentation-{component}
```

例如：
- `mycompany-opentelemetry-instrumentation-mylib`

### 原生集成 vs 插桩库

如果一个应用程序或库内置了 OpenTelemetry 插桩，则"被插桩库（Instrumented library）"和"插桩库（Instrumentation library）"可能指的是同一个库。

---

## 参考链接

- [OpenTelemetry 规范概览（官方）](https://opentelemetry.io/docs/specs/otel/overview/)
- [OpenTelemetry 规范 GitHub 仓库](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/overview.md)
- [OpenTelemetry 规范 1.59.0](https://opentelemetry.io/docs/specs/otel/)
- [Tracing API 规范](https://opentelemetry.io/docs/specs/otel/trace/api/)
- [Metrics API 规范](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/api.md)
- [Metrics 数据模型](https://opentelemetry.io/docs/specs/otel/metrics/data-model/)
- [Propagators API](https://opentelemetry.io/docs/specs/otel/context/api-propagators/)
- [客户端设计原则](https://opentelemetry.io/docs/specs/otel/library-guidelines/)
- [版本与稳定性](https://opentelemetry.io/docs/specs/otel/versioning-and-stability/)
