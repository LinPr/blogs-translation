# Kubernetes v1.37：引入 Node 生命周期条件

> 原文标题：Kubernetes v1.37: Introducing Node Lifecycle Conditions
> 原文链接：https://kubernetes.io/blog/2026/09/09/kubernetes-v1-37-node-lifecycle-conditions/
> 发布日期：2026-09-09
> 原文作者：Ryan Hallisey (NVIDIA)

---

## 核心要点

- Kubernetes v1.37 把 5 个 Node 生命周期条件注册为 well-known 的 `NodeConditionType`：`DrainInProgress`、`Drained`、`MaintenancePlanned`、`MaintenanceInProgress`、`GracefulNodeShutdownInProgress`。
- 同时引入 Alpha 特性门控 `NodeLifecycleConditions`，**默认关闭，且在 v1.37 里实际是 no-op**：它既不限制谁能写这些条件，也没有任何核心组件读取它们；今天发布条件不需要打开它。
- 这一版里写入和清除条件的责任在管理员或管理员授权的控制器，**没有核心工作负载控制器会因这些条件改变行为**。
- 条件只用来「报告状态」，不替代 `kubectl cordon`、`kubectl drain`、taints 等既有机制——调度与驱逐行为仍由后者控制。
- 它补的是长期缺失的一块上下文：taint 不能证明「drain 正在进行」，`NotReady` 也不能区分意外故障、优雅关机和计划内维护。
- 后续工作由 KEP-5683 承载，例如让 DaemonSet 控制器识别 `MaintenanceInProgress`，不再把维护中的 Node 计入 rollout 可用性预算。

## 导读

Kubernetes 描述 Node 状态的信号很多——Ready 条件、taint、Pod 状态、label、annotation，以及各家云厂商自己的 API，但它们各自只覆盖一部分事实，且没有一个是 Kubernetes 自己拥有的「这台 Node 正在 drain / 正在维护 / 正在优雅关机」的表达。v1.37 新增的 5 个生命周期条件填的就是这个空位：一个稳定、机器可读、可被仪表盘 / 告警 / 自动化共同消费的状态通道。这篇文章说明了每个条件的语义、Alpha 门控为什么「开了也等于没开」、推荐的写入约定，以及它为什么能解决 DaemonSet rollout、Job 等待、存储运维之间的判断冲突。

---

Kubernetes 有很多种方式描述一台 Node 上正在发生什么。Readiness、taint、Pod 状态、label、annotation，以及厂商专属 API，各自暴露了其中一部分。缺的是一种共享的、由 Kubernetes 自己拥有的方式，用来声明某台 Node 正在 [drain](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)、正在维护，或正在执行 [Graceful Node Shutdown](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/)。

Kubernetes v1.37 引入了 5 个 well-known 的 [Node 条件](https://kubernetes.io/docs/reference/node/node-status/#condition)，用来提供这种描述：

- `DrainInProgress`
- `Drained`
- `MaintenancePlanned`
- `MaintenanceInProgress`
- `GracefulNodeShutdownInProgress`

## 新增的 Node 生命周期条件

| 条件 | 报告的内容 |
| --- | --- |
| `DrainInProgress` | Node 正在按管理员选定的 drain 标准被主动 drain。 |
| `Drained` | Node 已达到管理员选定的 drain 标准。 |
| `MaintenancePlanned` | 该 Node 预计在未来会经历一次变更。 |
| `MaintenanceInProgress` | 该 Node 正在接受维护。 |
| `GracefulNodeShutdownInProgress` | 判定该 Node 上 Graceful Node Shutdown 正在进行。 |

维护可以包括硬件或软件 rollout、修复（remediation）、下线（decommissioning）或调试。维护是否需要 drain 取决于它的影响面：Kubernetes 升级通常应该先 drain，而一次内核 live patch 可能并不需要。

和其他 Node 条件一样，每个生命周期条件都用 `status` 报告该观测是否成立：

- `True`：当前观测到该生命周期状态。
- `False`：当前未观测到该生命周期状态。
- `Unknown`：Kubernetes 无法判断该生命周期状态是否成立。

`reason` 为当前 status 提供一个稳定、机器可读的原因，`message` 则可以补充人类可读的细节。

例如，一个被授权的维护控制器可以发布：

```
# Node .status excerpt
status:
  conditions:
  - type: MaintenancePlanned
    status: "True"
    reason: MaintenanceWindow
    lastTransitionTime: "2026-12-09T12:00:00Z"
    message: "Hardware maintenance is scheduled for this Node"
```

## Kubernetes v1.37 改变了什么

v1.37 把这些名字保留为 well-known 的 `NodeConditionType` 常量，并引入 Alpha 阶段的 `NodeLifecycleConditions` 特性门控，默认关闭。在 v1.37 中这个门控实际上不产生任何效果：它不限制谁能设置这些条件，也没有任何核心组件读取它们。它存在的意义是——为未来版本计划的内建行为（消费这些条件的控制器）预留一个可以显式选择的开关。今天你不需要打开它就能开始发布这些条件。

在这个版本里，由管理员、或管理员授权的控制器负责设置和清除生命周期条件。

在第一个版本中，没有任何核心工作负载控制器会根据这些条件改变行为，但管理员可以通过发布它们，把维护和 drain 的状态传达给集群用户。

## 现在怎么用生命周期条件

当下的价值是运维层面的清晰度。管理员和生命周期自动化可以把这些条件当作一个通用状态通道，用来描述今天本来就已经在发生的 Node 生命周期操作。

例如，维护自动化可以在一个未来的维护窗口被排定时设置 `MaintenancePlanned`，在开始动工时设置 `MaintenanceInProgress`。drain 自动化可以在开始驱逐 Pod 时设置 `DrainInProgress`，在管理员选定的 drain 标准被满足后设置 `Drained`。`GracefulNodeShutdownInProgress` 则用来报告该 Node 上 Graceful Node Shutdown 正在进行。

推荐的模式是：用生命周期条件**报告状态**，而生命周期操作本身交给其他机制管理。继续使用 Kubernetes 现有的机制——如 [`kubectl cordon`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_cordon/)、[`kubectl drain`](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)、[taints](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)，以及工作负载专属的控制手段——去改变调度或驱逐行为。生命周期条件的作用，是让这些工作的状态对人、仪表盘、告警和愿意消费该信号的自动化可见。

设置条件时，在生命周期状态活跃期间使用 `True`。当状态不再活跃时，把条件设为 `False`，或直接移除它。使用稳定的 `reason` 值和清晰的 `message`，让人和自动化都能理解条件为什么变化。集群管理员还应当决定每个生命周期条件归哪个组件所有，以避免写入冲突。

> 💡 **译注**：条件（condition）和 taint 最容易混淆，区别在于「谁被允许据此行动」。taint 是**调度器与 kubelet 的执行依据**——打了 `NoSchedule`，Pod 就真的不会被放上来；而生命周期条件只是**观测事实的声明**，v1.37 里没有任何组件据此改变行为。这么设计是为了先有共识、再谈联动：如果一上来就让某个条件自动触发驱逐，任何一次误写都会直接变成生产事故。所以「谁拥有这个条件」必须由管理员显式约定，这也是文中反复强调避免 conflicting writes 的原因。

## 为什么共享信号重要

Node 生命周期会影响集群里的多个组件。`kubelet`、node lifecycle controller、工作负载控制器、调度器、autoscaler、存储 operator，以及外部维护系统，都需要对「这台 Node 正在经历什么」有所理解。

今天，每个组件都得从间接信号里重建这份理解。一个控制器可能去看 Node readiness，另一个去看 taint，还有一个去看正在终止或已经消失的 Pod。基础设施厂商和 operator 往往会再加一层自己的 label 或 annotation。

这些信号在各自的目标场景里依然有用，但它们回答的并不是同一个问题。例如 taint 可以影响调度或驱逐，但它不能证明一次 drain 正在进行，也不能证明管理员设定的 drain 标准已经满足。一台 `NotReady` 的 Node 则不会说明原因究竟是一次意外故障、一次优雅关机，还是一次计划内维护。

缺少共享的生命周期上下文时，各自都正确的组件也会做出相互冲突的决策。DaemonSet 控制器可能替换掉一个被 `kubelet` 在优雅关机期间有意终止的 Pod。Job 控制器可能在一台管理员正在移除的 Node 上无限期等待一个终态 Pod phase。存储 operator 可能在 drain 已经开始之后，才得知有维护发生。

新的条件为这份缺失的上下文提供了 Node 上一个稳定的落点，它是[增强 Node 生命周期管理这一更大工作](https://kep.k8s.io/5683)的一部分。

下图对比了两代信号在「谁掌握事实」上的差别：

![左侧是 v1.37 之前的状态：调度器、DaemonSet 控制器、Job 控制器、存储 operator 各自从 readiness、taint、Pod 状态反推 Node 正在发生什么，结论可能互相冲突；右侧是生命周期条件把事实写在 Node 上，多个消费者读同一份声明。](/images/posts/kubernetes/763-kubernetes-v1-37-node-lifecycle-conditions/01-signal-compare.svg)

## 面向生命周期感知的 Kubernetes 的基础

共享信号的价值来自谁能够消费它——核心控制器、管理员，或整个生命周期项目生态。后续的增强可以建立在这些条件之上，而不必让每个组件自己发明一套推断 Node 生命周期状态的方法。

想一个长期存在的 DaemonSet rollout 边缘场景。一台坏掉或正在维护的 Node，可能因为与新 DaemonSet revision 无关的原因持续不可用。但这台 Node 仍然在消耗这次 rollout 的可用性预算，从而拖慢甚至阻塞控制器在健康 Node 上推进 rollout。

DaemonSet 控制器知道某个 Pod 不可用，却分不清是新 revision 失败了，还是管理员有意把这台 Node 移出了服务。Readiness、taint 和 Pod 状态各自暴露了情况的一部分，但没有一个能提供权威的维护上下文。

`MaintenanceInProgress` 条件创造了一个由 Kubernetes 拥有的位置来发布这份上下文。未来的工作可以定义 DaemonSet 控制器如何用它做 rollout 排序、可用性核算和状态上报。这些行为仍需要仔细设计，但目标是让管理员不必再手动调整 rollout。

## 未来扩展与参与方式

Node 生命周期是一个横切问题。解决它的起点，是让各组件共享足够的上下文、从而做出一致的决策。下一阶段是在 Node 生命周期条件之上改进 Graceful Node Shutdown、drain 和维护等场景。更长期的生命周期协同可能需要显式的归属（ownership）、加锁，以及一个专门的 API。

Kubernetes 生态里已经有大量针对 Node 维护、修复、drain、autoscaling 和集群机队管理的方案。这些项目背后的经验，对于构建一个能在不同环境和运维模型下都成立的基础至关重要。Node Lifecycle Working Group、SIG Node 和 SIG Apps 邀请维护者与用户分享用例和想法，共同塑造后续工作。

通过 [KEP-5683: Node Lifecycle Conditions](https://kep.k8s.io/5683) 跟进这项工作。想参与讨论，可以加入以下小组：

- [Node Lifecycle Working Group](https://www.kubernetes.dev/community/community-groups/wg/node-lifecycle/)
- [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/)
- [SIG Apps](https://www.kubernetes.dev/community/community-groups/sigs/apps/)

---

## 总结

- **定位是「状态通道」，不是「控制开关」**：v1.37 的 5 个条件只负责把 drain、维护、优雅关机的事实写进 Node `.status.conditions`，调度与驱逐仍由 taint、`kubectl drain` 等机制决定。想靠设一个条件就自动清空 Node 是不成立的。
- **Alpha 门控暂时没有实际作用**：`NodeLifecycleConditions` 默认关闭，开了也不改变任何组件行为；要开始发布条件，直接写 CR 即可，不必等门控。
- **先约定归属，再谈自动化**：多个写入者同时维护同一个条件会产生冲突写，管理员必须明确每个条件由哪个组件拥有，这也是未来引入 ownership / 加锁 / 专用 API 的伏笔。
- **它解决的是推断成本**：taint 只能影响调度、`NotReady` 不解释原因，二者都无法证明「drain 正在进行」或「drain 标准已满足」；条件把这份上下文变成可被任何消费者读取的权威来源。
- **短期收益在可观测性**：仪表盘、告警、SRE 排障脚本现在能区分「计划内维护导致的不可用」和「真实故障」，这是立刻可以拿到的价值，不依赖任何控制器改造。
