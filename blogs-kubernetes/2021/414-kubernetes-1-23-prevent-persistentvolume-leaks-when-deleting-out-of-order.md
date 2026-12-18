# Kubernetes 1.23：乱序删除时如何避免 PersistentVolume 泄漏

> 原文标题：Kubernetes 1.23: Prevent PersistentVolume leaks when deleting out of order
> 原文链接：https://kubernetes.io/blog/2021/12/15/kubernetes-1-23-prevent-persistentvolume-leaks-when-deleting-out-of-order/
> 发布日期：2021-12-15
> 原文作者：Deepak Kinni (VMware)

---

## 核心要点

- 旧版本里，先删 PV 再删 PVC 会导致 `Delete` 回收策略被跳过，PV 对象没了但后端存储资源仍在，只能人工清理——这是长期的资源泄漏。
- v1.23 以 Alpha 引入修复：给 PV 加上 finalizer `external-provisioner.volume.kubernetes.io/finalizer`，只有后端存储真正删除后才移除它，PV 对象因此不会提前消失。
- 启用条件是三件套：集群升到 v1.23、CSI `external-provisioner` 升到 **v4.0.0** 或更高、在 `external-provisioner` 与 `kube-controller-manager` 上都开启 `HonorPVReclaimPolicy` 特性门控。
- 该特性默认关闭，且只覆盖 CSI 卷与 CSI 迁移卷；纯 in-tree 卷仍表现为旧行为，Kubernetes 项目没有为 in-tree 修复此 bug 的计划。
- 一个容易踩的细节：在 1.23 上开启 `HonorPVReclaimPolicy` 但关闭 CSI Migration 时，PV 上已有的该 finalizer 会被移除。

## 导读

PersistentVolume 的回收策略写的是 `Delete`，但它在一种特定操作顺序下会被静默忽略：先删 PV，再删 PVC。此时 PV 对象会被立即移除，控制器没有机会去调后端删除接口，云上的块存储就成了「无主孤儿」，账单照收。这个 bug 存在多年，修复它不能简单地在删除时补一次调用——因为 PV 对象一旦消失，后续就没有对象可以用来记录重试状态。v1.23 的修法借用了 finalizer 机制：让 PV 在被真正清理完之前删不掉。这篇文章逐步复现了旧行为，给出了启用新行为的完整前置条件，并用 YAML 展示了 finalizer 落在什么位置。

---

[PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)（简称 PV）与[回收策略（Reclaim Policy）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#reclaim-policy)相关联。回收策略用来决定在 PV 被删除时，存储后端需要执行哪些动作。当回收策略为 `Delete` 时，预期是存储后端释放掉为该 PV 分配的那份存储资源。本质上，回收策略必须在 PV 删除时被遵守。

在最近的 Kubernetes v1.23 版本中，一个 Alpha 特性让你可以配置集群按这种方式行事，真正遵守所配置的回收策略。

## 以往的 Kubernetes 版本中回收是如何工作的？

[PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Introduction)（简称 PVC）是用户对存储的请求。如果新建了某个 PV，或找到了匹配的 PV，这个 PV 与 PVC 就被视为已[绑定（Bound）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#Binding)。PV 本身由存储后端分配的卷来支撑。

通常情况下，如果要删除卷，预期是先删掉那对已绑定的 PV-PVC 中的 PVC。然而，在删除 PVC 之前就删除 PV，并没有任何限制。

首先，我来演示运行旧版 Kubernetes 的集群上的行为。

#### 取一个已绑定 PV 的 PVC

取一个已有的 PVC `example-vanilla-block-pvc`：

```
kubectl get pvc example-vanilla-block-pvc
```

下面的输出展示了该 PVC 及其 `Bound` 的 PV，PV 显示在 `VOLUME` 列下：

```
NAME                        STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS               AGE
example-vanilla-block-pvc   Bound    pvc-6791fdd4-5fad-438e-a7fb-16410363e3da   5Gi        RWO            example-vanilla-block-sc   19s
```

#### 删除 PV

当我尝试删除一个已绑定的 PV 时，集群会阻塞，`kubectl` 工具不会把控制权交还给 shell；例如：

```
kubectl delete pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

```
persistentvolume "pvc-6791fdd4-5fad-438e-a7fb-16410363e3da" deleted
^C
```

再取这个 PV：

```
kubectl get pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

可以观察到 PV 处于 `Terminating` 状态：

```
NAME                                       CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS        CLAIM                               STORAGECLASS               REASON   AGE
pvc-6791fdd4-5fad-438e-a7fb-16410363e3da   5Gi        RWO            Delete           Terminating   default/example-vanilla-block-pvc   example-vanilla-block-sc            2m23s
```

#### 删除 PVC

```
kubectl delete pvc example-vanilla-block-pvc
```

如果 PVC 删除成功，会看到下面的输出：

```
persistentvolumeclaim "example-vanilla-block-pvc" deleted
```

集群中的 PV 对象也随之被删除。此时再去取该 PV，会发现它已经不存在了：

```
kubectl get pv pvc-6791fdd4-5fad-438e-a7fb-16410363e3da
```

```
Error from server (NotFound): persistentvolumes "pvc-6791fdd4-5fad-438e-a7fb-16410363e3da" not found
```

PV 虽然被删了，底层存储资源却没有被删除，需要人工移除。

总结一下：在某些情形下，与 PersistentVolume 关联的回收策略目前会被忽略。对于一对 `Bound` 的 PV-PVC，PV 与 PVC 的删除顺序决定了回收策略是否被遵守。如果先删 PVC，回收策略会被遵守；但如果先删 PV 再删 PVC，回收策略就不会被执行。这一行为的后果是，外部基础设施中关联的存储资产不会被移除。

## Kubernetes v1.23 中的 PV 回收策略

新行为确保当用户尝试手动删除 PV 时，底层存储对象会从后端被删除。

下图对比了两种删除顺序的结果：

![先删 PVC：控制器看到 PV 仍存在且回收策略为 Delete，正常触发后端删除；先删 PV：旧版本 PV 对象直接消失，回收动作失去触发点，后端卷变成孤儿。](/images/posts/kubernetes/414-kubernetes-1-23-prevent-persistentvolume-leaks-when-deleting-out-of-order/01-delete-order.svg)

#### 如何启用新行为？

要使用新行为，你必须已经把集群升级到 Kubernetes v1.23 版本。需要确保运行的是 CSI [`external-provisioner`](https://github.com/kubernetes-csi/external-provisioner) `4.0.0` 或更高版本。你还必须为 `external-provisioner` 和 `kube-controller-manager` 启用 `HonorPVReclaimPolicy` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

如果你没有使用 CSI driver 来对接存储后端，这个修复不可用。Kubernetes 项目目前没有为 in-tree 存储驱动修复该 bug 的计划：那些 in-tree driver 的未来就是被弃用并迁移到 CSI。

#### 它是怎么工作的？

新行为是通过在新旧 PV 上添加 finalizer `external-provisioner.volume.kubernetes.io/finalizer` 实现的，该 finalizer 只有在后端存储被删除之后才会被移除。

下面是一个带该 finalizer 的 PV 示例，注意 finalizers 列表中的新增项：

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

finalizer 的存在阻止了 PV 对象从集群中被移除。如前所述，只有在该 PV 已从存储后端成功删除之后，这个 finalizer 才会从 PV 对象上移除。想进一步了解 finalizer，请参考[用 Finalizer 控制删除](https://kubernetes.io/blog/2021/05/14/using-finalizers-to-control-deletion/)。

> 💡 **译注**：为什么用 finalizer 而不是在删除路径上「顺手调一次 CSI 删除」？因为后端删除可能失败、可能超时、可能需要重试数十次。如果没有一个持久化的标记，PV 对象一旦被 API server 删掉，控制器就失去了「还有一件事没做完」的记录，重试队列里的条目也无处依附。finalizer 的作用是把「对象存在」这件事本身变成待办清单：只要 finalizer 还在，delete 请求就只能把对象置为 `Terminating`，控制器可以放心地反复重试后端删除，成功后再摘掉 finalizer 放行。这也解释了为什么该修复必须同时升级 `external-provisioner`——finalizer 的摘除逻辑在那里。

#### CSI 迁移的卷怎么办？

该修复同样适用于 CSI 迁移的卷。不过，当 1.23 上启用了 `HonorPVReclaimPolicy` 而 CSI Migration 被关闭时，如果 PV 对象上存在该 finalizer，它会被移除。

### 几个注意事项

1. 该修复只适用于 CSI 卷和迁移卷。in-tree 卷仍表现为旧行为。
2. 该修复在 [external-provisioner](https://github.com/kubernetes-csi/external-provisioner) 中作为 alpha 特性引入，位于特性门控 `HonorPVReclaimPolicy` 之下。该特性默认禁用，需要显式启用。

### 参考资料

- [KEP-2644](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/2644-honor-pv-reclaim-policy)
- [卷泄漏 issue](https://github.com/kubernetes-csi/external-provisioner/issues/546)

### 如何参与？

Kubernetes Slack 频道的 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)是联系 SIG Storage 和迁移工作组团队的好途径。

特别感谢以下人员提出的深刻评审意见、周全考量与宝贵贡献：

- Jan Šafránek (jsafrane)
- Xing Yang (xing-yang)
- Matthew Wong (wongma7)

有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group (SIG)](https://github.com/kubernetes/community/tree/master/sig-storage)。我们正在快速成长，始终欢迎新贡献者。

---

## 总结

- **问题在顺序**：PV 的回收策略并不总是生效，先删 PV 后删 PVC 会让 `Delete` 落空，PV 对象消失了但云盘还在。
- **修复在机制**：靠 `external-provisioner.volume.kubernetes.io/finalizer` 把 PV 对象「钉住」在 `Terminating`，直到后端删除完成；PV 对象因此成了重试的锚点。
- **启用要三处对齐**：Kubernetes v1.23、`external-provisioner` v4.0.0+、`HonorPVReclaimPolicy` 在 provisioner 与 `kube-controller-manager` 两侧都开启，缺一处都不生效。
- **覆盖范围有限**：只对 CSI 卷与 CSI 迁移卷有效，in-tree 卷不修——这也是继续用 in-tree 存储的又一个隐性成本。
- **验收方法**：删除 PV 后观察 `kubectl get pv` 是否停在 `Terminating`，以及后端控制台里对应卷是否随之消失；只看 PV 对象消失很容易误判。
- **注意迁移边界**：在 1.23 上开 `HonorPVReclaimPolicy` 却关着 CSI Migration 时，已有 finalizer 会被摘掉，此时行为会回退到旧逻辑。
