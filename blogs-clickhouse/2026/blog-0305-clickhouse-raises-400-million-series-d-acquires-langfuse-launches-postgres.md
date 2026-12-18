# ClickHouse 完成 4 亿美元 D 轮融资，由 Dragoneer 领投，加速在分析与 AI 基础设施上的扩张

> 原文标题：ClickHouse raises $400M Series D led by Dragoneer to accelerate expansion across analytics and AI infrastructure
> 原文链接：https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres
> 发布日期：2026-07-14
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 完成 **4 亿美元 D 轮**融资，由 Dragoneer Investment Group 领投，Bessemer、GIC、Index、Khosla、Lightspeed、T. Rowe Price 顾问账户与 WCM 参与。
- 托管服务 ClickHouse Cloud 的客户数已超过 **3000 家**，ARR 同比增长超过 **250%**；近三个月新增 Capital One、Lovable、Decagon、Polymarket、Airwallex 等客户。
- 同时宣布收购开源 LLM 可观测平台 **Langfuse**，正式进入 LLM 可观测市场。Langfuse 在 2025 年底拥有 **20K+ GitHub stars**、每月 **2600 万+ SDK 安装**，客户含 19 家 Fortune 50、63 家 Fortune 500。
- 推出与 ClickHouse 深度集成的**企业级 Postgres 服务**：NVMe 存储、原生 CDC、统一查询层，可把事务数据同步到 ClickHouse 获得最高 **100 倍**的分析加速，该服务与 Ubicloud 合作构建。
- 生态进展：通过与 Japan Cloud 合作进入日本市场，与 Microsoft Azure 围绕 OneLake 达成合作，并在旧金山、纽约、阿姆斯特丹、悉尼、班加罗尔举办用户活动，累计 **1000+ 参会者**。
- 产品侧补强了三块：Apache Iceberg / Delta Lake 及主流数据目录兼容、全文检索能力（服务于可观测性场景）、轻量级更新（lightweight updates）。

## 导读

这是 ClickHouse 迄今信息量最大的一次公告：融资、收购、新产品线三件事一起发布。融资本身是背景，真正影响用户在架构上做选择的是后两件——Langfuse 把可观测性从「系统指标」延伸到「AI 输出质量」，Postgres 服务则试图用一套托管栈同时覆盖事务与分析，用 CDC 把两者接起来。文章引用了 Dragoneer 与 Langfuse、Ubicloud 两方创始人的判断，可以从中看出他们各自认为的瓶颈在哪里。读这篇能拿到的是 ClickHouse 未来一两年产品版图的方向，以及「统一数据栈」这个说法具体指哪几块拼图。

---

*公司收购 Langfuse 进入 LLM 可观测性领域，并推出原生 Postgres 服务，统一事务与分析工作负载*

**加州旧金山 —— 2026 年 1 月 16 日 ——** ClickHouse 是实时分析、数据仓库、可观测性与 AI/ML 领域的领导者，今日宣布完成 D 轮融资，募资 4 亿美元。本轮由 Dragoneer Investment Group 领投，Bessemer Venture Partners、GIC、Index Ventures、Khosla Ventures、Lightspeed Venture Partners、T. Rowe Price Associates, Inc. 顾问账户以及 WCM Investment Management 参与。

这轮融资建立在 ClickHouse 一段持续且加速的增长期之后。公司完全托管的服务 ClickHouse Cloud 目前服务超过 3000 家客户，ARR 同比增长超过 250%。过去三个月里，Capital One、Lovable、Decagon、Polymarket 和 Airwallex 等客户采用了该平台或扩大了既有部署。这些客户加入了一个既有的客户基础，其中既有 AI 创新者，也有 Meta、Cursor、Sony、Tesla 等大品牌。

"ClickHouse 的构建目标就是为要求最高的数据工作负载提供卓越的性能与成本效率，这股势头验证了该策略，"ClickHouse CEO Aaron Katz 表示。"展望未来，我们正在增加对统一事务与分析工作负载的支持，让开发者能在最好的技术基础上构建任何类型的 AI 驱动应用。同时我们正在扩展产品，把 LLM 可观测性纳入进来，使 AI 应用构建者能在进入生产时评估 AI 输出的质量与行为。额外的资金加上持续的产品执行，使我们有能力在 AI 时代交付领先的数据与 LLM 可观测性平台。"

![Founders_AMS_2025.jpeg](https://cms.clickhouse-dev.com:1337/uploads/Founders_AMS_2025_df2919ac2a.jpeg)

## 押注数据基础设施与规模化 AI 的高信念投资

Dragoneer 由 Marc Stad 于 2012 年创立，采取高度精选、研究驱动的方式，只与少数能定义品类的公司建立长期伙伴关系。这家机构投资了过去十年里多个领先的数据平台，也投资了基础层 AI 公司。

随着 AI 系统从试验走向生产，对底层数据基础设施的要求不断提高。AI 驱动的应用产生的查询量显著更高、延迟要求更严，并且需要持续的评估与可观测性。在这种环境下，价值越来越向那些支撑大规模、数据密集型生产负载的基础设施平台聚集。

"重大的平台更迭最终会奖励那些最贴近生产的基础设施公司，"Dragoneer Investment Group 合伙人 Christian Jensen 表示。"随着模型能力变强，瓶颈会转移到数据基础设施上。ClickHouse 之所以突出，是因为它提供了 AI 系统在规模化运行时所需的性能、效率和可靠性。"

Dragoneer 的投资经过了严格评估，结论是该平台是现代数据栈中定义品类的领导者。ClickHouse 支撑着大量关键的实时工作负载，它们嵌入在常在线、面向客户且由 AI 驱动的系统中。

ClickHouse 的增长还来自它能带来净新增负载，而不只是替换既有系统。通过让实时分析在大规模下具备成本效益，该平台支持了那些过去因延迟或成本约束而不可行的用例。与许多主要服务内部分析团队的数据基础设施平台不同，ClickHouse 经常被嵌入面向客户的产品中，此时性能与可靠性会直接影响终端用户体验。

"我们寻找的是那些在系统不能宕机时客户会依赖的平台，而 ClickHouse 一再展现出这些特质，"Jensen 补充道。

## LLM 可观测性：ClickHouse 借收购 Langfuse 进入这一市场

ClickHouse 非常高兴地宣布收购开源 LLM 可观测平台 Langfuse。传统可观测性关注系统健康与性能指标，而 LLM 可观测性关注的是如何确保非确定性且日益复杂的 AI 系统产出准确、安全、符合用户意图的输出。随着 AI 系统越来越深入地嵌入生产工作流，LLM 可观测性已成为构建和运营 AI 应用团队的刚性需求。

Langfuse 开源项目的采用速度很快，到 2025 年底已获得超过 2 万个 GitHub star，每月 SDK 安装量超过 2600 万次。

"我们之所以在 ClickHouse 上构建 Langfuse，是因为 LLM 可观测性与评估本质上是一个数据问题，"Langfuse CEO Marc Klingen 表示。"现在作为一个团队，我们可以交付更紧密的端到端产品：更快的摄取、更深的评估，以及从生产问题到可度量改进之间更短的路径。"

![2025-langfuse-founders.jpg](https://cms.clickhouse-dev.com:1337/uploads/2025_langfuse_founders_75f417565c.jpg)

*Langfuse 联合创始人 Clemens Rawert、Marc Klingen、Max Deichmann*

> 💡 **译注**：为什么 LLM 可观测性会被归到「数据问题」而不是「监控问题」？因为传统 APM 的采样模型假设事件是低频、可聚合的——一次请求一条 trace，指标聚合成 p99 就够了。而 LLM trace 的一条记录里带着完整 prompt、补全内容、工具调用链和 token 计数，单条体积可达几十到几百 KB，并且评估要求对**单条**记录做语义判定、按版本回溯对比，而不是聚合。这使数据量、留存周期和查询形态都向「分析型负载」靠拢，正好落在 ClickHouse 的擅长区间——这也是 Langfuse 最初就选 ClickHouse 的原因。

## 原生 Postgres 服务：为 AI 构建者提供统一数据栈

ClickHouse 非常高兴地宣布推出一项与 ClickHouse 深度集成的企业级 Postgres 服务。为了支撑同时需要事务与分析能力的现代实时 AI 应用，ClickHouse 正在交付一套统一数据栈：包含高性能、可扩展、基于 NVMe 存储且具备原生 CDC 能力的 Postgres。用户只需点几下，就能把事务数据同步到 ClickHouse，获得最高 100 倍的分析加速。借助由原生 Postgres 扩展驱动的统一查询层，用户可以构建无缝跨越事务与分析的应用，而不必管理两套系统。该服务与 Ubicloud 合作构建——Ubicloud 是一家提供高性能 Postgres 的开源云公司，团队在 Citus Data、Heroku 和 Microsoft 有扎实的战绩。

"Postgres 与 ClickHouse 天然互补，对 AI 应用至关重要。我们共同交付的这套集成栈为团队去掉了复杂度：生产级 Postgres 负责事务，ClickHouse 负责分析，二者合为一体，"Ubicloud 联合 CEO、联合创始人 Umur Cubukcu 表示。"我们很高兴在 Ubicloud 与 ClickHouse 联手，因为这正是开源生态取胜的方式：可信的团队打造一流产品，一起工作、一起成长。"

![ubicloud-founders.png](https://cms.clickhouse-dev.com:1337/uploads/ubicloud_founders_4e00466225.png)

*Ubicloud 联合创始人 Umur、Ozgun 和 Daniel*

> 💡 **译注**：这里的「100 倍」要放在具体链路里理解，而不是当作 Postgres 与 ClickHouse 的通用性能比。它指的是这条特定路径：原本在 Postgres 上跑的分析查询（大范围扫描、按列聚合）受限于行式存储与 OLTP 并发模型，一旦数据经 CDC 同步到 ClickHouse、查询改由列式引擎执行，同等硬件下的耗时差距可达两个数量级。换句话说，倍数来自「把查询放到合适的引擎上」，而不是来自把 Postgres 本身调得更快——这也是为什么文中强调的重点是 CDC 和统一查询层，而不是 Postgres 的单项性能。

## 持续的全球扩张与产品势头

在融资与收购 Langfuse 的同时，ClickHouse 也在继续扩展其全球版图与生态。过去一年，公司通过与 Japan Cloud 合作进入日本市场，并宣布了与 Microsoft Azure 围绕 OneLake 的合作。ClickHouse 还在旧金山、纽约、阿姆斯特丹、悉尼和班加罗尔举办了用户活动，吸引超过 1000 名参会者，演讲嘉宾来自 OpenAI、Tesla、Capital One、Ramp 和 Canva 等公司，并连续第二年主办 AWS re:Invent 的 Chainsmokers 客户活动。

近期的产品进展进一步巩固了 ClickHouse 在分析、AI 与可观测性交叉点的位置。公司在数据湖支持上投入显著，新增了对 Apache Iceberg、Delta Lake 以及最广泛使用的数据目录的兼容。公司还扩展了全文检索能力，这对可观测性用例（包括 AI 可观测性）越来越关键。最后，推出了轻量级更新以支撑要求更高的 AI 驱动应用。平台持续提供行业领先的性价比，根据近期基准测试，其表现超过了领先的云数据仓库。

凭借 D 轮融资、对 Langfuse 的收购以及原生 Postgres 产品的推出，ClickHouse 已做好加速增长、进一步扩展其作为统一数据平台与 AI 可观测性角色的准备。

## 了解更多

- 注册体验 ClickHouse 的原生 Postgres 服务，点[这里](https://clickhouse.com/cloud/postgres)。
- 在 ClickHouse [博客](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)上了解更多关于收购 Langfuse 的信息。
- 在 [LinkedIn](https://www.linkedin.com/company/clickhouseinc/) 和 [X](https://x.com/ClickHouseDB) 上跟进 ClickHouse 的最新消息与公告。

## 关于 ClickHouse

ClickHouse 是一个快速、开源的列式数据库管理系统，为大规模实时数据处理与分析而构建。ClickHouse Cloud 以高性能为设计目标，提供卓越的查询速度与并发能力，非常适合需要从海量数据中获得即时洞察的应用。随着 AI agent 越来越多地嵌入软件并产生更频繁、更复杂的查询，ClickHouse 提供了一个高吞吐、低延迟的引擎，专为应对这一挑战而构建。ClickHouse 受到 Sony、Tesla、Memorial Sloan Kettering、Lyft 和 Instacart 等领先企业的信任，帮助团队以可扩展、高效、现代的数据平台释放洞察、驱动更明智的决策。更多信息请访问 [clickhouse.com](https://clickhouse.com/)。

## 关于 Dragoneer Investment Group

Dragoneer 是一家成长型投资机构，管理资产超过 300 亿美元。该机构与在公开市场和私募市场打造品类定义型公司的创始人与管理团队合作。已有 50 多家 Dragoneer 投资的公司上市。Dragoneer 的投资组合包括 Airbnb、Amwins、Atlassian、Databricks、Datadog、Meta、Nubank、OpenAI、Revolut、ServiceNow、Snowflake、Spotify 和 Uber。

## 关于 Langfuse

Langfuse 是一个用于构建、测试和监控 LLM 应用与 agent 的开源平台。团队使用 Langfuse 追踪和调试 agent 工作流、运行评估，并持续度量与改进生产环境中 AI 输出的质量。Langfuse 提供托管云服务，也可以在生产规模下自托管。Langfuse 是增长最快的 LLM 工程平台之一，拥有 20,470 个 GitHub star、每月 2600 万+ SDK 安装、600 万+ Docker 拉取量，并受到 19 家 Fortune 50 与 63 家 Fortune 500 公司的信任。更多信息请访问 [langfuse.com](https://langfuse.com)。

## 关于 Ubicloud

Ubicloud 正在构建开源的 AWS，在裸金属和公有云上交付核心云服务。公司由打造了 Citus Data 分布式 PostgreSQL（后被 Microsoft 收购）的团队创立，其旗舰数据库产品 Ubicloud PostgreSQL 提供企业级托管 Postgres 体验与行业领先的性价比。Ubicloud 在 AI、计算、PostgreSQL 和 Kubernetes 方面的服务每周支撑超过 100 万台虚机，最高可降低 70% 的云成本。Ubicloud 获得 Y Combinator 及其他知名硅谷投资人的支持。想了解更多，在 X 上关注 [@ubicloudHQ](https://x.com/ubicloudHQ)，或访问 [ubicloud.com](https://www.ubicloud.com)。

---

## 总结

- **三件事一起发，指向同一个方向**：4 亿美元 D 轮、收购 Langfuse、原生 Postgres 服务。前者提供资金，后两者分别补上「AI 时代的可观测性」和「事务 + 分析统一栈」两块版图。
- **增长数据**：ClickHouse Cloud 客户 3000+，ARR 同比 250%+。与 C 轮时的「2000 家、300% 增长」相比，基数变大后增速回落是正常的，但客户结构从「互联网大厂」向 Capital One 这类强监管金融机构延伸，是更值得注意的信号。
- **收购 Langfuse 的技术逻辑**：LLM trace 的单条记录体积大、需要逐条语义评估、留存周期长，这三点让它更像分析型负载而非传统监控负载。Langfuse 本来就是建在 ClickHouse 上的，被收购后能共享摄取与查询路径。
- **Postgres 服务的关键在 CDC 与统一查询层**，不在 Postgres 本身。文中「100 倍」指的是把分析查询从行式 OLTP 引擎搬到列式引擎后的差距，属于路径级收益，不应理解为两款数据库的通用性能比。
- **两处需要留意的地方**：一是原文正文写的是「January 16, 2026」，而页面上的发布日期是 2026-07-14，本篇按页面日期标注；二是三块「关于 XX」的段落是标准公司简介，其中的数字口径（GitHub star 数、Docker 拉取量）与正文略有出入，属原文如此。
