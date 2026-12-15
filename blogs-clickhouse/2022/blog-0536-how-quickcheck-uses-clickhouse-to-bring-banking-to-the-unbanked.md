# QuickCheck 如何用 ClickHouse 把银行服务带给无银行账户人群

> 原文标题：How QuickCheck uses ClickHouse to bring banking to the Unbanked
> 原文链接：https://clickhouse.com/blog/how-quickcheck-uses-clickhouse-to-bring-banking-to-the-unbanked
> 发布日期：2022-07-11
> 原文作者：Luis Rodrigues

---

## 核心要点

- 尼日利亚有超过 6000 万成年人无法获得银行服务、1 亿人无法获得信贷，QuickCheck 用 AI 驱动的 neo-banking 产品切入这个缺口
- QuickCheck 的 App 下载量超过 200 万次，已处理 450 万+ 微贷申请，团队 150+ 人分布于尼日利亚与葡萄牙
- ClickHouse 上线两年后（截至 2022 年），公司内 50+ 人每天使用由它驱动的看板，用于财务分析、欺诈分析与监控
- 贷款数据以每日快照方式入库，每天加载数十万行，用于组合风险与财务指标计算
- 同样一份「全量贷款状态」分析，在 Postgres 上会超时永远跑不完，在 ClickHouse 上不到 5 秒
- 架构上保持 Postgres 存事务、Python 复制到 ClickHouse、Metabase 做展示，明确不在 ClickHouse 里做更新/删除

## 导读

QuickCheck 是一家总部在拉各斯的金融科技公司，目标是把银行和信贷服务给到尼日利亚大量没有账户的人群。这篇是他们联合创始人兼 CTO 的第一人称经验谈，讲清了为什么把分析从 Postgres 挪到 ClickHouse、当时用了哪些能力、以及怎么划分两种数据库的职责边界。文章最有说服力的地方是一个具体数字对比：对「每笔贷款自发放以来每天的状态」这种上亿行的分析，Postgres 会超时，ClickHouse 不到 5 秒。读完之后你会明白，在这类「每天给所有实体拍一张快照」的建模下，列式存储带来的差距不是十倍，而是「能做」与「不能做」的区别。

---

在这篇博客中，我们听到了 Luis Rodrigues 的分享，他是 QuickCheck 的联合创始人兼 CTO。QuickCheck 是一家高速成长的金融科技创业公司，总部位于尼日利亚拉各斯。

在尼日利亚，有超过 6000 万成年人被排除在银行服务之外，另有 1 亿人无法获得信贷。QuickCheck 的使命是为得不到充分服务的消费者提供金融服务，它利用人工智能提供基于 App 的 neo-banking 产品。

QuickCheck 的移动 App 已被超过 200 万人下载，并处理了 450 万+ 笔微贷申请。150 多人的团队分布在尼日利亚和葡萄牙两地。

## **ClickHouse 支撑多种用例**

QuickCheck 从两年前开始使用 ClickHouse，用于多种场景，包括财务数据分析、欺诈分析和监控数据。目前公司内有 50 多人每天使用由 ClickHouse 驱动的看板来完成日常工作。

QuickCheck 应用会分析客户贷款数据的完整历史，方式是每日快照。每天有数十万行数据被加载进 ClickHouse。在这些数据之上，我们做组合风险分析，并构建组合分析所需的财务指标。

![QuickCheck 看板一](https://clickhouse.com/uploads/quickcheck1_bc35b189ad.png)

![QuickCheck 看板二](https://clickhouse.com/uploads/quickcheck2_31cc6c8054.png)

ClickHouse 也用于我们的运营看板。我们把来自不同服务的数据聚合进 ClickHouse，再用 Metabase 做看板。

![QuickCheck 界面](https://clickhouse.com/uploads/Quick_Check_UI_854836e406.webp)

我们的欺诈团队用 ClickHouse 为他们的评分模型收集数据。我们从客户手机以及其他更传统的来源收集数万个数据点。ClickHouse 被用来处理所有这些短信，并提取出用于评分和欺诈模型的有价值信息。

> 我喜欢 ClickHouse，因为管理它的团队说——它就是自己跑起来的，像魔法一样，太厉害了。

## ClickHouse 架构

![QuickCheck 的 ClickHouse 架构](https://clickhouse.com/uploads/quickcheck3_63e0038fa7.png)

上图展示了 QuickCheck 当前的 ClickHouse 架构。数据存放在 Postgres 中，由 Python 复制到 ClickHouse。最上层是 Metabase 作为界面。所有人都用 SQL 写查询。有些人用机器学习模型做数据科学和欺诈检测，他们通过 SQLAlchemy 直接连接。

还有一点也很重要：ClickHouse 是列式数据库，不支持事务，更新和删除非常慢。所有事务数据都应保存在 Postgres（或其他 OLTP 数据库）里，ClickHouse 应该被用于它最擅长的事：OLAP 查询。不过，我们对 [22.4](https://clickhouse.com/docs/en/whats-new/changelog/) 版本中发布的[事务支持](https://github.com/ClickHouse/ClickHouse/issues/22086)实验性功能感到很兴奋，也期待去试。

> 💡 **译注**：这条边界值得强调，因为它决定了整套架构的形状。ClickHouse 的强项是「一次写入、大批量扫描」——列式存储加上按块压缩，让聚合只读需要的列。而更新/删除在 MergeTree 里本质是「另写一个带标记的版本，之后靠后台合并消掉」，代价远高于原地改写一行。所以「事务数据留 Postgres、分析数据进 ClickHouse」不是保守，而是让两边各自待在自己的高效区。反过来说，如果业务真的需要频繁改一行贷款状态，正确做法是把变更写成新快照追加进去，而不是去做 UPDATE。

## **在 ClickHouse 是「瞬间」，在 Postgres 是「永远」**

对我来说，ClickHouse 最重要的一点就是它的纯粹性能。你写一条跨数十万行的聚合查询，结果就在那儿；如果你想在这个结果上画看板，是瞬间的事。这基本就是我们开始用它的原因——为了做看板。

我们意识到在 Postgres 里有太多数据，处理起来要花永远那么久，于是开始把它搬到 ClickHouse。在 ClickHouse 里是瞬间，在 Postgres 里是永远。

如果我试着做过去一年的财务分析，在 Postgres 里是不可能的，数据库会超时，永远跑不完。原因是我们有上亿行数据，记录着每一笔贷款自发放以来每天的状态和属性。在 ClickHouse 里，这不到 5 秒。

## **用到的 ClickHouse 特性**

我们目前使用的主要 ClickHouse 特性有：

* 聚合函数（AVG、SUM 等），跨上亿行数据生成看板
* 窗口函数、统计函数
* 列压缩，节省磁盘空间占用

## **给其他 ClickHouse 用户的建议**

我对正在考虑使用 ClickHouse 的人的建议就是：直接试。如果你有一些非常慢的查询，就应该在 ClickHouse 里测一下。我们对性能和各方面都非常满意。

更多信息请访问 [https://quickcheck.ng/](https://quickcheck.ng/)。

## 总结

- **起点是看板，不是替换数据库**：QuickCheck 引入 ClickHouse 的最初动因就是「在聚合结果上画图要瞬间响应」，事务仍然留在 Postgres。
- **每日快照是这类金融分析的通用建模**：把每笔贷款每天的状态各写一行，历史与当前状态在同一个模型里，查询只需按日期切片；代价是行数随天数线性膨胀，因此必须用列式库。
- **差距不是倍数而是可行性**：同一份「过去一年财务分析」在 Postgres 上超时跑不完，在 ClickHouse 上不到 5 秒——当数据量越过某个阈值，讨论「快多少倍」已经没有意义。
- **职责边界要写死**：ClickHouse 不支持事务、更新删除很慢，所以变更新数据应该写成新快照追加，而不是 UPDATE；作者明确要求在 Postgres 存事务。
- **团队规模也能撑住**：150 多人的公司里 50 多人日常用 ClickHouse 看板，运维侧的评价是「它自己就跑起来了」，说明低运维负担是这类小团队选型的关键权重。
- **要注意的边界**：文中提到的 22.4 事务支持当时仍是实验特性，不适合承载生产事务负载。

一句话概括：QuickCheck 用 ClickHouse 换来的不是更快的报表，而是「原本问不出来的问题现在能问」。
