# Kubernetes 1.24 中的移除与弃用项

> 原文标题：Kubernetes Removals and Deprecations In 1.24
> 原文链接：https://kubernetes.io/blog/2022/04/07/upcoming-changes-in-kubernetes-1-24/
> 发布日期：2022-04-07
> 原文作者：Mickey Boxell (Oracle)

---

## 核心要点

- Kubernetes 1.24 移除 kubelet 里的 Dockershim：它自 v1.20 弃用，1.24 起必须换用 containerd、CRI-O 等 CRI 兼容运行时，或改用 cri-dockerd 继续用 Docker Engine。
- 该文列出的 1.24 变更共 6 项：移除 DynamicKubeletConfig 功能门控、移除动态日志脱敏、移除 Dockershim、移除 VolumeSnapshot v1beta1 CRD、kubeadm 控制面节点不再打 `master` 标签、CSIStorageCapacity 转稳定并连带弃用 v1beta1。
- 弃用策略给 API 的缓冲期是硬约束：稳定 API 只能标记弃用、不能在同一个大版本内移除；beta 必须支持到弃用后第 3 个 release；alpha 可随时删除且无需提前通告。
- 1.25 将停服 7 个 beta API（CronJob、EndpointSlice、Event、HPA v2beta1、PDB、PodSecurityPolicy、RuntimeClass），同时移除 1.21 就已弃用的 PodSecurityPolicy。
- 1.26 继续停服 FlowSchema / PriorityLevelConfiguration v1beta1 与 HPA v2beta2，DynamicKubeletConfig 则从 API server 中彻底消失。
- 迁移主力工具是 `kubectl convert`：它把 manifest 在 API 版本之间转换，配合弃用 API 迁移指南逐项替换，比人工改 YAML 更不易出错。

## 导读

每次 Kubernetes 大版本发布，都会有一批 API 被摘掉，而"我的集群会不会挂"这个问题往往被拖到升级当天才被想起。这篇文章是 1.24 升级前的官方清单：它先把 Dockershim 和 API 弃用策略讲清楚，再逐条列出 1.24 实际移除的 6 项变更，最后给出 1.25、1.26 已经在路上的名单与迁移手段。读完之后你能判断自己集群里哪些 manifest、哪些节点配置、哪些监控依赖会在这个版本上失效，以及该在升级前先做哪一步。

---

Kubernetes 一直在演进，特性与 API 会被定期重新审视并移除。新特性可能为老问题提供了替代方案或更好的解法，团队因此有动力把旧做法拿掉。

我们希望确保你了解 Kubernetes 1.24 发布带来的变更。该版本会把若干（beta）API **弃用**，转而推荐同一 API 的稳定版本。1.24 最大的变更是[移除 Dockershim](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2221-remove-dockershim)。下文会讨论它，并在发布时做更深入的展开。若想提前了解 1.24 的全部变更，可以看还在进行中的 [CHANGELOG](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md)。

## 关于 Dockershim 的说明

可以说，Kubernetes 1.24 发布中最受关注的移除项就是 Dockershim。Dockershim 在 v1.20 已被弃用。正如 [Kubernetes 1.20 changelog](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.20.md#deprecation) 所述："kubelet 中的 Docker 支持现已弃用，并将在未来的版本中移除。kubelet 使用一个名为 'dockershim' 的模块来为 Docker 实现 CRI 支持，而该模块在 Kubernetes 社区中已出现维护问题。"随着 Kubernetes 1.24 的到来，Dockershim 终于要被移除了。

在 [Don't Panic: Kubernetes and Docker](https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/) 一文中，作者们简洁地概括了这项变更的影响，并鼓励用户保持冷静：

> Docker 作为底层运行时正在被弃用，取而代之的是使用为 Kubernetes 创建的容器运行时接口（CRI）的运行时。Docker 构建的镜像将一如既往地在你的集群中与所有运行时一起工作。

已经有多篇指南提供了从 dockershim 迁移到与 Kubernetes 直接兼容的容器运行时的有用信息。你可以在 Kubernetes 文档的 [Migrating from dockershim](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/) 页面找到它们。

关于 Kubernetes 为什么要离开 dockershim 的更多信息，可以看这两篇名字起得很贴切的文章：[Kubernetes is Moving on From Dockershim](https://kubernetes.io/blog/2022/01/07/kubernetes-is-moving-on-from-dockershim/) 以及[更新后的 dockershim removal FAQ](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)。

想了解如何确保集群在从 v1.23 升级到 v1.24 之后仍能正常工作，请看 [Is Your Cluster Ready for v1.24?](https://kubernetes.io/blog/2022/03/31/ready-for-dockershim-removal/) 一文。

## Kubernetes API 的移除与弃用流程

Kubernetes 包含大量随时间演进的组件。在某些情况下，这种演进会导致 API、命令行 flag 或整个特性被移除。为避免用户遭遇破坏性变更，Kubernetes 贡献者采纳了一套特性[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略保证：稳定 API 只有在同一 API 的更新稳定版本已经可用时才可被标记为弃用；并且 API 至少拥有如下稳定级别所指示的生命周期：

- 正式可用（GA）或稳定 API 版本可以被标记为弃用，但不能在 Kubernetes 的同一个大版本内被移除。
- Beta 或预发布 API 版本在被弃用后必须继续支持 3 个 release。
- Alpha 或实验性 API 版本可以在任何 release 中被移除，无需事先的弃用通告。

无论 API 是因为 beta 特性晋级为稳定而被移除，还是因为该 API 未能证明其成功而被移除，移除都遵循同一套弃用策略。每当 API 被移除时，Kubernetes 都会继续确保迁移方案有文档记录。

**已弃用（Deprecated）** API 是指被标记为将在未来某个 Kubernetes release 中移除的 API。**已移除（Removed）** API 是指在被弃用之后、在当前受支持的 Kubernetes 版本中不再可用的 API。这些移除项都已被更新、稳定的/正式可用（GA）的 API 取代。

> 💡 **译注**：为什么 beta API 的窗口只承诺"弃用后再支持 3 个 release"，而不是像稳定 API 那样更久？因为 beta 的含义正是"schema 还可能变"，每多维护一个 beta 版本，apiserver 内部就要多一条版本间转换路径，client-go 要证明旧版本的兼容矩阵，各 controller 还得同时处理两套字段——这些成本随版本数呈组合式增长。3 个 release 按 Kubernetes 每年约 3–4 个版本的节奏算，大致是 9–12 个月，刚好够一个跟进上游的团队排进年度计划，又不至于让上游长期背着历史包袱。也正因如此，1.24 之后 1.25、1.26 会连着出现"beta API 停服潮"：那些 API 是在更早的版本里进入弃用队列的，到期日只是凑巧排在了相邻的几个 release。

## Kubernetes 1.24 的 API 移除、弃用与其他变更

- [动态 kubelet 配置](https://github.com/kubernetes/enhancements/issues/281)：`DynamicKubeletConfig` 用于开启 kubelet 的动态配置。`DynamicKubeletConfig` flag 在 Kubernetes 1.22 中被弃用。到 v1.24，这个功能门控将从 kubelet 中移除。更多信息请参考 ["Dynamic kubelet config is removed" KEP](https://github.com/kubernetes/enhancements/issues/281)。
- [动态日志脱敏](https://github.com/kubernetes/kubernetes/pull/107207)：实验性的动态日志脱敏特性已被弃用，并将在 v1.24 中移除。该特性引入了一个日志过滤器，可以作用于所有 Kubernetes 系统组件的日志，防止各类敏感信息通过日志泄露。更多信息与[替代方案](https://github.com/kubernetes/enhancements/tree/master/keps/sig-instrumentation/1753-logs-sanitization#alternatives=)，请参考 [KEP-1753: Kubernetes system components logs sanitization](https://github.com/kubernetes/enhancements/tree/master/keps/sig-instrumentation/1753-logs-sanitization#deprecation)。
- [从 kubelet 中移除 Dockershim](https://github.com/kubernetes/enhancements/issues/2221)：为 Docker 提供的容器运行时接口（CRI）实现，也就是 Dockershim，目前是 kubelet 代码库中的内置容器运行时。它在 v1.20 被弃用。从 v1.24 起，kubelet 将不再包含 dockershim。关于[为 v1.24 做好准备需要做什么](https://kubernetes.io/blog/2022/03/31/ready-for-dockershim-removal/)，请看这篇博客。
- [用于 Pod 调度的存储容量跟踪](https://github.com/kubernetes/enhancements/issues/1472)：CSIStorageCapacity API 支持通过 CSIStorageCapacity 对象暴露当前可用的存储容量，并增强了对使用延迟绑定（late binding）CSI 卷的 Pod 的调度能力。在 v1.24 中，CSIStorageCapacity API 将转为稳定。API 晋级稳定也意味着 v1beta1 版 CSIStorageCapacity API 的弃用。更多信息请参考 [Storage Capacity Constraints for Pod Scheduling KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1472-storage-capacity-tracking)。
- [kubeadm 控制面节点上不再有 `master` 标签](https://github.com/kubernetes/kubernetes/pull/107533)。对于新集群，控制面节点将不再被添加 `node-role.kubernetes.io/master` 标签，只会添加 `node-role.kubernetes.io/control-plane` 标签。更多信息请参考 [KEP-2067: Rename the kubeadm "master" label and taint](https://github.com/kubernetes/enhancements/tree/master/keps/sig-cluster-lifecycle/kubeadm/2067-rename-master-label-taint)。
- [VolumeSnapshot v1beta1 CRD 将被移除](https://github.com/kubernetes/enhancements/issues/177)。Kubernetes 与[容器存储接口](https://github.com/container-storage-interface/spec/blob/master/spec.md)（CSI）的卷快照与恢复功能，提供了标准化的 API 设计（CRD），并为 CSI 卷驱动增加了 PV 快照/恢复支持，该功能在 v1.20 转为 GA。VolumeSnapshot v1beta1 在 v1.20 被弃用，并将在 v1.24 发布后不再受支持。更多信息请参考 [KEP-177: CSI Snapshot](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/177-volume-snapshot#kep-177-csi-snapshot) 以及 [Volume Snapshot GA 博客](https://kubernetes.io/blog/2020/12/10/kubernetes-1.20-volume-snapshot-moves-to-ga/)。

## 该做什么

### Dockershim 的移除

如前所述，有多篇指南讲述如何[从 dockershim 迁移](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/)。你可以从[查看节点上运行的是哪个容器运行时](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/find-out-runtime-you-use/)开始。如果你的节点正在使用 dockershim，那么还可能存在其他 Docker Engine 依赖，例如执行 Docker 命令的 Pod 或第三方工具，或者 Docker 配置文件中的私有镜像仓库。你可以按照[检查 Dockershim 移除是否影响你](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/check-if-dockershim-removal-affects-you/)这篇指南，排查可能存在的 Docker Engine 依赖。在升级到 v1.24 之前，你要么继续使用 Docker Engine 并[把 Docker Engine 节点从 dockershim 迁移到 cri-dockerd](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/migrate-dockershim-dockerd/)，要么迁移到某个 CRI 兼容的运行时。这里还有一篇指南讲如何[把节点上的容器运行时从 Docker Engine 换成 containerd](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/change-runtime-containerd/)。

### `kubectl convert`

`kubectl` 的 `kubectl convert` 插件对摆脱已弃用 API 很有帮助。该插件可以在不同 API 版本之间转换 manifest，例如从已弃用的 API 版本转到未弃用的版本。关于 API 迁移流程的更一般信息，可以在[弃用 API 迁移指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)中找到。请按照[安装 `kubectl convert` 插件](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/#install-kubectl-convert-plugin)的文档下载并安装 `kubectl-convert` 二进制。

### 展望未来

计划于今年晚些时候发布的 Kubernetes 1.25 与 1.26，将停止服务若干当前仍属稳定的 Kubernetes API 的 beta 版本。v1.25 还会移除 PodSecurityPolicy——它在 Kubernetes 1.21 中已被弃用，且不会晋级为稳定。更多信息请参考 [PodSecurityPolicy Deprecation: Past, Present, and Future](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)。

官方公布的 [Kubernetes 1.25 计划移除的 API 列表](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-25)是：

- beta 版 CronJob API（batch/v1beta1）
- beta 版 EndpointSlice API（discovery.k8s.io/v1beta1）
- beta 版 Event API（events.k8s.io/v1beta1）
- beta 版 HorizontalPodAutoscaler API（autoscaling/v2beta1）
- beta 版 PodDisruptionBudget API（policy/v1beta1）
- beta 版 PodSecurityPolicy API（policy/v1beta1）
- beta 版 RuntimeClass API（node.k8s.io/v1beta1）

官方公布的 [Kubernetes 1.26 计划移除的 API 列表](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-26)是：

- beta 版 FlowSchema 与 PriorityLevelConfiguration API（flowcontrol.apiserver.k8s.io/v1beta1）
- beta 版 HorizontalPodAutoscaler API（autoscaling/v2beta2）

这几个时间点并不是临时决定的：1.24 里的每一项移除，都能在更早的 release 里找到对应的弃用记录，1.25 与 1.26 的名单同样如此。

![API 弃用与移除的时间线：每一项移除都对应更早版本里的弃用决定，1.25、1.26 的名单在 1.24 发布时就已经确定。](/images/posts/kubernetes/427-upcoming-changes-in-kubernetes-1-24/01-deprecation-timeline.svg)

### 想了解更多？

弃用信息会在 Kubernetes 的 release notes 中公布。你可以在以下版本的 release notes 里看到待弃用项的通告：

- [Kubernetes 1.21](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md#deprecation)
- [Kubernetes 1.22](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.22.md#deprecation)
- [Kubernetes 1.23](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.23.md#deprecation)
- 随 [Kubernetes 1.24](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md#deprecation) 一起到来的弃用项，我们会在该版本的 CHANGELOG 中正式通告。

关于弃用与移除流程的信息，请参考 Kubernetes 官方的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)文档。

---

## 总结

- **Dockershim 是这次升级真正的拦路虎**，其余变更大多只需要改 manifest。判断顺序应该是：先确认节点上的容器运行时，再确认是否存在 Pod、第三方工具或私有仓库配置对 Docker Engine 的隐式依赖，最后才谈升级。
- **API 弃用有明确的倒计时，而不是"随时可能消失"**：稳定 API 不会在同一个大版本内被移除；beta API 的到期日是"弃用后第 3 个 release"；alpha API 则没有任何承诺，生产环境不要依赖。
- **1.24 的 6 项变更里，风险分布极不均匀**：VolumeSnapshot v1beta1 CRD 被移除意味着仍在用旧快照 CRD 的备份/恢复方案会直接失败；而 kubeadm 的 `master` 标签变化主要影响写死了该标签选择器或污点的准入、监控与调度规则。
- **`kubectl convert` 只解决"版本号写错"这一类问题**，字段语义的变化、被移除字段的替代方案仍要人工对照弃用 API 迁移指南逐项确认。
- **1.25 是下一个更大的坎**：PodSecurityPolicy 被彻底移除，同时一批 beta API 停服，涉及 HPA、PDB、CronJob、RuntimeClass 等基础工作负载对象，升级规划应当把 1.24 与 1.25 放在同一条时间线上考虑。
- 一句话概括：升级前先读弃用清单、再读自己的 manifest，比升级后读崩溃日志便宜得多。
