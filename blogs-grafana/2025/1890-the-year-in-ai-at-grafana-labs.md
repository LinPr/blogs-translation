# Grafana Labs 的 AI 这一年

> 原文标题：The year in AI at Grafana Labs
> 原文链接：https://grafana.com/blog/the-year-in-ai-at-grafana-labs/
> 发布日期：2025-12-17

---


## 核心要点

- 事实上，它最近定位并解决一起内部事故的速度，比我们自己的值班工程师快了 3.5 倍！
- 它并行收集证据、生成发现与假设，从而给出可执行的处理与修复建议
- 近几个月我们加入了对这些服务的支持
- 除了这些集成，我们还加入了对 Cursor Cloud Agents 的支持，把遥测信号与写代码连起来
- 你可以用这项方案洞察 AI 模型的每一处细节，从性能瓶颈到异常检测，全部在统一的 Grafana 界面内完成

## 导读

[Assistant Investigations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/introduction/investigations/?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 目前处于公开预览阶段，它协调一群专门的 AI agent 来分析你的可观测性栈，深入你的 metrics、logs、traces 和 profiles，找出异常并逐步构建出系统的全貌。它并行收集证据、生成发现与假设，从而给出可执行的处理与修复建议。而且由于它直接嵌入在 Grafana Assistant（我们专为 Grafana 打造的 AI 聊天机器人）之中，你能获得无缝、受引导的复杂事故处理工作流。（全文分 1 个小节展开。）

---

到目前为止，Assistant Investigations 的表现令人满意。事实上，它最近[定位并解决一起内部事故的速度，比我们自己的值班工程师快了 3.5 倍](https://grafana.com/blog/2025/11/17/a-tale-of-two-incident-responses-how-our-ai-assist-helped-us-find-the-cause-3-5x-faster/?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text)！

### 在 Grafana Cloud 各能力之间连线

为了让 Assistant 更强大，我们一直在努力把它与 Grafana Cloud 的其他功能集成，以简化你配置环境和监控各类资源的工作。

近几个月我们加入了对这些服务的支持：

- **[Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/introduction/?pg=blog&plcmt=body-txt)：** Fleet Management 是我们大规模管理 collector 的首选功能，现在你可以用自然语言询问你的 pipeline、读取配置、创建新配置或更新现有配置。
- **[Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)：** Assistant 可以帮助你在我们的 OpenTelemetry Collector 发行版中创建和更新配置。把它与 Fleet Management 集成结合，排查配置问题变得前所未有的容易。
- **[Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt)：** 这是我们最受欢迎的方案之一，因为它在监控 Kubernetes 资源方面非常强大，但这种强大也可能带来复杂度挑战。现在，你可以让 assistant 用大白话解读任意给定面板中的信息。你也可以用它调查任何 Kubernetes 对象，加速事故响应。
- **[Knowledge Graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=blog&plcmt=body-txt)：** 知识图谱使用自动发现来构建一个动态网络，表示你的基础设施与应用组件，让你知道东西为什么坏。Assistant 可以把这些数据作为你环境特有的上下文，把复杂的根因分析变成一次受引导的对话，从而更快解决。
- **[Alerting](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/?pg=blog&plcmt=body-txt)：** Grafana Assistant 在 Web 端和 Slack 中都具备了告警能力。无论何时何地，在桌面或手机上询问正在触发的告警、告警规则、contact points、通知策略等等。这让你比以往更快地开始排障并找到根因。
- **[接入任意远程 MCP server](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/mcp/?pg=blog&plcmt=body-txt)**：Grafana Assistant 构建在我们的开放基础之上。你可以把任何工具的任意远程 MCP server 接入 Grafana Assistant 与 Assistant Investigations，以丰富你的可观测性设置。你也可以让 Assistant 在别处替你执行动作，例如在 GitHub 中。如果你在服务中发现问题，可以很容易地用 GitHub MCP server 提出 issue。
- **[Slack 中的 Grafana Assistant](https://grafana.com/whats-new/2025-10-08-grafana-assistant-for-slack-is-now-in-private-preview/?pg=blog&plcmt=body-txt)**：Grafana 的专业能力现在延伸到了 Grafana 之外！直接在 Slack 里与 Grafana Assistant 对话，与同事就问题实时协作。

除了这些集成，我们还加入了对 **[Cursor Cloud Agents](https://cursor.com/docs/cloud-agent)** 的支持，把遥测信号*与*写代码连起来。你可以让 Grafana Assistant 或 Assistant Investigations 分析一个问题，并让它启动一个 Cloud Agent 提出修复用的 pull request。

下图示意 Assistant 的集成版图：

```
                  ┌───────────────────────────┐
                  │  Grafana Assistant        │
                  │  （Web / Slack / MCP）    │
                  └─────────────┬─────────────┘
        ┌───────────┬───────────┼───────────┬────────────┐
        ▼           ▼           ▼           ▼            ▼
  Fleet Mgmt   Alloy 配置   K8s Monitor  Knowledge    Alerting
   / pipeline               / 对象调查    Graph       / 规则与通知
        └───────────┴───────────┴───────────┴────────────┘
                                │
                                ▼
                  外部动作：GitHub issue / Cursor PR
```

Assistant 既是"读遥测"的入口，也是"触发动作"的出口，MCP 是打通外部的标准插槽。

## 观测所有 LLM

在努力强化我们自己的 assistant 的同时，我们也开发了专门用于监控其他 LLM 的工具。AI Observability 是 Grafana Cloud 中的一项方案，它利用 OpenLIT——一个为监控、诊断和优化生成式 AI 系统而设计的开源 SDK。

你可以用这项方案洞察 AI 模型的每一处细节，从性能瓶颈到异常检测，全部在统一的 Grafana 界面内完成。看看我们最近关于[监控 Amazon Bedrock AgentCore](https://grafana.com/blog/2025/11/26/how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud/?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 的博客，了解今天就能怎么用起来。

> 💡 **译注**：MCP（Model Context Protocol）是给 LLM/agent 提供工具与数据访问的标准协议。这里的价值在于"反向使用"——把 Grafana 的可观测性能力封装成 MCP server 暴露给外部 agent，或把外部工具（GitHub 等）作为 MCP server 接入 Assistant，从而不必为每个工具单独写集成。

---

## 总结

**关键结论**

- 事实上，它最近定位并解决一起内部事故的速度，比我们自己的值班工程师快了 3.5 倍！
- 它并行收集证据、生成发现与假设，从而给出可执行的处理与修复建议
- 近几个月我们加入了对这些服务的支持

**行文脉络**

- 观测所有 LLM

*（本段由正文结构与核心要点自动整理。）*
