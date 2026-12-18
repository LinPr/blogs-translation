# ClickHouse 取代 Postgres，为 Common Room 客户门户提供实时分析

> 原文标题：ClickHouse replaces Postgres to power real-time analytics in Common Room customer portal
> 原文链接：https://clickhouse.com/blog/clickhouse-replaces-postgres-to-power-real-time-analytics-in-common-room-customer-portal
> 发布日期：2026-04-17
> 原文作者：ClickHouse

---

## 核心要点

- Common Room 2020 年成立，把产品、网站、CRM、LinkedIn、X、Slack、GitHub、Reddit、YouTube 等来源的数据聚合成「member object」，让 GTM 团队看到跨渠道的统一客户视图。
- 真实负载是 1000 万条成员记录、每条 100 个字段，也就是**约 10 亿行**；其中**每天有 25% 的记录会被更新**——这是「只读、追加写」型分析数据库最不擅长的地方。
- 原来的架构用 Postgres 一个库同时承担事务与分析，数据集变大后，驱动 UI 的交互式分析查询（多维过滤、搜索）不再合适。
- 落到 ClickHouse Cloud 后，用 `ReplacingMergeTree` 承接更新（23.12 的 `<FINAL>` 修饰符带来明显提速），用 `VersionCollapsingMergeTree` 的 +1/-1 标记处理删除，否则每天的新增变更会让表体积涨 25%。
- 对「允许一点延迟」的场景用可刷新物化视图提供可快速查询的数据版本，并为此优化 JOIN 顺序；PostgreSQL 仍担点查、Kafka 仍做批量转换，ClickHouse 承接了大部分由客户实时发起的查询。

## 导读

这是一篇客户案例：一个把销售信号聚合成客户情报的平台，怎么把「一个 Postgres 包打天下」的架构拆成事务归 Postgres、分析归 ClickHouse。值得读的不是「迁移成功」这个结论，而是它暴露出的两个反直觉的工程约束——数据每天有 25% 被更新，以及删除操作必须显式建模，这两点直接决定了表引擎选型。文中给出的组合（`ReplacingMergeTree` + `<FINAL>`、`VersionCollapsingMergeTree` 的 +1/-1、可刷新物化视图）是一套在「几乎全量更新」的数据集上仍然能用列存做实时查询的实用配方。读完你还能看到迁移的边界：他们没有把 Postgres 和 Kafka 全部换掉，而是按查询类型重新分工。

（原文此处嵌入一段 ClickHouse meetup 演讲录像：[视频](https://clickhouse.com/videos/commonroom-clickhouse)）

---

[Common Room](https://www.commonroom.io/) 成立于 2020 年，是一个 AI 驱动的客户情报平台，帮助组织端到端地智能化运营 GTM（go-to-market）。数字信号捕获、统一身份与账户情报、AI 与自动化被整合进同一个平台，让 GTM 团队能在正确的时间、带着正确的上下文触达正确的人。创始软件工程师之一 Kirill Sapchuk 在[最近一场 ClickHouse meetup](https://clickhouse.com/videos/commonroom-clickhouse) 上介绍了 Common Room，并分享了他们在数据管理上的历程。

![Common Room 平台示意](https://clickhouse.com/uploads/common_room_img1_7927389f93.png)

Common Room 从许多不同来源聚合数据——包括产品、网站、CRM、LinkedIn、X、Slack、GitHub、Reddit、YouTube 等等——并把跨渠道的活动关联到真实的人和真实的账户上。这让 GTM 团队能在整个数字生态里获得统一的客户视图：*「在 Common Room 之前，人们会先建一张表格，然后从 Twitter 或 Slack 这类来源手工抠数据，再痛苦地把它们拼起来、解析出来。这往好里说也是个笨重的流程，」* Kirill 说。他和 Common Room 团队的其他成员想改变组织与人建立连接的方式。

## Postgres 支撑实时分析负载时遇到的问题

最初的重点是把不同来源的数据拉进来，拼成一个统一的客户视图：*「每个人由所谓的『member object』表示，它把来自所有相关数据源的信息、以及其他重要数据都汇总在一起。他是谁？属于哪个细分？之前在哪些公司？等等，」* Kirill 解释道。接着，团队让用户可以用一整套丰富的多面筛选条件搜索联系人及其所属组织，并基于这些条件设置主动通知与工作流的规则。

这种交互式、数据驱动的体验需要一个强大的分析型数据库，才能快速高效地执行这些操作。最初的架构依赖 Postgres 作为唯一的数据存储，同时存放事务型和分析型数据集；但 Common Room 团队发现，随着数据集增长，PostgreSQL 已经不再是[支撑其用户界面的那些分析查询](https://clickhouse.com/resources/engineering/how-to-choose-a-database-for-real-time-analytics-in-2026)的合适选择。公司开始[寻找替代方案](https://clickhouse.com/resources/engineering/managed-postgres-for-ai-and-real-time-apps)。

![Common Room 原始架构中 Postgres 同时承担事务与分析](https://clickhouse.com/uploads/common_room_img2_762bea1427.png)

## 引入 ClickHouse Cloud

吸引 Common Room 的是活跃的 ClickHouse 社区，以及一个开箱即用、可以直接拿来测试的云版本。他们开始用 ClickHouse 验证自己的场景，具体来说是支撑 1000 万条成员记录、每条 100 个字段。*「我们有 10 亿行要存，」* Kirill 说。

传统分析型数据库是为不可变、只追加的数据优化的，而 Common Room 的首要诉求是能承受频繁更新——**每天有 25% 的记录被更新**。ClickHouse 提供了为此专门设计的表引擎，可以在处理带更新的数据的同时，不牺牲分析查询的性能。Common Room 采用 `ReplacingMergeTree` 表引擎来承接更新，并注意到 23.12 版本引入 `<FINAL>` 修饰符后性能有相当明显的提升。团队还针对更复杂的场景（比如处理删除）采用了 `VersionCollapsingMergeTree` 表引擎——如果没有它，如此高比例的变更会导致表体积每天增长 25%；借助 +1/-1 的标记，可以把旧行标记为删除和替换。

Common Room 还实现了可刷新物化视图（refreshable materialized view），为那些「可以接受一点延迟」的场景提供可快速查询的数据版本。要有效使用这些视图，团队还必须优化 JOIN 操作的顺序。虽然 Common Room 仍用 PostgreSQL 做点查（point query）、仍用 Kafka 做批量数据转换，但 ClickHouse 现在承接了大部分实时的、由客户发起的查询——扮演一个快速搜索引擎的角色。

![迁移后的分工：Postgres 点查、Kafka 转换、ClickHouse 承载实时分析查询](https://clickhouse.com/uploads/common_room_img3_23f04368d0.png)

> 💡 **译注**：为什么这里非要用两个「合并树」引擎，而不能像 Postgres 那样直接 `UPDATE`？因为 ClickHouse 的列存是围绕「一次写入、按 part 不可变」设计的：更新不会原地改字节，而是写入一条新版本行，由后台 merge 去重。于是「更新」的语义被下沉到查询期——`ReplacingMergeTree` 靠排序键 + 版本列挑出最新一条，不加 `<FINAL>` 时可能同时读到新旧两份，加了 `<FINAL>` 才在查询期做归并（23.12 的优化正是让这个归并便宜很多）。删除则更麻烦：默认没有「墓碑」概念，所以要用 `VersionCollapsingMergeTree` 的 +1/-1 成对行来表达「这一行作废了」，否则被删的行会永远留在 part 里，表只增不减。换句话说，这两个引擎不是「ClickHouse 也有 UPDATE」，而是把可变数据的成本显式挪到了写放大与查询归并上——在 25%/天的更新率下，这个取舍必须提前算清楚。

ClickHouse 已被证明是 Common Room 技术栈中极有价值的一环，让他们能在最新与历史数据之上高效执行复杂的分析查询，而不牺牲性能。[观看视频](https://clickhouse.com/videos/commonroom-clickhouse)了解更多。

## 总结

- **分工比替换更重要。** Common Room 没有把 Postgres 和 Kafka 一起换掉：点查留给 PostgreSQL，批量转换留给 Kafka，实时、客户发起、需要扫大量行的分析查询交给 ClickHouse。按查询形态切分，比「找一个能全干的数据库」更现实。
- **更新率决定表引擎。** 每天 25% 的记录被更新，意味着「不可变追加写」的默认假设直接失效；`ReplacingMergeTree` 承担版本归并，`<FINAL>` 决定归并发生在查询期还是被优化掉。
- **删除必须显式建模。** 没有 `VersionCollapsingMergeTree` 的 +1/-1 标记，被删的行会一直留在 part 里，表每天涨 25%——这是列存与行存在删除语义上最容易被忽略的差异。
- **延迟可以换速度。** 可刷新物化视图把「可接受一点延迟」的查询前置成物化结果，代价是要重新设计 JOIN 顺序；这是 ClickHouse 里最常见的读写权衡手段之一。
- **规模数字值得记住。** 1000 万成员 × 100 字段 ≈ 10 亿行，是这个案例的基线；它说明中等规模的分析负载也可能撑爆单库双用的 Postgres，不必等到百亿行。
