# Flux：2021 年 9 月更新

> 原文标题：Flux: September 2021 update
> 原文链接：https://www.cncf.io/blog/2021/09/07/flux-september-2021-update/
> 发布日期：2021-09-07
> 原文作者：Daniel Holback

---

## 核心要点

- Flux v0.17.0 发布，**没有破坏性变更**，官方建议所有用户尽快升级。
- 该版本改进了 garbage collector，使其能与 Strimzi Kafka Operator、Redis Operator、Prometheus Operator 等控制器协同工作。
- Notification controller 新增 Telegram、Lark、Matrix 通知渠道；Kustomize controller 对齐到 Kustomize v4.3.0。
- Flagger 1.13.0 支持 Open Service Mesh，且从该版本起容器镜像使用 sigstore/cosign 签名。
- Flux Operator 上架 Operator Hub，支持 Red Hat OpenShift 4.6 / 4.7 / 4.8，也可在 OKD 上使用。
- 社区方面，Somtochi Onyekwere 成为 Flux notification controller 的 maintainer；上个月有 15 人参与网站与文档贡献。

## 导读

这是 Flux 项目 2021 年 9 月的月度更新，覆盖 8 月发生的事。内容分三块：项目自述的七条「Flux 是什么」、本月的版本与生态进展（Flux 0.17.0、Flagger 1.13.0、Operator Hub 上架），以及社区动态与会议安排。读完之后你能知道要不要升级、升级后多出哪些通知渠道、以及在 OpenShift 上装 Flux 的路径变短了多少。

---

随着 Flux 项目家族及其社区不断成长，我们希望每月向你通报已经落地的内容、可供集成的新能力，以及你可以参与的地方。可在此阅读[上个月的更新](https://fluxcd.io/blog/2021/08/august-2021-update/)。

让我们回顾 8 月发生了什么——事情实在太多了！

## Flux 项目概览

我们对自己做出来的东西非常自豪，这里想重申一些 Flux 的事实——它们算是我们在 Flux 上的使命陈述。

1. 🤝 **Flux 同时为应用和基础设施提供 GitOps**。Flux 与 Flagger 一起，用金丝雀发布、特性开关和 A/B 发布来交付应用。Flux 也能管理任意 Kubernetes 资源，基础设施与工作负载的依赖管理是内建的。
2. 🤖 **只需推送到 Git，剩下的交给 Flux**。Flux 通过自动协调（reconciliation）实现应用交付（CD），并在 Flagger 的帮助下实现渐进式交付（PD）。Flux 甚至能替你回推到 Git——自动更新容器镜像到 Git（镜像扫描与打补丁）。
3. 🔩 **Flux 与你现有的工具协同工作**：Flux 支持你的 Git 提供商（GitHub、GitLab、Bitbucket，甚至可以把兼容 S3 的 bucket 作为来源）、所有主流容器仓库，以及所有 CI 工作流提供商。
4. ☸️ **Flux 可与任何 Kubernetes 及所有常见 Kubernetes 工具链配合**：Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、准入控制器），都能自然地融入。
5. 🤹 **Flux 支持多租户（以及「多一切」）**：Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群的基础设施与应用借助 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同集群或其他集群中的应用、自行拉起新的集群，并管理集群的生命周期与集群舰队。
6. 📞 **Flux 会告警、会通知**：Flux 提供健康评估、向外部系统告警，以及外部事件处理。只需一次 `git push`，就能在 Slack 和[其他聊天系统](https://github.com/fluxcd/notification-controller/blob/main/docs/spec/v1beta1/provider.md)收到通知。
7. 💖 **Flux 有一个很好相处、非常可爱的社区！** 我们欢迎任何形式的贡献者。Flux 的各个组件构建在 Kubernetes 核心的 controller-runtime 之上，因此任何人都能参与贡献，其功能也很容易被扩展。

这部分内容现在已经出现在 [https://fluxcd.io](https://fluxcd.io/) 的首页上——欢迎告诉我们你的看法！

## Flux 家族动态

### Flux 0.17.0

我们发布了 Flux v0.17.0。你会很高兴地知道，这个版本没有破坏性变更。我们鼓励所有用户尽快升级。

本次发布的一些亮点：

- Flux 的垃圾回收器（garbage collector）得到改进，可以很好地与 Strimzi Kafka Operator、Redis Operator、Prometheus Operator 等其他控制器协同工作。
- Notification controller 现在除了[许多其他渠道](https://fluxcd.io/docs/components/notification/provider/#specification)外，还能向 Telegram、Lark 和 Matrix 发送告警。
- Kustomize controller 已更新到与最新的 Kustomize v4.3.0 版本保持一致。

最近一些社区成员提升了贡献力度，尤其是在这个版本中。因此我们要祝贺 Somtochi Onyekwere 成为 Flux notification controller 的 maintainer（详见后文）！感谢 [Somtochi](https://github.com/SomtochiAma) 对 Flux 项目的所有贡献。

同时也要向 Allen Porter 和 Chanwit Kaewkasi 致谢，感谢他们帮助我们搭建 Flux CLI 的测试框架！

### Flagger 1.13.0

这个 Flagger 版本带来了对 [Open Service Mesh](https://openservicemesh.io/) 的支持。更多细节见 [OSM 渐进式交付教程](https://github.com/fluxcd/flagger/blob/main/docs/gitbook/tutorials/osm-progressive-delivery.md)。

从这个版本开始，Flagger 的容器镜像使用 [sigstore/cosign](https://github.com/sigstore/cosign) 签名，详情见 Flagger 的 cosign 文档。

### Flux 进入 Operator Hub

我们很高兴地告诉你，[Flux Operator 现在已在 Operator Hub 上](https://operatorhub.io/operator/flux)，它支持 Red Hat OpenShift 4.6、4.7 和 4.8 版本。面向 OpenShift 的 Flux Operator 可以直接通过 OpenShift Web 控制台的 Operators 标签页安装。它在 OKD（驱动 OpenShift 的社区发行版）上同样可用。

OpenShift 上的 Flux 特性：

- 一键安装
- 自动升级
- Flux 资源的 UI

面向 OpenShift 的 Flux Operator 为所有 Flux 资源提供了 UI。

原文此处配了一张截图，展示 GitRepository 的 UI——它可以创建一个新的 GitRepository 对象，作为其他对象的来源。

> 💡 **译注**：Operator Hub 上架的实际意义是「安装路径统一」。在此之前，在 OpenShift 上启用 Flux 通常要手工 `flux bootstrap` 或写一套 Kustomize 清单，还要自己处理升级；封装成 Operator 后，安装、升级、资源可视化都收敛到 Web 控制台里的一个入口，本质上把 Flux 从「需要熟悉 CLI 的工具」变成了 OpenShift 平台的一部分。

安装步骤请参考 [Flux 的 OpenShift 文档](https://fluxcd.io/docs/use-cases/openshift/)。

如果你有任何问题或反馈，请在 Slack 上联系 Chanwit 或 Kingdon。

## 即将举行的活动

及时同步 Flux 的新特性与进展、并提供简单的方式让你看到我们的工作成果、与工程师直接交流，这很重要。

### Flux Bug Scrub

许多 Flux 用户和贡献者发现 Bug Scrub 是一个很有帮助的聚会，其中还包括一些 maintainer 和常客。Bug Scrub 是一个每周的 Zoom 电话会议，我们讨论 fluxcd 组织在 GitHub 上的开放 issue，聚焦点很窄：如何在最短时间内推动每个 issue 前进。我们的目标是让尽可能多的开放 issue 得到关注，同时留出一些时间讲故事。由于 Flux 的开发进展非常快，总有大量内容可聊。

Bug Scrub 的形式旨在每周把更多 Flux 知识传播给更多有兴趣找到自己贡献 Flux 之路的人。我们会用几分钟聊 issue，形式极简，目的只是避免每周重复回溯或重复讨论。你不需要是程序员才能参加；任何知识水平的 Flux 用户、issue 报告者或潜在贡献者都欢迎到场。抓住机会参与，帮助我们一起建设社区。时间投入非常小！

你可以在 Flux 网站上找到我们的日历，多亏了一些更新，现在查找[下一次 Bug Scrub 会议的日期与时间](https://fluxcd.io/#calendar)比以往更加方便。

Zoom 链接会在会议开始前几分钟通过 Slack 广播。更多活动细节请订阅 [CNCF Flux Dev 日历](https://fluxcd.io/community/#subscribing-to-the-flux-dev-calendar)。所有参会者都会被要求提前 RSVP，方式是在 Bug Scrub 的 Slack 线程里发帖，并简短地做个自我介绍——如果你是 Flux 贡献者团队的新人。

欢迎加入 [CNCF Slack](https://slack.cncf.io/) 上的 [#flux](https://cloud-native.slack.com/archives/CLAJ40HV3) 频道，来找我们一起参加 Bug Scrub。希望在那里见到你！

## 其他消息

### 网站与文档的消息

**📹 资源与视频**：作为一个社区，我们不仅为 Flux 项目持续创新与改进而自豪，也为社区成员愿意站出来讲述自己如何使用这些工具、取得了什么成果而自豪。

演讲与资源列表过去在站点上埋得比较深——现在它们有了自己的页面，可以在那里大放异彩：<https://fluxcd.io/resources/>

如果你更喜欢通过视频了解 Flux，你可能会喜欢这里！

**📆 我们的日历**：从现在起，所有即将举行的 Flux 相关活动、会议、工作坊和专场都会出现在新的日历区块中——就在首页上：<https://fluxcd.io/#calendar>

为此我们复用了由 CNCF 基础设施提供的 Flux 日历，所以如果你过去[订阅过它](https://fluxcd.io/community/#subscribing-to-the-flux-dev-calendar)，你将继续在那里收到所有信息。

**🤝 感谢大家！** 上个月有 15 人参与了网站和文档的贡献——我们对每个人在细节上的投入和帮助非常满意。非常感谢——如果你希望看到某些改进，或者想帮忙做点什么，请告诉我们！

### Somtochi Onyekwere 加入 Flux maintainer

我们很高兴看到 Somtochi Onyekwere 加入 Flux 项目的 maintainer 名单。自从她开始参与 Flux 项目以来，到现在几乎为所有仓库都做过贡献。最近她在 notification-controller 上工作，让它能够与各种其他通知提供商对话。

在参与 Flux 之前，她在 Kubernetes SIG Cluster Lifecycle 的 Cluster Addons 项目中工作。可以看看她关于 [2020 年 Google Summer of Code 项目](https://kubernetes.io/blog/2020/09/16/gsoc20-building-operators-for-cluster-addons/)的文章。

非常感谢你的辛勤付出，Somtochi——我们很高兴你能加入团队！

### 写 Flux 的人

Batuhan Apaydın 写了 Falcosidekick 系列的新一期。这个系列讲的是如何用 Falco、Falcosidekick 和一个 FaaS 构建 Kubernetes 响应引擎。这一次的客串主角是 Flux！

文章采用循序渐进的方式，写得很好。我们很高兴继续与 Falco 项目合作。完整文章见：https://falco.org/blog/falcosidekick-reponse-engine-part-8-fluxv2/

## 完毕

如果你喜欢读到的内容并希望参与进来，这里有一些不错的切入点：

- 参加我们[即将召开的开发会议](https://fluxcd.io/community/#meetings)：2021-09-01 12:00 UTC，或 2021-09-09 15:00 UTC。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊。
- 参与[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 如果你完全是 Flux 新手，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)，并给我们反馈。
- 社交媒体：在 Twitter 上[关注 Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

我们期待与你共事。

---

## 总结

- **升级判断很简单**：Flux v0.17.0 无破坏性变更，官方建议尽快升级；真正的收益在 garbage collector 与其他 Operator 的兼容性，以及新增的 Telegram / Lark / Matrix 通知渠道。
- **供应链安全开始进入默认配置**：Flagger 1.13.0 起镜像由 sigstore/cosign 签名，这是渐进式交付工具链在供应链完整性上的一次基础设施级调整。
- **OpenShift 用户的接入成本明显下降**：Operator Hub 上架后可以用 Web 控制台一键安装、自动升级，并直接看到 GitRepository 等 Flux 资源。
- **别把月度更新当版本说明读**：文中「Flux 项目概览」七条是长期有效的定位描述，版本号、会议时间则高度时效（本文对应 2021 年 8 月至 9 月初），引用前要核对当前文档。
- **参与门槛低**：Bug Scrub 每周一次、不要求编程背景，是了解项目边界与 issue 状态的最低成本入口。

一句话概括：这是一次「无破坏性变更 + 生态接入变宽」的常规月度推进。
