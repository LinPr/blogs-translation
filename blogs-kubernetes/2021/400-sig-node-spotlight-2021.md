# SIG Node 聚焦：Kubernetes 里最贴近机器的那层抽象

> 原文标题：Spotlight on SIG Node
> 原文链接：https://kubernetes.io/blog/2021/09/27/sig-node-spotlight-2021/
> 发布日期：2021-09-27
> 原文作者：Dewan Ahmed (Red Hat)

---

## 核心要点

- SIG Node 是**垂直（vertical）SIG**，拥有 Node 这一组组件：kubelet、node controller、CRI（Container Runtime Interface），以及 node-problem-detector 等子项目。
- 它是按 issue 与 PR 数量排名的**第三大 SIG**；靠两张分类看板（CI 与 triage），过去两个发布周期各关闭或合并了 **500+** 个 issue 与 PR。
- 单次 bug scrub 活动（48 小时、全球参与）清理了 **130+** 个 issue，但当时仍有 **333** 个 open issue 待处理。
- 该 SIG 的复杂度来自**外部依赖**：容器运行时、操作系统特性、硬件能力，这些都不在 Kubernetes 自己的掌控范围内。
- 2021 年在推进的新能力包括 cgroups v2、swap 内存、优雅节点关机、设备管理策略；同期废弃了 dockershim 与 DynamicKubeletConfiguration。
- 上手门槛高，建议从「自己踩过的 bug」入手；SIG 提供 Node reviewer 的 group mentoring，以及规模更小的 CI 子项目会议作为入口。

## 导读

这是一篇 SIG Spotlight 访谈，受访者是 Elana Hashman 与 Sergey Kanzhelev，两位长期参与 SIG Node 的维护者。文章解释了「垂直 SIG」与「水平 SIG」的分工差异（前者拥有代码、后者横切关注点），并回答了三个很实际的问题：一个 issue 量排第三的大 SIG 是怎么把工作量管住的、新人该怎么切入这块门槛最高的领域、以及为什么理解 kubelet 的内部机制对写好应用有帮助。文末还盘点了 2021 年 SIG Node 在推进与在废弃的特性，可以当作那个版本节点的路线图快照来读。

---

## 引言

在 Kubernetes 中，*Node* 是集群里一台机器的抽象表示。[SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 拥有这个极其重要的 Node 组件，并支撑 Kubelet、Container Runtime Interface（CRI）等多个子项目，以支撑 Pod 与宿主机资源之间的交互方式。本文总结了我们与 [Elana Hashman（EH）](https://twitter.com/ehashdn)和 [Sergey Kanzhelev（SK）](https://twitter.com/SergeyKanzhelev)的对话，他们带我们走过参与 SIG 的方方面面，并分享了一些关于其他人如何加入的见解。

## 对话摘要

### 能简单介绍下 SIG Node 做什么吗？

SK：SIG Node 是一个垂直 SIG，负责那些支撑 Pod 与宿主机资源之间受控交互的组件。我们管理被调度到某个节点上的 Pod 的生命周期。这个 SIG 的关注点是支持广泛的工作负载类型，包括有硬件特定需求或对性能敏感的工作负载。同时还要在节点上的 Pod 之间，以及 Pod 与宿主机之间维持隔离边界。这个 SIG 维护相当多的组件，并且有许多外部依赖（比如容器运行时或操作系统特性），这使得我们要应对的复杂度非常庞大。我们驯服这种复杂度，并致力于持续提升节点可靠性。

### 「SIG Node 是一个垂直 SIG」，能再解释一下吗？

EH：SIG 分两类：水平（horizontal）和垂直（vertical）。水平 SIG 关注 Kubernetes 里每个组件的某一个横切功能：例如 SIG Security 考虑 Kubernetes 每个组件的安全层面，SIG Instrumentation 审视 Kubernetes 每个组件的日志、指标、链路追踪和事件。这类 SIG 往往不拥有太多代码。

垂直 SIG 则拥有单个组件，并负责审批与合并该代码库的补丁。SIG Node 拥有「Node」这条垂直线，涉及 kubelet 及其生命周期。这包括 kubelet 本身的代码，以及 node controller、container runtime interface，还有 node problem detector 等相关子项目。

> 💡 **译注**：为什么这个区分重要？水平 SIG 的产出通常是**评审意见与规范**，改动分散在别人的代码里；垂直 SIG 的产出是**代码所有权**，一个功能要落地必须由它 approve。理解这一点就能解释为什么很多「看起来属于别的领域」的特性（网络、调度、可观测性）仍然需要 SIG Node 的变更支持才能进集群。

### CI 子项目是怎么开始的？这是 SIG Node 特有的吗，它对这个 SIG 有什么帮助？

SK：这个子项目源于一次发布被大量关键测试失败所阻塞之后的跟进。这些测试不是一下子全部失败的，而是长期的忽视导致测试质量缓慢退化。SIG Node 一直把质量与可靠性放在首位，成立这个子项目就是一种把这一优先级凸显出来的方式。

### 作为按 issue 与 PR 数量排名第三的 SIG，你们怎么兼顾这么多工作？

EH：保持组织性有帮助。2021 年 1 月我增加对 SIG 的贡献时，被海量的 pull request 和 issue 淹没了，不知道从哪里开始。我们已经在 CI 子项目看板上跟踪与测试相关的 issue 和 PR，但那漏掉了很多缺陷修复与功能开发。于是我开始为其余的 PR 搭建一个分类（triage）看板，这让我可以按状态和需要采取的动作给每个 PR 排序，并为其使用方式写了文档给其他贡献者。在过去两个发布周期里，我们每期都关闭或合并了两张看板所跟踪的 500 多个 issue 与 PR。Kubernetes devstats 显示我们的吞吐速度因此显著提升。

六月，我们举办了第一次 bug scrub 活动，处理积压在 SIG Node 上的 issue，确保它们被正确分类。在这场持续 48 小时的全球活动中，我们关闭了 130 多个 issue，但截至写作时仍有 333 个 open issue。

### 新老贡献者为什么应该考虑加入 SIG Node？

SK：成为 SIG Node 贡献者能给你带来有回报也有用的技能与认可。理解 kubelet 的内部机制有助于架构更好的应用、调优和优化这些应用，并在排查问题时占据优势。如果你是新手贡献者，SIG Node 能给你打下基础知识，而这些知识是理解其他 Kubernetes 组件为何如此设计的关键。已有贡献者也会受益，因为很多特性或多或少都需要 SIG Node 的改动。所以成为 SIG Node 贡献者有助于更快地在其他 SIG 里构建特性。

SIG Node 维护众多组件，其中许多依赖外部项目或操作系统特性。这让上手过程相当漫长且要求很高。但如果你愿意接受挑战，这里永远有你的位置，也有一群人支持你。

### 你们做了什么来帮助新贡献者起步？

EH：在 SIG Node 起步可能会让人望而生畏，因为要做的事情太多、我们的 SIG 会议规模很大，很难找到切入点。

我总是鼓励新贡献者去做那些自己已经有投入的事情。在 SIG Node，这可能意味着主动去修一个你亲身受到影响的 bug，或者帮忙按优先级给自己关心的 bug 做分类。

要熟悉任何开源代码库，你可以采取两种策略：深入探索某个具体 issue，顺着它按需扩展你的知识边界；或者尽可能多地快速浏览 issue 和变更请求，以获得组件工作方式的高层图景。归根结底，如果你想成为 Node 的 reviewer 或 approver，两种都需要做。

[Davanum Srinivas](https://twitter.com/dims) 和我各自带过一期小组导师项目（group mentoring），帮助新贡献者掌握成为 Node reviewer 的技能；如果有兴趣，我们可以再找一位导师开一期。我也鼓励新贡献者参加我们的 Node CI 子项目会议：那里听众更少，而且我们不录制分类会议，所以作为接触这个 SIG 的起点没那么令人紧张。

### 你们特别想招募哪些技能？SIG Usability 的贡献者大概能学到什么？

SK：SIG Node 在非常多不同的方向上推进多个工作流。这些方向全都处于系统层面。对于典型的代码贡献，你需要对构建和使用底层 API、编写高性能且可靠的组件有热情。作为贡献者，你会学到如何调试与排查、做性能剖析（profile）和监控这些组件，以及由这些组件运行的用户工作负载。而且常常是在对节点几乎没有访问权限的情况下——因为那些节点跑着生产负载。

另一种贡献方式是帮助撰写 SIG Node 特性的文档。这类贡献要求对特性有深入理解，并且能用简单的话把它们解释清楚。

最后，我们始终在寻求关于如何最好地运行你的工作负载的反馈。来告诉我们它的具体细节，以及 SIG Node 组件里的哪些特性可能帮助它跑得更好。

### 你们收到了哪些正面反馈，SIG Node 接下来有什么计划？

EH：过去一年 SIG Node 采用了一些新流程来管理特性开发和 Kubernetes 增强提案（KEP），其他 SIG 也从我们这里寻找管理大工作量的灵感。我希望这是我们能继续提供领导力并进一步迭代的领域。

我们现在在新特性与废弃之间有着很好的平衡。废弃未使用或难以维护的特性有助于我们把技术债和维护负担控制住，例子包括 dockershim 和 DynamicKubeletConfiguration 的废弃。新特性会为终端用户的集群解锁额外能力，包括支持 cgroups v2、swap 内存、优雅节点关机（graceful node shutdown）和设备管理策略等令人兴奋的特性。

### 有什么结束语或资源想分享？

SK/EH：进入任何开源社区都需要时间和精力。SIG Node 一开始可能会被参与者数量、工作量和项目范围吓到。但这完全值得。加入我们这个友好的社区吧！[SIG Node GitHub 仓库](https://github.com/kubernetes/community/tree/master/sig-node)包含许多有用资源，包括 Slack、邮件列表和其他联系方式。

## 结语

SIG Node 办了一场 [KubeCon + CloudNativeCon Europe 2021 演讲](https://www.youtube.com/watch?v=z5aY4e2RENA)，对他们的这个 SIG 做了介绍与深度剖析。参加 SIG 的会议，了解最新的研究结果、来年的计划，以及如何作为贡献者加入上游 Node 团队！

---

## 总结

- **两条贡献路径的成本不同**：改代码需要能读底层 API、能调性能、能在拿不到节点访问权的情况下排查问题；写文档只需要「深入理解 + 讲得清楚」。后者是被低估的切入点。
- **管理大 SIG 靠的是看板而不是英雄主义**：CI 看板 + triage 看板把「哪个 PR 该做什么」显式化，才换来每周期 500+ 的吞吐。这与技术选型无关，是流程设计。
- **垂直与水平 SIG 的区分解释了协作模式**：SIG Node 拥有代码所有权，所以几乎所有涉及节点行为的功能都要经过它；水平 SIG 只提供横切评审意见。
- **废弃与新增要成对看**：同一个周期里既有 cgroups v2、swap、优雅关机这样的新能力，也有 dockershim、DynamicKubeletConfiguration 的退场，技术债是主动管理的对象。
- **上手建议可以归纳成一句**：从自己真实受影响的 bug 入手，先纵深一个 issue 再横向铺开，两条路最终都要走。

一句话：SIG Node 是 Kubernetes 与机器、与内核、与容器运行时之间的那层适配器，它的复杂度主要不是来自 Kubernetes 代码本身，而是来自它必须对接的所有外部世界。
