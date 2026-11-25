# Kubernetes 1.17 特性：Kubernetes 卷快照晋升 Beta

> 原文标题：Kubernetes 1.17 Feature: Kubernetes Volume Snapshot Moves to Beta
> 原文链接：https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-cis-volume-snapshot-beta/
> 发布日期：2019-12-09

---

## 核心要点

- Kubernetes 卷快照（Volume Snapshot）在 **v1.17 晋升 Beta**，从需要显式开启的 opt-in 特性变成标准部署里**默认启用**。
- API 组升到 `snapshot.storage.k8s.io/v1beta1`，且**不向后兼容**：`DeletionPolicy` 变为必填，`VolumeSnapshot` 与 `VolumeSnapshotContent` 的 `Source` 字段也变为必填。
- 原先单一的 CSI external-snapshotter sidecar 被拆成两部分：**每个集群一个**的通用 snapshot controller，加上**每个 CSI driver 一个**的 external-snapshotter sidecar。
- 快照只支持 **CSI driver**，in-tree 与 Flex 插件都不支持；发稿时已支持 Beta 的只有 GCE PD、Portworx、NetApp Trident 三家。
- Beta 阶段仍有两个硬边界：**不能把已有卷回滚到快照状态**（只能从快照新建卷），且 **API 不提供任何一致性保证**，暂停应用/冻结文件系统仍要自己做。
- 官方计划在 **1.18 或 1.19** 把 CSI 快照推到 GA，后续方向包括一致性组、应用一致性快照、工作负载静默与就地恢复。

## 导读

这篇文章回答的是「卷快照在 1.17 到底变了什么，升级时要注意什么」。作者先把快照的语义讲清楚——它只是某个时间点的卷副本，可以用来新建卷，也可以把已有卷恢复到该时间点；再解释为什么这件事必须进 Kubernetes API 而不是让用户绕过 API 手工调存储；然后逐条列出 Beta 的破坏性变更、部署要求与调用链细节。最有价值的是那段「怎么用 `kubectl describe volumesnapshot` 验证绑定」的实操，以及文章末尾明确列出的局限：Beta 只支持从快照新建卷，且不提供任何超出存储系统本身的一致性保证。

---

Kubernetes 卷快照（Volume Snapshot）特性已在 Kubernetes v1.17 中进入 Beta。它最初以 [alpha](https://kubernetes.io/blog/2018/10/09/introducing-volume-snapshot-alpha-for-kubernetes/) 形式随 Kubernetes v1.12 引入，随后在 Kubernetes v1.13 又经历了一次带破坏性变更的[第二次 alpha](https://kubernetes.io/blog/2019/01/17/update-on-volume-snapshot-alpha-for-kubernetes/)。本文总结 Beta 版本中的变化。

## 什么是卷快照？

许多存储系统（例如 Google Cloud Persistent Disk、Amazon Elastic Block Storage，以及大量本地部署的存储系统）都提供为持久卷创建「快照」的能力。快照代表卷在某个时间点的副本。快照可以用于供给一个新卷（用快照数据预填充），也可以用于把已有卷恢复到之前的状态（即该快照所代表的状态）。

## 为什么要给 Kubernetes 加卷快照？

Kubernetes 的卷插件系统已经提供了一套强大的抽象，能自动完成块存储与文件存储的供给、挂载与卸载。

支撑这一切的是 Kubernetes 的工作负载可移植性目标：Kubernetes 希望在分布式应用与底层集群之间建立一层抽象，使应用不必关心自己运行在哪个具体集群上，应用部署也不需要任何「集群特定」的知识。

Kubernetes Storage SIG 认定快照操作是许多有状态工作负载的关键功能。例如，数据库管理员可能希望在开始一次数据库操作之前先给数据库卷打一个快照。

通过在 Kubernetes API 中提供触发快照操作的标准方式，Kubernetes 用户现在无需绕开 Kubernetes API（手工执行存储系统特有的操作）就能处理这类场景。

反过来，Kubernetes 用户现在可以把快照操作以与集群无关的方式纳入自己的工具链与策略，并且确信无论底层存储是什么，这套东西在任何 Kubernetes 集群上都能工作。

此外，这些 Kubernetes 快照原语充当基础构件，为在 Kubernetes 之上开发更高级、企业级的存储管理能力铺路：其中包括应用级或集群级的备份方案。

## Beta 带来了什么新东西？

随着卷快照晋升 Beta，该特性在标准 Kubernetes 部署上**默认启用**，不再是 opt-in。

把 Kubernetes 卷快照推向 Beta 还意味着：

- 卷快照 API 做了重构。
- CSI external-snapshotter sidecar 被拆成两个控制器：通用的 snapshot controller 与 CSI external-snapshotter sidecar。
- 删除用的 secret 改为以 annotation 的形式加到卷快照内容（volume snapshot content）上。
- 卷快照 API 对象上新增了一个 finalizer，防止它绑定到某个卷快照内容 API 对象时被删除。

## Kubernetes 卷快照的前提条件

如上所述，随着卷快照晋升 Beta，该特性在标准 Kubernetes 部署上默认启用，不再是 opt-in。

要使用 Kubernetes 卷快照特性，你必须确保以下组件已经部署到 Kubernetes 集群上：

- [Kubernetes 卷快照 CRD](https://github.com/kubernetes-csi/external-snapshotter/tree/53469c21962339229dd150cbba50c34359acec73/config/crd)
- [卷快照控制器](https://github.com/kubernetes-csi/external-snapshotter/tree/master/pkg/common-controller)
- 支持 Kubernetes 卷快照 Beta 的 CSI driver

细节见下文部署一节。

## 哪些 driver 支持 Kubernetes 卷快照？

Kubernetes 支持三类卷插件：in-tree、Flex 和 CSI。详见 [Kubernetes 卷插件 FAQ](https://github.com/kubernetes/community/blob/master/sig-storage/volume-plugin-faq.md)。

快照只对 CSI driver 支持（不支持 in-tree 与 Flex）。要使用 Kubernetes 快照特性，请确认集群上部署了实现了快照能力的 CSI driver。

想进一步了解 CSI 以及如何部署 CSI driver，可以读一读「[Kubernetes 的容器存储接口（CSI）正式 GA](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)」这篇博文。

截至本文发布时，以下 CSI driver 已更新以支持卷快照 Beta：

- [GCE Persistent Disk CSI Driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver)
- [Portworx CSI Driver](https://github.com/libopenstorage/openstorage/tree/master/csi)
- [NetApp Trident CSI Driver](https://github.com/NetApp/trident)

其他 [CSI driver](https://kubernetes-csi.github.io/docs/drivers.html) 的 Beta 级卷快照支持仍在进行中，应该很快就会可用。

## Kubernetes 卷快照 Beta API

从 alpha 到 beta，Kubernetes 卷快照 API 发生了不少变化。这些变化**不向后兼容**。这么做的目的是让 API 定义更清晰、更好用。

具体变更如下：

- `DeletionPolicy` 在 `VolumeSnapshotClass` 与 `VolumeSnapshotContent` 中都从可选字段变成了必填字段。这样用户必须显式指定它，不留任何歧义空间。
- `VolumeSnapshotSpec` 新增了必填的 `Source` 字段。`Source` 可以是 `PersistentVolumeClaimName`（动态供给快照时），也可以是 `VolumeSnapshotContentName`（预供给快照时）。
- `VolumeSnapshotContentSpec` 同样新增了必填的 `Source` 字段。这个 `Source` 可以是 `VolumeHandle`（动态供给快照时），也可以是 `SnapshotHandle`（预供给卷快照时）。
- `VolumeSnapshotStatus` 现在包含 `BoundVolumeSnapshotContentName`，用来表明该 `VolumeSnapshot` 对象已绑定到某个 `VolumeSnapshotContent`。
- `VolumeSnapshotContent` 现在包含 `Status`，用来表明该内容的当前状态。其中有一个 `SnapshotHandle` 字段，用来表明该 `VolumeSnapshotContent` 代表了存储系统上的某个快照。

Beta 版 Kubernetes VolumeSnapshot API 对象：

```
type VolumeSnapshot struct {
        metav1.TypeMeta
        metav1.ObjectMeta

        Spec VolumeSnapshotSpec
        Status *VolumeSnapshotStatus
}
```

```
type VolumeSnapshotSpec struct {
	Source VolumeSnapshotSource
	VolumeSnapshotClassName *string
}
// Exactly one of its members MUST be specified
type VolumeSnapshotSource struct {
	// +optional
	PersistentVolumeClaimName *string
	// +optional
	VolumeSnapshotContentName *string
}
```

```
type VolumeSnapshotStatus struct {
	BoundVolumeSnapshotContentName *string
	CreationTime *metav1.Time
	ReadyToUse *bool
	RestoreSize *resource.Quantity
	Error *VolumeSnapshotError
}
```

Beta 版 Kubernetes VolumeSnapshotContent API 对象：

```
type VolumeSnapshotContent struct {
        metav1.TypeMeta
        metav1.ObjectMeta

        Spec VolumeSnapshotContentSpec
        Status *VolumeSnapshotContentStatus
}
```

```
type VolumeSnapshotContentSpec struct {
         VolumeSnapshotRef core_v1.ObjectReference
         Source VolumeSnapshotContentSource
         DeletionPolicy DeletionPolicy
         Driver string
         VolumeSnapshotClassName *string
}
```

```
type VolumeSnapshotContentSource struct {
	// +optional
	VolumeHandle *string
	// +optional
	SnapshotHandle *string
}
```

```
type VolumeSnapshotContentStatus struct {
  CreationTime *int64
  ReadyToUse *bool
  RestoreSize *int64
  Error *VolumeSnapshotError
  SnapshotHandle *string
}
```

Beta 版 Kubernetes VolumeSnapshotClass API 对象：

```
type VolumeSnapshotClass struct {
        metav1.TypeMeta
        metav1.ObjectMeta

        Driver string
        Parameters map[string]string
        DeletionPolicy DeletionPolicy
}
```

### 如何在 Kubernetes 集群上部署对卷快照的支持？

请注意，卷快照特性现在除了依赖卷快照 CRD，还依赖一个新的通用[卷快照控制器](https://github.com/kubernetes-csi/external-snapshotter/tree/master/pkg/common-controller)。卷快照控制器与 CRD 都独立于任何 CSI driver。无论集群上部署了多少个 CSI driver，每个集群**只能有一个**卷快照控制器实例，也**只能装一套**卷快照 CRD。

因此，强烈建议 Kubernetes 发行版的提供方把控制器与 CRD 打包进自己的集群管理流程（与任何 CSI driver 相互独立）。

如果你的集群没有预装正确的组件，可以按下面的步骤手工安装。

#### 安装快照 Beta CRD

- `kubectl create -f config/crd`
- <https://github.com/kubernetes-csi/external-snapshotter/tree/53469c21962339229dd150cbba50c34359acec73/config/crd>
- 每个集群执行一次

#### 安装通用快照控制器

- `kubectl create -f deploy/kubernetes/snapshot-controller`
- <https://github.com/kubernetes-csi/external-snapshotter/tree/master/deploy/kubernetes/snapshot-controller>
- 每个集群执行一次

#### 安装 CSI driver

按你所用 CSI driver 厂商提供的说明操作。

### 如何使用 Kubernetes 卷快照？

假设所有必需组件（包括 CSI driver）都已部署并在集群上运行，你就可以用 VolumeSnapshot API 对象创建卷快照，并通过在 PVC 上指定 VolumeSnapshot 数据源来恢复。

#### 用 Kubernetes 创建新卷快照

你可以创建一个指向支持卷快照的 CSI driver 的 VolumeSnapshotClass API 对象，从而在 Kubernetes 集群中启用卷快照的创建/删除。

例如，下面这个 VolumeSnapshotClass 告诉 Kubernetes 集群：名为 `testdriver.csi.k8s.io` 的 CSI driver 能处理卷快照，并且这些快照创建后的删除策略应是 delete。

```
apiVersion: snapshot.storage.k8s.io/v1beta1
kind: VolumeSnapshotClass
metadata:
  name: test-snapclass
driver: testdriver.csi.k8s.io
deletionPolicy: Delete
parameters:
  csi.storage.k8s.io/snapshotter-secret-name: mysecret
  csi.storage.k8s.io/snapshotter-secret-namespace: mysecretnamespace
```

通用快照控制器保留了 `csi.storage.k8s.io/snapshotter-secret-name` 与 `csi.storage.k8s.io/snapshotter-secret-namespace` 这两个参数键。如果指定了它们，控制器会取出所引用的 Kubernetes secret，并把它作为 annotation 设置到卷快照内容对象上。CSI external-snapshotter sidecar 会从该内容的 annotation 中取出它，并在创建快照时传给 CSI driver。

卷快照的创建由 VolumeSnapshot API 对象的创建触发。

VolumeSnapshot 对象必须指定以下来源类型：
`persistentVolumeClaimName` —— 要打快照的 PVC 名称。请注意，某个 VolumeSnapshot 对象的源 PVC、PV 以及 VolumeSnapshotClass 必须指向同一个 CSI driver。

例如，下面这个 VolumeSnapshot 会用上面的 VolumeSnapshotClass 为名为 `test-pvc` 的 PVC 触发一次快照创建。

```
apiVersion: snapshot.storage.k8s.io/v1beta1
kind: VolumeSnapshot
metadata:
  name: test-snapshot
spec:
  volumeSnapshotClassName: test-snapclass
  source:
    persistentVolumeClaimName: test-pvc
```

> 💡 **译注**：为什么要把 controller 和 sidecar 拆成两个组件？snapshot controller 处理的是 Kubernetes 内部的编排逻辑（建 VolumeSnapshotContent、绑定、写 finalizer），这份逻辑对所有存储后端都一样，所以每个集群只跑一份就够了；而真正调用 `CreateSnapshot` 这件事必须由 driver 自己实现，只能以 sidecar 形式并行部署在 driver 旁边。拆开之后，「集群级通用逻辑」的副本数就从「每 driver 一份」降到「每集群一份」，这也是把快照从 alpha 推到 beta 时最实质的架构调整。

下图是动态创建一次快照时各个组件的分工：

{{< figure src="/images/posts/kubernetes/307-kubernetes-1-17-feature-cis-volume-snapshot-beta/01-snapshot-flow.svg"
    caption="动态创建卷快照的调用链：通用 controller 负责 Kubernetes 侧的编排，external-snapshotter sidecar 负责把请求翻译成 CSI 调用。" >}}

当卷快照创建被触发时，通用快照控制器首先创建一个 VolumeSnapshotContent 对象，写入 `volumeSnapshotRef`、来源 `volumeHandle`、`volumeSnapshotClassName`（如果指定了）、`driver` 与 `deletionPolicy`。

随后 CSI external-snapshotter sidecar 把 VolumeSnapshotClass 的参数、源卷 ID 以及任何被引用的 secret 通过 CSI 的 `CreateSnapshot` 调用传给 CSI driver（在此例中是 `testdriver.csi.k8s.io`）。作为响应，CSI driver 为指定卷创建一个新快照，并返回该快照的 ID。接着 CSI external-snapshotter sidecar 更新代表这个新快照的 VolumeSnapshotContent 对象状态字段中的 `snapshotHandle`、`creationTime`、`restoreSize` 与 `readyToUse`。对于需要在快照切分之后再上传的存储系统，CSI external-snapshotter sidecar 会持续调用 CSI `CreateSnapshot` 来检查状态，直到上传完成，再把 `readyToUse` 置为 true。

通用快照控制器把 VolumeSnapshotContent 对象绑定到 VolumeSnapshot（设置 `BoundVolumeSnapshotContentName`），并根据 VolumeSnapshotContent 对象的 status 字段更新 VolumeSnapshot 对象 status 中的 `creationTime`、`restoreSize` 与 `readyToUse`。

如果没有指定 `volumeSnapshotClassName`，控制器会按下面的方式自动选择一个：

先取出源卷的 PVC 或 PV 上的 `StorageClass`。然后取出默认的 VolumeSnapshotClass（如果存在）。默认 VolumeSnapshotClass 是管理员通过 `snapshot.storage.kubernetes.io/is-default-class` annotation 创建的快照类。如果默认 VolumeSnapshotClass 的 `Driver` 字段与 StorageClass 中的 `Provisioner` 字段相同，就使用该默认 VolumeSnapshotClass。如果不存在默认 VolumeSnapshotClass，或同一快照对应的默认 VolumeSnapshotClass 多于一个，则会返回错误。

请注意，Kubernetes 快照 API **不提供任何一致性保证**。为了保证数据一致性，你必须在打快照之前自行准备好应用（暂停应用、冻结文件系统等），可以手工做，也可以借助其他更高层的 API/控制器。

你可以运行 `kubectl describe volumesnapshot` 来确认 VolumeSnapshot 对象已创建并与 VolumeSnapshotContent 绑定：

`Bound Volume Snapshot Content Name` —— `Status` 中的这个字段表明该卷已绑定到指定的 VolumeSnapshotContent。
`Ready To Use` —— `Status` 中的这个字段表明该卷快照已可用。
`Creation Time` —— `Status` 中的这个字段表明快照实际创建（切分）的时间。
`Restore Size` —— `Status` 中的这个字段表明从该快照恢复卷时所需的最小卷大小。

```
Name:         test-snapshot
Namespace:    default
Labels:       <none>
Annotations:  <none>
API Version:  snapshot.storage.k8s.io/v1beta1
Kind:         VolumeSnapshot
Metadata:
  Creation Timestamp:  2019-11-16T00:36:04Z
  Finalizers:
    snapshot.storage.kubernetes.io/volumesnapshot-as-source-protection
    snapshot.storage.kubernetes.io/volumesnapshot-bound-protection
  Generation:        1
  Resource Version:  1294
  Self Link:         /apis/snapshot.storage.k8s.io/v1beta1/namespaces/default/volumesnapshots/new-snapshot-demo
  UID:               32ceaa2a-3802-4edd-a808-58c4f1bd7869
Spec:
  Source:
    Persistent Volume Claim Name:  test-pvc
  Volume Snapshot Class Name:      test-snapclass
Status:
  Bound Volume Snapshot Content Name:  snapcontent-32ceaa2a-3802-4edd-a808-58c4f1bd7869
  Creation Time:                       2019-11-16T00:36:04Z
  Ready To Use:                        true
  Restore Size:                        1Gi
```

下图把这种双向绑定关系画了出来——两个对象互相引用，任何一方都不能单独「认为」绑定已完成：

{{< figure src="/images/posts/kubernetes/307-kubernetes-1-17-feature-cis-volume-snapshot-beta/02-object-model.svg"
    caption="VolumeSnapshot（命名空间级）与 VolumeSnapshotContent（集群级）的双向绑定：Spec 指回去，Status 指过来，snapshotHandle 再把内容落到真实存储对象。" >}}

在此提醒所有使用卷快照 API 构建控制器的开发者：在使用某个 VolumeSnapshot API 对象之前，请先校验 VolumeSnapshot 与其绑定的 VolumeSnapshotContent 之间的双向绑定，确认绑定完整且正确（不这么做可能引发安全问题）。

```
kubectl describe volumesnapshotcontent
```

```
Name:         snapcontent-32ceaa2a-3802-4edd-a808-58c4f1bd7869
Namespace:
Labels:       <none>
Annotations:  <none>
API Version:  snapshot.storage.k8s.io/v1beta1
Kind:         VolumeSnapshotContent
Metadata:
  Creation Timestamp:  2019-11-16T00:36:04Z
  Finalizers:
    snapshot.storage.kubernetes.io/volumesnapshotcontent-bound-protection
  Generation:        1
  Resource Version:  1292
  Self Link:         /apis/snapshot.storage.k8s.io/v1beta1/volumesnapshotcontents/snapcontent-32ceaa2a-3802-4edd-a808-58c4f1bd7869
  UID:               7dfdf22e-0b0c-4b71-9ddf-2f1612ca2aed
Spec:
  Deletion Policy:  Delete
  Driver:           testdriver.csi.k8s.io
  Source:
    Volume Handle:             d1b34a5f-0808-11ea-808a-0242ac110003
  Volume Snapshot Class Name:  test-snapclass
  Volume Snapshot Ref:
    API Version:       snapshot.storage.k8s.io/v1beta1
    Kind:              VolumeSnapshot
    Name:              test-snapshot
    Namespace:         default
    Resource Version:  1286
    UID:               32ceaa2a-3802-4edd-a808-58c4f1bd7869
Status:
  Creation Time:    1573864564608810101
  Ready To Use:     true
  Restore Size:     1073741824
  Snapshot Handle:  127c5798-0809-11ea-808a-0242ac110003
Events:             <none>
```

#### 用 Kubernetes 导入已有卷快照

你随时可以通过手工创建一个 VolumeSnapshotContent 对象来表示已存在的卷快照，从而把这个快照暴露给 Kubernetes。由于 VolumeSnapshotContent 是非命名空间级的 API 对象，只有集群管理员才可能有权限创建它。通过指定 `volumeSnapshotRef`，集群管理员可以精确指定哪位用户能使用这个快照。

例如，下面这个 VolumeSnapshotContent 暴露了一个名为 `7bdd0de3-aaeb-11e8-9aae-0242ac110002`、属于名为 `testdriver.csi.k8s.io` 的 CSI driver 的卷快照。

要表示一个已存在的快照，集群管理员应以如下字段创建 VolumeSnapshotContent 对象：

- `driver` —— 用来处理该卷的 CSI driver。该字段必填。
- `source` —— 快照的标识信息
- `snapshotHandle` —— 快照的名称/标识符。该字段必填。
- `volumeSnapshotRef` —— 指向该内容应绑定的 VolumeSnapshot 对象。
- `name` 与 `namespace` —— 指定该内容所绑定的 VolumeSnapshot 对象的名称与命名空间。
- `deletionPolicy` —— 合法值为 `Delete` 与 `Retain`。若 `deletionPolicy` 为 `Delete`，则底层存储快照会随 VolumeSnapshotContent 对象一起被删除。若 `deletionPolicy` 为 `Retain`，则底层快照与 VolumeSnapshotContent 都会保留。

```
apiVersion: snapshot.storage.k8s.io/v1beta1
kind: VolumeSnapshotContent
metadata:
  name: manually-created-snapshot-content
spec:
  deletionPolicy: Delete
  driver: testdriver.csi.k8s.io
  source:
    snapshotHandle: 7bdd0de3-aaeb-11e8-9aae-0242ac110002
  volumeSnapshotRef:
    name: test-snapshot
    namespace: default
```

VolumeSnapshotContent 对象创建之后，用户可以创建一个指向它的 VolumeSnapshot 对象。VolumeSnapshot 对象的名称与命名空间必须与 VolumeSnapshotContent 的 `volumeSnapshotRef` 中指定的名称/命名空间一致。它需要指定以下字段：
`volumeSnapshotContentName` —— 上面指定的卷快照内容名称。该字段必填。
`volumeSnapshotClassName` —— 卷快照类名称。该字段可选。

```
apiVersion: snapshot.storage.k8s.io/v1beta1
kind: VolumeSnapshot
metadata:
  name: manually-created-snapshot
spec:
  source:
        volumeSnapshotContentName: test-content
```

两个对象都创建之后，通用快照控制器会校验 VolumeSnapshot 与 VolumeSnapshotContent 对象之间的绑定是否正确，并把 VolumeSnapshot 标记为 ready（如果 CSI driver 支持 `ListSnapshots` 调用，控制器还会校验所引用的快照是否存在）。CSI external-snapshotter sidecar 在 CSI 的 ListSnapshots 方法已实现时会检查快照是否存在，否则就假定快照存在。external-snapshotter sidecar 会把 VolumeSnapshotContent 的 status 字段中的 `readyToUse` 置为 true。通用快照控制器据此把快照标记为 ready。

## 从快照创建卷

一旦你有了一个已绑定且 ready 的 VolumeSnapshot 对象，就可以用它来供给一个用快照数据预填充的新卷。

要用快照数据预填充一个新卷，请使用 `PersistentVolumeClaim` 中的 `dataSource` 字段。它有三个参数：
`name` —— 作为来源使用的 VolumeSnapshot 对象名称
`kind` —— 必须是 VolumeSnapshot
`apiGroup` —— 必须是 snapshot.storage.k8s.io

源 VolumeSnapshot 对象的命名空间被假定与 `PersistentVolumeClaim` 对象的命名空间相同。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-restore
  namespace: demo-namespace
spec:
  storageClassName: testdriver.csi.k8s.io
  dataSource:
    name: manually-created-snapshot
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

`PersistentVolumeClaim` 对象创建后，会触发供给一个用指定快照数据预填充的新卷。

## 作为存储厂商，如何为我的 CSI driver 增加快照支持？

要实现快照特性，CSI driver 必须增加对额外控制器能力 `CREATE_DELETE_SNAPSHOT` 与 `LIST_SNAPSHOTS` 的支持，并实现额外的控制器 RPC：`CreateSnapshot`、`DeleteSnapshot` 与 `ListSnapshots`。细节见 [CSI spec](https://github.com/container-storage-interface/spec/blob/master/spec.md) 与 [Kubernetes-CSI Driver 开发者指南](https://kubernetes-csi.github.io/docs/snapshot-restore-feature.html)。

尽管 Kubernetes 对 CSI 卷驱动的打包与部署尽可能少做规定，它还是提供了一个建议机制，用来在 Kubernetes 上部署任意容器化的 CSI driver，以简化容器化 CSI 兼容卷驱动的部署。

作为这套推荐部署流程的一部分，Kubernetes 团队提供了一些 sidecar（辅助）容器，其中就包括 [external-snapshotter sidecar](https://kubernetes-csi.github.io/docs/external-snapshotter.html) 容器。

external-snapshotter 监视 Kubernetes API server 上的 VolumeSnapshotContent 对象，并针对某个 CSI endpoint 触发 `CreateSnapshot` 与 `DeleteSnapshot` 操作。CSI 的 [external-provisioner sidecar 容器](https://kubernetes-csi.github.io/docs/external-provisioner.html)也已更新，支持使用 PVC 的 dataSource 字段从快照恢复卷。

为支持快照特性，建议存储厂商在部署 external provisioner 的同时，连同 CSI driver 一起部署 external-snapshotter sidecar 容器。

## Beta 有哪些局限？

Kubernetes 卷快照的 Beta 实现有以下局限：

- 不支持把已有卷回退到某个快照所代表的更早状态（Beta 只支持从快照供给新卷）。
- 除存储系统自身提供的保证（例如崩溃一致性）之外，不提供任何快照一致性保证。这些应当由更高层的 API/控制器负责。

## 下一步是什么？

视反馈与采纳情况，Kubernetes 团队计划在 1.18 或 1.19 中把 CSI 快照实现推进到 GA。我们感兴趣的支持方向包括一致性组（consistency groups）、应用一致性快照、工作负载静默（workload quiescing）、就地恢复（in-place restores）、卷备份等。

## 我还能在哪了解更多？

你也可以看看 [external-snapshotter 源码仓库](https://github.com/kubernetes-csi/external-snapshotter)。

快照特性的更多文档见[这里](http://k8s.io/docs/concepts/storage/volume-snapshots)与[这里](https://kubernetes-csi.github.io/docs/)。

## 如何参与？

这个项目与 Kubernetes 的所有部分一样，是众多背景各异的贡献者共同努力的结果。

我们要特别感谢在过去几个季度里挺身而出、帮助项目达到 Beta 的贡献者：

- Xing Yang (xing-yang)
- Xiangqian Yu (yuxiangqian)
- Jing Xu (jingxu97)
- Grant Griffiths (ggriffiths)
- Can Zhu (zhucan)

特别感谢以下各位在设计上的深刻评审与周全考虑：

- Michelle Au (msau42)
- Saad Ali (saadali)
- Patrick Ohly (pohly)
- Tim Hockin (thockin)
- Jordan Liggitt (liggitt).

有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage 特别兴趣小组（SIG）](https://github.com/kubernetes/community/tree/master/sig-storage)。我们正在快速成长，始终欢迎新贡献者。

我们还会定期举行 [SIG-Storage 快照工作组会议](https://docs.google.com/document/d/1qdfvAj5O-tTAZzqJyz3B-yczLLxOiQd-XKpJmTEMazs/edit?usp=sharing)。欢迎新同学加入设计与开发讨论。

---

## 总结

- **本篇的核心事实是「默认开启」**。v1.17 之前快照要显式打开 feature gate 并手工装组件；v1.17 起 API 与控制器随标准部署一起到位，但 CRD、snapshot controller、CSI driver 这三样仍然得有人装——发行版替你装了才算真的开箱可用。
- **升级时最疼的是 API 不兼容**。`DeletionPolicy` 从可选变必填，`Source` 从可选变必填，v1alpha1 的清单不能直接搬到 v1beta1。如果集群里还留着 alpha 时代的 VolumeSnapshot 对象，迁移前要逐条核对字段。
- **部署拓扑是「每集群一份 controller + 每 driver 一份 sidecar」**。这是 Beta 最重要的架构调整，也是最容易部署错的地方：多个 driver 共存时如果给每个 driver 都装一份 snapshot controller，它们会互相抢同一个 VolumeSnapshotContent。
- **快照不等于备份，更不等于一致性备份**。API 明确不提供一致性保证，数据库这类应用在打快照前仍需暂停写入或调用自身的冻结接口；把「有个快照」当成「数据安全」是这一阶段最常见的误判。
- **能力边界要记住**：只能从快照新建卷，不能就地回滚；只支持 CSI，in-tree 与 Flex 插件都无缘该特性。需要回滚的场景得靠「从快照建新卷 + 切流量」自己实现。
- **下一步是 GA 而非新能力**：1.18 或 1.19 是官方给出的 GA 目标窗口，届时才会讨论一致性组、工作负载静默、就地恢复这些 Beta 阶段明确不具备的能力。
