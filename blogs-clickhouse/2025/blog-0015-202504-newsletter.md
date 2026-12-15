# ClickHouse 2025 年 4 月简报

> 原文标题：April 2025 Newsletter
> 原文链接：https://clickhouse.com/blog/202504-newsletter
> 发布日期：2025-04-16
> 原文作者：Mark Needham

---

## 核心要点

- **25.3 发布**：新增 query condition cache，缓存匹配 `WHERE` 条件的数据范围；加入 AWS Glue 与 Unity catalog 的读取支持；JSON 数据类型正式可用于生产。
- **CloudQuery 的六个月实战**：用字典还是 JOIN、排序键怎么设计、Materialized View 不够用要自建 snapshot 表——这些是落地时真正卡住人的点。
- **Rust 进 ClickHouse 满一年**：从 BLAKE3、PRQL 这类小件起步，到 Delta Lake 支持；期间解决了构建系统集成、sanitizer 兼容、交叉编译与符号膨胀。
- **收购 HyperDX**：把完全开源、构建在 ClickHouse 之上的可观测性平台纳入麾下，补齐 UI 与 session replay 能力。
- **Make Before Break 扩容机制**：把「单个 StatefulSet 滚动重启、扩容要数小时」换成 MultiSTS + 自定义 controller，先建新 pod 再删旧 pod。
- **Huntress** 用 `AggregatingMergeTree` 加 Materialized View，支撑每天数十亿数据点、数百万端点的 EDR 分析。

## 导读

这是 ClickHouse 每月一期的社区简报，2025 年 4 月号的主线是「版本迭代 + 生态案例」。25.3 的 query condition cache 面向仪表盘和可观测性场景里「过滤条件相同、查询形状不同」的重复扫描；同月的几篇客座文章则分别覆盖了云资产清单、EDR 分析、ClickHouse Cloud 扩缩容改造这些真实负载。读完之后你拿到的不只是更新清单，还有几份「别人踩过什么坑」的一手记录，比如排序键设计比 JOIN 写法更影响性能、Materialized View 在快照语义上的边界。

---

大家好，欢迎阅读 2025 年 4 月的 ClickHouse 简报！

这个月，我们带来 CloudQuery 使用 ClickHouse 六个月后的体验报告，揭晓 25.3 中强大的新 query condition cache，回顾我们一年的 Rust 开发历程，宣布对 HyperDX 的战略性收购，以及更多内容！

## 本月精选社区成员：Julian LaNeve {#featured-community-member}

本月的精选社区成员是 Astronomer 的 CTO Julian LaNeve。

![0_april.png](https://clickhouse.com/uploads/0_april_f7df5dfe00.png)

在 2023 年 11 月出任 CTO 之前，Julian 在产品团队工作，专注于开发者体验、数据可观测性和开源项目。值得一提的是，他主导发布了 Astronomer 的 Cloud IDE——一个用于编写数据管道的 notebook 工具。

Julian 最近写了一篇博客，讲述 Astronomer 为什么选择 ClickHouse Cloud 来支撑其新的数据可观测性平台 Astro Observe。ClickHouse 能够以快速的查询性能和极低的运维负担处理数十亿条 Airflow 工作流事件，这使它成为他们的首选数据库。Julian 还在 [ClickHouse New York 2024 年 11 月 meetup](https://clickhouse.com/blog/why-astronomer-chose-clickhouse-to-power-its-new-data-observability-platform-astro-observe) 上就同一主题做过分享。

➡️ [在 LinkedIn 上关注 Julian](https://www.linkedin.com/in/julianlaneve/)

## 即将举行的活动 {#upcoming-events}

距离 5 月 29 日在旧金山举办的 [Open House，ClickHouse 用户大会](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)还有一个多月，我们已经开始公布首批演讲嘉宾。

Kevin Weil（OpenAI CPO）和 Martin Casado（Andreessen Horowitz 合伙人）将与 Aaron Katz（ClickHouse CEO）一起进行炉边谈话，讨论面向大规模 AI 的数据基础设施的未来。

Lukas Biewald（Weights & Biases 创始人兼 CEO）也将加入我们，讨论 AI 的未来，以及 ClickHouse 这类高性能数据库在支撑下一代 AI 应用中扮演的角色。

➡️ [注册 Open House](https://clickhouse.com/openhouse?utm_source=marketo&utm_medium=email&utm_campaign=newsletter)

### 全球活动

* [v25.4 社区电话会议](https://clickhouse.com/company/events/v25-4-community-release-call) - 4 月 22 日

### 免费培训

* [ClickHouse Fundamentals - 线上](https://clickhouse.com/company/events/202504-emea-clickhouse-fundamentals) - 4 月 22 日
* [线下 BigQuery to ClickHouse - 雅加达](https://clickhouse.com/company/events/202504-apj-jakarta-inperson-bigquery-to-clickhouse) - 4 月 22 日
* [用 ClickHouse 做可观测性](https://clickhouse.com/company/events/202505-amer-clickhouse-observability) - 5 月 7 日
* [ClickHouse Fundamentals - 线上](https://clickhouse.com/company/events/clickhouse-fundamentals) - 5 月 13 日
* [线下 ClickHouse Developer Fast Track - 慕尼黑](https://clickhouse.com/company/events/202505-emea-munich-inperson-developer-fast-track) - 5 月 14 日
* [ClickHouse Developer Training - 线上](https://clickhouse.com/company/events/202505-amer-clickhouse-developer) - 5 月 21 日

### AMER 地区活动

* [丹佛 ClickHouse Meetup](https://www.meetup.com/clickhouse-denver-user-group/events/306934991/) - 4 月 23 日

### EMEA 地区活动

* [AWS Summit 2025，伦敦](https://clickhouse.com/company/events/04-2025-aws-london) - 4 月 30 日
* [AWS Summit 2025，波兰](https://clickhouse.com/company/events/202505-EMEA-Poland-AWS-Summit-MeetingRequests) - 5 月 6 日
* [伦敦 ClickHouse Meetup](https://www.meetup.com/clickhouse-london-user-group/events/306047172/) - 5 月 13 日
* [慕尼黑 ClickHouse Happy Hour](https://clickhouse.com/company/events/202505-EMEA-Munich-HappyHour) - 5 月 14 日
* [伊斯坦布尔 ClickHouse Meetup](https://www.meetup.com/clickhouse-turkiye-meetup-group/events/306978337/) - 5 月 14 日

### APAC 地区活动

* [雅加达 ClickHouse Meetup - AI Night！](https://www.meetup.com/clickhouse-indonesia-user-group/events/306973747/) - 4 月 22 日
* [AWS Summit 班加罗尔](https://aws.amazon.com/events/summits/bengaluru/) - 5 月 7-8 日
* [AWS Summit 香港](https://aws.amazon.com/events/summits/hongkong/) - 5 月 8 日
* [Data Engineering Summit](https://des.analyticsindiamag.com/)，班加罗尔 - 5 月 15-16 日

## 25.3 版本 {#release}

![1_april.png](https://clickhouse.com/uploads/1_april_706d25bab0.png)

25.3 版本里我最喜欢的功能是 [query condition cache](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)，它缓存匹配 `WHERE` 子句的数据范围。在仪表盘或可观测性场景中，多条查询整体形状不同、但过滤条件相同时，这个功能非常有用。

这个版本还加入了对 AWS Glue 和 Unity catalog 的读取支持、新的数组函数，以及外部数据的自动并行化。最后，JSON 数据类型现在已可用于生产环境！

➡️ [阅读发布博客](https://clickhouse.com/blog/clickhouse-release-25-03)

> 💡 **译注**：query condition cache 缓存的不是查询结果，而是「某个数据范围（granule）是否满足这个过滤条件」的判定。ClickHouse 按列扫描、以 granule 为单位读取，同一个 `WHERE` 条件往往会在很多条查询里重复出现——比如仪表盘上同一个时间窗、同一个 `service_name`，只是聚合维度和 `SELECT` 列表不同。没有这个缓存，每次都要重新评估主键索引、重新解压那些注定不匹配的 granule；有了它，重复的过滤代价被摊掉，省下的是 I/O 与解压，而不是计算。它和 query cache（按整条查询文本缓存结果）互补而非替代：前者粒度更细、命中面更宽，后者只对完全相同的查询有效。

## CloudQuery 使用 ClickHouse 六个月（好的、坏的与意想不到的） {#six-months-clickhouse}

![2_april.png](https://clickhouse.com/uploads/2_april_e9f4a4925d.png)

Herman Schaaf 和 Joe Karlsson 分享了他们六个月来把 ClickHouse 作为云资产清单数据库后端的经验。

他们的关键洞察包括：理解参考数据什么时候该用 JOIN、什么时候该用字典；为查询性能正确设计排序键有多关键；Materialized View 的局限促使他们自建 snapshot 表；以及 ClickHouse 在日志和可观测性数据上出人意料的多面性。

尽管遇到了一些挑战，CloudQuery 发现 ClickHouse 确实兑现了它在速度与可扩展性上的承诺，支撑起了他们的云治理平台。

➡️ [阅读博客](https://www.cloudquery.io/blog/six-months-with-clickhouse-at-cloudquery)

## ClickHouse 的 Rust 一年 {#year-of-rust}

![3_april.png](https://clickhouse.com/uploads/3_april_b8aa814052.png)

ClickHouse 的 CTO Alexey Milovidov 写了一篇关于把 Rust 集成进代码库的博客。

这个计划从 BLAKE3、PRQL 这类小部件起步（其中有社区成员的贡献），之后才实现 Delta Lake 支持这样更实用的功能。

在这一路上，团队解决了许多技术挑战，包括构建系统集成、sanitizer 兼容性、交叉编译问题，以及符号体积膨胀。

➡️ [阅读博客](https://clickhouse.com/blog/rust)

## 用 ClickHouse 实现可扩展的 EDR 高级 agent 分析 {#scalable-edr-analytics}

![7_april.png](https://clickhouse.com/uploads/7_april_c5df7e0bec.png)

Huntress 采用 ClickHouse 增强了其 EDR 分析能力。借助 ClickHouse，他们每天能在数百万个端点上处理数十亿个数据点，同时保持快速的查询性能。

这套实现借助 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 和 [Materialized Views](https://clickhouse.com/docs/materialized-view/incremental-materialized-view) 来高效监控 agent 的健康与稳定性。

➡️ [阅读博客](https://www.huntress.com/blog/scalable-edr-advanced-agent-analytics-with-clickhouse)

## ClickHouse 收购 HyperDX：开源可观测性的未来 {#clickhouse-hyperdx}

![4_april.png](https://clickhouse.com/uploads/4_april_f55fe2c585.png)

ClickHouse 已收购 HyperDX——一个完全开源、构建在 ClickHouse 之上的可观测性平台。

这次收购增强了我们为开发者和企业提供高效、可扩展可观测性方案的能力。把 HyperDX 的 UI 和 session replay 能力与 ClickHouse 的数据库性能结合起来，我们在强化自己的开源可观测性产品线。

➡️ [阅读博客](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability)

## Make Before Break——ClickHouse Cloud 更快的扩缩容机制 {#make-before-break}

![5_april.png](https://clickhouse.com/uploads/5_april_bafbeed1b7.png)

Jayme Bird 和 Manish Gill 写了一篇博客，介绍 ClickHouse Cloud 引入的「Make Before Break」（MBB）扩缩容方式，用来解决此前扩容方法的局限。

最初，ClickHouse Cloud 用单个 StatefulSet 管理所有 server 副本，扩缩容时需要滚动重启，可能耗时数小时。MBB 的思路是在删除旧 pod 之前先创建具有目标资源的新 pod，从而消除扩缩容期间的停机。

这要求开发出 MultiSTS 架构：每个 pod 由自己的 StatefulSet 管理，并用自定义 Kubernetes controller 编排迁移。尽管技术挑战不小，团队还是成功把整个集群迁移到新架构，显著缩短了扩缩容时间、减少了客户受到的影响。

➡️ [阅读博客](https://clickhouse.com/blog/make-before-break-faster-scaling-mechanics-for-clickhouse-cloud)

## 快速阅读 {#quick-reads}

* Hossein Kohzadi 写了一篇博客，讲解[如何在 .NET 应用中使用 ClickHouse](https://itnext.io/integrating-clickhouse-with-net-a-comprehensive-guide-to-blazing-fast-analytics-3e178503d54e)。
* Roman Ianvarev [介绍 QuerySight](https://medium.com/@rianvarev/introducing-querysight-a-query-driven-approach-to-data-warehouse-development-5f29b4bde4be)——一个分析 ClickHouse 查询日志、并为你的 dbt 项目给出智能优化建议的命令行工具。
* Raj Kantaria [简要介绍了 Anthropic 的 Model Context Protocol](https://medium.com/@kantariyaraj/talk-to-your-database-with-mcp-88cf2468851d)，以 ClickHouse MCP Server 为例。
* Tom Schreiber 带我们走过[用 BlueSky 数据集加速 ClickHouse 上的 JSON 查询](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards)。
* Keshav Agrawal 用 [Go、Kafka、ClickHouse 和 Apache Superset 搭了一个实时数据管道](https://www.akitmcs.com/post/building-a-real-time-data-pipeline-with-go-kafka-clickhouse-and-apache-superset)。

## 本月最佳帖子 {#post-of-the-month}

这个月我最喜欢的帖子来自 [Andi Pangeran](https://x.com/A_Pangeran)，他一直在试用 ClickHouse 从 Delta Lake catalog 读取数据的能力。

![6_april.png](https://clickhouse.com/uploads/6_april_c0fe0f49cb.png)

➡️ [阅读帖子](https://x.com/A_Pangeran/status/1904807887463211506)

---

## 总结

- **25.3 的 query condition cache 是「跨查询复用过滤判断」**：它缓存 granule 级的匹配结果，与结果缓存正交；过滤条件稳定、查询形状多变的仪表盘负载最受益。
- **JSON 数据类型转生产可用**是这个版本的分水岭：半结构化数据不必再为了可查询性强行拆列或塞进字符串。
- **写 ClickHouse 的性能瓶颈往往不在 SQL 写法**：CloudQuery 的经验说明排序键设计与去规范化（字典 vs JOIN）的影响更大。
- **Materialized View 不是万能的快照**：需要按时间点固化结果时，自建 snapshot 表是更可控的选择。
- **扩缩容的代价可以被架构消掉**：MBB 用「先建后删」把停机换成资源冗余，代价是需要一套能编排 pod 生命周期的 controller。
- **开源可观测性这条线上，ClickHouse 正在把存储优势向产品层延伸**：收购 HyperDX 补的正是 UI 与会话回放这一环。
