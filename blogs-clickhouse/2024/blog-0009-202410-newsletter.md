# 2024 年 10 月 ClickHouse 月报

> 原文标题：October 2024 newsletter
> 原文链接：https://clickhouse.com/blog/202410-newsletter
> 发布日期：2024-10-17

---

## 核心要点

- 本期社区之星是 Ahrefs 的 Duc-Canh Le：他在 **600 多台机器**上开发并运维 ClickHouse，承载 **100 PB** 压缩数据，本自然年贡献了 **28 个**提交。
- **24.9** 版本为 Refreshable Materialized Views 引入 `APPEND` 子句，把刷新语义从「整表替换」改成「追加写入」，适合做数据快照和对**外部 API 轮询**落库。
- 同一版本还让 `url` 表函数暴露**响应头**、支持 `Variant` 类型自动推断，并为新的 `JSON` 类型补上了聚合函数。
- Quesma 的「pancake SQL」模式把单个面板最多 **10 条查询**压成 1 条、用层层嵌套的分组 + limit 做叠加聚合，性能提升 **50 倍**。
- Marais Kruger 的实践展示了如何用 ClickHouse 的**重复块检测**加上物化视图相关设置，让高吞吐写入管道做到**幂等**。
- ClickHouse Cloud 的 9 月更新演示了 Redpanda Serverless + ClickHouse Cloud + OpenAI 组合出的体育解说 Copilot，并预告 BYOC、Compute-Compute 分离与 `JSON` 类型。

## 导读

这是 ClickHouse 2024 年 10 月的月度通讯，回答的是「过去一个月实时数据仓库这块发生了什么值得一读的事」。它把内容分成三类：社区侧（社区之星、活动日程）、产品侧（24.9 版本的能力变化）、以及生态侧（外部作者写的 ClickHouse 实践文章）。其中两篇外部文章值得特别注意——一篇讲嵌入式分析新手的踩坑，一篇讲高吞吐管道如何做到幂等写入，二者正好对应「刚上手」和「已经在生产」两个阶段。读完你能拿到本月的版本变更清单、一批可直接照着读的外部实践，以及一个关于「刷新式物化视图到底该怎么用」的判断依据。

---

## 本期内容

- [社区之星](#featured-community-member)
- [即将举行的活动](#upcoming-events)
- [ClickHouse 用于嵌入式分析：初印象与意料之外的挑战](#clickhouse-for-embedded-analytics-first-impressions-and-unexpected-challenges)
- [用 ClickHouse 做高吞吐数据管道处理与异步更新](#using-clickhouse-for-high-volume-data-pipeline-processing-and-asynchronous-updates)
- [24.9 版本发布](#249-release)
- [pancake SQL 模式](#the-pancake-sql-pattern)
- [ClickHouse Cloud 直播更新：2024 年 9 月](#clickhouse-cloud-live-update-september-2024)
- [快速阅读](#quick-reads)
- [本月最佳帖子](#post-of-the-month)

## 社区之星 {#featured-community-member}

本月的社区之星是 Duc-Canh Le，Ahrefs 的软件工程师。

![featured-member-202410.png](https://clickhouse.com/uploads/featured_member_202410_c1f100c1e1.png)

Duc-Canh 在 Ahrefs 负责数据基础设施，开发并运维着跑在 **600 多台机器**上的 ClickHouse，这些机器上存放着 **100 PB** 压缩数据。

他是 ClickHouse 代码库的常客，在本自然年里贡献了 28 次提交。其中包括：为 join 表支持 `OPTIMIZE` 以减少内存占用；修复 `IN` 函数左值为空元组时的 bug；以及修复 `FINAL` 子句在未启用自适应粒度的表上运行时的行为。

[在 LinkedIn 上关注 Duc-Canh](https://www.linkedin.com/in/canhld?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter)

## 即将举行的活动 {#upcoming-events}

**全球活动**

- [Release call 24.10](https://clickhouse.com/company/events/v24-10-community-release-call?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 31 日
- [ClickHouse Cloud Live Update](https://clickhouse.com/company/events/202411-cloud-update-live?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 12 日

**免费培训**

- [BigQuery to ClickHouse Workshop](https://clickhouse.com/company/events/202410-emea-clickhouse-bigquery-workshop?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 23 日
- [Query optimization with ClickHouse workshop](https://clickhouse.com/company/events/202410-emea-query-optimization?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 30 日
- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 6 日
- Migrating from Postgres to ClickHouse Workshop
  - [Asia Pacific](https://clickhouse.com/company/events/202411-apj-postgres-to-clickhouse-migration?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 20 日
  - [Europe](https://clickhouse.com/company/events/202411-emea-postgres-to-clickhouse-migration?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 27 日

**AMER 地区活动**

- [Coffee with ClickHouse in Santa Monica](https://clickhouse.com/company/events/202410-amer-la-coffee-with-clickhouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 25 日
- [KubeCon North America](https://clickhouse.com/company/events/202411-amer-kubecon?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 12–15 日
- [Microsoft Ignite - Chicago](https://clickhouse.com/company/events/202411-amer-microsoft-ignite?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 11 月 19–22 日

**EMEA 地区活动**

- [Meetup in Madrid](https://www.meetup.com/clickhouse-spain-user-group/events/303096564) —— 10 月 22 日
- [Coffee with ClickHouse](https://clickhouse.com/company/events/202410-emea-coffee-with-clickhouse?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 23 日
- [Meetup in Oslo](https://www.meetup.com/open-source-real-time-data-warehouse-real-time-analytics/events/302938622/) —— 10 月 31 日
- [Meetup in Barcelona](https://www.meetup.com/clickhouse-spain-user-group/events/303096876/?eventOrigin=network_page) —— 11 月 12 日
- [Meetup in Ghent](https://www.meetup.com/clickhouse-belgium-user-group/events/303049405) —— 11 月 19 日
- [Meetup in Dubai](https://www.meetup.com/clickhouse-dubai-meetup-group/events/303096989/) —— 11 月 21 日
- [Meetup in Paris](https://www.meetup.com/clickhouse-france-user-group/events/303096434) —— 11 月 26 日

**亚太地区活动**

- [Data & AI Summit VIC](https://clickhouse.com/company/events/202410-dataai-summit-vic-melbourne?utm_source=clickhouse&utm_medium=email&utm_campaign=202410-newsletter) —— 10 月 22 日

## ClickHouse 用于嵌入式分析：初印象与意料之外的挑战 {#clickhouse-for-embedded-analytics-first-impressions-and-unexpected-challenges}

Jorin Vogel 最近在一个嵌入式分析项目里开始使用 ClickHouse，并分享了他的第一手感受。他还写下了那些「早点知道就好了」的事，包括物化视图是怎么工作的、以及如何处理重复数据。如果你刚开始 ClickHouse 之旅，这篇值得一读。

[阅读博文](https://jorin.me/clickhouse-for-embedded-analytics-first-impressions-and-unexpected-challenges/?utm_source=clickhouse&utm_medium=web&utm_campaign=202410-newsletter)

## 用 ClickHouse 做高吞吐数据管道处理与异步更新 {#using-clickhouse-for-high-volume-data-pipeline-processing-and-asynchronous-updates}

![pipeline.png](https://clickhouse.com/uploads/pipeline_bcfce69e8c.png)

Marais Kruger 在 Evinced 工作（一家为企业客户提供无障碍合规的公司），他写了一篇博文，讲自己构建 ClickHouse 数据管道的经验。

Marais 解释了他们的管道如何设计才能既扛住海量入站数据，又能处理对这些数据的低频更新。他还描述了如何借助 ClickHouse 的重复块检测、以及一个用于让下游物化视图保持相同行为的设置，把写入做成幂等的。

这篇适合 ClickHouse 爱好者，或者任何关心「大规模数据管道怎么设计」的人。

[阅读博文](https://blog.devgenius.io/architecting-for-scale-e998fc0adef0?utm_source=clickhouse&utm_medium=web&utm_campaign=202410-newsletter)

> 💡 **译注**：这里的「幂等」不是一个抽象好词，而是有具体机制的。ClickHouse 的 `ReplicatedMergeTree` 系列会为每次写入计算一个块哈希，重复推送同一个块（比如上游重试）会被识别并丢弃，于是「至少一次」的重试语义就被压成了「恰好一次」的落盘效果。但物化视图是另一条链路：主表插入被去重了，物化视图的写入却是独立动作，因此需要额外的设置让物化视图这一侧也不重复，否则主表干净、视图里却出现双份数据。Marais 说的那个设置就是这个用途——**在依赖物化视图做增量计算时，去重必须覆盖到视图层**，这也是新手最容易漏的一处。

## 24.9 版本发布 {#249-release}

![Blog Banner 24.9 release.png](https://clickhouse.com/uploads/Blog_Banner_24_9_release_fee8640903.png)

24.9 版本为 Refreshable Materialized Views 引入了 `APPEND` 子句。启用之后，物化视图的查询会把结果追加到目标表的末尾，而不是整体替换。如果你想保存其他表在某个时刻的数据快照，或者从外部 API 轮询数据并存入 ClickHouse，这个语义正合适。

本次发布还带来了：使用 `url` 表函数时可以拿到响应头、`Variant` 数据类型的自动推断，以及用于查询新 `JSON` 数据类型的聚合函数。

[阅读发布说明](https://clickhouse.com/blog/clickhouse-release-24-09)

> 💡 **译注**：为什么 `APPEND` 这个默认值的翻转很重要？Refreshable Materialized View 的默认语义是「每次刷新后目标表内容 == 查询结果」，也就是把目标表当成一个由查询完全决定的物化结果——这对聚合视图是对的，因为它保证不会累积过期数据。但要「留痕」的场景（每天一张快照、每次轮询一批外部指标）恰恰相反：替换会把上一批抹掉。在 `APPEND` 出现之前，这类需求只能用表引擎加手写调度绕过去，`APPEND` 等于把「快照表」这个很常见的模式变成了一等公民。

## pancake SQL 模式 {#the-pancake-sql-pattern}

![pancake.png](https://clickhouse.com/uploads/pancake_22852d5f23.png)

Jacek Migdal 遇到一个棘手问题：Quesma 的某个 dashboard 为了填满一个面板，最多会发出 **10 条查询**，把 ClickHouse 数据库压得很紧。

Jacek 在解决这个问题的过程中，某天给孩子喂煎饼时灵光一闪：这些 dashboard 查询能不能重新设计得更像煎饼？

他们没有发起多条查询，而是把一切塞进同一条查询。聚合层层叠加，像一张煎饼：每一层是一个带 limit 的分组，层与层之间是指标聚合——也就是煎饼的「夹心」。

这招奏效了，他们看到性能提升 **50 倍**。

[阅读博文](https://quesma.com/blog-detail/pancake-sql-pattern)

## ClickHouse Cloud 直播更新：2024 年 9 月 {#clickhouse-cloud-live-update-september-2024}

![Cloud monthly update feature.png](https://clickhouse.com/uploads/Cloud_monthly_update_feature_41fa8ef49c.png)

在最新一期 ClickHouse Cloud 更新直播里，我们请来了特别嘉宾——Redpanda 的 [Dunith Danushka](https://www.linkedin.com/in/dunithd/)。Dunith 和 Mark Needham 一起演示了如何用 Redpanda Serverless、ClickHouse Cloud 和 OpenAI 的组合，撑起一个体育解说 Copilot 应用。

我们还介绍了 ClickHouse Cloud 即将推出的一些能力，包括 Bring Your Own Cloud、Compute-Compute 分离，以及 `JSON` 数据类型。

[观看回放](https://clickhouse.com/videos/202409-clickhouse-cloud-live-updates)

## 快速阅读 {#quick-reads}

- Juan S. Carrillo [写了一个 User Defined Function（UDF）](https://clickhouse.com/blog/semantic-versioning-udf)，让软件版本号的排序变得更容易。
- Rafal Kwasny 探讨了数据存储的多种选项，重点讲[用 ClickHouse 做高性能金融数据分析](https://rafalkwasny.com/clickhouse-tick-store)。
- Alexey Milovidov 在最近一场旧金山 meetup 上[分享了他最喜欢的 2024 年 ClickHouse 特性](https://clickhouse.com/videos/my-favorite-clickhouse-features)。
- Sai Srirampur 和 Bryan Clark 写了一篇博文，讲如何[把 ClickHouse 和 Neon 结合起来，对事务数据做实时分析](https://neon.tech/blog/postgres-meets-analytics-cdc-from-neon-to-clickhouse-via-peerdb)，数据同步用 PeerDB。

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [Carl Lindesvärd](https://x.com/CarlLindesvard/)，讲的是 ClickHouse 的压缩率——一个多少被低估的特性！

![tweet_1842113023890137251_20241016_155508_via_10015_io.png](https://clickhouse.com/uploads/tweet_1842113023890137251_20241016_155508_via_10015_io_4844142657.png)

---

## 总结

- **本月的产品主线是「刷新式物化视图更好用了」**：24.9 的 `APPEND` 把刷新语义从替换扩展出追加，快照表与外部 API 轮询两类需求终于不用再自己搭调度。
- **社区侧的数字比文案更有信息量**：600 台机器、100 PB 压缩数据，说明 ClickHouse 的单集群规模在真实生产里已经能顶到 PB 级；而 28 次提交全部集中在 `OPTIMIZE`、`FINAL`、`IN` 这类执行细节上，也说明性能优化往往落在这些「小」地方。
- **两篇外部文章值得按阶段读**：正在选型就看嵌入式分析的初印象，已经在跑管道就看 Marais 的幂等写入——后者依赖重复块检测 + 物化视图侧设置，缺一个就会出现双份数据。
- **pancake SQL 的启示不是 SQL 技巧本身**，而是「一个面板发 10 条查询」这种由 BI 层生成的低效模式，可以在查询侧用嵌套分组 + limit 一次性收掉，收益是数量级的。
- **`JSON` 类型在 24.9 只是「能查了」**（补上聚合函数），离好用还差一段；同期预告的 BYOC、Compute-Compute 分离、`JSON` GA 才是 Cloud 侧的观察重点。
