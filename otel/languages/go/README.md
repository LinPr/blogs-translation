# Go SDK 概览

> 原文: https://opentelemetry.io/docs/languages/go/

OpenTelemetry Go SDK 为 Go 应用程序提供链路追踪（Traces）、指标（Metrics）和日志（Logs）的语言特定遥测仪表化能力。

## 信号稳定性状态

| 信号类型 | 状态 |
|----------|------|
| 链路追踪（Traces） | 稳定（Stable） |
| 指标（Metrics） | 稳定（Stable） |
| 日志（Logs） | Beta |

## 主要资源

- **快速入门**：Getting Started
- **手动仪表化**：Manual Instrumentation
- **使用仪表化库**：Using Instrumentation Libraries
- **导出器**：Exporters
- **资源**：Resources
- **采样**：Sampling
- **API 参考**：API Reference
- **示例**：Examples
- **组件注册表**：Registry

贡献库仓库地址：`github.com/open-telemetry/opentelemetry-go-contrib`

最新版本追踪：`github.com/open-telemetry/opentelemetry-go/releases`

---

## 快速入门

本指南演示如何为 Go `net/http` 应用添加 OpenTelemetry 仪表化，涵盖链路追踪、指标和日志三种信号。

### 初始化流程

1. 初始化 Go 模块，创建带有 `/rolldice` 端点的基础 HTTP 服务器
2. 创建 `otel.go` 文件，引导 SDK 初始化——设置 trace、meter 和 logger provider，使用 stdout 导出器，并配置 TraceContext 和 Baggage 的复合传播器
3. 使用 `otelhttp.NewHandler` 包装 mux，实现自动 HTTP 仪表化
4. 在处理器内手动添加 span、属性和计数器

### 核心仪表化模式（rolldice.go）

```go
// 启动一个 span
ctx, span := tracer.Start(r.Context(), "roll")
defer span.End()

// 附加属性
span.SetAttributes(attribute.Int("roll.value", roll))

// 使用相同属性递增计数器，实现按值细分的指标
```

使用 `otelslog` 记录日志，日志记录会自动携带当前活跃的 TraceID/SpanID。

### 运行示例

```sh
go mod tidy
export OTEL_RESOURCE_ATTRIBUTES="service.name=dice,service.version=0.1.0"
go run .
```

每次请求会产生两个 span：一个来自 `otelhttp`（HTTP 层），一个手动创建的子 span（`roll`）。指标默认每 3 秒刷新一次，显示按掷骰值细分的 `dice.rolls` 以及 HTTP 服务器指标（`duration`、`request.body.size`、`response.body.size`）。

> 注意：日志信号目前仍处于实验阶段。建议使用 `autoexport` 包，通过环境变量配置导出器，而不是硬编码 stdout 导出器。

---

## 手动仪表化

OpenTelemetry Go 手动仪表化涵盖三种信号类型：链路追踪（Traces）、指标（Metrics）和日志（Logs）。

### 链路追踪（Traces）

在创建 span 之前，需要先初始化 tracer provider 和导出器。初始化完成后，启动 span 的方式如下：

```go
ctx, span := tracer.Start(r.Context(), "hello-span")
defer span.End()
```

通过在函数间传递 context，可以构建嵌套的 span 层级结构。可以为 span 添加属性、事件、状态码和记录错误信息。

#### 跨进程分布式追踪

对于跨进程的分布式追踪，需要注册传播器：

```go
otel.SetTextMapPropagator(propagation.TraceContext{})
```

### 指标（Metrics）

必须先初始化 `MeterProvider`；如果没有初始化，API 将静默地执行空操作（no-op）。

#### 七种仪表类型

| 类型 | 分类 |
|------|------|
| Counter（计数器） | 同步 |
| UpDownCounter（上下计数器） | 同步 |
| Gauge（仪表盘） | 同步 |
| Histogram（直方图） | 同步 |
| Observable Counter（可观测计数器） | 异步 |
| Observable UpDownCounter（可观测上下计数器） | 异步 |
| Observable Gauge（可观测仪表盘） | 异步 |

同步仪表提供 `Enabled()` 方法检查，当没有活跃的 provider 时，可跳过开销较大的属性计算。

#### 视图（Views）

Views 允许你重塑输出——重命名、重新聚合、丢弃仪表，或过滤属性——使用支持通配符名称匹配（`*`、`?`）的 `metric.NewView()`，或完全自定义的 `View` 函数实现基于正则表达式的逻辑。

### 日志（Logs）

> OpenTelemetry 没有面向用户的日志 API。

存在两种工作流：

**方式一：直接发送到 Collector**
- 使用批处理器和 OTLP 导出器初始化 `LoggerProvider`
- 为现有的日志记录器（slog、zap、logrus 等）附加日志桥接器

**方式二：文件/stdout 输出**
- 正常写入日志；通过 FluentBit 等 sidecar 转发
- 开销更低，但需要在日志输出中编码所有必要字段

---

## 仪表化库

### 两种路径

**1. 原生集成的库**

如果一个库内置了 OTel 支持，只需添加 SDK 即可获取遥测数据。

> 注意：目前尚未发现任何 Go 库原生集成了 OpenTelemetry。

**2. 仪表化库**

对于没有内置支持的库，可以引入独立的仪表化包。这些包对目标库进行封装，自动生成 span 和指标，例如 `net/http` 的封装包可以在不手动编码的情况下，自动从 HTTP 流量创建 span 和指标。

### 安装方式

```sh
go get go.opentelemetry.io/contrib/instrumentation/{import-path}/otel{package-name}
```

然后按照该库的配置要求激活仪表化。

完整的可用包列表请访问：`opentelemetry.io/ecosystem/registry`，筛选 Go + instrumentation。

> 重要说明：仪表化库只处理框架/库层，无法深入到你自己的应用代码中。对于应用代码，需要在其基础上叠加自定义仪表化。

---

## 导出器

### 自动配置

通过 `autoexport` contrib 包，可以读取环境变量在运行时选择正确的导出器：

| 环境变量 | 说明 |
|----------|------|
| `OTEL_TRACES_EXPORTER` | 配置链路追踪导出器 |
| `OTEL_METRICS_EXPORTER` | 配置指标导出器 |
| `OTEL_LOGS_EXPORTER` | 配置日志导出器 |

支持的值：`otlp`（默认）、`none`，指标还支持 `prometheus`。

### 控制台导出器（Console Exporter）

输出到 stdout，适用于开发阶段。链路追踪、指标和日志各有独立的包（日志包目前为实验性）。

### OTLP 导出器

支持 HTTP 和 gRPC 两种传输方式，覆盖所有信号类型（traces、metrics、logs）。

> 这些导出器专为 OpenTelemetry 数据模型设计，在不丢失任何信息的情况下导出 OTel 数据。

### Prometheus 导出器

通过抓取端点（scrape endpoint）的方式支持 Prometheus，目前为实验性功能。

### 本地测试

在 Docker 中运行 Jaeger 并启用 OTLP：

```sh
# gRPC 端口：4317
# HTTP 端口：4318
```

> 设计说明：`autoexport` 包将选择器变量处理与核心 OTLP 包分离，目的是"通过不捆绑导出器依赖（如 gRPC）来保持更小的二进制体积，除非明确导入"。

---

## 采样（Sampling）

采样用于控制哪些 span 会被记录。通过 `WithSampler` 在 tracer provider 上配置采样器。

### 内置采样器

| 采样器 | 说明 |
|--------|------|
| `AlwaysSample` | 记录所有 span，适合开发环境 |
| `NeverSample` | 不记录任何 span，适合完全关闭采样 |
| `TraceIDRatioBased` | 概率采样，按给定比例采样 span |
| `ParentBased` | 继承父 span 的采样决策（装饰器模式） |

**默认值**：`ParentBased(AlwaysSample())`

生产环境推荐使用：`ParentBased` 包装 `TraceIDRatioBased`。

### 自定义采样器

自定义采样器需要实现两个方法：`ShouldSample` 和 `Description`。

关键规则：必须在每个 `SamplingResult` 中保留父 span 的 tracestate——否则会破坏分布式系统中的上下文传播。

```go
psc := trace.SpanContextFromContext(parameters.ParentContext)
// 然后在 SamplingResult 中传递 psc.TraceState()
```

### 重要注意事项

- `ShouldSample` 在每次 span 创建时同步调用——避免在其中执行网络请求或重计算
- 如果想要遵守上游的采样决策而非覆盖它，请用 `ParentBased` 包装自定义采样器

---

## 资源（Resources）

在 OpenTelemetry 中，**资源**代表产生遥测数据的实体——如服务名称、版本、Pod 或容器信息。资源在初始化时通过 `sdktrace.WithResource(res)` 附加到 tracer、meter 和 logger provider 上。

### 手动构建资源

使用语义约定构建资源：

```go
res := resource.NewWithAttributes(
    semconv.SchemaURL,
    semconv.ServiceNameKey.String("myService"),
    semconv.ServiceVersionKey.String("1.0.0"),
)
```

`semconv` 包提供标准化的属性名称，帮助后端"轻松发现相关属性并理解其含义"。

### 自动检测资源

资源也可以通过 `resource.Detector` 实现自动检测。`resource.New()` 函数接受一组检测器作为选项：

```go
res, err := resource.New(
    context.Background(),
    resource.WithFromEnv(),       // 从环境变量读取
    resource.WithTelemetrySDK(),  // SDK 信息
    resource.WithProcess(),       // 进程信息
    resource.WithOS(),            // 操作系统信息
    resource.WithContainer(),     // 容器信息
    resource.WithHost(),          // 主机信息
    resource.WithAttributes(attribute.String("foo", "bar")), // 自定义属性
)
```

### 错误处理

| 错误类型 | 处理方式 |
|----------|----------|
| `resource.ErrPartialResource` | 非致命错误，记录日志即可 |
| `resource.ErrSchemaURLConflict` | 非致命错误，记录日志即可 |
| 其他致命错误 | 使用 `log.Fatalln` 处理 |
