# Kubernetes 1.26：在挂载阶段把 Pod 的 fsGroup 传递给 CSI 驱动

> 原文标题：Kubernetes 1.26: Support for Passing Pod fsGroup to CSI Drivers At Mount Time
> 原文链接：https://kubernetes.io/blog/2022/12/23/kubernetes-12-06-fsgroup-on-mount/
> 发布日期：2022-12-23
> 原文作者：Fabio Bertinatto (Red Hat), Hemant Kumar (Red Hat)

---

## 核心要点

- 把 `fsGroup` 委托给 CSI 驱动这项能力，1.22 以 alpha 引入、1.25 进入 beta、1.26 正式 GA。
- 触发条件只有一个：CSI 驱动声明 `VOLUME_MOUNT_GROUP` 节点能力，kubelet 发现后就会在 `NodeStageVolumeRequest` 与 `NodePublishVolumeRequest` 中携带 `fsGroup`。
- 得到 `fsGroup` 后，驱动用挂载选项（例如 Azure File 用 `gid`）在卷级别完成归属映射，kubelet 不再递归 chown/chmod 卷内每个文件。
- 一旦驱动接管，CSIDriver 的 `.spec.fsGroupPolicy` 与 Pod 的 `.spec.securityContext.fsGroupChangePolicy` 都不再生效。
- 没声明该能力的驱动行为不变：kubelet 仍按原有策略递归修改文件权限，两种模式可以共存于同一集群。

## 导读

`fsGroup` 一直是 Kubernetes 里「让卷里的文件属于指定组」的标准做法，但它的实现方式是 kubelet 在挂载后递归遍历卷、逐个改属主和权限——文件多的时候这一步能明显拖慢 Pod 启动。更要命的是，有些存储后端根本不支持 POSIX 风格的属主，递归改权限根本无从下手，Azure File 就是典型。1.26 GA 的这项能力把改权限的动作下推给 CSI 驱动，在挂载时用一个 `gid` 挂载选项一次性完成映射。这篇文章讲清三件事：驱动需要声明什么、kubelet 通过哪两个 CSI 调用传递 `fsGroup`、以及哪些既有策略字段会因此失效。

---

`fsGroup` 委托给 CSI 驱动这项能力，最初在 Kubernetes 1.22 以 alpha 引入，在 Kubernetes 1.25 进入 beta。到了 Kubernetes 1.26，我们很高兴地宣布该特性已正式可用（GA）。

在这个版本中，如果你为（Linux）Pod 在[安全上下文](/docs/tasks/configure-pod-container/security-context/#set-the-security-context-for-a-pod)里指定了 `fsGroup`，那么 Pod 各容器内的所有进程都会属于你指定的那个附加组。

在之前的 Kubernetes 版本中，kubelet *总是*会按照你在 Pod 的 `.spec.securityContext.fsGroupChangePolicy` 字段中指定的策略，对卷内文件应用 `fsGroup` 的属主与权限变更。

从 Kubernetes 1.26 开始，CSI 驱动可以选择在卷挂载时应用 `fsGroup` 设置，从而把 kubelet 从「修改这些卷内文件与目录权限」的工作中解放出来。

{{< figure src="/images/posts/kubernetes/481-kubernetes-12-06-fsgroup-on-mount/01-fsgroup-two-paths.svg"
    caption="两条路径的分工：驱动声明 VOLUME_MOUNT_GROUP 时，kubelet 只把 fsGroup 写进 NodeStageVolumeRequest / NodePublishVolumeRequest，由驱动用挂载选项一次生效；未声明时仍走 kubelet 递归改权限的老路。" >}}

## 它是如何工作的？

支持该特性的 CSI 驱动应当声明 [`VOLUME_MOUNT_GROUP`](https://github.com/container-storage-interface/spec/blob/master/spec.md#nodegetcapabilities) 节点能力。

识别到这一信息后，kubelet 会在 Pod 启动期间把 `fsGroup` 信息传递给 CSI 驱动。这是通过 [`NodeStageVolumeRequest`](https://github.com/container-storage-interface/spec/blob/v1.7.0/spec.md#nodestagevolume) 和 [`NodePublishVolumeRequest`](https://github.com/container-storage-interface/spec/blob/v1.7.0/spec.md#nodepublishvolume) 这两个 CSI 调用完成的。

因此，CSI 驱动应当使用*挂载选项*把 `fsGroup` 应用到卷内文件上。举例来说，[Azure File CSIDriver](https://github.com/kubernetes-sigs/azurefile-csi-driver) 就是利用 `gid` 挂载选项，把 `fsGroup` 信息映射到卷内所有文件。

需要注意的是，在上面的例子里，kubelet 不会再直接把权限变更应用到该卷的文件与目录上。此外，两个策略定义也不再起作用：CSIDriver 对象的 `.spec.fsGroupPolicy`，以及 Pod 的 `.spec.securityContext.fsGroupChangePolicy`。

> 💡 **译注**：这里失效的两个策略字段，恰好说明了权责转移的方向。`fsGroupPolicy` 原本是集群管理员对「这个驱动要不要改权限、怎么改」的声明，`fsGroupChangePolicy` 是用户对「什么时候改」的选择（`OnRootMismatch` 只在根目录属主不匹配时才递归改，`Always` 每次都改）。一旦驱动用挂载选项把 gid 直接烤进挂载点，文件权限就不再是「挂载后再修」的结果，而成为挂载本身的一部分——两个字段自然失去了作用对象。这也解释了为什么该特性对 Azure File 这类不支持 POSIX 属主的后端特别有价值：它绕开的不是性能问题，而是能力缺失。

关于该特性内部机制的更多细节，请参阅[增强提案](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/2317-fsgroup-on-mount/)，以及 CSI 开发者文档中的 [CSI Driver `fsGroup` Support](https://kubernetes-csi.github.io/docs/support-fsgroup.html)。

## 为什么它很重要？

如果没有这项特性，在某些存储环境中根本无法把 `fsGroup` 信息应用到文件上。

例如，Azure File 不支持 POSIX 风格的文件属主与权限概念。CSI 驱动只能在卷级别设置文件权限。

## 我该如何使用它？

对用户来说，这项特性基本上是无感的。如果你维护的 CSI 驱动需要支持它，请阅读 [CSI Driver `fsGroup` Support](https://kubernetes-csi.github.io/docs/support-fsgroup.html)，了解如何在你的驱动中支持该特性。

不支持该特性的既有 CSI 驱动会照常工作：它们不会从 kubelet 收到任何 `fsGroup` 信息。除此之外，kubelet 会继续按照 CSIDriver 的 `.spec.fsGroupPolicy` 与相关 Pod 的 `.spec.securityContext.fsGroupChangePolicy` 中指定的策略，为这些卷执行属主与权限变更。

---

## 总结

- 这项 GA 解决的是「能不能」而不只是「快不快」：Azure File 这类没有 POSIX 属主概念的存储，过去无法在文件级别应用 `fsGroup`，现在可以了。
- 开关在驱动一侧，由 `VOLUME_MOUNT_GROUP` 节点能力声明；集群管理员不需要额外打开任何特性门控或字段。
- 传递渠道是 `NodeStageVolumeRequest` 与 `NodePublishVolumeRequest` 两个 CSI 调用，驱动拿到的就是 Pod 里声明的那个 `fsGroup`。
- 接管之后，`.spec.fsGroupPolicy` 与 `.spec.securityContext.fsGroupChangePolicy` 同时失效，排查权限问题时要意识到这两处配置已不再参与决策。
- 升级是安全的：未声明能力的驱动行为完全不变，旧驱动与新驱动可以在同一集群中按各自方式工作。
