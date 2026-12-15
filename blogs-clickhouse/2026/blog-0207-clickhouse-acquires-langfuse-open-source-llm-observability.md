# ClickHouse 迎来 Langfuse：开源 LLM 可观测性的未来

> 原文标题：ClickHouse welcomes Langfuse: The future of open-source LLM observability
> 原文链接：https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability
> 发布日期：2026-07-14
> 原文作者：Ryadh Dahimene, Marc Klingen, Max Deichmann and Clemens Rawert

---

## 核心要点

- ClickHouse 收购 Langfuse——面向 LLM 可观测性、评估与提示词管理的领先开源平台，Marc Klingen、Max Deichmann、Clemens Rawert 及整个团队与社区一并加入。
- Langfuse 的核心指标：GitHub **2 万+** star、每月 SDK 安装量 **2310 万+**、Docker 拉取 **600 万+**，Fortune 50 中有 19 家、Fortune 500 中有 63 家在用。
- Langfuse 本就已经跑在 ClickHouse 上——云服务与自托管部署都是如此，因此这次收购是加深既有对齐，而不是改造技术栈。
- 核心功能继续以原有 **MIT 许可证**、**100% 开源**的方式发布，支持在生产规模上自托管；Langfuse Cloud 作为独立服务继续运营。
- ClickHouse 内部已用 Langfuse 监控自家的数仓 AI agent DWAINE，并把这套能力接进 Agentic Data Stack。
- 文章提出的框架是「AI 质量监控」：传统可观测性只能告诉你服务是否在线，回答不了模型输出是否正确、有用、安全。

## 导读

这是一篇收购公告，回答的问题是：当 LLM 应用已经是黑盒、同一个 prompt 会给出不同答案时，团队怎么判断自己的 AI 功能到底有没有在按预期工作。ClickHouse 的答案是引入 Langfuse，把「追踪 → 打分 → 看趋势」这条质量闭环接到算力与存储层之上。文中交代了为什么这个赛道叫「AI 质量监控」而不是传统可观测性、Langfuse 凭什么胜出，以及已有的 Langfuse 部署与 ClickHouse 用户分别会受什么影响。

---

我们非常高兴地宣布，ClickHouse 已经收购了 [Langfuse](https://github.com/langfuse/langfuse)——面向 LLM 可观测性、评估与提示词管理的领先开源平台。我们无比期待欢迎 Marc Klingen、Max Deichmann、Clemens Rawert，以及整个 Langfuse 团队和社区加入 ClickHouse 大家庭。

Langfuse 以开发者为中心做 AI 质量监控，ClickHouse 则拥有极快的核心分析能力；两者结合，我们得以提供一套完整的开源技术栈，用于构建、监控并优化规模化的 AI 应用。

## AI 原生应用的崛起

LLM 已经不再是一项新兴技术，它被广泛采用，为几乎所有现代软件提供功能与能力。比如，大多数新的 SaaS 应用在交付时就把 AI 能力放在工作流的核心：对话式界面、agent 增强的工作流，以及自动化。开发者既是 AI 的使用者（通过编码 agent 和 copilot），也是 AI 体验的主要构建者。

在 ClickHouse，我们通过 [Agentic Data Stack](https://clickhouse.com/ai) 的工作亲眼看到了这个转变。复杂的 AI 工作流需要扎根在真实数据与洞察之上：正是这里，LLM 与强大分析数据库之间的协同变得不可或缺。

但仍然存在一个关键的「信任」缺口：你怎么知道你的 AI 应用真的在按预期工作？

## AI 质量监控

由 LLM 驱动的应用是不确定的黑盒。同样的 prompt 可以产生不同的回答，这让调试与质量保证与传统软件有本质区别。

在没有合适可见性的情况下运维，一些从业者称之为「vibe-checking」：本质上是拿输出质量去赌，却没有任何手段去度量它。对消费类应用来说，这可能意味着糟糕的用户体验。而对要处理财务决策、法律或合规事项、面向客户的交互的企业应用来说，代价要高得多。

随着复杂度上升，挑战会叠加。现代 AI 应用可能包含多步 agent 工作流、数据富化管线、工具调用、嵌套推理链以及多 agent 协同。一旦出问题，没有合适的工具就几乎不可能找到原因和补救办法。

传统可观测性工具能告诉你服务是否在线、是否够快、是否没有报错。但它完全没有揭示模型的输出是否正确、有用、安全、符合用户意图。一个 LLM 从系统视角看可能完全健康，同时却一直在输出低质量的答案。

这就是为什么我们认为「AI 质量监控」才是正确的框架——它直接聚焦于真正重要的结果：你的 AI 对用户的实际表现有多好？

和 ClickHouse 一贯的做法一样，我们会先在自己的内部系统上验证方案。我们一直在内部用 Langfuse 监控 [DWAINE](https://clickhouse.com/blog/ai-first-data-warehouse)，那是我们内部的数仓 AI agent。对 LLM 交互拥有恰当的可观测性，对于理解我们的 agent 在哪里成功、哪里需要改进，价值无可估量。

能够追踪单次交互、为幻觉检测之类的质量指标打分、并分析随时间变化的趋势，这从根本上改变了我们对生产环境中 AI 质量的理解。

![Langfuse 中对 DWAINE 交互的追踪与评分](https://cms.clickhouse-dev.com:1337/uploads/langfuse_screenshot_2_ae975a0ccc.png)

![Langfuse 的质量指标随时间变化趋势](https://cms.clickhouse-dev.com:1337/uploads/langfuse_screenshot_a76076e363.png)

## 为什么是 Langfuse？

在评估 AI 可观测性版图时，有几件事立刻变得清楚。

**市场是碎片化的，但 Langfuse 正在领先。** 这个领域有几十家玩家，从纯创业公司，到把业务扩展到 LLM 监控的 MLOps 厂商，再到给可观测性平台加 AI 功能的传统厂商；而 Langfuse 已经确立了在开源、开发者优先的 LLM 可观测性领域的领先地位：

- GitHub **2 万+** star
- 每月 SDK 安装量 **2310 万+**
- Docker 拉取 **600 万+**
- Fortune 50 中有 **19** 家、Fortune 500 中有 **63** 家在用
- [企业](https://langfuse.com/enterprise)客户包括 Intuit、Twilio、7-Eleven、Merck 以及众多其它公司

可以看看 [Langfuse Wrapped 2025](https://langfuse.com/wrapped)，那里对去年的增长做了很好的回顾。

**Langfuse 本来就构建在 ClickHouse 之上。** Langfuse 的架构[完全跑在 ClickHouse 上](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution)，云服务与自托管部署都是如此。LLM 可观测性的规模与性能要求，需要一个[能扛住](https://www.youtube.com/watch?v=NXYQ5odATrM)高写入量、同时支持快速分析查询的数据库。这种既有的对齐意味着更紧的集成，以及所有人能拿到更好的性能。

**共享的开源基因。** 我们相信，做好开源的管理者不只是维护代码，还要主动投入并培育依赖它的社区。Langfuse 建起的正是我们乐于支持的那种活跃开发者社区——贡献者主动塑造产品，企业采用沿着自然的自下而上势头展开，并拥抱 OpenTelemetry 这样的开放标准。这正是让 ClickHouse 走到今天的同一套打法，我们很高兴把同样的能量带给 Langfuse 社区。

**产品是完整的。** Langfuse 是一套[完整的平台](https://langfuse.com/enterprise)，覆盖 AI 可观测性、提示词管理、评估与实验。它的数据模型与 SDK 层针对 LLM 应用的特殊挑战做了细致设计。

![LLM 可观测性与质量监控的数据视角](https://cms.clickhouse-dev.com:1337/uploads/observability_image_b64e9276e3.png)

> 「只有当我们能看见底层到底在发生什么，生成式 AI 才能赢得企业信任。Langfuse 让我们能实时追踪每一次 prompt、回答、成本和延迟，把黑盒模型变成可审计、可优化的资产。」
>
> *Walid Mehanna，Merck 首席数据与 AI 官*（[来源](https://langfuse.com/customers/merckgroup)）

## 协同效应

这次收购沿用了我们已经成功用过的同一套打法：对 [PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)（做 Postgres CDC）和 [HyperDX](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability)（做基础设施可观测性）都是如此。我们与那些已经构建在 ClickHouse 之上、并且与我们同样重视开发者体验和社区优先开发的品类领先开源项目联手。

在 Langfuse 这里，我们在 AI 可观测性上做同样的事：

- **Langfuse 保持 100% 开源**，核心功能沿用其现有 MIT 许可证，允许在生产规模上自托管（跑在 ClickHouse 之上）
- **Langfuse Cloud 继续运营**，作为一项独立服务
- **社区优先的开发**继续，保持同样的透明与开放

Langfuse 与 ClickHouse 之间更紧的集成，意味着我们可以一起优化整条链路——从数据采集一直到分析与行动。这会形成一个反馈闭环，让 Langfuse 用户（通过更好的性能）和 ClickHouse 用户（通过帮助我们针对 AI 负载做优化的洞察）都受益。

> 「Langfuse 确实让我们的开发者获得了极快的反馈。在构建和部署功能时，我们可以很快看到这些体验的表现如何。Langfuse 对开发者理解自己的 AI 实现至关重要。」
>
> *Walt Wells，Khan Academy 资深软件工程师*（[来源](https://langfuse.com/customers/khan-academy)）

## 这对 Agentic Data Stack 意味着什么

[Agentic Data Stack](https://clickhouse.com/ai)（我们对构建于 ClickHouse 与 LibreChat 之上的 AI 应用的愿景）现在获得了关键的新能力：能够监控、评估并持续改进 AI 组件本身。

对于使用 LibreChat 查询数仓的数据分析师和管理员，Langfuse 提供了 agent 表现好坏的可见性。对于用我们的 API 和 MCP server 构建自定义 agent 工作流的开发者，Langfuse 提供了交付时敢于放心的调试与优化工具。

Agentic 分析的三个主要角色——操作数据库的数据专业人士、构建 AI 功能的开发者、消费洞察的业务用户——都因为知道自己的 AI 交互被监控、被评估、并在持续改进而受益。

## 接下来会发生什么？

**对现有 Langfuse 部署：** 什么都不变。Langfuse 继续和今天完全一样地工作，我们承诺继续投入这个平台与社区。

**对 Langfuse Cloud 客户：** 服务继续运营，SLA 与支持不变。Langfuse 团队专注在扩展路线图，而不是打断已经在运转的东西。

**对 ClickHouse 用户：** 在接下来几个月里，我们会发布更深的集成，让 LLM 可观测性成为 agentic 数仓体验的原生部分。可以期待你的 AI 负载与理解它们的工具之间无缝连接。

**对所有人：** 加入 [Slack](https://clickhouse.com/slack) 上的社区，和我们一起构建 AI 可观测性的未来。

## 开始使用

**对 Langfuse 用户：** 继续像以前一样使用 Langfuse。如果你是新手，可以看这份很出色的[文档](https://langfuse.com/docs)；如果你已经在用，可以探索最新功能。

**对 ClickHouse 用户：** 如果你在构建 AI 应用，可以[试试 Langfuse](https://langfuse.com)，为你的 LLM 交互加上可观测性。以 ClickHouse 作为后端存储的集成已经是无缝的。

**对其它所有人：** 随着 AI 越来越成为软件运作的中心，AI 质量监控这个领域只会更加重要。现在是认真理解你的 AI 系统的时候了。

一如既往，ClickHouse 团队很荣幸能在你的 AI 旅程中与你同行。无论你已经在用 Langfuse，还是刚刚开始考虑 LLM 可观测性，都欢迎[联系我们](https://clickhouse.com/company/contact)。

> 💡 **译注**：为什么 LLM 可观测性不能直接复用传统 APM？关键在「正确的定义变了」。APM 判定的是一组确定性命题——请求是否成功、P99 是否超阈值、有没有异常栈；而 LLM 的输出质量没有二元真值，同一个 prompt 两次调用结果不同，好坏要靠评估器（人评、模型评或规则评）打分后再聚合。于是数据模型从「span + 状态码」变成「trace + 生成内容 + 评分 + 成本/token」，写多读也多，而且需要按分数做筛选与对比——这恰好落在 ClickHouse 擅长的宽表高基数聚合上，也是 Langfuse 从一开始就选它的原因。

---

## 总结

- 这次收购的逻辑与 PeerDB、HyperDX 一脉相承：挑选已经构建在 ClickHouse 之上、品类领先、且社区优先的开源项目，加深集成而不是重写。
- 对 Langfuse 用户而言边界很清楚：核心功能仍是 MIT 许可的 100% 开源，可自托管到生产规模，Cloud 服务照旧，已有部署零改动。
- 「AI 质量监控」与传统可观测性的分工在于：后者回答服务是否健康，前者回答输出是否正确、安全、符合意图，二者需要并存而不是替代。
- Langfuse 的规模数据（2 万+ star、月 SDK 安装 2310 万+、Fortune 500 中 63 家）说明它已越过早期采用阶段，收购更多是加速而非救援。
- ClickHouse 自己用 Langfuse 监控 DWAINE，是这类「先自用再推荐」打法的又一个样本——也意味着后续集成会优先解决内部真实痛点。
