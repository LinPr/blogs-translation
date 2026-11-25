# 使用 Kubernetes 调整持久卷大小

> 原文标题：Resizing Persistent Volumes using Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/07/12/resizing-persistent-volumes-using-kubernetes/
> 发布日期：2018-07-12

---

## 核心要点

- Kubernetes 1.11 把持久卷扩容提升到 **beta**：直接编辑 `PersistentVolumeClaim`（PVC）对象的 `spec.resources.requests.storage` 即可扩大卷，不必再手工操作存储后端，也不必删除并重建 PV/PVC。
- 只支持**变大**，不支持缩小；这是 beta 阶段明确的边界。
- 1.11 起特性门控 `ExpandPersistentVolumes` 与准入控制器 `PersistentVolumeClaimResize` 默认开启；1.11 之前两者都必须手工启用。
- 真正的开关在 StorageClass：必须把 `allowVolumeExpansion` 设为 `true`，只有该 StorageClass 下创建的 PVC 才允许触发扩容，这是管理员控制成本的闸门。
- 块存储（AWS-EBS、GCE-PD、Azure Disk、Cinder、Ceph RBD）在卷扩容后还需要**文件系统扩容**，而这一步要重启引用该卷的 Pod 才能完成；带 `FileSystemResizePending` 条件即是等待重启的信号。
- 1.11 同时引入 alpha 的**在线文件系统扩容**（`ExpandInUsePersistentVolumes`），可在 Pod 运行中完成文件系统扩容，Pod 无需重启。

## 导读

在有状态应用的运维里，「盘满了」曾经是最难处理的一类故障：卷的大小在创建时就钉死，扩容只能停机、拷数据、重建 PVC。1.11 把这个流程压缩成一次 `kubectl edit`，但它同时把一串约束暴露在用户面前——哪些存储插件支持、StorageClass 要不要显式允许、为什么 PVC 已经显示新容量但 `df` 里还是旧的。这篇文章按「声明容量 → 后端扩容 → 节点上扩文件系统」三段拆解这个过程，并给出等待重启时你会在 PVC 上看到的那个条件。读完你能判断一次扩容卡在哪一步。

---

**编者注：本文是 [Kubernetes 1.11 新特性深度系列](https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/)中的一篇。**

在 Kubernetes v1.11 中，持久卷扩容特性升级为 beta。这个特性让用户只要编辑 `PersistentVolumeClaim`（PVC）对象，就能轻松调整已有卷的大小。用户不再需要手工与存储后端打交道，也不必为了把卷变大而删除并重建 PV 和 PVC 对象。持久卷**不支持缩小**。

卷扩容在 v1.8 作为 Alpha 特性引入，v1.11 之前的版本需要同时启用特性门控 `ExpandPersistentVolumes` 和准入控制器 `PersistentVolumeClaimResize`（后者用于阻止对底层存储提供商不支持扩容的 PVC 执行扩容）。在 Kubernetes v1.11 及之后，特性门控和准入控制器都默认启用。

尽管特性默认开启，集群管理员仍必须显式选择允许用户扩容他们的卷。Kubernetes v1.11 为以下 in-tree 卷插件提供了卷扩容支持：AWS-EBS、GCE-PD、Azure Disk、Azure File、Glusterfs、Cinder、Portworx 和 Ceph RBD。一旦管理员确认底层提供商支持卷扩容，就可以在 `StorageClass` 对象中把 `allowVolumeExpansion` 字段设为 `true`，把这能力开放给用户。只有从该 `StorageClass` 创建的 PVC 才被允许触发卷扩容。

```
~> cat standard.yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: standard
parameters:
  type: pd-standard
provisioner: kubernetes.io/gce-pd
allowVolumeExpansion: true
reclaimPolicy: Delete
```

任何从该 `StorageClass` 创建的 PVC 都可以被编辑（如下所示）以请求更多空间。Kubernetes 会把 storage 字段的变更解释为「请求更多空间」，并触发自动的卷扩容。

下图把这个过程拆成四段，注意前两段只是「声明」，真正让容器用到新空间的是最后一段：

{{< figure src="/images/posts/kubernetes/225-resizing-persistent-volumes-using-kubernetes/01-resize-stages.svg"
    caption="PVC 扩容的四段流程：改 PVC 请求 → 门控与准入校验 → 存储后端扩 PV → 节点上扩文件系统，块存储的最后一段依赖 Pod 重启。" >}}

## 文件系统扩容

块存储卷类型（例如 GCE-PD、AWS-EBS、Azure Disk、Cinder 和 Ceph RBD）通常需要在扩容之后再做一次文件系统扩容，扩容后的额外空间才能被 Pod 使用。每当引用该卷的 Pod 重启时，Kubernetes 会自动完成这次文件系统扩容。

网络附加文件系统（如 Glusterfs 和 Azure File）无需重启引用它的 Pod 就能扩容，因为这类系统不需要专门的文件系统扩容。

文件系统扩容必须通过终止使用该卷的 Pod 来触发。具体而言：

- 编辑 PVC，请求更多空间。
- 一旦底层卷被存储提供商扩容，PersistentVolume 对象就会反映出更新后的容量，同时 PVC 上会出现 `FileSystemResizePending` 条件。

你可以通过运行 `kubectl get pvc <pvc_name> -o yaml` 来验证这一点：

```
~> kubectl get pvc myclaim -o yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: myclaim
  namespace: default
  uid: 02d4aa83-83cd-11e8-909d-42010af00004
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 14Gi
  storageClassName: standard
  volumeName: pvc-xxx
status:
  capacity:
    storage: 9G
  conditions:
  - lastProbeTime: null
    lastTransitionTime: 2018-07-11T14:51:10Z
    message: Waiting for user to (re-)start a pod to finish file system resize of
      volume on node.
    status: "True"
    type: FileSystemResizePending
  phase: Bound
```

- 一旦 PVC 带上 `FileSystemResizePending` 条件，就可以重启使用该 PVC 的 Pod，在节点上完成文件系统扩容。重启可以通过删除并重建 Pod 来实现，也可以先把 Deployment 缩容到零再扩容回来。
- 文件系统扩容完成后，PVC 会自动更新为反映新的容量。

扩容文件系统过程中遇到的任何错误，都会以事件的形式出现在 Pod 上。

> 💡 **译注**：为什么「卷已经变大」和「容器能用到新空间」之间要隔一次重启？因为文件系统的大小是在挂载时确定的，kubelet 只有在把这个卷重新挂进容器的那一刻，才有机会去调用 `resize2fs` 或 `xfs_growfs`。所以 `FileSystemResizePending` 不是错误，而是一个明确的「等你去触发」状态——真正要警惕的是它长期不消失：那通常意味着没有 Pod 在用这个 PVC（于是永远不触发），或者节点上的文件系统工具不支持在线/离线扩容该类型。

## 在线文件系统扩容

Kubernetes v1.11 还引入了一个名为在线文件系统扩容的 alpha 特性。这个特性使得卷在被 Pod 使用期间也能扩容文件系统。由于属于 alpha，它需要启用特性门控 `ExpandInUsePersistentVolumes`。该特性受 in-tree 卷插件 GCE-PD、AWS-EBS、Cinder 和 Ceph RBD 支持。启用之后，引用被扩容卷的 Pod 无需重启；文件系统会在使用过程中作为卷扩容的一部分自动调整大小。文件系统扩容只有在 Pod 引用被扩容的卷时才会发生，因此如果没有引用该卷的 Pod 在运行，文件系统扩容就不会发生。

两条路径的差异集中在「要不要重启 Pod」这一件事上：

{{< figure src="/images/posts/kubernetes/225-resizing-persistent-volumes-using-kubernetes/02-offline-vs-online.svg"
    caption="离线扩容依赖 Pod 重启来完成节点上的文件系统扩容，在线扩容（alpha，需 ExpandInUsePersistentVolumes）则在 Pod 运行中完成。" >}}

## 延伸阅读

关于这个特性的更多文档见：<http://k8s.io/docs/concepts/storage/persistent-volumes>。

---

## 总结

- **一次 `kubectl edit` 背后的四段**：改 PVC 请求 → 过特性门控与准入控制器 → 存储提供商扩 PV → 节点上扩文件系统，前三段完成时 PVC 显示新容量但容器还看不到空间。
- **两个默认值别混淆**：1.11 起特性门控与准入控制器默认开启，但 `allowVolumeExpansion` 仍需要管理员在 StorageClass 上显式打开，这是权限也是成本控制。
- **块存储与网络文件系统的差别**：块存储要重启 Pod 才能完成文件系统扩容；NFS 类的 Glusterfs、Azure File 不需要这一步，也就没有 `FileSystemResizePending` 的等待。
- **只能涨不能降**：缩小持久卷不在支持范围内，规划容量时只能是「宁可先小后大」。
- **在线扩容是 alpha**：`ExpandInUsePersistentVolumes` 支持 GCE-PD、AWS-EBS、Cinder、Ceph RBD，省掉重启但也因此少了一次「干净挂载」的保证，引入生产前先评估风险。
- 一句话：扩容的难点不在「改数字」，而在识别出卡在哪一段——看 PVC 的 conditions，比看事件更快定位。
