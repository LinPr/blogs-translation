# Jaeger 如何演进以追踪 AI Agent：把 OpenTelemetry 铺到 GenAI 上

> 原文标题：How Jaeger is evolving to trace AI agents with OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2026/05/26/how-jaeger-is-evolving-to-trace-ai-agents-with-opentelemetry/
> 发布日期：2026-05-26
> 原文作者：Jonah Kowall（Jaeger 项目 Maintainer）

---

## 核心要点

- Jaeger v2 把采集层整体换成 OpenTelemetry Collector 框架，原生吃 OTLP、去掉中间翻译步骤，并把 metrics / logs / traces 收敛到同一部署模型里。
- 这一轮演进的落点是三个协议：MCP 管模型安全取用外部数据、ACP 管 UI 与 AI agent / sidecar 的通信、AG-UI 管对话流式事件，目标是让 Jaeger 变成人和 agent 共同排查故障的工作台。
- 后端要新增一个**无状态**的 ACP 翻译层，把「支付服务里延迟超过 2 秒的 500 错误」这类自然语言约束翻译成确定性的 trace 查询，并把 AI 的活动范围限制在协议翻译与查询生成上，以此压制幻觉风险。
- 前端从 legacy Redux 迁到 Zustand + React Query，用 assistant-ui + AG-UI 做应用内助手，通过流式事件把 trace context（错误日志、tag）喂给后端网关。
- 下一步是可视化 OpenTelemetry GenAI 语义约定：跟踪任务 / 记忆 / 动作（Issue #2664）、AI 沙箱（Issue #3583），以及 RAG 场景下的 embedding 延迟、外部工具调用与 token 用量。

## 导读

微服务时代，分布式追踪从「有用」变成「必需品」，Jaeger 因之成为核心工具。当工作负载换成生成式 AI 应用和自主 agent，追踪的对象变了：一次执行的路径包含 prompt 组装、向量库检索、若干次外部工具调用，传统按 service/tag 手动过滤的方式开始不够用。这篇文章讲 Jaeger 的两步走法——先用 v2 把数据底座换成 OpenTelemetry，再在底座上叠 MCP / ACP / AG-UI 三个协议，让工程与 AI agent 在同一个界面里协作排查。读完之后你应该能判断：这套东西哪些是已落地的设计、哪些还停在 issue 与规范草案阶段。

---

随着软件架构演进，可观测性工具必须跟着适配。当行业转向微服务时，分布式追踪成了必需品，Jaeger 随之成为工程师理解那些碎片化系统的核心工具。现在，随着组织把生成式 AI 应用和自主 agent 引入生产，追踪的需求又变了。要画出一个 AI agent 的执行路径，牵涉到 prompt 组装、向量数据库检索，以及多次外部工具调用。

> "通过采用 Model Context Protocol（MCP）、Agent Client Protocol（ACP）和 Agent–User Interaction Protocol（AG-UI），这个项目正在构建一个让工程师和 AI agent 能够协作的环境。"

Jaeger 正在演进以应对这些新工作负载。这个转变包含两个主要阶段。第一，项目在 Jaeger v2 里重建了核心架构，以原生方式集成 OpenTelemetry。第二，Jaeger 正把能力扩展到标准的数据可视化之外。通过采用 [Model Context Protocol（MCP）](https://modelcontextprotocol.io/)、[Agent Client Protocol（ACP）](https://agentclientprotocol.com/) 和 [Agent–User Interaction Protocol（AG-UI）](https://ag-ui.com/)，项目正在构建一个让工程师和 AI agent 协作的环境。这有助于把 AI pipeline 那些常常超出传统追踪工具能力边界的复杂执行路径画清楚。

## 打地基：Jaeger v2

管理 AI 工作负载需要一条高效的[数据采集 pipeline](https://thenewstack.io/data-pipelines-serve-ai/)。这个需求直接决定了 CNCF 博客文章 [Jaeger v2 released: OpenTelemetry in the core!](https://www.cncf.io/blog/2024/11/12/jaeger-v2-released-opentelemetry-in-the-core/) 里描述的架构调整。

Jaeger v2 用 OpenTelemetry Collector 框架替换了原有的采集机制。这个做法把 metrics、logs 和 traces 收敛进统一的部署模型。通过原生接收 OpenTelemetry Protocol（OTLP），系统去掉了中间的翻译步骤，从而提升摄入性能。这层 OpenTelemetry 集成，为更高级的追踪能力提供了必要的数据基础。

> 💡 **译注**：为什么「去掉翻译步骤」很重要？Jaeger v1 时代的链路是「SDK 发 Jaeger thrift / Zipkin 格式 → jaeger-collector 解析 → 转成内部模型 → 写存储」，每种上游格式都要一份适配代码，模型转换还会丢字段。换成 Collector 框架后，Jaeger 直接复用 OTel 的数据模型与 receiver/exporter 生态：只要上游说 OTLP，字段与语义约定就是同一套，新信号（比如 profiles）接入不需要再改核心。这也是后面「同一个二进制从本地跑到生产」能成立的前提。

## 人与 agent 协作

在 Jaeger v2 之上，项目正在探索让团队分析分布式系统的新方式。目标是让工程师和 AI agent 在调试过程中协作。[CNCF LFX Mentorship](https://www.cncf.io/people/mentoring/) 项目和 [Google Summer of Code（GSoC）](https://summerofcode.withgoogle.com/) 的贡献者正在推进这项工作。

为了支撑 AI 集成，Jaeger 正在采用三个开放标准：[Model Context Protocol（MCP）](https://thenewstack.io/model-context-protocol-roadmap-2026/)、Agent Client Protocol（ACP）和 Agent–User Interaction Protocol（AG-UI）。MCP 标准化了 AI 模型安全访问外部数据源的方式。ACP 提供了 UI 与 AI agent、sidecar 通信的统一方法。两者结合，让 Jaeger 可以当作一个交互式工作空间来用。

## 构建后端协议层

技术实现从后端开始。我们正在构建一个 Agent Client Protocol 层，作为 Jaeger 前端与外部 AI sidecar 之间的**无状态翻译器**。设计与概念验证记录在 [Jaeger backend issue #8252（Implement AG-UI to ACP Jaeger AI）](https://github.com/jaegertracing/jaeger/issues/8252) 和 [issue #8295（Implement ACP-based AI handler）](https://github.com/jaegertracing/jaeger/issues/8295)。

原文用一段 mermaid 图描述这三者的连接关系：Jaeger UI 经 AG-UI 连到 Jaeger v2 内部的 Agent Gateway，Gateway 再经 ACP 连到外部 AI Agent，同时经 MCP 与 Jaeger MCP 双向通信。

{{< figure src="/images/posts/cncf/1493-how-jaeger-is-evolving-to-trace-ai-agents-with-opentelemetry/01-protocol-layer.svg"
    caption="三个协议的分工：AG-UI 负责 UI 拿到流式事件，ACP 负责 Jaeger 与外部 AI agent 对话，MCP 负责让 agent 安全地取用 trace 查询能力。AI 被摆在后端之外，只参与自然语言到查询的翻译。" >}}

关键在于这个翻译层不持有会话状态：它只做协议与查询的转换，因此可以水平扩展，故障时也不需要做状态恢复。

传统上，事故响应者通过手动筛选 service 和 tag 来构造查询。ACP 集成允许后端解析自然语言约束（比如「找出支付服务里延迟超过 2 秒的 500 级错误」），并把它们翻译成确定性的 trace 查询。

组织可以把这个后端配置为使用云端[大语言模型](https://thenewstack.io/ml-and-llm-adoption-challenged-most-often-by-observability/)（LLM）做复杂推理，或使用本地小语言模型（SLM）以满足严格的数据隐私要求。分析深度取决于所选模型，正如[关于托管式与本地 AI 基础设施的行业分析](https://www.algolia.com/blog/engineering/hosted-vs-local-llm-ai-infrastructure)所指出的那样。通过把 AI 的使用限制在协议翻译和查询生成上，该架构把开放式聊天机器人那种幻觉风险压到最低。

### 协作式 UI 工作空间

Jaeger 用户界面也在更新以支持这套后端逻辑。相关工作记录在 [Jaeger UI issue #3313](https://github.com/jaegertracing/jaeger-ui/issues/3313)，我们正在从 legacy Redux 迁到现代的 Zustand + React Query。

前端引入了由 assistant-ui + AG-UI 驱动的应用内助手。UI 通过流式事件把 trace context（比如错误日志和键值 tag）发给后端网关。这允许工程师让助手总结某个特定 span 内的失败路径，减少事故期间人工翻原始日志行的需要。

### 可视化 GenAI 执行路径

除了用 AI 分析标准 trace，项目还在增加对追踪 AI 应用本身的支持。

这项工作在 [Jaeger issue #8401（GenAI integration）](https://github.com/jaegertracing/jaeger/issues/8401) 中描述，重点是可视化快速演进中的 OpenTelemetry GenAI 语义约定。OpenTelemetry 社区正在起草规范，为这些高度动态的工作流标准化遥测数据。关键动作包括针对[Generative AI Agentic Systems（Issue #2664）](https://github.com/open-telemetry/semantic-conventions/issues/2664) 追踪任务、记忆和动作的新兴草案，以及针对 [AI Sandboxes（Issue #3583）](https://github.com/open-telemetry/semantic-conventions/issues/3583) 监控临时性代码执行环境的约定。

> "Jaeger 将在 UI 中映射这些新的标准操作，为 AI 执行路径提供清晰可见性，同时不会把团队锁进厂商私有格式。"

构建 Retrieval-Augmented Generation（RAG）pipeline 和自主 agent 的开发者，需要度量 embedding 模型延迟、跟踪外部工具调用、监控 token 用量。Jaeger 会在 UI 中映射这些新的标准操作，为 AI 执行路径提供清晰的可见性，同时不会把团队锁进厂商私有格式。

### 统一的可观测性：从本地测试到生产

在测试与生产环境之间保持一致是个现实难题。Jaeger 最早普及了「all-in-one」可执行文件以简化本地测试。而因为 Jaeger v2 构建在 OpenTelemetry Collector 之上，开发者在本地和生产里跑的是**完全同一个二进制**。

测试阶段，工程师可以带着本地 SLM 跑 Jaeger v2 容器。这就形成了一个私有沙箱，可以在不把数据暴露给外部 API 的前提下测试生成式 AI 的 trace，或调试 ACP 集成。

生产环境里，平台团队部署同一个统一二进制，Kubernetes 上通常借助 [OpenTelemetry Operator](https://opentelemetry.io/docs/kubernetes/operator/)。组织随后可以把本地 SLM 换成更大的云端 LLM 来处理生产事故分析。这保证了追踪配置从开发到部署保持一致。

下图对比两侧的差异：

{{< figure src="/images/posts/cncf/1493-how-jaeger-is-evolving-to-trace-ai-agents-with-opentelemetry/02-same-binary-two-modes.svg"
    caption="同一个 Jaeger v2 二进制，在本地与生产只差模型规模和部署方式：本地配 SLM 做私有沙箱，生产用 OpenTelemetry Operator 部署并接云端 LLM。trace 配置与数据模型因此保持一致，不需要维护两套采集链路。" >}}

## 下一步

追踪需求正在转变，以容纳 AI 应用的复杂度。通过 Jaeger v2 建立扎实的 OpenTelemetry 底座，并集成 MCP 与 ACP 标准，项目正在调整自己的核心能力。这条技术路径指向一个实际可用的工作流：人类工程师与 AI agent 协作诊断分布式系统的故障。

---

## 总结

1. **数据底座先统一，AI 能力才有意义。** Jaeger v2 用 OTel Collector 框架重写采集层，是后面所有 agent 协作能力的前提；没有统一的 OTLP 模型，翻译层无从下手。
2. **三个协议分工明确，不要混为一谈。** AG-UI 解决「UI 如何收到流式事件」，ACP 解决「UI 与 agent / sidecar 如何对话」，MCP 解决「模型如何安全取用数据」。Jaeger 三个都要用，因为它们各管一段。
3. **把 AI 限制在翻译与查询生成，是刻意的设计约束。** 后端只做自然语言 → 确定性 trace 查询的转换，不做开放式对话，从架构上压制幻觉。
4. **无状态翻译层是运维层面的关键决定。** 会话状态不落在网关，扩容与重启都不需要恢复流程。
5. **很多内容还在 issue 与规范草案阶段。** GenAI 语义约定（#2664、#3583）仍在起草，来自 LFX / GSoC 的贡献者推进中，评估落地时间时要按草案对待，而不是按已发布能力对待。

一句话概括：Jaeger 的这轮演进不是「给追踪器加个聊天框」，而是先统一数据模型、再用协议把 agent 接到正确的层上。
