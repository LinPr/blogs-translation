# 介绍 Kubernetes 的容器存储接口（CSI）Alpha 版

> 原文标题：Introducing Container Storage Interface (CSI) Alpha for Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/01/introducing-container-storage-interface/
> 发布日期：2018-01-10

---

## 核心要点

- Kubernetes 1.9 引入 **CSI 的 alpha 实现**，卷插件第一次可以像部署 Pod 一样安装，第三方存储厂商不必再往 core 仓库里提交代码。
- CSI 解决的是 in-tree 插件的两个结构性痛点：插件与 kubelet/kube-controller-manager 一起编译发布，以及 FlexVolume 需要节点与 master 的 root 文件系统访问权限。
- alpha 阶段的部署方式是 sidecar 三件套：`external-attacher`（处理 VolumeAttachment）、`external-provisioner`（处理 PVC 的创建/删除卷）、`driver-registrar`（把驱动注册到 Node 对象的 annotation），CSI 驱动本身完全不需要知道 Kubernetes 的存在。
- 使用时仍走用户熟悉的 PVC / PV / StorageClass；`provisioner` 填 CSI 驱动名，`parameters` 会作为 `CreateVolume` 的参数透传给驱动。
- alpha 的明确限制：不支持 credential 字段、只支持文件卷不支持块卷、文件系统固定 ext4、必须部署 `external-attacher`（即使没实现 `ControllerPublishVolume`）、调度器尚无拓扑感知。
- 官方计划在 1.10 或 1.11 推到 beta；FlexVolume 会继续维护以兼容存量驱动，但新特性只加在 CSI。

## 导读

Kubernetes 的卷插件系统一直是它相对其他编排系统的差异点，但「怎么加一种新存储」却长期是核心代码库的负担：想支持一家存储厂商的设备，就得往 kubernetes/kubernetes 里提 PR。CSI 把这件事反转了——把规范外置到 container-storage-interface/spec，把驱动做成跑在集群里的容器，Kubernetes 只负责通过一组标准 gRPC 调用驱动它。这篇 2018 年 1 月的文章是 CSI 进入 Kubernetes 的起点，讲清了为什么要有它、谁在维护规范、alpha 版怎么用、以及当时还差什么。

---

Kubernetes 的关键差异点之一，一直是它强大的[卷插件系统](/docs/concepts/storage/volumes/)，它让许多不同类型的存储系统可以：

1. 在需要时自动创建存储。
2. 让存储在其被调度到的位置对容器可用。
3. 在不再需要时自动删除存储。

然而，往 Kubernetes 里添加对新存储系统的支持一直是件有挑战的事。

Kubernetes 1.9 引入了[容器存储接口（CSI）的 alpha 实现](https://github.com/kubernetes/features/issues/178)，它让安装新卷插件变得像部署一个 Pod 一样简单。它也让第三方存储提供商可以开发自己的方案，而无需往 Kubernetes 核心代码库里添加内容。

由于该特性在 1.9 中是 alpha，必须显式启用。alpha 特性不建议用于生产，但它很好地指示了项目的方向（在这里，是走向一个更具可扩展性、基于标准的 Kubernetes 存储生态）。

### 为什么需要 Kubernetes CSI？

Kubernetes 卷插件目前是「in-tree」的，意思是它们与核心 Kubernetes 二进制链接、编译、构建并一起发布。往 Kubernetes 添加对新存储系统（即一个卷插件）的支持，需要把代码提交进核心 Kubernetes 仓库。而对许多插件开发者来说，对齐 Kubernetes 的发布流程是很痛苦的。

已有的 [Flex Volume 插件](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-storage/flexvolume.md) 尝试通过暴露一个基于 exec 的外部卷插件 API 来缓解这种痛苦。虽然它让第三方存储厂商可以写 out-of-tree 的驱动，但为了部署这些第三方驱动文件，它需要访问节点机与 master 机的 root 文件系统。

除了难以部署，Flex 也没有解决插件依赖的痛苦：卷插件往往有大量外部依赖（例如对 mount 和文件系统工具的依赖）。这些依赖被假定在底层宿主 OS 上可用，而实际情况常常并非如此（安装它们又需要访问节点机的 root 文件系统）。

CSI 通过让存储插件可以 out-of-tree 开发、容器化、用标准 Kubernetes 原语部署，并通过用户熟悉且喜爱的 Kubernetes 存储原语（PersistentVolumeClaim、PersistentVolume、StorageClass）消费，解决了上述所有问题。

### 什么是 CSI？

CSI 的目标是为容器编排系统（CO，Container Orchestration System）建立一套标准化机制，把任意存储系统暴露给它们的容器化工作负载。CSI 规范源自各容器编排系统社区成员之间的合作——包括 Kubernetes、Mesos、Docker 和 Cloud Foundry。该规范独立于 Kubernetes 开发，维护在 <https://github.com/container-storage-interface/spec/blob/master/spec.md>。

Kubernetes v1.9 暴露了 CSI 规范的 alpha 实现，使兼容 CSI 的卷驱动可以部署在 Kubernetes 上并被 Kubernetes 工作负载消费。

### 如何在 Kubernetes 集群上部署 CSI 驱动？

CSI 插件作者会提供他们自己的、在 Kubernetes 上部署其插件的说明。

### 如何使用 CSI 卷？

假设集群上已经部署了某个 CSI 存储插件，你就可以通过熟悉的 Kubernetes 存储原语来使用它：PersistentVolumeClaim、PersistentVolume 和 StorageClass。

CSI 在 Kubernetes v1.9 中是 alpha 特性。要启用它，设置以下 flag：

```
# API server binary
--feature-gates=CSIPersistentVolume=true
--runtime-config=storage.k8s.io/v1alpha1=true

# API server binary and kubelet binaries
--feature-gates=MountPropagation=true
--allow-privileged=true
```

### 动态供给

对于支持动态供给的 CSI 存储插件，你可以通过创建指向该 CSI 插件的 StorageClass，来启用卷的自动创建/删除。

例如，下面这个 StorageClass 让一个名为 “com.example.team/csi-driver” 的 CSI 卷插件能够动态创建 “fast-storage” 卷。

```yaml
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: fast-storage
provisioner: com.example.team/csi-driver
parameters:
  type: pd-ssd
```

要触发动态供给，创建一个 PersistentVolumeClaim 对象。例如下面这个 PersistentVolumeClaim 会使用上面的 StorageClass 触发动态供给。

```yaml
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

当卷供给被触发时，参数 `type: pd-ssd` 会通过一次 `CreateVolume` 调用传给 CSI 插件 “com.example.team/csi-driver”。作为响应，外部卷插件会供给一个新卷，然后自动创建一个 PersistentVolume 对象来代表这个新卷。Kubernetes 随后把新的 PersistentVolume 对象绑定到这个 PersistentVolumeClaim 上，使其就绪可用。

如果 “fast-storage” 这个 StorageClass 被标记为 default，就无需在 PersistentVolumeClaim 里写 `storageClassName`，它会默认被使用。

### 预置卷

你随时可以通过手动创建 PersistentVolume 对象来在 Kubernetes 中暴露一个已存在的卷。例如下面这个 PersistentVolume 暴露了属于 CSI 存储插件 “com.example.team/csi-driver” 的、名为 “existingVolumeName” 的卷。

```yaml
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
    driver: com.example.team/csi-driver
    volumeHandle: existingVolumeName
    readOnly: false
```

### 挂接与挂载

你可以在任何 Pod 或 Pod 模板中引用绑定到 CSI 卷的 PersistentVolumeClaim。

```yaml
kind: Pod
apiVersion: v1
metadata:
  name: my-pod
spec:
  containers:
    - name: my-frontend
      image: dockerfile/nginx
      volumeMounts:
      - mountPath: "/var/www/html"
        name: my-csi-volume
  volumes:
    - name: my-csi-volume
      persistentVolumeClaim:
        claimName: my-request-for-storage
```

当引用了 CSI 卷的 Pod 被调度时，Kubernetes 会针对外部 CSI 插件触发相应操作（`ControllerPublishVolume`、`NodePublishVolume` 等），确保指定的卷被挂接、挂载，并能被 Pod 中的容器使用。

下图示意 CSI 各组件在一次卷供给与挂载中的分工：

{{< figure src="/images/posts/kubernetes/192-introducing-container-storage-interface/01-csi-arch.svg"
    caption="CSI 架构：controller 侧 sidecar（external-provisioner / external-attacher）负责卷的供给与挂接，node 侧由 kubelet 调 CSI 驱动的 NodeStage/NodePublish 完成挂载，驱动本身不需要感知 Kubernetes。" >}}

更多细节请参阅 CSI 实现的[设计文档](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md)和[文档](https://github.com/kubernetes-csi/docs/wiki/Setup)。

### 如何编写 CSI 驱动？

Kubernetes 对 CSI 卷驱动的打包与部署尽可能少做规定。在 Kubernetes 上部署 CSI 卷驱动的最低要求记录在[这里](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#third-party-csi-volume-drivers)。

最低要求文档里还有[一节](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md#recommended-mechanism-for-deploying-csi-drivers-on-kubernetes)，概述了在 Kubernetes 上部署任意容器化 CSI 驱动的推荐机制。存储提供商可以用这套机制来简化容器化 CSI 兼容卷驱动在 Kubernetes 上的部署。

作为这个推荐部署流程的一部分，Kubernetes 团队提供了以下 sidecar（辅助）容器：

- [external-attacher](https://github.com/kubernetes-csi/external-attacher)
  - 一个 sidecar 容器，它 watch Kubernetes 的 `VolumeAttachment` 对象，并针对 CSI endpoint 触发 `ControllerPublish` 与 `ControllerUnpublish` 操作。
- [external-provisioner](https://github.com/kubernetes-csi/external-provisioner)
  - 一个 sidecar 容器，它 watch Kubernetes 的 `PersistentVolumeClaim` 对象，并针对 CSI endpoint 触发 `CreateVolume` 与 `DeleteVolume` 操作。
- [driver-registrar](https://github.com/kubernetes-csi/driver-registrar)
  - 一个 sidecar 容器，它（将来）负责把 CSI 驱动注册到 kubelet，并把驱动自己的 NodeId（通过对 CSI endpoint 的 `GetNodeID` 调用获得）加到 Kubernetes Node API 对象的 annotation 上。

存储厂商可以用这些组件为自己的插件构建 Kubernetes 部署，同时让他们的 CSI 驱动完全不需要知道 Kubernetes。

### 在哪里能找到 CSI 驱动？

CSI 驱动由第三方开发和维护。你可以在[这里](https://github.com/kubernetes-csi/drivers)找到示例 CSI 驱动，但它们纯粹用于演示，不打算用于生产工作负载。

### Flex 怎么办？

[Flex Volume 插件](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-storage/flexvolume.md) 作为基于 exec 的机制存在，用于创建「out-of-tree」的卷插件。尽管它有一些缺点（上文已提及），Flex 卷插件会与新的 CSI 卷插件共存。SIG Storage 会继续维护 Flex API，使已有的第三方 Flex 驱动（已部署在生产集群中）继续工作。将来，新的卷特性只会加到 CSI，不会加到 Flex。

### in-tree 卷插件会怎样？

一旦 CSI 达到稳定，我们计划把大多数 in-tree 卷插件迁移到 CSI。随着 Kubernetes CSI 实现走向稳定，请留意更多细节。

### Alpha 的限制有哪些？

CSI 的 alpha 实现有以下限制：

- 不支持 `CreateVolume`、`NodePublishVolume` 和 `ControllerPublishVolume` 调用中的 credential 字段。
- 不支持块卷；只支持文件。
- 不支持指定文件系统，默认为 ext4。
- 即使 CSI 驱动没有实现 `ControllerPublishVolume`，它也必须与提供的 “external-attacher” 一起部署。
- CSI 卷不支持 Kubernetes 调度器的拓扑感知：简言之，就是把卷被供给在何处（zone、region 等）的信息共享出来，让 k8s 调度器能做出更聪明的调度决策。

### 下一步是什么？

取决于反馈和采用情况，Kubernetes 团队计划在 1.10 或 1.11 把 CSI 实现推进到 beta。

### 如何参与？

这个项目和所有 Kubernetes 项目一样，是来自不同背景的许多贡献者共同努力的结果。衷心感谢 Vladimir Vivien（[vladimirvivien](https://github.com/vladimirvivien)）、Jan Šafránek（[jsafrane](https://github.com/jsafrane)）、Chakravarthy Nelluri（[chakri-nelluri](https://github.com/chakri-nelluri)）、Bradley Childs（[childsb](https://github.com/childsb)）、Luis Pabón（[lpabon](https://github.com/lpabon)）和 Saad Ali（[saad-ali](https://github.com/saad-ali)），感谢他们为把 CSI 在 Kubernetes 中落地所付出的不懈努力。

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，请加入 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

> 💡 **译注**：CSI 的关键设计不是「又一个卷插件 API」，而是把**控制面与数据面彻底解耦**。`CreateVolume`、`ControllerPublishVolume` 这类控制操作由 controller 侧 sidecar 发起，可能需要跨节点、调用云厂商 API；`NodeStageVolume`、`NodePublishVolume` 这类数据面操作则必须跑在 Pod 所在节点上，由 kubelet 直接调驱动的 gRPC socket。两侧通过 `VolumeAttachment` 对象与 node annotation 交换状态，所以驱动可以只实现 node 侧（例如只支持本地盘），而 Kubernetes 不需要为每家存储写任何代码。这也解释了 alpha 限制里「即使没实现 ControllerPublishVolume 也必须部署 external-attacher」——那套 sidecar 的存在是为了维持对象状态机完整，而不是因为驱动需要它。

---

## 总结

1. **CSI 的价值在「谁写代码」的转移**。in-tree 时代，新存储支持=往 kubernetes/kubernetes 提 PR 并跟着发布节奏走；CSI 之后，驱动是集群里的一个容器，发布节奏归厂商自己。对 Kubernetes 而言，核心代码库不再为每家存储的 bug 负责。
2. **FlexVolume 是过渡方案，不是替代关系**。它靠 exec 调用宿主机脚本，能 out-of-tree 但需要 root 文件系统访问，且插件依赖仍假设宿主 OS 具备。CSI 用容器 + gRPC 同时解决了部署权限与依赖打包两个问题，所以原文明确「新特性只加 CSI」。
3. **sidecar 模式是这里最值得记住的架构手法**。`external-attacher`、`external-provisioner`、`driver-registrar` 把「Kubernetes 对象世界」翻译成「CSI gRPC 调用」，驱动保持纯净。后来这套做法成为 Kubernetes 扩展的标准范式（各类 operator 里的 controller 与 sidecar 分工都受它影响）。
4. **alpha 的限制项暴露了当时的真实短板**：块卷、自定义文件系统、credential 透传、调度器拓扑感知全部缺失。其中拓扑感知最要紧——没有它，调度器可能把 Pod 调到挂不上卷的可用区，这是 alpha 不适合生产的主要原因之一。
5. **迁移路径是渐进的**：Flex 共存 → CSI beta → in-tree 插件迁往 CSI。原文没有给时间表，只说「CSI 稳定之后」，这类迁移在后续版本里确实持续了数年（in-tree 插件至今仍在陆续退场）。
