# Flux：2023 年 3 月更新

> 原文标题：Flux: March 2023 Update
> 原文链接：https://www.cncf.io/blog/2023/04/14/flux-march-2023-update/
> 发布日期：2023-04-14
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux **v0.41** 发布，其中 helm-controller 的内存占用优化实测最高降低 **50%**。
- 新增实验性的 **HelmRelease 漂移检测**（把 release 状态与集群实际状态对比），并改进 `SIGTERM` 处理，避免 Helm 安装/升级动作卡在 pending 状态。
- helm-controller 增加**可选的 OOM watcher**，在被 Kubernetes OOM killer 强杀之前先优雅退出；DNS 查询与状态轮询缓存也改为可开关。
- 新增 `flux events` 命令，用于查看 Flux 资源及其关联资源的 Kubernetes 事件；`flux push` 支持 `--annotations` 自定义注解。
- **Flamingo**（Argo CD 2.6 + Flux v0.41 的组合体）发布；**Timoni**（CUE 驱动的 Kubernetes 包管理器）加入 Flux 生态。
- Flux **GA（毕业版本）发布在即**，KubeCon EU 期间（4 月 18–21 日，阿姆斯特丹）安排了项目聚会、展台与 4 月 20 日的毕业庆典。

## 导读

这是 Flux 项目的例行月度更新，但三月的分量明显重于往常：v0.41 是一批围绕内存与优雅退出的工程性修复，同时 Flamingo 跟进到 Argo CD 2.6、Timoni 加入生态，说明 Flux 正在从一个「装东西的工具」变成一个被别的工具集成的底座。文章最有价值的部分不是功能清单，而是那份 KubeCon EU 的完整日程——它把 Flux 团队关心的议题摊开给你看：OCI 制品、Terraform、Vault、SOPS、Cosign，全是「交付链路之外的那半边」。读这篇可以快速判断三件事：v0.41 值不值得升、生态位在哪里、以及接下来该关注什么。

---

作为 Flux 家族项目及其社区不断成长的一部分，我们希望每个月都告诉你：哪些功能已经落地、有哪些新能力可以集成、以及你可以从哪里参与进来。上一期更新见[这里](https://fluxcd.io/blog/2023/03/february-2023-update/)。

现在是 2023 年 4 月初——我们一起回顾三月发生了什么，内容相当多！

## Flux 家族的新消息

### Flux v0.41：更多性能改进、Helm 相关特性和「flux events」

我们发布了 [Flux v0.41](https://github.com/fluxcd/flux2/releases/tag/v0.41.0)，带来新特性和改进。和往常一样，建议所有人升级以获得最佳体验。

以下是本次发布的功能与改进清单：

- 实验性支持将 Helm release 与集群状态对比，以检测漂移（drift detection）。
- 改进 helm-controller 对 `SIGTERM` 信号的处理：现在它会终止正在运行的 Helm 安装或升级动作，而不是把这些动作留在 pending 状态。
- helm-controller 增加可选的 OOM watcher，在被 Kubernetes 的 OOM killer 强制杀死之前优雅终止控制器。
- Kubernetes 客户端与 Custom Resource Definition 生命周期的改进，降低了 helm-controller 的内存消耗，观测到的降幅最高达 50%。
- 通过 feature gate 可选允许 helm-controller 在渲染 Helm 模板期间做 DNS 查询。
- 可选择性关闭 kustomize-controller 使用的状态轮询器缓存（该缓存用于判断已 apply 资源的健康状况）。在大规模集群上这可能改善内存占用，代价是更多直接的 API 调用。
- 所有控制器的日志实现都有改动，以确保 discovery client 这类 Kubernetes 组件也使用配置好的日志格式。
- 新增 `flux events` 命令，用于展示 Flux 资源的 Kubernetes 事件，包括被引用资源的事件。
- `flux push` 现在可以通过 `--annotations` 设置自定义注解。

我们很重视把所有新特性都写进文档，所以这里再给一份新文章与操作指南的清单：

- 速查表：[启用 Helm 漂移检测](https://fluxcd.io/flux/cheatsheets/bootstrap/#enable-helm-drift-detection)
- 速查表：[启用 Helm 临近 OOM 检测](https://fluxcd.io/flux/cheatsheets/bootstrap/#enable-helm-near-oom-detection)
- 速查表：[允许 Helm DNS 查询](https://fluxcd.io/flux/cheatsheets/bootstrap/#allow-helm-dns-lookups)
- 控制器：[helm-controller 新增的 feature gate 与选项](https://fluxcd.io/flux/components/helm/options/#feature-gates)
- 控制器：[kustomize-controller 新增的 feature gate](https://fluxcd.io/flux/components/kustomize/options/#feature-gates)
- 规范：[HelmRelease 漂移检测](https://fluxcd.io/flux/components/helm/helmreleases/#drift-detection)

非常感谢所有帮助完成本次发布的 Flux 贡献者！

下图示意了各控制器的分工，理解它有助于看懂上面这份清单为什么一半都落在 helm-controller 上：

{{< figure src="/images/posts/cncf/372-flux-march-2023-update/01-controllers.svg"
    caption="Flux 的控制器分工：source-controller 统一产出制品，kustomize-controller 与 helm-controller 各自负责一种交付方式，notification-controller 负责把事件推出去。" >}}

### Flux 生态

#### Weave GitOps

[Weave GitOps Enterprise](https://docs.gitops.weave.works/docs/intro-ee/) v0.19.0 带来一批新特性，帮助 Flux 社区简化工作流、提升整体效率。GitOpsSets 图形界面让跨集群舰队管理应用变得更容易，而新增的 `cluster`、`gitRepository`、`apiClient` 等 generator 提供了更强的功能与可定制性。Weave GitOps Enterprise 现在支持原始模板（raw templating），灵活性更高；Sandbox 环境则为 Kubernetes 基础设施提供实时可见性与测试能力。

PolicyConfig UI 的新增内容简化了策略管理，SOPS Secrets 特性支持无缝的 GPG 与 AGE 密钥管理，创建加密密钥从未如此简单。采纳 Weave GitOps，即可在 Kubernetes 环境中利用这些强大的新特性。

#### Terraform-controller

团队一直在推进 [Terraform controller](https://github.com/weaveworks/tf-controller) 的新版本。与 GitOps 依赖管理相关的缺陷修复已合入主分支，欢迎试用。

团队也在与 Flux 团队紧密合作，确保 Terraform controller 会支持即将到来的 Flux GA 中的全部内容。

#### Flux Subsystem for Argo

[Flamingo，即 Flux Subsystem for Argo](https://github.com/flux-subsystem-argo/flamingo)，已针对 ArgoCD 2.6 与 Flux v0.41 发布。Flamingo 是唯一把两项最佳 GitOps 技术结合在一起的工具，而 Flux 与 ArgoCD 都是 CNCF 毕业项目。

这个新版本包含以下支持：

- Flux v0.41，带来众多特性与增强；
- 一批来自 ArgoCD 2.6 的界面新特性。

Flamingo 的主要开发者 Chanwit Kaekwasi 正在征集反馈。如果你在用 Flamingo，想聊聊你的用法、希望它往哪走，或者只是想给点反馈，请在 CNCF Slack 的 #flux 频道找他。先谢谢大家！

#### VS Code GitOps 扩展

[VS Code 扩展](https://github.com/weaveworks/vscode-gitops-tools) 0.24.0 版本发布。该版本为 Weave GitOps Enterprise 用户引入了一项新特性：Templates。借助 Templates，用户可以通过简单 UI 创建复杂的 GitOps 配置、工作流与流水线。Templates 需要在 VS Code 设置中启用后才可用，更多信息见 [README](https://github.com/weaveworks/vscode-gitops-tools#readme)。

团队还在持续改进 UI 与性能。在 0.24 中，Sources 与 Workloads 视图现在按 Namespace 分组，其详情以一致的方式呈现。

#### Flux 生态的新成员

我们非常高兴看到 Timoni 加入 [Flux 生态](https://fluxcd.io/ecosystem/)。

[Timoni](https://github.com/stefanprodan/timoni) 是一个 Kubernetes 包管理器，由 [CUE](https://cuelang.org/) 驱动，灵感来自 Helm。

Timoni 项目致力于改善编写 Kubernetes 配置的体验。它不像 Helm 那样把 Go 模板和 YAML 混在一起，也不像 Kustomize 那样在 YAML 之上层层叠加 YAML，而是依赖 cuelang 的类型安全、代码生成与数据校验能力，为创建、打包和交付应用到 Kubernetes 提供更好的体验。

Timoni 可以[与 Flux 配合使用](https://timoni.sh/gitops-flux/)，为 Timoni 的模块实例构建 GitOps 交付流水线。

> 今年我一直在追求少写 [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash&ref_src=twsrc%5Etfw) YAML，为此我在折腾一个叫 Timoni 的新工具。
>
> Timoni 是一个 Kubernetes 包管理器，由 [@cue\_lang](https://twitter.com/cue_lang?ref_src=twsrc%5Etfw) 驱动，灵感来自 [@HelmPack](https://twitter.com/HelmPack?ref_src=twsrc%5Etfw)、Homebrew 和 Docker compose。<https://t.co/xrGCN5pZGY>
>
> — Stefan Prodan (@stefanprodan) [2023 年 3 月 31 日](https://twitter.com/stefanprodan/status/1641721609378562055?ref_src=twsrc%5Etfw)

## 近期与即将举行的活动

把 Flux 的新特性与新进展及时同步给你很重要，我们也希望提供简单的方式让你看到我们的实际工作、并与工程师直接交流。

### 近期活动（ICYMI）📺

拥有这么大的用户、贡献者与集成者社区，我们深感幸运，也有很多人乐于分享自己的经验。三月有几场演讲值得单独提一下。

- Kubernetes 联合创始人 Brendan Burns 与 Flux 维护者 Stefan Prodan 的 CNCF 演讲，主题是 2023 年的 Kubernetes。
- 从单体到微服务，用「一口大小」的 Kubernetes。
- Cloud Native Live：自动化 Kubernetes 部署。

这里还有一份我们很喜欢的视频与主题清单——如果我们漏掉了什么有趣的内容，请告诉我们，我们会在下一期里补上！

### 即将举行的活动 📆

我们很高兴地宣布四月有一系列活动——请关注，以了解更多 Flux 与 GitOps 最佳实践，认识团队并加入社区。

#### CloudNativeCon / KubeCon EU 2023

我们非常期待！4 月 18 日（周二）到 4 月 21 日（周五），[CloudNativeCon / KubeCon EU 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 将在阿姆斯特丹举行。

截稿时门票已全部售罄，如果你抢到了票，我们期待在现场见到你！接下来我们仔细看看这几天都发生了什么，因为内容非常多。

这里是[我们的迷你站点链接](http://bit.ly/Flux_KubeConEU_2023)，可随时了解最新安排。

##### 4 月 18 日，周二

这是 CloudNativeCon 开始的日子，我们很高兴能在多个 Day-0 活动中露面。

- 08:00：[OpenGitOps 项目会议](https://sched.co/1K65O)，地点 Auditorium Center。
- 11:55：[Cloud Native Telco Day 圆桌：与 Project Sylva、能效与电信云平台一起展望未来](https://sched.co/1Jo7P)。嘉宾为 Niki Manoledaki（Weaveworks）、Philippe Ensarguet（Orange Business Services）、Gergely Csatári（Nokia）、Tim Irnich（SUSE），地点 Hall 7, Room A。

下午 13:00（1pm）开始，我们在 [Auditorium Center 的 G108 房间举行 **Flux 项目聚会**](https://sched.co/1JWP8)。很多 Flux 维护者与贡献者会在场交流，我们也准备了不错的议程。

- 1:00 pm 见面交流
- 1:15 pm 欢迎致辞与 KubeCon 期间 Flux 活动概览
- 1:30 pm GitOps 与 Flux 入门 + 问答（Priyanka "Pinky" Ravi）
- 2:00 pm Flux 有什么新东西！概览（Flux 团队）
  - Flux GA 发布在即！这对你意味着什么？
  - 毕业及其他更新！
  - 为 Flux 做贡献
- 3:00 pm 问答时间
- 3:15 pm 休息
- 3:30 pm Flux 与其他工具
  - Terraform（Pinky）
  - Vault（Pinky）
  - Helm（Hidde Beydals）
  - VS Code（Juozas Gaigalas）
  - Secrets 与 Sops（Hidde）
  - Cosign（Stefan）
  - 以及大量问答时间！
- 4:45 pm 收尾：致谢与最后提问

##### 4 月 19 日，周三

- 10:30 – 21:00（9pm）：在 Project Pavilion 的展台与 Flux 团队见面
  地点：Project Pavilion, Kiosk 3
- 11:00 – 11:35：[掌握在手的 CI/CD 平台](https://sched.co/1HyVW)
  Claudia Beresford，Weaveworks，地点 Elicium Building, D201-202
- 17:25 – 18:00（6pm）：[超越 Git 的 Flux：驾驭 OCI 的力量](https://sched.co/1HySr)
  Stefan Prodan 与 Hidde Beydals，Weaveworks，地点 Forum Center, E103-E104
- 18:00（6pm）– 20:00（8pm）：Booth Crawl 期间在展台与 Flux 团队见面
  地点：Project Pavilion, Kiosk 3

##### 4 月 20 日，周四

- 10:30 – 17:30（5.30pm）：在 Project Pavilion 的展台与 Flux 团队见面
  地点：Project Pavilion, Kiosk 3
- 16:00 – 16:30（4.30pm）：Flux 项目毕业庆典
  地点：Hall 5

##### 4 月 21 日，周五

- 10:30 – 14:30（2.30pm）：在 Project Pavilion 的展台与 Flux 团队见面
  地点：Project Pavilion, Kiosk 3
- 16:00（4pm）– 16:35（4.35 pm）：[受监管企业中的自助式 GitOps](https://sched.co/1Hyc9)
  Erick Bourgeois（自由职业者），地点 Auditorium Center, G104-105
- 16:00（4pm）– 16:35（4.35 pm）：[CNCF 安全审计的内幕](https://sched.co/1Hybf)
  Adam Korczynski 与 David Korczynski，Ada Logics，地点 Auditorium Center, Auditorium + Balcony
- 16:55（4.55pm）– 17:30（5.30pm）：[GitOps 如何改变了我们的生活，也同样能改变你的！](https://sched.co/1HydD)，地点 Auditorium Center, G104-105
  Priyanka Ravi，Weaveworks
  Christian Hernandez，Red Hat
  Filip Jansson，Strålfors
  Roberth Strand，Amesto Fortytwo
  Leigh Capili，VMware

#### Flux Bug Scrub

Flux Bug Scrub 换了个略微不同的形式：我们会花更多时间在自己的代码上，甚至在 "flux-community" 组织的名义下开发一些新软件！每周的表格依然会有，但我们在每次会议上用于整理 FluxCD 组织 issue 列表的时间会相应减少。

Bug Scrub 社区不大但在成长；我们需要你的反馈，让这件事真正办成（你可以异步提供反馈，有兴趣的话记得 @ KingdonB，无论你能不能赶上会议时间！）。

由于会议上会花更多时间在代码上，我们也在评估一个新的、更具包容性的 "Late Late" Bug Scrub 的可能性，目标是更好覆盖亚洲/太平洋时区、澳大利亚，以及东欧、中东和非洲的人。我们希望有一些原本赶不上早场时间的人能从新增场次中受益。如果你身处这些目前未被覆盖的时区，只要我们的时间算对了，那对你来说其实会是「早班工作时间」。（早上好，互联网……）

新增一个不同时段会议的用意，一方面是为配合形式变化留出更多整理 issue 的时间，另一方面也是在各地区之间把天平调得更平一些。现在，我们只需要你的反馈与 RSVP 来确定这个新会议到底该定在什么时间！请查看 [FluxCD 日历](https://fluxcd.io/#calendar) 了解已排定的时间，或者如果你对此有强烈意见，可以在 CNCF Slack 的 Flux 频道 ping KingdonB！

接下来的日期是：

- [2023-04-05 12:00 UTC, 14:00 CEST](https://fluxcd.io/#calendar)
- [2023-04-13 17:00 UTC, 19:00 CEST](https://fluxcd.io/#calendar)
- [2023-04-19 12:00 UTC, 14:00 CEST](https://fluxcd.io/#calendar)
- [2023-04-27 17:00 UTC, 19:00 CEST](https://fluxcd.io/#calendar)

## 其他消息

### 写 Flux、讲 Flux 的人

我们很喜欢看到大家写 Flux、分享使用经验，或者写如何把 Flux 与其他软件集成。跟我们说一声，我们就会在这个栏目里给出链接！✍

**[blakyaks.com：通过 Terraform 在 AKS 上使用 Flux](https://www.blakyaks.com/resources/aks-and-flux-via-terraform)**

Flux 采纳者 BlakYaks 写了这篇不错的文章，讲如何用 Terraform 把 Flux 带到 AKS。他们在结尾写道：

> 到这里，你大概已经明白为什么我们是 GitOps 工作流、尤其是 Flux 的坚定支持者。
>
> 这种基于约定的方式让我们能轻松构建复杂的应用部署；再借助 pull request 与分支策略这类源码管理最佳实践，我们可以安全、可扩展地把部署快速整合进既有的 CI/CD 工具链。

### 网站与文档的消息

#### Flux 采纳者点名

我们很高兴地宣布，以下 Flux 采纳者已主动现身并把自己加到了我们的网站上：[BlakYaks](https://blakyaks.com/)、[Enliven Systems](https://enliven.systems/)、[Kratix](https://kratix.io/)、[MyTaxi](https://mytaxi.uz/)、[ScaleAq](https://scaleaq.com/)、[Szerzi](https://szerzi.hu/) 与 [TrueLayer](https://truelayer.com/)。

如果你还没这么做，请[按这里的说明操作](https://fluxcd.io/adopters/)，或者 ping 我们，我们会帮你加上。这不仅让我们认识你、欢迎你加入社区，也能极大提振团队士气——知道 Flux 在世界上哪些地方被用着。

#### 更多文档与网站消息

我们一直在改进文档与网站——以下是最近落地的一些小事：

- 更新 [fluxcd.io](https://fluxcd.io/) 首页：移除了那个已经过时、还拖慢加载速度的终端组件；同时简化了关于 Flux 特性与使命的表述，让人一眼就能看懂。
- 重构了 shortblock 的用法，代码结构更直白。
- 我们申请了 [Google Season of Docs 2023](https://fluxcd.io/contributing/docs/google-season-of-docs-2023/)。如果你对这个计划感兴趣，去看一下链接。
- 补充了[启用 Helm 漂移检测](https://fluxcd.io/flux/cheatsheets/bootstrap/#enable-helm-drift-detection)与[允许 Helm DNS 查询](https://fluxcd.io/flux/cheatsheets/bootstrap/#allow-helm-dns-lookups)的说明。

除此之外还有一如既往的大量修复、小改进与更新。非常感谢为文档与网站做出贡献的这些人：Stefan Prodan、Hidde Beydals、Arhell、Max Jonas Werner、Andreas Olsen Gulla、Craig Hurt、Gangstead、Jake、KwongTN、Matteo Martellini、Metin OSMAN、Sanskar Jaiswal、Timo Furrer 与 zoltan.zvara。

## Flux 项目事实

我们为所做的一切感到自豪。这里再次重申一些 Flux 的事实——它们多少算是我们的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 [Flagger](https://github.com/fluxcd/flagger) 通过金丝雀、功能开关和 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. 🤖 只需 push 到 Git，剩下的交给 Flux。Flux 通过自动 reconcile 实现应用部署（CD），并（借助 [Flagger](https://github.com/fluxcd/flagger)）实现渐进式交付（PD）。Flux 甚至能替你回推到 Git——自动更新容器镜像（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协同工作：兼容你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用 S3 兼容的存储桶作为来源）、所有主流容器镜像仓库，[与 OCI 完全集成](https://fluxcd.io/flux/cheatsheets/oci-artifacts/)，并适配所有 CI 工作流提供方。
4. 🔒 Flux 在设计上考虑了安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密结合。更多内容见我们的安全考量。
5. ☸️ Flux 可搭配任何 Kubernetes 与所有常见 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、准入控制器），因此能自然融入。
6. 🤹 Flux 支持多租户（以及"多一切"）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。借助 Cluster API，多集群的基础设施与应用开箱可用：Flux 可以用一个 Kubernetes 集群管理同集群或其他集群中的应用、自行拉起新集群，并管理包括生命周期与集群舰队在内的各项事务。
7. ✨ 仪表盘天生喜欢 Flux：无论你用的是某个 [Flux UI](https://fluxcd.io/ecosystem/#flux-uis--guis)，还是云厂商的托管产品，Flux 都有一个繁荣的集成与产品生态，并且都配有出色的仪表盘。
8. 📞 Flux 能告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要 "git push"，就能在 Slack 和[其他聊天系统](https://fluxcd.io/flux/components/notification/provider/)收到通知。
9. 👍 用户信任 Flux：Flux 是 CNCF 毕业项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为 "Adopt"（与 Helm 并列）。
10. 💖 Flux 有一个非常友好、易于合作的社区！我们欢迎任何形式的贡献者。Flux 的各组件基于 Kubernetes 核心的 controller-runtime，因此任何人都能贡献，其功能也很容易扩展。

## 结束语

如果你喜欢读到的东西并想参与进来，这里有几个不错的途径：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)：2023-04-06 或 2023-04-12。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道和我们聊聊
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你是 Flux 全新用户，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈
- 社交媒体：关注 [Flux 的 Twitter](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

> 💡 **译注**：为什么一份月度更新的重点会是「内存降低 50%」和「收到 SIGTERM 先退出」这类看不见摸不着的改动？因为 Flux 的控制器是长驻的 reconcile 循环，它们的资源占用直接叠加在每个被管理的集群上：一个中等规模集群跑 kustomize-controller + helm-controller，内存基线往往是几百 MB，而 CRD 生命周期处理不当会让这个数字随 CRD 数量持续增长。50% 的降幅不是微调，而是把「Flux 常驻开销」从需要专门规划的容量项，压回到可以忽略的量级。同理，正确处理 `SIGTERM` 是因为 Helm 安装动作本身有中间态——进程被强杀时 release 可能卡在 pending，而 pending 的 release 需要人工介入才能恢复，这在几百个集群上是运维事故。

## 总结

- v0.41 的主线是**稳定性与资源效率**：内存优化、`SIGTERM` 优雅终止、OOM watcher、可关闭的状态轮询缓存，全都是「让控制器在大规模集群上更省、更可预测」。
- 漂移检测（drift detection）是能力上的新东西，但标注为实验性——它解决的是「有人手动改了集群，Flux 怎么发现」，这是 GitOps 落地后最常见的破窗场景。
- `flux events` 补上了一个长期的体验缺口：以前排查 Flux 问题要跨 `kubectl describe` 与控制器日志，现在事件直接挂到 Flux 资源及其引用资源上。
- Flamingo 与 Timoni 一进一跟，说明 Flux 的定位正在从「CLI 工具」转向「被集成的交付底座」——Flamingo 让 Argo CD 用户吃到 Flux 的 reconciler，Timoni 则把 CUE 的包管理接到 Flux 的 GitOps 流水线上。
- 如果你要为 KubeCon EU 期间的升级做判断：GA 在即意味着 API 与行为趋于稳定，v0.41 是升到 GA 之前的合理跳板。
