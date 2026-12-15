# ClickHouse 2024 年 3 月通讯

> 原文标题：March 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/newsletter-march-2024
> 发布日期：2024-03-18
> 原文作者：ClickHouse

---

## 核心要点

- **24.2 版本**改进数据摄入：自适应异步插入（adaptive asynchronous inserts）让攒批更聪明、更高效；文件格式检测在扩展名缺失或错误时仍能识别；距离函数完成向量化，加速 RAG 应用里的向量检索。
- **chDB** 正式加入 ClickHouse 家族——这个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎，其作者兼主要贡献者 Auxten 一并加入，专注演进 chDB 并更紧密地融入 ClickHouse 生态。
- **One Trillion Row Challenge**：Dale McDiarmid 在 **3 分钟内**查完存放在 S3 上 **10 万个 Parquet 文件**里的 **1 万亿行**数据，AWS spot 实例花费 **0.56 美元**。
- 一篇博客把 **2600 万行**观测数据的查询从 **693 秒**降到物化视图的 **11 秒**，再通过存储**聚合状态**而非标量值做到**亚秒级**响应。
- **Rill** 新增 ClickHouse 连接器，用于构建亚秒级性能的运营看板。
- 本月精选社区成员是 iVendi 研发副总裁 **Steve Flitcroft**，在社区 Slack 里以 redsquare 之名帮助大量用户解决可刷新物化视图、查询提速与表引擎问题。

## 导读

这是 ClickHouse 2024 年 3 月的月度通讯，把过去一个月实时数据仓库周边发生的事收在一处。本月最重的一件事不是版本发布，而是 chDB 归入 ClickHouse 旗下——嵌入式引擎这条线从「周边项目」变成了官方产品线的一部分。24.2 的方向则在摄入侧：异步插入的自适应攒批、格式检测的容错，都是让「把数据弄进来」更少拧参数。另外两条外部文章值得一读：1 万亿行、0.56 美元的那次挑战，以及把物化视图从 11 秒再压到亚秒的聚合状态技巧。读完你能快速判断这几件事里哪些值得回原站深读。

---

欢迎阅读 3 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。

本月内容包括：为数据摄入带来实用特性的 24.2 版本、面向 ClickHouse 的 Rill 看板，以及用聚合状态把物化视图加速 10 倍。

## 本期内容 {#inside-this-issue}

- [本月精选社区成员](https://clickhouse.com/blog/newsletter-march-2024#featured-community-member)
- [24.2 版本](https://clickhouse.com/blog/newsletter-march-2024#242-release)
- [面向 ClickHouse 的 Rill 看板](https://clickhouse.com/blog/newsletter-march-2024#rill-dashboards-for-clickhouse)
- [One Trillion Row Challenge](https://clickhouse.com/blog/newsletter-march-2024#the-one-trillion-row-challenge)
- [用聚合状态把物化视图加速 10 倍](https://clickhouse.com/blog/newsletter-march-2024#10x-faster-materialized-views-with-aggregation-states)
- [chDB 加入 ClickHouse 家族](https://clickhouse.com/blog/newsletter-march-2024#chdb-joins-the-clickhouse-family)
- [本月最佳帖子](https://clickhouse.com/blog/newsletter-march-2024#post-of-the-month)
- [近期活动](https://clickhouse.com/blog/newsletter-march-2024#upcoming-events)

## 本月精选社区成员 {#featured-community-member}

本月的精选社区成员是 Steve Flitcroft，iVendi 的研发副总裁。

![202403-community-member.png](https://clickhouse.com/uploads/202403_community_member_9cabc4e707.png)

Steve 更为人熟知的身份大概是在 [ClickHouse 社区 Slack](https://clickhouse.com/slack) 上的 redsquare，他在那里帮助了很多用户解决使用 ClickHouse 时遇到的问题。

无论是可刷新物化视图的疑问、如何给查询提速，还是理解 ClickHouse 的表引擎，Steve 都能帮上忙！

[在 LinkedIn 上关注 Steve](https://www.linkedin.com/in/steveflitcroft/)

## 24.2 版本 {#242-release}

![24.2.2.png](https://clickhouse.com/uploads/24_2_2_b7ee0b202f.png)

24.2 版本为数据摄入增加了一些实用特性。自适应异步插入让数据攒批更聪明、更高效。此外，即使文件扩展名缺失或错误，ClickHouse 现在也能更聪明地识别文件格式。我们还向量化了距离函数，加速了 RAG 应用中的向量检索。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-02)

> 💡 **译注**：异步插入解决的是「客户端一行一插」造成的 part 爆炸——每次 `INSERT` 都生成一个 part，后台合并线程追不上写入速度，就会出现 `Too many parts`。但固定大小的攒批窗口有个缺陷：低流量时段攒不满，数据就迟迟不落盘，查询看不到；高流量时又会攒得过大。自适应异步插入改成按实际到达速率动态调整攒批窗口，让低流量时延迟可控、高流量时批更大。这也是为什么它值得单独拿出来讲：它把「攒批」从静态配置变成了运行时自适应。

## 面向 ClickHouse 的 Rill 看板 {#rill-dashboards-for-clickhouse}

![clickhouse-rill.png](https://clickhouse.com/uploads/clickhouse_rill_7699d6f965.png)

Rill 是一款商业智能工具，让你构建亚秒级性能的快速运营看板。他们在 FOSDEM 上遇到了 ClickHouse 联合创始人兼 CTO Alexey，这个月就加上了 ClickHouse 连接器。在一篇博客里，Nishant Bangarwa 解释了连接器的工作原理，并给出了把第一个 Rill / ClickHouse 看板跑起来的分步说明。

[阅读这篇博客](https://www.rilldata.com/blog/operational-bi-embedded-dashboards-for-clickhouse)

## One Trillion Row Challenge {#the-one-trillion-row-challenge}

![1trillion_row_challenge.png](https://clickhouse.com/uploads/1trillion_row_challenge_37514baf99.png)

2 月初，Dask 发起了 [1 万亿行挑战](https://medium.com/coiled-hq/one-trillion-row-challenge-5bfd4c3b8aef)，要求参赛者查询分散在 S3 上 10 万个 Parquet 文件里的 1 万亿行数据。我们常驻的挑战专家 Dale McDiarmid 着手干活，最终在 **3 分钟内**跑完了查询，用 AWS spot 实例花了 **0.56 美元**。在博客里，Dale 解释了他如何优化查询性能，包括瓶颈定位与挑选最合适的 AWS 机器规格。

[阅读这篇博客](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)

## 用聚合状态把物化视图加速 10 倍 {#10x-faster-materialized-views-with-aggregation-states}

![query.png](https://clickhouse.com/uploads/query_b6bfa62d41.png)

Sayed Alesawy 写了一篇博客，带我们过了一遍提升观测数据查询性能的多种技巧。一个跑在 2600 万行上的初始查询要 693 秒，用物化视图降到 11 秒。但业务需要亚秒级响应，而这通过存储[聚合状态](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states#working-with-aggregation-states)而不是标量值实现了。

[阅读这篇博客](https://sayedalesawy.hashnode.dev/how-to-use-clickhouse-aggregation-states-to-boost-materialized-views-performance-by-more-than-10-times)

> 💡 **译注**：物化视图通常存的是「已经算完的标量」，比如 `count()`、`avg()` 的结果。这样做查询快，但精度被锁死在你建视图时选的那个粒度上——用户想按另一个维度再切一刀，就只能在预聚合结果上硬凑，或者退回原始表。聚合状态（`AggregateFunction` 类型）存的是「还没算完的中间态」，它保留可合并性：不同粒度的中间态可以继续 `merge` 成新的粒度，`uniq`、分位数、`avg` 这类本来就靠中间态工作的函数尤其受益。代价是状态占空间、且只能用对应的 `Merge` 组合器读取——这就是为什么它换来的是亚秒级，而不是零成本。

## chDB 加入 ClickHouse 家族 {#chdb-joins-the-clickhouse-family}

![Option 6.png](https://clickhouse.com/uploads/Option_6_cff43ad3dc.png)

本月最大的新闻是：chDB——一个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎——现在成为 ClickHouse 的一部分。chDB 的创造者与主要贡献者 Auxten 加入我们，一起专注演进 chDB，并让它与 ClickHouse 生态更紧密地集成。我们很想知道你希望我们接下来做什么，可以通过 [chDB GitHub 讨论区](https://github.com/orgs/chdb-io/discussions)告诉我们。

[阅读公告](https://clickhouse.com/blog/chdb-joins-clickhouse-family)

## 本月最佳帖子 {#post-of-the-month}

![tweet-1765785275014557831 (2).png](https://clickhouse.com/uploads/tweet_1765785275014557831_2_0f58e6ad0e.png)

本月我最喜欢的一条推文来自 [Michael E. Driscoll](https://twitter.com/medriscoll)（Rill Data 创始人），讲的是 chDB 加入 ClickHouse。[点这里查看](https://twitter.com/medriscoll/status/1765785275014557831)

## 近期活动 {#upcoming-events}

- [v24.3 ClickHouse 社区电话会议](https://clickhouse.com/company/events/v24-3-community-release-call) —— 3 月 26 日
- [免费 ClickHouse 培训](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 3 月 27 日与 28 日
- [班加罗尔 meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/299479850/) —— 3 月 23 日
- [AWS Summit 巴黎](https://clickhouse.com/company/events/2024-03-aws-summit-paris) —— 4 月 3 日
- [AWS Summit 阿姆斯特丹](https://clickhouse.com/company/events/2024-04-aws-summit-amsterdam) —— 4 月 9 日
- [苏黎世 meetup](https://www.meetup.com/clickhouse-switzerland-meetup-group/events/299628922/) —— 4 月 16 日
- [哥本哈根 meetup](https://www.meetup.com/clickhouse-denmark-meetup-group/events/299629133/) —— 4 月 23 日
- [v24.4 ClickHouse 社区电话会议](https://clickhouse.com/company/events/v24-4-community-release-call) —— 4 月 30 日
- [斯德哥尔摩 meetup](https://www.meetup.com/clickhouse-stockholm-user-group/events/299752651/) —— 5 月 22 日
- [迪拜 meetup](https://www.meetup.com/clickhouse-dubai-meetup-group/events/299629189/) —— 5 月 28 日

## 总结

- **本月最重要的战略动作是 chDB 并入**：嵌入式引擎让 ClickHouse 能在进程内、无服务端的情况下跑起 OLAP 查询，这条路通向的是数据科学工作流与边缘场景，而不是替代服务端集群。
- **24.2 的三项都在解决「把数据弄进来」**：自适应异步插入治 part 爆炸，格式检测治脏文件，向量化距离函数治向量检索——都是让用户少拧参数。
- **1 万亿行的 0.56 美元是成本叙事**：真正的信息不是「3 分钟」这个数字，而是 spot 实例 + 列式扫描 + 分区裁剪组合起来后，单次查询的边际成本可以低到用「美分」来衡量。
- **聚合状态那一篇是本月最值得回原文的技术内容**：它讲清了一个常被误解的点——物化视图的预聚合粒度一旦定死就很难改，而存中间态保留了改粒度的余地。
- **本月社区内容偏运营**：Rill 连接器、Steve 在 Slack 的答疑、各地 meetup，属于生态扩散，不是产品能力变化。

