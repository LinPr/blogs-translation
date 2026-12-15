# ClickHouse 2025 年 12 月简报

> 原文标题：December 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202512-newsletter
> 发布日期：2025-12-18
> 原文作者：Mark Needham

---

## 核心要点

- 发布 **pg_clickhouse**：一个 PostgreSQL 扩展，通过 foreign data wrapper 让 Postgres 直接查询 ClickHouse 表，聚合与过滤会智能下推到 ClickHouse 执行。
- **25.11** 带来「projection 当二级索引」——可以创建轻量 projection，行为像二级索引，但不复制完整行；另有 8 位/16 位整型键的 GROUP BY 加速、`argAndMin` / `argAndMax`、小数 LIMIT/OFFSET。
- Postgres CDC 一年回顾：从少量 PeerDB 用户增长到 **400+** 家公司、每月复制超过 **200 TB**；消除昂贵的复制重连（此前会造成数小时延迟），分区生成从 **7 小时以上**降到 **1 秒以内**。
- Canva 用 ClickHouse 承载生产级可观测性，处理每秒 **300 万** span 和 **300 万**条日志、服务 **2.4 亿**月活用户，搜索快 **10 倍**、成本省 **70%**。
- 五大云数据仓库成本性能横评：公开价格表并不反映真实成本，关键看底层引擎执行查询所消耗的算力。
- 免费认证活动持续到 2025 年底，结账时用码 **2025CERTFREE** 可零成本获得认证。

## 导读

这是 ClickHouse 每月一期的社区简报，也是 2025 年的收官号。本月最实用的发布是 pg_clickhouse——它让 Postgres 用户不必搬数据就能查 ClickHouse，且把聚合与过滤下推到 ClickHouse 侧执行。版本侧 25.11 的主角是「projection 当二级索引」，解决了「想要索引加速、又不想为它复制一整份行」的老矛盾。此外还有几篇值得读的外部文章：Canva 的生产级可观测性实践、Postgres CDC 的一年复盘、以及一篇戳破「云数仓公开报价」幻觉的成本横评。读完你能挑出几件可以直接在自己环境里试的东西。

---

大家好，欢迎阅读 2025 年 12 月的 ClickHouse 简报！

这个月，我们带来了一个可以在 Postgres 里查询 ClickHouse 的扩展、一份五大云数据仓库的成本性能对比分析、一篇 Postgres CDC 的年度回顾，以及更多内容！

## 本月精选社区成员：Zjan Carlo Turla {#featured-community-member}

本月的精选社区成员是 Canva 的软件工程师 Zjan Carlo Turla。

![dec2025_image3.png](https://clickhouse.com/uploads/dec2025_image3_5c148fc70e.png)

Zjan 在 Canva 的可观测性团队工作，负责构建和维护监控 Canva 分布式基础设施、保障其可靠性的系统。此前他做过 DevOps 顾问，支撑大型平台，也在 Kalibrr 做过多年 SRE，把单体应用迁到 Kubernetes 上的微服务架构。

在最近[悉尼的 Open House 路演](https://clickhouse.com/openhouse/sydney)上，他分享了 [Canva 如何把生产环境的可观测性负载迁移到 ClickHouse](https://clickhouse.com/blog/canva-faster-search-lower-costs)：每秒处理 **300 万**个 span 和 **300 万**条日志，服务 **2.4 亿**月活用户，实现 **10 倍**更快的搜索和 **70%** 的成本节省。

➡️ [与 Zjan 建立联系](https://www.linkedin.com/in/zjan-carlo-turla-358b28164/)

## 即将举行的活动 {#upcoming-events}

### 全球线上活动

* [v25.12 社区电话会议](https://clickhouse.com/company/events/v25-12-community-release-call) - 12 月 18 日

### 线上培训

* [ClickHouse 认证开发者考试备考](https://clickhouse.com/company/events/202512-amer-clickhouse-certified-developer-exam) - 12 月 18 日

**实时分析**

* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202601-EMEA-Real-time-Analytics-with-ClickHouse-Level1) - 1 月 14 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202601-EMEA-Real-time-Analytics-with-ClickHouse-Level2) - 1 月 21 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202601-EMEA-Real-time-Analytics-with-ClickHouse-Level3) - 1 月 28 日

**可观测性**

* [用 ClickStack 做可观测性：Level 2](https://clickhouse.com/company/events/202512-AMER-Observability-with-ClickStack) - 12 月 17 日
* [用 ClickStack 做可观测性：Level 1](https://clickhouse.com/company/events/202602-AMER-Observability-with-ClickStack-Level1) - 2 月 4 日

### AMER 地区活动

* [门洛帕克 Iceberg Meetup](https://luma.com/abggijbh) - 1 月 21 日
* [纽约 Iceberg Meetup](https://luma.com/ifxnj82q) - 1 月 23 日
* [纽约 Meetup](https://luma.com/iicnlq41) - 1 月 26 日

### EMEA 地区活动

* [特拉维夫 ClickHouse Meetup](https://clickhouse.com/company/events/202512-EMEA-TelAviv-meetup) - 12 月 29 日
* [巴黎 Data & AI Meetup](https://luma.com/3szhmv9h) - 1 月 22 日
* [Apache Iceberg™ Meetup 比利时：FOSDEM 特别场](https://luma.com/yx3lhqu9) - 1 月 30 日

### APAC 地区活动

* [深入内部：增量物化视图与字典线上研讨会](https://clickhouse.com/company/events/202601-APJ-Webinar-Materialized-Views) - 1 月 15 日

## 送你的礼物：免费 ClickHouse 认证与新学习路径 {#gift}

我们上线了全新的自定进度学习路径，目标是提供构建真实技能与专业能力所需的动手经验，贴合你的目标。现在就去看看这些新路径：

* [用 ClickHouse 做实时分析](https://clickhouse.com/learn/real-time-analytics) - 学习如何用 ClickHouse 支撑实时 dashboard、告警与事件驱动应用。
* [用 ClickStack 做可观测性](https://clickhouse.com/learn/observability) - 摄入日志、指标与 trace 来监控系统，支撑可观测性 dashboard。
* [ClickHouse 机器学习与 GenAI](https://learn.clickhouse.com/class_catalog/category/141050) - 用 ClickHouse 准备数据、喂给模型，支撑大规模 GenAI 工作流。
* ClickHouse 数据仓库 - 即将上线！用 ClickHouse 设计、构建并优化现代数据仓库。

作为节日礼物，2025 年底之前认证全部免费。结账时使用码 **2025CERTFREE**，即可零成本领取认证。

➡️ [开始学习](https://clickhouse.com/learn)

## 25.11 版本 {#release}

![dec2025_image9.png](https://clickhouse.com/uploads/dec2025_image9_d03fe17462.png)

今年倒数第二个版本 25.11 里，我最喜欢的功能是「projection 当二级索引」（projections as secondary indices）：你可以创建轻量的 projection，让它表现得像二级索引，却不必复制完整的数据行。

这个版本还带来了 8 位和 16 位整型键上更快的 GROUP BY、`argAndMin` 与 `argAndMax` 函数、小数 LIMIT 与 OFFSET，以及其他改进。

➡️ [阅读版本发布博文](https://clickhouse.com/blog/clickhouse-release-25-11)

## 介绍 pg_clickhouse：一个用于查询 ClickHouse 的 Postgres 扩展 {#pg_clickhouse}

![dec2025_image8.png](https://clickhouse.com/uploads/dec2025_image8_030a51e094.png)

David Wheeler 宣布发布 pg_clickhouse，这是一个 PostgreSQL 扩展，通过 foreign data wrapper 把 ClickHouse 的分析能力直接带进你的 Postgres 查询。

你可以在 Postgres 里查询 ClickHouse 表，并享受智能的下推优化——聚合与过滤会下推到 ClickHouse 内部执行以获得最佳性能，因此不用离开 Postgres 环境，就能访问海量分析数据集。

{{< figure src="/images/posts/clickhouse/blog-0023-202512-newsletter/01-flow.svg" caption="下推与全量拉取的差别：同一个聚合查询，前者只把结果带回 Postgres，后者要把明细行全部搬过来再算。" >}}

> 💡 **译注**：下推之所以是这类联邦查询的性能分水岭，在于跨系统搬数据的成本远高于在本机算。没有下推时，`SELECT count() ... WHERE ...` 会先被翻译成「把整表读回 Postgres」，网络和内存都要为明细行买单；有了下推，`WHERE` 与聚合被改写成 ClickHouse 的 SQL 发下去执行，只把一行结果传回来。这也是为什么 FDW 类扩展的能力高低，主要看它能识别并下推多少种表达式——JOIN、`GROUP BY`、函数分别属于不同的下推等级。

➡️ [阅读公告](https://clickhouse.com/blog/introducing-pg_clickhouse)

## dlt + ClickHouse + Rill：多云成本分析，云原生就绪 {#dlt_clickhouse_rill}

![dec2025_image6.png](https://clickhouse.com/uploads/dec2025_image6_919ef77e95.png)

Simon Späti 演示了如何构建一个实时 FinOps dashboard：用 dlt 把 AWS 的成本与用量报告摄入 ClickHouse，再用 Rill 做数据可视化。

这套方案为规模化即时成本分析提供了一份实用蓝图，其中 ClickHouse 作为分析引擎承载数百万条成本记录。

➡️ [阅读博文](https://www.ssp.sh/blog/finops-dlt-clickhouse-rill/)

## ClickHouse 中的 Postgres CDC：一年回顾 {#postgres_cdc_clickhouse}

![dec2025_image2.png](https://clickhouse.com/uploads/dec2025_image2_b6a73bb304.png)

Sai Srirampur 回顾了在 ClickHouse Cloud 中构建 Postgres CDC 的一年：从少量 PeerDB 用户，增长到 **400 多家**公司、每月复制超过 **200 TB** 数据。

文章重点讲了技术上的收获，比如消除了代价高昂的复制重连（这类重连曾造成数小时的延迟），把分区生成从 **7 小时以上**缩短到 **1 秒以内**；同时也说明了下一步计划——补齐数据建模上的缺口，并进一步扩展逻辑复制能力。

➡️ [阅读博文](https://clickhouse.com/blog/postgres-cdc-year-in-review-2025)

## ClickHouse 作为安全引擎：Tempesta FW 应对 L7 DDoS 与恶意机器人的思路 {#clickhouse_security_engine}

![dec2025_image4.jpg](https://clickhouse.com/uploads/dec2025_image4_f0455307df.jpg)

Tempesta Technologies 开发了 WebShield，这是一个开源机器人检测系统，利用 ClickHouse 实时分析访问日志，自动阻断七层 DDoS 攻击和恶意机器人。

➡️ [阅读博文](https://tempesta-tech.com/blog/defending-against-l7-ddos-and-web-bots-with-tempesta-fw/)

## 五大云数据仓库在成本性能上如何比较 {#cloud_data_warehouses_cost_performance}

![dec2025_image1.png](https://clickhouse.com/uploads/dec2025_image1_a877836355.png)

你知道吗：云数据仓库的公开价格表并不能告诉你真实成本。更重要的是底层引擎执行你的查询时实际消耗了多少算力。

Tom Schreiber 与 Lionel Palacin 拆解了 [Snowflake、BigQuery、Databricks 和 Redshift 是怎么向你计费的](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)，然后把它们的实际成本性能与 ClickHouse 做了基准对比。

➡️ [阅读博文](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)

## clickhouse.build：一个用 agent 加速 Postgres 应用的 CLI {#clickhouse_build}

![dec2025_image7.png](https://clickhouse.com/uploads/dec2025_image7_7e52ce635d.png)

一小时内做出 Postgres + ClickHouse 的概念验证？听起来好得不像真的，但 clickhouse.build 做的正是这件事。

我们这个新的开源 CLI 用 agent 扫描你的 TypeScript 代码、识别出分析型查询、配置 ClickPipes CDC，并改写应用让它同时使用两个数据库——还带一个 feature flag 用来在后端之间切换并衡量影响。

➡️ [阅读博文](https://clickhouse.com/blog/clickhouse-build-agentic-cli-accelerate-postgres-clickhouse-apps)

## 快速阅读 {#quick-reads}

* Ahmet Kürşat Şerolar [分享了一篇 ClickHouse 调优深入解析](https://medium.com/logalarm-devs/clickhouse-fine-tuning-maximize-performance-for-time-series-and-logs-5b6f6943ca7c)，聚焦日志与时序数据：引擎选择、分区、`LowCardinality` 字段、编解码器（DoubleDelta + ZSTD）、物化视图，以及基于 TTL 的存储分层。
* Vignesh T K [解释了两者的区别](https://www.mafiree.com/readBlog/speeding-up-clickhouse-queries-materialized-views-vs-refreshable-views-explained)：ClickHouse 的 Materialized View（写入时实时更新，适合流式数据）与 Refreshable Materialized View（按计划周期性刷新，更适合复杂 join 与批量分析）。
* Georgii Baturin 完整走了一遍[搭建本地 dbt + ClickHouse 分析环境的过程](https://medium.com/hands-on-dbt-with-clickhouse/hands-on-dbt-with-clickhouse-1-local-sandbox-and-safe-training-data-64f897be6843)：Docker 配置、为原始数据与 dbt 模型分别建训练库、把 dbt-core 与 ClickHouse adapter 连起来、以及配置 Git——给了一个不动生产环境就能学 dbt 的实用沙箱。
* Thinh Dang 提供了一份[在分布式 ClickHouse 集群中建表的完整指南](https://thinhdanggroup.github.io/tables-distributed-clickhouse-cluster/)：本地表与 Distributed 表、配合 Keeper 协调的 ReplicatedMergeTree、`ON CLUSTER` DDL、分片键、`internal_replication` 设置，以及用物化视图做聚合这类运维模式——末尾还附了一份检查清单，用来避免 schema 不一致和复制相关的麻烦。
* Paul Bardea 解释了 [Blacksmith 如何用 ClickHouse 为 GitHub Actions 搭建日志平台](https://www.blacksmith.sh/blog/logging)。

## 总结

- **pg_clickhouse 的价值取决于下推覆盖面**：能力上限不在「能不能连」，而在能在 ClickHouse 侧执行多少种表达式；判断它能替你做多少事，要看它支持哪些聚合、过滤与 join 的下推。
- **25.11 的「projection 当二级索引」解决的是一个具体的成本矛盾**：想要二级索引的加速，却不愿承担完整行复制的存储与写入开销，用 projection 可以把这份代价压到只存需要的列。
- **Postgres CDC 的年度数字说明这条路已经过了验证期**：400+ 公司、每月 200 TB；更值得记的是两个工程细节——复制重连会直接变成数小时延迟，分区生成 7 小时到 1 秒说明元数据操作的批量化收益极大。
- **成本对比要看引擎算力而不是价格表**：公开单价掩盖了「同一个查询消耗多少计算资源」这个真正的变量，这也是横向评测云数仓时必须看成本性能比、而非只看 per-TB 单价的原因。
- **agentic CLI 的定位是「迁移的脚手架」而非迁移本身**：clickhouse.build 把扫描、识别分析查询、配置 CDC、改写代码串起来，并留了 feature flag 做灰度，说明这类工具的正确用法是「先并行、再切换」。

一句话概括：2025 年的收官号落在「连接」与「计费」两件事上——用 pg_clickhouse 把 Postgres 接过来，用成本性能横评把账算清楚。
