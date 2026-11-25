# 深入理解 OpenTelemetry Metrics

> 原文标题：A deep dive into OpenTelemetry metrics
> 原文链接：https://www.cncf.io/blog/2022/06/08/a-deep-dive-into-opentelemetry-metrics/
> 发布日期：2022-06-08

---

## 核心要点

- OpenTelemetry 的 metrics API 只有六个 Instrument：Counter、Asynchronous Counter、UpDownCounter、Asynchronous UpDownCounter、Histogram、Asynchronous Gauge——没有同步版 Gauge。
- 同步与异步的分界线是「谁在驱动」：同步 Instrument 由代码里的一次 `add`/`record` 触发；异步 Instrument 注册回调，只在被观测时执行一次。
- 一条计量数据的完整路径是 Measurement → View（聚合）→ Metric → MetricReader（定时间隔 + temporality）→ Exporter；默认 `PeriodicExportingMetricReader` 每 60 秒采一次。
- View 是唯一能改变聚合方式的地方：不建 View 就按 Instrument 类型取默认聚合，Histogram 的默认桶是 `[0, 5, 10, 25, 50, 75, 100, 250, 500, 1000]`，多数场景并不合适。
- Cumulative（Prometheus 风格，累加）与 Delta（上报区间差值）可以在 Reader 层切换，这是 OpenTelemetry 能对接多种后端的关键开关。
- Asynchronous Gauge 是唯一「不可求和」的 Instrument：房间温度这类值只能取平均或最大，求和没有意义，这也是它与 Prometheus 命名约定思路的分野。

## 导读

这篇文章回答的是：OpenTelemetry 的 metrics 到底由哪几块拼成，写代码时该挑哪个 Instrument，聚合又是在哪一步发生的。作者按「Measurement → Metric」的数据路径把 MeterProvider、Meter、Instrument、View、MetricReader、Exporter 六个角色串起来，并逐个解释六个 Instrument 的语义边界——尤其是 UpDownCounter 和 Gauge 这类容易用错的地方。读完你能拿到一张可以直接对着写代码的对照表，以及一套关于「什么时候该建 View、什么时候该换 temporality」的判断依据。

---

**目录**

01 [OpenTelemetry Metrics](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/#opentelemetry-metrics-)

02 [Measurements to Metrics](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/#measurements-to-metrics-)

03 [Instruments and Emitting Measurements](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/#instruments-and-emitting-measurements)

04 [Views and Aggregations](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/#views-and-aggregations)

这是 metrics 三篇系列的第二篇。第一篇我们[深入剖析了 Prometheus 的四种指标类型](https://www.timescale.com/blog/four-types-prometheus-metrics-to-collect/)；现在来看 OpenTelemetry 里 metrics 是怎么工作的；最后一篇会把两者放在一起，讲清它们的差异、相似之处以及如何集成。

[OpenTelemetry](https://opentelemetry.io/) 是一个开源的可观测性基础设施插桩框架，由[云原生计算基金会（CNCF）](https://www.cncf.io/)托管。随着所有主流云厂商（AWS、Google、Microsoft）以及可观测性厂商（包括 Timescale）的贡献，这个项目获得了巨大的动能，已经成为[活跃度和贡献者数排名第二的 CNCF 项目](https://all.devstats.cncf.io/d/1/activity-repository-groups?orgId=1)，仅次于 Kubernetes 本身。

OpenTelemetry 的目标是[为所有类型的可观测性数据定义一个统一标准](https://opentelemetry.io/docs/concepts/what-is-opentelemetry/)（它把这些数据称为 signal），包括 metrics、logs 和 traces。通过一整套工具、库、API、SDK 和 exporter，OpenTelemetry 极大地简化了从服务中采集 signal 并发送到你选择的后端的过程，让更广泛的用户和厂商都能进入可观测性的大门。

在设计 OpenTelemetry metrics 规范时，明确了三个[设计目标](https://opentelemetry.io/docs/reference/specification/metrics/)：

- 提供把 metrics 与其他类型可观测性数据关联起来的能力——要么通过 Exemplar 在 traces 与 metrics 之间直接关联，要么间接地通过 [Baggage](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/baggage/api.md) 和 Context 提供与 logs、traces 相同的关联元数据。
- 允许从 [OpenCensus](https://opencensus.io/) metrics 轻松迁移到 OpenTelemetry metrics。
- 尽可能为其他主流 metrics 实现提供完整支持。Prometheus 和 [StatsD](https://github.com/statsd/statsd) 被特别指定为要完整支持，让转换到 OpenTelemetry 的用户获得与使用原生客户端相似的结果。

OpenTelemetry 提供了一个 Collector，可用于重新聚合和转发 metric 数据，常被用来构建 signal pipeline。由于 OpenTelemetry 不提供后端实现（它关心的是创建、收集和发送 signal），数据会流向另一个或多个系统做存储和后续查询。OpenTelemetry 有时让人感觉复杂，是因为它要能建模许多不同的 signal 实现。本文聚焦于**表层**——开发者在使用 OpenTelemetry metrics 时最可能碰到的那些元素。

## OpenTelemetry Metrics

OpenTelemetry 的 metrics 与 [Prometheus metrics](https://www.timescale.com/blog/four-types-prometheus-metrics-to-collect/) 略有不同：它允许在采集路径上以更灵活的方式转换数据，并支持包括 push 和 pull 在内的多种导出方式。正因为这种灵活性，许多现有指标系统都能用 OpenTelemetry 建模而不丢失语义或保真度，这使它成为理想的互操作指标系统。

OpenTelemetry 有三个模型：

- Event 模型，开发者在这一层创建 metrics
- Stream 模型，OpenTelemetry 用它来传输
- Timeseries 模型，OpenTelemetry 用它来存储

本文讨论的指标类型都属于 Event 模型，而各种转换属于从 Event 模型到 Stream 模型的转换。（作为开发者，你其实不必操心这些模型——但有个基本理解会有帮助。）

OpenTelemetry SDK 让我们能够：

- 通过时间聚合（改变分辨率）减少传输的指标数量
- 通过空间聚合（去掉不需要的 attribute）减少传输的指标数量
- 从累积表示（Prometheus 用的方式）切换为增量表示（表达两次取值之间的变化，而不是绝对测量值）

OpenTelemetry metrics 的工作方式是：使用全局的 [MeterProvider](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/api.md#meterprovider) 创建 [Meter](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/api.md#meter)，并把它关联到一个或多个 [Instrument](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/api.md#instrument)，每个 Instrument 用来产生一系列 [Measurement](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/api.md#measurement)。这些 Measurement 在 [View](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/sdk.md#view) 中聚合成一个 metric。随后由一个 [Metric Reader](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/sdk.md#metricreader) 与 [Metric Exporter](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/sdk.md#metricexporter) 的组合（可以是 pull 也可以是 push）观测并输出这些指标。

*（原文此处有一张示意图，展示 OpenTelemetry 中 MeterProvider 的各元素。）*

下图把这条链路按「谁产生、谁聚合、谁发出」拆开：

{{< figure src="/images/posts/cncf/221-a-deep-dive-into-opentelemetry-metrics/01-measurement-to-metric.svg"
    caption="Measurement 是瞬时写入的原点，View 决定怎么聚合以及保留哪些 attribute，MetricReader 负责定时抓取并选择 temporality，Exporter 才把它变成对外的网络请求。" >}}

Instrument 产生的 Measurement 是我们在应用里创建或观测到的东西；而 Metric 表达的是该 Instrument 当前聚合后的值，是我们与可观测性数据消费者共享的东西。

OpenTelemetry 允许通过几种方式给 metrics 附加 attribute（标签）。最常见的是：

- 来自任何挂载的 Resource，其中可能包含定义主机的标签。例如某个 Kubernetes pod 或某台虚拟机
- 来自当前 Context，它会被附加到所有同步 Instrument 上
- 直接附着在 Measurement 本身

## 从 Measurement 到 Metric

Measurement 的创建速度可以非常快，尤其是同步 Instrument，很容易瞬间压垮指标管道。为了应对这一点，Prometheus 采用带抓取间隔的 pull 机制，而 OpenTelemetry 则是在采集路径上解决：给每个 Instrument 挂一个聚合 View，再把数据交给观测它们的 MetricReader，以及输出它们的 MetricExporter。

*（原文此处有一张示意图，展示 OpenTelemetry 中 metrics 的采集路径：从 measurements 到 metrics。）*

MetricReader 的职责是：当某个 Instrument 没有任何 View 时挂上默认 View，并定义用来把值继续往下发的 MetricExporter。它还会改变 metrics 的 temporality，从默认的 Cumulative（新值累加到上一个值上，与 Prometheus 所见相同）改为 Delta（指标值是旧值与新值之差）。

每个 Instrument 都关联一个 MetricReader，它负责在没有为 Instrument 定义其他 View 时挂上默认 View。此外，它还定义 temporality——可能从默认的 Cumulative（当前值累加到之前的值上，Prometheus 就是这么用的）切换为 Delta（上报当前值与上一个值之间的差，从而降低客户端计算速率时的开销）。

MetricReader 与 MetricExporter 的组合决定了数据如何下发。一个非常流行的做法是用 PeriodicExportingMetricReader 搭配 OTLPMetricExporter，按周期（默认 60 秒）采样指标值，并发送到 OpenTelemetry Collector（后者会使用另一个 Exporter）做进一步处理。各种语言都有许多其他可用的 Exporter。

一些常用的有：

- [**Prometheus Metric Exporter：**](https://opentelemetry.io/docs/instrumentation/js/exporters/#prometheus) 基于 pull 的 exporter，Prometheus 客户端可以抓取它。
- **Prometheus Remote Write Exporter：** 基于 push 的 exporter，通过 Prometheus remote write 协议发送指标。
- [**OTLPMetricExporter：**](https://opentelemetry.io/docs/instrumentation/js/exporters/#otlp-endpoint-or-collector) 可以把指标推送到任何理解 OpenTelemetry 协议的设备。
- **[ConsoleMetricExporter：](https://opentelemetry.io/docs/instrumentation/go/getting-started/#creating-a-console-exporter)** 用于把调试信息写到控制台。

在 Python 中，初始化 OpenTelemetry metrics 并挂上默认的 MetricReader 和 MetricExporter（把指标发送到本地 OpenTelemetry Collector），看起来是这样的：

```
from opentelemetry._metrics import get_meter_provider, set_meter_provider
from opentelemetry.exporter.otlp.proto.grpc._metric_exporter import (
    OTLPMetricExporter,
)
from opentelemetry.sdk._metrics import MeterProvider
from opentelemetry.sdk._metrics.export import PeriodicExportingMetricReader

exporter = OTLPMetricExporter(insecure=True)
reader = PeriodicExportingMetricReader(exporter)
provider = MeterProvider(metric_readers=[reader])
set_meter_provider(provider)
```

## Instrument 与产生 Measurement

OpenTelemetry 提供六种 Instrument 用来捕获 Measurement。它们可以分成两类：同步和异步。每个 Instrument 都能产生 Measurement，也都能关联 attribute。同步 Instrument 在应用代码中实现，方式与 Prometheus 的指标类似：在应用中插入代码，每次执行时更新一个值。它们可以关联当前 Context（这有助于描述当前应用状态）。

异步 Instrument 注册一个回调函数，只在被观测时才产生值。例如，可以注册一个异步 Instrument 每 10 秒上报一次某个传感器的值。这类 Instrument 不能关联当前 Context，因为它们位于主应用之外——不是随主程序运行而被调用，而是在其 watcher 请求时观测 signal 数据。某种意义上，它们类似于 Prometheus 通过 exporter 监控一个未插桩应用。

所有 Instrument 在创建时都要给定名称、描述和度量单位（后者必须遵循 [instrument unit 规则](https://opentelemetry.io/docs/reference/specification/metrics/api/#instrument-unit)）。异步 Instrument 还要指定回调函数，观测 Measurement 时就会调用它。开发者可用的 OpenTelemetry Instrument 类型见下表。（容易混淆的是，各语言呈现给用户的建议名称与 measurement 名称并不相同，用 Observable 替代了 Asynchronous，例如 `observable_counter`。）

| Instrument | 同步 / 异步 | 单调性 | 接收的值 | 与 Prometheus 的对应（译注整理） |
| --- | --- | --- | --- | --- |
| Counter | 同步 | 单调递增 | 非负 delta（`add`） | Counter |
| Asynchronous Counter | 异步（Observable） | 单调递增 | 回调返回绝对值，内部转成 delta | Counter（配合 exporter 观测） |
| UpDownCounter | 同步 | 非单调 | 可为负的 delta（`add`） | 更接近差值形式记录的 Gauge |
| Asynchronous UpDownCounter | 异步（Observable） | 非单调 | 回调返回绝对值，内部转成 delta | — |
| Histogram | 同步 | — | 非负观测值（`record`） | Histogram |
| Asynchronous Gauge | 异步（Observable） | — | 回调返回绝对值，且不做聚合 | Gauge（靠命名约定区分语义） |

*（原文此处给出的是图片形式的对照表；上表按同一结构整理，便于对照阅读。）*

下面逐个展开每种 Instrument。

### Counter / Asynchronous Counter

Counter 是一个同步 Instrument，总是递增——它是单调的，只接受非负值。不出所料，它与 Prometheus 的 Counter 相同。Counter 通过接收增量或 delta 值来工作。

使用 Counter 时，语言 SDK 会提供 **add** 操作，你必须提供要增加的非负数值，以及可选的、要附加的 attribute 集合。这些 attribute 类似于 Prometheus 的 label。

Asynchronous Counter 的不同之处在于它通过回调而非 **add** 函数工作。当 Instrument 被观测时，回调被执行，并返回一个或多个以绝对值（而非 delta 值）表达的 measurement。值传回后，会在内部被转换成 delta 值。

例如，你可以实现一个 Asynchronous Counter，上报应用自启动以来消耗的 CPU 时间。这个信息在回调中从操作系统取出并返回。可以一次返回多个值，比如每个 CPU 或线程一个。这些 measurement 总是被期望能以有意义的方式跨 attribute 求和（在这个例子里，就是得到系统使用的 CPU 总时间）。

请注意，由于 Python SDK 尚未稳定，本文代码示例需要从 `_metrics` 而不是 `metrics` 导入。未来可能还有一些破坏性变更，我们会随着进展保持本文更新。当前示例基于 OpenTelemetry Python SDK v1.11.1。

在 Python 中，创建并使用 Counter 和 Asynchronous Counter 的例子如下：

```
from opentelemetry._metrics import get_meter_provider
from opentelemetry._metrics.observation import Observation

meter = get_meter_provider().get_meter("otel-demo")

# Counter
counter = meter.create_counter("counter")

# This adds 100 to the total (a delta value)
counter.add(100,{"app": "timescale"})

# Callback function for Async counter
def observable_counter_func() -> [Observation]:
    # This reports that the current value is 10, which will be
    # converted to a delta internally
    return [Observation(10, {"app": "timescale"}]

# Async Counter
observable_counter = meter.create_observable_counter(
    "observable_counter", [observable_counter_func]
)
```

### UpDownCounter / Asynchronous UpDownCounter

UpDownCounter 是一个与 Counter 相似的同步 Instrument，但它允许传入负的 delta 值（它不是单调的）。Counter 适合表示已提交的 job 数量，而 UpDownCounter 则非常适合表示当前正在处理的活跃 job 数量（它可以上下变化）。需要强调的是，它并不等同于 Prometheus 的 Gauge，因为我们记录的是变化量，不是绝对值。

UpDownCounter 提供的 **add** 操作与 Counter 的操作完全相同——区别只在于它接受负的数值。以 attribute 关联的值被期望可以求和。

同样不出所料，Asynchronous UpDownCounter 提供回调接口，返回一个或多个 measurement，每个 measurement 以绝对值表达，内部会被转换成 delta 值。

OpenTelemetry 规范指出，当要返回的值很容易被直接观测到时，不应使用 UpDownCounter，那种情况下应改用 Asynchronous UpDownCounter。

在 Python 中，创建并使用 UpDownCounter 和 Asynchronous UpDownCounter 的例子如下：

```
from opentelemetry._metrics import get_meter_provider
from opentelemetry._metrics.observation import Observation

meter = get_meter_provider().get_meter("otel-demo")

# UpDownCounter
up_down_counter = meter.create_up_down_counter("up_down_counter")

# This adds 100, then removes 10 from the total (both delta values)
up_down_counter.add(100,{"app": "timescale"})
up_down_counter.add(-10,{"app": "timescale"})

# Callback function for Async counter
def observable_up_down_counter_func() -> [Observation]:
    # This reports that the current value is 10, which will be
    # converted to a delta internally
    return [Observation(10, {"app": "timescale"})]

# Async UpDownCounter, note the observable prefix
observable_up_down_counter = meter.create_observable_up_down_counter(
    "observable_up_down_counter", [observable_up_down_counter_func]
)
```

### Histogram

Histogram 是一个同步 Instrument，允许记录多个在统计上相互关联的值。当你不想孤立地分析各个数据点，而更想通过统计落在各个预定义 bucket 中的值的数量（以及配置了的话，最小值和最大值）来生成关于分布的统计信息时，就选 Histogram。

Histogram 只暴露一个方法：**record**。record 接收一个非负的观测值，以及可选的、要附加的 attribute 集合。

当你关注 HTTP 响应时间时，可能会选择 Histogram——知道每次请求发生时的确切响应时间可能并不那么有用（那更适合 trace 数据，它能给出每次请求的开始和结束时间），但从服务级别视角，能报告响应时间中位数以及超过 95 百分位的 HTTP 请求数量，可能更有意思。

需要强调的是，记录 measurement 本身并不构成 Histogram；是默认聚合（Explicit Bucket Histogram Aggregation）构成了它。使用 Histogram Instrument 时，务必确认 bucket 也被配置了。默认值是 `[0, 5, 10, 25, 50, 75, 100, 250, 500, 1000]`，这并不总是理想。后面几段可以看到创建 View 的一些示例。

> 💡 **译注**：为什么要单独强调「不建 View 就没有真正可用的 Histogram」？因为 Instrument 只负责接收原始观测值，真正决定数据形状的是聚合器：bucket 边界一旦定死，后续所有分位数都是从这个固定分桶里估出来的。默认桶以毫秒为单位设计，如果你的指标单位是秒（响应时间 0.02s），几乎全部观测值会掉进第一个桶，`p95` 直接失真且无法事后修复——原始值没有被保存，只是被计数。

在 Python 中，创建并使用 Histogram 的例子如下：

```
from opentelemetry._metrics import get_meter_provider
from opentelemetry._metrics.observation import Observation

meter = get_meter_provider().get_meter("otel-demo")

# Histogram
histogram = meter.create_histogram("histogram")

# This records a value of 100
histogram.record(100,{"app": "timescale"})
```

### Asynchronous Gauge

Asynchronous Gauge 在 OpenTelemetry API 中有两点独特之处：它没有同步版本；它被设计用来表示那些即使共享 attribute 数据、求和也没有意义的值。一个例子是房子里各个房间的温度。这是常见数据，但把它上报成总值毫无意义——你可能会想要平均值或最大值，但永远不会要总和。这与 Prometheus 的思路不同，后者把这类需求编码进了指标命名约定。在 OpenTelemetry 中，如果你使用 Asynchronous Gauge，就无法像其他所有指标类型那样对它做聚合。

与所有异步 Instrument 一样，创建 Asynchronous Gauge 时会传入一个回调，它可以返回一个或多个（这里是完全离散的）measurement。

在 Python 中，创建并使用 Asynchronous Gauge 的例子如下：

```
from opentelemetry._metrics import get_meter_provider
from opentelemetry._metrics.observation import Observation

meter = get_meter_provider().get_meter("otel-demo")

# Callback function for Async gauge
def observable_gauge_func() -> [Observation]:
    # This reports that the current value is 10
    return [Observation(10, {"app": "timescale"})]

# Async Gauge, note the observable prefix
observable_gauge = meter.create_observable_gauge(
    "observable_gauge", [observable_gauge_func]
)
```

## View 与聚合

OpenTelemetry 中的 View 定义了一种聚合：它取一系列 measurement，并在那一时刻把它们表达为单个指标值。随着更多 measurement 被创建，该指标会持续更新。如果没有为某个 Instrument 创建 View，就会根据 Instrument 类型选择一种默认聚合。自定义 View 可以按 Meter 名称、Instrument 名称、Instrument 类型或以通配符为匹配目标。

OpenTelemetry 中可用的聚合类型有三种：

- **Sum Aggregation：** 只跟踪传入 measurement 的总和（遵守输入 Instrument 的单调性）。
- **Last Value Aggregation：** 跟踪最后上报的那个值。
- **Explicit Bucket Histogram Aggregation：** 跟踪落入每个已配置 bucket（必须在创建 View 时预先定义）的 measurement 数量，并可跟踪最小值与最大值。

下表给出每种 Instrument 类型的默认聚合：

| Instrument 类型 | 默认聚合 |
| --- | --- |
| Counter / Asynchronous Counter | Sum Aggregation |
| UpDownCounter / Asynchronous UpDownCounter | Sum Aggregation |
| Histogram | Explicit Bucket Histogram Aggregation |
| Asynchronous Gauge | Last Value Aggregation（且不做跨 attribute 聚合） |

下面这段 Python 代码使用 ConsoleMetricExporter 输出到控制台，同时修改了所有 histogram Instrument 的分桶：

```
from opentelemetry._metrics import get_meter_provider, set_meter_provider
from opentelemetry.sdk._metrics import MeterProvider
from opentelemetry.sdk._metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk._metrics.export import ConsoleMetricExporter
from opentelemetry.sdk._metrics.aggregation import ExplicitBucketHistogramAggregation

exporter = ConsoleMetricExporter()
reader = PeriodicExportingMetricReader(exporter)
provider = MeterProvider(
    metric_readers=[reader],
    views=[View(
        instrument_name="*”, 
        aggregation=ExplicitBucketHistogramAggregation(
            (1,20,50,100,1000)
    ))],
)
set_meter_provider(provider)
```

## 小结

在这个关于 metrics 的系列博客第二篇里，我们讨论了 OpenTelemetry 标准，重点是它的六种 Instrument 类型：Counter、Asynchronous Counter、UpDownCounter、Asynchronous UpDownCounter、Histogram 和 Asynchronous Gauge。

系列的最后一篇会讲这个模型与 Prometheus 的对比，解释两者的差异，并分享我们对「什么时候该用哪一个」的个人建议。

## 总结

- **按「值怎么变」选 Instrument，而不是按名字选。** 单调递增用 Counter；可增可减的当前值用 UpDownCounter；要看分布用 Histogram；不可求和的瞬时读数用 Asynchronous Gauge。选错类型后，下游聚合语义就已经错了，加多少 View 都救不回来。
- **同步与异步的取舍是「谁付出开销」。** 同步 Instrument 在请求路径上写值，无需回调但每次写入都有成本；异步 Instrument 把成本挪到采集时刻的回调里，代价是无法关联当前 Context，也不能记录请求级的细粒度信息。
- **聚合发生在 View，默认值往往不合适。** Histogram 的默认桶以整数毫秒为尺度，单位是秒的指标会全部堆在第一个桶；UpDownCounter 的默认聚合是 Sum，如果后端期望的是瞬时值，需要显式改成 Last Value。
- **temporality 是互操作的关键开关。** 从 Cumulative 切到 Delta 可以降低客户端计算速率的开销，但会改变后端存储与 PromQL 语义，切换时要连带检查查询侧。
- **计数与求和是两件事。** 只有 Counter 系列的值被保证「跨 attribute 求和有意义」；给 Asynchronous Gauge 求和（比如把多个房间的温度相加）在数学上不报错，但在语义上毫无意义，这是最容易踩的坑。

一句话：六个 Instrument 的语义边界加上 View 的聚合选择，就是 OpenTelemetry metrics 的全部「表层」，其余都是传输与存储的细节。
