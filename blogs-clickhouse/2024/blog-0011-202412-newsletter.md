# 2024 年 12 月 ClickHouse 月报

> 原文标题：December 2024 newsletter
> 原文链接：https://clickhouse.com/blog/202412-newsletter
> 发布日期：2024-12-18

---

## 核心要点

- 24.11 版本最亮眼的变化是**并行哈希连接（parallel hash join）成为默认 join 策略**，同时还带来了 marks 缓存预热、用于向量搜索的 `BFloat16` 数据类型，以及 `WITH FILL` 的 `STALENESS` 修饰符。
- ClickPipes 的 **Postgres CDC 连接器进入 Private Preview**，可用「几次点击」把 Postgres 数据库复制到 ClickHouse Cloud，覆盖持续复制与一次性迁移两种场景。
- AWS re:Invent 2024 期间的一批产品公告：**Bring Your Own Cloud、Dashboards、原生 JSON 支持均进入 Beta**，ClickPipes 的 Postgres CDC 连接器 Private Preview，向量相似度索引 Early Access。
- 本期社区之星是 Semrush 首席工程师 Azat Khuzhin，本年度提交 **60 多个** pull request，覆盖分布式查询、复制、安全与配置管理。
- SolarWinds 平台工程团队把**每秒 300 万条消息**灌入 ClickHouse，其优化经验被做成一期视频。
- 2025 年 5 月 28–29 日将在旧金山举办 Open House——ClickHouse 用户大会，28 日免费培训、29 日议程分享。

## 导读

这是 ClickHouse 2024 年的最后一期月度通讯，回答的是「这一年收尾时，产品线在往哪走」。答案有三层：版本层面，24.11 把并行哈希连接设为默认，意味着 join 性能从「需要调参」变成「开箱即用」；平台层面，Postgres CDC 连接器进入 Private Preview，把「从 OLTP 库实时同步进 OLAP 库」这条最常见的迁移路径产品化了；公司层面，re:Invent 期间一口气把 BYOC、Dashboards、JSON 推到 Beta，是云产品线成型的信号。此外本期还收录了查询优化系列第一篇、基于 ClickHouse + Grafana 的可观测性实践，以及一批社区文章。读完你能拿到 24.11 的变更清单、一次年度产品进度盘点，以及几篇值得排进阅读列表的外部文章。

---

## 本期内容

- [即将举行的活动](#upcoming-events)
- [社区之星](#featured-community-member)
- [24.11 版本发布](#2411-release)
- [ClickHouse 查询优化简明指南：第 1 部分](#a-simple-guide-to-clickhouse-query-optimization-part-1)
- [用 ClickHouse 与 Grafana 构建基于 SQL 的可观测性](#building-sql-based-observability-with-clickhouse-and-grafana)
- [ClickPipes 的 Postgres CDC 连接器进入 Private Preview](#postgres-cdc-connector-for-clickpipes-is-now-in-private-preview)
- [ClickHouse Decoded：读懂快数据](#clickhouse-decoded-making-sense-of-fast-data)
- [ClickHouse 在 AWS re:Invent 2024](#clickhouse-at-aws-reinvent-2024)
- [视频角](#video-corner)
- [快速阅读](#quick-reads)
- [ClickHouse 用户大会](#clickhouse-user-conference)
- [本月最佳帖子](#post-of-the-month)

## 即将举行的活动 {#upcoming-events}

**全球活动**

- [Release call 24.12](https://clickhouse.com/company/events/v24-12-community-release-call?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter) —— 12 月 19 日
- [Release call 25.1](https://clickhouse.com/company/events/v25-1-community-release-call?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter) —— 1 月 30 日

**免费培训**

- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter) —— 线上 —— 1 月 8 日与 1 月 15 日
- [ClickHouse Query Optimization Workshop](https://clickhouse.com/company/events/202501-emea-query-optimization?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter) —— 线上 —— 1 月 22 日
- [Using ClickHouse for Observability](https://clickhouse.com/company/events/202501-amer-clickhouse-observability?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter) —— 线上 —— 1 月 29 日

**EMEA 地区活动**

- [Meetup in London](https://www.meetup.com/clickhouse-london-user-group/events/305146729/) —— 2 月 5 日
- [Meetup in Dubai](https://www.meetup.com/clickhouse-dubai-meetup-group/events/303096989/) —— 2 月 10 日

**APAC 地区活动**

- [Alibaba Developer Summit Jakarta](https://www.alibabacloud.com/en/events/alibabacloud-developer-summit-2025?_p_lc=1) —— 1 月 21 日
- [Meetup in Tokyo](https://www.meetup.com/clickhouse-tokyo-user-group/events/305126993/) —— 1 月 23 日

## 社区之星 {#featured-community-member}

本月的社区之星是 Semrush 的首席工程师 Azat Khuzhin。

![featured-202412.png](https://cms.clickhouse-dev.com:1337/uploads/featured_202412_d0a6498ade.png)

Azat 在 Semrush 工作超过 13 年。他的专长是 ClickHouse 及其他数据库管理系统、大规模分布式系统，以及数据处理。

他长期为 ClickHouse 做贡献，今年提交了 **60 多个** pull request，集中于性能优化、系统稳定性，以及各组件的能力增强。他的工作范围从改进分布式查询处理与复制，到增强安全性、配置管理和用户体验。

[在 LinkedIn 上关注 Azat](https://www.linkedin.com/in/iamazat?utm_source=clickhouse&utm_medium=email&utm_campaign=202412-newsletter)

## 24.11 版本发布 {#2411-release}

![release-24.11.png](https://cms.clickhouse-dev.com:1337/uploads/release_24_11_7412f9e511.png)

24.11 版本最突出的特性是**并行哈希连接成为默认的 join 策略**。其他特性包括：可以预热 marks 缓存、用于向量搜索的 `BFloat16` 数据类型，以及 `WITH FILL` 的 `STALENESS` 修饰符。

在 [24.11 社区电话会议](https://clickhouse.com/videos/202411-release-call)上，我们还看了一场关于 [HyperDX](https://www.hyperdx.io/) 的有趣 demo——一个基于 ClickHouse 的开源可观测性平台。

[阅读发布说明](https://clickhouse.com/blog/clickhouse-release-24-11)

> 💡 **译注**：为什么「并行哈希连接成为默认」值得单独作为头条？因为 ClickHouse 传统上更擅长单边的扫描与聚合，join 一直是它相对的短板：右表要先构造成哈希表驻留内存，这条路径在多核机器上过去主要由单线程驱动，于是 hash join 常常成为整条查询的瓶颈。改成并行之后，哈希表的构建与探测都能分摊到多个核上，对于「大表 join 大表」这类原本要调 `max_threads`、调内存参数才敢跑的场景，默认行为就变了。注意默认值改变也意味着**回归风险**——升级到 24.11 之后内存占用模式会变化，需要重新观察 `max_bytes_in_join` 这类上限。

## ClickHouse 查询优化简明指南：第 1 部分 {#a-simple-guide-to-clickhouse-query-optimization-part-1}

![query-optimization.png](https://cms.clickhouse-dev.com:1337/uploads/query_optimization_b787976d7b.png)

Lionel Palacin 最近加入了 ClickHouse 的产品营销工程（Product Marketing Engineering）团队。在给[新版 ClickHouse Playground](https://sql.clickhouse.com/) 做事的过程中，他开始好奇：playground 里那些示例查询的性能该怎么改进？

在这个两部分系列的第一篇里，他分享了自己学到的一些东西。文中 Lio 解释了查询运行时发生了什么、如何识别慢查询，以及如何用 `EXPLAIN` 子句理解查询执行过程中发生了什么事。接着他演示了如何施加各种优化，并验证它们是否有效。

[阅读博文](https://clickhouse.com/blog/a-simple-guide-to-clickhouse-query-optimization-part-1)

## 用 ClickHouse 与 Grafana 构建基于 SQL 的可观测性 {#building-sql-based-observability-with-clickhouse-and-grafana}

![observability-grafana.png](https://cms.clickhouse-dev.com:1337/uploads/observability_grafana_f791b8b1f7.png)

EVALAR JSC 的 DevOps 工程师 [Timofey Chuchkanov](https://www.linkedin.com/in/crt0r/) 写了一篇博文，详细讲述他基于 ClickHouse 和 Grafana 构建可观测性栈的经验。

在梳理完「理想技术栈」的评判标准——包括能用 SQL 查询、能同时查日志和指标、能与其他软件集成——之后，Timofey 逐一看过候选方案。其中包括 Elasticsearch、Loki、Timescale 等等，最终他们选了 ClickHouse。

这篇我读得很享受，能看到更多[基于 SQL 的可观测性](https://clickhouse.com/blog/evolution-of-sql-based-observability-with-clickhouse)在生产中的实例是件很酷的事。

[阅读博文](https://cmtops.dev/posts/building-observability-with-clickhouse/)

## ClickPipes 的 Postgres CDC 连接器进入 Private Preview {#postgres-cdc-connector-for-clickpipes-is-now-in-private-preview}

![postgres-connector.png](https://cms.clickhouse-dev.com:1337/uploads/postgres_connector_3b1f2f93e3.png)

我们最近宣布 ClickPipes 中的 Postgres Change Data Capture（CDC）连接器进入 private preview。

这让客户只需几次点击，就能把 Postgres 数据库复制到 ClickHouse Cloud，并利用 ClickHouse 做极快的分析。这个连接器可用于 Postgres 的持续复制与一次性迁移两类场景。

[阅读博文](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-private-preview)

> 💡 **译注**：CDC 与「定期全量导出」的差别在于它读的是**变更日志**而不是表。Postgres 的逻辑复制会把每一次 INSERT/UPDATE/DELETE 以 WAL 记录的形式暴露出来，连接器消费这些记录并在 ClickHouse 侧重放，于是延迟从「小时级」降到「秒级」，同时对源库的读压力也小得多——不必反复扫全表。代价是语义要对齐：Postgres 的 UPDATE 在 ClickHouse 里通常落成一次插入，需要靠 `ReplacingMergeTree` 之类的引擎在查询时合并出最新值，所以「CDC 连上了」不等于「实时看到的就是唯一最新状态」，这是使用时最容易误判的一点。

## ClickHouse Decoded：读懂快数据 {#clickhouse-decoded-making-sense-of-fast-data}

![fast-data.png](https://cms.clickhouse-dev.com:1337/uploads/fast_data_12c5108f28.png)

Shubham Bhardwaj 深入细致地拆解了 ClickHouse 的工作方式。他先探讨数据在磁盘上如何布局，逐个描述各组成部分；接下来讲物化视图、表引擎，最后讲如何扩展 ClickHouse。

[阅读博文](https://towardsdev.com/clickhouse-decoded-making-sense-of-fast-data-41c5a020734d)

## ClickHouse 在 AWS re:Invent 2024 {#clickhouse-at-aws-reinvent-2024}

![product-reinvent.png](https://cms.clickhouse-dev.com:1337/uploads/product_reinvent_9dc038e9ff.png)

12 月第一周，一票同事在拉斯维加斯的 AWS re:Invent 大会上，同期我们也有一些产品公告。

几个重点：**Bring Your Own Cloud、Dashboards 和原生 JSON 支持都进入了 Beta**，ClickPipes 的 Postgres CDC 连接器进入 private preview，向量相似度索引进入 early access。

[阅读博文](https://clickhouse.com/blog/reinvent-2024-product-announcements)

## 视频角 {#video-corner}

- ClickHouse 没有 `PIVOT` 操作符，但你仍然可以用聚合函数组合器达到类似效果。Mark 在最新视频里演示了怎么做：[Can you PIVOT in ClickHouse?](https://clickhouse.com/videos/pivot-clickhouse)
- Tony Burke 在 SolarWinds 的平台工程团队工作，他们每秒向 ClickHouse 灌入 **300 万条**消息。Tony [讲述了他的团队如何提升 ClickHouse 性能](https://clickhouse.com/videos/solarwinds-observability-3-milion-records-per-second)，涉及实时遥测数据管理与查询优化。
- [Refreshable materialized views](https://clickhouse.com/videos/intro-refreshable-materialized-views) 最近转为生产可用，于是 Mark 又做了一期视频介绍它们并展示了一些用例。

## 快速阅读 {#quick-reads}

- Niels Reijers 想在 ClickHouse SQL 里实现一个 [Python itertools 风格的 GROUP BY](https://medium.com/@nielsreijers/python-itertools-style-group-by-in-sql-with-some-help-from-ai-ab072018fea4)，借助 Brave 浏览器的 AI 加上自己的一些重构，他做成了！
- Zander Matheson [介绍了 Bytewax 可用的最新连接器模块：ClickHouse Sink](https://bytewax.io/blog/building-a-click-house-sink-for-bytewax)。这个 sink 让用户能把数据从 Bytewax 无缝写入 ClickHouse。
- Wolfram Kriesing 解释了[如何从 Django 调用 ClickHouse 的聚合函数](https://picostitch.hashnode.dev/clickhouse-aggregations-and-django)。
- Matt Blewitt 分享了他列的 [2025 年值得关注的 7 个数据库](https://matt.blwt.io/post/7-databases-in-7-weeks-for-2025/)，其中有一句很棒的话：「如果我只能挑两个数据库来用，我会很满足于 Postgres 加 ClickHouse——前者做 OLTP，后者做 OLAP。」

## ClickHouse 用户大会 {#clickhouse-user-conference}

![user-conference.png](https://cms.clickhouse-dev.com:1337/uploads/user_conference_a2b03043e6.png)

你在规划 2025 年要参加哪些会议了吗？我们推荐 Open House——ClickHouse 用户大会，将于 5 月 28–29 日在旧金山举办。

28 日是一整天的免费培训，29 日是演讲议程。门票还没开售，可以先在下面登记，以便收到全部信息。

[登记以获取通知](https://clickhouse.com/company/events/202505-global-open-house)

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [Gulzar Ahmed](https://x.com/megulzar)，他用 ClickHouse 帮助构建 Hyperzod——面向印度本地商户的在线配送软件：

![twitter-202412.png](https://cms.clickhouse-dev.com:1337/uploads/twitter_202412_72254b4837.png)

[阅读帖子](https://x.com/megulzar/status/1864880796143583399)

---

## 总结

- **24.11 的头条是 join 策略的默认值变化**：并行哈希连接的收益不必自己开，但升级后要重新观察内存占用模式，因为默认行为改变往往伴随资源曲线的改变。
- **re:Invent 前后的一批公告，实质是 Cloud 产品线成型**：BYOC、Dashboards、原生 JSON 三项进入 Beta，加上向量相似度索引的 early access，说明 ClickHouse Cloud 在补齐「企业合规」「开箱可视化」「半结构化数据」「向量检索」四块拼图。
- **Postgres CDC 连接器把最常见的迁移路径产品化了**，但要记住 CDC 的落地语义——UPDATE 在列式库里通常表现为一次新插入，需要 `ReplacingMergeTree` 之类的引擎在查询时合并，才能看到唯一最新值。
- **本期内容侧的三篇值得按需求挑**：想调快查询读 Lio 的优化系列第一篇（`EXPLAIN` 是起点）；想搭可观测性读 Timofey 的选型过程；想理解存储布局读 Shubham 的 ClickHouse Decoded。
- **社区规模的数字继续领跑**：Semrush 的 Azat 一年 60 多个 PR，SolarWinds 每秒 300 万条消息——这两个数字分别代表「贡献深度」和「生产吞吐」两个维度的上限参考。
- **2025 年的第一个日程可以先占上**：5 月 28–29 日旧金山 Open House，28 日免费培训是性价比最高的部分。
