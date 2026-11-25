# HolmesGPT：为云原生时代打造的 Agentic 排障工具

> 原文标题：HolmesGPT: Agentic troubleshooting built for the cloud native era
> 原文链接：https://www.cncf.io/blog/2026/01/07/holmesgpt-agentic-troubleshooting-built-for-the-cloud-native-era/
> 发布日期：2026-01-07
> 原文作者：Aritra Ghosh（Microsoft 高级产品经理）、Natan Yellin（Robusta.dev CEO 兼联合创始人）

---

## 核心要点

- 生产事故最耗时的部分往往不是修复，而是**定位起点**：文档只有一半、runbook 过期、跨 Grafana 与 Application Insights 手工关联，on-call 工程师光找线索就要花掉前 30 分钟。
- HolmesGPT 是专门面向 Kubernetes 与云原生环境的**开源 AI 排障 agent**，2025 年 10 月被 CNCF 接纳为 Sandbox 项目，把遥测数据、LLM 推理和结构化 runbook 三者结合起来做根因分析。
- 它是 **agentic** 的而非聊天机器人：收到问题后自己拆任务列表、自己决定查哪些数据源、自己迭代假设——`holmes ask "Why is my pod in crash loop back off state"` 一条命令就跑完五步。
- 扩展有三个抓手：Toolsets（自定义命令，或通过 **MCP** server 暴露已有工具）、Evals（给模型打分，比准确率/成本/延迟）、Runbooks（把「诊断 DNS 故障」这类经验变成可复用资产）。
- 数据隐私上模型可以本地跑、跑在集群内或跑在云上；所有集成与工具集都是开放的，可沿用现有 runbook 与 MCP server。
- 安装路径不止一条（pip、brew、Helm、CLI、UI），模型侧只要是 OpenAI 兼容的 LLM 即可，凭 API Key 或对应环境变量切换供应商。

## 导读

多数「AI 排障」产品最终退化成一个套了壳的搜索框，因为它们只被动回答你问的问题。HolmesGPT 的差异在于 agentic：它会自己决定去 Prometheus 拉什么、去 K8s 取哪些 event 和日志、看完之后再决定要不要换个假设。这篇文章由 Microsoft 与 Robusta.dev 的作者合写，前半段在描述真实 on-call 的三个痛点，后半段给出架构、五步工作流、一段可用的自定义 toolset 配置，以及参与贡献的五种方式。适合正在评估「要不要把 LLM 接进事故响应流程」的 SRE 与平台团队阅读。

---

只要你排查过一次生产事故，就会知道最难的部分往往不是修复，而是**搞清楚从哪里开始查**。多数 on-call 工程师最后都把大量时间花在拼凑线索、对抗时间压力、把散落各处的数据凑成一个可解释的图景上。下面这些困境，你大概率遇到过一个甚至几个：

- **没有写下来的知识和缺失的上下文：**
  你被拉进一个自己几乎不了解的服务的故障里。最初的负责人已经换了团队，文档只写了一半，「runbook」要么过期要么根本不存在。你花前 30 分钟在找一个见过这个问题的人——运气不好的话，这次是个**新**问题。
- **工具过载与上下文切换：**
  你的屏幕像空管雷达。你在跑监控查询、在 Grafana 和 Application Insights 之间来回切、翻容器日志、滚 trace——同时事故频道里还有人催 ETA。跨工具做数据关联全靠手工，慢且极度消耗精力。
- **复杂度压倒一切与知识缺口：**
  Kubernetes 这类现代云原生系统很强大，但也让排障复杂得多。每一层——节点、Pod、控制器、API、网络、autoscaler——都有自己的故障模式。要有效诊断，你需要在多个领域都有深厚功底，而这即便是资深工程师也未必总能跟上。

这些挑战需要的方案，要能横跨多种信号去看、能回忆过往事故中的模式、并把你引向最可能的根因。

这正是 **HolmesGPT 这个 CNCF Sandbox 项目**可能帮上忙的地方。

HolmesGPT 于 2025 年 10 月被接纳为 CNCF Sandbox 项目。它被设计用来收拾生产排障的混乱——把不同来源的日志、指标和 trace 汇集起来，在其上做推理，并用自然语言给出清晰、有数据支撑的结论。

## HolmesGPT 是什么

[**HolmesGPT**](https://github.com/robusta-dev/holmesgpt/) 是一个面向 Kubernetes 与云原生环境的**开源 AI 排障 agent**。它把**可观测性遥测数据**、**LLM 推理**和**结构化 runbook** 三者结合，用来加速根因分析并给出下一步动作建议。

与静态看板或聊天机器人不同，HolmesGPT 是**agentic** 的：它主动决定要取哪些数据、执行针对性的查询、并迭代修正自己的假设——而这一切都在你的环境内部完成。

## 核心优势

- **AI 原生的控制循环：** HolmesGPT 采用 agentic 的任务列表方法
- **开放架构：** 每个集成与工具集都是开放、可扩展的，可与现有的 runbook 和 MCP server 配合使用
- **数据隐私：** 模型可以本地运行，也可以跑在你的集群内或云端
- **社区驱动：** 依照 CNCF 的开放、互操作、透明原则设计

## 工作原理

当你运行：

```
holmes ask "Why is my pod in crash loop back off state"
```

HolmesGPT 会：

1. **理解意图** → 它识别出你想诊断的是 Pod 重启问题
2. **创建任务列表** → 把问题拆成更小的块，并逐块执行
3. **查询数据源** → 跑 Prometheus 查询、收集 Kubernetes 事件或日志、检查 Pod spec（包括是哪个 Pod）
4. **关联上下文** → 发现最近一次发布更新了镜像
5. **解释并给出修复建议** → 返回一段自然语言诊断和修复步骤

下面是架构的简化示意。这五步不是单向流水线——注意第 5 步之后还有一条回边：证据不够时它不是硬给结论，而是回去补查、修正假设。

{{< figure src="/images/posts/cncf/1382-holmesgpt-agentic-troubleshooting-built-for-the-cloud-native-era/01-agentic-loop.svg"
    caption="HolmesGPT 的 agentic 循环：先理解意图再拆任务列表，逐项查数据源后关联上下文；证据不足则回到查询环节继续收敛，而不是一次性输出答案。" >}}

## 设计上可扩展

HolmesGPT 的架构允许贡献者添加新组件：

- **Toolsets：** 为内部可观测性管道构建自定义命令，或通过 **Model Context Protocol（MCP）** server 暴露已有工具。
- **Evals：** 增加自定义评测，用来给模型的性能、成本、延迟打分
- **Runbooks：** 把最佳实践固化下来（例如「诊断 DNS 失败」或「排查 PVC 分配问题」）。

一个简单的自定义工具示例：

```
holmes:
  toolsets:
    kubernetes/pod_status:
      description: "Check the status of a Kubernetes pod."
      tools:
        - name: "get_pod"
          description: "Fetch pod details from a namespace."
          command: "kubectl get pod {{ pod }} -n {{ namespace }}"
```

> 💡 **译注**：为什么 toolset 用「声明式命令模板」而不是插件代码？因为这里的 `command` 其实就是一条带 `{{ }}` 占位符的命令，模型只负责填参数、不负责执行逻辑——真正跑命令的是 HolmesGPT 运行时。这样带来两个直接后果：一是新增一个数据源不需要写 Python、不需要重新打包发版，改 YAML 即可；二是权限边界很清晰，agent 能做什么完全等于你给它的命令白名单有多大，这把「LLM 乱调 API」的风险收敛成了「命令模板审查」这件可审计的事。

## 开始使用

1. **安装 HolmesGPT**

   安装 HolmesGPT 有四五种方式，最容易上手的其中之一是通过 [pip](https://holmesgpt.dev/installation/python-installation/)。

```
brew tap robusta-dev/homebrew-holmesgpt
brew install holmesgpt
```

[详细的安装指南](https://holmesgpt.dev/installation/cli-installation/)里包含 Helm、CLI 和 UI 的说明。

2. **配置 LLM**（任何 OpenAI 兼容的 LLM），设置 API Key

   多数情况下，这意味着根据模型供应商设置[相应的环境变量](https://holmesgpt.dev/ai-providers/)。

3. **在本地运行**

```
holmes ask "what is wrong with the user-profile-import pod?" --model="anthropic/claude-sonnet-4-5" 
```

4. **探索其他功能**

- GitHub：<https://github.com/robusta-dev/holmesgpt>
- 文档：[holmesgpt.dev](https://holmesgpt.dev/)

## 如何参与

HolmesGPT 完全由社区驱动，欢迎各种形式的贡献：

|  |  |
| --- | --- |
| **方向** | **你可以怎么帮** |
| **集成** | 为你的可观测性工具或 CI/CD 管道添加新的 toolset。 |
| **Runbook** | 把运维经验固化下来，供他人复用。 |
| **评测** | 帮助建立用于衡量 AI 推理准确性与可观测性洞察的基准。 |
| **文档与教程** | 改进上手体验、制作 demo，或贡献操作演示。 |
| **社区** | 参与治理讨论以及 CNCF Sandbox 晋级相关的话题。 |

所有贡献都需遵守 [CNCF 行为准则](https://github.com/cncf/foundation/blob/main/code-of-conduct.md)。

**更多资源**

- [GitHub 仓库](https://github.com/robusta-dev/holmesgpt)
- 加入 CNCF Slack → `#holmesgpt`
- [贡献指南](https://github.com/robusta-dev/holmesgpt/blob/master/CONTRIBUTING.md)

---

## 总结

- **它解决的是「起点问题」而非「修复问题」**：文章开头三个痛点——知识缺失、工具过载、跨层复杂度——本质都是「不知道该看什么」。agentic 拆任务列表的价值就在于把「看什么」这一步自动化。
- **agentic 与聊天机器人的分界线是「谁决定取数」**：静态看板等人来看，聊天机器人等被问；HolmesGPT 自己生成查询、自己判断证据是否充分，这才有可能跑完五步而不需要人中途喂上下文。
- **扩展点设计决定了落地成本**：Toolsets 用 YAML 命令模板而非插件代码，意味着接入内部系统不需要改 HolmesGPT 本身；MCP server 则让已有工具零改造接入，这也是它能兼容既有可观测性栈的关键。
- **私有化是它的卖点之一**：模型可以本地、集群内或云端运行，这对事故数据不能出院子的团队是硬要求。
- **需要注意的边界**：文章给的是架构与上手方式，没有给出准确率基准；Evals 被列为待建设的能力，说明「模型诊断对不对」目前还得靠各团队自己评测。
- 一句话概括：HolmesGPT 把 LLM 放进一个受约束的工具执行循环里，用 runbook 固化经验、用 toolset 划定能力边界，从而把「AI 排障」从演示变成了可审计的流程。
