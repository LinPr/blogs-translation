# Kubernetes 1.31：乱序删除 PersistentVolume 时不再泄漏后端存储

> 原文标题：Kubernetes 1.31: Prevent PersistentVolume Leaks When Deleting out of Order
> 原文链接：https://kubernetes.io/blog/2024/08/16/kubernetes-1-31-prevent-persistentvolume-leaks-when-deleting-out-of-order/
> 发布日期：2024-08-16
> 原文作者：Deepak Kinni (Broadcom)

---

## 核心要点

- 在 v1.31 之前，先删 PV 再删 PVC 会让 `reclaimPolicy: Delete` **不被执行**，后端存储卷残留，必须手工清理。
- v1.31 起该修复进入 **beta**：给 PV 加上 finalizer `external-provisioner.volume.kubernetes.io/finalizer`，只有后端存储真正删除后才会被摘掉。
- 使用前提是 **Kubernetes v1.31 + CSI `external-provisioner` 5.0.1 或更高**。
- 动态供应的 in-tree 插件卷同样受保护，靠的是 `kubernetes.io/pv-controller` finalizer；CSI 迁移卷也在覆盖范围内。
- **唯一的空白**：静态供应的 in-tree 插件卷不在修复范围内，仍需人工确认后端资源。
- 删 PVC 先于删 PV 的旧路径本来就正确，这次修复补的是「顺序反过来」的那条路径。

## 导读

PersistentVolume 的回收策略本该在 PV 生命周期结束时兑现，但只要用户先删 PV 再删 PVC，旧版本 Kubernetes 就会让回收策略悄无声息地失效，留下云上真实计费的存储卷。这篇文章用一组 `kubectl` 会话把泄漏复现出来，再解释 v1.31 如何用 finalizer 把「删 API 对象」和「删后端存储」串成有先后依赖的两步。读者能拿到的是：故障的判定方式、版本与组件门槛、以及哪些卷类型仍不在保护范围内。

---

[PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)（简称 PV）与[回收策略（Reclaim Policy）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#reclaim-policy)相关联。回收策略用来决定：当绑定到某个 PV 的 PVC 被删除时，存储后端需要执行哪些动作。当回收策略为 `Delete` 时，预期是存储后端释放为该 PV 分配的存储资源。本质上，回收策略必须在 PV 删除时被兑现。

在最近发布的 Kubernetes v1.31 中，一个 beta 特性让你可以配置集群按这种方式行为，真正兑现所配置的回收策略。

## 在之前的 Kubernetes 版本中回收是如何工作的？

[PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Introduction)（简称 PVC）是用户对存储的请求。如果新建的 PV 或某个匹配的 PV 被找到，这个 PV 与 PVC 就被视为已[绑定](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Binding)。PV 本身由存储后端分配的卷来支撑。

通常，如果要删除卷，预期做法是删除已绑定的 PV-PVC 对中的 PVC。然而，先删 PV 再删 PVC 并没有任何限制。

首先，我会演示旧版本 Kubernetes 集群上的行为。

#### 获取一个已绑定到 PV 的 PVC

获取一个已存在的 PVC `example-vanilla-block-pvc`：

```
kubectl get pvc example-vanilla-block-pvc
```

下面输出展示了该 PVC 及其绑定的 PV；PV 显示在 `VOLUME` 列：

```
NAME                        STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS               AGE
example-vanilla-block-pvc   Bound    pvc-6791fdd4-5fad-438e-a7fb-16410363e3da   5Gi        RWO            example-vanilla-block-sc   19s
```

#### 删除 PV

当我尝试删除一个已绑定的 PV 时，kubectl 会话会阻塞，`kubectl` 工具不会把控制权交还给 shell；例如：

```
kubectl delete pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

```
persistentvolume "pvc-6791fdd4-5fad-438e-a7fb-16410363e3da" deleted
^C
```

#### 查看 PV

```
kubectl get pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

可以看到该 PV 处于 `Terminating` 状态：

```
NAME                                       CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS        CLAIM                               STORAGECLASS               REASON   AGE
pvc-6791fdd4-5fad-438e-a7fb-16410363e3da   5Gi        RWO            Delete           Terminating   default/example-vanilla-block-pvc   example-vanilla-block-sc            2m23s
```

#### 删除 PVC

```
kubectl delete pvc example-vanilla-block-pvc
```

如果 PVC 被成功删除，会看到如下输出：

```
persistentvolumeclaim "example-vanilla-block-pvc" deleted
```

集群中的 PV 对象也随之被删除。此时再去获取该 PV，会发现它已不存在：

```
kubectl get pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

```
Error from server (NotFound): persistentvolumes "pvc-6791fdd4-5fad-438e-a7fb-16410363e3da" not found
```

PV 虽然被删了，底层存储资源却没有被删除，需要人工清理。

归结一下：PersistentVolume 关联的回收策略在某些情况下目前会被忽略。对于一个处于 `Bound` 状态的 PV-PVC 对，PV/PVC 的删除顺序决定了回收策略是否被兑现。如果先删 PVC，回收策略会被兑现；但如果先于 PVC 删除 PV，回收策略就不会被执行。这种行为的结果是，外部基础设施中对应的存储资产没有被移除。

下图对比两种删除顺序的差别：

![同一对 Bound 的 PV/PVC：先删 PVC 时回收流程能正常走完，后端存储被真正删除；先删 PV 时 PV 对象最终消失，但 DeleteVolume 从未被调用，存储卷残留。](/images/posts/kubernetes/596-kubernetes-1-31-prevent-persistentvolume-leaks-when-deleting-out-of-order/01-delete-order.svg)

## Kubernetes v1.31 中的 PV 回收策略

新行为确保：当用户尝试手工删除 PV 时，后端对应的存储对象会被删除。

#### 如何启用新行为？

要享受新行为，你必须把集群升级到 Kubernetes v1.31，并运行 CSI [`external-provisioner`](https://github.com/kubernetes-csi/external-provisioner) 版本 `5.0.1` 或更高。

#### 它是怎么工作的？

对于 CSI 卷，新行为通过在新建和既有 PV 上添加一个 [finalizer](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) `external-provisioner.volume.kubernetes.io/finalizer` 来实现。只有后端存储被删除之后，这个 finalizer 才会被移除。

下面是一个带该 finalizer 的 PV 示例，注意 finalizers 列表里新增的那一项：

```
kubectl get pv pvc-a7b7e3ba-f837-45ba-b243-dec7d8aaed53 -o yaml
```

```
apiVersion: v1
kind: PersistentVolume
metadata:
  annotations:
    pv.kubernetes.io/provisioned-by: csi.vsphere.vmware.com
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
    driver: csi.vsphere.vmware.com
    fsType: ext4
    volumeAttributes:
      storage.kubernetes.io/csiProvisionerIdentity: 1637110610497-8081-csi.vsphere.vmware.com
      type: vSphere CNS Block Volume
    volumeHandle: 2dacf297-803f-4ccc-afc7-3d3c3f02051e
  persistentVolumeReclaimPolicy: Delete
  storageClassName: example-vanilla-block-sc
  volumeMode: Filesystem
status:
  phase: Bound
```

这个 [finalizer](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) 阻止该 PersistentVolume 从集群中被移除。如前所述，只有成功从存储后端删除之后，finalizer 才会从 PV 对象上被移除。想进一步了解 finalizer，请参考 [Using Finalizers to Control Deletion](https://kubernetes.io/blog/2021/05/14/using-finalizers-to-control-deletion/)。

> 💡 **译注**：finalizer 的价值在于把「删除」从一次性动作变成可暂停的状态机。PV 一旦带上这个 finalizer，`kubectl delete pv` 只会给它打上 `deletionTimestamp`，真正的移除被推迟到控制器确认后端已清理——这正好绕开了「对象先消失、回收逻辑再也没机会跑」的时序漏洞，也让删除操作变得可重试、可观察。

下图是 1.31 之后 PV 删除的推进顺序，两个 finalizer 各守一道关：

![删除不再一步到位：pv-protection 挡住仍有 PVC 绑定的 PV，external-provisioner 的 finalizer 则在 DeleteVolume 成功后才会被摘除，PV 对象因此一定晚于后端存储消失。](/images/posts/kubernetes/596-kubernetes-1-31-prevent-persistentvolume-leaks-when-deleting-out-of-order/02-finalizer-sequence.svg)

同样地，对于动态供应的 in-tree 插件卷，会添加 finalizer `kubernetes.io/pv-controller`。

#### CSI 迁移过来的卷呢？

该修复同样适用于 CSI 迁移卷。

### 一些注意事项

该修复不适用于静态供应的 in-tree 插件卷。

### 参考资料

- [KEP-2644](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2644-honor-pv-reclaim-policy)
- [Volume 泄漏 issue](https://github.com/kubernetes-csi/external-provisioner/issues/546)

### 我该如何参与？

Kubernetes Slack 上的 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)是联系 SIG Storage 与迁移工作组团队的好途径。

特别感谢以下各位的深入评审、细致考量与宝贵贡献：

- Fan Baofa (carlory)
- Jan Šafránek (jsafrane)
- Xing Yang (xing-yang)
- Matthew Wong (wongma7)

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group (SIG)](https://github.com/kubernetes/community/tree/master/sig-storage)。我们正在快速成长，始终欢迎新贡献者。

---

## 总结

- **修复的本质**：不是改回收逻辑，而是用 finalizer 给 PV 删除加了一道「后端先行」的闸门，让删除顺序不再影响回收策略是否生效。
- **你的迁移动作**：集群升到 v1.31，同时把 CSI `external-provisioner` 升到 `5.0.1+`；只升集群而不升 provisioner，不会有新行为。
- **仍然要人工兜底的场景**：静态供应的 in-tree 插件卷；这类卷没有对应控制器来添加 finalizer，泄漏风险照旧。
- **运维视角的收益**：以前「先删 PV」会让存储卷变成孤儿、悄悄产生账单；现在 PV 会停在 `Terminating`，卡住本身就是可观测信号。
- **容易误解的点**：finalizer 不会阻止你发起删除，它只是推迟对象真正消失；看到 PV 长时间 `Terminating`，应先查后端 `DeleteVolume` 是否失败，而不是强删 finalizer。
