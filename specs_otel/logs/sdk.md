# Logs SDK 规范

> 原文: https://opentelemetry.io/docs/specs/otel/logs/sdk/

---

## 目录

1. [LoggerProvider](#loggerprovider)
2. [Logger](#logger)
3. [ReadableLogRecord 与 ReadWriteLogRecord](#readablelogrecord-与-readwritelogrecord)
4. [LogRecord 限制](#logrecord-限制)
5. [LogRecordProcessor](#logrecordprocessor)
6. [内置处理器](#内置处理器)
7. [LogRecordExporter](#logrecordexporter)
8. [并发要求](#并发要求)
9. [自可观测性](#自可观测性)

---

## LoggerProvider

### 创建与配置

- MUST 允许指定一个 `Resource`；若已指定,该 `Resource` SHOULD 与此 `LoggerProvider` 所产生的所有 `Logger` 生成的 `LogRecord` 相关联。
- SDK SHOULD 允许创建多个相互独立的 `LoggerProvider` 实例。
- 配置项(包括 `LogRecordProcessors`、`LoggerConfigurator`)MUST 由 `LoggerProvider` 所拥有和管理。
- 若配置被更新,该更新 MUST 应用于所有已返回的 `Logger` 实例,而不仅仅是新创建的实例。

### Logger 的获取

- `Logger` 实例 SHOULD 仅通过 `LoggerProvider` 来创建。
- `LoggerProvider` MUST 实现 **Get a Logger** API。
- 用户输入 MUST 用于创建一个 `InstrumentationScope`,该 scope 存储在对应的 `Logger` 上。
- 对于无效的名称(null 或空字符串):
  - MUST 返回一个可正常工作的 `Logger` 作为 fallback。
  - 名称 SHOULD 保留该无效值。
  - SHOULD 记录一条警告日志。
- *(Development)* `LoggerProvider` MUST 通过 `LoggerConfigurator` 计算出相关的 `LoggerConfig`,并创建符合该配置的 `Logger`。

### LoggerConfigurator *(Development)*

`LoggerConfigurator` 是一个函数,接受参数 `logger_scope`(类型为 `InstrumentationScope`),并返回一个 `LoggerConfig`(或 nil/默认信号)。

- 在 `Logger` 创建时调用。
- 在 configurator 更新时,对所有现有的 `Logger` 重新调用。
- MUST 快速返回 —— 该函数会被频繁调用。
- 实现 MAY 提供以下辅助能力:
  - 基于名称的选择
  - 禁用特定或全部 `Logger`
  - 为每个 `Logger` 设置最低严重级别
  - 基于 trace 的过滤

### Shutdown

- MUST 在每个 `LoggerProvider` 实例上最多调用一次。
- Shutdown 之后,后续的 `Logger` 获取调用 SHOULD 返回一个 no-op `Logger`。
- SHOULD 向调用方报告成功、失败或超时。
- MUST 对所有已注册的 `LogRecordProcessor` 调用 `Shutdown`。

### ForceFlush

- 通知所有 `LogRecordProcessor` 立即导出待处理的 `ReadableLogRecord`。
- SHOULD 向调用方报告成功、失败或超时。
- MUST 对所有已注册的 `LogRecordProcessor` 调用 `ForceFlush`。

---

## Logger

### LoggerConfig *(Development)*

`LoggerConfig` 包含以下可配置参数:

| 参数 | 类型 | 默认值 | 行为说明 |
|---|---|---|---|
| `enabled` | boolean | `true` | 若为 `false`,`Logger` 表现为 no-op |
| `minimum_severity` | SeverityNumber | `0` | 低于此级别的 `LogRecord` 将被丢弃;未指定严重级别(值为 `0`)时绕过此过滤 |
| `trace_based` | boolean | `false` | 若为 `true`,与未采样 trace 相关联的 `LogRecord` 将被丢弃 |

对这些参数的变更 MUST 最终对外可见(不要求立即可见)。

### Emit a LogRecord(发送日志记录)

- 若 `ObservedTimestamp` 未指定,实现 SHOULD 将其设置为当前时间。
- 若提供了 `Exception`,SDK MUST 按照语义约定设置 exception 相关属性;用户提供的属性 MUST 具有更高优先级(覆盖约定属性)。
- *(Development)* 在处理之前,MUST 应用 `LoggerConfig` 的过滤规则:
  1. 若 `SeverityNumber` 已指定且低于 `minimum_severity`,则丢弃该记录。
  2. 若 `trace_based` 为 `true`,且记录具有 `SpanId` 但 `SAMPLED` 标志未设置,则丢弃该记录。

### Enabled(是否启用)

`Logger.Enabled` 在以下情况下 MUST 返回 `false`:

- 没有已注册的 `LogRecordProcessor`。
- *(Development)* `Logger` 处于禁用状态。
- *(Development)* 提供的 severity 已指定且低于 `minimum_severity`。
- *(Development)* `trace_based` 为 `true` 且当前上下文为未采样的 trace。
- 所有 `Processor` 均实现了 `Enabled` 且全部返回 `false`。

在其他情况下 SHOULD 返回 `true`;MAY 因额外的优化原因返回 `false`。

---

## ReadableLogRecord 与 ReadWriteLogRecord

### ReadableLogRecord

接收方 MUST 能够访问以下内容:

- 所有 `LogRecord` 字段
- `InstrumentationScope`
- `Resource`
- Trace 上下文(在 emit 时从已解析的 `Context` 中填充)
- 已丢弃属性的计数(供 exporter 使用,MUST 可访问)

### ReadWriteLogRecord

`ReadWriteLogRecord` 是 `ReadableLogRecord` 的超集,额外允许修改以下字段:

- `Timestamp`
- `ObservedTimestamp`
- `SeverityText`
- `SeverityNumber`
- `Body`
- `Attributes`(添加、修改、删除)
- `TraceId`
- `SpanId`
- `TraceFlags`
- `EventName`

SDK MAY 提供深拷贝(deep-clone)操作,用于异步处理器的安全访问。

---

## LogRecord 限制

- `Attributes` MUST 遵循通用属性限制规则(common attribute limit rules)。
- 若实现了限制功能,SDK MUST 允许通过 `LoggerProvider` 进行配置。
- 选项类 SHOULD 命名为 `LogRecordLimits`,并提供以下方法:
  - `getAttributeCountLimit()`
  - `getAttributeValueLengthLimit()`
- 每条 `LogRecord` 在属性被丢弃时,MUST 最多打印一条日志消息(不是每丢弃一个属性打印一条,而是整条 `LogRecord` 最多一条)。

---

## LogRecordProcessor

`LogRecordProcessor` 按照注册顺序在 `LoggerProvider` 上被调用。

### OnEmit

- 在发送线程上同步调用;SHOULD NOT 阻塞或抛出异常。
- 参数:
  - `logRecord`:类型为 `ReadWriteLogRecord`
  - `context`:已解析的 `Context`
- 一个 processor 对记录的修改 MUST 对后续 processor 可见。
- `ReadWriteLogRecord` 不要求是并发安全的;并发使用可能导致竞争条件。

### Enabled *(可选)*

- 参数:`Context`、`InstrumentationScope`、`SeverityNumber`、`EventName`
- 返回值:Boolean。对于不确定状态,默认返回 `true`。
- 对参数的修改 MUST NOT 传播给调用方。
- 若 processor 实现了 `Enabled`,其 `OnEmit` MUST 独立处理过滤逻辑(调用方在调用 `OnEmit` 前可以跳过 `Enabled` 检查)。

### Shutdown

- SHOULD 只调用一次;后续的 `OnEmit` 调用 SHOULD 被优雅地忽略。
- MUST 包含 `ForceFlush` 的效果(即 Shutdown 前须完成 flush)。
- SHOULD 向调用方报告成功、失败或超时。

### ForceFlush

- SHOULD 尽快完成待处理的导出任务。
- 若关联了 exporter,SHOULD 先调用 `Export`,再调用 exporter 的 `ForceFlush`。
- 内置 processor MUST 执行上述操作。
- 若指定了超时时间,优先遵守超时而非等待所有调用完成。

---

## 内置处理器

### Simple Processor(简单处理器)

- 在 `LogRecord` 完成后,立即将 `ReadableLogRecord` 传递给配置的 exporter。
- MUST 同步化 `Export` 调用,防止并发调用。
- 配置参数:

| 参数 | 说明 |
|---|---|
| `exporter` | 关联的 `LogRecordExporter` 实例 |

### Batching Processor(批量处理器)

- 将 `LogRecord` 聚合成批次后传递给配置的 exporter。
- MUST 同步化 `Export` 调用。
- 配置参数:

| 参数 | 默认值 | 说明 |
|---|---|---|
| `exporter` | — | 关联的 `LogRecordExporter` 实例 |
| `maxQueueSize` | `2048` | 队列最大容量 |
| `scheduledDelayMillis` | `1000` | 调度延迟(毫秒) |
| `exportTimeoutMillis` | `30000` | 导出超时时间(毫秒) |
| `maxExportBatchSize` | `512` | 每批次最大记录数 |

### Event to Span Event Bridge *(Development)*

将 `LogRecord` 桥接为 span event,当且仅当满足以下所有条件时执行:

1. `LogRecord` 具有非空的 `EventName`。
2. `LogRecord` 具有有效的 `TraceId` 和 `SpanId`。
3. 已解析的 `Context` 包含一个正在记录(recording)的 span。
4. `LogRecord` 的 `TraceId`/`SpanId` 与当前 span 的匹配。

若任意条件不满足,processor MUST 不执行任何操作。

字段映射规则:

| LogRecord 字段 | Span Event 字段 |
|---|---|
| `EventName` | span event name |
| `Timestamp`(若不存在则用 `ObservedTimestamp`) | timestamp |
| 所有 `LogRecord` Attributes | span event attributes |

- 桥接操作 MUST NOT 阻止 `LogRecord` 继续在日志管道中流转。
- 无可配置参数。

---

## LogRecordExporter

### Export

- 导出一批 `ReadableLogRecord`。
- MUST NOT 无限期阻塞;超时后 MUST 以 `Failure` 结果返回。
- 对于同一个 exporter 实例,MUST NOT 并发调用。
- 返回 `ExportResult`,取值为:
  - `Success`:导出成功
  - `Failure`:导出失败
- 默认 processor SHOULD NOT 实现重试逻辑。

### ForceFlush

- 提示 exporter 尽快完成待处理的导出。
- SHOULD 向调用方报告成功、失败或超时。

### Shutdown

- SHOULD 只调用一次;后续的 `Export` 调用 SHOULD 返回 `Failure`。
- SHOULD NOT 无限期阻塞。

---

## 并发要求

*(Stable)*

| 组件 | 并发安全要求 |
|---|---|
| `LoggerProvider` | `Logger` 的创建、`ForceFlush`、`Shutdown` MUST 是并发安全的 |
| `Logger` | 所有方法 MUST 是并发安全的 |
| `LogRecordExporter` | `ForceFlush` 和 `Shutdown` MUST 是并发安全的 |

---

## 自可观测性

*(Development)*

Logs SDK SHOULD 支持 SDK 自可观测性,具体遵循自可观测性规范(self-observability spec)的描述。

---

## 附录:稳定性说明

规范中部分功能标注了稳定性状态:

- **Stable**:已稳定,生产可用。
- **Development**:仍在开发阶段,接口可能发生变更,标注为 *(Development)* 的功能需谨慎使用。