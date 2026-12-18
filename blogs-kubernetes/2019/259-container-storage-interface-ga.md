# Kubernetes 的容器存储接口（CSI）正式 GA

> 原文标题：Container Storage Interface (CSI) for Kubernetes GA
> 原文链接：https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/
> 发布日期：2019-01-15

---

## 核心要点

- CSI 的 Kubernetes 实现在 **v1.13 晋升 GA**：2018 年 1 月的 v1.9 是 alpha，v1.10 是 beta，v1.13 达到 GA 并被 [Kubernetes 弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)保护。
- v1.13 同时兼容 CSI spec **v1.0 与 v0.3**（不再支持 v0.2）；使用 0.3 及更老 API 的 driver 已弃用，计划在 **v1.15 移除**。
- `VolumeAttachment` 进入 **storage v1** 组，`CSIPersistentVolumeSource` 卷类型与 kubelet 的 **device plugin 注册机制**也一并 GA。
- 动态供给新增 `csi.storage.k8s.io/` 前缀的保留参数键（external-provisioner **v1.0.1+**），旧的 `csiProvisionerSecretName` 等键仍可用但已弃用。
- GA 版本仍有明确边界：**临时（ephemeral）本地卷必须先建 PVC**，不支持在 Pod 里内联引用 CSI 卷。
- 使用前提之一是 API server 与 kubelet 开启 `--allow-privileged=true`——多数 CSI driver 依赖双向 mount propagation，而它只对 privileged Pod 生效。

## 导读

这篇文章回答的是「CSI 到底 GA 了什么、对用户和 driver 作者分别意味着什么」。作者先讲清为什么要做 CSI：in-tree 卷插件把第三方存储代码塞进了 Kubernetes 核心二进制，既拖慢发版节奏，也带来可靠性与安全负担；再逐条列出 v1.13 的 API 变化（spec 版本、VolumeAttachment、CSIPersistentVolumeSource、device plugin 注册）；最后给出三条实操路径——怎么用 CSI 卷（PVC/PV/StorageClass）、怎么写 driver（六个 sidecar）、以及 GA 还留下哪些限制。读完你能判断自己集群里的存储方案是否需要迁移，以及迁移时该盯住哪几个版本号。

---

CSI（Container Storage Interface）的 Kubernetes 实现已在 Kubernetes v1.13 中晋升为 GA。CSI 支持最初以 alpha 形式随 Kubernetes v1.9 引入，随后在 Kubernetes v1.10 晋升为 beta。

GA 里程碑意味着 Kubernetes 用户可以依赖该特性及其 API，而不必担心未来出现不向后兼容的变更从而导致倒退。GA 特性受到 [Kubernetes 弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)的保护。

## 为什么要 CSI？

虽然在 CSI 之前 Kubernetes 已经提供了强大的卷插件系统，但为 Kubernetes 增加新的卷插件支持是件难事：卷插件都是"in-tree"的，也就是说它们的代码是 Kubernetes 核心代码的一部分，随 Kubernetes 核心二进制一起发布——存储厂商若想让 Kubernetes 支持自家存储系统（哪怕只是修一个已有卷插件的 bug），都被迫去对齐 Kubernetes 的发版流程。此外，第三方存储代码给核心 Kubernetes 二进制带来了可靠性与安全问题，而这些代码对 Kubernetes 维护者来说往往难以测试和维护，某些情况下甚至完全无法测试和维护。

CSI 是作为一个标准被开发出来的，用于向 Kubernetes 这类容器编排系统（Container Orchestration Systems，CO）上的容器化工作负载暴露任意块存储与文件存储系统。采用容器存储接口之后，Kubernetes 的卷层变得真正可扩展。借助 CSI，第三方存储提供商可以编写并部署插件，在 Kubernetes 中暴露新的存储系统，而完全不必触碰 Kubernetes 核心代码。这让 Kubernetes 用户在存储上有了更多选择，也让系统更安全、更可靠。

## 有哪些新东西？

随着晋升 GA，CSI 的 Kubernetes 实现引入了以下变化：

- Kubernetes 现在兼容 CSI spec [v1.0](https://github.com/container-storage-interface/spec/releases/tag/v1.0.0) 与 [v0.3](https://github.com/container-storage-interface/spec/releases/tag/v0.3.0)（而不再是 CSI spec [v0.2](https://github.com/container-storage-interface/spec/releases/tag/v0.2.0)）。
  - CSI spec v0.3.0 与 v1.0.0 之间存在破坏性变更，但 Kubernetes v1.13 同时支持两个版本，所以两个版本都能在 Kubernetes v1.13 上工作。
  - 请注意，随着 CSI 1.0 API 的发布，对使用 CSI API 0.3 及更老版本的 CSI driver 的支持已弃用，并计划在 Kubernetes v1.15 中移除。
  - CSI spec v0.2 与 v0.3 之间没有破坏性变更，因此 v0.2 的 driver 应该也能在 Kubernetes v1.10.0+ 上工作。
  - CSI spec v0.1 与 v0.2 之间存在破坏性变更，因此实现 CSI 0.1 的老 driver 必须先升级到至少兼容 0.2，才能在 Kubernetes v1.10.0+ 上使用。
- Kubernetes 的 `VolumeAttachment` 对象（v1.9 在 storage v1alpha1 组中引入，v1.10 加入 v1beta1 组）在 v1.13 中被加入 storage v1 组。
- Kubernetes 的 `CSIPersistentVolumeSource` 卷类型已晋升为 GA。
- [Kubelet device plugin 注册机制](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#device-plugin-registration)——即 kubelet 发现新 CSI driver 的方式——已在 Kubernetes v1.13 中晋升为 GA。

## 如何部署 CSI driver？

想知道如何在 Kubernetes 上部署或管理现有 CSI driver 的用户，应当查阅该 CSI driver 作者提供的文档。

## 如何使用 CSI 卷？

假设集群上已经部署了某个 CSI 存储插件，用户可以通过熟悉的 Kubernetes 存储 API 对象来使用 CSI 卷：`PersistentVolumeClaims`、`PersistentVolumes` 和 `StorageClasses`。文档见[这里](https://kubernetes.io/docs/concepts/storage/volumes/#csi)。

尽管 CSI 的 Kubernetes 实现在 Kubernetes v1.13 中是 GA 特性，它可能仍需以下 flag：

- API server 二进制与 kubelet 二进制：
  - `--allow-privileged=true`
    - 多数 CSI 插件需要双向 mount propagation（bidirectional mount propagation），而它只能对 privileged Pod 启用。只有在把该 flag 设为 true 的集群上才允许创建 privileged Pod（在 GCE、GKE、kubeadm 等环境中这是默认值）。

### 动态供给

对于支持动态供给（dynamic provisioning）的 CSI 存储插件，你可以创建一个指向该 CSI 插件的 `StorageClass`，从而启用卷的自动创建/删除。

例如下面这个 StorageClass 让一个名为 `csi-driver.example.com` 的 CSI 卷插件能够动态创建 "`fast-storage`" 卷。

```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: fast-storage
provisioner: csi-driver.example.com
parameters:
  type: pd-ssd
  csi.storage.k8s.io/provisioner-secret-name: mysecret
  csi.storage.k8s.io/provisioner-secret-namespace: mynamespace
```

作为 GA 的新增内容，[CSI external-provisioner](https://github.com/kubernetes-csi/external-provisioner)（v1.0.1+）会保留 `csi.storage.k8s.io/` 前缀的参数键。如果这些键不对应已知的键集合，其值会被直接忽略（而不会传给 CSI driver）。更早的 secret 参数键（`csiProvisionerSecretName`、`csiProvisionerSecretNamespace` 等）在 CSI external-provisioner v1.0.1 中仍然受支持，但已弃用，未来版本的 CSI external-provisioner 中可能被移除。

动态供给由 `PersistentVolumeClaim` 对象的创建触发。例如下面这个 `PersistentVolumeClaim` 会使用上面的 `StorageClass` 触发动态供给。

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

当卷供给被调用时，参数 `type: pd-ssd` 以及任意被引用的 secret 会通过 `CreateVolume` 调用传给 CSI 插件 `csi-driver.example.com`。作为响应，这个外部卷插件会供给一个新卷，然后自动创建一个 `PersistentVolume` 对象来表示该新卷。接着 Kubernetes 把这个新的 `PersistentVolume` 对象绑定到 `PersistentVolumeClaim`，使之可用。

如果 `fast-storage` 这个 `StorageClass` 被标记为 "default"，那么 `PersistentVolumeClaim` 中无需再写 `storageClassName`，它会默认使用该 StorageClass。

### 预先供给的卷

你随时可以通过手工创建一个 PersistentVolume 对象来表示已存在的卷，从而在 Kubernetes 中暴露这个预先存在的卷。例如下面这个 `PersistentVolume` 暴露了属于 CSI 存储插件 `csi-driver.example.com` 的、名为 `existingVolumeName` 的卷。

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
    driver: csi-driver.example.com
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

> 💡 **译注**：最后那段 `nodePublishSecretRef` 少了冒号，是原文 YAML 里就存在的笔误，直接 `kubectl create` 会报解析错误；照抄示例时请补成 `nodePublishSecretRef:`。这三个 secret 分别对应卷生命周期的三个阶段——controller 侧 attach、节点侧 stage、节点侧 publish，各自可能访问不同的凭据，所以 CSI 才允许分开配置而不是只给一个。

### 挂载与连接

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

当引用了 CSI 卷的 Pod 被调度时，Kubernetes 会针对外部 CSI 插件触发相应操作（`ControllerPublishVolume`、`NodeStageVolume`、`NodePublishVolume` 等），以确保指定的卷已被连接、挂载，并可被 Pod 中的容器使用。

![CSI 卷的挂载路径：Pod 落到节点后，kubelet 通过 gRPC 调用已注册的 CSI driver，由 driver 完成 NodeStage 与 NodePublish。](/images/posts/kubernetes/259-container-storage-interface-ga/01-csi-call-path.svg)

更多细节请参阅 CSI 实现的[设计文档](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/container-storage-interface.md)与[文档](https://kubernetes.io/docs/concepts/storage/volumes/#csi)。

## 如何编写 CSI driver？

[kubernetes-csi](https://kubernetes-csi.github.io/) 站点详细介绍了如何在 Kubernetes 上开发、部署和测试 CSI driver。一般来说，CSI driver 应当与下列 sidecar（辅助）容器一起部署在 Kubernetes 上：

- [external-attacher](https://github.com/kubernetes-csi/external-attacher)
  - 监视 Kubernetes 的 `VolumeAttachment` 对象，并对 CSI endpoint 触发 `ControllerPublish` 与 `ControllerUnpublish` 操作。
- [external-provisioner](https://github.com/kubernetes-csi/external-provisioner)
  - 监视 Kubernetes 的 `PersistentVolumeClaim` 对象，并对 CSI endpoint 触发 `CreateVolume` 与 `DeleteVolume` 操作。
- [node-driver-registrar](https://github.com/kubernetes-csi/node-driver-registrar)
  - 使用 [Kubelet device plugin 机制](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#device-plugin-registration)把 CSI driver 注册到 kubelet。
- [cluster-driver-registrar](https://github.com/kubernetes-csi/cluster-driver-registrar)（Alpha）
  - 通过创建 `CSIDriver` 对象把 CSI driver 注册到 Kubernetes 集群，该对象使 driver 能够定制 Kubernetes 与它交互的方式。
- [external-snapshotter](https://github.com/kubernetes-csi/external-snapshotter)（Alpha）
  - 监视 Kubernetes 的 `VolumeSnapshot` CRD 对象，并对 CSI endpoint 触发 `CreateSnapshot` 与 `DeleteSnapshot` 操作。
- [livenessprobe](https://github.com/kubernetes-csi/livenessprobe)
  - 可以放进 CSI 插件 Pod 中，以启用 [Kubernetes Liveness Probe](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-probes/)机制。

存储厂商可以用这些组件为自己的插件构建 Kubernetes 部署，而让自家的 CSI driver 完全不需要感知 Kubernetes。

> 💡 **译注**：这套 sidecar 架构是整个 CSI 设计里最关键的一层"隔离"。driver 只实现 CSI spec 定义的 gRPC 接口，Kubernetes 相关的逻辑（监听 `VolumeAttachment`、处理 `PersistentVolumeClaim`、向 kubelet 注册）全部搬进 sidecar 里。好处是 driver 可以在 Kubernetes 之外复用，也不必跟随 Kubernetes 版本升级——代价是每个 driver 部署都要带上一组额外容器，且 sidecar 版本与 driver 支持的 CSI spec 版本必须配对（下文卷快照的 `ReadyToUse` 变更就是反例）。

## CSI driver 列表

CSI driver 由第三方开发与维护。你可以在[这里](https://kubernetes-csi.github.io/docs/drivers.html)找到一份非权威的 CSI driver 列表。

## 那 in-tree 卷插件呢？

已有一个计划，把大多数持久化的远程 in-tree 卷插件迁移到 CSI。详见[设计文档](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/storage/csi-migration.md)。

## GA 版本的限制

CSI 的 GA 实现有以下限制：

- 临时（ephemeral）本地卷必须创建 PVC（不支持在 Pod 中内联引用 CSI 卷）。

## 下一步

- 把 Kubernetes 中仍处于 alpha 的 CSI 特性推进到 beta：
  - 原始块（raw block）卷
  - 拓扑感知——即 Kubernetes 能够理解并影响 CSI 卷被供给的位置（zone、region 等）。
  - 依赖 CSI CRD 的特性（例如 "Skip attach" 和 "Pod info on mount"）。
  - 卷快照
- 完成对本地临时卷的支持。
- 把远程持久化 in-tree 卷插件迁移到 CSI。

## 如何参与？

Kubernetes Slack 频道 [wg-csi](https://kubernetes.slack.com/messages/C8EJ01Z46/details/) 与 Google group [kubernetes-sig-storage-wg-csi](https://groups.google.com/forum/#!forum/kubernetes-sig-storage-wg-csi)，以及任意[标准 SIG storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 团队的好途径。

这个项目与整个 Kubernetes 一样，是来自不同背景的众多贡献者共同努力的成果。我们要向本季度挺身而出、帮助项目达成 GA 的新贡献者致以诚挚感谢：

- Saad Ali（[saad-ali](https://github.com/saad-ali)）
- Michelle Au（[msau42](https://github.com/msau42)）
- Serguei Bezverkhi（[sbezverk](https://github.com/sbezverk)）
- Masaki Kimura（[mkimuram](https://github.com/mkimuram)）
- Patrick Ohly（[pohly](https://github.com/pohly)）
- Luis Pabón（[lpabon](https://github.com/lpabon)）
- Jan Šafránek（[jsafrane](https://github.com/jsafrane)）
- Vladimir Vivien（[vladimirvivien](https://github.com/vladimirvivien)）
- Cheng Xing（[verult](https://github.com/verult)）
- Xing Yang（[xing-yang](https://github.com/xing-yang)）
- David Zhu（[davidz627](https://github.com/davidz627)）

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任一部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们的队伍在快速壮大，始终欢迎新的贡献者。

---

## 总结

- CSI GA 的实质是把「卷插件」从 Kubernetes 核心代码里彻底剥离：driver 只实现 CSI spec 的 gRPC 接口，Kubernetes 侧的逻辑由一组 sidecar 承担，因此厂商不必再跟随 Kubernetes 发版节奏。
- 版本适配是这篇文章最需要注意的地方：v1.13 同时支持 spec v1.0 与 v0.3，但 0.3 及更老的 driver 已弃用，v1.15 将被移除；sidecar 与 driver 的 spec 版本必须配对。
- 用户侧几乎没有新语法——仍然是 `StorageClass`、`PersistentVolumeClaim`、`PersistentVolume` 三件套；GA 真正带来的是 `VolumeAttachment` 进入 storage v1、`CSIPersistentVolumeSource` 稳定、以及 kubelet 通过 device plugin 机制发现 driver。
- 动态供给的参数键从 `csiProvisionerSecretName` 一类的裸键换成了 `csi.storage.k8s.io/` 前缀键，旧键可用但已弃用，写新 StorageClass 时应当直接用新键。
- 最容易踩的坑是权限：多数 driver 依赖双向 mount propagation，而它要求集群开启 `--allow-privileged=true`；GCE、GKE、kubeadm 默认开启，自建集群常常忘记。
- GA 不等于功能完整——raw block、拓扑感知、卷快照、以及「Pod 内联引用 CSI 卷」在 v1.13 仍未完成，临时本地卷还必须走 PVC。
