# 云原生已是 AI 原生：把 AI 工程化到生产可用

> 原文标题：Cloud native is now AI-native: Engineering production-ready AI
> 原文链接：https://www.cncf.io/blog/2026/06/02/cloud-native-is-now-ai-native-engineering-production-ready-ai/
> 发布日期：2026-06-02

---

## 核心要点

- 在 KubeCon + CloudNativeCon Europe（阿姆斯特丹，3 月 23–26 日）上，CNCF 组织了一场圆桌，参与者来自 AWS、Google Cloud、Microsoft 与 solo.io，主题是云原生原则如何让 AI 真正跑进生产。
- 圆桌给出的生产就绪标准有三条：平台成熟度、面向自主 agent 的安全设计、主动参与社区贡献；其中最重要的信号是与 Kubernetes AI Conformance 计划对齐。
- 扩展 AI 工作负载比扩展微服务难得多，因为 AI 负载表现得像巨型单体——需要在大量客户端节点上把多维矩阵初始化进内存。
- 社区正在推进三项改造：Pod Groups（Workload API）把一组 Pod 当成单一故障域、DRA 把专用芯片纳入调度、Inference Gateway 基于 Gateway API 做 prompt 管理与高并发推理。
- AI 改变了工程师的角色：原型取代了 PRD，但也造成评审瓶颈；下一步是 agentic SRE，由 agent 做根因分析与修复，关键决策仍由人拍板。
- 安全边界从容器扫描扩展到模型供应链完整性与非确定性输出的风险，两个重点是一致性评估（Evals）与面向引用的开放标准（如 `llms.txt`）。

## 导读

当所有人都在讨论模型能力时，CNCF 关心的是另一个问题：AI 工作负载要怎么在一个厂商中立、可运维、可审计的基础设施上跑起来。这场圆桌把「生产就绪」拆成了可以对照检查的几条标准，并给出了社区正在推进的具体技术路径——Pod Groups、DRA、Inference Gateway 各自解决一类硬问题。文章后半段谈的是人的部分：当原型取代 PRD、代码生成量爆炸之后，评审成了新瓶颈，而答案指向 agentic SRE。最后一节关于 AI 供应链安全的讨论，尤其是 `llms.txt` 这类「让模型引用可信来源」的开放标准，是当下最容易被忽略的一环。

---

在[阿姆斯特丹 3 月 23–26 日举办的 KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上，CNCF 组织了一场圆桌，汇聚云原生生态的专家，包括 AWS 的 Ellis Tarn、Google Cloud 的 Allan Naim、Microsoft 的 Jorge Palma 以及 solo.io 的 Nina Polshakova。讨论围绕云原生原则如何让 AI 在生产环境中落地展开。与会者分享了向 AI 原生计算迁移的关键结论，强调把 AI 工作负载推进企业生产需要三个核心要素：以平台成熟度为重点的基础性、厂商中立的基础设施，面向自主 agent 的集成式安全，以及主动的社区贡献。

## 我们如何定义 AI 的生产就绪？

当组织满足一套多维度的平台成熟度标准时，才算实现了 AI 的生产就绪。与会者一致认为，最重要的信号是与 [Kubernetes AI Conformance 计划](https://github.com/cncf/k8s-ai-conformance)对齐——该计划定义了大规模服务与训练 AI 所必需的基础原语，并保证跨环境的互操作性。

就绪需要三个关键要素：

- **平台成熟度（Platform Maturity）：** 包括为需要专门环境的研究人员和 Python 用户提供有力支持。
- **安全内建（Security by Design）：** 安全必须从第一天就是优先级，尤其是对 agentic 流程，要确保 agent 运行在一个安全、受治理的框架内。
- **主动的社区贡献（Active Community Contribution）：** 组织应当超越单纯消费工具的阶段，主动帮助推动 CNCF 各特别兴趣小组（SIG）内的下一波创新。

## 为什么扩展 AI 工作负载是个难题？

扩展 AI 工作负载比扩展常规微服务难得多，因为 AI 工作负载表现得像巨型单体。这种困难的根源在于：需要在大量客户端节点上把多维矩阵初始化进内存。标准 Kubernetes 并不是为这类高性能计算任务所需的紧耦合而设计的。

> 💡 **译注**：这里说的「像巨型单体」不是比喻。数据并行训练里，所有 worker 必须在同一时刻持有同一份模型分片并对齐梯度，任何一个是慢节点都会拖住整个作业——这与微服务「一台挂了其余照跑」的假设正相反。也正因为如此，Kubernetes 惯用的「一 Pod 一容器、Pod 之间弱耦合」抽象不够用，才需要 Pod Groups 把一组 Pod 变成单一故障域、需要 DRA 把 GPU/NPU 的拓扑（同一 NVLink 域、同一 NUMA 节点）表达给调度器。换句话说，问题不是算力不够，而是调度器看不见「这些卡必须待在一起」这类约束。

## 云原生社区正在为 AI 重构 Kubernetes 做什么？

生态中的工程师们正在多项关键计划上协作，让 Kubernetes 演进以适应高性能计算，同时避免造出僵化的架构。这些工作包括：

- **Pod Groups（Workload API）：** 该计划把一组 Pod 当作单一故障域处理，确保大规模 AI 矩阵初始化所需的就近性与可靠性。
- **动态资源分配（Dynamic Resource Allocation，DRA）：** DRA 把专用芯片与 GPU 集成进 Kubernetes 调度器，以管理硬件差异、实现高效的 AI 训练与推理。
- **推理网关（Inference Gateways）：** 这类网关利用 Gateway API 标准构建高效的 AI Gateway，帮助处理 prompt 管理与高强度的生成式模型响应。

## AI 如何改变工程师的角色？

AI 正在重塑内部工程角色。原型取代了传统的产品需求文档（PRD）——产品经理开始用 AI 生成的原型来验证想法，然后再写正式文档。然而这种转变造成了一个评审瓶颈：难点在于管理需要人工评审的、海量的生成代码。圆桌给出的判断是，未来会走向 **agentic SRE**——由 AI agent 协助根因分析与修复，同时在关键任务决策上始终保留人的参与。

## 保障 AI 供应链安全

安全如今已超越传统的容器扫描，转向关注模型供应链的完整性，以及非确定性输出带来的风险。社区聚焦两项主要安全工作：

- **一致性评估（Consistent Evaluation）：** 在模型部署到生产之前，实施一致的评估框架（Evals）与护栏。
- **面向引用的开放标准（Open Standards for Citation）：** 投入社区驱动的控制手段，防范通过 prompt 注入实施的远程代码执行。通过遵循 `llms.txt` 这类开放标准与标准化 schema markup，社区确保任何爬取网络的 AI 模型只引用和推荐权威、可信的开源来源。

与会者的结论是：当有人问 AI「我该怎么扩展这个？」，答案应当扎根于开放、可互操作、厂商中立的云原生标准。

---

## 总结

- **生产就绪不是模型指标，而是平台指标。** 圆桌把判断标准落在平台成熟度、安全框架与社区参与上；与 Kubernetes AI Conformance 对齐之所以被当作最强信号，是因为它把「可移植」变成了可验证的清单，而不是厂商口头承诺。
- **AI 负载的扩展性问题本质是调度抽象不匹配。** Pod Groups 解决「一组 Pod 必须同生共死」的故障域问题，DRA 解决「调度器看不见硬件拓扑」的问题，Inference Gateway 解决「推理流量需要 prompt 级治理」的问题——三者各自对应一类旧抽象装不下的需求。
- **原型取代 PRD 的代价转移到了评审。** 生成速度不再是瓶颈，人力评审才是；这也是为什么讨论会自然滑向 agentic SRE——把评审与根因分析的一部分交给 agent，但关键决策仍由人保留。
- **AI 供应链安全的攻击面在模型与引用层，而不只是镜像层。** 容器扫描防的是已知 CVE，prompt 注入与非确定性输出防不住；Evals 提供上线前的门槛，`llms.txt` 这类标准试图影响的是模型「引用谁」。
- **厂商中立是这整场讨论的隐含前提。** 从 Conformance 计划到开放引用标准，CNCF 的立场一贯：让 AI 基础设施的互操作性由开放标准定义，而不是由某家云的能力边界定义。
