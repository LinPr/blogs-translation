# Baggage 概览

> 原文: https://opentelemetry.io/docs/specs/otel/baggage/

## 文档状态

**状态**: Stable

## 简介

Baggage 是 OpenTelemetry 中用于在分布式系统中传播上下文信息的机制。根据规范定义，**Baggage** 是"与分布式请求或工作流执行上下文关联的应用程序定义属性"（application-defined properties contextually associated with a distributed request or workflow execution）。

Baggage 可以用于"为遥测数据添加注释，向 metrics、traces 和 logs 添加上下文信息"（annotate telemetry, adding contextual information to metrics, traces, and logs）。

本规范遵循 [W3C Baggage Specification](https://w3c.github.io/baggage/)。

## 核心概念

在 OpenTelemetry 中，Baggage 是"一组描述用户定义属性的 name/value 对"（a set of name/value pairs describing user-defined properties）。

**重要约束**：在 Baggage 中，每个 name **MUST** 恰好与一个 value 关联（each name in Baggage MUST be associated with exactly one value）。这比 W3C 规范更严格，后者允许重复条目。

## 数据结构

### Names（名称）

**定义**：Baggage 的 name 可以是"任何有效的、非空的 UTF-8 字符串"（any valid, non-empty UTF-8 strings）。

**API 要求**：
- Language API **SHOULD NOT** 限制可以用作 baggage names 的字符串
- Propagators 可能会施加限制
- W3C Baggage 规范将名称限制为 RFC7230 Section 3.2.6 token 定义
- **强烈建议**使用字母数字名称（alpha-numeric names are strongly recommended）以确保兼容性

### Values（值）

**定义**：Baggage 的 value 可以是"任何有效的 UTF-8 字符串"（any valid UTF-8 strings）。

**API 要求**：
- Language API **MUST** 接受任何有效的 UTF-8 字符串
- API **MUST** 从 Get 操作返回相同的值（return the same value from Get）

### 大小写敏感性

Language API **MUST** 将 baggage names 和 values 都视为大小写敏感（treat both baggage names and values as case sensitive）。

**示例**：以下代码展示了大小写敏感行为：

```
baggage.Set("key", "value1")
baggage.Set("KEY", "value2")
// "key" 和 "KEY" 是不同的条目
```

### 不可变性

**要求**：Baggage 容器 **MUST** 是不可变的（The Baggage container MUST be immutable），以保持 Context 的不可变性。

所有修改操作（Set、Remove）都会返回一个新的 Baggage 实例，而不是修改现有实例。

## API 组成

Baggage API 由以下部分组成：
1. Baggage 逻辑容器
2. 用于在 Context 中与 Baggage 交互的函数

**关键要求**：Baggage API **MUST** 在没有安装 SDK 的情况下完全可用（The Baggage API MUST be fully functional in the absence of an installed SDK），以实现透明的跨进程传播。

## API 操作

### Get Value

**功能**：根据给定的 name 返回关联的 value，如果给定的 name 不存在则返回 null。

**参数**：
- **必需参数**：
  - `Name`（string）：要返回值的名称

**返回值**：
- 与给定 name 关联的 value
- 如果 name 不存在，返回 `null`

### Get All Values

**功能**：返回 Baggage 中的所有 name/value 对。

**返回值**：
- 返回不可变集合或迭代器，具体取决于编程语言
- 返回顺序 **MUST NOT** 是重要的（Order MUST NOT be significant）

**实现说明**：
- 可以返回不可变集合
- 可以返回迭代器
- 选择取决于目标语言的惯用模式

### Set Value

**功能**：接受一个 name 和一个 value 作为输入，返回包含新值的新 Baggage 实例。

**参数**：
- **必需参数**：
  - `Name`（string）：要设置的名称
  - `Value`（string）：要设置的值
- **可选参数**：
  - `Metadata`（string wrapper）：与 name-value 对关联的可选元数据。这是一个不透明的字符串包装器，没有语义含义（opaque wrapper for string with no semantic meaning）

**返回值**：
- 新的 Baggage 实例，包含新添加的 name/value 对

**实现说明**：
- 可以使用 Builder 模式实现
- 由于不可变性，必须返回新实例

### Remove Value

**功能**：接受一个 name 作为输入，返回不再包含该 name 的新 Baggage 实例。

**要求**：Baggage API **MUST** 提供此功能。

**参数**：
- **必需参数**：
  - `Name`（string）：要移除的名称

**返回值**：
- 新的 Baggage 实例，不再包含指定的 name

## Context 交互

### 基本 Context 操作

对于不直接操作 Context 的实现，**MUST** 提供以下功能：

1. **Extract Baggage from Context**：从 Context 实例中提取 Baggage
2. **Insert Baggage to Context**：将 Baggage 插入到 Context 实例

**设计理由**：API 用户 **SHOULD NOT** 访问 Baggage API 实现使用的 Context Key（API users SHOULD NOT have access to the Context Key used by the Baggage API implementation）。

### 隐式 Context 传播

对于支持隐式 Context 传播的语言，API **SHOULD** 还提供：

1. **Get currently active Baggage**：从隐式 context 获取当前活动的 Baggage
2. **Set currently active Baggage**：将 Baggage 设置为隐式 context 中的当前活动 Baggage

**实现方式**：这些功能 **MAY** 通过以下方式暴露：
- baggage 模块上的静态方法
- BaggageUtilities 类
- Baggage 类本身

**实现要求**：在可能的情况下，**SHOULD** 在 API 层完全实现这些功能（SHOULD be fully implemented in the API when possible）。

### Clear Baggage（清除 Baggage）

**要求**：Baggage API **MUST** 提供一种从 context 中移除所有 baggage 条目的方法，以避免将 name/value 对发送到不受信任的进程。

**实现方式**：
1. 设置一个空的 Baggage 对象
2. 提供接受 Context 作为输入并返回不含 Baggage 的新 Context 的 API

**安全考虑**：此功能对于防止敏感信息泄露到不受信任的进程至关重要。

## 传播（Propagation）

### 跨边界传播

Baggage **MAY** 跨进程边界或任意边界传播（Baggage MAY be propagated across process boundaries or across any arbitrary boundaries）。

### W3C Baggage 规范实现

**要求**：API 层或扩展包 **MUST** 包含实现 [W3C Baggage Specification](https://w3c.github.io/baggage/) 的 `TextMapPropagator`。

**相关规范**：
- Propagators Distribution
- Environment Variable Carriers

### Metadata 处理

**当前状态**：W3C baggage 规范目前不为可选的 metadata 分配语义含义（W3C baggage specification does not currently assign semantic meaning to the optional metadata）。

**Extract 操作**：
- Propagator **should** 将所有 metadata 存储为每个条目的单个 metadata 实例（store all metadata as a single metadata instance per entry）

**Inject 操作**：
- Propagator **should** 按照 W3C 规范格式附加 metadata（append the metadata per the W3C specification format）

## 冲突解决（Conflict Resolution）

**规则**：如果添加新的 name/value 对，并且其 name 与现有 name 相同，则新对 **MUST** 优先（the new pair MUST take precedence）。

**具体行为**：
- 值被替换为添加的值
- 无论该值是本地生成的还是远程接收的，都适用此规则（regardless of whether locally generated or received remotely）

**实现含义**：
- 这确保了一致的覆盖语义
- 最后的 Set 操作总是胜出
- 不考虑值的来源

## SDK 独立性

**关键要求**：Baggage API **MUST** 在没有安装 SDK 的情况下完全可用（The Baggage API MUST be fully functional in the absence of an installed SDK）。

**设计理由**：
- 实现透明的跨进程传播
- 允许库和框架在不依赖 SDK 的情况下使用 Baggage
- 确保 Baggage 可以在整个分布式系统中传播，即使某些服务没有完整的 OpenTelemetry SDK

## 规范一致性级别

本规范使用 RFC 2119 关键词来表示要求级别：

- **MUST** / **MUST NOT**：绝对要求，必须遵守
- **SHOULD** / **SHOULD NOT**：强烈建议，但在特定情况下可以有充分理由偏离
- **MAY**：可选，实现可以选择是否包含此功能

## 参考资料

- [W3C Baggage Specification](https://w3c.github.io/baggage/)
- [W3C Baggage Rationale](https://w3c.github.io/baggage/#baggage-rationale)
- [RFC7230 Section 3.2.6](https://tools.ietf.org/html/rfc7230#section-3.2.6) - Token Definition
- [RFC 2119](https://tools.ietf.org/html/rfc2119) - Key words for use in RFCs to Indicate Requirement Levels