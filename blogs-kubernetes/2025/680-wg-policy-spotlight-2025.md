# 聚焦 Policy 工作组

> 原文标题：Spotlight on Policy Working Group
> 原文链接：https://kubernetes.io/blog/2025/10/18/wg-policy-spotlight-2025/
> 发布日期：2025-10-18

---

## 核心要点

- Policy Working Group 已完成使命并停止运作，本文回顾它的工作方式、产出与经验，由三位前联合主席 Jim Bugwadia、Poonam Lamba、Andy Suderman 接受访谈。
- 工作组与 SIG 的关键区别：WG 是**临时**的、有明确生命周期，任务完成后即解散，通常不拥有代码、也不对某一领域负长期责任。
- 主要产出包括：更新 Kubernetes 官方「Policies」文档、发布《Kubernetes Policy Management》与《Kubernetes GRC》白皮书、推动 Policy Reports API（已被 Falco、Trivy、Kyverno、kube-bench 等工具支持）、完成一次 CNCF 政策使用情况调研。
- 工作组与 SIG Auth、SIG Security 密切协作，并在 ValidatingAdmissionPolicy、MutatingAdmissionPolicy 走向 GA 的过程中负责向社区解释它们与 OPA/Gatekeeper、Kyverno 等方案的取舍。
- 最大的现实困难不是技术，而是**持续投入的时间**、共识驱动导致的决策偏慢，以及新成员缺少持续参会就无法建立上下文。

## 导读

策略（policy）在 Kubernetes 里长期处于一种尴尬状态：能力很强，但定义方式五花八门，报告格式各家一套。Policy Working Group 就是为收拾这个局面而生的临时组织，如今它已功成身退。这篇访谈由三位前联合主席回顾了 WG 与 SIG 的分工差异、工作组做过的四件事、以及跨 SIG 协调的方式。后半段聊的是更朴素的部分：时间不够、共识太慢、新人难上手，以及他们怎么应对。对想参与社区、或正在设计内部策略体系的人都有参考价值。

---

*（说明：Policy Working Group 已完成使命、不再活跃。本文回顾它的工作、成果，以及对一个工作组如何运作的观察。）*

在 Kubernetes 这个复杂世界里，策略在集群管理与安全加固中扮演着关键角色。但你有没有想过，这些策略是如何被制定、实现并在整个 Kubernetes 生态中标准化的？为了回答这个问题，让我们回顾一下 Policy Working Group 的工作。

Policy Working Group 曾致力于一项关键使命：给出一个整体架构，既能覆盖 Kubernetes 中现有的策略相关实现，也能容纳未来的策略提案。这个目标既雄心勃勃又不可或缺——建立一个同时惠及开发者与最终用户的通用策略架构。

通过协作的方式，这个工作组努力为常常过于复杂的 Kubernetes 策略世界带来清晰与一致。由于同时关注现有实现与未来提案，他们确保 Kubernetes 的策略图景在技术演进过程中始终保持连贯、易于理解。

本文在前联合主席的帮助下深入回顾 Policy Working Group 的工作，他们是：

- [Jim Bugwadia](https://twitter.com/JimBugwadia)
- [Poonam Lamba](https://twitter.com/poonam_lamba)
- [Andy Suderman](https://twitter.com/sudermanjr)

*访谈者：[Arujjwal Negi](https://twitter.com/arujjval)。*

几位联合主席解释了 Policy Working Group 究竟在做什么。

> 💡 **译注**：Kubernetes 社区里 WG（Working Group）和 SIG（Special Interest Group）常被混为一谈，但治理模型完全不同。SIG 是**长期存在**的领域归口（如 SIG Network、SIG Storage），拥有代码与 OWNERS 权限，对某个子系统的长期质量负责；WG 则是 steering committee 批准设立的**临时跨领域小组**，有明确的 charter 与退出条件，产出通常是文档、白皮书、API 提案，而不是长期维护的代码。理解这一点，才能理解为什么 Policy WG 的成果多半是「规格与共识」，而实现落到了 Kyverno、Gatekeeper 这些具体项目里。

## 介绍

**你好，感谢接受采访！我们先做个自我介绍吧，能否谈谈你自己、你的角色，以及你是如何参与 Kubernetes 的？**

**Jim Bugwadia**：我叫 Jim Bugwadia，是 Nirmata 的联合创始人兼 CEO，Nirmata 提供面向云原生工作负载的安全与合规自动化方案。在 Nirmata，我们从 2014 年 Kubernetes 起步时就在用它。起初我们在商业平台里构建了一个 Kubernetes 策略引擎，后来把它捐赠给 CNCF，成为 Kyverno 项目。我加入 CNCF Kubernetes Policy Working Group，是希望帮助建立并标准化 Kubernetes 策略管理的各个方面，后来成为联合主席。

**Andy Suderman**：我叫 Andy Suderman，是 Fairwinds 的 CTO，Fairwinds 是一家托管 Kubernetes 即服务（Kubernetes-as-a-Service）提供商。我在 2016 年构建一个网页会议平台时开始使用 Kubernetes。我是若干 Kubernetes 相关开源项目的作者和/或维护者，例如 Goldilocks、Pluto 和 Polaris。Polaris 是一个基于 JSON schema 的策略引擎，正是它开启了 Fairwinds 在策略领域的探索，也让我参与到 Policy Working Group 中。

**Poonam Lamba**：我叫 Poonam Lamba，目前在 Google 担任 Google Kubernetes Engine（GKE）的产品经理。我与 Kubernetes 的缘分始于 2017 年，当时我在为一家大型企业构建 SRE 平台，底层是自建的私有云、跑在 Kubernetes 上。当时它彻底改变应用部署与管理方式的潜力吸引了我，于是我埋头学习一切相关知识。此后我有机会为 GKE 构建策略与合规产品，主导并参与 GKE 的 CIS benchmark 工作。我参与 Gatekeeper 项目，参与 Policy-WG 已超过两年，并担任过该组的联合主席。

*以下问题的回答，是几位前联合主席观点的综合。*

## 关于工作组

**有一点连我自己都不清楚：工作组（working group）和 SIG 到底差在哪？能否帮我们理解什么是工作组，以及它和 SIG 有什么不同？**

与 SIG 不同，工作组是**临时性的**，专注于解决特定的、跨领域的问题或项目，可能涉及多个 SIG。它们的生命周期是有定义的，一旦达成目标就会解散。一般来说，工作组不拥有代码，也不对 Kubernetes 项目的某个特定领域承担长期责任。

（想了解更多关于 SIG 的信息，请访问 [Special Interest Groups 列表](https://github.com/kubernetes/community/blob/master/sig-list.md)。）

**你提到工作组会涉及多个 SIG。Policy WG 与哪些 SIG 关系密切，又是如何协调的？**

在我们存在期间，这个组与 Kubernetes SIG Auth 一直紧密协作；更近一些，SIG Security 成立后我们也与其合作。协作方式有几种：我们会在 SIG 会议上定期同步进展与活动，让它们了解我们在做什么；此外我们也利用其他社区论坛保持沟通渠道畅通，确保我们的工作与更广泛的 Kubernetes 生态对齐。这种协作方式帮助我们在整个 Kubernetes 社区中与相关工作保持协调。

## Policy WG

**Policy Working Group 为什么被创建？**

为了支撑广泛的使用场景，我们认识到 Kubernetes 由一套高度声明式、细粒度且可扩展的配置管理系统驱动。我们观察到，一份 Kubernetes 配置清单里可能包含不同部分，而不同干系人关心的部分并不相同：有些部分对开发者至关重要，另一些则更受安全团队关注，或涉及运维考量。鉴于这种复杂性，我们相信，治理这些复杂配置使用方式的策略，是 Kubernetes 走向成功的关键。

我们的 Policy Working Group 正是为研究策略定义及相关制品的标准化而专门设立的。考虑到 Kubernetes 部署中需求的多样性和干系人的多元性，我们认为有必要让策略在整个 Kubernetes 生态中被定义和实现的方式变得更一致、更清晰。

**能否介绍一下你们在组里做了哪些工作？**

我们做了几个与 Kubernetes 策略相关的项目，包括：

- 为 Kubernetes Policy Reports API 编写了一份 Kubernetes Enhancement Proposal（KEP），目标是标准化策略报告在 Kubernetes 生态中的生成与消费方式。
- 开展了一次 CNCF 调研，以更好地理解 Kubernetes 领域中策略的使用情况，帮助了解当时社区的做法与需求。
- 写了一篇论文，指导用户实现容器的 PCI-DSS 合规，帮助组织在 Kubernetes 环境中满足重要的安全标准。
- 还写了一篇论文，说明「把安全左移」能给组织带来什么好处，重点在于把安全措施放到开发与部署流程更早的位置。

**能否谈谈 Policy Working Group 的主要目标，以及一些关键成果？**

Policy WG 的章程是帮助标准化 Kubernetes 的策略管理，并向社区普及最佳实践。

为此我们更新了 Kubernetes 文档（[Policies | Kubernetes](https://kubernetes.io/docs/concepts/policy)），产出了几份白皮书（[Kubernetes Policy Management](https://github.com/kubernetes/sig-security/blob/main/sig-security-docs/papers/policy/CNCF_Kubernetes_Policy_Management_WhitePaper_v1.pdf)、[Kubernetes GRC](https://github.com/kubernetes/sig-security/blob/main/sig-security-docs/papers/policy_grc/Kubernetes_Policy_WG_Paper_v1_101123.pdf)），并创建了 Policy Reports API（[API 参考](https://github.com/kubernetes-retired/wg-policy-prototypes/blob/master/policy-report/docs/api-docs.md)），用统一格式跨工具汇报策略结果。Falco、Trivy、Kyverno、kube-bench 等多个流行工具都支持 Policy Report API。Policy WG 的一个重大里程碑，是把 Policy Reports API 提升为 SIG 级别的 API，或为它找到一个稳定的归宿。

除此之外，随着 [ValidatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) 和 [MutatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/mutating-admission-policy/) 在 Kubernetes 中接近 GA，该 WG 的一个关键目标，是引导并教育社区理解这些内置 API 对象与 OPA/Gatekeeper、Kyverno 等其他 CNCF 策略管理方案之间的取舍和适用模式。

## 挑战

**Policy Working Group 处理过的主要挑战有哪些？**

在 Policy Working Group 的工作中，我们遇到了一些挑战：

- 首要问题之一是**找到持续贡献的时间**。我们很多人有其他职业承诺，很难为工作组的事务稳定投入固定时间。
- 另一个挑战与我们**共识驱动**的模式有关。这种方式能确保所有声音都被听见，但有时会让决策过程变慢。我们重视充分讨论与一致同意，而这偶尔会拖慢项目进展。
- 我们也偶尔遇到成员之间意见不一致的情况。这类情形需要谨慎处理，既要有协作、有产出的氛围，又要照顾到不同视角。
- 最后，我们注意到新加入的成员如果无法持续参加会议，就很难有效贡献。我们工作的复杂性往往需要持续的上下文，这对无法定期参与的人来说是个门槛。

**能否展开讲讲这些挑战？你们是如何发现每一个的？影响是什么？用了哪些策略来应对？**

这些问题没有简单答案，但更多贡献者和维护者会极大缓解压力！总体来说 CNCF 社区很好合作，对新手也非常欢迎。所以，如果外面有人在犹豫要不要参与，我强烈建议先去听一次 WG 或 SIG 会议，哪怕只是旁听。

通常要参加几次会议才能真正听懂讨论，所以即使一开始没全听懂也不必气馁。我们特意强调了这一点，并鼓励新成员先读文档，把它作为参与的起点。

此外，Policy-WG 内部是重视并鼓励不同意见的。我们遵循 CNCF 的核心价值观，在相互尊重的前提下解决分歧。我们也努力为决策设定时间盒（timebox），并明确职责归属，让事情持续推进。

---

关于 Policy Working Group 的讨论就到这里。工作组、尤其是参与本文的几位，希望这能让你对该组的目标与运作方式有所了解。想了解更多关于工作组的信息，可以看[这里](https://github.com/kubernetes/community/blob/master/committee-steering/governance/wg-governance.md)。

---

## 总结

- **WG 与 SIG 的分工要分清**：SIG 是长期领域归口、拥有代码；WG 是临时跨领域小组，产出是规格、白皮书、API 提案，达成目标即解散。判断一个 WG 值不值得投入，先看它的 charter 与剩余寿命。
- **Policy Reports API 是这次工作最可复用的遗产**：它把「策略检查结果长什么样」从各家自定义变成统一 CRD，Falco、Trivy、Kyverno、kube-bench 都支持，做多工具聚合看板时应优先对接它，而不是逐个工具写适配器。
- **内置 API 与第三方引擎是互补而非替代**：ValidatingAdmissionPolicy 覆盖「简单校验、零依赖」的场景，Kyverno/OPA Gatekeeper 覆盖「需要跨资源查询、生成资源、复杂逻辑」的场景。WG 的价值在于把这条边界讲清楚。
- **社区参与的现实门槛是连续性**：共识驱动 + 复杂上下文，意味着「偶尔参加一次」几乎无效。想真正参与，先读文档、再稳定参会几轮，是比较实际的路径。
- **本文属于回顾性质**：WG 已停止运作，文中提到的链接（尤其是 `kubernetes-retired/wg-policy-prototypes`）反映的是归档状态，新项目不要以它为依赖。
