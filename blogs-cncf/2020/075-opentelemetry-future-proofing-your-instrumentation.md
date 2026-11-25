# OpenTelemetry：让你的插桩面向未来

> 原文标题：OpenTelemetry: Future-Proofing Your Instrumentation
> 原文链接：https://www.cncf.io/blog/2020/08/06/opentelemetry-future-proofing-your-instrumentation/
> 发布日期：2020-08-06
> 原文作者：John Watson（New Relic 首席工程师）、Lavanya Chockalingam（New Relic 高级产品营销经理），原文发布于 New Relic blog

---

## 核心要点

- OpenTelemetry 由 OpenTracing 与 OpenCensus 合并而成，是 CNCF 项目，提供一套统一的 API、库与规范，把「插桩」与「数据发往哪个后端」解耦。
- 项目由五部分组成：规范（Specifications）、API、SDK（Java/Python/Go/Erlang 等语言的参考实现）、Exporters、Collector。
- 核心术语只有五个：Trace（span 组成的有向无环图）、Span（命名且计时的操作）、Metric、Context（span context + correlation context）、Context Propagation。
- 架构分三层：API（只定义接口）、SDK（Tracer pipeline + Meter pipeline + 共享 Context 层）、Collector（独立进程，可做 tail-based sampling）。
- SDK 的 `SpanProcessor` / `SpanExporter` 都是可插拔的：批处理、采样算法、导出协议都能替换，这是厂商接入生态的最省力方式。
- 导出模型支持 push（按时间间隔主动上报，如 New Relic）与 pull（后端按需拉取，如 Prometheus）两种；本文写作时 metrics 与 logs 的规范仍在开发中。

## 导读

这篇回答的是「为什么要用 OpenTelemetry 而不是厂商私有 agent，它内部又是怎么分层的」。作者先交代项目由来（OpenTracing + OpenCensus 合并）与五个组成部分，再逐层拆 API、SDK、Collector，重点解释每层「负责什么、不负责什么」——比如 API 不管数据怎么送到后端，SDK 才是可替换实现，Collector 在进程之外独立运行。文中还给了 Span、Context、Context Propagation 这几个最容易混淆的术语的定义，以及 push/pull 两种 exporter 的区别。读完你能画出 OTel 的三层结构，也能判断自己该在哪一层做定制（采样、批处理、导出格式）。

---

作为开发者，你关心应用的性能，也知道要为遥测数据找到合适的插桩方式有多难。一种选择是用厂商私有的 agent，但如果你不想被那个 agent 的厂商锁死呢？

你可以用 [OpenCensus](http://opencensus.io/) 或 [OpenTracing](https://opentracing.io/) 这样的开放标准，但要判断哪个选项适合你的应用与工作流并不容易。你选的任何方案都必须能随着应用演进伸缩并适应你的需求。同时，你所选的插桩能遵循一套可跨厂商、跨项目共享的标准，这一点也越来越重要。

厂商中立的开放标准很重要。而 [OpenTelemetry](https://opentelemetry.io/)——一个 [CNCF（Cloud Native Computing Foundation）](https://www.cncf.io/)项目——已经创造出一份开放规范，你可以用它来标准化「如何采集遥测数据并发送到后端平台」。

本文会进一步解释 OpenTelemetry 项目——它如何工作、带来什么好处，以及如何上手。

## 什么是 OpenTelemetry？

在创立之初，OpenTelemetry 由 OpenTracing 与 OpenCensus 两个项目合并而成。OpenTelemetry 提供单一的一套 API 与库，用来标准化采集与传输遥测数据的方式。OpenTelemetry 为插桩提供安全、厂商中立的[规范](https://github.com/open-telemetry/opentelemetry-specification)，让你可以把数据发送到自己选择的不同后端，比如 New Relic。

OpenTelemetry 项目由以下组件构成：

- 规范（Specifications），用于驱动所有项目之间的一致性
- API，包含基于规范的接口与实现
- SDK（API 的参考实现），专门为 Java、Python、Go、Erlang 等语言创建
- Exporters，让你能把数据发送到自选的后端
- Collectors，提供与厂商无关的处理与导出实现

（下面的架构一节会进一步展开这些组件。）

### 关键术语

如果你是 OpenTelemetry 新手，以下是你需要了解的关键术语：

- **Traces（链路）**：请求穿过分布式系统过程中的活动记录。一条 trace 是 span 组成的[有向无环图](https://en.wikipedia.org/wiki/Directed_acyclic_graph)。
- **Spans（跨度）**：命名且计时的操作，代表一条 trace 中的单个操作。span 可以嵌套，形成 trace 树。每条 trace 包含一个 root span，通常描述端到端延迟，并可选地为它的子操作带一个或多个 sub-span。
- **Metrics（指标）**：关于服务的原始测量值，在运行时采集。OpenTelemetry 定义了三种 metric instrument：counter、measure 与 observer。observer 支持异步 API，按需采集指标数据，每个采集间隔一次。
- **Context（上下文）**：一个 span 包含一个 **span context**，它是一组全局唯一的标识符，代表每个 span 所参与的、唯一的那个请求，也是把 trace 信息跨越服务边界传递所需的数据。OpenTelemetry 还支持 **correlation context**，可以携带任意用户自定义属性。correlation context 不是必需的，组件可以选择不传递或不存储这些信息。
- **Context propagation（上下文传播）**：把上下文打包并在服务之间传递的手段，通常通过 HTTP 头。上下文传播是 OpenTelemetry 体系的关键部分，除 tracing 之外还有一些有意思的用例，例如做 A/B 测试。OpenTelemetry 支持多种上下文传播协议，为避免出问题，在你的应用中始终只用一种方式很重要。举例来说，如果你在某个服务里用了 [W3C 规范](https://www.w3.org/TR/trace-context/)，那么整个系统里都得用它。

## OpenTelemetry 的优势

通过把 OpenTracing 与 OpenCensus 合并成单一的开放标准，OpenTelemetry 带来以下好处：

- **选择简化。** 你不需要在两种标准之间做决定。你现在正在用 OpenTracing 或 OpenCensus？不必担心，OpenTelemetry 为这两个项目都提供向后兼容。
- **跨平台。** OpenTelemetry 支持多种语言与后端。它提供一条厂商中立的路径，在不改动现有插桩的前提下采集遥测数据并传输到后端。这是一个满足开发者对这类自由之诉求的重要项目。
- **可观测性流程简化。** 正如 OpenTelemetry 自己所说，「有效的可观测性需要高质量的遥测数据。」可以预期会有更多厂商转向 OpenTelemetry，因为适配并针对单一标准做测试要容易得多。

简而言之，你不必被决策的琐碎细节拖住，而可以把精力放在构建出色、可靠的、面向问题的软件上。这才是全部意义所在。

[视频：OpenTelemetry 概览（Wistia）](https://fast.wistia.net/embed/iframe/154rrpyjwv)

## 使用 OpenTelemetry

OpenTelemetry 的 API 与 SDK 附带大量快速上手指南与[文档](https://opentelemetry.io/docs/)，你可以立刻学会如何摄入数据。例如 [Java 的快速上手指南](https://github.com/open-telemetry/opentelemetry-java/blob/master/QUICKSTART.md)就概述了如何获取 tracer、创建 span、添加属性，以及在各 span 之间传播上下文。

你也会找到常见用例的示例来帮助你起步。这些示例提供了可运行的实际代码，演示如何为 HTTP/gRPC 服务端与客户端、数据库连接器等做插桩。

下图把一次遥测数据从被插桩代码到后端的路径串起来：

{{< figure src="/images/posts/cncf/075-opentelemetry-future-proofing-your-instrumentation/01-flow.svg" caption="应用代码只调用 API；SDK 在其背后完成采样、聚合与批处理；最后由 Exporter 转成后端能接受的格式并发送。API 与 SDK 的分离正是「同一份插桩可以换任意后端」的结构性原因。" >}}

用 OpenTelemetry 的 trace API 给应用做好插桩之后，你可以用 [OpenTelemetry registry 里的预置 exporter](https://opentelemetry.io/registry/) 把 trace 数据发往 New Relic 这样的可观测性平台，或任何其他后端。

metrics 与 logs 的规范仍在开发阶段，但一旦发布，它们将在实现 OpenTelemetry 的主要目标上发挥重要作用：确保各种库与框架内置全部遥测数据类型，让开发者无需自己插桩就能摄入遥测数据。

## OpenTelemetry 的架构组件

由于 OpenTelemetry 面向厂商与可观测性后端、且要跨语言，它极其灵活可扩展，同时也相当复杂。OpenTelemetry 默认实现的架构可以拆成三个组件：

1. OpenTelemetry API
2. OpenTelemetry SDK，包含：
   - Tracer pipeline
   - Meter pipeline
   - 共享的 Context 层
3. Collector

{{< figure src="/images/posts/cncf/075-opentelemetry-future-proofing-your-instrumentation/02-layers.svg" caption="API 只声明接口，SDK 是可替换的实现（Tracer pipeline 与 Meter pipeline 共享一个 Context 层），Collector 则完全在进程之外独立运行——所以「换后端」可以只改 exporter 或 Collector 配置，不动业务代码。" >}}

![OpenTelemetry 架构](http://newrelic-wpengine.netdna-ssl.com/wp-content/uploads/opentelemetry_architecture.jpeg)

我们逐个来看每个架构组件。

### OpenTelemetry API

应用开发者用 OpenTelemetry API 给自己的代码做插桩，库作者用它把插桩直接写进自己的库里。API 不处理运维层面的事，也不管数据如何发往厂商后端。

API 可以分为四部分：

1. Tracer API
2. Metrics API
3. Context API
4. 一组语义约定（semantic conventions）

#### Tracer API

Tracer API 支持生成 span，span 是命名且计时的操作，代表 trace 中一段连续的工作。span 可以被赋予 `traceId`，也可以选择性地标注带时间戳的事件。Tracer 给 span 打上名称与版本标签。查看数据时，与某个 Tracer 关联的名称与版本让你能追溯是哪个插桩库生成了这些 span。

#### Metric API

[Metric API](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/metrics/api.md) 提供对多种 Metric instrument 的访问，例如 *Counters* 与 *Observers*。Counter 让你计数。Observer 让你在离散时间点上测量取值；例如，你会用 Observer 来「观察」那些不发生在某个 `Span` 上下文中的值，比如当前 CPU 负载或磁盘剩余的总字节数。完整覆盖各类指标用例的 instrument [清单](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/metrics/api.md#the-instruments)见规范。

#### Context API

Context API 把上下文信息——例如 [W3C Trace Context](https://www.w3.org/TR/trace-context/)、[Zipkin B3 头](https://github.com/openzipkin/b3-propagation)或 [New Relic 分布式追踪](https://docs.newrelic.com/docs/understand-dependencies/distributed-tracing/get-started/introduction-distributed-tracing)头——添加到使用同一「上下文」的 span 与 trace 上。此外，这个 API 还让你能跟踪 span 在系统内如何传播。上下文会随着 trace 从一个进程传播到下一个进程而更新。Metric instrument 始终能访问当前上下文。

#### 语义约定

最后，OpenTelemetry API 包含一组[语义约定](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/overview.md#semantic-conventions.md)，其中包括 span 命名、属性命名的指南与规则，以及如何把错误与 span 关联（等等）。通过把这一点编码进 API 规范，OpenTelemetry 项目确保所有插桩——无论作者是谁、语言是什么——都包含相同的语义信息。这项能力对希望为所有用户提供一致 APM 体验的厂商极有价值。

[视频：语义约定与 API（Wistia）](https://fast.wistia.net/embed/iframe/sylxrsbow4)

### OpenTelemetry SDK

接下来，OpenTelemetry SDK 是 OpenTelemetry API 的*实现*。SDK 大致由三部分组成，与刚才讲的 API 一一对应——一个 Tracer、一个 Meter，以及把它们串起来的共享 Context 层。

理想情况下，SDK 应当满足 99% 的标准用例，但必要时你可以定制 SDK。例如在 Tracer pipeline 的实现里，除了「核心实现如何与共享 Context 层交互」这一点之外，其他任何东西都可以定制。举例来说，在 Tracer pipeline 的实现内部，你可以定制它使用的采样算法。

#### Tracer pipeline

在[配置 SDK](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/sdk.md) 时，你会把一个或多个 `SpanProcessor` 关联到 Tracer pipeline 的实现上。`SpanProcessor` 观察 span 的生命周期，并在合适的时机把 span 交给 `SpanExporter`。SDK 内置了一个简单的 SpanProcessor，它把结束的 span 逐个直接转发给 exporter。

SDK 还包含一个批处理实现，按可配置的时间间隔成批转发已结束的 span。不过，由于 `SpanProcessor` 的实现接受插件，你可以实现自己的 processor 并赋予它自定义行为。举例来说，如果你的遥测后端支持查看「进行中」的 span，你可以写一个 `SpanProcessor` 实现，在 span 状态每次变化时都把 span 送去导出。

Tracer pipeline 的末端是 `SpanExporter`。exporter 的职责很简单：把 span 从 OpenTelemetry 的表示形式转换成遥测后端所需的任何形式，并发给该后端。提供一个自定义 `SpanExporter` 是遥测厂商参与 OpenTelemetry 生态最省力的方式。

#### Meter pipeline

Meter pipeline 比 Tracer pipeline 复杂得多，因为 metrics 本身比 spans 复杂。下面的描述基于 SDK 的 Java 实现，其他语言可能有所不同。

Meter pipeline 创建并维护多种类型的 metrics 插桩，包括 Counter 与 Observer。每个 instrument 实例都需要以某种方式聚合。默认情况下，Counter 按数值求和聚合，Observer 按最后一次记录的取值聚合。所有 instrument 类型都有为其定义的默认聚合方式。

（截至本文写作时，为 metrics 插桩配置自定义聚合的能力仍处于提案阶段。）

Meter Pipeline 的实现在各语言之间目前仍有差异，但在所有情况下，指标聚合结果都会被送到 `MetricExporter`。同样地，如同 span 的情形，厂商可以提供自己的 exporter，把 metric aggregator 生成的聚合数据转换成遥测后端所需的类型。

OpenTelemetry 支持两种风格的 exporter：基于「push」的 exporter，由 exporter 按时间间隔主动把数据发给后端；以及基于「pull」的 exporter，由后端在自己需要时来查询数据。New Relic 是 push 型后端的例子，[Prometheus](https://prometheus.io/) 是 pull 型后端。

#### 共享的 Context 层

共享 Context 层位于 Tracer 与 Meter pipeline 之间，它让所有非 observer 的指标记录都能在一个正在执行的 span 的上下文中发生。你可以用 *propagator* 定制 Context，propagator 负责把 span context 传播进系统、也传播出系统。如前所述，所有 OpenTelemetry SDK 实现都提供 W3C Trace Context 规范的实现，但你也可以选择性地加入 Zipkin B3 传播，或其他方式。

### Collector

OpenTelemetry Collector 是一个独立服务，可以从多种来源摄入 metrics 与 spans，包括 [Zipkin](https://zipkin.io/)、[Jaeger](https://www.jaegertracing.io/) 与 OpenCensus。collector 能对 span 做[tail-based sampling](https://docs.newrelic.com/docs/understand-dependencies/distributed-tracing/get-started/how-new-relic-distributed-tracing-works#tail-based)，并能把 spans 与 metrics 导出到大量厂商与开源遥测系统，包括 New Relic。

> 💡 **译注**：为什么 tail-based sampling 必须放在 Collector 上？head sampling 在 SDK 里做决策，此时请求才刚开始，SDK 根本不知道这条 trace 最后会不会报错、会不会超时，只能按固定比例或按 trace id 哈希来抽样——于是「罕见的错误链路」大概率被抽掉。tail sampling 要等一条 trace 的**所有 span 都到齐**（或等一个决策超时窗口）才决定留不留，因此能按「状态码是 5xx」「耗时超过 1s」这类后验条件保留。代价是 Collector 必须按 `traceId` 把同一 trace 的 span 缓冲在同一个实例上（通常靠 load-balancing exporter 做一致性哈希），并且内存占用正比于「等待窗口内的数据量」。

关于 OpenTelemetry 架构的更多信息，见[完整规范](https://github.com/open-telemetry/opentelemetry-specification/blob/master/README.md)。

## 今天就开始探索 OpenTelemetry

目前 [OpenTelemetry 处于 beta 阶段](https://blog.newrelic.com/product-news/opentelemetry-beta-support-new-relic-one/)。现在正是开始探索这个项目能为你做什么的理想时机。

看看这个[基础 Java 示例](https://github.com/newrelic/opentelemetry-exporter-java)，它演示了如何给代码做插桩，把 metrics 与 traces 发送到 New Relic 这样的后端。

***想了解更多 New Relic 参与的其他开源项目，请访问[New Relic Open Source](http://opensource.newrelic.com/)。***

## 总结

- 三层结构的价值在于「接口 / 实现 / 进程外」三件事被分开：API 不含导出逻辑，所以同一份插桩代码在换 SDK 实现或换后端时不需要改；Collector 在进程之外，所以采样、批处理和格式转换可以下移到基础设施层统一做。
- `SpanProcessor` 是最该被定制的扩展点，而不是 `SpanExporter`。批处理间隔、采样算法（如 tail-based sampling）都在 processor 层；只有在后端协议不被任何现成 exporter 支持时才需要自己写 exporter。
- 上下文传播必须全局只用一种协议，这是本文反复强调的点：混用 W3C Trace Context 与 B3 会导致跨服务调用链在某个边界断掉，而断链的表现是「某些 span 单独存在、parent id 为空」，很难直观定位。
- push 与 pull 是两种不同的成本模型：push 型 exporter 按时间间隔上报，空闲时也产生请求；pull 型（Prometheus）由后端按抓取周期来拉，天然支持服务发现与目标消失检测，但要求端点长期可达。
- 本文反映的是 2020 年的状态：metrics 与 logs 规范尚在开发、自定义聚合仍在提案、整体处于 beta。今天回看，这些都已落地，因此文中「尚不支持」的描述属于历史边界而非现状。
- 术语上容易混淆的是 span context 与 correlation context：前者是 W3C 定义的、保证跨服务可关联的唯一标识，后者是 OTel 早期对 baggage 的称呼，可携带任意业务属性，但组件可以合法地丢弃它——别把业务关键数据只放在 correlation context 里。
