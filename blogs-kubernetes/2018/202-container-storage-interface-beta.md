# 面向 Kubernetes 的容器存储接口（CSI）进入 Beta

> 原文标题：Container Storage Interface (CSI) for Kubernetes Goes Beta
> 原文链接：https://kubernetes.io/blog/2018/04/10/container-storage-interface-beta/
> 发布日期：2018-04-10

---

## 核心要点

- CSI 在 **Kubernetes v1.10 进入 beta**（v1.9 时是 alpha），并且**默认启用**，不再是 opt-in。
- beta 意味着兼容 CSI spec **v0.2**（此前是 v0.1）；两者之间有不兼容变更，存量驱动必须先升级到 0.2 才能在 1.10.0+ 上使用。
- 配套把 **mount propagation 推进到 beta**（容器化 CSI 驱动必需的双向挂载）、`VolumeAttachment` 进入 `storage/v1beta1`、`CSIPersistentVolumeSource` 提升为 beta 并新增 `VolumeAttributes` 字段。
- 卷插件的部署形态从「往节点 root 文件系统拷二进制」变成「用 DaemonSet + StatefulSet 部署容器」，配合官方提供的四个 sidecar：`external-attacher`、`external-provisioner`、`driver-registrar`、`livenessprobe`。
- 使用方式不变：仍是 PVC / PV / StorageClass；`StorageClass` 的 `parameters` 与 `csiProvisionerSecretName` 会作为 `CreateVolume` 的入参透传给驱动。
- beta 的明确限制：**不支持块卷（只有文件卷）**、必须部署 `external-attacher`（即使没实现 `ControllerPublishVolume`）、没有拓扑感知、`driver-registrar` 需要修改全部 Node 对象的权限。

## 导读

这是继 v1.9 的 CSI alpha 之后，Kubernetes 官方给出的 beta 版说明。它比 alpha 那篇更偏「操作手册」：新版改了什么、驱动怎么部署、PVC 怎么用、`StorageClass` 和 `PersistentVolume` 的字段长什么样、写一个驱动要满足哪些最低要求、FlexVolume 为什么被放弃、beta 还剩哪些坑。对正在评估要不要把自家存储接到 Kubernetes 上的团队来说，这篇文章的价值在于它把「规范侧的 v0.1 → v0.2 破坏性变更」与「集群侧默认启用」这两件事绑定在了一起——升级 Kubernetes 之前，驱动必须先行兼容。

---

Kubernetes 对容器存储接口（CSI）的实现，在 Kubernetes v1.10 中进入 beta。CSI 是在 Kubernetes v1.9 中[作为 alpha 引入](https://kubernetes.io/blog/2018/01/introducing-container-storage-interface)的。

Kubernetes 的特性通常以 alpha 引入，并在后续版本中推进到 beta（最终到 stable/GA）。这个过程让 Kubernetes 开发者能获得反馈、发现并修复问题、迭代设计，从而交付高质量、生产级的特性。

## 为什么要在 Kubernetes 中引入容器存储接口？

尽管 Kubernetes 已经提供了强大的卷插件系统，让消费不同类型的块存储与文件存储变得容易，但增加对新卷插件的支持一直很有挑战。因为卷插件目前是「in-tree」的——卷插件是 Kubernetes 核心代码的一部分，随核心 Kubernetes 二进制一起发布——想要为自家存储系统增加支持的厂商（哪怕只是在现有卷插件里修个 bug），都必须把自己的节奏对齐到 Kubernetes 的发布流程。

采用容器存储接口之后，Kubernetes 的卷层真正变得可扩展。第三方存储开发者现在可以编写并部署卷插件，在 Kubernetes 中暴露新的存储系统，而完全不需要碰 Kubernetes 核心代码。这将为支撑 Kubernetes 用户有状态容器化工作负载的存储带来更多选择。

> 💡 **译注**：「in-tree → out-of-tree」是理解 CSI 的主线。in-tree 的问题不只是「发版耦合」，还有供应链问题：每个存储厂商的驱动代码都要在 kubernetes/kubernetes 仓库里通过 review，维护者并不具备评判各家存储实现的能力。CSI 把接口定义外置成一份独立规范，Kubernetes 只保留一个通用的 CSI 卷插件去调用它——责任边界因此变得清晰：规范归社区，实现归厂商，调用归 kubelet。

## Beta 有哪些新内容？

随着提升为 beta，CSI 现在在标准 Kubernetes 部署中**默认启用**，而不再是 opt-in。

Kubernetes 的 CSI 实现进入 beta 还意味着：

- Kubernetes 兼容 CSI spec 的 [v0.2](https://github.com/container-storage-interface/spec/releases/tag/v0.2.0)（不再是 [v0.1](https://github.com/container-storage-interface/spec/releases/tag/v0.1.0)）
  - CSI spec v0.1 与 v0.2 之间存在破坏性变更，因此现有 CSI 驱动必须先更新为兼容 0.2，才能在 Kubernetes 1.10.0+ 上使用。
- [挂载传播（mount propagation）](/docs/concepts/storage/volumes/#mount-propagation)也进入了 beta。该特性允许容器与宿主机之间双向挂载，是容器化 CSI 驱动的必要条件。
- Kubernetes 的 `VolumeAttachment` 对象在 v1.9 中引入于 storage v1alpha1 group，现在被加入 storage v1beta1 group。
- Kubernetes 的 `CSIPersistentVolumeSource` 对象已提升为 beta。
  同时为 `CSIPersistentVolumeSource` 对象新增了 `VolumeAttributes` 字段（在 alpha 阶段，这些信息是通过 annotation 传递的）。
- Node authorizer 已更新，限制 kubelet 对 `VolumeAttachment` 对象的访问。
- Kubernetes 的 `CSIPersistentVolumeSource` 对象与 CSI external-provisioner 已修改，允许把 secret 传给 CSI 卷插件。
- Kubernetes 的 `CSIPersistentVolumeSource` 已修改，允许传入文件系统类型（此前总是假定为 `ext4`）。
- CSI spec 新增了一个可选调用 `NodeStageVolume`，Kubernetes 的 CSI 卷插件也已修改，在 `MountDevice` 期间调用 `NodeStageVolume`（在 alpha 阶段这一步是 no-op）。

## 如何在 Kubernetes 集群上部署 CSI 驱动？

CSI 插件作者必须自己提供在 Kubernetes 上部署其插件的说明。

Kubernetes-CSI 实现团队创建了一个[示例 hostpath CSI 驱动](https://kubernetes-csi.github.io/docs/example.html)。这个示例大致展示了 CSI 驱动的部署流程是什么样子。不过生产级驱动会用 DaemonSet 部署节点侧组件、用 StatefulSet 部署 controller 侧组件，而不是单个 Pod（例如可以参考 [GCE PD 驱动](https://github.com/GoogleCloudPlatform/compute-persistent-disk-csi-driver/blob/master/deploy/kubernetes/README.md)的部署文件）。

## 如何在 Kubernetes Pod 中使用 CSI 卷？

假设你的集群上已经部署了某个 CSI 存储插件，那么你可以通过熟悉的 Kubernetes 存储原语来使用它：`PersistentVolumeClaims`、`PersistentVolumes` 和 `StorageClasses`。

CSI 在 Kubernetes v1.10 中是 beta 特性。虽然它默认启用，但可能仍需要以下 flag：

- API server 二进制与 kubelet 二进制：
  - `--allow-privileged=true`
    - 大多数 CSI 插件需要双向挂载传播，而这只对特权 Pod 才能启用。特权 Pod 只允许在将该 flag 设为 true 的集群上运行（在 GCE、GKE、kubeadm 等环境中这是默认值）。

### 动态供给

对于支持动态供给的 CSI 存储插件，你可以通过创建一个指向该 CSI 插件的 `StorageClass` 来启用卷的自动创建与删除。

例如，下面这个 `StorageClass` 让一个名为 `com.example.csi-driver` 的 CSI 卷插件能够动态创建「`fast-storage`」卷。

```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: fast-storage
provisioner: com.example.csi-driver
parameters:
  type: pd-ssd
  csiProvisionerSecretName: mysecret
  csiProvisionerSecretNamespace: mynamespace
```

beta 新增的一点是，[默认的 CSI external-provisioner](https://github.com/kubernetes-csi/external-provisioner) 保留了 `csiProvisionerSecretName` 与 `csiProvisionerSecretNamespace` 两个参数键。如果指定了它们，它会取出对应的 secret，并在供给过程中传给 CSI 驱动。

动态供给由 `PersistentVolumeClaim` 对象的创建来触发。例如，下面这个 `PersistentVolumeClaim` 会使用上面的 `StorageClass` 触发动态供给。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: my-request-for-storage
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 5Gi
  storageClassName: fast-storage
```

当卷供给被调用时，参数 `type: pd-ssd` 以及引用到的 secret 会通过一次 `CreateVolume` 调用传给 CSI 插件 `com.example.csi-driver`。作为响应，外部卷插件会供给一个新卷，然后自动创建一个 `PersistentVolume` 对象来表示这个新卷。接着 Kubernetes 把新的 `PersistentVolume` 对象绑定到该 `PersistentVolumeClaim` 上，使其可用。

如果 `fast-storage` 这个 StorageClass 被标记为「default」，那么 `PersistentVolumeClaim` 里就不需要写 `storageClassName`，它会被默认使用。

下图是这条动态供给链路：

{{< figure src="/images/posts/kubernetes/202-container-storage-interface-beta/02-dynamic-provisioning.svg"
    caption="动态供给：PVC 通过 StorageClass 指名 provisioner，external-provisioner 代 Kubernetes 调用驱动的 CreateVolume，再自动创建 PV 并完成绑定。" >}}

### 预置卷

你随时可以通过手动创建 `PersistentVolume` 对象来表示一个已存在的卷，从而在 Kubernetes 中暴露它。例如，下面这个 `PersistentVolume` 暴露了一个名为 `existingVolumeName`、属于 CSI 存储插件 `com.example.csi-driver` 的卷。

```
apiVersion: v1
kind: PersistentVolume
metadata:
  name: my-manually-created-pv
spec:
  capacity:
    storage: 5Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  csi:
    driver: com.example.csi-driver
    volumeHandle: existingVolumeName
    readOnly: false
    fsType: ext4
    volumeAttributes:
      foo: bar
    controllerPublishSecretRef:
      name: mysecret1
      namespace: mynamespace
    nodeStageSecretRef:
      name: mysecret2
      namespace: mynamespace
    nodePublishSecretRef
      name: mysecret3
      namespace: mynamespace
```

### 挂接与挂载

你可以在任意 Pod 或 Pod 模板中引用一个已绑定到 CSI 卷的 `PersistentVolumeClaim`。

```
kind: Pod
apiVersion: v1
metadata:
  name: my-pod
spec:
  containers:
    - name: my-frontend
      image: nginx
      volumeMounts:
      - mountPath: "/var/www/html"
        name: my-csi-volume
  volumes:
    - name: my-csi-volume
      persistentVolumeClaim:
        claimName: my-request-for-storage
```

当引用了 CSI 卷的 Pod 被调度时，Kubernetes 会针对外部 CSI 插件触发相应的操作（`ControllerPublishVolume`、`NodeStageVolume`、`NodePublishVolume` 等），以确保指定的卷被挂接、挂载，并能被 Pod 中的容器使用。

下图是这三步的分工：

{{< figure src="/images/posts/kubernetes/202-container-storage-interface-beta/03-attach-mount.svg"
    caption="从调度到可用：attach 发生在 controller 侧（对应 VolumeAttachment），stage 与 publish 发生在节点侧，最后由 kubelet 把挂载点 bind mount 进容器。" >}}

更多细节请参阅 CSI 实现的[设计文档](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md)与[文档](https://kubernetes-csi.github.io/)。

## 如何编写 CSI 驱动？

Kubernetes 上的 CSI 卷驱动部署必须满足一些[最低要求](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#third-party-csi-volume-drivers)。

最低要求文档还概述了在 Kubernetes 上部署任意容器化 CSI 驱动的[建议机制](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#recommended-mechanism-for-deploying-csi-drivers-on-kubernetes)。存储提供商可以用这套机制来简化容器化 CSI 兼容卷驱动在 Kubernetes 上的部署。

作为建议部署流程的一部分，Kubernetes 团队提供了以下 sidecar（辅助）容器：

- [external-attacher](https://github.com/kubernetes-csi/external-attacher)
  - watch Kubernetes 的 `VolumeAttachment` 对象，并针对 CSI endpoint 触发 `ControllerPublish` 与 `ControllerUnpublish` 操作
- [external-provisioner](https://github.com/kubernetes-csi/external-provisioner)
  - watch Kubernetes 的 `PersistentVolumeClaim` 对象，并针对 CSI endpoint 触发 `CreateVolume` 与 `DeleteVolume` 操作
- [driver-registrar](https://github.com/kubernetes-csi/driver-registrar)
  - 把 CSI 驱动注册到 kubelet（未来），并把驱动自定义的 `NodeId`（通过对 CSI endpoint 调用 `GetNodeID` 取得）加到 Kubernetes Node API 对象的 annotation 上
- [livenessprobe](https://github.com/kubernetes-csi/livenessprobe)
  - 可以放进 CSI 插件 Pod，以启用 [Kubernetes Liveness Probe](/docs/tasks/configure-pod-container/configure-liveness-readiness-probes/) 机制

存储厂商可以用这些组件为自己的插件构建 Kubernetes 部署，同时让 CSI 驱动完全不需要感知 Kubernetes 的存在。

下图是这四个 sidecar 各自的职责：

{{< figure src="/images/posts/kubernetes/202-container-storage-interface-beta/01-csi-sidecars.svg"
    caption="CSI 部署形态：sidecar 容器 watch 存储 API 对象，再翻译成对 CSI 驱动的 gRPC 调用；驱动本身只实现 CSI 规范，不引入任何 Kubernetes 依赖。" >}}

## 在哪里可以找到 CSI 驱动？

CSI 驱动由第三方开发与维护。你可以在[示例与生产级 CSI 驱动](https://kubernetes-csi.github.io/docs/drivers.html)清单里找到一份非穷尽的列表。

## FlexVolume 怎么办？

正如 [alpha 发布博客](https://kubernetes.io/blog/2018/01/introducing-container-storage-interface)中提到的，[FlexVolume 插件](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-storage/flexvolume.md)是让 Kubernetes 卷插件系统可扩展的早期尝试。虽然它让第三方存储厂商能编写「out-of-tree」的驱动，但由于它是一套基于 exec 的 API，FlexVolume 要求把第三方驱动的二进制（或脚本）拷贝到每个节点（某些情况下还包括 master）root 文件系统的特殊插件目录里。仅为了部署一个卷插件，就需要集群管理员对每个节点的宿主机文件系统有写权限，还需要某种外部机制保证驱动文件被删除后能被重新创建。

除了部署困难，Flex 也没有解决插件依赖的痛苦：卷插件往往有许多外部依赖（例如对 mount 和文件系统工具的依赖）。这些依赖被假定在底层宿主 OS 上可用，而实际情况常常并非如此。

CSI 通过让存储插件可以 out-of-tree 开发、容器化、并用标准 Kubernetes 原语部署，解决了这些问题。

如果你对 in-tree 卷、CSI 与 Flex 之间的区别还有疑问，请参阅[卷插件 FAQ](https://github.com/kubernetes/community/blob/master/sig-storage/volume-plugin-faq.md)。

## in-tree 卷插件会怎样？

一旦 CSI 达到稳定，我们计划把大多数 in-tree 卷插件迁移到 CSI。随着 Kubernetes 的 CSI 实现接近稳定，更多细节敬请关注。

## beta 有哪些限制？

CSI 的 beta 实现有以下限制：

- 不支持块卷，只支持文件卷。
- 即使 CSI 驱动没有实现 `ControllerPublishVolume`，也必须用提供的 external-attacher sidecar 插件部署。
- CSI 卷不支持拓扑感知，包括：把卷供给位置的信息（zone、region 等）共享给 Kubernetes 调度器，以便做出更聪明的调度决策；以及让 Kubernetes 调度器、集群管理员或应用开发者指定卷应该在哪里供给。
- `driver-registrar` 需要修改所有 Kubernetes node API 对象的权限，这可能导致一个被攻陷的节点获得同样的能力。

## 下一步是什么？

取决于反馈与采用情况，Kubernetes 团队计划在 1.12 把 CSI 实现推进到 GA。

团队希望鼓励存储厂商开始开发 CSI 驱动、在 Kubernetes 上部署它们，并通过 Kubernetes Slack 频道 [wg-csi](https://kubernetes.slack.com/messages/C8EJ01Z46/details/)、Google group [kubernetes-sig-storage-wg-csi](https://groups.google.com/forum/#!forum/kubernetes-sig-storage-wg-csi)，或任何标准的 [SIG storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)向团队反馈。

## 如何参与？

这个项目与整个 Kubernetes 一样，是许多背景各异的贡献者共同努力的成果。

除了自 alpha 阶段起就参与 Kubernetes CSI 实现的贡献者：

- Bradley Childs（[childsb](https://github.com/childsb)）
- Chakravarthy Nelluri（[chakri-nelluri](https://github.com/chakri-nelluri)）
- Jan Šafránek（[jsafrane](https://github.com/jsafrane)）
- Luis Pabón（[lpabon](https://github.com/lpabon)）
- Saad Ali（[saad-ali](https://github.com/saad-ali)）
- Vladimir Vivien（[vladimirvivien](https://github.com/vladimirvivien)）

我们还要特别感谢本季度新加入、帮助项目走到 beta 的贡献者：

- David Zhu（[davidz627](https://github.com/davidz627)）
- Edison Xiang（[edisonxiang](https://github.com/edisonxiang)）
- Felipe Musse（[musse](https://github.com/musse)）
- Lin Ml（[mlmhl](https://github.com/mlmhl)）
- Lin Youchong（[linyouchong](https://github.com/linyouchong)）
- Pietro Menna（[pietromenna](https://github.com/pietromenna)）
- Serguei Bezverkhi（[sbezverk](https://github.com/sbezverk)）
- Xing Yang（[xing-yang](https://github.com/xing-yang)）
- Yuquan Ren（[NickrenREN](https://github.com/NickrenREN)）

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，随时欢迎新贡献者。

## 总结

1. **beta 的真实含义是「默认打开」**：CSI 在 1.10 中不再需要显式开启，这意味着测试集群与生产集群从升级那一刻起就在用 CSI 代码路径。
2. **升级顺序不能颠倒**：CSI spec v0.1 → v0.2 有破坏性变更，必须先更新驱动再升 Kubernetes，否则 `CreateVolume`/`ControllerPublish` 等调用会失败。
3. **sidecar 是 CSI 的「适配层」**：四个 sidecar 把 Kubernetes API 对象的变化翻译成 CSI 调用，驱动因此可以完全不含 Kubernetes 依赖——这也是后来绝大多数存储厂商的标准做法。
4. **beta 的四个限制要提前评估**：只有文件卷、必须带 external-attacher、没有拓扑感知（跨可用区挂载会失败）、`driver-registrar` 权限过大。前两个影响能不能用，第三个影响调度正确性，第四个是安全问题。
5. **FlexVolume 的退场不是能力问题而是形态问题**：它需要宿主机文件系统的写权限，这在托管集群里根本拿不到；CSI 把驱动容器化，才真正解决了部署与依赖两个痛点。
