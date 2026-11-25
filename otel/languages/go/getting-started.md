# Go SDK 快速入门

> 原文: https://opentelemetry.io/docs/languages/go/getting-started/

本指南将引导您为一个基本的 `net/http` 服务添加 OpenTelemetry 遥测数据（追踪、指标和日志）。

> **注意：** 日志信号目前仍处于**实验性**阶段，未来版本可能引入破坏性变更。

---

## 前提条件

- Go 1.23 或更高版本

---

## 示例应用

我们将使用一个简单的骰子投掷 HTTP 服务作为基础应用，然后逐步为其添加 OpenTelemetry 遥测能力。

### 初始化项目

```sh
go mod init dice
```

### 初始应用代码（未插桩）

**main.go**

```go
package main

import (
	"context"
	"errors"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"time"
)

func main() {
	if err := run(); err != nil {
		log.Fatalln(err)
	}
}

func run() error {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	defer stop()

	srv := &http.Server{
		Addr:         ":8080",
		BaseContext:  func(net.Listener) context.Context { return ctx },
		ReadTimeout:  time.Second,
		WriteTimeout: 10 * time.Second,
		Handler:      newHTTPHandler(),
	}
	srvErr := make(chan error, 1)
	go func() {
		srvErr <- srv.ListenAndServe()
	}()

	select {
	case err = <-srvErr:
		return err
	case <-ctx.Done():
		stop()
	}

	err = srv.Shutdown(context.Background())
	return err
}

func newHTTPHandler() http.Handler {
	mux := http.NewServeMux()

	mux.Handle("/rolldice", http.HandlerFunc(rolldice))
	mux.Handle("/rolldice/{player}", http.HandlerFunc(rolldice))

	return mux
}
```

**rolldice.go**

```go
package main

import (
	"io"
	"log"
	"math/rand"
	"net/http"
	"strconv"
)

func rolldice(w http.ResponseWriter, r *http.Request) {
	roll := 1 + rand.Intn(6)

	var msg string
	if player := r.PathValue("player"); player != "" {
		msg = player + " is rolling the dice"
	} else {
		msg = "Anonymous player is rolling the dice"
	}
	log.Println(msg)

	resp := strconv.Itoa(roll) + "\n"
	if _, err := io.WriteString(w, resp); err != nil {
		log.Printf("Write failed: %v\n", err)
	}
}
```

### 运行初始应用

```sh
go run .
```

访问 `http://localhost:8080/rolldice` 或 `http://localhost:8080/rolldice/Alice` 可看到随机投骰结果（1-6）。

按 `Ctrl+C` 可优雅关闭服务。

---

## 添加 OpenTelemetry 插桩

### 第一步：初始化 OpenTelemetry SDK

创建 `otel.go` 文件，用于初始化 OpenTelemetry 管道。该文件负责设置三个 Provider（TracerProvider、MeterProvider、LoggerProvider）以及传播器（Propagator），并返回一个统一的 `shutdown` 清理函数。

**otel.go**

```go
package main

import (
	"context"
	"errors"
	"time"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/exporters/stdout/stdoutlog"
	"go.opentelemetry.io/otel/exporters/stdout/stdoutmetric"
	"go.opentelemetry.io/otel/exporters/stdout/stdouttrace"
	"go.opentelemetry.io/otel/log/global"
	"go.opentelemetry.io/otel/propagation"
	"go.opentelemetry.io/otel/sdk/log"
	"go.opentelemetry.io/otel/sdk/metric"
	"go.opentelemetry.io/otel/sdk/trace"
)

// setupOTelSDK 初始化 OpenTelemetry SDK，返回一个 shutdown 函数用于清理资源。
// 若初始化失败，返回的 shutdown 函数仍可安全调用。
func setupOTelSDK(ctx context.Context) (func(context.Context) error, error) {
	var shutdownFuncs []func(context.Context) error
	var err error

	// shutdown 依次调用所有已注册的 shutdown 函数，并合并错误
	shutdown := func(ctx context.Context) error {
		var err error
		for _, fn := range shutdownFuncs {
			err = errors.Join(err, fn(ctx))
		}
		shutdownFuncs = nil
		return err
	}

	// handleErr 在初始化出错时触发 shutdown，保证资源被释放
	handleErr := func(inErr error) {
		err = errors.Join(inErr, shutdown(ctx))
	}

	// 设置传播器
	prop := newPropagator()
	otel.SetTextMapPropagator(prop)

	// 设置 TracerProvider
	tracerProvider, err := newTracerProvider()
	if err != nil {
		handleErr(err)
		return shutdown, err
	}
	shutdownFuncs = append(shutdownFuncs, tracerProvider.Shutdown)
	otel.SetTracerProvider(tracerProvider)

	// 设置 MeterProvider
	meterProvider, err := newMeterProvider()
	if err != nil {
		handleErr(err)
		return shutdown, err
	}
	shutdownFuncs = append(shutdownFuncs, meterProvider.Shutdown)
	otel.SetMeterProvider(meterProvider)

	// 设置 LoggerProvider
	loggerProvider, err := newLoggerProvider()
	if err != nil {
		handleErr(err)
		return shutdown, err
	}
	shutdownFuncs = append(shutdownFuncs, loggerProvider.Shutdown)
	global.SetLoggerProvider(loggerProvider)

	return shutdown, err
}

func newPropagator() propagation.TextMapPropagator {
	return propagation.NewCompositeTextMapPropagator(
		propagation.TraceContext{},
		propagation.Baggage{},
	)
}

func newTracerProvider() (*trace.TracerProvider, error) {
	traceExporter, err := stdouttrace.New(stdouttrace.WithPrettyPrint())
	if err != nil {
		return nil, err
	}

	tracerProvider := trace.NewTracerProvider(
		trace.WithBatcher(traceExporter,
			// 默认批处理超时为 5s，此处缩短为 1s 以便演示
			trace.WithBatchTimeout(time.Second)),
	)
	return tracerProvider, nil
}

func newMeterProvider() (*metric.MeterProvider, error) {
	metricExporter, err := stdoutmetric.New(stdoutmetric.WithPrettyPrint())
	if err != nil {
		return nil, err
	}

	meterProvider := metric.NewMeterProvider(
		metric.WithReader(metric.NewPeriodicReader(metricExporter,
			// 默认导出间隔为 1m，此处缩短为 3s 以便演示
			metric.WithInterval(3*time.Second))),
	)
	return meterProvider, nil
}

func newLoggerProvider() (*log.LoggerProvider, error) {
	logExporter, err := stdoutlog.New(stdoutlog.WithPrettyPrint())
	if err != nil {
		return nil, err
	}

	loggerProvider := log.NewLoggerProvider(
		log.WithProcessor(log.NewBatchProcessor(logExporter)),
	)
	return loggerProvider, nil
}
```

**关键说明：**

| 组件 | 说明 |
|---|---|
| `newPropagator()` | 使用 `TraceContext` 和 `Baggage` 组合传播器，用于跨进程传递追踪上下文 |
| `newTracerProvider()` | 使用 stdout 导出器，批处理超时 1s（演示用，默认 5s） |
| `newMeterProvider()` | 使用 stdout 导出器，周期读取间隔 3s（演示用，默认 1m） |
| `newLoggerProvider()` | 使用 stdout 导出器，批量处理器 |
| `shutdown` 函数 | 统一清理所有 Provider，使用 `errors.Join` 合并多个错误 |

---

### 第二步：在 HTTP 服务中集成 SDK

更新 `main.go`，在服务启动时初始化 OTel SDK，并用 `otelhttp.NewHandler` 包装 HTTP 路由器，以自动为所有请求生成 Span 和 HTTP 指标。

**main.go（已插桩）**

```go
package main

import (
	"context"
	"errors"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"time"

	"go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"
)

func main() {
	if err := run(); err != nil {
		log.Fatalln(err)
	}
}

func run() error {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	defer stop()

	// 初始化 OTel SDK，defer 保证程序退出时清理资源
	otelShutdown, err := setupOTelSDK(ctx)
	if err != nil {
		return err
	}
	defer func() {
		err = errors.Join(err, otelShutdown(context.Background()))
	}()

	srv := &http.Server{
		Addr:         ":8080",
		BaseContext:  func(net.Listener) context.Context { return ctx },
		ReadTimeout:  time.Second,
		WriteTimeout: 10 * time.Second,
		Handler:      newHTTPHandler(),
	}
	srvErr := make(chan error, 1)
	go func() {
		srvErr <- srv.ListenAndServe()
	}()

	select {
	case err = <-srvErr:
		return err
	case <-ctx.Done():
		stop()
	}

	err = srv.Shutdown(context.Background())
	return err
}

func newHTTPHandler() http.Handler {
	mux := http.NewServeMux()

	mux.Handle("/rolldice", http.HandlerFunc(rolldice))
	mux.Handle("/rolldice/{player}", http.HandlerFunc(rolldice))

	// 用 otelhttp.NewHandler 包装整个 mux，
	// 为所有请求自动添加 HTTP 服务端追踪和指标
	handler := otelhttp.NewHandler(mux, "/")
	return handler
}
```

`otelhttp.NewHandler` 会自动为每个 HTTP 请求创建父 Span，并采集以下指标：
- `http.server.request.duration`（请求耗时直方图）
- `http.server.request.body.size`（请求体大小直方图）
- `http.server.response.body.size`（响应体大小直方图）

---

### 第三步：添加自定义手动插桩

更新 `rolldice.go`，添加自定义 Span、指标计数器和结构化日志。

**rolldice.go（已插桩）**

```go
package main

import (
	"io"
	"math/rand"
	"net/http"
	"strconv"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/metric"

	"go.opentelemetry.io/contrib/bridges/otelslog"
)

// name 为该 instrumentation library 的标识符，通常使用包或模块路径
const name = "go.opentelemetry.io/contrib/examples/dice"

var (
	tracer  = otel.Tracer(name)
	meter   = otel.Meter(name)
	logger  = otelslog.NewLogger(name)
	rollCnt metric.Int64Counter
)

func init() {
	var err error
	rollCnt, err = meter.Int64Counter("dice.rolls",
		metric.WithDescription("The number of rolls by roll value"),
		metric.WithUnit("{roll}"))
	if err != nil {
		panic(err)
	}
}

func rolldice(w http.ResponseWriter, r *http.Request) {
	// 创建子 Span，名称为 "roll"
	ctx, span := tracer.Start(r.Context(), "roll")
	defer span.End()

	roll := 1 + rand.Intn(6)

	var msg string
	if player := r.PathValue("player"); player != "" {
		msg = player + " is rolling the dice"
	} else {
		msg = "Anonymous player is rolling the dice"
	}
	// 发出结构化日志，自动关联当前 TraceID 和 SpanID
	logger.InfoContext(ctx, msg, "result", roll)

	rollValueAttr := attribute.Int("roll.value", roll)
	// 在 Span 上设置属性
	span.SetAttributes(rollValueAttr)
	// 增加指标计数器，并附加 roll.value 属性
	rollCnt.Add(ctx, 1, metric.WithAttributes(rollValueAttr))

	resp := strconv.Itoa(roll) + "\n"
	if _, err := io.WriteString(w, resp); err != nil {
		logger.ErrorContext(ctx, "Write failed", "error", err)
	}
}
```

**自定义插桩关键点：**

| 组件 | API | 说明 |
|---|---|---|
| Tracer | `otel.Tracer(name)` | 获取全局 TracerProvider 中的 Tracer |
| Meter | `otel.Meter(name)` | 获取全局 MeterProvider 中的 Meter |
| Logger | `otelslog.NewLogger(name)` | 获取与 OTel 集成的结构化日志记录器 |
| 自定义 Span | `tracer.Start(ctx, "roll")` | 在 otelhttp 父 Span 下创建子 Span |
| 指标计数器 | `meter.Int64Counter(...)` | 定义 `dice.rolls` 计数器，单位 `{roll}` |
| 结构化日志 | `logger.InfoContext(ctx, ...)` | 日志条目自动携带 TraceID 和 SpanID |
| Span 属性 | `span.SetAttributes(...)` | 在 Span 上记录 `roll.value` 属性 |

---

### 第四步：安装依赖并运行

**安装依赖**

```sh
go mod tidy
```

`go mod tidy` 会自动解析以下依赖包：

```
go.opentelemetry.io/otel
go.opentelemetry.io/otel/exporters/stdout/stdouttrace
go.opentelemetry.io/otel/exporters/stdout/stdoutmetric
go.opentelemetry.io/otel/exporters/stdout/stdoutlog
go.opentelemetry.io/otel/sdk/trace
go.opentelemetry.io/otel/sdk/metric
go.opentelemetry.io/otel/sdk/log
go.opentelemetry.io/otel/propagation
go.opentelemetry.io/otel/log/global
go.opentelemetry.io/otel/attribute
go.opentelemetry.io/otel/metric
go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp
go.opentelemetry.io/contrib/bridges/otelslog
```

**设置资源属性并运行**

```sh
export OTEL_RESOURCE_ATTRIBUTES="service.name=dice,service.version=0.1.0"
go run .
```

**发送测试请求**

在另一个终端执行：

```sh
curl http://localhost:8080/rolldice/Alice
```

---

## 观察输出

### 追踪（Traces）

每次请求会产生**两个 Span**，以 JSON 格式打印到 stdout：

1. **子 Span `"roll"`**（手动创建）：由 `tracer.Start(r.Context(), "roll")` 创建，包含 `roll.value` 属性。

2. **父 Span `"/"`**（otelhttp 自动创建）：SpanKind 为 `Server`，包含 HTTP 相关属性，并携带资源属性（如 `service.name: "dice"`、`service.version: "0.1.0"`、`telemetry.sdk.version: "1.39.0"` 等）。

两个 Span 共享同一 `TraceID`，通过 `ParentSpanID` 关联。

**示例 Span 输出（子 Span）：**

```json
{
  "Name": "roll",
  "SpanContext": {
    "TraceID": "...",
    "SpanID": "...",
    "TraceFlags": "01"
  },
  "Parent": {
    "TraceID": "...",
    "SpanID": "...",
    "IsRemote": false
  },
  "SpanKind": 1,
  "Attributes": [
    {
      "Key": "roll.value",
      "Value": { "Type": "INT64", "Value": 3 }
    }
  ],
  "Resource": [
    { "Key": "service.name", "Value": { "Type": "STRING", "Value": "dice" } },
    { "Key": "service.version", "Value": { "Type": "STRING", "Value": "0.1.0" } },
    { "Key": "telemetry.sdk.language", "Value": { "Type": "STRING", "Value": "go" } }
  ]
}
```

### 日志（Logs）

每次请求产生一条结构化日志，自动关联到当前 Span：

```json
{
  "Timestamp": "...",
  "ObservedTimestamp": "...",
  "Severity": 9,
  "SeverityText": "INFO",
  "Body": { "Type": "STRING", "Value": "Alice is rolling the dice" },
  "Attributes": [
    { "Key": "result", "Value": { "Type": "INT64", "Value": 3 } }
  ],
  "TraceID": "...",
  "SpanID": "...",
  "Resource": [
    { "Key": "service.name", "Value": { "Type": "STRING", "Value": "dice" } }
  ]
}
```

日志条目包含 `TraceID` 和 `SpanID`，可与追踪数据进行关联分析。

### 指标（Metrics）

指标每隔 3 秒导出一次。发送多次请求后可看到：

**`dice.rolls` 计数器**（自定义指标，按 `roll.value` 分组统计）：

```json
{
  "Name": "dice.rolls",
  "Description": "The number of rolls by roll value",
  "Unit": "{roll}",
  "Data": {
    "DataPoints": [
      {
        "Attributes": [{ "Key": "roll.value", "Value": { "Type": "INT64", "Value": 1 } }],
        "Value": 2
      },
      {
        "Attributes": [{ "Key": "roll.value", "Value": { "Type": "INT64", "Value": 5 } }],
        "Value": 1
      }
    ],
    "Temporality": "CumulativeTemporality"
  }
}
```

**otelhttp 自动采集的 HTTP 服务端指标（直方图）：**

| 指标名称 | 说明 |
|---|---|
| `http.server.request.duration` | 请求处理耗时 |
| `http.server.request.body.size` | 请求体字节大小 |
| `http.server.response.body.size` | 响应体字节大小 |

所有指标使用**累积时间性**（CumulativeTemporality）。

---

## 生产环境建议

### 使用 autoexport 包替换 stdout 导出器

上述示例使用 stdout 导出器仅适合演示。生产环境中，推荐使用 `autoexport` 包，通过环境变量配置导出后端，无需修改代码：

```sh
export OTEL_TRACES_EXPORTER=otlp
export OTEL_METRICS_EXPORTER=otlp
export OTEL_EXPORTER_OTLP_ENDPOINT=http://your-collector:4318
```

`autoexport` 包会根据这些环境变量自动选择并初始化对应的 Exporter。

### 按需启用信号

三个 Provider（TracerProvider、MeterProvider、LoggerProvider）相互独立。如果只需要其中一种遥测信号，可以安全地省略其他 Provider 的初始化代码，不会影响整体功能。

### 资源属性配置

通过 `OTEL_RESOURCE_ATTRIBUTES` 环境变量可以灵活设置服务元数据，无需修改代码：

```sh
export OTEL_RESOURCE_ATTRIBUTES="service.name=my-service,service.version=1.2.3,deployment.environment=production"
```

---

## 关键包路径汇总

| 包路径 | 用途 |
|---|---|
| `go.opentelemetry.io/otel` | 核心 API（全局 Tracer/Meter/Propagator） |
| `go.opentelemetry.io/otel/sdk/trace` | TracerProvider SDK 实现 |
| `go.opentelemetry.io/otel/sdk/metric` | MeterProvider SDK 实现 |
| `go.opentelemetry.io/otel/sdk/log` | LoggerProvider SDK 实现（实验性） |
| `go.opentelemetry.io/otel/exporters/stdout/stdouttrace` | 追踪 stdout 导出器（演示用） |
| `go.opentelemetry.io/otel/exporters/stdout/stdoutmetric` | 指标 stdout 导出器（演示用） |
| `go.opentelemetry.io/otel/exporters/stdout/stdoutlog` | 日志 stdout 导出器（演示用） |
| `go.opentelemetry.io/otel/propagation` | 上下文传播（TraceContext + Baggage） |
| `go.opentelemetry.io/otel/log/global` | 全局 LoggerProvider 管理 |
| `go.opentelemetry.io/otel/attribute` | Span 属性类型定义 |
| `go.opentelemetry.io/otel/metric` | 指标 API（Counter、Histogram 等） |
| `go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp` | net/http 自动插桩库 |
| `go.opentelemetry.io/contrib/bridges/otelslog` | slog 与 OTel 日志的桥接库 |

---

## 下一步

- 阅读[手动插桩文档](https://opentelemetry.io/docs/languages/go/instrumentation/)，了解更多自定义追踪、指标和日志的方式
- 参考[导出器配置指南](https://opentelemetry.io/docs/languages/go/exporters/)，将遥测数据发送到 Jaeger、Prometheus、OTLP 等后端
- 探索 [OpenTelemetry Demo](https://opentelemetry.io/docs/demo/)，其中包含基于 Go 实现的 Checkout Service、Product Catalog Service 和 Accounting Service 等真实案例
