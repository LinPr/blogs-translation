# DevOps、SRE、平台工程：三者的差别可能比你想的小

> 原文标题：DevOps vs. SRE vs. Platform Engineering? The gaps might be smaller than you think
> 原文链接：https://www.cncf.io/blog/2022/07/01/devops-vs-sre-vs-platform-engineering-the-gaps-might-be-smaller-than-you-think/
> 发布日期：2022-07-01
> 原文作者：Luca Galante

---

## 核心要点

- 三者不是互斥的岗位标签，而是同一条演化链上的三个阶段：DevOps 定文化、SRE 定可靠性度量、平台工程定交付界面。
- 「假 SRE」的典型症状：Ops 团队改名叫 SRE 但流程没变，结果变成部署守门员，错误预算两周就用光。
- 「影子运维」（shadow ops）是 DevOps 左移失败的产物：资深开发自己偷偷干运维，Infra 团队泡在工单里。
- 真正的解法是内部平台团队 + IDP（Internal Developer Platform），并且必须把平台当产品做——有产品经理、有用户调研、按反馈迭代。
- 平台沦为工单式「高级服务台」是最常见的失败模式：Thoughtworks Tech Radar 与 Team Topologies 都点名批评过。
- 收益是双向的：平台带来更高稳定性与更少配置漂移（SRE 的目标），同时真正实现 you build, you run it（DevOps 的目标）。

## 导读

这篇文章回答一个在社区里被反复争论的问题：平台工程到底是 DevOps 和 SRE 的替代品，还是同一件事换了个名字？作者（Humanitec 的 Luca Galante）从 2006 年 Werner Vogels 那句 "you build it, you run it" 讲起，指出 DevOps 与 SRE 之所以在很多组织里「看起来失败」，不是因为理念错了，而是因为认知负荷被云原生架构推高之后没人接住。读完你能得到一条清晰的因果链：复杂度上升 → 假 SRE / 影子运维 → 平台团队 + IDP → 产品思维，以及一组可以直接拿去自检平台团队的原则。

---

平台工程是街口那个新来的酷小孩，人人都想跟它做朋友。但很多人仍然搞不清这门新学科从哪儿来，也说不清它跟 DevOps、SRE 这些更成熟的实践到底差在哪。本文提供一些历史背景，并解释它们彼此之间是什么关系。

过去两年平台工程运动以惊人的速度升温，随之而来的既有兴奋，也有困惑：这个新领域该怎么定义，又该如何与更成熟的 SRE、DevOps 分类做比较。在 [Platform Engineering Slack](https://bit.ly/39z3ZRE) 里，我们看到大量新成员来自传统的 SRE 与 DevOps 岗位。有人想转行，有人觉得平台工程是能拿来谈涨薪的新热点，也有人困惑自己和现在这个岗位到底差在哪。

这篇博客希望给平台工程这个趋势一个概览，并尽量把几个名词的定义与差异讲清楚。这只是其中一种观点，欢迎你在 [Slack](https://bit.ly/39z3ZRE) 里补充、吐槽，或者干脆到 [PlatformCon](https://platformcon.com/) 上分享你自己的看法。

## DevOps 的演化

让我们从云时代的开端讲起：2006 年，Amazon 的 CTO Werner Vogels 在台上喊出那句著名的 "you build it, you run it"。一个新的 DevOps 时代与 AWS 一起被开启，开发与运维的融合看起来就是那个美丽新世界。DevOps 的圣经级著作 [Accelerate](https://itrevolution.com/book/accelerate/) 提出了四个关键 DevOps 指标（前置时间、部署频率、变更失败率、平均恢复时间 MTTR），此后成为行业金标准。领先的工程组织借这套新哲学比以往更快、更好地开发、交付与发布软件。有些团队已经能一天部署上百甚至上千次，以「把软件扔过墙」的年代无法想象的速度向客户交付价值。

听起来很棒，对吧？确实很棒——但只对少数幸运儿成立。

（数据来源：[2020 State of DevOps Report by Puppet](https://puppet.com/resources/report/2020-state-of-devops-report)）

尽管许多组织在 DevOps 之路上确有进展，但 Puppet 的 State of DevOps Report、以及 Humanitec 的基准研究都表明：太多团队仍卡在中段，跨不过 Humanitec 所说的那道「DevOps 眼泪山」（DevOps Mountain of Tears）。

（DevOps 眼泪山：受访者的 DevOps 得分分布，0–100。数据来源：[DevOps Benchmarking Study 2021](https://humanitec.com/whitepapers/2021-devops-setups-benchmarking-report)）

这些组织为什么卡住？为什么进不了 DevOps 的美丽新世界？原因当然可以有很多。但我们在各类行业研究、以及[平台工程社区](https://join.slack.com/t/platformengin-b0m7058/shared_invite/zt-166nqvwwm-xfGjCSH0Dq3x1Bl~kyVANA)里反复看到的同一个主题是：大多数团队被自己那套崭新的云原生设施的复杂度压垮了。团队踏上云之旅时常常以为，跑在 Kubernetes 上的微服务架构能解决所有问题。

（数据来源：Daniel Bryant @ PlatformCon 2022）

现实通常很不一样。过去十年里，开发者的认知负荷持续上升；而多数情况下这类迁移被严重低估，最后落成一个极难维护的架构，团队也并没有凑齐用好这套全新基础设施所需的技能。简单地「左移」，然后告诉开发者「现在你们做 DevOps 了」，是一份灾难配方——常见的结果是资深开发者自己偷偷做起了「影子运维」（shadow ops），而真正的 Infra 或 Ops 团队则被工单彻底淹没。

下图是这条因果链的完整走向——复杂度从哪里来、在哪个环节断掉、以及平台团队为什么被当作解法：

{{< figure src="/images/posts/cncf/229-devops-vs-sre-vs-platform-engineering-the-gaps-might-be-smaller-than-you-think/01-causal-chain.svg" caption="认知负荷上升后，DevOps 左移与 SRE 在实践中常常落成影子运维与假 SRE；内部平台团队把复杂度收进 IDP，才能同时满足「更高稳定性」和「you build, you run it」。" >}}

## 假 SRE

SRE 的故事与之相似。这个概念由 Google [确立并推广](https://sre.google/books/)，被当作所有工程组织都该追求的梦想文化推销给许多人——这本身没什么可反对的。[SLO](https://platformengineering.org/talks-library/observability-and-measuring-slos) 与错误预算都是很好的指标，没有什么比一个 99.9% 可用率的可靠生产环境更有价值。

> 🔮 假 SRE 的广泛流行，将对各类组织和 IT 行业的声誉造成灾难，倒退回十年的良好实践将被抵消。  
> 不过，它会让一些不守规矩的 IT 外包公司赚到钱。💸 [#SRE](https://twitter.com/hashtag/SRE) [#fakeSRE](https://twitter.com/hashtag/fakeSRE)—— Matthew Skelton (@matthewpskelton) [2021 年 8 月 26 日](https://twitter.com/matthewpskelton/status/1430849132801974276)

但现实往往有点不一样。如果你的季度错误预算在两周内就花光了怎么办？如果你的 SRE 因为计划外的夜班太多，长期超负荷、濒临倦怠怎么办？这时 SRE 可能变成一个相当保守的职能，你的 SRE 团队在批准任何新部署之前都要反复掂量。

与 Google 不同，大多数组织里的 SRE 并没有余力去持续思考「如何让开发者自助」「如何改进架构与基础设施工具链」，同时还要搭起可观测性与链路追踪。多数 SRE 团队只是在努力活下去。

这经常导致一种非常保守的心态。许多 SRE——有充分理由地——把自己看作阻止下一场灾难的守门人。

（数据来源：[DevOps Topologies](https://web.devopstopologies.com/#anti-type-h)）

我们看到很多团队努力照搬精英工程组织的最佳实践，却没有考虑各自环境、尤其是资源上的关键差异。[DevOps Topologies](https://web.devopstopologies.com/#anti-type-h) 里的这段话把这个反模式说得很透：

> "Ops 工程师现在可以自称 SRE 了，除此之外几乎什么都没变。开发依然把只做到「功能完整」的软件扔过墙给 SRE。软件可运维性依旧糟糕，因为开发离真正运行自己构建的软件并没有更近一步，而 SRE 也依旧没有时间去和开发一起解决出现的问题。"

> 💡 **译注**：为什么「改名」会反向恶化？因为 SRE 的核心机制是错误预算——它是开发与运维之间一份**可被量化的协议**：预算没用完，发布继续；用完，发布暂停。这套机制只有在 SRE 同时拥有「叫停权」与「改进权」时才成立。资源不足的组织只继承了叫停权（因为它最省事），却没有余力去做自动化与自助平台，于是错误预算从「杠杆」退化成「闸门」，组织整体的交付速度比没有 SRE 时更慢。

## 平台团队来救场

那么怎么避开这些反模式？你猜到了：建立一个[内部平台团队](https://humanitec.com/blog/internal-platform-teams-what-are-they-and-do-you-need-one)，其主要目标是构建一个内部开发者平台，即 IDP。[Team Topologies](https://teamtopologies.com/) 这本书已成为这方面的标准参考，它清楚地说明：把工程组织设计成拥有专职平台团队、并让该团队把 IDP 作为产品交付给客户（也就是开发者），是克服假 SRE 与影子运维这两种反模式的最佳方式。

Puppet 2020 与 2021 两年的 State of DevOps 报告中的研究与数据也支持这一点：工程组织绩效的提升，与内部平台的使用之间存在强相关性。

（数据来源：[2020 State of DevOps Report by Puppet](https://puppet.com/resources/report/2020-state-of-devops-report)）

## 平台工程的核心：产品思维

这一点，多数平台工具（比如 control plane）厂商通常不会告诉你。他们希望你相信用了他们的产品就能解决所有问题："太好了，我不用为这事招产品经理，直接外包给这个工具就行！"

但这极不可能奏效。一个能用的内部开发者平台必须由内部平台团队拥有，该团队把它当产品来做，并基于工程组织其他部分的反馈持续迭代。想深入了解，可以看 Manuel Pais（Team Topologies 合著者）在 PlatformCon 2022 上关于「把平台当产品」的演讲。

在组建平台工程团队时确保贯彻产品思维，是长期成功的关键。你绝对不希望你的平台团队变成一个「高级服务台」，整天忙着追一堆支持类工单。

Thoughtworks Tech Radar 在专门的一节里把这一点讲得很清楚：

> "用产品思维的方法可以帮助你厘清，每个内部平台依据其客户的不同应该提供什么。把平台团队放在工单系统身后、变成老派运维孤岛的公司，会遭遇同样的优先级错位问题：反馈与响应缓慢、资源分配争抢，以及孤岛带来的其他众所周知的问题。我们也看到了一些新的工具与集成模式出现，让团队和技术的切分都更有效。"

这也意味着你的平台团队应当建立专职的产品管理职能。你应当把这个团队当作一个完整的产研团队，而不只是一个换了时髦名字的新运维混合体。

以下是我们从一些成功建立平台文化的顶级工程组织中收集到的几条指导原则：

- 为速度优化，而不是为成本优化（[Courtney Kissler](https://platformengineering.org/talks-library/internal-platform-enterprise-courtney-kissler)）
- 为更好的开发者体验、以及降低认知负荷而优化
- 对「什么才算好的开发者体验」做真正的用户调研；否则你会[变成这样](https://www.reddit.com/r/sre/comments/stuekd/weve_spent_months_building_this_platform_devs/)
- 在认知负荷的取舍上找到良好平衡，为你的团队找到合适的抽象程度（见 [Humanitec 的 DevOps Benchmarking Study 2021](https://humanitec.com/whitepapers/2021-devops-setups-benchmarking-report)）
- 提供「黄金路径」（golden paths），而不是笼子
- 在内部为你的平台做布道。像对待任何其他产品那样去培训与引导用户。想要更多灵感，可以看 Galo Navarro 最近的演讲《给平台工程师的推销技巧》。

目标始终应该是构建一个[内部开发者平台](https://internaldeveloperplatform.org/)，服务你的内部客户——工程师。理想的结果是更高的稳定性与更少的配置漂移（SRE，你做到了！），同时真正建立起 you build, you run it 的文化（DevOps，耶！）。

如果你能执行到位，这真的很令人兴奋。[平台工程社区](https://join.slack.com/t/platformengin-b0m7058/shared_invite/zt-166nqvwwm-xfGjCSH0Dq3x1Bl~kyVANA)里围绕这些话题的讨论与帖子在持续增长。我前几天刚和一位平台产品经理聊过，他对此相当热情。用他的话说，他「终于找到了一个在构建平台时共享这套产品思维的圈子和社区。其他 SRE 或传统 DevOps 社区往往关注面窄得多」。

我尤其为社区最近的举措感到兴奋——今年 6 月初举办的首届 [PlatformCon](https://platformcon.com/)。看到 6000 多名平台实践者、DevOps 与 SRE 同行、产品经理与演讲者以及彼此之间互动，感觉非常好。我们有 70 多位演讲者，其中包括 Gregor Hohpe（《Cloud Strategy》作者）、Nicki Watt（OpenCredo）和 Nigel Kersten（Puppet）这样的思想领袖。我们也看到了来自 Netflix 团队、nesto、Frontside 等的一批真实落地案例（仅举几例）。我们迫不及待想看到 PlatformCon23！

---

## 总结

- **它们不是三选一，而是三层叠加**：DevOps 提供文化与度量（四个关键指标），SRE 提供可靠性的量化契约（SLO/错误预算），平台工程提供承载这两者的交付界面（IDP）。
- **失败的根源是认知负荷，不是理念**：微服务 + Kubernetes 把复杂度从应用搬到了开发者的脑子里；只喊「左移」而不降低负荷，就会产出影子运维与假 SRE。
- **两个可观测的失败信号**：错误预算在季度初就耗尽、SRE 变成纯粹的发版守门人；以及资深开发私下做运维、Infra 团队被工单淹没。
- **平台团队必须当产品团队运营**：要有产品经理、要做用户调研、要按反馈迭代；判断是否跑偏的标准是「它有没有退化成工单队列」。
- **适用边界**：如果你构建并部署的是单体应用且不打算改变，或者承担不起新架构与新技能的学习成本，Kubernetes 式平台化不会带来收益——这是原文在结尾处给平台工程的同一条前提。
- **收益要双向验收**：既要看到稳定性提升、配置漂移减少（SRE 视角），也要看到开发者自助率上升、发布不再依赖守门人（DevOps 视角）。只变一半，说明平台还没做成产品。
