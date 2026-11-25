# Flux 2022 年 5 月更新

> 原文标题：Flux May 2022 update
> 原文链接：https://www.cncf.io/blog/2022/06/02/flux-may-2022-update/
> 发布日期：2022-06-02

---

## 核心要点

- Flux v0.30 系列发布，新增 `--no-remote-bases=true` 开关，可直接禁用 Kustomize overlay 里的 remote base，官方建议在生产环境打开。
- v0.30 让 `Kustomization` 与 `HelmRelease` 支持 `.spec.kubeConfig.SecretRef.key`，`ImageRepository` 支持 `.spec.serviceAccountName` 复用 SA 上的 image pull secret。
- 同时披露 3 个 CVE，影响 v0.29.0 之前的 Flux 版本，官方建议尽快升级。
- 下一个版本将带来 OCI Helm chart 支持（RFC-0002），但暂不支持 OCI 仓库里的 chart 依赖与自定义 CA 证书（#722、#723）。
- Flagger 1.21.0 新增 `-no-cross-namespace-refs=true`，并支持 Istio 与 Kuma 的多集群部署。
- 安全边界提醒：`--no-remote-bases` 打开后，所有资源只能引用 Source Artifact 里的本地文件，集群状态只能被 Flux Sources 改变。

## 导读

这是 Flux 项目 2022 年 5 月的月度更新。主线是 v0.30 系列：三个安全/多租户相关的开关（禁 remote base、KubeConfig 指定 key、ImageRepository 用 ServiceAccount）加上当天披露的 3 个 CVE，构成一次「必须升级」的版本。下个版本预告了 OCI Helm chart 支持和 libgit2 传输层转正，同时明确列出了两个已知缺口。文章后半部分是生态动态（Flagger、terraform-controller、Weave GitOps、两个新增生态项目）与社区活动。读完你能判断这次升级的优先级，以及 OCI 支持目前能用在哪儿、不能用在哪儿。

---

随着 Flux 系列项目及其社区不断成长，我们希望能每个月向你同步：哪些事情已经落地、有哪些可以集成的新能力、以及你可以在哪里参与进来。可以读[上一期更新](https://fluxcd.io/blog/2022/03/february-update/)。

现在是 2022 年 6 月初——让我们一起回顾 5 月发生了什么，这个月事情非常多！

## Flux 家族的新消息

### Flux v0.30 发布

最新的 Flux 发布是 v0.30 系列。它带来了新特性与改进，建议用户升级以获得最佳体验。注意：[v0.29.0](https://github.com/fluxcd/flux2/releases/tag/v0.29.0) 包含破坏性变更。

🚀 新特性与改进

- 支持在 Kustomize overlay 中禁用 remote base：这个版本给 `kustomize-controller` 增加了 `--no-remote-bases=true`（默认 `false`），用于禁止 Kustomize overlay 引用 remote base。在控制器上启用该开关后，所有资源都必须引用 Source Artifact 中包含的本地文件，也就是说只有 Flux Sources 能影响集群状态。出于安全与性能考虑，建议在生产系统上启用。
- 支持定义 `KubeConfig` Secret 的数据键：`Kustomization` 和 `HelmRelease` 资源现在都接受 `.spec.kubeConfig.SecretRef.key` 定义。指定该值后，`KubeConfig` JSON 会从所引用 Secret 的该数据键中读取，而不是用默认的（`value` 或 `value.yaml`）。
- 支持在 `ImageRepository` 对象中定义 `ServiceAccountName`：`ImageRepository` 对象现在接受 `.spec.serviceAccountName` 定义。指定后，会使用挂在该 ServiceAccount 上的 image pull secret 向镜像仓库认证。

🎁 [release 页面链接](https://github.com/fluxcd/flux2/releases/tag/v0.30.2)

> 💡 **译注**：`--no-remote-bases=true` 之所以被建议在生产环境打开，是因为 Kustomize 的 remote base 会让 `kustomize-controller` 在 reconcile 时去外部 URL 拉取清单——这条路径绕过了 Flux 的 Source 抽象，既可能是 SSRF 面（谁能改那个 URL 上放的内容，谁就能改你的集群状态），也把 reconcile 的确定性押在了外部服务的可用性上。打开这个开关等于把「集群状态只由 Git 里的 Source Artifact 决定」变成一条硬约束，而这恰好是 GitOps 可审计性的前提。代价是：任何依赖 remote base 的现有 overlay 会直接 reconcile 失败，升级前要先 `kustomize build` 逐个验证。

{{< figure src="/images/posts/cncf/217-flux-may-2022-update/01-no-remote-bases.svg"
    caption="是否打开 remote base 的取舍：它决定了「谁能影响集群状态」这个问题的答案范围。" >}}

### 🔒 Flux 安全公告

今天我们发布了三个 CVE，影响 v0.29.0 之前的 Flux 版本。建议你尽快更新 Flux 系统。

关于这些公告的更多信息，可以在我们的[安全策略页面](https://github.com/fluxcd/flux2/security/policy#advisories)找到。

如果想了解这些公告的背景，以及我们正在采取哪些措施让 Flux 更安全，也可以看看我们[关于这些公告的博客文章](https://fluxcd.io/blog/2022/05/may-2022-security-announcement/)。

### 即将发布的 Flux 版本

下一个 Flux 版本就在几天后。这里简要列出你可以期待的内容——但还会有更多！

- [RFC-0002](https://github.com/fluxcd/flux2/tree/main/rfcs/0002-helm-oci) 中描述的 OCI Helm chart 支持将可用。但写作时有两点注意事项：
  - 不支持来自 OCI 仓库的 chart 依赖。[#722](https://github.com/fluxcd/source-controller/issues/722)
  - 不支持自定义 CA 证书。[#723](https://github.com/fluxcd/source-controller/issues/723)
- `GitRepository` 的 reconcile 在使用分支或标签检出仓库时会变得更高效，因为增加了对 no-op clone 的支持。
- `libgit2` 托管传输将退出实验模式，成为新的默认实现。

记得关注我们的 Slack 和 Twitter 获取更新。[给我们点个 star](http://github.com/fluxcd/flux2)，也可以留意 release。

### Flagger 1.21.0 带来大量改进

[这个版本](https://github.com/fluxcd/flagger/releases/tag/v1.21.0)提供了一个选项，可以禁用对 Kubernetes 自定义资源（例如 `AlertProviders` 和 `MetricProviders`）的跨命名空间引用。在多租户环境运行 Flagger 时，建议设置 `-no-cross-namespace-refs=true`。

此外，这个版本让 Flagger 能够面向 Istio 与 Kuma 的多集群部署。用 Helm 安装 Flagger 时，可以通过 `--set controlplane.kubeconfig.secretName` 指定服务网格控制平面的 `kubeconfig` secret。

### Flux 生态

Flux 生态有大量更新，我们很喜欢看到一切持续成长！如果你想了解更多 Flux 集成的消息，记得报名 6 月 8–9 日的 [GitOps Days](https://www.gitopsdays.com/)——很多工程师和公司会讲他们的工作，以及你能从中获得什么。

#### Flux Subsystem for Argo

[Flux Subsystem for Argo](https://github.com/flux-subsystem-argo/flamingo) 已升级以支持 Argo CD v2.2.9，并迎来 Kingdon Barrett 作为该项目的新 maintainer。

#### Terraform-controller

[terraform-controller](https://github.com/weaveworks/tf-controller) 发布了 v0.9.5，包含新特性，例如支持 Runner Pod 的 metadata、为 Runner Pod 支持环境变量，这样你就可以用 `HTTPS_PROXY` 给 Terraform 二进制设置代理。这个版本也包含很多 bug 修复。

#### Weave GitOps

[Weave GitOps](https://github.com/weaveworks/weave-gitops) 团队发布了 Weave GitOps v0.8.1。这个版本是在上一个版本基础上的迭代。我们修了很多 bug，并根据社区反馈做了 UI 增强。例如，你现在可以直接从 UI 里 reconcile Flux 对象。未来几个月我们还有很多很棒的特性计划。欢迎随时提 feature request。

#### Flux 生态的新成员

看到 Flux 生态持续成长我们非常兴奋。最近加入 [Flux 生态页面](https://fluxcd.io/ecosystem/)的是 `flux-kluctl-controller` 和 `gardener-extension-shoot-flux`。

[kluctl/flux-kluctl-controller](https://github.com/kluctl/flux-kluctl-controller) 是一个用于管理 [Kluctl](https://kluctl.io/) 部署的 Flux 控制器。它的网站这样介绍 kluctl：

> *Kluctl 是把大型 Kubernetes 部署拼装起来的缺失的那块胶水。*
>
> *它让你声明式地管理小型、大型、简单和/或复杂的多环境与多集群部署。*
>
> *Kluctl 没有集群侧依赖，开箱即用。*

[23technologies/gardener-extension-shoot-flux](https://github.com/23technologies/gardener-extension-shoot-flux) 是一个与 Flux 的新集成。Gardener 实现了把 Kubernetes 集群作为服务来自动管理与运维。有了这个扩展，新集群会被 Flux 控制器 reconcile 到 Git 仓库中定义的状态。

## 近期与即将举行的活动

把 Flux 的新特性与新进展及时同步给你、并提供简单的方式看到我们的工作、与我们的工程师交流，这很重要。

### 近期活动（ICYMI）📺

我们很幸运拥有这么大的用户、贡献者与集成者社区，而且很多人都乐于分享自己的经验。5 月这里有几场我们想重点推荐的分享。

上个月全是 KubeCon，有很多我们喜欢并推荐观看的精彩 session。最好的办法可能是直接去我们的 [KubeCon 回顾博客](https://fluxcd.io/blog/2022/05/kubecon-eu-2022-wrap-up/)，从那里开始看！

下面是一些我们非常喜欢的额外视频与主题——如果你发现我们漏掉了什么有意思的内容，请告诉我们，我们会在下一期提到它！

📺 [GitOps with Flux on AKS @AzureKubernetesService (Amsterdam) Meetup – Kingdon Barrett (Weaveworks) & Jonathan Innis (Microsoft)](https://www.youtube.com/watch?v=hoD5-I4DjNY)

📺 [GitOps: Core Concepts & How to Structure Your Repos – Scott Rigby & Priyanka Ravi (Weaveworks)](https://youtu.be/vLNZA_2Na_s)

📺 [DevOpsDays Birmingham AL: GitOps and Flux scaled to 100s of Developers – Bryan Oliver & Kingdon Barrett (Weaveworks)](https://www.youtube.com/watch?v=G8cUcyGD5j4)

📺 [DOK (Data On Kubernetes) #127: Flux for Helm Users! With Scott Rigby (Weaveworks)](https://youtu.be/xLhBbRkLeAc)

📺 [Community Office Hours: Injecting Secrets from HashiCorp Vault into Flux – Priyanka Ravi (Weaveworks) & Rosemary Wang (Hashicorp)](https://youtu.be/bvs7BkHRpl0)

📺 [Reconcile Terraform Resources the GitOps Way – Priyanka Ravi (Weaveworks)](https://youtu.be/8xhEPPA6XUs)

📺 [GitOps (Flux) Extension for VS Code – Kingdon Barrett (Weaveworks)](https://youtu.be/bY-yFdc73Zc)

### #flexyourflux

我们为 KubeCon 发起的 #flexyourflux 活动仍在继续。在 GitOps Days（见下文）之前，你仍有机会赢得与 Flux 核心 maintainer Stefan Prodan 的一小时一对一交流。

> 只在 KubeCon EU 现场领取限量版 [@fluxcd](https://twitter.com/fluxcd?ref_src=twsrc%5Etfw) T 恤！仅限在 Valencia 现场，参加我们 Flux 展台的 quiz 就能领走！<https://t.co/BHxJxeYhRq> [@kubernetesio](https://twitter.com/kubernetesio?ref_src=twsrc%5Etfw) [#GitOps](https://twitter.com/hashtag/GitOps?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/HWD2Uru0PX](https://t.co/HWD2Uru0PX)
>
> — Tamao Nakahara – Flux @KubeCon Paris🎉 (@mewzherder) [2022 年 5 月 17 日](https://twitter.com/mewzherder/status/1526622072960479232?ref_src=twsrc%5Etfw)

我们会在 [GitOps Days 活动](https://www.gitopsdays.com/)（6 月 8–9 日）现场抽出幸运获奖者。

### 即将举行的活动 📆

我们很高兴地宣布 6 月有一系列活动即将举行——来听听 Flux 与 GitOps 最佳实践，认识团队，加入我们的社区。

### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依然是参与 Flux 的最佳方式之一。它们友好而热情，是了解更多关于贡献以及 Flux 作为项目如何组织的好途径。

接下来的日期是：

- [2022-06-01 12:00 UTC, 14:00 CEST](https://www.meetup.com/Weave-User-Group/events/qwbmssydcjbcb/)
- [2022-06-09 17:00 UTC, 1pm ET](https://www.meetup.com/Weave-User-Group/events/zzbmssydcjbmb/)
- [2022-06-15 12:00 UTC, 14:00 CEST](https://www.meetup.com/Weave-User-Group/events/qwbmssydcjbtb/) —— 主持：Sunny
- 2022-06-23 17:00 UTC, 1pm ET
- 2022-06-29 12:00 UTC, 14:00 CEST

我们对主题很灵活，常常跟着小组或讲者的兴趣走。如果你想以任一身份来参加，直接来就行；如果有问题，可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个跑在 Kubernetes 之外的本地 Git 服务器，用既真实又简单的方式支持离线开发，不依赖 GitHub 或其他托管服务。

### GitOps Days 2022

GitOps Days 2022 是一个免费的、为期两天的线上活动，时间是 2022 年 6 月 8–9 日，Flux 是主角！

这是你 GitOps 之旅的**那个**活动！刚开始上手？想把 GitOps 推进到下一阶段？我们会覆盖你成功所需的每一步！

活动每天大约从 PT 时间上午 9:00 进行到下午 3:00，是一个免费线上活动。

✨✨ [现在报名](https://go.weave.works/2022-GitOps-Days-US.html) 预留位置，以便收到日程与讲者更新。*加入对话！*和讲者及其他参会者聊聊！在 [https://slack.weave.works](https://slack.weave.works/) 自助加入，并到 [#gitopsdays](https://bit.ly/GitOpsDays_Slack) 和我们一起玩。

- 关于如何上手 Kubernetes 与 GitOps 的演讲与教程
- Flux 用户讲述他们的用例
- 如何安全地做 GitOps
- 提供 GitOps 的平台：Microsoft Arc Kubernetes、AWS Anywhere、Weave GitOps、D2iQ Kubernetes Platform 等等！都在用 Flux！
- CNCF 中的 Flux 与 GitOps 生态
- Flux 的支持与集成：Flux + Helm、Terraform、HashiCorp Vault、Jenkins、OpenShift、Visual Studio Code，还有更多更多！
- 与 Flux maintainer 的技术深潜
- 来自 Orange、RingCentral 等公司的讲者刚刚加入

## 其他消息

### 写 Flux、讲 Flux 的人们

我们很喜欢你们写 Flux、分享经验、写如何把 Flux 与其他软件集成的教程。跟我们打个招呼，我们会从这个章节链接过去！✍

### 网站与文档的消息

#### Flux Adopters 点名

我们很高兴地宣布，以下 Flux 采用者已经出现并把名字加到了我们网站上：[Tietoevry](https://www.tietoevry.com/)、[Grafana Labs](https://grafana.com/)、[Aily Labs](https://ailylabs.com/)、[SisID](https://sis-id.com/)、[FHE3](https://www.fhe3.com/)、[Qualifio](https://qualifio.com/)、[Axel Springer SE](https://axelspringer.de/)、[Cookpad](https://www.cookpadteam.com/)。

如果你还没这么做，[按这里的说明](https://fluxcd.io/adopters/)操作，或者给我们发个消息，我们会帮你加进去。这不仅让我们能认识你、欢迎你加入社区，也让团队士气大振——知道 Flux 在世界各地被使用。

如果你和我们一样，你真的会喜欢听采用者的用例故事。在 [GitOps Days](https://www.gitopsdays.com/) 上会有很多，6 月 8–9 日来参加吧。

#### 更多文档与网站消息

我们一直在改进文档和网站——这里是最近落地的一些小事：

- 通过升级到最新的 hugo 和 docsy，我们得以删掉一些自定义代码，比如在文档里显示 tab 的那部分。
- 我们加了一个 gallery shortcode，可以漂亮地展示一组图片。
- 新文档，关于
  - 启用 Helm 仓库缓存
  - 通过禁用 Kustomize remote base 锁定多租户集群
  - 部署密钥轮换
  - 如何禁用跨命名空间引用
  - 如何在 GCP GKE 上用 Cloud Source 仓库 bootstrap Flux
- [Flux 资源页面](https://fluxcd.io/resources/)新增了视频。

非常感谢这些为文档和网站做出贡献的人：Stefan Prodan、Ihor Sychevskyi、Matt J WIlliams、Paulo Gomes、Alexander Block、Andreas Loholt、Axel Fontana、Cosmin Banciu、Christian Berendt、Jiri Tyr、Julien Duchesne、Martin Weber、Max Jonas Werner、Steven Koeberich、as09。

我们要特别感谢 Ihor Sychevskyi，他最近接手修复了各处的 UI 小毛病——尤其在移动端，网站现在应该好用很多！

### 新项目成员：Stacey Potter

我们非常高兴地宣布 [Stacey Potter 作为 Flux 项目成员加入我们](https://github.com/fluxcd/community/issues/210)。

Stacey 帮了 Flux 团队很多：组织了大量 Flux 相关活动，比如 GitOps Days、Weave 线上用户组，往 Flux 资源页面和我们的 YouTube 播放列表里加视频，并与团队协调 KubeCon 活动上的项目露出。和她合作非常愉快，Flux 的成功有相当一部分要归功于她为我们的讲者搭建的舞台。

顺便说一句：我们最近更新了 [Flux Governance](https://fluxcd.io/governance/)，让它更清楚地表明我们喜欢各种形式的贡献，无论是不是代码。我们希望有更多人走上这条路。

> [@FluxCD](https://twitter.com/fluxcd?ref_src=twsrc%5Etfw) 真心欢迎各种类型的贡献者！
>
> 🥳今天我作为正式项目成员加入了——一行代码都没写。🤩感谢所有 Flux 家人，特别感谢 [@dholbach](https://twitter.com/dHolbach?ref_src=twsrc%5Etfw) [@makkes](https://twitter.com/Makkes?ref_src=twsrc%5Etfw) 做我的担保人。
>
> 我能做到，你也能！加入我们！<https://t.co/RO6CbSKiBK>
>
> — Stacey Potter (@stacey\_potter) [2022 年 5 月 25 日](https://twitter.com/stacey_potter/status/1529450484867731456?ref_src=twsrc%5Etfw)

### 新 Flagger Maintainer：Sanskar Jaiswal

Sanskar Jaiswal 已经在 Flux 和 Flagger 上工作相当一段时间了。他的主要贡献之一是为 [Flagger 增加 Gateway API 支持](https://fluxcd.io/blog/2022/03/flagger-adds-gateway-api-support/)。我们很高兴地告诉你，他[现在加入了 Flagger maintainer 的行列](https://github.com/fluxcd/flagger/pull/1191)。

## Flux 项目速览

我们为一起做出来的东西感到自豪。这里再重申一些 Flux 的事实——它们某种程度上就是 Flux 的使命宣言。

1. 🤝 Flux 为应用和基础设施都提供 GitOps。Flux 与 Flagger 用金丝雀、feature flag 与 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. 🤖 只需 push 到 Git，剩下的交给 Flux。Flux 通过自动 reconcile 实现应用部署（CD），并借助 Flagger 实现渐进式交付（PD）。Flux 甚至能替你回推到 Git——自动把容器镜像更新写回 Git（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具配合。Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以把 S3 兼容的 bucket 当源）、所有主流容器镜像仓库，以及所有 CI 工作流提供方。
4. 🔒 Flux 在设计上考虑安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密结合。可以读读我们的安全考量。
5. ☸️ Flux 适用于任何 Kubernetes 以及所有常见的 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、准入控制器），所以它能自然嵌入。
6. 🤹 Flux 支持多租户（以及「多一切」）。Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用配合 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群中的应用，自己拉起额外的集群，并管理集群的生命周期与集群舰队。
7. 📞 Flux 会告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要「git push」，就能在 Slack 和其他聊天系统里收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常友好的社区，很容易合作！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 核心的 controller-runtime，所以任何人都能贡献，功能也很容易扩展。

## 收尾

如果你喜欢读到的内容，想参与进来，这里有几种不错的方式：

- 参加我们即将在 2021-06-02 或 2021-06-08 举行的[开发会议](https://fluxcd.io/community/#meetings)。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你是 Flux 的完全新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

---

## 总结

- **v0.30 是一次「安全默认值」升级，而不只是功能版本。** `--no-remote-bases=true`、用 Secret 指定 KubeConfig 数据键、`ImageRepository` 复用 ServiceAccount 的 pull secret，这三项合起来把「谁能影响集群状态」收窄到 Flux 自己的 Source 与显式声明的凭据；同批披露的 3 个 CVE 影响 v0.29.0 之前版本，升级优先级应当按安全事件来处理。
- **`--no-remote-bases` 的边界很硬。** 打开后只有 Source Artifact 里的本地文件可用，任何依赖 remote base 的 overlay 都会直接失败；它是「正确但会打破现状」的开关，正确的做法是先 `kustomize build` 走一遍再开。
- **OCI Helm chart 支持已可用但不完整。** 缺 OCI chart 依赖与自定义 CA 证书两项（#722、#723），意味着私有仓库 + 自签 CA 的组合目前还落不了地；评估时先把这两条排除掉。
- **多租户仍是这一阶段的主线。** Flagger 1.21 的 `-no-cross-namespace-refs=true`、Kustomize remote base 禁用、跨命名空间引用的新文档，指向同一个方向：把「命名空间边界」当成安全边界而不是命名约定。
- **容易踩的坑：把月度更新当成发布说明的摘要来读。** 这份月度更新的价值在于「下个版本已知缺口」这类前置信息，它们通常不会出现在 release note 里，但直接决定你的方案能不能落地。
- **一句话概括：** 5 月的 Flux 在做减法和收口——减少能影响集群状态的入口，收窄跨命名空间的可见范围，代价是一些旧配置必须改。
