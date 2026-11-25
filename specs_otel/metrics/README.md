# Metrics 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/

## 设计目标

OpenTelemetry Metrics 的设计有三个主要目标:

### 1. 信号集成 (Signal Integration)

通过以下方式将指标与其他可观测性信号连接起来:
- **示例值 (Exemplars)**: 实现与追踪的关联
- **属性增强**: 通过 Baggage/Context 进行
- **资源应用一致性**: 跨所有信号类型

### 2. 迁移路径 (Migration Path)

支持从 OpenCensus 迁移到 OpenTelemetry，"提供语义和能力，而不是 API 的 1:1 映射"。这种方法确保平滑过渡而不牺牲功能。

### 3. 现有协议支持 (Existing Protocol Support)

与现有的指标检测协议和标准协同工作，包括:
- **完整的 Prometheus 支持**: 用于采集和导出
- **StatsD 指标采集**: 通过 OpenTelemetry Collector 实现

## 核心概念

### API

Metrics API 有两个主要用途:
- **高效捕获原始测量值**: 能够同时捕获多个测量值
- **解耦检测与 SDK**: 使检测代码独立于具体实现

**重要**: 当没有启用 SDK 时，不会收集任何遥测数据。

### SDK

Metrics SDK 实现 API 并提供"功能和可扩展性，如配置、聚合、处理器和导出器"。OpenTelemetry 强制要求 API/SDK 分离，以允许运行时 SDK 配置。

### 编程模型 (Programming Model)

架构流程如下:

```
MeterProvider → Meter → Instruments → Measurements → 内存状态 → MetricReader → 指标输出
```

多个 Meter 和 Instrument 将测量值输入内存状态，然后通过 Metric Reader 导出。

---

## Metrics API 规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/api/

### MeterProvider

`MeterProvider` 是 Metrics API 的入口点，负责提供 `Meter` 实例。

**必须提供的功能:**
- 全局默认实例
- `Get a Meter` 操作，接受以下参数:
  - `name` (必填): Instrumentation Scope 名称
  - `version` (可选): Instrumentation Scope 版本
  - `schema_url` (可选, 自 v1.4.0 起): Schema URL
  - `attributes` (可选, 自 v1.13.0 起): 附加属性

**并发安全**: 所有 `MeterProvider` 方法必须支持并发调用。

### Meter

`Meter` 负责创建 Instrument。配置属于 `MeterProvider`，而非 `Meter`。

**并发安全**: 所有 `Meter` 方法必须支持并发调用。

### Instrument (仪器)

Instrument 用于报告测量值，由以下字段标识:
- `name`: 仪器名称
- `kind`: 仪器类型
- `unit`: 计量单位
- `description`: 描述

#### 仪器命名规则

- 大小写不敏感的 ASCII 字符
- 长度: 1–255 个字符
- 必须以字母开头
- 后续字符可以是: 字母、数字、`_`、`.`、`-`、`/`

### 仪器类型

| 仪器 | 类型 | 操作 | 适用场景 |
|---|---|---|---|
| Counter | 同步 | Add (非负值) | 单调递增的计数 |
| Asynchronous Counter | 异步 | 回调 (绝对值) | CPU 时间、缺页中断 |
| Histogram | 同步 | Record | 请求持续时间、payload 大小 |
| Gauge | 同步 | Record (绝对值) | 通过变更事件获取的非加法值 |
| Asynchronous Gauge | 异步 | 回调 | 通过访问器获取的非加法值 |
| UpDownCounter | 同步 | Add (任意符号) | 活跃请求数、队列深度 |
| Asynchronous UpDownCounter | 异步 | 回调 (绝对值) | 堆大小、缓冲区数量 |

#### 关键区别

- **同步 (Synchronous)** 仪器与应用逻辑内联调用，可关联 Context；**异步 (Asynchronous)** 仪器使用按需调用的回调，不能携带 Context。
- 异步仪器回调报告**绝对值**，而非增量；同步 `Counter.Add()` 和 `UpDownCounter.Add()` 接受**增量**。
- 对严格递增的值使用 `Counter`；可能减少时使用 `UpDownCounter`；非加法的时间点读数使用 `Gauge` 或 `Asynchronous Gauge`。

### 仪器参数

所有仪器均接受以下参数:
- `name` (必填): 仪器名称
- `unit` (可选): 最多 63 个 ASCII 字符，大小写敏感
- `description` (可选): 至少 1023 个字符，支持 BMP Unicode
- `advisory` 参数 (可选): 实现可选择忽略

**Advisory 参数包括:**
- `ExplicitBucketBoundaries` (稳定): 推荐的直方图桶边界，适用于 Histogram
- `Attributes` (开发中): 推荐的属性键，适用于所有仪器

### 异步仪器回调规则

- 回调必须是可重入安全的，且能快速完成
- 避免对同一属性集重复观测
- "API 必须将单个回调中的观测视为在逻辑上发生在单个时刻"
- 多仪器回调必须在注册时声明关联的仪器，且仪器必须来自同一 `Meter` 实例
- 创建后的回调注册必须支持注销操作

### 同步仪器的通用操作

- **Enabled**: 仪器应公开此方法；返回布尔值，可能随时间变化。调用方应在每次测量前检查
- **Bind** (开发中): 将固定属性集预绑定到仪器，返回一个绑定仪器，避免每次调用时的属性解析开销

### 测量值 (Measurement)

`Measurement` 封装了一个值及其关联的属性。

---

## Metrics SDK 规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/sdk/

### MeterProvider (SDK)

`MeterProvider` 是 SDK 的中央配置中枢。

**必须实现:**
- 将 `Resource` 关联到所有指标
- 支持多个独立实例
- 实现 "Get a Meter" API
- 无效的 Meter 名称（null/空）仍必须返回可用的 no-op Meter 并记录警告

**配置包含:**
- `MetricExporters`
- `MetricReaders`
- `Views`
- `MeterConfigurator`

配置更改必须追溯应用到已返回的 `Meter` 实例。

**MeterConfigurator** (开发中): 接受 `meter_scope`（`InstrumentationScope`）并返回 `MeterConfig` 的函数，在 Meter 创建和配置器更新时调用，必须快速返回。

**Shutdown:**
- 每个 Provider 只调用一次
- 后续 `getMeter` 调用应返回 no-op Meter
- 必须对所有已注册的 Reader 和 Exporter 调用 `Shutdown`

**ForceFlush:**
- 对所有支持的已注册 `MetricReader` 实例调用 `ForceFlush`
- 应在超时时间内完成

### View (视图)

View 允许用户自定义指标输出：过滤仪器、更改聚合方式或限制报告的属性。

#### 仪器选择标准

所有标准是累加的（AND 逻辑）。可用标准:
- `name`: 精确匹配、`*` 通配符或 `?`/`*` 模式匹配
- `type`, `unit`, `meter_name`, `meter_version`, `meter_schema_url`

这些标准均非必填。

#### 流配置 (Stream Configuration)

定义指标管道的参数:
- `name`: 默认为仪器名称；不针对仪器名称语法进行验证
- `description`: 默认为仪器描述
- `attribute_keys`: 属性键的允许列表（及可选的排除列表）；View 设置覆盖仪器的 advisory 参数
- `aggregation`: 默认为 Reader 对该仪器类型的默认聚合
- `exemplar_reservoir`: Exemplar 存储的工厂
- `aggregation_cardinality_limit`: 每个采集周期的最大数据点数

#### 测量处理逻辑

1. 无注册视图 → 按仪器类型应用默认聚合
2. 有注册视图 → 独立应用每个匹配的视图（不合并）；对冲突的指标标识发出警告
3. 无匹配视图 → 启用并使用默认聚合和时间性

### 聚合 (Aggregation)

**必须实现的聚合:**
- **Drop**: 丢弃所有测量值；无配置参数
- **Default**: 按仪器类型选择聚合:
  - Counter / UpDownCounter / AsyncCounter / AsyncUpDownCounter → Sum
  - Gauge / AsyncGauge → Last Value
  - Histogram → Explicit Bucket Histogram
- **Sum**: 收集算术和；单调性由仪器类型决定
- **Last Value**: 收集最新测量值及其时间戳
- **Explicit Bucket Histogram**: 默认边界: `[0, 5, 10, 25, 50, 75, 100, 250, 500, 750, 1000, 2500, 5000, 7500, 10000]`；`RecordMinMax` 默认为 `true`

**推荐实现的聚合:**
- **Base2 Exponential Bucket Histogram**: 使用 `scale` 参数；`MaxSize` 默认 160，`MaxScale` 默认 20；实现必须接受所有正常的 IEEE 754 值

所有直方图聚合收集: count、sum（对有负测量值的仪器避免使用）、可选的 min/max。

### 基数限制 (Cardinality Limits)

- **默认限制**: 每个采集周期 **2000** 个数据点，在属性过滤后应用
- **优先级顺序**:
  1. View 的 `aggregation_cardinality_limit`
  2. MetricReader 按仪器类型的默认值
  3. 全局默认值 2000
- 溢出通过合成属性集 `{otel.metric.overflow=true}` 报告
- 测量值绝不能被双重计数或丢弃 —— 每个值恰好进入一个聚合器

### Meter (SDK)

不同的 Meter 是重复仪器检测的独立命名空间。

**MeterConfig** (开发中): 有一个参数 `enabled`（布尔值，默认 `true`）。禁用的 Meter 表现为 no-op Meter。

**重复仪器注册**: 当两个仪器名称相同（大小写不敏感）但标识字段不同时发生。仍必须返回可用仪器并发出警告。

**仪器创建规则:**
- name: 验证语法；违反时发出错误
- unit: null 视为空字符串；不验证
- description: null 视为空字符串；不验证
- advisory 参数: 验证；重复时以第一次见到的为准；View 设置覆盖它们

**Instrument Enabled** 在以下情况返回 `false`: Meter 的 `MeterConfig.enabled=false` 或所有解析的 View 使用 Drop 聚合。

### Exemplars (示例值)

Exemplar 是采样的测量值，提供追踪-指标关联。每个 Exemplar 记录:
- 测量 `value` (测量值)
- 调用 `timestamp` (时间戳)
- 不在指标数据点中的属性
- 来自活跃 Span Context 的 Trace ID / Span ID（仅同步仪器）

#### ExemplarFilter (示例过滤器)

决定测量值是否有资格成为 Exemplar。默认值: `TraceBased`。

| 过滤器 | 行为 |
|---|---|
| `AlwaysOn` | 所有测量值都有资格 |
| `AlwaysOff` | 无测量值有资格 |
| `TraceBased` | 仅在已采样的父 Span 内的测量值有资格 |

#### ExemplarReservoir (示例存储库)

每个时间序列创建一个；提供测量值，收集 Exemplar。内置类型:
- `SimpleFixedSizeExemplarReservoir`: 均匀水库采样；每个采集周期重置状态
- `AlignedHistogramBucketExemplarReservoir`: 每个直方图桶一个 Exemplar；接受边界配置

**默认存储库选择:**
- Explicit bucket histogram（>1 个桶）→ `AlignedHistogramBucketExemplarReservoir`
- Base2 exponential histogram → `SimpleFixedSizeExemplarReservoir`，大小为 `min(20, max_buckets)`
- 其他所有情况 → `SimpleFixedSizeExemplarReservoir`

自定义 `ExemplarReservoir` 实现必须可通过 View 配置；各个存储库仍按时间序列实例化。

### MetricReader (指标读取器)

按需收集指标并处理 `ForceFlush` / `Shutdown`。

**构造参数:**
- `exporter` (必填)
- `aggregation` 函数，按仪器类型（可选；默认为 Reader 的默认值）
- `temporality` 函数，按仪器类型（可选；默认为累积型）
- `cardinality limit`，按仪器类型（可选；默认为 2000）
- `MetricFilter`（开发中）
- 零个或多个 `MetricProducer` 实例

#### 时间性 (Temporality) 的影响

| 时间性 | 同步仪器 | 异步仪器 |
|---|---|---|
| 累积 (Cumulative) | `Collect` 始终返回从之前采集以来的数据点 | `Collect` 始终返回从之前采集以来的数据点 |
| 增量 (Delta) | `Collect` 仅返回自上次采集以来的新测量值 | `Collect` 仅返回自上次采集以来的新测量值 |

时间戳示例:
- 累积: 起始时间戳重复 —— 如 `(T0,T1], (T0,T2]`
- 增量: 起始时间戳递进 —— 如 `(T0,T1], (T1,T2]`

一个 `MeterProvider` 可注册多个 Reader；每个 Reader 维护独立状态。一个 Reader 不能注册到多个 Provider。

**Periodic Exporting MetricReader (周期性导出)**: 基于推送，可配置 `exportIntervalMillis`（默认 60000ms）和 `exportTimeoutMillis`（默认 30000ms）。导出调用是同步的（不并发）。`maxExportBatchSize`（开发中）分割大批次，不跨 `Collect()` 调用合并。

### MetricExporter (指标导出器)

协议特定的导出器，实现 `Export(batch)`、`ForceFlush` 和 `Shutdown`。

**Push Exporter (推送型)**: 从配对的 Reader 接收批次。`Export` 绝不能无限期阻塞；重试逻辑是导出器的职责，而非 SDK。返回 `Success` 或 `Failure`。

**Pull Exporter (拉取型)**: 响应抓取器（如 Prometheus 模式）。`ForceFlush` 无意义。可建模为 `MetricReader` 或单独的接口。

### MetricProducer (指标生产者)

将第三方指标来源桥接到 `MetricReader`。必须实现 `Produce(metricFilter?)`，返回一批指标点。应接受 `AggregationTemporality` 配置，并用 `InstrumentationScope` 标识自身。

### MetricFilter (指标过滤器, 开发中)

在 `Produce` 期间过滤聚合数据。操作:
- `TestMetric(scope, name, kind, unit)` → `Accept` | `Drop` | `Accept_Partial`
- `TestAttributes(scope, name, kind, unit, attributes)` → `Accept` | `Drop`（仅在 `TestMetric` 返回 `Accept_Partial` 时调用）

### 并发要求

以下所有内容必须是并发安全的:
- `MeterProvider`（创建、ForceFlush、Shutdown）
- `ExemplarReservoir`（所有方法）
- `MetricReader`（Collect、ForceFlush、Shutdown）
- `MetricExporter`（ForceFlush、Shutdown）

### 附加要求

- 指标的属性限制**免于**通用属性限制规则，以保留时间序列标识
- SDK 必须优雅地处理所有 IEEE 754 值，包括 NaN 和 ±Infinity
- 所有 SDK 方法应允许可选参数而不引起破坏性变更
- SDK 必须根据 [SDK 环境变量规范](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/) 提供配置

---

## Metrics 数据模型规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/data-model/

### 概述

数据模型定义了"预聚合指标时间序列数据"的协议及语义约定。该模型支持三个层次:

```
事件模型 (Event Model) → 数据流模型 (Data Stream Model) → 时间序列模型 (Timeseries Model)
```

数据模型支持"保留语义的数据转换"，包括:
1. 时间重聚合 (Temporal Reaggregation)
2. 空间重聚合 (Spatial Reaggregation)
3. 增量转累积 (Delta-to-Cumulative)

### 指标标识 (Metric Identity)

指标由以下字段标识:
- 原始 Resource 属性
- Instrumentation Scope（名称、版本）
- 指标流名称
- 数据点类型（Sum、Gauge、Histogram、ExponentialHistogram）
- 单位和描述
- 内在属性: AggregationTemporality、Monotonic

### 数据点类型

#### Sum (求和) 数据点

包含:
- 聚合时间性（增量/累积）
- 单调性标志
- 带属性、数值、时间窗口 `(start, end]`、可选 Exemplar 的数据点

#### Gauge (量规) 数据点

表示"在给定时间的采样值"，包含:
- 属性集
- 采样值和时间戳
- 可选的 `start_time_unix_nano`

#### Histogram (直方图) 数据点

以"压缩格式传达记录测量值的总体分布"，包含:
- 聚合时间性
- count、sum、可选的 min/max
- 带计数的桶边界
- 桶上界为"包含（除 +Inf 外）"，下界为不包含

#### ExponentialHistogram (指数直方图) 数据点

使用指数刻度，其中 `base = 2**(2**(-scale))`。主要特性:
- "完美子集": 桶精确映射到更低刻度的桶
- 独立的正数/负数范围
- 使用偏移量和计数数组的密集桶表示
- 带可选 `zero_threshold` 的零计数桶
- 刻度为零时，"值的索引等于其规范化的 base-2 指数"

### 时间性 (Temporality)

两种时间戳类型控制时间性:
- **TimeUnixNano**: 观测时间戳
- **StartTimeUnixNano**: 表示"一系列点何时未中断"

- "累积时间性意味着连续数据点重复起始时间戳"
- "增量时间性意味着连续数据点推进起始时间戳"

### 单写入者原则 (Single-Writer Principle)

"OTLP 中的所有指标数据流必须有一个逻辑写入者"，确保:
- 全局唯一的流标识
- 聚合的单一逻辑来源
- 多个写入者被视为"错误状态"

### 重置与间隙 (Resets and Gaps)

对于未中断序列中的初始点:
- `StartTimeUnixNano < TimeUnixNano`: 在已知起始时间的真正重置
- `StartTimeUnixNano = TimeUnixNano`: 在未知起始时间的重置

### 生产者建议

对于 ExponentialHistogram:
- "生产者可以使用不精确的映射函数"
- "生产者应确保任何编码桶的索引落在有符号 32 位整数范围内"
- 映射函数预期与正确结果的"差异不超过 1"

对于指标标识冲突，生产者应:
1. 对非标识冲突选择更长的描述
2. 如果相似但不一致则转换单位
3. 如果冲突则转换时间性
4. 对其他标识属性冲突"通知用户存在语义错误"

### 增量转累积算法

有状态的转换过程:
- 在第一个增量点上初始化累积计数器
- 维护起始时间和"最后见到"时间
- 在后续点上: 检测对齐，更新计数器，输出累积点
- 检测到对齐问题时重置计数器

**对齐检测:**
- "显著重叠"表明违反了单写入者原则
- "显著间隙"表明重启/重新启动

### 数据点标志 (Data Point Flags)

**无记录值标志**: "反映序列中明确缺失的数据" —— 等同于 Prometheus 过时标记

### Exemplars (数据模型中的示例值)

将 OpenTelemetry Context 关联到指标事件:
- 可选的 trace_id、span_id
- 观测时间戳
- 记录的值
- 用于附加上下文的过滤属性

---

## 补充指南 (Supplementary Guidelines)

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/supplementary-guidelines/

### 仪器选择指南

根据测量内容选择仪器:

| 场景 | 推荐仪器 |
|---|---|
| 使用增量计数（单调递增） | Counter |
| 使用增量计数（可能为负） | UpDownCounter |
| 记录分布（统计数据重要） | Histogram |
| 测量绝对值（非加法） | Asynchronous Gauge |
| 测量绝对值（加法，单调） | Asynchronous Counter |
| 测量绝对值（加法，非单调） | Asynchronous UpDownCounter |

### 加法性 (Additive Property)

- **加法性测量**: 跨维度求和产生有意义的结果（如进程内存总量）
- **非加法性测量**: 求和无意义（如服务器温度）
- 直方图桶计数仅在桶对齐时具有加法性；min/max 永远不具有加法性

### 数值类型权衡

| 类型 | 优点 | 缺点 |
|---|---|---|
| 整数 | 精确 | 范围有限；溢出可检测 |
| 浮点数 (IEEE-754 double) | 范围广 | 在 `2^53 - 1` 处发生饱和；"饱和"意味着计数器静默停止递增 |

### 聚合时间性的选择

- **增量 (Delta)**: SDK 只需跟踪当前采集窗口 —— 内存效率高，每次导出后丢弃状态
- **累积 (Cumulative)**: SDK 必须保留自进程启动以来的状态 —— 许多属性组合存在"基数爆炸"风险

**注意**: 累积转增量代价高昂且对 min/max 值在数学上有损耗；增量转累积需要记住所见过的每个属性组合。

### 内存管理建议

- 优先选择最小化保留状态的设计
- 预分配并池化内存，避免热路径上的 GC 压力
- 实现带数据丢失报告的基数上限，而非无限增长
- 公开配置，让应用所有者可以调整内存/精度权衡

### 语义约定

将仪器和属性命名与 OpenTelemetry 语义约定对齐，而不是发明自定义语义。

---

## No-Op API 实现规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/noop/

### 目的

提供一种禁用实际遥测操作同时仍符合 OpenTelemetry API 的方式。所有语言实现都必须包含一个 No-Op 实现。

### No-Op MeterProvider

- 必须可创建多个 MeterProvider 实例
- Provider 必须保持"尽可能小的内存占用" —— 无配置或操作状态
- 由于所有 Provider 共享空状态，每次创建请求可以返回同一实例
- 任何操作都不得返回非空错误或记录消息
- 所有操作必须是并发安全的

### No-Op Meter 创建

- 每个 MeterProvider 必须支持 Meter 创建；所有返回的 Meter 必须是 No-Op 实例
- API 指定的参数必须被接受，但不得进行任何验证
- 所有请求可以复用同一 Meter 实例

### No-Op Meter

- 与 MeterProvider 相同的内存/状态规则 —— 无配置，无操作状态
- 必须支持创建以下仪器: Counter、UpDownCounter、Histogram、Asynchronous Counter、Asynchronous UpDownCounter、Asynchronous Gauge
- 对所有仪器类型: 参数必须被接受而不进行验证，每次创建调用可以返回同一实例
- 对异步仪器: 必须"不持有对传入回调的任何引用"

### No-Op 仪器

所有仪器的共同规则:

| 仪器 | 操作 | 状态要求 |
|---|---|---|
| Counter | Add | 不得验证或保留参数 |
| UpDownCounter | Add | 不得验证或保留参数 |
| Histogram | Record | 不得验证或保留参数 |
| Async Counter | Observations | 不得验证或保留观测值 |
| Async UpDownCounter | Observations | 不得验证或保留观测值 |
| Async Gauge | Observations | 不得验证或保留观测值 |

**设计理念**: 整体设计最小化开销 —— 接受输入，什么都不做，不返回有意义的内容，不在内存中保留任何内容。

---

## 子规范文档

以下是 Metrics 规范的子文档:

| 文档 | 说明 |
|---|---|
| [Metrics API](https://opentelemetry.io/docs/specs/otel/metrics/api/) | 仪器类型、MeterProvider、Meter 的 API 规范 |
| [Metrics SDK](https://opentelemetry.io/docs/specs/otel/metrics/sdk/) | SDK 实现，包括 View、聚合、导出器 |
| [Metrics Data Model](https://opentelemetry.io/docs/specs/otel/metrics/data-model/) | 数据协议和时间序列模型 |
| [Metrics Exporters](https://opentelemetry.io/docs/specs/otel/metrics/sdk_exporters/) | 具体导出器实现规范 |
| [Metric Requirement Levels](https://opentelemetry.io/docs/specs/otel/metrics/metric-requirement-levels/) | 语义约定的要求级别 |
| [Metrics No-Op API](https://opentelemetry.io/docs/specs/otel/metrics/noop/) | No-Op 实现规范 |
| [Supplementary Guidelines](https://opentelemetry.io/docs/specs/otel/metrics/supplementary-guidelines/) | 仪器选择和使用指南 |

## 参考资料

- [OTEP 146: Metrics API/SDK 原型场景](https://github.com/open-telemetry/oteps/blob/main/text/metrics/0146-metrics-prototype-scenarios.md)
- [OpenTelemetry 规范主页](https://opentelemetry.io/docs/specs/otel/)
- [SDK 环境变量规范](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/)


