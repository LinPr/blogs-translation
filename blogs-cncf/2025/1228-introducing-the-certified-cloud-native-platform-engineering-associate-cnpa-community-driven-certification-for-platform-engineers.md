# 推出 CNPA 认证：面向平台工程师的社区共建认证

> 原文标题：Introducing the Certified Cloud Native Platform Engineering Associate (CNPA): Community-Driven Certification for Platform Engineers
> 原文链接：https://www.cncf.io/blog/2025/06/15/introducing-the-certified-cloud-native-platform-engineering-associate-cnpa-community-driven-certification-for-platform-engineers/
> 发布日期：2025-06-15

---

## 核心要点

- CNCF 与 Linux Foundation Education 联合发布 **CNPA**（Certified Cloud Native Platform Engineering Associate）认证，考试为 120 分钟多选题，共 6 个知识域。
- 六个知识域及权重：平台工程核心基础 36%、平台可观测性与安全及合规 20%、持续交付与平台工程 16%、平台 API 与基础设施供给 12%、IDP 与开发者体验 8%、平台度量 8%。
- 认证在 CNCF 平台上公开开发，有 50 多家公司参与输入，强调厂商中立，覆盖自动化、平台 API、可观测性、安全与开发者体验。
- 通过考试可获得 Credly 可验证数字徽章；这是平台工程认证路径的第一步，面向资深从业者的 **CNPE**（Cloud Native Platform Engineer）认证已在开发中。

## 导读

平台工程在最近几届 KubeCon + CloudNativeCon 上从边角话题变成独立 track，CNCF 顺势把这块能力做成了可考核的认证。这篇文章讲清三件事：CNPA 考察什么、为什么此刻推出、以及它是社区如何共建出来的。如果你正在规划团队的能力基线或者准备转岗平台工程，可以直接看六个知识域的权重分配——它就是这份认证对「平台工程师到底该会什么」的官方答案。

---

[CNCF](https://www.cncf.io/) 与 [Linux Foundation Education](https://training.linuxfoundation.org/) 很高兴宣布推出 [**Certified Cloud Native Platform Engineering Associate**](https://training.linuxfoundation.org/certification/certified-cloud-native-platform-engineering-associate-cnpa/) **（CNPA）**认证！

## 为什么是 CNPA，为什么是现在？

在最近几届 KubeCon + CloudNativeCon 上，平台工程真正走到了舞台中央。专门为平台工程设置的 track 和同场活动吸引了创纪录的人流——这清楚地说明，各地的组织都在这个快速演进的领域里寻求清晰的边界与标准。

CNPA 正是为回应这股势头而创建的。它由平台工程师、架构师和教育工作者在 CNCF 生态中公开开发，有 50 多家公司参与，提供了一种厂商中立的方式来验证关键的平台工程技能——覆盖从自动化、平台 API 到可观测性、安全和开发者体验的全部内容。目标是什么？验证那些设计、构建和维护云原生平台的专业人士的知识水平；这些平台帮助团队更快、更安全地交付，同时把开发者从与基础设施搏斗中解放出来，专注于创造价值。

考试由 120 分钟的多选题组成，反映的是当今组织中平台工程的真实样貌。

你将在以下方面接受评估：

- **平台工程核心基础（36%）**：
  覆盖平台工程的基础概念与最佳实践，包括自动化、DevOps、平台架构、基础设施，以及持续集成与交付。
- **平台可观测性、安全与合规（20%）**：
  聚焦如何让平台可观测、安全且合规，涵盖日志、追踪、指标、策略执行和安全软件供应链。
- **持续交付与平台工程（16%）**：
  讲解构建、自动化和维护持续集成与交付流水线的原则与实践，以及事件响应和 GitOps 工作流。
- **平台 API 与基础设施供给（12%）**：
  探讨 API 驱动的平台设计、基于 Kubernetes 的基础设施供给与自动化、自助服务能力，以及 operator 模式。
- **IDP 与开发者体验（8%）**：
  考察平台如何借助 [Backstage](https://backstage.io/) 这类工具、开发者门户和 API 驱动的服务目录来改善开发者体验。
- **度量你的平台（8%）**：
  聚焦如何评估平台的成功与影响，包括团队生产力、平台效率，以及 DORA 指标的使用。

正如 CNCF CTO Chris Aniszczyk 所解释的：

> "随着平台工程迅速占据核心位置，CNPA 认证表彰并认可那些为新一代云原生平台做好准备的工程师——他们能够把基础设施、自动化和开发者体验连接起来，帮助团队规模化地交付软件。CNPA 旨在验证定义当今顶尖平台工程师的那种技术与协作能力的独特组合。" CNCF CTO Chris Aniszczyk 表示。

通过 CNPA 考试后，你会获得一个[可验证的数字徽章](https://www.credly.com/)，用以证明你的成就与对这个领域的投入。

> 💡 **译注**：这里说的是 Associate 级认证，面向"已经具备若干年云原生经验、但不一定是平台团队负责人"的人，所以权重最大的是基础概念（36%）而不是深度架构。CNCF 的认证体系通常按 Associate → Professional 递进（如 CKA → CKS、KCNA → KCSA），CNPA 之后接 CNPE，是把平台工程当成一个可成长的职业梯队来设计，而不是一次性发证。

## 社区共建，社区驱动

从一开始，CNPA 就是在开放环境中构建的，输入来自 CNCF 生态中的平台工程师和组织，尤其是 CNCF Platforms Working Group 与社区。

**特别感谢以下为 CNPA 创建做出贡献的组织：“**Archetypical Software”、“Bloomberg”、“CloudIDR”、“Cloud Native Barcelona”、“Control Plane”、“Datadog”、“Devoteam”、“DevRel As Service”、“Diagrid”、“DojoBits”、“Dynatrace”、“Eficode”、“Empathy.co”、“EPAM”、“Ericsson”、“Fidelity Investments”、“Fixedbyte”、“Github”、“Gojek (GoTo Financial)”、“Harness Inc”、“HashiCorp”、“Itaú Unibanco”、“Infosys”、“InfraCloud Technologies (an Improving company)”、“Krumware”、“Liquid Reply”、“London South Bank University”、“Missing Mass, LLC”、“NatWest Group”、“OD10 Ventures”**、**“Platform Engineering community”、“Red Hat”、“Resizes”、“RX-M”、“Sopra Steria”、“SUSE”、“Testkube”、“Thoughtworks Technologies (India) Pvt Ltd”、“UST”、“Vodafone India pvt Ltd”** 以及许许多多其他组织！

这只是一个开始：CNPA 是新的平台工程认证路径的第一步，面向更高阶的 **Cloud Native Platform Engineer（CNPE）**认证已经在开发中。

## 参与进来

如果你对平台工程充满热情，现在正是了解更多、获取认证并加入讨论的最佳时机。CNPA 印证了我们的社区能够共同达成什么——我们也很期待看到你把它带向何方。

**准备好开始了吗？**[**在此了解 CNPA 的更多信息并报名**](https://training.linuxfoundation.org/certification/certified-cloud-native-platform-engineering-associate-cnpa/)**。**

---

## 总结

- **这是一张"能力边界"清单，而不是技术手册**：六个知识域加起来恰好描述了一个平台团队要交付的东西——底层自动化、上层 API 与自助服务、横切的可观测性与安全，以及用来向业务证明价值的度量。
- **权重即优先级**：基础 + 可观测性/安全两项占 56%，说明考试不指望你精通某个具体产品（Backstage、Argo、Crossplane 都不单独考），而是看你能否把概念落到"团队怎么用起来"。
- **厂商中立是它的卖点也是它的限制**：不绑定任何发行版，代价是深度有限；想证明某个具体栈的实操能力，仍要靠 CKA、CKS 这类动手型认证。
- **CNPA 只是路径的入口**：CNPE 在开发中，说明这套认证打算覆盖从工程师到平台架构师的完整梯队，现在考的人是在为后续的 Professional 级做铺垫。
- **对企业的用法**：把六个知识域当作平台团队的技能矩阵，比直接要求全员拿证更有操作性——先补齐 20% 的可观测性与安全短板，通常收益最大。
