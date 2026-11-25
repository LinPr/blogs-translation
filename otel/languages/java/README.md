# Java SDK 概览

> 原文: https://opentelemetry.io/docs/languages/java/

OpenTelemetry Java 用于生成和采集遥测数据（指标、日志和链路追踪）。三个核心信号均已达到稳定（Stable）状态：

| 信号 | 状态 |
|------|------|
| 链路追踪（Traces） | 稳定 |
| 指标（Metrics） | 稳定 |
| 日志（Logs） | 稳定 |

发布记录可在 GitHub 仓库 [open-telemetry/opentelemetry-java/releases](https://github.com/open-telemetry/opentelemetry-java/releases) 中查看。

---

## 文档章节

- [Java 生态介绍](#java-生态介绍) — Java 生态系统在 OpenTelemetry 中的概述
- [快速开始](#快速开始) — 5 分钟内完成 instrumentation 配置
- [仪器生态系统](#仪器生态系统) — 可用的 instrumentation 选项
- [API 指南](#api-指南) — 通过 API 记录遥测数据
- [SDK 指南](#sdk-指南) — 使用 SDK 管理遥测数据
- [配置参考](#配置参考) — SDK 配置参考文档
- [JMX 指标](#jmx-指标) — 从 JMX MBeans 采集指标
- [示例](#示例) — 实用代码示例
- [Registry（注册表）](https://opentelemetry.io/ecosystem/registry/?language=java) — 库、导出器及相关组件目录

---

## Java 生态介绍

> 原文: https://opentelemetry.io/docs/languages/java/intro/

OpenTelemetry Java 由三个主要层次构成：**API**、**SDK** 和 **Instrumentation**。

### 架构层次

- **API**：面向库和应用开发者，具有强向后兼容保证、零传递依赖，支持 Java 8+
- **SDK**：API 的参考实现，负责遥测数据的处理和导出
- **Instrumentation**：包含以下几类：
  - 零代码 Java Agent
  - Spring Boot Starter
  - 库级 instrumentation
  - 原生 instrumentation
  - 手动 instrumentation
  - Shims（桥接垫片）

### 关键仓库与版本

| 仓库 | 当前版本 |
|------|---------|
| [opentelemetry-java](https://github.com/open-telemetry/opentelemetry-java)（核心 API/SDK） | `1.64.0` |
| [opentelemetry-java-instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation) | `2.30.0` |
| [opentelemetry-java-contrib](https://github.com/open-telemetry/opentelemetry-java-contrib) | `1.59.0` |
| [semantic-conventions-java](https://github.com/open-telemetry/semantic-conventions-java) | `1.43.0` |

各仓库按依赖顺序每月发布：先发布核心，再发布 instrumentation，最后发布 contrib。

### 依赖管理（BOM）

项目发布了层级化的 BOM（Bill of Materials），建议只引入一个 BOM，不推荐同时添加多个 BOM 的依赖，这会导致依赖版本解析的不确定性。

- 核心稳定 BOM：`io.opentelemetry:opentelemetry-bom:1.64.0`
- 完整 instrumentation BOM：`io.opentelemetry.instrumentation:opentelemetry-instrumentation-bom:2.30.0`

---

## 快速开始

> 原文: https://opentelemetry.io/docs/languages/java/getting-started/

### 前提条件

- Java JDK 17+
- Gradle

### 示例应用

示例为一个 Spring Boot 骰子滚动应用，包含 `/rolldice` 接口。

**构建结构：**
- `build.gradle.kts`
- `DiceApplication.java`
- `RollController.java`

### 使用 Java Agent 进行零代码 Instrumentation

下载 `opentelemetry-javaagent.jar`，然后以如下方式启动应用：

```bash
export JAVA_TOOL_OPTIONS="-javaagent:opentelemetry-javaagent.jar"
export OTEL_TRACES_EXPORTER=console
export OTEL_METRICS_EXPORTER=console
export OTEL_LOGS_EXPORTER=console
export OTEL_METRIC_EXPORT_INTERVAL=15000

java -jar build/libs/java-simple.jar
```

通过 curl 发送请求后，控制台输出的链路示例：
- Span 名称：`GET /rolldice`，包含 HTTP 属性
- 关闭时导出约 19 个 JVM 指标，如 `process.runtime.jvm.buffer.limit`

### 后续步骤

- 尝试其他导出器
- 在自己的应用上使用零代码 instrumentation
- 使用注解进行轻量级自定义
- 手动 instrumentation
- 探索 [OpenTelemetry Demo 项目](https://opentelemetry.io/docs/demo/)

---

## 仪器生态系统

> 原文: https://opentelemetry.io/docs/languages/java/instrumentation/

Instrumentation 通过 [API](https://opentelemetry.io/docs/languages/java/api/) 记录遥测数据。SDK 是 API 的内置参考实现，经过配置后可处理并导出 API 调用产生的遥测数据。

> **推荐**：建议从 [Java Agent](#零代码java-agent) 开始，它安装简单，能自动检测并安装大量库的 instrumentation。

### Instrumentation 分类

| 类型 | 说明 |
|------|------|
| **零代码：Java Agent** | 通过动态操纵字节码实现自动 instrumentation |
| **零代码：Spring Boot Starter** | 利用 Spring 自动配置安装库的 instrumentation |
| **库级 Instrumentation** | 包装或使用扩展点，需用户安装和/或适配 |
| **原生 Instrumentation** | 直接内置于库或框架中 |
| **手动 Instrumentation** | 由应用开发者编写，通常特定于应用领域 |
| **Shims（垫片）** | 将一个可观测性库的数据桥接到 OpenTelemetry |

源码仓库：[opentelemetry-java-instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation)

### 零代码：Java Agent

Java Agent 通过动态操纵应用字节码实现自动 instrumentation。

- 支持的库列表见 [supported-libraries](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/docs/supported-libraries.md) 中"自动 instrumentation 版本"列
- 详细文档：[Java Agent 文档](/docs/zero-code/java/agent/)

### 零代码：Spring Boot Starter

利用 Spring 自动配置安装库 instrumentation 的零代码自动 instrumentation。

- 详细文档：[Spring Boot Starter 文档](/docs/zero-code/java/spring-boot-starter/)

### 库级 Instrumentation

通过包装或使用扩展点对库进行 instrumentation，需用户安装和/或适配库的使用方式。

- 库 instrumentation 列表见 [supported-libraries](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/docs/supported-libraries.md) 中"独立库 instrumentation"列

### 原生 Instrumentation

原生 instrumentation 直接内置于库或框架中。OpenTelemetry 鼓励库作者使用 API 添加原生 instrumentation。

与 Java Agent 的交互方式：Java Agent 启动时初始化 `OpenTelemetry` 实例并安装零代码 instrumentation。添加原生 instrumentation 的库应允许用户自定义所使用的 `OpenTelemetry` 实例，但应自动使用 Java Agent 初始化的实例（如存在），参见 [GlobalOpenTelemetry](#globalopentelemetry)。

已知原生 instrumentation 示例：
- [Elasticsearch Java API Client](https://www.elastic.co/docs/reference/elasticsearch/clients/java/setup/opentelemetry)
- [Quarkus](https://quarkus.io/guides/opentelemetry)

### 手动 Instrumentation

由应用开发者编写，通常特定于应用领域。

与 Java Agent 的交互方式：Java Agent 启动时初始化 `OpenTelemetry` 实例，并通过 `GlobalOpenTelemetry` 供手动 instrumentation 使用。手动 instrumentation 应能检测 Java Agent 是否存在并自动使用其初始化的实例，同时也能设置备用 `OpenTelemetry` 实例。

### Shims（垫片）

垫片将一个可观测性库的数据桥接到 OpenTelemetry。

| 描述 | 文档 | 信号 | 构件 |
|------|------|------|------|
| OpenTracing → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java/tree/main/opentracing-shim) | 追踪 | `io.opentelemetry:opentelemetry-opentracing-shim:1.64.0` |
| OpenCensus → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java/tree/main/opencensus-shim) | 追踪、指标 | `io.opentelemetry:opentelemetry-opencensus-shim:1.64.0-alpha` |
| Micrometer → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/micrometer/micrometer-1.5/library) | 指标 | `io.opentelemetry.instrumentation:opentelemetry-micrometer-1.5:2.30.0-alpha` |
| JMX → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/instrumentation/jmx-metrics/README.md) | 指标 | `io.opentelemetry.instrumentation:opentelemetry-jmx-metrics:2.30.0-alpha` |
| OpenTelemetry → Prometheus SimpleClient | [README](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/prometheus-client-bridge) | 指标 | `io.opentelemetry.contrib:opentelemetry-prometheus-client-bridge:1.59.0-alpha` |
| OpenTelemetry → Prometheus PrometheusRegistry | [Javadoc](https://www.javadoc.io/doc/io.opentelemetry/opentelemetry-exporter-prometheus/latest/io/opentelemetry/exporter/prometheus/PrometheusMetricReader.html) | 指标 | `io.opentelemetry:opentelemetry-exporter-prometheus:1.64.0-alpha` |
| OpenTelemetry → Micrometer | [README](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/micrometer-meter-provider) | 指标 | `io.opentelemetry.contrib:opentelemetry-micrometer-meter-provider:1.59.0-alpha` |
| Log4j → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/log4j/log4j-appender-2.17/library) | 日志 | `io.opentelemetry.instrumentation:opentelemetry-log4j-appender-2.17:2.30.0-alpha` |
| Logback → OpenTelemetry | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/logback/logback-appender-1.0/library) | 日志 | `io.opentelemetry.instrumentation:opentelemetry-logback-appender-1.0:2.30.0-alpha` |
| OpenTelemetry 上下文 → Log4j | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/log4j/log4j-context-data/log4j-context-data-2.17/library-autoconfigure) | 上下文 | `io.opentelemetry.instrumentation:opentelemetry-log4j-context-data-2.17-autoconfigure:2.30.0-alpha` |
| OpenTelemetry 上下文 → Logback | [README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/logback/logback-mdc-1.0/library) | 上下文 | `io.opentelemetry.instrumentation:opentelemetry-logback-mdc-1.0:2.30.0-alpha` |

### 上下文传播

OpenTelemetry 各信号通过追踪上下文相互关联：

- **Span** 通过父子关系和链接与其他 Span 关联
- **指标** 通过 [Exemplar](/docs/specs/otel/metrics/data-model/#exemplars) 与 Span 关联
- **日志** 通过在日志记录上标记追踪上下文与 Span 关联

追踪上下文必须在应用内部（跨函数调用和线程）及应用边界间传播，[Context API](#context-api) 为此提供支持。

Instrumentation 编写规范：
- 表示应用入口点的库（HTTP 服务器、消息消费者等）应从传入消息中**提取上下文**
- 表示应用出口点的库（HTTP 客户端、消息生产者等）应向传出消息中**注入上下文**
- 库应隐式或显式地通过调用栈和跨线程传递 `Context`

### 语义约定

[语义约定](/docs/specs/semconv/) 定义了标准操作的遥测数据生成规范，包括 Span 名称、Span 类型、指标工具、指标单位、指标类型以及属性键值和要求级别。

编写 instrumentation 时应参考并遵循适用于该领域的语义约定。OpenTelemetry Java 发布了包含属性键和值常量的构件以辅助遵循语义约定。

### 日志 Instrumentation

`LoggerProvider` / `Logger` API 代表 [Log Bridge API](/docs/specs/otel/logs/api/)，用于编写日志追加器，将通过其他日志 API/框架（Log4j、SLF4J、Logback 等）记录的日志桥接到 OpenTelemetry，**不**用于替代这些框架。

消费日志 instrumentation 有两种典型工作流：

**1. 直接发送到采集器（Direct to Collector）**

日志通过网络协议（如 OTLP）直接从应用发送到采集器。设置简单，无需额外日志转发组件，支持输出结构化日志。

步骤：
1. 安装合适的日志追加器（Shim）
2. 配置 OpenTelemetry 日志 SDK，将日志记录导出到目标

示例：[Log Appender example](https://github.com/open-telemetry/opentelemetry-java-docs/tree/main/log-appender)

**2. 通过文件或标准输出（Via File or Stdout）**

日志写入文件或标准输出，由另一个组件（如 FluentBit）读取、解析并转发。适用于不允许额外网络开销的场景。

通过安装 Shim 将 OpenTelemetry 上下文桥接到日志框架，可实现日志与追踪的关联。

端到端示例：[Java examples 仓库](https://github.com/open-telemetry/opentelemetry-java-examples/blob/main/logging-k8s-stdout-otlp-json/README.md)

---

## API 指南

> 原文: https://opentelemetry.io/docs/languages/java/api/

API 是一组用于记录遥测数据的类和接口，涵盖追踪、指标和日志三个核心可观测性信号。SDK 是其内置参考实现。

API 具有**强向后兼容保证、零传递依赖，支持 Java 8+**。

### Context API

构件：`io.opentelemetry:opentelemetry-api-context:1.64.0`

Kotlin 扩展：`io.opentelemetry:opentelemetry-extension-kotlin:1.64.0`

#### Context

不可变的键值集合，用于：
- 存储当前活跃的 Span
- 通过 Exemplar 将指标测量值与 Span 关联
- 将日志记录与 Span 关联

关键用法：
- `Context.current()` — 访问当前上下文
- `context.makeCurrent()` — 在 try-with-resources 作用域内设置当前上下文
- 提供包装 `ExecutorService`、`Runnable`、`Callable`、`Consumer`、`Supplier`、`Function` 等的工具

#### ContextStorage

存储和检索当前 `Context`，默认使用线程本地（Thread Local）存储实现。

#### ContextPropagators

传播器容器，用于在应用边界（如出站/入站 HTTP 请求）之间注入/提取 `Context`。使用 `TextMapPropagator`，默认包含 W3C Trace Context 和 W3C Baggage 传播器。

### OpenTelemetry API

构件：`io.opentelemetry:opentelemetry-api:1.64.0`

#### Scope（作用域）

由 `(name, version, schemaUrl)` 三元组标识。最佳实践是使用包名/类名作为 scope 名称，使用库版本作为 scope 版本，并在所有信号间使用相同的 scope。

#### Attributes

用于 Span、Span 事件、Span 链接、指标测量值和日志记录的键值集合。

- 使用预分配的 `AttributeKey` 常量以避免额外内存分配
- 支持类型：`string`、`boolean`、`long`、`double` 及其数组类型
- `AttributesBuilder` 提供链式构造和过滤功能

#### OpenTelemetry

持有 `TracerProvider`、`MeterProvider`、`LoggerProvider`、`ContextPropagators`。Spring Boot 用户可以将其作为 Bean 注入。

#### GlobalOpenTelemetry

全局单例 `OpenTelemetry`：
- `get()` 始终返回相同的实例
- 在 `get()` 后调用 `set()` 会抛出异常
- 原生 instrumentation 使用 `GlobalOpenTelemetry.getOrNoop()`（无副作用）
- 手动 instrumentation 先检查 `GlobalOpenTelemetry.isSet()`，若未设置则通过 `AutoConfiguredOpenTelemetrySdk.initialize()` 初始化 SDK

### TracerProvider → Tracer → Span

`TracerProvider` 按 scope 提供 `Tracer` 实例；`Tracer` 通过 `SpanBuilder` 创建 Span。

`SpanBuilder` 主要配置项：名称、`SpanKind`、属性、父上下文、链接。

启动 Span 后的操作：
- `updateName()` — 更新名称
- `setAttribute()` — 设置属性
- `addLink()` — 添加链接
- `addEvent()` — 添加事件
- `recordException()` — 记录异常
- `setStatus()` — 设置状态
- `end()` — 结束 Span

**Span 父级关系**：默认使用 `Context.current()`。使用 `span.makeCurrent()` 在 try-with-resources 块内设置子 Span 上下文。跨服务传播使用 `W3CTraceContextPropagator`。

### MeterProvider → Meter → 仪器

`MeterProvider` 按 scope 提供 `Meter` 实例。

| 仪器 | 同步/异步 | 使用场景 | 默认聚合 |
|------|----------|---------|---------|
| Counter | 同步 | 单调递增值 | Sum（单调） |
| Async Counter | 异步 | 观测单调递增总和 | Sum（单调） |
| UpDownCounter | 同步 | 非单调值 | Sum（非单调） |
| Async UpDownCounter | 异步 | 观测非单调总和 | Sum（非单调） |
| Histogram | 同步 | 正值分布 | ExplicitBucketHistogram |
| Gauge | 同步 | 最新值，无空间再聚合 | LastValue |
| Async Gauge | 异步 | 观测最新值 | LastValue |

所有仪器使用 Builder 模式，需要名称，可选单位/描述，以及 `long` 或 `double` 值类型。异步仪器使用回调，可通过 `close()` 取消注册。

### LoggerProvider → Logger → LogRecordBuilder

> LoggerProvider/Logger 代表 **Log Bridge API**，用于桥接现有日志框架（Log4j、SLF4J、Logback），**不**用于替代这些框架。

`LogRecordBuilder` 主要方法：
- `setBody()` — 设置消息体（字符串或结构化 `Value`）
- `setSeverity()` — 设置严重级别
- `setTimestamp()` / `setObservedTimestamp()` — 设置时间戳
- `setAttribute()` / `setAllAttributes()` — 设置属性
- `setContext()` — 设置上下文
- `emit()` — 发送日志记录

### No-op 实现

`OpenTelemetry.noop()` 返回所有 API 组件的空操作实例，"设计为对性能无影响"，适用于未配置 SDK 时的默认情况。

### 语义属性

从语义约定生成的常量构件：

| 构件 | 版本 | 说明 |
|------|------|------|
| `io.opentelemetry.semconv:opentelemetry-semconv:1.43.0-alpha` | 稳定 | 稳定语义约定属性 |
| `io.opentelemetry.semconv:opentelemetry-semconv-incubating:1.43.0-alpha` | 孵化中 | 孵化语义约定属性 |

库不应将孵化构件作为运行时依赖项，以避免传递冲突风险。常量为 `AttributeKey<T>` 实例，可在任何接受属性的地方使用。

### Baggage

随分布式请求传播的字符串键值对集合，可用于丰富遥测数据。基于 `Context` 构建，通过 `W3CBaggagePropagator` 传播。

用法：
```java
Baggage.current().toBuilder().put("key", "value").build().makeCurrent();
```

### 孵化 API

构件：`io.opentelemetry:opentelemetry-api-incubator:1.64.0-alpha`

包含实验性的追踪、指标、日志和上下文 API，"在次版本发布中可能存在破坏性 API 变更"。库不应依赖此构件。

---

## SDK 指南

> 原文: https://opentelemetry.io/docs/languages/java/sdk/

SDK 是 OpenTelemetry API 的参考实现，负责遥测数据的处理和导出。

核心构件：`io.opentelemetry:opentelemetry-sdk:1.64.0`

四个顶层组件：

| 组件 | 职责 |
|------|------|
| `SdkTracerProvider` | 处理追踪遥测数据 |
| `SdkMeterProvider` | 处理指标遥测数据 |
| `SdkLoggerProvider` | 处理日志遥测数据 |
| `TextMapPropagator` | 跨进程边界传播上下文 |

这些组件统一由 `OpenTelemetrySdk` 持有，用于将完整配置的 Provider 传递给 instrumentation。

### SDK 插件扩展接口

当内置功能不足时，SDK 支持通过以下接口扩展：
`Sampler`、`SpanProcessor`、`SpanExporter`、`MetricReader`、`MetricExporter`、`LogRecordProcessor`、`LogRecordExporter`、`TextMapPropagator`

### OpenTelemetrySdk

通过 Builder 模式构建：

```java
OpenTelemetrySdk.builder()
    .setTracerProvider(...)
    .setMeterProvider(...)
    .setLoggerProvider(...)
    .setPropagators(...)
    .build();
```

### Resource（资源）

标识遥测来源的属性集合，应在三个 Provider 间共享。示例通过 `ServiceAttributes` 设置 `SERVICE_NAME`。在自动配置模式下，`ResourceProvider` 可贡献额外的上下文信息。

### SdkTracerProvider

配置项：Resource、Sampler、SpanProcessors、SpanExporters、SpanLimits

#### Sampler（采样器）

决定哪些 Span 被记录和采样。默认为 `ParentBased(root=AlwaysOn)`（100% 采样）。

内置采样器：

| 采样器 | 描述 |
|--------|------|
| `ParentBased` | 基于父 Span 的采样状态 |
| `AlwaysOn` / `AlwaysOff` | 采样全部 / 不采样 |
| `TraceIdRatioBased` | 可配置比例采样 |
| `JaegerRemoteSampler` | 远程服务器配置 |
| `LinksBasedSampler` | 基于 Span 链接 |
| `RuleBasedRoutingSampler` | 可配置规则 |
| `ConsistentSamplers` | 概率采样 |

自定义采样器实现 `shouldSample()` 方法，返回 `DROP`、`RECORD_ONLY` 或 `RECORD_AND_SAMPLE`。

#### SpanProcessor（Span 处理器）

在 Span 启动/结束时的回调，通常与导出器配对，也可用于数据丰富。

内置实现：

| 处理器 | 说明 |
|--------|------|
| `BatchSpanProcessor` | 批量处理（推荐生产使用） |
| `SimpleSpanProcessor` | 同步处理 |
| `BaggageSpanProcessor` | 将 Baggage 添加为 Span 属性 |
| `JfrSpanProcessor` | 发送至 JFR（Java Flight Recorder） |
| `StackTraceSpanProcessor` | 捕获异常堆栈信息 |
| `InferredSpansProcessor` | 从异步 profiling 推断 Span |

自定义实现需提供：`onStart()`、`onEnd()`、`isStartRequired()`、`isEndRequired()`、`shutdown()`、`forceFlush()`

#### SpanExporter（Span 导出器）

将 Span 导出到进程外，与 `SpanProcessor` 配合使用。

内置导出器：

| 导出器 | 说明 |
|--------|------|
| OTLP HTTP/gRPC | 标准 OTLP 导出 |
| `LoggingSpanExporter` | 日志输出（调试用） |
| `OtlpJsonLoggingSpanExporter` | JSON 格式日志输出 |
| `OtlpStdoutSpanExporter` | 标准输出（OTLP JSON） |
| `ZipkinSpanExporter` | Zipkin 格式 |
| `InterceptableSpanExporter` | 可拦截的委托导出器 |
| `KafkaSpanExporter` | Kafka 导出 |

自定义实现需提供：`export()`、`flush()`、`shutdown()`

#### SpanLimits（Span 限制）

约束 Span 数据大小：
- 最大属性数量
- 属性值最大长度
- 最大链接数 / 事件数
- 每个链接/事件的属性数量

### SdkMeterProvider

配置项：Resource、MetricReader(s)、MetricExporter(s)、Views

支持每个 Reader 的基数限制选择器，默认每个采集周期每个指标最多 2000 个唯一属性组合。

#### MetricReader（指标读取器）

读取聚合指标。

| 读取器 | 模式 |
|--------|------|
| `PeriodicMetricReader` | 推送（push） |
| `PrometheusHttpServer` | 拉取（pull/scrape） |

自定义读取器实现：`register()`、`forceFlush()`、`shutdown()`、`getAggregationTemporality()`、`getMemoryMode()`、`getDefaultAggregation()`

#### MetricExporter（指标导出器）

与 `PeriodicMetricReader` 配合使用。

内置导出器：OTLP HTTP/gRPC、`LoggingMetricExporter`、`OtlpJsonLoggingMetricExporter`、`OtlpStdoutMetricExporter`、`InterceptableMetricExporter`

#### Views（视图）

自定义指标流：
- 重命名指标
- 更改聚合方式（如直方图桶边界）
- 过滤属性键
- 设置基数限制
- 完全丢弃某指标

**重要**：多个匹配的视图不会合并，而是各自产生独立的指标流。建议使用精确的选择条件。

### SdkLoggerProvider

配置项：Resource、LogRecordProcessor(s)、LogRecordExporter(s)、LogLimits

#### LogRecordProcessor（日志记录处理器）

在日志发送时调用。

| 处理器 | 说明 |
|--------|------|
| `BatchLogRecordProcessor` | 批量处理 |
| `SimpleLogRecordProcessor` | 同步处理 |
| `EventToSpanEventBridge` | 将日志事件转换为 Span 事件 |

自定义实现使用 `onEmit()` 方法。

#### LogRecordExporter（日志记录导出器）

内置导出器：OTLP HTTP/gRPC、`SystemOutLogRecordExporter`、`OtlpJsonLoggingLogRecordExporter`、`OtlpStdoutLogRecordExporter`、`InterceptableLogRecordExporter`

**注意**：`OtlpJsonLoggingLogRecordExporter` 在 JUL → SLF4J → Logback → OTel Appender 的日志链中可能导致无限循环。

#### LogLimits（日志限制）

控制日志记录的最大属性数和属性值最大长度。

### TextMapPropagator（文本映射传播器）

以文本形式跨进程边界传播上下文。

内置传播器：

| 传播器 | 协议 |
|--------|------|
| `W3CTraceContextPropagator` | W3C Trace Context |
| `W3CBaggagePropagator` | W3C Baggage |
| `MultiTextMapPropagator` | 组合多个传播器 |
| `JaegerPropagator` | Jaeger |
| `B3Propagator` | B3 |
| `OtTracePropagator` | OpenTracing |
| `PassThroughPropagator` | 透传（无遥测） |
| `AwsXrayPropagator` / `AwsXrayLambdaPropagator` | AWS X-Ray |

自定义传播器实现：`fields()`、`inject()`、`extract()`

### 附录

#### 内部日志

SDK 组件通过 `java.util.logging`（JUL）使用全限定类名记录日志。所有 OTel 组件共享 `io.opentelemetry.*` 包前缀。可通过 JUL 属性按包或类调整日志级别，也可注册自定义过滤器/处理器。

#### OTLP 导出器

可用于三种信号，构件：`opentelemetry-exporter-otlp:1.64.0`

内部使用 Sender 抽象：

| Sender 构件 | 传输方式 | 默认 |
|-------------|---------|------|
| `opentelemetry-exporter-sender-okhttp` | gRPC + http/protobuf | 是 |
| `opentelemetry-exporter-sender-jdk` | 仅 http/protobuf（Java 11+） | 否 |
| `opentelemetry-exporter-sender-grpc-managed-channel` | 仅 gRPC | 否 |

认证选项：
- 静态请求头（通过 `addHeader()`）
- 动态请求头（通过 `Supplier<Map<String,String>>`，示例中每 10 分钟刷新 token）
- mTLS

#### 性能基准

JMH 基准测试在每次提交至 `main` 分支时发布于 [open-telemetry.github.io/opentelemetry-java/benchmarks/](https://open-telemetry.github.io/opentelemetry-java/benchmarks/)。

当前基准涵盖三种信号的记录路径（热路径）：
- `SpanRecordBenchmark`
- `MetricRecordBenchmark`
- `LogRecordBenchmark`

测试维度包括：大小、并发、基数、时间性。

#### 测试支持

构件：`opentelemetry-sdk-testing`，提供内存测试工具：

| 类 | 用途 |
|----|------|
| `OpenTelemetryExtension` | JUnit 5 扩展，含内存导出器和 GlobalOpenTelemetry 注册 |
| `OpenTelemetryRule` | JUnit 4 等效类 |
| `OpenTelemetryAssertions` | 用于 `SpanData`、`MetricData`、`LogRecordData` 的 AssertJ 扩展 |
| `InMemorySpanExporter` | 内存中捕获 Span |
| `InMemoryMetricReader` | 内存中读取指标 |
| `InMemoryLogRecordExporter` | 内存中捕获日志记录 |
| `TestClock` | 可变时钟，用于时间控制 |
| `TestSpanData` / `TestLogRecordData` | 构建测试遥测数据，无需真实 instrumentation |
| `SettableContextStorageProvider` | 运行时替换 `ContextStorage`，用于传播测试 |

JUnit 5 用法：通过 `@RegisterExtension` 注册 `OpenTelemetryExtension`，然后调用 `getSpans()`、`getMetrics()`、`getLogRecords()` 或 `assertTraces()`。每次测试前自动重置遥测数据，也可调用 `clear*()` 手动重置。

---

## 配置参考

> 原文: https://opentelemetry.io/docs/languages/java/configuration/

SDK 支持两种配置方式：

| 方式 | 说明 | 适用场景 |
|------|------|---------|
| **编程式配置** | 直接通过代码构建 SDK 组件 | 最灵活，变更需重新编译 |
| **零代码自动配置** | 通过环境变量或系统属性配置 | 推荐使用，无需改动代码 |

推荐使用自动配置模块：`io.opentelemetry:opentelemetry-sdk-extension-autoconfigure:1.64.0`

Java Agent 和 Spring Boot Starter 均基于此模块自动配置 SDK。

### 自动配置基本用法

```java
import io.opentelemetry.sdk.OpenTelemetrySdk;
import io.opentelemetry.sdk.autoconfigure.AutoConfiguredOpenTelemetrySdk;

public class AutoConfiguredSdk {
  public static OpenTelemetrySdk autoconfiguredSdk() {
    return AutoConfiguredOpenTelemetrySdk.initialize().getOpenTelemetrySdk();
  }
}
```

### 环境变量与系统属性

系统属性转换为环境变量规则：转大写，`.` 和 `-` 替换为 `_`。
例如：`otel.sdk.disabled` → `OTEL_SDK_DISABLED`

若同时设置系统属性和环境变量，**系统属性优先**。

#### 通用属性

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.sdk.disabled` | 若为 true，禁用 SDK | `false` |
| `otel.attribute.value.length.limit` | 属性值最大长度（Span 和日志） | 无限制 |
| `otel.attribute.count.limit` | 最大属性数量 | `128` |
| `otel.propagators` | 传播器列表（`tracecontext`, `baggage`, `b3`, `b3multi`, `jaeger`, `ottrace`, `xray`, `xray-lambda`） | `tracecontext,baggage` |

#### 资源属性

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.service.name` | 逻辑服务名称 | `unknown_service:java` |
| `otel.resource.attributes` | 资源属性，格式 `key1=val1,key2=val2` | — |
| `otel.resource.disabled.keys` | 过滤指定资源属性键 | — |
| `otel.java.enabled.resource.providers` | 启用的 ResourceProvider 类名列表 | 全部启用 |
| `otel.java.disabled.resource.providers` | 禁用的 ResourceProvider 类名列表 | — |

#### 追踪属性

**批处理 Span 处理器属性：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.bsp.schedule.delay` | 两次导出间隔（毫秒） | `5000` |
| `otel.bsp.max.queue.size` | 最大排队 Span 数 | `2048` |
| `otel.bsp.max.export.batch.size` | 单批最大导出数 | `512` |
| `otel.bsp.export.timeout` | 导出超时（毫秒） | `30000` |

**采样器属性：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.traces.sampler` | 采样器（`always_on`, `always_off`, `traceidratio`, `parentbased_always_on` 等） | `parentbased_always_on` |
| `otel.traces.sampler.arg` | 采样器参数（如采样比例） | — |

**Span 限制属性：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.span.attribute.value.length.limit` | Span 属性值最大长度 | 无限制 |
| `otel.span.attribute.count.limit` | 每个 Span 最大属性数 | `128` |
| `otel.span.event.count.limit` | 每个 Span 最大事件数 | `128` |
| `otel.span.link.count.limit` | 每个 Span 最大链接数 | `128` |

#### 指标属性

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.metric.export.interval` | 导出间隔（毫秒） | `60000` |
| `otel.metrics.exemplar.filter` | Exemplar 采样过滤器（`ALWAYS_OFF`, `ALWAYS_ON`, `TRACE_BASED`） | `TRACE_BASED` |
| `otel.java.metrics.cardinality.limit` | 每个指标最大不同数据点数 | `2000` |

#### 日志属性

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.blrp.schedule.delay` | 两次导出间隔（毫秒） | `1000` |
| `otel.blrp.max.queue.size` | 最大排队日志记录数 | `2048` |
| `otel.blrp.max.export.batch.size` | 单批最大导出数 | `512` |
| `otel.blrp.export.timeout` | 导出超时（毫秒） | `30000` |

#### 导出器属性

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.traces.exporter` | Span 导出器（`otlp`, `zipkin`, `console`, `logging-otlp`, `none`） | `otlp` |
| `otel.metrics.exporter` | 指标导出器（`otlp`, `prometheus`, `console`, `none`） | `otlp` |
| `otel.logs.exporter` | 日志导出器（`otlp`, `console`, `logging-otlp`, `none`） | `otlp` |
| `otel.java.exporter.memory_mode` | 内存模式（`reusable_data`, `immutable_data`） | `reusable_data` |

**OTLP 导出器属性（`{signal}` 为 `traces`/`metrics`/`logs`）：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.exporter.otlp.protocol` | 传输协议（`grpc` 或 `http/protobuf`） | `grpc` |
| `otel.exporter.otlp.endpoint` | OTLP 端点地址 | grpc: `http://localhost:4317`；http: `http://localhost:4318` |
| `otel.exporter.otlp.certificate` | TLS 证书路径（PEM 格式） | 平台默认根证书 |
| `otel.exporter.otlp.client.key` | 客户端私钥路径（PKCS8 PEM） | 不使用 |
| `otel.exporter.otlp.headers` | 请求头键值对（逗号分隔） | — |
| `otel.exporter.otlp.compression` | 压缩类型（`gzip`） | 不压缩 |
| `otel.exporter.otlp.timeout` | 每批发送最大等待时间（毫秒） | `10000` |
| `otel.exporter.otlp.metrics.temporality.preference` | 指标聚合时间性（`DELTA`, `LOWMEMORY`, `CUMULATIVE`） | `CUMULATIVE` |
| `otel.exporter.otlp.metrics.default.histogram.aggregation` | 直方图聚合方式 | `EXPLICIT_BUCKET_HISTOGRAM` |
| `otel.java.exporter.otlp.retry.disabled` | 若为 false，在瞬时错误时重试 | `false` |

**注**：Java Agent 2.x 和 Spring Boot Starter 默认使用 `http/protobuf` 协议。

**Zipkin 导出器：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.exporter.zipkin.endpoint` | Zipkin HTTP 端点 | `http://localhost:9411/api/v2/spans` |

**Prometheus 导出器：**

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.exporter.prometheus.port` | 本地绑定端口 | `9464` |
| `otel.exporter.prometheus.host` | 本地绑定地址 | `0.0.0.0` |

### 编程式自定义

在环境变量配置基础上，通过代码进一步定制 SDK 组件：

```java
return AutoConfiguredOpenTelemetrySdk.builder()
    .addPropagatorCustomizer((p, cfg) -> p)
    .addResourceCustomizer((r, cfg) -> r)
    .addSamplerCustomizer((s, cfg) -> s)
    .addSpanExporterCustomizer((e, cfg) -> e)
    .addSpanProcessorCustomizer((p, cfg) -> p)
    .addPropertiesSupplier(Collections::emptyMap)
    .addPropertiesCustomizer(cfg -> Collections.emptyMap())
    .addTracerProviderCustomizer((b, cfg) -> b)
    .addMeterProviderCustomizer((b, cfg) -> b)
    .addMetricExporterCustomizer((e, cfg) -> e)
    .addMetricReaderCustomizer((r, cfg) -> r)
    .addLoggerProviderCustomizer((b, cfg) -> b)
    .addLogRecordExporterCustomizer((e, cfg) -> e)
    .addLogRecordProcessorCustomizer((p, cfg) -> p)
    .build().getOpenTelemetrySdk();
```

### SPI（服务提供者接口）

依赖：`io.opentelemetry:opentelemetry-sdk-extension-autoconfigure-spi:1.64.0`

#### ResourceProvider

实现 `ResourceProvider` 接口向自动配置的 Resource 添加属性：

```java
public class CustomResourceProvider implements ResourceProvider {
  @Override
  public Resource createResource(ConfigProperties config) {
    return Resource.builder().put("my.custom.resource.attribute", "abc123").build();
  }
  @Override
  public int order() { return 0; }
}
```

内置实现（来自 `opentelemetry-java-contrib`）：`ContainerResourceProvider`、`HostResourceProvider`、`OsResourceProvider`、`ProcessResourceProvider`、`GCPResourceProvider`、`Ec2ResourceProvider`、`EksResourceProvider`、`LambdaResourceProvider` 等。

#### AutoConfigurationCustomizerProvider

实现此接口可自定义多种自动配置组件（传播器、资源、采样器、导出器、处理器等），通过 SPI 机制加载。

#### ConfigurableSpanExporterProvider

允许自定义 Span 导出器参与自动配置，通过 `OTEL_TRACES_EXPORTER` 引用注册名称。

#### ConfigurableMetricExporterProvider

允许自定义指标导出器参与自动配置，通过 `OTEL_METRICS_EXPORTER` 引用注册名称。

#### ConfigurableLogRecordExporterProvider

允许自定义日志记录导出器参与自动配置，通过 `OTEL_LOGS_EXPORTER` 引用注册名称。

#### ConfigurableSamplerProvider

允许自定义采样器参与自动配置，通过 `OTEL_TRACES_SAMPLER` 引用注册名称。

#### ConfigurablePropagatorProvider

允许自定义传播器参与自动配置，通过 `OTEL_PROPAGATORS` 引用注册名称。

### 声明式配置（Declarative Configuration）

目前仍在开发中，支持基于 YAML 文件配置 SDK 组件。

依赖：`io.opentelemetry:opentelemetry-sdk-extension-incubator:1.64.0-alpha`

| 系统属性 | 说明 | 默认值 |
|---------|------|-------|
| `otel.experimental.config.file` | SDK 配置文件路径 | 未设置 |

**注意**：指定配置文件后，环境变量、系统属性、编程式自定义和 SPI 均被忽略，完全由文件内容决定 SDK 配置。

相关资源：
- [使用文档](https://github.com/open-telemetry/opentelemetry-java/tree/main/sdk-extensions/declarative-config)
- [Java Agent 示例](https://github.com/open-telemetry/opentelemetry-java-examples/tree/main/javaagent-declarative-configuration)
- [不使用 Java Agent 的示例](https://github.com/open-telemetry/opentelemetry-java-examples/tree/main/declarative-configuration)

---

## JMX 指标

> 原文: https://opentelemetry.io/docs/languages/java/jmx/

JMX（Java Management Extensions）允许监控 JVM 内部状态（内存、GC、线程）和应用特定的 MBeans。OpenTelemetry JMX Metric Insight 模块将这些指标桥接到 OTel 信号。

### 两种采集方式

| 方式 | 说明 |
|------|------|
| **通过 Java Agent 在 JVM 内部采集** | 使用内部 JMX 接口 |
| **独立 JMX Scraper 在 JVM 外部采集** | 使用远程 JMX 接口 |

### Java Agent 设置

附加 Agent 并设置以下配置项之一：
- `otel.jmx.target.system`：使用预定义指标集（`tomcat`、`jetty`、`wildfly` 等）
- `otel.jmx.config`：指向自定义 YAML 文件路径

### JMX Scraper 设置

需要设置 `otel.jmx.service.url` 指向远程 JMX 端点。目标 JVM 需以 `com.sun.management.jmxremote` 选项启动。生产环境建议启用认证和 SSL。

### 自定义 YAML 映射

将 MBean 属性映射到 OTel 指标类型：

```yaml
rules:
  - bean: java.lang:type=Memory
    mapping:
      HeapMemoryUsage.used:
        metric: jvm.memory.heap.used
        type: gauge
        desc: Heap memory used
        unit: By
```

支持的指标类型：`counter`、`gauge`、`updowncounter`

### 关键配置属性

| 属性 | 用途 |
|------|------|
| `otel.jmx.enabled` | 开关采集（仅 Agent） |
| `otel.jmx.target.system` | 预定义指标集 |
| `otel.jmx.config` | 自定义 YAML 路径 |
| `otel.jmx.service.url` | 远程 JMX URL（仅 Scraper） |

### 验证方式

- 使用 logging 导出器查看输出
- 通过 OTLP 导出到后端
- 检查应用日志
- 使用 JConsole 确认 MBean 可访问性

相关链接：
- [JMX Scraper 文档](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/jmx-scraper)
- [Java Agent JMX 指标 README](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/instrumentation/jmx-metrics/README.md)
- [预定义目标系统列表](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/instrumentation/jmx-metrics/README.md#predefined-metrics)

---

## 示例

> 原文: https://opentelemetry.io/docs/languages/java/examples/

OpenTelemetry Java 官方示例仓库：[opentelemetry-java-examples](https://github.com/open-telemetry/opentelemetry-java-examples)

常见示例包括：
- 基础 SDK 使用
- 使用 Java Agent 的 Spring Boot 应用
- 日志追加器（Log Appender）
- 声明式配置（Declarative Configuration）
- Kubernetes 标准输出日志与 OTLP JSON
- [OpenTelemetry Demo 项目](https://opentelemetry.io/docs/demo/)

---

## Registry（注册表）

> 链接: https://opentelemetry.io/ecosystem/registry/?language=java

Registry 是 OpenTelemetry Java 生态系统的组件目录，收录了：
- 第三方 instrumentation 库
- 导出器（Exporters）
- 采样器（Samplers）
- 传播器（Propagators）
- 其他相关组件

浏览 Registry 以发现超出核心 SDK 范围的库和工具。

---

## 相关链接

| 资源 | 链接 |
|------|------|
| Java SDK 主页 | https://opentelemetry.io/docs/languages/java/ |
| Java Agent（零代码） | https://opentelemetry.io/docs/zero-code/java/agent/ |
| Spring Boot Starter | https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/ |
| GitHub 发布记录 | https://github.com/open-telemetry/opentelemetry-java/releases |
| Javadoc | https://www.javadoc.io/doc/io.opentelemetry/opentelemetry-api/latest/ |
| Registry | https://opentelemetry.io/ecosystem/registry/?language=java |
| Java 示例仓库 | https://github.com/open-telemetry/opentelemetry-java-examples |
| Instrumentation 仓库 | https://github.com/open-telemetry/opentelemetry-java-instrumentation |
| Contrib 仓库 | https://github.com/open-telemetry/opentelemetry-java-contrib |
| 语义约定 Java | https://github.com/open-telemetry/semantic-conventions-java |
| 性能基准 | https://open-telemetry.github.io/opentelemetry-java/benchmarks/ |
