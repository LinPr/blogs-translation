# Flux 2022 年 11 月更新

> 原文标题：Flux November 2022 Update
> 原文链接：https://www.cncf.io/blog/2022/12/07/flux-november-2022-update/
> 发布日期：2022-12-07
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux 在 11 月正式成为 CNCF 毕业项目；官方发布了新闻稿，社区在 12 月 7 日与 12 月 8 日（UTC）安排了两场毕业 AMA。
- Flux v0.37 是本月最重要的技术变更：`GitRepository` 的 `gitImplementation` 字段被弃用，Flux 将始终使用 `go-git`，从而支持包括 Azure DevOps、AWS CodeCommit 在内的所有 Git 服务器（这两者此前只能靠 `libgit2`）。
- 同一版本支持用 `flux bootstrap git` 引导 Azure DevOps 与 AWS CodeCommit 仓库、为 `go-git` 支持 Git v2 协议克隆、强制推送 `ImageUpdateAutomation` 仓库，并允许 `flux build kustomization` 以 `--dry-run` 离线渲染。
- v0.37 起开始为定在 2023 年 Q1 的 Bootstrap GA 里程碑固化全部必要变更，官方建议尽快升级并反馈，以便在 GA 之前修掉问题。
- 生态侧：Flagger 1.26 支持 Gateway API `v1beta1`（`v1alpha2` 进入弃用期，6 个月后移除），Flagger 1.25 为 Istio 增加 Canary + 会话亲和性的部署策略；Flamingo 追平 Flux v0.37，TF-controller 发布 AWS Package，Weave GitOps 支持同集群多 Flux 实例。
- 安全侧：官方给出用 OCI artifact 存放 Helm Chart 时的完整性校验做法，Kubernetes 社区的 security-profiles-operator 也新增了 Flux 的 AppArmor profile。

## 导读

这是 Flux 项目 2022 年 11 月的例行月报，本月的主角只有一个：Flux 毕业了。技术上真正需要动手的是 v0.37——`gitImplementation` 字段弃用、统一收敛到 `go-git`，这既扩大了支持的 Git 服务器范围，也让官方只需维护一套 Git 实现，但它同时是升级风险点。其余内容是路线图、Flagger 与生态项目版本、活动与文档更新，可以按需跳读；如果你在用 Flagger 做渐进式交付，Gateway API 从 `v1alpha2` 到 `v1beta1` 的迁移窗口值得单独记一下。

---

随着 Flux 项目家族及其社区不断壮大，我们希望每月向大家通报已经落地的内容、可用于集成的新能力，以及你可以参与的地方。上一期更新见[这里](https://fluxcd.io/blog/2022/11/october-2022-update/)。

现在是 2022 年 12 月初——让我们一起回顾 11 月发生了什么，事情相当多！

## Flux 家族的新动态

### Flux 毕业了

这是一段相当长的旅程，没有社区里每一位的帮助是不可能完成的。我们做到了！Flux 现在正式成为 CNCF 毕业项目。以下是一些你可能想看的报道：

- [CNCF 新闻稿](https://www.cncf.io/announcements/2022/11/30/flux-graduates-from-cncf-incubator/)
- [Flux 博客上的官方公告](https://fluxcd.io/blog/2022/11/flux-is-a-cncf-graduated-project/)
- [Flux Reaches Graduation at the CNCF（weave.works 博客）](https://www.weave.works/blog/flux-reaches-graduation-at-the-cncf)
- [Cloud-nativ: Flux reitet auf der GitOps-Welle zum Graduate-Status der CNCF（heise.de，德语）](https://www.heise.de/news/Cloud-nativ-Flux-reitet-auf-der-GitOps-Welle-zum-Graduate-Status-der-CNCF-7363399.html)
- [Cloud Native Podcast 发布 Flux 毕业专题](https://twitter.com/cloudnativefm/status/1598032539033165825)
- [Business Wire: Flux Graduates in the CNCF](https://www.businesswire.com/news/home/20221130006111/en/Weaveworks%E2%80%99-GitOps-Project-%E2%80%93-Flux-%E2%80%93-Graduates-in-the-Cloud-Native-Computing-Foundation)
- [IT Ops Times: Flux Graduates from the CNCF Incubator](https://www.itopstimes.com/kubernetes/flux-graduates-from-the-cncf-incubator/)

请帮我们把好消息传播出去——这是许多人一直在等待的认可与背书时刻！

同时也请参加我们的 Flux 毕业庆祝 AMA：

- [12 月 7 日 12:00 UTC](https://fluxcd.io/#calendar)，维护者：Daniel、Max、Philip、Sanskar、Stefan、Somtochi
- [12 月 8 日 18:00 UTC](https://fluxcd.io/#calendar)，维护者：Kingdon、Paulo、Somtochi、Soulé

### 下一个 Flux 版本带来统一的 Git 实现

Flux 开发团队持续在创新。最新版本是 [Flux v0.37](https://github.com/fluxcd/flux2/releases/tag/v0.37.0)，和往常一样，我们建议大家升级以获得最佳体验。

最大的变化是：source-controller 与 image-automation-controller 中 `GitRepository` 的 `gitImplementation` 字段现已弃用。Flux 实际上将始终使用 `go-git`。这样一来，所有 Git 服务器都得到支持，包括 Azure DevOps 与 AWS CodeCommit——此前它们只能通过 `libgit2` 支持。这是一项很大的改进，也帮助我们集中精力，让 Flux 在只有一套 Git 实现的情况下也能工作得很好。

下图是这次变更前后的对比：

{{< figure src="/images/posts/cncf/283-flux-november-2022-update/01-git-impl.svg"
    caption="gitImplementation 弃用前后：此前 Azure DevOps 与 AWS CodeCommit 必须切到 libgit2，其余场景默认 go-git；v0.37 之后只有 go-git 一条路径，两类仓库不再需要特殊配置。" >}}

以下是本次发布的功能与改进清单：

- 支持用 `flux bootstrap git` 引导 Azure DevOps 与 AWS CodeCommit 仓库。
- 为 `go-git` Git provider 支持克隆 Git v2 协议（Azure DevOps 与 AWS CodeCommit）。
- 支持强制推送 `ImageUpdateAutomation` 仓库。
- 允许用 `--dry-run` 和 `--kustomization-file ./path/to/local/my-app.yaml` 对 `flux build kustomization` 做试运行。使用这些参数时，来自 Secret 与 ConfigMap 的变量替换会被跳过，也不会建立到集群的连接。
- 对 [kube-prometheus-stack](https://fluxcd.io/flux/guides/monitoring/) 使用带签名的 OCI Helm Chart。

请查看这些新增文档：

- 指南：[AWS CodeCommit bootstrap](https://fluxcd.io/flux/use-cases/aws-codecommit/)
- 指南：[Azure DevOps bootstrap](https://fluxcd.io/flux/use-cases/azure/#flux-installation-for-azure-devops)

💖 非常感谢所有帮助完成此次发布的 Flux 贡献者！

> 💡 **译注**：为什么「两套 Git 实现收敛成一套」值得单独当一个版本的主角？`libgit2` 是 C 库，通过 cgo 绑定进 Go 程序，`go-git` 是纯 Go 实现——两者在协议支持、认证方式、浅克隆行为上长期存在细微差异。只要两条路径并存，同一份 `GitRepository` 在不同 Git 服务器上就可能表现不一致，问题只在特定托管平台出现，测试矩阵被动翻倍。收敛到 `go-git` 的真实代价是补齐协议缺口（比如 Git v2、Azure DevOps 的认证细节），收益是从此「Flux 怎么拉 Git」只有一个答案可查。

### Flux 路线图更新

以下是 [Flux 路线图](https://fluxcd.io/roadmap/)的更新——我们正加速冲向 GA！

从 v0.37 开始，我们着手固化 Bootstrap GA 里程碑（目标 2023 年 Q1）所需的全部变更。该版本应当包含我们从 Git 视角希望在 GA 中交付的所有主要变更。请务必尽快升级并向我们反馈，这样我们能在 GA 发布之前处理掉问题。

下一个版本中即将带来的是 Image Automation Controller 的新特性：`GitShallowClones`。你可以在最近发布的候选版本里先试用。如果有兴趣，可以通过 PR 或 Slack 联系：<https://github.com/fluxcd/image-automation-controller/pull/463>

### 安全动态

想从我们与 OCI 的深度集成中受益，你可能想看看我们最新的博客文章：[如何在用 Flux 调和之前校验以 OCI artifact 存放的 Helm Chart 的完整性](https://fluxcd.io/blog/2022/11/verify-the-integrity-of-the-helm-charts-stored-as-oci-artifacts-before-reconciling-them-with-flux/)。

为了帮你收紧安全，Kubernetes 社区发布了 [security-profiles-operator 项目](https://github.com/kubernetes-sigs/security-profiles-operator)。我们很高兴它现在提供了 [Flux 的 AppArmor profile](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/examples/apparmorprofile-flux-controllers.yaml)。

### Flagger 1.25 与 1.26 跟进最新 Gateway API

[Flagger 1.26.0](https://github.com/fluxcd/flagger/releases/tag/v1.26.0) 带来了对 Kubernetes [Gateway API](https://gateway-api.sigs.k8s.io/) `v1beta1` 的支持。更多细节见 [Gateway API 渐进式交付教程](https://fluxcd.io/flagger/tutorials/gatewayapi-progressive-delivery/)。请注意，从该版本起，Gateway API `v1alpha2` 被视为已弃用，并将在 6 个月后从 Flagger 中移除。

[Flagger 1.25.0](https://github.com/fluxcd/flagger/releases/tag/v1.25.0) 引入了一种新的部署策略，把 Canary 发布与 Istio 的会话亲和性结合起来。教程见[这里](https://fluxcd.io/flagger/tutorials/istio-progressive-delivery/#session-affinity)。此外，它修复了 [#1275](https://github.com/fluxcd/flagger/pull/1275) 引入的、与告警中 metadata 相关的回归问题。

### Flux 生态

#### Flux Subsystem for Argo

团队升级了 [Flux Subsystem for Argo](https://github.com/flux-subsystem-argo/flamingo)（又称 Flamingo），以支持 Flux v0.37，以及 Argo CD v2.5.3、v2.4.17、v2.3.11 和 v2.2.16。

#### Terraform-controller

团队发布了 [Weave TF-controller](https://github.com/weaveworks/tf-controller) v0.13.1，并在此前把它的 Helm chart 更新到 v0.9.3。在这个版本里，团队开始发布 TF-controller 的 AWS Package。AWS Package 是一个 OCI 镜像，内含一组 Terraform 原语模块，你可以开箱即用，通过编写 YAML 来描述并创建 Terraform 资源。更多信息请访问包仓库：<https://github.com/tf-controller/aws-primitive-modules>。

#### Weave GitOps

[GitOps Run](https://docs.gitops.weave.works/docs/gitops-run/overview/) 作为上手 Flux 与 GitOps 的简便方式持续得到增强，现在还包含了对 Flux 资源与核心 Kubernetes 资源的 YAML 校验。面向 Flux 的 Weave GitOps UI 现在支持在同一集群上运行多个 Flux 实例的情况——当存在资源隔离策略时需要这样做——因此你可以在 Flux Runtime 视图里看到所有控制器的健康状况。

在企业版的 Weave GitOps 中，[Pipelines 特性](https://docs.gitops.weave.works/docs/enterprise/pipelines/intro/)现已默认启用，帮助你让应用自动跨越一系列环境晋级；GitOpsTemplates 也在持续增强，成为构建内部开发者平台的通用自助能力。

#### VS Code GitOps 扩展

在[该扩展](https://github.com/weaveworks/vscode-gitops-tools)最新的预发布版中，引入了「Configure GitOps」工作流。它提供了全新的统一界面，用于创建 Source 与 Workload，以及把 Workload 挂到 Source 上。它同时支持 Generic Flux 与 Azure Flux（Arc/AKS）两种集群模式。在 Azure 模式下，`FluxConfig` 资源会被自动创建（如果用户希望保持 Generic 模式兼容性，可以关闭该行为）。目前该特性位于 Extension Marketplace 的预发布通道，支持 `GitRepository` 与 `Kustomization` 资源。

如果你想用一个友好的 UI 来处理每一种 Source 与 Workflow，欢迎试用这个预发布版并给团队反馈！

## 近期与即将举行的活动

把 Flux 的新特性与新进展及时同步给你很重要，我们也希望提供简单的方式让你看到我们的工作在跑、并和工程师直接交流。

### 近期活动（ICYMI）📺

我们很幸运拥有这么大的用户、贡献者与集成者社区，而且有这么多人乐于分享自己的经验。11 月有几场演讲我们想特别推荐。

- [11 月 16 日：使用 VS Code GitOps 扩展实现 Flux 的安全与可扩展](https://youtu.be/Bmh7kKYLIhY)
- [11 月 29 日：WOUG: OCI – Flux 与 Helm Chart 的轻松组合（第二部分）](https://youtu.be/uRiCRTSkPOQ)
- [11 月 30 日：HashiCorp 用户组（卢森堡）：用 Flux 管理你的 Terraform 配置](https://youtu.be/JHmQlSvL0II)

[播放列表：Flux at Prometheus Day, GitOpsCon, & KubeCon North America 2022](https://youtube.com/playlist?list=PLwjBY07V76p4qczDNgH08GQVdzgcwXpdY)

[这个播放列表](https://youtube.com/playlist?list=PLwjBY07V76p4qczDNgH08GQVdzgcwXpdY)汇集了 KubeCon / CloudNativeCon NA 2022（底特律）以及同期举办的 Prometheus Day、GitOpsCon 上所有与 Flux 相关的演讲。我们也在下面列出了单个视频。

#### Prometheus Day North America 2022

- [用 Prometheus 与 Flagger 自动化你的 SLO 校验——Sanskar Jaiswal & Kingdon Patrick Barrett](https://youtu.be/Wgp04xTNqq4)

#### GitOpsCon North America 2022

- [如何用 Terraform 与 Flux 实现（真正的）GitOps——Priyanka Ravi, Weaveworks](https://youtu.be/EXp2xAbII_k)
- [RingCentral 全面采用 GitOps 与最佳实践之路——Ivan Anisimov & Tamao Nakahara](https://youtu.be/h8G3LM9uIHk)
- [用 EMCO 与 GitOps 简化边缘部署——Igor DC & Adarsh Vincent Chittilappilly, Intel](https://youtu.be/cYcmXCJ2tLU)
- [通过 Flux 与 Vault OSS 完成有状态工作负载、PV 与 CSI 快照的完整容灾——Kingdon Barrett](https://youtu.be/jRil9H1NhZI)
- [用 Flux 与 OCI 仓库做 GitOps——Soulé Ba & Scott Rigby, Weaveworks](https://youtu.be/Ums3Q9kMPd8)
- [Flux + 可观测性：Prometheus Operator 与 Pixie 实战——Somtochi Onyekwere, Weaveworks](https://youtu.be/G1Mt4KE4Dao)

#### KubeCon North America 2022

- [Flagger、Linkerd 与 Gateway API：天哪！——Jason Morgan, Buoyant & Sanskar Jaiswal, Weaveworks](https://youtu.be/9Ag45POgnKw)
- [教程：如何用 K8s controller-runtime 写一个 Reconciler！——Scott Rigby、Somtochi Onyekwere、Niki Manoledaki & Soulé Ba, Weaveworks；Amine Hilaly, Amazon Web Services](https://youtu.be/Npvz84HpO3o)
- [Flux 的成熟度、特性与贡献者更新——Kingdon Barrett & Somtochi Onyekwere, Weaveworks](https://youtu.be/PhV5dJtTaDw)

以上是我们很喜欢的另外一些视频与主题——如果我们漏掉了什么有意思的内容，请告诉我们，我们会在下期文章中提及。

### 即将举行的活动 📆

我们很高兴地宣布 12 月还有一系列活动——欢迎收听，了解更多关于 Flux 与 GitOps 最佳实践的内容，认识团队并加入社区。

- [12 月 13 日：用软多租户实现规模化的 Flux 部署](https://www.meetup.com/weave-user-group/events/289768509)

Flux 项目持续活跃开发，GA 路线图中还计划加入 OCI 配置支持。另一个进展是新的 VSCode 扩展，它为 Flux 提供了便捷的界面，有助于减少在编辑器与终端之间来回切换的摩擦，缓解上下文切换给开发者专注力带来的负担。

Flux 维护者 Kingdon Barrett 将演示 Flux 新 OCI 特性的预发布版，以及在它们尚未正式发布期间便捷访问它们的方式，这样你就能提供 Flux 维护者所需的反馈，让这个特性真正成功！

### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依旧是参与 Flux 的最佳方式之一。它是一种友好、欢迎新人的方式，让你更了解如何贡献、以及 Flux 作为项目是如何组织的。

接下来的日期是：

- [2022-12-08 18:00 UTC](https://www.meetup.com/weave-user-group/events/290045754/)
- [2022-12-14 13:00 UTC](https://fluxcd.io/#calendar)
- [2022-12-22 18:00 UTC](https://fluxcd.io/#calendar)

我们对主题很灵活，经常跟随小组或主讲人的兴趣来定。如果你想以任一身份参与，直接来就行；如果有问题，可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个运行在 Kubernetes 之外的本地 Git 服务器，用现实但又简单的方式支持离线开发，而不依赖 GitHub 或其他托管服务。

## 其他动态

### 你的社区团队

[Flux 社区团队](https://github.com/fluxcd/community/blob/main/COMMUNITY.md)这个月很忙。我们收尾了 KubeCon 相关的所有事情，准备了 Flux 毕业公告，并写下了这份总结。

我们很希望得到你的帮助——如果你有兴趣加入这个负责 Flux 社区与传播的小团队，请参加我们的会议并做个自我介绍！

### 写 Flux、讲 Flux 的人

我们很喜欢看到大家写 Flux、分享经验、写如何把 Flux 与其他软件集成的操作指南。跟我们说一声，我们就会从这一节链过去！✍

Josh Carlisle 写了这篇博客文章，作为给云原生新手做决策参考的材料。他说：

> 我得到的结论是，Flux 的上手与引导更简单一些

以及

> 我觉得 Flux 更契合那些对我重要的事情

感谢推荐！

### 网站与文档动态

#### Flux 采用者点名

我们很高兴地宣布，以下 Flux 采用者已经主动登记到我们的网站上：[Amesto Fortytwo](https://amestofortytwo.com/)、[DataGalaxy](https://www.datagalaxy.com/)、[Divistant](https://divistant.com/)、[DKB Deutsche Kreditbank AG](https://dkb.de/)、[Housing Anywhere](https://housinganywhere.com/)、[synyx](https://synyx.de/)。

如果你还没有登记，请[按这里的说明操作](https://fluxcd.io/adopters/)，或者给我们发个消息，我们会帮你加上。这不仅让我们有机会认识你、欢迎你加入社区，也让团队士气大振——知道 Flux 在世界各地被用在哪里。

#### 更多文档与网站消息

我们在持续改进文档与网站——以下是最近落地的几件小事：

- 随着 Flux Legacy 弃用，我们移除了 Flux Legacy 文档，并[重点展示了迁移视频与其他有用内容](https://fluxcd.io/flux/migration/)
- 为了让参与更容易，我们现在在首页展示即将举行的活动
- 采用者 logo 改为横向滚动带展示
- [Flagger 文档](https://fluxcd.io/flagger/)更新到 1.25.0
- 更新了 [AWS CodeCommit 文档](https://fluxcd.io/flux/use-cases/aws-codecommit/)
- 更新了 [Azure 文档](https://fluxcd.io/flux/use-cases/azure/)
- 新增了 [GitOpsCon 演讲视频](https://fluxcd.io/resources/)
- 以及许多其他改进与修复

非常感谢以下为文档与网站做出贡献的同学：Stefan Prodan、Arhell、Vanessa Abankwah、David Harris、Sanskar Jaiswal、Batuhan Apaydın、Max Jonas Werner、André Kesser、Marko Petrovic、Matthieu Dufourneaud、Paul Lockaby、Paulo Gomes、Piotr Sobieszczański、Roberth Strand、Tarun Rajpurohit、husni6、surya。

## Flux 项目事实

我们对我们共同打造的东西感到非常自豪。我们想重申一些关于 Flux 的事实——它们算是我们与 Flux 的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 Flagger 用 Canary、feature flag 和 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只需推送到 Git，剩下的交给 Flux。Flux 通过自动调和实现应用部署（CD），并（借助 Flagger）实现渐进式交付（PD）。Flux 甚至能替你推回 Git——自动把容器镜像更新写回 Git（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协同工作：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以把兼容 S3 的桶当作源）、所有主流容器仓库，以及所有 CI 工作流提供方。
4. 🔒 Flux 在设计时就考虑安全：拉取而非推送、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多内容见我们的安全考量。
5. ☸️ Flux 可用于任何 Kubernetes 与所有常见的 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），因此它能自然地融入。
6. 🤹 Flux 支持多租户（以及「多」一切）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用借助 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同一或其它集群中的应用、自行创建更多集群，并管理包括生命周期与集群舰队在内的集群。
7. 📞 Flux 会告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只需「git push」，就能在 Slack 和[其他聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 毕业项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被归类为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常友好、容易合作的社区！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 核心的 controller-runtime，因此任何人都能贡献，其功能也很容易被扩展。

## 结束语

如果你喜欢读到的东西并想参与进来，这里有几个不错的方式：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2022-12-07 或 2022-12-15。
- 到 [CNCF Slack](https://slack.cncf.io/) 的 `#flux` 频道找我们聊。
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全没接触过 Flux，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈。
- 社交媒体：在 Twitter 上[关注 Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

## 总结

- **本月唯一的结构性变更是 Git 实现收敛**：`gitImplementation` 弃用意味着只剩 `go-git` 一条路径，Azure DevOps 与 AWS CodeCommit 不再需要切换实现；升级时值得先在自己使用的托管 Git 服务上验证一次克隆与认证。
- **GA 前还有一轮集中改动**：v0.37 被官方定位为「Bootstrap GA 所需的 Git 侧变更已基本到位」的版本，因此 2023 年 Q1 之前的反馈窗口很关键，`GitShallowClones` 已在候选版中。
- **Flagger 的 API 迁移有明确期限**：1.26 起 Gateway API `v1beta1` 成为主路径，`v1alpha2` 在 6 个月后移除——用 Flagger 做 Gateway API 渐进式交付的团队应当把这次迁移排进计划。
- **毕业不等于停止演进**：从 Flamingo 追平、TF-controller 的 AWS Package、到 Weave GitOps 支持同集群多 Flux 实例，生态仍在围绕「多租户、多集群、IaC 混合」这几个方向铺开。
- **安全要自己动手的部分没变**：官方提供的是能力（OCI artifact 验签、AppArmor profile、最小权限模型），是否启用仍取决于你的流水线设计。
