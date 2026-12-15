# ClickHouse 2026 年 5 月通讯

> 原文标题：May 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202605-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- **Qonto** 用 ClickHouse Cloud 替掉 Grafana Tempo：高基数 trace 元数据从 **231 TB** 未压缩降到磁盘上 **376 GB**，查询窗口从几小时扩到两周，且不再采样。
- **LINE MAN Wongnai** 自建 ClickHouse 支撑三个独立业务集群，峰值写入 **150 万行/秒**，143 TB 原始数据只占 **14 TB** 磁盘（**10 倍压缩**），可观测性成本降 **53%**，trace 保留率回到 100%。
- **26.4** 主打 SQL 兼容性：`VALUES` 作为表表达式、natural join、复合 `INTERVAL` 字面量；新增 `JSONAllValues` 可为所有 JSON 子列建文本索引，多核机器上 `COUNT(DISTINCT)` 更快。
- ClickHouse 与 Elasticsearch 的日志分析基准（最大 **500 亿行**）：磁盘占用少 **5 倍**，冷启动查询快 **4–6 倍**。
- **ClickStack** 支持用任意 ClickHouse SQL 建图表与告警，查询通过宏自动适配看板时间范围与过滤器，告警可基于滚动基线而非静态阈值。
- **Mastra** 发布原生 ClickHouse 存储适配器，把 agent 的 telemetry、trace 与日志落到 ClickHouse Cloud 或自建实例。

## 导读

这是 ClickHouse 2026 年 5 月的月度通讯，主线是可观测性。两篇客户案例恰好覆盖了两种典型路径：Qonto 用 Cloud 做统一后端，把 Tempo 时代被迫采样的高基数 trace 全量留下；LINE MAN Wongnai 则自建集群，用压缩和成本数据说话。产品侧，26.4 把力气花在 SQL 兼容性上，ClickStack 则把「图表和告警必须走固定查询构造器」这个限制拆掉。此外还有一条贯穿全期的 AI 线索：Qonto 基于 MCP 的事故助手、Mastra 的 telemetry 适配器、以及金融服务里的 agentic analytics。读完你能判断哪条路径更贴近自己当前的瓶颈，以及「把可观测性后端统一到 ClickHouse」这件事的真实代价与收益量级。

---

大家好，欢迎阅读 2026 年 5 月的 ClickHouse 通讯！

本期内容可观测性浓度很高：Javier Ortiz 讲了 Qonto 如何用 ClickHouse Cloud 替掉 Grafana Tempo，LINE MAN Wongnai 则完整复盘了他们如何重建技术栈，做到每天处理 600 亿条记录、存储效率提升 10 倍。

还有一条 AI 线索贯穿其中：Qonto 基于 MCP 的事故助手、Mastra 面向 agent telemetry 的新 ClickHouse 适配器，以及 Benjamin Wootton 谈金融服务里的 agentic analytics。

最后，Mark Needham 讲了基于索引的裁剪（pruning），Tom Schreiber 与 Lionel Palacin 则论证了日志分析为什么不必再用 Elasticsearch。

## 本月精选社区成员：Javier Ortiz {#featured-community-member}

本月的精选社区成员是 Javier Ortiz，Qonto 的 SRE 可观测性技术负责人。Qonto 是一个数字银行平台，服务欧洲超过 60 万家中小企业与自由职业者。

![](https://clickhouse.com/uploads/newsletter_may2026_image1_b67d7bae92.png)

Javier 从零搭建了他们的可观测性职能，把团队从 0 人带到 4 名工程师，同时自己始终在一线参与架构、工具与事故响应。

当 Qonto 基于 Grafana Tempo 的链路追踪方案开始撞到天花板时，Javier 主导迁移到 ClickHouse Cloud，把 trace、日志与事件统一到一套可观测性后端上。[ClickHouse 的压缩](https://clickhouse.com/resources/engineering/database-compression)把他们高基数的 trace 元数据从 231 TB 未压缩压缩到磁盘上 376 GB，使得「不做采样、全量存储」变得可行，可查询的时间窗口也从几小时扩展到两周。他还在 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 之上搭了一个 AI 驱动的事故助手，让工程师用自然语言快速排查生产问题。

2026 年 2 月，Javier 在巴黎的 ClickHouse Meetup 上以「[Supercharging Observability with ClickHouse and AI](https://clickhouse.com/videos/qonto-supercharging-observability)」为题分享了这项工作，内容也整理成了一篇[博客文章](https://clickhouse.com/blog/qonto)。

➡️ [在 LinkedIn 上联系 Javier](https://www.linkedin.com/in/ortizjaviere/)

## Open House 2026 {#open-house}

现在距离 Open House 只剩一周。这是一场为期三天、免费的 ClickHouse 用户大会，5 月 26–28 日在旧金山 Convene 举办。

5 月 26 日先以动手工作坊开场，主题包括实时分析、可观测性、AI agent 与数据库管理；随后两天是主题演讲、技术分享与社交活动。

演讲者包括 ClickHouse CEO Aaron Katz 与 CTO Alexey Milovidov，以及 Bret Taylor（Sierra）、Guillermo Rauch（Vercel）、Charity Majors（Honeycomb.io）、Tristan Handy（dbt Labs），还有来自 Visa、Cisco、Shopify 与 Zoox 的实践者。门票免费！

➡️ [立即注册](https://clickhouse.com/openhouse/san-francisco)

## 26.4 版本 {#26-4-release}

![](https://clickhouse.com/uploads/newsletter_may2026_image2_6e5c11640f.png)

26.4 版本重点放在 SQL 兼容性上，包括把 `VALUES` 用作表表达式、natural join、以及复合 `INTERVAL` 字面量。

此外还新增了 `JSONAllValues` 函数，用于给所有 JSON 子列建文本索引；在多核机器上 `COUNT(DISTINCT)` 变得更快；Web UI 也做了一轮打磨。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-04)

> 💡 **译注**：`JSONAllValues` 的价值在于把 JSON 从「不透明字符串」变成「可索引的列集合」。ClickHouse 的 JSON 类型会动态推断子列（sub-column），但如果不知道具体路径，就没法针对某个子列建跳数索引或文本索引；这个函数一次性覆盖所有子列，让「不知道会有哪些 key」的半结构化日志也能享受文本检索的加速。它属于那种「贴上就能用、不需要改写入端 schema」的改动，对日志场景的边际收益往往比单点函数优化更大。

## LINE MAN Wongnai 如何做到每天处理 600 亿条记录、存储效率提升 10 倍 {#how-line-man-wongnai-handles-60-billion-records-a-day}

![](https://clickhouse.com/uploads/newsletter_may2026_image3_a6b59dcfbb.png)

Tanawit Aeabsakul 完整复盘了 LINE MAN Wongnai 的平台与 SRE 团队如何在自建 ClickHouse 上重建可观测性技术栈，服务三个彼此独立的业务集群（LINE MAN、Wongnai 与 FoodStory）——在此之前，这三者没有任何共享的查询入口。

结果是：峰值写入达到每秒 150 万行；143 TB 原始数据经 10 倍压缩后只占磁盘 14 TB；可观测性成本下降 53%；在经历多年采样之后，trace 保留率回到 100%。

➡️ [阅读博客文章](https://life.wongnai.com/how-we-reduced-storage-10x-while-handling-60-billion-records-a-day-0ed9b9783362)

> 💡 **译注**：这条案例里最容易被忽略的是「三个独立集群、没有共享查询入口」这个前提。多业务线的可观测性通常先按组织边界各自建栈，等到要做跨业务排查时才发现数据根本不在一个地方——此时要么在各栈之上再搭一层联邦查询，要么重建成统一后端。他们选后者，代价是一次性迁移，收益是「100% trace 保留」这类在旧架构下不可能承诺的东西。压缩率之所以能到 10 倍，也和「统一 schema」直接相关：只有列类型与顺序稳定下来，编码器才能挑到合适的编解码器组合。

## 日志分析还需要 Elasticsearch 吗？ClickHouse 说不需要。 {#do-you-still-need-elasticsearch-for-log-analytics}

![](https://clickhouse.com/uploads/newsletter_may2026_image4_28bb62ef54.png)

Tom Schreiber 与 Lionel Palacin 在最大 500 亿行的数据集上，对 ClickHouse 与 Elasticsearch 做了日志分析基准测试。

ClickHouse 的磁盘占用少 5 倍，冷启动查询快 4–6 倍。Tom 和 Lio 认为，日志本质上是「恰好包含文本的分析型数据」，因此专用的搜索引擎反而是错的工具。

➡️ [阅读博客文章](https://clickhouse.com/blog/elasticsearch-log-analytics-clickhouse)

## 在金融服务中落地 agentic analytics {#deploying-agentic-analytics-in-financial-services}

![](https://clickhouse.com/uploads/newsletter_may2026_image5_8be65be4ff.png)

Benjamin Wootton 探讨了为什么金融服务成为 agentic analytics 的早期采用者，用例覆盖交易监控、投诉分析与 KYC/AML 自动化。

他认为，更好的 LLM、MCP server 与可观测性工具三者汇合，已经让这条路线达到生产可用；而 ClickHouse 能承载数十个并发查询的能力，让它天然适合这类负载。

➡️ [阅读博客文章](https://benjaminwootton.com/insights/agentic-analytics-financial-services)

## ClickStack SQL 图表与告警 {#clickstack-sql-charting-and-alerting}

![](https://clickhouse.com/uploads/newsletter_may2026_image6_2d0db8b946.png)

Drew Davis 与 Dale McDiarmid 介绍了 ClickStack 中基于 SQL 的图表与告警能力：你可以用任意 ClickHouse SQL 构建看板与告警，而不必被固定的查询构造器限制。

查询会通过宏自动适配看板的时间范围与过滤器；告警则支持分析型模式，例如相对滚动基线的错误突增，而不是静态阈值。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickstack-sql-charting-and-alerting)

## ClickHouse 中基于索引的裁剪 {#index-based-pruning-in-clickhouse}

![](https://clickhouse.com/uploads/newsletter_may2026_image7_0e9d16c884.png)

Mark Needham 讲解了 ClickHouse 中三种基于索引的裁剪策略：主索引（primary index）、轻量级投影（lightweight projection）与 minmax 跳数索引。

他用一份英国房产交易数据集建立直觉：该选哪种技术，以及为什么这个选择取决于数据在磁盘上的排序方式。

➡️ [阅读博客文章](https://clickhouse.com/blog/index-based-pruning)

> 💡 **译注**：这三种手段的差别在于「谁来决定跳过什么」。主索引依赖表定义的 `ORDER BY`，只能裁掉与排序键前缀匹配的范围；minmax 跳数索引是列级的独立元数据，适合那些不在排序键里、但写入时局部有序的列；轻量级投影则是预先算好的另一套排序（或聚合）副本，用来覆盖主排序无法服务的查询形态。之所以说「取决于数据在磁盘上的排序」，是因为三者本质上都在赌「目标数据物理上连成一片」——一旦写入顺序把相关行打散，再多的索引也只能退化成一堆互相重叠的 granule 范围。

## 快讯 {#quick-reads}

* Mastra 团队[宣布在 Mastra AI agent 框架中原生支持 ClickHouse](https://mastra.ai/blog/introducing-clickhouse-support)，通过新的存储适配器把 agent 的 telemetry、trace 与日志持久化到 ClickHouse Cloud 或自建 ClickHouse，用于生产环境的可观测性。
* Mobin Shaterian [完整走了一遍如何把启用 SASL_SSL 的 Kafka 集群连到 ClickHouse](https://medium.com/stackademic/connecting-kafka-to-clickhouse-with-ssl-a-complete-integration-guide-e5a0a5957de3)，涵盖 SSL 配置、用 Kafka 引擎表加 materialized view 构建摄取管道，以及性能调优建议。
* Denis Sazonov 在[「Learning System Design」系列第九篇](https://medium.com/@sadensmol/learning-system-design-9-clickhouse-why-analytical-databases-are-absurdly-fast-9bc1dfef29f9)中讲 ClickHouse，通过列式存储、按列压缩编解码器、向量化 SIMD 执行与稀疏主索引，解释分析型数据库为什么这么快。他也给出了关于 MergeTree、`LowCardinality` 与正确批量插入的实用建议。
* ClickStack 团队推出了 [otel.fyi](https://clickhouse.com/blog/otel-fyi)，一个以搜索为先的 OpenTelemetry Collector 文档站，把 receiver、processor、exporter 与 extension 的配置集中到一处。

---

## 近期活动 {#upcoming-events}

### 全球线上活动

* [Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202605-APJ-Webinar-Observing-and-Improving-AI-Agents-with-Langfuse) - 5 月 27 日
* Real-Time Analytics ohne ETL: Inkrementelle Materialized Views und Dictionaries in ClickHouse - 5 月 28 日
* [Maximizando a produtividade dos seus Agentes de IA com ClickHouse](https://clickhouse.com/company/events/202605-LATAM-Agentic-AI-Webinar) - 6 月 16 日

### 线上培训

* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202606-AMER-Observability-with-ClickStack-Level1) - 6 月 3 日
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202606-APJ-ClickHouse-Fundamentals) - 6 月 10 日
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202606-AMER-EMEA-ClickHouse-Fundamentals) - 6 月 24 日
* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202607-APJ-Observability-with-ClickStack-Level1) - 7 月 8 日
* [Observability with ClickStack: Level 2](https://clickhouse.com/company/events/202607-APJ-Observabiity-with-ClickStack-Level2) - 7 月 9 日
* [Observability with ClickStack: Level 3](https://clickhouse.com/company/events/202607-APJ-Observabiity-with-ClickStack-Level3) - 7 月 10 日
* [Query Optimization with ClickHouse Workshop](https://clickhouse.com/company/events/202607-AMER-EMEA-query-optimization-workshop) - 7 月 22 日

### AMER 地区活动

* [Toronto Meetup](https://clickhouse.com/company/events/202606torontomeetup) - Toronto - 6 月 2 日
* [Capacitación presencial en Bogotá: Analytics en tiempo real con ClickHouse](https://clickhouse.com/company/events/202606-LATAM-Bogota-Real-time-Analytics-with-ClickHouse) - Bogotá - 6 月 2 日
* [Bogotá Meetup](https://luma.com/64ox1was) - 6 月 2 日
* [ClickHouse Café @ Snowflake Summit](https://luma.com/clickh-0h6k) - 6 月 3 日
* [AWS Summit Toronto Happy Hour with rootly AI](https://luma.com/c7p3qazp) - Toronto - 6 月 3 日
* AWS Summit Toronto - Toronto - 6 月 3 日
* [Toronto In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202606-AMER-Toronto-Real-time-Analytics-w-ClickHouse) - Toronto - 6 月 5 日
* [Web Summit Rio de Janeiro](https://rio.websummit.com/) - 6 月 9–11 日
* AWS Summit Los Angeles - Los Angeles - 6 月 10 日
* [ClickHouse + Hex AI Hackathon](https://luma.com/clickh-2ujv) - 6 月 11 日
* [Sao Paulo Meetup](https://luma.com/clickh-87tk) - 6 月 11 日
* [ClickHouse Cafe @ Data & AI summit](https://luma.com/clickh-vrjd) - San Francisco - 6 月 16 日
* AWS Summit NYC - NYC - 6 月 17 日
* [AWS Summit NYC Happy Hour with rootly AI](https://luma.com/odgqf98e) - New York - 6 月 17 日
* [ClickHouse Vancouver Meetup](https://luma.com/jr8tc94e) - 6 月 23 日
* [Apache Iceberg Seattle Meetup](https://luma.com/vwt2i2rs) - 6 月 25 日
* [AI Demo Night SF](https://luma.com/clickh-2crf) - 7 月 1 日
* [Happy Hour Open Source de Montreal](https://luma.com/clickh-o8up) - 7 月 9 日

### EMEA 地区活动

* [AWS Summit](https://clickhouse.com/company/events/202605-EMEA-DACH-Germany-Hamburg-AWS-Summit-Hamburg) - Hamburg - 5 月 19 日
* [London In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202605-EMEA-London-Real-time-Analytics-w-ClickHouse) - London - 5 月 19 日
* [Google Summit Madrid](https://clickhouse.com/company/events/202605-EMEA-SPIGT-Spain-GoogleSummit-Madrid) - Madrid - 5 月 28 日
* [Money 2020](https://europe.money2020.com/) - Amsterdam - 6 月 2 日
* [AWS Summit Madrid](https://clickhouse.com/company/events/202605-EMEA-SPIGT-Spain-AWSSummitMadrid) - Madrid - 6 月 4 日
* [Hands-on Workshop](https://luma.com/0stvf1vi) - Tel Aviv - 6 月 9 日
* [Google Cloud AI Live](https://cloudonair.withgoogle.com/events/cloud-ai-live-amsterdam-2026) - Amsterdam - 6 月 11 日
* [Benelux CDO Network](https://thenetwork-group.com/benelux-chief-data-officer-network/) - Amsterdam - 6 月 15 日
* [Vivatech](https://vivatech.com/) - Paris - 6 月 17 日
* [The Agentic Data Stack](https://clickhouse.com/company/events/202606-EMEA-Benelux-Amsterdam-The-Agentic-Data-Stack) - Amsterdam - 6 月 18 日
* [TDWI](https://www.tdwi-konferenz.de/) - Munich - 6 月 23 日

### APAC 地区活动

* [Findy VPoE Summit](https://clickhouse.com/company/events/202605-APJ-3P-Tokyo-FindyVPoESummit) - Tokyo - 5 月 22 日
* Bangkok OSS & Data Evening - Bangkok - 5 月 27 日
* [AWS Summit Mumbai](https://clickhouse.com/company/events/202605-APJ-3P-Mumbai-AWSSummit) - Mumbai - 5 月 28 日
* [AWS Summit Bangkok](https://clickhouse.com/company/events/202605-APJ-3P-Bangkok-AWSSummit) - Bangkok - 5 月 28 日
* [AI Engineering Summit](https://clickhouse.com/company/events/202606-APJ-3P-Tokyo-FindyAIEngineeringSummit) - Tokyo - 6 月 8 日
* [SuperAI](https://clickhouse.com/company/events/202606-APJ-3P-Singapore-SuperAI) - Singapore - 6 月 10 日
* [Gartner Data & Analytics Summit Sydney](https://clickhouse.com/company/events/202606-APJ-3P-Sydney-GartnerData-and-Analytics) - Sydney - 6 月 16 日
* [AWS Summit Hong Kong](https://clickhouse.com/company/events/202606-APJ-3P-HongKong-AWSSummit) - Hong Kong - 6 月 17 日
* [KubeCon + CloudNativeCon India](https://clickhouse.com/company/events/202606-APJ-3P-Mumbai-KubeCon) - Mumbai - 6 月 18 日
* [KCD Kuala Lumpur](https://clickhouse.com/company/events/202606-APJ-3P-KualaLumpur-KCD) - Kuala Lumpur - 6 月 27 日
* [DataEngBytes Melbourne](https://clickhouse.com/company/events/202607-APJ-3P-Melbourne-DataEngBytes) - Melbourne - 7 月 23 日
* [DataEngBytes Sydney](https://clickhouse.com/company/events/202607-APJ-3P-Sydney-DataEngBytes) - Sydney - 7 月 28 日
* [Google Cloud Next Tokyo](https://clickhouse.com/company/events/202607-APJ-3P-Tokyo-GoogleNext) - Tokyo - 7 月 30 日

---

## 总结

- **两篇客户案例给出了同一条经验的不同版本**：Qonto 用托管服务换取「两周窗口 + 不采样」，LINE MAN Wongnai 用自建换取「10 倍压缩 + 成本降 53%」。共同前提都是先统一 schema 与后端，再谈压缩和查询优化。
- **231 TB 到 376 GB 这个数字要读对**：它是高基数 trace 元数据在列式编码下的结果，而不是所有可观测性数据都能达到的普遍倍数。把这类倍数当成容量规划的默认假设，是这类案例最常见的误读。
- **26.4 的 SQL 兼容性改进看似平淡，实则是迁移门槛**：`VALUES` 表表达式、natural join、复合 `INTERVAL` 这些语法能直接用，意味着从其他数据库搬过来的 SQL 不必先逐条改写。
- **ClickStack 支持任意 SQL 建图与告警，改的是「谁能定义指标」这件事**：过去只有会用查询构造器的人能建看板，现在会写 SQL 的人都能；配套的滚动基线告警则避免了静态阈值在业务波动下的持续误报。
- **「日志是分析型数据」这个论断有明确边界**：它成立的前提是查询以聚合、过滤、时间范围为主。若核心需求是相关性排序与复杂文本打分，专用搜索引擎的设计取舍仍有其道理。
- 通讯本身是索引而非正文：索引裁剪三件套的取舍、Elasticsearch 基准的测试方法、以及 agentic analytics 在合规场景下的落地方式，都值得顺链接回原文细读。
