# 从网络策略到安全策略

> 原文标题：From Network Policies to Security Policies
> 原文链接：https://kubernetes.io/blog/2016/12/from-network-policies-to-security-policies/
> 发布日期：2016-12-08
> 原文作者：Bernard Van De Walle（Aporeto）

---

## 核心要点

- Kubernetes 提供了 NetworkPolicy 这套用于隔离应用、缩小攻击面的 API，但只定义模型，不做默认实现，具体执行交给第三方。
- 核心论点：安全与可达性是**两个不同的问题**，用端点（例如 Pod 标签）表达的安全策略，不必非得用 IP 地址、子网、ACL 这些网络原语来实现。
- 用外部控制面分发 ACL 会带来平方级状态问题：每新增一个 Pod，都要在所有与之有策略关系的 Pod 上更新 ACL，大规模下容易出现收敛、安全和最终一致性上的麻烦。
- Aporeto 开源的 Trireme 把网络策略翻译成**授权策略**：用标签集合签出的身份（JWT）替代 IP 识别 Pod，在 TCP 握手阶段完成认证与授权，不符合策略的连接直接建不起来。
- Trireme 直接与 Kubernetes master 通信，本地缓存策略，组件之间不需要共享状态同步；可以用 DaemonSet 部署，由 Kubernetes 接管其 Pod 生命周期。
- 收益是策略执行与网络实现解耦：无论用哪种网络方案，鉴权都只看连接上的标签身份，跨联邦集群统一安全策略也因此变得可行。

## 导读

这篇文章要回答的问题是：Kubernetes 的 NetworkPolicy 到底该由什么来执行。作者先承认 NetworkPolicy 的模型很好——用标签和选择器表达隔离，但指出多数实现会把它翻译成 IP、子网和 ACL，于是每来一个新 Pod，全网相关的 ACL 都要更新一遍，状态量随规模平方增长。Aporeto 提出的替代方案是把「网络是否可达」和「这次通信是否被授权」拆开：身份不再用 IP 表示，而是用 Pod 关联标签的集合签出一个 JWT，在 SYN/SynAck 阶段交换校验，通过之后流量才进入内核。文章交代了这套机制的工作细节、如何与 Kubernetes master 对接、如何用 DaemonSet 部署，也点明了它带来的灵活性——安全策略不再绑定网络实现。读完你能判断这种「授权优先」的思路适合什么场景，以及在 2016 年的 Kubernetes 上它需要你接受哪些前提。

---

**Kubernetes NetworkPolicy**

Kubernetes 支持一套[用于网络策略的新 API](https://kubernetes.io/docs/user-guide/networkpolicies/)，它提供了一个精巧的模型来隔离应用、缩小其攻击面。这个特性出自 [SIG-Network 小组](https://github.com/kubernetes/community/wiki/SIG-Network)，借助 Kubernetes 内置的标签（label）与选择器（selector）构造，定义网络策略变得非常容易且优雅。

Kubernetes 把这类网络策略的实现留给了第三方，并未提供默认实现。

我们想引入一种思考「安全」与「网络策略」的新方式。我们想说明：安全与可达性是两个不同的问题，而用端点（例如 Pod 标签）定义的安全策略，并不一定需要用网络原语来实现。

[Aporeto](https://www.aporeto.com/) 的大多数人来自网络/SDN 背景，我们知道如何用传统网络与防火墙手段实现这些策略：把 Pod 的身份与策略定义翻译成网络约束，例如 IP 地址、子网等等。

然而，我们也从过往经验中知道，使用外部控制面会引入一整套新的挑战：这种 ACL 的分发要求 Kubernetes 各 worker 之间保持非常紧密的同步；而每当实例化一个新 Pod，就需要在所有与新 Pod 存在策略关系的其他 Pod 上更新 ACL。极紧密的同步本质上是一个平方级的状态问题，虽然共享状态机制在较小规模下可以工作，但在大规模集群中往往会遇到收敛性、安全性和最终一致性方面的问题。

**从网络策略到安全策略**

在 Aporeto，我们对网络策略的执行采取了不同的方式：实际上把网络与策略解耦。我们把方案开源为 [Trireme](https://github.com/aporeto-inc/trireme)，它把网络策略翻译成授权策略，并为 Pod 之间的任何通信实现透明的认证与授权功能。它不用 IP 地址来识别 Pod，而是为每个 Pod 定义一个密码学签名的身份——即该 Pod 所关联标签的集合。它不用 ACL 或包过滤器来执行策略，而是使用一个授权函数：一个容器只能接收来自身份符合策略要求的容器的流量。

Trireme 中的认证与授权功能叠加在 TCP 协商序列之上。身份（即标签集合）被封装为一个 JSON Web Token（JWT），由本地密钥签名，并在 Syn/SynAck 协商过程中交换。接收端 worker 会校验这些 JWT 是否由可信机构签名（认证步骤），并对照本地缓存的策略副本校验该连接是否可以被接受。连接一旦被接受，其余流量就走 Linux 内核以及内核能提供的所有保护（包括需要时的 conntrack 能力）。当前实现使用一个简单的用户态进程来捕获初始协商包，并把授权信息作为 payload 附加进去。JWT 中包含 nonce，在 Ack 包中被校验，因此可以防御中间人攻击或重放攻击。

下图示意一次被策略允许的连接是怎么建立的——注意鉴权发生在握手阶段，而不是数据面上逐个包过滤：

![Trireme 把「能不能连」的判断前移到 TCP 建立阶段：身份由标签派生并签成 JWT，接收端用签名和本地策略缓存做判定，通过后流量直接交给内核转发。](/images/posts/kubernetes/130-from-network-policies-to-security-policies/01-flow.svg)

Trireme 实现直接与 Kubernetes master 通信，不需要外部控制器，它接收策略更新与 Pod 实例化的通知，从而维护一份本地策略缓存并按要求更新授权规则。Trireme 各组件之间不需要任何需要同步的共享状态。Trireme 既可以作为独立进程部署在每个 worker 上，也可以用 [DaemonSet](https://kubernetes.io/docs/admin/daemons/) 部署。在后一种情况下，Kubernetes 接管 Trireme Pod 的生命周期。

Trireme 的简洁性来自「安全策略」与「网络传输」的分离。策略执行直接关联到连接上呈现的标签，而与 Pod 通信所用的网络方案无关。这种身份链接让运维人员拥有极大的灵活性：可以用任何自己喜欢的网络方案，而不必把安全策略的执行绑定到网络实现的细节上。同时，在联邦集群之间实施安全策略也变得简单可行。

> 💡 **译注**：这里的根本分歧在于「身份从哪里来」。传统做法把标签翻译成 IP 集合，于是身份随 Pod 重建而失效，每次变更都要重新分发 ACL；Trireme 反过来，让标签本身成为可验证的身份，IP 只是承载它的管道。代价也很明确：要能拦截并改写 TCP 握手，就需要在节点上有一个特权进程（这正是它要 DaemonSet 部署的原因），并且中间人解密、非 TCP 协议这些场景都需要额外处理。

**Kubernetes 与 Trireme 部署**

Kubernetes 在扩展性以及为容器与微服务部署提供可扩展安全支持方面是独特的。Trireme 提供了一种简单、安全且可扩展的机制来执行这些策略。

你可以用一个现成的 DaemonSet 在 Kubernetes 之上部署并试用 Trireme。你需要根据自己的集群架构修改部分 YAML 参数。所有步骤在[部署 GitHub 目录](https://github.com/aporeto-inc/trireme-kubernetes/tree/master/deployment)中有详细描述。同一目录还包含一个三层（3-tier）策略示例，可用于测试流量模式。

要了解更多、下载代码并参与项目，请访问：

- [GitHub](https://github.com/aporeto-inc/trireme-kubernetes) 上的 Trireme
- [GitHub](https://github.com/aporeto-inc/trireme-kubernetes) 上 Aporeto 的 Trireme for Kubernetes

---

## 总结

- 这篇的价值在于把问题重新定义了一次：NetworkPolicy 描述的是「谁可以和谁通信」，但把它实现成 IP/ACL 是最自然、也最容易在大规模下失效的路径。
- 「身份 = 标签集合」是整套方案的地基：一旦身份可以被密码学验证，策略执行就不再依赖 IP 分配和 ACL 分发，也就绕开了平方级同步。
- 授权发生在握手阶段，是这套设计最关键的取舍：它换来了透明性与性能（放行后走内核），代价是必须能介入 TCP 握手，部署形态因此受限。
- 与 master 直连加本地缓存，是它不需要共享状态的原因；这也意味着策略生效依赖各节点与 master 的连通性，网络分区时的行为需要单独评估。
- 原文没有给出性能数据或生产案例，判断是否适用时应把「标签即身份」带来的运维前提（特权进程、标签治理、证书与密钥轮转）计入成本。
