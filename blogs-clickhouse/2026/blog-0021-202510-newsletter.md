# ClickHouse 2025 年 10 月简报

> 原文标题：October 2025 newsletter
> 原文链接：https://clickhouse.com/blog/202510-newsletter
> 发布日期：2026-07-30
> 原文作者：Mark Needham

---

## 核心要点

- **25.9** 把 text index 从 FST 结构整体重写为围绕 skip index granule 的流式设计，查询分析时不再需要把大块数据读进内存。
- 25.9 引入自动全局 join 重排（automatic global join reordering），在 TPC-H 基准上取得 **1450 倍**加速；同时带来 streaming secondary indices，消除二级索引的启动等待。
- Geocodio 从 MariaDB 迁到 ClickHouse，处理每月数十亿次地理编码请求；行级直插触发 `TOO_MANY_PARTS`，最终架构改为 Kafka + Vector 攒批后写入 ClickHouse Cloud。
- Laravel Nightwatch 上线 24 小时涌入 **5300** 名用户、首日处理 **5 亿**事件，dashboard 平均延迟 **97ms**；压测中 Amazon MSK Express broker 扛住每秒 **100 万+** 事件。
- ClickHouse Cloud 提供托管版 DataLakeCatalog，beta 阶段支持 AWS Glue 与 Databricks Unity Catalog，可在单条查询里联邦访问多种 catalog。
- Auditzy 把数据处理从 PostgreSQL 迁到 ClickHouse，性能提升 **33 倍**；Logalarm SIEM 换掉 Elasticsearch 后存储下降 **70–85%**。

## 导读

这是 ClickHouse 每月一期的社区简报，2025 年 10 月号的主线是 25.9 版本，其中最值得关注的是 text index 的推倒重写：旧实现基于 FST，新实现围绕 skip index granule 做成流式结构，直接改变了「查文本要先把索引读进内存」这个前提。同月还攒了几篇典型的落地故事——Geocodio 从 MariaDB 迁出后在 `TOO_MANY_PARTS` 上栽了一跤，Laravel Nightwatch 上线首日就扛住 5 亿事件，以及一篇关于「嵌套 JSON 数据怎么建模才不毁掉列存性能」的方法论文章。读完你能判断这几件事里哪些值得回原文深读，也能看清 ClickHouse 社区这个月在关心什么。

---

大家好，欢迎阅读 2025 年 10 月的 ClickHouse 简报！

这个月我们带来了新的 text index、请求日志从百万级扩到十亿级的经验、为 OLAP 建模脏数据的思路、从 ClickHouse Cloud 查询 lakehouse 的方法，以及更多内容！

## 本月精选社区成员：Mayank Joshi {#featured-community-member}

本月的精选社区成员是 Auditzy 的联合创始人兼 CTO Mayank Joshi。

![image6.png](https://clickhouse.com/uploads/image6_15dde934cf.png)

Auditzy 是一个 SaaS 平台，提供覆盖性能、SEO、可访问性与安全分析的网站全面审计。自 2022 年起，他们持续开发工具，为技术与非技术用户提供技术洞察，帮助团队监控网站健康度并基于数据做改进。

在扩展 Auditzy 的数据处理能力时，他们从 PostgreSQL 迁移到了 ClickHouse，取得 **33 倍**的性能提升。Mayank 在 2025 年 7 月的孟买 ClickHouse meetup 上分享了这次迁移的故事，并[为 ClickHouse 社区写了一篇博文](https://clickhouse.com/blog/auditzy-33x-faster-clickhouse-vs-postgres)，文中详述了 Postgres 的瓶颈所在，以及 ClickHouse 超快、可扩展架构带来的收益。

➡️ [在 LinkedIn 上关注 Mayank](https://www.linkedin.com/in/themayankjoshi/)

## 即将举行的活动 {#upcoming-events}

### Open House 路演

Open House 路演还剩最后一场，地点在我们的总部城市阿姆斯特丹，时间是 10 月 28 日！

活动包含主题演讲、深度技术分享、现场演示，以及与 ClickHouse 创建者、开发者和用户面对面的 AMA 环节，当然也少不了和社区交流的机会。

我们的 CTO Alexey Milovidov、开发者关系高级总监 Tyler Hannan，以及工程团队的成员都会到场，欢迎来打个招呼！

➡️ [报名 10 月 28 日的阿姆斯特丹用户大会](https://clickhouse.com/company/events/202510-amsterdam-open-house)

### 全球活动

* [v25.10 社区电话会议](https://clickhouse.com/company/events/v25-10-community-release-call) - 10 月 30 日
* [用 ClickStack 实现可观测性现代化：简化、加速、创新](https://clickhouse.com/company/events/202510-EMEA-Webinar-ClickStack-French)（法语）- 10 月 29 日
* [下一代 Lakehouse 技术栈：ClickHouse 性能、Iceberg Catalog 与治理](https://clickhouse.com/company/events/202510-EMEA-Webinar-Iceberg-German)（德语）- 10 月 29 日
* [ClickStack 介绍：ClickHouse 上可观测性的未来](https://clickhouse.com/company/events/202511-intro-clickstack-amer) - 11 月 4 日

### 线上培训

* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202510-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 10 月 28 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202510-AMER-Real-time-Analytics-with-ClickHouse-Level2) - 10 月 30 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202510-AMER-Real-time-Analytics-with-ClickHouse-Level3) - 10 月 31 日
* [ClickHouse 查询优化工作坊](https://clickhouse.com/company/events/202511-amer-emea-query-optimization) - 11 月 5 日
* chDB：用 ClickHouse 和 Python 做数据分析 - 11 月 12 日
* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202511-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 11 月 19 日
* [用 ClickHouse 做实时分析：Level 1](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level1) - 12 月 2 日
* [用 ClickHouse 做实时分析：Level 2](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level2) - 12 月 3 日
* [用 ClickHouse 做实时分析：Level 3](https://clickhouse.com/company/events/202512-AMER-Real-time-Analytics-with-ClickHouse-Level3) - 12 月 4 日
* [用 ClickStack 做大规模可观测性](https://clickhouse.com/company/events/202512-AMER-Observability-at-Scale-with-ClickStack) - 12 月 10 日

### AMER 地区活动

* [波士顿 ClickHouse Meetup](https://clickhouse.com/company/events/202509-amer-bo-meetup) - 9 月 19 日
* [线下培训：用 ClickHouse 做实时分析，圣保罗](https://clickhouse.com/company/events/202511-LATAM-Real-time-Analytics-with-ClickHouse) - 11 月 4 日
* [亚特兰大线下培训——用 ClickStack 做大规模可观测性](https://clickhouse.com/company/events/202511-in-person-Atlanta-Observability-at-Scale-ClickStack) - 11 月 10 日
* [House Party, The SQL](https://clickhouse.com/houseparty/the-sql)，拉斯维加斯 - 12 月 2 日

### EMEA 地区活动

* [阿姆斯特丹用户大会](https://clickhouse.com/company/events/202510-amsterdam-open-house) - 10 月 28 日
* [ClickHouse Deep Dive 第一部分线下培训](https://clickhouse.com/company/events/202510-in-person-clickhouse-deep-dive-part-1)（阿姆斯特丹）- 10 月 28 日
* [BigData & AI World 马德里](https://www.techshowmadrid.es/en/big-data-ai-world) - 10 月 29–30 日
* [ClickHouse 主办的塔林 AI Night](https://luma.com/event/manage/evt-iaVxW6AdEaFzKSD) - 10 月 30 日
* [Gartner IT 巴塞罗那](https://www.gartner.com/en/conferences/emea/symposium-spain) - 11 月 10–13 日
* [ForwardData 巴黎（Data&AI）](https://www.forward-data-conference.com/en) - 11 月 24 日
* [巴黎 Monitoring Day](https://www.be4data.com/) - 11 月 25 日
* [ClickHouse Meetup 华沙](https://www.meetup.com/clickhouse-poland-user-group/events/311309076/?eventOrigin=network_page) - 11 月 26 日

### APAC 地区活动

* [Data & AI Summit 印尼](https://vdac.vn/pages/indonesia-30-october-2025) - 10 月 30 日
* [Coalesce 悉尼](https://www.getdbt.com/events/roadshow/coalesce-in-sydney) - 11 月 6 日
* [Coalesce 墨尔本](https://www.getdbt.com/events/roadshow/coalesce-in-melbourne) - 11 月 11 日
* [Laracon.au](https://laracon.au/) - 11 月 13–14 日

## 25.9 版本 {#release}

![image7.png](https://clickhouse.com/uploads/image7_ec1f65c362.png)

ClickHouse 25.9 里我最喜欢的功能是彻底重写的 text index。新架构放弃了此前基于 FST 的实现，转而采用围绕 skip index granule 组织的、对流式写入友好的设计，从而提升了查询分析效率，并且不再需要把大块数据加载进内存。

这个版本还引入了自动全局 join 重排，在 TPC-H 基准上取得 **1450 倍**加速；流式二级索引（streaming secondary indices）消除了启动阶段的等待；数据湖支持也进一步扩展，包括对 Apache Iceberg 的增强。

➡️ [阅读版本发布博文](https://clickhouse.com/blog/clickhouse-release-25-09)

## 用 ClickHouse、Kafka 与 Vector 把请求日志从百万级扩展到十亿级 {#scaling-request-logging}

![image8.png](https://clickhouse.com/uploads/image8_22f491bb62.png)

据 TJ Miller 的技术长文所述，Geocodio 从 MariaDB 迁移到 ClickHouse，以承载每月数十亿次地理编码请求——原因是他们所用已废弃的 TokuDB 引擎已经跟不上规模了。最初的方案撞上了 ClickHouse 新手常犯的一个问题：行级直插导致 `TOO_MANY_PARTS` 错误，系统来不及把生成的 part 合并掉。

在向 Honeybadger 团队（他们已经为自己的分析平台成功落地 ClickHouse）请教后，Miller 明白了 ClickHouse 的关键要求是批量处理记录。最终架构用 Kafka 和 Vector 先聚合数据，再写入 ClickHouse Cloud；同时借助 feature flag 让两套系统并行运行、互相校验，从而实现零停机迁移。

{{< figure src="/images/posts/clickhouse/blog-0021-202510-newsletter/01-flow.svg" caption="Geocodio 的写入链路改造：把「应用直插」换成 Kafka 缓冲 + Vector 攒批，单次 INSERT 从一行变成一整批，part 的生成速度才会低于合并速度。" >}}

> 💡 **译注**：`TOO_MANY_PARTS` 的根因在 ClickHouse 的存储模型——每次 `INSERT` 都会在磁盘上生成一个新的 part 目录，后台线程再异步把它们合并成更大的 part。逐行插入等于每次只写几 KB 却生成一个 part，合并速度追不上生成速度，就会撞上默认的 part 数量上限并报错。所以写入侧的正确做法始终是「客户端攒批」：要么在应用里控制每批几万到几十万行，要么像 Geocodio 这样交给 Kafka + Vector 做缓冲，而不是靠调大 `parts_to_throw_insert` 硬扛。

➡️ [阅读博文](https://www.geocod.io/code-and-coordinates/2025-10-02-from-millions-to-billions/)

## 只要在 catalog 里，就能查：ClickHouse Cloud 中的 DataLakeCatalog 引擎 {#datalakecatalog}

![image5.png](https://clickhouse.com/uploads/image5_c5942ed537.png)

Tom Schreiber 的指南介绍了 ClickHouse Cloud 现已提供托管的 DataLakeCatalog 能力，把 lakehouse 特性带进云服务，并在 beta 阶段集成了 AWS Glue 与 Databricks Unity Catalog 支持。

这项云服务免去了自行管理 catalog 集成的运维复杂度，同时复用同一条高性能执行路径——它统一处理 MergeTree、Iceberg 与 Delta Lake 数据。它还能从 catalog 元数据中自动发现并查询 Iceberg 和 Delta Lake 表，支持完整的 Iceberg v2 特性以及与 Delta Lake 的完全兼容。

在这些近期改进的基础之上——重建的 Parquet 处理、增强的缓存、优化的元数据层——托管版 DataLakeCatalog 让用户能在单条查询里跨多种 catalog 类型做联邦查询。

➡️ [阅读博文](https://clickhouse.com/blog/query-your-catalog-clickhouse-cloud)

## Laravel Nightwatch 如何用 Amazon MSK 与 ClickHouse Cloud 实时处理数十亿条可观测性事件 {#laravel-nightwatch}

![image4.png](https://clickhouse.com/uploads/image4_60915058f7.png)

Laravel Nightwatch 的可观测性平台上线成绩相当亮眼：24 小时内涌入 **5300** 名用户，首日处理 **5 亿**条事件，dashboard 平均延迟 **97ms**。Laravel 团队用 Amazon MSK 与 ClickHouse Cloud 构成双数据库架构，把事务型负载（Amazon RDS for PostgreSQL）与分析型负载（ClickHouse Cloud）分开，才撑住了这个规模。

技术底座包括 Amazon MSK Express broker，在压测中可处理每秒超过 **100 万**条事件；ClickPipes 集成则省掉了自建 ETL 管道的麻烦。相比传统行式数据库，ClickHouse 的列式架构带来 **100 倍**的查询性能和 **90%** 的存储节省，使得在数十亿条可观测性事件上做亚秒级查询成为可能。

➡️ [阅读博文](https://aws.amazon.com/blogs/big-data/how-laravel-nightwatch-handles-billions-of-observability-events-in-real-time-with-amazon-msk-and-clickhouse-cloud/)

## OLAP On Tap：解开你的「嵌套」结（或者说，为 OLAP 建模脏数据）{#olap-on-tap}

![image2.png](https://clickhouse.com/uploads/image2_f6f62102bb.png)

Johanan Ottensooser 讨论了一个根本性张力：高效的数据采集需要嵌套、可变的 JSON，而 OLAP 的性能要求是可预测、有明确类型的列。Johanan 展示了那些在上游看起来合理的模式——比如带可变 metadata 的灵活事务 schema——如何变成列式引擎的性能杀手，因为列存依赖 SIMD 运算和低基数过滤。

由此浮现出三种 ClickHouse 解法：

* 扁平化的明细行表，加上物化的订单视图，为分析提供稳定结构
* `Nested()` 列，用于元素数量可变但结构一致的数组
* `JSON` 列，配合物化的热路径，应对持续演进的 schema

核心原则是：建表应当依据**查询粒度与访问模式**，而不是源数据的结构，从而把解析复杂度从查询时挪到写入时，换来最优的分析性能。

➡️ [阅读博文](https://www.linkedin.com/pulse/olap-tap-untangle-your-birds-nestedness-modeling-data-ottensooser-axnhc/)

## 快速阅读 {#quick-reads}

* [Logalarm SIEM 从 Elasticsearch 迁移到 ClickHouse](https://medium.com/logalarm-devs/from-elasticsearch-to-clickhouse-why-we-migrated-logalarm-siem-c0a8373e1809)，以突破数十亿条日志事件带来的扩展瓶颈，实现 **70–85%** 的存储下降和亚秒级查询，同时解决了数据一致性问题。
* [这篇 AWS 博文](https://aws.amazon.com/blogs/big-data/seamlessly-integrate-data-on-google-bigquery-and-clickhouse-cloud-with-aws-glue/)演示了如何用 AWS Glue ETL 把数据从 Google BigQuery 迁移到 AWS 上的 ClickHouse Cloud，借助内置的 ClickHouse marketplace 连接器免去自写集成脚本。
* [Stromfee.AI 上线了一个平台](http://Stromfee.AI)，把 ClickHouse 数据库与 MQTT IoT 数据分析、Langchain MCP（Multimodal Conversation Protocol）结合起来，做成可交互的 AI 虚拟形象，作为数据分析的对话式界面。
* Furkan Kahvec 的研究展示了[在 ClickHouse 的 `argMax` 函数与 `FINAL` 修饰符之间动态选择的方案](https://medium.com/insiderengineering/clickhouse-query-optimization-argmax-vs-final-50c710a1a7f3)：依据过滤选择性来选，最高带来 **40%** 的性能提升和 **9 倍**的内存占用下降。
* [Parade 的指南](https://medium.com/@parade4940/building-a-modern-analytics-extension-for-your-software-e6dbac8254be)演示了如何用开源工具搭建现代分析扩展：ClickHouse 做快速分析、Apache Superset 做可视化、dlt 做数据管道，从而把事务型应用变成分析能力强大的平台。
* [Dmitry Bogdanov 的动手教程](https://medium.com/@dmitry.bogdanov/industrial-data-and-ai-crash-course-part-2-nano-data-platform-ade2bec8a738)用 Kafka 做流式传输、ClickHouse 做时序存储、Metabase 做可视化，构建了一个容器化的「Nano Data Platform」，用来处理来自模拟风力发电机的工业 IoT 数据。

## 视频角 {#video-corner}

* ClickHouse CEO Aaron Katz [接受了 theCUBE + NYSE Wired 的 Mixture of Experts 系列采访](https://clickhouse.com/videos/aaron-katz-thecube-siliconangle)。
* ClickHouse 产品与技术总裁 Yury Izrailevsky [做客 Open Source Startup Podcast](https://creators.spotify.com/pod/profile/ossstartuppodcast/episodes/E182-The-Rise-of-ClickHouse-e3992rl?$web_only=true)。访谈中 Yury 解释了 ClickHouse 的列式架构与性能优化如何支撑 PB 级处理、毫秒级查询。
* Mark Needham 做了三个视频，讲 ClickHouse 可观测性的三个典型用例：[OpenAI](https://clickhouse.com/videos/petabyte-scale-observability-openai)、[Tesla](https://clickhouse.com/videos/tesla-observability) 和 [Anthropic](https://clickhouse.com/videos/anthropic-observability-at-scale)。
* Mark 还做了一个视频，演示[如何从 ClickHouse 写入 Apache Iceberg](https://clickhouse.com/videos/apache-iceberg-inserts)。

## 总结

- **25.9 的 text index 重写是本月最实质的变化**：从 FST 换成基于 skip index granule 的流式结构，换来的是「查询时不必把索引大块读进内存」，对全文检索类负载的内存曲线影响最大。另外自动全局 join 重排给出的 1450 倍是 TPC-H 基准下的上限值，真实业务查询的收益取决于 join 形状。
- **`TOO_MANY_PARTS` 是迁移 ClickHouse 时最常见的一道坎**，Geocodio 的案例说明解药在写入侧攒批（Kafka + Vector），而不是在服务端调参数硬扛；配合 feature flag 双写校验则把「换数据库」这件事变成了可回滚的操作。
- **双数据库分工已经是被反复验证的架构**：Laravel Nightwatch 用 RDS 承接事务、ClickHouse 承接分析，首日 5 亿事件、97ms 平均 dashboard 延迟说明这条路在冷启动阶段也站得住。
- **建模要按查询粒度而不是源数据结构**：嵌套/可变 JSON 在上游方便，到了列存就是性能杀手；三种解法（扁平明细表 + 物化视图、`Nested()`、`JSON` + 物化热路径）本质都是把解析成本前移到写入时。
- **托管 DataLakeCatalog 把 lakehouse 集成变成配置项**，并且与 MergeTree、Iceberg、Delta Lake 走同一条执行路径，这意味着跨 catalog 联邦查询不再需要单独的数据搬迁流程。

一句话概括：这个月的简报里没有颠覆性的新概念，但 25.9 的索引重写、`TOO_MANY_PARTS` 的教训和「按查询建模」的方法论，正好对应了从「能跑」到「跑得稳」的三道关。
