# OpenTelemetry Java Metrics 性能对比

> 原文标题：OpenTelemetry Java Metrics Performance Comparison
> 原文链接：<https://opentelemetry.io/blog/2024/java-metric-systems-compared/>
> 发布日期：文中未注明

---

## 核心要点

- 不导出时：内存分配减少 22%-99.7%
- 导出 OTLP 时：内存分配减少 85%-98.4%
- MemoryMode.reusable_data：collect 阶段内存分配减少 99%
- Micrometer/Prometheus：绑定插桩（bound instruments）场景下快 11ns
- OTel：直方图（histogram）场景下快 32ns

## 导读

可以说 OpenTelemetry 最大的价值主张在于：它旨在成为一个语言无关的通用可观测性标准。通过为 traces、metrics 和 logs（profiling 也即将到来！）提供工具，并跨多种流行语言提供实现，OpenTelemetry 通过提供统一的词汇和工具包，降低了多语言团队认知负担。（全文分 5 个小节展开。）

---

虽然这一切都是事实，但今天我想聚焦于一个特定的信号和语言，谈谈 [OpenTelemetry Java][] metrics SDK 的性能。

## Metrics 入门

Metrics 是一个被过度使用的术语，但在可观测性领域，我们用 metrics 来聚合大量离散的测量值。与导出所有单个测量值相比，导出聚合后的数据在数据量方面的占用要小得多。然而，这迫使你放弃某些形式的分析，因为信息在聚合过程中本质上会丢失。

从性能角度来看，记录测量值所需的 CPU/内存是指标系统的一个关键特性，因为你可能需要记录数百万甚至数十亿次测量。此外，将聚合后的 metrics 导出到进程外的 CPU/内存开销也很重要。虽然导出是周期性的，不在应用程序的"热路径"上，但它仍然会消耗资源并可能导致间歇性的性能波动。

### 一个示例

让我们引入一个可以在后续文字中引用的示例。OpenTelemetry 中最有用的 metrics 之一是 [`http.server.request.duration`](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/#metric-httpserverrequestduration)，它记录 HTTP 服务器处理的每个请求的响应延迟测量值，并将它们聚合为一个直方图。每个测量值都有多种属性（或标签、标签、维度）与之关联，但为了简单起见，我们只关注 `http.request.method`、`http.route` 和 `http.response.status_code`。完整详情请参见 [HTTP 语义约定](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/)。由此，你可以计算吞吐量、平均响应时间、最小和最大响应时间、百分位响应时间（即 p95、p99 等），并全部按 HTTP 方法、路由、响应状态码等进行细分。

要为这个指标记录测量值，对于 HTTP 服务器接收的每个请求：

- 在请求生命周期的尽早阶段记录起始时间（延迟会降低指标的准确性）。
- 处理请求并返回响应。
- 在响应返回时立即记录当前时间与最初记录的起始时间之差。这个时长就是请求延迟。
- 从请求上下文中提取 `http.request.method`、`http.route` 和 `http.response.status_code` 属性键的值。
- 向 `http.server.request.duration` 直方图仪器记录一个测量值，包含计算出的请求延迟和属性。

Metrics 系统会将这些测量值聚合为不同的序列，每个序列对应一组不同的属性键值对（`http.request.method`、`http.route`、`http.response.status_code`）。Metrics 会周期性地被采集并导出到进程外。这个导出过程可以是"推送式"的——应用程序按间隔将 metrics 推送到某处，也可以是"拉取式"的——其他进程按间隔从应用程序拉取（或抓取）metrics。在 OpenTelemetry 中，推送是首选方式，因为 OTLP 是一个"推送式"协议。

假设我们有一个简单的 HTTP 服务器，包含以下操作：

- `GET /users`
- `GET /users/{id}`
- `PUT /users/{id}`

这些操作通常返回 200 OK HTTP 状态码，但也可能返回 404（或其他错误）。记录测量值到 `http.server.request.duration` 直方图的 Java 伪代码可能如下：

```java
// 初始化仪器
DoubleHistogram histogram = meterProvider.get("my-instrumentation-name")
    .histogramBuilder("http.server.request.duration")
    .setUnit("s")
    .setExplicitBucketBoundariesAdvice(Arrays.asList(1.0, 5.0, 10.0)) // 将直方图桶边界设置为我们关心的阈值
    .build();

// ... 在代码的其他地方，为每个 HTTP 请求记录一个测量值
histogram.record(22.0, httpAttributes("GET", "/users", 200));
histogram.record(7.0, httpAttributes("GET", "/users/{id}", 200));
histogram.record(11.0, httpAttributes("GET", "/users/{id}", 200));
histogram.record(4.0, httpAttributes("GET", "/users/{id}", 200));
histogram.record(6.0, httpAttributes("GET", "/users/{id}", 404));
histogram.record(6.2, httpAttributes("PUT", "/users/{id}", 200));
histogram.record(7.2, httpAttributes("PUT", "/users/{id}", 200));

// 辅助常量
private static final AttributeKey<String> HTTP_REQUEST_METHOD = AttributeKey.stringKey("http.request.method");
private static final AttributeKey<String> HTTP_ROUTE = AttributeKey.stringKey("http.route");
private static final AttributeKey<String> HTTP_RESPONSE_STATUS_CODE = AttributeKey.stringKey("http.response.status_code");

// 辅助函数
private static Attributes httpAttributes(String method, String route, int responseStatusCode) {
  return Attributes.of(
    HTTP_REQUEST_METHOD, method,
    HTTP_ROUTE, route,
    HTTP_RESPONSE_STATUS_CODE, responseStatusCode);
}
```

到导出时，聚合后的 metrics 会被序列化并发送到进程外。在我们的示例中，我提供了一个简单的输出 metrics 的文本编码。实际应用会使用所用协议定义的编码，如 Prometheus 文本格式或 [OTLP](https://opentelemetry.io/docs/specs/otlp/)。

```text
2024-05-20T18:05:57Z: http.server.request.duration:
  attributes: {"http.request.method":"GET","http.route":"/users/{id}","http.response.status_code":200}
  value: {"count":3,"sum":22.0,"min":4.0,"max":11.0,"buckets":[[1.0,0],[5.0,1],[10.0,1]]}

  attributes: {"http.request.method":"GET","http.route":"/users/{id}","http.response.status_code":404}
  value: {"count":1,"sum":6.0,"min":6.0,"max":6.0,"buckets":[[1.0,0],[5.0,0],[10.0,1]]}

  attributes: {"http.request.method":"GET","http.route":"/users","http.response.status_code":200}
  value: {"count":1,"sum":22.0,"min":22.0,"max":22.0,"buckets":[[1.0,0],[5.0,0],[10.0,0]]}

  attributes: {"http.request.method":"PUT","http.route":"/users/{id}","http.response.status_code":200}
  value: {"count":2,"sum":13.4,"min":6.2,"max":7.2,"buckets":[[1.0,0],[5.0,0],[10.0,2]]}
```

注意 `http.server.request.duration` 指标有四个不同的序列，因为 `http.request.method`、`http.route` 和 `http.response.status_code` 有四种不同的值组合。每个序列都有一个直方图，包含 count（即总数）、sum、min、max，以及一个包含桶边界和桶计数的数组对。

我们的示例是简单的，但想象将其扩展到记录数百万或数十亿次测量。聚合 metrics 的内存和序列化占用与不同序列的数量成正比，且无论记录多少次测量都保持恒定。**这种数据占用与测量次数的解耦，是 metrics 系统的基本价值所在。**

> 💡 **译注**：Histogram（直方图）是 metrics 的一种聚合类型，将测量值按预设的桶边界分布统计。Exponential Histogram（指数直方图）是 OpenTelemetry 的特色——桶边界按指数比例增长，用更少的桶覆盖更宽的值域，在高效性和灵活性之间取得平衡。

## 什么使一个 metrics 系统优秀？

Metrics 系统记录测量值，并将聚合状态采集或导出到进程外。让我们分别考察这两个操作。

在**记录**侧，metrics 系统需要：

- 根据测量值的属性找到要更新的聚合状态。在某些系统中，API 调用者可以请求一个直接持有聚合状态引用的句柄，无需搜索。这些引用有时被称为**绑定仪器（bound instruments）**，因为它们绑定到一组特定的属性。通常这不可能做到，因为属性值需要使用应用程序上下文计算（例如在我们的示例中，HTTP 请求属性的值基于请求处理结果来解析）。如果 metrics 系统不支持绑定仪器，或者属性需要用应用程序上下文计算，metrics 系统通常需要在 map 中查找与测量值属性对应的序列。
- 原子性地更新聚合状态，使得如果在另一个线程上发生采集，它永远不会读取到部分更新的状态。
- 记录必须快速且线程安全。测量值预期在应用程序的热路径上记录，因此记录时间直接影响应用程序 SLA。预期多个线程可能同时记录具有相同属性的测量值，因此必须注意确保速度不以牺牲正确性为代价，并应缓解争用。
- 记录不应分配内存。记录发生数百万或数十亿次。如果每次记录都分配内存，系统将面临 GC 抖动，影响应用程序性能。当 metrics 系统达到稳态（即所有序列都已接收过测量值）后，记录测量值应该分配零内存。例外情况是被记录的属性值并非事先已知，必须在记录时从应用程序上下文计算。然而，这些分配应该是最小的，可以说应归因于用户而非 metrics 系统本身。

在**采集或导出**侧，metrics 系统需要：

- 遍历所有不同的序列（即接收测量值的不同属性），读取聚合状态。
- 使用某种协议编码聚合状态以导出到进程外。这可能是 Prometheus 文本格式（由另一个进程周期性拉取和读取），或类似 OTLP 的格式（周期性推送）。
- 每个序列的状态可能需要重置，取决于导出器是否需要具有累积状态（不断递增）的 metrics，还是在每次采集后重置的增量状态。
- 采集必须最小化对记录操作的影响。采集 metrics 意味着读取由不同线程原子更新的聚合 metrics 状态。通常，在性能优先级方面采集让位于记录：采集应努力最小化在热路径上阻塞记录操作的时间。
- 采集应最小化内存分配。采集时一些分配是不可避免的（也许不是……继续阅读了解更多），但确实应该最小化。否则，记录高基数 metrics（即记录大量不同属性集测量值）的系统在采集时会有高内存分配和随后的 GC，导致内存抖动。这可能导致周期性的性能波动，影响应用程序 SLA。

在我们的示例中，我们记录服务器响应的每个 HTTP 请求的时长，以及描述该请求的一组属性。我们查找与属性对应的序列（如果不存在则创建新序列），并原子性地更新它在内存中持有的状态（sum、min、max、桶计数）。采集时，我们读取四个不同序列中每个序列的状态，在我们的简单示例中打印出信息的字符串编码。

## OpenTelemetry Java Metrics

OpenTelemetry Java 项目是一个高性能 metrics 系统，设计为在记录侧快速且无（或在某些情况下低）内存分配，在采集侧内存分配极低。

让我们看看示例并分解幕后发生的事情：

```java
// 记录一个测量值
histogram.record(7.2, httpAttributes("PUT", "/users/{id}", 200));

// 辅助常量
private static final AttributeKey<String> HTTP_REQUEST_METHOD = AttributeKey.stringKey("http.request.method");
private static final AttributeKey<String> HTTP_ROUTE = AttributeKey.stringKey("http.route");
private static final AttributeKey<String> HTTP_RESPONSE_STATUS_CODE = AttributeKey.stringKey("http.response.status_code");

// 辅助函数
private static Attributes httpAttributes(String method, String route, int responseStatusCode) {
  return Attributes.of(
    HTTP_REQUEST_METHOD, method,
    HTTP_ROUTE, route,
    HTTP_RESPONSE_STATUS_CODE, responseStatusCode);
```

每次向直方图仪器记录测量值时，我们传入测量值和属性作为参数。在这个示例中，我们使用应用程序上下文为每个请求计算属性，但如果所有不同的属性集事先已知，它们可以也应该被预分配并保存在常量 `Attributes` 变量中，这能减少不必要的内存分配。但即使属性不能事先知道，属性键也可以。这里我们为出现在属性中的每个 `AttributeKey` 预分配常量。OpenTelemetry Java 的 `Attributes` 实现非常高效，经过了几年的基准测试和优化。

在内部，记录时我们需要查找与序列对应的聚合状态（用 OpenTelemetry Java 的术语即 `AggregatorHandle`）。大部分繁重工作由 `ConcurrentHashMap<Attributes, AggregatorHandle>` 中的查找完成，但有几个细节值得注意：

- 获取 `AggregatorHandle` 的过程经过优化，即使在采集与记录同时在不同线程上进行时也能减少争用。唯一的锁发生在 ConcurrentHashMap 内部，它使用多个锁来减少争用。我们缓存 `Attributes` 的哈希码以节省每次查找的 CPU 周期。
- 当导出器设置 `AggregationTemporality=delta` 时，每个 `AggregatorHandle` 中的状态需要在每次采集后重置。使用对象池来避免每个导出周期重新分配新的 `AggregatorHandle` 实例。
- 每种受支持的[聚合](https://opentelemetry.io/docs/specs/otel/metrics/sdk/#aggregation)都有不同的 `AggregatorHandle` 实现。这些实现都经过优化，尽可能使用低争用工具如 compare and swap、`LongAdder`、`Atomic*` 等，并复用用于跨采集保持状态的任何数据结构。指数直方图实现使用低层位移来计算桶，避免使用 `Math.log`——每纳秒都很重要！

采集时，我们需要遍历所有仪器，并根据用于导出的协议读取和序列化每个 `AggregatorHandle` 的状态。在过去一年左右的时间里，我们做了大量工作来优化采集周期的内存分配。优化来自一个认识：metric [导出器永远不会被并发调用](https://opentelemetry.io/docs/specs/otel/metrics/sdk/#exportbatch)。如果我们周期性地读取 metric 状态并发送给导出器序列化，并确保等待导出完成后再再次读取 metric 状态，那么我们可以安全地复用所有用于传递 metric 状态给导出器的数据结构。当然一些 metric 读取器（如 Prometheus metric 读取器）可能并发读取 metric 状态。对于这些，我们优先考虑安全性和正确性，而非优化的内存分配。

结果是 OpenTelemetry Java 独有的一个可配置选项，称为 `MemoryMode`。`MetricReaders`（或其关联的 `MetricExporter`）根据它们是否并发读取 metric 状态来指定其内存模式。目前你可以通过[环境变量](https://opentelemetry.io/docs/languages/java/configuration/#properties-exporters)选择启用优化的内存行为（我们称之为 `MemoryMode.reusable_data`）。未来，优化的内存模式将默认启用，因为只有特殊情况才需要并发访问 metric 状态。事实证明，持有 metric 状态的对象（OpenTelemetry Java 术语中的 `MetricData`）占采集周期中几乎所有内存分配。通过复用这些对象（以及其他用于保持状态的内部对象），**我们将核心 metric SDK 的内存分配减少了超过 99%**。更多详情请参见[此博客文章](https://medium.com/@asafmesika/optimizing-java-observability-opentelemetrys-new-memory-mode-reduces-memory-allocations-by-99-98-e0062eccdc3f)。

接下来我们将注意力转向 OTLP 序列化性能。OTLP 使用 [protobuf](https://protobuf.dev/) 二进制序列化编码载荷。默认实现要求你先将数据转换为表示 protobuf 消息的生成类。这些类和相关的序列化逻辑需要一个大型依赖（[com.google.protobuf:protobuf-java](https://mvnrepository.com/artifact/com.google.protobuf/protobuf-java/4.26.1) 为 1.7MB），以及中间表示带来的不必要内存分配。几年前，我们手工编写了自己的 OTLP 序列化来避免这些问题，但仍有改进空间：事实证明，生成 OTLP 载荷需要在序列化之前知道请求体的大小。这要求序列化实现遍历数据两次。第一次计算载荷大小，第二次进行序列化。在这个过程中需要做诸如计算 UTF-8 编码和存储其他中间数据等操作，导致内存分配。我们重新设计了 OTLP 序列化，尽可能以无状态方式计算载荷大小并序列化，在不可行的地方复用数据结构。该行为首次在 [opentelemetry-java:1.38.0](https://github.com/open-telemetry/opentelemetry-java/releases/tag/v1.38.0) 中发布，使用之前讨论的相同 MemoryMode 选项进行配置，未来将成为默认值。（注意：序列化优化除了 metrics 之外，同样适用于 OTLP trace 和 log 序列化！）

## 基准测试：OpenTelemetry Java vs. Micrometer vs. Prometheus Java

我们在 OpenTelemetry Java 中做了大量性能工程工作，但与 Java 生态系统中的其他流行 metrics 系统相比如何？让我们将它与两个最流行的（参见 [GitHub stars](https://star-history.com/#prometheus/client_java&open-telemetry/opentelemetry-java&micrometer-metrics/micrometer&Date)）Java metrics 系统进行比较：Micrometer 和 Prometheus。虽然 [Dropwizard Metrics](https://github.com/dropwizard/metrics) 也很流行，但我排除了它，因为它缺乏维度，难以与其他系统比较。

在分享方法论、结果和结论之前，先说说跨系统基准测试比较的一些挑战：

- **没有标准词汇表。** OpenTelemetry 的属性在 Micrometer 中称为 tags，在 Prometheus 中称为 labels。Micrometer 和 Prometheus 有 registry 概念，OpenTelemetry 则有 metric 读取器和 metric 导出器。在有冲突的地方我使用 OpenTelemetry 术语，因为我是 OpenTelemetry 项目的成员。
- **有时没有完美的同类比较。** OpenTelemetry 的指数直方图在 Micrometer 中没有对应物。OpenTelemetry 不支持绑定仪器，而 Micrometer 和 Prometheus 则大量使用。Prometheus 和 Micrometer 支持 OTLP，但 OpenTelemetry 是为之而生的，有一些优势。
- **决定比较什么。** 这些系统允许你做很多不同的事。我在选择基准测试内容时非常有选择性，根据主观判断哪些方面最重要。即便如此，仍有很多原始数据需要梳理。结果包含聚合的可视化辅助来帮助消化数据。
- **我不是所有系统的专家。** 作为 OpenTelemetry Java 的维护者，我了解如何配置和使用它的一切。我按照文档使用 Micrometer 和 Prometheus，但可能遗漏了一些高级用户会知道的配置或使用优化。我不知道我不知道的东西。

### 方法论

以下是方法论描述及如何解读数据：

- 支持这些基准测试的代码可在 [github.com/jack-berg/metric-system-benchmarks](https://github.com/jack-berg/metric-system-benchmarks) 获取，[原始结果数据以 Google Sheet 形式提供](https://docs.google.com/spreadsheets/d/1I2ACFAgzWaa1H5EQx99-rLTro2FHlS44gsWuQsU8Ssw/edit#gid=191407209)。
- 基准测试在我的本地机器上运行，MacBook Pro M1 Max，64GB 内存，运行 Sonoma 14.3.1。
- 有三个不同的基准测试来比较系统的关键方面：
  - 记录：比较记录测量值的 CPU 时间和内存分配。
  - 采集：比较在内存中读取 metric 状态（即不导出）的内存分配。
  - 采集并导出：比较读取 metric 状态并推送到 OTLP 接收器的内存分配。
- 每个基准测试评估多种场景：
  - 比较不同仪器：counter、显式桶直方图（使用 OpenTelemetry 默认桶边界）和指数桶直方图。Micrometer 不支持指数桶直方图。
  - 记录到并从 100 个不同属性集对应的序列中采集。每个属性集有一个键值对，值为随机 26 字符。这反映了我的直觉——基数比属性内容更重要。
  - 比较属性事先已知（结果中标注"Attributes Known"）和事先未知（图表中标注"Attributes Unknown"）的场景，以反映应用程序是否需要使用应用程序上下文计算属性。如果属性事先已知，在支持时获取绑定仪器——OpenTelemetry 不支持绑定仪器，但 Micrometer 和 Prometheus 支持。如果属性事先未知，在记录时计算属性。
  - 在单线程和多线程场景中运行记录基准测试。为简洁起见，下面仅展示单线程结果，因为多线程测试倾向于消除系统间的差异，因为瓶颈从 metric 系统实现决策转移了。
- 对于 OpenTelemetry 场景，启用 `MemoryMode=reusable_data`，因为我们打算在不久的将来将其设为默认值。禁用 exemplars，因为默认只在记录 span 时才记录 exemplars，而我们在隔离比较 metric 系统。
- 使用 [JMH](https://github.com/openjdk/jmh) 运行基准测试。配置基准测试以隔离错误的 CPU 或内存分配。例如，采集基准测试会事先记录所有测量值，因此我们纯粹在评估采集过程。
- 结果按仪器类型分图展示。记录操作在一组图中展示。采集和采集并导出结果在另一组图中展示。

### 结果

以下图表汇总了记录基准测试的结果：

![记录到 counter 的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/record-counter.png)

**图 1：** 记录到 counter 的基准测试结果。

![记录到显式桶直方图的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/record-explicit-histogram.png)

**图 2：** 记录到显式桶直方图的基准测试结果。

![记录到指数桶直方图的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/record-expo-histogram.png)

**图 3：** 记录到指数桶直方图的基准测试结果。

以下图表汇总了采集和采集并导出基准测试的结果：

![从 counter 采集的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/collect-counter.png)

**图 4：** 从 counter 采集的基准测试结果。

![从显式桶直方图采集的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/collect-explicit-histogram.png)

**图 5：** 从显式桶直方图采集的结果。

![从指数桶直方图采集的基准测试结果](<https://opentelemetry.io/blog/2024/java-metric-systems-compared/collect-expo-histogram.png)

**图 6：** 从指数桶直方图采集的基准测试结果。

### 结论

在记录侧，当属性事先已知时，Micrometer 和 Prometheus 对 counter 有 11ns 的优势，通过使用绑定仪器获取聚合状态的直接引用来避免 map 查找（OpenTelemetry 不支持）。尽管如此，OpenTelemetry 对显式桶直方图有 32ns 的优势。这可能是因为 Micrometer 和 Prometheus 试图计算比 OpenTelemetry 直方图的 sum、min、max 和桶计数更多的汇总值。当属性事先未知时，优势减小。

当属性值事先已知时，所有系统在记录时都不分配内存。这很好，应该是任何严肃 metrics 系统的基本要求。当属性值事先未知（即从应用程序上下文计算）时，OpenTelemetry 的内存分配始终少于 Prometheus 和 Micrometer。OpenTelemetry 显然针对此场景做了优化，而 Micrometer 和 Prometheus 则侧重于属性值事先已知和绑定仪器。我认为在大多数情况下属性值事先是不可知的，这使 Micrometer 或 Prometheus 的优势被边缘化。尽管如此，这仍是 OpenTelemetry 潜在的改进领域。

在采集侧，OpenTelemetry 以极低的内存分配大放异彩。在不导出的采集时，OpenTelemetry 的内存分配比 Micrometer 和 Prometheus 少 22% 到 99.7%。在通过 OTLP 采集并导出时，OpenTelemetry 的内存分配比 Micrometer 和 Prometheus 少 85% 到 98.4%。注意，Prometheus 直接使用 OpenTelemetry 的 OTLP 导出器库，但没有 OpenTelemetry 通过垂直整合（即导出器和核心 metrics 系统协同工作以实现最优结果）能够实现的优化。Micrometer 的 OTLP 支持在序列化前将内存中的 Micrometer 表示转换为生成的 Java 类，这很方便但从性能角度来看是次优的。

总体而言，这是三个严肃的 metrics 系统。在记录方面，它们都表现出色——这是所有系统投入性能工程的证明。在完成一系列优化后，OpenTelemetry 在采集方面表现突出。其更低的内存分配将惠及每个应用，但对高基数和有严格性能 SLA 的应用尤为重要。

如果你正在阅读本文并考虑 Java metrics 系统，我希望你选择 [OpenTelemetry Java][]。它本身是一个强大且高性能的工具，同时还附带有其他关键可观测性信号的 API、[丰富的插桩生态系统](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/9b99a549b7e1f4b180625a2771706d7170a7e949/docs/supported-libraries.md?from_branch=main)、[多种其他语言的实现](https://opentelemetry.io/docs/languages/)，以及一个完善的[开放治理结构](https://github.com/open-telemetry/community)。

## 致谢

感谢所有 [opentelemetry-java 贡献者](https://github.com/open-telemetry/opentelemetry-java/graphs/contributors)，帮助我们走到了今天，特别是当前和前任的[维护者和审批者](https://github.com/open-telemetry/opentelemetry-java?tab=readme-ov-file#contributing)。特别感谢 [Asaf Mesika](https://github.com/asafm) 不断将标准推向更高。

[OpenTelemetry Java]: /docs/languages/java/

---

## 总结

**关键结论**

- 不导出时：内存分配减少 22%-99.7%
- 导出 OTLP 时：内存分配减少 85%-98.4%
- MemoryMode.reusable_data：collect 阶段内存分配减少 99%

**行文脉络**

- Metrics 入门
- 什么使一个 metrics 系统优秀？
- OpenTelemetry Java Metrics
- 基准测试：OpenTelemetry Java vs. Micrometer vs. Prometheus Java
- 致谢

*（本段由正文结构与核心要点自动整理。）*
