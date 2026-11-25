# 聚焦 SIG Architecture：生产就绪（Production Readiness）

> 原文标题：Spotlight on SIG Architecture: Production Readiness
> 原文链接：https://kubernetes.io/blog/2023/11/02/sig-architecture-production-readiness-spotlight-2023/
> 发布日期：2023-11-02
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- Production Readiness 子项目的目标是：任何进入 Kubernetes 的特性都必须能在生产集群中可靠使用，即**可观测、可扩展、可支持、可安全启停**。
- 关键抓手是把 PRR（Production Readiness Review）写进 KEP 模板，让特性负责人在**设计阶段**就想清生产化问题，而不是等动手写代码时再补。
- 该子项目由 Wojciech Tyczynski（Google）牵头，他与 John Belamaric、David Eads 在 SIG Architecture 下共同创建，起因之一是希望 5000 节点规模的成果不被后续特性侵蚀。
- 「Beta API 默认关闭」这类变更正是对年度 PRR 调查数据的直接反应——调查很少揭示新问题，但能量化问题的规模。
- PRR approver 需要通读整个项目才能预判风险，新人很难直接担任；但提升可观测性、补充升级/降级/混沌测试同样是在为生产就绪做贡献。
- 效果是可衡量的：随着每个版本迭代，KEP 里对 PRR 问卷的回答质量在提升，「我这个特性真的需要一条指标吗」这类问题已经不再出现。

## 导读

Kubernetes 每个版本新增几十个特性，靠一个中央团队逐个把关生产可用性并不现实。Production Readiness 子项目的做法是把要求前置：把 PRR 问卷塞进 KEP 模板，让特性作者在设计阶段自己回答「它可否被安全启停、是否可观测、能否扩展」。这套机制的效果不在 approver 抓出多少缺口，而在于 KEP 初版的质量整体上移。访谈还谈了分布式架构给启停与扩缩容判断带来的额外复杂度，并指出新人可以从测试与可观测性切入，而不必先成为 approver。

---

*这是 SIG Architecture Spotlight 系列的第二篇访谈，该系列将覆盖旗下的不同子项目。本篇我们介绍 [SIG Architecture：Production Readiness 子项目](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md#production-readiness-1)。*

在这次 SIG Architecture 聚焦中，我们与 [Wojciech Tyczynski](https://github.com/wojtek-t)（Google）交谈，他是 Production Readiness 子项目的负责人。

## 关于 SIG Architecture 与 Production Readiness 子项目

**Frederico（FSM）**：Wojciech 你好，能否先介绍一下你自己、你的角色，以及你是如何参与 Kubernetes 的？

**Wojciech Tyczynski（WT）**：我从 2015 年 1 月开始为 Kubernetes 做贡献。那时 Google（我当时在那里工作，现在也是）决定在华沙办公室成立一个 Kubernetes 团队（此前在加州和西雅图已有团队）。我很幸运成为这个团队的种子工程师之一。

在两个月的新人期、为 1.0 发布前的各种任务提供帮助之后，我接手了可扩展性（scalability）领域，并带领 Kubernetes 支持 5000 节点的集群。我现在仍然参与 [SIG Scalability](https://github.com/kubernetes/community/blob/master/sig-scalability/README.md)，担任它的 Technical Lead。那只是旅程的开始，因为可扩展性是一个横切多个领域的话题，我开始为许多其他领域做贡献，随着时间推移也包括 SIG Architecture。

**FSM**：在 SIG Architecture 里，为什么专门选 Production Readiness 子项目？这是你一开始就有的想法，还是早期参与可扩展性工作带来的意外结果？

**WT**：在达成 [Kubernetes 支持 5000 节点集群](https://kubernetes.io/blog/2017/03/scalability-updates-in-kubernetes-1-6/)这个里程碑之后，目标之一就是确保 Kubernetes 不会随着时间推移退化它的可扩展性。实现不可扩展总是可以修的，但设计出不可扩展的 API 或契约就很麻烦。我在寻找一种方式，让人们创建新特性和新能力时会考虑可扩展性，而又不引入太多额外负担。

就在这时，我与 [John Belamaric](https://github.com/johnbelamaric) 和 [David Eads](https://github.com/deads2k) 联手，在 SIG Architecture 下创建了 Production Readiness 子项目。虽然设定可扩展性的门槛只是创建它的少数几个动因之一，但它最后契合得相当好。与此同时，我本来就在内部参与系统的整体可靠性工作，所以 Production Readiness 的其他目标也是我关心的。

**FSM**：对刚接触 SIG Architecture 运作方式的人来说，你会如何描述 Production Readiness 子项目的主要目标和介入范围？

**WT**：Production Readiness 子项目的目标是确保加入 Kubernetes 的任何特性都能在生产集群中可靠使用。这首先意味着这些特性是可观测的、可扩展的、可支持的，并且总能被安全地启用，在生产出现问题时也能被关闭。

## 生产就绪与 Kubernetes 项目

**FSM**：架构一致性是 SIG 的目标之一，Kubernetes [分布式且开放的属性](https://www.cncf.io/reports/kubernetes-project-journey-report/)是否让这件事更具挑战？你觉得这会影响 Production Readiness 必须采取的方式吗？

**WT**：Kubernetes 的分布式属性确实影响 Production Readiness，因为它让启停、可扩展性这类方面的思考更困难。更准确地说，当你启用或关闭横跨多个组件的特性时，必须考虑它们之间的版本偏移（version skew）并为此做设计。就可扩展性而言，一个组件里的变更可能实际导致另一个完全不同的组件出现问题，所以它要求对整体系统有良好理解，而不只是单个组件。但这也正是这个项目如此有趣的原因。

**FSM**：在生产环境运行 Kubernetes 的人会有自己的视角，你如何收集这些反馈？

**WT**：幸运的是，这里谈的不是「他们」，而是「我们」：我们所有人都在为管理大量 Kubernetes 集群的公司工作，我们自己也在其中，所以我们也受这些问题之苦。

因此，虽然我们在努力获取反馈（我们的年度 PRR 调查对我们非常重要），但调查很少揭示全新的问题——它更多是展示这些问题的规模。我们会尝试对此做出反应——像「Beta API 默认关闭」这样的变更，就是对观察到的数据的回应。

> 💡 **译注**：「Beta API 默认关闭」为什么是 PRR 机制的典型产物？Kubernetes 的特性开关有两种默认值：关（alpha）和开（beta）。beta 默认开启意味着只要升级集群，这个 API 就自动生效，用户没有选择权；一旦它有性能问题或不兼容变更，影响面就是全部集群。改成默认关闭后，启用成为一次显式动作，也就成了一次可以被回滚的决策——这正是「可安全启停」这条要求在 API 层面的落地。

**FSM**：说到「反应」，这让我想到 [Kubernetes Enhancement Proposal（KEP）](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md)模板里有一个 Production Readiness Review（PRR）章节，它与毕业流程绑定。这是不是源于某些已识别出的不足？你会如何描述结果？

**WT**：如上所述，Production Readiness 子项目的整体目标是确保每个新增特性都能在生产中可靠使用。这件事没法由某个中央团队强制执行——我们需要让它成为所有人的问题。

为实现这一点，我们希望每个设计新特性的人从一开始就在思考安全启用、可扩展性、可观测性、可支持性等等。这里的「一开始」不是指实现开始时，而是设计阶段。既然 KEP 实质上就是 Kubernetes 的设计文档，把它做进 KEP 模板就是达成目标的途径。

**FSM**：所以，某种意义上就是确保特性负责人已经思考过自己提案带来的影响。

**WT**：正是。我们已经观察到，仅仅通过强制特性负责人把 PRR 相关方面想清楚（也就是强制他们填写 PRR 问卷），很多原本会出现的问题就消失了。当然——作为 PRR approver，我们仍然会抓到缺口，但即使是 KEP 的初版，在考虑生产化方面也比几年前好得多。这正是我们想要达成的：把「思考可靠性」的文化——以它最宽泛的含义——传播开去。

**FSM**：我们一直在谈 PRR 流程，能否为我们的读者描述一下它？

**WT**：[PRR 流程](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)相当简单——我们只是想确保你足够早地思考特性的生产化方面。如果你做到了，那就只是在 KEP 模板里回答几个问题，并从 PRR approver 那里获得批准（在常规 SIG 批准之外）。如果你之前没考虑这些方面，那可能需要多花些时间，甚至要修改一些决定，但这恰恰是我们让 Kubernetes 项目可靠所必需的。

## 为生产就绪贡献力量

**FSM**：Production Readiness 似乎是一个需要有大量既有经验才能有效贡献的领域。对于项目新人，也有参与的方式吗？

**WT**：PRR approver 必须对整个 Kubernetes 项目有深入理解，才能抓住潜在问题。Kubernetes 现在是一个如此庞大、有如此多细节的项目，新人无论资历多深，都可能单纯地缺失上下文。

话虽如此，有很多方式可以间接帮上忙。通过改善可观测性与可调试性来提升项目特定领域的可靠性、提高测试覆盖率、构建新型测试（升级、降级、混沌等），都会给我们很大帮助。要注意 PRR 子项目专注于在设计层面守住门槛，但我们也应同等关心实现。这一点上我们依赖各个 SIG 和代码 approver，所以在这些位置上有了解生产化方面、并且真正在意它的人，会对项目帮助很大。

**FSM**：谢谢你！最后有什么想对我们的读者说的吗？

**WT**：我想强调并感谢所有贡献者的配合。虽然 PRR 给他们增加了额外工作，但我们看到人们在意这件事，而更令人鼓舞的是，随着每个版本的发布，回答的质量都在提高，像「我这个特性真的需要一条指标来反映它是否工作吗」「降级真的那么重要吗」这样的问题，已经不再出现了。

本文是[原文](https://www.k8s.dev/blog/2023/11/02/sig-architecture-production-readiness-spotlight-2023/)的镜像。

---

## 总结

- **这套机制的核心是「前置」而非「把关」**：把 PRR 放进 KEP 模板，让特性作者在设计阶段就回答生产化问题。效果体现在 KEP 初版质量的提升上，而不只是 approver 抓出了多少缺口。
- **分布式架构放大了两件事**：特性启停要考虑组件间的版本偏移，可扩展性问题可能出现在与改动无关的组件上。因此 PRR 要求评审者具备系统级视野。
- **「Beta API 默认关闭」是数据驱动决策的样本**：年度 PRR 调查的用途不是发现新问题，而是量化已知问题的规模，并据此调整默认行为。
- **新人不必从 approver 切入**：补测试（升级、降级、混沌）、提升可观测性与可调试性，都是在同一目标上的有效贡献，而且不依赖对全项目的通读。
- **它是文化工程**：真正的成功标志不是问卷填得齐，而是「这个特性需要一条反映它是否工作的指标吗」这类问题不再被提出来——因为答案已经变成默认共识。
