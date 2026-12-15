# 在 ClickHouse 中使用聚合组合器（Aggregate Combinators）

> 原文标题：Using Aggregate Combinators in ClickHouse
> 原文链接：https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states
> 发布日期：2023-02-08
> 原文作者：Denys Golotiuk

---

## 核心要点

- 聚合组合器是**后缀式**语法：`sumIf()`、`sumArrayIf()`、`avgDistinctIf()`，把 `If` / `Array` / `Distinct` / `Resample` / `Map` / `ForEach` / `State` / `Merge` 等能力直接拼在聚合函数名后面。
- `If` 组合器替代 `WHERE` 的价值在于**一次扫描算出多维指标**：一个 `SELECT` 里可同时出 `countIf()`、`sumIf()`、`avgIf()`，而 `WHERE` 只能留下单一子集。
- `Distinct` 让 `avgDistinct(toHour(create_time))` 只在去重后的 2 个值上求平均（13.5），而不去重时是全部 100 行（13.74）。
- `Resample(0, 500, 100)(toInt16(total_amount))` 把数据按 `0–500`、步长 `100` 切成 5 组；`arrayZip()` + `arrayJoin()` 可把结果展开成表格。
- 聚合状态比原始数据省空间：100 万条整数占 **3.82 MiB**，其 `uniqState` 只占 **245.62 KiB**，约 15 倍差距；配合 `AggregatingMergeTree` 与 `sumState()`/`sumMerge()` 可把「聚合」变成可持久化、可再合并的列。
- 空结果集的默认行为可被改写：`avg()` 返回 `nan`，`avgOrDefault()` 返回 `0`，`countOrNull()` 返回 `NULL` 并把返回类型变成 `Nullable`。

## 导读

聚合组合器（aggregate combinator）是 ClickHouse 对聚合函数的一层正交扩展：你的表结构不变，靠改查询就把「条件聚合」「数组聚合」「去重聚合」「分桶聚合」「状态聚合」全部表达出来。这篇 2023 年的文章按使用场景逐个演示：先讲怎么把组合器拼到函数名上，再用 `payments`、`article_reads`、`page_loads`、`vectors` 四张示例表覆盖 `If`、`Distinct`、`Resample`、`OrDefault`/`OrNull`、`Array`、`Map`、`ForEach`、`State`/`Merge`。读完你能判断某个需求到底该改表还是改查询，并知道组合器可以叠加（`sumArrayIfOrNull`）以及叠加时的参数顺序规律。

---

![Aggregate combinators v02.png](https://clickhouse.com/uploads/Aggregate_combinators_v02_9640ac5144.png)

ClickHouse 不仅支持标准聚合函数，还支持大量[更高级的聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/)以覆盖大多数分析场景。除了聚合函数，ClickHouse 还提供[聚合组合器（aggregate combinators）](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/)，这是对查询能力的强大扩展，能覆盖海量需求。

组合器可以扩展并混搭聚合，以适配各种各样的数据结构。这项能力让我们可以**适配查询而不是适配表**，从而回答即使最复杂的问题。

在这篇博客里，我们探索聚合组合器，以及它们如何有可能简化你的查询、避免对数据做结构性改动。

## 如何使用组合器

使用组合器要做两件事。第一，选一个想用的聚合函数，比如我们需要一个 `sum()` 函数。第二，挑一个当前场景需要的组合器，比如我们需要 [`If`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-if) 组合器。在查询里，就是把组合器加到函数名上：

```sql
SELECT sumIf(...)
```

更有用的特性是，我们可以在单个函数里组合任意多个组合器：

```sql
SELECT sumArrayIf(...)
```

这里我们把 `sum()` 函数与 [`Array`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-array) 和 `If` 组合器拼在了一起：

![sumArrayIf.png](https://clickhouse.com/uploads/sum_Array_If_2dbf550274.png)

这个具体的例子可以让我们对一个数组列的内容做条件求和。

下面来看一些可以用组合器的实际场景。

> 💡 **译注**：组合器之所以用「后缀」而非「新函数」，是因为 ClickHouse 把聚合函数和组合器当作两个正交维度：前者决定「怎么算」（sum/avg/uniq/quantile），后者决定「算哪些值、以什么形态算」（条件、数组、去重、分桶、状态）。正交组合让 N 个聚合函数 × M 个组合器只产生 N×M 种写法而不必真的实现 N×M 个函数，也让优化器能分别处理这两层语义——这也是为什么 `sumArrayIfOrNull` 这种四层叠加仍然可用，而不需要官方为它单独写一个实现。

## 给聚合加上条件

有时我们需要按特定条件聚合数据。与其用 `WHERE` 子句，不如用 [`If`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-if) 组合器，把条件作为组合后函数的最后一个参数：

![how sumIf works](https://clickhouse.com/uploads/3_1a8fcdd660.png)

假设我们有一张用户支付表，结构如下（已用[样例数据](https://gist.github.com/gingerwizard/a24d0057367dbd9b7e4e36e26522a30a)填充）：

```sql
CREATE TABLE payments
(
    `total_amount` Float,
    `status` ENUM('declined', 'confirmed'),
    `create_time` DateTime,
    `confirm_time` DateTime
)
ENGINE = MergeTree
ORDER BY (status, create_time)
```

假设我们想拿到总消费金额，但只统计支付已确认的记录，即 `status="confirmed"`：

```sql
SELECT sumIf(total_amount, status = 'confirmed') FROM payments

┌─sumIf(total_amount, equals(status, 'declined'))─┐
│                               10780.18000793457 │
└─────────────────────────────────────────────────┘
```

条件语法和 `WHERE` 子句完全一致。
再看一个例子：统计已确认支付的总额，但要求 `confirm_time` 比 `create_time` 晚 1 分钟以上：

```sql
SELECT sumIf(total_amount, (status = 'confirmed') AND (confirm_time > (create_time + toIntervalMinute(1)))) AS confirmed_and_checked
FROM payments

┌─confirmed_and_checked─┐
│     11195.98991394043 │
└───────────────────────┘
```

使用条件式 `If` 相比标准 `WHERE` 子句的主要优势，是**可以为不同条件计算多个聚合值**。我们也可以把任何可用的[聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/)配上组合器，比如 `countIf()`、`avgIf()` 或 `quantileIf()`——任意一个都行。把这些能力拼起来，我们就能在单个请求里对多个条件、多个函数做聚合：

```sql
SELECT
    countIf((status = 'confirmed') AND (confirm_time > (create_time + toIntervalMinute(1)))) AS num_confirmed_checked,
    sumIf(total_amount, (status = 'confirmed') AND (confirm_time > (create_time + toIntervalMinute(1)))) AS confirmed_checked_amount,
    countIf(status = 'declined') AS num_declined,
    sumIf(total_amount, status = 'declined') AS dec_amount,
    avgIf(total_amount, status = 'declined') AS dec_average
FROM payments

┌─num_confirmed_checked─┬─confirmed_checked_amount─┬─num_declined─┬────────dec_amount─┬───────dec_average─┐
│                    39 │        11195.98991394043 │           50 │ 10780.18000793457 │ 215.6036001586914 │
└───────────────────────┴──────────────────────────┴──────────────┴───────────────────┴───────────────────┘
```

## 只对唯一值做聚合

统计唯一值数量是很常见的需求。ClickHouse 有几种做法：用 `COUNT(DISTINCT col)`（等价于 [uniqExact](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniqexact/#agg_function-uniqexact)），或者在估算值够用时用 [`uniq()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniq/)。但有时我们想拿某个列去重后的值再喂给别的聚合函数。这时可以用 [`Distinct`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-distinct) 组合器：

![Distinct combinator](https://clickhouse.com/uploads/4_39ec84f26a.png)

一旦把 `Distinct` 加到聚合函数上，重复值就会被忽略：

```sql
SELECT
    countDistinct(toHour(create_time)) AS hours,
    avgDistinct(toHour(create_time)) AS avg_hour,
    avg(toHour(create_time)) AS avg_hour_all
FROM payments

┌─hours─┬─avg_hour─┬─avg_hour_all─┐
│     2 │     13.5 │        13.74 │
└───────┴──────────┴──────────────┘
```

这里 `avg_hour` 只基于两个去重后的值计算，而 `avg_hour_all` 基于表中全部 `100` 条记录计算。

### 组合 `Distinct` 与 `If`

由于组合器可以互相组合，我们可以把前面两个组合器一起用在 `avgDistinctIf` 函数上，处理更复杂的逻辑：

```sql
SELECT avgDistinctIf(toHour(create_time), total_amount > 400) AS avg_hour
FROM payments

┌─avg_hour─┐
│       13 │
└──────────┘
```

这会对 `total_amount` 大于 `400` 的记录，在其小时值的去重集合上求平均。

## 聚合前把数据切成组

除了看最小值/最大值，我们可能想先把数据分组，再分别计算每组的指标。这可以用 [`Resample`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-resample) 组合器解决。

它接收一个列、一个范围（start/stop）、以及你想切分数据的步长，然后为每组返回一个聚合值：

![Resample combinator](https://clickhouse.com/uploads/5_37b846a84c.png)

假设我们想把 `payments` 表的数据按 `total_amount` 从 `0`（最小值）到 `500`（最大值）以步长 `100` 切分。然后我们想知道每组有多少条记录、以及每组的平均总额：

```sql
SELECT
    countResample(0, 500, 100)(toInt16(total_amount)) AS group_entries,
    avgResample(0, 500, 100)(total_amount, toInt16(total_amount)) AS group_totals
FROM payments
FORMAT Vertical

Row 1:
──────
group_entries: [21,20,24,31,4]
group_totals:  [50.21238123802912,157.32600135803222,246.1433334350586,356.2583834740423,415.2425003051758]
```

这里 `countResample()` 统计每组内的记录数，`avgResample()` 计算每组的 `total_amount` 平均值。`Resample` 组合器接收用来切分的列名，作为组合后函数的最后一个参数。

注意 `countResample()` 只有一个参数（因为 `count()` 本身不需要参数），而 `avgResample()` 有两个参数（第一个是要计算平均值的列）。最后，我们必须用 `toInt16` 把 `total_amount` 转成整数，因为 `Resample` 组合器要求如此。

想拿到 `Resample()` 组合器的表格形式输出，可以用 [`arrayZip()`](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arrayzip) 和 [`arrayJoin()`](https://clickhouse.com/docs/en/sql-reference/functions/array-join/) 函数：

```sql
SELECT
    round(tp.2, 2) AS avg_total,
    tp.1 AS entries
FROM
(
    SELECT
      arrayJoin(arrayZip(countResample(0, 500, 100)(toInt16(total_amount)),
      avgResample(0, 500, 100)(total_amount, toInt16(total_amount)))) AS tp
    FROM payments
)

┌─avg_total─┬─entries─┐
│     50.21 │      21 │
│    157.33 │      20 │
│    246.14 │      24 │
│    356.26 │      31 │
│    415.24 │       4 │
└───────────┴─────────┘
```

这里我们把两个数组中对应位置的值组合成元组，再用 `arrayJoin()` 函数把结果数组展开成表。

## 控制空结果集下的聚合值

当结果集不含数据时，不同聚合函数的反应不一样。例如 `count()` 返回 `0`，而 `avg()` 会产生 `nan`。

我们可以用 [`OrDefault()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-ordefault) 和 [`OrNull()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-ornull) 组合器来控制这个行为。两者都改变空数据集下聚合函数的返回值：

- `OrDefault()` 会返回该函数的默认值，而不是 `nan`；
- `OrNull()` 会返回 `NULL`（同时把返回类型变成 [`Nullable`](https://clickhouse.com/docs/en/sql-reference/data-types/nullable/)）。

看下面的例子：

```sql
SELECT
    count(),
    countOrNull(),
    avg(total_amount),
    avgOrDefault(total_amount),
    sumOrNull(total_amount)
FROM payments
WHERE total_amount > 1000

┌─count()─┬─countOrNull()─┬─avg(total_amount)─┬─avgOrDefault(total_amount)─┬─sumOrNull(total_amount)─┐
│       0 │          ᴺᵁᴸᴸ │               nan │                          0 │                    ᴺᵁᴸᴸ │
└─────────┴───────────────┴───────────────────┴────────────────────────────┴─────────────────────────┘
```

如第一列所示，返回了零行。
注意 `countOrNull()` 返回的是 `NULL` 而不是 `0`，`avgOrDefault()` 给出的是 `0` 而不是 `nan`。

### 与其他组合器一起使用

和其他所有组合器一样，`orNull()` 和 `orDefault()` 也能与不同组合器一起使用，表达更复杂的逻辑：

```sql
SELECT
    sumIfOrNull(total_amount, status = 'declined') AS declined,
    countIfDistinctOrNull(total_amount, status = 'confirmed') AS confirmed_distinct
FROM payments
WHERE total_amount > 420

┌─declined─┬─confirmed_distinct─┐
│     ᴺᵁᴸᴸ │                  1 │
└──────────┴────────────────────┘
```

我们用 `sumIfOrNull()` 组合函数只统计被拒付的金额，并在空集上返回 `NULL`。
`countIfDistinctOrNull()` 则统计去重后的 `total_amount` 值，但只算满足指定条件的行。

## 聚合数组

ClickHouse 的 [Array 类型](https://clickhouse.com/docs/en/sql-reference/data-types/array)在用户中很受欢迎，因为它给表结构带来很大灵活性。为了高效操作 `Array` 列，ClickHouse 提供了一组[数组函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/)。为了简化 Array 类型上的聚合，ClickHouse 提供了 [`Array()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-array) 组合器。它把给定的聚合函数应用到数组列里的**每一个值**上，而不是作用于数组本身：

![Array combinator](https://clickhouse.com/uploads/6_1320d1a6ee.png)

假设我们有下面这张表（已用[样例数据](https://gist.github.com/gingerwizard/d08ccadbc9e5cf7ef1d392c47da6ebc9)填充）：

```sql
CREATE TABLE article_reads
(
    `time` DateTime,
    `article_id` UInt32,
    `sections` Array(UInt16),
    `times` Array(UInt16),
    `user_id` UInt32
)
ENGINE = MergeTree
ORDER BY (article_id, time)

┌────────────────time─┬─article_id─┬─sections─────────────────────┬─times────────────────────────────────┬─user_id─┐
│ 2023-01-18 23:44:17 │         10 │ [16,18,7,21,23,22,11,19,9,8] │ [82,96,294,253,292,66,44,256,222,86] │     424 │
│ 2023-01-20 22:53:00 │         10 │ [21,8]                       │ [30,176]                             │     271 │
│ 2023-01-21 03:05:19 │         10 │ [24,11,23,9]                 │ [178,177,172,105]                    │     536 │
...
```

这张表用来存储文章各章节的阅读数据。
当用户阅读一篇文章时，我们把读过的章节存入 `sections` 数组列，把对应的阅读时长存入 `times` 列：

我们用 `uniqArray()` 函数统计每篇文章被读过的唯一章节数，同时用 `avgArray()` 得到每章节的平均阅读时长：

```sql
SELECT
    article_id,
    uniqArray(sections) sections_read,
    round(avgArray(times)) time_per_section
FROM article_reads
GROUP BY article_id

┌─article_id─┬─sections_read─┬─time_per_section─┐
│         14 │            22 │              175 │
│         18 │            25 │              159 │
...
│         17 │            25 │              170 │
└────────────┴───────────────┴──────────────────┘
```

用 `minArray()` 和 `maxArray()` 函数可以拿到所有文章中的最小和最大阅读时长：

```sql
SELECT
    minArray(times),
    maxArray(times)
FROM article_reads

┌─minArray(times)─┬─maxArray(times)─┐
│              30 │             300 │
└─────────────────┴─────────────────┘
```

还可以用 [`groupUniqArray()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/groupuniqarray/) 函数配合 `Array()` 组合器，拿到每篇文章被读过的章节列表：

```sql
SELECT
    article_id,
    groupUniqArrayArray(sections)
FROM article_reads
GROUP BY article_id

┌─article_id─┬─groupUniqArrayArray(sections)───────────────────────────────────────┐
│         14 │ [16,13,24,8,10,3,9,19,23,14,7,25,2,1,21,18,12,17,22,4,6,5]          │
...
│         17 │ [16,11,13,8,24,10,3,9,23,19,14,7,25,20,2,1,15,21,6,5,12,22,4,17,18] │
└────────────┴─────────────────────────────────────────────────────────────────────┘
```

另一个常用函数是 `any()`，它在聚合时返回任意一个列值，同样可以与 `Array` 组合：

```sql
SELECT
    article_id,
    anyArray(sections)
FROM article_reads
GROUP BY article_id

┌─article_id─┬─anyArray(sections)─┐
│         14 │                 19 │
│         18 │                  6 │
│         19 │                 25 │
│         15 │                 15 │
│         20 │                  1 │
│         16 │                 23 │
│         12 │                 16 │
│         11 │                  2 │
│         10 │                 16 │
│         13 │                  9 │
│         17 │                 20 │
└────────────┴────────────────────┘
```

### 把 `Array` 与其他组合器一起用

`Array` 组合器可以和任何其他组合器一起使用：

```sql
SELECT
    article_id,
    sumArrayIfOrNull(times, length(sections) > 8)
FROM article_reads
GROUP BY article_id

┌─article_id─┬─sumArrayOrNullIf(times, greater(length(sections), 8))─┐
│         14 │                                                  4779 │
│         18 │                                                  3001 │
│         19 │                                                  NULL │
...
│         17 │                                                 14424 │
└────────────┴───────────────────────────────────────────────────────┘
```

我们用 `sumArrayIfOrNull()` 函数统计读过超过八个章节的文章的总阅读时长。注意读过的章节从不超过八篇的那些文章返回的是 `NULL`，因为我们也用了 `OrNull()` 组合器。

如果把数组函数和组合器一起用，还能处理更高级的场景：

```sql
SELECT
    article_id,
    countArray(arrayFilter(x -> (x > 120), times)) AS sections_engaged
FROM article_reads
GROUP BY article_id

┌─article_id─┬─sections_engaged─┐
│         14 │               26 │
│         18 │               44 │
...
│         17 │               98 │
└────────────┴──────────────────┘
```

这里我们先用 [`arrayFilter`](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arrayfilterfunc-arr1-) 函数过滤 `times` 数组，去掉所有小于 120 秒的值。然后用 `countArray` 计算过滤后的时长个数（在我们的场景里就是「深度阅读」的章节数）。

### 聚合 Map

ClickHouse 里另一个强大的类型是 [Map](https://clickhouse.com/docs/en/sql-reference/data-types/map/)。和数组一样，我们可以用 [`Map()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-map) 组合器对这种类型做聚合。

假设我们有下面这张带 `Map` 列类型的表：

```sql
CREATE TABLE page_loads
(
    `time` DateTime,
    `url` String,
    `params` Map(String, UInt32)
)
ENGINE = MergeTree
ORDER BY (url, time)

┌────────────────time─┬─url─┬─params───────────────────────────────┐
│ 2023-01-25 17:44:26 │ /   │ {'load_speed':100,'scroll_depth':59} │
│ 2023-01-25 17:44:37 │ /   │ {'load_speed':400,'scroll_depth':12} │
└─────────────────────┴─────┴──────────────────────────────────────┘
```

我们可以用 `Map()` 组合器配合 `sum()` 和 `avg()`，拿到总加载时长和平均滚动深度：

```sql
SELECT
    sumMap(params)['load_speed'] AS total_load_time,
    avgMap(params)['scroll_depth'] AS average_scroll
FROM page_loads

┌─total_load_time─┬─average_scroll─┐
│             500 │           35.5 │
└─────────────────┴────────────────┘
```

`Map()` 组合器也可以与其他组合器一起用：

```sql
SELECT sumMapIf(params, url = '/404')['scroll_depth'] AS average_scroll FROM page_loads
```

## 聚合数组的对应位置

处理数组列还有一种方式：把两个数组中位置相同的值聚合起来，结果仍是一个数组。
这可以用于向量化数据（向量或矩阵），通过 [`ForEach()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-foreach) 组合器实现：

![ForEach combinator](https://clickhouse.com/uploads/7_b048be4d47.png)

假设我们有下面这张存向量的表：

```sql
SELECT * FROM vectors

┌─title──┬─coordinates─┐
│ first  │ [1,2,3]     │
│ second │ [2,2,2]     │
│ third  │ [0,2,1]     │
└────────┴─────────────┘
```

要计算平均坐标数组（向量），可以用 `avgForEach()` 组合函数：

```sql
SELECT avgForEach(coordinates) FROM vectors

┌─avgForEach(coordinates)─┐
│ [1,2,2]                 │
└─────────────────────────┘
```

这会要求 ClickHouse 对所有 `coordinates` 数组的第一个元素求平均，放进结果数组的第一个位置；然后对第二个、第三个元素重复同样的操作。

当然，与其他组合器一起使用也是支持的：

```sql
SELECT avgForEachIf(coordinates, title != 'second') FROM vectors

┌─avgForEachIf(coordinates, notEquals(title, 'second'))─┐
│ [0.5,2,2]                                             │
└───────────────────────────────────────────────────────┘
```

## 使用聚合状态

ClickHouse 允许操作中间聚合状态，而不只是最终结果值。
假设我们要统计唯一值数量，但不想把值本身存下来（因为占空间）。
这时可以用 `uniq()` 函数的 [`State()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-state) 组合器保存中间聚合状态，再用 [`Merge()`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-merge) 组合器计算实际值：

```sql
SELECT uniqMerge(u)
FROM
(
    SELECT uniqState(number) AS u FROM numbers(5)
    UNION ALL
    SELECT uniqState(number + 1) AS u FROM numbers(5)
)

┌─uniqMerge(u)─┐
│            6 │
└──────────────┘
```

这里第一个子查询返回 `1...5` 这些数字的唯一计数状态，第二个子查询返回 `2...6` 的同样状态。父查询再用 `uniqMerge()` 函数合并这些状态，得到我们见过的所有唯一数字的数量：

![uniqState() and uniqMerge() examples](https://clickhouse.com/uploads/1_d266654aa7.png)

为什么要这么做？很简单，因为聚合状态占用的空间远小于原始数据。当我们想把这个状态存到磁盘上时，这一点尤其重要。例如，对于 100 万个整数，`uniqState()` 数据占用的空间比原始数据小 15 倍：

```sql
SELECT
    table,
    formatReadableSize(total_bytes) AS size
FROM system.tables
WHERE table LIKE 'numbers%'

┌─table─────────┬─size───────┐
│ numbers       │ 3.82 MiB   │ <- we saved 1 million ints here
│ numbers_state │ 245.62 KiB │ <- we save uniqState for 1m ints here
└───────────────┴────────────┘
```

ClickHouse 提供了 [`AggregatingMergeTree`](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree/) 表引擎来存储聚合状态，并在主键上自动合并它们。下面为前面例子里的每日支付聚合数据建一张表：

```sql
CREATE TABLE payments_totals
(
    `date` Date,
    `total_amount` AggregateFunction(sum, Float)
)
ENGINE = AggregatingMergeTree
ORDER BY date
```

我们用 `AggregateFunction` 类型告诉 ClickHouse：这里要存的是聚合总额的状态，而不是标量值。写入时需要用 `sumState` 函数插入聚合状态：

```sql
INSERT INTO payments_totals SELECT
    date(create_time) AS date,
    sumState(total_amount)
FROM payments
WHERE status = 'confirmed'
GROUP BY date
```

最后，查询结果值需要用 `sumMerge()` 函数：

```sql
┌─sumMerge(total_amount)─┐
│     12033.219916582108 │
└────────────────────────┘
```

{{< figure src="/images/posts/clickhouse/blog-0063-aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states/01-flow.svg" caption="聚合状态的写入与查询路径：明细行先被 sumState() 折叠成可合并的中间状态写入 AggregatingMergeTree，后台 merge 合并这些状态，查询时再用 sumMerge() 求出标量结果——省下的空间正是「不保留明细，只保留足够再合并的状态」换来的。" >}}

> **Note**：ClickHouse 还提供了一种基于[物化视图（materialized views）](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)使用聚合表引擎的简便方式。另外 ClickHouse 还提供了 [SimpleState](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-simplestate) 组合器，它是某些聚合函数（如 `sum`、`min`）的优化版本。

## 总结

- **组合器是正交能力，不是新函数**：`sum`、`avg`、`uniq`、`quantile` 等聚合函数都能接 `If`、`Array`、`Distinct`、`Resample`、`Map`、`ForEach`、`State`、`Merge`、`OrDefault`、`OrNull`，且可以叠加到四层以上（如 `sumArrayIfOrNull`）。原文给出的判断是：聚合组合器为 ClickHouse 中任意数据结构上的分析查询带来近乎无限的可能性。
- **该改查询的时候不要改表**：条件聚合、数组内聚合、去重聚合都只是查询写法问题，不需要为每个需求加列、加表或预计算新字段。这是原文反复强调的收益——「适配查询而不是适配表」。
- **`If` 对比 `WHERE` 的取舍在「一次扫描出多个指标」**：单指标时两者性能相当，只有当你要在同一个 `SELECT` 里同时对多个子集算 `count`/`sum`/`avg` 时，`If` 才省掉多次扫描。
- **组合器的参数顺序是「函数自己的参数在前，组合器的参数在后」**：`avgResample(0,500,100)(total_amount, toInt16(total_amount))` 里前面是聚合函数的列、后面是 `Resample` 需要的切分列；`count` 无参数所以只有一个。写错顺序是最常见的报错来源。
- **`State`/`Merge` 是 ClickHouse 增量聚合的地基**：配合 `AggregatingMergeTree` + `AggregateFunction` 列类型，写侧用 `sumState()`、读侧用 `sumMerge()`，中间状态由后台 merge 合并。100 万整数的 `uniqState` 只占 245.62 KiB（原始数据 3.82 MiB），这是把「聚合」变成可持久化列的性价比来源；不过原文也提醒，`AggregatingMergeTree` 之上的物化视图才是更省事的落地方式，`SimpleState` 则只适用于 `sum`、`min` 这类简单聚合。
- **空集的默认值差异容易被忽略**：`avg()` 返回 `nan` 会让下游图表或告警出现脏值，`count()` 返回 `0` 又掩盖了「查询根本没匹配到数据」这件事。用 `OrDefault()` 拿类型默认值、用 `OrNull()` 拿 `NULL`（并把类型变成 `Nullable`），选哪个取决于你希望下游区分「零」还是「没有数据」。
