# OpenRouter 与 Grafana Cloud 如何为 LLM 驱动的应用带来可观测性

> 原文标题：How OpenRouter and Grafana Cloud bring observability to LLM-powered applications
> 原文链接：https://grafana.com/blog/how-openrouter-and-grafana-cloud-bring-observability-to-llm-powered-applications/
> 发布日期：2026-03-23

---


## 核心要点

- Token 使用量与成本：每个请求都消耗 token，而各模型成本不同。同一个 prompt 发给 GPT-4o 还是 Claude 3.5 Haiku，结果可能差异巨大
- 在 OpenRouter，我们提供一个统一 API，让开发者通过单次集成访问来自 OpenAI、Anthropic、Google、Meta 等供应商的数百个模型
- 状态与错误：请求是否成功、生成为何结束、以及任何错误细节
- 随着大语言模型成为越来越多应用的核心基础设施，团队在一个新的语境里遇到了熟悉的挑战：看不见的东西就无法改进
- 无论你是在多个 AI 供应商之间路由请求、在几十个模型之间管理成本，还是在排查某个 prompt 为什么在生产中一直超时，对 LLM 驱动的系统来说，可观测性都已不再是可选项

## 导读

*Chris Watts 是 OpenRouter 的企业工程负责人，为 AI 应用构建基础设施。此前在 Amazon 工作，并曾是一位创业公司创始人。*（全文分 2 个小节展开。）

---

随着大语言模型成为越来越多应用的核心基础设施，团队在一个新的语境里遇到了熟悉的挑战：看不见的东西就无法改进。无论你是在多个 AI 供应商之间路由请求、在几十个模型之间管理成本，还是在排查某个 prompt 为什么在生产中一直超时，对 LLM 驱动的系统来说，可观测性都已不再是可选项。

在 [OpenRouter](https://openrouter.ai)，我们提供一个统一 API，让开发者通过单次集成访问来自 OpenAI、Anthropic、Google、Meta 等供应商的数百个模型。我们处理负载均衡、供应商回退与模型路由，让团队能专注于构建应用，而不是管理多套 API key 和账单账户。

但能访问模型只是故事的一半。当你在生产中运行 AI 工作负载时，你需要理解这些工作负载表现如何、在花多少钱、在哪里失败。这就是我们构建 [Broadcast](https://openrouter.ai/docs/guides/features/broadcast) 的原因——这项功能会自动把 OpenRouter 请求产生的 trace 发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-openrouter-and-grafana-cloud-bring-observability-to-llm-powered-applications&plcmt=in-text) 这样的可观测性平台，你的应用代码无需任何额外插桩。

本文中，我们将走一遍 Broadcast 与 Grafana Cloud 如何协同工作，并分享一些我们看到的真实用例。

## 为什么 LLM 可观测性与众不同

传统应用监控关注熟悉的信号：HTTP 状态码、响应时间与错误率。LLM 应用也用这些相同信号，但它们还引入了团队需要跟踪的全新维度：

- **Token 使用量与成本**：每个请求都消耗 token，而各模型成本不同。同一个 prompt 发给 GPT-4o 还是 Claude 3.5 Haiku，结果可能差异巨大。
- **模型行为可变性**：同一个 prompt 根据由哪个模型或供应商处理，可能产出不同结果。当你在跨供应商使用回退或负载均衡时，理解"实际是哪个模型服务了这次请求"就很重要。
- **延迟画像**：LLM 的延迟不只是总响应时间。首 token 时间（time to first token）、每秒 token 数与总生成时间，各自讲述了故事的不同部分。
- **非确定性失败**：LLM 请求可能以微妙的方式失败，比如触及速率限制、收到被截断的输出，或者返回了技术上成功但不满足质量预期的响应。

多数团队起初是在自己的应用代码里加日志和指标，但这种方式很快变得难以维护，尤其是在你使用多个模型与供应商时。你真正想要的是构建在基础设施层的可观测性——路由与模型选择实际发生的那一层。

## OpenRouter Broadcast 如何与 Grafana Cloud 协作

OpenRouter Broadcast 会为每个 API 请求自动生成 [OpenTelemetry](https://opentelemetry.io/) trace，并发送到你配置的目的地。无需安装 SDK、无需改代码，也不会给你的请求增加额外延迟。你在 OpenRouter dashboard 里配置一次，此后流经你账户的每个请求都会被追踪。

对 Grafana Cloud，traces 通过标准 OTLP HTTP/JSON endpoint 直接发送到 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=how-openrouter-and-grafana-cloud-bring-observability-to-llm-powered-applications&plcmt=in-text)——一个由开源 [Tempo](https://grafana.com/oss/tempo/?pg=how-openrouter-and-grafana-cloud-bring-observability-to-llm-powered-applications&plcmt=in-text) 驱动的云端追踪后端。每条 trace 都包含遵循生成式 AI 的 OpenTelemetry 语义约定的丰富属性：

- **模型信息**：请求的是哪个模型、实际服务响应的是哪个模型、由哪个供应商处理
- **Token 使用量**：输入 token、输出 token 与消耗的 token 总数
- **时间数据**：请求总时长、首 token 时间与生成速度
- **成本数据**：每个请求的美元成本
- **状态与错误**：请求是否成功、生成为何结束、以及任何错误细节
- **自定义元数据**：你附加到请求上的任何应用相关上下文，例如 user ID、session ID 或 feature flag

一旦 traces 流入 Grafana Cloud，你就可以用 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=how-openrouter-and-grafana-cloud-bring-observability-to-llm-powered-applications&plcmt=in-text) 查询它们、构建仪表盘、设置告警，全都使用你团队已经熟悉的同一个 Grafana Cloud 界面。

你可以一眼看到 OpenRouter traces 的 span 速率、错误率与持续时间：

下图示意 Broadcast 的链路与 trace 中的关键属性：

```
   应用 / SDK                 OpenRouter 平台             Grafana Cloud
   ┌──────────┐  统一 API   ┌──────────────────┐       ┌──────────────────┐
   │ 你的代码 │────────────▶│ 负载均衡         │       │ Cloud Traces     │
   │ (无需    │             │ 供应商回退       │       │ (Tempo OSS)      │
   │  插桩)   │             │ 模型路由         │       │                  │
   └──────────┘             │ ┌──────────────┐ │ OTLP  │ TraceQL 查询     │
                            │ │ Broadcast    │─┼──────▶│ dashboard / 告警 │
                            │ └──────────────┘ │HTTP/  │                  │
                            └──────────────────┘ JSON  └──────────────────┘
                                       │
                                       ▼
                       每条 trace 的属性（GenAI SemConv）
                       · 请求模型 / 实际服务模型 / 供应商
                       · 输入/输出/总 token   · 首 token 时间
                       · 总时长 / 生成速度    · 美元成本
                       · 成功与否 / 结束原因  · 自定义元数据
```

> 💡 **译注**：Broadcast 的思路是**把插桩位置从"应用代码"上移到"路由层"**。传统的做法是每个应用自己装 SDK、自己打点；但如果你已经通过 OpenRouter 这类网关统一访问模型，那么网关天然掌握每次请求的完整信息（用了哪个模型、多少 token、花多少钱、耗时多久），由它来生成 trace 比让每个应用重复插桩更准确也更省事——尤其是"实际是哪个模型服务了这次请求"这一点，只有网关知道。需要注意的边界是：这种方式只能看到**经过网关的那一段**，你自己的业务逻辑、检索、后处理等环节仍然需要应用侧插桩，两者通过 trace 上下文（traceparent）串联才能得到完整链路。文中强调的"不增加延迟"也值得打个问号——trace 生成与导出本身有开销，只是相对于 LLM 推理的秒级耗时来说可以忽略不计。

---

## 总结

**关键结论**

- Token 使用量与成本：每个请求都消耗 token，而各模型成本不同。同一个 prompt 发给 GPT-4o 还是 Claude 3.5 Haiku，结果可能差异巨大
- 在 OpenRouter，我们提供一个统一 API，让开发者通过单次集成访问来自 OpenAI、Anthropic、Google、Meta 等供应商的数百个模型
- 状态与错误：请求是否成功、生成为何结束、以及任何错误细节

**行文脉络**

- 为什么 LLM 可观测性与众不同
- OpenRouter Broadcast 如何与 Grafana Cloud 协作

*（本段由正文结构与核心要点自动整理。）*
