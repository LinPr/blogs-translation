# Kubernetes v1.32：Memory Manager 正式 GA

> 原文标题：Kubernetes v1.32: Memory Manager Goes GA
> 原文链接：https://kubernetes.io/blog/2024/12/13/memory-manager-goes-ga/
> 发布日期：2024-12-13
> 原文作者：Talor Itzhak (Red Hat)

---

## 核心要点

- memory manager 随 Kubernetes **1.32 毕业为 GA**，自 v1.22 进入 Beta 以来已稳定运行十多个版本，是 [CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) 的补充能力。
- 它在 kubelet 的工作负载准入流程中提供 **topology hint**，为 `Guaranteed` QoS 的 Pod 实现独占内存分配与 NUMA 对齐。
- Beta 到 GA 之间的改动以**修 bug、内部重构、可观测性**为主，不是新功能堆叠。
- 新增两个指标：`memory_manager_pinning_requests_total`（Pod 要求 pin 内存页的次数）与 `memory_manager_pinning_errors_total`（要求 pin 但分配失败的次数）。
- GA 前的关键加固点：kubelet 在**重启或 reboot 之后不保证 Pod 的准入顺序**，某些边缘场景会导致 memory manager 拒绝 Pod，极端情况下让 kubelet 启动失败；GA 版本为此补上了校验与算法细化。
- 下一步是把 memory manager 扩展到 **Windows**（PR [#128560](https://github.com/kubernetes/kubernetes/pull/128560)），让 Windows 上也能做 CPU 与内存亲和性。

## 导读

memory manager 解决的是一个很具体的问题：当某个 Pod 需要独占内存、并且要求内存与 CPU 落在同一个 NUMA 节点上时，谁来保证这件事真的做到了。这篇文章宣布它在 v1.32 毕业为 GA，并说明从 Beta 到 GA 之间实际改了什么——大部分是可靠性加固和可观测性，而不是新接口。结论是这个特性已经可以放心依赖，但也提醒了一个容易被忽略的边界：kubelet 重启后不保证 Pod 的准入顺序，这个顺序问题曾是它最脆弱的环节。读完你能判断自己的场景该不该开它、以及该用哪两个指标来验证它是否真的在工作。

---

随着 Kubernetes 1.32 发布，memory manager 正式毕业为普遍可用（GA），这标志着在为容器化应用实现高效、可预测的内存分配这条路上迈出了一个重要里程碑。自 Kubernetes v1.22 毕业为 beta 以来，memory manager 已经证明自己可靠、稳定，并且是 [CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) 的良好补充特性。

作为 kubelet 工作负载准入流程的一部分，memory manager 提供 topology hint 来优化内存分配与对齐。这让用户可以为 [Guaranteed](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#guaranteed) QoS 类的 Pod 分配独占内存。关于这个流程的更多细节，可以看 memory manager 进入 beta 时的那篇[博客](https://kubernetes.io/blog/2021/08/11/kubernetes-1-22-feature-memory-manager-moves-to-beta/)。

自 Beta 以来引入的大多数变化是 bug 修复、内部重构与可观测性改进，例如指标与更好的日志。

下图示意 memory manager 在 kubelet 准入流程中的位置：

![memory manager 与 CPU manager 一样以 hint provider 身份参与：它给出内存侧的 topology hint，由 Topology Manager 汇总裁决是否对齐，最终由 kubelet 按裁决结果 pin 内存页。](/images/posts/kubernetes/614-memory-manager-goes-ga/01-admission-path.svg)

## 可观测性改进

作为提升 memory manager 可观测性工作的一部分，新增了一些指标，用于提供内存分配模式的统计信息。

- **memory\_manager\_pinning\_requests\_total**——统计 Pod 规格要求 memory manager pin 内存页的次数。
- **memory\_manager\_pinning\_errors\_total**——统计 Pod 规格要求 memory manager pin 内存页、但分配失败的次数。

> 💡 **译注**：这两个指标要成对看。`pinning_requests_total` 上升说明有工作负载真的在走独占内存路径——如果它一直是 0，那要么没有 `Guaranteed` Pod、要么 memory manager 的策略是 `None`，你的「NUMA 对齐」其实没有生效。而 `pinning_errors_total` 一旦非零，就意味着有 Pod 本该被 pin 内存却失败了；这类失败在 Beta 时期往往只表现为 Pod 卡在准入阶段或 kubelet 日志里一句不显眼的错误，现在有了计数器才可能做告警。换句话说，这两个指标的作用不是「监控内存用量」，而是「确认这套拓扑保证到底有没有在工作」。

## 提升 memory manager 的可靠性与一致性

kubelet 在重启或 reboot 之后准入 Pod 时，并不保证 Pod 的顺序。

在某些边缘场景下，这种行为可能导致 memory manager 拒绝部分 Pod；在更极端的情况下，还可能让 kubelet 在重启时失败。

此前，beta 实现缺少某些校验与逻辑来防止这些问题。

为了让 memory manager 达到普遍可用（GA）所需的稳定程度，我们对算法做了一些小但关键的细化，提升了它的健壮性与对边缘场景的处理能力。

## 未来发展

Topology Manager 整体、以及 memory manager 具体而言，未来还有更多事情要做。

值得一提的是，目前正在进行中的工作是把 [memory manager 的支持扩展到 Windows](https://github.com/kubernetes/kubernetes/pull/128560)，让 Windows 操作系统上也能实现 CPU 与内存亲和性。

## 参与进来

这个特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 社区驱动。请加入我们，与社区建立联系，并围绕上述特性及更多话题分享你的想法与反馈。我们期待听到你的声音！

---

## 总结

- **GA 意味着可以依赖，但不意味着默认开启**：memory manager 需要在 kubelet 上配置 memory manager 策略（如 `Static`）才会生效；不配置时它不参与决策，`pinning_requests_total` 也会一直是 0。
- **它只对 `Guaranteed` QoS 的 Pod 有意义**：`Burstable` / `BestEffort` Pod 不进入这条路径，因此想拿到独占内存与 NUMA 对齐，先把 Pod 的 requests 与 limits 设成相等。
- **Beta → GA 的实质是「边缘场景加固」**：kubelet 重启后不保证准入顺序，这个顺序不确定性会与内存 pin 状态冲突；GA 版本补的校验针对的正是「重启后状态重建」这类最难在测试里覆盖的路径。
- **可观测性是这次最实用的增量**：`memory_manager_pinning_requests_total` 用来验证策略真的生效，`memory_manager_pinning_errors_total` 用来发现 pin 失败；后者非零就说明有 Pod 的拓扑保证没兑现。
- **与 CPU Manager、Topology Manager 是一条链上的三个环节**：CPU Manager 管 CPU 独占、memory manager 管内存独占、Topology Manager 汇总两边的 hint 决定是否对齐；三者策略不一致时，hint 冲突会导致 Pod 被拒绝而不是被「尽力对齐」。
- **Windows 是下一个缺口**：v1.32 的这套保证只覆盖 Linux 节点，把 memory manager 扩展到 Windows（PR #128560）仍在推进，Windows 节点上的 CPU 与内存亲和性暂时不要按同一套前提规划。
