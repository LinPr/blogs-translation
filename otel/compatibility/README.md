# OTel 兼容性说明

> 原文: https://opentelemetry.io/docs/compatibility/

本文档涵盖 OpenTelemetry 与其他可观测性工具之间的集成、适配与迁移，提供可靠的插桩方案以确保系统演进过程中的互操作性。

---

## 目录

- [Prometheus 互操作性](#prometheus-互操作性)
  - [Prometheus 客户端库与 OpenTelemetry 对比](#prometheus-客户端库与-opentelemetry-对比)
  - [OTLP 指标导出至 Prometheus](#otlp-指标导出至-prometheus)
- [迁移指南](#迁移指南)
  - [从 OpenTracing 迁移至 OpenTelemetry](#从-opentracing-迁移至-opentelemetry)
  - [从 OpenCensus 迁移至 OpenTelemetry](#从-opencensus-迁移至-opentelemetry)
  - [Jaeger 客户端迁移](#jaeger-客户端迁移)

---

## Prometheus 互操作性

本节介绍 OpenTelemetry 与 Prometheus 之间的兼容性行为、数据交换模式以及两者协同使用时的配置方式。

---

## Prometheus 客户端库与 OpenTelemetry 对比

> 原文: https://opentelemetry.io/docs/compatibility/prometheus/client-libraries/

### 核心概念差异

#### 注册表 / MeterProvider

Prometheus 将指标注册到一个（通常是全局的）注册表，导出器单独连接。在 OTel 中，`MeterProvider` 是核心——你从中获取 `Meter`，创建仪器（instrument），由 SDK 负责处理与导出。两个系统都支持全局提供者和显式实例。

#### 标签名称（属性）

Prometheus 要求在创建时声明标签*名称*；值通过 `labelValues(...)` 在记录时绑定。OTel 无需预先声明——键和值都在测量时通过 `Attributes` 提供。

#### 命名约定

| 方面 | Prometheus | OpenTelemetry |
|---|---|---|
| 命名风格 | `snake_case` | 点分命名（如 `hvac.on`） |
| 计数器后缀 | 以 `_total` 结尾 | 无后缀 |
| 命名空间 | 名称前缀包含应用/库名（如 `smart_home_hvac_on_seconds_total`） | 所属关系通过 `Meter` 名称表达（如 `smart.home`） |
| 导出转换 | — | 点→下划线，单位缩写展开（`s`→`seconds`），计数器追加 `_total` |

#### 有状态 vs 回调仪器

两个系统都支持两种模式：

- Prometheus：有状态型（`Counter`、`Gauge`）vs 函数型（`GaugeFunc`、`CounterFunc`）
- OTel：同步型（synchronous）vs 异步型（asynchronous / observable）

#### OTel API/SDK 分离

插桩代码应仅依赖 API，而不依赖 SDK。SDK（具体提供者、导出器、处理管道）在启动时配置一次。这将库代码与特定 SDK 版本解耦，并支持无操作（no-op）测试。

#### OTel 插桩范围（Instrumentation Scope）

每组仪器属于一个具名的 `Meter`。导出至 Prometheus 时，会自动添加 `otel_scope_name` 和 `otel_scope_version` 标签。可通过 `without_scope_info` 抑制这些标签（仅当每个指标名称来自单一范围时安全）。

#### 聚合时态（Aggregation Temporality）

Prometheus 始终为累积型（cumulative）。OTel 支持累积型和增量型（delta），但 Prometheus 导出器强制使用累积型——对 Prometheus 迁移用户透明。

#### 资源属性

Prometheus 使用 `job` 和 `instance` 标签（由服务端添加）。OTel 拥有包含 `service.name` 和 `service.instance.id` 等属性的 `Resource`，导出时映射为 `job`/`instance`。其余属性出现在 `target_info` 指标中。可通过 `without_target_info` 和 `with_resource_constant_labels` 进行配置。

---

### 初始化

#### 暴露 Prometheus 抓取端点

**Prometheus 方式（Java）：** 创建 `Counter`，调用 `.register()` 将其添加至默认注册表，然后在 9464 端口启动 `HTTPServer`。

**OTel 方式（Java）：**

```java
OpenTelemetrySdk sdk = OpenTelemetrySdk.builder()
    .setMeterProvider(SdkMeterProvider.builder()
        .registerMetricReader(PrometheusHttpServer.builder().setPort(9464).build())
        .build())
    .build();
OpenTelemetry openTelemetry = sdk; // 使用 API 类型，而非 SDK 类型
Meter meter = openTelemetry.getMeter("smart.home");
LongCounter doorOpens = meter.counterBuilder("door.opens")
    .setDescription("Total number of times a door has been opened").build();
doorOpens.add(1, FRONT_DOOR);
```

**Prometheus 方式（Go）：** 创建注册表，注册 `CounterVec`，将 `promhttp.HandlerFor(reg, ...)` 挂载至 `/metrics`。

**OTel 方式（Go）：**

```go
exporter, _ := prometheus.New()
provider := sdkmetric.NewMeterProvider(sdkmetric.WithReader(exporter))
http.Handle("/metrics", promhttp.Handler())
meter := provider.Meter("smart.home")
doorOpens, _ := meter.Int64Counter("door.opens", metric.WithDescription("..."))
doorOpens.Add(ctx, 1, metric.WithAttributes(attribute.String("door", "front")))
```

#### 推送至 OTLP 端点

**Prometheus 方式（Java）：** 使用 `OpenTelemetryExporter.builder().protocol(...).endpoint(...).intervalSeconds(60).buildAndStart()`。

**OTel 方式（Java）：** 将 `OtlpHttpMetricExporter` 包装在 `PeriodicMetricReader` 中，并注册到 `SdkMeterProvider`。

**OTel 方式（Go）：** 使用 `otlpmetrichttp.New(ctx)` 和 `sdkmetric.NewPeriodicReader(exporter)`。

> 注意：Prometheus Go 客户端库没有内置的 OTLP 推送导出器。

---

### Counter（计数器）

Prometheus `Counter` 直接映射为 OTel `Counter`。

**Prometheus 独有特性（OTel 无对应）：**
- 序列预初始化（`initLabelValues`）——序列在任何记录之前以值 0 出现
- 预绑定序列（缓存 `labelValues()` 结果）——在热路径上跳过内部查找（OTel 正在讨论此功能）

**主要差异：**

| 方面 | Prometheus | OpenTelemetry |
|---|---|---|
| 增量方法 | `inc()` 或 `inc(value)` | `add(value)`（必须提供显式值） |
| 类型分离 | 单一 `Counter` 类型 | `LongCounter`（默认）和 `DoubleCounter`（通过 `.ofDoubles()`） |
| Go 语言 | 单一方法 | `meter.Float64Counter` 和 `meter.Int64Counter` 为独立方法，返回 `(Instrument, error)` |

> 建议：预先分配 `AttributeKey` 和静态 `Attributes` 对象，以避免在热路径上每次调用时分配内存。

---

### 回调（异步）计数器

当累积总量由外部维护（如硬件设备），且希望在采集时观测时使用。

**OTel 方式（Java）：**

```java
meter.counterBuilder("energy.consumed").setUnit("J").ofDoubles()
    .buildWithCallback(measurement -> {
        measurement.record(SmartEnergyMeter.getUpstairsJoules(), UPSTAIRS);
    });
```

**OTel 方式（Go）：** 使用 `meter.Float64ObservableCounter(...)` 配合 `meter.RegisterCallback(func, instrument)`。

**关键差异：** OTel 中回调注册与仪器创建解耦；回调接收的是 `Observer`，而非构建器。

---

### Gauge（仪表）

Prometheus `Gauge` 对应 OTel 中两个不同类型：

| OTel 类型 | 含义 | 示例 |
|---|---|---|
| `Gauge` | 非加和型，快照值 | 温度。不能跨实例求和 |
| `UpDownCounter` | 加和型，可增可减 | 活跃连接数、队列深度。可跨实例求和 |

**Gauge 主要差异：**
- `set(value)` → `record(value)`（OTel Gauge）
- OTel Gauge 没有 `inc()`/`dec()`/`add()` 方法——只有 `record()`

**UpDownCounter 主要差异：**
- `inc()`/`dec()`/`set()` → `add(delta)`，delta 可为负值
- 递增使用 `add(1)`，递减使用 `add(-1)`

**回调 Gauge（OTel `ObservableGauge`）：** 用于从外部获取值（温控器、传感器等）。

---

### Histogram（直方图）

Prometheus `Histogram` 对应 OTel `Histogram`。两者均通过可配置的桶边界来测量值的分布。

**主要差异：**

| 方面 | Prometheus | OpenTelemetry |
|---|---|---|
| 桶边界配置 | 创建时指定 | 通过 SDK `View` 配置（将插桩与配置分离） |
| 记录方法 | `observe(value, labels)` | `record(value, attributes)`；Go 还需要 `context.Context` |
| 桶边界 SDK 配置 | — | 使用 `ExplicitBucketHistogramAggregation` |

**回调（异步）直方图：** 两个系统均支持。OTel 使用 `buildWithCallback` / `Float64ObservableHistogram` + `RegisterCallback`。

---

###    Résumé（摘要）

Prometheus `Summary`（客户端分位数计算）**在 OTel 中没有直接对应**。OTel 故意省略客户端分位数计算，因为它无法在多实例之间准确聚合。

**推荐替代方案：** 使用 OTel `Histogram`——分位数可在服务端计算（如在 Prometheus 或后端系统中）。

> 例外：对于无法避免使用 Summary 的场景，OTel Java SDK 提供了实验性的 `Summary` 仪器。

---

### Info 指标

Prometheus `Info` 指标暴露静态键值元数据（如构建版本、库版本）。OTel 的对应做法是设置**资源属性**（进程级元数据），这些属性在 Prometheus 输出中以 `target_info` 指标的形式呈现。

对于每个序列的元数据，使用一个设置为常量 1 的 `Gauge`，并将元数据作为属性——与 Prometheus `Info` 中使用的模式相同。

---

### 概念对照总表

| 概念 | Prometheus | OpenTelemetry |
|---|---|---|
| 注册表 | `PrometheusRegistry`（全局默认） | `MeterProvider` |
| 指标创建 | `.register()` | `meter.counterBuilder(...)` 等 |
| 标签/属性 | 预先声明名称，记录时提供值 | 记录时同时提供键和值 |
| 命名风格 | `snake_case`，单位包含在名称中 | 点分命名，单位单独指定 |
| 计数器类型 | 单一 `Counter` | `LongCounter` / `DoubleCounter` |
| 仪表类型 | 单一 `Gauge` | `Gauge` + `UpDownCounter` |
| 异步仪器 | `*WithCallback` / `*Func` | Observable 仪器 + `RegisterCallback` |
| 导出配置 | 附加到注册表 | SDK `MetricReader` / 导出器 |
| 分位数 | `Summary`（客户端计算） | `Histogram`（服务端计算） |
| 静态元数据 | `Info` 指标 | 资源属性 → `target_info` |

---

## OTLP 指标导出至 Prometheus

> 原文: https://opentelemetry.io/docs/compatibility/prometheus/otlp-metrics-export/

Prometheus 本质上是拉取型（pull-based）——它定期抓取端点。较新版本通过 HTTP 上的 OTLP 增加了推送支持，允许 OpenTelemetry SDK 直接将指标发送到作为 OTLP 接收器运行的 Prometheus。

> 此方式适用于**简单设置、实验性场景或本地开发环境**。对于生产环境，建议使用 OTel Collector 作为中间层。

### 前提条件

- 使用兼容 OTLP 的 `prometheus.yml` 配置 Prometheus
- 启用 OTLP 接收器（参考官方 Prometheus 指南）

### 环境变量配置

向本地 Prometheus 实例发送指标的四个核心环境变量：

```bash
export OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
export OTEL_EXPORTER_OTLP_METRICS_ENDPOINT=http://localhost:9090/api/v1/otlp
export OTEL_TRACES_EXPORTER=none
export OTEL_LOGS_EXPORTER=none
```

默认推送间隔为 60 秒。设置为 15 秒可获得更快的告警响应，但会增加开销：

```bash
export OTEL_METRIC_EXPORT_INTERVAL=15000
```

强烈建议配置服务标识。若没有 `service.name` 和 `service.instance.id`，"将难以可靠地识别服务或区分不同实例"：

```bash
export OTEL_SERVICE_NAME="my-example-service"
export OTEL_RESOURCE_ATTRIBUTES="service.instance.id=$(uuidgen)"
```

> `service.instance.id` 应在每次启动时生成一个新的 UUID，每当资源属性发生变化时重新生成。

### SDK 配置

如果环境变量已正确加载，OTel SDK 会自动读取它们。导出器和读取器应与对应语言 SDK 文档中描述的 OTLP 设置匹配。

---

## 迁移指南

OpenTelemetry 由 OpenTracing 和 OpenCensus 合并而成，被认为是"两者的下一个主要版本"。项目的核心目标之一是向后兼容性，并为现有用户提供平滑的迁移路径。

---

## 从 OpenTracing 迁移至 OpenTelemetry

> 原文: https://opentelemetry.io/docs/compatibility/migration/opentracing/

### 概述

OpenTelemetry 通过在同一代码库中同时支持两套 API 来保持与 OpenTracing 的向后兼容性。每个 OpenTelemetry SDK 都提供了一个 **OpenTracing shim**（桥接层）——让 OTel SDK 能够消费 OpenTracing 插桩代码。Shim 默认禁用。

---

### 语言版本要求

两套 API 都有最低语言版本要求。OTel 通常要求更高的版本：

| 语言 | OpenTracing API | OpenTelemetry API |
|---|---|---|
| Go | 1.13 | 1.16 |
| Java | 7 | 8 |
| Python | 2.7 | 3.6 |
| JavaScript | 6 | 8.5 |
| .NET | 1.3 | 1.4 |
| C++ | 11 | 11 |

---

### 迁移策略

推荐采用**渐进式**迁移，而非一次性全量替换：

1. 安装 OTel SDK；移除现有的 OpenTracing 实现（如 Jaeger 客户端）。
2. 将 OpenTracing 插桩库替换为对应的 OTel 版本。
3. 更新仪表板和告警以消费新的遥测格式。
4. 此后所有新插桩代码均使用 OTel API 编写。
5. 逐步重新插桩现有代码——现有的 OpenTracing 调用"将继续正常工作"，无需立即移除。

---

### 第一步：安装 OTel SDK

目标是在不更改任何插桩代码的情况下替换底层 SDK，以便轻松隔离任何遥测中断：

- 将 OpenTracing tracer 实现（如 Jaeger 客户端）替换为对应的 OTel 客户端。
- 安装 OpenTracing Shim，以便 OTel 能够消费现有的 OpenTracing 插桩代码。
- 配置 OTel 以与之前相同的协议/格式导出（如 Zipkin），或切换到 OTLP 并通过 Collector 路由。

在继续下一步之前，验证现有仪表板和告警仍然正常工作。

---

### 第二步：逐步替换插桩代码

新代码应完全使用 OTel API。现有应用插桩代码不必严格迁移，但 OpenTracing *插桩库*（用于框架、HTTP 客户端、DB 客户端）应当替换，因为许多 OpenTracing 库正在退役。

> **注意：** 切换到 OTel 插桩库会改变所产生的数据。OTel 使用"语义约定"（semantic conventions）——一个与 OpenTracing 标签不同的、更全面的模型。

**建议的单库替换流程：**

1. 将一个 OpenTracing 库替换为其 OTel 对应版本。
2. 观察由此产生的遥测变化。
3. 在部署到生产环境之前，构建新的仪表板/告警。
4. 可选：使用 Collector 处理规则将新遥测临时转换回旧格式，实现数据重叠过渡期。

---

### 兼容性限制

#### 语义约定

OTel 的"属性"（attributes）与 OpenTracing 的"标签"（tags）不同。替换插桩库会改变发出数据的结构。依赖旧字段的仪表板必须更新。

#### Baggage

OpenTracing 将 baggage 携带在绑定到 `Span` 的 `SpanContext` 中。OTel 将 baggage 视为更低层的独立上下文概念。

**后果：** 通过 OpenTracing API 设置的 baggage 既不能通过 OTel API 访问，也不会被 OTel 传播器注入。**明确不推荐**在使用 baggage 时混用两套 API——所有与 baggage 相关的调用应原子性地迁移至 OTel。

#### JavaScript 上下文管理

OTel JS 依赖上下文管理器（Node.js 中的 `async_hooks`，浏览器中的 `Zones.js`），这些在 OpenTracing 设计时并不存在。

将 active span 作为参数传递的 OpenTracing 代码可能与在上下文管理器中存储 active span 的 OTel 代码发生冲突。在单个 trace 中混用两种方法可能产生"断裂或不匹配的 span"。

**推荐解决方案：** 将完整的代码路径端到端作为单一单元迁移，而不是在同一个 trace 中交叉使用两套 API。

---

### 延伸阅读

- OpenTracing 兼容性规范：`/docs/specs/otel/compatibility/opentracing/`
- 各语言 shim 文档：
  - Go（pkg.go.dev）
  - Java（GitHub）
  - Python（ReadTheDocs）
  - JavaScript（npm `@opentelemetry/shim-opentracing`）
  - .NET
  - C++（GitHub）

---

## 从 OpenCensus 迁移至 OpenTelemetry

> 原文: https://opentelemetry.io/docs/compatibility/migration/opencensus/

OpenCensus 是 OpenTelemetry 的前身项目之一（与 OpenTracing 并列）。OpenTelemetry 提供了 OpenCensus 到 OTel 的迁移路径，与 OpenTracing 类似，通过 shim 层实现过渡期的兼容运行。

> 详细迁移指南请参考官方文档 `/docs/compatibility/migration/opencensus/`。

---

## Jaeger 客户端迁移

> 原文: https://opentelemetry.io/docs/compatibility/migration/（节选）

Jaeger 社区已**弃用其客户端库**，并建议迁移至 OpenTelemetry API、SDK 和插桩库。

**迁移路径：**

- Jaeger 后端自 v1.35 起支持 OTLP 摄取（ingestion）
- 可在 SDK 和 Collector 中将 Jaeger 导出器替换为 OTLP 导出器

**迁移步骤概述：**

1. 将应用中的 Jaeger 客户端库替换为对应语言的 OTel SDK
2. 将导出器从 Jaeger 格式切换为 OTLP 格式
3. 确认 Jaeger 后端版本 ≥ v1.35（支持 OTLP 接收）
4. 验证 trace 数据在 Jaeger UI 中正常显示

---

## 附录：兼容性全景总结

| 工具 | 迁移路径 | 关键机制 | 当前状态 |
|---|---|---|---|
| Prometheus | 双向互操作（scrape + OTLP push） | Prometheus 导出器、OTLP 接收器 | 生产可用 |
| OpenTracing | 通过 shim 层渐进迁移 | OpenTracing Shim | OpenTracing 已归档，推荐迁移 |
| OpenCensus | 通过 shim 层渐进迁移 | OpenCensus Shim | OpenCensus 已归档，推荐迁移 |
| Jaeger 客户端 | 替换为 OTel SDK + OTLP 导出器 | OTLP 导出器、Jaeger v1.35+ | Jaeger 客户端已弃用 |
