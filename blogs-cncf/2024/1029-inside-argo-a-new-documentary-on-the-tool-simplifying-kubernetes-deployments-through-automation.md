# 走进 Argo：一部关于「用自动化简化 Kubernetes 部署」的纪录片

> 原文标题：Inside Argo: a new documentary on the tool simplifying Kubernetes deployments through automation
> 原文链接：https://www.cncf.io/blog/2024/11/14/inside-argo-a-new-documentary-on-the-tool-simplifying-kubernetes-deployments-through-automation/
> 发布日期：2024-11-14

---

## 核心要点

- CNCF 与 Speakeasy Productions 联合出品的纪录片《Inside Argo: Automating the Future》于 **2024 年 11 月 14 日**在盐湖城 KubeCon + CloudNativeCon 北美站首映。
- Argo 从**单一 workflow 引擎**成长为包含 **Workflows、CD、Rollouts、Events 四件工具**的项目族，四者可以独立使用，组合起来才能大规模创建与运维复杂应用。
- Argo 于 **2020 年**进入 CNCF 孵化器，**2022 年**毕业；毕业时生产环境使用量增长 **250%**，终端用户组织超过 **350 家**，包括 Adobe、Capital One、CERN、Intuit、Ticketmaster。
- 在 CNCF 2024 年中项目活跃度排名中，Argo 位列 **CNCF 项目前 3**、**Linux Foundation 项目前 5**。
- 影片受访者来自 Akuity、CNCF、Codefresh by Octopus Deploy、Intuit 与 Red Hat，覆盖创作者、维护者与社区成员。

## 导读

这是一篇纪录片发布公告，但也是一份 Argo 项目简史：它从哪里来、四个子项目各自解决什么、以及它凭什么在两年内完成从孵化到毕业再到「最活跃项目之一」的过程。文中引用了 Intuit、Akuity、Codefresh、Red Hat 与 CNCF 几方核心人物的原话，可以当作理解 Argo 定位的一手材料。如果只想知道结论：Argo 早已不只是 GitOps 工具，而是一套围绕 Kubernetes 的资源编排与交付工具族。

---

GitOps 为稳定、可靠、可预测的云原生基础设施与工作流提供了一条路径。过去几年，GitOps 与 Argo 相伴成长——Argo CD 已成为在 Kubernetes 环境中整合与扩展 GitOps 的可靠方案。

不过，Argo 远不止是一个 GitOps 项目——所以我们很高兴分享这部新纪录片：[《Inside Argo: Automating the Future》](https://youtu.be/ox3Gx3eCTCs)。

这部影片由 CNCF 与 [Speakeasy Productions](https://speakeasyproductions.film) 制作，带观众走进一个开创性开源项目的历程——它重塑了 Kubernetes 的工作方式；影片还揭示了 Argo 如何从一个 workflow 引擎，成长为简化并自动化 Kubernetes 部署的强大工具集合：Argo Workflows、Argo CD、Argo Rollouts 与 Argo Events。

> 「创建 Argo 的旅程，与云原生社区的韧性和灵感同频。」Intuit 产品研发高级副总裁、Argo 项目创建者 Pratik Wadher 说，「这次首映是在庆祝那些人，以及那些塑造了今天这个充满活力、多元的 Argo 社区的故事。」

> 「经过 8 年密集的产品开发，我们很兴奋能讲述 Argo 项目的完整故事——一部庆祝开源在改造 Kubernetes 应用部署上的创新、协作与影响力的纪录片。」Argo 项目创建者、Akuity CEO Hong Wang 说。

Argo 的工具套件中每一件都可以独立使用，但把它们组合起来，在规模化地创建与运维复杂应用时收益很大。Argo Workflows 让复杂并行工作流可以作为 Kubernetes 资源来创建，用于 CI/CD 流水线与机器学习工作流等场景。Argo Events 为 Kubernetes 资源提供基于事件依赖的声明式管理。Argo CD 与 Argo Rollouts 帮助工程师采纳并使用 Kubernetes，同时让 GitOps 最佳实践更容易落地。

> 「开源的奇妙之处在于，你可以成为某个如此有影响力、如此重要的事物的一部分。」Argo 项目维护者、Codefresh 联合创始人兼首席开源官 Dan Garfield 说，「Argo 已经超出了我最大胆的想象，它正在驱动世界，而且还在加速。参与这个故事的时间窗口仍然敞开——来贡献、来分享你的成功、来提问、来指出 bug，帮我们一起构建未来。」

> 「多年来我们亲眼见证了 Argo 项目的势头，以及它如何成长为 GitOps 的前沿，让团队能够敏捷、自信地管理基础设施与应用部署。」Red Hat 产品管理高级经理 Siamak Sadeghianfar 说，「我们很高兴分享这个项目的故事，也期待继续支持并贡献于这个项目，因为它是 Red Hat OpenShift 的关键组件。」

自 2020 年加入 CNCF 孵化器以来，Argo 已成为 CNCF 最活跃的项目之一。到 2022 年毕业时，Argo 在生产工作负载中的使用量增长了 250%，终端用户组织超过 350 家，如 Adobe、Capital One、CERN、Intuit、Ticketmaster。在今年夏天我们最近一次对[项目活跃度](https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/)的观察中，Argo 位列 CNCF 项目前 3、Linux Foundation 项目前 5。

> 「Argo 从 CNCF 毕业，是云原生技术的一个重要里程碑，也巩固了它作为推动 GitOps 运动前进的关键工具的地位。」CNCF CTO Chris Aniszczyk 说，「Argo 已证明自己是管理复杂 Kubernetes 工作流的强大工具，我们很自豪能通过这部引人入胜的纪录片，与云原生社区分享它的成功故事。它健壮的社区、对安全的高标准以及广泛的行业采用，体现了它的成熟度与对全球组织的价值。」

影片中出镜的贡献者、维护者与社区成员来自 Akuity、CNCF、CodeFresh by Octopus Deploy、Intuit 与 Red Hat，他们讲述了 Argo 的起源，以及它如何成为现代云原生开发中最具变革性的项目之一。

影片于 11 月 14 日（周四）在盐湖城的 [KubeCon + CloudNativeCon 北美站](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/experiences/#inside-argo-a-documentary-film-world-premiere)首映。

> 💡 **译注**：为什么一部「宣传片」值得单独发一篇公告？因为 Argo 的四件工具常被误解为「GitOps 全家桶」，而它们其实是不同层面的东西：Workflows 管的是「一次要跑哪些步骤」（DAG 编排），Events 管的是「什么条件触发」，CD 管的是「集群最终状态应该是什么」，Rollouts 管的是「新版本怎么渐进放量」。把它们放在同一部片子里讲，本质是在传达一个心智模型——交付不是一个动作，而是编排、触发、同步、放量四个可独立替换的环节。

---

## 总结

- **Argo 的身份已经从「GitOps 工具」扩展为「Kubernetes 编排工具族」**，纪录片叙事的重点正是这条演化路径，而非单个功能的迭代。
- **四个子项目按关注点划分**：Workflows 负责步骤编排、Events 负责事件触发、CD 负责状态同步、Rollouts 负责渐进发布，可以只用其中一个，也可以串成完整交付链路。
- **项目成熟度有具体刻度**：2020 年入孵化器、2022 年毕业、生产用量增长 250%、350+ 终端用户组织、CNCF 活跃度前 3。
- **影片本身是社区资产**：受访者覆盖创建者、维护者与多家背后公司，适合作为向团队介绍 Argo 的入门材料。
- 一句话概括：这不是功能发布，而是一次「项目定位的正式陈述」——Argo 卖的不是某个工具，而是把 Kubernetes 交付拆成可组合的四个环节。
