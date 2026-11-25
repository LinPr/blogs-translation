# 用 OpenTelemetry 与 Grafana Cloud 做 LLM 可观测性的完整指南

> 原文标题：A complete guide to LLM observability with OpenTelemetry and Grafana Cloud
> 原文链接：https://grafana.com/blog/a-complete-guide-to-llm-observability-with-opentelemetry-and-grafana-cloud/
> 发布日期：2024-07-19

---


## 核心要点

- 1. 向 LLM 提供方（例如 OpenAI）发起请求的频率如何？
- 1. 发往 LLM 提供方的请求会不会引发限流问题？
- 1. 支持机器人给出的回答是否有帮助、准确？
- 1. 用户都在问支持机器人什么？
- OTLP headers 示例：Authorization=Basic%20&lt;base64_encoded_Instance_ID_and_API_Token

## 导读

在技术世界快速演进的今天，变化是恒常的——而当今最能体现这一点的，莫过于围绕大语言模型（LLM）涌现的大量新特性与进展。它们驱动着从聊天机器人到高级 copilot 的各种应用。随着这些 LLM 与应用日益复杂，它们能否良好、可靠地工作将变得至关重要。这正是可观测性的用武之地——借助 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=a-complete-guide-to-llm-observability-with-opentelemetry-and-grafana-cloud&plcmt=in-text)（使用 [OpenLIT](https://github.com/openlit/openlit)）来实现。（全文分 7 个小节展开。）

---

让我们探讨为何监控 LLM 应用如此重要，以及如何用 OpenTelemetry、Grafana Cloud 与 OpenLIT（一个基于 OpenTelemetry 构建的开源 LLM 可观测工具）更轻松地做到。

## LLM 应用是如何工作的？

在深入 LLM 可观测性之前，我们认为有必要先退一步，为还不太熟悉这个领域的人讲清楚，这类应用到底包含什么。

想象一个像 ChatGPT 这样的应用，它是一个由 LLM（例如 GPT-3.5）驱动的聊天机器人。当你向 ChatGPT 提一个问题，它会处理你的输入并给出相应回答。

以下是幕后所发生事情的简化拆解：

- **User input**：用户输入提示或问题。
- **Processing**：后端应用（通常用 Python 编写）把这个请求发给语言模型。
- **Response**：模型处理输入并返回回答。
- **Display**：回答显示在聊天界面中呈现给用户。

## 为什么可观测性对 LLM 应用很重要

可观测性帮助你理解 LLM 应用内部正在发生什么。以下是它能帮助回答的一些关键问题：

1. *向 LLM 提供方（例如 OpenAI）发起请求的频率如何？*

- 跟踪**请求频率**有助于管理用量、避免意外成本。

1. *拿到回答需要多长时间？*

- 监控**响应时间**确保应用运行高效，并帮助识别延迟问题。

1. *发往 LLM 提供方的请求会不会引发限流问题？*

- 观察**请求速率**可以避免因超出速率限制而导致的服务中断。

1. *支持机器人给出的回答是否有帮助、准确？*

- 评估**回答质量**有助于提升用户满意度，并识别模型性能问题。

1. *在生产环境运行 LLM 特性要花多少钱？*

- 跟踪**成本**有助于预算管理与扩容决策。

1. *LLM 是从什么时候开始给出无关或错误回答（幻觉）的？*

- 及早发现**异常**让你能及时处置。

1. *用户都在问支持机器人什么？*

- 分析**用户查询**有助于理解用户需求，并改进机器人的回答。

## 为什么 OpenTelemetry（以及 Grafana Cloud）是正确的选择

OpenTelemetry 是一个开源的、用于可观测性的框架。它以厂商中立的方式收集并导出监控数据，为数据收集与处理设立标准。它特别适合 LLM 应用，因为它能与许多监控工具（例如 Grafana Cloud）协作。

对 LLM 应用而言，跟踪操作的序列（trace）至关重要。在使用 LangChain 或 LlamaIndex 这类编排框架时尤其如此。trace 有助于理解工作流，让调试与根因分析更直接、更有效。

Grafana Cloud 同样构建在开源框架之上，并拥有庞大的数据源与集成生态——包括 OpenTelemetry——你可以借此统一并关联分散的 LLM 数据。此外它是可组合的，因此你可以依赖 Grafana Cloud Traces，也可以带上自己的 trace 工具。

另外，Grafana 提供可定制的仪表盘，让你的遥测数据活起来。无论你是在跟踪 API 延迟，还是理解查询效率，Grafana 这个多面手平台都能支撑动态而富有洞察力的可视化。

## 该跟踪什么：需要监控的关键信号

LLM 与传统机器学习模型不同，通常通过外部 API 调用访问。通过 trace 捕获事件序列至关重要，尤其在基于 RAG 的应用中——事件可能发生在使用 LLM 之前与之后。此外，通过指标分析聚合数据可以快速概览请求、token 与成本等方面，这对优化性能、管理开销很重要。

需要监控的关键信号包括：

### Trace

#### 请求元数据

- **Temperature**：衡量输出的创造性或随机性应有多高
- **Top\_p**：控制模型在选择输出时的「挑剔」程度
- **模型名称或版本**：跟踪随更新带来的性能变化
- **Prompt 详情**：发送给 LLM 的输入，差异可能非常大

#### 响应元数据

- **Tokens**：影响成本，并衡量回答长度
- **Cost**：对预算与开销管理很重要
- **响应详情**：模型输出的特征与潜在的低效之处

### 指标

- **Request volume**：请求总数，用于理解使用模式。
- **Request duration**：处理每个请求所花的时间，含网络延迟与回答生成时间。
- **Costs and tokens counters**：随时间跟踪成本与 token，用于预算与成本优化。

### 为什么这不只是普通的 API 监控

虽然 LLM 可观测性确实涉及监控对 LLM 的外部 API 调用，但它远比传统 API 监控走得更远。在标准 API 监控中，关注点主要是请求与错误跟踪。而 LLM 可观测性捕获的是细节丰富、价值很高的信息，例如 prompt、回答、相关成本与 token 用量。

这份丰富的数据集提供了对应用性能更全面的视角，让你能更深入地理解 prompt 评估、模型表现等方面。目标不只是监控 API 请求，而是理解你的 LLM 在应用内部如何运作、表现如何。

## 教程：用 OpenLIT 为 LLM 应用做自动插桩

OpenLIT 提供了一条通往自动化插桩的简单路径。借助 OpenLIT SDK，开发者可以自动捕获必要的遥测数据。下面是配置方法。

**1. 安装 OpenLIT SDK：**

```bash
pip install openlit
```

**2. 获取 Grafana Cloud 凭证：**

1. 登录 Grafana Cloud 并选择你的 Grafana Cloud Stack。（如果还没有，可以[今天创建一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）
2. 点击 OpenTelemetry 卡片
3. 在「Password / API Token」区域，点击 **Generate an API token**。

1. 为 token 输入名称并点击 **Create**。

1. 现在，在 Environment Variables 区域：

   1. 复制并保存 `OTEL_EXPORTER_OTLP_ENDPOINT` 与 `OTEL_EXPORTER_OTLP_HEADERS` 的值。

**3. 把 OTEL endpoint 与 headers 设为环境变量：**

```bash
 export OTEL_EXPORTER_OTLP_ENDPOINT="YOUR_GRAFANA_OTEL_GATEWAY_URL"

 export OTEL_EXPORTER_OTLP_HEADERS="YOUR_GRAFANA_OTEL_GATEWAY_AUTH"
```

把占位符替换成实际值：

- OTLP gateway URL 示例：`https://otlp-gateway-&lt;zone>.grafana.net/otlp`
- OTLP headers 示例：`Authorization=Basic%20&lt;base64_encoded_Instance_ID_and_API_Token>`

> 注意：把 `Basic` 后的空格替换为 `%20`：OTEL\_EXPORTER\_OTLP\_HEADERS=“Authorization=Basic%20[base64 instanceID:token]”

**4. 初始化 SDK：**

```python
 import openlit

 openlit.init()
```

你也可以按需自定义应用名与环境。这有助于你按环境与应用来监控和聚合指标与 trace：

```python
openlit.init(application_name="YourAppName", environment="Production")
```

## 用 Grafana 仪表盘可视化时间序列

LLM 应用完成 OpenTelemetry 插桩之后，下一步就是可视化并分析数据，从而更好地理解应用的性能与行为。[这里有一个仪表盘](https://docs.openlit.io/latest/connections/grafanacloud#dashboard)可以导入（感谢 OpenLIT 团队构建它！），让你快速开始在 Grafana 中做可视化。

### 面板拆解与其价值

OpenLIT 仪表盘提供应用性能的全面视角，帮你提升效率、管理成本，并保障 LLM 应用的可靠性。

例如，它跟踪成功请求数，提供使用模式与潜在问题的洞察，同时详细展示请求耗时，用于识别外部 LLM API 调用中的延迟问题与优化机会。通过监控请求速率，你可以避免超出 LLM 提供方设定的限额。

成本管理也因总成本与平均成本洞察而变得顺畅，有助于预算规划与评估成本效益。该仪表盘还会识别使用最频繁的 GenAI 模型，让你能优先分配资源并评估模型表现。按平台、请求类型与环境的细分，确保对用量有颗粒度级别的理解，从而支撑在各种配置下保持一致性能。此外，把 token 消耗与使用成本对比，有助于优化效率并预测预算。

这种方法让你更好地理解使用模式、改进资源分配、识别潜在瓶颈，最终得到更高效的应用。

下图示意这条 LLM 可观测链路：

```
  ┌───────────────────┐                      ┌────────────────────┐
  │ LLM 应用 (Python) │                      │ LLM Provider       │
  │  ┌─────────────┐  │   ① prompt / 回答    │ (OpenAI / 其他)    │
  │  │ OpenLIT SDK │──┼─────────────────────▶│                    │
  │  │ openlit.init│  │◀─────────────────────┤                    │
  │  └──────┬──────┘  │                      └────────────────────┘
  └─────────┼─────────┘
            │ ② OTLP（endpoint + Basic auth header）
            ▼
  ┌───────────────────────────┐        ┌──────────────────────────┐
  │ Grafana Cloud             │        │ Grafana 仪表盘           │
  │  OTLP Gateway             │───────▶│  请求量 / 耗时           │
  │  → Traces (Tempo)         │        │  token 用量 / 成本       │
  │  → Metrics (Mimir)        │        │  GenAI 模型分布          │
  └───────────────────────────┘        │  按平台/环境细分         │
                                       └──────────────────────────┘
```

## 下一步

我们这里讨论的配置只是用开源工具观测 LLM 的一种方式。例如，我最近在 [OpenTelemetry 官方博客](https://opentelemetry.io/blog/2024/llm-observability/)上写过如何用 Grafana OSS、Prometheus 与 Jaeger 搭建 LLM 可观测性。另外，如果你有兴趣用自托管的 Prometheus 与 Grafana Tempo 搭配 Grafana OSS，可以参考 OpenLIT 指南，见[此处](https://docs.openlit.io/latest/connections/prometheus-tempo)。

如果你有任何疑问，或想进一步了解 LLM 可观测性，我们很乐意听到你的声音。关于用 Grafana Cloud 搭建 LLM 可观测性的任何问题，可以发邮件到 [ishan.jain@grafana.com](mailto:ishan.jain@grafana.com) 联系我。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：LLM 可观测性的核心难点在于**一次请求跨越了系统边界**：应用在自己的进程里发起了调用，但真正的推理发生在外部 API 后面，你既看不到也无法插桩。解决办法是在应用侧把这次外部调用当作一个 span 来记录，并把 `temperature`、`top_p`、模型版本、token 数与成本等属性挂上去——这正是 OpenTelemetry **GenAI semantic conventions** 所规范的内容。也正因此，LLM 可观测性比普通 API 监控多出一层「语义」：它记录的是 prompt 与回答本身，而不只是状态码和耗时。

---

## 总结

**关键结论**

- 1. 向 LLM 提供方（例如 OpenAI）发起请求的频率如何？
- 1. 发往 LLM 提供方的请求会不会引发限流问题？
- 1. 支持机器人给出的回答是否有帮助、准确？

**行文脉络**

- LLM 应用是如何工作的？
- 为什么可观测性对 LLM 应用很重要
- 为什么 OpenTelemetry（以及 Grafana Cloud）是正确的选择
- 该跟踪什么：需要监控的关键信号
- 教程：用 OpenLIT 为 LLM 应用做自动插桩
- 用 Grafana 仪表盘可视化时间序列
- 下一步

*（本段由正文结构与核心要点自动整理。）*
