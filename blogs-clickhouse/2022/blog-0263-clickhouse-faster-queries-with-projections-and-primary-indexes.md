# 超频你的 ClickHouse 查询

> 原文标题：Super charging your ClickHouse queries
> 原文链接：https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes
> 发布日期：2022-12-15
> 原文作者：Tom Schreiber

---

## 核心要点

- 同一个查询从 **0.044 秒（扫描 2764 万行）降到 0.005 秒（只读 8.19 万行）**，全部收益来自「把过滤列放进主键」——数据量级差不多的前提下，读的数据少了一个数量级以上。
- 主键只在 `ORDER BY` 定义的列上有序；`town = 'LONDON'` 这种谓词若不在主键里，ClickHouse 只能全表扫描，`postcode1/2, addr1, addr2` 这个主键对它完全无用。
- `optimize_read_in_order` 让 ClickHouse 顺着磁盘上已有的排序直接反向流块，省掉内存重排并支持 `LIMIT` 短路；关掉它，同一个查询要从磁盘流 **217 万行**而不是 8.19 万行。
- Projection 是自动化解决「多行序 + 增量聚合」的答案：它是一张隐藏表，与原表原子同步、由 ClickHouse 在查询时自动挑最优版本；聚合类 projection 的底层存储引擎会自动变成 `AggregatingMergeTree`。
- 把 `max_threads` 从 4 提到 20，同一个查询从 **0.070 秒降到 0.036 秒**（约 2 倍），但峰值内存从 31.01 MiB 涨到 49.49 MiB（约 40%），并行度不是线性收益。

## 导读

这是一篇 ClickHouse 查询加速的实操手册，把「为什么慢」和「怎么改」逐条对上。作者用同一个英国房价数据集（2764 万行）贯穿全文，先解释 ClickHouse 的稀疏主索引如何用类似二分查找的方式跳过数据块，再据此给出三条调优路径：让主键覆盖过滤字段、用 projection 预计算聚合与多行序、提高查询处理的并行度。每个结论后面都跟着可在 [sql.clickhouse.com](https://sql.clickhouse.com) 上复现的查询与真实耗时。读完你会知道慢查询的锅该归到「读太多数据」还是「处理太慢」，以及这两种情况分别该动哪个旋钮。

---

> 想了解 2026 年及以后 ClickHouse 查询优化的最新指引，请参阅 [The definitive guide to ClickHouse query optimization](https://clickhouse.com/resources/engineering/clickhouse-query-optimisation-definitive-guide?utm_medium=clickhouse&utm_source=blog&ref=clickhouse-faster-queries-with-projections-and-primary-indexes)。

## 引言

ClickHouse 是一个[极快](https://benchmark.clickhouse.com/)的关系型数据库管理系统，为实时分析而优化。尽管查询通常无需调优就已经足够快，我们仍然相信这样一条原则：一毫秒都不该被浪费！本文会给你一些加速 ClickHouse 查询的技巧，配上实战示例，让你的查询比以往更快。

## ClickHouse 查询处理速览

ClickHouse 里的表被设计成每秒接收数百万行插入，并存储非常巨大（数百 PB）的数据量。

ClickHouse 的快，通常是通过恰当利用表的（稀疏）[主索引](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes)来实现的——这能大幅限制 ClickHouse 需要从磁盘读取的数据量，并避免查询时对数据重新排序，而后者还能让带 `LIMIT` 子句的查询提前短路结束。

ClickHouse [主索引](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design#the-primary-index-has-one-entry-per-granule)的[设计](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design)基于[二分查找算法](https://en.wikipedia.org/wiki/Binary_search_algorithm)，它能高效地（[时间复杂度](https://en.wikipedia.org/wiki/Time_complexity) O(log2 n)）在一个有序数组里找到目标值的位置。

例如，考虑下图这个有序数组，用二分查找来找值 42。算法把目标值 42 与数组的中间元素比较。若两者不等，就排除掉目标不可能所在的那一半，再在剩下的一半里继续，同样取中间元素与目标值比较，如此重复，直到找到目标值：

![speed_01.png](https://clickhouse.com/uploads/speed_01_18537e0585.png)

用表的主索引在 ClickHouse 表里找行，道理完全一样。

表的行在磁盘上[按表的主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design#data-is-stored-on-disk-ordered-by-primary-key-columns)列[排序存储](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design#data-is-organized-into-granules-for-parallel-data-processing)。

基于这个行序，主索引（一个像上图那样的有序数组）[存储](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design#the-primary-index-has-one-entry-per-granule)表中每第 [8192](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#index_granularity) 行的主键列取值。

下图里我们假设有一张表，其中有个列 `numbers`，它同时也是主键列：

![speed_02.png](https://clickhouse.com/uploads/speed_02_c0badb49a2.png)

ClickHouse 的主索引不索引单行，而是索引行块（也就是所谓的 [granule](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design#data-is-organized-into-granules-for-parallel-data-processing)）。

有了这样的主索引，TB 乃至 PB 级的数据可以在（亚）秒级内被跳过并完成查找。

下图展示了 ClickHouse 通常如何执行一个查询：

![speed_03.png](https://clickhouse.com/uploads/speed_03_e81146e79a.png)

第 1 步：把相关表的主索引载入主内存。

第 2 步：[通常通过对索引条目做二分查找](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design/#the-primary-index-is-used-for-selecting-granules)，ClickHouse 选出那些可能包含满足查询 WHERE 子句的行的行块。

第 3 步：选中的行块被并行流入 ClickHouse 查询引擎做进一步处理，查询结果流式返回给调用方。

要加速 ClickHouse 里的这套查询执行流程，有三个主要的调节旋钮：

ClickHouse 需要从磁盘流入主内存的数据越少，查询执行就越快。所需流入的数据量可以通过 (1) 恰当利用主索引 和 (2) 预计算聚合 来最小化。

数据的流入与实际处理过程，可以通过 (3) 提高 ClickHouse 查询处理引擎内部的并行度 来加速。

## (1) 恰当利用主索引

先看看如何确保主索引被充分利用，以获得最优查询性能。

### 用索引最小化流入 ClickHouse 的数据量

作为贯穿全文的例子，我们用 [英国房产成交价教程](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/)里那张有 2764 万行的表。这个数据集在我们的 [sql.clickhouse.com](https://sql.clickhouse.com?query_id=6IDMHK3OMR1C97J6M9EUQS) 环境里可用。

我们跑一个查询，列出伦敦成交价最高的三笔房产所在的郡：

```sql
SELECT
    county,
    price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.044 sec. Processed 27.64 million rows, 44.21 MB (634.60 million rows/s., 1.01 GB/s.)
```

ClickHouse 在做全表扫描！

因为这张表的主索引对这个查询没法被恰当利用。

我们来看这张表的主键：

```sql
SHOW CREATE TABLE uk_price_paid

CREATE TABLE default.uk_price_paid
(
    `price` UInt32,
    `date` Date,
    `postcode1` LowCardinality(String),
    `postcode2` LowCardinality(String),
    `type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    `is_new` UInt8,
    `duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    `addr1` String,
    `addr2` String,
    `street` LowCardinality(String),
    `locality` LowCardinality(String),
    `town` LowCardinality(String),
    `district` LowCardinality(String),
    `county` LowCardinality(String),
    `category` UInt8
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/fb100991-4cae-4a92-995a-1ca11416879e/{shard}', '{replica}')
ORDER BY (postcode1, postcode2, addr1, addr2)
SETTINGS index_granularity = 8192

1 row in set. Elapsed: 0.001 sec.
```

表的 `ORDER BY` 子句决定了数据在磁盘上的排序方式，也决定了主索引的条目。`ORDER BY` 里的列是 `postcode1`、`postcode2`、`addr1` 和 `addr2`。

注意，如果没有通过 `PRIMARY KEY` 子句显式定义主键，ClickHouse 就用排序键（由 `ORDER BY` 子句定义）作为主键。

这对带 `town = 'LONDON'` 谓词的查询毫无帮助。

如果我们想显著加速这个按特定 town 过滤的示例查询，就需要一个为此优化的主索引。

一个[选项](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple#options-for-creating-additional-primary-indexes)是建第二张表，用不同的主键带来不同的行序。

因为一张表在磁盘上只能有一种物理顺序，我们必须把表数据复制到另一张表里。

我们建一张 schema 与原表相同、但主键不同的第二张表，并在两张表之间复制数据：

```sql
CREATE TABLE uk_price_paid_oby_town_price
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
    county LowCardinality(String),
    category UInt8
)
ENGINE = MergeTree
ORDER BY (town, price);

INSERT INTO uk_price_paid_oby_town_price
SELECT * FROM uk_price_paid;

0 rows in set. Elapsed: 13.033 sec. Processed 52.50 million rows, 2.42 GB (4.03 million rows/s., 185.58 MB/s.)
```

我们在第二张表上跑这个查询：

```sql
SELECT
    county,
    price
FROM uk_price_paid_oby_town_price
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.005 sec. Processed 81.92 thousand rows, 493.76 KB (15.08 million rows/s., 90.87 MB/s.)
```

好多了。

### 用索引避免重排序并启用短路

在上一个例子里，ClickHouse 不仅从磁盘流入的数据少得多，还额外应用了一层优化。

查询做的事是：

* 过滤出 `town = 'LONDON'` 的行
* 把匹配的行按 price 降序排序
* 取前三行

为此，ClickHouse 通常要：

* 用主索引选出可能包含 'London' 行的块，并从磁盘流入这些行
* 在主内存里按 price 排序这些行
* 把前三行作为结果流给调用方

但由于磁盘上的 'London' 行本就是按 price 有序存储的（见表的 DDL 里的 `ORDER BY` 子句），ClickHouse 完全可以在主内存里跳过重排序。

而且 ClickHouse 还能短路。它要做的只是以相反顺序从磁盘流入选中的行块，一旦流入满三行匹配（`town = 'LONDON'`）的行，查询就结束了。

这正是 [`optimize_read_in_order`](https://clickhouse.com/docs/en/operations/settings/settings/#optimize_read_in_order) 优化在这种情况下做的事——**避免行重排序**并启用**短路**。

这个优化默认开启。当我们通过 [EXPLAIN](https://clickhouse.com/company/events/query-performance-introspection) 检查该查询的逻辑查询计划时，能在计划底部看到 `ReadType: InReverseOrder`：

```sql
EXPLAIN actions = 1
SELECT
    county,
    price
FROM uk_price_paid_oby_town_price
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3


 Expression (Projection)
 Actions: INPUT :: 0 -> price UInt32 : 0
          INPUT :: 1 -> county LowCardinality(String) : 1
 Positions: 1 0
   Limit (preliminary LIMIT (without OFFSET))
   Limit 3
   Offset 0
     Sorting (Sorting for ORDER BY)
     Prefix sort description: price DESC
     Result sort description: price DESC
     Limit 3
       Expression (Before ORDER BY)
       Actions: INPUT :: 0 -> price UInt32 : 0
                INPUT :: 1 -> county LowCardinality(String) : 1
       Positions: 0 1
         Filter (WHERE)
         Filter column: equals(town, 'LONDON') (removed)
         Actions: INPUT :: 0 -> price UInt32 : 0
                  INPUT : 1 -> town LowCardinality(String) : 1
                  INPUT :: 2 -> county LowCardinality(String) : 2
                  COLUMN Const(String) -> 'LONDON' String : 3
                  FUNCTION equals(town :: 1, 'LONDON' :: 3) -> equals(town, 'LONDON') LowCardinality(UInt8) : 4
         Positions: 0 2 4
           ReadFromMergeTree (default.uk_price_paid_oby_town_price)
           ReadType: InReverseOrder
           Parts: 6
           Granules: 267

27 rows in set. Elapsed: 0.002 sec.
```

[`optimize_read_in_order`](https://clickhouse.com/docs/en/operations/settings/settings/#optimize_read_in_order) 设置可以通过查询的 `SETTINGS` 子句关掉。关掉之后，ClickHouse 会从磁盘流入 217 万行而不是 8.19 万行（仍比全表扫描好）。下图对比了两种情况下查询处理步骤的差异：

![speed_04.png](https://clickhouse.com/uploads/speed_04_7942a7d4b2.png)

用第二张不同行序的表还剩一个问题：让两张表保持同步。后文我们会讨论一个方便的解法。

## (2) 预计算聚合

我们执行一个聚合查询，列出平均成交价最高的三个英国郡：

```sql
SELECT
    county,
    avg(price)
FROM uk_price_paid
GROUP BY county
ORDER BY avg(price) DESC
LIMIT 3

┌─county──────────────────────────────┬─────────avg(price)─┐
│ WINDSOR AND MAIDENHEAD              │ 383843.17329304793 │
│ BOURNEMOUTH, CHRISTCHURCH AND POOLE │  383478.9135281004 │
│ GREATER LONDON                      │  376911.4824869095 │
└─────────────────────────────────────┴────────────────────┘

3 rows in set. Elapsed: 0.020 sec. Processed 26.25 million rows, 132.57 MB (1.33 billion rows/s., 6.69 GB/s.)
```

这个例子里 ClickHouse 在做全表扫描，因为查询要聚合表里所有现存的行。所以主索引没法用来减少从磁盘流入的数据量。

然而，如果我们能在一张单独的表中为现存全部 130 个英国郡预计算聚合值，并在原表数据变化时更新这张单独的表，那么（以额外磁盘空间为代价）流入的数据量可以大幅减少。

下图把这个想法可视化了：

![speed_05.png](https://clickhouse.com/uploads/speed_05_087f1266a5.png)

ClickHouse 有一个实现了这个想法、开箱即用的新特性：[Projections](https://clickhouse.com/blog/clickhouse-22-2-released/)！

## 用 projection 同时解决 (1) 和 (2)

一张 ClickHouse 表可以拥有（多个）[projection](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#projections)。

projection 是一张额外的（隐藏）表，会自动与原表保持同步。projection 可以拥有与原表不同的行序（因而不同的主索引），也可以自动、增量地预计算聚合值。

当查询针对原表时，ClickHouse 会（通过抽样主键）自动选择一张能产生同样正确结果、但需要读取数据量最少的表。我们在这里把这个概念可视化：

![speed_06.png](https://clickhouse.com/uploads/speed_06_b7fe19ed6f.png)

projection 与 [Materialized View](https://clickhouse.com/docs/en/sql-reference/statements/create/view#materialized-view) 有些相似——后者也允许增量聚合与多种行序。但与 Materialized View 不同，projection 是原子更新的，并与主表保持一致，由 ClickHouse 在查询时自动选择最优版本。

对示例中的原表 `uk_price_paid`，我们创建（并填充）两个 projection。

为了让 playground 里的事情保持整洁简单，我们先把表 `uk_price_paid` 复制成 `uk_price_paid_with_projections`：

```sql
CREATE TABLE uk_price_paid_with_projections AS uk_price_paid;
INSERT INTO uk_price_paid_with_projections SELECT * FROM uk_price_paid;

0 rows in set. Elapsed: 4.410 sec. Processed 52.50 million rows, 2.42 GB (11.90 million rows/s., 548.46 MB/s.)
```

我们创建并填充 projection `prj_oby_town_price`——一张额外的（隐藏）表，主索引按 town 和 price 排序，用来优化「列出特定 town 里成交价最高的几笔房产所在郡」的查询：

```sql
ALTER TABLE uk_price_paid_with_projections
    ADD PROJECTION prj_oby_town_price
    (
        SELECT
            *
        ORDER BY
          town, price
    );

ALTER TABLE uk_price_paid_with_projections
    MATERIALIZE PROJECTION prj_oby_town_price SETTINGS mutations_sync = 1;

0 rows in set. Elapsed: 6.028 sec.
```

我们创建并填充 projection `prj_gby_county`——一张额外的（隐藏）表，为现存全部 130 个英国郡增量预计算 `avg(price)` 聚合值：

```sql
ALTER TABLE uk_price_paid_with_projections
    ADD PROJECTION prj_gby_county
    (
        SELECT
            county,
            avg(price)
        GROUP BY
           county
    );

ALTER TABLE uk_price_paid_with_projections
    MATERIALIZE PROJECTION prj_gby_county SETTINGS mutations_sync = 1;

0 rows in set. Elapsed: 0.123 sec.
```

注意，如果 projection 里用了 `GROUP BY` 子句（比如上面的 `prj_gby_county`），那张（隐藏）表底层的存储引擎会[变成](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#projection-storage)[AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree/)，并且所有聚合函数都会被转换成 [AggregateFunction](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction)。这保证了正确的增量数据聚合。

另外注意那个 [强制同步执行](https://clickhouse.com/docs/en/operations/settings/settings/#mutations_sync)的 `SETTINGS` 子句。

下面是主表 `uk_price_paid_with_projections` 及其两个 projection 的可视化：

![speed_07.png](https://clickhouse.com/uploads/speed_07_58a7dc0285.png)

如果我们现在再跑那个「列出伦敦成交价最高的三笔房产所在郡」的查询，会看到性能上的戏剧性差异：

```sql
SELECT
    county,
    price
FROM uk_price_paid_with_projections
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.026 sec. Processed 2.17 million rows, 13.03 MB (83.14 million rows/s., 499.14 MB/s.)
```

同样地，对那个「列出平均成交价最高的三个英国郡」的查询：

```sql
SELECT
    county,
    avg(price)
FROM uk_price_paid_with_projections
GROUP BY county
ORDER BY avg(price) DESC
LIMIT 3

┌─county──────────────────────────────┬─────────avg(price)─┐
│ WINDSOR AND MAIDENHEAD              │  398334.9180566017 │
│ GREATER LONDON                      │  396401.2740568222 │
│ BOURNEMOUTH, CHRISTCHURCH AND POOLE │ 387441.28323942184 │
└─────────────────────────────────────┴────────────────────┘

3 rows in set. Elapsed: 0.007 sec.
```

注意，两个查询都针对原表，而且在创建这两个 projection 之前，两个查询都导致了全表扫描（2764 万行全部从磁盘流入）。

另外注意，那个「列出伦敦成交价最高的三笔房产所在郡」的查询流入了 217 万行。当我们直接用一张为此优化的第二张表时，只有 8.19 万行从磁盘流入。

造成差异的原因是：目前上面提到的 [`optimize_read_in_order`](https://clickhouse.com/docs/en/operations/settings/settings/#optimize_read_in_order) 优化还不支持 projection。

我们查看 [system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log/) 表，可以看到 ClickHouse 为上面两个查询自动使用了两个 projection（见下面的 projections 列）：

```sql
SELECT
    tables,
    query,
    query_duration_ms::String ||  ' ms' AS query_duration,
    formatReadableQuantity(read_rows) AS read_rows,
    projections
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryFinish') AND (tables = ['default.uk_price_paid_with_projections'])
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical

Row 1:
──────
tables:         ['default.uk_price_paid_with_projections']
query:          SELECT
                  county,
                  avg(price)
                FROM uk_price_paid
                GROUP BY county
                ORDER BY avg(price) DESC
                LIMIT 3
query_duration: 6 ms
read_rows:      597.00
projections:    ['default.uk_price_paid.prj_gby_county']

Row 2:
──────
tables:         ['default.uk_price_paid_with_projections']
query:          SELECT
                  county,
                  price
                FROM uk_price_paid
                WHERE town = 'LONDON'
                ORDER BY price DESC
                LIMIT 3
query_duration: 25 ms
read_rows:      2.17 million
projections:    ['default.prj_oby_town_price']
```

{{< figure src="/images/posts/clickhouse/blog-0263-clickhouse-faster-queries-with-projections-and-primary-indexes/01-flow.svg" caption="projection 的取舍：隐藏表提供了新的行序与增量聚合，但 optimize_read_in_order 不作用于 projection，所以走 prj_oby_town_price 时仍要读 217 万行——比全表扫描的 2764 万行好，却不如专用表只读 8.19 万行。" >}}

## 提高查询处理并行度

大多数分析查询都有过滤、聚合和排序三个阶段。每个阶段都能独立并行化，并且默认会使用与 CPU 核数一样多的线程，从而为单个查询用满整机资源（因此在 ClickHouse 里，纵向扩容优于[横向扩容](https://clickhouse.com/company/events/scaling-clickhouse)）。

发给 ClickHouse 的查询会[被转换](https://clickhouse.com/company/events/query-performance-introspection)成物理查询计划，也就是查询管道（query pipeline），由一系列查询处理阶段组成，这些阶段在从磁盘流入的数据上执行。

如第一段所述，执行查询时 ClickHouse 先用主索引选出那些可能包含满足查询 WHERE 子句的行的行块。

选中的行块被划分成 n 个独立的数据区间。

n 取决于 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 设置，其默认值等于 ClickHouse 在所在机器上看到的 CPU 核数。

并行地，每个数据区间由一个线程以流式方式逐块读取。查询管道里的大多数查询处理阶段都由 n 个线程并行、以[流式方式](https://clickhouse.com/docs/en/sql-reference/statements/select/#implementation-details)执行。

我们为一个有 4 个 CPU 核的 ClickHouse 节点把这一点可视化：

![speed_08.png](https://clickhouse.com/uploads/speed_08_217b9b2201.png)

为查询提高 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 设置，数据处理的并行度就随之提高。

我们可以通过 [EXPLAIN](https://clickhouse.com/company/events/query-performance-introspection) 检查一个查询的查询管道：

```sql
EXPLAIN PIPELINE
SELECT
    county,
    price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

┌─explain─────────────────────────────────┐
│ (Expression)                            │
│ ExpressionTransform                     │
│   (Limit)                               │
│   Limit                                 │
│     (Sorting)                           │
│     MergingSortedTransform 4 → 1        │
│       MergeSortingTransform × 4         │
│         LimitsCheckingTransform × 4     │
│           PartialSortingTransform × 4   │
│             (Expression)                │
│             ExpressionTransform × 4     │
│               (ReadFromMergeTree)       │
│               MergeTreeThread × 4 0 → 1 │
└─────────────────────────────────────────┘

13 rows in set. Elapsed: 0.002 sec.
```

计划可以从下往上读，我们看到有 4 个并行线程用于从磁盘读取/流入选中的行块，并且查询管道里的大多数查询处理阶段由 4 个线程并行执行。

4 个线程，是因为 EXPLAIN 查询跑在一个有 4 个 CPU 核的 ClickHouse 节点上，因此 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 默认是 4：

```sql
SELECT *
FROM system.settings
WHERE name = 'max_threads'
FORMAT Vertical

Row 1:
──────
name:        max_threads
value:       4
changed:     0
description: The maximum number of threads to execute the request. By default, it is determined automatically.
min:         ᴺᵁᴸᴸ
max:         ᴺᵁᴸᴸ
readonly:    0
type:        MaxThreads

1 row in set. Elapsed: 0.009 sec.
```

我们再看同一个查询的查询管道，不过这次用 `SETTINGS` 子句把 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 提到 20：

```sql
EXPLAIN PIPELINE
SELECT
    county,
    price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3
SETTINGS max_threads = 20

┌─explain──────────────────────────────────┐
│ (Expression)                             │
│ ExpressionTransform                      │
│   (Limit)                                │
│   Limit                                  │
│     (Sorting)                            │
│     MergingSortedTransform 20 → 1        │
│       MergeSortingTransform × 20         │
│         LimitsCheckingTransform × 20     │
│           PartialSortingTransform × 20   │
│             (Expression)                 │
│             ExpressionTransform × 20     │
│               (ReadFromMergeTree)        │
│               MergeTreeThread × 20 0 → 1 │
└──────────────────────────────────────────┘

13 rows in set. Elapsed: 0.003 sec.
```

现在有 20 个并行线程用于从磁盘读取/流入选中的行块，并且查询管道里的大多数查询处理阶段由 20 个线程并行执行。

我们用 4 个线程（ClickHouse playground 上 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads) 的默认设置）跑这个查询：

```sql
SELECT
    county,
    price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.070 sec. Processed 27.64 million rows, 40.53 MB (393.86 million rows/s., 577.50 MB/s.)
```

我们用 20 个线程跑这个查询：

```sql
SELECT
    county,
    price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3
SETTINGS max_threads = 20

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.036 sec. Processed 27.64 million rows, 40.00 MB (765.42 million rows/s., 1.11 GB/s.)
```

用 20 个线程，查询大约快了一倍，但注意这会提高查询执行消耗的峰值内存，因为有更多数据被并行流入 ClickHouse。

我们通过查看 [system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log/) 表来检查两次查询运行的内存消耗：

```sql
SELECT
    query,
    query_duration_ms::String || ' ms' as query_duration,
    formatReadableSize(memory_usage) as memory_usage,
    formatReadableQuantity(read_rows) AS read_rows,
    formatReadableSize(read_bytes) as read_data
FROM clusterAllReplicas(default, system.query_log)
WHERE type = 'QueryFinish' AND tables = ['default.uk_price_paid']
ORDER BY initial_query_start_time DESC
LIMIT 2
FORMAT Vertical

Row 1:
──────
query:          SELECT
                  county,
                  price
                FROM uk_price_paid
                WHERE town = 'LONDON'
                ORDER BY price DESC
                LIMIT 3
                SETTINGS max_threads = 20
query_duration: 35 ms
memory_usage:   49.49 MiB
read_rows:      27.64 million
read_data:      38.15 MiB

Row 2:
──────
query:          SELECT
                  county,
                  price
                FROM uk_price_paid
                WHERE town = 'LONDON'
                ORDER BY price DESC
                LIMIT 3
query_duration: 69 ms
memory_usage:   31.01 MiB
read_rows:      27.64 million
read_data:      38.65 MiB

2 rows in set. Elapsed: 0.026 sec. Processed 64.00 thousand rows, 5.98 MB (2.46 million rows/s., 230.17 MB/s.)
```

用 20 个线程时，查询消耗的峰值主内存比用 4 个线程时多约 40%。

注意，`max_threads` 设得很高时，资源竞争与上下文切换可能成为瓶颈，所以提高 `max_threads` 并不线性扩展。

> 💡 **译注**：为什么 `max_threads` 翻 5 倍只换来 2 倍提速，而内存反而涨 40%？因为线程数是并行的「上限」，不是并行的「实际收益」。查询的总工作量没变，但每个线程都要独立维护自己的排序缓冲、聚合状态和输出块缓冲——线程越多，这部分固定开销按线程数线性增长，而真正的读盘与计算已经被 I/O 带宽和内存带宽卡住。所以 `max_threads` 的正确用法不是「越大越好」，而是让它大致等于能真正吃满带宽的那个核数；在一台多租户的机器上，把它调高还会抢走其他查询的 CPU。

## 小结

ClickHouse 的查询处理架构为实时分析而优化，其默认设置就让查询处理很快。

你可以用上面描述的技术，为特定查询优化性能：

* 选择一个包含你所过滤字段的行序 / 主键
* 为多种行序与增量聚合添加 projection
* 提高查询处理的并行度

这样就能最小化从磁盘流入查询处理引擎的数据量，并加速这些数据的流入与处理。

---

## 总结

- **先分清瓶颈在「读」还是在「算」**：如果查询在做全表扫描，说明主索引没用上——此时任何并行度调优都是徒劳，该动的是行序（主键 / projection）。只有当读的已经是极小一片数据、但处理还慢，`max_threads` 才有意义。
- **主键是唯一一种「免费」的优化**：把过滤字段放进 `ORDER BY` 前列，同一个查询从 0.044 秒降到 0.005 秒，读了 337 倍更少的行，而且不需要额外磁盘空间或同步逻辑。代价是你只能有一种物理顺序。
- **projection 是用来买「多一种行序」的**：它解决了手工维护第二张表的同步问题（原子更新、查询时自动选择最优版本），也顺手把增量聚合（`AggregatingMergeTree` + `AggregateFunction`）打包进来。但要清楚它的两个边界：`optimize_read_in_order` 不作用于 projection（所以排序 + `LIMIT` 短路会失效，读 217 万行而不是 8.19 万行）；`MATERIALIZE PROJECTION` 是一次性重写，需要用 `mutations_sync = 1` 才能确定它跑完了。
- **增量聚合的代价转移给了写入**：`prj_gby_county` 把 `avg(price)` 从「每次查询扫 2625 万行」变成「读 597 行、6 毫秒」，但这部分计算被搬到了插入与后台 merge 路径上。插入极度密集的表上堆很多聚合 projection，会明显抬高写入成本。
- **并行度有明确的收益递减与内存代价**：从 4 线程到 20 线程是 2 倍提速 + 40% 内存增长；再往上会遇到上下文切换与资源竞争，不再线性。调 `max_threads` 时永远要同时看内存预算。
- 一句话概括：ClickHouse 的查询优化基本上是围绕「让引擎少读数据」展开的，`ORDER BY`、projection、`max_threads` 三个旋钮分别对应「一种顺序」「多种顺序 + 预聚合」「读到了之后再快一点」。
