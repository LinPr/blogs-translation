# Java 手动插桩

> 原文: https://opentelemetry.io/docs/languages/java/instrumentation/

插桩（Instrumentation）使用 API 记录遥测数据。SDK 是 API 的内置参考实现，被配置为处理和导出由插桩 API 调用所产生的遥测数据。本页面涵盖 OpenTelemetry Java 生态系统中面向终端用户的内容以及跨领域主题，包括：插桩类别、上下文传播、语义约定、日志插桩以及 JMX 指标。

> **建议**：建议大多数用户从 Java Agent 开始使用，它安装过程简单，并能自动检测和安装来自大量库的插桩。

---

## 插桩类别

OpenTelemetry Java 生态系统提供六种插桩方式，各自适用于不同的使用场景。

### 零代码：Java Agent

Java Agent 是一种**零代码**的自动插桩方式，通过在运行时动态操纵应用程序字节码来工作。它是大多数用户的**推荐起点**。

- 无需修改应用代码，安装简单
- 自动检测并安装来自大量库的插桩
- 支持的库列表可在 `opentelemetry-java-instrumentation` GitHub 项目的 supported-libraries 页面的"Auto-instrumented versions"列中查看

Java Agent、Spring Boot Starter 以及库插桩都位于 `opentelemetry-java-instrumentation` 仓库中。

### 零代码：Spring Boot Starter

Spring Boot Starter 同样是**零代码**的自动插桩方式，但它不使用字节码操纵，而是利用 Spring autoconfigure 在底层自动安装库插桩。

- 适用于 Spring Boot 应用
- 详细内容请参阅 Spring Boot Starter 文档

### 库插桩（Library Instrumentation）

库插桩通过**包装或使用扩展点**来对某个库进行插桩，需要用户显式安装，并可能需要调整库的使用方式。

- 支持的库列表可在 `opentelemetry-java-instrumentation` 项目的 supported-libraries 页面的"Standalone Library Instrumentation"列中查看
- 需要手动安装和集成

### 原生插桩（Native Instrumentation）

原生插桩是**直接内置于库或框架本身**中的插桩。OpenTelemetry 鼓励这种方式作为长期的规范，将其自身维护的插桩视为临时的空白填补。

- 使用此方式的库应允许用户自定义 `OpenTelemetry` 实例
- 当 Java Agent 存在时，应通过 `GlobalOpenTelemetry` 默认使用由 Agent 初始化的实例
- 典型示例包括：Elasticsearch Java API Client、Quarkus

### 手动插桩（Manual Instrumentation）

手动插桩由**应用程序作者**根据其特定领域需求编写，用于捕获与业务逻辑相关的自定义遥测数据。

- 当 Java Agent 存在时，应使用 Agent 初始化的 `OpenTelemetry` 实例（通过 `GlobalOpenTelemetry` 获取）
- 也应能检测并在 Agent 不存在时（例如本地开发或测试环境）设置回退实例
- 适用于需要捕获特定业务逻辑遥测的场景

### Shims（桥接适配器）

Shims 将数据从一个可观测性系统**桥接**到另一个系统，通常是从某个库桥接到 OpenTelemetry。

下表列出了当前维护的所有 Shim 及其 Maven 构件坐标：

| 描述 | 信号类型 | Maven 构件 |
|---|---|---|
| 将 OpenTracing 桥接到 OpenTelemetry | Traces | `io.opentelemetry:opentelemetry-opentracing-shim:1.64.0` |
| 将 OpenCensus 桥接到 OpenTelemetry | Traces, Metrics | `io.opentelemetry:opentelemetry-opencensus-shim:1.64.0-alpha` |
| 将 Micrometer 桥接到 OpenTelemetry | Metrics | `io.opentelemetry.instrumentation:opentelemetry-micrometer-1.5:2.30.0-alpha` |
| 将 JMX 桥接到 OpenTelemetry | Metrics | `io.opentelemetry.instrumentation:opentelemetry-jmx-metrics:2.30.0-alpha` |
| 将 OpenTelemetry 桥接到 Prometheus Java SimpleClient | Metrics | `io.opentelemetry.contrib:opentelemetry-prometheus-client-bridge:1.59.0-alpha` |
| 将 OpenTelemetry 桥接到 Prometheus Java PrometheusRegistry | Metrics | `io.opentelemetry:opentelemetry-exporter-prometheus:1.64.0-alpha` |
| 将 OpenTelemetry 桥接到 Micrometer | Metrics | `io.opentelemetry.contrib:opentelemetry-micrometer-meter-provider:1.59.0-alpha` |
| 将 Log4j 桥接到 OpenTelemetry | Logs | `io.opentelemetry.instrumentation:opentelemetry-log4j-appender-2.17:2.30.0-alpha` |
| 将 Logback 桥接到 OpenTelemetry | Logs | `io.opentelemetry.instrumentation:opentelemetry-logback-appender-1.0:2.30.0-alpha` |
| 将 OpenTelemetry 上下文桥接到 Log4j | Context | `io.opentelemetry.instrumentation:opentelemetry-log4j-context-data-2.17-autoconfigure:2.30.0-alpha` |
| 将 OpenTelemetry 上下文桥接到 Logback | Context | `io.opentelemetry.instrumentation:opentelemetry-logback-mdc-1.0:2.30.0-alpha` |

---

## 上下文传播（Context Propagation）

OpenTelemetry 的各信号（Traces、Metrics、Logs）通过**追踪上下文（trace context）**相互关联：

- **Span**：通过父子关系和 Links 相互关联，每个 Span 都携带追踪上下文
- **Metrics**：通过 Exemplars 与 Span 关联，Exemplars 记录了某次特定测量的追踪上下文
- **Log Records**：在日志记录上携带追踪上下文，以便与 Span 相关联

为使上下文能够在应用程序内部跨线程和跨服务边界流转，需要使用 Context API。插桩必须具备上下文感知能力：

- **入口点库**（如 HTTP 服务器、消息消费者）应从**传入消息中提取（extract）上下文**
- **出口点库**（如 HTTP 客户端、消息生产者）应将**上下文注入（inject）到传出消息**中
- 库应通过调用栈和跨线程隐式或显式地**传递 `Context`**

---

## 语义约定（Semantic Conventions）

语义约定定义了如何为标准操作生成遥测数据，涵盖：

- Span 名称（Span names）
- Span 类型（Span kinds）
- 指标仪器（Metric instruments）
- 单位（Units）
- 类型（Types）
- 属性键、值及必要级别（Attribute key, value, and requirement levels）

在编写插桩时，应查阅并遵守适用的语义约定（[语义约定规范](https://opentelemetry.io/docs/specs/semconv/)）。OpenTelemetry Java 发布了包含属性键和值生成常量的构件，以帮助符合约定要求。

---

## 日志插桩（Log Instrumentation）

`LoggerProvider` / `Logger` API 代表的是 **Log Bridge API**，其目的是编写日志 Appender，将现有日志框架的日志桥接到 OpenTelemetry 中。

> **重要说明**：Log Bridge API **不是** Log4j / SLF4J / Logback 等框架的替代品，不适合终端用户直接使用作为日志记录工具。

存在两种日志消费工作流：

### 直接发送到 Collector（Direct to Collector）

应用程序通过网络协议（如 OTLP）将日志直接从应用发送到 Collector。

**优点：**
- 配置简单
- 支持与日志数据模型对齐的结构化日志

**缺点：**
- 应用程序需要将日志排队并导出到网络位置，所带来的开销可能不适合所有应用

**操作步骤：**
1. 安装适当的日志 Appender Shim（将日志框架桥接到 OTel Log SDK）
2. 配置 Log SDK 以将日志导出到所需目标

### 通过文件或标准输出（Via File or Stdout）

应用程序将日志写入文件或标准输出，由独立的组件（如 FluentBit）读取、解析并转发日志。

**优点：**
- 对应用程序的开销更低

**缺点：**
- 要求下游所需的所有字段都编码在日志输出中
- 需要配置转发组件将日志解析为日志数据模型
- 需要额外的外部组件

**日志与追踪关联：**

在此工作流中，可通过安装将 OpenTelemetry 上下文桥接到日志框架的 Shim 来实现日志与追踪的关联：

- 对于 Log4j：使用 `opentelemetry-log4j-context-data-2.17-autoconfigure`
- 对于 Logback：使用 `opentelemetry-logback-mdc-1.0`

这些 Shim 会将当前的追踪上下文（trace ID、span ID 等）注入到日志框架的 MDC（Mapped Diagnostic Context）中，从而在日志输出中包含追踪信息，便于后续关联分析。
