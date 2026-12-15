# ClickHouse 26.5 发布：ORDER BY…LIMIT 下推 JOIN、GROUP BY…LIMIT 短路与新 filesystem 表函数

> 原文标题：ClickHouse Release 26.5
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-05
> 发布日期：2026-06-01
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.5 包含 **38** 个新功能、**51** 项性能优化、**224** 个 bug 修复，是性能优化数量创纪录的一个版本。
- **`ORDER BY … LIMIT` 可以下推到 JOIN 之下**：当最外层 `SELECT` 的排序键只依赖 LEFT JOIN 的左侧（或 RIGHT JOIN 的右侧）时，先取 Top-N 再 join。TPC-H sf=100 上 **20.4 倍加速、峰值内存降约 175 倍**（1.88 GiB → 10.98 MiB）。开关 `query_plan_top_k_through_join` 默认开启。
- **`GROUP BY … LIMIT`（无 `ORDER BY`/`HAVING`/窗口函数）不再构建全部分组**：聚合表只保留前 `LIMIT + OFFSET` 个 key，600M 行的 `lineitem` 上 **11.9 倍加速、内存降约 185 倍**（8.58 GiB → 47.55 MiB）。开关 `optimize_trivial_group_by_limit_query` 默认开启。
- 新增 `filesystem` 表函数，可以把一个目录当成可查询的表来列出与统计文件。
- 新增 `url_base` 设置，`url` 表函数可以用相对路径；`LIMIT -N BY` 支持从每组末尾取行；SQL/JSON 的 `JSON_VALUE`/`JSON_QUERY` 支持一次传入多个路径。
- 实验性的 **Web Terminal**（`allow_experimental_webterminal`）以及按子查询粒度控制查询缓存（`use_query_cache_for_subqueries`）。

## 导读

26.5 的主题是「把工作挪到数据更少的那一侧」。两条头条优化都不是新的索引或引擎，而是改变算子顺序：把 `ORDER BY … LIMIT` 提到 join 之前，先筛出 100 行再 join；把 `GROUP BY` 的哈希表设上限，只保留前 N 个分组就停止累积。两者在 TPC-H 上的收益都是数量级的（20 倍与 12 倍），而代价只是两个默认开启的开关。除此之外还有一批「少打字」的改动：`filesystem` 表函数、`url_base`、负 `LIMIT BY`、多路径 SQL/JSON。读完这篇你能判断这两个优化什么时候不生效、benchmark 数字里哪部分是固定的、哪部分随数据形态变化。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 26.5 版本包含 38 个新功能 🌹、51 项性能优化 🦋、224 个 bug 修复 🐞。

本次发布见证了创纪录数量的性能优化，亮点包括穿越 JOIN 的 ORDER BY … LIMIT 下推（最快 20 倍）、避免构建无谓分组的 GROUP BY … LIMIT 捷径、可以直接对本地文件系统跑 SQL 的新 `filesystem` 表函数，以及更多内容！

## 新贡献者 {#new_contributors}

特别欢迎 26.5 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Abhinav Agarwal, Ahaan, Alex Kuleshov, Ashrith Bandla, Asish Kumar, Callum C, Felix Bernhard, Flavio Malavazi, Ian Rakhmatullin, Ilya Perstenev, JackFielding, Joe Redfern, Larry Snizek, Luc Leray, Rahul Nair, Roy Sindre Norangshol, Venkata  Vineel, Vincent Voyer, Yue, Yue Ni, functioncrafter, ibrahim karimeddin, mohaidoss, perst20, peter15914, sayondeep, zhangzhibiao, zxuhan7*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=P1IDAvsi7p8)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.5)。

## 把 ORDER BY … LIMIT 下推穿过 JOIN {#push_order_by_limit_through_join}

### 由 Alexey Milovidov 贡献

> 「我们每个版本都在优化 ClickHouse，我们继续优化，优化没有终点。」—— Alexey Milovidov 在 [ClickHouse 26.5 发布网络研讨会](https://www.youtube.com/live/P1IDAvsi7p8?si=5A3vFFIlNg51spxh&t=1512)上

### 把更多工作挪到 join 之前

在最近几个版本里，ClickHouse 一直在稳步把更多工作挪到 join 之前，让更少的数据穿过 join。例如，ClickHouse 已经会[把 JOIN 查询里复杂的 OR 条件下推](https://clickhouse.com/blog/clickhouse-release-25-10#push-down-of-complex-conditions-in-joins)，在 join 发生之前先过滤各张表。它还支持[运行时过滤器（runtime filter）](https://clickhouse.com/blog/clickhouse-release-25-10#bloom-filters-in-joins)——由 join 的右侧构建，在 join 执行前应用到左侧。

这个版本延续了这一主题，但下推的是另一种工作：不是 WHERE 谓词，而是 `ORDER BY … LIMIT` 子句——分析型负载里非常常见的一种形态。

### 从「先 join 再 limit」到「先 limit 再 join」

如果一条 LEFT JOIN 查询最外层的 SELECT 以 `ORDER BY … LIMIT` 结尾，并且排序键只依赖左表的列，ClickHouse 就可以把这个 `ORDER BY … LIMIT` 下推到 join 之下。

对 `RIGHT JOIN` 同理，前提是排序键只依赖**右表**的列。

举例来说，下面这条跑在 TPC-H 表上的查询要取最近 100 个订单，并带上客户信息：

```sql
SELECT
    o_orderkey,
    o_orderdate,
    o_totalprice,
    c_name,
    c_mktsegment
FROM orders
LEFT JOIN customer ON o_custkey = c_custkey
ORDER BY
    o_orderdate DESC,
    o_orderkey DESC
LIMIT 100;
```

这里 `ORDER BY` 只用了 `orders` 的列，而 `orders` 是 `LEFT JOIN` 的保留侧。这意味着 ClickHouse 不需要先把每个订单和它的客户 join 起来再应用 limit。

没有这个优化时，计划被迫先做昂贵的 join：

![Blog-release-26.05.001.png](https://clickhouse.com/uploads/Blog_release_26_05_001_5feb2264fa.png)

有了这个新优化，ClickHouse 可以把工作顺序颠倒过来：先从 `orders` 里找出前 100 行，然后只把这少量行与 `customer` join。

![Blog-release-26.05.002.png](https://clickhouse.com/uploads/Blog_release_26_05_002_abd55ce8d9.png)

你也可以从 [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain) 得到的查询计划里看到变化。开启优化后，计划里在 `orders` 表那一侧、与 `customer` 表 join 之前，会出现 Limit 和 Sorting 步骤：

```shell
Join

  ...

    Limit

      Sorting

        ReadFromMergeTree (sf100.orders)

  ...

ReadFromMergeTree (sf100.customer)
```

一个不错的副作用是，ClickHouse 早已把下推后的 `ORDER BY … LIMIT` 当作一等查询形态来处理。正如我们[专门讲 Top-N 优化的文章](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)所述，ClickHouse 已经为这种形态积累了好几项引擎级优化。

这个优化由新的 [`query_plan_top_k_through_join`](https://clickhouse.com/docs/operations/settings/settings#query_plan_top_k_through_join) 设置控制，默认启用。

{{< figure src="/images/posts/clickhouse/blog-0348-clickhouse-release-26-05/01-flow.svg" caption="下推前后：原来 165M 行订单全部进 join 再排序取 100 行；下推后先在 orders 上做 Top-100，只有 100 行进入 join。" >}}

### 基准测试：快 20 倍、内存少 175 倍

为了评估影响，我们在 AWS EC2 `m6i.8xlarge`（32 vCPU、128 GiB 内存）上创建并加载了[规模因子为 100 的 TPC-H schema](https://clickhouse.com/docs/getting-started/example-datasets/tpch)。

首先，我们通过设置 `query_plan_top_k_through_join = 0` 关掉新的 `ORDER BY … LIMIT` 下推，跑三遍，取最快的一次作为基线：

```shell
Elapsed: 2.153 sec. Processed 165.00 million rows, 3.23 GB (76.65 million rows/s., 1.50 GB/s.)
Peak memory usage: 1.87 GiB.

Elapsed: 1.878 sec. Processed 165.00 million rows, 3.23 GB (87.87 million rows/s., 1.72 GB/s.)
Peak memory usage: 1.88 GiB.

Elapsed: 2.197 sec. Processed 165.00 million rows, 3.23 GB (75.10 million rows/s., 1.47 GB/s.)
Peak memory usage: 1.87 GiB.
```

然后通过设置 `query_plan_top_k_through_join = 1` 打开优化，跑同一条查询：

```shell
Elapsed: 0.093 sec. Processed 165.22 million rows, 2.18 GB (1.78 billion rows/s., 23.45 GB/s.)
Peak memory usage: 11.46 MiB.

Elapsed: 0.092 sec. Processed 165.22 million rows, 2.18 GB (1.80 billion rows/s., 23.70 GB/s.)
Peak memory usage: 13.72 MiB.

Elapsed: 0.092 sec. Processed 165.22 million rows, 2.18 GB (1.79 billion rows/s., 23.53 GB/s.)
Peak memory usage: 10.98 MiB.
```

取每种配置下最快的一次，差距很显著：

| 设置 | 最快耗时 | 峰值内存 | 读取数据量 |
|---|---|---|---|
| 关闭下推 | 1.878 sec | 1.88 GiB | 3.23 GB |
| 开启下推 | 0.092 sec | 10.98 MiB | 2.18 GB |
| 提升 | **快 20.4 倍** | **少约 175 倍内存** | **少读 1.5 倍数据** |

> 这个基准测试已经显示出**运行时 20.4 倍提升**和约 **175 倍的峰值内存下降**。

这些数字并不是固定上限。收益取决于输入表的大小、被 join 行的宽度、选择的列，以及 LIMIT 的值。

## 没有 ORDER BY 的 GROUP BY … LIMIT {#group_by_limit_no_order_by}

### 由 Amos Bird 贡献

### 把 Top-N 优化思路扩展到 GROUP BY

ClickHouse 早已把 Top-N 查询当作一等查询形态。正如我们[专门讲 Top-N 优化的文章](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)所述，ClickHouse 为带 `ORDER BY … LIMIT` 的查询积累了好几项引擎级优化，包括流式执行、按序读取（read-in-order）、惰性读取，以及基于数据跳过的 Top-N 剪枝。

这个版本把同样的思路扩展到另一种形态：不带 `ORDER BY` 的 `GROUP BY … LIMIT` 查询。

考虑一条按某个 key 分组、然后应用 `LIMIT`，但没有 `ORDER BY`、没有 `HAVING` 子句、也没有窗口函数的查询。在这种情况下，查询并没有要求最小的 key、最大的 key、最频繁的 key，或者任何特定顺序的 key。它只要求**任意 N 个不同的分组 key**。

举例来说，因为我们在上一节的基准测试中已经加载了 TPC-H 数据集，这里可以直接复用。下面这条查询从 `lineitem` 表中取任意 100 个不同的订单 key：

```sql
SELECT l_orderkey
FROM lineitem
GROUP BY l_orderkey
LIMIT 100;
```

### 从「全部分组再 limit」到「只保留 N 个分组」

在 TPC-H 规模因子 100 下，`lineitem` 有 6 亿行、1.5 亿个不同的 `l_orderkey` 值。

没有这个新优化时，ClickHouse 把该查询当作普通 `GROUP BY` 处理：扫描输入的过程中，每个新出现的 `l_orderkey` 都会在[聚合哈希表](https://clickhouse.com/blog/clickhouse-parallel-replicas#how-clickhouse-makes-group-by-fast)里新建一个条目。只有聚合结果全部构建完成后，`LIMIT 100` 才把输出缩减为 100 行。

![Blog-release-26.05.003.png](https://clickhouse.com/uploads/Blog_release_26_05_003_03f393fa9d.png)

在这个版本中，ClickHouse 能识别出这种特殊形态，从而避免构建那些不可能影响结果的分组。该优化由新的 [`optimize_trivial_group_by_limit_query`](https://clickhouse.com/docs/operations/settings/settings#optimize_trivial_group_by_limit_query) 设置控制，默认启用。

对符合条件的查询，ClickHouse 会在内部把[聚合上限](https://clickhouse.com/docs/operations/settings/settings#max_rows_to_group_by)设为 `LIMIT + OFFSET`，并使用值为 `'any'` 的 [`group_by_overflow_mode`](https://clickhouse.com/docs/operations/settings/settings#group_by_overflow_mode)。实践中的含义是：一旦聚合哈希表里装下了前 100 个不同的 `l_orderkey` 值，新的 key 就被忽略，而不再作为新分组加入。

![Blog-release-26.05.004.png](https://clickhouse.com/uploads/Blog_release_26_05_004_0dabca7c6d.png)

扫描仍然会处理完输入，但主存里的聚合状态始终很小：100 个分组，而不是朝着 1.5 亿增长。

### 基准测试：快 11.9 倍、内存少 185 倍

为了评估影响，我们在 AWS EC2 m6i.8xlarge（32 vCPU、128 GiB 内存）上重新跑了这条查询。首先通过设置 `optimize_trivial_group_by_limit_query = 0` 关掉优化，取三次中最快的一次作为基线：

```shell
Elapsed: 0.853 sec. Processed 600.04 million rows, 2.40 GB (703.29 million rows/s., 2.81 GB/s.)
Peak memory usage: 8.60 GiB.

Elapsed: 0.806 sec. Processed 600.04 million rows, 2.40 GB (744.07 million rows/s., 2.98 GB/s.)
Peak memory usage: 8.58 GiB.

Elapsed: 0.809 sec. Processed 600.04 million rows, 2.40 GB (742.06 million rows/s., 2.97 GB/s.)
Peak memory usage: 8.57 GiB.
```

然后通过设置 `optimize_trivial_group_by_limit_query = 1` 打开优化，跑同一条查询：

```shell
Elapsed: 0.069 sec. Processed 600.04 million rows, 2.40 GB (8.76 billion rows/s., 35.03 GB/s.)
Peak memory usage: 47.54 MiB.

Elapsed: 0.070 sec. Processed 600.04 million rows, 2.40 GB (8.54 billion rows/s., 34.16 GB/s.)
Peak memory usage: 47.54 MiB.

Elapsed: 0.068 sec. Processed 600.04 million rows, 2.40 GB (8.79 billion rows/s., 35.17 GB/s.)
Peak memory usage: 47.55 MiB.
```

取每种配置下最快的一次：

| 设置 | 最快耗时 | 处理行数 | 读取数据量 | 峰值内存 |
|---|---|---|---|---|
| 关闭优化 | 0.806 sec | 600.04 million | 2.40 GB | 8.58 GiB |
| 开启优化 | 0.068 sec | 600.04 million | 2.40 GB | 47.55 MiB |
| 提升 | **快 11.9 倍** | 相同 | 相同 | **少约 185 倍内存** |

> 优化后的查询**快 11.9 倍**，峰值内存减少约 **185 倍**。

> 💡 **译注**：注意这里「处理行数」和「读取数据量」都没变——省下来的不是 IO，而是哈希表的增长。这也解释了为什么它只对「无 `ORDER BY`」的 `GROUP BY … LIMIT` 成立：一旦有 `ORDER BY`，你就需要全部 group 才能确定 Top-N，跳过分组会直接改变结果。附带的一个坑是：`GROUP BY … LIMIT` 返回哪 100 个 key 本来就是不确定的（除非同时有 `ORDER BY`），所以省掉剩余分组并没有牺牲确定性——但如果你依赖某次运行的返回顺序写死了下游逻辑，那本来就是 bug。

## filesystem 表函数 {#filesystem_table_function}

### 由 Ilya Perstenev、Ilya Yatsishin、Alexey Milovidov 贡献

ClickHouse 25.6 还引入了 `filesystem` 表函数，让我们可以把一个目录当作可查询的表来列出和分析。

> 功能演示视频：[YouTube](https://www.youtube.com/watch?v=e4l3XwpgXmE)

> 💡 **译注**：原文此处写的是「ClickHouse 25.6 还引入了 `filesystem` 表函数」，但这一节属于 26.5 的发布说明，且上下文都在讲本次发布的新功能，25.6 应为笔误。译文按原文照录「25.6」以保持可核对性，实际请以 26.5 为准。之所以值得指出，是因为发布说明常被当成版本兼容性的依据——若你要按「25.6 起可用」去写升级计划，会踩空。

`filesystem` 暴露的完整 schema 覆盖了文件系统自省所需要的一切：

```sql
DESCRIBE filesystem();
```

```shell
┌─name──────────────┬─type───────────────────────────────────────────────┐
│ path              │ String                                             │
│ name              │ String                                             │
│ type              │ Enum8('none' = 0, 'not_found' = 1, 'regular' = 2, ⋯│
│ size              │ Nullable(UInt64)                                   │
│ depth             │ UInt16                                             │
│ modification_time │ Nullable(DateTime64(6))                            │
│ is_symlink        │ Bool                                               │
│ content           │ Nullable(String)                                   │
│ owner_read        │ Bool                                               │
│ owner_write       │ Bool                                               │
│ owner_exec        │ Bool                                               │
│ group_read        │ Bool                                               │
│ group_write       │ Bool                                               │
│ group_exec        │ Bool                                               │
│ others_read       │ Bool                                               │
│ others_write      │ Bool                                               │
│ others_exec       │ Bool                                               │
│ set_gid           │ Bool                                               │
│ set_uid           │ Bool                                               │
│ sticky_bit        │ Bool                                               │
│ file              │ String                                             │
└───────────────────┴────────────────────────────────────────────────────┘
```

如果在 clickhouse-local 里不带参数调用它，它会列出当前目录下的文件：

```sql
SELECT path, name FROM filesystem();
```

```shell
┌─path──────────────────────────────────────────────┬─name──────────────────────┐
│ /Users/markhneedham/projects/release-posts/26.5   │ clickhouse                │
│ /Users/markhneedham/projects/release-posts/26.5   │ .claude                   │
└───────────────────────────────────────────────────┴───────────────────────────┘
```

它能访问的文件系统范围与启动 ClickHouse 的那个用户相同。如果通过 ClickHouse Server 调用，它会列出 `user_files` 目录中的文件。

我的机器上有很多大的视频文件，我（更准确地说，是 Claude！）通常得跑一堆 Unix 命令才能找到它们。有了这个新函数，一句查询就够了：

```sql
SELECT path, name, formatReadableSize(size), modification_time
FROM filesystem('/Users/markhneedham/projects/videos')
WHERE type = 'regular' AND name LIKE '%.braw'
ORDER BY size DESC
LIMIT 3
FORMAT Vertical;
```

```shell
Row 1:
──────
path:                     /Users/markhneedham/projects/videos/20260212-Sample
name:                     A001_10150625_C183 2.braw
formatReadableSize(size): 26.75 GiB
modification_time:        2025-10-15 06:25:08.529999

Row 2:
──────
path:                     /Users/markhneedham/projects/videos/20260217-AsyncInserts
name:                     A001_09290151_C176.braw
formatReadableSize(size): 21.70 GiB
modification_time:        2025-09-29 01:51:47.820000

Row 3:
──────
path:                     /Users/markhneedham/projects/videos/20260123-PGCHStack
name:                     A001_08021314_C119.braw
formatReadableSize(size): 21.54 GiB
modification_time:        2025-08-02 13:14:33.260000
```

然后我把这条查询包成了一个 skill，让 Claude 能更快地找到可以删掉以腾出空间的文件。

## url 表函数的 url_base {#url_base}

### 由 Alexey Milovidov 贡献

如果你经常用 `url` 表函数，大概已经把同一个 base URL 敲了几十遍。新的 `url_base` 设置让你只设一次，之后到处用相对路径。

在处理 [Amazon 客户评论数据集](https://clickhouse.com/docs/getting-started/example-datasets/amazon-reviews)时，我们可以这样设置 URL 基址：

```bash
SET url_base = 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/amazon_reviews/';
```

然后就可以这样查 2014 年的评论：

```sql
SELECT
    count(),
    round(avg(star_rating), 2) AS stars,
    round(avg(helpful_votes), 2) AS votes
FROM url('amazon_reviews_2014.snappy.parquet')
```

```shell
┌──count()─┬─stars─┬─votes─┐
│ 44127569 │  4.23 │  0.96 │
└──────────┴───────┴───────┘
```

如果我们要查 2015 年的：

```sql
SELECT
    count(),
    round(avg(star_rating), 2) AS stars,
    round(avg(helpful_votes), 2) AS votes
FROM url('amazon_reviews_2015.snappy.parquet')
```

```shell
┌──count()─┬─stars─┬─votes─┐
│ 41905631 │  4.25 │  0.74 │
└──────────┴───────┴───────┘
```

## 负的 LIMIT BY {#negative_limit_by}

### 由 Nihal Z. Miaji 贡献

26.5 版本还加入了负的 limit by，让我们可以从每组的末尾而不是开头挑行。

我们用我最喜欢的 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)来演示它如何工作，先看下面这条查询——它找出所有名字里含 `Yorkshire` 的郡中，按区划分的房价中位数：

```sql
SELECT county, district, median(price)
FROM uk_price_paid
WHERE county ILIKE '%Yorkshire%'
GROUP BY ALL
ORDER BY median(price) DESC;
```

```shell
┌─county───────────────────┬─district─────────────────┬─median(price)─┐
│ NORTH YORKSHIRE          │ NORTH YORKSHIRE          │        263000 │
│ NORTH YORKSHIRE          │ HARROGATE                │        185000 │
│ NORTH YORKSHIRE          │ HAMBLETON                │        170000 │
│ NORTH YORKSHIRE          │ RYEDALE                  │        160000 │
│ NORTH YORKSHIRE          │ RICHMONDSHIRE            │        150000 │
│ NORTH YORKSHIRE          │ CRAVEN                   │        149250 │
│ NORTH YORKSHIRE          │ SELBY                    │        144995 │
│ EAST RIDING OF YORKSHIRE │ EAST RIDING OF YORKSHIRE │        132000 │
│ WEST YORKSHIRE           │ LEEDS                    │        129997 │
│ NORTH YORKSHIRE          │ SCARBOROUGH              │        120000 │
│ SOUTH YORKSHIRE          │ SHEFFIELD                │        115000 │
│ WEST YORKSHIRE           │ KIRKLEES                 │        114950 │
│ WEST YORKSHIRE           │ WAKEFIELD                │      112997.5 │
│ SOUTH YORKSHIRE          │ ROTHERHAM                │        102500 │
│ WEST YORKSHIRE           │ CALDERDALE               │        101000 │
│ WEST YORKSHIRE           │ BRADFORD                 │        100000 │
│ SOUTH YORKSHIRE          │ DONCASTER                │         98500 │
│ SOUTH YORKSHIRE          │ BARNSLEY                 │         95000 │
│ WEST YORKSHIRE           │ EAST YORKSHIRE           │         94950 │
└──────────────────────────┴──────────────────────────┴───────────────┘
```

我们本来就能选出每个郡分组里的前两行，也就是每个郡里房价中位数最高的两个区：

```sql
SELECT county, district, median(price)
FROM uk_price_paid
WHERE county ILIKE '%Yorkshire%'
GROUP BY ALL
ORDER BY median(price) DESC
LIMIT 2 BY county
```

```shell
┌─county───────────────────┬─district─────────────────┬─median(price)─┐
│ NORTH YORKSHIRE          │ NORTH YORKSHIRE          │        262000 │
│ NORTH YORKSHIRE          │ HARROGATE                │        185000 │
│ EAST RIDING OF YORKSHIRE │ EAST RIDING OF YORKSHIRE │      130972.5 │
│ WEST YORKSHIRE           │ LEEDS                    │        130000 │
│ WEST YORKSHIRE           │ KIRKLEES                 │        115000 │
│ SOUTH YORKSHIRE          │ SHEFFIELD                │        115000 │
│ SOUTH YORKSHIRE          │ ROTHERHAM                │        105000 │
└──────────────────────────┴──────────────────────────┴───────────────┘
```

但有了负的 limit by，我们也能选出每个郡分组里的最后两行，也就是每个郡里房价中位数最低的两个区。

```sql
SELECT county, district, median(price)
FROM uk_price_paid
WHERE county ILIKE '%Yorkshire%'
GROUP BY ALL
ORDER BY median(price) DESC
LIMIT -2 BY county;
```

```shell
┌─county───────────────────┬─district─────────────────┬─median(price)─┐
│ NORTH YORKSHIRE          │ SELBY                    │        145000 │
│ EAST RIDING OF YORKSHIRE │ EAST RIDING OF YORKSHIRE │        132500 │
│ NORTH YORKSHIRE          │ SCARBOROUGH              │        122000 │
│ SOUTH YORKSHIRE          │ DONCASTER                │         99000 │
│ WEST YORKSHIRE           │ BRADFORD                 │         97500 │
│ SOUTH YORKSHIRE          │ BARNSLEY                 │         94950 │
│ WEST YORKSHIRE           │ EAST YORKSHIRE           │         94950 │
└──────────────────────────┴──────────────────────────┴───────────────┘
```

## 多路径 SQL/JSON {#multi_path_sql_json}

### 由 Kevinyhzou、Alexey Milovidov 贡献

使用 `JSON_VALUE` 和 `JSON_QUERY` 函数时，我们现在可以传入一个 tuple 或 array 形式的路径，得到一个 tuple 或 array 形式的结果字符串，而 JSON 只解析一次。

我们用一个表示 Open House 大会的 JSON 字符串来演示，先用新的 `prettyPrintJSON` 函数把它打印出来：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT prettyPrintJSON(conf) FORMAT Raw;
```

```shell
{
    "name": "Open House 2026",
    "tagline": "The real-time database for AI conference",
    "dates": {
        "workshops": "2026-05-26",
        "conference": [
            "2026-05-27",
            "2026-05-28"
        ]
    },
    "venue": {
        "name": "Convene 100 Stockton",
        "address": "40 O'Farrell St, San Francisco, CA 94108"
    }
}

1 row in set. Elapsed: 0.003 sec.
```

要返回字符串，比如我们想返回一个包含名称和场地的 tuple，就用 `JSON_VALUE` 函数：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT JSON_VALUE(conf, ('$.name', '$.venue.name'));
```

```shell
┌─JSON_VALUE(conf, ('$.name', '$.venue.name'))─┐
│ ('Open House 2026','Convene 100 Stockton')   │
└──────────────────────────────────────────────┘
```

我们也可以把 JSON 路径以 array 而不是 tuple 的形式传入：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT JSON_VALUE(conf, ['$.name', '$.venue.name']);
```

```shell
┌─JSON_VALUE(conf, ['$.name', '$.venue.name'])─┐
│ ['Open House 2026','Convene 100 Stockton']   │
└──────────────────────────────────────────────┘
```

但 `dates.conference` 是一个数组，所以如果我们试图用 `JSON_VALUE` 取它，会得到一个空字符串：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT JSON_VALUE(conf, ('$.name', '$.dates.conference'));
```

```shell
┌─JSON_VALUE(c⋯nference'))─┐
│ ('Open House 2026','')   │
└──────────────────────────┘
```

我们可以用从 0 开始的数组下标读取该数组里的单个值：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT JSON_VALUE(conf, ('$.dates.conference[0]', '$.dates.conference[1]'));
```

```shell
┌─JSON_VALUE(co⋯ference[1]'))─┐
│ ('2026-05-27','2026-05-28') │
└─────────────────────────────┘
```

另一种情况：如果我们想把日期按数组返回、把整个 venue 对象返回，就应该改用 `JSON_QUERY`：

```sql
WITH '{
  "name": "Open House 2026",
  "tagline": "The real-time database for AI conference",
  "dates": {
    "workshops": "2026-05-26",
    "conference": ["2026-05-27", "2026-05-28"]
  },
  "venue": {
    "name": "Convene 100 Stockton",
    "address": "40 O''Farrell St, San Francisco, CA 94108"
  }
}' AS conf
SELECT JSON_QUERY(conf, ('$.dates.conference', '$.venue'))
FORMAT Raw;
```

输出为可读性重排后如下：

```shell
(
  '[["2026-05-27","2026-05-28"]]',
  '[{"name":"Convene 100 Stockton","address":"40 O\'Farrell St, San Francisco, CA 94108"}]'
)
```

注意 `JSON_QUERY` 总是把结果包在 `[]` 里，所以数组值会被包两层。

## Web Terminal {#web-terminal}

### 由 Alexey Milovidov 贡献

26.5 版本还引入了实验性的浏览器内 clickhouse-client。你可以在配置文件中加入下面这行来启用它：

*config.d/webterminal.yaml*

```yaml
allow_experimental_webterminal: true
```

然后访问 [http://localhost:8123/webterminal](https://play.clickhouse.com/webterminal?user=play)，你会看到类似这样的界面：

![Screenshot 2026-06-01 at 11.06.21.png](https://clickhouse.com/uploads/Screenshot_2026_06_01_at_11_06_21_c593922553.png)

## 子查询的查询缓存

### 由 Nikita Barannik、Vincent Voyer 贡献

现在可以按子查询粒度控制查询缓存了。

此前也可以用 `use_query_cache` 设置给最外层查询开启查询缓存：

```sql
SELECT * FROM (SELECT * FROM table)
SETTINGS use_query_cache = 1;
```

如果我们要给子查询启用查询缓存，从 26.5 起可以把该设置作为子查询的后缀：

```sql
SELECT *
FROM (
  SELECT *
  FROM table
  SETTINGS use_query_cache = 1
);
```

我们也可以用 `use_query_cache_for_subqueries` 设置，把查询缓存传播到所有子查询：

```sql
SELECT * FROM (SELECT * FROM table)
SETTINGS use_query_cache_for_subqueries = 1;
```

或者，我们可以把查询缓存传播到所有子查询，但在其中一个里关掉它：

```sql
SELECT *
FROM (SELECT * FROM table1) t1
NATURAL JOIN (SELECT * FROM table2 SETTINGS use_query_cache = 0) t2
SETTINGS use_query_cache_for_subqueries = 1;
```

---

## 总结

- **两个头条优化都是「改变算子顺序」，不是新索引**：`query_plan_top_k_through_join` 把 Top-N 提到 join 之前，`optimize_trivial_group_by_limit_query` 把聚合哈希表设上限。两者都默认开启，无需配置就能受益。
- **收益取决于数据形态，别把 benchmark 当固定值**：原文明确说 20.4 倍/175 倍受输入表大小、join 行宽度、所选列和 LIMIT 值影响；`GROUP BY … LIMIT` 的 11.9 倍则依赖「读的数据不变、只是不再累积分组」这个前提。
- **两个优化的适用条件都很窄**：`ORDER BY` 的排序键必须只落在 LEFT JOIN 的保留侧（或 RIGHT JOIN 的右表），`GROUP BY … LIMIT` 则必须没有 `ORDER BY`/`HAVING`/窗口函数——一旦有排序，跳过分组就会改变结果。
- **`filesystem` 表函数的权限边界要注意**：它在 clickhouse-local 下能看启动用户能看的全部路径，通过 Server 调用则被限制在 `user_files` 目录，不要指望它能读任意路径。
- **负 `LIMIT BY` 与多路径 SQL/JSON 属于「少写一层子查询」的体验改进**：前者省掉 `row_number()` 反转，后者省掉为每个路径各写一次 `JSON_VALUE` 并重复解析 JSON。
