# Kubernetes 1.24：引入非优雅节点关机（Alpha）

> 原文标题：Kubernetes 1.24: Introducing Non-Graceful Node Shutdown Alpha
> 原文链接：https://kubernetes.io/blog/2022/05/20/kubernetes-1-24-non-graceful-node-shutdown-alpha/
> 发布日期：2022-05-20
> 原文作者：Xing Yang (VMware), Yassine Tijani (VMware)

---

## 核心要点

- Kubernetes v1.24 以 alpha 形式引入 Non-Graceful Node Shutdown，让有状态负载在原节点关机或不可恢复（硬件故障、系统损坏）后能转移到其他节点。
- 使用前提是为 `kube-controller-manager` 启用 `NodeOutOfServiceVolumeDetach` 特性门控，否则打上污点也不会有任何效果。
- 触发方式是人工给故障节点打上 `node.kubernetes.io/out-of-service=nodeshutdown:NoExecute`（或 `NoSchedule`）污点：Pod 被删除、PV 被摘除，StatefulSet 的替代 Pod 才能在健康节点上真正跑起来。
- 打污点之前**必须**确认节点已关机或断电，而不是处于重启过程中，否则可能造成数据损坏。
- 与 Graceful Node Shutdown 的分界在于 kubelet 有没有提前感知到关机：systemd inhibitor locks 未触发、或 `ShutdownGracePeriod` 配置有误时，就退化成非优雅关机。
- 该特性依赖 Linux 专有机制，Windows 节点的 kubelet 目前不会监视即将来临的关机；后续计划推进到 Beta（1.25 或 1.26）并引入自动检测与隔离。

## 导读

优雅关机的前提是「有人提前告诉 kubelet」，可现实中节点往往是突然没电、蓝屏或系统盘损坏——kubelet 连上报的机会都没有。这时 StatefulSet 的 Pod 会永远停在 Terminating，业务既不会自愈，也不会迁移。1.24 给出的答案不加自动化魔法，而是提供一个显式的「声明节点报废」的污点，让卷能被强制摘除、Pod 能被重建。读完你会清楚这套流程的每一步、为什么必须人工确认节点真的关机，以及在哪些场景下它仍然帮不上忙。

---

Kubernetes v1.24 引入了对 [Non-Graceful Node Shutdown](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2268-non-graceful-shutdown) 的 alpha 支持。该特性让有状态工作负载在原节点关机、或处于硬件故障、操作系统损坏等不可恢复状态后，能够故障转移到另一台节点。

## 它与 Graceful Node Shutdown 有何不同

你可能听说过 Kubernetes 的 [Graceful Node Shutdown](https://kubernetes.io/docs/concepts/architecture/nodes/#graceful-node-shutdown) 能力，并且想知道 Non-Graceful Node Shutdown 与它究竟差在哪。Graceful Node Shutdown 让 Kubernetes 能够探测到节点正在干净地关机，并恰当地处理这种情况。只有在 kubelet 能于真正的关机动作发生**之前**探测到时，一次节点关机才谈得上「优雅」。然而在某些情形下，关机动作并不会被 kubelet 探测到——这可能是因为关机命令没有触发 kubelet 所依赖的 systemd inhibitor locks 机制，也可能是因为配置错误（`ShutdownGracePeriod` 和 `ShutdownGracePeriodCriticalPods` 没有配对）。

优雅节点关机依赖 Linux 专有的支持。kubelet 不会监视 Windows 节点上即将发生的关机（这一点在未来的 Kubernetes 版本中可能会变化）。

当节点关机而 kubelet 又没有探测到时，该节点上的 Pod 也是非优雅关闭的。对无状态应用来说这通常不成问题（集群一旦发现受影响的节点或 Pod 已失效，ReplicaSet 就会补一个新 Pod）。对有状态应用来说，故事就复杂得多：如果你用的是 StatefulSet，而该 StatefulSet 的某个 Pod 处在一台非干净关闭的节点上，这个受影响 Pod 会被标记为 terminating；此时 StatefulSet 无法创建替代 Pod，因为这个 Pod 在集群里仍然存在。结果就是，跑在该 StatefulSet 上的应用可能降级甚至完全离线。如果原来那台已关机的节点又起来了，上面的 kubelet 会重新上报、删掉既有 Pod，控制面随即在另一台运行中的节点上为该 StatefulSet 创建替代 Pod。可如果原节点已经彻底损坏、再也起不来，那些有状态 Pod 就会无限期地停留在该故障节点的 terminating 状态里。

```
$ kubectl get pod -o wide
NAME    READY   STATUS        RESTARTS   AGE   IP           NODE                      NOMINATED NODE   READINESS GATES
web-0   1/1     Running       0          100m   10.244.2.4   k8s-node-876-1639279816   <none>           <none>
web-1   1/1     Terminating   0          100m   10.244.1.3   k8s-node-433-1639279804   <none>           <none>
```

下图给出从节点失效到 Pod 在别处重建的完整路径：

![Non-Graceful Node Shutdown 的四个阶段：kubelet 未感知的关机让 Pod 卡在 Terminating，管理员打上 out-of-service 污点后卷被摘除、替代 Pod 才得以在存活节点上启动。](/images/posts/kubernetes/436-kubernetes-1-24-non-graceful-node-shutdown-alpha/01-failover-flow.svg)

> 💡 **译注**：为什么要引入一个「人工声明」的污点，而不是让控制器自动判定节点死亡？因为从控制面看，「节点因为网络分区暂时失联」和「节点永久损坏」在现象上几乎一样。如果控制面自行认定节点死亡并强制摘卷，一旦发生网络分区而节点其实还在写盘，就会出现两个 Pod 同时写同一块卷的分裂脑。所以这一步的判断责任被显式交给人（或外部健康检查系统），Kubernetes 只保证「你声明之后，我能干净地完成摘卷与重建」。

## 试用新的非优雅关机处理

要使用非优雅节点关机处理，你必须为 `kube-controller-manager` 组件启用 `NodeOutOfServiceVolumeDetach` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

在节点关机的情形下，你可以手动把该节点标记为 out of service（不提供服务）。在打上这个污点之前，你应当确认节点确实已经关机（而不是正处在重启过程中）。你可以在一次 kubelet 未能提前探测并处理的关机之后打上该污点；另一种适用情形是节点因硬件故障或操作系统损坏而进入不可恢复状态。污点的取值可以是 `node.kubernetes.io/out-of-service=nodeshutdown:NoExecute` 或 `node.kubernetes.io/out-of-service=nodeshutdown:NoSchedule`。

前提是你已经启用了前面提到的特性门控——在 Node 上设置 out-of-service 污点，意味着该节点上的 Pod 会被删除（除非这些 Pod 上带有匹配的 toleration）。挂接在该关机节点上的持久卷会被摘除，而对于 StatefulSet，替代 Pod 将在另一台运行中的节点上成功创建。

```
$ kubectl taint nodes <node-name> node.kubernetes.io/out-of-service=nodeshutdown:NoExecute

$ kubectl get pod -o wide
NAME    READY   STATUS    RESTARTS   AGE    IP           NODE                      NOMINATED NODE   READINESS GATES
web-0   1/1     Running   0          150m   10.244.2.4   k8s-node-876-1639279816   <none>           <none>
web-1   1/1     Running   0          10m    10.244.1.7   k8s-node-433-1639279804   <none>           <none>
```

注意：在应用 out-of-service 污点之前，你**必须**确认节点已经处于关机或断电状态（而不是正在重启），无论是用户主动关机，还是节点因硬件故障、操作系统问题等原因宕机。

一旦所有与该 out-of-service 节点关联的工作负载 Pod 都已迁移到新的运行节点，并且关机节点也已恢复，你就应当在节点恢复之后移除该受影响节点上的污点。如果你确定该节点不会再回到服务中，也可以选择把该节点从集群里删除。

## 接下来

视反馈与采用情况而定，Kubernetes 团队计划在 1.25 或 1.26 中把 Non-Graceful Node Shutdown 的实现推进到 Beta。

该特性要求用户手动给节点添加污点以触发工作负载故障转移，并在节点恢复后移除污点。未来我们计划找到办法，自动探测并隔离已关机/失效的节点，并把工作负载自动故障转移到另一台节点。

## 如何了解更多

请查阅非优雅节点关机的[文档](https://kubernetes.io/docs/concepts/architecture/nodes/#non-graceful-node-shutdown)。

## 如何参与

这个特性的故事很长。Yassine Tijani（[yastij](https://github.com/yastij)）在两年多以前就启动了 KEP，Xing Yang（[xing-yang](https://github.com/xing-yang)）接着推动了这项工作。SIG Storage、SIG Node 以及 API reviewer 之间有过许多讨论，才把设计细节敲定下来。Ashutosh Kumar（[sonasingh46](https://github.com/sonasingh46)）完成了大部分实现，并把它带到 Kubernetes 1.24 的 Alpha。

我们要感谢以下各位提出的深刻评审意见：Tim Hockin（[thockin](https://github.com/thockin)）在设计上的指导；Jing Xu（[jingxu97](https://github.com/jingxu97)）、Hemant Kumar（[gnufied](https://github.com/gnufied)）、Michelle Au（[msau42](https://github.com/msau42)）从 SIG Storage 一侧的评审；以及 Mrunal Patel（[mrunalp](https://github.com/mrunalp)）、David Porter（[bobbypage](https://github.com/bobbypage)）、Derek Carr（[derekwaynecarr](https://github.com/derekwaynecarr)）、Danielle Endocrimes（[endocrimes](https://github.com/endocrimes)）从 SIG Node 一侧的评审。

一路上有很多人帮助评审了设计与实现。我们要感谢所有为这项工作做出贡献的人，包括过去几年里评审过 [KEP](https://github.com/kubernetes/enhancements/pull/1116) 与实现的大约 30 位贡献者。

这个特性是 SIG Storage 与 SIG Node 协作的成果。如果你有兴趣参与 Kubernetes 存储系统任一部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。如果你有兴趣参与支持 Pod 与宿主机资源之间受控交互的那些组件的设计与开发，欢迎加入 [Kubernetes Node SIG](https://github.com/kubernetes/community/tree/master/sig-node)。

---

## 总结

- **它解决的是「Pod 卡在 Terminating 导致 StatefulSet 无法自愈」这个死角**：卷还挂在故障节点上，替代 Pod 就起不来，污点加 `NodeOutOfServiceVolumeDetach` 正是为了解除这个绑定。
- **特性门控先开，污点后打**：没有 `NodeOutOfServiceVolumeDetach`，卷不会被强制摘除，替代 Pod 依然会因卷仍附着在故障节点上而起不来。
- **`NoExecute` 与 `NoSchedule` 的取舍**：前者会驱逐不容忍该污点的 Pod，后者只阻止新 Pod 调度；故障转移需要的是前者那种「清空节点」的语义。
- **人工确认与事后清污点都不可省略**：在节点仍处于重启过程中打污点，可能触发卷被强行摘除而数据未落盘；节点恢复服务后若不摘掉污点，后续调度会持续受影响。
- **它不是自动化的容灾**：与 Graceful Node Shutdown 的「预知并有序退出」不同，它做的是「事后声明 + 强制解脱」，自动探测与 fencing 仍在路线图上。
- 一句话概括：Kubernetes 把「节点已死」这个无法自行证实的判断权交给运维，然后保证声明之后能以最短路径把卷和有状态负载挪走。
