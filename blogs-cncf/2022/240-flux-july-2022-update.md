# Flux 2022 年 7 月月报：v0.32 转向 OCI 与统一 Git 实现

> 原文标题：Flux July 2022 update
> 原文链接：https://www.cncf.io/blog/2022/08/09/flux-july-2022-update/
> 发布日期：2022-08-09

---

## 核心要点

- Flux v0.32.x 定于 8 月初发布，为 Kubernetes manifest 增加 OCI 支持，并继续增强已发布的 Helm OCI 支持；Cosign 签名验证要等到后续版本。
- 同一版本正式下线 `libgit2` Unmanaged Transport，改用 Managed Transport 并设为其默认实现，该特性从实验状态毕业，用户升级即可，无需改动配置。
- Flagger 1.22 支持用 KEDA ScaledObject 替代 HPA 做扩缩容，新增 `.spec.service.appProtocol` 字段，并修复了 Contour 的两处查询与注解 bug。
- Azure GitOps 已在 AKS 与 Azure Arc-enabled Kubernetes 上正式支持 Flux v2（GA），同一套托管 Flux 可跨 Azure、本地和多云集群使用。
- Flux 文档新增安全最佳实践清单与 Troubleshooting cheatsheet；`fluxcd/webui` 项目已归档，官方推荐的 UI 替代方案是 Weave GitOps 与 Grafana dashboard。

## 导读

这篇是 Flux 项目 2022 年 7 月的月度进展汇总，回答的是「这个月 Flux 家族发生了什么、下一个版本会带来什么、我该不该现在动手」。结论集中在两件事上：v0.32 把 Kubernetes manifest 也纳入 OCI 分发，同时用 Managed Transport 彻底替掉 `libgit2`，两者都属于「升级后自动生效」的改动。读完你能拿到各子项目（Flagger、tf-controller、Weave GitOps、Azure GitOps）的具体版本号与变更清单，以及文档、生态页和 UI 方案的最新动向。

---

随着 Flux 项目家族及其社区不断壮大，我们希望每个月都向你汇报已经落地的内容、可用于集成的新能力，以及你可以从哪里参与进来。往期更新可看[这里](https://fluxcd.io/blog/2022/03/february-update/)。

现在是 2022 年 8 月初，我们一起来回顾 7 月发生了什么——事情相当多！

## Flux 家族动态

### 下一个 Flux 版本：OCI Helm 改进与统一的 Git 实现

整个 Flux 团队都在为计划于 8 月初发布的 v0.32.x 版本忙碌。我们规划的大量改动已经合入，你可以期待的是：为 Kubernetes manifest 提供 OCI 支持，以及对已经发布的 Helm OCI 支持的进一步增强。对 Cosign 的支持本次还不会包含进来，会在后续版本提供。

现在为 [OCI 支持](https://github.com/fluxcd/flux2/issues?q=rfc-0003)提供早期反馈还不算晚，我们仍然需要更多用户的参与和反馈，才能确保这个特性可以正式发布。

我们计划在这个版本里正式下线 `libgit2` Unmanaged Transport，用它替代为新的 Managed Transport（它将不再是实验特性，而是默认实现）。

对最终用户来说，这次传输层升级应当是无感且平滑的。我们希望 Flux 用户能感觉到更稳定，但除了升级本身，不需要做任何改动就能享受到这次升级带来的好处。

> 💡 **译注**：Unmanaged Transport 是在进程内直接链接 `libgit2` 完成 git 操作，凭据助手、代理、私有 CA 这些环节都得由 Flux 自己实现一遍，和企业内网里五花八门的 Git 服务端配置很容易对不上；Managed Transport 改为调用系统里已安装的 `git` 二进制。所以「无需改动」的真正含义是：以前需要写进 Flux 配置的凭据/代理行为，现在收敛到系统 git 的既有配置里，运维模型反而更简单。

### 安全动态

当我们开始撰写关于 [Flux 安全](https://fluxcd.io/tags/security/)的内容后，大家开始问我们更多关于如何确保 Flux 部署安全的问题。我们很高兴地宣布，我们已经在网站上记录了 [Flux 安全最佳实践](https://fluxcd.io/docs/security/best-practices/)。它附带一份简单的检查清单，你可以照着逐条确认自己是否已经落实。你也可以继续深入，展开文本块来更好地理解背后的理由与背景。

如果你有任何问题或反馈，请告诉我们——我们很乐意继续扩充这一节。

### Flagger 1.22 带来 KEDA 支持

这个 Flagger 版本是个大版本。它支持用 KEDA ScaledObject 作为 HPA 的替代方案。[KEDA](https://keda.sh/) 是一个 CNCF 孵化项目，例如在 Azure 上就有支持。可以看看我们的[教程](https://docs.flagger.app/tutorials/keda-scaledobject)，了解如何与 Flagger 配合使用。

本次发布的其他改进包括：

- 现在可以用 `.spec.service.appProtocol` 字段指定 Flagger 生成的服务的 [appProtocol](https://kubernetes.io/docs/concepts/services-networking/service/#application-protocol)。
- 修复了 Contour prometheus 查询在服务名被覆盖时的 bug，以及 Contour `HTTPProxy` 注解相关的 bug。
- 更新了 Alibaba ServiceMesh 的安装指南。

完整改进与修复列表见 [1.22.0](https://github.com/fluxcd/flagger/blob/main/CHANGELOG.md#1220) 与 [1.22.1](https://github.com/fluxcd/flagger/blob/main/CHANGELOG.md#1221) 的 changelog。

### Flux 生态

#### Flux Subsystem for Argo

团队发布了 Flux Subsystem for Argo，将其 rebase 到 Argo CD v2.2.11，该版本包含许多严重的安全修复。他们验证了这个版本的 FSA 可以配合较新的 Flux 版本工作，包括 Flux v2 0.31.4。

#### Terraform-controller

作者们此前一直在定位 TF controller 的性能瓶颈。现在瓶颈已经确认，他们得以开始重写证书轮转（certification rotation）组件，以提升控制器性能。性能改进预计在 8 月中旬落地。

他们[最新的 0.10.0 版本](https://github.com/weaveworks/tf-controller/releases/tag/v0.10.0)包含以下改进：

- 增加对 Terraform Enterprise 的支持
- 实现资源清单（resource inventory）
- 改进安全性，使镜像可用于 Weave GitOps Enterprise
- 重新实现证书轮转器
- 修正 IRSA 文档
- 将 Kubernetes 库升级到 v0.24.3、`go-restful` 升级以修复 CVE-2022-1996
- 为 /debug/pprof 端点增加 pprof
- 修复竞态条件，确保 gRPC client 与 runner 使用相同的 TLS

#### VS Code GitOps 扩展

在之前的月度更新里，我们谈到过基于 Flux 的 VS Code GitOps 扩展。如果你一直想看看它的实际效果、了解它能为你做什么，可以看我们最近的博客文章，其中有 [GitOps Days 上的 VSCode 扩展演示](https://fluxcd.io/blog/2022/07/gitopsdays-vscode-extension-demo/)。

#### Weave GitOps

团队正在推进 Weave GitOps OSS 的新版本。在最新的 [v0.9.1](https://github.com/weaveworks/weave-gitops/releases/tag/v0.9.1) 版本中，他们做了一些易用性改进。很高兴你问了——这是 Weave GitOps OSS 中的一个 CLI 命令，能让上手 Flux 与 GitOps 的过程更简单。此外，它还允许你在配置集群时获得实时反馈。他们的目标是让刚接触 Kubernetes 和 GitOps 的人也能轻松上手。他们正在寻找 beta 测试者，如果你认识可能感兴趣的人，请让他们在[这里](https://forms.gle/dkHhoZfwaLv52RM17)报名。

在企业版方面，他们即将增强并扩展 Flux 的租户模型，让用户能够用可版本化的声明式 YAML 创建租户。这让平台团队可以用边界（boundary）创建隔离的租户，用单一工具定义允许的来源、目标，以及 RBAC 与策略。

#### Azure GitOps

Azure GitOps 现在在 Azure Kubernetes Service（AKS）和 Azure Arc-enabled Kubernetes（Arc K8s）集群上支持 Flux v2（[博客文章](https://techcommunity.microsoft.com/t5/azure-arc-blog/announcing-general-availability-for-gitops-with-flux-v2-in-azure/ba-p/3408051)）。Azure 让客户在所有集群上——Azure、本地、多云——使用同一套托管 Flux 服务来完成集群配置与应用部署。Azure 团队与 Weaveworks 紧密合作以改进上游 Flux（例如多租户能力），并延续这一合作关系。

#### Flux 生态的新增内容

我们重新设计了[生态页](https://fluxcd.io/ecosystem/)！在此之前，我们只是简单地列出那些简化 Flux 使用或扩展 Flux 功能的工具、扩展和集成。

过去缺失的是很多公司把 GitOps 以产品和服务的形式带给用户所做的出色工作。现在我们展示了这些产品的列表，以及对授权使用 logo 的公司展示其 logo。如果你正在寻找一套完整的 GitOps 方案，去看看！

用户社区里另一个大话题是 UI。我们现在增加了一个带截图的专区，让你清楚了解有哪些选择，以及它们如何简化你的工作流。

我们知道有些生态条目可能缺失——如果你发现了，请提交 PR，我们希望这个页面持续增长！

## 近期与即将举行的活动

把 Flux 的新特性和进展及时同步给你、并让你能简单看到我们的工作在真实环境中的效果、与工程师直接交流，这很重要。

### 近期活动（ICYMI）📺

我们很庆幸拥有如此庞大的用户、贡献者和集成者社区，有这么多人都乐于分享自己的经验。7 月有几场分享我们想特别提一下。

看看最近 Kingdon Barrett 和 Priyanka Ravi 参与的 CNCF 直播：[Enhance your GitOps Experience with Flux Tools & Extensions](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-enhance-your-gitops-experience-with-flux-tools-extensions/)。

除此之外，我们最近开始在博客文章中讨论上个月 GitOps Days 上的多场精彩演讲。看看这些文章——它们包含演讲摘要，也附有视频：

- Weaveworks Blog：[GitOps Days 2022 recap: major clouds & vendors offering GitOps with Flux](https://www.weave.works/blog/gitops-days-2022-recap-major-clouds-vendors-offering-gitops-with-flux)
- CNCF Blog：[How to apply GitOps to everything with Crossplane and Flux](https://www.cncf.io/blog/2022/07/26/how-to-apply-gitops-to-everything-with-crossplane-and-flux/)
- CNCF Blog：[Keep calm and trust A/B testing with Flux, Flagger, and Linkerd](https://www.cncf.io/blog/2022/07/21/keep-calm-and-trust-a-b-testing-with-flux-flagger-and-linkerd/)
- CNCF Blog：[GitOps with Flux at Safaricom](https://www.cncf.io/blog/2022/07/28/gitops-with-flux-at-safaricom/)

如果我们遗漏了任何值得关注的内容，请告诉我们，我们会在下一篇中补上！

### 即将举行的活动 📆

我们很高兴地宣布 8 月有几场活动——来听听 Flux 与 GitOps 最佳实践，认识团队，加入我们的社区。

[CNCF 直播（8 月 17 日），嘉宾 Kingdon Barrett](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-vscode-and-flux-testing-the-new-unreleased-oci-repository-feature/)

> Flux 项目仍在活跃开发中，按 GA 路线图计划加入 OCI 配置。Flux 的另一项进展是新的 VSCode 扩展，它为 Flux 提供了一个便捷的界面，有助于减少在编辑器和终端之间切换的摩擦，缓解上下文切换给开发者专注力带来的负担。
>
> Flux 维护者 Kingdon Barrett 将演示 Flux 新 OCI 特性的预发布版本，以及在该特性仍处于预发布阶段时访问它的便捷方式，以便你能提供 Flux 维护者所需的反馈，让这个特性取得成功！
>
> Kingdon Barrett

### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依旧是参与 Flux 的最佳方式之一。这是一种友好且欢迎新人的方式，可以了解更多关于贡献以及 Flux 作为项目如何组织的内容。

接下来的日期是：

- [2022-08-10 12:00 UTC, 14:00 CEST](https://www.meetup.com/de-DE/weave-user-group/events/wvhvvsydclbnb/)
- [2022-08-24 12:00 UTC, 14:00 CEST](https://www.meetup.com/de-DE/weave-user-group/events/wvhvvsydclbgc/)

我们对主题很灵活，通常会跟随小组或演讲者的兴趣。如果你想以任何一种身份参加，直接来就好；如果有问题，可以在 Slack 上联系 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个运行在 Kubernetes 之外的本地 Git 服务器，以一种真实但简单的方式支持离线开发，不依赖 GitHub 或其他托管服务。

## 其他动态

### 网站与文档动态

#### Flux 采用者致谢

我们很高兴地宣布，以下 Flux 采用者已经站出来把自己加到了我们的网站上：[Mintmesh](https://www.mintmesh.ai/) 和 [SenseLabs](https://senselabs.de/)。

如果你还没有这么做，请[按这里的说明](https://fluxcd.io/adopters/)操作，或者给我们发消息，我们会帮你加上。这不仅让我们有机会认识你、欢迎你加入社区，也能极大地鼓舞团队士气——知道 Flux 在全世界被用在哪些地方。

#### 更多文档与网站动态

我们新增了一份[故障排查速查表](https://fluxcd.io/docs/cheatsheets/troubleshooting/)！这是社区长期以来的需求，我们很想听听你的反馈！你和你的团队处理线上事故时用什么？是 playbook 吗？你希望 Flux 文档在事故管理与故障排查方面提供什么？

我们一直在改进文档和网站——以下是最近落地的一些小改动：

- 新用例：[GitHub Actions Basic App Builder](https://fluxcd.io/docs/use-cases/gh-actions-app-builder/)：
  这份指南展示了如何以最基础的方式配置 GitHub Actions，为分支上每个新提交、PR 或 tag 构建镜像，让 Flux 的自动化可以直接使用，并对开发和生产环境分别做了考虑。
  文中给出一个 GitHub Actions workflow 的几种变体，主题只有一个：Flux 对 CI 的唯一硬性要求是 CI 构建并推送镜像。所以这份文档就只讲这一件事。
- 我们扩充了 Azure 相关文档，加入[在 Azure Container Registry 中使用 Helm OCI](https://fluxcd.io/docs/use-cases/azure/#using-helm-oci-with-azure-container-registry)。
- Flagger 动态！我们把网站文档更新到最新的 Flagger（1.22）版本。新增了如何用 [KEDA ScaledObject 做金丝雀分析](https://fluxcd.io/flagger/tutorials/keda-scaledobject/)的教程。此外安装指南也做了更新，特别是[在 Alibaba ServiceMesh 上安装 Flagger](https://fluxcd.io/flagger/install/flagger-install-on-alibaba-servicemesh/)的说明被大幅简化。
- 我们更新了 fluxcd.io 首页的资源区，展示覆盖 Flux 领域更广的最新内容。
- 我们升级到更新版本的 Docsy 主题，这让我们可以去掉一些自己的定制。同时我们也升级到了新版本的 Algolia API——这应该能带来更好的搜索结果。
- 以及许多其他小改进。

非常感谢以下为文档和网站做出贡献的同学：Paulo Gomes、Kingdon Barrett、Ihor Sychevskyi、Max Jonas Werner、Santosh Kaluskar、Stefan Prodan、Hidde Beydals、Jonathan Innis、Soulé Ba、Stacey Potter、@chengleqi 和 @kirankldevops。

### Flux Web UI 归档

[fluxcd/webui 项目已归档](https://github.com/fluxcd/webui/pull/65)。它在 2020 年 11 月到 2021 年 6 月期间处于活跃开发状态，但遗憾的是没能维持下去。因此我们觉得有必要把用户引导到以下 Flux UI 替代方案。

1. [Weaveworks](https://www.weave.works/) 在 [weave-gitops](https://github.com/weaveworks/weave-gitops) 项目下提供了一套免费开源的 Flux GUI

你可以用 Flux 的 HelmRelease 安装 Weave GitOps UI，详情见 [Weave GitOps 文档](https://docs.gitops.weave.works/docs/getting-started/)。

2. Flux 社区维护了一系列用于监控 Flux 的 Grafana dashboard。

安装 Flux Grafana dashboard 的方法见 [Flux 文档的监控章节](https://fluxcd.io/docs/guides/monitoring/)。

### Flux 新项目成员：Ihor Sychevskyi

我们非常高兴地欢迎 Ihor Sychevskyi 成为 Flux 家族的项目成员。过去几个月里，Ihor 一直在很多地方改进我们的网站。各处很多小的 UI 问题都属于这一类，如果你在移动端访问 fluxcd.io，会发现站点一直在变好！

向 Ihor 学习：如果你曾为 Flux 做过贡献，并且有兴趣成为 Flux 项目成员，请看[我们的治理文档](https://github.com/fluxcd/community/blob/main/community-roles.md#project-member)。

## Flux 项目事实

我们非常自豪于我们共同构建的东西。我们想重申一些关于 Flux 的事实——它们某种程度上就是我们对 Flux 的使命宣言。

1. 🤝 Flux 同时为应用和基础设施提供 GitOps。Flux 和 Flagger 以金丝雀、特性开关和 A/B 发布方式部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只需推送到 Git，剩下的交给 Flux。Flux 通过自动调谐（reconciliation）实现应用部署（CD），并借助 Flagger 实现渐进式交付（PD）。Flux 甚至能为你把改动推回 Git，实现容器镜像的自动更新（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协同工作：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用 s3 兼容的 bucket 作为来源）、所有主流容器镜像仓库，以及所有 CI workflow 提供方。
4. 🔒 Flux 在设计上考虑安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。可阅读我们关于安全考量的更多内容。
5. ☸️ Flux 可用于任何 Kubernetes 和所有常见 Kubernetes 工具链：Kustomize、Helm、RBAC 以及策略驱动的校验（OPA、Kyverno、准入控制器），因此可以自然融入。
6. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。借助 Cluster API，多集群基础设施与应用开箱即用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群中的应用、自行创建额外集群，并管理集群的生命周期与集群组（fleet）。
7. 📞 Flux 能告警和通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只需「git push」，就能在 Slack 和[其他聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常可爱、非常容易合作的社区！我们欢迎任何形式的贡献者。Flux 的组件都基于 Kubernetes 的 controller-runtime，因此任何人都可以贡献，功能也很容易被扩展。

## 结束语

如果你喜欢读到的内容并希望参与进来，这里有一些不错的方式：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2022-08-03 或 2022-08-11。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道与我们交流
- 参与[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你完全不熟悉 Flux，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

期待与你一起工作。

---

## 总结

- **本次升级的核心是「换底座」而非「加功能」**：v0.32 用 Managed Transport 替掉 `libgit2` Unmanaged Transport，并把它设为默认值。用户侧不需要改配置，但团队应当准备好系统里可用的 `git` 二进制及其凭据/代理配置，这才是升级后真正生效的地方。
- **OCI 是 Flux 分发模型的下一步，但不要急着上生产**：Kubernetes manifest 的 OCI 支持仍在征集早期反馈，Cosign 支持明确推迟。想用 OCI + 签名验证闭环的团队，至少还要再等一个版本。
- **Flagger 1.22 的 KEDA 支持解决的是「扩缩容与灰度不在同一套指标上」的问题**：用 ScaledObject 替代 HPA，可以把事件驱动的扩缩（如队列长度）直接接入金丝雀分析，但要注意 Flagger 只负责流量与验证，指标采集仍由 KEDA 的 scaler 负责。
- **Azure GitOps 的 GA 意味着托管式 Flux 进入了「多云同一套控制面」阶段**，对已经在用 AKS/Arc 的团队，自建 Flux 的运维成本可以省下来；代价是升级节奏跟随云厂商。
- **UI 与生态是易被忽略的两块**：`fluxcd/webui` 已归档，别再按老教程部署；需要 UI 就用 Weave GitOps 或 Grafana dashboard。生态页扩容也说明选型前值得先去那里看是否有现成集成。
- 容易踩的坑：把「无需改动」理解成「可以跳过验证」——传输层是 Flux 与 Git 服务端交互的唯一通道，升级后应先在一个非生产集群确认克隆、拉取、私有仓库鉴权三条路径都正常。

一句话概括：这是一个以传输层替换为骨架、OCI 为方向的版本，功能增量不大，但换掉的是每天都要跑的 Git 通道。
