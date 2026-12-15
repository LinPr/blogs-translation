# ClickHouse 2026 年 2 月通讯

> 原文标题：February 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202602-newsletter
> 发布日期：2026-02-19
> 原文作者：Mark Needham

---

## 核心要点

- ClickHouse 完成 **4 亿美元** D 轮融资，由 Dragoneer Investment Group 领投，同时收购开源 LLM 可观测平台 **Langfuse**（GitHub 超 **2 万** star、每月 **2600 万+** SDK 安装），并推出企业级 **PostgreSQL** 服务。
- **26.1** 是 2026 年首个版本：text index 支持 `sparseGrams` tokenizer、并开始支持 `String`/`FixedString` 数组，`Variant` 类型在所有函数中获得支持，projection 索引有了新语法。
- 官方开源 **Kubernetes Operator** 发布，内置分片与副本能力，用 ClickHouse Keeper 替代独立的 ZooKeeper 做集群协调。
- Koinju 只用 ClickHouse 就搭出一套自愈系统：用 **Refreshable Materialized View** 检测缺失成交、独立校验服务走 REST API 回填、**ReplacingMergeTree** 自动去重，目标是从 Coinbase 采集零丢单。
- Top-N 查询优化的实测收益是 **5–10 倍**加速、处理数据量减少 **10–100 倍**，靠的是 granule 级数据跳过与 min/max 元数据过滤。
- Simon Späti 的数据建模指南核心论点：亚秒级实时分析的性能来自把计算从查询时挪到插入时。

## 导读

这是 ClickHouse 2026 年 2 月的月度通讯，也是这个月信息密度最高的一期——公司层面发生了三件大事（D 轮融资、收购 Langfuse、推出托管 Postgres），产品层面 26.1 发布了 text index 与 `Variant` 的进展，生态层面官方 Kubernetes Operator 上线。除此之外，本期还收了若干篇值得一读的外部文章：Koinju 的零丢单自愈架构、数据建模指南、AI 生成查询的三条护栏、以及用 PeerDB 把 Postgres 和 ClickHouse 拼成统一数据栈的做法。读完你能分清哪些是「现在就能用上的能力」，哪些是「方向性信号」。

---

大家好，欢迎阅读 2026 年 2 月的 ClickHouse 通讯！

本月内容包括：ClickHouse 的 4 亿美元 D 轮融资、官方 Kubernetes Operator 发布、一份数据建模指南、ClickHouse 如何优化 Top-N 查询，还有更多！

## 本月精选社区成员：Ino de Bruijn {#featured-community-member}

本月的精选社区成员是 Ino de Bruijn，Memorial Sloan Kettering 癌症中心癌症数据科学计划（Cancer Data Science Initiative）的数据可视化团队负责人。

![](https://clickhouse.com/uploads/feb2026_nl_image1_a784b3580c.png)

Ino 带领一支工程师团队为癌症研究构建软件工具，对来自 HTAN、Break Through Cancer、AACR GENIE、Gray BRCA Pre-Cancer Atlas 等大型联盟的数据做可视化与分发。

在近 11 年里，他还是 cBioPortal 的核心开发者之一——这是全球最流行的癌症基因组学工具，日活用户超过 3000 人，被引用超过 2.5 万次。

在 12 月的 ClickHouse 纽约 meetup 上，[Ino 分享了他团队的工作](https://clickhouse.com/videos/nymeetupdec82025)：用 ClickHouse、Anthropic 的 Claude 和 LibreChat 为 cBioPortal 构建一个对话式 AI 接口——一套完全开源的方案，让研究人员和临床医生更容易获取癌症研究数据。

➡️ [在 LinkedIn 上与 Ino 建立联系](https://www.linkedin.com/in/inodb/)

## 近期活动 {#upcoming-events}

### 全球线上活动

* [v26.1 Community Call](https://clickhouse.com/company/events/v25-12-community-release-call) - 2 月 26 日
* [CDC ClickPipes: The Fastest Way to Replicate Your Database to ClickHouse](https://clickhouse.com/company/events/202602-APJ-Webinar-CDC-ClickPipes) - 2 月 26 日
* [Under-the-Hood: ClickHouse Incremental Materialized Views and Dictionaries](https://clickhouse.com/company/events/202602-EMEA-Webinar-Materialized-Views) - 3 月 4 日

### 线上培训

* [ClickHouse Query Optimization Workshop](https://clickhouse.com/company/events/202602-amer-emea-query-optimization) - 2 月 19 日
* chDB: Data Analytics with ClickHouse and Python - 3 月 18 日
* [Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202603-AMER-Real-time-Analytics-w-ClickHouse) - 3 月 5 日

**数据仓库**

* [Data Warehousing with ClickHouse: Level 2](https://clickhouse.com/company/events/202602-AMER-data-warehousing-Level2) - 2 月 25 日
* Data Warehousing with ClickHouse: Level 1 - 3 月 3 日
* [Data Warehousing with ClickHouse: Level 2](https://clickhouse.com/company/events/202603-APJ-data-warehousing-Level2) - 3 月 4 日
* Data Warehousing with ClickHouse: Level 3 - 3 月 5 日

### AMER 地区活动

* [Toronto Meetup](https://www.meetup.com/clickhouse-toronto-user-group/events/312881151/?slug=clickhouse-toronto-user-group&eventId=310164482&isFirstPublish=true) - 2 月 19 日
* [Seattle Meetup](https://luma.com/jsctpwoa) - 2 月 26 日
* [LA Meetup](https://luma.com/wbkqmaqk) - 3 月 6 日
* Atlanta 线下培训：Real-time Analytics with ClickHouse - 3 月 5 日

### EMEA 地区活动

* [ClickHouse Meetup in Tbilisi Georgia](https://www.meetup.com/clickhouse-georgia-meetup-group/events/312852206/) - 2 月 24 日

### APAC 地区活动

* [ClickHouse Melbourne Meetup](https://clickhouse.com/company/events/202602-APJ-Melbourne-Meetup) - 2 月 24 日
* [Dink & Data: Executive Pickleball Social, Singapore](https://clickhouse.com/company/events/202602-APJ-Singapore-DinkDataHappyHour) - 2 月 25 日
* [Webinar: CDC ClickPipes: The Fastest Way to Replicate Your Database to ClickHouse](https://clickhouse.com/company/events/202602-APJ-Webinar-CDC-ClickPipes) - 2 月 26 日
* [ClickHouse + GDG + Deutsche Bank Bangalore Meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/313325219/) - 2 月 28 日
* [ClickHouse Tokyo Meetup - LibreChat Night](https://www.meetup.com/clickhouse-tokyo-user-group/events/313275265/) - 3 月 9 日
* [Data Streaming World Melbourne](https://clickhouse.com/company/events/202603-APJ-3PC-Melbourne-DataStreamingWorld) - 3 月 5 日
* [Hackomania Singapore](https://hackomania.geekshacking.com/) - 3 月 7–8 日
* [PGConf India](https://pgconf.in/conferences/pgconfin2026) - 3 月 11–13 日
* [AWS Unicorn Day 2026 Seoul](https://clickhouse.com/company/events/202603-APJ-3PC-Seoul-AWSUnicornDay) - 3 月 17 日
* [Python Asia 2026](https://2026.pythonasia.org/) - 3 月 21–23 日

## 26.1 版本 {#release}

![](https://clickhouse.com/uploads/feb2026_nl_image6_adff8e72ed.png)

2026 年的第一个版本为 text index 增加了对 `sparseGrams` tokenizer 的支持，text index 现在也支持 `String` 或 `FixedString` 的数组。

所有函数都支持 `Variant` 数据类型了，projection 索引有了新语法，异步插入与 materialized view 的组合可以做去重，还有更多！

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-01)

> 💡 **译注**：`sparseGrams` 补的是 text index 里一个很具体的缺口。默认的分词器按「词」切分，对中文、日文这类不用空格分词的语言，或者对日志里那种 `req_id=abc123` 的拼接串，切出来的 token 要么太长要么毫无意义，倒排索引基本失效。n-gram 式的子串切分能绕开分词依赖，而 `sparseGrams` 的「sparse」在于只索引一部分 gram、并记录位置信息，用更小的索引体积换回子串匹配能力——这也是为什么它能同时支持数组列：日志里一条记录的多个字段被拆进数组后，仍需在同一套索引结构里检索。

## ClickHouse 完成 4 亿美元 D 轮融资，收购 Langfuse，并推出 Postgres {#series_d}

![](https://clickhouse.com/uploads/feb2026_nl_image7_c50bd14a9f.png)

ClickHouse 完成了 4 亿美元的 D 轮融资，由 Dragoneer Investment Group 领投，Bessemer Venture Partners、GIC、Index Ventures、Khosla Ventures、Lightspeed Venture Partners、T. Rowe Price Associates 和 WCM Investment Management 参与。

与融资公告同时，ClickHouse [收购了 Langfuse](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)——一个开源 LLM 可观测平台，GitHub star 超过 2 万、每月 SDK 安装量超过 2600 万次。此外，ClickHouse 还发布了[企业级 PostgreSQL 服务](https://clickhouse.com/blog/postgres-managed-by-clickhouse)，与其平台集成。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)

## 可证明的完整性：在加密货币交易所成交采集中保证零数据丢失 {#provable_completeness}

![](https://clickhouse.com/uploads/feb2026_nl_image9_6dde790b1e.png)

不可靠的 WebSocket 连接与网络中断，给加密货币行情数据采集的数据质量带来持续挑战。Koinju 是一个为金融专业人士打造的加密平台，每天在数百个市场里摄入数百万笔成交。对他们的客户来说，哪怕只漏掉一笔成交，也会扭曲成交量、盈亏计算、风险敞口和监管报告——因此数据完整性没有商量余地。

在这篇文章里，Koinju 的 CTO Dmitry Prokofyev 描述了一套只用 ClickHouse 的新方案：检测 Coinbase 缺失的成交并自动修复。这套架构组合了 ClickHouse 的三个特性构成自愈系统：用 **Refreshable Materialized View** 做检测，用独立的校验服务通过 REST API 回填，用 **ReplacingMergeTree** 对已修复的缺口自动去重。

➡️ [阅读博客文章](https://koinju.io/blog/provable-completeness-how-we-achieve-zero-data-loss-in-trade-collection-from-crypto-exchanges)

## 推出官方 ClickHouse Kubernetes Operator：规模化的无缝分析 {#kubernetes_operator}

![](https://clickhouse.com/uploads/feb2026_nl_image5_891092f82b.png)

Grisha Pervakov 介绍了 ClickHouse 官方的开源 Kubernetes Operator，用于简化 ClickHouse 集群在 Kubernetes 上的部署与管理。

这个 operator 能快速拉起生产就绪的集群，内置分片与副本能力，同时通过使用 ClickHouse Keeper 做集群协调，省掉了单独安装 ZooKeeper 的需要。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-kubernetes-operator)

> 💡 **译注**：Kubernetes Operator 的价值不在「能用 YAML 建集群」，而在把运维知识编码成控制器逻辑。手工部署一套带分片和副本的 ClickHouse 集群，要处理 Keeper 配置、副本拓扑、schema 在多个分片上的同步、滚动升级时的副本可用性——这些步骤的顺序错了就会丢数据或锁住表。Operator 把这些顺序固化成 reconcile 循环，于是「加一个分片」从一份值班手册变成一个字段的变更。用 ClickHouse Keeper 取代 ZooKeeper 则是顺带的收益：少一个要单独运维、单独备份的有状态组件。

## 让 AI 生成的分析查询不搞垮你的集群 {#ai_generated_analytics}

![](https://clickhouse.com/uploads/feb2026_nl_image4_f4c62f344a.png)

来自 Faster Analytics Fridays 的 Luke 总结了三种护栏模式，用来在不让集群崩掉的前提下安全地放开 AI 生成数据库查询：

1. 使用预先审定的查询模板加参数绑定，而不是直接生成裸 SQL；
2. 只暴露精选过的 materialized view，而不是原始表；
3. 强制查询预算，在查询真正打到数据库之前校验预估的扫描行数与执行时间。

➡️ [阅读博客文章](https://www.newsletter.hypequery.com/p/ai-generated-analytics-without-wrecking-your-cluster)

## ClickHouse 实时分析数据建模指南 {#data_modeling_guide}

![](https://clickhouse.com/uploads/feb2026_nl_image3_0addcbc0a4.png)

Simon Späti 写了一篇面向亚秒级实时分析的 ClickHouse 数据模型设计综合指南，核心观点是：性能来自把计算工作从查询时挪到插入时。

文章覆盖了几条核心原则：用反范式化减少 join、按时间与次要维度分区以便裁剪查询、以及把过滤条件下推到更贴近数据源的谓词下推优化。

➡️ [阅读博客文章](https://www.ssp.sh/blog/practical-data-modeling-clickhouse/)

## PostgreSQL + ClickHouse 作为开源统一数据栈 {#postgres_clickhouse}

![](https://clickhouse.com/uploads/feb2026_nl_image2_90bf827bd5.png)

Lionel Palacin 介绍了一套开源统一数据栈：用 PostgreSQL 承载事务型负载，用 ClickHouse 承载分析型负载。

它用 PeerDB 做近实时的 CDC 复制，用 `pg_clickhouse` 扩展实现透明的查询卸载、不必重写 SQL，从而让团队可以先从 PostgreSQL 起步，等分析性能成为瓶颈时再把 ClickHouse 加进来。

➡️ [阅读博客文章](https://clickhouse.com/blog/postgres-clickhouse-oss)

## 快讯 {#quick-reads}

* Mikhail Zharkov 介绍了[如何用 ClickHouse 为交易系统构建可扩展的价格分布管道](https://mikhail-zharkov.medium.com/price-server-0b4da9d38f29)。
* Abhinaav Ramesh [构建了 Ollama-Local-Serve](https://medium.com/@contactabhinaav/building-a-self-hosted-llm-server-youll-actually-use-dae13111447a)：一个带完整可观测性的自托管 LLM 服务器，用 ClickHouse 做时序分析、用 OpenTelemetry 做埋点、用 FastAPI 做监控 API、再用一个支持流式对话的 React dashboard 收尾。
* Pranav Mehta 讲述了[排查 ClickHouse 连接重试告警的过程](https://medium.com/@pranavmehta94/clickhouse-internals-a-deep-dive-into-clickhouse-distributed-connection-pooling-d9e956b5eb57)：在一套本地部署环境里，这事最初看起来是严重的连接泄漏，结果却是连接池在空闲期后尝试复用陈旧连接时的预期行为。
* Lionel Palacin [重新设计了 ClickPy 的数据管道](https://clickhouse.com/blog/clickpy-2-trillion-rows)。ClickPy 是一个由 ClickHouse 支撑的服务，存放着 2.2 万亿行 Python 包分析数据。数据原先靠定制的批处理脚本摄入，现已迁移到 ClickPipes，并用 ClickHouse 的轻量级 delete 修正历史数据，而不必重建整个数据集。
* Tom Schreiber 解释了 [ClickHouse 如何优化 Top-N 查询](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)：用 granule 级的 min/max 元数据过滤做数据跳过，实现 5–10 倍加速、处理数据量减少 10–100 倍。

## 总结

- **26.1 值得关注的不是版本号而是三处语义扩张**：text index 开始能处理数组列与无空格分词、`Variant` 在所有函数中被支持、projection 索引有了专门语法——三者都在让「同一张表上跑差异很大的查询」变得不必拆表。
- **官方 Kubernetes Operator 补齐的是企业采用的门槛**：在此之前，把 ClickHouse 跑在 K8s 上意味着自己维护一套 StatefulSet 编排与 Keeper 集群，这是很多团队宁愿用托管服务的原因；Operator 把这块变成可复用的组件。
- **Koinju 那套零丢单方案的价值在「三角分工」**：Refreshable Materialized View 负责周期性发现「应该有但没有」的成交，独立校验服务负责用 REST API 把缺的补回来，ReplacingMergeTree 负责让补回来的数据与原数据自然合并——每一步都用现成机制而不是自研状态机。
- **AI 生成查询的三条护栏里，第二条最容易被忽略**：只暴露 materialized view 而不暴露原始表，等于把「能查什么」提前限定住。它比事后检查 SQL 更可靠，因为 LLM 无论怎么编都编不到没有暴露的列。
- **Top-N 的 5–10 倍加速有前提**：收益来自 granule 级 min/max 元数据能有效剪枝，也就是排序列与 Top-N 的排序方向要对得上。如果排序字段与 `ORDER BY` 主键无关，这类跳过帮不上忙。
- **收购 Langfuse 与推出托管 Postgres 是同一个方向的两面**：前者把 LLM 可观测接入 ClickHouse 生态，后者把事务型负载也纳进来，目标都是让 ClickHouse 成为一个「不必再外挂别的库」的统一数据底座。
