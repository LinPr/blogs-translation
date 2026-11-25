# OpenTelemetry 规范文档索引（Spec v1.59.0）

OpenTelemetry 规范定义了可观测性信号（Traces、Metrics、Logs）的跨语言标准，涵盖 API 契约、SDK 行为、数据模型、导出协议以及与第三方系统的兼容性。本索引帮助读者快速定位各规范文档，并提供系统性阅读路径。

---

## 目录

- [基础文档](#基础文档)
- [设计原则（Principles）](#设计原则-principles)
- [自观测（Self-Observability）](#自观测-self-observability)
- [通用概念（Common）](#通用概念-common)
- [上下文（Context）](#上下文-context)
- [行李（Baggage）](#行李-baggage)
- [追踪（Trace）](#追踪-trace)
- [指标（Metrics）](#指标-metrics)
- [日志（Logs）](#日志-logs)
- [资源（Resource）](#资源-resource)
- [配置（Configuration）](#配置-configuration)
- [协议（Protocol / OTLP）](#协议-protocol--otlp)
- [兼容性（Compatibility）](#兼容性-compatibility)
- [性能画像（Profiles）](#性能画像-profiles)
- [语义约定（Semantic Conventions）](#语义约定-semantic-conventions)
- [规范阅读路径](#规范阅读路径)
- [规范级别说明](#规范级别说明)

---

## 基础文档

| 文档 | 说明 |
|------|------|
| [overview.md](overview.md) | OpenTelemetry 整体架构概览，信号类型与组件关系 |
| [glossary.md](glossary.md) | 术语表，定义规范中使用的核心概念 |
| [document-status.md](document-status.md) | 文档成熟度状态说明（Experimental / Stable / Deprecated） |

---

## 设计原则 Principles

核心设计决策与跨版本稳定性保证。

| 文档 | 说明 |
|------|------|
| [principles/specification-principles.md](principles/specification-principles.md) | 规范编写的指导原则 |
| [principles/versioning-and-stability.md](principles/versioning-and-stability.md) | 版本控制策略与向后兼容性承诺 |
| [principles/library-guidelines.md](principles/library-guidelines.md) | instrumentation 库设计指南 |
| [principles/library-layout.md](principles/library-layout.md) | 库目录结构与包划分规范 |
| [principles/error-handling.md](principles/error-handling.md) | 错误处理策略，避免影响应用正常流程 |
| [principles/performance.md](principles/performance.md) | 性能目标与开销限制 |
| [principles/telemetry-stability.md](principles/telemetry-stability.md) | 遥测数据本身的稳定性承诺 |
| [principles/upgrading.md](principles/upgrading.md) | 升级指南与迁移策略 |

---

## 自观测 Self-Observability

OpenTelemetry 组件对自身运行状态的监测。

| 文档 | 说明 |
|------|------|
| [self-observability/README.md](self-observability/README.md) | 自观测概述与设计目标 |
| [self-observability/supplementary-guidelines.md](self-observability/supplementary-guidelines.md) | 实现自观测的补充指导 |

---

## 通用概念 Common

跨信号类型共享的基础模型。

| 文档 | 说明 |
|------|------|
| [common/README.md](common/README.md) | 通用实体（Entities）模型概述 |
| [common/entities.md](common/entities.md) | Entity 定义：描述产生遥测数据的真实世界对象 |
| [common/schemas.md](common/schemas.md) | Schema URL 机制，用于标识数据模型版本 |

---

## 上下文 Context

上下文传播是分布式追踪的基础机制。

| 文档 | 说明 |
|------|------|
| [context/README.md](context/README.md) | Context API 概述，跨进程传播机制 |
| [context/api-propagators.md](context/api-propagators.md) | Propagator API：TextMap / Binary 传播接口规范 |
| [context/env-carriers.md](context/env-carriers.md) | 环境变量作为 Context Carrier 的规范 |

---

## 行李 Baggage

用户自定义键值对，随 Context 在分布式系统中传播。

| 文档 | 说明 |
|------|------|
| [baggage/README.md](baggage/README.md) | Baggage 概述与使用场景 |
| [baggage/api.md](baggage/api.md) | Baggage API 规范：get、set、remove、clear 操作 |

---

## 追踪 Trace

分布式追踪信号，记录请求在系统中的完整执行路径。

| 文档 | 说明 |
|------|------|
| [trace/api.md](trace/api.md) | Trace API：TracerProvider、Tracer、Span 接口规范 |
| [trace/sdk.md](trace/sdk.md) | Trace SDK：Sampler、SpanProcessor、Exporter 实现规范 |
| [trace/exceptions.md](trace/exceptions.md) | 异常记录规范，标准化 exception 事件结构 |
| [trace/sdk_exporters.md](trace/sdk_exporters.md) | Span Exporter 接口规范 |
| [trace/tracestate-handling.md](trace/tracestate-handling.md) | W3C TraceState 字段处理规则 |
| [trace/tracestate-probability-sampling.md](trace/tracestate-probability-sampling.md) | 基于概率的采样与 TraceState 集成方案 |

---

## 指标 Metrics

时序数值数据，用于衡量系统行为与性能。

| 文档 | 说明 |
|------|------|
| [metrics/api.md](metrics/api.md) | Metrics API：MeterProvider、Meter、Instrument 接口规范 |
| [metrics/data-model.md](metrics/data-model.md) | Metrics 数据模型：Gauge、Sum、Histogram、ExponentialHistogram |
| [metrics/sdk_exporters.md](metrics/sdk_exporters.md) | Metric Exporter 接口规范 |
| [metrics/metric-requirement-level.md](metrics/metric-requirement-level.md) | 指标必要性级别定义（Required / Recommended / Optional） |
| [metrics/noop.md](metrics/noop.md) | No-op 实现规范，用于禁用或测试场景 |
| [metrics/supplementary-guidelines.md](metrics/supplementary-guidelines.md) | Metrics 实现补充指导与最佳实践 |

---

## 日志 Logs

结构化日志信号，与 Traces/Metrics 关联形成完整可观测性。

| 文档 | 说明 |
|------|------|
| [logs/api.md](logs/api.md) | Logs API：LoggerProvider、Logger、LogRecord 接口规范 |
| [logs/data-model.md](logs/data-model.md) | Log 数据模型：字段定义、类型、语义 |
| [logs/data-model-appendix.md](logs/data-model-appendix.md) | 数据模型附录：与其他日志格式的映射关系 |
| [logs/sdk.md](logs/sdk.md) | Logs SDK：LogRecordProcessor、Exporter 实现规范 |
| [logs/sdk_exporters.md](logs/sdk_exporters.md) | Log Exporter 接口规范 |
| [logs/noop.md](logs/noop.md) | No-op 实现规范 |
| [logs/supplementary-guidelines.md](logs/supplementary-guidelines.md) | Logs 实现补充指导，包括桥接已有日志库的方案 |

---

## 资源 Resource

描述产生遥测数据的实体（进程、主机、容器等）。

| 文档 | 说明 |
|------|------|
| [resource/README.md](resource/README.md) | Resource 概述：属性集合与合并规则 |
| [resource/sdk.md](resource/sdk.md) | Resource SDK：检测、合并、环境变量配置规范 |

---

## 配置 Configuration

SDK 和 Collector 的标准化配置机制。

| 文档 | 说明 |
|------|------|
| [configuration/README.md](configuration/README.md) | 配置规范概述：文件格式、环境变量、程序化配置 |

---

## 协议 Protocol / OTLP

OpenTelemetry Protocol，遥测数据的标准传输格式。

| 文档 | 说明 |
|------|------|
| [protocol/README.md](protocol/README.md) | OTLP 概述与协议选择指南 |
| [protocol/otlp.md](protocol/otlp.md) | OTLP 规范正文：gRPC、HTTP/protobuf、HTTP/JSON 编码 |
| [protocol/design-goals.md](protocol/design-goals.md) | OTLP 设计目标与权衡说明 |
| [protocol/exporter.md](protocol/exporter.md) | OTLP Exporter 行为规范：重试、压缩、认证 |
| [protocol/file-exporter.md](protocol/file-exporter.md) | 文件导出器规范，用于本地持久化遥测数据 |
| [protocol/requirements.md](protocol/requirements.md) | OTLP 实现方的合规要求 |

---

## 兼容性 Compatibility

OpenTelemetry 与其他可观测性框架的互操作规范。

| 文档 | 说明 |
|------|------|
| [compatibility/opencensus.md](compatibility/opencensus.md) | 与 OpenCensus 的互操作：shim 层设计与迁移指南 |
| [compatibility/opentracing.md](compatibility/opentracing.md) | 与 OpenTracing 的互操作：Bridge API 规范 |
| [compatibility/prometheus-openmetrics.md](compatibility/prometheus-openmetrics.md) | 与 Prometheus / OpenMetrics 的数据模型映射 |
| [compatibility/logging-trace-context.md](compatibility/logging-trace-context.md) | 日志框架与 Trace Context 的关联注入规范 |

---

## 性能画像 Profiles

持续性能画像（Continuous Profiling）信号，目前处于开发阶段。

| 文档 | 说明 |
|------|------|
| [profiles/README.md](profiles/README.md) | Profiles 信号概述与数据模型规划 |

---

## 语义约定 Semantic Conventions

标准化属性命名，确保跨语言跨实现的一致性。

| 文档 | 说明 |
|------|------|
| [semantic-conventions/README.md](semantic-conventions/README.md) | 语义约定概述，说明命名规则与版本管理（详细约定见独立仓库） |

---

## 规范阅读路径

以下路径适合系统性学习 OpenTelemetry 规范，按依赖关系由浅入深排列。

### 路径一：快速入门（理解核心概念）

1. [overview.md](overview.md) — 建立整体架构认知
2. [glossary.md](glossary.md) — 掌握核心术语
3. [document-status.md](document-status.md) — 了解规范成熟度体系
4. [principles/versioning-and-stability.md](principles/versioning-and-stability.md) — 理解稳定性承诺
5. [context/README.md](context/README.md) — 理解跨进程传播基础

### 路径二：追踪信号深入

1. [context/README.md](context/README.md) → [context/api-propagators.md](context/api-propagators.md)
2. [baggage/README.md](baggage/README.md) → [baggage/api.md](baggage/api.md)
3. [trace/api.md](trace/api.md) — 掌握 Span、TracerProvider 接口
4. [trace/sdk.md](trace/sdk.md) — 理解 Sampler、SpanProcessor 流水线
5. [trace/exceptions.md](trace/exceptions.md) — 规范化异常记录
6. [trace/tracestate-handling.md](trace/tracestate-handling.md)
7. [protocol/otlp.md](protocol/otlp.md) — 理解数据如何传输

### 路径三：指标信号深入

1. [metrics/data-model.md](metrics/data-model.md) — 先理解数据模型
2. [metrics/api.md](metrics/api.md) — 掌握 Instrument 类型与使用方式
3. [metrics/metric-requirement-level.md](metrics/metric-requirement-level.md)
4. [metrics/supplementary-guidelines.md](metrics/supplementary-guidelines.md)
5. [compatibility/prometheus-openmetrics.md](compatibility/prometheus-openmetrics.md) — 与 Prometheus 生态集成

### 路径四：日志信号深入

1. [logs/data-model.md](logs/data-model.md) — 先理解数据模型
2. [logs/api.md](logs/api.md) — 掌握 Logger、LogRecord 接口
3. [logs/sdk.md](logs/sdk.md) — 理解 LogRecordProcessor 流水线
4. [logs/supplementary-guidelines.md](logs/supplementary-guidelines.md) — 桥接已有日志库
5. [compatibility/logging-trace-context.md](compatibility/logging-trace-context.md)

### 路径五：平台/SDK 实现者

1. [principles/specification-principles.md](principles/specification-principles.md)
2. [principles/library-guidelines.md](principles/library-guidelines.md) → [principles/library-layout.md](principles/library-layout.md)
3. [principles/error-handling.md](principles/error-handling.md) → [principles/performance.md](principles/performance.md)
4. [resource/README.md](resource/README.md) → [resource/sdk.md](resource/sdk.md)
5. [configuration/README.md](configuration/README.md)
6. [protocol/exporter.md](protocol/exporter.md) → [protocol/requirements.md](protocol/requirements.md)
7. [self-observability/README.md](self-observability/README.md)

### 路径六：迁移与兼容

1. [compatibility/opentracing.md](compatibility/opentracing.md) — 从 OpenTracing 迁移
2. [compatibility/opencensus.md](compatibility/opencensus.md) — 从 OpenCensus 迁移
3. [principles/upgrading.md](principles/upgrading.md)

---

## 规范级别说明

OpenTelemetry 规范遵循 [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) 定义的关键词语义，用于精确表达实现要求的强制程度。

| 关键词 | 含义 |
|--------|------|
| **MUST** / **REQUIRED** / **SHALL** | 绝对要求。实现方必须满足，否则视为不合规。 |
| **MUST NOT** / **SHALL NOT** | 绝对禁止。实现方不得执行此行为。 |
| **SHOULD** / **RECOMMENDED** | 强烈建议。在特定场景下可有充分理由偏离，但需权衡影响。 |
| **SHOULD NOT** / **NOT RECOMMENDED** | 强烈不建议。在特定场景下可有充分理由执行，但需权衡影响。 |
| **MAY** / **OPTIONAL** | 可选行为。实现方可自由选择是否实现，互操作时需注意对端可能不支持。 |

**文档成熟度**影响规范强制程度，详见 [document-status.md](document-status.md)：

- **Stable**：规范已冻结，MUST 级别要求在主版本内不得变更。
- **Experimental**：规范仍在演进，MUST 级别要求可能在次版本中调整，使用前需关注变更日志。
- **Deprecated**：已被更新规范取代，不建议新实现依赖。

> 注：语义约定（Semantic Conventions）独立维护于 [opentelemetry-specification/semantic-conventions](https://github.com/open-telemetry/semantic-conventions) 仓库，其稳定性状态独立于核心规范。