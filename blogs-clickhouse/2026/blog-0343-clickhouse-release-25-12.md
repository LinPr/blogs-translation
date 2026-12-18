# ClickHouse 25.12 发布：Top-N 跳索引剪枝、连接式惰性读取、DPsize 连接重排序

> 原文标题：ClickHouse Release 25.12
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-12
> 发布日期：2026-01-12
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.12 包含 **26** 个新功能 🎄、**31** 项性能优化 ⛸、**129** 个 bug 修复 ☃。
- **Top-N 查询**（`ORDER BY … LIMIT N`）可用**数据跳过索引**做 granule 级 min/max 比较，在读取任何数据**之前**就跳掉不可能影响结果的 granule：读取量降低 **1–2 个数量级**，查询提速 **5–10 倍**，表越大、缓存越冷收益越大。
- **惰性读取改用连接式执行模型**：不再「每行回读 M 列」，而是先把行标识物化，再做**一次批量 join 回基表**；`LIMIT 100000` 的宽表查询从 **38.7 秒**降到 **0.513 秒**（约 **75 倍**），比完全关掉惰性读取（7.014 秒、峰值 77 GiB 内存）也快 **14 倍**。
- `query_plan_max_limit_for_lazy_materialization` 的默认值从 **10** 提到 **10000**——旧的保守默认值曾让大 `LIMIT` 场景下惰性读取反而更慢。
- **DPsize 连接重排序**上线（实验设置 `query_plan_optimize_join_order_algorithm`）：在 8 表 TPC-H 查询上比 greedy 快约 **4.7%**，表越多、关系大小差异越大，收益越明显。
- **文本索引进入 beta**，并且必须显式指定 `tokenizer`（不能再用 `default`）；同时新增 `dictGetKeys` 反向字典查询、**非常量 `IN`** 列表、以及用于 webhook 验签的 `HMAC` 函数。

## 导读

25.12 的三项性能改动其实是同一条思路的三种实现：在真正读数据之前尽可能多地把数据排除掉。Top-N 查询开始利用跳过索引的 granule 级 min/max 元数据做动态阈值剪枝；惰性读取把逐行回读换成一次批量 join，使大 LIMIT 不再被自身开销拖死；连接重排序则从 DPsize 的穷举里找到中间结果更小的执行顺序。功能侧补了三块长期缺口：文本索引转 beta（同时收紧了 `tokenizer` 的必填要求）、`dictGetKeys` 支持反向查键、`HMAC` 让 ClickHouse 自己就能当带验签的 webhook 接收端。对读者来说，这四块里既有可以直接吃到收益的，也有需要改设置或改 schema 才生效的。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.12 版本包含 **26** 个新功能 🎄、**31** 项性能优化 ⛸、**129** 个 bug 修复 ☃。

本次发布带来了用数据跳过索引加速的 Top-N 查询、连接式执行模型带来的更快惰性读取，以及更多内容！

## 新贡献者

特别欢迎 25.12 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Alex Soffronow Pagonidis, Alexey Bakharew, Govind R Nair, Jeremy Aguilon, Kirill Kopnev, LeeChaeRok, MakarDev, Paresh Joshi, Revertionist, Sam Kaessner, Seva Potapov, Shaurya Mohan, Sümer Cip, Yonatan-Dolan, alsugiliazova, htuall, ita004, jetsetbrand, mostafa, punithns97, rainac1*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/embed/UdxLygnjsRY)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.12/)。

## 用数据跳过索引加速 Top-N 查询

### 由 Shankar Iyer 贡献

> **为什么这件事重要**
>
> ClickHouse 是 [ClickBench](https://benchmark.clickhouse.com/) 上最快的生产级分析型 DBMS，该基准基于[真实世界的 Web 分析流量](https://github.com/ClickHouse/ClickBench/?tab=readme-ov-file#overview)，并公布了 70 多个数据库系统的结果。在所有一等支持 JSON 的主流引擎中，它也是 [JSONBench](https://jsonbench.com/) 上最快的生产级分析系统。
>
> ClickHouse 的性能领先来自对常见分析查询模式的**大量**[引擎级优化](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#meticulous-attention-to-detail)。**Top-N 查询**就是其中一种模式，它们在真实负载中频繁出现：ClickBench 里[超过一半](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse/queries.sql)的查询、JSONBench 里[相当大一部分](https://github.com/ClickHouse/JSONBench/blob/main/clickhouse/queries.sql)查询都遵循 Top-N 模式。本节聚焦 ClickHouse 为让 Top-N 查询更快所做的具体优化。

**Top-N 查询**（例如 `ORDER BY … LIMIT N`）是最常见的分析型查询模式之一，在仪表盘、监控、排行榜报告和探索式分析中频繁出现。

在 ClickHouse 25.12 中，我们引入一项新优化，通过**数据跳过索引**避免读取不可能影响 Top-N 结果的数据，从而让这类查询显著更快。

ClickHouse 现在不再扫描所有相关 granule 之后再排序或过滤，而是把当前 Top-N 阈值与 **granule 级 min/max 元数据**做比较，**在读取任何数据之前**跳过整个 granule。这在两种场景下都成立：

* **静态地**，适用于没有谓词的简单 Top-N 查询，以及

* **动态地**，适用于带过滤条件的查询——阈值随执行推进而不断收紧。

在我们的测试中，这把读取的数据量降低了**一到两个数量级**，把 Top-N 查询提速 **5–10 倍**；在超大表和冷缓存上收益更大。

**关于内部实现细节（含示例与基准测试）的完整说明，见独立深度文章：** **[ClickHouse 如何用 granule 级数据跳过让 Top-N 查询更快](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)**

> **社区反馈**
>
> 我们收到了社区成员 Michael Jarrett（[@EmeraldShift](https://github.com/EmeraldShift)）的[初步反馈](https://github.com/ClickHouse/ClickHouse/pull/89835#issuecomment-3566807610)。他参与了最近若干 issue 和 pull request，并在非常大的生产表上测试了这些优化。
>
> 他观察到这个跳过索引优化**快得惊人，在 500 亿行的表上不到 0.2 秒**，这既验证了性能特征，也在真实场景中验证了整体设计。后续改进会让它更快。

> 💡 **译注**：这里的「静态 vs 动态」是两种完全不同的剪枝时机。没有过滤条件时，Top-N 的阈值在开始读数据前就已确定（比如 `LIMIT 10 ORDER BY ts DESC` 已知要找最大的 10 个值），于是所有 granule 可以一次比完；有过滤条件时，阈值要等前一批 granule 处理完才知道，越往后越紧，所以只能边跑边剪。这也是为什么收益随表变大而放大——可跳过的 granule 数量随数据量增长，而阈值收敛得越来越早。

## 连接式执行模型带来的更快惰性读取

### 由 Nikolai Kochetov 贡献

上一节我们介绍过[**惰性读取**](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)，它是加速 Top-N 查询的底层优化之一：把非排序列的读取推迟到最终结果集确定之后。

在 ClickHouse 25.12 中，惰性读取本身变得显著更快。底层执行模型被重新设计，使惰性读取能高效扩展到**更大的 LIMIT 值**，并释放出额外性能。

### 25.12 之前的惰性读取

惰性读取最初引入时，刻意配了一个保守的默认值。

当时的执行模型是这样的：

1. ClickHouse 先只读取排序所需的列。

2. 在确定 Top-N 行之后，**逐行**取回其余被选中的列。

这意味着，如果查询返回 **N 行**、选了 **M 个非排序列**，ClickHouse 大约要执行 **N × M 次单列读取**。

这虽然避免了读取不必要的数据，但也产生了大量小而分散的读取。对较大的 LIMIT 值，这些逐行查找的开销可能超过延迟 I/O 带来的好处。

正因如此，[最初那篇惰性物化博客](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)里写道：

> 注意：惰性物化会对 `LIMIT N` 查询自动生效，但仅在 N 低于某个阈值时。这由 `query_plan_max_limit_for_lazy_materialization` 设置控制（**默认值：10**）。

### 25.12 改了什么

在 ClickHouse 25.12 中，惰性读取切换为**连接式执行模型**，复用了「普通」join 那套向量化、并行的执行模型，因此即使 LIMIT 很大也很高效。

概念上，pipeline 现在长这样：

1. 读取 `ORDER BY` 涉及的列，确定 Top-N 行（不变）。

2. 物化一组紧凑的行标识。

3. **执行一次批量查找，把这些行标识 join 回基表**。

[query_plan_max_limit_for_lazy_materialization](https://clickhouse.com/docs/operations/settings/settings#query_plan_max_limit_for_lazy_materialization) 的默认值现在是 **10000**。之所以还有这个上限，是因为惰性读取仍需要对惰性物化的列做一次排序，在非常大的 LIMIT 下这会变得明显。

惰性读取与[按序读取执行](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes#utilize-indexes-for-preventing-resorting-and-enabling-short-circuiting)依然配合良好，后者通常比完整排序占用更少内存。

### 演示

我们用与上一节相同的[匿名化 Web 分析数据集](https://clickhouse.com/docs/getting-started/example-datasets/metrica)来说明效果。数据[导入](https://pastila.nl/?00239aa4/4acd8d1e7c548d73fb3681859739d0f4#Ho1IpeLvb21ELTi9hfr8rw==GCM)在一台 AWS m6i.8xlarge 实例（32 核、128 GB 内存）上，配 gp3 EBS 卷。

为了给惰性读取施压，我们用一个 **LIMIT 大到 100,000 行**的 Top-N 查询。

在这个实验里，我们把 [query_plan_max_limit_for_lazy_materialization](https://clickhouse.com/docs/operations/settings/settings#query_plan_max_limit_for_lazy_materialization) 设为 `0`，显式关掉惰性物化的 LIMIT 上限，让惰性读取不受限制地生效。

```sql
SELECT *
FROM hits
ORDER BY EventTime
LIMIT 100000
FORMAT Hash
SETTINGS query_plan_max_limit_for_lazy_materialization = 0;
```

#### 25.12 之前的惰性读取

在 ClickHouse 25.11 中，惰性读取仍然逐行物化其余列。

对这个查询而言，这意味着要为 **100,000 行 Top-N 结果**的每一行取回 **104 个非排序列**——大约 **1000 万次单列查找**。

三次运行中最快的一次耗时 **38.7 秒**：

```shell
100000 rows in set. Elapsed: 38.702 sec. Processed 100.00 million rows, 1.20 GB (2.58 million rows/s., 31.01 MB/s.)
Peak memory usage: 981.92 MiB.

100000 rows in set. Elapsed: 34.193 sec. Processed 100.00 million rows, 1.20 GB (2.92 million rows/s., 35.09 MB/s.)
Peak memory usage: 977.59 MiB.

100000 rows in set. Elapsed: 34.152 sec. Processed 100.00 million rows, 1.20 GB (2.93 million rows/s., 35.14 MB/s.)
Peak memory usage: 953.25 MiB.
```

如前所述，对较大的 Top-N 上限（比如本例的 `LIMIT 100000`），逐行惰性物化的开销可能超过延迟 I/O 带来的好处。

我们可以通过完全关闭惰性读取来说明这一点。把 `query_plan_optimize_lazy_materialization = false`，ClickHouse 会退回一开始就把所有选中的列全部读出来，从而避免逐行查找开销。

关闭惰性读取后，三次运行中最快的一次耗时 **7.014 秒**：

```shell
100000 rows in set. Elapsed: 7.910 sec. Processed 100.00 million rows, 56.83 GB (12.64 million rows/s., 7.18 GB/s.)
Peak memory usage: 73.75 GiB.

100000 rows in set. Elapsed: 7.847 sec. Processed 100.00 million rows, 56.83 GB (12.74 million rows/s., 7.24 GB/s.)
Peak memory usage: 76.67 GiB.

100000 rows in set. Elapsed: 7.014 sec. Processed 100.00 million rows, 56.83 GB (14.26 million rows/s., 8.10 GB/s.)
Peak memory usage: 77.58 GiB.
```

这就解释了为什么惰性读取最初配的是保守默认值。对大 LIMIT 值，急切顺序读可以胜过逐行惰性物化，尽管它需要读多得多的数据、占用多得多的内存。

#### 25.12 中的惰性读取

ClickHouse 现在不再为每一行单独取 104 列，而是执行一次类似 join 的批量操作，一次为 Top-100,000 行物化所有其余列。

三次运行中最快的一次耗时 **0.513 秒**：

```shell
100000 rows in set. Elapsed: 0.513 sec. Processed 104.87 million rows, 3.56 GB (204.62 million rows/s., 6.94 GB/s.)
Peak memory usage: 967.19 MiB.

100000 rows in set. Elapsed: 0.524 sec. Processed 104.87 million rows, 3.56 GB (200.13 million rows/s., 6.79 GB/s.)
Peak memory usage: 951.09 MiB.

100000 rows in set. Elapsed: 0.520 sec. Processed 104.87 million rows, 3.56 GB (201.77 million rows/s., 6.85 GB/s.)
Peak memory usage: 953.08 MiB.
```

这比之前的惰性读取机制快约 **75 倍**（比不用惰性读取也快 14 倍）。

#### 看看内部

通过用 `EXPLAIN PLAN` 查看同一个查询的逻辑执行计划，可以确认惰性读取机制的变化：

```sql
EXPLAIN PLAN
SELECT *
FROM hits
ORDER BY EventTime
Limit 100000
SETTINGS query_plan_max_limit_for_lazy_materialization = 0;
```

在 25.11 上，旧的惰性读取机制下计划显示（自下而上读）ClickHouse 打算：

1. 从表里读数据（只读 `ORDER BY` 列）。
2. 排序。
3. 应用 LIMIT。
4. **然后逐行惰性取回其余非排序列**。

```shell
LazilyRead
...
Limit
...
Sorting
...
ReadFromMergeTree (default.hits)
```

在 25.12 上，计划发生了根本变化。

引擎仍然：

1. 只读 `ORDER BY` 列。
2. 排序。
3. 应用 LIMIT。

但它不再逐行物化，而是引入一个**专门的 join 步骤**，从基表批量取回其余列：

```shell
JoinLazyColumnsStep
    ...
    Limit
    ...
    Sorting
    ...
    ReadFromMergeTree (default.hits)
LazilyReadFromMergeTree
```

## 更强的连接重排序算法带来的更快连接

### 由 Alexander Gololobov 贡献

Top-N 查询变快了，惰性读取变快了，而对 ClickHouse 的发布来说毫不意外——连接也变快了。ClickHouse 25.12 为 `INNER JOIN` 带来一个（目前）简单但更强的连接重排序算法——**DPsize**，它探索的连接顺序比现有 greedy 方法更多，常常产出中间数据更少的更高效执行计划。

### 连接重排序入门

简单[回顾一下](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering)：当多张表被连接时，连接顺序不影响结果的正确性，但会极大影响性能。不同的连接顺序会产生差别巨大的中间数据量。由于 ClickHouse 默认的哈希连接算法要为每次连接的某一侧在内存中构建结构，选择一个让构建输入保持较小的连接顺序，对快速高效执行至关重要。

### DPsize 连接重排序算法

[DPsize](https://www.vldb.org/conf/2006/p930-moerkotte.pdf) 是经典的连接重排序算法之一，在包括 PostgreSQL 和 IBM DB2 在内的许多数据库系统中被使用（常带变体）。

它可以被视为经典的[动态规划](https://en.wikipedia.org/wiki/Dynamic_programming)方法（DPsize 之名也因此而来）：以自底向上的方式，基于给定代价模型构造最优连接顺序：

* 它从最简单的计划开始：单表。
* 然后为两表构造最优计划。
* 接着是三表、四表，依此类推。
* 每一步都通过组合两个已经最优的较小子计划来构造更大的连接计划。

可以把它想成逐步拼装最终的连接树，一步步增大规模，同时始终复用目前找到的最便宜计划。

代价是优化耗时：

* DPsize 探索的可能连接顺序远多于 greedy 算法。
* 实践中这意味着 DPsize 更强，但优化器耗时也比 greedy 重排序更贵。

这就是为什么许多系统历史上默认用 greedy 连接排序，只在特定场景下才选择性地使用基于 DP 的方法。

### ClickHouse 25.12 中的 DPsize

在 ClickHouse 25.12 中，DPsize 作为 `INNER JOIN` 重排序的额外选项引入：一个简单但表达力更强的算法，能探索更丰富的连接顺序集合，对更复杂的连接图可以产出更好的执行计划。

一个新的实验性设置控制按什么顺序使用哪些算法，例如 [query_plan_optimize_join_order_algorithm](https://clickhouse.com/docs/operations/settings/settings#query_plan_optimize_join_order_algorithm)='dpsize,greedy' 表示先尝试 DPsize，失败则回退到 greedy。

### 演示

我们用经典的 [TPC-H 连接基准](https://clickhouse.com/docs/getting-started/example-datasets/tpch)来看看 DPsize 的实际表现。

我们复用[之前一篇发布文章](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering)（那篇引入了全局连接重排序）里用过的同样[八张 TPC-H 表（带列统计扩展）](https://pastila.nl/?01031010/7475d7ba575a41d9fd86eaaff97cb201#SGYcmaof4DoQzewNH3tBKA==)。数据[导入](https://pastila.nl/?003e78ba/abfe6ec788901e3755ade78c516878c5#/d8OIS+RA2PIkS+N9Sw9bQ==)使用缩放因子 100，基准在 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存）上运行。

注意我们跑所有连接查询时都用这些设置，以确保连接重排序和基于统计的优化完全启用：

```sql
SET allow_experimental_analyzer = 1;
SET query_plan_optimize_join_order_limit = 10;
SET allow_statistic_optimize = 1;
SET query_plan_join_swap_table='auto';
SET enable_parallel_replicas = 0;
```

我们使用之前引入全局连接重排序时用过的同一个八表 TPC-H 连接查询。查询本身不变，唯一差别是优化器使用的连接重排序策略。我们分别用现有 greedy 算法和 DPsize 各跑一次，通过设置：

* query_plan_optimize_join_order_algorithm = 'greedy'
* query_plan_optimize_join_order_algorithm = 'dpsize'

这样我们能在完全相同的工作负载上直接比较两种算法产出的执行计划。

```sql
SELECT
  n_name,
  sum(l_extendedprice * (1 - l_discount)) AS revenue
FROM
  customer,
  orders,
  lineitem,
  supplier,
  nation,
  region
WHERE
  c_custkey = o_custkey
AND l_orderkey = o_orderkey
AND l_suppkey = s_suppkey
AND c_nationkey = s_nationkey
AND s_nationkey = n_nationkey
AND n_regionkey = r_regionkey
AND r_name = 'ASIA'
AND o_orderdate >= DATE '1994-01-01'
AND o_orderdate < DATE '1994-01-01' + INTERVAL '1' year
GROUP BY
  n_name
ORDER BY
  revenue DESC
SETTINGS
    query_plan_optimize_join_order_algorithm = 'greedy';
    -- query_plan_optimize_join_order_algorithm = 'dpsize';
```

先用 `EXPLAIN` 跑两种算法，可以看到各自优化器选择的连接顺序。

[Greedy 连接顺序](https://pastila.nl/?0082792b/6bbdf64225cd3dc79264714c7f155848#yeZ5T0t2zOb59pds62abfg==GCM)：

```shell
(((lineitem ⋈ (orders ⋈ customer)) ⋈ (supplier ⋈ (nation ⋈ region))))
```

greedy 算法的推进过程如下：

* `orders` 与 `customer` 连接
* `nation` 与 `region` 连接，结果再与 `supplier` 连接
* `orders ⋈ customer` 的结果与 `lineitem` 连接
* 最后把两个较大的中间结果连接起来

这个计划是通过反复用「每一步看起来最便宜的下一个连接」扩展当前计划而增量构建的。

[DPsize 连接顺序](https://pastila.nl/?0075036f/88a89e565f83c1e1bfb972b2707db9a4#2Aev6EGEicUs2lm231DcNw==GCM)：

```shell
((lineitem ⋈ orders) ⋈ (supplier ⋈ (nation ⋈ region))) ⋈ customer
```

用 DPsize 时，连接顺序不同：

* `lineitem` 与 `orders` 连接。
* `nation` 与 `region` 连接，结果再与 `supplier` 连接
* 然后把这两个中间结果连接起来
* `customer` 最后才连接

通过考虑更大的表组合，DPsize 能够把 `customer` 的连接推迟到最后，从而得到不同的计划——而且如下面所示，在这个案例里是更高效的计划。

当我们用两种连接重排序算法分别执行查询、各测三次连续运行时，差别在真实运行时间上显现出来。在相同数据上，DPsize 产出的计划稳定地比 greedy 计划更快。三次运行平均下来，DPsize 计划比 greedy 快约 **4.7%**。

三次连续的 Greedy 运行：

```shell
5 rows in set. Elapsed: 2.975 sec. Processed 638.85 million rows, 14.76 GB (214.76 million rows/s., 4.96 GB/s.)
Peak memory usage: 3.65 GiB.

5 rows in set. Elapsed: 2.718 sec. Processed 638.85 million rows, 14.76 GB (235.06 million rows/s., 5.43 GB/s.)
Peak memory usage: 3.64 GiB.

5 rows in set. Elapsed: 2.702 sec. Processed 638.85 million rows, 14.76 GB (236.44 million rows/s., 5.46 GB/s.)
Peak memory usage: 3.65 GiB.
```

三次连续的 DPsize 运行：

```shell
5 rows in set. Elapsed: 2.667 sec. Processed 638.85 million rows, 14.76 GB (239.53 million rows/s., 5.53 GB/s.)
Peak memory usage: 3.83 GiB.

5 rows in set. Elapsed: 2.658 sec. Processed 638.85 million rows, 14.76 GB (240.37 million rows/s., 5.55 GB/s.)
Peak memory usage: 3.84 GiB.

5 rows in set. Elapsed: 2.672 sec. Processed 638.85 million rows, 14.76 GB (239.08 million rows/s., 5.52 GB/s.)
Peak memory usage: 3.83 GiB.
```

对这个特定的八表查询而言这算是温和的改进，但连接重排序的影响会随**查询复杂度**增长。对于连接**更多表**、关系之间**大小差异更大**、或者连接顺序**不那么显然**的查询，探索更丰富的连接顺序集合可以带来显著更大的性能收益。

## 文本索引进入 beta

### 由 Anton Popov、Elmi Ahmadov、Jimmy Aguilar Mena 贡献

在 [ClickHouse 25.9 引入文本索引 v3](https://clickhouse.com/blog/clickhouse-release-25-09#a-new-text-index) 三个月后，ClickHouse 25.12 中它已进入 beta 状态。

我们借助 [Hacker News 示例数据集](https://clickhouse.com/docs/getting-started/example-datasets/hacker-news)来重温它是怎么工作的。先建表，而自 25.9 以来有一处变化：[必须指定 `tokenizer`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes#creating-a-text-index)——不能再使用 `default` 值。

```sql
SET enable_full_text_index=1;

CREATE TABLE hackernews
(
    `id` Int64,
    `deleted` Int64,
    `type` String,
    `by` String,
    `time` DateTime64(9),
    `text` String,
    `dead` Int64,
    `parent` Int64,
    `poll` Int64,
    `kids` Array(Int64),
    `url` String,
    `score` Int64,
    `title` String,
    `parts` Array(Int64),
    `descendants` Int64,
    INDEX inv_idx(text)
    TYPE text(tokenizer = 'splitByNonAlpha')
    GRANULARITY 128
)
ORDER BY time;
```

tokenizer 的合法取值（文档里也能查到）如下：

```shell
tokenizer = splitByNonAlpha
                                           | splitByString[(S)]
                                           | ngrams[(N)]
                                           | sparseGrams[(min_length[, max_length[, min_cutoff_length]])]
                                           | array
```

我们可以用 `hasToken`、`hasAllTokens`、`hasAnyTokens` 这几个函数对 `text` 字段写查询，查找特定词项。

下面这个查询找出谈论 OpenAI 的用户：

```sql
SELECT by, count()
FROM hackernews
WHERE hasToken(text, 'OpenAI')
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
┌─by──────────────┬─count()─┐
│ minimaxir       │      48 │
│ sillysaurusx    │      43 │
│ gdb             │      40 │
│ thejash         │      24 │
│ YeGoblynQueenne │      23 │
│ nl              │      20 │
│ Voloskaya       │      19 │
│ p1esk           │      18 │
│ rvz             │      17 │
│ visarga         │      16 │
└─────────────────┴─────────┘
```

下一个查询找出在同一帖子里同时谈到 OpenAI 和 Google 的用户：

```sql
SELECT by, count()
FROM hackernews
WHERE hasAllTokens(text, ['OpenAI', 'Google'])
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
┌─by──────────────┬─count()─┐
│ thejash         │      17 │
│ boulos          │       8 │
│ p1esk           │       6 │
│ nl              │       5 │
│ colah3          │       5 │
│ sillysaurusx    │       5 │
│ Voloskaya       │       4 │
│ YeGoblynQueenne │       4 │
│ visarga         │       4 │
│ rvz             │       4 │
└─────────────────┴─────────┘
```

最后一个查询找出谈到 OpenAI **或** Google 的用户：

```sql
SELECT by, count()
FROM hackernews
WHERE hasAnyTokens(text, ['OpenAI', 'Google'])
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
┌─by───────────┬─count()─┐
│ ocdtrekkie   │    2506 │
│ nostrademons │    2317 │
│ pjmlp        │    1948 │
│ tptacek      │    1626 │
│ ChuckMcM     │    1523 │
│ dragonwriter │    1417 │
│ mtgx         │    1189 │
│ dredmorbius  │    1142 │
│ jrockway     │    1121 │
│ Animats      │    1103 │
└──────────────┴─────────┘
```

我们也可以用其它子句和函数来搜索文本，但只有能从搜索词中提取出**完整 token**时才会用到文本索引。

例如，下面这个查询不会使用全文索引：

```sql
SELECT by, count()
FROM hackernews
WHERE text LIKE '%OpenAI%'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
┌─by──────────────┬─count()─┐
│ minimaxir       │      49 │
│ sillysaurusx    │      45 │
│ gdb             │      40 │
│ thejash         │      24 │
│ YeGoblynQueenne │      23 │
│ nl              │      20 │
│ Voloskaya       │      19 │
│ p1esk           │      18 │
│ rvz             │      17 │
│ visarga         │      16 │
└─────────────────┴─────────┘

10 rows in set. Elapsed: 2.161 sec. Processed 28.03 million rows, 9.42 GB (12.97 million rows/s., 4.36 GB/s.)
Peak memory usage: 171.12 MiB.
```

如果想让这个查询用上全文索引，我们需要在 `OpenAI` 两侧加空格，这样查询引擎才能从搜索词中提取出完整 token。

```sql
SELECT by, count()
FROM hackernews
WHERE text LIKE '% OpenAI %'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```shell
┌─by──────────────┬─count()─┐
│ minimaxir       │      33 │
│ sillysaurusx    │      31 │
│ gdb             │      19 │
│ thejash         │      17 │
│ YeGoblynQueenne │      16 │
│ rvz             │      13 │
│ visarga         │      13 │
│ Voloskaya       │      13 │
│ ryanmercer      │      11 │
│ backpropaganda  │      11 │
└─────────────────┴─────────┘

10 rows in set. Elapsed: 0.529 sec. Processed 7.39 million rows, 2.61 GB (13.95 million rows/s., 4.92 GB/s.)
Peak memory usage: 171.45 MiB.
```

> 💡 **译注**：`LIKE '%OpenAI%'` 那一版反而多出 1 条记录，原因是两种匹配的语义不完全一致：索引版按 token 匹配整个词，`LIKE` 版是子串匹配，会命中也包含 `OpenAI` 的更长词或紧贴标点的写法。加空格之后 `LIKE` 与 token 语义对齐，索引才能介入——读取行数从 2803 万降到 739 万（少 74%），耗时从 2.161 秒降到 0.529 秒。所以升级文本索引版本时，务必检查既有查询里的 `LIKE` 通配符写法是否仍能提取出完整 token。

## dictGetKeys

### 由 Nihal Z. Miaji 贡献

ClickHouse 支持多种字典（dictionary）——一种特殊的内存表，利用专门的数据结构实现快速键值查找。

下面这个字典让我们能按 Location ID 查出对应的行政区或区域。它的数据来自一份纽约出租车区域 CSV 文件。

```sql
CREATE DICTIONARY taxi_zone_dictionary
(
  LocationID UInt16 DEFAULT 0, -- key
  Borough String,              -- attributes
  Zone String,
  service_zone String
)
PRIMARY KEY LocationID
SOURCE(HTTP(URL 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/taxi_zone_lookup.csv' FORMAT 'CSVWithNames'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(HASHED_ARRAY());
```

我们可以用 `dictGet` 函数查 `LocationId=240` 对应的行政区和区域：

```sql
SELECT dictGet('taxi_zone_dictionary', ('Borough', 'Zone'), 240);
```

```shell
┌─dictGet('taxi_z⋯Zone'), '240')─┐
│ {                             ↴│
│↳  "Borough": "Bronx",         ↴│
│↳  "Zone": "Van Cortlandt Park"↴│
│↳}                              │
└────────────────────────────────┘
```

自 ClickHouse 25.12 起，我们可以用 `dictGetKeys` 函数按属性值反向取键。下面这个查询返回 Bronx 对应的所有 `LocationID`：

```sql
SELECT dictGetKeys('taxi_zone_dictionary', 'Borough', 'Bronx')
```

```shell
Row 1:
──────
dictGetKeys(⋯', 'Bronx'): [81,46,18,254,183,185,147,58,31,167,119,3,51,59,259,212,47,174,199,60,213,200,169,248,184,235,242,126,241,168,136,208,78,20,94,250,32,182,220,247,159,69,240]
```

这个函数会自动为每个查询创建缓存，从而让批量查找保持快速。缓存大小由 [`max_reverse_dictionary_lookup_cache_size_bytes`](https://clickhouse.com/docs/operations/settings/settings#max_reverse_dictionary_lookup_cache_size_bytes) 设置控制。

## 非常量 IN

### 由 Yarik Briukhovetskyi 贡献

自 ClickHouse 25.12 起，我们可以在查询的 `IN` 子句里使用非常量列表。借助 [New York 出租车数据集](https://clickhouse.com/docs/tutorial)看看它是怎么工作的。

下面这个查询返回：支付方式为现金时到 LaGuardia 的下车点，以及其它支付方式到 JFK 的下车点。

```sql
SELECT dropoff_nyct2010_gid, payment_type, count()
FROM trips
WHERE dropoff_nyct2010_gid IN (payment_type = 'CSH' ? [138] : [132])
GROUP BY ALL;
```

如果在 25.12 之前跑这个查询，会得到如下错误：

```shell
Received exception:
Code: 1. DB::Exception: Function 'in' is supported only if second argument is constant or table expression. (UNSUPPORTED_METHOD)
```

在 25.12 上运行，则会看到如下输出：

```shell
┌─dropoff_nyct2010_gid─┬─payment_type─┬─count()─┐
│                  138 │ CSH          │   10356 │
│                  132 │ CRE          │   10824 │
│                  132 │ NOC          │      80 │
│                  132 │ DIS          │      39 │
└──────────────────────┴──────────────┴─────────┘
```

## HMAC

### 由 Mikhail F. Shiryaev 贡献

25.12 还引入了 HMAC 函数，用（共享的）密钥做消息认证。这让 ClickHouse 服务器可以充当 webhook，在 `INSERT` 时校验消息的真实性。

要这样使用 ClickHouse，我们需要先允许从传入请求中读取 HTTP 头，配置如下：

```yaml
profiles:
  default:
    allow_get_client_http_header: 1
```

然后我们建两张表：

* `webhook_staging`，存放所有传入的载荷
* `webhook_prod`，只存放签名有效的载荷。

staging 表长这样：

```sql
CREATE TABLE webhook_staging (
    received_at DateTime DEFAULT now(),
    raw_payload String,
    signature String DEFAULT getClientHTTPHeader('X-Hub-Signature-256')
) ENGINE = MergeTree()
ORDER BY received_at;
```

生产表长这样：

```sql
CREATE TABLE webhook_prod (
    received_at DateTime,
    event_type String,
    payload String
) ENGINE = MergeTree()
ORDER BY received_at;
```

然后我们用一个物化视图读取进入 staging 表的行，在签名有效时把它们转发到生产表：

```sql
CREATE MATERIALIZED VIEW webhook_validator TO webhook_prod AS
SELECT
    received_at,
    raw_payload::JSON.event as event_type,
    raw_payload as payload
FROM webhook_staging
WHERE signature = 'sha256=' || lower(hex(HMAC('SHA256', raw_payload, 'my_secret_key')));
```

我们可以用错误的密钥模拟一次发往 ClickHouse 的 webhook 请求：

```shell
PAYLOAD='{"event":"user_signup","user_id":789}'
SIGNATURE=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "my_secret_key2" | cut -d' ' -f2)

curl -X POST "http://localhost:8123/?query=INSERT%20INTO%20webhook_staging%20(raw_payload)%20FORMAT%20RawBLOB"
  -H "X-Hub-Signature-256: sha256=$SIGNATURE"
  -d "$PAYLOAD"
```

如果查询 `webhook_staging` 表，会看到这样一条记录：

```shell
Row 1:
──────
received_at: 2026-01-06 13:51:53
raw_payload: {"event":"user_signup","user_id":789}
signature:   sha256=8184a43ddb115fba57877a6e3f85b48ae60d678dbcf44407130e467b4106cd3b
```

但 `webhook_logs` 是空的！我们可以跑一个物化视图查询的变体，证明签名无效：

```sql
SELECT
    received_at,
    raw_payload::JSON.event as event_type,
    raw_payload as payload,
    signature,
    'sha256=' || lower(hex(HMAC('SHA256', raw_payload, 'my_secret_key')))
FROM webhook_staging
```

```shell
Row 1:
──────
received_at:              2026-01-06 13:51:53
event_type:               user_signup
payload:                  {"event":"user_signup","user_id":789}
signature:                sha256=8184a43ddb115fba57877a6e3f85b48ae60d678dbcf44407130e467b4106cd3b
concat('sha2⋯et_key')))): sha256=1f0480fde689cf4080e3b621f6c127df41506efabbf71767539f68b809a90203
```

可以看到两个签名不匹配。如果我们用正确的密钥提交请求，记录就会被插入 `webhook_logs` 表。

## 总结

- **Top-N 剪枝的收益随数据量放大**：跳过索引把比较提前到「读 granule 之前」，读取量降 1–2 个数量级、提速 5–10 倍；社区在 500 亿行表上测到 0.2 秒以内，说明这条路在真实大表上确实成立。
- **惰性读取的瓶颈是「逐行」而不是「延迟」**：25.12 把逐行回读换成一次 join 式批量查找，`LIMIT 100000` 场景从 38.7 秒降到 0.513 秒。默认上限从 10 提到 10000，意味着以前因默认值太小而「看起来没生效」的查询，升级后会突然开始走惰性路径——性能会变好，但执行计划会变，别把计划差异当成回归。
- **关掉惰性读取并非总是更慢**：急切读取在 7 秒内跑完，但峰值内存 77 GiB；惰性读取 0.513 秒、内存不到 1 GiB。内存受限的机器上这个差别比时间差别更关键。
- **DPsize 是可选而非默认**：`query_plan_optimize_join_order_algorithm` 仍是实验设置，本例八表查询只有约 4.7% 收益（2.702 s → 2.658 s），而且优化器自身耗时更贵——表少、连接图简单时不必开。
- **文本索引升级有两个坑**：`tokenizer` 变为必填（`default` 不可用），以及 `LIKE '%词%'` 这类子串写法必须能提取完整 token 才会用索引，否则静默退化为全表扫描。
- **`HMAC` + `getClientHTTPHeader` 让 ClickHouse 直接当验签网关**：注意校验发生在物化视图里，无效载荷仍会落在 `webhook_staging`，需要自己按 `received_at` 清理，否则会变成一张只进不出的表。
