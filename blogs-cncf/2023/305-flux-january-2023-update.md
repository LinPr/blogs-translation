# Flux 2023 年 1 月更新

> 原文标题：Flux January 2023 update
> 原文链接：https://www.cncf.io/blog/2023/02/06/flux-january-2023-update/
> 发布日期：2023-02-06

---

## 核心要点

- Flux v0.38 已发布：Notification API 升到 `v1beta2`，支持 `Kustomization.spec.components`、多文档 YAML 直推 OCI artifact、Gitea 提交状态，并通过关闭 `Secret` / `ConfigMap` 缓存降低 `helm-controller` 内存占用。
- 下一个版本 v0.39 的所有 controller 镜像都会附带 SBOM 与 SLSA Provenance，并统一升级到 Alpine 3.17 以获得 OS 软件包的 CVE 修复。
- 所有对 `libgit2` 的代码引用已被移除，`GitRepository.spec.gitImplementation` 字段不再生效——这是一个需要留意的破坏性变更。
- Flagger 1.28 新增 `.spec.autoscalerRef.primaryScalerReplicas`，可为 primary 工作负载单独设置副本数；1.27 新增对 Apache APISIX 的支持。
- Weave GitOps 修复了两个安全漏洞（`GHSA-wr3c-g326-486c`、`GHSA-89qm-wcmw-3mgg`），**0.12.0 以下版本被强烈建议升级**。
- Soulé Ba 成为 Flux Core Maintainer；Flux 官方示例仓库重构为 ARM64 可用，并加入 cert-manager、Let's Encrypt ClusterIssuer 与 `flux-system` overlay 演示。

## 导读

这是 Flux 家族的月度例行更新，把 2022 年 12 月到 2023 年 1 月的进展合并成一篇。内容分三块：核心项目 Flux 的 v0.38 发行说明与安全规划、Flagger 的渐进式交付能力扩展、以及 Flamingo / tf-controller / Weave GitOps 这些生态组件的版本对齐表。文末还有社区活动、CFP 截止时间、新晋 maintainer 与文档站改进。想快速判断「要不要升级、升到哪个版本」，看核心要点与安全新闻两节即可。

---

随着 Flux 项目家族及其社区不断壮大，我们希望每个月都向你汇报：哪些功能已经落地、有哪些新的集成可能、以及你可以在哪些地方参与进来。上一期更新见[这里](https://fluxcd.io/blog/2022/12/november-2022-update/)。

现在是 2023 年 2 月初——让我们一起来回顾 12 月和 1 月发生了什么，内容确实很多！

## Flux 家族的新消息

### Flux 0.38 带来性能改进与新特性

我们发布了 Flux v0.38。建议用户升级以获得最佳体验。以下是其特性与改进的简要总结：

- Notification API 毕业为 `v1beta2`，升级方法请见[发行说明](https://github.com/fluxcd/flux2/releases/tag/v0.38.0)。
- 支持通过 `Kustomization.spec.components` 定义 Kustomize component。
- 支持在发布 OCI artifact 时通过管道传入多文档 YAML：`kustomize build . | flux push artifact --path=-`。
- 支持 Gitea 提交状态更新，只需把 `Provider.spec.type` 设为 `gitea`。
- 通过禁用 `Secret` 与 `ConfigMap` 资源的缓存，改善 `helm-controller` 的内存占用。
- 将 Helm SDK 升级到 v3.10.3（修复 Helm 的 CVE）。
- 所有对 `libgit2` 的代码引用已移除，`GitRepository.spec.gitImplementation` 字段不再被采用。

官方[示例仓库](https://github.com/fluxcd/flux2-kustomize-helm-example)做了重构。新版本带来以下改进：

- 让示例兼容 ARM64 Kubernetes 集群。
- 加入 Weave GitOps 的 Helm release，用于展示 [Flux UI](https://github.com/fluxcd/flux2-kustomize-helm-example#access-the-flux-ui)。
- 把 ingress-nginx 的 Bitnami chart 换成包含多架构容器镜像的官方 chart。
- 加入 cert-manager 的 Helm release，演示如何用 `dependsOn` 安装 CRD 与自定义资源。
- 加入 Let's Encrypt ClusterIssuer，演示如何用 Flux 的 `Kustomization` 在生产中 patch 资源。
- 加入 `flux-system` overlay，演示如何在 bootstrap 阶段配置 Flux。

♥ 非常感谢所有帮助完成这次发布的 Flux 贡献者！

### 安全相关消息

Flux 0.39——[下一个即将发布的版本](https://github.com/fluxcd/flux2/issues/3533)——将为所有 controller 容器镜像附带 SBOM 与 SLSA Provenance。此外，所有 controller 镜像都会升级到 Alpine 3.17（其中包含针对操作系统软件包的 CVE 修复）。

从 0.39 开始，由于禁用了 `Secret` 与 `ConfigMap` 缓存，Flux controller 在繁忙集群上应会占用更少内存。

> 💡 **译注**：SBOM 与 SLSA Provenance 解决的是「供应链可验证性」而非「功能」问题——镜像里到底装了哪些包、这个镜像是用哪份源码在什么流水线上构建出来的，都能被下游用工具独立核验。对 GitOps 工具链尤其重要，因为 Flux 的 controller 通常拥有集群级写权限，一旦被投毒影响面极大。这也是为什么「关掉 Secret 缓存」被同时当成性能改进和安全改进来宣传。

### Flagger 1.27 与 1.28 增加 APISIX 支持与多种自动扩缩配置

1.28 支持为 primary 工作负载设置与 canary 不同的自动扩缩配置。`.spec.autoscalerRef.primaryScalerReplicas` 适用于这样的场景：用户不希望把 canary 工作负载扩到与 primary 完全相同的规模，尤其是在采用 canary 部署模式、只有小部分流量被路由到 canary pod 时。

1.27 增加了对 [Apache APISIX](https://apisix.apache.org/) 的支持。详情请见[教程](https://fluxcd.io/flagger/tutorials/apisix-progressive-delivery/)。

### Flux 生态

#### Flux Subsystem for Argo

[Flamingo](https://github.com/flux-subsystem-argo/flamingo) 是一个把 Flux 与 Argo CD 结合起来、在 Kubernetes 集群上实现 GitOps 时「两全其美」的工具。有了 Flamingo，你可以：

- 自动化地把应用部署到 Kubernetes 集群，并享受 GitOps 带来的协作改进、部署速度与可靠性提升。
- 获得无缝、集成的部署管理体验：Flux 的自动化能力被嵌入到 Argo CD 友好的界面之中。
- 利用 Flux 或 Argo CD 单独都不具备的额外能力，例如 Flux 强大的 Helm 支持、Flux OCI Repository、用于 Infrastructure as Code 的 Weave GitOps Terraform Controller、Weave Policy Engine，以及面向 Flux 管理资源的 Argo CD `ApplicationSet`。

Flamingo 的分工可以这样理解：

{{< figure src="/images/posts/cncf/305-flux-january-2023-update/01-flamingo-layers.svg"
    caption="Flamingo 的分层：上层复用 Argo CD 的界面与 ApplicationSet，下层仍由 Flux controller 完成 reconcile，最终收敛到集群的实际状态。" >}}

在最近的几个版本中，团队更新 Flamingo 以支持 Flux v0.38 与 Argo CD v2.5.7、v2.4.19、v2.3.13。请注意，Argo CD v2.2 将不再被 Flamingo 支持与更新。

| Flux | Argo CD | Image |
| --- | --- | --- |
| v0.38 | v2.5 | v2.5.9-fl.3-main-14aff24e |
| v0.38 | v2.4 | v2.4.21-fl.3-main-14aff24e |
| v0.38 | v2.3 | v2.3.15-fl.3-main-14aff24e |
| v0.37 | v2.2 | v2.2.16-fl.3-main-2bba0ae6 |

#### Terraform-controller

[tf-controller](https://github.com/weaveworks/tf-controller) 团队正在推进[新版本 v0.14](https://github.com/weaveworks/tf-controller/issues/344) 的发布。他们把 Terraform 二进制升级到 1.3.7、Flux 工具升级到 0.38。此外，他们正在修复 Helm chart，并为 apply 阶段启用并行（parallelism）选项。目前处于 release candidate 阶段 v0.14.0-rc.2，新的 Helm chart 版本为 0.10.0。请关注后续更新。

#### Weave GitOps

除了大量通用的小幅改进之外，团队还修复了两个安全漏洞（[1](https://github.com/weaveworks/weave-gitops/security/advisories/GHSA-wr3c-g326-486c)、[2](https://github.com/weaveworks/weave-gitops/security/advisories/GHSA-89qm-wcmw-3mgg)），并在此过程中让 [GitOps Run](https://docs.gitops.weave.works/docs/gitops-run/overview/) 安全得多。如果你使用的版本低于 0.12.0，强烈建议升级。

另外，现在使用 GitOps Run 时，你只需按一下键盘就能打开已部署应用的 Web UI。GitOps Run 会自动设置端口转发并为你打开浏览器窗口。

一如既往，Weave GitOps 的 Web UI 有大量改进，记得去看看。

在 Weave GitOps Enterprise 一侧，你现在可以自动[从 GitOpsTemplate 创建 Pipeline](https://docs.gitops.weave.works/docs/pipelines/pipeline-templates/)，[Terraform UI](https://docs.gitops.weave.works/docs/terraform/overview/) 也得到了改进，可以更细致地查看 Terraform 清单，而[观测与管理 Secret 的支持](https://docs.gitops.weave.works/docs/releases/#secrets-management)也以初版形态落地了。

## 近期与即将举行的活动

把 Flux 的新特性与进展及时告知大家很重要，我们也希望提供简单的方式让你看到我们的工作在真实环境中如何运作、并与工程师直接交流。

### 近期活动（ICYMI）📺

我们很幸运拥有这么大的用户、贡献者与集成商社区，而且有这么多人乐于分享经验。12 月和 1 月有几场演讲我们想重点推荐。

> HashiCorp User Group Luxembourg：用 GitOps 管理你的 Terraform 配置
>
> Flux Terraform Controller 是一个 Flux controller，借助 Flux 与 Terraform 的能力以 GitOps 方式 reconcile Terraform 配置。Terraform Controller 让你能在 Kubernetes 与 Terraform 的世界里，把基础设施资源与应用资源都 GitOps 化。
>
> Flux Terraform Controller 确保你在 Terraform 配置中定义的内容就是始终在运行、始终可用的内容。Flux 持续寻找变更并与期望状态 reconcile。享受 GitOps 带来的所有好处：更顺畅、更安全的部署，更快的上市时间，以及更多可以专注于应用开发的时间！

> Flux 借助 OCI 与 Helm 实现的 Security & Scalability（第二部分），讲者 Kingdon Barrett
>
> 使用 Flux，你可以分发并 reconcile 打包为 OCI artifact 的 Kubernetes 配置。你不必把 Flux 连接到定义应用期望状态的 Git 仓库，而可以把 Flux 连接到容器 registry，在那里推送应用部署 manifest——与应用的容器镜像放在一起。
>
> 在这次分享中，Weaveworks OSS 工程师、Flux maintainer Kingdon Barrett 演示了如何用同一套流程快速创建可扩展且经 Cosign 验证的 GitOps 配置，并给出两个演示环境：一个基于 Kustomize，另一个基于 Helm。

> 使用 VS Code GitOps 扩展实现 Flux 的 Security & Scalability
>
> Flux 最近发布了两个面向可扩展与安全 GitOps 的新特性（OCI 与 Cosign）。Weaveworks 的 Developer Experience 工程师 Juozas Gaigalas 将演示开发者与平台工程师如何借助 VS Code GitOps Tools 扩展快速创建可扩展且经 Cosign 验证的 GitOps 配置。无论你是 Flux 新用户还是老用户，都能通过这个演示了解 Flux 的 OCI 与 Cosign 支持。欢迎加入！

以下是我们很喜欢的其他视频与主题清单——如果你发现我们漏掉了什么有趣内容，请告诉我们，我们会在下一篇文章中提到它！

### 即将举行的活动 📆

我们很高兴地宣布 2 月有多场活动——来了解 Flux 与 GitOps 最佳实践、认识团队并加入我们的社区。

### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依然是参与 Flux 的最佳方式之一。它氛围友好、欢迎新人，是了解如何贡献以及 Flux 作为项目如何组织的好途径。

接下来的日期是：

- [2023-02-02 18:00 UTC, 19:00 CET](https://fluxcd.io/#calendar)
- [2023-02-08 13:00 UTC, 14:00 CET](https://fluxcd.io/#calendar)
- [2023-02-16 18:00 UTC, 19:00 CET](https://fluxcd.io/#calendar)
- [2023-02-22 13:00 UTC, 14:00 CET](https://fluxcd.io/#calendar)

我们对主题很灵活，通常会跟随参与者或讲者的兴趣。如果你想以任一身份参与，直接来就行；如果有疑问，可以在 Slack 上联系 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个运行在 Kubernetes 之外的本地 Git 服务器，用现实但简单的方式支持离线开发，不依赖 GitHub 或其他托管服务。

## 其他消息

### 会议征稿（CFP）

会议的核心是人。两个人一起讲也更有趣——你能分享集体经验，作为双人组合也更有娱乐性！

即将截止的两个征稿如下：

- CFP 截止 2023-02-05，[SustainabilityCon](https://events.linuxfoundation.org/cdcon-gitopscon/program/cfp/) 2023 年 5 月 10–12 日 | 加拿大温哥华。加入开发者、技术专家、可持续领域负责人以及所有致力于用技术方案推动全球经济脱碳、缓解并应对气候变化影响、建设更可持续未来的人群。SustainabilityCon 提供一个论坛，通过社区内的协作与学习，推动能效、互操作性以及清洁开发实践方面的开源创新，覆盖从制造业到农业乃至更多行业。
- CFP 截止 2023-02-10，[GitOpsCon](https://events.linuxfoundation.org/cdcon-gitopscon/program/cfp/) 2023 年 5 月 8–9 日 | 加拿大温哥华。cdCon + GitOpsCon 通过把两个社区聚在一起，旨在促进协作、讨论与知识共享。它是厂商与最终用户共同塑造 GitOps 与 Continuous Delivery（CD）未来的最佳场所。

如果你想和我们一起在活动中讲 Flagger、Flux 或 GitOps 相关内容，SustainabilityCon 请联系 Niki Manoledaki，其他活动一般请联系 Vanessa Abankwah 与 Stacey Potter！

### Soulé Ba 加入 Flux Core Maintainers

Soulé Ba 已经在 Flux 上工作了很久。他早就是 Flux `go-git-providers` 的 maintainer，但并未止步于此：他参与了许多特性的 RFC 规划过程，并长期贡献代码与修复。

Flux 社区很感谢有你。成为 [Core maintainer](https://github.com/fluxcd/community/pull/271) 是实至名归的，Soulé！

### 你的社区团队

我们一直在填满接下来几周的讲者日历，并为即将截止的会议 CFP 组织提案。如果你有兴趣讲 Flux 与 GitOps，请联系我们！

接下来我们打算研究[如何让社区页面更有趣、更有用](https://github.com/fluxcd/website/issues/1102)，还会[申请 Google Season of Docs](https://github.com/fluxcd/website/issues/1363)。如果你有想法或建议并愿意参与，在 Slack 上找我们！

### 写 Flux、讲 Flux 的人

我们很喜欢看到大家写 Flux、分享经验，或者写如何把 Flux 与其他软件集成的 how-to。给我们打个招呼，我们会在这个栏目里加上链接！✍

[Bill Doerrfeld：Flux 简介（containerjournal.com）](https://containerjournal.com/features/introduction-to-flux/)

在这篇文章里，Bill 采访了 Priyanka "Pinky" Ravi，聊 Flux 有什么新东西。这是一篇不错的 Flux 入门。

> GitOps 已成为发布与部署云原生微服务的主流策略。GitOps 这个词由 Weaveworks CEO Alexis Richardson 在 2017 年提出，其目标是「基于一个存在于系统之外的系统模型，让整个系统的运维自动化」。推动 GitOps 实践的是 Flux——一个为应用与基础设施提供 GitOps 的开源工具。
>
> 2022 年底，Flux 成为第 18 个达到 Cloud Native Computing Foundation（CNCF）毕业状态的项目。同年早些时候，Flux 容器镜像的下载量超过了惊人的 10 亿次。

[Max Strübing：用 Flux 实现自动部署更新（D2iQ Engineering Blog）](https://eng.d2iq.com/blog/automatic-deployment-updates-with-flux/)

看到 D2iQ 朋友们的这篇博客我们非常高兴。一定要去看看，尤其是如果你刚接触 Flux。Max 用 how-to 的方式解释如何用 Flux 实现自动部署更新，并说明为什么这通常是个好主意：

- 你只需 push 到仓库，就能快速、轻松、频繁地部署
- 如果搞坏了环境，你可以执行 git revert，一切恢复如初
- 这意味着你可以轻松回滚到应用或基础设施的任意状态
- 不是每个人都需要访问真实的基础设施环境，有 git 仓库的访问权就足以管理基础设施
- 基础设施自文档化：你不需要 ssh 到服务器上四处查看运行中的服务，也不需要翻遍 Kubernetes 集群上的所有资源
- 通过复制仓库或创建第二个部署目标，很容易搭出演示环境

### 网站与文档的新消息

#### Flux Adopters 鸣谢

我们很高兴地宣布，以下 Flux 采用者已主动登记到我们的网站上：[DoneOps](https://www.doneops.com/) 与 [Riley](https://riley.ai/)。

如果你还没做，请[按这里的说明操作](https://fluxcd.io/adopters/)，或者给我们发个消息，我们会帮你加上。这不仅让我们有机会认识你、欢迎你加入社区，也能让团队士气大振——知道 Flux 在世界各地被使用。

#### 更多文档与网站消息

我们一直在改进文档与网站——以下是最近落地的一些小改动：

- [Flux 落地页](https://fluxcd.io/)现在更短、更不压抑了。做法是把采用者 logo 移入横向滚动带、删掉一些旧内容，后续还会有更多调整。
- Flagger 文档已更新到最新。
- Flux Bootstrap：新增 cheatsheet，说明如何[为 Flux 内部 artifact 提供持久存储](https://fluxcd.io/flux/cheatsheets/bootstrap/#persistent-storage-for-flux-internal-artifacts)。
- [我们的 FAQ](https://fluxcd.io/flux/faq/) 现在有关于如何安全重命名 Flux Kustomization、以及如何为 Helm chart 设置本地覆盖（local overrides）的条目。作为最常见的 FAQ 之一，我们现在也更醒目地提到各种 Flux UI！
- [Flux GCP 文档](https://fluxcd.io/flux/use-cases/gcp-source-repository/)已更新。
- 我们改进了 [Flux Support 页面](https://fluxcd.io/support/)，更清晰地说明如何获得 Flux 支持，无论是商业支持还是社区支持。
- 我们删掉了大量不必要的网站构建代码；现在许多动态内容直接通过 Hugo Data Templates 从 YAML 生成。这让网站构建过程稳定得多，需要维护的构建脚本也更少！
- 升级到最新版 hugo，以及 docsy 与 gallery 主题。

非常感谢以下为文档与网站做出贡献的同学：Stefan Prodan、Arhell、Aurel Canciu、Hidde Beydals、Sanskar Jaiswal、h20220026、Paulo Gomes、Stacey Potter、Johannes Wienke、Jonathan Meyers、Kingdon Barrett、Lassi Pölönen、Max Jonas Werner、Nate、Scott Rigby、Sunny、Tarunbot、h20220025、surya。

## Flux 项目事实

我们对自己所做的一切深感自豪。我们想重申一些 Flux 的事实——它们算是我们关于 Flux 的使命宣言。

1. 🤝 Flux 同时为应用和基础设施提供 GitOps。Flux 与 [Flagger](https://github.com/fluxcd/flagger) 一起，用金丝雀（canary）、功能开关和 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只需 push 到 Git，剩下的 Flux 来做。Flux 通过自动 reconcile 实现应用部署（CD），并（借助 [Flagger](https://github.com/fluxcd/flagger)）实现渐进式交付（PD）。Flux 甚至可以替你推回 Git——自动把容器镜像更新提交到 Git（镜像扫描与 patch）。
3. 🔩 Flux 与你已有的工具协同工作：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用 S3 兼容的 bucket 作为 source）、所有主流容器 registry，以及所有 CI 工作流提供方。
4. 🔒 Flux 在设计时考虑了安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多内容请阅读我们的安全考量。
5. ☸️ Flux 适用于任何 Kubernetes 以及所有常见 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），因此可以自然而然地融入。
6. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用开箱即用（配合 Cluster API）：Flux 可以用一个 Kubernetes 集群管理同集群或其他集群中的应用、自行拉起额外集群，并管理集群的生命周期与集群舰队。
7. 📞 Flux 支持告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要「git push」，就能在 Slack 和[其他聊天系统](https://fluxcd.io/flux/components/notification/provider/)上收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 毕业项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被归类为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常友好的社区，很容易合作！我们欢迎任何形式的贡献者。Flux 的组件构建在 Kubernetes 的 controller-runtime 之上，因此任何人都可以贡献，功能也可以很容易地扩展。

## 结束语

如果你喜欢本文并希望参与进来，以下是几种不错的方式：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2023-02-09 或 2023-02-15。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 参与[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全是 Flux 新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈。
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn group](https://www.linkedin.com/groups/8985374/) 的讨论。

期待与你合作。

---

## 总结

- **升级判断**：普通用户应升到 v0.38；使用 Weave GitOps 的用户若版本低于 0.12.0，应优先升级以修复两个安全漏洞。
- **破坏性变更**：`libgit2` 引用被移除、`GitRepository.spec.gitImplementation` 不再生效——如果你的配置显式设置了该字段，升级前要清掉。
- **性能方向**：关闭 `Secret` / `ConfigMap` 缓存是本轮最实际的收益，繁忙集群的 `helm-controller` 内存占用会下降，代价是每次 reconcile 需要重新读取这些对象。
- **供应链安全是下一站**：v0.39 将给所有 controller 镜像附带 SBOM 与 SLSA Provenance，并升级到 Alpine 3.17；这类改动不影响 API，但值得在升级后核验签名与 attestation。
- **生态对齐**：Flamingo 已跟随 Flux v0.38 与 Argo CD v2.3/2.4/2.5，且明确放弃 Argo CD v2.2；tf-controller 的 v0.14 仍在 RC 阶段，不宜用于生产。
- **一句话**：这是一次典型的「小版本迭代 + 安全补强 + 生态跟版」的月度更新，没有架构层面的变化，但有一处需要检查配置的破坏性变更。
