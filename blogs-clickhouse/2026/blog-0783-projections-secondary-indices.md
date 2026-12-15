# ClickHouse projection 现在的行为已经等同于真正的二级索引

> 原文标题：ClickHouse projections now behave like true secondary indexes
> 原文链接：https://clickhouse.com/blog/projections-secondary-indices
> 发布日期：2026-01-09

---

## 核心要点

- ClickHouse 表过去只能有**一个**主索引；现在可以有很多个，用轻量 projection 实现，行为等同于主索引，而且**不复制数据**。
- 自 **25.6** 起，projection 可以只存排序键加一个 `_part_offset` 指针回指基表，不再复制完整行，存储开销大幅下降。
- 本次更新把 `_part_offset` projection 的裁剪粒度从 **part 级**提升到 **granule 级**，过滤更细、查询更快。
- 在 UK price paid 数据集（约 3,000 万行、AWS m6i.8xlarge）上，同时按 `date` 和 `town` 过滤：**0.077 秒 → 0.010 秒**，约 **90%** 提速，扫描行数从 3,073 万降到 1.638 万。
- 多个轻量 projection 可以**协同工作**，每个过滤条件各自用上匹配的 projection 索引；如果某个条件正好命中基表主索引，基表主索引也会一起参与。
- **26.1** 起语法更简洁：`PROJECTION by_time INDEX date TYPE basic`，功能与旧写法完全一致；优化由两个 setting 控制：`max_projection_rows_to_use_projection_index` 与 `min_table_rows_to_use_projection_index`。

## 导读

主索引是 ClickHouse 加速过滤查询最核心的机制，但它绑定在表的物理排序上，所以一张表只能有一个——这就是「按 A 排序的表，按 B 过滤总是慢」的根源。projection 长期是解法，代价是要把数据完整复制一份。这篇文章讲的是两步改进：先用 `_part_offset` 把复制量降到只剩排序键，再把裁剪粒度从 part 级细化到 granule 级，于是 projection 终于像真正的二级索引一样工作。文章给出了可复现的 UK price paid 基准和 EXPLAIN 逐行解读，读完你能判断自己的表该不该加 projection、加了大概能快多少。

---

> **TL;DR**
>
> ClickHouse 表过去只有**一个**主索引。
> 现在可以有**很多个**，用轻量 projection 实现，行为与主索引一致，且不复制数据。

**想先快速过一遍？** 看 Mark 讲解 ClickHouse 中 projection 如何充当二级索引：

<iframe width="768" height="432" src="https://www.youtube.com/embed/Fe6DqnWBs1I?si=DSwxb9BlvSwHjibA" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## projection 为什么重要

[主索引](https://clickhouse.com/docs/primary-indexes)是 ClickHouse 用来加速过滤查询最重要的机制。通过把行按表的排序键顺序存储在磁盘上，引擎维护一份稀疏索引，能快速定位到相关的数据范围。但这个索引依赖于表的物理排序顺序，**因此每张表只能有一个主索引**。

为了加速那些过滤条件与这唯一索引不对齐的查询，ClickHouse 提供了 [**projection**](https://clickhouse.com/docs/sql-reference/statements/alter/projection)——自动维护的隐藏表副本，用另一种排序顺序存储，因而拥有不同的主索引。这些替代布局能加速从中受益的查询。但历史上的短板是存储成本：**projection 会在磁盘上复制基表的数据**。

## 轻量 projection 充当二级索引

不过从 **25.6** 版本开始，ClickHouse 可以创建轻得多的 [projection，其行为等同于**二级索引**](https://clickhouse.com/blog/clickhouse-release-25-06#filtering-by-multiple-projections)，而不复制完整行。它们不再存储完整的数据副本，只存自己的排序键再加一个 [`_part_offset`](https://clickhouse.com/docs/data-modeling/projections#smarter_storage_with_part_offset) 指针回指基表，从而大幅降低存储开销。

在适用时，[ClickHouse 会像使用二级索引一样使用这类 projection 的主索引来定位匹配的行](https://clickhouse.com/blog/clickhouse-release-25-06#smarter-storage-with-_part_offset)，同时仍然从基表读取实际的行数据。多个轻量 projection 可以协同工作，因此带多个过滤条件的查询能用上每一个适用的 projection；如果其中一个过滤条件同时命中了基表的主索引，**那个索引也会参与进来**。

## 从 part 级裁剪到 granule 级裁剪

在此之前，这个机制只能裁剪掉整个 part，**不支持 granule 级裁剪**。

在这次发布中，基于 `_part_offset` 的 projection 现在真正像二级索引一样工作，具备 **granule 级裁剪**能力，过滤细得多，查询也快得多。

## 示例：组合多个 projection 索引

为了演示，我们仍然用 [UK price paid 数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)，这次在建表时定义两个基于 `_part_offset` 的轻量 projection：`by_time` 和 `by_town`。

```sql
CREATE OR REPLACE TABLE uk.uk_price_paid_with_proj
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8(
      'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String),
    PROJECTION by_time (
        SELECT _part_offset ORDER BY date
    ),
    PROJECTION by_town (
        SELECT _part_offset ORDER BY town
    )
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

然后按[这里的说明](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)加载数据。

下图勾画了基表和它的两个基于 `_part_offset` 的轻量 projection：

![image6.png](https://clickhouse.com/uploads/image6_c12f1d6103.png)

① 基表按 `(postcode1, postcode2, addr1, addr2)` 排序，这定义了它的主索引，使按这些列过滤的查询又快又高效。

② ③ `by_time` 和 `by_town` 两个 projection 只存各自的排序键加上 `_part_offset`，回指基表，大幅减少数据重复。它们的主索引相当于基表的二级索引，能加速按 `date` 和/或 `town` 过滤的查询。

*我们在 AWS m6i.8xlarge EC2 实例（32 核、128 GB 内存）配 gp3 EBS 卷（16k IOPS、最大 1000 MiB/s 吞吐）上做了基准测试。*

我们将运行一个按 `date` 和 `town` 列过滤的查询。注意这两列都不在基表的主键里。

首先，我们在关闭 projection 支持的情况下跑这个查询，作为性能基线。注意我们同时关闭了 [query condition cache](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache) 和 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere)，以便完全隔离出基于索引的数据裁剪效果：

```sql
SELECT *
FROM uk.uk_price_paid_with_proj
WHERE (date = '2008-09-26') AND (town = 'BARNARD CASTLE')
FORMAT Null
SETTINGS
    use_query_condition_cache = 0,
    optimize_move_to_prewhere = 0,
    optimize_use_projections= 0;
```

三次运行中最快的一次耗时 **0.077 秒**：

```shell
0 rows in set. Elapsed: 0.084 sec. Processed 30.73 million rows, 1.29 GB (363.92 million rows/s., 15.26 GB/s.)
Peak memory usage: 129.07 MiB.

0 rows in set. Elapsed: 0.076 sec. Processed 30.73 million rows, 1.29 GB (406.96 million rows/s., 17.07 GB/s.)
Peak memory usage: 129.29 MiB.

0 rows in set. Elapsed: 0.077 sec. Processed 30.73 million rows, 1.29 GB (398.51 million rows/s., 16.71 GB/s.)
Peak memory usage: 129.27 MiB.
```

注意这是一次全表扫描，读了整张表（约 3,000 万行）。

现在我们在开启 projection 支持的情况下跑同一个查询：

```sql
SELECT *
FROM uk.uk_price_paid_with_proj
WHERE (date = '2008-09-26') AND (town = 'BARNARD CASTLE')
FORMAT Null
SETTINGS
    use_query_condition_cache = 0,
    optimize_move_to_prewhere = 0,
    optimize_use_projections= 1; -- default value
```

三次运行中最快的一次耗时 **0.010 秒**：

```shell
0 rows in set. Elapsed: 0.010 sec. Processed 16.38 thousand rows, 644.86 KB (1.60 million rows/s., 63.06 MB/s.)
Peak memory usage: 4.89 MiB.

0 rows in set. Elapsed: 0.010 sec. Processed 16.38 thousand rows, 644.86 KB (1.69 million rows/s., 66.36 MB/s.)
Peak memory usage: 4.88 MiB.

0 rows in set. Elapsed: 0.011 sec. Processed 16.38 thousand rows, 644.86 KB (1.54 million rows/s., 60.57 MB/s.)
Peak memory usage: 4.89 MiB.
```

结果：**0.077 秒 vs 0.010 秒——大约 90% 的提速。**

还要注意，这一次只扫描了约 1.6 万行，而不是全部约 3,000 万行。

通过 EXPLAIN 可以看到，ClickHouse 把**两个** projection 的主索引都当作二级索引，用来裁剪基表的 granule：

```sql
EXPLAIN projections = 1
SELECT *
FROM uk.uk_price_paid_with_proj
WHERE (date = '2008-09-26') AND (town = 'BARNARD CASTLE')
SETTINGS
    use_query_condition_cache = 0,
    optimize_move_to_prewhere = 0,
    optimize_use_projections= 1; -- default value
```

```shell
    ┌─explain────────────────────────────────────────────────────────────┐
 1. │ Expression ((Project names + Projection))                          │
 2. │   Filter ((WHERE + Change column names to column identifiers))     │
 3. │     ReadFromMergeTree (uk.uk_price_paid_with_proj)                 │
 4. │     Projections:                                                   │
 5. │       Name: by_time                                                │
 6. │         Description: Projection has been analyzed...               │
 7. │         Condition: (date in [14148, 14148])                        │
 8. │         Search Algorithm: binary search                            │
 9. │         Parts: 5                                                   │
10. │         Marks: 7                                                   │
11. │         Ranges: 5                                                  │
12. │         Rows: 57344                                                │
13. │         Filtered Parts: 0                                          │
14. │       Name: by_town                                                │
15. │         Description: Projection has been analyzed...               │
16. │         Condition: (town in ['BARNARD CASTLE', 'BARNARD CASTLE'])  │
17. │         Search Algorithm: binary search                            │
18. │         Parts: 5                                                   │
19. │         Marks: 5                                                   │
20. │         Ranges: 5                                                  │
21. │         Rows: 40960                                                │
22. │         Filtered Parts: 0                                          │
    └────────────────────────────────────────────────────────────────────┘
```

EXPLAIN 输出的第 10 行显示，**by_time** projection（具体说是它的主索引）先把搜索范围缩小到 **7 个 granule**（"Marks"）。由于每个 granule 包含 8,192 行，这相当于要扫描 **7 × 8192 = 57,344 行**（见第 12 行）。这 7 个 granule 分布在 **5 个 data part** 上（第 9 行），所以引擎需要读取 **5 段对应的数据范围（第 11 行）**。

接着从第 14 行开始，**by_town** projection 的主索引被应用。它把 by_time 先前选出的 7 个 granule 中的 2 个过滤掉。最终结果：引擎只需扫描 **5 个 granule**，位于基表 **5 个 part** 中的 **5 段数据范围**，因为这些 granule 才可能包含同时满足查询时间与城镇谓词的行。

{{< figure src="/images/posts/clickhouse/blog-0783-projections-secondary-indices/01-flow.svg" caption="两级裁剪：by_time 主索引先把范围缩到 7 个 granule，by_town 主索引再排除其中 2 个，最终只回基表读 5 个 granule 的数据，而不是做 3,000 万行全表扫描。" >}}

此外引入两个新 setting 来控制这个优化：

- `max_projection_rows_to_use_projection_index`：如果估计从 projection 读取的行数小于等于该值，就可以应用 projection 索引。
- `min_table_rows_to_use_projection_index`：如果估计从表中读取的行数大于等于该值，才会考虑 projection 索引。

## 26.1 的更简洁语法

从 ClickHouse 26.1 开始，定义这类 `_part_offset` 轻量 projection 变得更简单。

不必再写：

```sql
PROJECTION by_time (
    SELECT _part_offset ORDER BY date
),
PROJECTION by_town (
    SELECT _part_offset ORDER BY town
)
```

现在可以用更紧凑的语法：

```sql
PROJECTION by_time INDEX date TYPE basic,
PROJECTION by_town INDEX town TYPE basic
```

这种写法表达的是同一件事：我们定义一个 projection，其主索引在指定列上像二级索引一样工作。

功能上没有任何变化：projection 仍然只存排序键和 `_part_offset`，并且仍然完全按上文描述的方式参与 granule 级裁剪。

## 关键结论

ClickHouse 表过去只有**一个**主索引。

现在可以有**很多个**，每一个的行为都等同于主索引，而且当查询带多个过滤条件时，ClickHouse 会把**它们全部**用上。

## 总结

- **projection 的定位变了。** 它从「空间换时间的隐藏副本」变成「只花一点存储的二级索引」：25.6 起只存排序键加 `_part_offset`，本次更新再把裁剪粒度细化到 granule。
- **快的不只是少读数据，而是少读好几个数量级。** 基准里扫描行数从 3,073 万降到 1.638 万（约 1/1875），耗时从 0.077 s 到 0.010 s，内存峰值从 129 MiB 降到 4.89 MiB。
- **多个 projection 是叠加而非互斥的。** 查询里的每个过滤条件都能用上各自匹配的 projection 索引，甚至能和基表主索引同时参与，所以为多个低基数列各建一个 projection 是合理的。
- **适用边界在于「过滤性强」与「更新不频繁」。** projection 需要写放大和后台 merge 成本，如果某个列的过滤几乎不缩小范围，或者表以高频小批写入为主，收益会被抵消。
- **注意两个 setting 的默认行为。** `max_projection_rows_to_use_projection_index` 与 `min_table_rows_to_use_projection_index` 决定优化器是否启用 projection 索引，排查「明明建了 projection 却没走」时先看这里。
- **26.1 的 `INDEX ... TYPE basic` 只是语法糖。** 老写法在 26.1 依然有效，迁移时不需要重写已有 DDL；两种写法生成的 projection 在存储与裁剪行为上完全一致。

> 💡 **译注**：Mark 与 granule 这组概念是理解本文的前提。ClickHouse 的 MergeTree 把数据按排序键切成 granule（默认 8,192 行），主索引存的是每个 granule 首行的键值，所以它是「稀疏」的——查询时通过二分找到可能命中的 granule 区间，跳掉其余部分。这意味着裁剪的最小单位天然是 granule，而不是行。`_part_offset` projection 之所以能把「part 级」变成「granule 级」，是因为它自己也有主索引，可以先用它的索引算出「哪些 granule 有戏」，再拿这些 granule 编号回到基表上只读那几段——prefix 相同、开销可控，才让「一张表多个主索引」在经济上成立。
