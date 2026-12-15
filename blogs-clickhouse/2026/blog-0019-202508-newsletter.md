# 2025 年 8 月简报

> 原文标题：August 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202508-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- 25.7 版本的核心是轻量级 SQL `UPDATE` / `DELETE`：借助 Anton Popov 的 patch-part 机制，比原先快最多 **1000 倍**。
- 同一版本还有 AI SQL 生成（输入 `??` 后用自然语言提问）、Amos Bird 让 `count()` 聚合快 **20–30%** 的免内存分配优化，以及 JOIN 再提速最多 **1.8 倍**。
- 社区之星是 SWAT Mobility CTO Gene Makarov：他用一个中间 Golang 服务直接从 ClickHouse 生成 MVT 矢量瓦片，供 MapboxGL / MapLibre 渲染。
- Gemini 2.5 Pro 与 Claude Opus 的 SQL 对决赛：两者在 Danny's Diner 题目上准确率都接近满分，都能从自然语言经 MCP 生成复杂 SQL。
- 一位开发者放弃 Python + PostgreSQL 栈：仅 5000 万行就要 4 秒，换 ClickHouse 后以约 **8600 万行/秒** 扫描 4 亿行，让十亿行级亚秒分析成为可能。
- 官方博客同步放出「如何为列存实现快速 UPDATE」三部曲第一篇，讲清 `ReplacingMergeTree` / `CoalescingMergeTree` / `CollapsingMergeTree` 三条「把更新当插入」的路线。

## 导读

这是 ClickHouse 2025 年 8 月的月度简报。本期的技术主线是「更新」与「聚合」两件事被同时提速：25.7 用 patch-part 把行级 `UPDATE` / `DELETE` 做成轻量操作，官方博客则解释了列存为什么天生不擅长原地改行、以及三种专用引擎如何把它转成写入问题。另外几条内容覆盖 AI 生态——从 `??` 触发的自然语言 SQL 生成，到 Gemini 与 Claude 在 SQL 题上的表现对比，再到用 ClickStack 给 LibreChat 做 LLM 可观测性。读完你能分清哪些是版本能力、哪些是社区实践。

---

你好，欢迎阅读 2025 年 8 月的 ClickHouse 简报！

本月内容有 ClickHouse 25.7 引入的轻量更新、用 ClickStack 给 LibreChat 做 LLM 可观测性、Gemini 与 Claude 的 SQL 对决，还有更多！

## 本月社区之星：Gene Makarov  {#featured-community-member}

本月的社区之星是 SWOT Mobility 的 CTO Gene Makarov。

![本月社区之星](https://clickhouse.com/uploads/0_august_d79f4f633d.png)

作为 SWAT Mobility 的 CTO，他带领数据科学团队为需求响应式公共交通系统开发算法，处理实时 GPS 数据、交通分析与物流优化，服务数百万通勤者。

Gene 是 ClickHouse 的长期用户，差不多十年前它刚开源时就开始用了！最近他解决了一个很有意思的挑战：[直接从 ClickHouse 渲染矢量瓦片，供 MapboxGL、MapLibre 等地图引擎使用](https://www.linkedin.com/posts/gene-makarov-18aa9511_clickhouse-is-quite-powerful-database-which-activity-7334866878877548544-bANc?utm_source=share&utm_medium=member_desktop&rcm=ACoAAACI6V4B_x0ZnBa8U3AkVEmxmQ7-T2kWckI)。

在 Alexey Milovidov 的 bitmap 瓦片示例基础上，Gene 用一台中间 Golang 服务生成 MVT 格式瓦片，做出了一个优雅的方案。他这个周末实验说明：ClickHouse 能高效地为数亿个地理点提供实时地图应用所需的查询服务。

➡️ [在 LinkedIn 上关注 Gene](https://www.linkedin.com/in/gene-makarov-18aa9511/)

## 近期活动  {#upcoming-events}

### 全球活动

* [v25.8 社区电话会议](https://clickhouse.com/company/events/v25-8-community-release-call) — 8 月 28 日

### 线上培训

* [用 ClickStack 做规模化可观测性（线上）](https://clickhouse.com/company/events/202509-emea-clickstack-deep-dive-part1) — 8 月 27 日
* [ClickHouse 查询优化（线上）](https://clickhouse.com/company/events/202508-apj-query-optimization) — 8 月 27 日
* [ClickHouse 深度剖析 第一部分](https://clickhouse.com/company/events/202509-amer-clickhouse-deep-dive-part1) — 9 月 3 日
* [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202509-emea-query-optimization) — 9 月 11 日
* [ClickHouse 深度剖析 第一部分](https://clickhouse.com/company/events/202509-emea-clickhouse-deep-dive-part1) — 9 月 24 日

### 美洲活动

* [San Francisco ClickHouse Meetup](https://clickhouse.com/company/events/202509-amer-SF-meetup) — 8 月 26 日
* [Menlo Park 线下培训 — 用 ClickStack 做规模化可观测性：日志、指标、链路与 RUM on ClickHouse](https://clickhouse.com/company/events/20250827-in-person-SanFrancisco-Observability-at-Scale-ClickStack) — 8 月 27 日
* [San Francisco 线下培训 — 用 ClickStack 做规模化可观测性：日志、指标、链路与 RUM on ClickHouse](https://clickhouse.com/company/events/20250828-in-person-SanFrancisco-Observability-at-Scale-ClickStack) — 8 月 28 日
* [Toronto ClickHouse Meetup](https://clickhouse.com/company/events/202509-namer-tor-meetup) — 9 月 3 日
* [Raleigh ClickHouse Meetup](https://clickhouse.com/company/events/202509-amer-ra-meetup) — 9 月 4 日
* [AWS Summit Toronto](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-Toronto) — 9 月 4 日
* [ClickHouse 深度剖析培训 — 多伦多](https://clickhouse.com/company/events/202509-in-person-clickhouse-deep-dive) — 9 月 5 日
* [New York ClickHouse + Docker Meetup](https://clickhouse.com/company/events/202509-amer-NY-meetup) — 9 月 8 日
* [AWS Summit Los Angeles](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-LosAngeles) — 9 月 17 日
* ClickHouse 深度剖析 第一部分 — 线下培训（纽约）— 10 月 7 日

### 欧洲、中东与非洲活动

* [Tech BBQ Copenhagen](https://techbbq.dk/) — 8 月 27-28 日
* [ClickHouse Meetup in Tel Aviv](https://clickhouse.com/company/events/202509-EMEA-TelAviv-meetup) — 9 月 9 日
* [AWS Summit Zurich](https://aws.amazon.com/events/summits/zurich/) — 9 月 11 日
* [HayaData Tel Aviv](https://www.haya-data.com/)，9 月 16 日
* [ClickHouse Meetup in Dubai](https://clickhouse.com/company/events/202509-EMEA-Dubai-meetup) — 9 月 16 日
* [圆桌论坛：「实时数据与 AI：在 AWS 与 ClickHouse 上的最佳实践」](https://clickhouse.com/company/events/202509-EMEA-Dubai-RoundTable) — 9 月 17 日
* [BigData London](https://www.bigdataldn.com/) — 9 月 24-25 日
* [PyData Amsterdam](https://amsterdam.pydata.org/) — 9 月 24-25 日
* [AWS Cloud Day Riyadh](https://aws.amazon.com/events/cloud-days/)，9 月 29 日
* [ClickHouse Meetup in Madrid](https://clickhouse.com/company/events/202509-EMEA-Madrid-meetup) — 9 月 30 日
* [ClickHouse Meetup in Barcelona](https://clickhouse.com/company/events/202510-EMEA-Barcelona-meetup) — 10 月 1 日
* [气候科技中的 AI 圆桌 — 阿姆斯特丹 C 级高管聚会](https://clickhouse.com/company/events/AI-ClimateTechPanel-Amsterdam) — 10 月 7 日
* [ClickHouse Meetup in Zürich](https://clickhouse.com/company/events/202510-EMEA-Zurich-meetup) — 10 月 9 日
* [ClickHouse Meetup in London](https://clickhouse.com/company/events/202510-EMEA-London-meetup) — 10 月 15 日
* [Amsterdam 用户大会](https://clickhouse.com/company/events/202510-amsterdam-open-house) — 10 月 27 日
* [ClickHouse 深度剖析 第一部分线下培训](https://clickhouse.com/company/events/202510-in-person-clickhouse-deep-dive-part-1)（阿姆斯特丹）— 10 月 28 日
* ClickHouse Meetup in Cyprus — 11 月 20 日

### 亚太活动

* [中国数据库技术大会](https://dtcc.it168.com/) — 8 月 21 日
* [AWS Community Day Pune](https://clickhouse.com/company/events/202508-APJ-Pune-AWSCommunityDayPune) — 8 月 23 日
* [Delhi/Gurgaon 迁移到 ClickHouse 工作坊（线下）](https://clickhouse.com/company/events/202509-apj-Gurgaon-inperson-migration-to-clickhouse) — 9 月 4 日
* [CloudCon Sydney](https://clickhouse.com/company/events/202509-APJ-Sydney-CloudCon) — 9 月 9-10 日
* [Asia Data Analytics Conference Vietnam](https://vdac.vn/pages/vietnam-11-september-2025) — 9 月 11 日
* [AWS Community Day Vadodara](https://communityday.awsugvad.in/) — 9 月 13 日
* [AWS Startup Dev Day Sydney](https://aws.amazon.com/startups/events/aws-startup-dev-day-sydney-2025) — 9 月 18 日
* [Data & AI Summit Singapore](https://forefrontevents.co/event/data-ai-summit-singapore-2025/) — 9 月 24 日
* [Sydney Open House 用户大会](https://clickhouse.com/openhouse/sydney) — 10 月 2 日
* [Bangalore Open House 用户大会](https://clickhouse.com/openhouse/bangalore) — 10 月 7 日

## 25.7 版本  {#release}

![25.7 版本](https://clickhouse.com/uploads/1_august_2dc99aa221.png)

在 ClickHouse 25.7 中，我们交付了轻量级 SQL `UPDATE` 与 `DELETE` 操作，借助 Anton Popov 全新的 patch-part 机制，速度提升最多可达 1000 倍。

我们还加入了 Kaushik Iska 的 [AI 驱动的 SQL 生成](https://clickhouse.com/docs/use-cases/AI/ai-powered-sql-generation)（只要输入 `??` 然后用自然语言提问！）；Amos Bird 一项巧妙的优化让 `count()` 聚合快了 20–30%（做法是跳过内存分配）；以及 Nikita Taranov 持续的 JOIN 改进，最高带来 1.8 倍加速。

➡️ [阅读版本发布博客](https://clickhouse.com/blog/clickhouse-release-25-07)

> 💡 **译注**：`count()` 之所以能靠「不分配内存」提速，是因为这类聚合在 ClickHouse 里本来只需要维护一个累加状态。如果每处理一批数据都为聚合状态重新申请、初始化缓冲区，开销就落在分配器上而不是计算上；把状态复用起来、省掉分配路径，20–30% 的提升就来自这里——优化的是「不该做的工作」，不是把计算本身变快。

## 用 Gemini 和 Claude 做 SQL 分析：一场对决  {#using-gemini-and-claude-for-sql-analytics-a-bake-off}

![SQL 对决](https://clickhouse.com/uploads/2_august_2088af27a6.png)

Benjamin Wootton 用 Danny's Diner 的 SQL 题目，对 Claude Opus 与 Gemini 2.5 Pro 的 ClickHouse SQL 分析能力做了基准测试。两个 LLM 准确率都接近满分，都能通过 [MCP（Model Context Protocol）](https://clickhouse.com/docs/use-cases/AI/MCP)标准，从纯英文提示生成复杂的 SQL 查询。至于哪个模型解题更快，就得去读博客了！

➡️ [阅读博客文章](https://benjaminwootton.com/insights/clickhouse-gemini-claude)

## 我们如何为 ClickHouse 列存实现快速 UPDATE  {#how-we-built-fast-updates-for-the-clickhouse-column-store}

![快速 UPDATE](https://clickhouse.com/uploads/3_august_0e430e119d.png)


在 Tom Schreiber 关于 ClickHouse 更新的深度剖析第一篇里，他解释了 ClickHouse 如何解决行级更新的性能难题：把更新当成插入来处理，靠 `ReplacingMergeTree`、`CoalescingMergeTree`、`CollapsingMergeTree` 这类专用引擎，借用 ClickHouse 的插入吞吐和后台 merge 流程。

➡️ [阅读博客文章](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)

## 为高性能 dashboard 分析做到约 8600 万行/秒  {#querying-86-million-rows-s-for-high-performance-dashboard-analytics}

![8600 万行每秒](https://clickhouse.com/uploads/4_august_cf0cf3f366.png)

Edouard Kombo 分享了自己如何放弃最初的 Python + PostgreSQL 栈：仅仅 5000 万行就要 4 秒的查询时间。他发现 ClickHouse 的列式存储与向量化执行可以以约 8600 万行/秒的速度扫描 4 亿行——这让十亿行级的亚秒分析成为可能。

➡️ [阅读博客文章](https://edouard-kombo.medium.com/querying-billions-of-data-in-seconds-with-go-clickhouse-svelte-5157e9cb5232)

## 用 ClickStack、OpenTelemetry 与 MCP 做 LLM 可观测性  {#llm-observability-with-clickstack-opentelemetry-and-mcp}

![LLM 可观测性](https://clickhouse.com/uploads/5_august_71915d3759.png)

Dale McDiarmid 和 Lionel Palacin 演示了如何用 ClickStack——我们的开源可观测性栈——构建完整的 LLM 可观测性，并把 LibreChat 接上仪表：LibreChat 是一个支持 MCP 的 AI 聊天平台。

➡️ [阅读博客文章](https://clickhouse.com/blog/llm-observability-clickstack-mcp)

## 快速阅读  {#quick-reads}

* Mohamed Hussain S 探讨了[用 Python 生成 Parquet 文件、再用 Go 加载进 ClickHouse](https://dev.to/mohhddhassan/from-python-to-clickhouse-parquet-etl-with-go-lm1)。
* Mohamed Hussain S 还[分享了他关于「怎么写出更好的 ClickHouse 查询」的一些教训](https://medium.com/@mohhddhassan/my-first-clickhouse-query-mistakes-and-what-they-taught-me-acd7fbee4773)。
* Divyanshu Raj [深入 `AggregatingMergeTree` 表引擎](https://www.glassflow.dev/blog/aggregatingmergetree-clickhouse)，讲清它如何工作、擅长什么，以及和 `ReplacingMergeTree` 等引擎相比如何。
* Bayu Setiawan 搭建了一套 [medallion 架构](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)，[用的是 Kafka、Debezium、Flink、Airflow、ClickHouse 与 MinIO](https://towardsdev.com/building-a-scalable-real-time-etl-pipeline-with-kafka-debezium-flink-airflow-minio-and-b5a85ae28a02)。
* Alireza Mousavizade 解释了如何构建一条[实时会话分析管道](https://medium.com/@alireza.mousavizade/real-time-user-behavior-analytics-at-scale-with-kafka-and-clickhouse-cf3107a30728)，面向高吞吐、高韧性与更优查询性能设计，能把原始事件流变成可交互的实时 dashboard。

## 总结

- **25.7 把「更新」从重操作变成了常规操作**：patch-part 让 `UPDATE` / `DELETE` 快最多 1000 倍，这是本月最值得升级的理由；配套的三部曲博客解释了列存为什么必须绕道 merge 引擎。
- **`count()` 的 20–30% 提升来自省掉内存分配**，不涉及算法改动——这类优化的启示是：先分清瓶颈在计算还是在分配/初始化路径。
- **AI 生态已是官方路线的一部分**：SQL 生成直接内建到客户端交互里（`??` 触发），MCP 成为把 LLM 接到 ClickHouse 的标准方式，ClickStack 则负责观测 LLM 自己。
- **两个 LLM 在标准 SQL 题上已接近饱和**：Danny's Diner 这类题目两家都能近乎全对，选型时更该看延迟、上下文处理与集成成本，而不是准确率。
- **迁移案例的判据仍是行数/秒这类硬指标**：8600 万行/秒、4 亿行扫描，比「快很多」这种说法更能支撑扩容决策。
