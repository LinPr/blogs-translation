# 观测你的 AI agent：用 OpenLIT 与 Grafana Cloud 做端到端追踪

> 原文标题：Observe your AI agents: End‑to‑end tracing with OpenLIT and Grafana Cloud
> 原文链接：https://grafana.com/blog/ai-observability-ai-agents/
> 发布日期：2026-03-20

---


## 核心要点

- 质量保障：trace 可以被回放以理解推理错误，而 OpenLIT 中集成的评估工具（例如幻觉检测与有害性分析）提供安全指标
- AI agent 把 LLM 推理与外部工具和动态工作流结合起来，可观测性数据必须作为持续改进的反馈回路
- Grafana Cloud 中的 AI Observability 使用 OpenLIT SDK 自动生成分布式 trace 与指标，为每个 agent 事件提供洞察
- AI Observability 提供五个预置仪表盘，分析整个 AI 栈的响应时间、错误率、吞吐量、token 使用量与成本
- 完整序列可见性：跟随一个请求从用户查询到规划、工具调用、LLM 调用与最终响应的全过程。trace 中的每个 span 都展示 prompt、所选工具与推理链

## 导读

质量保障：trace 可以被回放以理解推理错误，而 OpenLIT 中集成的评估工具（例如幻觉检测与有害性分析）提供安全指标；AI agent 把 LLM 推理与外部工具和动态工作流结合起来，可观测性数据必须作为持续改进的反馈回路；Grafana Cloud 中的 AI Observability 使用 OpenLIT SDK 自动生成分布式 trace 与指标，为每个 agent 事件提供洞察。全文分 2 个小节展开。

---

> **注：**AI 正在改变我们周围的世界。今天，任何人、任何人都可以成为开发者，用 LLM 创建由 LLM 驱动的应用，而用户又可以借助更多 LLM 与之交互。
>
> 可观测性从业者需要适应，并且需要合适的工具。在本系列中，我们将展示如何用 Grafana Cloud 监控 AI 应用，包括[生产中的工作负载](https://grafana.com/blog/ai-observability-llms-in-production?pg=ai-observability-ai-agents&plcmt=in-text)、AI agent（本文）、[MCP server](https://grafana.com/blog/ai-observability-MCP-servers?pg=ai-observability-ai-agents&plcmt=in-text) 以及[零代码 LLM](https://grafana.com/blog/ai-observability-zero-code?pg=ai-observability-ai-agents&plcmt=in-text)。

在本系列的[另一篇文章](https://grafana.com/blog/ai-observability-llms-in-production?pg=ai-observability-ai-agents&plcmt=in-text)中，我们讨论了如何为大语言模型（LLM）调用插桩。这是一个不错的起点，但生成式 AI 工作负载正越来越多地依赖 agent**，**即能够规划、调用工具、推理并自主行动的系统。

而它们的非确定性行为让事故更难以诊断，部分原因是同一个 prompt 可能触发不同的工具调用序列与成本。

AI agent 把 LLM 推理与外部工具和动态工作流结合起来，可观测性数据必须作为持续改进的反馈回路。缺少恰当的追踪，你最终只能猜测 agent 为什么走了某条路径。

在本指南中，你将学习如何用 [OpenLIT](https://github.com/openlit/openlit) SDK 采集 agent 级别的遥测，以及如何用 Grafana Cloud 可视化每一步。

## 为什么可观测性对 agent 重要

传统 APM 覆盖基础设施指标与延迟，但不足以完整地看清你的 agent。Grafana Cloud 中的 [AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=ai-observability-ai-agents&plcmt=in-text) 使用 OpenLIT SDK 自动生成分布式 trace 与指标，为每个 agent 事件提供洞察。

AI Observability 提供五个预置仪表盘，分析整个 AI 栈的响应时间、错误率、吞吐量、token 使用量与成本。在原始指标之外，OpenLIT 还采集 agent 名称、动作、工具调用、token 使用量与错误。这使以下能力成为可能：

- **完整序列可见性**：跟随一个请求从用户查询到规划、工具调用、LLM 调用与最终响应的全过程。trace 中的每个 span 都展示 prompt、所选工具与推理链。
- **成本与 token 跟踪**：每一步都能看到 token 数与 API 成本，便于优化工具选择与模型选择。
- **行为式排障**：agent trace 揭示推理路径与工具使用情况。如果 agent 给出了错误答案，你可以重建这条链，找出它在哪里出错。
- **统一仪表盘与告警**：Grafana Cloud 结合全托管的 [Prometheus](https://grafana.com/docs/grafana-cloud/send-data/metrics/metrics-prometheus/?pg=blog&plcmt=body-txt)、[Tempo](https://grafana.com/docs/grafana-cloud/send-data/traces/?pg=blog&plcmt=body-txt) 与 [Loki](https://grafana.com/docs/grafana-cloud/send-data/logs/?pg=blog&plcmt=body-txt)，在一处呈现 metrics、traces 与 logs，并可对成本阈值或延迟尖峰设置告警。

## Grafana Cloud 中 agent 可观测性的收益

agent 可观测性不只是基础设施监控。借助 OpenLIT 与 Grafana Cloud，你可以获得：

- **可预测的成本**：找出哪个 agent 步骤或工具调用占用了大部分开销，并把简单查询改路由到更便宜的模型。
- **性能优化**：在特定阶段（例如搜索 API 与 LLM 之间）检测延迟尖峰，并相应调整并发或缓存。
- **质量保障**：trace 可以被回放以理解推理错误，而 OpenLIT 中集成的评估工具（例如幻觉检测与有害性分析）提供安全指标。
- **更快的调试**：当 agent 失败时，你有一条 trace 把用户输入、内部推理、外部调用与错误串联起来，根因分析变得直接。
- **面向未来的插桩**：针对 AI agent 的 OpenTelemetry 语义约定仍在演进；使用 OpenLIT 即等于采用这些标准，避免厂商锁定。Grafana Cloud 的集成确保随着约定成熟，你的遥测保持兼容。

下图示意 agent 执行链在 trace 中的形态与成本归属：

```
   用户查询
      │
      ▼
  ┌───────────┐   ┌───────────┐   ┌───────────┐   ┌───────────┐
  │ plan      │──▶│ tool call │──▶│ LLM call  │──▶│ respond   │
  │ 规划      │   │ 工具调用  │   │ 模型推理  │   │ 最终响应  │
  └───────────┘   └───────────┘   └───────────┘   └───────────┘
    token: 少      延迟: 取决于    token: 多       token: 少
                    下游 API      成本: 主要来源
      │               │               │               │
      └───────────────┴───────┬───────┴───────────────┘
                              ▼
                 ┌────────────────────────────┐
                 │ 单条 trace 串起全链路      │
                 │ · 每 span：prompt / 工具 / │
                 │   推理链 / token / 成本    │
                 │ · 失败时可回放重建推理路径 │
                 └────────────────────────────┘
```

> 💡 **译注**：agent 可观测性和 LLM 可观测性的差别在于**多了一层决策**。只观测 LLM 调用，你能知道"这次推理花了多少 token、慢不慢"；观测 agent，你才能回答"它为什么选了这个工具、为什么走了这条路径"。这也解释了为什么文中把"非确定性"放在核心位置：同一个 prompt 两次运行可能产生不同的工具序列，因此对比两次 trace 的差异，比看单次 trace 更能暴露问题（比如某次没走缓存导致成本翻倍）。文中提到的"回放 trace"和 OpenLIT 的幻觉检测都依赖同一基础——span 里记录了完整的 prompt 与推理内容，如果插桩时把 prompt 内容裁掉了，事后就没法重建推理链，这是实施时容易犯的取舍错误。此外要注意成本优化的落点：把简单查询改路由到更便宜的模型，前提是你能按 span 粒度拆分成本，否则只能看到总账单而无法定位到具体步骤。

---

## 总结

**关键结论**

- 质量保障：trace 可以被回放以理解推理错误，而 OpenLIT 中集成的评估工具（例如幻觉检测与有害性分析）提供安全指标
- AI agent 把 LLM 推理与外部工具和动态工作流结合起来，可观测性数据必须作为持续改进的反馈回路
- Grafana Cloud 中的 AI Observability 使用 OpenLIT SDK 自动生成分布式 trace 与指标，为每个 agent 事件提供洞察

**行文脉络**

- 为什么可观测性对 agent 重要
- Grafana Cloud 中 agent 可观测性的收益

*（本段由正文结构与核心要点自动整理。）*
