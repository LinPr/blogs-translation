# Prometheus & OpenMetrics 兼容性规范

> 原文: https://opentelemetry.io/docs/specs/otel/compatibility/prometheus_and_openmetrics/

---

## 目录

1. [支持的格式](#支持的格式)
2. [跨格式功能差异](#跨格式功能差异)
3. [Prometheus → OTLP 转换](#prometheus--otlp-转换)
   - [指标元数据](#指标元数据stable)
   - [时间戳](#时间戳stable)
   - [类型转换表](#类型转换prometheus--otlp)
   - [Histogram 详细规则](#histogram-详细规则stable)
   - [Native Histogram（原生直方图）](#native-histogram原生直方图stable)
   - [Exemplar](#exemplar-转换stable)
   - [Instrumentation Scope](#instrumentation-scopestable)
   - [Resource Attributes](#resource-attributesdevelopment)
4. [OTLP → Prometheus 转换](#otlp--prometheus-转换)
   - [指标元数据](#指标元数据stable-1)
   - [Instrumentation Scope](#instrumentation-scopestable-1)
   - [类型转换表](#类型转换otlp--prometheus)
   - [Metric Attributes](#metric-attributesstable)
   - [Exemplar 转换](#exemplar-转换stable-1)
   - [Resource Attributes](#resource-attributesdevelopment-1)

---

## 支持的格式

### Scrape（拉取）格式

以下格式 MUST 被支持用于抓取（pull）场景：

- Prometheus text exposition format（Prometheus 文本格式）
- Prometheus protobuf format（Prometheus Protobuf 格式）
- OpenMetrics text format（OpenMetrics 文本格式）
- OpenMetrics protobuf format（OpenMetrics Protobuf 格式，Prometheus 尚未支持）

### Push（推送）格式

- Prometheus Remote Write format（Prometheus 远程写入格式）

---

## 跨格式功能差异

以下表格列出了不同格式之间存在的功能缺口（feature gap）：

| 功能特性 | 缺口说明 |
|---|---|
| Exemplars | Prometheus text 格式不支持；若目标格式不支持，MUST 丢弃 Exemplar |
| Info / StateSet 类型 | Prometheus text 和 protobuf 格式均不支持；需回退为 Gauge 加 `_info` 后缀 |
| Exponential (Native) Histograms | Prometheus text 和 OpenMetrics 均不支持；SHOULD 丢弃，或 MAY 转换为固定桶（fixed-bucket）Histogram |

---

## Prometheus → OTLP 转换

### 指标元数据（Stable）

**名称（Name）：**
- Prometheus 指标名称 MUST 成为 OTLP 指标名称；SHOULD NOT 对名称进行修改。

**单位（Unit）：**
- Prometheus 的 `UNIT` 元数据 MUST 转换为 OTLP unit；须按下表转换为 UCUM 缩写：

| Prometheus Unit | UCUM |
|---|---|
| `days` | `d` |
| `hours` | `h` |
| `minutes` | `min` |
| `seconds` | `s` |
| `milliseconds` | `ms` |
| `microseconds` | `us` |
| `nanoseconds` | `ns` |
| `bytes` | `By` |
| `kibibytes` | `KiBy` |
| `mebibytes` | `MiBy` |
| `gibibytes` | `GiBy` |
| `tebibytes` | `TiBy` |
| `kilobytes` | `kBy` |
| `megabytes` | `MBy` |
| `gigabytes` | `GBy` |
| `terabytes` | `TBy` |
| `meters` | `m` |
| `volts` | `V` |
| `amperes` | `A` |
| `joules` | `J` |
| `watts` | `W` |
| `grams` | `g` |
| `celsius` | `Cel` |
| `hertz` | `Hz` |
| `percent` | `%` |

**描述（Description）：**
- Prometheus 的 `HELP` 元数据 MUST 成为 OTLP 指标描述（description）。

**类型（TYPE）：**
- MUST 用于确定 OTLP 数据类型，同时 MUST 以键 `prometheus.type` 存储在 `metric.metadata` 中（例如：`"prometheus.type="unknown"`）。

---

### 时间戳（Stable）

- **Start timestamp（开始时间戳）**：若存在 Created timestamp，MUST 映射为 OTLP 数据点的 start timestamp；若不存在，start time SHOULD 保持未设置（unset）状态。
- **Sample timestamp（样本时间戳）**：若 Prometheus 样本存在显式时间戳，MUST 映射为 OTLP 数据点的 timestamp；对于抓取到的、没有显式时间戳的指标，OTLP timestamp MUST 设置为抓取时间（scrape time）。

---

### 类型转换：Prometheus → OTLP

| Prometheus 类型 | OTLP 类型 | 备注 |
|---|---|---|
| Counter | Sum（`is_monotonic=true`） | Exemplar MUST 按 Exemplar 规则转换 |
| Gauge | Gauge | 无 |
| Info（非 `target`） | Non-Monotonic Sum | 值为 1，labels 保持不变 |
| `target` info | Resource attributes | MUST 从指标批次中丢弃 |
| StateSet | Non-Monotonic Sum | 每个状态值为 0 或 1 |
| Unknown | Gauge | 无 |
| Histogram | OTLP Histogram | 桶合并；`_count` 必须存在；`_sum` 可选（若不存在则 unset） |
| Summary | OTLP Summary | `_count` 必须存在；`_sum` 若不存在则默认为零 |
| GaugeHistogram | **丢弃（Dropped）** | 无 |
| Native GaugeHistogram | **丢弃（Dropped）** | 无 |

---

### Histogram 详细规则（Stable）

- 桶边界（Bucket boundaries）→ OTLP explicit bounds（丢弃 `+Inf` 边界）。
- 每个边界的样本值 → OTLP bucket counts（包含 `+Inf` 对应的值）。
- `_count` → OTLP Histogram Count；`_sum` → OTLP Histogram Sum。
- 在文本格式中，`_bucket`、`_count` 和 `_sum` 样本 MUST 合并处理。
- Bucket counts 通过相邻累计桶值的差值计算得出。
- 若缺少 `_count`：该指标 MUST 被丢弃。若缺少 `_sum`：sum MUST 保持 unset。

---

### Native Histogram（原生直方图）（Stable）

#### 标准指数模式（Schema -4 到 8），integer/counter 类型 → OTLP Exponential Histogram

- `ResetHint` = gauge → 丢弃；其他值忽略。
- `Schema` → Exponential Histogram 的 `Scale`。
- Stale NaN `Sum` → 设置 `NoRecordedValue=true`。
- `Count` = 所有有效桶计数之和（ZeroCount + 非溢出 span 桶）。
- `Timestamp`（毫秒）→ `TimeUnixNano`（纳秒）。
- `ZeroCount` / `ZeroThreshold` → 直接映射。
- `PositiveSpans` + `PositiveDeltas`（稀疏，delta 编码）→ 密集 `Positive` 桶计数 + `Offset`。
- Exponential Histogram 的 `Positive.Offset` = `PositiveSpans[0].Offset - 1`（因边界索引差异）。
- 溢出桶（overflow buckets）MUST 被丢弃，并从 Count 中排除。
- `NegativeSpans` / `NegativeDeltas` 与正数侧逻辑相同。
- `Min`、`Max` 不设置。`AggregationTemporality` = cumulative（累计）。

#### 自定义桶模式（Schema -53），integer/counter 类型 → OTLP Histogram

- `ResetHint` = gauge → 丢弃。
- `Count` → Histogram Count；`Sum` → Histogram Sum。
- `CustomValues` → 桶边界；N 个值表示 N+1 个桶计数（`+Inf` 隐含）。
- `PositiveSpans` / `PositiveDeltas` → 通过稀疏到密集展开得到桶计数：
  - 第一个 `PositiveSpan.Offset` 是桶计数数组的起始索引。
- Float 或 gauge 类型 MUST 被丢弃。
- Schema 不在 [-4, 8] 范围内且不等于 -53 的 MUST 被丢弃。

---

### Exemplar 转换（Stable）

- 时间戳（Timestamp），若存在，MUST 成为 OTel exemplar 时间戳。
- `trace_id` 和 `span_id` 标签，若为有效的 Trace/Span ID，MUST 成为 OTel Exemplar 的 Trace ID 和 Span ID。
- 所有其他标签 MUST 成为 OTel exemplar 的 filtered attributes。

---

### Instrumentation Scope（Stable）

带有前缀 `otel_scope_` 的标签 MUST 从指标数据点中移除，并用于填充以下字段：

| 标签名 | 映射目标 |
|---|---|
| `otel_scope_name` | Scope name（范围名称） |
| `otel_scope_version` | Scope version（范围版本） |
| `otel_scope_schema_url` | Scope schema URL |
| `otel_scope_[attribute]` | Scope attribute（范围属性） |

不包含任何 `otel_scope_` 标签的指标 MUST 被分配一个标识转换器的 scope（例如 Prometheus receiver）。

---

### Resource Attributes（Development）

以下属性 MUST 作为 resource attributes 添加（不得作为 metric attributes）：

| OTLP Resource Attribute | 含义 |
|---|---|
| `service.name` | 配置的服务名称 |
| `service.instance.id` | 唯一目标 ID；默认为抓取 URL 的 `<host>:<port>` |

以下属性 SHOULD 作为 resource attributes 添加：

| OTLP Resource Attribute | 含义 |
|---|---|
| `server.address` | 抓取 URL 的主机（host）部分 |
| `server.port` | 抓取 URL 的端口（port）部分 |
| `url.scheme` | `http` 或 `https` |

`target` info 指标若存在，MUST 被丢弃，其所有标签 MUST 成为同一次抓取中所有其他指标的 resource attributes。标签键/值 MUST NOT 被默认修改。

---

## OTLP → Prometheus 转换

### 指标元数据（Stable）

- 对于同一指标名称，重复的 `UNIT`、`HELP` 或 `TYPE` 注释 MUST NOT 出现在同一次抓取中。
- 若存在冲突的 `TYPE` → 整个指标 MUST 被丢弃。
- 若存在冲突的 `UNIT` 或 `HELP` → 除保留一条注释外，其余 SHOULD 被丢弃（指标数据点保留），同时记录警告日志。
- OTLP 指标名称 MUST 成为 Prometheus 指标名称；不推荐使用的字符（discouraged characters）SHOULD 替换为 `_`；多个连续的 `_` SHOULD 合并为一个。
- UCUM unit MUST 转换为 Prometheus unit 词（与上表方向相反）。
- 方括号中的单位部分（例如 `{packet}`）MUST 被丢弃。
- 速率单位（例如 `m/s`）MUST 转换为词语形式（例如 `meters_per_second`）。
- 单位 SHOULD 作为 `UNIT` 元数据添加，并作为名称后缀（位于类型特定后缀之前），除非名称已以该单位结尾。
- 描述（Description）MUST 成为 `HELP` 元数据。
- 数据点类型 MUST 成为 `TYPE` 元数据。

---

### Instrumentation Scope（Stable）

默认情况下，exporter MUST 添加以下标签：

- `otel_scope_name` = scope name（范围名称）
- `otel_scope_version` = scope version（范围版本）
- `otel_scope_schema_url` = scope schema URL
- `otel_scope_[attribute]` = scope attributes（经标签名转换后）

经过前缀处理后，若 scope attributes 与 `otel_scope_name`、`otel_scope_version` 或 `otel_scope_schema_url` 冲突，则 MUST 被丢弃。

---

### 类型转换：OTLP → Prometheus

#### Gauge

根据 `metric.metadata` 中的 `prometheus.type` 进行转换：

| `prometheus.type` 值 | 输出类型 |
|---|---|
| 不存在或 `gauge` | Prometheus Gauge |
| `unknown` | Prometheus Unknown |
| `info` | Prometheus Info（SHOULD） |
| `stateset` | Prometheus StateSet（SHOULD） |

OTLP Gauge 上的 Exemplar SHOULD 被丢弃。

#### Sum

| 条件 | 输出类型 |
|---|---|
| Cumulative + monotonic（单调递增） | Prometheus Counter |
| Cumulative + non-monotonic（非单调） | 遵循 Gauge 规则 |
| Delta + monotonic | MAY 转换为 cumulative Counter |

- 单调 Sum 的名称若不以 `_total` 结尾，SHOULD 追加 `_total`。
- `StartTimeUnixNano` SHOULD 转换为 Prometheus `StartTime`。
- Counter exemplars MUST 按 Exemplar 转换规则处理；若只允许一个 exemplar，使用最新的。
- 非 Counter 的 exemplar SHOULD 被丢弃。

#### Histogram（Stable，附 Development NHCB 选项）

累计（Cumulative）OTLP Histogram MUST 默认转换为 Prometheus Histogram。Delta 时序 MAY 聚合为 cumulative，或 MUST 被丢弃。

**作为 Prometheus Histogram：**
- `Count` → Histogram Count；`Sum` → Histogram Sum。
- `ExplicitBounds` + 隐含的 `+Inf` + `BucketCounts` → 升序 Histogram Buckets（explicit bound 为上界；每桶累计计数）。
- `StartTimeUnixNano` SHOULD 成为 `StartTime`。
- `Min` / `Max` 不使用。
- Exemplar：若每桶只允许一个，则 SHOULD 转换每桶最新的 exemplar。

**作为 Prometheus NHCB（Development，仅 Remote Write 2.0+）：**
- Flavor MUST 为 integer counter；`Schema` = -53；`ResetHint` = UNKNOWN。
- `TimeUnixNano`（纳秒）→ Timestamp（毫秒）。
- `ExplicitBounds` → `CustomValues` 升序（不含 `+Inf`）。
- 所有未指定的 NHCB 字段 MUST 为零。
- `NoRecordedValue=true` → stale marker：Sum = Stale NaN，Count = 0，spans/deltas 为空。
- 密集 `BucketCounts` → 稀疏 `PositiveSpans` / `PositiveDeltas`：
  - 非零计数 MUST 转换；零计数 MAY 包含以减少 span 碎片。
  - Delta 编码（第一个值为绝对值，后续为差值）。
  - 第一个 span 的 `Offset` = 第一个转换桶的上界在 `CustomValues` 中的零基索引。
  - 后续 span 的 `Offset` = 上一个 span 结束位置与下一个 span 开始位置之间的间隔。

**NHCB 编码示例：**

```
边界（boundaries）：-2, -1, 0, 1, 2, +Inf
计数（counts）：10, 0, 0, 20, 5, 2

编码结果：
  CustomValues = [-2, -1, 0, 1, 2]
  PositiveSpans = [{Offset:0, Length:1}, {Offset:2, Length:3}]
  PositiveDeltas = [10, 10, -15, -3]
```

#### Exponential Histogram（Development）

Cumulative → Prometheus Native Histogram：

- `Scale` → `Schema`；若 Scale > 8，SHOULD 降尺度（downscale）至 [-4, 8]；若无法降尺度，MUST 丢弃。
- `Count` → Native Count（若 `NoRecordedValue` 则为 Stale NaN）。
- `Sum` → Native Sum（若 `NoRecordedValue` 则为 Stale NaN）。
- `TimeUnixNano`（纳秒）→ Timestamp（毫秒）。
- `ZeroCount` → 直接映射；`ZeroThreshold` → 直接映射（若未设置则默认 `1e-128`）。
- 密集 `Positive` 布局 → 稀疏 `PositiveSpans` / `PositiveDeltas`（注意 offset 因下界/上界索引差异相差 1）。
- `Min`、`Max`、`StartTimeUnixNano` 不使用。

Delta temporality 的 Exponential Histogram 将被丢弃。

#### Summary（Stable）

- Count → Summary count；Sum → Summary sum。
- Quantile 值 → Summary quantiles，标签为字符串化的浮点数（范围 0.0–1.0，升序，非负）。
- Push 协议：`time_unix_nano` → Summary timestamp；Pull 协议 SHOULD NOT 使用显式时间戳。
- `start_time_unix_nano` → start timestamp（若协议支持）。
- Exemplar SHOULD 被丢弃。

---

### Metric Attributes（Stable）

- OTLP attributes MUST 成为 Prometheus labels；string 值直接映射；非 string 值 MUST 按 attribute spec 规则转为字符串。
- 不推荐使用的字符 SHOULD 替换为 `_`；连续多个 `_` SHOULD 合并为一个。
- 由转换或添加标签（如 `otel_scope_name`）引起的冲突 MUST 通过以分号（`;`）拼接值来解决，按原始 key 的字典序排列。

---

### Exemplar 转换（Stable）

- Trace ID 和 Span ID MUST 成为 exemplar 标签 `trace_id` / `span_id`；与 `filtered_attributes` 冲突时，这两个标签优先。
- 时间戳 MUST 添加到 Prometheus exemplar 中。
- `filtered_attributes` MUST 成为 exemplar 标签，除非超出协议限制（例如 OpenMetrics 1.0 有 128 字符限制）。

---

### Resource Attributes（Development）

- 非空的 OTLP Resource SHOULD 转换为 `target` info 指标。
- Resource attributes MAY 根据 exporter 配置复制为 metric labels，或 MUST 被丢弃。
- `target` info MUST 只包含 resource attributes；不包含其他标签。

**在 Collector Prometheus exporters 中：**

- `job` 标签 = `<service.namespace>/<service.name>`；若 namespace 不存在则仅为 `<service.name>`。
- `instance` 标签 = `service.instance.id`（若存在）；否则为空字符串。
- 其他 resource attributes SHOULD 放入 `target` info，或 MUST 被丢弃。
- 每个唯一的 `job` + `instance` 组合 MUST 最多导出一个 `target` info 指标。
- 若客户端库不支持 Info 类型，则使用常量值为 1 的 Gauge 命名为 `target_info`。
- 非 string 类型的 resource attribute 值 MUST 按 attribute spec 规则转为字符串。
