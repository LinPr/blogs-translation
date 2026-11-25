# 走近贡献者——APAC（印度地区）第一辑

> 原文标题：Meet Our Contributors - APAC (India region)
> 原文链接：https://kubernetes.io/blog/2022/01/10/meet-our-contributors-india-ep-01/
> 发布日期：2022-01-10
> 原文作者：Anubhav Vardhan, Atharva Shinde, Avinesh Tripathi, Debabrata Panigrahi, Kunal Verma, Pranshu Srivastava, Pritish Samal, Purneswar Prasad, Vedant Kakde（编辑：Priyanka Saggu）

---

## 核心要点

- 这是「走近贡献者」系列 **APAC 版的第一辑**，本期介绍印度地区的 **5 位**上游贡献者。
- 5 人分别在 1.23 发布团队 CI Signal shadow、1.22 发布团队 Communications shadow、SIG Testing、SIG Docs、SIG Architecture、SIG API Machinery、SIG Network、SIG ContribEx 等位置活跃。
- 被反复提到的入门经验是**可持续地贡献**：早期热情过载比贡献不足更容易导致 burnout。
- 会议时区不匹配可以被**异步沟通**部分抵消——Rajas 的经历说明论坛上的异步互动能补上实时会议的缺口。
- 本期访谈者与编辑共 10 人，全部来自社区志愿者。

## 导读

Kubernetes 的贡献者结构里，有一个位置常年缺人：愿意把新人带进门的人。这一辑访谈把镜头对准印度地区的五位贡献者，他们既是上游代码与文档的提交者，也是新人工作坊、KEP 读书会、Katacoda 场景这些「上手设施」的建设者。五个人的路径各不相同——有人从 GSoC 进来，有人从大学项目进来，有人因为社区友好而留下——但他们对新人的建议高度一致：不要一上来就超载，找到感兴趣的具体问题，长期做下去。读完这篇，你能看到社区是怎么把「一个人愿意学」变成「一个能持续贡献的人」。

---

大家好 👋

欢迎来到「走近贡献者」（Meet Our Contributors）博客系列 APAC 版的第一辑。

在这篇文章里，我们将向你介绍来自印度地区的五位了不起的伙伴。他们以各种方式积极为上游 Kubernetes 项目做贡献，同时也是众多社区倡议的领导者或维护者。

💫 *那我们开始吧，不再多说了……*

## [Arsh Sharma](https://github.com/RinkiyaKeDad)

Arsh 目前就职于 Okteto，担任开发者体验（Developer Experience）工程师。作为新贡献者，他意识到一对一的指导机会对他上手上游项目非常有益。

他目前是 Kubernetes 1.23 发布团队的 CI Signal shadow。他也在为 SIG Testing 和 SIG Docs 项目做贡献，同时参与在 SIG Architecture 旗下推进的 [cert-manager](https://github.com/cert-manager/infrastructure) 工具开发工作。

面对新人，Arsh 会帮他们把早期的贡献节奏规划得更可持续。

> *我鼓励大家以一种可持续的方式做贡献。我的意思是，人在早期很容易特别热情，接下超过自己实际能处理的事情。这往往会在后期导致倦怠。迭代式地推进事情要可持续得多。*

> 💡 **译注**：这里的 shadow 是 Kubernetes 发布团队的一种轮岗机制——每个正式角色都配一名「影子」，跟着做一整个发布周期的实际工作，下一周期就有合格的人接替。它之所以重要，是因为发布工程的知识高度依赖「在具体发布中踩过坑」，文档很难传递；shadow 把传承做成了流程，而不是靠某个人记得住。

## [Kunal Kushwaha](https://github.com/kunal-kushwaha)

Kunal Kushwaha 是 Kubernetes 营销委员会（marketing council）的核心成员。他也是 CNCF ambassador，以及 [CNCF Students Program](https://community.cncf.io/cloud-native-students/) 的创始人之一。他还在 1.22 发布周期中担任 Communications 角色的 shadow。

在第一年结束时，Kunal 开始为 [fabric8io kubernetes-client](https://github.com/fabric8io/kubernetes-client) 项目做贡献。随后他被选中，作为 Google Summer of Code 的一部分继续在同一个项目上工作。Kunal 先后通过 Google Summer of Code 和 Google Code-in，在同一个项目上指导他人。

作为一名开源爱好者，他相信社区中的多元参与是有益的，因为它带来新的视角与意见，也带来对同伴的尊重。他参与过多个开源项目，而他在社区中的参与极大地促进了他作为开发者的成长。

> *我相信，如果你发现自己处在一个对项目了解不多的位置上，那是件好事，因为现在你可以在贡献的同时学习，社区就在那里帮你。它在我获取技能、结识世界各地的人并帮助他们的过程中帮了我很多。你可以边做边学，不必先是专家。也请一定去看看那些非代码贡献，因为「是新手」本身就是一种技能，你能给组织带来新的视角。*

## [Madhav Jivarajani](https://github.com/MadhavJivrajani)

Madhav Jivarajani 在 VMware 上游 Kubernetes 稳定性团队工作。他于 2021 年 1 月开始为 Kubernetes 项目做贡献，此后在 SIG Architecture、SIG API Machinery 和 SIG ContribEx（贡献者体验）旗下的多个工作方向上做出了重要贡献。

在诸多重要贡献中，包括他最近推动的[设计提案归档](https://github.com/kubernetes/community/issues/6055)、重构 k8s-infra 仓库下[「groups」代码库](https://github.com/kubernetes/k8s.io/pull/2713)使其可 mock、可测试，以及改进 [GitHub k8s 机器人](https://github.com/kubernetes/test-infra/issues/23129)的功能。

除了技术工作之外，Madhav 还负责多个旨在帮助新贡献者的项目。他每两周组织一次「KEP 读书会」，帮助新人理解新增特性、弃用旧特性以及做出其他关键变更的流程。他还参与开发了 [Katacoda 场景](https://github.com/kubernetes-sigs/contributor-katacoda)，帮助新贡献者熟悉为 k/k 做贡献的流程。除了目前每周与社区成员会面之外，他还组织过多次[新贡献者工作坊（NCW）](https://www.youtube.com/watch?v=FgsXbHBRYIc)。

> *我最初对 Kubernetes 了解不多。我加入是因为社区特别友好。但让我留下来的不只是这些人，还有项目本身。我在社区里不感到被淹没的办法，是尽量多地去获取我感兴趣、以及正在被讨论的话题的背景知识与信息。结果就是我不断更深入地钻研 Kubernetes 及其设计。我是个系统迷，所以 Kubernetes 对我来说简直是金矿。*

## [Rajas Kakodkar](https://github.com/rajaskakodkar)

Rajas Kakodkar 目前在 VMware 担任技术专员（Member of Technical Staff）。自 2019 年以来，他参与了上游 Kubernetes 项目的许多方面。

他现在是 Testing 特别兴趣小组（SIG Testing）的关键贡献者，也活跃在 SIG Network 社区。最近，Rajas 在 [NetworkPolicy++](https://docs.google.com/document/d/1AtWQy2fNa4qXRag9cCp5_HsefD7bxKe3ea2RPn8jnSs/) 和 [`kpng`](https://github.com/kubernetes-sigs/kpng) 子项目上做出了重要贡献。

他最早遇到的挑战之一，是他所在的时区与上游项目例会时间不同。不过，社区论坛上的异步互动逐步解决了这个问题。

> *我喜欢为 Kubernetes 做贡献，不仅因为我能接触到最前沿的技术，更重要的是我能和一群很棒的人共事，帮助解决真实世界的问题。*

## [Rajula Vineet Reddy](https://github.com/rajula96reddy)

Rajula Vineet Reddy 是 CERN 的一名初级工程师，也是 SIG ContribEx 旗下营销委员会团队的成员。他还在 1.22 和 1.23 两个 Kubernetes 发布周期中担任 SIG Release 的发布 shadow。

他在一位教授的帮助下，作为大学项目的一部分开始接触 Kubernetes 项目。随着时间推移，他花了大量时间阅读项目文档、Slack 讨论、GitHub issue 和博客，这帮助他更好地理解 Kubernetes 项目，也激起了他向上游做贡献的兴趣。他的关键贡献之一是协助 SIG ContribEx 上游营销子项目的自动化工作。

在 Rajula 看来，参加项目会议、为各种项目角色做 shadow，是了解社区的重要途径。

> *我觉得这个社区非常有帮助，而它始终遵循一句话：*
> 「你贡献多少，就拿回多少」。
> *你参与得越多，就理解得越多、学得越多，也能贡献新东西。*
>
> *「走上前来、开始动手」的第一步很难。但之后一切都会顺畅起来。就那样跳一次吧。*

---

如果你有谁值得下一步采访的推荐或建议，请在 #sig-contribex 告诉我们。有其他伙伴帮我们接触到社区里更多优秀的人，我们非常兴奋。非常期待你的建议。

下一期见。在此之前，祝大家贡献愉快！👋

本文是[原文](https://www.kubernetes.dev/blog/2022/01/10/meet-our-contributors-india-ep-01/)的镜像。

---

## 总结

- **这一辑的价值不在「谁很厉害」，而在「路径可复制」。** 五个人的入口各不相同——GSoC、大学项目、社区友好度、CI Signal shadow——但都不是靠「先成为专家」才进来的。
- **可持续性被提到了两次以上，不是客套。** Arsh 说的「早期热情过载 → 后期倦怠」是新贡献者最常见的失败模式；Kunal 说的「新手本身就是一种技能」则是解药：承认自己不懂，然后从能带进新视角的地方切入。
- **shadow 机制是这个社区的人才管道。** 发布团队、SIG Release、Communications 都靠 shadow 轮岗传递经验，这也是新人拿到「真实任务 + 有人兜底」的最短路径。
- **非代码贡献被明确点名。** 文档、Katacoda 场景、KEP 读书会、营销与自动化，都是上游承认的贡献形式；对不写 Go 的人，这条路是通的。
- **时区不是死结。** Rajas 的例子说明，实时会议缺席可以用异步讨论补上，但前提是你主动去论坛和 issue 里留下痕迹。
