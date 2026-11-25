# 我在 Kubernetes Release Team 当 shadow 的经历：观察与收获

> 原文标题：My journey as a Kubernetes release team shadow: insights and experiences
> 原文链接：https://www.cncf.io/blog/2024/08/27/my-journey-as-a-kubernetes-release-team-shadow-insights-and-experiences/
> 发布日期：2024-08-27
> 原文作者：Maryam Tavakkoli

---

## 核心要点

- Kubernetes Release Team 隶属于 **SIG Release**，负责每次发版的日常推进，划分为 **Enhancements、CI Signal & Bug Triage、Docs、Release Notes、Communications** 五个子团队。
- 从 **v1.30** 起 Bug Triage 与 CI Signal 两个子团队合并，原因是 Bug Triage 的工作量相对较轻。
- 作者连续参与了 **v1.29、v1.30、v1.31** 三个发版周期，角色分别是 Bug Triage Shadow、CI Signal Shadow、Docs Shadow。
- **CI Signal 是 Release Team 里最耗时的角色**：整个周期要持续盯 SIG-release dashboard 的 e2e 测试，并向 Release Team 与各 SIG 提供早期、持续的健康信号，最终为所有阻塞发版的测试给出 **Go/No-Go** 结论。
- Docs Shadow 的主要难点不是写文档，而是**推动开发者在交付特性的同时更新文档**，确保特性与其文档同步进入发版。

## 导读

Kubernetes 每四个月发一个版本，这个过程由一支跨组织的志愿者团队驱动——但「Release Team 到底有哪些岗、每个岗干什么」在社区外往往很模糊。这篇来自 Maryam Tavakkoli 的社区文章，把她在三个发版周期里做 shadow（跟着 lead 学、逐步接手的见习角色）的亲历摊开讲：Bug Triage 为什么后来被并进 CI Signal、CI Signal 为什么最累、Docs 的沟通成本高在哪。它不教任何命令，但对想进入 Kubernetes 社区贡献的人，是一份相当具体的路线图和预期管理。

---

Kubernetes 已经成为云原生生态里容器编排的事实标准，支撑着全球一些最关键的基础设施。确保这个平台稳定与持续改进的 Kubernetes 发版流程，是它长期成功与演进的核心。这一流程由来自全球各地组织的一群专注而多元的贡献者共同管理。我有过一个难得的机会，在 Kubernetes Release Team 担任 shadow，参与 Kubernetes v1.29、v1.30 和 v1.31 的发版。这篇文章里，我会分享这几个发版周期中的经历，详细讲讲我承担过的职责、遇到的挑战，以及作为更广泛的 Kubernetes 社区一员学到的宝贵经验。

## Release Team 与 SIG Release

Kubernetes Release Team 作为 Special Interest Group（SIG）Release 的一部分运作。

**但 SIG 到底是什么？**

Kubernetes 社区里的 Special Interest Group（SIG）是一群就项目某个特定方面协作的贡献者，范围从网络、存储一直到发版。每个 SIG 负责其关注领域的持续开发与维护，确保 Kubernetes 不断演进、越变越好。

根据 [SIG Release 的 GitHub 仓库](https://github.com/kubernetes/sig-release/tree/master/release-team)：

> Kubernetes Release Team 内嵌于 SIG Release 之中，负责成功交付每一次发版所需的日常工作。而范围更大的 SIG 则专注于发版流程本身的持续改进。

## Release Team 的结构

Kubernetes Release Team 划分为五个子团队：

- **Enhancements**
- **CI Signal & Bug Triage**（这两个子团队从 v1.30 起合并）
- **Docs**
- **Release Notes**
- **Communications**

每个子团队都有明确的专注领域，这对整个发版流程至关重要。每个子团队都有详细列出 lead 与 shadow 职责的手册。你可以在[这里](https://www.notion.so/LINK)找到这些手册。

下图是这五个子团队与上级 SIG 的关系：

{{< figure src="/images/posts/cncf/910-my-journey-as-a-kubernetes-release-team-shadow-insights-and-experiences/01-release-team.svg"
    caption="Release Team 由 SIG Release 孵化出五个子团队，每个子团队都配 lead + shadow；从 v1.30 起 CI Signal 与 Bug Triage 合并为一队。" >}}

**那 shadow 又是谁？**

## shadow 在发版流程中的角色

shadow 计划的目的在于带教新贡献者：给他们动手实践的机会，同时保证发版流程的连续性。shadow 与各自的 lead 紧密协作，随着信心与专业度的提升逐步接过更多职责。这个计划对培养 Kubernetes 社区未来的领导者至关重要，它保证了发版流程的可持续与包容。

> 💡 **译注**：shadow 是这个流程里容易被误解的角色——它不是「助理」，而是**接班人**。每个 lead 在当届发版结束后通常会退下来，由 shadow 顶上；因此 shadow 从第一周就要按「三个月后这摊事归我」的节奏学，这也是为什么手册里会把 lead 与 shadow 的职责并列写清，而不是只写 lead 的。

## 我作为 Kubernetes Release Team shadow 的经历

我最初是通过社区里一位热心的朋友知道 Kubernetes release team 的，他分享了自己在这个计划里的正面体验。这正是身处这样一个互相支持的社区最好的地方之一——人们总是乐意把你介绍给新的机会，帮你迈出第一步。

在他的鼓励下，我申请加入 v1.29 的 release team，并被接纳为 Bug Triage Shadow。

## v1.29 的 Bug Triage Shadow

根据 [SIG Release 的 GitHub 仓库](https://github.com/kubernetes/sig-release/tree/master/release-team)：

> Bug Triage 团队负责确保针对当前发版周期的 Issue 与 Pull Request（PR）得到及时处理。

担任 v1.29 的 Bug Triage Shadow 是我在 release team 的第一次经历，它让我看清了社区角色的分量。看到这个世界第二大开源项目的发版由众多专注的人自愿协作推动，对我来说是开了眼界。

考虑到这个子团队的工作量相对较轻，从 v1.30 发版起，决定把 Bug Triage 团队合并进 CI Signal 团队。

## v1.30 的 CI Signal Shadow

担任 v1.30 的 CI Signal Shadow 是我最具挑战性的一段经历。CI Signal 是 release team 里最耗时的角色之一，那个周期我获得了很有价值的经验。

根据[手册](https://github.com/kubernetes/sig-release/blob/master/release-team/role-handbooks/ci-signal/README.md)，CI Signal 团队的职责包括：

> 在整个发版周期内持续监控 SIG-release dashboard 上的各类 e2e 测试。
>
> 向 Release Team 与各个 SIG 提供关于发版与测试健康度的早期、持续信号。
>
> 确保所有阻塞发版的测试都能为发版给出清晰的 Go/No-Go 信号。

在 Bug Triage 子团队并入 CI Signal 之后，Bug Triage 的职责也一并归入这个角色。

## v1.31 的 Docs Shadow

我担任 v1.31 Docs Shadow 的经历总体比较平顺。主要的挑战是确保与开发者及时沟通，并推动他们在交付特性的同时更新文档。这种协调至关重要，只有这样，特性本身和它对应的文档才能一起准备好发版。

根据[手册](https://github.com/kubernetes/sig-release/blob/master/release-team/role-handbooks/docs/README.md)，Docs Shadow 的职责包括：

> 识别需要新文档的 Kubernetes 新特性与增强（[Kubernetes Enhancement Proposals，即 KEP](https://www.kubernetes.dev/resources/keps/)），并用为该次发版创建的 Enhancements Tracking 表格跟踪它们。
>
> 创建一个 dev 分支，供贡献者提交面向本次发版的文档更新。

# 关键收获与经验

作为 Kubernetes Release Team 的一员是一段很有回报的经历，它带来了技术上的成长，也带来了个人的成长。我在 Kubernetes 的多个领域获得了实践经验，也更加体会到社区参与和协作在推动开源项目前进中的作用。

对于任何有兴趣为 CNCF 社区做贡献的人，我非常推荐去 release team 当一次 shadow。这是一种既有挑战、又极其令人满足的回馈社区、同时提升职业发展的方式。

> ***如果你已经准备好参与，现在正是加入即将到来的 v1.32 发版团队的机会。在***[***这里***](https://docs.google.com/forms/d/e/1FAIpQLSdb60FW9aYIepSdXIWexQIKNJ8m3JSqHZ6kkH3Q_I7XP9OVYA/viewform)***填写申请表。***

你可以[在这里](https://drive.google.com/file/d/1JtZQ14CUZtkYOshx8oCcz4KtSycD_icc/view?usp=sharing)下载带可点击链接的 release team 结构 PDF 版。

我的所有链接都在[这里](https://linktr.ee/maryamtavakkoli)。

*我很想听听你对这篇文章的想法和反馈。**让我们一起继续学习、分享、演进！** 下次见！*

---

## 总结

- **Release Team 是 SIG Release 的「执行层」**：SIG 管流程本身的改进，Release Team 管当次发版能不能按时按质交付，两者职责边界在 SIG Release 的文档里有明确定义。
- **子团队的数量会随工作量调整**：Bug Triage 因为负载轻，从 v1.30 起被并进 CI Signal，这说明组织结构是跟着实际负荷走的，不是固定编制。
- **CI Signal 是投入产出比最需要谨慎评估的岗**：它要求在整个周期内持续盯 e2e 测试并给出 Go/No-Go，是三个角色里最耗时的，报名前要确认自己能稳定投入。
- **Docs 的难点是跨团队推动**：文档不会自己跟上特性，Docs Shadow 实际做的是协调与催办，这比写文档更考验沟通。
- **shadow 本质是接班机制**：理解这一点，就知道该按「接手这摊事」的标准去学，而不是等着被分配任务。
- 一句话：想进 Kubernetes 社区贡献，release team 的 shadow 是一条有明确手册、有导师、有明确退出时间（约三个月一个周期）的低风险入口。
