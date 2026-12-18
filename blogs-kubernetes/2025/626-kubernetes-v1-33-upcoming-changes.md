# Kubernetes v1.33 前瞻：弃用、移除与重点增强

> 原文标题：Kubernetes v1.33 sneak peek
> 原文链接：https://kubernetes.io/blog/2025/03/26/kubernetes-v1-33-upcoming-changes/
> 发布日期：2025-03-26
> 原文作者：Agustina Barbetta、Aakanksha Bhende、Udi Hofesh、Ryota Sawada、Sneha Yadav

---

## 核心要点

- v1.33 计划于 2025 年 4 月 23 日（周三）发布；本文所列内容基于撰写时的状态，正式发布前仍可能变化。
- 稳定的 `Endpoints` API 被弃用（KEP-4974），但不影响 GA API 在一个大版本内不被移除的承诺；直接调用 Endpoints 的工作负载与脚本应迁移到 EndpointSlices。
- 两项移除：`status.nodeInfo.kubeProxyVersion` 字段（KEP-4004）与 Windows Pod 的 host network 支持（KEP-3503）。
- 最受关注的增强是 KEP-127：Linux Pod 的 user namespace 支持在 v1.33 默认启用，该 KEP 自 2016 年末提出，v1.25 Alpha、v1.30 Beta（默认关闭）。
- 其他值得留意的推进：KEP-1287 Pod 资源原地更新（in-place resize）晋级 Beta；KEP-4817 DRA 的 ResourceClaim 设备状态晋级 Beta；KEP-5080 有序命名空间删除；KEP-3850 与 KEP-3998 冲击 GA。
- 默认启用不等于强制生效：user namespace 只有在 Pod 显式设置 `pod.spec.hostUsers` 时才会介入。

## 导读

每个 Kubernetes 大版本发布前，发布团队都会写一篇「前瞻」，把即将发生的弃用、移除与重点增强集中交代一遍。这篇覆盖 v1.33：稳定的 Endpoints API 走到弃用这一步、kube-proxy 版本字段与 Windows host network 支持被彻底移除，以及一个从 2016 年就开着的 KEP 终于默认可用。文章对每一项都给出了 KEP 编号与官方文档链接，方便你按图索骥去评估自己集群的受影响面。读完你能列出一份 v1.33 升级前的检查清单。

---

随着 Kubernetes v1.33 发布临近，Kubernetes 项目持续演进。特性可能被弃用、移除或替换，以改善项目的整体健康度。本文概述了 v1.33 版本的一些计划变更，发布团队认为你应当了解这些变更，以确保 Kubernetes 环境持续平稳运行，并跟上最新进展。以下信息基于 v1.33 发布当前的状况，在最终发布日之前可能发生变化。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目有一套[文档完备的弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定 API 只有在同一 API 的更新稳定版本可用时才能被弃用，并且每个稳定性级别都有最短生命周期。已弃用的 API 被标记为将在未来的 Kubernetes 版本中移除。它会在被移除之前继续工作（至少自弃用起一年），但使用时会显示警告。已移除的 API 在当前版本中不再可用，此时你必须迁移到替代方案。

- 正式发布（GA）或稳定 API 版本可以被标记为已弃用，但不得在 Kubernetes 的某个大版本内被移除。
- Beta 或预发布 API 版本在弃用后必须继续支持 3 个版本。
- Alpha 或实验性 API 版本可以在任何版本中被移除，无需事先的弃用通知；当同一特性已有另一种实现就位时，这一过程也可能变成直接撤回。

无论一个 API 是因为特性从 Beta 晋级为稳定而被移除，还是因为该 API 本身没有成功，所有移除都遵循这套弃用策略。每当有 API 被移除，迁移选项都会在[弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)中说明。

> 💡 **译注**：为什么「稳定 API 可以被弃用但不能在大版本内移除」这条规则值得记住？因为它决定了你评估升级风险的顺序。对稳定 API，看到 deprecation 只意味着「开始规划迁移」，还有至少一年的窗口；对 Beta API，窗口是 3 个版本，通常相当于 9 个月左右；对 Alpha API 则没有任何保证，可能就是下一个版本消失。判断一个 manifest 的风险等级，第一步应该看 `apiVersion` 里的稳定性后缀。

![三级稳定性各自的移除规则：Alpha 随时可能消失，Beta 弃用后保底 3 个版本，GA 在同一个大版本内不得被移除。](/images/posts/kubernetes/626-kubernetes-v1-33-upcoming-changes/01-api-lifetime.svg)

## Kubernetes v1.33 的弃用与移除

### 稳定的 Endpoints API 被弃用

[EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) API 自 v1.21 起就是稳定的，它实际上取代了最初的 Endpoints API。最初的 Endpoints API 虽然简单直接，但在扩展到大量网络端点时会遇到一些挑战。EndpointSlices API 引入了双栈网络等新特性，使得最初的 Endpoints API 可以进入弃用状态。

这次弃用只影响那些直接从工作负载或脚本中使用 Endpoints API 的用户；这些用户应当改为使用 EndpointSlices。未来几周会有一篇专门的博客文章，更详细地说明这次弃用的影响与迁移计划。

更多内容见 [KEP-4974: Deprecate v1.Endpoints](https://kep.k8s.io/4974)。

### 移除节点状态中的 kube-proxy 版本信息

继 v1.31 中的弃用之后（在[发布公告](https://kubernetes.io/blog/2024/07/19/kubernetes-1-31-upcoming-changes/#deprecation-of-status-nodeinfo-kubeproxyversion-field-for-nodes-kep-4004-https-github-com-kubernetes-enhancements-issues-4004)中已有说明），`status.nodeInfo.kubeProxyVersion` 字段将在 v1.33 中被移除。该字段由 kubelet 设置，但其值并不总是准确。由于它自 v1.31 起已默认禁用，v1.33 版本将把该字段彻底移除。

更多内容见 [KEP-4004: Deprecate status.nodeInfo.kubeProxyVersion field](https://kep.k8s.io/4004)。

### 移除 Windows Pod 的 host network 支持

Windows Pod 网络曾力求与 Linux 达成特性对齐，并通过允许容器使用节点网络命名空间来提升集群密度。最初的实现随 v1.26 以 Alpha 形式落地，但由于遇到了意料之外的 containerd 行为，且已有替代方案可用，Kubernetes 项目决定撤回相关 KEP。我们预计在 v1.33 中看到该支持被完全移除。

更多内容见 [KEP-3503: Host network support for Windows pods](https://kep.k8s.io/3503)。

## v1.33 的重点改进

作为本文作者，我们挑选了一项改进，作为最重要的变更来单独点名！

### Linux Pod 中的 user namespace 支持

如今仍在开放状态的最古老 KEP 之一是 [KEP-127](https://kep.k8s.io/127)：通过为 Pod 使用 Linux [User namespaces](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/) 来提升 Pod 安全性。该 KEP 最早在 2016 年末提出，经过多次迭代，在 v1.25 发布 Alpha，在 v1.30 首次进入 Beta（当时默认关闭），现在将成为 v1.33 的一部分——在该版本中该特性默认可用。

这一支持不会影响现有 Pod，除非你手动指定 `pod.spec.hostUsers` 选择启用。正如 [v1.30 前瞻博客](https://kubernetes.io/blog/2024/03/12/kubernetes-1-30-upcoming-changes/)中所强调的，这是缓解漏洞的一个重要里程碑。

更多内容见 [KEP-127: Support User Namespaces in pods](https://kep.k8s.io/127)。

## v1.33 其他精选改进

下面这些增强很可能被包含在即将发布的 v1.33 中。这并不是承诺，发布内容仍可能变化。

### Pod 原地资源调整，实现垂直扩缩容

在创建 Pod 时，你可以使用 Deployment、StatefulSet 等各种资源。可扩展性需求可能需要通过更新 Pod 副本数来做水平扩缩，或者通过更新分配给 Pod 容器的资源来做垂直扩缩。在此增强之前，Pod `spec` 中定义的容器资源是不可变的，更新 Pod 模板中的任何这类细节都会触发 Pod 替换。

但如果能在不重启现有 Pod 的前提下动态更新其资源配置呢？

[KEP-1287](https://kep.k8s.io/1287) 正是为了支持这种 Pod 原地更新。它开启了多种可能性：对有状态进程做零停机垂直扩容、在流量低谷时无缝缩容，甚至在启动阶段分配更大资源、待初始设置完成后回收。该特性在 v1.27 以 Alpha 发布，预计在 v1.33 进入 Beta。

更多内容见 [KEP-1287: In-Place Update of Pod Resources](https://kep.k8s.io/1287)。

### DRA 的 ResourceClaim 设备状态晋级 Beta

ResourceClaim `status` 中的 `devices` 字段最初在 v1.32 版本引入，很可能在 v1.33 晋级 Beta。该字段允许驱动上报设备状态数据，从而同时改善可观测性与排障能力。

例如，在 ResourceClaim 的状态中上报网络接口的名称、MAC 地址与 IP 地址，对配置和管理网络服务、以及排查网络相关问题都有很大帮助。你可以在 [Dynamic Resource Allocation: ResourceClaim Device Status](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#resourceclaim-device-status) 文档中读到更多关于 ResourceClaim Device Status 的内容。

此外，关于这项计划中的增强，你可以在 [KEP-4817: DRA: Resource Claim Status with possible standardized network interface data](https://kep.k8s.io/4817) 中找到更多信息。

### 有序的命名空间删除

这个 KEP 为 Kubernetes 命名空间引入更有结构的删除流程，以确保安全、确定性的资源移除。当前半随机的删除顺序可能造成安全缺口或非预期行为，例如在关联的 NetworkPolicy 被删除后 Pod 仍然存留。通过强制一套尊重逻辑与安全依赖的结构化删除序列，这一方法确保 Pod 先于其他资源被移除。该设计降低了与非确定性删除相关的风险，从而改善 Kubernetes 的安全性与可靠性。

更多内容见 [KEP-5080: Ordered namespace deletion](https://kep.k8s.io/5080)。

### Indexed Job 管理的增强

这两个 KEP 都将晋级 GA，为作业处理提供更好的可靠性，尤其是 indexed job。[KEP-3850](https://kep.k8s.io/3850) 为 indexed job 提供按索引的退避上限，使每个索引完全独立于其他索引。此外，[KEP-3998](https://kep.k8s.io/3998) 扩展 Job API，允许定义在并非所有索引都成功时，如何把 indexed job 判定为成功完成。

更多内容见 [KEP-3850: Backoff Limit Per Index For Indexed Jobs](https://kep.k8s.io/3850) 与 [KEP-3998: Job success/completion policy](https://kep.k8s.io/3998)。

## 想了解更多？

新特性与弃用也会在 Kubernetes 发布说明中公布。我们将在 [Kubernetes v1.33](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.33.md) 的 CHANGELOG 中正式宣布新内容。

Kubernetes v1.33 发布计划定于 **2025 年 4 月 23 日（周三）**。敬请关注后续更新！

你也可以查看以下版本的发布说明中的变更公告：

- [Kubernetes v1.32](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.32.md)
- [Kubernetes v1.31](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md)
- [Kubernetes v1.30](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道发声。感谢你持续的反馈与支持。

- 在 Bluesky 上关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 通过 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 或 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

## 总结

- **升级检查清单按「弃用 / 移除」两类分开做**：Endpoints API 是弃用，还有缓冲期；`kubeProxyVersion` 与 Windows host network 是移除，升级后直接不再存在，依赖它们的监控脚本或 Windows 工作负载会立刻断掉。
- **Endpoints 的影响面比想象中小**：只要你是通过 Service、kube-proxy 或 ingress controller 间接使用，就不受影响。真正需要改的是那些用 client-go 直接 `List` Endpoints、或在脚本里渲染 Endpoints 的自动化。
- **user namespace 是安全能力，不是默认行为**：它默认可用，但仍需 Pod 显式设置 `pod.spec.hostUsers` 才生效。这意味着升级本身不会改变现有工作负载的行为，也意味着你得主动去开启才能拿到收益。
- **in-place resize 与 DRA 设备状态是「为有状态与加速器负载铺路」的两块砖**：前者让垂直扩缩不再等同重启，后者让设备状态进入 API 对象，从而可以被监控与排障工具消费。
- **前瞻不等于发布说明**：文中每一项都标了 KEP 编号，正式发布前仍可能变化。升级前请以最终 CHANGELOG 为准，尤其是「预计晋级 Beta」这一类表述。
- 一句话：v1.33 没有颠覆性变更，但弃用 Endpoints 与移除两个字段要求你把「隐性依赖」翻出来检查一遍。
