# Kubernetes 应用中的分布式追踪：你需要知道的事

> 原文标题：Distributed tracing in Kubernetes apps: What you need to know
> 原文链接：https://www.cncf.io/blog/2023/03/29/distributed-tracing-in-kubernetes-apps-what-you-need-to-know/
> 发布日期：2023-03-29

---

## 核心要点

- 分布式追踪的数据模型来自 Google 2010 年的 **Dapper 论文**：每次操作发一个 **span**（带名称与唯一 ID），一个 trace 由 n 个 span 组成，span 可有无限多个子 span，只要 **trace ID** 一路透传，链路就能续起来。
- 追踪与日志解决的是不同问题：日志讲「微服务内部发生了什么」，追踪讲「微服务之间发生了什么」，两者互补而非替代。
- 一条追踪工具链恒定由四个部件组成——**Instrumentation、Pipeline、Storage backend、Visualization**，具体产品可以替换，但这四段缺一不可。
- Grafana Tempo 的关键取舍是**用对象存储（S3 / GCS / Azure Blob）当 trace 后端**，不依赖吃内存的数据库，必要时才加 Memcached / Redis 优化查询。
- 从 **Kubernetes v1.22** 起，Kubernetes 系统组件自身可以使用 OpenTelemetry 协议上报 trace，不再只有业务应用才能被追踪。
- OpenTracing 与 OpenCensus 已于 **2019 年合并为 OpenTelemetry**；前者已归档，新项目不应再基于它选型。

## 导读

这是一篇把分布式追踪「从概念到落地」串起来的入门长文，出自 Grafana Labs 博客、经 CNCF 转载。它先讲清 span / trace / trace context 这套数据模型为什么能工作，再解释追踪工具链为什么必然分成四个组件，最后横向对比 Zipkin、Jaeger、Tempo 三个开源实现。对在 Kubernetes 上排查「请求慢在哪一跳」的 DevOps 与 SRE 来说，这篇文章的价值在于给出了一条稳定的判断线索：无论后端换成哪个产品，你要盯的都是 trace ID 有没有断、span 的父子关系有没有丢、以及存储这一层是否撑得住量。

---

Kubernetes 让企业更容易自动化软件部署，并大规模地在云上管理应用。不过，只要你部署过云原生应用，就知道让它保持健康、行为可预期有多难。

DevOps 团队和 SRE 经常借助分布式追踪来获得所需的洞察，以了解应用的健康状况与性能。使用追踪时，你会为一组从服务中提取的信号配上标识符，后续可以据此重建整笔事务。这能为用户的排查之路提供依据、加快速度。

本文聚焦于把分布式追踪作为 Kubernetes 工作负载监控的解决方案。你会进一步了解分布式追踪为什么重要、它是如何工作的，从而能在自己的 Kubernetes 项目中落地它。

## Kubernetes 中的分布式追踪是什么？

分布式追踪基于 Google 在 2010 年发表的 [Dapper 论文](https://research.google/pubs/pub36356/)中提出的概念。其思路是：让每个服务上报自己执行了哪些动作，并用一个公共标识符把这些信号串起来，从而**隐式地**观察一组服务之间是如何交互的。

我们把这些单个信号称为 **span**，它们通常有一个描述性的名字和一个唯一标识符。单个 span 是一棵 **trace** 的一部分，而一条 trace 由 n 个 span 组成。每个 span 可以有无限多个子 span。

这个数据模型保证了：只要 trace ID 被保留、新的 span 携带这个 ID，一条 trace 就能继续延伸下去。要让这套机制生效，每个服务都需要把这种关联信息传播给下一个下游服务。

放到 Kubernetes 的语境里，你可以把自己的每个应用服务、或平台自身的组件，都视为可能的 span 产生者。接着，如果你想弄清一个应用的表现，就顺着这些组件产生的 span 链走下去，看它们的元数据——例如耗时，或与 Kubernetes 相关的属性。

> ### 分布式追踪 vs. 日志
>
> 即使在今天，人们依然会混淆 Kubernetes 的指标、日志和追踪。这可以理解，因为三者都是集群可观测性策略中不可或缺的部分。
>
> 简单来说，Kubernetes 日志提供的是**微服务内部**发生过什么事件的洞察，这类信息在排查时格外有价值。分布式追踪则覆盖另一个角度：它提供的是**微服务之间**交互时发生了什么、以及它们与整个分布式系统如何关联的宝贵数据。
>
> 本质上，日志与追踪互为补充，让 DevOps 团队能一眼看清 Kubernetes 生态中请求、服务与进程之间的交互。

## 如何区分不同的请求

用一个唯一标识符（trace ID）去跟踪某个特定请求，你就能知道它在与成百上千个其他服务交互时的表现。这使分布式追踪成为集群级 Kubernetes 可观测性策略中至关重要的一环。在已经足够复杂的云基础设施上，它是洞察那些松散耦合、共同构成一个应用的服务集合时最可信的方法。

分布式追踪看起来简单，但它确实能提供关于 Kubernetes 集群的有价值信息。以下是潜在收益的一些例子：

- **端到端可见性。** 开发者和运维人员用分布式追踪工具去追踪用户请求与其他微服务的交互。借助类似 GPS 导航和坐标的方式，DevOps 团队可以通过对地图上每个点的回溯，轻松掌握性能、吞吐、功能与基础设施瓶颈。
- **服务依赖。** 你应该用分布式追踪去发现不同服务之间的依赖与交互关系。
- **异常检测。** 把健康的 trace 当作基线，就能轻松[检测出影响应用性能的异常](https://jorge-cardoso.github.io/publications/Papers/CP-2019-089-CCGrid-Anomaly_Detection_and_Classification_using_DT_and_DL.pdf)。
- **增强应用调试能力。** 把分布式追踪工具与集群日志、指标结合使用，进行[应用调试与排障](https://grafana.com/blog/2020/03/03/the-benefits-of-observability/)。

## 分布式追踪是如何工作的

要理解一个基于微服务的 Kubernetes 应用内部发生了什么，我们首先需要拿到该应用中容器交互的上下文。一个 Pod 内的容器可以：

- 彼此交互
- 与同一节点或不同节点上的其他 Pod 通信
- 与外部世界通信，或访问外部资源（例如存储）
- 在多云部署中，把应用请求从一个集群传到另一个集群

分布式追踪沿着请求在这套复杂交互系统中的路径行进。它给出的是容器、Pod、节点乃至集群内部或外部被触发的那些微服务或动作的**顺序与耗时**。可以看看下面这个期望的结果是如何实现的（原文此处配有一张分布式系统的示意图，但该图未随正文一同提供，下图用瀑布视图说明同一件事）：

{{< figure src="/images/posts/cncf/354-distributed-tracing-in-kubernetes-apps-what-you-need-to-know/02-span-waterfall.svg"
    caption="一条 trace 的瀑布视图：父 span 覆盖整段请求，子 span 是它内部的具体操作，时间轴上的偏移与长度直接暴露瓶颈在哪一跳。" >}}

原文那张图是一个分布式系统的简化表示：每个微服务都有自己的 API，每个微服务位于自己的 Pod 中，另有一个外部数据库，每一条连线代表一次交互。这里用到的其他概念是 span 与 trace context——例如，一条 trace 里到底包含什么？以下是关于 span 与 trace context 的一些补充背景：

- **Span**。可以把 span 看作一个工作单元，例如一次操作或一次交互，它有一个唯一名称和一个时间戳。一条 trace 可以由一个或多个 span 组成。在上面这个例子里，父 span 代表最初的用户请求，随后的每个 span 都是分布式系统内部的一次独立操作。
- **Trace context**。根据万维网联盟（W3C）的定义，[trace context](https://www.w3.org/TR/trace-context/) 是一份规范，它「标准化了上下文信息在服务之间如何发送与修改」。这份规范为每个独立请求提供一个唯一标识符，使你即使在同一次事务中混用不同的追踪工具，也能追踪到厂商特有的元数据。

开发者和管理员使用分布式追踪工具来洞察用户请求与其他服务交互时的性能：他们把每条 trace 拆成 span，并用 trace context 规范记录 span 的传播过程。方法虽然简单，但落地时需要不同的组件，下面就来讨论。

> 💡 **译注**：为什么非得要一份 W3C 规范，而不是各家自定义 header？因为一次请求会穿过由不同团队、不同厂商 SDK 埋点的服务。如果 A 服务写 `X-B3-TraceId`、B 服务读 `traceparent`，trace ID 就会在边界处断掉，后面所有 span 都变成孤儿，链路再也拼不回来。规范的价值不在技术含量，而在于它是**边界上的共同语言**——只要所有进程都认同一个 header 名和编码格式，链路就能一路续下去。

### 分布式追踪工具包的主要组件

分布式追踪工具的工作方式相似，通常使用相同的组件。不过，它们在实现方式、架构乃至所用追踪协议上都可能有差异。为便于说明，本文以 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 为例。

与大多数分布式追踪生态一样，Grafana Tempo 依赖四个组件来发挥作用：

1. **Instrumentation（埋点）**。简单说，这个组件提供之后会被采集的遥测数据——在这里是 trace——但它也可以生成供其他工具使用的指标和日志。为应用和服务采集遥测数据有不同的标准，稍后会讲到。Grafana Tempo 支持 OpenTelemetry（通过 OTLP）、Zipkin 与 Jaeger 协议来采集遥测数据。有一些库和框架能让开发者从应用代码中生成 trace，而[从 v1.22 起](https://kubernetes.io/docs/concepts/cluster-administration/system-traces/#:~:text=FEATURE%20STATE%3A%20Kubernetes%20v1.22,backends%20using%20an%20OpenTelemetry%20Collector.)，Kubernetes 系统组件也可以使用 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 协议传输 trace。
2. **Pipeline（管道）**。分布式追踪工具通常同时从多个来源接收遥测数据，因此随着应用扩容，你需要优化工具所占用的资源。为此，追踪管道承担数据缓冲、按 trace 分批、以及随后路由到存储后端等职能。对于这项重要任务，Grafana Tempo 可以使用 Grafana Agent——它也是 Grafana 生态中用来抓取指标和日志的同一个遥测采集器。
3. **Storage backend（存储后端）**。trace 被采集之后必须存下来，以供后续可视化和分析。你需要一个能随应用扩展、同时过程中又不消耗过多资源的存储后端。Grafana Tempo 采取了一种创新做法：它不依赖吃内存的数据库，而是用 Amazon S3、Google Cloud Storage、Microsoft Azure Blob Storage 这类主流对象存储作为 trace 的存储后端。如有需要，还可以用 Memcached 或 Redis 来优化查询性能。
4. **Visualization layer（可视化层）**。Tempo 可以与 Grafana 搭配使用，做可视化、构建动态仪表盘，在 Kubernetes 中把指标、日志和 trace 关联起来。

下图把这四个组件串成一条链路：

{{< figure src="/images/posts/cncf/354-distributed-tracing-in-kubernetes-apps-what-you-need-to-know/01-tracing-components.svg"
    caption="分布式追踪的四段式链路：埋点产出 span，管道负责缓冲与路由，存储后端落盘，可视化层负责把三种信号对齐。" >}}

> ### 开源的分布式追踪标准
>
> 很可能不久的将来，大多数工具都会采用[同一套分布式追踪标准](https://www.cncf.io/blog/2021/08/06/what-is-opentelemetry-and-why-is-it-the-future-of-instrumentation/)；不过，了解开源追踪协议的现状仍然很有必要：
>
> - **OpenTracing。** [OpenTracing](https://opentracing.io/) 已归档但仍可用，它是一个厂商中立的分布式追踪埋点 API。受 Zipkin 启发，OpenTracing API 通过 Go、JavaScript、Java、Python、Ruby、PHP 等语言的客户端库提供跨平台兼容性。使用这一标准的工具包括 Zipkin、Jaeger 和 Datadog。
> - **OpenCensus。** 根据其文档，[OpenCensus](https://opencensus.io/)「源自 Google，那里有一组名为 Census 的库，用于自动从服务中捕获 trace 和指标」。与 OpenTracing 类似，OpenCensus 提供多种语言的库，包括 Go、Java、C#、Node.js、C++、Ruby、Erlang/Elixir、Python、Scala 和 PHP。支持 OpenCensus 的后端有 Azure Monitor、Datadog、Instana、Jaeger、New Relic、SignalFx、Google Cloud Monitoring 和 Zipkin。OpenCensus 与 OpenTracing 已于 2019 年合并进 OpenTelemetry，不过在有自研监控工具的公司里，它们仍被分别使用。
> - **OpenTelemetry。** 可以把 [OpenTelemetry](https://opentelemetry.io/) 看作融合了 OpenTracing 与 OpenCensus 各自最佳特性的一套工具、API 与 SDK 集合。OpenTelemetry 的代码埋点支持 11 种以上的编程语言。但真正突出的一个优势是 [OpenTelemetry Operator for Kubernetes](https://github.com/open-telemetry/opentelemetry-operator)，它让 Java、Node.js 和 Python 应用的埋点变得轻松。作为事实标准，OpenTelemetry 前景被看好，这也为它赢得了 IT 业界[知名厂商](https://opentelemetry.io/vendors/)的支持，例如 AWS、Microsoft、Elastic、Honeycomb 和 Grafana Labs。
>
> 尽管 OpenTracing 与 OpenCensus 在功能上有重叠，但可以说，支持 OpenTelemetry 的工具比其他工具更有优势。Grafana Tempo 处于一个独特位置：它同时原生支持 OpenTelemetry，以及 Zipkin 与 Jaeger 所用的埋点协议。换句话说，你的组织无需修改应用代码，就能把 Zipkin 或 Jaeger 的埋点接进 Tempo。

## 分布式追踪工具

可选工具如此之多，值得细看几个 Kubernetes 上最流行的开源分布式追踪方案。它们的工作方式相似，因此做一次高层面的横向比较相当直接。

- [Zipkin](https://zipkin.io/) 是分布式追踪方案的先驱之一。它最初由 Twitter 开发、用 Java 编写，特性包括支持 Cassandra 和 Elasticsearch 作为存储后端，以及对 OpenTracing 标准的支持。
- [Jaeger](https://www.jaegertracing.io/) 是比 Zipkin 稍年轻一些的项目。它最初由 Uber Technologies 创建，后来成为[云原生计算基金会](https://www.cncf.io/)（CNCF）的孵化项目。它用 Golang 编写，和 Zipkin 一样支持 Cassandra 与 Elasticsearch 作为存储后端。一个显著区别是它与 OpenTracing 标准完全兼容。
- [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 是这份名单里最新的项目。Tempo 由 Grafana Labs 开发，从零开始就以高可扩展、高性价比和灵活为目标来构建。它同样支持用对象存储保存 trace，并兼容 Zipkin、Jaeger 与 OpenTelemetry 协议。

*如果你对托管式监控方案感兴趣，可以看看 [Grafana Cloud 中的 Kubernetes 监控](https://www.grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，所有 Grafana Cloud 用户（包括我们慷慨的免费套餐用户）都可以使用。如果你还没有 Grafana Cloud 账号，今天就可以[注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **追踪的最小单元是 span，不是请求**：一条 trace 的可读性取决于父子关系是否完整。埋点时最容易犯的错不是漏采，而是跨进程时没有透传 trace context，导致链路断在半路。
- **日志与追踪的分界线在「之间」与「之内」**：微服务内部的事件交给日志，服务之间的调用与耗时交给追踪；把两者关联起来（同一 trace ID）才能既看到症状又看到原因。
- **四段式工具链是稳定的分析框架**：Instrumentation / Pipeline / Storage / Visualization。任何一款产品都可以用这四段去评估——尤其要看它的 Pipeline 是否能按 trace 切批，以及 Storage 是否会被写入量压垮。
- **用对象存储换成本，是这个领域的普遍取向**：Tempo 把 trace 写成对象存储上的块，代价是查询需要靠缓存与索引补偿，收益是存储成本与容量几乎可以线性扩展。
- **选型先看协议，再看功能**：只要组件说 OTLP，未来换后端就是改配置；如果拘在 OpenTracing（已归档）上，迁移成本会在几年后一次性找上门。
- **Kubernetes 自身也在被追踪**：v1.22 之后系统组件可以走 OTLP 上报，这意味着控制平面的延迟问题不必再靠猜。
