# OpenTelemetry 完整文档索引

本目录包含 OpenTelemetry 的完整中文文档，涵盖核心概念、Collector 配置、多语言 SDK、平台集成以及零代码接入方案。文档按主题分模块组织，便于按需查阅或系统学习。

---

## 目录结构总览

```
otel/
├── what-is-opentelemetry.md        # OpenTelemetry 简介
├── getting-started.md              # 快速入门
├── concepts/                       # 核心概念
├── collector/                      # Collector 组件
├── languages/                      # 各语言 SDK
├── platforms/                      # 平台集成
├── zero-code/                      # 零代码接入
└── compatibility/                  # 兼容性说明
```

---

## 完整文档索引

### 入门文档

| 文件 | 说明 |
|------|------|
| [什么是 OpenTelemetry](what-is-opentelemetry.md) | OpenTelemetry 项目概述、目标与核心价值 |
| [快速入门](getting-started.md) | 从零开始接入 OpenTelemetry 的最短路径 |

---

### 核心概念 (`concepts/`)

| 文件 | 说明 |
|------|------|
| [可观测性入门](concepts/observability-primer.md) | 可观测性（Observability）的基本理念与三大支柱 |
| [Context 传播](concepts/context-propagation.md) | Context Propagation 的工作原理与跨服务追踪 |
| [Instrumentation 插桩](concepts/instrumentation.md) | 手动与自动插桩的方式与适用场景 |
| [组件架构](concepts/components.md) | OpenTelemetry 各组件的关系与职责 |
| [语义约定](concepts/semantic-conventions.md) | Semantic Conventions：属性命名规范与标准化 |
| [Resources 资源](concepts/resources.md) | Resource 的定义、常用属性及最佳实践 |
| [Instrumentation Scope](concepts/instrumentation-scope.md) | Instrumentation Scope 的作用与配置 |
| [采样](concepts/sampling.md) | Sampling 策略：Head Sampling 与 Tail Sampling |
| [发行版](concepts/distributions.md) | OpenTelemetry Distributions 的概念与使用 |
| [术语表](concepts/glossary.md) | OpenTelemetry 核心术语中英文对照 |

#### 信号类型 (`concepts/signals/`)

| 文件 | 说明 |
|------|------|
| [Signals 概览](concepts/signals/README.md) | 三大可观测性信号的整体介绍 |
| [Traces 链路追踪](concepts/signals/traces.md) | Trace、Span、Span Context 的结构与使用 |
| [Metrics 指标](concepts/signals/metrics.md) | Instrument 类型、聚合方式与导出配置 |
| [Logs 日志](concepts/signals/logs.md) | Log Record 结构、Bridge API 与现有日志框架集成 |
| [Baggage](concepts/signals/baggage.md) | Baggage 的传播机制与使用注意事项 |

---

### Collector (`collector/`)

| 文件 | 说明 |
|------|------|
| [Collector 概览](collector/README.md) | OpenTelemetry Collector 的定位与部署模式 |
| [架构设计](collector/architecture.md) | Receiver / Processor / Exporter 流水线架构 |
| [配置参考](collector/configuration.md) | Collector 完整配置文件结构与字段说明 |

> 注：`collector/` 目录下还包含其他扩展文档，请参阅该目录下的 `README.md` 获取完整列表。

---

### 语言 SDK (`languages/`)

#### SDK 通用配置

| 文件 | 说明 |
|------|------|
| [SDK 配置](languages/sdk-configuration.md) | 环境变量与编程方式配置 OpenTelemetry SDK 的通用规范 |

#### Go SDK (`languages/go/`)

| 文件 | 说明 |
|------|------|
| [快速入门](languages/go/getting-started.md) | Go 应用接入 OpenTelemetry 的最短路径 |
| [手动插桩](languages/go/instrumentation.md) | 在 Go 代码中创建 Trace、Metric 和 Log 的方法 |
| [库插桩](languages/go/libraries.md) | 使用社区提供的 Go Instrumentation 库 |
| [Exporters](languages/go/exporters.md) | Go SDK 支持的 Exporter 配置与选择 |

#### Python SDK (`languages/python/`)

| 文件 | 说明 |
|------|------|
| [快速入门](languages/python/getting-started.md) | Python 应用接入 OpenTelemetry 的最短路径 |
| [手动插桩](languages/python/instrumentation.md) | 在 Python 代码中创建 Trace、Metric 和 Log 的方法 |
| [库插桩](languages/python/libraries.md) | 使用社区提供的 Python Instrumentation 库 |
| [Exporters](languages/python/exporters.md) | Python SDK 支持的 Exporter 配置与选择 |

#### Java SDK (`languages/java/`)

| 文件 | 说明 |
|------|------|
| [快速入门](languages/java/getting-started.md) | Java 应用接入 OpenTelemetry 的最短路径 |
| [手动插桩](languages/java/instrumentation.md) | 在 Java 代码中创建 Trace、Metric 和 Log 的方法 |
| [自动插桩](languages/java/automatic.md) | Java Agent 自动插桩的配置与高级用法 |
| [Exporters](languages/java/exporters.md) | Java SDK 支持的 Exporter 配置与选择 |

#### JavaScript / Node.js SDK (`languages/js/`)

| 文件 | 说明 |
|------|------|
| [快速入门](languages/js/getting-started.md) | JavaScript/Node.js 应用接入 OpenTelemetry 的最短路径 |
| [手动插桩](languages/js/instrumentation.md) | 在 JS/TS 代码中创建 Trace、Metric 和 Log 的方法 |
| [库插桩](languages/js/libraries.md) | 使用社区提供的 JS Instrumentation 库 |
| [Exporters](languages/js/exporters.md) | JS SDK 支持的 Exporter 配置与选择 |

---

### 平台集成 (`platforms/`)

#### Kubernetes (`platforms/kubernetes/`)

| 文件 | 说明 |
|------|------|
| [Kubernetes 概览](platforms/kubernetes/README.md) | OpenTelemetry 在 Kubernetes 环境中的部署方案总览 |
| [Operator](platforms/kubernetes/operator.md) | OpenTelemetry Operator 的安装与 CRD 配置 |
| [Helm Chart](platforms/kubernetes/helm.md) | 使用 Helm 部署 Collector 的配置参考 |

#### 函数计算

| 文件 | 说明 |
|------|------|
| [FaaS 集成](platforms/faas.md) | 在 AWS Lambda、Azure Functions 等 FaaS 平台中使用 OpenTelemetry |

---

### 零代码接入 (`zero-code/`)

| 文件 | 说明 |
|------|------|
| [零代码接入概览](zero-code/README.md) | 无需修改业务代码即可接入 OpenTelemetry 的方案与支持语言 |

---

### 兼容性 (`compatibility/`)

| 文件 | 说明 |
|------|------|
| [兼容性说明](compatibility/README.md) | OpenTelemetry 与各厂商后端（Jaeger、Prometheus、Zipkin 等）的兼容性矩阵 |

---

## 学习路径

以下推荐阅读顺序适合首次接触 OpenTelemetry 的读者，从概念理解到实际落地逐步深入。

### 第一阶段：建立概念认知（必读）

1. [什么是 OpenTelemetry](what-is-opentelemetry.md) — 了解项目定位与解决的问题
2. [可观测性入门](concepts/observability-primer.md) — 理解 Observability 的核心理念
3. [Signals 概览](concepts/signals/README.md) — 认识 Traces、Metrics、Logs 三大信号
4. [组件架构](concepts/components.md) — 了解 SDK、API、Collector 的职责划分

### 第二阶段：动手实践（选择你的语言）

5. [快速入门](getting-started.md) — 完成第一个端到端示例
6. 选择对应语言的 **快速入门** 文档（Go / Python / Java / JavaScript）
7. [SDK 配置](languages/sdk-configuration.md) — 掌握通过环境变量配置 SDK 的方法

### 第三阶段：深入信号细节

8. [Traces 链路追踪](concepts/signals/traces.md) — 深入理解 Span 的结构与生命周期
9. [Metrics 指标](concepts/signals/metrics.md) — 掌握各类 Instrument 的选择与聚合
10. [Logs 日志](concepts/signals/logs.md) — 了解 Log Bridge API 与现有日志框架的集成方式
11. [Context 传播](concepts/context-propagation.md) — 理解跨服务追踪的核心机制

### 第四阶段：生产环境部署

12. [Collector 概览](collector/README.md) — 了解为何需要 Collector 及其部署模式
13. [Collector 架构](collector/architecture.md) — 掌握 Pipeline 的设计与调优
14. [Collector 配置](collector/configuration.md) — 完整配置参考
15. [采样策略](concepts/sampling.md) — 控制数据量与成本的关键配置

### 第五阶段：进阶与扩展

16. [语义约定](concepts/semantic-conventions.md) — 规范化属性命名，确保跨工具互通
17. [Resources 资源](concepts/resources.md) — 正确标识服务实例的元数据
18. [Kubernetes 集成](platforms/kubernetes/README.md) — 容器化环境的最佳实践
19. [零代码接入](zero-code/README.md) — 无侵入接入已有服务的方案
20. [兼容性说明](compatibility/README.md) — 与现有监控栈的集成方案

---

> 如需查阅特定术语，请参阅 [术语表](concepts/glossary.md)。
> 如需了解 OpenTelemetry 与各厂商工具的兼容情况，请参阅 [兼容性说明](compatibility/README.md)。