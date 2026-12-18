# Kubernetes v1.31 中的移除与重大变更

> 原文标题：Kubernetes Removals and Major Changes In v1.31
> 原文链接：https://kubernetes.io/blog/2024/07/19/kubernetes-1-31-upcoming-changes/
> 发布日期：2024-07-19
> 原文作者：Abigail McCarthy, Edith Puclla, Matteo Bianchi, Rashan Smith, Yigit Demirbas

---

## 核心要点

- v1.31 完成了 **KEP-2395** 的最后一步：所有云厂商的 in-tree 集成代码被彻底移除，此后必须走外部（out-of-tree）集成方案。
- **CephFS 与 Ceph RBD** 两个 in-tree 卷插件连同 CSI 迁移支持一并移除，`cephfs`、`rbd` 两种卷类型彻底失效，须改用 ceph-csi 驱动并重新部署应用。
- 节点上的 `.status.nodeInfo.kubeProxyVersion` 字段被弃用，`DisableNodeKubeProxyVersion` 特性门控在 v1.31 默认置为 `true`，kubelet 不再写入该字段。
- kube-scheduler 弃用全部非 CSI 卷限制插件，`AzureDiskLimits`、`CinderLimits`、`EBSLimits`、`GCEPDLimits` 移出默认插件列表，统一改用 `NodeVolumeLimits`。
- 2017 年就已弃用的 kubelet 参数 `--keep-terminated-pod-volumes` 在 v1.31 被移除。
- SHA-1 证书的 Go 语言层兜底开关 `GODEBUG=x509sha1=1` 将在 **go1.24**（2025 年上半年）彻底消失，依赖 SHA-1 证书的集群需要提前迁移。

## 导读

这是 Kubernetes v1.31 发布前的「变更预警」文章，属于每个版本发布周期固定出现的系列，目的只有一个：让你在升级前知道哪些东西会消失。文章先复述官方弃用策略的规则（Alpha / Beta / Stable 各自的最短寿命），再逐条列出 v1.31 的移除清单——云厂商 in-tree 集成、两个 Ceph 卷插件、一个 kubelet 参数、一组调度器插件，以及一个被误用多年的节点字段。后半段还提前预告了 v1.32 会移除的 FlowSchema / PriorityLevelConfiguration `v1beta3`，并留下 SHA-1 证书支持即将终结的时间表。读到与自己集群相关的那一条，就该去查迁移路径了。

---

随着 Kubernetes 不断发展成熟，为了项目整体的健康度，一些特性会被弃用、移除，或被更好的实现替代。本文列出 v1.31 发布中发布团队认为你在维护 Kubernetes 环境时必须知晓的计划变更。以下信息基于 v1.31 的当前状态，实际发布日期之前仍可能有变化。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目为特性制定了[有据可查的弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定版 API 只有在存在更新的稳定版本时才能被弃用；每个稳定级别都有最短寿命要求。被弃用的 API 已标记为将在未来版本中移除，在真正移除之前它仍然可用（弃用后至少一年），但使用时会收到告警。已移除的 API 在当前版本中不再提供，你必须迁移到替代方案。

- 正式发布（GA）或稳定版 API 可以被标记为弃用，但不得在同一个 Kubernetes 大版本内被移除。
- Beta 或预发布 API 在弃用之后必须继续支持 3 个版本。
- Alpha 或实验性 API 可以在任意版本中被移除，无需事先的弃用通知。

无论某个 API 被移除是因为特性从 Beta 晋升为 Stable，还是因为这个 API 本身没有成功，所有移除都遵循上述弃用策略。每当有 API 被移除，迁移方案都会在[文档](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)中说明。

下图概括了 API 的生命周期与对应的移除规则：

![Kubernetes API 的生命周期：稳定级别越低，允许被移除的窗口越早；越靠近 Stable，拆除成本越高，也越需要提前一年以上做迁移准备。](/images/posts/kubernetes/587-kubernetes-1-31-upcoming-changes/01-api-lifecycle.svg)

> 💡 **译注**：这套规则解决的是一个很现实的问题——控制面组件、控制器、Operator、CI 脚本遍布整个生态，它们各自以不同节奏升级。如果 API 可以随意消失，任何一次集群升级都会变成「先升级谁」的排雷游戏。把「稳定级别」绑定到「最短寿命」，等于给所有客户端一个可预算的时间窗口：Alpha 随时可能消失所以不能用于生产，Beta 至少给你三个版本，Stable 则承诺不会在同一个大版本内消失。

## 关于 SHA-1 签名支持的说明

在 [go1.18](https://go.dev/doc/go1.18#sha1)（2022 年 3 月发布）中，`crypto/x509` 库开始拒绝使用 SHA-1 哈希函数签名的证书。尽管 SHA-1 已被公认不安全、且公共信任的证书颁发机构自 2015 年起就不再签发 SHA-1 证书，但在 Kubernetes 场景中仍可能存在这样的情况：用户自备的证书由私有 CA 使用 SHA-1 签名，并被用于 Aggregated API Server 或 webhook。

如果你此前依赖 SHA-1 证书，必须在环境中显式设置 `GODEBUG=x509sha1=1` 才能重新启用该支持。

考虑到 Go 对 GODEBUG 的[兼容性策略](https://go.dev/blog/compat)，`x509sha1` 这个 GODEBUG 以及对 SHA-1 证书的支持将在 **go1.24** 中[彻底消失](https://tip.golang.org/doc/go1.23)，该版本计划于 2025 年上半年发布。如果你依赖 SHA-1 证书，请现在就开始迁移。

关于 SHA-1 支持终止的时间线、Kubernetes 计划何时采用 go1.24，以及如何通过指标和审计日志检测 SHA-1 证书的使用，请参阅 [Kubernetes issue #125689](https://github.com/kubernetes/kubernetes/issues/125689)。

## Kubernetes 1.31 中的弃用与移除

### 弃用 Node 的 `status.nodeInfo.kubeProxyVersion` 字段（[KEP 4004](https://github.com/kubernetes/enhancements/issues/4004)）

Node 的 `.status.nodeInfo.kubeProxyVersion` 字段在 Kubernetes v1.31 中被弃用，并将在后续版本中移除。弃用的原因是这个字段的值过去（现在也一样）并不准确：该字段由 kubelet 设置，而 kubelet 并没有关于 kube-proxy 版本、甚至 kube-proxy 是否在运行的可靠信息。

`DisableNodeKubeProxyVersion` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)在 v1.31 中默认置为 `true`，kubelet 将不再尝试为其对应的 Node 设置 `.status.kubeProxyVersion` 字段。

### 移除所有云厂商的 in-tree 集成

正如[此前一篇文章](https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/)所强调的，v1.31 发布将移除最后残留的云厂商 in-tree 集成支持。这并不意味着你无法再与云厂商集成，而是你现在**必须**采用推荐的外部集成方式。有些集成属于 Kubernetes 项目本身，有些则是第三方软件。

这个里程碑标志着所有云厂商集成从 Kubernetes 核心外部化的过程（[KEP-2395](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers/README.md)）已经完成——该过程始于 Kubernetes v1.26。这一变更让 Kubernetes 更接近一个真正厂商中立的平台。

关于云厂商集成的更多细节，请阅读我们的 [v1.29 云厂商集成特性博客](https://kubernetes.io/blog/2023/12/14/cloud-provider-integration-changes/)。关于 in-tree 代码移除的更多背景，建议查看 [v1.29 弃用博客](https://kubernetes.io/blog/2023/11/16/kubernetes-1-29-upcoming-changes/#removal-of-in-tree-integrations-with-cloud-providers-kep-2395-https-kep-k8s-io-2395)。

后一篇博客还包含了对需要迁移到 v1.29 及更高版本的用户有用的信息。

> 💡 **译注**：in-tree 云厂商代码是 Kubernetes 早期「什么都在主仓库里实现」的遗留物：AWS、GCE、Azure、OpenStack、vSphere 的认证、负载均衡、节点生命周期逻辑全都塞在 `k8s.io/kubernetes` 里，跟着 Kubernetes 的发布节奏走。外部化之后，云厂商可以独立发版、独立修 bug，Kubernetes 主仓库也不再需要为各家 SDK 的依赖升级背锅——代价是升级集群时必须同时装好 cloud-controller-manager，漏装就会出现「节点不注册、LoadBalancer 一直 Pending」这类症状。

### 移除 kubelet 的 `--keep-terminated-pod-volumes` 命令行参数

kubelet 的 `--keep-terminated-pod-volumes` 参数早在 2017 年就被弃用，v1.31 发布将其移除。

更多细节见 PR [#122082](https://github.com/kubernetes/kubernetes/pull/122082)。

### 移除 CephFS 卷插件

[CephFS 卷插件](https://kubernetes.io/docs/concepts/storage/volumes/#cephfs)在本版本中被移除，`cephfs` 卷类型不再可用。

建议改用 [CephFS CSI 驱动](https://github.com/ceph/ceph-csi/)作为第三方存储驱动。如果你在把集群升级到 v1.31 之前使用了 CephFS 卷插件，必须重新部署应用以使用新驱动。

CephFS 卷插件在 v1.28 中已被正式标记为弃用。

### 移除 Ceph RBD 卷插件

v1.31 发布将移除 [Ceph RBD 卷插件](https://kubernetes.io/docs/concepts/storage/volumes/#rbd)及其 CSI 迁移支持，`rbd` 卷类型不再可用。

建议在集群中改用 [RBD CSI 驱动](https://github.com/ceph/ceph-csi/)。如果你在把集群升级到 v1.31 之前使用了 Ceph RBD 卷插件，必须重新部署应用以使用新驱动。

Ceph RBD 卷插件在 v1.28 中已被正式标记为弃用。

> 💡 **译注**：CSI 迁移（CSI migration）曾是一块「翻译层」：API 里仍然写 `cephfs` / `rbd` 这类 in-tree 卷类型，但 kubelet 内部把它转成 CSI 调用。v1.31 移除的正是这层翻译——不只是插件本体，连迁移路径也一起没了。因此存量 PV 不会自动重生，必须新建 CSI 类型的 StorageClass 并重新部署工作负载。

### 弃用 kube-scheduler 中的非 CSI 卷限制插件

v1.31 发布将弃用所有非 CSI 的卷限制调度插件，并从[默认插件](https://kubernetes.io/docs/reference/scheduling/config/)中移除若干早已弃用的插件，包括：

- `AzureDiskLimits`
- `CinderLimits`
- `EBSLimits`
- `GCEPDLimits`

建议改用 `NodeVolumeLimits` 插件，因为上述卷类型都已完成 CSI 迁移，`NodeVolumeLimits` 能够承担与被移除插件相同的功能。如果你在[调度器配置](https://kubernetes.io/docs/reference/scheduling/config/)中显式使用了这些插件，请替换为 `NodeVolumeLimits`。`AzureDiskLimits`、`CinderLimits`、`EBSLimits`、`GCEPDLimits` 将在未来版本中被移除。

这些插件自 Kubernetes v1.14 起就已弃用，因此将从默认调度器插件列表中移除。

## 展望未来

[Kubernetes v1.32](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32) 计划中的 API 移除清单包括：

- FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta3` API 版本将被移除。为做好准备，你可以编辑现有 manifest，并把客户端软件改写成使用自 v1.29 起提供的 `flowcontrol.apiserver.k8s.io/v1` 版本。所有已持久化的对象都能通过新 API 访问。`flowcontrol.apiserver.k8s.io/v1beta3` 中值得注意的变化是：PriorityLevelConfiguration 的 `spec.limited.nominalConcurrencyShares` 字段仅在未指定时才默认为 30，显式写 0 不会再被改成 30。

更多信息请参阅 [API 弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32)。

## 想了解更多？

Kubernetes 的发布说明会公布弃用信息。我们将在 [Kubernetes v1.31](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md#deprecation) 的 CHANGELOG 中随版本一同正式宣布这些弃用。

你可以在以下版本的发布说明中查看待弃用项的公告：

- [Kubernetes v1.30](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md#deprecation)
- [Kubernetes v1.29](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.29.md#deprecation)
- [Kubernetes v1.28](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.28.md#deprecation)
- [Kubernetes v1.27](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.27.md#deprecation)

---

## 总结

- **v1.31 是一次「清账」版本**：云厂商 in-tree 集成这条从 v1.26 就开始拆的线在此收尾，2017 年就标弃用的 kubelet 参数也一并删除。清单里几乎每一项都是拖了好几个版本的旧债，而不是新特性带来的意外。
- **存储侧受影响最大**：CephFS 与 Ceph RBD 插件连同 CSI 迁移层一起消失，`cephfs` / `rbd` 卷类型彻底失效。存量集群升级前必须先建好 ceph-csi 驱动的 StorageClass 并重新部署工作负载，否则 Pod 会卡在卷挂载失败。
- **调度器插件的迁移方向单一**：所有非 CSI 卷限制插件都归并到 `NodeVolumeLimits`，因为底层卷类型早已 CSI 化，保留多套实现只会带来行为差异。
- **节点上的 `kubeProxyVersion` 是个「假信息源」**：kubelet 本就不掌握 kube-proxy 的版本与运行状态，弃用它消除了依赖错误数据的监控面板与巡检脚本。若你的告警规则读了该字段，需要改从 kube-proxy 自身的指标获取。
- **SHA-1 是那个容易被忽略的定时炸弹**：它不在 v1.31 的移除清单里，但 go1.24 会让 `GODEBUG=x509sha1=1` 失效。用了私有 CA 签发 SHA-1 证书的 webhook 与 Aggregated API Server，需要提前重签为 SHA-256。
- **升级检查顺序**：先看云厂商集成是否已切到 external cloud-controller-manager，再确认存储驱动，最后扫一遍调度器配置与监控规则。

一句话概括：v1.31 的「重大变更」本质上是一份迁移清单——每一项都在提醒你，Kubernetes 正在把曾经内置在核心里的东西，一件件交给外部实现。
