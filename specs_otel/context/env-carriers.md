# 环境变量 Carriers 规范

> 原文: https://opentelemetry.io/docs/specs/otel/context/env-carriers/

## 状态

**Release Candidate（发布候选）**

---

## 目的与适用范围

本规范扩展了 [API Propagators 规范](../context/api-propagators.md)，定义了 `TextMapPropagator` 如何将环境变量作为 carrier（载体）使用。

环境变量 carrier 适用于以下场景：网络协议不适用时，如批处理系统、CI/CD 流水线环境以及命令行工具。

---

## 传播机制

### Carrier 职责

Carrier（载体）MUST 满足以下要求：

- **格式无关性**：MUST 与传播格式无关（format-agnostic）
- **值透明性**：MUST 将值视为不透明字符串（opaque strings）
- **禁止格式逻辑**：MUST NOT 对传播格式施加任何特定逻辑，包括验证、解析以及格式约束

### Propagator 职责

对于 W3C Trace Context 或 W3C Baggage 等具体传播格式，Propagator 负责：

- 选择与 carrier 配合使用的 key 名称
- 强制执行该传播格式的命名约定
- 对值进行验证和解析
- 应用截断或其他格式专属行为

### 禁止生成子进程

实现 MUST NOT 在执行环境变量上下文传播过程中生成（spawn）子进程。

### 操作指南文档

各语言实现 SHOULD 提供相关操作指南文档，内容应涵盖：

- 初始化时的上下文提取（initialization-time extraction）
- 子进程环境处理（child process environment handling）
- 安全注意事项（security considerations）

---

## Key 名称规范化（Key Name Normalization）

### 规范化规则

实现对 `Get`、`Set`、`Keys` 操作 MUST 对 key 名称进行规范化。规范化步骤按序执行如下：

1. 若 key 名称为空，将其替换为 `_`
2. 将所有 ASCII 字母转换为大写
3. 将所有非 ASCII 字母、非数字、非 `_` 的字符替换为 `_`
4. 若规范化结果以 ASCII 数字开头，在其前面添加前缀 `_`

规范化后的 key 名称匹配如下正则表达式：

```
^[A-Z_][A-Z0-9_]*$
```

### 各操作的规范化要求

| 操作 | 要求 |
|------|------|
| `Set` | MUST 使用 propagator 提供的 key 的规范化形式进行写入 |
| `Get` | MUST 对请求的 key 进行规范化；MUST 使用规范化后的 key 从 carrier 中读取 |
| `Keys` | MUST 仅返回已规范化的 key 名称 |

### 规范化示例

当 propagator 请求 key `x-b3-traceid` 时：

- `Get` 操作将其规范化为 `X_B3_TRACEID`
- `Get` 操作使用 `X_B3_TRACEID` 从环境变量中读取

**重要约束**：MUST NOT 直接读取名为 `x-b3-traceid` 的非规范化环境变量，即使该名称规范化后与目标 key 相同。

### 平台特性说明（Windows）

在大小写不敏感（case-insensitive）的平台上，对规范化后的 `TRACEPARENT` 的查找，可能匹配到以 `traceparent`（小写）存储的环境变量。

### 标准依据

此规范化规则与 POSIX.1-2024 第 8 节中的环境变量命名规则对齐。

---

## 操作指南（非规范性）

### 不可变性最佳实践

- 应在初始化时（initialization time）读取与上下文相关的环境变量
- 启动后应避免在父进程环境中修改这些环境变量

### 子进程生成模式

推荐的子进程生成（child process spawning）模式如下：

1. 复制当前的环境变量集合
2. 在副本中注入上下文（inject context），修改该副本
3. 使用修改后的副本生成子进程
4. 子进程在启动时从环境变量中提取上下文（extract context）
5. 若需生成多个具有不同上下文的子进程，需为每个子进程维护独立的环境变量副本

**注意**：应用代码负责从 SDK 接收上下文，并将其传递给生成机制（spawning mechanism）。

### 安全注意事项

- 环境变量对进程内所有代码可见
- 在许多操作系统上，拥有适当权限的其他进程或用户也可访问环境变量
- **通过环境变量进行的上下文传播不适合传播敏感信息**
- 多租户环境（multi-tenant environments）存在更高的暴露风险

---

## 实现指南（非规范性）

### 复用现有 `TextMapPropagator`

现有的 `TextMapPropagator` 可与以下组件配合使用：

- 特定于环境变量的 carrier 实现
- 特定于环境变量的 `Getter` 和 `Setter` 实现
- 自身实现了上述操作的 carrier 类型

### 规范化职责归属

无论由哪个组件执行 `Get`、`Set` 或 `Keys` 操作，该组件即拥有规范化（normalization）的执行责任。

各语言专属的辅助工具（language-specific helpers）仅被期望处理该语言实现所支持的 carrier 形态（carrier shapes）。

---

## 参考实现

各语言的参考实现位置如下：

| 语言 | 实现位置 |
|------|---------|
| .NET | `OpenTelemetry.Api/Context/Propagation/EnvironmentVariableCarrier.cs` |
| C++ | `api/include/opentelemetry/context/propagation/environment_carrier.h` |
| Go | `opentelemetry-go-contrib/propagators/envcar` |
| Java | `opentelemetry-java/api/incubator/.../propagation` |
| JavaScript | `experimental/packages/opentelemetry-propagator-env-carrier` |
| Python | `opentelemetry/propagators/_envcarrier.py` |
| Swift | `OpenTelemetrySdk/Trace/Propagation/EnvironmentContextPropagator.swift` |

---

## 交叉引用

- [API Propagators 规范](../context/api-propagators.md) — 定义了基础的 `TextMapPropagator`、`Getter`、`Setter`、`Extract`、`Inject` 接口
- [Document Status 定义](../document-status.md) — 规范状态说明
- POSIX.1-2024, Section 8 — 环境变量命名规则
