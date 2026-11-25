# 在 Kubernetes 上无痛实现 gRPC 负载均衡

> 原文标题：gRPC Load Balancing on Kubernetes without Tears
> 原文链接：https://kubernetes.io/blog/2018/11/07/grpc-load-balancing-on-kubernetes-without-tears/
> 发布日期：2018-11-07
> 原文作者：William Morgan（Buoyant）

---

## 核心要点

- Kubernetes 默认的负载均衡是**连接级（L3/L4）**的：kube-proxy 在 TCP 连接建立时就把这条连接钉到一个后端 Pod，之后不再干预。
- gRPC 跑在 HTTP/2 上，一条长连接上多路复用所有请求，因此连接一旦建立，后续几百上千个 RPC 全部落到同一个 Pod——CPU 曲线显示只有一个 Pod 在干活。
- HTTP/1.1 之所以没这个问题，是因为它不能多路复用，必须开多条连接并发，加上长连接会过期重连，请求天然在连接间轮转。
- 解法是从「连接均衡」转向「请求均衡」，也就是把决策点从 L3/L4 抬到 L5/L7，这需要真正理解 HTTP/2 协议内容。
- 本文给出的答案是 Linkerd：它以 sidecar 形式给每个 Pod 注入一个 Rust 代理，代理 watch Kubernetes API 并做 L7 转发，实测只引入 **<1ms p99 延迟、<10MB RSS**。
- 三种可选路径里，客户端自建连接池最灵活但要自己 watch API，headless service 受限于特定 gRPC 客户端，轻量代理是三者的折中。

## 导读

这是一篇把「为什么我的 gRPC 服务只有一台 Pod 在扛流量」讲透的经典文章。作者从 HTTP/2 的连接复用特性出发，解释了连接级负载均衡在 gRPC 场景下为什么结构性失效，再对比 HTTP/1.1 为什么看起来「没事」，最后落到 L5/L7 逐请求均衡的实现路径上。三种方案（客户端负载均衡池、headless service 的 DNS、sidecar 代理）的取舍，以及 Linkerd 作为第三种方案的具体收益，都讲得很清楚。读完之后，你不仅能判断自己的 gRPC 服务是否中招，也能明白为什么后来的 service mesh 都把 L7 均衡当作核心能力。

---

很多刚接触 gRPC 的用户会惊讶地发现，Kubernetes 默认的负载均衡用在 gRPC 上往往并不生效。举个具体的例子：把[一个简单的 gRPC Node.js 微服务应用](https://github.com/sourishkrout/nodevoto)部署到 Kubernetes 上，就会遇到一个很典型的现象。

图里的 `voting` 服务有多个 Pod，但从 Kubernetes 的 CPU 曲线可以清楚看出，只有一个 Pod 在真正干活——因为只有一个 Pod 接收到了流量。为什么？

本文会解释这件事的成因，以及如何用 [Linkerd](https://linkerd.io)——一个 [CNCF](https://cncf.io) 服务网格，同时也可以当作服务 sidecar——给任意 Kubernetes 应用加上 gRPC 负载均衡，把这个问题轻松解决掉。

## 为什么 gRPC 需要特殊的负载均衡？

先搞清楚：为什么 gRPC 需要专门做点什么？

gRPC 正在成为应用开发者越来越常见的选择。与 JSON-over-HTTP 这类替代协议相比，gRPC 能带来一些相当明显的收益：**（反）序列化开销大幅降低、自动类型检查、正式化的 API，以及更少的 TCP 管理开销。**

但 gRPC 同时打破了标准的连接级负载均衡，包括 Kubernetes 提供的那一套。原因在于 gRPC 构建在 HTTP/2 之上，而 HTTP/2 的设计目标是**用一条长期存活的 TCP 连接承载一切**，所有请求都在这条连接上*多路复用*（multiplexed）——也就是说，同一时刻可以有多条请求同时活跃在同一条连接上。

通常情况下这非常好，它减少了连接管理的开销。但它同时意味着（你大概已经猜到了）连接级均衡没什么用武之地：连接一旦建立，就没有可再均衡的余地了，所有请求都会被钉死到同一个目标 Pod 上。

> 💡 **译注**：这里的关键在于「决策发生的时间点」。kube-proxy 在 iptables/IPVS 里做的事，本质是在 TCP 握手时按概率或轮询从 Endpoints 中选一个 IP 写进 DNAT 规则，之后就完全撒手不管了。对每个请求都新建连接的 HTTP/1.1 来说，这相当于每次请求都重新掷一次骰子，统计上就是均匀的；但对一条能活几十分钟、承载上万个 RPC 的 HTTP/2 连接，骰子只掷了一次。Kubernetes 的 Service 抽象本身没有协议语义，它无法理解「这条连接上还有没有更多请求」，所以这不是实现 bug，而是抽象层次的固有边界。

下图对比两种均衡粒度在这个场景下的差别：

{{< figure src="/images/posts/kubernetes/251-grpc-load-balancing-on-kubernetes-without-tears/01-connection-vs-request.svg"
    caption="连接级均衡在 TCP 握手时就把流量钉死到单个 Pod；请求级均衡必须解析 HTTP/2 帧头，逐请求重新选目标，因此决策点要抬到 L5/L7。" >}}

## 为什么 HTTP/1.1 不受影响？

HTTP/1.1 同样有长连接的概念，却没有出现这个问题，原因是 HTTP/1.1 有几个特性会自然地导致 TCP 连接轮转。正因为如此，连接级均衡对它来说「够用了」，对绝大多数 HTTP/1.1 应用我们不需要做任何额外的事。

要理解其中的道理，得再仔细看看 HTTP/1.1。与 HTTP/2 不同，**HTTP/1.1 不能多路复用请求**：一条 TCP 连接上同一时刻只能有一个活跃的 HTTP 请求。客户端发出请求（比如 `GET /foo`），然后一直等到服务端响应；在这个请求-响应周期里，这条连接上发不出任何别的请求。

而我们通常希望大量请求并行发生。所以为了让 HTTP/1.1 有并发，我们必须建立**多条** HTTP/1.1 连接，把请求分散到这些连接上。此外，长连接的 HTTP/1.1 通常在一段时间后会过期，由客户端（或服务端）拆掉。这两点叠加起来，就意味着 HTTP/1.1 的请求会在多条 TCP 连接之间轮转，于是连接级均衡自然就有效。

## 那要怎么做 gRPC 负载均衡？

回到 gRPC。既然无法在连接层面做均衡，要实现 gRPC 负载均衡，我们就必须把「连接均衡」换成**请求均衡**。换句话说，我们要向每个目标各开一条 HTTP/2 连接，再把*请求*均衡到这些连接上。

用网络术语讲，这意味着决策要发生在 L5/L7 而不是 L3/L4——我们必须理解 TCP 连接上跑的是什么协议。

具体怎么做？有几个可选方案。

**第一，应用自己维护目标池。** 应用代码可以手动维护一个用于负载均衡的目标池，再让 gRPC 客户端[使用这个池](https://godoc.org/google.golang.org/grpc/balancer)。这种做法控制力最强，但在 Kubernetes 这样的环境里会非常复杂：Pod 会被重新调度，目标池一直在变，应用得自己去 watch Kubernetes API，保持 Pod 列表最新。

**第二，用 headless service 加 DNS。** 在 Kubernetes 里，我们可以把应用部署成 [headless service](/docs/concepts/services-networking/service/#headless-services)。这种情况下，Kubernetes 会在该服务的 DNS 记录里[创建多条 A 记录](/docs/concepts/services-networking/service/#headless-services)。如果 gRPC 客户端足够先进，它能自动根据这些 DNS 记录维护负载均衡池。但这个方案把我们限制在特定的 gRPC 客户端上，而且很难做到整个集群只用 headless service。

**第三，用轻量代理。** 这是第三条路，下文重点讲。

## 用 Linkerd 在 Kubernetes 上做 gRPC 负载均衡

[Linkerd](https://linkerd.io) 是一个由 [CNCF](https://cncf.io) 托管的、面向 Kubernetes 的*服务网格*。与本文最相关的一点是：Linkerd 也可以作为*服务 sidecar* 使用，也就是只作用于单个服务——甚至不需要集群级权限。

这意味着，当我们把 Linkerd 加到某个服务上时，它会为每个 Pod 附加一个极小、极快的代理，这些代理会 watch Kubernetes API 并自动完成 gRPC 负载均衡。我们的部署形态就变成了下图这样。

{{< figure src="/images/posts/kubernetes/251-grpc-load-balancing-on-kubernetes-without-tears/02-linkerd-sidecar.svg"
    caption="每个 Pod 里多一个 linkerd-proxy：出站请求交给本机代理，代理按实时延迟挑选目标，再用独立的 HTTP/2 连接把请求发过去，接收端的代理转发给本机应用。" >}}

用 Linkerd 有几个好处。

**第一，它对语言和客户端没有要求。** 用任何语言写的服务、任何 gRPC 客户端、任何部署模型（headless 与否）都能用。因为 Linkerd 的代理是完全透明的：它们自动识别 HTTP/2 与 HTTP/1.x 并做 L7 负载均衡，其他流量则按纯 TCP 透传。也就是说，一切都会*自然工作*。

**第二，Linkerd 的均衡算法相当精细。** 它不只是 watch Kubernetes API、在 Pod 被重新调度时自动更新目标池，还会用响应延迟的*指数加权移动平均*（EWMA）自动把请求发给最快的那些 Pod。一旦某个 Pod 变慢——哪怕只是短暂变慢——Linkerd 就会把流量从它身上挪走。这能降低端到端的尾延迟。

**第三，Linkerd 基于 Rust 的代理又快又小。** 它只引入 **<1ms 的 p99 延迟**，每个 Pod 的 RSS 需求 **<10MB**，对系统性能的影响可以忽略不计。

## 60 秒上手 gRPC 负载均衡

Linkerd 非常容易试用。按 [Linkerd 入门指引](https://linkerd.io/2/getting-started/)操作即可——在笔记本上装好 CLI，在集群里装好控制平面，然后给你的服务「织入网格」（把代理注入每个 Pod）。很快你就能把 Linkerd 跑在服务上，并且应该立刻看到正常的 gRPC 均衡。

再回来看一眼我们的示例 `voting` 服务，这回是在装好 Linkerd 之后：所有 Pod 的 CPU 曲线全都活跃起来了，说明现在所有 Pod 都在接收流量——而这一行代码都没改。瞧，gRPC 负载均衡就这么「像变魔术一样」实现了。

Linkerd 还内置了流量层面的仪表盘，我们再也不必从 CPU 图表里去猜发生了什么。它给出的图会展示每个 Pod 的成功率、请求量和延迟分位数。

可以看到每个 Pod 大约分到 **5 RPS**。同时也能看到，负载均衡的问题虽然解决了，但这个服务的成功率还有得修。（这个演示应用是故意留了一个故障的——作为给读者的练习，看看你能不能用 Linkerd 的仪表盘把它找出来！）

## 小结

如果你想用最简单的方式给你的 Kubernetes 服务加上 gRPC 负载均衡——不管服务用什么语言写、用的哪个 gRPC 客户端、怎么部署的——都可以用 Linkerd，几条命令就能加上。

Linkerd 的能力远不止于此，还包括安全、可靠性，以及调试与诊断，但那些是后续文章的话题了。

想了解更多？欢迎加入我们快速壮大的社区！Linkerd 是 [CNCF](https://cncf.io) 项目，[代码托管在 GitHub](https://github.com/linkerd/linkerd2) 上，在 [Slack](https://slack.linkerd.io)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://lists.cncf.io/g/cncf-linkerd-users)上都有活跃的社区。来一起玩！

---

## 总结

- **根因是抽象层次不匹配，不是配置错误。** Kubernetes Service 工作在 L3/L4，只认得「连接」这个单位；gRPC 的流量单位是「一条长连接上的 N 个 RPC」。两者粒度对不上，任何 kube-proxy 参数都调不出正确的行为。
- **判断标准很简单：看 Pod 的 CPU 曲线。** 如果多个副本里只有一个在跑满、其余贴着地板，且客户端是 gRPC/HTTP/2，基本可以确定是连接级均衡失效，而不是副本数不够或调度出错。
- **HTTP/1.1 的「幸运」来自协议限制而非设计。** 不能多路复用迫使客户端开多条连接，长连接过期又不断制造重连机会，两次随机叠加让连接级均衡在统计上看起来够用——这是巧合式的正确。
- **三种方案按「谁来做 L7 决策」排序。** 客户端自己做最灵活但耦合 Kubernetes API；DNS + headless 依赖客户端能力；sidecar 代理把决策外移到基础设施层，因此对语言、客户端、部署模型都不挑。
- **代价必须量化。** Linkerd 的代理引入 <1ms p99 延迟与 <10MB RSS，这是 sidecar 方案能否被接受的门槛；换成吞吐更重的场景，就该重新评估每 Pod 一个代理的开销。
- **顺带一提：负载均衡解决之后，成功率问题会立刻暴露出来。** 原来只有一台 Pod 在跑时，坏掉的那一台可能根本没被命中；均衡生效后所有副本都在接流量，应用自身的缺陷才真正可见。
