# Kubernetes 1.31：用于修改卷的 VolumeAttributesClass 进入 Beta

> 原文标题：Kubernetes 1.31: VolumeAttributesClass for Volume Modification Beta
> 原文链接：https://kubernetes.io/blog/2024/08/15/kubernetes-1-31-volume-attributes-class/
> 发布日期：2024-08-15
> 原文作者：Sunny Song (Google)、Matthew Cary (Google)

---

## 核心要点

- `VolumeAttributesClass`（VAC）在 Kubernetes 1.31 晋级 **Beta**，它补上了「卷的 IO 质量（IOPS / 吞吐）不可变」这个缺口——过去存储类和容量是描述卷的两个属性，而存储类不可改，只有容量能通过扩容调整。
- VAC 是**集群级**资源，保存 provisioner 专属参数（如 `provisioned-iops`、`provisioned-throughput`），由集群管理员像创建 StorageClass 一样预先创建。
- 用法是给 PVC 设 `spec.volumeAttributesClassName`；与 StorageClass 不同，这个字段**可以随时改**，Kubernetes 会调用 CSI 驱动的 `ModifyVolume` 让它真正生效。
- 该特性在 1.29 以 alpha 引入，依赖 CSI 侧的 ModifyVolume API；除特性门控外，你的 CSI 驱动也必须实现它，否则改了也没用。
- PVC 的 status 会同时跟踪**当前**与**期望**的属性类，PV 的 `spec.volumeAttributesClassName` 会被更新为实际生效的那一档。
- Beta 已知缺口：**配额（quota）支持**尚未实现，计划在 GA 补齐。

## 导读

Kubernetes 里的卷有两个描述维度：存储类（不可变）和容量（可通过扩容改变）。这对「纵向扩缩容」是个障碍——云厂商和存储厂商的卷普遍支持调 IOPS 和吞吐，工作负载跑起来之后也可能需要按压力调整，但 Kubernetes 没有 API 能做这件事。VolumeAttributesClass 就是为这件事加的：把 IO 参数抽象成一个可替换的类，挂到 PVC 上、随时改。v1.31 把它推到 beta。这篇文章给出了完整的示例 YAML 和 workflow，以及 beta 阶段还缺什么。

---

Kubernetes 中的卷一直由两个属性描述：它的存储类，以及它的容量。存储类是卷的不可变属性，而容量可以通过[卷扩容](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#expanding-persistent-volumes-claims)动态改变。

这让带卷的工作负载在做纵向扩缩容时变得复杂。云厂商和存储厂商常常提供允许指定 IO 服务质量（Performance）参数——比如 IOPS 或吞吐——并且能在工作负载运行期间调整这些参数的卷，但 Kubernetes 没有任何 API 可以修改它们。

我们很高兴地宣布，[VolumeAttributesClass KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/3751-volume-attributes-class/README.md) 自 Kubernetes 1.29 起处于 alpha，将在 1.31 进入 beta。它提供了一个通用的、Kubernetes 原生的 API，用于修改诸如 provisioned IO 之类的卷参数。

与 Kubernetes 中所有新的卷特性一样，这个 API 通过[容器存储接口（CSI）](https://kubernetes-csi.github.io/docs/)实现。除了 VolumeAttributesClass 特性门控之外，你所用 provisioner 对应的 CSI 驱动还必须支持新的 ModifyVolume API，也就是这个特性在 CSI 侧的那一半。

完整细节请参阅[完整文档](https://kubernetes.io/docs/concepts/storage/volume-attributes-classes/)。下面我们展示常见的工作流程。

### 动态修改卷属性

`VolumeAttributesClass` 是一个集群级资源，用于指定 provisioner 专属的属性。它们由集群管理员以与存储类相同的方式创建。例如，可以为 provisioned IO 较多或较少的卷，预先创建金、银、铜等一系列卷属性类。

```
apiVersion: storage.k8s.io/v1alpha1
kind: VolumeAttributesClass
metadata:
  name: silver
driverName: your-csi-driver
parameters:
  provisioned-iops: "500"
  provisioned-throughput: "50MiB/s"
---
apiVersion: storage.k8s.io/v1alpha1
kind: VolumeAttributesClass
metadata:
  name: gold
driverName: your-csi-driver
parameters:
  provisioned-iops: "10000"
  provisioned-throughput: "500MiB/s"
```

属性类被加到 PVC 上的方式，与存储类大体相同。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: test-pv-claim
spec:
  storageClassName: any-storage-class
  volumeAttributesClassName: silver
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 64Gi
```

与存储类不同，卷属性类是可以改变的：

```
kubectl patch pvc test-pv-claim -p '{"spec": "volumeAttributesClassName": "gold"}'
```

Kubernetes 会与 CSI 驱动协作，更新卷的属性。PVC 的状态会跟踪当前的属性类与期望的属性类。PV 资源也会被更新为新的卷属性类，该字段会被设置成 PV 当前实际生效的属性。

下图展示从属性类到 PV 生效状态的完整路径：

{{< figure src="/images/posts/kubernetes/594-kubernetes-1-31-volume-attributes-class/01-vac-workflow.svg"
    caption="管理员预先定义属性类，用户只改 PVC 上的一个字段；外部控制器再通过 CSI 的 ModifyVolume 让驱动真正调整卷，最后把结果回写到 PV。" >}}

> 💡 **译注**：为什么需要新增一种资源，而不是直接给 PV 加几个可写参数？因为「参数的含义」是 driver 专属的：同一组 `provisioned-iops` 在 AWS EBS、Ceph、NetApp 上的语义和取值单位都不完全相同。把它们收进一个由管理员预先定义、带 `driverName` 的类里，用户侧就只需要「选一档」，而不用理解具体驱动的参数；同时这也让集群管理员能控制哪些档位是可用的。这与 StorageClass 的设计动机完全一致——区别只在于它是**可变**的。

### Beta 阶段的限制

作为 beta 特性，仍有一些计划在 GA 提供的能力尚未就绪。最大的一项是配额（quota）支持，详情请参阅 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/3751-volume-attributes-class/README.md) 以及 [sig-storage](https://github.com/kubernetes/community/tree/master/sig-storage) 中的讨论。

关于各 CSI 驱动对该特性的支持情况，请参阅 [Kubernetes CSI 驱动列表](https://kubernetes-csi.github.io/docs/drivers.html)以获取最新信息。

---

## 总结

- **它解决的是「纵向调优」而不是「扩容」**：扩容改的是容量（`resources.requests.storage`），VAC 改的是性能参数（IOPS、吞吐）。两者正交，可以叠加使用，不要指望用 VAC 把卷调大。
- **可变性是关键差异**：`storageClassName` 建完就固定，`volumeAttributesClassName` 可以随时 patch。这使它成为第一个「能在运行中调整卷服务等级」的原生 API。
- **生效链路有三段，缺一不可**：特性门控打开、CSI 驱动实现 `ModifyVolume`、目标存储后端真的支持在线调整参数。任何一段不满足，PVC 上的期望值就只会停在 status 里，卷本身不变——排查时应当先看 PVC status 里的 current 与 desired 是否长期不一致。
- **配额是 beta 的已知窟窿**：没有配额意味着用户可以通过反复切换属性类把存储成本推高，多租户集群在 GA 之前需要靠其他手段（如准入控制）兜住这一点。
- **一句话**：VAC 把「卷的性能档位」从一个部署时的决定，变成了一个运行时可改的字段，代价是你需要驱动、后端和配额策略三方面都跟上。
