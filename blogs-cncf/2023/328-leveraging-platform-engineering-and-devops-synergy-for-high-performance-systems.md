# 借 Platform Engineering 与 DevOps 的协同之力，构建高性能系统

> 原文标题：Leveraging platform engineering and DevOps synergy for high-performance systems
> 原文链接：https://www.cncf.io/blog/2023/03/06/leveraging-platform-engineering-and-devops-synergy-for-high-performance-systems/
> 发布日期：2023-03-06

---

## 核心要点

- Gartner 预测到 2026 年，80% 的软件工程组织会设立平台团队，作为应用交付可复用服务、组件与工具的内部提供方。
- Platform Engineering 不是 DevOps 的替代品，而是实现 DevOps 的众多手段之一：DevOps 是上位概念，Platform Engineering 是其中一条落地路径。
- Platform Engineering 的载体是 Internal Developer Platform（IDP），目标是自助服务、自动化手工任务、降低开发者认知负担。
- 获得 IDP 只有两条路——自建或订阅现成平台；自建需要抽调核心 SRE / Ops 组成平台团队并以产品思维运营，预算或人手不足时会变成过度投入。
- 「You build it, you run it」在现实中会让资深开发者被运维事务稀释；抽象复杂度加自动化，才是让 DevOps 真正成熟可用的关键。

## 导读

Platform Engineering 自 2022 年 10 月起热度飙升，甚至有人说它「接管了 DevOps」。这篇来自 Ozone 的客座文章把两者放在一起对照：它们要解决的现实问题几乎是同一个——更好的开发者体验、更低的交付开销、可控的治理与安全。作者给出的结论很明确：DevOps 是不断演进的上位概念，Platform Engineering 只是让团队更高效地落地 DevOps 的一种方式，永远不会取代它。文章还拆解了 IDP 的定义、六大收益，以及「自建 vs 订阅」的取舍，适合正在为平台团队立项或选型的读者。

---

> 「Gartner 预计，到 2026 年，80% 的软件工程组织将设立平台团队，作为应用交付所需可复用服务、组件与工具的内部提供方。」
>
> *Gartner Insights*

自去年 10 月起，Platform Engineering 的关注度快速上升，甚至有人声称它已经取代了 DevOps。但大多数人仍然不清楚它到底意味着什么，因为 Gartner 一直在说：「Platform Engineering 最终会解决软件开发者和运维人员之间协作这一核心问题。」可这不正是 DevOps 近十年前首次登场时唯一的目的吗？更何况，很多团队至今还在努力实现并兑现 DevOps 的全部潜力！

通过这篇文章，我们希望讲清 DevOps 与 Platform Engineering 的相同点与不同点，也解释一下这股热潮究竟在热什么。因为归根结底，现实世界的需求大同小异：改善开发者体验、以最小开销完成交付、用治理与安全保持可控，最终指向开发者效率与业务效率的提升。无论你认同的是「Modern DevOps Platforms」「Value Stream Delivery Platforms（VSDP）」「CI/CD 自动化方案」，还是干脆自己内部造一个 Internal Developer Platform，术语都不重要。这里提到的几乎每一种方案，都能交付 Platform Engineering 被预期要交付的东西。那么，Platform Engineering 到底是什么？它和 DevOps 又是什么关系？

我们退一步先看 DevOps。少数团队实施得非常成功，还有很多团队在不断试验工具链和工作流，看什么最契合自己的需求。但问题也在增多。「You build it, you run it」一开始听起来很吸引人，可现实中，开发团队里经验最丰富的成员往往被运维事务缠住，反而稀释了他们对真正开发工作的贡献。业界一直在通过抽象复杂度与自动化来应对这类挑战。过去几年，开源社区与工具在数量与能力上都在增长，**这让 DevOps 走向成熟、变得易于采用**。

> 💡 **译注**：这里的因果关系值得多看一眼。「You build it, you run it」之所以在实践中走形，是因为它假设「运行」的服务足够简单、反馈足够短；一旦微服务数量爆炸、部署拓扑变成混合云，运维就从中断式工作变成持续的上下文切换，而人在频繁切换中损失的不是时间而是专注力。IDP 的价值不是「替开发者点按钮」，而是把这类切换从人身上转移到平台上——这才是它能「降低认知负担」的机制所在。

让 DevOps 对所有人都可及有很多路径：把工作流与流水线标准化、引入 ML 驱动的自动化、用图形化平台缩短学习曲线，以及最新的一种——用 Platform Engineering 的方法构建 Internal Developer Platform。***「Platform Engineering 真的会杀死 DevOps 吗？还是说它只是团队精简 DevOps 的众多方式之一？我们认为毫无疑问是后者！DevOps 是一个上位概念。Platform Engineering 是高效采用并兑现 DevOps 理念的众多有效手段之一，但它绝不是唯一的手段！」***

举个实例：我们的 [Ozone: The Nex-Gen Software Delivery Platform](https://ozone.one/) 一直以来的核心关注点，就是通过标准化提升运维效率，并用低代码 UI 抬升开发者体验。它把手工编排工具、复杂工作流这些事抽象掉了——而这恰恰也是 Platform Engineering 想通过 **Internal Developer Platform（IDP）** 达成的目标。不过在展开对比之前，我们先看看 Platform Engineering 和 Internal Developer Platform 到底是什么。

## 什么是 Platform Engineering？

Platform Engineering 是让软件交付快到极致、让业务保持竞争力的一种解法。它的实践内容是构建并运营用于软件交付与生命周期管理的内部开发者平台，重点是让这些平台对开发者自助可用。这些 IDP 是一个集中管理的技术平台，它自动化基础设施管理，并通过抽象与复用来卸下管理复杂工具链的负担，从而降低开发者的认知负担、改善他们的体验。

Platform Engineering 要解决的是三个方面：

- 用自助服务赋能开发者
- 自动化手工任务以提升生产力
- 改善开发者体验

怎么做？平台工程师需要遵循以下四种主要做法：

- 构建 / 管理 Internal Developer Platform
- 在关键交付流程中引入可复用能力
- 依据开发者反馈定制 / 改造工作流
- 定义并跨团队监控 KPI

可以看到，Internal Developer Platform 是平台工程师让开发者上手的主要载体，也是精简开发、自动化运维的主要支撑系统。它为开发者营造了一个有利环境，让他们能践行「You build it, you run it」的理念，而不至于被手工运维任务吞掉。

下一个问题是：这些 Internal Developer Platform 究竟是什么？**你的需求要求你投入一半的 DevOps 资源从零自建？还是订阅一个能力更完整的现成方案更划算？** 等你搞清楚 IDP 到底是什么，这个问题自然有答案。

## 什么是 Internal Developer Platform？

Internal Developer Platform 是一个自助式方案，管理者与团队负责人可以用它跟踪、组织 DevOps 团队构建和运营的东西，以及过程中使用的工具链。

IDP 的首要目标是统一并提升跨团队、跨基础设施、跨工具的可视性，帮助在一个地方完成信息发现与洞察生成。

拥有 Internal Developer Platform 能带来竞争优势，因为它有助于：

- 从单一视图（single pane of glass）整体理解项目、文档、成本、性能、基础设施统计等信息。
- 识别并处理安全漏洞。
- 自动化并精简云集成与基础设施运维工作。
- 改善企业内跨团队、跨项目的协作，加快产出与反馈落地。
- 有把握地部署——团队更清楚依赖关系，也更有资源应对失败部署与回滚。
- 度量组织的进展方向并及时纠偏。

拥有 IDP 的好处远不止能写下来的这些，因为它实际取决于企业所处的市场性质、文化和动态。但对所有拥有 DevOps 团队的行业来说，有一个共同的问题可以问：既然你知道 IDP 是什么了，**你打算怎么拥有一个？** 如上一节所述，有两条路：

1. **自建 Internal Developer Platform**：这条路给你最大的灵活性，可以按具体需求开发平台。但它必须以产品思维、围绕用户需求来建设；这里的用户 = 你的开发者。最好的做法是挑出关键 SRE 与 Ops 资源，组建你的平台工程团队。这个平台团队随后要以产品开发的思维推进，并清晰理解平台的目标：让开发者能通过自动化有把握地配置、部署与回滚。

   不过，如果你的预算太紧，或者无法承受把资源转移到平台建设上，这么做反而是负产出——看起来像是过度投入。

2. **订阅现成方案**：如前所述，今天市场上有多种旨在精简 DevOps 的方案。你可以叫它们「Modern DevOps Platforms」「Value Stream Delivery Platforms（VSDP）」「CI/CD 自动化方案」等等。抛开术语不谈，这些平台大多提供的能力与你自建 IDP 所得相当，甚至更多。原因在于，这些平台是由真正懂行的团队从零打造的。市面上几乎每个方案都提供友好的 UI、有能力的集成栈、自定义工作流、仪表盘、RBAC 等等。既然已有方案能满足你的需求，何必重复造轮子？它们能提供的东西，很可能远超你自己搭的 Internal Developer Platform。

如果这些方案一直存在，那为什么现在聚光灯打在 Platform Engineering 上？它和 DevOps 到底有什么不同？

下图对比了两条获得 IDP 的路径——自建与订阅——它们的分歧点不在目标，而在你愿意投入多少人力与预算：

{{< figure src="/images/posts/cncf/328-leveraging-platform-engineering-and-devops-synergy-for-high-performance-systems/01-build-vs-buy.svg"
    caption="自建 IDP 与订阅现成平台的取舍：前者换灵活度，后者换开箱即用的能力与时间。" >}}

## Platform Engineering 与 DevOps 是对立的吗？

拥有一个 Internal Developer Platform 的想法，其实一直在很多 DevOps 团队的视野里，目标是精简 CI/CD，并为端到端的安全与治理创造空间。随着微服务与混合部署复杂度的上升，它已不再是「最好有」，而是绝对必要。

企业要么在内部创新，要么在探索 DevOps 平台，让开发者的日子更轻松、把割裂的工具与流程统一起来，并帮助建立能加速企业 DevOps 成熟度的治理框架。

Platform Engineering 的理念，是靠一支主要由 SRE 与 Ops 专业人员组成的平台工程师团队来构建并管理 Internal Developer Platform。同样，这里的目的是让开发者在与基础设施和部署打交道时有一种被接纳的感觉，同时不占用他们的核心职责时间。

很明显，这只是团队精简 DevOps 的一种方式。但 DevOps 是一个上位概念，它随时间不断演进，未来还会有许多与 Platform Engineering 类似的方法论来精简它。因此，Platform Engineering 只是这些方法论之一，它旨在精简 DevOps，但永远不会完全取代它。

参考：

1. ^What Is Platform Engineering? by Gartner

---

## 总结

- **概念层级要摆对**：DevOps 是文化与组织的上位概念，Platform Engineering 是其中的一种实现手段；把两者说成「取代关系」是叙事上的误读。
- **IDP 是 Platform Engineering 的产物，不是同义词**：平台工程是「构建并运营 IDP」的实践，IDP 是那个被交付出来的自助平台。
- **自建与订阅的判据是资源而非技术**：自建换灵活度，但需要核心 SRE / Ops 转岗并以产品思维运营；预算与人手不足时，订阅成熟平台通常性价比更高。
- **衡量平台成败的指标应前置**：文章建议把 KPI 定义与监控作为四种主要做法之一，避免平台沦为「又一个没人用的内部工具」。
- **别把工具当文化**：无论你用的是 VSDP、CI/CD 自动化方案还是自建 IDP，交付的都是「改善开发者体验 + 治理可控」这两件事；选择哪条路取决于组织现状，而非流行术语。
