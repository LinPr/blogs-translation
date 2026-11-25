# Kyverno 在 ContribFest：社区、协作，以及开源的现场力

> 原文标题：Kyverno at ContribFest: Community, collaboration, and the power of open source in action
> 原文链接：https://www.cncf.io/blog/2025/12/23/kyverno-at-contribfest-community-collaboration-and-the-power-of-open-source-in-action/
> 发布日期：2025-12-23
> 原文作者：Cortney Nickerson（CNCF Ambassador，Nirmata 社区负责人）

---

## 核心要点

- 在亚特兰大举行的 KubeCon + CloudNativeCon North America 上，Kyverno 的 ContribFest 专场吸引了 60 多名参与者，是该项目历次 ContribFest 中规模较大的一次。
- 参与者被按经验分成三组：Policy as Code 入门、CI/CD 集成（含 GitHub Actions）、以及复杂环境下的高级 mutation/generation 与规模化性能。
- 分组的价值在于「同水平交流」：新手获得信心，老用户获得回馈渠道，maintainer 直接拿到真实环境反馈。
- Kyverno 已提交在明年春天阿姆斯特丹的 KubeCon Europe 再办一场 ContribFest。
- 作者的论点是可持续性：maintainer 能持续出现在这类活动上，靠的不是热情，而是 Nirmata 等公司在商业上为开源投入的人力与时间。

## 导读

这是一篇 KubeCon 现场的活动记录，回答的是「ContribFest 到底是什么、值不值得去」。作者先解释这个常被忽略的环节为什么重要，再复盘 Kyverno 亚特兰大专场：开场讲项目治理与协作方式，然后按经验把 60 多人分成三组各自深入，最后十分钟各组回述收获。文章没有技术细节，但给出一条可复用的活动设计思路——先给共同基础，再按水平分流，最后让老用户反向带新人。

---

几周前，在亚特兰大举行的 KubeCon + CloudNativeCon North America 上，[Kyverno](https://kyverno.io/) 社区有机会参与 **ContribFest**——云原生生态里最有活力、最由社区驱动的活动之一。虽然 ContribFest 的场次会列在官方议程上，但社区里很多人仍然不知道这类活动存在，更不知道它对**建立联系、学习，以及真正「在开源里找到自己的位置」**有多大帮助。Kyverno 长期在 KubeCon 上举办 ContribFest，我们在亚特兰大的这一场堪称经典：**60 多名参与者**加入了进来。

ContribFest 是 [CNCF](https://www.cncf.io/) 支持的众多活动之一，它体现了开源真正特别的地方：共同学习、跨公司协作，以及为处于云原生旅程任何阶段的人提供一条友好的入口。作为项目，Kyverno 非常认同这类项目，不仅因为它们能帮助单个项目成长，更因为它们会强化整个云原生生态。

### 为什么 ContribFest 对开源重要

当背景、目标和经验水平各不相同的人聚在一起时，开源才会繁荣。ContribFest 创造的环境恰好适合这件事发生，既包容又非常务实。

在 **Kyverno ContribFest** 上，我们迎来了范围很广的参与者，包括：

- **刚接触开源的人**，想了解项目内部是怎么运转的，并学习如何为社区做贡献
- **正在探索 Policy as Code 的实践者**，在评估 Kyverno 是否适合未来采用
- **现有终端用户**，想打磨自己已有的实现，并学习更高级的方式来深化和优化他们的部署
- **长期社区成员和深度采用者**，正在构建复杂的生产级工作流，很兴奋能参与路线图讨论，并与其他社区成员交流协作和学习机会

这样一群人聚在一起，结果总是相同的：一段让所有参与者都有收获的经历！新人获得信心，有经验的用户加深理解并找到回馈的方式，而 maintainer 离开时看到自己的工作被认可、被重视，并从真实环境和终端用户那里获得宝贵反馈，带着继续成长和创新的新能量回去。

## **讲述 Kyverno 的故事**

我们用一段简短的项目概览开场，确保无论背景如何，每个人都有共同的基础。我们介绍了：

- [Kyverno maintainer 团队](https://github.com/kyverno/kyverno/blob/2e0189e94f7af9d43e8d908ee16b63c9ab982ab1/MAINTAINERS.md#L3)以及我们如何协作
- [项目如何组织](https://github.com/kyverno#projects)、如何[治理](https://github.com/kyverno/community/blob/main/GOVERNANCE.md)
- [代码仓库](https://github.com/kyverno/kyverno)在哪里，代码库如何组织
- 除了写代码之外，还有很多种[贡献](https://github.com/kyverno/kyverno/blob/main/CONTRIBUTING.md)方式
- 如何联系 [Kyverno 社区](https://kyverno.io/community/)并参与讨论

这样的铺垫有助于把开源「去神秘化」，尤其是对许多参会者来说，这是他们第一次看到 CNCF 项目「内部」究竟在发生什么。

### 三个小组，三条路径

开场之后，我们按经验水平和使用场景把会场分成三个聚焦的讨论小组。

#### Policy as Code 入门

这一组探讨 Policy as Code 与采用 Kyverno 的基础。话题包括[策略的基本概念](https://kyverno.io/docs/introduction/#about-kyverno)、常见的早期[使用场景](https://kyverno.io/docs/policy-types/)与[快速上手](https://kyverno.io/docs/introduction/quick-start/)的最佳实践及[策略](https://kyverno.io/docs/policy-types/)，以及第一次在组织内部引入 Kyverno 大致是什么样子。

#### 中级场景与 CI/CD 集成

这一组聚焦如何把 Kyverno 投入运营，讨论了把[策略整合](https://kyverno.io/docs/applying-policies/)进 [GitHub Actions](https://kyverno.io/docs/testing-policies/#github-actions)、在 CI/CD 工作流中使用 Kyverno，以及提升[交付流水线](https://kyverno.io/docs/applying-policies/#in-pipelines)中的自动化程度与合规性。

#### 高级与长期采用者

最后一组代表运行着复杂环境的[有经验用户](https://github.com/kyverno/kyverno/blob/main/ADOPTERS.md)。他们讨论了[高级的 mutation 与 generation](https://kyverno.io/docs/policy-types/cel-libraries/)、规模化下的性能，以及扩展既有 Kyverno 部署以满足更广泛治理需求的策略。

### 一起学习，跨越经验水平

在会议最后 10 分钟，每组回述自己学到的东西和面临的挑战。最令人欣慰的时刻之一，是看到长期使用 Kyverno 的用户主动指导新人，分享踩过的坑、真实世界的陷阱和最佳实践。

这些连接不会在会议结束时中断。很多参与者离开时带着新的联系人、新的 Slack 讨论串、以及新的关系，它们会在 KubeCon 结束很久之后继续提供支持。

这正是 ContribFest——以及更广泛地说其他 CNCF 社区活动——如此重要的原因。它们围绕共同的技术挑战建立起持久的人际连接，同时向整个终端用户社区推广并教会他们：如何、以及为什么要回馈那些给了他们如此之多的开源项目。

> 💡 **译注**：ContribFest 与普通的「项目分享」不同，它的设计是「现场产出贡献」。常见形式是 maintainer 提前准备好一批标了 `good first issue` 的任务、把开发环境跑起来，参与者在两三小时内真的提交 PR 并当场 review 合并。所以它的价值不在听讲，而在把「第一次 PR」这个心理门槛在有人陪跑的情况下跨过去——这也是文中反复强调「新人不只是听，而是参与」的原因。

### 社区、可持续性，以及支持型组织的角色

开源社区不能只靠热情繁荣，它们也依赖可持续的支持。maintainer、contributor 和社区领袖能够持续出现在 ContribFest 这类活动上，靠的不只是 CNCF 和 Linux 基金会这样的基金会，也靠那些把开源视为自身业务与使命一部分、愿意投入的组织。

Kyverno 得到了包括 Nirmata 在内的多家组织支持，这些组织通过让工程师和 maintainer 投入时间与专业能力来投资开源。整个 CNCF 全景图也是如此：数十家公司贡献的不只是代码，还有人、基础设施、赞助和社区领导力。

这种模式——厂商支持的项目在厂商中立（vendor-neutral）的开源环境中运作——正是让 CNCF 这样的生态能够大规模繁荣的原因。

### 展望欧洲

亚特兰大 ContribFest 的成功再次印证了我们屡见不鲜的事实：当人们被给予一个友好的空间去学习和协作时，他们会来！

在 Kyverno，我们已经提交了申请，希望在**今年春天阿姆斯特丹的 KubeCon Europe** 上再办一场 Kyverno ContribFest，并期待看到欧洲云原生社区更多人的参与。

对 Kyverno 以及许多其他项目来说，ContribFest 不是边角活动，它是我们可持续成长、向用户社区学习、迎接下一代贡献者和采用者的核心方式。

感谢每一位在亚特兰大加入我们、分享故事、提出问题、让这场活动如此成功的人。我们希望在欧洲继续这场对话！

## 总结

- **ContribFest 的产出是「第一次 PR」，不是「听完一场分享」**。判断它是否成功，看当场提交了多少 PR、多少新人留下了联系方式，而不是到场人数。
- **按经验分三组是这类活动的关键设计**。同水平的人敢提问，跨水平的混合讨论往往退化成 maintainer 单方面答疑；分完之后再在最后十分钟合流回述，兼顾深度与横向交流。
- **60 多人的规模已经接近这类工作坊的上限**。再大就需要按任务再切分，否则 maintainer 的 review 带宽会成为瓶颈。
- **可持续性依赖商业投入**。maintainer 能飞过去、能腾出时间准备 issue，背后是 Nirmata 这类公司的资源安排；「厂商中立 + 厂商支持」并不矛盾，前提是治理文档把决策权留在社区。
- **对想复制的项目**：门槛其实只有三样——一批标注好的入门 issue、一条能跑通的环境说明、以及愿意在现场 review 的 maintainer。
