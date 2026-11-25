# 用 Grafana Cloud 的 AI Observability 方案监控你的生成式 AI 应用

> 原文标题：Monitor your generative AI app with the AI Observability solution in Grafana Cloud
> 原文链接：https://grafana.com/blog/monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud/
> 发布日期：2024-10-22

---


## 核心要点

- 4. 按提供的步骤配置并初始化 AI Observability 集成
- 1. 登录你的 Grafana Cloud 实例
- 2. 在 Grafana 界面里进入 Connections 部分
- 3. 用搜索栏找到「AI Observability」集成
- 生成式 AI 已成为合成新内容——文本、图像乃至音乐——的强大力量，能力惊人

## 导读

生成式 AI 已成为合成新内容——文本、图像乃至音乐——的强大力量，能力惊人。但对这些复杂 AI 系统做监控、优化和维护其健康度并不容易，传统可观测性工具正吃力地跟上节奏。（全文分 5 个小节展开。）

---

在 Grafana Labs，我们相信每个数据点都在讲一个故事，而每个故事都需要一个能讲好它的人。所以我们很高兴向你介绍最新能力：**AI Observability 方案**，由开源 SDK [OpenLIT](https://github.com/openlit/openlit) 驱动。

## 聚焦生成式 AI 用例

AI Observability 方案是 Grafana Cloud 的一个集成，用于为生成式 AI 用例提供洞察。它依托 OpenLIT——一个为监控、诊断、优化生成式 AI 系统而设计的开源 SDK。这意味着你现在可以在统一的 Grafana 界面里，观察 AI 模型的每一处细节，从性能瓶颈到异常检测。

### 关键特性与能力

以下只是你可以在 Grafana Cloud 中使用 AI Observability 的一部分方式：

- **性能监控：** 实时追踪模型性能指标；分析延迟、吞吐量与错误率；用预置仪表盘做可视化。
- **成本优化：** 监控大语言模型（LLM）应用的成本消耗，识别低效之处，优化资源配置以有效管理开支。
- **端到端追踪：** 更细致地理解模型预测，追踪数据从输入到输出的流动，确保完整的可追溯性。
- **Prompt 与响应追踪：** 监控和分析 prompt 与响应，评估 prompt 效果与用户交互情况。

## 谁会受益？

这项能力面向 AI 工程师、数据科学家、DevOps 从业者，以及利用生成式 AI 推动方案落地的组织。无论你是在生成自然语言响应、从数据合成内容，还是构建智能内容推荐，实时监控这些系统都能提升其可靠性、效率与性能。

## 借力开源实现自动埋点

借助 OpenLIT，我们可以为 30 多种生成式 AI 工具提供自动埋点，包括各类 LLM、向量数据库（vector DB），以及 LangChain、LlamaIndex 等框架。简单而强大的配置流程，让你几乎立刻就能获得洞察。

OpenLIT SDK 生成的是 OpenTelemetry trace 与指标，因此这个集成是 OpenTelemetry 原生的。这不仅让它能与既有系统平滑集成，也遵循了可观测性的行业标准。

下图示意该集成从应用到 Grafana Cloud 的数据链路：

```
   ┌──────────────────────────────────────────┐
   │ 你的应用（LLM 应用 / RAG / Agent）        │
   │   import openlit                         │
   │   openlit.init(otlp_endpoint=...)        │
   └──────────────────┬───────────────────────┘
                      │ OpenLIT SDK 自动包裹 SDK 调用
                      ▼
   ┌──────────────────────────────────────────┐
   │ 自动埋点覆盖：                            │
   │  · LLM provider（OpenAI、Anthropic…）     │
   │  · Vector DB（Chroma、Pinecone…）         │
   │  · Framework（LangChain、LlamaIndex…）    │
   └──────────────────┬───────────────────────┘
                      │ 生成 OTel trace + metrics
                      ▼
   ┌──────────────────────────────────────────┐
   │ OTLP → Grafana Cloud                     │
   │   traces  → Tempo                        │
   │   metrics → Mimir                        │
   │   ↳ GenAI Observability 预置仪表盘        │
   └──────────────────────────────────────────┘
```

## 一个真实场景走查

既然说清了 AI Observability 集成是什么，我们来看看今天就能怎么用它。

设想你最近向客户发布了几项 LLM 驱动的新功能——比如帮助用户在网店里写出吸引人的商品描述——现在你需要知道：

- 一共有多少 LLM 请求？
- 这个功能稳定吗、对用户的响应快吗？
- 如果改写 prompt，你能判断新版本更好吗？
- 这项功能花掉多少钱？更具体一点，每个请求花多少钱？

### 开始上手

在我们的假设场景里，你已经是 Grafana Cloud 客户（如果不是，可以[今天就注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)），于是你按下面的步骤配置 AI Observability 集成，去拿到这些答案：

1. 登录你的 Grafana Cloud 实例。
2. 在 Grafana 界面里进入 **Connections** 部分。
3. 用搜索栏找到「AI Observability」集成。
4. 按提供的步骤配置并初始化 AI Observability 集成。

你也可以参考 [quickstart](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud&plcmt=in-text)，它在 AI Observability 文档里。

走完监控配置、装好仪表盘之后：点击 **View Dashboards**，打开「GenAI Observability」仪表盘：

### 如何把 AI Observability 用到极致

既然都配好了，我们回到那些关于新 LLM 功能的问题。

在高层面上，你可以看整体使用量（也就是：请求量是在涨还是在跌？），从中获得一些有用的线索，判断功能是在起飞还是在停滞。

你也可以盯着 LLM 服务的成本——总用量对比每请求平均成本——横跨你所有的模型与调用类型，例如图像生成或 chat completion。

接着，假设你担心某个 LLM 应用的延迟在上升。你的预置仪表盘里有一个面板，列出仪表盘时间范围内的请求详情，于是你可以挑一个耗时很长的示例请求，点进它的 trace 看完整细节——比如原始 prompt 与 completion 响应。

有了这些细节，你也许可以试着优化 prompt，或者换一个更快的模型。

向量数据库调用同样有类似的请求详情与 trace 可看：

## 下一步

想了解更多上手方式，请查阅 AI Observability 的[官方文档](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud&plcmt=in-text)。你也可以通过我们近期发布的这几篇博客，进一步了解 LLM 可观测性：

- [An Introduction to Observability for LLM-based applications using OpenTelemetry](https://opentelemetry.io/blog/2024/llm-observability/)
- [A complete guide to LLM observability with OpenTelemetry and Grafana Cloud](https://grafana.com/blog/2024/07/18/a-complete-guide-to-llm-observability-with-opentelemetry-and-grafana-cloud/?pg=monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud&plcmt=in-text)
- [A Guide to LLM Observability with OpenTelemetry](https://techstrong.ai/building-with-ai/a-guide-to-llm-observability-with-opentelemetry/)

> 💡 **译注**：LLM 应用的可观测性有个特殊之处：一次「请求」内部往往包含多段耗时——prompt 组装、检索（vector DB）、模型推理、流式返回。传统 APM 只能看到最外层那次 HTTP 调用，而 OpenLIT 这类自动埋点会把每段都拆成独立的 span，并额外记录 token 数、模型名、成本等属性。有了这些属性，才能回答「每个请求花多少钱」这种业务问题，而不只是「P99 延迟多少」这类技术问题。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 4. 按提供的步骤配置并初始化 AI Observability 集成
- 1. 登录你的 Grafana Cloud 实例
- 2. 在 Grafana 界面里进入 Connections 部分

**行文脉络**

- 聚焦生成式 AI 用例
- 谁会受益？
- 借力开源实现自动埋点
- 一个真实场景走查
- 下一步

*（本段由正文结构与核心要点自动整理。）*
