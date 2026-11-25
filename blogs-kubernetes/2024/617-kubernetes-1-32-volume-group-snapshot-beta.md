# Kubernetes 1.32：卷组快照（Volume Group Snapshot）进入 Beta

> 原文标题：Kubernetes 1.32: Moving Volume Group Snapshots to Beta
> 原文链接：https://kubernetes.io/blog/2024/12/18/kubernetes-1-32-volume-group-snapshot-beta/
> 发布日期：2024-12-18
> 原文作者：Xing Yang (VMware by Broadcom)

---

## 核心要点

- 卷组快照在 Kubernetes 1.27 以 Alpha 引入，v1.32 晋升为 **beta**；它依赖一组[组快照扩展 API](https://kubernetes-csi.github.io/docs/group-snapshot-restore-feature.html#volume-group-snapshot-apis)，可为一组卷打出崩溃一致性（crash consistent）快照。
- 分组靠 PVC 上的 **label selector** 完成：控制器按 selector 找到匹配的 PVC，再交给存储系统在同一时间点统一打快照，用于恢复整套工作负载。
- 只支持 [CSI](https://kubernetes-csi.github.io/docs/) 卷驱动；驱动必须实现新的 group controller service，以及 `CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot`、`GetVolumeGroupSnapshot` 三个 RPC 和 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT` 能力位。
- 三个 API 类型 `VolumeGroupSnapshot`、`VolumeGroupSnapshotContent`、`VolumeGroupSnapshotClass` 都是 CRD，`Content` 与前两者分别一对一绑定。
- Beta 的实质变化：CSI 规范里的 VolumeGroupSnapshot 升到 GA（[v1.11.0](https://github.com/container-storage-interface/spec/releases/tag/v1.11.0)）；校验 webhook 被移除（逻辑迁入 CRD 校验规则，要求 Kubernetes 1.25+）；`enable-volumegroup-snapshot` 开关换成特性门控 `CSIVolumeGroupSnapshot`（beta 但默认关闭）；派生单个快照的逻辑从 CSI snapshotter 收归公共 snapshot-controller。
- 限制：不支持把已有 PVC 回滚到快照状态，只支持从快照**新建**卷；除存储系统自身保证外，无应用一致性保证。

## 导读

单个 `VolumeSnapshot` 只能保证一个卷的时间点，而真实应用的数据往往横跨多个卷——数据卷一个、日志卷一个，分开打快照就会得到互相矛盾的恢复点。要做到应用一致，常规做法是先 quiesce 应用、逐个打、再解除，但 quiesce 可能很慢甚至根本做不到。卷组快照解决的是这一段：让存储系统在同一时间点对一组卷打崩溃一致性快照。v1.32 把这个特性推到 beta，同时把「谁能派生单个快照」这件事从 sidecar 收归公共控制器，并去掉了校验 webhook。

---

卷组快照在 Kubernetes 1.27 发行版中以 Alpha 特性[引入](/blog/2023/05/08/kubernetes-1-27-volume-group-snapshot-alpha/)。最近发布的 Kubernetes v1.32 把这一支持推进到 **beta**。卷组快照的支持依赖一组[组快照扩展 API](https://kubernetes-csi.github.io/docs/group-snapshot-restore-feature.html#volume-group-snapshot-apis)。这些 API 允许用户对一组卷拍摄崩溃一致性快照。在底层，Kubernetes 使用 label selector 把多个 PersistentVolumeClaim 归为一组进行快照。一个关键目标是：让你能把这一组快照恢复到新卷上，并基于一个崩溃一致性的恢复点恢复工作负载。

该新特性仅支持 [CSI](https://kubernetes-csi.github.io/docs/) 卷驱动。

## 卷组快照概览

一些存储系统具备为多个卷创建崩溃一致性快照的能力。组快照代表在**同一时间点**从多个卷取得的*副本*。组快照既可用于补水（rehydrate）新的卷（用快照数据预填充），也可用于把已有卷恢复到某个先前状态（即这些快照所代表的状态）。

## 为什么要给 Kubernetes 增加卷组快照？

Kubernetes 的卷插件系统已经提供了强大的抽象，能自动化完成块存储与文件存储的供给、挂载、扩容和快照。

支撑所有这些特性的，是 Kubernetes 对工作负载可移植性的追求：Kubernetes 希望在分布式应用与底层集群之间建立一层抽象，使应用可以对所运行集群的具体细节无感知，应用部署也不依赖任何集群特定的知识。

此前已经有 [VolumeSnapshot](/docs/concepts/storage/volume-snapshots/) API，能够为单个持久卷拍摄快照，用于防止数据丢失或数据损坏。但有些快照功能并不在 VolumeSnapshot API 的覆盖范围内。

一些存储系统支持一致性组快照，允许在同一时间点从多个卷拍摄快照，从而实现写序一致性。这对包含多个卷的应用很有用。例如，一个应用可能把数据存在一个卷上，把日志存在另一个卷上。如果数据卷和日志卷的快照是在不同时间拍摄的，那么应用就不一致；一旦灾难发生、从这些快照恢复，应用将无法正常工作。

确实，你可以先 quiesce 应用，再对应用所涉及的每个卷依次单独打快照，全部打完之后再解除 quiesce。这样得到的是应用一致性快照。

但有时应用 quiesce 的代价太高，以至于你希望降低它的频率；也可能根本不可能对应用做 quiesce。例如，用户可能希望每周做一次带应用 quiesce 的备份，而每晚做一次不做 quiesce、但依赖一致组支持的备份——后者在组内所有卷之间提供崩溃一致性。

## Kubernetes 的卷组快照 API

Kubernetes 对*卷组快照*的支持依赖三个用于管理快照的 API 类型：

| API 类型 | 说明 |
|---|---|
| `VolumeGroupSnapshot` | 由 Kubernetes 用户（也可能由你自己的自动化）创建，用于请求为多个持久卷声明创建卷组快照。它包含卷组快照操作的信息，例如拍摄时间戳、是否已可使用。创建和删除该对象，代表希望创建或删除一个集群资源（即组快照）。 |
| `VolumeGroupSnapshotContent` | 由 snapshot controller 为动态创建的 VolumeGroupSnapshot 创建。它包含卷组快照的信息，其中包括卷组快照 ID。该对象代表集群上一个已被供给的资源（即组快照）。VolumeGroupSnapshotContent 与为它所创建的那个 VolumeGroupSnapshot 以一对一映射绑定。 |
| `VolumeGroupSnapshotClass` | 由集群管理员创建，用于描述卷组快照应如何创建，包括驱动信息、删除策略等。 |

这三个 API 类型被定义为 [CustomResourceDefinition](/docs/concepts/extend-kubernetes/api-extension/custom-resources/)（CRD）。为了让 CSI 驱动支持卷组快照，这些 CRD 必须安装在 Kubernetes 集群中。

下图展示三者之间的关系：

{{< figure src="/images/posts/kubernetes/617-kubernetes-1-32-volume-group-snapshot-beta/01-group-snapshot-apis.svg"
    caption="VolumeGroupSnapshotClass 提供 driver 与删除策略模板，VolumeGroupSnapshot 是用户侧的请求，VolumeGroupSnapshotContent 才是控制器真正供给出来的集群资源。" >}}

## 支持卷组快照需要哪些组件

卷组快照在 [external-snapshotter](https://github.com/kubernetes-csi/external-snapshotter) 仓库中实现。实现卷组快照意味着新增或修改若干组件：

- 为 VolumeGroupSnapshot 及另外两个支撑 API 新增 CustomResourceDefinition。
- 把卷组快照的控制器逻辑加入公共的 snapshot controller。
- 在 snapshotter sidecar 控制器中加入发起 CSI 调用的逻辑。

volume snapshot controller 与 CRD 在每个集群中部署一次，而 sidecar 则与每个 CSI 驱动一起打包。

因此，把 volume snapshot controller 与 CRD 作为集群插件（cluster addon）部署是合理的做法。

Kubernetes 项目建议各 Kubernetes 发行版把 volume snapshot controller 与 CRD 纳入其集群管理流程统一打包部署（独立于任何 CSI 驱动）。

下图展示一次卷组快照创建时的调用链：

{{< figure src="/images/posts/kubernetes/617-kubernetes-1-32-volume-group-snapshot-beta/02-group-snapshot-flow.svg"
    caption="Beta 之后，由公共 snapshot-controller 负责派生单个 VolumeSnapshot 及其 Content，sidecar 只保留转发 CSI 调用的职责。" >}}

> 💡 **译注**：为什么要把「派生单个快照」的逻辑从 sidecar 挪到公共控制器？因为副作用应该发生在**一个**地方。此前 sidecar 会创建 VolumeGroupSnapshotContent、同时又创建一组 VolumeSnapshot，等于让每个 CSI 驱动各自处理一遍 API 的创建与绑定逻辑；逻辑分散在 N 个 sidecar 里，任何一处出错都会留下孤儿对象或错误的绑定。收归公共控制器后，VolumeGroupSnapshot 到 Content 的绑定、以及组内单个快照的派生都由同一份代码完成，sidecar 退化为纯粹的 CSI 调用转发器——它只需要实现 CSI RPC，不需要懂 Kubernetes API 的编排语义。代价是公共控制器需要额外的 RBAC 权限，这也是 Beta 里明确提到 RBAC 规则有增有减的原因。

## Beta 里有什么新东西？

- CSI 规范中的 VolumeGroupSnapshot 特性已在 [v1.11.0 发行版](https://github.com/container-storage-interface/spec/releases/tag/v1.11.0)中晋级为 GA。
- snapshot validation webhook 在 external-snapshotter v8.0.0 中被废弃，现已移除。大部分校验 webhook 逻辑已作为校验规则加入 CRD。这些校验规则要求 Kubernetes 版本不低于 1.25。有一个校验 webhook 的逻辑没有迁入 CRD，即防止为同一个 CSI 驱动创建多个默认 volume snapshot class 和多个默认 volume group snapshot class。随着校验 webhook 的移除，当同一个 CSI 驱动存在多个默认 volume snapshot class 或多个默认 volume group snapshot class 时，动态供给 VolumeSnapshot 或 VolumeGroupSnapshot 仍会报错。
- snapshot-controller 与 CSI snapshotter sidecar 中的 `enable-volumegroup-snapshot` 开关已被特性门控取代。由于 VolumeGroupSnapshot 是新的 API，该特性虽已进入 Beta，但特性门控默认关闭。要使用该特性，请在启动 snapshot-controller 与 CSI snapshotter sidecar 时加上参数 `--feature-gates=CSIVolumeGroupSnapshot=true` 来启用特性门控。
- 动态创建 VolumeGroupSnapshot 及其对应的各个 VolumeSnapshot、VolumeSnapshotContent 对象的逻辑，已从 CSI snapshotter 移至公共的 snapshot-controller。相应地，公共 snapshot-controller 新增了一些 RBAC 规则，CSI snapshotter sidecar 则移除了一些 RBAC 规则。

## 我该如何使用 Kubernetes 卷组快照

### 用 Kubernetes 创建新的组快照

在 VolumeGroupSnapshotClass 对象已定义、且你有希望一起打快照的卷之后，就可以通过创建 VolumeGroupSnapshot 对象来请求一个新的组快照。

组快照的 source 指定底层组快照应当被动态创建，还是应使用一个预先存在的 VolumeGroupSnapshotContent。

预先存在的 VolumeGroupSnapshotContent 由集群管理员创建，它包含存储系统上真实卷组快照的细节，可供集群用户使用。

组快照的 source 中必须设置以下成员之一：

- `selector`：对将要被归组打快照的 PersistentVolumeClaim 的 label 查询。该 selector 会匹配添加在 PVC 上的 label。
- `volumeGroupSnapshotContentName`：指定一个预先存在的 VolumeGroupSnapshotContent 对象的名称，它代表一个已存在的卷组快照。

#### 动态供给组快照

在下面的示例中，有两个 PVC。

```
NAME    STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS      VOLUMEATTRIBUTESCLASS   AGE
pvc-0   Bound    pvc-6e1f7d34-a5c5-4548-b104-01e72c72b9f2   100Mi      RWO            csi-hostpath-sc   <unset>                 2m15s
pvc-1   Bound    pvc-abc640b3-2cc1-4c56-ad0c-4f0f0e636efa   100Mi      RWO            csi-hostpath-sc   <unset>                 2m7s
```

给这些 PVC 打 label。

```
% kubectl label pvc pvc-0 group=myGroup
persistentvolumeclaim/pvc-0 labeled

% kubectl label pvc pvc-1 group=myGroup
persistentvolumeclaim/pvc-1 labeled
```

对于动态供给，必须设置 selector，这样 snapshot controller 才能找到带匹配 label 的 PVC 并一起打快照。

```
apiVersion: groupsnapshot.storage.k8s.io/v1beta1
kind: VolumeGroupSnapshot
metadata:
  name: snapshot-daily-20241217
  namespace: demo-namespace
spec:
  volumeGroupSnapshotClassName: csi-groupSnapclass
  source:
    selector:
      matchLabels:
        group: myGroup
```

在 VolumeGroupSnapshot 的 spec 中，用户可以指定 VolumeGroupSnapshotClass，其中包含应使用哪个 CSI 驱动来创建组快照的信息。动态供给必须提供 VolumeGroupSnapshotClass。

```
apiVersion: groupsnapshot.storage.k8s.io/v1beta1
kind: VolumeGroupSnapshotClass
metadata:
  name: csi-groupSnapclass
  annotations:
    kubernetes.io/description: "Example group snapshot class"
driver: example.csi.k8s.io
deletionPolicy: Delete
```

创建卷组快照之后，会相应地创建一个 VolumeGroupSnapshotContent 对象，其中 `volumeGroupSnapshotHandle` 指向存储系统上的资源。

作为卷组快照创建的一部分，还会创建两个单独的卷快照。

```
NAME                                                                        READYTOUSE   SOURCEPVC   RESTORESIZE   SNAPSHOTCONTENT                                                                AGE
snapshot-0962a745b2bf930bb385b7b50c9b08af471f1a16780726de19429dd9c94eaca0   true         pvc-0       100Mi         snapcontent-0962a745b2bf930bb385b7b50c9b08af471f1a16780726de19429dd9c94eaca0   16m
snapshot-da577d76bd2106c410616b346b2e72440f6ec7b12a75156263b989192b78caff   true         pvc-1       100Mi         snapcontent-da577d76bd2106c410616b346b2e72440f6ec7b12a75156263b989192b78caff   16m
```

#### 用 Kubernetes 导入已有的组快照

要把一个预先存在的卷组快照导入 Kubernetes，你还必须导入对应的各个单独卷快照。

先找出各个卷快照的 handle，手工构造 VolumeSnapshotContent 对象，再创建一个指向该 VolumeSnapshotContent 的 VolumeSnapshot 对象。对每一个单独的卷快照重复这一过程。

然后手工创建 VolumeGroupSnapshotContent 对象，指定存储系统上已存在的 `volumeGroupSnapshotHandle` 与各个 `volumeSnapshotHandles`。

```
apiVersion: groupsnapshot.storage.k8s.io/v1beta1
kind: VolumeGroupSnapshotContent
metadata:
  name: static-group-content
spec:
  deletionPolicy: Delete
  driver: hostpath.csi.k8s.io
  source:
    groupSnapshotHandles:
      volumeGroupSnapshotHandle: e8779136-a93e-11ef-9549-66940726f2fd
      volumeSnapshotHandles:
      - e8779147-a93e-11ef-9549-66940726f2fd
      - e8783cd0-a93e-11ef-9549-66940726f2fd
  volumeGroupSnapshotRef:
    name: static-group-snapshot
    namespace: demo-namespace
```

之后创建一个指向该 VolumeGroupSnapshotContent 对象的 VolumeGroupSnapshot 对象。

```
apiVersion: groupsnapshot.storage.k8s.io/v1beta1
kind: VolumeGroupSnapshot
metadata:
  name: static-group-snapshot
  namespace: demo-namespace
spec:
  source:
    volumeGroupSnapshotContentName: static-group-content
```

### 在 Kubernetes 中如何用组快照恢复

恢复时，用户可以请求从 VolumeGroupSnapshot 中的某个 VolumeSnapshot 对象创建一个新的 PersistentVolumeClaim。这会触发供给一个新卷，并用指定快照中的数据预填充。用户应当重复此操作，直到组快照中所有快照所对应的卷都被创建出来。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: examplepvc-restored-2024-12-17
  namespace: demo-namespace
spec:
  storageClassName: example-foo-nearline
  dataSource:
    name: snapshot-0962a745b2bf930bb385b7b50c9b08af471f1a16780726de19429dd9c94eaca0
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOncePod
  resources:
    requests:
      storage: 100Mi # must be enough storage to fit the existing snapshot
```

下图展示了恢复路径：

{{< figure src="/images/posts/kubernetes/617-kubernetes-1-32-volume-group-snapshot-beta/03-restore-flow.svg"
    caption="组快照本身不直接用于恢复：每个组内快照仍要通过一个指向它的 PVC dataSource 触发新卷供给，组内有多少个卷就要建多少个 PVC。" >}}

## 作为存储厂商，我该如何为我的 CSI 驱动增加组快照支持？

要支持卷组快照特性，CSI 驱动**必须**：

- 实现新的 group controller service。
- 实现 group controller RPC：`CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot` 和 `GetVolumeGroupSnapshot`。
- 增加 group controller 能力位 `CREATE_DELETE_GET_VOLUME_GROUP_SNAPSHOT`。

更多细节请参阅 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)与 [Kubernetes-CSI 驱动开发者指南](https://kubernetes-csi.github.io/docs/)。

如前所述，强烈建议各 Kubernetes 发行版把 volume snapshot controller 与 CRD 纳入其集群管理流程统一打包部署（独立于任何 CSI 驱动）。

作为该推荐部署流程的一部分，Kubernetes 团队提供了一系列 sidecar（辅助）容器，其中包括 [external-snapshotter sidecar 容器](https://kubernetes-csi.github.io/docs/external-snapshotter.html)，它已更新以支持卷组快照。

external-snapshotter 会监听 Kubernetes API server 上的 VolumeGroupSnapshotContent 对象，并向 CSI endpoint 发起 `CreateVolumeGroupSnapshot` 与 `DeleteVolumeGroupSnapshot` 操作。

## 有哪些限制？

Kubernetes 卷组快照的 beta 实现有以下限制：

- 不支持把已有 PVC 回滚到快照所代表的早前状态（只支持从快照供给新卷）。
- 除存储系统自身提供的保证之外，没有额外的应用一致性保证（例如崩溃一致性）。关于应用一致性的更多讨论，见[这份文档](https://github.com/kubernetes/community/blob/30d06f49fba22273f31b3c616b74cf8745c19b3d/wg-data-protection/data-protection-workflows-white-paper.md#quiesce-and-unquiesce-hooks)。

## 下一步是什么？

取决于反馈与采纳情况，Kubernetes 项目计划在未来某个发行版中把卷组快照实现推进到一般可用（GA）。

## 我该如何了解更多？

- 卷组快照特性的[设计文档](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot)。
- 卷组快照 API 与控制器的[代码仓库](https://github.com/kubernetes-csi/external-snapshotter)。
- 关于组快照特性的 CSI [文档](https://kubernetes-csi.github.io/docs/)。

## 我该如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的结果。谨代表 SIG Storage，向过去几个季度里挺身而出、帮助项目走到 beta 的贡献者致以诚挚感谢：

- Ben Swartzlander ([bswartz](https://github.com/bswartz))
- Cici Huang ([cici37](https://github.com/cici37))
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
- Xing Yang ([xing-yang](https://github.com/xing-yang))
- Yati Padia ([yati1998](https://github.com/yati1998))

对于那些有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们始终欢迎新的贡献者。

我们还会定期举行[数据保护工作组（Data Protection Working Group）会议](https://github.com/kubernetes/community/tree/master/wg-data-protection)。欢迎新参与者加入讨论。

---

## 总结

- **它解决什么**：单个 `VolumeSnapshot` 只能保证一个卷的时间点，多卷应用分开打快照就会得到互相矛盾的恢复点；卷组快照让存储系统在同一时间点为整组卷打一个崩溃一致性快照。
- **它替代不了什么**：崩溃一致性不等于应用一致性。若要应用一致，仍需 quiesce 应用；卷组快照的价值在于让「不做 quiesce 的夜间备份」也能拿到跨卷一致的时间点。
- **谁能用**：只有 CSI 驱动可用，且驱动必须实现 group controller service 与三个 RPC（`CreateVolumeGroupSnapshot`、`DeleteVolumeGroupSnapshot`、`GetVolumeGroupSnapshot`）。
- **Beta 的关键变化**：CSI 侧 API 已 GA（spec v1.11.0）；校验 webhook 移除、规则迁入 CRD（需 Kubernetes 1.25+）；`enable-volumegroup-snapshot` 换成 `CSIVolumeGroupSnapshot` 特性门控且默认关闭；派生单个快照的逻辑收归公共 snapshot-controller。
- **部署要点**：snapshot-controller 与 CRD 按集群部署一次，sidecar 跟随每个 CSI 驱动；发行版应把前者作为集群插件统一交付。
- **当前边界**：只能从快照新建卷，不能把已有 PVC 回滚到快照状态；恢复仍以单个快照为粒度，组内每个卷各需一个 PVC。