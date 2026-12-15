# ClickHouse 2024 年 8 月通讯

> 原文标题：August 2024 newsletter
> 原文链接：https://clickhouse.com/blog/202408-newsletter
> 发布日期：2024-08-22
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 与专注 Postgres 的 CDC 厂商 **PeerDB** 合并，用户从此可以「一键」把数据从事务库同步到分析库。
- **24.7** 版本带来三项连接性能改进：ASOF join 的完整排序合并算法、更快的并行 hash join，以及高选择性过滤下「按序读取」算法的优化；另增物化视图去重、自动命名元组与 `percent_rank` 窗口函数。
- `largestTriangleThreeBuckets`（2023 年底引入）解决了时间序列降采样的痛点：Phare 的 90 天监控图原本要渲染 **13 万个点**，降采样后既能快速生成也更容易解读。
- Java 客户端重写版进入 **alpha**：API 更直观、自带文档，官方文档也补了更多示例。
- ClickHouse 创始人兼 CTO **Alexey Milovidov** 开启全球巡回演讲，8 月 25 日从广州站开始，覆盖 VLDB、旧金山、Raleigh、纽约、芝加哥与华沙。
- 社区成员 **Chase Richards**（Corsearch 工程 VP）早在 **2018** 年就用 ClickHouse 替换 MySQL 支撑面向客户报表界面，近期又把向量分析加进反欺诈模型。

## 导读

8 月通讯的主线是「数据怎么进来」：PeerDB 补齐了 Postgres 到 ClickHouse 的 CDC 通路，24.7 版本则把 join 这项分析查询里最贵的操作又提速了一档。另一条线索是客户端体验——Java 客户端重写、社区里大量「迁移经验」类内容，说明用户群体正从早期尝鲜者转向用 ClickHouse 承载生产报表与监控的团队。文末的 Quick reads 三篇分别覆盖生产运维、向量检索与 Redis 兼容存储集成，都是能直接照做的实践。

---

欢迎阅读 8 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。

本月内容包括 PeerDB 加入 ClickHouse 的重磅消息、时间序列数据降采样、24.7 版本里的 join 性能改进，以及更多内容！

## Alexey 巡回演讲：ClickHouse 创始人与 CTO 出发了！ {#alexey-tour}

![Banner Alexey the rockstar.png](https://clickhouse.com/uploads/Banner_Alexey_the_rockstar_ea3688418f.png)

我们很高兴地告诉大家，**ClickHouse 创始人兼 CTO Alexey Milovidov** 将在世界各地带来一系列技术演讲。欢迎到现场听他讲，并有机会向他提 **任何** 关于 ClickHouse 的问题！名额有限，报名方式如下：

- 8 月 25 日（周日）—— 中国见面会，广州 —— [报名](https://mp.weixin.qq.com/s/GSvo-7xUoVzCsuUvlLTpCw)
- 8 月 27 日（周二）—— VLDB 演讲，广州 —— [日程](https://vldb.org/2024/?program-schedule)
- 9 月 5 日（周四）—— 旧金山见面会（Cloudflare）—— [报名](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/302540575)
- 9 月 9 日（周一）—— Raleigh 见面会（Deutsche Bank）—— [报名](https://www.meetup.com/clickhouse-nc-meetup-group/events/302557230)
- 9 月 10 日（周二）—— 纽约见面会（Rokt）—— [报名](https://www.meetup.com/clickhouse-new-york-user-group/events/302575342)
- 9 月 12 日（周四）—— 芝加哥炉边谈话（Jump Capital）—— [报名](https://lu.ma/43tvmrfw)
- 9 月 18 日（周三）—— 华沙 AWS Cloud Day —— [报名](https://aws.amazon.com/events/cloud-days/warsaw/)

## 本期内容 {#inside-this-issue}

- [本月精选社区成员：Chase Richards](https://clickhouse.com/blog/202408-newsletter#featured-community-member-chase-richards)
- [近期活动](https://clickhouse.com/blog/202408-newsletter#upcoming-events)
- [ClickHouse 欢迎 PeerDB](https://clickhouse.com/blog/202408-newsletter#clickhouse-welcomes-peerdb)
- [时间序列数据降采样](https://clickhouse.com/blog/202408-newsletter#downsampling-time-series-data)
- [24.7 版本](https://clickhouse.com/blog/202408-newsletter#247-release)
- [Maxilect 如何在相距遥远的数据中心之间迁移 ClickHouse](https://clickhouse.com/blog/202408-newsletter#how-maxilect-transferred-clickhouse-between-geographically-distant-data-centers)
- [Java 客户端……续集？！](https://clickhouse.com/blog/202408-newsletter#java-client-the-sequel)
- [快速阅读](https://clickhouse.com/blog/202408-newsletter#quick-reads)
- [本月最佳帖子](https://clickhouse.com/blog/202408-newsletter#post-of-the-month)

## 本月精选社区成员：Chase Richards {#featured-community-member-chase-richards}

本月的精选社区成员是 Chase Richards，Corsearch 的工程副总裁。

![202408-featured.png](https://clickhouse.com/uploads/202408_featured_697afc61da.png)

Chase Richards 此前在 Marketly 负责工程工作，从 2011 年的初创阶段一直做到 2020 年被 Corsearch 收购。

Chase 最近[在 Bellevue 见面会上做了分享](https://clickhouse.com/videos/how-corsearch-uses-clickhouse-today)，讲他用 ClickHouse 替换 MySQL、作为其搜索引擎保护服务面向客户报表界面的后端数据库的经历。这件事他 **2018** 年就做了，因此称得上是社区里的先行者。

更近一些，Chase 和他的团队在他们的欺诈检测模型里[加入了基于向量的分析](https://clickhouse.com/blog/corsearch-replaces-mysql-with-clickhouse-for-content-and-brand-protection)。他们也在用 ClickHouse 监控自己的搜索引擎抓取设施。

[在 LinkedIn 上关注 Chase](https://www.linkedin.com/in/chasesrichards/)

## 近期活动 {#upcoming-events}

- [ClickHouse 广州见面会](https://mp.weixin.qq.com/s/GSvo-7xUoVzCsuUvlLTpCw) —— 8 月 25 日
- [ClickHouse + 墨尔本数据工程见面会](https://www.meetup.com/clickhouse-australia-user-group/events/302732666) —— 8 月 27 日
- [Bellevue 的 ClickHouse 见面会](https://www.meetup.com/clickhouse-seattle-user-group/events/302518075) —— 8 月 27 日
- [ClickHouse 开发者培训](https://clickhouse.com/company/events/202409-clickhouse-developer) —— 9 月 3 日
- [苏黎世的 ClickHouse 见面会](https://www.meetup.com/clickhouse-switzerland-meetup-group/events/302267429) —— 9 月 5 日
- [ClickHouse + 悉尼数据工程见面会](https://www.meetup.com/clickhouse-australia-user-group/events/302862966/) —— 9 月 5 日
- [ClickHouse 见面会 @ Cloudflare - 旧金山](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/302540575/) —— 9 月 5 日
- [Kubernetes Community Days - 悉尼](https://clickhouse.com/company/events/202409-kcd-sydney) —— 9 月 5–6 日
- [Raleigh 的 ClickHouse 见面会](https://www.meetup.com/clickhouse-nc-meetup-group/events/302557230/) —— 9 月 9 日
- [ClickHouse 见面会 @ Shopify - 多伦多](https://www.meetup.com/clickhouse-toronto-user-group/events/301490855/) —— 9 月 10 日
- [ClickHouse Admin 工作坊](https://clickhouse.com/company/events/202409-apj-clickhouse-admin-workshop) —— 9 月 10 日
- [AWS Summit 多伦多](https://clickhouse.com/company/events/202409-amer-awssummit-toronto) —— 9 月 10 日
- [ClickHouse 见面会 @ Rokt - 纽约](https://www.meetup.com/clickhouse-new-york-user-group/events/302575342/) —— 9 月 10 日
- [与 ClickHouse 喝咖啡 - 阿姆斯特丹](https://clickhouse.com/company/events/202409-emea-coffee-with-clickhouse) —— 9 月 11 日
- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 9 月 11 日
- [ClickHouse 见面会 @ Jump Capital](https://lu.ma/43tvmrfw) —— 9 月 12 日
- [ClickHouse 见面会 - 奥斯汀](https://www.meetup.com/clickhouse-austin-user-group/events/302558689/) —— 9 月 17 日
- [伦敦的 ClickHouse 见面会](https://www.meetup.com/clickhouse-london-user-group/events/302977267) —— 9 月 17 日
- [AWS Cloud Day - 华沙](https://clickhouse.com/company/events/202409-emea-awscloudday-warsaw) —— 9 月 18 日
- [线下 ClickHouse Fundamentals 培训 - 阿姆斯特丹](https://clickhouse.com/company/events/202409-emea-inperson-clickhouse-fundamentals) —— 9 月 18–19 日
- [Big Data LDN（伦敦）](https://clickhouse.com/company/events/202409-emea-bigdataldn) —— 9 月 18–19 日
- [ClickHouse Cloud 线上更新](https://clickhouse.com/company/events/202409-cloud-update-live) —— 9 月 24 日
- [DataEngBytes - 悉尼](https://clickhouse.com/company/events/202409-dataengbytes-sydney) —— 9 月 24 日
- [DataEngBytes - 珀斯](https://clickhouse.com/company/events/202409-dataengbytes-perth) —— 9 月 27 日
- [DataEngBytes - 墨尔本](https://clickhouse.com/company/events/202410-dataengbytes-melbourne) —— 10 月 1 日
- [DataEngBytes - 奥克兰](https://clickhouse.com/company/events/202410-dataengbytes-auckland) —— 10 月 4 日

## ClickHouse 欢迎 PeerDB {#clickhouse-welcomes-peerdb}

![peerdb-nl.png](https://clickhouse.com/uploads/peerdb_nl_55c48390c4.png)

几周前，我们非常高兴地宣布 ClickHouse 与 PeerDB 携手——PeerDB 是一家专注 Postgres 的变更数据捕获（Change Data Capture，CDC）厂商。

现在，用户有了一个「简单按钮」，可以把数据从第一名的**事务**数据库同步到第一名的**分析**数据库。

[阅读公告](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)

> 💡 **译注**：Postgres 这类 OLTP 库的设计目标是「按行、按主键快速读写少量数据」，它的 WAL 恰好为此记录每一次行级变更；而 ClickHouse 需要的是「成批、列式、可压缩」的追加写入。CDC 干的事就是把 WAL 里连续的、按行的变更流翻译成批量的列式插入，并在途中处理 schema 变更与幂等重放。因此它不是「定时抽数据」的 ETL，而是持续跟随的复制管道——这也是 Postgres 用户迁移到 ClickHouse 时最常缺的那块拼图。

## 时间序列数据降采样 {#downsampling-time-series-data}

![timeseries.png](https://clickhouse.com/uploads/timeseries_561276ed91.png)

Phare 是一个覆盖网站监控、事件管理、状态页、分析、安全与告警的平台。他们想做一个展示 90 天监控数据的图表：由于每分钟采集一个数据点，这张图需要渲染 **13 万个数据点**，既渲染慢，也很难解读。

这时 [`largestTriangleThreeBuckets`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/largestTriangleThreeBuckets) 函数派上了用场——它在 2023 年底被加入 ClickHouse。用它可以把冗余数据点剔掉，让图表生成得更快、也更容易读懂。

[阅读这篇博客](https://docs.phare.io/articles/downsampling-time-series-data)

> 💡 **译注**：降采样不是简单每隔 N 个点取一个，那样会漏掉尖峰与突变——而监控图的价值恰恰在这些突变上。`largestTriangleThreeBuckets` 的做法是给每个「桶」保留能构成最大三角形面积的那个点，也就是在该桶内相对前后邻居偏离最远的点，从而在压缩点数的同时保住视觉形状。这也解释了为什么这类算法在可观测性面板里比平均值降采样更受欢迎：平均值会把一次 1 秒的抖动抹平，而 LTTB 会把它留下来。

## 24.7 版本 {#247-release}

![356555235-1fd960de-35b0-4e39-b0d2-283cd1a49bd2.png](https://clickhouse.com/uploads/356555235_1fd960de_35b0_4e39_b0d2_283cd1a49bd2_b865c512ae.png)

24.7 版本包含大量性能改进，其中包括 ASOF join 的完整排序合并算法、更快的并行 hash join 算法，以及在高选择性过滤条件下对「按序读取」算法的改进。

此外还有物化视图中的去重、自动命名元组（automatic named tuples），以及 `percent_rank` 窗口函数。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-07)

## Maxilect 如何在相距遥远的数据中心之间迁移 ClickHouse {#how-maxilect-transferred-clickhouse}

![maxilect.png](https://clickhouse.com/uploads/maxilect_6e6a847ec9.png)

Maxilect 是一家面向 Adtech 与 Fintech 行业的 IT 解决方案提供商，他们写了一篇经验报告，讲如何把一个 ClickHouse 集群从迈阿密的数据中心迁移到另一个在底特律的数据中心。

在这篇博客里，Igor Ivanov 和 Denis Palaguta 解释了如何使用 `clickhouse-copier` 工具完成迁移，同时保持服务在线、继续响应用户请求。

[阅读这篇博客](https://maxilect-company.medium.com/how-we-transferred-the-clickhouse-database-between-geographically-distant-data-centers-ad3c853dce3f)

## Java 客户端……续集？！ {#java-client-the-sequel}

![javasequel.png](https://clickhouse.com/uploads/javasequel_2ba3c969de.png)

我们最近开始改造 ClickHouse Java 客户端。新版本拥有更直观、自带文档的 API，我们也在文档里补充了更多使用示例。

它目前仍处于 **alpha** 阶段，但我们非常希望你能试用并反馈想法。

[阅读这篇博客](https://clickhouse.com/blog/java-client-sequel)

## 快速阅读 {#quick-reads}

- Vladimir Ivoninskii 分享了他[高效运行生产环境 ClickHouse 集群的最佳技巧](https://dzone.com/articles/7-essential-tips-for-a-production-clickhouse)。
- Denys Golotiuk 演示了如何在 ClickHouse 里借助 `L2Distance` 函数、用向量嵌入[做图片相似度检索](https://datachild.net/machinelearning/image-similarity-search-with-embeddings-based-on-sentence-transformers)。
- Joe Zhou 探讨了[把 ClickHouse 与 Dragonfly 集成](https://www.dragonflydb.io/blog/using-dragonfly-as-a-table-engine-for-clickhouse?hss_channel=tw-1535352010421063680)——Dragonfly 是一个超高吞吐、兼容 Redis 的内存数据存储。

## 本月最佳帖子 {#post-of-the-month}

本月我们[最喜欢的帖子](https://www.linkedin.com/posts/y-combinator_congrats-to-the-team-at-peerdb-yc-s23-on-activity-7224096453613301763-M0b5/)来自 Y Combinator，内容是 PeerDB 加入 ClickHouse。

![ln-post202408.png](https://clickhouse.com/uploads/ln_post202408_c07e584d11.png)

## 总结

- **24.7 的性能改进集中在 join**：ASOF join 的排序合并算法、并行 hash join、以及高选择性过滤下的「按序读取」，三处都指向同一个瓶颈——分析查询里最贵的往往不是扫描，而是连接与回表的随机访问。
- **`largestTriangleThreeBuckets` 解决的是「1000 个点之后图就白画了」的问题**：它保形状而不是求平均，适合监控面板这类需要看见尖峰的场景；但它是降采样，不是精度保留，做告警计算时不要用它替代原始数据。
- **PeerDB 的意义在于把 CDC 变成产品化能力**：Postgres 用户不必自己写 WAL 解析与批量插入逻辑，代价是同步链路多了一个组件，需要关注位点管理与 schema 演进的兼容性。
- **Java 客户端重写目前是 alpha**，适合先摸 API 手感，不建议直接上生产；同期 Maxilect 的迁移报告则说明 `clickhouse-copier` 可以在服务不停的情况下搬集群。
- 本期的 Quick reads 三篇都是可照做的实践：生产集群运维清单、用 `L2Distance` 做向量检索、以及把 Redis 兼容存储当表引擎用——后者的取舍是延迟与数据模型约束。
