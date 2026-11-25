# Metal3 在 KubeCon + CloudNativeCon Europe 2026：认识这个刚晋升 CNCF 孵化的裸金属项目

> 原文标题：Metal3 at KubeCon + CloudNativeCon Europe 2026: Meet the CNCF's Freshly Incubated Bare Metal Project
> 原文链接：https://www.cncf.io/blog/2026/03/23/metal3-at-kubecon-cloudnativecon-europe-2026-meet-the-cncfs-freshly-incubated-bare-metal-project/
> 发布日期：2026-03-23
> 原文作者：Adam Rozman（Metal3 维护者）

---

## 核心要点

- Metal3（读作「metal cubed」）在 2026 年成为 CNCF 最新的孵化项目之一，定位是自托管 Kubernetes 云中基础设施管理的基础层。
- 本届 KubeCon + CloudNativeCon Europe 是 Metal3 历年来议程最密集的一次：一场 lightning talk 加两场深度演讲。
- Lightning talk 在 3 月 23 日（周一），由社区汇报项目状态、毕业路线图与最新进展。
- 两场深度演讲分别讲治理与流程（从 Sandbox 到 Incubation 的路径）、以及 Sylva 项目作为实际采用案例。
- 展区 kiosk 位于 Solutions Showcase 的 P-21B，开放时间为 3 月 24 日（周二）至 3 月 26 日（周四）上午。

## 导读

裸金属这件事长期以来是个「反向的云原生问题」：上层一切都可以用声明式 API 描述，唯独把机器从上电、装系统、配网络到最终交给 Kubernetes 这一段，往往还靠人工脚本和带外管理口。Metal3 的思路是把这段也纳入 Kubernetes 的资源模型——机器变成 CRD，供给变成控制器循环。这篇文章不是技术深潜，而是一份参会指南：项目刚进 CNCF 孵化，作者想借欧洲站的机会把治理方式、真实采用案例和社区入口一次性摆出来。如果你在自建机房、边缘站点或电信环境里跑 Kubernetes，值得关注它接下来怎么讲「毕业」。

---

[Metal3](https://metal3.io/)（读作「metal cubed」）以 CNCF 最新孵化项目之一的身份进入 2026 年。作为自托管 Kubernetes 云中基础设施管理的基础层，Metal3 及其「stack」为云服务商、以 AI 为中心的分布式系统、边缘云部署和电信基础设施提供了关键方案。考虑到全球范围内对算力基础设施投入的持续增长，Metal3 正在解决现代 IT 行业越来越多的现实问题。

从一开始，Metal3 就设定了一个有雄心的目标：成为更广泛的云原生生态中 Kubernetes 裸金属集群管理的主要工具。要做到这一点，真实世界的反馈不可或缺，社区也始终致力于提升项目的可见度与采用率。Metal3 处在自动化裸金属生命周期管理的前沿，社区也希望帮助其他人达到同样的成功水平。

如果你要参会，[KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 是深入了解 Metal3、提问、并与维护者和社区成员建立联系的最佳时机。今年的会议将是 Metal3 有史以来最活跃的一次，对任何想了解这个项目的人来说，演讲与接触点的数量都创下纪录。

> 💡 **译注**：理解 Metal3 的定位，关键是分清它跟 Cluster API 的分工。Cluster API 负责「用 Kubernetes 的方式管理 Kubernetes 集群」，但它默认假设机器已经存在、并能通过某种 provider 拿到。Metal3 补的正是这个前提——它用 BareMetalHost 这类 CRD 表示一台物理机，从 BMC（基板管理控制器）上电、虚拟介质挂载 ISO、装机、写盘，直到把机器变成可被 Cluster API 领用的对象。所以文中称它为「基础层」，说的是它在栈里的位置：不是替代 Cluster API，而是给它提供裸金属供给能力。

### KubeCon + CloudNativeCon Europe 上密集的 Metal3 阵容

Metal3 在本次会议上安排了密集的参与，为与会者提供多种与项目互动的机会。快速了解的话，lightning talk 里会给出简明的项目状态更新。想更深入参与的人，则有两场深度演讲，分别聚焦项目的治理与通往 CNCF 孵化的路径、以及来自 Sylva 项目的真实采用案例。此外，你还可以在 Solutions Showcase 展区的 Metal3 kiosk 与维护者和社区成员当面交流、提问，或在走廊里继续对话。

#### *Lightning talk*

本周的第一场活动是一场 [lightning talk](https://sched.co/2EFwp)，安排在**3 月 23 日（周一）**。按 Metal3 一贯的风格，社区会给出项目的快速状态汇报，重点讲面向毕业（graduation）及更远未来的计划，以及路线图上的重大进展。

如果你是 Metal3 新手，这场是最合适的入口：它短、聚焦，能给你一个「现在进展到哪了」的全景，再去深入看细节。

### 两场深度演讲：治理与采用

除了 lightning talk，社区成员还将带来**另外两场深度演讲**，分别围绕 Metal3 的治理与采用。

#### *1)* [*Metal3.io 通往 CNCF 孵化的路径：治理、流程与社区*](https://sched.co/2CW7E)

由 Metal3 维护者主讲，这场演讲从治理、流程与社区建设的角度，讲 Metal3 从 CNCF Sandbox 走到 Incubation 的历程。

如果你关心下面这些，别错过：

- Metal3 作为一个开源项目是如何运转的
- 在孵化就绪的过程中，哪些东西变了（或者说成熟了）
- 决策如何做出、贡献如何流动

#### *2)* [*超越云：用 Metal3.io 以 Kubernetes 的方式管理裸金属——Sylva 项目作为用例*](https://sched.co/2EF5z)

这场演讲从采用者的视角切入 Metal3。主讲人会解释一个电信项目的运维现实与实际用例，以及 Metal3 在其中的角色。

如果你在意下面这些，不要错过：

- 实际采用 Metal3 是什么样子
- Kubernetes 原生裸金属生命周期管理的价值主张
- 电信项目中真实使用得来的经验与模式

#### *参观 Metal3 kiosk*

你也可以在 **Solutions Showcase 展区的 Metal3 kiosk P-21B** 与维护者和社区成员见面，时间是**3 月 24 日（周二）到 3 月 26 日（周四）上午**。这是直接接触项目构建者与运营者的好机会。无论你是想问实现层面的技术问题、在生产中运行 Metal3 的运维问题、关于 CNCF 历程的治理问题，还是单纯对项目未来好奇，kiosk 都是最快拿到答案与背景的途径之一。

### 加入对话

无论你参加 KubeCon + CloudNativeCon Europe 是为了学习、评估、贡献，还是比较不同的裸金属 Kubernetes 生命周期管理方案，这场活动都将成为 Metal3 的一个关键时刻。

来 kiosk 转转，听一场 lightning talk，再参加一场（或者两场都参加）更长的演讲。

社区非常期待见到用户和贡献者，一起讨论裸金属 Kubernetes 的未来。我们欢迎新的贡献者与采用者加入这个持续成长的社区，也邀请所有在做裸金属 Kubernetes 的人分享自己的用例与反馈。无论你已经在生产环境运行 Metal3，还是刚刚开始探索，社区都欢迎你以采用者、运维者或贡献者的身份提出意见。想了解如何参与，见：<https://metal3.io/contribute.html>。

### 会议上见！

---

## 总结

- **这是参会指南，不是技术文章**：真正的信息量集中在三场演讲的定位上——lightning talk 讲状态与路线图，两场深度演讲分别讲「项目怎么被治理」和「别人怎么用它」。
- **进孵化之后，叙事重心转向治理**：Sylva 案例之外，专门留一场讲从 Sandbox 到 Incubation 的流程与决策机制，说明 CNCF 对孵化阶段的期待是可持续的项目运作能力，而不只是代码可用。
- **采用者的视角被单独拎出来讲**：电信项目对裸金属生命周期的要求（规模、可重复、可审计）跟普通自建机房差异很大，Sylva 的实践比维护者自述更能回答「值不值得用」。
- **kiosk 的时间窗要注意**：P-21B 从 3 月 24 日开到 3 月 26 日上午，周四下午就收摊了，冲着当面提问去的别排到最后一天下午。
- **想参与的最短路径**：仓库在 metal3.io，贡献入口是 contribute.html；对裸金属 Kubernetes 有兴趣的，先带着自己的机器供给流程去看那两场演讲，收获会比听状态汇报大。
- 一句话概括：Metal3 把自己定位成「让物理机也走 Kubernetes 声明式 API」的那一层，而这次会议的议程恰好覆盖了它从治理到落地的完整链路。
