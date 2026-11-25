# Logs No-Op 实现规范

> 原文: https://opentelemetry.io/docs/specs/otel/logs/noop/

## 状态

**稳定（Stable）**

---

## 概述

No-Op（空操作）实现为用户提供了一种禁用 OpenTelemetry Logs API 执行实际操作的方式，同时将计算开销降至最低，并且仍然完全符合 Logs API 接口约定。

当应用程序不需要实际收集日志遥测数据时，No-Op 实现充当一个合法但惰性的占位符——接受所有调用而不报错，同时不产生任何输出。

---

## 通用要求

以下要求适用于所有 No-Op 组件：

1. **每种语言实现 MUST 提供一个 No-Op 实现。**

2. **所有 No-Op 组件 MUST NOT 持有任何配置或运行时状态（configuration or operational state）。**
   No-Op 组件是完全无状态的——它们不保存任何数据，不跟踪任何配置项，也不维护任何运行时信息。

3. **所有 No-Op 操作 MUST 接受所有已定义的参数（all defined parameters）。**
   即使是 No-Op 实现，也必须在签名上与实际实现保持一致，接受所有规范中定义的入参。

4. **所有 No-Op 操作 MUST NOT 校验（validate）任何已接收的参数。**
   No-Op 实现不做任何参数有效性检查，直接忽略所有入参内容。

5. **所有 No-Op 操作 MUST NOT 返回任何非空错误（non-empty error），也 MUST NOT 记录任何日志消息（log any message）。**
   No-Op 操作必须静默地成功——不抛出异常，不返回错误对象（或返回空/nil 错误），不向任何输出流写入任何内容。

---

## LoggerProvider

`LoggerProvider` 的 No-Op 实现需满足以下规范要求：

### 实例创建

- **MUST 允许创建多个 `LoggerProvider` 实例。**
  No-Op 的 `LoggerProvider` 必须支持被多次实例化。

- 由于所有实例均共享相同的空状态（empty state），No-Op 实现 **MAY 对所有创建请求返回同一个 `LoggerProvider` 实例。**
  这是一种合法的优化——因为所有实例行为完全一致且无状态，复用单一实例与创建多个实例在语义上等价。

### Logger 创建

- **`LoggerProvider` MUST 支持创建 `Logger` 实例。**
  即使是 No-Op 实现，`LoggerProvider` 也必须提供创建 `Logger` 的能力（通常通过 `GetLogger` 或类似方法）。

- **每个通过 `LoggerProvider` 创建的 `Logger` MUST 是 No-Op `Logger` 的实例（见下文）。**
  `LoggerProvider` 返回的所有 `Logger` 对象必须是符合 No-Op 规范的 `Logger` 实现。

- 由于所有 `Logger` 实例共享相同的空状态，**`LoggerProvider` MAY 对所有创建请求返回同一个 `Logger` 实例。**
  与 `LoggerProvider` 实例复用的逻辑相同，复用单一 `Logger` 实例是合法的优化手段。

---

## Logger

`Logger` 的 No-Op 实现需满足以下规范要求：

| 操作 | 要求 |
|------|------|
| Emit LogRecord（发射日志记录） | MUST 支持 |
| Enabled（是否启用） | MUST 始终返回 `false` |

### Emit LogRecord

- **No-Op `Logger` MUST 支持按照 Logs API 定义来发射（emit）LogRecord。**
  即 `Logger` 的发射方法必须存在且可被调用，但实际上不执行任何操作——不写入任何存储，不传输任何数据，不产生任何副作用。

### Enabled

- **No-Op `Logger` 上的 `Enabled` 检查 MUST 始终返回 `false`。**

  `Enabled` 方法为调用方提供了一个快速路径（fast path）：调用方可以在实际构造 `LogRecord` 之前先调用 `Enabled`，若返回 `false` 则可跳过整个日志记录的构建过程，从而避免不必要的计算开销。

  No-Op 实现始终返回 `false`，表示该 `Logger` 处于非活跃状态，调用方应跳过日志记录的构建。

---

## 规范性关键词统计

以下为本规范中规范性关键词（normative keywords）的使用情况：

| 关键词 | 语义 | 在本规范中的使用次数 |
|--------|------|------------------|
| MUST | 绝对要求，必须满足 | 7 |
| MUST NOT | 绝对禁止，不得执行 | 3 |
| MAY | 可选行为，允许但不要求 | 3 |

> 关键词定义遵循 [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) 规范。

---

## 设计意图与使用场景

No-Op 实现的核心设计意图包括：

1. **接口兼容性**：No-Op 实现完整地满足 Logs API 的接口约定，这意味着任何接受 `LoggerProvider` 或 `Logger` 接口的代码，在传入 No-Op 实现时无需做任何修改即可正常运行。

2. **最小化计算开销**：通过始终返回 `false` 的 `Enabled` 方法，调用方可以完全跳过日志记录的构建，避免字符串格式化、对象分配等代价较高的操作。

3. **静默失败语义**：No-Op 实现不产生错误、不写日志，对调用方完全透明，适合在不需要遥测数据的环境中作为默认实现。

4. **无状态单例优化**：由于所有 No-Op 实例语义等价，实现可以复用同一实例，减少对象分配的开销。

---

## 相关规范

- [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api/)
- [OpenTelemetry Specification - Logs](https://opentelemetry.io/docs/specs/otel/logs/)
- [API and Minimal Implementation](https://opentelemetry.io/docs/specs/otel/overview/#api-and-minimal-implementation)
