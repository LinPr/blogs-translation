# 用 OpenLIT 与 Grafana Cloud 监控 Model Context Protocol（MCP）server

> 原文标题：Monitor Model Context Protocol (MCP) servers with OpenLIT and Grafana Cloud
> 原文链接：https://grafana.com/blog/ai-observability-MCP-servers/
> 发布日期：2026-03-20

---


## 核心要点

- 延迟尖峰：当工具响应缓慢时，用户体验会变差。通过考察请求吞吐量以及 95/99 分位延迟分布，你可以判定责任在下游 API 还是 MCP 这一层
- MCP 为 AI agent 与工具 server 之间提供了标准的对话方式，但这层额外引入带来了复杂性
- 安全与合规同样可以通过 MCP 监控实现，方式是审计工具交互并确保协议按预期方式被使用
- Grafana Cloud 中的 AI Observability 开箱即支持 MCP
- 端到端追踪展示一个请求的完整路径——从 agent 经过 MCP server 到每次工具调用——让你精确定位瓶颈与失败点

## 导读

延迟尖峰：当工具响应缓慢时，用户体验会变差。通过考察请求吞吐量以及 95/99 分位延迟分布，你可以判定责任在下游 API 还是 MCP 这一层；MCP 为 AI agent 与工具 server 之间提供了标准的对话方式，但这层额外引入带来了复杂性；安全与合规同样可以通过 MCP 监控实现，方式是审计工具交互并确保协议按预期方式被使用。全文分 2 个小节展开。

---

> **注：**AI 正在改变我们周围的世界。今天，任何人、任何人都可以成为开发者，用 LLM 创建由 LLM 驱动的应用，而用户又可以借助更多 LLM 与之交互。
>
> 可观测性从业者需要适应，并且需要合适的工具。在本系列中，我们将展示如何用 Grafana Cloud 监控 AI 应用，包括[生产中的工作负载](https://grafana.com/blog/ai-observability-llms-in-production?pg=ai-observability-mcp-servers&plcmt=in-text)、[AI agent](https://grafana.com/blog/ai-observability-ai-agents?pg=ai-observability-mcp-servers&plcmt=in-text)、MCP server（本文）以及[零代码 LLM](https://grafana.com/blog/ai-observability-zero-code?pg=ai-observability-mcp-servers&plcmt=in-text)。

大语言模型并不是在真空里工作。它们常常依赖 Model Context Protocol（MCP）server 从外部工具或数据源获取额外上下文。

MCP 为 AI agent 与工具 server 之间提供了标准的对话方式，但这层额外引入带来了复杂性。缺乏可见性时，MCP server 就成了黑盒：你发出请求，然后祈祷某个工具能回答。出问题时，很难判断到底是 agent、server 还是下游 API 失败了。

在本指南中，你将学习如何用 OpenLIT 为 MCP server 插桩，以及如何在 Grafana Cloud 中分析这些 server。

## 为什么 MCP 可观测性很重要

在 agent 系统里，一个 MCP server 可能把工具调用路由到多个服务。可观测性帮你回答这些关键问题：

- **延迟尖峰**：当工具响应缓慢时，用户体验会变差。通过考察请求吞吐量以及 95/99 分位延迟分布，你可以判定责任在下游 API 还是 MCP 这一层。
- **静默失败（Silent failures）**：例如，工具返回部分数据或超时，在没有结构化遥测的情况下通常无人察觉。横跨 agent、MCP server 与外部工具的端到端追踪，能提供诊断这类问题所需的完整上下文。
- **跨服务可见性**：这很重要，因为 MCP 调用会跨越网络与语言边界。比如 OpenTelemetry 会传播上下文，因此在 Python 客户端中启动的 span 能无缝链接到 Node.js 工具 server 中的 span，从而跨系统形成一条连贯的 trace。
- **上下文窗口使用量**：随着 agent 查询更多工具，资源消耗会迅速增长。通过跟踪上下文窗口使用量与内存消耗，你可以为 MCP server 做容量适配（right-size），避免资源过度分配。

Grafana Cloud 中的 [AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=ai-observability-mcp-servers&plcmt=in-text) 开箱即支持 MCP。该方案包含预置仪表盘，覆盖工具性能、协议健康度、资源使用与错误跟踪。

## Grafana Cloud 中 MCP 可观测性的收益

观测你的 MCP server 能带来一系列优势：

- **端到端追踪**展示一个请求的完整路径——从 agent 经过 MCP server 到每次工具调用——让你精确定位瓶颈与失败点。
- **详细的性能指标**，如 `tool_invocation_duration_ms` 与调用次数，帮你识别缓慢或被过度使用的工具，并据此调整资源分配。
- **可扩展性与成本控制**通过上下文窗口与内存使用遥测实现，让你为 server 做容量适配并避免过度配置。由于 OpenTelemetry 使用开放、厂商中立的格式，你的插桩保持可移植；你可以把数据路由到 Grafana、自建 OTLP 栈或任何其它后端，而无需改代码。
- **安全与合规**同样可以通过 MCP 监控实现，方式是审计工具交互并确保协议按预期方式被使用。

下图示意一次 MCP 工具调用跨系统时 span 的传播路径：

```
   Agent（Python）          MCP server（Node.js）      外部工具 / API
   ┌──────────────┐        ┌────────────────────┐     ┌──────────────┐
   │ agent.run    │        │ tool_invocation    │     │ HTTP 请求    │
   │  ┌────────┐  │  MCP   │  ┌──────────────┐  │     │  ┌────────┐  │
   │  │ span A │──┼───────▶│  │ span B       │──┼────▶│  │ span C │  │
   │  └────────┘  │ 协议   │  └──────────────┘  │     │  └────────┘  │
   └──────────────┘        └────────────────────┘     └──────────────┘
        │                          │                        │
        └────────── traceparent 上下文传播（W3C）───────────┘
                          ▼
              ┌───────────────────────────────┐
              │ 同一条 trace：A → B → C       │
              │ 一眼看出慢在 MCP 层还是下游   │
              └───────────────────────────────┘
```

> 💡 **译注**：MCP server 之所以特别值得监控，是因为它在架构里是一个**新出现的中间跳**。以往 agent 直接调 API，慢就是 API 慢；现在多了一层 MCP，链路上多了"协议解释 + 工具路由"这个环节，出问题时责任归属就不再显然——是 agent 选的工具不对、MCP server 转发慢、还是下游 API 真的挂了？只有把上下文（context）从 agent 一路传播到工具调用内部，才能把这三段区分开。文档里提到的 `tool_invocation_duration_ms` 这类指标补足了 trace 看不到的东西：trace 擅长定位"单次请求卡在哪"，指标擅长回答"哪个工具被调用得最多、长期趋势如何"，两者配合才能既排故又做容量规划。另外上下文窗口使用量是个容易被忽略的维度——它不是性能指标而是成本指标，agent 反复查询工具会让 token 消耗线性增长。

---

## 总结

**关键结论**

- 延迟尖峰：当工具响应缓慢时，用户体验会变差。通过考察请求吞吐量以及 95/99 分位延迟分布，你可以判定责任在下游 API 还是 MCP 这一层
- MCP 为 AI agent 与工具 server 之间提供了标准的对话方式，但这层额外引入带来了复杂性
- 安全与合规同样可以通过 MCP 监控实现，方式是审计工具交互并确保协议按预期方式被使用

**行文脉络**

- 为什么 MCP 可观测性很重要
- Grafana Cloud 中 MCP 可观测性的收益

*（本段由正文结构与核心要点自动整理。）*
