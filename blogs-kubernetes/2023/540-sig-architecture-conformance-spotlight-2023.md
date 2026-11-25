# SIG Architecture 聚焦：Conformance（一致性）

> 原文标题：Spotlight on SIG Architecture: Conformance
> 原文链接：https://kubernetes.io/blog/2023/10/05/sig-architecture-conformance-spotlight-2023/
> 发布日期：2023-10-05
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- Conformance 子项目由 SIG Architecture 托管，访谈对象 Riaan Kleinhans（ii.nz）是该子项目的 Lead。
- 只有 **GA 且非可选**的 API 端点才有资格进入一致性测试；不合格端点公开登记在源码树的 `ineligible_endpoints.yaml` 里，并在 [APISnoop](https://apisnoop.cncf.io/) 上可查。
- 2018 年一致性计划启动时，端点测试覆盖率只有约 **11%**；到 **1.27 版本**已达成「100% Conformance Tested」里程碑。
- 防新增技术债靠自动化：APISnoop 每周末自动生成 PR 暴露覆盖率缺口；近期还计划增加一个 release informing job 作为额外防线。
- 一致性测试是「洗碗」型工作——不显眼但极重要，需要理解被测端点所属领域，因此必须与拥有该端点的各个 SIG 协作。
- APISnoop 已由 CNCF 捐赠给 Kubernetes 社区，计划在 2023 年底前迁移到社区自有基础设施。

## 导读

这是一篇访谈：SIG Architecture 聚焦系列的第一期，主题是 Conformance 子项目。它回答的问题很具体——「Kubernetes 一致性」到底是谁在保证、凭什么保证、还差什么。答案里最有价值的两组数字是 11% 和 100%：前者是 2018 年计划启动时的覆盖率，后者是 1.27 达成的里程碑。中间那段路是怎么走的，以及走过之后怎么防止反弹（APISnoop 的周末 PR、release informing job），才是这篇访谈真正的技术内容。

---

*这是 SIG Architecture 聚焦系列的第一篇访谈，该系列将覆盖不同的子项目。我们从 SIG Architecture: Conformance 子项目开始。*

在这次 [SIG Architecture](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md) 聚焦中，我们与 [Riaan Kleinhans](https://github.com/Riaankl)（ii.nz）进行了交流，他是 [Conformance 子项目](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md#conformance-definition-1)的 Lead。

## 关于 SIG Architecture 与 Conformance 子项目

**Frederico（FSM）**：Riaan 你好，欢迎！先从自我介绍开始吧——聊聊你自己、你的角色，以及你是怎么参与到 Kubernetes 中的。

**Riaan Kleinhans（RK）**：你好！我叫 Riaan Kleinhans，住在南非。我是新西兰 [ii.nz](https://ii.nz) 团队的项目经理。我加入 ii 时，原计划是 2020 年 4 月搬到新西兰，然后疫情来了。幸运的是，作为一个灵活且有活力的团队，我们做到了远程协作，而且分布在非常不同的时区。

ii 团队的任务是处理 Kubernetes 一致性测试的技术债，并编写测试来清偿这些债务。我承担了项目经理的角色，成为监控、测试编写与社区之间的连接点。正是通过这项工作，我有幸在最初几个月里认识了 [Dan Kohn](https://github.com/dankohn)，他对我们工作的热情给了我极大的鼓舞。

**FSM**：谢谢——那么，你参与 SIG Architecture 是从一致性工作开始的？

**RK**：SIG Architecture 是 Kubernetes Conformance 子项目的归属地。起初，我的大部分互动都是通过 Conformance 子项目直接与 SIG Architecture 进行的。但随着我们开始按 SIG 来组织工作，我们开始直接与各个 SIG 接触。与那些拥有未测试 API 的 SIG 直接沟通，帮助我们加快了进度。

**FSM**：你会如何描述 Conformance 子项目的主要目标与介入范围？

**RK**：Kubernetes Conformance 子项目通过开发和维护一套全面的一致性测试套件，来保证与 Kubernetes 规范的兼容性和遵循度。其主要目标包括：确保不同 Kubernetes 实现之间的兼容性、验证对 API 规范的遵循、通过鼓励一致性认证来支撑生态，以及促进 Kubernetes 社区内部的协作。通过提供标准化测试、推动一致的行为与功能，Conformance 子项目为开发者和用户确保了一个可靠且兼容的 Kubernetes 生态。

## 深入了解一致性测试套件

**FSM**：在我看来，提供这些标准化测试的一部分就是 [Conformance Test Suite](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/conformance-tests.md)。你能解释一下它是什么，以及它的重要性吗？

**RK**：Kubernetes Conformance Test Suite 检查各个 Kubernetes 发行版是否满足项目的规范，从而确保不同实现之间的兼容性。它覆盖 API、网络、存储、调度与安全等多种特性。通过这些测试，即证明实现是正确的，也推动形成一个一致、可移植的容器编排平台。

**FSM**：对，这些测试的重要性在于它们定义了任何 Kubernetes 集群必须支持的最小特性集。你能描述一下「哪些特性会被考虑纳入」的判定流程吗？在更精简的取向与其他 SIG 的提案之间，是否存在张力？

**RK**：每个要接受一致性测试的端点，其要求都由 SIG Architecture 明确定义。只有**正式可用（GA）且非可选**的 API 端点才有资格进入一致性测试。多年来，围绕「一致性剖面（conformance profiles）」有过多次讨论，探索是否可以把 RBAC 这类被大多数最终用户广泛使用、但属于可选的端点纳入特定剖面。不过这方面仍在推进中。

不满足一致性判定标准的端点会被列在 [ineligible\_endpoints.yaml](https://github.com/kubernetes/kubernetes/blob/master/test/conformance/testdata/ineligible_endpoints.yaml) 中，该文件在 Kubernetes 仓库里公开可访问。随着端点状态或要求变化，可以更新这个文件来增删条目。这些不合格端点同样可以在 [APISnoop](https://apisnoop.cncf.io/) 上看到。

确保透明度、并在端点的合格与否上吸收社区意见，对 SIG Architecture 来说至关重要。

> 💡 **译注**：为什么「GA 且非可选」是硬门槛？因为一致性认证是给 **第三方发行版**（OpenShift、Rancher、各类托管 K8s）发合格证的，一旦把 Beta 端点或可选能力（如 RBAC、NetworkPolicy 的某些行为）纳入，发行版就可能因为「我们没实现这个可选特性」而拿不到认证，认证本身也就失去了「最小可用集合」的意义。这也是为什么「一致性剖面」的讨论进展缓慢——它本质上要给认证体系开多条赛道。

**FSM**：为新特性编写测试，通常需要某种强制机制。你怎么看这在 Kubernetes 中的演进？是否有过专门的努力，让「必须写测试」成为一等公民，还是说这从来不是问题？

**RK**：围绕 Kubernetes 一致性计划的讨论始于 2018 年，当时只有大约 11% 的端点被测试覆盖。那时，CNCF 理事会提出：如果要为补齐缺失的一致性测试提供资金，Kubernetes 社区就应当采纳一项政策——新特性只有在为其 stable API 提供一致性测试之后，才允许被加入。

SIG Architecture 负责守护这项要求，而 [APISnoop](https://apisnoop.cncf.io/) 在这方面被证明是一件极其宝贵的工具。通过自动化，APISnoop 每周末都会生成一个 pull request，用来高亮一致性覆盖上的任何差异。如果有端点在没有一致性测试的情况下晋级 GA，它会被立刻识别出来。这种做法有助于防止新增技术债的累积。

此外，近期还计划创建一个 release informing job，再增加一层防线来阻止新的技术债。

下图示意一个 API 端点从「合格性判定」到「被覆盖」再到「防回退」的闭环：

{{< figure src="/images/posts/kubernetes/540-sig-architecture-conformance-spotlight-2023/01-conformance-loop.svg"
    caption="一致性闭环：端点先按「GA 且非可选」判定资格，合格者必须补齐测试，不合格者登记进 ineligible_endpoints.yaml；APISnoop 每周末自动开 PR 对比实际覆盖与预期，把「没写测试就 GA」这件事在一个周末内暴露出来。" >}}

**FSM**：明白了，工具与自动化在这里扮演了重要角色。在你看来，一致性方面还有哪些领域需要继续投入？换句话说，当前被标记为需要改进的优先领域是哪些？

**RK**：我们已经在 **1.27 版本**达成了「100% Conformance Tested」里程碑！

在此之后，社区重新审视了所有被列为不合格的端点。这份清单是多年来通过社区输入积累起来的。一些此前被认为不合格的端点被重新识别出来，并迁移到一个新的专用清单中，目前正集中精力为它们开发一致性测试。同样，这份清单也可以在 apisnoop.cncf.io 上查看。

为避免一致性项目中出现新的技术债，接下来还计划建立一个 release informing job，作为额外的预防措施。

APISnoop 目前托管在 CNCF 基础设施上，但该项目已被慷慨地捐赠给 Kubernetes 社区。因此，它将在 2023 年底前迁移到社区自有的基础设施上。

**FSM**：这真是好消息！对于想要帮忙的人，你会推荐哪些协作渠道？这些渠道是否都要求对 Kubernetes 有扎实的整体理解，还是有让刚接触项目的人也能贡献的方式？

**RK**：参与一致性测试有点像「洗碗」——它可能不那么显眼，但依然极其重要。它要求对 Kubernetes 有较强的理解，尤其是在需要被测试的端点所在领域。这就是为什么与拥有被测 API 端点的各个 SIG 合作如此重要。

为了让测试编写对每个人都触手可及，ii 团队目前正在开发一个「点击即部署（click and deploy）」方案。该方案的目标是让任何人都能在几分钟内在真实硬件上快速创建一个可用环境。一旦准备就绪，我们会第一时间分享进展。

**FSM**：这非常有帮助，谢谢。最后，你有什么想对读者说的吗？

**RK**：一致性测试是一项协作性的社区事业，需要各个 SIG 之间广泛合作。SIG Architecture 牵头了这项计划并提供了指导。但工作的进展在很大程度上依赖于所有 SIG 对测试的审阅、改进与背书。

我想对 ii 团队多年来在清偿技术债上坚定不移的投入表示诚挚的感谢。特别是 [Hippie Hacker](https://github.com/hh) 在愿景上的指导与守护，其价值无可估量。此外，我要特别感谢 Stephen Heywood 在近几个版本中承担了大部分测试编写工作，以及 Zach Mandeville 对 APISnoop 的贡献。

**FSM**：非常感谢你抽时间并给出如此有洞见的回答，我个人从中受益良多，相信我们的读者也会如此。

---

## 总结

- **一致性 ≠ 正确性证明**：Conformance Test Suite 验证的是「最小可用集合」——GA 且非可选的 API 端点行为一致，而不是替发行版做质量背书。
- **覆盖率从 11% 到 100%**：2018 年启动时仅约 11% 端点有测试，1.27 达成全覆盖；转折点是 CNCF 理事会把资金与「新特性必须带测试」的政策绑定。
- **防回退比补齐更重要**：补齐是一次性的，APISnoop 的周末 PR 与计划中的 release informing job 才是长期机制，让「没写测试就 GA」在一个周末内被发现。
- **不合格清单是活的**：`ineligible_endpoints.yaml` 公开可改，状态变化即可迁入迁出；2023 年又从历史清单里捞出一批重新评估的端点。
- **想贡献从 SIG 入手**：测试必须理解端点语义，因此最佳入口是拥有该端点的 SIG 与 APISnoop 的缺口清单，而不是从零读整个测试套件。
