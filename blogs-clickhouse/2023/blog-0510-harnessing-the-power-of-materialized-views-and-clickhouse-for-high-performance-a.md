# 用物化视图与 ClickHouse 支撑 Inigo 的高性能分析

> 原文标题：Harnessing the Power of Materialized Views and ClickHouse for High-Performance Analytics at Inigo
> 原文链接：https://clickhouse.com/blog/harnessing-the-power-of-materialized-views-and-clickhouse-for-high-performance-analytics-at-inigo
> 发布日期：2023-06-22
> 原文作者：Ruslan Scherbin, Senior Software Engineer, Inigo

---

## 核心要点

- Inigo 在 ClickHouse 里给几乎每个服务建一张表，部分表已达十亿行；开发环境 4 vCPU / 32GB，生产环境 16 vCPU / 128GB。
- 选型路上淘汰了 Snowflake（处理实时客户数据时成本击穿产品单位经济模型，且没有本地模拟器做单测）和 PostgreSQL（约 10 万行可用，10 万–100 万行区间索引失控、集群成本不成立）。
- 所有原始表都有 `observed_at` 列，用 `toStartOfInterval(observed_at, INTERVAL 1 minute)` 切桶，同时维护 1 分钟、6 分钟、40 分钟、3 小时等不同粒度的物化视图。
- 读写分工：常规查询打物化视图（数千行聚合结果），只有按 `trace_id` 这类唯一字段过滤时才回退到原始数据（数十亿行）。
- `-State` / `-Merge` 组合器让 p95/p99 分位数可以「先存中间状态、再合并」：`quantilesState(0.95, 0.99)(server_process_time)` 写入 `AggregatingMergeTree`，查询时用 `quantileMerge(0.99)(...)`。
- 直接收益是体积差：同一份数据原始表只保留一周，物化视图能装下一个月的量，数据库负载更低、整个应用更快。

## 导读

这篇来自 Inigo 的客座文章回答一个问题：一个每天处理数十亿次 GraphQL API 请求的产品，怎么在硬件预算内做出实时分析面板。作者按真实决策顺序复盘——先试 SQLite、Snowflake、PostgreSQL 并说明各自为什么出局，再解释为什么最后落在 ClickHouse + 物化视图，随后贴出完整的 `MergeTree` + `AggregatingMergeTree` 建表与查询示例，最后给出体积与延迟上的实测收益。读完你能拿到一套可以直接照抄的「原始表 + 多粒度物化视图 + State/Merge 分位数」建模范式。

---

In this guest blog post, Ruslan Shcherbin, Senior Software Engineer from [Inigo](https://inigo.io/), shares his experience of exploring various database alternatives and eventually choosing ClickHouse paired with Materialized Views to handle their high-performance analytics needs.

Inigo 是一家 GraphQL API 管理领域的先行公司，专注于大规模场景下的全面安全与治理。他们的平台让 API 团队和平台团队能够完全控制、管理并保护 GraphQL 部署：即时可见性、安全、访问控制、合规与持续交付。除安全能力之外，Inigo 还提供关键的开发者体验改进与工作流效率提升，最终帮助企业加速 GraphQL API 开发、降低成本、改善终端用户体验。

## 概览

在 Inigo，我们要找一个能承载海量原始分析数据的数据库方案。在考察了 SQLite、Snowflake、PostgreSQL 等各种替代品之后，我们决定在一台相对较慢的机器上[用 ClickHouse 试验物化视图（Materialized View）](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)。本文分享我们加载数十亿行数据并做测量之后得到的结论。

在 Inigo，我们处理并分析数十亿次 GraphQL API 请求。实时流入的 API 数据让我们可以在高基数数据上生成聚合视图、产生告警，并基于海量数据搭建面板。

![ClickHouse_Inigo__3_analytics.png](https://clickhouse.com/uploads/Click_House_Inigo_3_analytics_7417851102.png)

## 大规模分析的数据库备选方案

在选定 ClickHouse 之前，我们试过好几个其他数据库：

1. Snowflake —— 对我们的需求来说太慢、太贵。它在处理内部数据时表现不错，但在产品里实时处理客户数据时会变得相当昂贵，直接损害产品的单位经济模型。缺少本地 Snowflake 模拟器又让开发更复杂，因为无法针对数据库跑持续性的单元测试。此外它的用户界面也不符合我们使用数据库的习惯：Snowflake 的 UI 面板更偏向单表查询，而每个服务都有自己的独立表，我们不得不在 UI 里获取并硬编码表名，这导致无法在界面里用一条查询取到所有表的数据。
2. PostgreSQL —— 优秀的 OLTP 数据库，但不适合大规模分析负载。我们能让它在约 10 万行数据上正常工作，但超过这个量级索引就开始失控膨胀，运行 PostgreSQL 集群的成本也不再合理。一到 10 万–100 万行的区间，性能就明显下降。不过我们也承认这个对比未必公平，毕竟 PostgreSQL 的 OLTP 本性并不适合这类场景。

## 为什么选 ClickHouse？

我们最终落在 ClickHouse，原因有几条。ClickHouse 是列式数据库，专为处理高数据量并提供快速查询而设计。ClickHouse 的物化视图允许对数据集做预聚合，能显著提升分析查询的性能。更进一步，ClickHouse 能在新数据写入时自动管理和更新物化视图，这让维护流程大大简化——对于想要一个高效且强大分析数据库的团队来说，这是很有吸引力的特性。

ClickHouse 的开源属性，以及能把它当作一个简单二进制或 docker 容器跑在笔记本上，是决定性的吸引力。本地测试的便利加上可扩展性，让我们确信 ClickHouse 就是符合需求的理想选择。

## Inigo 的 ClickHouse 部署

我们当前的 ClickHouse 部署是单个数据库，几乎每个 Inigo 服务都有自己的表，其中一些表包含数十亿行数据。开发环境跑在 4 vCPU、32GB 内存上，生产环境跑在 16 vCPU、128GB 内存上。

搭建 ClickHouse 并不轻松：要理解每种索引、分片与物化视图之间的细微差别，需要投入相当多的精力。但最终我们得到了一个系统，无论从硬件成本还是工程开发时间看，都能以可扩展的方式加载并查询海量分析数据。

![ClickHouse_Inigo__2_diagram.png](https://clickhouse.com/uploads/Click_House_Inigo_2_diagram_4ad6a8f342.png)

## ClickHouse 中的物化视图

考虑到有些原始表有数十亿行，我们尽量少用 join。代替方案是把数据整合进若干物化视图，每个视图把数据按不同的时间窗口分桶。结果是大多数时候我们查询的是数千行聚合数据，而不是数百万行原始数据，从而获得更快的实时过滤。

### 在 ClickHouse 中创建物化视图

我们的原始表都包含一个时间戳列 `observed_at`。

然后我们把数据行按指定间隔聚合到物化表里。举例来说，如果间隔是 1 分钟，我们用 [`toStartOfInterval(observed_at, INTERVAL 1 minute)`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#tostartofintervaltime_or_data-interval-x-unit--time_zone) 把数据聚合到 1 分钟区间。物化视图里的每一行包含若干原始数据值，都对应 `observed_at` 所属的那一分钟。

通过建立不同间隔的物化视图，比如 6 分钟、40 分钟和 3 小时，我们可以进一步提升查询性能，让跨不同时间范围的数据分析更高效。

我们从物化视图里排除了所有包含唯一数据的列，例如 `trace_id`。需要按 `trace_id` 过滤时，我们查原始数据。值得一提的是，在 ClickHouse 里查原始数据也相当快，因为 ClickHouse 能借助各列上合适的索引实时高效地筛过大量行。

### 在 ClickHouse 中分组

在我们的分析里，主要用 `GROUP BY` 查询取数据。标准查询与物化视图查询使用同一套 SQL 语法，但在计数方式上有一点小改动：物化视图查询不用 `count()` 计数，而是用 `sum(calls)`，配合派生列 `calls`。`calls` 列是在物化视图定义里用 `count()` 并起别名 `calls` 生成的。这一改动让我们能从物化视图上聚合出行数，查询更高效、性能更好。

### 理解 ClickHouse 中的 State 与 Merge 后缀

在 ClickHouse 中，`-State` 和 `-Merge` 后缀与聚合函数配合使用，用来处理中间聚合状态并高效合并它们。在分布式数据库场景下，或需要合并来自多个来源的聚合结果时，这两个后缀尤其有用。

State 后缀：带 State 后缀的聚合函数返回的是中间聚合状态，而不是最终结果。这些中间状态以紧凑的二进制格式存储，代表正在进行的聚合。

例如，若要计算 `server_process_time` 列的第 95 百分位（0.95）和第 99 百分位（0.99），可以用 `quantilesState(value)` 函数。该函数返回分位数计算的中间状态，我们可以把它存到单独的表中，或与其他中间状态合并。我们在物化视图里使用这些 state 函数，并把输出存进汇总表。

Merge 后缀：带 Merge 后缀的聚合函数接收由对应 State 函数产生的中间聚合状态，合并后得出最终聚合结果。当我们有多个中间状态需要合成一个聚合结果时，这就很有用。

举例来说，要得到 `server_process_time` 聚合后的第 99 百分位，我们会用 `quantileMerge(0.99)(quantiles_server_process_time)`，其中 `quantiles_server_process_time` 是物化视图里 `quantilesState` 函数产生的中间状态。完整示例如下：

```
--- receiving table for the inserts
CREATE TABLE query_data
(
`observed_at` DateTime64(3),
`sidecar_process_time` Float64,
`server_process_time` Float64
)
ENGINE=MergeTree()
ORDER BY (observed_at);


CREATE MATERIALIZED VIEW query_data_mv
ENGINE = AggregatingMergeTree()
ORDER BY (observed_at)
AS SELECT
toDateTime64(toStartOfInterval(observed_at, INTERVAL 1 MINUTE), 3) as observed_at,
quantilesState(0.95, 0.99)(sidecar_process_time) as quantiles_sidecar_process_time,
quantilesState(0.95, 0.99)(server_process_time) as quantiles_server_process_time
FROM query_data
GROUP BY observed_at;

INSERT INTO query_data (observed_at, sidecar_process_time, server_process_time) VALUES (toDateTime('2023-06-15 19:09:01'), 0, 0), (toDateTime('2023-06-15 19:09:09'), 100, 1000) (toDateTime('2023-06-15 19:19:01'), 0, 0), (toDateTime('2023-06-15 19:19:09'), 100, 1000);

--we query the materialized views underlying table with merge functions
SELECT
observed_at,
quantileMerge(0.95)(quantiles_sidecar_process_time) as p95_sidecar_process_time,
quantileMerge(0.99)(quantiles_sidecar_process_time) as p99_sidecar_process_time,
quantileMerge(0.95)(quantiles_server_process_time) as p95_server_process_time,
quantileMerge(0.99)(quantiles_server_process_time) as p99_server_process_time
FROM query_data_mv
GROUP BY observed_at;
```

我们仍在重建大型物化视图的过程中，但相信这条路是可行的。

> 💡 **译注**：为什么这里必须用 `AggregatingMergeTree` + `-State`/`-Merge`，而不能像普通 MV 那样只存 `count()` 的结果？因为 ClickHouse 的物化视图并不是「每次查询时重算」的视图，它只在数据块插入时执行一次 `SELECT ... GROUP BY`，把结果当作普通行写进目标表；之后的后台 merge 只会合并已经落盘的行，没有能力回到原始数据重算。分位数这类聚合本身不可「先算成标量再合并」（把两个 p99 平均起来不是 p99），所以必须把中间状态原样存下来，由 `quantileMerge` 在查询时完成最后一步合并。同理，`count()` 的结果之所以能用 `sum(calls)` 代替，也是因为计数这类代数聚合满足可合并性。

## 使用 ClickHouse 与物化视图的收益

1. 我们应用里几乎所有地方都使用物化视图查询，唯一例外是一张原始数据表，以及任何需要按唯一字段过滤的查询。
2. 需要时切回原始数据很直接。我们在查询中复用同一批 SQL 文件，只为物化视图做小幅修改。
3. 数据体积差别显著。举例来说，原始数据只覆盖最近一周，而物化视图能容纳一个月的数据：
![Results1.png](https://clickhouse.com/uploads/Results1_9d8bf85802.png)
4. 数据库负载更低，整个应用运行更快，原因是 MV 表更小。
5. 迁移不仅可以写成 SQL 文件，也可以写成 Go 代码，这对我们更方便，因为我们经常同时迁移多张表。详细示例见[这里](https://pastila.nl/?01bf5e0e/66b1c33a692b7390381d15ab61b9e202)。
6. ClickHouse 的强类型让我们的迁移逻辑简化——历史上这些逻辑要为 NoSQL 方案中更弱的类型保证做妥协。
7. 独立的集成测试跑得快，让测试驱动开发（TDD）更顺手。

到目前为止，无论是单机实例还是集群环境，我们都没有在使用物化视图时遇到问题。

## 使用 ClickHouse 与物化视图的性能结果

1. 数据库现在比我们的 Golang 代码还快，这让我们可以使用连接池，并提升 UI 的响应速度。
2. 对查询速度有了信心之后，我们能判断出问题不在数据库，而在其他地方，例如 tracing 扩展。

## 使用 ClickHouse Cloud

这套方案的可扩展性取决于多种因素，其中最重要的一项是伸缩架构的搭建方式。ClickHouse 提供的云服务规格为 720 GiB 内存、180 vCPU、10 TB 数据，说明它有能力承载可观的工作负载。我们已经能轻松扩展到 10 亿行，而且这个数字还在增长。

展望未来，我们对 ClickHouse Cloud 很期待。虽然我们在这项服务上线之前就开始使用 ClickHouse，并花了大量时间配置和管理分片与磁盘，但我们预计会把一部分自托管负载迁到云上。

## 结论

对大规模分析需求而言，ClickHouse 是极佳的选择。尽管它有某些复杂性，例如不支持事务，但这些被它的收益大幅盖过。速度、处理海量数据的能力，以及物化视图这类特性，让 ClickHouse 成为一件健壮的分析工具。总体而言，ClickHouse 配合物化视图已被证明是一套令人印象深刻的方案。我们强烈推荐给正在寻找高性能分析方案的组织。

## 延伸阅读

访问：https://inigo.io/

## 总结

- **建模范式可以照抄**：原始表保留全字段与 `observed_at`，物化视图按 1 分钟 / 6 分钟 / 40 分钟 / 3 小时等多粒度预聚合，查询默认打 MV，只有按 `trace_id` 之类唯一字段过滤时才回退原始表。
- **分位数要存状态而不是存结果**：`quantilesState` 写入 `AggregatingMergeTree`、`quantileMerge` 读出，这是让 p95/p99 在 MV 上仍然正确的前提。
- **留一手原始数据**：作者明确说原始表只保留一周、MV 保留一个月，说明「细粒度短保留 + 粗粒度长保留」是这套方案的成本控制手段，落地时要先想清楚两者的保留期。
- **选型的真正分水岭是成本模型与可测试性**：Snowflake 出局不只是慢，而是实时客户数据下的单位经济模型崩了、又没有本地模拟器做持续单测；PostgreSQL 出局则发生在 10 万–100 万行区间。
- **别忽略 join**：作者在有数十亿行原始表的前提下「尽量少用 join」，把整合工作前移到物化视图；这与 ClickHouse 的 join 内存模型直接相关，不是风格偏好。
- 一句话概括：ClickHouse 的价值不在单条查询多快，而在于「用物化视图把数据变小，然后所有查询都变快」这件事能低成本地持续维护。
