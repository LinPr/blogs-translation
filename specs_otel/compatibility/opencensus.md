# OpenCensus 兼容性规范

> 原文: https://opentelemetry.io/docs/specs/otel/compatibility/opencensus/

## 状态

**已弃用（Deprecated）**：本规范自 2026 年 6 月起标记为弃用。现有的 shim 实现 MAY 继续用于向后兼容。本规范将不早于 2027 年 6 月从规范中移除。

---

## 概述

OpenTelemetry 提供了与 OpenCensus 的向后兼容层，旨在降低从 OpenCensus 迁移到 OpenTelemetry 的成本，同时允许生态系统中不同组件以不同速度完成迁移。

迁移过程存在一些不可避免的破坏性变更，其根本原因包括：

- **语义约定（Semantic convention）差异**：例如 `grpc.io/server/server_latency` 变更为 `rpc.server.call.duration`
- **数据模型差异**：例如 OpenCensus 支持 `SumOfSquaredDeviations`，而 OTLP 不支持
- **API 功能差异**：例如 OpenCensus 支持基于 context 的属性（tags），而 OpenTelemetry 不支持
- **Exporter 行为差异**：例如 OTel Prometheus exporter 会添加类型和单位后缀，而 OpenCensus 不会

---

## 迁移路径（Migration Paths）

### 路径一：OC Agent / 协议迁移

适用于通过 OpenCensus Agent 或 OC 协议导出遥测数据的场景。

迁移步骤：

1. 部署 OTel Collector，配置 OpenCensus receiver 和 OTLP receiver，以及等效的 processors 和 exporters
2. **（破坏性变更）** 将每个工作负载（workload）从 OC 协议切换到 OTel Collector 的 OpenCensus receiver
3. 移除 OC Agent 部署
4. 对每个工作负载：将应用从 OC 迁移到 OTel，使用 OTLP exporter

### 路径二：Application Bridge 迁移

适用于直接在应用中使用 OpenCensus API 的场景。迁移分为两个阶段。

#### 第一阶段：迁移 Exporter（SDK 层）

1. 安装 OTel SDK 及等效 exporter（优先选择 OTLP exporter，而非 OC exporter）
2. 安装等效的 OTel resource detectors
3. 安装 OTel W3C TraceContext propagator（等效于 OC TextFormat）
4. **（破坏性变更）** 安装 metrics bridge 和 trace bridge
5. 移除 OC exporter 的初始化代码

#### 第二阶段：迁移 Instrumentation（API 层）

1. **（破坏性变更）** 将 OC instrumentation 包替换为 OTel 等效包
2. 对于 gRPC：
   - 如果语言支持，启用 `BinaryPropagation` propagator
   - 否则，在 OTel gRPC instrumentation 上启用 OC BinaryPropagation
3. 对于外部依赖：等待上游完成 OTel 迁移后再更新
4. 对于内部 instrumentation：遵循库迁移指南

#### 第三阶段：清理

- 移除 metrics bridge 和 trace bridge

### 路径三：库（Library）迁移

适用于提供 OpenCensus instrumentation 的可复用库。

#### 方式 A：原地迁移（In-place Migration）

1. 对外宣布过渡计划，建议用户采用 OC bridges
2. 更新单元测试，使用 OC bridges 和 OTel 测试框架
3. 经过通知期后，逐行将 instrumentation 迁移到 OTel API
4. 从单元测试中移除 OC bridge

#### 方式 B：通过配置项迁移（Via Config）

1. 更新单元测试，使用 OC bridges 和 OTel 测试框架
2. 添加配置项，用于启用 OTel instrumentation / 禁用 OC instrumentation
3. 在配置项控制下添加 OTel instrumentation，使用与 OC 相同的单元测试套件验证
4. 经过通知期后，默认启用 OTel instrumentation
5. 经过弃用期后，移除 OC instrumentation 配置项

---

## Trace Bridge

### 概述

Trace Bridge（也称为 Trace Shim）是在 OpenTelemetry Trace API 之上实现 OpenCensus Trace API 的适配层。

其核心目标是解决"OpenTelemetry sandwich"场景：当应用在外层已采用 OTel，而某些中间依赖库仍使用 OpenCensus 时，需要维持正确的父子 span 关系，而不必等待所有依赖完成迁移。

### 核心需求

- MUST NOT 依赖 OpenTelemetry SDK 的实现细节（implementation-specific details）
- MUST NOT 对外公开任何上游 OpenTelemetry API
- MUST 作为可选依赖（optional dependency）
- OpenCensus MUST NOT 对 OpenTelemetry 存在硬依赖（hard dependency）
- MUST 对 OpenCensus 的改动最小化
- MUST 维护应用和库之间的父子 span 关系（parent-child span relationships）
- MUST 维护应用和库之间的 span link 关系（span link relationships）

### Span 创建

当 shim 处于激活状态时，所有 OpenCensus span MUST 通过 OTel `Tracer`（按照 OTel API 规范）创建和发送。在支持依赖自动注入（auto-injection）的语言中，此过程 SHOULD 对用户透明无感知。

### Span 方法映射

所有已规范化的 OC span 方法均委托（delegate）给底层的 OTel `Span` 执行。

### 已知 Trace 不兼容性（Known Trace Incompatibilities）

| 编号 | 问题描述 |
|------|----------|
| 1 | OpenCensus 对何时可以在子 span 上设置父 span 没有规范约束；而 OTel 要求父 span 必须在 span 创建时设置。允许在初始化后指定父 span 的 OC API 与 OTel 不兼容。 |
| 2 | OTel 不支持在 span 创建后添加 links。使用此特性的 OC span 在映射到 OTel span 时，**这些 links 将丢失**。 |
| 3 | OTel sampler 挂载在 `TraceProvider` 级别；而 OC 允许为每个 span 指定自定义 sampler。 |
| 4 | OC 支持 `sampled` 之外的 "debug" 和 "defer" trace flags；OTel 仅规范了 `sampled` flag。Bridge 将尽力（best-effort）将其转换为最接近的 OTel 等效形式。 |

---

## Binary Context Propagation

### 概述

Shim 提供 OpenCensus `BinaryPropagator` 的实现，将 [OC binary trace context 格式](https://github.com/census-instrumentation/opencensus-specs/blob/master/encodings/BinaryEncoding.md#trace-context) 映射到 OTel `SpanContext`。

### 需求

- MUST 实现 OC `BinaryPropagator`，使用 OTel context 写入 OC binary 格式
- 如果语言支持，MUST 实现为 `TextMapPropagator`
- 如果语言不支持上述方式，MUST 作为独立库（standalone library），供 OTel gRPC instrumentation 使用
- 在上述不支持的语言中，gRPC instrumentation SHOULD NOT 默认启用 `BinaryPropagator`
- SHOULD 提供配置项，允许用户主动启用 `BinaryPropagator`

---

## Metrics / Stats Bridge（OpenCensus-Metrics-Shim）

### 概述

OpenCensus Metrics Shim 实现了 OTel `MetricProducer` 接口。

**`Produce()` 方法行为：**

1. 从 OpenCensus 全局状态（OC global state）收集 metrics
2. 将其转换为 OTel metrics batch
3. 返回转换结果

### 核心需求

- MUST 作为可选依赖（optional dependency）
- MUST NOT 要求 OTel 被包含在 OC API 发行版中
- SHOULD NOT 要求 OC 在运行时依赖 OTel
- MUST 对 OC 的改动尽量少或无需改动
- MUST 与 push exporter 和 pull exporter 均兼容
- MUST 支持以下 metric 类型：
  - Gauge
  - Counter
  - Cumulative Histogram
  - Summary
- NOT REQUIRED（不要求）支持 Gauge Histogram 类型
- MUST 在语言提供了在 exemplar 中记录 span context 工具的情况下，支持 exemplar span context

### Resource 处理

Shim MUST 丢弃附加在 OC metrics 上的 resource；改为插入初始化时提供的 resource，若未提供，则回退（fall back）到默认 OTel resource。

### Instrumentation Scope

Shim MUST 添加一个 instrumentation scope，包含能够标识 shim 自身的名称（name）和版本（version）。

### 使用方式

将 shim 作为选项（option）传入 OTel `MetricReader` 的 SDK 配置过程中，从而实现与 push exporter 和 pull exporter 均兼容的桥接能力。

### 已知 Metrics 不兼容性（Known Metrics Incompatibilities）

| 问题 | 说明 |
|------|------|
| `GaugeHistogram` 类型 | OTel 不支持此类型。使用 bridge 时 MUST 丢弃该类型的 metrics。 |
| 基于 context 的属性（tags） | OTel 目前不支持 context-based attributes。此类数据无法迁移。 |
| `SumOfSquaredDeviation` 字段 | OTLP 不支持此字段。在 bridge 转换过程中将被丢弃。 |

---

## 破坏性变更驱动因素汇总（Breaking Change Drivers）

以下因素是从 OpenCensus 迁移到 OpenTelemetry 时产生不可避免破坏性变更的根本原因：

| 类别 | 具体说明 |
|------|----------|
| 语义约定差异 | 例如：`grpc.io/server/server_latency` → `rpc.server.call.duration` |
| 数据模型差异 | OC 支持 `SumOfSquaredDeviations`；OTLP 不支持，迁移时将丢失此数据 |
| API 功能差异 | OC 支持基于 context 的属性（tags）；OTel 不支持此机制 |
| Exporter 行为差异 | OTel Prometheus exporter 会自动添加类型和单位后缀；OC exporter 不会 |
