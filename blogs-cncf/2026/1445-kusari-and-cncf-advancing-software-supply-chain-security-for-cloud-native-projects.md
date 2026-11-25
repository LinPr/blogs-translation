# Kusari 与 CNCF：为云原生项目推进软件供应链安全

> 原文标题：Kusari and CNCF: Advancing software supply chain security for cloud native projects
> 原文链接：https://www.cncf.io/blog/2026/03/23/kusari-and-cncf-advancing-software-supply-chain-security-for-cloud-native-projects/
> 发布日期：2026-03-23
> 原文作者：Michael Lieberman（Kusari 联合创始人兼 CTO）

---

## 核心要点

- Kusari 向 CNCF 项目免费开放 Kusari Inspector，这是一个带 AI 代码审查与依赖管理的工具，可在 pull request 内直接给出风险提示与「可安全合并」建议。
- 已采用的项目包括 Gemara、GitTUF、GUAC、in-toto/Witness、OpenVEX、Protobom 和 SLSA。
- 官方引用的数据：三分之二的团队每周最多花 20 小时响应供应链事件，多数组织仍只在问题暴露后才处理安全。
- 工具的四项能力：可视化并分析依赖关系、识别跨构建与发布环节的供应链风险、提升 provenance 与 attestation 覆盖率、从被动扫描转向带上下文的深入分析。
- in-toto/Witness 维护者 John Kjell 的实测案例：用 Claude 提交 PR 时，Kusari Inspector 找出了 Claude 未发现的问题。

## 导读

开源软件是现代软件的底座，但依赖的传递性、AI 生成代码的涌入、以及高度自动化的构建流水线，让「你的软件里到底有什么」变成一个越来越难回答的问题。这篇文章是 Kusari 与 CNCF 合作的公告：Kusari 把自家的 AI 代码审查与依赖管理工具免费开放给 CNCF 项目。值得读的地方不在于产品功能列表，而在于它选择的介入位置——pull request。对由小团队兼职维护的开源项目来说，安全能力的瓶颈通常不是工具不够，而是没人在正确的时间点看到正确的问题。

---

开源已经成为现代软件的基石，但当今软件供应链的规模与速度正在制造新的安全挑战。应用依赖复杂环境中的成百上千个组件，其中许多是通过传递关系被自动引入的。再加上 AI 生成代码与自动化开发流水线的迅速增长，对智能化、一体化安全监管的需求从未如此迫切。

攻击者的演化速度同样快，威胁也更具针对性、更复杂。供应链投毒、依赖攻击与许可证风险在开源社区持续上升。对于本就在资源受限条件下运转的维护者和安全团队来说，看清软件供应链里究竟有什么、风险在哪里，是至关重要的事。

Kusari 很高兴与 Cloud Native Computing Foundation（CNCF）合作——后者为云原生软件构建可持续的生态。我们共同的目标是：让维护者和贡献者更容易保护支撑云原生软件的复杂依赖生态，**而不需要先成为安全专家**。正因如此，我们非常乐意把 [Kusari Inspector](https://us.kusari.cloud/signup)——我们的 AI 代码审查与依赖管理工具——免费提供给 CNCF 项目。

CNCF 项目处在现代基础设施的核心位置。但随着依赖图越来越深、许可证风险面扩大、构建过程越来越自动化，可见性反而变得更难。许多团队依赖多个工具，却仍然缺少对供应链内容的清晰、连贯视图——尤其是在传递依赖这一层。

下图示意 Kusari Inspector 介入的位置——它不改变开发者提 PR 的流程，只是在 PR 内部多走一段依赖与风险的判定：

{{< figure src="/images/posts/cncf/1445-kusari-and-cncf-advancing-software-supply-chain-security-for-cloud-native-projects/01-pr-gate.svg"
    caption="Kusari Inspector 在 pull request 阶段介入：从提交的 diff 出发，展开传递依赖，检查许可证与 provenance，最后给出可合并建议。" >}}

采用 Kusari Inspector 的项目包括 Gemara、GitTUF、GUAC、in-toto/Witness、OpenVEX、Protobom 以及 Supply-chain Levels for Software Artifacts（SLSA）。随着 AI 编码工具成为开源开发中的标准配置，Kusari Inspector 扮演的是维护者「原本不知道自己需要」的那张安全网。

*「我用 Claude 向 go-witness 提交了一个 pull request，」in-toto/Witness 维护者 John Kjell 说。「Kusari Inspector 找出了一个 Claude 没发现的问题。当我让 Claude 去修 Kusari Inspector 标出来的地方，它修好了。」*

Kusari Inspector 把依赖情报放进开发者的工作流里，通过行内反馈、修复指引和「可安全合并」建议，在几秒内帮项目提前发现风险，此外还提供：

- 可视化并分析依赖关系
- 识别跨构建与发布环节的供应链风险
- 提升 provenance 与 attestation 的覆盖率
- 从被动扫描转向更深入的分析与更充分的上下文

**Kusari Inspector 帮维护者在 pull request 这一环就做到安全**

除了可见性，Kusari Inspector 还改变了开发者产出安全代码的方式——不需要先成为安全专家。根据我们的[*《Application Security in Practice》报告*](https://www.kusari.dev/report)，多数组织仍然只在安全问题浮现之后才去处理，三分之二的团队每周最多要花 20 小时响应供应链事件。这种被动模式会持续挤压开发周期。

对开源项目来说，负担往往更重。我们自己的经验是：许多项目由小规模的兼职贡献者、以及本就已经超负荷的维护者支撑，没有专职安全人员。每一次被动排查、每一次依赖审查、每一个许可证问题，都会从优先级更高的工作和社区支持中抽走本就有限的人力——这让「主动的、嵌入工作流的安全」变得更加关键。

通过在 pull request 中增加自动化检查，项目可以缩短评审等待时间、更早发现问题，从被动救火转向主动预防。维护者不再需要孤立地「承担」评审，Kusari Inspector 提供的是整合好的、带上下文的反馈——更贴近开发过程，也加快了安全交付。

> 💡 **译注**：为什么强调「在 PR 里」而不是「在 CI 里」？两者都要跑扫描，但反馈的位置决定了它是否会被处理。CI 里的报告通常挂在构建日志或安全看板上，发现问题的人和有能力修的人往往不是同一个；PR 里的一行评论则直接出现在提交者正在看的界面上，修复成本最低。对兼职维护的开源项目，这个差别直接决定扫描结果会被修复还是被忽略。

在与 CNCF 的合作中，我们支持的是云原生软件构建者的维护者与社区，帮他们在不增加开发摩擦的前提下强化安全与信任。

「CNCF 项目代表着当今开源领域最具创新性、也最关键的一批工作，」CNCF 执行董事 Jonathan Bryce 说。「通过与 Kusari 的合作，维护者现在可以更清楚地看到自己的软件供应链，并获得更强的安全性——让这些社区能够带着信心、韧性和信任去构建与成长。」

「作为 GUAC 的共同创建者、以及长期的 CNCF 贡献者和技术咨询委员会成员，这次合作有力体现了 CNCF 对 Kusari 的信任，」Kusari 联合创始人兼 CEO Tim Miller 说。「对我们来说，这是开源承诺的自然延伸，有助于推进供应链的可见性与安全性。」

如果你是 CNCF 项目的一员、希望对自己的供应链有更清晰的把握，可以免费使用 Kusari Inspector——<https://us.kusari.cloud/signup>。

---

## 总结

- **介入点是 PR，不是安全看板**：把依赖、许可证、provenance 的检查放在代码合并之前、且以行内评论的形式出现，才有可能被真正修复。
- **传递依赖是可见性的主要盲区**：应用的直接依赖通常清楚，但成百上千个组件大多是通过传递关系被自动引入的，这才是风险集中的地方。
- **成本账要算在人力上**：每周 20 小时响应供应链事件、以及兼职维护者没有专职安全人员，这两个事实解释了为什么「降低使用门槛」比「增加功能」更重要。
- **provenance / attestation 是长期收益项**：短期看它只是加了检查项，长期看它是唯一能让「这个产物由谁、用什么源码、经过什么构建」可被验证的机制，SLSA 与 in-toto 生态的采用正是围绕这一点。
- **这是厂商合作公告，读的时候要分清事实与主张**：项目名单、维护者引述、报告数据是可核查的事实；「安全网」「几秒内」属于厂商表述，实际效果取决于项目自身的依赖结构与 PR 流程。
- 一句话概括：供应链安全的瓶颈正从「有没有扫描」转向「扫描结果有没有落在能修的人眼前」。
