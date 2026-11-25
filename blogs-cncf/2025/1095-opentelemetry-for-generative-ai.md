# 面向生成式 AI 的 OpenTelemetry

> 原文标题：OpenTelemetry for generative AI
> 原文链接：https://www.cncf.io/blog/2025/01/20/opentelemetry-for-generative-ai/
> 发布日期：2025-01-20

---

## 核心要点

- OpenTelemetry 正在为生成式 AI 专门扩展，核心是两件资产：**Semantic Conventions（语义约定）**与**插桩库（Instrumentation Libraries）**。
- 首个插桩库是 **Python 版**，目标是 OpenAI Python SDK，位于 `opentelemetry-python-contrib` 仓库的 `instrumentation-genai` 目录下，包名为 `opentelemetry-instrumentation-openai-v2`。
- GenAI 语义约定用**三种信号**刻画模型行为：Traces（单次交互生命周期，含 `temperature`、`top_p` 等输入参数）、Metrics（请求量、延迟、token 数）、Events（prompt 与 response 原文）。
- prompt 与 response 的内容捕获走的是 **Logs API 的 event**，而不是新增一种信号；该 API 扩展仍处于 **unstable** 阶段。
- 内容捕获默认**关闭**，需要显式设 `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true` 才会把 payload 写进 event。
- 语义约定同时定义 vendor-specific 属性（如 OpenAI、Azure Inference API），既保留通用字段也容纳厂商特有细节。

## 导读

LLM 应用最难排查的不是「服务挂了」，而是「回答不对、越来越贵、慢得莫名其妙」——这三类问题都无法靠 QPS 和错误率回答。这篇文章讲的是 OpenTelemetry 如何为这类负载补上观测能力：用 Semantic Conventions 统一「一次模型调用」该记录什么，用插桩库自动把这些字段采出来。文中给出了从安装依赖、配环境变量到用 `opentelemetry-instrument` 启动的完整示例，也说明了内容捕获为什么必须默认关闭。文末列出了参与共建的公司，可以看出这块标准正处在多方共同塑形的早期阶段。

---

随着组织越来越多地采用大语言模型（LLM）与其他生成式 AI 技术，保证可靠性能、效率与安全性，对满足用户期望、优化资源成本以及防范非预期输出都至关重要。对 AI 的运行、行为与结果做有效的可观测性，能帮助达成这些目标。OpenTelemetry 正在被专门针对生成式 AI 做增强，以支撑这些需求。

为实现这一点，有两项主要资产正在开发中：**Semantic Conventions** 与 **Instrumentation Libraries**。第一个插桩库的目标是 [OpenAI Python API 库](https://pypi.org/project/openai/)。

[**Semantic Conventions**](https://opentelemetry.io/docs/concepts/semantic-conventions/)为遥测数据的结构与采集方式建立跨平台的标准化准则，定义输入、输出与运行细节。对生成式 AI 而言，这些约定通过标准化模型参数、响应元数据、token 用量等属性，把对 AI 模型的监控、故障排查与优化流程理顺。这种一致性让可观测性能跨工具、跨环境、跨 API 生效，帮助组织轻松跟踪性能、成本与安全性。

[**Instrumentation Library**](https://opentelemetry.io/docs/specs/otel/overview/#instrumentation-libraries)正在 [OpenTelemetry Python Contrib](https://github.com/open-telemetry/opentelemetry-python-contrib) 的 [instrumentation-genai](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation-genai) 项目下开发，目标是自动化生成式 AI 应用的遥测采集。首个版本是一个用于给 OpenAI 客户端调用插桩的 Python 库。这个库捕获 span 与 event，以结构化格式收集模型输入、响应元数据、token 用量等关键数据。

## 生成式 AI 的关键信号

[生成式 AI 的语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)聚焦于通过三种主要信号来捕捉对 AI 模型行为的洞察：[Traces](https://opentelemetry.io/docs/concepts/signals/traces/)、[Metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 和 [Events](https://opentelemetry.io/docs/specs/otel/logs/event-api/)。

这三种信号共同构成一套完整的监控框架，支持更好的成本管理、性能调优与请求追踪。

同一次模型调用会被拆解到三条不同的管道上，各自承载不同类型的观测数据：

{{< figure src="/images/posts/cncf/1095-opentelemetry-for-generative-ai/01-three-signals.svg"
    caption="一次调用拆成三类信号：Trace 记录本次交互的参数与结果，Metric 聚合整体消耗，Event 才承载 prompt 与 response 原文。" >}}

### Traces：追踪模型交互

Traces 跟踪每一次模型交互的生命周期，覆盖输入参数（例如 `temperature`、`top_p`）以及 token 数量、错误等响应细节。它们让每一次请求都变得可见，有助于识别瓶颈、分析设置对模型输出的影响。

### Metrics：监控用量与性能

Metrics 聚合请求量、延迟、token 数量等高层指标，对管理成本与性能至关重要。对存在速率限制与成本考量的、依赖 API 的 AI 应用来说，这些数据尤其关键。

### Events：捕获详细交互

Events 记录模型执行过程中的详细时刻，例如用户 prompt 与模型响应，提供细粒度的交互视图。对可能在运行中出现非预期行为的 AI 应用来说，这些洞察在调试与优化时非常宝贵。

#### 说明

注意，我们决定在生成式 AI 的语义约定中采用通过 [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api/) 规范[发出 event](https://opentelemetry.io/docs/specs/otel/logs/api/#emit-an-event) 的方式。Event 让我们能为所捕获的用户 prompt 与模型响应定义具体的[语义约定](https://opentelemetry.io/docs/specs/semconv/general/events/)。这项 API 扩展仍在开发中，被视为不稳定（unstable）。

> 💡 **译注**：为什么用 event 而不是新增一种信号？因为 prompt 与 response 的原文是**有结构的高基数字段**——每次调用的内容都不一样，既不适合塞进 span 属性（会把 span 撑爆、且 span 属性本就倾向低频可聚合），也不是指标的聚合对象。OTel 的 Logs API 恰好提供了「带属性的离散记录」这一原语，event 就是它上面的结构化入口。代价是这个 API 还没定稿：一旦语义约定调整，已落地的后端清洗规则、脱敏规则与存储 schema 都要跟着改。这也是为什么内容捕获必须默认关闭——先解决稳定性问题，再谈要不要采原文。

### 用厂商专属属性扩展可观测性

语义约定还为 OpenAI、Azure Inference API 等平台定义了厂商专属属性，确保遥测既能捕获通用细节，也能捕获特定提供商的细节。这种额外的灵活性支撑了多平台监控与更深入的洞察。

## 构建面向 OpenAI 的 Python 插桩库

这个基于 Python 的 OpenTelemetry 库为 OpenAI 模型捕获关键遥测信号，为开发者提供一套面向 AI 工作负载、开箱即用的可观测性方案。该库[托管在 OpenTelemetry Python Contrib 仓库中](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/opentelemetry-instrumentation-openai-v2%3D%3D2.0b0/instrumentation-genai/opentelemetry-instrumentation-openai-v2)，自动从 OpenAI 模型交互中采集遥测数据，包括请求与响应元数据以及 token 用量。

随着生成式 AI 应用的增长，针对其他语言的插桩库也会陆续推出，把 OpenTelemetry 的支持扩展到更多工具与环境。当前这个库聚焦 OpenAI，反映了它在 AI 开发中的流行度与需求，是一个有价值的首个实现。

### 用法示例

下面是一个用 OpenTelemetry Python 库监控基于 OpenAI 客户端的生成式 AI 应用的示例。

安装 OpenTelemetry 依赖：

```
pip install opentelemetry-distro
opentelemetry-bootstrap -a install
```

设置以下环境变量，并按需更新 endpoint 与 protocol：

```
OPENAI_API_KEY=<replace_with_your_openai_api_key>

OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_SERVICE_NAME=python-opentelemetry-openai
OTEL_LOGS_EXPORTER=otlp_proto_http
OTEL_PYTHON_LOGGING_AUTO_INSTRUMENTATION_ENABLED=true
# Set to false or remove to disable log events
OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true
```

然后在你的 Python 应用中包含以下代码：

```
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

接着用 `opentelemetry-instrument` 运行示例：

```
opentelemetry-instrument python main.py
```

如果你没有正在运行的服务来收集遥测数据，可以用下面的方式导出到控制台：

```
opentelemetry-instrument --traces_exporter console --metrics_exporter console python main.py
```

这里有一份[完整示例](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation-genai/opentelemetry-instrumentation-openai-v2/examples/)。

有了这样简单的插桩，就可以开始从生成式 AI 应用中捕获 trace。下面是用于本地调试的 [Aspire Dashboard](https://learn.microsoft.com/dotnet/aspire/fundamentals/dashboard/standalone?tabs=bash) 中的一个示例。

启动 Aspire Dashboard，运行下面的 `docker` 命令并打开浏览器访问 `localhost:18888`：

```
docker run --rm -it -d -p 18888:18888 -p 4317:18889 -p 4318:18890 --name aspire-dashboard mcr.microsoft.com/dotnet/aspire-dashboard:9.0
```

下面是在 [Jaeger](https://www.jaegertracing.io/docs/1.63/getting-started/#all-in-one) 中捕获的类似 trace。

启动 Jaeger，运行下面的 `docker` 命令并打开浏览器访问 `localhost:16686`。

```
docker run --rm -it -d -p 16686:16686 -p 4317:4317 -p 4318:4318 --name jaeger jaegertracing/all-in-one:latest
```

捕获聊天内容历史用于调试和改进应用也很简单。只需按如下方式设置环境变量 `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`：

```
export OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=True
```

这会开启内容捕获，收集包含 payload 的 OpenTelemetry event。

## 一起塑造生成式 AI 可观测性的未来

社区协作是 OpenTelemetry 成功的关键。我们邀请开发者、AI 从业者和组织参与贡献、反馈或加入讨论。探索 OpenTelemetry Python Contrib 项目，贡献代码，或在 AI 持续演进的过程中帮助塑造它的可观测性。

我们现在有来自 [Amazon](https://aws.amazon.com/)、[Elastic](https://www.elastic.co/)、[Google](https://www.google.com/)、[IBM](https://www.ibm.com/)、[Langtrace](https://www.langtrace.ai/)、[Microsoft](https://www.microsoft.com/)、[OpenLIT](https://openlit.io/)、[Scorecard](https://www.scorecard.io/)、[Traceloop](https://www.traceloop.com/) 等组织的贡献者！

欢迎加入社区！更多信息见[生成式 AI 可观测性项目页面](https://github.com/open-telemetry/community/blob/main/projects/gen-ai.md)。

---

## 总结

- **GenAI 观测的难点在「内容」，而不在「调用」。** 请求量、延迟、错误率这些常规指标只能告诉你服务活着；真正决定质量的 prompt 与 response 是高频变化的长文本，必须作为 event 单独承载，而不是塞进 span 属性或指标标签。
- **三类信号的分工是清晰的，不要混用。** Trace 回答「这一次调用经历了什么」，Metric 回答「整体消耗了多少」，Event 回答「具体说了什么」。混用最典型的后果是把 prompt 写进指标标签，直接引爆 cardinality。
- **内容捕获默认关闭是刻意设计，而非遗漏。** prompt 里可能有用户隐私、密钥、内部数据；同时 event API 尚未定稿。开启即意味着你要自己承担脱敏、采样与存储成本。
- **`temperature`、`top_p` 这类参数进 trace 是有实际价值的。** 模型输出漂移时，第一件事就是确认采样参数有没有被人改过——把它和响应一起记录，才能做归因。
- **最先落地的插桩目标是 OpenAI 的 Python SDK**，这与实际使用分布一致，但也意味着非 OpenAI provider、非 Python 技术栈的支持要等后续库跟上。
- 一句话：OpenTelemetry 给生成式 AI 补的不是「更多指标」，而是让「一次模型调用」成为可被结构化记录、可被跨厂商比较的观测单元。
