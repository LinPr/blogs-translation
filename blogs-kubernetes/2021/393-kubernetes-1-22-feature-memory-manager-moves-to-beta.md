# Kubernetes Memory Manager 晋级 beta

> 原文标题：Kubernetes Memory Manager moves to beta
> 原文链接：https://kubernetes.io/blog/2021/08/11/kubernetes-1-22-feature-memory-manager-moves-to-beta/
> 发布日期：2021-08-11
> 原文作者：Artyom Lukianov、Cezary Zukowski

---

## 核心要点

- Kubernetes 1.22 把 kubelet 的 **Memory Manager** 从 alpha 提升到 **beta**，为 `Guaranteed` QoS 类的 pod 提供内存（含 hugepages）的 NUMA 亲和分配保证。
- 它补齐了 Topology Manager 生态里最后一块拼图：在此之前 kubelet 已能对齐 **CPU 与 PCI 设备**，但内存只能靠内核 best-effort，没有放置保证。
- 启用方式是给 kubelet 设 `--memory-manager-policy=Static` 与 `--reserved-memory="<numaNodeID>:<resourceName>=<quantity>"`；默认策略 `None` 什么都不做。
- `--reserved-memory` 有两条硬性约束：`memory` 的保留量必须 **大于 0**，且必须等于该资源的 **NodeAllocatable**（`kube-reserved + system-reserved + eviction-hard`）。
- 已知限制有三个：**单 NUMA 节点与跨 NUMA 节点分配不能共存**、**只对 Guaranteed pod 生效**、**没有内存碎片整理机制**。
- beta 之后的方向是让算法感知 NUMA 距离、并推动 kube-scheduler 具备拓扑感知能力以减少准入失败。

## 导读

NUMA 机器上，CPU 访问远端内存的延迟惩罚是实打实的，所以高性能工作负载需要把 CPU、设备和内存放在同一个 NUMA 节点上。Kubernetes 逐步补齐这套能力：先是 CPU Manager，再是 Device Manager，1.22 轮到 Memory Manager 晋级 beta。这篇文章按「为什么需要 → 内部怎么工作（准入阶段 + Pod 创建阶段的两段式流程）→ 怎么配 → 有哪些限制 → 下一步做什么」展开，还给了跨 NUMA 分配导致 OOM 的具体数字例子。要调 `--reserved-memory` 的人，务必重点看那两条硬性规则，配错会直接让 kubelet 起不来。

---

这篇博文解释了 *Memory manager*（内存管理器）的一些内部机制，它是 Kubernetes 1.22 的 beta 特性。在 Kubernetes 中，Memory Manager 是 [kubelet](https://kubernetes.io/docs/concepts/overview/components/#kubelet) 的一个子组件。内存管理器为 `Guaranteed` [QoS 类](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/#qos-classes)的 pod 提供有保证的内存（以及 hugepages）分配。

这篇博文涵盖：

1. [为什么需要它？](#为什么需要它)
2. [**MemoryManager** 内部工作机制的细节](#它是如何工作的)
3. [**MemoryManager** 当前的限制](#当前限制)
4. [**MemoryManager** 的未来工作](#memory-manager-的未来工作)

## 为什么需要它？

有些 Kubernetes 工作负载运行在具备[非统一内存访问](https://en.wikipedia.org/wiki/Non-uniform_memory_access)（NUMA）的节点上。假设你的集群里有 NUMA 节点，那么你会知道：当计算资源需要访问位于不同 NUMA 局域（locality）上的内存时，存在额外延迟的可能。

为了让工作负载获得最佳性能与延迟，容器的 CPU、外设和内存都应该对齐到同一个 NUMA 局域。在 Kubernetes v1.22 之前，kubelet 已经提供了一组管理器来对齐 CPU 和 PCI 设备，但你没有办法对齐内存。Linux 内核能够尽力尝试从容器执行所在的同一个 NUMA 节点为任务分配内存，但对这种放置没有任何保证。

> 💡 **译注**：为什么「尽力」不够？因为内核的 NUMA 亲和策略是软的——分配器在本地空闲内存不足时会静默回退到远端节点，而应用完全感知不到这次回退，只会看到延迟莫名升高。对延迟敏感的服务来说，这种「偶发劣化、无告警、难复现」比明确的失败更难排查。Memory Manager 的价值就在于把这条软策略变成准入时的硬约束：宁可在调度阶段失败，也不让 pod 带着不确定的内存放置跑起来。

## 它是如何工作的？

Memory Manager 主要做两件事：

- 向 Topology Manager 提供拓扑提示（topology hint）
- 为容器分配内存并更新状态

下面是在 kubelet 之下 Memory Manager 的整体执行序列。

在准入（Admission）阶段：

1. 首次处理一个新 pod 时，kubelet 调用 TopologyManager 的 `Admit()` 方法。
2. Topology Manager 会向每个 hint provider 调用 `GetTopologyHints()`，其中就包括 Memory Manager。
3. Memory Manager 计算出 pod 内每个容器所有可能的 NUMA 节点组合，并把提示返回给 Topology Manager。
4. Topology Manager 会向每个 hint provider（包括 Memory Manager）调用 `Allocate()`。
5. Memory Manager 根据 Topology Manager 选定的 hint，在状态中分配内存。

在 Pod 创建阶段：

1. kubelet 调用 `PreCreateContainer()`。
2. 对于每个容器，Memory Manager 查找它为该容器分配内存所在的 NUMA 节点，然后把该信息返回给 kubelet。
3. kubelet 通过 CRI 创建容器，所用的容器 spec 中已经纳入了来自 Memory Manager 的信息。

下图示意了这个两段式流程以及各组件之间的调用关系：

![准入阶段 Memory Manager 只提供 NUMA 提示并记录分配；真正的 NUMA 节点信息在 PreCreateContainer 阶段才回传给 kubelet，由它通过 CRI 传给容器运行时。](/images/posts/kubernetes/393-kubernetes-1-22-feature-memory-manager-moves-to-beta/01-admission-flow.svg)

### 来说说配置

默认情况下，Memory Manager 以 `None` 策略运行，意思是它完全放行、什么都不做。要使用 Memory Manager，你应该为 kubelet 设置两个命令行选项：

- `--memory-manager-policy=Static`
- `--reserved-memory="<numaNodeID>:<resourceName>=<quantity>"`

`--memory-manager-policy` 的取值很直白：`Static`。而决定 `--reserved-memory` 该写什么则需要多想一下。要正确配置它，你应该遵循两条主要规则：

- `memory` 资源的保留量必须大于零。
- 该资源类型的保留量必须等于该资源的 [NodeAllocatable](https://kubernetes.io/docs/tasks/administer-cluster/reserve-compute-resources/#node-allocatable)（`kube-reserved + system-reserved + eviction-hard`）。关于内存保留的更多内容，可以参考 [Reserve Compute Resources for System Daemons](https://kubernetes.io/docs/tasks/administer-cluster/reserve-compute-resources/)。

> 💡 **译注**：为什么必须「恰好等于」NodeAllocatable，而不是「至少等于」？因为 Static 策略把节点的可分配内存按 NUMA 节点切成互不重叠的块，如果保留量小于 NodeAllocatable，剩下的差额仍然会被 kubelet 当作可分配内存参与装箱，于是同一块物理内存在管理器状态里被记了两次；反之如果保留量偏大，则部分内存永远不会被分配，节点容量凭空缩水。这个等式本质上是「管理器的账本必须与 kubelet 的可分配账本严格对齐」的一致性约束。

## 当前限制

1.22 的发布和晋级 beta 带来了增强与修复，但 Memory Manager 仍然有几个限制。

### 单 NUMA 节点分配与跨 NUMA 节点分配

NUMA 节点不能同时存在单 NUMA 节点分配和跨 NUMA 节点分配。当容器的内存被钉在两个或更多 NUMA 节点上时，我们无法知道容器会从哪个 NUMA 节点消耗内存。

1. `container1` 启动在 NUMA 节点 0 上，请求 *5Gi* 内存，但当前只消耗了 *3Gi*。
2. `container2` 的内存请求是 10Gi，没有任何单个 NUMA 节点能满足它。
3. `container2` 从 NUMA 节点 0 消耗了 *3.5Gi* 内存，但一旦 `container1` 需要更多内存，它就拿不到了，内核会以 *OOM* 错误杀掉其中一个容器。

为了防止这类问题，在机器上出现两个「没有单 NUMA 节点分配」的 NUMA 节点之前，Memory Manager 会让 `container2` 的准入失败。

### 只对 Guaranteed pod 生效

Memory Manager 无法为 Burstable pod 保证内存分配，即使该 Burstable pod 设置了相同的内存 limit 与 request 也不行。

假设你有两个 Burstable pod：`pod1` 的容器设置了相同的内存 request 与 limit，`pod2` 的容器只设置了内存 request。你想为 `pod1` 保证内存分配。但对 Linux 内核来说，两个 pod 中的进程具有相同的 *OOM score*，一旦内核发现内存不足，它可能杀掉属于 `pod1` 的进程。

> 💡 **译注**：这里的根因是 QoS 类决定的是 `oom_score_adj`，而不是内存放置。Guaranteed pod 的 `oom_score_adj` 是 `-997`，Burstable 则按 request 占节点容量的比例取值（通常在 2–999 之间），两者差距巨大；但 Memory Manager 的 Static 策略只处理 Guaranteed，因为只有这类 pod 的 memory request 严格等于 limit，才能推出「这个容器会且只会用这么多内存」的确定结论。Burstable pod 的用量是浮动的，无法静态切块，所以即使 limit 与 request 写成相等，kubelet 也不会把它纳入内存钉扎。

### 内存碎片

Pod 与容器的不断启动、停止会让 NUMA 节点上的内存产生碎片。Memory Manager 的 alpha 实现没有任何平衡 pod、回收碎片（defragment）的机制。

## Memory Manager 的未来工作

我们不想止步于 Memory Manager 的现状，正在寻求改进，包括以下几个方面。

### 让 Memory Manager 的分配算法更聪明

当前算法在计算分配时忽略了 NUMA 节点之间的距离。如果无法做到同节点放置，我们仍然可以通过修改 Memory Manager、让它在跨节点分配时优先选择最近的 NUMA 节点，来提供比当前实现更好的性能。

### 减少准入错误

默认的 Kubernetes 调度器并不知道节点的 NUMA 拓扑，这可能是 pod 启动过程中大量准入错误的原因之一。我们希望能提出一个 KEP（Kubernetes Enhancement Proposal）来覆盖这一领域的改进。可以关注 [kube-scheduler 中的拓扑感知调度插件](https://github.com/kubernetes/enhancements/issues/2044) 了解这个想法的最新进展。

> 💡 **译注**：这条限制揭示了一个层次错位的问题：调度器按「整节点容量」装箱，而 Memory Manager 按「NUMA 节点容量」准入。调度器认为节点还剩 12Gi 于是把 pod 排上去，但 Memory Manager 一看没有单个 NUMA 节点能腾出 10Gi，直接拒绝准入——pod 被反复调度又被反复拒绝，最终在事件里表现为莫名的启动失败。真正的解法是让调度器也理解 NUMA 拓扑（即 KEP-2044），而不是只在 kubelet 侧加固。

## 结论

随着 Memory Manager 在 1.22 晋级 beta，我们鼓励大家都来试一试，并期待你的任何反馈。虽然仍有若干限制，但我们已经规划了一组增强来解决它们，并期待在后续版本中带来更多新特性。
如果你有额外的增强想法，或者希望某些特性被实现，请告诉我们。团队始终欢迎改进和完善 Memory Manager 的建议。
希望这篇博文对你有所启发和帮助！如果你有任何问题或意见，请告诉我们。

你可以通过以下方式联系我们：

- Slack 中的 Kubernetes [#sig-node](https://kubernetes.slack.com/messages/sig-node) 频道（如果需要邀请，请访问 <https://slack.k8s.io/>）
- SIG Node 邮件列表，[kubernetes-sig-node@googlegroups.com](https://groups.google.com/g/kubernetes-sig-node)

---

## 总结

- **解决的问题**：为 `Guaranteed` pod 提供内存与 hugepages 的 NUMA 亲和保证，把内核的 best-effort 变成准入期的硬约束，补齐 Topology Manager 中 CPU / 设备 / 内存三者对齐的最后一环。
- **两段式流程**：准入阶段通过 `GetTopologyHints()` / `Allocate()` 参与拓扑决策并记账；Pod 创建阶段通过 `PreCreateContainer()` 把选定的 NUMA 节点回传给 kubelet，再由 CRI 传给运行时。
- **配置要点**：`--memory-manager-policy=Static` 打开功能，`--reserved-memory` 必须满足「memory 保留量 > 0」且「等于 NodeAllocatable」两条规则，否则账本与实际可分配量会对不上。
- **三条硬限制**：单/跨 NUMA 分配互斥（跨节点分配会被拒绝准入）、只覆盖 Guaranteed pod（Burstable 无效，哪怕 limit=request）、无碎片整理。
- **典型故障模式**：跨 NUMA 的 10Gi 容器与单 NUMA 的 5Gi 容器共享同一节点时，看似配额够用，实际会在压力下被内核 OOM 杀掉——这正是 Memory Manager 宁愿拒绝准入也要阻止的场景。
- **一句话概括**：Memory Manager beta 让「内存放对 NUMA 节点」从运气变成了 kubelet 能保证的事，代价是更严格的配置约束和更挑剔的准入。
