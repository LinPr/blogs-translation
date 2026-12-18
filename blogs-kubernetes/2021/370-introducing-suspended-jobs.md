# 认识挂起（Suspended）的 Job

> 原文标题：Introducing Suspended Jobs
> 原文链接：https://kubernetes.io/blog/2021/04/12/introducing-suspended-jobs/
> 发布日期：2021-04-12
> 原文作者：Adhityaa Chandrasekar (Google)

---

## 核心要点

- Kubernetes 1.21 为 Job 的 `.spec` 增加了布尔字段 `suspend`，可以挂起与恢复 Job；该特性在 1.21 为 **alpha**，需要 opt-in。
- 使用前必须在 kube-apiserver 与 kube-controller-manager 上同时启用 `SuspendJob` 特性门控。
- `suspend: true` 时控制器完全不创建 Pod；把运行中的 Job 改为 `true` 会用 SIGTERM 终止所有活动 Pod，并遵守 Pod 的优雅终止期，这些 Pod **不计为失败**。
- 挂起不会抹掉历史：已成功与已失败的 Pod 在恢复后依旧存在，并继续计入 Job 的完成数。
- 典型场景是优先级调度队列（按顺序恢复）与错峰计算（白天挂起、夜间恢复以降低成本）；因为字段在 Job spec 里，CronJob 自动获得该能力。
- 官方计划在 1.22 将其提升为 beta，届时默认可用。

## 导读

Job 与 Deployment、StatefulSet 这类「永远运行」的工作负载有个本质差别：它关心的是「跑到完成」，所以「先别跑」是一个合理的诉求。在此之前 Kubernetes 没有这个开关，用户的替代做法是删掉 Job 再重建——代价是丢失 Pod 完成历史和与之关联的指标。这篇文章介绍 1.21 引入的 `suspend` 字段：它怎么用、挂起时已存在的 Pod 会怎样、已完成的历史能不能保住，以及两个典型动机（优先级调度、按时段省钱）。同时要注意它还是 alpha，需要显式打开特性门控。

---

[Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 是 Kubernetes API 的关键组成部分。其他类型的工作负载，例如 [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)、[ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/)、[StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 和 [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)，解决的是需要 Pod 永久运行的用例；而 Job 则在 Pod 需要运行到完成时才有用。Job 常用于并行批处理，可应用于多种场景，从视频渲染、数据库维护到批量发送邮件和科学计算。

并行度与 Job 完成条件都是可配置的，但 Kubernetes API 一直缺少挂起与恢复 Job 的能力。当集群资源有限、需要让优先级更高的 Job 取代另一个 Job 执行时，这往往是必需的。删除优先级较低的 Job 是一种糟糕的变通做法，因为 Pod 完成历史以及与该 Job 关联的其他指标都会丢失。

在最近的 Kubernetes 1.21 发布中，你已可以通过更新 Job 的 spec 来挂起它。该特性目前处于 **alpha** 阶段，需要你在 [API server](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/)和[控制器管理器](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-controller-manager/)上启用 `SuspendJob` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)才能使用。

## API 变更

我们在 Job 的 `.spec` 中引入了一个新的布尔字段 `suspend`。假设我创建了如下 Job：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: my-job
spec:
  suspend: true
  parallelism: 2
  completions: 10
  template:
    spec:
      containers:
      - name: my-container
        image: busybox
        command: ["sleep", "5"]
      restartPolicy: Never
```

Job 默认不会被挂起，所以我在上面这个 Job manifest 的 `.spec` 中把 `suspend` 字段显式设为 *true*。在上面的例子里，待我准备好启动 Job 之前，Job 控制器都不会创建 Pod；我只需把 `suspend` 更新为 false 即可启动。

下图是 `suspend` 驱动 Job 在「挂起」与「运行」之间切换的状态图：

![挂起与恢复只是切换「要不要创建 Pod」；Job 对象本身、历史 Pod 记录与完成计数都不会被销毁。](/images/posts/kubernetes/370-introducing-suspended-jobs/02-suspend-states.svg)

再看另一个例子：假设一个 Job 在创建时省略了 `suspend` 字段，Job 控制器会正常地创建 Pod 去推进 Job 完成。然而，如果在这个 Job 完成之前，我通过一次 Job 更新把该字段显式设为 true，那么 Job 控制器就会终止所有正在运行的活动 Pod，并无限期等待该标志被翻回 false。通常，Pod 的终止是通过向 Pod 内所有容器进程发送 SIGTERM 信号完成的；Pod spec 中定义的[优雅终止期](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)会被遵守。以这种方式被终止的 Pod 不会被 Job 控制器计为失败。

需要理解的重要一点是：你挂起 Job 之后，过去那些成功与失败的 Pod 会继续存在。也就是说，当你恢复 Job 时，它们仍会计入 Job 完成数。你可以对比挂起前后 Job 的 status 来验证这一点。

阅读[文档](https://kubernetes.io/docs/concepts/workloads/controllers/job/#suspending-a-job)可以了解这个新特性的完整概览。

> 💡 **译注**：为什么「被挂起而终止的 Pod 不算失败」这一点很关键？Job 的完成判定是靠 `succeeded` / `failed` 计数器与 `backoffLimit` 推进的。如果挂起产生的终止被记为失败，那么一次挂起操作就可能把 Job 推向失败状态，让它再也无法恢复——那样 `suspend` 就成了一个破坏性操作，而不是可逆的暂停键。这条语义正是「挂起可以反复来回切换」的基础。

## 这在哪里有用？

假设我是一个大集群的运维者。有很多用户向集群提交 Job，但并非所有 Job 都是平等的——有些 Job 比其他的更重要。集群资源也不是无限的，所以所有用户必须共享资源。如果所有 Job 都以挂起状态创建并被放进一个待处理队列，我就可以按正确的顺序恢复 Job，从而实现基于优先级的 Job 调度。

另一个有说服力的用例：设想一个云厂商，其计算资源在夜间比在早晨便宜。如果我有一个需要数天才能完成的长时间运行的 Job，能够每天早上挂起它、晚上再恢复，就可以每天降低成本。

由于这个字段是 Job spec 的一部分，[CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)也自动免费获得了这个特性。

## 参考资料与后续步骤

如果你有兴趣深入了解这个特性背后的理由以及我们做出的决策，不妨读一读[增强提案](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/2232-suspend-jobs)。关于挂起与恢复 Job 的更多细节，见 [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/#suspending-a-job) 的文档。

如前所述，该特性目前处于 alpha，只有通过 `SuspendJob` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)显式 opt-in 后才可用。如果你对这个特性感兴趣，请考虑在你的集群中测试挂起的 Job 并提供反馈。你可以在 [GitHub](https://github.com/kubernetes/enhancements/issues/2232) 上讨论该增强。SIG Apps 社区也[定期开会](https://github.com/kubernetes/community/tree/master/sig-apps#meetings)，并可通过 [Slack 或邮件列表](https://github.com/kubernetes/community/tree/master/sig-apps#contact)联系。如果没有对 API 的意外变更，我们打算在 Kubernetes 1.22 中把该特性提升为 beta，让它默认可用。

---

## 总结

- **`suspend` 是暂停键，不是删除键。** 它只阻止 Job 控制器创建 Pod，Job 对象、历史 Pod 与完成计数都保留，因此可以反复挂起 / 恢复。
- **两个动作方向不对称。** 创建时就 `suspend: true` 则一个 Pod 都不会起；对运行中的 Job 置 true 则会终止活动 Pod，但走优雅终止、不计失败。
- **恢复后接着算。** 挂起前已成功 / 已失败的 Pod 在恢复后仍然计入完成数，这决定了挂起不会重置 Job 的进度。
- **它是更上层的调度原语，且 CronJob 自动继承。** 把所有 Job 以挂起状态入队、再按优先级顺序恢复，等于在 Kubernetes 里实现了一个优先级队列；同理可用于按时段错峰省钱。因为字段位于 Job spec，CronJob 无需改动即可使用。
- **1.21 上要先开门控。** 需要同时在 kube-apiserver 和 kube-controller-manager 上开启 `SuspendJob`，否则字段无效；官方计划 1.22 转 beta 后默认可用。
- 一句话概括：`suspend` 把「删了重建」这个丢失历史的变通做法，换成了一个可逆、可编排的暂停语义。

