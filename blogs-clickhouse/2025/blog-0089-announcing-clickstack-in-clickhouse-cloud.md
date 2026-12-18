# 宣布 ClickHouse Cloud 中的 ClickStack：通往统一可观测性与数据分析的第一步

> 原文标题：Announcing ClickStack in ClickHouse Cloud: The first step to a future of unified observability and data analytics
> 原文链接：https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud
> 发布日期：2025-08-06
> 原文作者：ClickHouse

---

## 核心要点

- ClickStack 的三个组件是：定制化的 OpenTelemetry Collector 发行版负责摄取、ClickHouse 负责存储与检索、HyperDX 作为 UI。
- ClickStack 现以 **Private Preview** 形式进入 ClickHouse Cloud，第一步是把 HyperDX UI 完全托管并集成进 ClickHouse Cloud：不用自己跑组件，也不用单独配认证。
- ClickStack 首选 OpenTelemetry 摄取，但不局限于此（OTel native but not OTel exclusive），也支持 wide events 和自定义 traces。
- 与实时分析数据放在同一个服务里，就能把可观测性信号和业务指标 join 起来；需要隔离时可用 [compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud) 的 child service，做到数据同址、计算隔离。
- ClickHouse Cloud 采用存算分离，存储在 S3 之上，配合至少 10x 压缩，长保留期与快查询可以同时成立。
- 这一步只是起点：文章明确说最终目标是多租户、全托管的 ClickStack，让团队「发数据就行」，不必理解 schema 设计与集群布局。

## 导读

这篇博文宣布 ClickStack 以 Private Preview 进入 ClickHouse Cloud，讲清了两件事：这次发布的到底是什么（HyperDX UI 被托管进云控制台，而不是整个栈都变成 SaaS），以及它的战略意义（可观测性与数据分析的收敛）。文章先回顾 ClickStack 的架构与优势，再逐类说明谁最该用、为什么，然后用大段篇幅论证「可观测性只是另一个数据问题」——这也是整篇的核心论点。最后坦率承认当前形态对很多人还不够省心，并给出即将到来的全托管版本。读完你能判断自己属于「该用集成版」还是「该等全托管版」，也能理解为什么 ClickHouse 认为把可观测性数据和业务数据分库存放是一种结构性浪费。

---

> Managed ClickStack 现已进入 beta，详情见[这篇文章](https://clickhouse.com/blog/introducing-managed-clickstack-beta)。

ClickStack 火了——而且和 ClickHouse 的所有事情一样，火得很快。自发布以来，这套开源栈就被那些想用更快、更简单、更开放的东西替换掉碎片化且昂贵的可观测性栈的团队接纳。

今天，我们让这段旅程更轻松：ClickStack 现在以 Private Preview 的形式在 ClickHouse Cloud 中可用——完全集成、一键启动。

## ClickHouse Cloud 中的 ClickStack

今年早些时候，我们[宣布收购 HyperDX](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability)——一个 ClickHouse 原生的可观测性 UI——随后又[发布了 ClickStack](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)，这是我们构建在 ClickHouse 之上、以 OpenTelemetry 为原生入口的高性能可观测性栈。

[视频：ClickStack 介绍](https://www.youtube.com/embed/3waDYancX_c)

ClickStack 为日志、指标、链路和会话回放提供完整、开箱即用的体验——底层是 ClickHouse 的性能与效率，但产品形态是完整的可观测性栈：开放、易得、面向所有人。

ClickStack 的架构由三个组件构成：一个带明确取舍的 OpenTelemetry Collector 发行版负责摄取，ClickHouse 负责数据存储与检索，HyperDX 作为用户界面。

![ClickStack 的三个组件与云上托管边界：Collector 与 ClickHouse 仍在你的数据面里，ClickStack in ClickHouse Cloud 这一步托管的是 HyperDX 这一层 UI，并把它接进云控制台的统一鉴权。](/images/posts/clickhouse/blog-0089-announcing-clickstack-in-clickhouse-cloud/01-flow.svg)

自 ClickStack 发布以来，我们一直在把它原生地搬进 ClickHouse Cloud。今天，我们很高兴宣布这段旅程的第一步：HyperDX UI 现在完全托管并集成在 ClickHouse Cloud 内——上手 ClickStack 从未如此简单。

![ClickStack 架构：OTel、ClickHouse 与 HyperDX](https://clickhouse.com/uploads/Diagram_OTEL_CH_and_HYPER_1_908cbff0b0.png)

## 为什么这件事重要

ClickStack 集成进 ClickHouse Cloud 之后，用户能得到更省心的 ClickStack 体验——没有基础设施要管，也没有单独的认证要配。

一键启动 ClickStack、接上你的数据即可——它完全集成进 ClickHouse Cloud 的认证体系，对你的可观测性洞察提供无缝、安全的访问。

我们认为这次发布对以下几类用户尤其有吸引力：

- **已经在同时用 ClickStack 和 ClickHouse Cloud 的用户**——如果你一直在 ClickHouse Cloud 旁边跑 ClickStack，或者已经把可观测性数据存在 ClickHouse 里，那么一切都变简单了。你现在可以直接从 ClickHouse Cloud 控制台访问 ClickStack，不必再自己跑这套栈里的这个组件。
- **正在把更大负载从昂贵闭源栈迁出来的用户**——ClickStack 特别适合有大规模可观测性需求的团队，尤其是从 Elastic 或 Datadog 迁过来、想重新掌控成本与性能的团队，在扩展 [Kubernetes 可观测性](https://clickhouse.com/resources/engineering/mastering-kubernetes-observability-guide)时尤其如此。ClickHouse Cloud 让你可以把专用计算分配给可观测性负载，同时享受存算分离、S3 后端存储和至少 10x 压缩——既能让长期保留变得划算，又能保持查询很快。这类场景下，专用资源模型通常是更合理的选择。
- **用 ClickHouse Cloud 做分析的应用团队**——如果你已经在用 ClickHouse Cloud 支撑应用分析，那么加上可观测性现在很简单。用 [OpenTelemetry](https://opentelemetry.io/docs/languages/) 或 [ClickHouse 原生 SDK](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks) 给应用加埋点，就能立刻在 ClickStack 里可视化和关联可观测性数据（链路、日志、指标），并在 [ClickHouse Cloud SQL 控制台](https://clickhouse.com/docs/cloud/get-started/sql-console)和[仪表盘](https://clickhouse.com/docs/cloud/manage/dashboards)里与业务事件做关联。

> ClickStack 首选 OpenTelemetry（OTel）做摄取，但它支持任何可观测性格式——OTel native 但不 OTel exclusive——支持 wide events 和自定义 traces，因此适配很多现有的数据管道。

上面最后一类用例，正好透露了我们认为的可观测性的未来——实时分析、数据仓库与可观测性三者合一。

## 走向统一的未来：可观测性遇上数据仓库

这次发布不只是 UI 集成——它是通向一个更大愿景的第一步：把可观测性、实时分析和数据仓库收敛到同一个统一平台里。这件事只有 ClickHouse 能真正交付。

> ClickHouse Cloud 用户可以把可观测性数据存进当前正在服务实时分析负载、或者充当[实时数据仓库](https://clickhouse.com/real-time-data-warehouse)的那个服务里。用户甚至可以利用 [compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)，用 child service 按需摄取可观测性信号，从而确保既有负载不受影响。数据同址，但计算用量完全隔离，实时分析负载的性能因此得以保留。

![compute-compute separation 与 ClickStack](https://clickhouse.com/uploads/compute_compute_clickstack_1614772a4a.png)

许多闭源 SaaS 方案确实为存储和查询可观测性数据提供了简化的界面，但它们在一个关键点上不足：把可观测性信号和业务上下文关联起来。它们要么把数据切成孤岛，要么限制分析深度，要么缺少支撑高基数 join 和规模化 SQL 调查所需的性能特征。

ClickStack 加持的 ClickHouse Cloud 改变了这一点。作为真正的列式数据库并且完整支持 SQL，ClickHouse 让用户能超越「把日志、指标、链路可视化」这一步。你可以把可观测性数据与应用分析、客户旅程或财务指标 join 在一起——全在一个地方。这意味着：

- 业务团队可以量化故障或性能回归对收入、转化率这类指标的真实影响。
- SRE 和工程师可以从原始遥测一路追到上游的客户结果，不用切换工具，也不用复制数据。

**我们相信[可观测性只是另一个数据问题](https://clickhouse.com/resources/engineering/what-is-observability)。**它应该和你的关键业务分析待在同一个数据库里。用 ClickHouse Cloud，你同时得到**实时仓库的性能**、**对象存储的规模与弹性**，以及现在**现代可观测性 UI 的可见性**——一套栈全包。

其它系统，尤其是搜索引擎和指标数据库，缺少原生 SQL 能力、完整的 join 支持与性能，或者缺少与 Iceberg 这类开放格式的集成，因此无法真正把这些领域统一起来。

ClickStack 现在已在 ClickHouse Cloud 内以 private preview 提供，我们正在为一个未来打地基：在那里，可观测性和分析不是两门学科，而是同一份真相的两个视角——由 ClickHouse 驱动。

> 随着 AI 与 AI Agent 越来越擅长分析可观测性信号和业务信号，人们很容易想依赖它们去跨多个数据存储拼接洞察。技术上可行，但这种方式本身效率很低。查询多个系统会增加延迟、消耗更多计算和 token（在基于 LLM 的系统里尤其明显），还带来不必要的复杂度。真正的成本效率与性能来自**在存储层统一数据**——在那里，高基数 join 和实时关联可以直接在数据库内高效执行。把可观测性数据和业务数据放在 ClickHouse 这样一个系统里，[使用 MCP 能力的 AI Agent](https://clickhouse.com/blog/agent-facing-analytics)就能面向单一、经过优化的真相源工作，从而更快、更便宜、更准确地给出洞察。ClickHouse [特别适合 Agent 负载](https://clickhouse.com/blog/agent-facing-analytics)，因为它在大型数据集上有低延迟查询性能，并且能在规模上承受高并发查询。

> 💡 **译注**：为什么文章要把「统一在存储层」讲得这么重？因为跨库关联的成本不只是多一次网络请求——真正贵的是**基数**。可观测性数据天然是高基数的（trace_id、user_id、pod 名、会话 id），跨系统 join 时你没法把两边的高基数键都下推到某一侧，只能拉回来在应用层做，数据量和延迟都会爆掉。放进同一个 ClickHouse 之后，join 可以在存储层用列式扫描 + 哈希表完成，这正是 ClickHouse 擅长的。文章后面那句「ClickHouse 不怕基数」在 0087 的定价里还有第二个呼应：指标按 data point 而不是按 time series 收费，本质上是同一个技术事实的商业表达。

## 在 ClickHouse Cloud 中上手 ClickStack

ClickStack 目前以 private preview 形式对 ClickHouse Cloud 用户开放。要为你的组织启用它，请联系 ClickHouse 支持团队。启用之后，连上某个服务时就能在左侧导航里看到 ClickStack——不需要额外配置。

![在 ClickHouse Cloud 中打开 ClickStack](https://clickhouse.com/uploads/hyperdx_cloud_v5_6a27dfa118.gif)

从这里开始，你就可以在同一个统一界面里，把可观测性数据和业务分析放在一起探索。

需要示例数据集的用户，我们推荐从入门指南开始，可以加载本地遥测数据或示例数据集。

> **下载 ClickStack**
>
> 没有配置上的折腾——几秒钟内跑起世界上最快、扩展性最好的开源可观测性栈。
>
> [开始使用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 结论与展望

ClickStack 进入 ClickHouse Cloud 只是开始。它标志着把 ClickStack 作为全托管可观测性服务提供的第一步。

今天的集成提供了完整的控制力、灵活性和效率——对那些熟悉 ClickHouse 概念（services、partitions、TTLs、shards、indexing）的用户尤其如此。这种控制力让用户可以针对规模化的性能与成本去微调自己的可观测性栈。

不过我们也清楚，这并不适合所有人。很多人只是想要一个开箱即用的可观测性方案——能直接跑起来，配置最少，也不需要理解 schema 设计或集群布局，发数据就能开始监控和诊断问题。这正是我们在积极推进多租户、全托管版 ClickStack 的原因。这个未来的产品将服务那些想要零运维开销、但又不想放弃 ClickStack 今天提供的成本效率、性能和开放性的团队。如果你有兴趣做 design partner，请联系我们。

**敬请期待——还有更多要来。**

> **ClickStack 现已在 ClickHouse Cloud 中以 Private Preview 提供。**在[这里](https://clickhouse.com/cloud/clickstack-private-preview)登记意向，体验云上 ClickStack 的实时可观测性。

---

## 总结

- **这次发布的范围要说清**：进 Cloud 的是 HyperDX 这一层 UI（托管 + 统一鉴权 + 一键启动），不是整个 ClickStack 变成 SaaS。Collector 和 ClickHouse 的选型、schema、TTL、分片仍在你手里。
- **架构五件套不变**：定制 OTel Collector → ClickHouse → HyperDX；摄取格式首选 OTel 但不限于 OTel，wide events 与自定义 traces 也能进。
- **战略论点是「可观测性只是另一个数据问题」**：把遥测和业务数据放同一个库，才能做高基数 join 和实时关联；跨库拼接的代价主要在基数与延迟，不是多一次 RPC。
- **隔离靠 compute-compute separation**：同一个服务里数据同址，但用 child service 承载可观测性摄取，既有实时分析负载的性能不受影响。
- **当前形态的边界**：Private Preview、需要联系支持开通；要求你对 ClickHouse 的 services / partitions / TTLs / shards / indexing 有基本概念。想「发数据就行」的团队应等全托管版本。
- **容易踩的坑**：ClickStack 的精彩在于能 join 业务指标，但这要求可观测性数据和分析数据在同一个服务（或至少同一 ClickHouse 部署）里；如果你把遥测放到另一个独立的 ClickHouse 服务，这次发布带来的最大好处其实拿不到。
