# Kubernetes 卷快照 Alpha 版介绍

> 原文标题：Introducing Volume Snapshot Alpha for Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/10/09/introducing-volume-snapshot-alpha-for-kubernetes/
> 发布日期：2018-10-09

---

## 核心要点

- Kubernetes v1.12 引入**卷快照的 alpha 支持**：创建/删除卷快照，以及用快照原生地创建新卷，全部通过 Kubernetes API 完成。
- 快照能力只对 **CSI 驱动**开放，in-tree 与 Flex 驱动都不支持；发稿时支持的驱动有 GCE PD、OpenSDS、Ceph RBD、Portworx 四家。
- 新增三个对象：`VolumeSnapshot`（用户声明，类比 PVC）、`VolumeSnapshotContent`（驱动创建，类比 PV）、`VolumeSnapshotClass`（管理员定义，类比 StorageClass），三者都以 **CRD** 形式提供。
- 用快照恢复卷靠 `PersistentVolumeClaim` 新增的 alpha 字段 **`DataSource`**：`kind` 必须是 `VolumeSnapshot`、`apiGroup` 必须是 `snapshot.storage.k8s.io`。
- 默认关闭，需在 API server 上显式开启 `--feature-gates=VolumeSnapshotDataSource=true`。
- alpha 的三条硬限制：**不支持把已有卷回滚到快照状态**、**不支持 in-place 恢复**（必须新建 PV/PVC）、**不提供任何一致性保证**（需要自己暂停应用或 freeze 文件系统）。

## 导读

这是 Kubernetes 1.12 引入卷快照 alpha 时的设计说明。它要回答的问题很具体：在有状态负载里，「先快照一下数据库卷再操作」这种每天都在发生的事，为什么过去必须绕过 Kubernetes API 去调厂商 CLI，以及新引入的 `VolumeSnapshot` / `VolumeSnapshotContent` / `VolumeSnapshotClass` 三个对象如何把这件事收回到 API 里。文章顺带讲了驱动侧要实现哪些 RPC、sidecar 怎么部署、以及 alpha 阶段明确不做什么。读完之后你应该能判断：你的 CSI 驱动能不能用、升级前需要开哪个 feature gate、以及为什么「快照一致性」这件事 Kubernetes 不打算替你解决。

---

Kubernetes v1.12 引入了卷快照（volume snapshotting）的 alpha 支持。该特性允许创建/删除卷快照，并且能够使用 Kubernetes API 原生地从快照创建新卷。

## 什么是快照？

许多存储系统（例如 Google Cloud Persistent Disk、Amazon Elastic Block Storage，以及许多本地部署的存储系统）都提供为持久卷创建「快照」的能力。快照表示某个卷在某一时间点的副本。快照既可用于供给一个新卷（预填充快照中的数据），也可用于把已有卷恢复到一个更早的状态（即该快照所代表的状态）。

## 为什么要给 Kubernetes 加快照？

Kubernetes 的卷插件系统已经提供了一套强大的抽象，把块存储与文件存储的供给、挂载、挂载点设置自动化了。

支撑这一切特性的，是 Kubernetes 对工作负载可移植性的目标：Kubernetes 致力于在分布式系统应用与底层集群之间建立一层抽象，使应用不必关心自己所运行集群的具体细节，应用部署也不需要任何「集群相关」的知识。

[Kubernetes Storage SIG](https://github.com/kubernetes/community/tree/master/sig-storage) 认为快照操作是许多有状态工作负载的关键功能。例如，数据库管理员可能希望在开始一次数据库操作之前先对数据库卷做一次快照。

通过在 Kubernetes API 中提供触发快照操作的标准方式，Kubernetes 用户现在可以处理这类场景，而不必绕过 Kubernetes API（手动执行存储系统特有的操作）。

取而代之的是，Kubernetes 用户现在可以把快照操作以集群无关的方式纳入自己的工具链与策略，并且安心地知道：无论底层存储是什么，它在任意 Kubernetes 集群上都能工作。

此外，这些 Kubernetes 快照原语还充当基础构建块，为 Kubernetes 解锁开发高级的、企业级的存储管理特性的能力：例如数据保护、数据复制与数据迁移。

## 哪些卷插件支持 Kubernetes 快照？

Kubernetes 支持三种类型的卷插件：in-tree、Flex 与 CSI。详情参见 [Kubernetes Volume Plugin FAQ](https://github.com/kubernetes/community/blob/master/sig-storage/volume-plugin-faq.md)。

快照只对 CSI 驱动提供支持（不支持 in-tree 或 Flex）。要使用 Kubernetes 的快照特性，请确保集群上部署了实现了快照的 CSI Driver。

截至本文发布时，以下 CSI 驱动支持快照：

- [GCE Persistent Disk CSI Driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver)
- [OpenSDS CSI Driver](https://github.com/opensds/nbp/tree/master/csi/server)
- [Ceph RBD CSI Driver](https://github.com/ceph/ceph-csi/tree/master/pkg/rbd)
- [Portworx CSI Driver](https://github.com/libopenstorage/openstorage/tree/master/csi)

其他[驱动](https://kubernetes-csi.github.io/docs/drivers.html)的快照支持仍在推进中，应该很快可用。想进一步了解 CSI 以及如何部署 CSI 驱动，请阅读《[Container Storage Interface (CSI) for Kubernetes Goes Beta](https://kubernetes.io/blog/2018/04/10/container-storage-interface-beta/)》一文。

## Kubernetes 快照 API

与管理 Kubernetes 持久卷的 API 类似，Kubernetes 卷快照引入了三个用于管理快照的新 API 对象：

- `VolumeSnapshot`
  - 由 Kubernetes 用户创建，用于请求为指定卷创建快照。它包含关于该快照操作的信息，例如快照拍摄的时间戳，以及快照是否可用。
  - 与 `PersistentVolumeClaim` 对象类似，该对象的创建与删除代表用户希望创建或删除一个集群资源（一个快照）。
- `VolumeSnapshotContent`
  - 由 CSI 卷驱动在快照成功创建后创建。它包含关于该快照的信息，包括快照 ID。
  - 与 `PersistentVolume` 对象类似，该对象代表集群上一个已供给的资源（一个快照）。
  - 与 `PersistentVolumeClaim` 和 `PersistentVolume` 对象一样，快照创建之后，`VolumeSnapshotContent` 对象会与它为之创建的那个 `VolumeSnapshot` 绑定（一对一映射）。
- `VolumeSnapshotClass`
  - 由集群管理员创建，用于描述快照应如何创建，包括驱动信息、访问快照所需的 secret 等。

需要特别注意的是，与 Kubernetes 核心的持久卷对象不同，这些快照对象是以 [CustomResourceDefinition（CRD）](/docs/concepts/extend-kubernetes/api-extension/custom-resources/#customresourcedefinitions)形式定义的。Kubernetes 项目正在摆脱「在 API server 内预定义资源类型」的做法，转向一种 API server 与 API 对象相互独立的模型。这样 API server 就可以被 Kubernetes 之外的项目复用，而消费者（例如 Kubernetes）只需按需以 CRD 的形式安装自己需要的资源类型。

支持快照的 [CSI 驱动](https://kubernetes-csi.github.io/docs/drivers.html)会自动安装所需的 CRD。Kubernetes 终端用户只需要确认自己的集群上部署了支持快照的 CSI 驱动即可。

> 💡 **译注**：为什么快照对象要做成 CRD 而不是内置 API？因为内置对象一旦发布就极难改字段——API 兼容性是 Kubernetes 的硬承诺。快照的语义还在快速演进（后面还经历过 v1alpha1 → v1beta1 → v1 的多轮调整），放进 CRD 就能随 CSI 驱动一起升级，而不必等 Kubernetes 发版。代价是：CRD 由驱动安装，所以「集群里有没有 `VolumeSnapshot` 这个 kind」取决于你装了什么驱动。

除这些新对象之外，`PersistentVolumeClaim` 对象还新增了一个 `DataSource` 字段：

```
type PersistentVolumeClaimSpec struct {
	AccessModes []PersistentVolumeAccessMode
	Selector *metav1.LabelSelector
	Resources ResourceRequirements
	VolumeName string
	StorageClassName *string
	VolumeMode *PersistentVolumeMode
	DataSource *TypedLocalObjectReference
}
```

这个新的 alpha 字段使得可以创建一个新卷，并自动用已有快照中的数据预填充它。

## Kubernetes 快照的前提条件

在使用 Kubernetes 卷快照之前，你必须：

- 确保集群上已部署并运行实现了快照的 CSI 驱动。
- 通过新的 Kubernetes feature gate 启用卷快照特性（alpha 阶段默认关闭）：
  - 在 API server 二进制上设置以下参数：`--feature-gates=VolumeSnapshotDataSource=true`

在创建快照之前，你还需要通过创建一个 `VolumeSnapshotClass` 对象并把 `snapshotter` 字段指向你的 CSI 驱动，来指定用于快照的 CSI 驱动信息。在下面的 `VolumeSnapshotClass` 示例中，CSI 驱动是 `com.example.csi-driver`。每个快照 provisioner 至少需要一个 `VolumeSnapshotClass` 对象。你也可以通过在类定义中加入 `snapshot.storage.kubernetes.io/is-default-class: "true"` 这个 annotation，为每个 CSI 驱动设置一个默认的 `VolumeSnapshotClass`。

```
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshotClass
metadata:
  name: default-snapclass
  annotations:
    snapshot.storage.kubernetes.io/is-default-class: "true"
snapshotter: com.example.csi-driver

apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshotClass
metadata:
  name: csi-snapclass
snapshotter: com.example.csi-driver
parameters:
  fakeSnapshotOption: foo
  csiSnapshotterSecretName: csi-secret
  csiSnapshotterSecretNamespace: csi-namespace
```

你必须依据自己的 CSI 驱动的文档设置所需的 opaque 参数。如上例所示，参数 `fakeSnapshotOption: foo` 以及任何被引用的 secret，都会在快照创建与删除期间传给 CSI 驱动。[默认的 CSI external-snapshotter](https://github.com/kubernetes-csi/external-snapshotter) 保留了 `csiSnapshotterSecretName` 与 `csiSnapshotterSecretNamespace` 这两个参数键。如果设置了它们，它会去取对应的 secret，并在创建和删除快照时传给 CSI 驱动。

最后，在创建快照之前，你必须用你的 CSI 驱动供给一个卷，并往里面写入你想快照的数据（关于如何创建和使用 CSI 卷，参见 [CSI 博客文章](https://kubernetes.io/blog/2018/04/10/container-storage-interface-beta/)）。

## 用 Kubernetes 创建新快照

一旦定义了 `VolumeSnapshotClass` 对象、并且有了想快照的卷，就可以通过创建一个 `VolumeSnapshot` 对象来创建新快照。

快照的源（source）指定从哪个卷创建快照，它有两个参数：

- `kind`——必须是 `PersistentVolumeClaim`
- `name`——PVC API 对象的名称

被快照卷的命名空间被假定为与 `VolumeSnapshot` 对象的命名空间相同。

```
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshot
metadata:
  name: new-snapshot-demo
  namespace: demo-namespace
spec:
  snapshotClassName: csi-snapclass
  source:
    name: mypvc
    kind: PersistentVolumeClaim
```

在 `VolumeSnapshot` 的 spec 中，用户可以指定 `VolumeSnapshotClass`，其中含有「应该用哪个 CSI 驱动来创建快照」的信息。当 `VolumeSnapshot` 对象被创建时，来自 `VolumeSnapshotClass` 的参数 `fakeSnapshotOption: foo` 以及任何被引用的 secret，会通过一次 `CreateSnapshot` 调用传给 CSI 插件 `com.example.csi-driver`。

作为响应，CSI 驱动会触发该卷的快照，然后自动创建一个 `VolumeSnapshotContent` 对象来表示这个新快照，并把新的 `VolumeSnapshotContent` 对象绑定到 `VolumeSnapshot`，使其可用。如果 CSI 驱动创建快照失败并返回错误，快照控制器会在 `VolumeSnapshot` 对象的状态中上报该错误，并且**不会重试**（这一点与 Kubernetes 中的其他控制器不同，目的是防止在意外的时间点拍摄快照）。

如果没有指定快照类，external snapshotter 会尝试为这个快照找到并设置一个默认快照类。默认快照类中由 `snapshotter` 指定的 `CSI driver`，必须与 PVC 的 storage class 中由 `provisioner` 指定的 `CSI driver` 相匹配。

请注意，Kubernetes 快照的 alpha 版本不提供任何一致性保证。为了数据一致性，你必须在拍摄快照前自行准备应用（暂停应用、冻结文件系统等）。

你可以通过执行 `kubectl describe volumesnapshot` 来验证 `VolumeSnapshot` 对象已创建并与 `VolumeSnapshotContent` 绑定：

- `Status` 下的 `Ready` 应被设为 true，表示该卷快照可用。
- `Creation Time` 字段表示快照实际创建（切出）的时间。
- `Restore Size` 字段表示从该快照恢复卷时的最小卷大小。
- `spec` 中的 `Snapshot Content Name` 字段指向为该快照创建的 `VolumeSnapshotContent` 对象。

创建链路与三个对象的关系如下：

{{< figure src="/images/posts/kubernetes/244-introducing-volume-snapshot-alpha-for-kubernetes/01-snapshot-flow.svg"
    caption="用户只写 VolumeSnapshot；external-snapshotter 把它翻译成 CSI 的 CreateSnapshot，驱动拍完快照后再创建 VolumeSnapshotContent 并与之绑定。" >}}

## 用 Kubernetes 导入已有快照

你随时可以通过手动创建一个 `VolumeSnapshotContent` 对象来表示已有快照，从而把该快照导入 Kubernetes。由于 `VolumeSnapshotContent` 是非命名空间（non-namespace）API 对象，只有系统管理员才可能有权限创建它。`VolumeSnapshotContent` 对象创建后，用户可以创建一个 `VolumeSnapshot` 对象指向该 `VolumeSnapshotContent` 对象。external-snapshotter 控制器会在校验快照存在、且 `VolumeSnapshot` 与 `VolumeSnapshotContent` 之间的绑定正确之后，把快照标记为 ready。一旦绑定完成，该快照就可以在 Kubernetes 中使用。

表示一个预供给快照的 `VolumeSnapshotContent` 对象应使用以下字段创建：

- `csiVolumeSnapshotSource`——快照标识信息。
  - `snapshotHandle`——快照的名称/标识符。该字段必填。
  - `driver`——用于处理该卷的 CSI 驱动。该字段必填，且必须与快照控制器中的 snapshotter 名称一致。
  - `creationTime` 与 `restoreSize`——对于预供给卷，这些字段不是必填的。external-snapshotter 控制器会在创建后自动更新它们。
- `volumeSnapshotRef`——指向该对象应绑定到的 `VolumeSnapshot` 对象。
  - `name` 与 `namespace`——指定内容绑定的 `VolumeSnapshot` 对象的名称与命名空间。
  - `UID`——对于预供给卷，该字段不是必填的。external-snapshotter 控制器会在绑定后自动更新该字段。如果用户指定了 UID 字段，他/她必须确保它与被绑定的快照的 UID 一致。如果指定的 UID 与被绑定快照的 UID 不匹配，该内容会被视为孤儿对象，控制器会删除它及其关联的快照。
- `snapshotClassName`——该字段可选。external-snapshotter 控制器会在绑定后自动更新该字段。

```
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshotContent
metadata:
  name: static-snapshot-content
spec:
  csiVolumeSnapshotSource:
    driver: com.example.csi-driver
    snapshotHandle: snapshotcontent-example-id
  volumeSnapshotRef:
    kind: VolumeSnapshot
    name: static-snapshot-demo
    namespace: demo-namespace
```

为了让用户能够使用该快照，还应创建一个 `VolumeSnapshot` 对象：

- `snapshotClassName`——卷快照类的名称。该字段可选。如果设置了，快照类中的 snapshotter 字段必须与快照控制器的 snapshotter 名称一致。如果未设置，快照控制器会尝试寻找一个默认快照类。
- `snapshotContentName`——卷快照内容的名称。对于预供给卷，该字段必填。

```
apiVersion: snapshot.storage.k8s.io/v1alpha1
kind: VolumeSnapshot
metadata:
  name: static-snapshot-demo
  namespace: demo-namespace
spec:
  snapshotClassName: csi-snapclass
  snapshotContentName: static-snapshot-content
```

这些对象创建之后，快照控制器会把它们绑定在一起，并把 `Status` 下的 `Ready` 字段设为 True，表示快照可用。

## 用 Kubernetes 从快照供给新卷

要想供给一个用快照中的数据预填充的新卷，请使用 `PersistentVolumeClaim` 中新增的 `dataSource` 字段。它有三个参数：

- name——作为源的 `VolumeSnapshot` 对象的名称
- kind——必须是 `VolumeSnapshot`
- apiGroup——必须是 `snapshot.storage.k8s.io`

源 `VolumeSnapshot` 对象的命名空间被假定为与 `PersistentVolumeClaim` 对象的命名空间相同。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-restore
  Namespace: demo-namespace
spec:
  storageClassName: csi-storageclass
  dataSource:
    name: new-snapshot-demo
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

当 `PersistentVolumeClaim` 对象被创建时，它会触发供给一个新卷，并用指定快照中的数据预填充该卷。

{{< figure src="/images/posts/kubernetes/244-introducing-volume-snapshot-alpha-for-kubernetes/02-restore-flow.svg"
    caption="恢复走的是常规供给路径，只是 PVC 多了一个 dataSource 字段：external-provisioner 据此调用 CSI 的 CreateVolume 并带上快照 ID。" >}}

## 作为存储厂商，我该如何为我的 CSI 驱动添加快照支持？

要实现快照特性，CSI 驱动**必须**支持额外的 controller capability `CREATE_DELETE_SNAPSHOT` 与 `LIST_SNAPSHOTS`，并实现额外的 controller RPC：`CreateSnapshot`、`DeleteSnapshot` 与 `ListSnapshots`。细节参见 [CSI 规范](https://github.com/container-storage-interface/spec/blob/master/spec.md)。

尽管 Kubernetes 在 CSI 卷驱动的打包与部署上尽可能保持[最小约束](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#third-party-csi-volume-drivers)，但它提供了一套[建议机制](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#recommended-mechanism-for-deploying-csi-drivers-on-kubernetes)，用于在 Kubernetes 上部署任意容器化的 CSI 驱动，以简化容器化 CSI 兼容卷驱动的部署。

作为这套推荐部署流程的一部分，Kubernetes 团队提供了一系列 sidecar（辅助）容器，其中包括新的 [external-snapshotter](https://github.com/kubernetes-csi/external-snapshotter) sidecar 容器。

external-snapshotter 监视 Kubernetes API server 上的 `VolumeSnapshot` 与 `VolumeSnapshotContent` 对象，并针对 CSI endpoint 触发 CreateSnapshot 与 DeleteSnapshot 操作。CSI 的 [external-provisioner](https://github.com/kubernetes-csi/external-provisioner) sidecar 容器也已更新，支持用新的 PVC `dataSource` 字段从快照恢复卷。

为了支持快照特性，建议存储厂商在部署 CSI 驱动时，除 external provisioner、external attacher 之外，再部署 external-snapshotter sidecar 容器，把它们放在同一个 StatefulSet 里，如下图所示。

{{< figure src="/images/posts/kubernetes/244-introducing-volume-snapshot-alpha-for-kubernetes/03-sidecar-pod.svg"
    caption="推荐的部署形态：CSI 驱动作为 gRPC 服务端，三个 sidecar 各自 watch API server 上的一类对象，再通过 unix socket 调用驱动。" >}}

在这份[示例部署 yaml](https://github.com/kubernetes-csi/external-snapshotter/blob/e011fe31df548813d2eb6dacb278c0ca58533b34/deploy/kubernetes/setup-csi-snapshotter.yaml) 中，两个 sidecar 容器（external provisioner 与 external snapshotter）和 CSI 驱动一起，与 hostpath CSI 插件部署在同一个 StatefulSet Pod 里。Hostpath CSI 插件是一个示例插件，不用于生产。

## alpha 有哪些限制？

Kubernetes 快照的 alpha 实现有以下限制：

- 不支持把已有卷回滚到由快照表示的更早状态（alpha 只支持从快照供给新卷）。
- 不支持从快照对已有 `PersistentVolumeClaim` 做「in-place 恢复」，即：从快照供给一个新卷，但把已有 `PersistentVolumeClaim` 改为指向新卷，从而使该 PVC 看起来恢复到了更早的状态（alpha 只支持通过新的 PV/PVC 使用从快照供给的新卷）。
- 除存储系统本身提供的保证之外，不提供任何快照一致性保证（例如崩溃一致性）。

## 下一步是什么？

视反馈与采用情况，Kubernetes 团队计划在 1.13 或 1.14 中把 CSI 快照实现推进到 beta。

## 我该如何进一步了解？

快照特性的更多文档见这里：<http://k8s.io/docs/concepts/storage/volume-snapshots> 与 <https://kubernetes-csi.github.io/docs/>

## 我该如何参与？

与所有 Kubernetes 项目一样，这个项目是来自不同背景的众多贡献者共同努力的结果。

除了长期参与快照特性的贡献者之外：

- Xing Yang ([xing-yang](https://github.com/xing-yang))
- Jing Xu ([jingxu97](https://github.com/jingxu97))
- Huamin Chen ([rootfs](https://github.com/rootfs))
- Tomas Smetana ([tsmetana](https://github.com/tsmetana))
- Shiwei Xu ([wackxu](https://github.com/wackxu))

我们向所有帮助审阅该项目设计与实现的 Kubernetes Storage SIG 和 CSI 社区贡献者致以诚挚谢意，包括但不限于：

- Saad Ali ([saadali](https://github.com/saadali))
- Tim Hockin ([thockin](https://github.com/thockin))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Luis Pabon ([lpabon](https://github.com/lpabon))
- Jordan Liggitt ([liggitt](https://github.com/liggitt))
- David Zhu ([davidz627](https://github.com/davidz627))
- Garth Bushell ([garthy](https://github.com/garthy))
- Ardalan Kangarlou ([kangarlou](https://github.com/kangarlou))
- Seungcheol Ko ([sngchlko](https://github.com/sngchlko))
- Michelle Au ([msau42](https://github.com/msau42))
- Humble Devassy Chirammal ([humblec](https://github.com/humblec))
- Vladimir Vivien ([vladimirvivien](https://github.com/vladimirvivien))
- John Griffith ([j-griffith](https://github.com/j-griffith))
- Bradley Childs ([childsb](https://github.com/childsb))
- Ben Swartzlander ([bswartz](https://github.com/bswartz))

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任一部分的设计与开发，请加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

## 总结

- **三个对象的分工可以直接套用 PV 的心智模型**：`VolumeSnapshotClass` 约等于 StorageClass（用哪个驱动、什么参数），`VolumeSnapshot` 约等于 PVC（我要什么），`VolumeSnapshotContent` 约等于 PV（实际供给出来的东西）。一一绑定，一对一。
- **失败不重试是刻意的设计**：快照带时间语义——隔一段时间再补拍，得到的已经不是你要的那个时间点的数据了。所以驱动返回错误时控制器只上报、不重试，这一点和其它控制器「尽力收敛」的哲学正好相反。
- **一致性由你负责**：alpha 明说不提供任何一致性保证，意味着数据库场景必须先 flush/暂停写入或 freeze 文件系统。这不是 Kubernetes 偷懒，而是存储层无法替应用判断「何时算一致」。
- **恢复只能新建卷**：alpha 不支持回滚已有卷、也不支持 in-place 恢复。想「恢复原状」得新建 PV/PVC 再把数据搬回去，这个限制在选型时要提前算进运维流程。
- **驱动侧的门槛**：必须实现 `CREATE_DELETE_SNAPSHOT` / `LIST_SNAPSHOTS` 两个 capability 和 `CreateSnapshot` / `DeleteSnapshot` / `ListSnapshots` 三个 RPC，再配合 external-snapshotter sidecar；只用 in-tree 或 Flex 的集群用不上这个特性。
