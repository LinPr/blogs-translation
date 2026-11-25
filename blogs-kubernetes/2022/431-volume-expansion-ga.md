# Kubernetes 1.24：卷扩容正式 GA

> 原文标题：Kubernetes 1.24: Volume Expansion Now A Stable Feature
> 原文链接：https://kubernetes.io/blog/2022/05/05/volume-expansion-ga/
> 发布日期：2022-05-05
> 原文作者：Hemant Kumar (Red Hat)

---

## 核心要点

- 卷扩容（volume expansion）在 1.8 以 alpha 引入、1.11 进入 beta，随 Kubernetes 1.24 正式 GA。
- 使用方式只有一步：改大 PVC 的 `spec.resources.requests.storage`，Kubernetes 会调用存储后端扩容卷，并在可能的情况下在线扩容 Pod 正在使用的文件系统。
- 扩容期间 PVC 上会出现 `Resizing` condition，扩容结束后自动移除；进度可以用 `kubectl describe pvc` 看事件。
- 默认可扩容的范围被两道闸门限制：卷类型本身支持扩容（CSI 驱动需具备 `EXPAND_VOLUME` 能力），且 PVC 是动态供给、其 StorageClass 的 `allowVolumeExpansion` 为 `true`。
- 扩容默认优先走在线路径：卷被 Pod 使用时也尝试在线扩容，只有驱动仅支持离线扩容时才需要先停 Pod。
- 1.23 起已支持"扩容失败后恢复"，让用户可以自助修复失败的 resize。

## 导读

Kubernetes 里改 PVC 的大小曾经是个"不可逆"的操作——PVC 一旦绑定，`spec.resources.requests.storage` 就只能读不能改，想扩只能重建 PVC 再搬数据。卷扩容把这件事变成了编辑一个字段：从 1.8 的 alpha 到 1.24 的 GA，它用了六个 release 才把在线扩容、文件系统扩容、失败恢复这几件事配齐。这篇文章讲清三件事：怎么触发扩容、什么样的卷才能被扩容、以及在线与离线两条路径的分界在哪。读完你能判断自己集群里的 PVC 到底能不能原地变大，以及扩容卡住时该看哪个字段。

---

卷扩容在 Kubernetes 1.8 作为 alpha 特性引入，1.11 进入 beta；随着 Kubernetes 1.24 发布，我们很高兴地宣布卷扩容正式可用（GA）。

这个特性让 Kubernetes 用户可以直接编辑自己的 `PersistentVolumeClaim` 对象、在 PVC Spec 里指定新的容量，Kubernetes 会借助存储后端自动扩容该卷，同时扩容 Pod 正在使用的底层文件系统——如果条件允许，整个过程完全不需要停机。

### 如何使用卷扩容

触发 PersistentVolume 扩容的方式，是编辑 PVC 的 `spec` 字段，把存储请求改成一个不同的（更大的）值。例如，给定下面这个 PVC：

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: myclaim
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi # specify new size here
```

把旧的 `1Gi` 换成新值，就等于请求扩容底层 PersistentVolume。改完请求容量之后，观察 PVC 的 `status.conditions` 字段，就能知道 resize 是否完成。

当 Kubernetes 开始扩容卷时，它会往 PVC 上添加 `Resizing` condition，扩容完成后该 condition 会被移除。扩容操作的更多进展信息，也可以通过监控与该 PVC 相关的事件获得：

```
kubectl describe pvc <pvc>
```

### 存储驱动支持

但并非每种卷类型默认可扩容。有些卷类型，比如 in-tree 的 hostpath 卷，根本不可扩容。对 CSI 卷来说，CSI 驱动必须在 controller service 或 node service 中（或按需在两处）具备 `EXPAND_VOLUME` 能力。请查阅你所使用 CSI 驱动的文档，确认它是否支持卷扩容。

支持卷扩容的 in-tree 卷类型，请参考卷扩容文档：[Expanding Persistent Volumes](/docs/concepts/storage/persistent-volumes/#expanding-persistent-volumes-claims)。

总的来说，为了对"哪些卷能被扩容"保留一定控制权，只有那些动态供给、且其 StorageClass 的 `allowVolumeExpansion` 参数被设为 `true` 的 PVC 才可扩容。

集群管理员必须编辑对应的 StorageClass 对象，把 `allowVolumeExpansion` 字段设为 `true`。例如：

```
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp2-default
provisioner: kubernetes.io/aws-ebs
parameters:
  secretNamespace: ""
  secretName: ""
allowVolumeExpansion: true
```

下图示意一次扩容请求要经过哪些环节才会真正落到存储上：

{{< figure src="/images/posts/kubernetes/431-volume-expansion-ga/01-expand-path.svg"
    caption="PVC 扩容请求的处理链路：用户改 PVC → StorageClass 的 allowVolumeExpansion 放行 → CSI 驱动以 EXPAND_VOLUME 能力执行卷与文件系统扩容。" >}}

### 在线扩容与离线扩容的对比

默认情况下，用户请求 resize 之后 Kubernetes 会立即尝试扩容卷。如果有一个或多个 Pod 正在使用该卷，Kubernetes 会尝试通过在线扩容来完成；因此卷扩容通常不需要应用停机。节点上的文件系统扩容同样是线上执行的，不需要关掉任何正在使用该 PVC 的 Pod。

如果你扩容的是一个未被使用的 PersistentVolume，Kubernetes 会做离线扩容（同样因为卷没有被使用，不会造成工作负载中断）。

不过在有些情况下——如果底层存储驱动只支持离线扩容——PVC 的使用者必须先停掉自己的 Pod，扩容才能成功。请查阅你的存储提供方文档，确认它支持哪种扩容模式。

卷扩容刚作为 alpha 特性引入时，Kubernetes 只支持节点上的离线文件系统扩容，因此要求用户重启 Pod 才能完成文件系统 resize。这一行为已经改变：无论底层 PersistentVolume 是在线还是离线，Kubernetes 都会尽力满足 resize 请求。如果你的存储提供方支持在线扩容，那么扩容完成不需要重启任何 Pod。

{{< figure src="/images/posts/kubernetes/431-volume-expansion-ga/02-online-vs-offline.svg"
    caption="在线与离线两条扩容路径的差别：前者在 Pod 运行中完成卷与文件系统扩容，后者在驱动只支持离线时才需要重建 Pod。" >}}

> 💡 **译注**：卷扩容被拆成"卷侧扩容"和"文件系统侧扩容"两步，是因为绝大多数存储后端只能在块设备层面把卷做大，而 ext4/xfs 这类文件系统不会自动感知块设备变大了。所以控制器先调用 CSI 的 `ControllerExpandVolume`，再由 kubelet 在节点上调用 `NodeExpandVolume` 把文件系统撑开——后者必须在卷被挂载到节点时执行，这才是"在线/离线"差异的真正来源。

## 下一步

尽管卷扩容已随最近的 v1.24 版本稳定下来，SIG Storage 仍在努力让 Kubernetes 用户扩容持久存储这件事变得更简单。Kubernetes 1.23 引入了从失败的卷扩容中恢复的特性，让用户可以在 resize 失败之后尝试自助修复。详见 [Recovering from volume expansion failure](/docs/concepts/storage/persistent-volumes/#recovering-from-failure-when-expanding-volumes)。

Kubernetes 贡献者社区也在讨论用 StatefulSet 驱动存储扩容的可能性。这个提案特性将允许你直接编辑 StatefulSet 对象，从而触发为某个 StatefulSet 提供存储的所有底层 PV 的扩容。详见增强提案 [Support Volume Expansion Through StatefulSets](https://github.com/kubernetes/enhancements/issues/661)。

---

## 总结

- **卷扩容的入口只有一个字段**：改大 PVC 的 `spec.resources.requests.storage`，剩下的由控制器和 kubelet 完成；判断是否完成看 `status.conditions` 里的 `Resizing` 何时消失。
- **"能不能扩容"由两个条件同时决定**：存储侧（卷类型或 CSI 驱动的 `EXPAND_VOLUME` 能力）与集群策略侧（StorageClass 的 `allowVolumeExpansion`）。任一条不满足，改 PVC 只会静默地不生效或报错，因此排查扩容问题时这两个地方都要看。
- **在线扩容是尽力而为，不是承诺**：Kubernetes 总会先试在线路径，但驱动只支持离线时仍得停 Pod。选存储产品时应把"是否支持在线扩容"当作硬指标，而不是等到业务需要扩容时才发现要停机。
- **`Resizing` condition 是排障的第一现场**，其次才是 PVC 事件。卷侧扩容成功但文件系统扩容失败时，PVC 会一直停在 `Resizing`，此时应检查节点上的 kubelet 日志而不是存储后端。
- **1.23 的失败恢复特性补齐了闭环**：扩容失败不再是死局，用户可以自助重试，这对运维是实打实的减负。
- 一句话概括：卷扩容把"扩容存储"从一次数据迁移降级成一次字段编辑，但前提是你的 StorageClass 和 CSI 驱动都同意。
