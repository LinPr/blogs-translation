# Kubernetes 卷快照 Alpha 版进展更新

> 原文标题：Update on Volume Snapshot Alpha for Kubernetes
> 原文链接：https://kubernetes.io/blog/2019/01/17/update-on-volume-snapshot-alpha-for-kubernetes/
> 发布日期：2019-01-17

---

## 核心要点

- 卷快照在 **v1.12 引入 alpha，v1.13 仍是 alpha**，但跟随 CSI spec v1.0 做了破坏性变更：`SnapshotStatus` 枚举被 `boolean ReadyToUse` 取代。
- 改动原因是快照不止"切成"与"切失败"两种状态——异步后处理（上传等）需要一个"已切完但还不能用"的中间态，布尔值比枚举更能表达"还要继续轮询"。
- `VolumeSnapshot` 的 `Ready` 字段同步改名为 `ReadyToUse`；`creation_time` 从 `int64` 改为 `.google.protobuf.Timestamp`，driver 必须跟着改。
- v1.13 新增 `VolumeSnapshotContent` 的 **`DeletionPolicy`**：静态绑定默认 `Retain`，动态供给默认继承 `VolumeSnapshotClass` 的 `Delete`，可在创建后用 `kubectl patch` 改。
- v1.13 新增 **快照在用保护**：被 PVC 当作源使用的 `VolumeSnapshot`、以及绑定了 `VolumeSnapshot` 的 `VolumeSnapshotContent` 都不会被立即删除。
- 快照**只支持 CSI driver**，不支持 in-tree 与 FlexVolume；发布时已有 GCE PD、Ceph RBD、Portworx、DigitalOcean 等 10 个 driver 支持。

## 导读

这篇更新回答的是「v1.12 的 alpha 快照到了 v1.13 变成什么样了」。核心是两件事：一是 CSI spec v1.0 带来的破坏性变更，作者解释了为什么把 `SnapshotStatus` 换成 `ReadyToUse` 会让异步快照的实现更干净；二是新增的 `DeletionPolicy` 与「在用保护」，它们让快照 API 在数据安全上向 PV/PVC 看齐。读完你能判断自己的 driver 是否需要改代码、快照删除后底层数据还在不在，以及为什么有些 `VolumeSnapshot` 删了却一直不消失。

---

卷快照支持作为 alpha 特性在 Kubernetes v1.12 中引入。在 Kubernetes v1.13 中它仍是 alpha 特性，但增加了一些增强，也做了一些破坏性变更。本文总结这些变化。

## 破坏性变更

[CSI spec v1.0](https://github.com/container-storage-interface/spec/releases/tag/v1.0.0) 给卷快照特性带来了几处破坏性变更。CSI driver 维护者在升级 driver 以支持 v1.0 时应当注意这些变化。

## `SnapshotStatus` 被布尔值 `ReadyToUse` 取代

CSI v0.3.0 在 `CreateSnapshotResponse` 中定义了 `SnapshotStatus` 枚举，用于表示快照是 `READY`、`UPLOADING` 还是 `ERROR_UPLOADING`。在 CSI v1.0 中，`SnapshotStatus` 已从 `CreateSnapshotResponse` 中移除，取而代之的是一个 `boolean ReadyToUse`。`ReadyToUse` 为 `true` 表示快照的后处理（例如上传）已经完成，快照可以作为源来创建卷了。

需要做快照后处理的存储系统（例如在快照切出之后还要上传），应当在快照一旦切出时就返回成功的 `CreateSnapshotResponse`，并把 `ReadyToUse` 字段设为 `false`。这表示容器编排系统（CO）可以恢复任何为了切快照而被静默（quiesce）的工作负载。之后 CO 可以反复调用 `CreateSnapshot`，直到 `ReadyToUse` 被置为 `true`，或该调用返回错误表示处理过程中出了问题。CSI 的 `ListSnapshot` 调用配合 `snapshot_id` 过滤也能用来判断快照是否可用，但不推荐这样做，因为它没办法检测处理期间的错误（`ReadyToUse` 字段只会一直保持 `false`）。

CSI external-snapshotter sidecar 容器的 [v1.x.x 版本](https://github.com/kubernetes-csi/external-snapshotter/releases/tag/v1.0.1)已经处理了这一变更——它改为调用 `CreateSnapshot` 而不是 `ListSnapshots` 来检查快照是否可用。driver 维护者在把 driver 升级到 CSI 1.0 时，应当使用与之匹配的 1.0 兼容 sidecar 容器。

为了与 CSI spec 的变更保持一致，`VolumeSnapshot` API 对象中的 `Ready` 字段已改名为 `ReadyToUse`。运行 `kubectl describe volumesnapshot` 查看快照详情时，用户可以看到这一变化。

> 💡 **译注**：为什么非要废掉一个语义清晰的枚举，换成布尔值？因为 `UPLOADING` 和 `ERROR_UPLOADING` 这两个状态把「谁在等」这件事搞混了：把快照切成、让被静默的工作负载立刻恢复，是 CO 最关心的一步；而上传耗时不可控，如果 CO 只能通过「状态是不是 READY」来判断，就没法区分「还没切完」和「切完了在传」。改成 `ReadyToUse=false` 之后，语义变成「切完了，但先别拿去建卷」，CO 恢复工作负载的时机因此提前，轮询 `CreateSnapshot` 也天然能拿到错误信息——这正是 `ListSnapshot` 轮询做不到的。

## 时间戳数据类型

快照的创建时间作为 `VolumeSnapshotContent` API 对象的一部分对 Kubernetes 管理员可见。该字段的值来自 CSI `CreateSnapshotResponse` 中的 `creation_time` 字段。在 CSI v1.0 中，这个 `creation_time` 字段的类型从 `int64` 改成了 [`.google.protobuf.Timestamp`](https://godoc.org/github.com/golang/protobuf/ptypes/timestamp)。driver 维护者在把 driver 升级到 CSI 1.0 时必须做相应修改。CSI external-snapshotter sidecar 容器的 [v1.x.x 版本](https://github.com/kubernetes-csi/external-snapshotter/releases/tag/v1.0.1)已更新以处理这一变更。

## 弃用项

以下 `VolumeSnapshotClass` 参数已弃用，将在未来版本中移除。它们会被下表中 `Replacement` 一列所列的参数取代。

| 已弃用 | 替代参数 |
|--------|----------|
| `csiSnapshotterSecretName` | `csi.storage.k8s.io/snapshotter-secret-name` |
| `csiSnapshotterSecretNameSpace` | `csi.storage.k8s.io/snapshotter-secret-namespace` |

## 新特性

### SnapshotContent 的删除/保留策略

正如[最初宣布快照 alpha 的博客文章](https://kubernetes.io/blog/2018/10/09/introducing-volume-snapshot-alpha-for-kubernetes/)所述，Kubernetes 的快照 API 与 PV/PVC API 类似：就像卷由一对绑定的 PVC 与 PV 表示，快照由一对绑定的 `VolumeSnapshot` 与 `VolumeSnapshotContent` 表示。

对于 PV/PVC 对，当用户用完一个卷时可以删除 PVC。而 PV 上的回收策略决定 PV 的归宿（是被一起删除还是保留）。

在最初的 alpha 版本中，快照不支持指定回收策略。删除快照对象总是导致快照被删除。在 Kubernetes v1.13 中，新增了快照内容的 `DeletionPolicy`。它让管理员可以配置：当 `VolumeSnapshot` 对象被删除后，与之绑定的 `VolumeSnapshotContent` 会怎样。卷快照的 `DeletionPolicy` 可以是 `Retain` 或 `Delete`。如果未指定值，默认值取决于该 `SnapshotContent` 对象是通过静态绑定还是动态供给创建的。

{{< figure src="/images/posts/kubernetes/260-update-on-volume-snapshot-alpha-for-kubernetes/01-snapshot-objects.svg"
    caption="快照的父子对象链：VolumeSnapshot 与 VolumeSnapshotContent 成对绑定，真正的数据在 CSI driver 背后的存储系统里，删除父对象时由 DeletionPolicy 决定内容对象去留。" >}}

### Retain

`Retain` 策略允许对资源进行手工回收。如果 `VolumeSnapshotContent` 是静态创建并绑定的，其默认 `DeletionPolicy` 就是 `Retain`。当 `VolumeSnapshot` 被删除时，`VolumeSnapshotContent` 继续存在，并被视作"已释放"（released）。但它不能绑定到其他 `VolumeSnapshot` 对象，因为它还持有数据。剩下的 API 对象与资源如何清理，由管理员自行决定。

### Delete

`Delete` 策略会启用自动删除：既从 Kubernetes 删除绑定的 `VolumeSnapshotContent` 对象，也删除外部基础设施中对应的存储资产（例如 AWS EBS 快照或 GCE PD 快照等）。动态供给的快照会继承其 [`VolumeSnapshotClass`](/docs/concepts/storage/volume-snapshot-classes/) 的删除策略，该策略默认为 `Delete`。管理员应当按期望的保留策略配置 `VolumeSnapshotClass`。对于单个 `VolumeSnapshotContent`，可以在创建之后通过 patch 对象来改变策略。

下面的示例演示如何检查一个动态供给的 `VolumeSnapshotContent` 的删除策略。

```
$ kubectl create -f ./examples/kubernetes/demo-defaultsnapshotclass.yaml
$ kubectl create -f ./examples/kubernetes/demo-snapshot.yaml
$ kubectl get volumesnapshots demo-snapshot-podpvc -o yaml
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshot
metadata:
  creationTimestamp: "2018-11-27T23:57:09Z"
...
spec:
  snapshotClassName: default-snapshot-class
  snapshotContentName: snapcontent-26cd0db3-f2a0-11e8-8be6-42010a800002
  source:
    apiGroup: null
    kind: PersistentVolumeClaim
    name: podpvc
status:
…
$ kubectl get volumesnapshotcontent snapcontent-26cd0db3-f2a0-11e8-8be6-42010a800002 -o yaml
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshotContent
…
spec:
  csiVolumeSnapshotSource:
    creationTime: 1546469777852000000
    driver: pd.csi.storage.gke.io
    restoreSize: 6442450944
    snapshotHandle: projects/jing-k8s-dev/global/snapshots/snapshot-26cd0db3-f2a0-11e8-8be6-42010a800002
  deletionPolicy: Delete
  persistentVolumeRef:
    apiVersion: v1
    kind: PersistentVolume
    name: pvc-853622a4-f28b-11e8-8be6-42010a800002
    resourceVersion: "21117"
    uid: ae400e9f-f28b-11e8-8be6-42010a800002
  snapshotClassName: default-snapshot-class
  volumeSnapshotRef:
    apiVersion: snapshot.storage.k8s.io/v1alpha1
    kind: VolumeSnapshot
    name: demo-snapshot-podpvc
    namespace: default
    resourceVersion: "6948065"
    uid: 26cd0db3-f2a0-11e8-8be6-42010a800002
```

用户可以用 patch 改变删除策略：

```
$ kubectl patch volumesnapshotcontent snapcontent-26cd0db3-f2a0-11e8-8be6-42010a800002 -p '{"spec":{"deletionPolicy":"Retain"}}' --type=merge

$ kubectl get volumesnapshotcontent snapcontent-26cd0db3-f2a0-11e8-8be6-42010a800002 -o yaml
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshotContent
...
spec:
  csiVolumeSnapshotSource:
...
  deletionPolicy: Retain
  persistentVolumeRef:
    apiVersion: v1
    kind: PersistentVolume
    name: pvc-853622a4-f28b-11e8-8be6-42010a800002
...
```

## 快照对象的在用保护

快照对象在用保护（Snapshot Object in Use Protection）特性的目的是确保正在使用中的快照 API 对象不会被从系统中移除（因为那可能导致数据丢失）。有两种情况需要"在用"保护：

1. 如果一个卷快照正被某个 PersistentVolumeClaim 作为源用于创建卷，它处于活跃使用中。
2. 如果一个 `VolumeSnapshotContent` API 对象绑定到某个 VolumeSnapshot API 对象，该内容对象就被视为在用。

如果用户删除了一个正被 PVC 活跃使用的 `VolumeSnapshot` API 对象，该 `VolumeSnapshot` 对象不会被立即移除。相反，移除操作会被推迟，直到该 `VolumeSnapshot` 不再被任何 PVC 活跃使用。类似地，如果管理员删除了一个绑定到 `VolumeSnapshot` 的 `VolumeSnapshotContent`，该 `VolumeSnapshotContent` 也不会被立即移除，而是推迟到它不再绑定任何 `VolumeSnapshot` 对象时。

## 哪些卷插件支持 Kubernetes 快照？

快照只支持 CSI driver（不支持 in-tree 或 FlexVolume）。要使用 Kubernetes 快照特性，请确保集群上部署了实现了快照能力的 CSI Driver。

截至本文发布时，以下 CSI driver 支持快照：

- [GCE Persistent Disk CSI Driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver)
- [OpenSDS CSI Driver](https://github.com/opensds/nbp/tree/master/csi/server)
- [Ceph RBD CSI Driver](https://github.com/ceph/ceph-csi/tree/master/pkg/rbd)
- [Portworx CSI Driver](https://github.com/libopenstorage/openstorage/tree/master/csi)
- [GlusterFS CSI Driver](https://github.com/gluster/gluster-csi-driver)
- [DigitalOcean CSI Driver](https://github.com/digitalocean/csi-digitalocean)
- [Ember CSI Driver](https://github.com/embercsi/ember-csi)
- [Cinder CSI Driver](https://github.com/kubernetes/cloud-provider-openstack/tree/master/pkg/csi/cinder)
- [Datera CSI Driver](https://github.com/Datera/datera-csi)
- [NexentaStor CSI Driver](https://github.com/Nexenta/nexentastor-csi-driver)

对其他 [driver](https://kubernetes-csi.github.io/docs/drivers.html) 的快照支持仍在推进中，应该很快可用。想进一步了解 CSI 以及如何部署 CSI driver，请阅读《Kubernetes 的容器存储接口（CSI）正式 GA》这篇博文。

## 下一步

视反馈与采用情况而定，Kubernetes 团队计划在 1.15 或 1.16 把 CSI 快照实现推进到 beta。我们感兴趣的特性包括一致性组（consistency groups）、应用一致性快照、工作负载静默（workload quiescing）、原地恢复（in-place restores）等。

## 在哪里能了解更多？

快照 API 与控制器的代码仓库在这里：<https://github.com/kubernetes-csi/external-snapshotter>

快照特性的更多文档见：<http://k8s.io/docs/concepts/storage/volume-snapshots> 与 <https://kubernetes-csi.github.io/docs/>

## 如何参与？

这个项目与整个 Kubernetes 一样，是来自不同背景的众多贡献者共同努力的成果。

特别感谢所有帮助加入 CSI v1.0 支持、并在本版本中改进快照特性的贡献者，包括 Saad Ali（[saadali](https://github.com/saadali)）、Michelle Au（[msau42](https://github.com/msau42)）、Deep Debroy（[ddebroy](https://github.com/ddebroy)）、James DeFelice（[jdef](https://github.com/jdef)）、John Griffith（[j-griffith](https://github.com/j-griffith)）、Julian Hjortshoj（[julian-hj](https://github.com/julian-hj)）、Tim Hockin（[thockin](https://github.com/thockin)）、Patrick Ohly（[pohly](https://github.com/pohly)）、Luis Pabon（[lpabon](https://github.com/lpabon)）、Cheng Xing（[verult](https://github.com/verult)）、Jing Xu（[jingxu97](https://github.com/jingxu97)）、Shiwei Xu（[wackxu](https://github.com/wackxu)）、Xing Yang（[xing-yang](https://github.com/xing-yang)）、Jie Yu（[jieyu](https://github.com/jieyu)）、David Zhu（[davidz627](https://github.com/davidz627)）。

有兴趣参与 CSI 或 Kubernetes 存储系统任一部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们的队伍在快速壮大，始终欢迎新的贡献者。

我们还会定期举行 [SIG-Storage Snapshot 工作组会议](https://docs.google.com/document/d/1qdfvAj5O-tTAZzqJyz3B-yczLLxOiQd-XKpJmTEMazs/edit?usp=sharing)。欢迎新成员加入设计与开发讨论。

---

## 总结

- 这次更新的主轴是「跟上 CSI 1.0」：`SnapshotStatus` 改成 `ReadyToUse`、`creation_time` 改成 protobuf Timestamp，driver 与 sidecar 必须成对升级，混用会直接出错。
- `ReadyToUse` 的设计意图是让 CO 在快照切出的瞬间就恢复被静默的工作负载，把耗时的后处理交给轮询——顺带获得了错误可见性，这是 `ListSnapshots` 方案做不到的。
- `DeletionPolicy` 补齐了快照与 PV/PVC 语义的对称性：静态绑定默认 `Retain`（保守），动态供给默认继承 `VolumeSnapshotClass` 的 `Delete`（省事），二者都可用 `kubectl patch` 事后改。
- 在用保护解释了「删了但没消失」这一常见困惑：被 PVC 引用的 `VolumeSnapshot`、被 `VolumeSnapshot` 绑定的 `VolumeSnapshotContent` 都只是被标记删除、实际移除要等引用解除。
- 适用边界很明确：只有实现快照能力的 CSI driver 才能用，in-tree 与 FlexVolume 一律不行；`VolumeSnapshotClass` 参数还处在从裸键到 `csi.storage.k8s.io/` 前缀键的迁移中间态。
- 一句话概括：v1.13 让快照从「能切」走向「切得安全、删得可控」，但仍是 alpha，API 还会变。
