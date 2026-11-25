# Flux：2022 年 9 月更新

> 原文标题：Flux: September 2022 Update
> 原文链接：https://www.cncf.io/blog/2022/10/10/flux-september-2022-update/
> 发布日期：2022-10-10
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux v0.34 与 v0.35 在 9 月连发两版，核心是 OCI 支持的全面铺开：可用 `spec.verify` 校验 Cosign 签名（含实验性的 `keyless`，目前只支持 GCP 与 GHCR）、可从 AWS ECR 根路径拉取 chart、可对非 TLS registry 使用 `--insecure`。
- 两个版本的日志格式对齐了 Kubernetes 结构化日志，属于破坏性变更；升级前必须检查日志采集与告警规则。
- Flux Legacy（v1）将于 2022 年 11 月正式归档。官方给出的理由很具体：v1 部分依赖被钉在 EOL 版本上，且所有 Kubernetes 依赖都被锁在 v1.21，而 v1.21 上游已 EOL。
- OCI 支持从讨论、设计到实现花了六个月；官方同时把 Flux 安装清单本身发布成 OCI artifact，位于 `fluxcd/flux-manifests`。
- 生态侧同步推进：Flux Subsystem for Argo 追平 ArgoCD 的版本支持面，Weave GitOps v0.9.6 支持 Flux Provider/Alert 与 `dependsOn` 可视化，tf-controller v0.12.0 支持自定义 backend。
- 两位新成员 Batuhan Apaydın 与 Rashed Kamal 加入 Flux 项目，二人均在 OCI 方向有实际贡献。

## 导读

这是 Flux 项目的月度例行更新（2022 年 9 月号），信息密度很高，本质上是一份「变更清单 + 社区公告」。对在用 Flux 的团队，最需要关注三件事：OCI 能力已从实验走向可用的关键节点、结构化日志带来的破坏性变更、以及 Legacy v1 归档的最后期限。文章后半段是活动与社区动态，可以跳读，但 KubeCon 的 Flux 相关议程对想现场交流的人有用。

---

随着 Flux 项目家族及其社区不断壮大，我们希望每月向大家通报已经落地的内容、可用于集成的新能力，以及你可以参与的地方。上一期更新见[这里](https://fluxcd.io/blog/2022/09/august-2022-update/)。

现在是 2022 年 10 月初——让我们一起回顾 9 月发生了什么，事情相当多！

> 💡 **译注**：为什么 Flux 对 Legacy v1 的退役讲得这么细？因为 GitOps 工具的「声明式期望状态」一旦失效，用户不会立刻发现——集群会停在最后一次成功调和的状态上继续跑，看起来一切正常。所以退役一个版本时，官方必须给出可验证的硬理由（依赖 EOL、Kubernetes 依赖锁在已停止维护的 v1.21），否则用户会倾向于「再拖一个季度」。

## Flux 家族的新动态

### Flux v0.34.0 与 0.35.0 带来 OCI 改进

[Flux v0.35](https://github.com/fluxcd/flux2/releases/tag/v0.35.0) 与 [Flux v0.34](https://github.com/fluxcd/flux2/releases/tag/v0.34.0) 都在 9 月发布。它们带来大量改进，尤其是在 OCI 方面。我们鼓励所有人升级以获得最佳体验。

请注意：存在破坏性变更。Flux 控制器的日志已对齐 Kubernetes 结构化日志。关于新日志结构的更多细节见：[fluxcd/flux2#3051](https://github.com/fluxcd/flux2/issues/3051)。

以下是功能与改进的简要汇总：

- 通过 [OCIRepository.spec.verify](https://fluxcd.io/docs/components/source/ocirepositories/#verification) 校验由 Cosign 签名的 OCI artifact（包括 `keyless`——目前仍是实验性，且只支持 GCP 与 GHCR）。注意这支持上下文登录，但不支持不安全 registry。
- 允许从混合了自签名 TLS 与公共 CA 的 HTTPS 仓库拉取 Helm chart 依赖。
- 允许从存放在 AWS ECR 根路径的 OCI artifact 拉取 Helm chart。
- 允许为不安全的 HTTP Git 服务器执行 bootstrap：`flux bootstrap git --allow-insecure-http --token-auth`。
- 改进对 `ClusterClass`、`GatewayClass`、`StorageClass` 等全局对象的健康检查。
- 控制器与 Flux CLI 现在都用 Go 1.19 构建。
- 允许通过普通 HTTP 从集群内 Docker Registry 拉取 artifact，使用 [`OCIRepository.spec.insecure`](https://fluxcd.io/docs/components/source/ocirepositories/#insecure)。
- 允许为非 TLS 容器 registry 定义 OCI 源：`flux create source oci --insecure`。
- 在云虚拟机上发布 OCI artifact 时启用上下文登录：`flux push artifact --provider=aws|azure|gcp`。
- 在多租户集群上从容器 registry 拉取 OCI artifact 时，优先使用静态凭据而非 OIDC provider。
- 在其它自定义资源（如 `Clusters`、`Gateways`、`Volumes`）之前，用一个专门阶段先调和 Kubernetes 的 Class 类型（`ClusterClass`、`GatewayClass`、`StorageClass` 等）。
- 当存在多个 SOPS provider 时，先运行离线解密方法，避免因 KMS 不可用导致失败。
- 为 notification API 增加 finalizer，以便为已删除资源正确记录调和指标。
- 将 Flux 安装清单作为 OCI artifact 发布到 GitHub 与 DockerHub 容器 registry，路径为 `fluxcd/flux-manifests`。

本月的多数特性都落在这条链路的某一环上：OCI 支持改变了第一环的来源，Class 类型的前置调和改变了最后一环的顺序。

{{< figure src="/images/posts/cncf/257-flux-september-2022-update/01-reconcile.svg"
    caption="Flux 调和链路：source-controller 在拉取 OCI artifact 时用 Cosign 校验签名，kustomize/helm 控制器把期望状态渲染后应用，ClusterClass 等 Class 类型在专门阶段先于引用它们的资源调和。" >}}

关于 OCI 与 Cosign 支持的更多信息，见 [Flux 文档](https://fluxcd.io/docs/cheatsheets/oci-artifacts/#signing-and-verification)。

我们花了六个月来讨论、设计并实现 Flux 中的 OCI 支持。非常感谢所有帮助我们把这件事做到里程碑的 Flux 贡献者！

> 💡 **译注**：为什么「先调和 Class 类型」这一条值得单独拎出来？`ClusterClass`、`GatewayClass`、`StorageClass` 属于「被别的资源引用」的全局对象。如果 Flux 把它们和引用它们的资源放在同一批里并发调和，就会出现竞态：`Cluster` 可能先于 `ClusterClass` 被应用，于是创建失败、下一轮重试、日志里刷出一堆暂时性错误。把 Class 类型拆到一个前置阶段串行处理，本质上是给调和顺序补上一个显式的偏序关系——这不是性能优化，而是正确性问题。

### Flux Legacy（v1）退役计划

感谢这么多人在迁移到最新 Flux 版本，而且常常是与我们一起讨论着做。我们非常感谢大家对 Flux 更强能力的热情。2020 年 10 月，我们把 Flux Legacy 与 Helm operator 置入维护模式（参见 [flux#3320](https://github.com/fluxcd/flux/issues/3320) 与 [helm-operator#546](https://github.com/fluxcd/helm-operator/issues/546)）。当时我们承诺，在所有旧功能集都达到功能对齐后再继续支持六个月，结果我们实际提供了超过一年的延长支持。

我们在 [2021 年 3 月达成功能对齐](https://fluxcd.io/blog/2021/03/march-2021-update/#feature-parity---what-is-this)，并在 [2021 年 7 月宣布 API 稳定](https://fluxcd.io/blog/2021/07/july-2021-update/#from-now-on-flux-apis-will-be-stable)。此后我们为 Flux v2 增加了 OCI 支持以及许多其它现代特性。感谢你们不仅完成了迁移，还把自己加到了最新的 Flux [采用者页面](https://fluxcd.io/adopters/)！我们真的非常感激。你们的努力让 legacy Flux 的支持请求量在过去一年里降到了总量的 5%。

我们将在今年 11 月归档 Flux Legacy。如果你仍需要迁移帮助，还有[免费的迁移工作坊](https://bit.ly/FluxMigrationSurvey)，或者向[这里列出的](https://fluxcd.io/support/#my-employer-needs-additional-help)公司寻求付费支持。

最近促使我们做出该决定的一些因素包括：

- Flux v1 的部分依赖被钉在 EOL 版本上，升级它们必然导致回归问题，或者引发代码库的连锁改动。
- 所有 Kubernetes 依赖都被钉在 v1.21 之内，而该版本在上游已达到生命周期终点。

感谢你与我们同行这段构建 Flux 的旅程。[请给 Flux 点个 star](https://github.com/fluxcd/flux2)！

### Flux 生态

#### Flux Subsystem for Argo

团队很高兴宣布 [Flux Subsystem for Argo（FSA）](https://github.com/flux-subsystem-argo/flamingo)在支持的版本范围上已与 ArgoCD 持平。FSA 现在提供 ArgoCD 支持的全部版本。项目将基于 ArgoCD v2.2 与 v2.3 提供安全更新；对于活跃的 ArgoCD 版本（当前是 v2.4），FSA 将从 v2.4.12 起提供支持。

在 Flux 兼容性方面，FSA 会针对未来每一个 Flux 版本进行测试。

#### Weave GitOps

Weaveworks 刚刚发布了 Weave GitOps 的 [v0.9.6](https://github.com/weaveworks/weave-gitops/releases/tag/v0.9.6)。上个月发布了大量很棒的新特性。首先，它延续了作为功能丰富的 Flux UI 的路线，增加了对 Flux Provider 与 Alert 的支持。点击用户图标就会进入包含这些对象的界面。作为平台运维者，你可以很容易地看清事件被发送到了哪里。

在 kustomization 与 helm release 的详情页上，现在多了一个标签页，可以查看这些对象的依赖关系。`dependsOn` 是 Flux 中一个强大的特性，现在你可以在应用内直观地看到这些依赖。在不久的将来版本中，我们还会让从这些依赖图跳转到相关对象变得更容易。

此外，团队还为我们实时代码环境 `gitops run` 增加了大量改进。现在你可以对一个空文件夹运行该命令，它会生成 `kustomization.yaml` 文件，并在该工作目录与你连接的集群之间建立实时连接。团队正全速推进 run 体验的下一批特性。

##### Terraform Controller

Weave GitOps 团队随着 tf-controller [v0.12.0](https://github.com/weaveworks/tf-controller/releases/tag/v0.12.0) 的发布，继续完善我们的控制器生态。

该版本的显著特性包括：自定义 backend 支持、与 Notification controller 的互操作，以及把人类可读的 plan 输出保存到 `ConfigMap`。全是新东西：

- 为 Terraform 启用自定义 backend
- 支持 `backendConfigsFrom`，从 Secret 指定 backend 配置
- 增加用于指定最大 gRPC 消息大小的参数，默认 4MB
- 为 `tfstate` 管理实现 `force-unlock`
- 修复初始化状态
- 记录事件以支持 Flux notification controller
- 支持为 plan 与 apply 指定 target
- 为 runner pod 增加 node selector、affinity 与 tolerations
- 为 runner pod 增加 volume 与 volumeMounts
- 增加文件映射，把文件从 Secret 映射到 home 或 workspace 目录
- 修复 Plan 提示被进行中消息覆盖的问题
- 支持把人类可读的 plan 输出存到 ConfigMap

更多内容见 Priyanka Ravi 与 Daniel Holbach 的博客文章[《How to GitOps Your Terraform》](https://fluxcd.io/blog/2022/09/how-to-gitops-your-terraform/)。

##### Weave GitOps Enterprise

Weave GitOps Enterprise 在 OSS 功能集之上继续演进，发布了最新的 [v0.9.5](https://docs.gitops.weave.works/docs/enterprise/releases/)。首先，团队新增了一个「添加应用」按钮，同时支持 Kustomization 与 Helm Release。这让把相关 Flux 原语加到目标集群上变得极其简单。

Workspace 也被引入。这让 Weave GitOps Enterprise 上的多租户管理变得非常容易。它构建在 Flux 的租户模型之上，并增加了大量灵活性与能力。例如，你所有 workspace 都可以定义在一个或多个文件中，然后我们有一条简单的 CLI 命令为你生成所有必要的 YAML。这包括诸如策略之类的高级特性，以确保租户内的完全合规。你可以定义用户可以使用哪些仓库，以及应用可以部署到哪些集群。想了解更多，请查看[文档](https://docs.gitops.weave.works/docs/enterprise/multi-tenancy/)。

你现在还可以为 Helm Chart 定义 pipeline 与环境。这能让应用团队看到变更如何依次推开到 dev、staging 与 production 环境，或者你自定义的任何环境。这个方向还会有大量持续投入，敬请期待。

你的工程团队可以跨集群查看应用违反策略的情况。平台运维者可以用策略集在一处定义：这些策略是仅用于审计，还是应当被准入控制器阻断。团队还构建了一个 profile，让你可以用 ELK 技术栈轻松搭出策略仪表盘。平台运维者在为不同集群配置不同参数值的同一条策略时，现在有了更大的灵活性。

#### VS Code GitOps 扩展

该扩展增加了许多很棒的特性，其中最值得注意的是对 OCI 与 Azure 的支持。详情见[生态分类下的近期博客文章](https://fluxcd.io/blog/2022/09/gitops-without-leaving-your-ide/)。

## 近期与即将到来的活动

让你们了解 Flux 的新特性与新进展很重要，我们也希望提供简单方式让你们看到实际演示并与工程师交流。

### 近期活动（错过也别慌）📺

拥有如此庞大的用户、贡献者与集成者社区，并且有这么多人乐意分享自己的经验，我们感到很幸运。9 月有几场分享值得特别一提。

- [CNCF 点播网络研讨会（9 月 15 日）：Flux 借助 OCI 提升安全性与可扩展性](https://www.cncf.io/online-programs/cncf-on-demand-webinar-flux-increased-security-scalability-with-oci/)*Flux 因其高安全性而受到信任，新的 OCI 支持带来了更强的 GitOps 安全性与可扩展性。Max Jonas Werner 介绍了精简仓库结构选项、更好地管理应用破坏性变更等好处。*
- [CNCF 点播网络研讨会（9 月 29 日）：How to GitOps Your Terraform](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-on-demand-webinar-how-to-gitops-your-terraform/) *Priyanka “Pinky” Ravi 一步步带你了解如何用 GitOps 方式管理 Terraform 资源，从供给到强制实施。把 GitOps 带到基础设施与应用资源上，实现混合自动化、状态强制、漂移检测等。*

以下是我们非常喜欢的其它视频与主题列表——如果你觉得我们漏掉了什么有趣内容，请告诉我们，我们会在下一期文章中提到。

### 即将到来的活动 📆

#### KubeCon

我们很高兴宣布将在 10 月的 GitOpsCon 与 KubeCon 上亮相！欢迎到 KubeCon 的 Project Pavilion 现场找我们的展位，完整日程见下（以及我们的 [Flux @ KubeCon 迷你站点](https://bit.ly/flux-kubecon-2022)）。到时见！

##### 10 月 24 日（周一，KubeCon 期间的 Flux 项目会议）

13:00 – 17:00 [Flux 项目会议](https://sched.co/1BaSl)，335 房间，300 层

> 我们会有从入门到进阶的分享与演示，包括但不限于：Flux 基础、Flux 新特性（含 OCI 支持）、VS Code、Terraform Controller、Cosign、Helm 与 Flagger；当然你也可以向维护者提出任何问题。

##### 10 月 25 日（周二，GitOpsCon）

9:45 – 10:15 GitOpsCon：[How to Achieve (Actual) GitOps with Terraform and Flux](https://sched.co/1AR8M)

> Priyanka “Pinky” Ravi（Weaveworks）与 Roberth Stand（Crayon Group）

9:45 – 10:15 GitOpsCon：[Toward Full Adoption of GitOps and Best Practices at RingCentral](https://sched.co/1AR8J)

> Tamao Nakahara（Weaveworks）与 Ivan Anisimov（RingCentral）

11:10 – 11:40 GitOpsCon：[Simplifying Edge Deployments Using EMCO and GitOps](https://sched.co/1AR8V)

> Igor DC 与 Adarsh Vincent Chittilappilly（Intel）

11:40 – 12:10 Prometheus Days：[Automate your SLO validation with Prometheus & Flagger](https://sched.co/1AsMU)

> Sanskar Jaiswal 与 Kingdon Barrett（Weaveworks）

12:00 – 12:10 GitOpsCon：[Why Do We Do This? The Heart of GitOps](https://sched.co/1AR8b)

> Leigh Capili（VMware）

13:10 – 13:20 GitOpsCon：[Green(ing) CI/CD: A Sustainability Journey with GitOps](https://sched.co/1AR8Y)

> Niki Manoledaki（Weaveworks）

13:40 – 14:10 GitOpsCon：[Complete DR of Workloads, PVs and CSI Snapshots via Flux and Vault OSS](https://sched.co/1AR9B)

> Kingdon Barrett（Weaveworks）

14:15 – 14:45 GitOpsCon：[GitOps with Flux and OCI Registries](https://sched.co/1AR8z)

> Soulé Ba 与 Scott Rigby（Weaveworks）

14:15 – 14:45 GitOpsCon：[Pixie + Flux, VSCode, GitOps Observability from Top to Bottom](https://sched.co/1AR8z)

> Somtochi Onyekwere（Weaveworks）

##### 10 月 26 日（周三，KubeCon）

14:30 – 16:00 KubeCon：[Tutorial: So You Want To Develop a Cluster API Provider](https://sched.co/182Ha)

> Anusha Hegde、Winnie Kwon、Sedef Savas（VMware），Richard Case（Weaveworks），
>
> Avishay Traeger（Red Hat）

15:25 – 16:00 KubeCon：[Flagger, Linkerd, And Gateway API: Oh My!](https://sched.co/182Go)

> Jason Morgan（Linkerd）与 Sanskar Jaiswal（Weaveworks）

15:25 – 16:00 KubeCon：[Tutorial: How To Write a Reconciler Using K8s Controller-Runtime!](https://sched.co/182Hg)

> Scott Rigby、Somtochi Onyekwere、Niki Manoledaki、Soulé Ba（Weaveworks），
>
> Amine Hilaly（Amazon Web Services）

##### 10 月 27 日（周四，KubeCon）

11:00 – 11:35 KubeCon：[Learn About Helm And Its Ecosystem](https://sched.co/182Ns)

> Andrew Block、Karena Angell（Red Hat），Matt Farina（SUSE），Scott Rigby（Weaveworks）

##### 10 月 28 日（周五，KubeCon）

11:00 – 12:30 KubeCon：[Flux ContribFest](https://sched.co/182QL)

> 410 B 房间

16:55 – 17:30 KubeCon：[Flux Maturity, Feature, and Contrib Update](https://sched.co/182QX)

> Somtochi Onyekwere 与 Kingdon Barrett（Weaveworks）

#### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依旧是参与 Flux 的最佳途径之一。它友好、欢迎新人，是了解如何贡献以及 Flux 项目如何组织的轻松方式。

接下来的日期是：

- [2022-10-05 12:00 UTC，14:00 CEST](https://www.meetup.com/weave-user-group/events/wvhvvsydcnbhb/)
- [2022-10-19 12:00 UTC，14:00 CEST](https://www.meetup.com/weave-user-group/events/wvhvvsydcnbzb/)
- [2022-10-28 20:55 UTC，16:55 EDT（Flux Bug Scrub，ContribFest 现场场）](https://sched.co/182QL)

我们对主题很灵活，常常跟着小组或分享人的兴趣走。如果你想以任一身份参加，直接来就行；如果有问题，可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个跑在 Kubernetes 之外的本地 Git 服务器，用一种真实但简单、不依赖 GitHub 或其它托管服务的方式支持离线开发。

## 其它消息

### 新的 Flux 项目成员：Batuhan Apaydın 与 Rashed Kamal

我们非常激动地宣布本月新增两位 Flux 项目成员。

Batuhan Apaydın 是 Trendyol 的资深软件工程师，他在 OCI 相关讨论中[提供了不少帮助](https://github.com/fluxcd/community/issues/242)，最近还写了一篇博客解释[如何把 Kyverno 策略作为 OCI artifact 管理](https://fluxcd.io/blog/2022/08/manage-kyverno-policies-as-ocirepositories/)。我们很高兴他能加入社区，后续还有更多 OCI 相关内容和博文在计划中。

Rashed Kamal 是 VMware 的 Staff Engineer，他[也在 9 月加入了我们](https://github.com/fluxcd/community/issues/239)。他的兴趣包括 OCI，并参与了相关 RFC 的贡献。此外他还修复了 Flux 中的若干 issue。感谢这一切，也感谢你成为团队一员！

### 网站与文档动态

#### Flux 采用者点名

我们很高兴宣布以下 Flux 采用者站出来把自己加到了我们的网站上：NovaID。

如果你还没有这么做，请[按这里的说明操作](https://fluxcd.io/adopters/)，或者给我们留言，我们会帮你添加。这不仅让我们能认识你、欢迎你加入社区，也让团队士气大振——知道 Flux 在世界各地被用在哪里。

#### 更多文档与网站消息

我们在持续改进文档与网站——以下是最近落地的一些小事：

- 简化了网站的构建流程。我们又用上了非常新的 Docsy 主题版本！
- 我们的 [Bootstrap Cheatsheet](https://fluxcd.io/docs/cheatsheets/bootstrap/) 现在包含如何为第三方控制器启用通知的说明。
- [Flux 端到端文档](https://fluxcd.io/flux/flux-e2e/)已更新以反映近期变更。
- 我们为 [Flux 资源页面](https://fluxcd.io/resources/)增加了大量新视频。
- 全站与文档的许多小改进与修复。

非常感谢这些为文档与网站做出贡献的人：Stefan Prodan、Kingdon Barrett、Arhell、Paulo Gomes、Max Jonas Werner、Vanessa Abankwah、Santosh Kaluskar、Batuhan Apaydın、Stacey Potter、Bang Nguyen、Sven Nebel、Aurel Canciu、David Harris、Gustaf Lindstedt、Simo Aleksandrov 与 annaken。

## Flux 项目事实

我们为已经搭建起来的东西感到自豪。我们想重申一些 Flux 事实——它们算是我们与 Flux 的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 Flagger 以金丝雀、功能开关与 A/B 发布方式部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. 🤖 只需推送到 Git，剩下的交给 Flux。Flux 通过自动调和实现应用部署（CD）以及（借助 Flagger 的）渐进式交付（PD）。Flux 甚至可以替你回推到 Git，实现容器镜像的自动更新（镜像扫描与 patch）。
3. 🔩 Flux 与你现有的工具协同工作：Flux 可与你的 Git provider（GitHub、GitLab、Bitbucket，甚至可以用兼容 S3 的 bucket 作为源）、所有主流容器 registry，以及所有 CI 工作流 provider 配合。
4. 🔒 Flux 在设计上考虑安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多内容见我们的安全考量。
5. ☸️ Flux 可与任意 Kubernetes 及所有常见 Kubernetes 工具链配合：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、准入控制器），因此它可以无缝落位。
6. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。借助 Cluster API，多集群基础设施与应用开箱即用：Flux 可以用一个 Kubernetes 集群管理同集群或其它集群中的应用，自行拉起额外集群，并管理集群的生命周期与集群舰队。
7. 📞 Flux 能告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要 “git push”，就能在 Slack 与[其它聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，并在 [CNCF CI/CD 技术雷达](https://radar.cncf.io/2020-06-continuous-delivery)上被归类为 “Adopt”（与 Helm 并列）。
9. 💖 Flux 有一个非常友好的社区，很容易合作！我们欢迎任何形式的贡献者。Flux 的组件构建在 Kubernetes 核心 controller-runtime 之上，因此任何人都能贡献，其功能也很容易被扩展。

## 结束语

如果你喜欢读到的内容并想参与进来，这里有几个不错的方式：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2022-10-06 或 2022-10-12。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全刚接触 Flux，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈。
- 社交媒体：关注 [Flux 的 Twitter](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

期待与你合作。

---

## 总结

- **9 月是 Flux OCI 能力的收割月，不是起点。** v0.34/v0.35 把六个月的设计讨论落成可用特性：Cosign 校验（含实验性 keyless）、ECR 根路径、非 TLS registry、云上上下文登录。使用 OCI 源的团队现在可以做端到端的供应链校验。
- **破坏性变更只有一处，但影响面很广。** 日志对齐 Kubernetes 结构化日志会改变日志字段与格式，凡是基于旧日志做解析、采集、告警的流水线都要先验证再升级。
- **Legacy v1 的归档日期是 2022 年 11 月，且理由不可绕过。** Kubernetes 依赖锁在已 EOL 的 v1.21，意味着安全补丁无法合入；继续留在 v1 等于接受一个不再更新的控制面。
- **调和顺序被显式建模。** Class 类型（`ClusterClass`、`GatewayClass`、`StorageClass`）在专门阶段先于引用它们的资源，消除并发调和带来的竞态，这是正确性修复而非性能优化。
- **生态项目的节奏与主项目对齐。** FSA 追平 ArgoCD 版本面并承诺对每个新 Flux 版本做兼容测试，tf-controller 补上自定义 backend 与通知集成，说明 Flux 正在被当作「平台底座」而非单一工具使用。
- **社区的衡量指标是支持请求量。** legacy Flux 的支持请求降到总量的 5%，这个数字比「多少项目采用 Flux」更能说明迁移真的完成了。

一句话概括：这一期更新的主线是 OCI 能力落地与 v1 退役倒计时，其余都是围绕这两件事的生态与社区配套。
