# Kubernetes 应用的分布式追踪：你需要知道的事

> 原文标题：Distributed tracing in Kubernetes apps: What you need to know
> 原文链接：https://grafana.com/blog/distributed-tracing-in-kubernetes-apps-what-you-need-to-know/
> 发布日期：2023-01-28

---

## 核心要点

- 分布式追踪的数据模型来自 Google 2010 年的 Dapper 论文：每个服务把「自己做了什么」作为 span 上报，用同一个 trace ID 串起来，一条 trace 由 n 个 span 组成，每个 span 可以有无限多个子 span。
- 链路能否连起来，取决于 trace ID 有没有被逐跳往下游传递（trace context 传播），这是整套机制唯一的硬前提。
- Kubernetes 从 v1.22 起，系统组件自身也能通过 OpenTelemetry 协议发送 trace，意味着「应用 + 平台」可以用同一套采集链路。
- Grafana Tempo 的架构分四层：instrumentation → pipeline → 存储后端 → 可视化；特点是 trace 不走内存数据库，直接落到 S3 / GCS / Azure Blob 这类对象存储，必要时用 Memcached 或 Redis 加速查询。
- Tempo 原生支持 OpenTelemetry（经 OTLP）、Zipkin、Jaeger 三种协议，因此不必改动应用代码就能沿用已有的 Zipkin 或 Jaeger 插桩。
- OpenTracing 已归档、OpenCensus 与 OpenTracing 已于 2019 年合并进 OpenTelemetry；新项目应直接选 OpenTelemetry。

## 导读

这篇文章回答的是一个运维现场很常见的问题：应用已经跑在 Kubernetes 上，为什么还需要分布式追踪，它到底怎么把跨服务的一次请求还原出来？作者先从 Dapper 论文里的 span / trace 模型讲起，说明「trace ID 必须逐跳传递」是唯一的关键约束，再拆开一套追踪工具必备的四个组件，并以 Grafana Tempo 为例说明每一层可以怎么选型（尤其是用对象存储替代内存数据库这个取舍）。后半段是工具横评：Zipkin、Jaeger、Tempo 的出身、语言、存储后端、协议兼容性差异，以及 OpenTracing / OpenCensus / OpenTelemetry 三个标准的历史关系。读完你能判断两件事：自己的集群该在哪一层埋点，以及选型时哪些「兼容性」是真正能省掉改代码的。

---

Kubernetes 让企业更容易自动化软件部署，并在云上大规模管理应用。但如果你部署过云原生应用就会知道，要让它保持健康、行为可预期有多难。

DevOps 团队和 SRE 经常用分布式追踪来获得所需的洞察，了解应用的健康状况与性能。追踪的做法是：为从服务中提取的信号附加一组标识符，这些标识符随后可以被用来重建整个事务。这能为用户的排障过程提供信息，并加快排障速度。

本文聚焦分布式追踪作为 Kubernetes 工作负载监控方案。你会了解到分布式追踪为什么重要、它是如何工作的，从而能在自己的 Kubernetes 项目里落地它。

## Kubernetes 中的分布式追踪是什么

分布式追踪基于 Google 在 2010 年发表的 [Dapper 论文](https://research.google/pubs/pub36356/)中提出的概念。其思路是：让每个服务上报自己所执行动作的信息，并用一个公共标识符丰富这些信号，从而隐式地观察一组服务之间是如何交互的。

我们把单个信号称为「span」，它通常有一个描述性的名字和一个唯一标识符。单个 span 是一条「trace」的一部分，一条 trace 由 n 个 span 组成。每个 span 可以有无限多个子 span。

> 💡 **译注**：为什么是「隐式观察」？因为追踪并不要求服务之间约定任何业务语义，只要每个服务在出入口各记一笔、把 trace ID 带下去，就能事后拼出调用链。代价是每个服务都得参与传播——只要有一跳把 trace context 丢了，链路就在那里断开，后面所有 span 都会变成孤儿。这也是排查「trace 不完整」时第一个要查的地方：不是后端存丢了，而是中间某个组件没传 header。

这个数据模型保证了：只要 trace ID 被保留、新的 span 携带这个 ID，一条 trace 就能继续延伸下去。要让这套机制生效，每个服务都需要把这份关联信息传播给下一个下游服务。

放到 Kubernetes 的语境里，你可以把自己写的每个应用服务、以及平台自身的组件，都看作可能创建 span 的角色。那么，如果你想了解一个应用的表现，就顺着这些组件创建的 span 一路看下去，并检查它们的元数据，比如耗时或与 Kubernetes 相关的属性。

> ### 分布式追踪与日志的区别
>
> 即便在今天，人们对 Kubernetes 的指标、日志与追踪之间的差别仍有混淆。这可以理解，因为三者都是集群可观测性策略的基本组成部分。
>
> 简单来说，Kubernetes 日志提供的是微服务内部发生的事件信息，这些信息在排障时尤其有价值。分布式追踪则从另一个角度切入：它提供关于微服务之间交互时发生了什么、以及它们与整个分布式系统如何关联的宝贵数据。
>
> 本质上，日志与追踪是互补的，它们共同让 DevOps 团队能一眼看清 Kubernetes 生态中请求、服务与进程之间的交互。

## 如何识别不同的请求

用一个唯一标识符（trace ID）来监控某个特定请求，能告诉你它在与成百上千个其他服务交互时的表现如何。这使分布式追踪成为集群级 Kubernetes 可观测性策略的关键部分。在已经足够复杂的云基础设施里，要洞察构成一个应用的这堆松耦合服务，它是最可信的方法。

分布式追踪看起来简单，但它确实能为你的 Kubernetes 集群提供有价值的信息。下面是一些潜在收益的例子：

- **端到端可见性。** 开发者和运维人员用分布式追踪工具追踪用户请求与其他微服务之间的交互。借助 GPS 导航与坐标的类比，DevOps 团队可以通过对地图上每个点的回溯，轻松跟踪性能、吞吐、功能表现与基础设施瓶颈。
- **服务依赖关系。** 你应该用分布式追踪来发现不同服务之间的依赖与交互。
- **异常检测。** 以健康的 trace 为参照，就能容易地[检测出影响应用性能的异常](https://jorge-cardoso.github.io/publications/Papers/CP-2019-089-CCGrid-Anomaly_Detection_and_Classification_using_DT_and_DL.pdf)。
- **更强的应用调试能力。** 把分布式追踪工具与集群日志、指标结合使用，进行[应用调试与排障](https://grafana.com/blog/2020/03/03/the-benefits-of-observability/?pg=distributed-tracing-in-kubernetes-apps-what-you-need-to-know&plcmt=in-text)。

## 分布式追踪是如何工作的

要理解一个基于微服务的 Kubernetes 应用内部发生了什么，我们首先需要该应用中容器交互的上下文。一个 Pod 内的容器可以：

- 彼此交互
- 与同一节点或不同节点上的其他 Pod 通信
- 与外部世界通信，或访问外部资源，例如存储
- 在多云部署中，把应用请求从一个集群传到另一个集群

分布式追踪沿着请求在这套复杂交互系统中的路径前进。它给出微服务或动作被触发的顺序与耗时——不论这些动作发生在容器、Pod、节点乃至集群内部还是外部。

下图是一个分布式系统的简化表示：每个微服务有自己的 API，每个微服务各自在一个 Pod 里，另有一个外部数据库。每条连线代表一次交互。

![一次请求的 span 树：根 span 是原始用户请求，每个下一层 span 是分布式系统内的一次具体操作；父 span 的耗时包含子 span，这就是「时间都花在哪」能被回答的原因。](/images/posts/grafana/1107-distributed-tracing-in-kubernetes-apps-what-you-need-to-know/01-span-tree.svg)

这里用到的其他概念是 span 和 trace context，例如：一条 trace 到底包含什么？下面是关于 span 与 trace context 的一些背景信息：

- **Span。** 可以把 span 看作一个工作单元，例如一次操作或一次交互，它有唯一的名字和时间戳。一条 trace 可以由一个或多个 span 组成。在上面的示例中，父 span 代表原始的用户请求，之后每个 span 都是分布式系统内的一个具体操作。
- **Trace context。** 根据万维网联盟（W3C）的定义，[trace context](https://www.w3.org/TR/trace-context/) 是一份规范，它「标准化了上下文信息在服务之间发送与修改的方式」。这份规范为每个请求提供一个唯一标识符，使得即便同一条事务里用了不同的追踪工具，你也能跟踪厂商特有的元数据。

> 💡 **译注**：W3C Trace Context 的价值不在于「发明了 trace ID」，而在于规定了它在 HTTP 头里长什么样（`traceparent` / `tracestate`）。没有这层约定，A 厂商的 SDK 发出的 ID 到了 B 厂商的组件手里就认不出来，跨团队、跨云的链路就断了。这也是为什么选型时要先问一句「支不支持 W3C trace context」，而不是只看它能不能存 trace。

开发者和管理员用分布式追踪工具来洞察用户请求与其他服务交互时的性能：他们把每条 trace 拆成 span，而 span 的传播按照 trace context 规范被记录下来。这个思路虽然简单，落地却需要不同的组件，下面就来讨论。

### 分布式追踪工具包的主要组件

分布式追踪工具的工作方式类似，通常使用相同的组件。但它们在实现方式、架构、乃至所用的追踪协议上可能不同。为了便于讲解，这里以 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 为例。

下图把 Tempo 这套体系拆成四段：

![Tempo 的四层结构：instrumentation 产生 span，pipeline 负责缓冲、批处理与路由，存储后端用对象存储承载 trace，最后由 Grafana 做可视化与关联查询。](/images/posts/grafana/1107-distributed-tracing-in-kubernetes-apps-what-you-need-to-know/02-tempo-pipeline.svg)

与大多数分布式追踪生态一样，Grafana Tempo 依赖四个组件来发挥作用：

1. **Instrumentation（插桩）。** 简单说，这个组件提供后续将被采集的遥测数据——在这里是 trace——但它也可以产生供其他工具使用的指标与日志。为应用和服务采集遥测数据有不同的标准，我们稍后会讲到。Grafana Tempo 支持通过 OpenTelemetry（经 OTLP）、Zipkin 和 Jaeger 协议采集遥测数据。有一些库和框架允许开发者从应用代码中生成 trace，而[从 v1.22 起](https://kubernetes.io/docs/concepts/cluster-administration/system-traces/#:~:text=FEATURE%20STATE%3A%20Kubernetes%20v1.22,backends%20using%20an%20OpenTelemetry%20Collector.)，Kubernetes 系统组件本身也能通过 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 协议发送 trace。
2. **Pipeline（管道）。** 分布式追踪工具通常同时从多个来源接收遥测数据，因此随着应用规模扩大，你需要优化工具所用资源。为此，追踪管道承担数据缓冲、trace 批处理以及随后向存储后端的路由等职责。为完成这项重要工作，Grafana Tempo 可以使用 [Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/?pg=distributed-tracing-in-kubernetes-apps-what-you-need-to-know&plcmt=in-text)——它与 Grafana 生态中用于抓取指标和日志的是同一个遥测采集器。
3. **Storage backend（存储后端）。** trace 被收集之后，必须存起来以供后续的可视化与分析。你需要一个能随应用扩容、同时过程中不消耗过多资源的存储后端。Grafana Tempo 采取了一种创新的做法：它不依赖吃资源的内存数据库，而是用 Amazon S3、Google Cloud Storage、Microsoft Azure Blob Storage 这类常见的对象存储作为 trace 存储后端。如果有需要，还可以用 Memcached 或 Redis 来优化查询性能。
4. **Visualization layer（可视化层）。** Tempo 可以与 Grafana 搭配，用于可视化，并创建把 Kubernetes 中的指标、日志与 trace 关联起来的动态 dashboard。

> ### 开源分布式追踪标准
>
> 很可能大多数工具不久之后都会采用[单一的分布式追踪标准](https://www.cncf.io/blog/2021/08/06/what-is-opentelemetry-and-why-is-it-the-future-of-instrumentation/)；不过，还是值得了解当前开源追踪协议的现状：
>
> - **OpenTracing。** 虽然已归档但仍可用，[OpenTracing](https://opentracing.io) 是一套厂商中立的分布式追踪插桩 API。受 Zipkin 启发，OpenTracing API 通过 Go、JavaScript、Java、Python、Ruby、PHP 等语言的客户端库提供跨平台兼容性。使用这一标准的一些工具有 Zipkin、Jaeger 和 Datadog。
> - **OpenCensus。** 按官方文档的说法，[OpenCensus](https://opencensus.io)「源自 Google，那里有一组名为 Census 的库被用来自动从服务中捕获 trace 与指标」。与 OpenTracing 类似，OpenCensus 提供多种语言的库，包括 Go、Java、C#、Node.js、C++、Ruby、Erlang/Elixir、Python、Scala 和 PHP。支持 OpenCensus 的后端包括 Azure Monitor、Datadog、Instana、Jaeger、New Relic、SignalFx、Google Cloud Monitoring 和 Zipkin。OpenCensus 与 OpenTracing 已于 2019 年合并为 OpenTelemetry，不过在那些使用自研监控工具的公司里，它们仍在被单独使用。
> - **OpenTelemetry。** 可以把 [OpenTelemetry](https://opentelemetry.io) 看作融合了 OpenTracing 与 OpenCensus 最佳特性之后形成的一套工具、API 与 SDK 集合。OpenTelemetry 的代码插桩支持 11 种以上编程语言。不过有一个优势格外突出：[OpenTelemetry Operator for Kubernetes](https://github.com/open-telemetry/opentelemetry-operator)，它让为 Java、Node.js 和 Python 开发的应用做插桩变得容易。作为事实标准，OpenTelemetry 前景可期，这也为它赢得了 IT 业界[众多知名厂商](https://opentelemetry.io/vendors/)的支持，例如 AWS、Microsoft、Elastic、Honeycomb 和 Grafana Labs。
>
> 尽管 OpenTracing 与 OpenCensus 在功能上有所重叠，但可以说，支持 OpenTelemetry 的工具比其他工具更有优势。Grafana Tempo 处在一个独特的位置：它原生支持 OpenTelemetry，同时也支持 Zipkin 与 Jaeger 使用的插桩协议。换句话说，你的组织无需修改应用代码，就能把 Zipkin 或 Jaeger 的插桩接到 Tempo 上。

## 分布式追踪工具

可选工具非常多，因此值得深入了解几个最流行的、面向 Kubernetes 的开源分布式追踪方案的细节。它们的工作方式类似，所以做高层面对比相对直接。

- [Zipkin](https://zipkin.io) 是开发分布式追踪方案的先驱之一。它最初由 Twitter 开发，用 Java 编写，特性包括支持 Cassandra 与 Elasticsearch 作为存储后端，以及对 OpenTracing 标准的支持。
- [Jaeger](https://www.jaegertracing.io) 是比 Zipkin 稍年轻的项目。它最初由 Uber Technologies 创建，后来成为[云原生计算基金会](https://www.cncf.io/)（CNCF）的孵化项目。它用 Golang 编写，与 Zipkin 一样支持 Cassandra 与 Elasticsearch 作为存储后端。一个明显的区别是它完全兼容 OpenTracing 标准。
- [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 是这份清单里最新的项目。Tempo 由 Grafana Labs 开发，从零开始就以高可扩展、高性价比和灵活为目标构建。它同样支持用对象存储来存放 trace，并且兼容 Zipkin、Jaeger 与 OpenTelemetry 协议。

*如果你对托管监控方案感兴趣，可以看看* *[Kubernetes Monitoring in Grafana Cloud](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)**，它面向所有 Grafana Cloud 用户开放，包括我们慷慨的免费套餐用户。如果你还没有 Grafana Cloud 账号，可以* *[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **追踪的最小可用条件只有一个**：trace ID 全程贯通。span 里放什么属性、存哪里、用什么 UI 看，都可以后调；唯独中间某一跳没传 trace context，会让整条链路失效且极难自查。
- **span 树天然回答「时间花在哪」**：父 span 的耗时包含子 span，两者相减就是这一段自身的开销。因此排障时应从根 span 往下逐层找耗时突增的那一层，而不是先猜某个服务有问题。
- **四层组件可以分别选型**：插桩层决定数据质量（也决定你最贵的一笔改造成本），管道层决定削峰能力，存储层决定单位成本，可视化层决定能不能和指标、日志关联起来看。
- **对象存储是 Tempo 的核心取舍**：用 S3 / GCS / Azure Blob 替代内存数据库，换来低成本与易扩展，代价是查询延迟，所以要用 Memcached / Redis 缓存来补。
- **协议兼容性能直接省掉改代码**：Tempo 同时吃 OTLP、Zipkin、Jaeger，已有的 Jaeger / Zipkin 插桩不必重写就能接入；OpenTracing 已归档、OpenCensus 已并入 OpenTelemetry，新项目不要从旧标准起步。
- 一句话：分布式追踪不是「装个后端」的工程，而是「让每一跳都记得带上那个 ID」的工程。
