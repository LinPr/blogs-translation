# Metrics Exporters 规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/sdk_exporters/

## 概述

本规范定义了 OpenTelemetry Metrics SDK 的 Exporter 接口和实现要求。Metrics Exporter 负责将收集的指标数据导出到不同的目标系统。OpenTelemetry 规范定义了以下四种标准 Exporter 实现：

- **In-memory Exporter** - 内存导出器
- **OTLP Exporter** - OpenTelemetry Protocol 导出器
- **Prometheus Exporter** - Prometheus 导出器
- **Standard Output Exporter** - 标准输出导出器

---

## 1. In-memory Exporter (内存导出器)

### 1.1 定义与用途

In-memory Exporter 是一个 **Push Metric Exporter**，它将指标数据累积在本地内存中以供检查，特别适用于单元测试场景。

### 1.2 状态

**Stable** (稳定)

### 1.3 配置要求

#### 1.3.1 Temporality 配置

**MUST 提供**配置选项来设置 MetricReader 输出的 temporality，该配置是 instrument kind 的函数：

- **配置选项名称**: MAY 命名为 `temporality`
- **默认行为**: **MUST** 默认为所有 instrument kinds 设置 temporality 为 `Cumulative`

#### 1.3.2 Aggregation 配置

**MAY 提供**配置选项来设置 MetricReader 的默认 aggregation，该配置是 instrument kind 的函数：

- **配置选项名称**: MAY 命名为 `default_aggregation`
- **默认行为**: **MUST** 默认使用 SDK 的默认 aggregation

### 1.4 MetricReader 配对

对于支持自动 MetricReader 配置机制的语言（例如通过 `OTEL_METRICS_EXPORTER` 环境变量）：

- **MUST** 默认与 periodic exporting MetricReader 配对

### 1.5 参考

- MetricReader SDK 规范
- 默认 aggregation 规范
- SDK 环境变量文档（用于 exporter 选择）

---

## 2. OTLP Metrics Exporter

### 2.1 定义

OTLP Metrics Exporter 是一个 **Push Metric Exporter**，使用 OpenTelemetry Protocol 传输指标数据。

### 2.2 状态

**Stable** (稳定)

### 2.3 核心配置要求

#### 2.3.1 Temporality 配置

Exporter **MUST** 提供配置选项，用于根据 instrument kind 设置输出 temporality：

- **配置选项名称**: MAY 命名为 `temporality`
- **默认值**: Cumulative temporality，适用于所有 instrument kinds

#### 2.3.2 Default Aggregation 配置

Exporter **MUST** 提供配置选项，用于根据 instrument kind 设置默认 aggregation：

- **配置选项名称**: MAY 命名为 `default_aggregation`
- **默认行为**: **MUST** 为所有 instrument kinds 设置 SDK 的默认 aggregation

### 2.4 自动配置

当语言支持通过 `OTEL_METRICS_EXPORTER` 自动配置 MetricReader 时：

- **MUST** 与 **periodic exporting MetricReader** 配对
- **MUST** 使用 `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` 配置 temporality
- **MUST** 使用 `OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION` 配置 histogram aggregation（如果已实现）

### 2.5 环境变量

| 环境变量 | 用途 | 默认值 |
|---------|------|--------|
| `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` | 根据 instrument kind 配置聚合 temporality | `cumulative` |
| `OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION` | 配置 Histogram instruments 的默认 aggregation | `explicit_bucket_histogram` |

两个环境变量均为 Enum 类型（不区分大小写）。

### 2.6 Temporality Preference 取值

#### 2.6.1 `Cumulative`

为所有 instrument kinds 使用 cumulative aggregation。

#### 2.6.2 `Delta`

- **Counter**: Delta
- **Asynchronous Counter**: Delta
- **Histogram**: Delta
- **UpDownCounter**: Cumulative
- **Asynchronous UpDownCounter**: Cumulative

#### 2.6.3 `LowMemory`

- **Synchronous Counter**: Delta
- **Histogram**: Delta
- **Synchronous UpDownCounter**: Cumulative
- **Asynchronous Counter**: Cumulative
- **Asynchronous UpDownCounter**: Cumulative

**说明**: `LowMemory` 模式通过避免以下转换来减少内存开销：
- 在 Cumulative 模式下需要的 delta-to-cumulative 转换
- 在 Delta 模式下异步计数器需要的 cumulative-to-delta 转换

### 2.7 Histogram Aggregation 取值

| 取值 | 说明 |
|------|------|
| `explicit_bucket_histogram` | 使用 Explicit Bucket Histogram Aggregation |
| `base2_exponential_bucket_histogram` | 使用 Base2 Exponential Bucket Histogram Aggregation |

### 2.8 合规性

Exporter **MUST** 同时遵循通用的 OpenTelemetry Protocol Exporter 规范。

### 2.9 参考

基于 OTEP0131 (OTLP Exporters Configurable Export Behavior)。

---

## 3. Prometheus Exporter

### 3.1 核心模型

Prometheus Exporter **MUST** 是一个响应 HTTP 请求的 **Pull Metric Exporter**。

#### 3.1.1 指标转换

- **MUST** 根据 Prometheus Compatibility 规范转换 OTel metrics
- **SHOULD** 在可用时使用官方 Prometheus client library
- **MUST NOT** 使用非官方的 Prometheus client library
- 如果使用 client library，**SHOULD** 建模为 "custom Collector"，以便与现有 Prometheus instrumentation 共存

### 3.2 状态

包含 **Stable**（稳定）和 **Development**（开发中）特性。

### 3.3 格式要求

#### 3.3.1 支持的格式

- **MUST** 支持 text-based format version `0.0.4`
- **MUST NOT** 使用 Prometheus Remote Write format
- **MUST NOT** 使用 OpenMetrics protobuf format
- **SHOULD NOT** 在 metric points 上添加显式时间戳
- Exemplars 和 Exponential Histograms 可选（text format 中不支持）

### 3.4 SDK 输出行为

- 最多 **MAY** 暴露一个 `target` info metric
- Temporality **MUST** 为所有 instrument kinds 设置为 `cumulative`

### 3.5 配置选项

| 配置选项 | 默认值 | 状态 | 说明 |
|---------|--------|------|------|
| `host` | `localhost` | Stable | 服务指标的主机地址 |
| `port` | `9464` | Stable | 服务指标的端口号 |
| `default_aggregation` | SDK 默认值 | Stable | 每个 instrument 的 aggregation 函数 |
| `resource_constant_labels` | 无标签添加 | Development | 选择性地将 resource attributes 作为 labels |
| `translation_strategy` | `UnderscoreEscapingWithSuffixes` | Development | 名称转换策略控制 |
| `scope_info_enabled` | `true` | Stable | 是否包含 scope labels |
| `target_info_enabled` | `true` | Development | 是否生成 target info metric |

### 3.6 Translation Strategy 选项

#### 3.6.1 `UnderscoreEscapingWithSuffixes` (默认)

完整的字符转义加上类型/单位后缀。

#### 3.6.2 `UnderscoreEscapingWithoutSuffixes`

仅字符转义，不添加后缀。

#### 3.6.3 `NoUTF8EscapingWithSuffixes`

不进行字符转义，但添加后缀。

#### 3.6.4 `NoTranslation`

名称完全不转换，直接透传。

### 3.7 Content Negotiation (内容协商)

- **MUST** 通过 `Accept` header 支持 content negotiation
- 内容协商的输出结果**优先于**配置的 `translation_strategy`
- **示例**: 如果客户端请求 `escaping=underscores`，即使配置了 `NoTranslation`，也**必须**应用下划线转义

### 3.8 关键要求总结

| 要求级别 | 描述 |
|---------|------|
| **MUST** | Pull 模式 HTTP exporter |
| **MUST** | 支持 text format `0.0.4` |
| **MUST** | 按 Prometheus Compatibility 规范转换 |
| **MUST** | Cumulative temporality |
| **MUST** | 支持 Accept header 协商 |
| **MUST NOT** | 使用 Remote Write 或 protobuf 格式 |
| **SHOULD** | 使用官方 Prometheus client library |
| **SHOULD** | 建模为 custom Collector |
| **SHOULD NOT** | 添加显式时间戳 |

---

## 4. Standard Output Exporter (标准输出导出器)

### 4.1 定义

Standard Output Exporter 是一个 **Push Metric Exporter**，将指标数据写入 stdout/console。

### 4.2 状态

**Stable** (稳定)

### 4.3 输出格式

- **输出格式未指定**，依赖于具体实现
- **仅用于调试和学习** - 不适用于生产环境
- 如果需要标准化的 stdout 格式，推荐使用 **File Exporter** 作为替代方案
- 规范明确警告："输出格式未标准化，可能随时更改"

### 4.4 命名

SDK 作者 **MAY** 为其语言选择最惯用的名称，例如：

- `ConsoleExporter`
- `StdoutExporter`
- `StreamExporter`

### 4.5 配置要求

#### 4.5.1 Temporality 配置

**MUST** 提供配置选项来设置 MetricReader 输出的 temporality（根据 instrument kind）：

- **配置选项名称**: MAY 命名为 `temporality`
- **默认值**: Cumulative，适用于所有 instrument kinds

#### 4.5.2 Default Aggregation 配置

**MAY** 提供配置选项来设置每个 instrument kind 的默认 aggregation：

- **配置选项名称**: MAY 命名为 `default_aggregation`
- **默认行为**: 遵循 SDK 的标准默认 aggregation

### 4.6 自动配置

当语言支持自动 MetricReader 配对时（例如通过 `OTEL_METRICS_EXPORTER`）：

- **MUST** 与 periodic exporting MetricReader 配对
- 默认的 `exportIntervalMilliseconds` 为 **10000** (10 秒)

### 4.7 使用建议

**关键要点**: 使用此 exporter 进行本地开发和诊断。规范明确警告输出格式未标准化，可能随时更改。

---

## 5. 通用要求总结

### 5.1 Exporter 类型分类

| Exporter | 类型 | 传输方式 |
|----------|------|---------|
| In-memory | Push | 本地内存 |
| OTLP | Push | OpenTelemetry Protocol |
| Prometheus | Pull | HTTP (text format) |
| Standard Output | Push | stdout/console |

### 5.2 配置选项对比

| 配置项 | In-memory | OTLP | Prometheus | Stdout |
|-------|-----------|------|------------|--------|
| `temporality` | MUST | MUST | MUST (cumulative) | MUST |
| `default_aggregation` | MAY | MUST | Stable 选项 | MAY |
| `host` / `port` | N/A | N/A | Stable | N/A |
| `translation_strategy` | N/A | N/A | Development | N/A |

### 5.3 MetricReader 配对要求

所有 exporters 在支持自动配置的语言中：

- **MUST** 与 periodic exporting MetricReader 配对（除 Prometheus 为 pull 模式外）

### 5.4 默认 Temporality 对比

| Exporter | 默认 Temporality |
|----------|-----------------|
| In-memory | Cumulative (所有 instrument kinds) |
| OTLP | Cumulative (可通过环境变量配置) |
| Prometheus | Cumulative (强制要求) |
| Stdout | Cumulative (所有 instrument kinds) |

---

## 6. 合规性与参考

### 6.1 规范要求级别

本规范使用以下关键词定义要求级别：

- **MUST** / **MUST NOT** - 强制性要求
- **SHOULD** / **SHOULD NOT** - 推荐性要求
- **MAY** - 可选性要求

### 6.2 相关规范

- MetricReader SDK 规范
- OpenTelemetry Protocol Exporter 通用规范
- Prometheus Compatibility 规范
- SDK 环境变量规范
- OTEP0131: OTLP Exporters Configurable Export Behavior

### 6.3 环境变量汇总

| 环境变量 | 适用 Exporter | 默认值 |
|---------|--------------|--------|
| `OTEL_METRICS_EXPORTER` | 所有 | - |
| `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` | OTLP | `cumulative` |
| `OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION` | OTLP | `explicit_bucket_histogram` |

---

## 7. 实现注意事项

### 7.1 生产环境选择

- **生产推荐**: OTLP Exporter 或 Prometheus Exporter
- **调试/测试**: Standard Output Exporter 或 In-memory Exporter
- **不推荐生产使用**: Standard Output Exporter（输出格式未标准化）

### 7.2 内存优化

使用 OTLP Exporter 时，可通过 `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=LowMemory` 减少内存开销。

### 7.3 Prometheus 集成

- 使用官方 Prometheus client library
- 建模为 custom Collector
- 注意 content negotiation 优先于配置的 translation strategy
- 默认端口 `9464`

### 7.4 测试策略

In-memory Exporter 专为单元测试设计，可在内存中累积指标数据以供断言验证。

---

**文档版本**: 基于 OpenTelemetry Specification (Stable)  
**最后更新**: 2026-07-28