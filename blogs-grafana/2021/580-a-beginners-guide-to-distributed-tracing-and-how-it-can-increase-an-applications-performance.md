# 分布式追踪入门：它如何提升应用性能

> 原文标题：A beginner’s guide to distributed tracing and how it can increase an application’s performance
> 原文链接：https://grafana.com/blog/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/
> 发布日期：2021-01-26

---

## 核心要点

- Grafana Tempo 的唯一依赖是对象存储，不需要维护 Elasticsearch 或 Cassandra 集群就能横向扩展，代价是只支持按 trace id 检索。
- 一个 Prometheus 查询在 Cortex 内部穿过 4 个服务只花约 18 毫秒，trace 能把这 18 毫秒逐段摊到每个 span 上。
- 追踪真正解决的是长尾问题：P90 只有 15 毫秒而 P99 到了 5 秒时，指标和日志都指着「正常」，只有 trace 能指出那 5 秒花在哪个环节。
- span 之间靠 parent-child 关系还原成一棵树，跨服务则依赖 HTTP/gRPC header 传递 trace id 与 parent span id。
- 单体应用同样适用：一次查询可能穿过成百上千个模块，和微服务里穿过成百上千个服务一样难定位。

## 导读

分布式追踪常被排在日志和指标之后，很多人不清楚它到底补上了哪块空缺。这篇入门文章先回头讲清 metrics 与 logs 的能力边界——指标擅长聚合但颗粒粗，日志擅长按时间顺序讲「发生了什么」但讲不清单个请求；随后用 Cortex 里一次 18 毫秒的查询说明 trace 如何把单个请求拆到 span 级别，并解释长尾延迟（P99 5 秒而 P90 15 毫秒）为什么只有追踪能定位。最后落到实现细节：span 之间靠父子关系建树，跨服务靠 header 传 context，两者合起来才让后端能重建完整调用链。

---

大多数人都在给应用做插桩：日志是最容易的第一步，之后是指标。

追踪（tracing）排在这两者后面，用得可能也比其他可观测性模式少一些。

我们希望能改变这一点。

Grafana Labs 最近发布了一个易运维、高可扩展、成本友好的分布式追踪后端：[Grafana Tempo](https://grafana.com/oss/tempo/)。Tempo 唯一的依赖是对象存储。与其他追踪后端不同，Tempo 不需要一个难以管理的 Elasticsearch 或 Cassandra 集群就能达到极大规模。Tempo 只支持按 trace id 检索；日志和 Prometheus exemplar 可以高效地把 trace 找出来。简而言之，Tempo 让我们能以比以往更低的运维成本和复杂度，把追踪扩展到尽可能大的规模。

2 月 4 日，Grafana Labs 高级后端开发工程师 Joe Elliott 将主持一场网络研讨会，讲如何用 Tempo 开始做追踪，以及 Grafana 中那些把指标、日志、追踪无缝串起来的集成。你可以在[这里报名参加](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/)。

在此之前，这里先给出分布式追踪的基础轮廓。除了解释追踪如何工作，我们也会说明开发者为什么应该把分布式追踪纳入自己的应用，以及为什么投入时间和金钱去搭建基础设施、写追踪代码，能提升应用的性能。

## 可观测性基础：指标与日志

在讨论追踪之前，先回顾一下指标和日志，这有助于看清追踪能为你做什么、能填上哪个洞。

指标最大的优势是什么？可聚合。它们是我们系统行为的聚合结果，因此易于查询、存储便宜。它们通常以时间序列数据的形式存储，也就是一个时间戳加一个值，压缩效果非常好，这使得存储和快速查询都变得很容易。

但在讨论指标时，基数（cardinality）是个主要因素，尤其是基数过高的时候。当加入过多指标或标签时，就会发生基数爆炸，进而抬高存储成本、索引体积和查询速度的开销。简而言之，你已经把指标的意义给抵消掉了。

指标本该是简单的。我们用很小的索引覆盖海量数据，用少量的数据覆盖应用中极大范围的行为。正因为如此，我们希望指标是聚合过的——这正是指标存在的意义，也是我们存储和查询它们的原因。

除了指标，日志也是评估服务健康度的一种重要插桩形式。

Grafana Labs 使用 [Grafana Loki](https://grafana.com/oss/loki/)，一个受 Prometheus 启发、可水平扩展、高可用、多租户的日志聚合系统。它的设计目标是[极具成本效益且易于运维](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/)。它不索引日志内容，而是为每个日志流索引一组标签。

上面展示的查询和日志来自 Grafana Labs 的某个应用。用户可以只看单个服务，查询该服务内产生的所有日志；也能看到某个序列的「事件」；还可以跨大量服务查询，有时把一整组服务都捞出来，找特定错误或一般性错误。

但无论哪种情况，日志都是按时间顺序发生的一系列事件。

最常见的模式是：某人收到告警，或者在概览层面的仪表盘上注意到某个指标不对劲。接下来的步骤通常是写一些查询，在指标引擎里大致定位出哪里有问题、哪些服务出了问题；然后用日志取出该服务更详细的信息。

指标和日志可以配合起来定位问题，但它们都缺了重要的一环。指标适合聚合，却缺少细粒度信息。日志擅长揭示应用内（甚至跨应用）按顺序发生了什么，却看不出单个请求在某个服务内部是如何表现的。

要追一个请求、弄清楚它为什么慢，是很难的。日志会告诉我们某个服务为什么出问题，但可能讲不出某个特定请求为什么出问题。

## 为什么要用分布式追踪？

追踪就是这一切的答案。

分布式追踪是一种跟踪单个请求的方式，它能记录单个请求穿越基础设施中所有服务的过程。

上一页高亮的是一个打到 Cortex 的 Prometheus 查询——Cortex 是可扩展的 [Prometheus](https://grafana.com/oss/prometheus/) 项目，它[已在 CNCF 内晋级到孵化阶段](https://grafana.com/blog/2020/08/20/cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf/)。这个请求先后穿过 4 个不同的服务，总共约 18 毫秒，其中包含了大量关于请求如何被处理的细节。如果这个请求花了 5 秒、10 秒或者更糟的时间，trace 就能准确告诉我们这 10 秒花在哪里——也许还能说明为什么在某些环节花了时间——从而帮助我们理解基础设施里发生了什么，以及如何修复问题。

在追踪中，span（跨度）表示某个应用中一个工作单元，也就是上面查询里所有横向的条。如果我们向某个后端、数据库或缓存服务器发起查询，可以把这些调用包进 span 里，从而获得每一段耗时多久的信息。

span 之间以多种方式相互关联，但主要是一种父子关系。所以在这次 Cortex 查询里有两个相关的 span：`promqlEval` 是父，`promqlPrepare` 是子。正是靠这种关系，我们的追踪后端才能拿到所有这些 span，把它们真正重建成一条完整的 trace，并在我们查询时返回它。

分布式追踪最大的收获是诊断长尾。

比如有一组查询打到一套格外复杂的基础设施上，P50 可能正常，P90 可能是 15 毫秒，但 P99 可能是 5 秒——这 5 秒必须降下来。除了这个偏高的 P99，所有指标看起来可能都没问题。缓存和数据库可能响应很快。那为什么有些查询就是特别长？

追踪是诊断这类问题的好办法。你可以找出这些较长的查询，进入 trace 深入研究查询或请求的具体行为，从而判断该把开发精力投在哪里。

上面的例子展示的是 Uber 曾经那套非常复杂的微服务基础设施，流行的开源端到端分布式追踪系统 [Jaeger](https://www.jaegertracing.io/) 就诞生于那里。不过，虽然微服务天然适合用追踪来判断和理解请求如何穿过各个服务、并获取相关信息，追踪在单体应用里同样有效。

单体可以非常复杂。它可能有极其复杂的模块，一次查询可能穿过成百上千个模块，就像一次查询可能穿过成百上千个服务一样。要理解某个具体查询在单体内部是如何执行的会非常困难，而追踪同样能照亮这一块。所以无论是单体、微服务，还是两者的混合，分布式追踪都很有价值。

## 上下文传播

不管是 10 个服务还是 100 个服务，它们都在接收请求，都在构建描述请求行为的 span。所有这些 span 之后都会各自独立地发送或流式传输到后端。那么问题就来了：我们怎么把它们重建起来？

这就是上下文传播（context propagation）登场的地方。

开发者可以有意识地在 HTTP 请求中传播上下文，用来完成追踪之类的功能。这个上下文会随着请求执行的各个函数一路传下去，也应该继续传给下一批服务。

追踪信息就埋在这个上下文里，比如 trace id 或 parent span id，它们帮助我们在把 span 发到后端之后重建调用关系。所以每次你创建一个 span，它都会去看上下文，检查是否已有现存的 span 或现存的 trace。如果有，它就会成为这条 trace 的一部分，沿用那个 trace id，从而让后端得以重建。

{{< figure src="/images/posts/grafana/580-a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/01-context-propagation.svg"
    caption="上下文传播：trace id 与 parent span id 随每一跳的 header 传下去，服务内部则靠内存 context 对象流转。" >}}

在服务之间，上下文会被附加到 HTTP header 或 gRPC 的 header 与 metadata 上，随着我们对后端的查询一起走。然后这些 metadata 就把 trace 传播到了各个服务。所以在服务内部我们用内存里的 context 对象，跨服务时我们用 header 或与查询关联的其他 metadata。

在这些各自独立上报的 span 之间，唯一的黏合剂就是那个 trace id；后端收到一批 span 之后，按同一个 trace id 归并、再按 parent span id 拼出层级，才还原成我们在 Grafana 里看到的那棵树。

{{< figure src="/images/posts/grafana/580-a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/02-span-to-trace.svg"
    caption="span 各自独立上报，Tempo 只按 trace id 归并成完整 trace；这也解释了 Tempo 为什么只支持按 trace id 检索。" >}}

> 💡 **译注**：为什么必须是「服务内用 context 对象、跨服务用 header」？因为一次进程内的函数调用可以共享内存，context 就是那个在函数签名里一路透传的载体；一旦跨进程，内存不共享，唯一能带走信息的只有请求本身携带的 metadata。这也解释了追踪采样的一个常见坑：如果中间件、消息队列或异步任务丢了 header，trace 就会在那里断成两截，后端看到的是两条互不相干的 trace，而不是一条长链路。

## 追踪是怎么工作的

你可以[在这里看一个演示](https://grafana.com/go/webinar/introduction-to-distributed-tracing/)：拿一个简单应用，为它加上追踪插桩，构建 span，再把这些 trace 卸载到 Jaeger 后端。在这个视频里你还会看到典型的工作流：跑一次 Loki 搜索、从 Jaeger 取出 trace、在 Grafana 里查看这条 trace。

视频里还会更深入地讲 span，以及附加日志、事件或标签这类 metadata 如何提供更多信息，说明请求流经你的架构时到底发生了什么。

你可以在 GitHub 上[克隆这个仓库](https://github.com/joe-elliott/tracing-example)，把它作为参考。

一定要收看 [2 月 4 日关于如何上手 Tempo 的网络研讨会](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/)，了解更多把追踪用好的方法。

你也可以在 [Grafana Cloud](https://grafana.com/products/cloud/) 上免费获得 Tempo 的公测访问权限。我们推出了新的免费与付费 Grafana Cloud 套餐，适配各种使用场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user)。

---

## 总结

- **三种信号各管一段**：指标回答「整体是否异常」，日志回答「哪个服务出事、按时间发生了什么」，追踪回答「这一个请求的时间花在哪」，三者不可互相替代。
- **追踪的性价比在长尾**：平均值和 P90 都正常时，追踪是唯一能把 P99 那几秒拆开的工具，因此它最该用在「指标看着没问题但用户就是慢」的场景。
- **Tempo 的取舍很明确**：只要对象存储、运维极简、可无限扩展，代价是放弃按标签或内容检索能力，找 trace 要靠 trace id、日志或 exemplar 反查。
- **上下文传播是成败关键**：header 在哪一跳丢失，trace 就在哪一跳断裂；接入异步队列、消息中间件时要专门确认 metadata 有没有透传。
- **单体同样需要追踪**：调用深度不比微服务浅，模块间的调用链一样是黑盒。
- 一句话：追踪不是「更细的日志」，而是把单个请求的一生记录成结构化数据，让性能问题从猜测变成定位。
