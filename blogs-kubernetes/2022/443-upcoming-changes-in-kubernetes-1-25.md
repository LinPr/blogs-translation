# Kubernetes 1.25 的移除项与重大变更

> 原文标题：Kubernetes Removals and Major Changes In 1.25
> 原文链接：https://kubernetes.io/blog/2022/08/04/upcoming-changes-in-kubernetes-1-25/
> 发布日期：2022-08-04
> 原文作者：Kat Cosgrove, Frederico Muñoz, Debabrata Panigrahi

---

## 核心要点

- PodSecurityPolicy 在 v1.21 弃用后于 v1.25 正式移除，接替它的 Pod Security Admission 也在同一版本转为 stable。
- CSI Migration 的核心特性在 v1.25 转为 GA，这是彻底移除 in-tree 卷插件之前的关键一步。
- Flocker、Quobyte、StorageOS 三个 in-tree 卷插件在 v1.25 被移除，GlusterFS 与 Portworx 的 in-tree 插件开始弃用。
- in-tree vSphere 卷驱动自 v1.25 起不再支持 7.0u2 之前的 vSphere 版本。
- kubelet 将逐步不再在 `nat` 表中创建 `KUBE-MARK-DROP`、`KUBE-MARK-MASQ`、`KUBE-POSTROUTING` 三条链，由 `IPTablesCleanup` 特性门控分阶段推进。
- 1.26 已预告的移除项有两个：`flowcontrol.apiserver.k8s.io/v1beta1` 的 FlowSchema / PriorityLevelConfiguration API，以及 `autoscaling/v2beta2` 的 HorizontalPodAutoscaler API。

## 导读

一次 Kubernetes 大版本发布里，「加了什么」往往比「删了什么」更吸引眼球，但真正让升级出事的大多是后者。本文按弃用策略的时间线解释了一遍移除规则（GA 至少一年、Beta 三个版本、Alpha 随时可删），再逐项列出 v1.25 的具体变化：PodSecurityPolicy 退场、CSI Migration 转 GA、五个存储插件被弃用或移除、vSphere 最低版本抬高、iptables 链不再被创建。读完你能拿到一份「升级到 1.25 之前必须自查的清单」，也能理解为什么这些移除不是随意决定的。

---

随着 Kubernetes 不断成长和成熟，为了项目本身的健康，一些特性会被弃用、移除，或者被更好的实现所取代。Kubernetes v1.25 包含若干重大变更，以及一项重大移除。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目对特性有一份[记录完备的弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定 API 只有在同一个 API 的更新、稳定版本可用时才可被弃用；每个稳定性级别的 API 都有最短存活期。被弃用的 API 是指已经标记为将在未来某个 Kubernetes 版本中移除的 API；在真正被移除之前（距弃用至少一年），它仍然可以正常工作，但使用时会显示警告。被移除的 API 在当前版本中不再可用，此时你必须迁移到替代方案。

- 正式发布（GA）或稳定的 API 版本可以被标记为弃用，但不能在 Kubernetes 的同一个大版本内被移除。
- Beta 或预发布 API 版本在被弃用后，必须继续支持 3 个发布版本。
- Alpha 或实验性 API 版本可以在任何版本中被移除，且无需提前发出弃用通知。

无论某个 API 的移除是因为特性从 beta 毕业到 stable，还是因为这个 API 本身没有成功，所有移除都遵守这份弃用策略。每当有 API 被移除，文档中都会给出迁移选项。

## 关于 PodSecurityPolicy 的说明

在 Kubernetes v1.25 中，我们将在 [v1.21 弃用 PodSecurityPolicy](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/) 之后正式移除它。PodSecurityPolicy 曾忠实地为我们服务，但它复杂且常常令人困惑的用法迫使我们做出改变，而这些改变不幸地属于破坏性变更。为了解决这个问题，我们用一个替代方案来取代它：Pod Security Admission，它也会在这个版本中转为 stable。如果你目前依赖 PodSecurityPolicy，请按照[迁移到 Pod Security Admission](https://kubernetes.io/docs/tasks/configure-pod-container/migrate-from-psp/) 的说明操作。

## Kubernetes v1.25 的重大变更

除了移除 PodSecurityPolicy，Kubernetes v1.25 还会包含若干重大变更。

### [CSI Migration](https://github.com/kubernetes/enhancements/issues/625)

把 in-tree 卷插件迁移到树外 CSI 驱动的工作仍在继续，核心的 CSI Migration 特性在 v1.25 转为 GA。这是彻底移除 in-tree 卷插件的重要一步。

![in-tree 插件与树外 CSI 驱动的差别：前者与 Kubernetes 共享代码库和发版节奏，后者通过 gRPC 独立交付，这正是 CSI Migration 想换掉的那层耦合。](/images/posts/kubernetes/443-upcoming-changes-in-kubernetes-1-25/01-in-tree-vs-csi.svg)

> 💡 **译注**：为什么「插件在不在主仓库」值得单独拿出来讲？因为 in-tree 卷插件的代码和 kube-controller-manager、kubelet 编译在一起，一个插件的 bug 只能靠发一个 Kubernetes 补丁版本来修，存储厂商也没法让自己的驱动和产品版本对齐。CSI 把这条边界切在 gRPC 接口上：驱动可以独立发版、独立修 bug，Kubernetes 只需要保证接口兼容。CSI Migration 做的就是给还没搬走的 in-tree 插件加一层翻译，让旧 API 的调用被转成 CSI 调用——所以它必须先 GA，in-tree 代码才有可能删干净。

### 存储驱动的弃用与移除

若干卷插件正在被弃用或移除。

[GlusterFS 将在 v1.25 中被弃用](https://github.com/kubernetes/enhancements/issues/3446)。虽然曾为它实现过 CSI 驱动，但该驱动一直没有得到维护。迁移到兼容 CSI 驱动的可能性[被讨论过](https://github.com/kubernetes/kubernetes/issues/100897)，但最终的决定是：从 in-tree 驱动列表开始弃用 GlusterFS 插件。[Portworx in-tree 卷插件](https://github.com/kubernetes/enhancements/issues/2589)也在这个版本中被弃用。而 Flocker、Quobyte 和 StorageOS 三个 in-tree 卷插件则被移除。

[Flocker](https://github.com/kubernetes/kubernetes/pull/111618)、[Quobyte](https://github.com/kubernetes/kubernetes/pull/111619) 和 [StorageOS](https://github.com/kubernetes/kubernetes/pull/111620) 的 in-tree 卷插件将在 v1.25 中被移除。使用这些插件的用户需要改用等价的 CSI 驱动，或者更换其他存储提供商。

### [vSphere 版本支持的变化](https://github.com/kubernetes/kubernetes/pull/111255)

从 Kubernetes v1.25 起，in-tree vSphere 卷驱动将不再支持 7.0u2 之前的任何 vSphere 版本。Kubernetes v1.25 发布后，请查阅 v1.25 的详细发布说明，了解处理这一变化的更多建议。

### [清理 iptables 链的归属](https://github.com/kubernetes/enhancements/issues/3178)

在 Linux 上，Kubernetes（通常）会创建 iptables 链，以确保网络数据包到达目的地。这些链及其名称一直属于内部实现细节，但有些工具已经依赖了这一行为。这次清理只面向 Kubernetes 内部的使用场景。从 v1.25 开始，kubelet 将逐步不再在 `nat` 表中创建以下 iptables 链：

- `KUBE-MARK-DROP`
- `KUBE-MARK-MASQ`
- `KUBE-POSTROUTING`

这一变更将通过 `IPTablesCleanup` 特性门控分阶段推进。虽然这严格来说不算弃用，但部分终端用户已经依赖 `kube-proxy` 的某些内部行为。Kubernetes 项目整体希望明确一点：依赖这些内部细节是不受支持的，未来的实现会改变这里的行为。

## 展望

官方公布的 [Kubernetes 1.26 计划移除的 API 清单](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-26)是：

- Beta 阶段的 FlowSchema 和 PriorityLevelConfiguration API（`flowcontrol.apiserver.k8s.io/v1beta1`）
- Beta 阶段的 HorizontalPodAutoscaler API（`autoscaling/v2beta2`）

### 想了解更多？

弃用会在 Kubernetes 发布说明中公布。你可以在以下版本的发布说明里看到待弃用项的通告：

- [Kubernetes 1.21](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md#deprecation)
- [Kubernetes 1.22](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.22.md#deprecation)
- [Kubernetes 1.23](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.23.md#deprecation)
- [Kubernetes 1.24](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md#deprecation)
- 随 [Kubernetes 1.25](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.25.md#deprecation) 一起到来的弃用项，我们会在该版本的 CHANGELOG 中正式通告。

关于弃用与移除流程的更多信息，请参阅 Kubernetes 官方的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)文档。

---

## 总结

- **升级前先自查存储**：v1.25 对存储侧的改动最密集。仍在用 Flocker、Quobyte、StorageOS 的集群必须换驱动；用 GlusterFS、Portworx 的要开始规划迁移；vSphere 环境要确认版本不低于 7.0u2。
- **PSP 的两条替代路径**：要么迁移到 Pod Security Admission（推荐，1.25 已 stable），要么接受没有 PSP 之后的准入控制缺口——后者在实践中等于放弃命名空间级的强约束。
- **API 移除有固定节奏**：GA 至少一年、Beta 弃用后保三个版本、Alpha 随时可删。按这个规则倒推，1.26 的 `v1beta1` FlowSchema 与 `autoscaling/v2beta2` 现在就该改。
- **内部实现细节不再是契约**：iptables 链名、`kube-proxy` 的内部行为都明确「不承诺」。有工具依赖这些名字的话，`IPTablesCleanup` 门控打开后就会出问题。
- **CSI Migration GA 的意义**：它不是在加功能，而是在为「删掉 in-tree 卷插件」扫清最后一段路；未来版本里 in-tree 存储代码会持续收缩。
