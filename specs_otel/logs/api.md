# Logs API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/logs/api/

**状态**: [稳定 (Stable)](../document-status.md)，除非另有说明

---

## 目录

- [LoggerProvider](#loggerprovider)
  - [LoggerProvider 操作](#loggerprovider-操作)
    - [Get a Logger](#get-a-logger)
- [Logger](#logger)
  - [Emit a LogRecord](#emit-a-logrecord)
  - [Enabled](#enabled)
- [可选参数与必选参数](#可选参数与必选参数)
- [并发要求](#并发要求)
- [人体工学 API (Ergonomic API)](#人体工学-api-ergonomic-api)
- [参考资料](#参考资料)

---

## 概述

Logs API 专为**日志库作者**提供，用于构建 [log appenders](./supplementary-guidelines.md#how-to-create-a-log4j-log-appender)（日志追加器）。Log appender 使用此 API 将现有日志库与 OpenTelemetry 日志数据模型进行桥接。

Logs API 也可以直接被**仪器库（instrumentation libraries）**、**被仪器化的库（instrumented libraries）**或**应用程序**调用。此外，各语言也可以为直接使用场景提供更友好的 [Ergonomic API](#人体工学-api-ergonomic-api)。

Logs API 由以下主要组件组成：

- **LoggerProvider**：API 的入口点，提供对 `Logger` 的访问。
- **Logger**：负责以 [LogRecord](./data-model.md#log-and-event-record-definition) 的形式发出日志。

组件交互流程如下：

```mermaid
graph TD
    A[LoggerProvider] -->|Get| B(Logger)
    B -->|Emit| C(LogRecord)
```

---

## LoggerProvider

`Logger` 通过 `LoggerProvider` 获取。

通常情况下，`LoggerProvider` 应从一个集中的位置访问。因此，API **SHOULD**（应当）提供一种方式来设置/注册并访问全局默认的 `LoggerProvider`。

### LoggerProvider 操作

`LoggerProvider` **MUST**（必须）提供以下函数：

- **Get a Logger**（获取一个 Logger）

#### Get a Logger

此 API **MUST**（必须）接受以下 [instrumentation scope（仪器范围）](data-model.md#field-instrumentationscope) 参数：

| 参数名 | 是否必选 | 说明 |
|--------|----------|------|
| `name` | 必选 | 指定 [instrumentation scope](../common/instrumentation-scope.md) 的名称，例如仪器库（如 `io.opentelemetry.contrib.mongodb`）、包名、模块名或类名。若应用程序或库已内置 OpenTelemetry 仪器，则 Instrumented library 与 Instrumentation library 可能指向同一个库，此时 `name` 表示该库或应用中的模块名或组件名。对于定义了 logger name 的日志来源（例如 Java 的 [Logger Name](https://docs.oracle.com/javase/7/docs/api/java/util/logging/Logger.html#getLogger(java.lang.String))），Logger Name **SHOULD**（应当）记录为 instrumentation scope name。 |
| `version` | 可选 | 指定 instrumentation scope 的版本（若该 scope 有版本信息，例如库版本）。示例值：`1.0.0`。 |
| `schema_url` | 可选 | 指定应记录在发出的遥测数据中的 Schema URL。 |
| `attributes` | 可选 | 指定与发出的遥测数据关联的 instrumentation scope 属性。此 API **MUST**（必须）在结构上支持接受可变数量的属性，包括零个属性。 |

**Logger 的同一性（Identity）定义：**

- **identical（相同）**：所有参数值均相等的两个 `Logger` 实例称为"相同"。
- **distinct（不同）**：至少有一个参数值不同的两个 `Logger` 实例称为"不同"。

---

## Logger

`Logger` 负责发出 `LogRecord`。

`Logger` **MUST**（必须）提供以下函数：

- [Emit a LogRecord](#emit-a-logrecord)（发出一条 LogRecord）

`Logger` **SHOULD**（应当）提供以下函数：

- [Enabled](#enabled)（报告 Logger 是否已启用）

### Emit a LogRecord

调用此 API 的效果是将一条 `LogRecord` 发出到处理管道（processing pipeline）。

此 API **MUST**（必须）接受以下参数：

| 参数名 | 是否必选 | 说明 |
|--------|----------|------|
| [Timestamp](./data-model.md#field-timestamp) | 可选 | 来自数据模型的时间戳字段。 |
| [Observed Timestamp](./data-model.md#field-observedtimestamp) | 可选 | 来自数据模型的观测时间戳字段。 |
| [Context](../context/README.md) | 视情况而定 | 与 `LogRecord` 关联的上下文。当支持**隐式 Context**（implicit Context）时，此参数 **SHOULD**（应当）为可选，若未指定则 **MUST**（必须）使用当前 Context。当仅支持**显式 Context**（explicit Context）时，此参数 **SHOULD**（应当）为必选。 |
| [Severity Number](./data-model.md#field-severitynumber) | 可选 | 来自数据模型的严重级别数字。 |
| [Severity Text](./data-model.md#field-severitytext) | 可选 | 来自数据模型的严重级别文本。 |
| [Body](./data-model.md#field-body) | 可选 | 来自数据模型的日志体。 |
| [Attributes](./data-model.md#field-attributes) | 可选 | 来自数据模型的属性集合。 |
| [Event Name](./data-model.md#field-eventname) | 可选 | 来自数据模型的事件名称。 |

此 API **MAY**（可以）接受以下参数：

| 参数名 | 是否必选 | 说明 |
|--------|----------|------|
| Exception | 可选 | 与该日志记录关联的异常（exception）或错误（error）。 |

### Enabled

为了帮助用户在生成 `LogRecord` 时避免执行计算开销较大的操作，`Logger` **SHOULD**（应当）提供此 `Enabled` API。

此 API **SHOULD**（应当）接受以下参数：

| 参数名 | 是否必选 | 说明 |
|--------|----------|------|
| [Context](../context/README.md) | 视情况而定 | 与 `LogRecord` 关联的上下文。当支持**隐式 Context** 时，此参数 **SHOULD**（应当）为可选，若未指定则 **MUST**（必须）使用当前 Context。当仅支持**显式 Context** 时，接受此参数是 **REQUIRED**（必须的）。 |
| [Severity Number](./data-model.md#field-severitynumber) | 可选 | 来自数据模型的严重级别数字。 |
| [Event Name](./data-model.md#field-eventname) | 可选 | 来自数据模型的事件名称。 |

**返回值：**

此 API **MUST**（必须）返回语言惯用的 boolean 类型：

- 返回 `true`：表示 `Logger` 对所提供的参数处于**启用**状态。
- 返回 `false`：表示 `Logger` 对所提供的参数处于**禁用**状态。

**使用说明（API 文档 SHOULD 说明以下内容）：**

1. 调用 `Enabled` 是**可选**的，在 [发出 LogRecord](#emit-a-logrecord) 之前并不要求先调用它。
2. 它是一种**性能优化**手段，仅在构造 `LogRecord` 代价高昂时才有意义。例如，当日志的 body 或 attributes 需要从数据库查询结果中计算得出时，仪器代码可以先调用 `Enabled`，若返回 `false` 则跳过该操作。当构造 `LogRecord` 代价较低时，可直接发出而无需先调用 `Enabled`。
3. 返回值**不是静态的，可能随时间变化**。因此缓存的返回值可能会过时，仪器库作者每次发出 `LogRecord` 前都需要重新调用此 API。

---

## 可选参数与必选参数

操作定义中包含多种参数，部分被标记为可选（optional），未标记为可选的均为必选（required）。

- **对于每个可选参数**：API **MUST**（必须）在结构上支持接受该参数，但 **MUST NOT**（不得）强制用户提供它。
- **对于每个必选参数**：API **MUST**（必须）在结构上强制用户提供该参数。

---

## 并发要求

对于支持并发执行的语言，Logs API 提供了特定的保证和安全性约束：

- **LoggerProvider**：所有方法 **MUST**（必须）在文档中注明，各实现默认需要对并发使用是安全的（safe for concurrent use）。
- **Logger**：所有方法 **MUST**（必须）在文档中注明，各实现默认需要对并发使用是安全的（safe for concurrent use）。

---

## 人体工学 API (Ergonomic API)

**状态**: [开发中 (Development)](../document-status.md)

各语言 **MAY**（可以）额外提供更符合人体工学且更便捷的日志 API。

该 Ergonomic API **SHOULD**（应当）使按照 [event semantics（事件语义）](https://opentelemetry.io/docs/specs/semconv/general/events/) 发出事件记录（event records）变得更加便捷。

Ergonomic API 的设计 **SHOULD**（应当）符合其所在语言的惯用风格（idiomatic）。

---

## 参考资料

- [OTEP0150 Logging Library SDK Prototype Specification](../../oteps/logs/0150-logging-library-sdk.md)
