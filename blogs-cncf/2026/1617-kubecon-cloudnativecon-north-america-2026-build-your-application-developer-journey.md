# KubeCon + CloudNativeCon North America 2026：规划你的应用开发者路线

> 原文标题：KubeCon + CloudNativeCon North America 2026: Build your application developer journey
> 原文链接：https://www.cncf.io/blog/2026/10/01/kubecon-cloudnativecon-north-america-2026-build-your-application-developer-journey/
> 发布日期：2026-10-01

---

## 核心要点

- KubeCon + CloudNativeCon North America 2026 在盐湖城举办，本篇是「参会路线」系列中的**应用开发者路线**。
- Application Development + Delivery 只是起点，官方建议同时穿行 Platform Engineering、Security、Observability、AI Inference + Agentic、Maintainer Track 五个方向，外加 CNCF 项目社区。
- 周一的 CNCF 主办的 co-located 活动需要 **All-Access Pass**；开发者对口的三个是 BackstageCon、Agentics Day: MCP + Agents、Platform Engineering Day。
- 主会期值得关注的场次包括 feature flag 规模化、Wasm 沙箱、Kubernetes 风格架构改造 OSS 产品、TAG DevEx 状态汇报等。
- 想从使用者变成贡献者，可参加 Backstage 与 Podman 的 ContribFest，跟着维护者提第一个 PR。
- 日程不要排满：Project Pavilion、Solutions Showcase 与走廊对话往往比多听一场 breakout 更有价值。

## 导读

这是一篇大会行前指南，回答的是一个具体问题：做应用开发的人，去 KubeCon 该听什么。文章不按「议程表」罗列，而是按开发者的日常痛感组织——inner loop 慢在哪、为了安全上线要懂多少基础设施、平台抽象在哪里帮忙又在哪里添堵。它给出的路线是「以 Application Development + Delivery 为主轴，向平台、可观测性、安全、AI 辅助开发四个方向外扩」，并用一批具体场次名把这条路线落地。最后落到可带走的产出：模式、问题、以及能继续对话的人。

---

云原生开发越来越意味着要想到应用本身之外的东西。

它怎么构建？怎么部署？开发者需要理解多少基础设施？平台应该在哪里消除复杂度？以及，当 AI agent 成为开发工作流的一部分时，什么会变？

在 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 上，应用开发者会一路遇到这些问题。

Application Development + Delivery track 是最明显的起点，但你的路线也可能带你穿过 Platform Engineering、Security、Observability、AI Inference + Agentic、Maintainer Track 场次，以及 CNCF 项目社区。查看[全部 track](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/explore-the-tracks/) 与[日程](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)。

[现在就注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)！

# 应用开发者为什么该来

云原生正在越来越多地塑造「代码写下之前」和「代码写下之后」发生的事。KubeCon + CloudNativeCon 给应用开发者一个机会，看清开发者平台、交付工作流、可观测性、安全与 AI 辅助工具正在如何改变「一个应用从笔记本走到生产」的方式。

这也是一个见到那些天天在用的工具背后的社区的机会：理解抽象之下正在发生的基础设施决策，并把开发者的视角带进「下一代云原生平台该长什么样」的讨论里。

> 💡 **译注**：大会的 track（议程分类）是参会者排日程的唯一索引，但一篇应用开发者的真实工作日从不沿着 track 边界发生——写代码在内循环、发版在交付、排障在可观测性。所以官方给的是「journey」而不是「track 清单」：先认领你当前最痛的那个阶段，再顺着箭头去找它的邻居 track。这也是为什么这篇文章里每条建议都跟一个具体场次名绑定，而不是停在「去听听 Observability」。

# 带着你最痛的开发者摩擦点来

你不需要带着一份完美定义的云原生策略到场。从「构建和发布软件时感觉比它应该的更难」的那一部分开始，然后用这场大会去探索别的团队怎么处理它。

问自己：

- 你的内循环（inner loop）在哪里变慢？
- 你团队的开发者为了安全发布，需要多少基础设施知识？
- 平台抽象在哪里帮了忙，又在哪里制造了新的摩擦？
- 当 AI 辅助开发或 agentic 工作流进入应用生命周期，什么会变？

# 按你想建的东西来选周一

如果你想参加周一由 CNCF 主办的 co-located 活动，请选择 [All-Access Pass](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/#all-access-rates)；KubeCon + CloudNativeCon Only Pass 不包含这些活动。

对专注开发者体验与内部工具的开发者来说，[BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/) 提供一整天围绕「用开源框架搭建开发者门户」的议程。

如果 AI 辅助开发正在成为你工作的一部分，[Agentics Day: MCP + Agents](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/agentics-day-mcp-agents/) 探讨 agent、工具、数据与 Model Context Protocol 相关的真实实现与新兴模式。

而如果你花很多时间思考开发者与脚下平台之间的关系，[Platform Engineering Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/platform-engineering-day/) 提供了另一条进入开发者体验、自助服务与内部开发者平台的路径。

没有唯一正确的选择。从离你工作最近的那个问题开始。

# 跟着应用从笔记本走到生产

在主会期间，开发者可以探索从应用架构、部署到功能交付与 AI 辅助工作流的各种内容。值得考虑的场次包括：

- [Going Cloud Native in Baseball](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250627)
- [How We Are Enabling Feature Flagging At Scale](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247684)
- [From Laptop to Cluster: The Agentic AI Inner Loop on Kubernetes](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1245273)
- [Sandboxing on Kubernetes with WebAssembly: A Hands-on Tutorial](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1245965)
- [Not Just for Infrastructure: Rebuilding an OSS Product with Kubernetes-Style Architecture](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250303)
- [From Vibe to Live: Building for the Real World](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1251069)
- [TAG DevEx State of the Union: What We're Shipping and Why It Matters](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1289735)

共同的线索并不只是 Kubernetes。它讲的是开发者如何借助云原生技术，更有效地构建、发布、测试与运营软件。

# 认识塑造开发者体验的项目

在议程里留出时间去逛这些项目：Backstage、Argo、OpenFeature、OpenTelemetry、Podman，以及其它与你应用开发和交付方式相关的项目。

[Maintainer Track 场次](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)能帮你了解项目正在往哪走，而 [Project Pavilion](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/features-add-ons/project-engagement/#project-pavilion) 让你有机会直接提问。

如果你想做的比「用项目」更多，可以留意 [ContribFest](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/features-add-ons/project-engagement/#contribfest)。

举个例子，[From Curious to Contributor: Ship Your First Backstage PR](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1294770) 就是为了帮参会者直接在项目维护者的指导下贡献代码而设计的。Podman 也有一个欢迎首次贡献者的 ContribFest。

# 把视线放到应用之外

作为应用开发者参加 KubeCon + CloudNativeCon 的一个好处，是理解代码离开你笔记本之后发生了什么。

花点时间坐在一场 Observability 场次里。听一场 Platform Engineering 的演讲。了解基础设施团队怎么思考可靠性、安全、资源管理与规模。

开发者和基础设施团队彼此理解得越好，就越容易建出能互相配合的平台与应用。

# 不要把每一分钟都排满

场次会给你想法，但线下的价值在于能把对话继续下去。跟你在用的工具背后的维护者聊聊，跟其它应用团队比较开发者体验，花时间跟平台工程师待在一起，理解你应用底下的系统为什么是现在这个样子。

给 Project Pavilion、Solutions Showcase 以及场次之间的非正式交流留出空间。有时候最有用的收获不是一个新工具，而是找到一个已经解决过你们团队所面临问题的人。

> 💡 **译注**：为什么官方反复强调「不要排满」？因为这个会议的信息密度并不均匀：breakout 场次的内容几乎都会在会后以录像形式放到 CNCF 的 YouTube 频道，可以 1.5 倍速看完；而站在 Project Pavilion 里跟维护者争论「你们为什么这么设计」、或者在大厅里听到某团队踩过同一个坑，这部分内容不会被录制、也不会被转述。换句话说，把日程排满，等于用「可以事后补看的内容」挤掉了「只能现场获得的内容」。

# 你能带回团队什么

一条好的开发者路线，不该只让你多记几个项目名。它应该给你具体的想法，让「从代码到生产」这条路更简单、更安全、更容易理解。

你离开时可能带走：

- 改善开发者体验、降低认知负荷的实践模式
- 内循环、交付工作流、功能管理与应用可观测性方面的新做法
- 对「平台与基础设施决策如何影响开发者」更清晰的理解
- 想深入时可以求助的项目、维护者与社区

# 开发者路线接下来通向哪里

如果你发现自己对平台、自动化或开发者自助服务特别感兴趣，看看我们的 Infrastructure Engineer Journey。

如果你越来越关心开发者体验背后的开源项目，Maintainer Journey 可以告诉你如何从使用者变成贡献者，并有可能成为塑造这些技术的社区一员。

到盐湖城来，规划你自己的 KubeCon + CloudNativeCon North America 路线。

[别忘了注册 KubeCon + CloudNativeCon North America 2026。](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **这篇是四条路线中的一条**：应用开发者路线的核心不是某个 track，而是「代码写下之前与之后」的全部环节，所以要跨 Application Development + Delivery、Platform Engineering、Security、Observability、AI Inference + Agentic 与 Maintainer Track 走。
- **票种决定周一**：三个开发者对口的 co-located 活动（BackstageCon、Agentics Day、Platform Engineering Day）只在 All-Access Pass 里，Only Pass 不含。
- **带着一个问题来比带着一份策略来更有效**：内循环速度、上线所需的基础设施知识量、抽象的边界、AI 辅助带来的变化——这四个问题可以直接筛掉大半议程。
- **场次只是引子**：录像会后可得，Project Pavilion 与走廊对话不可复制，所以日程要留白。
- **可带走的产出是模式而非清单**：内循环、交付、特性管理、可观测性的具体做法，以及后续能继续追问的人。
- 一句话：先认领你最痛的那个阶段，再顺着它去找相邻的 track 和场次。
