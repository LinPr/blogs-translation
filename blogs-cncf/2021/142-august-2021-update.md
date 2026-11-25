# Flux 2021 年 8 月更新

> 原文标题：Flux August 2021 update
> 原文链接：https://www.cncf.io/blog/2021/08/12/august-2021-update/
> 发布日期：2021-08-12
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux 2 的 GitOps Toolkit API 与控制器已全部进入 Beta、可上生产：CRD 停在 `v1beta1` 和 `v2beta1`，后续破坏性变更会配套提供转换机制。
- Flux 1 进入「被取代」状态：鼓励所有存量项目迁移到 Flux 2，Flux 1 Helm Operator 代码冻结，除 CVE 修复外不再更新。
- 控制器重构的核心是统一到 `pkg/runtime` 这组 helper 函数（最近版本 `v0.13.0-rc.2`），目的是减少重复代码、减少竞态类 bug、让 e2e 测试统一。
- `pkg/runtime` 里的 conditions 与 patch 包大量借鉴了 Cluster API 项目的实现。
- Flux 2 CLI 仍需要更多用户测试，迁移期内可能还有破坏性变更。
- 社区侧：Flux Bug Scrub 已成常规活动，GitOpsCon North America 定档 2021 年 10 月 12 日，作为 KubeCon 洛杉矶站的 Day-0 活动。

## 导读

这是 Flux 项目的月度例行更新，回答的是「这个月 Flux 动了什么、我该不该跟进」。最需要关注的是两条：Flux 2 的 API 正式宣布可上生产，以及 Flux 1 被明确标注为已被取代——这意味着迁移不再是「建议」而进入倒计时。其余篇幅给了控制器重构的技术动机（为什么要抽 `pkg/runtime`）、Bug Scrub 这种社区协作形式怎么运作，以及 GitOpsCon 的议程信息。

---

随着 Flux 系列项目和它的社区不断成长，我们力求每月向你汇报：哪些东西已经落地、有哪些可用于集成的新能力、以及你可以在哪里参与进来。上个月的更新见[这里](https://fluxcd.io/blog/2021/07/july-2021-update/)。

来回顾一下 7 月发生了什么——尽管我们很多人休了急需的假期，但事情还是发生了不少！

## Flux 项目事实

我们对自己做出来的东西非常自豪，这里重申几条关于 Flux 的事实——它们算是我们围绕 Flux 的使命宣言。

1. **🤝 Flux 同时为应用和基础设施提供 GitOps。** Flux 和 Flagger 用金丝雀、特性开关和 A/B 发布来部署应用。Flux 也能管理任意 Kubernetes 资源。基础设施与工作负载的依赖管理是内置的。
2. **🤖 只需 push 到 Git，剩下的交给 Flux。** Flux 通过自动 reconcile 实现应用部署（CD），并（在 Flagger 帮助下）实现渐进式交付（PD）。Flux 甚至能帮你把变更 push 回 Git——自动更新容器镜像到 Git（镜像扫描与打补丁）。
3. **🔩 Flux 与你现有的工具协同工作**：Flux 支持你的 Git 提供方（GitHub、GitLab、Bitbucket，甚至可以用兼容 S3 的 bucket 作为 source）、所有主流容器镜像仓库，以及所有 CI 工作流提供方。
4. **☸️ Flux 适配任何 Kubernetes 和所有常见 Kubernetes 工具链：** Kustomize、Helm、RBAC，以及策略驱动的校验（OPA、Kyverno、admission controller），所以它天生就能嵌进去。
5. **🤹 Flux 支持多租户（以及「多一切」）：** Flux 通过 impersonation 使用真正的 Kubernetes RBAC，并支持多个 Git 仓库。多集群基础设施和应用配合 Cluster API 开箱即用：Flux 可以用一个 Kubernetes 集群管理同一集群或其它集群里的应用，自己拉起额外的集群，并管理集群的生命周期与集群舰队。
6. **📞 Flux 会告警和通知：** Flux 提供健康评估、向外部系统告警以及外部事件处理。只需「git push」，就能在 Slack 和[其它聊天系统](https://fluxcd.io/docs/components/notification/provider/)收到通知。
7. **💖 Flux 有一个非常友好、容易合作的社区！** 我们欢迎任何形式的贡献者。Flux 的组件都构建在 Kubernetes 核心的 `controller-runtime` 之上，所以任何人都能参与贡献，功能也很容易扩展。

这一节现在已经出现在 [https://fluxcd.io](https://fluxcd.io/) 的首页上了——欢迎告诉我们你觉得怎么样！

## Flux 家族的新消息

### 即将到来的控制器重构

如果你一直在关注 GitHub 上 [fluxcd 组织](https://github.com/fluxcd/) 下的仓库，会发现真正提供 Flux 功能的是那些 `*-controller` 项目。它们的名字相当自解释：`source`、`helm`、`kustomize`、`notifications` 等等。

自从开始 Flux 的大规模重写以来，有很多贡献者加入帮忙，但我们发现学习曲线有点陡，每个人都要花不少时间去理解控制器之间如何交互、以及类似的概念。

Hidde Beydals 最近坐下来实现了一批 helper 函数，用于统一代码库、并在所有 Flux Controller 之间建立规范。这大部分工作落在 [`pkg/runtime`](https://github.com/fluxcd/pkg/tree/main/runtime) 下。它的 README 对 helper 函数和重要注意事项解释得相当清楚。

这里要特别感谢 [Cluster API 项目](https://github.com/kubernetes-sigs/cluster-api)：比如 conditions 和 patch 这两个包就大量受该项目的成果启发！

这件事背后的想法是：

- 减少代码重复
- 减少 Flux 控制器中某一类竞态条件相关的 bug
- 让编写 e2e 测试变得更容易、更统一
- 让 Flux 控制器更容易被他人协助维护
- 让编写新控制器成为流程更清晰的事（帮助扩大基于 GitOps Toolkit 构建的控制器生态）
- 让我们在代码里待得更舒服

可以在这里看最新的 Go 参考文档：<https://pkg.go.dev/github.com/fluxcd/pkg/runtime@v0.13.0-rc.2>。

整体计划是：

- 如果你熟悉 Go，并且对 [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime/) 有些经验，这很可能正对你的路子。如果你想进一步了解，可以从这个 [Kubebuilder 教程](https://book.kubebuilder.io/cronjob-tutorial/cronjob-tutorial.html) 入手。
- 阅读 `pkg/runtime` 的[参考文档](https://pkg.go.dev/github.com/fluxcd/pkg/runtime@v0.13.0-rc.2)。
- 看看这些新 helper 函数是如何被用来标准化 Source Controller 的，见[这个 Pull Request](https://github.com/fluxcd/source-controller/pull/411)。
- 基于这些模式，按「一种模式、一个控制器」的方式逐个提交 PR 一起推进。

订阅下面这些 issue 可以跟踪整体进展：

- <https://github.com/fluxcd/flux2/issues/1601>
- <https://github.com/fluxcd/flux2/issues/1602>

如果你想在重构工作上帮上忙，请在 Slack 上联系 Scott Rigby。

### Flux 迁移消息

在上个月的更新里，我们讨论了 Flux 的 API 现在已稳定。为了说明这对整个 Flux 项目意味着什么，我们在[迁移时间表](https://fluxcd.io/docs/migration/timetable/)里加了下面这一节：

- Flux 1：已被取代
  - 鼓励所有存量项目迁移到 Flux 2，并报告任何 bug
  - Flux 1 Helm Operator 代码冻结——除 CVE 修复外不再有更新
- Flux 2 CLI：需要进一步测试，可能仍有破坏性变更
  - 在这个迁移期内，CLI 还需要更多用户测试
- [GitOps Toolkit](https://fluxcd.io/docs/components/) API 与控制器
  - 全部 Beta、可用于生产
    处于 `v1beta1` 和 `v2beta1` 的 GOTK Custom Resource Definition 及其控制器被视为稳定、可上生产。今后对 beta CRD 的破坏性变更会配套提供转换机制。
  - Flux 1 的所有特性在 Flux 2 中都已稳定并受支持
  - 把 Alpha 版本提升为 Beta 正是使其可用于生产的原因

有任何疑问请联系我们！

## 即将到来的活动

对我们来说，让你及时了解 Flux 的新特性和进展、并提供简单方式亲眼看到我们的工作、与工程师交流，是很重要的。

### Flux Bug Scrub

我们的 Flux Bug Scrub 活动现在已是常规项目，当前的日程信息可以在 [CNCF Flux Dev Calendar](https://lists.cncf.io/g/cncf-flux-dev/calendar) 上找到，通常安排在 CNCF Flux 项目例会的另一周。你可以[订阅该日历](https://fluxcd.io/community/#subscribing-to-the-flux-dev-calendar)，以接收即将到来的活动和日程变更通知。Bug Scrub 是一个在 Dev 例会之外与其它 FluxCD 贡献者见面的机会，我们会试着找出「Good First Issues」，并一起花一小时做 issue 分诊。这些会议对公众开放，任何技能水平的个人都欢迎。

Bug Scrub 的主题和焦点每周可能不同；我们正在酝酿做 FAQ scrub 或 Docs scrub 的想法——不是 review issue 和分诊 PR，而是翻查最近的 Slack 记录，找出可以加进文档的新常见问题，免得 Flux 团队每次遇到重复提问都要重新手写同样的回答。很多人来 Bug Scrub 只是想多了解 Flux，以及看看 Flux 最近在发生什么。

这个活动的一个目标是把 Flux 用户转化为 Flux 贡献者，所以我们会尽量确保所有有兴趣做贡献的参与者都能在活动结束前分到一个 issue。希望你能在近期来参加一次 Bug Scrub。

关于 Flux Bug Scrub 的细节、运作方式以及参与需要做什么：请阅读并 review [Bug Scrub 流程/协议](https://docs.google.com/document/d/12RGZTBMSa4LWxourZZ08b3mtJCM0dJnSuApIE5uLgIw/edit) 文档，或回看宣布[第一次 Bug Scrub](https://fluxcd.io/blog/2021/06/flux-bug-scrub-announce/#what-is-the-flux-bug-scrub) 的那篇博客。记得在 [CNCF Flux Dev Calendar](https://lists.cncf.io/g/cncf-flux-dev/calendar) 上查看当前日程，并关注更多消息！

### GitOpsCon 北美站

再往后一点，[GitOpsCon North America](https://events.linuxfoundation.org/gitopscon-north-america/) 将于 2021 年 10 月 12 日举办，作为 CloudNativeCon/KubeCon 洛杉矶站（当然也有线上）的 Day-0 活动。

GitOpsCon North America（#GitOpsCon）旨在促进围绕 GitOps 的协作、讨论与知识共享。这个活动既面向刚接触 GitOps 的听众，也面向已经在组织内使用 GitOps 的人。来和对 GitOps 充满热情的人建立联系，从实践者那里了解要避开的坑、要跨过的坎，以及如何在你的云原生环境中落地 GitOps。

该活动是厂商中立的，由 CNCF GitOps 工作组组织。议题包括 GitOps 入门、GitOps 的规模化与管理、生产部署的经验教训、技术专场以及思想领导力内容。

日程尚未公布，但很快就会出来。不过现在正是注册的好时机。

*除此之外，<https://fluxcd.io/community/#talk> 还有更多往期演讲录像的链接。*

> 💡 **译注**：这里的「Day-0 Event」是 KubeCon 的惯用说法，指正式会期前一天由社区或厂商自办的同址活动（colocated event），需要单独购票或单独报名，KubeCon 门票并不包含。所以文末「现在正是注册的好时机」指的是去 GitOpsCon 自己的页面注册，不是 KubeCon 注册。

## 其它消息

### Flux 用户访谈

作为一个社区，我们想更多地分享成功案例，所以 Scott Rigby 和 Daniel Holbach 很快会开始联系使用 Flux、在 Flux 之上构建方案、或为 Flux 做布道的人。如果你参与过其中任何一件事，或者知道有值得讲出来去启发、庆祝、教导他人的有趣故事，请告诉我们。我们想走得更远更广，把 Flux 社区描绘得像它本身一样多彩多元！

### 网站与文档的消息

我们升级到了新版本的 [docsy 主题](https://github.com/google/docsy)，它提供了更多 shortcode，方便我们在文档里表达。Alison 也改进了 tab 的显示效果，可以在[这里](https://fluxcd.io/docs/installation/)看到：

Alison 还花了不少功夫[写清楚](https://fluxcd.io/docs/contributing/docs/style-guide/)我们希望文档长什么样、哪些 shortcode 最有用。如果你想开始为 Flux 贡献文档，这会容易得多。

在 FAQ 部分，Hendrik Ferber 解释了[如何给 CoreDNS 和其它预装 addon 打补丁](https://fluxcd.io/docs/faq/#how-to-patch-coredns-and-other-pre-installed-addons)。

另外，为了给 Flux 用户分享的成功案例更多展示空间，我们把这个版块加到了 [https://fluxcd.io](https://fluxcd.io/) 首页——如果你还有更多案例，我们洗耳恭听！

还有许多人在其它方面帮我们改进了站点和文档——感谢所有人！

## 结束语

如果你喜欢读到的东西并想参与进来，这里有几种不错的方式：

- 参加我们[即将举行的 dev 例会](https://fluxcd.io/community/#meetings)：2021-08-04 12:00 UTC，或 2021-08-12 15:00 UTC。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道找我们聊
- 加入[规划讨论](https://github.com/fluxcd/flux2/discussions)
- 如果你完全刚接触 Flux，看看我们的[入门指南](https://fluxcd.io/docs/get-started/)并给我们反馈
- 社交媒体：在 Twitter 上关注 [Flux](https://twitter.com/fluxcd)，加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)的讨论。

期待与你合作。

---

## 总结

- **本月真正的信号是版本状态变更，而不是功能清单**：Flux 2 的 GitOps Toolkit API 与控制器进入 Beta 可生产，Flux 1 被打上「已被取代」，Helm Operator 代码冻结。判断要不要迁移，看的是这条而不是某个新特性。
- **Beta 的含义被明确限定**：`v1beta1` / `v2beta1` 的 CRD 算稳定，但今后若有破坏性变更会**配套提供转换机制**——这句话是给人做升级计划用的，说明升级路径被承诺了，但升级动作本身不会被免除。
- **控制器重构的动机值得借鉴**：抽 `pkg/runtime` 不是为了好看，而是针对「竞态类 bug + e2e 测试不统一 + 新人学习曲线陡」这三个具体痛点，且明确借鉴了 Cluster API 的 conditions / patch 实现。
- **容易误读的两处**：Flux 2 CLI 与 Flux 2 的 API/控制器状态不同，CLI 仍可能有破坏性变更；「Flux 1 代码冻结」不等于立刻不可用，只是不再有新功能和修复（CVE 除外）。
- **参与成本最低的入口是 Bug Scrub**：一小时、公开、按 issue 分诊的形式参与，且活动方保证有意愿的人能拿到 issue 分配——比自己找 good first issue 高效。
- 一句话：这个月 Flux 给的是「可以开始迁移了」的明确信号，而不是又一批新功能。
