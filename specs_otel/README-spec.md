# OpenTelemetry 规范入口（Spec v1.59.0）

> 原文: https://opentelemetry.io/docs/specs/otel/

## 项目标识

- **正式名称**: "OpenTelemetry"（无空格）
- **官方缩写**: "OTel"
- **子项目命名**: 遵循 "OpenTelemetry {编程语言/运行时/组件}" 模式
  - 示例: "OpenTelemetry Python", "OpenTelemetry Java"

## 规范概览

OpenTelemetry 规范 1.59.0 定义了分布式追踪、指标和日志的标准化可观测性框架。该规范遵循 RFC 2119 和 BCP 14 关键字语义（MUST、SHOULD、MAY 等）。

**合规性要求**: 实现只有在满足所有 "MUST"、"MUST NOT" 和 "REQUIRED" 要求时才被视为合规。

## 规范结构

规范分为四个主要领域:

### 1. 原则与指南 (Principles & Guidelines)

核心设计原则、版本控制与稳定性、库指南、错误处理和性能要求。

**关键文档**:
- Specification Principles - 规范设计原则
- Versioning and Stability - 版本控制和稳定性保证
- Library Guidelines - 库开发指南
- Error Handling - 错误处理规范
- Performance - 性能要求和最佳实践
- Self-Observability - 自我可观测性

### 2. API 规范 (API Specification)

定义跨语言的公共接口，供第三方库和应用程序使用。

**核心组件**:
- **Context** - 上下文传播机制
  - Propagators - 跨进程边界传播
  - Environment Variable Carriers - 环境变量载体
- **Baggage** - 跨服务传播键值对
- **Tracing API** - 追踪 API
- **Metrics API** - 指标 API
- **Logs API** - 日志 API

### 3. SDK 规范 (SDK Specification)

实现 API 的具体行为，由应用程序所有者管理。

**核心 SDK**:
- **Tracing SDK** - 追踪 SDK 实现
- **Metrics SDK** - 指标 SDK 实现
- **Logs SDK** - 日志 SDK 实现
- **Resource SDK** - 资源描述符
- **Configuration** - 配置管理

### 4. 数据规范 (Data Specification)

定义遥测数据的结构、语义和传输协议。

**关键规范**:
- **Semantic Conventions** - 语义约定（现已迁移至独立仓库）
- **OTLP Protocol** - OpenTelemetry 协议
  - Metrics Data Model
  - Logs Data Model
  - Profiles Data Model
- **Compatibility** - 兼容性层
  - OpenCensus 兼容
  - OpenTracing 兼容
  - Prometheus/OpenMetrics 兼容
  - 非 OTLP 日志格式中的追踪上下文

## 架构概览

### 信号 (Signals)

客户端按 **信号** 组织，每种信号提供专门的可观测性形式:

- **Tracing** - 分布式追踪
- **Metrics** - 指标采集
- **Baggage** - 上下文传播
- **Logs** - 日志记录

所有信号共享一个通用的 **上下文传播 (Context Propagation)** 子系统。

### 包类型

每个信号分为以下包类型:

1. **API** - 跨语言公共接口，供插桩使用
2. **SDK** - API 实现，由应用程序所有者管理
3. **Semantic Conventions** - 描述常见概念、协议和操作的键值规范
4. **Core Packages** - 规范定义的核心组件（API、SDK、导出器、传播器）
5. **Contrib Packages** - 可选的第三方集成包

### OpenTelemetry Collector

Collector 从插桩进程收集追踪、指标和日志，支持:
- 聚合、采样、丰富和导出到后端
- 作为本地 **Agent**（守护进程）运行
- 作为独立的 **Collector** 服务运行

### 插桩库 (Instrumentation Libraries)

通过接口包装或回调订阅向其他库注入 OTel 可观测性。

**命名约定**: `opentelemetry-instrumentation-{library}`

## 追踪信号 (Tracing Signal)

### 核心概念

**Trace（追踪）**: 表示跨进程/网络/安全边界的单个逻辑操作的 Span 有向无环图（DAG）。

**Span（跨度）**: 封装操作名称、时间戳、属性、事件、父 ID、链接和 SpanContext。

**SpanContext**: 包含:
- `TraceId` - 16 字节追踪标识符
- `SpanId` - 8 字节 Span 标识符
- `TraceFlags` - 采样位图
- `TraceState` - 跨系统追踪状态

### Tracing API

**状态**: 稳定 (Stable)

#### 核心组件

**TracerProvider**:
- 入口点，持有配置状态
- 提供 Tracer 访问
- 应提供全局默认 Provider
- 主要操作: **获取 Tracer**
  - `name` (必需) - 标识插桩范围
  - `version` (可选)
  - `schema_url` (可选，自 1.4.0)
  - `attributes` (可选，自 1.13.0)

**Tracer**:
- 仅负责创建 Span
- 应暴露 **Enabled** 检查以避免昂贵的无操作工作
- 启用状态是动态的，应在每次 Span 创建时重新检查

**Span**:
封装: 名称、SpanContext、可选父级、SpanKind、开始/结束时间戳、属性、链接、事件和状态。

#### Span 命名指南

优先使用通用的类级别名称而非实例特定名称:
- ✅ 推荐: `get_account`
- ❌ 不推荐: `get_account/314159`

#### Span 创建

只能通过 Tracer 创建。

**必需参数**: Span 名称

**可选参数**: 父 Context、SpanKind（默认 `INTERNAL`）、属性、链接、开始时间戳

- 根 Span 生成新的 `TraceId`
- 子 Span 继承父级的 `TraceId` 和所有 `TraceState` 值
- 创建的任何 Span **必须** 由调用者结束

#### 关键 Span 操作

| 操作 | 描述 |
|---|---|
| `GetContext` | 返回不可变的 SpanContext；Span 结束后仍然有效 |
| `IsRecording` | Span 捕获数据时为 true；`End` 后应为 false |
| `SetAttribute` | 添加/覆盖单个属性 |
| `AddEvent` | 记录带时间戳的事件及可选属性 |
| `AddLink` | 将 Span 与另一个 SpanContext 关联 |
| `SetStatus` | 设置 `Unset`、`Ok` 或 `Error`；`Ok` 是最终状态 |
| `UpdateName` | 替换 Span 名称（不能追溯影响采样器决策）|
| `End` | 标志操作完成；后续调用应被忽略；不得阻塞 |
| `RecordException` | 专用于异常的 `AddEvent` |

**状态优先级**: `Ok > Error > Unset`

描述仅在 `Error` 状态码下有意义。

#### SpanKind

描述两个属性: 调用方向（出站 vs. 入站）和通信风格（同步 vs. 延迟）。

| Kind | 方向 | 风格 |
|---|---|---|
| `CLIENT` | 出站 | 请求/响应 |
| `SERVER` | 入站 | 请求/响应 |
| `PRODUCER` | 出站 | 延迟 |
| `CONSUMER` | 入站 | 延迟 |
| `INTERNAL` | — | 内部 |

#### Links（链接）

Link 将 Span 连接到另一个 `SpanContext`（相同或不同追踪）。
- 创建时的链接可以影响采样
- 创建后添加的链接不能影响采样
- 应按顺序记录链接

#### 并发性

TracerProvider、Tracer、Span 方法必须全部支持并发使用。事件和链接是不可变的，天然线程安全。

#### 无 SDK 行为

没有安装 SDK 时，API 作为无操作运行 — 但来自传播器的现有 `SpanContext` 会被保留并转发。不会创建新的 SpanContext；返回全零、非记录的 Span。

## 指标信号 (Metrics Signal)

### Metrics API

**状态**: 稳定 (Stable)，除非另有说明

#### 核心组件

**MeterProvider**:
- 入口点；提供对 Meter 的访问
- 应可访问全局默认 Provider
- 主要操作: **获取 Meter**
  - `name` - 名称
  - `version` - 版本
  - `schema_url` - 模式 URL（自 1.4.0）
  - `attributes` - 属性（自 1.13.0）

**Meter**:
- 创建仪器
- 配置不是 Meter 的责任；属于 MeterProvider

**Instrument（仪器）**:
报告测量值。通过以下标识:
- `name` - 名称
- `kind` - 类型
- `unit` - 单位
- `description` - 描述

**命名规则**:
- 最大长度: 255 字符
- 必须以字母开头
- 后跟字母数字或 `_`、`.`、`-`、`/`

#### 仪器类型

| 仪器 | 类型 | 说明 |
|---|---|---|
| Counter | 同步 | 仅非负增量 |
| Asynchronous Counter | 异步 | 通过回调报告绝对单调递增值 |
| Histogram | 同步 | 用于统计分析的任意值 |
| Gauge | 同步 | 变化事件上的非可加当前值 |
| Asynchronous Gauge | 异步 | 通过回调的非可加值 |
| UpDownCounter | 同步 | 支持增量和减量 |
| Asynchronous UpDownCounter | 异步 | 报告绝对可加值 |

#### 关键 API 细节

**同步仪器**:
接受 `name`、`unit`、`description` 和 `advisory` 参数。

应提供 `Enabled` API 以避免昂贵的无操作计算。

**Bind API**（**开发中** 状态）:
在绑定时关联固定属性集以避免每次记录的开销。返回支持核心记录操作的绑定仪器。

**异步仪器**:
添加 `callback` 参数。

回调要求:
- 应该是可重入安全的
- 不应无限期运行
- 不应对每个属性集报告重复观测值
- 单个回调的所有观测值共享相同时间戳
- 创建后回调注册必须支持取消注册

**多仪器回调**:
单个回调可以观测来自同一 Meter 的多个仪器，适用于昂贵的系统调用（例如读取 `/proc`）。

#### 建议参数 (Advisory Parameters)

- **ExplicitBucketBoundaries**（**稳定**）
  - 仅限 Histogram
  - 推荐的桶边界作为 `double[]`

- **Attributes**（**开发中**）
  - 所有仪器类型
  - 推荐用于结果指标的属性键

#### 仪器单位与描述

- **单位**: 区分大小写的 ASCII，最大 63 字符
- **描述**: 必须支持 "BMP（Unicode 平面 0）"，至少 1023 字符

#### 并发性

MeterProvider、Meter 和所有仪器必须记录线程安全/并发使用保证。

#### 兼容性

可以向现有 API 添加新的可选参数而不破坏兼容性。

## 日志信号 (Logs Signal)

### 设计哲学

OTel 拥抱现有日志生态系统而非替换它们，这与其对指标和追踪的全新方法不同。

### 现有方案的局限性

现有日志缺乏与追踪/指标的标准化关联。不同的收集代理不一致地添加属性，并且没有统一的方式在分布式系统中传播请求上下文。

### OpenTelemetry 解决方案

OTel 通过以下几个支柱解决此问题:

1. **日志数据模型** - 定义 LogRecord 是什么以及它携带什么数据
2. **映射** - 通过 Collector 将现有格式映射到该模型
3. **Logs API** - 主要面向构建"日志追加器"的库作者（现有库与 OTel 之间的桥梁）
4. **SDK** - 用于配置 LogRecord 的处理和导出

### 日志关联

日志沿三个维度与其他信号关联:

1. **时间** - 执行的时刻或范围
2. **追踪上下文** - LogRecord 中包含的 `TraceId` 和 `SpanId`
3. **资源上下文** - 与追踪和指标共享的源基础设施/应用程序信息

### 传统和现代日志源

| 类别 | 关键特征 |
|---|---|
| 系统日志 | 无追踪上下文；通过 `resourcedetectionprocessor` 用资源丰富 |
| 基础设施日志 | Kubernetes 事件等；由 Collector 进行资源丰富 |
| 第三方应用日志 | 多种格式；通过 `filelogreceiver` 或 FluentBit 收集 |
| 传统第一方应用 | 可通过自动注入追踪上下文的日志追加器升级 |
| 新第一方应用 | 全新；使用追加器或直接使用 Logs API 实现完全关联 |

对于传统应用，存在两种收集路径:
- **文件/stdout** - 跟踪文件、解析格式、转发到 Collector
- **直接到 Collector** - 通过 OTLP 发出日志；结构化，无需解析，但失去本地文件简单性

### OpenTelemetry Collector 能力

- 基于日志数据模型的日志数据管道
- 通过 `filelogreceiver` 进行文件跟踪、轮转处理、检查点
- 常见文本格式的解析器（CSV、JSON、键值等）
- Syslog 接收/导出
- 供应商特定导出器

### 自动插桩

对于支持的语言（例如 Java），自动插桩可以读取传入的追踪上下文并配置日志库"自动包含"每个日志语句中的追踪/Span ID — 无需逐语句更改。

## 版本控制与稳定性

### 信号成熟度级别

| 状态 | 保证 |
|---|---|
| **Development（开发中）** | 允许破坏性更改和不完整功能；无长期依赖 |
| **Stable（稳定）** | 需要完全向后兼容；API 必须在 SDK 之前稳定 |
| **Deprecated（已弃用）** | 与稳定相同的保证；替换必须首先稳定 |
| **Removed（已移除）** | 触发主版本号增加 |

### 稳定性规则

**API**:
不允许在不增加主版本号的情况下进行向后不兼容的更改。

"所有现有 API 调用必须继续针对所有未来次版本编译和运行。"

**SDK**:
插件接口（SpanProcessor、Exporter、Sampler）和构造函数必须保持向后兼容。

**Contrib**:
应与 API/SDK 保持同步。仅当所需的下游依赖项首先这样做时，才能破坏稳定性。

**语义约定**:
破坏性更改仅限于模式文件中描述的重命名（Span、指标、属性、事件）。某些资源属性如 `service.*` "绝不能更改"。

### 版本号增加规则

- **主版本** - 对稳定接口的破坏性更改，或移除已弃用信号
- **次版本** - 新功能、对开发中信号的破坏性更改、信号升级
- **补丁版本** - 错误修复、安全修复、文档 — 无需重新编译

### 组件版本控制

API、SDK、语义约定和 Contrib 具有独立的版本号。
- 所有稳定 API 包跨信号一起版本控制
- SDK 包同样如此

### 长期支持

- **API 主版本**: 下一个主版本发布后最少 **3 年** 支持
- **SDK 和 Contrib**: 下一个主版本后最少 **1 年**

## 资源 (Resources)

捕获与遥测关联的实体元数据（集群、命名空间、Pod、容器、主机）。可以表示完整的标识层次结构。

## 上下文传播 (Context Propagation)

用于在"分布式事务生命周期中"存储和访问状态的共享 `Context` 机制。

## 传播器 (Propagators)

序列化/反序列化跨域值（SpanContext、Baggage）。

当前定义一种类型: **TextMapPropagator**（从载体进行文本注入/提取）。

## Baggage 信号

一种传播机制，用于名称/值对，旨在"使用先前服务提供的属性索引一个服务中的可观测性事件"。

作为附加指标属性或日志/追踪上下文使用。

## 规范页面清单

规范包含 29 个详细章节，涵盖:

- Overview - 概览
- Baggage - Baggage 规范
- Client Design Principles - 客户端设计原则
- Common Concepts - 通用概念
- Compatibility - 兼容性
- Configuration - 配置
- Context - 上下文
- Document Status Definitions - 文档状态定义
- Entities - 实体
- Error Handling - 错误处理
- Glossary - 术语表
- Logging - 日志
- Metrics - 指标
- Performance - 性能
- Profiles - 性能分析
- Protocol - 协议
- Resource - 资源
- Schemas - 模式
- Self-Observability - 自我可观测性
- Semantic Conventions - 语义约定
- Specification Principles - 规范原则
- Telemetry Stability - 遥测稳定性
- Upgrading - 升级
- Trace - 追踪
- Vendors - 供应商
- Versioning - 版本控制

## 源代码仓库

规范源代码托管于:
- https://github.com/open-telemetry/opentelemetry-specification

仓库包含贡献流程、项目时间线、版本控制和许可信息。

## 参考链接

- **官方规范**: https://opentelemetry.io/docs/specs/otel/
- **规范版本**: v1.59.0
- **GitHub 仓库**: https://github.com/open-telemetry/opentelemetry-specification
- **语义约定**: https://opentelemetry.io/docs/specs/semconv/

---

**文档生成时间**: 2026-07-28  
**规范版本**: 1.59.0  
**状态**: 综合概览
