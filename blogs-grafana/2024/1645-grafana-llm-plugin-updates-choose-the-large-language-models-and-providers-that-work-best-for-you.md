# Grafana LLM 插件更新：选择最适合你的大语言模型与提供商

> 原文标题：Grafana LLM plugin updates: choose the large language models and providers that work best for you
> 原文链接：https://grafana.com/blog/grafana-llm-plugin-updates-choose-the-large-language-models-and-providers-that-work-best-for-you/
> 发布日期：2024-12-19

---


## 核心要点

- 自托管模型：你可以使用 Llama 3 这类强大的开源模型，并独立部署，从而完全掌控自己的数据与模型管理
- 把 OpenAI API URL 指向你的自托管 API（例如 <http://vllm.internal.url:8000/）
- 2. 准备你的 LLM API：确保你有一个 OpenAI 兼容的 API server，例如 vLLM、Ollama、LM Studio 或 LiteLLM
- 是 llama3）并不可靠，因为它使用了多个 system prompt
- 下图示意插件如何成为 Grafana 内所有 AI 功能的统一出口

## 导读

在 Grafana Labs，我们的使命一直是给用户提供构建自己可观测性方案所需的工具。我们的大帐篷（big tent）哲学正体现了这一使命：让你自由选择最适合自己需求的工具与技术。（全文分 5 个小节展开。）

---

本文想分享 [LLM 插件](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/llm/?pg=blog&plcmt=body-txt)的一次更新，它把这种哲学落到了实处。自今年早些时候的 [0.10.0 版本](https://github.com/grafana/grafana-llm-app/releases/tag/0.10.0)起，为整个 Grafana 提供大语言模型集中访问能力的 Grafana LLM 插件，现已支持[开放权重模型（open-weights models）](https://promptmetheus.com/resources/llm-knowledge-base/open-weights-model)和非 OpenAI 厂商。这让你在选择 LLM 与厂商时拥有更大灵活性，可以按性能、隐私和成本上的需求做最佳取舍。

## Grafana LLM 插件概览

Grafana LLM 插件——目前在 Grafana OSS、Grafana Enterprise 和 Grafana Cloud 中处于公开预览阶段——利用生成式 AI 简化你的工作流。具体来说，该插件帮助你用 LLM 完成：

- 为 dashboard 和 panel 生成更具描述性的标题
- 自动生成事件（incident）摘要
- 用更贴近人类表达的方式解释日志模式
- 借助 [Flame graph AI](https://grafana.com/blog/2024/05/15/ai-powered-insights-for-continuous-profiling-introducing-flame-graph-ai-in-grafana-cloud/?pg=grafana-llm-plugin-updates-choose-the-large-language-models-and-providers-that-work-best-for-you&plcmt=in-text) 分析复杂的火焰图 profile（见下图）

我们在 0.10.0 版本中做的更新，让这些能力更易获得——不论你偏好哪种 LLM 或 LLM 厂商，你都可以选择最适合自己的方案，在成本、性能和隐私之间做平衡。

## 统一的 LLM 支持

最初，Grafana 的 LLM 能力仅限 [OpenAI](https://openai.com/) 的模型，借助其强大的 GPT 系列。这些模型确实出色，但我们意识到灵活性同样重要。在最新更新后，你可以自由集成任何你喜欢的模型，只要它位于 OpenAI 兼容的 API 之后并支持 system prompt。

这意味着你现在可以利用：

- **自托管模型**：你可以使用 [Llama 3](https://www.llama.com/) 这类强大的开源模型，并独立部署，从而完全掌控自己的数据与模型管理。
- **支持其他 LLM 厂商**：通过 [LiteLLM](https://www.litellm.ai/) 等 OpenAI 兼容代理，你可以接入 [Google Gemini](https://gemini.google.com/app) 或 [Anthropic Claude](https://www.anthropic.com/claude) 等不同厂商的模型，无论你用的是哪个云服务。

为了让这一转变尽可能平滑，我们提供两个简化选项：用于高性价比 LLM 补全的 Base 模型（例如 `gpt-4o-mini`），以及用于需要更强能力或更大上下文窗口场景的 Large 模型（例如 `gpt-4o`）。Grafana 管理员可以覆盖这些默认值，自选能平衡成本、性能与隐私的模型。

有些 OpenAI 兼容 API 代理（如 LiteLLM）还具备额外的路由能力，让你可以按自身需求，为 Base 或 Large 模型分别使用来自不同厂商（包括你自己的自托管服务）的不同模型。

下图示意插件如何成为 Grafana 内所有 AI 功能的统一出口：

```
  Grafana 内的 AI 功能
  ┌──────────────┬──────────────┬──────────────┬──────────────┐
  │ Dashboard    │ Incident     │ 日志模式解释 │ Flame graph  │
  │ /Panel 标题  │ 摘要生成     │              │ AI           │
  └──────┬───────┴──────┬───────┴──────┬───────┴──────┬───────┘
         └──────────────┴──────────────┴──────────────┘
                                │
                        ┌───────▼────────┐
                        │  Grafana LLM   │  Base 模型 / Large 模型
                        │    插件        │  两个抽象槽位
                        └───────┬────────┘
                                │ OpenAI 兼容 API
         ┌──────────────────────┼──────────────────────┐
         ▼                      ▼                      ▼
  ┌─────────────┐        ┌─────────────┐        ┌─────────────┐
  │ OpenAI      │        │ LiteLLM 代理│        │ 自托管 vLLM │
  │ GPT-4o 等   │        │ Gemini/Claude│       │ Ollama/     │
  └─────────────┘        └─────────────┘        │ LM Studio   │
                                                └─────────────┘
```

## 开始使用自定义 LLM 厂商

要使用其他厂商或自托管的 LLM 模型，按下面几步操作：

1. **[安装插件](https://grafana.com/grafana/plugins/grafana-llm-app/?pg=grafana-llm-plugin-updates-choose-the-large-language-models-and-providers-that-work-best-for-you&plcmt=in-text)**。
2. **准备你的 LLM API**：确保你有一个 OpenAI 兼容的 API server，例如 [vLLM](https://github.com/vllm-project/vllm)、[Ollama](https://ollama.com/)、[LM Studio](https://lmstudio.ai/) 或 [LiteLLM](https://www.litellm.ai/)。
3. **配置插件**：

   - 在插件设置中选择 **Use your own OpenAI Account**。
   - 把 OpenAI API URL 指向你的自托管 API（例如 <http://vllm.internal.url:8000/>）。
   - 在 **Model Settings > Model mappings** 中映射自定义模型，指定 `Base` 和 `Large` 模型（例如 `meta-llama/Meta-Llama-3-8B-Instruct`）。

就这些！现在你就可以用自己选的模型享受 Grafana 的 LLM 驱动功能了。此外，你还可以按需把默认使用的模型在 Base 与 Large 之间切换。

## 在 Grafana 上对非 OpenAI LLM 做基准测试

既然打开了自带 LLM 的大门，我们就要确保 Grafana 的 AI 功能在使用非 OpenAI 选项时仍按预期工作。说来容易做来难，因为要保证同一套 prompt 在不同厂商和开源模型上稳定工作并不简单。

我们的测试方法之一，是在若干流行 LLM 上对 AI 功能做基准测试。我们发现当前的 prompt 结构对一部分模型（尤其是 llama3）并不可靠，因为它使用了多个 system prompt。通过测试不同方案，我们得以改进 prompt，确保无论你选哪个模型，功能都能尽量正常工作。

### 基准测试结果

| 模型 | Panel 描述 N=841 | Panel 标题 N=841 | Dashboard 标题 N=506 |
|------|------------------|------------------|----------------------|
| gemini-1.5-flash | 78.1% | 82.0% | 67.2% |
| claude-3.5-sonnet | 78.4% | 80.5% | 68.7% |
| gpt-4o-2024-05-13 | 77.8% | 81.3% | 66.1% |
| gpt-4o-mini-2024-07-18 | 78.0% | 80.7% | 66.8% |
| gpt-4-turbo-2024-04-09 | 77.6% | 79.4% | 66.9% |
| gpt-3.5-turbo-0125 | 76.3% | 77.8% | 63.6% |
| llama3:8b-instruct | 73.0% | 73.1% | 65.0% |
| llama3.1:8b-instruct (AWQ) | 76.7% | 70.9% | 63.1% |
| llama3:8b-instruct (修复前) | 59.2% | 58.5% | 64.1% |

如预期的那样，更大的模型表现更好；而通过同时支持更小的模型，我们为用户提供了更多在成本与性能之间做权衡的灵活性。

## Grafana 中 LLM 的下一步

向前看，我们希望把更多 LLM 能力带给 Grafana 开发者，并继续拥抱大帐篷哲学。

我们很期待探索的功能之一是启用函数调用（function calling）与工具集成。这将让开发者用 LLM 与 Grafana 交互，例如创建新事件或更新 dashboard。

Grafana Labs 最近的一个 [hackathon](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=grafana-llm-plugin-updates-choose-the-large-language-models-and-providers-that-work-best-for-you&plcmt=in-text) 项目试验了 [Model Context Protocol](https://modelcontextprotocol.io/)（MCP），并创建了一个 Grafana MCP server，提供这类能力乃至更多。这让用户可以在任何兼容的 MCP 客户端（如 Claude Desktop 或 Zed）里对自己的 Grafana 实例提问。更重要的是，它为一种更[智能体化（agentic）](https://hbr.org/2024/12/what-is-agentic-ai-and-how-will-it-change-work)的 Grafana 交互方式铺平了道路：想象一下在 Slack 里与你的 Grafana 实例对话，助手能帮你找相关 dashboard、给事件加评论，或者发起 [Sift 调查](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/sift/?pg=grafana-llm-plugin-updates-choose-the-large-language-models-and-providers-that-work-best-for-you&plcmt=in-text)。

我们会继续构建 Grafana 中的 LLM 能力，敬请关注后续内容。

> 💡 **译注**：这篇文章里最容易被忽略、但技术上最有意思的一点是「修复前的 llama3:8b-instruct 只有 59.2%」这行数据。它说明问题不在模型本身——同一个 llama3 模型在 prompt 结构修好后跳到了 73%，接近 GPT-4o 的水平。原因是原先的 prompt 用了多个 system message，而部分开源模型的 chat template 只接受一个 system message（或要求它在最前面），于是后续 system 指令被丢弃或拼接错位。这也解释了为什么「OpenAI 兼容 API」只能保证接口形状一致，不保证语义行为一致——换模型时必须重测 prompt，而不是假定它照原样工作。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 自托管模型：你可以使用 Llama 3 这类强大的开源模型，并独立部署，从而完全掌控自己的数据与模型管理
- 把 OpenAI API URL 指向你的自托管 API（例如 <http://vllm.internal.url:8000/）
- 2. 准备你的 LLM API：确保你有一个 OpenAI 兼容的 API server，例如 vLLM、Ollama、LM Studio 或 LiteLLM

**行文脉络**

- Grafana LLM 插件概览
- 统一的 LLM 支持
- 开始使用自定义 LLM 厂商
- 在 Grafana 上对非 OpenAI LLM 做基准测试
- Grafana 中 LLM 的下一步

*（本段由正文结构与核心要点自动整理。）*
