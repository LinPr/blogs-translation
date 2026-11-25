# Go 手动插桩

> 原文: https://opentelemetry.io/docs/languages/go/instrumentation/

本页介绍如何使用 OpenTelemetry SDK 和 API 直接向 Go 应用程序添加可观测性代码。

---

## 设置理念

- **应用程序**：同时使用 SDK（初始化 OTel）和 API（对代码进行插桩）。
- **库**：仅安装 API 包。库只有在嵌入到已配置 SDK 的应用程序中时才会发出遥测数据。

---

## 链路追踪（Traces）

### Tracer 初始化

安装所需包：

```sh
go get go.opentelemetry.io/otel \
  go.opentelemetry.io/otel/trace \
  go.opentelemetry.io/otel/sdk
```

引导模式——创建一个导出器，使用描述服务的 resource 构建 `TracerProvider`，将其注册为全局提供者，然后获取一个 `tracer`：

```go
var tracer trace.Tracer

func newTracerProvider(exp sdktrace.SpanExporter) *sdktrace.TracerProvider {
    r, err := resource.Merge(
        resource.Default(),
        resource.NewWithAttributes(
            semconv.SchemaURL,
            semconv.ServiceName("ExampleService"),
        ),
    )
    if err != nil { panic(err) }
    return sdktrace.NewTracerProvider(
        sdktrace.WithBatcher(exp),
        sdktrace.WithResource(r),
    )
}

func main() {
    ctx := context.Background()
    exp, err := newExporter(ctx)
    if err != nil { log.Fatalf("failed to initialize exporter: %v", err) }
    tp := newTracerProvider(exp)
    defer func() { _ = tp.Shutdown(ctx) }()
    otel.SetTracerProvider(tp)
    tracer = tp.Tracer("example.io/package/name")
}
```

> **警告**：将手动 Span 与基于 eBPF 的零代码插桩（例如 OBI）结合使用时，**不要**设置全局 Tracer Provider——请参阅 Auto SDK 文档。

### 创建 Span

```go
func httpHandler(w http.ResponseWriter, r *http.Request) {
    ctx, span := tracer.Start(r.Context(), "hello-span")
    defer span.End()
    // 在此处进行被追踪的工作
}
```

Go 使用 `context` 包来传递当前活动的 Span。启动一个 Span 会同时返回该 Span 和一个更新后的 context。Span 一旦结束，就变为不可变对象。

### 获取当前 Span

```go
ctx := context.TODO()
span := trace.SpanFromContext(ctx)
```

这在需要向已运行的 Span 中添加信息时非常有用。

### 嵌套 Span

将 context 向下传递——任何从已包含 Span 的 context 启动的新 Span 都会成为子 Span：

```go
func parentFunction(ctx context.Context) {
    ctx, parentSpan := tracer.Start(ctx, "parent")
    defer parentSpan.End()
    childFunction(ctx)
}

func childFunction(ctx context.Context) {
    ctx, childSpan := tracer.Start(ctx, "child")
    defer childSpan.End()
}
```

### Span 属性

可以在创建时或 Span 结束前的任何时刻设置属性：

```go
ctx, span = tracer.Start(ctx, "attributesAtCreation", trace.WithAttributes(attribute.String("hello", "world")))
span.SetAttributes(attribute.Bool("isTrue", true), attribute.String("stringAttr", "hi!"))

var myKey = attribute.Key("myCoolAttribute")
span.SetAttributes(myKey.String("a value"))
```

语义属性（HTTP 方法、状态码等）位于 `go.opentelemetry.io/otel/semconv/v1.40.0` 包中。

### 事件（Events）

事件是 Span 生命周期内带有时间戳的标记点：

```go
span.AddEvent("Acquiring lock")
mutex.Lock()
span.AddEvent("Got lock, doing work...")
span.AddEvent("Unlocking")
mutex.Unlock()

// 带属性的事件：
span.AddEvent("Cancelled wait due to external signal", trace.WithAttributes(attribute.Int("pid", 4328), attribute.String("signal", "SIGHUP")))
```

事件的时间戳以相对于 Span 开始时间的偏移量显示，便于读取已用时间。

### Span 状态

共有三种状态：`Unset`（默认——无错误）、`Ok`（明确成功）、`Error`：

```go
result, err := operationThatCouldFail()
if err != nil {
    span.SetStatus(codes.Error, "operationThatCouldFail failed")
}
```

### 记录错误

```go
if err != nil {
    span.SetStatus(codes.Error, "operationThatCouldFail failed")
    span.RecordError(err)
}
```

**注意**：`RecordError` **不会**自动设置 Span 状态——如果希望将 Span 标记为错误，必须单独调用 `SetStatus`。

### 上下文传播（Context Propagation）

注册一个传播器，以便跨进程边界传递追踪上下文：

```go
otel.SetTextMapPropagator(propagation.TraceContext{})
```

通过 `go.opentelemetry.io/contrib/propagators/b3` 也支持 B3 格式，以便与旧版追踪系统兼容。

---

## 指标（Metrics）

### 支持的仪器类型

| 仪器 | 类型 | 方向/用途 |
|---|---|---|
| Counter（计数器） | 同步 | 非负递增 |
| Async Counter（异步计数器） | 异步 | 非负递增 |
| Histogram（直方图） | 同步 | 任意统计值 |
| Gauge（仪表盘） | 同步 | 非累加值（如温度） |
| Async Gauge（异步仪表盘） | 异步 | 非累加值 |
| UpDownCounter（上下计数器） | 同步 | 递增 + 递减 |
| Async UpDownCounter（异步上下计数器） | 异步 | 递增 + 递减 |

### MeterProvider 初始化

安装所需包：

```sh
go get go.opentelemetry.io/otel \
  go.opentelemetry.io/otel/exporters/stdout/stdoutmetric \
  go.opentelemetry.io/otel/sdk \
  go.opentelemetry.io/otel/sdk/metric
```

```go
func newMeterProvider(res *resource.Resource) (*metric.MeterProvider, error) {
    metricExporter, err := stdoutmetric.New()
    if err != nil { return nil, err }
    meterProvider := metric.NewMeterProvider(
        metric.WithResource(res),
        metric.WithReader(metric.NewPeriodicReader(metricExporter,
            metric.WithInterval(3*time.Second))),
    )
    return meterProvider, nil
}
```

使用 `otel.SetMeterProvider(meterProvider)` 将其注册为全局提供者。如果不注册，指标会使用不生成任何内容的 no-op 实现。

### 获取 Meter

```go
var meter = otel.Meter("example.io/package/name")
```

### 同步 vs 异步

- **同步（Sync）**：测量在调用时发生；每次导出时进行聚合。
- **异步（Async）**：SDK 在每个导出周期调用已注册的回调函数；每个周期恰好产生一次测量值。

适合使用异步仪器的场景：测量代价较高、需要独立于请求流程发生、或没有已知时间戳。

### 性能优化

在计算开销较大的属性集之前，先检查 `Enabled`：

```go
if apiCounter.Enabled(ctx) {
    apiCounter.Add(ctx, 1, metric.WithAttributes(attributes...))
}
```

### Counter（计数器）

```go
apiCounter, err := meter.Int64Counter(
    "api.counter",
    metric.WithDescription("Number of API calls."),
    metric.WithUnit("{call}"),
)
// 在处理器中：
if apiCounter.Enabled(r.Context()) {
    apiCounter.Add(r.Context(), 1)
}
```

### UpDownCounter（上下计数器）

```go
itemsCounter, err = meter.Int64UpDownCounter(
    "items.counter",
    metric.WithDescription("Number of items."),
    metric.WithUnit("{item}"),
)
itemsCounter.Add(ctx, 1)   // 增加
itemsCounter.Add(ctx, -1)  // 减少
```

### Gauge（仪表盘）

```go
speedGauge, err = meter.Int64Gauge(
    "cpu.fan.speed",
    metric.WithDescription("Speed of CPU fan"),
    metric.WithUnit("RPM"),
)
speedGauge.Record(ctx, fanSpeed)
```

### Histogram（直方图）

```go
histogram, err := meter.Float64Histogram(
    "task.duration",
    metric.WithDescription("The duration of task execution."),
    metric.WithUnit("s"),
)
histogram.Record(r.Context(), duration.Seconds())
```

### Observable（异步）Counter

```go
meter.Float64ObservableCounter(
    "uptime",
    metric.WithDescription("The duration since the application started."),
    metric.WithUnit("s"),
    metric.WithFloat64Callback(func(_ context.Context, o metric.Float64Observer) error {
        o.Observe(float64(time.Since(start).Seconds()))
        return nil
    }),
)
```

### Observable UpDownCounter（多仪器回调）

```go
reg, err := meter.RegisterCallback(
    func(_ context.Context, o metric.Observer) error {
        stats := db.Stats()
        o.ObserveInt64(max, int64(stats.MaxOpenConnections))
        o.ObserveInt64(waitTime, int64(stats.WaitDuration))
        return nil
    }, max, waitTime,
)
```

### Observable Gauge（异步仪表盘）

```go
meter.Int64ObservableGauge(
    "memory.heap",
    metric.WithDescription("Memory usage of the allocated heap objects."),
    metric.WithUnit("By"),
    metric.WithInt64Callback(func(_ context.Context, o metric.Int64Observer) error {
        var m runtime.MemStats
        runtime.ReadMemStats(&m)
        o.Observe(int64(m.HeapAlloc))
        return nil
    }),
)
```

### 向指标添加属性

```go
apiCounter.Add(r.Context(), 1,
    metric.WithAttributes(semconv.HTTPResponseStatusCode(statusCode)))
```

可以使用 `WithAttributeSet` 或 `WithAttributes` 选项。

### 视图（Views）

视图允许你自定义哪些仪器被处理、重命名数据流、更改聚合方式或过滤属性。每个仪器都有一个默认视图；注册的视图会替换或追加到默认视图上。

**重命名数据流：**

```go
view := metric.NewView(
    metric.Instrument{Name: "latency", Scope: instrumentation.Scope{Name: "http", Version: "0.34.0"}},
    metric.Stream{Name: "request.latency"},
)
```

**切换为指数直方图：**

```go
view := metric.NewView(
    metric.Instrument{Name: "latency", Scope: instrumentation.Scope{Name: "http"}},
    metric.Stream{Aggregation: metric.AggregationBase2ExponentialHistogram{MaxSize: 160, MaxScale: 20}},
)
```

**丢弃一个仪器：**

```go
metric.Stream{Aggregation: metric.AggregationDrop{}}
```

**过滤属性：**

```go
metric.Stream{AttributeFilter: attribute.NewDenyKeysFilter("http.request.method")}
```

`Name` 字段支持通配符：`*` 匹配零个或多个字符，`?` 精确匹配一个字符。当 `NewView` 不够用时，可以使用完全自定义的 `View` 函数——在自定义视图函数中，必须手动复制 `Name`、`Description` 和 `Unit`。

---

## 日志（Logs）

OpenTelemetry 没有面向用户的日志 API。其设计依赖于桥接包，将现有的日志记录器（slog、logrus、zap、logr）连接到 OTel 生态系统中。

### 直接发送到收集器（实验性）

日志通过网络协议（如 OTLP）直接发送。设置更简单，无需转发组件，但会增加网络开销。

安装所需包：

```sh
go get go.opentelemetry.io/otel \
  go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp \
  go.opentelemetry.io/otel/sdk \
  go.opentelemetry.io/otel/sdk/log
```

LoggerProvider 设置：

```go
func newLoggerProvider(ctx context.Context, res *resource.Resource) (*log.LoggerProvider, error) {
    exporter, err := otlploghttp.New(ctx)
    if err != nil { return nil, err }
    processor := log.NewBatchProcessor(exporter)
    provider := log.NewLoggerProvider(
        log.WithResource(res),
        log.WithProcessor(processor),
    )
    return provider, nil
}
// 注册为全局：
global.SetLoggerProvider(loggerProvider)
```

然后附加一个日志桥接（参阅 OTel 注册表，查找各日志库对应的可用桥接）。

### 通过文件或标准输出

日志写入文件或标准输出；由独立的 Agent（如 FluentBit）读取、解析并转发。这种方式对应用程序开销更低，但需要将所有必要字段编码到日志输出中，并由转发 Agent 将数据映射到 OTel 日志数据模型。

---

## 后续步骤

配置一个导出器，将遥测数据发送到后端——请参阅 [Go 导出器页面](https://opentelemetry.io/docs/languages/go/exporters/)。
