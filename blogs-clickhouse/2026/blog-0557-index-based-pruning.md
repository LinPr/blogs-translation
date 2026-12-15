# ClickHouse 中基于索引的裁剪

> 原文标题：Index-based pruning in ClickHouse
> 原文链接：https://clickhouse.com/blog/index-based-pruning
> 发布日期：2026-05-26
> 原文作者：Mark Needham

---

## 核心要点

- 最快的分析查询就是读数据最少的查询。ClickHouse 提供三种基于索引的裁剪手段：主键索引、轻量投影（lightweight projection）、skip index。
- 主键索引为每个 granule（默认 8192 行）存一条首行键值：在 2.43 亿行表上按 `postcode1 LIKE 'CR%'` 过滤，只读了 **235/29751** 个 granule、169 万行，耗时 **15 毫秒**。
- 只过滤主键的第二个列（`postcode2`）会退化到 generic exclusion search：扫 1.688 万个 granule、1.388 亿行，耗时 **787 毫秒**，慢 50 倍。
- 轻量投影（ClickHouse 25.6 引入，26.1 提供新语法）只存排序键加 `_part_offset`，不复制整行；给 `district` 加投影后，同一查询从 428 毫秒降到 23 毫秒，提升 **94%**。
- 多个轻量投影可以组合：`district` + `date` 两个投影各自的匹配行集取交集，比只用其中任何一个都快（52ms vs 67ms / 347ms）。
- minmax 类型的 skip index 不复制列值，但要求索引列与主键相关；本例加在 `price` 上仅把扫描行数减半、耗时改善约 23%。

## 导读

这篇文章用一份英国房产成交数据集（2.43 亿行）实测 ClickHouse 的三种索引裁剪机制，回答的是「什么时候该用哪一个」。作者先讲清每种结构的物理形态——主键索引每个 granule 一条、轻量投影只存排序键与指针、minmax 索引每个 granule 存一对最小/最大值——再用同一份数据跑出可对比的数字。读完之后你应该能判断：过滤条件落在排序键前缀上就用主键；落在非主键列上就用轻量投影，还能把多个投影叠起来取交集；只有在目标列与主键相关时，skip index 才值得加。

最快的分析查询，就是读数据最少的查询。我们知道这话我们说很多遍了，但那只是因为它是真的！

ClickHouse 有若干种方式来实现这件事。这篇博客里，我们会用一份英国房产成交数据集，走一遍三种基于索引的裁剪技术——让你清楚知道什么时候该抓哪一个。

{{< figure src="/images/posts/clickhouse/blog-0557-index-based-pruning/01-flow.svg" caption="三种裁剪技术的分工：主键索引负责排序键前缀、轻量投影负责非主键列、skip index 补充与主键相关的列，每一层都在缩小要读的 granule 数。" >}}

## 裁剪技术之一：主键索引 {#pruning_technique_1_primary_index}

第一种裁剪技术是主键，这是你建表时最早学到的东西之一。一张表的主键决定了数据在 data part 内部的排序顺序。

表 part 由 granule 组成，每个 granule 默认包含 8192 行。ClickHouse 的主键索引存储的是[每个 granule 第一行的主键列值](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#the-primary-index-has-one-entry-per-granule)。

下图中，数据按主键 `C1` 排序，行被组织进 granule（`g1` 到 `g4`）。为清晰起见，图中每个 granule 只用 3 行。主键索引存的是每个 granule 的第一个值，即 `g1` 的 10、`g2` 的 20，以此类推。

![](https://clickhouse.com/uploads/pruning_001_767cab4175.png)

主键索引使得整个 granule 可以在被读取之前就被跳过，依据是对主键的过滤条件。例如对包含 `WHERE C1 > 60` 的查询，`g1` 和 `g2` 两个 granule 会借助索引被裁剪，只读剩下的数据。

## 裁剪技术之二：轻量投影 {#pruning_technique_2_lightweight_projections}

下一种裁剪技术是[轻量投影](https://clickhouse.com/blog/projections-secondary-indices)，它最早在 [ClickHouse 25.6](https://clickhouse.com/blog/clickhouse-release-25-06#filtering-by-multiple-projections) 中引入，并在 [ClickHouse 26.1](https://clickhouse.com/blog/clickhouse-release-26-01#new-syntax-for-indexing-projections) 里获得了更友好的语法。

ClickHouse 里的投影是自动维护的、隐藏的表副本，以不同的排序顺序存放，因此也就有不同的主键。这些替代布局能加速那些能从该顺序中获益的查询。代价是投影会在磁盘上重复基表的数据。

轻量投影的行为类似二级索引，但不复制整行。它不存完整的数据副本，只存自己的排序键加上指回基表的 `_part_offset` 指针。这大幅降低了存储开销，但也意味着任何其他要返回的列都必须从基表读取。

我们更新一下示意图，加一个建在 `C2` 上的轻量投影，来看看它是怎么工作的：

![](https://clickhouse.com/uploads/pruning_002_5dd07dd9ad.png)

对于不在主键中的列上的过滤条件，例如 `WHERE C2 > 900`，ClickHouse 可以使用轻量投影——它存下排好序的投影键（`C2`）值加上 `_part_offset` 值，并提供自己的主键索引（②），从而让针对投影键的过滤条件也能裁剪 granule。

## 裁剪技术之三：Skip index {#pruning_technique_3_skip_indexes}

最后一种技术是 [skip index](https://clickhouse.com/docs/optimize/skipping-indexes)。其中一种是 minmax 索引，它为每个 granule 记录某一列的最小值和最大值。

Minmax 索引在 ClickHouse 中已经支持五年多了，不过我们最近新增了一项能力：可以为表中某一特定类型的每一列自动创建这类索引。

相比轻量投影，minmax 索引的优势是它不在磁盘上复制列值。但需要注意，应用 minmax 索引的列必须要与主键有一定相关性，否则索引无法有效裁剪数据。

下图中，minmax 索引（③）记录每个 granule 中 `C3` 的最小值与最大值。

![](https://clickhouse.com/uploads/pruning_003_9950c00fa2.png)

对于像 `WHERE C3 > 600` 这样的过滤条件，`g1` 到 `g3` 都能被跳过，因为它们的最大值低于 600，因此只需要读 `g4`。

## 实战裁剪：英国房产数据集 {#pruning_in_action}

现在我们对每种裁剪技术都有了高层理解，接下来在真实数据集上把它们用起来。我们将使用[英国房产价格数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)，其中包含英国的房产成交明细。

所有查询都在一台 64GB 内存的 Apple Mac M2 Max 上执行。

### 接入英国房产数据集

先建表：

```sql
CREATE OR REPLACE TABLE uk_price_paid
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

主键（除非另行指定，否则与 order by 语句相同）是 `(postcode1, postcode2, addr1, addr2)`。

表建好之后，我们接入数据：

```sql
INSERT INTO uk_price_paid
SELECT *
FROM file('uk_all.parquet');
```

我是先从 `pp-complete.csv` 导入数据（[按文档所述](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid#preprocess-import-data)），再导出成 Parquet，得到 `uk_all.parquet` 的。

执行插入查询的输出如下：

```bash
30452463 rows in set. Elapsed: 5.366 sec. Processed 30.45 million rows, 170.44 MB (5.68 million rows/s., 31.76 MB/s.)
Peak memory usage: 774.00 MiB.
```

这个数据集有 3000 万行，按 ClickHouse 的标准算小的。我们可以通过多次导入同一个 Parquet 来增加数据量，但有个更快的方法：使用 [`ATTACH PARTITION`](https://clickhouse.com/docs/sql-reference/statements/alter/partition#attach-partitionpart)。

下面的命令会复制表中的所有 part，从而让数据量翻倍：

```sql
ALTER TABLE uk_price_paid
ATTACH PARTITION ID 'all'
FROM uk_price_paid;
```

我跑了好几次，以便有足够的数据量可用。作为参考，下面是连续跑三次的输出：

```shell
0 rows in set. Elapsed: 0.167 sec.

0 rows in set. Elapsed: 0.458 sec.

0 rows in set. Elapsed: 0.412 sec.
```

我们可以用下面的查询返回表中的记录数：

```sql
SELECT count()
FROM uk_price_paid;
```

```shell
┌───count()─┐
│ 243619704 │ -- 243.62 million
└───────────┘

1 row in set. Elapsed: 0.001 sec.
```

### 按主键索引过滤

先写一个在主键上过滤的查询。下面的查询返回 Croydon（伦敦的一个郊区）卖出的房产数量以及平均成交价：

```sql
SELECT postcode1, count(), avg(price)
FROM uk_price_paid
WHERE postcode1 LIKE 'CR%'
GROUP BY ALL
ORDER BY count() DESC
SETTINGS
  output_format_pretty_single_large_number_tip_threshold=0,
  use_query_condition_cache=0;
```

执行该查询的输出如下：

```shell
┌─postcode1─┬─count()─┬─────────avg(price)─┐
│ CR0       │  573952 │  264860.4016363738 │
│ CR2       │  219464 │ 287568.45715014765 │
│ CR4       │  192912 │ 218234.12212822426 │
│ CR3       │  155304 │  306863.8307319837 │
│ CR8       │  147880 │  373809.7425480119 │
│ CR7       │  141152 │  211355.8734413965 │
│ CR5       │  123112 │ 355812.51777243486 │
│ CR6       │   47920 │  384279.0923205342 │
│ CR9       │     352 │ 12324871.113636363 │
│ CR24      │      16 │              25000 │
└───────────┴─────────┴────────────────────┘
```

```shell
10 rows in set. Elapsed: 0.030 sec.

10 rows in set. Elapsed: 0.015 sec.

10 rows in set. Elapsed: 0.021 sec.
```

最佳查询时间是 15 毫秒，对于一张 2 亿多条记录的表来说不算差。

如果给查询加上 `EXPLAIN indexes=1, pretty=1, compact=1` 前缀，就能看到查询计划：

```shell
    ┌─explain─────────────────────────────────────────────┐
 1. │ Output: postcode1, count(), avg(price)              │
 2. │                                                     │
 3. │ Sorting (Sorting for ORDER BY)                      │
 4. │ └──Aggregating                                      │
 5. │    └──ReadFromMergeTree (default.uk_price_paid)     │
 6. │          Indexes:                                   │
 7. │            PrimaryKey                               │
 8. │              Keys:                                  │
 9. │                postcode1                            │
10. │              Condition: (postcode1 in ['CR', 'CS')) │
11. │              Parts: 36/36                           │
12. │              Granules: 235/29751                    │
13. │              Search Algorithm: binary search        │
14. │            Ranges: 36                               │
    └─────────────────────────────────────────────────────┘
```

第 12 行显示，查询引擎只需处理 29751 个 granule 中的 235 个（不到 1%）就能跑完这个查询。

我们可以查询 `system.query_log` 表，看看实际处理了多少行：

```sql
SELECT event_time, query, read_rows
FROM system.query_log
WHERE type = 'QueryFinish' AND query NOT LIKE '%query_log%'
ORDER BY event_time DESC
LIMIT 1
FORMAT Vertical;
```

```shell
Row 1:
──────
event_time: 2026-04-09 10:37:22
query:      SELECT postcode1, count(), avg(price)...
read_rows:  1687552 -- 1.69 million
```

我们的查询在潜在的 2.43 亿行中只读了 160 万行，可以说主键索引在减少读取数据量方面干得不错。

当过滤的是主键中的多个列、且它们构成整个键的前缀时，主键索引同样有效。

我们的主键是 `(postcode1, postcode2, addr1, addr2)`，所以比如同时过滤 `postcode1` 和 `postcode2` 会很快。

```sql
SELECT postcode1, postcode2, count(), avg(price)
FROM uk_price_paid
WHERE postcode1 LIKE 'CR%' AND postcode2 LIKE '4%'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
SETTINGS
  output_format_pretty_single_large_number_tip_threshold=0,
  use_query_condition_cache=0;
```

```shell
┌─postcode1─┬─postcode2─┬─count()─┬─────────avg(price)─┐
│ CR4       │ 4FD       │    2496 │ 136439.84935897434 │
│ CR4       │ 4FF       │    2056 │ 111415.15953307394 │
│ CR4       │ 4FE       │    1376 │  98730.37790697675 │
│ CR4       │ 4LT       │    1320 │ 104595.98787878788 │
│ CR0       │ 4UX       │    1240 │ 118912.51612903226 │
│ CR8       │ 4DZ       │    1200 │             103860 │
│ CR0       │ 4TX       │    1184 │ 110415.50675675676 │
│ CR0       │ 4HB       │    1152 │ 162919.75694444444 │
│ CR0       │ 4FG       │    1144 │  230394.2097902098 │
│ CR0       │ 4GA       │    1032 │ 211535.29457364342 │
└───────────┴───────────┴─────────┴────────────────────┘

10 rows in set. Elapsed: 0.015 sec. Processed 638.98 thousand rows, 3.30 MB (42.27 million rows/s., 218.59 MB/s.)
Peak memory usage: 3.92 MiB.
```

这个查询在 2.43 亿行中只处理了 63 万余行。

而只过滤 `postcode2`——它属于主键，但不是第一个键列——就不那么高效了：

```sql
SELECT postcode1, postcode2, count(), avg(price)
FROM uk_price_paid
WHERE postcode2 LIKE '4%'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
SETTINGS
  output_format_pretty_single_large_number_tip_threshold=0,
  use_query_condition_cache=0;
```

```shell
┌─postcode1─┬─postcode2─┬─count()─┬─────────avg(price)─┐
│ TR8       │ 4LX       │    3328 │  67047.70913461539 │
│ CR4       │ 4FD       │    2496 │ 136439.84935897434 │
│ SS16      │ 4TY       │    2328 │  85003.52233676976 │
│ NR29      │ 4NW       │    2328 │ 36411.996563573884 │
│ SS16      │ 4TQ       │    2184 │  88534.72161172162 │
│ SS16      │ 4TD       │    2160 │  67603.75925925926 │
│ BS4       │ 4EY       │    2104 │ 100474.69201520912 │
│ RG22      │ 4UR       │    2096 │  143119.3893129771 │
│ BB11      │ 4JZ       │    2096 │  29956.74427480916 │
│ LS1       │ 4ES       │    2088 │  256009.9655172414 │
└───────────┴───────────┴─────────┴────────────────────┘

10 rows in set. Elapsed: 0.787 sec. Processed 138.82 million rows, 572.89 MB (176.47 million rows/s., 728.26 MB/s.)
Peak memory usage: 146.53 MiB.
```

它现在扫了 1.388 亿行，返回结果慢了 50 倍。如果对查询做 explain，会看到如下输出：

```shell
    ┌─explain───────────────────────────────────────────────────────────┐
 1. │ Expression (Project names)                                        │
 2. │   Limit (preliminary LIMIT)                                       │
 3. │     Sorting (Sorting for ORDER BY)                                │
 4. │       Expression ((Before ORDER BY + Projection))                 │
 5. │         Aggregating                                               │
 6. │           Expression (Before GROUP BY)                            │
 7. │             Expression ((WHERE + Change column names to column id⋯│
 8. │               ReadFromMergeTree (default.uk_price_paid)           │
 9. │               Indexes:                                            │
10. │                 PrimaryKey                                        │
11. │                   Keys:                                           │
12. │                     postcode2                                     │
13. │                   Condition: (postcode2 in ['4', '5'))            │
14. │                   Parts: 11/11                                    │
15. │                   Granules: 16950/29744                           │
16. │                   Search Algorithm: generic exclusion search      │
17. │                 Ranges: 7066                                      │
    └───────────────────────────────────────────────────────────────────┘

```

查询引擎能用主键排除掉接近一半的 granule（第 15 行），但第 16 行显示它用的是 [generic exclusion search 算法](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#generic-exclusion-search-algorithm)。

该算法的效率取决于 `postcode2` 列与其前一个键列 `postcode1` 之间的基数差异。文档里有逐步示例，但结论是：当前驱列基数较低时算法高效，基数较高时就没那么高效了。

下一节我们来看，对于完全不在主键中的列，如何更高效地过滤。

### 按轻量投影过滤

按主键索引过滤是最佳技术，在建表时确保按你最常过滤的列来排序数据，是个应该记住的好习惯。

但我们也常常想按其他列查询。比如，我们想找出 `district = 'BURNLEY'` 时按 town 分组的房产成交数量：

```sql
SELECT town, count(), round(avg(price)) AS avgPrice, argAndMax(date, price)
FROM uk_price_paid
WHERE district = 'BURNLEY'
GROUP BY ALL
ORDER BY count() DESC LIMIT 10
SETTINGS
    use_query_condition_cache = 0;
```

```shell
┌─town─────────┬─count()─┬─avgPrice─┬─argAndMax(date, price)──┐
│ BURNLEY      │  485808 │    84552 │ ('2020-03-01',68945000) │
│ NELSON       │     200 │    67794 │ ('2004-12-10',170000)   │
│ ACCRINGTON   │     120 │    61303 │ ('2022-11-30',223995)   │
│ COLNE        │      88 │    68455 │ ('2000-12-21',185000)   │
│ ROSSENDALE   │      40 │   124490 │ ('2007-09-10',237000)   │
│ BARNOLDSWICK │      32 │    26488 │ ('1999-06-04',38000)    │
│ BLACKBURN    │      32 │    56500 │ ('2004-09-24',78000)    │
│ BLACKPOOL    │      24 │    40833 │ ('1999-07-23',44000)    │
│ PRESTON      │       8 │   221995 │ ('2022-12-09',221995)   │
│ CLITHEROE    │       8 │   250000 │ ('2020-07-16',250000)   │
└──────────────┴─────────┴──────────┴─────────────────────────┘
```

多次运行该查询的输出如下：

```shell
10 rows in set. Elapsed: 0.428 sec. Processed 240.96 million rows, 480.72 MB (562.98 million rows/s., 1.12 GB/s.)
Peak memory usage: 841.37 KiB.

10 rows in set. Elapsed: 0.466 sec. Processed 219.79 million rows, 438.38 MB (471.16 million rows/s., 939.77 MB/s.)
Peak memory usage: 852.86 KiB.

10 rows in set. Elapsed: 0.481 sec. Processed 207.87 million rows, 414.50 MB (432.32 million rows/s., 862.05 MB/s.)
Peak memory usage: 844.83 KiB.
```

为了回答这个查询，查询引擎几乎要处理数据集中的全部行。

我们给 `district` 列加一个轻量投影，看看能不能提升性能：

```sql
ALTER TABLE uk_price_paid
ADD PROJECTION by_district INDEX district TYPE basic;
```

我们把这个投影物化，方便立刻使用：

```sql
ALTER TABLE uk_price_paid
MATERIALIZE PROJECTION by_district
SETTINGS mutations_sync=1;
```

```shell
0 rows in set. Elapsed: 14.480 sec.
```

现在带上投影再跑这个查询：

```sql
SELECT town, count(), round(avg(price)) AS avgPrice, argAndMax(date, price)
FROM uk_price_paid
WHERE district = 'BURNLEY'
GROUP BY ALL
ORDER BY count() DESC LIMIT 10
SETTINGS
    use_query_condition_cache = 0,
    optimize_use_projections = 1;
```

`optimize_use_projections` 默认是启用的，这里写出来只是为了完整。把它关掉，投影就不会被使用。用它来做个理智检查、确认投影真的生效，很有用！

上面这个查询的耗时如下：

```shell
10 rows in set. Elapsed: 0.023 sec.

10 rows in set. Elapsed: 0.056 sec.

10 rows in set. Elapsed: 0.046 sec.
```

对于 `BURNLEY` 这个查询，在 `district` 列上用轻量投影把查询时间从 428 毫秒降到 23 毫秒，提升 94%。

现在我们看看底下发生了什么。我最初给查询加了前面用过的同一个 explain 子句：

```sql
EXPLAIN indexes=1, pretty=1, compact= 1
SELECT town, count(), round(avg(price)) AS avgPrice, argAndMax(date, price)
FROM uk_price_paid
WHERE district = 'BURNLEY'
GROUP BY ALL
ORDER BY count() DESC LIMIT 10
SETTINGS
    use_query_condition_cache = 0,
    optimize_use_projections = 1;
```

```shell
┌─explain─────────────────────────────────────────────────┐
│ Output: town, count(), avgPrice, argAndMax(date, price) │
│                                                         │
│ Limit (preliminary LIMIT)                               │
│ └──Sorting (Sorting for ORDER BY)                       │
│    └──Aggregating                                       │
│       └──ReadFromMergeTree (default.uk_price_paid)      │
│             Indexes:                                    │
│               PrimaryKey                                │
│                 Condition: true                         │
│                 Parts: 6/6                              │
│                 Granules: 29741/29741                   │
│               Ranges: 6                                 │
└─────────────────────────────────────────────────────────┘
```

这个输出帮不上忙，因为它只包含带主键索引信息的基础查询计划。我们还需要加上 `projections=1`，投影分析才会出现在输出里：

```sql
EXPLAIN indexes=1, projections=1, pretty=1, compact= 1
SELECT town, count(), round(avg(price)) AS avgPrice, argAndMax(date, price)
FROM uk_price_paid
WHERE district = 'BURNLEY'
GROUP BY ALL
ORDER BY count() DESC LIMIT 10
SETTINGS
    use_query_condition_cache = 0,
    optimize_use_projections = 1,
    output_format_pretty_max_value_width=65,
    output_format_pretty_row_numbers=1;
```

```shell
   ┌─explain───────────────────────────────────────────────────────────┐
 1. │ Output: town, count(), avgPrice, argAndMax(date, price)           │
 2. │                                                                   │
 3. │ Limit (preliminary LIMIT)                                         │
 4. │ └──Sorting (Sorting for ORDER BY)                                 │
 5. │    └──Aggregating                                                 │
 6. │       └──ReadFromMergeTree (default.uk_price_paid)                │
 7. │             Indexes:                                              │
 8. │               PrimaryKey                                          │
 9. │                 Condition: true                                   │
10. │                 Parts: 11/11                                      │
11. │                 Granules: 29744/29744                             │
12. │               Ranges: 11                                          │
13. │             Projections:                                          │
14. │               Name: by_district                                   │
15. │                 Description: Projection has been analyzed and wil⋯│
16. │                 Condition: (district in ['BURNLEY', 'BURNLEY'])   │
17. │                 Search Algorithm: binary search                   │
18. │                 Parts: 11                                         │
19. │                 Marks: 72                                         │
20. │                 Ranges: 11                                        │
21. │                 Rows: 589824                                      │
22. │                 Filtered Parts: 0                                 │
    └───────────────────────────────────────────────────────────────────┘
```

我们逐段看这里发生了什么，先从 **Indexes** 部分开始：

主键索引对这个查询帮不上忙——第 9 行的 `Condition: true` 意味着它没有应用任何过滤，所以全部 11 个 part（第 10 行）和 29744 个 granule（第 11 行）都必须考虑。

接着看 **Projections** 部分：

* 第 22 行的 `Filtered Parts: 0` 表明没有任何 part 能被整体排除，也就是说 `BURNLEY` 出现在全部 11 个 part 里。
* 第 19 行把搜索范围收窄到 72 个 granule（或称 mark）。
* 每个 granule 默认包含 8192 行，于是得到第 21 行的计数（72 * 8192 = 589824）。
* 这 72 个 granule 分布在 11 个 part 中（第 18 行）；由于 `BURNLEY` 的行在每个 part 内是连续存储的，因此每个 part 对应一个连续区间——总共 11 个区间（第 20 行）。

下表列出了成交数比 Burnley 更多与更少的几个 district，各自在有投影和无投影时的时间：

| District | 匹配行数 | 无投影（ms） | 有投影（ms） | 提升 |
| :---: | :---: | :---: | :---: | :---: |
| BIRMINGHAM | 3,543,672 | 341 | 82 | 76% |
| SHEFFIELD | 1,975,368 | 368 | 44 | 88% |
| CROYDON | 1,448,472 | 364 | 48 | 86% |
| WAKEFIELD | 1,322,216 | 382 | 50 | 87% |
| WIRRAL | 1,301,168 | 358 | 39 | 89% |
| SOUTHWARK | 999,432 | 367 | 30 | 92% |
| SUTTON | 875,872 | 361 | 45 | 87% |

> 我分别在有投影和无投影的情况下各跑了三次查询，取最低耗时。

可以看到，使用投影后这些 district 的查询时间都至少改善了 75%。

轻量投影有个很棒的特性：可以把它们组合起来，实现跨多个独立排序顺序的行级过滤。
例如，我们可以再给 `date` 列加一个轻量投影：

```sql
ALTER TABLE uk_price_paid
ADD PROJECTION by_date INDEX date TYPE basic;

ALTER TABLE uk_price_paid
MATERIALIZE PROJECTION by_date
SETTINGS mutations_sync=1;
```

一个同时按 `district` 和 `date` 过滤的查询（比如找出 2023 年 1 月在曼彻斯特成交的房产）会同时用到这两个轻量投影：

```sql
SELECT town,
       count(),
       round(avg(price)) AS avgPrice,
       argAndMax(date, price)
FROM uk_price_paid
WHERE (district = 'MANCHESTER') AND (date BETWEEN '2023-01-01' AND '2023-01-31')
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
SETTINGS
    use_query_condition_cache = 0,
    optimize_use_projections = 1;
```

```shell
┌─town───────┬─count()─┬─avgPrice─┬─argAndMax(date, price)─┐
│ MANCHESTER │    3656 │   266818 │ ('2023-01-13',3000000) │
│ SALFORD    │      24 │   341667 │ ('2023-01-31',670000)  │
└────────────┴─────────┴──────────┴────────────────────────┘
```

该查询的 explain 输出如下：

```shell
    ┌─explain───────────────────────────────────────────────────────────┐
 1. │ Output: town, count(), avgPrice, argAndMax(date, price)           │
 2. │                                                                   │
 3. │ Limit (preliminary LIMIT)                                         │
 4. │ └──Sorting (Sorting for ORDER BY)                                 │
 5. │    └──Aggregating                                                 │
 6. │       └──ReadFromMergeTree (default.uk_price_paid)                │
 7. │             Indexes:                                              │
 8. │               PrimaryKey                                          │
 9. │                 Condition: true                                   │
10. │                 Parts: 11/11                                      │
11. │                 Granules: 29744/29744                             │
12. │               Ranges: 11                                          │
13. │             Projections:                                          │
14. │               Name: by_district                                   │
15. │                 Description: Projection has been analyzed and wil⋯│
16. │                 Condition: (district in ['MANCHESTER', 'MANCHESTE⋯│
17. │                 Search Algorithm: binary search                   │
18. │                 Parts: 11                                         │
19. │                 Marks: 247                                        │
20. │                 Ranges: 11                                        │
21. │                 Rows: 2023424                                     │
22. │                 Filtered Parts: 0                                 │
23. │               Name: by_date                                       │
24. │                 Description: Projection has been analyzed and wil⋯│
25. │                 Condition: and((date in (-Inf, 19388]), (date in ⋯│
26. │                 Search Algorithm: binary search                   │
27. │                 Parts: 11                                         │
28. │                 Marks: 71                                         │
29. │                 Ranges: 11                                        │
30. │                 Rows: 581632                                      │
31. │                 Filtered Parts: 0                                 │
    └───────────────────────────────────────────────────────────────────┘
```

每个投影各自算出在其过滤条件下匹配哪些 part 与 granule，最终从基表要读的行集是两者的交集。

为了分别与合并地观察两个轻量投影的影响，我们建几张额外的表，每张只保留其中一个轻量投影。

首先，`uk_price_paid_by_date` 只保留 `by_date` 轻量投影：

```bash
CREATE TABLE uk_price_paid_by_date
CLONE AS uk_price_paid;

ALTER TABLE uk_price_paid_by_date
DROP PROJECTION by_district;
```

而 `uk_price_paid_by_district` 只保留 `by_district` 轻量投影：

```bash
CREATE TABLE uk_price_paid_by_district
CLONE AS uk_price_paid;

ALTER TABLE uk_price_paid_by_district
DROP PROJECTION by_date;
```

现在我们拿之前那个「2023 年 1 月在曼彻斯特成交的房产」查询对每张表各跑一遍。每张表跑三次，记录最低耗时与处理行数：

| 表 | 查询时间（ms） | 处理行数 |
| ----- | :---: | :---: |
| `uk_price_paid` | 52 | 224 万 |
| `uk_price_paid_by_district` | 67 | 803 万 |
| `uk_price_paid_by_date` | 347 | 2.4346 亿 |

只靠 `by_date` 轻量投影其实看不到多少改善。尽管这个投影把匹配行缩小到大约 50 万行（2023 年 1 月成交的房产），但这些行散布在基表的全部 2.43 亿行里，查询引擎仍要访问大部分数据才能把它们取出来，再按 `district` 过滤到 Manchester。

我们可以用下面的查询来验证上面的观察：算出要扫描多少个 granule 才能找到 2023 年 1 月成交的全部匹配行：

```bash
SELECT
    uniqExact((_part, intDiv(_part_offset, 8192))) AS granulesWithMatchingRows,
    (
        SELECT sum(marks)
        FROM system.parts
        WHERE (`table` = 'uk_price_paid_by_date') AND active
    ) AS totalGranules,
    round((granulesWithMatchingRows / totalGranules) * 100, 2) AS pct
FROM uk_price_paid_by_date
WHERE (date >= '2023-01-01') AND (date <= '2023-01-31');
```

```shell
┌─granulesWithMatchingRows─┬─totalGranules─┬──pct─┐
│                    29724 │         29755 │ 99.9 │
└──────────────────────────┴───────────────┴──────┘
```

为了找到匹配行，我们要扫 29724 个 granule，约 243,499,008 行（29724 * 8192）。

再看另一个例子：这次按日期更严格地过滤、按 district 更宽松地过滤。下面的查询找出 2023 年 2 月 1 日在 Manchester、Birmingham、Sutton 和 Wirral 的房产成交：

```bash
SELECT town,
       count(),
       round(avg(price)) AS avgPrice,
       argAndMax(date, price)
FROM uk_price_paid
WHERE (district IN ('MANCHESTER', 'BIRMINGHAM', 'SUTTON', 'WIRRAL'))
AND (date = '2023-02-01')
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
SETTINGS
    use_query_condition_cache = 0,
    optimize_use_projections = 1;
```

同样，对每张表各跑三次，记录最低耗时与处理行数：

| 表 | 查询时间（ms） | 处理行数 |
| ----- | :---: | :---: |
| `uk_price_paid` | 85 | 5892 万 |
| `uk_price_paid_by_district` | 352 | 2.0767 亿 |
| `uk_price_paid_by_date` | 99 | 7585 万 |

这一次 `by_date` 的过滤效果比 `by_district` 更好，但两个轻量投影协同工作时性能最佳。

### 按 minmax 索引过滤

我们最后一种裁剪技术是 minmax 索引，它是 skip index 的一种。提醒一下：任何加了 skip index 的列都必须与主键相关，否则索引不会有效。

我们给 `price` 列加一个 minmax 索引，以便更高效地按价格过滤。价格与邮编有松散的相关性，因为同一地理区域的房产往往在相近的价格区间成交：伦敦那些昂贵的邮编（SW1、W1）集中在高端，而乡村邮编则集中在低端。这意味着查询引擎在按价格检索时应该能跳过 granule。

可以用下面的查询加 minmax 索引：

```bash
ALTER TABLE uk_price_paid
ADD INDEX price_minmax price TYPE minmax GRANULARITY 1;
```

我们把这个索引物化，方便立刻使用：

```sql
ALTER TABLE uk_price_paid
MATERIALIZE INDEX price_minmax
SETTINGS mutations_sync=1;
```

接下来写一个查询，找出成交价超过 1000 万英镑的房产最多的 district：

```sql
SELECT
    district,
    count(),
    formatReadableQuantity(avg(price)) AS avgPrice
FROM uk_price_paid
WHERE price > 10000000
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
SETTINGS use_query_condition_cache = 0,
         use_skip_indexes = 1;
```

> `use_skip_indexes` 设置默认为 true，但我们可以把它关掉来观察 skip index 的影响。

执行查询的结果如下：

```shell
┌─district───────────────┬─count()─┬─avgPrice──────┐
│ CITY OF WESTMINSTER    │   13880 │ 32.61 million │
│ KENSINGTON AND CHELSEA │    7120 │ 19.22 million │
│ CAMDEN                 │    3616 │ 34.78 million │
│ CITY OF LONDON         │    2448 │ 50.09 million │
│ TOWER HAMLETS          │    2392 │ 43.70 million │
│ MANCHESTER             │    1752 │ 24.71 million │
│ SOUTHWARK              │    1712 │ 37.31 million │
│ BIRMINGHAM             │    1520 │ 27.66 million │
│ ISLINGTON              │    1504 │ 35.81 million │
│ LEEDS                  │    1328 │ 24.94 million │
└────────────────────────┴─────────┴───────────────┘
```

我在没有 skip index（`use_skip_indexes=0`）的情况下跑了三次：

```shell
10 rows in set. Elapsed: 0.347 sec. Processed 243.62 million rows, 1.09 GB (701.77 million rows/s., 3.13 GB/s.)
Peak memory usage: 6.21 MiB.

10 rows in set. Elapsed: 0.506 sec. Processed 243.62 million rows, 1.09 GB (481.02 million rows/s., 2.15 GB/s.)
Peak memory usage: 6.21 MiB.

10 rows in set. Elapsed: 0.390 sec. Processed 243.62 million rows, 1.09 GB (624.22 million rows/s., 2.78 GB/s.)
Peak memory usage: 6.21 MiB.
```

然后在有 skip index（`use_skip_indexes=1`）的情况下也跑了三次：

```shell
10 rows in set. Elapsed: 0.312 sec. Processed 116.41 million rows, 578.67 MB (373.50 million rows/s., 1.86 GB/s.)
Peak memory usage: 5.46 MiB.

10 rows in set. Elapsed: 0.306 sec. Processed 116.41 million rows, 578.67 MB (380.51 million rows/s., 1.89 GB/s.)
Peak memory usage: 5.46 MiB.

10 rows in set. Elapsed: 0.304 sec. Processed 116.41 million rows, 578.67 MB (382.48 million rows/s., 1.90 GB/s.)
Peak memory usage: 5.49 MiB.
```

没有 skip index 时最佳耗时是 234 毫秒，而有 skip index 时是 304 毫秒，原文称约为 23% 的提升。

> 💡 **译注**：这里原文的数字与它自己打印出来的实测结果对不上——上面三组无索引的耗时是 347/506/390 ms，有索引是 304/306/312 ms，最佳值应是 347 ms 对 304 ms，约 12% 的提升，而不是 234 ms 对 304 ms。译者按原文照译，但请以实测输出为准；这也说明读这类文章时，**表格里的汇总数字值得和原始输出核对一遍**。

带 skip index 的查询处理的行数大约只有一半。我们可以通过 explain 查询看出哪些数据被忽略了：

```sql
EXPLAIN indexes=1, projections=1, pretty=1, compact=1
```

输出如下：

```shell
   ┌─explain────────────────────────────────────────────────┐
 1. │ Output: district, count(), avgPrice                    │
 2. │                                                        │
 3. │ Limit (preliminary LIMIT)                              │
 4. │ └──Sorting (Sorting for ORDER BY)                      │
 5. │    └──Aggregating                                      │
 6. │       └──ReadFromMergeTree (default.uk_price_paid)     │
 7. │             Indexes:                                   │
 8. │               PrimaryKey                               │
 9. │                 Condition: true                        │
10. │                 Parts: 11/11                           │
11. │                 Granules: 29744/29744                  │
12. │               Skip                                     │
13. │                 Name: price_minmax                     │
14. │                 Description: minmax GRANULARITY 1      │
15. │                 Condition: (price in [10000001, +Inf)) │
16. │                 Parts: 11/11                           │
17. │                 Granules: 14214/29744                  │
18. │               Ranges: 6034                             │
    └────────────────────────────────────────────────────────┘
```

从第 17 行可以看到，skip index 排除了 1.5 万余个 granule。

> 💡 **译注**：为什么 minmax 的收益远不如前两种技术？因为它是**按 granule 打粗标签**：一个 granule 里有 8192 行，只要其中有任何一行的 `price > 1000 万`，这个 granule 就必须读。房产数据里高价房虽然集中在伦敦，但每个 granule 跨越多个成交记录，最大值几乎总是超过阈值——所以只能砍掉一半。相比之下，主键索引和轻量投影本身就是**排好序的**，一个 granule 内的键值是单调的，二分查找能精准定位区间。**索引能不能裁剪，取决于「值的有序性」，而不只是「有没有索引」。**

## 结论 {#conclusion}

这篇博客带我们走过了 ClickHouse 提供的三种基于索引的裁剪技术：主键索引、轻量投影、skip index。

主键索引是最强大的。你应该围绕最常用的过滤列来设计 `ORDER BY`。

轻量投影是在非主键列上过滤的好选择。组合多个投影能让 ClickHouse 对结果取交集，从而获得更好的裁剪效果。

最后，像 minmax 这样的 skip index 在目标列与主键相关时效果最好；没有这种相关性，它们帮不上什么忙。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-675-get-started-today-sign-up&utm_blogctaid=675)

---

## 总结

- **先设计 `ORDER BY`，再谈索引**：主键索引是唯一「免费」的裁剪手段（不额外占空间、不用物化），在 2.43 亿行上把查询压到 15 毫秒。按高频过滤列排序，是投入产出比最高的一步。
- **复合主键只有前缀管用**：`(postcode1, postcode2, addr1, addr2)` 上前缀过滤能裁到 235/29751 个 granule；只过滤 `postcode2` 就退化成 generic exclusion search，扫 1.688 万个 granule、慢 50 倍。基数差异越大，退化越明显。
- **轻量投影是「不复制整行」的二级索引**：只存排序键 + `_part_offset`，所以 `district` 这种非主键列的查询能从 428ms 降到 23ms（94%），而额外磁盘代价远小于传统投影。
- **多个投影取交集，而不是相加**：`district` + `date` 组合时，两个投影各自算匹配集再取交。但要注意单投影的收益取决于选择性——`by_date` 单独用在「2023 年 1 月」上几乎没用（99.9% 的 granule 都要读），因为它选出的行散布在整张表里。
- **skip index 需要相关性**：minmax 不复制列值，但受限于「每个 granule 一对 min/max」的粒度，本只能砍掉一半 granule；`price` 与邮编只是松散相关，所以收益有限。
- **用 `EXPLAIN` 验证，别靠感觉**：看 `Granules` 与 `Parts` 才知道裁剪是否生效；看投影要加 `projections=1`，只看 `indexes=1` 会漏掉投影分析。
