# Python Exporter 配置

> 原文: https://opentelemetry.io/docs/languages/python/exporters/

## 概述

推荐的方式是在生产环境中将遥测数据发送到 OpenTelemetry Collector，再由 Collector 转发至可视化后端（如 Jaeger、Zipkin、Prometheus 或特定厂商的系统）。在所有导出器类型中，OTLP 导出器是首选，因为它能"无损地"传输 OTel 数据，并且得到大多数工具的支持。

---

## OTLP 导出器

OTLP（OpenTelemetry Protocol）是 OpenTelemetry 的原生协议，支持 Traces、Metrics 和 Logs 三种信号类型。

### 本地测试：Collector 配置

创建 `collector-config.yaml` 文件：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      exporters: [debug]
    logs:
      receivers: [otlp]
      exporters: [debug]
```

使用 Docker 运行 Collector：

```shell
docker run -p 4317:4317 -p 4318:4318 --rm \
  -v $(pwd)/collector-config.yaml:/etc/otelcol/config.yaml \
  otel/opentelemetry-collector
```

### 依赖安装

OTLP 导出器支持两种传输协议，根据需要选择安装：

```shell
# HTTP/protobuf 协议
pip install opentelemetry-exporter-otlp-proto-http

# gRPC 协议
pip install opentelemetry-exporter-otlp-proto-grpc
```

### 使用示例 — HTTP/Proto

```python
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry import metrics
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

# 定义资源，包含服务名称
resource = Resource.create(attributes={SERVICE_NAME: "your-service-name"})

# 配置 Traces
tracerProvider = TracerProvider(resource=resource)
processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="<traces-endpoint>/v1/traces"))
tracerProvider.add_span_processor(processor)
trace.set_tracer_provider(tracerProvider)

# 配置 Metrics
reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint="<traces-endpoint>/v1/metrics")
)
meterProvider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(meterProvider)
```

### 使用示例 — gRPC

gRPC 版本的结构与 HTTP/Proto 相同，区别在于导入路径来自 `opentelemetry.exporter.otlp.proto.grpc.*`，并通过 `endpoint` 参数指定 gRPC 端点地址（如 `endpoint="your-endpoint-here"` 或 `endpoint="localhost:5555"`）。

---

## Console 导出器

Console 导出器适用于本地调试，`ConsoleSpanExporter` 和 `ConsoleMetricExporter` 都包含在 `opentelemetry-sdk` 中，无需额外安装。

```python
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader, ConsoleMetricExporter

# 配置 Traces 输出到控制台
tracerProvider = TracerProvider(resource=resource)
tracerProvider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(tracerProvider)

# 配置 Metrics 输出到控制台
reader = PeriodicExportingMetricReader(ConsoleMetricExporter())
meterProvider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(meterProvider)
```

### Metrics 时间性（Temporality）

通过环境变量 `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` 控制，默认值为 `CUMULATIVE`。

| 选项值 | 说明 |
|---|---|
| `CUMULATIVE`（默认） | 所有指标均使用累积时间性 |
| `DELTA` | Counters 和 Histograms 使用 DELTA；UpDownCounters 保持 CUMULATIVE |
| `LOWMEMORY` | Counters 和 Histograms 使用 DELTA；可观察型 Counters 使用 CUMULATIVE |

若设置了无法识别的值，会记录警告日志并回退到 `CUMULATIVE`。

---

## Jaeger

Jaeger 原生支持 OTLP 协议。使用 Docker 运行 Jaeger：

```shell
docker run --rm \
  -e COLLECTOR_ZIPKIN_HOST_PORT=:9411 \
  -p 16686:16686 \
  -p 4317:4317 \
  -p 4318:4318 \
  -p 9411:9411 \
  jaegertracing/all-in-one:latest
```

端口说明：

| 端口 | 用途 |
|---|---|
| `16686` | Jaeger UI |
| `4317` | OTLP gRPC 接收端口 |
| `4318` | OTLP HTTP 接收端口 |
| `9411` | Zipkin 兼容接收端口 |

配置时，直接使用标准 OTLP 导出器，将端点指向 Jaeger 的 OTLP 接收地址即可。

---

## Prometheus

与 Prometheus 集成有两种方式：

1. **推荐方式**：启用 Prometheus 的 OTLP Receiver，使用标准 OTLP 导出器
2. **专用导出器方式**：使用 Prometheus 专用导出器，该导出器会启动一个 HTTP 服务器，在 Prometheus 抓取时将指标序列化为 Prometheus 文本格式

### 安装依赖

```shell
pip install opentelemetry-exporter-prometheus
```

### 使用示例

```python
from prometheus_client import start_http_server
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.sdk.metrics import MeterProvider

# 启动 Prometheus HTTP 服务器
start_http_server(port=9464, addr="localhost")

# 配置 Metrics
reader = PrometheusMetricReader()
provider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(provider)
```

指标暴露地址：`http://localhost:9464/metrics`

---

## Zipkin

使用 Docker 启动 Zipkin：

```shell
docker run --rm -d -p 9411:9411 --name zipkin openzipkin/zipkin
```

### 依赖安装

Zipkin 支持两种协议，根据需要选择：

```shell
# HTTP/protobuf 协议
pip install opentelemetry-exporter-zipkin-proto-http

# JSON/Thrift 协议
pip install opentelemetry-exporter-zipkin-json
```

### 使用示例

两种协议的配置方式相同，仅导入路径不同（`zipkin.proto.http` 或 `zipkin.json`）：

```python
from opentelemetry.exporter.zipkin.proto.http import ZipkinExporter

zipkin_exporter = ZipkinExporter(endpoint="http://localhost:9411/api/v2/spans")
provider = TracerProvider(resource=resource)
provider.add_span_processor(BatchSpanProcessor(zipkin_exporter))
trace.set_tracer_provider(provider)
```

---

## 自定义导出器

可以通过实现 `SpanExporter` 接口来开发自定义导出器，详细接口定义参见 OpenTelemetry Python API 参考文档。

---

## 批处理与简单处理

### BatchSpanProcessor（推荐）

推荐使用批处理方式，将 Span 批量发送，减少网络开销：

```python
from opentelemetry.sdk.trace.export import BatchSpanProcessor

processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="your-endpoint-here"))
tracerProvider.add_span_processor(processor)
```

### SimpleSpanProcessor

如需逐条发送（不批处理），可使用 `SimpleSpanProcessor`：

```python
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

processor = SimpleSpanProcessor(OTLPSpanExporter(endpoint="your-endpoint-here"))
tracerProvider.add_span_processor(processor)
```

`SimpleSpanProcessor` 每次只发送一个 Span，适用于调试场景，不推荐在生产环境使用。
