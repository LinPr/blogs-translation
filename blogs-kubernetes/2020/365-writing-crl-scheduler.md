# 编写自定义 Kubernetes 调度器，编排高可用应用

> 原文标题：A Custom Kubernetes Scheduler to Orchestrate Highly Available Applications
> 原文链接：https://kubernetes.io/blog/2020/12/21/writing-crl-scheduler/
> 发布日期：2020-12-21
> 原文作者：Chris Seto（Cockroach Labs）

---

## 核心要点

- Kubernetes 的调度器只保证「每个可用区最多一个 Pod」这类反亲和约束，**不保证** StatefulSet 缩容后 ordinal 与可用区的对应关系还能让每个 zone 都有实例——这是一个容易致命的误解。
- 真实的翻车路径是：Pod 按 `{0..n-1}` 顺序创建、恰好依次填满各 zone，缩容时从最高 ordinal 开始删（移除 5、4、3），结果 0/1/2 全在同一个 zone，AZ-C 彻底失去 CockroachDB 实例。
- 同一时期他们的自动化还会顺手删掉 A-2、B-2、C-2 三个节点，而 PV 只能在其创建时所在的 zone 使用，导致 `CRDB-1` 变成不可调度。
- 头脑风暴给出三个选项，前两个被否掉：升到 1.18 用 Pod Topology Spread Constraints（当时 EKS/GKE 都还没有，且仍是 beta）、每 zone 一个 StatefulSet（要重写代码并迁移存量客户集群）；最终选了写自定义调度器。
- 落地的不是完整的自定义调度器，而是一个 kube-scheduler 的 `Filter` 插件（开源为 [crl-scheduler](https://github.com/cockroachlabs/crl-scheduler)）：按 Pod 的 ordinal 反推应该落在哪个 zone。运维成本出乎意料地低，且与业务逻辑正交——部署或下线只是改 StatefulSet 里的 `schedulerName`。

## 导读

这是一篇少见地把「调度器为什么不够用」讲到位的工程复盘。CockroachCloud 需要每个 region 的 StatefulSet 在三个可用区里始终有实例，他们以为反亲和加上顺序创建就够了，直到缩容把一个 zone 清空。文章的价值不在结论（写个 Filter 插件），而在推理过程：为什么升级版本和拆多个 StatefulSet 都不可行，以及发现「PV 映射也归调度器管」这个意外收获如何把方案从「自研调度器」收敛成「一个插件」。如果你也曾在多可用区部署有状态服务，这篇的坑几乎一定会遇到。

---

只要你愿意遵守规则，在 Kubernetes 上部署和坐飞机旅行都可以相当愉快。大多数时候，事情「就是能跑通」。但是，如果你想带着一条必须活着的鳄鱼旅行，或者要扩缩一个必须保持可用的数据库，情况就很可能变得复杂一些。真到那份上，或许自己造一架飞机、或者自己写一个数据库还更容易些。撇开带爬行动物旅行不谈，扩缩一个高可用的有状态系统绝非易事。

扩缩任何系统都有两个主要组成部分：

1. 增加或移除系统运行所依赖的基础设施，以及
2. 确保系统知道如何处理自己被增删的额外实例。

大多数无状态系统（例如 Web 服务器）在创建时不需要感知对端。有状态系统——包括 CockroachDB 这样的数据库——则必须与对等实例协调并搬移数据。幸运的是，CockroachDB 自己处理了数据重分布和复制。棘手之处在于：要通过确保数据和实例分布在多个故障域（可用区）上，来容忍这些操作过程中的故障。

Kubernetes 的职责之一，是把「资源」（例如一块磁盘或一个容器）放置到集群中，并满足它们提出的约束。例如：「我必须位于可用区 *A*」（参见[在多个 zone 中运行](https://kubernetes.io/docs/setup/best-practices/multiple-zones/#nodes-are-labeled)），或者「我不能和另一个 Pod 放在同一个节点上」（参见[亲和与反亲和](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity)）。

作为这些约束的补充，Kubernetes 提供了 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/)，它为 Pod 提供身份，以及「跟随」这些有身份 Pod 的持久存储。StatefulSet 中的身份由 Pod 名字末尾一个递增的整数表示。需要注意的是，这个整数必须始终连续：在一个 StatefulSet 中，如果 Pod 1 和 Pod 3 存在，那么 Pod 2 也必须存在。

在底层，CockroachCloud 把 CockroachDB 的每个 region 部署成各自 Kubernetes 集群里的一个 StatefulSet——参见[在单个 Kubernetes 集群中编排 CockroachDB](https://www.cockroachlabs.com/docs/stable/orchestrate-cockroachdb-with-kubernetes.html)。
本文关注单个 region：一个 StatefulSet、一个 Kubernetes 集群，该集群分布在至少三个可用区上。

一个三节点的 CockroachCloud 集群大致如下：

*（原文此处有一张三节点集群拓扑图；抓取到的正文只保留了图片占位、没有图片资源，故此处从略。按后文的描述，该图应为一个可用区一个节点，Pod 0、1、2 分别落在 zone A、B、C。）*

在向集群添加额外资源时，我们同样会把它们分散到各个 zone。为了获得最快的用户体验，我们会同时加入所有 Kubernetes 节点，然后再扩容 StatefulSet。

注意，无论 Pod 以什么顺序被分配到 Kubernetes 节点上，反亲和都能得到满足。在这个例子里，Pod 0、1、2 分别被分配到 zone A、B、C，而 Pod 3、4 以不同的顺序被分配到了 zone B 和 A。反亲和依然得到满足，因为这些 Pod 仍然被放置在不同的 zone 里。

要从集群中移除资源时，我们按相反的顺序执行这些操作。

我们首先缩容 StatefulSet，然后从集群中移除那些不再有 CockroachDB Pod 的节点。

现在请记住，一个大小为 *n* 的 StatefulSet 中的 Pod，其 id 必须在 `[0,n)` 范围内。当把 StatefulSet 缩容 *m* 个时，Kubernetes 会移除 *m* 个 Pod，从最高的 ordinal 开始向最低的推进，[与它们被添加的顺序相反](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#deployment-and-scaling-guarantees)。
考虑下面的集群拓扑：

*（原文此处有一张拓扑图，抓取时只剩占位。按后文描述，该图展示的是六个 Pod 交错分布在三个可用区上，因此移除 ordinal 5、4、3 之后每个 zone 仍各有实例。）*

当 ordinal 5 到 3 从这个集群中被移除后，这个 StatefulSet 依然在全部 3 个可用区中保持存在。

然而，Kubernetes 的调度器**并不**会如我们最初预期的那样*保证*上述放置。

正是我们对以下几点的综合认知，导致了这一误解：

- Kubernetes [自动把 Pod 分散到各 zone](https://kubernetes.io/docs/setup/best-practices/multiple-zones/#pods-are-spread-across-zones) 的能力
- 一个 *n* 副本的 StatefulSet，在 Pod 部署时按 `{0..n-1}` 的顺序依次创建。详见 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#deployment-and-scaling-guarantees)。

考虑下面的拓扑：

*（原文此处另有一张拓扑图，同样是抓取时只剩占位。按后文描述，该图中六个 Pod 是按创建顺序依次填满各 zone 的，因此缩容后 AZ-C 会失去实例——下图把这两种布局并排画了出来。）*

这些 Pod 是被顺序创建的，并且它们分布在集群的所有可用区上。当 ordinal 5 到 3 被终止后，这个集群将在 zone C 失去存在！

![两种布局都满足「每个 zone 至多一个 Pod」的反亲和，但缩容从高 ordinal 开始时，布局 B 会把 AZ-C 的实例全部删光——这正是作者最初踩到的坑。](/images/posts/kubernetes/365-writing-crl-scheduler/01-zone-ordinal.svg)

更糟的是，我们当时的自动化会移除节点 A-2、B-2 和 C-2。这会让 `CRDB-1` 处于不可调度状态，因为持久卷只在它最初创建的那个 zone 中可用。

为了修正后一个问题，我们现在对从集群中移除机器采用「狩猎与啄食」式的做法：不再盲目地从集群中移除 Kubernetes 节点，只移除那些没有 CockroachDB Pod 的节点。而真正艰巨得多的任务，是驯服 Kubernetes 调度器。

## 一轮头脑风暴后，我们剩下 3 个选项：

### 1. 升级到 Kubernetes 1.18 并使用 Pod Topology Spread Constraints

这看起来本来是完美的解决方案，但在撰写本文时，Kubernetes 1.18 在公有云上两个最常见的托管 Kubernetes 服务 EKS 和 GKE 上还不可用。
此外，[Pod 拓扑分布约束](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)在 1.18 中仍是 beta 特性，这意味着即使 v1.18 可用，它也[不保证在托管集群中提供](https://cloud.google.com/kubernetes-engine/docs/concepts/types-of-clusters#kubernetes_feature_choices)。
整件事让人不安地联想到 Internet Explorer 8 还在时查 [caniuse.com](https://caniuse.com/) 的感觉。

### 2. 每个 zone 部署一个 StatefulSet

与其让一个 StatefulSet 分布到所有可用区，不如让单个 StatefulSet 带按 zone 区分的节点亲和，这样就能手动控制我们的 zonal 拓扑。
我们团队过去就考虑过这个选项，这让它格外有吸引力。
最终，我们决定放弃这个选项，因为它需要对代码库做大规模改造，而在现有客户集群上执行迁移也将是一项同样巨大的工程。

### 3. 编写自定义 Kubernetes 调度器

得益于 [Kelsey Hightower](https://github.com/kelseyhightower/scheduler) 的一个示例和 [Banzai Cloud](https://banzaicloud.com/blog/k8s-custom-scheduler/) 的一篇博客文章，我们决定一头扎进去，编写自己的[自定义 Kubernetes 调度器](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-multiple-schedulers/)。
我们的概念验证一部署并跑起来，就很快发现 Kubernetes 的调度器还负责把持久卷映射到它所调度的 Pod 上。
[`kubectl get events`](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-multiple-schedulers/#verifying-that-the-pods-were-scheduled-using-the-desired-schedulers) 的输出曾让我们以为还有另一个系统在起作用。
在寻找负责存储卷声明映射的组件的过程中，我们发现了 [kube-scheduler 插件系统](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/)。我们的下一个 POC 是一个 `Filter` 插件，它按 Pod 的 ordinal 决定合适的可用区，而且运行得完美无缺！

我们的[自定义调度器插件](https://github.com/cockroachlabs/crl-scheduler)是开源的，运行在我们所有的 CockroachCloud 集群中。
能够控制 StatefulSet 的 Pod 如何被调度，让我们可以放心地扩容。
等 Pod 拓扑分布约束在 GKE 和 EKS 可用之后，我们可能会考虑退役这个插件，但它的维护开销出乎意料地低。
更好的是：插件的实现与我们的业务逻辑正交。部署它，或者就此退役它，都和在 StatefulSet 定义里改一下 `schedulerName` 字段一样简单。

> 💡 **译注**：为什么最后是 `Filter` 插件而不是完整的自定义调度器？因为「这个 Pod 该去哪个 zone」是一个纯粹的**过滤**问题：反亲和与节点标签已经能表达「这个节点不行」，缺的只是「这个 ordinal 该配哪个 zone」这条规则。Filter 阶段的插件只需要回答可/不可，一旦所有候选节点都被过滤掉，Pod 就进入 Pending 并给出原因；而写一个独立调度器意味着要自己实现打分、抢占、卷绑定这些逻辑。作者在 POC 中意外发现「PV 映射也归调度器管」，恰恰说明了这一点——用到调度框架，卷绑定这些既有逻辑就自动继续工作，不必重写。

---

*[Chris Seto](https://twitter.com/_ostriches) 是 Cockroach Labs 的软件工程师，负责 [CockroachCloud](https://cockroachlabs.cloud)（CockroachDB）的 Kubernetes 自动化。*

## 总结

- **反亲和约束 ≠ 拓扑均衡**：`podAntiAffinity` 保证的是「同一 zone 不放两个」，它不会在缩容时回头检查「每个 zone 是否还有实例」。需要的是 `topologySpreadConstraints` 那种带 `whenUnsatisfiable` 的均衡语义。
- **缩容方向决定风险**：StatefulSet 从最高 ordinal 开始删。若创建时恰好按顺序填满了各 zone，被删掉的高 ordinal 很可能就是某个 zone 的唯一实例。
- **删 Pod 和删节点必须分开做**：PV 有 zone 亲和，盲删节点会把还在等待卷的 Pod 永久卡在 Pending。先缩容、再挑没有业务 Pod 的节点删。
- **托管集群的特性可用性是硬约束**：1.18 的 topology spread 在当时的 EKS/GKE 上不可用，这类「方案都对、但你用不上」的约束往往比技术难度更能决定选型。
- **优先用插件而不是自研调度器**：调度框架的 `Filter` 插件能复用卷绑定、抢占等既有能力，改动面小、可随时通过 `schedulerName` 摘除，比维护一个 fork 出来的调度器划算得多。
