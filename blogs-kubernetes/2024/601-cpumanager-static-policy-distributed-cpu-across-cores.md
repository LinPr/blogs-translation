# Kubernetes v1.31：CPUManager static policy 新选项，把 CPU 分散到多个物理核

> 原文标题：Kubernetes v1.31: New Kubernetes CPUManager Static Policy: Distribute CPUs Across Cores
> 原文链接：https://kubernetes.io/blog/2024/08/22/cpumanager-static-policy-distributed-cpu-across-cores/
> 发布日期：2024-08-22
> 原文作者：Jiaxin Shan (Bytedance)

---

## 核心要点

- v1.31 为 [CPUManager static policy](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#static-policy-options) 引入新策略选项 `distribute-cpus-across-cores`，把 CPU 尽量摊到**不同的物理核**上，而非尽量塞进少数几个核。
- 该特性目前处于 **alpha** 且默认隐藏，需要显式打开特性门控并配置策略选项才会生效。
- 默认的紧凑分配能减少跨核通信，但同一物理核上的超线程共享缓存与执行单元，CPU 密集型负载容易出现同核争抢。
- 启用方式：kubelet 先设 `--cpu-manager-policy=static`（或 `cpuManagerPolicy: static`），再加 `--cpu-manager-policy-options distribute-cpus-across-cores=true`。
- 当前限制：不能与 `full-pcpus-only` 或 `distribute-cpus-across-numa` 同时使用，因此与依赖这些选项的负载不兼容。
- 实现层面并非新增分配器，而是在 static policy 内部**重排空闲 CPU 列表的顺序**，让分配时优先取到来自不同物理核的 CPU。

## 导读

CPUManager 的 static policy 一直有个隐含取舍：它倾向把 Pod 申请的 CPU 尽量「紧凑」地打包到最少的物理核上。省跨核通信，但同一颗核上的两个硬件线程会抢 L1/L2 缓存和执行单元，CPU 密集型服务因此拿不到稳定性能。v1.31 给出的新选项 `distribute-cpus-across-cores` 把这套排序反过来：能摊开就摊开。文章讲清了问题、开法，以及 alpha 阶段最现实的约束——它不能和 `full-pcpus-only`、`distribute-cpus-across-numa` 叠加。对在做延迟敏感型工作负载调优的人，这是一条需要知道但还不能无脑上生产的选项。

---

在 Kubernetes v1.31 中，我们很高兴引入 CPU 管理能力的一项重要增强：[CPUManager static policy](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#static-policy-options) 的 `distribute-cpus-across-cores` 选项。该特性目前处于 alpha 阶段并默认隐藏，它标志着一次策略转向——目标是在多核处理器上优化 CPU 利用率并提升系统性能。

## 理解该特性

传统上，Kubernetes 的 CPUManager 倾向于尽可能紧凑地分配 CPU，通常把它们打包到数量最少的物理核上。然而，分配策略是有影响的：同一物理主机上的 CPU 仍然会共享物理核的某些资源，例如缓存和执行单元等。

默认做法虽然能最小化核间通信、在某些场景下是有益的，但也带来了挑战。共享同一物理核的 CPU 可能导致资源争抢，进而造成性能瓶颈，在 CPU 密集型应用中尤其明显。

新的 `distribute-cpus-across-cores` 特性通过改变分配策略来解决这一问题。启用后，该策略选项指示 CPUManager 把 CPU（硬件线程）尽可能分散到更多物理核上。这种分散旨在最小化共享同一物理核的 CPU 之间的争抢，通过为应用提供专属的核资源来提升其性能。

从技术实现上看，在该 static policy 内部，空闲 CPU 列表会按示意图所示的方式重新排序，目标是优先从彼此独立的物理核上分配 CPU。

下图对比两种摊放方式：

![同样的 CPU 请求量，默认策略把硬件线程压进尽量少的物理核（同核争抢缓存与执行单元），新选项则让每个线程尽量落在不同物理核上。](/images/posts/kubernetes/601-cpumanager-static-policy-distributed-cpu-across-cores/01-compact-vs-distribute.svg)

## 启用该特性

要启用该特性，用户首先需要加上 `--cpu-manager-policy=static` 这个 kubelet 参数，或在 KubeletConfiguration 中设置 `cpuManagerPolicy: static` 字段。然后，用户可以在 Kubernetes 配置中为 CPUManager 的策略选项加上 `--cpu-manager-policy-options distribute-cpus-across-cores=true` 或 `distribute-cpus-across-cores=true`。该设置会指示 CPUManager 采用新的分散策略。需要注意的是，该策略选项目前不能与 `full-pcpus-only` 或 `distribute-cpus-across-numa` 选项一起使用。

> 💡 **译注**：为什么实现只是「重排空闲 CPU 列表」就够了？static policy 的分配逻辑本质上是从一个按拓扑顺序排列的空闲 CPU 列表里，按 Pod 的 CPU 请求量顺序取前 N 个。取到哪些 CPU，完全取决于列表里谁排在前面。所以要让「尽量来自不同物理核」成立，不必改分配算法，只要先把列表重排成「跨核优先」的顺序即可——这也是为什么它能以很小的改动进入 alpha。

## 当前限制与未来方向

和任何新特性一样，尤其是 alpha 阶段的特性，它存在限制，也有待改进之处。当前一项重要的限制是：`distribute-cpus-across-cores` 无法与其他可能在 CPU 分配策略上冲突的策略选项组合使用。这一限制会影响它与某些依赖更专门资源管理的工作负载和部署场景的兼容性。

展望未来，我们致力于增强 `distribute-cpus-across-cores` 选项的兼容性与功能。后续更新将聚焦于解决这些兼容性问题，使该策略能够与其他 CPUManager 策略无缝组合。我们的目标是提供一个更灵活、更健壮的 CPU 分配框架，能够适应各类工作负载与性能诉求。

## 结论

在 Kubernetes CPUManager 中引入 `distribute-cpus-across-cores` 策略，是我们在持续改进资源管理、提升应用性能的道路上迈出的一步。通过减少物理核上的争抢，该特性为 CPU 资源分配提供了一种更均衡的方式，对运行异构工作负载的环境尤其有益。我们鼓励 Kubernetes 用户试用这一新特性并提供反馈，这些反馈对塑造它的未来发展方向极为宝贵。

本文旨在清晰解释这一新特性，同时为它当前的阶段和未来的改进设定预期。

## 延伸阅读

请查看 [在节点上控制 CPU 管理策略](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) 任务页面，以进一步了解 CPU Manager，以及它与其他节点级资源管理器之间的关系。

## 参与其中

该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。如果你有兴趣帮助开发该特性、分享反馈，或参与 SIG Node 的其他在研项目，请参加 SIG Node 会议以了解更多细节。

---

## 总结

- **它解决什么**：默认紧凑分配会把同一物理核的多个硬件线程分给同一个 Pod，缓存与执行单元争抢会拖累 CPU 密集型负载；新选项改为跨核摊开。
- **它怎么开**：`--cpu-manager-policy=static` + `--cpu-manager-policy-options distribute-cpus-across-cores=true`，缺一不生效。
- **它现在不能做什么**：alpha 阶段不能与 `full-pcpus-only`、`distribute-cpus-across-numa` 叠加；如果你依赖「整核独占」或「跨 NUMA 均衡」，暂时无法兼得。
- **跟相邻概念的区别**：`full-pcpus-only` 解决的是「别把同一物理核的兄弟线程拆给不同 Pod」，`distribute-cpus-across-numa` 解决的是 NUMA 节点的均衡，而本次选项解决的是**同一 NUMA 内部、物理核之间的分布**。
- **落地建议**：先在 CPU 密集型、延迟敏感的负载上做 A/B 对比，观察同核争抢指标（如 IPC、缓存未命中），不要默认全集群开启。
