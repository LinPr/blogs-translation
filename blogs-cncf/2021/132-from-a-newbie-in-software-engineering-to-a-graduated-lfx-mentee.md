# 从软件工程小白到 LFX 导师计划毕业学员

> 原文标题：From a newbie in software engineering to a graduated LFX-mentee
> 原文链接：https://www.cncf.io/blog/2021/07/07/from-a-newbie-in-software-engineering-to-a-graduated-lfx-mentee/
> 发布日期：2021-07-07
> 原文作者：Debabrata Panigrahi

---

## 核心要点

- 作者是印度 NIT Rourkela 生物医学工程专业的本科生，此前没有软件工程背景，靠 LFX Mentorship 完成了第一次开源贡献并顺利毕业。
- 12 周项目期的产出是给 Chaos Mesh 增加 AWS Chaos 能力：把 `awsssmchaosrunner` 集成进来，用 Go 写的 controller 拉起 runner Pod 去调 AWS 接口。
- 集成方案拆成两半：Kotlin 写的 CLI + Docker 镜像负责真正执行，「AWSChaos」CRD 与 controller 负责编排，两边语言不同、职责清晰。
- 中途踩过一个真实的坑：给 stress-chaos 加多容器支持的那次 PR 虽然实现了功能，却破坏了其他特性、赶不上发布，而且 2.0.0 已经做过同样的重构。
- 从那以后团队改成先提 RFC、和贡献者讨论，再动代码——这是新手最容易忽略的一步。
- 项目之外的收获包括在 Chaos Mesh 社区会议做演示，以及被 Kubernetes Community Days Bangalore 接受为演讲者。

## 导读

这篇是一份第一人称的实习复盘：一个没写过 Kubernetes、没写过 Go 的本科生，如何在 12 周里从「连术语都看不懂」走到能独立提交 controller 的 PR。它真正回答的问题不是「LFX 值不值得申请」，而是「零基础的人进入一个成熟开源项目，会卡在哪几处、怎么过」。读完你能看到一条具体的时间线——申请与加试、两周补 Kubernetes/Go、跑 hello-world chaos、做 good first issue、再到 RFC 驱动的功能开发——以及一次失败 PR 换来的流程教训。

---

## 关于我

[我](https://mentorship.lfx.linuxfoundation.org/mentee/6a0bf7de-9e18-4acb-9a66-f5fecdbeb42e)是印度 [National Institute of Technology Rourkela](https://nitrkl.ac.in/) 生物技术与医学工程系生物医学工程专业的本科三年级学生。我写代码纯粹是因为着迷，一路全靠自学，过程中磕磕绊绊。但当我开始做开源贡献时，一切都变得非常新手友好，我遇到很多人帮我更好地理解技术栈。

## 申请之路

2021 年春天，我了解到 LFX mentorship 这个项目。翻完所有项目后我其实有点被吓到——大部分术语我都不熟，也很困惑，觉得自己不是「新手向」的那类人。后来我读了项目的[文档](https://docs.linuxfoundation.org/lfx/mentorship)和导师计划 [FAQ](https://docs.linuxfoundation.org/lfx/mentorship/mentorship-faqs)，按里面写的步骤走，申请了几个感兴趣、并且用到的技术栈我熟悉的项目，比如 Docker、AWS、Python 等。

然后我申请了 [Chaos Mesh](https://github.com/chaos-mesh/chaos-mesh) 开放的两个项目，并按「即时任务」的要求提交了简历和求职信。几天后，我收到导师的邮件，让我再交一个附加任务。

我完成了这个任务，把文件传到 GitHub，把链接分享给导师。

## 入选与最初的几周

我非常清楚地记得收到导师通知我入选的那天。我欣喜若狂，因为这是我第一次参与开源项目。我很高兴被接受为学员，甚至还收到了 CNCF 关于入选的邮件。

我和导师一起定了沟通方式：Slack。他还问了我对 Kubernetes 和 Go 的了解程度——这两样我都不太会。他推荐了一些资料，给了我两周时间去消化。同时他也设计了几个小实验，让我熟悉这些技术。

随着对 Kubernetes 越来越熟，我开始探索 Chaos Mesh，并完成了[交互式教程](https://chaos-mesh.org/interactive-tutorial)，这让我对 Chaos Mesh 的用法有了更清晰的认识。接着我实现了 hello-world chaos，由此更了解 controller 和 CRD——它们被认为是 Chaos Mesh 最重要的部分。我也认识了样板代码、[kube-builder client](https://github.com/kubernetes-sigs/kubebuilder)，以及如何用它们做脚手架，然后写自己的 controller。

在最初这段摸索、熟悉项目的时间之后，我开始解决一些 good first issue，以便熟悉向 Chaos Mesh 上游提交贡献的流程。

其中一次贡献里，我尝试给 stress-chaos 加上多容器支持，这在之前是做不到的。虽然功能实现成功了，但它破坏了另外几个特性，没法进即将发布的版本。更麻烦的是，2.0.0 版本已经做完了这块重构，所以这次贡献对我和导师来说都成了一次学习经历。之后我们变得谨慎了：下次要实现任何新特性，我们会先提 [RFC](https://github.com/chaos-mesh/rfcs)，和其他贡献者讨论之后再动手。

## 我对 AWS Chaos 的贡献

最初我接到的任务是实现一种 AWS Chaos。但随着深入了解，我发现了 [awsssmchaosrunner](https://github.com/amzn/awsssmchaosrunner)，考虑到它的功能，我们想把它集成进 Chaos Mesh。

我们计划分两部分做。一部分是「runner 那套东西」——即 [runner 项目](https://github.com/STRRL/awsssmchaosrunner-cli)，负责与 awsssmchaosrunner 集成，这部分用 Kotlin 写，并构建成 Docker 镜像。

另一部分是 AWS Chaos 的定义及其 [controller](https://github.com/chaos-mesh/chaos-mesh/pull/1919)，用 Go 写。AWS Chaos 的 controller 会创建一个跑着「Kotlin CLI 镜像」的 Pod，并通过它向 AWS 发指令。

{{< figure src="/images/posts/cncf/132-from-a-newbie-in-software-engineering-to-a-graduated-lfx-mentee/01-aws-chaos.svg"
    caption="AWS Chaos 的两段式实现：Go controller 只负责 watch CRD 并拉起 runner Pod，真正的 AWS API 调用由 Kotlin 写的 awsssmchaosrunner 完成，语言与职责都解耦。" >}}

> 💡 **译注**：为什么要拆成两种语言、两个进程？因为 `awsssmchaosrunner` 是 AWS 官方用 Kotlin 写的库，它通过 SSM 的 `send-command` 在目标实例上执行故障注入，逻辑已经成熟；Chaos Mesh 的 controller 则是 Go + controller-runtime 的生态。硬把 Kotlin 逻辑重写成 Go 既费力又容易和上游脱节，所以让它以「一个被 controller 创建出来的 Pod」的形态存在，Chaos Mesh 只负责编排，这也是很多混沌工程工具接入外部执行器时的通用做法。

## 其他机会

在导师计划接近尾声时，我受邀参加了一次 Chaos Mesh [社区会议](https://www.youtube.com/watch?v=ElG0pHRoXwI&t=2s)，在会上展示了我的项目。

之后我向 Kubernetes Community Days Bangalore 投了 CFP（会议在 2021 年 6 月 25–26 日线上举行），被选为演讲者，现在我已经准备好去做分享了。

## 毕业与下一步

耶！12 周之后，我成功从这个项目毕业了。这要感谢我的导师 [Zhou Zhiqiang](https://mentorship.lfx.linuxfoundation.org/mentor/e78b3177-160c-4566-9f3d-8fc9b2ec3cea) 和他的指导——没有他，这一切都不可能。

我在 Chaos Mesh 社区度过了一段非常棒的时光，社区成员一路都在支持和帮助我。我期待继续为这个项目做贡献，在社区里更活跃一些。

## 加入 Chaos Mesh 社区

想加入并进一步了解 Chaos Mesh，可以在 [CNCF slack workspace](https://slack.cncf.io/) 里找 `#project-chaos-mesh` 频道，或者看他们的 [GitHub](https://github.com/chaos-mesh/chaos-mesh)。

---

## 总结

- **零基础不是门槛，方向清晰才是关键**：作者在前两周被明确要求补 Kubernetes 与 Go，配了资料和实验，而不是一上来就啃代码——如果要做导师计划，先问清楚「头两周该学什么」比急着提 PR 更有价值。
- **第一次 PR 失败是流程教育**：多容器 stress-chaos 那次贡献功能对了但破坏其他特性、且被 2.0.0 重构覆盖，教训是「先提 RFC 再写代码」。成熟项目里，设计讨论的成本远低于返工。
- **接入外部执行器的正确姿势**：AWS Chaos 用 Go controller + Kotlin runner Pod 的组合，避免重写上游逻辑，也避免了语言绑定。评估类似集成时，优先问「能不能把对方当黑盒执行器」。
- **适用范围**：这类经验建立在项目已经有 CRD/controller 框架、有活跃社区和清晰 issue 标签之上；如果项目本身还不稳定，先补基础比做特性更划算。
- **容易踩的坑**：把「完成课程/教程」当成「准备好贡献」；以及在版本切换期（如 2.0.0 重构窗口）提交大改动，很容易白做。
