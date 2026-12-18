# 从工作组到 SIG Architecture：聚焦 AI Conformance

> 原文标题：From Working Group to SIG Architecture: spotlight on AI Conformance
> 原文链接：https://kubernetes.io/blog/2026/10/29/sig-arch-ai-conformance-2026/
> 发布日期：2026-10-29
> 原文作者：Frederico Muñoz (SAS Institute)、Kirti Goyal（独立）

---

## 核心要点

- AI Conformance 的路径是「CNCF 项目 → 临时 Working Group → SIG Architecture 常设 subproject」：WG 完成初始目标后已在 [archive/wg-ai-conformance](https://github.com/kubernetes/community/tree/main/archive/wg-ai-conformance) 归档，规范与治理权交给 SIG Architecture。
- 认证平台数量在几个月内从 **18 增长到 31**，期间经历了 KubeCon NA 2025 的首次发布与 KubeCon EU 2026 的更新演讲。
- 应对「AI 变得快、Kubernetes API 要求稳」这对矛盾的办法是**分级毕业模型**：新概念先以 SHOULD（推荐）引入，等 API 稳定且有生态采用后再升为 MUST（强制）。
- 测试点刻意停留在**基础设施层**：例如通过 DRA（Dynamic Resource Allocation）验证加速器支持，而不是绑定某个 AI 框架或模型服务器。
- 正式要求被称为 KAR（Kubernetes AI Requirements），有固定模板；贡献入口是 [kubernetes-sigs/ai-conformance](https://github.com/kubernetes-sigs/ai-conformance)，代码贡献集中在 `test/` 目录的 Go 测试套件。
- 进入 SIG Architecture 意味着重心从「先立标准」转向「把 AI 能力织进 Kubernetes 架构本身」，调度与资源分配等核心原语要为下一个十年的 AI 负载做适配。

## 导读

这是一篇 SIG Architecture 的 spotlight 访谈，受访者是 Janet Kuo（Google）与 Yuan Tang（TensorScale AI），两位都从第一天就参与 AI Conformance。访谈把这条治理路径讲得很清楚：为什么需要它、WG 阶段做成了什么、为什么必须从临时工作组转为常设 subproject、以及一个快速演进的领域如何与「以稳定为设计目标」的 Kubernetes 共存。读者能从中拿到的不只是项目状态，还有 Kubernetes 社区处理「新负载类别」的通用方法论。

---

在这期 SIG Architecture spotlight 中，我们与 [Janet Kuo](https://github.com/janetkuo)（Google）和 [Yuan Tang](https://github.com/terrytangyuan)（TensorScale AI）聊了 AI Conformance 在 Kubernetes 中的历程——从最初的[工作组](https://github.com/kubernetes/community/blob/main/governance.md#working-groups)到作为 subproject 融入 [SIG Architecture](https://www.kubernetes.dev/community/community-groups/sigs/architecture/)。

## 自我介绍

**Frederico Muñoz 与 Kirti Goyal（下称 FK）：Janet、Yuan，感谢你们接受采访。能先介绍一下自己，以及你们是怎么参与进 Kubernetes 的吗？**

**Janet Kuo**：我是 Google 的 Senior Staff Software Engineer，从 2015 年起就是 Kubernetes maintainer，加入社区时我们正冲向 1.0 发布。我最初的工作是编写核心工作负载控制器，那些控制器标准化了应用在 Kubernetes 上的编排方式。今天我以 Co-chair 和 TL 的身份领导 SIG Apps，同时也负责 [AI Conformance 项目](https://www.cncf.io/announcements/2025/11/11/cncf-launches-certified-kubernetes-ai-conformance-program-to-standardize-ai-workloads-on-kubernetes/)。我目前的重点是确保 Kubernetes 仍然是下一代工作负载（例如 AI）的最佳平台。

**Yuan Tang**：我是 TensorScale AI 的联合创始人，我们为世界模型构建 AI 基础设施。在此之前我是 Red Hat 的 Senior Principal Software Engineer，领导 Red Hat AI 平台的开发和上游开源策略。我很早就参与 Kubernetes，方式是促成 Kubernetes 社区与我当时领导的 Kubeflow、Argo、KServe 等项目之间的协作。后来我帮助创建并领导了 [WG Serving](https://github.com/kubernetes-sigs/wg-serving) 和 AI Conformance 项目，推动在 Kubernetes 上运行 AI 工作负载的创新，并加强社区协作。

## 项目、工作组、subproject：AI Conformance 的多种形态

**FK：AI Conformance 最初是一个 CNCF 项目，你是那时候参与进来的吗？**

**Janet Kuo**：其实我从第一天就参与了，因为最初的想法是我提的。当时情况很明显：所有人都开始在 Kubernetes 上跑 AI，但各家厂商用不同的方式搭自己的基础设施栈。我担心生态碎片化，于是写下了最初的 Kubernetes AI Conformance Proposal，拿去 CNCF 领导层争取支持，并启动了 AI Conformance 项目。拿到绿灯之后，我联系了同为 co-chair 的 Yuan Tang、Rita Zhang 和 Mario Fahlandt，把社区聚拢起来。

**Yuan Tang**：是的。我当时是 WG Serving 的 co-chair，[Gateway AI Inference Extension](https://gateway-api-inference-extension.sigs.k8s.io/) 这类倡议很快就获得了关注。社区内部有很强的意愿，想把推理相关的要求纳入 Kubernetes AI Conformance 项目。

**FK：你会如何描述创建 AI Conformance 工作组的动机？**

**Janet 与 Yuan**：创建 Kubernetes AI Conformance [工作组](https://github.com/kubernetes/community/blob/main/governance.md#working-groups)（AI WG）的动机，是在 AI 工作负载快速向 Kubernetes 汇聚的同时，防止生态碎片化。

随着 AI 采用加速，各组织开始在许多不同的 Kubernetes 平台上运行越来越复杂的工作负载，包括分布式训练、大规模推理、GPU 密集型流水线以及新兴的 agentic AI 系统。然而各厂商对 AI 基础设施能力的实现方式各不相同，尤其在 GPU、网络、调度和推理编排方面。这造成了可移植性难题、运维不一致，以及越来越强的厂商锁定担忧。

AI WG 的成立是为了把社区聚拢在以下几件事上：

- 厂商中立的 AI 基础设施标准，
- 可互操作的、基于 Kubernetes 的 AI 平台，
- AI 工作负载一致的运行行为，
- 以及可扩展 AI 部署的共性要求。

**FK：工作组的本质是临时的、以产出为终点：你认为 WG 的主要目标达成了吗？**

**Janet 与 Yuan**：是的，WG 达成了它最初的几个主要目标。

WG 成功地把生态从「碎片化、厂商各自的 AI 基础设施方案」推动到了「共享的、社区定义的 AI 工作负载基线」。

一些具体的成功指标包括：

- 启动 Certified Kubernetes AI Conformance 项目
- 定义正式的 Kubernetes AI Requirements（KAR）
- 获得主要生态参与方的广泛参与
- 在几个月内把认证平台从 18 个增长到 31 个
- 在 AI 工作负载所需的新 Kubernetes 原语上形成共识
- 建立自动化一致性验证的路线图

最重要的是，WG 建立了这样一个共识：AI 工作负载现在是 Kubernetes 的一等用例。

**FK：AI Conformance 在最近的 KubeCon 上被特别强调：这是否反映了 AI 在整个项目中的重要性在上升？**

**Janet 与 Yuan**：是的，AI Conformance 在最近一次 [KubeCon + CloudNativeCon](https://www.cncf.io/kubecon-cloudnativecon-events/) 上的醒目程度，强烈反映了 AI 对整个 Kubernetes 生态而言已经变得多么核心。

几年前，Kubernetes 上的 AI 工作负载还被视为某种专门领域，大多与 ML 平台或 GPU 密集型研究环境相关。变化在于，AI 现在正在成为几乎所有大规模平台运维者的主流基础设施关切。

这种转变自然把 AI 从「跑在 Kubernetes 上的一个应用」提升为「Kubernetes 必须为之优化的核心工作负载类别」。

AI Conformance 倡议反映了这种演进。它表明社区现在认为 AI 基础设施方面的要求——加速器调度、高性能网络、工作负载感知编排、低延迟推理——重要到值得在整个生态层面标准化。

它在 KubeCon 上的可见度也体现了更宏观的战略认知：如果 Kubernetes 要一直是现代基础设施的通用控制平面，它就需要在云、本地和边缘环境里为 AI 工作负载提供一致的基础。

所以强调 AI Conformance 并不只是追逐 AI 热潮；它关乎 Kubernetes 适应工作负载模式的重大转变，并确保生态能整体演进，而不是碎裂成一堆厂商专属的 AI 栈。

## 从工作组到 SIG Architecture subproject

**FK：你会如何描述从 WG 到 SIG 的变化？这是否反映了 AI 需要持续的架构治理？**

**Janet 与 Yuan**：在 Kubernetes 中，工作组本就设计为临时的。我们的 WG 有明确目标：把最初的 Kubernetes AI Conformance 要求发布出去，让认证流程跑起来。达成这些里程碑之后，我们[归档了该 WG](https://github.com/kubernetes/community/tree/main/archive/wg-ai-conformance)，并把 AI Conformance 变成 SIG Architecture 下的一个[常设 subproject](https://github.com/kubernetes/community/tree/main/sig-architecture#subprojects)。

转到 SIG Architecture 确实证明了 AI 需要持续的治理。AI 不是一阵风，也不是一次性工作负载。它已经成为 Kubernetes 每天运行内容的核心部分。由于 SIG Architecture 本就掌管整体 Kubernetes Conformance 与 API 设计原则，把 AI Conformance subproject 放在那里完全合理。这能确保我们的 AI Conformance 要求长期与 Kubernetes 生态的其他部分保持一致。

**FK：那么随着这个变化，你会如何描述该 subproject 的主要目标与工作范围？**

**Janet 与 Yuan**：现在我们是 subproject，主要目标是让 AI Conformance 标准保持最新、厂商中立、且具有标准设定能力。我们希望 Kubernetes 能吸收 AI 基础设施的最新进展，同时让生态对所有人保持公平。当我们发现某个缺口尚无清晰的社区模式时，我们会去培育并形成新的标准来解决它。

## AI Conformance 与 Kubernetes

**FK：AI 基础设施演进极快，而 Kubernetes API 被设计为多年保持稳定。你们是否认为这是个挑战？**

**Janet 与 Yuan**：这确实是个棘手的平衡。AI 变化很快，而 Kubernetes 的设计目标是稳定甚至「无聊」。但我们恰恰是围绕这个张力来构建这个项目的。

第一，我们采用分级毕业模型。当新的 AI 基础设施概念出现时，我们以推荐的 SHOULD 要求引入。这样生态有空间去试验、去就最佳实践达成一致，而不会过早把 Kubernetes 锁死在僵化的 API 上。等这些 API 稳定下来、并且有了生态采用，我们再把它们毕业为强制的 MUST 要求。

> 💡 **译注**：SHOULD/MUST 的分级不是为了留后门，而是为了绕开一个结构性矛盾：Kubernetes 的 API 一旦 GA 就几乎不能改（兼容性承诺），而 AI 领域的硬件形态和能力边界还在快速变化。如果新概念一上来就写进 MUST，等于用一份还没验证的要求去倒逼 API 定型，最后要么规范跟着 API 一起返工，要么生态被卡在一个过早固化的抽象上。先 SHOULD 后 MUST，等价于把「规范」当成 API 的灰度通道：用真实平台的采用度来投票，而不是用评审会的判断来押注。

第二，我们有意把焦点保持在基础设施层。我们测试的是通过 [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)（DRA）支持加速器这类核心能力，而不是陷进具体的 AI 框架或模型服务器里。这让基础平台保持稳定，同时让 AI 工具链能以它需要的速度演进。

**FK：DRA 因为 WG Device Management 的工作而演进成 Kubernetes 的重要部分（对 AI 工作负载尤其如此），SIG Architecture 在它如何被集成进 Kubernetes 上扮演重要角色：你觉得这里有可类比之处吗？具体来说，你认为作为 SIG Architecture 的一部分，未来会更侧重于与演进中的 Kubernetes 架构的集成吗？**

**Janet 与 Yuan**：这里有极强的可类比性。每当我们面对一个庞大复杂、牵涉代码库多个部分、涉及多个 SIG 的挑战时，工作组都是最好的起点。它让来自不同 SIG 的专家聚在一起弄清问题、建立共识。

成为 SIG Architecture 的一部分意味着，未来会更着重关注 AI 能力如何编织进演进中的 Kubernetes 架构。我们不再把 AI 当成一个附加层，而是在看调度、资源分配这些核心 Kubernetes 原语需要如何在基础层面做出适配，以支撑未来十年的 AI 工作负载。

## 结语

**FK：对有兴趣的贡献者来说，参与 AI Conformance subproject 的最佳方式是什么？**

**Janet 与 Yuan**：我们一直在寻找新的贡献者。最简单的起步方式是查看我们的主仓库 [kubernetes-sigs/ai-conformance](https://github.com/kubernetes-sigs/ai-conformance) 并加入我们的[会议](https://www.kubernetes.dev/community/community-groups/sigs/architecture/#meetings)。如果你有兴趣定义新的 AI Conformance 要求，可以直接参与 PR review，或用我们的 [KAR 模板](https://github.com/kubernetes-sigs/ai-conformance/tree/main/kars/NNNN-kar-template)提出自己的要求。如果你想写代码，我们一直需要有人扩展 [`test/` 目录](https://github.com/kubernetes-sigs/ai-conformance/tree/main/test)里的自动化 Go 测试套件。

对于想要认证自家平台的厂商，所有细节都在 [cncf/k8s-ai-conformance](https://github.com/cncf/k8s-ai-conformance)。

**FK：最后还有什么想说的吗？**

**Janet 与 Yuan**：社区聚拢过来的速度让我们非常惊讶。当我们在 [KubeCon NA 2025](https://www.cncf.io/reports/kubecon-cloudnativecon-north-america-2025/) 的主题演讲中首次宣布 AI Conformance 项目时，我们并不确定反响会如何。但等到我们在 [KubeCon EU 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 做更新演讲时，认证平台已经在短短几个月内从 18 个增长到了 31 个。

这样的增长说明业界多么需要一个统一、厂商中立的标准。它让各组织有信心：可以在任何通过认证的 Kubernetes 平台上运行 AI 工作负载，而不会被锁进某个专有栈。

如果你是平台厂商，我们很希望看到你完成认证。如果你是关注 AI 与云原生基础设施交汇点的开发者，欢迎来 SIG Architecture 加入我们！

**FK：太好了，感谢二位带我们走过 Kubernetes 中 AI 与 AI Conformance 的这段旅程。**

---

## 总结

- **治理路径是可复制的模板**：先用 CNCF 项目立项拿到跨厂商背书，再用临时 WG 快速产出第一版要求，成熟后以 subproject 形式挂到常设 SIG 下。跨越多个 SIG、牵涉代码库多处的难题，WG 是最佳起点。
- **稳定性靠分级而不是冻结**：SHOULD → MUST 的毕业机制让规范可以跟着 API 稳定性走，既不阻碍早期试验，也不让未验证的要求固化架构。
- **范围克制是一种设计**：只测基础设施层能力（如 DRA 暴露的加速器支持），不测框架与模型服务器，因此 AI 工具链可以高速演进而不冲击一致性基线。
- **数字最能说明采用度**：几个月内认证平台 18 → 31，比任何定位声明都更能证明「厂商中立、可移植」是真需求。
- **对厂商的直接含义**：通过 [cncf/k8s-ai-conformance](https://github.com/cncf/k8s-ai-conformance) 完成认证，就是在向客户承诺「AI 负载不必绑定专有栈」。
