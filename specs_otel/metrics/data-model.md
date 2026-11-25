# Metrics 数据模型规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/data-model/

---

## 概述

OTel Metrics 数据模型涵盖预聚合指标时间序列传输的协议规范与语义约定。它支持从现有系统导入数据以及向现有系统导出数据，还支持从 Span 或 Log 流生成指标。规范中明确定义了与 Prometheus 和 StatsD 的转换方式。

规范定义了三种保留语义的变换：

1. **时间重聚合（Temporal reaggregation）** — 将高频指标重新聚合为更长的时间区间。
2. **空间重聚合（Spatial reaggregation）** — 将带有不需要属性的指标折叠为更少属性的指标。
3. **Delta 转 Cumulative（Delta-to-Cumulative）** — 将基数状态成本从客户端转移到下游。

每个 OTLP 数据流都具有内在的可分解聚合函数，支持在时间和空间维度上进行合并。每个数据点携带两个有意义的时间戳。

---

## 三种交互模型

| 模型 | 作用 |
|---|---|
| Event Model（事件模型） | Instruments 通过它记录观测数据 |
| Timeseries Model（时间序列模型） | 后端存储数据的方式（有序时间戳/值对） |
| Metric Stream Model - OTLP（指标流模型） | 两者之间的传输格式 |

---

## Event Model（事件模型）

基础是 **Instruments**，通过事件记录观测值。原始事件在传输前经过转换。同一 Instrument 可以生成不同类型的 Metric Stream。主要数据是实时（同步）或按需（异步）观测到的 `(instrument, number)` 点。

---

## Timeseries Model（时间序列模型）

Timeseries 由以下内容定义：

- Metric name（指标名称）
- Attributes（属性/维度）
- Value type（值类型：integer、float 等）
- Unit of measurement（度量单位）

主要数据：有序的 `(timestamp, value)` 点。支持的值类型：

1. Counter（单调递增，Cumulative）
2. Gauge
3. Histogram
4. Exponential Histogram

---

## OTLP 协议数据模型

指标流被分组到 `Metric` 对象中，由以下内容标识：

- 源 `Resource` 属性
- Instrumentation `Scope`（库名、版本）
- 指标流 `name`

**`Metric` 对象的标识属性（Identifying properties）：**

- 数据点类型（`Sum`、`Gauge`、`Histogram`、`ExponentialHistogram`、`Summary`）
- `unit`
- `description` — 明确**不作为**标识属性
- 内在点属性：`AggregationTemporality`、`Monotonic`

**非标识属性（Non-identifying / extrinsic properties）：**

- Histogram bucket 边界
- ExponentialHistogram 的 scale 或 bucket 数量
- `Sum`/`Gauge` 内部的数值变体（float vs. integer）

`Metric` 内部的各个流由其 `Attributes` 集合标识。流内部的点由一个或两个时间戳标识（因类型而异）。

---

## MUST / SHOULD / MAY 要求

### Producer（生产者）要求

| 要求级别 | 内容 |
|---|---|
| SHOULD | 避免对同一 `name`、`Resource` 和 `Scope` 产生多个 `Metric` 标识。 |
| SHOULD（description 冲突） | "生产者 SHOULD 选择较长的字符串" |
| MAY（unit 冲突） | 可以转换单位以避免语义错误。 |
| SHOULD（unit 冲突且无法修复） | 应告知用户存在语义错误，并透传冲突数据。 |
| MAY（temporality 冲突） | 可以通过 Cumulative-to-Delta 或 Delta-to-Cumulative 转换 temporality。 |
| SHOULD（temporality 冲突且无法修复） | 应告知用户存在语义错误，并透传冲突数据。 |
| SHOULD（标识属性冲突） | 应告知用户存在语义错误，并透传冲突数据。 |
| SHOULD | 确保 bucket 索引落在有符号 32 位整数范围内。 |
| MAY | 对 ExponentialHistogram 使用非精确映射（精确函数较为复杂）。 |
| SHOULD | 使用映射函数，与正确结果的预期差值最多为 1。 |
| SHOULD | 在基于对数的映射中对 2 的精确幂应用特殊情况处理。 |

### Consumer（消费者）要求

| 要求级别 | 内容 |
|---|---|
| MAY | 可以拒绝包含语义错误的数据（每个 name/Resource/Scope 存在多个 `Metric` 标识）。 |
| MAY | 可以将部分可表示的 ExponentialHistogram bucket 索引中不可表示的边界四舍五入到最近值。 |
| SHOULD | 应拒绝 `scale` 和 bucket 索引会导致溢出/下溢的 ExponentialHistogram 数据。 |
| SHOULD（拒绝时） | 应在收到超出范围的数据时通过错误日志向用户发出警告。 |
| SHOULD | 应假定单一写入者，并在检测到多个写入者时消除重叠/去重。 |

### Stream / Collector（流/采集器）要求

| 要求级别 | 内容 |
|---|---|
| MUST | OTLP 中的所有指标数据流 MUST 有一个逻辑写入者。 |
| MUST | 指标流的聚合 MUST 在任何给定时间只从单一逻辑来源写入。 |
| SHOULD | OTel SDK 生产的指标数据流在任何给定时间点 SHOULD 具有全局唯一标识。 |
| SHOULD | Collectors SHOULD 在观测到重叠点时导出遥测数据（overlap observability）。 |
| SHOULD | Collectors SHOULD 在切换时使用插值修改 Sum 点（overlap interpolation）。 |
| SHOULD | Collectors SHOULD 消除点以避免重叠（overlap resolution）。 |

---

## Point Kinds（点类型）

### Sum

字段：

- `AggregationTemporality` — delta 或 cumulative
- `monotonic` 标志
  - Delta monotonic：reader SHOULD 期望非负值
  - Cumulative monotonic：reader SHOULD 期望值不小于前一个值
- 数据点，每个包含：
  - 独立的 `Attribute` 名称-值对
  - 数值（delta 或 cumulative 总和）
  - 时间窗口 `(start, end]`（end 包含，UNIX 纳秒）
  - `start` 时间戳："最能代表可能记录测量值的第一个可能时刻"
  - （可选）Exemplars
  - （可选）数据点标志（Data point flags）

Delta temporality：时间窗口不允许重叠。
Cumulative temporality：每个点应包含自开始时间以来的完整总和。

### Gauge

字段：

- 数据点，每个包含：
  - 独立的 `Attribute` 名称-值对
  - 采样值（例如当前 CPU 温度）
  - `time_unix_nano` — 采样时间
  - （可选）`start_time_unix_nano`
  - （可选）Exemplars
  - （可选）数据点标志

Gauge 点表示给定报告区间内最后采样的事件。Gauge 没有聚合语义；时间对齐使用"最后采样值"。聚合为 Histogram 需要显式用户配置。

### Histogram

字段：

- `AggregationTemporality` — delta 或 cumulative
- 数据点，每个包含：
  - 独立的 `Attribute` 名称-值对
  - 时间窗口 `(start, end]`
  - `count` — 总体数量
  - `sum` — 所有值的总和
  - （可选）`min`
  - （可选）`max`
  - （可选）Buckets：显式边界值 + 每个 bucket 的计数
  - （可选）Exemplars
  - （可选）数据点标志

**Bucket 包含性：** 上边界是包含的（除 `+Inf` 外）；下边界是不包含的。与使用包含下边界格式工作的导入/导出器在翻译时 SHOULD 忽略此规则。

Delta：报告后累积事件计数重置为零。Cumulative：持续累积，通过新的开始时间重置。

`min`/`max` 对 delta temporality 更有用；delta→cumulative 转换 min/max 是可行的，但 cumulative→delta 不可行。转换 Cumulative→Delta 时，`min`/`max` 可以被丢弃或以 Gauge 形式捕获。

没有 bucket 的 Histogram 仅通过 `sum` 和 `count` 传达总体信息（解释为单个 bucket `(-Inf, +Inf)`）。

### ExponentialHistogram

使用指数 bucket 边界的替代压缩表示。适用于具有较小相对误差的高动态范围数据。

与 `Histogram` 共享的所有字段（temporality、attributes、timestamps、`sum`、`count`、`min`、`max`、`exemplars`）行为相同。仅 bucket 结构不同。

**Scale 公式：**

```
base = 2**(2**(-scale))
```

各 scale 的 base 值：

| Scale | Base | 表达式 |
|---|---|---|
| 10 | 1.00068 | 2**(1/1024) |
| 3 | 1.09051 | 2**(1/8) |
| 1 | 1.41421 | 2**(1/2) |
| 0 | 2 | 2**1 |
| -1 | 4 | 2**2 |
| -4 | 65536 | 2**16 |

"完美子集"特性：某一 scale 下的 bucket 精确映射到更小 scale 下的 bucket，从而实现无损降采样。

**Bucket 结构：**

索引为 `index` 的 bucket 保存值 `(base**index, base**(index+1)]`。

- Bucket index 0：范围 `(1, base]`
- 正索引：绝对值 > `base`
- 负索引：绝对值 ≤ 1
- 相邻两个 2 的幂次之间有 `2**scale` 个 bucket

密集范围表示：`offset`（有符号整数）+ 计数数组，其中 `array[i]` = bucket `offset+i` 的计数。

**Zero bucket：**

`zero_count` 包含绝对值 ≤ `zero_threshold` 的值。当 `zero_threshold` 未设置或为 0 时，存储无法由指数公式表达或被四舍五入为零的值。不同 `zero_threshold` 值的 Histogram 可以通过取最大阈值并将较小阈值的 bucket 折入来合并。

**映射函数（Mapping Functions）：**

Scale 0 — 提取 IEEE 754 指数：

```golang
func MapToIndexScale0(value float64) int32 {
    rawBits := math.Float64bits(value)
    rawExponent := (int64(rawBits) & ExponentMask) >> SignificandWidth
    rawFragment := rawBits & SignificandMask
    if rawExponent == 0 {
        rawExponent -= int64(bits.LeadingZeros64(rawFragment - 1) - 12)
    }
    ieeeExponent := int32(rawExponent - ExponentBias)
    if rawFragment == 0 {
        return ieeeExponent - 1
    }
    return ieeeExponent
}
```

使用 `math.Frexp` 的简化形式：

```golang
func MapToIndexScale0(value float64) int {
    frac, exp := math.Frexp(value)
    exp--
    if frac == 0.5 { exp-- }
    return exp
}
```

负 scale — 对指数右移：

```golang
func MapToIndexNegativeScale(value float64) int {
    return MapToIndexScale0(value) >> -scale
}
```

负 scale 的反向映射：

```golang
func LowerBoundaryNegativeScale(index int) {
    return math.Ldexp(1, index << -scale)
}
```

所有 scale — 对数方法（正 scale 推荐）：

```golang
func MapToIndex(value float64) int {
    scaleFactor := math.Ldexp(math.Log2E, scale)
    return math.Ceil(math.Log(value) * scaleFactor) - 1
}
```

带 2 的幂次特殊情况（SHOULD 实现）：

```golang
func MapToIndex(value float64) int {
    if frac, exp := math.Frexp(value); frac == 0.5 {
        return ((exp - 1) << scale) - 1
    }
    scaleFactor := math.Ldexp(math.Log2E, scale)
    return math.Floor(math.Log(value) * scaleFactor)
}
```

正 scale 的反向映射：

```golang
func LowerBoundary(index, scale int) float64 {
    inverseFactor := math.Ldexp(math.Ln2, -scale)
    return math.Exp(index * inverseFactor)
}
// 防溢出变体：
func LowerBoundary(index, scale int) float64 {
    inverseFactor := math.Ldexp(math.Ln2, -scale)
    return 2.0 * math.Exp((index - (1 << scale)) * inverseFactor)
}
```

使用的 IEEE 常量：

```golang
const (
    SignificandWidth = 52
    ExponentWidth    = 11
    SignificandMask  = 1 << SignificandWidth - 1
    ExponentBias     = 1 << (ExponentWidth-1) - 1
    ExponentMask     = ((1 << ExponentWidth) - 1) << SignificandWidth
)
```

普通 IEEE double 的索引范围：`[-1022, +1023]`；次正规数：`[-1074, -1023]`。

### Résumé（摘要，遗留类型）

不推荐用于新应用。为兼容性而存在。Summary 点不能总是有意义地合并。

每个数据点字段：

- 独立的 `Attribute` 名称-值对
- `time_unix_nano`
- （可选）`start_time_unix_nano`
- `count` — 总观测次数
- `sum` — 值的总和
- 分位数集合（严格递增顺序）：
  - `quantile` ∈ `[0.0, 1.0]`
  - `value` — MUST 为非负值

Quantile 0.0 = 最小值；1.0 = 最大值。分位数值通常在近期窗口（最近 5-10 分钟）上计算，不一定由 `start_time_unix_nano`–`time_unix_nano` 限定。

---

## Exemplars

Exemplar 将 OTel context 关联到特定指标事件。

字段：

- （可选）`trace_id`、`span_id`
- `time_unix_nano`
- `value`
- `filtered_attributes` — 观测时的附加上下文

按点类型的行为：

- **Histogram**：exemplar 值已计入 `bucket_counts`、`count` 和 `sum`。
- **Sum**：exemplar 值已包含在总和中。
- **Gauge**：exemplar 值在 gauge 区间内的某个时刻被同一来源观测到。

---

## Data Point Flags（数据点标志）

### No Recorded Value（无记录值）

当设置时：表示数据明确缺失。收到此标志后，时间序列 SHOULD NOT 在查询中返回。等同于 Prometheus staleness marker。

当此标志被设置时，除属性、时间戳和时间窗口外的所有属性 SHOULD 被忽略。默认为 `false`。

---

## Temporality（时间性）

每个 OTLP 指标数据点有两个时间戳：

- `TimeUnixNano` — 必填；测量变为当前值的时刻。
- `StartTimeUnixNano` — 可选；不间断累积序列的开始时间。

强烈建议为 Sum、Histogram 和 ExponentialHistogram 设置 `StartTimeUnixNano`。

| 模式 | 行为 |
|---|---|
| Cumulative | 开始时间戳重复：`(T0,T1]`、`(T0,T2]`、`(T0,T3]` |
| Delta | 开始时间前进：`(T0,T1]`、`(T1,T2]`、`(T2,T3]` |

---

## Resets and Gaps（重置与间隔）

**不间断序列中的初始点：**

- `StartTimeUnixNano` < `TimeUnixNano` → 在已知开始时间发生真正重置；零值隐式存在。
- `StartTimeUnixNano` == `TimeUnixNano` → 在未知开始时间发生重置；记录值；零持续时间；数据可能已丢失。

**后续点：**

- Delta：每个点的 `StartTimeUnixNano` 与前一个点的 `TimeUnixNano` 匹配。
- 非 Delta：`StartTimeUnixNano` 与初始观测的 `StartTimeUnixNano` 匹配。

凡是没有点通过其 `StartTimeUnixNano` 和 `TimeUnixNano` 字段覆盖某个时间范围的地方，就存在间隔（gap）。

**处理未知开始时间（cumulative）：** 未知开始时间的重置点出现时 `TimeUnixNano` == `StartTimeUnixNano`；此第一个点的速率贡献被视为零。

**插入真正的重置点：** 丢弃未知开始时间的重置点，记住初始值，并将后续观测相对于该值进行偏移。这将未知开始序列转换为表观的真正重置。

---

## Overlap（重叠）

重叠发生在同一时间窗口内为同一指标流定义了多个数据点时——通常由配置错误引起。

三种处理原则：

1. **Resolution（解决）** — 丢弃点以消除重叠。优先选择哪个数据未作规定。
2. **Observability（可观测性）** — Collectors SHOULD 在检测到重叠时导出遥测数据。
3. **Interpolation（插值）** — 在进程切换时，SHOULD 通过插值修改 Sum 点，将间隔减少到零且无重叠。

---

## Delta-to-Cumulative 转换（Sums）

有状态算法：

**第一个 delta 点时：**

1. 初始化 cumulative sum = 初始计数器值。
2. 记录开始时间 = 点的开始时间。
3. 记录"最后见到"时间 = 点的时间。

**后续 delta 点时：**

- 如果与预期的下一个时间窗口对齐：
  - 更新"最后见到"时间。
  - 将当前值加到 cumulative 计数器。
  - 以原始开始时间、当前最后见到时间和更新后的计数发出 cumulative 点。
- 如果点早于开始时间：丢弃（注意：存在延迟到达算法）。
- 如果与预期窗口不对齐：视为新的第一个点（重置计数器）。

**对齐检测：**

- 与前一区间有明显重叠 → Single-Writer 违规；选项：报告不一致、去重或通过 `Resource`/`Attribute` 区分来纠正。
- 与最后见到时间有明显间隔 → 假定重启；重置计数器。

**缺少时间戳：** 没有时间戳时，无法确定对齐，计数器在每个点上重置。参考：StatsD counting 简单地累加所有点并忽略丢失。

---

## Single-Writer 原则

所有指标数据流 MUST 有一个逻辑写入者。违规（例如重复的 `service.instance.id`）会导致时间区间不一致。对于 cumulative sums，重复写入者可能导致表观重置，使指标无法使用。多个写入者是错误状态；接收者 SHOULD 假定单一写入者并去重。

违规不是语义错误——它们源于配置错误，可通过区分 `Resource` 或确保每个 `Resource`/`Attribute` 集合的时间窗口不重叠来纠正。

---

## 核心使用场景

1. SDK → Collector（cumulative，10s 分辨率）：透传、重新聚合区间、多视图输出。
2. SDK → Collector（delta，10s）：重新聚合为 60s，转换 delta→cumulative。
3. SDK 导出混合分辨率（10s CPU/延迟 + 15min 室温）。
4. 多个本地 SDK → 本地 Collector：重新聚合为 60s，消除每实例标识，向上游输出。
5. Collector 池：接收 OTLP，导出 Prometheus Remote Write，包含服务发现连接、staleness markers、外部标签。
6. Collector 接收 StatsD，导出 OTLP（无状态用 delta；有状态用 cumulative）。
7. SDK 直接导出到第三方后端。

---

## 脚注

\[1\] OTLP 支持不满足可分解聚合函数要求的点类型；它们定义明确，但不支持标准指标数据变换。