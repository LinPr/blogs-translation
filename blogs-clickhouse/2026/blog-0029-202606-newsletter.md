# ClickHouse 2026 年 6 月通讯

> 原文标题：June 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202606-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- 距 ClickHouse 以开源项目发布已整整 **十年**：从 2008 年为一个真实数据问题写的原型，到 **2016 年 6 月 15 日**开源，再到 **2,000+** 贡献者、用户遍布各大洲。
- **26.5** 聚焦 Top-N 查询：把 `ORDER BY … LIMIT` 下推到 JOIN（TPC-H SF100 上快 **20.4 倍**、内存少 **175 倍**），并支持不带 `ORDER BY` 的 `GROUP BY … LIMIT`（快 **11.9 倍**、峰值内存少 **185 倍**）。
- **Jaeger v2.18.0** 原生支持 ClickHouse：单节点基准下写入 **50,000+ span/秒**、压缩率 **8.6 倍**、1000 万 span 上搜索延迟低于 **50ms**。
- **join 工程**：两年投入让 ClickHouse 在 TPC-H SF100 的 join 密集负载上快 **26 倍**，其中基于统计信息的 join 重排把一个六表查询从 **3,903 秒**压到 **2.7 秒**。
- **Open House 2026** 公布两项新品：**ClickHouse Postgres**（托管 Postgres，事务/秒比 AWS RDS 高 **5 倍以上**）与 **ClickHouse Agents**（由 Claude 驱动、带原生聊天界面与无代码 agent 构建器的 agentic analytics 服务）。
- **WASM UDF** 在 26.5 获得 `DETERMINISTIC` 声明与 `system.functions` 可见性，使其能被常量折叠、参数加宽强转，并与查询优化器更好地协作。

## 导读

这是 ClickHouse 2026 年 6 月的月度通讯，也是一期有纪念意义的通讯——本月是 ClickHouse 开源十周年，Alexey Milovidov 亲自写了开场。技术内容有两条清晰主线：26.5 用「提前停手」的思路优化 Top-N 查询，以及两年 join 工程积累下来的 26 倍提速。生态侧，Jaeger 原生支持 ClickHouse、ClickCannon 这类基准工具的出现，说明 ClickHouse 正在被当作「可观测性后端」而非单纯的数据库来集成。读完你能判断哪些数字属于结构性收益、哪些属于特定负载下的峰值，以及为什么「减少无用的行处理」比「把每行处理得更快」更值得投入。

---

本月整整十年前，我们把 ClickHouse 作为开源项目发布。它最初只是我为解决一个真实数据问题而写的原型，如今长成了我当年无法想象的样子：2,000 名贡献者、遍布各大洲的用户，以及一个持续把项目推得比任何单一团队都更远的社区。

在这一期里，你会看到我们自己的工程进展，以及社区成员用 ClickHouse 构建真实系统的故事。看大家分享自己做出来的东西，正是拥有一个开放社区最美好的部分之一。

敬下一个十年。

—— Alexey Milovidov，ClickHouse 的创造者

## 本月精选社区成员：Vasily Chekalkin {#featured-community-member}

本月的精选社区成员是 Vasily Chekalkin，位于澳大利亚悉尼的 Neara 公司的 Staff Engineer。

![](https://clickhouse.com/uploads/jun2026_nl_image1_96ed958d70.png)

Vasily 在 26.5 版本中为 ClickHouse 的 WebAssembly（WASM）用户自定义函数贡献了一系列改进。

他新增了 `DETERMINISTIC` 关键字，意味着 WASM UDF 可以被声明为纯函数，从而有资格参与常量折叠，并对参数做加宽类型强转。他还让 WASM UDF 连同其参数类型与返回类型一起出现在 `system.functions` 中。这些改动合在一起，让 WASM UDF 更容易被自省，也与查询优化器结合得更好。

想看把 WASM UDF 推到极限能做出什么，可以看他的副业项目 [chgeos](https://github.com/bacek/chgeos)——一套与 PostGIS 兼容的 ClickHouse 空间函数（`ST_Intersects`、`ST_Buffer`、`ST_Within` 等），以 WASM 模块形式提供，底层由 GEOS 3.12+ 驱动。

除了 WASM UDF，Vasily 也是 ClickHouse 地理空间（Geospatial）与 Iceberg 功能上的常客，从修复 WKT 解析到在 Iceberg REST catalog 中传递表的 UUID，都有他的提交。

➡️ [在 LinkedIn 上联系 Vasily](https://www.linkedin.com/in/bacek/)

## ClickHouse 开源十年 {#ten-years-of-clickhouse-in-open-source}

![](https://clickhouse.com/uploads/jun2026_nl_image2_1e2d7960a0.png)

Alexey Milovidov 以完整的起源故事为十周年纪念周开场。

故事从 2008 年那个原型讲起——它被造出来，是为了跟上增长速度超出任何现有数据库承载能力的 Web 分析数据；中间经过 2016 年 6 月 15 日的开源发布；最后回顾「真正在开放中构建」意味着什么——2,000 多名贡献者，而且还在增加。

➡️ [阅读博客文章](https://clickhouse.com/blog/open-source-10)

## 26.5 版本 {#265-release}

![](https://clickhouse.com/uploads/jun2026_nl_image3_0f8d84a5f8.png)

ClickHouse 26.5 带来了一些重要的性能优化，尤其是围绕 Top-N 查询——也就是那些对大数据集排序或分组、最后只返回少量行的查询。

把 `ORDER BY … LIMIT` 下推穿过 JOIN（在 TPC-H SF100 上快 20.4 倍、内存占用少 175 倍），以及支持不带 `ORDER BY` 的 `GROUP BY … LIMIT`（快 11.9 倍、峰值内存少 185 倍），这两项改动都让 ClickHouse 能提前停止工作，而不是先处理那些稍后注定要被扔掉的行。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-05)

> 💡 **译注**：这两个优化的共同点不是「算得更快」，而是「算得更少」。`ORDER BY … LIMIT` 在逻辑上要求先看到全量结果才能确定前 N 名，执行引擎于是倾向于把 JOIN 完整做出来、再排序、再截断；一旦把限制条件下推进 JOIN，引擎就可以在构建侧提前收窄候选集，甚至在已经凑够 N 行且后续输入不可能更优时停止。175 倍的「内存少」比 20.4 倍的「更快」更能说明问题——省掉的是中间结果的规模，而内存压力通常才是这类查询在生产环境里真正杀死你的原因。

## Open House 2026 公告 {#open-house-2026-announcements}

![](https://clickhouse.com/uploads/jun2026_nl_image4_957b940dec.png)

几周前我们在旧金山举办了年度 Open House 大会，所有公告都汇总在这篇博客文章里。

亮点包括 **ClickHouse Postgres**——一个托管 Postgres 服务，事务/秒比 AWS RDS 高出 5 倍以上；以及 **ClickHouse Agents**——一项由 Claude 驱动的新 agentic analytics 服务，带原生聊天界面与无代码 agent 构建器。

➡️ [阅读公告详情](https://clickhouse.com/blog/open-house-2026-day-1)

## Jaeger 原生支持 ClickHouse {#introducing-native-clickhouse-support-in-jaeger}

![](https://clickhouse.com/uploads/jun2026_nl_image5_42c462214c.png)

Mahad Zaryab 讲解了 Jaeger v2.18.0 中原生支持 ClickHouse 背后的设计决策——这是大规模运行 Jaeger 的用户呼声最高的存储后端。

在单节点基准测试中，它达到每秒 50,000+ span 的写入速率、8.6 倍压缩率，并在 1000 万 span 上实现低于 50ms 的搜索延迟。

➡️ [阅读博客文章](https://medium.com/jaegertracing/introducing-native-clickhouse-support-in-jaeger-3341e8208720)

## 打造 ClickCannon：一个用于基准测试 ClickHouse 的工具 {#building-clickcannon-a-tool-for-benchmarking-clickhouse}

![](https://clickhouse.com/uploads/jun2026_nl_image6_f1677b8991.png)

Spencer Torres 介绍了 ClickCannon，一个开源的 ClickHouse 基准测试工具。它源自内部为 ClickStack 制定容量建议（sizing recommendations）的工作。

它会以受控的吞吐回放真实生产数据、模拟并发用户查询模式，并把磁盘 worker 与插入 worker 解耦，使两者可以独立伸缩，从而为团队提供一个可测试任意 ClickHouse 写入与查询负载的灵活框架。

➡️ [阅读博客文章](https://clickhouse.com/blog/building-clickcannon-a-tool-for-benchmark-clickhouse)

## 在 ClickHouse 上构建高吞吐 KPI 管道：分区、幂等重算与扁平列存储 {#building-a-high-throughput-kpi-pipeline-on-clickhouse-partitioning-idempotent-recalculation-and-flat-column-storage}

![](https://clickhouse.com/uploads/jun2026_nl_image7_fec53eddd2.png)

Mobin Shaterian 详述了一条每小时处理 1500 万行的电信 KPI 管道背后的三个 ClickHouse 专属设计决策。

这条管道用限定在时间窗口内的 `ALTER TABLE … DELETE` 实现幂等重算；把数百个 KPI 存成扁平列，以换取更好的压缩与更简单的查询；并用 CTE 加 `FULL OUTER JOIN` 合并稀疏的 KPI 来源，让缺数据的单元格仍然落在正确的行上。

➡️ [阅读博客文章](https://medium.com/stackademic/building-a-high-throughput-kpi-pipeline-on-clickhouse-partitioning-idempotent-recalculation-and-3302a12ddf83)

> 💡 **译注**：为什么选 `ALTER TABLE … DELETE` 而不是 `ReplacingMergeTree`？关键在于「重算」的语义边界。`ReplacingMergeTree` 依赖后台 merge 去重，而 merge 时机不受控，查询在 merge 完成前可能同时看到新旧两版数据，这对 KPI 报表是不可接受的。把删除严格限定在一个时间窗口内，等价于「先撤销这段时间的结果，再写入新的」，配合分区裁剪，删除代价被限制在单个分区内，重跑同一批数据得到的结果完全一致——幂等性来自这个「先删后写」的顺序保证，而不是存储引擎的去重机制。

## ClickHouse 的 join 是怎么变快的 {#how-clickhouse-became-fast-at-joins}

![](https://clickhouse.com/uploads/jun2026_nl_image8_baa16c3c5e.jpg)

Tom Schreiber 梳理了两年聚焦于 join 的工程投入，它让 ClickHouse 在 TPC-H SF100 的 join 密集负载上快了 26 倍。

第一年打基础：把并行 hash join 设为默认、更聪明的谓词下推（filter pushdown）、以及局部 join 重排。

第二年，我们加入了相关子查询支持、惰性列复制（lazy column replication）、runtime filter，以及基于统计信息的 join 重排——最后这项把一个六表查询从 3,903 秒降到了 2.7 秒。

➡️ [阅读博客文章](https://clickhouse.com/blog/clickhouse-fast-joins)

## 快讯 {#quick-reads}

* Mohamed Hussain S [解释了如何避开 ClickHouse 的「too many parts」陷阱](https://medium.com/stackademic/why-too-many-parts-destroy-clickhouse-performance-d143b75189e3)：把插入攒成更大的批次、用异步插入当缓冲、避免粒度过细的分区键（比如按小时的时间戳）。
* Mobin Shaterian [讲解了一个电信 KPI 平台如何重建以承载每月 100 亿条记录](https://medium.com/datadriveninvestor/how-we-rebuilt-a-telecom-kpi-platform-to-handle-billions-of-records-from-json-blobs-to-flat-1a4eb6b27574)：用扁平列式存储替掉 JSON 字符串列、通过 Kafka 缓冲写入、并用 Airflow 预计算 KPI，把查询时间从分钟级压到毫秒级。
* RaviKumar Vatthumalli 介绍了[把 ClickHouse 查询结果从 JSON 换成 ArrowStream](https://medium.com/@ravikumar.vattumalli.learning/3-reducing-browser-tab-memory-in-analytics-dashboards-with-clickhouse-arrowstream-24e3f01ce926) 后，如何降低分析看板在浏览器标签页里的内存占用。
* Caesario Kisty 搭了一条[ClickHouse 原生的 RAG 摄取管道](https://blog.dataengineerthings.org/building-a-clickhouse-native-document-ingestion-pipeline-from-minio-to-vector-search-clickvector-448d6511f497)：由 ClickHouse 负责状态追踪、分块、HNSW 向量搜索，并通过可刷新物化视图（refreshable materialized view）完成调度。
* Mark Needham 写了一篇博客，讲[如何在 ClickHouse 里做随机的原生采样](https://clickhouse.com/blog/native-random-sampling)。

---

## 活动 {#events}

### 全球线上活动 {#global-virtual-events}

* [Nikkei AI Insight](https://events.nikkeibp.co.jp/event/2026/nb26061819/) - 6 月 18 日
* [Combining Postgres & ClickHouse to Build a Unified Data Stack](https://clickhouse.com/company/events/202606-EMEA-Webinar-Unified-Data-Stack-ClickHouse-Postgres) - 6 月 23 日
* [How to benchmark whether a system is truly real-time and cost-efficient](https://clickhouse.com/company/events/202606-AMER-CostBench) - 6 月 24 日
* [Full Text Search at ClickHouse scale and speed](https://clickhouse.com/company/events/202606-EMEA-Webinar-FullTextSearch) - 6 月 30 日
* [ClickHouse Open Office & Live AMA](https://clickhouse.com/company/events/202607-APJ-Webinar-open-office-hour) - 7 月 2 日（APJ 时区）
* [Observing and Improving AI Agents with Langfuse](https://clickhouse.com/company/events/202607-EMEA-Webinar-Langfuse) - 7 月 8 日

### 线上培训 {#virtual-training}

* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202606-AMER-EMEA-ClickHouse-Fundamentals) - 6 月 24 日
* [Integrating ClickHouse with your Data Lake](https://clickhouse.com/company/events/202606-AMER-Integrating-ClickHouse-Data-Lake) - 6 月 30 日
* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202607-APJ-Observability-with-ClickStack-Level1) - 7 月 8 日（APJ 时区）
* [Observability with ClickStack: Level 2](https://clickhouse.com/company/events/202607-APJ-Observabiity-with-ClickStack-Level2) - 7 月 9 日（APJ 时区）
* [Observability with ClickStack: Level 3](https://clickhouse.com/company/events/202607-APJ-Observabiity-with-ClickStack-Level3) - 7 月 10 日（APJ 时区）
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202607-AMER-EMEA-ClickHouse-Fundamentals) - 7 月 15 日

### AMER 地区活动 {#events-in-amer}

* [AWS Summit New York](https://aws.amazon.com/events/summits/new-york/) - New York - 6 月 17 日
* [Seattle Iceberg Meetup](https://clickhouse.com/company/events/seattleicejune26) - Seattle - 6 月 25 日
* [AWS Summit Bogotá](https://aws.amazon.com/es/events/summits/bogota/) - Bogotá - 7 月 30 日

### EMEA 地区活动 {#events-in-emea}

* [Google Cloud Summit London](https://cloudonair.withgoogle.com/events/london-summit-26-register-your-interest) - London - 6 月 17 日
* [VivaTech](https://vivatech.com) - Paris - 6 月 17 日
* The Agentic Data Stack - Amsterdam - 6 月 18 日
* Meetup Partenaires ClickHouse - Paris - 6 月 24 日
* [Agentic AI in the Energy Industry - Panel Session](https://clickhouse.com/company/events/AgenticAI-Energy-Amsterdam) - Amsterdam - 7 月 1 日
* [Data at Scale](https://luma.com/clickh-ha56) - Amsterdam - 7 月 7 日
* [WeAreDevelopers](https://clickhouse.com/company/events/202607-EMEA-DACH-Germany-Berlin-WeAreDevelopers-MeetingRequest) - Berlin - 7 月 8 日
* [Open House Roadshow](https://clickhouse.com/openhouse/amsterdam-2026) - Amsterdam - 9 月 1 日
* [Open House Roadshow](https://clickhouse.com/openhouse/london-2026) - London - 9 月 30 日

### APAC 地区活动 {#events-in-apac}

* [KubeCon + CloudNativeCon India](https://clickhouse.com/company/events/202606-APJ-3P-Mumbai-KubeCon) - Mumbai - 6 月 18–19 日
* [ClaudSG x ClickHouse: How AI Queries & Answers From Your Data - Singapore](https://luma.com/clickhouse) - Singapore - 6 月 19 日
* [PyCon Singapore](https://pycon.sg/) - Singapore - 6 月 19–20 日
* [AWS Summit Shanghai](https://clickhouse.com/company/events/2026-06_APJ_China_Shanghai_AWS-Summit) - Shanghai - 6 月 23 日
* [Agentic AI Unplugged: Running AI Agents at Scale](https://clickhouse.com/company/events/ch-syd-meetup-24jun26) - Sydney - 6 月 24 日
* [AWS Summit Japan](https://aws.amazon.com/jp/events/summits/japan/) - Tokyo - 6 月 25–26 日
* [Google Cloud Summit Sydney](https://cloudonair.witney-2026) - Sydney - 6 月 25 日
* [ClickHouse KL Meetup - June 2026](https://clickhoueetup-26jun26) - Kuala Lumpur - 6 月 26 日
* KCD Kuala Lumpur - Kuala Lumpur - 6 月 27 日
* [ClickHouse + Confluent Seoul Meetup](https://clickel-meetup-30jun26) - Seoul - 6 月 30 日
* [Lakes to Queries: Building High-Performance Data Platforms](https://clickhouse.com/company/events/ch-bom-meetup-04jul26) - Mumbai - 7 月 4 日
* [Google Cloud Day Taipei](https://cloudonair.withgoogle.com/events/googlecloudday-taipei-2026) - 7 月 9 日
* [Pipes, Streams, and Queries: Engineering Fast Data at Scale](https://clickhouse.com/company/events/ch-blr-meetup-11jul26) - Bangalore - 7 月 11 日
* [ClickHouse Melbourne Meetup - July 2026](https://clickhouse.com/company/events/ch-mel-meetup-16jul26) - Melbourne - 7 月 16 日
* [Click-a-Thon India](https://clickhouse.com/clickathon/india2026) - Bangalore - 8 月 1–2 日
* [Open House Roadshow - Sydney](https://clickhouse.com/openhouse/sydney-2026) - 8 月 11 日
* [Open House Roadshow - Melbourne](https://clickhouse.com/openhouse/melbourne-2026) - 8 月 13 日

---

## 总结

- **十周年这条主线值得当作背景来读**：从 2008 年的原型到 2016 年开源再到 2,000+ 贡献者，说明这个项目的能力边界是由「真实数据问题」而非功能清单推动的，这解释了为什么它的优化总是围绕扫描量、压缩率这类底层指标。
- **26.5 与 join 工程的收益来源是同一个**：都是「避免处理注定被丢弃的数据」。Top-N 下推省的是中间结果，runtime filter 与基于统计的重排省的是无效探测，20.4 倍与 26 倍这两个数字背后是同一类结构性改进。
- **3,903 秒到 2.7 秒这种量级不该被当作普遍预期**：它是「join 顺序选错」这一特定失败模式下修正后的对比，换成顺序已经合理的查询，收益会回到常规区间。
- **Jaeger 原生支持 ClickHouse 的意义超出一个存储后端**：它意味着「trace 后端用列式数据库」从自建玩法变成了官方选项，50,000+ span/秒与 8.6 倍压缩是这条路径可行性的直接证据。
- **`ALTER TABLE … DELETE` 做幂等重算，是把正确性交给操作顺序而不是存储引擎**：代价是重算必须严格串行在时间窗口内执行，好处是结果可预期。
- 通讯本身是索引而非正文：WASM UDF 的 `DETERMINISTIC` 语义、ClickCannon 的解耦设计、以及 ClickHouse Agents 与 MCP 的关系，都值得顺链接回原文读细节。
