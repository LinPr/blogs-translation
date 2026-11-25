# 一个版本接一个版本：开源项目 Kubernetes 是如何发布软件的

> 原文标题：Version after version; how the open source project Kubernetes releases its software
> 原文链接：https://www.cncf.io/blog/2023/06/14/version-after-version-how-the-open-source-project-kubernetes-releases-its-software/
> 发布日期：2023-06-14
> 原文作者：Leonard Pahlke

---

## 核心要点

- 一个典型的 Kubernetes 发布周期约三个月，包含 7 个硬性节点：组建发布团队、开始增强跟踪、Enhancement Freeze、Feature Blog Freeze、Code Freeze、Major Themes Deadline、Final Release Cut。
- 发布过程的核心不是写代码，而是管 KEP：任何对 Kubernetes 的改动都必须先有 KEP（Kubernetes Enhancement Proposal），光开 PR 是不够的。
- 过去 12 个月 Kubernetes 项目有近 3000 名独立贡献者、约 6 万次 commit；社区规模决定了必须靠流程而不是靠人盯人。
- 发布团队分两个：release engineering team 相对稳定，负责发布工具；release team 每个周期重选，用 Lead + Shadow 的师徒结构带新人。
- 一个发布周期里 release lead 要维护一份含 100 多个复选框的跟踪 issue；作者本人在 1.26 周期曾一周发出 600 多条 Slack 消息。
- 功能没能进版本，通常不是被谁否决，而是维护者用业余时间做开源、优先级排不上——想让它进去就自己上。

## 导读

这篇文章不聊 Kubernetes 的技术细节，而是拆开它的「发布机器」：一个由志愿者组成的分布式社区，如何在三个月里把上千个改动收敛成一个可发布的版本。作者 Leonard Pahlke 是 CNCF Ambassador、TAG Environmental Sustainability 主席，也当过 1.26 版本的 release lead，所以文中那些数字——3000 名贡献者、6 万次 commit、100 多个复选框、一周 600 条 Slack 消息——都是一手经验。读完之后你会理解 KEP 为什么被称作「功能设计契约」、enhancement freeze 与 code freeze 分别在冻什么，以及为什么某些你期待的功能总是「没赶上这个版本」。

---

本文要探讨的是开源项目 Kubernetes 如何管理它的软件发布。我们会梳理这套已经成型并持续演进的社区结构，看看支撑 Kubernetes 发布管理的协作机制是怎么运作的——讨论的焦点不在 Kubernetes 本身。

## 开源很有魅力 ✨

开源无疑很有魅力。想想 Kubernetes 这样的大项目：全世界成千上万的人聚在一起构建正在改变整个行业的软件。贡献者们在职业与个人生活之外，把业余时间和热情投入到这个项目上。正是通过 Kubernetes 这样的项目，云原生领域才得以出现，并彻底改变了应用的开发与部署方式。

开源是创新的强大驱动力。拥抱开源，企业就能接入一个集体知识与专业能力的池子，从协作中产生的进步与新视角中获益。忽视开源，则可能错过那些本可以让公司领先竞争对手的创新与人才。因此，积极参与开源项目不仅是跟上最新进展的方式，也是参与塑造技术未来的途径。

开源通过让不同的声音和想法在民主过程中汇聚，挑战了传统的层级与结构。软件开发中的民主化与包容性原则，可能会促使企业在其内部源码项目里采用类似的做法。在组织内部建立协作、透明和主人翁意识的文化，能让组织更有创造力、更具创新性。

开源的吸引力不仅在于它推动创新的能力，也在于它为个人与职业成长提供的机会。参与开源项目让人能向顶尖专业人士学习，并接入一个热衷于突破技术边界的全球社区。

## 开源软件项目中的挑战

参与开源软件项目很有趣，但也要知道它们有自己的问题。开源软件开发那种「混乱」的特质是最引人入胜的一面，同时也是某些障碍的来源。

- **协调与协作**：开源项目通常涉及一个地理上分散、远程协作的贡献者社区。协调各方努力、设定目标、管理来自许多不同人的贡献都可能很困难。沟通与协作需要主动的措施，确保大家在同一页上、朝共同目标前进。
- **缺少集中控制**：开源项目通常没有中心权威或控制方主导开发过程。决策是通过讨论与共识构建集体做出的。这种共识驱动的做法可能很耗时，也需要妥协。
- **社区管理**：开源项目高度依赖社区的参与和投入。管理多元的社区、鼓励参与、营造积极包容的环境，需要有效的社区管理策略。强大的社区生态对项目的长期可持续性很重要。

开源领域当然还有别的挑战，比如许可与知识产权，但上面这份清单已经足够作为后续讨论的基础。解决这些挑战，是 Kubernetes 项目内成功管理发布的前提。

## Kubernetes 社区结构：SIG-Town 类比

受 Paris Pittman 在 Google 的 Kubernetes Podcast [最近一期节目](https://kubernetespodcast.com/episode/200-k8s-community-checkup/)中那个精彩类比的启发，Kubernetes 社区可以被比作一座城市。这个类比引起了很多共鸣，并促成了 SIG-Town 图的诞生，用来描绘社区内部的组织结构。

Kubernetes 社区庞大而多元。[CNCF Devstats](https://all.devstats.cncf.io/d/53/projects-health-table?orgId=1) 的数据体现了它的规模：过去 12 个月里，项目有近 3000 名独立贡献者、约 6 万次 commit。管理这样庞大活跃的社区、推动决策、培养包容性、保证有效协作，是一项相当艰巨的挑战。了解 Kubernetes 社区里不同的 SIG、角色和流程很重要。SIG-Town 这个类比恰好展现了 Kubernetes 社区有多大、多复杂，以及需要多少耐心。

## 协作

要让开源项目良好协作，重要的是制定大家都认可的规则与准则。这些规则帮助所有人以良性的方式一起工作。

### 跨领域协作的几个概念

在 Kubernetes 这样的开源项目里，改进协作是关键。以下这些概念帮助社区里的人协同工作：

1. **一切皆文件**：每一份贡献都通过版本控制系统 Git 管理。这意味着变更、讨论和决策过程都围绕项目仓库中的文件展开。认可并尊重项目贡献者所做的贡献至关重要。但值得注意的是，有些讨论很难都塞进一个 Markdown 文件或类似格式里。这种情况下，改用公开的 Google Docs 文件或 GitHub issue 之类的平台会更合适，也更利于有效协作。
2. **所有权与 Maintainer 角色**：如果没有 maintainer 承担所有权，社区就无法在决策上达成一致，也无法保证项目成熟。所有权定义在 `OWNERS` 文件中，其中列出 approver 与 reviewer。Approver 与 reviewer 对特定领域承担所有权，贡献自己的专业知识来指导和评审贡献。除了代码 approver 和 reviewer 之外还有其他角色，比如 SIG Chair、Release Team 角色等。担任这些角色意味着在特定时间段内对社区做出承诺。
3. **精英治理（Meritocracy）**：认可与影响力基于所展现的技能、知识和贡献获得。这种做法强调的是个人贡献，而不是层级职位或隶属关系。
4. **透明与开放**：包括公开的沟通、决策过程和社区驱动的倡议。鼓励他人参与、给他们表达观点与顾虑的平台至关重要。要避免私下的直接消息（DM），确保所有沟通都公开进行。

开源项目中的协作是一个很大的话题，还有更多可探索的内容。不过理解这些关键概念，就为理解 Kubernetes 的发布流程以及社区内的协作方式打下了坚实基础。

### Kubernetes 增强提案（KEP）——「功能设计契约」

在 Kubernetes 项目中，贡献的管理通过创建 Kubernetes 增强提案（KEP）来实现。KEP 是一份设计文档，描述希望实现的某个功能。它起到契约式协议的作用，让提出的变更可以被评估、讨论和审视。对 Kubernetes 的任何改动，KEP 流程都是强制的。仅仅开一个 PR 说「支持一种新协议」或类似改动是不够的。为了确保文档规范，下面这份[模板](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md)展示了 KEP 中必须包含的结构与信息。

```
Summary
Motivation
– Goals
– Non-Goals
Proposal
– User Stories (Optional)
– Notes/Constraints/Caveats (Optional)
– Risks and Mitigations
Design Details
– Test Plan
    – Prerequisite testing updates
    – Unit tests
    – Integration tests
    – e2e tests
– Graduation Criteria
– Upgrade / Downgrade Strategy
– Version Skew Strategy
Production Readiness Review Questionnaire
– Feature Enablement and Rollback
– Rollout, Upgrade and Rollback Planning
– Monitoring Requirements
– Dependencies
– Scalability
– Troubleshooting
Implementation History
Drawbacks
Alternatives
Infrastructure Needed (Optional)
```

> 💡 **译注**：为什么 Kubernetes 坚持「先有 KEP，才有 PR」？因为一个分布式社区里没有「谁说了算」，只有「谁把话说清楚了」。PR 的评审界面只能看到「这段代码改了什么」，看不见「为什么这样改」「哪些场景明确不支持」「升级后旧字段怎么处理」「beta 转 stable 的判据是什么」。KEP 把这些容易被跳过的设计问题写成必须先回答的条目，评审才有对象，跨 SIG 的争议也有地方收口。代价是流程重，所以模板里大量字段标注为 Optional——它要保证的是「关键问题不被跳过」，而不是「所有问题都要写」。

KEP 遵循 Google Design Document 的理念与原则。和 Google Design Document 一样，KEP 是一个结构化的框架，用来提出并记录 Kubernetes 项目中的功能增强。它提供了一套系统化的方式来勾勒拟议功能的设计、理由与实现细节。

每个 Kubernetes 特别兴趣小组（SIG）负责管理并监督自己相关的 KEP。这些 KEP 在该 SIG 的职权范围内可能处于不同阶段：可能正在讨论中、正在被考虑纳入某个版本（opt-in），也可能已经合并且被归类为 alpha、beta 或 stable，代表不同的成熟度与就绪程度。KEP 的规模差异可能很大，但一般来说，倾向于小而能实现原子化变更的 KEP。

## SIG-Release

如前所述，管理和监控所有 KEP 及相关讨论是极其艰巨的任务。SIG-Release 承担了这项职责，其[章程](https://github.com/kubernetes/community/blob/master/sig-release/charter.md)对此有说明。SIG-Release 的主要目标是确保交付高质量的 Kubernetes 版本、持续改进发布与开发流程，并与那些使用 Kubernetes 版本来构建自身产物的下游社区建立协作。

### 发布团队结构

在 [sig-release](https://github.com/kubernetes/sig-release) 内部有两个团队：[release engineering 团队](https://github.com/kubernetes/sig-release/tree/master/release-engineering)负责开发发布工具，贡献者相对稳定；以及[发布团队（release team）](https://github.com/kubernetes/sig-release/tree/master/release-team)，每个周期都会换人。发布团队的主要职责是推动发布流程。

团队由 Leads 和 Shadows 组成，在发布过程中各自负责不同的领域。Shadow 项目是通往 sig-release、Kubernetes 社区乃至更广泛开源世界的一条入门通道。你可以通过协助收集增强提案、监控测试流水线等任务来参与一个发布周期。关于发布团队的角色和团队构成，可以在[这里](https://github.com/kubernetes/sig-release/tree/master/release-team)了解更多。

对开源项目的贡献不限于写代码。你可以通过文档、社区运营、日常运维、治理、基础设施工作以及其他各种领域做出有价值的贡献。发布团队就是一个最好的例子。

### 发布周期概览

一个典型的 Kubernetes 发布周期大约三个月，其间包含几个关键截止时间。v1.28 发布周期的日程可以看[这里](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.28#timeline)。在过去的多个版本中，里程碑和截止时间没有显著变化，节奏相当稳定。

- **组建发布团队（Assemble Release Team）**：发布团队开始工作，每个周期个人都有机会通过参与问卷来申请并[加入](https://github.com/kubernetes/sig-release/blob/master/release-team/release-team-selection.md)团队。
- **开始增强跟踪（Start Enhancement Tracking）**：各 SIG 在发布周期中 opt-in 自己的 KEP。发布团队确保已 opt-in 的 KEP [满足全部要求](https://github.com/kubernetes/sig-release/blob/master/releases/release_phases.md#enhancements-freeze)才能进入该发布周期。
- **Enhancement Freeze**：KEP 必须在 enhancement freeze 之前合入。所有没赶上的 KEP 都需要提交例外申请。enhancement freeze 之后，发布团队就知道这一版会包含哪些变更。
- **Feature Blog Freeze**：KEP 作者可以选择表达是否有兴趣为自己的变更写一篇博客。
- **Code Freeze**：与已批准 KEP 相关的所有代码变更都必须成功合入。Code freeze 之后 PR 不再合入，需要提交例外申请，由 release lead 逐一评估。
- **Major Themes Deadline**：这是团队收集本发布周期重大变更的截止时间。这些主要主题会向媒体重点介绍。
- **Final Release Cut**：发布最终产物、发布博客上线、通过各沟通渠道公布版本号、文档更新、仓库限制解除。

{{< figure src="/images/posts/cncf/429-version-after-version-how-the-open-source-project-kubernetes-releases-its-software/01-release-cycle.svg"
    caption="一个 Kubernetes 发布周期的七个节点：前三个在收敛变更范围（谁参与、哪些 KEP 进来、KEP 冻结），后四个在收敛代码与对外沟通（博客冻结、代码冻结、主题定稿、最终出包）。" >}}

每个 Kubernetes 发布周期都需要投入巨大的精力。它涉及众多人员、多个截止时间和大量必须完成的任务。release lead 负责为整个发布周期维护一份完整的[跟踪 issue](https://github.com/kubernetes/sig-release/issues/2223)，目前其中包含 100 多个复选框，代表各种「正式」任务。此外还需要大量额外工作，尤其是在沟通、以及让发布团队的表现从一个周期到下一个周期不断提升方面。

在我担任 1.26 版本发布团队 lead 期间，我清楚地记得收到 Slack 机器人发来的通知：我在一周内发了 600 多条消息。这足以说明工作量之大。团队一直在努力改善整体体验、尽可能自动化任务，但这类改进需要时间，也需要跨多个周期反复迭代。

### 把 KEP 纳入发布流程：它是怎么运转的？

确保 KEP 被纳入某个 Kubernetes 版本，有两个关键方面值得关注。第一，是 KEP 作者必须完成的任务；第二，是发布团队负责的截止时间与任务。

首先要强调，KEP 作者必须与自己相关的 SIG（特别兴趣小组）就 KEP 展开讨论。SIG lead 在把 KEP opt-in 到版本中这件事上起关键作用。KEP 作者必须认真完成所有必要任务，让 KEP 具备被纳入的条件。这包括获得 SIG 的批准与合入、提交更新代码的 PR、确保代码被评审并通过，以及更新文档。此外，KEP 作者还可以选择写一篇博客做进一步说明。发布团队会确保 KEP 作者完成这些步骤，并密切跟踪整个过程，防止负责该 KEP 的 SIG lead 遗漏任何环节。

### 为什么某些功能没有进入版本？

要记住，大多数 maintainer 都是在业余时间贡献这个项目。这是志愿工作，他们可以自由决定在自己选择的事情上投入多少时间。

如果你发现某个功能缺失，你就有机会自己去贡献。联系你在公司的工程经理，说明这个功能对公司 IT 系统的重要性。投资 Kubernetes 项目不仅有利于你的公司，也让你有机会与才华横溢的工程师协作，并在这个过程中可能收获宝贵的知识。更重要的是，你的贡献能惠及更广大的云原生社区——他们可能会发现你的改动极其有用。

就这些！如果你想联系我，最好的方式是在 [Kubernetes](https://slack.k8s.io/) 或 [CNCF](https://cloud-native.slack.com/) 的 Slack 工作区里找我。

---

## 总结

- **发布流程的本质是范围收敛**：前三个节点（组建团队、开始增强跟踪、Enhancement Freeze）决定「这一版包含哪些 KEP」，后四个节点（Feature Blog Freeze、Code Freeze、Major Themes Deadline、Final Release Cut）决定「代码怎么定稿、怎么对外说」。错过前段的 KEP，只能走例外流程。
- **KEP 是准入门槛而不是文档作业**：它把「为什么不这么做」「升级/降级策略」「版本偏移策略」「可扩展性」这些容易被跳过的设计问题强制写下来，评审才有的可评。这正是「先开 PR 就行不通」的原因。
- **两个团队、两种节奏**：release engineering 追求工具的长期稳定，release team 每周期换血并靠 Lead/Shadow 传帮带。想低门槛参与社区，Shadow 是最现实的入口。
- **流程成本是显性的**：100 多个复选框的跟踪 issue、一周 600 条 Slack 消息，说明这套机制的代价；但也正是这些代价换来了 3000 人协作下的可预测发布。
- **功能缺失的第一解释是「没人做」，不是「被否决」**：维护者是志愿者，优先级由个人决定。与其等，不如自己写 KEP、找 SIG lead 讨论、把它 opt-in 进周期。
