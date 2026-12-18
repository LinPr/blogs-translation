# 如何用 Grafana Cloud、OpenLIT 与 OpenTelemetry 监控生产中的 LLM

> 原文标题：How to monitor LLMs in production with Grafana Cloud,OpenLIT, and OpenTelemetry
> 原文链接：https://grafana.com/blog/ai-observability-llms-in-production/
> 发布日期：2026-03-20

---


## 核心要点

- 在生产环境，你必须回答：每个模型到底花了我们多少钱？
- 把一个大型语言模型（LLM）应用从 demo 推进到生产规模的服务，会引出一些与在 notebook 里拿着 API key 玩时完全不同的问题
- 系统是否容易受到 prompt 注入攻击？
- 好消息是，像 Grafana Cloud 这样的现代可观测性工具让你能在一个地方回答这些问题
- 在本指南中，你将学习如何用 OpenLIT SDK 与 Grafana Cloud 中的 AI Observability 为生成式 AI 工作负载搭建端到端的可观测性

## 导读

在生产环境，你必须回答：每个模型到底花了我们多少钱？；把一个大型语言模型（LLM）应用从 demo 推进到生产规模的服务，会引出一些与在 notebook 里拿着 API key 玩时完全不同的问题；系统是否容易受到 prompt 注入攻击？。

---

> **注：**AI 正在改变我们周围的世界。今天，任何人、任何人都可以成为开发者，用 LLM 创建由 LLM 驱动的应用，而用户又可以借助更多 LLM 与之交互。
>
> 可观测性从业者需要适应，并且需要合适的工具。在本系列中，我们将展示如何用 Grafana Cloud 监控 AI 应用，包括生产中的工作负载（本文）、[AI agent](https://grafana.com/blog/ai-observability-ai-agents?pg=ai-observability-llms-in-production&plcmt=in-text)、[MCP server](https://grafana.com/blog/ai-observability-MCP-servers?pg=ai-observability-llms-in-production&plcmt=in-text) 以及[零代码 LLM](https://grafana.com/blog/ai-observability-zero-code?pg=ai-observability-llms-in-production&plcmt=in-text)。

把一个大型语言模型（LLM）应用从 demo 推进到生产规模的服务，会引出一些与在 notebook 里拿着 API key 玩时完全不同的问题。

在生产环境，你必须回答：每个模型到底花了我们多少钱？我们把延迟控制在服务级别目标（SLO）之内了吗？我们是否在无意中返回了幻觉或有毒内容？系统是否容易受到 prompt 注入攻击？

好消息是，像 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 这样的现代可观测性工具让你能在一个地方回答这些问题。在本指南中，你将学习如何用 [OpenLIT](https://github.com/openlit/openlit) SDK 与 Grafana Cloud 中的 [AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=blog&plcmt=body-txt) 为生成式 AI 工作负载搭建端到端的可观测性。

# 为什么用 Grafana Cloud 做 LLM 可观测性？

AI Observability 建立在 Grafana Cloud 可视化与查询 metrics、logs、traces 与 profiles 的能力之上，并针对 AI 工作负载的独特需求做了裁剪。关键能力包括：

- **[统一的 GenAI 监控](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/genai/?pg=blog&plcmt=body-txt)****：**AI Observability 跟踪模型延迟、吞吐量与可用性，并呈现用户 prompt 与补全内容，让开发者理解使用模式。它还提供实时的成本管理与 token 分析，让团队看到消耗了多少输入/输出 token，以及每次调用花了多少钱。
- **[质量与安全评估](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/genai/evaluations/?pg=blog&plcmt=body-txt)****：**该集成在你的 trace 之上增加程序化评估器（programmatic evaluators），让你可以为幻觉创建告警、验证事实准确性、为内容质量评分。它还会监控有害性、偏见以及其它安全问题。这些评估信号可以用来把守部署关卡（gate deployments），并在模型质量漂移时提醒运维人员。
- **全栈可观测性**：除了 LLM 指标，Grafana Cloud（借助 OpenLIT）还监控向量数据库操作、Model Context Protocol（MCP）server 以及 GPU 性能。它跟踪整个 AI 栈的查询延迟、资源利用率与协议健康度。此外还有覆盖五大关键领域的预置仪表盘：GenAI 可观测性、GenAI 评估、向量数据库可观测性、MCP 可观测性与 GPU 监控。
- **厂商中立的插桩**：该集成依赖 [OpenTelemetry](https://opentelemetry.io/)，因此你可以把 traces 与 metrics 导出到任何后端。Grafana Cloud 提供托管的 OpenTelemetry Protocol（OTLP）网关以及全托管的 [Prometheus](https://grafana.com/docs/grafana-cloud/send-data/metrics/metrics-prometheus/?pg=blog&plcmt=body-txt) 与 [Tempo](https://grafana.com/docs/grafana-cloud/send-data/traces/?pg=blog&plcmt=body-txt) 服务，无需自己运行可观测性栈。

下图示意生产级 GenAI 可观测性覆盖的四层对象：

```
  ┌──────────────────── 应用/调用层 ────────────────────┐
  │ prompt / completion · 模型延迟 · 吞吐 · token 成本  │
  └───────────────────────┬─────────────────────────────┘
                          ▼
  ┌────────────────── 质量与安全层（评估器）────────────┐
  │ 幻觉检测 · 事实准确性 · 有毒/偏见 · 质量评分        │
  │ → 可作为部署关卡，也可对质量漂移告警                │
  └───────────────────────┬─────────────────────────────┘
                          ▼
  ┌────────────── 依赖层（AI 栈的其它组件）─────────────┐
  │ 向量数据库查询 · MCP server 协议健康 · GPU 利用率   │
  └───────────────────────┬─────────────────────────────┘
                          ▼
  ┌────────────── 传输层（可移植性保障）────────────────┐
  │ OpenTelemetry / OTLP → 托管 Prometheus + Tempo     │
  │ 换后端不改插桩代码                                  │
  └─────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇把"LLM 可观测性"拆成了四种性质不同的任务，值得区分清楚。**性能与成本**（延迟、吞吐、token）是传统可观测性的延伸，用指标和 trace 就能解决；**质量与安全**（幻觉、有毒、准确性）则不是监控问题而是评测问题——它需要对输出内容打分，因此文中特别提到"程序化评估器（programmatic evaluators）"挂在 trace 之上，把评测结果变成可告警的时间序列，这样"模型质量漂移"才能像延迟升高一样被自动发现，而不是靠人抽查。**依赖层**（向量库、MCP、GPU）容易被漏掉，但往往才是慢和贵的真实来源。**传输层**决定的是可迁移性：用 OTLP 导出意味着今天用 Grafana Cloud，将来换后端不必重写插桩。四层里最容易被低估的是第二层，因为它需要额外写评估逻辑并付出额外的推理成本（评估本身也要调模型）。

---

## 总结

**关键结论**

- 在生产环境，你必须回答：每个模型到底花了我们多少钱？
- 把一个大型语言模型（LLM）应用从 demo 推进到生产规模的服务，会引出一些与在 notebook 里拿着 API key 玩时完全不同的问题
- 系统是否容易受到 prompt 注入攻击？

*（本段由正文结构与核心要点自动整理。）*
