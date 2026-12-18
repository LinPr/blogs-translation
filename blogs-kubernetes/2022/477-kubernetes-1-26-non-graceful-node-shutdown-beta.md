# Kubernetes 1.26：非优雅节点关机进入 Beta

> 原文标题：Kubernetes 1.26: Non-Graceful Node Shutdown Moves to Beta
> 原文链接：https://kubernetes.io/blog/2022/12/16/kubernetes-1-26-non-graceful-node-shutdown-beta/
> 发布日期：2022-12-16
> 原文作者：Xing Yang (VMware), Ashutosh Kumar (VMware)

---

## 核心要点

- 非优雅节点关机（Non-Graceful Node Shutdown）在 Kubernetes v1.26 转为 **Beta 并默认启用**，`NodeOutOfServiceVolumeDetach` 在 `kube-controller-manager` 上从可选变为默认开启。
- 它解决的问题是：节点关机/崩溃而 kubelet 没感知到时，Pod 会永久卡在 `Terminating`，StatefulSet 无法在健康节点创建替代 Pod；Deployment 的 Pod 同样卡住，并且仍然占用副本数配额。
- 使用方式是人工给故障节点打上 `node.kubernetes.io/out-of-service=nodeshutdown:NoExecute`（或 `:NoSchedule`）污点：Pod 被强制删除、PV 被摘除，负载得以在其他节点重建。
- 打污点前**必须**确认节点确实已关机或断电（而不是正在重启），否则可能造成数据损坏——这是该流程唯一的人工判断点。
- Beta 版本新增两个指标：`force_delete_pods_total` 与 `force_delete_pod_errors_total`，两者都会在 Pod GC 控制器重启时归零。
- 后续计划在 1.27 或 1.28 推进到 GA，并探索自动检测、隔离故障节点。

## 导读

优雅关机的前提是 kubelet 有机会提前知道「我要关机了」。可现实里的关机往往没有预告：虚拟机被抢占、电源按下、蓝屏、系统盘损坏。这时 kubelet 什么都没来得及说，Pod 就永远挂在 `Terminating` 上，有状态应用既不会自愈也不会迁移。1.26 把这个特性的 Beta 交出来，做法并不魔法——它仍然要求人显式声明「这台机器不会回来了」，然后由控制面完成强制删 Pod 与摘卷。读完你会清楚这套流程每一步在做什么、为什么必须人工确认节点真的断电、以及哪些环节还能自动化。

---

Kubernetes v1.24 [引入](https://kubernetes.io/blog/2022/05/20/kubernetes-1-24-non-graceful-node-shutdown-alpha/)了处理[非优雅节点关机](https://kubernetes.io/docs/concepts/architecture/nodes/#non-graceful-node-shutdown)的一套改进的 alpha 质量实现。在 Kubernetes v1.26 中，该特性进入 Beta。这个特性让有状态工作负载在原节点关机、或处于硬件故障与操作系统损坏等不可恢复状态后，能够故障转移到其他节点。

## Kubernetes 里的节点关机是什么？

在 Kubernetes 集群中，节点有可能关机。这既可能是有计划的，也可能是意外发生的。你可能为了打安全补丁、升级内核而需要重启节点，也可能因为虚拟机实例被抢占而关机；节点还可能因硬件故障或软件问题而关机。

要触发节点关机，你可以在 shell 里执行 `shutdown` 或 `poweroff` 命令，也可以直接按下机器上的电源按钮。

如果在关机之前没有把节点排空（drain），节点关机就可能导致工作负载故障。

下面我们会说明什么是优雅节点关机、什么是非优雅节点关机。

## 什么是*优雅*节点关机？

kubelet 对[优雅节点关机](https://kubernetes.io/docs/concepts/architecture/nodes/#graceful-node-shutdown)的处理，让 kubelet 能够探测到节点关机事件，在真正关机之前妥善终止该节点上的 Pod 并释放资源。[关键 Pod](https://kubernetes.io/docs/tasks/administer-cluster/guaranteed-scheduling-critical-addon-pods/#marking-pod-as-critical)会在所有常规 Pod 都被终止之后才被终止，以确保应用的核心功能尽可能长时间地维持运转。

## 什么是*非优雅*节点关机？

只有当 kubelet 的*节点关机管理器*能够探测到即将发生的关机动作时，节点关机才谈得上优雅。但在某些情况下，kubelet 探测不到关机动作。这可能是因为 `shutdown` 命令没有触发 Linux 上 kubelet 所用的 [Inhibitor Locks](https://www.freedesktop.org/wiki/Software/systemd/inhibit) 机制，也可能是因为用户操作失误——例如该节点的 `shutdownGracePeriod` 与 `shutdownGracePeriodCriticalPods` 配置不正确。

当节点被关机（或崩溃），而这次关机**没有**被 kubelet 的节点关机管理器探测到时，它就变成了一次非优雅节点关机。非优雅节点关机对有状态应用来说是个麻烦。如果一台节点上运行着属于某个 StatefulSet 的 Pod，而该节点以非优雅方式关机，这个 Pod 会无限期地停留在 `Terminating` 状态，控制面无法在健康节点上为该 StatefulSet 创建替代 Pod。你可以手工删除失败的 Pod，但对一个自愈的集群来说这并不理想。类似地，由 ReplicaSet 为 Deployment 创建的 Pod，如果绑定在如今已关机的节点上，也会无限期停留在 `Terminating`。如果你设置了水平扩缩容的上限，这些处于 terminating 的 Pod 仍然计入上限，因此当工作负载已经处于最大规模时，可能很难自愈。（顺便说一句：如果做过非优雅关机的节点又恢复了，kubelet 确实会删除旧的 Pod，控制面也就能创建替代 Pod 了。）

## Beta 带来了什么新东西？

在 Kubernetes v1.26 中，非优雅节点关机特性为 Beta 且默认启用。`NodeOutOfServiceVolumeDetach` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)在 `kube-controller-manager` 上不再需要主动开启，而是默认启用；你仍然可以在需要时把它关掉（同时请提交一个 issue 说明问题）。

在可观测性方面，kube-controller-manager 上报两个新指标。

- **`force_delete_pods_total`**：正在被强制删除的 Pod 数量（Pod 垃圾回收控制器重启时重置）。
- **`force_delete_pod_errors_total`**：尝试强制删除 Pod 时遇到的错误数量（同样在 Pod 垃圾回收控制器重启时重置）。

## 它是怎么工作的？

在节点关机的情形下，如果优雅关机没有生效，或者节点因硬件故障、操作系统损坏而处于不可恢复状态，你可以手工给该 Node 加上 `out-of-service` 污点。例如 `node.kubernetes.io/out-of-service=nodeshutdown:NoExecute` 或 `node.kubernetes.io/out-of-service=nodeshutdown:NoSchedule`。如果节点上的 Pod 没有匹配的 toleration，这个污点会触发这些 Pod 被强制删除。挂接在该关机节点上的持久卷会被摘除，新的 Pod 会在另一台运行中的节点上成功创建。

```
kubectl taint nodes <node-name> node.kubernetes.io/out-of-service=nodeshutdown:NoExecute
```

**注意：** 在应用 out-of-service 污点之前，你必须确认节点已经处于关机或断电状态（而不是正处于重启过程中）——无论是因为用户主动把它关了，还是因为硬件故障、操作系统问题导致它下线。

等所有与该 out-of-service 节点关联的工作负载 Pod 都迁移到新的运行节点、并且关机节点已经恢复之后，你应当在节点恢复后移除该节点上的污点。

下图给出从非优雅关机到故障转移完成的完整时序：

![非优雅节点关机的故障转移时序：kubelet 未感知的关机让 Pod 卡在 Terminating，管理员确认节点已断电后打上 out-of-service 污点，Pod 被强制删除、卷被摘除，替代 Pod 才得以在健康节点启动。](/images/posts/kubernetes/477-kubernetes-1-26-non-graceful-node-shutdown-beta/01-failover-timeline.svg)

> 💡 **译注**：为什么 Beta 了还要人工打污点，不能自动判定节点死亡？因为从控制面视角看，「节点永久损坏」与「节点因网络分区短暂失联」在现象上几乎完全一样。如果控制面自行认定节点已死、强制摘除卷，而实际上节点还在悄悄写盘，就会出现两个 Pod 同时写同一块卷的分裂脑（split-brain）。所以这个判断权被显式地留给运维人员或外部健康检查系统：Kubernetes 只保证「你声明之后，我能干净地完成强制删除与摘卷」，不保证「我替你判断这台机器死了没」。

## 接下来是什么？

根据反馈与采用情况，Kubernetes 团队计划在 1.27 或 1.28 把非优雅节点关机的实现推进到 GA。

这个特性要求用户手工给节点加污点以触发工作负载故障转移，并在节点恢复后移除污点。

如果存在某种程序化方式可以确认节点确实已经关机、且节点与存储之间没有 IO，集群运维人员就可以自动化这个过程：自动应用 `out-of-service` 污点；等工作负载成功故障转移到另一台运行节点、并且关机节点已经恢复之后，再自动移除污点。

未来我们计划找到自动检测并隔离已关机或处于不可恢复状态的节点、把其工作负载故障转移到其他节点的方法。

## 我可以从哪里了解更多？

要了解更多，请阅读 Kubernetes 文档中的[非优雅节点关机](https://kubernetes.io/docs/concepts/architecture/nodes/#non-graceful-node-shutdown)。

## 如何参与？

我们向所有参与该特性设计、实现与评审的贡献者致以衷心感谢：

- Michelle Au ([msau42](https://github.com/msau42))
- Derek Carr ([derekwaynecarr](https://github.com/derekwaynecarr))
- Danielle Endocrimes ([endocrimes](https://github.com/endocrimes))
- Tim Hockin ([thockin](https://github.com/thockin))
- Ashutosh Kumar ([sonasingh46](https://github.com/sonasingh46))
- Hemant Kumar ([gnufied](https://github.com/gnufied))
- Yuiko Mouri([YuikoTakada](https://github.com/YuikoTakada))
- Mrunal Patel ([mrunalp](https://github.com/mrunalp))
- David Porter ([bobbypage](https://github.com/bobbypage))
- Yassine Tijani ([yastij](https://github.com/yastij))
- Jing Xu ([jingxu97](https://github.com/jingxu97))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

一路上还有很多人帮助评审了设计与实现。我们要感谢所有为这项工作做出贡献的人，包括过去几年里评审了 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2268-non-graceful-shutdown) 与实现的约 30 位贡献者。

这个特性是 SIG Storage 与 SIG Node 合作的成果。如果你有兴趣参与 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 Kubernetes Storage Special Interest Group（SIG）；如果你有兴趣参与支撑 Pod 与宿主机资源之间受控交互的组件设计与开发，欢迎加入 Kubernetes Node SIG。

---

## 总结

- **触发条件**：节点关机或崩溃，且 kubelet 的 node shutdown manager 没有感知到——常见原因是 `shutdown` 没触发 systemd inhibitor locks，或 `shutdownGracePeriod` 配错。
- **症状**：Pod 永久 `Terminating`，StatefulSet 无法创建替代 Pod，Deployment 的 Pod 卡住但仍占用副本数配额，工作负载失去自愈能力。
- **Beta 变化**：特性默认启用，`NodeOutOfServiceVolumeDetach` 不再需要手动打开；新增两个强制删除相关的指标用于观测。
- **操作流程**：确认节点真的断电 → 打 `out-of-service` 污点（`NoExecute` 或 `NoSchedule`）→ 等 Pod 迁移、卷摘除 → 节点恢复后移除污点。
- **最大的坑**：在节点「正在重启」而非「已关机」时打污点，会让仍在写盘的 Pod 被强制删除、卷被摘除，可能损坏数据。
- **与优雅关机的分界**：不是配置差异，而是「kubelet 有没有提前知道」。有通知就是优雅关机，没通知就退化成这套人工兜底流程。

一句话概括：Beta 版的非优雅节点关机没有增加魔法，它把「这台机器回不来了」这个只能由人判断的结论，变成了一个可执行、可观测、可回滚的污点操作。
