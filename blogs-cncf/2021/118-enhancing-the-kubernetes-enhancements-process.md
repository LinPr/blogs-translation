# 改进 Kubernetes 的 Enhancements 流程

> 原文标题：Enhancing the Kubernetes Enhancements Process
> 原文链接：https://www.cncf.io/blog/2021/04/12/enhancing-the-kubernetes-enhancements-process/
> 发布日期：2021-04-12
> 原文作者：Lauri Apple、Anna Jung

---

## 核心要点

- 1.21 发布周期里 SIG 共提交 **51 个 KEP**；改用 opt-in 流程后有 **66 个 KEP** 主动报名，创下项目单周期最高纪录。
- 新的 **receipts 流程**用 Git 里的 receipt 文件取代电子表格和 issue 评论：SIG 主动 opt in，之后所有跟踪都通过 git commit 完成，可审计。
- receipts 工具由 Nabarun Pal 等人开发，计划在 **1.22** 周期正式启用；1.21 只先落地了 opt-in 这一半。
- **Production Readiness Review（PRR）** 在 1.21 成为 KEP 的强制要求，目标是保证特性在生产环境可安全运维。
- Enhancements 子项目正在给现有流程画图、补术语表、为「不影响发布」的增强设计轻量评审通道，相关工作延续到 1.22。
- 上手门槛不高：可以做某个 SIG 的 **Enhancements liaison**（非正式 pilot 角色），有 onboarding 支持。

## 导读

Kubernetes 的每个特性都要先写成 KEP（Kubernetes Enhancement Proposal），而「KEP 有没有被正确跟踪」长期依赖人肉维护电子表格和翻 issue 评论。这篇文章由 SIG Architecture 下 Enhancements 子项目的两位维护者撰写，说明 1.21 周期做了什么：把报名机制改成 SIG 主动 opt in、把 PRR 变成强制项、并用 Git 原生的 receipt 文件替代不可审计的沟通记录。读完后你能理解 KEP 从提案到进入发布版本的完整链路，以及为什么「流程工具化」对贡献者体验的影响比想象中大。

---

作为 Kubernetes 的「特性开发」环节，[Enhancements](https://github.com/kubernetes/enhancements) 流程可以说是驱动项目持续演进与成长最重要的引擎之一。[SIG Architecture](https://github.com/kubernetes/community/tree/master/sig-architecture) 专门维护了一个子项目，用来确保重大开发工作被记录、可被发现、易于跟踪。过去几个发布周期里，这个子项目一直在努力让流程更简单、更自动化。这也是[我们持续努力](https://www.cncf.io/blog/2020/11/02/a-fireside-chat-to-demystify-keps/)的一部分：让每位贡献者的体验尽可能好。请继续读下去，了解你可以怎样帮助我们！

在 1.21 发布周期中，[Kubernetes 各特别兴趣小组（SIG）](https://github.com/kubernetes/community/blob/master/governance.md#sigs)共提交了 51 个 KEP 申请纳入发布——相比前几个周期有所增长。KEP 是 Enhancements 流程的主要产物。它们是设计文档，灵感来自 [Python 增强提案](https://www.python.org/dev/peps/pep-0001/)和 [Rust RFC](https://github.com/kubernetes/community/pull/967)，让各 SIG 能够「提出、沟通并协调」非平凡的变更，比如新特性、弃用或对项目有广泛影响的策略。

感谢所有帮助 1.21 交付这些 KEP 的人：Enhancements Lead Anna Jung 以及 Enhancements 团队 shadow Arun Krishnakumar、Kendall Roden、James Laverack 和 Joseph Sandoval；Release Team Lead Nabarun Pal 以及 lead shadow Kirsten Garrison、Savitha Raghunathan 和 Vlad Gorodetsky。Anna 与 Nabarun 与 Garrison、Jeremy Rickard、John Belamaric、Bob Killen、SIG Release 联合主席 Stephen Augustus、SIG Release 项目经理 Lauri Apple 一起，是 Enhancements 子项目的 owner 与 reviewer。

**Receipts 流程**

直到最近，Enhancements 团队推动 KEP 走完发布周期，靠的是一套需要反复手动更新电子表格、并不断向 SIG 追问的流程。这种方法要求团队去向 SIG 澄清计划与预期，还要翻 GitHub issue 找能说明最近有开发活动的评论。它确实能跑通，但充满摩擦与苦工。

于是有了 [receipts 流程](https://github.com/kubernetes/enhancements/issues/2140)：一套基于 Git 的产物与工具，支持 Kubernetes 各版本的增强项自动收集、校验与跟踪。通过这套方法，SIG 现在要用一种指定的文件格式——receipt——来**主动 opt in** 某个发布周期，文件里包含所报名 KEP 的元数据。SIG 完成 opt in 后，所有跟踪都通过 Git commit 进行，而不是 issue 评论、PR 引用这些不可审计的机制。Nabarun 是 receipts 工具的关键开发者之一，该工具预计在 1.22 周期首次投入使用。

receipts 流程不仅比手工流程更简单，还降低了因沟通不畅导致某个 KEP 没被跟踪的风险。我们相信它会促使 SIG 主动更新 KEP、为发布周期做规划，从而带来可持续规划的收益；它也让 KEP 实施历史更容易更新，整体透明度更好。

在 1.21 周期中，我们通过引入 opt-in 流程这一部分，开始向 receipts 流程过渡。这要求 SIG lead 和 KEP 贡献者主动把计划告知 Enhancements 团队：在跟踪表格里登记他们为 1.21 周期计划的所有 KEP，同时获得发起 SIG 与参与 SIG 双方 lead 的批准。尽管有这项变更，我们仍然达成了项目历史上单周期提交 KEP 数量的最高纪录——SIG 主动 opt in 的 **66 个 KEP**。没能进入本次发布的 15 个 KEP 遇到的是与 Enhancements 流程无关的问题。这个周期跟踪到的增强数量，说明围绕流程变更的沟通做得不错。

**强制要求 Production Readiness Review**

[Production Readiness Review](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)（PRR）于 2020 年引入，是一个面向 KEP 的审批流程，目的是确保进入 Kubernetes 的特性可以在生产环境中安全运维。在 1.21 周期中，PRR 成了 KEP 的强制要求。

**精简整个 Enhancements 流程**

在 1.21 周期里，Enhancements 子项目收到反馈说 KEP 流程变得过于复杂。除了把现有流程画成图，子项目成员还讨论了如何解决几个知名的痛点——比如建议引入术语表来澄清含糊的术语，以及为不影响发布的增强项建立更轻量的评审流程。这些工作仍处于早期阶段，将在 1.22 继续。

下图是这套流程改造前后的关键差别：

{{< figure src="/images/posts/cncf/118-enhancing-the-kubernetes-enhancements-process/01-receipts-flow.svg"
    caption="跟踪载体从「电子表格 + issue 评论」换成 Git 里的 receipt 文件，报名、校验与跟踪都变成可审计的提交。" >}}

> 💡 **译注**：为什么「用 Git 文件替代电子表格」值得单独写一篇博客？因为 KEP 跟踪的核心风险不是效率，而是**状态不可信**：电子表格里的「已报名」和 issue 里的「正在开发」都可能过期，且没有人能证明某个时间点上真实状态是什么。改成 Git commit 之后，每一次状态变化都有 commit hash、作者和时间戳，`git log` 就是审计日志——这正是「不可审计机制」这个词的分量。

**参与进来！**

过去一年里，Enhancements 子项目的成员翻了一倍，投入度也在提高。这个小组维护着一个 [GitHub project board](https://github.com/orgs/kubernetes/projects/5)，上面有可供贡献者认领的事项，并且[每两周开一次会](https://github.com/kubernetes/community/tree/master/sig-architecture#meetings)讨论流程改进。我们还有一个 [Slack](https://slack.k8s.io/) 频道（#enhancements），在那里异步规划和讨论各项活动。我们始终在寻找新的视角与反馈，所以即使流程改进不是你的专长，你也可能带来有价值的洞见。

如果你是 Kubernetes 的新贡献者，或者只是想找一种帮助项目的新方式，可以考虑担任 Enhancements liaison。这是一个非正式的「pilot」角色，面向愿意在一个发布周期内担任某个 SIG 对接人的贡献者——负责与 Enhancements 团队和 Release Communications 团队协调沟通。我们会为这个角色提供 onboarding，让你可以立刻上手。希望不久后能收到一些人的消息！

**作者简介**

Anna Jung 是 VMware 的开源工程师，参与 Kubernetes 以及与机器学习相关的其它开源项目。Anna 在 Kubernetes 生态里已有约两年，是 Release Team、Enhancement 子项目和 SIG Docs 的成员。她相信回馈社区的重要性，并热衷于通过降低新人贡献门槛来提升开源的多样性。不敲键盘的时候，Anna 常在电影节上支持独立电影人。

Lauri Apple 是 VMware 的资深技术项目经理，负责推动与业务对齐的上游 Kubernetes 贡献规划与执行，以及下游 Kubernetes 核心版本发布。Lauri 同时担任 Kubernetes SIG Release 的项目经理，也是 Enhancements 子项目的共同 owner。她住在德国柏林，工作之外喜欢骑车、做纯素料理和听播客。

## 总结

- **流程改造的效果可以量化**：1.21 周期 66 个 KEP opt in，高于此前任何周期；这说明先落地「谁要进这个版本」这一半流程，就已经能拿到大部分收益。
- **receipts 解决的是可信度问题**：把报名与跟踪搬进 Git，用 commit 作为审计线索，替代了电子表格 + issue 评论这种「说过但查不到」的机制。
- **PRR 从可选项变成硬门槛**：1.21 起所有 KEP 都必须过 Production Readiness Review，评审重点从「功能对不对」扩展到「生产上能不能运维」。
- **容易踩的坑**：opt in 需要发起 SIG 与参与 SIG 双方 lead 批准，漏掉一方就等于没报名；另外 receipts 工具 1.21 尚未上线，当期的记录仍是过渡形态。
- 一句话：Kubernetes 的「流程」本身也是一个需要 KEP 化改造的产品。
