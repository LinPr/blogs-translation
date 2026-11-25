# 库设计指南

> 原文: https://opentelemetry.io/docs/specs/otel/library-guidelines/

## 目录

1. [概述](#概述)
2. [要求](#要求)
3. [通用设计原则](#通用设计原则)
   - [客户端架构概览](#客户端架构概览)
   - [库开发者与应用开发者的使用模式](#库开发者与应用开发者的使用模式)
4. [API 与最小化实现](#api-与最小化实现)
5. [SDK 实现](#sdk-实现)
   - [协议导出器（Protocol Exporters）](#协议导出器protocol-exporters)
   - [资源检测（Resource Detection）](#资源检测resource-detection)
6. [替代实现](#替代实现)
7. [版本标记](#版本标记)
8. [性能与阻塞](#性能与阻塞)
9. [并发与线程安全](#并发与线程安全)

---

## 概述

本文档为 OpenTelemetry 客户端作者提供设计原则参考。目标是确保所有受支持语言的 OpenTelemetry 客户端具备以下特性：

- **易于使用**：开箱即用，提供完整功能
- **跨语言统一**：在所有受支持语言中行为一致
- **灵活可扩展**：允许针对特定语言进行灵活调整，并支持实验性扩展

> **注意**：本规范仍在持续完善中。OpenTelemetry 客户端作者如有任何建议或疑问，欢迎通过 GitHub Issues 或 [Slack channel](https://cloud-native.slack.com/archives/C01N7PP1THC) 提出反馈。

在阅读本文档之前，建议先阅读 [overview.md](overview.md) 以了解 OpenTelemetry 的基础架构。

---

## 要求

OpenTelemetry 客户端的设计 MUST 满足以下核心要求：

### 要求 1：API 与实现的解耦

OpenTelemetry API **MUST** 定义明确，并与实现清晰解耦，以允许用户在不依赖具体实现的情况下使用 API。

这意味着用户可以仅依赖 API 包，而无需引入任何 SDK 实现，程序仍可正常编译和运行。

### 要求 2：第三方库仅依赖 API

第三方库（被最终应用程序使用的库）在使用 OpenTelemetry 进行埋点时，只能依赖 API 包，而不能依赖 SDK 实现包。这是因为第三方库无法预知最终应用程序会使用哪个 SDK。

**规范要求**：API 包和 SDK 包 **MUST** 作为独立的工件（artifacts）提供，不能捆绑发布。

### 要求 3：应用开发者对 SDK 的完全控制权

最终应用程序的开发者可以选择是否配置 SDK。即便应用程序依赖了已使用 OpenTelemetry 进行埋点的第三方库，应用开发者也可以选择不引入任何 OpenTelemetry 实现。

这种情况下，所有 OpenTelemetry API 调用必须退化为无操作（no-op），且对应用性能的影响 MUST 降至最低。

### 要求 4：SDK 中协议无关逻辑与协议相关逻辑的分离

SDK 的设计 MUST 将以下两类逻辑分离：

- **协议无关逻辑**（wire-protocol-independent logic）：例如批处理（batching）、标签丰富（tag enrichment）等
- **协议相关的遥测导出器**（protocol-specific telemetry exporters）：仅实现最小化功能

这种分离使导出器保持简单，并允许用户根据应用需求自行决定队列管理、重试、标签、批处理等行为。

### 要求 5：SDK 必须包含的内置导出器

SDK **MUST** 为以下信号类型包含相应的导出器：

| 信号类型 | 必需导出器 |
|---------|-----------|
| Logs、Metrics、Traces（所有信号） | OTLP 导出器 |
| Logs、Metrics、Traces（所有信号） | 标准输出/日志导出器（stdout/logging） |
| Logs、Metrics、Traces（所有信号） | 内存模拟导出器（in-memory mock exporter） |
| Metrics | Prometheus 导出器 |
| Traces | Zipkin 导出器 |

> **重要**：厂商特定的导出器（vendor-specific exporters）**SHOULD** 单独维护，不应包含在核心 SDK 中。

---

## 通用设计原则

### 客户端架构概览

OpenTelemetry 客户端由以下 4 类包（packages）组成：

```
┌─────────────────────────────────────────────────────────────┐
│                   OpenTelemetry 客户端                       │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  API 包      │  │  SDK 包      │  │ Semantic          │  │
│  │  (API        │  │  (SDK        │  │ Conventions 包    │  │
│  │  packages)   │  │  packages)   │  │                  │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │           Plugin/Contrib 包（插件包）                  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**4 类包的定义：**

1. **API 包**（API packages）：定义 OpenTelemetry API 接口和数据类型
2. **SDK 包**（SDK packages）：提供 API 的完整实现，包含遥测数据处理和导出逻辑
3. **Semantic Conventions 包**：定义标准化的语义约定（attribute 名称、值等）
4. **Plugin/Contrib 包**：第三方插件和扩展，包括额外的导出器、传播器（propagators）等

> **实现细节说明**：将 API 和 SDK 按信号类型（signal type）拆分成多个包属于实现细节，具体拆分方式可根据语言生态特性决定。参见 [glossary.md#packages](glossary.md#packages)。

### 库开发者与应用开发者的使用模式

**对于库开发者（Library Authors）：**

- 只能依赖 API 包，不能依赖 SDK 包
- 通过 API 调用来产生遥测数据（traces、metrics、logs）
- 不应假设任何特定的 SDK 实现会被最终用户使用

```
库代码 ──依赖──→ OpenTelemetry API 包
                      ↓ 调用
               产生遥测数据
```

**对于应用开发者（Application Developers）：**

- 负责控制 SDK 的安装和初始化
- 负责控制遥测数据的生成与导出
- 配置导出器（exporters）和插件（plugins），将数据发送到分析工具
- 即使不安装 SDK，应用程序依然可以正常编译和运行（API 调用退化为 no-op）

```
应用代码 ──依赖──→ OpenTelemetry API 包
                ──依赖──→ OpenTelemetry SDK 包（可选）
                ──配置──→ 导出器（OTLP、Zipkin 等）
                ──配置──→ 插件/传播器
```

---

## API 与最小化实现

OpenTelemetry API 包 **MUST** 是自完备的（self-sufficient）。当没有安装任何 SDK 时，应用程序依然可以：

- 正常编译
- 正常运行，不会产生错误或异常
- 所有 API 调用退化为无操作（no-op）

### 最小化实现的关键特性

#### 返回值有效性

最小化实现（即 no-op 实现）返回的值 **MUST** 是有效的，调用者 **MUST NOT** 需要对返回值进行额外的空值检查。

示例：

```
// 即使在没有 SDK 的情况下，createSpan() 也不应失败
// 且 MUST 返回一个有效的非空 Span 对象
Span span = tracer.createSpan("operation_name");
// span 保证非 null，可以安全调用其方法
span.end();
```

#### 性能要求

最小化实现对性能的影响 **MUST** 尽可能小。这对于那些被大量最终用户使用、但用户并不需要 OpenTelemetry 功能的框架和库尤为重要。

**设计原则**：即使应用程序不使用 OpenTelemetry，使用了 OpenTelemetry 埋点的库也不应为用户带来明显的性能损耗。

---

## SDK 实现

SDK 是一个可选的独立依赖项，通过语言特定的机制替代最小化 API 实现。

### SDK 的核心职责

SDK 将 API 调用转换为可供导出的遥测数据（telemetry data），具体包括：

- 采样决策（sampling decisions）
- 上下文传播（context propagation）
- 数据批处理（data batching）
- 标签丰富（attribute/tag enrichment）
- 数据导出（data export）

### Exporter 接口

SDK **MUST** 定义一个 `Exporter` 接口，协议特定的导出器必须实现该接口以将数据发送到后端。

参见 [trace/sdk.md#span-exporter](trace/sdk.md#span-exporter) 了解 Span Exporter 接口的详细定义。

### 协议导出器（Protocol Exporters）

#### 厂商导出器的职责

后端厂商（backend vendors）通过实现 `Exporter` 接口来支持其平台：

1. 实现 `Exporter` 接口
2. 将接收到的遥测数据序列化为厂商特定的格式
3. 将序列化后的数据发送到厂商后端

#### 设计哲学

**规范建议**：厂商 **SHOULD** 保持协议特定导出器的实现尽可能简单，复杂的功能（如队列管理、重试等）应通过使用 SDK 提供的辅助工具（SDK helpers）来实现，而不是在导出器内部重新实现。

**最终用户的灵活性**：用户可以根据其应用程序的实际需求，自主决定以下功能的实现方式：

- 队列管理（queuing）
- 重试机制（retrying）
- 标签添加（tagging）
- 批处理（batching）

这些功能 **SHOULD NOT** 被硬编码在导出器实现中。

#### 导出器库的命名约定

额外的 SDK 导出器库 **SHOULD** 遵循以下命名约定：

| 语言 | 命名格式 | 示例 |
|-----|---------|------|
| Python | `opentelemetry-exporter-{vendor_name}` | `opentelemetry-exporter-jaeger` |
| Java | `opentelemetry-exporter-{vendor_name}` | `opentelemetry-exporter-otlp` |
| JavaScript | `@opentelemetry/exporter-{vendor_name}` | `@opentelemetry/exporter-zipkin` |

所有额外的 SDK 导出器库名称 **MUST** 以 `OpenTelemetry` 和 `Exporter` 为前缀（根据各语言的命名惯例进行调整）。

### 资源检测（Resource Detection）

云厂商（cloud vendors）**SHOULD** 提供从运行环境中自动检测资源信息（resource information）的包。

**重要约束**：资源检测包 **MUST** 在 SDK 之外实现，不能包含在核心 SDK 中。

参见 [resource/sdk.md#detecting-resource-information-from-the-environment](./resource/sdk.md#detecting-resource-information-from-the-environment) 了解资源检测的详细规范。

---

## 替代实现

应用程序 **MAY** 使用替代的 OpenTelemetry 实现来替代官方 SDK。在开发替代实现之前，**SHOULD** 先评估 SDK 的扩展机制是否已能满足需求。

### 典型使用场景

**自动化测试（Automated Testing）**：

可以使用 Mock 实现将遥测数据存储在内存中，供测试代码检查和验证，例如：

```
// 使用 Mock 实现进行单元测试
InMemoryExporter exporter = new InMemoryExporter();
// 配置 tracer 使用内存导出器
TracerProvider provider = SdkTracerProvider.builder()
    .addSpanProcessor(SimpleSpanProcessor.create(exporter))
    .build();

// 执行被测代码
myService.doSomething();

// 验证产生了预期的遥测数据
List<SpanData> spans = exporter.getFinishedSpanItems();
assertThat(spans).hasSize(1);
assertThat(spans.get(0).getName()).isEqualTo("expected_operation");
```

> **注意**：Mock 测试也可以通过使用官方 SDK 配合 Mock Exporter 来实现，无需替换整个 SDK 实现。这是更推荐的做法。

---

## 版本标记

### 语义化版本控制（Semantic Versioning）

API 包和 SDK 包 **MUST** 使用语义化版本号（semantic version numbering），并且各自独立地进行版本管理。

**规范要求**：
- API 包 **MUST** 使用独立的版本号
- SDK 包 **MUST** 使用独立的版本号
- API 版本号和 SDK 版本号 **MUST** 各自独立，互不依赖

### 版本号的独立性

API 和 SDK 版本号 **MUST** 与 OpenTelemetry Specification 的版本号解耦。即：

```
OpenTelemetry Specification 版本 ≠ API 包版本 ≠ SDK 包版本
```

### 发布文档要求

每次发布 **MUST** 在发布说明中清晰注明：

1. 当前实现所对应的 **OpenTelemetry Specification 版本号**
2. API 与 SDK 之间的兼容性信息

**版本声明示例格式**：

```
SDK 0.3.4, use with API 0.1.0, implements OpenTelemetry Specification 0.1.0
```

该格式明确说明：
- SDK 的版本：`0.3.4`
- 兼容的 API 版本：`0.1.0`
- 实现的规范版本：OpenTelemetry Specification `0.1.0`

> **待解决问题（TODO）**：使用 OpenTelemetry 进行埋点的第三方库作者，应如何引导其终端用户了解 OpenTelemetry 的依赖关系和版本兼容性？该问题仍在讨论中。

---

## 性能与阻塞

性能期望、实现策略及负载下的行为文档要求，参见独立的性能规范文档：

- [performance.md](performance.md)

该文档涵盖：
- API 实现的性能期望（performance expectations for API implementations）
- 满足性能期望的策略（strategies for meeting expectations）
- 负载下行为的文档要求（documentation requirements for behavior under load）

---

## 并发与线程安全

并发安全要求及相应的文档规范，参见各信号类型对应的 API/SDK 规范：

| 规范文档 | 并发要求 |
|---------|---------|
| [metrics/api.md#concurrency-requirements](./metrics/api.md#concurrency-requirements) | Metrics API 并发要求 |
| [metrics/sdk.md#concurrency-requirements](./metrics/sdk.md#concurrency-requirements) | Metrics SDK 并发要求 |
| [trace/api.md#concurrency-requirements](./trace/api.md#concurrency-requirements) | Tracing API 并发要求 |

每个 API 和 SDK 规范都包含其特定的并发安全要求和线程安全保证的文档说明。

---

## 参考链接

| 资源 | 说明 |
|-----|------|
| [OpenTelemetry 规范索引](https://opentelemetry.io/docs/specs/otel/) | 规范总目录 |
| [overview.md](overview.md) | 基础架构概览（建议优先阅读） |
| [glossary.md#packages](glossary.md#packages) | 包（packages）术语定义 |
| [trace/sdk.md#span-exporter](trace/sdk.md#span-exporter) | Span Exporter 接口定义 |
| [resource/sdk.md](./resource/sdk.md#detecting-resource-information-from-the-environment) | 资源检测规范 |
| [performance.md](performance.md) | 性能与阻塞规范 |
| [metrics/api.md](./metrics/api.md#concurrency-requirements) | Metrics API 规范 |
| [metrics/sdk.md](./metrics/sdk.md#concurrency-requirements) | Metrics SDK 规范 |
| [trace/api.md](./trace/api.md#concurrency-requirements) | Tracing API 规范 |
| [Slack #otel-client-development](https://cloud-native.slack.com/archives/C01N7PP1THC) | OpenTelemetry 客户端开发讨论频道 |
