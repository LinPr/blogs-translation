# Linkerd 的故事：服务网格背后的人 —— 纪录片将在 KubeCon + CloudNativeCon 北美 2026 首映

> 原文标题：The Linkerd Story: The People Behind The Service Mesh — A new documentary premieres at KubeCon + CloudNativeCon North America 2026
> 原文链接：https://www.cncf.io/blog/2026/11/02/the-linkerd-story-the-people-behind-the-service-mesh-a-new-documentary-premieres-at-kubecon-cloudnativecon-north-america-2026/
> 发布日期：2026-11-02

---

## 核心要点

- CNCF 与 Buoyant 联合出品的纪录片《The Linkerd Story: The People Behind The Service Mesh》将于 2026 年 11 月 9 日 18:30 MST 在盐湖城 Salt Palace 会议中心 151 室首映；Salt Palace 正是 KubeCon + CloudNativeCon 北美 2026 的会场。
- 影片追溯 Linkerd 的起点：Twitter 时代用于服务间通信的 Finagle 库，最终演化为第一个服务网格，并由此确立了 service mesh 这一品类。
- 技术线索包括转向以 Kubernetes 为中心、采用 Rust 编写轻量 sidecar proxy，以及"让复杂基础设施更易运维"这一持续主题。
- 叙事重心是社区：maintainer、ambassador 与终端用户的贡献，以及 Linkerd 成为 CNCF 毕业项目的治理历程。
- 案例片段之一是美国德州杂货零售商 H-E-B 在加速 curbside（到店自提）服务上线时使用 Linkerd 的经历。

## 导读

Linkerd 走到第十年，CNCF 与 Buoyant 用一部纪录片来讲述它。这支影片的主题不是新版本和能力清单，而是人：Twitter 早期基础设施的工程困境、Finagle 的启发、Rust proxy 的取舍、maintainer 与用户的长期投入。对正在评估或已在使用服务网格的团队，它提供的是一个少见的视角——一个品类是如何被一群人的判断和坚持塑造出来的。首映安排在 KubeCon + CloudNativeCon 北美 2026 会期，影片也把 Linkerd 十年间的技术选择与治理历程串成了一条线。

---

每一个开源项目都有自己的故事。代码背后是带着想法的人、需要克服的困难、必须做出的决定，以及一种共同的信念：一起构建，技术会更好。

今年 11 月，云原生计算基金会（CNCF）将与 Buoyant 合作，首映 **The Linkerd Story: The People Behind The Service Mesh**。这部新纪录片探讨云原生领域最具先驱意义的开源项目之一的起源、演进与社区。

从 Twitter 早期基础设施面临的工程挑战，到第一个服务网格的诞生，影片带观众走进 Linkerd 旅程的幕后，由参与塑造它的创建者、maintainer、贡献者和终端用户亲口讲述。

这部纪录片探讨的是技术之外的故事。它关乎人与人之间的关系、坚持，以及把想法变成被世界各地组织使用的开源项目的集体努力。

## 从工程挑战到先驱性开源项目

Linkerd 的故事始于 Twitter，那里的工程师正在应对运行日益复杂的分布式系统所带来的挑战。他们在 Finagle——一个管理服务间通信的库——上的经验，启发了应用网络的一种新思路。

这个思路后来成为 Linkerd，帮助确立了服务网格这一品类，并改变了团队管理分布式应用可靠性、安全性和可观测性的方式。

影片探讨了塑造该项目的技术决策，包括它向以 Kubernetes 为中心的服务网格演进、采用 Rust 实现轻量 sidecar proxy，以及让复杂基础设施更易运维这一持续挑战。

通过第一手叙述，观众可以看到这些里程碑背后的试验、困难与协作。

> 💡 **译注**：Linkerd 的演进路线常被误解为"换语言重写"，实际动因是资源与延迟。早期 Linkerd 基于 JVM（Scala），每个实例注入的 proxy 内存占用在百 MB 量级、并带来毫秒级额外延迟；改用 Rust 写 `linkerd2-proxy` 后单实例内存降到个位数 MB，延迟开销进入亚毫秒级。这也解释了为什么 2018 年之后的 Linkerd 2.x 与 1.x 几乎是两个项目——它放弃"通用 RPC 代理"的定位，收窄为"只做 Kubernetes 上的 HTTP/gRPC 透明代理"，用功能减法换取运维复杂度下降。

## 让开源成为可能的人

这部纪录片的核心是 Linkerd 社区。

贡献者们分享了关于友谊、共同面对的挑战，以及构建企业所依赖的技术时那份责任感的故事。

影片强调了 maintainer、ambassador 和终端用户在项目成长中的作用——从贡献代码和文档，到分享知识、帮助他人。

它也探讨了 Linkerd 成为 CNCF 毕业项目的历程，以及开放治理、协作与长期可持续性的重要性。

影片通过真实经历让这些主题落地，其中包括总部位于德州的杂货零售商 H-E-B 在加速 curbside 服务上线时如何使用 Linkerd。

这些故事表明，开源的影响超越技术本身，抵达那些依赖它所支撑的系统的人与社区。

## Linkerd 的十年，以及向前看

在 Linkerd 迎来十年开发历程之际，影片回顾了要让一个开源项目长久存续需要什么。

一位贡献者表达了希望 Linkerd 再继续一百年的愿望——这提醒我们，长期成功不仅取决于技术创新，也取决于支撑它的人。

这一主题也呼应了 CNCF 支持可持续、社区驱动云原生项目的使命。

## 参与纪录片首映

我们很高兴能在 KubeCon + CloudNativeCon 北美 2026 上与云原生社区分享这个故事。

由 CNCF 出品、Buoyant 合作支持的 **The Linkerd Story: The People Behind The Service Mesh**，带你从幕后了解那些人、那些决定和那些经历——它们共同塑造了服务网格创新的十年。

**首映信息**

- **日期：** 2026 年 11 月 9 日，星期一
- **时间：** 18:30 MST
- **地点：** Salt Palace Convention Center | Level 1 | Room 151
- **活动：** KubeCon + CloudNativeCon North America 2026

无论你曾为 Linkerd 贡献过代码、在生产中使用过它，还是单纯好奇云原生创新背后的人，都欢迎你来参加这场特别首映。

**来一起为服务网格背后的人庆祝。期待在盐湖城见到你！**

*了解更多关于* [*Linkerd*](https://linkerd.io/) *的信息，并浏览* [*CNCF 项目全景*](https://landscape.cncf.io/)*。*

---

## 总结

- **这是一场社区纪念，不是产品发布。** 影片的主题是人与治理，而不是新版本能力；把它当作理解 Linkerd 十年取舍的背景材料更合适。
- **技术脉络有据可循：** Twitter / Finagle → 第一个服务网格 → 转向 Kubernetes 为中心 → Rust sidecar proxy，每一步都在回应真实的运维成本。
- **服务网格这一品类由 Linkerd 帮助确立**（原文：helping establish the service mesh category），影片也因此成为理解该品类设计取舍的一手叙事材料。
- **首映时间地点具体可查：** 2026-11-09 18:30 MST，Salt Palace 会议中心 151 室，KubeCon + CloudNativeCon 北美 2026 会期。
- **一句话：** 一个项目能活十年，靠的不只是代码，还有持续愿意维护它的人。
