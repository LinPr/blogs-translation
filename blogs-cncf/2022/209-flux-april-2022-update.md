# Flux 2022 年 4 月更新

> 原文标题：Flux April 2022 update
> 原文链接：https://www.cncf.io/blog/2022/05/04/flux-april-2022-update/
> 发布日期：2022-05-04

---

## 核心要点

- Flux 0.29 是 4 月主线：4 项 breaking change 集中在凭证入口——文件式 `KubeConfig`（`CAFile` / `KeyFile` / `CertFile` / `BearerTokenFile`）永久禁用；`TLSClientConfig.Insecure` 与 `ExecProvider` 改为默认关闭，需显式打开 `--insecure-kubeconfig-tls` / `--insecure-kubeconfig-exec`。
- 新增「失败恢复」通知：当一次失败的 reconcile 之后紧跟一次成功，会自动发出通知，补上了原先只报错不报恢复的空白。
- HelmRepository 引入可选的**内存缓存**，用 `--helm-cache-max-size`、`--helm-cache-ttl`、`--helm-cache-purge-interval` 控制，解决并发 reconcile 时反复加载并反序列化 index 文件导致内存占用过高的问题。
- Source 产物保留策略变为可配置：`--artifact-retention-ttl` 默认 60s、`--artifact-retention-records` 默认 2 条。
- 指数退避重试的默认值从 `5ms / 1000s` 调整为 `--min-retry-delay` 750ms、`--max-retry-delay` 15min，原因是旧默认值会削弱 controller 的自愈能力（例如反复重连失败的 SSH 连接）。
- Flagger 1.20.0 修掉了 canary 回滚行为，并把 canary 分析结果导出为 Prometheus metrics。

## 导读

这是 Flux 项目按月发布的进展汇总，覆盖 4 月里 Flux 2、Flagger、Terraform-controller、Weave GitOps 以及生态集成的落地情况。最有信息量的部分是 0.29 系列的 breaking change——它一次性把文件式 `KubeConfig` 凭证、`ExecProvider`、`TLSClientConfig.Insecure` 三个历史上被诟病为「不安全实践」的入口关掉，读懂这四条就能预判升级时会踩什么坑。除此之外，几个新的 CLI flag 直接对应可观测的现实问题：重试间隔太长导致自愈慢、Helm index 反复反序列化吃内存。剩下的部分是会期安排与社区动态，可按需跳读。

---

随着 Flux 家族的项目与其社区不断壮大，我们希望每月向你通报已经落地的内容、可供集成的新能力，以及你可以参与进来的地方。上一期更新见[这里](https://fluxcd.io/blog/2022/03/february-update/)。

现在是 2022 年 5 月初——让我们回顾一下 4 月发生了什么，内容非常多！

**更新：** 本文早期版本提到将参与 KubeCon 之前的 Bug Bash。很遗憾我们不得不取消参与。

## Flux 家族的新动态

### 最新的 Flux 版本系列是 0.29

这是最新最好的版本，但在进入特性与改进清单之前，先看看 breaking change：

- 从这个版本开始，`RUNTIME_NAMESPACE` 环境变量不再用于配置 storage 对外暴露的 HTTP/S 地址。取而代之的是必须使用[变量替换](https://kubernetes.io/docs/tasks/inject-data-application/define-interdependent-environment-variables/#define-an-environment-dependent-variable-for-a-container)，具体做法见 v0.5.2 的 [changelog 条目](https://github.com/fluxcd/flux2/releases#052)。
- 基于文件的 `KubeConfig` 选项已被永久禁用（例如 `TLSClientConfig.CAFile`、`TLSClientConfig.KeyFile`、`TLSClientConfig.CertFile` 与 `BearerTokenFile`）。这项改动的动因是：不鼓励把 Kubernetes token 挂载进 controller 容器的文件系统这种不安全做法。
- `KubeConfig` 文件中 `TLSClientConfig.Insecure` 的使用默认禁用，但可以在 controller 层用 `--insecure-kubeconfig-tls` 打开。
- `KubeConfig` 文件中 `ExecProvider` 的使用默认禁用，但可以在 controller 层用 `--insecure-kubeconfig-exec` 打开。

把这些放一边，以下是本次发布的高亮内容：

{{< figure src="/images/posts/cncf/209-flux-april-2022-update/01-reconcile.svg"
    caption="Flux 的 reconcile 链路与 0.29 的改动落点：凭证收紧发生在 controller 连集群这一段，可调参数则落在 source 产物回收与重试退避上；notification 新增的「恢复」事件补上了失败之后的状态回正通知。" >}}

#### 通知能力改进

现在会发出一种新的通知，用于标识从失败中恢复。当一次失败的 reconcile 之后紧跟一次成功的 reconcile 时触发。

#### HelmRepository 的内存缓存

为 HelmRepository 增加了可选的 in-memory cache，解决 index 文件在并发 reconcile 中被加载并反序列化、从而造成巨大内存占用的问题。可通过这些 flag 配置：`--helm-cache-max-size`、`--helm-cache-ttl`、`--helm-cache-purge-interval`。

#### Source 产物保留可配置

Garbage Collection 默认启用，现在其保留选项可通过 flag 配置：`--artifact-retention-ttl`（默认 60s）与 `--artifact-retention-records`（默认 2）。它们分别定义产物的最小存活时间与一次回收后最多保留的产物数量。

#### SSH 连接的密钥交换算法可配置

使用 `--ssh-kex-algos`。注意这只对 `go-git` 的 `gitImplementation` 或 `libgit2` 的 `gitImplementation` 生效，且仅在启用 Managed Transport 时有效。

#### 指数退避重试设置可配置

通过新 flag：`--min-retry-delay`（默认 750ms）与 `--max-retry-delay`（默认 15min）。此前默认值是 5ms 和 1000s，在某些情况下会削弱 controller 的自愈能力（例如重试失败的 SSH 连接）。

#### libgit2 Git 实现获得实验性的 managed transport

现在具备自愈能力，可在长连接变为 stale 时从故障中恢复。

#### SOPS 重构与优化

包含多项改进并扩展了代码覆盖率。Age 身份现在只导入一次并重复使用，从而优化了解密操作之间的 CPU 与内存占用。

#### Helm chart 目录加载器改进

引入安全目录加载器，改进了 Helm chart 路径的处理方式。

关于本系列更详细的变更清单，请参阅 [0.29.0](https://github.com/fluxcd/flux2/releases/tag/v0.29.0)、[0.29.1](https://github.com/fluxcd/flux2/releases/tag/v0.29.1)、[0.29.2](https://github.com/fluxcd/flux2/releases/tag/v0.29.2)、[0.29.3](https://github.com/fluxcd/flux2/releases/tag/v0.29.3)、[0.29.4](https://github.com/fluxcd/flux2/releases/tag/v0.29.4) 与 [0.29.5](https://github.com/fluxcd/flux2/releases/tag/v0.29.5) 的 changelog。

> 💡 **译注**：这四条 breaking change 指向同一个设计取舍——**把「攻击面」和「便利性」分开计价**。文件式 `KubeConfig` 和 `ExecProvider` 之所以被关掉，是因为它们允许 controller 从自己容器的文件系统里读取凭证或执行任意命令，一旦 controller 被攻破（而 GitOps controller 天生有跨集群写权限），这些便利入口就是横向移动的跳板。注意它没有直接删掉功能，而是留了 `--insecure-` 前缀的 flag：这是一种刻意让使用者「不舒服」的设计——你必须显式打上 insecure 字样，才会在 review 时被看到。

### Flagger 1.20.0

这个版本改进了 AppMesh、Contour 与 Istio 集成。

#### 改进

- AppMesh：新增注解以启用 Envoy access logs [#1156](https://github.com/fluxcd/flagger/pull/1156)
- Contour：更新 httproxy API 并启用 `RetryOn` [#1164](https://github.com/fluxcd/flagger/pull/1164)
- Istio：当 port discovery 与 delegation 为 true 时补充 destination port [#1145](https://github.com/fluxcd/flagger/pull/1145)
- Metrics：将 canary 分析结果输出为 Prometheus metrics [#1148](https://github.com/fluxcd/flagger/pull/1148)

#### 修复

- 修复 canary 回滚行为 [#1171](https://github.com/fluxcd/flagger/pull/1171)
- 确认提升门槛打开后缩短指标分析周期 [#1139](https://github.com/fluxcd/flagger/pull/1139)
- 修复 Istio Grafana dashboard 中时间单位错误 [#1162](https://github.com/fluxcd/flagger/pull/1162)
- 修复 podinfo helm chart 中的 service 开关条件 [#1146](https://github.com/fluxcd/flagger/pull/1146)

### Flux 生态

#### Flux Subsystem for Argo

在最新版本中，我们在 Argo CD UI 里增加了启用 Flux Subsystem 的复选框。我们还有一篇[使用 TF-controller 搭配 Flux Subsystem for Argo 的教程](https://flux-subsystem-argo.github.io/website/tutorials/terraform/)。这样你就有了 Crossplane 之外的另一条管理基础设施的路径。

#### Terraform-controller

我们发布了 TF-controller v0.9.4，这是一个修 bug 的版本。我们还在路线图中加入了**云成本估算**。欢迎就你期望这个特性如何工作给我们反馈：

- Issue 提在这里：<https://github.com/weaveworks/tf-controller/issues>，以及
- 讨论开在这里：<https://github.com/weaveworks/tf-controller/discussions>

#### Weave GitOps

Weave GitOps 是 Flux 的一个强大的开源扩展，它提供部署洞察，让 GitOps 式的持续交付更容易被团队采纳与规模化。你可以很容易地把它装在一个已有的 Flux 环境旁边，作为标准的 Helm 资源添加（或移除）。

[v0.8.0 版本](https://github.com/weaveworks/weave-gitops/releases/tag/v0.8.0)带来了多 namespace 查询，让你能在 Web UI 里看到整个集群的对象；此外还有若干 UI 改进与 bug 修复，以及对 Source `v1beta2` API 的支持——这项 breaking change 意味着我们现在要求 Flux v0.29.0 或更高版本。

## 近期与即将举行的活动

及时告诉你 Flux 的新特性与进展、并提供简单的方式看到我们的工作、与工程师交流，对我们很重要。

### 近期活动（ICYMI）📺

我们很幸运拥有这么大的用户、贡献者与集成方社区，许多人都乐于分享自己的经验。3 月有几场分享值得推荐：

[Managing Thousands of Clusters and Their Workloads with Max Joans Werner](https://youtu.be/V1AOVwzmIKE?t=272) D2iQ 使用 Flux 在其产品中自动实现这种体验。跟随 Max 参加这场关于用 GitOps 做多集群管理的动手实践。

[CNCF on-demand webinar: Flux for Helm Users with Scott Rigby](https://youtu.be/r_vKf5l1D1M) Flux 与 Helm 的 maintainer Scott Rigby 带你巡览 Flux 的 Helm Controller，介绍 Flux 为 Helm 带来的额外价值，然后演示如何用 Flux 管理 helm release。

[Women In GitOps Panel](https://youtu.be/0bwM40Ye5bQ?t=2) 我们以 GitOps 的方式庆祝了国际妇女节。这场活动聚集了创新、挑战并拥抱 GitOps 世界的女性榜样。她们在行业内取得了巨大成功，将分享自己的历程，并探讨为什么「Get on GitOps」很重要。

[Securing GitOps Debug Access with Flux, Pinniped, Dex, & GitHub with Leigh Capili](https://youtu.be/etbvuV9EjLc?t=284) 在这场现场演示中，Leigh 将展示 Flux、Pinniped 与 Dex 这个极其灵活的开源组合如何让团队在生产事故中留下可追溯的解决方案。他会探讨用 Kubernetes 与 git 进行高效团队调试的习惯。

[Security: The Value of SBOMs with Dan Luhring (Anchore)](https://youtu.be/-3K74I7t7CQ?t=447) 在这场分享中，Anchore 的 OSS 工程经理 Dan Luhring 深入讲解 SBOM——它是什么、为什么需要、常见用例，以及如何用 Flux 的 SBOM 作为示例让自己的流水线具备生成与校验 SBOM 的能力。

[OpenSource 101: WTF is GitOps & Why Should You Care? with Priyanka Ravi](https://youtu.be/arZVt-3HHP0) Pinky 从个人经验出发，分享为什么 GitOps 是打造一流交付与平台团队的关键一环，简要概述定义、CNCF 原则与 Flux 的能力：多租户、多集群（多一切！）、面向应用与基础设施等等。

[From Zero to GitOps Heroes with Mae Large, Russ Parmer, & Priyanka Ravi](https://youtu.be/73kOXNTrNVU?t=431) 在这场分享中，Mae、Pinky 与 Riss 分享了他们的关键经验：从早期把 GitOps 当作一种理念与方法论来评估，到它在不到 1 年内演变为事实上的自动化软件变更流程。

### 即将举行的活动 📆

我们很高兴地宣布 5 月有多场活动——欢迎收看，了解更多关于 Flux 与 GitOps 最佳实践的内容，认识团队并加入社区。

#### Flux Bug Scrub

我们的 Flux Bug Scrub 仍然每周举行，依然是参与 Flux 最好的方式之一。它是一种友好而欢迎的方式，让你了解如何贡献，以及 Flux 作为一个项目是如何组织的。

接下来的日期是：

- 5 月 04 日 12:00 UTC，14:00 CEST
- 5 月 12 日 10am PT / 1pm ET
- 5 月 18 日 12:00 UTC / 14:00 CEST
- 5 月 26 日 10am PT / 1pm ET

我们对主题很灵活，通常跟随小组或分享者的兴趣。如果你想以任何一种身份加入，直接来就好；如果有问题，可以在 Slack 上找 Kingdon。

我们最近很喜欢这个 [k3d git server 的演示](https://www.youtube.com/watch?v=hNt3v0kk6ec)。它是一个运行在 Kubernetes 之外的本地 Git server，用真实但简单的方式支持离线开发，不依赖 GitHub 或其他托管服务。

#### KubeCon / CloudNativeCon Europe 2022 即将到来

和云原生领域的其他所有项目一样，我们正忙着为 [KubeCon / CloudNativeCon Europe 2022](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 做准备，活动将于 2022 年 5 月 16–20 日在西班牙 Valencia 举行（当然也有线上）。

一旦一切确认，我们会单独发布公告，但我们想先告知你大概会有什么，方便你安排或与我们协作！

#### Bug Bash

很遗憾，这次 KubeCon 我们不会参与 Bug Bash！

尽管早先的公告称我们会做这件事，但我们觉得自己做不好。如果你一直在期待，很抱歉——不过你知道吗：我们还有每周的 Bug Scrub！那是你每周一对一的学习辅导，帮你掌握参与 Flux 的门道！

#### 5 月 16 日，周一

13:00 – 17:00（Room 2H – Event Center）：Flux 项目会议：我们将以一场面向所有 Flux 用户、贡献者、maintainer 以及一般感兴趣者的线下会议，开启 Flux 的聚会与庆祝。这是一次相互认识、聊天、了解大家兴趣、并可能开始贡献的机会。（[在此报名](https://linuxfoundation.surveymonkey.com/r/WYGBGPZ)。）现场联系人是：Scott Rigby、Somtochi Onyekwere 与 Stefan Prodan。

> 欢迎参加 Flux Maintainer Stefan Prodan、Somtochi Onyekwere 与 Scott Rigby 于 5 月 16 日（周一）CEST 13:00–17:00 在 KubeCon EU 现场举行的 Flux 项目会议
>
> 点击此处（[链接](https://linuxfoundation.surveymonkey.com/r/WYGBGPZ)）报名 Flux 项目会议。请注意，你必须先注册 KubeCon + CloudNativeCon Europe（[链接](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)）才能参加这场会议。
>
> 详情：Flux 项目会议，5 月 16 日周一，13:00 – 17:00 CEST，Room 2H | Event Center
>
> 名额有限 *请注意：本场会议不提供直播、录像或任何线上参与方式。*

#### 5 月 17 日，周二 —— [GitOpsCon](https://events.linuxfoundation.org/gitopscon-europe/program/schedule/)

大量关于 GitOps 总体以及 Flux 具体的分享，下面是值得期待的一小部分：

- [What is GitOps and How to Get It Right – Dan Garfield (Codefresh); Chris Short (AWS) & Scott Rigby (Weaveworks)](https://sched.co/zrpk)（9:00 – 9:35）
- [Hiding in Plain Sight – How Flux Decrypts Secrets – Somtochi Onyekwere (Weaveworks)](https://sched.co/zrq5)（11:05 – 11:15）
- [Taming the Thundering Gitops Herd with Update Policies – Joaquim Rocha & Iago López Galeiras (Microsoft)](https://sched.co/zrqK)（11:35 – 11:45）
- [GitOps and Progressive Delivery with Flagger, Istio and Flux – Marco Amador (Anova)](https://sched.co/zrqW)（13:20–13:30）
- [Creating A Landlord for Multi-tenant K8s Using Flux, Gatekeeper, Helm, and Friends – Michael Irwin (Docker)](https://sched.co/zrqf)（13:35–14:05）
- [GitOps, A Slightly Realistic Situation on Kubernetes with Flux – Laurent Grangeau (Google) & Ludovic Piot (theGarageBandOfIT)](https://sched.co/zrqi)（14:10 – 14:40）
- [Solving Environment Promotion with Flux – Sam Tavakoli & Adelina Simion (Form3)](https://sched.co/zrql)（14:10 – 14:40）
- [Managing Thousands of Clusters and Their Workloads with Flux – Max Jonas Werner (D2iQ)](https://sched.co/zrqu)（14:55 – 15:25）
- [Crossing the Divide: How GitOps Brought AppDev & Platform Teams Together! – Russ Palmer (State Farm) & Priyanka 'Pinky' Ravi (Weaveworks)](https://sched.co/zrqx)（15:30 – 16:00）
- [GitOps Everything!? We Sure Can!, AppsFlyer](https://sched.co/zrr0)（15:30 – 16:00）
- [Lightning Talk: Addressing Log4Shell with Software Supply Chains – Duane DeCapite (VMware)](https://sched.co/ytwg)（18:04 – 18:09）

#### 5 月 18 日（周三）– 5 月 20 日（周五）—— [KubeCon](https://kccnceu2022.sched.com/?iframe=no)

这三天我们会在 Flux 展台（线上线下都在），欢迎过来聊聊。我们准备了大量分享、演示以及充足的时间来聊天、认识大家、提问并一起碰撞新想法！

除此之外，以下是这几天的分享、工作坊与 session 清单：

- 周三 18 日：[Flux Security Deep Dive – Stefan Prodan (Weaveworks)](https://sched.co/ytlV)（11:55 – 12:30）
- 周三 18 日：[Intro to Kubernetes, GitOps, and Observability Hands-On Tutorial – Johee Chung (Microsoft) & Tiffany Wang (Weaveworks)](https://sched.co/ytkj)（11:00 – 12:30）
- 周三 18 日：[Flux Bug Scrub – Kingdon Barrett](https://weaveworks.zoom.us/j/85821738864?pwd=cjk4QjRabEpUVlRlcFBqMm9UZ2xNZz09)（13:00 – 14:00）
- 周三 18 日：[A New Generation of Trusted GitOps for Mixed K8s and Non-K8s End Users – Alexis & Vasu Chandrasekhara (SAP)](https://sched.co/ytmW)（15:25 – 16:00）
- 周四 19 日：[GitOps to Automate the Setup, Management and Extension a K8s Cluster – Kim Schlesinger (DigitalOcean)](https://sched.co/yto4)（11:00 – 12:30）
- 周四 19 日：Flux Project Office Hour – Paulo Gomes (Weaveworks)（13:30 – 14:15）
- 周五 20 日：[Observing Fastly's Network at Scale Thanks to K8s and the Strimzi Operator – Fernando Crespo & Daniel Caballero, (Fastly)](https://sched.co/ytrM)（11:00 – 11:35）
- 周五 20 日：[Simplifying Service Mesh Operations with Flux and Flagger – Mitch Connors (Google) & Stefan Prodan (Weaveworks)](https://kccnceu2022.sched.com/#)（14:55 – 15:30）

请注意：以上内容都可能变化。请事先复核日程。如有问题或希望参与上述任何一项，请在 Slack 上联系 Vanessa Abankwah 或 Daniel Holbach。

我们非常期待在那里见到你！

### GitOps Days 2022

GitOps Days 2022 是一场免费的 2 天线上活动，时间为 2022 年 6 月 8–9 日。

这是你 GitOps 之旅的**那个**活动！刚起步？想把 GitOps 推进到下一阶段？我们会覆盖你成功所需的全部步骤！

活动每天从 **9:00 am PT 到约 3:00 pm PT** 进行，作为免费线上活动。

✨✨ [立即注册](https://go.weave.works/2022-GitOps-Days-US.html)预留席位，以接收日程与讲者更新。✨✨

*加入对话！* 与讲者和其他参会者聊天！在 [https://slack.weave.works](https://slack.weave.works/) 自行加入，然后在 [#gitopsdays](https://bit.ly/GitOpsDays_Slack) 找我们。

可以期待什么？

- 关于如何上手 Kubernetes 与 GitOps 的分享与教程
- Flux 用户讲述自己的用例
- 如何安全地做 GitOps
- 提供 GitOps 能力的平台：Microsoft Arc Kubernetes、AWS Anywhere、Weave GitOps、D2iQ Kubernetes Platform 等等！全部都在用 Flux！
- CNCF 中的 Flux 与 GitOps 生态
- Flux 的支持与集成：Flux + Helm、Terraform、HashiCorp Vault、Jenkins、OpenShift、Visual Studio Code 等等等等！
- 与 Flux maintainer 的技术深度探讨
- DJ Desired State 带来的音乐 🎶

## 其他消息

### 写 Flux、讲 Flux 的人

我们很喜欢你们写 Flux、分享经验、写如何把 Flux 与其他软件集成的教程。给我们提一声，我们会从这个栏目链过去！✍

#### Manage Kubernetes Secrets for Flux with HashiCorp Vault

来自 HashiCorp 的 Rosemary Wang 写了一篇很棒的博客，讲如何[用 HashiCorp Vault 为 Flux 管理 Kubernetes Secrets](https://www.hashicorp.com/blog/manage-kubernetes-secrets-for-flux-with-hashicorp-vault)。这篇 how-to 写得很细致，会带你配置 Secrets Store CSI driver 与 HashiCorp Vault，把 secret 安全地注入 Flux 或 Kubernetes 上的其他 GitOps 工具。

我们期待未来更多合作！

#### Full GitOps Tutorial: Getting started with Flux CD

这个视频适合所有刚起步的人，也适合所有喜欢好故事的人。

在这个视频里，Anais Urlichs 覆盖了

- 什么是 GitOps，Flux 如何工作
- Flux 安装
- 用 Flux 管理 Helm Chart
- 用 Flux 管理 Kubernetes Manifest
- 用 Flux 设置告警

Anais 也把这些内容写成了[博客](https://anaisurl.com/full-tutorial-getting-started-with-flux-cd/)。

#### How To Apply GitOps To Everything Using Crossplane And Flux

Viktor Farcic 又来了——看看这个很棒的视频，他展示了如何利用 Crossplane 的可扩展性与 Flux 的特性，把 GitOps 应用到不仅是 Kubernetes 中运行的应用，而是一切（基础设施、服务、运行在任何地方的应用等等）。

#### Encrypted gitops secrets with flux and age

Major Hayden 写了一篇不错的文章，讲如何正确地[用 flux 与 age 做加密的 gitops secret](https://major.io/2022/04/19/encrypted-gitops-secrets-with-flux-and-age)。

在这里你会学到如何用易用的 `age` 加密，把加密后的 kubernetes secret 安全地存进你的 GitOps 仓库。🔐

#### Basic authentication with Traefik on kubernetes

又一篇来自 Major Hayden 的文章！这次是[在 kubernetes 上用 Traefik 做基础认证](https://major.io/2022/04/20/basic-auth-with-traefik-on-kubernetes/)。

写得相当细致，会带你走完所有步骤，用 basic authentication 挡住窥探你 Traefik 后面站点的人。🛃

#### Automated Canary Deployments with Rancher Fleet and Flagger

在这个视频里，Lukonde Mwila 将演示如何用 Rancher Fleet 与 Flagger 执行自动化的 canary 部署。

### 网站与文档的消息

#### Flux Adopters 点名

我们很高兴地宣布，以下 Flux 采用者已经站出来把自己加到了我们的网站上：[Stackspin](https://www.stackspin.net/)、[Maersk](https://www.maersk.com/) 与 [Rungway](https://www.rungway.com/)。

如果你还没做，[按这里的说明](https://fluxcd.io/adopters/)操作，或者给我们发个消息，我们会帮你加上。这不仅让我们认识你、欢迎你加入社区，也让团队士气大增——知道 Flux 在世界上被用在哪里。

#### 更多文档与网站消息

我们在不断改进文档与网站——下面是最近落地的一些小事。

- 如果你一直想加入 Flux 团队却不太确定怎么做，请读我们的博客[为 Flux 做贡献](https://fluxcd.io/blog/2022/04/contributing-to-flux/)，然后在 Slack 上打个招呼！
- 大量移动端 UI 修复！
- 在 Flux 生态页面加入 [flux-subsystem-argo/flamingo](http://github.com/flux-subsystem-argo/flamingo) 与 [weaveworks/vscode-gitops-tools](https://github.com/weaveworks/vscode-gitops-tools)。
- [Flux Resources](https://fluxcd.io/resources/)下新增了视频！😍
- 各种文档修复。
- 还有一件大事：我们把所有文档从 [https://flagger.app](https://flagger.app/) 迁到了 <https://fluxcd.io/flagger>——这是一个更大动作的一部分，目标是把我们所有文档与线上存在收拢到一处，不必再维护太多基础设施。
  这件事从 Flux 成为 CNCF Incubating 项目起就在待办清单上。现在我们正在冲刺 Graduation，终于腾出手做完了。

非常感谢这些为文档与网站做出贡献的人：Ihor Sychevskyi、Kingdon Barrett、Stefan Prodan、Endre Czirbesz、Maarten de Waard 与 Patrick Rodies。

特别感谢 Ihor Sychevskyi，他最近接手修复了各处的 UI 小毛病——尤其是移动端，现在应该好用多了！

## Flux 项目事实

我们为一起做成的事感到自豪，这里重申一些 Flux 事实——它们算是我们关于 Flux 的使命宣言。

1. 🤝 Flux 同时为应用与基础设施提供 GitOps。Flux 与 Flagger 用 canary、feature flag 与 A/B 发布来部署应用。Flux 还能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内建的。
2. 🤖 只要 push 到 Git，Flux 完成剩下的。Flux 通过自动 reconcile 实现应用部署（CD）与（借助 Flagger 的）渐进式交付（PD）。Flux 甚至可以替你回推到 Git，自动更新容器镜像到 Git（镜像扫描与打补丁）。
3. 🔩 Flux 与你现有的工具协作：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用 s3 兼容的 bucket 作为 source）、所有主流容器 registry，以及所有 CI 工作流提供方。
4. 🔒 Flux 在设计时考虑安全：Pull 而非 Push、最小权限、遵循 Kubernetes 安全策略，并与安全工具和最佳实践紧密集成。更多关于我们的安全考量。
5. ☸️ Flux 适用于任何 Kubernetes 与所有常见 Kubernetes 工具：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），因此它能自然融入。
6. 🤹 Flux 支持多租户（以及「多一切」）：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用配合 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同一或其他集群中的应用、自行拉起额外集群，并管理包括生命周期与集群舰队在内的集群。
7. 📞 Flux 告警与通知：Flux 提供健康评估、向外部系统告警以及外部事件处理。只要「git push」，就能在 Slack 与[其他聊天系统](https://fluxcd.io/docs/components/notification/provider/)收到通知。
8. 👍 用户信任 Flux：Flux 是 CNCF Incubating 项目，在 [CNCF CI/CD Tech Radar](https://radar.cncf.io/2020-06-continuous-delivery) 上被评为「Adopt」（与 Helm 并列）。
9. 💖 Flux 有一个非常容易协作的可爱的社区！我们欢迎任何形式的贡献者。Flux 的组件基于 Kubernetes core controller-runtime，因此任何人都能贡献，其功能也很容易扩展。

## 结束语

如果你喜欢读到的内容并想参与进来，这里有几种不错的方式：

- 参加我们[即将举行的 dev meeting](https://fluxcd.io/community/#meetings)：2021-05-05 或 2021-05-11。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全是 Flux 新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈。
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你合作。

---

## 总结

- **升级 0.29 的第一步是查 `KubeConfig` 用法。** 文件式 `CAFile` / `KeyFile` / `CertFile` / `BearerTokenFile` 是彻底禁用，没有 flag 可以救回来；`TLSClientConfig.Insecure` 与 `ExecProvider` 只是默认关闭。如果你的 controller 依赖前一类写法，升级后会直接失败而不是降级运行，必须改成本地挂载的 `Secret` 引用或别的凭证注入方式。
- **Weave GitOps 与 Flux 版本被绑定了。** Source `v1beta2` 是 breaking change，因此 Weave GitOps v0.8.0 硬性要求 Flux ≥ 0.29.0。这提醒我们：GitOps 工具链的版本兼容性不是单向的，UI 层可能比 controller 更早抛弃旧 API。
- **重试默认值的变化比看起来重要。** 从 `5ms / 1000s` 变成 `750ms / 15min`，下限提高意味着不再密集轰炸失败目标，上限缩短意味着长时间故障能更快恢复探测。旧默认值在 SSH 长连接这类场景下会「越退越远」，把自愈能力退没了。
- **内存缓存是按需打开的，不是默认优化。** HelmRepository 的 in-memory cache 需要显式配置 `--helm-cache-max-size` 等三个 flag；不配就维持原行为。index 文件很大的仓库（例如包含大量 chart 的私有 Helm 仓库）才是它的目标场景。
- **容易踩的坑**：把 `--ssh-kex-algos` 当成全局生效——原文明确它只对 `go-git` 或 `libgit2` 的 `gitImplementation` 生效，且仅在启用 Managed Transport 时有效，默认路径下改这个 flag 不会有任何效果。
- 一句话：0.29 是一个**以安全收紧为主、以可调参数为辅**的版本，前者的代价是升级时会断，后者的收益是运维时可以调。
