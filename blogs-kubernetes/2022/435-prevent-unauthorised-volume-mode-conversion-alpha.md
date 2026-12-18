# Kubernetes 1.24：阻止未授权的卷模式转换

> 原文标题：Kubernetes 1.24: Prevent unauthorised volume mode conversion
> 原文链接：https://kubernetes.io/blog/2022/05/18/prevent-unauthorised-volume-mode-conversion-alpha/
> 发布日期：2022-05-18
> 原文作者：Raunak Pradip Shah (Mirantis)

---

## 核心要点

- Kubernetes v1.24 引入一个 alpha 特性：未授权用户不能修改「由已有 `VolumeSnapshot` 创建出来的 PVC」的卷模式（volume mode）。
- 判定「授权」的标准只有一条——对集群级资源 `VolumeSnapshotContents` 拥有 `Update` 或 `Patch` 权限，是否授予由集群管理员决定。
- 放行方式是给对应的 `VolumeSnapshotContent` 打上注解 `snapshot.storage.kubernetes.io/allowVolumeModeChange: "true"`；没有这个注解，转换请求会被拒绝。
- 需要 `snapshot-controller`、`snapshot-validation-webhook` 和 `external-provisioner` 三处同时启用该特性，拦截才真正生效。
- 对预置（pre-provisioned）的 `VolumeSnapshotContent`，还须把 `spec.sourceVolumeMode` 设为 `Filesystem` 或 `Block`，否则无法判断来源卷的模式。
- 该特性并不阻断备份厂商的合法转换，但把「谁能转换」的权限边界显式交回给集群管理员。

## 导读

快照恢复是备份与迁移的常规操作，但 K8s 原先在「从快照建 PVC」时根本不检查卷模式是否与原始卷一致。攻击者若能借这条路径把 Filesystem 快照变成 Block 卷，就等于让节点上的卷插件去暴露一个未经文件系统层校验的原始块设备。1.24 补上的正是这一道校验：默认拦截，例外需显式注解。读完你能知道这道校验拦在哪一步、哪些主体需要额外权限、以及备份厂商的工作流要如何适配。

---

## 问题所在

Kubernetes v1.24 引入了一个 alpha 级别的新特性，用于阻止未授权用户修改集群中「基于已有 [`VolumeSnapshot`](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) 创建出来的 [`PersistentVolumeClaim`](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)」的卷模式。

[Volume Mode](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#volume-mode) 决定一个卷是被格式化成文件系统，还是以原始块设备（raw block device）的形式呈现。

用户可以借助 `VolumeSnapshot` 特性——它从 Kubernetes v1.20 起就已是稳定特性——基于集群中已有的 `VolumeSnapshot` 创建一个 `PersistentVolumeClaim`（简称 PVC）。PVC 的 spec 中包含 `dataSource` 字段，可以指向一个已有的 `VolumeSnapshot` 实例。细节参见[从卷快照创建 PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#create-persistent-volume-claim-from-volume-snapshot)。

在走上面这条路径时，并没有任何逻辑去校验「被快照的原始卷的模式」是否等于「新建卷的模式」。

这就形成了一个安全缺口，让恶意用户有可能去利用宿主操作系统中某个尚不为人知的漏洞。

许多主流存储备份厂商会在备份过程中转换卷模式以提升效率，这使得 Kubernetes 无法把这类操作一刀切地全部阻断——同时也让「区分可信用户与恶意用户」变得更棘手。

下图示意一次 PVC 创建请求沿途会经过的三道关卡：

![从快照创建 PVC 的校验链路：validation webhook 在准入阶段检查注解，external-provisioner 才去调用 CSI 的 CreateVolume。](/images/posts/kubernetes/435-prevent-unauthorised-volume-mode-conversion-alpha/01-mode-check-flow.svg)

> 💡 **译注**：为什么校验点选在 `VolumeSnapshotContent` 而不是 PVC 上？因为 `VolumeSnapshotContent` 是集群级资源，只有真正管理快照的人（通常是备份厂商的控制器或集群管理员）才有权改动它。把「允许改模式」这个开关放在这里，等价于要求操作者先证明自己有能力操作快照本身——权限模型因此收敛到一个已有的、可被 RBAC 精确表达的资源上，而不需要为 PVC 引入新的信任判断。

## 阻止未授权用户转换卷模式

在这个语境下，「授权用户」指的是对 `VolumeSnapshotContents` 拥有 `Update` 或 `Patch` 操作权限的用户——这是一个集群级资源。哪些用户或应用（比如备份厂商）能拿到这些权限，由集群管理员决定。

如果在 `snapshot-controller`、`snapshot-validation-webhook` 和 `external-provisioner` 中[启用](https://kubernetes-csi.github.io/docs/)了这个 alpha 特性，那么当用户基于 `VolumeSnapshot` 创建 PVC 时，未授权用户将不被允许修改该 PVC 的卷模式。

要转换卷模式，授权用户必须执行以下步骤：

1. 找到打算作为新建 PVC 数据源的 `VolumeSnapshot`（位于对应命名空间中）。
2. 找到与上述 `VolumeSnapshot` 绑定的 `VolumeSnapshotContent`。

```
kubectl get volumesnapshot -n <namespace>
```

3. 给该 `VolumeSnapshotContent` 添加注解 [`snapshot.storage.kubernetes.io/allowVolumeModeChange`](https://kubernetes.io/docs/reference/labels-annotations-taints/#snapshot-storage-kubernetes-io-allowvolumemodechange)。
4. 这个注解既可以由软件添加，也可以由授权用户手工添加。`VolumeSnapshotContent` 的注解应形如以下清单片段：

```
kind: VolumeSnapshotContent
metadata:
  annotations:
    - snapshot.storage.kubernetes.io/allowVolumeModeChange: "true"
...
```

**注意**：对于预置（pre-provisioned）的 `VolumeSnapshotContents`，你必须多做一步，把 `spec.sourceVolumeMode` 字段设为 `Filesystem` 或 `Block`，具体取哪个取决于生成该快照的卷的模式。

示例如下：

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshotContent
metadata:
  annotations:
  - snapshot.storage.kubernetes.io/allowVolumeModeChange: "true"
  name: new-snapshot-content-test
spec:
  deletionPolicy: Delete
  driver: hostpath.csi.k8s.io
  source:
    snapshotHandle: 7bdd0de3-aaeb-11e8-9aae-0242ac110002
  sourceVolumeMode: Filesystem
  volumeSnapshotRef:
    name: new-snapshot-test
    namespace: default
```

对每一个需要在备份或恢复过程中转换卷模式的 `VolumeSnapshotContent`，重复步骤 1 到 3。

如果某个 `VolumeSnapshotContent` 对象上已存在上面步骤 4 所示的注解，Kubernetes 就不会阻止卷模式被转换。用户在尝试给任何 `VolumeSnapshotContent` 添加该注解之前，应当牢记这一点。

下图对比同一类请求在两种权限下的不同结局：

![默认拒绝与显式放行：分界点只在于目标 VolumeSnapshotContent 上有没有 allowVolumeModeChange 注解。](/images/posts/kubernetes/435-prevent-unauthorised-volume-mode-conversion-alpha/02-authorized-vs-not.svg)

> 💡 **译注**：注意这个注解的粒度是「快照内容对象」，而不是「某一次特定的转换请求」。一旦某个 `VolumeSnapshotContent` 被打上注解，后续基于它创建 PVC 时 Kubernetes 都不再阻止卷模式转换，校验相当于对该对象整体关闭。原文因此专门提醒「在给任何 `VolumeSnapshotContent` 添加注解之前要记住这一点」——更稳妥的用法是由备份控制器在操作期间临时打上、结束后移除，而不是让它长期停留在一个共享对象的 metadata 里。

## 接下来

[启用这个特性](https://kubernetes-csi.github.io/docs/)，然后告诉我们你的想法！

我们希望这个特性不会干扰既有工作流，同时又能阻止恶意用户利用集群中的安全漏洞。

如果有任何疑问或问题，欢迎加入 [Kubernetes Slack](https://slack.k8s.io/)，在 #sig-storage 频道开一个讨论串。或者，在 CSI external-snapshotter 的[仓库](https://github.com/kubernetes-csi/external-snapshotter)提一个 issue。

---

## 总结

- **它补的是一道缺失的校验，而不是新的功能入口**：从快照建 PVC 的路径一直存在，只是过去没有人检查卷模式是否与来源卷一致。
- **权限边界落在 `VolumeSnapshotContent` 上**：谁能对这个集群级资源做 `Update`/`Patch`，谁就能允许转换；这与「谁能真正操作快照」的语义天然对齐。
- **启用是三处联动**：`snapshot-controller`、`snapshot-validation-webhook`、`external-provisioner` 缺一不可，只开部分组件会出现校验漏洞或功能不可用。
- **预置快照要额外填 `spec.sourceVolumeMode`**：预置的 `VolumeSnapshotContent` 没有真实的来源卷可供推断，必须由人显式声明是 `Filesystem` 还是 `Block`。
- **注解是长期开关，慎用**：加上即对该快照内容对象的全部后续转换生效，最稳妥的做法是操作期间临时添加、结束后移除。
- 一句话概括：把「卷模式能不能改」从一条无人校验的隐式约定，变成一个需要凭 `VolumeSnapshotContent` 写权限来显式授权的动作。
