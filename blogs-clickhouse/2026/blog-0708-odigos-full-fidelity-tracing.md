# 别在生产里猜：用 ClickHouse 与 Odigos 做全保真的大规模链路追踪

> 原文标题：Stop guessing in production: Full fidelity tracing at scale with ClickHouse and Odigos
> 原文链接：https://clickhouse.com/blog/odigos-full-fidelity-tracing
> 发布日期：2026-05-06
> 原文作者：Will Searle

---

## 核心要点

- 故障往往不发生在你以为的地方，而是藏在**可观测性缺口**里：缺 span、异步链路断链、遥测缺少解释力所需的上下文。
- 组合方案是 **ClickStack**（ClickHouse 原生的可观测性后端）+ **Odigos**（零代码 OpenTelemetry 埋点平台），前者负责存与查，后者负责采得细。
- Odigos 基于 **eBPF** 挂载用户态与内核事件，不改二进制、不注入语言 agent，就能拦截 HTTP、gRPC、数据库客户端与 Kafka 客户端的调用。
- Odigos 的遥测控制面会依据**延迟分布与错误率**动态调整 trace 载荷，而不是靠静态采样率——健康时降本，劣化时自动加细节。
- 在 AWS VM 上，ClickStack 用 all-in-one 发行版一条命令拉起，OTLP 的 gRPC 与 HTTP 端点就绪，schema 无需手工建。
- 借助 ClickHouse 的高吞吐与 SQL 查询能力，从流量产生到结论输出可以压缩到分钟级。

## 导读

这篇要回答的是一个很具体的问题：系统看起来「已经全埋点了」，为什么出故障时还是要靠猜？作者的诊断是埋点覆盖不全、异步边界丢上下文、span 保真度不够三件事叠加。解法是把 Odigos 的 eBPF 零代码埋点与 ClickStack 的 ClickHouse 后端拼起来：前者在库级别把 span 采全（连 Kafka 消息体、堆栈、代码属性都带上），后者把这些高保真数据按列式存下来、用 SQL 直接查。文章给了在 AWS VM 与 Kubernetes 上的完整落地步骤，也讲了自定义埋点与运行时注入的做法。读完后你能判断自己团队该不该用这条路径，以及代价在哪里。

---

故障很少从你预期的位置开始。它们起于可观测性的缺口：缺失的 span、跨异步系统断掉的链路、缺少解释「发生了什么」所需上下文的遥测。即便在看起来已经完整埋点的系统里，最关键的路径往往也是最不可见的。

现代可观测性栈产生的数据比以往任何时候都多，但数据更多不一定意味着答案更好。没有完整的覆盖和有意义的上下文，出问题时工程师仍然只能靠猜。

把 [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview)（一个 ClickHouse 原生的可观测性后端）与 [Odigos](https://odigos.io/)（一个零代码的 OpenTelemetry 埋点平台）组合起来，就能消除这些缺口。两者合力，让「快速、一致、大规模地采集分布式系统里的高质量遥测」成为可能。

{{< figure src="/images/posts/clickhouse/blog-0708-odigos-full-fidelity-tracing/01-flow.svg" caption="全保真链路的四段：Odigos 用 eBPF 在库级别注入探针，遥测控制面按延迟与错误率调整采样，数据经 OTLP 进入 ClickStack（Collector + ClickHouse），最后由 HyperDX 用 SQL 查询。" >}}

## 真正的问题：可观测性缺口 {#the-real-problem-observability-gaps}

有些团队确实在采用 OpenTelemetry 这件事上遇到困难，但即便跨过了这道坎，第二个挑战就出现了：采到正确的遥测。生成数据通常不是问题，难点在于保证遥测准确反映系统内部实际发生的事。

实践中，埋点往往是不完整的。有些服务覆盖得很好，另一些则完全缺席——因为导入 OTel SDK 并在长期维护埋点需要投入。随着系统演进，这些缺口是扩大而不是缩小。

问题在异步架构里更突出。Kafka 这类消息系统和后台处理管道引入了边界，trace context 在这些边界上经常丢失。一次用户操作触发的请求会碎裂成互不相连的 span，发生过什么就难以还原。

即便 trace 存在，它们也常常缺少有效调试所需的保真度。拿不到请求级属性、应用特有的元数据、数据库层面的可见性，工程师就只能解读不完整的信号。与此同时，运维 OpenTelemetry 管道本身也有开销：collector 配置、资源分配、可扩展性风险。

结果是一种很熟悉的体验：遥测存在、仪表盘看起来健康，但真出事时，系统仍然需要靠猜才能搞懂为什么。

## 采到正确的数据 {#capturing-the-right-data}

解决这个问题不是靠加大遥测量，而是靠在正确的时间采到正确的数据，尤其是在那些最难观察的故障部位上。

Odigos 与 ClickStack 从两个互补的方向解决它。

Odigos 专注基于 eBPF（extended Berkeley Packet Filter）的零代码埋点，能够动态挂载到用户态应用与内核级事件上，无需修改应用二进制、也无需注入特定语言的 agent。借助 eBPF 探针，Odigos 可以直接在执行路径上拦截网络调用、系统调用以及运行时库的交互（例如 Kafka、HTTP、gRPC、数据库客户端等），以极小的开销构建分布式 trace，并且不需要事先了解应用的代码库。

在这一埋点层之上，Odigos 引入了一个智能的遥测控制面，持续改变「采什么数据」。它不依赖静态采样率或固定属性集，而是用延迟分布、错误率这类实时信号动态调整 trace 载荷。例如它可以在劣化条件下增加 span 细节、用额外的协议级元数据丰富 trace，或切换采样策略，从而在高价值信号被保留的同时，避免健康运行期间的不必要成本。

ClickStack 则提供了基于 ClickHouse 的可扩展后端，可以摄取这些高保真、自适应的遥测，并让它们立即可供快速、灵活的查询使用。

把埋点与存储、查询操作解耦之后，系统既更好运维，也更容易产出有意义的洞察，确保采到的数据不仅全面，而且在最关键的时刻是相关的。

## 在 VM 上部署 ClickStack {#deploying-clickstack-on-a-vm}

ClickStack 提供了一条直接运行 ClickHouse 驱动可观测性后端的路径。本文的演示使用 all-in-one 发行版，以简化在 AWS VM 上的部署。

启动一台开放了 ClickHouse 与 OTLP 摄取所需端口的 EC2 实例之后，[ClickStack 可以用一条命令安装并启动](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/oss)。片刻之内，ClickHouse 已在运行，摄取端点可用，所需的可观测性 schema 也已就位。发送数据之前不需要手工配置存储、管道或 schema。

服务起来之后，OTLP 端点同时暴露 gRPC 与 HTTP 两种协议，接入 Odigos 这类外部遥测源很方便。

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image2_cd1d0947ef.png)

*all-in-one 发行版部署了一个用于 OTLP 摄取的 OpenTelemetry Collector、一个用于存储的 ClickHouse 实例，以及用于查询与可视化的 HyperDX UI。*

### 不改代码的深度埋点 {#deep-instrumentation-without-code-changes}

为了给个简单例子，我们假设要监控的服务部署在 Kubernetes 里。

[把 Odigos 装进 Kubernetes 集群只是一次 helm install](https://docs.odigos.io/enterprise/setup/installation#helm-chart)。部署之后，Odigos 会加载 eBPF 程序，挂到运行中的工作负载上，在库级别开始埋点。这涵盖 HTTP 与 gRPC 框架、数据库客户端和消息库，因此它无需开发者改动应用就能生成完整的 trace。

把 ClickStack 配置为遥测目的地之后，Odigos 开始通过 OTLP 导出数据。几秒之内，trace、metric 和 log 开始流入 ClickHouse，并在 ClickStack UI 里可见。

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image3_ce6792e35b.png)

这套做法真正有价值的地方在于采到的遥测深度。Odigos 不只产出基础 span，它还会在那些通常失去可见性的部位补上上下文。每一个库级请求、每一个中间件请求、以及加密流量内部，都会生成 span。传统 eBPF 埋点只捕捉 HTTP in / HTTP out，Odigos 走得更深。

这包括异步消息流：它在生产者与消费者之间保持 trace 连续性，让端到端请求路径即便在扇出场景下也保持完整。它甚至能捕获生产者发出、消费者收到的消息体！

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image4_3860dc0a38.png)

*一条 trace，在 span 属性里展示了某个 Kafka 生产者发布到 broker 的消息*

它还捕获应用级上下文，包括堆栈、代码属性和请求头，从而可以把技术事件与业务数据关联起来。数据库交互会自动埋点，无需额外配置就能获得对查询执行与延迟的可见性。

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image5_a009b84d73.png)

*发往 gemini 的某个请求，其 span 属性里的堆栈，包含 token 用量、AI Model 与操作名*

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image6_674b5dd6ad.png)

*Code Attributes、HTTP Responses、HTTP Requests 与 Custom HTTP Headers 都由 Odigos 采集，在上面的 span 属性里可以看到*

对于需要更深控制的团队，Odigos 还支持[自定义埋点](https://docs.odigos.io/enterprise/pipeline/rules/custominstrumentation)，覆盖标准 OpenTelemetry 库触及不到的代码路径。开源自动埋点针对的是知名框架，它捕捉不到自定义业务逻辑、内部辅助类或专有工作流。

Odigos 通过允许用户直接在 UI 上指定要埋点的类和方法来补上这个缺口。开发者不用改源码，只要选中目标方法，配置 Odigos 在这些执行周围自动生成 span。

运行时 Odigos 会挂上这些埋点，无需改代码、无需重新部署，方法被调用时就发出 span。它还能捕获方法参数与返回值，把丰富的领域特定上下文直接暴露在 trace 里。这些 span 与自动生成的 trace 无缝合并，形成嵌入了应用特定逻辑的端到端可见性。

没有 Odigos 的话，要达到这种可见性，就得用 OpenTelemetry API 手工埋点：把 span 逻辑写进代码，再重新部署服务才能生效。

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image7_6aa21004bd.png)

*埋点规则让用户无需改动代码即可对特定的类和方法埋点*

![](https://clickhouse.com/uploads/clickstack_odigos_may2026_image8_0117b86b4c.png)

*trace 展示了自动埋点的方法与函数所带的参数和返回值*

与此同时，Odigos 自己管理 OpenTelemetry 管道，免去手工配置和维护 collector 的工作。这保证了遥测被一致地路由，并减少了 OpenTelemetry 部署通常伴随的运维开销。

> 💡 **译注**：为什么用 eBPF 而不是注入 SDK？关键在于「侵入性」和「覆盖率的可持续性」。SDK 埋点需要改代码、重新发布，还要跟着语言与框架版本升级维护 instrument 包，所以覆盖率天然会随时间腐化——新服务忘了接、老服务版本落后。eBPF 探针挂在 syscall 与用户态函数的执行路径上，与被观测进程解耦，服务上线即被采集。代价是它看到的是「库级行为」而非「业务语义」：你需要用自定义埋点规则去补业务上下文，这也正是 Odigos 在自动埋点之上再提供 rules 的原因。

## 从流量到洞察只要几分钟 {#from-traffic-to-insight-in-minutes}

系统跑起来之后，与应用交互就立刻产生遥测流入 ClickStack。用户操作会穿过多个服务、数据库和消息系统，而这些都被捕获为同一条连通的 trace。

由于 ClickStack 构建在 ClickHouse 之上，它能以高吞吐摄取这些数据，同时让数据可供实时分析。工程师可以用 SQL 查询 trace、探索服务关系、定位性能瓶颈，而不必把数据搬到另一套分析系统里。

## 消除猜测 {#eliminating-the-guesswork}

差别在出事的时候最明显。在传统配置下，缺失的 span、断裂的 trace、缺少上下文迫使工程师拼凑零散信息、依赖直觉。即便遥测齐备，定位根因也常涉及假设和手工关联。

用 Odigos + ClickStack，这些缺口被端到端消除。Odigos 保证 trace 即便跨异步边界也保持完整，并为它们补上理解「发生了什么」所需的上下文；ClickStack 大规模摄取这些高保真数据并让它们立即可查，工程师能在几秒内探索 trace、关联信号、定位问题。

你得到的不再是从多个工具里拼起来的碎片，而是系统单一、一致的视图：每个请求、依赖和数据库交互都被捕获、都可分析。丰富且自动采集的遥测，加上快速的分析型查询，把可观测性从被动响应变成了精确的、数据驱动的工作流。

---

## 立即开始

想知道 ClickHouse 在你的数据上表现如何？几分钟就能开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-536-get-started-today-sign-up&utm_blogctaid=536)

---

## 总结

- **缺口的成因有三层**：埋点覆盖不全、异步边界丢 trace context、span 保真度不足以支撑调试。加数据量解决不了任何一层。
- **Odigos 的价值在「不用改代码」**：eBPF 探针挂到库级别，服务上线即被采集，避免了 SDK 埋点随服务迭代腐化的问题；Kafka 生产者/消费者的链路连续性靠它在边界上续接。
- **遥测控制面替代了静态采样**：按延迟分布与错误率动态调整 trace 载荷，健康时省钱、劣化时加细节——这是把「采样」从配置项变成反馈回路。
- **ClickStack 侧几乎没有前期配置成本**：all-in-one 发行版一条命令拉起，OTLP 的 gRPC/HTTP 端点与可观测性 schema 都已就绪，外部遥测源接上就能出数据。
- **需要注意的边界**：eBPF 自动埋点只覆盖已知框架，自定义业务逻辑要用 instrumentation rules 单独声明；但这已经比「改代码 + 重新部署」轻得多。
- 整条链路的净效果是把排查从「拼碎片 + 靠直觉」变成「一条连通的 trace + SQL」，前提是采集侧真的没有断点。
