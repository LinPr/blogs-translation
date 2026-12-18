# Kubernetes 1.25：在节点侧扩容 CSI 卷时使用 Secret（Alpha）

> 原文标题：Kubernetes 1.25: Use Secrets for Node-Driven Expansion of CSI Volumes
> 原文链接：https://kubernetes.io/blog/2022/09/21/kubernetes-1-25-use-secrets-while-expanding-csi-volumes-on-node-alpha/
> 发布日期：2022-09-21
> 原文作者：Humble Chirammal (Red Hat)、Louis Koo (deeproute.ai)

---

## 核心要点

- Kubernetes v1.25 引入 Alpha 特性：节点侧扩容（`nodeExpandVolume`）可以把 Secret 里的凭证一并传给 CSI driver，用于需要认证的后端存储。
- 该特性由 `CSINodeExpandSecret` 特性门控控制，必须在 kube-apiserver 与 kubelet 上同时开启；只对 CSI 存储生效，与内置存储驱动无关。
- 凭证在 StorageClass 上用 `csi.storage.k8s.io/node-expand-secret-name` 与 `csi.storage.k8s.io/node-expand-secret-namespace` 两个参数声明。
- 启用后 PersistentVolume 的 `spec.csi.nodeExpandSecretRef` 会记录该 Secret 的引用；未设置时 `NodeExpandVolume` 调用不带 secret。
- Storage SIG 计划在后续版本把该特性推进到 Beta，当前阶段主要等待 CSI driver 作者的测试与反馈。

## 导读

在此之前，"控制器侧扩容"能用 Secret，"节点侧扩容"却拿不到凭证——位于节点上的 kubelet 无法把 SAN fabric 口令、LUKS passphrase 这类信息交给 CSI driver，导致加密卷或在带认证的后端上扩容失败。v1.25 用 `CSINodeExpandSecret` 补上了这一段：StorageClass 声明 Secret 位置，kube-apiserver 与 kubelet 在 `NodeExpandVolume` 请求里带上 `secretRef`，CSI driver 就能连上后端完成扩容。文章交代了动机、如何声明、如何验证，以及当前 Alpha 的边界。

---

Kubernetes v1.25 已于本月早些时候发布，它引入了一个新特性：即使访问存储卷需要 secret（例如访问 SAN fabric 所需的凭证），集群也能扩容这些卷，以便完成节点侧扩容操作。这个新行为目前是 Alpha，必须开启特性门控（`CSINodeExpandSecret`）才能使用。同时，你必须使用 [CSI](https://kubernetes-csi.github.io/docs/) 存储；这个改动与 Kubernetes 内置的存储驱动无关。

要开启这个新的 Alpha 特性，你需要在 kube-apiserver 和 kubelet 上启用 `CSINodeExpandSecret` 特性门控。它开启的机制是：由 CSI driver 在 NodeExpansion 过程中接收 `secretRef` 配置，并借此在底层存储系统上完成节点侧扩容操作。

## 这到底是怎么回事？

在 Kubernetes v1.24 之前，你可以定义一个使用 [StorageClass Secret](https://kubernetes-csi.github.io/docs/secrets-and-credentials-storage-class.html) 的集群级 StorageClass，但没有任何机制可以指定：当存储在节点上被挂载、当卷必须在节点侧扩容时，那些操作该用哪套凭证。

Kubernetes CSI 已经为特定类型的卷扩容实现了类似机制，也就是 PersistentVolume 的扩容，且这次扩容与任何节点无关，称为 Controller Expansion（控制器扩容）。在这种情况下，你把 PersistentVolume 与一个包含卷扩容操作凭证的 Secret 关联起来，控制器扩容就能进行。CSI 也支持 `nodeExpandVolume` 操作，CSI driver 可以独立于 Controller Expansion 使用它，也可以与 Controller Expansion 一起使用——此时扩容由卷所挂载的那个节点发起。请参阅 [Kubernetes 1.24: Volume Expansion Now A Stable Feature](https://kubernetes.io/blog/2022/05/05/volume-expansion-ga/)。

- 有时 CSI driver 需要在执行节点级文件系统扩容之前，先检查后端块存储（或镜像）的实际大小。这样可以避免在文件系统扩容期间从后端存储集群拿到假阳性的返回。
- 当 PersistentVolume 表示加密的块存储时（例如使用 LUKS），你需要提供一个 passphrase 才能扩容设备，也才能让该设备上的文件系统增长。
- 节点扩容时的各种校验要求 CSI driver 能够连上后端存储集群。如果 `nodeExpandVolume` 请求里带有 `secretRef`，CSI driver 就能用它连上存储集群并执行集群操作。

## 它如何工作？

为了从这一版 Kubernetes 起启用该功能，SIG Storage 引入了一个新的特性门控 `CSINodeExpandSecret`。特性门控在集群上启用之后，NodeExpandVolume 请求就可以包含 `secretRef` 字段。NodeExpandVolume 请求属于 CSI 的一部分；例如，它是由 Kubernetes 控制平面发送给 CSI driver 的一个请求。

作为集群运维者，你可以把这些 secret 作为不透明参数写在 StorageClass 里，做法与你已经可以指定其他 CSI secret 数据的方式相同。StorageClass 需要设置一些 CSI 专有参数，下面是这些参数的例子：

```
csi.storage.k8s.io/node-expand-secret-name: test-secret
csi.storage.k8s.io/node-expand-secret-namespace: default
```

如果特性门控已启用、且 StorageClass 携带了上面的 secret 配置，CSI provisioner 就会从 Secret 中取得凭证，作为 NodeExpansion 请求的一部分。

需要 secret 才能在线扩容的 CSI 卷，会被设置 `NodeExpandSecretRef` 字段。如果该字段未设置，`NodeExpandVolume` 这个 CSI RPC 调用将不带 secret 发出。

下图示意这条凭证链路的走向：

![kubelet 发起 NodeExpandVolume 时，把 PV 上 nodeExpandSecretRef 指向的凭证一并交给 CSI driver，后者据此访问需要认证的后端存储。](/images/posts/kubernetes/459-kubernetes-1-25-use-secrets-while-expanding-csi-volumes-on-node-alpha/01-node-expand-secret.svg)

## 试用一下

1. 启用 `CSINodeExpandSecret` 特性门控（请参考 [Feature Gates](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)）。
2. 创建一个 Secret，然后创建一个使用该 Secret 的 StorageClass。

下面是一个保存凭证的 Secret 示例清单：

```
apiVersion: v1
kind: Secret
metadata:
  name: test-secret
  namespace: default
data:
stringData:
  username: admin
  password: t0p-Secret
```

下面是一个引用这些凭证的 StorageClass 示例清单：

```
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: csi-blockstorage-sc
parameters:
  csi.storage.k8s.io/node-expand-secret-name: test-secret   # the name of the Secret
  csi.storage.k8s.io/node-expand-secret-namespace: default  # the namespace that the Secret is in
provisioner: blockstorage.cloudprovider.example
reclaimPolicy: Delete
volumeBindingMode: Immediate
allowVolumeExpansion: true
```

## 输出示例

如果 PersistentVolumeClaim（PVC）创建成功，你可以在 PersistentVolume 的 `spec.csi` 字段里看到这份配置（找 `spec.csi.nodeExpandSecretRef`）。运行 `kubectl get persistentvolume <pv_name> -o yaml` 来确认它生效了，你应该会看到类似下面的内容：

```
apiVersion: v1
kind: PersistentVolume
metadata:
  annotations:
    pv.kubernetes.io/provisioned-by: blockstorage.cloudprovider.example
  creationTimestamp: "2022-08-26T15:14:07Z"
  finalizers:
  - kubernetes.io/pv-protection
  name: pvc-95eb531a-d675-49f6-940b-9bc3fde83eb0
  resourceVersion: "420263"
  uid: 6fa824d7-8a06-4e0c-b722-d3f897dcbd65
spec:
  accessModes:
  - ReadWriteOnce
  capacity:
    storage: 6Gi
  claimRef:
    apiVersion: v1
    kind: PersistentVolumeClaim
    name: csi-pvc
    namespace: default
    resourceVersion: "419862"
    uid: 95eb531a-d675-49f6-940b-9bc3fde83eb0
  csi:
    driver: blockstorage.cloudprovider.example
    nodeExpandSecretRef:
      name: test-secret
      namespace: default
    volumeAttributes:
      storage.kubernetes.io/csiProvisionerIdentity: 1648042783218-8081-blockstorage.cloudprovider.example
    volumeHandle: e21c7809-aabb-11ec-917a-2e2e254eb4cf
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: topology.hostpath.csi/node
          operator: In
          values:
          - racknode01
  persistentVolumeReclaimPolicy: Delete
  storageClassName: csi-blockstorage-sc
  volumeMode: Filesystem
status:
  phase: Bound
```

如果你随后触发在线存储扩容，kubelet 会加载该 Secret、把数据传给存储驱动，从而向 CSI driver 传递合适的凭证。

下面是一段调试日志示例：

```
I0330 03:29:51.966241       1 server.go:101] GRPC call: /csi.v1.Node/NodeExpandVolume
I0330 03:29:51.966261       1 server.go:105] GRPC request: {"capacity_range":{"required_bytes":7516192768},"secrets":"***stripped***","staging_target_path":"/var/lib/kubelet/plugins/kubernetes.io/csi/blockstorage.cloudprovider.example/f7c62e6e08ce21e9b2a95c841df315ed4c25a15e91d8fcaf20e1c2305e5300ab/globalmount","volume_capability":{"AccessType":{"Mount":{}},"access_mode":{"mode":7}},"volume_id":"e21c7809-aabb-11ec-917a-2e2e254eb4cf","volume_path":"/var/lib/kubelet/pods/bcb1b2c4-5793-425c-acf1-47163a81b4d7/volumes/kubernetes.io~csi/pvc-95eb531a-d675-49f6-940b-9bc3fde83eb0/mount"}
I0330 03:29:51.966360       1 nodeserver.go:459] req:volume_id:"e21c7809-aabb-11ec-917a-2e2e254eb4cf" volume_path:"/var/lib/kubelet/pods/bcb1b2c4-5793-425c-acf1-47163a81b4d7/volumes/kubernetes.io~csi/pvc-95eb531a-d675-49f6-940b-9bc3fde83eb0/mount" capacity_range:<required_bytes:7516192768 > staging_target_path:"/var/lib/kubelet/plugins/kubernetes.io/csi/blockstorage.cloudprovider.example/f7c62e6e08ce21e9b2a95c841df315ed4c25a15e91d8fcaf20e1c2305e5300ab/globalmount" volume_capability:<mount:<> access_mode:<mode:SINGLE_NODE_MULTI_WRITER > > secrets:<key:"XXXXXX" value:"XXXXX" > secrets:<key:"XXXXX" value:"XXXXXX" >
```

> 💡 **译注**：为什么凭证要挂在 StorageClass 上，而不是直接写进 PV 或 PVC？因为 PVC/PV 是用户与工作负载层的对象，把后端存储的账号口令塞进去既越权又会随对象扩散；而 StorageClass 代表"这类存储由谁怎么供给"，属于集群管理员的可控面。PV 上只留一个 `nodeExpandSecretRef` 的指针，真正内容留在 Secret 里，这样轮换凭证只需要改 Secret，不用重建卷。

## 未来

由于该特性仍处于 Alpha，Kubernetes Storage SIG 期望通过更多测试与实现，从 CSI driver 作者那里获得更新或反馈。社区计划在后续版本中最终将该特性提升为 Beta。

## 参与或了解更多？

该增强提案（KEP）包含了关于此特性历史与技术实现的大量细节。

想进一步了解 Kubernetes 中基于 StorageClass 的动态供给，请参考 [Storage Classes](https://kubernetes.io/docs/concepts/storage/storage-classes/) 与 [Persistent Volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)。

欢迎加入 Kubernetes [Storage SIG](https://github.com/kubernetes/community/blob/master/sig-storage/README.md)（Special Interest Group）来帮助我们增强这个特性。已经有不少好想法，我们也非常期待更多人的加入！

---

## 总结

- **问题定位**：控制器侧扩容（Controller Expansion）早就可以用 Secret，但节点侧扩容（`nodeExpandVolume`）拿不到凭证，因此加密卷、需要连 SAN fabric 的后端在节点侧扩不出来。
- **解法**：`CSINodeExpandSecret` 特性门控让 `NodeExpandVolume` 请求携带 `secretRef`，凭据来源由 StorageClass 的两个 `csi.storage.k8s.io/node-expand-secret-*` 参数声明，PV 上留下 `spec.csi.nodeExpandSecretRef` 指针。
- **边界**：仅对 CSI 驱动生效，内置（in-tree）存储驱动不受影响；必须同时在 kube-apiserver 与 kubelet 上开门控，只开一边不会生效。
- **落地顺序**：先建 Secret，再建引用它的 StorageClass，然后创建 PVC/PV；验证方式是 `kubectl get persistentvolume <pv_name> -o yaml` 查 `nodeExpandSecretRef` 是否被填上。
- **当前状态**：Alpha，Storage SIG 正在等待 CSI driver 作者的实际实现与测试反馈，计划在后续版本转 Beta；生产环境使用前建议先确认所用的 CSI driver 是否已支持。
