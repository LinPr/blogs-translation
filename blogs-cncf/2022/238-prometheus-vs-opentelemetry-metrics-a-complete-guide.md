# Prometheus vs. OpenTelemetry metrics：一份完整指南

> 原文标题：Prometheus vs. OpenTelemetry metrics: A complete guide
> 原文链接：https://www.cncf.io/blog/2022/07/29/prometheus-vs-opentelemetry-metrics-a-complete-guide/
> 发布日期：2022-07-29

---

## 核心要点

- **Prometheus 的指标是 OpenTelemetry 指标的严格子集**：OTel 能表达 Prometheus 的全部四种类型（counter、gauge、histogram、summary），反过来不成立。
- 关键差异不在类型本身，而在范围：Prometheus 是覆盖采集、存储、查询的完整观测系统；OpenTelemetry 只负责采集与转换（外加 OTLP 二进制传输）。
- 三个具体的类型差异：OTel 支持 `DELTA` 聚合时序、支持整数取值、支持指数直方图（exponential histogram），这三样 Prometheus 目前都表达不了。
- 选型可以归结为四个问题：是否还要采 traces 和 logs、是否更看重久经考验的稳定性、是否需要多级路由与转换管线、是否需要最大灵活性。
- 大多数组织最终会混用：Prometheus 负责基础设施监控（生态成熟、能抓几百个组件），OpenTelemetry 负责自研服务，而 OTel 指标通常又会回写到 Prometheus 兼容后端。
- 转换靠 OpenTelemetry Collector：`prometheus` receiver 把抓取结果转成 OTLP 指标；回写有两条路——`prometheus` exporter（拉取，支持 summary/histogram）与 `prometheusremotewrite` exporter（推送，只支持 counter/gauge，且会丢弃 `DELTA`）。

## 导读

这是 Timescale 指标系列三篇的收尾篇：前两篇分别讲清了 Prometheus 的四种指标类型和 OpenTelemetry 的指标模型，这一篇把两者摆在一起对比。文章先划清「系统」与「管线」的职责边界，再逐条列出类型层面的差异，然后给出四个可以直接拿来自问的选型问题，最后用 OpenTelemetry Collector 的实跑输出演示双向转换——包括那些会丢精度或者干脆不支持的情况。读完之后，你不仅知道该选谁，还知道混用时哪些指标类型会在哪个方向上被悄悄改掉。

---

欢迎来到我们指标系列的第三篇、也是最后一篇。首先，我们[深入剖析了 Prometheus 的四种指标类型](https://www.timescale.com/blog/four-types-prometheus-metrics-to-collect/)；然后，我们[考察了 OpenTelemetry 里指标的工作方式](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/)；现在，我们把两者放在一起——解释这两套系统中的指标有哪些差异、哪些相似之处，以及怎样互相集成。

我们决定用对比两套工具中的指标来收尾，是因为我们认为这个选择你会比预想中更早遇到。Prometheus 一直是监控系统的事实标准，而 OpenTelemetry 正在快速追赶，尤其是在云原生这片传统上属于 Prometheus 强势地盘的领域。OpenTelemetry 承诺在 traces、logs 和 metrics 之间建立统一标准，并保留足够的灵活性去建模、去与其他方案交互，这对许多开发者都很有吸引力。

在同时使用过两个框架之后，本文的目标是对比它们、演示如何把一个转成另一个，并就「哪种场景更适合哪一种」给出一些想法。

## Prometheus 与 OpenTelemetry 中的指标：共通之处

两套系统都允许你采集和转换指标（不过 OpenTelemetry 作为转换管线要灵活得多）。然而，回顾前两篇文章，我们需要记住一个重要区别：Prometheus 是一个观测工具（包含采集、存储、查询），它使用的指标模型是为自身需求量身设计的。

另一方面，OpenTelemetry 的指标组件是把许多不同的数据模型翻译进同一个框架（只提供采集，不含存储和查询）。这些核心差异反映了两者的复杂度——Prometheus 是一个直白的模型，通常以文本形式暴露；OpenTelemetry 则是由三个模型组成的更复杂的体系，传输时使用二进制格式。

两套系统也都支持通过 SDK 做代码插桩，但 OpenTelemetry 还额外关注自动插桩（automatic instrumentation），在条件允许时不向应用添加任何代码。

{{< figure src="/images/posts/cncf/238-prometheus-vs-opentelemetry-metrics-a-complete-guide/01-scope-compare.svg"
    caption="职责边界决定了转换的偏序关系：一边是端到端的观测系统（采集+存储+查询），一边是只做生产与搬运的信号管线，因此 OTel → Prometheus 一定会丢东西，Prometheus → OTel 则不会。" >}}

那么，你能创建出来的指标之间重叠在哪里？本质上，OpenTelemetry 可以表示全部 Prometheus 指标类型（counter、gauge、summary 和 histogram）。但 Prometheus 无法表示 OpenTelemetry 的某些配置，包括 delta 表示法（delta representations）和指数直方图（exponential histograms，不过这两项很快就会加入 Prometheus），以及整数值。

**换句话说，Prometheus 指标是 OpenTelemetry 指标的一个严格子集。**

## 主要差异

虽然两者的内部模型在实现上有一些差异（继续往下读可以获得更多信息），但从开发者视角看，实际差异更多体现在生态上。

Prometheus 提供指标的采集、存储和查询。它通常通过一套简单的抓取（scrape）机制从主机拉取数据。Prometheus 数据库存储这些数据，然后你可以用 Prometheus 查询语言 PromQL 来查询。Prometheus 数据库能处理大量数据，但官方定位并不是长期存储方案，所以数据过一段时间后常被送到另一个存储方案（比如 [Promscale](https://www.timescale.com/promscale)），但仍通过 PromQL 读回。

OpenTelemetry 的范围要小得多。它通过统一的 API、以 push 或 pull 的方式采集指标（以及 traces 和 logs），可能对它们做转换，然后发送到其他系统去存储或查询。由于只专注于可观测性中「应用会接触到」的那部分，OpenTelemetry 把信号的产生与「存储、查询」这些运维关注点解耦了。讽刺的是，这意味着 OpenTelemetry 的指标经常又回到 Prometheus 或 Prometheus 兼容系统里。

具体到指标类型，有几处差异：

- OpenTelemetry 可以把指标表示为 delta 而不是 cumulative，即存储每个数据点之间的差值，而不是累计和。Prometheus 在设计上不允许这样做（不过你可以在查询时计算这些值）。这不是 OpenTelemetry 的默认行为，主要用于那些只会以速率（rate）形式表达的指标。
- OpenTelemetry 还允许指标值为整数而不是浮点数，而 [Prometheus 无法表达整数](https://prometheus.io/docs/introduction/faq/#why-are-all-sample-values-64-bit-floats-i-want-integers)。
- OpenTelemetry 可以给直方图附加一些额外元数据，让你能跟踪最大值与最小值。
- 最后，OpenTelemetry 有一种指数直方图（exponential histogram）聚合类型，它用公式加 scale 来计算桶的划分。Prometheus 目前无法表示这种类型，但已经在开发一个完全兼容的指标类型了！

## 如何在两者之间做选择

如果你还没有在两种技术中的任何一种上有投入，那么 Prometheus 与 OpenTelemetry 之间的选择也许可以归结为四个问题：

1. 你打算采集 traces、logs 和 metrics 吗？如果是，OpenTelemetry 允许你用同一套库对三种信号类型做插桩，这是一个显著优势。你甚至可以把三种信号送到同一个后端，并用同一种语言跨它们查询（例如 Promscale 和 SQL）。
2. 你看重稳定性与久经考验的系统吗？如果是，在 OpenTelemetry 获得更多生产环境检验的这几年里，Prometheus 可能是更合适的答案。
3. 你想用多级路由与转换管线吗？如果是，OpenTelemetry 或许值得一试。
4. 你希望保持尽可能大的灵活性吗？那么 OpenTelemetry 适合你，因为它不实现任何存储或查询，给你最大的灵活性。

大多数组织很可能会混用两种标准：Prometheus 用于基础设施监控，利用成熟得多的集成生态从数百个组件中提取指标；OpenTelemetry 用于自研的服务。许多工程师大概会用 Prometheus 作为后端，同时存储 Prometheus 指标和 OpenTelemetry 指标，那就需要确保他们产出的 OpenTelemetry 指标与 Prometheus 兼容。

实践中这意味着选择 cumulative 聚合时序（aggregation temporality），并且只使用 Prometheus 支持的 OpenTelemetry 指标类型（在 Prometheus 加上支持之前，先放下 OpenTelemetry 的指数直方图）。

## 在 Prometheus 与 OpenTelemetry 之间转换

如果你想混搭两种标准，好消息是 OpenTelemetry 提供了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)，可以帮上双向迁移的忙（某些情况下甚至能在类型之间做转换）。

OpenTelemetry Collector 是可插拔的，receiver 与 exporter 组件都能通过运行时的配置文件启用。我们将使用包含大量 receiver 和 exporter 的 `contrib` 包。你可以从 [GitHub Release 页面](https://github.com/open-telemetry/opentelemetry-collector-releases/releases)下载合适的二进制文件。另外，如果你在生产环境运行 collector，也可以用 [OpenTelemetry Collector Builder](https://github.com/open-telemetry/opentelemetry-collector/tree/main/cmd/builder)编译一个只包含你需要的组件的版本。

下面几节的示例中，我们用如下 `config` 文件运行 collector，保存为 `config.yaml`：

```
receivers:
  prometheus:
    config:
      scrape_configs:
        - job_name: demo
          scrape_interval: 15s
          static_configs:
            - targets: ['localhost:9090']

exporters:
  prometheus:
     endpoint: "0.0.0.0:1234"
  logging:
    loglevel: debug

service:
  telemetry:
    logs:
      level: debug
  pipelines:
    metrics:
      receivers: [prometheus]
      processors: []
      exporters: [logging,prometheus]
```

然后我们用下面的命令启动 collector：

```
otelcol –config config.yaml
```

collector 会使用 Prometheus receiver 去尝试抓取 http://localhost:9100 上的 Prometheus 服务。如果你需要一个东西来测试，可以启动一个使用该端口的本地 [node_exporter](https://github.com/prometheus/node_exporter)。当数据从这个服务被抓取时，你会看到它作为 collector 的日志输出出现，同时也能从 Prometheus exporter 端点获取——collector 会在 http://localhost:1234 上运行它。

Prometheus Remote Write Exporter 也是一个选项，但目前范围更受限，只能处理 cumulative 的 counter 和 gauge。

*示意图：Prometheus 如何与 OpenTelemetry Collector 交互*

如果我们回看之前那篇讲 [Prometheus 指标](https://www.timescale.com/blog/four-types-prometheus-metrics-to-collect/)的文章，我们覆盖了四种主要指标类型：counter、gauge、histogram 和 summary。在 Prometheus 的语境里，counter 是单调的（持续增长），而 gauge 不是（它可涨可跌）。

如果你真的看得仔细，你还会记得 histogram 与 summary 的区别在于：summary 报告分位数（quantiles），客户端计算开销更小；而 histogram 更灵活，提供原始的桶宽度与计数。

相比之下，OpenTelemetry 有五种指标类型：sum、gauge、summary、histogram 和 exponential histogram。如果你跟着[《OpenTelemetry 里指标如何工作》](https://www.timescale.com/blog/a-deep-dive-into-open-telemetry-metrics/)那篇一路读过来，这时候你会有个疑问——这些类型和我们之前见过的不一样吗？答案在 OpenTelemetry 的三个模型里。

如果你是创建 OpenTelemetry 指标的开发者，你打交道的是 Event 模型，它随后会被 OpenTelemetry SDK 翻译成 OpenTelemetry Protocol（OTLP）Stream Model 用于传输。我们这里提到的类型属于这个模型，而 Prometheus receiver 会直接翻译成它。

幸运的是，这些新指标类型都顾名思义，并且直接映射到 Prometheus 的指标类型（summary 仅为 Prometheus 兼容而实现，你在别处不会看到它被使用）。例外是 exponential histogram，它目前无法转换成 Prometheus（但未来可以）。下面的示意图描述了两个方向上映射的工作方式。

*映射 OpenTelemetry 指标与 Prometheus 指标*

OpenTelemetry 承诺与 Prometheus 指标之间**双向**无损转换，让用户能按需转换而不必担心数据丢失。

## 从 Prometheus 转换到 OpenTelemetry

我们通过 Prometheus 抓取数据和 OpenTelemetry 指标的示例，来探索 Prometheus 到 OpenTelemetry 的转换是怎么工作的。虽然 OpenTelemetry 没有像 Prometheus 那样的文本表示，但我们可以用 Logging Exporter 把采集到的指标以文本形式输出。

OpenTelemetry 会从抓取本身提取一些信息并保存下来，产生如下输出，它定义了将附加到所有指标上的 Resource 标签。

```
Resource SchemaURL: 
Resource labels:
     -> service.name: STRING(node-exporter)
     -> service.instance.id: STRING(127.0.0.1:9100)
     -> net.host.port: STRING(9100)
     -> http.scheme: STRING(http)
```

### Counter

如果我们取下面的 Prometheus 抓取数据，并让 collector 指向它：

```
# HELP http_requests_total Total HTTP requests served
# TYPE http_requests_total counter
http_requests_total{method="post",code="200"} 1028
http_requests_total{method="post",code="400"}    5
```

那么 collector 会通过 Logging Exporter 输出如下指标。

```
Metric #0
Descriptor:
     -> Name: http_requests_total
     -> Description: Total HTTP requests served
     -> Unit: 
     -> DataType: Sum
     -> IsMonotonic: true
     -> AggregationTemporality: AGGREGATION_TEMPORALITY_CUMULATIVE
NumberDataPoints #0
Data point attributes:
     -> code: STRING(200)
     -> method: STRING(post)
StartTimestamp: 2022-06-16 11:49:22.117 +0000 UTC
Timestamp: 2022-06-16 11:49:22.117 +0000 UTC
Value: 1028.000000
NumberDataPoints #1
Data point attributes:
     -> code: STRING(400)
     -> method: STRING(post)
StartTimestamp: 2022-06-16 11:49:22.117 +0000 UTC
Timestamp: 2022-06-16 11:49:22.117 +0000 UTC
Value: 5.000000
```

可以看到指标类型（`DataType`）是 `Sum`，`AggregationTemporality` 是 `Cumulative`（Prometheus 唯一支持的聚合方式）。每个数据点有两个时间戳用于跟踪 counter 重置：`Timestamp` 是记录时刻，`StartTimestamp` 要么是收到第一个样本的时刻，要么是上一次 counter 重置的时刻。`Unit` 未指定，这是因为 Prometheus 通过把单位包含在文本形式指标名里来表达单位，而 OpenTelemetry Collector 无法准确解码这一点。有意思的是，用兼容的 [OpenMetrics](https://openmetrics.io/) 格式添加单位也不行。

### Gauge

如果我们抓取一个 Prometheus gauge：

```
# HELP node_filesystem_avail_bytes Available bytes in filesystems
# TYPE node_filesystem_avail_bytes gauge
node_filesystem_avail_bytes{method="/data",fstype="ext4"} 250294
```

我们会看到 collector 输出如下内容。

```
Metric #0
Descriptor:
     -> Name: node_filesystem_avail_bytes
     -> Description: Available bytes in filesystems
     -> Unit: 
     -> DataType: Gauge
NumberDataPoints #0
Data point attributes:
     -> fstype: STRING(ext4)
     -> method: STRING(/data)
StartTimestamp: 1970-01-01 00:00:00 +0000 UTC
Timestamp: 2022-06-23 07:42:07.117 +0000 UTC
Value: 250294.000000
```

这里的 `DataType` 被设为 `Gauge`。`Gauge` 是 OpenTelemetry 的默认转换类型，所以当 Prometheus 抓取数据里缺少 `# TYPE` 行时，结果就是 gauge。Prometheus 实际上并不使用类型信息本身（它内部不区分 counter 和 gauge），因此有些 exporter 会舍弃这两行注释，让抓取更高效。这会导致所有 OpenTelemetry 指标都变成 gauge。

### Histogram

一个被这样抓取的 Prometheus histogram：

```
# HELP http_request_duration_seconds Histogram of latencies for HTTP requests.
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{handler="/",le="0.1"} 25547
http_request_duration_seconds_bucket{handler="/",le="0.2"} 26688
http_request_duration_seconds_bucket{handler="/",le="0.4"} 27760
http_request_duration_seconds_bucket{handler="/",le="1"} 28641
http_request_duration_seconds_bucket{handler="/",le="3"} 28782
http_request_duration_seconds_bucket{handler="/",le="8"} 28844
http_request_duration_seconds_bucket{handler="/",le="20"} 28855
http_request_duration_seconds_bucket{handler="/",le="60"} 28860
http_request_duration_seconds_bucket{handler="/",le="120"} 28860
http_request_duration_seconds_bucket{handler="/",le="+Inf"} 28860
http_request_duration_seconds_sum{handler="/"} 1863.80491025699
http_request_duration_seconds_count{handler="/"} 28860
```

在 OpenTelemetry 中通过 Logging Exporter 会呈现为：

```
Metric #0
Descriptor:
     -> Name: prometheus_http_request_duration_seconds
     -> Description: Histogram of latencies for HTTP requests.
     -> Unit: 
     -> DataType: Histogram
     -> AggregationTemporality: AGGREGATION_TEMPORALITY_CUMULATIVE
HistogramDataPoints #0
Data point attributes:
     -> handler: STRING(/)
StartTimestamp: 2022-06-23 07:54:07.117 +0000 UTC
Timestamp: 2022-06-23 07:54:07.117 +0000 UTC
Count: 28860
Sum: 1863.804910
ExplicitBounds #0: 0.100000
ExplicitBounds #1: 0.200000
ExplicitBounds #2: 0.400000
ExplicitBounds #3: 1.000000
ExplicitBounds #4: 3.000000
ExplicitBounds #5: 8.000000
ExplicitBounds #6: 20.000000
ExplicitBounds #7: 60.000000
ExplicitBounds #8: 120.000000
Buckets #0, Count: 25547
Buckets #1, Count: 1141
Buckets #2, Count: 1072
Buckets #3, Count: 881
Buckets #4, Count: 141
Buckets #5, Count: 62
Buckets #6, Count: 11
Buckets #7, Count: 5
Buckets #8, Count: 0
Buckets #9, Count: 0
```

可以看到在 OpenTelemetry 中创建了一个 histogram，但有一件事我们做不到：包含最小值和最大值（OpenTelemetry 支持，而 Prometheus 不支持）。

### Summary

一个被这样抓取的 Prometheus summary：

```
# HELP prometheus_rule_evaluation_duration_seconds The duration for a rule to execute.
# TYPE prometheus_rule_evaluation_duration_seconds summary
prometheus_rule_evaluation_duration_seconds{quantile="0.5"} 6.4853e-05
prometheus_rule_evaluation_duration_seconds{quantile="0.9"} 0.00010102
prometheus_rule_evaluation_duration_seconds{quantile="0.99"} 0.000177367
prometheus_rule_evaluation_duration_seconds_sum 1.623860968846092e+06
prometheus_rule_evaluation_duration_seconds_count 1.112293682e+09
```

会得到一个 OpenTelemetry 指标，通过 Logging Exporter 输出为：

```
Metric #3
Descriptor:
     -> Name: prometheus_rule_evaluation_duration_seconds
     -> Description: The duration for a rule to execute.
     -> Unit: 
     -> DataType: Summary
SummaryDataPoints #0
StartTimestamp: 2022-06-23 07:50:22.117 +0000 UTC
Timestamp: 2022-06-23 07:50:22.117 +0000 UTC
Count: 1112293682
Sum: 1623860.968846
QuantileValue #0: Quantile 0.500000, Value 0.000065
QuantileValue #1: Quantile 0.900000, Value 0.000101
QuantileValue #2: Quantile 0.990000, Value 0.000177
```

可以看到这里选中的是 OpenTelemetry 的 `Summary` 指标类型——记住它是专为 Prometheus 集成而显式创建的，不应在别处使用。它和 histogram 的输出类似，但列出的是分位数而不是显式的桶和桶计数。在这个例子里看起来我们丢了一些精度，但别担心，这只是 Logging Exporter 的格式化输出，下一节我们就会看到。

## 从 OpenTelemetry 转换到 Prometheus

使用 Prometheus Exporter 以便被抓取，或者用 Prometheus Remote Write Exporter 直接 push 到另一个 Prometheus 实例，我们都能把指标从 OpenTelemetry 传输到 Prometheus。这一侧没有什么意外：如果转换受支持，就会在没有任何精度损失的情况下完成。

要记住的一点是，OpenTelemetry 指标有些配置无法直接翻译成 Prometheus 指标，因为 Prometheus 的模型约束严得多。

任何 `AggregationTemporality` 为 `DELTA` 的指标都会被 Prometheus Exporter 转换回 `CUMULATIVE`（并且会被 Prometheus Remote Write Exporter 拒绝）。Prometheus Remote Write Exporter 也会拒绝 summary 和 histogram 指标，但这些能被 Prometheus Exporter 完美处理。取值为整数的 OpenTelemetry 指标会被转换为浮点值。

举例来说，从 Prometheus Exporter 抓取（此时前面各节的示例都已被摄取）会产生如下结果。你会看到每个值都与前面小节输入的 Prometheus 值完全相同，没有任何保真度损失。

```
​​# HELP http_request_duration_seconds Histogram of latencies for HTTP requests.
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="0.1"} 25547
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="0.2"} 26688
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="0.4"} 27760
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="1"} 28641
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="3"} 28782
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="8"} 28844
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="20"} 28855
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="60"} 28860
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="120"} 28860
http_request_duration_seconds_bucket{handler="/",instance="127.0.0.1:9100",job="node-exporter",le="+Inf"} 28860
http_request_duration_seconds_sum{handler="/",instance="127.0.0.1:9100",job="node-exporter"} 1863.80491025699
http_request_duration_seconds_count{handler="/",instance="127.0.0.1:9100",job="node-exporter"} 28860
# HELP http_requests_total Total HTTP requests served
# TYPE http_requests_total counter
http_requests_total{code="200",instance="127.0.0.1:9100",job="node-exporter",method="post"} 907
http_requests_total{code="400",instance="127.0.0.1:9100",job="node-exporter",method="post"} 5
# HELP node_filesystem_avail_bytes Available bytes in filesystems
# TYPE node_filesystem_avail_bytes gauge
node_filesystem_avail_bytes{fstype="ext4",instance="127.0.0.1:9100",job="node-exporter",method="/data"} 250294
# HELP prometheus_rule_evaluation_duration_seconds The duration for a rule to execute.
# TYPE prometheus_rule_evaluation_duration_seconds summary
prometheus_rule_evaluation_duration_seconds{instance="127.0.0.1:9100",job="node-exporter",quantile="0.5"} 6.4853e-05
prometheus_rule_evaluation_duration_seconds{instance="127.0.0.1:9100",job="node-exporter",quantile="0.9"} 0.00010102
prometheus_rule_evaluation_duration_seconds{instance="127.0.0.1:9100",job="node-exporter",quantile="0.99"} 0.000177367
prometheus_rule_evaluation_duration_seconds_sum{instance="127.0.0.1:9100",job="node-exporter"} 1.623860968846092e+06
prometheus_rule_evaluation_duration_seconds_count{instance="127.0.0.1:9100",job="node-exporter"} 1.112293682e+09
# HELP scrape_duration_seconds Duration of the scrape
# TYPE scrape_duration_seconds gauge
scrape_duration_seconds{instance="127.0.0.1:9100",job="node-exporter"} 0.003231334
# HELP scrape_samples_post_metric_relabeling The number of samples remaining after metric relabeling was applied
# TYPE scrape_samples_post_metric_relabeling gauge
scrape_samples_post_metric_relabeling{instance="127.0.0.1:9100",job="node-exporter"} 20
# HELP scrape_samples_scraped The number of samples the target exposed
# TYPE scrape_samples_scraped gauge
scrape_samples_scraped{instance="127.0.0.1:9100",job="node-exporter"} 20
# HELP scrape_series_added The approximate number of new series in this scrape
# TYPE scrape_series_added gauge
scrape_series_added{instance="127.0.0.1:9100",job="node-exporter"} 20
# HELP up The scraping was successful
# TYPE up gauge
up{instance="127.0.0.1:9100",job="node-exporter"} 1
```

转换成 Prometheus 时请记住，我们目前只有两个选项：一是用 Prometheus Exporter，这意味着你所有数据会作为单次抓取暴露出来，序列量大时扩展性不好。第二个选项是用 Prometheus Remote Write Exporter，我们预期它扩展性更好，但只限于 counter 和 gauge，并且不做 `DELTA` 到 `CUMULATIVE` 的转换（它会丢弃这些指标）。

{{< figure src="/images/posts/cncf/238-prometheus-vs-opentelemetry-metrics-a-complete-guide/02-exporters.svg"
    caption="同一个 collector 指标流的两条回写通道：拉取路径能保留 summary 和 histogram，推送路径只认 counter 与 gauge，选错 exporter 会静默丢指标。" >}}

## 做决定的时候

总结一下，Prometheus 和 OpenTelemetry 提供了角度略有不同的指标实现。Prometheus 是事实上的标准，覆盖指标的创建、存储和查询；OpenTelemetry 更新，只覆盖指标的生成。不过它也能用同一套 SDK 支持 traces 和 logs。

你主要可以在两者之间转换而不损失精度——但值得知道的是，有些指标类型会略有变化。例如，所有 OpenTelemetry 的 `DELTA` 指标在作为 Prometheus 指标导出前都会被转成 `CUMULATIVE`，而 Prometheus 在加上支持之前无法表示 OpenTelemetry 的指数直方图（希望很快就会有）。

大多数组织很可能会混用标准。但如果你在纠结该采用哪一个，我们建议权衡你的优先级：你更看重稳定性还是灵活性？你打算采集 traces、logs 和 metrics，还是只做指标就够了？

Prometheus 会给你一个久经考验的系统。OpenTelemetry 则是一个更广阔、更灵活的标准。最终决定只取决于你，但我们希望这篇文章给了你一些有用的线索。

如果你正在为 Prometheus 指标寻找长期存储，可以看看 [Promscale](https://www.timescale.com/promscale)，这是一个构建在 PostgreSQL 与 TimescaleDB 之上的可观测性后端。它与 Prometheus 无缝集成，100% 兼容 PromQL，支持多租户和 OpenMetrics exemplars。

- Promscale 是开源项目，可以免费使用。[查看我们的文档](https://docs.timescale.com/promscale/latest/installation/)了解在 Kubernetes、Docker 或你的虚拟机上的安装方法。

> 💡 **译注**：文中最容易被忽略的一句是「Prometheus 实际上并不使用类型信息本身（它内部不区分 counter 和 gauge）」。这解释了两件后果：其一，如果 exporter 为了省字节省掉了 `# TYPE` 行，OpenTelemetry 会把所有指标都当成 gauge，于是 `rate()` 这类只对 counter 有意义的运算在 OTel 侧就失去了类型依据；其二，counter 的「单调性」是抓取约定而不是存储事实，所以转换时必须靠 `IsMonotonic` 标记来补回语义——这也是 `StartTimestamp` 存在的理由，它给下游一个判断「counter 是否重置过」的锚点。

## 总结

- **先分清「系统」与「管线」**：Prometheus 自带存储和 PromQL，OTel 只管生产与搬运。这决定了 OTel 指标迟早要落到某个 Prometheus 兼容后端里，选型问题其实是「谁来存储」而不是「谁来采集」。
- **Prometheus 是 OTel 的严格子集**：四种类型全部可表达；反向不成立——`DELTA`、整数、指数直方图在 Prometheus 侧目前无解（前两者被强制改写，第三者会被丢）。
- **混用时的默认配置**：把 temporality 固定为 `CUMULATIVE`，只用 Prometheus 支持的类型，暂时回避 exponential histogram——这三条能避开绝大多数静默失真。
- **选 exporter 就是选损失面**：Prometheus Exporter 保真但只能被单次抓取、大规模下扩展性差；Remote Write Exporter 能扩展，但只支持 counter/gauge 且会丢弃 `DELTA`。
- **容易踩的坑**：以为「无损转换」是双向对称的；以及忽略了 `Unit` 在 Prometheus → OTel 方向永远为空——单位在 Prometheus 里是名字的一部分，转换器解不出来。
- **一句话**：如果你的栈里已经有 Prometheus，OTel 值得加进来当统一采集层，但别指望它能替掉 Prometheus 的存储与查询。
