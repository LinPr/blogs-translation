# Polymarket 如何用 Postgres 与 ClickHouse 扩展数据栈

> 原文标题：How Polymarket scaled their data stack with Postgres and ClickHouse
> 原文链接：https://clickhouse.com/blog/how-polymarket-scales-data-with-postgres-and-clickhouse
> 发布日期：2026-04-17
> 原文作者：ClickHouse

---

## 核心要点

- Polymarket 没有替换 Postgres，而是在旁边加了一层 ClickHouse 专门承接分析负载，形成 Postgres + ClickHouse 的组合
- 排行榜功能从立项到上线约两周，API 现在每秒处理上百次请求，平均延迟约 25 毫秒
- 团队用数周时间搭起新数仓，两三个月内把 ClickHouse 确立为数据仓库并接进生产 API
- 三条摄入路径分别对接：Goldsky 的 ClickHouse sink 接链上交易、ClickPipes 从 S3 同步前端埋点、PostgreSQL 表引擎定时同步链下元数据
- 刷新式物化视图（Refreshable Materialized View）承担排行榜的重算，生产 API 只查预聚合视图
- 把排行榜计算从 Postgres 挪走后，核心交易平台的算力不再和分析查询争抢资源

## 导读

Polymarket 是一个让用户对现实事件结果下注的预测市场，增长很快，按原来的路子把交易数据、内部看板、对外的排行榜全压在 PostgreSQL 上，结果分析查询开始超时，排行榜计算还把交易主库的资源挤得很紧。这篇文章记录了他们的解法：不换掉 Postgres，而是引入 ClickHouse 专门做分析，用三条不同的摄入路径把链上、链下和前端数据汇到一处。落地的关键收益是排行榜功能两周上线、API 平均延迟约 25 毫秒，以及排行榜从「只能给出一个总榜」变成可以按品类和时间维度自由切分。读完能看清「OLTP 不动、分析外挂」这套分工在真实团队里怎么落地。

---

Polymarket 是一个预测市场平台，用户可以对现实世界事件的结果进行交易。随着平台成长，他们的数据需求也在扩张。我们与 Polymarket 高级数据工程师 Max "Primo" Mershon 聊了聊他们如何构建实时数据仓库以获得更快的内部洞察，以及如何把计算开销高昂的分析负载从 PostgreSQL 迁移到 ClickHouse，从而支撑随高速增长而扩展的、面向用户的实时功能。

## Postgres 并不是为了包办一切而造的

和许多高速成长的创业公司一样，Polymarket 一开始很简单。他们用 PostgreSQL 做所有事：

* 交易系统用 Postgres 存核心事务数据。
* 内部看板直接查询生产 Postgres 来出图表和分析。
* 面向用户的统计 API 和其他聚合视图也跑在 Postgres 上。

有一段时间，这套做法运转良好。但随着数据量增长，很明显 Postgres 正在被要求做它并非为此而设计的工作——这是[实时应用超出标准 Postgres 承载能力](https://clickhouse.com/resources/engineering/managed-postgres-for-ai-and-real-time-apps)时常见的挑战。

Polymarket 团队用 Hex 看板做内部分析，查询直接打到 Postgres。随着数据库里堆积了越来越多的交易数据，这些分析查询开始超时，或者耗时过长。

> 「我知道 ClickHouse 很快，这些聚合我们能在毫秒级跑完，而在 Postgres 上它真的会超时。」——Max "Primo" Mershon，Polymarket 高级数据工程师

影响还蔓延到了 Polymarket 应用中面向用户的功能。[Polymarket 排行榜](https://polymarket.com/leaderboard)让任何人都能看到交易者之间的对比，展示他们的交易量和盈亏。这些聚合统计是在 Postgres 内部按计划任务算出来的。

从 Postgres 里读出预先算好的聚合结果并不是问题；问题在于**计算**排行榜本身很贵，会消耗 Postgres 集群的大量资源。这种资源争抢威胁到了其他负载的稳定性，包括关键的事务流。由于资源本来就紧张，想加更多功能和更细的粒度（比如按品类拆分的排行榜，如体育、政治）根本做不到——那只会让问题更糟。

Polymarket 想解决两个挑战：

1. 让内部的分析负载更快，并能处理更大的数据量
2. 支撑更细粒度的、面向用户的分析功能，同时不影响事务型负载

## 设计解法

目标不是替换 Postgres，而是用一个专为分析负载设计的系统去补充它。最终形态会是 Postgres +（某个东西），两者协同工作。

团队有清晰的要求：

* 能承载不断增长的链上和链下数据，并留有扩展空间。
* 能以低延迟执行重量级聚合查询。
* 运维面要足够小，精简的团队也能维护。
* 要能快速见效——Polymarket 的节奏很快。

Polymarket 评估了 ClickHouse 以及其他几个团队在过往工作中熟悉的数据平台。他们意识到在 ClickHouse 上可以很快跑起来，而且它满足他们的规模与性能要求。

ClickHouse 在「见效时间」上有明显优势。Max 之前有 ClickHouse 的使用经验，知道它能满足他们的规模和性能要求。ClickHouse 在加密领域也并非陌生面孔：他们用来做区块链数据的合作伙伴 Goldsky 就[在用 ClickHouse](https://clickhouse.com/blog/clickhouse-redpanda-architecture-with-goldsky)，并[为其数据流提供原生集成](https://docs.goldsky.com/mirror/sinks/clickhouse)。

> 「我用过好几个数据平台，这些我们都评估过。我们最终落在 ClickHouse，是因为能非常快地开始。它快，而且价格可承受。」——Max "Primo" Mershon，Polymarket 高级数据工程师

## 构建数据仓库

Polymarket 用 Hex 做看板和数据探索。当这些看板跑在 Postgres 上时，深度分析很困难，因为查询经常跑得很慢或直接超时。

Polymarket 在仅仅几周内就成功在 ClickHouse 上实现了全新的数据仓库：集成数据源、迁移查询、更新看板。

> 「在几个月的时间里，我们把 ClickHouse 确立为数据仓库，并把它接进了生产 API。」——Max "Primo" Mershon，Polymarket 高级数据工程师

这个数仓摄入三类主要数据。

**链上交易数据**
Polymarket 依赖 Goldsky 来索引区块链数据。Goldsky 提供 ClickHouse sink，因此交易和其他链上事件可以直接流式写入 ClickHouse 表。这给 Polymarket 带来了高吞吐、以追加为主的数据集，而这正是 ClickHouse 最擅长的形态。

**Web 和产品分析数据**
前端和产品分析数据以文件形式落到 S3。Polymarket 没有自己写加载器，而是用 ClickPipes 把这些文件同步进 ClickHouse。这让摄入保持简单，同时让全部点击流数据都能用于分析。

**链下元数据**
用户资料、市场元数据和其他链下数据仍然走 Postgres。他们用 [ClickHouse 原生的 PostgreSQL 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/postgresql)按计划把这些数据同步到 ClickHouse。该引擎让 ClickHouse 能把查询下推到 Postgres 并读取结果，然后再转换、加载进原生的 ClickHouse MergeTree 表用于分析。

这就给了他们一个统一的数仓：流式的链上数据、批式的链下元数据、Web 分析数据，全都可以放在一起查询。

数据团队的 Hex 看板被改为指向 ClickHouse 而非 Postgres，差别立刻显现。不再有超时。他们可以按需要的任意粒度查询。那些以前在 Postgres 上超时的查询，现在毫秒级完成。

## 从内部分析到面向用户的功能

数仓运行顺畅之后，Polymarket 看到了另一个机会：那个拖慢生产 Postgres 集群的、昂贵的排行榜计算。

> 「排行榜是聚合数据。我们以前在 Postgres 里跑这些流程，计算开销相当大……而这正是 ClickHouse 大展身手的地方。」——Max "Primo" Mershon，Polymarket 高级数据工程师

在新架构里，排行榜被建模为 ClickHouse 内部的聚合数据。

* 原始交易和相关事件从 Goldsky 流入 ClickHouse。
* 刷新式物化视图按固定计划把这些事件汇总进一张排行榜表。
* 物化视图承担了重活，因此生产 API 只需命中预聚合好的视图。

由于这些聚合如此高效，它们可以精细到几乎无限的程度。以前排行榜只有单一视图，交易在所有品类上被合并统计。现在排行榜可以按新的品类和时间维度筛选。

![Polymarket 排行榜截图](https://clickhouse.com/uploads/polymarket_leaderboard_screenshot_b2eb78a3a4.png)

Polymarket 的 API（用 Go 编写，使用 ClickHouse Go client）查询的是包在排行榜表之上的视图。这些视图让他们能加入动态参数，于是用户可以随时按品类、时间段或其他维度筛选。

排行榜功能从想法到上线大约花了两周。该 [API](https://docs.polymarket.com/api-reference/core/get-trader-leaderboard-rankings) 现在每秒处理上百次请求，平均延迟约 25 毫秒。

> 💡 **译注**：这里能两周上线的关键不在 SQL 写得多快，而在**聚合被搬到了写入侧**。刷新式物化视图按计划把原始事件滚动汇总成一张结果表，API 读的时候只是一次点查或小范围扫描，所以延迟能稳定在 25 毫秒量级，与底层原始表涨到多大无关。代价是排行榜会有「刷新周期」这一层延迟——它给出的是最近一次刷新的结果，而不是逐笔实时更新的数字。选型时要先确认业务能不能接受这个时间差。

## 影响与收益

把分析负载迁到 ClickHouse 带来三项主要收益：

**更高的粒度**：ClickHouse 的效率意味着他们可以构建按品类拆分的排行榜（体育、政治、盈亏、交易量），而不会压垮 Postgres；同时也让内部团队能执行更大、更复杂的分析，不再遇到查询超时。

**承接未来的规模**：ClickHouse 让 Polymarket 团队可以继续快速扩展，这在平台已成为一种社会现象时尤为重要。产出的 API 性能足以不仅供 Polymarket 前端使用，也能供构建交易机器人和分析工具的第三方开发者使用。

**减轻 Postgres 负载**：把排行榜计算从 Postgres 移走后，他们为核心交易平台腾出了算力。分析与交易之间不再争抢资源。

## 接下来

Polymarket 正在快速成长，每个用户产生的数据和发起的请求都比以往更多。Polymarket 应用中的新功能和[公开 API](https://docs.polymarket.com/api-reference/core/get-trader-leaderboard-rankings) 持续改变着 Polymarket 使用数据的方式。随着即将进入美国市场，增长节奏还会进一步加快。ClickHouse 将支撑 Polymarket 的数据战略，以承接规模、降低延迟并把成本控制住。

## 总结

- **不要用分析负载去挤压交易库**：Polymarket 最初的痛不是 Postgres「性能差」，而是同一套实例同时承担事务写入和高开销聚合，资源争抢威胁到核心交易流。
- **正确的姿势是相加而不是替换**：链下元数据、用户资料等仍留在 Postgres，ClickHouse 只接管聚合与分析，用 PostgreSQL 表引擎和 ClickPipes 把两侧连起来。
- **摄入路径要按数据形态分开**：流式链上事件走 Goldsky 的 ClickHouse sink，批量埋点文件走 ClickPipes，低频变更的元数据走定时同步——三种节奏对应三种管道。
- **面向用户的低延迟靠预聚合**：刷新式物化视图把重算放在后台，API 只读结果表，因此延迟不随原始数据量增长而恶化，但会引入刷新周期的时间差。
- **收益要分开算**：排行榜两周上线、API 上百 QPS / 约 25 毫秒是功能侧收益；把计算移出 Postgres、为核心交易腾出算力是稳定性收益，两者都成立才值得做这次迁移。
- **容易忽略的边界**：把聚合下沉之后，排行榜的「口径」就固化在物化视图里了，改统计定义意味着重建视图，这部分变更成本要提前想到。

一句话概括：Polymarket 真正迁移的不是数据，而是**计算发生的位置**。
