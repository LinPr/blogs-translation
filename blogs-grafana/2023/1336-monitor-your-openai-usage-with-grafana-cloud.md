# 用 Grafana Cloud 监控你的 OpenAI 用量

> 原文标题：Monitor your OpenAI usage with Grafana Cloud
> 原文链接：https://grafana.com/blog/monitor-your-openai-usage-with-grafana-cloud/
> 发布日期：2023-11-03

---


## 核心要点

- 模型选择。 监控能帮你识别哪些模型使用最频繁。你可以用这些信息为具体场景选择最合适的模型，无论是 GPT-3.5、GPT-4 还是其他
- 它的 AI 模型从 GPT-3 起步、如今已到 GPT-4，早已在软件开发与内容创作中被广泛使用，未来还预计会催生一整套新系统
- 1. 登录你的 Grafana 实例（如果你还没用 Grafana Cloud，今天就注册一个永久免费账号
- 要监控使用 OpenAI API 的 Chat completions，可以使用 chat_v2.monitor 装饰器
- 随着基于 OpenAI 的应用愈发复杂，我们必须有工具来观察它们如何运作，才能在需要时运行并修复它们

## 导读

在日新月异的人工智能领域，[OpenAI](https://openai.com/) 始终被视为创新领导者。它的 AI 模型从 GPT-3 起步、如今已到 GPT-4，早已在软件开发与内容创作中被广泛使用，未来还预计会催生一整套新系统。（全文分 4 个小节展开。）

---

随着基于 OpenAI 的应用愈发复杂，我们必须有工具来观察它们如何运作，才能在需要时运行并修复它们。正因如此，我们很高兴推出 [Grafana Cloud 的 OpenAI 集成](https://grafana.com/solutions/openai/monitor/?pg=monitor-your-openai-usage-with-grafana-cloud&plcmt=in-text)，它能帮你控制成本、跟踪并优化资源，并持续关注应用回答的有效性与准确性。本文将更仔细地讨论为什么需要监控 OpenAI 用量，并演示如何用我们预置的 dashboard 轻松上手，确保应用平稳运行。

## 为什么需要监控 OpenAI 用量？

监控 OpenAI 用量有很多好理由。以下是这样做的一些关键收益：

- **成本控制。** 通过监控 [token 用量](https://platform.openai.com/docs/introduction/key-concepts)，你可以跟踪自己用了多少 token，并有效管理其成本。
- **资源优化。** 弄清每次请求用掉多少 completion token，从而充分利用资源。这有助于高效使用 API 配额并管理资源用量。
- **模型选择。** 监控能帮你识别哪些模型使用最频繁。你可以用这些信息为具体场景选择最合适的模型，无论是 GPT-3.5、GPT-4 还是其他。
- **质量保障。** 通过跟踪 prompt 与 response，你可以审查并分析与 AI 交互的质量。识别成功或不成功交互的模式，并据此改进。
- **Token 效率。** 分析哪些 prompt 与 response 消耗 token 最多，有助于设计更省 token 的交互，最大化利用 API 配额。
- **性能指标。** 监控请求耗时，以了解 API 的响应能力。你可以评估请求是否比期望的更慢，并按需调整。
- **用量趋势。** 随时间推移，你可以识别用量趋势，比如使用高峰时段或请求的特定模式。这对容量规划、确保服务满足用户需求很有价值。

## 如何用 Grafana Cloud 监控 OpenAI 用量

监控 OpenAI 有很多潜在用例，但本文只聚焦一个例子。想象一个由 OpenAI 驱动的支持聊天机器人，替你轻松应对客户咨询。要最优地使用 OpenAI 模型，了解成本、token 用量与性能至关重要。Grafana OpenAI 方案提供了这些有价值的洞察，并赋予你最大化聊天机器人效果的工具。

%3Aquality(90)%2F&w=3840&q=75)

既然已经讨论了为什么需要监控 OpenAI 用量，下面就深入看看如何用 Grafana Cloud 做到。

### 基于 token 用量跟踪请求成本

- **Token 消耗分解。** 获得聊天机器人每次 API 请求的 token 消耗明细。细粒度的消耗数据由预置 dashboard 自动提供。
- **成本归因与优化。** 跟踪 token 消耗时，你可以把成本归因到单次交互，从而精确定位哪些对话推高了运营开销，并针对成本效率做优化。这确保你在不超支的前提下最大化 API 配额的价值。放到支持聊天机器人的语境里，这意味着你能在预算内提供同等水平的服务。

### 分析模型使用情况

- **模型热度。** 在 Grafana dashboard 中可以查看一个展示应用中 OpenAI 模型使用热度的 panel。该 panel 让你了解哪个模型被使用得更频繁，从而看清应用内部模型使用的分布。
- **模型性能。** 跟踪模型使用不只是热度问题，还关乎性能。评估不同模型的表现有助于你做数据驱动的决策。例如，你可以发现 `GPT-4` 模型擅长处理技术类问题。掌握这一点后，你就能把它分配给这类咨询，确保回答既准确又高效。

### 分析响应时间

- **响应时间指标。** Grafana OpenAI dashboard 让你能监控并分析 API 请求的响应时间。在客户支持领域，响应时间至关重要。dashboard 提供与 API 请求响应时间相关的指标，你可以用它们确保聊天机器人达到期望的性能标准。如果出现延迟，你可以采取纠正措施来优化性能，为用户提供顺畅体验。

### 跟踪用户参与度

- **模型归因。** 识别每次交互所用的模型。这些信息有助于理解哪些模型在特定用户问题或任务上表现突出，让你对模型选择做出有依据的决策。
- **Token 用量可见性。** 该 panel 还提供与每次交互相关的 token 用量的洞察。这种细粒度让你能分析哪些 prompt 与 response 消耗 token 最多，帮助你设计更省 token 的交互以优化 API 配额。
- **质量保障。** 质量与有效性至关重要。借助该 dashboard，审查并分析用户与支持聊天机器人之间交换的 prompt 与 response，推动持续改进以获得更好的用户体验。

%3Aquality(90)%2F&w=3840&q=75)

### 预置告警

在 Grafana OpenAI 方案中，你会得到针对特定使用场景设计的预置告警，让依赖 OpenAI 的应用平稳运行。这些告警充当主动监控机制，让你在潜在问题面前先人一步，确保最佳性能。以下是对每个预置告警的深入说明：

1. **HighCompletionTokensUsage**

**描述：** 如果 `openai_completionTokens` 在五分钟窗口内的总和超过 10,000，该告警将触发。

**严重级别：** Critical

**用例：** 标记检测到 completion token 消耗过多的重要情况，允许立即采取行动来优化 token 用量并有效管理成本。

1. **HighPromptTokensUsage**

**描述：** 如果 `openai_promptTokens` 在五分钟窗口内的总和超过 5,000，该告警将触发。

**严重级别：** Warning

**用例：** 作为 prompt token 用量偏高的警告，提示可能需要调整 prompt 设计或采用更省 token 的交互。

1. **HighTotalTokensUsage**

**描述：** 如果 `openai_totalTokens` 在五分钟窗口内的总和超过 15,000，该告警将触发。

**严重级别：** Critical

**用例：** 处理 token 总消耗达到潜在不可持续水平的重要情况，促使立即关注以管理和优化 token 用量。

1. **LongRequestDuration**

**描述：** 如果任意模型的最大请求耗时在两分钟窗口内超过两秒，该告警将触发。

**严重级别：** Warning

**用例：** 作为请求耗时异常冗长的警告，提示可能存在性能瓶颈，需要排查与优化。

1. **HighUsageCost：**

**描述：** 如果 `openai_usageCost` 在五分钟窗口内的总和超过 100，该告警将触发。

**严重级别：** Critical

**用例：** 旨在处理与成本相关的关键问题，确保你的 AI 系统没有产生意料之外的高额开销。

## 在 Grafana Cloud 中上手 OpenAI 集成

> *注意：在不支持 [Influx Telegraf](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/metrics/metrics-influxdb/push-from-telegraf/?pg=monitor-your-openai-usage-with-grafana-cloud&plcmt=in-text) 的地区，Grafana Cloud 中的 OpenAI 集成无法工作。Grafana OpenAI 集成目前支持 ***Python***，未来计划支持其他语言。*

要上手 Grafana OpenAI 集成，请按以下步骤操作：

1. 登录你的 Grafana 实例（如果你还没用 Grafana Cloud，[今天就注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）
2. 登录后，进入「Connections」页面
3. 在 Connections 页面中搜索「OpenAI」
4. 进入 OpenAI 集成后，按「Configuration Details」页面上的步骤操作

在 Grafana Cloud 中处理完所有事项后，你还需要再做几个动作，不过不一定非要在 Grafana 实例内完成。

首先，你要安装 [grafana-openai-monitoring](https://github.com/grafana/grafana-openai-monitoring/tree/main)，这是一个 Python 库，提供装饰器来监控 OpenAI API 的 [Chat completions](https://platform.openai.com/docs/guides/gpt/chat-completions-api) 与 [Completions](https://platform.openai.com/docs/guides/gpt/completions-api) 端点。它便于把指标与日志发送到 Grafana Cloud，让你能跟踪并分析 OpenAI API 的用量与响应。

你可以用 pip 安装 [grafana-openai-monitoring](https://pypi.org/project/grafana-openai-monitoring/)：


```bash
pip install grafana-openai-monitoring
```

要监控使用 OpenAI API 的 Chat completions，可以使用 `chat_v2.monitor` 装饰器。该装饰器会自动跟踪 API 调用，并把指标与日志发送到指定的 Grafana Cloud 端点。

配置方式如下：


```python
import openai
from grafana_openai_monitoring import chat_v2

# Set your OpenAI API key
openai.api_key = "YOUR_OPENAI_API_KEY"

# Apply the custom decorator to the OpenAI API function
openai.ChatCompletion.create = chat_v2.monitor(
    openai.ChatCompletion.create,
    metrics_url="YOUR_PROMETHEUS_METRICS_URL",  # Example: "https://prometheus.grafana.net/api/prom"
    logs_url="YOUR_LOKI_LOGS_URL",  # Example: "https://logs.example.com/loki/api/v1/push/"
    metrics_username="YOUR_METRICS_USERNAME",  # Example: "123456"
    logs_username="YOUR_LOGS_USERNAME",  # Example: "987654"
    access_token="YOUR_ACCESS_TOKEN"  # Example: "glc_eyasdansdjnaxxxxxxxxxxx"
)

# Now any call to openai.ChatCompletion.create will be automatically tracked
response = openai.ChatCompletion.create(model="gpt-4", max_tokens=100, messages=[{"role": "user", "content": "What is Grafana?"}])
print(response)
```

要监控使用 OpenAI API 的 Completions，可以使用 `chat_v1.monitor` 装饰器。该装饰器为 OpenAI API 函数增加监控能力，并把指标与日志发送到指定的 Grafana Cloud 端点。

应用方式如下：


```python
import openai
from grafana_openai_monitoring import chat_v1

# Set your OpenAI API key
openai.api_key = "YOUR_OPENAI_API_KEY"

# Apply the custom decorator to the OpenAI API function
openai.Completion.create = chat_v1.monitor(
    openai.Completion.create,
    metrics_url="YOUR_PROMETHEUS_METRICS_URL",  # Example: "https://prometheus.grafana.net/api/prom"
    logs_url="YOUR_LOKI_LOGS_URL",  # Example: "https://logs.example.com/loki/api/v1/push/"
    metrics_username="YOUR_METRICS_USERNAME",  # Example: "123456"
    logs_username="YOUR_LOGS_USERNAME",  # Example: "987654"
    access_token="YOUR_ACCESS_TOKEN"  # Example: "glc_eyasdansdjnaxxxxxxxxxxx"
)

# Now any call to openai.Completion.create will be automatically tracked
response = openai.Completion.create(model="davinci", max_tokens=100, prompt="Isn't Grafana the best?")
print(response)
```

要有效使用 grafana-openai-monitoring 库，你需要提供以下信息：

- **YOUR\_OPENAI\_API\_KEY：** 替换为你的真实 OpenAI API key
- **YOUR\_PROMETHEUS\_METRICS\_URL：** 把该 URL 替换为你的 Prometheus URL
- **YOUR\_LOKI\_LOGS\_URL：** 替换为你想发送 [Grafana Loki](https://grafana.com/oss/loki/?pg=monitor-your-openai-usage-with-grafana-cloud&plcmt=in-text) 日志的 URL
- **YOUR\_METRICS\_USERNAME：** 替换为 Prometheus 的用户名
- **YOUR\_LOGS\_USERNAME：** 替换为 Loki 的用户名
- **YOUR\_ACCESS\_TOKEN：** 替换为鉴权所需的 Cloud Access Policy token

配置好这些参数后，被监控的 API 函数会自动把请求与响应记录并跟踪到指定端点。

要安装 dashboard，只需在你的 Grafana 实例中点击 OpenAI 集成页面上的 **Install Dashboards and Alerts** 按钮（**Grafana Instance** > **Connections** > **OpenAI** > **Configuration Details**）。

## 进一步了解 OpenAI 集成

Grafana Cloud 新的 OpenAI 集成让你只需几个简单步骤，就能比以往更轻松地监控 OpenAI 用量。借助预置 dashboard，你只需关注最重要的指标 —— 并在出问题时轻松发现。

想了解更多，请前往我们的 [OpenAI 集成文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-openai/?pg=monitor-your-openai-usage-with-grafana-cloud&plcmt=in-text)。

我们很想知道你的想法，欢迎在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 的 [#integrations](https://app.slack.com/client/T05675Y01/C02258LJ6HY) 频道提供反馈！

下图示意数据从应用流向 dashboard 的路径：

```
  ┌──────────────────────────────────────┐
  │  你的应用（Python）                   │
  │  openai.ChatCompletion.create(...)    │
  │  openai.Completion.create(...)        │
  └────────────────┬─────────────────────┘
                   │ 被 chat_v2.monitor / chat_v1.monitor
                   │ 装饰器包裹 → 记录 prompt、response、
                   │ token 数、耗时、所用模型
        ┌──────────┴──────────┐
        │                     │
        ▼                     ▼
  ┌───────────────┐    ┌────────────────┐
  │ Prometheus    │    │ Loki           │
  │ 指标写入       │    │ 日志写入        │
  │ metrics_url   │    │ logs_url       │
  └───────┬───────┘    └────────┬───────┘
          │                     │
          ▼                     ▼
  ┌──────────────────────────────────────────────┐
  │  Grafana Cloud 预置 dashboard + 告警           │
  │  ├─ token 消耗分解 / 成本归因                  │
  │  ├─ 模型热度与性能                             │
  │  ├─ 响应时间                                   │
  │  └─ 5 条告警：Completion/Prompt/Total Token、  │
  │       LongRequestDuration、HighUsageCost       │
  └──────────────────────────────────────────────┘
```

注意指标与日志走的是两条独立通道（Prometheus 与 Loki），各自需要对应的 URL、用户名和同一个 Cloud Access Policy token。

> 💡 **译注**：这里的 token 是计费与上下文长度的基本单位，不是鉴权用的 token（本文中的 `access_token` 才是鉴权凭据）。一次请求的成本由 prompt tokens（输入）+ completion tokens（输出）共同决定，且不同模型的单价不同 —— 这也是为什么 dashboard 要把 token 用量按模型拆开来展示。

*到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里试试 OpenAI 集成吧，这是上手指标、日志、trace 与 dashboard 最省事的方式。想了解我们慷慨的永久免费套餐与覆盖各种场景的方案，[现在就注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 模型选择。 监控能帮你识别哪些模型使用最频繁。你可以用这些信息为具体场景选择最合适的模型，无论是 GPT-3.5、GPT-4 还是其他
- 它的 AI 模型从 GPT-3 起步、如今已到 GPT-4，早已在软件开发与内容创作中被广泛使用，未来还预计会催生一整套新系统
- 1. 登录你的 Grafana 实例（如果你还没用 Grafana Cloud，今天就注册一个永久免费账号

**行文脉络**

- 为什么需要监控 OpenAI 用量？
- 如何用 Grafana Cloud 监控 OpenAI 用量
- 在 Grafana Cloud 中上手 OpenAI 集成
- 进一步了解 OpenAI 集成

*（本段由正文结构与核心要点自动整理。）*
