# Tracing SDK 规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/sdk/

---

## 目录

1. [TracerProvider](#tracerprovider)
2. [Tracer 与 TracerConfig](#tracer-与-tracerconfig)
3. [Span 接口](#span-接口)
4. [采样（Sampling）](#采样sampling)
5. [采样器接口（Sampler Interface）](#采样器接口sampler-interface)
6. [内置采样器](#内置采样器)
7. [CompositeSampler 与 ComposableSampler](#compositesampler-与-composablesampler)
8. [W3C Trace Context Level 2 采样要求](#w3c-trace-context-level-2-采样要求)
9. [Span 限制（Span Limits）](#span-限制span-limits)
10. [ID 生成器（ID Generators）](#id-生成器id-generators)
11. [Span 处理器（Span Processor）](#span-处理器span-processor)
12. [Span 导出器（Span Exporter）](#span-导出器span-exporter)
13. [并发要求（Concurrency Requirements）](#并发要求concurrency-requirements)
14. [自我可观测性（Self-Observability）](#自我可观测性self-observability)

---

## TracerProvider

### 创建与配置

- `Tracer` MUST 只能通过 `TracerProvider` 创建，`TracerProvider` 在每个创建的 `Tracer` 上存储一个 `InstrumentationScope`。
- 以下配置项 MUST 由 `TracerProvider` 拥有：
  - `SpanProcessors`（Span 处理器列表）
  - `IdGenerator`（ID 生成器）
  - `SpanLimits`（Span 限制）
  - `Sampler`（采样器）
  - `TracerConfigurator`（Tracer 配置器）
- 配置更新 MUST 以追溯方式应用到所有已经发行的 `Tracer` 实例上。
- `Shutdown` MUST 恰好被调用一次；调用之后，新的 `Tracer` 请求 SHOULD 返回一个无操作（no-op）的 `Tracer`。
- `ForceFlush` MUST 在所有已注册的 `SpanProcessors` 上调用 `ForceFlush`。

### TracerConfigurator（开发中）

`TracerConfigurator` 是一个函数，接受一个 `InstrumentationScope` 并返回一个 `TracerConfig`（或默认信号）。

**调用时机：**
- 在 `Tracer` 创建时调用。
- 在配置器更新时调用。

**要求：**
- MUST 快速返回，不得阻塞。

---

## Tracer 与 TracerConfig

### TracerConfig（开发中）

`TracerConfig` 包含以下字段：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `enabled` | boolean | `true` | 若为 `false`，则 `Tracer` 表现为无操作（no-op） |

### Enabled 方法

`Enabled` 返回 `false` 的条件：
- 没有注册任何 `SpanProcessors`，**或**
- `TracerConfig.enabled` 为 `false`。

---

## Span 接口

### Readable Span（可读 Span）

提供对所有 Span 数据的读取访问，包括：
- `InstrumentationScope`
- `Resource`
- 结束状态（end-state）
- 丢弃计数元数据（dropped-count metadata）

### Read/Write Span（可读写 Span）

提供完整的 API 访问权限以及读取访问权限。原始 `Span` 实例 MUST 可获取。

---

## 采样（Sampling）

### 两个关键属性

采样由两个关键属性控制：

| 属性 | 作用 |
|------|------|
| `IsRecording`（`Span` 上） | 控制 `SpanProcessor` 的数据投递 |
| `Sampled` flag（`TraceFlags` 中） | 控制 `SpanExporter` 的数据投递 |

**重要约束：** SDK MUST NOT 允许 `SampledFlag == true` 且 `IsRecording == false` 同时存在。

### IsRecording 与 Sampled 组合效果

| IsRecording | Sampled | Processor 接收？ | Exporter 接收？ |
|-------------|---------|-----------------|----------------|
| true | true | 是 | 是 |
| true | false | 是 | 否 |
| false | true | 不允许 | 不允许 |
| false | false | 否 | 否 |

### SDK Span 创建顺序

1. 解析或生成 `TraceId`
2. 调用 `Sampler.ShouldSample()`
3. 生成 `SpanId`（与采样决策无关，独立生成）
4. 按照 `ShouldSample` 的结果创建 Span

---

## 采样器接口（Sampler Interface）

### ShouldSample 输入参数

| 参数 | 说明 |
|------|------|
| parent `Context` | 父上下文 |
| `TraceId` | Trace 标识 |
| span name | Span 名称 |
| `SpanKind` | Span 类型 |
| initial attributes | 初始属性 |
| links | 链接列表 |

### SamplingResult 输出

| 字段 | 说明 |
|------|------|
| Decision | `DROP`、`RECORD_ONLY` 或 `RECORD_AND_SAMPLE` 之一 |
| Additional span attributes | 附加 Span 属性（不可变） |
| `Tracestate` | 采样器 SHOULD 在未修改时透传父 tracestate |

### GetDescription 方法

- 返回一个人类可读的名称/配置字符串。
- 调用方 SHOULD NOT 缓存该返回值。

---

## 内置采样器

### 概览

| 采样器 | 行为 |
|--------|------|
| `AlwaysOn` | 始终返回 `RECORD_AND_SAMPLE`；描述为 `"AlwaysOnSampler"` |
| `AlwaysOff` | 始终返回 `DROP`；描述为 `"AlwaysOffSampler"` |
| `TraceIdRatioBased` | 基于 `TraceId` 的确定性哈希；忽略父 `SampledFlag`；已被 `ProbabilitySampler` 取代（已废弃） |
| `ProbabilitySampler`（开发中） | 使用 W3C 56 位随机性；决策：`R >= T`；采样为正时在 TraceState 中设置 `th:T` |
| `ParentBased` | 装饰器模式；根据父 Span 存在性/远程性/采样状态委托给子采样器 |
| `JaegerRemoteSampler` | 轮询远程端点获取采样配置；支持按端点规则 |
| `AlwaysRecord` | 装饰器，将 `DROP` 转换为 `RECORD_ONLY`，确保所有 Span 到达 `SpanProcessor` |
| `CompositeSampler`（开发中） | 通过 `GetSamplingIntent` 委托给 `ComposableSampler` |

### TraceIdRatioBased 要求

- 算法必须是确定性的。
- 采样率为 *p* 的采样器 MUST 同样采样所有采样率为 *q < p* 的采样器会采样的内容。
- SDK 实现者 SHALL NOT 在 2027 年 1 月 1 日之前删除或修改此采样器。

### ParentBased 默认委托规则

| 父 Span 存在 | isRemote | isSampled | 委托采样器 |
|-------------|----------|-----------|-----------|
| 不存在 | — | — | `root()`（根采样器） |
| 存在 | true | true | `remoteParentSampled()`（默认：AlwaysOn） |
| 存在 | true | false | `remoteParentNotSampled()`（默认：AlwaysOff） |
| 存在 | false | true | `localParentSampled()`（默认：AlwaysOn） |
| 存在 | false | false | `localParentNotSampled()`（默认：AlwaysOff） |

---

## CompositeSampler 与 ComposableSampler（开发中）

### GetSamplingIntent 返回值

`GetSamplingIntent` 返回一个 `SamplingIntent`，包含以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `threshold` | 可空 | 为 null 表示 DROP |
| `adjusted_count_reliable` | boolean | 调整计数是否可靠 |
| `attributes_provider` | 可选 | 属性提供器 |
| `trace_state_provider` | 可选 | TraceState 提供器 |

**约束：** ComposableSamplers MUST NOT 修改 `ot` TraceState 子键或显式随机性值。

### 内置 ComposableSampler 实现

| 实现 | threshold | adjusted_count_reliable | 说明 |
|------|-----------|------------------------|------|
| `ComposableAlwaysOn` | 0 | true | 始终采样 |
| `ComposableAlwaysOff` | 无 threshold | false | 始终丢弃 |
| `ComposableProbability(ratio)` | 由比率计算 | true | ratio = 0 时 SHOULD 使用 `ComposableAlwaysOff` |
| `ComposableParentThreshold(root)` | 继承父 threshold | — | 无父时回退到 `root` 采样器 |
| `ComposableRuleBased(rules)` | 按规则计算 | — | 按顺序评估 predicate/sampler 对；无匹配 = 不采样 |
| `ComposableAnnotating(attributes, delegate)` | 由委托决定 | — | 为采样 Span 添加属性 |

---

## W3C Trace Context Level 2 采样要求

- 根 Span SHOULD 生成满足 W3C Level 2 随机性要求的 TraceID（最低有效 7 字节中包含 56 个随机位）。
- 根 Span SHOULD 在生成符合规范的 TraceID 时，在 trace flags 中设置 `Random` 标志。
- SDK 和 Sampler MUST NOT 覆盖 OpenTelemetry TraceState 中已存在的 `rv` 子键。
- 当 TraceID 非随机且不存在 `rv` 时，根采样器 MAY 插入 `rv` 显式随机性值。
- 采样器 SHOULD 假设 TraceID 是随机的，除非存在显式 `rv` 值。

---

## Span 限制（Span Limits）

### 默认限制值

| 限制项 | 默认值 |
|--------|--------|
| `EventCountLimit` | 128 |
| `LinkCountLimit` | 128 |
| `AttributePerEventCountLimit` | 128 |
| `AttributePerLinkCountLimit` | 128 |

### 附加属性限制

属性限制遵循[公共属性规则](../common/README.md)。

### 要求

- 当数据被丢弃时，MUST 在每个 Span 上最多打印一次日志消息。
- 配置 MUST 可通过 `TracerProvider` 修改；配置类 SHOULD 命名为 `SpanLimits`。

---

## ID 生成器（ID Generators）

### 默认行为

- SDK MUST 默认随机生成 `TraceId` 和 `SpanId`。

### 自定义 IdGenerator

- 必须支持自定义 `IdGenerator` 实现。
- 自定义实现需提供以下方法：
  - `generateSpanIdBytes()`
  - `generateTraceIdBytes()`

### 约束

- 特定厂商的生成器（例如 AWS X-Ray）MUST NOT 作为 OpenTelemetry Core 包的一部分。
- 自定义生成器 SHOULD 以静态属性（例如通过标记接口）来表明是否符合 W3C Level 2 random-flag 资格。

---

## Span 处理器（Span Processor）

### 调用条件

仅在 `IsRecording == true` 时调用。处理器按注册顺序依次调用。

### 接口方法

| 方法 | 规范级别 | 说明 |
|------|----------|------|
| `OnStart(span, parentContext)` | MUST 实现 | 同步调用；MUST NOT 阻塞或抛出异常；span 为可读写 |
| `OnEnding(span)`（开发中） | SHOULD 实现 | 在 `Span.End()` 期间调用；结束时间戳已设置；span 仍可修改；所有 `OnEnding` 回调在任何 `OnEnd` 之前运行 |
| `OnEnd(span)` | MUST 实现 | 结束后调用；span 仅可读（不允许修改） |
| `Shutdown()` | MUST 实现 | 仅调用一次；MUST 包含 `ForceFlush` 的效果 |
| `ForceFlush()` | MUST 实现 | SHOULD 导出所有待处理的 Span；MUST 在超时时优先超时而非等待完成 |

### 内置处理器

#### SimpleSpanProcessor（简单处理器）

- 同步地将每个已完成的 Span 传递给导出器。
- Export 调用 MUST 同步执行。

#### BatchSpanProcessor（批量处理器）

收集 Span 并分批导出。Export 调用 MUST 同步执行。

**触发导出的条件：**
- 调度延迟时间已过
- 队列达到 `maxExportBatchSize`
- 调用了 `ForceFlush`

**默认配置参数：**

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `maxQueueSize` | 2048 | 最大队列大小 |
| `scheduledDelayMillis` | 5000 ms | 调度延迟（毫秒） |
| `exportTimeoutMillis` | 30000 ms | 导出超时（毫秒） |
| `maxExportBatchSize` | 512 | 最大批量导出大小 |

---

## Span 导出器（Span Exporter）

### 接口方法

| 方法 | 说明 |
|------|------|
| `Export(batch)` | 导出一批 Span |
| `Shutdown()` | 关闭导出器 |
| `ForceFlush()` | 强制刷新所有待处理数据 |

### 要求

- `Export` MUST NOT 无限期阻塞；返回 `Success` 或 `Failure`。
- `Export` SHOULD NOT 对同一实例并发调用。
- 重试逻辑由导出器自身负责；默认 `SpanProcessors` SHOULD NOT 实现重试逻辑。
- `Shutdown` 之后，后续的 `Export` 调用 MUST 返回 `Failure`。

---

## 并发要求（Concurrency Requirements）

| 组件 | 保证 |
|------|------|
| `TracerProvider` | `Tracer` 创建、`ForceFlush`、`Shutdown` MUST 是并发安全的 |
| `Sampler` | `ShouldSample` 和 `GetDescription` MUST 是并发安全的 |
| `SpanProcessor` | 所有方法 MUST 是并发安全的 |
| `SpanExporter` | `ForceFlush` 和 `Shutdown` MUST 是并发安全的 |

---

## 自我可观测性（Self-Observability）（开发中）

Tracing SDK SHOULD 按照自我可观测性规范支持 SDK 自我可观测性。

---

## 规范要求等级说明

本文档中使用以下要求等级关键词，含义如下（遵循 RFC 2119）：

| 关键词 | 含义 |
|--------|------|
| **MUST** | 绝对要求，必须遵守 |
| **MUST NOT** | 绝对禁止，不得违反 |
| **SHOULD** | 建议遵守，除非有充分理由 |
| **SHOULD NOT** | 建议不做，除非有充分理由 |
| **MAY** | 可选，实现者可自行决定 |
| **SHALL** | 与 MUST 等同，具有强制性 |
| **SHALL NOT** | 与 MUST NOT 等同 |
