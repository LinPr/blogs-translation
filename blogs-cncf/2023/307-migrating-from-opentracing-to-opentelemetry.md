# 从 OpenTracing 迁移到 OpenTelemetry

> 原文标题：Migrating from OpenTracing to OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2023/02/07/migrating-from-opentracing-to-opentelemetry/
> 发布日期：2023-02-07

---

## 核心要点

- Tyk 迁移的原因不是「追新」：OpenTracing 已废弃，而 OpenTelemetry 是唯一被所有主流可观测性厂商与开源工具共同支持的标准。
- 迁移有三条路径——用 bridge 把 OpenTracing 调用转发给 OTel SDK、加一层 Collector 做格式翻译、或用 OTel SDK 重写插桩；Tyk 选择了成本最高的第三条，因为原插桩需要补充大量有用信息。
- 判断「能不能上生产」要看两个独立维度：规范状态（tracing 规范已完全稳定并有长期支持）与语言 SDK 成熟度（Go 的 trace 是 GA，metrics 仍在开发中）。
- 上下文传播从 B3 / Jaeger native 统一收敛到 W3C Trace-Context，这是跨厂商互通的成本最低解。
- 插桩粒度直接决定三类成本：应用性能、出口网络带宽、后端存储；最低要求是覆盖所有入站与出站调用。
- PII 泄漏是真实且被验证过的风险——Oxeye 曾在多家部署中发现通过 tracing / telemetry 数据绕过认证、以他人身份登录线上支付平台。

## 导读

这是一篇迁移决策的复盘，而不是 API 教程。Tyk 的 API Gateway 早年用 OpenTracing 实现分布式追踪，随着 OpenTracing 废弃、OpenTelemetry 成熟，他们决定重做。文章先解释分布式追踪为什么需要「插桩 + 唯一 ID 传播」两件事，再按四个问题依次论证：这对用户有价值吗、OpenTelemetry 准备好了吗、要做多少工作量、以及动手前该想清楚什么。最后那五个自问清单（传播格式、粒度、PII、采样、开销）是全文最有复用价值的部分。

---

API 网关可以为请求访问系统中所有 Web 服务提供单一入口，从而简化可观测性这类运维关注点。由于所有请求都流经 API 网关，它就成了添加度量采集等功能的天然位置。

在[上一篇文章](https://tyk.io/blog/service-level-objectives-for-your-apis-with-tyk-prometheus-and-grafana/)中，我演示了如何把 Tyk API Gateway 采集的指标导出到 Prometheus，并利用它们在 Grafana 中上报服务级别目标。本文想讨论可观测性的另一个方面：分布式追踪。

在 Tyk，我们最近启动了从 OpenTracing 迁移到 OpenTelemetry 的工作。去年 10 月我在慕尼黑的 Kubernetes Community Days 上分享了我们的做法。

这篇博客用来讨论我们到目前为止学到的东西。如果你和我们一样，正处在用 OpenTelemetry 做可观测性的起步阶段，希望它对你有帮助。

## 分布式追踪、OpenTracing、OpenTelemetry 是什么？

先交代一点背景。

分布式追踪是一种在请求流经各个服务时对其进行监控与观测的技术。这里你可以看到一张应用示意图：两个前端（移动端与 Web 端）通过一个 API Gateway 调用三个不同的服务。

分布式追踪通常以服务地图（service map）或追踪视图（trace view）的形式呈现。

*服务地图，展示服务之间如何连接。*

分布式追踪让你可以可视化服务依赖关系、性能，以及每笔事务上的错误或异常延迟。这不仅有助于生产环境监控，也有助于应用全生命周期的优化——从开发、测试到生产。

*追踪视图，展示在每个服务中花费的时间。*

这就是 OpenTracing 与 OpenTelemetry 发挥作用的地方。在开源世界里，过去你会用 OpenTracing 给服务做插桩；如今，OpenTelemetry（OpenTracing 的演进）是新的标准。

## 分布式追踪是怎么工作的？

要让分布式追踪工作起来，你需要做两件事：

- 对你的环境做插桩，为关键操作（例如一次出站 HTTP 请求）采集并导出信息，比如耗时与错误详情。
- 确保每个服务都传播一个唯一标识该追踪的 ID。你可以通过 HTTP header 做到这一点。

服务的插桩与唯一 trace id 的传播由 OpenTelemetry SDK 完成。你的可观测性平台会接收所有这些数据，并用唯一的 trace id 把 span 拼在一起。

下面是在 [Jaeger](https://www.jaegertracing.io/) 这类可观测性工具中一条分布式追踪的样子（截图来自 [OpenTelemetry demo](https://github.com/open-telemetry/opentelemetry-demo)）。

这条链路的结构可以简化成这样：

{{< figure src="/images/posts/cncf/307-migrating-from-opentracing-to-opentelemetry/02-trace-propagation.svg"
    caption="一次请求穿过 Frontend、Tyk API Gateway 和两个后端服务；每个组件各产生一段 span，靠 HTTP header 里透传的 traceparent 拼成同一条链路。" >}}

## 可观测性是云原生软件的必备特性

在 Tyk，我们相信可观测性是任何软件的必备特性。在现代云原生系统中，每一个参与用户端到端请求的组件都应该能够上报遥测数据，用于监控、调试与优化。

这就是我们构建 Tyk Pump 的原因——一个开源组件，让你能把 Tyk API Gateway 中采集的指标与日志转换并传输到最流行的可观测性工具中。

在分布式追踪方面，我们几年前实现了 OpenTracing。现在 OpenTelemetry 逐渐成熟、OpenTracing 已被废弃，我们想迁移到 OpenTelemetry。

与给产品添加任何其他特性一样，以下是需要考虑的关键点：

## 这对你的用户有价值吗？

在过去几个月与用户合作的过程中，我们看到一个规律浮现出来：越来越多的公司在实现分布式追踪。对他们来说，能更深入地观察 Tyk API Gateway 有助于端到端地监控与排查 API 问题。

*从日志到追踪的文化转变。*

可观测性本质上要求从不同视角查看数据，以回答其他用户提出的更多问题。在 [CNCF 最终用户可观测性技术雷达](https://radar.cncf.io/2020-09-observability)中，一半的公司使用了五个或更多可观测性工具，其中三分之一有 10 个以上工具的使用经验。

这就是为什么 OpenTelemetry 对我们至关重要（实现一次开放标准，被所有重要可观测性厂商与开源工具支持）。它让我们的用户能在自己偏好的工具中，最好地利用我们 API Gateway 产生的遥测数据。

## OpenTelemetry 准备好了吗？

OpenTelemetry 有很多相互配合的部分，共同帮助你插桩、生成、收集与导出遥测数据。其中一些组件与语言相关，另一些与语言无关。要判断现在是否可以在生产中使用 OpenTelemetry，你需要先查看你想实现的信号对应的[规范状态](https://opentelemetry.io/docs/reference/specification/status/)。在这里我们可以看到，对 tracing 而言，「规范现已完全稳定，并纳入长期支持范围」。

接下来要查的是某个语言 SDK 的开发状态或成熟度。我们的 API Gateway 用 Go 编写，在 [Go SDK 页面](https://opentelemetry.io/docs/instrumentation/go/#status-and-releases)上可以看到 trace 信号被标记为 GA，而 metrics 仍是进行中的工作。

基于此我们明白：trace 可以推进，但导出 metrics 大概还得等，日志则要等更久。如果你想精确了解你的语言支持哪些功能，还有一份[更详细的合规矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md)。

> 💡 **译注**：这里把「规范状态」与「SDK 成熟度」分开看，是 OTel 早期最容易踩的坑。规范稳定只意味着「语义不会再变」，不代表某个语言的实现已经可用——Go 的 trace 在 2021 年就 GA 了，metrics 一直到 1.16 之后才稳定。因此在选型时查两张表比查一张表更靠谱：opentelemetry.io 的 spec status 页面告诉你信号本身稳不稳，各语言 SDK 页面告诉你当前这个库能不能上生产。

## 需要投入多少工作量？

为了解工程团队需要投入多少工作量，我们考察了从 OpenTracing 迁移到 OpenTelemetry 的几种不同方案：

- 第一种方案是用 [bridge 替换 OpenTracing 实现](https://opentelemetry.io/docs/migration/opentracing/)（例如 Jaeger client），改为 OpenTelemetry SDK。它在 OpenTracing 支持的所有语言中都可用。如果你对现有插桩满意、想保持不变，这是个好选择。
- 第二种方案是保留代码，借助 OpenTelemetry Collector 把追踪转换成 OpenTelemetry 格式。这与第一种方案非常相似，但你必须接受：使用 OpenTelemetry Collector 意味着你要部署并维护一个额外组件。
- 第三种方案是从零开始，重写插桩。这是最耗时的方案。

我们审视了当前的 OpenTracing 实现，意识到需要纳入很多有用的信息，因此决定从零开始。

三条路径的差别可以这样概括：

{{< figure src="/images/posts/cncf/307-migrating-from-opentracing-to-opentelemetry/01-migration-options.svg"
    caption="三种迁移路径：bridge 保留插桩代码、Collector 在链路上转换格式、重写插桩；后两者会分别引入额外运维组件与最大改造成本。" >}}

## （重新）给服务插桩前该问自己的五个问题

这就是我们当前所处的阶段——正在用 OpenTelemetry 为 API Gateway 做插桩。如果你是我们的开源或商业版本用户，想对这个即将到来的功能提供反馈，欢迎在我们的[社区帖](https://community.tyk.io/t/faq-opentelemetry-distributed-tracing/5682)下留言。

在这个过程中，我们总结出每个人都应该在给服务插桩前问自己的五个问题：

### 1. 应该实现哪种上下文传播？

- 使用分布式追踪时，每个服务与组件都会导出自己的 span（追踪的一部分）。需要一个唯一标识（trace id）把这些 span 缝合成端到端的分布式追踪。
- 过去，每个可观测性厂商与工具都实现了自己的格式来表达这个 trace id（B3、Jaeger native propagation）。几年前出现了新标准：[W3C trace-context](https://www.w3.org/TR/trace-context/)，这是 OpenTelemetry 推荐的标准。
- 这里有一个[很好的视频](https://www.youtube.com/watch?v=gviWKCXwyvY)，可以深入了解 OpenTelemetry 的上下文传播。
- 在 Tyk API Gateway 的 OpenTracing 支持中，我们对 Zipkin 支持 B3，对 Jaeger 支持 Jaeger native propagation。后续我们计划使用 W3C Trace-Context。

### 2. 应该暴露多少细节？

我们希望暴露足够多的细节，让用户能排查他们的 API 问题。但这同时会带来应用侧的性能成本、把追踪导出到你网络之外的网络成本，以及在可观测性平台中存储这些数据的存储成本。

一个不错的准则是：至少要给所有入站与出站调用做插桩。我们的一些用户只要这些；另一些用户则想了解 Gateway 内部发生的完整细节（限流、认证以及任何自定义插件各自的耗时）。

在属性（attribute）方面，我们正在考虑记录有助于解释性能波动的属性，例如与以下内容相关的属性：

- 用户（客户 id、设备类型）
- 你的软件（版本、功能开关）
- 数据流（响应大小、响应是否来自缓存）
- 基础设施（你的应用部署在哪台主机上）

### 3. 你是否在暴露 PII 数据？

我们必须确保没有暴露 PII 数据。

属性、标签、事件、日志，甚至 span 名称都可能包含个人可识别信息（PII）。根据地方与联邦法规，这些数据受法律保护，我们应当仔细考虑往 span 里加入什么数据。

[Oxeye 的研究团队发现了若干场景](https://www.oxeye.io/blog/how-insecure-application-tracing-and-telemetry-may-lead-to-sensitive-data-and-pii-leakage)，敏感数据通过云原生应用中的追踪与遥测采集被泄漏。在众多部署中，他们发现其中一例属于一家领先的在线支付服务公司。

更深入的调查表明，利用追踪与遥测数据，恶意用户可以绕过认证机制，以其他合法用户的身份登录该在线支付服务平台，访问其个人数据并代表他们执行操作。我们不希望从我们 Gateway 采集并导出的信息发生这种事。

### 4. 应该实现哪种采样器？

采样是一种减少采集并发送到后端的追踪数量的机制。你可以在追踪采集的不同阶段实现采样，从而帮助降低网络与存储成本。

对于头部采样（head-based sampling），最早的采样发生在追踪之前；也可以更晚在 Collector 里做尾部采样（tail-based sampling）。如果决定不采样，你就要承担云厂商高额账单的风险。

- 在预生产环境中，建议使用「alwayson」——从不采样。
- 在生产环境中，根据系统负载开始采样是合理的。
- 对我们的 API Gateway 而言，这意味着它必须可配置；我们无法替用户和他们的环境做这个决定。

> 💡 **译注**：选 head-based 还是 tail-based，本质上是「用成本换信息完整性」的取舍。头部采样在请求入口就决定去留，代价极低，但会按比例丢掉错误与慢请求这类长尾——而这恰恰是排障最需要的；尾部采样要先把整条链路的所有 span 缓冲在 Collector 内存里，等 trace 结束再判断「错误必须留、快的随机丢」，信息完整但内存与延迟开销都显著上升。Tyk 把采样策略做成可配置项，正是因为这个决定依赖具体流量特征。

### 5. 插桩会带来多少开销？

最后一个问题——大概也是很多用户在我们发布这个新功能后立刻会问的——它会增加多少开销？理解这种影响对于为 span 选择合适粒度至关重要。创建与结束 span、添加属性都可能产生延迟。

性能对 Tyk 至关重要，因此在 Tyk Gateway 推进 OpenTelemetry 支持的过程中，我们会针对它运行[我们的性能基准测试](https://tyk.io/performance-benchmarks/)，以确保开销最小。

## 接下来

我们在网络研讨会「Open Telemetry：API 可观测性的未来」中展望了 OpenTelemetry 未来会给 API 可观测性带来哪些变化。[现在观看录播](https://tyk.io/webinar/opentelemetry-the-future-of-api-observability/)。

---

## 总结

- **迁移的直接动因是生态收敛**：OpenTracing 已废弃，而 OpenTelemetry 被所有主要厂商与开源工具共同支持，实现一次就能让用户的遥测数据进入任意后端。
- **三条路径按「保留多少代码」排序**：bridge 改动最小、Collector 需要额外运维一个组件、重写插桩成本最高但能用到 resource、语义约定等新模型。Tyk 因为需要补足信息量而选择了重写。
- **成熟度要分信号看**：trace 规范已稳定、Go SDK 的 trace 已 GA，但 metrics 与 logs 在当时仍未稳定，迁移计划应按信号分批推进。
- **传播格式统一到 W3C Trace-Context** 是跨厂商互通的关键一步；继续沿用 B3 或 Jaeger native 会让你在换后端时重新付出改造成本。
- **两个容易被低估的风险**：一是 PII——attribute、tag、span 名称都可能泄露个人信息，甚至被用来绕过认证；二是采样策略，head-based 便宜但会丢掉最需要排障的长尾，tail-based 完整但要付出 Collector 内存代价。
- **一句话**：迁移的技术难点不在换 SDK，而在于动手前把传播格式、粒度、PII、采样、开销这五个问题先回答清楚。
