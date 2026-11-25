# 卷健康监控（Volume Health Monitoring）Alpha 更新

> 原文标题：Volume Health Monitoring Alpha Update
> 原文链接：https://kubernetes.io/blog/2021/04/16/volume-health-monitoring-alpha-update/
> 发布日期：2021-04-16
> 原文作者：Xing Yang（VMware）

---

## 核心要点

- CSI 卷健康监控在 1.21 中做了大幅改动：节点侧逻辑从外部 agent 搬进 kubelet，避免重复调用同一批 CSI 接口，并新增 alpha feature gate `CSIVolumeHealth`。
- 控制面侧由外部 Volume Health Monitor Controller 调用 `ListVolumes` 或 `ControllerGetVolume`，把 `VolumeConditionAbnormal` 事件写到 PVC 上。
- 节点侧由 kubelet 调用 `NodeGetVolumeStats`，把异常事件写到使用该 PVC 的每一个 Pod 上。
- CSI 驱动必须声明 `VOLUME_CONDITION` 能力（配合 `LIST_VOLUMES` 或 `GET_VOLUME`）；两种能力都具备时，外部控制器只会调用 `ListVolumes`。
- 该特性目前只做「告知」：只上报事件，不自动修复，需要人工确认并处理。
- 视反馈与采用情况，团队计划在 1.22 或 1.23 把它推进到 beta。

## 导读

PVC 创建成功、Pod 挂上卷跑起来，Kubernetes 对底层存储的认知就到此为止了：卷被误删、磁盘故障、容量耗尽、文件系统损坏，这些都不会体现在任何 Kubernetes 对象上。卷健康监控补的就是这个盲区——让 CSI 驱动把底层异常通过标准接口报上来，再以事件形式挂到 PVC 或 Pod 上。1.21 的这次更新主要做了一件事：把节点侧的上报逻辑收进 kubelet。文章讲清了控制面侧与节点侧两条路径分别依赖哪些 CSI 能力和 RPC，以及存储厂商要实现支持需要动哪些地方。

---

CSI 卷健康监控特性最初在 1.19 中引入，在 1.21 版本中经历了一次较大的更新。

## 为什么要给 Kubernetes 加上卷健康监控？

如果没有卷健康监控，一个 PVC 被供应并交由 Pod 使用之后，Kubernetes 对底层存储系统中卷的状态一无所知。卷在 Kubernetes 中被供应出来之后，底层存储系统可能发生很多事情。例如：卷在 Kubernetes 之外被误删；卷所在的磁盘发生故障；容量耗尽；磁盘降级导致性能下降，等等。即便卷已经挂载到 Pod 上被应用使用，之后也可能出现问题，例如读/写 I/O 错误、文件系统损坏、卷在 Kubernetes 之外被误卸载等等。出现这类情况时，定位和检测根因非常困难。

卷健康监控对 Kubernetes 用户非常有用。它可以与 CSI 驱动通信，取回底层存储系统检测到的错误；PVC 事件可以被上报给用户，让用户采取行动。例如，如果卷容量耗尽，用户可以发起卷扩容来获得更多空间。

## 什么是卷健康监控？

CSI 卷健康监控允许 CSI 驱动从底层存储系统中检测异常的卷状态，并把它们作为事件上报到 PVC 或 Pod 上。

负责监控卷并上报带卷健康信息事件的 Kubernetes 组件包括：

- Kubelet：除了收集已有的卷统计信息，它还会 watch 该节点上各个 PVC 的卷健康状态。如果某个 PVC 处于异常健康状态，事件会被上报到使用该 PVC 的 Pod 对象上。如果有多个 Pod 使用同一个 PVC，事件会被上报到所有使用该 PVC 的 Pod 上。
- 一个[外部卷健康监控控制器（External Volume Health Monitor Controller）](https://github.com/kubernetes-csi/external-health-monitor)，它 watch 各 PVC 的卷健康状态，并把事件上报到 PVC 上。

注意，这个特性在 Kubernetes 1.19 中首次引入时，节点侧的卷健康监控逻辑是一个外部 agent。在 Kubernetes 1.21 中，节点侧的卷健康监控逻辑从外部 agent 移进了 Kubelet，以避免重复调用 CSI 接口。随着 1.21 中的这一改动，针对 Kubelet 中的卷健康监控逻辑新增了一个 alpha [feature gate](/docs/reference/command-line-tools-reference/feature-gates/) `CSIVolumeHealth`。

目前卷健康监控特性只提供信息，它仅在 PVC 或 Pod 上上报异常的卷健康事件。用户需要查看这些事件并手动修复问题。该特性是通向未来由 Kubernetes 自动（programmatic）检测并解决卷健康问题的一块垫脚石。

下图示意两条上报路径：

{{< figure src="/images/posts/kubernetes/374-volume-health-monitoring-alpha-update/01-health-paths.svg"
    caption="同一个 VolumeCondition，控制面侧由外部控制器调用 ListVolumes / ControllerGetVolume 报成 PVC 事件，节点侧由 kubelet 调用 NodeGetVolumeStats 报成 Pod 事件。" >}}

> 💡 **译注**：为什么 1.21 非要把节点侧逻辑从外部 agent 挪进 kubelet？因为外部 agent 和 kubelet 盯的是同一批卷，两者都要调用 CSI 驱动，同一节点上的同一次健康检查就被做了两遍，驱动厂商要额外维护一条调用路径，出问题时也很难判断到底是谁在查。把逻辑收进 kubelet 之后，节点侧只有一条调用链，`CSIVolumeHealth` 这个 feature gate 也给了集群管理员一个统一开关。

## 如何在 Kubernetes 集群上使用卷健康监控？

要使用卷健康特性，首先要确认你使用的 CSI 驱动支持该特性。参考这份 [CSI 驱动文档](https://kubernetes-csi.github.io/docs/drivers.html)查看哪些 CSI 驱动支持该特性。

要从节点侧启用卷健康监控，需要开启 alpha feature gate `CSIVolumeHealth`。

如果某个 CSI 驱动支持控制面侧的卷健康监控特性，关于异常卷状态的事件会被记录到 PVC 上。

如果某个 CSI 驱动支持控制面侧的卷健康监控特性，用户在部署 External Health Monitor Controller 时把 `enable-node-watcher` flag 设为 true，还可以获得关于节点故障的事件。当检测到节点故障事件时，会在 PVC 上上报一个事件，表明使用该 PVC 的 Pod 位于一个故障节点上。

如果某个 CSI 驱动支持节点侧的卷健康监控特性，关于异常卷状态的事件会被记录到使用相应 PVC 的 Pod 上。

## 作为存储厂商，如何让我的 CSI 驱动支持卷健康？

卷健康监控包含两部分：

- 一个外部卷健康监控控制器，从控制面侧监控卷健康。
- Kubelet，从节点侧监控卷健康。

细节请参见 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)与 [Kubernetes-CSI Driver Developer Guide](https://kubernetes-csi.github.io/docs/volume-health-monitor.html)。

[CSI host path driver](https://github.com/kubernetes-csi/csi-driver-host-path) 中有一个卷健康的示例实现。

### 控制面侧的卷健康监控

要了解如何部署外部卷健康监控控制器，请参见 CSI 文档中的 [CSI external-health-monitor-controller](https://kubernetes-csi.github.io/docs/external-health-monitor-controller.html)。

外部健康监控控制器会调用 `ListVolumes` 或 `ControllerGetVolume` 这两个 CSI RPC 之一；如果检测到异常卷状态，就在 PVC 上报出带消息的 VolumeConditionAbnormal 事件。只有在控制器能力中同时具备 `LIST_VOLUMES` 与 `VOLUME_CONDITION`，或者同时具备 `GET_VOLUME` 与 `VOLUME_CONDITION` 的 CSI 驱动，才支持外部控制器中的卷健康监控。

要从控制面侧实现卷健康特性，CSI 驱动**必须**增加对新增控制器能力的支持。

如果 CSI 驱动支持 `LIST_VOLUMES` 与 `VOLUME_CONDITION` 控制器能力，它**必须**实现控制器 RPC `ListVolumes`，并在响应中上报卷状态。

如果 CSI 驱动支持 `GET_VOLUME` 与 `VOLUME_CONDITION` 控制器能力，它**必须**实现控制器 RPC `ControllerGetVolume`，并在响应中上报卷状态。

如果 CSI 驱动同时支持 `LIST_VOLUMES`、`GET_VOLUME` 与 `VOLUME_CONDITION` 控制器能力，那么外部健康监控控制器只会调用 `ListVolumes` 这个 CSI RPC。

### 节点侧的卷健康监控

Kubelet 会调用 `NodeGetVolumeStats` 这个 CSI RPC；如果检测到异常卷状态，就在 Pod 上报出带消息的 VolumeConditionAbnormal 事件。只有在节点能力中具备 `VOLUME_CONDITION` 的 CSI 驱动，才支持 Kubelet 中的卷健康监控。

要从节点侧实现卷健康特性，CSI 驱动**必须**增加对新增节点能力的支持。

如果 CSI 驱动支持 `VOLUME_CONDITION` 节点能力，它**必须**在节点 RPC `NodeGetVoumeStats` 中上报卷状态。

## 下一步？

视反馈与采用情况而定，Kubernetes 团队计划在 1.22 或 1.23 中把 CSI 卷健康的实现推进到 beta。

我们也在探索如何把卷健康信息用于 Kubernetes 中的自动检测与自动调谐（automatic reconcile）。

## 如何了解更多？

要了解卷健康监控的设计细节，请阅读 [Volume Health Monitor](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1432-volume-health-monitor) 增强提案。

卷健康监控控制器的源码位于 <https://github.com/kubernetes-csi/external-health-monitor>。

关于卷健康检查的更多细节，也可以看 [Container Storage Interface 文档](https://kubernetes-csi.github.io/docs/)。

## 如何参与？

[Kubernetes Slack 的 #csi 频道](https://kubernetes.slack.com/messages/csi)以及任何[标准的 SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 与 CSI 团队的好途径。

我们非常感谢帮助在 1.21 中发布该特性的贡献者。感谢 Yuquan Ren（[NickrenREN](https://github.com/nickrenren)），他在 external health monitor 仓库中实现了最初的卷健康监控控制器与 agent；感谢 Ran Xu（[fengzixu](https://github.com/fengzixu)），他在 1.21 中把卷健康监控逻辑从外部 agent 移到了 Kubelet；特别感谢以下各位提供的深入评审：David Ashpole（[dashpole](https://github.com/dashpole)）、Michelle Au（[msau42](https://github.com/msau42)）、David Eads（[deads2k](https://github.com/deads2k)）、Elana Hashman（[ehashman](https://github.com/ehashman)）、Seth Jennings（[sjenning](https://github.com/sjenning)）和 Jiawei Wang（[Jiawei0227](https://github.com/Jiawei0227)）。

对参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发感兴趣的人，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- 卷健康监控补的是「卷供应之后」的盲区：Kubernetes 此前看不到底层存储的异常，现在能看到并转成事件。
- 两条路径对应两种能力组合：控制面侧走 `ListVolumes` / `ControllerGetVolume` 并把事件挂到 PVC，节点侧走 `NodeGetVolumeStats` 并把事件挂到 Pod。
- 1.21 的改动重点是收口——节点侧逻辑进 kubelet，少一条重复调用链，也多了一个统一开关 `CSIVolumeHealth`。
- 它目前只是「告知」而非「治愈」：事件需要人工看、人工处理，自动化 reconcile 还在探索阶段。
- 对存储厂商来说这是一次需要主动适配的变更：不声明 `VOLUME_CONDITION` 能力，这个特性对你的驱动就是不可见的。
- 排障时先分清事件挂在哪：PVC 上的事件来自控制面侧，Pod 上的事件来自节点侧，这决定了下一步该查驱动还是查节点。
