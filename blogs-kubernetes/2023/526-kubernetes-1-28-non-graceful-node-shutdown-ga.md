# Kubernetes 1.28：非优雅节点关机进入 GA

> 原文标题：Kubernetes 1.28: Non-Graceful Node Shutdown Moves to GA
> 原文链接：https://kubernetes.io/blog/2023/08/16/kubernetes-1-28-non-graceful-node-shutdown-ga/
> 发布日期：2023-08-16
> 原文作者：Xing Yang (VMware), Ashutosh Kumar (Elastic)

---

## 核心要点

- 非优雅节点关机（Non-Graceful Node Shutdown）在 **Kubernetes v1.24 进入 Alpha、v1.26 进入 Beta**，**v1.28 晋级 GA**。
- 恢复手段只有一条命令：给故障节点打 `node.kubernetes.io/out-of-service=nodeshutdown:NoExecute`，Pod 被强制删除、卷被解绑，StatefulSet 在另一台健康节点上重建同名 Pod。
- **打 taint 之前必须确认节点确实已关机或断电**，不能处于正在重启的过程中，否则会误杀健康工作负载。
- GA 之后 `NodeOutOfServiceVolumeDetach` 特性门控在 `kube-controller-manager` 上**锁定为 true，无法关闭**。
- 两个指标增强：Pod GC Controller 的 `force_delete_pods_total` 与 `force_delete_pod_errors_total` 增加 `reason` 维度；Attach Detach Controller 的 `attachdetach_controller_forced_detaches` 也增加 `reason`（区分 taint 与超时）。
- 该特性目前仍需**人工**打 taint 并在节点恢复后手动移除；自动检测、自动隔离并自动切换工作负载是下一阶段的目标。

## 导读

有状态负载最难受的故障不是 Pod 挂了，而是 Pod **没挂、但也没法死**：节点断电，kubelet 随之消失，API 里那个 Pod 还挂在 Terminating 上，StatefulSet 因为同名冲突建不出新 Pod，PVC 的 VolumeAttachment 也还指向那台死掉的机器。这个场景的支持流程在 v1.28 走完 GA。文章很短，但有三处值得注意：taint 的确切写法与前置条件（必须确认节点已关机）、GA 带来的结果（特性门控被锁死）、以及指标里新增的 `reason` 维度——它让「为什么这个 Pod 被强删」从推断变成可查询。

---

Kubernetes 的非优雅节点关机（Non-Graceful Node Shutdown）特性在 Kubernetes v1.28 中已 GA。它最初以 [Alpha](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2268-non-graceful-shutdown) 形式在 Kubernetes v1.24 引入，在 Kubernetes v1.26 晋级 [Beta](https://kubernetes.io/blog/2022/12/16/kubernetes-1-26-non-graceful-node-shutdown-beta/)。该特性允许有状态工作负载在原节点意外关机、或陷入不可恢复状态（例如硬件故障或操作系统无响应）时，在另一个节点上重启。

## 什么是非优雅节点关机

在 Kubernetes 集群中，节点可以按计划优雅地关机，也可能因为断电或其他外部原因而意外关机。如果节点在关机前没有被 drain，节点关机就可能导致工作负载故障。节点关机可以是优雅的，也可以是非优雅的。

[优雅节点关机](https://kubernetes.io/blog/2021/04/21/graceful-node-shutdown-beta/)特性允许 kubelet 在真正关机之前检测到关机事件、正确终止 Pod 并释放资源。

当节点关机、但 kubelet 的 Node Shutdown Manager 没有检测到时，就变成了非优雅节点关机。非优雅节点关机对无状态应用通常不是问题，但对有状态应用就是问题。如果 Pod 卡在已关机的节点上、无法在运行中的节点上重启，有状态应用就无法正常工作。

下图对比两条关机路径的差异：

{{< figure src="/images/posts/kubernetes/526-kubernetes-1-28-non-graceful-node-shutdown-ga/01-graceful-vs-nongraceful.svg"
    caption="分水岭只有一条：kubelet 是否在关机前收到并处理了事件。没收到时，Pod 会卡在 Terminating、卷仍绑在原节点。" >}}

在非优雅节点关机的情况下，你可以手动给 Node 加上 `out-of-service` taint：

```
kubectl taint nodes <node-name> node.kubernetes.io/out-of-service=nodeshutdown:NoExecute
```

如果节点上的 Pod 没有匹配的 toleration，这个 taint 会触发 Pod 被强制删除。挂在已关机节点上的持久卷会被解绑，新的 Pod 会在另一台运行中的节点上成功创建。

下图是这条恢复链路的四个步骤：

{{< figure src="/images/posts/kubernetes/526-kubernetes-1-28-non-graceful-node-shutdown-ga/02-out-of-service-flow.svg"
    caption="从人工核实节点状态到 StatefulSet 在新节点重建同名 Pod：taint 触发强删，强删解除卷绑定，绑定释放后供给与挂载才能继续。" >}}

**注意：** 在施加 out-of-service taint 之前，你必须确认节点已经处于关机或断电状态（而不是正在重启的过程中）。

一旦所有与 out-of-service 节点关联的工作负载 Pod 都迁移到了新的运行节点，且关机节点已恢复，你应该在节点恢复后移除该节点上的 taint。

> 💡 **译注**：为什么这个 taint 必须由人来打、不能自动？因为「节点没响应」有两种完全不同的原因：一台真的死掉了，另一台只是网络分区或 kubelet 短暂卡住——后者实际上还在跑容器，如果集群自动把它标记为 out-of-service 并强制删除 Pod、解绑卷，就会出现**两个进程同时写同一块盘**的脑裂。判断权留给运维者，本质是把「这台机器真的不会再回来」这个判断交给掌握物理信息的人。文章最后一节说的「未来做自动检测与隔离」，难点正在这里。

## 稳定版有哪些新东西

随着非优雅节点关机特性晋级 Stable，特性门控 `NodeOutOfServiceVolumeDetach` 在 `kube-controller-manager` 上被锁定为 true，无法禁用。

Pod GC Controller 中的指标 `force_delete_pods_total` 与 `force_delete_pod_errors_total` 得到增强，以覆盖所有强制删除 Pod 的情况。指标中新增了一个 `reason`，用于表明该 Pod 是被强制删除的原因：因为它处于 terminated、orphaned、因 `out-of-service` taint 而 terminating，还是 terminating 且未调度。

Attach Detach Controller 中的指标 `attachdetach_controller_forced_detaches` 也新增了 `reason`，用来区分强制 detach 是由 `out-of-service` taint 还是超时引起的。

## 下一步是什么？

这个特性需要用户手动给节点加 taint 来触发工作负载故障转移，并在节点恢复后移除 taint。未来我们计划找到方法，自动检测并隔离已关机/故障的节点，并自动把工作负载故障转移到另一个节点。

## 我该如何了解更多？

关于该特性的更多文档见[这里](/docs/concepts/architecture/nodes/#non-graceful-node-shutdown)。

## 如何参与？

我们向所有帮助设计、实现与评审该特性，并帮助它从 Alpha、Beta 走到 Stable 的贡献者致以诚挚感谢：

- Michelle Au ([msau42](https://github.com/msau42))
- Derek Carr ([derekwaynecarr](https://github.com/derekwaynecarr))
- Danielle Endocrimes ([endocrimes](https://github.com/endocrimes))
- Baofa Fan ([carlory](https://github.com/carlory))
- Tim Hockin ([thockin](https://github.com/thockin))
- Ashutosh Kumar ([sonasingh46](https://github.com/sonasingh46))
- Hemant Kumar ([gnufied](https://github.com/gnufied))
- Yuiko Mouri ([YuikoTakada](https://github.com/YuikoTakada))
- Mrunal Patel ([mrunalp](https://github.com/mrunalp))
- David Porter ([bobbypage](https://github.com/bobbypage))
- Yassine Tijani ([yastij](https://github.com/yastij))
- Jing Xu ([jingxu97](https://github.com/jingxu97))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

该特性是 SIG Storage 与 SIG Node 协作的成果。如果你有兴趣参与 Kubernetes 存储系统任一部分的设计与开发，欢迎加入 Kubernetes Storage Special Interest Group (SIG)。如果你有兴趣参与支持 Pod 与宿主机资源之间受控交互的组件的设计与开发，欢迎加入 Kubernetes Node SIG。

---

## 总结

- **识别标志是「Pod 卡在 Terminating 且节点不再响应」**：无状态应用会自动在别处重建，有状态应用则会因为同名冲突与卷绑定而卡住。这才是需要人工介入的信号。
- **taint 的确切写法**：`node.kubernetes.io/out-of-service=nodeshutdown:NoExecute`。它是 `NoExecute`，所以没有 toleration 的 Pod 会被立刻驱逐——这也是「必须先确认节点真的死掉」的原因。
- **前置检查不可省**：节点正在重启时打 taint，会把还在运行的工作负载强杀掉。安全顺序是：确认关机/断电 → 打 taint → 观察 Pod 在新节点 Running → 节点恢复后移除 taint。
- **GA 意味着开关没了**：`NodeOutOfServiceVolumeDetach` 在 `kube-controller-manager` 上锁定为 true。如果你的运维手册里还写着「关闭该 feature gate 规避问题」，那条路已经不存在了。
- **排障时先看指标的 `reason`**：`force_delete_pods_total` 与 `attachdetach_controller_forced_detaches` 现在都带 `reason`，能直接区分「因为 out-of-service taint」还是「因为超时」，不必再靠事件时间线猜。
- 一句话：这个特性给不了自动化，给的是**一个安全的手动开关**——让人在确认物理事实之后，把卡死的状态一次性解开。
