# OpenTelemetry Logs 完整技术文档

> 原文标题：OpenTelemetry Logs 完整技术文档
> 原文链接：（原创整理，无单一原文）
> 发布日期：2026-07-27
> 所属专题：OpenTelemetry

---

> 基于 OTel 官方规范整理，覆盖数据模型、API、SDK、Bridge 机制、Trace 关联与格式映射。

---

---

## 一、设计哲学与定位

### 1.1 核心出发点

OTel 对 Logs 的处理思路与 Traces/Metrics **根本不同**：

- **Traces/Metrics**：OTel 定义了全新的 API，应用代码直接调用 OTel SDK 产生数据
- **Logs**：OTel **不强制替换**已有的日志库（Log4j、zap、logrus 等），而是：
  1. 定义统一的 **Log Data Model**（通用数据模型）
  2. 提供 **Bridge API**（桥接层），让现有日志库的输出能流入 OTel pipeline
  3. 在 pipeline 中统一注入 Trace Context，实现三种信号的关联

**核心问题**：传统日志方案缺乏与 Trace/Metrics 的标准化关联，各采集 agent 用不同协议和格式，导致可观测数据碎片化。OTel Logs 解决的是**统一传输格式和关联能力**，而非替换日志框架本身。

### 1.2 谁应该使用 Logs API

| 使用方 | 使用场景 |
|-------|---------|
| **日志库作者** | 为现有日志库实现 OTel bridge/appender（主要用途） |
| **Instrumentation 库作者** | 避免与特定日志框架耦合，直接使用 OTel API |
| **应用开发者（新项目）** | Greenfield 项目直接用 OTel API 发结构化 Event |
| **应用开发者（遗留项目）** | 为现有日志库添加 OTel appender，自动注入 Trace Context |

---

## 二、日志来源分类与采集架构

### 2.1 五类日志来源

| 来源类型 | 示例 | Trace Context | 采集方式 |
|---------|------|-------------|---------|
| **System Logs** | Syslog、Windows Event Log | 无 | Collector 侧 enrichment |
| **Infrastructure Logs** | Kubernetes Events | 无 | 可用 node/pod/container 信息 enrichment |
| **Third-Party App Logs** | Nginx access log、MySQL slow log | 无 | Collector 解析 + enrichment |
| **Legacy First-Party App** | 内部老系统，已有日志框架 | 可添加 appender 注入 | 文件/stdout 或直推 OTLP |
| **New First-Party App** | Greenfield 项目 | 原生支持 | 直接 OTel API 或带 appender 的日志库 |

### 2.2 采集架构

```
应用/服务
  ├─ 新应用（OTel SDK 直接）  ──────────────────────────────┐
  ├─ 老应用（日志库 + Bridge Appender）──── 直推 OTLP ──────┤
  ├─ 老应用（文件/stdout 输出）                              │
  │      └─── Filelog Receiver ─────────────────────────────┤
  ├─ Syslog / Windows Event Log                             │
  │      └─── Syslog/WinLog Receiver ───────────────────────┤
  └─ Kubernetes Events / Cloud Logs                         │
         └─── 专用 Receiver ──────────────────────────────  │
                                                            ▼
                                               OTel Collector
                                               ├─ Processor（enrichment, filter, transform）
                                               └─ Exporter（OTLP → VictoriaLogs/Loki/ES 等）
```

**Collector 的关键能力**：
- `filelog receiver`：文件 tail，支持 rotation、checkpointing
- 通用格式解析（JSON、regex、grok）
- 网络协议接收（Syslog、Fluent Forward）
- Resource enrichment（补充 host、k8s 元数据）

---

## 三、Log Data Model（核心数据模型）

### 3.1 设计目标

Log Data Model 的设计目标：
- 不同来源的日志能**无歧义地双向映射**（Syslog ↔ OTEL ↔ ECS 等）
- 在存储和传输中高效表示
- 所有格式翻译过程中保留语义含义

每条 LogRecord 包含两类数据：
1. **具名顶层字段**：固定名称、固定类型、明确语义
2. **Attributes 集合**：任意键值对，存放附加信息

### 3.2 完整字段表

#### 时间字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `Timestamp` | uint64（纳秒，UNIX epoch）| 可选 | **事件发生时间**，由事件源时钟记录 |
| `ObservedTimestamp` | uint64（纳秒，UNIX epoch）| 应填 | **采集系统观测到事件的时间**；若 Timestamp 缺失则用此字段排序 |

区别：`Timestamp` 是事件实际发生时间（可能来自远端机器）；`ObservedTimestamp` 是 OTel SDK/Collector 处理该日志的时间，用于处理乱序日志。

#### Trace Context 字段（用于与 Trace 信号关联）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `TraceId` | 16字节 | 可选 | W3C Trace Context 的 trace ID |
| `SpanId` | 8字节 | 可选 | Span 标识符；若填写则 TraceId 也应填写 |
| `TraceFlags` | 1字节 | 可选 | W3C trace flag，含 SAMPLED 标志位 |

#### Severity 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `SeverityText` | string | 可选 | 原始 severity 字符串（"ERROR"、"WARN" 等），保留原始表达 |
| `SeverityNumber` | number | 可选 | 标准化数值，用于跨系统比较和过滤 |

#### 内容字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `Body` | AnyValue | 可选 | 日志正文；可以是人类可读文本或结构化数据（支持 map/array） |
| `Attributes` | Attribute Collection | 可选 | 附加键值对；存放请求上下文、错误信息等事件特有数据 |

#### 元数据字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `Resource` | Resource | 可选 | 描述日志来源（host、service、k8s pod 等），遵循 Resource 语义约定 |
| `InstrumentationScope` | Instrumentation Scope | 可选 | 发出该日志的 instrumentation scope（通常对应日志库的 logger name）|
| `EventName` | string | 条件必填 | 标识 Event 的类别/类型；**非空时表示这是一个 Event，而非普通日志** |

### 3.3 Severity 体系

SeverityNumber 是跨系统统一 severity 的核心机制，范围 1-24，每 4 个数字为一个级别（支持细粒度区分）：

| 范围 | 级别名 | 语义 |
|------|--------|------|
| 1–4 | TRACE | 极细粒度调试信息 |
| 5–8 | DEBUG | 调试事件 |
| 9–12 | INFO | 普通信息事件 |
| 13–16 | WARN | 警告，非错误但需关注 |
| 17–20 | ERROR | 出现错误 |
| 21–24 | FATAL | 应用/系统崩溃级错误 |

**SeverityNumber ≥ 17 表示发生了错误**。每个级别内的 4 个数字（如 INFO1=9, INFO2=10, INFO3=11, INFO4=12）允许在不引入新级别的情况下做更细粒度的区分。

跨平台 severity 统一映射（详见第八章）：

```
Syslog Emergency(0) → FATAL(21)    Log4j FATAL → FATAL(21)
Syslog Error(3)     → ERROR(17)    Log4j ERROR → ERROR(17)
Syslog Warning(4)   → WARN(13)     Log4j WARN  → WARN(13)
Syslog Info(6)      → INFO(9)      Log4j INFO  → INFO(9)
Syslog Debug(7)     → DEBUG(5)     Log4j DEBUG → DEBUG(5)
```

### 3.4 Events vs Logs

**Event 是 LogRecord 的子集**，当 `EventName` 字段非空时，该 LogRecord 被视为 Event：

```
LogRecord（通用）
  └─ Event（EventName 非空的 LogRecord）
       └─ 所有 OTel 语义约定中定义的结构化事件均应为 Event
```

关键区别：
- 普通 Log：非结构化或半结构化，`EventName` 为空
- Event：有明确类型标识（`EventName`），结构固定，遵循 semantic conventions
- Event 更适合机器处理和跨系统分析

---

## 四、Logs API

### 4.1 LoggerProvider

API 层的入口，负责创建和管理 Logger 实例。

**核心操作**：`Get a Logger`，接受以下参数：

| 参数 | 必填 | 说明 |
|------|------|------|
| `name` | 必填 | Instrumentation scope 名称；对有 logger name 概念的库（如 Log4j），应使用 logger name |
| `version` | 可选 | Instrumentation scope 版本 |
| `schema_url` | 可选 | Schema URL，记录在遥测数据中 |
| `attributes` | 可选 | Instrumentation scope 的附加属性 |

应提供全局默认 LoggerProvider 的访问方式。

### 4.2 Logger

Logger 负责将 LogRecord 发送到处理 pipeline。

**必须实现**：`Emit a LogRecord`
**建议实现**：`Enabled`（报告当前配置下是否会处理日志）

#### Emit a LogRecord 参数

```
Timestamp         - 可选，事件发生时间
ObservedTimestamp - 可选，观测时间（未填时 SDK 自动设为当前时间）
Context           - 支持隐式 Context 的语言中可选；Go 等需显式传入
SeverityNumber    - 可选
SeverityText      - 可选
Body              - 可选
Attributes        - 可选
EventName         - 可选（非空则为 Event）
Exception         - 可选（关联的异常/错误对象）
```

#### Enabled API

目的：让调用方在生成计算成本高的日志内容**之前**，先判断该日志是否会被处理，避免无效计算。

```
Enabled(
  Context       - 可选（隐式 Context 语言）
  SeverityNumber - 可选
  EventName      - 可选
) → bool
```

返回值不是静态的，可以随时间变化（例如动态调整日志级别后立即生效）。

### 4.3 并发安全

在支持并发的语言中：
- `LoggerProvider` 的所有方法必须是并发安全的
- `Logger` 的所有方法必须是并发安全的

### 4.4 Ergonomic API（开发中）

各语言可提供符合本语言习惯的便捷 API 封装，特别是方便发送 Event 格式日志的高层接口。

---

## 五、Logs SDK

SDK 提供 LogRecord 的处理和导出配置能力，是 API 的具体实现层。

### 5.1 LoggerProvider（SDK）

SDK 层 LoggerProvider 在 API 基础上扩展：

- 关联一个 **Resource**，所有产生的 LogRecord 都携带此 Resource
- 管理已注册的 **LogRecordProcessor** 列表
- 支持可选的 **LoggerConfigurator**（开发中）
- `Shutdown` 时依次调用所有已注册 Processor 的 Shutdown
- 多个独立 LoggerProvider 实例可以共存（多租户场景）

#### LoggerConfigurator（开发中）

函数签名：`(InstrumentationScope) → LoggerConfig`

- 在 Logger 创建时调用，也在 Configurator 更新时对已有 Logger 重新调用
- 配置更新必须**立即对已创建的 Logger 生效**（retroactive）
- 必须快速返回，不允许阻塞

### 5.2 LoggerConfig（开发中）

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `enabled` | true | false 时等同于 No-op Logger，完全忽略所有 emit 调用 |
| `minimum_severity` | 0（不过滤）| 低于此 severity 的日志直接丢弃 |
| `trace_based` | false | true 时，关联到未采样 Span 的日志会被丢弃 |

`trace_based=true` 的含义：只有当对应 Span 被采样时，该日志才有意义，可用于减少与未采样 Trace 关联的日志量。

### 5.3 LogRecord Limits

遵循通用 Attribute 限制规则：

- `getAttributeCountLimit()`：Attribute 数量上限
- `getAttributeValueLengthLimit()`：Attribute 值长度上限
- 超出限制时，**每条 LogRecord 最多记录一次警告**（不是每个被丢弃的 attribute 各记一次）
- 用户提供的 attributes 优先级高于 SDK 自动添加的（如异常属性）

### 5.4 LogRecordProcessor

Processor 是 LogRecord 处理管道的核心，可串联组合：

```
LogRecord
  → Processor 1 (OnEmit)
  → Processor 2 (OnEmit)
  → ...
  → Exporter
```

**接口方法**：

| 方法 | 同步/异步 | 说明 |
|------|---------|------|
| `OnEmit(ctx, record)` | 同步 | 在 emit 线程上调用；不应阻塞或抛异常；后续 Processor 能看到本次修改 |
| `Enabled(ctx, record)` | 同步 | 可选；返回 false 则跳过该 Processor；内部修改不外传 |
| `Shutdown()` | 同步 | 包含 ForceFlush 效果；应在超时内完成并报告结果 |
| `ForceFlush()` | 同步 | 刷新所有待处理数据；应在超时内完成 |

**Processor 注册顺序**：按注册顺序依次调用；一个 Processor 对 record 的修改对后续 Processor 可见。

#### 内置 Processor

| Processor | 行为 | 适用场景 |
|-----------|------|---------|
| **SimpleLogRecordProcessor** | 每条记录同步调用 Exporter | 开发/调试，低吞吐场景 |
| **BatchLogRecordProcessor** | 缓冲后批量导出 | 生产环境 |
| **EventToSpanBridgeProcessor**（开发中）| 将带 EventName 的 LogRecord 转为 SpanEvent | 需要在 Trace 中内嵌日志事件时 |

**BatchLogRecordProcessor 默认参数**：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `MaxQueueSize` | 2048 | 内存队列最大条数 |
| `MaxExportBatchSize` | 512 | 单次导出最大条数 |
| `ScheduledDelayMillis` | 1000ms | 批次等待时间 |
| `ExportTimeoutMillis` | 30000ms | 单次导出超时 |

### 5.5 LogRecordExporter

Exporter 是协议专用的导出 sink：

| 规则 | 说明 |
|------|------|
| 不得无限阻塞 | 必须有合理的超时上限 |
| 并发与重试 | 由 Exporter 自己负责；默认 Processor 不实现重试 |
| 返回值 | `Success`（已交付）或 `Failure`（批次已丢弃）|
| Shutdown 后 | 后续 Export 调用应返回 Failure |

**内置 Exporter**：

- **OTLP Exporter**：标准 OpenTelemetry 协议（gRPC + HTTP/protobuf），与 Collector 和支持 OTLP 的后端对接
- **Stdout Exporter**：输出到标准输出，用于调试

### 5.6 并发安全要求（Stable）

| 组件 | 要求 |
|------|------|
| `LoggerProvider` | logger 创建、ForceFlush、Shutdown 必须并发安全 |
| `Logger` | 所有方法必须并发安全 |
| `LogRecordExporter` | ForceFlush、Shutdown 必须并发安全 |

---

## 六、Bridge API / Log Appenders

### 6.1 什么是 Log Appender

Log Appender（日志桥接器）是连接**现有日志库**和 **OTel Logs SDK** 的适配器。它是 Bridge API 的主要使用场景。

工作原理：
```
应用代码
  ↓ 调用 logger.info("...") （使用现有日志库，如 Log4j/zap/logrus）
现有日志库
  ↓ 触发所有已注册的 Appender/Handler
OTel Log Appender（Bridge）
  ↓ 获取当前 OTel Logger（通过 LoggerProvider）
  ↓ 将日志库的 record 转换为 OTel LogRecord
  ↓ 自动从当前 Context 提取 TraceId/SpanId
  ↓ 调用 Logger.Emit(logRecord)
OTel Logs SDK
  ↓ Processor pipeline → Exporter → Collector/Backend
```

**关键约定**：Appender 应使用日志库的 **logger name**（如 Log4j 的 logger name、Monolog 的 channel name）作为 `InstrumentationScope.name`。

**注意**：Appender 不应设置 InstrumentationScope attributes，多个 Appender 共享相同 scope 时可能产生冲突属性（spec 标记为错误）。

### 6.2 Trace Context 注入

Appender 注入 Trace Context 有两种方式：

#### 隐式（如 Java）

Java 等有隐式 Context 传播机制的语言，Appender 直接从当前 Context 自动提取 TraceId/SpanId：

```java
// 应用代码无需任何改动
logger.info("Processing order {}", orderId);

// OTel Appender 内部自动：
LogRecord lr = ...;
lr.setTraceId(Context.current().getSpanContext().getTraceId());
lr.setSpanId(Context.current().getSpanContext().getSpanId());
```

使用 MDC 机制也可以在异步场景下保证正确性（MDC 会随线程上下文传播）。

#### 显式（如 Go）

Go 没有隐式 Context，需要应用代码手动传入 Context：

```go
// 推荐模式：在创建 Span 时捕获 Context，包装 logger
ctx, span := tracer.Start(ctx, "processOrder")
defer span.End()

// 用包装 logger 执行后续日志调用
log := logger.With(ctx) // logger wrapper 内部持有 ctx
log.Info("Processing order", zap.String("orderId", id))
```

"捕获一次，使用多次"的模式确保异步场景下的正确性。

### 6.3 高级处理模式（SDK Processor 组合）

SDK Processor 支持以下高级模式：

| 模式 | 实现方式 | 示例 |
|------|---------|------|
| **Altering（修改）** | 在 `OnEmit` 中直接修改 record | 将含 `"token"` 的 attribute key 对应的 value 脱敏 |
| **Filtering（过滤）** | 装饰一个 Processor，丢弃低于阈值的记录 | 只保留 severity ≥ WARN 的日志 |
| **Isolating（隔离）** | 用 `Clone()` 让每个 Processor 操作副本 | 防止 Processor A 的修改影响 Processor B |
| **Routing（路由）** | 按 record 属性分发到不同 Processor | Event 记录 → OTLP 导出；普通日志 → stdout |

**组合示例**（生产级配置）：

```
LogRecord
  ├─ EventName 非空（Event）→ SeverityFilter → TokenRedactor → BatchOTLPExporter
  └─ EventName 为空（Log）  → SeverityFilter → StdoutExporter
```

通过 `LogEventRouteProcessor` 统一管理，所有这些在单个 `LoggerProvider` 下运行。

---

## 七、与 Trace 信号的关联

### 7.1 三维关联体系

OTel 日志通过以下三个维度与 Trace/Metrics 关联：

```
┌──────────────────────────────────────────────────────────┐
│  关联维度 1：执行时间（Timestamp / ObservedTimestamp）     │
│  → 日志与 Span 的时间范围对齐                             │
├──────────────────────────────────────────────────────────┤
│  关联维度 2：执行上下文（TraceId + SpanId）               │
│  → 直接关联到具体的 Trace 和 Span                         │
├──────────────────────────────────────────────────────────┤
│  关联维度 3：Resource 上下文                              │
│  → 来自同一 host/service/k8s pod 的 Logs/Metrics/Traces  │
└──────────────────────────────────────────────────────────┘
```

### 7.2 非 OTLP 格式中嵌入 Trace Context

对于无法改造为 OTLP 输出的遗留系统，OTel 定义了在原始日志格式中嵌入 Trace Context 的标准字段名：

| 字段名 | 格式 | 示例 |
|--------|------|------|
| `trace_id` | 十六进制小写 | `"102981abcd2901..."` |
| `span_id` | 十六进制小写 | `"abcdef1010..."` |
| `trace_flags` | W3C traceflags 格式 | `"01"` |

三个字段均为可选，各格式的嵌入位置：

**Syslog RFC5424**：嵌入到 SD-ID 结构化数据：
```
[opentelemetry trace_id="102981abcd2901" span_id="abcdef1010" trace_flags="01"]
```

**JSON 格式**：放在 JSON 对象顶层，与 timestamp、body 并列，**不嵌套在子对象中**：
```json
{
  "timestamp": "2024-01-01T00:00:00Z",
  "body": "Processing order",
  "trace_id": "102981abcd2901...",
  "span_id": "abcdef1010...",
  "trace_flags": "01",
  "order_id": "12345"
}
```

**其他结构化格式**：作为顶层结构化属性，遵循该格式的惯例。

核心原则：**Trace Context 字段是一等公民**，不应嵌在 message 字符串里或子对象中，确保 Collector 能直接解析提取。

### 7.3 EventToSpanBridgeProcessor（开发中）

当需要在 Trace 的 Span 中内嵌日志事件时，SDK 提供的 `EventToSpanBridgeProcessor` 将带有 `EventName` 的 LogRecord 转换为 SpanEvent：

```
LogRecord（EventName="checkout.completed"，有 SpanId 关联）
  ↓ EventToSpanBridgeProcessor
SpanEvent on the corresponding Span
```

适用场景：需要在 Jaeger/Tempo 等 Trace 可视化工具中直接看到日志事件，而不需要跳转到日志系统。

---

## 八、格式映射（Data Model Appendix）

OTel Log Data Model 提供了主流日志格式到统一模型的标准映射，确保各格式转换后语义一致。

### 8.1 RFC5424 Syslog

| Syslog 字段 | OTel 字段 |
|------------|----------|
| TIMESTAMP | `Timestamp` |
| SEVERITY | `SeverityText` / `SeverityNumber` |
| HOSTNAME | `Resource["host.name"]` |
| APP-NAME | `Resource["service.name"]` |
| MSG | `Body` |
| MSGID | `Attributes["syslog.msgid"]` |
| FACILITY | `Attributes["syslog.facility"]` |
| PROCID | `Attributes["syslog.procid"]` |

### 8.2 Windows Event Log

| WinEvtLog 字段 | OTel 字段 |
|---------------|----------|
| TimeCreated | `Timestamp` |
| Level | `SeverityText` / `SeverityNumber` |
| Computer | `Resource["host.name"]` |
| EventID | `Attributes["winlog.event_id"]` |
| Channel | `Attributes["winlog.channel"]` |
| Message | `Body` |
| Provider Name | `Attributes["winlog.provider.name"]` |

### 8.3 应用日志框架

**Log4j (Java)**：

| Log4j 字段 | OTel 字段 |
|-----------|----------|
| Instant | `Timestamp` |
| Level | `SeverityText` / `SeverityNumber` |
| Message | `Body` |
| LoggerName | `InstrumentationScope.name` |
| ThreadName | `Attributes["thread.name"]` |
| Thrown | `Attributes["exception.*"]` |
| MDC fields | `Attributes[key]` |

**Zap (Go)**：

| Zap 字段 | OTel 字段 |
|---------|----------|
| `ts` | `Timestamp` |
| `level` | `SeverityText` / `SeverityNumber` |
| `msg` | `Body` |
| `caller` | `Attributes["code.filepath"]` + `Attributes["code.lineno"]` |
| 结构化字段 | `Attributes[key]` |

### 8.4 云厂商日志

**Google Cloud Logging**：

| GCP 字段 | OTel 字段 |
|---------|----------|
| `timestamp` | `Timestamp` |
| `resource`（MonitoredResource）| `Resource` |
| `severity` | `SeverityText` / `SeverityNumber` |
| `trace` | `TraceId` |
| `span_id` | `SpanId` |
| `json_payload` / `text_payload` | `Body` |
| `labels` | `Attributes` |

**AWS CloudTrail**：

| CloudTrail 字段 | OTel 字段 |
|----------------|----------|
| `eventTime` | `Timestamp` |
| `eventSource` | `Resource["service.name"]` |
| `awsRegion` | `Resource["cloud.region"]` |
| `sourceIPAddress` | `Attributes["client.address"]` |
| `errorMessage` | `Body` |
| `requestParameters` | `Attributes` |

### 8.5 Elastic Common Schema (ECS)

| ECS 字段 | OTel 字段 |
|---------|----------|
| `@timestamp` | `Timestamp` |
| `message` | `Body` |
| `labels` | `Attributes` |
| `trace.id` | `TraceId` |
| `span.id` | `SpanId` |
| `cloud.region` | `Resource["cloud.region"]` |
| `container.id` | `Resource["container.id"]` |
| `kubernetes.pod.name` | `Resource["k8s.pod.name"]` |
| `host.hostname` | `Resource["host.name"]` |
| `service.name` | `Resource["service.name"]` |

### 8.6 Splunk HEC

| Splunk HEC 字段 | OTel 字段 |
|----------------|----------|
| `time` | `Timestamp` |
| `host` | `Resource["host.name"]` |
| `source` | `Resource["com.splunk.source"]` |
| `sourcetype` | `Resource["com.splunk.sourcetype"]` |
| `event` | `Body` |
| `fields` | `Attributes` |

反向映射（OTel → HEC）时，`SeverityText`、`TraceId`、`SpanId` 额外存入 `fields` 集合。

### 8.7 ETW（Event Tracing for Windows）

| ETW 字段 | OTel 字段 |
|---------|----------|
| TimeStamp（转 UNIX epoch）| `Timestamp` |
| Level | `SeverityNumber` + `Attributes["etw.level"]` |
| Event name（TDH 解码）| `EventName` |
| ProviderId | `Attributes["etw.provider.id"]` |
| Decoded payload | `Attributes` |

ETW Level → SeverityNumber：

| ETW Level | OTel SeverityNumber |
|-----------|-------------------|
| 0 (LOG_ALWAYS) | 0 (UNSPECIFIED) |
| 1 (CRITICAL) | 21 (FATAL) |
| 2 (ERROR) | 17 (ERROR) |
| 3 (WARNING) | 13 (WARN) |
| 4 (INFO) | 9 (INFO) |
| 5 (VERBOSE) | 5 (DEBUG) |

### 8.8 Apache HTTP Access Log

| Apache 格式字段 | OTel 字段 |
|---------------|----------|
| `%t`（时间）| `Timestamp` |
| `%a`（客户端 IP）| `Attributes["network.peer.address"]` |
| `%h`（hostname）| `Attributes["client.address"]` |
| `%m`（HTTP method）| `Attributes["http.request.method"]` |
| `%U`（URL）| `Attributes["url.path"]` |
| `%>s`（status code）| `Attributes["http.response.status_code"]` |
| `%b`（response bytes）| `Attributes["http.response.body.size"]` |

### 8.9 跨平台 Severity 统一映射表

| Syslog | Windows EventLog | Log4j | Zap | OTel SeverityNumber |
|--------|-----------------|-------|-----|-------------------|
| Emergency (0) | — | FATAL | Fatal | 21 (FATAL) |
| Alert (1) | — | — | — | 21 (FATAL) |
| Critical (2) | Critical | — | — | 21 (FATAL) |
| Error (3) | Error | ERROR | Error | 17 (ERROR) |
| Warning (4) | Warning | WARN | Warn | 13 (WARN) |
| Notice (5) | — | — | — | 9 (INFO2) |
| Informational (6) | Information | INFO | Info | 9 (INFO) |
| Debug (7) | Verbose | DEBUG | Debug | 5 (DEBUG) |
| — | — | TRACE | — | 1 (TRACE) |

---

## 九、生产部署模式

### 9.1 新应用（Greenfield）

```
应用代码
  └─ OTel SDK（直接 emit LogRecord）
       ├─ BatchProcessor
       └─ OTLP Exporter → OTel Collector → Backend
```

优势：三种信号原生关联，TraceId/SpanId 自动注入，零额外配置。

### 9.2 遗留应用（加 Bridge Appender）

```
应用代码
  └─ 现有日志库（Log4j/logrus/zap）
       └─ OTel Log Appender（Bridge）
            ├─ 从 Context 自动注入 TraceId/SpanId
            └─ OTel SDK pipeline → OTLP → Collector
```

优势：应用代码零改动，直接获得 Trace-Log 关联能力。

### 9.3 遗留应用（文件/stdout 采集）

```
应用代码
  └─ 现有日志库 → stdout / 文件

OTel Collector（独立进程）
  ├─ filelog receiver（tail 文件）
  ├─ 解析 Processor（JSON parse / regex / grok）
  ├─ Resource Enrichment（补充 k8s pod、host 信息）
  └─ OTLP Exporter → Backend
```

适用：无法修改应用代码的三方系统或容器化应用。

### 9.4 基础设施日志（无 Trace Context）

```
Syslog / Windows Event Log
  └─ OTel Collector
       ├─ syslog receiver / windowseventlog receiver
       ├─ Resource 映射（hostname → Resource["host.name"]）
       └─ OTLP Exporter → Backend
```

即使没有 TraceId/SpanId，通过 Resource（host.name、service.name）也能与指标数据关联。

### 9.5 大规模场景（Agent + Gateway 两层）

```
每个节点
  └─ OTel Collector Agent（DaemonSet）
       ├─ 接收本节点所有日志
       ├─ 本地轻量处理（解析、过滤）
       └─ OTLP → Gateway 层

Gateway（多副本 Deployment）
  ├─ 集中处理（Sampling、Routing、Enrichment）
  ├─ memory_limiter Processor（防 OOM）
  ├─ batch Processor（合并批次）
  └─ OTLP Exporter → Backend
```

日志不需要 Traces 的 `loadbalancingexporter`（无尾部采样问题），Gateway 层可以普通轮询负载均衡。

---

## 十、核心概念速查

| 概念 | 说明 |
|------|------|
| **LogRecord** | OTel 日志的基本单元，包含时间、severity、body、attributes、trace context |
| **Event** | EventName 非空的 LogRecord；结构更规范，遵循 semantic conventions |
| **LoggerProvider** | 入口，管理 Logger 生命周期和 Processor 注册 |
| **Logger** | 负责 emit LogRecord，由 LoggerProvider 创建 |
| **LogRecordProcessor** | 处理管道中的一环；可修改、过滤、路由 LogRecord |
| **LogRecordExporter** | 协议专用导出 sink（OTLP、stdout 等）|
| **Bridge / Appender** | 连接现有日志库和 OTel SDK 的适配器 |
| **InstrumentationScope** | 标识发出日志的模块，通常用 logger name，不应设 attributes |
| **Resource** | 描述日志来源（host、service、k8s pod），所有 LogRecord 共享 |
| **TraceFlags** | 含 SAMPLED 标志；`trace_based` 模式下未采样的关联日志会被丢弃 |
| **ObservedTimestamp** | 采集系统处理时间；Timestamp 缺失时用于排序，处理乱序日志 |
| **SeverityNumber** | 跨系统统一 severity，1-24，≥17 表示错误，每 4 个数字一个级别 |
