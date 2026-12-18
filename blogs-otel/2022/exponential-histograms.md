# 指数直方图：更好的数据，零配置

> 原文标题：Exponential Histograms: Better Data, Zero Configuration
> 原文链接：<https://opentelemetry.io/blog/2022/exponential-histograms/>
> 发布日期：文中未注明

---

## 核心要点

- 示例：HTTP 服务器每秒处理 100 万请求，导出每个请求时间成本过高
- N 个桶需要 2N - 1 个 8 字节值
- N 个桶需要 N + 2 个 8 字节值
- 桶边界：(base^i, base^(i+1)]

## 导读

直方图是可观测性工具箱中的一种强大工具。OpenTelemetry 支持直方图，因为它能够高效地捕获和传输测量值的分布，从而支持[百分位数](https://en.wikipedia.org/wiki/Percentile)等统计计算。（全文分 5 个小节展开。）

---

在实践中，直方图有几种变体，每种都有各自表示桶（bucket）和桶计数的策略。OpenTelemetry 首个稳定的指标发行版包含了显式桶直方图（explicit bucket histogram），而如今 OpenTelemetry 正在引入一种新的指数桶直方图（exponential bucket histogram）选项。这种令人兴奋的新格式会自动调整桶以反映测量值，并且在网络传输时更加紧凑。本文深入探讨指数桶直方图的细节，解释它的工作原理、解决的问题，以及如何立即开始使用它。

> 💡 **译注**：
> - **桶（bucket）**：直方图中用于划分数值区间的单位，每个桶记录落入该区间的测量值数量（计数）。
> - **显式桶直方图（explicit bucket histogram）**：用户需要显式指定每个桶的边界（如 `[0, 5, 10]`），实现简单但需要人工配置。
> - **指数桶直方图（exponential bucket histogram）**：桶边界按指数（2 的幂）自动计算，无需手动设定边界，能自适应测量值的量级与范围。

## OpenTelemetry 指标简介

在谈论指数桶直方图之前，让我们先快速回顾一下 OpenTelemetry 指标的一些通用概念。如果你已经很熟悉了，可以跳到[直方图的构成](#直方图的构成)。

指标表示对大量测量值的聚合。我们之所以使用指标，是因为逐个导出和分析测量值往往代价过高，难以承受。想象一下，一个每秒处理一百万个请求的 HTTP 服务器，若要导出每个请求的耗时，其成本有多高！指标通过对测量值做聚合来降低数据量，同时保留有意义的信息。

与 tracing（以及不久后的日志）一样，OpenTelemetry 指标也分为 [API][] 和 [SDK][]。API 用于为代码做插桩。应用开发者可以用 API 编写针对自己领域的自定义插桩，但更常见的做法是安装针对所用库或框架的预构建插桩。SDK 用于配置由 API 收集的数据如何处理。这通常包括对数据进行处理并将其导出到进程外以供分析，通常是导出到某个可观测性平台。

指标的 API 入口是 [meter provider][]。它为不同的作用域（scope）提供 meter，作用域只是应用代码的一个逻辑单元。例如，HTTP 客户端库的插桩与数据库客户端库的插桩会有不同的作用域，因此也会使用不同的 meter。你通过 meter 获取 instrument（仪表），再通过 instrument 上报测量值，测量值由一个数值和一组属性组成。以下 Java 代码片段展示了这一流程：

```java
OpenTelemetry openTelemetry = // 声明 OpenTelemetry 实例
Meter meter = openTelemetry.getMeter("my-meter-scope");
DoubleHistogram histogram =
    meter
        .histogramBuilder("my-histogram")
        .setDescription("The description")
        .setUnit("ms")
        .build();
histogram.record(10.2, Attributes.builder().put("key", "value").build());
```

SDK 提供了 meter provider、meter 和 instrument 的实现。它聚合 instrument 上报的测量值，并根据应用配置将其作为指标导出。

OpenTelemetry 指标目前有六种 [instrument][] 类型：counter、up down counter、histogram、async counter、async up down counter 和 async gauge。请仔细考虑选择哪种 instrument 类型，因为每种类型都隐含了关于所记录测量值性质及分析方式的信息。例如，当你想计数某些东西、且这些值的总和比单个值更重要时（如跟踪通过网络发送的字节数），应使用 counter。当测量值的分布与分析相关时，应使用 histogram。例如，histogram 是跟踪 HTTP 服务器响应时间的自然选择，因为分析响应时间的分布有助于评估 SLA 和识别趋势。如需了解更多，请参阅 [instrument selection][] 指南。

我前面提到 SDK 会聚合来自 instrument 的测量值。每种 instrument 类型都有默认的聚合策略（或简称 [aggregation][]），反映了由 instrument 类型选择所隐含的测量值用途。例如，counter 和 up down counter 聚合为值之和。histogram 聚合为直方图聚合。（注意 histogram 既是 [一种 instrument 类型][]，也是一种 [聚合][histogram-aggregation]。）

## 直方图的构成

什么是直方图？先不谈 OpenTelemetry，我们对直方图都有一定了解。它由桶和每个桶内的出现次数组成。

例如，一个直方图可以跟踪两个六面骰子点数之和被掷出的次数，每个可能的结果（2 到 12）各有一个桶。在大量投掷后，你预期 7 这个桶的计数最高，因为掷出总和为 7 的概率最大；而 2 和 12 这两个桶的计数最低，因为它们出现的概率最小，如下例所示。

![histogram outcomes 200 rolls two 6 sided dice](<https://opentelemetry.io/blog/2022/exponential-histograms/histogram-outcomes-200-rolls-two-6-sided-dice.webp)

OpenTelemetry 有两种类型的直方图。先从相对简单的 [显式桶直方图][] 说起。它的桶边界在初始化时被显式定义。例如，如果你配置边界为 _[0,5,10]_，则有 _N+1_ 个桶，边界为 _(-∞, 0],(0,5],(5,10],(10,+∞]_。每个桶跟踪落入其边界内的值的出现次数。此外，直方图还跟踪所有值的总和、所有值的计数、最大值和最小值。完整定义请参阅 [opentelemetry-proto][explicit bucket histogram proto]。

在讨论第二种直方图之前，先停下来想一想：当数据以这种方式组织时，你能回答哪些问题。假设你用直方图跟踪响应请求所花费的毫秒数，你可以确定：

- 请求数量。
- 最小、最大和平均请求延迟。
- 延迟低于某个桶边界的请求百分比。例如，如果桶边界是 _[0,5,10]_，你可以取桶 _(-∞,0],(0,5],(5,10]_ 的计数之和除以总计数，来确定延迟低于 10 毫秒的请求百分比。如果你有"99% 的请求在 10 毫秒以内完成"的 SLA，就能判断是否达标。
- 通过分析分布来发现模式。例如，你可能发现大多数请求很快完成，但有少量请求耗时很长，从而拉低了平均值。

OpenTelemetry 的第二种直方图是 [指数桶直方图][]。指数桶直方图同样有桶和桶计数，但不是显式定义桶边界，而是基于指数尺度计算边界。更具体地说，每个桶由索引 _i_ 定义，其边界为 _(base\*\*i, base\*\*(i+1)]_，其中 _base\*\*i_ 表示 _base_ 的 _i_ 次方。base 由一个可调节的比例因子（scale factor）派生，以适应所上报测量值的范围，等于 _2\*\*2\*\*-scale_。桶索引必须是连续的，但可以定义一个非零的正或负偏移量。例如，在 scale 为 0 时，_base = 2\*\*2\*\*-0 = 2_，索引 _[-2,2]_ 的桶边界定义为 _(.25,.5],(.5,1],(1,2],(2,4],(4,8]_。通过调整 scale，你可以表示大大小小的值。与显式桶直方图一样，指数桶直方图也跟踪所有值的总和、所有值的计数、最大值和最小值。完整定义请参阅 [opentelemetry-proto][exponential bucket histogram proto]。

## 为什么要使用指数桶直方图

表面上看，指数桶直方图与显式桶直方图差别不大。但实际上，它们细微的差异带来了截然不同的效果。

**指数桶直方图是一种更紧凑的表示。** 显式桶直方图用一个桶计数列表和 _N-1_ 个桶边界列表来编码数据，其中 _N_ 是桶数。每个桶计数和桶边界都是 8 字节的值，因此一个 _N_ 桶的显式桶直方图编码为 _2N-1_ 个 8 字节值。

相比之下，指数桶直方图的桶边界是基于一个比例因子和一个定义起始索引的偏移量计算得出的。每个桶计数是 8 字节的值，因此一个 _N_ 桶的指数桶直方图编码为 _N+2_ 个 8 字节值（_N_ 个桶计数加 2 个常量）。当然，这两种表示在网络传输时通常都会做压缩，因此可能进一步减小体积，但指数桶直方图在信息量上本质上更少。

**指数桶直方图基本上是免配置的。** 显式桶直方图需要一组显式定义的桶边界，需要在某处配置。系统提供了一组 [默认][显式桶直方图] 边界，但直方图的使用场景千差万别，很可能需要调整边界以更好地反映你的数据。view API 可以帮助实现这一点，提供了选择特定 instrument 并重新定义显式桶直方图聚合桶边界的机制。

相比之下，指数桶直方图唯一可配置的参数是桶数，正值默认为 160。实现会根据记录值的范围和可用桶数自动选择比例因子，以最大化记录值周围的桶密度。这一点的实用价值怎么强调都不为过。

指数桶直方图**自动根据测量值的量级和范围调整**，捕获高密度的值分布，无需任何配置。同一个直方图既能捕获纳秒级测量值，也能同样出色地捕获秒级测量值。无论量级如何，都能保持保真度。

考虑跟踪 HTTP 请求时间（毫秒）的场景。使用显式桶直方图时，你需要猜测桶边界，希望它能准确捕获值的分布。但如果条件变化、延迟飙升，你的假设可能不再成立，所有值可能挤到同一个桶里。突然间，你就失去了对数据分布的可见性。你知道延迟整体偏高，但无法知道有多少请求是偏高但可容忍的、又有多少极其缓慢。相比之下，使用指数桶直方图时，scale 会自动适应延迟飙升，选择最优的桶范围。即使测量值范围很大，你也能保留对分布的洞察力。

## 示例场景：显式桶直方图 vs. 指数桶直方图

让我们通过一个完整的演示来把所有内容串联起来，比较显式桶直方图与指数桶直方图。我编写了一些 [示例代码][] 来模拟以毫秒为单位跟踪 HTTP 服务器的响应时间。它将一百万个样本分别记录到使用默认桶的显式桶直方图和使用一定桶数的指数桶直方图，使两者经 [OTLP][] 编码、Gzip 压缩后的载荷大小大致相同。通过反复试验，我确定约 40 个指数桶的载荷大小与 11 个桶的默认显式桶直方图相当。（你的结果可能有所不同。）

我希望样本分布能反映实际 HTTP 服务器中可能看到的情况，不同操作对应不同的响应时间带。看起来类似这样：

![target probability distribution response time](<https://opentelemetry.io/blog/2022/exponential-histograms/target-probability-distribution-response-time.webp)

为此，我使用了多种不同的概率分布，每种对应曲线中的一个带，各占一定比例的样本。

我运行了模拟，并通过导出直方图来比较显式桶直方图与指数桶直方图。下面两张图展示了结果。指数桶直方图明显有更多细节，而这些细节在显式桶直方图数量有限的桶中是看不到的。

> **注意：** 这些可视化来自 New Relic 平台，我使用它是因为我是其员工，这是我可视化直方图最方便的方式。每个平台都有自己的存储和检索直方图的机制，通常会对桶做某种有损转换以归一化存储格式——New Relic 也不例外。此外，可视化中并未清晰划分桶，这导致相邻的、计数相同的桶看起来像是同一个桶。

这是毫秒级指数桶直方图：

![millisecond scale exponential bucket histogram](<https://opentelemetry.io/blog/2022/exponential-histograms/millisecond-scale-exponential-bucket-histogram.webp)

这是毫秒级显式桶直方图：

![millisecond scale explicit bucket histogram](<https://opentelemetry.io/blog/2022/exponential-histograms/millisecond-scale-explicit-bucket-histogram.webp)

这个演示对显式桶直方图其实相当宽容，因为我选择在默认桶的最佳范围内上报值（例如 0 到 1000）。下面两个例子展示了当同样的值以纳秒精度而非毫秒精度记录时会发生什么（所有值乘以 10<sup>6</sup>）。这正是指数桶直方图免配置、自动伸缩的特性真正大放异彩之处。在默认显式桶边界下，所有样本都落入了一个桶中。指数桶直方图相比上一个毫秒级示例损失了一些细节，但你仍然能看到响应时间带。

这是纳秒级指数桶直方图：

![nanosecond scale exponential bucket histogram](<https://opentelemetry.io/blog/2022/exponential-histograms/nanosecond-scale-exponential-bucket-histogram.webp)

这是纳秒级显式桶直方图：

![nanosecond scale explicit bucket histogram](<https://opentelemetry.io/blog/2022/exponential-histograms/nanosecond-scale-explicit-bucket-histogram.webp)

## 后续步骤

指数桶直方图是指标的方面的一项强大新工具。虽然在本文发布时各语言实现仍在推进中，但当你使用 OpenTelemetry 指标时，你一定会想启用它。

如果你使用 [opentelemetry-java][]（以及最终其他语言），启用指数桶直方图最简单的方式是通过设置 [环境变量][]，命令如下：

```shell
export OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION=exponential_bucket_histogram
```

如需了解在其他语言中如何启用，请查阅 [插桩][instrumentation] 或 [github.com/open-telemetry][] 上的相关文档。

_本文的一个版本最初发布于 New Relic 博客（[原文链接](https://newrelic.com/blog/best-practices/opentelemetry-histograms)）。_

[api]: /docs/specs/otel/metrics/api/
[sdk]: /docs/specs/otel/metrics/sdk/
[meter provider]: /docs/specs/otel/metrics/api/#meterprovider
[instrument]: /docs/specs/otel/metrics/api/#instrument
[instrument selection]:
  /docs/specs/otel/metrics/supplementary-guidelines/#instrument-selection
[aggregation]: /docs/specs/otel/metrics/sdk/#aggregation
[一种 instrument 类型]: /docs/specs/otel/metrics/api/#histogram
[histogram-aggregation]: /docs/specs/otel/metrics/sdk/#histogram-aggregations
[显式桶直方图]:
  /docs/specs/otel/metrics/sdk/#explicit-bucket-histogram-aggregation
[explicit bucket histogram proto]:
  https://github.com/open-telemetry/opentelemetry-proto/blob/724e427879e3d2bae2edc0218fff06e37b9eb46e/opentelemetry/proto/metrics/v1/metrics.proto#L382
[指数桶直方图]:
  /docs/specs/otel/metrics/sdk/#base2-exponential-bucket-histogram-aggregation
[exponential bucket histogram proto]:
  https://github.com/open-telemetry/opentelemetry-proto/blob/724e427879e3d2bae2edc0218fff06e37b9eb46e/opentelemetry/proto/metrics/v1/metrics.proto#L463
[示例代码]:
  https://github.com/jack-berg/newrelic-opentelemetry-examples/commit/2681bf25518c02f4e5830f89254c736e0959d306
[otlp]: /docs/specs/otlp/
[opentelemetry-java]: https://github.com/open-telemetry/opentelemetry-java
[环境变量]: /docs/specs/otel/metrics/sdk_exporters/otlp/
[instrumentation]: /docs/languages
[github.com/open-telemetry]: https://github.com/open-telemetry

---

## 总结

**关键结论**

- 示例：HTTP 服务器每秒处理 100 万请求，导出每个请求时间成本过高
- N 个桶需要 2N - 1 个 8 字节值
- N 个桶需要 N + 2 个 8 字节值

**行文脉络**

- OpenTelemetry 指标简介
- 直方图的构成
- 为什么要使用指数桶直方图
- 示例场景：显式桶直方图 vs. 指数桶直方图
- 后续步骤

*（本段由正文结构与核心要点自动整理。）*
