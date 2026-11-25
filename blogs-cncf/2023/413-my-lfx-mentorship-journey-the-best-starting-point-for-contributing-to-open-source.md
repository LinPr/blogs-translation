# 我的 LFX 导师计划之旅：参与开源最好的起点

> 原文标题：My LFX mentorship journey: the best starting point for contributing to open source
> 原文链接：https://www.cncf.io/blog/2023/05/30/my-lfx-mentorship-journey-the-best-starting-point-for-contributing-to-open-source/
> 发布日期：2023-05-30
> 原文作者：Namkyu Park

---

## 核心要点

- LFX Mentorship 是 Linux 基金会提供的 **12 周**带薪导师计划，导师由项目的 maintainer 或核心贡献者担任，结束后发放 stipend。
- 申请门槛比想象中低：只需创建 mentee 档案并申请项目，**此前没用过目标项目也可以**（熟悉相关技术栈是加分项而非必需项）。
- 作者在 2023 年第一季度以 LitmusChaos（CNCF 孵化项目）mentee 身份，把后端重构为分层架构并补上单元测试，最终创建 5 个 issue、合并 7 个 PR，另有 2 个 PR 在推进中。
- 前两周是 onboarding：读文档、以终端用户身份试用、搭本地开发环境——顺手修掉的第一个 bug 就是首笔贡献。
- 遇到设计选择拿不准时，直接去 CNCF 的 150+ 个项目里找同类实现（作者参考了 argo-workflows 和 istio 对 `client-go` fake 包的用法），比闷头想更快。

## 导读

这是一篇 LFX mentee 的第一人称复盘，回答的是「想给开源做贡献，但不知道从哪下手」这个最普遍的卡点。作者是韩国一名计算机专业大学生，在 2023 年第一季度参加了 LFX Mentorship，被分配到 CNCF 孵化项目 LitmusChaos，任务是给当时在 CI 里完全没有测试覆盖的后端补单元测试。文章按「项目是什么—怎么申请—具体做了什么—遇到什么坎—收获了什么」的顺序展开，价值在于把一段模糊的「参与开源」经历拆成了可复制的动作：怎么选项目、第一周该干什么、卡住时去哪找参照、以及社区关系是怎么积累起来的。

参与一个已经有那么多人参与过的开源项目并不是一件轻松的事。大多数人会冒出一堆问题：我该给哪个项目做贡献？从哪里开始？需要具备什么程度的预备知识？正因如此，有些人干脆放弃了给开源项目做贡献。如果你也有同样的困惑，LFX Mentorship 会是一个很好的机会。

我希望这篇文章能鼓励你以 LFX Mentorship 为起点开启自己的旅程——下面我会带你走一遍我参加 2023 年第一季度 Linux Foundation Mentorship 的经历。

## 目录

1. [LFX Mentorship 是什么？](#lfx-mentorship-是什么)
2. [怎么参与？我的背景是什么？](#怎么参与我的背景是什么)
3. [导师计划期间我做了什么？](#导师计划期间我做了什么)
4. [我遇到的挑战](#我遇到的挑战)
5. [我的收获](#我的收获)
6. [结语](#结语)

## LFX Mentorship 是什么？

[LFX Mentorship 计划](https://lfx.linuxfoundation.org/tools/mentorship/)为开源贡献者提供为期 12 周的导师辅导机会，参与者会得到来自专业导师的建议，这些导师本身就是项目的 maintainer 或核心贡献者。这个计划鼓励 mentee 在打磨技能的同时，为社区和开源做贡献。导师会创建并分享一份贡献事项清单，mentee 需要按清单去贡献。

Mentee 有机会给知名项目做贡献，其中包括 CNCF 的项目，并与源码的核心贡献者一起工作。计划结束后他们甚至还会发放一笔 [stipend](https://docs.linuxfoundation.org/lfx/mentorship/mentee-stipends)。

这一季的 [LFX 项目](https://mentorship.lfx.linuxfoundation.org/project/a222f58a-08ee-4727-80c8-41c4d6f5a2a9)里，我上手的是 [LitmusChaos](https://litmuschaos.io/)——一个 CNCF 孵化中的开源项目，专注于让云原生混沌工程能被多种开发者角色所使用。后面我会讲更多细节。

> 💡 **译注**：CNCF 的成熟度分级里，Incubating（孵化中）意味着项目已被 TOC 接受、有稳定的用户采用和一定的贡献者多样性，但还没达到 Graduated 要求的治理与合规门槛。对 mentee 来说这个阶段反而友好：项目在快速演进，待办事项多，维护者对新人补文档、补测试的容忍度也高。

## 怎么参与？我的背景是什么？

申请成为 mentee 并没有你想的那么难。你只需要创建一个 mentee 档案，然后申请你选中的项目。详细的申请流程见[官方文档](https://docs.linuxfoundation.org/lfx/mentorship/mentees/apply-to-a-project)。有一点我想说明：在这个计划之前我从没用过 LitmusChaos（申请时在材料里提到「熟悉该项目源码」是加分项，但不是必需项）。

我是韩国一名计算机科学专业的大学生。学期中途我办了休学，花几个月在一家创业公司积累开发经验，也是在那时了解到 Kubernetes 和 CNCF。我在简历里写到用过 Kubernetes 和 CNCF 项目，很幸运地拿到了这个机会。

## 导师计划期间我做了什么？

我给 LitmusChaos 这个 CNCF 孵化项目做贡献。当时 LitmusChaos 的后端代码在 CI 里是没有测试的。为了给 LitmusChaos 引入单元测试，我把现有的后端结构重构成分层架构，并补上了单元测试代码。

LitmusChaos 的核心贡献者 [Sayan Mondal](https://mentorship.lfx.linuxfoundation.org/mentor/21102070-974f-49fb-9a5c-08950670f081) 和 [Amit Kumar Das](https://mentorship.lfx.linuxfoundation.org/mentor/5f1a6a37-2b07-461a-90ab-e48a99ff254e) 担任导师。我每周和他们开一次同步会。会上我们会回顾上次会议定下的目标、讨论进展、评审我提的 PR，并确定接下来想推进的新目标。我们的会议记录都写在 Docs 里，如下面照片所示。

我导师计划的前两周是 onboarding 流程：读 [LitmusChaos 文档](https://docs.litmuschaos.io/)、以终端用户身份试用 LitmusChaos、搭起本地开发环境。这些步骤让我熟悉了这个项目。在这个过程中我发现了一个简单的 bug，并完成了自己的第一次贡献。

从那以后，我一直在做分配给我的任务；如果我对项目该怎么往前走有想法，也会在同步会上主动提出来。

我不只是贡献代码，也在贡献社区。LitmusChaos 有一个 [Slack 频道](https://kubernetes.slack.com/?redir=%2Farchives%2FCNXNB0ZTN)，可以讨论用法、issue、PR 等等。作为社区成员，我会给需要帮助的人分享一些提示。

> 💡 **译注**：为什么「前两周只读文档、装环境」值得单独写出来？因为新人最常见的失败模式是跳过这一步、直接去改代码，结果卡在构建或环境问题上耗尽热情。开源项目的第一笔贡献通常不是功能，而是「按文档走一遍、发现文档不对的地方」——作者的第一笔贡献正是在这个过程中顺手发现的 bug。

## 我遇到的挑战

我还不是专家，所以我接受自己的想法可能不是正确答案。每当我需要帮助时，导师和开源社区里的贡献者都会帮我。举例来说，为了做更好的单元测试，我把 Litmus Chaos 的项目结构改成了分层架构。这个过程里我有两个方案，但不确定哪个更好，于是就在 GitHub 上公开提问。maintainer 给了我反馈，我据此设计出了更好的结构。

如果你需要为要解决的问题找参考，该去看什么？我推荐去看 CNCF 项目。CNCF 有 150 多个项目，而且都设计得很好。当我自己想不出方案时，参考了很多其他 CNCF 项目。例如在 LitmusChaos 里，我们通过一个叫 [client-go](https://github.com/kubernetes/client-go) 的库直接访问 Kubernetes 资源。单元测试时我们并不需要真的跑一个 Kubernetes，我在 client-go 里发现了一个 fake 包，但不知道它的精确用法。于是我参考了 [argo-workflows](https://github.com/argoproj/argo-workflows/blob/master/workflow/util/util_test.go) 和 [istio](https://github.com/istio/istio/blob/master/operator/pkg/util/k8s_test.go) 等其他 CNCF 项目，来写[这部分的单元测试](https://github.com/litmuschaos/litmus/pull/3971)。

## 我的收获

我是一名大学生，英语甚至不是我的母语。但我有机会通过 LFX Mentorship 为 CNCF 的项目做贡献，并与来自世界各地的优秀开发者交流。此外，[我创建了 5 个 issue、合并了 7 个 PR，还有 2 个 PR 在推进中](https://github.com/litmuschaos/litmus/issues?q=assignee%3Anamkyu1999)。我还在 LitmusChaos 技术博客上发了一篇关于[《在 Golang 中写出更有效测试的策略》](https://dev.to/litmus-chaos/strategies-for-writing-more-effective-tests-in-golang-1fma)的文章。

最重要的是，基于我迄今的贡献和社区工作，我被接纳为 LitmusChaos 的 member。作为 LitmusChaos 的一员，我会在 LFX Mentorship 结束后继续为开源和社区做贡献。

我希望有一天自己也能成为导师，去引导那些刚刚开始开源贡献之旅的人。

## 结语

老实说，申请导师计划时我并不觉得自己会被选中，因为我对 LitmusChaos 一无所知，而且申请者很多。如果你正因为和我一样的理由在犹豫要不要申请，我的建议是别再犹豫：**你已经做过的事很重要，但你能做到的事更重要！** 成为 LFX Mentorship 的 mentee 是我全球职业发展中的一个巨大转折点。如果你像我一样有兴趣加入 LFX Mentorship，[在这里提交你的提案](https://mentorship.lfx.linuxfoundation.org/#projects_accepting)！

感谢阅读 🙏

Namkyu Park

LitmusChaos 成员

[LinkedIn](https://www.linkedin.com/in/namkyupark1999/?locale=en_US) | [GitHub](https://github.com/namkyu1999)

## 总结

- **门槛被高估了**。LFX Mentorship 的申请只需要一份 mentee 档案加一次项目申请，对目标项目的既有经验是加分项而非门槛；作者的路径是「休学做开发 → 简历里写 Kubernetes/CNCF → 拿到 LitmusChaos 名额」。
- **前两周的 onboarding 决定后面顺不顺**。读文档、以用户身份试用、搭本地环境，既是熟悉项目，也是发现第一批可修问题的最短路径。
- **卡住时的正确动作是「公开提问 + 找同类实现」**。作者在 GitHub 上公开比较两个重构方案拿到 maintainer 反馈，并从 argo-workflows、istio 里学会 `client-go` fake 包的用法。
- **产出可量化**：5 个 issue、7 个 PR 合入、2 个 PR 在推进，外加一篇技术博客——这些具体记录是后来被接纳为 member 的依据。
- 计划的直接回报是 12 周的一对一辅导与结业 stipend，长期回报是进入 maintainer 视野、成为项目 member，以及「以后自己当导师」的路径。
