# Python SDK 概览

> 原文: https://opentelemetry.io/docs/languages/python/

OpenTelemetry Python 为 Python 应用提供特定语言的可观测性插桩能力，涵盖链路追踪（Traces）、指标（Metrics）和日志（Logs）三大信号。

---

## 信号状态

| 信号 | 状态 |
|------|------|
| Traces（链路追踪） | 稳定（Stable） |
| Metrics（指标） | 稳定（Stable） |
| Logs（日志） | 开发中（Development） |

版本发布追踪地址：GitHub 仓库 `open-telemetry/opentelemetry-python`。

---

## Python 版本支持

要求 Python **3.10 或更高版本**。

---

## 安装

### 核心包

从 PyPI 安装核心包：

```sh
pip install opentelemetry-api
pip install opentelemetry-sdk
```

### 扩展包

扩展包遵循统一的命名规范：

```sh
pip install opentelemetry-exporter-{exporter}
pip install opentelemetry-instrumentation-{instrumentation}
```

内置导出器（Jaeger、Zipkin、Prometheus、OTLP、OpenCensus）位于主仓库的 `exporter/` 目录下。额外的导出器和插桩库位于 contrib 仓库中。

### 安装预发布/前沿版本

直接从源码以可编辑模式安装：

```sh
git clone https://github.com/open-telemetry/opentelemetry-python.git
cd opentelemetry-python
pip install -e ./opentelemetry-api -e ./opentelemetry-sdk -e ./opentelemetry-semantic-conventions
```

---

## 仓库

| 仓库 | 说明 |
|------|------|
| `open-telemetry/opentelemetry-python` | 主仓库 |
| `open-telemetry/opentelemetry-python-contrib` | Contrib 仓库（插桩库 + 额外导出器） |

---

## 快速入门

本节演示如何对一个 Flask 应用进行插桩，使其发出链路追踪、指标和日志数据。

### 构建示例应用

创建虚拟环境，安装 Flask，并构建一个简单的 `/rolldice` 端点，返回 1 到 6 之间的随机数。

### 零代码插桩（自动插桩）

安装发行版包并引导插桩：

```shell
pip install opentelemetry-distro
opentelemetry-bootstrap -a install
```

然后通过代理启动应用：

```shell
opentelemetry-instrument \
    --traces_exporter console \
    --metrics_exporter console \
    --logs_exporter console \
    --service_name dice-server \
    flask run -p 8080
```

控制台输出将包含 span 数据，字段包括 `trace_id`、`span_id`、HTTP 属性和时间信息，以及携带匹配 trace 上下文的日志记录。

### 手动插桩增强

可以通过添加自定义 span 和指标来丰富自动插桩。

**添加自定义 Span：**

```python
tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("roll"):
    # 业务逻辑
    pass
```

生成的子 span 的 `parent_id` 将与自动生成的 HTTP span 匹配。

**添加自定义 Metrics：**

```python
meter = metrics.get_meter(__name__)
roll_counter = meter.create_counter("dice.rolls")
roll_counter.add(1, {"roll.value": result})
```

这将在输出中生成按 roll 值细分的 `dice.rolls` 计数器。

### 发送到 Collector

在生产环境中，通过 Docker 运行 OTel Collector（OTLP 接收器监听端口 4317），然后安装 OTLP 导出器：

```shell
pip install opentelemetry-exporter-otlp
```

代理将自动检测已安装的包，并在下次运行时默认使用 OTLP 导出，无需额外的导出器参数。

---

## 手动插桩详解

### 安装

```shell
pip install opentelemetry-api
pip install opentelemetry-sdk
```

---

## 链路追踪（Traces）

### 初始化 TracerProvider

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
processor = BatchSpanProcessor(exporter)
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

tracer = trace.get_tracer("my.tracer.name")
```

### 创建 Span

使用上下文管理器创建 span，退出代码块时自动关闭：

```python
with tracer.start_as_current_span("span-name") as span:
    # 执行工作
    pass
```

### 嵌套 Span

在父 span 的 `with` 块内启动子 span，可视化工具会展示层级关系：

```python
with tracer.start_as_current_span("parent"):
    with tracer.start_as_current_span("child"):
        # 子操作
        pass
```

### 装饰器简写

使用装饰器包装整个函数：

```python
@tracer.start_as_current_span("do_work")
def do_work():
    # 函数体
    pass
```

### 获取当前 Span

```python
current_span = trace.get_current_span()
```

### 设置 Span 属性

```python
span.set_attribute("key", "value")
```

### 使用语义属性

安装语义约定包：

```shell
pip install opentelemetry-semantic-conventions
```

使用标准化命名：

```python
from opentelemetry.semconv.trace import SpanAttributes

span.set_attribute(SpanAttributes.HTTP_METHOD, "GET")
```

### 添加 Span 事件

事件标记时间线上的某个时刻，相当于"原始日志"：

```python
span.add_event("message")
```

### Span 链接

通过链接将 span 进行因果关联（非父子关系）：

```python
link = trace.Link(ctx)
with tracer.start_as_current_span("span-name", links=[link]):
    pass
```

### 设置 Span 状态

```python
from opentelemetry.trace import StatusCode

# 发生错误时
span.set_status(StatusCode.ERROR)

# 显式标记成功
span.set_status(StatusCode.OK)

# 默认状态为 Unset
```

### 记录异常

```python
try:
    # 可能抛出异常的代码
    pass
except Exception as ex:
    span.record_exception(ex)
    span.set_status(StatusCode.ERROR)
```

---

## 指标（Metrics）

### 初始化 MeterProvider

```python
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

reader = PeriodicExportingMetricReader(exporter)
provider = MeterProvider(metric_readers=[reader])
metrics.set_meter_provider(provider)

meter = metrics.get_meter(__name__)
```

### 同步仪器（Synchronous Instruments）

在模块级别创建一次，内联使用（以 Counter 为例）：

```python
work_counter = meter.create_counter(
    "work.counter", unit="1", description="统计完成的工作项数量"
)

# 使用时
work_counter.add(1, {"work.type": "some_type"})
```

### 异步仪器（Asynchronous Instruments）

注册回调函数，在数据需要时被调用。适用于"无法直接插桩"的值（如 Observable Gauge）：

```python
from opentelemetry.metrics import ObservableGauge, Observation, CallbackOptions

def cpu_time_callback(options: CallbackOptions):
    yield Observation(value, {"cpu": cpu_num, "state": state})

meter.create_observable_gauge(
    "system.cpu.time",
    callbacks=[cpu_time_callback],
    unit="s",
    description="CPU 时间"
)
```

回调函数接收 `CallbackOptions` 对象（包含超时信息）并 yield `Observation` 对象。

---

## 日志（Logs）

### 初始化 LoggerProvider

```python
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor

logger_provider = LoggerProvider()
logger_provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
set_logger_provider(logger_provider)
```

### 桥接到 Python 标准 logging 模块

```python
import logging
from opentelemetry.sdk._logs import LoggingHandler

handler = LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider)
logging.getLogger().addHandler(handler)

# 之后标准的 logging 调用会流经 OpenTelemetry
logger = logging.getLogger(__name__)
logger.info("这是一条日志")
```

---

## 上下文传播（Propagation）

传播机制在服务和进程之间传递数据，使链路追踪能够跨越分布式系统建立因果关系。OpenTelemetry 默认使用 **W3C Trace Context HTTP 头**进行基于文本的上下文传输。

默认传播器：W3C Trace Context + Baggage

可通过 `OTEL_PROPAGATORS` 环境变量或代码中的 `set_global_textmap()` 覆盖（例如，通过 `opentelemetry-propagator-b3` 使用 B3 格式）。

> 注意：**环境变量配置会覆盖代码中的配置。**

### 自动传播

Flask、Django、Jinja2、Celery 等框架的插桩库会自动处理传播，推荐优先使用这些库（经过充分测试且易于使用）。

### 手动传播

**发送方（注入上下文）：**

```python
from opentelemetry.propagators.b3 import B3Format
from opentelemetry.propagators.textmap import TraceContextTextMapPropagator
from opentelemetry.baggage.propagation import W3CBaggagePropagator
from opentelemetry import baggage

ctx = baggage.set_baggage("hello", "world")
headers = {}
W3CBaggagePropagator().inject(headers, ctx)
TraceContextTextMapPropagator().inject(headers, ctx)

# 将 headers 附加到出站请求
```

**接收方（提取上下文）：**

```python
from opentelemetry.propagators.textmap import TraceContextTextMapPropagator

carrier = {'traceparent': headers['Traceparent']}
ctx = TraceContextTextMapPropagator().extract(carrier=carrier)

with tracer.start_span("api2_span", context=ctx):
    # 新 span 将自动加入原始 trace
    pass
```

一旦拥有"反序列化的活跃上下文"，新 span 会自动加入发起方的 trace。

### sqlcommenter

部分 Python 插桩支持将 trace 上下文作为注释直接追加到 SQL 查询中，例如：

```sql
select * from auth_users; /*traceparent=00-01234567-abcd-01*/
```

这将上下文传播桥接到数据库日志中。详见 [sqlcommenter 项目](https://google.github.io/sqlcommenter/) 和 OpenTelemetry Python 示例仓库。

---

## 导出器（Exporters）

### 概览

推荐的方式是先将遥测数据发送到 OTel Collector，再由 Collector 转发到后端系统。OTLP 导出器是首选，因为它"不会丢失任何信息"，并且受到大多数工具（Jaeger、Prometheus、各厂商）的支持。

---

### OTLP 导出器

提供两种传输协议：

| 协议 | 安装包 |
|------|--------|
| HTTP/protobuf | `opentelemetry-exporter-otlp-proto-http` |
| gRPC | `opentelemetry-exporter-otlp-proto-grpc` |

```shell
# HTTP/protobuf
pip install opentelemetry-exporter-otlp-proto-http

# gRPC
pip install opentelemetry-exporter-otlp-proto-grpc
```

**HTTP 方式配置示例：**

```python
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

# Traces
span_exporter = OTLPSpanExporter(endpoint="<traces-endpoint>/v1/traces")
provider.add_span_processor(BatchSpanProcessor(span_exporter))

# Metrics
metric_exporter = OTLPMetricExporter()
reader = PeriodicExportingMetricReader(metric_exporter)
```

**gRPC 方式配置示例：**

```python
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

span_exporter = OTLPSpanExporter(endpoint="host:port")
```

**本地测试 Collector（Docker）：**

```yaml
# collector-config.yaml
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

---

### 控制台导出器

内置于 `opentelemetry-sdk`，无需额外安装，适用于本地调试：

```python
from opentelemetry.sdk.trace.export import ConsoleSpanExporter
from opentelemetry.sdk.metrics.export import ConsoleMetricExporter
```

---

### 指标时序性配置

通过环境变量 `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` 控制：

| 值 | Counter | Histogram | ObservableCounter |
|----|---------|-----------|-------------------|
| `CUMULATIVE`（默认） | CUMULATIVE | CUMULATIVE | CUMULATIVE |
| `DELTA` | DELTA | DELTA | DELTA |
| `LOWMEMORY` | DELTA | DELTA | CUMULATIVE |

> 注意：`UpDownCounter` 和 `ObservableUpDownCounter` 无论使用哪种预设，始终为 `CUMULATIVE`。

---

### Jaeger

Jaeger 在端口 4317/4318 原生支持 OTLP。通过 Docker 运行 Jaeger，然后使用标准 OTLP 导出器配置——**无需专用 Jaeger 包**。

```shell
docker run -d --name jaeger \
  -p 16686:16686 \
  -p 4317:4317 \
  -p 4318:4318 \
  jaegertracing/all-in-one:latest
```

---

### Prometheus

两种方式：

**方式一（推荐）：** 启用 Prometheus 的 OTLP 接收器，使用标准 OTLP 导出器。

**方式二：** 使用基于拉取的 `PrometheusMetricReader`。

```shell
pip install opentelemetry-exporter-prometheus
```

```python
from prometheus_client import start_http_server
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.sdk.metrics import MeterProvider

start_http_server(port=9464)
reader = PrometheusMetricReader()
provider = MeterProvider(metric_readers=[reader])
```

此方式会启动一个 HTTP 服务器（监听端口 9464），在 scrape 时将指标序列化为 Prometheus 文本格式。指标可通过 `http://localhost:9464/metrics` 访问。

---

### Zipkin

支持两种传输方式：

| 传输方式 | 安装包 |
|----------|--------|
| HTTP/protobuf | `opentelemetry-exporter-zipkin-proto-http` |
| Thrift/JSON | `opentelemetry-exporter-zipkin-json` |

```python
from opentelemetry.exporter.zipkin.proto.http import ZipkinExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor

zipkin_exporter = ZipkinExporter(endpoint="http://localhost:9411/api/v2/spans")
provider.add_span_processor(BatchSpanProcessor(zipkin_exporter))
```

---

### 批量处理

推荐使用批量处理。若要跳过批量处理，使用 `SimpleSpanProcessor`（逐一发出 span）：

```python
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

provider.add_span_processor(SimpleSpanProcessor(exporter))
```

---

### 自定义导出器

实现 `opentelemetry.sdk.trace.export` 中的 `SpanExporter` 接口：

```python
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

class MyCustomExporter(SpanExporter):
    def export(self, spans):
        # 自定义导出逻辑
        return SpanExportResult.SUCCESS

    def shutdown(self):
        pass
```

---

## 文档章节导航

| 章节 | 说明 |
|------|------|
| 快速入门（Getting Started） | 5 分钟内完成快速上手 |
| 插桩（Instrumentation） | 手动插桩指南 |
| 使用插桩库 | 如何使用自动插桩库 |
| 导出器（Exporters） | 处理和导出遥测数据 |
| 传播（Propagation） | 上下文传播 |
| Cookbook | 常见使用场景示例集 |
| Distro | 发行版配置 |
| mypy 用法 | 类型检查集成 |
| 基准测试（Benchmarks） | 性能基准 |
| API 参考 | 完整 API 文档 |
| 示例（Examples） | 代码示例 |
| 注册表（Registry） | 相关项目（导出器、插桩库、追踪器实现） |

注册表地址：`/ecosystem/registry/?s=python`，列出了包括导出器、插桩库和追踪器实现在内的相关项目。
