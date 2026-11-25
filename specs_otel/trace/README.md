# Trace 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/trace/

## 目录

- [简介](#简介)
- [数据类型](#数据类型)
- [TracerProvider](#tracerprovider)
- [Tracer](#tracer)
- [SpanContext](#spancontext)
- [Span](#span)
- [SpanKind](#spankind)
- [Link](#link)
- [上下文交互](#上下文交互)
- [采样](#采样)
- [Span处理器](#span处理器)
- [Span导出器](#span导出器)
- [语义约定](#语义约定)

## 简介

OpenTelemetry Tracing API 定义了三个核心组件：

- **TracerProvider**：入口点，用于获取 Tracer 实例
- **Tracer**：创建 Span 的工厂
- **Span**：追踪单个操作的执行过程

## 数据类型

### Timestamp（时间戳）

- 表示自 UNIX 纪元以来的时间
- **最小精度**：毫秒
- **最大精度**：纳秒

### Duration（持续时间）

- 表示两个事件之间的时间间隔
- 精度范围与 Timestamp 相同

## TracerProvider

### 要求

- **MUST** 提供 `Get a Tracer` 操作
- **MUST** 接受以下参数：
  - `name`（必需）：标识 instrumentation library
  - `version`（可选）：library 版本
  - `schema_url`（可选，自 1.4.0）：遵循的语义约定版本
  - `attributes`（可选，自 1.13.0）：附加属性
- **MUST** 在传入无效名称时返回可工作的 Tracer 实现作为降级方案，而不是返回 null 或抛出异常
- **MUST NOT** 要求用户重新获取 Tracer 以应用配置更改
- **SHOULD** 允许创建任意数量的实例
- 所有方法 **MUST** 支持并发安全调用

### 配置

TracerProvider **MUST** 拥有以下配置（SDK 规范）：
- SpanProcessors（Span 处理器）
- IdGenerator（ID 生成器）
- SpanLimits（Span 限制）
- Sampler（采样器）
- TracerConfigurator（Tracer 配置器）

配置更新 **MUST** 应用于所有已返回的 Tracer，而不仅仅是未来创建的 Tracer。

### Shutdown（关闭）

- **MUST** 只能调用一次
- 调用 `Shutdown` 后，后续 `getTracer` 调用 **SHOULD** 返回 no-op Tracer
- **MUST** 调用所有注册的 SpanProcessor 的 `Shutdown` 方法

### ForceFlush（强制刷新）

- **MUST** 调用所有注册的 SpanProcessor 的 `ForceFlush` 方法

## Tracer

### 要求

- **MUST** 提供 `Create a new Span`（创建新 Span）操作
- **SHOULD** 提供 `Enabled` 方法：
  - 返回布尔值，`true` 表示对于给定参数已启用
  - **MUST** 设计为可接受未来的参数
- 所有方法 **MUST** 支持并发安全调用

### TracerConfig（开发中功能）

- `enabled`（布尔值，默认 `true`）：如果为 `false`，Tracer 表现为 no-op
- `Enabled` 方法在以下情况返回 `false`：
  - 未注册 SpanProcessor
  - `TracerConfig.enabled` 为 `false`

### TracerConfigurator（开发中功能）

- 一个函数，接受 `tracer_scope`（InstrumentationScope）并返回 `TracerConfig`
- 在 Tracer 创建时和配置器更新时调用
- **MUST** 快速返回

## SpanContext

SpanContext 是**不可变的**，符合 W3C TraceContext 规范。

### 字段

| 字段 | 描述 | 要求 |
|------|------|------|
| `TraceId` | 16 字节数组 | 至少包含一个非零字节 |
| `SpanId` | 8 字节数组 | 至少包含一个非零字节 |
| `TraceFlags` | 追踪标志 | 包含 `Sampled` 和 `Random` 标志 |
| `TraceState` | 键值对列表 | 符合 W3C 规范 |
| `IsRemote` | 布尔值 | 如果从远程父节点传播则为 `true` |

### ID 格式要求

- **MUST** 支持以 **十六进制** 格式检索 TraceId/SpanId（32/16 个小写字符）
- **MUST** 支持以 **二进制** 格式检索 TraceId/SpanId（16/8 字节）

### IsValid

- **MUST** 提供 `IsValid` 方法
- 当 TraceId 和 SpanId 均不全为零时返回 `true`

### IsRemote

- **MUST** 提供 `IsRemote` 方法
- 通过 Propagators API 提取时 **MUST** 返回 `true`
- 对于子 Span 必须返回 `false`

### TraceState 操作

所有变更操作 **MUST** 返回新的 TraceState：

- 按键获取值
- 添加键值对
- 更新已有值
- 删除键值对

### 创建限制

- 创建 SpanContext 的方法 **MUST** 是唯一方式
- 这些方法 **SHOULD NOT** 可被覆盖

## Span

Span 封装以下数据：名称、SpanContext、父节点（Span/SpanContext/null）、SpanKind、
开始/结束时间戳、属性（Attributes）、链接（Links）、事件（Events）、状态（Status）。

### Span 命名指南

- Span 名称 **SHOULD** 标识一类操作，而非单个实例
- 推荐：`get_account` 或 `get_account/{accountId}`
- 不推荐：`get_account/42`（过于具体）

### Span 创建

- **MUST NOT** 在 Tracer 之外创建 Span
- **MUST NOT** 自动将新 Span 设置为 Context 中的活跃 Span（可单独提供此功能）
- 必需参数：Span **名称**
- 可选参数：父 Context、SpanKind（默认 `INTERNAL`）、属性、链接、开始时间戳

#### 追踪 ID 规则

- Root Span **MUST** 生成新的 TraceId
- Child Span **MUST** 继承父节点的 TraceId 和所有 TraceState 值

#### 用户责任

> "任何被创建的 Span **MUST** 也必须被结束（End）。这是用户的责任。"

### Span 操作

| 方法 | 要求 | 说明 |
|------|------|------|
| `GetContext` | **MUST** 返回 SpanContext | Span 结束后仍然有效 |
| `IsRecording` | 捕获数据时返回 `true` | **SHOULD** 在 `End` 后返回 `false` |
| `SetAttribute` | **MUST** 支持单属性设置 | **MAY** 支持批量设置 |
| `AddEvent` | **MUST** 接受名称 | 可选：属性、时间戳 |
| `AddLink` | **MUST** 支持创建后添加链接 | — |
| `SetStatus` | **MUST** 接受 StatusCode | 可选：描述信息 |
| `UpdateName` | **MUST** 接受新的 Span 名称 | — |
| `End` | 标志操作完成 | **MUST NOT** 阻塞调用线程 |
| `RecordException` | **SHOULD** 在支持异常的语言中提供 | — |

### 状态码（Status）

状态码具有全序关系：`Ok > Error > Unset`

| 状态码 | 说明 |
|--------|------|
| `Unset` | 默认状态 |
| `Ok` | 操作已验证成功；设置为 Ok 后，**SHOULD** 忽略进一步的更改 |
| `Error` | 操作包含错误；描述信息 **SHOULD** 有文档记录且可预测 |

### End 行为

- 实现 **SHOULD** 忽略第一次 `End` 调用后的所有调用
- **MUST NOT** 影响子 Span
- **MUST NOT** 从任何 Context 中移除 Span（即使该 Span 在 Context 中处于活跃状态）
- **MUST NOT** 在调用线程上执行阻塞 I/O

### Span 接口（SDK）

SDK 提供两种 Span 接口：

#### Readable Span（只读 Span）

提供对以下数据的访问：
- 所有 Span 数据
- `InstrumentationScope`（工具库作用域）
- `Resource`（资源信息）
- 可靠的结束检测
- 丢弃的属性/事件/链接计数

#### Read/Write Span（读写 Span）

- 完整的 Span API
- 加上 Readable 访问能力
- **MUST** 暴露返回给用户的相同实例

## SpanKind

SpanKind 描述 Span 与其父/子节点的关系。

| 类型 | 方向 | 通信模式 | 说明 |
|------|------|----------|------|
| `CLIENT` | 出站 | 请求/响应 | 客户端请求 |
| `SERVER` | 入站 | 请求/响应 | 服务端处理请求 |
| `PRODUCER` | 出站 | 延迟执行 | 消息生产者 |
| `CONSUMER` | 入站 | 延迟执行 | 消息消费者 |
| `INTERNAL` | — | 内部 | 内部操作 |

### 要求

- 单个 Span **SHOULD NOT** 同时服务于多个目的
- SpanKind 必须在创建时指定，之后不可更改

## Link

Link 将一个 Span 连接到另一个 SpanContext（可在同一或不同的 Trace 中）。

### 属性

- **SpanContext**：被链接的上下文
- **零个或多个属性**：链接的元数据

### 要求

- **MUST** 提供记录单个 Link 的 API（可命名为 `AddLink`）
- 实现 **SHOULD** 在 TraceId/SpanId 为空但属性集或 TraceState 非空时仍记录链接
- 在创建时添加链接优于后续使用 `AddLink`，因为头部采样器只能看到创建时的数据
- Link 是不可变的，**SHOULD** 支持并发安全访问

### 最佳实践

优先在 Span 创建时添加 Link，而非创建后通过 `AddLink` 添加，原因：
- 采样决策基于创建时数据
- 头部采样器无法看到后续添加的 Link

## 上下文交互

### API 要求

API **MUST** 提供以下操作：

1. **从 Context 中提取 Span**：从 Context 实例中获取当前 Span
2. **将 Span 与 Context 组合**：将 Span 与 Context 结合，生成新的 Context

对于使用隐式上下文的语言，API **SHOULD** 同时提供：
- 获取当前活跃 Span
- 设置当前活跃 Span

### 将 SpanContext 包装为 Span

- API **MUST** 支持将 SpanContext 包装在 Span 接口对象中
- 包装类型 **SHOULD NOT** 公开暴露；如果必须公开，**SHOULD** 命名为 `NonRecordingSpan`

#### NonRecordingSpan 行为

- `GetContext` **MUST** 返回被包装的 SpanContext
- `IsRecording` **MUST** 返回 `false`
- 所有其他操作 **MUST** 为 no-op（空操作）
- 此行为 **MUST** 在 API 层完整实现，**SHOULD NOT** 可被覆盖

## No-op 行为（无 SDK 安装时）

当没有安装 SDK 时：
- 所有 Tracer/Span 操作变为 no-op
- **例外**：SpanContext 传播

### 传播行为

> "API **MUST** 返回一个带有父 Context 中 SpanContext 的非记录 Span。"

- 如果不存在父 Span，**MUST** 返回带有全零 ID 的空非记录 Span

## 采样

### 核心概念

两个关键属性控制数据收集：

- **`IsRecording`**：如果为 `false`，Span 丢弃所有数据；SpanProcessor **MUST** 只接收此值为 `true` 的 Span
- **`Sampled` 标志**（在 TraceFlags 中）：SpanExporter **MUST** 接收带此标志的 Span；**SHOULD NOT** 接收不带此标志的 Span

### SDK 禁止的组合

SDK **MUST NOT** 允许 `SampledFlag=true` + `IsRecording=false`（会导致 Trace 缺口）。

### 采样决策矩阵

| IsRecording | Sampled | 处理器接收？ | 导出器接收？ |
|-------------|---------|-------------|-------------|
| true | true | 是 | 是 |
| true | false | 是 | 否 |
| false | true | 不允许 | 不允许 |
| false | false | 否 | 否 |

### SDK Span 创建顺序

1. 使用有效的父 Trace ID 或生成新的 Trace ID
2. 调用 `Sampler.ShouldSample()`
3. 生成新的 Span ID（独立于采样决策）
4. 根据采样器决策创建 Span

### Sampler 接口

#### ShouldSample

必需参数：
- 父 `Context`
- `TraceId`
- Span 名称
- `SpanKind`
- 初始属性
- 链接（Links）

#### SamplingResult 返回值

| 字段 | 说明 |
|------|------|
| Decision | `DROP`、`RECORD_ONLY` 或 `RECORD_AND_SAMPLE` |
| Attributes | 不可变的 Span 属性 |
| Tracestate | 采样器 **SHOULD** 在未修改时返回传入的 tracestate |

#### GetDescription

- 返回采样器名称和配置字符串
- 调用方 **SHOULD NOT** 缓存返回结果

### 内置采样器

| 采样器 | 行为 | 描述字符串 |
|--------|------|----------|
| `AlwaysOn` | 始终 `RECORD_AND_SAMPLE` | `"AlwaysOnSampler"` |
| `AlwaysOff` | 始终 `DROP` | `"AlwaysOffSampler"` |
| `TraceIdRatioBased` | 基于 TraceId 哈希的确定性比例 | `"TraceIdRatioBased{RATIO}"` |
| `ProbabilitySampler`（开发中） | 使用 W3C 56 位随机数的比例采样 | — |
| `ParentBased` | 装饰器；根据父上下文委托 | — |
| `AlwaysRecord`（开发中） | 将 `DROP` 转换为 `RECORD_ONLY` | — |
| `CompositeSampler`（开发中） | 使用 ComposableSampler 委托 | — |

#### TraceIdRatioBased（已弃用，推荐使用 ProbabilitySampler）

- 算法 **MUST** 是确定性的
- 比例为 X 的采样器 **MUST** 也采样比例 < X 的采样器会采样的所有 Trace
- SDK 实现者 **SHALL NOT** 在 2027 年 1 月 1 日前移除此采样器

#### ProbabilitySampler（开发中）

- 采样比例范围：`2^-56` 到 `1.0`
- 使用表达式 `R >= T`：
  - R = 随机值（TraceID 最右边 7 字节）
  - T = 拒绝阈值
- 在正采样决策时，**SHOULD** 向 OTel TraceState 添加 `th:T`

#### ParentBased 委托规则

| 父节点情况 | 使用的采样器 | 默认值 |
|-----------|------------|--------|
| 无父节点 | `root(Sampler)` | — |
| 远程且已采样 | `remoteParentSampled` | AlwaysOn |
| 远程且未采样 | `remoteParentNotSampled` | AlwaysOff |
| 本地且已采样 | `localParentSampled` | AlwaysOn |
| 本地且未采样 | `localParentNotSampled` | AlwaysOff |

#### JaegerRemoteSampler

配置属性：
- `endpoint`（端点）
- `polling interval`（轮询间隔）
- `initial sampler`（初始采样器）

#### CompositeSampler / ComposableSampler（开发中）

`GetSamplingIntent` 返回 `SamplingIntent`，包含：
- `threshold`：为 null 表示 DROP
- `adjusted_count_reliable`：布尔值，用于指标估算可靠性
- `attributes_provider`：属性提供器
- `trace_state_provider`：TraceState 提供器

ComposableSampler **MUST NOT** 修改 OTel TraceState 的 `ot` 子键；CompositeSampler 负责管理阈值更新。

内置 ComposableSampler：
- `ComposableAlwaysOn`
- `ComposableAlwaysOff`
- `ComposableProbability`
- `ComposableParentThreshold`
- `ComposableRuleBased`
- `ComposableAnnotating`

## Span 限制

### 默认限制值

| 参数 | 默认值 |
|------|--------|
| EventCountLimit（每 Span 最大事件数） | 128 |
| LinkCountLimit（每 Span 最大链接数） | 128 |
| AttributePerEventCountLimit（每事件最大属性数） | 128 |
| AttributePerLinkCountLimit（每链接最大属性数） | 128 |

### 要求

- 限制 **MUST** 可通过 TracerProvider 配置
- 当任何条目被丢弃时，**MUST** 每个 Span 最多打印一次警告消息
- 属性数量遵循通用属性限制规则

## ID 生成器

- SDK 默认 **MUST** 随机生成 TraceId 和 SpanId
- SDK **MUST** 提供自定义接口，例如 `IdGenerator`，包含：
  - `generateSpanIdBytes()`
  - `generateTraceIdBytes()`
- 特定供应商的生成器（如 AWS X-Ray）**MUST NOT** 放入 OTel 核心包中

## Span处理器

### 接口方法

| 方法 | 说明 | 线程 |
|------|------|------|
| `OnStart` | 同步调用，在启动线程上 | 接收读写 Span 和父 Context |
| `OnEnding`（开发中） | 在 `End()` 期间调用，Span 仍可修改 | 结束时间戳已设置 |
| `OnEnd` | Span 结束后调用，只读 | **MUST NOT** 异步延迟 |
| `Shutdown` | 关闭处理器 | **MUST** 包含 ForceFlush 效果 |
| `ForceFlush` | 导出所有待处理 Span | **MUST** 在超时时间内 |

### OnEnding（开发中）

- 在 `End()` 调用期间触发
- 此时 Span 仍然可以修改
- 结束时间戳已设置
- 所有 `OnEnding` 回调完成后，才会触发任何 `OnEnd` 回调

### Shutdown

- **SHOULD** 只运行一次
- **MUST** 包含 `ForceFlush` 的效果

### ForceFlush

- 应导出所有待处理 Span
- **MUST** 在超时时间内完成，以完整性为代价

### 内置处理器

#### Simple（简单处理器）

- 立即将已完成的 Span 传递给导出器
- **MUST** 同步 Export 调用

#### Batching（批量处理器）

可配置参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `exporter` | — | 目标导出器 |
| `maxQueueSize` | 2048 | 最大队列大小 |
| `scheduledDelayMillis` | 5000 | 调度延迟（毫秒） |
| `exportTimeoutMillis` | 30000 | 导出超时（毫秒） |
| `maxExportBatchSize` | 512 | 最大批次大小 |

## Span导出器

### 接口方法

| 方法 | 要求 | 说明 |
|------|------|------|
| `Export(batch)` | **MUST NOT** 无限阻塞 | 返回 `Success` 或 `Failure` |
| `Shutdown()` | — | 关闭导出器 |
| `ForceFlush()` | — | 强制刷新待导出数据 |

### 要求

- `Export` **MUST NOT** 无限期阻塞
- 同一实例的 Export **SHOULD NOT** 并发调用
- 重试逻辑是导出器的责任；默认 SpanProcessor **SHOULD NOT** 实现重试
- `Shutdown` 后，后续 `Export` 调用 **MUST** 返回 `Failure`

### 内置导出器

#### Stdout（标准输出）

将 Span 数据导出到标准输出，主要用于开发和调试。

#### Zipkin

将 OpenTelemetry Span 转换为 Zipkin 格式并导出。

## 并发要求

| 组件 | 线程安全要求 |
|------|------------|
| TracerProvider | 创建、ForceFlush、Shutdown **MUST** 是并发安全的 |
| Sampler | ShouldSample、GetDescription **MUST** 是并发安全的 |
| SpanProcessor | 所有方法 **MUST** 是并发安全的 |
| SpanExporter | ForceFlush、Shutdown **MUST** 是并发安全的 |
| Tracer | 所有方法 **MUST** 是并发安全的 |
| Span | 所有方法 **MUST** 是并发安全的 |
| Events/Links | 是不可变的，**MUST**/**SHOULD** 支持并发安全访问 |

## 自监测（开发中）

- Tracing SDK **SHOULD** 支持 SDK 自监测（Self-Observability）规范
- 自监测使 SDK 可以上报自身的运行指标和状态

## 随机性与采样要求

### TraceId 随机性

- Root Span **SHOULD** 使用 W3C Trace Context Level 2 随机性来生成 TraceID
- Root Span **SHOULD** 在 TraceID 满足随机性要求时设置 TraceFlags 中的 `Random` 标志

### OTel TraceState 约束

- SDK 和采样器 **MUST NOT** 覆盖 OTel TraceState 中的显式随机性（`rv` 子键）
- 采样器 **SHOULD** 在没有显式 `rv` 值时，假设 TraceID 是随机的

## 语义约定

### 目的

Span 可以自由创建，但语义约定规范化了如何在各语言间注解操作，从而在多语言微服务环境中实现关联，无需运维人员了解特定语言的知识。

### 核心原则

> "属性取决于协议和操作类型。跨语言的一致性是主要目标。"

### 约定分类

| 类别 | 说明 |
|------|------|
| General（通用） | 适用于所有操作类型的宽泛属性 |
| HTTP | 客户端和服务端 HTTP Span |
| Database | SQL 和 NoSQL 客户端调用 |
| RPC/RMI | 远程过程调用（如 gRPC） |
| Messaging | 消息队列和发布/订阅系统 |
| FaaS | 无服务器函数（如 AWS Lambda） |
| Exceptions | 在 Span 上记录错误 |
| CloudEvents | 事件驱动 Span 约定 |
| Cloud Providers | 云厂商特定 Span |
| Object Stores | Blob/对象存储 Span |
| Compatibility | 来自 OpenTracing 等垫片层的 Span |

### 稳定性状态

整体状态标注为 **"Mixed"**（混合），即规范中各个约定可能处于不同的稳定级别（实验性或稳定）。
