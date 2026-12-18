# Kubernetes v1.35：Job 的 managed-by 机制正式 GA

> 原文标题：Kubernetes v1.35: Job Managed By Goes GA
> 原文链接：https://kubernetes.io/blog/2025/12/18/kubernetes-v1-35-job-managedby-for-jobs-goes-ga/
> 发布日期：2025-12-18
> 原文作者：Dejan Zele Pejchev (G-Research)、Michał Woźniak (Google)

---

## 核心要点

- Job 的 `.spec.managedBy` 在 v1.35 晋级 GA，允许把 Job 的 reconcile 完全交给外部控制器。
- 取值语义只有两种：留空或设为 `kubernetes.io/job-controller` 走内置控制器；设为其他任何值，内置 Job controller 就完全跳过该 Job。
- 该字段**不可变**，运行中的 Job 不能从一个控制器转到另一个，这是为了避免产生孤儿 Pod 和资源泄漏。
- 主要驱动力是 MultiKueue 这类多集群分发：管理集群只接 Job、不建 Pod，Worker 集群执行真实 Pod，状态再回传。
- 与「直接关掉 Job controller」相比，`.spec.managedBy` 的价值是**按 Job 粒度**委托，且在被托管控制面（managed control plane）上也能用。
- 生态侧已有 JobSet、Kubeflow Trainer、KubeRay、AppWrapper、Tekton Pipelines 接入该字段。

## 导读

批处理任务跨集群跑的时候有个尴尬问题：管理集群需要接住 Job 对象来跟踪状态，但它不该真的去创建 Pod；而整个关掉内置 Job controller 又不现实——托管控制面根本不让你改 controller manager 参数，而且同一个集群里往往还要跑本地的小 Job。v1.35 GA 的 `.spec.managedBy` 就是为这种「按 Job 委托」而生的：一个字段，声明这个 Job 归谁管。本文讲清两种取值的语义、字段为什么不可变，以及外部控制器必须遵守的一致性约束。

---

在 Kubernetes v1.35 中，通过 `.spec.managedBy` 指定外部 Job 控制器的能力晋级为正式可用（GA）。

该特性允许外部控制器完全承担 Job 的协调（reconciliation）职责，从而支撑多集群分发这类强大的调度模式，例如使用 [MultiKueue](https://kueue.sigs.k8s.io/docs/concepts/multikueue/)。

## 为什么要把 Job 的协调委托出去？

这项特性的主要动机是支持多集群批调度架构，例如 MultiKueue。

MultiKueue 的架构区分一个管理集群（Management Cluster）和一组 Worker 集群：

- **管理集群**负责分发 Job，但不执行它们。它需要接受 Job 对象以跟踪状态，但跳过 Pod 的创建与执行。
- **Worker 集群**接收被分发的 Job，并执行真正的 Pod。
- 用户通常与管理集群交互。由于状态会自动回传，用户无需访问 Worker 集群，就能「实时」观察 Job 的进度。
- 在 Worker 集群中，被分发的 Job 作为普通 Job 运行，由内置 Job controller 管理，不设置 `.spec.managedBy`。

通过使用 `.spec.managedBy`，管理集群上的 MultiKueue controller 可以接管某个 Job 的协调。它把运行在 Worker 集群上的「镜像」Job 的状态复制回管理集群。

为什么不干脆关掉 Job controller？理论上你确实可以通过完全禁用内置 Job controller 来达成目的，但这常常不可行或不切实际，原因有两个：

1. **托管控制面**：在很多云环境中，Kubernetes 控制面是锁死的，用户无法修改 controller manager 的参数。
2. **混合集群角色**：用户常常需要一种「混合」模式——管理集群把一些重负载分发到远端集群，但仍在本地执行较小或与控制面相关的 Job。`.spec.managedBy` 让这种粒度可以按单个 Job 来设定。

![MultiKueue 的委托回路：管理集群里的 Job 被 MultiKueue 接管，Pod 实际在 Worker 集群创建，镜像 Job 的状态再回写到管理集群。](/images/posts/kubernetes/688-kubernetes-v1-35-job-managedby-for-jobs-goes-ga/01-delegation.svg)

## `.spec.managedBy` 如何工作

`.spec.managedBy` 字段指明由哪个控制器负责该 Job，具体有两种运行模式：

- **Standard**：如果未设置，或设为保留值 `kubernetes.io/job-controller`，则由内置 Job controller 照常协调该 Job（标准行为）。
- **Delegation**：如果设为任何其他值，内置 Job controller 会完全跳过该 Job 的协调。

为防止产生孤儿 Pod 或资源泄漏，该字段是不可变的。你无法把一个运行中的 Job 从一个控制器转交给另一个。

如果你打算实现一个外部控制器，请注意你的控制器需要符合 [Job API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/job-v1/) 的定义。为强制保证这种一致性，工作中相当大的一部分是引入详尽的 Job 状态校验规则。更多细节见文末的[如何进一步了解？](#如何进一步了解)一节。

![两种取值的判定边界：保留值走内置控制器，其他任何值都意味着内置控制器退出、由外部控制器负责 status。](/images/posts/kubernetes/688-kubernetes-v1-35-job-managedby-for-jobs-goes-ga/02-modes.svg)

> 💡 **译注**：为什么这个字段必须是不可变的？因为一旦允许换主，两个控制器对同一个 Job 的 `status` 就都有了写入权，而 Job 的状态机（`active` / `succeeded` / `failed` / `conditions`）不是幂等的——旧控制器可能在新控制器已判定完成之后再写一次 `active`，或者给已完成的 Job 补上缺失的终止记录，进而引出「Pod 已经删了但 Job 认为它还在跑」这类孤儿状态。Kubernetes 的通用做法是把这种跨控制器的状态竞争直接禁掉，让你改用「删掉重建 + 新的 `managedBy`」来表达迁移。

## 生态采用

`.spec.managedBy` 字段正快速成为 Kubernetes 批处理生态中委托控制权的标准接口。

多个自定义工作负载控制器正在加入这个字段（或等价物），好让 MultiKueue 能接管它们的协调并跨集群编排：

- [JobSet](https://github.com/kubernetes-sigs/jobset)
- [Kubeflow Trainer](https://www.kubeflow.org/docs/components/training/)
- [KubeRay](https://docs.ray.io/en/latest/cluster/kubernetes/)
- [AppWrapper](https://project-codeflare.github.io/appwrapper/)
- [Tekton Pipelines](https://tekton.dev/docs/)

虽然理论上也可以用 `.spec.managedBy` 从零实现一个自定义 Job controller，但我们还没有观察到这样的用法。该特性是专门为支持 MultiKueue 这类委托模式设计的，而不是让人重新造一遍轮子。

## 如何进一步了解？

如果你想深入：

阅读面向用户的文档：

- [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/)，
- [把 Job 对象的管理委托给外部控制器](https://kubernetes.io/docs/concepts/workloads/controllers/job/#delegation-of-managing-a-job-object-to-external-controller)，以及
- [MultiKueue](https://kueue.sigs.k8s.io/docs/concepts/multikueue/)。

深入设计历史：

- Kubernetes 增强提案（KEP）[Job 的 managed-by 机制](https://github.com/kubernetes/enhancements/issues/4368)，其中包括详尽的 [Job 状态校验规则](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/4368-support-managed-by-for-batch-jobs#job-status-validation)的引入。
- Kueue 关于 [MultiKueue](https://github.com/kubernetes-sigs/kueue/tree/main/keps/693-multikueue) 的 KEP。

想了解 MultiKueue 在实践中如何使用 `.spec.managedBy`，请看[跨集群运行 Job](https://kueue.sigs.k8s.io/docs/tasks/run/multikueue/job/) 的任务指南。

## 致谢

和任何 Kubernetes 特性一样，很多人通过设计讨论、评审、测试运行和 bug 报告帮助塑造了这一项。

我们特别感谢：

- [Maciej Szulik](https://github.com/soltysh)——在指导、带教与评审上的投入。
- [Filip Křepinský](https://github.com/atiratree)——在指导、带教与评审上的投入。

## 参与进来

这项工作由 Kubernetes [批处理工作组](https://github.com/kubernetes/community/tree/master/wg-batch)（Batch Working Group）发起，与 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 密切合作，也得到了 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 社区的大力支持。

如果你对批调度、多集群方案或进一步改进 Job API 感兴趣：

- 参加 Batch WG 和 SIG Apps 的会议。
- 订阅 [WG Batch 的 Slack 频道](https://kubernetes.slack.com/messages/wg-batch)。

---

## 总结

- **它解决的是「谁来管这个 Job」的归属问题**，而不是 Job 的能力问题。委托之后 Job 的行为（并发、重试、完成策略）没有变化，变的只是谁来写 `status`。
- **粒度选择是它与禁用控制器的根本差别**：托管控制面上改不了 flag，混合角色集群又需要本地照常跑 Job，只有 per-Job 的开关能同时满足这两个约束。
- **不可变是设计而非限制**：跨越控制器的状态迁移意味着双写竞争，Kubernetes 选择让你用「删旧建新」表达迁移，代价是要自己保证幂等。
- **外部控制器必须过状态校验这关**：v1.35 一并加严了 Job 状态校验规则，自定义控制器写错字段会被直接拒绝，而不是悄悄留下不一致。
- 一句话：`.spec.managedBy` 把 Job 从「只能由内置控制器管」变成「可以被明确指派给谁管」，这是多集群批处理架构真正落地所需要的最后一块 API 拼图。
