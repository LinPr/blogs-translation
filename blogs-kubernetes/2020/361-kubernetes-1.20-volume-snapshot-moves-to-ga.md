# Kubernetes 1.20：卷快照（Volume Snapshot）转 GA

> 原文标题：Kubernetes 1.20: Kubernetes Volume Snapshot Moves to GA
> 原文链接：https://kubernetes.io/blog/2020/12/10/kubernetes-1.20-volume-snapshot-moves-to-ga/
> 发布日期：2020-12-10
> 原文作者：Xing Yang（VMware）、Xiangqian Yu（Google）

---

## 核心要点

- Volume Snapshot 在 Kubernetes v1.20 转为 GA：v1.12 引入 alpha，v1.13 经历一次不兼容的二次 alpha，v1.17 进入 beta。
- GA 后该特性在标准 Kubernetes 部署中默认启用且无法关闭；v1 与 v1beta1 两个版本同时提供，但**内部存储版本仍是 v1beta1**，后续版本才切到 v1 并逐步移除 v1beta1。
- v1 与 v1beta1 的 API 没有实质差异，唯一区别是 v1 引入更严格的校验；新增的 snapshot validation webhook 是「从 v1beta1 平滑迁移到 v1」的关键组件，不装它会导致非法快照对象在升级后无法删除。
- 快照只支持 CSI driver，不支持 in-tree 与 FlexVolume driver；当时已有超过 50 个 CSI driver 支持该特性。
- 能力边界：只能从快照**新建**卷，不支持把已有 PVC 回滚到快照所代表的历史状态；快照 API 也不提供任何应用一致性保证，需要用户自己暂停应用或冻结文件系统。

## 导读

卷快照是 Kubernetes 存储领域一个拖了很久的特性：2018 年 alpha、2019 年 beta、2020 年底才 GA，中间还经历过一次带破坏性变更的重做。这篇文章是 GA 时刻的官方说明，重点不在「快照是什么」，而在「GA 意味着哪些运行时行为变了」——默认开启且不可关闭、多了一个必须部署的 validation webhook、存储版本迁移路径怎么走、以及为什么只支持 CSI。文末给出了动态创建快照、导入已有快照、从快照恢复 PVC 三份完整 YAML，可以直接当作操作手册。读完你会知道为什么升级到 1.20 之前必须先检查 webhook 是否部署。

---

Kubernetes Volume Snapshot 特性现在在 Kubernetes v1.20 中转为 GA。它在 Kubernetes v1.12 中作为 [alpha](https://kubernetes.io/blog/2018/10/09/introducing-volume-snapshot-alpha-for-kubernetes/) 引入，随后在 Kubernetes v1.13 中推出[第二个 alpha](https://kubernetes.io/blog/2019/01/17/update-on-volume-snapshot-alpha-for-kubernetes/) 并带有破坏性变更，然后在 Kubernetes 1.17 中转为 [beta](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-cis-volume-snapshot-beta/)。本文概述该特性从 beta 走到 GA 的变更。

## 什么是卷快照？

许多存储系统（例如 Google Cloud Persistent Disk、Amazon Elastic Block Storage，以及很多本地存储系统）都提供为持久卷创建「快照」的能力。快照代表某个卷在某一时刻的副本。快照既可用于「复活」一个新卷（用快照数据预先填充），也可用于把已有卷恢复到之前的状态（即快照所代表的状态）。

## 为什么要把卷快照加进 Kubernetes？

Kubernetes 致力于在分布式应用与底层集群之间建立抽象层，让应用不必关心自己所运行集群的具体细节，应用部署也无需「针对特定集群」的知识。

Kubernetes Storage SIG 认定快照操作对许多有状态工作负载是至关重要的功能。例如，数据库管理员可能希望在开始一次数据库操作之前，先对数据库的卷做一次快照。

通过在 Kubernetes 中提供触发卷快照操作的标准方式，该特性让用户可以在任何 Kubernetes 环境上以可移植的方式把快照操作纳入流程，而不必关心底层存储是什么。

此外，这些 Kubernetes 快照原语是基础构建块，为 Kubernetes 上开发高级的、企业级的存储管理能力（包括应用级或集群级备份方案）提供了可能。

## 相对 beta 有什么新东西？

随着 Volume Snapshot 转为 GA，该特性在标准 Kubernetes 部署中默认启用，并且无法关闭。

为了让这个特性达到生产级质量，做了大量增强工作。

- Volume Snapshot API 与客户端库被移到了一个独立的 Go module。
- 新增了 snapshot validation webhook，对 volume snapshot 对象执行必要的校验。更多细节见 [Volume Snapshot Validation Webhook Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1900-volume-snapshot-validation-webhook)。
- 与 validation webhook 配套，volume snapshot controller 会开始给那些已经存在的非法快照对象打标签。这让用户可以识别出来、删掉非法对象并修正自己的工作流。一旦 API 切换到 v1 类型，这些非法对象就无法从系统中删除了。
- 为了更好地观察快照特性的运行情况，volume snapshot controller 中加入了第一批操作指标。
- 有更多在 GCP 上运行的端到端测试，在一个真实的 Kubernetes 集群里验证该特性。还引入了压力测试（基于 Google Persistent Disk 和 `hostPath` CSI Driver）来检验系统的健壮性。

除了引入更严格的校验之外，v1beta1 与 v1 的 Kubernetes 卷快照 API 之间没有差异。在本次发布（Kubernetes 1.20）中，v1 和 v1beta1 同时对外提供，而存储的 API 版本仍是 v1beta1。未来的版本会把存储版本切换到 v1，并逐步移除对 v1beta1 的支持。

> 💡 **译注**：这里讲的「存储版本」和「对外提供的版本」是两件不同的事。etcd 里实际持久化的对象编码用的是存储版本（此处仍是 v1beta1），API server 在读写时会做版本转换；所以 1.20 里你写 `apiVersion: snapshot.storage.k8s.io/v1` 的对象，落到 etcd 时仍是 v1beta1 编码。只有当集群里不再存在任何 v1beta1 编码的对象、控制器都已适配之后，才能安全地切换存储版本——这也是为什么 GA 不等于「旧的 apiVersion 立刻消失」，而是一个跨越多个版本的迁移过程。

## 哪些 CSI driver 支持卷快照？

快照只对 CSI driver 提供支持，不支持 in-tree 或 FlexVolume driver。请确认你集群上部署的 CSI driver 已经实现了快照相关接口。更多信息见 [Container Storage Interface (CSI) for Kubernetes GA](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)。

目前已有超过 [50 个 CSI driver](https://kubernetes-csi.github.io/docs/drivers.html) 支持 Volume Snapshot 特性。[GCE Persistent Disk CSI Driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver) 已经通过了从卷快照 beta 升级到 GA 的测试。其他 CSI driver 的 GA 级支持应该很快也会到位。

## 谁在用卷快照做产品？

截至本文发布时，[Kubernetes Data Protection Working Group](https://github.com/kubernetes/community/tree/master/wg-data-protection) 中以下参与者正在或已经用 Kubernetes 卷快照构建了产品。

- [Dell-EMC: PowerProtect](https://www.delltechnologies.com/en-us/data-protection/powerprotect-data-manager.htm)
- [Druva](https://www.druva.com/)
- [Kasten K10](https://www.kasten.io/)
- [NetApp: Project Astra](https://cloud.netapp.com/project-astra)
- [Portworx (PX-Backup)](https://portworx.com/products/px-backup/)
- [Pure Storage (Pure Service Orchestrator)](https://github.com/purestorage/pso-csi)
- [Red Hat OpenShift Container Storage](https://www.redhat.com/en/technologies/cloud-computing/openshift-container-storage)
- [Robin Cloud Native Storage](https://robin.io/storage/)
- [TrilioVault for Kubernetes](https://docs.trilio.io/kubernetes/)
- [Velero plugin for CSI](https://github.com/vmware-tanzu/velero-plugin-for-csi)

## 怎么部署卷快照？

Volume Snapshot 特性包含以下组件：

- [Kubernetes Volume Snapshot CRD](https://github.com/kubernetes-csi/external-snapshotter/tree/master/client/config/crd)
- [Volume snapshot controller](https://github.com/kubernetes-csi/external-snapshotter/tree/master/pkg/common-controller)
- [Snapshot validation webhook](https://github.com/kubernetes-csi/external-snapshotter/tree/master/pkg/validation-webhook)
- CSI Driver 以及 [CSI Snapshotter sidecar](https://github.com/kubernetes-csi/external-snapshotter/tree/master/pkg/sidecar-controller)

强烈建议 Kubernetes 发行方把 volume snapshot controller、CRD 和 validation webhook 作为集群管理流程的一部分打包并部署（与任何 CSI Driver 无关）。

{{< figure src="/images/posts/kubernetes/361-kubernetes-1.20-volume-snapshot-moves-to-ga/01-snapshot-flow.svg"
    caption="动态创建卷快照的组件链路：用户只声明 VolumeSnapshot，snapshot controller 生成并绑定 VolumeSnapshotContent，每个 CSI driver 旁的 CSI Snapshotter sidecar 负责真正调用驱动创建快照。" >}}

#### 警告：

snapshot validation webhook 是从 v1beta1 平滑过渡到 v1 API 的关键组件。不安装 snapshot validation webhook，就无法阻止非法的 volume snapshot 对象被创建或更新，进而会在后续升级中阻塞这些非法 volume snapshot 对象的删除。

如果你的集群没有预装正确的组件，可以手动安装。细节见 [CSI Snapshotter](https://github.com/kubernetes-csi/external-snapshotter#readme) 的 README。

## 怎么用卷快照？

假设所有必需组件（包括 CSI driver）都已部署并运行在你的集群上，你就可以用 `VolumeSnapshot` API 对象创建卷快照，或者用一个已存在的 `VolumeSnapshot` 来恢复 PVC——在 PVC 上指定 VolumeSnapshot 数据源即可。更多细节见[卷快照文档](/docs/concepts/storage/volume-snapshots/)。

#### 注意：

Kubernetes Snapshot API 不提供任何应用一致性保证。为了数据一致性，你必须在拍快照之前自己准备好应用（暂停应用、冻结文件系统等），可以手工做，也可以用更高层的 API/controller。

### 动态创建卷快照

要动态创建卷快照，先创建一个 `VolumeSnapshotClass` API 对象。

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshotClass
metadata:
  name: test-snapclass
driver: testdriver.csi.k8s.io
deletionPolicy: Delete
parameters:
  csi.storage.k8s.io/snapshotter-secret-name: mysecret
  csi.storage.k8s.io/snapshotter-secret-namespace: mysecretnamespace
```

然后基于一个 PVC 创建 `VolumeSnapshot` API 对象，指定 volume snapshot class。

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: test-snapshot
  namespace: ns1
spec:
  volumeSnapshotClassName: test-snapclass
  source:
    persistentVolumeClaimName: test-pvc
```

### 用 Kubernetes 导入已有的卷快照

要把一个已存在的卷快照导入 Kubernetes，先手工创建一个 `VolumeSnapshotContent` 对象。

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshotContent
metadata:
  name: test-content
spec:
  deletionPolicy: Delete
  driver: testdriver.csi.k8s.io
  source:
    snapshotHandle: 7bdd0de3-xxx
  volumeSnapshotRef:
    name: test-snapshot
    namespace: default
```

然后创建一个指向该 `VolumeSnapshotContent` 对象的 `VolumeSnapshot` 对象。

```
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: test-snapshot
spec:
  source:
        volumeSnapshotContentName: test-content
```

### 从快照恢复卷

一个已绑定且就绪的 `VolumeSnapshot` 对象可以用来恢复一个新卷，数据由快照数据预先填充，如下所示：

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-restore
  namespace: demo-namespace
spec:
  storageClassName: test-storageclass
  dataSource:
    name: test-snapshot
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

## 怎么让 CSI driver 支持快照？

关于如何在 CSI driver 中实现快照特性，见 [CSI spec](https://github.com/container-storage-interface/spec/blob/master/spec.md) 和 [Kubernetes-CSI Driver Developer Guide](https://kubernetes-csi.github.io/docs/snapshot-restore-feature.html)。

## 有哪些限制？

Kubernetes 卷快照的 GA 实现有以下限制：

- 不支持把已有的 PVC 回退到某个快照所代表的更早状态（只支持从快照创建新卷）。

### 如何了解更多？

快照 API 与控制器的代码仓库在这里：<https://github.com/kubernetes-csi/external-snapshotter>

快照特性的其他文档见这里：<http://k8s.io/docs/concepts/storage/volume-snapshots> 和 <https://kubernetes-csi.github.io/docs/>

## 如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者一起努力的结果。

我们要向过去几个季度站出来帮这个项目走到 GA 的贡献者致以衷心的感谢。感谢 Saad Ali、Michelle Au、Tim Hockin 和 Jordan Liggitt 在设计上给予的富有洞察力的评审和周密考虑；感谢 Andi Li 在增加 snapshot validation webhook 支持上的工作；感谢 Grant Griffiths 在 snapshot controller 中实现指标支持、以及处理 validation webhook 中的密码轮转；感谢 Chris Henzie、Raunak Shah 和 Manohar Reddy 编写了关键的 e2e 测试，以满足毕业所需的可扩展性和稳定性要求；感谢 Kartik Sharma 把快照 API 与客户端库迁移到独立的 go module；感谢 Raunak Shah 和 Prafull Ladha 在从 beta 到 GA 的升级测试上的帮助。

还有更多人帮助把快照特性从 beta 推向 GA。我们要感谢所有为这项努力做出贡献的人：

- [Andi Li](https://github.com/AndiLi99)
- [Ben Swartzlander](https://github.com/bswartz)
- [Chris Henzie](https://github.com/chrishenzie)
- [Christian Huffman](https://github.com/huffmanca)
- [Grant Griffiths](https://github.com/ggriffiths)
- [Humble Devassy Chirammal](https://github.com/humblec)
- [Jan Šafránek](https://github.com/jsafrane)
- [Jiawei Wang](https://github.com/Jiawei0227)
- [Jing Xu](https://github.com/jingxu97)
- [Jordan Liggitt](https://github.com/liggitt)
- [Kartik Sharma](https://github.com/Kartik494)
- [Madhu Rajanna](https://github.com/Madhu-1)
- [Manohar Reddy](https://github.com/boddumanohar)
- [Michelle Au](https://github.com/msau42)
- [Patrick Ohly](https://github.com/pohly)
- [Prafull Ladha](https://github.com/prafull01)
- [Prateek Pandey](https://github.com/prateekpandey14)
- [Raunak Shah](https://github.com/RaunakShah)
- [Saad Ali](https://github.com/saad-ali)
- [Saikat Roychowdhury](https://github.com/saikat-royc)
- [Tim Hockin](https://github.com/thockin)
- [Xiangqian Yu](https://github.com/yuxiangqian)
- [Xing Yang](https://github.com/xing-yang)
- [Zhu Can](https://github.com/zhucan)

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们增长很快，永远欢迎新的贡献者。

我们还会定期举行 [Data Protection Working Group 会议](https://docs.google.com/document/d/15tLCV3csvjHbKb16DVk-mfUmFry_Rlwo-2uG6KNGsfw/edit)。欢迎新面孔加入讨论。

---

## 总结

- **GA 的实质变化是「不可关闭 + 更严格校验」**：API 本身从 v1beta1 到 v1 没有字段级差异，真正新增的是 validation webhook 和一批操作指标。因此升级到 1.20 时，风险点不在 YAML 写法，而在组件是否装全。
- **webhook 不是可选项**：没有它，非法的 VolumeSnapshot 对象能继续被创建和更新，而一旦 API 切到 v1，这些对象会连删除都被阻塞。对发行版而言，controller + CRD + webhook 应当随集群管理流程一起交付，与 CSI driver 解耦。
- **只支持 CSI**：in-tree 与 FlexVolume driver 一律不支持。迁移到 CSI 是使用快照的前置条件，这也是 2019 年 CSI GA 之后存储插件生态整体迁移的一条主线。
- **两种建模方式**：动态创建只需 `VolumeSnapshot` + `VolumeSnapshotClass`，controller 自动生成并绑定 `VolumeSnapshotContent`；导入外部已有快照则相反，先手写 `VolumeSnapshotContent`（带 `snapshotHandle`），再用 `VolumeSnapshot` 引用它。
- **别指望它保证应用一致性**：快照是存储层的时点副本，数据库的 buffer、文件系统的 page cache 都不在其中。生产环境要么先静默应用，要么依赖上层的备份控制器（如 Velero）来协调。
- **恢复是单向的**：只能从快照建新卷，不能把现有 PVC 回滚到快照状态。需要「回滚」语义时，实际做法是新建 PVC 再从快照填数据，然后切换工作负载引用。
