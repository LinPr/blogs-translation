# Kubernetes v1.26：CPU Manager 正式可用（GA）

> 原文标题：Kubernetes v1.26: CPUManager goes GA
> 原文链接：https://kubernetes.io/blog/2022/12/27/cpumanager-ga/
> 发布日期：2022-12-27
> 原文作者：Francesco Romani (Red Hat)

---

## 核心要点

- CPU Manager 自 Kubernetes v1.10 进入 Beta、在 v1.26 转为 Stable，核心分配算法与组件本身一并 GA。
- 它解决的是「独占核」：在 `static` 策略下，Guaranteed QoS 且每容器请求整数个 vCPU 的 Pod 能拿到不被他人共用的 cpuset。
- v1.26 提供三个 `static` 策略选项：`full-pcpus-only`、`distribute-cpus-across-numa`、`align-by-socket`，均可单独启用或禁用。
- Beta 期间累积的三项用户可见改进：显式预留 CPU、通过 PodResources API 上报独占分配的 CPU、去掉不必要的 sysfs 写入以优化系统资源使用。
- 每个策略选项今后走**独立的**毕业流程，不再绑定 CPU Manager 本体；社区正在讨论把 CPU Manager 与其他资源管理器拆成可插拔的 kubelet 插件。

## 导读

这是一篇「毕业声明 + 现状盘点」型短文：CPU Manager 这个 kubelet 子系统在 v1.26 拿到了 GA 徽章，但它早就不是新鲜事物——自 v1.10 Beta 起它一直在为性能敏感、低延迟的负载分配独占 CPU。值得读的地方在于它解释了为什么是「GA 组件 + 实验性选项」这种双重状态：与其不断新增策略，社区选择把 `static` 策略的行为拆成一个个可独立演进的开关注选项。读完你会知道三个选项各自改变什么、它们与 NUMA / socket 拓扑的关系，以及 CPU Manager 下一步要往哪走。

---

CPU Manager 是 kubelet（Kubernetes 的节点代理）的一部分，它让用户能够为容器分配独占的 CPU。自 Kubernetes v1.10 [转入 Beta](https://kubernetes.io/blog/2018/07/24/feature-highlight-cpu-manager/) 以来，CPU Manager 证明了自己足够可靠，也确实履行了为容器分配独占 CPU 的职责，采用率稳步上升，使它成为性能关键型与低延迟场景的标配组件。随着时间推移，大部分改动都是缺陷修复或内部重构，其中以下几项是用户可见的、值得注意的变化：

- [支持显式预留 CPU](https://github.com/Kubernetes/Kubernetes/pull/83592)：此前已经可以为系统资源（包括 kubelet 自身）请求预留一定数量的 CPU，这些 CPU 不会被用于独占分配；现在还可以显式指定预留**哪些** CPU，而不是让 kubelet 自动挑选。
- [向容器上报独占分配的 CPU](https://github.com/Kubernetes/Kubernetes/pull/97415)：做法与设备上报类似，通过 kubelet 本地的 [PodResources API](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#monitoring-device-plugin-resources) 暴露。
- [优化系统资源的使用](https://github.com/Kubernetes/Kubernetes/pull/101771)：消除了不必要的 sysfs 变更。

CPU Manager 已经走到了「拿来就能用」的程度，因此在 Kubernetes v1.26 中它转为正式可用（GA）。

## CPU Manager 的可定制选项

CPU Manager 支持两种运行模式，通过它的**策略**（policy）来配置。使用 `none` 策略时，CPU Manager 为容器分配 CPU 不施加任何特定约束，只遵循 Pod spec 中（可选的）配额。使用 `static` 策略时，只要 Pod 处于 Guaranteed QoS 级别，且该 Pod 中每个容器都请求整数个 vCPU 核心，CPU Manager 就会独占式地分配 CPU。独占分配意味着其他容器（无论来自同一个 Pod 还是不同 Pod）都不会被调度到那些 CPU 上。

这套简单的运行模型很好地服务了用户群体，但随着 CPU Manager 越来越成熟，用户开始关注更精细的用例，以及如何更好地支持它们。

社区没有选择新增更多策略，而是意识到几乎所有新用例都只是 `static` 策略所启用行为的某种变体。于是决定[为 `static` 策略的行为增加调节选项](https://github.com/Kubernetes/enhancements/tree/master/keps/sig-node/2625-cpumanager-policies-thread-placement#proposed-change)。与 Kubernetes 的其他特性一样，这些选项有各自的成熟度；为了被接受，每个新选项在被禁用时必须提供向后兼容的行为，并且必须说明它们之间如何交互（如果确实会交互的话）。

下图是两种策略的分界线——独占分配的关键前提只有两个：Guaranteed QoS 与整数核请求：

![none 与 static 两种策略的差异：只有在 static 策略下、且满足 Guaranteed QoS 与整数 vCPU 请求时，容器才会拿到独占 cpuset。](/images/posts/kubernetes/483-cpumanager-ga/01-policies.svg)

这使得 Kubernetes 项目能够把 CPU Manager 核心组件与核心 CPU 分配算法转为 GA，同时在该领域开启新一轮实验。在 Kubernetes v1.26 中，CPU Manager 支持[三个不同的策略选项](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#static-policy-options)：

`full-pcpus-only`
:   把 CPU Manager 的核心分配算法限制为只分配完整的物理核，从而减少那些允许共享核心的硬件技术带来的「吵闹邻居」问题。

`distribute-cpus-across-numa`
:   让 CPU Manager 把 CPU 均匀分布到多个 NUMA 节点上，适用于需要不止一个 NUMA 节点才能满足分配的场景。

`align-by-socket`
:   改变 CPU Manager 为容器分配 CPU 的方式：以 socket 边界（而不是 NUMA 节点边界）作为 CPU 的对齐单位。

> 💡 **译注**：为什么是「选项」而不是「新策略」？因为策略是互斥的枚举，一旦新增 `static` 的变体就等于把组合爆炸塞给用户；而选项之间可以叠加，每个选项还能按自己的节奏从 Alpha 走到 Stable，出问题时单独关掉即可。代价是选项之间的交互需要显式定义——这正是 KEP 2625 要求「每个选项必须说明如何与其他选项交互」的原因。另外注意 `full-pcpus-only` 针对的是超线程：若只按逻辑 CPU 分配，一个容器和邻居可能落在同一个物理核的两个 SMT 线程上，共享执行单元与缓存，延迟抖动就是这么来的。

## 后续发展

在 CPU Manager 主体特性毕业之后，每个已有的策略选项将各自走自己的毕业流程，独立于 CPU Manager，也独立于其他选项。这里仍有空间加入新选项，但同时也有一种日益增长的需求：希望获得比 CPU Manager 及其策略选项目前所能提供的更大的灵活性。

社区正在讨论把 CPU Manager 以及目前属于 kubelet 可执行文件的其他资源管理器，拆分为可插拔、独立的 kubelet 插件。如果你对这个方向感兴趣，欢迎通过 SIG Node 的沟通渠道（Slack、邮件列表、周会）加入讨论。

## 延伸阅读

请查看[在节点上控制 CPU 管理策略](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/)任务页，了解 CPU Manager 的更多细节，以及它与其他节点级资源管理器之间的关系。

## 参与其中

这个特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 社区推动。欢迎加入我们，与社区建立联系，分享你对上述特性以及更广泛话题的想法和反馈。我们期待你的声音！

---

## 总结

- **GA 的是主体，不是全部**：v1.26 让 CPU Manager 与核心分配算法转正，但三个策略选项（`full-pcpus-only`、`distribute-cpus-across-numa`、`align-by-socket`）各自保留独立成熟度，可以单独开、单独关。
- **独占核有硬前提**：只有 `static` 策略 + Guaranteed QoS + 每容器整数 vCPU 请求三者同时满足，容器才会拿到独占 cpuset；否则退化为普通调度，别指望隔离。
- **超线程是隐性坑**：需要物理核级隔离时开 `full-pcpus-only`，否则两个容器的逻辑 CPU 可能落在同一物理核上。
- **拓扑决定选项选择**：跨 NUMA 的大分配用 `distribute-cpus-across-numa` 摊平，而关心 L3/内存局部性的场景则考虑 `align-by-socket`。
- **演进方向是解耦**：策略选项独立毕业、资源管理器拆成可插拔 kubelet 插件，说明 CPU Manager 的长期形态是「一个薄核心 + 一组可组合选项」。
