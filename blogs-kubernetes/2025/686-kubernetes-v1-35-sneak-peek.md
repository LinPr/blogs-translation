# Kubernetes v1.35 抢先看

> 原文标题：Kubernetes v1.35 Sneak Peek
> 原文链接：https://kubernetes.io/blog/2025/11/26/kubernetes-v1-35-sneak-peek/
> 发布日期：2025-11-26
> 原文作者：Aakanksha Bhende、Arujjwal Negi、Chad M. Crowell、Graziano Casto、Swathi Rao

---

## 核心要点

- v1.35 计划于 **2025 年 12 月 17 日**发布，本文列的是发布前状态，最终内容仍可能变化。
- **cgroup v1 支持被移除**：在不支持 cgroup v2 的老旧 Linux 发行版节点上，`kubelet` 将直接启动失败，必须先把节点迁到启用 cgroup v2 的系统。
- `kube-proxy` 的 `ipvs` 模式被弃用（KEP-5495），Linux 节点推荐模式已经是 `nftables`。
- containerd v1.X 支持进入**最后窗口**：v1.35 是最后一个支持它的版本，可监控 `kubelet_cri_losing_support` 指标排查受影响节点，升级前必须切到 2.0+。
- 五项重点增强：node declared features（KEP-5328，alpha）、Pod 资源原地更新转 GA（KEP-1287）、Pod 证书进入 beta（KEP-4317）、污点的数值比较运算符（KEP-5471）、OCI 镜像作为卷（KEP-4639，预计默认启用）。
- User Namespaces（KEP-127）继续停留在 beta：容器内是 root，在宿主机上映射为非特权的高位 UID。

## 导读

这是 v1.35 的发布前预览，分成「弃用与移除」和「重点增强」两部分。移除项都很硬：cgroup v1 直接不再支持，containerd v1.X 到了最后支持窗口；弃用项是 `kube-proxy` 的 `ipvs` 模式。增强项里最值得关注的是 node declared features——它试图从机制上解决控制面与节点之间的版本偏差导致的调度错配；以及 Pod 资源原地更新转 GA，意味着改 CPU/内存不再需要重启容器。适合在升级窗口前用来做兼容性盘点，不适合当作最终 API 契约。

---

随着 Kubernetes v1.35 发布临近，Kubernetes 项目仍在持续演进。为了提升项目的整体健康度，一些特性可能被弃用、移除或替换。本文概述了 v1.35 版本中发布团队认为你应该了解的计划改动，以确保你的 Kubernetes 集群持续平稳运行，并让你跟上最新进展。以下信息基于 v1.35 发布的当前状态，在最终发布日期之前仍可能变化。

## Kubernetes v1.35 中的弃用与移除

### cgroup v1 支持

在 Linux 节点上，容器运行时通常依赖 cgroups（「control groups」的缩写）。自 v1.25 起，Kubernetes 对 cgroup v2 的支持已经稳定，为最初的 v1 cgroup 支持提供了替代方案。虽然 cgroup v1 提供了最初的资源控制机制，但它存在众所周知的不一致性与局限。加入 cgroup v2 支持后，得以使用统一的控制组层级、改进的资源隔离，并成为现代特性的基础——这让遗留的 cgroup v1 支持到了可以移除的时候。

移除 cgroup v1 支持只会影响那些在**不支持 cgroup v2 的老旧 Linux 发行版**上运行节点的集群管理员；在这些节点上，`kubelet` 会启动失败。管理员必须把节点迁移到启用了 cgroup v2 的系统。关于兼容性要求的更多细节，将在 v1.35 发布后不久的一篇博客文章中提供。

了解更多，请阅读 [关于 cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/)；你也可以通过 [KEP-5573：移除 cgroup v1 支持](https://kep.k8s.io/5573)跟进这项工作。

### kube-proxy 中 ipvs 模式的弃用

在好几个版本之前，Kubernetes 项目在 `kube-proxy` 中实现了 [ipvs](https://kubernetes.io/docs/reference/networking/virtual-ips/#proxy-mode-ipvs) 模式。它被采纳为一种提供高性能 Service 负载均衡的方式，性能优于已有的 `iptables` 模式。然而，由于技术复杂度和需求分化，在 ipvs 与其他 `kube-proxy` 模式之间保持功能对等变得越来越困难。这造成了可观的技术债，也让 ipvs 后端难以与更新的网络能力并行支持。

Kubernetes 项目计划在 v1.35 中弃用 `kube-proxy` 的 `ipvs` 模式，以精简 `kube-proxy` 代码库。对于 Linux 节点，推荐的 `kube-proxy` 模式已经是 [nftables](https://kubernetes.io/docs/reference/networking/virtual-ips/#proxy-mode-nftables)。

更多内容见 [KEP-5495：弃用 kube-proxy 中的 ipvs 模式](https://kep.k8s.io/5495)

### Kubernetes 正在弃用对 containerd v1.y 的支持

尽管 Kubernetes v1.35 仍支持 containerd 1.7 以及其他 containerd LTS 版本，但作为自动检测 cgroup 驱动的结果，Kubernetes SIG Node 社区已正式就 containerd v1.X 的最终支持时间表达成一致。Kubernetes v1.35 是提供该支持的最后一个版本（与 containerd 1.7 的 EOL 对齐）。

这是最后的警告：如果你正在使用 containerd 1.X，那么在把 Kubernetes 升级到下一个版本之前，必须切换到 2.0 或更高版本。你可以监控 `kubelet_cri_losing_support` 指标，判断集群中是否有节点正在使用即将失去支持的 containerd 版本。

更多内容见[这篇官方博客文章](https://kubernetes.io/blog/2025/09/12/kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga/#announcement-kubernetes-is-deprecating-containerd-v1-y-support)，或 [KEP-4033：从 CRI 发现 cgroup 驱动](https://kep.k8s.io/4033)

## Kubernetes v1.35 的重点增强

以下增强是可能包含在 v1.35 发布中的一部分。这不是承诺，发布内容仍可能变化。

### 节点自声明特性（Node declared features）

在调度 Pod 时，Kubernetes 使用节点标签、污点和容忍来把工作负载的需求与节点的能力匹配起来。然而，由于控制面与节点之间存在版本偏差，在集群升级期间管理特性兼容性会变得困难。这可能导致 Pod 被调度到缺少所需特性的节点上，进而在运行时失败。

*node declared features* 框架将引入一套标准机制，让节点声明自己支持哪些 Kubernetes 特性。启用这个新的 alpha 特性后，节点会上报它能够支持的特性，并通过新的 `.status.declaredFeatures` 字段把这一信息发布到控制面。随后，`kube-scheduler`、准入控制器和第三方组件都可以使用这些声明。例如，你可以施加调度与 API 校验约束，确保 Pod 只在兼容的节点上运行。

这种做法减少了手工打节点标签，提高了调度的准确性，并能主动阻止不兼容的 Pod 落位。它还能与 Cluster Autoscaler 集成，用于做出有依据的扩容决策。特性声明是临时的，并与 Kubernetes 特性门控绑定，从而支持安全地推出与清理。

*node declared features* 以 v1.35 的 alpha 为目标，旨在通过让节点能力显式化来解决版本偏差引发的调度问题，提升异构版本环境下的可靠性与集群稳定性。

在官方文档发布之前，想进一步了解可以阅读 [KEP-5328](https://kep.k8s.io/5328)。

下图是这条声明链路：节点把能力写进自身状态，调度器与准入控制读取同一份事实，从而在 Pod 落位之前就排除掉不兼容的节点。

![Node 通过 kubelet 把支持的特性写入 .status.declaredFeatures，kube-scheduler、准入控制器与 Cluster Autoscaler 读取同一份声明来决定 Pod 能否落到该节点。](/images/posts/kubernetes/686-kubernetes-v1-35-sneak-peek/01-declared-features.svg)

> 💡 **译注**：为什么不用节点标签就够了？标签是**人工维护的静态事实**，写上去之后没人保证它随版本变化而更新；升级期间 Kubelet 版本可能比控制面低，标签却还停留在旧值。node declared features 的关键在于它由 kubelet **自己上报**且与特性门控绑定——门控关掉，声明就自动消失，不会留下「看起来支持、实际不支持」的脏标签。这是个把「配置漂移」转成「运行时事实」的例子。

### Pod 资源原地更新

Kubernetes 正在把 Pod 资源的原地更新提升为正式可用（GA）。这个特性允许用户在不重启 Pod 或容器的前提下调整 `cpu` 和 `memory` 资源。此前，这类修改需要重建 Pod，可能中断工作负载，对有状态或批处理应用尤其如此。之前的 Kubernetes 版本已经允许你修改已有 Pod 的基础设施资源配置（requests 和 limits），这让[垂直扩缩容](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/)更平滑、提升效率，也能简化方案开发。

Container Runtime Interface（CRI）也做了改进：为 Windows 和未来的运行时扩展了 `UpdateContainerResources` API，同时让 `ContainerStatus` 能够上报实时的资源配置。这些改动的组合让 Kubernetes 的扩缩容更快、更灵活，且不造成中断。该特性在 v1.27 以 alpha 引入，v1.33 进入 beta，现在以 v1.35 转 stable 为目标。

更多内容见 [KEP-1287：Pod 资源的原地更新](https://kep.k8s.io/1287)

### Pod 证书

在运行微服务时，Pod 往往需要一个强密码学身份，以便用双向 TLS（mTLS）相互认证。虽然 Kubernetes 提供了 ServiceAccount token，但那是为向 API server 认证而设计的，并不用于通用的工作负载身份。

在这个增强之前，运维人员不得不依赖 SPIFFE/SPIRE 或 cert-manager 这类复杂的外部项目来为工作负载签发和轮换证书。但如果可以原生地、自动地给 Pod 签发一个唯一的短生命周期证书呢？KEP-4317 就是为了实现这样的原工作负载身份而设计的。它允许 `kubelet` 通过 projected volume 为 Pod 申请并挂载证书，从而为保护 Pod 间通信打开了许多可能性。

这提供了一套内置的工作负载身份机制，并附带自动化的证书轮换，显著简化了服务网格与其他零信任网络策略的搭建。该特性在 v1.34 以 alpha 引入，以 v1.35 进入 beta 为目标。

更多内容见 [KEP-4317：Pod 证书](https://kep.k8s.io/4317)

### 污点的数值比较

Kubernetes 正在增强[污点与容忍](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)，为其加入数值比较运算符，例如 `Gt`（大于）和 `Lt`（小于）。

此前，容忍只支持精确匹配（`Equal`）或存在性匹配（`Exists`），这对可靠性 SLA 这类数值属性并不适用。

有了这项改动，Pod 可以用容忍来「选择加入」满足特定数值阈值的节点。例如，Pod 可以要求节点的 SLA 污点值大于 950（`operator: Gt`，`value: "950"`）。

这种做法比 Node Affinity 更强大，因为它支持 NoExecute 效果——当一个节点的数值跌破可容忍的阈值时，Pod 会被自动驱逐。

更多内容见 [KEP-5471：启用基于 SLA 的调度](https://kep.k8s.io/5471)

### 用户命名空间（User namespaces）

运行 Pod 时，你可以用 `securityContext` 丢弃特权，但 Pod 内的容器往往仍以 root（UID 0）运行。这种简便性带来了显著挑战：容器内的 UID 0 会直接映射到宿主机的 root 用户。

在这个增强之前，一个容器逃逸漏洞就可能让攻击者获得节点的完整 root 权限。但如果可以把容器的 root 用户动态重映射到宿主机上一个安全的、非特权的用户呢？KEP-127 专门为此提供了对 Linux User Namespaces 的原生支持。它通过隔离容器与宿主机的用户/组 ID，为 Pod 安全打开了许多可能性：进程可以在自己的命名空间内拥有 root 特权（UID 0），而在宿主机上却以非特权的高位 UID 运行。

该特性在 v1.25 以 alpha 发布、v1.30 进入 beta，目前仍在 beta 阶段推进成熟度，为真正「无 root」的容器铺路，从而大幅削减一整类安全漏洞的攻击面。

更多内容见 [KEP-127：用户命名空间](https://kep.k8s.io/127)

### 支持把 OCI 镜像挂载为卷

在准备 Pod 时，你常常需要为容器打包数据、二进制文件或配置文件。在这个增强之前，人们要么把这类数据直接塞进主容器镜像，要么用一个自定义 init container 把文件下载并解包到 `emptyDir` 里。当然，这两种做法现在依然可用。

但如果可以像拉取容器镜像那样，直接从 OCI registry 里的一个「纯数据」构件填充卷呢？Kubernetes v1.31 增加了对 `image` 卷类型的支持，允许 Pod 以声明式的方式把 OCI 容器镜像构件拉取并解包到卷中。

这让数据、二进制文件或 ML 模型能够借助标准 registry 工具无缝分发，把数据与容器镜像彻底解耦，也消除了对复杂 init container 或启动脚本的需求。该卷类型自 v1.33 起处于 beta，v1.35 中很可能默认启用。

你可以试试 [`image` 卷](https://kubernetes.io/docs/concepts/storage/volumes/#image)的 beta 版本，也可以从 [KEP-4639：OCI Volume Source](https://kep.k8s.io/4639) 进一步了解相关计划。

## 想了解更多？

新特性和弃用信息也会在 Kubernetes 发布说明中公布。我们会在 [Kubernetes v1.35](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md) 的 CHANGELOG 中正式公布有哪些新内容。

Kubernetes v1.35 计划于 **2025 年 12 月 17 日**发布，敬请关注后续更新！

你也可以在以下版本的发布说明中查看改动公告：

- [Kubernetes v1.34](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.34.md)
- [Kubernetes v1.33](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.33.md)
- [Kubernetes v1.32](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.32.md)
- [Kubernetes v1.31](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md)
- [Kubernetes v1.30](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)

## 参与其中

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想向 Kubernetes 社区广播的内容？欢迎在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道分享你的声音。感谢你一直以来的反馈与支持。

- 在 Bluesky 上关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新更新
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 加入 [Slack](http://slack.k8s.io/) 上的社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 或 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上阅读更多 Kubernetes 动态
- 进一步了解 [Kubernetes Release Team](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **升级前先看移除项**：cgroup v1 移除会让老节点上的 `kubelet` 起不来，containerd v1.X 在 v1.35 之后不再受支持——这两件事应该在升级窗口之前就完成盘点与替换。
- **调度可靠性是本期主线**：node declared features 把节点能力从人工标签变成自上报的运行时事实，专门针对版本偏差期间的错误调度；污点的 `Gt` / `Lt` 则让「按 SLA 阈值选节点」在 NoExecute 下真正可用。
- **少重启、少搬运**：Pod 资源原地更新转 GA + OCI `image` 卷默认启用，共同减少「为了改一点东西而重建 Pod」的场景。
- **身份从外挂走向内置**：Pod 证书进入 beta，仍不能完全取代 SPIFFE/SPIRE，但对网格之外的 mTLS 场景已足够；User Namespaces 继续在 beta，是「无 root 容器」这条路的长期投入。
- **别把预览当契约**：本文明确说内容可能变化，实际以 v1.35 CHANGELOG 为准；发布日期也只是计划。
- 一句话：v1.35 的关键词是「清理遗留」（cgroup v1、ipvs、containerd 1.x）与「让节点说实话」（declared features）。
