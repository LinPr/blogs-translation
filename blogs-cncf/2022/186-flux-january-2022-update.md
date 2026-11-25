# Flux 2022 年 1 月更新

> 原文标题：Flux January 2022 update
> 原文链接：https://www.cncf.io/blog/2022/02/11/flux-january-2022-update/
> 发布日期：2022-02-11

---

## 核心要点

- Flux v0.26.0 的最低支持 Kubernetes 版本升到 v1.20.6，多租户集群改用 Kubernetes 原生 impersonation。
- v0.26 起 Flux 安装符合 Kubernetes restricted pod security standard：丢弃全部 capabilities、根文件系统只读、seccomp 用 runtime default、以非 root 运行（UID/GID 65534）。
- 所有 Flux 组件的容器镜像用 Cosign + GitHub OIDC 签名，每个 release 附带可下载的 SBOM。
- v0.25 是最后一个官方支持 Kubernetes 1.19 的版本，同时对齐 Kubernetes 1.23 与 Helm 3.7。
- Flagger 1.17 加入 Kuma service mesh 支持，并开始为每个 release 发布 SBOM。
- 社区侧的 TF-controller 0.8.0 支持 Flux v0.25.x 与 Terraform 1.1.4，但尚不支持多租户。

## 导读

这是 Flux 项目 2022 年 1 月的月度更新（合并了 12 月的内容）。核心是三个 release：v0.26 把「默认更安全」落到了实处（impersonation、restricted PSS、镜像签名、SBOM），v0.25 完成对 Kubernetes 1.23 与 Helm 3.7 的对齐并宣告 Kubernetes 1.19 支持终止，Flagger 1.17 补上 Kuma。文章后半部分是社区动态：CNCF 审计后续项基本收尾、RFC-0001 授权模型合并、TF-controller 把 GitOps 扩展到 Terraform 资源。读完你能判断自己该不该升到 v0.26，以及多租户集群在升级时要注意哪个行为变化。

---

随着 Flux 系列项目与其社区不断成长，我们希望能每个月向你同步：哪些事情已经落地、有哪些可以集成的新能力、以及你可以在哪里参与进来。可以读[上一期更新](https://fluxcd.io/blog/2021/11/december-update/)。

现在是 2022 年 2 月初，你已经等了很久——让我们一起回顾 1 月和 12 月发生了什么，这段时间里事情实在太多！

## Flux 家族的新消息

### Flux v0.26：默认更安全

我们发布了 [Flux v0.26.0](https://github.com/fluxcd/flux2/releases/tag/v0.26.0)。这个版本带来了新特性与改进。

首先要提醒的是：现在支持的最低 Kubernetes 版本是 v1.20.6。Flux 也许能在 Kubernetes 1.19 上跑，但我们不建议在生产环境运行已 EOL 的版本。

在多租户集群上，Flux 控制器现在使用 Kubernetes 原生的 impersonation 能力。当 Flux 自定义资源里同时指定了 `spec.kubeConfig` 和 `spec.ServiceAccountName` 时，控制器会在目标集群上以该 service account 的身份执行操作；此前控制器会忽略 service account。

#### 🔒 安全增强

- 平台管理员可以选择[在多租户集群上锁定 Flux](https://fluxcd.io/docs/installation/#multi-tenancy-lockdown)，在命名空间层面强制租户隔离，而不必引入第三方准入控制器。
- Flux 的安装符合 Kubernetes [restricted pod security standard](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)，并且为所有控制器启用了 Seccomp runtime default 安全配置。
- Flux 所有组件的容器镜像都用 [Cosign 与 GitHub OIDC](https://fluxcd.io/docs/security/#signed-container-images) 签名。
- Flux 的 release 附带[软件物料清单（SBOM）](https://fluxcd.io/docs/security/#software-bill-of-materials)，可在 GitHub release 页面下载。

#### 🚀 新特性与改进

- 用 `flux diff kustomization` 命令把本地改动与运行中的集群做对比预览。
- 撤销直接作用于集群（通过 `kubectl` server-side apply）的、针对 Flux 管理对象的改动。
- 解密 SOPS 加密的 secret 时，原生支持 [Hashicorp Vault](https://fluxcd.io/docs/components/kustomize/kustomization/#hashicorp-vault) 的 token 认证。
- 在 EKS、AKS、GKE 上为[镜像更新自动化](https://fluxcd.io/docs/guides/image-update/#imagerepository-cloud-providers-authentication)自动登录 AWS ECR、Azure ACR 与 Google Cloud GCR。
- 在单租户集群上，镜像自动化现在可以引用与 ImageUpdateAutomation 对象不同的命名空间里的 Git 仓库。

> 💡 **译注**：`spec.ServiceAccountName` 从「被忽略」变成「被真正 impersonate」，是一次**行为变更**而不是纯新增——如果你的多租户配置里早就填了这个字段（哪怕只是照抄示例），升级后控制器的实际权限会被收窄到该 service account 的范围，原先能成功 reconcile 的资源可能开始报权限错误。这正是它「更安全」的代价，升级前值得检查一遍各租户的 RBAC 是否已经真的授予了所需权限。

### Flux v0.25：最后一个官方支持 Kubernetes 1.19 的版本

Flux 社区一直在努力，发布了 Flux 0.25。为了获得最佳体验，我们建议你升级！

- 这个版本让 Flux 及其组件对齐了 [Kubernetes 1.23](https://kubernetes.io/blog/2021/12/07/kubernetes-1-23-release-announcement/) 与 [Helm 3.7](https://github.com/helm/helm/releases/tag/v3.7.0)。
- Flux CLI 与 GitOps Toolkit 控制器现在用 Go 1.17 和 Alpine 3.15 构建。
- 此外，还更新了若干 Go 与操作系统软件包，以修复已公开的 CVE。

⚠️ 注意，Kubernetes 1.19 已于 2021 年 11 月到达生命周期终点。这是 Flux 最后一个支持 Kubernetes 1.19 的版本。

### Flagger 1.17 发布

这个版本带来了对 [Kuma Service Mesh](https://kuma.io/) 的支持。更多细节见 [Kuma 渐进式交付教程](https://docs.flagger.app/tutorials/kuma-progressive-delivery)。

如果想按集群名区分告警，可以用命令参数 `-cluster-name=my-cluster`，或用 Helm 的 `--set clusterName=my-cluster` 来配置 Flagger。

除此之外，Flagger 现在会为每个 release 发布软件物料清单（SBOM），我们还在 flagger 的 comment 参数里加入了集群名以便改写。

### 安全方面的消息

过去几周，安全是我们的重点。如果你看一下[由 CNCF 资助的安全审计](https://fluxcd.io/blog/2021-11-10-flux-security-audit/)之后的[「Follow-Up」项目](https://github.com/orgs/fluxcd/projects/5)，会发现几乎所有任务都已完成（或非常接近完成）。剩下的主要是即将落地的 fuzz 测试工作和一些补充文档。审计结束 2.5 个月后，我们对目前的进展相当满意——把审计师的分析摆在面前，给了我们明确的焦点。

在 Flux 的 0.26 版本中，我们对所有控制器应用了 [restricted pod security standard](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)。在实践中这意味着：

- 丢弃了所有的 Linux capabilities
- 根文件系统被设置为只读
- `seccomp` profile 设置为 runtime default
- 启用了以非 root 身份运行
- 文件系统组设置为 1337
- 用户与组 ID 设置为 65534

Flux 还在所有控制器上启用了 Seccomp runtime default。为什么这很重要？默认的 `seccomp` profile 会拦截那些可能被恶意利用的关键系统调用，例如用来突破容器隔离。最近披露的内核漏洞 [CVE-2022-0185](https://blog.aquasec.com/cve-2022-0185-linux-kernel-container-escape-in-kubernetes) 就是一个很好的例子。

另外还有两个大消息：

- [为 Flux 与 GitOps Toolkit 组件发布 SBOM](https://github.com/fluxcd/flux2/issues/2302)
- [用 Cosign 与 GitHub OIDC 为 release 校验和与容器镜像签名](https://github.com/fluxcd/flux2/issues/2303)

还有一件事仍在进行，会包含在下一个版本里：把[依赖库 libgit2 升级到 1.3.0](https://github.com/fluxcd/source-controller/pull/557)，这将为客户端认证与 hostKey 校验都加上 ed25519 支持。

### 关于 RFC

经过所有 maintainer 的评审，[RFC-0001 Authorization](https://github.com/fluxcd/flux2/tree/main/rfcs/0001-authorization) 已合并。这份 RFC 针对 [Flux 0.24 版本](https://github.com/fluxcd/flux2/releases/tag/v0.24.0)，详细描述了 Flux 如何决定哪些操作可以继续，以及它如何与 Kubernetes 的访问控制交互。

在此之前，Flux 项目提供过[如何构建多租户系统的示例](https://github.com/fluxcd/flux2-multi-tenancy/tree/v0.1.0)，但没有准确解释这些示例与 Flux 授权模型之间的关系，授权模型本身也没有文档。而要进一步支持多租户等能力，就需要把 Flux 的授权模型完整讲清楚，作为基线。

**目标**：全面阐述 Flux 的授权模型

**非目标**：为现有模型的合理性辩护；这份 RFC 只是如实记录 v0.24 时的状态。

## 近期与即将举行的活动

把 Flux 的新特性与新动向及时同步给你，并提供简单的方式看到我们的工作实况、和我们的工程师直接交流，这很重要。

### 1 月 27 日：GitOps & Flux 温故——Priyanka Ravi

[在这里观看视频](https://youtu.be/81EOeobifio)。

Priyanka “Pinky” Ravi 是 GitOps 与 Flux 的最终用户，现在她在为像你一样的人发声，希望大家都能享受 GitOps 带来的好处！

🎉 GitOps 和 Flux 的好处！GitOps 与 Flux 如何带来安全性、可靠性和速度等等——不再有周六的 on-call 呼叫！不再有无法回滚的集群被攻破！不再担心下一次安全审计能不能过。

Pinky 从个人经验出发，分享为什么 GitOps 是打造一流交付与平台团队的关键一环。

🎉 什么是 GitOps 和 Flux？无论初学者还是高级用户，Pinky 都会简要介绍定义、CNCF 的原则，以及 Flux 的能力：多租户、多集群、（多一切！）、应用与基础设施等等。

🎉 Flux 如何交付这些好处。Pinky 会讲一些 Flux 的微服务架构，以及各个组件如何共同交付这个健壮、安全、可信的开源方案。通过 Flux 项目的各个组件，用户如今可以享受与 Helm、Jenkins、Terraform、Prometheus 等的兼容性，以及与 AWS、Azure、Google Cloud 等云厂商的兼容性。

### 2 月 2 日：Flux 入门——Priyanka Ravi

[在这里注册](https://www.meetup.com/GitOps-Community/events/283239976/)

你的团队是不是还在升级时熬周末？因为流程靠手工，所以部署窗口拉得很长？受够了太多厂商工具，或者合规上拿不出审计记录？

一定有更好的办法！

确实有。在这场分享里，Priyanka “Pinky” Ravi 会先讲如何用 GitOps 获得更好的安全性、速度与可靠性，然后带你把自己的机器上的 GitOps 跑起来！

到这场分享结束时，你会看到在 Kubernetes 上用 Flux 把 GitOps 跑起来的两种简单路径。你会通过一个示例应用看到 GitOps 的实际运作：先部署，再用配置做定制。接着你会听到今天的交付团队和平台团队如何从 GitOps 中受益——少些头疼、少些无聊、少些救火，省下时间和金钱。来参加吧！

### 2 月 16 日：用 Amazon EKS Anywhere + Flux 做 GitOps——Dan Budris

[在这里注册](https://www.meetup.com/GitOps-Community/events/283339915/)

Amazon EKS Anywhere 是一个开源工具，帮你在本地创建和管理 Kubernetes 集群。EKS Anywhere 借助 GitOps，以可扩展、声明式的方式管理 Kubernetes 集群，而底层由 CNCF Flux 驱动。在这场分享里，Dan 会讲 EKS Anywhere 如何与 Flux 集成，以及如何用 GitOps 工作流管理集群生命周期。

Dan 是 AWS EKS Anywhere 团队的软件工程师，从事帮助开发者在本地轻松构建和管理 Kubernetes 集群的工具。过去 Dan 做过系统管理员、DevOps 工程师、SRE、园丁、厨师和职业上门推销员。不帮 EKS Anywhere 干活时，你会在花园里看到他除草，或者在厨房里照着又一本菜谱做菜。

### 3 月 2 日：用 Flux 管理数千个集群及其工作负载——Max Jonas Werner

[在这里注册](https://www.meetup.com/GitOps-Community/events/283484465/)

DevOps 的主要目标之一是尽可能自动化运维。通过把大部分操作自动化，DevOps 可以提供业务敏捷性，让开发者更专注于业务应用。这也让运维更高效：更少出错、更可重复，从而改善整体开发者体验。D2iQ 在其产品里用 Flux 自动实现这种体验。欢迎参加这场关于用 GitOps 做多集群管理的实操分享。

Max 是 D2iQ（前身 Mesosphere）的高级软件工程师，常驻汉堡。他是 D2iQ 基于 Flux 的多集群管理产品的主要开发者之一。

### Flux Bug Scrub

如果你之前从未参加过 Flux Bug Scrub（参加过也欢迎再来），我们欢迎你参加这个每周一次、与 Flux 开发者同场的会议。它是一个开放的「答疑时间」：我们会过一遍 Flux 组织里的 issue 与 discussion，并就此展开公开讨论。我们也会尽量确保没有人被重要的问题卡住、等着回复。

对初学者来说，这是认识 Flux 团队、在大家一起 triage 新 issue 时找到「good first issue」的好场合；你可以在这里领到一个分配给你的 issue——对正在学习和参与 Flux 开源项目的人来说这是很大的帮助。

接下来几周，我们还计划对 Bug Scrub 的形式做一些调整，可能会加入预先安排的演讲或预定讨论主题，让这些会议不那么随机、也能吸引更多兴趣。想知道如何参加，看 <https://fluxcd.io/#calendar> 上的日程；如果想参与，也可以[把 Flux 的活动加到你自己的日历](https://fluxcd.io/community/#subscribing-to-the-flux-dev-calendar)，别错过全新推出的 Flux Bug Scrub 特别版！

## 其他消息

要向我们在 Cloud Native Computing Foundation（CNCF）的朋友们大声致谢！作为[孵化中的项目](https://fluxcd.io/blog/2021/03/flux-is-a-cncf-incubation-project/)，我们可以使用一些资源，这些资源在相当大的程度上帮助我们构建和交付 Flux。

这一次，我们[获赠了一批 Equinix ARM 机器](https://github.com/cncf/cluster/issues/196)，用来做构建以及在 ARM64 上跑端到端测试。来自社区的大大感谢……🥰

### 社区项目：Flux 的 Terraform Controller

Chanwit Kaewkasi 和其他人一直在努力。他们做了一个[以 GitOps 方式 reconcile Terraform 资源的 Flux 控制器](https://github.com/chanwit/tf-controller)。

需要理解的是，它和 `fluxcd/terraform-provider-flux` 不同：后者是给 Terraform 用户用来从 Terraform 里 bootstrap Flux 的。

TF-controller 是一个 Kubernetes 控制器，让 Flux / Kubernetes 用户可以 reconcile Terraform 资源，例如在 AWS 上部署 PostgreSQL、强制 Security Group、准备 IAM Role Policy。所以它显著扩展了「可以被 GitOps 化的范围」。

它提供了一套 GitOps 模型，用来在 GitOps 流水线里 reconcile Terraform 资源。例如：

- 全自动 GitOps
- 对已有的 Terraform 资源做 GitOps
- 「先 plan、再手工 apply」的 GitOps 模型
- Terraform 资源的漂移检测（drift detection）

它的 README 相当详细地说明了怎么用。最新版本 0.8.0 支持 Flux v0.25.x 与 Terraform 1.1.4。TF-controller 的 Helm chart 也已可用。

请注意，TF-controller 目前还不支持多租户。我们正在积极设计相关模型：<https://github.com/chanwit/tf-controller/issues/59>

我们非常感谢 Chanwit 和朋友们做这件事，也想转达他们对测试与反馈的请求——上手跑一跑，把效果告诉他们！

### 写 Flux、讲 Flux 的人

[Deutsche Telekom 用 GitOps 准备 Kubernetes 5G 核心网](https://searchitoperations.techtarget.com/news/252510456/Deutsche-Telekom-preps-Kubernetes-5G-core-with-GitOps) 📃

Beth Pariseau 最近写到，「GitOps 将帮助这家德国移动运营商在一个大型内部 Kubernetes 平台上，为其 5G SA 应用管理 IT 自动化，且只需极少的运维人员做手工管理。」Deutsche Telekom 在其 [Das Schiff](https://github.com/telekom/das-schiff) 项目中使用了 Flux，你也可以在我们网站的[集成](https://fluxcd.io/integrations/)页面看到它。

[以示例讲 Flux 多集群多租户（续）](https://john-tucker.medium.com/flux-multi-cluster-multi-tenant-by-example-continued-4caa024e6dc7) 📃

John Tucker 延续[上一篇](https://john-tucker.medium.com/flux-multi-cluster-multi-tenant-by-example-a8d6f9cc82f0)文章，讲如何用 Flux 在多集群、多租户的 Kubernetes 环境里交付应用。

[Flux – Kubernetes GitOps（CNCFMinutes 20）](https://youtu.be/1X3JgCnRNsw) 📺

想知道 Flux 是什么、能做什么，只用约 8 分钟？CNCF Ambassador [Saiyam Pathak](https://twitter.com/saiyampathak) 在他的 [CNCFMinutes YouTube 系列](https://youtube.com/playlist?list=PL5uLNcv9SibB658blGUEv18IhcMGL0dxC)里[简要介绍了 Flux](https://youtu.be/1X3JgCnRNsw)。

Solo.io 的现场工程师 Dan Wessels 有几篇文章和一场演讲要分享：

- <https://www.solo.io/blog/gloo-edge-api-gateway-multi-cluster-provisioning-with-gitops/> 📃
- <https://www.solo.io/blog/the-3-best-ways-to-use-flux-and-flagger-for-gitops-with-your-envoy-proxy-api-gateways/> 📃
- [Flux Booth 演讲：GitOps 与云原生 API 网关，讲者 Dan Wessels](https://youtu.be/yzE-9qgyJGg) 📺

[External Secrets Operator 项目](https://external-secrets.io/)这样描述自己：

> 一个 Kubernetes operator，集成 [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/)、[HashiCorp Vault](https://www.vaultproject.io/)、[Google Secrets Manager](https://cloud.google.com/secret-manager)、[Azure Key Vault](https://azure.microsoft.com/en-us/services/key-vault/) 等外部密钥管理系统。该 operator 从外部 API 读取信息，并自动把值注入 [Kubernetes Secret](https://kubernetes.io/docs/concepts/configuration/secret/)。

它背后的团队还写了一份如何与 Flux 配合使用的指南——去看看。

另外还有 [Joshua Zenn](https://twitter.com/zennjos) 写的 [Introduction to GitOps with Flux v2](https://armmaster17.github.io/2021/11/07/gitops1/) 📃。

### 网站与文档的消息

我们在网站上如何向用户呈现自己、在文档里如何讲述和解释 Flux，对我们很重要。

所以自上一期 Flux 更新博客以来，我们做了不少事：

- 增加了[用 HashiCorp Vault 加密 secret](https://fluxcd.io/docs/guides/mozilla-sops/#encrypting-secrets-using-hashicorp-vault) 的说明
- 还有[自动登录（ACR/ECR/GCR）的说明](https://fluxcd.io/docs/guides/cron-job-image-auth/)
- 解释了[如何用 CodeCommit Git 仓库在 AWS EKS 上 bootstrap Flux](https://fluxcd.io/docs/use-cases/aws-codecommit/)
- 针对 Flux v0.26.0 的文档更新，包括安装文档里新增的“多租户锁定”一节
- Helm Operator（遗留）一节里的引用版本更新到 1.4.2
- 更新了 Flux 的背书列表与[资源页——资源真多](https://fluxcd.io/resources/)
- 大量文档改进与内部 bug 修复
- 再次把内部依赖（如 Hugo 与 Docsy）更新到最新，以享受上游修复与新特性

非常感谢这些贡献者：Stefan Prodan、Lloyd Chang、Kingdon Barrett、Andri Muhyidin、Luke Mallon、Somtochi Oneykwere、Stacey Potter、Christian Berendt、Daniel Quackenbush、Hidde Beydals、Iñigo Iglesias、Jens Fosgerau、Moritz、Phil Fenstermacher、Sam Cook、Scott Rigby、Soulé Ba 和 vasu1124。

我们很高兴宣布自上次以来正式加入社区的新 [Flux adopters](https://fluxcd.io/adopters/)：[SAP SE](https://sap.com/)、[Alea](https://www.alea.com/)、[William & Mary](https://www.wm.edu/)、23 Technologies GmbH、[DKB Codefactory](https://www.dkbcodefactory.com/)、[99 Group](https://www.99.co/)、[Trendhim](https://www.trendhim.com/)。

如果你想把所在组织加到 Flux Adopters 页面，方法在这里。

#### CNCF TechDocs 团队评估 Flux 文档与网站

Alison Dowdney 与 CNCF TechDocs 团队沟通，请他们评估我们的文档与网站，帮我们了解还能怎么改进。我们非常感谢 Celeste Horgan 在评估我们的文档并[撰写报告](https://github.com/cncf/techdocs/blob/main/assessments/0005-fluxcd.md)上的辛勤付出。

我们对结果非常满意：我们的站点在所有评估维度上稳定拿到 4 或 5 分（满分 5）。其中有几条非常明智的建议，我们会在接下来的开发会议上讨论如何推进。想了解更多，可以读报告，或者看看我们为跟踪这项工作建立的[项目看板](https://github.com/orgs/fluxcd/projects/3)。

如果你想和我们一起做网站与文档，请在 Slack 上找我们。💖

再次感谢 CNCF 和 TechDocs 团队——我们非常感激能成为这个社区的一员，并在项目成长中获得如此多的支持！

## Flux 项目速览

我们为一起做出来的东西感到自豪，这里再重申一些 Flux 的事实——它们某种程度上就是 Flux 的使命宣言。

1. 🤝 Flux 为应用和基础设施都提供 GitOps。Flux 与 Flagger 用金丝雀、feature flag 与 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. 🤖 只需 push 到 Git，剩下的交给 Flux。Flux 通过自动 reconcile 实现应用部署（CD），并借助 Flagger 实现渐进式交付（PD）。Flux 甚至能替你回推到 Git——自动把容器镜像更新写回 Git（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具配合。Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以把 S3 兼容的 bucket 当源）、所有主流容器镜像仓库，以及所有 CI 工作流提供方。
4. ☸️ Flux 适用于任何 Kubernetes 以及所有常见的 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、准入控制器），所以它能自然嵌入。
5. 🤹 Flux 支持多租户（以及「多一切」）。Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用配合 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群中的应用，自己拉起额外的集群，并管理集群的生命周期与集群舰队。
6. 📞 Flux 会告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要「git push」，就能在 Slack 和其他聊天系统里收到通知。
7. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
8. 💖 Flux 有一个非常友好的社区，很容易合作！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 核心的 controller-runtime，所以任何人都能贡献，功能也很容易扩展。

## 收尾

如果你喜欢读到的内容，想参与进来，这里有几种不错的方式：

- 参加我们即将在 2021-02-02 或 2021-02-10 举行的[开发会议](https://fluxcd.io/community/#meetings)。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你是 Flux 的完全新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

## 总结

- **v0.26 的核心是「默认安全」，代价是行为变更。** 多租户集群里 `spec.ServiceAccountName` 从被忽略变成被 impersonate，restricted PSS 又把 capabilities、根文件系统、UID 都收紧了；升级前先确认租户 RBAC 已真正授予所需权限，否则会出现「升级后 reconcile 失败」。
- **供应链安全已成基线要求。** Cosign + GitHub OIDC 签名、每个 release 附 SBOM，这两件事在 2022 年初还算加分项，如今已是准入门槛；如果你在做制品准入策略，Flux 的镜像签名可以直接接入校验链路。
- **版本支持边界要盯住。** v0.25 是最后一个支持 Kubernetes 1.19 的版本，v0.26 的最低要求是 1.20.6；把 EOL 版本留在生产环境，等于放弃了上游对 CVE 的修复。
- **Flux 的能力边界在「声明式资源」，不在「任意自动化」。** TF-controller 这类社区项目把 Terraform 资源纳入 reconcile，是因为它能被表示为 Kubernetes 对象；反过来，任何无法落到声明式资源上的操作，都不该期待 Flux 帮你兜住。
- **容易踩的坑：把 SBOM 和签名当成「已完成合规」。** 它们只证明「这个制品是什么、由谁签的」，不证明「这个版本没有漏洞」——漏洞扫描与版本策略仍然是另一条独立的链路。
- **一句话概括：** 这一期的主题是把「更安全」从口号变成默认值，而默认值一变，运维侧就要重新验证一遍权限与准入。
