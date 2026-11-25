# 拓扑感知路由的麻烦：以省钱之名牺牲可靠性

> 原文标题：The trouble with Topology Aware Routing: Sacrificing reliability in the name of cost savings
> 原文链接：https://www.cncf.io/blog/2024/06/17/the-trouble-with-topology-aware-routing-sacrificing-reliability-in-the-name-of-cost-savings/
> 发布日期：2024-06-17
> 原文作者：William Morgan（Buoyant）

---

## 核心要点

- Kubernetes 的 Topology Aware Routing（TAR）会**无条件**把 endpoint 过滤成同 zone，因此任何一个 zone 内的故障都无法通过其他 zone 的容量来兜底。
- 在 AWS 上跨 AZ 流量按 **$20/TB** 计费（与跨 region 同价），GCP 为 **$10.24/TB**，Azure 目前不收跨 AZ 费用但曾表示要收。
- 一个跨 3 个 zone、流量均匀分布的 EKS 集群，平均 **三分之二**的流量会跨越 zone 边界：1 KB/s 约 **0.4 美元/年**，1 MB/s 约 **401 美元/年**，1 GB/s 约 **41 万美元/年**。
- 官方实验显示：3 zone × 各 3 个 pod 的 orders/warehouse 服务，在 TAR 开启时把一个 zone 的 warehouse pod 全部打掉，该 zone 成功率直接掉到 **0%**，尽管集群里还有 **6 个**健康 pod。
- TAR 只在每个 zone 至少有 **3 个** endpoint 时才稳定生效，官方文档承认不足 3 个时「有约 50% 的概率」被禁用；它与 HPA 等特性也配合不佳。
- 作者给出的第三条路是放弃 L4 连接均衡、转向 L7 请求均衡——按系统健康状态显式决定流量去哪里。

## 导读

这篇文章在追问一个很具体的问题：为了省掉跨可用区流量费而开启 TAR，代价到底是什么？作者的答案是——你把 multi-AZ 集群退化成了三个互不相干的单 AZ 集群，因为 TAR 的设计目标是「永远禁止跨 zone 流量」，而不是「在健康时优先走同 zone」。文章先补一段高可用基础课（故障域分层），再算清跨 AZ 流量的真实账，然后用一个九 pod 的 demo 演示单 zone 故障如何变成该 zone 的 100% 失败，最后指出服务网格再聪明也救不了它——因为 TAR 的规则在 endpoint 层就已经生效。Part II 会给出 L7 请求均衡的方案，本文是问题陈述的那一半。

---

[Topology Aware Routing](https://kubernetes.io/docs/concepts/services-networking/topology-aware-routing/) 是 Kubernetes 的一个特性，它阻止同一可用区内的集群流量跨到另一个可用区。对于部署在多 zone 集群里的高流量应用，这能带来可观的成本节省：云厂商会对跨 zone 边界的流量收费，而在规模上去以后这笔钱并不便宜。

然而，Topology Aware Routing 的设计是**永远**禁止跨 zone 流量，不管系统整体健康和性能如何。这意味着任何局限在单个 zone 内的故障、延迟或其他问题，都永远无法通过把流量发往其他 zone 来补偿——这恰恰抵消了「拥有一个多 zone 集群」的大部分意义！

本文会深入剖析 Topology Aware Routing，并展示它所容易遭遇的那类灾难性故障。

## 高可用入门

先退一步，看看 Topology Aware Routing 当初为什么会存在。

要回答这个问题，得先理解如何构建高可用系统。和安全一样，可靠性是一门纵深防御的功课：系统变得不可用的途径有很多，不存在一颗银弹能一次解决全部。可靠性同样遵循收益递减：每多一个「9」都显著更贵。（[Google SRE 书](https://sre.google/sre-book/table-of-contents/)是了解现代可靠性方法——尤其是风险量化——的极佳起点。）

可靠性的一个关键工具是**故障域**：哪些组件会失败，以及当它们失败时，我们能否把失败的「扩散范围」限制住？

在宏观层面，构建在云上的系统有三档基本的故障域可用。云厂商本身是第一档。几乎每家厂商还提供两级更细的局部性划分：**region**，通常对应他们运行数据中心的一个地理区域（例如「美国东部」「俄勒冈」或「墨尔本」）；以及**可用区（AZ）**，它可能是该 region 内的某个数据中心、某栋楼、某个机架，或者别的什么。

（原文此处配有一张 Google Cloud region 分布地图：Google Cloud 当前提供的不同 region，其中大多数为客户提供 3 个可用区。来源：<https://cloud.google.com/about/locations>）

厂商、region 和 zone——至少在理论上——都是相互独立的故障域。一家厂商挂了，其他厂商应当不受影响。一个 region 挂了，其他 region 应当不受影响。最后，一个 zone 挂了，其他 zone 应当继续工作。

当然，独立的确切程度永远不完美！关键互联网骨干网中的故障可能同时影响多家厂商的多个 region。某个数据中心内的网络故障可能同时影响多个 AZ。但至少在一阶近似下，zone、region 和厂商可以被当作相互独立的故障域。

在这三档里，zone 有点特殊。它们提供的独立性保证比 region 弱，但引入的延迟也更小：zone 之间的通信按设计应当很快。

正因如此，zone 在 Kubernetes 里得到特殊待遇：跨厂商或跨 region 的集群[并不真正被支持](https://www.reddit.com/r/kubernetes/comments/14pe96m/comment/jqj171o/)，但 Kubernetes [明确支持多 zone 集群](https://kubernetes.io/docs/setup/best-practices/multiple-zones/)。举例来说，一个 Kubernetes 集群可以让节点分布在三个 zone，如果其中一个甚至两个 zone 故障，集群整体应当继续工作。由于这些可靠性优势，多 zone 集群[被 AWS 等厂商明确推荐](https://aws.amazon.com/blogs/containers/operating-resilient-workloads-on-amazon-eks/)为最佳实践。

多 zone 集群的问题在于：当云账单寄到，你会发现云厂商对跨 zone 流量收费！如果你的系统流量相对较低，这可能不是问题；如果你的系统流量很高，这张账单会是个大惊喜。

## Kubernetes 里的跨 AZ 流量有多贵？

答案取决于你的云厂商。例如在 AWS，跨 AZ 流量实际上按与跨 region 流量相同的费率计费：[每 TB 20 美元](https://www.duckbillgroup.com/blog/understanding-data-transfer-in-aws/)。Google 收一半，每 TB 10.24 美元。Azure（它把「zone」定义成了与可用区不同的东西，令人困惑）目前对跨 AZ 流量完全不收费——尽管过去曾声称要收。

这笔成本对你是否显著，不仅取决于云厂商，还取决于跨 zone 发送了多少流量。举例来说，如果你在 AWS 有一个跨 3 个 zone 的 EKS 集群，假设流量均匀分布，那么平均有三分之二的流量会跨越 zone 边界。这意味着你需要按集群总流量支付：

- 平均 1 KB/s：**每年 40 美分**
- 平均 1 MB/s：**每年 401 美元**
- 平均 1 GB/s：**每年 410,000 美元**

如果你在 GCP，这些数字可以减半。如果你在 Azure，可以完全忽略它们……直到 Azure 决定开始收这笔钱。

注意，这既适用于跨越 AZ 边界的集群内流量，也适用于集群外流量——包括跨集群流量。换句话说，如果你有两个位于同一 region、且都是 multi-AZ 的 Kubernetes 集群，它们互相通信时，那些流量同样会跨越 zone 边界。

## 为什么不干脆一刀切一半？

Topology Aware Routing（TAR）登场救场。TAR 原名 Topology Aware Hints，是 Kubernetes 为精确应对这笔跨 AZ 成本而设计的特性。TAR 通过在网络层直接阻止的方式，消除 Kubernetes 集群内的跨 zone 流量：当 TAR 生效时，kube-proxy 会把目标服务的 endpoint 过滤成与客户端处于同一 zone 的那些。

下图展示了**未**启用 TAR 时 Kubernetes 的常规负载均衡。服务 A 调用服务 B，服务 B 在所有 zone 的 pod 对服务 A 都可用，Kubernetes 可以在它们之间做连接负载均衡——包括用红色标出的跨 zone 连接（原文此处配有一张示意图：multi-AZ 集群中两个服务之间的常规流量分布）。

当 TAR 启用后，我们看到的则是另一幅图景。服务 A 的 pod 只会被均衡到同一 zone 内服务 B 的 pod，永远不会看到位于其他 zone 的 B pod，所有流量都留在自己的 zone 内（原文此处配有另一张示意图：启用 Topology Aware Routing 的多 AZ Kubernetes 集群中的流量分布，注意跨 zone 流量消失了）。

下图对比了这两种状态：

{{< figure src="/images/posts/cncf/849-the-trouble-with-topology-aware-routing-sacrificing-reliability-in-the-name-of-cost-savings/01-tar-tradeoff.svg"
    caption="TAR 的取舍：关闭时跨 zone 链路既是账单来源，也是故障转移通道；开启后账单归零，但 multi-AZ 退化成三个单 AZ 系统。" >}}

而且即使你用的是带 TAR 的服务网格，情况依旧。以 Linkerd 为例，它用高度精细的动态 L7 请求均衡器替代了 Kubernetes 朴素的 TCP 连接均衡——它能基于单个 pod 的延迟来分发单个 HTTP 与 gRPC 请求，透明地把 HTTP/1.1 升级为 HTTP/2 连接，施加重试、超时和熔断，等等。即便如此，当 TAR 启用时，Linkerd 仍然遵守它的规则：只会与和客户端同 zone 的 endpoint 建立连接。

那么：问题解决了，对吧？不管有没有服务网格，跨 zone 流量都被阻止，不必要的成本被消除，一切安好。真的吗？

## 出问题时会发生什么？

一切健康时 TAR 很棒。但如果某个 zone 出了问题——pod 失败、变慢，或者流量分布不均——这个 zone 就只能自求多福了。TAR 让故障 zone 里的 pod **永远**无法触达其他 zone 的 pod 来补偿。

下面这张 Grafana 面板来自我们为演示这个特别灾难性的例子而搭的一个简单三 AZ 集群。在这个简单应用里，一个 9 pod 的 **orders** 服务向一个 9 pod 的 **warehouse** 服务发送流量。每个服务都均匀分布在三个 zone，也就是每个 zone 三个 pod。TAR 启用，起初一切正常：流量留在同一个 zone 内，系统健康。

但如果我们只在一个 zone 里停掉 **warehouse** 的 pod（大约 11:32 的位置），灾难就出现了：该 zone 的成功率掉到 **0%**，因为它的 **orders** pod 无法触达任何其他 pod——**尽管集群其他地方还有健康的 pod！**（原文此处配有一张 Grafana 面板截图：某 zone 的 warehouse pod 被停掉后，该 zone 成功率跌到 0% 的曲线。）

{{< figure src="/images/posts/cncf/849-the-trouble-with-topology-aware-routing-sacrificing-reliability-in-the-name-of-cost-savings/02-failure.svg"
    caption="故障放大机制：zone-b 的 warehouse 全部失效后，该 zone 的 orders 只剩可见的同 zone endpoint，即便集群另外两个 zone 里还有 6 个健康 pod，成功率也直接归零。" >}}

如果 Topology Aware Routing 未生效，那些 pod 本可以在集群里其余 pod 之间均衡请求。换句话说，通过给系统加上 Topology Aware Routing，我们引入了一种全新的失败方式！

（如果你想自己试一遍，我们有一个仓库放着[全部相关代码](https://github.com/BuoyantIO/hazl-orders-playground)。我们用自家的 [bb](https://github.com/BuoyantIO/bb) 应用来生成客户端与服务端，用非常好用的 [oha 压测工具](https://github.com/hatoo/oha)生成负载。）

Topology Aware Routing 还有别的问题。还记得我说我们那个「简单」demo 有 9 个 pod 吗？这是因为在任何一个 zone 里少于 3 个 pod 时，TAR 不会稳定地启用自己。（文档的确切说法有点吓人：「如果每个 zone 的 endpoint 少于 3 个，就有很高（约 50%）的概率」TAR 会被禁用。所以它可能自我启用，也可能不会。）

文档还列了一长串 TAR 不生效的条件，也就是说，它会在一个本来运转正常的系统里把自己禁用掉。最后，TAR 与水平 pod 自动伸缩（HPA）等特性的配合也很差。

## 放弃一切希望……？

上面演示的是 TAR 导致灾难性故障的一个极端例子：我们一次性把某个服务在某个 zone 的 pod 全部杀掉。这种彻底失败在现实中希望是罕见的——尽管并非不可能，尤其在有状态服务（例如数据库）的世界里。而且公平地说，即使是这个场景，TAR **本来也**有活路：如果我们删除 pod（或者它们健康检查失败、Kubernetes 把它们从可用 endpoint 集合里移除），那么一旦某个 zone 的 pod 数低于 3 个，TAR 实际上会把自己禁用，跨 zone 流量就会被允许。

但 TAR「永远不允许跨 zone 流量」这一点，在别的失败类型下同样会显现。单个 zone 内延迟的上升，或者单个 zone 内流量水平的上升，都可能以类似方式触发失败。在「故障模式是各种小而微妙的钉子」的世界里，用「彻底切断所有跨 zone 流量」这把大锤，显然是过头的。

> 💡 **译注**：TAR 的判断单位是 **endpoint 数量**，而不是 endpoint 的**健康度**。pod 被删除或被 readiness probe 摘掉时，endpoint 集合变小，TAR 的「至少 3 个」阈值被突破，它才会自动退场、放行跨 zone 流量；但如果 pod 还在、endpoint 仍然存在，只是变慢、过载或返回错误，endpoint 数量没有任何变化——TAR 完全感知不到这种「软故障」，于是一个 zone 的延迟尖峰不会被任何外溢流量稀释。这也解释了为什么作者强调这不是单一场景的问题，而是设计前提带来的系统性盲区。

好消息是，希望并没有完全失去。本文其实只探讨了两个选项：

1. **不用 Topology Aware Routing**：你得到一个高度可靠的多 AZ 集群，但必须为跨 zone 流量付费。
2. **使用 Topology Aware Routing**：你不用为跨 zone 流量付费，但无法依靠其他 pod（尽管它们在同一个集群里）从所有 zone 内故障中恢复。

还有第三个选项，我会在本文第二部分描述一种两全其美的做法——既低成本**又**高可用。但要做到这一点，我们必须离开简单的 L4 连接均衡世界，进入——你猜对了——L7 请求均衡的世界，在那里我们可以基于系统的健康状况显式地决定把流量路由到哪里。

第二部分将于下周发布，敬请期待！

---

## 总结

- **问题不在 TAR 有 bug，而在它的语义**：TAR 是一个「无条件禁止」的开关，而不是「健康时优先本 zone、异常时允许外溢」的策略，因此它天然无法利用其他 zone 的冗余容量。
- **成本账要算清再决定**：$20/TB（AWS）乘以「三分之二流量跨 zone」的系数，1 GB/s 的集群一年就是四十万美元量级；但如果你的业务 SLA 不允许单 zone 全损，这笔钱本质上是可用性保费。
- **最危险的失败模式是「软故障」**：pod 还在、endpoint 还在，只是变慢或过载时，TAR 不会自动退场（它只在 endpoint 数低于 3 时失效），于是单 zone 的延迟问题没有任何外部补偿。
- **服务网格救不了这个**：Linkerd 这类 L7 均衡器能力再强，在 TAR 生效时也必须服从 endpoint 过滤规则——因为过滤发生在数据面看到 endpoint 之前。
- **出路在 L7**：把「按连接」的均衡升级为「按请求 + 按健康状态」的路由，才能在保留同 zone 优先（省钱）的同时，在异常时把请求送到别的 zone（保命）。
- 一句话：用 TAR 省下的每一分钱，都是用「这个 zone 只能靠自己」换来的。
