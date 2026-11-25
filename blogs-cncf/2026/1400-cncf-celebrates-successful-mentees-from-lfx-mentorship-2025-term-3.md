# CNCF 祝贺 LFX Mentorship 2025 年第 3 期学员顺利结业

> 原文标题：CNCF celebrates successful mentees from LFX Mentorship 2025 Term 3
> 原文链接：https://www.cncf.io/blog/2026/02/04/cncf-celebrates-successful-mentees-from-lfx-mentorship-2025-term-3/
> 发布日期：2026-02-04
> 原文作者：Nate Waddington（CNCF 导师计划与文档负责人）

---

## 核心要点

- 2025 年第 3 期（9 月–11 月）CNCF LFX Mentorship 结业学员分布在 **27 个** CNCF 项目上，覆盖 Graduated、Incubating、Sandbox 三个成熟度层级。
- 学员产出包括：KubeEdge 的 Ianvs 修复 **17 个**关键 issue、OpenCost 的 MCP Server 从 v1.118 起默认启用、KubeStellar 的 E2E 测试框架拦下 **25+ 个**生产级 bug、KubeArmor 新增 **4 个** Prometheus 指标。
- 下一期（2026 年 3 月–5 月）已开放申请，截止日期 **2026 年 2 月 10 日**。
- 两份工作样本值得注意：Kube State Metrics 的发布流程被完整自动化，Kubernetes API reference 文档生成器的脆弱性被系统性地降低。
- 学员反馈里反复出现的主题不是「学到了某个 API」，而是「第一次在真实的生产级仓库里做代码评审、写文档、接手别人的 issue」。

## 导读

这是一份季度性的结业通报，主体是 13 位学员的项目自述加一份 60 行的完整名单。它的信息价值不在祝贺本身，而在于它展示了 CNCF 生态里「新人如何进入一个成熟项目」的实际路径：项目方把一件长期没人愿意碰的脏活（脆弱的文档生成器、手工发版流程、缺失的 E2E 覆盖）拆成三个月可交付的任务，配 2–4 名导师，最后沉淀成可复用的工程设施。如果你在维护开源项目、想设计实习岗，或者自己正准备申请下一期，这份名单里的项目主题就是一份很好的选题参考。

---

云原生计算基金会（CNCF）非常高兴地祝贺 2025 年第 3 期（9 月–11 月）CNCF LFX Mentorship 项目的学员顺利完成学业！本期学员阵容强大，工作覆盖 27 个不同的 Graduated、Incubating 和 Sandbox 项目，包括 Cilium、KubeArmor、KubeEdge、Kubernetes、OpenCost 等等。

过去三个月里，导师和学员不辞辛劳地改进代码、文档和社区参与。LFX Mentorship 项目依然是新贡献者进入云原生生态的重要通道，也在培养下一代开源领导者。

下面你会看到部分结业学员的亮点介绍，之后是本期的完整项目与参与者名单。

CNCF LFX Mentorship 下一期正在接受申请！如果你有兴趣参与，[查看可申请的项目列表](https://github.com/cncf/mentoring/tree/main/programs/lfx-mentorship/2026/01-Mar-May)。

申请截止到 2026 年 2 月 10 日。

### 学员简介亮点

#### KubeEdge

在这次与 KubeEdge 合作的 LFX Mentorship 中，我系统性地恢复了 Ianvs 中「终身学习」语义分割基准——Ianvs 是面向边缘计算的分布式协同 AI 基准测试工具包。这个项目涉及修复横跨多个框架层的 17 个关键 issue，包括 PyTorch 2.0+ 的兼容性修复、CPU-only 运行的启用、多轮知识持久化，以及跨环境部署的路径解析。

**学员：** Abhishek Kumar（可阅读 Abhishek 关于这段导师经历的[个人博客](https://medium.com/@abhishekrajputji2004/restoring-kubeedge-ianvs-a-deep-dive-into-edge-ai-benchmarking-17664b208e86?postPublishedType=initial)）

**导师：** Zimu Zheng、Shijing Hu

> "我在 CNCF 与 KubeEdge 的这次 LFX Mentorship 是一段极其充实的经历，它改变了我对开源工程的理解方式。在此期间，我有机会处理一个颇具挑战的真实问题，与经验丰富的导师紧密协作，并对一个生产级项目做出有意义的贡献。社区给予的指导、评审和持续支持，帮助我不仅在技术上成长——通过调试、恢复复杂流水线、理解大规模系统架构——也在职业素养上成长，学会了开源最佳实践、沟通与协作开发。这次导师经历是我职业生涯中收获最大的学习旅程之一，我非常感激能有机会为 CNCF 这个充满活力且乐于支持的生态做贡献。"

## OpenCost

在 2025 年秋季与 OpenCost 合作的 LFX Mentorship 中，我设计并实现了一个 Model Context Protocol（MCP）服务端集成，让 AI agent 能以自然语言查询 Kubernetes 成本分摊数据。该实现包含三个主要工具，直接集成进 OpenCost 主二进制，并从 v1.118+ 起默认启用。

**学员：** Adesh Pal（可阅读 Adesh 关于这段导师经历的[个人博客](https://medium.com/@paladesh600/my-lfx-mentorship-journey-building-the-opencost-mcp-server-5328b411ffea)）

**导师：** Alex Meijer 和 Matt Bolt

> "LFX Mentorship 项目在各个方面都超出了我的预期。在与导师 Alex Meijer 和 Matt Bolt 的合作中，我学到的不只是怎么写代码，而是怎么思考生产系统——他们在边界条件上挑战我，把我从『能跑就行』推到生产可用，并教会我优秀的开源在功能之外同样看重可维护性和用户体验。这个项目既有结构又足够灵活，给了我探索的空间，同时用清晰的里程碑让我保持节奏。最让我意外的是 OpenCost 社区有多欢迎新人——参加双周会时，我看到决策是协作做出的，也感到自己的贡献确实被当回事。"

## WasmEdge

这个项目主要是给 llama-nexus 增加对带状态的 `/responses` 端点的支持；当时该项目只支持无状态的 `/chat/completions` 端点。项目的进一步目标是增加代码解释器（code interpreter）支持。该解释器通过 Docker 容器提供的沙箱环境运行。

**学员：** Ashish Dalal（[阅读 Ashish 关于这段导师经历的个人博客](https://docs.google.com/document/d/1TVXgiWe9ZSNvSbJMNkamIECKwRwJpiPjLqCaPoY16cU/edit?usp=sharing)）

**导师：** Michael Yuan

> "LFX Mentorship 的体验非常顺畅且被悉心照顾。导师和维护者在整个项目期间都非常支持我，我可以花时间去验证自己对某个特性的想法和方案。PR 评审中给出的建议非常有帮助，有时甚至很有洞见。每当我在导师期间遇到困难，都能得到稳定的支持与帮助。"

## Kmesh

参与开源社区、解决问题——尤其是与实现部分 IPSec 相关的问题——是一段极有回报、也非常有满足感的经历。在整个项目期间，导师们引导我推进开源工作的进展，耐心解答我的问题并给出方向。

**学员：** Haobin Huang（[阅读 Haobin 关于这段导师经历的个人博客](https://zrggw.github.io/kmesh_record/)）。

**导师：** Zhonghu Xu、Zhencheng Li

> "总体而言我的体验非常正面。最大的挑战是一开始我发现很难入门、也很难在整个项目里找到自己的位置。我感到非常幸运能参与 LFX Mentorship，它显著提升了我的知识和编码能力。加入 Kmesh 项目之前，我对 service mesh 到底做什么完全没有清晰认识。通过参与，我对 service mesh 领域有了宏观了解，也有机会学习和动手实践最前沿的进展。"

## Kubernetes

在我的 LFX Mentorship 期间，我致力于改进 Kubernetes API reference 文档生成器——这是一个每个 Kubernetes 发布周期末尾都要用到、必不可少却又脆弱的工具。该生成器经常静默失败，或者以没有文档说明的方式失败，使得整个流程依赖某位掌握深层内部知识的专家。我的项目聚焦于降低这种脆弱性：重构代码库中易碎的部分、加入更清晰且更可操作的错误处理，并完善工具文档。

**学员：** Lavish Pal（可阅读 Lavish 关于这段导师经历的[个人博客](https://lavishblog.hashnode.dev/lfx-mentorship-experience-kubernetes)）

**导师：** Kat Cosgrove、Rey Lejano、Xander Grzywinski、Nate Waddington

> "过去三个月里的学习经历将在我整个职业生涯中持续发挥作用。通读文档、查找引用、动手验证等等，这些都是我在这次导师经历中得以提升的技能。作为一名学生能为真实项目做贡献，感觉很棒。导师 Nate Waddington、Kat Cosgrove、Rey Lejano 的支持让这段经历既高效又充实。"

## KubeStellar

我在 CNCF KubeStellar 的 LFX Mentorship 是一次让可靠性成为多集群 Kubernetes 平台关键任务的行动。我从零设计并构建了一个健壮的端到端 Playwright 测试框架，利用 Page Object Model（POM）架构来验证每一条复杂的分布式系统工作流。这项工作的意义不止于覆盖率，而在于预防失败——最终拦下了 25 个以上可能进入生产的关键 bug。

**学员：** Nupur Shivani（[阅读 Nupur 关于这段导师经历的个人博客](https://docs.google.com/document/d/1A1RtVAQc2iSgVEIua0BYhzZNpGWijyhVEpjmN389YJY/edit?usp=sharing)）

**导师：** Andy Anderson、Onkar Shelke、Shivam Kumar、Rishi Mondal

> "我在 CNCF KubeStellar 的 LFX Mentorship 是一段具有变革性、无可比拟的经历，它把我的职业路径从学术理论推向了有影响力的生产工程。这不只是写代码，而是一段严格的职业化训练：要求我在设计复杂方案时建立来之不易的自信、掌握 CI/CD 生命周期，并在一个真实运行的分布式系统中防止回归。导师制的结构——把 E2E 测试框架这样高影响力的项目，与领导并指导其他贡献者的意外机会结合起来——带来的成长远超任何课堂。"

## Cilium

在与 Cilium 合作的 LFX Mentorship 中，我通过改进 SEO、AEO 和 AIO，提升了项目整体的可发现性和搜索表现。我的贡献集中在精炼 metadata、改进结构化数据、重整标题层级、创建专门的 FAQ 页面、添加 TL;DR 摘要，以及在关键文档与网站页面上保证内容对机器可读。

**学员：** Peace Sandy（[阅读 Peace 关于这段导师经历的个人博客](https://docs.google.com/document/d/1ESGhKtFm8FtsJm6uZtVmkL_IIkze-nhXcn_mDsvnpNo/edit?usp=sharing)）

**导师：** Bill Mulligan

> 💡 **译注**：AEO（Answer Engine Optimization）和 AIO（AI Optimization）是 SEO 之后的两代延伸：SEO 争的是搜索结果页排名，AEO 争的是「被回答引擎当作答案直接引用」，AIO 争的是「被大模型在生成时选中并转述」。对 Cilium 这类文档型项目来说，后两者的抓手是结构化数据、清晰的标题层级和机器可读的摘要块——正是这个实习岗做的事，而不是堆关键词。

> "我的 LFX Mentorship 经历非常有收获，也很有变革性。这个项目让我能与经验丰富的维护者紧密合作，获得真实开源开发的动手经验，并强化技术与沟通能力。导师和 Cilium 社区的支持让学习变得愉快、协作且充满力量。这次导师经历不仅扩展了我对云原生技术的理解，也增强了我为开源项目做有意义贡献的信心。"

## Kubernetes（Kube State Metrics）

在 LFX Mentorship 期间，我专注于把 kube-state-metrics（KSM）的发布流程完全自动化——此前每隔几个月都要投入大量手工劳动。我构建了一组 GitHub workflow，把整条流水线端到端串起来，自动化了创建预发布 PR、用 GoReleaser 生成预发布、生成 release notes 以及处理发布后步骤所需的全部命令。

**学员：** Rishab Kumar Jha（可阅读 Rishab 关于这段导师经历的[个人博客](https://www.rishab.xyz/blog/08-lfx-exp)）

**导师：** Pranshu Srivastava、Manuel Rüger

> "我的 LFX Mentorship 整体体验真的很棒。导师们极其支持我，每当我卡住时总能得到指引，让整段旅程顺畅而愉快。我学到了很多，尤其是发布工程、CI/CD 工作流、GitHub Actions，以及团队在切版和管理发布时真实遵循的实践。这正是我期待的、动手的、工业级的体验，老实说我没有任何抱怨，只有满心感激——学到了这么多，社区又如此欢迎新人。"

## KubeEdge

我的项目可能是今年最有意思、最独特的 LFX 项目之一。与许多主要聚焦于加代码、改进 CI/CD 或写单元测试的贡献不同，这项工作是一个围绕边缘 AI（Edge AI）与深度学习（Deep Learning）展开的、完整的研究驱动型项目。项目探索的是具身智能（Embodied Intelligence）——这无疑是当下 AI 最热门、最具影响力的方向之一，应用遍及每一个主要行业。

**学员：** Ronak Raj（[阅读 Ronak 关于这段导师经历的个人博客](https://docs.google.com/document/d/1tMviqVD8IIVB2rshgOxd50UsHKPlYesVVuBWaALt5Qs/edit?usp=sharing)）

**导师：** Zimu Zheng、Shijing Hu

> "从一个学 Python 的 16 岁少年，到一个为前沿 AI 研究做贡献的 19 岁青年——这段旅程令人难以置信。LFX Mentorship 项目给我的远不止技术技能；它给了我信心、导师、宝贵的人脉，以及清晰的职业方向。感谢我的导师 Zimu Zheng 博士和 Shijing Hu 博士——谢谢你们相信我、指导我，并不断推动我交出最好的成果。你们的反馈、耐心和支持改变了一切。"

## KubeArmor

在与 KubeArmor 合作的 LFX Mentorship 中，我通过为策略与告警监控实现 Prometheus metrics，增强了项目的可观测性。主要目标是让用户更清楚地了解他们的安全策略在生产中表现如何。我新增了四个关键指标，分别跟踪策略数量、策略 metadata、告警总数和规则违反，并带有详细 label 指明哪些策略被触发、采取了什么动作。

**学员：** Saurav Teli（可阅读 Saurav 关于这段导师经历的[个人博客](https://docs.google.com/document/d/1bN2C6b19yrWFVgPrTP1MPKgPO01SPTA9KyVgtZGfP-4/edit?usp=sharing)）

**导师：** Rishabh Soni、Aryan Sharma、Ramakant Sharma、Barun Acharya

> "我在 KubeArmor 的 LFX Mentorship 经历对于理解真实开源开发如何运作极有价值。导师们非常支持我、也很有耐心，尤其是当我在本地测试中遇到基础设施问题、排查了好几天的时候。我最感激的是关于写干净、可维护代码的指导——他们推动我把规则违反指标最初的实现从简单的 17 行重构成更健壮的 41 行版本，带上了恰当的过滤逻辑……为一个 CNCF 项目做贡献的经历给了我在复杂代码库中攻坚的信心，也让我明白即使事情第一次没跑通，坚持和问对问题也能让你走到终点。"

## Podman Container Tools

我在 Podman 的 LFX Mentorship 项目旨在解决一个具体的 UDP 网络问题：Conntrack 会为一次失败的连接尝试留下陈旧记录，在该条目超时前阻塞该端口上的发送方。目标是给 Netavark（Podman 的网络管理工具）实现 conntrack 条目清理。

**学员：** Shivang K Raghuvanshi（可阅读 Shivang 关于这段导师经历的[个人博客](https://docs.google.com/document/d/1ZE7BxZnLTyIOGx8LTJE5x-S3e6hiLQ-BZtK8uVRgI6o/)）

**导师：** Matthew Heon、Paul Holzinger

> "总体来说，这是一次很棒的体验，我从中中学到了很多东西。技术技能之外，我真心欣赏 Podman 团队有多欢迎新人。我的导师 Paul 和 Matt 极其乐于助人、响应及时。我们每周开会，我非常感激他们为我投入的时间。说实话，他们是任何人能得到的最好的导师之一；他们的支持让我的积极性在整个项目期间始终保持高位。"

## OpenCost

在 2025 年秋季与 OpenCost 合作的 LFX Mentorship 中，我参与了 KubeModel 的工作——这是一个下一代数据模型，旨在为 Kubernetes 环境带来更准确、更可靠的成本跟踪。我处理的核心问题是 Kubernetes 本身高度动态：Pod 会被重建、名字会被复用、资源不断迁移，这使得传统的基于名称的跟踪方式不可靠。

**学员：** Sparsh Raj（可阅读 Sparsh 关于这段导师经历的[个人博客](https://opencost.io/blog/introducing-kubemodel)）

**导师：** Alex Meijer、Sean Holcomb、Niko Kovacevic

> "我在 OpenCost 的 LFX Mentorship 经历确实很有收获。我最感激的是能从零开始参与设计过程——不是只实现预先定义好的任务，而是参与架构讨论，帮助塑造 KubeModel 的运作方式。我的导师 Alex、Sean 和 Niko 全程都极其支持。他们给了我探索想法的空间，又在我需要时给出指引，并且始终乐于接受提问和反馈。这段经历不太像典型的导师制（给你一张清单去勾），更像是作为一个真实的工程团队，一起解决一个复杂问题。"

## CloudNativePG

CloudNativePG 的混沌测试项目通过结合 Jepsen 一致性测试（用数学证明没有数据丢失或损坏）与 LitmusChaos 故障注入（反复杀掉 PostgreSQL 主 Pod 以强制自动故障转移），来验证 PostgreSQL 集群在 Kubernetes 上的韧性。

**学员：** Yash Agarwal（可阅读 Yash 关于这段导师经历的[个人博客](https://dev.to/xploy04/how-i-mastered-chaos-testing-my-lfx-journey-with-cloudnativepg-1ecj)）

**导师：** Gabriele Bartolini、Jonathan Gonzalez、Marco Nenciarini、Francesco Canovai

> "这是一次很棒的学习经历。我的导师经验丰富、工作出色，我在这个过程中学习和成长了很多。由于该项目对 Litmus Chaos 的依赖，我也顺带为另一个 CNCF 项目做了贡献。导师给出的反馈非常精准。Jonathan（我的一位导师）做的代码评审非常深入。我也更了解了良好且标准的编码实践和文档方法。总体而言这是一段了不起的经历。"

## 完整项目列表

### 2025 年第 3 期：9 月 – 11 月

> 下表保留项目原名与链接，便于对照申请页面。

|  |  |  |
| --- | --- | --- |
| **项目** | **导师** | **学员** |
| [CNCF – Cartography: IAM Whatever You Say IAM – GCP & Azure (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/28c3d20f-2bb6-42d1-93b5-45bdb33c72bf) | [Alex Chantavy](https://github.com/achantavy), [Kunaal Sikka](https://github.com/kunaals) | [Daksh Rathore](https://github.com/Daksh1603) |
| [CNCF – Cartography: Map Azure and GCP cloud resources (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6e60c1da-b78a-40c5-b527-613c00375e72) | [Alex Chantavy](https://github.com/achantavy), [Kunaal Sikka](https://github.com/kunaals) | [Janithashri G](https://github.com/janithashri) |
| [CNCF – Cilium: Evaluate SEO, AEO, and AIO for cilium.io (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/ab291439-bfbe-411f-ae31-91e552f01e66) | [Bill Mulligan](https://github.com/xmulligan) | [Peace Sandy](https://github.com/Peacesandy) |
| [CNCF – CloudNativePG: Chaos Testing (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/0858ce07-0c90-47fa-a1a0-95c6762f00ff) | [Gabriele Bartolini](https://github.com/gbartolini), [Francesco Canovai](https://github.com/fcanovai), [Jonathan Gonzalez](https://github.com/sxd), [Marco Nenciarini](https://github.com/mnencia) | [Yash Agarwal](https://github.com/XploY04) |
| [CNCF – CloudNativePG: Rebuild documentation for multi-version support with Docusaurus (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/86a647c1-88c7-474f-b093-6abb58197083) | [Gabriele Bartolini](https://github.com/gbartolini), [Francesco Canovai](https://github.com/fcanovai), [Leonardo Cecchi](https://github.com/leonardoce) | [Anushka Saxena](https://github.com/SaxenaAnushka102) |
| [CNCF – Harbor: Extend Harbor's Pluggable Scanner API for Runtime Behavior Profiles (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/f6cffefc-f326-4313-bc1d-3f44111c2938) | [Vadim Bauer](https://github.com/vad1mo), [Prasanth Baskar](https://github.com/bupd) | [Dr Constanze Roedig](https://github.com/entlein) |
| [CNCF – Harbor: Harbor CLI – System Settings and Configuration (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/19eb2e9d-df35-4a19-a0dd-cf42103a9a5d) | [Vadim Bauer](https://github.com/vad1mo), [Prasanth Baskar](https://github.com/bupd) | [Nucleo Fusion](https://github.com/NucleoFusion) |
| [CNCF – Jaeger: Next-Generation Jaeger Demo with OpenTelemetry and OpenSearch (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/216f0f5d-6a7a-45f1-9592-2336ce734b2c) | [Jonah Kowall](https://github.com/jkowall), [Yuri Shkuro](https://github.com/yurishkuro) | [Danish Siddiqui](https://github.com/danish9039) |
| [CNCF – Kagent: Building cloud native agents for Kagent (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/cda38f44-e4b4-4f86-8b5a-a89bc08ac34a) | [Lin Sun](https://github.com/linsun), [Eitan Yarmush](https://github.com/EItanya) | [Jet Chiang](https://github.com/supreme-gg-gg) |
| [CNCF – Karmada: RayCluster and RayJob Resource Interpreters (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/cf5e8dff-48ec-4ce6-ad92-cfb963f2d6b1) | [Junhua He](https://github.com/whitewindmills), [Hongcai Ren](https://github.com/RainbowMango) | [Owen Lin](https://github.com/owenowenisme) |
| [CNCF – Karmada: TFJob and PyTorchJob Resource Interpreters (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/5b276804-9268-44c8-b339-1699c04397eb) | [Yiheng Ci](https://github.com/lfbear), [Hongcai Ren](https://github.com/RainbowMango) | [xinyuan lyu](https://github.com/pokerfaceSad) |
| [CNCF – Karmada: TrainJob and SparkApplication Resource Interpreters (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/10cff3a7-3993-450f-a385-ebbcbf923805) | [Zhuang Zhang](https://github.com/zhzhuang-zju), [Hongcai Ren](https://github.com/RainbowMango) | [Lecheng Liao](https://github.com/liaolecheng) |
| [CNCF – Karmada: Volcano Job and Notebook Resource Interpreters (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/1419023b-5f92-49af-a550-8cc25dc85290) | [Zhen Chang](https://github.com/XiShanYongYe-Chang), [Hongcai Ren](https://github.com/RainbowMango) | [dekai hu](https://github.com/dekaihu) |
| [CNCF – kgateway: Improve Ecosystem Integrations Documentation (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/1badb86d-1aa1-4879-9399-3bb459f2aa0e) | [Nina Polshakova](https://github.com/npolshakova), [Lin Sun](https://github.com/linsun) | [Aryan Parashar](https://github.com/AryanParashar24) |
| [CNCF – kgateway: Observability Improvements for agentgateway (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/0a9d8439-6c3b-49f6-8167-503f05161b43) | [Nina Polshakova](https://github.com/npolshakova), [Joe McGuire](https://github.com/jmcguire98) | [Dev Goel](https://github.com/corsairier) |
| [CNCF – Kmesh: Improve IPsec Stability and Usability (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/a72ca16e-c309-45b3-a2fe-40bdd5e8e754) | [ZhenCheng Li](https://github.com/LiZhenCheng9527), [Zhonghu Xu](https://github.com/hzxuzhonghu) | [haobin huang](https://github.com/zrggw) |
| [CNCF – Kmesh: Replace Waypoint with Orion (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/532690f7-802d-488e-a5e6-2e4ba532d189) | [Zengzeng Yao](https://github.com/yaozengzeng), [Zhonghu Xu](https://github.com/hzxuzhonghu) | [Eeshu Yadav](https://github.com/Eeshu-Yadav) |
| [CNCF – Knative: Enhancing the Knative func CLI Experience (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/42557ffb-deb4-4b9f-a0b2-78f7f397216c) | [Prajjwal Yadav](https://github.com/prajjwalyd), [Luke Kingland](https://github.com/lkingland), [Calum Murray](https://github.com/Cali0707) | [Rayyan Seliya](https://github.com/RayyanSeliya) |
| [CNCF – Krkn: Implementing the resiliency score feature (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/e3a6c68a-d3c5-414d-91a2-3681f4bc4473) | [Tullio Sebastiani](https://github.com/tsebastiani), [Naga Ravi Chaitanya Elluri](https://github.com/chaitanyaenr), [Paige Patton](https://github.com/paigerube14) | [Abhinav Sharma](https://github.com/abhinavs1920) |
| [CNCF – Kube State Metrics: Automate the release process (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6f4f89b9-16e8-4cd5-933e-5478c32c448f) | [Pranshu Srivastava](https://github.com/rexagod), [Manuel Rüger](https://github.com/mrueg) | [Rishab Kumar](https://github.com/Rishab87) |
| [CNCF – KubeArmor: Observability Spectrum Enhancement (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/ca9220f2-1d8d-4977-80fd-068a6f756cc6) | [Rishabh Soni](https://github.com/rootxrishabh), [Aryan Sharma](https://github.com/Aryan-sharma11), [Ramakant Sharma](https://github.com/rksharma95), [Barun Acharya](https://github.com/daemon1024) | [Saurav Teli](https://github.com/fromsaurav) |
| [CNCF – KubeArmor: Unit Test Coverage Audit (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/c0ae5caa-3c82-4b4a-8890-703278ca7fda) | [Rishabh Soni](https://github.com/rootxrishabh), [Aryan Sharma](https://github.com/Aryan-sharma11), [Ramakant Sharma](https://github.com/rksharma95), [Nishant Singh](https://github.com/tesla59) | [gaurav deep](https://github.com/GAURAV-DEEP01) |
| [CNCF – KubeEdge: Comprehensive Example Restoration for Ianvs (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/82d71e63-2e1e-48d6-8c93-91c9e8bf8d5d) | [Zimu Zheng](https://github.com/MooreZheng), [Shijing Hu](https://github.com/hsj576) | [Abhishek Kumar](https://github.com/abhishek-8081) |
| [CNCF – KubeEdge: Deep Integration with AMD Edge Nodes (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/15043686-0866-4d5a-9016-3a6cbfd448fc) | [Hongbing Zhang](https://github.com/HongbingZhang), [Shelley Bao](https://github.com/Shelley-BaoYue) | [Si Li](https://github.com/pangfufuf) |
| [CNCF – KubeEdge: Deploy Small Language Models & OPEA Integration (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/2e9d0538-0941-4f10-8c52-9afd6294e16e) | [Hongbing Zhang](https://github.com/HongbingZhang), [Elias Wang](https://github.com/wbc6080) | Yijie Chen |
| [CNCF – KubeEdge: Device Anomaly Detection Framework (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/8cf4ff37-e638-4b73-a5a1-521806ac8db1) | [Liwei Shen](https://github.com/meixiezichuan), [Elias Wang](https://github.com/wbc6080) | [Haojie Zhang](https://github.com/HaojieZhang6848) |
| [CNCF – KubeEdge: Industrial Benchmark Dataset for Ianvs (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/c066ac53-5435-4057-a84c-0e0be62e8b65) | [Zimu Zheng](https://github.com/MooreZheng), [Mengzhuo Chen](https://github.com/IcyFeather233) | [RONAK RAJ](https://github.com/RONAK-AI647) |
| [CNCF – Kubernetes: Graduate kubeadm WaitForAllControlPlaneComponents to GA (2025 Term 2)](https://mentorship.lfx.linuxfoundation.org/project/c546b376-f57d-4181-b2fe-4acf6586e0cb) | [Shida Qiu](https://github.com/SataQiu), [Paco Xu](https://github.com/pacoxu) | [Lubomir I. Ivanov](https://github.com/neolit123) |
| [CNCF – Kubernetes: Improve Reference Docs Generator (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/79146277-961a-4f69-af48-4c9ae0e1a7fd) | [Kat Cosgrove](https://github.com/katcosgrove), [Nate Waddington](https://github.com/nate-double-u), [Xander Grzywinski](https://github.com/salaxander), [Rey Lejano](https://github.com/reylejano) | [Lavish Pal](https://github.com/lavishpal) |
| [CNCF – KubeSlice: Comprehensive Unit and Integration Tests for kubeslice-cli (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/617cbe05-da5f-4955-8745-28cce769d511) | [Gourish Biradar](https://github.com/gourishbiradar), [Rahul Kumar](https://github.com/Rahul-D78), [Prabhu Navali](https://github.com/pnavali) | [Alok Pathak](https://github.com/Alokzh) |
| [CNCF – KubeSlice: Enhance and Automate E2E Testing Across the Ecosystem (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/999f25bb-988c-48d5-a547-f353f8bcdf0d) | [Gourish Biradar](https://github.com/gourishbiradar), [Rahul Kumar](https://github.com/Rahul-D78), [Prabhu Navali](https://github.com/pnavali) | [Prashant Andoriya](https://github.com/andoriyaprashant) |
| [CNCF – KubeSlice: Implement Custom Topology Definition for a Slice (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/db7a4bc3-3489-4ca9-9d6a-13f27fbee7fc) | [Gourish Biradar](https://github.com/gourishbiradar), [Rahul Kumar](https://github.com/Rahul-D78), [Prabhu Navali](https://github.com/pnavali) | [Priyansh Saxena](https://github.com/Transcendental-Programmer) |
| [CNCF – KubeSlice: Implement Dynamic IPAM for the Slice Overlay Network (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6123c24e-41ce-4335-88d1-dbd0f72e3631) | [Gourish Biradar](https://github.com/gourishbiradar), [Rahul Kumar](https://github.com/Rahul-D78), [Prabhu Navali](https://github.com/pnavali) | [Ankit Chowdhury](https://github.com/ani1609) |
| [CNCF – KubeStellar: Developer Relations & Community Growth for KubeStellar UI (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/72839cf1-1b27-4008-aa11-dfea483bd6ee) | [Onkar Shelke](https://github.com/onkar717), [Andy Anderson](https://github.com/clubanderson), [Rishi Mondal](https://github.com/MAVRICK-1), [Aayush Saini](https://github.com/AayushSaini101) | [Sagar Utekar](https://github.com/Sagar2366) |
| [CNCF – KubeStellar: Implement KubeStellar controller logic to map WECs resources (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/7b85c3fc-57ab-451d-a43a-c84251c4bc91) | [Franco Stellari](https://github.com/francostellari), [Rupam Manna](https://github.com/Rupam-It) | [Gaurab Khanal](https://github.com/gaurab-khanal) |
| [CNCF – KubeStellar: Implementing End-to-End Playwright Testing for KubeStellar UI (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/b992256e-ed5f-44f3-8c13-8f3d8726fe00) | [Shivam Kumar](https://github.com/btwshivam), [Andy Anderson](https://github.com/clubanderson), [Rishi Mondal](https://github.com/MAVRICK-1), [Onkar Shelke](https://github.com/onkar717) | [Nupur Shivani](https://github.com/Nupurshivani) |
| [CNCF – KubeStellar: KubeStellar Design System Implementation and Cloud Hosting (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/df6a6816-6c24-4464-98ca-38acc0764f83) | [Saumya Kumar](https://github.com/oksaumya), [Shivam Kumar](https://github.com/btwshivam), [Andrea Velázquez](https://github.com/andreuxxxx), [Kevin Roche](https://github.com/KPRoche) | [Naman Jain](https://github.com/naman9271) |
| [CNCF – KubeStellar: Model Context Protocol and A2A Communication Framework (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/ee612f4c-ddb8-4f80-8692-3c975bc500a3) | [Rishi Mondal](https://github.com/MAVRICK-1), [Andy Anderson](https://github.com/clubanderson), [Onkar Shelke](https://github.com/onkar717), [Shivam Kumar](https://github.com/btwshivam) | [Hemanshu Baviskar](https://github.com/per0x1de-1337) |
| [CNCF – Kyverno: Convert Sample Policies to CEL (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/ae18aaf2-374a-4657-8294-a0066b9a11bd) | [Mariam Fahmy](https://github.com/MariamFahmy98), [Shuting Zhao](https://github.com/realshuting) | [Mohab Yaser](https://github.com/Mohab96) |
| [CNCF – Kyverno: Enhance Documentation for CEL Policies (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6efc64ce-3fd5-4489-b4c0-846f661ecb6b) | [Cortney Nickerson](https://github.com/CortNick), [Luc Chmielowski](https://github.com/lucchmielowski) | [Elizabeth Bassey](https://github.com/Dev-Liz) |
| [CNCF – Kyverno: Support Namespaced CEL-Based Policies (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6ad81eb7-295b-4ec8-b9b4-db20e1f3a346) | [Charles-Edouard Brétéché](https://github.com/eddycharly), [Frank Jogeleit](https://github.com/fjogeleit) | [Dhruv puri](https://github.com/slashexx) |
| [CNCF – Meshery: Relationships for AWS services (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6c0bb714-9858-43b0-9c04-2f4b14d6c263) | [Mia Grenell](https://github.com/miacycle), [Lee Calcote](https://github.com/leecalcote), [Sangram Rath](https://github.com/sangramrath) | [Darshan N](https://github.com/Darshan174) |
| [CNCF – Meshery: Relationships for GCP services (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/ed9d4af5-823a-4127-afdf-643c2b623f22) | [James Horton](https://github.com/hortison), [Lee Calcote](https://github.com/leecalcote) | [Sheikh Mohammad](https://github.com/winkletinkle) |
| [CNCF – Meshery: Solutions architecture for cloud-native deployments (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/a183c51e-22c6-473b-93f4-6c286993e435) | [Rian Cteulp](https://github.com/ritzorama), [Lee Calcote](https://github.com/leecalcote), [Sangram Rath](https://github.com/sangramrath) | [Naman Verma](https://github.com/Namanv0509) |
| [CNCF – OpenCost: Develop MCP Server for Agentic AI interaction with OpenCost (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/3a83e46e-b950-4c57-bfa1-4b44bdadfad6) | [Alex Meijer](https://github.com/ameijer), [Matt Bolt](https://github.com/Mbolt35) | [sneax sneax](https://github.com/sneaxhuh) |
| [CNCF – OpenCost: OpenCost Data Model 2.0 (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/c64774be-9c42-4405-9536-1e77977a5414) | [Alex Meijer](https://github.com/ameijer), [Sean Holcomb](https://github.com/Sean-Holcomb), [Niko Kovacevic](https://github.com/nikovacevic) | [Sparsh Raj](https://github.com/spa-raj) |
| [CNCF – OpenKruise: Adaptive Sidecar Resources in SidecarSet (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6226f066-2de6-4417-b985-6cbcab6163d8) | [Zhao Mingshan](https://github.com/zmberg) | [HrimfaxiYKW HrimfaxiYKW (Colvin-Y)](https://github.com/Colvin-Y) |
| [CNCF – OpenKruise: Enhance Robustness and Observability of Kruise-Game (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/2994906f-deff-4539-bf6d-e767b5cfcc31) | [Qiuyang Liu](https://github.com/chrisliu1995), [Zhongwei Liu](https://github.com/ringtail) | [Wenxue Zhao](https://github.com/ballista01) |
| [CNCF – OpenKruise: Progressive Delivery for Native DaemonSet (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/f8a528a7-4473-4ce5-8cb5-9b6e412d93b0) | [Zhong Tianyun](https://github.com/AiRanthem) | [Marco Ma](https://github.com/marcoma2018) |
| [CNCF – OpenKruise: Promote API Version to v1beta1 (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/7426f5d7-1879-46cc-a933-880ee790d0eb) | [Zhang Zhen](https://github.com/furykerry) | [jian zhihao](https://github.com/PersistentJZH) |
| [CNCF – OpenTelemetry: Developing Guidelines for OTel Survey Analysis and Comms (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/4a1f10ed-82f8-4611-95c4-3bac0b165609) | [Adriana Villela](https://github.com/avillela), [Andrej Kiripolsky](https://github.com/AndrejKiri) | [Ernest Owojori](https://github.com/E-STAT) |
| [CNCF – OpenYurt: Docker Extension for Simplified Deployment (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/d100c331-0f18-4728-9aa2-0c77bb486702) | [Lu Chen](https://github.com/luc99hen), [Bingchang Tang](https://github.com/zyjhtangtang), [Karan karanngi](https://github.com/karanngi) | [Sorabh Preet](https://github.com/sorabhopps) |
| [CNCF – PipeCD: Prepare documentation for PipeCD v1 release (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/cd5b3190-26c8-4b71-8ebc-4b83677bd30e) | [Khanh Tran](https://github.com/khanhtc1202), [Shinnosuke Sawada-Dazai](https://github.com/Warashi), [Yoshiki Fujikane](https://github.com/ffjlabo), [Tetsuya Kikuchi](https://github.com/t-kikuc) | [Eeshaan Sawant](https://github.com/eeshaanSA) |
| [CNCF – Podman Container Tools: Implement flushing of conntrack entries in Netavark (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/07efb861-3c5b-4bc2-9986-593656750ffc) | [Matthew Heon](https://github.com/mheon), [Paul Holzinger](https://github.com/Luap99) | [Shivang K Raghuvanshi](https://github.com/shivkr6) |
| [CNCF – Prometheus: Prometheus Native Summaries (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/6bd5c5e0-25fc-4214-89ca-a48456d477b9) | [Bartek Plotka](https://github.com/bwplotka), [Jonathan Silva](https://github.com/perebaj) | [Naman Parlecha](https://github.com/Naman-B-Parlecha) |
| [CNCF – Prometheus: Prometheus Remote Write 2.0 stability (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/cc7aedbe-d634-4b91-9d18-62df9e7d858b) | [Juraj Michalek](https://github.com/jmichalek132), [Bartek Plotka](https://github.com/bwplotka), [Saswata Mukherjee](https://github.com/saswatamcode) | [Minh Nguyen](https://github.com/pipiland2612) |
| [CNCF – Prometheus: Prototyping Prometheus for exploratory use cases (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/d16f520b-2b77-4eac-bbd9-5c4cc5fdccf5) | [Arthur Silva Sens](https://github.com/ArthurSens), [Amy Super](https://github.com/amy-super) | [Ana Muenz](https://github.com/vampirarte) |
| [CNCF – WasmEdge: Implement Remaining Features of wasmedgeup (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/54acdf6e-e53f-4a18-9b4b-8797da503150) | [Hung-Ying Tai](https://github.com/hydai) | [ARSHDEEP SINGH](https://github.com/Arshdeep54) |
| [CNCF – WasmEdge: Pointer Alignment Checking for WASI Host Functions (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/a0542cf9-a862-4055-8961-d2aede3d91a6) | [YiYing He](https://github.com/q82419) | [Archit Dabral](https://github.com/Minimega12121) |
| [CNCF – WasmEdge: Support Responses API in Llama Nexus (2025 Term 3)](https://mentorship.lfx.linuxfoundation.org/project/31044818-fe9d-478d-b740-5d4c8a4c49c2) | [Michael Yuan](https://github.com/juntao), [Sam Liu](https://github.com/apepkuss) | [Ashish Dalal](https://github.com/ashish-dalal) |

## 总结

- **规模与覆盖面**：本期 27 个 CNCF 项目、60 个带教岗位，从 Cartography 到 WasmEdge，横跨可观测性、网络、安全策略、成本、CI/CD 几个大方向。
- **任务选型有共性**：最成功的几个项目都指向「长期没人愿意维护的脏活」——文档生成器、手工发版、缺失的 E2E 覆盖、没有指标的安全策略。这类任务的交付结果容易验证，也容易沉淀成后续所有人受益的基础设施。
- **导师数量决定成功率**：单人导师的项目（Cilium、WasmEdge）节奏更依赖个人投入；4 人导师组（KubeStellar、KubeArmor、KubeSlice、Kyverno）在答疑和评审上明显更从容。
- **AI 相关岗位显著增多**：Ianvs 的边缘 AI 基准、WasmEdge 的 Responses API、KubeStellar 的 MCP 与 A2A、OpenCost 的 MCP Server，都把「让 AI agent 用自然语言驱动基础设施」当成 2025 年末的明确方向。
- **对申请者的建议**：下一期截止 2026 年 2 月 10 日，选题时优先看项目里那些有明确 issue 编号、能被验证的活，而不是泛泛的「改进文档」。
