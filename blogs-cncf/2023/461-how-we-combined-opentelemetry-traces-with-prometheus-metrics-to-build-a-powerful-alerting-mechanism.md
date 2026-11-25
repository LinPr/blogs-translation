# 我们如何把 OpenTelemetry traces 与 Prometheus metrics 结合，做出强大的告警机制

> 原文标题：How we combined OpenTelemetry traces with Prometheus metrics to build a powerful alerting mechanism
> 原文链接：https://www.cncf.io/blog/2023/07/20/how-we-combined-opentelemetry-traces-with-prometheus-metrics-to-build-a-powerful-alerting-mechanism/
> 发布日期：2023-07-20
> 原文作者：Ran Nozik

---

## 核心要点

- Helios 的 trace 告警没有自研告警后端，而是把**每条命中过滤条件的 span 转成一个 Prometheus metric**，交给 Prometheus Alert Manager 去评估。
- 整条链路全部构建在 OTel Collector 之上：`kafka receiver` → 自研 `alert matcher processor` → 自研 `spans-to-metrics connector` → `prometheus remote write exporter`，不引入 Collector 之外的数据格式。
- 一个告警定义 = 一个 span 过滤器 + 一段聚合逻辑；实现上拆成「一条唯一命名的 metric + 一条 PromQL + 持续写入的时序」三部分。
- metric 的标签里带上 trace ID、span ID、时间戳、服务名，因此可以**从告警反向跳回完整的 trace**，把 MTTR 压下来。
- 用 AWS Managed Prometheus 换来的是免运维，代价是告警定义的更新是周期性同步而非实时生效，团队为此自建了一层同步机制。
- 结论：复用成熟开源组件省下大量开发与踩坑时间，但要接受它的「黑盒」边界，并用胶水代码补齐。

## 导读

告警本身不新鲜，但「基于分布式追踪数据告警」并不好做：Prometheus 只会对 metric 告警，而 span 不是 metric。这篇文章讲的是 Helios 团队的一个取巧解法——在 OTel Collector 里加一个处理器和一个连接器，把 span 过滤后转成 metric 写进 Prometheus，让成熟的 Alert Manager 顺手把告警这活接过去。作者详细列出了 Collector 的四个组件、metric 的命名与标签设计，也坦白了托管 Prometheus 带来的一个真实麻烦。读完你大概能判断：自己的产品要做 trace 告警时，哪些部分该自研、哪些部分该「外包」给开源。

**借助开源项目加一点创造性思维，让我们快速、低成本地把基于 trace 的告警交付给了客户。**

工程团队优秀与否的一个标志，是能否跳出常规思维，为难题找到有创造性的解法。作为研发负责人，我们有责任把技巧与经验传给下一代开发者，帮他们越过表象去解决复杂的业务问题，并在可能的时候借助开源社区的力量。

在 Helios，这种基因最近促成了我们**把复杂逻辑委托给一个久经考验的开源项目（[Prometheus](https://prometheus.io/)）**。当时我们在为产品加入告警机制。告警本身不是什么新鲜事——很多软件产品都提供它，用来把系统/产品里发生的事件通知给用户；但「不新鲜」不等于「不困难」。我们的解法是复用已经在我们 [OpenTelemetry](https://gethelios.dev/opentelemetry-a-full-guide/) collector metrics pipeline 里跑着的 Prometheus（更准确地说，是我们为了减少内部维护开销而选择的 AWS Managed Prometheus），用它搭出一套告警机制——既满足了用户对产品的需求，也替我们省下了大量开发与维护的时间。

这篇文章会完整走一遍这个方案，希望能启发开发者创造性地看待日常难题。我更希望我们的经验能说明：用开源项目构建的方案可以极大提升效率，让工程团队把宝贵时间花在解决更多业务问题上。

下面几节我依次讲：

- 为什么我们选择用开源项目来搭告警机制
- 告警是怎么实现的：技术细节
- 这种用法的优点与代价；以及
- 一些收尾的话

## 搭告警机制：不必重新发明轮子

OpenTelemetry（OTel）是一个开源的可观测性框架，帮助开发者从分布式应用中生成、收集和导出遥测数据。我们用 OTel 收集的数据包含几种不同的信号：[分布式追踪](https://gethelios.dev/distributed-tracing/)数据，比如 HTTP 请求、数据库调用、发往各类通信基础设施的消息；以及指标，比如 CPU 使用率、内存占用、OOM 事件等。

我们基于这些数据——以及来自其他来源的数据——来构建告警机制，让用户可以配置条件，当系统里发生符合条件的事件时收到告警。举例来说，用户可以针对「某个 API 在失败」「某条 DB 查询比预期更慢」「某个 Lambda 发生 OOM」收到告警。也就是说，他们可以按自己想要的粒度和期望的通知频率来设置告警。

正如前面提到的，很多软件产品都被期待提供告警机制，好让用户获知应用中的事件或其他重要业务 KPI 的变化。这是个常见功能，但真正做起来仍然复杂。
在我们的方案里，我们想达成三件事：

1. 顺滑地实现基于分布式追踪数据的告警（而且别太费劲！）
2. 让一切都原生符合 OTel 的数据模型；
3. 快速上市。

为此我们转向开源：复用了 Prometheus 的 Alert Manager 模块。Prometheus 是监控与告警领域开源的事实标准，用来追踪应用与基础设施的性能和健康状况。它从各种来源采集指标，提供灵活的查询语言来分析、可视化这些数据。它是收集 [OTel metrics](https://opentelemetry.io/docs/specs/otel/metrics/) 最常见的后端之一，而我们的后端里本来就已经有 Prometheus 在支撑指标采集了。

我们之所以依赖 Prometheus 这样的开源工具来干重活，是因为这类方案由几十位聪明且经验丰富的开发者做了很多年，被适配到大量使用场景，也已经把该领域几乎所有（至少大部分）坑都踩过了。内部讨论告警机制的设计时，「复用 Prometheus」这个想法正是团队里一些成员基于过去的使用经验提出来的。

一个基于分布式追踪数据的告警——底层由 Prometheus Alert Manager 驱动；这个[标签（label）](https://sandbox.gethelios.dev/apis?relativeDateRange=now-1d&envs[]=prod&activeLabel=7961389d-efd0-4fba-aa8e-9e176c7ab4e1)可以在 Helios Sandbox 里打开，同一处也能看到 Helios Sandbox 里各类告警在 Prometheus 中是怎么配置的。

## 深入：告警机制是怎么实现的

有了 Prometheus，我们开始动手加告警机制。我们想先从 trace 入手，更准确地说，是从 [span](https://opentelemetry.io/docs/concepts/signals/traces/#spans)（例如一次 HTTP 请求或一次 DB 查询的结果）入手。Prometheus 提供的是**基于 metric** 的告警，而我们需要**基于 trace** 的告警。trace 的数据并不会原样到达 Prometheus——它必须先被转换成 Prometheus 的数据模型。所以要真的用 Prometheus 对 span 告警，我们就得取一个 span、把它转成 metric，再配置一条由它触发的告警。当一个 trace（span）命中告警条件时——比如某条 DB 查询超过 5 秒——我们就把它转成一个 Prometheus metric。

Prometheus 的模型和我们要达成的目标是对得上的。对每个事件，我们从 OTel 拿到原始数据，像喂 metric 一样喂进 Prometheus。于是我们就可以表达：如果某个特定操作的错误在五分钟内出现超过三次，就应触发告警。

事情没有停在这里。在 Helios，我们给用户提供的一个重要好处是：不仅能把分布式追踪数据变成 metric，**还能从 metric 回到具体的 trace**，因为我们保留了 metric 的上下文。用户可以设置基于 trace 的告警，然后在告警触发后回到端到端（E2E）流程去做快速根因分析。这给了用户对应用性能与健康状况的终极可见性。基于插桩数据提供的上下文，能帮用户轻松定位应用流程中的问题与瓶颈，从而快速排障、缩短平均修复时间（MTTR）。

下图是这条告警链路的全貌：

{{< figure src="/images/posts/cncf/461-how-we-combined-opentelemetry-traces-with-prometheus-metrics-to-build-a-powerful-alerting-mechanism/01-alert-loop.svg"
    caption="Helios 的 trace 告警链路：span 在 Collector 内被过滤后转成 metric 写入 Prometheus，由 Alert Manager 评估；告警触发后再用 metric 标签里的 trace ID 回查完整链路。" >}}

### 基于 trace 的告警

在我们这套告警机制里，实现的目标是对「能在追踪数据上定义的行为」告警，比如服务 A 发往服务 B 的一次失败 HTTP 请求、对某个特定 collection 的一次超过 500 ms 的 MongoDB 查询，或一次 Lambda 函数调用失败。

以上每一种都可以描述成**基于标准 OTel 属性（如 HTTP 状态码、span 时长等）对 span 的过滤器**。在这些过滤器之上，我们支持多种聚合逻辑（例如：如果匹配的 span 数量在 Y 时间内达到 X）。因此一个告警定义本质上就是「一个过滤器 + 一段聚合逻辑」。

实现分三部分：

1. 为每个告警定义创建一条唯一的 metric
2. 把它的聚合逻辑翻译成一条 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 查询，并把告警定义更新到 Prometheus Alert Manager
3. 持续把命中告警过滤器的 span 转换成 Prometheus 时序，这些时序会在条件满足时触达告警的聚合定义并触发告警

我们想尽可能保持「OTel 原生」，因此把告警流水线建在 OTel Collector 之上，具体做法是：

1. 创建 *alert matcher collector*，它用 *kafka receiver* 处理来自我们「前线」collector（即接收客户 OTel SDK 数据的那一层）的、OTLP 格式的 span。
2. 这个 *kafka receiver*（作为 traces pipeline 的一部分）连接到 *alert matcher processor*——我们自研的 processor，它加载客户在 Helios UI 里配置的过滤器，并据此筛选 span。
3. 筛出相关 span 后，我们需要把它们作为 metric 导出到 Prometheus。为此我们实现了一个 [connector](https://github.com/open-telemetry/opentelemetry-collector/blob/main/connector/README.md)——这是 OTel Collector 相对较新的特性，允许连接不同类型的 pipeline（这里是 trace 与 metric）。*spans-to-metrics* connector 把每个命中的 span 转成一个 metric，属性如下：
   1. 名字由我们数据库里的客户 ID 与告警定义 ID 拼成。
   2. 标签包含 trace ID、span ID、时间戳、服务名等。
4. metric 通过 [prometheus remote write exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusremotewriteexporter) 导出到托管的 AWS Prometheus。

> 💡 **译注**：这里的 `connector` 是关键设计。Collector 的 receiver/processor/exporter 只能在同一类信号内部串联；connector 则同时充当上一段 pipeline 的 exporter 和下一段 pipeline 的 exporter，把 trace pipeline 的输出直接喂给 metric pipeline。用它的好处是 span→metric 的转换发生在 Collector 进程内部，不需要中间落盘或旁路服务；代价是数据模型转换一旦有信息损失（比如 span 的事件属性没进标签），就只能靠「按 ID 回查」补回来——这也正是作者后面要再做一次 Prometheus 查询的原因。

Prometheus 基本上是开箱即用地完成了它的魔法，只有一些细节因为它是 AWS 托管服务而需要额外注意（比如告警只能通过 SNS-SQS 上报）。

### 从告警回到根因

到这里我们有了基于 trace 的告警，但为了保证快速根因分析，我们还希望在告警触发时提供完整的应用上下文。一旦告警触发，我们就去 Prometheus 查询该告警定义的时序（如前所述，名字是客户 ID 与告警定义 ID 的组合），拿到一组 metric——每一个都是告警查询的一次命中实例，各自带着匹配到的 span ID 与 trace ID。举例来说，如果告警配置在一条耗时过长的 DB 查询上，那么对应的 trace 会包含这条查询本身以及它的整条 trace。

整个机制如上一张图所示。至于 Helios Alerts Collector 的内部结构——也就是 traces pipeline 怎么接上 metrics pipeline——则是这样：

{{< figure src="/images/posts/cncf/461-how-we-combined-opentelemetry-traces-with-prometheus-metrics-to-build-a-powerful-alerting-mechanism/02-collector-internals.svg"
    caption="Helios Alerts Collector 内部：同一个 Collector 实例里，traces pipeline 收 Kafka 里的 span、按客户过滤器筛出命中的 span，再由 spans-to-metrics connector 切成 metrics pipeline，用 remote write 写进 AWS Managed Prometheus。" >}}

## 用 Prometheus 告警的利与弊

我们的告警机制采用的路线是：把 OTel 追踪数据转换成 Prometheus metric，从而借用 Prometheus 的 Alert Manager，省掉自研告警后端的工作。下面看看这条路的劣势与优势。

尽管好处很多，但使用开源工具（或任何团队无法控制的外部组件）有时会很棘手，因为你本质上拿到的是一个「黑盒」——如果它的 API 与集成机制和你的架构不契合，你可能要多干不少活，甚至完全卡住。

举个例。在 Prometheus 里，配置一个告警是通过 API 调用更新它的 YAML 定义来完成的。但我们用的 AWS 托管 Prometheus，只支持通过 AWS API 调用来更新这些定义，而这个 API 并不会直接更新 Prometheus，而是周期性同步后才真正生效。为了避免这种行为带来的问题（比如对同一个告警定义连续更新，而第一次更新还没同步完就失败），我们只好自己实现一套周期性同步机制，把更新包起来。如果这套方案是我们从零构建的，我们对这个机制就有完全控制权，想什么时候更新就什么时候更新。而用 AWS Managed Prometheus，我们没有这种控制权，于是被迫多做了一层同步机制。

另外，你可能想调整方案的某些能力——比如在我们的场景里，希望告警发出时能携带更细的数据——而这可能很麻烦。举例来说，「告警一收到就带上触发它的匹配 span ID」（也就是放进 Prometheus 上报的告警负载里）这件事并不能开箱即用地解决，我们只能再发一次 API 调用去 Prometheus 查询，多了一点开销。

尽管有这些挑战，我们清楚：如果不依赖 Prometheus 自己实现这套功能，会难得多。从头开发一套告警逻辑，意味着要设计（拆不同组件、定存储等）、实现，而且大概还要经历好几轮修 bug 和反馈迭代；而现在我们开箱即得，省下了大量开发时间。

而用 Prometheus 这样一个经过验证、能力丰富的开源工具，我们知道自己买到的是安心。我们知道未来的用例会被这个工具覆盖，知道它已经达到生产可用，并且经过了大量用户的打磨与调优——这给我们很大信心，也省下了时间。我们知道未来可能想到的任何告警逻辑，大概率 Prometheus 里已经实现了。如果是自己写的，一个错误的设计选择可能意味着要推翻设计，或者写出很糟的代码去支持新用例。

此外，我们这条路的一个好处是「一切原生符合 OTel 数据模型」。这意味着所有数据都是由 OTel collector 过滤、处理、导出和接收的，而不论它是 span（像一次失败的 HTTP 请求）还是 metric（像高 CPU 使用率）。

## 结论

在 [Helios](https://app.gethelios.dev/get-started) 里开发一套告警机制本可能很难，但凭借一点创造性思维与开源协作，我们高效且自信地把它做出来了。我们借助 OTel 与 Prometheus，在很短的交付周期里交付了一套复杂的[告警机制](https://docs.gethelios.dev/docs/labels-alerts-notifications)。我们找到了关联 span 与 metric 的办法：当把 span 转成 metric 时，我们知道怎么把告警接回业务逻辑。

我们希望这段经历不仅启发开发者用开源解决复杂问题，也能启发大家成为用户的好伙伴。创新很重要，但比「为创新而创新」更重要的是真正影响用户、改善他们的体验——希望你也能这样做。

---

## 总结

- **核心手法只有一句话**：把「基于 trace 的告警」降解成「基于 metric 的告警」，剩下的交给 Prometheus Alert Manager。这不是绕过限制的技巧，而是把一个团队没有能力维护的复杂子系统外包出去。
- **落地位置选在 Collector 内部**：`kafka receiver` 解耦前线采集层与告警层，自研 processor 承载业务过滤逻辑，自研 connector 完成 trace→metric 的信号转换，最后用标准 `prometheus remote write exporter` 落地。每一段都还能替换。
- **metric 的命名与标签是整个设计的地基**：名字由客户 ID + 告警定义 ID 拼成（保证一条告警一条时序、天然多租户隔离），标签里带 trace ID 与 span ID（保证可回查）。少了任何一半，这套机制都不成立。
- **要提前想清楚托管服务的边界**：AWS Managed Prometheus 的告警定义是周期性同步而非同步生效，连续更新会冲突；告警负载默认也不带匹配的 span。这两处都只能用「再加一层同步」和「再查一次 API」补齐。
- **代价换来的收益是可量化的**：省掉自研告警后端的设计、存储、状态机与数轮 bug 修复，换来的是「可能的多一点开销」。对一个产品团队来说，这笔账通常划算。
- 一句话概括：当你要为一种新信号做告警，先看看另一种信号上是否已经有成熟的告警后端——然后认真设计两者之间的那座桥。
