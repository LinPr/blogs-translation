# Poseidon-Firmament 调度器：基于流网络图的调度

> 原文标题：Poseidon-Firmament Scheduler – Flow Network Graph Based Scheduler
> 原文链接：https://kubernetes.io/blog/2019/02/06/poseidon-firmament-scheduler-flow-network-graph-based-scheduler/
> 发布日期：2019-02-06

---

## 核心要点

- Firmament 把调度问题建模成**流网络图上的约束优化**，归约为**最小费用最大流**（min-cost max-flow）问题，一次求解就得到一批 Pod 的放置方案。
- 批量调度带来规模效应：在 **2,700 节点**的集群上，Poseidon-Firmament 的端到端吞吐（含 bind 时间）**比 Kubernetes 默认调度器快 7 倍以上**。
- 优势成立的前提是**各 Job 的资源需求比较均匀**（ReplicaSet / Deployment / Job），否则跨工作负载的摊薄效果变差。
- 它有**内在的重新调度（rescheduling）能力**：每次调度都重新求解全局最优，而不是只在 Pod 到来的那一刻做一次决定。
- 集成方式借的是 Kubernetes 的**多调度器（multiple schedulers）支持**：Pod 里指定自定义调度器的名字，默认调度器就跳过该 Pod。
- 项目当时处于 **incubation 阶段的 alpha**，代码在 <https://github.com/kubernetes-sigs/poseidon>。

## 导读

这篇文章回答的是「Kubernetes 的默认调度器在超大规模集群下还够不够用、有没有别的路子」。作者的判断是：默认调度器逐个 Pod 决策，在 Pod 数量暴涨时无法把计算摊薄；而 Firmament 把一大批待调度 Pod 和整个集群的资源状态一起建成一张流网络图，用最小费用最大流一次求出全局解，于是吞吐随节点数增加反而越拉越开。文章先讲流网络模型长什么样，再讲 Poseidon 这层"胶水"如何让 Firmament 与默认调度器并存，最后给出什么负载类型最吃这套方案的红利。读完你能判断自己的集群该不该引入第二个调度器，以及引入后哪些指标会变、哪些假设必须成立。

---

## 引言

在云规模数据中心（也被称作 ***Datacenter-as-a-Computer*** 或 ***Warehouse-Scale Computing - WSC***）环境中，Mesos、Google Borg、Kubernetes 这类集群管理系统通常这样管理工作负载：跟踪机器的存活状态、启动/监控/终止工作负载，以及更重要的一点——使用**集群调度器（Cluster Scheduler）**决定工作负载的放置位置。

**Cluster Scheduler** 的核心职责是把工作负载调度到计算资源上——把全局的放置决策在整个 WSC 环境中统筹起来，能让这台"仓库级计算机"更高效、提升利用率并节省能耗。**Cluster Scheduler** 的例子包括 Google Borg、Kubernetes、Firmament、Mesos、Tarcil、Quasar、Quincy、Swarm、YARN、Nomad、Sparrow、Apollo 等。

本文简要介绍 Firmament 这种新颖的、基于流网络图的调度方法（[OSDI 论文](https://www.usenix.org/conference/osdi16/technical-sessions/presentation/gog)）在 Kubernetes 中的应用。我们具体讲 Firmament Scheduler 本身，以及它如何借助 Poseidon 这层集成胶水与 Kubernetes 集群管理器结合。在这套新颖的调度方法上，我们看到了极其亮眼的调度吞吐性能基准数据。Firmament Scheduler 最初由剑桥大学的研究者 [Malte Schwarzkopf](http://www.malteschwarzkopf.de/) 与 [Ionel Gog](http://ionelgog.org/) 构思、设计并实现。

## Poseidon-Firmament 调度器如何工作

从高层来看，[Poseidon-Firmament 调度器](https://kubernetes.io/docs/concepts/extend-kubernetes/poseidon-firmament-alternate-scheduler/)在默认 Kubernetes 调度器之外，引入了新颖的、基于流网络图的调度能力，从而增强了现有的 Kubernetes 调度功能。它把调度问题建模为流网络图上的约束优化问题——将调度归约为一个最小费用最大流优化问题。由于自带重新调度能力，这个新调度器能够形成一个全局最优的调度环境，不断动态地精化工作负载的放置。

## 关键优势

基于流图调度的 [Poseidon-Firmament 调度器](https://kubernetes.io/docs/concepts/extend-kubernetes/poseidon-firmament-alternate-scheduler/)提供了以下关键优势：

- 工作负载（Pod）以批量方式调度，使调度决策能覆盖超大规模。
- 基于大量的性能测试结果，随着集群中节点数增加，Poseidon-Firmament 的扩展性远好于 Kubernetes 默认调度器。原因在于 Poseidon-Firmament 能在工作负载之间摊薄（amortize）越来越多的工作量。
- 在各 Job（Replicaset / Deployment / Job）的计算资源需求比较均匀的场景下，Poseidon-Firmament 调度器在吞吐性能数字上大幅优于 Kubernetes 默认调度器。Poseidon-Firmament 调度器的端到端吞吐性能数字（包含 bind 时间）会随着集群节点数增加而持续变好。例如，在 2,700 节点的集群上（图见[这里](https://github.com/kubernetes-sigs/poseidon/blob/master/docs/benchmark/README.md)），Poseidon-Firmament 调度器取得的端到端吞吐是 Kubernetes 默认调度器的 7 倍以上，这个数字包含 bind 时间。
- 提供复杂的规则约束能力。
- Poseidon-Firmament 的调度非常动态：它在每一次调度运行中都让集群资源保持在全局最优状态。
- 资源利用率极高。

## Firmament 流网络图概览

Firmament 调度器在流网络上运行最小费用流算法来找出一条最优流，再从这条流中提取出隐含的工作负载（即 Pod 的放置）。流网络是一个有向图，其弧把流量从源节点（也就是 Pod 节点）输送到一个汇点（sink）。每条弧上关联的 cost 与 capacity 约束着流量，并规定了流量的优先路径。

下图是一张流网络示例：集群里有两个任务（工作负载或 Pod）和四台机器（节点）——左侧的每个工作负载都是一个单位流量的源头。要想让这个优化问题有可行解，所有流量都必须被排入汇点节点（S）。

![流网络模型：每个待调度 Pod 是流量源头、每台机器是中间通路，弧上的 capacity 限制可调度余量、cost 表达放置偏好；把全部流量汇入 sink 的最优解就是一批 Pod 的放置方案。](/images/posts/kubernetes/261-poseidon-firmament-scheduler-flow-network-graph-based-scheduler/01-flow-network.svg)

> 💡 **译注**：为什么"调度"能变成"流"？关键在于把两个看似不同的约束塞进同一种表示：Pod 必须被放且只能放在一台机器上，这天然对应"每个源点产生 1 单位流量、每条 Pod→Node 弧 capacity 为 1"；而"这个 Pod 更适合放那台机器"是偏好，对应弧上的 cost。于是"把一批 Pod 排布到集群"和"把流量从源送到汇、总代价最小"就成了同一个问题，可以直接复用成熟的 min-cost max-flow 求解器。更重要的副产品是：既然每次求解都是从全局重新算，重新调度（把已经在跑的 Pod 挪走）就不再需要额外机制——它只是换一批输入再解一次。

## Poseidon 中介层概览

Poseidon 是一个服务，充当 Firmament 调度器与 Kubernetes 之间的集成胶水。它在默认 Kubernetes 调度器之外引入了新的、基于流网络图的 Firmament 调度能力，从而增强现有的 Kubernetes 调度功能；多个调度器可以同时运行。下图描述了整体设计的高层视图，即 Poseidon 集成胶水如何与底层的 Firmament 流网络图调度器协同工作。

![Poseidon 的接入位置：它 watch apiserver 拿到待调度的 Pod，聚成批次交给 Firmament 求解，再把 Pod→Node 的绑定结果写回 apiserver。](/images/posts/kubernetes/261-poseidon-firmament-scheduler-flow-network-graph-based-scheduler/02-poseidon-integration.svg)

作为 Kubernetes 多调度器支持的一部分，每个新 Pod 通常由默认调度器调度；但 Kubernetes 允许通过另一个自定义调度器的名字（在我们的场景里就是 [Poseidon-Firmament](https://kubernetes.io/docs/concepts/extend-kubernetes/poseidon-firmament-alternate-scheduler/)）在该 Pod 部署时指定由谁调度。这种情况下，默认调度器会忽略这个 Pod，让 Poseidon 调度器把它调度到相关节点上。

#### 注意：

关于本项目设计的细节，请参阅[设计文档](https://github.com/kubernetes-sigs/poseidon/blob/master/docs/design/README.md)。

## 可能的适用场景——什么时候该用它

由于批量调度方式相对 K8s 逐 Pod 调度方式的优势，[Poseidon-Firmament 调度器](https://kubernetes.io/docs/concepts/extend-kubernetes/poseidon-firmament-alternate-scheduler/)能在规模下提供极高吞吐的调度环境。在我们大量的测试中，只要各 Job（Replicasets / Deployments / Jobs）中到来的 Pod 的资源需求（CPU / 内存）是均匀的，就能观察到可观的吞吐收益，这主要归功于跨 Job 的工作量摊薄效率。

尽管 [Poseidon-Firmament 调度器](https://kubernetes.io/docs/concepts/extend-kubernetes/poseidon-firmament-alternate-scheduler/)能够调度多种类型的工作负载（服务型、批处理等），以下是最能发挥其长处的几类用例：

1. 对于由大量任务组成的"大数据 / AI"作业，吞吐收益非常巨大。
2. 对于工作负载资源需求在各 Job（Replicasets / Deployments / Jobs）之间均匀的服务或批处理作业场景，吞吐收益同样可观。

## 项目当前阶段

目前 Poseidon-Firmament 项目是一个孵化（incubation）项目。Alpha 版本可在 <https://github.com/kubernetes-sigs/poseidon> 获取。

---

## 总结

- 核心洞察是把"放置决策"换成"流量分配"：Pod→Node 弧的 capacity=1 表达"必须且只能放一处"，cost 表达放置偏好，于是批量调度变成一次 min-cost max-flow 求解。
- 收益来自批量而非聪明：一次求解摊薄的是固定开销，所以负载越"同质"（资源需求均匀的 ReplicaSet / Deployment / Job）收益越大，异质负载下优势会明显收窄。
- 吞吐数字要看清口径：文中 2,700 节点 7 倍以上的对比是**端到端吞吐且含 bind 时间**，属于最有说服力的一种口径；但它对应的是特定基准场景，不能直接外推到任意生产负载。
- 部署形态是"第二个调度器"而不是"替换调度器"：靠 `schedulerName` 逐 Pod 分流，默认调度器继续服务其余 Pod，两者共存——这也意味着集群里从此有两套调度逻辑需要一起观测。
- 全局重新调度是双刃剑：它让集群持续趋近全局最优，但也意味着放置结果不再稳定，依赖"Pod 一旦调度就不再移动"的运维假设（如本地缓存、有状态服务）需要重新评估。
- 项目当时仍是 alpha（incubation），评估时应当把它当作"有前景的替代调度路径"，而不是可以直接替换默认调度器的成熟方案。
