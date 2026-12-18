# Kubernetes 1.23：in-tree 到 CSI 卷迁移状态更新

> 原文标题：Kubernetes 1.23: Kubernetes In-Tree to CSI Volume Migration Status Update
> 原文链接：https://kubernetes.io/blog/2021/12/10/storage-in-tree-to-csi-migration-status-update/
> 发布日期：2021-12-10
> 原文作者：Jiawei Wang (Google)

---

## 核心要点

- CSI 迁移自 v1.17 起处于 Beta，v1.14 引入 Alpha；v1.23 时 AWS EBS、GCE PD、Azure Disk 已按默认开启迁移（on-by-default），GA 目标定在 v1.24、in-tree 插件移除目标为 v1.26。
- v1.21 弃用并停止识别 `CSIMigration{provider}Complete`，取而代之的是可独立开关的 `InTreePlugin{vendor}Unregister`——后者不依赖 CSI 迁移是否启用。
- 迁移对最终用户透明：现有 `StorageClass`、`PersistentVolume`、`PersistentVolumeClaim` 对象照常工作，只是底层调用改由对应的 CSI driver 承接。
- v1.21 起新增可观测性支持，`kube-controller-manager`、`kubelet`、CSI sidecar 三处的存储指标都带上了 `migrated` 标签，能直接区分某次操作走的是 in-tree 还是 CSI。
- Ceph RBD 与 Portworx 在 v1.23 进入 Alpha；ScaleIO 已于 v1.22 移除代码，Flocker、Quobyte、StorageOS 计划在 v1.25 移除且不做 CSI 迁移。
- 新集群或首次做有状态应用应直接用 CSI driver 原生方式，因为新特性（如卷快照）只会加在 CSI 接口上；存量 in-tree PV 想用快照，需要手工重导入为 CSI PV。

## 导读

in-tree 存储插件是 Kubernetes 二进制里内嵌的厂商驱动，每个新驱动、每次修 bug 都要跟着 Kubernetes 发版走。CSI 把驱动挪出核心代码，代价是必须解决一个兼容性问题：用户已有的 PV、PVC、StorageClass 不能因为换了实现就作废。CSI 迁移就是这道桥——保留 in-tree API，把实际调用转给 CSI driver。这篇文章交代了 v1.17 到 v1.23 之间的具体变化（新的特性门控、指标标签、bug 修复），给出了逐驱动的 Alpha/Beta/GA/移除时间表，也明确了「直接上 CSI」和「依赖迁移兜底」两条路的分叉点在哪里。

---

Kubernetes in-tree 存储插件向[容器存储接口（CSI）](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)迁移的基础设施，自 v1.17 起就[处于 beta](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/)。CSI 迁移在 Kubernetes v1.14 中作为 alpha 引入。

此后，SIG Storage 以及 Kubernetes 的其他特别兴趣小组一直在努力确保特性的稳定性与兼容性，为 GA 做准备。本文旨在给出该特性的状态更新，以及 Kubernetes 1.17 到 1.23 之间的变化。此外，我也会介绍各存储插件的 CSI 迁移走向 GA 的未来路线图。

## 快速回顾：什么是 CSI 迁移，为什么要迁移？

容器存储接口（CSI）的设计初衷，是帮助 Kubernetes 替换其现有的 in-tree 存储驱动机制——尤其是厂商特定的插件。Kubernetes 对[容器存储接口](https://github.com/container-storage-interface/spec/blob/master/spec.md#README)的支持自 v1.13 起就已[正式可用](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)。引入对 CSI driver 的支持，是为了让 Kubernetes 与存储后端技术之间的新集成更容易添加和维护。使用 CSI driver 带来了更好的可维护性（驱动作者可以定义自己的发布周期与支持生命周期），也减少了漏洞出现的可能（in-tree 代码越少，出错的风险越低，集群运维者也可以只选择其集群所需的存储驱动）。

随着越来越多 CSI Driver 被创建并达到生产可用，SIG Storage 希望所有 Kubernetes 用户都能从 CSI 模型中受益。然而，我们不能破坏与现有存储 API 类型的兼容性。我们想出的解决方案就是 CSI 迁移：它把 in-tree API 翻译成等价的 CSI API，并把操作委托给一个替代的 CSI driver。

下图是迁移在调用链上的位置：

![CSI 迁移做的是「翻译」：kubelet 与 controller-manager 仍收到 in-tree 的 API 请求，但经过 translation 层后转成 CSI 调用，由外部 CSI driver 落到真实存储后端。](/images/posts/kubernetes/413-storage-in-tree-to-csi-migration-status-update/01-migration-path.svg)

CSI 迁移工作使得用存储后端对应的 [CSI driver](https://kubernetes-csi.github.io/docs/introduction.html) 替换 `kubernetes.io/gce-pd` 或 `kubernetes.io/aws-ebs` 等现有 in-tree 存储插件成为可能。如果 CSI 迁移工作正常，Kubernetes 最终用户不会感到任何差别。已有的 `StorageClass`、`PersistentVolume` 和 `PersistentVolumeClaim` 对象应继续工作。当 Kubernetes 集群管理员升级集群以启用 CSI 迁移时，那些使用了由 in-tree 存储插件支撑的 PVC 的现有工作负载，会和以往一样继续运行。但在幕后，Kubernetes 把所有存储管理操作（此前指向 in-tree driver）的控制权交给了 CSI driver。

举例来说，假设你是 `kubernetes.io/gce-pd` 的用户，迁移之后你依然可以用 `kubernetes.io/gce-pd` 来供给新卷、挂载已有的 GCE-PD 卷或删除已有卷。所有现有的 API/接口都仍然正常工作。但底层的函数调用会全部经过 [GCE PD CSI driver](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver)，而不再走 in-tree 的 Kubernetes 函数。

这为最终用户带来了平滑的过渡。此外，作为存储插件开发者，我们可以减轻维护 in-tree 存储插件的负担，并最终把它们从 Kubernetes 核心二进制中移除。

> 💡 **译注**：为什么非要「翻译」而不是「一次性改掉 API」？因为 PV/PVC/StorageClass 是持久化在 etcd 里的对象，集群里可能存着几万个引用 `kubernetes.io/gce-pd` 的 PV。改 API 意味着所有存量对象失效，这在语义上等同于破坏兼容性承诺。CSI 迁移的做法是保留 in-tree 的 `pluginName` 作为「用户可见的标识」，在内部把它的 `CreateVolume`/`ControllerPublish`/`NodeStage` 等调用路由到同名 CSI driver 上——用户看到的还是旧名字，跑的是新实现。这也是为什么「in-tree 插件移除」必须晚于 GA：只有等所有集群都开着迁移跑过一段时间，才敢删代码。

## 有哪些变化，有什么新东西？

在 Kubernetes v1.17 及更早版本的工作基础上，之后的各个发行版做了一系列改动：

### 新的特性门控

Kubernetes v1.21 弃用了 `CSIMigration{provider}Complete` 特性标志，并停止识别它们。取而代之的是名为 `InTreePlugin{vendor}Unregister` 的新特性标志，它取代旧标志并保留了 `CSIMigration{provider}Complete` 提供的全部功能。

`CSIMigration{provider}Complete` 此前是作为补充特性门控引入的，前提是 CSI 迁移已在所有节点上启用。该标志会注销掉你在标志名 `{provider}` 部分指定的那个 in-tree 存储插件。

当你启用该特性门控时，集群会直接选用相关的 CSI driver，而不是走 in-tree 驱动代码。这一过程不会检查节点上是否启用了 CSI 迁移，也不会检查你是否真的部署了那个 CSI driver。

这个特性门控是个很好的帮手，但 SIG Storage（以及我相信很多集群运维者）还想要一个即使在未启用 CSI 迁移时也能禁用某个 in-tree 存储插件的门控。比如，你可能想在 GCE 集群上禁用 EBS 存储插件，因为 EBS 卷专属于另一家厂商的云（AWS）。

为达成这一点，Kubernetes v1.21 引入了新的特性标志集：`InTreePlugin{vendor}Unregister`。

`InTreePlugin{vendor}Unregister` 是一个独立的特性门控，可以独立于 CSI 迁移开启或关闭。启用时，组件不会把特定的 in-tree 存储插件注册到支持列表中。如果集群运维者只开启这个标志，最终用户在使用该插件时会从 PVC 得到「找不到插件」的错误。如果集群运维者不想再支持遗留的 in-tree API、只想向前支持 CSI，那么无论是否启用 CSI 迁移，都可能想开启它。

### 可观测性

Kubernetes v1.21 引入了用于跟踪 CSI 迁移的[指标](https://github.com/kubernetes/kubernetes/issues/98279)。你可以用这些指标观察集群如何使用存储服务，以及对存储的访问走的是遗留 in-tree driver 还是其基于 CSI 的替代实现。

| 组件 | 指标 | 说明 |
| --- | --- | --- |
| Kube-Controller-Manager | storage\_operation\_duration\_seconds | 该指标新增了 `migrated` 标签，用于表明本次存储操作是否为 CSI 迁移操作（字符串值 `true` 表示已启用，`false` 表示未启用）。 |
| Kubelet | csi\_operations\_seconds | 新指标暴露了 `driver_name`、`method_name`、`grpc_status_code` 和 `migrated` 等标签。这些标签的含义与 `csi_sidecar_operations_seconds` 一致。 |
| CSI Sidecars(provisioner, attacher, resizer) | csi\_sidecar\_operations\_seconds | 该指标新增了 `migrated` 标签，用于表明本次存储操作是否为 CSI 迁移操作（字符串值 `true` 表示已启用，`false` 表示未启用）。 |

### Bug 修复与特性改进

在 beta 测试者的帮助下，我们修复了大量 bug，例如悬空挂载（dangling attachment）、垃圾回收、错误的拓扑标签。

### 云厂商与集群生命周期协作

SIG Storage 一直在与 SIG Cloud Provider 和 SIG Cluster Lifecycle 就 CSI 迁移的推进密切合作。

如果你使用的是托管 Kubernetes 服务，请与你的服务商确认是否需要做什么。多数情况下，服务商会负责迁移，不需要额外操作。

如果你使用的是 Kubernetes 发行版，请查阅其官方文档以了解对该特性的支持情况。为了让 CSI 迁移特性晋级 GA，SIG Storage 与 SIG Cluster Lifecycle 正在协作，力图让迁移机制在 Kubernetes 自身可用后尽快出现在工具（如 kubeadm）中。

## 时间表与状态如何？

各个 driver 的当前版本与目标版本如下表所示：

| Driver | Alpha | Beta (in-tree deprecated) | Beta (on-by-default) | GA | Target "in-tree plugin" removal |
| --- | --- | --- | --- | --- | --- |
| AWS EBS | 1.14 | 1.17 | 1.23 | 1.24 (Target) | 1.26 (Target) |
| GCE PD | 1.14 | 1.17 | 1.23 | 1.24 (Target) | 1.26 (Target) |
| OpenStack Cinder | 1.14 | 1.18 | 1.21 | 1.24 (Target) | 1.26 (Target) |
| Azure Disk | 1.15 | 1.19 | 1.23 | 1.24 (Target) | 1.26 (Target) |
| Azure File | 1.15 | 1.21 | 1.24 (Target) | 1.25 (Target) | 1.27 (Target) |
| vSphere | 1.18 | 1.19 | 1.24 (Target) | 1.25 (Target) | 1.27 (Target) |
| Ceph RBD | 1.23 |  |  |  |  |
| Portworx | 1.23 |  |  |  |  |

以下存储驱动将不会支持 CSI 迁移。ScaleIO driver 已被移除；其余的被弃用，并将从 Kubernetes 核心中移除。

| Driver | Deprecated | Code Removal |
| --- | --- | --- |
| ScaleIO | 1.16 | 1.22 |
| Flocker | 1.22 | 1.25 (Target) |
| Quobyte | 1.22 | 1.25 (Target) |
| StorageOS | 1.22 | 1.25 (Target) |

## 接下来是什么？

随着越来越多 CSI driver 晋级 GA，我们希望很快能把 CSI 迁移这个整体特性标记为 GA。我们预期云厂商的 in-tree 存储插件代码移除会在 Kubernetes v1.26 和 v1.27 完成。

## 作为用户我应该做什么？

请注意，Kubernetes 存储系统的所有新特性（例如卷快照）都只会加到 CSI 接口上。因此，如果你正在新建集群、首次创建有状态应用，或者需要这些新特性，我们推荐直接原生使用 CSI driver（而不是 in-tree 卷插件 API）。请遵循[更新后的 CSI driver 用户指南](https://kubernetes-csi.github.io/docs/drivers.html)并使用新的 CSI API。

不过，如果你选择把集群往前滚动升级，或继续使用遗留卷 API 的规范，CSI 迁移会确保我们继续用新的 CSI driver 支持这些部署。但如果你想利用快照之类的新特性，就需要手工迁移，把已有的 in-tree PV 重新导入为 CSI PV。

## 如何参与？

Kubernetes Slack 频道 [#csi-migration](https://kubernetes.slack.com/messages/csi-migration) 以及任何标准的 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)都是联系 SIG Storage 和迁移工作组团队的好途径。

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的结果。我们向过去几个季度挺身而出推动项目前进的贡献者致以深深的谢意：

- Michelle Au (msau42)
- Jan Šafránek (jsafrane)
- Hemant Kumar (gnufied)

特别感谢以下人员对 CSI 迁移特性提出的深刻评审意见、周全考量与宝贵贡献：

- Andy Zhang (andyzhangz)
- Divyen Patel (divyenpatel)
- Deep Debroy (ddebroy)
- Humble Devassy Chirammal (humblec)
- Jing Xu (jingxu97)
- Jordan Liggitt (liggitt)
- Matthew Cary (mattcary)
- Matthew Wong (wongma7)
- Neha Arora (nearora-msft)
- Oksana Naumov (trierra)
- Saad Ali (saad-ali)
- Tim Bannister (sftim)
- Xing Yang (xing-yang)

有兴趣参与 CSI 或 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group (SIG)](https://github.com/kubernetes/community/tree/master/sig-storage)。我们正在快速成长，始终欢迎新贡献者。

---

## 总结

- **迁移是兼容层，不是新 API**：in-tree 的 `pluginName` 保留给用户，背后换成 CSI driver 执行；所以升级后 `StorageClass`、PV、PVC 都不需要改。
- **两个门控别混淆**：`CSIMigration{provider}` 决定「是否把调用转给 CSI」，`InTreePlugin{vendor}Unregister` 决定「是否还注册这个 in-tree 插件」。后者可以单独开启，用于彻底关闭某个厂商的遗留路径。
- **用 `migrated` 标签验证**：三处指标的 `migrated` 标签是判断某次操作实际走了哪条路的直接证据，比读日志可靠。
- **版本节点要记牢**：v1.23 是 EBS/PD/Azure Disk 默认开启迁移的版本，v1.24 才计划 GA，v1.26/1.27 才移除 in-tree 代码——中间任何一个版本卡住，行为都可能不同。
- **新项目直接上 CSI**：卷快照等新能力只在 CSI 接口上有，靠迁移兜底的存量 in-tree PV 想用这些能力必须手工重导入。
- **不做迁移的驱动会被删掉**：Flocker、Quobyte、StorageOS 都在 v1.25 移除名单里，仍在用的集群需要先自行迁移到 CSI。
