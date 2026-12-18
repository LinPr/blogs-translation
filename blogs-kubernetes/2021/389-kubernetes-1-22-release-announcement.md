# Kubernetes 1.22：攀上新高

> 原文标题：Kubernetes 1.22: Reaching New Peaks
> 原文链接：https://kubernetes.io/blog/2021/08/04/kubernetes-1-22-release-announcement/
> 发布日期：2021-08-04
> 原文作者：Kubernetes 1.22 Release Team

---

## 核心要点

- Kubernetes 1.22 包含 **53 个增强**：13 个转 stable、24 个进 beta、16 个进入 alpha，另有 3 个特性被废弃，是当时规模最大的一次发布。
- 这是发布节奏从每年 4 次改为 3 次后的**第一个长周期版本**（周期 15 周，4 月 26 日至 8 月 4 日），由 1063 家公司、2054 位贡献者参与。
- Server-side Apply（SSA）正式 GA，成为 API server 上的字段归属与对象合并算法；外部凭据插件（client-go credential plugins）同步转 stable。
- 默认后端存储 etcd 升级到 **3.5.0**，带来结构化日志、内置日志轮转与性能改进。
- 一次性移除 10 类 API 的 beta 版本，涉及 `Ingress`、`IngressClass`、`Lease`、`APIService`、`ValidatingWebhookConfiguration`、`MutatingWebhookConfiguration`、`CustomResourceDefinition`、`TokenReview`、`SubjectAccessReview`、`CertificateSigningRequest`。
- 多个默认安全行为变化以 alpha 引入：kubelet 的 default seccomp profile（默认用 `RuntimeDefault`）、swap 支持、`kubeadm` 控制面以非 root 运行。

## 导读

这是 Kubernetes 1.22 的官方发布公告，按「主题 → 主要变更 → 其他更新 → 社区数据」的结构展开。开篇先交代节奏变更的背景：从一年四版改为一年三版，意味着单版携带的增强更多、每版升级的压力更大。接着逐个说明 1.22 的几个标志性变化——Server-side Apply 转正、凭据插件转正、etcd 3.5、内存 QoS 与 swap、Windows 与 seccomp 的安全默认值，以及 kubeadm 的加固。最后是必须严肃对待的破坏性变更清单与生态动态。想知道「升到 1.22 之前需要改什么」的读者，重点看「主要变更」一节。

---

我们很高兴地宣布 Kubernetes 1.22 发布，这是 2021 年的第二个版本！

本次发布包含 53 个增强：13 个增强已转 stable，24 个增强正在进入 beta，16 个增强正在进入 alpha。此外，3 个特性已被废弃。

今年 4 月，Kubernetes 的发布节奏正式从每年四次变更为每年三次。这是该变更之后的第一个长周期发布。随着 Kubernetes 项目成熟，每个周期的增强数量在增长。这意味着从版本到版本，贡献者社区与 Release Engineering 团队要做更多工作，也可能给终端用户社区带来压力——他们需要跟上包含越来越多特性的新版本。

把发布节奏从每年四次改为三次，平衡了项目的许多方面：贡献与发布如何管理，以及社区规划升级、保持更新的能力。

更多内容可以阅读官方博客文章 [Kubernetes Release Cadence Change: Here's What You Need To Know](https://kubernetes.io/blog/2021/07/20/new-kubernetes-release-cadence/)。

## 主要主题

### Server-side Apply 转正为 GA

[Server-side Apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/) 是一种运行在 Kubernetes API server 上的全新字段归属与对象合并算法。Server-side Apply 帮助用户和控制器通过声明式配置管理资源。它允许用户以声明方式创建和/或修改对象，只需发送他们完整表达的意图。在 beta 停留几个版本之后，Server-side Apply 现在正式可用。

### 外部凭据提供者现在稳定

对 Kubernetes 客户端[凭据插件](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#client-go-credential-plugins)的支持从 1.11 起就处于 beta，随着 Kubernetes 1.22 发布现在转为 stable。GA 特性集包括对提供交互式登录流程的插件的改进支持，以及大量 bug 修复。有意编写插件的人可以参考 [sample-exec-plugin](https://github.com/ankeesler/sample-exec-plugin) 上手。

### etcd 升级到 3.5.0

Kubernetes 的默认后端存储 etcd 有了新版本：3.5.0。新版本在安全性、性能、监控和开发者体验上都有改进。有大量 bug 修复，以及一些关键新特性，比如迁移到结构化日志和内置日志轮转。该版本还附带一份详细的未来路线图，用来实现流量过载的解决方案。完整详细的变更列表可以看 [3.5.0 发布公告](https://etcd.io/blog/2021/announcing-etcd-3.5/)。

> 💡 **译注**：etcd 3.5 对集群运维的意义不止「换个版本」：结构化日志让日志能被稳定解析进采集管道，内置轮转则省掉了外部 logrotate 的依赖——在此之前，etcd 日志被写爆磁盘是生产集群的常见事故之一。另外 3.5 引入了对流量过载问题的路线图，这正是后来 3.6 中「慢请求可能拖垮整个成员」问题的伏笔，升级前值得读一遍 etcd 官方的升级注意事项。

### 内存资源的服务质量（QoS）

最初 Kubernetes 使用 v1 cgroups API。在那个设计里，`Pod` 的 QoS 等级只作用于 CPU 资源（例如 `cpu_shares`）。作为一个 alpha 特性，Kubernetes v1.22 现在可以使用 cgroups v2 API 来控制内存分配与隔离。这个特性旨在改善内存资源出现争用时的负载与节点可用性，并提升容器生命周期的可预测性。

### 节点 swap 支持

每一位系统管理员或 Kubernetes 用户，在搭建和使用 Kubernetes 时都处在同一条船上：禁用 swap。随着 Kubernetes 1.22 发布，alpha 支持已经可用，可以在带 swap 内存的节点上运行。这个变更允许管理员在 Linux 节点上选择启用 swap 配置，把一部分块存储当作额外的虚拟内存。

### Windows 的增强与能力

为了持续支持不断增长的开发者社区，SIG Windows 发布了他们的[开发环境](https://github.com/kubernetes-sigs/sig-windows-dev-tools/)。这些新工具支持多种 CNI provider，并且可以运行在多种平台上。此外还有一种从零开始运行前沿 Windows 特性的新方式：编译 Windows 的 kubelet 与 kube-proxy，然后把它们与其他 Kubernetes 组件的每日构建一起使用。

Windows 节点的 CSI 支持在 1.22 版本转为 GA。在 Kubernetes v1.22 中，Windows 特权容器是一个 alpha 特性。为了允许在 Windows 节点上使用 CSI 存储，[CSIProxy](https://github.com/kubernetes-csi/csi-proxy) 让 CSI node 插件可以作为非特权 pod 部署，通过代理在节点上执行特权存储操作。

### seccomp 的默认配置

kubelet 新增了一个针对默认 seccomp profile 的 alpha 特性，并带有一个新的命令行参数与配置。启用后，这个新特性提供集群范围的 seccomp 默认值，默认使用 `RuntimeDefault` seccomp profile 而非 `Unconfined`。这增强了 Kubernetes 部署的默认安全性。知道工作负载默认更安全之后，安全管理员会睡得更安稳。想了解这个特性的更多内容，请参考官方的 [seccomp 教程](https://kubernetes.io/docs/tutorials/clusters/seccomp/#enable-the-use-of-runtimedefault-as-the-default-seccomp-profile-for-all-workloads)。

### 用 kubeadm 构建更安全的控制面

一个新的 alpha 特性允许以非 root 用户运行 `kubeadm` 控制面组件。这是 `kubeadm` 中呼声很高的一项安全措施。要试用它，你必须启用 `kubeadm` 专属的 `RootlessControlPlane` feature gate。当你使用这个 alpha 特性部署集群时，你的控制面以更低的权限运行。

对于 `kubeadm`，Kubernetes 1.22 还带来了新的 [v1beta3 配置 API](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta3/)。这次迭代增加了一些长期被要求的功能，并废弃了一些现有功能。v1beta3 现在是首选的 API 版本；v1beta2 API 也仍然可用，尚未被废弃。

## 主要变更

### 移除多个已废弃的 beta API

1.22 中移除了一批已废弃的 beta API，改用同名 API 的 GA 版本。所有既有对象仍可通过稳定 API 操作。这次移除包括 `Ingress`、`IngressClass`、`Lease`、`APIService`、`ValidatingWebhookConfiguration`、`MutatingWebhookConfiguration`、`CustomResourceDefinition`、`TokenReview`、`SubjectAccessReview` 和 `CertificateSigningRequest` 这些 API 的 beta 版本。

完整列表请查看[废弃 API 迁移指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-22)，以及博客文章 [Kubernetes API and Feature Removals In 1.22: Here's What You Need To Know](https://blog.k8s.io/2021/07/14/upcoming-changes-in-kubernetes-1-22/)。

### 临时容器（Ephemeral Containers）的 API 变更与改进

用于创建[临时容器](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/)的 API 在 1.22 中发生变化。临时容器特性是 alpha 且默认关闭，新 API 不与尝试使用旧 API 的客户端兼容。

对于稳定特性，kubectl 工具遵循 Kubernetes 的[版本偏差策略](https://kubernetes.io/releases/version-skew-policy/)；然而 kubectl v1.21 及更早版本不支持临时容器的新 API。如果你打算用 `kubectl debug` 创建临时容器，而你的集群运行 Kubernetes v1.22，那么用 kubectl v1.21 或更早版本是做不到的。如果你想在混合集群版本下使用 `kubectl debug`，请把 kubectl 升级到 1.22。

## 其他更新

### 转为 Stable

- [Bound Service Account Token Volumes](https://github.com/kubernetes/enhancements/issues/542)
- [CSI Service Account Token](https://github.com/kubernetes/enhancements/issues/2047)
- [Windows Support for CSI Plugins](https://github.com/kubernetes/enhancements/issues/1122)
- [Warning mechanism for deprecated API use](https://github.com/kubernetes/enhancements/issues/1693)
- [PodDisruptionBudget Eviction](https://github.com/kubernetes/enhancements/issues/85)

### 值得关注的特性的更新

- 引入了一个新的 [PodSecurity admission](https://github.com/kubernetes/enhancements/issues/2579) alpha 特性，旨在替代 PodSecurityPolicy
- [The Memory Manager](https://github.com/kubernetes/enhancements/issues/1769) 进入 beta
- 一个新的 alpha 特性，用于启用 [API Server Tracing](https://github.com/kubernetes/enhancements/issues/647)
- [kubeadm 配置](https://github.com/kubernetes/enhancements/issues/970)格式的新 v1beta3 版本
- 持久卷的[通用数据填充器（Generic data populators）](https://github.com/kubernetes/enhancements/issues/1495)现在以 alpha 提供
- Kubernetes 控制面现在始终使用 [CronJobs v2 控制器](https://github.com/kubernetes/enhancements/issues/19)
- 作为一个 alpha 特性，所有 Kubernetes 节点组件（包括 kubelet、kube-proxy 和容器运行时）都可以[以非 root 用户运行](https://github.com/kubernetes/enhancements/issues/2033)

## 发布说明

你可以在[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.22.md)中查看 1.22 发布的完整细节。

## 版本可用性

Kubernetes 1.22 [可以下载](https://kubernetes.io/releases/download/)，也在 [GitHub 项目](https://github.com/kubernetes/kubernetes/releases/tag/v1.22.0)上。

有不少很好的资源可以帮助你开始使用 Kubernetes。你可以看看 Kubernetes 主站上的[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io) 在本机以 Docker 容器运行一个本地集群。如果你想从零搭建一个集群，可以看看 Kelsey Hightower 的 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way) 教程。

## 发布团队

这次发布得益于一群非常投入的人，他们作为一个团队走到一起，交付技术内容、文档、代码，以及每个 Kubernetes 发布所包含的大量其他组成部分。

衷心感谢发布负责人 Savitha Raghunathan 带领我们走过一个成功的发布周期，也感谢发布团队中的每一个人互相支持、辛勤工作，为社区交付 1.22 版本。

我们也想借这个机会纪念今年早些时候离开我们的团队成员 Peeyush Gupta。Peeyush 积极参与 SIG ContribEx 和 Kubernetes 发布团队，最近担任 1.22 的 Communications lead。他的贡献与付出将继续体现在他帮助建设的社区中。我们创建了一个 [CNCF 纪念页面](https://github.com/cncf/memorials/blob/main/peeyush-gupta.md)，社区可以在那里分享追思与回忆。

## 发布 Logo

在疫情持续、自然灾害频发、倦怠阴影始终存在的情况下，Kubernetes 1.22 包含了 53 个增强。这使它成为迄今为止最大的发布。这一成就之所以可能，完全归功于勤奋而热情的发布团队成员，以及 Kubernetes 生态中了不起的贡献者。发布 logo 提醒我们继续攀登新的里程碑、创造新的纪录。它献给所有发布团队成员、徒步者和观星者！

Logo 由 [Boris Zotkin](https://www.instagram.com/boris.z.man/) 设计。Boris 是 MathWorks 的一名 Mac/Linux 管理员。他享受生活里简单的事物，喜欢与家人共度时光。这位技术娴熟的人总是迎接挑战，也乐于帮助朋友！

## 用户亮点

- 五月，CNCF 迎来了全球 27 个新组织成为这个多元云原生生态的成员。这些新[成员](https://www.cncf.io/announcements/2021/05/05/27-new-members-join-the-cloud-native-computing-foundation/)将参与 CNCF 的活动，包括即将于 2021 年 10 月 12–15 日在洛杉矶举行的 [KubeCon + CloudNativeCon NA](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。
- CNCF 在 [KubeCon + CloudNativeCon EU – Virtual 2021](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 期间向 Spotify 颁发了[顶级最终用户奖（Top End User Award）](https://www.cncf.io/announcements/2021/05/05/cloud-native-computing-foundation-grants-spotify-the-top-end-user-award/)。

## 项目活跃度

[CNCF K8s DevStats 项目](https://k8s.devstats.cncf.io/)汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点。从个人贡献到参与贡献的公司数量都在其中，它展示了演进这个生态所投入努力的深度与广度。

在为期 15 周（4 月 26 日至 8 月 4 日）的 v1.22 发布周期中，我们看到来自 [1063 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.21.0%20-%20now&var-metric=contributions)和 [2054 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.21.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All)的贡献。

## 生态更新

- [KubeCon + CloudNativeCon Europe 2021](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 在五月举行，这是第三个以虚拟形式举办的此类活动。所有演讲[现在都可以点播](https://www.youtube.com/playlist?list=PLj6h78yzYM2MqBm19mRz9SYLsw4kfQBrC)，想补课的人可以去看！
- [春季 LFX 计划](https://www.cncf.io/blog/2021/07/13/spring-term-lfx-program-largest-graduating-class-with-28-successful-cncf-interns)迎来了规模最大的一届毕业班：28 位 CNCF 实习生顺利结业！
- CNCF 在年初[在 Twitch 上推出直播](https://www.cncf.io/blog/2021/06/03/cloud-native-community-goes-live-with-10-shows-on-twitch/)，目标是为世界上任何地方想学习、成长并与 Cloud Native 社区协作的人提供确定的互动媒体体验。

## 活动更新

- [KubeCon + CloudNativeCon North America 2021](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)将于 2021 年 10 月 12–15 日在洛杉矶举行！关于会议和注册的更多信息可以在活动网站上找到。
- [Kubernetes Community Days](https://community.cncf.io/kubernetes-community-days/about-kcd/) 在意大利、英国和华盛顿特区都有即将举办的活动。

## 即将举行的发布网络研讨会

请在 2021 年 10 月 5 日加入 Kubernetes 1.22 发布团队的成员，了解这个版本的主要特性，以及废弃与移除内容，帮助规划升级。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-122-release/)。

## 参与其中

如果你有兴趣为 Kubernetes 社区做贡献，Special Interest Group（SIG）是很好的起点。很多 SIG 可能与你的兴趣契合！如果你有想和社区分享的东西，可以参加每周的社区会议，或者使用以下渠道：

- 在 [Kubernetes Contributors](https://www.kubernetes.dev/) 网站了解如何为 Kubernetes 做贡献。
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **升级前先查 API**：1.22 是典型的「删除型」版本，10 类 API 的 beta 端点直接消失，存量对象不受影响但工具与清单必须改到 v1。用 `kubectl convert` 或废弃 API 告警机制（1.22 同步转 stable）提前摸底是标准做法。
- **节奏变了，升级压力也变了**：每年三次、单周期约 15 周、单版增强更多（53 个），意味着每次升级需要处理的变更更集中，运维窗口应该按「大版本」而不是「补丁」来规划。
- **安全默认值在收紧**：default seccomp profile 用 `RuntimeDefault` 取代 `Unconfined`、`kubeadm` 控制面可非 root、节点组件可非 root——这些仍是 alpha，但方向很明确：默认更安全，代价是需要显式 opt-in 与验证。
- **SSA 转正改变了控制器写法**：GA 之后 API 稳定，可以放心依赖；配合 client-go 的 `Apply` 函数与 apply configurations，控制器的「读取-修改-写回」范式有了明确的替代路径。
- **kubectl 版本偏差要注意**：`kubectl debug` 创建临时容器只支持 1.22+ 的 kubectl，跨版本使用时别只盯着集群版本。
- **一句话概括**：1.22 是「节奏变慢但单版更重、旧 API 彻底退场、安全默认值开始收紧」的分水岭版本。
