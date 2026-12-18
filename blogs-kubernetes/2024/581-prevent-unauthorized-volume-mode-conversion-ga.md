# Kubernetes 1.30：阻止未授权的卷模式转换正式可用

> 原文标题：Kubernetes 1.30: Preventing unauthorized volume mode conversion moves to GA
> 原文链接：https://kubernetes.io/blog/2024/04/30/prevent-unauthorized-volume-mode-conversion-ga/
> 发布日期：2024-04-30
> 原文作者：Raunak Pradip Shah (Mirantis)

---

## 核心要点

- 随着 Kubernetes 1.30 发布，「阻止修改由 VolumeSnapshot 创建的 PVC 的卷模式」这一特性**正式可用（GA）**。
- 它堵住的漏洞是：从快照恢复 PVC 时，旧逻辑**不校验原卷模式与新卷模式是否一致**，攻击者可借此触发宿主机操作系统中尚未披露的漏洞。
- 授权边界定在 **VolumeSnapshotContent 的 `update` / `patch` 权限**上——这是集群级资源，只有集群管理员能授予可信用户或备份厂商。
- 放行方式是给 VolumeSnapshotContent 打注解 `snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"`；预置（pre-provisioned）的 VolumeSnapshotContent 还必须额外设置 `spec.sourceVolumeMode`。
- `prevent-volume-mode-conversion` 特性门控在 **external-provisioner `v4.0.0`** 与 **external-snapshotter `v7.0.0`** 中默认启用，未做上述操作的卷模式转换会被拒绝。

## 导读

卷模式（Volume Mode）决定底层卷是以文件系统挂载，还是作为裸块设备交给 Pod。从快照创建 PVC 时，如果允许把 `Filesystem` 快照恢复成 `Block` PVC（或反过来），就等于让一个只读的镜像文件被当作块设备直接读写——这条路径可能触发宿主机层面的漏洞。1.30 的 GA 特性把这件事变成默认拒绝，只给「对 VolumeSnapshotContent 有写权限」的用户留一条显式的、带审计痕迹的注解通道。文章说明了为什么不能一刀切禁止、授权模型如何定义、以及备份厂商需要做哪三步准备。

---

随着 Kubernetes 1.30 的发布，「阻止修改集群中由现有 VolumeSnapshot 创建的 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) 的卷模式」这一特性，已经正式可用（GA）！

## 问题所在

PersistentVolumeClaim 的[卷模式（Volume Mode）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#volume-mode)指的是：存储设备上的底层卷是被格式化成文件系统，还是作为裸块设备呈现给使用它的 Pod。

用户可以借助自 Kubernetes v1.20 起已稳定的 VolumeSnapshot 特性，从集群中已有的 VolumeSnapshot 创建一个 PersistentVolumeClaim（简称 PVC）。PVC 的 spec 里有一个 dataSource 字段，可以指向一个已有的 VolumeSnapshot 实例。关于如何从集群中已有的 VolumeSnapshot 创建 PVC 的更多细节，请参阅[从卷快照创建 PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#create-persistent-volume-claim-from-volume-snapshot)。

在利用上述能力时，并**没有任何逻辑**去校验「被拍快照的那个原始卷的模式」是否与「新建出来的卷的模式」一致。

这就形成了一个安全缺口，让恶意用户有可能利用宿主机操作系统中某个尚未被发现（as-yet-unknown）的漏洞。

不过，允许某些用户执行这种转换是一个合理的使用场景。典型情况下，存储备份厂商会在备份过程中转换卷模式，以便只取回变更块（changed blocks），从而提升操作效率。这让 Kubernetes 无法一刀切地封掉该操作，也带来了「区分可信用户与恶意用户」的难题。

## 阻止未授权用户转换卷模式

在这个语境下，**已授权用户**指的是对 VolumeSnapshotContents（一个集群级资源）拥有执行 **update** 或 **patch** 操作权限的用户。是否只把这些权限授予可信用户或应用（比如备份厂商），由集群管理员决定。除这类已授权用户之外的任何用户，都永远不被允许在从 VolumeSnapshot 创建 PVC 时修改其卷模式。

要转换卷模式，已授权用户必须做以下几步：

1. 在给定命名空间中，确定要用作新创建 PVC 数据源的 VolumeSnapshot。
2. 确定绑定到上述 VolumeSnapshot 的 VolumeSnapshotContent。

```
kubectl describe volumesnapshot -n <namespace> <name>
```

3. 给上述 VolumeSnapshotContent 添加注解 [`snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"`](https://kubernetes.io/docs/reference/labels-annotations-taints/#snapshot-storage-kubernetes-io-allowvolumemodechange)。VolumeSnapshotContent 的 annotations 中必须包含类似下面这样的片段：

```
kind: VolumeSnapshotContent
metadata:
  annotations:
    - snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"
...
```

**注意**：对于预置（pre-provisioned）的 VolumeSnapshotContent，你还需要多做一步：根据该快照来源卷的模式，把 `spec.sourceVolumeMode` 字段设为 `Filesystem` 或 `Block`。

示例如下：

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshotContent
metadata:
  annotations:
  - snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"
  name: <volume-snapshot-content-name>
spec:
  deletionPolicy: Delete
  driver: hostpath.csi.k8s.io
  source:
    snapshotHandle: <snapshot-handle>
  sourceVolumeMode: Filesystem
  volumeSnapshotRef:
    name: <volume-snapshot-name>
    namespace: <namespace>
```

这三步在对象关系上落到这样一条路径：

![从快照创建 PVC 时的卷模式校验：PVC 通过 dataSource 指向 VolumeSnapshot，再找到绑定的 VolumeSnapshotContent 检查注解；没有注解且模式不一致，请求即被拒绝。](/images/posts/kubernetes/581-prevent-unauthorized-volume-mode-conversion-ga/01-verify-path.svg)

对每一个需要在备份或恢复操作期间转换卷模式的 VolumeSnapshotContent，重复步骤 1 到 3。这既可以由软件使用已授权用户的凭据来完成，也可以由已授权用户手动完成。

如果 VolumeSnapshotContent 对象上存在上面所示的那条注解，Kubernetes 就不会阻止卷模式被转换。用户在尝试给任何 VolumeSnapshotContent 添加该注解之前，应当把这一点记在心上。

> 💡 **译注**：这里的设计取舍值得说清楚。为什么用「注解 + 对象级 RBAC」而不是给 PVC 加一个开关、或者查某个白名单配置？因为注解挂在 VolumeSnapshotContent 上，而这是集群级对象、且写入本身就需要 `update`/`patch` 权限——等于让「允许转换」这件事同时成为一次可被 audit log 记录、可被 RBAC 精确限制的写操作。如果放在 PVC 侧，租户就能自己声明「我要转模式」，防护立刻失效；如果放在一个独立的 ConfigMap 白名单里，则会引入第二种需要同步维护的授权源，容易与 RBAC 漂移。

## 需要采取的行动

`prevent-volume-mode-conversion` 特性门控在 external-provisioner `v4.0.0` 与 external-snapshotter `v7.0.0` 中默认启用。除非已执行上面描述的步骤，否则从 VolumeSnapshot 创建 PVC 时，卷模式变更将被拒绝。

## 下一步

要确定哪些 CSI external sidecar 版本支持该特性，请前往 [CSI 文档页面](https://kubernetes-csi.github.io/docs/)。有任何疑问或问题，请加入 [Kubernetes Slack](https://slack.k8s.io/) 并在 #csi 或 #sig-storage 频道发起讨论。或者，在 CSI external-snapshotter 的[仓库](https://github.com/kubernetes-csi/external-snapshotter)里提一个 issue。

---

## 总结

- **防护对象很窄但很关键**：只针对「从 VolumeSnapshot 创建 PVC 时改变卷模式」这一条路径，防的是 `Filesystem` ↔ `Block` 互转可能触发的宿主机漏洞，而非通用的存储安全。
- **授权锚点是 VolumeSnapshotContent**：判断标准是调用方对它有没有 `update` / `patch` 权限，而不是它属于哪个命名空间或哪个 ServiceAccount；这也意味着该权限本质上等价于「允许做卷模式转换」。
- **注解是显式开关**：`snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"` 一旦打上，Kubernetes 就不再拦截；打完等于永久放开该 content，所以文中特别提醒要谨慎操作。
- **预置快照要补一个字段**：pre-provisioned 的 VolumeSnapshotContent 没有真实的来源卷信息，必须手工设置 `spec.sourceVolumeMode` 为 `Filesystem` 或 `Block`，否则校验无从比较。
- **GA 落在 sidecar 版本上**：external-provisioner `v4.0.0` 与 external-snapshotter `v7.0.0` 默认启用该门控，升级这两个 sidecar 时若备份流程依赖改模式，必须先补注解再做升级。
- **一个易踩的坑**：原文示例把 `annotations` 写成了列表形式（`- snapshot.storage...`），而 Kubernetes 中 `annotations` 是字符串 map，实际应用时要去掉短横线，写成 `annotations: {snapshot.storage.kubernetes.io/allow-volume-mode-change: "true"}`。
