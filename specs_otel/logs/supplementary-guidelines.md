# Logs 补充指南

> 原文: https://opentelemetry.io/docs/specs/otel/logs/supplementary-guidelines/

注意：本文档**不是**规范文件，其目的是为 Logs [API](./api.md) 和 [SDK](./sdk.md) 规范提供支撑说明，**不**对现有规范添加任何额外要求。

---

## 目录

- [用法（Usage）](#usage)
  - [如何创建 Log4J Log Appender](#how-to-create-a-log4j-log-appender)
  - [Logger 名称（Logger Name）](#logger-name)
  - [上下文（Context）](#context)
    - [隐式上下文注入（Implicit Context Injection）](#implicit-context-injection)
    - [显式上下文注入（Explicit Context Injection）](#explicit-context-injection)
  - [高级处理（Advanced Processing）](#advanced-processing)
    - [修改（Altering）](#altering)
    - [过滤（Filtering）](#filtering)
    - [隔离（Isolating）](#isolating)
    - [路由（Routing）](#routing)
    - [配置（Setup）](#setup)

---

## 用法（Usage） {#usage}

### 如何创建 Log4J Log Appender {#how-to-create-a-log4j-log-appender}

[Log Appender](../glossary.md#log-appender--bridge) 实现可用于将日志桥接到 [Log SDK](./sdk.md) 的 OpenTelemetry [LogRecordExporter](sdk.md#logrecordexporter)。这种方式通常适用于愿意更改日志传输方式的应用程序，是[支持的日志采集方式之一](README.md#direct-to-collector)（Direct to Collector）。

Log Appender 的实现通常会先获取一个 [Logger](./api.md#logger)，然后针对从应用程序接收到的每条 `LogRecord`，调用 [Emit LogRecord](./api.md#emit-a-logrecord)。

[隐式上下文注入](#implicit-context-injection) 和 [显式上下文注入](#explicit-context-injection) 描述了 Appender 如何将 `TraceContext` 注入到 `LogRecord` 中。

![Appender 架构图](img/appender.png)

同样的方式也可以用于以下场景：

- 通过创建 `Handler` 来桥接 **Python logging** 库。
- 通过实现 `Core` 接口来桥接 **Go zap** 日志库。注意：由于 Go 中没有隐式 `Context`，因此无法获取和使用当前活跃的 `Span`。

Log Appender 可以由 OpenTelemetry 语言库的维护者创建，也可以由第三方针对任何支持类似扩展机制的日志库创建。本规范建议每个 OpenTelemetry 语言库应为至少一个流行的日志库提供开箱即用的 Appender 实现。

---

### Logger 名称（Logger Name） {#logger-name}

如果日志库具有类似于 OpenTelemetry 中 [Instrumentation Scope](../common/instrumentation-scope.md) 名称的概念，则 Appender 的实现 SHOULD 在[获取 Logger](./api.md#get-a-logger) 时将该值作为 `name` 参数传入。

适用示例包括：

- [Log4J](https://javadoc.io/doc/org.apache.logging.log4j/log4j-api/latest/org.apache.logging.log4j/org/apache/logging/log4j/Logger.html) 中的 **Logger name**
- [Monolog](https://github.com/Seldaek/monolog/blob/3.4.0/doc/01-usage.md#leveraging-channels) 中的 **Channel name**

Appender SHOULD 避免设置 `Instrumentation Scope` 的任何属性。若不同 Appender 对通过相同身份获取的同一 [Logger](./api.md#get-a-logger) 对应的 `Instrumentation Scope` 设置了不同属性，根据规范这属于错误行为。

---

### 上下文（Context） {#context}

#### 隐式上下文注入（Implicit Context Injection） {#implicit-context-injection}

当 `Context` 可以隐式获取时（例如在 Java 中），Appender 可以依赖自动上下文传播，在调用 [emit a LogRecord](./api.md#emit-a-logrecord) 时**不**显式设置 `Context`。

某些日志库提供了专门用于将上下文信息注入日志的机制，例如 Log4j 中的 MDC（Mapped Diagnostic Context）。在可用的情况下，可以优先使用这些机制来设置 `Context`。Log Appender 可以获取 `Context` 并在调用 [emit a LogRecord](./api.md#emit-a-logrecord) 时显式设置它。这样可以确保即使在异步发送日志记录时也能包含正确的 `Context`，否则可能导致 `Context` 不正确。

> TODO: 需要进一步阐明当日志语句调用点与 Log Appender 在不同线程执行时，该机制是否正常工作。

#### 显式上下文注入（Explicit Context Injection） {#explicit-context-injection}

对于 `Context` 必须显式传递的语言（例如 Go），为了在 `LogRecord` 中记录 `TraceContext`，终端用户 MUST 捕获 `Context` 并将其显式传递给日志子系统。Log Appender MUST 接收此 `Context` 并在调用 [emit a LogRecord](./api.md#emit-a-logrecord) 时显式设置它。

在这类语言中，对日志库的 OpenTelemetry 支持通常可以以 **logger wrapper（日志包装器）** 的形式实现：在创建 `Span` 时捕获 `Context`，随后通过被包装的 logger 正常执行日志语句，由 wrapper 负责将捕获的 `Context` 注入日志。

本规范不定义具体的实现方式，因为实际机制取决于编程语言和所使用的日志库。在任何情况下，wrapper 都需要使用 Trace Context API 来获取当前活跃的 Span。

参见[示例](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/aeb198d6de25588afef49545cfa06533d0e67f1d/bridges/otelzap/core.go#L194-L244)，了解如何为 Go 的 zap 日志库实现上述方式。

---

### 高级处理（Advanced Processing） {#advanced-processing}

实现日志处理有多种方式和场所，包括：

1. OpenTelemetry Collector
2. [OpenTelemetry Logs SDK](sdk.md)
3. 被桥接的日志库（A bridged logging library）
4. 后端可观测性系统（A backend observability system）

每种方式都有各自的优缺点。本节重点介绍如何使用 OpenTelemetry Logs SDK，通过多个 Processor 组合来实现高级复合处理。

以下示例展示了如何使用 [Logs SDK](sdk.md) 构建自定义日志处理逻辑。这些示例使用 [Go Logs SDK](https://pkg.go.dev/go.opentelemetry.io/otel/sdk/log) 作为说明，具体可行性 SHOULD 查阅各语言对应的文档。

---

#### 修改（Altering） {#altering}

可以通过对传递给 Processor 的 log record 进行修改（mutation）来实现日志记录的变更。以下示例展示了一个从 log record 属性中脱敏 token 的 Processor：

```go
import (
	"context"
	"strings"

	"go.opentelemetry.io/otel/log"
	sdklog "go.opentelemetry.io/otel/sdk/log"
)

// RedactTokensProcessor redacts values from attributes
// that contain "token" in the key.
type RedactTokensProcessor struct{}

// OnEmit redacts values from attributes containing "token" in the key
// by replacing them with "REDACTED".
func (p *RedactTokensProcessor) OnEmit(ctx context.Context, record *sdklog.Record) error {
	record.WalkAttributes(func(kv log.KeyValue) bool {
		if strings.Contains(strings.ToLower(kv.Key), "token") {
			record.AddAttributes(log.String(kv.Key, "REDACTED"))
		}
		return true
	})
	return nil
}
```

---

#### 过滤（Filtering） {#filtering}

可以通过[装饰器模式（Decorator Pattern）](https://refactoring.guru/design-patterns/decorator)包装 Processor 来实现过滤。例如，以下示例展示了如何基于 Severity 进行过滤：

```go
import (
	"context"

	"go.opentelemetry.io/otel/log"
	sdklog "go.opentelemetry.io/otel/sdk/log"
)

// SeverityProcessor filters out log records with severity below the given threshold.
type SeverityProcessor struct {
	sdklog.Processor
	Min log.Severity
}

// OnEmit passes ctx and record to the wrapped sdklog.Processor
// if the record's severity is greater than or equal to p.Min.
// Otherwise, the record is dropped (the wrapped processor is not invoked).
func (p *SeverityProcessor) OnEmit(ctx context.Context, record *sdklog.Record) error {
	if record.Severity() < p.Min {
		return nil
	}
	return p.Processor.OnEmit(ctx, record)
}

// Enabled returns false if the severity is lower than p.Min.
func (p *SeverityProcessor) Enabled(ctx context.Context, param sdklog.EnabledParameters) bool {
	if param.Severity < p.Min {
		return false
	}
	if fp, ok := p.Processor.(sdklog.FilterProcessor); ok {
		// The wrapped processor is also a filtering processor.
		return p.Processor.Enabled(ctx, param)
	}
	return true
}
```

> **注意**：如前所述，上述示例仅用于说明目的。Go 开发者可以直接使用
> [`go.opentelemetry.io/contrib/processors/minsev`](https://pkg.go.dev/go.opentelemetry.io/contrib/processors/minsev)
> 模块。

---

#### 隔离（Isolating） {#isolating}

可以通过[组合模式（Composite Pattern）](https://refactoring.guru/design-patterns/composite)组合 Processor 来实现处理管道的隔离。以下示例展示了一个隔离型 Processor，确保每个 Processor 都操作 log record 的副本：

```go
import (
	"context"
	"errors"

	"go.opentelemetry.io/otel/sdk/log"
)

// IsolatedProcessor composes multiple processors so that they are isolated.
type IsolatedProcessor struct {
	Processors []log.Processor
}

// OnEmit passes ctx and a clone of record to the each wrapped sdklog.Processor.
func (p *IsolatedProcessor) OnEmit(ctx context.Context, record *log.Record) error {
	var rErr error
	r := record.Clone()
	for _, proc := range p.Processors {
		if err := proc.OnEmit(ctx, &r); err != nil {
			rErr = errors.Join(rErr, err)
		}
	}
	return rErr
}

// Enabled honors Enabled of the wrapped processors.
func (p *IsolatedProcessor) Enabled(ctx context.Context, param sdklog.EnabledParameters) bool  {
	fltrProcessors := make([]sdklog.FilterProcessor, len(p.Processors))
	for i, proc := range p.Processors {
		fp, ok := proc.(sdklog.FilterProcessor)
		if !ok {
			// Processor not implementing Enabled.
			// We assume it will be processed.
			return true
		}
		fltrProcessors[i] = fp
	}

	for _, proc := range fltrProcessors {
		if proc.Enabled(ctx, param) {
			// At least one Processor will process the Record.
			return true
		}
	}
	// No processor will process the record.
	return false
}
```

---

#### 路由（Routing） {#routing}

通过以不同方式组合 Processor，可以实现路由（routing）或扇出（fan-out）等额外能力。以下示例展示了一个将 event record 与 log record 分别路由的 Processor：

```go
import (
	"context"

	"go.opentelemetry.io/otel/sdk/log"
)

// LogEventRouteProcessor routes log records and event records separately.
type LogEventRouteProcessor struct {
	LogProcessor   log.Processor
	EventProcessor log.Processor
}

// OnEmit calls EventProcessor if the record has a non-empty event name.
// Otherwise, it calls LogProcessor.
func (p *LogEventRouteProcessor) OnEmit(ctx context.Context, record *log.Record) error {
	if record.EventName() != "" {
		return p.EventProcessor.OnEmit(ctx, record)
	}
	return p.LogProcessor.OnEmit(ctx, record)
}

// Enabled honors Enabled of the wrapped processors.
func (p *LogEventRouteProcessor) Enabled(ctx context.Context, param sdklog.EnabledParameters) bool  {
	fp1, ok := p.EventProcessor.(sdklog.FilterProcessor)
	if !ok {
		// Processor not implementing Enabled.
		return true
	}
	fp2, ok := p.LogProcessor.(sdklog.FilterProcessor)
	if !ok {
		// Processor not implementing Enabled.
		return true
	}

	if fp1.Enabled(ctx, param) {
		return true
	}
	if fp2.Enabled(ctx, param) {
		return true
	}
	// No processor will process the record.
	return false
}
```

---

#### 配置（Setup） {#setup}

以下示例使用上面描述的所有 Processor 来配置完整的日志处理流程：

- Severity 不低于 `Info` 的 **event record** 通过 OTLP 导出。
- Event record 中的 token 属性值会被脱敏（redacted）。
- Severity 不低于 `Debug` 的**非 event log record** 同步发送到 stdout。

```go
import (
	"context"

	"go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp"
	"go.opentelemetry.io/otel/exporters/stdout/stdoutlog"
	"go.opentelemetry.io/otel/log"
	sdklog "go.opentelemetry.io/otel/sdk/log"
)

// NewLoggerProvider creates a new logger provider.
// - Event records with severity not lower than Info are exported via OTLP.
// - Event records have token attributes redacted.
// - Non-event log records with severity not lower than Debug are synchronously emitted to stdout.
func NewLoggerProvider() (*sdklog.LoggerProvider, error) {
	// Events processing setup.
	otlpExp, err := otlploghttp.New(context.Background())
	if err != nil {
		return nil, err
	}
	evtProc := &SeverityProcessor{
		// This processing is isolated so that there is no chance
		// that log records send to stdout have their token attributes redacted.
		Processor: &IsolatedProcessor{
			Processors: []sdklog.Processor{
				&RedactTokensProcessor{},
				sdklog.NewBatchProcessor(otlpExp),
			},
		},
		Min: log.SeverityInfo,
	}

	// Logs processing setup.
	stdoutExp, err := stdoutlog.New()
	if err != nil {
		return nil, err
	}
	logProc := &SeverityProcessor{
		Processor: sdklog.NewSimpleProcessor(stdoutExp),
		Min:       log.SeverityDebug,
	}

	// Create logs provider with log/event routing.
	provider := sdklog.NewLoggerProvider(
		sdklog.WithProcessor(&LogEventRouteProcessor{
			LogProcessor:   logProc,
			EventProcessor: evtProc,
		}),
	)
	return provider, nil
}
```

---

## 参考资料

- [OTEP0150 Logging Library SDK Prototype Specification](../../oteps/logs/0150-logging-library-sdk.md)
