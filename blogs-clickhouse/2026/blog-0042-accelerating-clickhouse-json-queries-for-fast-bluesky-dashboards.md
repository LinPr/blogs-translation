# 为更快的 Bluesky 洞察加速 ClickHouse 的 JSON 查询

> 原文标题：Accelerating ClickHouse queries on JSON data for faster Bluesky insights
> 原文链接：https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards
> 发布日期：2026-04-17

---

## 核心要点

- 在 4+ 十亿条 Bluesky JSON 文档（1.61 TiB 未压缩数据）上，三个典型实时仪表盘查询从 **44 秒 / 56 秒 / 37 秒** 分别降到 **6 ms / 7 ms / 3 ms**，提速 7,300× 到 12,300×。
- 内存占用同步坍塌：775 MiB → 186 KiB、1 GiB → 16 MiB、45 GiB → 45 KiB，降幅 98.4% 到 99.99%。
- 关键不是更快的硬件，而是**让查询的输入表永远小而稳定**：增量物化视图（incremental materialized view）实时预聚合，刷新式物化视图（refreshable materialized view）只维护 top N。
- 数据仍在以每月约 **15 亿**条、每天约 **5000 万**条的速度增长，但上面三个数字不随基表增长而变。
- 第三个场景还要解决两个 JSON 特有的麻烦：repost 事件只带 CID 不带正文，且 join 时查询规划器**不会**把左表过滤条件下推到右表——手动改写后从 295 秒降到 3.68 秒。
- 一台 **59 核 / 236 GiB** 的单节点就能跑出这些数字（未启用 parallel replicas），无需为仪表盘单独扩集群。

## 导读

实时仪表盘的体验阈值是 100 ms，而把 40 亿条 JSON 文档全扫一遍要几十秒——这中间的差距不能靠堆硬件填。这篇文章用三个真实仪表盘把「怎么填」拆成了可复用的套路：增量物化视图负责新鲜度，刷新式物化视图负责体积上限，内存字典负责查询时的元数据补全。读完之后你能拿到每一条 DDL、每一步的耗时与内存账单，以及那个最容易被忽略的坑：join 的谓词下推得自己写。

---

## 为什么实时仪表盘的速度很重要

要让实时分析应用（比如仪表盘）感觉**敏捷**，响应时间应当符合这些人眼可感知的性能准则——来源包括 [Jakob Nielsen](https://www.nngroup.com/articles/response-times-3-important-limits/)、[心理计时学（mental chronometry）研究](https://en.wikipedia.org/wiki/Mental_chronometry)，以及 [Jakob Nielsen](https://www.nngroup.com/articles/website-response-times/) 与 [Steve Henty](https://slhenty.medium.com/ui-response-times-acec744f3157) 的进一步分析：

- **<100ms（瞬时）** —— 感觉是即时的，适合过滤或快速刷新。
- **100ms - 500ms（很快）** —— 流畅，适合图表、标签页切换或摘要。
- **500ms - 1s（可感知的延迟）** —— 用户会注意到等待。复杂查询尚可接受。
- **1s - 2s（慢但还能忍）** —— 感觉迟钝。要用加载指示器。
- **>2s（太慢了）** —— 感觉无响应。用户会失去注意力。

要在规模化场景下——尤其是面对数十亿 JSON 文档时——做到亚 500 ms 甚至亚 100 ms 的查询，没有一个对的[实时分析数据库](https://clickhouse.com/resources/engineering/how-to-choose-a-database-for-real-time-analytics-in-2026)是很难的。大多数系统会随着数据集变大而变慢，结果是仪表盘迟钝、用户烦躁。

这篇文章通过三个典型的实时仪表盘场景，展示经过验证的查询加速技巧。这三个场景里所有仪表盘查询在逻辑上都要处理 **40 亿+ 条 Bluesky JSON 文档（1.6 TiB 数据）**，全部跑在**一台普通规格的机器**上，却能：

① 实现**有保证的瞬时（<100ms）ClickHouse 响应时间**。
② **无论再存进多少个十亿文档**，都能保持这个速度。
③ 始终跑在最新数据上，或只有极小延迟。
④ 只消耗极少的 CPU 与内存，占用从 KB 级到低 MB 级。

下面的表格预览了我们将要达到的优化效果——它说明 ClickHouse 如何在任意规模下、即便面对数十亿 JSON 文档，也能维持实时仪表盘性能。

|  | ① 响应时间 | ② 数据增长后仍保速 | ③ 跑在最新数据上 | ④ CPU 与内存开销最小化 |
|---|---|---|---|---|
| **仪表盘 1：追踪 Bluesky 活动趋势** | | | | |
| 优化后的查询 | **6 ms** | ✅ | ✅ | ✅ |
| **仪表盘 2：给最热门的 Bluesky 事件排名** | | | | |
| 优化后的查询 | **7 ms** | ✅ | ✅ | ✅ |
| **仪表盘 3：找出被转发最多的 Bluesky 帖子** | | | | |
| 优化后的查询 | **3 ms** | ✅ | 5s 延迟 | ✅ |

在深入优化细节之前，我们先介绍 Bluesky 数据集和硬件。然后通过三个选定的实时仪表盘场景，具体演示如何实现——并且维持——任意规模下的瞬时（<100ms）查询性能。

> **只想看结论？直接跳到关键要点！**
> 如果你只想要最终结果和优化洞察，可以跳到
> [任务完成：持续保持 <100ms 查询时间](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#mission-accomplished-sustained-100ms-query-performance)。

## Bluesky JSON 数据集

我们的示例数据集是从热门社交媒体平台 [Bluesky](https://bsky.social/about) 抓取的实时 JSON 事件流。正如[另一篇文章](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#reading-bluesky-data)所详述的，我们持续摄入新的[事件](https://github.com/bluesky-social/jetstream?tab=readme-ov-file#example-events)（比如 post、like、repost）。

### 我们如何在 ClickHouse 中存储 Bluesky JSON 数据

下面是存储完整、持续增长的 Bluesky 数据集的 ClickHouse 表 schema，你可以通过我们的 [ClickHouse SQL playground](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)访问它：

```sql
CREATE TABLE bluesky.bluesky
(
  kind LowCardinality(String),
  data JSON,
  bluesky_ts DateTime64(6)
)
ENGINE = MergeTree
ORDER BY (kind, bluesky_ts);
```

`data` 列使用我们[重构过](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)的 JSON 类型来存储原始 Bluesky JSON 文档。

> 为了加速特定查询，我们此前把事件 kind 和事件时间提取出来，存成顶层列并用作排序键。但这已经不必要了，因为我们的 JSON 类型现在[支持](https://clickhouse.com/blog/clickhouse-release-24-12#json-subcolumns-as-table-primary-key)把 JSON 路径直接用作排序键与主键列。

> 💡 **译注**：这里省掉的两列不是小优化。`ORDER BY (kind, bluesky_ts)` 决定了数据在磁盘上的物理顺序，任何查询的裁剪能力都建立在它之上；而把 `data.commit.collection` 这类 JSON 子列直接提为主键，意味着不用再多维护一列冗余数据、也不用担心两者不同步——写放大和一致性风险一起消失了。这也是为什么下面的 DDL 里可以直接按 `cid` 建表做点查。

### 数据集有多大？

我们从去年 12 月下旬开始摄入数据。截至 2025 年 3 月，这张表存有 40 亿+ 条 Bluesky 事件 JSON 文档，未压缩总大小超过 1.6 TiB：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS docs,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'bluesky');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─docs─────────┬─data_size─┐
│ 4.14 billion │ 1.61 TiB  │
└──────────────┴───────────┘
```

### 它增长得有多快？

目前这张表每月增长约 15 亿条文档：

```sql
SELECT
    toStartOfMonth(bluesky_ts) AS month,
    count() AS docs
FROM bluesky.bluesky
GROUP BY month
ORDER BY month DESC
LIMIT 10
SETTINGS enable_parallel_replicas=1;
```

我们去年 12 月下旬才开始摄入 Bluesky 事件数据，所以那个月的数据量比后面几个月低。另外，今年 2 月是个只有 28 天的短月份。

目前这张表每天增长约 5000 万条 Bluesky 事件：

```sql
SELECT
    toStartOfDay(bluesky_ts) AS day,
    count() AS docs
FROM bluesky.bluesky
WHERE day < toStartOfDay(now())
GROUP BY day
ORDER BY day DESC
LIMIT 10
SETTINGS enable_parallel_replicas=1;
```

> 这种快速增长意味着，如果没有恰当的优化，查询必然会变慢。

那么，无论数据集多大、增长多快，我们要如何维持实时性能？继续读下去……

## 在线跑一遍所有查询！

或者让这篇博客替你跑。

本文涉及的每一张 Bluesky 表、每一种加速技巧、每一条查询，都在我们的 [ClickHouse SQL playground](https://clickhouse.com/blog/announcing-the-new-sql-playground) 里，你可以自己去探索并运行每一个示例。

事实上，本文里的每条查询都会在 playground 里**在线运行**，让你边读边看到结果。

> 我们公开的 ClickHouse SQL playground 会[强制执行](https://clickhouse.com/blog/announcing-the-new-sql-playground#running-cost-efficient-demo-playgrounds)配额、访问控制与[查询复杂度限制](https://clickhouse.com/docs/operations/settings/query-complexity)，以保证公平使用、防止资源被独占。因此，开销大的查询会撞上执行限制。
>
> 为了提供完整准确的执行统计，本文部分查询是我们用一个不受限制的管理员用户、通过 [clickhouse-client](https://clickhouse.com/docs/interfaces/cli) 连到 ClickHouse Cloud playground 服务执行的。

## 我们的 ClickHouse 硬件配置

我们的 ClickHouse SQL playground [运行](https://clickhouse.com/blog/announcing-the-new-sql-playground#running-cost-efficient-demo-playgrounds)在一个至少有三个计算节点的 ClickHouse Cloud 服务上，每个节点配备 **59 个 CPU 核心**和 **236 GiB 内存**。虽然集群保证了高可用与可扩展性，但**本文中每个仪表盘查询都跑在单个节点上**，因为我们没有启用 ClickHouse Cloud 的[并行副本（parallel replicas）](https://clickhouse.com/docs/deployment-guides/parallel-replicas)。除了 ClickHouse Cloud 使用共享对象存储这一点之外，这使得性能结果可以直接与同等 CPU 和内存的独立 ClickHouse 实例相比较。

在本文余下部分，我们会展示如何在这套硬件上实现有保证的瞬时（<100ms）ClickHouse 查询响应时间——无论 Bluesky 表里存了多少十亿条 JSON 文档。我们会走过三个实时仪表盘场景，逐步应用经过验证的加速技巧。

## 仪表盘 1：追踪 Bluesky 活动趋势

![Blog-bluesky-faster.003.png](https://clickhouse.com/uploads/Blog_bluesky_faster_003_0f12566d3d.png)

我们的第一个场景是一个实时仪表盘，[展示](https://sql.clickhouse.com?query=U0VMRUNUIGV2ZW50LCBob3VyX29mX2RheSwgc3VtKGNvdW50KSBhcyBjb3VudApGUk9NIGJsdWVza3kuZXZlbnRzX3Blcl9ob3VyX29mX2RheQpXSEVSRSBldmVudCBpbiBbCiAgICAnYXBwLmJza3kuZmVlZC5wb3N0JywKICAgICdhcHAuYnNreS5mZWVkLnJlcG9zdCcsCiAgICAnYXBwLmJza3kuZmVlZC5saWtlJ10KR1JPVVAgQlkgZXZlbnQsIGhvdXJfb2ZfZGF5Ck9SREVSIEJZIGhvdXJfb2ZfZGF5Ow&chart=eyJ0eXBlIjoiYmFyIiwiY29uZmlnIjp7InRpdGxlIjoiTnVtYmVyIG9mIGV2ZW50cyBwZXIgaG91ciBvZiBkYXkiLCJ4YXhpcyI6ImhvdXJfb2ZfZGF5IiwieWF4aXMiOiJjb3VudCIsInNlcmllcyI6ImV2ZW50Iiwic3RhY2siOmZhbHNlfX0&chart=eyJ0eXBlIjoiYmFyIiwiY29uZmlnIjp7InRpdGxlIjoiTnVtYmVyIG9mIGV2ZW50cyBwZXIgaG91ciBvZiBkYXkiLCJ4YXhpcyI6ImhvdXJfb2ZfZGF5IiwieWF4aXMiOiJjb3VudCIsInNlcmllcyI6ImV2ZW50Iiwic3RhY2siOmZhbHNlfX0&run_query=true&tab=charts)按小时统计的最热门 Bluesky 事件类型——本质上是在可视化一天中人们什么时候活跃在 Bluesky 上。

### 基线查询：按小时统计事件（44 秒）

驱动这个仪表盘的一条候选查询，是在整个 Bluesky 数据集上做 `count` 聚合，算出最热门的 Bluesky 事件类型：

```sql
 SELECT
    data.commit.collection AS event,
    toHour(bluesky_ts) AS hour_of_day,
    count() AS count
FROM bluesky.bluesky
WHERE kind = 'commit'
  AND event in [
    'app.bsky.feed.post',
    'app.bsky.feed.repost',
    'app.bsky.feed.like']
GROUP BY event, hour_of_day;
```

⚠️ 给上面这条查询按 ▶️ 不会有太大作用，因为它很可能超出我们公开 playground [强制执行](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的最大运行时长限制与查询复杂度限制。

通过 `clickhouse-client`、在没有 playground 配额和限制的情况下运行该查询的执行统计：

```text
Elapsed: 44.901 sec. Processed 4.12 billion rows, 189.18 GB (91.84 million rows/s., 4.21 GB/s.)
Peak memory usage: 775.96 MiB.
```

这条查询跑了 44 秒（消耗 776 MiB 内存），对一个需要及时响应的仪表盘来说太慢了。

**>2s（太慢了）** —— 感觉无响应。用户会失去注意力。

> ClickHouse 用上面这条聚合查询处理 Bluesky JSON 数据的速度，比其他主流 JSON 数据存储[快](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#aggregation-performance-of-query--2)数千倍。在我们的[硬件](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#our-clickhouse-hardware-setup)上，它达到了每秒 9,184 万文档（4.21 GB/s）的吞吐。

纯粹的数据量（40 亿+ 条文档且持续增长）使得直接做到亚 100 ms 响应成为不可能。与其每次查询都扫描数十亿行，我们能不能在新事件到达时就预聚合数据？这正是增量物化视图的用武之地。

### 增量聚合如何解锁速度

要实现瞬时响应，我们需要实时地增量预聚合数据——随着新的 Bluesky 事件到达持续更新聚合结果：

![Blog-bluesky-faster.004.png](https://clickhouse.com/uploads/Blog_bluesky_faster_004_b76e83ba6a.png)

我们把预聚合数据存储并更新在表 ① `events_per_hour_of_day` 中，它 ③ 驱动我们的示例仪表盘。一个 ② 增量物化视图保证当源表有新数据到达时，这张表保持持续更新。

> 用物化视图做[增量聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse-3)非常节省资源，尤其在源表有数十亿甚至数万亿行时。ClickHouse 不是每次新数据到达都从整个数据集重算聚合，而是**只针对新插入的行**高效计算[部分聚合状态](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)，在后台把这些状态与已有聚合增量[合并](https://clickhouse.com/docs/merges#aggregating-merges)。

下面是定义 `events_per_hour_of_day` 表的 DDL 语句，它存储我们的预聚合数据：

```sql
CREATE TABLE bluesky.events_per_hour_of_day
(
    event LowCardinality(String),
    hour_of_day UInt8,
    count SimpleAggregateFunction(sum, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (event, hour_of_day);
```

这是增量物化视图的定义。它的核心是一个变换查询，每当 Bluesky 数据集有新行到达时触发。该查询预聚合传入的行，并把结果插入 `events_per_hour_of_day` 目标表，在那里 ClickHouse 通过[后台合并](https://clickhouse.com/docs/merges#aggregating-merges)增量地继续聚合：

```sql
CREATE MATERIALIZED VIEW bluesky.events_per_hour_of_day_mv
TO bluesky.events_per_hour_of_day
AS SELECT
    data.commit.collection::String AS event,
    toHour(bluesky_ts) as hour_of_day,
    count() AS count
FROM bluesky.bluesky
WHERE (kind = 'commit')
GROUP BY event, hour_of_day;
```

![增量预聚合的四段链路：源表的每次 INSERT 只触发对新增块的聚合，写进聚合状态表后由后台合并继续累加，所以仪表盘查询的输入规模只取决于唯一键的个数，与源表行数无关。](/images/posts/clickhouse/blog-0042-accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards/01-flow.svg)

### 预聚合带来的存储影响

来看 `events_per_hour_of_day` 目标表的数据与 40 亿+ 行 Bluesky 数据集完全同步时的大小——无论是通过实时更新，还是在已有表上新增物化视图后通过[回填（backfilling）](https://clickhouse.com/docs/data-modeling/backfilling)实现同步：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'events_per_hour_of_day');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─rows───┬─data_size─┐
│ 892.00 │ 11.24 KiB │
└────────┴───────────┘
```

如你所见，存预聚合数据的这张表，无论行数还是（未压缩）总大小，都比完整的 Bluesky 数据集表小得多。

> **预聚合数据的大小与源表无关**：物化视图在新数据到达时实时更新其目标表。然而一旦完全[合并](https://clickhouse.com/docs/merges#aggregating-merges)，它的行数和总大小就保持不变——无论完整的 Bluesky 数据集增长多少。

这个性质是关键——它保证了瞬时（<100ms）的 ClickHouse 查询响应时间。为什么？因为物化视图目标表的最大*完全合并后大小只取决于唯一 Bluesky 事件的个数（[目前](https://sql.clickhouse.com?query=U0VMRUNUCiAgZXZlbnQsCiAgc3VtKGNvdW50KSBBUyBjb3VudCwKICB1bmlxTWVyZ2UodXNlcnMpIEFTIHVzZXJzCkZST00gYmx1ZXNreS50b3BfZXZlbnRfdHlwZXMKR1JPVVAgQlkgZXZlbnQKT1JERVIgQlkgY291bnQgREVTQzs&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)是 109 个），乘以一天 24 小时——而不是取决于完整 Bluesky 数据集不断增长的整体规模。

既然数据大小保持稳定，优化后查询的运行时间也就保持稳定了！

*并非所有事件都在一天中的每个小时发生。

### 实现 6ms 查询性能

现在我们可以把上面的查询跑在存有预聚合数据的 `events_per_hour_of_day` 表上了：

```sql
SELECT event, hour_of_day, sum(count) as count
FROM bluesky.events_per_hour_of_day
WHERE event in [
    'app.bsky.feed.post',
    'app.bsky.feed.repost',
    'app.bsky.feed.like']
GROUP BY event, hour_of_day
ORDER BY hour_of_day;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 0.006 sec.
```

现在查询只需 6 毫秒，而不是 44 秒——稳稳落在我们 <100ms 的「敏捷」阈值内。由于它的输入表由增量物化视图持续更新，它始终作用于最新数据，同时保持着恒定的运行时间，与基表的增长无关。

**<100ms（瞬时）** —— 感觉是即时的，适合过滤或快速刷新。

### 它用了多少内存？（186 KiB vs 776 MiB）

为了理解这套方案的效率，我们把数据从原始 JSON 摄入到实时仪表盘查询的流转过程拆开看。下图展示了这一过程，之后我们细看每一阶段的内存占用。

![Blog-bluesky-faster-v3.003.png](https://clickhouse.com/uploads/Blog_bluesky_faster_v3_003_fca9db8d35.png)

| **指标** | **基线查询** | **① 增量物化视图** | **② 优化后查询** |
|---|---|---|---|
| **内存占用** | 775.96 MiB | 314.74 MiB | 186.15 KiB |
| **处理行数** | 41.2 亿 | 每次更新约 646.76k | 892 行 |
| **耗时** | 44.9 秒 | 每次更新约 998 ms | 瞬时 |
| **指标来源** | [执行统计](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#baseline-query-counting-events-by-hour-44s) | [query_views_log](https://gist.github.com/tom-clickhouse/564538c9170e1c85654947c37b80f80c) | [query_log](https://gist.github.com/tom-clickhouse/6168828baf620ae6c7a23da3968cba1e) |

最终查询只用 **186 KiB 内存**，相比基线查询的 **775.96 MiB** 是断崖式下降。即便把增量物化视图处理新行所需的 **314 MiB** 也算进去，总内存占用仍远低于基线——从而在规模化场景下保证实时性能。

> 这说明增量预聚合在显著降低查询延迟与资源消耗的同时，还保证了仪表盘在规模化下依旧响应迅速。

## 仪表盘 2：给最热门的 Bluesky 事件排名

![Blog-bluesky-faster.005.png](https://clickhouse.com/uploads/Blog_bluesky_faster_005_6e198707f6.png)

我们的第二个场景是一个实时仪表盘，[展示](https://sql.clickhouse.com?query=U0VMRUNUCiAgZXZlbnQsCiAgc3VtKGNvdW50KSBBUyBjb3VudCwKICB1bmlxTWVyZ2UodXNlcnMpIEFTIHVzZXJzCkZST00gYmx1ZXNreS50b3BfZXZlbnRfdHlwZXMKR1JPVVAgQlkgZXZlbnQKT1JERVIgQlkgY291bnQgREVTQzs&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)最频繁的 Bluesky 事件类型，以及每种事件类型对应的唯一用户数。

### 基线查询：统计唯一用户（56 秒）

我们在完整的 Bluesky 数据集上跑一条候选仪表盘查询，在仪表盘 1 所用的 count 聚合基础上扩展出一个 `uniq` 聚合。这样每条事件不仅标注总发生次数，还标注唯一用户数：

```sql
SELECT
    data.commit.collection AS event,
    count() AS count,
    uniq(data.did) AS users
FROM bluesky.bluesky
WHERE kind = 'commit'
GROUP BY event
ORDER BY count DESC;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 55.966 sec. Processed 4.41 billion rows, 387.45 GB (78.80 million rows/s., 6.92 GB/s.)
Peak memory usage: 1000.24 MiB.
```

**>2s（太慢了）** —— 感觉无响应。用户会失去注意力。

56 秒，对需要及时响应的仪表盘来说实在太慢。要保持数据增长时查询时间仍然低，需要更高效的方案。与其按需扫描数十亿行，我们预聚合并维护一张专为实时分析优化的表。

### 从慢查询到实时分析

与第一个仪表盘类似，我们把预聚合数据存储并更新在另一张表 ① `top_event_types` 中，它 ③ 驱动我们的第二个示例仪表盘。一个 ② 增量物化视图保证当源表有新数据到达时，这张表保持持续更新：

![Blog-bluesky-faster.006.png](https://clickhouse.com/uploads/Blog_bluesky_faster_006_0519dc5848.png)

下面是 `top_event_types` 表的 DDL 语句，我们在这里存预聚合结果：

```sql
CREATE TABLE bluesky.top_event_types
(
	event LowCardinality(String),
	count SimpleAggregateFunction(sum, UInt64),
	users AggregateFunction(uniq, String)
)
ENGINE = AggregatingMergeTree
ORDER BY event;
```

这是把预聚合数据送进 `top_event_types` 表的增量物化视图 DDL：

```sql
CREATE MATERIALIZED VIEW bluesky.top_event_types_mv
TO bluesky.top_event_types
AS
SELECT
  data.commit.collection::String AS event,
  count() AS count,
  uniqState(data.did::String) AS users
FROM bluesky.bluesky
WHERE kind = 'commit'
GROUP BY event;
```

### 聚合结果占多少空间？

我们来检查 `top_event_types` 目标表的数据与 40 亿+ 行的完整 Bluesky 数据集表完全同步时的大小：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'top_event_types');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─rows───┬─data_size─┐
│ 109.00 │ 2.27 MiB  │
└────────┴───────────┘
```

> **预聚合数据的大小与源表无关**：同样地，（完全合并后的）目标表的大小与行数保持恒定，与整个 Bluesky 数据集规模的增长无关。它只取决于唯一 Bluesky 事件的个数（[目前](https://sql.clickhouse.com?query=U0VMRUNUCiAgZXZlbnQsCiAgc3VtKGNvdW50KSBBUyBjb3VudCwKICB1bmlxTWVyZ2UodXNlcnMpIEFTIHVzZXJzCkZST00gYmx1ZXNreS50b3BfZXZlbnRfdHlwZXMKR1JPVVAgQlkgZXZlbnQKT1JERVIgQlkgY291bnQgREVTQzs&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6InllYXIiLCJ5YXhpcyI6Ijk5dGhfYXZnX3RlbXAiLCJzZXJpZXMiOiJjb3VudHJ5IiwidGl0bGUiOiJUZW1wZXJhdHVyZSBieSBjb3VudHJ5IGFuZCB5ZWFyIn19&run_query=true&tab=results)是 109 个）。

同样，这个性质保证了瞬时（<100ms）的 ClickHouse 查询响应时间，与完整 Bluesky 数据集不断增长的整体规模无关。

### 最终优化查询：7ms 响应时间

我们把上面的查询跑在存有预聚合数据的 `top_event_types` 表上：

```sql
SELECT
  event,
  sum(count) AS count,
  uniqMerge(users) AS users
FROM bluesky.top_event_types
GROUP BY event
ORDER BY count DESC;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 0.007 sec.
```

查询在 7 毫秒内完成，而不是 56 秒。

**<100ms（瞬时）** —— 感觉是即时的，适合过滤或快速刷新。

### 优化后查询的内存消耗（16 MiB vs 1 GiB）

为了量化这套方案的效率，下表对比了每个阶段的内存占用——展示增量物化视图如何大幅降低查询开销。

![Blog-bluesky-faster-v3.006.png](https://clickhouse.com/uploads/Blog_bluesky_faster_v3_006_ffef95ed04.png)

| **指标** | **基线查询** | **① 增量物化视图** | **② 优化后查询** |
|---|---|---|---|
| **内存占用** | 1 GiB | 276.47 MiB | 16.58 MiB |
| **处理行数** | 完整数据集 | 每次更新约 571.42k | 109 行 |
| **耗时** | 56 秒 | 每次更新约 746 ms | 瞬时 |
| **指标来源** | [执行统计](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#baseline-query-counting-unique-users-56s) | [query_views_log](https://gist.github.com/tom-clickhouse/ee2ebbd5868fc99e1ff03439b76a7043) | [query_log](https://gist.github.com/tom-clickhouse/7bc8ba48b32b1c4bd39a97a4d8971b79) |

优化后的查询只消耗 **16 MiB** 内存，与基线查询的 **1 GiB** 形成鲜明对比。即便把增量物化视图处理新行所需的 **276 MiB** 也算进去，总内存占用依然显著更低——保证快速、高效的实时分析。

> 增量预聚合再次在保持低查询延迟的同时把内存占用降到最低，让大规模 JSON 分析变得非常高效。

## 仪表盘 3：找出被转发最多的 Bluesky 帖子

![Blog-bluesky-faster.007.png](https://clickhouse.com/uploads/Blog_bluesky_faster_007_2b5f4e1e16.png)

我们的第三个场景是一个实时仪表盘，[突出展示](https://sql.clickhouse.com?query=U0VMRUNUICoKRlJPTSBibHVlc2t5LnJlcG9zdHNfcGVyX3Bvc3RfdG9wMTBfdjIKT1JERVIgQlkgcmVwb3N0cyBERVNDOw&chart=eyJ0eXBlIjoiYmFyIiwiY29uZmlnIjp7InRpdGxlIjoiTnVtYmVyIG9mIGV2ZW50cyBwZXIgaG91ciBvZiBkYXkiLCJ4YXhpcyI6ImhvdXJfb2ZfZGF5IiwieWF4aXMiOiJjb3VudCIsInNlcmllcyI6ImV2ZW50Iiwic3RhY2siOmZhbHNlfX0&run_query=true&tab=results)被转发最多的 Bluesky 帖子。

### 高效识别转发的难点

乍看之下，找出被转发最多的 Bluesky 帖子似乎很简单。但这个仪表盘引入了几个关键挑战：

- **转发事件不含帖子内容**：它们只存原帖的 [CID](https://blueskydirectory.com/glossary/cid)（Content Identifier），没有正文：

![Blog-bluesky-faster.001.png](https://clickhouse.com/uploads/Blog_bluesky_faster_001_4295ba4b79.png)

- **统计转发很贵**：要计算每篇帖子的转发数，我们必须在高基数的 `cid` JSON 路径上做聚合，这会拖慢查询。

- **帖子里不含用户 handle**：Bluesky 事件 JSON 文档只记录用户的 [DID](https://blueskydirectory.com/glossary/cid)（Decentralized Identifier），不记录实际的用户名或 handle：

![Blog-bluesky-faster.001.png](https://clickhouse.com/uploads/Blog_bluesky_faster_001_80577d40e2.png)

在解决这些问题之前，先看一条用来找被转发最多帖子的基线查询。

### 为什么转发查询很慢（基线：37 秒执行时间）

在处理上述问题——为最热转发帖补全正文、把 DID 映射成用户 handle——之前，我们先从一条取出转发数前 10 的帖子的基础查询开始：

```sql
SELECT
    data.commit.record.subject.cid AS cid,
    count() AS reposts
FROM bluesky.bluesky
WHERE data.commit.collection = 'app.bsky.feed.repost'
GROUP BY cid
ORDER BY cid DESC
LIMIT 10;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 37.234 sec. Processed 4.14 billion rows, 376.91 GB (111.26 million rows/s., 10.12 GB/s.)
Peak memory usage: 45.43 GiB.
```

**>2s（太慢了）** —— 感觉无响应。用户会失去注意力。

显然，这个方案太慢。在高基数 `cid` JSON 路径上聚合会带来 37 秒的查询和 45 GiB 的内存占用——离实时仪表盘可用的程度还很远。要让转发查找高效，我们需要更好的策略。第一步是预聚合转发计数。

## 为实时洞察加速转发查询

照例，我们把预聚合数据存储并更新在另一张表 ① `reposts_per_post` 中，它作为 ③ 仪表盘查询的输入。一个 ② 增量物化视图保证当源表有新数据到达时，这张表保持持续更新：

![Blog-bluesky-faster.008.png](https://clickhouse.com/uploads/Blog_bluesky_faster_008_30bd4845a1.png)

下面是 `reposts_per_post` 表及其关联增量物化视图的 DDL：

```sql
CREATE TABLE bluesky.reposts_per_post
(
    cid String,
    reposts SimpleAggregateFunction(sum, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (cid);
```

```sql
CREATE MATERIALIZED VIEW bluesky.reposts_per_post_mv TO bluesky.reposts_per_post
AS
SELECT
    data.commit.record.subject.cid::String AS cid,
    count() AS reposts
FROM bluesky.bluesky
WHERE data.commit.collection = 'app.bsky.feed.repost'
GROUP BY cid;
```

### 测量预聚合数据的大小

我们来检查 `reposts_per_post` 目标表的数据与 40 亿+ 行的完整 Bluesky 数据集表完全同步时的大小：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'reposts_per_post');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─rows──────────┬─data_size─┐
│ 50.62 million │ 3.58 GiB  │
└───────────────┴───────────┘
```

注意：增量物化视图的目标表比完整的 Bluesky 数据集表小，但在行数与（未压缩）总大小上依然**相当可观**。

> 在这个场景里，**预聚合数据的大小取决于源表**：虽然增量物化视图能预先算出转发计数，它的目标表却会随源数据集一起增长。它的规模与行数直接随不断增加的帖子与转发的数量线性增长，因为它要为所有现存与未来的帖子追踪计数。

正如我们下面会看到的，这会影响查询性能，但我们稍后会回到这一点，并引入一项额外技巧来**打破**这种依赖。

### 优化后查询：仍然不够快（1.7 秒）

我们把上面的查询跑在存有预聚合数据的 `reposts_per_post` 表上：

```sql
SELECT
  cid,
  sum(reposts) AS reposts
FROM bluesky.reposts_per_post
GROUP BY cid
ORDER BY reposts DESC
LIMIT 10;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 1.732 sec. Processed 50.62 million rows, 3.85 GB (29.23 million rows/s., 2.22 GB/s.)
Peak memory usage: 9.66 GiB.
```

在这个案例里，即便有了预聚合数据，查询响应仍不够瞬时——虽然比之前（37 秒、45 GiB 内存）快了，但仍高于我们期望的 <100ms「敏捷」阈值。

**1s - 2s（慢但还能忍）** —— 感觉迟钝。要用加载指示器。

如上所述，**物化视图的目标表会随基础数据集本身一起增长**。

> 因此，即便是在这份预聚合数据上做的优化查询，随着 Bluesky 数据集变大也必然变慢。

我们需要更聪明的方案。我们真的需要每篇帖子的转发数吗？不需要——我们只关心转发数最高的前 N 篇。仅靠增量物化视图无法直接维护这种受限的 top-N 结果，但用**刷新式物化视图（refreshable materialized view）**可以优雅地解决，只保留最相关的被转发帖子。

### 打破性能瓶颈：更聪明的方案

我们保留 `reposts_per_post` 表及其增量物化视图。此外，我们引入 ① 一个[刷新式物化视图](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)，持续维护紧凑的 ② `reposts_per_post_top10` 表，它作为 ③ 仪表盘查询的输入。这张表被定期更新——更新是原子性的，且不影响正在运行的查询——只包含当前转发数最高的 10 篇帖子：

![Blog-bluesky-faster.009.png](https://clickhouse.com/uploads/Blog_bluesky_faster_009_0aa688d346.png)

`reposts_per_post_top10` 的 DDL 与 `reposts_per_post` 相同：

```sql
CREATE TABLE bluesky.reposts_per_post_top10
(
    cid String,
    reposts UInt64
)
ENGINE = MergeTree
ORDER BY ();
```

这是刷新式物化视图的定义：

```sql
CREATE MATERIALIZED VIEW bluesky.reposts_per_post_top10_mv
REFRESH EVERY 10 MINUTE TO bluesky.reposts_per_post_top10
AS
SELECT
    cid,
    sum(reposts) AS reposts
FROM bluesky.reposts_per_post
GROUP BY cid
ORDER BY reposts DESC
LIMIT 10;
```

我们把视图配置为每 10 分钟跑一次。

> 增量物化视图会实时更新其目标表、与源保持同步；而刷新式物化视图按固定间隔更新，其下限由更新查询本身的耗时决定。

直接在完整数据集上运行这个刷新式物化视图的查询[会](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#why-repost-queries-are-slow--baseline-37s-execution-time)耗时 37 秒、消耗 45 GiB 内存——对频繁执行来说太重了。

然而，查询那份已预聚合且始终同步的 `reposts_per_post` 表，[只](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#optimized-query-still-not-fast-enough-17s)需 1.7 秒、只用 10 GiB 内存，资源消耗显著降低。

> 我们把刷新式物化视图与增量物化视图配对使用，以最大化资源效率。

### 数据紧凑，结果即时

现在到了最精彩的部分——正如预期，`reposts_per_post_top10` 表在与 40 亿+ 行的 Bluesky 数据集完全同步时，始终恰好持有 10 行，总计只有约 680 字节：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'reposts_per_post_top10');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─rows──┬─data_size─┐
│ 10.00 │ 680.00 B  │
└───────┴───────────┘
```

> **预聚合数据的大小与源表无关**：现在，与前两个仪表盘示例类似，目标表的大小与行数固定在 10 行、总计 680 字节，无论原始 Bluesky 数据集表增长到多大。

### 最终优化：亚 100ms 查询

回报在这里——对这张紧凑的 `reposts_per_post_top10` 表（永远恰好 10 行）运行查询，可以保证每一次都获得瞬时（<100ms）的响应时间：

```sql
SELECT *
FROM bluesky.reposts_per_post_top10
ORDER BY reposts DESC;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 0.002 sec.
```

**<100ms（瞬时）** —— 感觉是即时的，适合过滤或快速刷新。

### 内存对比：28 KiB vs 45 GiB

为了说明优化后的方案如何大幅降低内存占用，下表对比了三个关键组件的内存消耗。

![Blog-bluesky-faster-v3.011.png](https://clickhouse.com/uploads/Blog_bluesky_faster_v3_011_69f9dc837a.png)

| **指标** | **基线查询** | **① 增量物化视图** | **② 刷新式物化视图** | **③ 优化后查询** |
|---|---|---|---|---|
| **内存占用** | 45 GiB | 37.62 MiB | [~10 GiB](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#optimized-query-still-not-fast-enough-17s) | 28.44 KiB |
| **处理行数** | 完整数据集 | 每次更新约 647.18k | 每次刷新 5440 万 | 10 行（Top 10） |
| **耗时** | 37 秒 | 每次更新约 412 ms | 每次刷新 2.6 秒 | 瞬时 |
| **指标来源** | [执行统计](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#baseline-query-counting-unique-users-56s) | [query_views_log](https://gist.github.com/tom-clickhouse/6a60bdf39a6d92f306e90d134c240255) | [view_refreshes_log](https://gist.github.com/tom-clickhouse/477fe6f00a56b0061619ad2c8332a476) | [query_log](https://gist.github.com/tom-clickhouse/2974298dbe6e3037a6e398088aa01f57) |

> 即便在峰值使用量下，这三个组件的内存占用总和仍显著低于原先 **45 GiB 的基线**，印证了这套方案的效率。

![仪表盘 3 的四级链路：两层增量视图负责新鲜度与正文索引，刷新式视图每 10 分钟把结果收敛成 10 行，查询时再用内存字典把 DID 换成 handle——每层都把数据量往下压一个量级。](/images/posts/clickhouse/blog-0042-accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards/02-layers.svg)

## 用帖子正文补全转发结果

如前所述，这个场景还有另一个挑战：仪表盘要展示被转发最多的 Bluesky 帖子，但转发事件只包含帖子标识（CID），没有实际正文。

![Blog-bluesky-faster.001.png](https://clickhouse.com/uploads/Blog_bluesky_faster_001_4295ba4b79.png)

我们的高效做法是：

1. 创建一个 ① 增量物化视图，把每篇新帖子的正文预填进 ② 专用的 `cid_to_text` 表，这张表针对快速 CID 查找做了优化。

2. 扩展刷新式物化视图来利用这个结构，通过高效的 ③ join 取出并存储转发数前 10 的帖子正文到紧凑的 `reposts_per_post_top10` 表中，它再 ④ 作为仪表盘查询的输入。

![Blog-bluesky-faster.010.png](https://clickhouse.com/uploads/Blog_bluesky_faster_010_f70827c6c9.png)

完整 Bluesky 数据集[表](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#how-we-store-bluesky-json-data-in-clickhouse)的主键 `(kind, bluesky_ts)` 并不是按 CID 快速查正文的最优选择，尤其在数十亿行的规模下。为解决这个问题，我们建了一张专用的 `cid_to_text` 表，其主键专门为按 CID 高效检索正文而优化：

```sql
CREATE TABLE bluesky.cid_to_text
(
    cid String,
    did String,
    text String
)
ENGINE = MergeTree
ORDER BY (cid);
```

这是每当有新正文发布时填充 `cid_to_text` 表的增量物化视图 DDL：

```sql
CREATE MATERIALIZED VIEW bluesky.cid_to_text_mv
TO bluesky.cid_to_text
AS
SELECT
    data.commit.cid AS cid,
    data.did AS did,
    data.commit.record.text AS text
FROM bluesky.bluesky
WHERE (kind = 'commit') AND (data.commit.collection = 'app.bsky.feed.post');
```

注意 `cid_to_text` 表的大小会随完整 Bluesky 数据集增长。不过，它只是被刷新式视图周期性查询——后者并不要求瞬时响应——所以这种依赖是可接受的，不会影响实时仪表盘性能。

### 用快速的正文查找优化 join

在给出最终刷新式物化视图的 DDL 之前，我们先看它将利用的这条 join 查询。它找出转发数前 10 的帖子，并通过 join 两张优化过的表来补全正文：预聚合的 `reposts_per_post` 表（join 左侧），以及专用的 `cid_to_text` 表（join 右侧，用来按左侧的 CID 取正文）：

```sql
WITH top_reposted_cids AS
(
  SELECT
    cid,
    sum(reposts) AS reposts
  FROM bluesky.reposts_per_post
  GROUP BY cid
  ORDER BY reposts DESC
  LIMIT 10
)
SELECT
    t2.did AS did,
    t1.reposts AS reposts,
    t2.text AS text
FROM top_reposted_cids AS t1
LEFT JOIN bluesky.cid_to_text AS t2
ON t1.cid = t2.cid;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 295.427 sec. Processed 379.42 million rows, 85.14 GB (1.28 million rows/s., 288.18 MB/s.)
Peak memory usage: 126.77 GiB.
```

哎哟——将近 300 秒、127 GiB 内存，显然不理想。

问题在于，join 的查询规划器[目前](https://github.com/ClickHouse/ClickHouse/issues/74046)还不会把基于左侧的过滤条件下推到 join 的右侧。但我们完全可以手工做这件事，而且做得非常高效——利用右侧表的主键来做这个 join：

```sql
WITH top_reposted_cids AS
(
  SELECT
    cid,
    sum(reposts) AS reposts
  FROM bluesky.reposts_per_post
  GROUP BY cid
  ORDER BY reposts DESC
  LIMIT 10
)
SELECT
    t2.did AS did,
    t1.reposts AS reposts,
    t2.text AS text
FROM top_reposted_cids AS t1
LEFT JOIN
(
    SELECT *
    FROM bluesky.cid_to_text
    WHERE cid IN (SELECT cid FROM top_reposted_cids)
) AS t2 ON t1.cid = t2.cid;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 3.681 sec. Processed 102.37 million rows, 7.78 GB (27.81 million rows/s., 2.11 GB/s.)
Peak memory usage: 9.91 GiB.
```

通过前 10 篇被转发最多帖子的 CID 预先过滤 join 右侧那张大表 `cid_to_text`——这个操作很高效，因为它用上了该表的主键——查询现在 3.6 秒完成而不是 300 秒，内存只用 9.91 GiB 而非 127 GiB。

> 💡 **译注**：这里省下的 80 倍不是靠调参，而是靠改变执行计划的数据量级。原本 join 右侧要物化整张 `cid_to_text`（1 亿行、7.78 GB 扫描量），而过滤条件只有 10 个值，被提前算出来的 `top_reposted_cids` 完全可以让右侧只读 10 个 key 的 granule。ClickHouse 的 join 目前不做这种跨侧谓词下推（issue 74046 仍在跟踪），所以在「小表 × 大表」的点查型 join 里，手工把过滤塞进子查询是性价比最高的一招——比换 join 算法或加大内存都直接。

### 高效维护被转发最多的 10 篇帖子

我们把上面这条 join 查询用作最终刷新式物化视图的查询，它定期把转发数前 10 的帖子及其正文（以及原作者的 [DID](https://docs.bsky.app/docs/advanced-guides/resolving-identities)）更新到目标表：

```sql
CREATE TABLE bluesky.reposts_per_post_top10_v2
(
  did String,
  reposts UInt64,
  text String
)
ENGINE = MergeTree
ORDER BY ();
```

这是刷新式物化视图的 DDL：

```sql
CREATE MATERIALIZED VIEW bluesky.reposts_per_post_top10_mv_v2
REFRESH EVERY 10 MINUTE TO bluesky.reposts_per_post_top10_v2
AS
WITH top_reposted_cids AS
(
  SELECT
    cid,
    sum(reposts) AS reposts
  FROM bluesky.reposts_per_post
  GROUP BY cid
  ORDER BY reposts DESC
  LIMIT 10
)
SELECT
    t2.did AS did,
    t1.reposts AS reposts,
    t2.text AS text
FROM top_reposted_cids AS t1
LEFT JOIN
(
    SELECT *
    FROM bluesky.cid_to_text
    WHERE cid IN (SELECT cid FROM top_reposted_cids)
) AS t2 ON t1.cid = t2.cid;
```

### 最终的聚合数据有多小？

正如预期，当 `reposts_per_post_top10_v2` 表与 40 亿+ 行的完整 Bluesky 数据集表完全同步时，它始终恰好含 10 行，总大小仅 2.35 KiB：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size
FROM system.parts
WHERE active AND (database = 'bluesky') AND (table = 'reposts_per_post_top10_v2');
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─rows──┬─data_size─┐
│ 10.00 │ 2.35 KiB  │
└───────┴───────────┘
```

### 最终优化查询：3ms 响应时间

对这张紧凑的 `reposts_per_post_top10_v2` 表（永远恰好 10 行）运行查询，可以保证每一次都是瞬时响应：

```sql
SELECT *
FROM bluesky.reposts_per_post_top10_v2
ORDER BY reposts DESC;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 0.003 sec.
```

**<100ms（瞬时）** —— 感觉是即时的，适合过滤或快速刷新。

### 加速查询的内存占用（45 KiB vs 45 GiB）

我们的优化现在包含四个关键组件，每一个都在大幅降低内存消耗、同时维持实时性能方面发挥作用。

![Blog-bluesky-faster-v3.013.png](https://clickhouse.com/uploads/Blog_bluesky_faster_v3_013_a62baefe3a.png)

| **指标** | **基线查询** | **① 增量物化视图**（`reposts_per_post_mv`） | **② 增量物化视图**（`cid_to_text_mv`） | **③ 刷新式物化视图**（`reposts_per_post_top10_mv_v2`） | **④ 优化后查询** |
|---|---|---|---|---|---|
| **内存占用** | 45 GiB | 37.62 MiB | 327.70 MiB | [~10 GiB](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#optimizing-the-join-for-fast-text-lookup) | 45.71 KiB |
| **处理行数** | 完整数据集 | 每次更新约 647.18k | 每次更新约 646.20k | 每次刷新 1.097 亿 | 10 行（Top 10） |
| **耗时** | 37 秒 | 每次更新约 412 ms | 每次更新约 1.27 秒 | 每次刷新 3.65 秒 | 瞬时 |
| **指标来源** | [执行统计](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#optimized-query-still-not-fast-enough-17s) | [query_views_log](https://gist.github.com/tom-clickhouse/85f68107989a9dcc15c88069b50b46f5) | [query_views_log](https://gist.github.com/tom-clickhouse/b31067309822b73d52beaee2ba147837) | [view_refreshes_log](https://gist.github.com/tom-clickhouse/7ca341f1813bfc97c2dc9f8caa0c050a) | [query_log](https://gist.github.com/tom-clickhouse/6877b725afe4229316a1b622f2caf1fb) |

> 四个组件的内存占用总和——37.62 MiB、327.70 MiB、10 GiB 和 45.71 KiB——仍低于基线查询消耗的 45 GiB。

## 实时把 DID 映射成用户 handle

到目前为止，这第三个实时仪表盘场景已经呈现了两个关键挑战：

1. **高效的 top-N 检索**：单靠增量物化视图不够，需要一个**刷新式物化视图**来维护转发数前 N 的帖子。

2. **补全转发数据**：既然转发事件只含帖子标识（CID）不含正文，我们需要 **join 两张表** 来取出并展示完整正文。

但还缺一块——现在我们是按 [DID](https://docs.bsky.app/docs/advanced-guides/resolving-identities) 展示转发的，这在仪表盘上不好看。接下来，我们要实时把这些 ID 映射成真实的用户 [handle](https://docs.bsky.app/docs/advanced-guides/resolving-identities)。

post、repost、like 事件等 Bluesky 动作的 JSON 文档不含用户 handle 或名字——只有 DID：

![Blog-bluesky-faster.001.png](https://clickhouse.com/uploads/Blog_bluesky_faster_001_80577d40e2.png)

与 DID 不同，handle 和名字随时可能变化，因为 Bluesky 里有 `identity` 事件：

![Blog-bluesky-faster.002.png](https://clickhouse.com/uploads/Blog_bluesky_faster_002_821026cca7.png)

幸运的是，ClickHouse 为这个场景提供了完美的方案：**可更新的内存字典（updatable in-memory dictionaries）**，支持高效的实时查找与无缝更新。

[字典（Dictionaries）](https://clickhouse.com/docs/en/sql-reference/dictionaries)是 ClickHouse 的一个[关键特性](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)，它以内存中的[键值](https://en.wikipedia.org/wiki/Key%E2%80%93value_database)形式表示来自各种内部与外部数据源的数据，针对超低延迟的查找查询做了优化。

下图展示了在我们的仪表盘场景里，如何创建并加载一个内存字典，以实现对动态元数据（比如用户 handle）的高效实时查找，让仪表盘能在查询时刻即时用最新信息补全：

![Blog-bluesky-faster.011.png](https://clickhouse.com/uploads/Blog_bluesky_faster_011_0aab10dc01.png)

我们创建一个（见下）① `handle_per_user_dict` 字典，把持久、长期的 Bluesky 用户标识（[DID](https://docs.bsky.app/docs/advanced-guides/resolving-identities)）映射到其最新的用户 handle。当用户更改 handle 时，Bluesky API 会推送一条 `identity` JSON 文档。通过按 DID 值对这些文档分组，我们用 ClickHouse 的 [argMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax) 聚合函数取出每个唯一 DID 最新 identity 文档里的 handle——这构成了 ② 字典加载查询的基础。

与刷新式物化视图一样，字典可以通过定期执行其加载查询来定期、原子地更新——保证正在做查找的查询不受影响。

为了避免在持续增长的 40 亿+ 行 Bluesky 数据集上反复运行 `argMax` 聚合，我们引入一项**效率优化**，如下图：

![Blog-bluesky-faster.012.png](https://clickhouse.com/uploads/Blog_bluesky_faster_012_c328034409.png)

我们引入 ① 一个额外的增量物化视图，只对新插入的行块运行 argMax 聚合，把预聚合数据存进 ② 一张 ReplacingMergeTree 表。这张表的[后台合并](https://clickhouse.com/docs/merges#replacing-merges)保证每个唯一 DID 只保留最新的 handle。字典的 ③ 加载查询随后针对这张更小的表运行，用 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 修饰符在查询时把尚未合并的 part 中的行替换关系最终化。

下面给出建立这套机制的 DDL 语句。

这是增量物化视图目标表的 DDL：

```sql
CREATE TABLE bluesky.handle_per_user
(
    did String,
    handle String
)
ENGINE = ReplacingMergeTree
ORDER BY (did);
```

这是增量物化视图：

```sql
CREATE MATERIALIZED VIEW bluesky.handle_per_user_mv
TO bluesky.handle_per_user
AS
SELECT
    data.identity.did::String AS did,
    argMax(data.identity.handle, bluesky_ts) AS handle
FROM bluesky.bluesky
WHERE (kind = 'identity')
GROUP BY did;
```

最后，我们创建内存字典，用一条查询对物化视图的目标表加载其内容。我们还设置了一个更新间隔（以秒计），让 ClickHouse 在这个范围内随机分布更新时间——有助于在大量服务器上更新时平衡负载：

```sql
CREATE DICTIONARY bluesky.handle_per_user_dict
(
    did String,
    handle String
)
PRIMARY KEY (did)
SOURCE(CLICKHOUSE(QUERY $query$
    SELECT did, handle
    FROM bluesky.handle_per_user FINAL
$query$))
LIFETIME(MIN 300 MAX 360)
LAYOUT(complex_key_hashed());
```

注意，字典要么在服务器启动时加载、要么在首次使用时加载，取决于 [dictionaries_lazy_load](https://clickhouse.com/docs/operations/server-configuration-parameters/settings#dictionaries_lazy_load) 设置。

用户也可以运行 SYSTEM 命令手动触发加载。配合 `ON CLUSTER` 子句使用时，这能保证我们 Cloud 服务里的所有计算节点都把字典加载进内存：

```sql
SYSTEM RELOAD DICTIONARY bluesky.handle_per_user_dict ON cluster default;
```

现在字典已就绪，可以在仪表盘查询里随时用来把 DID 映射成用户 handle，例如：

```sql
SELECT dictGet('bluesky.handle_per_user_dict', 'handle', 'did:plc:emtmklr75yrbuuth4avvutos') AS handle;
```

上面查询在 2025 年 3 月的静态结果：

```text
┌─handle──────────────┐
│ agbogho.bsky.social │
└─────────────────────┘

1 row in set. Elapsed: 0.001 sec.
```

### 最终查询：带用户 handle 的实时转发排行（3ms 响应时间）

万事俱备，我们现在可以跑仪表盘 3 的最终查询，用字典取前 10 篇被转发最多帖子所属 DID 的最新 handle：

```sql
SELECT
  dictGetOrDefault(
    'bluesky.handle_per_user_dict',
    'handle', did, did) as user,
  reposts,
  text
FROM bluesky.reposts_per_post_top10_v2
ORDER BY reposts DESC;
```

通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查到的执行统计：

```text
Elapsed: 0.003 sec.
```

注意我们用了 [dictGetOrDefault](https://clickhouse.com/docs/sql-reference/functions/ext-dict-functions#dictget-dictgetordefault-dictgetornull) 函数，当字典里找不到映射时它会返回 DID 本身。

理论上，字典的条目数可能和 Bluesky 用户数一样多——目前[约 3000 万](https://www.theverge.com/news/602049/bluesky-now-has-30-million-users)。但由于我们是从 2024 年 12 月才开始实时摄入 Bluesky 事件数据，它只包含此日期之后记录的 handle 或改名事件的映射。

截至 2025 年 3 月，字典包含**约 800 万条目**，消耗 **1.12 GiB** 内存（通过[不受限制](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#test-all-queries-live)的 `clickhouse-client` 查询）：

```sql
SELECT
    status,
    element_count AS entries,
    formatReadableSize(bytes_allocated) AS memory_allocated,
    formatReadableTimeDelta(loading_duration) AS loading_duration
FROM system.dictionaries
WHERE database = 'bluesky' AND name = 'handle_per_user_dict';
```

```text
┌─status─┬─entries─┬─memory_allocated─┬─loading_duration─┐
│ LOADED │ 7840778 │ 1.12 GiB         │ 4 seconds        │
└────────┴─────────┴──────────────────┴──────────────────┘
```

如果按 **3000 万条目**估算，字典大小会达到 **约 4.5 GiB**。

如果 Bluesky 用户数继续增长，我们可能需要重新考虑内存字典是否仍是最佳方案。

### 字典带来的内存开销

为了在不扫描完整 40 亿+ 行数据集的前提下高效维护一份最新的字典，我们引入了一个**增量物化视图**来预聚合 handle 变更。字典本身通过**加载查询**按固定间隔刷新，确保开销最小。

![Blog-bluesky-faster-v3.018.png](https://clickhouse.com/uploads/Blog_bluesky_faster_v3_018_6fe53eb2b3.png)

| **指标** | **基线查询** | **① 增量物化视图**（`handle_per_user_mv`） | **② 字典加载查询** | **③ 字典存储（按 3000 万条目估算）** |
|---|---|---|---|---|
| **内存占用** | 45 GiB | 5.77 KiB | 479 MiB | 1.12 GiB → **4.5 GiB（估算）** |
| **处理行数** | 完整数据集 | 每次更新约 645.87k | 每次刷新 889 万 | 3000 万条目（估算） |
| **耗时** | 长跑型 | 每次更新约 285 ms | 每次刷新 106 ms | 不适用 |
| **指标来源** | [执行统计](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#optimized-query-still-not-fast-enough-17s) | [query_views_log](https://gist.github.com/tom-clickhouse/1ef72e5ea818ee5a374d10e195e8fb3e) | [query_log](https://gist.github.com/tom-clickhouse/f317a1926455cf66c95adcc7ecda0861) | 基于 [dictionaries](https://gist.github.com/tom-clickhouse/d852e414aa8f8d098009f4ee6a51eefc) 指标估算 |

即便把字典及其更新、再加上[先前分析过](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards#memory-usage-of-accelerated-query-45-kib-vs-45-gib)的优化后仪表盘查询都算进去，**所有组件的总内存占用仍远低于 45 GiB 的基线查询**。

> 通过精心设计增量更新与周期性字典刷新，我们实现了高效、低延迟的查找，而不必承担全数据集扫描的内存负担。

现在，让我们退一步，看看这些优化在三个仪表盘场景里的整体效果。

## 任务完成：持续保持 <100ms 查询性能

经过优化，无论数据集增长多少，仪表盘查询现在都能在 **100ms 以内**完成——即便在中等规格的硬件上。秘诀是什么？让查询始终作用于小而稳定、预聚合过的数据。

尽管有 **40 亿+ 条 JSON 文档**、每月新增 **15 亿**条，我们的输入表依然紧凑：

| **场景** | **预聚合表** | **行数** | **大小** |
|---|---|---|---|
| **仪表盘 1：按小时的活动** | `events_per_hour_of_day` | 892 | 11.24 KiB |
| **仪表盘 2：事件类型排名** | `top_event_types` | 109 | 2.27 MiB |
| **仪表盘 3：被转发最多的帖子** | `reposts_per_post_top10_v2` | 10 | 2.35 KiB |

### 大规模下查询快的秘诀

技巧很简单：**永远不要扫描完整数据集，但永远保持最新**。
- **仪表盘 1 与 2**：**增量物化视图**实时持续更新预聚合表。
- **仪表盘 3**：**刷新式物化视图**只维护最相关的 top-N 结果。

这保证了仪表盘查询总跑在**小而稳定、且新鲜**的表上，与数据集增长无关。

### 从迟钝到敏捷：优化前后对比

| **仪表盘** | **基线查询** | **优化后查询** | **提速** | **内存下降** |
|---|---|---|---|---|
| **按小时的活动** | **44 秒**（775 MiB） | **6 ms**（186 KiB） | 约 7,300× | -99.97% 内存 |
| **事件类型排名** | **56 秒**（1 GiB） | **7 ms**（16 MiB） | 约 8,000× | -98.4% 内存 |
| **被转发最多的帖子** | **37 秒**（45 GiB） | **3 ms**（45 KiB） | 约 12,300× | -99.99% 内存 |

### 给 ClickHouse 用户的最终要点

✅ 当预聚合数据与源表增长无关时，**增量物化视图**能保证快速响应。

✅ **刷新式物化视图**——通常与增量物化视图配对以提升效率——适用于仅靠增量物化视图得到的预聚合数据仍依赖源表增长的场景。它们通过维护小而稳定的 top-N 查询输入来平衡性能与新鲜度。

✅ **内存字典**为仪表盘提供实时元数据查找能力。

通过让输入表保持小、并与数据集增长解耦，ClickHouse 在任意规模下都能交付实时 JSON 分析的持续性能。

## 总结

- **核心思想一句话**：不要优化查询本身，而要优化查询的输入。让输入表的行数由「唯一键个数」决定，而不是由「历史数据总量」决定，延迟自然恒定。
- **两种物化视图分工明确**：增量物化视图实时跟随源表，适合聚合结果体积天然有界的场景（如按事件类型 × 小时的计数）；刷新式物化视图按固定间隔重算，适合需要 `ORDER BY ... LIMIT N` 这类有状态收敛的场景——增量视图做不到保留 top-N。
- **JSON 场景的两个真实坑**：其一，repost 事件只有 CID 没有正文，必须另建一张按 CID 排序的 `cid_to_text` 表才能高效点查；其二，ClickHouse 的 join 目前不会把左侧小结果集的谓词下推到右侧大表，手工改写子查询后 295 秒降到 3.68 秒。
- **内存量级比延迟更惊人**：45 GiB → 45 KiB 意味着原来那条基线查询根本无法多用户并发共享，而优化后的查询可以轻松挂在任意数量的仪表盘实例后面。
- **适用边界**：这套方案假设查询模式可枚举、聚合粒度可预先确定。如果仪表盘需要任意的 ad-hoc 切片，预聚合表会爆炸，此时应回到主键/排序键设计、projection 或跳过索引的方向；另外刷新式视图会带来固定的刷新间隔延迟（本例 10 分钟 → 实际观测到 5 秒级数据滞后），要求强实时的场景需另行权衡。
- **成本视角**：这些数字是在单节点 59 核 / 236 GiB 上取得的，且未启用 parallel replicas——也就是说，把「全表扫描」换成「小表扫描」带来的收益，比横向扩集群更直接。
