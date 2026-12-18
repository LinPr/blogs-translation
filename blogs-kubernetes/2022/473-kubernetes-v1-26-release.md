# Kubernetes v1.26：电光火石（Electrifying）

> 原文标题：Kubernetes v1.26: Electrifying
> 原文链接：https://kubernetes.io/blog/2022/12/09/kubernetes-v1-26-release/
> 发布日期：2022-12-09
> 原文作者：Kubernetes 1.26 Release Team

---

## 核心要点

- Kubernetes v1.26 共包含 37 项增强：11 项转为 Stable、10 项转入 Beta、16 项进入 Alpha，另有 12 项被弃用或移除。
- v1.26 是第一个**只**发布在 `registry.k8s.io` 的版本，`k8s.gcr.io` 上不再出现 v1.26 的镜像 tag，只继续更新更早版本的 tag。
- CRI `v1alpha2` 被移除：kubelet 不再向只支持 `v1alpha2` 的运行时注册节点，containerd 1.5 及更早版本必须在升级到 v1.26 **之前**先升到 1.6.0 以上。
- 存储侧一边转正一边移除：vSphere、Azure File 的 in-tree 到 CSI 迁移转 Stable，`Delegate FSGroup to CSI Driver` 转 Stable；同时移除 in-tree GlusterFS 驱动与 OpenStack Cinder（`cinder` 卷类型）。
- 新增能力集中在 Alpha：Dynamic Resource Allocation（`DynamicResourceAllocation` 门控）、准入控制中的 CEL（`ValidatingAdmissionPolicy`）、`PodSchedulingReadiness`（`.spec.schedulingGates`）。
- 开发周期 14 周（9 月 5 日至 12 月 9 日），来自 976 家公司、6877 位贡献者参与了该版本。

## 导读

这是 Kubernetes 1.26 的官方发布公告，代号 *Electrifying*（电光火石），主题词落在「能源」上：既指向支撑每次发布的大量计算资源，也把软件自身的能耗足迹摆上台面。内容上，它延续了最近几个版本的「清理 + 收敛」节奏——丢掉 CRI `v1alpha2`、丢掉两个 in-tree 存储驱动、丢掉一处旧的镜像仓库路径，同时把发布产物签名、Windows HostProcess 容器、fsGroup 委托这些能力转正。对准备升级的人来说，最该看的是「CRI v1alpha2 移除」与「弃用与移除」两节：前者决定你能否升上去，后者决定你升上去之后会坏什么。

---

我们非常高兴地宣布 Kubernetes v1.26 发布！

本版本共包含 37 项增强：其中 11 项转为 Stable，10 项转入 Beta，16 项进入 Alpha。此外还有 12 项特性被弃用或移除，其中 3 项我们会在本次公告中详细说明。

## 发布主题与 Logo

**Kubernetes 1.26：电光火石（Electrifying）**

Kubernetes v1.26 的主题是 *Electrifying*（电光火石）。

每一次 Kubernetes 发布，都是众多敬业的志愿者协同努力的成果，而这一切之所以可能，离不开分布在全球多个数据中心和区域的大量异构计算资源。一次发布的最终产物——二进制文件、容器镜像、文档——随后会被部署到越来越多的个人、本地和云计算资源之上。

在本次发布中，我们希望承认所有这些构建模块的重要性——Kubernetes 正是在它们之上被开发和使用的；同时提高大家对能耗足迹这一议题的意识：环境可持续性是任何软件方案的创造者和使用者都无法回避的关切，而像 Kubernetes 这样的软件，其环境足迹我们认为将在未来的版本中扮演重要角色。

作为一个社区，我们始终致力于让每一次发布流程都比上一次更好（例如本次发布中，我们[开始使用 Projects 来跟踪增强项](https://github.com/orgs/kubernetes/projects/98/views/1)）。如果说 [v1.24「Stargazer」](https://kubernetes.io/blog/2022/05/03/kubernetes-1-24-release-announcement/)让我们*抬头仰望，看到社区凝聚起来时所能达到的高度*，[v1.25「Combiner」](https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/)展现了*社区合力所能成就的成果*，那么这次 v1.26「Electrifying」同样献给所有那些人——他们各自的运动汇入发布的洪流，让这一切成为可能。

## 主要主题

Kubernetes v1.26 由大量变更构成，它们来自一支遍布全球的志愿者团队。针对本次发布，我们梳理出了几个主要主题。

### 容器镜像仓库的变更

在上一个版本中，[Kubernetes 更换了容器镜像仓库](https://github.com/kubernetes/kubernetes/pull/109938)，让负载可以分散到多个云厂商和区域，这一变更降低了对单一实体的依赖，并为大量用户带来了更快的下载体验。

本次 Kubernetes 发布是第一个仅在新的 `registry.k8s.io` 容器镜像仓库发布的版本。在（如今已是遗留的）`k8s.gcr.io` 镜像仓库中，不会再发布 v1.26 的任何容器镜像 tag，只有 v1.26 之前版本的 tag 会继续更新。关于这一重要变更的动机、优势与影响，请参阅 [registry.k8s.io：更快、更便宜且已正式可用](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)。

### 移除 CRI v1alpha2

随着[容器运行时接口](https://kubernetes.io/docs/concepts/architecture/cri/)（CRI）的采用，以及 v1.24 中[移除 dockershim](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)，CRI 已经成为 Kubernetes 与不同容器运行时交互的唯一受支持、有文档的途径。每个 kubelet 都会与该节点上的容器运行时协商使用哪个版本的 CRI。

在上一个版本中，Kubernetes 项目推荐使用 CRI 版本 `v1`，但 kubelet 仍然可以协商使用已被弃用的 CRI `v1alpha2`。

Kubernetes v1.26 放弃了对 CRI `v1alpha2` 的支持。该[移除](https://github.com/kubernetes/kubernetes/pull/110618)会导致：如果容器运行时不支持 CRI `v1`，kubelet 将不会注册该节点。这意味着 containerd 1.5 及更早的次版本在 Kubernetes 1.26 中不再受支持；如果你使用 containerd，需要在**把该节点升级到** Kubernetes v1.26 之前，先升级到 containerd 1.6.0 或更高版本。这对其他只支持 `v1alpha2` 的容器运行时同样适用：如果这影响到了你，应联系容器运行时的厂商寻求建议，或查看其网站了解后续如何推进。

下图是这个约束的因果链——顺序错了，节点会直接注册不上：

![CRI 版本协商：kubelet 只会用 v1 与运行时握手，握手失败则节点不注册，因此 containerd 必须先升级。](/images/posts/kubernetes/473-kubernetes-v1-26-release/01-cri-negotiation.svg)

### 存储改进

继核心的[容器存储接口（CSI）迁移](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/625-csi-migration)特性在上一个版本转为 GA 之后，CSI 迁移是我们已经投入数个版本、仍在持续进行的工作；本次发布继续按迁移目标添加（也移除）特性，并对 Kubernetes 存储做了其他改进。

#### Azure File 与 vSphere 的 CSI 迁移转为稳定

[vSphere](https://github.com/kubernetes/enhancements/issues/1491) 与 [Azure](https://github.com/kubernetes/enhancements/issues/1885) 的 in-tree 驱动到 CSI 的迁移都已转为 Stable。你可以在 [vSphere CSI 驱动](https://github.com/kubernetes-sigs/vsphere-csi-driver)和 [Azure File CSI 驱动](https://github.com/kubernetes-sigs/azurefile-csi-driver)仓库中了解更多。

#### *Delegate FSGroup to CSI Driver* 转为稳定

该特性允许 Kubernetes [在挂载卷时把 Pod 的 `fsGroup` 提供给 CSI 驱动](https://github.com/kubernetes/enhancements/issues/2317)，以便驱动利用挂载选项控制卷权限。此前，kubelet 总是按照 Pod 的 `.spec.securityContext.fsGroupChangePolicy` 字段所指定的策略，对卷内文件应用 `fsGroup` 的属主与权限变更。从本版本开始，CSI 驱动可以选择在卷的 attach 或 mount 时机应用 `fsGroup` 设置。

#### 移除 in-tree GlusterFS 驱动

in-tree GlusterFS 驱动在 v1.25 中已被弃用，本次发布中被[移除](https://github.com/kubernetes/enhancements/issues/3446)。

#### 移除 in-tree OpenStack Cinder 驱动

本次发布移除了已弃用的 OpenStack in-tree 存储集成（`cinder` 卷类型）。你应改为迁移到外部云厂商与来自 <https://github.com/kubernetes/cloud-provider-openstack> 的 CSI 驱动。更多信息请访问 [Cinder in-tree 到 CSI 驱动迁移](https://github.com/kubernetes/enhancements/issues/1489)。

### 签名 Kubernetes 发布产物转为 Beta

该[特性](https://github.com/kubernetes/enhancements/issues/3031)在 Kubernetes v1.24 中引入，是提升 Kubernetes 发布流程安全性的重要里程碑。所有发布产物都用 [cosign](https://github.com/sigstore/cosign/) 以无密钥（keyless）方式签名，二进制产物与镜像都[可以验证](https://kubernetes.io/docs/tasks/administer-cluster/verify-signed-artifacts/)。

### Windows 特权容器支持转为稳定

特权容器支持允许容器以与直接运行在主机上的进程相似的权限访问主机。Windows 节点上对该特性的支持称为 [HostProcess 容器](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)，现在[转为 Stable](https://github.com/kubernetes/enhancements/issues/1981)，使特权容器可以访问主机资源（包括网络资源）。

### Kubernetes 指标的改进

本次发布在指标方面有几处值得注意的改进。

#### 指标框架扩展进入 Alpha

指标框架扩展[进入 Alpha](https://github.com/kubernetes/enhancements/issues/3498)，并且[现在为 Kubernetes 代码库中的每个指标都发布了文档](https://kubernetes.io/docs/reference/instrumentation/metrics/)。该增强为 Kubernetes 指标增加了两个元数据字段：`Internal` 和 `Beta`，用于表示指标成熟度的不同阶段。

#### 组件健康服务级指标进入 Alpha

同样是为了改善 Kubernetes 指标的可用性，[组件健康服务级指标（SLI）](https://kubernetes.io/docs/reference/instrumentation/slis/)已[进入 Alpha](https://github.com/kubernetes/kubernetes/pull/112884)：启用 `ComponentSLIs` 特性开关后，会多出一个指标端点，从而可以从原始健康检查数据换算出的指标格式里计算服务级目标（SLO）。

#### 特性指标现已可用

现在每个 Kubernetes 组件都提供特性指标，只要查看组件的指标端点里的 `kubernetes_feature_enabled`，就可以[跟踪每个活跃的特性门控是否开启](https://github.com/kubernetes/kubernetes/pull/112690)。

### 动态资源分配进入 Alpha

[动态资源分配（Dynamic Resource Allocation）](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)是一项[新特性](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/3063-dynamic-resource-allocation/README.md)，它把资源调度交到第三方开发者手中：它为受限的「可计数」资源请求接口（例如 `nvidia.com/gpu: 2`）提供了一种替代方案，给出更接近持久卷的 API。在底层，它使用[容器设备接口](https://github.com/container-orchestrated-devices/container-device-interface)（CDI）完成设备注入。该特性由 `DynamicResourceAllocation` 特性门控控制。

### 准入控制中的 CEL 进入 Alpha

该[特性](https://github.com/kubernetes/enhancements/issues/3488)为[校验式准入策略](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)引入了 `v1alpha1` API，使准入控制可以通过[通用表达式语言](https://github.com/google/cel-spec)（CEL）表达式进行扩展。目前，自定义策略是通过[准入 Webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)实施的；这种方式虽然灵活，但与进程内的策略执行相比有一些缺点。要使用它，请启用 `ValidatingAdmissionPolicy` 特性门控，并通过 `--runtime-config` 启用 `admissionregistration.k8s.io/v1alpha1` API。

> 💡 **译注**：为什么要把准入策略从 Webhook 挪到进程内？Webhook 是一次真实的网络往返——apiserver 发出请求、等待外部服务、超时还要重试或失败放行，这条链路上任何抖动都会直接放大成 API 延迟，而且要由**你自己**保证那个服务的高可用。CEL 策略则编译进 apiserver 本地执行，没有网络跳数、没有额外的运维对象，代价是表达能力被限制在 CEL 的沙箱里（不能访问外部状态）。换句话说，这是一次用「表达力」换「确定性」的交易。

### Pod 调度改进

Kubernetes v1.26 引入了一些相关增强，用于更好地控制调度行为。

#### `PodSchedulingReadiness` 进入 Alpha

该[特性](https://github.com/kubernetes/enhancements/issues/3521)为 Pod API 引入了 `.spec.schedulingGates` 字段，用于[表示该 Pod 是否允许被调度](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)。外部用户或控制器可以用这个字段，按自己的策略与需要把 Pod 拦在调度之外。

#### `NodeInclusionPolicyInPodTopologySpread` 进入 Beta

通过在 `topologySpreadConstraints` 中指定 `nodeInclusionPolicy`，你可以控制在计算 Pod 拓扑分布偏差（skew）时，是否[把污点与容忍度（taints/tolerations）纳入考虑](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)。

## 其他更新

### 转为稳定

本次发布共有 11 项增强转为 Stable：

- [Windows 特权容器支持](https://github.com/kubernetes/enhancements/issues/1981)
- [vSphere in-tree 到 CSI 驱动迁移](https://github.com/kubernetes/enhancements/issues/1491)
- [允许 Kubernetes 在挂载时把 Pod 的 fsgroup 提供给 CSI 驱动](https://github.com/kubernetes/enhancements/issues/2317)
- [Azure File in-tree 到 CSI 驱动迁移](https://github.com/kubernetes/enhancements/issues/1885)
- [不再残留 Pod 的 Job 追踪](https://github.com/kubernetes/enhancements/issues/2307)
- [Service 内部流量策略](https://github.com/kubernetes/enhancements/issues/2086)
- [Kubelet 凭据提供者](https://github.com/kubernetes/enhancements/issues/2133)
- [在 type=LoadBalancer 的 Service 中支持混合协议](https://github.com/kubernetes/enhancements/issues/1435)
- [为动态与静态 IP 分配保留 Service IP 段](https://github.com/kubernetes/enhancements/issues/3070)
- [CPUManager](https://github.com/kubernetes/enhancements/issues/3570)
- [DeviceManager](https://github.com/kubernetes/enhancements/issues/3573)

### 弃用与移除

本次发布有 12 项特性从 Kubernetes 中[弃用或移除](https://kubernetes.io/blog/2022/11/18/upcoming-changes-in-kubernetes-1-26/)：

- [移除 CRI `v1alpha2` API](https://github.com/kubernetes/kubernetes/pull/110618)
- [移除 `v1beta1` 流量控制 API 组](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#flowcontrol-resources-v126)
- [移除 `v2beta2` HorizontalPodAutoscaler API](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#horizontalpodautoscaler-v126)
- [从可用的 in-tree 驱动中移除 GlusterFS 插件](https://github.com/kubernetes/enhancements/issues/3446)
- [移除与日志相关的遗留命令行参数](https://github.com/kubernetes/kubernetes/pull/112120)
- [移除 `kube-proxy` 的 userspace 模式](https://github.com/kubernetes/kubernetes/pull/112133)
- [移除 in-tree 凭据管理代码](https://github.com/kubernetes/kubernetes/pull/112341)
- [移除 in-tree OpenStack 云厂商](https://github.com/kubernetes/enhancements/issues/1489)
- [移除动态 kubelet 配置](https://github.com/kubernetes/kubernetes/pull/112643)
- [弃用不具包容性的 `kubectl` 参数](https://github.com/kubernetes/kubernetes/pull/113116)
- [`kube-apiserver` 命令行参数弃用](https://github.com/kubernetes/kubernetes/pull/38186)
- [`kubectl run` 命令行参数弃用](https://github.com/kubernetes/kubernetes/pull/112261)

### 发布说明

Kubernetes v1.26 发布的完整细节可以在我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.26.md)中找到。

### 可用性

Kubernetes v1.26 可在 [Kubernetes 站点](https://k8s.io/releases/download/)下载。要开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io/) 以容器作为「节点」运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 v1.26。

### 发布团队

Kubernetes 的可能性完全来自其社区的支持、投入与辛勤工作。每个发布团队都由敬业的社区志愿者组成，他们共同构建了构成 Kubernetes 发布的那些部件，而这些发布正是你所依赖的。这需要来自社区各个角落的专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.26/release-team.md)，感谢他们为向社区交付一个可靠的 Kubernetes v1.26 所付出的无数小时。

特别要感谢我们的发布负责人 Leonard Pahlke，感谢他成功带领整个发布团队走完整个发布周期：通过持续的支持与对众多细节的关注，他确保我们每个人都能以最好的方式为这次发布做出贡献。

### 用户亮点

- Wortell 在基础设施日常管理上投入的开发者专业能力与时间越来越多。[他们使用 Dapr 降低了所需基础设施相关代码的复杂度与数量，从而把更多时间投入到新特性上](https://www.cncf.io/case-studies/wortell/)。
- Utmost 处理敏感个人数据，需要 SOC 2 Type II 证明、ISO 27001 认证以及零信任网络。[使用 Cilium，他们构建了自动化流水线，让开发者可以创建新策略，支撑每秒 4000 条以上的流量](https://www.cncf.io/case-studies/utmost/)。
- 全球网络安全公司 Ericom 的解决方案依赖超低延迟与数据安全。[借助 Ridge 的托管 Kubernetes 服务，他们通过单一 API 就能部署到全球服务提供商网络](https://www.cncf.io/case-studies/ericom/)。
- 北欧在线银行 Lunar 希望实现季度性的生产集群故障切换测试，为灾难恢复做准备，并需要更好的方式来管理其平台服务。[他们从集中化日志管理系统入手，随后用 Linkerd 连接各集群，完成了所有平台服务的集中化](https://www.cncf.io/case-studies/lunar/)。
- Datadog 在多个云厂商上运行着数十个集群、10000 多个节点与 100000 多个 Pod。[他们采用 Cilium 作为 CNI 与 kube-proxy 的替代，以利用 eBPF 的能力，并为用户在任何云上提供一致的网络体验](https://www.cncf.io/case-studies/datadog/)。
- Insiel 希望更新其软件生产方法，把云原生范式引入软件生产。[他们与 Kiratech、Microsoft Azure 合作的数字化转型项目帮助其培育了云优先的文化](https://www.cncf.io/case-studies/insiel/)。

### 生态更新

- KubeCon + CloudNativeCon Europe 2023 将于 2023 年 4 月 17 日至 21 日在荷兰阿姆斯特丹举行！会议与注册的更多信息见[活动站点](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。
- CloudNativeSecurityCon North America 是一个为期两天的活动，旨在促进云原生安全项目的协作、讨论与知识分享，以及如何最好地利用它们应对安全挑战与机会；活动将于 2023 年 2 月 1 日至 2 日在美国华盛顿州西雅图举行。详见[活动页面](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)。
- CNCF 公布了[2022 年度社区奖获奖者](https://www.cncf.io/announcements/2022/10/28/cloud-native-computing-foundation-reveals-2022-community-awards-winners/)：社区奖旨在表彰那些为推进云原生技术而不懈努力的 CNCF 社区成员。

### 项目活力

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇总了许多与 Kubernetes 及各子项目活力相关的有趣数据点。它涵盖从个人贡献到参与公司数量的方方面面，展示了投入到这个生态演进中的工作的深度与广度。

在 v1.26 发布周期中（[持续 14 周](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.26)，9 月 5 日至 12 月 9 日），我们看到了来自 [976 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.25.0%20-%20v1.26.0&var-metric=contributions)和 [6877 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.25.0%20-%20v1.26.0&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All&var-repo_name=kubernetes%2Fkubernetes)的贡献。

## 即将举行的发布网络研讨会

欢迎参加 Kubernetes v1.26 发布团队的成员于 2023 年 1 月 17 日（星期二）10:00–11:00 EST（15:00–16:00 UTC）举行的网络研讨会，了解本版本的主要特性，以及弃用与移除项，以便规划升级。更多信息与注册请访问[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-v126-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，就是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。

有想向 Kubernetes 社区广播的内容？欢迎在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，或通过以下渠道：

- 在 [Kubernetes Contributors](https://www.kubernetes.dev/) 网站了解更多关于为 Kubernetes 贡献的信息
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 提问（或回答问题）
- [分享](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)你的 Kubernetes 故事
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **升级顺序是硬约束**：先升 containerd 到 1.6.0+，再把节点升到 v1.26；顺序反了 kubelet 不会注册节点，表现为节点一直 NotReady 而日志里是 CRI 握手失败。
- **镜像来源要跟着换**：v1.26 镜像只存在于 `registry.k8s.io`，任何写死 `k8s.gcr.io` 的拉取配置、离线镜像清单、镜像扫描规则都需要同步改，否则拉不到或扫不到。
- **移除项比新增项更值得读**：in-tree GlusterFS 与 OpenStack Cinder、`v1beta1` 流量控制 API、`v2beta2` HPA、kube-proxy 的 userspace 模式、动态 kubelet 配置——这些一旦缺席就是启动即失败，而 Alpha 特性没开只是缺功能。
- **转正清单可以用来安心**：CPUManager、DeviceManager、Windows HostProcess、Service 内部流量策略、混合协议 LoadBalancer 等 11 项转 Stable，意味着相关 API 不会再有不兼容变更。
- **别忘了可观测性上的新入口**：`kubernetes_feature_enabled` 能直接查到每个特性门控是否生效，`ComponentSLIs` 则把健康检查转成可算 SLO 的指标，这两个端点值得先接进监控。

一句话概括：v1.26 是一次「先把地基清干净，再往上加新东西」的发布——真正会咬人的是那 12 项移除，而不是那 16 项 Alpha。
