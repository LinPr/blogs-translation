# Cortex 的 shuffle sharding 如何为 Prometheus 带来更好的可扩展性与更强的隔离性

> 原文标题：How shuffle sharding in Cortex leads to better scalability and more isolation for Prometheus
> 原文链接：https://grafana.com/blog/how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus/
> 发布日期：2021-05-12

---

## 核心要点

- Cortex 传统的 Dynamo 风格复制用 replication factor 3 加读写 quorum：单个副本节点故障不影响写入，但**连续两个节点故障就会让整个集群对所有租户不可写**。
- shuffle sharding 用 tenant ID 哈希为每个租户挑一个随机子集群（shuffle shard），再在子集群内部做常规 RF=3 复制，把「一个节点故障」的影响面从全部租户收窄到恰好共享该节点的那部分租户。
- 52 节点集群、shard 大小为 4 时约有 270000 种组合：近 75% 的组合没有任何共同节点，近 25% 共享一个节点，只有约 2.5% 共享两个节点——所以双节点故障只影响不到 2.5% 的租户。
- 核心权衡是隔离性与负载均衡：shard 越小隔离越好，shard 越大负载越均匀；经验法则是每个 shard 约 20000 series，此时单节点 series 波动约 20%、约 2% 的租户受双节点故障影响（Grafana Labs 生产上跑 20000–30000）。
- 给租户分配的 shard 大小与其 series 数量成比例，而不是所有租户一律相同，这样在 60–70 节点的模拟集群里既能保持隔离，又不显著抬高负载方差和成本。
- shuffle sharding 于 2020 年底进入 Cortex；同一时期的功能还有 block storage、query federation、放宽多租户隔离以及按租户 retention。

## 导读

当 Cortex 集群从十几个节点长到数百个节点，一个看似无害的概率问题就变成了可用性问题：任何一次双节点故障都会让所有租户一起中断。这篇文章给出 shuffle sharding 的完整推导——为什么 RF=3 + quorum=2 撑不住第二次故障、为什么按 tenant ID 哈希出的子集群能把爆炸半径压缩一个数量级、以及 shard 大小到底该给多少个节点。读完你会拿到三样东西：52 节点集群上「共享节点」组合概率的具体数字、隔离性与负载均衡之间的定量权衡曲线，以及 Grafana Labs 最终落到「每个 shard 约 20000 series」这条经验法则的依据。

---

多年来，Cortex 集群已经可以扩到数百个副本。相对简单的 Dynamo 风格复制依赖读写上的 quorum 一致性。但正因如此，超过一个副本发生故障就可能导致所有租户一起中断。Shuffle sharding 通过为每个租户自动挑选一个随机的「副本集」解决了这个问题，让你既能隔离租户，又能降低中断概率。

这篇文章从理论和实践两方面深入探讨 Cortex 里的 shuffle sharding 如何为 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text) 带来更好的可扩展性和更强的隔离性。就像我上周在 [KubeCon + CloudNativeCon Europe](https://kccnceu2021.sched.com/event/iE5o/better-scalability-and-more-isolation-the-cortex-shuffle-sharding-story-tom-wilkie-grafana-labs) 上做的那样，我们也会走一遍 Cortex 读路径和写路径上的设计。

但先来看看 Cortex 以及它把可观测性集中到单个集群里的能力，并回顾在实现 shuffle sharding 之前负载分布是怎么工作的。

## 用 Cortex 做扩展

五年前，我们开始寻找以规模化方式运行 Prometheus 的另一条路。Cortex 就是这样诞生的。Cortex 用一个集中式架构取代了对全局 federation server 的需求，让你所有的边缘位置把原始样本直接推到一个水平可扩展的 Cortex 集群。

这有两个好处：

1. **这是 push，不是 pull。** 从很多角度看，这更贴合大量组织实际的网络组织方式，也让「开放并保护监控栈」这件事变简单。
2. **Cortex 集群是可扩展的。** 当你增加更多集群或某个位置有更多指标时，可以扩容 Cortex 集群来接住所有原始数据。这也意味着临时查询更容易，因为所有数据都在中心 Cortex 集群里，可以随便下钻。

另外，因为 Cortex 把数据集中起来了，现在只有一处需要加长期存储这类附加能力、投资查询性能，也只有一个地方可以让用户去问所有问题。

Cortex 不只是水平可扩展，它还高可用。我们在 Cortex 的节点之间复制数据，这意味着某个节点故障时，你的图表里不会出现空洞。

最后一点、也是 Cortex 与很多系统相当不同的一点：从第一天起它就是为多租户设计的，支持在同一个集群上运行相互隔离的租户。所以如果你是给整个组织提供服务的内部可观测性团队，Cortex 部署起来非常省事，可以在组织里加很多相互隔离的团队，而不必给每个团队单独搭一个集群。

一句话概括 Cortex：它是一个时序数据库，用的存储引擎和查询引擎与 Prometheus 相同。我们在 Cortex 里做的一切就是加上分布式系统的「胶水」，把这些单节点方案变成以水平可扩展、集群化方式工作的东西。

## 什么是 shuffle sharding？

先说清楚：shuffle sharding 不是我们发明的。

我是在 Amazon builders' library 里[一篇文章](https://aws.amazon.com/blogs/architecture/a-case-study-in-global-fault-isolation/)中认识 shuffle sharding 的，那篇文章讲 Amazon 如何用这个技术在 Route 53 的 DNS 服务里改善隔离性。文章在 Grafana Labs 内部传阅开，我们觉得在 Cortex 上做这件事会非常有意思。

要让 Cortex 水平可扩展，我们需要能接收数据、把它分片、再摊到集群的节点上。Cortex 的做法是对写入样本里的 label 做哈希。这就是让一个集群在写入和读取的总量上超过其中任何单节点的原因。这一切都自动发生，用户不需要配置任何东西。加节点就能扩容，去掉节点就能缩容。

然而挑战在于，单个节点故障可能影响集群上的所有租户。（原文配图用 Cat、Dolphin 和 Fox 代表三个租户。）

为避免单节点故障造成中断，我们用 replication factor 3 加读写 quorum 在节点之间复制数据。意思是：写数据时我们写三个节点，但只等其中两个返回成功。所以即使有一个节点故障，你仍然可以持续写入集群，因为我们依然能从两个节点拿到成功响应。

但如果第二个节点也故障，即便 replication factor 是 3，我们也会中断，因为写入拿不到成功响应，我们就不知道数据到底写没写成功。这种情况下，你的所有租户都会中断。

随着组织扩展、节点增多，随机两个节点同时故障的概率更高；因此集群整体中断的概率也在上升。大约五年前，Grafana Labs 跑的是比较小的集群，后来长到 10 个、20 个节点，现在跑的是数百个节点的集群。

更让人担心的是：如果 Cortex 里有 bug，或者配置出错被租户利用，一个 poison request 或一条坏查询就可能把整个集群对所有租户打挂。

shuffle sharding 就在这里登场。它为每个租户在集群内部挑一个随机子集群。我们对 tenant ID 做哈希来选出子集群里的节点。然后在这个租户所用的这组子集群节点内部，用常规的 Cortex 复制方案分布写入。这样不同规模的租户可以共用一个集群，而你可以根据给每个租户分配多少节点来控制租户之间的隔离程度。

下图把这条路径串起来：

![shuffle sharding 的写路径：tenant ID 哈希后从全集群里选出 N 个节点构成该租户的 shuffle shard，写入只在这个子集内按 RF=3 / quorum=2 复制，因此子集外的节点故障与这个租户无关。](/images/posts/grafana/656-how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus/01-shuffle-shard.svg)

例如在原文所展示的三个节点故障场景里，只有一个租户受影响，因为 Dolphin 和 Fox 各自只有一个节点被波及。结果就是，即使处于部分降级状态，shuffle sharding 也给了你强得多的容错能力。

另一个例子：如果 Cat 发起一个 poison request，可以看到 Dolphin 和 Fox 不受影响，因为它们各自只有一个节点被污染。

> 💡 **译注**：这里的关键不是「多副本」而是「副本集的重叠度」。RF=3 保证的是单个租户的数据落在 3 个节点上；quorum=2 保证的是这 3 个里挂 1 个还能写。问题出在第二个节点也挂的时候——只要所有租户的副本集都是「全集群随机取 3」，那么任意两个节点同时故障，就有相当比例的租户的 3 个副本里恰好命中这两个，于是这些租户一起不可写。shuffle sharding 把「3 个副本」改成「先从一个小得多的子集里取 3 个」，两个租户的副本集共享节点的概率随子集变小而急剧下降，所以双节点故障的爆炸半径被压缩成「恰好共享这两个节点的租户」，而不是「全体租户」。

## 权衡

围绕 Cortex 里 shuffle sharding 的大问题是：怎么决定给每个租户多少节点？怎么在隔离性和负载均衡之间取舍？

设想一个 52 节点的集群，要随机挑出 4 节点的「子集群」。大约有 270000 种可能的组合。但其中有多少会共享一个节点？有多少共享两个节点？Stack Overflow 上有一篇[文章](https://math.stackexchange.com/questions/3169817/give-a-deck-of-54-cards-whats-the-probability-that-even-one-card-will-match-tw)讲怎么算这个，简而言之：这些排列里近 75% 没有任何共同节点，近 25% 共享一个节点，最后只有约 2.5% 共享两个节点。

所以在 52 节点、所有 shuffle shard 大小都为 4 的集群里，一次双节点故障影响不到 2.5% 的租户。

现在，在决定给每个租户多少节点时，有个权衡要考虑：节点越少，隔离越好。但如果给租户更多节点，就能把负载摊得更均匀。这很重要，因为 Cortex 集群里的租户规模并不一样：有非常大的租户，也有非常小的租户，中间什么规模都有。

在 Grafana Labs，更好的负载均衡不只是「锦上添花」。更好的负载均衡能带来更高的资源利用率，也就是更低的集群运行成本。如果你像我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text) 里那样把 Cortex 当 SaaS 平台来跑，这一点非常重要。

所以我们提出一个简单算法：给租户分配的 shuffle shard 数量与其 series 数量成比例。

我们做了一个模拟器，模拟约 60 到 70 个节点的 Cortex 集群，以及一组规模分布与我们在 Grafana Labs 生产集群上观测到的租户类似的租户。然后模拟挑选不同的 shuffle shard 大小、把样本分发到各个虚拟节点，并基于租户拥有的 series 数量和受双节点故障影响的租户数量来测量负载方差。目标是确定有多大比例的租户会被两个节点波及。

原文那张图展示了集群内负载分布的好坏（Y 轴）与每个 shuffle shard 大小（X 轴）之间的关系。随着每个 shuffle shard 的 series 数增加，负载分布变差，正如我们预料的那样。我们也能看到负载方差开始变得平缓。我认为这是小租户开始撞上 shuffle shard 的最小数量导致的，也就是复制所需的 3。

对 40000 series 的 shuffle shard 大小，单节点上最大的 series 数约为 150 万，最小约为 75 万。这是两倍的差距，我们并不希望节点规模上有这种差距，因为它会让利用率优化变得非常困难。

作为对比，随着「shuffle shard」变大，隔离性——用受双节点故障影响租户的百分比来衡量——开始下降，最终趋于平稳。每个 shard 3 万到 4 万 series 时，集群里不到 1% 的租户会受双节点故障影响。

这是按 1000 个租户、平均每租户 10 万 series 建模的。（注意：这次模拟考虑的一个关键因素就是 replication factor。）

看过这些图并在内部讨论之后，我们总结出一条不错的经验法则：每个 shard 大约 20000 series 时，单节点 series 波动约 20%，约 2% 的租户受双节点故障影响。我们在 Grafana Labs 较大 Cortex 集群上跑的生产配置与这个结论吻合。（内部我们每个 shard 跑 20000 到 30000 series。）

最终这意味着：当有两个节点出问题时，我们降低了大多数租户被中断的概率，并且能把 Cortex 集群扩到数百个节点。我们也把租户之间更好地隔离开了，noisy neighbor 问题更少，poison pill 波及其他租户的概率也更小。

还有一个额外好处：做到这一切的同时，我们把节点之间负载的波动控制在相对有界的范围内，因此既没有抬高运行这个集群的成本，也没有把任何形式的成本转嫁给客户。

## Cortex 的过去、现在与未来

在 Cortex 项目生命周期的早期，我们就开始关注查询性能，做了查询缓存、并行化和分片。

2018 年我们加入了 CNCF sandbox，此后投入大量精力让 Cortex 更易用、建设社区：上线了[官网](https://cortexmetrics.io/)，并发布了 [1.0 版本](https://grafana.com/blog/2020/04/02/cortex-v1.0-released-the-highly-scalable-fast-prometheus-implementation-is-generally-available-for-production-use/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text)。

更近一些，我们专注在 Cortex 里新且有吸引力的功能上。我们加了一个叫 [block storage](https://grafana.com/blog/2021/01/28/how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text) 的系统，做的是类似 [Thanos](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text) 的事情。其他新功能包括 query federation、放宽部分多租户隔离以便查询多个租户的数据，以及按租户 retention，让不同租户可以有不同的数据保留时长。当然，还有我们在 [2020 年底](https://grafana.com/blog/2020/12/23/cortex-2020-year-in-review/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text)加入的 shuffle sharding。

如果你想在自己的组织里试试 Cortex，可以[注册 30 天免费 Grafana Cloud 试用](https://grafana.com/products/cloud/?pg=how-shuffle-sharding-in-cortex-leads-to-better-scalability-and-more-isolation-for-prometheus&plcmt=in-text)。

---

## 总结

- **要解决的不是单点故障，是相关性故障**：RF=3 + quorum=2 已经把单节点故障挡在门外，真正的杀手是节点数变多之后「任意两个节点同时挂」的概率上升；shuffle sharding 改的是故障的**相关性**，不是副本数。
- **隔离度是可计算的工程参数，不是直觉**：52 节点、shard=4 时只有约 2.5% 的租户共享两个节点，这个数字来自组合数学，可以直接用来估爆炸半径；shard 从 4 涨到覆盖几万 series 时，隔离收益迅速衰减并趋于平稳。
- **shard 大小是隔离与成本的同一个旋钮**：给得小，隔离好但负载不均、资源利用率低；给得大，负载均匀但租户互相牵连。20000 series 是 Grafana Labs 在这条曲线上选的点，不是理论最优。
- **按 series 数比例分配比拍一个固定值更稳**：租户规模跨度很大时，统一 shard 大小会让小租户被过度隔离、大租户被过度牵连。
- **shuffle sharding 只隔离得了节点级故障**：它挡不住坏查询、bug 或配置错误带来的资源争抢——那类问题要靠限流、查询超时和隔离机制解决，别把它当银弹。
- 一句话：shuffle sharding 用一次哈希，把「两个节点挂掉影响所有人」变成「两个节点挂掉影响恰好用到这两个节点的人」。
