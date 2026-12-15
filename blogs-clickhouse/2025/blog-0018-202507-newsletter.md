# 2025 年 7 月简报

> 原文标题：July 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202507-newsletter
> 发布日期：2025-07-14
> 原文作者：Mark Needham

---

## 核心要点

- join 性能对比出结果：在 7.21 亿到 72 亿行的咖啡店主题基准上，未做特殊调优的 ClickHouse 大部分查询 1 秒内完成，全面快于 Databricks 与 Snowflake。
- 25.6 版本带来跨复杂查询的一致性快照、多重 projection 过滤，以及内置监控 TUI `chdig`（带实时火焰图）。
- 同一版本放出的 Bloom filter 优化，曾在 GPT-4o 图像生成发布期间救下 OpenAI 的写入压力，现对整个社区开放。
- 内部 LogHouse 可观测平台从 19PB 扩到 100PB 以上，自研 System Tables Exporter（SysEx）比 OpenTelemetry 处理多 20 倍数据、CPU 少 90%。
- Partoo 把 500GB / 8 亿行的分析负载从 PostgreSQL 迁到 ClickHouse，压测吞吐比 AWS RedShift 高 30%、并行查询多 10 倍，查询最快提速 50 倍。
- 本月社区之星是腾讯的 Amos Bird：8 年 600 多个 PR，实现了 projection、CTE、column transformer 等核心特性。

## 导读

这是 ClickHouse 2025 年 7 月的月度简报，按月汇总实时数据仓库领域发生了什么。本期最有分量的内容是 Al Brown 和 Tom Schreiber 对「ClickHouse 不能做 join」这一成见的正面回应——他们直接拿 Databricks 与 Snowflake 用过的咖啡店基准跑未改写的 join 密集查询，并逐级放大数据量。此外还有 25.6 版本的三项新特性、内部可观测平台跨过 100PB 的工程复盘，以及 Partoo、体育分析等真实落地案例。读完你能快速判断本月哪些能力变化值得跟进、哪些社区文章值得细读。

---

你好，欢迎阅读 2025 年 7 月的 ClickHouse 简报！

本月我们有一篇博客，对比 ClickHouse 与 Databricks、Snowflake 的 join 性能；有拿到 ClickHouse 认证开发者证书的复盘；有把可观测平台扩展到 100PB 以上的经验；有把 ClickHouse 用于实时体育分析的案例，还有更多内容！

## 本月社区之星：Amos Bird  {#featured-community-member}

本月的社区之星是腾讯软件工程师 Amos Bird。

![本期社区之星推文配图](https://clickhouse.com/uploads/Featured_Community_Member_Twitter_Post_6_5f4eb23a5e.png)

Amos Bird 是 ClickHouse 的头号贡献者，8 年间提交了 600 多个 pull request。他在 ClickHouse 里实现了许多特性，例如 [projection](https://github.com/ClickHouse/ClickHouse/pull/20202)、[公共表表达式（CTE）](https://github.com/ClickHouse/ClickHouse/pull/14771)、[column transformer](https://github.com/ClickHouse/ClickHouse/pull/14233)，以及大量优化，例如[按 size class 分段的字符串键哈希表](https://github.com/ClickHouse/ClickHouse/pull/5417)。

Amos Bird 深度参与 ClickHouse 的架构讨论。每次 Alexey 去北京，都会抓住机会和 Amos Bird 以及当地 ClickHouse 社区见面！

➡️ [在 LinkedIn 上关注 Amos](https://www.linkedin.com/in/amos-bird-25790b176/)

## 近期活动  {#upcoming-events}

### 全球活动

* [v25.7 社区电话会议](https://clickhouse.com/company/events/v25-7-community-release-call) — 7 月 24 日

### 培训

* [迁移到 ClickHouse - 香港](https://clickhouse.com/company/events/202507-apj-hongkong-inperson-migration-to-clickhouse) — 7 月 17 日
* [ClickHouse 基础 - 线上](https://clickhouse.com/company/events/202507-amer-clickhouse-fundamentals) — 7 月 30 日
* [ClickHouse 深度剖析 - 哥伦比亚波哥大](https://clickhouse.com/company/events/202508-in-person-bogota-clickhouse-deep-dive) — 8 月 5 日
* [ClickHouse 深度剖析 - 阿根廷布宜诺斯艾利斯](https://clickhouse.com/company/events/202508-in-person-buenos-aires-clickhouse-deep-dive) — 8 月 7 日
* [ClickHouse 深度剖析 - 巴西圣保罗](https://clickhouse.com/company/events/202508-in-person-sao-paulo-clickhouse-deep-dive) — 8 月 12 日
* [ClickHouse 深度剖析 - 线上](https://clickhouse.com/company/events/202508-amer-clickhouse-deeep-dive) — 8 月 12 日
* [ClickHouse 查询优化 - 线上](https://clickhouse.com/company/events/202508-apj-query-optimization) — 8 月 27 日


### 美洲活动

* [Bogota ClickHouse Meetup](https://clickhouse.com/company/events/202508-latam-bo-meetup) — 8 月 5 日
* [Buenos Aires ClickHouse Meetup](https://clickhouse.com/company/events/202508-latam-BA-meetup) — 8 月 7 日
* [AWS Summit Toronto](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-Toronto) — 9 月 4 日
* [AWS Summit Los Angeles](https://clickhouse.com/company/events/2025-09-Amer-AWSSummit-LosAngeles) — 9 月 17 日

### 欧洲、中东与非洲活动

* [Tech BBQ Copenhagen](https://techbbq.dk/) — 8 月 27-28 日
* [AWS Summit Zurich](https://aws.amazon.com/events/summits/zurich/) — 9 月 11 日
* [HayaData Tel Aviv](https://www.haya-data.com/)，9 月 16 日
* [BigData London](https://www.bigdataldn.com/) — 9 月 24-25 日
* [PyData Amsterdam](https://amsterdam.pydata.org/) — 9 月 24-25 日
* [AWS Cloud Day Riyadh](https://aws.amazon.com/events/cloud-days/)，9 月 29 日

### 亚太活动

* [Hong Kong ClickHouse Meetup](https://clickhouse.com/company/events/202507-apj-hongkong-meetup) — 7 月 17 日
* [DataEngBytes Melbourne](https://clickhouse.com/company/events/202507-APJ-Melbourne-DataEngBytes) — 7 月 24-25 日
* [DataEngBytes Sydney](https://clickhouse.com/company/events/202507-APJ-Sydney-DataEngBytes) — 7 月 29-30 日
* [AWS Startup Dev Day Melbourne](https://clickhouse.com/company/events/202508-APJ-Melbourne-AWSStartupDevDay) — 8 月 1 日
* [KubeCon + CloudNativeCon India](https://clickhouse.com/company/events/202508-APJ-Hyderabad-KubeCon-India) — 8 月 6 日
* [AWS Summit Jakarta](https://clickhouse.com/company/events/202508-APJ-AWSSummit-Jakarta) — 8 月 7 日
* [Philippines Data & AI Conference 2025](https://clickhouse.com/company/events/202508-APJ-Manila-DataAIConference) — 8 月 14 日

## 25.6 版本  {#release}

![25.6 版本](https://clickhouse.com/uploads/3_july_56da9637be.png)

ClickHouse 25.6 带来了一些有意思的特性，包括跨复杂查询的一致性快照（consistent snapshots）、多重 projection 过滤，以及 `chdig`（内置监控 TUI，支持实时火焰图）。

该版本还包含一项 Bloom filter 优化——它曾在 GPT-4o 图像生成发布期间救下 OpenAI，现在整个社区都能用上。

➡️ [阅读版本发布博客](https://clickhouse.com/blog/clickhouse-release-25-06)

## 用 ClickHouse Cloud 做实时体育分析  {#real-time-sports-analytics}

![体育分析](https://clickhouse.com/uploads/4_july_small_5149642916.webp)

Benjamin Wootton 在最新文章里演示了如何借助 ClickHouse Cloud 做实时体育分析：处理球员位置数据，生成跑动模式、跑动距离和球队整体态势的交互式可视化，全部发生在足球场上。

这个方案展示了 ClickHouse 处理高频传感器数据与复杂空间计算的能力，让教练能在比赛进行中即时获得洞察；同时还能灵活伸缩——工作日缩到零，比赛日扛住数千并发用户。

➡️ [阅读博客文章](https://benjaminwootton.com/insights/sports-analytics-with-clickhouse/)

## Join me if you can：ClickHouse vs. Databricks & Snowflake 第一部分  {#join-me-if-you-can}

![join 性能对比](https://clickhouse.com/uploads/2_july_381724482e.png)

我的同事 Al Brown 和 Tom Schreiber 用一套咖啡店主题的基准（原本是用来对比 Databricks 和 Snowflake 的）跑未经改动的 join 密集查询，正面回应「ClickHouse 做不了 join」这个成见。

在完全不做特殊调优的情况下，ClickHouse 在所有数据规模（7.21 亿到 72 亿行）上稳定胜过两个竞品，大部分查询在 1 秒内完成，同时更快、更具成本优势。

这些结果来自对 ClickHouse join 能力持续六个月的定向改进，显著提升了速度与可扩展性。在[后续博客](https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-part-2)中，Al 和 Tom 展示了如何用 ClickHouse 特有优化把速度再推高一档。

➡️ [阅读博客文章](https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-join-performance)

> 💡 **译注**：这里的关键不在于「ClickHouse 比谁快」，而在于基准本身没被改写。厂商对比常见的做法是为自家引擎重写 SQL，而这次是拿竞品用过的同一套查询原样执行，所以结论的说服力来自「同一份工作负载」，而不是来自调参技巧。分两篇发布也说明了差别：第一篇证明原样就不慢，第二篇才展示专属优化还能再快多少。

## 拿到 ClickHouse 认证开发者证书的复盘  {#clickhouse-developer}

![认证开发者](https://clickhouse.com/uploads/6_july_879bed1d0c.webp)

Burak Uyar 分享了自己成为 ClickHouse 认证开发者的经历，写成一份实用指南，强调考试侧重动手写 SQL 与解决真实问题，而不是理论知识。

如果你近期打算考这个认证，这篇博客提供了有用的备考建议。它强调要通过官方文档和学习路径掌握表引擎、查询优化、架构等核心主题。

➡️ [阅读博客文章](https://medium.com/@burakuyar/reflections-on-getting-the-clickhouse-certified-developer-credential-06f0aa5f2f82)

## 规模化分析：我们走向 ClickHouse 的历程  {#analytics-at-scale}

![Partoo 案例](https://clickhouse.com/uploads/5_july_145292edef.webp)

Didier Darricau 讲述了 Partoo 如何解决分析产品的成长阵痛：数据长到 8 亿条、500GB 后，PostgreSQL 查询要跑好几分钟，严重损害客户体验，也限制了他们签下企业客户的能力。

在按性能、可编辑性和 AWS 集成等维度比较多种方案后，他们发现 ClickHouse 在容量压测中比 AWS RedShift 高出 30%，并行查询能力高出 10 倍，因此成为其做实时分析的最佳选择。

他们的落地过程对「ClickHouse 里如何改数据」的几种取舍很有参考价值。面对更新既有记录的需求，Partoo 评估了 `ReplacingMergeTree` 和一套自研方案，最终选择后者，因为它最贴合自己特定的聚合负载，同时把查询提到原有实现的 50 倍之快。

➡️ [阅读博客文章](https://medium.com/partoo/analytics-at-scale-our-journey-to-clickhouse-d06ce7a4a72f)

## 放弃 OTel、拥抱宽事件，把可观测平台扩展到 100PB 以上  {#observability-beyond-100-petabytes}

![100PB 可观测平台](https://clickhouse.com/uploads/1_july_c3018f0f97.png)


Rory Crispin 和 Dale McDiarmid 解释了内部 LogHouse 可观测平台如何从 19PB 扩到 100PB 以上：他们绕开 OpenTelemetry 的局限，自建了 System Tables Exporter（SysEx）。

这套自研方案比 OpenTelemetry 处理多 20 倍数据、CPU 消耗少 90%。它贯彻「全存、不预聚合」的理念，借助 ClickHouse 原生能力实现强大的全局分析。

➡️ [阅读博客文章](https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel)

## Observability 2.0：彻底打破三支柱孤岛  {#observability-2}

![Observability 2.0](https://clickhouse.com/uploads/8_july_958ba05478.jpg)

Zakaria El Bazi 显然和我们在 ClickHouse 志同道合。他梳理了从传统「三支柱」可观测性到统一的 [「Observability 2.0」](https://clickhouse.com/videos/intro-to-observability)范式的转变：把全部遥测数据以上下文丰富的「宽事件」形式存进列式数据库。

Zakaria 呼应了 ClickStack 的核心理念：统一可观测性消除工具割裂、大幅降低成本（每年可能省下 45 万美元），并让数据之间天然可关联，从而在当今复杂的分布式系统里更快、更有效地排障。

➡️ [阅读博客文章](https://medium.com/aws-morocco/observability-2-0-breaking-the-three-pillar-silos-for-good-bf3cdca1f40f)

## 当 SIGTERM 毫无作用：一桩 Postgres 悬案

![SIGTERM 悬案](https://clickhouse.com/uploads/10_july_d8e478ff54.png)


Kevin Biju Kizhake Kanichery 深入调查了一个诡异的 PostgreSQL 缺陷——逻辑复制槽在只读副本上完全杀不掉——该文最近被 [Postgres Weekly](https://postgresweekly.com/issues/607) 收录。

这次调查定位到 PostgreSQL 事务处理中一个微妙的问题，它可能危及数据库稳定性。他们提交的补丁被接受，并回溯移植到所有受支持的 PostgreSQL 版本。这项工作体现了我们持续投入 PostgreSQL 社区，也与我们的 ClickPipes PostgreSQL CDC 能力互补——后者让 PostgreSQL 与 ClickHouse 之间可以平滑、可靠地做数据集成。

➡️ [阅读博客文章](https://clickhouse.com/blog/sigterm-postgres-mystery)

## 快速阅读  {#quick-reads}

* Ashkan Golehpour [给从 PostgreSQL 转向 ClickHouse 的开发者提了建议](https://towardsdev.com/from-rows-to-columns-preventing-aggregation-pitfalls-when-migrating-to-clickhouse-5cf058c47304)：ClickHouse 里 CTE 的工作方式与 Postgres 不同，可能产生错误的聚合结果。
* Sajjad Aghapour 演示了如何[用 SQL SECURITY DEFINER 加固 ClickHouse 数据安全](https://medium.com/@sajjadaghapour/apply-data-security-on-clickhouse-using-security-definer-6da187cd79d2)。该特性让视图以预定义用户的权限执行，而不是查询发起者的权限。
* Sanjeev Singh 展示了如何[用 projection 加速查询](https://medium.com/@sjksingh/solving-the-clickhouse-order-by-problem-with-projections-a3bec4da1f15)，目标是英国的 price paid 数据集。
* Yash Patel 写了一篇[管理 ClickHouse system 表的实用指南](https://medium.com/@yashpateld22d/optimizing-clickhouse-for-log-ingestion-and-system-table-cleanup-a97f9c55cce9)：这些表可能悄悄涨到比主数据还占存储。他讨论了多种解法，包括用 `force_drop_table` 标志在 truncate 超大表时绕过大小限制、用 TTL 自动清理旧日志、在配置里降低日志级别，以及建立例行监控。

## 视频角  {#video-corner}

* Mark Needham 做了[一个 3 分钟的可观测性入门](https://clickhouse.com/videos/intro-to-observability)，以及[约 5 分钟的 ClickStack 入门](https://clickhouse.com/videos/intro-to-clickstack)。
* 如果还想看更多 ClickStack，Mike Shi 和 Dale McDiarmid 办了一场网络研讨会：[Introducing ClickStack: The Future of Observability on ClickHouse](https://clickhouse.com/videos/introducing-clickstack-july-2025)。
* Dmitry Pavlov 解释了为什么 Model Context Protocol 彻底改变了他对 AI 的看法，并[促使他构建了一个生产级 AI agent](https://clickhouse.com/videos/real-world-mcp)。
* Robert Schulze [深入 JSON 数据类型的内部实现](https://clickhouse.com/videos/json-type-performant)：它如何在不牺牲灵活性的前提下拿到高速的分析性能。

## 总结

- **本月最值得跟进的是 join 与版本两条线**：join 性能对比证明「ClickHouse 做不了 join」是过去的成见；25.6 的一致性快照、多重 projection 过滤和 `chdig` 都是日常能用上的改进。
- **Bloom filter 优化是版本里最实用的一条**：它在大促级别的写入尖峰上被验证过（GPT-4o 图像生成发布），且已全量开放，不需要额外开关。
- **100PB 那篇是架构层面的必读**：自研 SysEx 比 OpenTelemetry 少 90% CPU、多处理 20 倍数据，说明在极端规模下「采集器该采集什么」本身就是一个设计决策，而不是配置问题。
- **迁移案例的共同点是「先量压测再定方案」**：Partoo 用吞吐（+30%）与并发（10 倍）两个指标筛掉竞品，再针对自己的聚合负载放弃 `ReplacingMergeTree`、选自研更新路径——同一种需求未必用同一个引擎解。
- **快速阅读区里的坑最实用**：CTE 在 ClickHouse 中的语义差异会导致聚合错误，system 表可能悄悄吃掉比主数据更多的存储，这两条都值得在迁移评审时单独列项。
