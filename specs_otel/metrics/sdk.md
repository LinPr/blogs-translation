# Metrics SDK 规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/sdk/

## 概述

Metrics SDK 实现了 OpenTelemetry API，为用户提供生成遥测数据的功能。所有语言实现都必须提供 SDK。

## MeterProvider

**状态**: 稳定

`MeterProvider` 允许指定 Resource 并创建 `Meter` 实例。主要要求：

- 必须实现 Get a Meter API
- 应该允许多个独立实例
- 必须使用配置的 `MeterConfigurator` 计算相关的 `MeterConfig`（开发状态）
- 配置包括 MetricExporters、MetricReaders、Views 和 MeterConfigurator

### MeterConfigurator（开发中）

一个函数，为 Meter 计算 MeterConfig，接受 Meter 的 InstrumentationScope 并返回相关配置。

### MeterConfig（开发中）

定义可配置的方面，包括：
- `enabled`: 布尔值，指示 Meter 是否启用（默认为 true）

### 操作

**Shutdown**: 每个实例调用一次。"在调用 Shutdown 后，不允许后续获取 Meter 的尝试。"

**ForceFlush**: "为提供者提供一种方式来通知注册的 MetricReader 实例"，用于 Push Metric Exporters。

## View

**状态**: 稳定

Views 提供"灵活性来自定义 SDK 输出的指标"。使用场景包括：
- 自定义处理/忽略哪些 Instruments
- 自定义聚合
- 自定义报告哪些属性

### Instrument 选择条件

SDK 必须接受以下条件：
- `name`: Instrument 名称，支持通配符（"*" 匹配所有）
- `type`: Instrument 类型
- `unit`: Instrument 单位
- `meter_name`、`meter_version`、`meter_schema_url`: Meter 属性

### Stream 配置

必须接受参数：
- `name`: Metric stream 名称
- `description`: Metric stream 描述
- `attribute_keys`: 测量值允许的属性键列表（允许列表）
- `aggregation`: 聚合函数名称
- `exemplar_reservoir`: 生成 exemplar reservoir 的函数类型
- `aggregation_cardinality_limit`: 每次采集周期内最大数据点数

### 测量值处理

SDK 通过检查已注册的 Views 来确定处理方式。"如果 MeterProvider 没有注册任何 View"，则应用默认聚合。使用 Views 时，每个匹配 View 的 stream 配置将独立应用。

View 匹配规则：
- 如果没有 View 匹配某个 Instrument，则使用默认聚合
- 如果多个 View 匹配，每个 View 独立生成独立的 metric stream
- 如果注册了名称冲突的 View，SDK 应当发出警告

## 聚合（Aggregation）

**状态**: 稳定

聚合"告知 SDK 从测量值计算聚合指标的方式和手段"。

### 必须支持的聚合类型

1. **Drop（丢弃）**: 指示 SDK "忽略/丢弃所有 Instrument 测量值"
2. **Default（默认）**: 使用 Instrument 类型选择聚合方式
3. **Sum（求和）**: 收集"测量值的算术和"
4. **Last Value（最后值）**: 收集最后一次测量值及时间戳
5. **Explicit Bucket Histogram（显式桶直方图）**: 使用显式边界值进行分桶

### 直方图聚合

所有直方图聚合均收集：
- 测量值计数
- 算术和（对于存在负数测量值的情况不应收集）
- 最小值/最大值（可选）

**Explicit Bucket Histogram** 默认边界：
`[0, 5, 10, 25, 50, 75, 100, 250, 500, 750, 1000, 2500, 5000, 7500, 10000]`

**Base2 Exponential Histogram（应支持）**: 使用"基于 2 的指数公式确定桶边界"，支持可配置的 scale 参数。该聚合：
- 使用 scale 参数控制分辨率
- 当数据超出范围时自动降低 scale
- 支持配置最大桶数（默认 160）
- 支持记录零值计数（ZeroCount）

## MetricReader

**状态**: 稳定

MetricReader 提供"OpenTelemetry Metrics SDK 的通用可配置方面"，包括：
- 从 SDK 和已注册的 MetricProducers 收集指标
- 处理 ForceFlush 和 Shutdown 信号

### 配置

应提供：
- `exporter`: MetricExporter 实例
- 默认输出 `aggregation`: Instrument 类型的函数
- 输出 `temporality`: Instrument 类型的函数
- 默认聚合基数限制
- MetricFilter（开发中）
- 零个或多个 MetricProducers

### Temporality（时间性）要求

MetricReader 必须确保数据点以配置的聚合时间性输出。

- **Cumulative（累积）**: 对于具有 Cumulative 时间性的同步 Instrument，"Collect 必须接收先前采集中暴露的数据点"
- **Delta（增量）**: 对于 Delta 时间性，"必须只接收自上次采集以来记录了测量值的数据点"

时间性选择策略（建议）：
- `CUMULATIVE`: 所有 Instrument 使用累积时间性
- `DELTA`: 所有 Instrument 使用增量时间性（适用于 Prometheus 等拉取型系统通常使用累积，推送型系统通常使用增量）
- `LOW_MEMORY`: 同步 Instrument 使用 Delta，异步 Instrument 使用 Cumulative

### Periodic Exporting MetricReader（周期性导出 MetricReader）

基于用户可配置的时间间隔收集指标，参数包括：
- `exportIntervalMillis`: 默认 60000ms（60秒）
- `exportTimeoutMillis`: 默认 30000ms（30秒）
- `maxExportBatchSize`（开发中）: 每批最大数据点数

周期性导出 MetricReader 的行为：
- 在配置的时间间隔到期后触发收集和导出
- 收集必须在导出超时时间内完成
- 若导出失败，应记录错误但继续运行

## 基数限制（Cardinality Limits）

**状态**: 稳定

SDK 应支持基数限制配置。"唯一属性组合的数量称为基数。"

### 溢出属性

当达到限制时，SDK 必须创建"设置了溢出属性的 Aggregator"，其中包含单一属性 `otel.metric.overflow`，值为 `true`。

对于具有累积时间性的同步 Instrument，聚合器"必须继续导出在溢出开始之前观察到的所有属性集"。

### 配置

- 默认基数限制：2000（每个 metric stream）
- 可通过 View 的 `aggregation_cardinality_limit` 参数覆盖
- 可通过 MetricReader 的默认基数限制覆盖
- 环境变量 `OTEL_METRICS_EXEMPLAR_FILTER` 可影响相关行为

### 行为要求

- 当属性集数量达到限制时，新的属性集必须被映射到溢出数据点
- 溢出数据点的属性集仅包含 `{otel.metric.overflow: true}`
- 溢出数据点的值是所有溢出测量值的聚合结果

## Exemplar（示例数据点）

**状态**: 稳定

"聚合数据的示例数据点"，"为一般聚合提供具体上下文"。

### Exemplar 结构

一个 Exemplar 暴露：
- 测量值
- API 调用时间
- 未包含在 metric 数据点中的属性
- 对于同步 Instrument：活跃 Span 的 trace ID 和 span ID

### ExemplarFilter（示例过滤器）

必须支持以下过滤器：
- **AlwaysOn**: "使所有测量值均符合条件"
- **AlwaysOff**: "使没有测量值符合条件"
- **TraceBased**: 使"在采样父 span 上下文中记录的测量值"符合条件

默认过滤器应为 TraceBased。

可通过环境变量 `OTEL_METRICS_EXEMPLAR_FILTER` 配置，支持值：
- `always_on`
- `always_off`
- `trace_based`（默认）

### ExemplarReservoir（示例储存库）

必须提供以下方法：
- 向储存库提供测量值
- 收集积累的 Exemplars

"每个已知的时间序列数据点必须创建一个新的 ExemplarReservoir。"

#### 内置储存库

1. **SimpleFixedSizeExemplarReservoir（简单固定大小储存库）**: 使用"均匀加权采样算法"
   - 使用水库采样（reservoir sampling）保证所有测量值被均等选取
   - 默认大小：与 CPU 数量有关（建议值为 1）

2. **AlignedHistogramBucketExemplarReservoir（对齐直方图桶储存库）**: "在直方图桶内最多存储一个测量值"
   - 专为直方图聚合设计
   - 每个直方图桶保留一个最新的 exemplar
   - 当直方图聚合更新时重置 exemplars

## MetricExporter（指标导出器）

特定协议的导出器必须实现此接口。"协议导出器预期主要是一个简单的遥测数据编码器和传输器。"

### Push Metric Exporter（推送型指标导出器）

主动发送接收到的指标数据。必须支持：

**Export(batch)**: 导出一批 Metric Points。
- "必须不能无限期阻塞"，有合理的超时时间
- 返回 Success 或 Failure
- 失败时不得丢失数据（应由调用方处理重试）
- 必须不得在已调用 Shutdown 后接受新的导出请求

**ForceFlush**: "提示确保尽快完成已接收的任何指标的导出"。

**Shutdown**: "关闭导出器。" 仅调用一次；之后不允许再调用 Export。

### Pull Metric Exporter（拉取型指标导出器）

"响应指标抓取器并被动报告数据。" 只有在被抓取器请求时才能发送数据。

典型实现：Prometheus 导出器作为 HTTP 端点响应 `/metrics` 请求。

## MetricProducer（指标生产者）

**状态**: 稳定

定义"桥接到第三方指标源的接口"，作为聚合数据的来源。

### Produce Batch 操作

"向调用者提供来自 MetricProducer 的指标"，返回一批 Metric Points，可选地通过 `metricFilter` 参数进行过滤（开发中）。

MetricProducer 的典型用途：
- 桥接现有的指标库（如 Micrometer、Prometheus Java Client）
- 集成操作系统级别的指标（如 JVM 堆内存、GC 统计）
- 聚合来自多个来源的指标

### 注册

MetricProducer 通过 MetricReader 注册，MetricReader 在收集时会从所有注册的 MetricProducer 收集数据。

## MetricFilter（指标过滤器）

**状态**: 开发中

使 MetricReader 注册的 MetricProducers 能够"在 Produce 操作内部过滤聚合数据点"。

### 操作

**TestMetric**: 对每个 metric stream 调用一次，返回以下之一：
- `Accept`: 接受该 metric stream 的所有数据
- `Drop`: 丢弃该 metric stream
- `Accept_Partial`: 接受部分数据（需要进一步通过 TestAttributes 过滤）

**TestAttributes**: 对给定的 metric stream 和属性集确定"是否应该允许或过滤掉"。

MetricFilter 的使用场景：
- 降低导出数据量
- 针对不同目的地过滤不同指标
- 实现基于属性的采样

## 并发要求（Concurrency Requirements）

**状态**: 稳定

- **MeterProvider**: Meter 创建、ForceFlush、Shutdown "必须能安全地并发调用"
- **ExemplarReservoir**: 所有方法必须是线程安全的
- **MetricReader**: Collect、ForceFlush、Shutdown 必须是线程安全的
- **MetricExporter**: ForceFlush 和 Shutdown 必须是线程安全的

同步 Instrument 的测量记录操作（如 `Add`、`Record`）也必须是线程安全的，因为同一 Instrument 可能被多个线程并发调用。

## 额外要求

### 数值限制处理

- SDK 必须按照错误处理规范优雅地处理数值限制
- 必须支持 IEEE 754 值，包括 NaN 和 Infinity
- 对于 NaN 测量值：SDK 应当忽略并记录警告
- 对于 Infinity 测量值：SDK 应当根据 Instrument 类型做出合理处理

### 扩展性

- 组件应允许在不破坏现有实现的情况下添加新方法
- SDK 应支持自观测（Self-Observability）（开发中）
  - SDK 内部产生的指标（如丢弃的测量值数量）应可通过标准机制导出

### 环境变量

SDK 必须遵循 SDK 环境变量规范，支持以下相关变量：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `OTEL_METRICS_EXEMPLAR_FILTER` | `trace_based` | 控制 Exemplar 过滤策略 |
| `OTEL_METRIC_EXPORT_INTERVAL` | `60000` | 周期性导出间隔（毫秒） |
| `OTEL_METRIC_EXPORT_TIMEOUT` | `30000` | 导出超时时间（毫秒） |

### SDK 关闭行为

SDK 关闭时：
1. 刷新所有待处理的指标数据
2. 通知所有已注册的 MetricReader 执行最终采集
3. 关闭所有 MetricExporter
4. 释放所有持有的资源

关闭操作完成后，所有后续的测量记录均应被丢弃（no-op）。

## 接口汇总

### MeterProvider 接口

```
接口 MeterProvider {
  // 获取或创建 Meter 实例
  GetMeter(name, version?, schema_url?, attributes?) -> Meter

  // 通知所有 MetricReader 执行导出
  ForceFlush(timeout?) -> bool

  // 关闭 SDK，释放所有资源
  Shutdown(timeout?) -> bool
}
```

### MetricReader 接口

```
接口 MetricReader {
  // 注册关联的 MeterProvider（SDK 内部调用）
  Register(producer)

  // 收集当前所有指标数据
  Collect(timeout?) -> MetricData

  // 刷新所有待处理的导出
  ForceFlush(timeout?) -> bool

  // 关闭 MetricReader
  Shutdown(timeout?) -> bool
}
```

### MetricExporter 接口

```
接口 MetricExporter {
  // 导出一批指标数据点
  Export(batch) -> ExportResult

  // 刷新待处理数据
  ForceFlush(timeout?) -> bool

  // 关闭导出器
  Shutdown(timeout?) -> bool

  // 查询支持的时间性
  GetTemporality(instrument_type) -> Temporality

  // 查询默认聚合方式
  GetDefaultAggregation(instrument_type) -> Aggregation
}
```

### MetricProducer 接口

```
接口 MetricProducer {
  // 生产并返回指标数据批次
  Produce(metricFilter?) -> MetricData
}
```

## 数据模型关键概念

### InstrumentationScope

标识产生指标的库或组件：
- `name`: 库名称（必填）
- `version`: 库版本（可选）
- `schema_url`: Schema URL（可选）
- `attributes`: 额外属性（可选，开发中）

### Resource

描述产生遥测数据的实体：
- 通常包含 `service.name`、`service.version` 等标准属性
- 在 MeterProvider 级别配置，所有指标共享同一 Resource

### Metric Stream

由以下要素唯一确定：
- Instrument 名称
- Instrument 类型
- Instrument 单位
- InstrumentationScope
- Resource

### 数据点类型

| 数据点类型 | 适用聚合 | 说明 |
|---|---|---|
| NumberDataPoint | Sum, Last Value | 单一数值 |
| HistogramDataPoint | Explicit Bucket Histogram | 含桶的直方图 |
| ExponentialHistogramDataPoint | Base2 Exponential Histogram | 指数直方图 |
| SummaryDataPoint | （遗留，仅用于兼容） | 分位数摘要 |

## 状态说明

本规范中的状态标记含义：
- **Stable（稳定）**: 功能已定稿，向后兼容
- **Development（开发中）**: 功能尚在开发，可能变更，不保证向后兼容

---

*本文档依据 OpenTelemetry Metrics SDK 规范翻译整理，原文见 https://opentelemetry.io/docs/specs/otel/metrics/sdk/*