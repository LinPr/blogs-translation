# ClickHouse 可观测性选型：ClickStack 还是 Grafana

> 原文标题：Choosing Between ClickStack and Grafana for ClickHouse Observability
> 原文链接：https://clickhouse.com/blog/choosing-between-clickstack-and-grafana-for-clickhouse-observability
> 发布日期：2026-07-30
> 原文作者：Alex Fedotyev and David Ryder

---

## 核心要点

- 选型判据不是"哪个工具更好"，而是**工程师的工作方式**：以调查（investigation）为主就选 ClickStack，以消费预制看板、跨系统统一视图为主就选 Grafana。
- ClickStack 是**单引擎设计**，为 ClickHouse 深度优化：日志、指标、链路、会话能在同一分析引擎里原生关联，免写大量 SQL。
- Grafana + ClickHouse plugin 是**多引擎设计**，胜在"大帐篷"式的跨数据源一致性；代价是 ClickHouse 必须套进通用数据源抽象里，无法深度特化。
- 两者共享同一份 ClickHouse 数据，**切换接口不需要改摄入管道、不需要复制存储**，所以决策风险很低、可以后续再加；很多团队最终也正是两个都用（Grafana 做看板层，ClickStack headless 做调查层）。
- ClickStack 提供 **MCP server**，走"bring-your-own-agent"路线：把高层可观测性工具暴露给你自己的 IDE、助手和 agent，而不是绑死某家专有 AI 助手。
- **PromQL 支持仍是实验性**：撰写时兼容约 **65%** 的 PromQL 测试集。重度依赖 Prometheus 告警的组织暂时仍应留在 Grafana。

## 导读

这篇文章回答的是 ClickHouse 用户在存储选型已定之后的第二个问题：上面那层界面用什么。作者没有给"哪个更好"的结论，而是把差异归到设计哲学——Grafana 的监控优先 vs ClickStack 的调查优先——并说明这个哲学差异在凌晨三点的陌生故障里会怎么表现。文章给出两条硬性判据（ClickHouse 是否唯一主库、是否需要跨异构系统统一视图）、一个折中方案（两个都用，ClickStack headless 只做 agent 层），以及一个容易被忽略的时点提醒：PromQL 兼容度会变，选型结论本身也有保鲜期。

## TL;DR

当 ClickHouse 是你的主要可观测性存储、你希望日志、链路、指标、会话和调查（investigation）有一个统一体验、并且认同"自己造 SRE agent"这一理念时，选 ClickStack。当 ClickHouse 只是更广泛、异构的监控版图中的一部分、需要横跨多个系统和数据源时，选 Grafana。不过很多团队也两个都用：Grafana 负责跨数据源可视化，ClickStack 提供集成的 ClickHouse 可观测性体验，并由 MCP 层驱动他们自己的 SRE agent 与调查工作流。

随着 ClickHouse 在可观测性数据领域越来越受欢迎，讨论的重点也发生了转移。对许多团队来说，存储引擎的选择其实已经定了——因为 ClickHouse 同时具备高摄入速率、业界领先的压缩、快速分析查询，以及长期保留原始遥测而无需依赖激进采样或预聚合（rollup）的能力。

下一个问题是：在它上面构建哪一层界面。过去这只意味着选一个可视化层。而现在，它还越来越意味着选择承载新兴 agentic 工作流的平台。

对 ClickHouse 用户而言，两个最常见的选项已经浮现：用 Grafana 配 ClickHouse plugin，或者用 ClickStack——一个专为 ClickHouse 构建的可观测性平台。本文将剖析两种方案各自的强项、它们背后的设计哲学差异，以及各自在什么场景下是正确的工具。

> 本文假定你已选定 ClickHouse 作为可观测性后端。问题不再是选哪个存储引擎，而是哪种体验最贴合你的工程师。我们把 ClickStack 与 Grafana（配合 ClickHouse plugin）作为 ClickHouse 的"用户界面与 agent 界面"来比较，而不是把 ClickStack 与更广泛的 Grafana LGTM 生态对比——后者有自己的强项与取舍。

## 哲学上的差异

理解这两个工具对人的工作方式的假设有何不同，会有帮助。

> 在本文的所有比较中，Grafana 特指核心的 Grafana OSS 体验——通过 ClickHouse 数据源插件连接 ClickHouse，包括看板、可视化、Explore 与告警。它不指更广泛的 Grafana Cloud 平台及关联的 LGTM 栈，后者提供额外能力，也有各自的强项与取舍。

Grafana 遵循一种宽泛的"大帐篷"哲学，为许多数据源和运维系统提供统一界面。它的根基是监控优先的工作流：来自 Prometheus 指标的告警把工程师引向一张看板，看板再把工程师引向链路、日志、profile 或其他信号，从而定位问题根因。

![grafana_connections.png](https://clickhouse.com/uploads/grafana_connections_1257eccee8.png)

_Grafana 通过插件架构支持非常广泛的数据源_

当故障模式已经被理解、且已经在某张看板或告警里表达出来时，监控优先模型工作得很好。但在凌晨三点遇到陌生故障时它就没那么有效了——那种意料之外的延迟飙升落在所有预制视图和阈值之外。

ClickStack 正是为这些"未知"而建，采用调查优先的哲学。它不假定相关问题、看板或信号路径已经被定义好，而是鼓励工程师从遥测本身出发，搜索模式、验证假设、顺着数据追下去，直到根因变清晰。这与 ClickHouse 特别契合：日志、链路、指标、会话以及更广的应用上下文都能在同一个分析引擎里查询和关联。

![clickstack_correlation.png](https://clickhouse.com/uploads/clickstack_correlation_0a215217d3.png)

_ClickStack 把日志、指标和链路作为可关联的信号暴露出来_

## 同一份数据，不同的体验

必须强调一点：界面的选择不决定遥测如何进入 ClickHouse。虽然 OpenTelemetry 是许多团队的标准路径，ClickHouse 也能通过 Fluent Bit、Fluentd、Logstash、Vector 这类 agent 与管道接收数据，使用 OpenTelemetry 格式或 ClickHouse 原生集成。

数据一旦进了 ClickHouse，ClickStack 和 Grafana 都能处理标准 OpenTelemetry schema 或自定义表。差别在于每个界面如何把这份数据呈现给用户。

Grafana 的"大帐篷"哲学让它能通过统一界面支持许多不同数据源。这种灵活性是它最大的优势之一，但也意味着常常需要更显式的配置。关联、看板变量和查询行为必须在 Grafana 的通用抽象里定义，用户往往要用 SQL，或者用看板与 Explore 里提供的查询构建能力。

Grafana 确实围绕自己的数据存储构建了更深、更专用的体验，但 ClickHouse plugin 受限于 Grafana 的通用数据源框架，以及该框架通过看板和 Explore 暴露出来的能力。

> 我们[持续投入 ClickHouse Grafana plugin](https://clickhouse.com/blog/grafana-plugin-vision)，让 Grafana 数据源框架下可用的工作流更顺畅、减少用户需要写的 SQL。这包括在看板和 Explore 中提供更多原生过滤、探索、变量、注解与查询构建体验。

![grafana_query_builder.png](https://clickhouse.com/uploads/grafana_query_builder_3f01836bbf.png)

_Grafana ClickHouse plugin 新的紧凑查询模式，目标是减少写 SQL 的需要。_

反过来说，ClickStack 专为 ClickHouse 构建，因而能围绕它的数据模型和分析能力优化体验。它为日志、链路、指标和会话提供专用体验，关联作为产品的一部分原生处理。搜索优先、以点击驱动的工作流抽象掉了大部分底层 SQL，同时在需要更高级分析时仍然允许用户写 SQL。

最终这让决策的风险相对较低。数据留在 ClickHouse，摄入管道不需要改，以后再添加第二个界面也不需要复制存储。

## 什么时候选 ClickStack

当工程师的大部分时间花在调查可观测性数据上，而不是消费预制看板、或沿着告警到日志再到链路的既定路径走时，选 ClickStack。

这一点体现在它的主工作流是搜索，并有 [Event Deltas](https://clickhouse.com/docs/clickstack/features/event-deltas) 和 [Event patterns](https://clickhouse.com/docs/clickstack/features/event-patterns) 这类数据分析工具作为补充。

![clickstack_search.png](https://clickhouse.com/uploads/clickstack_search_ab89556697.png)

_ClickStack 提供调查优先的体验，搜索是其中的核心工作流_

工程师可以从熟悉的 Lucene 风格语法起步，过滤和分组事件、查看值分布、比较时间范围、在日志与链路之间跳转，并随着调查推进创建可视化。SQL 仍然可用于高级分析，但不是每一步都必须写。

当 ClickHouse 是主要或唯一的可观测性存储时，ClickStack 也是更强的选择。因为它是为单一引擎优化的，能把日志、指标、链路和会话合成一个可关联的体验，同时生成优化过的 ClickHouse 查询、自动施加过滤、命中优化过的 schema，并直接暴露数据库特有的能力，而不必把它们塞进通用的数据源抽象。

ClickStack 为[开放的 agentic 未来](https://clickhouse.com/blog/the-future-of-observability-not-one-proprietary-ai-agent-thousands-by-teams)而设计，奉行"bring-your-own-agent"哲学。团队可以把可观测性接进他们已经在用的编程助手、IDE、内部 agent、聊天工具和自动化框架，而不是被迫采用某个规定的专有 agent。

为此它提供 [MCP server](https://clickhouse.com/docs/clickstack/mcp)，暴露更高层的可观测性工具：搜索日志、链路与指标，识别模式，调查回归，管理 ClickStack 资源。agent 可以走这些专用操作，而不必把每次调查都直接用 SQL 拼出来——这会带来更准确的评估、更高的工具效率和更好的一致性。

![clickstack_sre_stack.png](https://clickhouse.com/uploads/clickstack_sre_stack_e064da8317.png)

这种开放模型带来一个协作难题：调查可能散落在不同的助手、IDE 和本地工具里，导致推理过程和证据难以保存与分享。[ClickStack AI notebooks](https://clickhouse.com/blog/observability-mcp-server-ai-notebooks) 提供了一个共同界面，把查询序列、假设、证据和结论都记录下来。结果不只是一个答案，而是一次可复用的调查——工程师和后来的 agent 都能审阅并扩展。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/ai_notebook_68c9c66d8e.mp4" type="video/mp4" />
</video>

Grafana 提供自己的专有 AI 助手，以及一个可以接入 MCP server 的架构。当 ClickHouse 是底层可观测性存储时，它默认使用 [Grafana MCP server](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/configure/cloud-mcp/#clickhouse) 直接用 SQL 查询数据。团队也可以改为把 ClickStack 与 Grafana 并列部署，作为 headless 的 agentic 层，并接入它更高层的可观测性 MCP 工具。

> 💡 **译注**："headless"在这里是关键设计取舍：把 ClickStack 的 UI 关掉、只留 MCP 与查询能力，等于把它降级成一个**面向 agent 的 API 网关**。这样做的好处是既保住 Grafana 那层大家熟悉的看板与告警，又不必让 agent 直接对着裸 ClickHouse 写 SQL——后者在表结构复杂、语义约定多的时候，几乎必然生成又慢又错的查询。换句话说，MCP 层存在的价值不是"多一层封装"，而是把领域知识从 prompt 里搬回服务端。

总结一下：当你需要搜索优先的调查体验、跨遥测信号的原生关联、会话回放，或者一个能抽象掉常见 SQL 工作流、与 ClickHouse 原生的界面时，偏向 ClickStack。当你想围绕自己的模型、助手和工具来构建 agentic SRE 工作流、而不是采用某个规定的 AI 体验时，它也更为合适。

## 什么时候选 Grafana + ClickHouse plugin

当你的主要需求是在异构环境中保持界面一致时，为 ClickHouse 选 Grafana。

许多组织已经把 Grafana 当作基础设施、应用、云服务、业务指标和运维工具的统一看板层。在这些环境里，ClickHouse 只是众多重要数据源之一。ClickHouse plugin 让团队可以引入 ClickHouse，而不必替换他们已经在用的看板、告警工作流和运维实践。

Grafana 在复杂的看板版图上依然特别强。团队可以构建高度定制的视图、把不同后端的面板组合起来、管理告警策略，并通过庞大的插件生态扩展平台。对以 Prometheus 为中心、已有成熟 PromQL 工作流的组织来说，它也是自然的选择。

> ClickHouse 与 ClickStack 对 PromQL 的支持仍处于实验阶段。撰写本文时，兼容性覆盖约 65% 的 PromQL 测试集，并且仍在改进。随着实现逐步成熟，我们预期更多需要 PromQL 的 Prometheus 指标负载能直接跑在 ClickHouse 上，从而可能不再仅仅为了这些用例而保留 Grafana。

当你在多个数据库和厂商之上需要统一看板层、依赖 Prometheus 驱动的告警工作流、或者已经运营着可观的 Grafana 版图时，偏向 Grafana。当团队希望把遥测与可能位于 ClickHouse 之外的运维或业务数据结合起来时，它也是更强的选项。

Grafana 的架构刻意是多引擎的。它的强项在于通过统一框架呈现来自不同系统的数据。取舍是 ClickHouse 必须和其他所有数据源一样运行在通用抽象之中，这就限制了围绕 ClickHouse 本身能做多少优化。插件可以提供查询构建器、看板、Explore 和告警，但外围体验必须与 Grafana 其余部分保持一致。

两种模型都不是普适的更优：Grafana 的多引擎设计优先考虑在广泛技术版图上的灵活性，而 ClickStack 的单引擎设计则带来更紧的集成、更简单的关联，以及围绕 ClickHouse 的更深优化。

![选型判据：主库是不是只有 ClickHouse 决定界面的上限，PromQL 与跨系统看板需求决定还要不要保留 Grafana。](/images/posts/clickhouse/blog-0171-choosing-between-clickstack-and-grafana-for-clickhouse-observability/01-flow.svg)

## 很多团队两个都用

对许多组织来说，最好的答案是两个工具都用。

Grafana 可以继续作为高度精修看板、跨系统监控、Prometheus 工作流和既有告警的归宿。ClickStack 则可以为存放在 ClickHouse 中的全保真遥测提供更深的调查环境，同时充当 agentic 界面——借它的 MCP 接口与 notebook 来共享调查过程。

![mixed_clickstack_grafana.png](https://clickhouse.com/uploads/mixed_clickstack_grafana_aab934917c.png)

> 一种常见的部署模型：团队保留 Grafana 作为看板层，同时以 headless 方式部署 ClickStack，并让 Grafana 连到 ClickStack 的 MCP server。这样既保住了熟悉的 Grafana 体验，又用 ClickStack 作为 agentic 调查层。

由于两个界面可以操作同一份底层数据，团队不需要单独的摄入管道，也不需要重复存储。

## 几条实用的决策规则

当选型条件是"可观测性是主要工作负载、ClickHouse 是主要遥测存储"，尤其是工程师需要搜索优先的调查、原生关联、会话回放，以及支持开放的 agentic 工作流时，选 ClickStack。

当选型条件是"你已经在运营广泛的可观测性数据存储版图、需要把 ClickHouse 与其他多个系统结合、或者维护着大量依赖 Prometheus 与共享告警工作流的跨系统看板"时，选 Grafana。

> 随着 ClickHouse 与 ClickStack 中 PromQL / Prometheus 支持继续发展，关于 Prometheus 的这条建议很可能会变化。做决策时请查最新的产品文档。

另一种选择是两个都用：Grafana 已经在服务你的监控版图，而你的工程师又需要一个更专门的环境来调查 ClickHouse 遥测，并希望有一个平台在其上构建 agentic SRE 工作流。

## 结论

界面的决策应该跟随团队的工作方式。Grafana + ClickHouse plugin 更适合看重跨多系统统一可视化、监控与告警层的多引擎环境。ClickStack 更适合 ClickHouse 处于可观测性架构中心、且工程师需要一个连贯环境来做调查、关联和自建 agent 驱动分析的场景。

这个选择也是可调整的，可能随时间改变。你的遥测留在 ClickHouse，同一份数据能同时支撑两种体验。先从符合你当前运维模式的界面开始，需求扩展时再补上另一个。

## 总结

- **先问主库，再问界面**：ClickHouse 是可观测性的唯一主库 → ClickStack；只占异构版图中一格 → Grafana。这条判据比功能对比表更稳定。
- **哲学差异在陌生故障里才显形**：监控优先假定问题已被某张看板或告警表达；调查优先假定问题尚未被定义。凌晨三点的未知延迟飙升，是后者的主场。
- **单引擎 vs 多引擎是结构性取舍**：ClickStack 能做原生关联和 schema 定向优化，是因为它只服务 ClickHouse；Grafana 的通用抽象换来跨源一致性，代价就是 ClickHouse 无法深度特化。
- **PromQL 是当前的硬边界**：约 65% 测试集兼容、仍属实验性。重度依赖 PromQL 告警的团队现在不该迁移，但要持续跟踪——这条建议的保鲜期不长。
- **迁移是单向低成本、双向无痛**：数据留在 ClickHouse，摄入管道不动，加第二个界面不复制存储。所以可以"先选一个、以后再补"，不必一次押注。
- **混合部署是最常见的落地形态**：Grafana 做看板与告警，ClickStack 以 headless + MCP 的方式做调查层与 agent 接入点，两边互不干扰。
