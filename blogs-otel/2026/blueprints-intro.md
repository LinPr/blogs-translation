# 介绍 OTel Blueprints 与参考实现

> 原文标题：Introducing OTel Blueprints and Reference Implementations
> 原文链接：<https://opentelemetry.io/blog/2026/blueprints-intro/>
> 发布日期：文中未注明

---

## 核心要点

- 终端用户在采用 OpenTelemetry 时常问："为什么这么复杂？
- "完整采用需要理解 SDK 配置、Collector 部署、数据管道、埋点库、语义约定、多语言手动埋点 API 等众多环节，且这些组件需协同工作才能产出标准化、高质量的遥测数据
- 蓝图基于战略思维最佳实践和终端用户经验，识别特定环境下最关键的可观测挑战，提供经过验证的通用设计模式和最佳实践
- 蓝图不重写现有文档，而是提供整体策略，将多个组件、解决方案和最佳实践串联，指向相关文档
- 蓝图包含：概述、常见挑战、通用指南、实施步骤
- 蓝图间可重叠、扩展或关联，并随工具演进持续更新

## 导读

采纳 OpenTelemetry 的最终用户在旅途中某个时刻常常会自问：_"这东西怎么这么复杂？"_ 完整采纳通常要理解 SDK 的多种配置方式、多种 Collector 部署、数据管道、插桩库、语义约定 registry、跨多种编程语言的手工插桩 API，以及许多其他活动部件。（全文分 3 个小节展开。）

---

这些活动部件并非孤立运作。它们需要作为一个整合方案协同工作，用标准、高质量的遥测描述组织的软件系统。做不到这一点，就会面临 OpenTelemetry 旨在解决的问题：栈中各处使用互不相同的语义约定、各自为政的遥测、服务与信号之间缺乏上下文传播、数据量不必要地高……总之，遥测质量差，与我们想要的背道而驰。

随着项目演进与稳定，以及越来越多最终用户在大规模生产环境采纳 OpenTelemetry，我们不断听到同一反馈：最终用户希望有一种由项目及其维护者推荐的、规定性、有主见的"部署 OpenTelemetry"方式（具体含义见仁见智）。他们希望按一套步骤配置 _他们_ 需要的组件，以 _最简单_ 的方式解决 _他们的_ 可观测性挑战，仅此而已。

你们说了，我们听了。我高兴地宣布一个由 End User SIG 主导、与 Developer Experience SIG 协作的新举措：[Blueprints 与参考实现][2]。

## 复杂性的来源与 blueprints 的必要性

回到我们最初问的问题：_"这东西怎么这么复杂？"_ 用 Fred Brooks 在 1986 年论文 [_No Silver Bullet—Essence and Accident in Software Engineering_][3] 中的术语，采纳 OTel 的复杂性是双重的：_本质的_，以及更多时候是 _偶然的_。

> 💡 **译注**：“本质复杂性”与“偶然复杂性”出自 Fred Brooks 1986 年的《No Silver Bullet》：前者是问题本身固有的，后者来自我们实现和组织它的方式。这个区分对本文很关键——OTel 要覆盖从浏览器到内核的整条栈，这份广度砍不掉，砍掉就等于放弃可移植性；能压缩的是各团队各配一套 SDK、上下文传播口径不一致这类偶然复杂性，blueprint 的全部作用范围就在这里。

### 本质复杂性

OTel 复杂性的 _本质_ 部分，即其设计所固有的，主要来自它的广度与横切性。OpenTelemetry 触及栈的几乎所有部分，从客户端（浏览器与移动端），到应用、Kubernetes、基础设施、数据库等。我们的文档很好地解释了每个单独组件如何工作，而 [声明式配置][4]、[Injector][5] 等新进展，以及存在已久的 [OpenTelemetry Operator][6] 让把一套统一配置应用到所有这些组件变得更易。然而事实仍是，这仍是一个非常大的部署面，需要在其中达成一致，而大多数情况下单一团队都无法独自处理。

OpenTelemetry 也设计为可与任何后端协作，不限于单一方案。把一个预构建 agent 丢进栈里看数据流动的旧模型可能有吸引力，但它缺乏需要保持数据主权的现代系统所需的灵活性。OpenTelemetry 的灵活性让最终用户掌控自己的数据，无论数据如何生成、最终存于何处，但这种灵活性加上广度会进一步增加复杂度。

总之，OTel 在规模化应用时可能 _本质_ 上就是复杂的，这通常有充分理由。

### 偶然复杂性

OTel 采纳复杂性的 _偶然_ 部分，如同大多数工具采纳，主要来自人。当多个团队在组织不同部分开始有机地采纳 OpenTelemetry，没有共同战略与愿景，各组之间没有沟通时，标准就会受损。某团队可能用一种与另一团队部署的 Collector Gateway 不兼容的配置配置 SDK，或者用与所调用依赖不同的方式传播上下文，破坏双方的上下文传播。

不幸的是，AI 在这里救不了我们，甚至可能让情况更糟。我们都听过这样的故事：随着 AI 辅助开发这里加个文件、那里复制个方法，或者就 OTel 而言新增一种配置和部署组件的方式，系统的熵与复杂度 _偶然_ 失控增长。结果是系统在各层与依赖之间既不能有效也不能高效地用高质量遥测描述自己。

### blueprints 在驯服复杂性中的角色

现实是，正如 Fred Brooks 所言，没有"银弹"。我们无法简单消除现代可观测性工具的 _本质_ 复杂性，也不能只说 _"这是部署 OTel 的唯一方式"_，因为每个环境和组织结构都不同。但我们当然可以致力于让项目的广度变得可理解，帮助那些在 OTel 采纳中摸索的人，并共同把 _偶然_ 复杂性控制在可驾驭范围！

这就是 OTel Blueprints 的用武之地。这些 blueprints 的结构基于战略思维的最佳实践，其内容由最终用户经验引导，包括采纳者在 OTel 旅途某刻分享的参考实现中蕴含的经验。

首要焦点是识别特定环境中最关键的待解挑战，并把解决方案限定在这些挑战上，移除任何不必要的复杂度。

通过 OTel Blueprints，我们旨在对组织在不同场景下面临的最常见可观测性挑战进行分类，并提出一组已被证明能解决它们的一般设计模式与最佳实践。例如，许多最终用户想通过在 Kubernetes 环境提供统一 SDK 配置与 Collector Gateway、对非 Kubernetes 环境中的基础设施与应用做插桩、或监控 Kubernetes 集群及知名控制面工作负载，来解决一些共同挑战。

对最终用户（无论是否 AI 辅助）而言，blueprints 将提供一组他们能对号入座的常见场景与环境，以及关于如何跨多个组件部署最佳实践、作为整合战略一部分协同工作的即时可操作指引。

OpenTelemetry 维护者也能用 blueprints 和参考实现识别采纳中可能存在的摩擦点，通过增强工具进一步简化。

## 从 blueprints 中可期待什么

OTel Blueprints 不会重写既有文档。你不会看到一个 blueprint 告诉你如何配置 SDK，或如何以不同部署模式部署 Collector。这些文档里已经覆盖得很好。

blueprints 的目标是提供一种整体方法，读者可用它指导自己的可观测性战略，把不同组件、方案和最佳实践串联起来，并在需要时指向相关文档。

我们很快会在网站的 [Blueprints][11] 新板块发布 blueprints。与此同时，我们可以用标准的 [blueprint 模板][7] 展示你对未来 blueprints 可期待的样子。

本质上一个 blueprint 有以下构建块：

- **摘要**：作为最终用户，你可快速判断自己是否是该 blueprint 的目标受众，或它是否适用于你的环境。
- **常见挑战**：限定特定环境中要解决的问题。若某事未被识别为待解问题，blueprint 不会为它提出解决方案（其他 blueprint 可能会）。
- **通用指引**：能解决范围内挑战的最佳实践与设计模式。这里会有架构图，以及对一切如何组合的清晰愿景。
- **实现**：实施所给指引的行动清单，指向相关既有文档。

我们不指望单个 blueprint 满足所有人的需求。相反，我们想提供范围明确、可操作、对最终用户有切实价值的战略，并承认 blueprints 之间会相互关联。

如下图所示，某些 blueprints 可能相互 **重叠**，包含相同设计模式，例如用 OpenTelemetry Operator 部署 Collector Daemonset。某个 blueprint 也可能明确把某个具体问题列为范围外（例如集中式可观测性平台的审计日志），期待另一个 blueprint 来 **扩展** 它。更常见的是，blueprints 之间相互 **关联**，例如 Kubernetes 可观测性 blueprint 可能假设存在另一个 blueprint 中提出的中央 Collector Gateway。

```mermaid
flowchart TD
    A[Blueprint A]
    B[Blueprint B]
    C[Blueprint C]
    D[Blueprint D]

    A -.->|Extends| C
    B -.->|Relates to| D

    A <-->|Overlaps| B
```

最后，你还可以预期 blueprints 会随时间演进。随着工具演进，处理特定问题的方式可能改变，blueprints 会持续反映做这件事最简单、最高效的方式。

### 用参考实现为 blueprints 提供依据

Blueprints 不会凭空出现（说真的，不是双关）。它们由领域专家、最终用户和解决方案/可观测性架构师贡献，这些人亲身经历过 OTel 采纳，能分享可规模化运作的设计模式。

Blueprints 的性质是要对尽可能多的人与组织有用。因此需要一定程度的泛化，把共享经验汇聚成单一叙述。但我们认为 blueprints 必须以事实为依据，而非纯理论建议。从一开始我们就希望 blueprints 由参考实现形式的证据支撑。

参考实现是某一时刻的快照，展示真实组织如何进行 OpenTelemetry 采纳。它们自然会实现一个（或多个）blueprint 中的部分（或全部）建议。

```mermaid
flowchart BT
    %% Define the nodes
    BA[Blueprint A]
    BB[Blueprint B]
    BC[Blueprint C]

    RA[Reference Imp A]
    RB[Reference Imp B]
    RC[Reference Imp C]

    %% Define the relationships
    RA -->|Implements| BA
    RB -->|Implements| BA
    RB -->|Implements| BB
    RC -->|Implements| BB
    RC -->|Implements| BC
```

[Adobe][8]、[Mastodon][9] 和 [Skyscanner][10] 已分享它们在各环境中如何进行 OpenTelemetry 采纳。这项工作由 Developer Experience SIG 勤勉推动，支持这些最终用户分享故事，为 OTel Blueprints 的成功铺下了大半道路。我想个人向 DevEx SIG 致谢！

这些参考实现现已在网站的 [参考实现][12] 新板块发布。我们还准备了一份标准 [模板][13]，方便最终用户未来分享故事。越多越好！

## 比以往任何时候都更需要你的意见

没有最终用户给我们反馈、分享采纳旅途、贡献专业能力并最终帮助塑造可观测性的未来，这一切都不可能。

但最终用户，我们再次呼唤你的支持！首先，就正在进行的三个 blueprint 提供任何反馈——它们是 End-User SIG 当前重点：[非 Kubernetes 环境中的基础设施与进程插桩][14]、[Kubernetes 可观测性][15] 和[集中式遥测平台][16]。

其次，也是最重要的，分享你的经验！我们希望有更多跨不同行业与环境的参考实现，以及帮助其他最终用户采纳可观测性最佳实践的新 blueprint 提案。若你想继续帮助我们在 OpenTelemetry 中推广最佳实践采纳，可在文档中查看[如何贡献][17]。这里是贡献流程概览：

```mermaid
flowchart LR
    B1([Want to share blueprint])
    B2([Want to get blueprint])
    B3[Open sig-end-user issue]
    B4[Collaborate to scope common challenges]
    B5[Collaborate to craft blueprint]
    B6[Review blueprint]
    B7([Blueprint published])

    B1 --> B3
    B2 --> B3
    B3 --> B4
    B4 --> B5
    B5 --> B6
    B6 --> B7
```

```mermaid
flowchart LR
    R1([Want to share reference implementation])
    R2[Open sig-end-user issue]
    R3[Collaborate to craft reference implementation]
    R4[Review reference implementation]
    R5([Reference implementation published])

    R1 --> R2
    R2 --> R3
    R3 --> R4
    R4 --> R5
```

这是让你的最终用户旅途成为 OpenTelemetry 旅途一部分的机会！

[2]: /docs/guidance/
[3]: https://en.wikipedia.org/wiki/No_Silver_Bullet
[4]: /docs/languages/sdk-configuration/declarative-configuration/
[5]: https://github.com/open-telemetry/opentelemetry-injector
[6]: /docs/platforms/kubernetes/operator/
[7]:
  https://github.com/open-telemetry/sig-end-user/blob/887e20c58849d583e2e25bc25ef93ea146ce1d78/architecture/blueprint-template.md?plain=1&from_branch=main
[8]: /docs/guidance/reference-implementations/adobe/
[9]: /docs/guidance/reference-implementations/mastodon/
[10]: /docs/guidance/reference-implementations/skyscanner/
[11]: /docs/guidance/blueprints/
[12]: /docs/guidance/reference-implementations/
[13]:
  https://github.com/open-telemetry/sig-end-user/blob/c483a44b12e95c093e0a8b0d7542d470e82ff7fc/architecture/reference-implementation-template.md?plain=1&from_branch=main
[14]: https://github.com/open-telemetry/sig-end-user/issues/245
[15]: https://github.com/open-telemetry/sig-end-user/issues/247
[16]: https://github.com/open-telemetry/sig-end-user/issues/246
[17]: /docs/guidance/#how-to-contribute

---

## 总结

**关键结论**

- 终端用户在采用 OpenTelemetry 时常问："为什么这么复杂？
- "完整采用需要理解 SDK 配置、Collector 部署、数据管道、埋点库、语义约定、多语言手动埋点 API 等众多环节，且这些组件需协同工作才能产出标准化、高质量的遥测数据
- 蓝图基于战略思维最佳实践和终端用户经验，识别特定环境下最关键的可观测挑战，提供经过验证的通用设计模式和最佳实践

**行文脉络**

- 复杂性的来源与 blueprints 的必要性
- 从 blueprints 中可期待什么
- 比以往任何时候都更需要你的意见

*（本段由正文结构与核心要点自动整理。）*
