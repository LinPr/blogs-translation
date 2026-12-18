# Kubernetes 1.27：PersistentVolume 单 Pod 访问模式进入 Beta

> 原文标题：Kubernetes 1.27: Single Pod Access Mode for PersistentVolumes Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2023/04/20/read-write-once-pod-access-mode-beta/
> 发布日期：2023-04-20
> 原文作者：Chris Henzie (Google)

---

## 核心要点

- `ReadWriteOncePod` 在 Kubernetes v1.27 进入 Beta，v1.27 及之后版本**默认启用**，无需手动开 feature gate。
- 它把卷的独占粒度从「单个节点」收紧到「单个 Pod」：全集群只允许一个 Pod 挂载，同节点上的第二个 Pod 也会被拒绝。
- Beta 版本新增**调度器抢占支持**：使用 `ReadWriteOncePod` PVC 的 Pod 现在可被更高优先级的 Pod 抢占，只要后者需要同一个 PVC。
- 该模式**仅支持 CSI 卷**，使用前必须把 `csi-provisioner` 升到 v3.0.0+、`csi-attacher` 升到 v3.3.0+、`csi-resizer` 升到 v1.3.0+。
- 启用方式只是把 PVC 的 `accessModes` 写成 `ReadWriteOncePod`；存储插件支持动态供给时，新建的 PV 会自动带上该模式。

## 导读

`ReadWriteOnce`（RWO）这个命名一直有点误导：它保证的是「一个节点」，不是「一个 Pod」。于是在同一节点上跑两个副本，两个进程会同时写同一块盘，损坏数据却无人报警。`ReadWriteOncePod`（RWOP）就是为了补这个洞——从 v1.22 的 Alpha 到 v1.27 的 Beta，它把语义真正收紧到单 Pod。这一版最重要的变化是补上了调度器抢占，否则 RWOP 的 Pod 一旦卡在 Pending，就几乎只能靠人工介入。读完你会知道它解决什么、依赖什么、以及升级 CSI sidecar 这个容易踩的坑。

---

随着 Kubernetes v1.27 发布，`ReadWriteOncePod` 特性进入 Beta。本文会仔细看看这个特性、它做了什么，以及在 Beta 版本里发生了哪些演进。

## 什么是 ReadWriteOncePod？

`ReadWriteOncePod` 是 Kubernetes v1.22 为 [PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistent-volumes)（PV）和 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims)（PVC）引入的一种新访问模式。该模式让你把卷的访问权限限制到集群中的单个 Pod，确保同一时间只有一个 Pod 能写入该卷。对于需要单写者访问存储的有状态负载，这一点尤其有用。

关于访问模式的更多背景，以及 `ReadWriteOncePod` 的工作方式，可以阅读 2021 年那篇 *Introducing Single Pod Access Mode for PersistentVolumes* 中的 [What are access modes and why are they important?](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha/#what-are-access-modes-and-why-are-they-important)。

下图对比了这两种模式的约束粒度：

![RWO 只保证「一台机器」独占，同节点上的多个 Pod 仍可同时挂载；RWOP 才保证「一个 Pod」独占，第二个 Pod 无论落在哪个节点都会被拒绝。](/images/posts/kubernetes/503-read-write-once-pod-access-mode-beta/01-compare.svg)

> 💡 **译注**：为什么「一个节点」和「一个 Pod」的差别如此关键？因为 Kubernetes 默认会把同一 Deployment 的多个副本打散到不同节点，但**并不保证**一定打散。一旦两个副本被调度到同一节点，RWO 就形同虚设——它只挡住了别的节点。而多数文件系统和块设备（ext4、XFS、raw block）在并发写入下并不做跨进程互斥，于是数据损坏是静默发生的：没有报错、没有事件，只有某天发现文件系统要 fsck。RWOP 的价值不在于性能，而在于把这类「只能靠运维纪律避免」的错误变成 API 层面的硬约束。

## ReadWriteOncePod Beta 中的变化

`ReadWriteOncePod` 的 Beta 版本新增了针对使用 `ReadWriteOncePod` PVC 的 Pod 的[调度器抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)支持。

调度器抢占允许更高优先级的 Pod 抢占更低优先级的 Pod，从而让前者能在同一节点上启动运行。在这个版本中，如果更高优先级的 Pod 需要同一个 PVC，使用 `ReadWriteOncePod` PVC 的 Pod 也可以被抢占。

> 💡 **译注**：为什么必须专门为抢占加支持？因为 RWOP 的互斥是在**挂载阶段**由 kubelet / CSI 层施加的，而调度器原先只看资源与亲和性。这会导致一种死锁形态：低优先级的 Pod 占着 PVC 跑得好好的，高优先级的 Pod 因为「卷已被占用」永远调度不上来，而调度器又认为没有必要抢占——它不知道这个约束的存在。补上之后，调度器把这个 PVC 当作一种可抢占的资源，抢占决策才会真正发生。

## 如何开始使用 ReadWriteOncePod？

`ReadWriteOncePod` 现在处于 Beta，因此会在 v1.27 及之后版本的集群中默认启用。

需要注意，`ReadWriteOncePod` [仅支持 CSI 卷](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes)。使用该特性前，你需要把以下 [CSI sidecar](https://kubernetes-csi.github.io/docs/sidecar-containers.html) 升级到这些版本或更高：

- [csi-provisioner:v3.0.0+](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v3.0.0)
- [csi-attacher:v3.3.0+](https://github.com/kubernetes-csi/external-attacher/releases/tag/v3.3.0)
- [csi-resizer:v1.3.0+](https://github.com/kubernetes-csi/external-resizer/releases/tag/v1.3.0)

要开始使用 `ReadWriteOncePod`，创建一个访问模式为 `ReadWriteOncePod` 的 PVC：

```yaml
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: single-writer-only
spec:
  accessModes:
  - ReadWriteOncePod # Allow only a single pod to access single-writer-only.
  resources:
    requests:
      storage: 1Gi
```

如果你的存储插件支持[动态供给](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)，新建的 PersistentVolume 会自动应用 `ReadWriteOncePod` 访问模式。

关于把已有卷迁移到 `ReadWriteOncePod` 的细节，请阅读 [Migrating existing PersistentVolumes](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha/#migrating-existing-persistentvolumes)。

> 💡 **译注**：为什么 sidecar 版本是硬门槛？访问模式不是一个孤立的字符串，它要落进 CSI 的 `VolumeCapability` 结构里，还要参与 `VolumeAttachment` 的决策。旧版 sidecar 不认识 `ReadWriteOncePod` 这个取值，就可能无法正确完成供给与挂载判断——最坏的情况不是报错，而是你以为有单 Pod 保护、实际并没有。所以升级顺序应该是先升 sidecar，再改 PVC。

## 如何了解更多？

关于 `ReadWriteOncePod` 访问模式以及 CSI 规范变更的动机，请参阅 [Alpha 阶段的博客文章](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha)和 [KEP-2485](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/2485-read-write-once-pod-pv-access-mode/README.md)。

## 如何参与？

[Kubernetes #csi Slack 频道](https://kubernetes.slack.com/messages/csi)以及任意标准的 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 和 CSI 团队的好地方。

特别感谢以下各位，他们细致的评审与反馈塑造了这个特性：

- Abdullah Gharaibeh (ahg-g)
- Aldo Culquicondor (alculquicondor)
- Antonio Ojea (aojea)
- David Eads (deads2k)
- Jan Šafránek (jsafrane)
- Joe Betz (jpbetz)
- Kante Yin (kerthcet)
- Michelle Au (msau42)
- Tim Bannister (sftim)
- Xing Yang (xing-yang)

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- **语义差异是核心**：RWO 约束到节点，RWOP 约束到 Pod。只有当「同一节点上不会出现第二个写者」这点无法靠调度保证时，RWOP 才有不可替代的价值。
- **Beta 补上的是抢占，不是隔离**：互斥逻辑在 Alpha 阶段就有了；Beta 解决的是「高优先级 Pod 因卷被占用而永远调度不上」这类运维死锁。
- **默认开启意味着风险前移**：v1.27+ 无需开 feature gate，但 CSI sidecar 版本仍需自己确认，否则可能静默降级为 RWO 语义。
- **只对 CSI 卷生效**：in-tree 存储插件不支持该模式，迁移前先确认存储类背后的驱动。
- **它不解决多写者一致性问题**：如果你的负载本来就允许多写者（例如共享文件系统上的并行读），RWOP 只会让它更早失败，而不是更安全。
