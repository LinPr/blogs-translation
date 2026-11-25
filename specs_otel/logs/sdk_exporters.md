# Logs Exporters 规范

> 原文: https://opentelemetry.io/docs/specs/otel/logs/sdk_exporters/

本节规范定义了 OpenTelemetry Logs SDK 中各类导出器（Exporter）的行为与实现要求。目前包含以下导出器规范：

- [Logs Exporter - Standard output（标准输出导出器）](#logs-exporter---standard-output)

---

## Logs Exporter - Standard output

> 原文: https://opentelemetry.io/docs/specs/otel/logs/sdk_exporters/stdout/

**状态（Status）**: Stable（稳定）

### 概述

"Standard output" `LogRecord Exporter` 是一种 [LogRecordExporter](https://opentelemetry.io/docs/specs/otel/logs/sdk/#logrecordexporter)，其作用是将日志记录（log records）输出到 stdout / console（标准输出/控制台）。

### 输出格式（Output Format）

该导出器的输出格式**未作规定（unspecified）**，不同实现之间可能存在差异。

**SHOULD**：SDK 的文档 SHOULD 向用户明确说明此点。推荐使用如下措辞（可根据需要修改）：

> This exporter is intended for debugging and learning purposes. It is not
> recommended for production use. The output format is not standardized and can
> change at any time.
>
> If a standardized format for exporting logs to stdout is desired, consider
> using the [File Exporter](https://opentelemetry.io/docs/specs/otel/protocol/file-exporter/), if available.
> However, please review the status of the File Exporter and verify if it is
> stable and production-ready.

中文译义：

> 本导出器仅用于调试和学习目的，不建议在生产环境中使用。其输出格式未经标准化，可能随时发生变更。
>
> 如需将日志以标准化格式导出到 stdout，可考虑使用 File Exporter（如果可用）。但请先确认 File Exporter 的稳定性状态，判断其是否已准备好用于生产环境。

### 命名（Naming）

**MAY**：[OpenTelemetry SDK](https://opentelemetry.io/docs/specs/otel/overview/#sdk) 的作者 MAY 为各自的语言选择最符合语言惯例（idiomatic）的名称。

示例名称包括（不限于）：

- `ConsoleExporter`
- `StdoutExporter`
- `StreamExporter`

### 与 LogRecordProcessor 的默认配对（Default Processor Pairing）

如果某语言提供了一种机制，可以自动配置 [LogRecordProcessor](https://opentelemetry.io/docs/specs/otel/logs/sdk/#logrecordprocessor) 与关联的导出器进行配对（例如，通过 [`OTEL_LOGS_EXPORTER` 环境变量](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/#exporter-selection) 实现自动配置），则：

**SHOULD**：默认情况下，standard output exporter SHOULD 与 [simple processor](https://opentelemetry.io/docs/specs/otel/logs/sdk/#simple-processor) 配对使用。

### 配置选项（Configuration）

| 配置项 | 类型 | 说明 |
|--------|------|------|
| `OTEL_LOGS_EXPORTER` | 环境变量 | 用于控制导出器的选择，并可触发与处理器的自动配对 |

### 关键接口（Key Interfaces）

| 接口 / 组件 | 说明 |
|-------------|------|
| `LogRecordExporter` | SDK 日志记录导出器接口，standard output exporter 实现此接口 |
| `LogRecordProcessor` | SDK 日志记录处理器接口，standard output exporter 默认与 simple processor 配对 |
| Simple Processor | 简单处理器，在自动配置时作为 standard output exporter 的默认处理器 |
| File Exporter | 文件导出器，提供标准化的 stdout 输出格式，可作为 standard output exporter 的替代方案 |

### 规范要求汇总（Requirements Summary）

| 规范级别 | 规范要求 |
|----------|----------|
| MAY | SDK 作者 MAY 为其语言选择最符合惯例的名称（如 `ConsoleExporter`、`StdoutExporter`、`StreamExporter` 等） |
| SHOULD | 文档 SHOULD 警告用户：该输出格式未标准化，随时可能变更，且仅适用于调试/学习场景，不建议用于生产环境 |
| SHOULD | 当通过 `OTEL_LOGS_EXPORTER` 等机制自动配置时，standard output exporter SHOULD 默认与 simple processor 配对 |

### 设计说明（Design Notes）

- 无强制要求的输出格式——实现方拥有完全的自由裁量权。
- 语言惯例命名被规范明确允许（MAY）。
- 自动配置行为（通过环境变量）是规范中唯一指定规范性默认值的场景。
- 该导出器仅面向**调试与学习**用途，不适合生产环境。
