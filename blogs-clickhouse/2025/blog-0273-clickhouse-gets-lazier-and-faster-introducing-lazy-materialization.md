# ClickHouse 变得更「懒」也更快了：认识惰性物化

> 原文标题：ClickHouse gets lazier (and faster): Introducing lazy materialization
> 原文链接：https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization
> 发布日期：2025-04-20
> 原文作者：Tom Schreiber

---

## 核心要点

- **惰性物化（lazy materialization）延迟读取列数据**，直到查询执行计划真正需要它为止；对 `Top N` 类查询（先排序再 `LIMIT`）效果最猛。
- 实测最极端的一组：同一条查询、同一张表、同一台机器，只打开 `query_plan_optimize_lazy_materialization`，耗时从 **219 秒降到 139 毫秒——1,576 倍**，读的数据量少 40 倍，内存少 300 倍。
- 带过滤条件的查询逐层叠加优化：全表扫描 **219.5 秒 / 72.13 GB / 953 MiB** → 加主键索引 **95.9 秒 / 27.67 GB** → 加 PREWHERE **61.1 秒 / 16.28 GB** → 再加惰性物化 **0.181 秒 / 807.55 MB / 3.88 MiB**。
- 惰性物化**不依赖任何过滤条件**也能生效：全文 Top N 查询从 219 秒降到 0.139 秒，这是索引和 PREWHERE 做不到的。
- 它只在 `LIMIT` 场景下自动启用，且 `LIMIT` 值有上限：由 `query_plan_max_limit_for_lazy_materialization` 控制，**默认 10**；设为 0 表示不设上限。
- 该优化和 PREWHERE 都是**默认开启**的；测试环境为 ClickHouse **25.4**、AWS `m6i.8xlarge`（32 vCPU / 128 GiB RAM / 1 TiB gp3 SSD），数据集是约 **1.51 亿行**、70 GiB 未压缩的 Amazon 商品评论。

## 导读

这篇文章回答的是一个反直觉的问题：为什么一条「读四个大文本列」的查询能在 0.139 秒内跑完？答案在于 ClickHouse 把「什么时候读哪一列」这件事拆成了独立的决策。文章先列出既有的 I/O 优化栈——列式存储、稀疏主键索引、跳数索引、PREWHERE、查询条件缓存——指出它们共同的隐含假设：凡是通过 `WHERE` 的行，所有被 `SELECT` 的列都得先读出来，才能排序、聚合、`LIMIT`。惰性物化打破的正是这个假设：排序列先读、排完序、取完 `LIMIT`，再按 row id 回读那几条结果所需的大列。作者用同一张 Amazon 评论表、同一个 SSD、逐层开关优化，把 220 秒到 181 毫秒的路径拆成四段可复现的实测，并用 `EXPLAIN actions = 1` 里的一行 `Lazily read columns: ...` 作为机制的确凿证据。

---

试想一下：如果你在机场才得知这趟旅行取消了，就不用打包行李了。ClickHouse 现在对数据做的就是这件事。

ClickHouse 是目前最快的分析型数据库之一，而这份快很大程度来自「避免做不必要的工作」。它扫描与处理的数据越少，查询跑得越快。现在它用一个新优化把这个思路又推进一步：**惰性物化**，它把列数据的读取一直推迟到真正需要的那一刻。

这种看似「懒惰」的行为在真实工作负载里出奇地有效，尤其是对那些先对大结果集排序、再套 `LIMIT` 的 `Top N` 查询——这是可观测性与通用分析里非常常见的模式。在这些场景下，惰性物化能大幅提速，往往是数量级的。

> **剧透预警**：我们下面会展示一条 ClickHouse 查询如何从 219 秒降到 139 毫秒——**1,576 倍加速**——而 SQL 一行都没改。同一条查询、同一张表、同一台机器。唯一变的是：ClickHouse 在什么时候读数据。

本文会走一遍惰性物化的原理，以及它如何嵌入 ClickHouse 更宏观的 I/O 优化栈。为了给出一张完整的图，我们也会简要演示 ClickHouse 里 I/O 效率的其他关键积木，不仅讲惰性物化做了什么，也讲它与已有技术的区别和互补关系。

我们先描述 ClickHouse 已有的核心省 I/O 技术，然后拿一条真实查询逐层穿过它们，直到惰性物化介入、把一切改变。

## ClickHouse 中 I/O 效率的积木

这些年来，ClickHouse 引入了一系列分层优化来激进地削减 I/O。这些技术构成了它速度与效率的基础：

- **[列式存储](https://clickhouse.com/docs/parts)** 允许跳过查询不需要的整列，并且通过把相似的值聚在一起实现高压缩率，从而把数据加载过程中的 I/O 降到最低。

- **[稀疏主键索引](https://clickhouse.com/docs/primary-indexes)**、**[二级跳数索引](https://clickhouse.com/docs/optimize/skipping-indexes)** 与 **[projection](https://clickhouse.com/docs/data-modeling/projections)** 通过判断哪些 **granule**（行块）可能匹配*被索引列*上的过滤条件，来裁剪掉无关数据。这些技术作用在 granule 粒度上，可以单独使用，也可以组合使用。

- **[PREWHERE](https://clickhouse.com/docs/optimize/prewhere)** 也会为*未被索引*的列上的过滤条件做匹配检查，从而提前跳过那些本来会被加载然后又被丢弃的数据。它可以独立工作，也可以对索引选出的 granule 再做细化——跳过那些不满足*全部*列过滤条件的行，与 granule 裁剪形成互补。

- **[查询条件缓存（深入解读）](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)** 通过记住上次哪些 granule 匹配了全部过滤条件来加速重复查询。这样 ClickHouse 就能跳过读取与过滤那些当时不匹配的 granule，即便查询形态发生了变化。由于它本质上只是缓存索引过滤与 PREWHERE 过滤的结果，本文不再展开。**在下面所有测试中我们都关闭了它，以免影响结果。**

> 这些技术（包括下面要介绍的惰性物化）减少的是**查询处理过程中**的 I/O，这也是本文的重点。另一条正交的思路是用[增量](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)或[可刷新](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)的**物化视图**预先算好结果，从事前就把表大小（以及查询工作量）降下来，这不在本文讨论范围内。

## 用惰性物化把优化栈补完

上面那些 I/O 优化能显著减少读取的数据，但它们仍然预设：凡是通过 `WHERE` 子句的行，其所有列都必须在执行排序、聚合或 `LIMIT` 之前被加载。可要是某些列到后面才需要呢？又或者某些数据尽管通过了 `WHERE`，其实到最后压根用不上呢？

这正是**惰性物化**的用武之地。它是一项正交的增强，补全了整个 I/O 优化栈：

- 索引配合 PREWHERE，保证只有满足 `WHERE` 子句中列过滤条件的行才会被处理。

- 惰性物化在此基础上，把列的读取推迟到查询执行计划真正需要它们的时候。即便经过了过滤，也只有下一步操作（例如排序）所需的列会被立即加载。其他列被搁置，并且由于有 `LIMIT`，它们通常只会被部分读取——读够产出最终结果就行。这让惰性物化对 *Top N* 查询尤其强大，因为最终结果可能只需要某些（通常很大的）列里的寥寥几行。

> 这种细粒度的列处理之所以可行，只因为 ClickHouse 独立存储每一列。在[面向行](https://clickhouse.com/engineering-resources/what-is-columnar-database#row-based-vs-column-based)的数据库里，所有列是一起读的，这种延迟 I/O 的粒度根本做不到。

为了展示它的影响，我们下面走一遍真实例子，看清楚每一层优化各自起了什么作用。

## 测试环境：数据集与机器 {#test-setup-dataset-and-machine}

我们使用 [Amazon 商品评论](https://clickhouse.com/docs/getting-started/example-datasets/amazon-reviews)数据集，它包含 1995 到 2015 年间约 1.5 亿条商品评论。

我们在一台 AWS `m6i.8xlarge` EC2 实例上运行 ClickHouse 25.4，配置为：

- 32 vCPU
- 128 GiB RAM
- 1 TiB gp3 SSD（默认设置：3000 IOPS，最大吞吐 125 MiB/s 🐌）
- Ubuntu Linux 24.04

在那台机器上，我们先创建了 Amazon 评论表：

```sql
CREATE TABLE amazon.amazon_reviews
(
    `review_date` Date CODEC(ZSTD(1)),
    `marketplace` LowCardinality(String) CODEC(ZSTD(1)),
    `customer_id` UInt64 CODEC(ZSTD(1)),
    `review_id` String CODEC(ZSTD(1)),
    `product_id` String CODEC(ZSTD(1)),
    `product_parent` UInt64 CODEC(ZSTD(1)),
    `product_title` String CODEC(ZSTD(1)),
    `product_category` LowCardinality(String) CODEC(ZSTD(1)),
    `star_rating` UInt8 CODEC(ZSTD(1)),
    `helpful_votes` UInt32 CODEC(ZSTD(1)),
    `total_votes` UInt32 CODEC(ZSTD(1)),
    `vine` Bool CODEC(ZSTD(1)),
    `verified_purchase` Bool CODEC(ZSTD(1)),
    `review_headline` String CODEC(ZSTD(1)),
    `review_body` String CODEC(ZSTD(1))
)
ENGINE = MergeTree
ORDER BY (review_date, product_category);
```

然后从我们公开的示例数据集 S3 桶里托管的 Parquet 文件加载数据：

```sql
INSERT INTO  amazon.amazon_reviews
SELECT * FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/amazon_reviews/amazon_reviews_*.snappy.parquet');
```

加载后检查表的大小：

```sql
SELECT
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size
FROM system.parts
WHERE active AND database = 'amazon' AND table = 'amazon_reviews';
```

```text
┌─rows───────────┬─data_size─┬─compressed_size─┐
│ 150.96 million │ 70.47 GiB │ 30.05 GiB       │
└────────────────┴───────────┴─────────────────┘
```

加载后表里约有 1.5 亿行：

- 70 GiB 未压缩数据
- 用 ZSTD(1) 压缩后磁盘上约 30 GiB

## ClickHouse 很快，但你的磁盘未必

1.5 亿行对 ClickHouse 来说算不上挑战。例如下面这条查询把 `helpful_votes` 列的全部 1.5 亿个值排序（该列不在表的排序键里），返回前 3 名——在冷缓存下（事先[清空了](#with-cold-os-level-filesystem-cache)操作系统文件系统缓存）只用了 **70 毫秒**，处理吞吐 21.5 亿行/秒：

```sql
SELECT helpful_votes
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3;
```

```text
┌─helpful_votes─┐
│         47524 │
│         41393 │
│         41278 │
└───────────────┘

3 rows in set. Elapsed: 0.070 sec. Processed 150.96 million rows, 603.83 MB (2.15 billion rows/s., 8.61 GB/s.)
Peak memory usage: 3.59 MiB.
```

注意这条查询完全享受不到索引、PREWHERE 或其他 I/O 削减技术的好处，因为它没有任何过滤条件。但得益于列式存储，ClickHouse 只读了 `helpful_votes` 一列，跳过了其余所有列。

再看一个例子：从单个 `review_body` 列里把数据全部取出（同样是冷文件系统缓存）：

```sql
SELECT review_body
FROM amazon.amazon_reviews
FORMAT Null;
```

```text
Query id: b9566386-047d-427c-a5ec-e90bee027b02

0 rows in set. Elapsed: 176.640 sec. Processed 150.96 million rows, 56.02 GB (854.61 thousand rows/s., 317.13 MB/s.)
Peak memory usage: 733.14 MiB.
```

😱 将近 3 分钟！尽管只读了一列。

但瓶颈不是 ClickHouse，而是磁盘吞吐。这条查询扫的列大得多——56 GB 对上一个例子的 600 MB。在我们的测试机器上（[磁盘相对慢](#test-setup-dataset-and-machine)，32 个 CPU 核），ClickHouse 用了 32 条[并行流](https://clickhouse.com/docs/optimize/query-parallelism)读取数据。[查询日志](https://clickhouse.com/docs/operations/system-tables/query_log)证实，这 3 分钟的运行时间里大部分花在[等待 read 系统调用](https://github.com/ClickHouse/ClickHouse/blob/9d60aa01a83346648eae5dc9572530388271f7b0/src/Common/ProfileEvents.cpp#L101)上：

```sql
SELECT
  round(ProfileEvents['DiskReadElapsedMicroseconds'] / 1e6) AS disk_read_seconds,
  ProfileEvents['ConcurrencyControlSlotsAcquired'] AS parallel_streams,
  formatReadableTimeDelta(round(disk_read_seconds / parallel_streams), 'seconds') AS time_per_stream
FROM system.query_log
WHERE query_id = 'b9566386-047d-427c-a5ec-e90bee027b02'
  AND type = 'QueryFinish';
```

```text
┌─disk_read_seconds─┬─parallel_streams─┬─time_per_stream─┐
│              5512 │               32 │ 172 seconds     │
└───────────────────┴──────────────────┴─────────────────┘
```

显然，暴力全扫并不理想，冷缓存下尤其如此。我们得给 ClickHouse 一点可用的线索。

## 一个更真实的查询——优化开始发挥作用 {#a-more-realistic-querywhere-optimizations-matter}

抛开机场那出[闹剧](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization#a-more-realistic-querywhere-optimizations-matter)，我还是要去海滩度假，这意味着我的电子阅读器里只能装最好的书。于是我让 ClickHouse 帮我找出 2010 年以来电子书购买中「最有帮助」的 5 星已验证评论，显示有用票数、书名、评论标题和评论正文：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
WHERE review_date >= '2010-01-01'
AND product_category = 'Digital_Ebook_Purchase'
AND verified_purchase
AND star_rating > 4
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Vertical;
```

```text
Row 1:
──────
helpful_votes:   6376
product_title:   Wheat Belly: Lose the Wheat, Lose the Weight, and Find Your Path Back to Health
review_headline: Overweight? Diabetic? Got High Blood Pressure, Arthritis? Get this Book!
review_body:     I've been following Dr. Davis' heart scan blog for the past ...

Row 2:
──────
helpful_votes:   4149
product_title:   The Life-Changing Magic of Tidying Up: The Japanese Art of Decluttering and Organizing
review_headline: Truly life changing
review_body:     I rarely write reviews, but this book truly sparked somethin...

Row 3:
──────
helpful_votes:   2623
product_title:   The Fast Metabolism Diet: Eat More Food and Lose More Weight
review_headline: Fantastic Results **UPDATED 1/23/2015**
review_body:     I have been on this program for 7 days so far.  I know it ma...
```

上面的查询选了四列，其中三列（`product_title`、`review_headline`、`review_body`）是表里最大的列：

```sql
SELECT
    name as column,
    formatReadableSize(sum(data_uncompressed_bytes)) AS data_size,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size
FROM system.columns
WHERE database = 'amazon' AND table = 'amazon_reviews'
GROUP BY name
ORDER BY sum(data_uncompressed_bytes) DESC;
```

```text
┌─column────────────┬─data_size──┬─compressed_size─┐
│ review_body       │ 51.13 GiB  │ 21.60 GiB       │
│ product_title     │ 8.12 GiB   │ 3.53 GiB        │
│ review_headline   │ 3.38 GiB   │ 1.58 GiB        │
│ review_id         │ 2.07 GiB   │ 1.35 GiB        │
│ product_id        │ 1.55 GiB   │ 720.97 MiB      │
│ customer_id       │ 1.12 GiB   │ 524.35 MiB      │
│ product_parent    │ 1.12 GiB   │ 571.63 MiB      │
│ helpful_votes     │ 575.86 MiB │ 72.11 MiB       │
│ total_votes       │ 575.86 MiB │ 83.50 MiB       │
│ review_date       │ 287.93 MiB │ 239.43 KiB      │
│ marketplace       │ 144.51 MiB │ 414.92 KiB      │
│ product_category  │ 144.25 MiB │ 838.96 KiB      │
│ star_rating       │ 143.96 MiB │ 41.99 MiB       │
│ verified_purchase │ 143.96 MiB │ 20.50 MiB       │
│ vine              │ 1.75 MiB   │ 844.89 KiB      │
└───────────────────┴────────────┴─────────────────┘
```

示例查询要触及 60+ GiB 的（未压缩）数据。如前所述，即便有 32 条并行流，光从这块（相对慢的）磁盘把它们读出来，冷缓存下也要 3 分钟以上。

但这条查询包含多列上的过滤条件（`review_date`、`product_category`、`verified_purchase`、`star_rating`），以及在按 `helpful_votes` 排序之后施加的 `LIMIT`。这正是 ClickHouse 分层 I/O 优化的完美舞台：

- **索引**裁剪掉不满足主键/排序键（`review_date`、`product_category`）过滤条件的行。

- **PREWHERE** 把过滤推得更深，裁剪掉不满足*全部*列过滤条件的行。

- **惰性物化**把对大 `SELECT` 列（`product_title`、`review_headline`、`review_body`）的加载推迟到真正需要的时候——也就是排序并应用 `LIMIT` 之后。理想情况下，这些大列数据的绝大部分根本不会被读到。

每一层都进一步削减 I/O。它们合起来降低读取的数据量、内存占用与查询时间。我们一层一层来看差别有多大。

### 冷 OS 级文件系统缓存 {#with-cold-os-level-filesystem-cache}

下面各节中，每次查询运行前我们都在 Linux 命令行上清空 OS 级文件系统（页）缓存：

`echo 3 | sudo tee /proc/sys/vm/drop_caches >/dev/null`

这模拟最坏情况，并确保结果反映的是真实磁盘读取，而不是缓存数据。

## 没有捷径：基线全表扫描

在引入优化之前，先看看 ClickHouse 在完全不走捷径时（没有索引、没有 PREWHERE、没有惰性物化）跑这条查询会发生什么。

做法是在这张表的「无排序/主键」版本上运行示例查询，也就是说它享受不到任何基于索引的优化。下面的命令创建这张基线表：

```sql
CREATE TABLE amazon.amazon_reviews_no_pk
Engine = MergeTree
ORDER BY ()
AS SELECT * FROM amazon.amazon_reviews;
```

现在我们在基线上运行示例查询，同时关闭 PREWHERE 与惰性物化：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews_no_pk
WHERE review_date >= '2010-01-01'
AND product_category = 'Digital_Ebook_Purchase'
AND verified_purchase
AND star_rating > 4
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS
    optimize_move_to_prewhere = false,
    query_plan_optimize_lazy_materialization = false;
```

```text
3 rows in set. Elapsed: 219.508 sec. Processed 150.96 million rows, 72.13 GB (687.71 thousand rows/s., 328.60 MB/s.)
Peak memory usage: 953.25 MiB.
```

① 查询把全部 1.5 亿行——按 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)（ClickHouse 中最小的处理单元，默认每个覆盖 8192 行）组织——的 ② 8 个所需列从磁盘流式读入 ③ 内存，一共处理了 72 GB 数据，耗时 220 秒，内存峰值 953 MiB：

![01-no-pk.gif](https://clickhouse.com/uploads/01_no_pk_8cbfff9574.gif)

> ClickHouse 以[流式](https://clickhouse.com/docs/optimize/query-parallelism)方式处理表数据：增量地读取并操作 granule block，而不是一次性把所有数据加载进内存。这就是为什么上面那条处理了 72 GB 数据的查询，峰值内存仍低于 1 GiB。

基线有了，我们来看第一层优化能带来多少改善。

## ① 启用主键索引

显然，扫描整个数据集远非最优。我们开始应用 ClickHouse 的优化，从主键索引开始。我们在原表（用 `(review_date, product_category)` 作为复合排序/主键）上运行示例查询，仍然关闭 PREWHERE 与惰性物化：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
WHERE review_date >= '2010-01-01'
AND product_category = 'Digital_Ebook_Purchase'
AND verified_purchase
AND star_rating > 4
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS
   optimize_move_to_prewhere = false,
   query_plan_optimize_lazy_materialization = false;
```

```text
0 rows in set. Elapsed: 95.865 sec. Processed 53.01 million rows, 27.67 GB (552.98 thousand rows/s., 288.68 MB/s.)
Peak memory usage: 629.00 MiB.
```

因为查询包含 ① 针对表复合排序（主键）的过滤条件，ClickHouse ② 加载并评估[稀疏主键索引](https://clickhouse.com/docs/primary-indexes)，③ 只挑出主键列上可能包含匹配行的 granule。这些可能相关的 granule 随后 ④ 与查询所需其他列中位置对齐的 granule 一起被流式读入内存。剩余的过滤条件在这一步之后才应用：

![02-pk.gif](https://clickhouse.com/uploads/02_pk_f072d23d5c.gif)

结果，只有 8 个所需列中的 5300 万行从磁盘流入内存，处理了 28 GB 而不是 72 GB 数据，运行时间减少一半以上：96 秒 vs 220 秒。

> 主键索引根据主键列上的过滤条件裁剪 granule。

不过，ClickHouse 仍会加载与命中的键列 granule 位置对齐的其他列 granule——即便这些列上的过滤条件最终会把它们排除掉。这意味着仍在读取和处理多余的数据。

要解决这一点，我们启用 PREWHERE。

## ② 加上 PREWHERE

我们重跑同一条查询，这次启用 [PREWHERE](https://clickhouse.com/docs/optimize/prewhere)（仍然不开惰性物化）。PREWHERE 增加了一层额外的高效过滤：在从磁盘读取非过滤列之前先剔除无关数据：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
WHERE review_date >= '2010-01-01'
AND product_category = 'Digital_Ebook_Purchase'
AND verified_purchase
AND star_rating > 4
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS
    optimize_move_to_prewhere = true,
    query_plan_optimize_lazy_materialization = false;
```

```text
0 rows in set. Elapsed: 61.148 sec. Processed 53.01 million rows, 16.28 GB (866.94 thousand rows/s., 266.24 MB/s.)
Peak memory usage: 583.30 MiB.
```

启用 PREWHERE 后，查询处理的行数还是 5300 万，但读取的列数据显著减少（16.28 GB vs 27.67 GB），完成速度快了 **36%**（61 秒 vs 96 秒），峰值内存也略有下降。

要理解这个改善，我们简要走一遍 PREWHERE 如何改变 ClickHouse 处理这条查询的方式。

ClickHouse 不再一开始就把所有被选列的 granule 流式读入，而是从 ① 只加载索引分析识别出的主键列 granule 开始，检查它们是否真的包含匹配行。这个例子里所有被选中的 granule 都匹配，于是 ② 下一个过滤列 `verified_purchase` 中位置对齐的 granule 被选中加载，用于进一步过滤：

![03-PW-01.gif](https://clickhouse.com/uploads/03_PW_01_1992a16e83.gif)

接下来，ClickHouse ① 读取选中的 `verified_purchase` 列 granule，评估过滤条件 `verified_purchase`（它是 `verified_purchase == True` 的简写）。

这个例子里四个 granule 中有三个包含匹配行，所以只有 ② 下一个过滤列 `star_rating` 中位置对齐的这些 granule 被选中，进入后续处理：

![03-PW-02.gif](https://clickhouse.com/uploads/03_PW_02_7d17b6f283.gif)

最后，ClickHouse 读取 `star_rating` 列中被选中的三个 granule，评估最后一个过滤条件 `star_rating > 4`。

三个 granule 中有两个包含匹配行，于是剩余列——`helpful_votes`、`product_title`、`review_headline`、`review_body`——只有位置对齐的那些 granule 被选中加载，用于后续处理：

![03-PW-03.gif](https://clickhouse.com/uploads/03_PW_03_08d41def52.gif)

到此 PREWHERE 处理完成。

> 与「先把主键索引选中的全部列 granule 加载进来、再应用剩余过滤条件」不同，PREWHERE 会提前对选中的数据做预过滤——这也正是它名字的由来。ClickHouse 一次评估一列的过滤条件，采用[基于代价的方法](https://clickhouse.com/docs/optimize/prewhere#prewhere-optimization-is-automatically-applied)，通常从读取代价最低的列开始，并且只加载通过每一步的行所对应的数据。如此逐步收窄数据集，在查询执行排序、聚合、`LIMIT` 与 `SELECT` 这些主要操作之前就把 I/O 降下来。

注意 PREWHERE 也可以脱离索引独立工作。如果一条查询只有非索引列上的过滤条件，它依然能通过提前跳过不匹配的行来减少 I/O。

### PREWHERE 过滤之后的步骤

PREWHERE 过滤之后，ClickHouse 继续 ① 加载选中的数据，② 排序，③ 应用 `LIMIT` 子句：

![03-PW-04.gif](https://clickhouse.com/uploads/03_PW_04_9ba300fb10.gif)

到目前为止我们加的每一层都在一点点削掉查询时间——跳过不必要的数据、减少 I/O、精简工作量。

从耗时 220 秒的全表扫描，我们已经降到了 61 秒。但还没结束，最后还有一层，带来的是目前最大的一次削减。

## ③ 激活惰性物化

看看惰性物化加入优化栈时会发生什么。我们把这条查询最后跑一次，启用所有 I/O 优化，包括惰性物化。

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
WHERE review_date >= '2010-01-01'
AND product_category = 'Digital_Ebook_Purchase'
AND verified_purchase
AND star_rating > 4
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null
SETTINGS
    optimize_move_to_prewhere = true,
    query_plan_optimize_lazy_materialization = true;
```

```text
0 rows in set. Elapsed: 0.181 sec. Processed 53.01 million rows, 807.55 MB (292.95 million rows/s., 4.46 GB/s.)
Peak memory usage: 3.88 MiB.
```

😮 从 61 秒到 181 毫秒，**338 倍**加速。

ClickHouse 处理的还是同样的 5300 万行，但读取的列数据少了 **20 倍**，内存少了 **150 倍**，还没等你眨完眼就结束了。

我们看看内部到底发生了什么。

解释很简单：

PREWHERE 过滤之后，ClickHouse **不会立刻**加载剩余的列。

它只加载下一步需要的东西。既然下一步是按 `helpful_votes` 排序并应用 `LIMIT`，ClickHouse 就 ① 只加载被选中的（且经过 PREWHERE 过滤的）`helpful_votes` granule，② 对其中的行排序，③ 应用 `LIMIT`，然后才 ④ 从那些[很大的](#a-more-realistic-querywhere-optimizations-matter) `product_title`、`review_headline`、`review_body` 列中加载对应的行：

![04-LM.gif](https://clickhouse.com/uploads/04_LM_41cb16c5e0.gif)

{{< figure src="/images/posts/clickhouse/blog-0273-clickhouse-gets-lazier-and-faster-introducing-lazy-materialization/01-flow.svg" caption="惰性物化的执行顺序：索引与 PREWHERE 先把 granule 收窄，排序阶段只读较小的 helpful_votes 列，应用 LIMIT 之后才按 row id 回读那几条结果所需的大列。" >}}

就这样，最后一层卡到位，把执行时间从 220 秒压到 181 毫秒。同一条查询、同一张表、同一台机器、同样慢的磁盘……只是**快了 1,215 倍**。我们改的只是**数据读的方式和时机**。

> 在这个例子中，惰性物化带来最大收益，是因为查询选择了大文本列，而借助惰性物化，最终只需要其中 3 行。但取决于数据集与查询形态，更早的优化（如索引或 PREWHERE）可能省得更多。这些技术是协同工作的，各自以不同方式减少 I/O。

注意：惰性物化会对 `LIMIT N` 查询自动生效，但只在 `N` 不超过某个阈值时。这由 [query_plan_max_limit_for_lazy_materialization](https://clickhouse.com/docs/operations/settings/settings#query_plan_max_limit_for_lazy_materialization) 设置控制（**默认 10**）。如果设为 0，则对所有 `LIMIT` 值都启用惰性物化，没有上限。

> 💡 **译注**：为什么默认只到 `LIMIT 10`？因为惰性物化省下的是「大列整列读取」，代价是「排完序后按 row id 回读少量行」。回读是一次随机 I/O（实际上要重新定位 granule 再解压），当 `N` 变大时，回读的代价会线性上升，而省下的 I/O 不变，拐点之后反而更慢。默认 10 是个保守的平衡点。如果你的业务是 `LIMIT 100` 的 Top N 面板查询，值得实测一下把阈值调高是否真的更快——不要凭直觉认为「越大的 N 越该用」。

## 没有过滤条件也快：单独考察惰性物化

要靠索引和 PREWHERE 获益，查询必须有过滤条件——索引需要主键列上的过滤，PREWHERE 需要任意列上的过滤。如上面所示，惰性物化干净地叠在上面，但与它们不同的是，它也能加速完全没有列过滤条件的查询。

为演示这一点，我们把示例查询的所有过滤条件去掉，找出有用票数最高的评论——不管日期、商品、评分或验证状态——返回前 3 条及其标题、评论标题与全文。

我们先（在[冷文件系统缓存](#with-cold-os-level-filesystem-cache)下）关闭惰性物化运行这条查询：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Vertical
SETTINGS
    query_plan_optimize_lazy_materialization = false;
```

```text
Row 1:
──────
helpful_votes:   47524
product_title:   Kindle: Amazon's Original Wireless Reading Device (1st generation)
review_headline: Why and how the Kindle changes everything
review_body:     This is less a \"pros and cons\" review than a hopefully use...

Row 2:
──────
helpful_votes:   41393
product_title:   BIC Cristal For Her Ball Pen, 1.0mm, Black, 16ct (MSLP16-Blk)
review_headline: FINALLY!
review_body:     Someone has answered my gentle prayers and FINALLY designed ...

Row 3:
──────
helpful_votes:   41278
product_title:   The Mountain Kids 100% Cotton Three Wolf Moon T-Shirt
review_headline: Dual Function Design
review_body:     This item has wolves on it which makes it intrinsically swee...


0 rows in set. Elapsed: 219.071 sec. Processed 150.96 million rows, 71.38 GB (689.08 thousand rows/s., 325.81 MB/s.)
Peak memory usage: 1.11 GiB.
```

现在（同样在冷文件系统缓存下）重跑这条查询，这次启用惰性物化：

```sql
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Vertical
SETTINGS
    query_plan_optimize_lazy_materialization = true;
```

```text
Row 1:
──────
helpful_votes:   47524
product_title:   Kindle: Amazon's Original Wireless Reading Device (1st generation)
review_headline: Why and how the Kindle changes everything
review_body:     This is less a \"pros and cons\" review than a hopefully use...

Row 2:
──────
helpful_votes:   41393
product_title:   BIC Cristal For Her Ball Pen, 1.0mm, Black, 16ct (MSLP16-Blk)
review_headline: FINALLY!
review_body:     Someone has answered my gentle prayers and FINALLY designed ...

Row 3:
──────
helpful_votes:   41278
product_title:   The Mountain Kids 100% Cotton Three Wolf Moon T-Shirt
review_headline: Dual Function Design
review_body:     This item has wolves on it which makes it intrinsically swee...


0 rows in set. Elapsed: 0.139 sec. Processed 150.96 million rows, 1.81 GB (1.09 billion rows/s., 13.06 GB/s.)
Peak memory usage: 3.80 MiB.
```

Boom：**1,576 倍加速**——从 219 秒到 139 毫秒，读的数据少 40 倍，内存少 300 倍。

这个例子点出了惰性物化在 ClickHouse 各项 I/O 优化中的独特之处。

> 惰性物化不需要列过滤条件就能带来加速。索引和 PREWHERE 依赖查询谓词来跳过数据，而惰性物化纯粹靠推迟工作来提升性能——只在需要的时候加载需要的东西。

## 在查询执行计划中确认惰性物化

用 [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain#explain-plan) 子句查看查询的逻辑执行计划，就能观察到上一条查询的惰性物化：

```sql
EXPLAIN actions = 1
SELECT
    helpful_votes,
    product_title,
    review_headline,
    review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
SETTINGS
    query_plan_optimize_lazy_materialization = true;
```

```text
...
Lazily read columns: review_headline, review_body, product_title
  Limit
    Sorting
      ReadFromMergeTree
```

我们可以从下往上读这个算子计划，看到 ClickHouse 把三个大 String 列的读取推迟到了排序与 limit 之后。

## 一层一层，越来越快——现在更「懒」了

这段旅程始于一次全表扫描：220 秒、读取 72 GB、占用 1 GiB 内存。通过 ClickHouse 的分层 I/O 优化，我们一项技术一项技术地削掉了运行时间：

- ① **主键索引**裁剪掉不满足索引列（`review_date`、`product_category`）过滤条件的 granule。

- ② **PREWHERE** 提前过滤掉那些通过了索引、但不满足非索引列（`verified_purchase`、`star_rating`）过滤条件的 granule，减少了不必要的读取。

- ③ **惰性物化**把对大 `SELECT` 列（`product_title`、`review_headline`、`review_body`）的读取推迟到按 `helpful_votes` 排序并应用 `LIMIT` 之后。

![Blog-LAZY MATERIALIZATION.001.png](https://clickhouse.com/uploads/Blog_LAZY_MATERIALIZATION_001_d7b4526449.png)

每一层都有帮助，但对我们的数据集与查询形态来说，惰性物化改变了游戏规则。

结果是：

- 带过滤的查询从 220 秒 → 0.18 秒 = **超过 1,200 倍加速**
- 全表 Top N 查询从 219 秒 → 0.139 秒 = **超过 1,500 倍加速**

**同一张表。同一台机器。同一份 SQL。** 我们唯一改的，是 ClickHouse **如何**、**何时**读数据。

惰性物化不只是让 ClickHouse 更快，它补全了整个 I/O 优化栈。

而最「懒」的一点是？它（以及 PREWHERE）**默认就是开的**。你一根手指都不用动，速度就到手了。

---

## 总结

- **它解决的假设是什么**：此前所有 I/O 优化都在回答「读哪些 granule」，而惰性物化第一次回答「什么时候读哪一列」。前者靠谓词，后者靠执行计划的算子依赖顺序——这是正交的两个维度，所以能叠乘而不是替代。
- **为什么 `Top N` 场景收益最大**：`ORDER BY ... LIMIT N` 的执行顺序决定了只有排序列是「排在前面的刚需」，被 `SELECT` 的大列要到最后才回读 N 行。如果排序列小、被选列大（本文的 575 MiB vs 51 GiB，正好差 89 倍），省下的 I/O 就是数量级的。
- **没有过滤条件也能生效**：这是它区别于索引与 PREWHERE 的地方。全表 Top N 那条查询（219 秒 → 0.139 秒）说明，即使查询里一个 `WHERE` 都没有，只要能确定「大列只有 N 行会被真正输出」，推迟读取就是净收益。
- **有适用边界**：只在 `LIMIT` 查询上自动启用，且 `LIMIT` 值受 `query_plan_max_limit_for_lazy_materialization`（默认 10）限制。超过阈值不会启用，因为回读少量行是随机 I/O，N 大了会反噬。
- **容易踩的坑**：`EXPLAIN` 里那行 `Lazily read columns:` 是确认优化的最快方式；如果没看到它，先查 `LIMIT` 值是否超过阈值，再查 `query_plan_optimize_lazy_materialization` 是否为真。
- 一句话概括：ClickHouse 这次快的不是算得更少，而是**读得更晚**——把「读什么」的优化推进到了「什么时候读」。
