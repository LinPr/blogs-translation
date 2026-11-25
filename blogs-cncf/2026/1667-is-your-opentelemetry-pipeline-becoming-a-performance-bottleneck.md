# 你的 OpenTelemetry 流水线正在变成性能瓶颈吗？

> 原文标题：Is your OpenTelemetry pipeline becoming a performance bottleneck?
> 原文链接：https://www.cncf.io/blog/2026/11/17/is-your-opentelemetry-pipeline-becoming-a-performance-bottleneck/
> 发布日期：2026-11-17

---

## 核心要点

- 遥测不是免费的：每个创建的 span、每个附加的 attribute、每次批量导出都在消耗资源；配置不当的流水线会带来显著的 CPU、内存、网络和存储成本，极端情况下「观测系统的系统」自己成了性能问题。
- 别相信单一的开销百分比——两个应用用同样的插桩库，结果可能相差很大，取决于请求吞吐、attribute 数量、运行时行为和每请求生成的 span 数。
- Collector 侧五个最常见的浪费来源：批处理配置不当、多余 resource attribute、接收器轮询过频、导出全部 trace、`memory_limiter` 放得太靠后。
- `sending_queue` 内联 batching 已取代独立的 `batch` processor（后者已弃用）：`min_size: 8192` 与 `flush_timeout: 200ms` 是**文档默认值，不是通用性能建议**；开启内联批处理后还需把 `sizer` 从默认的 `requests` 改成 `items`，否则未批量的突发会先占满队列。
- 架构层面的四条实践：采集与集中处理分层（edge + gateway 两级）、尽早削减数据量、为内存压力和后端故障做规划、按信号的特性扩容（tail sampling 要求同一 trace 的 span 落到同一实例）。
- 优化效果最好的一步发生在数据到达 Collector **之前**：instrumentation 应该回答有意义的运维问题，而不是「因为它能被采集所以全采」。

## 导读

这篇文章来自作者在 Cloud Native Days Austria 2026 的演讲《How to Defeat OTel's Silent Killer: The Performance Overhead》，主题是构建可观测性时最容易被忽略的一笔账：**采集遥测本身的成本**。她用一个合成数据生成器 Telemetrygen 逐项隔离出 Collector 的五种典型浪费，再把这些局部结论放回 Kubernetes 生产架构里讨论。读完你会得到两样东西：一份可以立刻对照自查的配置清单，以及一个判断标准——什么时候该怀疑自己的观测流水线，而不是被观测的应用。

---

在 [Cloud Native Days Austria](https://cloudnativedays.at/) 2026 上，我做了一场题为 [*How to Defeat OTel's Silent Killer: The Performance Overhead*](https://www.youtube.com/watch?v=OolHw9MJ37Y&list=PLcMwH4f9MXB4&index=5) 的演讲，探讨一个在构建可观测性流水线时很容易被忽略的问题：采集遥测本身的成本。

[OpenTelemetry](https://opentelemetry.io/) 已经成为云原生可观测性的基石，为生成、收集、处理和导出 metrics、logs 和 traces 提供了标准化的 API、SDK 与工具链。但是，插桩与遥测处理并不是免费的。每一个创建的 span、每一个附加的 attribute、每一次批量导出，都在消耗资源。

随着应用规模扩大，配置不当的遥测流水线会带来可观的 CPU 占用、内存压力、网络流量和存储成本。在某些情况下，负责观测某个系统的基础设施本身，会变成它自己的性能问题。

好消息是：这些开销中的很大一部分是可以被理解、被度量、被降低的，而不需要牺牲工程师赖以工作的可见性。

## OpenTelemetry 的开销从哪来

讨论 OpenTelemetry 性能时，我们常常把注意力放在应用侧的 SDK 上。然而成本并不止于插桩。

整条遥测流水线都在贡献资源消耗：从生成 span、采集 metrics，到处理、导出和存储数据。

插桩开销还取决于工作负载。两个使用相同插桩库的应用，可能因为请求吞吐、attribute 数量、运行时行为以及每请求生成的 span 数量不同，得到差别很大的结果。

这就是为什么依赖单一的开销百分比会产生误导。我们真正该检查的是 CPU 消耗、内存使用、应用延迟、遥测数据量，以及 Collector 在负载下的行为。

应用安全性与遥测完整性之间还存在一个重要的取舍。当流水线过载时，背压和内存保护机制可以保护应用与 OpenTelemetry Collector，但它们也可能导致遥测被拒绝或丢弃。

目标并不是简单地最小化资源消耗，而是在保持有用的可观测性的同时，让它的运行成本可预测。

> 💡 **译注**：为什么「背压保护」在这里算成本而不是功能？因为保护机制一旦生效，遥测就**静默地不完整**了——采样率、丢弃计数这些信息本身也要上报，否则你看到的就是一条看起来很平滑、实际缺了数据的曲线。这也是后文反复强调「先把流水线当成生产系统来度量」的原因：可观测性的失效方式是「安静地少给你东西」，而不是报错。

## 深入 Collector：五个常见配置问题

为了做演示，我使用了 [Telemetrygen](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/cmd/telemetrygen)——一个生成合成遥测的 OpenTelemetry 工具——来考察 Collector 配置如何影响资源消耗。

调查聚焦于五个常见的不必要开销来源。

### 1. 低效的批处理

频繁导出小批量遥测会增加序列化工作、导出请求数和网络开销。

OpenTelemetry Collector 会在导出器的发送队列内部先把遥测归组，再发往下游，从而把这份工作摊薄到更大的载荷上。（注意：历史上这件事由独立的 batch processor 承担，它现在已被[弃用](https://opentelemetry.io/blog/2026/collector-batching-migration/)，改用导出器内置的 batch 能力。）

然而，批处理参数应当反映实际负载。**更大的批次并不自动更好**：它们会增加缓冲需求，并影响导出延迟。

```
exporters:
  otlp_grpc:
    endpoint: "otel-backend:4317"
    sending_queue:
      enabled: true
      sizer: items       
      queue_size: 100000 
      batch:
        enabled: true
        min_size: 8192
        flush_timeout: 200ms
```

在导出器的 `sending_queue` 里配置 batch，会在把 spans、metrics 或 logs 转发到下游之前先把它们归组，从而提升压缩效率与耐久性，同时降低导出开销。当达到配置的尺寸阈值，或超时到期时，批次就会被发送。

在这个例子里，`min_size: 8192` 让批次达到 8,192 条时触发导出，而 `flush_timeout: 200ms` 则无论批次大小如何都会触发导出。批处理一旦启用，这些取值就是 Collector 的**文档默认值**，而不是通用的性能推荐值。（注意：由于在这个架构里未批量的请求会先进入队列，本例把 `sizer` 从默认的 `requests` 改成了 `items`，并把 `queue_size` 设为 100000，以防较小的、未批量的突发把队列挤爆。）

要点是**度量批处理对资源消耗和吞吐的实际影响**，而不是照抄示例配置。

### 2. 多余的 resource attribute

[Resource attribute](https://opentelemetry.io/docs/specs/semconv/resource/host/)为「是谁在产生遥测」提供了有价值的上下文。但采集并转发没人使用的 attribute，会增大载荷、推高下游处理成本。

举例来说，一个应用为了排障可能需要 `host.name`、`host.arch` 和 `os.type`，但不需要 `host.cpu.model.name` 或 `host.cpu.cache.l2.size` 这类详细硬件信息。

OpenTelemetry Collector 的 [resource detection processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/resourcedetectionprocessor/README.md)让工程师可以配置采集哪些系统 attribute。关闭不需要的 attribute 能降低遥测数据量和处理开销，不过它对存储和 cardinality 的影响取决于后端。

**一个实际例子**：保留 hostname 和操作系统类型，当这些细节对排障没有帮助时，关掉 CPU 型号和缓存的元数据。

### 3. 过于激进的接收器轮询

基础设施类接收器按配置的间隔采集 metrics，往往与应用流量无关。

每隔几秒轮询一次[主机指标](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/hostmetricsreceiver/README.md)、容器统计、数据库和网络服务，即便应用相对空闲，也会持续产生工作。

在运维要求允许的前提下，把采集间隔从 10 秒提高到 30 秒，可以减少采集频率以及随之而来的开销。

这带来一个取舍：更低的轮询频率意味着更低的时间分辨率。合适的间隔取决于指标变化的速度，以及它在排障或告警中的用途。

### 4. 导出每一条 trace

并非每一个成功的请求都需要留下一条被保留的 trace。

导出全部 trace 会消耗可观的带宽、Collector 资源和后端容量，在高吞吐应用里尤其明显。

采样提供了控制这个数据量的手段。

[头部采样](https://opentelemetry.io/docs/concepts/sampling/#head-sampling)很早就做决定，从而减少下游工作。[尾部采样](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor)则在观察到一条 trace 的更多内容之后再做决定，因而可以实现「保留错误请求」或其他有诊断价值的请求这类策略。

这些策略会保留带有 error 状态的 trace，同时按概率采样 5% 的 trace，其中可能还包括一些额外的错误 trace。但尾部采样并不免费：它需要先把 trace 数据缓冲起来，直到能做出判断，这会引入额外的内存和处理开销。

选择采样策略，就是在成本、诊断价值，以及做采样决策所需的资源之间做平衡。

### 5. 内存保护上得太晚

OpenTelemetry Collector 包含一个 `memory_limiter` processor，用来帮助管理内存压力。

**processor 的顺序很关键。** 当富化和转换类 processor 排在内存限制之前时，Collector 可能对那些随后因内存压力被拒收的遥测白做了一堆工作。

内存限制是一种保护机制，本身不是性能优化。它的目的是在压力下提升稳定性，而不一定降低正常运行时的 CPU 消耗。把 [memory limiter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/memorylimiterprocessor/README.md) 放在流水线靠前的位置，有助于在更昂贵的处理之前施加保护。

有一点很重要：memory limiter 不能替代合适的资源限制和容量规划。当内存压力过大时，它会拒收进入的数据，而接收器必须正确处理这种行为，才能避免不必要的遥测丢失。

## 从本地实验到生产架构

优化单个 Collector 只是解决方案的一部分。

在 Kubernetes 中，随着应用扩缩、部署变更和流量增长，遥测负载会显著波动。一个在合成负载下表现良好的 Collector 配置，在生产中可能表现完全不同。

下面是一些有助于应对这些挑战的架构实践。

1. **把采集与集中处理分开。** 两级架构可以用轻量的边缘 Collector 做本地采集，用网关 Collector 承担更昂贵的处理。这样流水线的不同部分可以按各自的负载独立扩缩。
2. **尽早控制遥测数据量。** 过滤无用 attribute、移除不需要的数据、避免过高的 cardinality，都能减少向下游处理和传输的信息量。这些决定应当保留调试和关联所需的上下文。
3. **为内存压力和后端故障做规划。** Kubernetes 的内存限制、Collector 的内存保护、有界队列和重试机制各有不同用途。持久化队列可以提升后端临时故障期间的韧性，但它们仍需要容量规划，也无法保证在所有故障场景下都送达。
4. **按信号特有的要求扩容。** 水平扩容可以提升吞吐，但有状态的处理需要额外考虑。举例来说，尾部采样通常要求属于同一条 trace 的 span 到达同一个处理实例。

这些架构决策与调优单个 processor 同样重要。

{{< figure src="/images/posts/cncf/1667-is-your-opentelemetry-pipeline-becoming-a-performance-bottleneck/01-two-tier.svg"
    caption="两级架构的分工：edge 侧只做轻量采集与削减（代价低、可随节点扩缩），gateway 侧承担需要状态的处理（tail sampling、批量富化）；tail sampling 的有状态性决定了它必须按 trace ID 路由到固定实例，而不能简单轮询。" >}}

## 别忘了插桩

最有效的优化之一，发生在遥测到达 Collector 之前。

插桩应该回答有意义的运维问题，而不是仅仅因为「能采」就全都采。过多的 span、高 cardinality 的 attribute 以及不必要的插桩，会放大整条流水线的资源消耗。

对 metrics 而言，包含无界取值（例如唯一请求 ID）的 attribute 会产生大量不同的时间序列。对 traces 和 logs 而言，过多的 attribute 和 event 会增大载荷，并可能影响后端的处理或索引成本。

### 为什么演示里我选了 Telemetrygen

在准备这次性能调查时，我最初考虑使用官方的 [OpenTelemetry Astronomy Shop](https://github.com/open-telemetry/opentelemetry-demo)。它确实是探索微服务间插桩的绝佳环境，但它的多个应用、数据库和支撑服务会引入额外的 CPU 与内存消耗。

对这次实验而言，我想在没有完整应用环境背景噪声的情况下隔离出 Collector 的性能开销。

于是，我选择了 [Telemetrygen](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/cmd/telemetrygen)——一个可以按受控速率生成合成 traces、metrics 和 logs 的轻量工具。

在我的 [OpenTelemetry 性能开销 demo](https://github.com/didiViking/otel-performance-overhead) 里，我用合成遥测考察了 Collector 配置如何影响资源消耗。演示逐个走过了常见低效项，包括缺少批处理、多余的 resource attribute、过于激进的接收器轮询、过度导出 trace，以及 memory limiter 的位置，展示了有针对性的配置改动如何提升流水线效率。

这种做法有助于隔离 Collector 的行为，但它只是性能全景的一部分。要理解真实应用内部的插桩开销，像 Astronomy Shop 这样的完整环境仍然很有价值。

### 进一步探索插桩

降低开销的第一步，是理解一个应用产生了什么遥测、以及为什么产生。官方的 [OpenTelemetry 插桩文档](https://opentelemetry.io/docs/)介绍了自动插桩与手动插桩，而采样文档解释了如何控制 trace 数据量。在优化 Collector 本身之前，这些是检视插桩决策的有用起点。

对想进一步研究性能的工程师，OpenTelemetry Collector 的文档覆盖了流水线配置与处理。OpenTelemetry 社区也是讨论性能挑战的好去处。Collector SIG 专注于 Collector 的架构、性能与配置，讨论发生在 CNCF Slack 的 **#otel-collector** 频道。

如果问题涉及某个具体编程语言里的插桩开销，对应的语言 SIG 是更好的起点。[OpenTelemetry 社区页面](https://opentelemetry.io/community/)提供了 SIG、公开会议以及如何参与的信息。

## 把性能纳入可观测性设计

OpenTelemetry 开销不是一个有单一配置解法的单一问题。

它是插桩决策、数据量、processor 配置、导出行为和基础设施架构共同作用的结果。

这次调查最有价值的教训是：**可观测性流水线应当像任何其他生产系统一样被度量和优化**。

从受控的基准测试开始。弄清资源消耗在哪里。逐个引入配置改动，并评估它们对 CPU、内存、延迟、吞吐和遥测丢失的影响。

最重要的是，把示例配置当作起点，而不是生产就绪的默认值。

OpenTelemetry 给了我们理解复杂分布式系统的工具。通过克制的插桩、细致的流水线配置和合适的扩缩策略，我们可以确保采集这些信息这件事，不会变成我们所观测系统上不必要的负担。

## 总结

- **先量再调，别套数字。** 「OTel 有 5% 开销」这类结论在不同吞吐、不同 attribute 数量、不同每请求 span 数下毫无可比性；先在同一负载下建立 CPU / 内存 / 延迟 / 数据量四条基线。
- **五个浪费点里有两个是「顺序」问题。** `memory_limiter` 放太后意味着给注定被拒的数据做富化，`batch` 放在导出器之外意味着序列化次数不变；配置项本身没错，位置错了才是浪费。
- **默认值不等于推荐值。** `min_size: 8192`、`flush_timeout: 200ms` 是文档默认，作者明确说不要照抄；同理开启内联批处理后必须改 `sizer`，否则队列会被未批量的突发占满。
- **架构决策和 processor 调优同等重要。** 两级架构让采集与处理各自按负载扩缩；tail sampling 的有状态性又反过来约束了扩容方式——不能对采样器做无脑的水平扩容。
- **最大的杠杆在 Collector 之前。** 不必要的高基数 attribute（如唯一请求 ID）和过度插桩，会在整条链路上被反复放大；这类问题在 Collector 端无论怎么调都补不回来。
