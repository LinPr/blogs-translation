# 面向生成式 AI 的 OpenTelemetry

> 原文标题：OpenTelemetry for Generative AI
> 原文链接：<https://opentelemetry.io/blog/2024/otel-generative-ai/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- 随着组织越来越多地采用大型语言模型（LLM）和其他生成式 AI 技术，确保可靠的性能、效率和安全性对于满足用户期望、优化资源成本和防范意外输出至关重要
- OpenTelemetry 正在增强对生成式 AI 的可观测性支持
- 两个主要资产正在开发中：语义约定和插桩库
- 语义约定建立了标准化指南，定义如何跨平台结构化和收集遥测数据
- 插桩库在 OpenTelemetry Python Contrib 中开发，自动收集生成式 AI 应用的遥测数据

## 导读

随着各组织日益采用大语言模型（LLM）及其他生成式 AI 技术，确保可靠的性能、效率与安全性变得至关重要——这关乎满足用户期望、优化资源成本，以及防范非预期输出。对 AI 的操作、行为和结果进行有效的可观测性，有助于达成这些目标。OpenTelemetry 正在被增强以专门支持生成式 AI 的这些需求。（全文分 3 个小节展开。）

---

正在开发两大核心资产以使之成为可能：**Semantic Conventions（语义约定）** 与 **Instrumentation Libraries（插桩库）**。首个插桩库面向 [OpenAI Python API library](https://pypi.org/project/openai/)。

[**Semantic Conventions**](https://opentelemetry.io/docs/concepts/semantic-conventions/) 为跨平台如何结构和采集遥测数据建立标准化指南，定义输入、输出及操作细节。对生成式 AI 而言，这些约定通过标准化模型参数、响应元数据、token 用量等属性，简化了 AI 模型的监控、排障与优化。这种一致性带来了跨工具、跨环境、跨 API 的更好可观测性，帮助组织轻松跟踪性能、成本与安全。

[**Instrumentation Library**](https://opentelemetry.io/docs/specs/otel/overview/#instrumentation-libraries) 正在 [OpenTelemetry Python Contrib](https://github.com/open-telemetry/opentelemetry-python-contrib) 下的 [instrumentation-genai](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/5560324cff80148de07324715aef5efa1e6242c1/instrumentation-genai?from_branch=main) 项目中开发，用于自动采集生成式 AI 应用的遥测数据。首个版本是面向 OpenAI 客户端调用的 Python 插桩库。该库捕获 span 与事件，以结构化形式采集模型输入、响应元数据、token 用量等关键数据。

> 💡 **译注**：
> - **Generative AI（生成式 AI）/ LLM 可观测性**：生成式 AI 应用的可观测性有独特需求——需关注 token 用量、模型参数（如 temperature、top_p）、提示与响应内容、调用延迟与成本等。OTel 通过语义约定把这类属性标准化，使不同 LLM 提供商的数据可统一比较与关联。
> - **Signal（信号）**：OTel 把遥测数据分为几类信号——traces（链路）、metrics（指标）、logs（日志），以及正在加入的 profiling。本文提到的“Events”是基于 Logs API 实现的一种机制，用于携带结构化的提示/响应内容。
> - **Span**：traces 中的基本单元，代表一次操作（如一次模型调用）的开始与结束及其上下文。

## 生成式 AI 的关键信号

[生成式 AI 的 Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/) 聚焦于通过三类主要信号捕获 AI 模型行为的洞察：[Traces](https://opentelemetry.io/docs/concepts/signals/traces/)、[Metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 和 [Events](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.40.0/specification/logs/event-api.md)。

这些信号共同构成了一套全面的监控框架，支持更好的成本管理、性能调优与请求追踪。

### Traces：追踪模型交互

Traces 追踪每次模型交互的生命周期，涵盖输入参数（例如 temperature、top_p）以及 token 数或错误等响应细节。它们为每个请求提供可见性，有助于识别瓶颈并分析设置对模型输出的影响。

### Metrics：监控用量与性能

Metrics 聚合请求量、延迟、token 数等高层指标，对成本和性能管理至关重要。对于依赖 API、受限于速率限制和成本考量的 AI 应用，这些数据尤为关键。

### Events：捕获详细交互

Events 记录模型执行过程中的具体时刻，例如用户提示（prompt）与模型响应，为模型交互提供细粒度视图。这些洞察对调试和优化可能产生非预期行为的 AI 应用极为宝贵。

> [!NOTE]
>
> 注意，我们决定在生成式 AI 的 Semantic Conventions 中使用通过 [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api/) 规范[发出的事件][events emitted]。Events 让我们可以为捕获的用户提示和模型响应定义专门的[语义约定](https://opentelemetry.io/docs/specs/semconv/general/events/)。这部分对 API 的扩展仍在开发中，被视为不稳定。

[events emitted]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/v1.40.0/specification/logs/api.md#emit-an-event

### 通过厂商专属属性扩展可观测性

Semantic Conventions 还为 OpenAI、Azure Inference API 等平台定义了厂商专属属性，确保遥测既捕获通用细节也捕获厂商专属细节。这种灵活性支持多平台监控和更深入的洞察。

## 构建 OpenAI 的 Python 插桩库

这个基于 Python 的 OpenTelemetry 库捕获 OpenAI 模型的关键遥测信号，为开发者提供开箱即用、面向 AI 工作负载的可观测性方案。该库[托管在 OpenTelemetry Python Contrib 仓库](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/opentelemetry-instrumentation-openai-v2%3D%3D2.0b0/instrumentation-genai/opentelemetry-instrumentation-openai-v2)，自动从 OpenAI 模型交互中采集遥测数据，包括请求与响应元数据及 token 用量。

随着生成式 AI 应用的增长，其他语言的插桩库也将陆续推出，把 OpenTelemetry 的支持扩展到更多工具和环境。当前库聚焦 OpenAI，凸显其在 AI 开发中的流行度与需求，是极具价值的首个实现。

### 用法示例

下面是一个用 OpenTelemetry Python 库监控使用 OpenAI 客户端的生成式 AI 应用的示例。

安装 OpenTelemetry 依赖：

```shell
pip install opentelemetry-distro
opentelemetry-bootstrap -a install
```

设置以下环境变量，按需更新端点和协议：

```shell
OPENAI_API_KEY=<replace_with_your_openai_api_key>

OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_SERVICE_NAME=python-opentelemetry-openai
OTEL_LOGS_EXPORTER=otlp_proto_http
# Set to false or remove to disable log events
OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true
```

然后在你的 Python 应用中加入以下代码：

```python
import os
from openai import OpenAI

client = OpenAI()
chat_completion = client.chat.completions.create(
    model=os.getenv("CHAT_MODEL", "gpt-4o-mini"),
    messages=[
        {
            "role": "user",
            "content": "Write a short poem on OpenTelemetry.",
        },
    ],
)
print(chat_completion.choices[0].message.content)
```

然后用 `opentelemetry-instrument` 运行示例：

```shell
opentelemetry-instrument python main.py
```

如果你没有运行中的服务来采集遥测，可以用以下命令导出到控制台：

```shell
opentelemetry-instrument --traces_exporter console --metrics_exporter console python main.py
```

[这里有一个完整示例](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/fecd8afac9ecc3fdc0d581fbaad2e063a2f8018d/instrumentation-genai/opentelemetry-instrumentation-openai-v2/examples?from_branch=main)。

通过这简单的插桩，你就能从生成式 AI 应用中开始捕获 traces。下面是一个用于本地调试的 [Aspire Dashboard](https://learn.microsoft.com/dotnet/aspire/fundamentals/dashboard/standalone?tabs=bash) 示例。

要启动 Aspire Dashboard，运行以下 `docker` 命令，然后在浏览器打开 `localhost:18888`：

```shell
docker run --rm -it -d -p 18888:18888 -p 4317:18889 -p 4318:18890 --name aspire-dashboard mcr.microsoft.com/dotnet/aspire-dashboard:9.0
```

![Aspire Dashboard 中的聊天 trace](<https://opentelemetry.io/blog/2024/otel-generative-ai/aspire-dashboard-trace.png)

下面是 [Jaeger](https://www.jaegertracing.io/docs/getting-started/#all-in-one) 中捕获到的类似 trace。

要启动 Jaeger，运行以下 `docker` 命令，并在浏览器打开 `localhost:16686`：

```shell
docker run --rm -it -d -p 16686:16686 -p 4317:4317 -p 4318:4318 --name jaeger jaegertracing/all-in-one:latest
```

![Jaeger 中的聊天 trace](<https://opentelemetry.io/blog/2024/otel-generative-ai/jaeger-trace.png)

也可以轻松捕获聊天的内容历史，用于调试和改进应用。只需如下设置环境变量 `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`：

```shell
export OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=True
```

这会开启内容捕获，采集包含 payload 的 OpenTelemetry events：

![Aspire Dashboard 中的内容捕获](<https://opentelemetry.io/blog/2024/otel-generative-ai/aspire-dashboard-content-capture.png)

下面示意生成式 AI 应用的遥测数据流：

```
  应用 (OpenAI Python 调用)             OTel Collector              后端
  ┌──────────────────────┐   OTLP    ┌──────────────────┐  OTLP  ┌──────────────┐
  │ instrumentation-genai│ ────────▶│ receiver          │───────▶│ Jaeger/      │
  │  - traces (span)     │          │ → processor        │        │ Aspire/      │
  │  - metrics (token等) │          │ → exporter         │        │ Prometheus   │
  │  - events (prompt/   │          └──────────────────┘        └──────────────┘
  │     response 内容)   │
  └──────────────────────┘
```

## 携手塑造生成式 AI 可观测性的未来

社区协作是 OpenTelemetry 成功的关键。我们邀请开发者、AI 从业者和组织贡献、反馈或参与讨论。欢迎探索 OpenTelemetry Python Contrib 项目、贡献代码，或在 AI 可观测性持续演进中帮助塑造它。

我们已有来自 [Amazon](https://aws.amazon.com/)、[Elastic](https://www.elastic.co/)、[Google](https://www.google.com/)、[IBM](https://www.ibm.com)、[Langtrace](https://www.langtrace.ai/)、[Microsoft](https://www.microsoft.com/)、[OpenLIT](https://openlit.io/)、[Scorecard](https://www.scorecard.io/)、[Traceloop](https://www.traceloop.com/) 等机构的贡献者！

欢迎加入社区！更多信息见 [生成式 AI 可观测性项目页面](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md?from_branch=main)。

_本文也[发布于 CNCF 博客][appears on the CNCF blog]。_

[appears on the CNCF blog]: <https://www.cncf.io/blog/2025/01/20/opentelemetry-for-generative-ai/>

---

## 总结

**关键结论**

- 随着组织越来越多地采用大型语言模型（LLM）和其他生成式 AI 技术，确保可靠的性能、效率和安全性对于满足用户期望、优化资源成本和防范意外输出至关重要
- OpenTelemetry 正在增强对生成式 AI 的可观测性支持
- 两个主要资产正在开发中：语义约定和插桩库

**行文脉络**

- 生成式 AI 的关键信号
- 构建 OpenAI 的 Python 插桩库
- 携手塑造生成式 AI 可观测性的未来

*（本段由正文结构与核心要点自动整理。）*
