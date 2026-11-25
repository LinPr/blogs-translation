# Metrics（指标）

> 原文: https://opentelemetry.io/docs/concepts/signals/metrics/

指标（Metric）是对服务在运行时的测量。捕获一次测量的那一刻称为**指标事件（metric event）**，它不仅包含测量值本身，还包含捕获时的时间戳以及关联的元数据。

应用程序与基础设施组件的监控指标，是了解系统健康状况的重要手段。在分布式系统中，收集指标所带来的运营成本，可以帮助我们理解系统的行为。

---

## Meter Provider（Meter 提供者）

**MeterProvider** 是 `Meter` 的工厂类，是使用 OpenTelemetry 指标功能的第一步。在大多数应用中，MeterProvider 只会被初始化一次，其生命周期与应用程序的生命周期保持一致。MeterProvider 的初始化过程还包括 Resource（资源）和 Exporter（导出器）的配置。

某些语言的 SDK 会自动初始化一个全局的 MeterProvider，供整个应用程序使用。

---

## Meter（Meter 实例）

**Meter** 负责创建指标工具（instrument）并在运行时捕获关于服务的测量数据。Meter 不能直接实例化，必须通过 MeterProvider 获取。

---

## Metric Exporter（指标导出器）

**Metric Exporter** 负责将收集到的指标数据发送至消费端。消费端可以是：

- 标准输出（stdout），用于本地调试
- OpenTelemetry Collector（OTel 采集器）
- 任何开源或商业可观测性后端

---

## Metric Instruments（指标工具）

在 OpenTelemetry 中，测量行为通过**指标工具（Metric Instruments）**来完成。每个工具由以下属性定义：

- **名称（Name）**
- **类型（Kind）**
- **单位（Unit）**（可选）
- **描述（Description）**（可选）

名称和单位通常遵循语义约定（Semantic Conventions），以确保通用场景下的一致性。

OpenTelemetry 定义了以下七种指标工具类型：

| 工具名称 | 类型 | 描述 |
|---|---|---|
| **Counter**（计数器） | 同步 | 只能单调递增，类似里程表 |
| **Asynchronous Counter**（异步计数器） | 异步 | 与 Counter 相同语义，但每次导出周期仅采样一次 |
| **UpDownCounter**（上下计数器） | 同步 | 可以增大也可以减小，例如队列深度 |
| **Asynchronous UpDownCounter**（异步上下计数器） | 异步 | 与 UpDownCounter 相同语义，但每次导出周期仅采样一次 |
| **Gauge**（测量仪） | 同步 | 在读取时记录当前值 |
| **Asynchronous Gauge**（异步测量仪） | 异步 | 与 Gauge 相同语义，每次导出周期采集一次 |
| **Histogram**（直方图） | 同步 | 对值进行客户端聚合，适用于请求延迟等分布统计场景 |

### 同步工具与异步工具

- **同步工具**：在请求或操作发生时由应用代码显式调用，每次调用记录一个测量值。
- **异步工具**：通过回调函数注册，SDK 在每次导出周期到来时调用该回调，每个导出周期仅采集一次值。

---

## Aggregation（聚合）

**聚合（Aggregation）** 是将多次测量值合并为一个时间窗口内指标事件的统计信息的过程。OTLP 协议传输的正是这类聚合后的指标数据。

每种指标工具都有一个默认的聚合策略，可通过 **Views** 覆盖。

与链路追踪（Tracing）不同，指标提供的是**统计聚合信息**，而非单次请求的上下文。指标常见的使用场景包括：

- 报告服务处理的字节总数
- 报告调用持续时间
- 报告请求体大小
- 报告 CPU 或内存使用量
- 报告活跃请求数量
- 报告平均账户余额

---

## Views（视图）

**Views** 允许 SDK 用户自定义指标的输出行为，包括：

- 控制哪些工具被处理或忽略
- 使用哪种聚合策略
- 最终输出中包含哪些属性（Attributes）

Views 是调优指标数据管道的核心机制，可用于降低基数、改变聚合方式或过滤不必要的属性。

---

## Cardinality Limits（基数限制）

**基数（Cardinality）** 指的是某个指标的唯一属性组合的数量。SDK 在内存中为每个唯一属性组合维护一份独立的聚合状态，因此，高基数属性（如用户 ID、原始 URL 路径）可能导致内存无限增长。

### 默认限制

每个指标流（metric stream）默认允许最多 **2000** 个唯一属性组合（可通过 Views 调整）。

### 超出限制时的行为

当唯一属性组合数量超出限制后，多余的组合**不会被丢弃**，而是被折叠（fold）到一个统一的**溢出数据点（overflow data point）**中，该数据点标记为：

```
otel.metric.overflow=true
```

此机制具有以下三个重要特性：

- **不丢失测量值**：所有测量值都会被保留，只是其属性被替换为溢出标记。
- **内存有界**：SDK 追踪的唯一组合数量永远不会超过配置的上限。
- **溢出可观测**：统一的溢出标记使得跨服务、跨语言的溢出检测成为可能。

### 溢出的潜在问题

溢出的代价是：任何对溢出指标按属性进行过滤或分组的查询都会**统计不足（undercount）**。

例如，如果一个计数器同时记录了 `url.path`（高基数）和 `success`（低基数，如布尔值）两个属性，当发生溢出时，整个属性组合都会被折叠进溢出数据点——不仅仅是高基数的 `url.path`。这意味着，即便 `success` 本身基数很低，基于 `success=false` 构建的错误率告警也**可能停止触发**，因为那些被折叠的测量值对该过滤器不可见。

---

## What the Limit Does Not Apply To（限制不适用的范围）

基数限制**仅**适用于通过指标 API 记录的属性（即测量属性）。以下两类属性**不受限制影响**：

| 属性类别 | 示例 | 说明 |
|---|---|---|
| **Resource 属性** | `service.name`, `service.instance.id` | 描述产生指标的实体，出现在每个数据点上，包括溢出数据点 |
| **Instrumentation Scope 属性** | 创建 Meter 时设置的属性 | 描述检测库，同样出现在每个数据点上，包括溢出数据点 |

> **注意**：这并不意味着应该将测量属性移至 Resource 或 Scope 来规避限制。属性应描述其实际关联的内容：Resource 用于描述产生遥测数据的实体，Scope 用于描述检测库，测量属性用于描述单个事件。

---

## Temporality and Cardinality Limits（时间性与基数限制）

聚合时间性（Aggregation Temporality）会影响基数限制的触达速度，主要针对**同步工具**：

| 时间性 | 行为 | 对基数限制的影响 |
|---|---|---|
| **Delta（增量）** | 每个导出周期重置状态 | 限制仅作用于当前周期内活跃的属性组合，周期结束后状态清空 |
| **Cumulative（累积）** | 跨周期保留状态 | 一旦达到限制，新的属性组合将持续溢出，直到进程重启 |

> 异步工具遵循不同的规则，此处不作详细说明。

---

## Language Support（语言支持）

Metrics 是 OpenTelemetry 规范中的稳定信号（Stable Signal）。各语言 SDK 的支持状态如下：

| 语言 | 状态 |
|---|---|
| C++ | 稳定（Stable） |
| C# / .NET | 稳定（Stable） |
| Erlang / Elixir | 开发中（Development） |
| Go | 稳定（Stable） |
| Java | 稳定（Stable） |
| JavaScript / Node.js | 稳定（Stable） |
| PHP | 稳定（Stable） |
| Python | 稳定（Stable） |
| Ruby | 开发中（Development） |
| Rust | Beta |
| Swift | 开发中（Development） |

---

## Specification（规范参考）

如需进一步了解技术细节，请参阅 OpenTelemetry 官方规范中的指标信号部分：

- [Metrics API 规范](https://opentelemetry.io/docs/specs/otel/metrics/api/)
- [Metrics SDK 规范](https://opentelemetry.io/docs/specs/otel/metrics/sdk/)
- [Metrics 数据模型规范](https://opentelemetry.io/docs/specs/otel/metrics/data-model/)
