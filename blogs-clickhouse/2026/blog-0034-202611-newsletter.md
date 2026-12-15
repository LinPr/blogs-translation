# ClickHouse 2026 年 11 月通讯

> 原文标题：November 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202611-newsletter
> 发布日期：2026-11-20
> 原文作者：Mark Needham

---

## 核心要点

- 这是 ClickHouse Cloud 之后**规模最大的一次发布**：Managed Postgres 在 AWS 上正式 GA、ClickHouse Observability 与 Langfuse AI Gateway 进入公测、ClickHouse Security 开启私有预览，四条产品线同时推进。
- **26.10** 带来函数组合（function composition）让 SQL 更可读、支持任意条件的 `JOIN`、直接导入导出 SQLite 文件；多个 `LowCardinality` 列的分组查询更快，大 `IN` 子查询可落盘，另有实验性的列缓存复用已解码的列数据。
- CostBench 系列收官之作把 ClickHouse Cloud 的架构拆开讲：插入时排序与预聚合减少查询工作量，并行执行把剩余工作摊到多机多核，摄入与查询可以独立扩缩容。
- JSONBench 重新上线，覆盖的数据库引擎从 **5 个**扩到 **27 个**；在十亿文档级别的公开对比中 ClickHouse 领先，一次针对嵌套 Bluesky 事件的冷启动聚合耗时 **661 毫秒**，同等配置下 MongoDB 超过 **32 分钟**。
- 自主贡献者 **GroeneAI** 到 10 月 25 日已贡献超过 **3100 个**合入的 PR，由 ClickHouse 维护者决定哪些变更进入主干；它构建在开源 Nerve runtime 上，用持久记忆跨会话接续工作。
- ClickHouse Managed Postgres 的用户案例：Shipsidekick 从 Neon 迁移后数小时内复制完 **500 GB**，查询约快 **10 倍**；Infinitas Learning 在负载测试中 P99 查询延迟达到 **410 毫秒**，达成 **500 毫秒**的目标。

## 导读

11 月这一期是产品层面最重的一次：Managed Postgres GA、Observability 公测、Security 私有预览、Langfuse AI Gateway 公测同时落地，说明 ClickHouse 的定位已经从「分析数据库」扩到「事务 + 可观测 + 安全 + AI 工程」四块。技术侧 26.10 的改动偏向查询写法与内存控制：函数组合解决 SQL 可读性，任意条件 `JOIN` 放宽了连接表达力，大 `IN` 子查询可落盘则直接降低 OOM 风险。文章部分最值得细读的是 CostBench 收官篇与 JSONBench 回归——前者解释「为什么快」，后者给出可复现的横向对比。读完你能判断这次扩张里哪些与自己相关，以及 JSON 类型现在到底能扛多重的负载。

---

大家好，欢迎阅读 11 月的 ClickHouse 通讯！

本月我们做了 ClickHouse Cloud 发布以来规模最大的一次上线：Managed Postgres 正式 GA，ClickHouse Observability 与 Langfuse AI Gateway 进入公测，ClickHouse Security 开启私有预览。

GroeneAI 埋头修 bug，Loom 帮编码 agent 解决那些「这个我们不是已经想清楚了吗」的时刻，十亿文档的 JSON 基准也回来了。

另外 AWS re:Invent 就在眼前，这意味着又到了我们在拉斯维加斯和 Chainsmokers 一起办派对的时候！

## 本月精选社区成员：Ana Lacruz {#featured-community-member-ana-lacruz}

本月精选社区成员是 Ana Lacruz，Infinitas Learning 的数据工程师。

![](https://clickhouse.com/uploads/nov2026_nl_image2_774850b63c.png)

Ana 在 Results & Insights 团队工作，支撑着 160 万学习者使用的教育平台。团队用 ClickHouse Managed Postgres 记录作业结果和学习进度，用 ClickHouse Cloud 做分析。

在 Open House 阿姆斯特丹站，Ana [分享了团队从 ClickHouse Cloud 到自托管、再回到托管的历程](https://clickhouse.com/blog/infinitas-learning-clickhouse-managed-postgres)。她解释了缓存未命中如何导致不可预测的查询延迟，以及自托管虽然提升了性能，却也带来了运维与故障恢复的责任。

在与 ClickHouse 支持团队合作的过程中，他们在采用分布式缓存之前先优化了查询与表设置。在负载测试中，P99 查询延迟达到 410 毫秒，达成了 500 毫秒的目标。Ana 还讲到团队现在能用真实数据，在几小时内把一个 dashboard 从概念验证推进到可上生产的状态。

➡️ [在 LinkedIn 上与 Ana 建立联系](https://www.linkedin.com/in/ana-lacruz-69140b53/)

## 在 AWS re:Invent 与 Chainsmokers 共赴 House Party {#house_party_with_the_chainsmokers_at_aws_reinvent}

![](https://clickhouse.com/uploads/nov2026_nl_image3_76202da2e6.png)

Chainsmokers 回来了，这是我们第三次在 AWS re:Invent 办 House Party。

12 月 1 日星期二，欢迎来拉斯维加斯的 Intrigue Nightclub，在一天的会议之后一起听音乐、喝一杯。

➡️ [申请门票](https://clickhouse.com/houseparty/reinvent)

## 26.10 版本 {#2610_release}

![ClickHouse 26.10 版本](https://clickhouse.com/uploads/nov2026_nl_image4_50df69511a.png)

ClickHouse 26.10 引入了函数组合（function composition）让 SQL 更可读，支持带任意条件的 `JOIN`，以及直接导入导出 SQLite 文件。

按多个 `LowCardinality` 列分组的查询变快了，大的 `IN` 子查询现在可以落盘到磁盘以降低内存占用。此外还有一个实验性的列缓存，可以跨查询复用已解码的列数据，避免重复的解压与反序列化。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-10)

> 💡 **译注**：`IN` 子查询落盘和列缓存这两项，指向的是同一个现实约束：分析查询的内存峰值往往不在扫描阶段，而在「先把子查询结果物化成一张临时表」和「反复解码同一列」这两件事上。大 `IN` 列表本质是一张哈希集合，几十万到几百万个值是常见量级，全放内存会把并发度压到很低；允许 spill 之后，代价从「可能 OOM 整个查询」变成「多一点磁盘 I/O」。列缓存则相反，解决的是重复劳动：同一列在多个查询里被重复读、重复解压，缓存命中后省下的是 CPU 而不是内存。

## 我们有史以来最大的一次扩张 {#our_largest_expansion_yet}

![ClickHouse 有史以来最大的扩张](https://clickhouse.com/uploads/nov2026_nl_image5_443c66acfc.jpg)

我们最近这次平台发布横跨事务、可观测性、安全和 AI 工程。

Managed Postgres 现已在 AWS 上正式 GA，Xata 的分支、克隆与 scale-to-zero 能力计划集成进来。

ClickHouse Observability 进入公测，用于调查日志、指标、trace 和会话数据。

最后，ClickHouse Security 以私有预览形式上线，提供 AI 辅助的威胁调查；同时开源的 Langfuse AI Gateway 进入公测，帮团队追踪模型用量与成本。

➡️ [阅读发布公告](https://clickhouse.com/blog/announcing-clickhouse-platform-largest-expansion)

## Postgres 月度汇总 {#postgres_round_up}

![Postgres 月度汇总](https://clickhouse.com/uploads/nov2026_nl_image6_b7c14eabca.jpg)

本月带来了 Managed Postgres 的 GA 与 Xata 收购，还有动手做的复制测试、故障切换工程、查询诊断，以及来自客户迁移的经验。

➡️ [报名 11 月 23 日的线上研讨会了解更多！](https://clickhouse.com/company/events/202611-AMER-Webinar-Postgres-Vision-ClickHouse)

* Sai Srirampur [宣布 Managed Postgres 在 AWS 正式 GA，以及收购 Xata](https://clickhouse.com/blog/managed-postgres-ga-xata-acquisition)，Xata 的分支、克隆与 serverless 能力计划集成进该服务。
* Hidehiko ASAHI [分享了一个月 WalShadow 测试的结果](https://clickhouse.com/blog/a-month-with-walshadow-clickhouse-managed-postgres)：在他的私有预览负载里测得复制延迟中位数约 0.4 秒，并验证了正确性、故障恢复与物化视图行为。
* Furkan Sahin [解释了 fencing 如何防止在故障切换期间两个 Postgres 服务器同时充当主库](https://clickhouse.com/blog/fencing-a-postgres-primary-that-might-still-be-alive)，以及各云上的实现差异。
* Lionel Palacin 与 Gülçin Yıldırım Jelínek [主张先验证更快的 Postgres，再去加本地数据同步](https://clickhouse.com/blog/does-your-application-need-local-data-or-faster-postgres)，尤其是在 AI agent 不断改变所需数据的场景下。
* Al Brown [过了一遍 clickhousectl v0.5.0](https://clickhouse.com/blog/clickhousectl-v0-5-0)，它把 Managed Postgres 的指标、日志和只读 SQL 带进了终端。
* Amog Iska [预告了更多 Managed Postgres 通知](https://clickhouse.com/blog/expanding-customer-notifications-managed-postgres)，覆盖非活跃复制槽、switchover、failover、长事务和连接数上限。
* Sawyer Bateman [解释了 Shipsidekick 为什么从 Neon 迁到 ClickHouse Managed Postgres](https://clickhouse.com/blog/shipsidekick-neon-to-clickhouse-managed-postgres)。他的团队在数小时内复制了 500 GB，查询约快 10 倍。
* Amog Iska 还[在 Query Insights 里引入了 Postgres 等待事件](https://clickhouse.com/blog/postgres-wait-events-query-insights)，带有等待分类、阻塞会话数与锁等待时长，用来解释慢查询。

## 为什么 ClickHouse Cloud 在实时分析上胜出 {#why_clickhouse_cloud_wins_at_real_time_analytics}

![为什么 ClickHouse Cloud 在实时分析上胜出](https://clickhouse.com/uploads/nov2026_nl_image7_0ed2f8431a.jpg)

Tom Schreiber 与 Lionel Palacin 用一篇带图的架构导览为 CostBench 系列收官，讲的是 ClickHouse Cloud 背后的架构。

他们展示了摄入期间的排序与预聚合如何减少查询工作量，以及并行执行如何把剩下的工作摊到多台机器和多个 CPU 核上。两位作者还解释了 ClickHouse Cloud 如何让团队分别扩缩容摄入与查询，从而让每种负载都拿到它需要的资源。

在整篇博文里，他们还分享了这套架构在实际案例中的样子：Appcues 更快的数据准备、Buildkite 的实时决策，以及 Artemis 由 AI 驱动的安全调查。

➡️ [阅读博客文章](https://clickhouse.com/blog/why-clickhouse-cloud-wins-at-real-time-analytics)

## JSONBench 回归，ClickHouse 依然领先 {#jsonbench_is_back_and_clickhouse_still_leads}

![JSONBench 回归，ClickHouse 依然领先](https://clickhouse.com/uploads/nov2026_nl_image8_7697190eb7.png)

[JSONBench](https://benchmark.clickhouse.com/json/) 是一个开源基准，用来比较不同数据库在大型嵌套 JSON 文档数据集上的查询性能。它覆盖的数据库引擎从五个增加到 27 个，在已公布的十亿文档级对比中 ClickHouse 领先。

Tom Schreiber 与 Mark Needham 过了一遍结果，其中一次针对嵌套 Bluesky 事件的冷启动聚合在 ClickHouse 里耗时 661 毫秒，在基准给出的配置下 MongoDB 用了超过 32 分钟。他们还解释了 ClickHouse JSON 类型近期的改进，以及如何复现这个基准。

➡️ [阅读博客文章](https://clickhouse.com/blog/jsonbench-is-back-clickhouse-still-leads)

## 认识 GroeneAI：ClickHouse 的自主贡献者 {#meet_groeneai_our_autonomous_contributor_to_clickhouse}

![认识 GroeneAI：ClickHouse 的自主贡献者](https://clickhouse.com/uploads/nov2026_nl_image9_483e68c9e2.jpg)

James Cunningham、Artem Brustovetskii 和 Alex Soffronow Pagonidis 介绍了 GroeneAI：一个自主贡献者，它能调查失败、编写并测试修复，并一路跟着 pull request 走完 CI 与人工审查。

它构建在开源的 Nerve runtime 之上，用持久记忆让工作跨会话延续，并从维护者的反馈中学习。到 10 月 25 日，它已贡献超过 3100 个合入的 pull request，由 ClickHouse 维护者决定哪些变更被合入。

➡️ [阅读博客文章](https://clickhouse.com/blog/meet-groeneai-our-autonomous-contributor-to-clickhouse)

## 介绍 Loom：跟得上代码变化的 agent 记忆 {#introducing_loom_agent_memory_that_keeps_up_with_your_code}

![介绍 Loom：跟得上代码变化的 agent 记忆](https://clickhouse.com/uploads/nov2026_nl_image10_9b31423edf.jpg)

James Cunningham 与 Lareb Zafar 介绍了 Loom：一个构建在 ClickHouse 之上的开源记忆与代码检索系统。它让编码 agent 跨会话、跨团队共享发现，从而能在早先的调查之上继续推进。

Loom 记录每条记忆的来源、跟踪代码重命名，并在底层代码发生变化时标记可能已经过期的笔记。在作者针对 ClickHouse 代码库问题所做的基准里，Loom 在提升答案质量的同时降低了单问题的平均成本。

➡️ [阅读博客文章](https://clickhouse.com/blog/introducing-loom-agent-memory-that-keeps-up-with-your-code)

## 快讯 {#quick-reads}

* Nicole Mitich 讲解了[如何用 Striim 把 Oracle 的变更流式写入 ClickHouse](https://medium.com/striim/streaming-oracle-cdc-into-clickhouse-with-striim-c242f86fe052)，涵盖 MergeTree 引擎选型、故障恢复与吞吐调优。
* Patrick Salsbury 展示了 [ClickHouse 的 LTTB 函数如何通过对数据降采样来加速大规模时序图表](https://medium.com/@p.r.salsbury/visualizing-large-scale-time-series-data-with-clickhouse-and-lttb-88635e100c05)，也包括「图更快」与「细节丢失」之间的取舍。
* Innovafour 介绍了[如何把每个事件的存储从约 48 字节降到 13 字节](https://medium.com/@innovafoursas/from-48-to-13-bytes-per-event-shrinking-a-product-analytics-stack-to-fit-a-2-gb-server-cb579539a1f3)：靠 schema、压缩和摄入方式的改动，把整套分析栈塞进一台 2 GB 内存的服务器。
* Frank Pacione 分享了[用 ClickHouse 和 AI agent 构建汽车搜索引擎的经验](https://medium.com/@fpacione/building-an-enthusiast-car-search-engine-with-provenance-using-ai-agents-227026b34e4d)，其中包括修正 agent 生成的 JSON 查询之后，他每天的 ClickHouse 成本下降了 30% 到 50%。
* Jitin Bahri 描述了 [Zoop 如何把 API 计费与分析从 BigQuery 迁到 ClickHouse](https://medium.com/zoop-engineering/clickhouse-at-zoop-billing-and-analytics-without-a-per-query-bill)，用 Postgres CDC 和物化视图让用量统计保持最新、成本更可预测。
* Andrew Fleming 与 Abed Habli 展示了[他们如何为斯德哥尔摩的 AI Builders meetup 在 ClickHouse 上搭建 Metabase 数据应用](https://www.metabase.com/blog/data-apps-world-tour)，其中包括一个每秒对 6000 万行遥测数据发起大量查询的 F1 比赛回放。

## 活动 {#events}

### 全球线上活动

* [Langfuse Workshop](https://luma.com/qi4abwvx) - 混合形式：奥斯汀现场 + Zoom - 2026 年 11 月 19 日
* [ClickHouse Managed Postgres: The Vision Comes Together](https://clickhouse.com/company/events/202611-AMER-Webinar-Postgres-Vision-ClickHouse) - 2026 年 11 月 23 日
* [v26.11 Community Call](https://clickhouse.com/company/events/v26-11-community-release-call) - 2026 年 11 月 24 日
* [How ClickHouse's security team uses ClickHouse Security](https://clickhouse.com/company/events/202612-AMER-Webinar-ClickHouse-Security) - 2026 年 12 月 3 日
* [ClickHouse for Starters「AI時代のデータプラットフォームとは」](https://clickhouse.com/ja/company/events/202612-APJ-Webinar-Japan-ClickHouseForStarters) - 日语（Zoom）- 2026 年 12 月 9 日 12:30–13:00 JST

### 线上培训

* [ClickHouse Observability Fundamentals (EMEA/APJ)](https://clickhouse.com/company/events/202612-EMEA-APJ-Observability-with-ClickStack) - 2026 年 12 月 2 日
* [Fundamentos do ClickHouse](https://luma.com/clickh-7luq) - 葡萄牙语 - 2026 年 12 月 2 日
* [ClickHouse Fundamentals (AMER)](https://clickhouse.com/company/events/202612-AMER-ClickHouse-Fundamentals) - 2026 年 12 月 2 日
* [ClickHouse Observability Fundamentals (AMER)](https://clickhouse.com/company/events/202612-AMER-Observability-with-ClickStack) - 2026 年 12 月 9 日
* [Observabilidad con ClickStack: Nivel 1 (LATAM)](https://luma.com/clickh-w10a) - 西班牙语 - 2026 年 12 月 17 日
* [ClickHouse Fundamentals (APJ/EMEA)](https://clickhouse.com/company/events/202612-APJ-EMEA-ClickHouse-Fundamentals) - 2026 年 12 月 22 日

### AMER 地区活动

* [ClickHouse Meetup — Seattle: Real-Time Analytics in Production](https://luma.com/clickh-0alm) - 西雅图 - 2026 年 11 月 19 日
* [Treinamento presencial de 2 dias em São Paulo: Análise em tempo real com ClickHouse](https://clickhouse.com/company/events/202611-LATAM-Sao-Paulo-Real-time-Analytics-w-ClickHouse) - 圣保罗 - 2026 年 11 月 24–25 日
* [Maxa x ClickHouse: Data Developer Meetup MTL](https://luma.com/4812th4n) - 蒙特利尔 - 2026 年 11 月 26 日
* [AWS re:Invent](https://clickhouse.com/campaigns/aws-reinvent-2026) - 拉斯维加斯 - 2026 年 11 月 30 日–12 月 4 日
* [House Party with The Chainsmokers](https://clickhouse.com/company/events/20261201-houseparty) - 拉斯维加斯 - 2026 年 12 月 1 日
* [45 RPM: Ramp x ClickHouse](https://luma.com/mqv2uyje) - 拉斯维加斯 - 2026 年 12 月 2 日
* [Hell's Software Factory: The Challenges of the AI SDLC](https://luma.com/jbj2va14) - 拉斯维加斯 - 2026 年 12 月 2 日
* [Holiday House](https://clickhouse.com/company/events/202612-AMER-Holiday-House-Dallas) - 德州格雷普韦恩 - 2026 年 12 月 9 日
* [Holiday House](https://clickhouse.com/company/events/2026-12-14-AMER-holiday-house-bayarea) - 湾区 - 2026 年 12 月 10 日
* [Holiday House](https://clickhouse.com/company/events/202612-AMER-Holiday-House-NYC) - 纽约 - 2026 年 12 月 10 日
* [Capacitación presencial en Bogotá: Observabilidad con ClickStack](https://clickhouse.com/company/events/202612-LATAM-Bogota-Observability-with-ClickStack) - 波哥大 - 2026 年 12 月 15 日
* [Holiday House](https://clickhouse.com/company/events/202612-AMER-Holiday-House-Salt-Lake-City) - 盐湖城 - 2026 年 12 月 17 日

### EMEA 地区活动

* [Search Week After Party: Pub Quiz by Qdrant with ClickHouse](https://luma.com/londonsearchweek_2026) - 伦敦 - 2026 年 11 月 24 日
* [Langfuse Hands-On Workshop: From AI Agent Observability to Evaluation & Continuous Improvement](https://clickhouse.com/company/events/202611-EMEA-AIAgent-Observability-Evaluation-Continuous-Improvement) - 迪拜 - 2026 年 11 月 25 日
* [Datos rápidos, agentes inteligentes: desayuno con ClickHouse](https://clickhouse.com/company/events/202611-EMEA-SPIGT-Spain-Fast-Data-Smart-Agents-Breakfast-with-ClickHouse) - 西班牙马德里 - 2026 年 11 月 25 日
* [Data TLV](https://datatlv.com/Home.html) - 特拉维夫 - 2026 年 11 月 26 日
* [Daytona AI Builders](https://luma.com/ai-builders-paris-nov) - 巴黎 - 2026 年 11 月 26 日
* [Scaling Data Systems with ClickHouse Cyprus Meetup](https://luma.com/clickh-hs3o) - 利马索尔 - 2026 年 11 月 26 日
* [Data TLV](https://datatlv.com/Home.html) - 以色列里雄莱锡安 - 2026 年 11 月 26 日
* [ClickHouse Hands-on TLV](https://luma.com/xp2h8odw) - 以色列特拉维夫 - 2026 年 11 月 30 日
* [AdoptAI](https://adoptai.artefact.com/) - 法国巴黎 - 2026 年 12 月 3–4 日
* [AI Builders and Databases Munich](https://luma.com/clickh-rsxf) - 慕尼黑 - 2026 年 12 月 3 日
* [Ahead of Time: A Hackathon by Mistral and ClickHouse](https://luma.com/clickh-mistral-hack-paris) - 巴黎 - 2026 年 12 月 5 日
* [GITEX](https://www.gitex.com/) - 迪拜 - 2026 年 12 月 8–11 日
* [Microsoft Frontier Tour](https://frontiertour.microsoft.com/flow/microsoft/utrecht27/citylanding/page/cityhome) - 乌得勒支 - 2026 年 12 月 10 日
* [AI Tinkerers Milan - December 10 Demo Night](https://milan.aitinkerers.org/p/ai-tinkerers-milan-december-10-demo-night) - 米兰 - 2026 年 12 月 10 日
* [kickoff(): hack, demo, play FC27 at Fulham's Craven Cottage](https://luma.com/clickh-gqb5) - 伦敦 - 2026 年 12 月 17 日

### APAC 与日本地区活动

* [ClickHouse x OliveYoung x NxtCloud Seoul Meetup](https://luma.com/clickh-gb3i) - 首尔 - 2026 年 11 月 25 日
* [See What Your Agent Did: Trace it. Debug it. Ship it.](https://luma.com/clickh-k5ti) - 新加坡 - 2026 年 11 月 26 日
* [The Agentic Data Stack](https://clickhouse.com/company/events/202611-APJ-Bengaluru-The-Agentic-Data-Stack) - 班加罗尔 - 2026 年 11 月 26 日
* [Braze x ClickHouse: Real-Time Analytics and AI-Driven Customer Engagement](https://globalevents.braze.com/clickhouse-braze-261127/) - 东京 - 2026 年 11 月 27 日
* [Logs, metrics and traces at scale, without the bill shock](https://clickhouse.com/company/events/202612-APJ-Melbourne-Logs-Metrics-Traces-at-Scale) - 墨尔本 - 2026 年 12 月 8 日
* [Logs, metrics and traces at scale, without the bill shock](https://clickhouse.com/company/events/202612-APJ-Sydney-Logs-Metrics-Traces-at-Scale) - 悉尼 - 2026 年 12 月 9 日
* [Logs, metrics and traces at scale, without the bill shock](https://clickhouse.com/company/events/202612-APJ-Bengaluru-Logs-Metrics-Traces-at-Scale) - 班加罗尔 - 2026 年 12 月 10 日
* [Melbourne Data Night with ClickHouse and ThoughtSpot](https://luma.com/clickh-x6bl) - 墨尔本 - 2026 年 12 月 15 日

➡️ [浏览全部 ClickHouse 活动](https://clickhouse.com/company/events) · [在 Luma 上关注 ClickHouse 日历](https://luma.com/clickhouse-events)

## 今天就开始上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3120-get-started-today-sign-up&utm_blogctaid=3120)

## 总结

- **一次发布覆盖四条产品线，说明 ClickHouse 的边界在从「分析」往「数据平台」移**：Managed Postgres 承接事务、Observability 承接遥测、Security 承接威胁调查、Langfuse AI Gateway 承接模型用量。是否值得跟进，取决于你本来是否在拼多个系统。
- **26.10 的四个改动各治一种查询病**：函数组合治可读性、任意条件 `JOIN` 治表达力不足、大 `IN` 落盘治内存峰值、列缓存治重复解码。前两项影响写法，后两项影响稳定性与成本。
- **CostBench 收官篇的价值是「给出机制而不是只给数字」**：插入时排序与预聚合、并行执行、摄入与查询独立扩缩容——这三点能解释前面所有倍数，也能提示你在自建部署里该优化哪一段。
- **JSONBench 从 5 个引擎扩到 27 个，让结论更可信**：661 毫秒对 32 分钟这个对比需要在「相同配置、十亿文档」的前提下看，换配置换数据形状结论会变；但它至少说明专用列存对嵌套 JSON 的处理路径与通用文档库完全不同。
- **GroeneAI 的 3100 个 PR 不等于 3100 个功能**：它的定位是「调查失败、写修复、跟流程」，最终合入与否仍由维护者判断。真正可迁移的经验是持久记忆与团队流程的配合，而不是合入数量。
- **Shipsidekick 与 Infinitas Learning 两个案例都在讲同一件事**：迁移的瓶颈往往不在数据库本身，而在延迟可预测性（缓存未命中、P99 目标）与运维负担（自托管还是要恢复能力）。

一句话概括：11 月的重点是版图扩张与 26.10 的内存/写法改进，而 JSONBench 的回归与 CostBench 的收官，正好给「为什么快」提供了可复现的证据链。
