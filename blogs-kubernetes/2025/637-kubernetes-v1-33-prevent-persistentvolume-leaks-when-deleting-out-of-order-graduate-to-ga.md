# Kubernetes v1.33：乱序删除导致的 PersistentVolume 泄漏问题正式 GA

> 原文标题：Kubernetes v1.33: Prevent PersistentVolume Leaks When Deleting out of Order graduates to GA
> 原文链接：https://kubernetes.io/blog/2025/05/05/kubernetes-v1-33-prevent-persistentvolume-leaks-when-deleting-out-of-order-graduate-to-ga/
> 发布日期：2025-05-05
> 原文作者：Deepak Kinni（Broadcom）

---

## 核心要点

- 「乱序删除导致 PersistentVolume（PV）泄漏」的修复在 v1.33 晋级正式可用（GA）；它最初在 v1.31 以 beta 形式引入。
- 问题根因：对一对 `Bound` 的 PV-PVC，只有先删 PVC 才会执行回收策略；先删 PV 则回收策略完全不生效，外部存储后端的卷不会释放。
- 修复手段是 finalizer：为 CSI 卷在新的与已有的 PV 上添加 `external-provisioner.volume.kubernetes.io/finalizer`，只有后端存储真正删除后才移除该 finalizer。
- 动态供应的 in-tree 插件卷使用另一个 finalizer：`kubernetes.io/pv-controller`。
- 修复不覆盖**静态供应**的 in-tree 插件卷——这是本 GA 的明确边界。
- 生效前提：集群已升级到 v1.33，且 CSI `external-provisioner` 版本不低于 `5.0.1`。

## 导读

删除顺序这件小事，在存储上会变成真金白银：先删 PV 再删 PVC，回收策略就被跳过了，云上的块设备会一直挂着计费。这个 bug 在 v1.31 以 beta 修掉，v1.33 正式 GA。文章讲清了旧行为为什么出错、finalizer 如何把「删除」改成两阶段、以及哪一类卷仍然不受保护。读完你会知道为什么升级之后 `kubectl delete pv` 偶尔不再立刻返回。

---

我很高兴地宣布，防止[PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)（简称 PV）在乱序删除时发生泄漏的特性，已在 Kubernetes v1.33 中晋级正式可用（General Availability，GA）。这项改进最初在 Kubernetes v1.31 中以 beta 特性引入，它确保你的存储资源被正确回收，避免出现不必要的泄漏。

## 在早先的 Kubernetes 版本中，回收是如何工作的？

[PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Introduction)（简称 PVC）是用户对存储的请求。如果新创建的 PV 或匹配的 PV 被找到，这个 PV 与 PVC 就被认为处于 [Bound](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Binding) 状态。PV 本身由存储后端分配的卷来支撑。

通常，如果要删除卷，预期做法是为已绑定的 PV-PVC 对删除 PVC。然而，先删 PV 再删 PVC 并没有任何限制。

对一对 `Bound` 的 PV-PVC，PV 与 PVC 的删除顺序决定了 PV 的回收策略是否被遵守。如果先删 PVC，回收策略会被遵守；但如果 PV 先于 PVC 被删除，回收策略就不会被执行。这一行为的后果是，外部基础设施中关联的存储资产不会被移除。

![删除顺序决定回收策略是否被执行：先删 PVC 时 Delete 会传递给后端；先删 PV 时控制器已经失去触发回收的入口，后端卷就此残留。](/images/posts/kubernetes/637-kubernetes-v1-33-prevent-persistentvolume-leaks-when-deleting-out-of-order-graduate-to-ga/01-delete-order.svg)

> 💡 **译注**：为什么顺序会决定结果，而不是由 PV 上的 `persistentVolumeReclaimPolicy` 说了算？因为回收动作的触发者是对 PVC 的删除事件——控制器在处理 PVC 被删时，才会去查绑定的 PV 并调用后端的删除接口。PV 对象一旦先被移除，这段逻辑就缺少了入口，回收策略只是留在 YAML 里的一个字段，没有人去读它。

## Kubernetes v1.33 中的 PV 回收策略

随着在 Kubernetes v1.33 中晋级 GA，这个问题现在解决了。即使 PV 先于其绑定的 PVC 被删除，Kubernetes 如今也能可靠地遵守配置的 `Delete` 回收策略。这是通过 finalizer 实现的，确保存储后端按预期释放已分配的存储资源。

### 它是怎么工作的？

对 CSI 卷，新行为通过在新的和已有的 PV 上添加一个 [finalizer](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) `external-provisioner.volume.kubernetes.io/finalizer` 来实现。只有后端存储被删除之后，该 finalizer 才会被移除。finalizer 的添加或移除由 `external-provisioner` 负责。

下面是一个带该 finalizer 的 PV 示例，注意 finalizers 列表里的新条目：

```
kubectl get pv pvc-a7b7e3ba-f837-45ba-b243-dec7d8aaed53 -o yaml
```

```
apiVersion: v1
kind: PersistentVolume
metadata:
  annotations:
    pv.kubernetes.io/provisioned-by: csi.example.driver.com
  creationTimestamp: "2021-11-17T19:28:56Z"
  finalizers:
  - kubernetes.io/pv-protection
  - external-provisioner.volume.kubernetes.io/finalizer
  name: pvc-a7b7e3ba-f837-45ba-b243-dec7d8aaed53
  resourceVersion: "194711"
  uid: 087f14f2-4157-4e95-8a70-8294b039d30e
spec:
  accessModes:
  - ReadWriteOnce
  capacity:
    storage: 1Gi
  claimRef:
    apiVersion: v1
    kind: PersistentVolumeClaim
    name: example-vanilla-block-pvc
    namespace: default
    resourceVersion: "194677"
    uid: a7b7e3ba-f837-45ba-b243-dec7d8aaed53
  csi:
    driver: csi.example.driver.com
    fsType: ext4
    volumeAttributes:
      storage.kubernetes.io/csiProvisionerIdentity: 1637110610497-8081-csi.example.driver.com
      type: CNS Block Volume
    volumeHandle: 2dacf297-803f-4ccc-afc7-3d3c3f02051e
  persistentVolumeReclaimPolicy: Delete
  storageClassName: example-vanilla-block-sc
  volumeMode: Filesystem
status:
  phase: Bound
```

该 [finalizer](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) 会阻止这个 PersistentVolume 从集群中被移除。如前所述，只有当 PV 对象已经从存储后端成功删除之后，finalizer 才会从 PV 对象上被移除。想进一步了解 finalizer，请参阅[用 Finalizer 控制删除](https://kubernetes.io/blog/2021/05/14/using-finalizers-to-control-deletion/)。

![finalizer 把「删除 PV」拆成两阶段：API server 只打上 deletionTimestamp，真正移除对象要等 external-provisioner 删完后端卷并摘掉 finalizer。](/images/posts/kubernetes/637-kubernetes-v1-33-prevent-persistentvolume-leaks-when-deleting-out-of-order-graduate-to-ga/02-finalizer-flow.svg)

类似地，对于动态供应的 in-tree 插件卷，会添加 finalizer `kubernetes.io/pv-controller`。

### 重要提示

该修复**不适用**于静态供应的 in-tree 插件卷。

## 如何启用新行为？

要利用新行为，你必须已经把集群升级到 Kubernetes v1.33，并运行 CSI [`external-provisioner`](https://github.com/kubernetes-csi/external-provisioner) `5.0.1` 或更高版本。该特性在 Kubernetes v1.31 中作为 beta 发布，当时就已默认启用。

## 参考资料

- [KEP-2644](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2644-honor-pv-reclaim-policy)
- [卷泄漏问题](https://github.com/kubernetes-csi/external-provisioner/issues/546)
- [Beta 版本博客](https://kubernetes.io/blog/2024/08/16/kubernetes-1-31-prevent-persistentvolume-leaks-when-deleting-out-of-order/)

## 我该如何参与？

Kubernetes 的 Slack 频道 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)是联系 SIG Storage 与迁移工作组团队的好途径。

特别感谢以下人员提供的深入评审、周全考虑与宝贵贡献：

- Fan Baofa（carlory）
- Jan Šafránek（jsafrane）
- Xing Yang（xing-yang）
- Matthew Wong（wongma7）

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group（SIG）](https://github.com/kubernetes/community/tree/master/sig-storage)。我们的队伍正在快速成长，始终欢迎新的贡献者。

## 总结

- 这不是「删除变慢了」，而是「删除变可信了」：PV 对象现在要等后端卷真正消失才消失，`kubectl delete pv` 卡在 `Terminating` 恰恰说明保护正在生效。
- 判断你的集群是否受保护，看两个条件而不是一个：Kubernetes 版本 ≥ v1.33，以及 `external-provisioner` ≥ `5.0.1`。只升集群不升 provisioner，finalizer 不会被正确摘除，反而可能让 PV 卡住。
- 边界很清楚：静态供应的 in-tree 插件卷不在修复范围内，这类卷仍需人工确认后端资源。
- 与 `kubernetes.io/pv-protection` 区分：那个 finalizer 保护的是「仍被 Pod 使用的 PV 不被误删」，本文这个保护的是「删了 PV 之后后端卷别被忘掉」，两者目的不同但都会让 PV 进入 `Terminating`。
- 排查残留存储时，先看 PV 上是否还有 `external-provisioner.volume.kubernetes.io/finalizer`，再看 external-provisioner 的日志里有没有对应的删除调用失败——泄漏点往往在驱动侧而不是控制器侧。
