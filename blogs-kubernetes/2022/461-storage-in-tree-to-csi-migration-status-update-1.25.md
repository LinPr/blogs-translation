# Kubernetes 1.25：In-Tree 到 CSI 卷迁移状态更新

> 原文标题：Kubernetes 1.25: Kubernetes In-Tree to CSI Volume Migration Status Update
> 原文链接：https://kubernetes.io/blog/2022/09/26/storage-in-tree-to-csi-migration-status-update-1.25/
> 发布日期：2022-09-26
> 原文作者：Jiawei Wang (Google)

---

## 核心要点

- 核心 CSI Migration 框架在 Kubernetes v1.25 正式 GA，`CSIMigration` 特性门控被锁定，不再允许关闭。
- 该特性自 v1.14 引入 Alpha、v1.17 进入 Beta，历经多个版本才转正；GA 意味着翻译层、核心库与 API 不再有破坏性变更。
- 具体驱动的迁移进度不一：AWS EBS 与 GCE PD 在 1.25 达到 GA，Azure Disk 与 OpenStack Cinder 在 1.24，Azure File、Ceph RBD、Portworx、vSphere 仍在 Beta 或计划中。
- 一旦启用迁移，`kubernetes.io/gce-pd` 这类旧 API 对象照常工作，但底层全部转由对应的 CSI driver 处理。
- GlusterFS 在 1.25 被弃用（计划 1.26 移除），Flocker、Quobyte、StorageOS 已在 1.25 移除代码，ScaleIO 早在 1.22 移除。

## 导读

这篇文章回答两个问题：CSI Migration 整体到哪一步了，以及每个存储驱动分别到哪一步了。答案是核心框架在 v1.25 GA、驱动各有快慢。文中给了一张覆盖 AWS EBS、Azure Disk/File、Ceph、GCE PD、Cinder、Portworx、vSphere 的时间表，并明确说明 GA 对发行版维护者、驱动开发者、普通用户分别意味着什么——对用户基本是"什么都不用改，只要装上对应 CSI driver"。

---

Kubernetes in-tree 存储插件向 [Container Storage Interface (CSI)](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/) 迁移的基础设施，自 v1.17 起就已经是 [Beta](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/)。CSI migration 在 Kubernetes v1.14 中作为 Alpha 引入。自那以后，SIG Storage 与其他 Kubernetes 特别兴趣小组一直致力于确保该特性的稳定性与兼容性，为 CSI Migration 转 GA 做准备。

SIG Storage 很高兴地宣布，核心 CSI Migration 特性在 Kubernetes v1.25 版本中**正式可用**（generally available）！

SIG Storage 曾在 v1.23 写过一篇 [CSI Migration 状态更新](https://kubernetes.io/blog/2021/12/10/storage-in-tree-to-csi-migration-status-update/)，讨论了各存储驱动的 CSI 迁移状态。时间过去了一段，本文旨在给出 Kubernetes v1.25 中各存储驱动 CSI 迁移状态的最新更新。

## 快速回顾：什么是 CSI Migration，为什么要迁移？

Container Storage Interface（CSI）的设计目标是帮助 Kubernetes 替换其现有的 in-tree 存储驱动机制——尤其是厂商专有插件。Kubernetes 对 [Container Storage Interface](https://github.com/container-storage-interface/spec/blob/master/spec.md#README) 的支持自 Kubernetes v1.13 起就已经[正式可用](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)。引入对 CSI driver 的支持，是为了让 Kubernetes 与存储后端技术之间新增与维护集成变得更容易。使用 CSI driver 能带来更好的可维护性（驱动作者可以自定发布周期与支持生命周期），并减少出现漏洞的机会（in-tree 代码变少，出错的风险随之降低，集群运维者也可以只选择其集群需要的存储驱动）。

随着越来越多的 CSI Driver 被创建并达到生产可用，SIG Storage 希望所有 Kubernetes 用户都能从 CSI 模式中受益。然而，受 Kubernetes 架构约定所限，我们不能破坏与既有存储 API 类型的兼容性。我们想出的解决方案就是 CSI migration：一个把 in-tree API 翻译成等价 CSI API、并把操作委派给替代 CSI driver 的特性。

CSI migration 这项工作使得用存储后端对应的 [CSI driver](https://kubernetes-csi.github.io/docs/introduction.html) 替换 `kubernetes.io/gce-pd` 或 `kubernetes.io/aws-ebs` 这类既有 in-tree 存储插件成为可能。如果 CSI Migration 工作正常，Kubernetes 终端用户不应察觉到差别。既有的 `StorageClass`、`PersistentVolume` 与 `PersistentVolumeClaim` 对象应当继续正常工作。当 Kubernetes 集群管理员更新集群以启用 CSI migration 时，那些使用由 in-tree 存储插件支撑的 PVC 的既有工作负载，会一如既往地继续运行。不过在幕后，Kubernetes 会把所有存储管理操作（此前指向 in-tree 驱动）的控制权交给 CSI driver。

举个例子，假设你是 `kubernetes.io/gce-pd` 的用户；启用 CSI migration 后，你仍然可以用 `kubernetes.io/gce-pd` 来供给新卷、挂载既有的 GCE-PD 卷、或删除既有卷。所有既有 API 与接口都会正常工作。只是底层函数调用全部改走 [GCE PD CSI driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver)，而不再走 in-tree 的 Kubernetes 函数。

这为终端用户带来了平滑过渡。此外，作为存储插件开发者，我们可以减轻维护 in-tree 存储插件的负担，并最终把它们从 Kubernetes 核心二进制中移除。

下图示意迁移后调用路径的变化：

![PVC/PV 层面的旧 API 保持不变，CSI Migration 翻译层把操作转成 CSI 调用，交给对应驱动去访问存储后端。](/images/posts/kubernetes/461-storage-in-tree-to-csi-migration-status-update-1.25/01-csi-migration.svg)

## 时间线与状态如何？

各驱动当前与目标版本如下表所示：

| 驱动 | Alpha | Beta（in-tree 弃用） | Beta（默认开启） | GA | 目标「in-tree 插件」移除版本 |
| --- | --- | --- | --- | --- | --- |
| AWS EBS | 1.14 | 1.17 | 1.23 | 1.25 | 1.27（目标） |
| Azure Disk | 1.15 | 1.19 | 1.23 | 1.24 | 1.26（目标） |
| Azure File | 1.15 | 1.21 | 1.24 | 1.26（目标） | 1.28（目标） |
| Ceph FS | 1.26（目标） |  |  |  |  |
| Ceph RBD | 1.23 | 1.26（目标） | 1.27（目标） | 1.28（目标） | 1.30（目标） |
| GCE PD | 1.14 | 1.17 | 1.23 | 1.25 | 1.27（目标） |
| OpenStack Cinder | 1.14 | 1.18 | 1.21 | 1.24 | 1.26（目标） |
| Portworx | 1.23 | 1.25 | 1.26（目标） | 1.27（目标） | 1.29（目标） |
| vSphere | 1.18 | 1.19 | 1.25 | 1.26（目标） | 1.28（目标） |

以下存储驱动将不提供 CSI migration 支持。`scaleio`、`flocker`、`quobyte` 与 `storageos` 驱动已被移除；其余驱动已弃用，将在接下来的版本中从 Kubernetes 核心中移除。

| 驱动 | 弃用版本 | 代码移除版本 |
| --- | --- | --- |
| Flocker | 1.22 | 1.25 |
| GlusterFS | 1.25 | 1.26（目标） |
| Quobyte | 1.22 | 1.25 |
| ScaleIO | 1.16 | 1.22 |
| StorageOS | 1.22 | 1.25 |

## 核心 CSI Migration 特性 GA 意味着什么？

核心 CSI Migration 转 GA 意味着：CSI migration 的总体框架、核心库与 API 在 Kubernetes v1.25 中已稳定，并且也会成为未来 Kubernetes 版本的一部分。

- 如果你是 Kubernetes 发行版维护者，这意味着你此前如果关闭了 `CSIMigration` 特性门控，现在不再允许这样做，因为该特性门控已被锁定。
- 如果你是 Kubernetes 存储驱动开发者，这意味着你可以预期 CSI migration 库不会有向后不兼容的变更。
- 如果你是 Kubernetes 维护者，日常开发流程不会有变化。
- 如果你是 Kubernetes 用户，日常使用流程不会有变化。如果遇到任何存储相关问题，请联系运维你集群的人（如果那个人就是你，请联系你的 Kubernetes 发行版提供方，或从[社区](https://kubernetes.io/community/#discuss)获取帮助）。

## 存储驱动 CSI Migration GA 意味着什么？

存储驱动 CSI Migration 转 GA 意味着该特定存储驱动支持 CSI Migration。可以预期它在 in-tree 插件与 CSI driver 之间具备功能对等性。

- 如果你是 Kubernetes 发行版维护者，请确保在发行版上安装了对应的 CSI driver，并确保没有关闭特定的 `CSIMigration{provider}` 标志，因为它们已被锁定。
- 如果你是 Kubernetes 存储驱动维护者，请确保该 CSI driver 在支持 CSI migration 时能保证功能对等。
- 如果你是 Kubernetes 维护者/开发者，日常开发流程不会有变化。
- 如果你是 Kubernetes 用户，CSI Migration 特性对你应当完全透明，唯一的要求是安装对应的 CSI driver。

> 💡 **译注**：为什么"锁定门控"这件事值得单独强调？特性门控被锁定（locked）意味着它不再接受配置——你既不能关闭它，Kubernetes 也不再把它当成可选项。对发行版维护者来说这是硬约束：过去"为了保守先关掉迁移"的降级手段失效了，一旦升级到 1.25，就得保证对应 CSI driver 已经在节点上就位，否则卷操作会直接失败。这也是为什么"移除 in-tree 插件"必须排在 GA 之后单独几个版本，给生态留出装上驱动的窗口。

## 接下来是什么？

我们预期云厂商 in-tree 存储插件代码的移除会从 Kubernetes v1.26 和 v1.27 开始发生。越来越多支持 CSI migration 的驱动会在接下来的版本中转 GA。

## 如何参与？

Kubernetes Slack 的 [#csi-migration](https://kubernetes.slack.com/messages/csi-migration) 频道，以及任何标准的 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 与迁移工作组团队的好方式。

与所有 Kubernetes 项目一样，这个项目是来自不同背景的众多贡献者共同努力的结果。我们非常感谢在过去几个季度中站出来推动项目前进的贡献者：

- Xing Yang (xing-yang)
- Hemant Kumar (gnufied)

特别感谢以下各位对 CSI migration 特性给出的深刻评审意见、周全考虑与宝贵贡献：

- Andy Zhang (andyzhangz)
- Divyen Patel (divyenpatel)
- Deep Debroy (ddebroy)
- Humble Devassy Chirammal (humblec)
- Ismail Alidzhikov (ialidzhikov)
- Jordan Liggitt (liggitt)
- Matthew Cary (mattcary)
- Matthew Wong (wongma7)
- Neha Arora (nearora-msft)
- Oksana Naumov (trierra)
- Saad Ali (saad-ali)
- Michelle Au (msau42)

有兴趣参与 CSI 或 Kubernetes 存储系统任一部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group (SIG)](https://github.com/kubernetes/community/tree/master/sig-storage)。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- **一句话结论**：核心 CSI Migration 框架在 v1.25 GA，翻译层稳定；各驱动的 GA 时间另行计算，不要混为一谈。
- **对用户**：只要装上对应 CSI driver，PVC/PV 与 StorageClass 的用法完全不变，旧 API 组照常可用。
- **对发行版维护者**：`CSIMigration` 与 `CSIMigration{provider}` 门控已锁定，升级前必须确认驱动到位，过去的"关掉特性保平安"手段不再可用。
- **对驱动开发者**：迁移库承诺无破坏性变更，但需要保证与 in-tree 插件的功能对等。
- **时间表要按驱动看**：AWS EBS / GCE PD 在 1.25 GA；Azure Disk / Cinder 在 1.24；Azure File / vSphere / Ceph RBD / Portworx 还在路上；Ceph FS 到 1.26 才开始 Alpha。
- **被淘汰的驱动**：Flocker、Quobyte、StorageOS 已在 1.25 移除，GlusterFS 在 1.25 弃用并计划 1.26 移除，这些没有 CSI migration 路径。
