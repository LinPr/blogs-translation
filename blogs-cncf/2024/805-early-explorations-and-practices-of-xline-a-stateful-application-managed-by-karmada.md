# Xline 早期探索与实践：用 Karmada 管理有状态应用

> 原文标题：Early explorations and practices of Xline, a stateful application managed by Karmada
> 原文链接：https://www.cncf.io/blog/2024/05/02/early-explorations-and-practices-of-xline-a-stateful-application-managed-by-karmada/
> 发布日期：2024-05-02
> 原文作者：DatenLord

---

## 核心要点

- Karmada 目前缺少对有状态应用的支持，实践中主要用于无状态应用；Xline 与 Karmada 社区为此成立工作组，共同推进 Karmada 的有状态应用管理能力。
- 跨集群管理有状态应用有四个硬问题：全局统一的启停顺序、全局唯一的实例标识、跨集群网络身份、以及更细粒度的更新策略（如 Partition Update）。
- 在 Karmada 新 workload API 尚未定稿前，Xline 采用**两级 Operator** 方案：Karmada 侧的 Karmada Xline Operator 负责解释并拆分顶层资源，成员集群侧的 Xline Operator 负责 Reconcile 出真实 Pod。
- 为绕开「成员集群之间没有全局启动顺序」的问题，Xline 选择**静态部署**：用户在 Karmada 上一次性声明整个跨集群拓扑，部署阶段不触发 membership change。
- 扩容的代价是明确的：横向扩容一次只能扩一个集群，纵向扩容一次只能扩指定的一个成员集群——因为每一次 `member add` 都必须串行地达成共识。
- 滚动更新目前只有默认策略，缺少 Partition Update 之类的灰度控制，也没有解决 leader 在滚动更新中反复下台的问题。

## 导读

这是一篇来自 DatenLord 的实践记录，讲的是「把一个基于共识协议的有状态应用（Xline）搬到多集群控制面（Karmada）上」时踩到的真实约束。文章先交代多集群趋势与 Karmada 的能力缺口，再回到 Kubernetes 用 StatefulSet 管有状态应用的那套机制，逐条列出跨集群之后失效的地方——最要命的是共识协议的成员变更需要全局有序，而 Karmada 各成员集群之间恰恰没有这种同步。在此前提下，作者给出了两级 Operator + 静态部署的过渡方案，并诚实标注了扩容与滚动更新上的限制。如果你正在评估多集群管理有状态服务，这篇能帮你提前看清哪些坑是 API 层面的、哪些是共识协议层面的。

---

**背景与动机**

越来越多的 IT 厂商正在拥抱跨云多集群，因为云原生技术与云市场都在持续成熟。下面是 Flexera 2023 年中关于云原生市场对多云、多集群管理接受度的调研。（info.flexera.com）

从 Flexera 的报告中可以看到，云原生市场整体上已有超过 87% 的组织在同时使用多家云厂商的服务，只有 13% 使用单一公有云或单一私有云。在采用多云部署的组织中，15% 选择多公有云或多私有云部署，72% 采用混合云部署。这些统计数字反映了云原生技术与云市场的成熟度，未来将是可编程的多云托管服务时代。

除了外部趋势，单集群部署的局限本身也构成了用户拥抱多云多集群管理的内在动机。单集群部署的局限包括但不限于：

- 单点故障：集群级故障难以容忍，而小型集群联邦的容错表现优于单个大型 K8s 集群。
- 单集群的边界约束：例如一个 Node 默认只有 110 个 Pod，一个集群最多容纳 5000 个 Node。
- 业务层面的发展需要：例如 Xline 本身就是一个跨集群的集群。
- ……

Karmada 作为开源的多集群管理工具，已经被 Shopee、DaoCloud 等公司用于生产环境。但由于 Karmada 目前缺少对有状态应用管理的支持，它在实践中仍主要用于无状态应用管理。

为了更好地应对未来多云多集群管理的趋势、也为了更好地在多云多集群场景下管理有状态应用，Xline 与 Karmada 社区成立了一个工作组，共同推进 Karmada 对有状态应用管理的支持。

**用 Karmada 管理有状态应用难在哪？**

在理解 Karmada 如何跨多个集群管理有状态应用之前，我们需要先回顾 K8s 在单集群内管理有状态应用的实现方式。

早在 2012 年，Randy Bias 做过一场很有影响力的演讲，题为「Open and Scalable Cloud Architecture」。在那场演讲里，他提出了「宠物（Pets）」与「牲畜（Cattle）」的比喻。

这两个概念分别对应无状态应用与有状态应用。牲畜不需要名字，也不具备唯一性——这意味着当其中一头出问题时，我们可以轻易地用另一头替换它。宠物则不同，每一只都是唯一的、有自己的名字，出问题时需要被悉心照料。

StatefulSet 在 Kubernetes 1.5 中引入，并在 1.9 版本转为稳定。它为管理 Pod 提供了固定的 Pod 身份、为每个 Pod 提供了持久化存储，以及 Pod 之间严格的启停顺序。

问题在于：状态究竟由什么构成，以及 Kubernetes 是如何应对它的。

在 Karmada 多集群场景下，有状态应用带来了以下几个问题：

1. 如何保证跨集群的多个应用实例拥有全局统一的启停顺序，这会影响部分应用实例的扩缩容与滚动更新。对于基于共识协议的分布式 KV 存储而言，扩缩容过程需要经过成员变更（membership change），而这涉及集群中多数派的变更判定。如果多个成员集群同时扩容、又没有全局统一的顺序约束，就会影响共识协议达成共识的正确性。
2. 如何保证跨集群的所有应用实例拥有全局唯一的标识符，一个自然的方案是把成员集群 id 纳入实例标识符。
3. 如何解决跨集群应用通信问题、并提供全局统一的网络身份。在目前的尝试与实践中，我们用 submariner 来打通多个成员集群之间的网络通信。当前实现依赖特定的网络插件。
4. 如何解决跨集群有状态应用的更新、扩缩容等通用能力，并提供更细粒度的更新策略，例如在成员集群内实现 Partition Update 能力。

为了更好地解决上述问题，我们需要在 Karmada 上引入一个新的 workload，来实现跨集群版本的「StatefulSet」。

**Xline 的一些早期尝试**

由于 Karmada 社区尚未就新 API 的实现细节展开讨论，我们做了一些简单的尝试：在 Karmada 下部署 Xline、对它扩缩容，以及更新它。方案的整体架构如下：

在整体架构中，我们采用两级 Operator 的方式：在 Karmada 的控制面部署一个 Karmada Xline Operator，它负责解释并拆分定义在 Karmada 上的一些 Xline 资源，再把它们下发给成员集群。成员集群上的 Xline Operator 监测到对应资源被创建后，进入 Reconcile 流程完成操作。

{{< figure src="/images/posts/cncf/805-early-explorations-and-practices-of-xline-a-stateful-application-managed-by-karmada/01-two-tier-operator.svg"
    caption="两级 Operator 的分工：Karmada 侧只做解释、拆分与下发，成员集群侧的 Operator 才真正把拓扑换算成 Pod 与 DNS 名。" >}}

**部署**

先来看单集群下分布式应用集群的一种常见部署方式（以用 etcd operator 部署 etcd 集群为例）。etcd-operator 可以分两个阶段部署一个 etcd 集群：

1. 引导（Bootstrap）：创建一个 `initial-cluster-state` 为 `new`、带有唯一 `initial-cluster-token` 的 etcd 种子节点。
2. 扩容（Scale out）：在种子集群上执行 member add 以更新集群网络拓扑，然后以更新后的网络拓扑和 `initial-cluster-state` 为 `existing` 启动一个新的 etcd 节点。

然而在跨集群场景下，由于不同成员集群中的 Pod 缺少全局统一的启动顺序，不同成员集群里的 Xline Operator 会并发执行集群扩容操作，这会对共识协议的成员变更过程产生不利影响。为了绕开这个问题，Xline 采用了静态部署方式，如下图所示：

首先，用户需要在 Karmada 上定义相应的资源，用来描述一个跨集群 Xline 集群的集群拓扑。Karmada Xline Operator 在监测到资源被应用之后，会解释并把资源拆分成成员集群上的 `XlineCluster` CR，然后把 `XlineCluster` CR 下发到成员集群。这个 `XlineCluster` CR 里包含当前成员集群应当创建的副本数，以及其它集群的成员集群 id 和对应的副本数。成员集群上的 Xline Operator 在监测到 CR 创建之后，进入 Reconcile 流程，用下发的集群拓扑生成 Xline 集群中其它节点的 DNS 名，并启动 Xline Pod。

在早期探索阶段，静态部署方式之所以能绕开「Karmada 多集群下应用实例缺少全局统一启动顺序」这个问题，是因为它在部署过程中不涉及成员变更。但软件行业没有银弹，静态部署同样如此，它有一些取舍。下面的表格对比了动态部署与静态部署在单集群 vs 多集群场景下的特性：

**扩缩容**

Karmada 下有状态应用的缩容与扩容具体分为两类：

- 横向扩缩容——增删一个成员集群，并在其上扩缩容节点。
- 纵向扩缩容——在已有的成员集群上扩缩容。

**横向扩容**

如上所述，整体流程如下：

1. 创建对应的成员集群，配置 submariner 网络，并把它加入 Karmada 纳管。
2. 修改 Karmada 上的 Xline 资源，在成员集群字段中新增一条记录 `member4: 4`，表示你想在 member4 上扩容 4 个 Xline 资源。
3. Karmada Xline Operator 会拆分资源并把它们分发到 member4。
4. member4 上的 Xline Operator 收到对应资源，进入相应的 Reconcile 流程，调用 Xline client 执行 member add，达成共识后启动新的 Xline Pod，并重复上述过程，直到 member4 上的 Xline 副本数达到指定数量。

{{< figure src="/images/posts/cncf/805-early-explorations-and-practices-of-xline-a-stateful-application-managed-by-karmada/02-horizontal-scale-out.svg"
    caption="横向扩容的四个阶段：顶层资源被拆成成员集群的 CR，成员集群再逐个执行 member add，未就绪前不能发起下一次。" >}}

**纵向扩容**

纵向扩容的大致流程同样如上图所示：

1. 修改 Karmada 上的 Xline 资源，例如指定 member1 中的 Xline Pod 从 3 个扩到 4 个。
2. Karmada Xline Operator 会拆分资源并分发到 member1。
3. member1 上的 Xline Operator 收到资源修改通知后，进入相应的 Reconcile 流程，调用 Xline client 执行 member add，达成共识后启动新的 Xline Pod，并重复上述过程，直到 member1 上的 Xline 副本数达到指定数量。

目前，由于扩缩容不可避免地涉及成员变更过程，而 Karmada 下成员集群之间缺少同步机制，扩容过程存在这些限制：一次横向扩容只能扩一个集群，一次纵向扩容也只能在指定的一个成员集群上扩。

**滚动更新**

对滚动更新而言，大致流程如上所述：

1. 用户修改 Karmada 上的 Xline 资源，以更换 Xline 镜像版本。
2. Karmada Xline Operator 拆分资源并分发到各成员集群。
3. 成员集群上的 Xline Operator 监测到资源变化后进入相应的 Reconcile 流程，执行滚动更新。成员集群上的更新过程与单集群上的更新没有区别。

目前主要支持的更新方式是默认的滚动更新，但从实际应用场景的角度看，至少有两件事需要考虑：

1. 更新过程涉及旧 Xline 节点的停止和新 Xline 节点的启动，这需要额外的机制来保证更新过程不会出现不可用。
2. 应当支持更细粒度的更新策略，例如 Partition Update；在多个成员集群之间，应当优先更新只有 follower 存在的集群；当更新 leader 所在的成员集群时，应当先把 leader 转移到已更新的成员集群，以避免滚动更新导致 leader 频繁下台这种极端情况。

**结论**

考虑到多云多集群管理的趋势以及 Xline 自身的业务性质，Karmada 与 Xline 社区成立了一个工作组，推进 Karmada 多集群下的有状态应用管理。为了更优雅地解决 Karmada 多集群下有状态应用的管理问题，我们需要引入一个新的 Karmada workload；而由于 Karmada 社区尚未就新 workload 的实现细节达成共识，在实验的早期阶段，Xline 采用了两级 Operator 的方式：通过 Karmada Xline Operator 把顶层资源解释、拆分并下发到成员集群，再由成员集群上的 Xline Operator 来调谐资源。

通过这种方式，我们在 Karmada 上部署 Xline 并探索滚动更新方面做了一些早期尝试，也为未来 Karmada StatefulSet 这个新 workload 的开发与设计做了一些初步准备。

> 💡 **译注**：为什么「全局启动顺序」在多集群里会从「最佳实践」变成「正确性前提」？在单集群里 StatefulSet 保证 Pod 0 就绪后才起 Pod 1，这个顺序被共识协议隐式依赖：新成员加入时必须先知道现有成员列表（`initial-cluster`），而这份列表是上一个成员写进自己的持久化目录并同步给全组的。跨集群之后，两个成员集群的 Operator 各自认为「该我加了」，就会同时在两个不同的历史视图上做 `member add`，形成两个互相不知道对方的多数派——共识被劈成两半。作者选择静态部署，本质上是把「顺序」从运行时挪到了提交时：拓扑在资源里写死，部署阶段只做只读的拓扑计算，不做成员变更，从而避开了这个窗口。代价是扩容不再能自动触发，需要人先改拓扑、再触发新的成员变更。

## 总结

- **问题不在 Kubernetes，在共识协议。** Karmada 能做的是把资源分发到多个集群，但 `member add` 需要的是一个全局串行的成员变更序列，这属于共识语义，不是调度语义，所以缺的能力必须靠新的 workload API 补，而不是靠调参。
- **两级 Operator 是过渡架构，不是终局。** Karmada 侧只做「解释 + 拆分 + 下发」，成员集群侧负责 Reconcile，这种分层在 API 未定稿时能跑通，但把跨集群语义拆散到了两层里，一旦新 workload 落地就会被替代。
- **静态部署用「失去弹性」换「正确性」。** 拓扑在提交时确定，部署阶段不触发成员变更，因此绕开了顺序问题；代价是横向扩容一次只能扩一个集群、纵向扩容一次只能扩一个成员集群。
- **网络身份是另一个独立难点。** 跨集群通信靠 submariner 打通，且依赖特定网络插件——这意味着方案的可移植性受网络层限制，不是纯控制面能解决的。
- **滚动更新还停在「能用」阶段。** 只有默认滚动更新，缺 Partition Update 之类的灰度能力，也没有解决 leader 在更新中反复易主的问题；作者点出的「优先更新只有 follower 的集群」正是把这个缺口具体化了。
