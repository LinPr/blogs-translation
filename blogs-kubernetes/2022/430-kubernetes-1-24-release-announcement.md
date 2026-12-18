# Kubernetes 1.24：观星者（Stargazer）

> 原文标题：Kubernetes 1.24: Stargazer
> 原文链接：https://kubernetes.io/blog/2022/05/03/kubernetes-1-24-release-announcement/
> 发布日期：2022-05-03
> 原文作者：Kubernetes 1.24 Release Team

---

## 核心要点

- Kubernetes 1.24 是 2022 年的首个版本，共包含 46 项增强：14 项转为稳定（GA）、15 项进入 beta、13 项进入 alpha，另有 2 项特性被弃用、2 项被移除。
- 最大变化有两个：kubelet 中移除 dockershim（Docker Engine 用户需改用 cri-dockerd 或 containerd / CRI-O），以及**新 beta API 默认不再启用**（已有 beta API 与其新版本仍默认开启）。
- 发布产物首次用 [cosign](https://github.com/sigstore/cosign) 签名，并提供实验性的镜像签名验证能力，这是软件供应链安全的一部分。
- 多项能力转 GA：CSI 卷扩容、存储容量跟踪（CSIStorageCapacity）、Pod Overhead、Indexed Job、Job 的 suspend 字段、Pod 亲和性的 `namespaceSelector`、CSR 有效期等。
- 破坏性变更要注意 CNI 版本：containerd v1.6.0–v1.6.3 在未升级 CNI 插件或未声明 CNI 配置版本时，会出现 "Incompatible CNI versions" 或 "Failed to destroy network for sandbox" 报错，containerd v1.6.4 已修复。
- v1.24 周期持续 17 周（1 月 10 日至 5 月 3 日），共 1029 家公司、1179 位个人贡献者参与。

## 导读

这是 Kubernetes 1.24 的官方发布公告，发布代号 *Stargazer*（观星者）。它按惯例先列出本版本的几条主线——移除 dockershim、beta API 默认关闭、发布产物签名、OpenAPI v3、存储容量与卷扩容转 GA——再讲一个容易被忽略但会直接影响升级的 CNI 版本破坏性变更，最后给出发版数据、发布团队致谢与社区参与方式。如果你只想知道"升级到 1.24 需要改什么"，重点看 Dockershim、Beta APIs Off by Default 和 CNI Version-Related Breaking Change 三节。

---

我们很高兴地宣布 Kubernetes 1.24 发布，这是 2022 年的第一个版本！

本版本包含 46 项增强：14 项增强已转为稳定，15 项增强正转向 beta，13 项增强正进入 alpha。此外，有 2 项特性被弃用，2 项特性被移除。

## 主要主题

### 从 kubelet 中移除 Dockershim

在 v1.20 被弃用之后，dockershim 组件已在 Kubernetes v1.24 中从 kubelet 移除。从 v1.24 起，你需要使用其他[受支持的运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)之一（例如 containerd 或 CRI-O），或者在你依赖 Docker Engine 作为容器运行时的情况下改用 cri-dockerd。关于如何确保集群已为这次移除做好准备，请参阅[这篇指南](https://kubernetes.io/blog/2022/03/31/ready-for-dockershim-removal/)。

### Beta API 默认关闭

[新的 beta API 将不再默认在集群中启用](https://github.com/kubernetes/enhancements/issues/3136)。已有的 beta API 以及已有 beta API 的新版本仍将继续默认启用。

> 💡 **译注**：这一条常被误读成"所有 beta API 都被关了"，其实它只作用于**新**引入的 beta API。原因是：如果新 beta API 默认开启，那么一次集群升级就可能无声无息地打开一堆尚未稳定的接口，集群管理员既没有选择权，也来不及在升级窗口里评估影响。只有把它们默认关掉、由使用者显式开启，beta 阶段的"可能不兼容变更"才真正可控——这也是 Kubernetes 对"默认值即契约"这条原则的一次收紧。

### 签名发布产物

发布产物使用 [cosign](https://github.com/sigstore/cosign) 签名进行[签名](https://github.com/kubernetes/enhancements/issues/3031)，并且对[验证镜像签名](https://kubernetes.io/docs/tasks/administer-cluster/verify-signed-artifacts/)提供了实验性支持。发布产物的签名与验证，是[提升 Kubernetes 发布流程软件供应链安全性](https://github.com/kubernetes/enhancements/issues/3027)工作的一部分。

### OpenAPI v3

Kubernetes 1.24 为以 [OpenAPI v3 格式](https://github.com/kubernetes/enhancements/issues/2896)发布其 API 提供了 beta 支持。

### 存储容量与卷扩容正式可用

[存储容量跟踪](https://github.com/kubernetes/enhancements/issues/1472)支持通过 [CSIStorageCapacity 对象](https://kubernetes.io/docs/concepts/storage/storage-capacity/#api)暴露当前可用的存储容量，并增强了对使用延迟绑定 CSI 卷的 Pod 的调度能力。

[卷扩容](https://github.com/kubernetes/enhancements/issues/284)增加了调整现有持久卷大小的支持。

### NonPreemptingPriority 转为稳定

该特性为 [PriorityClasses 增加了一个新选项](https://github.com/kubernetes/enhancements/issues/902)，可用于开启或关闭 Pod 抢占。

### 存储插件迁移

[把 in-tree 存储插件的内部实现](https://github.com/kubernetes/enhancements/issues/625)迁移为调用 CSI 插件、同时保持原有 API 不变的工作正在进行中。[Azure Disk](https://github.com/kubernetes/enhancements/issues/1490) 与 [OpenStack Cinder](https://github.com/kubernetes/enhancements/issues/1489) 插件均已完成迁移。

### gRPC 探针进入 Beta

在 Kubernetes 1.24 中，[gRPC 探针功能](https://github.com/kubernetes/enhancements/issues/2727)已进入 beta 并默认可用。现在你可以[为 gRPC 应用配置启动、存活与就绪探针](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#configure-probes)，直接在 Kubernetes 中原生完成，无需暴露 HTTP 端点或使用额外的可执行文件。

### Kubelet 凭据提供者进入 Beta

最初在 Kubernetes 1.20 以 Alpha 形式发布的 kubelet [镜像凭据提供者](https://kubernetes.io/docs/tasks/kubelet-credential-provider/kubelet-credential-provider/)支持，现已进入 Beta。这让 kubelet 可以通过 exec 插件动态获取容器镜像仓库的凭据，而不必把凭据存放在节点的文件系统上。

### 上下文日志（Alpha）

Kubernetes 1.24 引入了[上下文日志（contextual logging）](https://github.com/kubernetes/enhancements/issues/3077)，让函数的调用方可以控制日志的各个方面（输出格式、详细程度、附加值和名称）。

### 避免 Service 的 IP 分配冲突

Kubernetes 1.24 引入了一个新的可选开启特性，允许你为 Service 的静态 IP 地址分配**软预留**一段范围。手动启用该特性后，集群会优先从 Service IP 地址池中自动分配，从而降低冲突风险。

Service 的 `ClusterIP` 可以这样分配：

- 动态分配，即集群会在配置的 Service IP 范围内自动挑选一个空闲 IP。
- 静态分配，即用户自行在配置的 Service IP 范围内设置一个 IP。

Service 的 `ClusterIP` 是唯一的；因此，如果试图创建一个 `ClusterIP` 已被占用的 Service，就会返回错误。

### 动态 kubelet 配置从 kubelet 中移除

在被 Kubernetes 1.22 弃用之后，动态 kubelet 配置已从 kubelet 中移除。该特性将在 Kubernetes 1.26 中从 API server 移除。

## CNI 版本相关的破坏性变更

在升级到 Kubernetes 1.24 之前，请确认你正在使用（或升级到）经过测试、能与本版本正常工作的容器运行时。

例如，以下容器运行时正在准备或已经准备好支持 Kubernetes：

- containerd v1.6.4 及更高版本、v1.5.11 及更高版本
- CRI-O 1.24 及更高版本

当 CNI 插件未升级、和/或 CNI 配置文件里未声明 CNI 配置版本时，containerd v1.6.0–v1.6.3 在 Pod 的 CNI 网络建立与拆除上存在服务问题。containerd 团队表示："这些问题已在 containerd v1.6.4 中解决。"

在 containerd v1.6.0–v1.6.3 上，如果你不升级 CNI 插件、和/或不声明 CNI 配置版本，可能遇到以下 "Incompatible CNI versions" 或 "Failed to destroy network for sandbox" 错误状态。

## CSI 快照

*此信息在初次发布后补充。*

[VolumeSnapshot v1beta1 CRD 已被移除](https://github.com/kubernetes/enhancements/issues/177)。Kubernetes 与容器存储接口（CSI）的卷快照与恢复功能——它提供标准化的 API 设计（CRD），并为 CSI 卷驱动增加了 PV 快照/恢复支持——在 v1.20 转为 GA。VolumeSnapshot v1beta1 在 v1.20 被弃用，现在已不受支持。更多信息请参考 [KEP-177: CSI Snapshot](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/177-volume-snapshot#kep-177-csi-snapshot) 以及 [Volume Snapshot GA 博客](https://kubernetes.io/blog/2020/12/10/kubernetes-1.20-volume-snapshot-moves-to-ga/)。

## 其他更新

### 转为稳定的特性

本版本有十四项增强被提升为稳定：

- [容器存储接口（CSI）卷扩容](https://github.com/kubernetes/enhancements/issues/284)
- [Pod Overhead](https://github.com/kubernetes/enhancements/issues/688)：计入与 Pod sandbox 相关、但不属于具体容器的资源。
- [为 PriorityClasses 增加非抢占选项](https://github.com/kubernetes/enhancements/issues/902)
- [存储容量跟踪](https://github.com/kubernetes/enhancements/issues/1472)
- [OpenStack Cinder in-tree 到 CSI 驱动迁移](https://github.com/kubernetes/enhancements/issues/1489)
- [Azure Disk in-tree 到 CSI 驱动迁移](https://github.com/kubernetes/enhancements/issues/1490)
- [高效 Watch 恢复](https://github.com/kubernetes/enhancements/issues/1904)：kube-apiserver 重启后，Watch 可以被高效恢复。
- [Service Type=LoadBalancer 的 Class 字段](https://github.com/kubernetes/enhancements/issues/1959)：引入新的 Service 注解 `service.kubernetes.io/load-balancer-class`，允许同一个集群中存在多个 `type: LoadBalancer` Service 的实现。
- [Indexed Job](https://github.com/kubernetes/enhancements/issues/2214)：为固定完成数量的 Job 的 Pod 增加完成索引（completion index）。
- [为 Jobs API 增加 Suspend 字段](https://github.com/kubernetes/enhancements/issues/2232)：为 Jobs API 增加 suspend 字段，让编排器在创建 Job 时能更好地控制 Pod 何时创建。
- [Pod 亲和性的 NamespaceSelector](https://github.com/kubernetes/enhancements/issues/2249)：为 Pod 亲和/反亲和 spec 增加 `namespaceSelector` 字段。
- [Controller Manager 的 Leader Migration](https://github.com/kubernetes/enhancements/issues/2436)：kube-controller-manager 与 cloud-controller-manager 可以在不停机的情况下，在 HA 控制面中应用新的 controller 与 controller-manager 之间的归属关系。
- [CSR Duration](https://github.com/kubernetes/enhancements/issues/2784)：扩展 CertificateSigningRequest API，允许客户端为签发的证书请求一个特定的有效期。

> 💡 **译注**：原文此处写的是"十四项"，但下面实际只列出 13 条（`CSI Volume Expansion`、`Pod Overhead`、`NonPreemptingPriority`、`Storage Capacity Tracking`、`OpenStack Cinder`、`Azure Disk`、`Efficient Watch Resumption`、`LoadBalancer Class Field`、`Indexed Job`、`Job Suspend`、`Pod Affinity NamespaceSelector`、`Leader Migration`、`CSR Duration`）。译文按原文照录这一数字与列表，不做增删；若要逐项核对，请以官方 CHANGELOG 与 enhancements 仓库为准。

### 重大变更

本版本有两项重大变更：

- [移除 Dockershim](https://github.com/kubernetes/enhancements/issues/2221)
- [Beta API 默认关闭](https://github.com/kubernetes/enhancements/issues/3136)

### 发布说明

完整的 Kubernetes 1.24 发布详情，请查看我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.24.md)。

### 可用性

Kubernetes 1.24 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.24.0) 上下载。要开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io/) 以容器作为"节点"在本地运行 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.24。

### 发布团队

如果没有 Kubernetes 1.24 发布团队中恪尽职守的成员们的共同努力，本次发布不可能实现。这个团队聚在一起，交付了每个 Kubernetes 版本所包含的全部内容，包括代码、文档、发布说明等等。

特别感谢我们的发布负责人 James Laverack 带领我们走过一个成功的发布周期，也感谢所有发布团队成员为 Kubernetes 社区交付 v1.24 所付出的时间与努力。

### 发布主题与 Logo

**Kubernetes 1.24：Stargazer**

Kubernetes 1.24 的主题是 *Stargazer*（观星者）。

一代代人怀着敬畏与好奇仰望星空，从古代的天文学家到建造詹姆斯·韦布空间望远镜的科学家。星辰启发了我们，点亮了我们的想象，并指引我们在艰难的航行中度过漫漫长夜。

在这个版本中，我们向上仰望，看向当社区凝聚在一起时所能抵达的可能。Kubernetes 是全球数百位贡献者与数千位终端用户的作品，他们支撑着服务数百万人的应用。每一个人都是我们天空中的一颗星，帮助我们绘制航向。

发布 Logo 由 [Britnee Laverack](https://www.instagram.com/artsyfie/) 设计，描绘了一台架在星空之下的望远镜，以及[昴宿星团（Pleiades）](https://en.wikipedia.org/wiki/Pleiades)——在神话中常被称为"七姐妹"。数字七对 Kubernetes 项目来说尤其吉祥，它也是对项目最初名字"Project Seven"的致敬。

这个 Kubernetes 版本献给那些会仰望夜空并心生好奇的人——献给所有观星者。✨

### 用户亮点

- 看看领先的零售电商公司 [La Redoute 如何借助 Kubernetes 及其他 CNCF 项目，转型并精简其软件交付生命周期](https://www.cncf.io/case-studies/la-redoute/)——从开发到运维。
- 为了确保任何一次 API 调用变更都不会造成故障，[Salt Security 完全基于 Kubernetes 构建其微服务，服务之间通过 gRPC 通信，并由 Linkerd 保证消息加密](https://www.cncf.io/case-studies/salt-security/)。
- 在从私有云迁移到公有云的过程中，[Allainz Direct 的工程师在短短三个月内重新设计了 CI/CD 流水线，并把 200 条工作流压缩到 10–15 条](https://www.cncf.io/case-studies/allianz/)。
- 看看英国金融科技公司 [Bink 如何用 Linkerd 升级其自研 Kubernetes 发行版，构建出一个可按需扩展、同时能密切监控性能与稳定性的云无关平台](https://www.cncf.io/case-studies/bink/)。
- 荷兰组织 [Stichting Open Nederland](http://www.stichtingopennederland.nl/) 使用 Kubernetes 在一个半月内搭建了一个检测门户，帮助荷兰安全地重新开放活动。[Testing for Entry（Testen voor Toegang）](https://www.testenvoortoegang.org/)平台[借助 Kubernetes 的性能与可扩展性，帮助个人每天预订超过 40 万次 COVID-19 检测](https://www.cncf.io/case-studies/true/)。
- 与 SparkFabrik 合作并借助 Backstage，[Santagostino 创建了开发者平台 Samaritan，用于集中管理服务与文档、管理服务的全生命周期，并简化 Santagostino 开发者的工作](https://www.cncf.io/case-studies/santagostino/)。

### 生态更新

- KubeCon + CloudNativeCon Europe 2022 将于 2022 年 5 月 16 日至 20 日在西班牙瓦伦西亚举行！关于会议与注册的更多信息，请见[活动站点](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。
- 在 [2021 云原生调研](https://www.cncf.io/announcements/2022/02/10/cncf-sees-record-kubernetes-and-container-adoption-in-2021-cloud-native-survey/)中，CNCF 看到了创纪录的 Kubernetes 与容器采用率。可以看看[调研结果](https://www.cncf.io/reports/cncf-annual-survey-2021/)。
- [Linux 基金会](https://www.linuxfoundation.org/)与[云原生计算基金会](https://www.cncf.io/)（CNCF）宣布推出新的[云原生开发者训练营](https://training.linuxfoundation.org/training/cloudnativedev-bootcamp/?utm_source=lftraining&utm_medium=pr&utm_campaign=clouddevbc0322)，为参与者提供设计、构建与部署云原生应用所需的知识与技能。查看[公告](https://www.cncf.io/announcements/2022/03/15/new-cloud-native-developer-bootcamp-provides-a-clear-path-to-cloud-native-careers/)了解更多。

### 项目活跃度

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点，涵盖从个人贡献到参与公司数量的方方面面，也展示了演进这个生态所投入努力的深度与广度。

在 v1.24 发布周期中（[持续 17 周](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.24)，1 月 10 日至 5 月 3 日），我们看到了来自 [1029 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.23.0%20-%20v1.24.0&var-metric=contributions)与 [1179 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.23.0%20-%20v1.24.0&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All&var-repo_name=kubernetes%2Fkubernetes)的贡献。

## 即将举行的发布网络研讨会

欢迎在 2022 年 5 月 24 日（周二）太平洋时间上午 9:45–11:00 加入 Kubernetes 1.24 发布团队的成员，了解本版本的主要特性以及弃用与移除项，帮助规划升级。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/e/mck3kd/)。

## 参与进来

参与 Kubernetes 最简单的方式，就是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发出你的声音，也可以通过以下渠道：

- 在 [Kubernetes Contributors](https://www.kubernetes.dev/) 网站了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 的动态
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **1.24 的升级风险集中在两处**：kubelet 不再内置 dockershim，以及新 beta API 默认关闭。前者影响节点运行时，后者影响那些依赖"装上集群就自动有某个新 beta API"的清单与 operator。
- **CNI 版本是容易被忽略的暗坑**：containerd v1.6.0–v1.6.3 配合未升级的 CNI 插件会直接导致 Pod 网络建立/拆除失败，且报错信息（"Incompatible CNI versions"）指向的是配置而非版本，排查时容易走偏；先用 v1.6.4+ 或声明 CNI 配置版本。
- **存储侧这次是"补齐"而非"新增"**：卷扩容与存储容量跟踪同时转 GA，意味着延迟绑定（late binding）调度与在线扩容都可以按稳定特性来规划，不必再考虑特性门控。
- **供应链安全开始进入发布流程本身**：cosign 签名发布产物、实验性签名验证，配合后续的准入策略（如 Sigstore policy-controller），才能把"验证签名"变成真正的约束。
- **发布数据反映的是协作规模**：17 周、1029 家公司、1179 位贡献者、46 项增强——这也是理解为什么"移除一个 shim"要走 KEP 与多版本弃用周期的背景：每一个改动都要穿过这么大的协作面。
- 一句话概括：1.24 的关键词是"清理与收紧"——清掉历史遗留的 shim，收紧默认开放的 API 面，同时把存储与供应链的基础能力补齐。
