# Jaeger 在 KubeCon 上预览面向 OpenTelemetry Trace 的 AI 辅助排障与 GenAI 可观测性

> 原文标题：Jaeger Previews AI-Assisted Troubleshooting and GenAI Observability for OpenTelemetry Traces at KubeCon
> 原文链接：https://www.cncf.io/blog/2026/11/10/jaeger-previews-ai-assisted-troubleshooting-and-genai-observability-for-opentelemetry-traces-at-kubecon/
> 发布日期：2026-11-10

---

## 核心要点

- Jaeger **v2.22** 提供实验性 AI 能力：产品内自然语言助手 Ask Jaeger、原生 MCP 端点（9 个工具）、可复用诊断技能、GenAI 感知的 trace 可视化。
- 核心设计原则是 **progressive disclosure**：只按调查步骤取回必要的 trace 证据，不把整条 trace 塞给语言模型。
- MCP 端点提供 9 个聚焦工具，覆盖服务与 trace 发现、错误检查、服务拓扑映射、关键路径识别与单个 span 检查。
- 架构组合 MCP、ACP、AG-UI 与 OpenTelemetry，不绑定单一模型或专有 agent 框架；任何兼容 ACP 的 agent 都能接入。
- 内置两项诊断技能：错误根因分析、N+1 查询检测。
- 背景数据：CNCF 2025 年度调查显示，66% 已运行 GenAI 工作负载的组织用 Kubernetes 承载部分或全部推理。

## 导读

AI 排障工具很多，Jaeger 这篇的独特之处是它对"证据"的处理方式：助手不直接给结论，而是把每次工具调用展示在界面上，工程师能看到 AI 到底查了什么才得出判断。这和"让模型读完整条 trace 然后回答"是两种完全不同的工程取向，前者牺牲一点自动化换取可审计。文章还透露了一个值得记住的数字——66% 的 GenAI 工作负载已经跑在 Kubernetes 上，这意味着 GenAI 可观测性不是未来议题，而是已经在生产环境里发生的事。

---

*新的实验性能力为 Jaeger 带来自然语言排障、原生 MCP 工具与 GenAI 感知的 trace 可视化*

随着 AI 应用进入生产环境，开发者和平台团队在理解复杂分布式系统行为方面面临新的挑战。传统应用产生的 trace 已经包含数百甚至数千个 span，定位性能瓶颈和排查故障本就不易。AI 应用又叠加了一层复杂度：模型调用、agent 决策、检索操作和工具执行带来了新的可观测性需求。

在 KubeCon + CloudNativeCon North America 2026 上，CNCF 毕业项目、分布式追踪系统 [Jaeger](https://www.jaegertracing.io/)正在预览其首个集成的 AI 辅助排障与生成式 AI（GenAI）可观测性体验。

这些实验性能力在 Jaeger v2.22 中提供，把产品内的 AI 助手、原生 Model Context Protocol（MCP）工具、可复用的诊断技能，以及专门的 GenAI trace 可视化组合在一起。它们共同帮助工程师用自己已经在采集的 OpenTelemetry 数据调查复杂系统，同时保持对 AI 生成结论背后证据的可见性。

## 把 AI 辅助排障带入分布式追踪

调查分布式 trace 传统上要求工程师手动浏览各个 span、识别依赖关系，并把导致失败的事件拼接起来。随着应用变得更复杂，这个过程越来越耗时。

Jaeger 新的 AI 能力引入了一种有引导的排障方式，帮助工程师定位相关的 trace 信息，而不必逐个检查每个 span。

这次预览引入了以下几项能力：

- **Ask Jaeger：** 一个实验性的产品内自然语言助手，允许工程师以对话方式调查 trace。响应直接流式输出到界面中，并显示可见的工具调用，帮助用户理解助手是如何得出结论的。
- **原生 MCP 集成：** 一个需显式启用的 MCP 端点，提供九个聚焦的工具，用于发现服务与 trace、检查错误、映射服务拓扑、识别关键路径，以及检查单个 span。
- **可复用诊断技能：** 内置的错误根因分析与 N+1 查询检测技能，提供了 AI agent 在排查应用时可以遵循的可重复调查工作流。
- **GenAI 感知的 trace 可视化：** 基于 OpenTelemetry 语义约定的专门视图，帮助团队在分布式 trace 中查看模型交互、agent 活动、检索操作、token 用量、系统指令与工具执行。

一个核心设计原则是 **progressive disclosure（渐进披露）**，它让 AI agent 只取回每一步调查所需的 trace 证据，而不是把整条 trace 发送给语言模型。

> 💡 **译注**：为什么"不把整条 trace 发给模型"是必须的？有三个现实原因。其一是上下文预算：一条含上千 span 的 trace 序列化后轻易超过几十万 token，塞进去既贵又会让模型抓不住重点。其二是信噪比：绝大多数 span 与当前问题无关，模型容易在噪声里编造因果。其三是可审计性：分步取数意味着每一步都有明确的工具调用记录，工程师能复核"它凭什么这么说"。所以 progressive disclosure 不是省钱技巧，而是把"调查过程"本身做成了可回放的数据——这也正是 SRE 团队愿意信任 AI 结论的前提。

这种做法有助于让调查保持聚焦、限制不必要的数据检索，并让工程师可以检查助手结论背后的支撑证据。

"trace 里包含工程师需要的证据，但大型 trace 会把证据埋没在数百上千个 span 之中，"Jaeger 创建者兼维护者 Yuri Shkuro 说。"Jaeger 的 AI 能力为 AI agent 提供了聚焦的工具，用来搜索、映射拓扑、找出关键路径，并且只检查真正重要的 span。工程师可以看到答案背后的工具调用与证据，同时使用的仍然是他们已经在采集的 OpenTelemetry 数据。"

## 把可观测性扩展到 AI agent 与 GenAI 应用

随着组织部署 AI 驱动的应用，可观测性必须超越传统服务与基础设施，覆盖模型和自主 agent 的行为。

与传统应用工作流不同，AI 系统在完成任务之前可能涉及多次模型交互、多个检索步骤和外部工具调用。理解这些交互对诊断失败、评估性能和识别异常行为至关重要。

Jaeger 新的 GenAI trace 可视化构建在 [OpenTelemetry 的 GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)之上，使团队能够把 AI 活动与传统分布式应用的 trace 放在一起查看。

借助这些能力，工程师可以调查模型、agent 与工具之间如何交互，检查 token 消耗，并追踪 AI 应用行为背后的操作序列。

对已经在使用 Jaeger 和 OpenTelemetry 的组织来说，这提供了一条把既有可观测性实践延伸到 AI 工作负载的路径，而无需引入另一套独立的追踪系统。

"AI 应用给本就复杂的生产栈又加了模型调用、token 使用、检索和工具执行，"Jaeger 维护者 Jonah Kowall 说。"Jaeger 让这些交互与分布式系统的其余部分一起变得可见，帮助团队扩展现有的可观测性实践，而不是再造一个孤立的数据孤岛。"

## 基于开放标准构建 AI 可观测性

Jaeger 在 AI 辅助排障上的做法，体现了云原生社区对开放标准、互操作性和厂商中立基础设施的承诺。

新架构把 MCP、Agent Client Protocol（ACP）、AG-UI 和 OpenTelemetry 结合在一起，为"把 AI 助手连接到分布式追踪数据"提供了模块化的基础。

Jaeger 没有把排障能力绑定到单一模型或专有的 agent 框架上，而是让设计支持可替换的组件与可扩展的诊断工作流。

Jaeger 可与任何兼容 ACP 的 agent 协同工作，并且那些会传播 trace 内容的 agent 会出现在 Jaeger 自己的 trace 中——工程师因此可以在 Jaeger 内部观测助手自身的行为。

{{< figure src="/images/posts/cncf/1659-jaeger-previews-ai-assisted-troubleshooting-and-genai-observability-for-opentelemetry-traces-at-kubecon/01-ai-architecture.svg"
    caption="Jaeger AI 能力的四层结构：交互层（Ask Jaeger / AG-UI）、agent 层（任意兼容 ACP 的 agent + 内置诊断技能）、工具层（9 个 MCP 工具）与数据层（OpenTelemetry trace）；助手自身的调用链也会回写成 trace，可在 Jaeger 中观测。" >}}

这一架构支撑三个重要目标：

- **透明性：** 工程师可以检查 AI 辅助调查背后的工具调用与 trace 证据。
- **互操作性：** 开放协议帮助团队集成不同的 AI agent 与组件，而不必绑定单一厂商。
- **可扩展性：** 可复用的诊断技能与模块化集成让社区可以持续构建更多排障能力。

通过把这些原则组合起来，Jaeger 为 AI 辅助运维提供了一个实验性基础，同时让工程师始终保持对调查过程的控制。

## 为什么这对云原生团队重要

对更有效的 AI 辅助排障的需求，正随着 AI 在软件开发和云原生基础设施中的加速采用而增长。AI 工作负载已成为云原生生产环境的一部分。[CNCF 2025 年度调查](https://www.linuxfoundation.org/hubfs/Research%20Reports/CNCF_Annual_Survey_Report_1.15.26.pdf)发现，66% 已经承载 GenAI 工作负载的组织，用 Kubernetes 承载部分或全部推理工作负载。可以预期这一比例还会继续增长。

对 SRE、平台工程师、开发者和 AI 应用团队来说，这些趋势强化了对可观测性工具的需求——它必须同时支持传统分布式系统与新兴 AI 工作负载。

Jaeger 的新能力正是为应对这一挑战而设计：让复杂的 trace 调查更易上手，提供对 AI 应用行为的可见性，并让排障始终建立在可检查的遥测数据之上。

## 开始使用 Jaeger 的 AI 能力

Jaeger 的 AI 辅助排障与 GenAI 可观测性能力以实验性预览形式提供，让社区有机会探索新的工作流并参与塑造其后续发展。

开发者和平台团队可以下载 Jaeger、启用实验性 AI 能力，并按 [AI sidecar 集成指南](https://www.jaegertracing.io/docs/2.23/ai/)开始使用。

参考以下资源：

- [下载 Jaeger](https://www.jaegertracing.io/download/)
- [AI sidecar 指南](https://github.com/jaegertracing/jaeger/blob/main/scripts/ai-sidecar/README.md)
- [Jaeger Discussions](https://github.com/jaegertracing/jaeger/discussions)
- [社区联系方式](https://www.jaegertracing.io/get-in-touch/)

Jaeger 社区欢迎反馈、实验与贡献，因为它还在继续探索开源追踪如何支撑下一代云原生与 AI 应用。

欢迎在 KubeCon + CloudNativeCon North America 2026 期间到 Booth P-11B 与 Jaeger 团队打个招呼！

---

## 总结

- **可审计性优先于自动化程度。** Ask Jaeger 把工具调用直接展示在界面上，progressive disclosure 让每一步取数都有记录；AI 给结论，人核证据，这是 SRE 场景能接受的分工。
- **MCP 是这个设计的枢纽。** 9 个聚焦工具（发现、查错、拓扑、关键路径、span 检查）把 trace 后端的能力暴露成 agent 可调用的原子动作，换模型不换工具。
- **不绑定单一实现。** MCP + ACP + AG-UI + OpenTelemetry 的组合意味着 agent 可替换、协议开放；连助手自己的调用链也会回写成 trace，在本机就能观测它。
- **GenAI 可视化基于 SemConv，不另立体系。** 模型交互、token 用量、检索与工具执行都以 OpenTelemetry GenAI 语义约定为基准，因此能和既有应用 trace 放在同一条时间线上比对。
- **当前是 v2.22 的实验性预览。** 需要显式启用，接入方式走 AI sidecar；适合先在非关键路径上验证工作流，而不是直接替换现有排障流程。
