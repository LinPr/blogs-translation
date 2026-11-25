# TraceState 处理规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/tracestate-handling/

## 概述

本规范定义了 OpenTelemetry（OTel）生态系统如何在 W3C TraceContext 的 TraceState 头字段中存储和管理值。所有 OTel 相关的值必须整合到单一条目中，使用 `ot` 作为键名。

---

## 数据结构

### TraceState 条目格式

OTel 在 TraceState 中的所有值必须存放在单一的 `ot` 键条目下，格式为分号分隔的键值对列表。

示例：
```
ot=p:8;r:62
ot=foo:bar;k1:13
```

### ABNF 语法定义

```abnf
list        = list-member *( ";" list-member )
list-member = key ":" value
```

语法参考 [RFC5234](https://tools.ietf.org/html/rfc5234)，与 W3C TraceContext 标准保持一致。

### 约束规则

- 完整列表的长度 **MUST NOT** 超过 256 个字符
- 列表中的键 **MUST** 唯一（不得重复）
- 仪表化库（instrumentation libraries）和客户端 **MUST NOT** 使用 `ot` 条目；它们必须定义自己专属的条目

---

## Key 格式规范

Key（键）是描述某个 OTel 关注点（concern）的标识符，例如 `p`、`ts`、`s1`。

### ABNF 语法

```abnf
key     = lcalpha *(lcalpha / DIGIT)
lcalpha = %x61-7A ; a-z
```

### 规则

- 键 **MUST** 仅由小写字母（a-z）和数字（0-9）组成
- 键 **MUST** 以小写字母开头
- 键 **MUST** 在 OTel 规范中有正式定义；使用未定义的键是被禁止的

---

## Value 格式规范

Value（值）是与对应键关联的不透明字符串。

### ABNF 语法

```abnf
value   = *(chr)
chr     = ucalpha / lcalpha / DIGIT / "." / "_" / "-"
```

其中：
- `ucalpha` = 大写字母 A-Z
- `lcalpha` = 小写字母 a-z
- `DIGIT`   = 数字 0-9
- 允许的特殊字符：`.`（点）、`_`（下划线）、`-`（连字符）

### 长度说明

单个 value 本身没有硬性最大长度限制，但鉴于整个列表被限制在 256 个字符以内，建议使用较短的值。

---

## 设置值（Setting Values）

更新操作 **MUST** 在现有 `ot` 条目内完成，以避免覆盖其他关注点（concern）的数据。

### 添加新键值对

```
原始：ot=p:8;r:62
添加 k1:13 后：ot=p:8;r:62;k1:13
```

### 更新已有键值对

更新时不要求保留原有顺序：

```
原始：ot=p:8;k1:7;r:62
更新 k1 为 13 后：ot=p:8;r:62;k1:13
```

### 超出长度限制时的处理

如果操作会导致条目超过 256 个字符：

- SDK **SHOULD** 中止操作并向用户发出错误信号
- 推荐的实现模式是返回一个布尔型成功指示符

推荐的函数签名模式（以 Go 为例）：

```go
traceState, ok := SetTraceStateValue(traceState, value)
if ok {
    // 更新成功
} else {
    // 更新失败，已超出长度限制
}
```

---

## 预定义子键（Predefined Sub-keys）

### `th` — 采样阈值（Sampling Threshold）

`th` 子键用于传递有效的采样概率信息。

#### 值格式

- 取值为 1 至 14 位小写十六进制数字

#### 解码方式

1. 将值扩展（用尾部零填充）至 14 位十六进制数字
2. 解析为 56 位无符号整数，即为拒绝阈值（rejection threshold）

示例：`th:c` → 扩展为 `c0000000000000` → 56 位整数 = 拒绝阈值

#### 采样决策逻辑

- 若 `randomness < threshold`，则该 span **不被采样**
- `th:0` 表示 100% 采样（无拒绝）

#### 关键公式

设 `MaxAdjustedCount = 2^56`，则：

```
Probability    = (MaxAdjustedCount - Threshold) / MaxAdjustedCount
Threshold      = MaxAdjustedCount * (1 - Probability)
AdjustedCount  = MaxAdjustedCount / (MaxAdjustedCount - Threshold)
```

#### 示例

| `th` 值 | 扩展后（14位） | 拒绝百分比 | 采样概率 |
|---------|--------------|-----------|---------|
| `0`     | `00000000000000` | 0%        | 100%    |
| `c`     | `c0000000000000` | 75%       | 25%     |

---

### `rv` — 显式随机值（Explicit Randomness Value）

`rv` 子键提供一个替代的随机性来源，用于代替从 TraceID 中提取随机性。

#### 值格式

- **MUST** 为恰好 14 位小写十六进制数字
- 指定使用小写是为了允许与 TraceID 和阈值进行直接的字典序（lexicographical）比较

#### 行为规则

- 一旦与某个 TraceID 关联后，该值 **SHOULD NOT** 从 OpenTelemetry TraceState 中被删除
- 一旦与某个 TraceID 关联后，该值 **SHOULD NOT** 被修改
- 这些约束确保了跨信号（signals）的一致采样行为

#### 使用方式

`rv` 的值以与 TraceID 最低有效 56 位相同的方式参与采样比较：

```
if rv_value < threshold → 不采样
if rv_value >= threshold → 采样
```

#### 示例

```
ot=rv:6e6d1a75832a2f
```

- 56 位无符号整数值：`0x6e6d1a75832a2f`
- 占 `2^56` 的比例：约 43.1%
- 含义：对于采样概率在约 56.9% 到 100% 范围内的采样器，此 span 将被持续正采样
  （即阈值从 `0x6e6d1a75832a2f` 降至 `0` 时均会采样）

---

## 规范要求汇总

| 要求 | 级别 | 描述 |
|------|------|------|
| `ot` 条目总长度 | MUST NOT | 不超过 256 个字符 |
| `ot` 条目内的键 | MUST | 唯一，不重复 |
| 仪表化库使用 `ot` 键 | MUST NOT | 仪表化库不得使用此保留条目 |
| 键的字符集 | MUST | 仅小写字母和数字，且以字母开头 |
| 键的定义来源 | MUST | 必须在 OTel 规范中正式定义 |
| 超出长度时的行为 | SHOULD | 中止操作并向用户发出信号 |
| `rv` 子键值格式 | MUST | 恰好 14 位小写十六进制数字 |
| `rv` 值的生命周期 | SHOULD NOT | 与 TraceID 关联后不应被删除或修改 |

---

## 与 W3C TraceContext 的关系

本规范在 W3C TraceContext 标准定义的 TraceState 框架内运作。OTel 通过将所有内部关注点（concern）整合到单一的 `ot` 键条目，实现了与其他系统的共存，避免了对 TraceState 空间的过度占用。

规范同时承认多租户语法（`tenant@` 前缀）的存在，但未定义其解释方式。
