# Gödel Scheduler 开源：统一调度在线与离线工作负载

> 原文标题：Gödel Scheduler open-sourced: a unified scheduler for online and offline workloads
> 原文链接：https://www.cncf.io/blog/2024/04/02/godel-scheduler-open-sourced-a-unified-scheduler-for-online-and-offline-workloads/
> 发布日期：2024-04-02
> 原文作者：ByteDance

---

## 核心要点

- 字节跳动最初把在线与离线负载放在两个独立资源池里，节假日前靠人工搬资源，过程耗时、运维重、效率低，这是做统一调度的直接动因。
- 原生 Kubernetes 调度器在 5000 节点集群里只有约 **10 pods/s**；字节做了一轮功能与性能改造后提升 **30 倍**，在 1 万节点集群达到 **300 pods/s**。
- Gödel Scheduler 分三个组件：Dispatcher（排队、分发、节点分区）、Scheduler（多分片并发，负责决策）、Binder（单实例，负责冲突检测、抢占执行与绑定）。
- 调度决策拆成三段：Node Organizing（Locating/Grouping 插件筛节点）、Unit Scheduling（Filter/Scoring 打分）、Unit Preempting（找受害者并排序）。
- 性能数据：单分片 **2000+ pods/s**，多分片 **5000+ pods/s**；最大生产集群超过 **20,000 节点、1,000,000+ Pod**。
- 关键取舍是「乐观并发」——把最耗时的 unit-to-node 匹配（filter + scoring）挪到可水平扩展的 Scheduler 里并发执行，冲突留到 Binder 阶段检测并退避重试。

## 导读

这篇文章是字节跳动开源 Gödel Scheduler 时的说明文，回答的问题是：当一个集群里同时跑在线服务（延迟敏感、规模中等）和离线任务（吞吐敏感、Job 语义、瞬时几百个 Pod）时，Kubernetes 原生调度器为什么不够用，以及应该怎么改。答案是三层：先做单机调度器改造（30 倍提速），再做架构级重构（Dispatcher / Scheduler / Binder 分离 + 多分片乐观并发），最后用两层抽象（Unit 与 Pod）承载批式语义。文中给了一路走来的具体数字，也坦白了不足：框架接口与 K8s Scheduler 不完全一致，通用性与标准化仍有差距。

---

## 背景

自 2014 年开源以来，Kubernetes 迅速成为容器编排的事实标准。字节跳动的基础设施团队很早就采用 Kubernetes 来构建私有云平台。多年来，字节跳动在微服务、推荐/广告/搜索、机器学习与大数据、存储等多条业务线上的快速增长，带来了计算资源需求的大幅上升。

最初，字节跳动用两套独立的资源池分别管理在线与离线工作负载，各自服务于不同的业务板块。为了应对重大节假日和大促期间在线业务需求的激增，基础设施团队通常需要提前规划，把资源从离线池调到在线池，以增强在线业务的处理能力。这种临时方案虽然满足了眼前需求，但跨池借资源的过程耗时、运维负担重、效率低下。此外，为在线和离线负载维护两套独立资源池带来了可观的混部（colocation）成本，几乎没有提升资源利用率的空间。因此，基础设施团队希望实现一套统一的系统，同时调度和管理在线与离线工作负载。这个方向的目标是：实现资源池化、提升资源利用率与弹性、优化成本与用户体验，并减轻运维负担。

## 统一调度的实践

### 在 Kubernetes 默认调度器之上的增强

字节跳动自 2018 年起大量使用 Kubernetes，并持续针对功能与性能优化 Kubernetes 的各个组件。但随着 2019 年推荐/广告/搜索服务容器化，原生 Kubernetes 调度器在功能与性能两方面都离字节跳动的业务要求越来越远。功能上，需要更细粒度的资源调度能力和更灵活的抢占策略；性能上，原生 Kubernetes 默认调度器在 5000 节点的集群里只能达到约每秒 10 个 Pod 的调度吞吐，经常导致业务扩容受限于调度，远不能满足要求。因此，团队对 Kubernetes 默认调度器引入了一系列关键优化，包括：

### 功能

- 扩展调度能力，支持非原生资源，例如内存带宽和网络带宽。
- 支持微拓扑（micro-topology）调度。
- 重构抢占实现，提供可插拔的抢占框架以支持扩展抢占能力。

### 性能

- 重构数据结构，优化 Scheduler cache 与 Snapshot 之间的数据同步机制，并进一步强化快照之间增量更新的概念。
- 对同构调度单元的调度结果做缓存，减少重复计算、提升效率。
- 优化抢占实现：重整抢占相关数据结构、及时剪枝、减少不必要的计算。

通过上述优化，我们成功提升了容器化能力，满足了字节跳动快速扩张的需求，调度吞吐提升了 **30 倍**。也就是说，在一个 1 万节点的集群中，我们稳定实现了每秒 300 个 Pod 的调度速率。

## Gödel Scheduler

2020 年，字节跳动启动了面向在线与离线业务统一调度和资源管理的项目，目标是提升整体资源利用率、改善运维效率、降低维护开销。最初的计划是用一套调度系统同时管理在线与离线任务。但这条路有挑战，主要因为离线调度的复杂性，它与在线流程差别显著，尤其是在对高吞吐的需求上。

原生 Kubernetes 调度器主要为 Pod 级调度设计，对更复杂的 "Job" 调度语义支持有限，并且在面对这些更高层需求时遇到性能瓶颈。为了有效应对这些独特要求、更好地贴合字节跳动多样化的运营需求，团队决定自研一套分布式调度器。这催生了 Gödel Scheduler——专门为对接 Kubernetes 体系而定制，用来承接字节跳动庞大且持续演进的业务场景中那些苛刻而多样的调度需求。

Gödel Scheduler 是一个分布式系统，用于统一调度在线与离线工作负载。它是在 Kubernetes（K8s）Scheduler 基础上的增强，目的是扩展可伸缩性、提升调度质量。它能满足字节跳动在线与离线运营中多样化的功能与性能需求。Gödel Scheduler 的关键特性包括：

- **乐观并发（Optimistic Concurrency）**：引入乐观并发的思路，把最耗时的 unit-to-node 匹配（filtering 与 scoring）移到 Scheduler 组件中，从而支持并发执行，提升大规模集群下的调度吞吐。
- **两层调度抽象（Unit 与 Pod）与框架**：提供更灵活的批式调度能力，更好地支撑离线业务，同时提升调度吞吐与系统可伸缩性。扩展后的框架能更有效地处理特殊场景。
- **功能丰富、性能高**：满足在线、离线（批式与流式）以及训练任务等多种业务的需求，实现真正的统一调度。
- **与 Kubernetes 生态兼容**：它可以作为 K8s Scheduler 的替代品，但由于性能与架构上的优化，其框架接口与 K8s Scheduler 并不完全一致。不过可扩展性未受影响，可以像 Kubernetes 那样实现调度插件。

下图是 Gödel Scheduler 的架构。

{{< figure src="/images/posts/cncf/786-godel-scheduler-open-sourced-a-unified-scheduler-for-online-and-offline-workloads/01-architecture.svg"
    caption="Gödel Scheduler 的三组件架构：Dispatcher 单实例负责排队与分发并把集群切成节点分区，Scheduler 多分片并发做匹配打分，Binder 单实例做冲突检测、抢占执行与最终绑定，全部通过 kube-apiserver 读写对象。" >}}

如上所述，Gödel Scheduler 由三个主要组件构成：Dispatcher、Scheduler 和 Binder。其架构的核心是 Scheduler 组件，它通常以多个分片部署来支撑乐观并发调度。这种多分片部署提升了效率与可伸缩性。另一方面，Dispatcher 和 Binder 各自以单实例部署，这个配置契合它们在 Gödel Scheduler 体系中的角色与职责。

### Dispatcher

Dispatcher 在管理应用排队、分发和节点分区方面起关键作用。它由几个关键模块组成：

1. **Sort Policy Manager**：负责应用的排队。目前实现了 FIFO 和 DRF/FairShare 两种排队策略，后者尚未投入生产使用。未来会引入更精细的排队策略，包括基于优先级值的策略。
2. **Dispatching Policy Manager**：主要职能是把应用分配到各个 Scheduler 实例上。当前默认采用 LoadBalance 策略。后续更新目标是让这个特性更通用、更插件化。
3. **Node Shuffler**：负责按 Scheduler 实例数量组织集群节点，把每个节点分配给特定的节点分区，每个 Scheduler 实例负责一个分区。调度过程中，Scheduler 先考虑自己分区内的节点，再探索其他分区的节点。这个安排会根据节点可用性或 Scheduler 数量的变化动态调整。
4. **Partition Rules**：目前系统的目标是让节点在各 Scheduler 实例之间均匀分布。后续计划扩展分区策略、增强可配置性。
5. **Scheduler Maintainer**：负责监控 Scheduler 实例的状态，跟踪健康状态、负载情况以及每个分区内的节点数等方面。
6. **Reconciler**：周期性运行，监管 Pod、Node、Scheduler、SchedulingUnit 等各类元素的状态，处理错误、不一致或缺失，保证系统完整性与性能。

### Scheduler

Scheduler 在调度与抢占应用的决策过程中起关键作用，尽管它并不执行这些决策（执行由 Binder 负责）。它运行在一个两层框架之上：Unit Scheduling Framework 与 Pod Scheduling Framework。整个调度流程被划分为三个主要阶段：Node Organizing、Unit Scheduling 和 Unit Preempting。

1. **Node Organizing**：这个阶段对节点做过滤与排序，目的是精简调度过程并提升调度质量。它包含两类插件：

- Locating Plugins：根据特定的应用信息过滤节点。
- Grouping Plugins：按可用资源或 Job 级亲和性对节点分组。

2. **Unit Scheduling**：在这个阶段，按照已被 Node Organizing 插件过滤过的应用请求，对节点做匹配与打分。这个过程类似于 Kubernetes（K8s）Scheduler 框架，包括：

- Filtering Plugins：根据应用请求的要求过滤节点。
- Scoring Plugins：给上一步过滤出的节点打分。

3. **Unit Preempting**：如果 Unit Scheduling 阶段没有找到合适节点，Scheduler 就进入抢占阶段。它尝试通过抢占正在运行的应用实例来释放资源，为新的实例腾出空间。这个阶段包括：

- Victims Searching：识别可被抢占的潜在受害者应用。
- Candidates Sorting：对节点和潜在受害者排序，找出最适合的抢占选择。

下图是决策链路的三个阶段与执行侧的分工：

{{< figure src="/images/posts/cncf/786-godel-scheduler-open-sourced-a-unified-scheduler-for-online-and-offline-workloads/02-decision-flow.svg"
    caption="调度决策三段式：Node Organizing 先用 Locating/Grouping 缩小候选节点范围，Unit Scheduling 再做 Filter 与 Score，找不到节点才进入 Unit Preempting 挑受害者；决策完成后交给 Binder 做冲突检测与绑定，冲突则立即拒绝并重新调度。" >}}

### Binder

Binder 在调度流程的最后阶段起关键作用，聚焦于冲突检测、抢占操作，以及执行应用与资源的绑定。它包含三个主要组件：ConflictResolver、PreemptionOperator 和 UnitBinder。

1. **ConflictResolver**：负责检测调度过程中的并发冲突。它有两种工作模式：

- Cross Node Conflict Resolver：检查可能发生在不同节点之间的冲突。
- Single Node Conflict Resolver：识别单个节点内的冲突。  
  一旦检测到冲突，应用会立即被拒绝并重新调度。

2. **PreemptionOperator**：在不存在冲突但需要抢占的场景下，由这个 operator 接手。它通过删除受害者（需要终止以释放资源的应用或进程）来执行抢占，然后等待最终的调度结果。
3. **UnitBinder**：Binder 的这一部分负责绑定之前所需的准备工作，例如动态创建存储卷，然后执行实际的绑定操作，把应用与指定资源关联起来。

值得注意的是，当前版本的 Binder 集成了一个 PodGroup controller，负责管理 PodGroup 的状态与生命周期。但需要说明的是，我们在未来版本中计划把这项功能从 Binder 中移出，改造成一个独立的 controller。

## 实践效果

过去两年里，Gödel Scheduler 一直是字节跳动内部的基石组件，提供了丰富的调度特性与语义，高效可靠地支撑了字节跳动多样而复杂的业务负载。

在架构优化的基础上，字节跳动结合在 Kubernetes 原生调度器上的经验，做了深入的性能优化。与字节跳动内部深度改造过的 Kubernetes 体系集成后，Gödel Scheduler 目前的吞吐达到：单分片 **2000+ pods/s**，多分片 **5000+ pods/s**。字节跳动在扩展单集群容量上的持续投入，使最大的生产集群达到了 **20,000+ 节点**、**1,000,000+ Pod**。

经过多年在字节跳动内部的充分实践与打磨，Gödel Scheduler 已达到相对稳定的状态。2023 年，顶级云计算会议 SoCC 接收了我们关于 Gödel Scheduler 的论文，凸显了字节跳动在大规模资源管理与调度上的统一思路。研发团队也应邀在大会上介绍了这项工作。感兴趣的读者可以在 <https://dl.acm.org/doi/10.1145/3620678.3624663> 找到 Gödel Scheduler 的论文。

出于对开源社区的投入，字节跳动团队决定开源 Gödel Scheduler，提供一个新调度方案，用出色的性能和全面的调度能力改善在线与离线服务的云原生体验。

> 💡 **译注**：为什么「乐观并发」能带来数量级提升？调度最贵的一步是 filter + scoring——要把一个工作负载和成千上万个节点逐一比对。传统做法把这个过程串行化在单个 Scheduler 进程里，并且为了避免重复计算而在本地维护一份集群快照。Gödel Scheduler 把它拆成多分片并行执行，先接受「多个分片可能同时选中同一个节点」这种冲突，把冲突检测后移到 Binder 的 ConflictResolver，冲突了就让失败的一方重新入队。这是用「偶发的重试」换「确定性的串行等待」，在集群规模大、Pod 吞吐高的场景下收益远大于代价。

## 未来工作

展望未来，字节跳动会持续推进 Gödel Scheduler 的发展，重点是丰富功能、增强可伸缩性。一个重要的关注方向是优化特定困难场景下的调度吞吐，例如部署速率很高、抢占频繁的场景。通过创新的重调度策略，字节跳动希望处理好「维持调度性能」与「提升调度质量」之间的微妙平衡。总体目标不仅是保持当前的调度吞吐，还要显著提升调度质量。

此外，字节跳动高度重视生态建设，将努力确保 Gödel Scheduler 与各类业务应用中主流系统与框架的兼容性。这项工作包括与知名的大数据、机器学习框架集成，并配套提供实用示例与完整文档。

为了让社区保持参与和了解进展，Gödel Scheduler 的详细路线图会系统地整理并发布在 Gödel Scheduler 仓库上。这为感兴趣的人提供了跟踪进展、贡献代码、成为活跃参与者的机会。

Gödel Scheduler 虽然已经在字节跳动内部经历了多轮迭代、在各种场景下经过严格测试并证明了有效性，但字节跳动也承认，在通用性和标准化方面仍有相当大的提升空间。字节跳动热情邀请并鼓励社区成员参与到 Gödel Scheduler 的开发中来，相信协作能带来更大的改进与创新。

Gödel Scheduler 项目仓库：<https://github.com/kubewharf/godel-scheduler>

---

## 总结

- **问题不是「调度器慢」，而是「两套池子」**：在线与离线分池导致了跨池借资源的运维成本，也封死了提升利用率的空间。统一调度的收益首先来自资源池化，其次才是调度器本身的性能。
- **性能有两条路径，且量级不同**：在原生调度器上做数据结构、缓存、剪枝的优化，拿到 30 倍（10 → 300 pods/s）；而换架构、做多分片乐观并发，才拿到单分片 2000+、多分片 5000+ pods/s。前者是工程优化，后者是架构换代。
- **三个组件的职责切得很干净**：Dispatcher 决定「谁先调、去哪调、看哪些节点」，Scheduler 只做决策不执行，Binder 负责冲突消解、抢占落地与绑定。有状态的部分（冲突、绑定）集中在单实例，无状态的计算（匹配打分）水平扩展——这就是分片可行的前提。
- **两层抽象是承载批式语义的关键**：Unit（一组 Pod）与 Pod 两级框架，让 Job 级语义（gang scheduling、Job 级亲和性）不必挤进 Pod 级 API，也让同构调度单元可以复用打分结果。
- **代价要看清**：原文明确承认框架接口与 K8s Scheduler 不完全一致，作为替代品意味着插件不能原样平移；同时通用性与标准化仍是短板，路线图里也把生态集成列为重点。评估是否采用时，先确认自己的插件清单能否重写。
