# ClickHouse 2023 年 3 月通讯：参与共建 ClickHouse

> 原文标题：ClickHouse Newsletter March 2023: Contributing to ClickHouse
> 原文链接：https://clickhouse.com/blog/newsletter_2023_march
> 发布日期：2023-03-23
> 原文作者：ClickHouse

---

## 核心要点

- **v23.2 版本**包含 **18 项新功能、30 项性能优化、43 个 bug 修复**，主线是 SQL 语言能力与集成能力的扩展。
- **多阶段 `PREWHERE`** 把过去的两步执行流程改写为可多段的过滤链，目标是减少查询真正需要读取的行数。
- **支持读取 Apache Iceberg v1**（v2 支持即将到来），通过 `iceberg` 表函数与 `Iceberg` 表引擎接入，把数据湖里的文件当作有 schema 的表来查。
- 新增**相关系数矩阵**计算能力，可以一次性给出表中任意两列之间的相关系数。
- 本月查询用两个月度聚合的思路统计**累计独立贡献者**：先用 `uniqState` 生成每月去重草图，再用 `uniqMerge` 在窗口函数里逐月合并。
- 优化后的查询耗时从 **0.032 秒**降到 **0.024 秒**，处理行数从 202.50 千行降到 181.30 千行；截至 **2023-03**，ClickHouse 仓库的累计 PR 贡献者已达 **1441 人**。

## 导读

这是 ClickHouse 2023 年 3 月的月度通讯。版本部分值得留意的是三个方向性动作：`PREWHERE` 从两段式走向多段式、Iceberg 支持落地、统计函数补上相关矩阵——分别对应查询优化、数据湖接入和数据分析三块能力。本月查询部分则是一个可复用的技巧：当「按月的独立用户数」和「累计独立用户数」需要同时在一张结果里出现时，用 `uniqState` / `uniqMerge` 比用数组去重更省——它把去重草图当作值在窗口函数里传递。这个模式在 ClickHouse 里适用范围远不止贡献者统计。

---

怎么转眼就要到春天了？我们在 ClickHouse 一如既往地忙碌：写新内容、办活动、发版本，当然……还有尽可能多地把内部细节分享给你们。本月通讯我们调整了顺序，让你更快读到「本月查询」，而惯例的阅读清单和近期活动挪到了底部。

顺便说一句，如果你是在我们的网站上读到这篇的，你知道每月通讯也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html?utm_medium=email&utm_source=clickhouse&utm_campaign=newsletter)订阅。

## ClickHouse v23.2

- 18 项新功能。
- 30 项性能优化。
- 43 个 bug 修复。

有多项 SQL 语言特性和集成能力扩展。不过一如既往，有几条头条级别的变化值得一看。你可以在 [v23.2 博客文章](https://clickhouse.com/blog/clickhouse-release-23-02)里读到所有功能细节；如果感兴趣，别忘了报名 [v23.3 线上发布会](https://clickhouse.com/company/events/v23-3-release-webinar)（欢迎提问）。

**多阶段 PREWHERE**

`PREWHERE` 子句从 ClickHouse 第一个开源版本起就是一项功能。这项优化的目的是减少查询需要读取的行数，在 22.2 之前它使用的是两步执行流程。

**支持 Apache Iceberg**

ClickHouse 目前支持通过 `iceberg` 表函数和 `Iceberg` 表引擎读取 Iceberg 格式的 v1（v2 支持即将到来！）。这种表格式越来越流行，已迅速成为数据湖中管理数据的行业标准。Iceberg 以开放、可访问的方式，为数据湖中的文件带来了类似 SQL 表的功能。

**支持相关矩阵**

在 23.2 中，我们新增了对计算相关矩阵的支持。提醒一下，相关矩阵是一张表，包含表中所有可能值两两之间的相关系数。这是一种对大数据集做概览、并识别出强正相关或强负相关列的简便方法。

> 💡 **译注**：为什么 `PREWHERE` 要走向多阶段？ClickHouse 的读取是按 granule 走的，`PREWHERE` 的价值在于先只读过滤所依赖的那几列，把不满足条件的 granule 早早剪掉，再去读其余列。单级 `PREWHERE` 只能表达「一组条件」，多级则允许把「最便宜、选择性最高」的条件放前面，逐级收窄——这在高基数列上差别很明显，因为省下的是 I/O 而不是 CPU。

## 本月查询 —— 「参与共建 ClickHouse」

实时分析是一个重要、而且常常被误解的概念。「实时」可以指数据进入的那一刻、转换的那一刻、与应用交互的那一刻，或者……很关键地……关注发生的那一刻。

上周我们突然对一件事产生了兴趣：各个 ClickHouse 仓库的贡献者数量（随时间变化），以及每月独立用户数。这条查询本身结果相当有意思。

这有一点挑战性，因为我们要的是**累计**独立用户，而不只是每月的独立人数。为此，我们先通过聚合函数 `groupArrayDistinct` 生成一个按月分组的独立贡献者数组（`uniq_users`）（参见我们[最近关于聚合函数的博客](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)）。接着用一个窗口函数对这些月度数组分组，为每个月生成一个「截至目前的所有独立贡献者」数组。最后在外层查询里统计每一列中不重复值的数量。

查询本身相当直白，如下所示（也可以在 [ClickHouse Play](https://sql.clickhouse.com?query_id=KIZPJXDYG1QB6DQDFSAVIE) 上查看）。

```sql
SELECT
    month,
    arrayUniq(cul_users) AS cul_users,
    arrayUniq(uniq_users) AS uniq_users
FROM
(
    SELECT
        month,
        groupArrayDistinctArray(uniq_users) OVER (ORDER BY month ASC) AS cul_users,
        groupArrayDistinct(actor_login) AS uniq_users
    FROM default.github_events
    WHERE (repo_name LIKE 'ClickHouse%') AND (event_type = 'PullRequestEvent')
    GROUP BY toStartOfMonth(created_at) AS month
    ORDER BY month ASC
)

┌──────month─┬─cul_users─┬─uniq_users─┐
│ 2018-08-01 │         2 │          2 │
│ 2018-10-01 │         4 │          2 │
│ 2018-11-01 │         4 │          2 │
│ 2018-12-01 │         7 │          5 │
│ 2019-02-01 │         8 │          2 │
│ 2019-03-01 │         9 │          1 │
│ 2019-05-01 │        10 │          2 │
│ 2019-06-01 │        10 │          2 │
│ 2019-07-01 │        12 │          3 │
│ 2019-08-01 │        15 │          5 │
│ 2019-09-01 │        38 │         31 │
│ 2019-10-01 │        75 │         60 │
│ 2019-11-01 │       114 │         77 │
│ 2019-12-01 │       145 │         81 │
…
│ 2022-06-01 │      1118 │        122 │
│ 2022-07-01 │      1157 │        121 │
│ 2022-08-01 │      1208 │        120 │
│ 2022-09-01 │      1239 │        118 │
│ 2022-10-01 │      1280 │        131 │
│ 2022-11-01 │      1317 │        133 │
│ 2022-12-01 │      1344 │        119 │
│ 2023-01-01 │      1374 │        123 │
│ 2023-02-01 │      1405 │        142 │
│ 2023-03-01 │      1441 │        124 │
└────────────┴───────────┴────────────┘


53 rows in set. Elapsed: 0.032 sec. Processed 202.50 thousand rows, 8.18 MB (6.25 million rows/s., 252.65 MB/s.)
```

这是第一次尝试，语法上并不算尽可能简洁——但速度依然惊艳。在查阅资料、对状态函数有所领悟之后，我们意识到可以在查询时用它们把状态从一个子查询传下去——而不只是用来[存放物化视图的中间状态](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)。下面的查询用 [`uniqState`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-state) 返回每月独立贡献者的「草图」，然后用一个简单的窗口函数，通过 [`uniqMerge`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-state) 对这些草图做累计合并。

```sql
WITH states AS
    (
        SELECT
            month,
            uniqState(actor_login) AS uniq_users
        FROM default.github_events
        WHERE (repo_name LIKE 'ClickHouse%') AND (event_type = 'PullRequestEvent')
        GROUP BY toStartOfMonth(created_at) AS month
        ORDER BY month ASC
    )
SELECT
    month,
    uniqMerge(uniq_users) OVER (ORDER BY month ASC) AS cul_users
FROM states

53 rows in set. Elapsed: 0.024 sec. Processed 181.30 thousand rows, 8.32 MB (7.47 million rows/s., 343.05 MB/s.)
```

于是数组函数、聚合组合器和状态函数全都用上了，只写了 2 条查询……噢，还省下了 8 毫秒……积少成多。

> 💡 **译注**：为什么这一版更好，而不是「写法更花哨」？`groupArrayDistinct` 要把每月的所有用户 ID 真的物化成数组，再交给 `groupArrayDistinctArray` 逐月累积，内存和中间结果都随用户数线性增长。`uniqState` 存的是定长的 HyperLogLog 式草图：每月一行、体积恒定，窗口函数里做的是草图合并而不是数组去重。所以行数从 202.50 千降到 181.30 千、耗时降了 8ms 只是表象，真正的收益是**内存上界可预测**——数据量再涨一个数量级，这套写法依然稳。

## 阅读清单

你可能错过的一些我们喜欢的读物：

1. [构建 ClickHouse Cloud](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year) —— 你有没有想过，在不到一年的时间里从零做一个 serverless 软件即服务（SaaS）产品需要什么？这篇博客将描述我们如何从头构建 ClickHouse Cloud —— 一个架在世界上最流行的在线分析处理（OLAP）数据库之一之上的托管服务。
2. [激励我们的女性：ClickHouse 社区与公司中的女性先驱](https://clickhouse.com/blog/women-who-inspire-us-the-women-pioneers-in-clickhouse-community-and-company) —— 国际妇女节提供了一个机会，去认可并感谢无数在不同领域塑造世界的职业女性，从高管、创业者到科学家和活动家。这一天让我们得以回顾在性别平等方面取得的进展，以及仍需完成的工作。它同时也是在致敬那些打破壁垒、在各自行业里带来改变的鼓舞人心的女性。
3. [金融科技领导者 Juspay 用 ClickHouse 实时分析每天超过 5000 万笔支付交易](https://clickhouse.com/blog/juspay-analyzes-payment-transactions-in-real-time-with-clickhouse) —— Juspay 是一家印度金融科技公司，使用 ClickHouse 为其端到端支付方案的 A/B 测试与监控、以及实时商户仪表盘提供支撑。它为 Amazon、Google、Vodafone 等客户每天处理超过 5000 万笔交易，选择 ClickHouse 正是因为其处理大数据量的能力。
4. [在 ClickHouse 中处理更新与删除](https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse) —— 作为世界上最快的实时分析数据库，许多 ClickHouse 工作负载涉及大量「写一次、不常修改」的数据（例如 IoT 设备产生的遥测事件，或电商网站产生的用户点击）。这类数据通常是不可变的，但另一些对分析时提供上下文至关重要的数据集（例如按设备或客户 ID 存放信息的查找表）可能需要修改。

在 12 月的纽约 meetup 上，我们很高兴有三场精彩的演讲展示了 ClickHouse 的多样应用。我们忍不住想再分享一次！

1. [应对 Disney+ 的流量尖峰](https://clickhouse.com/blog/nyc-meetup-report-high-speed-content-distribution-analytics-for-streaming-platforms)：了解 Disney+ 如何借助 ClickHouse 应对其内容分发网络上的流量激增，为全球数百万用户保证流畅的流媒体体验。
2. [Rokt 的个性化实时优惠](https://clickhouse.com/blog/nyc-meetup-report-real-time-slicing-and-dicing-reporting-with-clickhouse)：看看 Rokt 如何利用 ClickHouse 支撑其动态、实时的优惠，为客户创造量身定制的体验。
3. [Bloomberg 的实时股市分析](https://clickhouse.com/blog/nyc-meetup-report-large-scale-financial-market-analytics-with-clickhouse)：深入了解 Bloomberg 如何用 ClickHouse 对整个股市做实时分析，从而做出数据驱动的决策并在金融世界中保持领先。

## 即将举行的活动

请在日历上标记以下活动：

**ClickHouse v23.03 发布 Webinar**

**_什么时候？_** 3 月 30 日（周四）@ 太平洋时间上午 9 点 / 中欧时间下午 6 点

**_如何参加？_** 在[这里](https://clickhouse.com/company/events/v23-3-release-webinar)报名。

**ClickHouse Cloud 上手**

**_什么时候？_** 4 月 5 日（周三）@ 太平洋时间上午 8 点

**_如何参加？_** 在[这里](https://clickhouse.com/company/events/clickhouse-onboarding-workshop)报名。

**ClickHouse 曼哈顿春季 Meetup**

**_什么时候？_** 4 月 26 日（周三）@ 美东时间下午 5:30

**_如何参加？_** 在[这里](https://www.meetup.com/clickhouse-new-york-user-group/events/292362015/)报名。

感谢阅读，我们下个月见！

## 总结

- **`uniqState` + `uniqMerge` 是「状态当值传」的范式**：状态函数不只能服务于物化视图，任何需要把「部分聚合结果」跨查询阶段或跨窗口传递的场景都适用，代价是结果有约 0.5% 量级的估算误差（对去重计数通常可接受）。
- **累计去重指标不要用数组硬算**：`groupArrayDistinct` + `groupArrayDistinctArray` 能得到精确答案，但中间数组随用户数线性增长；换成草图后内存上界固定，这正是那 8ms 之外更值钱的部分。
- **`PREWHERE` 多段化是 I/O 优化而非 CPU 优化**：它的收益取决于过滤条件的**选择性顺序**，把区分度最高的条件放在最前面才能剪掉最多 granule。
- **Iceberg v1 支持意味着「数据湖也能直接查」**：不必先导入 MergeTree，就能对湖上文件做 SQL 分析；但 v2 尚未支持，行级更新与删除的表暂时还读不了。
- **相关矩阵适合做探索而非生产报表**：它的成本随列数平方增长，用来在几十列里快速找出可疑的强相关对是合适的，别把它放进常规看板。
- **贡献者数字的读法**：截至 2023 年 3 月累计 PR 贡献者 1441 人、当月活跃 124 人——累计曲线一直在涨，但月度活跃基本在 120–140 区间横盘，这两个数的含义完全不同。
