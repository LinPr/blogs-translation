# AI Agent 可观测性 —— 标准演进与最佳实践

> 原文标题：AI Agent Observability - Evolving Standards and Best Practices
> 原文链接：<https://opentelemetry.io/blog/2025/ai-agent-observability/>
> 发布日期：2025-01-29

---

## 核心要点

- 随着 AI Agent 在 2025 年成为 AI 领域的重要发展方向，其可观测性需求变得至关重要
- AI Agent 是结合 LLM 能力、外部工具和高级推理来实现目标的应用系统
- 由于其非确定性特性，遥测数据不仅用于监控和故障排查，还作为反馈循环用于持续改进 Agent 质量
- 目前已确立了 AI Agent 应用的语义约定草案，并正在推进 AI Agent 框架的通用语义约定

## 导读

随着 AI Agent 在 2025 年成为 AI 领域的重要发展方向，其可观测性需求变得至关重要；AI Agent 是结合 LLM 能力、外部工具和高级推理来实现目标的应用系统；由于其非确定性特性，遥测数据不仅用于监控和故障排查，还作为反馈循环用于持续改进 Agent 质量。全文分 4 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

## 2025：AI Agent 之年

AI Agent 正在成为 2025 年人工智能的下一个重大飞跃。从自动化工作流到智能决策，AI Agent 将驱动跨行业的众多应用。然而，伴随这一演进而来的，是对 AI Agent 可观测性（observability）的迫切需求——尤其在把这些 Agent 扩展到企业级规模时。如果没有恰当的监控、追踪（tracing）和日志机制，要在 AI Agent 驱动的应用中诊断问题、提升效率并保证可靠性将非常困难。

> 💡 **译注**：AI Agent（智能体）指由 LLM 驱动、能自主调用工具完成多步任务的应用程序。其非确定性（同一输入可能产出不同输出）使得"可观测性"不仅是排障手段，更是持续改进的反馈回路。

### 什么是 AI Agent

AI Agent 是一类应用，它结合了 LLM 能力、连接外部世界的工具，以及高阶推理能力，以达成预期的最终目标或状态；换个角度看，Agent 也可以被视为一种系统——LLM 动态地指挥自身的处理流程和工具使用，掌控完成任务的方式。

![基于 RAG 的应用示例（含 ReAct 推理/规划）](<https://opentelemetry.io/blog/2025/ai-agent-observability/ai-agent.png)
<small>_图片来源_：
[Google AI Agent 白皮书](https://www.kaggle.com/whitepaper-agents)。</small>

关于 AI Agent 的更多信息，可参见：

- [Google：What is an AI agent?](https://cloud.google.com/discover/what-are-ai-agents)
- [IBM：What are AI agents?](https://www.ibm.com/think/topics/ai-agents)
- [MicroSoft：AI agents — what they are, and how they'll change the way we work](https://news.microsoft.com/source/features/ai/ai-agents-what-they-are-and-how-theyll-change-the-way-we-work/)
- [AWS：What are AI Agents?](https://aws.amazon.com/what-is/ai-agents/)
- [Anthropic：Building effective agents](https://www.anthropic.com/research/building-effective-agents)

### 可观测性及其延伸

通常，应用的遥测数据（telemetry）用于监控和排障。但在 AI Agent 场景下，由于其非确定性，遥测还充当反馈回路——作为评估工具的输入，持续学习并改进 Agent 质量。

考虑到 GenAI 的可观测性与评估工具来自不同厂商，为遥测数据建立统一"形状"的标准至关重要，以避免被厂商或框架专有格式锁定。

> 💡 **译注**：GenAI（生成式 AI）可观测性是 OpenTelemetry 正在推进的新领域，目标是把 LLM 调用、Agent 决策、工具调用等都纳入统一的 traces/metrics/logs 体系。

## AI Agent 可观测性的现状

随着 AI Agent 生态持续成熟，对标准化、健壮可观测性的需求日益凸显。一些框架提供内建插桩（built-in instrumentation），另一些则依赖与可观测性工具的集成。这种碎片化局面凸显了 [GenAI 可观测性项目](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md?from_branch=main) 与 OpenTelemetry 新兴语义约定（semantic conventions）的重要性——它们旨在统一遥测数据的采集与上报方式。

### 厘清 AI Agent 应用 vs. AI Agent 框架

区分 **AI Agent 应用**与 **AI Agent 框架**非常关键：

- **AI Agent 应用**指独立运行、自主完成特定任务的 AI 实体。
- **AI Agent 框架**提供开发、管理和部署 AI Agent 所需的基础设施，通常比从零搭建更高效。例子包括：
  [IBM Bee AI](https://github.com/i-am-bee)、
  [IBM wxFlow](https://github.com/IBM/wxflows/)、
  [CrewAI](https://www.crewai.com/)、
  [AutoGen](https://microsoft.github.io/autogen/dev/)、
  [Semantic Kernel](https://github.com/microsoft/semantic-kernel)、
  [LangGraph](https://www.langchain.com/langgraph)、
  [PydanticAI](https://ai.pydantic.dev/) 等。

![AI Agent 应用 vs AI Agent 框架](<https://opentelemetry.io/blog/2025/ai-agent-observability/agent-agent-framework.png)

### 建立标准化的语义约定

当前，OpenTelemetry 内的 [GenAI 可观测性项目](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md?from_branch=main) 正积极定义语义约定以标准化 AI Agent 可观测性。这项工作主要由以下两部分推动：

- **Agent 应用语义约定**——已起草并最终确定了一份 AI Agent 应用语义约定草案，作为 [OpenTelemetry 语义约定仓库](https://github.com/open-telemetry/semantic-conventions/issues/1732) 讨论的一部分。最初的 AI Agent 语义约定基于 [Google 的 AI Agent 白皮书](https://www.kaggle.com/whitepaper-agents)，为定义可观测性标准奠定了基础。后续我们将继续完善和增强这一初始约定，使其更健壮、更全面。
- **Agent 框架语义约定**——现在的重心已转向为所有 AI Agent 框架定义通用语义约定。相关工作在 [这个 OpenTelemetry issue](https://github.com/open-telemetry/semantic-conventions/issues/1530) 中讨论，旨在为 IBM Bee Stack、IBM wxFlow、CrewAI、AutoGen、LangGraph 等框架建立标准化方法。此外，不同 AI Agent 框架在遵循通用标准的同时，可以定义各自的"框架厂商专有语义约定"。

通过建立这些约定，我们确保 AI Agent 框架能上报标准化的 metrics、traces 和 logs，使集成可观测性方案、跨框架比较性能更加容易。

> 💡 **译注**：Semantic Conventions（语义约定 / SemConv）规定了属性名及其含义（如 `gen_ai.request.model` 表示请求所用的模型名），让不同实现产出的数据可互通。OpenTelemetry 中已有针对模型的实验性约定，见 [GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。

注：OpenTelemetry 已有针对模型的实验性约定，见 [GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。

### 插桩方式

要让系统可观测，就必须对其进行插桩（instrumentation）：即系统各组件的代码必须[发出 traces、metrics 和 logs](https://opentelemetry.io/docs/concepts/instrumentation/)。

> 💡 **译注**：插桩（Instrumentation）是指在代码中加入生成遥测数据的逻辑。OpenTelemetry 区分"手动插桩"（在业务代码中显式调用 API）与"自动插桩"（由 SDK 或 Agent 自动注入）。

不同 AI Agent 框架实现可观测性的方式各异，主要分为两类：

#### 方式一：内建插桩

第一种方式是实现内建插桩，直接按 OpenTelemetry 语义约定发出遥测。这意味着可观测性是原生功能，用户能无缝跟踪 Agent 性能、任务执行和资源使用。CrewAI 等框架采用这种模式。

作为 Agent 框架开发者，采用内建插桩的优缺点如下：

- 优点
  - 你需要承担维护遥测插桩代码、保持其最新的开销。
  - 对不熟悉 OpenTelemetry 配置的用户，简化了上手成本。
  - 可在发布日即对新功能提供插桩，同时保密新功能本身。
- 缺点
  - 对不需要可观测性的用户，给框架增加了负担。
  - 若框架的 OpenTelemetry 依赖落后于上游更新，存在版本锁定风险。
  - 对偏好自定义插桩的高级用户，灵活性较低。
  - 可能得不到熟悉当前语义约定的 OTel 贡献者的反馈/评审。
  - 你的插桩可能落后于最佳实践/约定（不仅是 OTel 库依赖的版本）。
- 若考虑采用此方式，建议遵循以下最佳实践：
  - 提供配置项，让用户能方便地启用/禁用框架内建插桩的遥测采集。
  - 提前规划用户可能使用其他外部插桩包，避免冲突。
  - 若选择此路径，可考虑把你的 Agent 框架列入 [OpenTelemetry registry](https://opentelemetry.io/ecosystem/registry/)。
- 作为 Agent 应用开发者，你可能倾向于选择带内建插桩的框架，如果……
  - 你的 Agent 应用代码对外部包依赖较少。
  - 需要开箱即用的可观测性，无需手动配置。

#### 方式二：通过 OpenTelemetry 插桩

第二种方式是把 OpenTelemetry 插桩库发布到一些 GitHub 仓库。这些插桩库可被导入 Agent，并按 OpenTelemetry 语义约定配置发出遥测。

通过 OpenTelemetry 发布插桩有两种选择：

- 方式 1：在自己的仓库/包中做外部插桩，如 [Traceloop OpenTelemetry Instrumentation](https://github.com/traceloop/openllmetry/tree/c2974c94f593df42353ad48c9170d039ab1a0c3f/packages?from_branch=main)、[Langtrace OpenTelemetry Instrumentation](https://github.com/Scale3-Labs/langtrace-python-sdk/tree/462a04b361f62314fb6d2d873cd866959152aa35/src/langtrace_python_sdk/instrumentation?from_branch=main) 等。
- 方式 2：在 OpenTelemetry 官方仓库中做外部插桩，如 [instrumentation-genai](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/5560324cff80148de07324715aef5efa1e6242c1/instrumentation-genai?from_branch=main) 等。

两种方式都可行，但长期目标是把代码托管在 OpenTelemetry 官方仓库中，例如 Traceloop 正尝试把[插桩代码捐献给 OpenTelemetry](https://github.com/open-telemetry/community/issues/2571)。

作为 Agent 框架开发者，通过 OpenTelemetry 插桩的优缺点如下：

- 优点
  - 把可观测性与核心框架解耦，减少框架负担。
  - 借助 OpenTelemetry 社区驱动的维护来更新插桩。
  - 允许用户按需组合 contrib 库（如云厂商、LLM 厂商）。
  - 更有可能利用围绕语义约定和零代码插桩的最佳实践。
- 缺点
  - 若用户依赖不兼容或过时的 contrib 包（包括安装期和运行期），存在碎片化风险。
  - 当 OpenTelemetry 评审队列中 PR 过多时，开发速度会变慢。
- 此方式的最佳实践：
  - 确保与流行的 OpenTelemetry contrib 库（如 LLM 厂商、向量数据库）兼容。
  - 提供清晰的文档，说明推荐的 contrib 包及配置示例。
  - 避免重复造轮子，与现有 OpenTelemetry 标准对齐。
- 作为 Agent 应用开发者，你可能倾向于选择带内建插桩的框架，如果……
  - 你需要对遥测来源和目的地进行细粒度控制。
  - 你的用例需要把可观测性与利基或自定义工具集成。

**注意：** 无论采用哪种方式，所有 AI Agent 框架都应采纳 AI Agent 框架语义约定，以确保可观测性数据的互操作性与一致性。

## AI Agent 可观测性的未来

展望未来，AI Agent 可观测性将持续演进：

- **更健壮的语义约定**，覆盖边缘场景和新兴 AI Agent 框架。
- **统一的 AI Agent 框架语义约定**，确保跨框架互操作性，同时允许厂商专有扩展的灵活性。
- **持续完善 AI Agent 语义约定**，精炼初始标准并应对 AI Agent 演进带来的新挑战。
- **改进的工具**，用于监控、调试和优化 AI Agent。
- **与 AI 模型可观测性更紧密的集成**，提供 AI 驱动应用的端到端可见性。

## OpenTelemetry GenAI SIG 的角色

[OpenTelemetry 中的 GenAI 特别兴趣组（SIG）](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md?from_branch=main) 正积极定义 [GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)，覆盖以下关键领域：

- LLM 或模型语义约定
- VectorDB（向量数据库）语义约定
- AI Agent 语义约定（更广泛 GenAI 语义约定中的关键组成部分）

除约定外，SIG 还把范围扩展到为 Python 等语言的 Agent 和模型提供插桩覆盖。随着 AI Agent 日益复杂，可观测性将在确保其可靠性、效率和可信赖性方面发挥基础性作用。建立标准化的 AI Agent 可观测性方法需要协作，我们邀请更广泛的 AI 社区共同贡献。

我们期待与不同 AI Agent 框架社区合作，共同建立最佳实践并完善这些标准。你的洞见和贡献将帮助塑造 AI 可观测性的未来，培育更透明、更高效的 AI 生态。

别错过帮助塑造 GenAI 可观测性行业标准未来的机会！欢迎加入 [CNCF Slack](https://slack.cncf.io) 的 `#otel-genai-instrumentation` 频道，或参加 [GenAI SIG 会议](https://github.com/open-telemetry/community/blob/5125996b5d159ff9aaa906f9a25226a821dc7bed/projects/gen-ai.md?from_branch=main#meeting-times)。

---

## 总结

**关键结论**

- 随着 AI Agent 在 2025 年成为 AI 领域的重要发展方向，其可观测性需求变得至关重要
- AI Agent 是结合 LLM 能力、外部工具和高级推理来实现目标的应用系统
- 由于其非确定性特性，遥测数据不仅用于监控和故障排查，还作为反馈循环用于持续改进 Agent 质量

**行文脉络**

- 2025：AI Agent 之年
- AI Agent 可观测性的现状
- AI Agent 可观测性的未来
- OpenTelemetry GenAI SIG 的角色

*（本段由正文结构与核心要点自动整理。）*
