# Kubernetes v1.26：跨命名空间存储数据源进入 Alpha

> 原文标题：Kubernetes v1.26: Alpha support for cross-namespace storage data sources
> 原文链接：https://kubernetes.io/blog/2023/01/02/cross-namespace-data-sources-alpha/
> 发布日期：2023-01-02
> 原文作者：Takafumi Takahashi (Hitachi Vantara)

---

## 核心要点

- v1.26 引入 Alpha 特性：PersistentVolumeClaim 的 `dataSourceRef` 新增 `namespace` 字段，可以从**另一个命名空间**的快照供货。
- 授权模型借用 Gateway API 的 `ReferenceGrant`：`csi-provisioner` 在**数据源所在命名空间**里查找允许访问的 grant，找到才供货。
- 复用 `dataSourceRef` 而非新增字段，是对已 GA 的 `AnyVolumeDataSource`（同命名空间供货）的自然延伸。
- 启用需要五件事同时到位：kube-apiserver 与 kube-controller-manager 开两个门控、装 `VolumeSnapshot` CRD、装 CSI Provisioner 并开门控、装 CSI 驱动、装 `ReferenceGrant` CRD。
- `csi-provisioner` 需要 `referencegrants`（API 组 `gateway.networking.k8s.io`）的 **get / list / watch** 权限，但仅在 CSI 驱动声明了对应 controller capability 时才需要。

## 导读

这是一篇标准的 Alpha 特性介绍：先讲清楚「同命名空间供货早就能做，跨命名空间为什么不行」，再给出 `dataSourceRef.namespace` 这个最小改动，最后用一个 dev / prod 两命名空间的完整例子把配置串起来。真正值得留意的不是字段本身，而是那个授权模型——`ReferenceGrant` 从 Gateway API 借来，把「谁可以引用我」的决定权交给数据源所有者，而不是请求方。如果你在做多租户集群的存储供给，或者只是好奇 Kubernetes 如何用「反向授权」跨越命名空间边界，这篇给出了可运行的样板。

---

Kubernetes v1.26 于上个月发布，引入了一个 Alpha 特性：即使源数据属于另一个命名空间，你也可以为 PersistentVolumeClaim 指定数据源。启用该特性后，你在新建的 PersistentVolumeClaim 的 `dataSourceRef` 字段里指定一个命名空间。Kubernetes 检查访问权限通过后，新的 PersistentVolume 就会从那个命名空间中指定的存储源填充数据。在 Kubernetes v1.26 之前，只要集群启用了 `AnyVolumeDataSource` 特性，你就已经可以从**同一个**命名空间中的数据源供应新卷。然而那只能用于同一命名空间内的数据源，因此用户无法在一个命名空间里用另一个命名空间的数据源为 PersistentVolumeClaim 供应 PersistentVolume。为解决这个问题，Kubernetes v1.26 在 PersistentVolumeClaim API 的 `dataSourceRef` 字段中新增了 Alpha 阶段的 `namespace` 字段。

## 工作原理

一旦 `csi-provisioner` 发现某个数据源的 `dataSourceRef` 带有非空的命名空间名称，它就会检查 PersistentVolumeClaim 的 `.spec.dataSourceRef.namespace` 字段所指命名空间内的所有 reference grant，以确认是否允许访问该数据源。如果任意一个 ReferenceGrant 允许访问，`csi-provisioner` 就会从该数据源供应卷。

下图是这条判定链路的顺序：

{{< figure src="/images/posts/kubernetes/486-cross-namespace-data-sources-alpha/01-flow.svg"
    caption="跨命名空间供货的判定顺序：先把「谁能访问我」的决定权交给数据源所在的命名空间，再谈供货。" >}}

## 试一试

使用跨命名空间卷供应需要满足以下条件：

- 为 kube-apiserver 与 kube-controller-manager 启用 `AnyVolumeDataSource` 和 `CrossNamespaceVolumeDataSource` [特性门控](/docs/reference/command-line-tools-reference/feature-gates/)
- 安装特定 `VolumeSnapShot` controller 的 CRD
- 安装 CSI Provisioner controller 并启用 `CrossNamespaceVolumeDataSource` 特性门控
- 安装 CSI 驱动
- 安装 ReferenceGrant 的 CRD

## 把它们串起来

想看它如何工作，可以安装这个示例并试一试。这个示例做的事是用 prod 命名空间中的 VolumeSnapshot 在 dev 命名空间里创建 PVC。那只是一个简单例子。在真实场景中，你可能需要更复杂的做法。

> 💡 **译注**：为什么要从 Gateway API 借 `ReferenceGrant`，而不是给 PVC 加个 `allowedNamespaces` 列表？因为这两种方向的信任主体不同。前者是「跨命名空间引用的**目标**方声明白名单」，数据源的所有者掌握决定权；后者则要求数据源所有者反向去猜谁想引用自己。多租户集群里，存储类、快照、Secret 这类资源的跨边界引用会越来越多，把授权声明放在资源所在处，才不需要任何一方去修改别人的对象。这也是为什么 `ReferenceGrant` 的 `from` / `to` 两个列表都必须写全 group、kind，必要时还要写 name。

### 本示例的前提假设

- 你的 Kubernetes 集群部署时已启用 `AnyVolumeDataSource` 与 `CrossNamespaceVolumeDataSource` 特性门控
- 存在两个命名空间：dev 与 prod
- CSI 驱动已部署
- *prod* 命名空间中已存在名为 `new-snapshot-demo` 的 VolumeSnapshot
- ReferenceGrant CRD（来自 Gateway API 项目）已部署

### 为 CSI Provisioner 授予 ReferenceGrant 的读权限

只有在 CSI 驱动具备 `CrossNamespaceVolumeDataSource` controller capability 时才需要访问 ReferenceGrant。对本示例而言，external-provisioner 需要对 `referencegrants`（API 组 `gateway.networking.k8s.io`）具备 **get**、**list** 与 **watch** 权限。

```
  - apiGroups: ["gateway.networking.k8s.io"]
    resources: ["referencegrants"]
    verbs: ["get", "list", "watch"]
```

### 为 CSI Provisioner 启用 CrossNamespaceVolumeDataSource 特性门控

把 `--feature-gates=CrossNamespaceVolumeDataSource=true` 加到 csi-provisioner 的命令行。例如，用下面这段 manifest 片段重新定义容器：

```
      - args:
        - -v=5
        - --csi-address=/csi/csi.sock
        - --feature-gates=Topology=true
        - --feature-gates=CrossNamespaceVolumeDataSource=true
        image: csi-provisioner:latest
        imagePullPolicy: IfNotPresent
        name: csi-provisioner
```

### 创建一个 ReferenceGrant

下面是一个示例 ReferenceGrant 的 manifest。

```
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-prod-pvc
  namespace: prod
spec:
  from:
  - group: ""
    kind: PersistentVolumeClaim
    namespace: dev
  to:
  - group: snapshot.storage.k8s.io
    kind: VolumeSnapshot
    name: new-snapshot-demo
```

### 使用跨命名空间数据源创建 PersistentVolumeClaim

Kubernetes 在 dev 上创建 PersistentVolumeClaim，CSI 驱动用 prod 上的快照填充 dev 上使用的 PersistentVolume。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: example-pvc
  namespace: dev
spec:
  storageClassName: example
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
  dataSourceRef:
    apiGroup: snapshot.storage.k8s.io
    kind: VolumeSnapshot
    name: new-snapshot-demo
    namespace: prod
  volumeMode: Filesystem
```

## 我该如何了解更多？

增强提案 [Provision volumes from cross-namespace snapshots](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3294-provision-volumes-from-cross-namespace-snapshots) 包含该特性的历史与技术实现的大量细节。

欢迎加入 [Kubernetes Storage Special Interest Group（SIG）](https://github.com/kubernetes/community/tree/master/sig-storage)，帮助我们一起完善这个特性。这里已经有很多好想法，我们非常期待更多。

## 致谢

精彩的软件来自出色的团队。特别感谢以下各位对 CrossNamespaceVolumeDataSouce 特性提出的深刻评审意见、周全的考量与宝贵的贡献：

- Michelle Au (msau42)
- Xing Yang (xing-yang)
- Masaki Kimura (mkimuram)
- Tim Hockin (thockin)
- Ben Swartzlander (bswartz)
- Rob Scott (robscott)
- John Griffith (j-griffith)
- Michael Henriksen (mhenriks)
- Mustafa Elbehery (Elbehery)

与大家一起工作非常愉快。

---

## 总结

- **一行字段解决一个边界问题**：跨命名空间供货的全部 API 变更，就是 `dataSourceRef` 上多了一个 `namespace`；其余靠 `ReferenceGrant` 这套既有授权语义完成。
- **授权是反向的**：检查发生在数据源所在的命名空间，由数据源所有者声明「允许谁引用我」，请求方无法自我授权。
- **缺一不可的启用清单**：两个 API server 门控 + VolumeSnapshot CRD + 带门控的 csi-provisioner + CSI 驱动 + ReferenceGrant CRD，少一个都跑不通。
- **RBAC 容易被忘**：external-provisioner 只有拿到 `referencegrants` 的 get / list / watch，才可能做出「允许」的判定。
- **仍是 Alpha**：字段语义、RBAC 细节与 CRD 版本都可能在后续版本变化，生产环境使用前请核对目标版本的文档。
