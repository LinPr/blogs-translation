# Flux 2023 年 4 月更新

> 原文标题：Flux April 2023 Update
> 原文链接：https://www.cncf.io/blog/2023/05/10/flux-april-2023-update/
> 发布日期：2023-05-10
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux **v2.0.0-rc.1** 发布，是 GA 前的第一个候选版本；GitOps 相关 API（`GitRepository`、`Kustomization`、`Receiver`）从 `v1beta2` 提升为 `v1`。
- 同时给 Flux controller 增加了**水平扩展与分片（sharding）能力**，并提供新的 Sharding Cheatsheet。
- 支持从 ACR 拉取 OCI 制品、以及解密 Azure Vault 密钥时使用 **Azure Workload Identity** 认证；GitLab bootstrap 支持生成 **GitLab Deploy Token**。
- `v1` 与 `v1beta2` 向后兼容，但删除了若干已弃用字段（如 `.spec.gitImplementation`、`.spec.validation`、`.spec.patchesStrategicMerge`）；**beta 版本将在 6 个月后移除**。
- ⚠️ Flux Go Module 的主版本升到 **v2**，`go.mod` 需改为依赖 `github.com/fluxcd/flux2/v2`。
- Flagger **1.30.0** 修复了 `spec.service.apex` 元数据不同步、以及 `--include-label-prefix` 未指定时标签错误复制的问题，并与 helm-controller 的漂移检测兼容。

## 导读

这是 Flux 的月度例行更新，但 2023 年 4 月这一期的主角只有一个：v2.0.0-rc.1。它把三个核心 API 推到 `v1`，意味着字段与语义已经冻结，此后只剩 GA 的收尾工作；同一版还带来分片能力，解决的是「大规模集群上单个 controller 撑不住」这个长期抱怨。文章除了列出 API 删了哪些字段，还给了两条升级路径和半年倒计时——这才是这份更新里最需要立刻行动的部分。除此之外，Flagger 的 bug fix、Weave GitOps 的两个版本、terraform-controller 的 breaking change、以及 Flamingo 的新预览版，构成了本期生态面的全貌。

---

随着 Flux 家族项目及其社区不断成长，我们希望每个月都告诉你：哪些功能已经落地、有哪些新能力可以集成、以及你可以从哪里参与进来。上一期更新见[这里](https://fluxcd.io/blog/2023/04/march-2023-update/)。

现在是 2023 年 5 月初——我们一起回顾四月发生了什么，内容相当多！

## Flux 家族的新消息

### Flux v2.0.0 候选版本（release candidate）

这是 Flux v2.0 GA 的第一个候选版本 🎉。

建议用户升级以获得最佳体验。我们也非常欢迎反馈！

Flux v2.0.0-rc.1 把 GitOps 相关的 API 提升到 `v1`，并为 Flux controller 增加了[水平扩展与分片能力](https://fluxcd.io/flux/cheatsheets/sharding/)。

此外，RC.1 支持在从 ACR 拉取 OCI 制品、以及用 Azure Vault 解密密钥时使用 Azure Workload Identity 认证。GitLab 的 Bootstrap 也扩展了[生成 GitLab Deploy Token](https://fluxcd.io/flux/installation/#gitlab-and-gitlab-enterprise)的能力。

非常感谢所有帮助完成本次发布的 Flux 贡献者！

也要特别感谢 GitLab 团队对 Flux 的首次贡献！

本次发布带来了我们想在此强调的 API 变更：

- `GitRepository` v1
- `Kustomization` v1
- `Receiver` v1

[GitRepository](https://fluxcd.io/flux/components/source/gitrepositories/) 这个 kind 从 v1beta2 提升到 v1（GA），已弃用的字段被移除。v1 API 与 v1beta2 向后兼容，但以下除外：

- 已弃用的字段 `.spec.gitImplementation` 被移除
- 未使用的字段 `.spec.accessFrom` 被移除
- 已弃用的字段 `.status.contentConfigChecksum` 被移除
- 已弃用的字段 `.status.artifact.checksum` 被移除
- `.status.url` 被移除，改用绝对的 `.status.artifact.url`

[Kustomization](https://fluxcd.io/flux/components/kustomize/kustomization/) 这个 kind 从 v1beta2 提升到 v1（GA），已弃用的字段被移除。API 新增了一个可选字段 `.spec.commonMetadata`，用于给属于某个 Kustomization 的所有资源设置 label 和/或 annotation。v1 API 与 v1beta2 向后兼容，但以下除外：

- 已弃用的字段 `.spec.validation` 被移除
- 已弃用的字段 `.spec.patchesStrategicMerge` 被移除（由 `.spec.patches` 取代）
- 已弃用的字段 `.spec.patchesJson6902` 被移除（由 `.spec.patches` 取代）

[Receiver](https://fluxcd.io/flux/components/notification/receiver/) 这个 kind 从 v1beta2 提升到 v1（GA）。v1 API 现在支持用 `.spec.resources.matchLabels` 触发多个资源的 reconcile。v1 API 与 v1beta2 向后兼容，没有字段被移除。

要把 Flux 从 `v0.x` 升级到 `v2.0.0-rc-1`，你可以重新运行 [flux bootstrap](https://fluxcd.io/flux/installation/#bootstrap-upgrade)，或者使用 [Flux GitHub Action](https://github.com/fluxcd/flux2/tree/main/action)。

要把 API 从 v1beta2 升级，在部署好新的 CRD 与 controller 之后，修改 Git 里的清单：

- 在包含 `GitRepository` 定义的 YAML 文件里把 `apiVersion` 设为 `source.toolkit.fluxcd.io/v1`，并删除其中的已弃用字段（如果有）
- 在包含 `Kustomization` 定义的 YAML 文件里把 `apiVersion` 设为 `kustomize.toolkit.fluxcd.io/v1`，并删除其中的已弃用字段（如果有）
- 在包含 Receiver 定义的 YAML 文件里把 `apiVersion` 设为 `notification.toolkit.fluxcd.io/v1`

在清单里提升 API 版本可以逐步进行。但建议不要拖延，因为 beta 版本将在 6 个月后被移除。

下图是按这个顺序推进时的迁移路径——注意「部署新 CRD 与 controller」必须发生在改清单之前，否则 `v1` 版本的资源会找不到定义。

{{< figure src="/images/posts/cncf/399-flux-april-2023-update/01-v1-migration.svg"
    caption="Flux v2.0 的 API 迁移顺序：先落地 v1 CRD 与 controller，再逐个仓库改清单的 apiVersion，beta 版本保留 6 个月作为回滚窗口。" >}}

⚠️ 注意，本次发布把 Flux Go Module 的主版本更新到 v2。请更新你的 `go.mod`，改为依赖 `github.com/fluxcd/flux2/v2`，模块文档见 [pkg.go.dev](https://pkg.go.dev/github.com/fluxcd/flux2/v2)。

新文档：

- API：[GitRepository v1](https://fluxcd.io/flux/components/source/gitrepositories/)
- API：[Kustomization v1](https://fluxcd.io/flux/components/kustomize/kustomization/)
- API：[Receiver v1](https://fluxcd.io/flux/components/notification/receiver/)

### Flagger：bug fix 版本 1.30.0 上线

本次发布修复了一个与「生成对象的元数据没有按 `spec.service.apex` 中指定的元数据更新」有关的 bug。此外还修复了另一个 bug：当没有为 `--include-label-prefix` 提供值时，label 会被错误地从 canary deployment 复制到 primary deployment。本次发布还让 Flagger 与 Flux 的 helm-controller 漂移检测兼容。

### Flux 生态

#### Weave GitOps

Weave GitOps 最近发布了两个新版本 v0.21.2 和 v0.22.0，为社区带来了多项增强与修复。

在 [v0.21.2](https://github.com/weaveworks/weave-gitops/releases/tag/v0.21.2) 中，发布内容包括客户端 apply（更好的交互性）、非 session 模式下移除 runs、导航图标的自定义 SVG、UI 中的健康检查等。除了这些增强，修复项包括解决 dashboard reconcile 问题以及 URL 检查正则。

在 [v0.22.0](https://github.com/weaveworks/weave-gitops/releases/tag/v0.22.0) 中，增强包括对字符串的 group claim 支持、用于 impersonation 的 OIDC 前缀支持、更多健康检查，以及 GitOps Run 对 `.sourceignore` 的支持。修复项涉及并发 ID token 刷新、clean-up 流程问题，以及 YAML NPM 包中的漏洞。

Weave GitOps Enterprise 引入了 v0.21.2 与 v0.22.0，带来新功能与改进。在 v0.21.2 中，用户可以在 UI 里查看 leaf 集群上的 GitOpsSets，体验了 GitOpsSets 不更新 `ConfigMaps` 这一 bug 的修复，并可用「View Open Pull Requests」按钮选择任意 `GitRepository`。增强包括更新 GoToOpenPullRequest 按钮、扩展 unwatch cluster 逻辑以改善资源管理。UI 现在在 secret 详情页提供了同步 external secret 按钮。

在 v0.22.0 中，引入了新的 Explorer 后端，为 Weave GitOps Enterprise 提供更好的可扩展性。Explorer 现在支持 Flux source，Applications UI 与 Sources UI 可以配置为使用 Explorer 后端，以获得更好的使用体验。

GitOpsSets 增强了对数字与 object chunk 的模板化能力，集群 bootstrap 现在会同步 secret 而无需等待 ControlPlane 就绪。Explorer collector 使用 impersonation，并新增了一个 feature flag，用于以 query service 后端替换 Applications 与 Sources。修复项包括 Git 认证检查、非确定性的 GitRepository 模板应用，以及在不同 URL 格式下对「View Open PRs」的更好支持。

文档更新包括：如何配置 Weave GitOps Enterprise 在 Azure DevOps 中创建 PR、raw template 与 chart path 的用户指南。此外，更新还覆盖了密钥管理、使用私有 Helm 仓库，以及前端开发流程的改进。

你可能还会对这篇关于[如何把 Weave GitOps 用作你的 Flux UI](https://fluxcd.io/blog/2023/04/how-to-use-weave-gitops-as-your-flux-ui/) 的博客感兴趣。

#### Terraform-controller

团队最近发布了 [Terraform Controller](https://github.com/weaveworks/tf-controller) v0.15.0-rc.1，支持 Flux v2.0.0-rc.1。这次更新带来显著改进，让我们离 Flux GA 更近一步。

⚠️ 重要提示：⚠️ 本次发布有需要注意的 breaking change：

- Terraform Controller 现在使用 API 版本 `v1alpha2`，`v1alpha1` 已弃用。
- 该版本与 Flux v2 v0.41.x 及更早版本不兼容。

#### Flux Subsystem for Argo

团队最近放出了新版 [Flamingo](https://github.com/flux-subsystem-argo/flamingo) 的预览，这是一个强大的 Argo CD 即插即用扩展，能在任何 Argo CD 环境中把 Flux 无缝集成为 GitOps 引擎。

现在可以在 Argo CD UI 与 Weave GitOps（Flux 的 UI）之间切换，Flamingo 希望通过这种集成把 DevOps 与 GitOps 的用户体验提升到下一个层次。

你可能还会对 Weaveworks 博客上这篇关于 Flamingo 的[博客](https://www.weave.works/blog/flamingo-expand-argo-cd-with-flux)感兴趣。

#### Flux 生态的新成员

AWS Labs 推出了新项目 [`awslabs/aws-cloudformation-controller-for-flux`](https://github.com/awslabs/aws-cloudformation-controller-for-flux)。这是一个用于管理 AWS CloudFormation stack 的 Flux controller，帮你把 CloudFormation 模板存进 Git 仓库，并借助 Flux 自动把模板变更同步到 AWS 账户中的 CloudFormation stack。

可以看看[演示与示例](https://github.com/awslabs/aws-cloudformation-controller-for-flux#demo)。

## 近期与即将举行的活动

把你与 Flux 的新功能、新进展保持同步很重要，我们也希望提供简单的方式让你看到我们的工作成果、并与我们的工程师交流。

### cdCon + GitOpsCon North America 2023

[cdCon + GitOpsCon NA 2023](https://events.linuxfoundation.org/cdcon-gitopscon/) 只剩几天了，将于 5 月 8–9 日在加拿大温哥华举行。Flux 团队当然会在现场聊各种 GitOps 话题！

以下是我们日程上的内容：

- [Niki Manoledaki、Al-Hussein Hameed Jasim：评估 GitOps 架构的能源足迹：一份基准分析](https://sched.co/1Jp7y)
- [Liz Fong 与 Tamao Nakahara：用 Flux 与 ARM64 实现 GitOps 可持续性](https://sched.co/1Jp8G)
- [Peter Tran 与 Nader Ziada：用 Flux 与 Carvel 交付多云应用](https://sched.co/1Jp8h)
- [Juozas Gaigalas：正确的平台工程：安全、可靠、可扩展的多租户 GitOps](https://sched.co/1K9a3)
- [Josh 与 Neeta：多租户——自建 vs「采购」：Zcaler 的历程](https://sched.co/1JpAp)
- [Mohamed Ahmed、Dan Small：高安全、零连接与气隙云：用 Open Component Model 与 Flux 交付复杂软件](https://sched.co/1Jp9Q)
- [Peter Wörndle：在电信场景中用 kpt、GitLab 与 Flux 工作流管理软件升级](https://sched.co/1Jp9N)
- [Paulo Frazão：GitOps 与 Pi](https://sched.co/1JpBJ)
- [Bryan Oliver：变革时刻的 Flux——用 K8s Golang SDK 与 Flux API 自动修复并部署基础镜像中的 CVE](https://sched.co/1JpAF)
- [Kingdon Barrett：奇特的运行时目标：Kubernetes 上的 Ruby 与 Wasm，以及 GitOps 交付流水线](https://sched.co/1JpBS)
- [Priyanka Ravi：用 Terraform + Flux + EKS 自动化：让你的部署更上一层](https://sched.co/1JpAd)
- [Leigh Capili：人 > 流程 > GitOps](https://sched.co/1JpBh)
- [Ivan 与 Tamao：面向非 Kubernetes 用户的 Kubernetes 能力](https://sched.co/1JpAy)
- [Priyanka Ravi、Viktor Nagy：GitLab + Flux！](https://sched.co/1JpBk)
- [Dan Garfield、Priyanka Ravi、Mark Waite、Andrea Frittoli 与 Lori Lorusso：Keynote 环节：毕业项目圆桌](https://sched.co/1Js9F)

### OSS Summit North America 2023

[Open Source Summit NA 2023](https://events.linuxfoundation.org/open-source-summit-north-america/) 将于 5 月 10–12 日在加拿大温哥华举行。它承载了大量子会议，其中许多你都能看到 Flux 的身影。

以下是我们期待的几场：

- [Liz Fong 与 Tamao Nakahara：用 Flux 与 arm64 实现 GitOps 可持续性](https://sched.co/1K63h)
- [Kingdon Barrett：奇特的运行时目标：Kubernetes 上的 Ruby 与 Wasm，以及 GitOps 交付流水线](https://sched.co/1K55z)
- [Tamao：把社区多元与包容当作业务指标（而不只是感觉良好的手段）](https://sched.co/1K57j)
- [Kingdon + Will Christensen：微服务与 WASM，我们到了吗？](https://sched.co/1K57U)
- [Mathieu Benoit：用 Sigstore Cosign 保护 Kubernetes 清单，你有哪些选择？](https://sched.co/1K5Ek)
- [Juozas Gaigalas：像云原生专家一样做开发驱动的自动化部署（即使你是新手）](https://ossna2023.sched.com/event/1K5Eb)
- [Gergely Brautigam、Gerald Morrison：用 Open Component Model 与 GitOps 交付安全合规的软件组件](https://sched.co/1K5Fx)
- [Mathieu Benoit：把 Kubernetes 清单打包成容器镜像并部署](https://sched.co/1K5Fx)
- [Priyanka「Pinky」Ravi：用 Terraform + Flux 自动化](https://sched.co/1Lf96)

### 近期活动（ICYMI）📺

拥有如此庞大的用户、贡献者与集成者社区，我们深感幸运，而且很多人都乐于分享自己的经验。四月有几场演讲我们想特别提一下。

#### CloudNativeCon / KubeCon EU 2023

CloudNativeCon / KubeCon 对我们来说是最重要的活动，因为它是结识贡献者、朋友、最终用户以及一般感兴趣的人的好场所。活动非常繁忙，幸运的是 Flux 团队大规模到场，所以我们能回应所有请求。

我们以 Flux 项目会议开场，会上有 4 小时的维护者更新、大量问答时间、故事分享，也是彼此熟识的好机会。

接下来是 CNCF 毕业项目更新，[这里](https://www.youtube.com/watch?v=yit0zu8g_O4&t=76s)是 Flux 更新部分的时间戳。

很多人都想听我们如何看待 Flux 在 OCI 世界里的用法。幸运的是 Hidde 和 Stefan 就此做了一场演讲：

> 在 KubeCon EU 上，[@hiddeco](https://twitter.com/hiddeco?ref_src=twsrc%5Etfw) 和我聊了 [@fluxcd](https://twitter.com/fluxcd?ref_src=twsrc%5Etfw) 在 Git 之外的可能性，以及 Flux 的 OCI 制品如何简化 [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash&ref_src=twsrc%5Etfw) 的持续交付。
>
> 录像见 YouTube <https://t.co/HhOJSpTmzq>
>
> — Stefan Prodan (@stefanprodan) [2023 年 5 月 2 日](https://twitter.com/stefanprodan/status/1653382756431175681?ref_src=twsrc%5Etfw)

我们感谢 Cloud Native Computing Foundation 为 Argo 和 Flux 安排了毕业庆典——这两个几乎同时毕业的 GitOps 方案！每个人都有纸杯蛋糕！

最后是一场精彩的圆桌，参与者有 Weaveworks 的 Priyanka Ravi、Red Hat 的 Christian Hernandez、Strålfors 的 Filip Jansson、Amesto Fortytwo 的 Roberth Strand、VMware 的 Leigh Capili。

他们都在聊「GitOps 如何改变了我们，也能改变你们！」。Priyanka「Pinky」、Leigh 和 Roberth 都是 Flux 的老朋友。

还要非常感谢 Cloud Native Photo Crew，他们拍了[这些照片](https://www.flickr.com/photos/143247548@N03/)。

### 即将举行的活动 📆

我们很高兴地宣布五月将有多场活动——欢迎关注，了解更多 Flux 与 GitOps 最佳实践，认识团队并加入我们的社区。

#### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依旧是参与 Flux 的最佳方式之一。它友好、欢迎新人，是了解如何贡献以及 Flux 作为项目如何组织起来的好途径。

接下来的日期是：

- [2023-05-03 12:00 UTC, 14:00 CEST](https://fluxcd.io/#calendar)
- [2023-05-11 17:00 UTC, 19:00 CEST](https://fluxcd.io/#calendar)
- [2023-05-16 22:00 UTC, 0:00 CEST (+1)](https://fluxcd.io/#calendar)
- [2023-05-17 12:00 UTC, 14:00 CEST](https://fluxcd.io/#calendar)
- [2023-05-25 17:00 UTC, 19:00 CEST](https://fluxcd.io/#calendar)
- [2023-05-30 22:00 UTC, 0:00 CEST (+1)](https://fluxcd.io/#calendar)
- [2023-05-31 12:00 UTC, 14:00 CEST](https://fluxcd.io/#calendar)

我们对主题很灵活，通常跟着小组或讲者的兴趣走。如果你想以任何一种身份来参加，直接出现即可；如果有问题，可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 的演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个跑在 Kubernetes 之外的本地 Git 服务器，用真实又简单的方式支持离线开发，不依赖 GitHub 或其他托管服务。

## 其他消息

### Michael Fornaro 加入 Flux 成为项目成员

我们很高兴地宣布 [Michael Fornaro](https://github.com/xUnholy/) 已加入 Flux，成为[项目成员](https://github.com/fluxcd/community/blob/main/community-roles.md#project-member)。Michael 一直深度参与 Flux 社区，在 Slack 的 #flux 频道中提供宝贵帮助与支持，并参与 Flux Bug Scrub 会议。

Michael 与 Kingdon 合作，正在扩展 Bug Scrub 计划，最近启动了第一个 AEST 时段，以照顾东欧、印度、东南亚以及包括澳大利亚在内的其他地区的成员。

Michael 是 [Raspbernetes](https://github.com/raspbernetes) 的创始人，也是 [K8s@Home](https://github.com/k8s-at-home/) 的联合创始人，这两个组织都专注于在家庭环境中学习和支持 Kubernetes。该社区在 GitHub 与 [Discord](https://discord.gg/sTMX7Vh) 上存在感很强，Michael 在其中是有价值的贡献者。

### 写 Flux、讲 Flux 的人

我们很喜欢你们写 Flux、分享经验、写如何把 Flux 与其他软件集成的教程。跟我们说一声，我们就会在这一节里给出链接！✍

**Grafana Operator 博客：用 Flux 与 Kustomize 安装 grafana-operator**

grafana-operator 团队最近开始借助 Flux 的 artifact 能力，以 OCI 方式发布他们的 Kustomize 清单。作为其中一部分，他们写了一篇小博客，讲如何用 Flux 安装 grafana-operator，以及如何把 grafana dashboard 当代码来管理。

### 网站与文档的消息

#### Flux 采用者亮相

我们非常高兴地宣布，以下 Flux 采用者已经站出来，把自己加到了我们的网站上：[Alluvial](https://alluvial.finance/)、[Orange](https://orange.com/)、[Kiln](https://kiln.fi/)、[Tchibo](https://tchibo.de/)。

如果你还没这么做，[按这里的说明操作](https://fluxcd.io/adopters/)，或者给我们发个消息，我们会帮你加进去。这不仅让我们认识你、欢迎你加入社区，也让团队士气大振——知道 Flux 在世界各地被用在哪些地方。

#### 更多文档与网站消息

我们一直在改进文档与网站——以下是最近落地的几件小事：

- [内部文档](https://github.com/fluxcd/website/tree/main/internal_docs)，解释网站某些部分怎么用。
- 更新了 KubeCon EU 2023 与 Google Season of Docs 2023 的公告，以更好地支持这些活动！
- 文档更新，把已毕业的 API 迁移到 `v1`。
- 新文档：[Sharding Cheatsheet](https://fluxcd.io/flux/cheatsheets/sharding/)。
- [资源页](https://fluxcd.io/resources/)新增内容。
- 各处大量的修复与改进。

非常感谢这些为文档与网站做出贡献的人：Stefan Prodan、Max Jonas Werner、Daniel Favour、Hidde Beydals、Claire Liguori、David Blaisonneau、Eddie Zaneski、Jan Christoph Ebersbach、Mehdi Bechiri、Romain Guichard、Sanskar Jaiswal、Stacey Potter、Tim Rohwedder、harshitasao、lehnerj。

## Flux 项目事实

我们为我们共同构建的东西感到非常自豪。我们想重申一些 Flux 事实——它们某种程度上就是 Flux 的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 [Flagger](https://github.com/fluxcd/flagger) 以 canary、feature flag 和 A/B rollout 的方式部署应用。Flux 也能管理任何 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. 🤖 只需 push 到 Git，其余交给 Flux。Flux 通过自动 reconcile 实现应用部署（CD）以及（借助 [Flagger](https://github.com/fluxcd/flagger) 的）渐进式交付（PD）。Flux 甚至能替你回推到 Git，实现容器镜像的自动更新（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协作：Flux 可与你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用 s3 兼容的 bucket 作为 source）、所有主流容器镜像仓库配合，并[与 OCI](https://fluxcd.io/flux/cheatsheets/oci-artifacts/) 以及所有 CI 工作流提供方完整集成。
4. 🔒 Flux 在设计上考虑安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多内容见我们的安全考量。
5. ☸️ Flux 可与任何 Kubernetes 以及所有常见 Kubernetes 工具协作：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），所以它自然就位。
6. 🤹 Flux 做多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用借助 Cluster API 开箱可用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群中的应用，自己拉起额外集群，并管理集群的生命周期与集群舰队。
7. ✨ Dashboard 喜欢 Flux：无论你用的是某个 [Flux UI](https://fluxcd.io/ecosystem/#flux-uis--guis)，还是云厂商的托管产品，Flux 都有一个繁荣的集成与产品生态，它们都为你准备了很好的 dashboard。
8. 📞 Flux 能告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要「git push」，就能在 Slack 和[其他聊天系统](https://fluxcd.io/flux/components/notification/provider/)收到通知。
9. 👍 用户信任 Flux：Flux 是 CNCF 毕业项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
10. 💖 Flux 有一个非常容易合作的可爱社区！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 核心的 controller-runtime，所以任何人都能贡献，功能也很容易被扩展。

## 结束语

如果你喜欢读到的东西并想参与进来，这里有几个不错的途径：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2023-05-04 或 2023-05-10。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道和我们聊聊
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你是 Flux 全新用户，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈
- 社交媒体：关注 [Flux 的 Twitter](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

> 💡 **译注**：为什么这份月度更新里最该被认真对待的是「beta 版本 6 个月后移除」这句？因为它把一次「可选升级」变成了「有截止日期的迁移」。Flux 的 CRD 是集群里的长期对象：`GitRepository` 和 `Kustomization` 一旦创建，就会以某个 `apiVersion` 存进 etcd。当 v1beta2 的 CRD 被删除时，存量的 beta 对象不会自动转换，而是变成无法被新 controller 识别的孤儿——症状是 reconcile 突然停止、`flux get` 查不到资源，而集群看起来一切正常。这就是为什么升级顺序必须是「先部署 v1 CRD 与 controller，再改清单」，且第二版 beta CRD 需要保留一段时间作为回滚窗口。同理，`.status.url` 改成 `.status.artifact.url` 这类字段迁移，会影响所有把 Flux 状态喂给监控或 dashboard 的脚本，改动清单时要连带检查这些消费方。

## 总结

- **本期的主线是 API 冻结**：三个 GitOps API 同时进 `v1`，字段层面有删有增，意味着 Flux 2.0 的对外契约基本定型。此后升级的风险主要来自字段迁移，而不是行为变化。
- **分片是规模化的答案**：把水平扩展与 sharding 放进 GA 前的版本，说明 Flux 的目标场景已经从「小集群好用」转向「大集群能扛」。相关 cheatsheet 一并发布，值得提前读。
- **升级有两条路径、一个截止日**：`flux bootstrap` 重跑或 GitHub Action 负责二进制与 CRD；清单里的 `apiVersion` 可以逐个仓库渐进替换。但 beta CRD 6 个月后移除，迁移必须排期。
- **生态面有两处需要注意的兼容性**：terraform-controller v0.15.0-rc.1 与 Flux v0.41.x 及更早版本不兼容，且 API 已换到 `v1alpha2`；Go 模块主版本升到 v2，`go.mod` 里凡是引用 Flux 库的工具都要跟着改路径。
- **Flagger 的修复指向渐进式交付的细节**：元数据同步与 label 复制这两类 bug 都属于「不报错但配置不生效」，正是渐进式交付里最难靠肉眼发现的问题。
