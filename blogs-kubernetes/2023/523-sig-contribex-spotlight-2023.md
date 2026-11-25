# 聚焦 SIG ContribEx

> 原文标题：Spotlight on SIG ContribEx
> 原文链接：https://kubernetes.io/blog/2023/08/14/sig-contribex-spotlight-2023/
> 发布日期：2023-08-14
> 原文作者：Fyka Ansari

---

## 核心要点

- SIG ContribEx 是 Kubernetes 中**跨切面最深**的 SIG：它下辖 **11 个**子项目，覆盖社区仓库、GitHub 自动化、选举、活动、导师计划、DevStats、Slack 基础设施等。
- 2023 年公开的三项成果：成立 **elections**（选举）子项目、用 Prow 重做 issue triage 的标签与流程、更新组织成员资格规则（不活跃成员权限自动移除）。
- 新贡献者最常见的误区是死盯 "good first issue"——这类 issue 数量稀缺、被认领极快；真正有效的是**参加例会、认识人**。
- 技能要求随子项目分化：tech lead 管技术任务与自动化，social media lead 要沟通能力，Mentoring 项目更需要项目管理能力。
- 下一步的重点是让更多 SIG 报名 mentoring cohort，把「资深成员带出接班人」这套流程打磨稳定。
- SIG ContribEx 的两个真实痛点决定了它的价值：**PR 延迟**与 **maintainer 接班**，前者影响功能速度，后者影响项目能否活下去。

## 导读

这篇是 Kubernetes 社区惯例的 SIG 访谈，受访者是 SIG ContribEx 主席 Kaslin Fields 与 Tech Lead Madhav Jivrajani。它回答的问题很具体：一个不写调度器、不写 kubelet 的 SIG，凭什么说自己在影响整个项目？答案藏在「跨切面」三个字里——贡献者的入口、GitHub 上的机器人、社区选举、KubeCon 的 Contributor Summit，全都归这个 SIG 管。访谈里最有用的部分是关于「怎么开始贡献」的实操建议：别抢 good first issue，去开会。文末还收录了 11 个子项目各自的使命，可以当作找入手点的清单。

---

欢迎来到 Kubernetes 的世界，以及它生机勃勃的贡献者社区！本文要聚焦的是 [Contributor Experience 特殊兴趣小组](https://github.com/kubernetes/community/blob/master/sig-contributor-experience/README.md)（SIG ContribEx）——Kubernetes 项目的一个关键组成部分。

SIG ContribEx 在 Kubernetes 中负责培育并维护一个健康、高效的贡献者社区。这包括识别并消除可能阻碍项目成长与功能迭代速度的瓶颈，比如 PR 延迟、未关闭的 PR 与 issue 数量。

SIG ContribEx 通过制定与维护准则、工具和流程来改善整体的贡献者体验，让贡献者之间的协作与沟通更顺畅。这个 SIG 同样关注社区建设与支持，包括外联项目和导师计划，用来引入并留住新贡献者。

归根结底，SIG ContribEx 的角色是营造一个欢迎、包容的环境，鼓励大家贡献，并支撑 Kubernetes 项目的长期可持续性。

本文中，[Fyka Ansari](https://twitter.com/1fyka) 采访了 Google 的 DevRel 工程师、SIG ContribEx 主席 [Kaslin Fields](https://twitter.com/kaslinfields)，以及 VMWare 的软件工程师、SIG ContribEx Tech Lead [Madhav Jivrajani](https://twitter.com/MadhavJivrajani)。访谈覆盖了 SIG ContribEx 的多个侧面：正在做的事、令人兴奋的进展，以及感兴趣的读者如何参与进来。它提供了关于这个 SIG 如何运作的一手观察，也说明了它在 Kubernetes 生态中的角色为何重要。

### 自我介绍

**Fyka：** 先聊聊你们的背景吧，你们是怎么进入 Kubernetes 生态的？

**Kaslin：** 我最早是通过导师 Jonathan Rippy 接触到 Kubernetes 生态的，他在我刚入行时给我介绍了容器。后来我转到做容器的团队，Kubernetes 发布时我立刻就被吸引了。在那个岗位上研究 Kubernetes 的同时，我一直在找机会参与容器/Kubernetes 社区。直到下一份工作，我才找到合适的角色可以持续贡献。我加入了 SIG ContribEx，具体是在 Contributor Comms 子项目，既为了加深对 Kubernetes 的理解，也为了能更好地支持社区。

**Madhav：** 我和 Kubernetes 的故事始于学生时代，当时我在找有意思的项目做。我和同伴一起发现了开源，还参加了 Kubernetes 社区组织的 The New Contributor Workshop。那场工作坊不仅让我看清了社区的结构，也给了我一种温暖、被欢迎的感觉，这促使我加入并留下来。我意识到协作是开源社区的核心，想得到答案和支持，就得先贡献、先尽自己那一份力。我开始处理 ContribEx 里的 issue，主要聚焦 GitHub 自动化，尽管一开始我并没有完全弄懂任务本身。之后我在项目的各种技术和非技术方向上持续贡献，这成了我职业生涯中最有收获的经历之一。

**Fyka：** 这本身就很有启发性！我相信读到这里的新手已经拿到了迈出第一步的动力。拥抱学习过程、寻求导师指点、参与 Kubernetes 社区，这些能为你在技术行业打开意想不到的机会。你们的故事证明了从小处着手、主动出击的重要性，就像 Madhav 说的：不要害怕接下任务，哪怕一开始并不确定。

### 主要目标与范围

**Fyka：** 作为 SIG ContribEx 的成员，能否谈谈这个小组的主要目标和举措？当前的关注点是什么？你如何看待 SIG ContribEx 的范围，以及它对 Kubernetes 社区的影响？

**Kaslin：** SIG ContribEx 的主要目标是简化 Kubernetes 贡献者的贡献流程、培育一个欢迎人的社区。它与其他 Kubernetes SIG 协作，比如在 KubeCon 上规划 Contributor Summit，确保活动能满足不同群体的需求。这个小组的影响体现在很多具体项目上，比如更新组织成员资格政策，以及管理 Zoom、YouTube、Slack 这类关键平台。它的范围就是让贡献者体验更顺畅，并支撑整个 Kubernetes 社区。

**Madhav：** Kubernetes 项目里有纵向的 SIG，也有横切的 SIG，ContribEx 是一个深度横切的 SIG，几乎影响 Kubernetes 社区的每个角落。补充 Kaslin 的说法：现在 Kubernetes 项目和社区的可持续性比以往任何时候都关键，它在解决核心问题上扮演中心角色，比如 maintainer 接班——通过为各 SIG 组织 cohort，把有经验的社区成员训练成领导者。SIG CLI 和 SIG Apps 就是很好的例子，它们由此引入了新的 reviewer。此外，SIG ContribEx 在管理 GitHub 自动化工具上不可或缺，包括贡献者用来与 [Prow](https://docs.prow.k8s.io/) 交互的机器人和命令，以及其他自动化（标签同步、组与 GitHub team 管理等等）。

> 💡 **译注**：为什么一个「体验」SIG 要管 GitHub 机器人？因为 Kubernetes 有数千个仓库、上万个 open issue，任何需要人工点击的流程都会变成排队。Prow 把「打标签 / 触发测试 / 合并 / 关停 inactivity」这些动作变成仓库里的命令（如 `/lgtm`、`/retest`），权限由 group 统一管理——这才让「谁有权限做什么」可以被审计、被自动化，而不是散落在每个人的 GitHub 账号设置里。

### 新手指南

**Fyka：** 我永远记得刚加入社区、需要贡献方面的帮助时和 Kaslin 的对话。Kaslin，你那种快速又清晰的回答对我起步帮助极大。你们两位能给刚接触 Kubernetes 贡献的人一些建议吗？SIG ContribEx 为什么是一个好的起点？为什么新手和现有贡献者都该考虑它？对新人来说，有哪些不错的机会？

**Kaslin：** 如果你想第一次为 Kubernetes 做贡献，很容易不知道该从哪开始。一个不错的选择是加入 SIG ContribEx，因为它提供了认识和服务的社区的绝佳机会。在 SIG ContribEx 内部，各个子项目能让你在学习「贡献是怎么运作的」的同时，探索 Kubernetes 项目的不同部分。等你了解得多一些，通常会转到项目里的其他 SIG——我们觉得这非常好。很多新人会去找 "good first issue" 作为起点，但这类机会很少，而且很快就被认领。真正的收益在于参加会议、认识社区。随着你对项目和其中的人了解加深，你会更有能力提供帮助，社区在需要时也更倾向于找你。作为 Contributor Comms 子项目的 co-lead，我可以肯定地说，这里是新手入门的绝佳位置。我们有很支持人的 lead，也有特别适合新手的项目。

**Madhav：** 第一步，读 GitHub 上的 [SIG README](https://github.com/kubernetes/community/tree/master#readme)，它概述了这个 SIG 管理的项目。开会对所有 SIG 都有益，但对 SIG ContribEx 尤其推荐，因为每个子项目都有专门的时段汇报进展、说明哪里需要帮助。如果因时区原因无法实时参加，你可以事后看会议录像或 [Notes](https://docs.google.com/document/d/1K3vjCZ9C3LwYrOJOhztQtFuDQCe-urv-ewx1bI8IPVQ/edit?usp=sharing)。

### 你能学到的技能

**Fyka：** 在引入新贡献者时，你们看重哪些技能，是热情还是专业能力？另外，贡献者在 SIG ContribEx 工作期间能发展出哪些技能？

**Kaslin：** 大家需要具备或将会获得的技能，取决于你在 ContribEx 的哪个方向工作。即便在同一个子项目里，也可能用到、也可能练出不同的一批技能。例如 tech lead 角色涉及技术任务与自动化监督，而 social media lead 角色需要出色的沟通能力。在 SIG ContribEx 工作，贡献者可以根据自己选定的子项目获得各种技能。通过参加会议、倾听、学习，并承担与兴趣相关的任务，他们能发展和打磨这些技能。有些子项目可能要求更专门的能力，比如 Mentoring 项目需要项目管理能力，但所有贡献者都能从「贡献自己的才能去教别人」中受益。

### SIG ContribEx 下的子项目

**Fyka：** SIG ContribEx 有若干更小的项目。能说说这些项目的目标，以及它们如何影响了 Kubernetes 社区吗？

**Kaslin：** 有些 SIG 有一两个子项目，有些一个都没有，但在 SIG ContribEx，我们有 **11 个**！

下面是清单以及各自的使命陈述：

1. **Community**：管理 community 仓库、文档与日常运营。
2. **Community management**：负责社区的沟通平台与相关政策。
3. **Contributor-comms**：通过市场传播来推广 Kubernetes 贡献者的成果。
4. **Contributors-documentation**：撰写并维护「如何为 Kubernetes 做贡献」的文档。
5. **Devstats**：维护并更新 [Kubernetes 统计数据](https://k8s.devstats.cncf.io)网站。
6. **Elections**：监督社区选举，维护相关文档与软件。
7. **Events**：组织面向贡献者的活动，比如 Contributor Summit。
8. **Github management**：管理 GitHub 上的权限、仓库与 group。
9. **Mentoring**：制定项目，帮助贡献者在贡献之路上进阶。
10. **Sigs-GitHub-actions**：存放与 Kubernetes 所有 SIG 相关的 GitHub Actions。
11. **Slack-infra**：为 Kubernetes Slack 创建并维护工具与自动化。

**Madhav：** 另外，从可持续性的角度看，DevStats 至关重要！

*（如果你想进一步了解或参与上述任一子项目，请查看* [SIG ContribEx README](https://github.com/kubernetes/community/blob/master/sig-contributor-experience/README.md#subprojects)*。）*

### 成果

**Fyka：** 那么，有没有哪个 SIG 相关的成果让你们感到自豪？

**Kaslin：** 我为 SIG ContribEx 及其贡献者在支持社区方面取得的成果感到自豪。近期的一些成果包括：

1. *成立 elections 子项目*：Kubernetes 是一个庞大的项目，确保领导权平稳交接至关重要。这个子项目的贡献者组织公平、一致的选举，帮助项目持续有效运转。
2. *新的 issue triage 流程*：像 Kubernetes 这样的大型开源项目，永远有大量工作要做。为了确保事情安全推进，我们用 PROW 工具实现了新的标签，并更新了 issue triage 的功能。这减少了工作流中的瓶颈，让负责人能完成更多事情。
3. *新的组织成员资格要求*：对新人来说，成为 Kubernetes 的组织成员可能令人望而生畏。我们把这个成员资格视为贡献者向领导角色迈进的重要里程碑。我们最近更新了规则，自动移除不活跃成员的权限，确保合适的人拥有必要的工具与职责。

总体而言，这些成果让我们的贡献者同侪大受裨益，也强化了 Kubernetes 社区。

### 正在推进的事

**Fyka：** 能透露一下这个小组接下来要做什么吗？我们很想听听这个充满活力的团队有哪些即将启动的项目和举措。

**Madhav：** 我们希望更多小组报名 mentoring cohort！为此我们大概还得花些时间把这套流程打磨好。

> 💡 **译注**：为什么「让更多 SIG 报名 cohort」比写新工具更重要？开源项目的单点故障不是代码，而是人：一个 maintainer 消失，SIG 可能几个月无人能 review 关键路径。cohort 机制是把接班变成**流程**而不是运气——由资深成员按周期带出新人，让 SIG 有第二、第三顺位的人能接手。这也是 ContribEx 被说成「解决可持续性问题」的原因。

### 最后的想法

**Fyka：** 访谈接近尾声，对于想为 SIG ContribEx 做贡献、或想参与 Kubernetes 的人，你们有什么想说的？

**Madhav：** Kubernetes 一开始注定是让人不知所措、难以掌握的！你进入的是一个由来自多个国家、许多人、花费多年才建成的项目。拥抱这种多样性！利用初期的高熵四处碰撞，尽可能多地了解这个项目和社区，然后再决定要在哪个细分领域扎根。

**Fyka：** 谢谢 Madhav 和 Kaslin，聊 SIG ContribEx 和你们的成员经历非常愉快。很明显，SIG ContribEx 在 Kubernetes 中的角色重要且不可或缺，它保障了可扩展性、成长与生产力。希望这篇访谈能激励更多人参与并为 Kubernetes 做贡献。祝 SIG ContribEx 一切顺利，也期待看到前方更多精彩的事情！

## 接下来做什么？

我们很喜欢见到新贡献者，也乐意帮他们探索 Kubernetes 项目的不同空间。如果你有兴趣更多地参与 SIG ContribEx，下面是一些入门资源：

- [GitHub](https://github.com/kubernetes/community/tree/master/sig-contributor-experience#contributor-experience-special-interest-group)
- [邮件列表](https://groups.google.com/g/kubernetes-sig-contribex)
- [公开的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fcontributor-experience)
- [Slack](https://slack.k8s.io/)
- [Slack 频道 #sig-contribex](https://kubernetes.slack.com/messages/sig-contribex)
- SIG ContribEx 还做过一场 [KubeCon 演讲](https://youtu.be/5Bs1bs6iFmY)，主题是研究 Kubernetes 贡献者的体验。

---

## 总结

- **这是一个「元」SIG**：它不实现集群功能，而是维护贡献者进入项目的通道——仓库、权限、机器人、会议、选举、活动。理解了这一点，就能理解为什么它的产出常常是「流程变更」而不是「代码变更」。
- **11 个子项目就是 11 个入口**：想写文档的进 Contributors-documentation，想搞自动化的进 Sigs-GitHub-actions 或 Github management，想做数据的进 Devstats。访谈里明确说了，从 ContribEx 起步再转到别的 SIG 是被鼓励的路径。
- **别把 good first issue 当作唯一入口**：它稀缺且被抢得快。可复制的做法是固定参加例会、读 Notes、认领子项目里公开说明的缺口，让「有需要时被人想起」成为你的机会来源。
- **技能是分化的**：tech lead 需要技术判断与自动化能力，social media lead 需要表达与传播能力，Mentoring 需要项目管理能力。选子项目前先看自己愿意练哪一类。
- **可持续性是这一版访谈的暗线**：maintainer 接班、mentoring cohort、自动移除不活跃成员权限，三件事指向同一个目标——让项目的关键角色不依赖某个人是否还在。
- 一句话：SIG ContribEx 的产出是**让贡献这件事本身变得可预期**，而这正是大型开源项目最难自动化的部分。
