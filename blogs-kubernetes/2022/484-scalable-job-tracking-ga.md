# Kubernetes 1.26：Job 跟踪机制正式可用，支撑大规模并行批处理负载

> 原文标题：Kubernetes 1.26: Job Tracking, to Support Massively Parallel Batch Workloads, Is Generally Available
> 原文链接：https://kubernetes.io/blog/2022/12/29/scalable-job-tracking-ga/
> 发布日期：2022-12-29
> 原文作者：Aldo Culquicondor (Google)

---

## 核心要点

- Kubernetes 1.26 的 Job controller 用 finalizer 取代「靠 Pod 对象存活来计数」的旧逻辑，成为默认实现，可可靠跟踪最高 **10 万个并发 Pod** 的 Job。
- 官方推荐大规模 Job 使用 Indexed completion mode，控制面能用更少的 API 调用跟踪进度。
- 新实现采用三段式记账：先把终止 Pod 的 UID 写入 `.status.uncountedTerminatedPods`，再摘掉 Pod 上的 finalizer，最后原子地清空 UID 列表并累加 `succeeded` / `failed`。
- 该特性自 1.22 起开发，1.23 / 1.24 因 finalizer 卡死缺陷（[#108645](https://github.com/kubernetes/kubernetes/issues/108645) 等）**默认关闭**，1.25 重新启用，1.26 转 Stable。
- 注解 `batch.kubernetes.io/job-tracking` 在 1.26 弃用，1.27 起控制面不再添加、旧实现被移除：升级前需确认没有缺该注解的旧 Job。

## 导读

这篇公告解决的是一个很具体的老问题：Job controller 过去靠「Pod 还在不在 API 里」判断进度，而 Pod 会被 GC、被抢占、被驱逐、被人删掉，于是大规模 Job 的计数就会丢账。新实现把「计数」建立在 finalizer 与 `.status` 记账之上，让每个终止 Pod 在被回收前一定被记到账上。文章一半是使用与迁移指南（哪个版本开哪个门控、升级到 1.27 前要检查什么），一半是把三段式记账这个不那么直观的设计讲清楚。如果你在跑 HPC、AI/ML 或任何上千 Pod 的批处理，这篇是必读。

---

Kubernetes 1.26 版本包含 [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) controller 的稳定实现，它能够可靠地跟踪大量高并行度的 Job。[SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 与 [WG Batch](https://github.com/kubernetes/community/tree/master/wg-batch) 从 Kubernetes 1.22 起就在推进这项基础性改进。经过多轮迭代与规模验证，它现在是 Job controller 的默认实现。

配合 Indexed [completion mode](https://kubernetes.io/docs/concepts/workloads/controllers/job/#completion-mode)，Job controller 能够处理大规模并行批处理 Job，支持最多 10 万个并发 Pod。

新实现还让 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 的开发成为可能，后者在 1.26 版本中处于 Beta。

## 我该如何使用这个特性？

要使用带 finalizer 的 Job 跟踪，请升级到 Kubernetes 1.25 或更新版本，然后创建新的 Job。如果你有能力启用 `JobTrackingWithFinalizers` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)，也可以在 v1.23 和 v1.24 上使用该特性。

如果你的集群运行 Kubernetes 1.26，带 finalizer 的 Job 跟踪就是稳定特性。在 v1.25 上它位于该特性门控之后，集群管理员可能已显式禁用它——例如你所在的环境有不使用 Beta 特性的政策。

升级之前创建的 Job 仍会用旧行为跟踪。这是为了避免追溯性地给正在运行的 Pod 添加 finalizer，那可能引入竞态条件。

为了在大规模 Job 上取得最佳性能，Kubernetes 项目推荐使用 [Indexed completion mode](https://kubernetes.io/docs/concepts/workloads/controllers/job/#completion-mode)。在该模式下，控制面能用更少的 API 调用跟踪 Job 进度。

如果你是批处理、[HPC](https://en.wikipedia.org/wiki/High-performance_computing)、[AI](https://en.wikipedia.org/wiki/Artificial_intelligence)、[ML](https://en.wikipedia.org/wiki/Machine_learning) 或相关负载的 operator 开发者，我们鼓励你使用 Job API，把精确的进度跟踪委托给 Kubernetes。如果 Job API 缺少某些东西，迫使你去直接管理裸 Pod，[Working Group Batch](https://github.com/kubernetes/community/tree/master/wg-batch) 欢迎你的反馈与贡献。

### 弃用说明

在该特性的开发过程中，控制面会给「在特性启用期间创建」的 Job 添加注解 [`batch.kubernetes.io/job-tracking`](https://kubernetes.io/docs/reference/labels-annotations-taints/#batch-kubernetes-io-job-tracking)。这让旧 Job 能安全过渡，但它从来不是为了长期保留而设计的。

在 1.26 版本中，我们弃用了注解 `batch.kubernetes.io/job-tracking`，控制面将在 Kubernetes 1.27 停止添加它。与此同时，我们会移除旧的 Job 跟踪实现。结果就是，Job controller 将通过 finalizer 跟踪所有 Job，并忽略没有上述 finalizer 的 Pod。

在把集群升级到 1.27 之前，我们建议你确认没有缺少该注解的运行中 Job，或者等这些 Job 完成。否则，你可能会看到控制面重新创建部分 Pod。我们预期这不会影响任何用户，因为该特性自 Kubernetes 1.25 起默认启用，留出了足够的缓冲时间让旧 Job 完成。

## 新实现解决了什么问题？

一般来说，Kubernetes 的工作负载控制器（如 ReplicaSet 或 StatefulSet）依赖 API 中 Pod 或其他对象的存在来判断工作负载状态、以及是否需要补充副本。例如，如果某个属于 ReplicaSet 的 Pod 终止或不再存在，ReplicaSet controller 需要创建一个替代 Pod，以满足期望的副本数（`.spec.replicas`）。

自诞生以来，Job controller 同样依赖 API 中 Pod 的存在来跟踪 Job 状态。Job 有[完成](https://kubernetes.io/docs/concepts/workloads/controllers/job/#completion-mode)与[失败处理](https://kubernetes.io/docs/concepts/workloads/controllers/job/#handling-pod-and-container-failures)策略，需要已结束 Pod 的最终状态来确定「是创建替代 Pod，还是把 Job 标记为完成或失败」。因此，Job controller 依赖 Pod（包括已终止的 Pod）留在 API 中，才能持续跟踪状态。

这种依赖让 Job 状态跟踪变得不可靠，因为 Pod 可能因多种原因从 API 中删除：

- 节点宕机时，垃圾回收器清理孤儿 Pod。
- 已终止 Pod 数量达到阈值时，垃圾回收器清理它们。
- Kubernetes 调度器为腾出位置给更高优先级 Pod 而抢占某个 Pod。
- taint manager 驱逐不容忍 `NoExecute` 污点的 Pod。
- Kubernetes 之外的控制器、或者人，删除 Pod。

### 新实现

当控制器需要在对象被移除之前对它执行动作时，应该给它管理的对象添加 [finalizer](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/)。finalizer 会阻止对象在 finalizer 被移除之前从 API 中删除。控制器完成清理、并把被删除对象计入账目之后，就可以摘掉对象上的 finalizer，控制面随后把该对象从 API 中删除。

新的 Job controller 正是这么做的：创建 Pod 时添加 finalizer，Pod 终止且已被计入 Job 状态后再移除 finalizer。不过事情并没有这么简单。

主要挑战在于至少涉及两个对象：Pod 和 Job。finalizer 存在 Pod 对象上，而记账发生在 Job 对象上。没有机制可以「原子地」同时摘掉 Pod 上的 finalizer 并更新 Job 状态里的计数器。此外，同一时刻可能有不止一个已终止的 Pod。

为解决这个问题，我们实现了分三段的方法，每一段对应一次 API 调用。

1. 对每个已终止 Pod，把该 Pod 的唯一 ID（UID）加入存放在所属 Job `.status` 里的短生命周期列表（[.status.uncountedTerminatedPods](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/job-v1/#JobStatus)）。
2. 从这些 Pod 上移除 finalizer。
3. 原子地执行以下操作：
   - 从短生命周期列表中移除 UID
   - 递增 Job `status` 中总的 `succeeded` 与 `failed` 计数器

额外的复杂性来自：Job controller 可能乱序收到第 1 步和第 2 步 API 变更的结果。我们通过为「已移除的 finalizer」增加一个内存缓存来解决这个问题。

下图是这三段记账的顺序——注意第 3 步内部是原子的，但第 1、2 步与它之间不是：

![三段式记账：先在 Job.status 里登记已终止 Pod 的 UID，再摘 Pod 上的 finalizer，最后原子地把 UID 兑换成成功/失败计数。](/images/posts/kubernetes/484-scalable-job-tracking-ga/01-three-stage.svg)

即便如此，在 Beta 阶段我们仍遇到一些问题，在某些条件下会让部分 Pod 卡在带 finalizer 的状态（[#108645](https://github.com/kubernetes/kubernetes/issues/108645)、[#109485](https://github.com/kubernetes/kubernetes/issues/109485)、[#111646](https://github.com/kubernetes/kubernetes/pull/111646)）。因此我们决定在 1.23 和 1.24 版本中把该特性门控改为默认禁用。

问题解决后，我们在 1.25 版本中重新启用了该特性。自那时起，我们收到了来自客户的报告：他们在集群中通过 Job API 同时运行了数万个 Pod。看到这样的成功，我们决定在 1.26 中把该特性转为稳定，这也是我们长期承诺的一部分——让 Job API 成为在 Kubernetes 集群中运行大规模批处理 Job 的最佳方式。

下图对比两种跟踪思路的核心差异：

![旧实现把「状态」寄托在 Pod 对象是否仍在 API 中，新实现则把状态沉淀到 Job 的计数器里，Pod 只是待结算的凭据。](/images/posts/kubernetes/484-scalable-job-tracking-ga/02-tracking-compare.svg)

要了解该特性的更多信息，可以阅读 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/2307-job-tracking-without-lingering-pods)。

> 💡 **译注**：为什么非要绕这么一圈，而不是「Pod 终止时直接给 Job 计数」？因为 Kubernetes 的 API 没有跨对象事务：你无法用一次写操作同时修改 Pod 和 Job。而「先摘 finalizer」是危险的顺序——一旦 Pod 被回收、而计数还没落账，这条记录就永久丢失了。所以必须先「登记凭据」（第 1 步）、再「释放对象」（第 2 步）、最后「结算」（第 3 步）。这套「write-ahead」的思路和数据库的 WAL 是同一个道理：先持久化意图，再做不可逆的动作。也正因为顺序敏感，第 1、2 步的返回可能乱序到达，才需要那个「已移除 finalizer」的内存缓存来兜底。

## 致谢

与任何 Kubernetes 特性一样，有很多人参与了这项工作，从测试、报缺陷到审查代码。

谨代表 SIG Apps，特别感谢 Jordan Liggitt（Google）帮助我调试和构思了不止一个竞态条件的解决方案，也感谢 Maciej Szulik（Red Hat）细致入微的审查。

---

## 总结

- **默认已生效**：1.26 起无需开门控，新建 Job 自动使用 finalizer 跟踪；1.25 上则取决于集群是否禁用了 Beta 特性。
- **旧 Job 不受影响**：升级前创建的 Job 继续走旧行为，避免给运行中 Pod 追溯添加 finalizer 引发竞态；但升级到 1.27 前要确认它们已完成。
- **规模上限来自实现方式**：Indexed completion mode + finalizer 跟踪，官方给出的数字是 10 万并发 Pod。
- **三段式记账是关键设计**：登记 UID → 摘 finalizer → 原子结算，顺序不可颠倒；乱序返回靠内存缓存兜底。
- **踩过的坑值得记住**：1.23 / 1.24 因 finalizer 卡死被默认关闭，说明「跨对象状态机」的边界条件极难一次写对。
- **对 operator 作者的建议**：别再自己管理裸 Pod，把进度语义交给 Job API，缺什么就去 WG Batch 提。
