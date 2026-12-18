# Kubernetes 1.26 的移除、弃用与重大变更

> 原文标题：Kubernetes Removals, Deprecations, and Major Changes in 1.26
> 原文链接：https://kubernetes.io/blog/2022/11/18/upcoming-changes-in-kubernetes-1-26/
> 发布日期：2022-11-18
> 原文作者：Frederico Muñoz (SAS)

---

## 核心要点

- Kubernetes v1.26 起 kubelet 不再支持 CRI `v1alpha2`，容器运行时不支持 CRI `v1` 时该节点将**无法注册**——containerd 必须升到 1.6.0 以上，且要在升级节点**之前**升。
- 想保留旧运行时又要上 v1.26 控制面，可行路径是把节点上的 kubelet 留在 v1.25（版本偏差策略允许）。
- 两个 API 被彻底移除：`flowcontrol.apiserver.k8s.io/v1beta1` 与 `autoscaling/v2beta2`；替代者分别是 `v1beta2` 与 `autoscaling/v2`，都自 v1.23 起可用。
- `client-go` 与 `kubectl` 里针对 Azure、Google Cloud 的树内认证代码被移除，改用厂商中立的客户端凭证插件机制。
- 树内存储集成继续退场：OpenStack 的 `cinder` 卷类型与 GlusterFS 树内驱动都在 v1.26 移除。
- 若干「早已无效」的参数被正式标记为弃用，包括 `kube-apiserver` 的 `--master-service-namespace` 与 `kubectl run` 的 8 个选项参数。

## 导读

这份清单是基于 v1.26 发布流程进行到一半时的信息整理的——文章自己也提醒，流程仍在进行，最终可能还有增减。真正会让集群升级卡住的只有一条：CRI `v1alpha2` 的移除让 containerd 1.5 及更早版本彻底失去支持，节点会直接注册失败，而不是降级运行。其余条目大多是 API 版本迁移与「不再有实际作用」的参数清理，破坏性有限但在 CI 脚本里容易踩到。读完之后你应该能做两件事：先核对运行时版本，再扫一遍自己的 manifest 和脚本里有没有被移除的 API 组与标志。

---

变化是 Kubernetes 生命周期中不可分割的一部分：随着 Kubernetes 成长与成熟，为了项目的健康，特性可能被弃用、移除，或者被改进版本替代。Kubernetes v1.26 有几项计划中的变化：本文基于 v1.26 发布流程进行到一半时可获得的信息，梳理并描述其中一部分——该流程仍在进行中，可能引入更多变化。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目对特性有一套[文档齐备的弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定 API 只有在同一 API 的更新稳定版本可用时才可以被弃用；每个稳定性级别的 API 都有最短存活期。被弃用的 API 是指已标记将在未来某个 Kubernetes 版本中移除的 API；它会在移除前继续工作（弃用后至少一年），但使用时会显示警告。被移除的 API 在当前版本中不再可用，此时你必须迁移到替代方案。

- 正式发布（GA）或稳定 API 版本可以被标记为弃用，但在 Kubernetes 的同一个大版本内不得移除。
- Beta 或预发布 API 版本在弃用后必须继续支持 3 个版本。
- Alpha 或实验性 API 版本可以在任何版本中被移除，无需事先的弃用通知。

无论一个 API 的移除是因为特性从 beta 晋升为 stable，还是因为这个 API 本身没有成功，所有移除都遵守这套弃用策略。每当 API 被移除，文档里都会说明迁移方案。

## 关于移除 CRI `v1alpha2` API 与 containerd 1.5 支持的说明

在采用[容器运行时接口](https://kubernetes.io/docs/concepts/architecture/cri/)（CRI）以及 v1.24 中移除 dockershim 之后，CRI 成为 Kubernetes 与不同容器运行时交互的受支持且有文档的方式。每个 kubelet 与该节点上的容器运行时协商使用哪个版本的 CRI。

Kubernetes 项目建议使用 CRI 版本 `v1`；在 Kubernetes v1.25 中，kubelet 也还能协商使用 CRI `v1alpha2`（它是在加入稳定版 `v1` 接口支持的同时被弃用的）。

Kubernetes v1.26 将不再支持 CRI `v1alpha2`。这次[移除](https://github.com/kubernetes/kubernetes/pull/110618)的后果是：如果容器运行时不支持 CRI `v1`，kubelet 就不会注册该节点。这意味着 containerd 1.5 及更早的次版本不受 Kubernetes 1.26 支持；如果你使用 containerd，必须**先**把 containerd 升级到 1.6.0 或更高版本，再把该节点升级到 Kubernetes v1.26。其他只支持 `v1alpha2` 的容器运行时同样受影响：如果这影响到你，应联系容器运行时厂商寻求建议，或查看其网站获取后续操作说明。

如果你既想用上 v1.26 的特性、又必须使用较旧的容器运行时，可以运行较旧的 kubelet。kubelet 的[支持的版本偏差](https://kubernetes.io/releases/version-skew-policy/#kubelet)允许你运行 v1.25 的 kubelet——它仍然兼容 `v1alpha2` CRI 支持，即使你把控制面升级到 1.26 次版本。

除了容器运行时本身，像 [stargz-snapshotter](https://github.com/containerd/stargz-snapshotter) 这类在 kubelet 与容器运行时之间充当代理的工具也可能受影响。

下图把这几种组合的兼容关系摊开：

![CRI 版本协商的三种组合：kubelet v1.26 只认 CRI v1，遇到只会 v1alpha2 的旧运行时时直接不注册节点；把 kubelet 留在 v1.25 才能继续用旧运行时。](/images/posts/kubernetes/468-upcoming-changes-in-kubernetes-1-26/01-cri-version-compat.svg)

> 💡 **译注**：为什么这里没有「降级兼容」的余地？CRI 是 kubelet 与运行时之间的 gRPC 契约，版本协商发生在节点注册之前：kubelet 打开连接、发版本握手，双方找不到共同版本就干脆不建立运行时服务。于是现象不是「容器跑得慢一点」，而是节点一直进不了 `Ready`，`kubectl get nodes` 里根本看不到它注册上来。这也是为什么升级顺序必须是「先运行时、后 kubelet」——反过来做，节点会在两步之间掉线。

## Kubernetes v1.26 中的弃用与移除

除上述之外，Kubernetes v1.26 计划还包含若干额外的移除与弃用。

### 移除 `v1beta1` 流量控制 API 组

FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta1` API 版本[将在 v1.26 中不再提供](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#flowcontrol-resources-v126)。用户应把 manifest 与 API 客户端迁移到 `flowcontrol.apiserver.k8s.io/v1beta2`，该版本自 v1.23 起可用。

### 移除 `v2beta2` HorizontalPodAutoscaler API

HorizontalPodAutoscaler 的 `autoscaling/v2beta2` API 版本[将在 v1.26 中不再提供](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#horizontalpodautoscaler-v126)。用户应把 manifest 与 API 客户端迁移到 `autoscaling/v2`，该版本自 v1.23 起可用。

### 移除树内凭证管理代码

在这个即将到来的版本中，属于 Kubernetes 的一部分、针对特定厂商的遗留认证代码将从 `client-go` 和 `kubectl` 中[移除](https://github.com/kubernetes/kubernetes/pull/112341)。现有机制支持两个特定云厂商的认证：Azure 和 Google Cloud。作为替代，Kubernetes 已经提供了厂商中立的[认证插件机制](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#client-go-credential-plugins)——你完全可以在 v1.26 发布之前就切换过去。如果你受影响，可以参考针对 [Azure](https://github.com/Azure/kubelogin#readme) 与 [Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/kubectl-auth-changes-in-gke) 的后续操作指引。

### 移除 `kube-proxy` 的 userspace 模式

`userspace` 代理模式已被弃用一年以上，[在 Linux 与 Windows 上都不再受支持](https://github.com/kubernetes/kubernetes/pull/112133)，并将在本版本中移除。Linux 上用户应使用 `iptables` 或 `ipvs`，Windows 上应使用 `kernelspace`：使用 `--mode userspace` 现在会失败。

### 移除树内 OpenStack cloud provider

Kubernetes 正在从树内存储集成转向以容器存储接口（CSI）为准。作为其中一部分，Kubernetes v1.26 将移除已弃用的 OpenStack 树内存储集成（`cinder` 卷类型）。你应改为迁移到 <https://github.com/kubernetes/cloud-provider-openstack> 提供的外部 cloud provider 与 CSI driver。更多信息见 [Cinder 树内到 CSI driver 迁移](https://github.com/kubernetes/enhancements/issues/1489)。

### 移除 GlusterFS 树内驱动

树内 GlusterFS driver 在 [v1.25 中已被弃用](https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/#deprecations-and-removals)，并将在 Kubernetes v1.26 中移除。

### 弃用不具包容性的 `kubectl` 标志

作为[包容性命名倡议](https://www.cncf.io/announcements/2021/10/13/inclusive-naming-initiative-announces-new-community-resources-for-a-more-inclusive-future/)实施工作的一部分，`--prune-whitelist` 标志将被[弃用](https://github.com/kubernetes/kubernetes/pull/113116)，由 `--prune-allowlist` 取代。使用该标志的用户强烈建议在未来某个版本中该标志最终移除之前完成必要改动。

### 移除动态 kubelet 配置

*动态 kubelet 配置*允许[通过 Kubernetes API 下发新的 kubelet 配置](https://github.com/kubernetes/enhancements/tree/2cd758cc6ab617a93f578b40e97728261ab886ed/keps/sig-node/281-dynamic-kubelet-configuration)，即使在运行中的集群里也可以。集群运维人员可以指定一个包含 kubelet 应使用的配置数据的 ConfigMap，来重新配置节点上的 kubelet。动态 kubelet 配置已在 v1.24 中从 kubelet 移除，并将在 v1.26 中[从 API server 移除](https://github.com/kubernetes/kubernetes/pull/112643)。

### `kube-apiserver` 命令行参数的弃用

kube-apiserver 的 `--master-service-namespace` 命令行参数没有任何作用，此前已被非正式地[弃用](https://github.com/kubernetes/kubernetes/pull/38186)。该参数将在 v1.26 中被正式标记为弃用，为未来版本中的移除做准备。Kubernetes 项目预计这次弃用与移除不会带来任何影响。

### `kubectl run` 命令行参数的弃用

`kubectl run` 子命令的若干未使用选项参数将被[标记为弃用](https://github.com/kubernetes/kubernetes/pull/112261)，包括：

- `--cascade`
- `--filename`
- `--force`
- `--grace-period`
- `--kustomize`
- `--recursive`
- `--timeout`
- `--wait`

这些参数本来就被忽略，因此预计没有影响：显式的弃用只是设置一条警告信息，并为未来版本移除这些参数做准备。

### 移除与日志相关的遗留命令行参数

Kubernetes v1.26 将[移除](https://github.com/kubernetes/kubernetes/pull/112120)一些与日志相关的命令行参数。这些参数此前已被弃用。更多信息见 [Deprecate klog specific flags in Kubernetes Components](https://github.com/kubernetes/enhancements/tree/3cb66bd0a1ef973ebcc974f935f0ac5cba9db4b2/keps/sig-instrumentation/2845-deprecate-klog-specific-flags-in-k8s-components)。

## 展望未来

计划在 Kubernetes 1.27 中[移除的 API](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-27) 官方清单包括：

- CSIStorageCapacity API 的所有 beta 版本；具体为 `storage.k8s.io/v1beta1`

### 想了解更多？

弃用会在 Kubernetes 的 release notes 中公布。你可以在以下版本的 release notes 里看到待弃用项的公告：

- [Kubernetes 1.21](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md#deprecation)
- [Kubernetes 1.22](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.22.md#deprecation)
- [Kubernetes 1.23](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.23.md#deprecation)
- [Kubernetes 1.24](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md#deprecation)
- [Kubernetes 1.25](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.25.md#deprecation)

我们会在 [Kubernetes 1.26](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.26.md#deprecation) 的 CHANGELOG 中正式公布随该版本而来的弃用。

---

## 总结

- **唯一的硬门槛是 CRI 版本**：kubelet v1.26 只协商 `v1`，containerd ≤1.5 只有 `v1alpha2`，两者没有交集，结果是节点注册失败而不是降级运行。升级顺序必须是运行时在前、kubelet 在后。
- **旧运行时的逃生通道**：控制面升到 1.26、节点 kubelet 留在 1.25，仍在版本偏差策略支持范围内；代价是这些节点用不上 v1.26 的 kubelet 侧新特性。
- **API 迁移有明确替代品**：`flowcontrol.apiserver.k8s.io/v1beta1` → `v1beta2`，`autoscaling/v2beta2` → `autoscaling/v2`，两者都在 v1.23 就已可用，不必等到 1.26。
- **认证与存储继续去树内化**：Azure / Google Cloud 的树内认证逻辑从 `client-go` 与 `kubectl` 移除，改用客户端凭证插件；OpenStack `cinder` 与 GlusterFS 的树内驱动移除，改用外部 cloud provider + CSI driver。
- **代价最小但容易踩的一类**：`--prune-whitelist`、`--mode userspace`、`--master-service-namespace` 以及 `kubectl run` 的 8 个参数，多在脚本和流水线里出现，升级前 grep 一遍比升级后排查便宜。
