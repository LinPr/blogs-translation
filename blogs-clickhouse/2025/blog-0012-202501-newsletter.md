# 2025 年 1 月简报

> 原文标题：January 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202501-newsletter
> 发布日期：2025-01-14

---

## 核心要点

- **24.12** 是 2024 年最后一个版本，新增 Apache Iceberg REST catalog 支持与 schema evolution；Apache Iceberg 联合创建者 Daniel Weeks 做客 24.12 社区电话会议。
- 24.12 还包含 Enum 易用性改进、按列倒序排序表的实验性特性、把 JSON 子列用作表主键、JOIN 自动重排序与 JOIN 表达式优化。
- Skool 的 Jason Anderson 本月成为精选社区成员：该平台从 Postgres 迁到 ClickHouse，日处理 **1 亿+** 行，查询依旧很快。
- ClickHouse PME 团队连发两篇 Medallion 架构文章，其中 Bluesky 数据集一篇直面畸形时间戳与大量重复记录。
- Triple Whale 的 Jesse Grodman 给出高分区表批量导入的避坑路径：先在 ClickHouse 外按分区键排序，再写入。
- 25.1 版本社区电话会议定于 **1 月 28 日**；1–2 月还有多场免费培训与线下 meetup。

## 导读

这是 ClickHouse 2025 年的第一期月报，把上个月的产品进展与社区产出串成一条线：24.12 版本把 Apache Iceberg 的 REST catalog 与 schema evolution 收进主线，意味着 ClickHouse 读湖上表的方式正式对齐开放标准，而不是各家自定义。围绕这条主线，月报还推荐了四篇值得一读的实践文章——自建产品分析平台、高分区表的批量写入优化、Langfuse 的基础设施重设计，以及把 Medallion 架构落到实时数仓和 Bluesky 脏数据上的两次尝试。如果你只想知道「这个月 ClickHouse 生态发生了什么」，看完核心要点与 24.12 一节即可；如果你想找可复用的建模范式，Medallion 那两篇是重点。

---

## 本期内容

- 精选社区成员
- 即将举行的活动
- 24.12 版本
- 用 ClickHouse 搭建产品分析方案
- 优化分区表的批量插入
- 从零到规模：Langfuse 的基础设施演进
- 用 ClickHouse 构建 Medallion 架构
- 为 Bluesky 数据构建 Medallion 架构
- 速读
- 视频角
- 本月最佳帖子

## 精选社区成员

本月的精选社区成员是 [Jason Anderson](https://www.linkedin.com/in/andersonljason/)，社区平台 Skool 的数据负责人。

![featured-member-202501.png](https://clickhouse.com/uploads/featured_member_202501_664885507d.png)

Jason Anderson 是一位经验丰富的数据与技术专家，在带领团队、构建数据驱动方案方面积累深厚。他此前担任 Mythical Games 的数据负责人与 Comp Three 的合伙人，专注于机器学习、分析与云架构。他的职业经历还包括在 IBM 与 PolySat 的岗位，参与过云服务与卫星软件开发。

Jason 最近[在 ClickHouse 洛杉矶 meetup 上分享了他为 Skool 做的工作](https://clickhouse.com/videos/skools-journey-with-clickhouse)。他讲解了团队如何从 Postgres 迁移到 ClickHouse，在日处理 1 亿+ 行的同时保持极快的查询速度。另有一篇[博客文章更详细地介绍了 Skool 对 ClickHouse 的使用](https://clickhouse.com/blog/how-skool-uses-clickhouse-for-observability-behavioral-analytics)。

[在 LinkedIn 上关注 Jason](https://www.linkedin.com/in/andersonljason?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter)

## 即将举行的活动

**全球活动**

- [25.1 版本发布电话会议](https://clickhouse.com/company/events/v25-1-community-release-call?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter) —— 1 月 28 日

**免费培训**

- [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202501-emea-query-optimization?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter) —— 1 月 22 日
- [用 ClickHouse 做可观测性](https://clickhouse.com/company/events/202501-amer-clickhouse-observability?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter) —— 1 月 29 日
- [ClickHouse 开发者线下培训 — 英国伦敦](https://clickhouse.com/company/events/202502-emea-london-inperson-clickhouse-developer?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter) —— 2 月 4–5 日
- [ClickHouse 线下培训](https://clickhouse.com/company/events/202502-emea-dubai-inperson-clickhousetraining?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter) —— 2 月 10 日
- [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202502-apj-query-optimization?utm_source=clickhouse&utm_medium=email&utm_campaign=202501-newsletter)（APJ 友好时段）—— 2 月 12 日

**EMEA 活动**

- [伦敦 meetup](https://www.meetup.com/clickhouse-london-user-group/events/305146729/) —— 2 月 5 日
- [迪拜 meetup](https://www.meetup.com/clickhouse-dubai-meetup-group/events/303096989/) —— 2 月 10 日

**APAC 活动**

- [阿里巴巴开发者峰会雅加达站](https://www.alibabacloud.com/en/events/alibabacloud-developer-summit-2025?_p_lc=1) —— 1 月 21 日
- [东京 meetup](https://www.meetup.com/clickhouse-tokyo-user-group/events/305126993/) —— 1 月 23 日
- [孟买 meetup](https://www.meetup.com/clickhouse-mumbai-user-group/events/305497320/) —— 2 月 1 日
- [班加罗尔 meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/305497951/) —— 2 月 8 日
- [东京开发者峰会](https://event.shoeisha.jp/devsumi/20250213) —— 2 月 13–14 日

## 24.12 版本

![release-24.12.png](https://clickhouse.com/uploads/release_24_12_1cf63e9515.png)

2024 年的最后一个版本引入了对 Iceberg REST catalog 与 schema evolution 的支持。[Daniel Weeks](https://www.linkedin.com/in/daniel-weeks-a1946860/)，Apache Iceberg 的联合创建者，作为嘉宾出现在 24.12 社区电话会议中，别忘了[看回放](https://www.youtube.com/watch?v=bv-ut-Q6vnc)。

此外还有 Enum 的易用性改进、一项按列倒序排序表的实验性特性、把 JSON 子列用作表主键、JOIN 自动重排序、JOIN 表达式优化等等！

[阅读版本发布文章](https://clickhouse.com/blog/clickhouse-release-24-12)

> 💡 **译注**：Iceberg REST catalog 的意义在于「解耦」。此前接入 Iceberg 往往要绑定某家 catalog 实现（Hive Metastore、JDBC catalog 等）的专有客户端与依赖，而 REST catalog 把「查表元数据」抽成一个标准 HTTP 接口：ClickHouse 只要会说这套接口，就能发现任何实现了该规范的 catalog 里的表。加上 schema evolution（列增删改后旧数据仍可读），湖上表的元数据才真正成为多引擎共享的公共契约，而不是某个引擎的私有状态。

## 用 ClickHouse 搭建产品分析方案

![building-product-analytics-solution.png](https://clickhouse.com/uploads/building_product_analytics_solution_bfe00baa89.png)

产品分析指的是收集、分析并解读用户如何与产品交互的数据。

Chloé Carasso 负责 ClickHouse 的产品分析，她写了一篇博客讲解我们如何搭建自家的产品分析平台。

Chloe 解释了为什么我们决定自建而不是买现成方案，并对「如果你想走这条路」给出了设计与运维一套 ClickHouse 驱动的分析方案的一些思路。她还分享了自己常用的查询，包括同期群分析（cohort analysis）、用户路径，以及留存/流失的度量。

[阅读博客文章](https://clickhouse.com/blog/building-product-analytics-with-clickhouse)

## 优化分区表的批量插入

![optimizing-bulk-inserts.png](https://clickhouse.com/uploads/optimizing_bulk_inserts_b0f86fdc37.png)

Triple Whale 的软件工程师 [Jesse Grodman](https://www.linkedin.com/in/jesse-grodman) 分享了把数据快速载入一张高度分区的 ClickHouse 表的若干技巧。

他们一开始直接从 S3 文件把数据写进表，结果产生了大量小 [part](https://clickhouse.com/docs/en/parts)，从查询角度看并不理想，还可能触发 [too many parts 错误](https://clickhouse.com/docs/knowledgebase/exception-too-many-parts)。他探索了多种绕开这个问题的办法，包括在摄入查询里顺带按分区键排序——结果撞上了内存溢出。

Jesse 最终发现：在写入 ClickHouse 之前先把数据按分区键排序，效果要好得多。他还尝试了另一种路径：先把数据载入一张未分区的表，再回填到分区表，把排序交给 ClickHouse 自己完成。

[阅读博客文章](https://medium.com/@jgrodman/clickhouse-optimizing-bulk-inserts-for-partitioned-tables-9ea91b3e7c3b)

> 💡 **译注**：为什么「小 part 多」是高分区表的原罪？MergeTree 的每次写入都会落成一个不可变的 part，分区键决定了 part 归属哪个目录；写入时若数据在分区之间交错，同一批数据就会被切成很多个小 part，而查询要按分区目录逐个打开、后台合并线程又追不上产生速度，于是既慢又容易报 `Too many parts`。所以真正的解法不是调大参数，而是让数据在进入 ClickHouse 之前就按分区键聚拢，一次写入只落进少数几个分区。

## 从零到规模：Langfuse 的基础设施演进

![from-zero-to-scale.png](https://clickhouse.com/uploads/from_zero_to_scale_4915d25e1f.png)

[Langfuse](https://langfuse.com/) 是一个开源的 LLM 可观测性平台，曾参加 Y Combinator 2023 年冬季批次。他们产品的初版是用 Next.js、Vercel 和 Postgres 写的。这让发布很快，但在系统需要扩展时问题就来了。

在博客中，他们讲述了自己解决这些问题的历程，其中包含一次大规模的基础设施重构。他们引入 Redis 队列来吸收尖峰的摄入流量，并借助一张 ClickHouse ReplacingMergeTree 表加速分析查询。

[阅读博客文章](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution)

## 用 ClickHouse 构建 Medallion 架构

![building-medallion-ch.png](https://clickhouse.com/uploads/building_medallion_ch_222ec65015.png)

Medallion 架构是一种在 lakehouse 中逻辑组织数据的设计模式。它的目标是让数据在流经架构各层（Bronze ⇒ Silver ⇒ Gold 层表）时，结构逐步改善、质量逐步提升。

ClickHouse 产品营销工程（PME）团队好奇这套架构能否用在 ClickHouse 这样的实时数仓上，于是写了一篇博客描述他们的体验。

[阅读博客文章](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)

## 为 Bluesky 数据构建 Medallion 架构

![building-medallion-bluesky.png](https://clickhouse.com/uploads/building_medallion_bluesky_266c2b5133.png)

在 Medallion 架构的入门文章之后，ClickHouse PME 团队把这套设计模式应用到了社交网络 Bluesky 的数据上。

这份数据集非常适合这次实验：许多记录的时间戳格式错误或本身就是错的，数据集中还充斥着大量重复。

博客给出了应对这些挑战的工作流，把这批数据集组织进 Medallion 架构的三个层级：Bronze、Silver 和 Gold。团队还大量使用了[刚发布的 JSON 类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

[阅读博客文章](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse)

## 速读

- [Hellmar Becker](https://www.linkedin.com/in/hellmarbecker/) 最近加入了 ClickHouse，一直在对产品做各种试炼。他的第一篇博客探索[数组处理函数](https://blog.hellmar-becker.de/2025/01/01/new-years-greetings-from-the-data-cookbook-elf/)，第二篇讲如何在 ClickHouse 里[做线性代数](https://blog.hellmar-becker.de/2025/01/05/clickhouse-data-cookbook-linear-algebra-in-sql/)。
- [Hardik Singh Behl](https://www.linkedin.com/in/hardiksinghbehl/) 探索了[如何把 ClickHouse 集成进 Spring Boot 应用](https://www.baeldung.com/spring-boot-olap-clickhouse-database)。他先配置应用、建立数据库连接，然后执行了几个 CRUD 操作。
- Andrei Tserakhau 演示了如何用开源云原生摄入引擎 Transfer [把数据从 MySQL 迁移到 ClickHouse](https://medium.com/@laskoviymishka/cdc-from-mysql-to-clickhouse-c791fe414fe1)。
- [Shivji kumar Jha](https://www.linkedin.com/in/shivjijha/) 探索了[如何让 Postgres 与 ClickHouse 组成统一的数据管理方案](https://www.linkedin.com/pulse/unified-data-platforms-ft-postgres-clickhouse-shivji-kumar-jha-jylqc/)，在事务可靠性与高速分析之间取得平衡。

## 视频角

- 有两场 ClickHouse 演讲登上了 [All Things Open 2024 大会](https://2024.allthingsopen.org/speakers)。Tanya Bragin 探讨了[开源技术与 datalake 标准如何通过提供单体云数仓之外的替代方案来改造现代数据栈](https://clickhouse.com/videos/all-things-open-open-source-cloud-datawarehouse)。
- Zoe Steinkamp 讲解了[列式数据库如何凭借优于传统行式系统的性能，正在革新数据仓库与分析](https://clickhouse.com/videos/all-things-open-columnar-storage)。Zoe 还演示了如何用 Apache Arrow、Parquet 和 Pandas 等工具构建高效的分析应用，同时降低成本、提升查询性能。
- Mark 讲解了 [ClickHouse 的多种部署模式](https://www.youtube.com/watch?v=EOXEW_-r10A&t=5s)，包括 ClickHouse Server、clickhouse-local 和 chDB。
- Avi Press 讲解了 Scarf 如何[构建一条 ClickHouse 支撑的数据管道，每天处理约 25GB 数据、5000 万个事件](https://clickhouse.com/videos/open-source-scarf)。

## 本月最佳帖子

本月我们最喜欢的帖子来自 [Dmytro Shevchenko](https://x.com/dschewchenko1/status/1872671222569271573)：

![post-of-month-202501.png](https://clickhouse.com/uploads/post_of_month_202501_cb6b65fa1c.png)

[阅读帖子](https://x.com/dschewchenko1/status/1872671222569271573)

## 总结

- **版本主线**：24.12 把 Iceberg REST catalog 与 schema evolution 收进主线，同时带来 JOIN 自动重排序、JOIN 表达式优化、JSON 子列作主键等多项执行层改进；倒序排序表仍是实验特性。
- **选型参考**：Skool 从 Postgres 迁移后日处理 1 亿+ 行，Langfuse 用 Redis 队列吸收尖峰、用 ReplacingMergeTree 加速分析，两个案例都指向同一结论——把写入与查询的路径分开设计。
- **写入陷阱**：高分区表从对象存储直写会产生海量小 part，进而触发 `Too many parts`；正确做法是在进入 ClickHouse 之前按分区键完成排序，而不是在摄入 SQL 里临时 `ORDER BY`（后者会 OOM）。
- **建模范式**：Medallion 的 Bronze/Silver/Gold 分层并非 lakehouse 专属，实时数仓同样可用；Bluesky 那篇的价值在于它演示了如何在脏数据（畸形时间戳、大量重复）上落地分层，而不是只画一张漂亮的架构图。
- **适用边界**：这些都是 2025 年初的版本状态，具体语法与开关项请以当前版本的官方文档为准；月报里的活动日期均已过期，仅作历史参考。
