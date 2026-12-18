# Kubernetes 1.21：把力量交给社区

> 原文标题：Kubernetes 1.21: Power to the Community
> 原文链接：https://kubernetes.io/blog/2021/04/08/kubernetes-1-21-release-announcement/
> 发布日期：2021-04-08
> 原文作者：Kubernetes 1.21 Release Team

---

## 核心要点

- Kubernetes 1.21 是 2021 年的第一个版本，共包含 **51 项增强**：13 项转为 stable、16 项进入 beta、20 项进入 alpha、2 项被弃用。
- CronJob（原名 ScheduledJob）自 1.8 起为 beta，在 1.21 转为 stable；group version 变为 `batch/v1`。
- 不可变（immutable）Secret 与 ConfigMap 转为 stable：标记后对象拒绝变更，控制器无需再 watch 变化，兼有扩展性收益。
- IPv4/IPv6 双栈从 alpha 进入 beta 并**默认启用**；Graceful Node Shutdown 进入 beta，kubelet 可通过 systemd 感知关机并优雅终止 Pod。
- 两项弃用：PodSecurityPolicy（计划 1.25 移除）与 Service 的 `topologyKeys` 字段（由 topology-aware hints 取代，alpha）。
- 发布周期 12 周（1 月 11 日至 4 月 8 日），共 999 家公司、1279 名个人贡献者参与。

## 导读

这是 Kubernetes 1.21 的官方发布公告。它先给出 51 项增强的分布，再逐个介绍六个主题级特性：CronJob 转 GA、不可变 Secret/ConfigMap、双栈网络默认开启、节点优雅关机、PV 健康监控，以及构建流程的简化。之后是两项弃用——PSP 和 `topologyKeys`——这两处是升级前必须核对的，尤其 PSP 会直接影响集群的安全基线。公告后半部分是常规栏目：release notes、下载方式、发布团队与 logo、用户案例、项目速度、生态与活动动态。读完之后，你应该能判断 1.21 里哪些改动会落到自己的集群上。

---

我们很高兴地宣布 Kubernetes 1.21 发布，这是我们 2021 年的第一个版本！本次发布包含 51 项增强：13 项增强已转为 stable，16 项增强进入 beta，20 项增强进入 alpha，另有 2 项特性被弃用。

本周期中，发布团队相关流程的归属方式发生了重大转变。我们从「同步」的沟通模式——定期向社区征集输入——转向由社区主动选择（opt-in）为版本贡献特性或博客的模式。这些变化带来了整个社区范围内更多的协作与团队配合，其结果也体现在 Kubernetes 1.21 上：这是近期特性数量最多的一个版本。

## 主要主题

### CronJob 转为 stable！

[CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)（以前叫 ScheduledJob）自 Kubernetes 1.8 起一直是 beta 特性！在 1.21 中，我们终于看到这个被广泛使用的 API 转为 stable。

CronJob 用于执行周期性计划任务，例如备份、报表生成等等。这类任务都应该被配置为无限期重复（例如每天 / 每周 / 每月一次）；你可以定义在该周期内任务应该启动的时间点。

### 不可变的 Secret 与 ConfigMap

[不可变 Secret](https://kubernetes.io/docs/concepts/configuration/secret/#secret-immutable) 和[不可变 ConfigMap](https://kubernetes.io/docs/concepts/configuration/configmap/#configmap-immutable) 为这两种资源类型增加了一个新字段：一旦设置，对这类对象的变更就会被拒绝。Secret 和 ConfigMap 默认是可变的，这对能够消费变更的 Pod 来说是有益的。但对于使用它们的 Pod 而言，如果被推入了错误的配置，变更 Secret 和 ConfigMap 也可能带来问题。

把 Secret 和 ConfigMap 标记为不可变，你就能确保应用配置不会改变。要修改配置，你需要创建一个名字唯一的新 Secret 或 ConfigMap，并部署新的 Pod 来消费该资源。不可变资源在扩展性上也有好处，因为控制器不再需要轮询 API server 来监听变化。

该特性在 Kubernetes 1.21 中转为 stable。

### IPv4/IPv6 双栈支持

IP 地址是一种会被消耗的资源，集群运维人员和管理员必须确保它不会耗尽。尤其是公网 IPv4 地址如今已经稀缺。双栈支持让 Pod 和 Service 获得原生的 IPv6 路由能力，同时在需要时仍可让集群使用 IPv4。双栈集群网络还改善了工作负载可能遇到的某种扩展性限制。

Kubernetes 中的双栈支持意味着 Pod、Service 和节点可以同时获得 IPv4 地址和 IPv6 地址。在 Kubernetes 1.21 中，[双栈网络](https://kubernetes.io/docs/concepts/services-networking/dual-stack/)已从 alpha 进入 beta，并且现在默认启用。

> 💡 **译注**：为什么双栈和「扩展性」有关？大规模集群里每个 Pod 都要占一个 IP，IPv4 地址池很容易成为容量天花板——单集群的 Pod 上限往往先被地址数量卡住，而不是被 CPU 或内存卡住。原生 IPv6 让地址空间不再是瓶颈，同时保留 IPv4 出口，属于「不改代码就能扩」的那类收益。

### 节点优雅关机

[节点优雅关机（Graceful Node Shutdown）](https://kubernetes.io/docs/concepts/architecture/nodes/#graceful-node-shutdown)也在本次发布中进入 beta（并且现在可供多得多的用户使用）！这是一个收益巨大的特性，它让 kubelet 能够感知到节点关机，并优雅地终止调度到该节点上的 Pod。

目前，节点关机时，Pod 不会遵循预期的终止生命周期，也不会被优雅关闭。这会给许多不同类型的工作负载带来问题。今后，kubelet 将能够通过 systemd 检测到即将发生的系统关机，然后通知正在运行的 Pod，让它们尽可能优雅地终止。

### PersistentVolume 健康监控

持久卷（PV）常用于为应用提供本地、基于文件的存储。它们可以有多种用法，帮助用户在不重写存储后端的情况下迁移应用。

Kubernetes 1.21 增加了一个新的 alpha 特性，允许监控 PV 所代表卷的健康状态，并在卷变得不健康时做出相应标记。工作负载可以对该健康状态做出反应，以避免向不健康的卷写入数据或从中读取数据。

### 减少 Kubernetes 构建的维护负担

此前 Kubernetes 维护着多套构建系统。这常常成为新老贡献者遭遇摩擦和复杂性的来源。

在过去的发布周期中，我们投入了大量工作来简化构建流程，并统一到 Go 原生的构建工具上。这应该能让更广泛的社区参与维护，并降低新贡献者的入门门槛。

## 主要变更

### PodSecurityPolicy 弃用

在 Kubernetes 1.21 中，PodSecurityPolicy 被弃用。与所有 Kubernetes 特性弃用一样，PodSecurityPolicy 在接下来的若干个版本中仍将可用且功能完整。PodSecurityPolicy 此前处于 beta 阶段，计划在 Kubernetes 1.25 中移除。

接下来是什么？我们正在开发一种新的内置机制来限制 Pod 权限，工作名为「PSP Replacement Policy」。我们的计划是让这一新机制覆盖 PodSecurityPolicy 的关键用例，同时大幅改善人机工程与可维护性。更多信息请阅读 [PodSecurityPolicy 弃用：过去、现在与未来](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future)。

### TopologyKeys 弃用

Service 的 `topologyKeys` 字段现已被弃用；所有使用该字段的组件特性此前均为 alpha，现在也一并被弃用。

我们用一种实现拓扑感知路由的方式取代了 `topologyKeys`，即 topology-aware hints。拓扑感知提示在 Kubernetes 1.21 中是 alpha 特性。你可以在[拓扑感知提示](https://kubernetes.io/docs/concepts/services-networking/topology-aware-hints/)中读到关于替代特性的更多细节；相关的 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/2433-topology-aware-hints/README.md) 解释了为什么我们要做这个切换。

## 其他更新

### 转为 stable

- [EndpointSlice](https://github.com/kubernetes/enhancements/issues/752)
- [增加 sysctl 支持](https://github.com/kubernetes/enhancements/issues/34)
- [PodDisruptionBudget](https://github.com/kubernetes/enhancements/issues/85)

### 值得关注的特性更新

- [外部 client-go 凭据提供者（credential providers）](https://github.com/kubernetes/enhancements/issues/541) - 1.21 中为 beta
- [结构化日志](https://github.com/kubernetes/enhancements/issues/1602) - 1.22 中进入 beta
- [Job 与 Pod 完成后的 TTL 清理](https://github.com/kubernetes/enhancements/issues/592) - 已进入 beta

## 发行说明

你可以在[发行说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md)中查看 1.21 发布的完整细节。

## 版本获取

Kubernetes 1.21 已可[从 GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.21.0)。入门 Kubernetes 有不少很好的资源。你可以在 Kubernetes 主站上看看[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io) 在本机以 Docker 容器运行一个本地集群。如果你想从零开始搭建集群，可以看看 Kelsey Hightower 的 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way) 教程。

## 发布团队

本次发布离不开一群非常投入的人——在外部世界纷繁复杂的背景下，他们作为一个团队走到了一起。衷心感谢发布负责人 Nabarun Pal，也感谢发布团队中的每一位成员互相支持、如此努力地为社区交付 1.21 版本。

## 发布 Logo

Kubernetes 1.21 的发布 Logo 表现了发布团队的全球化特征：团队成员所在的时区从 UTC+8 一直排到 UTC-8。团队的多样性带来了很多挑战，但团队通过采用更多异步沟通的做法把这些问题都解决了。发布 Logo 中的七边形地球，象征着社区面对挑战时那份坚定的决心。它庆祝的是发布团队在过去 3 个月里精彩的协作——正是这些努力带来了这个乐趣满满的 Kubernetes 版本！

Logo 由 [Aravind Sekar](https://www.behance.net/noblebatman) 设计，他是一位常驻印度的独立设计师。Aravind 帮助 PyCon India 等开源社区完成设计工作。

## 用户动态

- CNCF 在 2021 年初迎来全球 47 家新组织成为会员，以进一步推动云原生技术的发展！这些[新会员](https://www.cncf.io/announcements/2021/02/24/cloud-native-computing-foundation-welcomes-47-new-members-at-the-start-of-2021/)将在即将到来的 2021 KubeCon + CloudNativeCon 活动中加入 CNCF，包括 2021 年 5 月 4 日至 7 日的 [KubeCon + CloudNativeCon EU – Virtual](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，以及 2021 年 10 月 12 日至 15 日在洛杉矶举办的 [KubeCon + CloudNativeCon NA](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。

## 项目活跃度

[CNCF K8s DevStats 项目](https://k8s.devstats.cncf.io/)汇集了许多关于 Kubernetes 及各子项目活跃度的有趣数据点。它涵盖从个人贡献到参与公司数量的各种信息，能很好地说明演进这个生态所投入的努力有多么深、多么广。

在为期 12 周（1 月 11 日至 4 月 8 日）的 v1.21 发布周期中，我们看到了来自 [999 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.20.0%20-%20now&var-metric=contributions)和 [1279 名个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.20.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All)的贡献。

## 生态动态

- 面对日益抬头的种族主义与针对全球亚裔社区的袭击，请阅读 CNCF 总经理 Priyanka Sharma 在 [CNCF 博客](https://www.cncf.io/blog/2021/03/18/statement-from-cncf-general-manager-priyanka-sharma-on-the-unacceptable-attacks-against-aapi-and-asian-communities/)上的声明，它重申了社区对包容性价值观和多样性驱动韧性的承诺。
- 我们现在有了把默认分支从 master 迁移到 main 的流程。在[这里](k8s.dev/rename)了解更多准则。
- CNCF 和 Linux Foundation 宣布推出新的培训课程 [LFS260 – Kubernetes Security Essentials](https://training.linuxfoundation.org/training/kubernetes-security-essentials-lfs260/)。除了传授保护容器化应用与 Kubernetes 平台的一系列最佳实践，这门课程也是为近期上线的[认证 Kubernetes 安全专家](https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/)（CKS）考试做准备的好方式。

## 活动动态

- KubeCon + CloudNativeCon Europe 2021 将于 2021 年 5 月 4 日至 7 日举行！会议详情见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。
- [Kubernetes Community Days](https://kubernetescommunitydays.org/)正在重启！2021 年第二季度将从非洲和班加罗尔开始。

## 即将举行的发布网络研讨会

请在 2021 年 5 月 13 日加入 Kubernetes 1.21 发布团队的成员，了解本次发布中的主要特性，包括 IPv4/IPv6 双栈支持、PersistentVolume 健康监控、不可变的 Secret 与 ConfigMap 等等。在此注册：<https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-121-release/>

## 参与进来

如果你有兴趣为 Kubernetes 社区做贡献，Special Interest Group（SIG）是很好的起点。很多 SIG 可能正好符合你的兴趣！如果你有想和社区分享的内容，可以参加每周的社区会议，或使用以下任一渠道：

- 在 [Kubernetes 贡献者网站](https://www.kubernetes.dev/)了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 分享你的 Kubernetes [故事](https://github.com/cncf/foundation/blob/master/case-study-guidelines.md)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **51 项增强、四个象限都在动。** 13 stable / 16 beta / 20 alpha / 2 deprecated 的组合说明这是一个「收尾与开新同时进行」的版本：CronJob、EndpointSlice、PDB 这类长期 beta 的 API 终于落定，同时双栈、PV 健康监控等新方向继续推进。
- **升级前最该看的是两项弃用。** PSP 在 1.21 只是打标，但 1.25 就会消失；`topologyKeys` 的移除意味着所有拓扑感知路由的配置写法都要换成 topology-aware hints。
- **默认值的变化比新特性更容易出事。** 双栈网络在 1.21 默认启用，Graceful Node Shutdown 进入 beta 后覆盖面大幅扩大——这两个都会改变节点与网络的实际行为，需要在测试集群先验证。
- **不可变对象是低成本的性能收益。** 给 Secret 和 ConfigMap 打上 immutable 之后，控制器不再需要 watch，既减少了 API server 压力，也顺带锁死了配置漂移。
- **流程上的变化值得注意。** 发布团队从「定期向社区征集输入」改为「社区 opt-in 贡献特性与博客」，这是本周期特性数量创近期新高的直接原因，也意味着贡献路径更依赖主动报名。
- 一句话概括：1.21 没有颠覆性变更，但两处弃用加两处默认行为变更，足以让升级成为一次需要读 release notes 的操作。

