# Kubernetes 1.27：卷组快照 API 初探

> 原文标题：Kubernetes 1.27: Introducing An API For Volume Group Snapshots
> 原文链接：https://kubernetes.io/blog/2023/05/08/kubernetes-1-27-volume-group-snapshot-alpha/
> 发布日期：2023-05-08
> 原文作者：Xing Yang（VMware）

---

## 核心要点

- 卷组快照（Volume Group Snapshot）在 Kubernetes v1.27 以 Alpha 特性引入，**只支持 CSI 卷驱动**，非 CSI 的 in-tree 驱动无缘此特性。
- 新增三个 API 对象：`VolumeGroupSnapshot`、`VolumeGroupSnapshotContent`、`VolumeGroupSnapshotClass`，三者都以 CRD 形式交付。
- 用户通过 `spec.source.selector` 这一 label selector 选中一组 PVC，控制器在同一时间点对多个卷取快照，得到跨卷的**崩溃一致性**（crash consistency），而非应用一致性。
- 一个组快照内部会为每个卷各生成一个普通 `VolumeSnapshot`；恢复时逐个以 `dataSource` 创建新 PVC，无法原地回滚已有 PVC。
- CSI 驱动必须实现新的 group controller service 与三个 RPC：`CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot`、`GetVolumeGroupSnapshot`，并声明 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT` 能力。
- 团队计划依据反馈在 1.28 或 1.29 推进到 Beta，后续关注卷复制、复制组、卷放置、应用静默（quiescing）、变更块追踪等方向。

## 导读

单个 `VolumeSnapshot` 解决的是「一个 PVC 怎么备份」，但真实应用往往横跨多个卷——数据在一个卷、日志在另一个卷，两个卷的快照只要时间点不同，恢复出来的应用就是自相矛盾的。这篇文章介绍 Kubernetes 1.27 引入的卷组快照 Alpha API：它用 label selector 把多个 PVC 归成一组，在同一个时间点统一取快照，从而获得跨卷的崩溃一致性。文章交代了三个新 API 对象各自的职责、从创建到恢复的完整 YAML 示例、CSI 驱动侧需要补哪些接口，以及 Alpha 阶段明确不做的事（比如原地回滚）。读完你能判断自己的场景该用手动逐卷快照、应用静默，还是这个组快照 API。

---

## 卷组快照概览

有些存储系统具备对多个卷同时创建崩溃一致性快照的能力。组快照（group snapshot）表示来自多个卷、在**同一时间点**取下的「副本」集合。组快照的用途有两类：一是重新灌装出新卷（用快照数据预填充），二是把已有卷恢复到之前的状态（即快照所代表的状态）。

## 为什么要给 Kubernetes 加卷组快照

Kubernetes 的卷插件系统已经提供了很强的抽象，把块存储与文件存储的供应（provisioning）、挂载（attaching）、挂载点绑定（mounting）、扩容（resizing）和快照（snapshotting）都自动化了。

支撑这些特性的，是 Kubernetes 对工作负载可移植性的追求：Kubernetes 希望在分布式应用与底层集群之间建立一层抽象，使应用不必关心自己跑在哪种集群上，部署应用也不需要任何集群特定的知识。

目前已经有 [`VolumeSnapshot`](/docs/concepts/storage/volume-snapshots/) API，可以给单个持久卷打快照，用于防止数据丢失或损坏。但还有一类快照能力是 `VolumeSnapshot` API 覆盖不到的。

部分存储系统支持一致性组快照，允许在同一时间点对多个卷取快照，从而实现写入顺序上的一致性。这对拥有多个卷的应用很有价值。举例来说，某应用把数据放在一个卷、把日志放在另一个卷；如果数据卷和日志卷的快照是在不同时刻取的，那么应用就是不一致的，一旦灾难发生、从这个状态恢复，应用将无法正常工作。

确实，你也可以先让应用静默（quiesce），逐个对应用涉及的卷取单独快照，全部取完后再解除静默。这样得到的是**应用一致性**快照。

但有时应用根本无法静默，或者静默的代价太高、只能低频执行。相比一次一致性组快照，逐个取单独快照也可能更耗时。出于这些原因，一些用户并不想频繁做应用静默。例如某用户可能希望每周做一次带应用静默的备份，每晚做一次不带静默的备份，但要求这每晚的备份具备跨卷的崩溃一致性——组快照正好提供这一点。

## Kubernetes 卷组快照 API

Kubernetes 卷组快照引入了[三个新的 API 对象](https://github.com/kubernetes-csi/external-snapshotter/blob/master/client/apis/volumegroupsnapshot/v1alpha1/types.go)来管理快照：

- **`VolumeGroupSnapshot`**：由 Kubernetes 用户（或用户自己的自动化）创建，用于请求对多个 PersistentVolumeClaim 创建一个卷组快照。它包含卷组快照操作的信息，例如快照取下的时间戳、是否已就绪可用。创建与删除这个对象，分别代表「想创建一个集群资源（组快照）」与「想删除它」的意愿。

- **`VolumeGroupSnapshotContent`**：由 snapshot controller 为动态创建的 `VolumeGroupSnapshot` 创建。它包含卷组快照的信息，其中包括卷组快照 ID。这个对象代表集群上一个已被供应的资源（组快照）。`VolumeGroupSnapshotContent` 与为它创建的 `VolumeGroupSnapshot` 之间是一对一绑定关系。

- **`VolumeGroupSnapshotClass`**：由集群管理员创建，描述卷组快照应当如何创建，包括驱动信息、删除策略等。

这三个 API kind 都定义为 CustomResourceDefinition（CRD）。CSI 驱动要支持卷组快照，这些 CRD 必须安装在集群里。

> 💡 **译注**：为什么不直接对每个 PVC 各打一个 `VolumeSnapshot`？因为两次 API 调用之间存在时间窗口，卷 A 的快照可能比卷 B 早几百毫秒，跨卷的写入顺序（比如「先写日志再写数据」）在恢复时就被打破，恢复出来的数据可能引用到日志里不存在的记录。组快照把这个时间窗口交给存储系统在内部消掉，这也是为什么它必须由 CSI 驱动实现、而不是在 Kubernetes 侧拼装。

## 如何使用 Kubernetes 卷组快照

卷组快照实现在 [external-snapshotter](https://github.com/kubernetes-csi/external-snapshotter) 仓库里。实现这个特性意味着新增或改动了几处组件：

- 新增 `VolumeGroupSnapshot` 以及两个配套 API 的 CustomResourceDefinition。
- 在公共 snapshot controller 中加入卷组快照的控制器逻辑。
- 在公共 snapshot validation webhook 中加入卷组快照的校验逻辑。
- 在 snapshotter sidecar 控制器中加入发起 CSI 调用的逻辑。

卷快照控制器、CRD 与校验 webhook 是**每个集群部署一份**的，而 sidecar 是**每个 CSI 驱动自带**的。

因此，把卷快照控制器、CRD 与校验 webhook 作为集群插件来部署是合理的。我强烈建议 Kubernetes 发行商在各自的集群管理流程里一并打包部署这三者（与具体 CSI 驱动无关）。

### 用 Kubernetes 创建一个新的组快照

一旦定义好 `VolumeGroupSnapshotClass` 对象，并且有了想一起打快照的卷，就可以通过创建 `VolumeGroupSnapshot` 对象来请求一个新的组快照。

组快照的 source 决定底层组快照是动态创建，还是复用一份预先存在的 `VolumeGroupSnapshotContent`。

预先存在的 `VolumeGroupSnapshotContent` 由集群管理员创建，其中包含存储系统上真实卷组快照的细节，可供集群用户使用。

组快照的 source 中必须设置下列成员之一：

- `selector`——针对将被归组一起打快照的 PersistentVolumeClaim 的标签查询。这个 labelSelector 会去匹配加在 PVC 上的标签。
- `volumeGroupSnapshotContentName`——指定一个预先存在的 `VolumeGroupSnapshotContent` 对象的名字，该对象代表一份已有的卷组快照。

下面的例子里有两个 PVC。

```
NAME        STATUS    VOLUME                                     CAPACITY   ACCESSMODES   AGE
pvc-0       Bound     pvc-a42d7ea2-e3df-11ed-b5ea-0242ac120002   1Gi        RWO           48s
pvc-1       Bound     pvc-a42d81b8-e3df-11ed-b5ea-0242ac120002   1Gi        RWO           48s
```

给这两个 PVC 打标签。

```
% kubectl label pvc pvc-0 group=myGroup
persistentvolumeclaim/pvc-0 labeled

% kubectl label pvc pvc-1 group=myGroup
persistentvolumeclaim/pvc-1 labeled
```

动态供应场景下必须设置 selector，这样 snapshot controller 才能找到标签匹配、需要一起打快照的 PVC。

```
apiVersion: groupsnapshot.storage.k8s.io/v1alpha1
kind: VolumeGroupSnapshot
metadata:
  name: new-group-snapshot-demo
  namespace: demo-namespace
spec:
  volumeGroupSnapshotClassName: csi-groupSnapclass
  source:
    selector:
      matchLabels:
        group: myGroup
```

在 `VolumeGroupSnapshot` 的 spec 里，用户可以指定 `VolumeGroupSnapshotClass`，其中含有「应该用哪个 CSI 驱动来创建这份组快照」的信息。

卷组快照创建过程中，会一并创建两个独立的卷快照。

```
snapshot-62abb5db7204ac6e4c1198629fec533f2a5d9d60ea1a25f594de0bf8866c7947-2023-04-26-2.20.4
snapshot-2026811eb9f0787466171fe189c805a22cdb61a326235cd067dc3a1ac0104900-2023-04-26-2.20.4
```

{{< figure src="/images/posts/kubernetes/511-kubernetes-1-27-volume-group-snapshot-alpha/01-group-snapshot-api.svg"
    caption="卷组快照的控制面链路：用户创建 VolumeGroupSnapshot，snapshot controller 生成一对一的 VolumeGroupSnapshotContent，external-snapshotter sidecar 再把它翻译成对 CSI 驱动的调用。" >}}

### 如何用组快照在 Kubernetes 中恢复

恢复时，用户可以请求从一个属于某 `VolumeGroupSnapshot` 的 `VolumeSnapshot` 对象创建新的 PersistentVolumeClaim。这会触发供应一个新卷，并用指定快照的数据预填充它。用户需要重复这一步，直到组快照内的所有快照都各自建出一个卷为止。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc0-restore
  namespace: demo-namespace
spec:
  storageClassName: csi-hostpath-sc
  dataSource:
    name: snapshot-62abb5db7204ac6e4c1198629fec533f2a5d9d60ea1a25f594de0bf8866c7947-2023-04-26-2.20.4
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

## 作为存储厂商，如何为我的 CSI 驱动加上组快照支持

要实现卷组快照特性，CSI 驱动**必须**：

- 实现一个新的 group controller service。
- 实现 group controller 的 RPC：`CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot` 和 `GetVolumeGroupSnapshot`。
- 声明 group controller 能力 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT`。

更多细节参见 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)与 [Kubernetes-CSI 驱动开发者指南](https://kubernetes-csi.github.io/docs/)。

（原文该段开头在源页面即已残缺、只剩半句，此处按可见内容翻译。）为了让编写 CSI Volume Driver 尽可能简单，它提供了一套建议的机制来部署容器化的 CSI driver，以简化这一过程。

作为这套推荐部署流程的一部分，Kubernetes 团队提供了一系列 sidecar（辅助）容器，其中包括 [external-snapshotter sidecar 容器](https://kubernetes-csi.github.io/docs/external-snapshotter.html)——它已经更新，支持卷组快照。

external-snapshotter 会监听 Kubernetes API server 上的 `VolumeGroupSnapshotContent` 对象，并针对 CSI endpoint 触发 `CreateVolumeGroupSnapshot` 与 `DeleteVolumeGroupSnapshot` 操作。

> 💡 **译注**：这里的分工是理解整个特性的关键。控制器、CRD、webhook 是集群级组件，理解「组快照」这个抽象的通用语义；真正的存储语义（怎么在阵列上原子地打多个卷的快照）只有各家的 CSI 驱动知道，所以由每个驱动自带的 sidecar 去实现。这样一来，Kubernetes 侧不必为每个存储厂商写代码，而厂商也只需实现三个 RPC。

## 有哪些限制

Kubernetes 卷组快照的 Alpha 实现有以下限制：

- 不支持把已有 PVC 回滚到快照所代表的早期状态（只支持从快照供应新卷）。
- 除存储系统自身提供的保证（例如崩溃一致性）之外，不提供任何应用一致性保证。关于应用一致性的更多讨论，见这份[文档](https://github.com/kubernetes/community/blob/master/wg-data-protection/data-protection-workflows-white-paper.md#quiesce-and-unquiesce-hooks)。

## 下一步

视反馈与采用情况，Kubernetes 团队计划在 1.28 或 1.29 把 CSI 组快照实现推进到 Beta。我们感兴趣、希望支持的特性包括卷复制（volume replication）、复制组、卷放置、应用静默、变更块追踪（changed block tracking）等。

## 如何了解更多

- 卷组快照特性的[设计文档](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot)。
- 卷组快照 API 与控制器所在的[代码仓库](https://github.com/kubernetes-csi/external-snapshotter)。
- 关于组快照特性的 CSI [文档](https://kubernetes-csi.github.io/docs/)。

## 如何参与

这个项目与整个 Kubernetes 一样，是来自不同背景的众多贡献者共同努力的结果。我谨代表 SIG Storage，向过去几个季度里挺身而出、帮助项目走到 Alpha 的贡献者致以诚挚谢意：

- Alex Meade（[ameade](https://github.com/ameade)）
- Ben Swartzlander（[bswartz](https://github.com/bswartz)）
- Humble Devassy Chirammal（[humblec](https://github.com/humblec)）
- James Defelice（[jdef](https://github.com/jdef)）
- Jan Šafránek（[jsafrane](https://github.com/jsafrane)）
- Jing Xu（[jingxu97](https://github.com/jingxu97)）
- Michelle Au（[msau42](https://github.com/msau42)）
- Niels de Vos（[nixpanic](https://github.com/nixpanic)）
- Rakshith R（[Rakshith-R](https://github.com/Rakshith-R)）
- Raunak Shah（[RaunakShah](https://github.com/RaunakShah)）
- Saad Ali（[saad-ali](https://github.com/saad-ali)）
- Thomas Watson（[rbo54](https://github.com/rbo54)）
- Xing Yang（[xing-yang](https://github.com/xing-yang)）
- Yati Padia（[yati1998](https://github.com/yati1998)）

我们也要感谢所有其他为项目做出贡献的人，包括协助评审 [KEP](https://github.com/kubernetes/enhancements/pull/1551) 和 [CSI 规范 PR](https://github.com/container-storage-interface/spec/pull/519) 的同学。

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任一环节的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们始终欢迎新的贡献者。

我们还定期举行 [Data Protection Working Group 会议](https://docs.google.com/document/d/15tLCV3csvjHbKb16DVk-mfUmFry_Rlwo-2uG6KNGsfw/edit)，欢迎新面孔参加讨论。

## 总结

- **解决的问题**：跨多个卷的一致性快照。单个 `VolumeSnapshot` 只能保证一个卷，逐卷依次取快照会产生时间差，恢复时数据卷与日志卷对不上；组快照把「同一时间点」这件事交给存储系统保证。
- **能保证什么、不能保证什么**：只保证崩溃一致性（crash consistency），不保证应用一致性。需要应用一致性的场景仍应走「静默—快照—解除静默」的流程，或接受更低的频率。
- **三个对象的分工**：`VolumeGroupSnapshot` 是用户意图（含 selector），`VolumeGroupSnapshotContent` 是集群侧的已供应资源（含存储系统上的组快照 ID，一对一绑定），`VolumeGroupSnapshotClass` 是管理员定义的驱动与删除策略。
- **恢复是逐卷的**：组快照内部仍是每卷一个 `VolumeSnapshot`，恢复时要为每个快照分别创建 PVC，再在新 PVC 上重建应用。不存在「一键把整个组还原」的 API。
- **迁移与兼容的坑**：Alpha 阶段不支持把已有 PVC 原地回滚到快照状态，只支持供应新卷；同时该特性强依赖 CSI，非 CSI 驱动、以及低于外部快照器相应版本的组件组合都不适用。
- **一句话**：这是 Kubernetes 存储侧把「多卷原子的时间点」变成第一类 API 的第一步，Alpha 可用但不宜用于生产备份策略。

