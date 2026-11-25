# Flipkart 与 LitmusChaos 在 KubeCon + CloudNativeCon India 2026：一次回顾

> 原文标题：Flipkart and LitmusChaos at KubeCon + CloudNativeCon India 2026: A recap
> 原文链接：https://www.cncf.io/blog/2026/07/17/flipkart-and-litmuschaos-at-kubecon-cloudnativecon-india-2026-a-recap/
> 发布日期：2026-07-17

---

## 核心要点

- KubeCon + CloudNativeCon India 2026 于 6 月 18–19 日在孟买举行，LitmusChaos 拿到了主会场 keynote 席位与项目展台，是该项目迄今最重要的一次线下活动。
- Flipkart 凭借包含 LitmusChaos 的实践赢得 CNCF End User Case Study Contest India，正是这个奖项让 LitmusChaos 获得了与 Flipkart 同台 keynote 的机会。
- Flipkart 在生产规模上对 LitmusChaos 做了四处定制：介于 cluster 级与 namespace 级之间的混合多租户架构、基于 DaemonSet 的高可用注入模型、支持动态选目标与上下文串联的 Script Runner fault、以及面向非 Kubernetes 负载的混合 VM 混沌扩展。
- 两天展台共接待约 100–200 位访客，最集中的话题是 AI 推理负载的韧性测试、以及如何把混沌工程左移进 CI/CD。
- LitmusChaos 发布了 MCP（Model Context Protocol）集成，让工程师用自然语言就能学习和操作混沌工程；Canonical 与 Intertech 成为新的官方 adopters。

## 导读

这篇回顾回答的是「一个 CNCF 沙箱项目在区域 KubeCon 上到底能收获什么」。文章把现场拆成两块：主会场 keynote 讲的 Flipkart 生产实践，和展台前两天的高频问题。前者给出了四个具体到实现层面的定制点，后者则如实反映了一线团队当前的关注点正在从「怎么注入故障」转向「AI 工作负载怎么测韧性」和「怎么进流水线」。读完你能知道 LitmusChaos 在多租户与混合环境里的真实边界在哪，也能判断自己的团队该从哪个入口开始。

---

KubeCon + CloudNativeCon India 2026 于 6 月 18–19 日把云原生社区带到了孟买。对 LitmusChaos 来说，这不只是又一场会议，而是我们迄今为止最重要的活动之一。我们带走了主会场 keynote 的一个时段、一个始终有人排队的项目展台，以及一些会长期影响我们如何在这个社区（印度及其他地区）继续耕耘的对话。

## Flipkart 与 LitmusChaos：CNCF 最终用户案例研究竞赛与 keynote

对我们来说，整场活动的高光出现在任何一场 session 开始之前。Flipkart 凭借一段以 LitmusChaos 为主角的故事，被选为 [CNCF End User Case Study Contest India 的获胜者](https://www.cncf.io/announcements/2026/06/17/flipkart-wins-cncf-end-user-case-study-contest-for-kubernetes-and-chaos-engineering-scale/)。这份荣誉为我们在 KubeCon India 2026 主舞台赢得了与 Flipkart 同台 keynote 的时段。

这份认可反映的是 LitmusChaos 在真实规模下产生的实际影响。它讲的不只是项目本身，更是那些采用它、在它之上构建、并把经验回馈给社区的组织。Flipkart 的故事正是如此。

## Keynote：从「事后补救」到「日常实践」

**From Afterthought to Practice: How Flipkart Built a Multi-tenant Chaos Platform on LitmusChaos** *Aditya Sridasyam，Flipkart 软件开发工程师；Uma Mukkara，韧性测试负责人*

Flipkart 运行着数百个紧耦合的微服务，它们必须扛住 Big Billion Days 和节庆大促带来的那类流量。很长一段时间里，韧性都是团队在故障发生之后才去处理的事，而不是之前。为了改变这一点，Flipkart 的中央可靠性工程团队在 LitmusChaos 之上搭建了一套集中的混沌平台。

这场演讲之所以突出，是因为它足够具体。Aditya 逐一讲清了 Flipkart 为在自己的规模上运行 LitmusChaos 所做的四处定制：一套介于 cluster 级安装与 namespace 级安装之间的混合多租户架构；一套基于 DaemonSet 的混沌注入高可用模型；一个支持动态选择目标、并能串联上下文的 Script Runner fault；以及面向不在 Kubernetes 上运行的负载的混合 VM 混沌扩展。这些都是只有在 Flipkart 这样的规模上真跑过混沌工程，才会得出的生产级决策。

Uma Mukkara 补充了背景：这类贡献如何回流上游，并让更广泛的 LitmusChaos 社区受益。

要完整了解 Flipkart 的参考架构、平台设计以及可量化的效果数字，请阅读 [CNCF 的 Flipkart 案例研究](https://www.cncf.io/case-studies/flipkart/)。

> 💡 **译注**：这里的「混合多租户」之所以是刚需，是因为 LitmusChaos 的两种安装形态各有硬伤。cluster 级安装让 chaos operator 拥有跨 namespace 的权限，能创建注入用的 Pod、改网络、甚至动节点，但所有租户共用一套控制面，隔离靠约定而非机制；namespace 级安装隔离干净，代价是权限被限制在单个 namespace 内，节点级、网络级故障注入往往做不到。Flipkart 需要的中间态是：租户之间互不可见，但注入动作仍然具备足够权限——这只能靠一层自己的多租户抽象来实现，而不是改上游的安装模式。

## 项目展台的对话

我们在展区的项目展台接待了一百到两百位访客。对话从「第一次听说混沌工程」的入门介绍，一直延伸到关于架构与集成的深度技术讨论。下面是展台上出现频率最高的话题。

**AI 时代的韧性测试与可靠性：** AI 推理负载的脆弱方式与传统服务不同，展台上很大一部分对话都在讨论混沌工程如何嵌入这个新现实。

**ChaosHub：默认的故障库：** 我们向很多人介绍了 ChaosHub——LitmusChaos 的即用型故障库，覆盖 Kubernetes、Linux、AWS、GCP 等。对大多数人来说，这是他们第一次意识到开箱即用的东西有这么多。

**在 CI/CD 中自动化混沌：** 一个高频诉求是如何把混沌左移。我们讲了如何用 LitmusCTL、各语言 SDK 和 Terraform 把 LitmusChaos 接进流水线，而不要求团队推翻现有的交付流程。

**工具对比与生态定位：** 我们做了多次与其他混沌工程工具的横向对比，重点讲 LitmusChaos 适合落在哪个位置，以及为什么由 CNCF 背书、社区驱动的模式对长期采用很重要。

**自定义混沌与最佳实践：** 对于基础设施形态不在默认库覆盖范围内的团队，我们讨论了如何编写自定义实验，以及一个成熟的混沌工程实践在不同阶段分别长什么样。

**LitmusChaos MCP：** 我们介绍了 LitmusChaos MCP——一个 Model Context Protocol 集成，让工程师通过自然语言与混沌工程交互并学习它，从而降低刚起步团队的门槛。

**新的采用者：** 我们分享了 Canonical 与 Intertech 最近成为官方 adopters 的消息。同一天 keynote 舞台上 Flipkart 的故事，为「这个项目已具备生产可用性」这件事提供了有力佐证。

除了技术对话，我们还在展台做了一个 Chaos Bird 游戏——一个带排行榜的 Flappy Bird 变体，高分玩家可以赢得 LitmusChaos 周边。两天里我们还另外做了随机抽奖。参与度很高，排行榜让人反复回来挑战。

## 这场活动意味着什么

KubeCon + CloudNativeCon India 的受众主要是在印度本地构建和运行系统的实践者，他们在约束条件下工作，并且要面对规模。这里对 LitmusChaos 的兴趣是真实的、脚踏实地的，提的问题都很具体。这正是能让一个项目变得更好的那种社区互动。

分享 Flipkart 赢得 CNCF End User Case Study Contest 的故事，对这个项目、对印度云原生社区都是一个里程碑。我们感谢 Aditya 和 Flipkart 团队分享他们的工作，感谢 Uma 主持这场 session，也感谢 CNCF 与活动组织方创造了让这类认可得以发生的空间。

## 与 LitmusChaos 保持联系

如果 KubeCon + CloudNativeCon India 是你第一次接触 LitmusChaos，这里有几种深入了解的方式：

- 访问 [LitmusChaos 官网](https://litmuschaos.io/)，查看架构、用例与上手指南。
- 加入 Kubernetes Slack 的 **#litmus** 频道，提问、分享实验，或直接和维护者交流。
- 浏览 [ChaosHub](https://hub.litmuschaos.io/)，查看即用型故障库。
- 如果你想提交 issue、建议或 PR，请看[贡献指南](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md)。
- 订阅 [LitmusChaos YouTube 频道](https://www.youtube.com/@litmuschaos)，获取社区会议、demo 与教程。
- 在 X 上关注 [@LitmusChaos](https://x.com/LitmusChaos)、在 LinkedIn 上关注 [@litmuschaos](https://www.linkedin.com/company/litmuschaos)，获取项目动态。
- 在 [DEV.to](https://dev.to/litmus-chaos) 上写下你自己的 Litmus 使用经验，并打上 **#litmuschaos** 标签。

感谢每一位来到展台、参加 keynote、让 KubeCon + CloudNativeCon India 2026 成为 LitmusChaos 社区难忘时刻的人。

---

## 总结

- **区域 KubeCon 的价值在于具体的生产反馈，而不是曝光量。** 这场活动真正的产出是 Flipkart 那四处定制，以及展台上被反复问到的几个问题，它们直接指向项目下一步该补什么。
- **多租户与混合环境是 LitmusChaos 当前最大的适配成本。** cluster 级安装隔离不足、namespace 级安装权限不足，中间层只能由使用方自己搭；任何准备在多团队共享集群里推混沌工程的团队，都要先想清楚这一层。
- **混沌工程的关注点正在从「注入能力」转向「注入时机」。** 展台上最热的两个话题——AI 推理负载的韧性、以及左移进 CI/CD——说的都是「什么时候测」，而不是「能不能测」。
- **MCP 集成的意义是降低入门门槛，而不是替代流水线。** 自然语言入口适合探索与学习，真正的门禁仍然要落在 LitmusCTL、SDK 或 Terraform 这类可编排、可审计的路径上。
- **生态背书与生产案例互为放大器。** Canonical、Intertech 的加入和 Flipkart 的案例研究被放在同一场活动里讲，效果远好于单独宣布其中任何一个。

一句话概括：一个沙箱项目在区域大会上的收获，取决于它能否拿出别人生产环境里的具体数字和具体坑。
