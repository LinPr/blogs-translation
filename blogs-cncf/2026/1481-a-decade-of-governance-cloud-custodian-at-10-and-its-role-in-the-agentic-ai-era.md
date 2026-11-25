# 治理的十年：Cloud Custodian 十周年，以及它在 agentic AI 时代的角色

> 原文标题：A decade of governance: Cloud Custodian at 10 and its role in the agentic AI era
> 原文链接：https://www.cncf.io/blog/2026/05/12/a-decade-of-governance-cloud-custodian-at-10-and-its-role-in-the-agentic-ai-era/
> 发布日期：2026-05-12
> 原文作者：Kapil Thangavelu（Cloud Custodian 创建者，Stacklet 联合创始人兼 CTO）

---

## 核心要点

- Cloud Custodian 是 CNCF **孵化中**项目，一个无状态策略引擎，用统一 DSL 覆盖公有云、Kubernetes 与 IaC 的 FinOps、安全与合规策略。
- 十周年的意义在于定位转变：从「云管理工具」变成 **AI 时代的基础成本优化与安全层**。
- 三个关键能力对应 agentic AI 的三个风险：自动化护栏（管住 AI 生成的资源）、实时执行（把成本与安全的风险窗口压到部署瞬间）、厂商中立（跨 AWS/Azure/GCP/OCI/K8s/Terraform 一致治理）。
- 核心机制是**声明式策略 + 修复动作**：用户描述期望状态，引擎负责执行与持续纠正，无状态设计让它能管成千上万个资源而不背状态管理开销。
- 十年生产使用沉淀出**数千条**社区验证过的 policy action 与 filter，这是它相比新工具的实质优势。
- 面向 AI 生成代码的核心论点：AI agent 出代码的速度已经超过人类审阅的速度，治理必须变成自动化的安全网。

## 导读

Cloud Custodian 满十岁，作者没有写成一篇回忆录，而是回答一个更尖锐的问题：当 AI agent 开始自己生成并部署基础设施代码时，一个十年前为「人类点控制台」设计的治理工具，为什么反而变得更重要？答案是治理的重心从「事后审计」移到了「部署瞬间拦截」。文章把三个能力（护栏、实时性、厂商中立）对到 AI 负载的三个风险上，并给出 FinOps 场景的具体例子——闲置训练任务、GPU 机队、过大的存储层级。想理解「治理即代码」在 AI 时代怎么落地，这篇是最短的入口。

---

[Cloud Custodian](https://cloudcustodian.io/) 是什么？它是一个开源、无状态的策略引擎，通过统一的 DSL 管理公有云环境、Kubernetes 以及基础设施即代码（IaC）。作为 CNCF 的孵化中项目，它让组织可以跨多个云厂商定义并强制执行面向 FinOps、安全和合规的策略。

## **为什么 Cloud Custodian 的十周年此刻值得一说**

到达十年的里程碑之所以重要，是因为 Cloud Custodian 已经从一款云管理工具，转变为 AI 时代基础性的成本优化与安全层。随着 agentic AI 兴起——自主 agent 会生成并部署基础设施代码——实时、自动化的治理已经成为必需品。除了 agent 生成的代码，GPU 机队、模型服务端点、训练流水线这类 AI 负载同时带来了更大的安全攻击面和显著更高的成本敞口，未受治理资源的风险比以往任何时候都高。

**为什么 Cloud Custodian 对 AI 治理不可或缺**

- **自动化护栏**：当 AI agent 管理基础设施时，Cloud Custodian 提供所需的结构化、可编程边界，**也同样适用于高成本 AI 负载（如 GPU 机队和模型服务端点）被创建的场景**。
- **实时执行**：它在 AI 生成的资源被部署的那一刻就落实组织与行业最佳实践，从而关闭成本与安全的风险窗口。
- **厂商中立**：项目保证在 AWS、Azure、GCP、Oracle Cloud、Kubernetes 和 Terraform 上一致的治理，避免在复杂 AI 工作流中出现成本或安全态势的碎片化。

走到十年，是对那些把 Cloud Custodian 建成「治理即代码」基础工具的维护者与贡献者社区的致敬。随着我们进入 AI 驱动的自动化时代，这个项目提供透明、可编程护栏的能力，保证了即便代码由机器生成，它仍然遵守人类定义的安全与效率标准。

## **Cloud Custodian 如何赋能云原生生态**

Cloud Custodian 与 CNCF 的原则一致：聚焦声明式自动化与社区驱动的创新。

- **声明式策略**：用户描述云资源的期望状态，引擎负责执行。
- **动作与修复**：不止于检测，Cloud Custodian 通过可定制的修复工作流去修复和预防问题——在 AI 规模环境的速度与复杂度下，这一点至关重要。
- **可扩展性**：为高速变化的环境而设计，它能管理成千上万个资源，而不必承担有状态管理的开销。
- **久经验证的可靠性**：十年生产使用沉淀出一个健壮的库，内含数千条经社区验证的 policy action 和 filter。

## **关于 Cloud Custodian 的常见问题**

### **Cloud Custodian 如何帮助成本管理？**

它用策略消除闲置或配置不足的资源来减少浪费，包括闲置的训练任务与 GPU 机队。它也能阻止代价高昂的错误配置，例如过大的存储层级，从而让云环境保持高效且治理良好。

### **Cloud Custodian 能兼容多云吗？**

可以，它提供统一的 DSL 来管理 AWS、Azure、GCP 和 OCI 上的资源，为组织策略提供单一事实来源。

### **为什么 Cloud Custodian 与 AI 生成的代码有关？**

AI agent 交付代码的速度可以超过人类审阅的速度。Cloud Custodian 充当一道自动化的安全网，确保所有由机器部署的基础设施都遵守安全与合规规则，并在代价高昂的错误配置变成安全缺口或预算超支之前抓住它们。

> 💡 **译注**：为什么一个「无状态」的策略引擎反而是 AI 时代的优势？因为 agent 生成资源是突发、并行、且没有人类审批节奏的，如果治理系统自己需要维护状态（例如记录「哪些资源已被检查过」），那么每次新增云账号、新增区域、新增集群都要同步状态，状态本身就成了漂移源和审计盲区。无状态设计让 Cloud Custodian 每次运行都从云 API 重新枚举资源、重新求值策略，输出只取决于「当前真实状态 + 策略文本」——这与 GitOps 的「持续对账」思想同构，也让策略可以像代码一样被 review、被版本化、被回滚。

## **社区下一步可以做什么**

为庆祝这个里程碑并了解 Cloud Custodian 如何适配最新的行业变化，我们鼓励社区使用以下资源：

- **阅读完整公告**：[An Open Source Project Turns 10 and Finds Itself Tailor-Made for the Agentic AI Era](https://www.fastforward.blog/an-open-source-project-turns-10-and-finds-itself-tailor-made-for-the-agentic-ai-era/)
- **查看文档**：访问 [cloudcustodian.io](https://cloudcustodian.io/) 获取技术指南。
- **参与贡献**：在 [Cloud Custodian GitHub 仓库](https://github.com/cloud-custodian/cloud-custodian)加入维护者与贡献者。

祝贺让过去十年成为可能的贡献者们。敬这十年的治理，也敬前方的路。

## 总结

1. **定位变了**：Cloud Custodian 从「云资源管理工具」升级为 AI 时代的成本与安全底座，理由不是功能变多，而是资源的生产者从人变成了 agent。
2. **治理必须前移到部署瞬间**：实时执行把风险窗口从「下次审计」压到「资源创建的那一刻」，这是 agentic AI 场景下被动审计无法替代的。
3. **三个风险对应三个能力**：AI 生成代码 → 自动化护栏；AI 负载的高单价（GPU、模型端点、训练任务）→ 实时成本拦截；多云多编排器 → 统一 DSL 的厂商中立。
4. **无状态 + 声明式是它的结构性优势**：不维护自身状态，就不会引入新的漂移源，策略可以和其它基础设施一样被版本化、review 与回滚。
5. **生态沉淀是护城河**：十年生产使用留下的数千条 policy action 与 filter，是新工具短期内补不齐的部分。
6. 一句话：当写代码的可能是机器时，唯一还能约束机器的就是被写成代码的治理。
