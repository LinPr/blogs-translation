# 导师制飞轮：CNCF 如何培养下一代云原生领袖

> 原文标题：The mentorship flywheel: How CNCF is growing the next generation of cloud native leaders
> 原文链接：https://www.cncf.io/blog/2025/12/18/the-mentorship-flywheel-how-cncf-is-growing-the-next-generation-of-cloud-native-leaders/
> 发布日期：2025-12-18
> 原文作者：Nate Waddington（CNCF 导师制与文档负责人）

---

## 核心要点

- 2025 年 CNCF 参与的导师制项目（LFX Mentorship、Google Summer of Code、Outreachy）共产出 187 个项目，创历史纪录，覆盖 Linkerd、Kubernetes、Istio、KubeEdge 等数十个项目。
- CNCF LFX mentee 的累计贡献从 2021 年的近 1 万次增长到 2025 年的 4 万次；近几期项目中 40–65% 的 mentee 在结项后一年仍在贡献。
- 自 2020 年以来，已有 25 位 mentee 成长为 CNCF 项目 maintainer——这是导师制通向领导岗位最直接的证据。
- Mariam Fahmy 以 7,794 次贡献位列历史贡献榜第二，从「不知道 Docker 是什么」到成为 Kyverno maintainer 只用了约 10 个月。
- 她的路径是：2022 年 GSoC 做 PostgreSQL → 2023 年 Term 1 做 Kyverno 的 Validating Admission Policies（VAP）支持 → 2023 年 12 月 maintainer PR 合并 → 2024 年 1 月进入 CNCF maintainer 记录。
- 转折点不是「被教会」，而是从学习者变成共同导师：她在后续 term 里 co-mentor 自己项目的第三个任务。

## 导读

这是一篇关于 CNCF 导师制「飞轮效应」的年度复盘：187 个项目只是入口，真正被衡量的是结项之后还留下多少人。文章先用贡献数、留存率、maintainer 转化率三组数据给出结论，再用 Mariam Fahmy 的完整时间线把数字还原成一个人的经历——从不知道 Docker、看不懂 CNCF 项目，到十个月后成为 Kyverno maintainer，再回头当导师。读完你能拿到三样东西：飞轮各环节的量化证据、新人上手云原生开源的可复制路径，以及 maintainer 侧「为什么值得提 mentee 项目」的论证。

---

*导师制创纪录的一年：187 位毕业生为生态做出贡献，以及一位工程师从「我完全不知道 Docker」到成为 Kyverno maintainer 的旅程。*

2025 年，CNCF 的导师制项目达成了一个里程碑：187 个成功的导师制项目——创纪录的一届。但真正的故事不在数字本身，而在导师制结束之后发生了什么。

今年我们一直在追踪一个我们称之为「导师制飞轮（mentorship flywheel）」的东西——那个良性循环：mentee 变成 contributor，contributor 变成 maintainer，maintainer 又变成导师，带来下一代人。数据讲了一个很有说服力的故事，但数据背后的人同样如此。

其中一位是 Mariam Fahmy。她在不到一年时间里从完全的新人变成 Kyverno maintainer，这条路径恰好说明了结构化导师制能达成什么——以及为什么它对开源的长期健康如此重要。

### 2025：云原生导师制创纪录的一年

**Growing Cloud Native Mentorships – Program（项目数量）**

CNCF 参与的导师制项目——横跨 LFX Mentorship、Google Summer of Code 和 Outreachy——自 2021 年以来稳步增长。今年的 187 个项目不只代表数量，也代表广度：mentee 的贡献遍及从 Linkerd 和 Kubernetes 到 Istio、KubeEdge，以及 CNCF 全景图里数十个其他项目。

> 💡 **译注**：文中并列的三个项目性质其实不同：LFX Mentorship 由 Linux 基金会运营、按 term 招人并发放津贴，是「带薪实习」；Google Summer of Code（GSoC）同样是带薪暑期项目但由 Google 出资、面向学生；Outreachy 则专门面向在科技行业代表性不足的群体，同样带薪。之所以强调「带薪」，是因为它决定了留存率的分母——参与者不必靠业余时间硬撑，才能把三个月投入变成长期贡献。

**Mentee Contributions by Project（按项目统计的 mentee 贡献）**

这些数字讲的是持续参与和加速增长。CNCF LFX mentee 的贡献逐年大幅上升——从 2021 年的近 10,000 次到 2025 年的 40,000 次。纵观项目历史，毕业生贡献过的项目包括 KubeEdge、Kubernetes、Istio、Karmada、Harbor、Kubeflow 以及数十个其他项目。

影响既深且广。贡献榜前列的 Pranav Singh（8,456 次）、Vishal Choudhary（6,168 次）和 Aabid Sofi（5,775 次）展示了非凡的持续投入。值得注意的是，**Mariam Fahmy 以 7,794 次贡献在历史贡献最多的 mentee 中排名第二**——这证明她从新人到 maintainer 的旅程不只是头衔的变化，而是真实、持续的项目工作。

长尾同样重要：榜单上还有来自 Antrea、Argo、Armada、Backstage、Cilium、Envoy、Falco、Helm、Jaeger 等项目的贡献者——很多人在导师制结束数年后仍在持续贡献。

**Growing Cloud Native Mentorships – Retention（留存）**

留存数据印证了这一模式。在 CNCF LFX Mentorship 近几期中，40–65% 的 mentee 在结项后的一年里继续贡献。许多人的贡献远超官方项目期。他们不是一次性参与者——他们正在成为社区的一部分。

而且自 2020 年以来，其中 25 人已经成长为 CNCF 项目的 maintainer——这是导师制不仅创造贡献通道、更创造领导通道的最清晰信号。

### Mariam Fahmy：飞轮的一个案例

> 「其中一步是做一个 Docker 镜像——而我根本不知道 Docker。于是我去上了一门 Docker 课；那门课提到了 Kubernetes，于是我又去上了一门 Kubernetes 课。之后，LFX 导师制里的项目才开始变得能看懂。」

这就是 Mariam Fahmy 描述「一切突然打通」那个时刻的方式。

Mariam 的开源之旅始于 2022 年的 Google Summer of Code，当时她做的是 PostgreSQL。那段经历让她看到了开源社区里存在什么可能性。GSoC 结束后，她很渴望继续学下去——就在这时她发现了 CNCF LFX Mentorship 项目。

> 「一开始我其实不太了解 CNCF，」Mariam 坦言。「我去读了资料，坦白说，最初那些项目我一个都看不懂。」

她没有放弃，而是做了一件为整段旅程定下基调的事：她产生了好奇。她翻看往期的导师制项目，看过去都在做什么样的工作。当她发现有一个项目给申请者留了一个小任务——做一个 Docker 镜像——她决定试一试，尽管她从未用过 Docker。

> 「那就像掉进了一个兔子洞——往最好的方向掉，」她解释道。Docker 引向 Kubernetes，Kubernetes 引向理解 CNCF 生态，而理解生态又引向发现 Kyverno。

### 找到 Kyverno

Kyverno 是一个 Kubernetes 原生的策略引擎，它吸引 Mariam 的原因很实际：它比直接给 Kubernetes 本身做贡献更容易上手。

> 「我觉得给它做贡献比给 Kubernetes 本身做贡献更容易，因为 Kubernetes 太庞大了，」她说。「到现在我还是没法说服自己去那里贡献。」

真正起决定作用的是文档。「它的文档非常、非常好。我照着文档做，需要的信息全都在里面。这让我有勇气去申请这个项目。」

2023 年 Term 1，Mariam 被录取为 CNCF LFX mentee，负责一个不小的特性：为 Kyverno 增加对 Kubernetes Validating Admission Policies（VAP）的支持。她的导师是 Nirmata 的 CEO、Kyverno maintainer Jim Bugwadia。

### 导师制经历

如果说发现 Docker 是她的第一次冲击，那么深入 Kubernetes 内部就是第二次。

> 「我不知道 Kubernetes 里有 clients、informers、listers 这些东西。我不知道为 Kubernetes 做开发和使用 Kubernetes 是有点不一样的。」

这正是导师制发挥作用的地方。Jim 不是把答案直接递给她，而是帮她自己去发现答案。

> 「我的导师不只是给答案——他带我走查使用场景，帮我自己找到解法。这种方式极大地增强了我的信心，也教会了我如何批判性地思考。」

Jim 把她引向正确的资料，和她一起讨论问题，给她学习的空间，同时在关键时刻提供指导。他甚至鼓励她提交一份 KubeCon 演讲提案。

> 「Jim 非常棒——他既提供指导，又留出探索的空间。他推荐合适的资料，和我讨论问题，并在每一步都鼓励我。」

### 十个月成为 maintainer

Mariam 的导师制项目聚焦三个主要任务。她在官方项目期内完成了前两个，然后发生了一件意料之外的事：Jim 建议她在后续的一个导师制 term 里，担任第三个任务的共同导师。

> 「因为我对代码和这个特性的背景都熟悉，所以我能帮上忙，」她解释道。那段经历——从学习切换到教学——是一个转折点。

导师制结束后，Mariam 申请成为 Kyverno 的 contributor。她开始接手代码库不同部分的 issue，把知识扩展到原项目范围之外。她在 Kyverno 上的工作以及在社区里不断增长的责任，最终帮她拿到了 Nirmata 的一个职位。

从 mentee 到 maintainer 用了大约十个月。

> 「我原以为成为 maintainer 遥不可及，但在持续贡献和指导下，它成了自然的下一个台阶，」她回顾道。

那份把她列为 Kyverno maintainer 的 PR 于 2023 年 12 月合并，她于 2024 年 1 月被正式纳入 CNCF 基金会 maintainer 记录。

### 飞轮在运转

Mariam 的故事说明了我们所说的「导师制飞轮」——那个良性循环：mentee 变成 contributor，contributor 变成 maintainer，maintainer 又变成导师，带来下一代人。

凭借对 CNCF 项目的 7,794 次贡献，她现在位列史上最活跃的导师制毕业生前五。她自己也担任过多个 CNCF LFX Mentorship 期的导师，帮助新贡献者穿过她曾经面对过的同样的难关。「当你觉得自己对产品的某些领域负有责任时，你往往会对这个领域相关的一切都更敏感。这增强了我的信心。」

Kyverno 社区在她的成长中起了关键作用。每周的社区会议让贡献者可以就自己的 pull request 获得实时反馈，营造出一种欢迎的氛围。「Kyverno 社区非常友好。他们让我觉得我的贡献是有意义的，并且总是给出建设性的反馈和鼓励。」

### 为什么这件事重要

Mariam 从「我完全不知道 Docker」到 Kyverno maintainer 的旅程不只是一个个人成功故事——它只是更大模式中的一个数据点，而这个模式已被数字证实。

对 Kyverno 这样的项目来说，导师制是一项战略投资。它带来新的视角，帮助清理积压，开发新特性，而最重要的是——培养下一代 maintainer，由他们来保证项目的长期健康。

对 Nirmata 这样的 CNCF 会员公司来说，导师制提供了一条贡献者管道，这些人已经在公开环境下交付生产代码。等到 Mariam 被录用时，她已经通过数月的公开贡献证明了自己的能力。

而对 mentee 自身来说，这个项目提供了某种无价的东西：一条进入云原生的结构化路径，有经验丰富的实践者提供指导，还有一个为他们的成长喝彩的友好社区。

### 给有志贡献者的建议

当被问到会给刚开始导师制旅程的人什么建议时，Mariam 这样说：

> 「不要害怕提问，也不要担心一开始什么都看不懂。挑一件小事，深入探索它，其他的一切会随之而来。最重要的是，保持好奇。」

如果她能回去对当年作为 mentee 的自己说一句话：「你不需要什么都懂——只要迈出第一步，然后持续学习。一开始迷茫是没关系的。」

### 如何参与

CNCF LFX Mentorship 每年运行三期，在数十个 CNCF 项目中提供带薪的三个月导师制经历。

**对想成为 mentee 的人：** 下一轮申请窗口即将开放。浏览 [CNCF Mentoring 仓库](https://github.com/cncf/mentoring) 查看可申请的项目，并开始读你感兴趣的项目的文档——就像 Mariam 当年那样。

**对 maintainer：** 考虑为下个 term 提一个项目。导师制不只是回馈——它是发展你的贡献者社区、培养未来 maintainer、并提升自身领导能力的战略手段。

**对所有人：** 加入 [CNCF Slack](https://slack.cncf.io/) 的 #cncf-mentoring 频道参与讨论，或参与 [GitHub Discussions](https://github.com/cncf/mentoring/discussions)。

Mariam 的旅程展示了当好奇心遇到社区时可能发生什么。在某个地方，正有人翻着某个项目的文档，试图搞懂 Kubernetes 是什么，怀疑自己是否属于云原生。

他们属于这里。而像 CNCF LFX Mentorship 这样的项目，正是帮他们找到路的那只手。

*Mariam Fahmy 是 Nirmata 的软件工程师、Kyverno 项目的 maintainer。她首次参与 [CNCF LFX Mentorship 项目是在 2023 年 Term 1](https://mentorship.lfx.linuxfoundation.org/project/a00294be-06a0-4e66-a2a5-6e2dfb3a097c)。*

*CNCF LFX Mentorship 项目由 CNCF 导师制与文档负责人 Nate Waddington 管理。关于导师制机会的更多信息，请访问 [github.com/cncf/mentoring](https://github.com/cncf/mentoring)。*

## 总结

- **飞轮的四个环节都有数据支撑**：187 个项目（入口）→ 40,000 次年度贡献（参与）→ 40–65% 的次年留存（延续）→ 25 位 maintainer（升级）。缺任何一环，导师制都只是「一次性的活动」。
- **留存率才是真指标**。40–65% 的次年留存意味着三分之一以上的 mentee 会流失；把这段窗口当成产品来运营（周会、review 反馈、issue 分配），比多招几个人更影响最终产出。
- **文档是录取漏斗的第一道门**。Mariam 明确说，是 Kyverno 的文档给了她申请的勇气。对 maintainer 而言，「写好 quick start」相当于扩大了候选池。
- **co-mentor 是最省力的转化手段**。让完成任务的 mentee 去带下一个 term 的同类任务，成本极低，却直接把「学习者」推成「负责人」——Mariam 的转折点就在这里。
- **对公司的意义是招聘管道**。十个月的公开贡献记录比任何面试都更能证明能力，这也是 Nirmata 录用她的直接依据。

一句话概括：导师制的产出不是那 187 个项目，而是项目结束之后还留在社区里的那批人。
