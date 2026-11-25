# Metrics API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/api/

## 目录

- [概述](#概述)
- [MeterProvider](#meterprovider)
- [Meter](#meter)
- [Instrument](#instrument)
  - [标识参数](#标识参数)
  - [Instrument 名称语法](#instrument-名称语法)
  - [Unit（单位）](#unit单位)
  - [Description（描述）](#description描述)
  - [Advisory 参数](#advisory-参数)
- [同步与异步 Instrument](#同步与异步-instrument)
  - [同步 Instrument API 参数](#同步-instrument-api-参数)
  - [异步 Instrument API 参数](#异步-instrument-api-参数)
- [Instrument 类型](#instrument-类型)
  - [Counter（同步，Stable）](#counter同步stable)
  - [Asynchronous Counter（异步，Stable）](#asynchronous-counter异步stable)
  - [Histogram（同步，Stable）](#histogram同步stable)
  - [Gauge（同步，Stable）](#gauge同步stable)
  - [Asynchronous Gauge（异步，Stable）](#asynchronous-gauge异步stable)
  - [UpDownCounter（同步，Stable）](#updowncounter同步stable)
  - [Asynchronous UpDownCounter（异步，Stable）](#asynchronous-updowncounter异步stable)
- [通用 Instrument 操作](#通用-instrument-操作)
  - [Enabled](#enabled)
  - [Bind](#bind)
- [Measurement](#measurement)
  - [多 Instrument 回调](#多-instrument-回调)
- [兼容性要求](#兼容性要求)
- [并发要求](#并发要求)
- [状态汇总](#状态汇总)

---

## 概述

Metrics API 由三个核心抽象组成，形成层级结构：

1. **MeterProvider** — 入口点，提供对 Meter 的访问
2. **Meter** — 创建 Instrument
3. **Instrument** — 上报 Measurement（测量值）

这三个组件的职责明确分离：MeterProvider 负责配置，Meter 负责创建 Instrument，Instrument 负责记录实际的测量值。

---

## MeterProvider

**状态：Stable**

MeterProvider 是 Metrics API 的入口点。全局默认的 MeterProvider SHOULD 从一个中心位置可访问。

### 操作：Get a Meter

MeterProvider 唯一必须支持的操作是获取一个 `Meter`，接受以下参数：

| 参数 | 类型 | 是否必须 | 说明 |
|---|---|---|---|
| `name` | string | 必须 | Instrumentation Scope 的名称，例如 `io.opentelemetry.contrib.mongodb` |
| `version` | string | 可选 | Instrumentation Scope 的版本，例如 `1.0.0` |
| `schema_url` | string | 可选 | Schema URL（自 1.4.0 起支持） |
| `attributes` | key-value pairs | 可选 | Instrumentation Scope 的属性（自 1.13.0 起支持），可为零个或多个 |

#### Meter 的唯一性

- **相同（Identical）的 Meter**：所有参数完全相等时，两个 Meter 被视为相同。
- **不同（Distinct）的 Meter**：至少有一个参数不同时，两个 Meter 被视为不同。

---

## Meter

**状态：Stable**

Meter 负责创建 Instrument。**配置不是 Meter 的职责** — 配置属于 MeterProvider 的职责。

Meter MUST 提供以下七种 Instrument 的创建函数：

| Instrument 类型 | 类别 |
|---|---|
| Counter | 同步 |
| Asynchronous Counter | 异步 |
| Histogram | 同步 |
| Gauge | 同步 |
| Asynchronous Gauge | 异步 |
| UpDownCounter | 同步 |
| Asynchronous UpDownCounter | 异步 |

---

## Instrument

### 标识参数

每个 Instrument 由以下参数唯一标识：

| 参数 | 状态 | 是否必须 | 说明 |
|---|---|---|---|
| `name` | Stable | 必须 | Instrument 的名称 |
| `kind` | Stable | 必须 | Instrument 的类型（Counter、Histogram 等）及同步/异步属性 |
| `unit` | Stable | 可选 | 测量单位 |
| `description` | Stable | 可选 | 人类可读的文本描述 |
| `advisory` | Mixed | 可选 | 给 SDK 实现的可选提示参数 |

语言层面的类型区分（如 integer vs. float）也被视为标识参数的一部分。

---

### Instrument 名称语法

Instrument 名称 MUST 满足以下 ABNF 语法规则：

```abnf
instrument-name = ALPHA *254( "_" / "." / "-" / "/" / ALPHA / DIGIT )

ALPHA = %x41-5A / %x61-7A   ; A-Z / a-z（大小写字母）
DIGIT = %x30-39              ; 0-9（数字）
```

具体规则如下：

- MUST NOT 为 null 或空字符串
- MUST 使用大小写不敏感（case-insensitive）的 ASCII 字符
- 第一个字符 MUST 为字母（alphabetic）
- 后续字符 MUST 为字母、数字，或以下符号之一：`_`、`.`、`-`、`/`
- MUST NOT 超过 255 个字符

API SHOULD NOT 对 `name` 参数进行校验，校验逻辑由 SDK 实现负责。

---

### Unit（单位）

- 类型：大小写敏感（case-sensitive）的 ASCII 字符串
- 最大长度：63 个字符
- API 将其视为不透明字符串（opaque），不做解析或校验

API SHOULD NOT 对 `unit` 参数进行校验。

---

### Description（描述）

- MUST 支持 BMP（Basic Multilingual Plane，Unicode 第 0 平面）字符
- MUST 支持至少 1023 个字符
- API 将其视为不透明字符串（opaque），不做解析

---

### Advisory 参数

**状态：Mixed（混合）**

Advisory 参数是对 SDK 实现的可选提示。实现 MAY 忽略这些参数；SDK MUST 按 SDK 规范处理这些参数。

#### ExplicitBucketBoundaries

**状态：Stable**

- 数据类型：`double[]`（浮点数数组）
- 适用范围：仅适用于 `Histogram` Instrument
- 含义：为显式桶直方图聚合（explicit-bucket histogram aggregation）提供推荐的桶边界集合

#### Attributes

**状态：Development**

- 数据类型：attribute key 列表
- 适用范围：所有 Instrument 类型
- 含义：推荐用于生成指标的属性键集合

---

## 同步与异步 Instrument

Instrument 分为两大类：**同步（Synchronous）** 和 **异步（Asynchronous）**。注意：此处的"异步"与编程语言中的异步编程模式无关。

### 同步 Instrument

- 与业务逻辑 **内联调用（inline with business logic）**
- 测量值 **CAN** 与当前 `Context` 关联
- 适用于：Counter、Histogram、Gauge、UpDownCounter

### 异步 Instrument

- 通过注册 **回调函数（callback）** 工作，回调仅在按需采集时被调用
- 测量值 **CANNOT** 与 `Context` 关联
- 适用于：Asynchronous Counter、Asynchronous Gauge、Asynchronous UpDownCounter

---

### 同步 Instrument API 参数

同步 Instrument 在创建时 MUST 接受以下参数：

| 参数 | 是否必须 | 说明 |
|---|---|---|
| `name` | 必须（用户必须提供） | Instrument 名称 |
| `unit` | 可选 | 测量单位 |
| `description` | 可选 | 描述文本 |
| `advisory` 参数 | 可选 | SDK 提示参数 |

API SHOULD NOT 对 `name`、`unit`、`advisory` 参数进行校验。

---

### 异步 Instrument API 参数

异步 Instrument 在创建时 MUST 接受以下参数（在同步参数基础上增加）：

| 参数 | 是否必须 | 说明 |
|---|---|---|
| `name` | 必须 | Instrument 名称 |
| `unit` | 可选 | 测量单位 |
| `description` | 可选 | 描述文本 |
| `advisory` 参数 | 可选 | SDK 提示参数 |
| `callback` 函数 | 可选 | 零个或多个回调函数（MUST 支持可变数量） |

#### 回调函数（Callback）的要求

- 回调函数 SHOULD 在创建时注册，也可在创建后注册（创建后注册 MUST 支持注销/unregistration）
- "每个当前已注册的 Callback **MUST** 在每次采集期间被精确调用一次（evaluated exactly once）"
- 回调函数 SHOULD 是可重入安全的（reentrant safe）
- 回调函数 SHOULD NOT 占用无限长时间（indefinite time）
- 回调函数 SHOULD NOT 对同一属性集合（same attributes）进行重复观测（duplicate observations）
- 同一回调函数中的所有观测值 MUST 使用完全相同的时间戳（identical timestamps）上报，被视为发生在同一时刻
- 创建后注册的回调 MAY 与多个 Instrument 关联（需在注册时声明关联的 Instrument 集合）
- API SHOULD 提供向回调函数传递 `state`（状态对象）的方式

---

## Instrument 类型

### Counter（同步，Stable）

**用途**：仅支持非负（non-negative）增量计数。

**适用场景**：
- 接收的字节数（bytes received）
- 完成的请求数（requests completed）
- 创建的账户数（accounts created）
- HTTP 5xx 错误数

**操作：Add**

| 参数 | 类型 | 说明 |
|---|---|---|
| increment | numeric | 非负数值（期望为非负值） |
| attributes | key-value pairs | 可变数量的属性 |

- SHOULD NOT 返回任何值（或仅返回虚拟值）

**代码示例（Python）：**
```python
exception_counter.add(1, {"exception_type": "IOError", "handled_by_user": True})
```

**代码示例（C#）：**
```csharp
counterExceptions.Add(1, ("exception_type", "FileLoadException"), ("handled_by_user", true));
```

---

### Asynchronous Counter（异步，Stable）

**用途**：通过回调上报单调递增（monotonically increasing）的绝对值。

**适用场景**：
- CPU 时间（CPU time）
- 页面错误数（page faults）

**重要区别**：与 `Counter.Add()` 接受 delta（增量）不同，"回调函数上报的是 counter 的绝对值（absolute value）"，由 SDK 根据连续测量值的差值计算增量。

**代码示例（Python）：**
```python
def pf_callback(result):
    result.Observe(37741921, ("pid", 4), ("bitness", 64))

meter.create_observable_counter(
    name="PF",
    description="process page faults",
    callback=pf_callback
)
```

---

### Histogram（同步，Stable）

**用途**：记录任意的、具有统计意义的数值（statistically meaningful arbitrary values）。

**适用场景**：
- 请求持续时间（request duration）
- 响应负载大小（response payload size）

**操作：Record**

| 参数 | 类型 | 说明 |
|---|---|---|
| value | numeric | 非负数值（期望为非负值） |
| attributes | key-value pairs | 可变数量的属性 |

- SHOULD NOT 返回任何值

**代码示例（Python）：**
```python
http_server_duration.Record(50, {"http.request.method": "POST", "url.scheme": "https"})
```

---

### Gauge（同步，Stable）

**用途**：在值发生变化时记录非加和型（non-additive）的当前值。

**适用场景**：
- 订阅背景噪音级别的变更事件（subscribe to change events for the background noise level）
- CPU 风扇转速（CPU fan speed）

**选择指南**：
- 若值是**加和型（additive）**，应使用 `UpDownCounter` 而非 `Gauge`
- 若通过**访问器（accessor）** 方式获取值，应使用 `Asynchronous Gauge` 而非同步 `Gauge`
- `Gauge` 适用于**订阅变更事件**的场景

**操作：Record**

| 参数 | 类型 | 说明 |
|---|---|---|
| value | numeric | 当前的绝对数值（current absolute numeric value） |
| attributes | key-value pairs | 可变数量的属性 |

**代码示例（Java）：**
```java
backgroundNoiseLevel.record(4.3, roomA);
```

---

### Asynchronous Gauge（异步，Stable）

**用途**：通过回调上报非加和型（non-additive）的观测值。

**适用场景**：
- 当前室温（current room temperature）
- CPU 风扇转速（CPU fan speed）

**代码示例（Python）：**
```python
meter.create_observable_gauge(
    name="cpu.frequency",
    description="the real-time CPU clock speed",
    callback=cpu_frequency_callback,
    unit="GHz",
    value_type=float
)
```

---

### UpDownCounter（同步，Stable）

**用途**：支持正向和负向增量（increments and decrements）。

**适用场景**：
- 活跃请求数（active request count / number of active requests）
- 队列深度（queue depth）
- 集合大小（collection size）
- 内存中的项数（items in a queue）

**选择指南**：
- 若值是**单调递增（monotonically increasing）**的，SHOULD 使用 `Counter` 而非 `UpDownCounter`
- 若已有预计算好的绝对值，SHOULD 使用 `Asynchronous UpDownCounter`

**操作：Add**

| 参数 | 类型 | 说明 |
|---|---|---|
| value | numeric | 任意数值（正数或负数均可） |
| attributes | key-value pairs | 可变数量的属性 |

**代码示例（Python）：**
```python
# 增加
items_counter.add(1, {"color": color, "material": material})

# 减少
items_counter.add(-1, {"color": color, "material": material})
```

---

### Asynchronous UpDownCounter（异步，Stable）

**用途**：通过回调上报加和型（additive）但非单调递增的绝对值。

**适用场景**：
- 进程堆大小（process heap size）
- 无锁循环缓冲区中的近似项数（approximate number of items in a lock-free circular buffer）

**重要说明**：回调上报的是**绝对值（absolute value）**；变化速率（rate of change）由 SDK 通过连续测量值的差值（successive measurement deltas）推导得出。

**代码示例（C#）：**
```csharp
meter.CreateObservableUpDownCounter<UInt64>(
    "memory.physical.free",
    () => WMI.Query("FreePhysicalMemory")
);
```

---

## 通用 Instrument 操作

### Enabled

**适用范围**：同步 Instrument
**状态**：SHOULD 提供

`Enabled` 操作允许调用方在实际记录之前，检查该 Instrument 当前是否已启用（enabled），以避免在 Instrument 被禁用时执行昂贵的计算。

**行为规范**：
- 返回语言惯用的布尔类型值
- 返回值**并非静态不变，可能随时间变化**；调用方 SHOULD 在每次记录前都进行检查，而非缓存结果
- 当前不要求传入任何参数，但 API 设计 MUST 具备接受未来新增参数的扩展性

**使用示例**：
```python
# 检查是否启用，再执行昂贵计算
if my_counter.enabled():
    expensive_value = compute_expensive_value()
    my_counter.add(expensive_value, attributes)
```

---

### Bind

**适用范围**：同步 Instrument
**状态**：Development（MAY 提供）

`Bind` 操作将固定的属性集合（fixed attribute set）预先绑定到一个 Bound Instrument，使后续记录操作无需每次传递属性，从而消除每次记录时的属性处理开销。

**参数**：
- `attributes`：可变数量的属性（variable number of attributes，包括零个）

**返回值**：
- 返回一个 Bound Instrument，该 Bound Instrument 支持对应 Instrument 类型的核心记录操作（Add 或 Record）
- Bound Instrument 上的测量值 CAN 与当前 `Context` 关联

**代码示例（Java）：**
```java
// 创建绑定了固定属性 roll.value=1 的 Bound Instrument
var face1 = rolls.bind(Attributes.of(AttributeKey.longKey("roll.value"), 1L));

// 后续直接调用，无需每次传入属性
face1.add(1);
```

---

## Measurement

Measurement（测量值）封装了以下内容：

| 字段 | 说明 |
|---|---|
| value | 测量的数值 |
| attributes | 与该测量值关联的属性集合 |

---

### 多 Instrument 回调

**状态**：API MAY 支持

当多个 Instrument 的测量值需要通过同一昂贵系统调用（如读取 `/proc` 文件）获取时，API MAY 支持使用单个回调函数同时观测多个 Instrument。

**规范要求**：
- 注册时 SHOULD 接受一个回调函数以及与其关联的 Instrument 列表
- 当测量值来自昂贵的数据获取路径时，RECOMMENDED 使用此方式

**代码示例（Python）：**
```python
# 为 usage 和 pressure 两个 Instrument 注册同一回调
meter.register_callback([self.usage, self.pressure], self.observe)
```

---

## 兼容性要求

- 所有 Metrics 组件 SHOULD 允许在不破坏兼容性的前提下添加新 API
- 所有 Metrics API SHOULD 允许在不破坏兼容性的前提下（尽可能地）添加可选参数

---

## 并发要求

MeterProvider、Meter 和 Instrument 的所有方法 MUST 在文档中声明其实现需要支持并发安全（safe for concurrent use）。

---

## Instrument 类型对比

以下表格汇总了七种 Instrument 的关键特征：

| Instrument | 类别 | 操作 | 值类型 | 典型用途 |
|---|---|---|---|---|
| Counter | 同步 | Add（>= 0） | 单调递增 delta | 请求数、字节数 |
| Asynchronous Counter | 异步 | Callback（绝对值） | 单调递增 | CPU 时间、页面错误 |
| Histogram | 同步 | Record（>= 0） | 任意统计分布 | 请求延迟、响应大小 |
| Gauge | 同步 | Record（当前值） | 非加和型瞬时值 | 噪音级别、风扇转速 |
| Asynchronous Gauge | 异步 | Callback（绝对值） | 非加和型瞬时值 | 室温、CPU 频率 |
| UpDownCounter | 同步 | Add（任意符号） | 可增减的加和型值 | 活跃请求数、队列深度 |
| Asynchronous UpDownCounter | 异步 | Callback（绝对值） | 可增减的加和型值 | 堆大小、缓冲区项数 |

---

## 状态汇总

| 组件 / 功能 | 状态 |
|---|---|
| MeterProvider | Stable |
| Meter | Stable |
| Counter | Stable |
| Asynchronous Counter | Stable |
| Histogram | Stable |
| Gauge | Stable |
| Asynchronous Gauge | Stable |
| UpDownCounter | Stable |
| Asynchronous UpDownCounter | Stable |
| `ExplicitBucketBoundaries` advisory 参数 | Stable |
| `Attributes` advisory 参数 | Development |
| `Bind` 操作 | Development |
| Instrument 标识中的 `advisory` 参数 | Mixed |
