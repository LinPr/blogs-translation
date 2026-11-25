# 走近 SIG Release（Release Team 子项目）

> 原文标题：Spotlight on SIG Release (Release Team Subproject)
> 原文链接：https://kubernetes.io/blog/2024/01/15/sig-release-spotlight-2023/
> 发布日期：2024-01-15
> 原文作者：Nitish Kumar

---

## 核心要点

- SIG Release 之下有两个子项目：**Release Engineering**（自研发布工具链）与 **Release Team**（组织并执行每一次发布），本文只谈后者。
- 一次发布分四个阶段：组建团队与排日历 → Beginning Phase 跟踪 KEP 进度 → 特性成熟期连切若干 Alpha/Beta 与 RC → 提前数周 code freeze 进入稳定期。
- 稳定的节奏比工具更重要：不遵循固定日历就无法回答「这个特性赶不赶得上本版本」，也就会反复讨论同样的问题。
- Release Team 全员以志愿者身份参与，多数人另有本职工作，因此面临 CVE、内部工具 bug、旧版本回归等突发问题时常常人手吃紧。
- Release Shadow 项目严格对齐一个约三个月的发布周期，不写新特性，但要求极高的责任感——Release Team 是数千名贡献者与新版本之间的最后一环。

## 导读

「Kubernetes 每四个月发一版」是所有人都知道的事实，但很少有人说得清这四个月里到底谁在做什么、code freeze 之后为什么还能有改动、以及一个新人该怎么挤进这个流程。这篇访谈的对象是 SIG Release 的技术负责人 Verónica López，问的是 Release Team 子项目的组织方式：阶段如何划分、特性凭什么进版本、志愿者从哪来。读完你会明白 Release Team 本质上不是一个技术团队，而是一个**流程执行团队**——它的核心竞争力是日历和共识，不是代码。

---

Release 特别兴趣小组（SIG Release）是 Kubernetes 每四个月磨一次刀、把前沿特性和 bug 修复送出去的地方。你有没有想过，像 Kubernetes 这样的大项目是如何高效管理时间线、按时发出新版本的？或者 Release Team 的内部运作是什么样子？如果你对这些好奇，或者想了解更多并参与到 SIG Release 的工作中，请继续往下读。

SIG Release 在 Kubernetes 的开发与演进中扮演着关键角色。它的首要职责是管理 Kubernetes 新版本的发布流程。它按固定的发布周期运作，[通常是每三到四个月一次](https://www.kubernetes.dev/resources/release/)。在这个周期里，Kubernetes Release Team 与其他 SIG 及贡献者紧密协作，确保发布顺畅、协调有序。这包括规划发布日程、为代码冻结与测试阶段设定截止时间，以及产出发布工件，例如二进制、文档和 release notes。

在继续阅读之前，有一点很重要：SIG Release 下有两个子项目——*Release Engineering* 与 *Release Team*。

在这篇文章中，[Nitish Kumar](https://twitter.com/nitishfy) 采访了 SIG Release 的技术负责人 Verónica López（PlanetScale），聚焦 Release Team 子项目：发布流程是什么样子，以及如何参与其中。

1. **Kubernetes 新版本的典型发布流程是怎样的，从最初的规划到最终发布？你们是否使用某些特定的方法论和工具来保证发布顺畅？**

   新 Kubernetes 版本的发布流程是结构良好、由社区驱动的协作。我们并没有遵循什么特定的方法论或工具，只有一份列出一系列步骤的日历，用来让事情保持有序。完整的发布流程是这样的：

- **Release Team 组建（Onboarding）：** 我们从一个 Release Team 的组建开始，成员是来自 Kubernetes 社区的志愿者，负责管理新版本的各个组成部分。这通常在上一个版本即将收尾时完成。团队组建之后，新成员会完成入职，同时 Release Team Lead 与 Branch Manager 会针对常规交付物提出一份日历。举例来说，你可以看看 SIG Release 仓库里为 v1.29 创建的[团队组建 issue](https://github.com/kubernetes/sig-release/issues/2307)。贡献者想成为 Release Team 的一员，通常要走 Release Shadow 项目，但这并不是参与 SIG Release 的唯一途径。
- **开始阶段（Beginning Phase）：** 在每个发布周期的前几周，SIG Release 会认真跟踪 Kubernetes Enhancement Proposal（KEP）中列出的新特性与增强项的进度。这些特性并非全是全新的，它们往往从 alpha 阶段开始，随后推进到 beta 阶段，最终达到稳定状态。
- **特性成熟阶段（Feature Maturation Phase）：** 我们通常会切出若干个 Alpha 版本，其中包含处于实验状态的新特性，以收集社区反馈；随后是若干个 Beta 版本，此时特性更稳定，重点放在修 bug 上。用户反馈在这个阶段至关重要，有时我们甚至需要额外切一个 Beta 版本来解决这一阶段暴露的 bug 或其他问题。这些都清理干净之后，我们会在正式发布前切出*候选版本*（RC）。在整个周期中，我们都会努力更新和改进文档，包括 release notes 和用户指南——在我看来，这个流程值得单独写一篇文章。
- **稳定阶段（Stabilisation Phase）：** 新版本发布前几周，我们实施*代码冻结*（code freeze），此后不再允许新增特性：这让重点可以转向测试与稳定化。在主版本发布的同时，我们还会持续为仍在官方支持期内的旧版本按月切补丁版本，所以你甚至可以说，一个 Kubernetes 版本的生命周期在正式发布之后还会延续数月。在整个发布周期中，我们都会努力更新和改进文档，包括 release notes 和用户指南——我们认为这个流程值得单独写一篇文章。

> 💡 **译注**：KEP（Kubernetes Enhancement Proposal）是 Kubernetes 的特性提案机制，每个非平凡改动都要先写一份 KEP，说明动机、设计、升级与回滚路径，再按 alpha → beta → stable 逐级推进。Release Team 跟踪的不是代码合没合，而是每个 KEP 当前处在哪个成熟度门槛上——同一个版本里同时推进的 KEP 可能有几十个，只有把阶段摆到日历上，才能判断某个特性赶不赶得上本次 code freeze。这也是访谈里「尊重流程」反复出现的原因：KEP 的阶段性就是发布风险的度量单位。

2. **在每个版本中，你们如何平衡稳定性与引入新特性？用哪些标准来决定哪些特性可以进入某个版本？**

   这是一项永无止境的使命，不过我们认为关键在于尊重我们的流程与准则。我们的准则是社区几十位成员数小时讨论与反馈的成果，他们为项目带来了丰富的知识与经验。如果没有严格的准则，我们就会一遍又一遍地讨论同样的事情，而不是把时间用在更需要我们关注的、更有产出的议题上。所有关键例外都需要多数团队成员达成共识，这样才能保证质量。

   决定哪些内容能进入版本，这个过程早在 Release Team 接手工作流之前就开始了。每个 SIG 会连同最有经验的贡献者一起决定是否要纳入某项特性或改动，所以规划和最终批准通常属于他们。然后 Release Team 会确保这些贡献满足文档、测试、向后兼容等各项要求，才会正式放行。每月补丁版本的 cherry-pick 也走类似的流程，我们有严格的政策：不接受需要完整 KEP 的 PR，也不接受没有覆盖所有受影响分支的修复。

3. **在开发和发布 Kubernetes 的过程中，你遇到过最重大的挑战是什么？你们是如何克服的？**

   每一个发布周期都会带来各自的挑战。可能涉及处理临时的突发问题，比如新发现的 Common Vulnerabilities and Exposures（CVE）；修复内部工具的 bug；或者应对上一版本特性引入的意外回归。我们经常面对的另一重障碍是，虽然团队规模不小，但大部分人是以志愿者身份参与的。有时会觉得我们有点人手不足，不过我们总能组织起来把事情做成。

4. **作为一名新贡献者，参与 SIG Release 的理想路径是什么？在一个所有人都忙着自己任务的社区里，我怎样才能找到适合自己的任务、有效做出贡献？**

   每个人参与开源社区的方式都不一样。SIG Release 是一个自给自足的团队，意思是我们要自己写工具才能把版本发出去。我们与其他 SIG 有大量协作，比如 [SIG K8s Infra](https://github.com/kubernetes/community/blob/master/sig-k8s-infra/README.md)，但我们用到的所有工具都必须针对我们庞大的技术需求量身定制，同时还要降低成本。这意味着我们一直在寻找愿意帮忙做不同类型项目的志愿者，而不只是「切一个版本」。

   我们当前的项目需要复合技能：[Go](https://go.dev/) 编程、理解 Kubernetes 内部机制、Linux 打包、供应链安全、技术写作，以及通用的开源项目维护。随着项目成长，这套技能要求也在不断演进。

   至于理想路径，我们的建议是这样的：

   - 先熟悉代码，包括特性如何管理、发布日历，以及 Release Team 的整体结构。
   - 加入 Kubernetes 社区的沟通渠道，比如 [Slack](https://communityinviter.com/apps/kubernetes/community)（#sig-release），我们在那里格外活跃。
   - 参加 [SIG Release 周会](https://github.com/kubernetes/community/tree/master/sig-release#meetings)，这些会议对社区所有人开放。参与这些会议是了解正在进行和未来项目的绝佳方式，你可能会找到与自己技能和兴趣相关的部分。

   记住，每一位有经验的贡献者都曾处于你现在的位置，社区往往非常乐意引导和支持新人。不要害怕提问、参与讨论，从小处开始贡献。

5. **什么是 Release Shadow 项目？它与其他 SIG 的 shadow 项目有什么不同？**

   Release Shadow 项目为有兴趣的人提供机会，在一个 Kubernetes 发布周期内跟随 Release Team 的资深成员。这是一个独特的机会，可以看到 Kubernetes 一次发布在各个子团队之间需要付出多少努力。很多人以为我们做的就是每三个月切一个版本，但那只是冰山一角。

   我们的项目通常与某个具体的 Kubernetes 发布周期对齐，时间线可预期，大约三个月。虽然这个项目不涉及编写新的 Kubernetes 特性，但它仍然要求很强的责任感，因为 Release Team 是新版本与数千名贡献者之间的最后一环，所以这是一个以加速的方式大量了解现代软件开发周期的好机会。

6. **对于下一位 Kubernetes 版本的 release shadow / release lead 志愿者，你们通常看重哪些资质？**

   虽然所有角色都需要一定程度的技术能力，但有些角色要求更多 Go 方面的实操经验和对 Kubernetes API 的熟悉，另一些则要求擅长把技术内容表达得清晰简洁。需要说明的是，从第一天起，我们看重热情和投入胜过技术专长。如果你态度正确，并向我们展示你喜欢与 Kubernetes 和/或 release engineering 打交道——哪怕只是业余时间自己折腾的一个个人项目——团队一定会指导你。自驱、不怕提问，在我们团队里能让你走得很远。

7. **如果一个人多次被 Release Shadow 项目拒绝，你会给什么建议？**

   继续申请。

   每个发布周期，申请人数都在指数级增长，所以被选中越来越难，这可能会让人气馁，但请知道，被拒绝并不意味着你没有才华。实际上一一接纳所有申请者是不可能的，不过我们建议一个替代方案：

   *开始参加我们每周的 Kubernetes SIG Release 会议，介绍自己，并熟悉团队和我们正在做的项目。*

  加入 Release Team 是参与 SIG Release 的方式之一，但我们始终需要更多人手。同样，除了某些技术能力之外，我们最看重的特质是「可以信任的人」，而这需要时间。

8. **能否谈谈 Release Team 为 Kubernetes v1.28 特别期待的进行中工作或即将到来的特性？这些进展与 Kubernetes 的长期愿景如何契合？**

   我们很兴奋终于在社区基础设施上发布 Kubernetes 软件包了。这是我们几年来一直想做的事，但这个项目有很多技术影响，必须在过渡之前落实。一旦完成，我们就能提高生产力，并掌控整个工作流。

## 结语

嗯，这次对话到此结束，但学习不会。我希望这次访谈能让你对 SIG Release 做什么、以及如何开始参与有所帮助。需要再次强调，本文覆盖的是 SIG Release 下的第一个子项目——Release Team。在下一篇 SIG Release 的 Spotlight 博客中，我们将聚焦 Release Engineering 子项目：它做什么，以及如何参与。最后，你可以翻阅 [SIG Release charter](https://github.com/kubernetes/community/tree/master/sig-release)，更深入地了解 SIG Release 如何运作。

本文是[原文](https://www.kubernetes.dev/blog/2024/01/15/sig-release-spotlight-2023/)的镜像。

---

## 总结

- **Release Team 是流程执行者，不是开发团队。** 它不写 Kubernetes 特性，负责的是日历、截止时间、版本工件和 release notes；真正的特性去留由各 SIG 与资深贡献者决定，Release Team 只做合规性把关。
- **code freeze 不是停摆。** 冻结之后还有测试、稳定化、RC 和文档工作，而且旧版本的按月补丁会一直切下去，所以一个版本的生命周期远长于「发布日」。
- **准则的价值在于省掉重复讨论。** 访谈里反复出现的逻辑是：流程本身就是共识的沉淀，绕过它就等于把几十人的讨论成本重新付一遍；关键例外必须多数同意。
- **想加入，最有效的动作是出现在周会上。** Release Shadow 竞争激烈且被拒是常态，但自研工具、文档、供应链安全这些方向长期缺人，面对面建立信任比反复投递申请更快。
- 注意本文只覆盖 Release Team，Release Engineering（发布工具链本身）另有专文，两者常被混为一谈。
