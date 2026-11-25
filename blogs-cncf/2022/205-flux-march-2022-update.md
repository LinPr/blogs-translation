# Flux 2022 年 3 月月报

> 原文标题：Flux March 2022 Update
> 原文链接：https://www.cncf.io/blog/2022/04/07/flux-march-2022-update/
> 发布日期：2022-04-07
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux 0.28 发布，重点是把 Source API 升级到 `v1beta2`，升级需按官方 issue 里的步骤操作，不是无痛升级。
- Flagger 1.19 带来 Gateway API 支持，意味着在 Gateway API 支持的 provider 上都能做原生的渐进式交付（Progressive Delivery）。
- 新增注解 `kustomize.toolkit.fluxcd.io/ssa: merge`，用于 patch CoreDNS 这类集群预装 addon；Bucket source 新增 Azure Blob Storage 原生支持。
- Git 操作在冲突时会自动重试，因此多个集群指向同一个仓库时可以并行 bootstrap。
- Terraform Controller（TF-controller）Q1 达成 45 次发布、v0.9.3 为最稳定版本、测试覆盖率 68.2%、GitHub 211 星，并重构为 Controller/Runner 架构。
- KubeCon / CloudNativeCon Europe 2022 定于 5 月 16–20 日在西班牙 Valencia 举行，Flux 会在会前两周（5 月 2–13 日）办线上 Bug Bash。

## 导读

这是 Flux 项目的月度例行更新，把 3 月发生的事按「Flux 本体 / Flagger / 项目管理 / 安全 / 生态」几块摊开讲。最值得关注的两条技术信息是 Source API 升到 `v1beta2`（附升级指引）和 Flagger 1.19 支持 Gateway API；其余大量篇幅是生态工具（Renovate、VS Code GitOps 扩展、FSA、TF-controller、Weave GitOps）以及 4 月活动与 KubeCon 议程。读完你能判断自己手上的 Flux 版本要不要跟着升、该关注哪些配套工具，以及 4–5 月有哪些场次值得排进日历。

---

随着 Flux 项目族与其社区不断壮大，我们希望每月向大家通报已经落地的东西、可用于集成的新能力，以及你可以参与进来的地方。上一期更新见[这里](https://fluxcd.io/blog/2022/03/february-update/)。

现在是 2022 年 4 月初，让我们一起回顾 3 月发生了什么——内容真的很多！

## Flux 家族的新动态

### Flux 0.28 让 Source API 更成熟

Flux 的最新版本是 0.28。这一版的一大重点是把 Source API 提升到 `v1beta2`。

🤖 要升级并完整享受这些改进，请按[升级说明](https://github.com/fluxcd/flux2/discussions/2567)操作。

这项工作酝酿已久，部分原因是它伴随一次规模不小的重构——我们在[之前的月报](https://fluxcd.io/blog/2021/08/august-2021-update/#controller-refactoring-coming-up)里提过。思路是把可复用的组件与功能抽象进 [fluxcd/pkg 仓库](https://github.com/fluxcd/pkg)。这仍是一项进行中的工作，但我们目前学到的东西已让人很满意，并相信这样能获得更好的测试覆盖率，同时为外部项目提供坚实的地基。

这一版各个层面都有新功能与改进，以下是我们挑出的亮点：

- `GitRepository` source 发出的事件与告警中会带上 Git commit message（前 50 个字符）。
- 提升 Helm 仓库索引与 chart 下载操作的性能。
- 通过提供符合 Kubernetes `kstatus` 约定的显式 status condition，改善 Git、Helm、Bucket 资源的可观测性。
- 新增注解 `kustomize.toolkit.fluxcd.io/ssa: merge`，允许 Flux [patch 集群 addon](https://fluxcd.io/docs/faq/#how-to-patch-coredns-and-other-pre-installed-addons)，例如 CoreDNS。
- Flux Bucket source 新增 [Azure Blob Storage](https://fluxcd.io/docs/components/source/buckets/#azure) 原生支持。
- 支持在多租户集群上用 SOPS 与 [Azure Key Vault](https://fluxcd.io/docs/components/kustomize/kustomization/#azure-key-vault-secret-entry) 解密 secret。
- Git 操作遇到冲突错误时会重试，从而支持多个集群针对同一仓库并行执行 bootstrap。
- 为 `libgit2` 增加新的传输实现以提升可靠性（实验性）。我们在[上一篇博客](https://fluxcd.io/blog/2022/03/flux-puts-the-git-into-gitops/#whats-next-in-git-things)里也写过这件事。

### 最新 Flagger 版本带来 Gateway API 支持

因为这对 Flagger 团队是件大事，我们[已经单独写过一篇博客](https://fluxcd.io/blog/2022/03/flagger-adds-gateway-api-support/)。在最近的 1.19 版本中，Flagger 带来了 Gateway API 支持——这意味着一套原生的渐进式交付，可以在 Kubernetes 内 Gateway API 项目所支持的所有 provider 上使用。务必读一下那篇博客，弄清如何把它接进你现有的环境。

Flux 社区很高兴也很自豪，[Flagger](https://docs.flagger.app/) 是我们把 GitOps 方案推向世界这一努力的一部分。

### Flux「维护者聚焦」项目看板

作为项目，我们一直很看重把 Flux 开发中的优先级说清楚。每周例会定期讨论、让每个人都有发言机会是一种做法，定期更新[路线图](https://fluxcd.io/roadmap/)是另一种，在所有 Flux 渠道发布[月度更新](https://fluxcd.io/tags/monthly-update/)又是一种。

随着 Flux 开发团队壮大、需要在多个 Flux 控制器之间与云厂商团队等协调的工作变多、代码重构的块头也变大，我们现在很高兴用上 GitHub 新的 project board，做了一个[「Maintainer's Focus」页面](https://github.com/orgs/fluxcd/projects/6/views/1)，展示下一个 Flux 版本里被标记关注的事项——如果你想参与 Flux 开发、帮下一个版本做点事，这里也是个不错的入口。

#### 走向 Flux GA

项目管理中我们特别关注 GA，这是自 Flux 重写以来一直追随的大目标。从 [Flux 路线图](https://fluxcd.io/roadmap/)可以看到，我们已经关闭了绝大多数条目；去年我们[也已经宣布](https://fluxcd.io/blog/2021/07/july-2021-update/#from-now-on-flux-apis-will-be-stable)Flux API 从此保持稳定。所以剩下的就是完成其余控制器的重构、补齐文档的某些部分，以及一些整体清理。想要更多细节，或者想帮我们达成这个里程碑，可以[在这里跟进这项工作](https://github.com/orgs/fluxcd/projects/6/views/9)。

### 安全动态

我们[关于 Flux 安全的博客系列](https://fluxcd.io/tags/security/)最新一篇叫[《使用 Pod Security Standard 的 restricted 级别》](https://fluxcd.io/blog/2022/03/security-pod-security-standard-restricted/)。去看看，你会更了解 Kubernetes 的 Pod 安全标准、seccomp，以及我们在 Flux 里如何应用它来保护你。

前面提到的那篇[关于我们与 Git API 紧密集成的博客](https://fluxcd.io/blog/2022/03/flux-puts-the-git-into-gitops/#whats-next-in-git-things)也值得一读，因为里面讨论了集成 sha256 哈希支持的后续计划。

### Flux 生态

Flux 之所以出色，靠的是它的生态——那些能无缝集成的工具与服务，云原生生态本来就是这样运转的。我们在 [Flux Ecosystem 页面](https://fluxcd.io/ecosystem/)上为此庆祝。（如果你的工具或集成还没列上去，欢迎自己添加。）

#### Renovate

先说几个新面孔。第一个是 Renovate，一个开源工具，用来自动化这些事：

- 检测仓库中的依赖（开源仓库与私有/闭源仓库都行）
- 检查依赖是否有更新
- 创建 commit 与 Merge/Pull Request 来更新依赖
- 展示 release notes

我们非常高兴 Renovate 团队加了一个[与 Flux 集成的 manager](https://docs.renovatebot.com/modules/manager/flux/)。

#### GitOps Visual Studio Code 扩展

[Weaveworks GitOps 扩展](https://github.com/weaveworks/vscode-gitops-tools)提供了一种直观的方式来按 GitOps 运维模型管理、排障与操作你的 Kubernetes 环境，加速开发生命周期、简化持续交付流水线。

Weaveworks GitOps 扩展集成了 [Kubernetes Tools](https://marketplace.visualstudio.com/items?itemName=ms-kubernetes-tools.vscode-kubernetes-tools)、[kubectl](https://kubernetes.io/docs/reference/kubectl/overview/) 与 [flux](https://fluxcd.io/)，提供统一而紧耦合的体验。

> Check out: <https://t.co/D72HgDxSPa>[#azure](https://twitter.com/hashtag/azure?src=hash&ref_src=twsrc%5Etfw) [#containerapps](https://twitter.com/hashtag/containerapps?src=hash&ref_src=twsrc%5Etfw)
>
> — Geert Baeke (@GeertBaeke) [March 18, 2022](https://twitter.com/GeertBaeke/status/1504757888123916294?ref_src=twsrc%5Etfw)

🚧 这个扩展仍在积极开发中，目前以 alpha 产品形式提供。

#### Flux Subsystem for Argo

[FSA（又名 Flamingo）](https://github.com/flux-subsystem-argo/flamingo)就是 Flux Subsystem for Argo。它的容器镜像可以作为对应 ArgoCD 版本的直接替换（drop-in replacement），在 ArgoCD 之外同时可视化并管理 Flux 工作负载。

它是怎么工作的？

🚧 该项目目前处于技术预览（technology preview）阶段。

#### Terraform-controller

在最近几期月报里，我们已经报道过 [terraform-controller 的登场](https://fluxcd.io/blog/2022/01/january-update/#community-project-terraform-controller-for-flux)。它是一个[以 GitOps 方式 reconcile Terraform 资源的 Flux 控制器](https://github.com/chanwit/tf-controller)。团队发来一份关于他们第一季度成果的简短汇报：

- TF-controller [v0.9.3](https://github.com/weaveworks/tf-controller/releases/tag/v0.9.3) 被认为是迄今最稳定的版本。
- GitHub 星数达到 200，现在 211。
- 累计已发布 45 个版本。
- 重构成了 Controller/Runner 架构。
- 站在 Flux 这个巨人的肩膀上，我们在 2 个月内实现了多租户特性。
- 我们清空了 Q1 [路线图](https://github.com/weaveworks/tf-controller#roadmap)上的全部条目，测试覆盖率 68.2%。
- 我们开始看到它在公开场合被采用，例如[一位 Helm Controller 用户](https://github.com/fluxcd/helm-controller/issues/448)。
- 我们有了[第一支宣传视频](https://www.linkedin.com/embed/feed/update/urn:li:ugcPost:6913743507681656832)。
- Chanwit Kaewkasi、Piaras Hoban 与 Tom Huang 现在构成了它的核心团队！

#### Weave GitOps Core

Weave GitOps 团队一直很忙，也很想听听你的反馈。如果你还没听说过它，它的 GitHub 上是这么说的：

> [Weave GitOps](https://github.com/weaveworks/weave-gitops) 为把应用持续交付到 Kubernetes 集群提供了高效的 GitOps 工作流。它基于 CNCF Flux，一个领先的 GitOps 引擎。

Flux 社区尤其喜欢最后那句。

[上手](https://docs.gitops.weave.works/docs/getting-started/)非常直接。请接受他们的邀请去给反馈——他们正在基于 Flux 打造一个很好的工具！

## 近期与即将举行的活动

及时让大家了解 Flux 的新特性与新进展、并提供简单方式看到我们的工作在跑、与工程师直接交流，这很重要。

### 近期活动（ICYMI）📺

能有这么大的用户、贡献者与集成者社区，我们深感幸运，也有很多人乐于分享他们的经验。3 月有几场值得单独点出的分享：

- Flux 维护者 Stefan Prodan 在我们的朋友 Tanzu Tuesday：[Mar 15: Tanzu Tuesdays #89: GitOps with Flux on Kubernetes with Stefan Prodan](https://youtu.be/XG2uuAMTJg8)
- Flux 贡献者、VMware Tanzu Advocate Leigh Capili 聊了个很多人心头的主题——安全与调试 💖：[Mar 16: Securing GitOps Debug Access with Flux, Pinniped, Dex, & GitHub – Leigh Capili](https://youtu.be/etbvuV9EjLc)
- Weaveworks 的 DX Engineer Priyanka Pinky 与 Anchore 的 OSS Lead Dan Luhring 深入安全话题：[Mar 24: Security: The Value of SBOMs with Dan Luhring & Priyanka Ravi](https://youtu.be/-3K74I7t7CQ)
- 想听那些在高度监管行业把 GitOps 带给 7000 名开发者的人怎么说？Mae Large、Pinky 与 Russ Palmer 一起回顾了他们的工作：[Mar 30: From Zero to GitOps Heros with Mae Large, Russ Parmer, Priyanka Ravi](https://youtu.be/73kOXNTrNVU)

### 即将举行的活动 📆

很高兴宣布 4 月有一系列活动，来了解更多 Flux 与 GitOps 最佳实践、认识团队、加入社区。

[April 7: GitOps with Flux on AKS with Kingdon Barrett & Jonathan Innis](https://www.meetup.com/GitOps-Community/events/284923617/)

- **Introduction to GitOps & Flux**
  你可能听过 GitOps 这个词——它多少成了个流行词，但它的内涵远不止于此！GitOps 的好处是真实的：更好的安全性、可靠性、速度等等！而开创这一切的项目就是 Flux——一个 CNCF 孵化项目，由 Weaveworks（提出 GitOps 一词的那家公司）开发并随后捐赠。
- **GitOps in Microsoft Azure with Flux**
  为了给 Kubernetes 管理员和应用开发者提供管理配置与应用部署的最新工具，Azure 用 Flux 实现 GitOps。在这场分享中，Microsoft 的 Software Engineer II Jonathan Innis 会现场演示在 Azure Arc enabled Kubernetes 与 Azure Kubernetes Services 中如何启用 CNCF Flux，还会透露一些 Flux 的实现细节。

[April 13: GitOps: Core Concepts & Ways of Structuring Your Repos](https://www.meetup.com/GitOps-Community/events/284956250/)

不管你是 GitOps 新手还是老手，这场分享都适合你！我们会从怎么开始、从哪里开始讲起，然后深入到最常被问的 GitOps 问题之一：仓库该怎么组织！

在这场分享中，Scott 与 Pinky 会过一遍 Flux 的核心概念，包括 Git Sources、Reconciliation、Helm Releases、Kustomization 与 Bootstrapping，帮你建立 GitOps 的思维方式；随后讨论并演示几种仓库组织方式的考量：monorepo、按环境分仓、按团队分仓、按应用分仓。

[April 20: DoK Talks #131: Flux for Helm Users by Scott Rigby](https://www.meetup.com/GitOps-Community/events/284903516/)

欢迎 Helm 用户！CNCF Flux 提供了一种按 GitOps 原则使用 Helm 的一流方式。对你来说，这意味着更好的安全性、可靠性与速度——不用再周末待命，出问题时也不必痛苦地排障或回滚。

Flux 的 Helm Controller 构建在 Kubernetes controller-runtime 之上，是「成熟软件 agent 充分利用 Helm SDK」的一个范例。

Flux 给 Helm 带来的最大补充，是为你的 release 增加了一个结构化声明层，它会按你配置的规则自动 reconcile 到集群：

⭐️ Helm 客户端命令让你以命令式方式做事
⭐️ Flux 的 Helm Custom Resource 让你声明希望 Helm SDK 自动做什么

此外，Scott 还会演示如何用 Helm Chart 运行可靠的有状态工作负载。

[April 27: Reconcile Terraform Resources the GitOps Way with Jose Talavera](https://www.meetup.com/GitOps-Community/events/284947777/)

有些组织高度依赖 Terraform 脚本，因为他们用了多个 provider、围绕这些 provider 建了封装层，甚至可能把应用代码和 Terraform 一起部署。另外，GitOps 出现在每份 IT 路线图里，但遗憾的是 Terraform 并没有简单的方式来 reconcile 自己的资源。这意味着团队常常察觉不到运行环境里突然发生的变更，后果可能很严重。

如果团队能确保「Terraform HCL 代码里定义的，就是一直在运行、一直可用的」，会怎样？Flux 可以持续观察你的 Terraform 资源变更，并与期望状态做 reconcile。你可以安心知道部署始终与期望状态一致。这样就能享受 GitOps 的全部好处：流水线化且安全的部署、更快的上市时间、更多时间专注在应用开发上！

Jose 会深入介绍 TF-controller——一个基于 Flux、以 GitOps 方式 reconcile Terraform 资源的控制器。他会分享 TF-Controller 的诸多好处，并演示一个常见用例的实现。

### Flux Bug Scrub

我们的 Flux Bug Scrub 仍在每周举行，依然是参与 Flux 最好的方式之一。它是友好、欢迎新人的方式，帮你了解如何贡献、以及 Flux 作为一个项目是如何运作的。

接下来的日期是：

- [April 6 at 1pm UTC/ 2pm CET](https://www.meetup.com/GitOps-Community/events/fbhnssydcgbjb/)
- [April 14 at 10am PT / 1pm ET](https://www.meetup.com/GitOps-Community/events/ndjjssydcgbsb/)
- [April 20 at 1pm UTC/ 2pm CET](https://www.meetup.com/GitOps-Community/events/fbhnssydcgbbc/)
- April 28 at 10am PT / 1pm ET

我们对议题很灵活，常常跟着参与者或讲者的兴趣走。想以任何一种身份参加，直接来就行；有问题可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是个跑在 Kubernetes 之外的本地 Git server，用来支持离线开发，方式既真实又简单，且不依赖 GitHub 或其他托管服务。

### KubeCon / CloudNativeCon Europe 2022 即将到来

和云原生领域的其他项目一样，我们正忙着为 [KubeCon / CloudNativeCon Europe 2022](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 做准备，会议将于 2022 年 5 月 16–20 日在西班牙 Valencia 举行（当然也有线上）。

等一切确认后我们会单独发公告，但现在就想让大家知道大概会发生什么，方便你安排日程或与我们协作！

#### The Bug Bash

在 KubeCon 之前，Bug Bash 会在线上进行两周（5 月 2 日周一至 5 月 13 日周五），以最大化开发者参与度。KubeCon 现场会为顶尖贡献者颁奖！

细节确定后会有单独公告。

#### 5 月 16 日（周一）

13:00 – 17:00（Room 2H – Event Center）：Flux 项目会议——我们以一场面向所有 Flux 用户、贡献者、维护者与感兴趣者的线下聚会，开启 Flux 的一系列见面与庆祝活动。这是个互相认识、聊天、了解大家兴趣、甚至开始贡献的机会。（[在此报名](https://linuxfoundation.surveymonkey.com/r/WYGBGPZ)。）现场联系人：Somtochi Onyekwere 与 Scott Rigby。

#### 5 月 17 日（周二）——[GitOpsCon](https://events.linuxfoundation.org/gitopscon-europe/program/schedule/)

大量关于 GitOps 乃至 Flux 的分享，下面是一小部分值得期待的：

- [What is GitOps and How to Get It Right – Dan Garfield (Codefresh); Chris Short (AWS) & Scott Rigby (Weaveworks)](https://sched.co/zrpk)（9:00 – 9:35）
- [Hiding in Plain Sight – How Flux Decrypts Secrets – Somtochi Onyekwere (Weaveworks)](https://sched.co/zrq5)（11:05 – 11:15）
- [Taming the Thundering Gitops Herd with Update Policies – Joaquim Rocha & Iago López Galeiras (Microsoft)](https://sched.co/zrqK)（11:35 – 11:45）
- [GitOps and Progressive Delivery with Flagger, Istio and Flux – Marco Amador (Anova)](https://sched.co/zrqW)（13:20-13:30）
- [Creating A Landlord for Multi-tenant K8s Using Flux, Gatekeeper, Helm, and Friends – Michael Irwin (Docker)](https://sched.co/zrqf)（13:35-14:05）
- [GitOps, A Slightly Realistic Situation on Kubernetes with Flux – Laurent Grangeau (Google) & Ludovic Piot (theGarageBandOfIT)](https://sched.co/zrqi)（14:10 – 14:40）
- [Solving Environment Promotion with Flux – Sam Tavakoli & Adelina Simion (Form3)](https://sched.co/zrql)（14:10 – 14:40）
- [Managing Thousands of Clusters and Their Workloads with Flux – Max Jonas Werner (D2iQ)](https://sched.co/zrqu)（14:55 – 15:25）
- [Crossing the Divide: How GitOps Brought AppDev & Platform Teams Together! – Russ Palmer (State Farm) & Priyanka ‘Pinky’ Ravi (Weaveworks)](https://sched.co/zrqx)（15.30 – 16:00）
- [GitOps Everything!? We Sure Can!, AppsFlyer](https://sched.co/zrr0)（15:30 – 16:00）
- [Lightning Talk: Addressing Log4Shell with Software Supply Chains – Duane DeCapite (VMware)](https://sched.co/ytwg)（18:04 – 18:09）

#### 5 月 18 日（周三）– 5 月 20 日（周五）——[KubeCon](https://kccnceu2022.sched.com/?iframe=no)

这三天我们会待在 Flux 展台（线上与线下都在），过来聊聊吧。我们安排了大量分享、演示，以及充足的时间聊天、互相认识、提问、一起碰出好点子！

此外，这几天的分享、工作坊与场次如下：

- Wed 18: [Flux Security Deep Dive – Stefan Prodan (Weaveworks)](https://sched.co/ytlV)（11:55 – 12:30）
- Wed 18: [Intro to Kubernetes, GitOps, and Observability Hands-On Tutorial – Johee Chung (Microsoft) & Tiffany Wang (Weaveworks)](https://sched.co/ytkj)（11:00 – 12:30）
- Wed 18: [A New Generation of Trusted GitOps for Mixed K8s and Non-K8s End Users – Alexis & Vasu Chandrasekhara (SAP)](https://sched.co/ytmW)（15:25 – 16:00）
- Thu 19: [GitOps to Automate the Setup, Management and Extension a K8s Cluster – Kim Schlesinger (DigitalOcean)](https://sched.co/yto4)（11:00 – 12:30）
- Thu 19: Flux Project Office Hour – Paulo Gomes (Weaveworks)（13:30 – 14:15）
- Fri 20: [Observing Fastly’s Network at Scale Thanks to K8s and the Strimzi Operator – Fernando Crespo & Daniel Caballero, (Fastly)](https://sched.co/ytrM)（11:00 – 11:35）
- Fri 20: [Simplifying Service Mesh Operations with Flux and Flagger – Mitch Connors (Google) & Stefan Prodan (Weaveworks)](https://kccnceu2022.sched.com/#)（14:55 – 15:30）

请注意：以上内容都可能变动，行前请再核对日程。如有疑问或想参与上述任何一项，请在 Slack 上联系 Vanessa Abankwah 或 Daniel Holbach。

非常期待在那里见到你！

## 其他消息

### 写 Flux、讲 Flux 的人

我们很喜欢大家写 Flux、分享经验、写如何把 Flux 与其他软件集成的教程。给我们吱一声，我们就在这一节里挂链接！✍

[Stefan Prodan on Flux, Flagger, and the Operator Pattern Applied to Non-Clustered Resources](https://www.infoq.com/podcasts/flux-flagger-operator-pattern/)

在这期播客里，Wesley Reisz 与 Stefan Prodan 聊了 Flux 与 Flagger——两个构建在 Flux CD 的 GitOps Toolkit 之上的工具。在讨论了 Flux v1 与 v2 的一些架构差异、以及 GitOps toolkit 的部分用例之后，两人聊到 Kubernetes 上的 operator 模式：为什么开发者会选择在 Kubernetes 之上构建 API，以及这个模式如何用于非集群资源。播客最后讨论了 Flux v2 迈向 GA 的工作。

[A deep dive to Canary Deployments with Flagger, NGINX and Linkerd on Kubernetes](https://devopsian.net/posts/kubernetes-canary-deployments/)

Chen 写了一份很好的 Flagger 使用教程，关于 Flagger 本身他是这么说的：

\*Flagger 是一个渐进式交付工具，为 Kubernetes 上的应用自动化发布流程。它能在测量指标并运行一致性测试的同时，逐步把流量切到新版本。

我偏好 flagger 主要有两点：

- 它原生集成：它 watch Deployment 资源，而 Argo 用的是自己的 CRD Rollout
- 它扩展性高且开箱即用：自带负载测试器，可跑简单或复杂的场景\*

[GitOpsify Cloud Infrastructure with Crossplane and Flux](https://itnext.io/gitopsify-cloud-infrastructure-with-crossplane-and-flux-d605d3043452)

看看 Piotr 这篇文章，他深入讲了如何通过 Crossplane 自动化云资源的供给，并与 GitOps 实践结合。读完之后，你会不再用 kubectl 管理资源，而是通过 Git 把这件事交给 Flux。GitOps 赢了！

[CNCF Live Webinar: From Pipelines to Supply Chains: Level up with Supply Chain Choreography](https://www.cncf.io/online-programs/cncf-live-webinar-from-pipelines-to-supply-chains-level-up-with-supply-chain-choreography/)

VMware 的 Cora Iberkleid 与 David Espejo 聊了 Cartographer。他们说：*Kubernetes 生态在 CI/CD 各个阶段都有丰富的方案。Flux、Tekton、kpack、Knative、ArgoCD 等工具各自都推动了向现代化生产路径迈出的一大步。然而，采用这些工具的团队与组织依然被复杂、DIY、雪花式的流水线困扰。挑战可能来自：创建与维护命令式脚本；编排工具之间的信息流；推动可复用性；采纳 GitOps 实践；以及实现恰当的关注点分离。*

### 网站与文档的消息

#### Flux Adopters 致谢

我们很高兴地宣布，以下 Flux 采用者已主动登记到我们的网站上：[Netrics](https://netrics.ch/)、[Syntasso](https://syntasso.io/)、[EmploymentHero](https://employmenthero.com/)、[Anchore](https://anchore.com/) 与 [Giant Swarm](https://giantswarm.io/)。

如果你还没登记，[按这里的说明操作](https://fluxcd.io/adopters/)，或者给我们发个消息，我们会帮你加上。这不仅让我们认识你、欢迎你加入社区，也让团队士气大涨——知道 Flux 在世界哪些地方被使用。

#### 更多文档与网站消息

我们一直在改进文档与网站，下面是最近落地的几件小事。

文档：

- 这是项大工程：Source API 文档被重构得更易用。可以查看 v1beta2 规范下的 [Git Repositories](https://fluxcd.io/docs/components/source/gitrepositories/)、[Buckets](https://fluxcd.io/docs/components/source/buckets/) 与 [Helm Repositories](https://fluxcd.io/docs/components/source/helmrepositories/)。
- [Flux from End-to-End](https://fluxcd.io/docs/flux-e2e/)：这同样是块大工作，描述了数据端到端流经 Flux 的过程。
- [Cheatsheets](https://fluxcd.io/docs/cheatsheets/bootstrap/)：安装时 Flux 控制器的各种配置现在有了一份 [bootstrap cheatsheet](https://fluxcd.io/docs/cheatsheets/bootstrap/)。
- 新增了若干 [FAQ 条目](https://fluxcd.io/docs/faq/)。
- 站点上新增了[资源页](https://fluxcd.io/resources/)。

文档方面，我们正在进行一项[规模更大的导航与信息架构重构](https://github.com/fluxcd/website/pull/845)。这是 CNCF TechDocs 团队[给我们反馈](https://fluxcd.io/blog/2022/01/january-update/#cncf-techdocs-team-assess-flux-docs-and-website)时指出的。随着 Flux 项目不断成长，我们很珍惜这次重组文档、让它尽可能容易被找到的机会。你的反馈很重要——如果能在[这个 PR](https://github.com/fluxcd/website/pull/845) 下留一句你的感受，我们会很乐意听。

最后，博客上我们加了标签云，并在超过一年的文章上加了提示；我们还写了[如何写博客](https://github.com/fluxcd/website/tree/main/content/en/blog#readme)。

非常感谢这些为文档与网站做出贡献的人：Kingdon Barrett、Stefan Prodan、Stacey Potter、Hidde Beydals、Sebastian Bernheim、Ihor Sychevskyi、Colin Humphreys、Filip Sequeira、Jan Lauber、Marcus Noble、Morgan Christiansson、Satish Kumar Kardarkarai Mani、Tom Huang 与 Nguyen Duc Toan。

## Flux 项目事实

我们为已经做成的事感到自豪。这里再重申一些 Flux 的事实——它们算得上我们关于 Flux 的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 Flagger 以金丝雀、功能开关与 A/B 发布的方式部署应用。Flux 也能管理任何 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只需 push 到 Git，剩下的交给 Flux。Flux 通过自动 reconcile 实现应用部署（CD），并借助 Flagger 实现渐进式交付（PD）。Flux 甚至能替你向 Git 反向 push，把容器镜像更新自动化回写到 Git（镜像扫描与 patch）。
3. 🔩 Flux 与你现有的工具协同工作：Flux 支持你的 Git provider（GitHub、GitLab、Bitbucket，甚至可以用 S3 兼容的 bucket 作为 source）、所有主流容器镜像仓库，以及所有 CI 工作流提供方。
4. 🔒 Flux 在设计上考虑安全：Pull 而非 Push、最小权限、遵守 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多内容见我们的安全考量。
5. ☸️ Flux 适用于任何 Kubernetes 与所有常见 Kubernetes 工具链：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），因此能自然地嵌进去。
6. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。借助 Cluster API，多集群基础设施与应用开箱可用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群里的应用、自行拉起新集群，并管理集群的生命周期与集群舰队。
7. 📞 Flux 能告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。一句「git push」，就会在 Slack 与[其他聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常友好、易于合作的社区！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 核心的 controller-runtime，因此任何人都能贡献，功能扩展也非常容易。

## 到此为止

如果你喜欢读到的内容并想参与进来，这里有几个不错的途径：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)（2021-04-07 或 2021-04-13）。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全是 Flux 新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈。
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

期待与你合作。

> 💡 **译注**：文末「即将举行的开发者会议」写的是 2021-04-07 / 2021-04-13，而这篇是 2022 年 3 月月报、正文里的其余活动都在 2022 年 4–5 月。原因是这类月度更新长期复用同一份模板，尾部的固定段落容易残留上一年的链接，作者只更新正文却没回头改结尾。所以读月报时判断时间线，应该以正文里有具体事件描述的日期（meetup、KubeCon）为准，而不是文末的通用引导段落——这也是为什么原文那一句至今仍挂着旧日期，而我没有擅自改成 2022。

## 总结

- **本月唯一需要动手的事是 Source API 升级**：`v1beta2` 涉及 CRD 字段与 status condition 的变化，官方给了单独的升级 discussion；先在小集群验证 `GitRepository`/`Bucket` 资源的 status 是否符合新的 `kstatus` 语义，再推到生产。
- **Flagger 1.19 的 Gateway API 支持改变了渐进式交付的接线方式**：过去金丝雀流量切换依赖 ingress provider 的具体实现，现在可以走 Gateway API 这一层标准，选型时应优先确认目标 provider 的支持情况。
- **`ssa: merge` 注解解决的是「Flux 不接管已存在的 addon 字段」这一长期摩擦**，但它会改变 server-side apply 的冲突行为，用在 CoreDNS 这类系统组件上要评估回滚路径。
- **并行 bootstrap 依赖冲突重试**，这降低了多集群指向同一仓库时的运维成本，但也意味着并发写入同一仓库时可能出现重试风暴，仓库分支策略仍需先设计好。
- **月报里大量篇幅是生态与活动**：Renovate、VS Code 扩展、FSA、TF-controller、Weave GitOps 都还处于 alpha / 技术预览阶段，可以试用，但不要当成生产依赖；TF-controller 虽有 68.2% 覆盖率，仍是社区项目。
- **容易踩的坑**：这类月报的链接和年份偶尔残留旧内容（见译注），按它安排日程前要回官方页面核对。
