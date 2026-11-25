# 阿姆斯特丹的连锁反应：CNCF 2025 版供应链安全指南有哪些新东西

> 原文标题：Chain reaction in Amsterdam: What’s new in CNCF’s 2025 supply chain security guide
> 原文链接：https://www.cncf.io/blog/2025/08/06/chain-reaction-in-amsterdam-whats-new-in-cncfs-2025-supply-chain-security-guide/
> 发布日期：2025-08-06

---

## 核心要点

- CNCF TAG Security 的《供应链安全最佳实践指南》**2021 年首版、2025 年出第二版**，本次更新聚焦 SBOM、attestation 与工具链串联。
- 供应链攻击的经济体量在快速膨胀：**2023 年造成的损失超过 450 亿美元**，预计到 **2026 年将超过 800 亿美元**（Juniper Research）。
- TAG Security 联合主席 **John Kjell**（ControlPlane）将于 **2025 年 8 月 25 日 14:25–15:05 CEST** 在 Open Source Summit Europe 的 Emerald Room 讲《Chain Reaction》。
- 涉及的七个项目横跨 CNCF 与 OpenSSF 两个生态：**Bomctl、GUAC、in-toto、Protobom、SBOMit、SLSA、TUF**。
- 同日 **15:35–16:15 CEST** 还有一场面向公共部门的续场，讨论气隙环境、跨机构信任框架与不同规模供应商的公平性。

## 导读

2021 年第一版供应链安全指南发布时，SBOM 还是个需要解释的概念；到 2025 年，它已经是监管问询和采购合同里的常规项。这篇文章是一份 OSS EU 的演讲预告，但它顺带交代了第二版指南的三条主线：SBOM 与 attestation 的主流化、跨 dev/build/deploy 全生命周期的工具串联方法、以及 CNCF 与 OpenSSF 项目之间现成可用的集成。真正值得注意的是它列出的项目清单——Bomctl、GUAC、in-toto、Protobom、SBOMit、SLSA、TUF 分别占据「格式」「图谱」「溯源」「验证」等不同位置，凑在一起才是一条完整链路。读完之后你大概能判断：自己团队的缺口到底在「产出 SBOM」还是在「用 SBOM 做决策」。

---

[CNCF Security TAG](https://tag-security.cncf.io/) 的《供应链安全最佳实践指南》首次发布于 2021 年，恰逢几起高关注度的供应链攻击开始震动公共部门与私营部门的软件系统。到了 2025 年，供应链安全的重要性已显著升级：2023 年供应链入侵造成的损失超过 450 亿美元，而预测显示到 2026 年这一数字可能突破 800 亿美元（[Juniper Research](https://www.juniperresearch.com/press/study-reveals-staggering-cost-of-software-supply/)）。

Open Source Summit EU 将于 2025 年 8 月 25–27 日在阿姆斯特丹举行。

在今年 8 月阿姆斯特丹的 [Open Source Summit Europe](https://events.linuxfoundation.org/open-source-summit-europe/) 上，CNCF TAG Security 联合主席 [John Kjell](https://osseu2025.sched.com/speaker/kjell.john?iframe=no)（ControlPlane）将在这场演讲中对更新后的指南给出一个全新的视角：

🕒 **8 月 25 日星期一，14:25–15:05 CEST** 📍 **Emerald Room** 📚 **场次：**[***Chain Reaction: Remixing CNCF's Supply Chain Security Guide for 2025***](https://osseu2025.sched.com/event/25VoD/chain-reaction-remixing-cncfs-supply-chain-security-guide-for-2025-john-kjell-controlplane?iframe=no)

**为什么是现在**

2021 年以来，软件供应链安全相关的生态急剧膨胀。SBOM、attestation 与软件完整性工具快速成熟，开源社区也跟上了节奏，构建出标准、框架与流水线，用来发现并防御篡改、依赖混淆与未授权变更。

John 的演讲会深入讲解 CNCF 指南[第二版](https://tag-security.cncf.io/community/working-groups/supply-chain-security/supply-chain-security-paper-v2/Software_Supply_Chain_Practices_whitepaper_v2.pdf)中影响最大的那些更新，重点包括：

- SBOM 与 attestation 的角色——它们如今已进入主流，背后有成熟的工具支撑
- 在 dev、build、deploy 全生命周期中把工具**串联**起来的最佳实践
- CNCF 与 OpenSSF 项目之间、团队今天就能直接用的具体集成

**你会听到哪些项目**

John 会重点介绍 [CNCF](https://landscape.cncf.io/) 与 [OpenSSF](https://openssf.org/projects/) 生态中的关键项目，包括：

- [Bomctl](https://openssf.org/projects/bomctl/)——与格式无关的软件物料清单（SBOM）工具链
- [Graph for Understanding Artifact Composition (GUAC)](https://guac.sh/)——一个开源供应链安全项目，提供依赖管理与针对软件供应链安全的可执行洞察
- [in-toto](https://in-toto.io/)——用于保障软件供应链完整性的框架
- [protobom](https://openssf.org/projects/protobom/)——与格式无关的 SBOM 数据表示与 I/O 库
- [SBOMit](https://sbomit.dev/)——一种不依赖特定 SBOM 格式、为组件附加额外验证信息的证明方法
- [Supply-chain Levels for Software Artifacts (SLSA)](https://slsa.dev/)——一套可渐进采纳的供应链安全指引，由行业共识建立
- [The Update Framework (TUF)](https://theupdateframework.io/)——用于保护软件更新系统的框架

在现场，你会听到来自 Bomctl、GUAC、in-toto、Protobom、SBOMit、SLSA 与 TUF 等项目的分享。

这些工具帮助组织在软件全生命周期中自动化地建立与验证信任，既保护私有基础设施，也保护共享的开源组件。

> 💡 **译注**：这七个项目不是并列的「一堆工具」，而是覆盖了供应链安全的四个不同环节，混着看会误以为要全上。粗略分层是：**产生**（protobom 提供统一数据模型，Bomctl 做跨格式搬运与编辑）→ **串联**（GUAC 把分散的 SBOM、证明、漏洞数据聚合成可查询的图谱）→ **证明**（in-toto 记录「谁在哪个环节做了什么」，SBOMit 为组件附加验证信息）→ **验证与分发**（SLSA 定义成熟度等级，TUF 保护更新通道不被劫持）。团队落地的顺序通常是先能稳定产出 SBOM，再谈图谱与证明；反过来先上 GUAC 而没有可靠的 SBOM 来源，图谱里只会是噪声。

下图示意这七个项目在供应链各环节中的位置：

{{< figure src="/images/posts/cncf/1261-chain-reaction-in-amsterdam-whats-new-in-cncfs-2025-supply-chain-security-guide/01-supply-chain-layers.svg"
    caption="从产生 SBOM 到验证与分发：protobom / Bomctl 负责数据与搬运，GUAC 做聚合查询，in-toto / SBOMit 负责证明，SLSA 与 TUF 定义等级并保护更新通道。" >}}

**也别忘了：公共部门软件安全深度专场**

紧接着这场演讲，John 会再次上台，从公共部门的视角探讨供应链安全：

🕒 **8 月 25 日星期一，15:35–16:15 CEST** 📍 **Room G105** 📚 **场次：**[***The Chain of Command: Building Trust Across Public Sector Software Pipelines***](https://osseu2025.sched.com/event/25VoM/the-chain-of-command-building-trust-across-public-sector-software-pipelines-john-kjell-controlplane?iframe=no)

这场演讲基于 CNCF [公共部门用户组](https://community.cncf.io/public-sector-user-group/)的工作，审视政府与受监管行业团队面临的真实挑战。从气隙（air-gapped）环境到横跨多个机构与供应商的信任框架，John 会逐条拆解：

- 公共部门供应链安全当前面临的挑战
- 对信任、attestation 与集成的新兴需求
- 面向不同规模供应商的、公平且可扩展的解决方案设想

这场演讲建立在用户组近期发布的成果之上，目标是为公共基础设施推动一场关于可扩展、公平的安全策略的对话。

**关于 CNCF Security TAG**

[CNCF 安全技术咨询组（TAG Security）](https://tag-security.cncf.io/)致力于提升云原生应用、平台与供应链的安全性。TAG Security 产出最佳实践与威胁建模资源，并跨开源项目协作，提升安全基础设施的整体水位。他们的工作促成了多份关键指南、多个工作组，以及在 CNCF 与 OpenSSF 生态中的大量贡献。

**关于演讲者**

John Kjell 是 [ControlPlane](https://control-plane.io/) 的首席顾问、CNCF TAG Security 的联合主席，也是 in-toto 子项目 [Witness](https://witness.dev/) 与 [Archivista](https://github.com/in-toto/archivista) 的维护者。他在 [OpenSSF](https://openssf.org/) 圈子里也是熟面孔，此前在 TestifySec 负责开源工作。凭借多年构建安全流水线的实战经验，John 能在这片常常过于复杂的领域里给出清晰而务实的判断。

**加入这场对话**

想参与供应链安全的后续工作？你可以加入 [CNCF TAG Security](https://tag-security.cncf.io/) 的某个工作组、参加公开会议，或为我们的指南与项目评估做贡献。

如果你会出席 OSS EU，不要错过与 CNCF 更新版供应链安全指南背后的主要贡献者之一当面交流的机会。把 8 月 25 日标进你的日历！

🛡️ **安全是共同的责任。让我们一起把链子造得更好。**

KubeCon + CloudNativeCon EU 将于 2026 年 3 月 23–26 日回到阿姆斯特丹。

---

## 总结

1. **第二版指南的三条主线很明确**：SBOM 与 attestation 已主流化、工具要跨 dev/build/deploy 串联、CNCF 与 OpenSSF 的项目已有可直接落地的集成。这三条也正好对应「有数据 → 有流程 → 有工具」的递进。
2. **损失数字是说服管理层的语言**：2023 年 450 亿美元、2026 年预计 800 亿美元，比任何技术论证都更快让预算批下来。
3. **七个项目分属不同环节，不要当成一张清单全上**：先能稳定产出 SBOM，再考虑图谱与证明，否则聚合层只会放大噪声。
4. **公共部门是独立命题**：气隙环境、跨机构的信任框架、供应商规模的差异性，这些约束让商业部门的方案很难直接照搬，第二场演讲正是为此设置。
5. **入场门槛很低**：加入工作组、参加公开会议、为指南或项目评估贡献，都是 TAG Security 明确列出的参与方式，不需要先成为维护者。
