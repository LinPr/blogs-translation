# 兼容性规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/compatibility/

OpenTelemetry 兼容性规范定义了 OpenTelemetry 如何与现有的可观测性系统和格式进行互操作。本文档涵盖了以下四个主要兼容性领域：

- **Prometheus 和 OpenMetrics 兼容性** - 定义 OTLP 与 Prometheus 相关格式的互操作
- **OpenCensus 兼容性** - 提供从 OpenCensus 迁移的向后兼容性（已弃用）
- **OpenTracing 兼容性** - 通过 shim 层提供 OpenTracing API 兼容性（已弃用）
- **非 OTLP 日志格式中的 Trace Context** - 定义如何在传统日志格式中嵌入追踪上下文

---

## 1. Prometheus 和 OpenMetrics 兼容性

> 详细规范: https://opentelemetry.io/docs/specs/otel/compatibility/prometheus_and_openmetrics/

本节定义了 OpenTelemetry (OTLP) 如何与 Prometheus 相关格式进行互操作。

### 1.1 涵盖的格式

**抓取（拉取模式）：**
- Prometheus 文本暴露格式
- Prometheus protobuf 格式
- OpenMetrics 文本和 protobuf 格式

**推送模式：** Prometheus Remote Write

### 1.2 Prometheus → OTLP 转换

#### 元数据转换

- **指标名称**：Prometheus 指标名称直接成为 OTLP 指标名称（不做修改）
- **HELP 元数据** → OTLP description（描述）
- **UNIT 元数据** → OTLP unit（单位），通过 UCUM 缩写进行转换
  - 例如：`seconds` → `s`，`bytes` → `By`
- **TYPE 元数据**：驱动数据类型选择，必须存储在 `metric.metadata` 的 `prometheus.type` 字段中

#### 类型映射表

| Prometheus 类型 | OTLP 类型 |
|---|---|
| Counter | Monotonic Sum（单调累加） |
| Gauge | Gauge（测量值） |
| Histogram | Histogram（直方图） |
| Summary | Summary（摘要） |

| Info | Non-Monotonic Sum（非单调累加） |
| StateSet | Non-Monotonic Sum（非单调累加） |
| Unknown | Gauge（测量值） |
| GaugeHistogram | **丢弃（Dropped）** |

#### 直方图（Histogram）转换规则

- 桶边界成为显式边界（explicit bounds）
- `+Inf` 边界被丢弃，但其计数值保留
- 如果 `_count` 缺失，该指标必须被丢弃

#### 原生直方图（Native Histograms）

- 标准模式（-4 到 8）→ OTLP 指数直方图（Exponential Histogram）
- 自定义桶模式（-53）→ OTLP 直方图（Histogram）
- Float/gauge 变体被丢弃

#### Exemplar 转换

- Timestamp、`trace_id`、`span_id` 标签映射到 OTel exemplar 字段
- 其余标签成为过滤后的属性（filtered attributes）

#### 仪器作用域（Instrumentation Scope）

- 带有 `otel_scope_` 前缀的标签被提取为作用域名称、版本、schema URL 和属性
- 这些标签从指标标签中移除

#### 资源属性（Resource Attributes）

- `service.name` 和 `service.instance.id` 必须作为资源属性添加（而非指标属性）
- `target` info 指标填充额外的资源属性，然后从指标批次中丢弃

### 1.3 OTLP → Prometheus 转换

#### 命名规则

- 不推荐使用的字符替换为 `_`
- 连续下划线折叠为单个下划线
- 单位作为后缀附加（在类型后缀之前），除非已存在

#### 类型映射表

| OTLP 类型 | Prometheus 输出 |
|---|---|
| Gauge | Gauge（或通过 `prometheus.type` 提示输出 Unknown/Info/StateSet） |
| 累积单调 Sum | Counter（若缺少 `_total` 后缀则添加） |
| 累积非单调 Sum | 遵循 Gauge 规则 |
| 累积 Histogram | Histogram（或选择性启用 NHCB） |
| 指数 Histogram | Native Histogram（原生直方图） |
| Summary | Summary |

#### Sum 的处理

- Delta 单调 Sum 可以在导出前转换为累积（cumulative）

#### 直方图作为 NHCB（原生直方图兼容桶）

- 可选启用，仅支持 Remote Write 2.0+
- Schema 设置为 -53
- 桶计数通过 `PositiveSpans`/`PositiveDeltas` 写入稀疏布局

#### 指数直方图（Exponential Histogram）

- Scale > 8 时应降级以适配 [-4, 8] 范围
- 如果重新缩放失败，该数据点必须被丢弃

#### 资源属性

- 资源应成为 `target` info 指标
- 在 collector 导出器中：`service.namespace/service.name` 构成 `job` 标签，`service.instance.id` 构成 `instance` 标签

#### Exemplar 转换

- Trace ID 和 Span ID 成为 `trace_id`/`span_id` 标签
- 发生冲突时优先于过滤后的属性
- 时间戳是必须的

#### 指标属性

- 非字符串值按属性规范进行字符串化
- `_` 替换后发生键冲突时，值以 `;` 连接，并按原始键的字典序排序

---

## 2. OpenCensus 兼容性

> 详细规范: https://opentelemetry.io/docs/specs/otel/compatibility/opencensus/
>
> **状态：已弃用**（自 2026 年 6 月起；相关要求不早于 2027 年 6 月删除）

### 2.1 目的

OpenTelemetry 提供与 OpenCensus 的向后兼容性，以便简化已完成 OpenCensus 仪器化的代码库的迁移。现有的 shim 可能继续受到支持，但不再要求新的实现。

### 2.2 迁移为何导致破坏性变更

从 OpenCensus 迁移到 OpenTelemetry 会引入破坏性变更，原因如下：

- **语义约定差异**：例如 `grpc.io/server/server_latency` vs `rpc.server.call.duration`
- **数据模型差距**：OC 支持 `SumOfSquaredDeviations`，OTLP 不支持
- **API 功能差距**：OC 支持基于上下文的属性，OTel 不支持
- **导出器行为差异**：例如 Prometheus 后缀处理方式不同

迁移策略将大多数破坏性变更集中在 bridge 安装阶段，让团队可以控制初始破坏发生的时间。

### 2.3 迁移路径

#### 方案一：Agent/协议迁移

1. 部署带有 OC 和 OTLP 接收器的 OTel collector
2. 将工作负载切换为通过 OC 接收器发送数据（破坏性变更）
3. 移除 OC Agent
4. 逐步将各应用迁移至 OTel + OTLP 导出器

#### 方案二：通过 Bridge 进行应用迁移

1. 安装 OTel SDK 及等效的导出器、资源探测器和 W3C TraceContext 传播器
2. 安装 metrics 和 trace bridge（破坏性变更）
3. 逐包迁移仪器化代码
4. 迁移完成后移除 bridge

#### 方案三：库迁移选项

- **原地迁移**：宣布过渡，使用 OC bridge 进行测试，然后在通知期后逐行迁移
- **通过配置迁移**：为 OTel 和 OC 仪器化添加切换开关，经过一段时间后默认切换至 OTel，然后移除 OC 选项

### 2.4 Trace Bridge（追踪桥接层）

Trace Bridge 使用 OTel Trace API 作为 shim 来实现 OpenCensus Trace API。核心规则：

- **不能依赖** OpenTelemetry SDK 的特定实现细节
- **不能公开暴露** 任何上游 OpenTelemetry API
- 必须作为可选依赖
- 所有 OC span 必须通过 OTel `Tracer` 流转
- Span 方法委托给底层的 OTel `Span`

**已知不兼容性：**
1. OC 允许在初始化后灵活分配父 span；OTel 要求在创建时指定
2. 在 span 创建后添加的 Link 会被丢弃（OTel 不支持）
3. OTel sampler 附加到 TraceProvider；OC 允许每个 span 有独立的 sampler
4. OC 支持超出 `sampled` 的 "debug" 和 "defer" 标志——bridge 将其映射到最接近的 OTel 等效值

### 2.5 二进制上下文传播（Binary Context Propagation）

`BinaryPropagator` shim 将 OC 的二进制追踪上下文格式映射到 OTel `SpanContext`。

- 在可能的情况下，必须作为 `TextMapPropagator` 实现；否则作为独立库
- gRPC 仪器化默认不应启用它，但必须提供配置选项

### 2.6 Metrics / Stats Bridge（指标/统计桥接层）

`OpenCensus-Metrics-Shim` 实现了 OTel 的 `MetricProducer` 接口。在 `Produce()` 调用时，从 OC 全局状态收集数据，转换为 OTel 格式并返回。

**要求包括：**
- 可选依赖，OC 和 OTel 之间无硬性运行时耦合
- 支持 Gauge、Counter、累积直方图（Cumulative Histogram）、Summary
- 不要求支持 GaugeHistogram
- 在语言工具允许的情况下，必须支持 exemplar span context

Shim 会丢弃 OC 附加的资源，并替换为初始化时提供的 OTel 资源（或默认资源）。它添加一个仪器作用域（instrumentation scope）名称/版本以标识自身为 shim。

**已知不兼容性：**
- GaugeHistogram 指标被丢弃
- 不支持基于上下文的属性（标签/tags）
- `SumOfSquaredDeviation` 被丢弃

---

## 3. OpenTracing 兼容性

> 详细规范: https://opentelemetry.io/docs/specs/otel/compatibility/opentracing/
>
> **状态：已弃用**（自 2026 年 3 月起；移除时间不早于 2027 年 3 月）

### 3.1 目的

OpenTracing shim 通过在 OpenTelemetry API 之上实现 OpenTracing API，提供 OpenTracing 和 OpenTelemetry 之间的向后兼容性。

- **不能依赖**任何 SDK 的特定实现细节
- **不能公开暴露**上游 OTel API

### 3.2 创建 Tracer Shim

接受以下参数：
- 一个 OTel `TracerProvider`（用于获取名为 `opentracing-shim` 的 tracer）
- 可选的 TextMap/HTTPHeaders 格式传播器（`Propagator`）
- 如果未指定，则回退到全局传播器

### 3.3 核心操作

- **Start Span（启动 Span）**：接受操作名称、可选引用、标签和时间戳。第一个 `Child Of` 引用成为父节点；所有引用作为带有 `opentracing.ref_type` 属性的 `Link` 添加
- **Inject/Extract**：使用已注册或全局的 `TextMapPropagator`。Extract 仅在上下文有效、已采样或具有非空 baggage 时返回 `SpanContext` shim
- **Close**：可选；若底层 `TracerProvider` 支持则关闭它

### 3.4 对象层次结构

```
Span Shim
+- OpenTelemetry Span（只读）
+- SpanContext Shim
      +- OpenTelemetry SpanContext（只读）
      +- OpenTelemetry Baggage（只读）
```

### 3.5 Span Shim 操作

- **Set Tag**：映射到 `Set Attribute`
  - `error` 标签映射到 `StatusCode`：`true` → Error，`false` → Ok
- **Log**：映射到 `Add Events`
  - 若存在 `event=error`，映射到异常约定：
    - `error.kind` → `exception.type`
    - `message` → `exception.message`
    - `stack` → `exception.stacktrace`
- **Baggage**：每个 `SpanContext` Shim 不可变——更新操作创建带有更新 baggage 的新 `SpanContext` Shim 实例

### 3.6 ScopeManager Shim

通过 OTel Context Propagation 实现。

- 激活 null span 时创建一个包装无效上下文的 `NonRecordableSpan`
- 当 span context 无效且 baggage 为空时，active span getter 返回 null

### 3.7 已知限制

- 在同一代码库中混合使用 OpenTracing Shim 和 OTel API 可能导致 baggage 传播失败，因为 OTel 不知道 Shim 的 baggage 关联
- 对于具有隐式 OTel 传播但没有 OpenTracing `ScopeManager` 的语言，必须在 shim 操作中使用**仅显式传播**，以避免不正确的父 span 分配

---

## 4. 非 OTLP 日志格式中的 Trace Context

> 详细规范: https://opentelemetry.io/docs/specs/otel/compatibility/logging_trace_context/
>
> **状态：稳定（Stable）**

本规范定义了如何将追踪上下文嵌入到传统/非 OTLP 日志格式中，使用三个标准字段名称。

### 4.1 标准字段

| 字段名 | 格式 | 说明 |
|---|---|---|
| `trace_id` | 十六进制编码、小写 TraceId | 追踪标识符 |
| `span_id` | 十六进制编码、小写 SpanId | Span 标识符 |
| `trace_flags` | W3C traceflags 格式 | 追踪标志 |

**注意：** 三个字段均为可选。

### 4.2 各格式的具体指引

#### Syslog RFC5424

通过 SD-ID `"OpenTelemetry"` 嵌入：

```
[opentelemetry trace_id="102981abcd2901" span_id="abcdef1010" trace_flags="01"]
```

#### 纯文本格式

遵循该格式的约定（例如 LTSV 使用 `field:value`）：

```
trace_id:102981abcd2901<TAB>span_id:abcdef1010
```

#### JSON 格式

字段放置在 JSON 对象的顶层：

```json
{
  "trace_id": "102981abcd2901",
  "span_id": "abcdef1010"
}
```

#### 其他结构化格式

将字段放置为顶层结构化属性，与该格式的约定保持一致。

**核心原则：** 字段放置应与目标格式的惯用结构匹配，同时在所有格式中保持字段名称一致。

---

## 总结

| 规范 | 状态 | 核心功能 |
|---|---|---|
| Prometheus 和 OpenMetrics 兼容性 | 稳定 | OTLP ↔ Prometheus 双向转换规则 |
| OpenCensus 兼容性 | **已弃用**（2026-06） | OC → OTel 迁移的 bridge 和 shim 层 |
| OpenTracing 兼容性 | **已弃用**（2026-03） | OT API 到 OTel API 的 shim 层 |
| 非 OTLP 日志格式 Trace Context | 稳定 | 在传统日志格式中嵌入追踪上下文 |

OpenTelemetry 通过这些兼容性规范，确保了与现有可观测性生态系统的互操作性，同时为用户提供了清晰的迁移路径向现代 OTLP 标准过渡。