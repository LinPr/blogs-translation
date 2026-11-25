# 采样（Sampling）

> 原文: https://opentelemetry.io/docs/concepts/sampling/

采样是降低可观测性成本同时保持代表性的最有效方式之一。所谓**代表性**，是指一个较小的数据集能够准确反映整体数据的统计特性，且这种代表性可以通过数学方法加以验证。

对于高流量系统，1% 的采样率往往能非常准确地代表其余 99% 的数据。

---

## 基本概念

在理解采样之前，需要明确以下两个核心术语：

- **已采样（Sampled）**：一条 trace 或 span 被处理并导出。因为它被采样器选中作为总体的代表，所以被称为"已采样"。
- **未采样（Not Sampled）**：一条 trace 或 span 未被处理或导出。因为它未被采样器选中，所以被称为"未采样"。

> 注意：这两个术语有时会被混淆。有些人说"采样掉（sampling out）数据"或将未导出的数据称为"已采样"，这些说法是错误的。

---

## 为什么需要采样？

采样是降低可观测性成本而不损失可见性的最有效方式之一。虽然也可以通过过滤或聚合数据来降低成本，但这些方法并不符合**代表性**原则——而代表性在对应用或系统行为进行深入分析时至关重要。

此外，数据量越大，实现代表性样本所需的数据比例越小。对于高流量系统，1% 甚至更低的采样率即可非常准确地代表其余 99% 的数据。

### 何时考虑使用采样

在以下情况下，应当考虑引入采样：

- 每秒产生 1000 条以上的 trace
- 流量大多正常且变化不大
- 可以根据错误、延迟或特定业务条件定义采样规则
- 不同服务之间的流量差异显著
- 可以将丢弃的数据路由到低成本存储

### 何时不需要采样

在以下情况下，不建议使用采样：

- 产生的数据量很少
- 只使用聚合型可观测性数据
- 受法规约束，禁止丢弃数据

### 三类成本权衡

在引入采样之前，需要权衡三类成本：

| 成本类型 | 说明 |
|---|---|
| **计算成本** | 运行采样基础设施所需的计算资源 |
| **工程维护成本** | 随系统演进持续维护采样规则所需的人力投入 |
| **机会成本** | 采样策略不当导致遗漏关键数据的代价 |

---

## 头部采样（Head Sampling）

头部采样在尽可能早的阶段做出采样决策——通常在整条 trace 尚未完整呈现之前。

最常见的头部采样形式是**一致性概率采样（Consistent Probability Sampling）**，也称为**确定性采样（Deterministic Sampling）**。它基于 trace ID 和目标百分比，确保以稳定的速率捕获完整的 trace。

### 头部采样的优点

- 实现简单
- 运行高效，性能开销低
- 可在流水线的任意阶段进行配置
- 无需额外的状态存储

### 头部采样的缺点

- **无法基于完整 trace 的数据做决策**：由于决策时 trace 尚未完成，无法保证所有包含错误的 trace 都被捕获
- 无法感知 trace 中后续发生的事件（如错误、高延迟等）

---

## 尾部采样（Tail Sampling）

尾部采样将决策推迟到 trace 中的大多数或所有 span 都已可用之后，从而可以基于完整 trace 的实际特征做出更精细的采样决策。

常见的尾部采样策略包括：

- 始终保留包含错误的 trace
- 按整体延迟过滤 trace
- 对高流量与低流量服务应用不同的采样率
- 基于特定 span 属性值进行采样

### 尾部采样的优点

- 可以实现更复杂、更智能的采样逻辑
- 能够保证所有错误 trace 或高延迟 trace 被完整捕获

### 尾部采样的缺点

1. **实现复杂**：随着系统发展，采样规则也需要持续演进
2. **运维难度大**：需要有状态的、资源密集型组件，可能需要在高负载下制定降级策略
3. **供应商绑定风险**：最优方案通常与特定可观测性后端绑定

### 头部采样与尾部采样的组合使用

两种策略可以组合使用：先用头部采样削减极高流量，再在导出前用尾部采样应用更精细的规则。

---

## 一致性概率采样规范

### 核心原理

一致性概率采样通过两个共享值实现跨分布式 trace 的一致性采样决策：

**R（随机值，Randomness Value）** — 56 位随机值，来源于以下两者之一：
- TraceState 中的 `rv` 子键
- TraceID 尾部的 7 个字节

**T（拒绝阈值，Rejection Threshold）** — 由采样概率推导而来：

```
T = (1 - sampling_probability) * 2^56
```

决策规则：

```
if R >= T → 保留该 span
if R < T  → 丢弃该 span
```

### 关键概念

| 概念 | 说明 |
|---|---|
| **采样概率（Sampling Probability）** | 有效范围为 `2^-56` 到 `1`，零值/"从不采样"不是有效的概率采样状态 |
| **调整计数（Adjusted Count）** | 等于 `1 / probability`，表示一个被采样 span 所代表的总体估算数量，用于 span 到 metrics 的推导 |
| **一致性决策** | 若某 span 在概率 `p1` 下被保留，则对同一 trace 在任意 `p2 >= p1` 的概率下也会被保留 |

### 两个采样维度

1. **父子维度（Parent/Child）**：在 span 创建时同步做出决策（根节点、基于父节点或独立概率）
2. **下游维度（Downstream）**：span 完成后在流水线层做出决策（均衡采样器或比例采样器）

> 下游采样器只能**提高**阈值（降低概率），不能降低阈值，否则会引入统计误差。

### 下游采样器类型

- **均衡采样器（Equalizing Sampler）**：将所有 span 归一化到目标阈值 `T_d`，但无法降低已高于目标的阈值
- **比例采样器（Proportional Sampler）**：将入站概率乘以固定系数：
  ```
  T_o = ProbabilityToThreshold(p * ThresholdToProbability(T_s))
  ```

### 阈值编码

阈值采用十六进制编码，末尾的零被去掉。

示例：1% 的采样概率对应阈值 `fd70a4`，在 TraceState 中表示为：

```
ot=th:fd70a4
```

SDK 默认推荐使用 4 位精度。

### 迁移说明

旧版 `TraceIdRatioBased` 采样器的行为未经明确规范。在迁移过渡期间，系统应对根 span 使用基于父节点的采样，直到所有 SDK 都支持 W3C Trace Context Level 2 随机标志为止。

---

## OpenTelemetry Collector 中的采样支持

OTel Collector 提供两个相关的处理器：

| 处理器 | 说明 |
|---|---|
| **Probabilistic Sampling Processor** | 基于概率的头部采样处理器 |
| **Tail Sampling Processor** | 尾部采样处理器，支持多种策略组合 |

两者均位于 `opentelemetry-collector-contrib` 仓库中。

### 各语言 SDK 的采样支持

| 语言 | 支持状态 |
|---|---|
| .NET | 支持 |
| Go | 支持 |
| JavaScript | 支持 |
| Ruby | 支持 |
| Erlang/Elixir | 支持 |

此外，许多可观测性厂商也提供了针对自身后端优化的集成采样解决方案。

---

## Tail Sampling Processor 详细配置

### 核心配置参数

```yaml
processors:
  tail_sampling:
    decision_wait: 10s          # 做出采样决策前缓冲 span 的时长
    num_traces: 50000           # 同时在内存中保持的最大 trace 数量
    expected_new_traces_per_sec: 1000  # 容量提示，用于优化内存分配
    policies:
      - ...
```

**内存估算公式：**

```
所需内存 ≈ 平均 trace 大小 × 每秒新 trace 数 × decision_wait + 20~30% 缓冲
```

**`decision_wait` 推荐值（按架构类型）：**

| 架构类型 | 推荐值 |
|---|---|
| 单体应用 | 5–10s |
| 微服务（跳数 < 5） | 10–20s |
| 复杂分布式系统 | 20–30s |
| 跨区域部署 | 30–60s |

---

### 策略类型（Policy Types）

#### 1. status_code — 按状态码采样

根据 trace 的最终状态保留 trace，最常见的用法是保留所有错误 trace。

```yaml
- name: error-traces
  type: status_code
  status_code:
    status_codes:
      - ERROR
```

#### 2. latency — 按延迟采样

按 trace 持续时间过滤，支持下限（`threshold_ms`）和上限（`upper_threshold_ms`）。

```yaml
# 保留慢请求
- name: slow-traces
  type: latency
  latency:
    threshold_ms: 1000

# 保留异常快的请求（可能是异常）
- name: suspiciously-fast
  type: latency
  latency:
    upper_threshold_ms: 10
```

#### 3. probabilistic — 概率采样

基于随机百分比采样，常用作兜底的基线采样策略。

```yaml
- name: baseline
  type: probabilistic
  probabilistic:
    sampling_percentage: 10
```

#### 4. string_attribute — 按字符串属性采样

匹配 span 属性的字符串值，支持正则表达式和反向匹配。

```yaml
- name: critical-endpoints
  type: string_attribute
  string_attribute:
    key: http.route
    values:
      - /api/v1/checkout
      - /api/v1/payment
    enabled_regex_matching: true
    invert_match: false
```

#### 5. numeric_attribute — 按数值属性采样

基于数值属性范围过滤，使用 `min_value` 和/或 `max_value`。

```yaml
- name: high-value-transactions
  type: numeric_attribute
  numeric_attribute:
    key: transaction.amount
    min_value: 10000
```

#### 6. rate_limiting — 限速采样

限制被采样 span 的吞吐量上限。

```yaml
- name: rate-cap
  type: rate_limiting
  rate_limiting:
    spans_per_second: 500
```

#### 7. span_count — 按 span 数量采样

基于 trace 包含的 span 数量采样，适用于捕获复杂 trace 或异常短小 trace。

```yaml
# 保留复杂 trace
- name: complex-traces
  type: span_count
  span_count:
    min_spans: 50

# 保留短 trace（可能存在异常）
- name: short-traces
  type: span_count
  span_count:
    max_spans: 3
```

#### 8. and — 组合 AND 策略

所有子策略都必须匹配，相当于多个条件的逻辑 AND。

```yaml
- name: slow-production-traces
  type: and
  and:
    and_sub_policy:
      - name: is-slow
        type: latency
        latency:
          threshold_ms: 500
      - name: is-production
        type: string_attribute
        string_attribute:
          key: deployment.environment
          values:
            - production
```

#### 9. always_sample — 无条件保留

无条件保留所有 trace，通常用作兜底策略或调试流量。

```yaml
- name: baseline-sampling
  type: always_sample
```

### 策略快速参考表

| 类型 | 关键参数 | 使用场景 |
|---|---|---|
| `status_code` | `status_codes` | 保留错误 trace |
| `latency` | `threshold_ms` | 保留慢请求 |
| `string_attribute` | `key`, `values` | 属性值匹配 |
| `numeric_attribute` | `min_value`, `max_value` | 数值范围过滤 |
| `probabilistic` | `sampling_percentage` | 随机基线采样 |
| `rate_limiting` | `spans_per_second` | 吞吐量上限 |
| `span_count` | `min_spans`, `max_spans` | trace 复杂度 |
| `and` | `and_sub_policy` | 多条件组合 |
| `always_sample` | — | 保留全部 |

### 策略评估行为

默认情况下，**策略顺序不决定优先级，也没有"先匹配即获胜"的行为**。每个策略都会投票，处理器综合所有结果做出最终的保留/丢弃决定。

需要显式优先级时，可使用 `drop`、`not`、`composite` 或 `sample_on_first_match` 策略。

### 负载均衡要求

同一条 trace 的所有 span **必须到达同一个 Collector 实例**。使用负载均衡导出器并设置 `routing_key: "traceID"` 来强制保证这一点：

```yaml
exporters:
  load_balancing:
    protocol:
      otlp:
        timeout: 1s
    resolver:
      dns:
        hostname: collector-backend
        port: 4317
    routing_key: "traceID"
```

### 关键监控指标

| 指标名称 | 用途 |
|---|---|
| `otelcol_processor_tail_sampling_count_traces_sampled` | 每个策略的决策次数 |
| `otelcol_processor_tail_sampling_new_trace_id_received` | 入站 trace 速率 |
| `otelcol_processor_tail_sampling_sampling_decision_timer_latency` | 决策处理耗时 |
| `otelcol_processor_tail_sampling_sampling_trace_removal_age` | trace 在内存中的驻留时间 |

---

## 实战示例：基于服务重要性的尾部采样

以下示例展示如何使用 `service.criticality` 资源属性驱动智能采样决策。

### 服务分级与采样率

| 级别 | 采样率 | 适用服务 |
|---|---|---|
| `critical`（关键） | 100% | payment、checkout、frontend、frontend-proxy |
| `high`（高） | 50% | cart、product-catalog、currency、shipping |
| `medium`（中） | 10% | recommendation、ad、email |
| `low`（低） | 1% | accounting、fraud-detection、load-generator 等 |

### Collector 配置（`otelcol-config-extras.yml`）

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    num_traces: 100000
    expected_new_traces_per_sec: 1000
    policies:
      # 策略1：始终采样关键服务
      - name: critical-services
        type: string_attribute
        string_attribute:
          key: service.criticality
          values:
            - critical

      # 策略2：高重要性服务 50% 采样
      - name: high-services
        type: and
        and:
          and_sub_policy:
            - name: is-high
              type: string_attribute
              string_attribute:
                key: service.criticality
                values:
                  - high
            - name: probabilistic-50
              type: probabilistic
              probabilistic:
                sampling_percentage: 50

      # 策略3：中重要性服务 10% 采样
      - name: medium-services
        type: and
        and:
          and_sub_policy:
            - name: is-medium
              type: string_attribute
              string_attribute:
                key: service.criticality
                values:
                  - medium
            - name: probabilistic-10
              type: probabilistic
              probabilistic:
                sampling_percentage: 10

      # 策略4：低重要性服务 1% 采样
      - name: low-services
        type: and
        and:
          and_sub_policy:
            - name: is-low
              type: string_attribute
              string_attribute:
                key: service.criticality
                values:
                  - low
            - name: probabilistic-1
              type: probabilistic
              probabilistic:
                sampling_percentage: 1

      # 策略5：始终捕获错误 trace
      - name: error-traces
        type: status_code
        status_code:
          status_codes:
            - ERROR

      # 策略6：始终捕获关键或高重要性服务中的慢 trace（>5s）
      - name: slow-critical-high
        type: and
        and:
          and_sub_policy:
            - name: is-critical-or-high
              type: string_attribute
              string_attribute:
                key: service.criticality
                values:
                  - critical
                  - high
            - name: slow-latency
              type: latency
              latency:
                threshold_ms: 5000

receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

exporters:
  otlp:
    endpoint: jaeger:4317
    tls:
      insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [resourcedetection, memory_limiter, tail_sampling]
      exporters: [otlp]
```

> **核心逻辑**："只要任意一个策略匹配，该 trace 就会被采样。"错误和关键路径上的慢 trace 无论服务级别如何都会被完整捕获，而低优先级服务则逐步削减数据量。

---

## .NET SDK 中的采样配置

### 配置采样器

通过 `SetSampler` 方法在 `TracerProvider` 上配置采样器：

```csharp
var tracerProvider = Sdk.CreateTracerProviderBuilder()
    .SetSampler(new TraceIdRatioBasedSampler(0.25))
    .Build();
```

### 内置采样器

| 采样器 | 说明 |
|---|---|
| `AlwaysOnSampler` | 记录每一条 trace，适用于开发/调试环境 |
| `AlwaysOffSampler` | 不记录任何 trace，在不移除插桩代码的情况下禁用追踪 |
| `TraceIdRatioBasedSampler(p)` | 以概率 `p` 进行采样（如 `0.1` = 10%） |
| `ParentBasedSampler` | 继承父 span 的采样决策；无父节点时回退到根采样器 |

### 默认行为

默认使用基于父节点、包裹 AlwaysOn 根采样器的采样器：新的根 trace 被采样，子 span 跟随父节点的决策。

### 环境变量配置

适用于容器化部署场景：

| 环境变量 | 用途 |
|---|---|
| `OTEL_TRACES_SAMPLER` | 采样器名称（`always_on`、`traceidratio`、`parentbased_traceidratio` 等） |
| `OTEL_TRACES_SAMPLER_ARG` | 采样器参数（如比率值 `0.25`） |

### 生产环境建议

- 本地开发可使用 `AlwaysOnSampler`
- 生产环境推荐使用**基于父节点的采样器 + 比率型根采样器**（`ParentBasedSampler` + `TraceIdRatioBasedSampler`）
- 如需仅保留慢请求或错误 trace，应在 OpenTelemetry Collector 中使用尾部采样

---

## .NET 中的轻量级尾部采样（无需额外组件）

如果不想部署额外的采样基础设施，可以在 .NET SDK 层面实现一种混合采样模式：以概率方式采样大多数 trace，同时确保所有失败 span 都被捕获。

### 工作原理

1. 当基于父节点的采样器本应丢弃某个 Activity 时，改为返回 `RecordOnly` 决策，使该 Activity 对处理器可见
2. 在自定义 `ActivityProcessor` 的 `OnEnd` 回调中，若发现该 Activity 标记为错误，则将其提升为已采样状态，从而触发导出

### 核心组件

**自定义采样器 `ParentBasedElseAlwaysRecordSampler`：**

```csharp
public class ParentBasedElseAlwaysRecordSampler : Sampler
{
    private readonly Sampler _rootSampler;

    public ParentBasedElseAlwaysRecordSampler(Sampler rootSampler)
    {
        _rootSampler = rootSampler;
    }

    public override SamplingResult ShouldSample(in SamplingParameters samplingParameters)
    {
        var parentContext = samplingParameters.ParentContext;
        if (parentContext.TraceFlags.HasFlag(ActivityTraceFlags.Recorded))
        {
            return new SamplingResult(SamplingDecision.RecordAndSample);
        }
        if (parentContext.IsValid && !parentContext.TraceFlags.HasFlag(ActivityTraceFlags.Recorded))
        {
            return new SamplingResult(SamplingDecision.RecordOnly);
        }
        return _rootSampler.ShouldSample(samplingParameters);
    }
}
```

**尾部采样处理器 `TailSamplingProcessor`：**

```csharp
public class TailSamplingProcessor : BaseProcessor<Activity>
{
    private readonly string _statusTagKey;

    public TailSamplingProcessor(string statusTagKey = "otel.status_code")
    {
        _statusTagKey = statusTagKey;
    }

    public override void OnEnd(Activity activity)
    {
        if (activity.Status == ActivityStatusCode.Error ||
            activity.GetTagItem(_statusTagKey)?.ToString() == "ERROR")
        {
            activity.ActivityTraceFlags |= ActivityTraceFlags.Recorded;
        }
    }
}
```

### 注册方式

```csharp
var tracerProvider = Sdk.CreateTracerProviderBuilder()
    .SetSampler(new ParentBasedElseAlwaysRecordSampler(
        new TraceIdRatioBasedSampler(0.1)))  // 10% 基线采样率
    .AddProcessor(new TailSamplingProcessor())
    .AddOtlpExporter()
    .Build();
```

### 注意事项

- **额外性能开销**：决策发生在 Activity 结束时而非创建时，每条 Activity 都会消耗内存和 CPU
- **不完整 trace**：只有失败的 Activity 会被提升为已采样，同一 trace 中成功的兄弟节点可能缺失
- 单次提升决策会同时影响所有已配置的导出器

---

## 采样策略选择指南

| 场景 | 推荐策略 |
|---|---|
| 数据量极低（< 100 traces/s） | 不采样，全量收集 |
| 数据量中等，主要关注错误 | 头部采样（基线） + Collector 尾部采样（错误保留） |
| 高流量，健康流量为主 | 头部采样（1-10%） |
| 需要保证错误/慢请求被捕获 | 尾部采样（配合 error + latency 策略） |
| 多服务，重要性差异大 | 尾部采样 + 按服务分级策略 |
| 受法规约束，不能丢弃数据 | 不采样 |

---

## 总结

采样是可观测性成本控制的核心手段。OpenTelemetry 提供了从 SDK 层面到 Collector 层面的完整采样支持：

- **头部采样**：简单高效，在 trace 起始阶段决策，适合已知特征的流量削减
- **尾部采样**：精准灵活，在 trace 完成后决策，适合需要保障关键 trace 完整性的场景
- **组合策略**：先用头部采样削减极端流量，再用尾部采样应用精细规则，是高流量生产系统的最佳实践

在实施采样时，务必权衡三类成本（计算、工程维护、机会成本），并根据业务需求制定合理的采样规则，避免因采样策略不当而遗漏关键的诊断数据。
