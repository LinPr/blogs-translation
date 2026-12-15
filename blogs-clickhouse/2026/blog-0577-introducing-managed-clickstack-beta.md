# 正式发布 Managed ClickStack，重新定义可观测性的经济账

> 原文标题：Introducing Managed ClickStack and redefining the economics of observability
> 原文链接：https://clickhouse.com/blog/introducing-managed-clickstack-beta
> 发布日期：2026-02-04
> 原文作者：The ClickStack Team

---

## 核心要点

- ClickHouse Cloud 上的 Managed ClickStack 进入 **beta**：按基础设施计价，不按事件数计价，无按用户、按主机的额外费用。
- 全保真、高基数的 OpenTelemetry 数据可以长期保留，**每 GB 每月不到三美分**（长期留存场景文中给出「不到一美分」的表述），不缩减保留期、不采样、不预聚合。
- 成本能压下来的机制是存算分离 + 对象存储：可观测性数据落在低成本对象存储，热数据由 ClickHouse Cloud 自动做本地与分布式缓存，**没有冷热分层，也没有按数据年龄画的人为边界**。
- 摄入与查询算力完全隔离、可独立伸缩：文中基准下每个核可持续 **20MB/s** 写入，折算摄入算力约每 GB 每月不到 1 美分。
- 新用户可用 ClickHouse Cloud 试用起步，含 **$300** 额度，按推荐规格约够 **10TB** OTel 数据；初始 beta 支持 **OpenTelemetry** 与 **Vector** 的引导式接入。
- 定位是把可观测性并入同一个分析平台：日志、trace 与应用/业务数据同库关联，为 agentic 分析（LLM 直接写 SQL）打基础。

## 导读

可观测性的成本结构长期在跟用户作对：按 GB 摄入计费、按主机或按人头计费，逼着团队不断决定哪些信号值得监控、数据留多久、在哪里采样丢掉。Managed ClickStack 的做法是把计价基准从「事件」移到「基础设施」，再用存算分离把长期留存变成一件便宜的事——保留期因此不再是成本维度。这篇文章讲清了定价逻辑背后的技术前提、算力池怎么按用途切分，以及为什么他们认为可观测性最终会和分析、BI 汇入同一个库。

---

我们很高兴地宣布，ClickHouse Cloud 上的 Managed ClickStack 以 beta 形式开放使用。

Managed ClickStack 让利用 ClickHouse 做可观测性变得前所未有地简单：在日志、指标、trace 与会话回放上提供快速查询与强大的分析能力，而无需承担运维基础设施的负担。

[视频：Managed ClickStack 介绍](https://www.youtube.com/watch?v=pa_dyNdAHC4)

以业界领先的成本效率为核心，Managed ClickStack 提供了一条通往任意规模生产级可观测性的简单路径——无论你已经在用 ClickHouse Cloud 做实时分析或数据仓库，还是从 [ClickStack 开源版](https://clickhouse.com/clickstack)迁移过来，或者只是刚开始探索用 ClickHouse 做可观测性的好处。

构建在 ClickHouse Cloud 之上，Managed ClickStack 按基础设施计价，而不是按事件计价。你可以**以每 GB 每月不到三美分的价格无限期保存全保真、高基数的 OpenTelemetry 数据，且没有按用户、按主机或其它杂项费用**。扩展你的日志、指标与 trace，而不必缩短保留期、不必采样、不必做 rollup。摄入与查询可以独立伸缩，只为实际用量付费，并且开箱即得 ClickHouse Cloud 的可靠性。结果是一个彻底改变可观测性经济账的托管可观测性平台，同时让用户为正在兴起的 agentic 工作负载做好准备，并把可观测性并入它本该属于的其它用例之中。

![clickstack-ui.png](https://clickhouse.com/uploads/clickstack_ui_cd5b5e7259.png)

> 我们依然全力投入 ClickStack 开源版，并将继续为社区投入新功能、性能改进与工具建设。选择自管理运行 ClickStack 的用户，仍将完整获得驱动 Managed ClickStack 的同一套开源基础。

## 上手 Managed ClickStack

要开始使用 Managed ClickStack，新用户可以从 ClickHouse Cloud 试用开始，其中包含 300 美元额度——按我们推荐的规格，大约够 10TB 的 OTel 数据。创建一个服务，选择 'ClickStack'，你就会被引导着加载数据，引导流程中提供了分步说明。

![clickstack-managed.png](https://clickhouse.com/uploads/clickstack_managed_356c59dc4f.png)

在这个初始 beta 版本中，Managed ClickStack 包含对 **OpenTelemetry** 与 **Vector** 的引导式摄入，后续还会有更多选项。用户也可以自由使用任何受支持的 ClickHouse Cloud 摄入方式。虽然 ClickStack 针对 OpenTelemetry schema 做了优化，并开箱提供最快的价值路径，但它并不局限于此。任何带时间戳的、基于事件的数据都可以被摄入，并在 ClickStack UI（HyperDX）中探索。现有 ClickHouse Cloud 用户可以在新服务或既有服务上启用 ClickStack，并按同样的流程立即开始使用 Managed ClickStack。

---

## 立即开始

想看看 Managed ClickStack 如何处理你的可观测性数据？几分钟内即可开始，并获得 300 美元免费额度。

[开始免费试用](https://console.clickhouse.cloud/signUp?loc=blog-cta-53-get-started-today-start-free-trial&utm_blogctaid=53)

---

## 我们为什么做托管版 ClickStack

当我们在[去年发布 ClickStack](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)时，目标是让更多人能平等地用上 ClickHouse 做可观测性。ClickHouse 早已证明自己几乎是可观测性数据的事实标准存储，说明列式数据库与这类工作负载天然契合——[已有用户以空前的规模在 ClickHouse 上跑可观测性](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)就是明证。

ClickStack 的目标是通过提供一个更有主见、基于 OpenTelemetry 的可观测性栈（内置 ClickStack UI，即 HyperDX），让所有人都能用上这套能力。通过标准化在 OpenTelemetry 之上，并配上一个专门打造的 UI，ClickStack 让用 ClickHouse 承载日志、指标、trace 与会话回放变得容易得多，也让团队无需从零构建一切，就能享受到列式存储在性能与成本上的优势。

团队已经开始在越来越大的规模上运行 ClickStack，保留更多数据、提高基数，并逐渐摆脱采样与短保留窗口这些曾成为可观测性惯例的做法。对许多用户来说，这一转变是变革性的，改变了他们可观测性的经济账。与此同时，我们一直在忙着添加新功能，并确保 ClickStack 比以往扩展得更好，通过支持[物化视图这类特性](https://clickhouse.com/blog/whats-new-in-clickstack-december-2025#materialized-views-arrive-in-clickstack)，带来更好的成本效率与性能。

![clickstack_feb_2026_timeline.png](https://clickhouse.com/uploads/clickstack_feb_2026_timeline_f8a108ea4b.png)

随着用量增长，对托管体验的需求也在增长。许多团队想要 ClickStack 与 ClickHouse 的好处，但不想自己运维底层基础设施。另一些人已经在用 ClickHouse Cloud 做分析、数据仓库或 AI 工作负载，希望**把可观测性合并到同一个平台，避免数据孤岛与重复**，同时解锁跨数据集的更深层关联——这与我们的愿景一致：**可观测性其实只是另一个数据问题**。

Managed ClickStack 是这段旅程中自然的下一步。通过在 ClickHouse Cloud 上运行 ClickStack，我们能交付同样的开源基础，配上更简单的运维模型，并获得存算分离、用于长期保留的低成本对象存储，以及开箱即得的企业级可靠性与安全性。

虽然「存算分离」和「对象存储」对很多人来说可能像是实现细节，它们确实改变了可观测性的成本经济。

## 改变可观测性的成本经济

多数托管可观测性平台围绕限制来定价。有的按摄入 GB 收费，有的依赖更具惩罚性的按用户或按主机定价。实践中，这迫使团队不断决定自己负担得起监控什么、数据能留多久、以及为了守住预算需要在哪些地方采样或丢弃信号。成本成了可观测性本身的限制因素。

ClickHouse [已经证明](https://clickhouse.com/user-stories?useCase=2)情况不必如此。借助列式存储与激进的压缩，在可观测性数据上做到 10–15 倍压缩很常见，同时仍能支撑快速聚合与高基数查询。单这一点就从根基上改善了长期存储日志、指标与 trace 的经济性。

Managed ClickStack 更进一步。建立在 ClickHouse Cloud 的存算分离之上，它彻底改变了定价模型。可观测性数据存放在低成本对象存储中，本地与分布式缓存由 ClickHouse Cloud 自动、智能地处理。没有热层与冷层之分，也没有基于数据年龄的人为边界。无论数据有多旧，都被一致对待。**哪些数据被缓存、被高效查询，完全由访问模式决定，而不是由保留策略决定**。

![managed_clickstack_architecture.png](https://clickhouse.com/uploads/managed_clickstack_architecture_6a1b359914.png)

这意味着**保留期实质上不再是一个有意义的成本维度**。高基数 OpenTelemetry 数据可以保留数年，**每 GB 每月不到一美分**，无需采样、rollup 或强制数据过期。频繁访问的数据会被自动缓存，以低延迟被查询。较少访问的数据依然完全可查，性能与成本都可预期。

{{< figure src="/images/posts/clickhouse/blog-0577-introducing-managed-clickstack-beta/01-flow.svg" caption="Managed ClickStack 的计价结构：所有数据统一落在低成本对象存储，缓存层按访问热度自动填充，不再按数据年龄切冷热；读取与写入算力池彼此隔离，可各自独立伸缩。" >}}

### 高效且可调的算力

当存储与保留期不再是成本约束，剩下的变量就是算力——你仍然需要资源来摄入与查询数据。在这里，用户进一步受益于存算分离：摄入与查询工作负载完全隔离，可以独立伸缩。

摄入算力持续运行以提供稳定吞吐，在我们的基准中每个核可持续 **20MB/s** 的写入。实际折算下来，用户为摄入算力支付每 GB 每月不到 1 美分。

与此同时，独立的查询算力可以按可观测性数据的使用方式塑形。小规模、常驻的池子可以支撑针对近期数据的看板与告警。更大的池子可以在排查或历史分析时按需拉起，用完再缩容或闲置。因为算力是隔离且弹性的，用户只为**实际使用的**查询资源付费——这个概念对来自云数据仓库的用户并不陌生。

![managed_clickstack_compute_pools.png](https://clickhouse.com/uploads/managed_clickstack_compute_pools_4c2fdab30d.png)

结果是你不必再在成本、保留期与可见性之间做取舍。你可以摄入一切、保留一切、查询一切，同时让成本保持透明可预期。

## 统一数据存储，解锁 agentic 工作负载

虽然成本效率是可观测性的关键驱动因素，它只是一场更大转变中的一部分。ClickHouse 已经在规模化地支撑实时应用分析与商业智能工作负载。随着时间推移，我们相信这些数据集会越来越收敛，用来存储与分析它们的系统也会一并整合。ClickHouse 在这一转变中处于独特位置。

把可观测性数据与业务、应用数据关联起来，能解锁强大的新问题。团队可以超越「发现故障」，进一步理解其真实影响，例如把故障归因到收入损失、用户流失或客户体验下降。即便是更简单的关联——把日志或 trace 与应用或产品数据 join 起来——当一切都在同一个数据库里时也会更容易、更高效。

![clickstack_multiple_usecases.png](https://clickhouse.com/uploads/clickstack_multiple_usecases_e3508350e0.png)

> 在上图中，**算力池是按用途划分的，而不是按单次查询类型划分**。例如，你可能会有一个专用算力池服务可观测性与 ClickStack 工作负载，另一个服务实时分析，再有一个独立的数据仓库池在不需要时保持闲置。需要时可以引入新的算力池来支撑更多工作负载。在同一个用例内部，也很常见地会出现多个算力池，各自按不同的工作负载特征做规格与调优。只要访问策略允许，所有算力池都能访问全部数据以做关联。

存算分离对于有效实现这种用例整合同样至关重要。多个工作负载可以安全地查询同一份底层数据，同时使用按各自需求调优的隔离算力资源。可观测性、分析、BI 与排查工作负载不再需要独立系统或重复数据，从而同时降低运维复杂度与成本。

从历史上看，要问这些复杂问题需要深厚的跨领域知识、过硬的 SQL 经验以及对多个数据集的熟悉度——对许多企业来说这是稀缺人设。然而随着 agentic 工作负载与 AI 驱动的数据交互出现，自然语言界面让跨统一数据集提出复杂跨域问题变得容易得多。

[演示视频（mp4）](https://clickhouse.com/uploads/hero_1920_8e4219a648.mp4)

SQL 在其中扮演核心角色。大语言模型对 SQL 已有很强的内建理解，能用最少的上下文生成高效查询。SQL 依然是查询结构化数据最具表达力、最精确的语言，这使它成为[面向 agent 的分析](https://clickhouse.com/blog/agent-facing-analytics)的天然基础。随着查询量增长、延迟预期收紧，ClickHouse 的性能特性会变得更加重要。

展望未来，我们相信可观测性、分析与 agentic 交互的这种汇流，代表着团队与数据打交道方式的一次重大转变。当我们在 ClickStack 与更广的 ClickHouse Cloud 平台上探索 agentic 能力时，把数据与工作负载整合到 ClickHouse 上的用户，将处于有利位置去利用接下来发生的一切。2026 年我们会在 ClickHouse Cloud 与 ClickStack 两侧扩展 [Agentic Data Stack](https://clickhouse.com/ai)，敬请期待更多公告。

## 结论

新用户可以注册 ClickHouse Cloud、创建服务，并把遥测源接入自己的 ClickHouse 实例，ClickStack 可直接在 console 中使用。现有用户可以在任意服务上直接从 console 打开 ClickStack。

这个 beta 是让 Managed ClickStack 广泛可用迈出的第一步。接下来几个月，随着产品成熟，我们会扩展能力、打磨默认值，并推出更多工具。

我们很希望在构建过程中听到你的声音。加入 ClickHouse Slack，进入 [#olly-clickstack 频道](https://clickhouse.com/slack)分享反馈、提问，或跟进任何与 ClickStack 相关的更新。

> 💡 **译注**：为什么「不按事件计价」比「单价更低」更重要？按 GB 摄入计费时，采集端的每一次扩量都会直接放大账单，于是团队被迫把成本控制手段前移到信号本身——采样、丢标签、缩短保留期，最终牺牲的是排查能力。改成按基础设施（存储 + 算力）计价后，多存数据的边际成本主要是对象存储单价，而查询热数据由缓存兜住，团队才敢「摄入一切、保留一切」。这也是为什么文章反复强调存算分离：它不是实现细节，而是让「保留期不再是一个成本维度」这句话在财务上成立的唯一前提。

## 总结

- **定价模型是这次发布的核心变化**：从按事件/按主机/按人头，改为按存储与算力；每 GB 每月不到三美分（长期留存场景不到一美分），且无按用户费用。
- **成本下降来自三个机制共同作用**：列式存储带来的 10–15 倍压缩、数据落在低成本对象存储、缓存由访问模式驱动而非冷热分层。
- **保留期不再是成本维度**：没有冷热层、没有按数据年龄的边界，因此不必采样、rollup 或强制过期——这是与多数托管可观测性平台最实质的差别。
- **算力按用途而非查询类型切分**：摄入池常驻（每核约 20MB/s），查询池可按看板、排查、历史分析各自规格化，用完缩容，只为实际用量付费。
- **beta 阶段的边界要清楚**：引导式摄入目前只覆盖 OpenTelemetry 与 Vector；试用额度 $300 约对应 10TB OTel 数据；能力与默认值都会在正式可用前继续变动。
- **长期赌注是可观测性与分析合流**：同库关联才能把故障归因到业务影响，而 SQL 是让 LLM 直接查询统一数据集的现成接口。
