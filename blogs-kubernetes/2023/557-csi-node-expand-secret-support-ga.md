# Kubernetes 1.29：CSI 存储扩容支持认证，并正式可用

> 原文标题：Kubernetes 1.29: CSI Storage Resizing Authenticated and Generally Available in v1.29
> 原文链接：https://kubernetes.io/blog/2023/12/15/csi-node-expand-secret-support-ga/
> 发布日期：2023-12-15
> 原文作者：Humble Chirammal (VMware), Louis Koo (deeproute.ai)

---

## 核心要点

- v1.29 起，CSI 卷扩容过程中的**节点级扩容**可以携带认证信息：`nodeExpandSecret` 从 Beta 晋级 GA，默认启用，不再需要 feature gate。
- 解锁的场景有两类：LUKS 等加密块存储扩容时需要口令，以及 CSI 驱动在扩容前需要凭证访问 SAN/NAS fabric 或校验后端块设备真实容量。
- 使用方式是在 StorageClass 里写两个参数：`csi.storage.k8s.io/node-expand-secret-name` 与 `csi.storage.k8s.io/node-expand-secret-namespace`，Secret 内容随 `NodeExpandVolumeRequest` 下发。
- 前提条件是 CSI external-provisioner sidecar **v3.3.0 或以上**，且 CSI 驱动自身实现了对应的节点扩容能力。
- 该特性最早在 v1.25 以 Alpha 引入，v1.29 完成了 GA；升级不需要额外的开关动作，属于「能力默认就在」的变化。

## 导读

Kubernetes 的卷扩容分两段：控制面把后端存储「变大」，节点上再把文件系统「长大」。很长一段时间里，第二段是拿不到 Secret 的——这意味着需要凭证才能完成的节点扩容（访问 SAN 开关、解开 LUKS 加密卷、校验后端真实容量）只能绕路。这个特性在 v1.25 以 Alpha 出现，v1.29 正式 GA。本文说清它解决的具体问题、StorageClass 上要写哪两个参数、以及为什么必须搭配 v3.3.0 以上的 external-provisioner。如果你的集群跑在自建块存储或加密卷上，这一节值得细读。

---

Kubernetes v1.29 为 CSI（Container Storage Interface）存储扩容操作过程中的认证提供了正式可用（GA）的支持。

让我们回顾这个特性的演进历程——它最初在 Kubernetes v1.25 以 Alpha 引入，并厘清它走向 GA 过程中伴随的变化。

## 揭开「带认证的 CSI 存储扩容」的面纱

Kubernetes 借助 CSI 的能力与第三方存储系统无缝集成，让你的集群可以顺畅扩容由 CSI 驱动管理的存储卷。resize 的认证 Secret 支持最近从 Beta 晋级 GA，开辟了新的空间：当底层存储操作需要凭证才能在后端集群上执行时（例如访问 SAN/NAS fabric），卷扩容也能进行。这项增强解决了 CSI 驱动的一个关键限制，使得在需要为扩容操作做认证的场景下，节点级别的卷扩容成为可能。

挑战不止于节点级扩容。在存储特别兴趣小组（SIG Storage）中已经出现了一些用例，其中包括 CSI 驱动需要在发起节点级文件系统扩容之前，先校验后端块存储的实际容量。这种校验可以避免文件系统扩容期间后端存储集群返回假的成功结果。此外，对于表示加密块存储的 PersistentVolume（例如使用 LUKS），扩容设备和扩展文件系统都需要口令——这凸显了带认证扩容的必要性。

> 💡 **译注**：为什么「节点扩容」这一段特别缺凭证？因为控制面（external-resizer / CSI ControllerExpandVolume）和节点（kubelet / CSI NodeExpandVolume）是两个不同的信任域：控制器侧本来就能通过 StorageClass 里的 `csi.storage.k8s.io/*-secret-*` 拿到 Secret，而节点侧过去只拿到卷 ID 之类的参数。于是「后端已扩容、节点上文件系统没能扩」会留下一个尴尬的中间态——容量记账已经变大，实际可用空间没变。这个 GA 就是把凭证通道补到节点侧，让两段扩容能在同一个认证上下文里完成。

## Kubernetes v1.29 的新变化

晋级 GA 之后，该特性默认启用。节点级卷扩容 Secret 的支持已经集成到 CSI external-provisioner sidecar 控制器中。要使用它，请确保你的外部 CSI 存储 provisioner sidecar 控制器运行在 v3.3.0 或以上版本。

## 走一遍带认证的 CSI 存储扩容

假设所有必需组件（包括 CSI 驱动）都已在集群中部署并运行，并且你的 CSI 驱动支持扩容，你就可以对一个 CSI 卷发起 `NodeExpand` 操作。CSI `NodeExpand` 操作所需的凭证可以方便地以 Kubernetes Secret 形式提供，并通过 StorageClass 指定该 Secret。下面是一个保存凭证的 Secret 示例 manifest：

```
---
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

下面是一个引用这些凭证的 StorageClass 示例 manifest：

```
---
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: csi-blockstorage-sc
parameters:
  csi.storage.k8s.io/node-expand-secret-name: test-secret
  csi.storage.k8s.io/node-expand-secret-namespace: default
provisioner: blockstorage.cloudprovider.example
reclaimPolicy: Delete
volumeBindingMode: Immediate
allowVolumeExpansion: true
```

PersistentVolumeClaim（PVC）创建成功后，你可以在 PersistentVolume 的 `.spec.csi` 字段中核对配置。执行 `kubectl get persistentvolume <pv_name> -o yaml` 即可确认。

整个扩容过程中，Secret 从 StorageClass 经控制器一路传到节点上的 CSI 驱动：

{{< figure src="/images/posts/kubernetes/557-csi-node-expand-secret-support-ga/01-expand-path.svg"
    caption="带认证的节点扩容路径：PVC 触发后由 external-resizer 做控制面扩容，kubelet 在节点上发起 NodeExpandVolume 时把 StorageClass 指定的 Secret 一并传给 CSI 驱动。" >}}

## 一起参与这场演进！

如果你热衷于贡献，或想深入了解技术细节，这份增强提案包含了该特性的历史与实现细节。想探索 Kubernetes 中基于 StorageClass 的动态供给，请参阅[存储类文档](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#class)以及更全面的 [PersistentVolumes](/docs/concepts/storage/persistent-volumes/) 文档。

欢迎加入 Kubernetes 存储 SIG（特别兴趣小组），一起把这个特性做得更好。你的见解非常宝贵，我们也期待更多贡献者来塑造 Kubernetes 存储的未来！

## 总结

- **解决的问题很具体**：节点侧扩容过去拿不到 Secret，导致加密块存储（LUKS）、需要访问 SAN/NAS 的扩容、以及扩容前的后端容量校验都无法完成；GA 之后这条通道补齐了。
- **配置只有两个参数**：在 StorageClass 的 `parameters` 里写 `csi.storage.k8s.io/node-expand-secret-name` 和 `csi.storage.k8s.io/node-expand-secret-namespace`，Secret 本身放在对应 namespace 即可。
- **版本前提要确认**：external-provisioner sidecar 必须 v3.3.0+，CSI 驱动也必须实现节点扩容；两者缺一，Secret 不会被真正送到驱动手里。
- **默认启用，无需 feature gate**：从 v1.25 的 Alpha 走到 v1.29 的 GA，启用动作从「打开开关」变成「确认版本」，升级风险主要落在 sidecar 版本上。
- **注意职责边界**：这个特性只负责把凭证送到节点侧，Secret 的轮换、权限收敛仍由你按常规 Secret 管理方式处理。
