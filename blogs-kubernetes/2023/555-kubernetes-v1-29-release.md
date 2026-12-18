# Kubernetes v1.29：Mandala

> 原文标题：Kubernetes v1.29: Mandala
> 原文链接：https://kubernetes.io/blog/2023/12/13/kubernetes-v1-29-release/
> 发布日期：2023-12-13
> 原文作者：Kubernetes v1.29 Release Team

---

## 核心要点

- v1.29「Mandala」是 2023 年最后一个版本，共 **49 项增强**：**11 项**晋级 Stable、**19 项**进入 Beta、**19 项**进入 Alpha。
- **ReadWriteOncePod** 访问模式 GA：同一个 PVC 在整个集群里只允许一个 Pod 读写，把「最多一个写者」从节点粒度收窄到 Pod 粒度。
- **KMS v2** 静态加密 GA，在性能、密钥轮换、健康检查与可观测性上全面改写；KMS v1 的 feature gate 默认关闭，需要显式开启才能继续用。
- CSI 驱动的**节点级卷扩容**终于能携带 Secret（`nodeExpandSecret`）：访问 SAN/NAS 凭证、LUKS 口令这类需要认证的扩容场景不再被挡住。
- 云厂商集成彻底外置：v1.29 默认不再接受任何内置 cloud provider，`--cloud-provider` 只认 `external`，Azure/GCE/vSphere 用户必须迁移到 external CCM，或显式把两个 feature gate 关回去。
- 新增 alpha 包括 kube-proxy 的 **nftables 后端**、用 **ServiceCIDR/IPAddress** 动态扩 Service IP 段、用 `matchLabelKeys` 提升滚动更新时的亲和/反亲和计算精度；同时 `flowcontrol.apiserver.k8s.io/v1beta2` 停止服务。

## 导读

每三个月一次的 Kubernetes 发布公告，读法其实很固定：先看有多少能力毕业，再看有多少东西被删掉。v1.29 的数字是 49 项增强、11 项 Stable，主题「Mandala（曼陀罗）」讲的是社区互联，但真正会让人疼的是移除项——内置云厂商集成在这一版默认关闭，`flowcontrol.apiserver.k8s.io/v1beta2` 直接不再提供。存储侧是这版最密集的战场：ReadWriteOncePod 与 CSI 节点扩容 Secret 双双 GA，卷的「谁能写」和「扩容要不要凭证」两个老问题都有了官方答案。安全侧则是 KMS v2 转正，静态加密的实现从可用走向可运维。读完这篇，你应该能判断自己的集群升级前要改哪几个 flag、删哪几个 manifest。

---

宣布 Kubernetes v1.29 发布：Mandala（The Universe），这是 2023 年的最后一个版本！

与之前的版本一样，Kubernetes v1.29 带来了新的 stable、beta 与 alpha 特性。持续交付高质量的版本，印证了我们开发周期的强度，也印证了社区充满活力的支持。

本次发布包含 49 项增强。其中 11 项晋级 Stable，19 项进入 Beta，19 项进入 Alpha。

## 发布主题与 Logo

Kubernetes v1.29：*Mandala (The Universe)* ✨🌌

与我们一起踏上 Kubernetes v1.29 的宇宙之旅！

本次发布的灵感来自 Mandala 这一美丽的艺术形式——它是宇宙臻于完美的象征。我们这个由约 40 名发布团队成员构成的紧密宇宙，背后有数百位社区贡献者，日复一日地把挑战变成全世界数百万用户的喜悦。

Mandala 主题映照出社区的互联性——一幅由爱好者和专家共同织就的多彩挂毯。每一位贡献者都是其中关键的一块，贡献着自己独特的能量，如同 Mandala 艺术中多样的纹样。Kubernetes 因协作而繁荣，与 Mandala 作品中的和谐彼此呼应。

发布 Logo 由 [Mario Jason Braganza](https://janusworx.com) 制作（基础曼陀罗图案由 [Fibrel Ojalá](https://pixabay.com/users/fibrel-3502541/) 提供），象征着 Kubernetes 项目及其所有人构成的这个小宇宙。

秉承 Mandala 具有转变意味的象征性，Kubernetes v1.29 庆祝我们项目的演进。如同 Kubernetes 宇宙中的星辰，每一位贡献者、用户和支持者都在照亮前路。我们一起，一次一个版本地创造出一个充满可能性的宇宙。

## 在 Kubernetes v1.29 中晋级 Stable 的改进

*以下是 v1.29 发布后变为 stable 的部分改进。*

### ReadWriteOncePod PersistentVolume 访问模式（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）

在 Kubernetes 中，卷[访问模式](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes)是你定义持久存储如何被使用的方式。这些访问模式是 PersistentVolume（PV）和 PersistentVolumeClaim（PVC）spec 的一部分。使用存储时，有几种方式去建模它被使用的方式。例如，像网络文件共享这样的存储系统，可以允许许多用户同时读写数据；另一些场景里，可能允许所有人读但不允许写；对于高度敏感的数据，可能只允许一个用户读写，其他人一概不行。

在 v1.22 之前，Kubernetes 为 PV 和 PVC 提供三种访问模式：

- ReadWriteOnce —— 卷可以被单个节点以读写方式挂载
- ReadOnlyMany —— 卷可以被多个节点以只读方式挂载
- ReadWriteMany —— 卷可以被多个节点以读写方式挂载

ReadWriteOnce 访问模式把卷的访问限制在单个节点上，这意味着同一节点上的多个 Pod 可能同时读写同一个卷。对某些应用来说，这可能是大问题，尤其是那些为了数据安全保证而要求最多只有一个写者的应用。

为解决这个问题，v1.22 为 CSI 卷引入了第四种访问模式 ReadWriteOncePod，当时是 Alpha。如果你创建的 Pod 使用的 PVC 指定了 ReadWriteOncePod 访问模式，Kubernetes 会保证该 Pod 是整个集群中唯一能读或写这个 PVC 的 Pod。在 v1.29 中，这个特性正式可用（Generally Available）。

> 💡 **译注**：为什么要在 ReadWriteOnce 之外再造一个 ReadWriteOncePod？因为「节点级互斥」和「Pod 级互斥」不是一回事：ReadWriteOnce 只保证卷不会被两个节点同时挂载，但同一节点上调度器可以再塞进第二个 Pod，两个进程照样能同时写同一个文件系统。对 SQLite、单写者的日志型存储，这种并发写会直接破坏数据。ReadWriteOncePod 把互斥粒度收到 Pod，代价是扩容、迁移类操作必须先让那个 Pod 释放卷，滚动更新时也会多一次不可调度等待——所以它适合「正确性优先于可用性」的负载，而不是拿来替换所有 RWO 场景。

### CSI 驱动的节点卷扩容 Secret 支持（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）

在 Kubernetes 中，卷扩容操作可能包含在节点上扩容卷，这涉及文件系统 resize。某些 CSI 驱动在节点扩容过程中需要 secret，例如访问 SAN fabric 的凭证，用于以下场景：

- 当 PersistentVolume 表示加密块存储时（例如使用 LUKS），你可能需要提供口令才能扩容设备。
- 出于各种校验需要，CSI 驱动需要在节点扩容时持有与后端存储系统通信的凭证。

为满足这一需求，CSI Node Expand Secret 特性在 Kubernetes v1.25 中引入。它允许 CSI 驱动在 NodeExpandVolumeRequest 中携带一个可选的 secret 字段，从而在底层存储系统的配合下完成节点卷扩容。在 Kubernetes v1.29 中，该特性正式可用。

### KMS v2 静态加密正式可用（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）

在保护 Kubernetes 集群时，首先要考虑的事情之一就是对持久化的 API 数据进行静态加密。KMS 提供了这样一套接口：provider 可以使用存放在外部密钥服务中的密钥来完成加密。在 Kubernetes v1.29 中，KMS v2 成为 stable 特性，在性能、密钥轮换、健康检查与状态、可观测性方面带来了大量改进。这些增强让用户有了一个可靠的方案来加密集群中的所有资源。更多内容可以阅读 [KEP-3299](https://kep.k8s.io/3299)。

推荐使用 KMS v2。KMS v1 的 feature gate 默认已禁用，继续使用需要你显式开启。

## 在 Kubernetes v1.29 中晋级 Beta 的改进

*以下是 v1.29 发布后变为 beta 的部分改进。*

调度器的吞吐量是我们永恒的挑战。QueueingHint 特性为优化重新入队的效率带来了新的可能，可以显著减少无用的调度重试。

### 节点生命周期与污点管理解耦（[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)）

如标题所述，这项改动把执行基于污点的 Pod 驱逐的 `TaintManager` 从 `NodeLifecycleController` 中拆出来，变成两个独立控制器：`NodeLifecycleController` 负责给不健康的节点加污点，`TaintManager` 负责在带 NoExecute 效果的污点节点上删除 Pod。

### 清理遗留的基于 Secret 的 ServiceAccount token（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）

Kubernetes 到 1.22 时已切换到更安全的 ServiceAccount token——有时间限制、并绑定到具体 Pod。1.24 停止自动生成遗留的基于 Secret 的 ServiceAccount token。1.27 开始给仍在使用的、由系统自动生成的 Secret token 打上最后使用日期的标签。

在 v1.29 中，为缩小潜在攻击面，LegacyServiceAccountTokenCleanUp 特性会把长时间未使用（默认 1 年）的遗留自动生成 Secret token 标记为无效，并在标记无效后长时间（默认再 1 年）仍无人使用的情况下自动删除它们。[KEP-2799](https://kep.k8s.io/2799)

## 新的 alpha 特性

### 用 `matchLabelKeys` 定义 Pod 亲和或反亲和（[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)）

有一项增强会以 alpha 形式进入 PodAffinity/PodAntiAffinity，用于提升滚动更新期间计算的准确性。

### kube-proxy 的 nftables 后端（[SIG Network](https://github.com/kubernetes/community/tree/master/sig-network)）

Linux 上 kube-proxy 的默认实现目前基于 iptables。它多年来（从 2001 年的 2.4 内核开始）一直是 Linux 内核中首选的包过滤与处理系统。然而 iptables 那些无法解决的问题催生了它的继任者 nftables。iptables 的开发基本停止，新特性与性能改进主要进入 nftables。

该特性为 kube-proxy 增加了基于 nftables 的新后端，原因是一些 Linux 发行版已经开始弃用并移除 iptables，而 nftables 声称能解决 iptables 的主要性能问题。

### 管理 Service IP 地址段的 API（[SIG Network](https://github.com/kubernetes/community/tree/master/sig-network)）

Service 是对运行在一组 Pod 上的应用进行抽象暴露的方式。Service 可以拥有集群范围的虚拟 IP，从 kube-apiserver 参数中定义的预置 CIDR 里分配。但用户可能希望在不重启 kube-apiserver 的前提下增加、删除或调整已分配给 Service 的 IP 段。

该特性实现了一套新的分配器逻辑，使用两个新的 API 对象：ServiceCIDR 和 IPAddress，让用户可以通过创建新的 ServiceCIDR 动态增加可用的 Service IP 数量。这有助于解决 IP 耗尽或 IP 重新编号之类的问题。

### containerd/kubelet/CRI 支持按 runtime class 拉取镜像（[SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows)）

Kubernetes v1.29 增加了根据使用镜像的 Pod 的 RuntimeClass 来拉取容器镜像的支持。该特性在 v1.29 中默认关闭，feature gate 名为 `RuntimeClassInImageCriApi`。

容器镜像可以是一个 manifest，也可以是一个 index。当被拉取的镜像是 index（image index 持有一组按平台排序的 image manifest）时，容器运行时中的平台匹配逻辑会从 index 中挑出合适的 image manifest。默认情况下，平台匹配逻辑选择与执行镜像拉取的主机相匹配的 manifest。对基于 VM 的容器来说这可能有局限，例如用户想以 Windows Hyper-V 容器这类 VM 形式运行镜像。

按 runtime class 拉取镜像的特性增加了根据指定 runtime class 拉取不同镜像的能力。实现方式是用 (`imageID`, `runtimeClass`) 元组来引用镜像，而不是只用 `imageName` 或 `imageID`。容器运行时可以选择是否支持该特性；如果不支持，kubelet 保留 Kubernetes v1.29 之前的默认行为。

### Windows Pod 的 Pod 资源原地更新（[SIG Windows](https://github.com/kubernetes/community/tree/master/sig-windows)）

作为 alpha 特性，Kubernetes Pod 的 `resources` 可以变得可变，允许用户修改 Pod 的*期望*资源 requests 与 limits 而不必重启 Pod。在 v1.29 中，该特性开始支持 Windows 容器。

## Kubernetes v1.29 的毕业、弃用与移除

### 晋级 Stable

这里列出所有晋级 Stable（也就是*正式可用*）的特性。包括新特性以及从 Alpha 晋级到 Beta 的完整更新列表，见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.29.md)。

本次发布共有 11 项增强晋级 Stable：

- [从 KCCM 的 service controller 中移除瞬态节点谓词](https://kep.k8s.io/3458)
- [为动态与静态分配保留 nodeport 范围](https://kep.k8s.io/3668)
- [API Server 请求的优先级与公平性（APF）](https://kep.k8s.io/1040)
- [KMS v2 改进](https://kep.k8s.io/3299)
- [支持从 Kubernetes API 分页 LIST 查询](https://kep.k8s.io/365)
- [ReadWriteOncePod PersistentVolume 访问模式](https://kep.k8s.io/2485)
- [Kubernetes 组件健康 SLI](https://kep.k8s.io/3466)
- [CRD 校验表达式语言](https://kep.k8s.io/2876)
- [在 CSI PV source 中引入 nodeExpandSecret](https://kep.k8s.io/3107)
- [在 Job status 中跟踪 Ready Pod](https://kep.k8s.io/2879)
- [Kubelet 资源指标端点](https://kep.k8s.io/727)

### 弃用与移除

#### 移除与云厂商的内置（in-tree）集成（[SIG Cloud Provider](https://github.com/kubernetes/community/tree/master/sig-cloud-provider)）

Kubernetes v1.29 默认以*不包含*任何云厂商内置集成的方式运行。如果你此前依赖 in-tree 的云厂商集成（Azure、GCE 或 vSphere），可以选择：

- 启用等价的外部 [cloud controller manager](https://kubernetes.io/docs/concepts/architecture/cloud-controller/) 集成 *（推荐）*
- 通过把相关 feature gate 设为 `false` 来重新启用遗留集成；需要改的 feature gate 是 `DisableCloudProviders` 和 `DisableKubeletCloudCredentialProviders`

启用外部 cloud controller manager 意味着你必须在集群控制面中运行一个合适的 cloud controller manager；同时还需要为 kubelet（在每个相关节点上）以及整个控制面（kube-apiserver 和 kube-controller-manager）设置命令行参数 `--cloud-provider=external`。

关于如何启用和运行外部 cloud controller manager 的更多信息，请阅读 [Cloud Controller Manager 管理](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/)和[把复制的控制面迁移到 Cloud Controller Manager](https://kubernetes.io/docs/tasks/administer-cluster/controller-manager-leader-migration/)。

如果你需要某个遗留 in-tree provider 对应的 cloud controller manager，请看以下链接：

- [Cloud provider AWS](https://github.com/kubernetes/cloud-provider-aws)
- [Cloud provider Azure](https://github.com/kubernetes-sigs/cloud-provider-azure)
- [Cloud provider GCE](https://github.com/kubernetes/cloud-provider-gcp)
- [Cloud provider OpenStack](https://github.com/kubernetes/cloud-provider-openstack)
- [Cloud provider vSphere](https://github.com/kubernetes/cloud-provider-vsphere)

更多细节见 [KEP-2395](https://kep.k8s.io/2395)。

#### 移除 `v1beta2` flow control API group

已弃用的 *flowcontrol.apiserver.k8s.io/v1beta2* 版本的 FlowSchema 和 PriorityLevelConfiguration 在 Kubernetes v1.29 中不再提供。

如果你的 manifest 或客户端软件使用了这个已弃用的 beta API group，应该在升级到 v1.29 之前改掉。细节与建议见[已弃用 API 迁移指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-29)。

#### 弃用 Node 的 `status.nodeInfo.kubeProxyVersion` 字段

Node 对象的 `.status.kubeProxyVersion` 字段现在已弃用，Kubernetes 项目计划在未来的版本中移除它。这个字段并不准确，历史上由 kubelet 维护——而 kubelet 实际上并不知道 kube-proxy 的版本，甚至不知道 kube-proxy 是否在运行。

如果你在客户端软件里用过这个字段，请停用——信息不可靠，字段也已弃用。

#### 遗留的 Linux 包仓库

请注意，2023 年 8 月，遗留包仓库（`apt.kubernetes.io` 和 `yum.kubernetes.io`）被正式弃用，Kubernetes 项目同时宣布社区自有的 Debian 与 RPM 包仓库正式可用，地址为 `https://pkgs.k8s.io`。

这些遗留仓库在 2023 年 9 月被冻结，并将在 2024 年 1 月彻底下线。如果你目前仍依赖它们，**必须**迁移。

*这项弃用与 v1.29 发布没有直接关系。*包括影响范围与应对方式在内的更多细节，请阅读[遗留包仓库弃用公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。

## 发布说明

Kubernetes v1.29 发布的完整细节见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.29.md)。

## 可用性

Kubernetes v1.29 已在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.29.0) 上提供下载。要开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [minikube](https://minikube.sigs.k8s.io/) 运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm) 轻松安装 v1.29。

## 发布团队

Kubernetes 的诞生离不开社区的支持、投入与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们一起构建你赖以使用的 Kubernetes 版本的各个部分。这需要来自社区各个角落的人的专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.29/release-team.md)，感谢他们为社区交付 Kubernetes v1.29 所付出的时间。特别要感谢我们的发布负责人 [Priyanka Saggu](https://github.com/Priyankasaggu11929)，她支持并引导我们走过一个成功的发布周期，确保我们都能以最好的方式做出贡献，也推动我们改进发布流程。

## 项目速度

CNCF K8s DevStats 项目汇总了许多与 Kubernetes 及各子项目开发速度相关的有趣数据，从个人贡献到参与贡献的公司数量都有，展示了整个生态演进所投入努力的深度与广度。

在 v1.29 发布周期中（[共 14 周](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.29)，9 月 6 日至 12 月 13 日），我们收到了来自 [888 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.28.0%20-%20now&var-metric=contributions)和 [1422 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.28.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes&var-country_name=All&var-companies=All)的贡献。

## 生态更新

- KubeCon + CloudNativeCon Europe 2024 将于 **2024 年 3 月 19 – 22 日**在法国巴黎举行！会议信息与注册详见[活动页面](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。

## 即将举行的发布网络研讨会

欢迎在 2023 年 12 月 15 日（周五）太平洋时间上午 11 点（美东时间下午 2 点）参加 Kubernetes v1.29 发布团队的分享，了解本次发布的主要特性，以及有助于规划升级的弃用与移除项。更多信息与注册方式，请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-129-release/)。

### 参与其中

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，或通过下面的渠道发声。感谢你一直以来的反馈与支持。

- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 动态
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的信息

## 总结

- **升级前先确认三件事**：是否还在用 in-tree 云厂商集成（v1.29 默认拒绝启动）、是否有 manifest 引用 `flowcontrol.apiserver.k8s.io/v1beta2`（不再提供）、客户端是否读取 `status.nodeInfo.kubeProxyVersion`（不可靠且已弃用）。
- **存储是这个版本的主角**：ReadWriteOncePod 把「单写者」保证做到 Pod 粒度，CSI 节点扩容 Secret 让带认证的扩容（LUKS、SAN/NAS）成为默认能力，两者都无需 feature gate。
- **KMS v2 是静态加密的推荐形态**：它在密钥轮换、健康检查与可观测性上补齐了 KMS v1 的短板；继续用 v1 需要显式开启被默认关闭的 gate，迁移宜早不宜迟。
- **alpha 里藏着未来两年的基础设施变化**：kube-proxy 的 nftables 后端对应发行版逐步移除 iptables 的现实，ServiceCIDR/IPAddress 则把「Service IP 段扩容要重启 apiserver」这件事变成了历史。
- **数字背后的节奏**：49 项增强、14 周周期、888 家公司与 1422 位个人贡献，说明这一版不是收尾的「小版本」，而是为 2024 年铺路的版本。
