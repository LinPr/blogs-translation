# Kubernetes v1.36：卷组快照晋升 GA

> 原文标题：Kubernetes v1.36: Moving Volume Group Snapshots to GA
> 原文链接：https://kubernetes.io/blog/2026/05/08/kubernetes-v1-36-volume-group-snapshot-ga/
> 发布日期：2026-05-08
> 原文作者：Xing Yang（VMware by Broadcom）

---

## 核心要点

- 卷组快照（volume group snapshots）走完 v1.27 Alpha → v1.32 Beta → v1.34 第二个 Beta 的路径，在 v1.36 达到 **GA（General Availability）**。
- 三个 API 类型统一升到 `groupsnapshot.storage.k8s.io/v1`：`VolumeGroupSnapshot`、`VolumeGroupSnapshotContent`、`VolumeGroupSnapshotClass`。
- 组内成员由 **label selector** 声明式选出，同组所有卷在同一时间点各取一份快照，因此拿到的是**崩溃一致性**恢复点，而不是各卷时间错开的「伪一致」。
- 恢复时不需要新的组级 API：把组内每个 `VolumeSnapshot` 分别填进 PVC 的 `dataSource`，逐个重建即可。
- 仅支持 CSI 驱动；驱动侧必须实现 group controller 服务与 `CreateVolumeGroupSnapshot` / `DeleteVolumeGroupSnapshot` / `GetVolumeGroupSnapshot` 三个 RPC，并上报 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT` 能力。

## 导读

一份应用的数据往往散在多个卷里——数据卷、日志卷、索引卷。如果按 `VolumeSnapshot` 一个卷一个卷地拍，拍摄时间点不同，恢复出来的多个卷彼此不自洽，应用可能直接起不来。v1.36 让卷组快照 GA：用 label 圈出一组 PVC，一次拿到同一时刻的快照集合，再按快照集合整体恢复。这篇文章讲了为什么要这个能力、三个 API 对象各自的职责、GA 相对 beta 的变化，以及存储厂商要补哪些 CSI 接口。

---

卷组快照在 Kubernetes v1.27 中作为 Alpha 特性[引入](https://kubernetes.io/blog/2023/05/08/kubernetes-1-27-volume-group-snapshot-alpha/)，v1.32 进入 [Beta](https://kubernetes.io/blog/2024/12/18/kubernetes-1-32-volume-group-snapshot-beta/)，v1.34 进入[第二个 Beta](https://kubernetes.io/blog/2025/09/16/kubernetes-v1-34-volume-group-snapshot-beta-2/)。我们很高兴地宣布，在 Kubernetes v1.36 版本中，卷组快照支持已达到 **General Availability（GA）**。

卷组快照依赖一组[组快照扩展 API](https://kubernetes-csi.github.io/docs/group-snapshot-restore-feature.html#volume-group-snapshot-apis)。这些 API 允许用户为一组卷拍摄崩溃一致性（crash-consistent）的快照。在背后，Kubernetes 通过 label selector 把多个 `PersistentVolumeClaim` 对象归组后统一拍摄。一个关键目标是：允许你把这组快照恢复到新的卷上，并基于这个崩溃一致性恢复点恢复工作负载。

该特性仅支持 [CSI](https://kubernetes-csi.github.io/docs/) 卷驱动。

## 卷组快照概览

一些存储系统具备为多个卷创建崩溃一致性快照的能力。组快照表示从多个卷上**在同一时间点**取得的**副本**。组快照既可用于重新填充新卷（用快照数据预置内容），也可用于把已有卷恢复到某个历史状态（由快照表示）。

### 为什么要给 Kubernetes 增加卷组快照？

Kubernetes 的卷插件体系已经提供了强大的抽象，能自动化块存储与文件存储的 provisioning、attach、mount、resize 和 snapshot。支撑这些特性的，是 Kubernetes 对工作负载可移植性的追求。

此前已有 [VolumeSnapshot](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) API，可以为一个持久卷拍快照，以防止数据丢失或损坏。但一些存储系统支持一致性组快照，允许在同一个时间点对多个卷拍照，从而实现写顺序上的一致性。这对包含多个卷的应用极为有用。例如，一个应用可能把数据放在一个卷里、把日志放在另一个卷里。如果这两个卷的快照是在不同时间点拍的，应用就会处于不一致状态，用这些快照恢复后无法正常工作。

你当然可以先让应用静默（quiesce），再逐个顺序拍快照，但这个过程可能很耗时，有时甚至做不到。一致性组支持在**不需要应用静默**的前提下，为一组卷提供崩溃一致性。

![动态创建卷组快照的链路：VolumeGroupSnapshot 用 label selector 声明成员，snapshot controller 解析出 PVC 集合，CSI group controller 在同一时间点对整组卷拍照，结果由 VolumeGroupSnapshotContent 承载并为每个卷各生成一个 VolumeSnapshot。](/images/posts/kubernetes/731-kubernetes-v1-36-volume-group-snapshot-ga/01-create-flow.svg)

### 卷组快照的 Kubernetes API

Kubernetes 对卷组快照的支持依赖三种用于管理快照的 API kind：

VolumeGroupSnapshot
:   由 Kubernetes 用户（或自动化程序）创建，用于请求为多个 persistent volume claim 创建卷组快照。

VolumeGroupSnapshotContent
:   由 snapshot controller 为动态创建的 VolumeGroupSnapshot 创建，包含已 provision 的集群资源（一个组快照）的信息。该对象与其所服务的 VolumeGroupSnapshot 建立一对一绑定。

VolumeGroupSnapshotClass
:   由集群管理员创建，描述卷组快照应当如何创建，包括驱动信息、删除策略等。

这三种 API kind 都定义为 CustomResourceDefinition（CRD）。在 GA 版本中，API 版本已提升为 `v1`。

## GA 有什么新东西？

- `VolumeGroupSnapshot`、`VolumeGroupSnapshotContent`、`VolumeGroupSnapshotClass` 的 API 版本提升为 `groupsnapshot.storage.k8s.io/v1`。
- 基于各 beta 版本的反馈增强了稳定性并修复了缺陷，包括 v1beta2 中为准确上报 `restoreSize` 所做的改进。

## 如何使用 Kubernetes 卷组快照

### 用 Kubernetes 创建新的组快照

一旦定义了 `VolumeGroupSnapshotClass` 对象，并且你有了想一起拍摄的卷，就可以通过创建 `VolumeGroupSnapshot` 对象来请求新的组快照。

给希望归组的 PVC 打上 label：

```
% kubectl label pvc pvc-0 group=myGroup
persistentvolumeclaim/pvc-0 labeled

% kubectl label pvc pvc-1 group=myGroup
persistentvolumeclaim/pvc-1 labeled
```

对于动态 provisioning，必须设置 selector，这样 snapshot controller 才能找到 label 匹配的 PVC 并把它们一起拍摄。

```
apiVersion: groupsnapshot.storage.k8s.io/v1
kind: VolumeGroupSnapshot
metadata:
  name: snapshot-daily-20260422
  namespace: demo-namespace
spec:
  volumeGroupSnapshotClassName: csi-groupSnapclass
  source:
    selector:
      matchLabels:
        group: myGroup
```

动态 provisioning 需要 `VolumeGroupSnapshotClass`：

```
apiVersion: groupsnapshot.storage.k8s.io/v1
kind: VolumeGroupSnapshotClass
metadata:
  name: csi-groupSnapclass
driver: example.csi.k8s.io
deletionPolicy: Delete
```

### 如何用组快照恢复

恢复时，为组快照中的每一个 `VolumeSnapshot` 对象分别请求创建新的 `PersistentVolumeClaim`。对组内所有卷重复这一过程。

![恢复方向：VolumeGroupSnapshotContent 绑定的一组 VolumeSnapshot 逐个回填到新 PVC 的 dataSource。Kubernetes 不提供「整组一起恢复」的原子语义，部分失败的回滚要由上层备份／恢复工具负责。](/images/posts/kubernetes/731-kubernetes-v1-36-volume-group-snapshot-ga/02-restore-flow.svg)

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: examplepvc-restored-2026-04-22
  namespace: demo-namespace
spec:
  storageClassName: example-sc
  dataSource:
    name: snapshot-0962a745b2bf930bb385b7b50c9b08af471f1a16780726de19429dd9c94eaca0
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOncePod
  resources:
    requests:
      storage: 100Mi
```

## 作为存储厂商，如何增加对组快照的支持？

要实现卷组快照特性，CSI 驱动**必须**：

- 实现一个新的 group controller 服务。
- 实现 group controller RPC：`CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot` 和 `GetVolumeGroupSnapshot`。
- 添加 group controller 能力 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT`。

更多细节参见 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)与 [Kubernetes-CSI 驱动开发者指南](https://kubernetes-csi.github.io/docs/)。

> 💡 **译注**：为什么强调「崩溃一致性」而不是「应用一致性」？崩溃一致性等价于「同一瞬间把整机电源拔掉」之后磁盘上的状态——它不保证应用写了一半的事务结构完整，但保证所有卷处在同一个时间断面，恢复后应用可以靠自身的事务日志／WAL 重放把状态补齐。这正是它不需要冻结应用的原因：想拿到更强的应用一致性，仍然得先让应用静默，而组快照把「静默」从硬性前置条件变成了可选优化。

## 如何了解更多

- 卷组快照特性的[设计文档](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot)。
- 卷组快照 API 与 controller 的[代码仓库](https://github.com/kubernetes-csi/external-snapshotter)。
- 关于组快照特性的 CSI [文档](https://kubernetes-csi.github.io/docs/)。

## 如何参与

与所有 Kubernetes 项目一样，这个特性是来自不同背景的众多贡献者共同努力的结果。我代表 SIG Storage，向多年来一步步把这个项目推到 GA 的所有贡献者致以诚挚的感谢：

- Ben Swartzlander ([bswartz](https://github.com/bswartz))
- Cici Huang ([cici37](https://github.com/cici37))
- Darshan Murthy ([darshansreenivas](https://github.com/darshansreenivas))
- Hemant Kumar ([gnufied](https://github.com/gnufied))
- James Defelice ([jdef](https://github.com/jdef))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Madhu Rajanna ([Madhu-1](https://github.com/Madhu-1))
- Manish M Yathnalli ([manishym](https://github.com/manishym))
- Michelle Au ([msau42](https://github.com/msau42))
- Niels de Vos ([nixpanic](https://github.com/nixpanic))
- Leonardo Cecchi ([leonardoce](https://github.com/leonardoce))
- Rakshith R ([Rakshith-R](https://github.com/Rakshith-R))
- Raunak Shah ([RaunakShah](https://github.com/RaunakShah))
- Saad Ali ([saad-ali](https://github.com/saad-ali))
- Wei Duan ([duanwei33](https://github.com/duanwei33))
- Xing Yang ([xing-yang](https://github.com/xing-yang))
- Yati Padia ([yati1998](https://github.com/yati1998))

如果你有兴趣参与 CSI 或 Kubernetes 存储系统的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们始终欢迎新的贡献者。

我们也会定期召开 [Data Protection Working Group 会议](https://github.com/kubernetes/community/tree/master/wg-data-protection)，新参与者随时可以加入讨论。

---

## 总结

- **一句话**：v1.36 把「一组卷同一时刻的快照」做成稳定 API，`groupsnapshot.storage.k8s.io/v1`，动态 provisioning 用 label selector 选成员。
- **适用边界**：只对 CSI 驱动生效；驱动没实现 group controller，卷组快照就建不出来。In-tree 驱动或非 CSI 存储不在覆盖范围内。
- **能力差异**：得到的是崩溃一致性，而非应用一致性。需要严格业务一致性的场景，仍应先静默应用再拍。
- **恢复路径**：没有新增「组恢复」API，恢复是逐卷的——为组内每个 `VolumeSnapshot` 各建一个 PVC，由你的编排逻辑保证要么全建要么全不建。
- **容易踩的坑**：组成员由 label 决定，而不是由创建时显式列出的清单决定——改 label 就等于改组边界。因此组边界最好由上层控制器（如备份工具）在创建快照前固化，不要依赖人工维护 label。
- **升级动作**：从 v1beta2 迁移到 `v1` 需要把 CRD 清单与客户端里的 `apiVersion` 全部改掉。原文只说明版本提升到 `v1`，未交代旧版本是否继续被服务，升级前请对照 release notes 确认转换策略。
