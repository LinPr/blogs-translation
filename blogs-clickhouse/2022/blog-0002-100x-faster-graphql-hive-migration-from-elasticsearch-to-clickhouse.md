# 快 100 倍：GraphQL Hive 从 Elasticsearch 迁移到 ClickHouse

> 原文标题：100x Faster: GraphQL Hive migration from Elasticsearch to ClickHouse
> 原文链接：https://clickhouse.com/blog/100x-faster-graphql-hive-migration-from-elasticsearch-to-clickhouse
> 发布日期：2022-11-03
> 原文作者：The Guild

---

## 核心要点

- GraphQL Hive 存储每一次 HTTP 请求的细节，同样的高百分位聚合查询在 Elasticsearch 上基线约 **10 秒**，换 ClickHouse 后约 **100ms**。
- 迁移前实测了四个候选：InfluxDB 约 **5 秒**、TimescaleDB 约 **3 秒**、ClickHouse 约 **100ms**；Druid 因复杂度未测。
- 淘汰 Elasticsearch 的两个直接原因：查询变慢随数据量线性恶化，以及**一个大客户会拖慢其它小客户的查询**——按用户建索引也没能救回来。
- 数据集为 2000 万行、其中一个用户占了一半，专门用来暴露高基数场景下"重用户"对他人查询的影响。
- 迁移方式是**双写一整月**（预览期数据 TTL 只有 30 天），读路径再切到 ClickHouse，实现零停机且随时可回退。
- 切换后整体平均提升 **100 倍**，月处理量从数百万行扩到数十亿行；下一步是把单实例迁到 ClickHouse Cloud 以获得分片与复制。

## 导读

这是一篇由 The Guild 撰写的客座文章，讲他们把 GraphQL Hive 的监控与分析后端从 Elasticsearch 换成 ClickHouse 的全过程。文章回答的是"一个按用户维度切分、数据只追加、带 TTL 的可观测性负载，该选什么存储"这个问题，结论是 ClickHouse 在同等数据上快了约 100 倍，且能扛住高基数。除了选型对比表，文中还给出了不复杂的零停机迁移路径——双写一个完整 TTL 周期。读完你能拿到一份可复用的选型方法：先构造一个含"大客户"的合成数据集，再只看自己要跑的那几个高百分位查询。

---

*我们欢迎 The Guild 作为客座作者来到本博客。往下读，了解他们为什么使用 ClickHouse，以及从 Elasticsearch 迁移过来的旅程。*

## GraphQL Hive 是什么？

GraphQL Hive 是一个面向 GraphQL API 的 Schema Registry、监控与分析解决方案。

作为完全开源的工具，GraphQL Hive 帮你追踪变更历史、避免破坏 API，并分析 API 的流量。

GraphQL Hive 让你清楚 GraphQL API 是如何被使用的、最终用户的体验如何。

## GraphQL 是什么？

对不熟悉 GraphQL 的读者：它是一种前后端之间的通信协议。推荐阅读 GraphQL 基金会写的 [Introduction to GraphQL](https://graphql.org/learn/)——我们 The Guild 也是该基金会的成员。

![GraphQL.png](https://clickhouse.com/uploads/Graph_QL_1eb711ebe4.png)

如你所见，只有一小部分数据被取回，项目的名称和贡献者没有被触碰。这正是 GraphQL Hive 在做的事：研究并分析 GraphQL API 的使用情况。

## 一个用于 GraphQL API 监控的数据库

先解释一下 GraphQL Hive 处理的是哪几类数据。

我们可以把它们分成三桶：

- Schema Registry
- Monitoring
- Analytics

本文将主要聚焦监控与分析这两个功能，它们最终是最难扩展的部分。

GraphQL Hive 试图回答以下问题：

- GraphQL API 的消费者是谁？
- GraphQL API 的哪些部分被消费了，被谁消费？
- GraphQL API 的性能如何？

为了回答这些问题，GraphQL Hive 会分析每一个 HTTP 请求，并收集：

- API 消费者的名称与版本
- 被请求的类型与字段列表（如 User、Comment、User.id、User.name）
- 整体延迟
- 请求体

GraphQL Hive 会存储每一个 HTTP 请求的细节。

## 之前的 GraphQL Hive……

这类数据本就不该被修改，需要 TTL 机制，以及一组用于分析与数据聚合的函数。

我们决定用 Elasticsearch，因为它满足了所有条件，而且足够灵活，可以随产品一起演进。

## Elasticsearch 的问题

我对 Elasticsearch 最大的顾虑是查询语言。The Guild（GraphQL Hive 背后的公司）的每个人都熟悉 SQL，而基于 JSON 的语言意味着陡峭的学习曲线。

在预览计划期间的某个时刻，我们撞上了第一批扩展问题。

随着存储的数据越来越多，平均响应时间越来越慢。

另一个问题与索引有关。一个大用户会影响其它小用户的查询性能。

我们尝试通过为每个用户建索引来改善，但由于 Elasticsearch 的整体速度远低于预期，我们开始寻找替代方案。

## Elasticsearch 的替代品

寻找替代品时，这些是我们的要求：

- 易于学习和维护
- 出色的性能
- 适合分析与数据聚合
- 内置 TTL
- 类型系统
- 高基数不成为问题

必须说，数据库比人多，基准测试更多，而且结论各不相同。

经过调研，我们决定测试 **InfluxDB**、**TimescaleDB**、**Druid** 和 **ClickHouse**。

我们构造了一个 2000 万行的数据集，其中一个用户占了其中一半。为了衡量性能，我们尝试计算几个高百分位，看一个大用户是否会影响其它更小用户的查询性能。

## 基线是 Elasticsearch 的 10s。

我们对 **InfluxDB** 抱有很大期待，它看起来是个极快的时序数据库。不幸的是，和许多时序数据库一样，它在现代可观测性平台常见的高基数数据上很吃力。GraphQL Hive 里每一个采集到的 HTTP 请求，都可能在所有用户维度上被打上无穷多种值的标签。

而且对我们来说上手真的很难。

**查询时间约 5s。**

下一个是 **TimescaleDB**。我们喜欢它说 SQL、支持表之间关系这一点。整体性能比我们在 Elasticsearch 上体验到的要好得多。

**响应时间接近 3 秒。**

在我们调研的时候（2021 年 4 月），**ClickHouse** 对我们来说还很神秘。我们没怎么听说过它，只找到少数几个案例研究。它看起来和 TimescaleDB 很像，但提供了多得多的数据分析函数，而它的表引擎集合简直完美契合我们的用例。

**查询时间是……约 100ms。**

我们没有测 Druid，它显得太复杂了。尽管它也许能处理海量数据，我们想找的是简单又强大的东西，而 ClickHouse 看起来正合适。

![average_read_time.png](https://clickhouse.com/uploads/average_read_time_1e59bdec8f.png)

## 从 Elasticsearch 迁移

从 Elasticsearch 到 ClickHouse 的迁移是逐步完成的，并不复杂。

在预览计划期间，采集数据的 TTL 只有 30 天。

所以我们决定同时往两个目的地写数据，写满一整个月。这让我们能无缝地把读操作切到 ClickHouse，且零停机。

{{< figure src="/images/posts/clickhouse/blog-0002-100x-faster-graphql-hive-migration-from-elasticsearch-to-clickhouse/01-flow.svg" caption="零停机迁移的机制：双写覆盖一个完整 TTL 周期后，两份数据在保留窗口内完全等价，因此读路径切换只是改一个开关，回退成本为零。" >}}

## GraphQL Hive 与 ClickHouse

切换之后，相比之前的数据管道，我们在平均值上看到了 100 倍的提升。

> ClickHouse 帮我们从容地把规模从每月数百万行扩到数十亿行。

如果你对我们的数据库结构和 ClickHouse 的用法感兴趣，建议你看一下 [GitHub 上的源码](https://github.com/kamilkisiela/graphql-hive/blob/64e53f207b413f8bb222eabd6aeb437e3300dbfd/packages/services/storage/migrations/clickhouse.ts#L4-L189)。

我们还写了一篇更[深入的文章](https://the-guild.dev/blog/graphql-hive-and-clickhouse)，解释我们的 ClickHouse 设置，以及我们如何每月处理数十亿个 GraphQL 请求。

> 💡 **译注**：为什么"双写一整个 TTL 周期"是这里的关键而不是"双写几天"？因为预览期的数据保留期是 30 天，只有写满 30 天，ClickHouse 里才会同时拥有"最近 30 天"的完整历史——否则切读之后，那些只存在于 Elasticsearch 里的老数据就查不到了。换句话说，双写窗口的下界由**数据保留期**决定，而不是由迁移难度或验证时长决定；这个规则对任何"两个存储保留策略不同"的迁移都成立。

## 用 ClickHouse Cloud 更进一步

我们当前的数据管道用的是单实例 ClickHouse。它运行得很好，到目前为止没遇到任何问题，但把它扩到更多节点的需求终究会到来。

所以我们开始向 **ClickHouse Cloud** 迁移。

得益于它开箱即用的分片与复制支持，我们可以专注于开发新功能，把剩下的交给 ClickHouse Cloud。

---

## 总结

- **对这类负载，差距是数量级的**：只追加、按用户切分、高基数标签、需要 TTL 的可观测性数据，在 Elasticsearch 上基线约 10 秒，换 ClickHouse 后约 100ms，切换后整体平均快 100 倍。
- **选型胜负很早就定了**：InfluxDB 卡在高基数标签上（约 5s），TimescaleDB 说 SQL 但分析函数不够（约 3s），Druid 因运维复杂度被直接排除；ClickHouse 同时满足"易维护 / 高性能 / 擅聚合 / 内置 TTL / 有类型系统 / 不怕高基数"六条硬性要求。
- **迁移的难点是"什么时候敢切"，不是"怎么切"**：双写一个完整 TTL 周期（此例 30 天）后才切读，让回退成本变成零；双写窗口的下界由数据保留期决定，短于它就会出现"新库查不到"的历史空洞。
- **适用边界**：这是 2022 年 11 月的实测，Elasticsearch 与 TimescaleDB 后续版本改善很多，绝对倍数不宜直接套用到今天的选型；测试数据集是 2000 万行合成数据，只覆盖查询延迟，未涉及写入吞吐、并发与成本。
- **文中未验证的部分要打折扣**：作者当时仍跑在单实例上，分片与复制的收益是迁移到 ClickHouse Cloud 之后的预期而非实测结果。
- **选型方法可复用**：用自己真实会发的那几条查询（这里是高百分位聚合）去测，并刻意在数据集里放一个"占了一半数据的重用户"——正是它暴露了 Elasticsearch 上用户之间相互拖累的问题。
