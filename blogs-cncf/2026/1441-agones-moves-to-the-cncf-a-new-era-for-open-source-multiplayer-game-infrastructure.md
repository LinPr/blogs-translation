# Agones 加入 CNCF：开源多人游戏基础设施的新阶段

> 原文标题：Agones Moves to the CNCF: A New Era for Open Source Multiplayer Game Infrastructure
> 原文链接：https://www.cncf.io/blog/2026/03/23/agones-moves-to-the-cncf-a-new-era-for-open-source-multiplayer-game-infrastructure/
> 发布日期：2026-03-23
> 原文作者：Mark Mandel（Agones Maintainer）

---

## 核心要点

- Agones 这个「在 Kubernetes 上扩缩容与编排专用游戏服务器」的开源平台，由 Google 正式捐赠给 CNCF，进入 **Sandbox** 阶段。
- 项目起源于 2017 年 Google 与 Ubisoft 的深度联合开发，如今社区已有 **250 多名**贡献者。
- 它的核心价值是把有状态的权威游戏服务器生命周期管理标准化到 Kubernetes 上，做到「构建一次，随处部署」，覆盖 PC、主机与移动端。
- 因为真正云无关，Agones 既能跑在自建数据中心，也能跑在多家主流公有云，工作室无需改动游戏服务器二进制或运维模式。
- 项目创始人兼首席维护者 Mark Mandel 与 Ubisoft 开发总监 Jean-François Hubert 将在 KubeCon + CloudNativeCon Europe 2026（阿姆斯特丹）做联合主题演讲。

## 导读

这条消息的分量不在于「又一个项目进了 CNCF」，而在于一个从 2017 年由 Google 与 Ubisoft 共同养大的项目，正式把治理权交给社区。多人游戏的专用服务器是最难容器化的负载之一：有状态、生命周期短、需要精确的容量调度，而 Kubernetes 原生并不擅长这些。Agones 用一套自定义 API 把这些能力补齐，并在此过程中成为行业事实标准。下面除了消息本身，也会说清它到底解决了什么工程问题。

---

Agones 项目——在 Kubernetes 上扩缩容与编排专用游戏服务器的开源平台——正式完成了向云原生计算基金会（CNCF）的过渡。该项目最初于 2017 年作为 Google 与 Ubisoft 的深度联合开发项目成立，如今由 Google 以 **Sandbox** 级别捐赠给 CNCF，以促成社区拥有、社区治理的未来。

为进一步纪念这一里程碑，项目创始人兼首席维护者 Mark Mandel 与 Jean-François Hubert（Ubisoft Entertainment 开发总监）将在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 2026 上做联合主题演讲。他们的演讲 **「How Ubisoft Orchestrates Global Multiplayer Games with Agones」** 将详细讲述 Ubisoft 从专有方案走向云无关标准的历程——这套标准如今支撑着大规模的全球服务器集群。

Agones 的设计初衷，是教会 Kubernetes 如何处理权威多人游戏服务器那些独特的有状态需求。今天，该项目已经成长为多人游戏行业的基础组件，背后是一个多元且持续壮大的、超过 **250 名**贡献者的社区。

> 「多人游戏服务器托管过去完全跑在定制的专有系统上，但开源改变了这一切。」Agones 创始人 Mark Mandel 说，「从 Google 的起点一路走到今天进入 CNCF，Agones 展示了社区驱动的标准如何支撑这个行业里最大的名字。」

项目的架构让开发者可以「构建一次，随处部署」，在 PC、主机与移动平台上无缝扩展多人游戏体验。由于真正做到了云无关，Agones 既能运行在本地数据中心，也能运行在多家主流云厂商之上，让工作室在「如何托管、托管在哪」上拥有完全的灵活性。

> 「自 2017 年以来我们在 Agones 上的协作，对我们的全球基础设施战略至关重要。它的云无关设计让我们可以在任何云厂商上以一致的方式运行专用游戏服务器，而无需修改游戏服务器二进制或运维模式。我们目前仍在一些线上游戏中继续使用 Agones，它在规模化运行实时多人游戏方面扮演着重要角色。Agones 非常适合专用游戏服务器，因为它把服务器生命周期管理标准化到了 Kubernetes 上，并帮助我们可靠地做容量伸缩。它还支持可复用的游戏服务器模式——单个服务器进程可以在其生命周期内安全地承载多个会话，在提升效率的同时保持运维可预期。随着 Agones 过渡到 CNCF，Ubisoft 将继续支持开源社区，并通过持续的维护者参与做出贡献。」——Thomas Lacroix

> 💡 **译注**：为什么游戏服务器「不好容器化」？权威（authoritative）服务器要维持一整局对局的实时状态，玩家进出、地图状态、帧同步都绑定在这个进程里，因此它既不能像 Web 服务那样随时无状态替换，也不能简单地按 CPU 使用率横向扩缩。Agones 的做法是引入 `GameServer` 与 `Fleet` 这类 CRD，把「一个进程承载一局对局」建模成一等资源，让 Kubernetes 的调度器去分配节点、让 Agones 自己去管理分配与回收，而不是把游戏进程硬塞进普通 Deployment 的语义里。

### 关于 Agones

Agones 是一个开源平台，它扩展 Kubernetes 来编排、扩缩容并管理专用多人游戏服务器的生命周期。通过为游戏服务器管理提供统一的 API，它让工作室可以把精力放在游戏开发上，而不是基础设施的复杂度上。更多信息请访问 [agones.dev](https://agones.dev)。

---

## 总结

- **治理层面的变化大于技术层面的变化**：代码能力没变，但从「Google 的项目」变成「CNCF 的社区项目」，长期路线由社区共同决定，而不是单一厂商。
- **Sandbox 是起点而不是终点**：Sandbox 表示 CNCF 认可其价值并接纳治理，成熟度仍需通过采用度与社区活跃度继续向上走。
- **专用游戏服务器是云原生里被长期忽视的一类负载**：有状态、短生命周期、按对局分配，与 Web 微服务的伸缩模型根本不同，这正是 Agones 存在的理由。
- **云无关是它的商业价值所在**：不改二进制、不改运维模式就能换云，对需要全球部署的工作室来说是实打实的议价能力。
- 一句话概括：Agones 把「一台机器跑一局游戏」这件事变成了 Kubernetes 上一个可编排、可回收的 API 对象。
