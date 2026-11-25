# 加入 SIG Scalability，以最难的方式学 Kubernetes

> 原文标题：Join SIG Scalability and Learn Kubernetes the Hard Way
> 原文链接：https://kubernetes.io/blog/2020/03/19/join-sig-scalability/
> 发布日期：2020-03-19
> 原文作者：Alex Handy

---

## 核心要点

- SIG Scalability 负责发现并处理 Kubernetes 集群在千级节点以上规模运行时暴露的问题，其标准测试集群规模超过 5,000 个节点。
- 这个 SIG 并不要求成员是分布式系统博士：文中提到许多人加入时对这类问题了解很少，对 Kubernetes 本身也了解有限。
- 因为要理解集群整体行为，SIG Scalability 的成员被迫学习 Kubernetes 的几乎每个子系统以及它们之间的交互，这是它「最难也最全」的原因。
- 真实的工作内容有两类：定位性能回归与瓶颈（例如某次控制面变慢最终归因到 Go 层的两块独立代码互相影响内存分配），以及扩展系统对用户的 SLA/SLO 承诺范围。
- 上手曲线是实打实的：文中一位 2019 年 1 月加入的 Google 工程师，大约花了 3 个月才达到可用的节奏，8 个月后仍在爬坡。

## 导读

「Learn X the Hard Way」这类教程的共同假设是：把每个细节都亲手做一遍，理解才牢。这篇访谈把同样的逻辑推到极致——要真正以最难的方式学 Kubernetes，不是照着教程敲命令，而是加入 SIG Scalability，去处理千级、万级节点下才会出现的问题。文章采访了当时的 SIG 主席和一位新成员，讲了这份工作的真实样子：它覆盖 Kubernetes 的全部子系统，门槛不低，但也没有想象中那么高；一个从 AdWords 转过来的人 3 个月就能上手。如果你在找一个「能看全整个项目」的贡献入口，这篇给了一个相当有说服力的答案。

---

为 SIG Scalability 做贡献是深入学习 Kubernetes 的深度与广度的绝佳方式，团队也非常希望你能[作为贡献者加入](https://github.com/kubernetes/community/tree/master/sig-scalability#scalability-special-interest-group)。我审视了「以最难的方式学习」这件事的价值，并采访了当时的 SIG 主席们，好让你对「参与贡献是什么感觉」有个概念。

## 「以最难的方式学习」的价值

软件开发社区里有一种信念，主张用尽可能有挑战性、尽可能严格的方式去学习一门新语言或一个新系统。这类做法通常被冠以「Learn __ the Hard Way」的名号。例子很多：Learn Code the Hard Way、Learn Python the Hard Way，以及许多源自 Zed Shaw 相关课程的项目。

虽然确实有人在提供「Learn Kubernetes the Hard Way」式的体验（最著名的是 [Kelsey Hightower 的版本](https://github.com/kelseyhightower/kubernetes-the-hard-way)），但任何「Hard Way」项目都应该努力覆盖核心主题的每一个方面。

因此，真正「以最难的方式学 Kubernetes」的办法，是加入 CNCF 并参与到项目本身之中。而只有一个 SIG 能真正提供 Kubernetes 的全栈学习体验：SIG Scalability。

SIG Scalability 背后的团队，负责发现并处理 Kubernetes 集群在节点数量达到一千以上时出现的问题。据 Google 资深软件工程师、SIG Scalability 成员 [Wojiciech Tyczynski](https://github.com/wojtek-t) 说，这个 SIG 用于测试的集群标准规模超过 5,000 个节点。

然而，这个 SIG 并不是由一群高度可扩展系统设计领域的博士组成的。比如，与 Tyczynski 共事的许多人加入时，对这类问题了解甚少，往往对 Kubernetes 也了解不多。

在 SIG Scalability 工作，就像直接跳进泳池深水区学游泳；而这个 SIG 天生就关心整个 Kubernetes 项目。SIG Scalability 关注的是 Kubernetes 作为一个整体、在大规模下如何运作。SIG Scalability 的成员有一种内在驱动力，去了解每一个系统，并理解所有系统之间如何相互作用。

## 复杂而有回报的贡献体验

这听起来可能很复杂（确实如此！），但这并不意味着它超出了一名普通开发者、测试人员或管理员的能力范围。Google 软件开发者 Matt Matejczyk 直到 2019 年初才加入团队，此后一直是团队中受重视的成员，专门揪出 bug。

「我是新来的，」Matejczyk 说。「我 2019 年 1 月加入团队。在那之前，我在纽约的 Google 做 AdWords。为什么加入？我在那里认识一些人，所以这是我换岗的决定因素之一。我当时觉得 Kubernetes 是一项独特的、前沿的技术，能在上面工作会很酷。」

Matejczyk 对「酷」的判断是对的。「确实很酷，」他说。「不过实际上，在可扩展性方向上上手并不容易。你需要理解很多东西，得对 Kubernetes 非常熟悉。它会用到 Kubernetes 的每一个部分。这 8 个月里我还在爬坡。我觉得大概花了 3 个月才达到不错的速度。」

当 Matejczyk 谈到这 8 个月里做过什么时，他回答：「一个有意思的例子是我最近在追的一个性能回归。我们注意到 Kubernetes 控制面在特定场景下整体变慢，但无法归因到任何一个具体组件。最后我们发现，一切都归结到 Go 语言层面的内存分配上。有两块完全独立的代码（作为同一个二进制的一部分运行），仅仅因为其中一块分配内存太快，就影响了另一块的性能——这非常反直觉。但把所有的点连起来、把这类回归查到底，会带来极大的满足感。」

Tyczynski 说：「不只是调试性能回归，还包括调试和寻找瓶颈。一般来说，这些可能是回归，也可能是我们可以改进的地方。另一个重要方向是扩展我们想向用户保证的范围：扩展系统的 SLA 与 SLO 覆盖，让用户可以信赖系统在性能和可扩展性上的预期。Matt 在扩展我们的测试、让它更有代表性、覆盖更多 Kubernetes 概念方面做了很多工作。」

> 💡 **译注**：为什么这个 SIG 非要把测试集群做到 5,000 节点以上？因为在 Kubernetes 里很多问题的复杂度不是线性的：etcd 的写入延迟、apiserver 的 watch 扇出、controller 的 resync 频率、调度器的排队深度，都要到某个规模阈值之后才暴露成可观测的瓶颈。小集群上跑得通的实现，在万级节点下可能因为一次 O(N) 的全量遍历就把控制面拖慢——这类问题只能在真实规模的集群上复现，也解释了为什么这里的调试常常要一路下探到 Go 的内存分配。

## 试一试 SIG Scalability

SIG Scalability 团队始终需要新成员。如果你是那种喜欢接受新的复杂挑战、也许还喜欢「以最难的方式」学东西的开发者或测试人员，可以考虑加入这个 SIG。正如团队所指出的，把 Kubernetes 专长写进简历从来不是坏主意，而这是唯一一个能让你从上到下学完整的 SIG。

查看 [SIG 的文档](https://github.com/kubernetes/community/tree/master/sig-scalability#scalability-special-interest-group)，了解即将到来的会议、SIG 章程以及更多信息。你也可以加入 [#sig-scalability Slack 频道](https://kubernetes.slack.com/archives/C09QZTRH7)，看看那里是什么样子。我们期待你的加入，抓住这个既能学 Kubernetes、又能回馈项目的好机会。

---

## 总结

- **「最难的方式」的终点不是教程，是源码和规模。** 照着教程装一遍集群只是入门，SIG Scalability 让你面对的是 5,000 节点下才会出现的问题。
- **门槛比想象中低。** 文中两位成员的经历说明，加入时不一定是可扩展性专家，也不需要先精通 Kubernetes——3 个月可以到可用状态。
- **这份工作覆盖全栈。** 因为要判断「集群整体为什么变慢」，你必须理解每个子系统及其相互作用，这正是它学习价值高的原因。
- **工作内容有两类：** 追性能回归与瓶颈，以及扩展 SLA/SLO 的保证范围（让测试更具代表性、覆盖更多概念）。
- **调试可能下探很深。** 控制面变慢最终定位到 Go 层的内存分配竞争，说明这里的排查经常要跨过组件边界。
- **入场方式很简单：** 读 SIG 文档、进 `#sig-scalability` Slack 频道，从自己感兴趣的问题开始。
