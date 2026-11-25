# Flux 2021 年 12 月更新

> 原文标题：Flux December 2021 update
> 原文链接：https://www.cncf.io/blog/2021/12/07/december-2021-update/
> 发布日期：2021-12-07
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux 在 2021 年 11 月连发 0.21、0.22、0.23、0.24 四个版本，其中 0.21 与 0.24 含破坏性变更。
- 0.21 把 `flux bootstrap` 的默认 SSH 密钥算法从 RSA 改为 ECDSA，起因是 GitHub 自 2021 年 9 月起不再接受 RSA SHA-1 密钥。
- 0.23 把 `source-controller` 的 artifact 校验和从 SHA1 换成 SHA256，`kustomize-controller` 与 `helm-controller` 拉取时会自算并比对，抵御 chosen-prefix 与长度扩展攻击。
- 0.24 对 Helm 用户是破坏性的：仓库 `index.yaml` 上限 50MiB、单个 chart 上限 10MiB。
- 安全审计（ADA Logics 执行）发现的整改项已完成过半，并催生了 Flux 的 RFC 流程：RFC-0000 定义模板，RFC-0001/0002/0003 讨论多租户模型。
- Flagger 1.16 新增 `primaryReadyThreshold` 字段，可指定 primary deployment 被视为就绪所需的 Pod 可用比例。

## 导读

这是一份月度项目通讯，回答的是「上个月 Flux 到底变了什么、我升级时要注意什么」。四个连续版本里真正需要动手的是两处：0.21 的 SSH 密钥算法切换（GitHub 侧已经强制）和 0.24 的 Helm 仓库体积上限，其余多是能力增强。除版本之外，文章还交代了安全审计整改进度、为什么要引入 RFC 流程、以及多租户模型的三份提案。读完你能拿到一份按版本排列的升级清单，也能判断自己在多租户场景下是否该参与 RFC 讨论。

---

随着 Flux 家族各项目及其社区不断壮大，我们希望每个月都告诉大家哪些东西已经落地、有哪些可用于集成的新能力、以及在哪些地方可以参与进来。上月更新见[此处](https://fluxcd.io/blog/2021/11/november-2021-update/)。

来回顾一下 11 月发生了什么——事情实在太多了！

## Flux 家族的新动态

### 一连串的 Flux 版本发布

Flux 开发团队很忙。11 月他们发布了 Flux 0.21、0.22、0.23 和 0.24。我们逐个过一遍，这样你在升级、迁移或全新安装时能把 Flux 用得更充分。

**0.21** 把 *ECDSA* 引入为 `flux bootstrap` 以及所有其他生成 SSH 密钥的命令的默认算法。这一变更由 GitHub 推动，它[不再接受 RSA SHA-1 的 SSH 密钥](https://github.blog/2021-09-01-improving-git-protocol-security-github/)。

要轮换用 Flux bootstrap 出来的仓库的 SSH deploy key：

- 下载 Flux CLI v0.21.0 二进制
- 用 Flux CLI v0.21.0 从集群里删除 deploy key secret：`kubectl -n flux-system delete secret flux-system`
- 用与之前相同的参数重新运行 `flux bootstrap github`

Flux 会生成一个 ecdsa-sha2-nistp384 的 SSH 密钥，并更新 GitHub 上的 deploy key。

> 💡 **译注**：这里被弃用的是 RSA 的 **SHA-1 签名**路径，不是 RSA 算法本身。GitHub 放弃它的原因是 SHA-1 的碰撞攻击已经工程化（SHAttered 之后又有 chosen-prefix 攻击），对手理论上可以构造出两把不同私钥但 SSH 公钥指纹相同的密钥。所以轮换不只是「换个算法更好看」——旧 deploy key 留在 GitHub 上就是一条可被伪造的信任链，老集群必须走一遍上面的删除再 bootstrap 流程，否则新版本 Flux 生成的密钥与服务器侧记录的旧密钥会对不上。

**0.22** 没有引入破坏性变更，但包含这些亮点：

- 不再需要把 secret 放在环境变量里，`flux bootstrap` 命令在环境变量里找不到 GitHub/GitLab PAT 时会提示输入。
- Flux 支持通过 annotation 对特定资源关闭 server-side apply，从而忽略对集群状态的人工改动。
- 改进镜像自动化的告警：只有当变更被推送到上游时才发出事件。
- 在镜像自动化的告警与事件中包含更新后的容器 URI。

**0.23** 带来了基于 SHA-2 的制品完整性校验以及对镜像自动化的修复。亮点：

- `source-controller` 计算的 artifact 校验和格式从 SHA1 改为 SHA256，以缓解 chosen-prefix 与长度扩展攻击。
- 在获取 artifact 的过程中，`kustomize-controller` 与 `helm-controller` 会计算其校验和，并校验它与 Source 的 Status 中公布的校验和一致。

下图示意这条校验链路：

{{< figure src="/images/posts/cncf/169-december-2021-update/01-artifact-checksum.svg" caption="Flux 0.23 的制品校验：source-controller 拉取 artifact 后发布 SHA256，kustomize / helm controller 下载时自算一遍并比对 Status 中的值，一致才 apply。" >}}

最后 **0.24** 带来了针对 Alpine CVE 的安全更新。我们也很高兴为你带来：

- 面向 [Bitbucket Server 与 Data Center](https://fluxcd.io/docs/installation/#bitbucket-server-and-data-center) 仓库的新 bootstrap 命令（CLI）。
- 用自建 GitHub、GitLab 与 BitBucket 服务器 bootstrap Flux 时，支持自签名证书（CLI）。
- 改进构建 Helm chart 时的性能，并为 Helm index 与 chart 文件引入大小限制（source-controller）。
- 新增 [Slack Apps bot](https://fluxcd.io/docs/components/notification/provider/#slack-app) 告警 provider（notification-controller）。

请注意这个版本对 Helm 用户包含破坏性变更。Helm 仓库 `index.yaml` 的最大体积被设为 50MiB，单个 chart 最大 10MiB，要改这些限制见 [source-controller changelog](https://github.com/fluxcd/source-controller/blob/v0.19.0/CHANGELOG.md)。

#### 支持 Bitbucket Server 与 Data Center 仓库

特别感谢 Soulé Ba 为 Flux 加上 Bitbucket 支持。这会让很多 Flux 用户受益。非常感谢！

要了解如何在 Bitbucket Server 上 bootstrap Flux，请阅读[我们的文档](https://fluxcd.io/docs/installation/#bitbucket-server-and-data-center)。我们很喜欢反馈，所以有任何问题或觉得缺了什么，请联系我们。我们也在做 BitBucket Cloud 的支持，这方面可能需要一些测试、文档或其他任何你想贡献的帮助——非常欢迎你参与！

### Flagger 1.16 发布

渐进式交付（Progressive Delivery）的爱好者会高兴地听到，Flagger 1.16 带来一个叫 `primaryReadyThreshold` 的新 API 字段，可以设置 primary deployment 被视为就绪所需的 Pod 可用百分比。

### 安全动态

你可能听说过由 ADA Logics 在过去几个月执行的 [Flux 安全审计](https://fluxcd.io/blog/2021-11-10-flux-security-audit/)。如公告中所述，我们建了一个项目看板来跟踪工作，目前已完成了过半的整改项，还有很多在进行中。

#### 聊聊文档

报告中的一条反馈是：我们的 Flux 文档虽然很好地服务了用户（例如展示了大量有用的配置示例），但还可以做得更好——提供一份更通用的、架构层面的 Flux 概览，并讨论用户应当纳入考虑的安全特性、假设与注意事项。

在与很多人交流之后，我们[提了一批 issue](https://github.com/fluxcd/website/labels/area%2Fsecurity) 来跟踪这项工作，Scott Rigby 创建了安全文档的[落地页](https://fluxcd.io/docs/security/)。我们已经汇总了不少笔记来填充这些页面。如果你想帮忙，请找 Scott 和我们其他人——我们期待你的问题、想法、输入和修改！

#### Flux 的未来——我们需要你的输入

说到输入：我们为 Flux 中一些较大的改进启动了正式的 RFC 流程。这部分也是出于审计的反馈，但更普遍地说，这是我们在 Flux 治理中一直缺的东西。到目前为止，用 GitHub discussions、Slack 和每周 Dev 会议来就重大问题达成共识是够用的。随着越来越多集成方在 Flux 之上构建、Flux 的使用方式越来越多样，我们希望把终端用户体验与通用假设做对，所以这里是第一批请你审阅的 RFC：

- RFC 流程已启动：[[RFC-0000] Introduce the Flux RFC template](https://github.com/fluxcd/flux2/pull/2085)
- 与 Flux 多租户相关的提案：
  - [[RFC-0001] Define Flux tenancy models](https://github.com/fluxcd/flux2/pull/2086)
  - [[RFC-0002] Access control for cross-namespace source refs](https://github.com/fluxcd/flux2/pull/2092)
  - [[RFC-0003] Flux Multi-Tenancy Mode](https://github.com/fluxcd/flux2/pull/2093)

我们非常希望听到你对其中任何一份的反馈！

## 近期与即将举行的活动

让你了解 Flux 的新特性与新进展、并能直观看到我们的工作并与工程师交流，这很重要。

### 用 GitOps（Flux）策略驯服多套 Traefik 部署

2021 年 12 月 9 日 8am PT / 5pm CET，我们自己的 [Kingdon Barrett](https://twitter.com/yebyen) 将与 TraefikLabs 的 Jakub Hajek 一起演讲。这场实操课程会包含用 Flux 在多集群上部署 Traefik 的 demo！[在此报名](https://bit.ly/3CkreHL)。

### GitOps WG 与 OpenGitOps 项目在 KubeCon China 的更新

2021 年 12 月 9 日 12:10 – 12:45 CST，[Scott Rigby](https://twitter.com/r6by) 将在 KubeCon/CloudNativeCon/Open Source Summit China 的 [Introduction and Deep-Dive into TAG App Delivery](https://sched.co/pccW) 环节中介绍 GitOps Working Group 与 OpenGitOps 项目的进展。我们非常高兴能在 CNCF 内与这些小组协作。

### KubeCon/CloudNativeCon Europe 2022 的 CFP 截止在即

如大家所知，总有一场 KubeCon 刚结束、下一场的 CFP 就截止了！所以我们正在寻找愿意 1) 代表 Flux、2) 就 Flux、GitOps 交付等内容做演讲的贡献者、社区成员、组织或集成方。如果你想细聊、有问题或想与我们协作，请联系我们！[提交截止日期是 2021 年 12 月 17 日](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cfp/)。

### 更多 Flux 资源

我们最近在[资源页](https://fluxcd.io/resources/)新增了一批内容。它们都来自上一场 [GitOps One-Stop Shop 活动](https://fluxcd.io/blog/2021/09/gitops-one-stop-shop/)，各家厂商在那场活动上展示了他们的 GitOps 消费级产品，全部构建于最新版本的 Flux 之上。

### Flux Bug Scrub

11 月最后一周（25 日）的 Flux Bug Scrub 撞上美国感恩节假期，因此没有举行。每周的 Bug Scrub 都可以在 [fluxcd.io/#calendar](http://fluxcd.io/#calendar) 的日历组件上找到（含 Zoom 链接），该日历现已按夏令时结束做过调整。更多信息请到 [#flux](https://cloud-native.slack.com/channels/flux) 或 [#flux-contributors](https://cloud-native.slack.com/channels/flux-contributors) 询问！

Bug Scrub 是与 Flux 维护者交流的好机会，也是当某个 bug 值得更高优先级时，可以温和地推动我们关注它的地方。Flux 各项目随时都有数以百计的开放 bug，而只有十来位维护者，在推进 GA 的同时不可能照顾到所有 bug。我们依赖用户反馈——包括 Bug Scrub 这类公开会议的参与者——来决定哪些 issue 值得优先处理。

这里也是志愿者获取 issue 背景、领取任务，甚至在 GitHub triage 团队指导下获得维护者认可与祝福继续推进的好地方。

欢迎参加这个例行的线上聚会：周三 8am Eastern（12 月 1 日与 15 日），或周四 1pm Eastern（12 月 9 日与 1 月 6 日）——注意：12 月 23 日因公司统一假期停工不举行。Zoom 链接见 [CNCF Flux Dev 日历](https://lists.cncf.io/g/cncf-flux-dev/calendar)（可订阅），或直接在 [Flux 主页](http://fluxcd.io/#calendar)上找。

## 其他动态

### 写 Flux 的人

我们注意到一些关于 Flux 的新文章，想分享出来。

#### Joshua Zenn – Introduction to GitOps with Flux v2

[这篇文章](https://armmaster17.github.io/2021/11/07/gitops1/)加入了越来越多新内容之列：先用通俗的语言解释 GitOps，再带读者一步步搭起 Flux。系列的第二篇很快就会写完。

#### Ross Fairbank – GitOps with Flux

Ross 是 GiantSwarm 的平台工程师，他在[自己的文章](https://www.giantswarm.io/blog/gitops-with-flux-giant-swarm)里相当详细地讲了 Flux 项目的历史、目标与架构，尤其是最新版本。

文章写得很好——去看看吧。

#### Michael Irwin – Compose with K8s and Flux

很高兴看到我们社区中一位朋友写的[这篇文章](https://blog.mikesir87.io/2021/07/compose-with-k8s-and-flux/)。Michael Irwin 曾在 KubeCon 我们的展台上演讲，也是 Slack 等渠道的常客。为了交代背景，他这样开头：

> *Compose 规范正在被慢慢用到「直接用 Docker 跑容器」之外的场景。我们有 [ACI](https://docs.docker.com/cloud/aci-integration/)、[ECS](https://docs.docker.com/cloud/ecs-integration/)，以及一个实验性的 Kubernetes 后端。思路是用一份规范定义你的应用，然后以多种方式部署它。*

文章包含了所有需要的步骤、漂亮的图和一段视频 demo。一定要看看！

### 网站与文档动态

我们更新了所用的 `docsy` 主题与 `hugo` 版本：现在可以享受到样式修复、draw.io 集成以及许多上游改动。

[Flux 博客总览页](https://fluxcd.io/blog/)以前有点单调。我们为博客文章加了特色图、让条目之间更「透气」，让它在视觉上更吸引人。

文档也有许多补充和修复。新增的采纳者包括 Identinet、Omaze 和 Virginia Tech。

感谢 Dennis Staiger、Gregory Vander Schueren、Jan Christoph Ebersbach、Jim Van Fleet、Kingdon Barrett、Lloyd Chang、Michael Irwin、Scott Rigby、Stefan Prodan、Valér Orlovský、Zephirin Broussard 的帮助！

所有 Flux 项目维护者的合并列表现在已上线，同时出现在 Flux 的[社区仓库](https://github.com/fluxcd/community/blob/main/project/flux-project-maintainers.yaml)和 [maintainers.cncf.io](https://maintainers.cncf.io/) 上。这是把治理也「GitOps 化」的又一步。

## Flux 项目事实

我们为共同做出来的东西非常自豪，这里再重申一些 Flux 的事实——它们算得上是我们的使命宣言。

1. 🤝 Flux 同时为应用和基础设施提供 GitOps。Flux 与 Flagger 以金丝雀、feature flag 和 A/B 发布来部署应用。Flux 也能管理任何 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只需 push 到 Git，剩下的 Flux 来做。Flux 通过自动协调（reconciliation）实现应用部署（CD），并（借助 Flagger）实现渐进式交付（PD）。Flux 甚至可以替你把自动化容器镜像更新推回 Git（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协同工作：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以把 S3 兼容的 bucket 作为源）、所有主流容器镜像仓库，以及所有 CI 工作流提供方。
4. ☸️ Flux 适配任何 Kubernetes 与所有常见 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），所以它自然就落位了。
5. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。借助 Cluster API，多集群的基础设施与应用开箱即用：Flux 可以用一个 Kubernetes 集群管理同集群或其他集群中的应用、自行拉起额外集群，并管理集群的生命周期与集群舰队。
6. 📞 Flux 会告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只需「git push」，就能在 Slack 和[其他聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
7. 👍 用户信任 Flux：Flux 是 CNCF 孵化项目，并在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
8. 💖 Flux 有一个非常好相处的可爱社区！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes 的 controller-runtime，所以任何人都能贡献，功能也很容易被扩展。

## 结束语

如果你喜欢读到的内容并想参与进来，这里有几个不错的途径：

- 参加我们[即将举行的 dev 会议](https://fluxcd.io/community/#meetings)：2021-12-02 或 2021-12-08。
- 到 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 参加[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全是 Flux 新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈。
- 社交媒体：在 Twitter 上[关注 Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

---

## 总结

- **两个版本会打断你**：0.21 改了 `flux bootstrap` 的默认 SSH 算法，老集群要删掉 `flux-system` secret 再 bootstrap；0.24 给 Helm 仓库加了 50MiB / 10MiB 的体积上限，仓库大的会直接拉取失败。
- **0.23 的校验和换算法是安全修复，不是性能优化**。SHA1 → SHA256 针对的是 chosen-prefix 与长度扩展攻击，下游 controller 自算比对意味着中间人换包会被发现，前提是 Source 的 Status 本身可信。
- **`primaryReadyThreshold` 解决的是灰度的「就绪判定」粒度问题**。以前 primary 只要求有 Pod 可用，现在可以要求达到某个百分比，避免只有一个 Pod 活着就把流量切过去。
- **RFC 流程的引入是治理成熟的标志，也意味着决策变慢**。多租户的三份 RFC 会影响跨 namespace source ref 的访问控制模型，用 Flux 做平台层的团队应该在这时就参与，等落地再改成本更高。
- **容易踩的坑**：把 `flux bootstrap` 的 PAT 写在环境变量里久了会习惯性忽略 0.22 的交互式提示；实际上 0.22 起不再强制要求环境变量，CI 里反而要注意别让提示挂住流水线。
- 一句话概括：这个月的 Flux 主要在做「补安全债 + 开治理流程」，功能增量不大，但升级动作必须做。
