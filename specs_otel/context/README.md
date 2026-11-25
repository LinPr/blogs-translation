# Context API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/context/

---

## 目录

1. [概述](#概述)
2. [Context API](#context-api)
   - [数据模型](#数据模型)
   - [操作](#操作)
   - [可选全局操作](#可选全局操作)
3. [Propagators API](#propagators-api)
   - [TextMapPropagator](#textmappropagator)
   - [TextMapGetter 与 TextMapSetter](#textmapgetter-与-textmapsetter)
   - [CompositePropagator](#compositepropagator)
   - [全局 Propagators](#全局-propagators)
   - [核心 Propagators](#核心-propagators)
4. [环境变量载体规范](#环境变量载体规范)
   - [Key 名称规范化](#key-名称规范化)
   - [操作定义](#操作定义)
   - [操作指南](#操作指南)

---

## 概述

**状态**: Stable（稳定）

Context（上下文）是一种 **传播机制（propagation mechanism）**，用于在 API 边界之间以及逻辑上相关联的执行单元（execution units）之间携带执行范围内的值（execution-scoped values）。

Context 使得跨横切关注点（cross-cutting concerns）能够在进程内访问共享数据，而不需要显式地将这些数据通过每个函数调用传递。

---

## Context API

### 数据模型

#### 不可变性（Immutability）

Context **MUST** 是不可变的（immutable）。对 Context 的写操作 **MUST** 产生一个新的 Context 对象，该对象包含原始 Context 的所有值加上更新后的值，而不是在原地修改现有的 Context。

#### 实现策略

- 语言实现 **SHOULD** 在当前语言中存在被广泛使用的 Context 实现时，优先使用该现有实现，而不是创建新的 OpenTelemetry 专属实现。
- 如果某语言中不存在广泛使用的 Context 实现，OpenTelemetry 则提供其自有的实现。
- Context 的使用方式可以是 **显式的（explicit）**（例如将 Context 作为参数显式传递）或 **隐式的（implicit）**（例如通过线程本地存储或协程上下文自动传播），具体取决于语言惯例。

#### 关于直接使用 Context API 的指导

在使用隐式 Context 的语言中编写仪器化代码（instrumentation）的用户，**不鼓励** 直接使用 Context API。应当通过专门的横切关注点 API（如 Trace API 或 Baggage API）来完成设置 trace 条目或 baggage 条目等操作。

---

### 操作

Context API **MUST** 提供以下三个核心操作：

#### 1. Create a Key（创建键）

**描述**: 创建一个用于访问 Context 中本地状态的不透明键（opaque key）对象。

**输入参数**:
- `name`（字符串）: 键的名称，**仅用于调试目的**，不作为唯一性标识符使用。多次以相同名称调用此操作 **应当** 产生不同的键对象（即名称不保证唯一性）。

**返回值**:
- 一个不透明的键（key）对象。

**目的**: 通过使用不透明键来控制对 Context 本地状态的访问权限，防止不同横切关注点之间发生意外的键冲突。

**示例（伪代码）**:
```
key1 = Context.CreateKey("my-key")
key2 = Context.CreateKey("my-key")
// key1 != key2，尽管名称相同
```

---

#### 2. Get Value（获取值）

**描述**: 从给定的 Context 中获取与指定键关联的值。

**输入参数**:
- `context`: 要从中读取值的 Context 对象。
- `key`: 由 `Create a Key` 操作返回的不透明键对象。

**返回值**:
- 与该键关联的值；如果该键在 Context 中不存在，则返回空/未定义值。

**目的**: 从 Context 中读取本地状态。

**示例（伪代码）**:
```
value = Context.GetValue(ctx, key)
```

---

#### 3. Set Value（设置值）

**描述**: 返回一个新的 Context，该新 Context 包含原 Context 的所有条目以及指定的键值对（若键已存在则覆盖）。

**输入参数**:
- `context`: 原始 Context 对象（不会被修改）。
- `key`: 由 `Create a Key` 操作返回的不透明键对象。
- `value`: 要与该键关联的值。

**返回值**:
- 一个**新的** Context 对象，其中包含更新后的键值对。

**目的**: 向 Context 中写入本地状态。由于 Context **MUST** 是不可变的，此操作始终产生新的 Context 实例。

**示例（伪代码）**:
```
newCtx = Context.SetValue(ctx, key, value)
// ctx 保持不变
// newCtx 包含新的键值对
```

---

### 可选全局操作

以下操作是可选的（optional），**仅适用于** 使用隐式 Context 的语言（即自动管理当前活动 Context 的语言）。在使用显式 Context 的语言中，这些操作通常不需要实现。

#### Get Current Context（获取当前 Context）

**描述**: 返回与调用方当前执行单元（execution unit）关联的 Context。

**输入参数**: 无

**返回值**:
- 当前执行单元的活动 Context 对象。

**示例（伪代码）**:
```
currentCtx = Context.GetCurrentContext()
```

---

#### Attach Context（附加 Context）

**描述**: 将给定的 Context 与当前执行单元关联（设置为当前活动 Context）。

**输入参数**:
- `context`: 要附加的 Context 对象。

**返回值**:
- 一个 `Token`（令牌）值，用于后续的 `Detach Context` 操作以恢复之前的 Context。

**规范要求**:
- **MUST** 返回一个可用作 Token 的值，以便后续通过 `Detach` 恢复之前的 Context。
- 每次 `Attach` 调用都 **MUST** 有对应的 `Detach` 调用。

**示例（伪代码）**:
```
token = Context.Attach(newCtx)
// 此时 GetCurrentContext() 返回 newCtx
```

---

#### Detach Context（分离 Context）

**描述**: 使用 `Attach` 返回的 Token，将当前执行单元的 Context 恢复为 `Attach` 调用之前的 Context。

**输入参数**:
- `token`: 由之前 `Attach Context` 操作返回的 Token。

**返回值**:
- （可选）表示操作是否成功的标志位。如果传入的 Token 与调用顺序不匹配（例如错误的 `Detach` 调用顺序），实现 **可以（can）** 发出警告信号（例如记录错误日志），提示用户存在调用顺序问题。

**目的**: 恢复之前的 Context，防止 Context 泄漏到不相关的代码路径中。

**示例（伪代码）**:
```
token = Context.Attach(newCtx)
// ... 执行需要在 newCtx 中运行的代码 ...
Context.Detach(token)
// 此时 GetCurrentContext() 恢复为 Attach 之前的 Context
```

---

## Propagators API

**状态**: Stable（稳定）

**原文**: https://opentelemetry.io/docs/specs/otel/context/api-propagators

Propagators API 定义了跨横切关注点（如 traces 和 Baggage）如何在进程间传播。

---

### TextMapPropagator

`TextMapPropagator` 通过在 **载体（carrier）** 中注入和提取字符串键值对来传播跨进程边界的值。载体通常是 HTTP 请求头（HTTP headers）。

#### 载体字符集要求

载体 **MUST** 仅使用符合 RFC 9110 的 US-ASCII 字符。

#### Inject（注入）

**描述**: 将 Context 中的值写入到出站（outgoing）请求的载体中。

**输入参数**:
- `context`: 包含要传播值的 Context 对象。
- `carrier`: 出站请求的载体（如 HTTP 请求头映射）。
- `setter`: 用于写入载体的 `TextMapSetter` 实例。

**行为要求**:
- **MUST** 将 Context 中适当的值注入到载体中。

#### Extract（提取）

**描述**: 从入站（incoming）请求的载体中读取值，并将其存储到 Context 中。

**输入参数**:
- `context`: 用于存储提取值的基础 Context 对象。
- `carrier`: 入站请求的载体（如 HTTP 请求头映射）。
- `getter`: 用于读取载体的 `TextMapGetter` 实例。

**返回值**:
- 包含从载体中提取的值的新 Context 对象。

**错误处理要求**:
- 如果解析失败，实现 **MUST NOT** 抛出异常（exception）。
- 如果解析失败，实现 **MUST NOT** 在 Context 中存储新值。

#### Fields（字段列表）

**描述**: 返回此 Propagator 在 `Inject` 时使用的所有字段名称列表。

**返回值**:
- 字符串列表，表示此 Propagator 在注入时使用的载体字段名。

---

### TextMapGetter 与 TextMapSetter

`Getter` 和 `Setter` 是从载体读写数据的辅助接口，设计为**无状态（stateless）**，与载体分离，以避免运行时内存分配开销。

#### TextMapGetter

```
interface TextMapGetter<C> {
  // 从载体中获取指定键的值
  // 返回值应为字符串，若键不存在则返回 null/undefined/空
  Get(carrier: C, key: string): string | null

  // 返回载体中所有可用键的列表
  Keys(carrier: C): string[]
}
```

#### TextMapSetter

```
interface TextMapSetter<C> {
  // 向载体中设置指定键的值
  Set(carrier: C, key: string, value: string): void
}
```

---

### CompositePropagator

`CompositePropagator` 允许将多个 Propagator 链式组合，按顺序调用每个 Propagator：

- **Inject**: 按注册顺序依次调用每个 Propagator 的 `Inject`。
- **Extract**: 按注册顺序依次调用每个 Propagator 的 `Extract`，每个 Propagator 在前一个返回的 Context 基础上继续提取。
- **Fields**: 返回所有组合 Propagator 使用的字段名合集。

---

### 全局 Propagators

OpenTelemetry 的全局 Propagators API：

- 在未进行配置的情况下，**默认为无操作（no-op）Propagator**。
- 应当允许通过 SDK 配置来注册自定义 Propagator。
- **MUST** 允许在程序启动时注册全局 `TextMapPropagator`。

---

### 核心 Propagators

OpenTelemetry 规范要求实现以下核心 Propagator：

| Propagator | 描述 |
|---|---|
| **W3C TraceContext** | 基于 W3C Trace Context 规范的 HTTP 头传播 |
| **W3C Baggage** | 基于 W3C Baggage 规范的键值对传播 |
| **B3** | Zipkin 兼容的 B3 格式传播 |

#### B3 Propagator 特殊规则

- 单头（single-header）格式 **MUST** 在注入时优先于多头格式。
- B3 的 debug 标志（debug flags）**MUST** 被保留（preserved）。
- `X-B3-SpanId` **MUST NOT** 被重用于服务端（server-side）span。

#### 厂商专属 Propagators 的限制

- 厂商专属（vendor-specific）Propagator（例如 AWS X-Ray Propagator）**MUST NOT** 作为 OpenTelemetry Core 包的一部分发布。

---

## 环境变量载体规范

**状态**: Release Candidate（候选发布）

**原文**: https://opentelemetry.io/docs/specs/otel/context/env-carriers

本规范定义了如何使用 **环境变量（environment variables）** 作为 `TextMapPropagator` 的载体，以实现跨进程边界的 Context 传播。这在批处理作业（batch jobs）、CI/CD 流水线和 CLI 工具等无法使用 HTTP 头传播的场景中特别有用。

---

### 载体设计原则

- 环境变量载体 **MUST** 是 **格式无关的（format-agnostic）**，将所有值视为不透明字符串（opaque strings），不做任何解析或验证。
- 格式相关的关注点（如键命名规则、值验证、截断处理）属于 **Propagator** 的职责，而不是载体的职责。

---

### Key 名称规范化

由于环境变量名称有特定的字符集限制，载体在读写时 **MUST** 对键名进行规范化（normalization）。规范化规则如下：

1. **大写化**: 将所有字母转换为大写（uppercase）。
2. **特殊字符替换**: 将所有非字母数字字符和非下划线字符（即不匹配 `[A-Z0-9_]` 的字符）替换为 `_`。
3. **数字开头前缀**: 如果规范化后的名称以数字开头，在名称前添加 `_` 前缀。
4. **空名称替换**: 如果规范化后的名称为空，将其替换为 `_`。

**规范化结果要求**: 最终的规范化键名 **MUST** 匹配正则表达式 `^[A-Z_][A-Z0-9_]*$`。

**规范化示例**:

| 原始键名 | 规范化后 |
|---|---|
| `x-b3-traceid` | `X_B3_TRACEID` |
| `traceparent` | `TRACEPARENT` |
| `my-custom-header` | `MY_CUSTOM_HEADER` |
| `123-key` | `_123_KEY` |
| `key!@#` | `KEY___` |
| `（空字符串）` | `_` |

---

### 操作定义

#### Set（设置）

- 使用 **规范化后的键名** 写入环境变量。

```
EnvCarrier.Set(carrier, key, value):
    normalizedKey = Normalize(key)
    carrier[normalizedKey] = value
```

#### Get（获取）

- 在读取之前，**MUST** 先对请求的键名进行规范化，然后使用规范化后的键名从环境变量中读取值。

```
EnvCarrier.Get(carrier, key): string | null
    normalizedKey = Normalize(key)
    return carrier[normalizedKey]
```

#### Keys（获取所有键）

- 仅返回已经规范化的键名列表（即直接来自环境变量的名称，这些名称本身已经符合规范化格式）。

```
EnvCarrier.Keys(carrier): string[]
    return all keys from carrier (already normalized)
```

---

### 操作指南

以下为非规范性（non-normative）操作指南：

1. **时机控制**: **SHOULD** 将环境变量上下文视为启动时输入（startup-time input），避免在父进程环境中对其进行修改。

2. **子进程传播**: 当需要向子进程传播 Context 时，应复制（copy）父进程的环境变量，然后将 Context 注入到该副本中，再将副本传递给子进程。如果不同子进程需要不同的 Context，应为每个子进程单独创建一份环境副本。

3. **禁止自动派生子进程**: 实现 **MUST NOT** 在环境变量 Context 传播过程中自动派生子进程（spawn child processes）。

4. **敏感信息**: 环境变量对进程内所有代码可见，且可能对其他进程可见，因此 **不适合（not appropriate）** 用于传播敏感信息（sensitive information）。

---

### 实现参考

以下语言提供了环境变量载体的参考实现：

| 语言 | 状态 |
|---|---|
| .NET | 参考实现可用 |
| C++ | 参考实现可用 |
| Go | 参考实现可用 |
| Java | 参考实现可用 |
| JavaScript | 参考实现可用 |
| Python | 参考实现可用 |
| Swift | 参考实现可用 |

---

## 合规性要求汇总

| 要求 | 级别 | 所属规范 |
|---|---|---|
| Context MUST 是不可变的 | **MUST** | Context API |
| 写操作 MUST 返回新的 Context | **MUST** | Context API |
| Attach MUST 返回可用于 Detach 的 Token | **MUST** | Context API |
| Extract 失败时 MUST NOT 抛出异常 | **MUST NOT** | Propagators API |
| Extract 失败时 MUST NOT 存储新值到 Context | **MUST NOT** | Propagators API |
| B3 debug 标志 MUST 被保留 | **MUST** | Propagators API |
| X-B3-SpanId MUST NOT 被重用于服务端 span | **MUST NOT** | Propagators API |
| 厂商专属 Propagator MUST NOT 作为 Core 包发布 | **MUST NOT** | Propagators API |
| 环境变量载体 Key 规范化 MUST 产生符合 `^[A-Z_][A-Z0-9_]*$` 的结果 | **MUST** | 环境变量载体 |
| MUST NOT 在传播过程中自动派生子进程 | **MUST NOT** | 环境变量载体 |
| 语言实现 SHOULD 优先使用现有广泛使用的 Context 实现 | **SHOULD** | Context API |
| 应将环境变量视为启动时输入，避免在父进程中修改 | **SHOULD** | 环境变量载体 |

---

*本文档根据 OpenTelemetry 官方规范编写，规范原文见 https://opentelemetry.io/docs/specs/otel/context/*
