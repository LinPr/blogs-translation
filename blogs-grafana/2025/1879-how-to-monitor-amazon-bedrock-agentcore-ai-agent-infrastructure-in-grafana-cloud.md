# 如何在 Grafana Cloud 中监控 Amazon Bedrock AgentCore 的 AI agent 基础设施

> 原文标题：How to monitor Amazon Bedrock AgentCore AI agent infrastructure in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-amazon-bedrock-agentcore-ai-agent-infrastructure-in-grafana-cloud/
> 发布日期：2025-11-28

---


## 核心要点

- 借助 Grafana Cloud 你能得到一个强大的统一平台，为整个 AWS 生态——从基础设施到应用——提供全面的可观测性
- 经常成为工程工作流与部署流水线的核心组件
- 它为这些 agent 提供 serverless 运行时，把大语言模型（LLM）与数据源和工具集成在一起，而无需你自行管理基础设施
- 这种统一方式简化了复杂的监控挑战，加速了排障，并确保整个 AI 基础设施上的一致运营标准
- 该应用提供了一个专用的预配置仪表盘，以及一组针对 AWS 资源（包括 Bedrock agent）所发指标定制的告警

## 导读

如今的 AI agent 已非常先进，经常成为工程工作流与部署流水线的核心组件。（全文分 2 个小节展开。）

---

然而，运维这类系统常常像是在浓雾中驾船。当某个 agent 报错、变慢或占用过多资源时，工程师会发现自己在漂流，缺少诊断问题所需的航海图。缺乏深度洞察，会让调试、性能调优和成本管理变得不必要地困难。

为解决这个问题，AWS 的托管 AI agent 服务 Amazon Bedrock AgentCore 会发出丰富的遥测数据，你可以用它获得深度的可观测性洞察。

本文将探讨如何利用 OpenTelemetry、Amazon CloudWatch 和 Grafana Cloud 获得完整的端到端可见性。我们将展示如何构建所需的仪表盘，以追踪延迟、token 用量和工具执行可靠性等关键性能与财务指标，让你能自信地驾驭生产中的 AI agent。

> **Note：** 这是关于在 Amazon Bedrock AgentCore 上观测 AI agent 的完整指南的第二部分。本文聚焦基础设施层，而[第一部分](https://grafana.com/blog/2025/11/26/how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud?pg=how-to-monitor-amazon-bedrock-agentcore-ai-agent-infrastructure-in-grafana-cloud&plcmt=in-text)聚焦应用层。

下图示意本文关注的基础设施层监控链路：

```
   ┌───────────────────────┐   CloudWatch    ┌────────────────────┐
   │ Bedrock AgentCore     │────────────────▶│ Cloud Provider     │
   │  · runtime 指标        │                 │ Observability      │
   │  · 容器 / 计算资源     │                 │ (预置仪表盘+告警)  │
   └───────────────────────┘                 └─────────┬──────────┘
                                                       ▼
                                             ┌────────────────────┐
                                             │   Grafana Cloud    │
                                             └────────────────────┘
```

应用层关注"agent 内部怎么跑"，基础设施层关注"承载 agent 的运行时与资源是否健康"，两者互补。

## 什么是 Amazon Bedrock AgentCore？

AWS Bedrock AgentCore 是 AWS 的一项服务，让开发者可以构建和部署生成式 AI agent，简化了那些自动化复杂任务、与用户交互、对数据做推理的应用的创建过程。它为这些 agent 提供 serverless 运行时，把大语言模型（LLM）与数据源和工具集成在一起，而无需你自行管理基础设施。

## 为什么应该用 Grafana Cloud 监控 Amazon Bedrock AgentCore

在 Grafana Cloud 中监控 Amazon Bedrock AgentCore 有诸多优势。

首先，借助 Grafana Cloud 你能得到一个强大的统一平台，为整个 AWS 生态——从基础设施到应用——提供全面的可观测性。这意味着你可以把底层 AWS 基础设施（计算、存储与网络资源）的监控，与所有 Bedrock AgentCore agent 的性能和运营健康度放在一起集中查看。

更关键的是，Grafana Cloud 消除了数据孤岛：你可以把部署在所有不同 AWS 账号、所有 AWS 区域的 agent 指标聚合起来。这种单一窗格的视图，让你能在一处获得对多账号、多区域 agent 部署的整体理解。这种统一方式简化了复杂的监控挑战，加速了排障，并确保整个 AI 基础设施上的一致运营标准。

### 使用 Grafana Cloud 的 Cloud Provider Observability

把监控数据集中到 Grafana Cloud 的另一个显著优势，是你能立即获得开箱即用的可见性。从数据开始流入的那一刻起，你就有预置的、有洞察力的视图可用。具体到监控 Amazon Bedrock AgentCore agent，你可以利用 Grafana Cloud 中 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=how-to-monitor-amazon-bedrock-agentcore-ai-agent-infrastructure-in-grafana-cloud&plcmt=in-text) 应用的强大能力。

该应用提供了一个专用的预配置仪表盘，以及一组针对 AWS 资源（包括 Bedrock agent）所发指标定制的告警。你无需花宝贵时间从零构建仪表盘或手工配置告警规则，而是可以立刻拿到 agent 调用速率、执行延迟和错误等关键性能指标。

这个全面、即用型的监控应用让你能快速评估生成式 AI agent 的健康度、性能与运营状态，确保它们高效运行。

> 💡 **译注**：Cloud Provider Observability 是 Grafana Cloud 针对 AWS/Azure/GCP 的托管集成，它把云厂商的 metrics、logs、traces 与配置信息统一建模成"账户 → 区域 → 资源"的层次视图，因此多账号多区域的聚合查询不需要你自己写 PromQL 拼 label。

---

## 总结

**关键结论**

- 借助 Grafana Cloud 你能得到一个强大的统一平台，为整个 AWS 生态——从基础设施到应用——提供全面的可观测性
- 经常成为工程工作流与部署流水线的核心组件
- 它为这些 agent 提供 serverless 运行时，把大语言模型（LLM）与数据源和工具集成在一起，而无需你自行管理基础设施

**行文脉络**

- 什么是 Amazon Bedrock AgentCore？
- 为什么应该用 Grafana Cloud 监控 Amazon Bedrock AgentCore

*（本段由正文结构与核心要点自动整理。）*
