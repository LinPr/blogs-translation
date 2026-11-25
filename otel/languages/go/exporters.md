# Go Exporter 配置

> 原文: https://opentelemetry.io/docs/languages/go/exporters/

本文介绍如何在 Go 应用程序中配置导出器（Exporter），将遥测数据（追踪、指标、日志）发送到 Jaeger、Zipkin、Prometheus 或特定厂商的后端。

---

## 目录

- [自动配置（通过环境变量）](#自动配置通过环境变量)
- [控制台导出器（开发/调试）](#控制台导出器开发调试)
- [OTLP 导出器](#otlp-导出器)
  - [追踪（Traces）](#追踪traces)
  - [指标（Metrics）](#指标metrics)
  - [日志（Logs，实验性）](#日志logs实验性)
- [Prometheus（实验性）](#prometheus实验性)
- [其他导出器](#其他导出器)
- [OTLP 导出器环境变量](#otlp-导出器环境变量)

---

## 自动配置（通过环境变量）

`go.opentelemetry.io/contrib/exporters/autoexport` 包允许在运行时通过标准环境变量配置导出器，无需修改代码。

> **注意**
>
> 标准 OTLP 包已经支持读取 `OTEL_EXPORTER_OTLP_ENDPOINT`、请求头（headers）、超时（timeout）、压缩（compression）等环境变量。`autoexport` 包在此基础上增加了**导出器选择器变量**的支持，用于决定使用哪个具体实现。
>
> 这种设计有意将选择器逻辑与传输配置分离，以保持较小的二进制体积——除非明确导入，否则不会捆绑 gRPC 等导出器依赖。
>
> **`OTEL_SDK_DISABLED` 目前不受 Go SDK 支持。**

### 支持的选择器变量

| 函数 | 环境变量 | 用途 | 支持的值 |
|---|---|---|---|
| `NewSpanExporter` | `OTEL_TRACES_EXPORTER` | 追踪导出器 | `otlp`（默认）、`none` |
| `NewMetricReader` | `OTEL_METRICS_EXPORTER` | 指标读取器 | `otlp`（默认）、`none`、`prometheus` |
| `NewLogExporter` | `OTEL_LOGS_EXPORTER` | 日志导出器 | `otlp`（默认）、`none` |

### 使用示例

```go
import (
	"context"

	"go.opentelemetry.io/contrib/exporters/autoexport"
	sdkmetric "go.opentelemetry.io/otel/sdk/metric"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
)

func main() {
	ctx := context.Background()

	spanExporter, err := autoexport.NewSpanExporter(ctx)
	if err != nil {
		// handle error
	}

	tracerProvider := sdktrace.NewTracerProvider(
		sdktrace.WithBatcher(spanExporter),
	)

	metricReader, err := autoexport.NewMetricReader(ctx)
	if err != nil {
		// handle error
	}

	meterProvider := sdkmetric.NewMeterProvider(
		sdkmetric.WithReader(metricReader),
	)
}
```

### API 参考

| 函数签名 | 说明 |
|---|---|
| `autoexport.NewSpanExporter(ctx context.Context)` | 创建追踪 Span 导出器，返回 `(SpanExporter, error)` |
| `autoexport.NewMetricReader(ctx context.Context)` | 创建指标读取器，返回 `(MetricReader, error)` |
| `autoexport.NewLogExporter(ctx context.Context)` | 创建日志导出器，返回 `(LogExporter, error)` |

---

## 控制台导出器（开发/调试）

控制台导出器将遥测数据输出到标准输出（stdout），适用于本地开发和调试场景。

| 信号类型 | 包路径 | 状态 |
|---|---|---|
| 追踪（Traces） | `go.opentelemetry.io/otel/exporters/stdout/stdouttrace` | 稳定 |
| 指标（Metrics） | `go.opentelemetry.io/otel/exporters/stdout/stdoutmetric` | 稳定 |
| 日志（Logs） | `go.opentelemetry.io/otel/exporters/stdout/stdoutlog` | 实验性 |

---

## OTLP 导出器

OTLP（OpenTelemetry Protocol）是推荐的生产环境导出格式。官方文档说明：

> OTLP 是专为 OpenTelemetry 数据模型设计的，能够**无损地**传输 OTel 数据。

每种信号类型均支持两种传输协议：

- **HTTP**：使用二进制 Protobuf 编码
- **gRPC**：使用 gRPC 传输

### 信号与包对照表

| 信号类型 | HTTP 包 | gRPC 包 |
|---|---|---|
| 追踪（Traces） | `go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp` | `go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc` |
| 指标（Metrics） | `go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetrichttp` | `go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetricgrpc` |
| 日志（Logs，实验性） | `go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp` | `go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploggrpc` |

### 追踪（Traces）

#### 后端：Jaeger

Jaeger v1.35.0 及以上版本原生支持 OTLP 协议，可以直接接收 OTLP 数据，无需额外转换。

**使用 Docker 快速启动 Jaeger：**

```shell
docker run -d --name jaeger \
  -e COLLECTOR_OTLP_ENABLED=true \
  -p 16686:16686 \
  -p 4317:4317 \
  -p 4318:4318 \
  jaegertracing/all-in-one:latest
```

端口说明：

| 端口 | 用途 |
|---|---|
| `16686` | Jaeger UI（Web 界面） |
| `4317` | OTLP gRPC 接收端口 |
| `4318` | OTLP HTTP 接收端口 |

启动后，访问 `http://localhost:16686` 即可查看 Jaeger UI。

**相关包：**

- HTTP 传输：`go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp`
- gRPC 传输：`go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc`

#### 后端：Zipkin

Zipkin 同样可通过 OTLP 或其原生协议接收追踪数据。可参考 [Go 的导出器列表](https://opentelemetry.io/ecosystem/registry/?language=go&component=exporter) 获取更多信息。

### 指标（Metrics）

**相关包：**

- HTTP 传输：`go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetrichttp`
- gRPC 传输：`go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetricgrpc`

指标数据可通过上述包发送至支持 OTLP 的后端，如 OpenTelemetry Collector。

### 日志（Logs，实验性）

> **警告：** 日志 OTLP 导出器目前处于**实验性**状态，API 可能发生变更。

**相关包：**

- HTTP 传输：`go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp`
- gRPC 传输：`go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploggrpc`

---

## Prometheus（实验性）

`go.opentelemetry.io/otel/exporters/prometheus` 包为 Go 应用程序提供 Prometheus 指标抓取端点支持。

工作原理：该导出器暴露一个 HTTP 端点，供 Prometheus 主动拉取（pull）指标数据，而非主动推送（push）。

> **注意：** Prometheus 导出器目前处于**实验性**状态。

**包路径：**

```
go.opentelemetry.io/otel/exporters/prometheus
```

完整的使用示例可在 [opentelemetry-go-contrib 仓库](https://github.com/open-telemetry/opentelemetry-go-contrib) 中找到。

当通过 `autoexport` 包使用时，设置以下环境变量即可启用 Prometheus 指标导出：

```shell
export OTEL_METRICS_EXPORTER=prometheus
```

---

## 其他导出器

除上述导出器外，OpenTelemetry Go 生态系统还支持多种厂商特定的导出器。完整列表请参考 [Go 导出器注册表](https://opentelemetry.io/ecosystem/registry/?language=go&component=exporter)。

---

## OTLP 导出器环境变量

标准 OTLP 包会自动读取以下环境变量进行配置：

| 环境变量 | 说明 | 示例值 |
|---|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | OTLP 接收端点 URL | `http://localhost:4318` |
| `OTEL_EXPORTER_OTLP_HEADERS` | 请求头（如鉴权 token） | `Authorization=Bearer token` |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | 请求超时时间 | `10s` |
| `OTEL_EXPORTER_OTLP_COMPRESSION` | 压缩方式 | `gzip` |
| `OTEL_TRACES_EXPORTER` | 追踪导出器选择器 | `otlp`、`none` |
| `OTEL_METRICS_EXPORTER` | 指标导出器选择器 | `otlp`、`none`、`prometheus` |
| `OTEL_LOGS_EXPORTER` | 日志导出器选择器 | `otlp`、`none` |

> **注意：** `OTEL_SDK_DISABLED` 目前不受 Go SDK 支持。

更多关于 OTLP 导出器环境变量的详细说明，请参阅 [OpenTelemetry 规范合规矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md)。

---

## 所有导出器包汇总

| 类别 | 包路径 |
|---|---|
| 自动配置 | `go.opentelemetry.io/contrib/exporters/autoexport` |
| 追踪 SDK | `go.opentelemetry.io/otel/sdk/trace` |
| 指标 SDK | `go.opentelemetry.io/otel/sdk/metric` |
| 控制台追踪 | `go.opentelemetry.io/otel/exporters/stdout/stdouttrace` |
| 控制台指标 | `go.opentelemetry.io/otel/exporters/stdout/stdoutmetric` |
| 控制台日志（实验性） | `go.opentelemetry.io/otel/exporters/stdout/stdoutlog` |
| OTLP 追踪 HTTP | `go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp` |
| OTLP 追踪 gRPC | `go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc` |
| OTLP 指标 HTTP | `go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetrichttp` |
| OTLP 指标 gRPC | `go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetricgrpc` |
| OTLP 日志 HTTP（实验性） | `go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp` |
| OTLP 日志 gRPC（实验性） | `go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploggrpc` |
| Prometheus（实验性） | `go.opentelemetry.io/otel/exporters/prometheus` |
