# 聚焦 SIG Architecture：Enhancements 子项目

> 原文标题：Spotlight on SIG Architecture: Enhancements
> 原文链接：https://kubernetes.io/blog/2025/01/21/sig-architecture-enhancements/
> 发布日期：2025-01-21
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- 这是 SIG Architecture Spotlight 系列的第四篇访谈，对话对象是 Enhancements 子项目负责人、Google 工程师 Kirsten Garrison。
- Enhancements 子项目主要负责 **KEP（Kubernetes Enhancement Proposal）**——Kubernetes 所有新特性和重大变更都必须提交并获批的设计文档。
- 一个特性通常要经历 alpha、beta、GA 三个阶段，因此「批准一个特性」对 SIG 而言是一项重大承诺；KEP 在获批前需经作者、SIG reviewer、API review team 与 Production Readiness Review team 多轮迭代。
- 作者认为 KEP 的核心不是「记录设计」，而是提供一种对变更各个侧面进行讨论并达成一致的结构化方式，其内核是沟通与周全考虑。
- 子项目当前在推进两件事：**Process KEP 模板**（面向流程类变更）与 **KEP 版本化**（便于追踪和沟通模板自身的演进）。
- 子项目支持 Release Team 把增强特性收集从电子表格迁到 GitHub Project Board，并推动 SIG lead 以「opt-in」方式认领 KEP 做发行跟踪，减少了双方的无谓劳动。

## 导读

Kubernetes 里任何一个要进发行版的新特性，背后都有一份 KEP。这份文档决定了特性长什么样、稳定性与性能如何证明、评审者凭什么签字。本文是对负责 KEP 流程本身的 Enhancements 子项目的访谈，讲的不是某个具体特性，而是「变更如何被讨论和批准」这套机制是怎么长成今天这个样子的：模板如何变细、Production Readiness Review 为何加入、电子表格为什么必须换成 Project Board。对想给 Kubernetes 提交特性的读者，这是理解流程门槛的第一手材料。

---

*这是 SIG Architecture Spotlight 系列的第四篇访谈，该系列将陆续覆盖不同子项目，本次聚焦的是 [SIG Architecture: Enhancements](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md#enhancements)。*

在这次 SIG Architecture 聚焦中，我们与 Enhancements 子项目负责人 [Kirsten Garrison](https://github.com/kikisdeliveryservice) 进行了对话。

## Enhancements 子项目

**Frederico（FSM）：你好 Kirsten，很高兴有机会聊聊 Enhancements 子项目。我们先从一些关于你本人和你的角色的简短信息开始吧。**

**Kirsten Garrison（KG）**：我是 SIG-Architecture 下 Enhancements 子项目的负责人之一，目前在 Google 工作。我最初是在 [Carolyn Van Slyck](https://github.com/carolynvs) 的帮助下，通过为 service-catalog 项目做贡献而参与进来的。随着时间推移，[我加入了 Release 团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.17/release_team.md)，最终成为 Enhancements Lead 和 Release Lead shadow。在 Release 团队期间，基于我所在团队的经验，我推动了一些让 SIG 和 Enhancements 团队都能更好受的流程改进（即 opt-in 流程）。后来我开始参加子项目会议，并为子项目的工作做贡献。

**FSM：你提到了 Enhancements 子项目：你会如何描述它的主要目标和介入范围？**

**KG**：[Enhancements 子项目](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md#enhancements)主要关注 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/sig-architecture/0000-kep-process/README.md)（简称 *KEP*）——这是 Kubernetes 项目中所有特性和重大变更都必须具备的「设计」文档。

> 💡 **译注**：为什么 KEP 会被放在 *Architecture* 而不是各个 SIG 自己管？因为 KEP 要解决的不只是「这个特性怎么做」，还有「它和其他特性冲突吗、API 形状是否符合项目整体约定、稳定性与性能怎么证明」。这些判断跨 SIG，单靠提交者所在 SIG 无法裁决。把流程的所有权交给一个跨领域的子项目，才能真正把「评审标准」当成公共资产来维护，而不是每个 SIG 各自一套。

## KEP 及其影响

**FSM：KEP 流程的改进过去是、现在也是 SIG Architecture 深度参与的一件事。能否向不了解它的人解释一下这个流程？**

**KG**：每个发行版中，各 SIG 会告知 Release 团队他们打算推进哪些特性进入该发行版。如上所述，这些变更的前提是一份 KEP——一份标准化的设计文档，所有作者都必须填写，并在发行周期的最初几周内获批。大多数特性会[经历三个阶段](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)：alpha、beta，最后是 GA，因此批准一个特性意味着 SIG 做出了一项重要承诺。

KEP 是一个特性的完整事实来源。[KEP 模板](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md)会根据特性所处阶段有不同的要求，但总体上要求对设计与影响做详细讨论，并提供稳定性与性能方面的产出物。KEP 在获批前需要作者、SIG 评审者、API 评审团队以及 Production Readiness Review 团队[1](#fn:1)之间大量反复迭代。每一组评审者都要确认提案符合他们的标准，以保证 Kubernetes 发行版稳定且性能良好。只有在所有批准都到位之后，作者才可以动手把特性合入 Kubernetes 代码库。

**FSM：我明白了，这里增加了相当多的额外结构。回头看，这种做法最重要的改进是什么？**

**KG**：总体上，我认为影响最大的改进都与「把注意力重新聚焦到 KEP 的核心意图上」有关。KEP 存在不只是为了把设计记录下来，而是提供一种结构化的方式，就变更的各个侧面进行讨论并达成一致。KEP 流程的核心是沟通与周全考虑。

为此，一些重要变更围绕「更细致、更易用的 KEP 模板」展开。团队在很长时间里投入了大量工作，才把 [k/enhancements](https://github.com/kubernetes/enhancements) 仓库变成今天的样子——一个按 SIG 组织的目录结构，具备现代 KEP 模板的轮廓（包含 Proposal/Motivation/Design Details 等小节）。今天我们可能把这个基本结构视为理所当然，但它确实代表了许多人历年来为把这一流程的基础搭建起来所付出的努力。

随着 Kubernetes 逐渐成熟，我们需要考虑的不只是「让单个特性合入」这个最终目标。我们还需要考虑：稳定性、性能、设定并满足用户预期。而随着我们对这些问题的思考，模板也变得更细致。Production Readiness Review 的加入是一项重大变化，增强的测试要求（在 KEP 生命周期的不同阶段有不同要求）同样如此。

## 当前关注领域

**FSM：说到成熟，我们[最近发布了 Kubernetes v1.31](https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/)，而 v1.32 的工作[已经启动](https://github.com/fsmunoz/sig-release/tree/release-1.32/releases/release-1.32)。Enhancements 子项目当前正在处理的事情里，有没有可能改变做事方式的？**

**KG**：我们目前在做两件事：

1. *创建 Process KEP 模板。* 有时人们希望借用 KEP 流程来处理那些更偏向流程、而非特性的重大变更。我们希望支持这一点，因为把变更记录下来很重要，而为人们提供更好的工具只会鼓励更多讨论与透明度。
2. *KEP 版本化。* 我们的模板改动力求尽可能不造成干扰，但我们相信，有了版本化的 KEP 模板以及配套的版本化策略，会更容易追踪这些改动并更好地向社区传达。

两个特性都需要一些时间才能做对、才能完整推出（就和 KEP 特性一样），但我们相信它们都会带来有益于整个社区的改进。

**FSM：你提到了改进：我记得近几个发行版中引入了用于增强特性跟踪的项目板（project board），效果很好，Release 团队成员一致称赞。这曾是子项目特别关注的一块吗？**

**KG**：子项目为 Release 团队的 Enhancement 团队从电子表格迁移到项目板提供了支持。增强特性的收集与跟踪一直是后勤层面的挑战。在 Release 团队期间，我协助推动了向 opt-in 增强特性体系的过渡——SIG leader 对 KEP 进行「opt-in」以进入发行跟踪。这有助于在围绕某个 KEP 开始任何重要工作之前，加强作者与 SIG 之间的沟通，也减少了 Enhancements 团队的重复劳动。这项变更使用了已有的工具，以避免一次性给社区引入太多变化。后来，Release 团队带着「利用 GitHub Project Board 进一步改进收集流程」的想法来找子项目。这次的目标是摆脱复杂的电子表格，改用 [k/enhancement](https://github.com/kubernetes/enhancements) issue 上仓库原生的 label 以及项目板。

**FSM：这无疑对简化工作流有帮助……**

**KG**：消除摩擦来源、促进清晰沟通对 Enhancements 子项目非常重要。同时，对于那些影响整个社区的决策，做细致考量也很重要。我们希望确保变更在带来收益的同时保持平衡，不引发退化与推行过程中的痛苦。我们从构思阶段到实际迁移到项目板，都支持了 Release 团队。这是一次巨大的成功，看到团队做出高影响力的变更、帮助了 KEP 流程中的所有参与者，令人兴奋！

## 参与其中

**FSM：对读者中可能好奇、有兴趣帮忙的人，你会如何描述参与子项目所需的技能？**

**KG**：熟悉 KEP——无论是通过实践经验，还是花时间浏览过 kubernetes/enhancements 仓库——都是有帮助的。有兴趣的人我们都欢迎参与，剩下的可以一起学。

**FSM：太好了！非常感谢你的时间和洞见——你有什么最后的话想对我们的读者说吗？**

**KG**：Enhancements 流程是 Kubernetes 最重要的部分之一，它的成功需要项目内众多人、众多团队的大量协调与协作。我对每个人持续的努力与投入感到感激、也受到鼓舞——正是这些让这个项目变得出色。这确实是一个很棒的社区。

---

1. 更多信息可查看本系列中的 [Production Readiness Review 聚焦访谈](https://kubernetes.io/blog/2023/11/02/sig-architecture-production-readiness-spotlight-2023/)。[↩︎](#fnref:1)

---

## 总结

- **谁在管**：SIG Architecture 下的 Enhancements 子项目负责 KEP 流程本身，包括模板、阶段要求与评审机制；它管的不是具体特性，而是「特性如何被讨论与批准」。
- **KEP 是什么定位**：一个特性的完整事实来源。它不是提交者的备忘录，而是作者、SIG reviewer、API review、Production Readiness Review 多方达成一致的载体。
- **为什么门槛高**：特性要跨 alpha、beta、GA 三个阶段，批准即意味着 SIG 的长期承诺，所以每一次签字都需要稳定性与性能方面的产出物作支撑。
- **正在发生的变化**：Process KEP 模板让流程类变更也有正式载体；KEP 版本化让模板自身的演进可以被追踪和沟通。
- **流程工具也在演进**：增强特性的跟踪从电子表格迁到 GitHub Project Board，配套的 opt-in 机制减少了作者、SIG 与 Release Team 三方之间的沟通成本。
- **想参与的话**：先读一遍 `kubernetes/enhancements` 仓库、熟悉 KEP 结构与阶段要求，是最实际的入场准备。