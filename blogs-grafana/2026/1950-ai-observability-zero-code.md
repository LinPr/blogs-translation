# 在 Kubernetes 上为 LLM 与 agent 插桩零代码可观测性

> 原文标题：Instrument zero‑code observability for LLMs and agents on Kubernetes
> 原文链接：https://grafana.com/blog/ai-observability-zero-code/
> 发布日期：2026-03-20

---


## 核心要点

- 广泛的覆盖：该 operator 支持主流 LLM 供应商、向量数据库与 agent 框架，并可通过其插件架构扩展到其它供应商
- 它为运行在 Kubernetes 中的 LLM、向量数据库与 agent 框架提供无缝可观测性
- 快速接入：部署一次 OpenLIT Operator，即可为所有 AI 工作负载插桩，无需修改任何一行代码
- 成本与性能洞察：分布式 trace 捕获 token 使用量、成本、延迟与 agent 步骤序列，让你能优化模型选择与资源分配
- 用大语言模型与 agent 框架构建 AI 服务，往往意味着在 Kubernetes 上运行复杂的微服务

## 导读

广泛的覆盖：该 operator 支持主流 LLM 供应商、向量数据库与 agent 框架，并可通过其插件架构扩展到其它供应商；它为运行在 Kubernetes 中的 LLM、向量数据库与 agent 框架提供无缝可观测性；快速接入：部署一次 OpenLIT Operator，即可为所有 AI 工作负载插桩，无需修改任何一行代码。全文分 1 个小节展开。

---

> **注：**AI 正在改变我们周围的世界。今天，任何人、任何人都可以成为开发者，用 LLM 创建由 LLM 驱动的应用，而用户又可以借助更多 LLM 与之交互。
>
> 可观测性从业者需要适应，并且需要合适的工具。在本系列中，我们将展示如何用 Grafana Cloud 监控 AI 应用，包括[生产中的工作负载](https://grafana.com/blog/ai-observability-llms-in-production?pg=ai-observability-zero-code&plcmt=in-text)、[AI agent](https://grafana.com/blog/ai-observability-ai-agents?pg=ai-observability-zero-code&plcmt=in-text)、[MCP server](https://grafana.com/blog/ai-observability-MCP-servers?pg=ai-observability-zero-code&plcmt=in-text) 以及零代码 LLM（本文）。

用大语言模型与 agent 框架构建 AI 服务，往往意味着在 Kubernetes 上运行复杂的微服务。可观测性至关重要，但在分布式系统里为每个 pod 插桩，很快就会变成维护噩梦。

**OpenLIT Operator** 解决了这个问题：它自动把 OpenTelemetry 插桩注入到你的 AI 工作负载中——无需改代码，也无需重新构建镜像。结合 Grafana Cloud 中的 [AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=ai-observability-zero-code&plcmt=in-text)，你可以在几分钟内监控整个集群的成本、延迟、token 使用量与 agent 工作流。

在本 AI Observability 系列的最后一篇中，我们将展示如何通过组合 OpenLIT Operator 与 Grafana Cloud，轻松为你的 AI 工作负载启用零代码可观测性。

## 为什么零代码插桩很重要

传统可观测性依赖开发者在其应用代码中加入插桩库。但在快速变化的生成式 AI 世界里，你的技术栈可能包含多个模型供应商、agent 框架、向量数据库与自定义工具。让插桩在这些组件上全都保持最新是一项负担。

[OpenLIT Operator](https://docs.openlit.io/latest/operator/overview) 把零代码 AI 可观测性带到 Kubernetes。它自动把 OpenTelemetry 插桩注入并配置进你的 pod，在无需任何代码改动的情况下产出分布式 trace 与指标。由于它构建在 OpenTelemetry 标准之上，它可以与既有的可观测性基础设施集成，并允许你在不同供应商（OpenLIT、OpenInference、OpenLLMetry、自定义）之间切换而无需重新部署应用。

这种零代码方式专为 AI 工作负载设计。它为运行在 Kubernetes 中的 LLM、向量数据库与 agent 框架提供无缝可观测性。你可以跟踪 token 使用量、监控 agent 工作流、测量响应时间、调试 AI 框架交互——全程不碰代码。

### Grafana Cloud 中零代码可观测性的收益

使用 Grafana Cloud 中的零代码可观测性还有多个理由。

- **快速接入**：部署一次 OpenLIT Operator，即可为所有 AI 工作负载插桩，无需修改任何一行代码。
- **广泛的覆盖**：该 operator 支持主流 LLM 供应商、向量数据库与 agent 框架，并可通过其插件架构扩展到其它供应商。
- **厂商中立**：该 operator 构建在 OpenTelemetry 之上，允许你把遥测发往 Grafana Cloud、自建的 OpenTelemetry collector，或任何兼容 OTLP 的后端。
- **成本与性能洞察**：分布式 trace 捕获 token 使用量、成本、延迟与 agent 步骤序列，让你能优化模型选择与资源分配。

下图示意 OpenLIT Operator 的注入机制：

```
   ① 部署一次（集群级）
   ┌─────────────────────────────────────────────────────┐
   │  OpenLIT Operator                                   │
   │  · 监听 pod/工作负载                                │
   │  · 自动注入 OpenTelemetry 插桩                      │
   │  · 按语言/框架选择对应 instrumentation               │
   └───────────────────────┬─────────────────────────────┘
                           │ ② 注入（无需改代码 / 重建镜像）
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │ pod: LLM │      │ pod:     │      │ pod:     │
   │ 应用     │      │ 向量数据库│      │ agent    │
   └────┬─────┘      └────┬─────┘      └────┬─────┘
        └─────────────────┴─────────────────┘
                          │ ③ OTLP 导出（供应商中立）
                          ▼
        ┌─────────────────────────────────────┐
        │ Grafana Cloud AI Observability      │
        │ 或自建 collector / 任意 OTLP 后端   │
        └─────────────────────────────────────┘
```

> 💡 **译注**：零代码插桩在 Kubernetes 上之所以可行，靠的是**准入控制 + 运行时注入**这一机制——operator 在 pod 创建时改写容器配置（注入 init container 或环境变量），把 OpenTelemetry SDK 挂载进去，因此应用镜像本身完全不用动。这与非 Kubernetes 环境下的 auto-instrumentation 思路一致，但 operator 形式的价值在于"集群级策略"：一次部署、按标签匹配选择要注入哪些工作负载，避免了逐服务改代码。文中说的"可在 OpenLIT、OpenInference、OpenLLMetry 之间切换而不重新部署"是关键的可迁移性保证——插桩由 operator 统一注入，换实现只需改 operator 配置。需要留意的代价是**注入的隐蔽性**：代码里看不到插桩，调试时如果不记得这一点，很容易误判行为来源；另外注入的库版本与运行时兼容性由 operator 统一管理，一旦与某个自定义框架冲突，需要在 operator 层面排除而不是改代码。

---

## 总结

**关键结论**

- 广泛的覆盖：该 operator 支持主流 LLM 供应商、向量数据库与 agent 框架，并可通过其插件架构扩展到其它供应商
- 它为运行在 Kubernetes 中的 LLM、向量数据库与 agent 框架提供无缝可观测性
- 快速接入：部署一次 OpenLIT Operator，即可为所有 AI 工作负载插桩，无需修改任何一行代码

**行文脉络**

- 为什么零代码插桩很重要

*（本段由正文结构与核心要点自动整理。）*
