# 介绍《非代码贡献者指南》

> 原文标题：Introducing the Non-Code Contributor’s Guide
> 原文链接：https://kubernetes.io/blog/2018/10/04/introducing-the-non-code-contributors-guide/
> 发布日期：2018-10-04
> 原文作者：Noah Abrahams（InfoSiftr）、Jonas Rosland（VMware）、Ihor Dvoretskyi（CNCF）

---

## 核心要点

- 起点是 2018 年 5 月哥本哈根 KubeCon 的 New Contributor Workshop：社区发现很多人想贡献，但强项不在写代码，而社区没能把这部分人力用起来。
- 产出是 [Non-Code Contributor's Guide](https://github.com/kubernetes/community/blob/master/contributors/guide/non-code-contributions.md)，作为 Kubernetes Contributors Guide 的一部分发布于 GitHub。
- 已有的非代码贡献被归为三类：非「软件开发」技能的岗位、代码岗位里的非代码工作、以及「Post-Code」岗位（不写代码但需要懂代码库或其管理）。
- 官方列出的路径至少 7 条：答疑（Discuss / StackOverflow / Slack）、组织 meetup 与活动、写文档、写运维手册、参与 release team、项目/项目集/产品管理。
- 项目强调「community first」是刻意的设计选择：Kubernetes 早期就被定义成「既是项目也是社区」，社区价值观（community values）约束着 GitHub、Slack、Discourse 上的日常行为。
- 想参与的具体入口有两个：文档里持续增补的贡献方式清单，以及 Discuss 上的 [Contributor Role Board](https://discuss.kubernetes.io/c/contributors/role-board) 开放岗位列表。

## 导读

开源社区最常被忽略的一类失衡是：想贡献的人很多，但「贡献」被默认为提交代码，于是写文档、答疑、组织活动、做发布管理这些同样稀缺的工作长期没人认领。这篇文章介绍 Kubernetes 社区在 2018 年给出的应对——把非代码贡献显式地写进官方贡献者指南，并给出可枚举的路径。它不长，也没有技术细节，但回答了一个很实际的问题：如果你不写 Go，也不想只是「提个 issue」，你可以做什么、去哪儿找位置。读完之后你会知道三类非代码角色的划分，以及从哪里开始第一步。

---

2018 年 5 月，哥本哈根，Kubernetes 社区正在 KubeCon/CloudNativeCon 上享受贡献者峰会，New Contributor Workshop 也在那里首次举办。那是贡献者之间大量协作的时刻，涵盖的话题从签署 CLA 一直到深入的技术讨论。然而，伴随着信息与想法的大量交换，对这些话题的持续审视也随之而来，目的是确保社区尽可能包容、尽可能体贴。在春天的那一周里，被放在显微镜下的一些细节包括：所覆盖的众多主题以及它们被呈现的方式，还有参与贡献的人群的整体特征与所涉及的技能组合。由随后的讨论与分析中生长出一个想法：社区并没有尽可能多地从那些想贡献、但强项在写代码之外领域的人身上获益。

**这一切促成了一个名为 [Non-Code Contributor's Guide](https://github.com/kubernetes/community/blob/master/contributors/guide/non-code-contributions.md)（非代码贡献者指南）的项目。**

现在，值得指出的是，Kubernetes 在开源世界里即便算不上独一无二，也很罕见：它很早就被同时定义为一个项目和一个社区。项目本身聚焦于代码库，但推动它前进的人群社区才是让项目成功的原因。社区依照一套明确的[社区价值观](https://git.k8s.io/community/values.md)协作，这些价值观指导着贡献者的日常行为——无论是在 GitHub、Slack、Discourse 上，还是坐在一起喝茶喝咖啡的时候。

> 💡 **译注**：为什么「社区优先」值得写进项目文档？因为在贡献者规模上千之后，协作成本主要不是技术问题而是协调问题：谁来决定、怎么反对、冲突怎么收场。把价值观显式化，等于给所有争议提供一个事先约定的裁决依据，也降低了新人的进入门槛——他们不需要先摸清潜规则。这也是这份非代码指南能成立的前提：只有在「人」被当成一等公民的项目里，写文档、答疑、组织活动才会被认可为贡献，而不是「不务正业」。

通过拥有一个以人为本、并明确珍视人群多样性的社区，Kubernetes 项目正在构建一个服务于多样化需求的人们的产品。贡献者不同的背景为问题解决带来不同的方法、不同的协作方式，而所有这些不同的视角最终造就了一个更好的项目。

Non-Code Contributor's Guide 的目标是让任何人都能以对自己有意义的方式为 Kubernetes 项目做贡献。这可以有很多形式，技术的和非技术的，取决于这个人对项目的了解程度以及他可支配的时间。大多数人不是开发者，而世界上大多数开发者也不是全职受薪做开源项目的。基于这一点，我们开始整理一份不断增长的非代码方式贡献 Kubernetes 项目的清单！

## 参与进来

你可以不写一行代码就为 Kubernetes 社区做贡献，其中一些方式包括：

- 社区教育：在 [Discuss](https://discuss.kubernetes.io/)、[StackOverflow](https://stackoverflow.com/questions/tagged/kubernetes) 和 [Slack](http://slack.k8s.io/) 上回答问题
- 对外的社区工作，例如[组织 meetup](https://www.meetup.com/pro/cncf/) 和活动
- 撰写[项目文档](https://github.com/kubernetes/community/tree/master/sig-docs)
- 撰写运维手册，帮助用户理解如何运行 Kubernetes
- 作为 [release team](https://github.com/kubernetes/sig-release/blob/master/release-team/README.md) 的一员帮助交付 Kubernetes
- 项目、项目集与[产品管理](https://github.com/kubernetes/community/blob/master/sig-pm/README.md)
- 以及更多！

开始参与 Kubernetes 项目贡献的指南[记录在 GitHub 上](https://github.com/kubernetes/community/tree/master/contributors/guide)，而由于 Non-Code Contributors Guide 是这份 Kubernetes Contributors Guide 的一部分，它可以在[这里](https://github.com/kubernetes/community/blob/master/contributors/guide/non-code-contributions.md)找到。如前所述，这份清单并不穷尽，会持续完善。

到目前为止，典型的非代码贡献可以归入以下几类：

- 基于「软件开发」以外技能组合的角色
- 主要属于代码类角色中的非代码贡献
- 「Post-Code」角色，不以代码为基础，但需要了解代码库或代码库的管理

亲爱的读者，如果你对非代码贡献方式有任何额外的想法，无论它是否契合已有的分类，团队都会非常感谢你能帮我们扩充这份清单。

如果某种非代码性质的贡献吸引了你，请阅读 Non-Code Contributions 文档，然后查看 [Contributor Role Board](https://discuss.kubernetes.io/c/contributors/role-board)，看看是否有开放位置最能发挥你的专长！如果没有列出与你技能匹配的开放岗位，就来 Slack 上的 [#sig-contribex](https://kubernetes.slack.com/messages/sig-contribex) 频道聊聊，我们会把你指向正确的方向。

我们希望很快看到你在 Kubernetes 社区做贡献！

---

## 总结

- **问题不在「没人愿意贡献」，而在「贡献」被窄化成了提交代码**。KubeCon 的 New Contributor Workshop 让社区意识到这一点，指南是把这个认识制度化的产物。
- **三类划分很有用**：非开发技能的角色（教育、活动、文档、产品管理）、代码岗位里的非代码工作（review 之外的协调、发布管理）、Post-Code 角色（需要懂代码库但要的不是写代码）。它给了「我能做什么」一个可对照的坐标系。
- **入口是可执行的，不是口号**：Contributor Role Board 列出开放岗位，`#sig-contribex` 是兜底渠道，指南本身承诺持续增补。也就是说，读到这篇文章的人当天就能找到具体的事做。
- **适用边界**：这些路径默认你愿意投入持续的时间并与陌生人协作；它不承诺报酬（文章明确说大多数开发者并非全职做开源），也不替代技术贡献——它补的是另一条通道。
- **这条线后来成了常态**：把非代码贡献写进官方贡献者指南，是 Kubernetes 社区治理成熟的一个标志；同样的思路后来在 release team、SIG Docs、贡献者体验（ContribEx）等方向的运作里都能看到。

一句话概括：如果一个项目只认代码，它就会失去大部分愿意帮它的人——这份指南是把那部分人正式接进来的入口。
