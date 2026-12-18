# Kubernetes 1.29 中的移除、弃用与重大变更

> 原文标题：Kubernetes Removals, Deprecations, and Major Changes in Kubernetes 1.29
> 原文链接：https://kubernetes.io/blog/2023/11/16/kubernetes-1-29-upcoming-changes/
> 发布日期：2023-11-16
> 原文作者：Carol Valencia, Kristin Martin, Abigail McCarthy, James Quigley, Hosam Kamel

---

## 核心要点

- Kubernetes v1.29 把 feature gate `DisableCloudProviders` 与 `DisableKubeletCloudCredentialProviders` 默认置为 `true`，树内云厂商集成（Azure、GCE、vSphere）必须改用外部 cloud-controller-manager。
- `flowcontrol.apiserver.k8s.io/v1beta2` 在 v1.29 停止服务，需改写为 v1.26 起可用的 `v1beta3`；同时 `spec.limited.assuredConcurrencyShares` 被重命名为 `spec.limited.nominalConcurrencyShares`。
- Node 的 `.status.kubeProxyVersion` 字段被标记弃用：该值由 kubelet 填写，而 kubelet 既不知道 kube-proxy 的版本，也不知道它是否在运行。
- 弃用策略的硬边界：GA/stable API 在同一大版本内不得移除，beta API 弃用后至少支持 3 个版本，alpha API 可随时移除且无需提前通知。
- `k8s.gcr.io` 的流量自 2023 年 3 月起重定向到 `registry.k8s.io`，旧域名将最终下线；`apt.kubernetes.io` 与 `yum.kubernetes.io` 已于 2023-09-13 正式弃用并冻结内容。

## 导读

每个 Kubernetes 版本都会带来一批 API 弃用与移除，v1.29 的三件事最值得提前检查：树内云厂商集成默认关闭、`flowcontrol` 的 v1beta2 停止服务、以及 Node 上一个本就不准确的字段被标记弃用。文章先复述项目的弃用策略（这决定了你还有多少缓冲时间），再交代镜像仓库与软件包仓库两条迁移背景，最后逐项列出 v1.29 的变更与对应动作。读完后你应该能判断自己的集群是否踩在这三条线上，以及要改哪个 feature gate、哪份 manifest 的 apiVersion。

---

与每个版本一样，Kubernetes v1.29 也会引入特性弃用与移除。我们持续产出高质量版本的能力，正是健壮开发周期与健康社区的体现。以下是 Kubernetes 1.29 版本中即将到来的一部分弃用与移除。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目为特性制定了一份完善记录的弃用策略。该策略规定：stable API 只有在同一 API 存在更新的 stable 版本时才可被弃用，并且各稳定性级别的 API 都有最短生命周期。被弃用的 API 是指已标记为将在未来某版本中移除的 API；在真正移除之前它仍会正常工作（至少自弃用起一年），但使用时会显示告警。被移除的 API 在当前版本中不再可用，此时你必须迁移到替代方案。

- 正式发布（GA）或 stable 的 API 版本可以被标记为弃用，但不得在 Kubernetes 的同一个大版本内被移除。
- Beta 或预发布 API 版本在弃用后必须继续被支持 3 个版本。
- Alpha 或实验性 API 版本可以在任意版本中被移除，且无需提前发布弃用通知。

无论一个 API 被移除是因为特性从 beta 晋级为 stable，还是因为这个 API 本身没有成功，所有移除都遵循上述弃用策略。每当有 API 被移除，文档中都会说明迁移选项。

## 关于 k8s.gcr.io 重定向到 registry.k8s.io 的说明

为了托管容器镜像，Kubernetes 项目使用了一个由社区所有的镜像仓库 `registry.k8s.io`。从去年三月起，发往旧仓库 `k8s.gcr.io` 的流量开始被重定向到 `registry.k8s.io`。已弃用的 `k8s.gcr.io` 仓库最终会被淘汰。关于这一变更的更多细节，或想确认自己是否受影响，请阅读 [k8s.gcr.io Redirect to registry.k8s.io - What You Need to Know](https://kubernetes.io/blog/2023/03/10/image-registry-redirect/)。

## 关于 Kubernetes 社区自有软件包仓库的说明

2023 年早些时候，Kubernetes 项目[推出](https://kubernetes.io/blog/2023/08/15/pkgs-k8s-io-introduction/)了 `pkgs.k8s.io`，这是面向 Debian 与 RPM 软件包的社区自有软件仓库。社区自有仓库取代了原先由 Google 所有的旧仓库（`apt.kubernetes.io` 与 `yum.kubernetes.io`）。2023 年 9 月 13 日，这些旧仓库被正式弃用，内容随之冻结。

关于这一变更的更多信息，或想确认自己是否受影响，请阅读[弃用公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。

## Kubernetes v1.29 的弃用与移除

完整的 v1.29 计划弃用列表见官方的 [API 移除清单](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-29)。

弃用并不是「到点删除」，能留多久由 API 的稳定性级别决定。下图左侧是三级缓冲，右侧是本版本要落地的五项变更：

![alpha 可随时消失，beta 弃用后至少保留 3 个版本，GA 在同一大版本内不可移除；右侧是 v1.29 的具体落地点，前两项涉及 API 与 feature gate，后三项属于仓库与字段层面的变更。](/images/posts/kubernetes/551-kubernetes-1-29-upcoming-changes/01-lifecycle.svg)

### 移除与云厂商的树内集成（[KEP-2395](https://kep.k8s.io/2395)）

对于 Kubernetes v1.29，[feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) `DisableCloudProviders` 与 `DisableKubeletCloudCredentialProviders` 都将默认置为 `true`。这一变更意味着，当前仍在使用树内云厂商集成（Azure、GCE 或 vSphere）的用户需要启用外部 cloud controller manager，或者把相关 feature gate 显式设为 `false` 以继续使用旧集成。

启用外部 cloud controller manager 意味着你必须在集群控制平面内运行一个合适的 cloud controller manager；同时还需要为 kubelet（每个相关节点上）以及整个控制平面（kube-apiserver 与 kube-controller-manager）设置命令行参数 `--cloud-provider=external`。

关于如何启用并运行外部 cloud controller manager 的更多信息，请阅读 [Cloud Controller Manager Administration](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/) 与 [Migrate Replicated Control Plane To Use Cloud Controller Manager](https://kubernetes.io/docs/tasks/administer-cluster/controller-manager-leader-migration/)。

关于 cloud controller manager 的一般性介绍，请见 Kubernetes 文档中的 [Cloud Controller Manager](https://kubernetes.io/docs/concepts/architecture/cloud-controller/)。

> 💡 **译注**：树内（in-tree）云厂商集成指的是把云 API 调用直接编译进 kubelet、kube-apiserver 和 kube-controller-manager。这样做的代价是云厂商想改一行调用逻辑，都得等 Kubernetes 的发布节奏，还要能通过 Kubernetes 自身的兼容性约束。改成外部 CCM（cloud-controller-manager）后，云厂商可以独立发布、独立演进，节点上也不再需要为每个云单独编译二进制。默认关闭树内集成是这个解耦过程的最后一步，所以它是「默认值翻转」而不是「直接删除」——仍留有把 gate 设回 `false` 的逃生口。

### 移除 `v1beta2` 流量控制 API 组

FlowSchema 与 PriorityLevelConfiguration 的 *flowcontrol.apiserver.k8s.io/v1beta2* API 版本将在 Kubernetes v1.29 中[不再被提供](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-29)。

为做好准备，你可以编辑现有的 manifest，并重写客户端软件以改用 `flowcontrol.apiserver.k8s.io/v1beta3` API 版本，该版本自 v1.26 起可用。所有已持久化的对象都可以通过新 API 访问。`flowcontrol.apiserver.k8s.io/v1beta3` 中的显著变更包括：PriorityLevelConfiguration 的 `spec.limited.assuredConcurrencyShares` 字段被重命名为 `spec.limited.nominalConcurrencyShares`。

### 弃用 Node 的 `status.nodeInfo.kubeProxyVersion` 字段

Node 对象的 `.status.kubeProxyVersion` 字段将在 v1.29 中被[标记为弃用](https://github.com/kubernetes/enhancements/issues/4004)，为未来版本中的移除做准备。这个字段并不准确：它由 kubelet 设置，而 kubelet 实际上并不知道 kube-proxy 的版本，甚至不知道 kube-proxy 是否在运行。

## 想了解更多？

弃用会在 Kubernetes 的 release notes 中公布。你可以在以下版本的 release notes 中看到待弃用项的公告：

- [Kubernetes v1.25](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.25.md#deprecation)
- [Kubernetes v1.26](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.26.md#deprecation)
- [Kubernetes v1.27](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.27.md#deprecation)
- [Kubernetes v1.28](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.28.md#deprecation)

随 [Kubernetes v1.29](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.29.md#deprecation) 一同到来的弃用项，我们会在该版本的 CHANGELOG 中正式公告。

关于弃用与移除流程的信息，请参考 Kubernetes 官方的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)文档。

## 总结

- **先查三条线**：是否用树内云厂商集成、是否还在写 `flowcontrol.../v1beta2`、是否有工具在读 `.status.kubeProxyVersion`。三者都对应明确的迁移动作，而不是「等它坏掉再说」。
- **缓冲时间由稳定性级别决定**，不由发布时间决定。beta API 从弃用到移除至少隔 3 个版本，GA API 在整个大版本内都安全；alpha 明天消失也符合策略。
- **迁移前先看清单**：v1.29 的移除项都列在 [deprecation guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-29) 里，逐个替换 apiVersion 比事后排查 404 便宜得多。
- **两个仓库的背景迁移同样是「弃用」**：`k8s.gcr.io` 的重定向和 `pkgs.k8s.io` 的接管都已经发生，旧地址只是暂时还能用。
- 一句话：v1.29 的变更量不大，但每一项都需要你确认自己不在受影响范围内——确认本身才是这次升级的主要工作量。
