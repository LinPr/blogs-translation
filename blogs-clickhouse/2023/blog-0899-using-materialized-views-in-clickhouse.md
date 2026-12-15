# 在 ClickHouse 中使用物化视图

> 原文标题：Using Materialized Views in ClickHouse
> 原文链接：https://clickhouse.com/blog/using-materialized-views-in-clickhouse
> 发布日期：2023-01-19
> 原文作者：Denys Golotiuk

---

## 核心要点

- ClickHouse 的物化视图不是「缓存了一份查询结果」，而是**绑定在源表上的 INSERT 触发器**：每次有新数据块写入源表，就对这一个块跑一遍 `SELECT`，把结果写进目标表。
- 用 `SummingMergeTree` + 物化视图，把 1 亿行 Wikistat 数据的「按日统计热门项目」查询从 **15 秒压到 3 毫秒**（原文数据：14.869 秒 → 0.003 秒）。
- 需要 `min`/`max`/`avg` 这类聚合时用 `AggregatingMergeTree` + `AggregateFunction` 类型，写入端用 `*State()` 函数、查询端用 `*Merge()` 函数，同一查询从 8.97 秒降到 0.005 秒。
- 同一源表上的物化视图**按名字字母序**依次执行；每张源表建议控制在 10 个以内（最多个位数到几十个），否则插入性能会明显下降。
- 物化视图只感知源表的写入，**完全不知道 JOIN 外表的变化**，也不感知 `IN (SELECT ...)` 里引用的其他表——往被 JOIN 的表插数据不会触发任何回填。
- 压缩类场景（只留聚合结果）只有当聚合后行数减少 **至少 10 倍**时才划算；否则 ClickHouse 自身的编码与压缩已经足够。

## 导读

这篇文章回答一个很具体的问题：ClickHouse 里那些写在 SQL 注释里的物化视图，到底在什么时候、以什么粒度被触发，以及它能替你干哪些活。作者用 ClickHouse 公开的 Wikistat 数据集（约 10 亿行）从头走了一遍：先用 `SummingMergeTree` 做预聚合把查询从 15 秒降到 3 毫秒，再用 `AggregatingMergeTree` 加 `State`/`Merge` 组合器处理 min/max/avg，接着演示用物化视图做数据校验、坏数据分流、字段拼接等插入时加工。最后两节是踩坑重灾区——生产环境怎么安全地给已有数据建视图，以及为什么 JOIN 会让 INSERT 从毫秒级涨到 1.5 秒。读完你能判断什么场景该用物化视图、什么场景用物化列就够，以及为什么它「只是一个触发器」。

---

## 引言

在真实世界里，数据不仅要存下来，还要被处理。处理通常发生在应用侧，用 ClickHouse [现成的客户端库](https://clickhouse.com/docs/en/interfaces/third-party/client-libraries/)之一来做。但仍有一些关键的处理环节可以挪到 ClickHouse 内部，从而提升性能与数据的可管理性。ClickHouse 里做这件事最强大的工具之一就是[物化视图](https://clickhouse.com/docs/en/sql-reference/statements/create/view/#materialized-view)。本文探讨物化视图是什么，以及如何在 ClickHouse 中用它们来加速查询，同时完成数据转换、过滤与路由。

如果你想更深入了解物化视图，我们提供了一门免费的按需培训课程，见[这里](https://learn.clickhouse.com/visitor_catalog_class/show/1043451/)。

## 什么是物化视图？

物化视图是一种特殊的触发器：它在数据被插入时，把某个 `SELECT` 查询的结果存进一张目标表：

![materialized_view.png](https://clickhouse.com/uploads/materialized_view_5a321dc56d.png)

这在很多场景下都有用，但先看最流行的一种——让某些查询跑得更快。

{{< figure src="/images/posts/clickhouse/blog-0899-using-materialized-views-in-clickhouse/01-flow.svg" caption="物化视图的写入链路：源表收到的新数据块经触发器跑一次 SELECT，结果写进目标表，历史数据需要另外用 INSERT ... SELECT 回填。" >}}

> 💡 **译注**：把物化视图理解成「对过去数据的物化」是最常见的误解，它实际只对「未来的每一个 INSERT 块」生效。这带来两个直接后果：一是建视图**不会**自动回填历史数据，必须自己跑一次 `INSERT INTO … SELECT`；二是在 `INSERT` 之后、后台 merge 之前，目标表里同一主键可能存在多行未合并的记录，所以 `SummingMergeTree` 场景下查询要写 `sum()` 或 `FINAL`。同理，源表执行 `ALTER DELETE`、`TRUNCATE` 都不会传播到物化视图，两边会静默不一致。

## 快速示例

以 [Wikistat 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/wikistat/)里的 10 亿行为例：

```sql
CREATE TABLE wikistat
(
    `time` DateTime CODEC(Delta(4), ZSTD(1)),
    `project` LowCardinality(String),
    `subproject` LowCardinality(String),
    `path` String,
    `hits` UInt64
)
ENGINE = MergeTree
ORDER BY (path, time);

Ok.

INSERT INTO wikistat SELECT *
FROM s3('https://ClickHouse-public-datasets.s3.amazonaws.com/wikistat/partitioned/wikistat*.native.zst') LIMIT 1e9
```

假设我们经常查询某一天最热门的项目：

```sql
SELECT
    project,
    sum(hits) AS h
FROM wikistat
WHERE date(time) = '2015-05-01'
GROUP BY project
ORDER BY h DESC
LIMIT 10
```

这条查询在 [ClickHouse Cloud](https://clickhouse.com/cloud) 的开发实例上要花 15 秒：

```sql
┌─project─┬────────h─┐
│ en      │ 34521803 │
│ es      │  4491590 │
│ de      │  4490097 │
│ fr      │  3390573 │
│ it      │  2015989 │
│ ja      │  1379148 │
│ pt      │  1259443 │
│ tr      │  1254182 │
│ zh      │   988780 │
│ pl      │   985607 │
└─────────┴──────────┘

10 rows in set. Elapsed: 14.869 sec. Processed 972.80 million rows, 10.53 GB (65.43 million rows/s., 708.05 MB/s.)
```

如果这类查询很多，而我们需要 ClickHouse 给出亚秒级响应，就可以为它建一个物化视图：

```sql
CREATE TABLE wikistat_top_projects
(
    `date` Date,
    `project` LowCardinality(String),
    `hits` UInt32
)
ENGINE = SummingMergeTree
ORDER BY (date, project);

Ok.

CREATE MATERIALIZED VIEW wikistat_top_projects_mv TO wikistat_top_projects AS
SELECT
    date(time) AS date,
    project,
    sum(hits) AS hits
FROM wikistat
GROUP BY
    date,
    project;
```

这两条语句里：

* `wikistat_top_projects` 是用来保存物化视图结果的目标表名，
* `wikistat_top_projects_mv` 是物化视图本身（也就是触发器）的名字，
* 我们用了 [SummingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/summingmergetree/)，因为我们希望把每个日期/项目组合的 hits 汇总起来，
* `AS` 之后的所有内容，就是物化视图据以构建的查询。

物化视图可以建任意多个，但每个新物化视图都是一份额外的存储负载，所以总量要控制得合理，一张表的目标是 10 个以内。

现在用同一条查询，把 `wikistat` 表里的历史数据灌进物化视图的目标表：

```sql
INSERT INTO wikistat_top_projects SELECT
    date(time) AS date,
    project,
    sum(hits) AS hits
FROM wikistat
GROUP BY
    date,
    project
```

## 查询物化视图表

由于 `wikistat_top_projects` 本身就是一张表，ClickHouse SQL 的全部能力都能用在它身上：

```sql
SELECT
    project,
    sum(hits) hits
FROM wikistat_top_projects
WHERE date = '2015-05-01'
GROUP BY project
ORDER BY hits DESC
LIMIT 10

┌─project─┬─────hits─┐
│ en      │ 34521803 │
│ es      │  4491590 │
│ de      │  4490097 │
│ fr      │  3390573 │
│ it      │  2015989 │
│ ja      │  1379148 │
│ pt      │  1259443 │
│ tr      │  1254182 │
│ zh      │   988780 │
│ pl      │   985607 │
└─────────┴──────────┘

10 rows in set. Elapsed: 0.003 sec. Processed 8.19 thousand rows, 101.81 KB (2.83 million rows/s., 35.20 MB/s.)
```

注意 ClickHouse 生成同样的结果只花了 3 毫秒，而原查询要 15 秒。同时也要注意，这里仍然需要写 `GROUP BY`，因为 SummingMergeTree 引擎是异步的（这样能省资源、减少对查询处理的影响），有些值可能还没有被合并计算。

## 管理物化视图

物化视图可以用 `SHOW TABLES` 查询列出：

```sql
SHOW TABLES LIKE 'wikistat_top_projects_mv'

┌─name─────────────────────┐
│ wikistat_top_projects_mv │
└──────────────────────────┘
```

可以用 `DROP TABLE` 删除物化视图，但这只会删掉触发器本身：

```sql
DROP TABLE wikistat_top_projects_mv
```

如果目标表不再需要了，记得一并删掉：

```sql
DROP TABLE wikistat_top_projects
```

## 查看物化视图的磁盘占用

物化视图表的所有元数据和其他表一样，都在 system 数据库里。比如要查它的磁盘占用：

```sql
SELECT
    rows,
    formatReadableSize(total_bytes) AS total_bytes_on_disk
FROM system.tables
WHERE table = 'wikistat_top_projects'

┌──rows─┬─total_bytes_on_disk─┐
│ 15336 │ 37.42 KiB           │
└───────┴─────────────────────┘
```

## 更新物化视图中的数据

物化视图最强大的特性是：当数据通过 `SELECT` 语句写入源表时，目标表里的数据会自动更新：

![updating_materialized_view.png](https://clickhouse.com/uploads/updating_materialized_view_b90a9ac7cb.png)

所以我们不需要额外去刷新物化视图里的数据——一切由 ClickHouse 自动完成。假设我们往 `wikistat` 表插入新数据：

```sql
INSERT INTO wikistat
VALUES(now(), 'test', '', '', 10),
      (now(), 'test', '', '', 10),
      (now(), 'test', '', '', 20),
      (now(), 'test', '', '', 30);
```

现在查询物化视图的目标表，验证 `hits` 列是否被正确求和。我们用 [FINAL](https://clickhouse.com/docs/en/sql-reference/statements/select/from/#final-modifier) 修饰符，确保求和引擎返回的是汇总后的 hits，而不是尚未合并的独立行：

```sql
SELECT hits
FROM wikistat_top_projects
FINAL
WHERE (project = 'test') AND (date = date(now()))

┌─hits─┐
│   70 │
└──────┘

1 row in set. Elapsed: 0.005 sec. Processed 7.15 thousand rows, 89.37 KB (1.37 million rows/s., 17.13 MB/s.)
```

在生产环境中，大表要避免使用 `FINAL`，始终优先用 `sum(hits)` 代替。另外也可以看看 [optimize_on_insert](https://clickhouse.com/docs/en/operations/settings/settings/#optimize-on-insert) 这个设置项，它控制插入时数据如何合并。

## 用物化视图加速聚合

如上一节所示，物化视图是提升查询性能的一种手段。分析型查询里各种聚合都很常见，不只是上例中的 `sum()`。SummingMergeTree 适合保存数值的总和，但还有更高级的聚合，可以用 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree/) 引擎预先算好。

假设我们经常执行下面这类查询：

```sql
SELECT
    toDate(time) AS date,
    min(hits) AS min_hits_per_hour,
    max(hits) AS max_hits_per_hour,
    avg(hits) AS avg_hits_per_hour
FROM wikistat
WHERE project = 'en'
GROUP BY date
```

它给出指定项目每天 hits 的月度最小值、最大值和平均值：

```sql
┌───────date─┬─min_hits_per_hour─┬─max_hits_per_hour─┬──avg_hits_per_hour─┐
│ 2015-05-01 │                 1 │             36802 │  4.586310181621408 │
│ 2015-05-02 │                 1 │             23331 │  4.241388590780171 │
│ 2015-05-03 │                 1 │             24678 │  4.317835245126423 │
...
└────────────┴───────────────────┴───────────────────┴────────────────────┘

38 rows in set. Elapsed: 8.970 sec. Processed 994.11 million rows
```

**注意，我们的原始数据本身已经按小时聚合过了。**

让我们用物化视图把这些聚合结果存下来，以便更快取用。聚合结果通过[状态组合器（state combinator）](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-state)来定义。状态组合器让 ClickHouse 保存聚合的内部状态，而不是最终的聚合结果。这样就可以在不保存全部原始记录的前提下使用聚合。做法很简单——建物化视图时用 `*State()` 函数，查询时用对应的 `*Merge()` 函数，就能拿到正确的聚合结果：

![aggregations_materialized_views.png](https://clickhouse.com/uploads/aggregations_materialized_views_eeca26badf.png)

示例里我们会用 `min`、`max` 和 `avg` 的状态。在新物化视图的目标表里，我们用 [`AggregateFunction`](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction/) 类型来存聚合状态而非具体值：

```sql
CREATE TABLE wikistat_daily_summary
(
    `project` String,
    `date` Date,
    `min_hits_per_hour` AggregateFunction(min, UInt64),
    `max_hits_per_hour` AggregateFunction(max, UInt64),
    `avg_hits_per_hour` AggregateFunction(avg, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (project, date);

Ok.

CREATE MATERIALIZED VIEW wikistat_daily_summary_mv
TO wikistat_daily_summary AS
SELECT
    project,
    toDate(time) AS date,
    minState(hits) AS min_hits_per_hour,
    maxState(hits) AS max_hits_per_hour,
    avgState(hits) AS avg_hits_per_hour
FROM wikistat
GROUP BY project, date
```

也给它灌一份数据：

```sql
INSERT INTO wikistat_daily_summary SELECT
    project,
    toDate(time) AS date,
    minState(hits) AS min_hits_per_hour,
    maxState(hits) AS max_hits_per_hour,
    avgState(hits) AS avg_hits_per_hour
FROM wikistat
GROUP BY project, date

0 rows in set. Elapsed: 33.685 sec. Processed 994.11 million rows
```

查询时，我们用对应的 `Merge` 组合器把值取出来：

```sql
SELECT
    date,
    minMerge(min_hits_per_hour) min_hits_per_hour,
    maxMerge(max_hits_per_hour) max_hits_per_hour,
    avgMerge(avg_hits_per_hour) avg_hits_per_hour
FROM wikistat_daily_summary
WHERE project = 'en'
GROUP BY date
```

注意我们得到了完全相同的结果，但快了几千倍：

```sql
┌───────date─┬─min_hits_per_hour─┬─max_hits_per_hour─┬──avg_hits_per_hour─┐
│ 2015-05-01 │                 1 │             36802 │  4.586310181621408 │
│ 2015-05-02 │                 1 │             23331 │  4.241388590780171 │
│ 2015-05-03 │                 1 │             24678 │  4.317835245126423 │
...
└────────────┴───────────────────┴───────────────────┴────────────────────┘

32 rows in set. Elapsed: 0.005 sec. Processed 9.54 thousand rows, 1.14 MB (1.76 million rows/s., 209.01 MB/s.)
```

任何[聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/)都可以配合 State/Merge 组合器，作为聚合型物化视图的一部分。

> 💡 **译注**：这里的关键不是「省了计算」，而是「省了 I/O 与扫描量」。`avgState` 存的不是一个浮点数，而是一对中间量——`sum` 与 `count` 的二进制状态；只有这样才能在多个数据块之间继续合并，同时保证结果与直接对原始数据求 `avg` 完全等价。如果目标表里存的是最终值（比如 `avg` 的十进制结果），那么新插入的一批数据只能整体再算一遍，而无法与历史状态合并——这就是必须用 `AggregateFunction` 类型加 `*Merge` 的原因。

## 压缩数据以优化存储

有些情况下我们只需要保存聚合后的数据，但写入是按事件逐条进行的。如果我们仍然需要最近几天的原始数据，而更早的历史只保留聚合结果就可以接受，那么可以把物化视图与源表上的 [TTL](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-ttl) 结合起来用。

为了优化存储空间，我们还可以显式声明列类型，确保[表结构是最优的](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)。假设我们只想为 `wikistat` 表里的每个 `path` 保存按月的聚合数据：

```sql
CREATE MATERIALIZED VIEW wikistat_monthly_mv TO
wikistat_monthly AS
SELECT
    toDate(toStartOfMonth(time)) AS month,
    path,
    sum(hits) AS hits
FROM wikistat
GROUP BY
    path,
    month
```

原始表（按小时存储数据）占用的磁盘空间是聚合后物化视图的 3 倍：

| **wikistat（原始表）** | **wikistat_daily（物化视图）** |
| --- | --- |
| 1.78GiB | 565.68 MiB |
| 10 亿行 | 约 2700 万行 |

**这里有一点很重要**：只有当聚合后行数至少减少 10 倍时，做压缩才划算。其他情况下，ClickHouse 强大的压缩与编码算法在不做任何聚合的前提下就能达到相当的存储效率。

现在我们有按月聚合的数据了，可以给原始表加一条 TTL 表达式，让数据在一周后被删除：

```sql
ALTER TABLE wikistat MODIFY TTL time + INTERVAL 1 WEEK
```

## 校验与过滤数据

物化视图另一个常见用法是在数据插入之后立刻处理。数据校验就是一个好例子。

![materialized_view_filter.png](https://clickhouse.com/uploads/materialized_view_filter_385e36a77d.png)

假设我们想把所有包含非法符号的 `path` 值过滤掉，再存进一张只含干净数据的表。表里这类值大约占 1%：

```sql
SELECT count(*)
FROM wikistat
WHERE NOT match(path, '[a-z0-9\\-]')
LIMIT 5

┌──count()─┐
│ 12168918 │
└──────────┘

1 row in set. Elapsed: 46.324 sec. Processed 994.11 million rows, 28.01 GB (21.46 million rows/s., 604.62 MB/s.)
```

要实现校验过滤，我们需要两张表——一张含全部数据，一张只含干净数据。物化视图的目标表扮演最终干净数据表的角色，源表则是过渡性的。我们可以像上一节那样用 TTL 把数据从源表里清掉，也可以把这张表的引擎改成 [Null](https://clickhouse.com/docs/en/engines/table-engines/special/null/)，它不保存任何数据（数据只会存在物化视图里）：

```sql
CREATE TABLE wikistat_src
(
    `time` DateTime,
    `project` LowCardinality(String),
    `subproject` LowCardinality(String),
    `path` String,
    `hits` UInt64
)
ENGINE = Null
```

现在用一条数据校验查询来建物化视图：

```sql
CREATE TABLE wikistat_clean AS wikistat;

Ok.

CREATE MATERIALIZED VIEW wikistat_clean_mv TO wikistat_clean
AS SELECT *
FROM wikistat_src
WHERE match(path, '[a-z0-9\\-]')
```

当我们插入数据时，`wikistat_src` 会保持为空：

```sql
INSERT INTO wikistat_src SELECT * FROM s3('https://ClickHouse-public-datasets.s3.amazonaws.com/wikistat/partitioned/wikistat*.native.zst') LIMIT 1000
```

确认源表是空的：

```sql
SELECT count(*)
FROM wikistat_src

┌─count()─┐
│       0 │
└─────────┘
```

但我们的 `wikistat_clean` 物化视图表现在只有合法行了：

```sql
SELECT count(*)
FROM wikistat_clean

┌─count()─┐
│      58 │
└─────────┘
```

另外 942 行（1000 - 58）在插入时就被校验语句排除了。

## 将数据路由到不同表

物化视图还可以用来按特定条件把数据路由到不同的表：

![routing_materialized_views.png](https://clickhouse.com/uploads/routing_materialized_views_d9c9303103.png)

例如，我们可能希望把非法数据路由到另一张表，而不是直接丢掉。这时我们再建一个物化视图，只是查询条件不同：

```sql
CREATE TABLE wikistat_invalid AS wikistat;

Ok.

CREATE MATERIALIZED VIEW wikistat_invalid_mv TO wikistat_invalid
AS SELECT *
FROM wikistat_src
WHERE NOT match(path, '[a-z0-9\\-]')
```

当同一张源表上挂多个物化视图时，它们按**字母序**依次处理。请记住每张源表上的物化视图不要超过几十个，否则插入性能会变差。

如果再次插入同样的数据，我们会在 `wikistat_invalid` 物化视图里看到 942 行非法数据：

```sql
SELECT count(*)
FROM wikistat_invalid

┌─count()─┐
│     942 │
└─────────┘
```

## 转换数据

由于物化视图基于查询结果，我们可以在 SQL 里用上 ClickHouse 函数的全部能力，把源值转换、丰富成更清晰的数据。快速示例：把 `project`、`subproject` 和 `path` 三列合并成一个 `page` 列，并把时间拆成 `date` 和 `hour` 两列：

```sql
CREATE TABLE wikistat_human
(
    `date` Date,
    `hour` UInt8,
    `page` String
)
ENGINE = MergeTree
ORDER BY (page, date);

Ok.

CREATE MATERIALIZED VIEW wikistat_human_mv TO wikistat_human
AS SELECT
    date(time) AS date,
    toHour(time) AS hour,
    concat(project, if(subproject != '', '/', ''), subproject, '/', path) AS page,
    hits
FROM wikistat
```

现在 `wikistat_human` 会随着写入实时填充转换后的数据：

```sql
┌───────date─┬─hour─┬─page──────────────────────────┬─hits─┐
│ 2015-11-08 │    8 │ en/m/Angel_Muñoz_(politician) │    1 │
│ 2015-11-09 │    3 │ en/m/Angel_Muñoz_(politician) │    1 │
└────────────┴──────┴───────────────────────────────┴──────┘
```

## 在生产环境中创建物化视图

源数据到达时，新数据会自动进入物化视图的目标表。但在生产环境中，为了让物化视图带上已有的历史数据，我们需要遵循几个简单的步骤：

1. 暂停对源表的写入。
2. 创建物化视图。
3. 把源表中的数据灌入目标表。
4. 恢复对源表的写入。

另一种做法是在建物化视图时指定一个未来的时间点：

```sql
CREATE MATERIALIZED VIEW mv TO target_table
AS SELECT …
FROM soruce_table WHERE date > `$todays_date`
```

其中 `$todays_date` 要替换成一个绝对日期。这样物化视图从明天起才开始触发，于是我们得等到明天，再用下面这条查询把历史数据灌进去：

```sql
INSERT INTO target_table
SELECT ...
FROM soruce_table WHERE date <= `$todays_date`
```

## 物化视图与 JOIN

既然物化视图基于 SQL 查询的结果，那么我们同样可以使用 JOIN 以及任何其他 SQL 特性。但 JOIN 要谨慎使用。

假设我们有一张表，存着 `wikistat` 数据集对应的页面标题：

```sql
CREATE TABLE wikistat_titles
(
    `path` String,
    `title` String
)
ENGINE = MergeTree
ORDER BY path
```

这张表里存着 path 对应的页面标题：

```sql
SELECT *
FROM wikistat_titles

┌─path─────────┬─title────────────────┐
│ Ana_Sayfa    │ Ana Sayfa - artist   │
│ Bruce_Jenner │ William Bruce Jenner │
└──────────────┴──────────────────────┘
```

现在我们可以建一个物化视图，按 `path` 的值把 `wikistat_titles` 表里的 `title` JOIN 进来：

```sql
CREATE TABLE wikistat_with_titles
(
    `time` DateTime,
    `path` String,
    `title` String,
    `hits` UInt64
)
ENGINE = MergeTree
ORDER BY (path, time);

Ok.

CREATE MATERIALIZED VIEW wikistat_with_titles_mv TO wikistat_with_titles
AS SELECT time, path, title, hits
FROM wikistat AS w
INNER JOIN wikistat_titles AS wt ON w.path = wt.path
```

注意我们用的是 `INNER JOIN`，所以灌完数据后只有那些在 `wikistat_titles` 表里有对应值的记录才会出现：

```sql
SELECT * FROM wikistat_with_titles LIMIT 5

┌────────────────time─┬─path──────┬─title──────────────┬─hits─┐
│ 2015-05-01 01:00:00 │ Ana_Sayfa │ Ana Sayfa - artist │    5 │
│ 2015-05-01 01:00:00 │ Ana_Sayfa │ Ana Sayfa - artist │    7 │
│ 2015-05-01 01:00:00 │ Ana_Sayfa │ Ana Sayfa - artist │    1 │
│ 2015-05-01 01:00:00 │ Ana_Sayfa │ Ana Sayfa - artist │    3 │
│ 2015-05-01 01:00:00 │ Ana_Sayfa │ Ana Sayfa - artist │  653 │
└─────────────────────┴───────────┴────────────────────┴──────┘
```

往 `wikistat` 表里插入一条新记录，看看新物化视图的表现：

```sql
INSERT INTO wikistat VALUES(now(), 'en', '', 'Ana_Sayfa', 123);

1 row in set. Elapsed: 1.538 sec.
```

注意这里的插入耗时很高——**1.538 秒**。我们能在 `wikistat_with_titles` 里看到这条新行：

```sql
SELECT *
FROM wikistat_with_titles
ORDER BY time DESC
LIMIT 3

┌────────────────time─┬─path─────────┬─title────────────────┬─hits─┐
│ 2023-01-03 08:43:14 │ Ana_Sayfa    │ Ana Sayfa - artist   │  123 │
│ 2015-06-30 23:00:00 │ Bruce_Jenner │ William Bruce Jenner │  115 │
│ 2015-06-30 23:00:00 │ Bruce_Jenner │ William Bruce Jenner │   55 │
└─────────────────────┴──────────────┴──────────────────────┴──────┘
```

但如果我们往 `wikistat_titles` 表里加数据会怎样？来看看：

```sql
INSERT INTO wikistat_titles
VALUES('Academy_Awards', 'Oscar academy awards');
```

尽管 `wikistat` 表里有对应的值，物化视图里却什么都不会出现：

```sql
SELECT *
FROM wikistat_with_titles
WHERE path = 'Academy_Awards'

0 rows in set. Elapsed: 0.003 sec.
```

这是因为物化视图只在它的**源表**收到插入时才触发。它只是源表上的一个触发器，对被 JOIN 的表一无所知。要注意这不只适用于 JOIN 查询，只要物化视图的 SELECT 语句里引用了外部表（比如 `IN SELECT`）都会如此。

在我们的例子里，`wikistat` 是物化视图的源表，而 `wikistat_titles` 是被 JOIN 的表：

![updates_materialized_view.png](https://clickhouse.com/uploads/updates_materialized_view_7f44013d64.png)

这就是为什么物化视图里什么都没出现——因为没有任何数据被插入到 `wikistat` 表。那我们往里插一条：

```sql
INSERT INTO wikistat VALUES(now(), 'en', '', 'Academy_Awards', 456);
```

就能在物化视图里看到新记录了：

```sql
SELECT *
FROM wikistat_with_titles
WHERE path = 'Academy_Awards'

┌────────────────time─┬─path───────────┬─title────────────────┬─hits─┐
│ 2023-01-03 08:56:50 │ Academy_Awards │ Oscar academy awards │  456 │
└─────────────────────┴────────────────┴──────────────────────┴──────┘
```

**要小心**，如上所示，与大表做 JOIN 会严重拖慢插入性能。可以考虑用[字典（dictionary）](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts/)作为更高效的替代方案。

## 小结

本文探讨了物化视图如何成为 ClickHouse 中提升查询性能、扩展数据管理能力的强大工具。你甚至可以在物化视图里使用 JOIN。当不需要聚合或过滤时，可以考虑用物化列作为一个快速的替代方案。

---

## 总结

- **它是触发器，不是缓存**：物化视图只在源表收到 INSERT 时，对**新写入的数据块**跑一次 `SELECT`。建视图不会回填历史，源表的删除/更新也不会传播过去，两边静默分叉。
- **选哪个引擎决定查询怎么写**：`SummingMergeTree` 适合求和，但它是异步合并的，查询时仍需 `sum()` 或 `FINAL`；`AggregatingMergeTree` + `AggregateFunction` 才能覆盖 `min`/`max`/`avg` 等任意聚合，写入用 `*State()`、查询用 `*Merge()`。
- **数量要节制**：每张源表建议 10 个物化视图以内，多视图按名字字母序串行执行，都会摊在 INSERT 的关键路径上。
- **两个性能陷阱**：JOIN 外表会让插入从毫秒级掉到秒级（示例中 1.538 秒），优先换字典；聚合压缩只有在行数减少 10 倍以上时才值得，否则不如直接依赖 ClickHouse 的编码与压缩。
- **校验与路由是低成本高回报的用法**：源表用 `Null` 引擎，两个物化视图分别接住合法与非法数据，等于在写入路径上免费做了一次分流，示例中 1000 行里 58 行合法、942 行被分流。
- 边界：如果既不需要聚合也不需要过滤，只是想在查询时少算几列，直接用**物化列**（`MATERIALIZED` 列）比建物化视图轻得多。
