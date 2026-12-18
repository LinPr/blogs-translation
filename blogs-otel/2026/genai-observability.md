# LLM 调用内部：用 OpenTelemetry 做 GenAI 可观测性

> 原文标题：Inside the LLM Call: GenAI Observability with OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2026/genai-observability/>
> 发布日期：文中未注明

---

## 核心要点

- AI Agent 回答一个简单问题花了 45 秒，问题出在模型、工具调用还是重试循环？
- 每次应用调用 LLM，背后都有一连串模型调用、工具调用和 Token 交换，没有可观测性就只能靠猜
- Claude Code：Metric 和日志事件（Trace 支持 Beta）
- LLM 调用元数据：gen_ai.request.model、gen_ai.response.finish_reasons
- Token 使用量：gen_ai.usage.input_tokens、gen_ai.usage.output_tokens
- 工具调用：工具名称、参数、结果

## 导读

你的 AI agent 用了 45 秒才回答一个简单问题。是模型慢？某次工具调用慢？还是重试循环？每次应用调用 LLM 时，背后都会发生一连串模型调用、工具调用和 token 交换——没有可观测性，你只能靠猜。（全文分 3 个小节展开。）

---

OpenTelemetry 的[生成式 AI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)给你这种可见性。它们标准化了 GenAI 操作的记录方式——被调用的模型、输入输出 token 数，以及在用户选择开启时，prompt、completion、tool call 和 tool result 的完整内容。

> 💡 **译注**：GenAI（生成式 AI）可观测性是 OTel 为 LLM/Agent 工作负载新增的关注方向；语义约定（Semantic Conventions / SemConv）规定了 `gen_ai.*` 一系列属性名与取值含义，便于跨框架、跨后端的数据可关联与可查询。

本文演示：

- 从一个基于 LLM 的应用导出 GenAI 遥测。
- 配置一个可观测性工具接收并展示该遥测。
- 用 GenAI 可视化器探索 GenAI 的 traces、metrics 和 events。

## 导出 GenAI 遥测

本演示使用 VS Code Copilot 生成遥测，因为大多数开发者已经装了它。不过许多编码助手都支持用 OpenTelemetry 做监控：

- [VS Code Copilot](https://code.visualstudio.com/docs/copilot/guides/monitoring-agents) 为每次 agent 交互输出 traces、metrics 和 events。
- [OpenAI Codex](https://learn.chatgpt.com/docs/config-file/config-advanced#observability-and-telemetry) 为 API 请求、工具调用和会话导出结构化 log events 与 OTel metrics。
- [Claude Code](https://code.claude.com/docs/en/monitoring-usage) 通过 OTel 导出 metrics 与 log events，trace 支持处于 beta。

除了监控你已在用的工具，你还可以给自己的 GenAI 应用加上 OpenTelemetry，了解它与 LLM 的交互情况。

### 配置遥测导出

遥测导出需要几项设置。以 [VS Code Copilot](https://code.visualstudio.com/docs/copilot/guides/monitoring-agents) 为例，打开 Settings 搜索 `copilot otel`：

| 设置                                       | 描述                          | 取值                                                 |
| ------------------------------------------ | ----------------------------- | ---------------------------------------------------- |
| `github.copilot.chat.otel.enabled`         | 启用 OTel 导出                | `true`                                               |
| `github.copilot.chat.otel.captureContent`  | 捕获完整 prompt/响应内容      | `true`                                               |
| `github.copilot.chat.otel.otlpEndpoint`    | OTLP collector endpoint       | `"http://localhost:4318"`（默认，无需修改）           |

默认情况下，GenAI 遥测不捕获任何 prompt 内容或工具参数，因为它们可能含敏感数据，只包含模型名、token 数、耗时等元数据。开启内容捕获后，span 属性会填充完整 prompt 消息、系统 prompt、工具 schema、工具参数与工具结果。

## 探索 GenAI 遥测

任何 OTLP 兼容后端都能接收 GenAI 遥测。本演示使用 [Aspire Dashboard](https://aspire.dev/dashboard/overview/)——一个免费、开源、以 Docker 容器形式发布的遥测查看器。它直接接收 OTLP 数据，内置 trace 查看器、metrics 浏览器和结构化日志页——无需云账号，非常适合本地开发与调试 GenAI 工作负载。

运行以下 Docker 命令启动：

```sh
docker run --rm -p 18888:18888 -p 4317:18889 -p 4318:18890 -d --name aspire-dashboard \
    -e ASPIRE_DASHBOARD_UNSECURED_ALLOW_ANONYMOUS=true \
    mcr.microsoft.com/dotnet/aspire-dashboard:latest
```

dashboard 收集发往 `http://localhost:4318` 的遥测，访问 `http://localhost:18888` 即可查看。dashboard 默认要求认证，本地开发时使用 `-e ASPIRE_DASHBOARD_UNSECURED_ALLOW_ANONYMOUS=true` 允许匿名访问。

### 探索 traces

VS Code Copilot 的 GenAI 操作现在被记录且可观测。在 VS Code 中向 Copilot 提一个问题，然后在 dashboard 打开 **Traces** 页。你会看到每次 LLM 交互的条目。

选中一条 trace 可看到 span 树：顶层 `invoke_agent` span，下面是每次 LLM 调用的 `chat` 子 span 和每次工具调用的 `execute_tool` span。

![Aspire Dashboard 展示 GenAI trace 的 span 树](<https://opentelemetry.io/blog/2026/genai-observability/dashboard-spans.png)

span 详情里能看到 GenAI 语义约定属性：

- **`gen_ai.request.model`** —— 使用的模型（例如 `gpt-4o`）。
- **`gen_ai.usage.input_tokens`** 与 **`gen_ai.usage.output_tokens`** —— 每次 LLM 调用的 token 数。
- **`gen_ai.response.finish_reasons`** —— 模型停止生成的原因（例如 `stop` 或 `tool_calls`）。

当应用配置为记录内容时，消息和工具调用会作为结构化 span 属性被捕获，如 `gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages`。这些内容对调试很有价值，但这些属性可能很大，许多可观测性平台把它们渲染成原始 JSON，难以阅读。

可观测性工具可包含专门查看 GenAI 遥测的 UI。这里我们用一个 [GenAI 遥测可视化器](https://aspire.dev/dashboard/explore/#genai-telemetry-visualization)，它解析这些属性并以聊天式视图渲染对话，展示系统 prompt、用户消息、助手响应以及工具调用参数与结果。

![Aspire Dashboard GenAI 遥测可视化器以聊天式视图展示 prompt 与响应](<https://opentelemetry.io/blog/2026/genai-observability/dashboard-genai-visualizer.png)

再也不用猜 LLM 用了多少 token，也不用在一堆原始 JSON 里翻找。有了 GenAI 遥测，每次 prompt、响应和工具调用都一目了然。

### 探索 metrics

进入 **Metrics** 页并选择 `copilot-chat` 服务。GenAI metrics 以 `gen_ai` 为前缀：

- **`gen_ai.client.operation.duration`** —— LLM 调用延迟直方图。按 `gen_ai.request.model` 过滤可比较模型。
- **`gen_ai.client.token.usage`** —— token 消耗直方图。按 `gen_ai.token.type` 过滤可区分 `input` 与 `output` token。

这些 metrics 让你估算每次请求的成本，在 token 消耗大的 prompt 上生产前发现它，检测延迟回归，并监控跨模型和 agent 的使用模式。

![Dashboard metrics 页展示 GenAI metrics](<https://opentelemetry.io/blog/2026/genai-observability/dashboard-metrics.png)

## 演示之外

GenAI 语义约定今天已在被使用，并处于活跃开发中——你对真实使用的反馈直接塑造接下来被标准化的内容。

- 在你自己的应用中测试 GenAI 插桩并[报告 issue](https://github.com/open-telemetry/semantic-conventions/issues)。
- 加入 [GenAI 语义约定与插桩 SIG](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md) 讨论。

---

## 总结

**关键结论**

- AI Agent 回答一个简单问题花了 45 秒，问题出在模型、工具调用还是重试循环？
- 每次应用调用 LLM，背后都有一连串模型调用、工具调用和 Token 交换，没有可观测性就只能靠猜
- Claude Code：Metric 和日志事件（Trace 支持 Beta）

**行文脉络**

- 导出 GenAI 遥测
- 探索 GenAI 遥测
- 演示之外

*（本段由正文结构与核心要点自动整理。）*
