# Propagators API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/context/api-propagators/

## 概述

Propagators（传播器）用于在应用程序之间交换的消息中读写上下文数据，使跨切面关注点（如 Traces、Baggage）能够跨进程边界传递状态。

传播通常涉及特定于库的请求拦截器以及 Propagator 的协同工作。拦截器负责检测入站和出站请求，并委托 Propagator 进行提取（Extract）和注入（Inject）操作。

本文档中关键字 `MUST`、`MUST NOT`、`REQUIRED`、`SHOULD`、`SHOULD NOT`、`RECOMMENDED`、`NOT RECOMMENDED`、`MAY`、`OPTIONAL` 的含义遵循 [BCP 14 [RFC2119] [RFC8174]](https://tools.ietf.org/html/bcp14) 的规定，仅在关键字以全大写形式出现时适用。

---

## Propagator 类型

目前定义了以下 Propagator 类型：

### TextMapPropagator

`TextMapPropagator` 通过将字符串键/值对注入载体（carrier）或从载体中提取字符串键/值对，来实现跨进程边界的值传播。该载体通常以带内（in-band）方式传输。

为了增加兼容性，键/值对 **MUST** 仅由符合 RFC 9110 HTTP 字段规则的 US-ASCII 字符组成。

**Carrier（载体）**

Carrier 是 Propagator 用于读写值的介质，每种 Propagator 类型 **MUST** 定义其特定的 carrier 类型。用于 Inject 的 carrier 预期是可变的（mutable）。

---

## 必需操作

每个 Propagator **MUST** 定义 `Inject` 和 `Extract` 操作，分别用于向 carrier 写入值和从 carrier 读取值。每种 Propagator 类型 **MUST** 定义特定的 carrier 类型，**MAY** 定义额外参数。

### Inject

`Inject` 将值注入到载体中，例如将 HTTP 头部写入出站请求。

**参数：**

| 参数 | 类型 | 必须 | 说明 |
|------|------|------|------|
| `Context` | Context | 是 | Propagator 从中检索对应值（如 SpanContext、Baggage 等）的上下文对象 |
| Carrier | 可变对象 | 是 | 承载传播字段的载体，必须是可变的 |
| Setter | Setter（可选） | 否 | 用于将字段写入 carrier 的辅助对象（TextMapPropagator 中可选） |

### Extract

`Extract` 从入站请求中提取值，返回包含提取值的新 `Context`。

**参数：**

| 参数 | 类型 | 必须 | 说明 |
|------|------|------|------|
| `Context` | Context | 是 | 用于构建新 Context 的父上下文 |
| Carrier | 对象 | 是 | 承载传播字段的载体 |
| Getter | Getter（可选） | 否 | 用于从 carrier 读取字段的辅助对象（TextMapPropagator 中可选） |

**返回值：** 新的 `Context`，其中包含从 carrier 中提取的值。

**错误处理要求：**
- 当值无法解析时，实现 **MUST NOT** 抛出异常。
- 当值无法解析时，实现 **MUST NOT** 在 `Context` 中存储新值。

### Fields

`Fields` 操作返回该 Propagator 将使用的预定义传播字段名（字符串键列表）。

**用途：**
- 允许预先分配字段（例如在 gRPC Metadata 中）。
- 支持对 carrier 的单次遍历。

**注意事项：**
- 部分 Propagator 可能会在返回的字段之外定义具有可变名称的额外字段。如需获取特定 carrier 的完整字段列表，应使用 `Getter.Keys` 操作。
- 若 carrier 被复用，在调用 `Inject` 之前应删除这些字段；对于不可变或一次性 carrier，无需清理。

---

## Getter 与 Setter

### Getter

`Getter` 是一个辅助对象，用于从 carrier 中读取传播字段。

**设计要求：**
- `Getter` **MUST** 是无状态（stateless）的，并且 **MUST** 允许保存为常量，以避免运行时分配开销。

#### Getter.Get

从 carrier 中获取指定键的第一个值。

**参数：**

| 参数 | 说明 |
|------|------|
| carrier | 包含传播字段的载体对象 |
| key | 要获取值的字段名 |

**返回值：** 该传播键的第一个值；若键不存在，返回 `null`。

**要求：** 对于 HTTP 请求，`Get` **MUST** 不区分大小写（case-insensitive）。

#### Getter.GetAll

从 carrier 中获取指定键的所有值，按 carrier 中的顺序返回。

**参数：**

| 参数 | 说明 |
|------|------|
| carrier | 包含传播字段的载体对象 |
| key | 要获取值的字段名 |

**返回值：** 该键对应的所有值组成的集合；若键不存在，返回空集合。

**兼容性说明：** `GetAll` 是在稳定版本发布之后新增的方法。为避免破坏现有 instrumentation，实现 **SHOULD** 提供基于 `Get` 的向后兼容默认实现。

#### Getter.Keys

返回 carrier 中所有键的列表。

**参数：**

| 参数 | 说明 |
|------|------|
| carrier | 包含传播字段的载体对象 |

**返回值：** carrier 中所有键的列表。

**要求：** `Keys` **MUST** 返回 carrier 中所有键的列表。

**用途：** 对于使用可变字段名称模式（如 `X-B3-${name}`）的 Propagator 特别有用，可以通过 `Keys` 枚举所有相关字段。

---

### Setter

`Setter` 是一个辅助对象，用于向 carrier 设置传播字段。

**设计要求：**
- `Setter` **MUST** 是无状态（stateless）的，并且 **MUST** 允许保存为常量，以避免运行时分配开销。

#### Setter.Set

在 carrier 中设置或替换指定字段的值。

**参数：**

| 参数 | 说明 |
|------|------|
| carrier | 承载传播字段的可变载体对象 |
| key | 字段名 |
| value | 字段值 |

**要求：**
- 若协议不区分大小写，**SHOULD** 保留字段名的大小写（casing）。
- 若协议区分大小写，**MUST** 保留字段名的大小写。

---

## Composite Propagator（复合传播器）

实现 **MUST** 提供将多个 `Propagator` 组合为单一实体的功能。

复合传播器按照注册顺序依次调用其成员 Propagator，将它们对 `Context` 和 carrier 的操作链接在一起。

### 创建 Composite Propagator

接受 Propagator 列表（或分别指定 Injectors 和 Extractors 列表），返回一个新的复合 Propagator。

复合 Propagator 将按照指定顺序调用各 Propagator。

### Composite Extract

从 carrier 中按顺序提取上下文。

**必需参数：**
- `Context`
- Carrier

**可选参数（如果底层 TextMapPropagator 实现需要）：**
- `Getter`

### Composite Inject

将上下文按顺序注入到 carrier 中。

**必需参数：**
- `Context`
- Carrier

**可选参数（如果底层 TextMapPropagator 实现需要）：**
- `Setter`

---

## Global Propagators（全局传播器）

API **MUST** 为每种支持的 `Propagator` 类型提供获取（get）和设置（set）全局 Propagator 的方式。

**默认行为：**
- API **MUST** 使用无操作（no-op）Propagator，除非被显式配置为其他值。
- Instrumentation 库 **SHOULD** 在所有远程调用中调用 Propagator 进行上下文的提取和注入。

**平台预配置：**
- 平台（如 ASP.NET）**MAY** 预先配置全局 Propagator。
- 预配置的 Propagator **SHOULD** 默认使用包含 W3C Trace Context Propagator 和 Baggage Propagator 的复合 `Propagator`。
- 平台 **MUST** 允许预配置的 Propagator 被禁用或覆盖。

### Get Global Propagator

为每种 Propagator 类型提供获取全局 Propagator 的方法。通常返回一个复合 Propagator 实例。

### Set Global Propagator

为每种 Propagator 类型提供设置全局 Propagator 的方法。接受一个 Propagator 参数（通常是复合 Propagator）并将其设置为全局实例。

---

## Propagators 分发要求

### Core 包（MUST 维护）

以下 Propagator **MUST** 作为 OpenTelemetry Core 包进行维护：

| Propagator | 说明 |
|-----------|------|
| W3C TraceContext | 稳定版；**MAY** 作为 API 包的一部分分发 |
| W3C Baggage | 稳定版；**MAY** 作为 API 包的一部分分发 |
| B3 | 稳定版 |

### 可选 Core 包（MAY 维护）

以下 Propagator **MAY** 作为 OpenTelemetry Core 包进行维护：

| Propagator | 状态 | 说明 |
|-----------|------|------|
| Jaeger | **已弃用（Deprecated）** | 建议迁移至 W3C TraceContext |
| OT Trace | **已弃用（Deprecated）** | 建议迁移至 W3C TraceContext；**MUST NOT** 在其名称中使用 "OpenTracing" |
| OpenCensus BinaryFormat | 可选 | 通常使用 `grpc-trace-bin` 键，配合 gRPC 使用 |

### 限制

额外实现厂商特定协议的 Propagator（如 AWS X-Ray trace header 协议）**MUST NOT** 作为 OpenTelemetry Core 包的一部分进行维护或分发。

---

## W3C Trace Context 传播器规范

### 解析要求

W3C TraceContext Propagator **MUST** 按照 [W3C Trace Context Level 2](https://www.w3.org/TR/trace-context-2/) 规范解析和验证 `traceparent` 和 `tracestate` HTTP 头部。

### 传播要求

- **MUST** 传播有效的 `traceparent` 值。
- **MUST** 传播有效的 `tracestate` 值，除非该值为空。

### 传播的 SpanContext 字段

| 字段 | 大小 | 说明 |
|------|------|------|
| `TraceID` | 16 字节 | 全局唯一的 Trace 标识符 |
| `SpanID` | 8 字节 | Span 标识符 |
| `TraceFlags` | 8 位 | 采样标志等 Trace 标志 |
| `TraceState` | 字符串 | 厂商特定的 Trace 状态；若为空则省略该头部 |

---

## B3 传播器规范

B3 传播器支持单头部（single-header）和多头部（multi-header）两种编码格式。B3 的某些语义与 OpenTelemetry 的映射并不完全一致，例如 debug 标志和共享 Span ID。

### 配置选项

| 配置 | Extract 顺序 | Inject 格式 | 规范参考 |
|------|------------|------------|---------|
| B3 Single | Single，然后 Multi | Single | b3-propagation#single-header |
| B3 Multi | Single，然后 Multi | Multi | b3-propagation#multiple-headers |

### Extract 要求

- **MUST** 尝试使用单头部和多头部两种格式提取 B3 编码的上下文；单头部格式优先。
- **MUST** 保留接收到的 debug trace 标志（`X-B3-Flags: 1`）。
- 当 debug 标志被设置时，**MUST** 同时设置 sampled trace 标志。
- **MUST NOT** 将 `X-B3-SpanId` 的值复用为服务端 Span 的 ID。

### Inject 要求

- **MUST** 默认使用单头部格式注入 B3。
- **MUST** 提供配置选项以更改默认的注入格式。
- **MUST NOT** 传播 `X-B3-ParentSpanId`。

### B3 头部字段

**多头部格式（Multi-header）：**

| 头部 | 说明 |
|------|------|
| `X-B3-TraceId` | Trace ID（128 位或 64 位十六进制字符串） |
| `X-B3-SpanId` | Span ID（64 位十六进制字符串） |
| `X-B3-Sampled` | 采样决策（`0` 或 `1`） |
| `X-B3-Flags` | Debug 标志（`1` 表示 debug） |
| `X-B3-ParentSpanId` | 父 Span ID（**MUST NOT** 传播） |

**单头部格式（Single-header）：**

| 头部 | 说明 |
|------|------|
| `b3` | 格式为 `{TraceId}-{SpanId}-{SamplingState}-{ParentSpanId}` |

---

## 接口参考

### TextMapPropagator 接口

```
interface TextMapPropagator {
  // 将上下文值注入到可变 carrier 中
  Inject(context: Context, carrier: Carrier, setter?: Setter): void;

  // 从 carrier 中提取上下文值，返回新的 Context
  Extract(context: Context, carrier: Carrier, getter?: Getter): Context;

  // 返回该 Propagator 使用的预定义传播字段名列表
  Fields(): string[];
}
```

### Getter 接口

```
interface Getter<Carrier> {
  // 返回 carrier 中指定键的第一个值，不存在时返回 null
  // 对 HTTP 请求 MUST 不区分大小写
  Get(carrier: Carrier, key: string): string | null;

  // 返回 carrier 中指定键的所有值（按 carrier 中顺序），不存在时返回空集合
  GetAll(carrier: Carrier, key: string): string[];

  // 返回 carrier 中所有键的列表
  Keys(carrier: Carrier): string[];
}
```

### Setter 接口

```
interface Setter<Carrier> {
  // 在 carrier 中设置或替换指定字段的值
  Set(carrier: Carrier, key: string, value: string): void;
}
```

### CompositePropagator 接口

```
interface CompositePropagator extends TextMapPropagator {
  // 创建复合传播器
  // 接受 Propagator 列表或分别指定 Injectors/Extractors 列表
  static Create(propagators: TextMapPropagator[]): CompositePropagator;
  static Create(injectors: TextMapInjector[], extractors: TextMapExtractor[]): CompositePropagator;
}
```

---

## 工作流程说明

### 请求发出（Inject 流程）

1. 请求拦截器检测到出站请求。
2. 调用 `Propagator.Inject(context, carrier, setter)`。
3. Propagator 从 `Context` 中提取相关值（如 `SpanContext`、Baggage）。
4. Propagator 通过 `Setter.Set` 将键/值对写入 carrier（如 HTTP 头部）。
5. 请求携带传播字段发出。

### 请求接收（Extract 流程）

1. 请求拦截器检测到入站请求。
2. 调用 `Propagator.Extract(context, carrier, getter)`。
3. Propagator 通过 `Getter.Get` 从 carrier 中读取传播字段。
4. Propagator 解析值并构建新的 `Context`（包含 `SpanContext` 等）。
5. 若解析失败，**MUST NOT** 抛出异常，**MUST NOT** 修改 Context。
6. 返回包含提取值的新 `Context`。

---

## 环境变量配置

`CompositePropagator` 可通过环境变量 `OTEL_PROPAGATORS` 进行配置。该变量应设置为以逗号分隔的传播器名称字符串，对应 `opentelemetry_propagator` 入口点（entry point）的名称值。

```
OTEL_PROPAGATORS=tracecontext,baggage
```

常见可用值：

| 值 | 对应 Propagator |
|----|----------------|
| `tracecontext` | W3C Trace Context |
| `baggage` | W3C Baggage |
| `b3` | B3 Single-header |
| `b3multi` | B3 Multi-header |
| `jaeger` | Jaeger（已弃用） |
| `xray` | AWS X-Ray（非 Core 包） |