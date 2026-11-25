# Python 手动插桩

> 原文: https://opentelemetry.io/docs/languages/python/instrumentation/

## 概述

插桩（Instrumentation）是指直接向应用程序添加可观测性代码。分为两种场景：

- **应用插桩**：同时使用 OpenTelemetry API 和 SDK。SDK 负责初始化 OTel；API 负责对代码进行插桩。
- **库插桩**：只安装 API 包。库本身不会单独发出遥测数据——只有在集成了 SDK 的应用中才会发出。

## 安装

```shell
pip install opentelemetry-api
pip install opentelemetry-sdk
```

---

## 链路追踪（Traces）

### 获取 Tracer

初始化 `TracerProvider`，可选择将其注册为全局默认值，然后获取一个 tracer：

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

provider = TracerProvider()
processor = BatchSpanProcessor(ConsoleSpanExporter())
provider.add_span_processor(processor)

trace.set_tracer_provider(provider)
tracer = trace.get_tracer("my.tracer.name")
```

### 创建 Span

使用 `start_as_current_span` 作为上下文管理器——当 `with` 代码块退出时，span 会自动关闭：

```python
def do_work():
    with tracer.start_as_current_span("span-name") as span:
        print("doing some work...")
```

对于并发或异步操作，可以使用不带 `as_current` 的 `start_span`。

### 嵌套 Span

```python
def do_work():
    with tracer.start_as_current_span("parent") as parent:
        print("doing some work...")
        with tracer.start_as_current_span("child") as child:
            print("doing some nested work...")
```

在可视化工具中，`child` 会显示为嵌套在 `parent` 之下。

### 基于装饰器的 Span

```python
@tracer.start_as_current_span("do_work")
def do_work():
    print("doing some work...")
```

等同于用 span 包裹函数体。需要在全局作用域中有一个 `tracer` 实例。

### 获取当前 Span

```python
from opentelemetry import trace
current_span = trace.get_current_span()
```

用于向已激活的 span 补充额外数据。

### 添加属性（Attributes）

将键值对附加到 span 上：

```python
current_span.set_attribute("operation.value", 1)
current_span.set_attribute("operation.name", "Saying hello!")
current_span.set_attribute("operation.other-stuff", [1, 2, 3])
```

### 语义属性（Semantic Attributes）

预定义的、广为人知的属性命名规范，用于跨系统规范化数据：

```shell
pip install opentelemetry-semantic-conventions
```

```python
from opentelemetry.semconv.trace import SpanAttributes
current_span.set_attribute(SpanAttributes.HTTP_METHOD, "GET")
current_span.set_attribute(SpanAttributes.HTTP_URL, "https://opentelemetry.io/")
```

### 事件（Events）

事件是 span 生命周期内发生某件事时附加的"人类可读消息"，本质上是原始日志：

```python
current_span.add_event("Gonna try it!")
# ... do work ...
current_span.add_event("Did it!")
```

### Span 链接（Span Links）

一个 span 可以携带零个或多个指向其他 span 的链接，用于因果关联（而非父子关系）：

```python
with tracer.start_as_current_span("span-1"):
    ctx = trace.get_current_span().get_span_context()
    link_from_span_1 = trace.Link(ctx)

with tracer.start_as_current_span("span-2", links=[link_from_span_1]):
    pass
```

### Span 状态（Span Status）

共三种状态：`Unset`（默认，无错误）、`Ok`（显式成功）、`Error`：

```python
from opentelemetry.trace import Status, StatusCode
try:
    pass  # something that might fail
except:
    current_span.set_status(Status(StatusCode.ERROR))
```

### 记录异常（Recording Exceptions）

建议与设置 `ERROR` 状态同时使用：

```python
except Exception as ex:
    current_span.set_status(Status(StatusCode.ERROR))
    current_span.record_exception(ex)
```

### 传播格式（Propagation Format）

默认格式：W3C Trace Context + W3C Baggage。

**通过环境变量配置**（`OTEL_PROPAGATORS`），支持的值：

| 值 | 格式 |
|---|---|
| `tracecontext` | W3C Trace Context |
| `baggage` | W3C Baggage |
| `b3` | B3 单头 |
| `b3multi` | B3 多头 |
| `jaeger` | Jaeger |
| `xray` | AWS X-Ray（第三方） |
| `ottrace` | OT Trace（第三方） |
| `none` | 无传播器 |

默认等效配置：`OTEL_PROPAGATORS="tracecontext,baggage"`

**通过代码配置**（例如切换为 B3 格式）：

```shell
pip install opentelemetry-propagator-b3
```

```python
from opentelemetry.propagate import set_global_textmap
from opentelemetry.propagators.b3 import B3Format
set_global_textmap(B3Format())
```

注意：环境变量的优先级高于代码配置。

---

## 指标（Metrics）

初始化 `MeterProvider` 并获取一个 meter：

```python
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import ConsoleMetricExporter, PeriodicExportingMetricReader

metric_reader = PeriodicExportingMetricReader(ConsoleMetricExporter())
provider = MeterProvider(metric_readers=[metric_reader])
metrics.set_meter_provider(provider)
meter = metrics.get_meter("my.meter.name")
```

### 同步仪器（Synchronous Instruments）

与应用逻辑内联使用（例如在请求处理过程中）。仪器通常在模块或类级别创建一次。

计数器（Counter）示例：

```python
work_counter = meter.create_counter(
    "work.counter", unit="1", description="Counts the amount of work done"
)

def do_work(work_item):
    work_counter.add(1, {"work.type": work_item.work_type})
    print("doing some work...")
```

### 异步仪器（Asynchronous Instruments）

注册回调函数，按需调用——适用于无法直接插桩的值。每个回调接收 SDK 选项并生成 `Observation` 对象。

可观测仪表盘（Observable Gauge）示例（从 HTTP 端点抓取配置版本）：

```python
from typing import Iterable
from opentelemetry.metrics import CallbackOptions, Observation

def scrape_config_versions(options: CallbackOptions) -> Iterable[Observation]:
    r = requests.get(
        "http://configserver/version_metadata",
        timeout=options.timeout_millis / 10**3
    )
    for metadata in r.json():
        yield Observation(metadata["version_num"], {"config.name": metadata["version_num"]})

meter.create_observable_gauge(
    "config.version",
    callbacks=[scrape_config_versions],
    description="The active config version for each configuration",
)
```

回调函数应遵守所提供的超时时间，避免无限期阻塞。

---

## 日志（Logs）

日志 API 和 SDK 目前仍在开发中。通过 `LoggingHandler` 将 Python 内置的 `logging` 模块桥接到 OpenTelemetry：

```python
import logging
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor, ConsoleLogRecordExporter
from opentelemetry._logs import set_logger_provider

provider = LoggerProvider()
processor = BatchLogRecordProcessor(ConsoleLogRecordExporter())
provider.add_log_record_processor(processor)
set_logger_provider(provider)

handler = LoggingHandler(level=logging.INFO, logger_provider=provider)
logging.basicConfig(handlers=[handler], level=logging.INFO)
logging.getLogger(__name__).info("This is an OpenTelemetry log record!")
```

注意：在 1.39.0 之前的版本中，请使用 `ConsoleLogExporter` 而非 `ConsoleLogRecordExporter`。

---

## 后续步骤

配置导出器（Exporter），将遥测数据发送到一个或多个后端。请参阅 Python 导出器文档。
