# ClickHouse 如何把 JOIN 做快

> 原文标题：How ClickHouse became fast at joins
> 原文链接：https://clickhouse.com/blog/clickhouse-fast-joins
> 发布日期：2026-06-04
> 原文作者：Tom Schreiber

---

## 核心要点

- 两年时间里，ClickHouse 在 JOIN 密集的 TPC-H SF100 负载上提速 **26 倍**：第一年（22.4 → 25.4）拿到 **4.4 倍**，第二年（25.4 → 26.4）在**默认设置**下又拿到 **6 倍**。
- 第二年真正改变游戏规则的四项优化全部默认开启：关联子查询支持、惰性列复制（lazy column replication）、运行时过滤器（runtime filters）、基于统计信息的 JOIN 重排。
- 惰性列复制让自连接复制宽字符串列的查询从 **5.419 秒降到 2.847 秒**（1.9 倍），峰值内存从 5.27 GiB 微降到 5.22 GiB。
- 运行时过滤器把 join key 的 bloom filter / min-max 下推成探测侧的 `PREWHERE`，实测查询 **1.005 秒 → 0.471 秒**（2.1 倍），峰值内存从 1.24 GiB 降到 185 MiB。
- 统计信息让 JOIN 重排有了基数估计依据：同一个六表 TPC-H 查询从 **3903.7 秒降到 2.7 秒**（约 1450 倍），峰值内存从 99.1 GiB 降到 3.9 GiB。
- 用户不需要改写 SQL、手工调 JOIN 顺序或知道该开哪个内部优化——优化器自己识别并选择更优计划。

## 导读

这篇文章回答的是「ClickHouse 为什么突然能跑 JOIN 了」这个问题。作者是 ClickHouse 的 Tom Schreiber，他把两年 JOIN 工程拆成两段：第一年打地基（并行哈希 join 默认化、自动 JOIN 重排、探测/构建阶段去竞争），第二年在默认设置下把结果做扎实（子查询去关联、惰性列复制、运行时过滤器、统计信息重排）。所有基准都在同一台 AWS EC2 m6i.8xlarge（32 vCPU、128 GiB 内存）上跑 TPC-H SF100，数字可直接对比。读完你会知道这四项优化各自攻击 JOIN 的哪一段、能省下多少 CPU 与内存，以及为什么「默认开着」比「能开」更重要。

---

> **TL;DR**：两年间，ClickHouse 在 JOIN 密集的分析负载上快了 **26 倍**。本文解释是哪些工程把 JOIN 变成了一项一等强项。

## 两年专注的 JOIN 工程

ClickHouse 以查询快、压缩率高、规模化实时性能著称。

过去两年里，一个重要的工程重点是把同样的性能画像带给 JOIN 密集的 SQL 查询。

在 [ClickHouse 24.5 版本发布会](https://www.youtube.com/live/dURnKjLuZLg?si=1Bx618RgGfAwN4iP&t=2216)上，ClickHouse 的发明者 Alexey Milovidov 把方向说得很明确：

> "From now on, you will see JOIN improvements in every ClickHouse release."
>（从现在起，每一个 ClickHouse 版本里你都会看到 JOIN 的改进。）

下面这张图展示了实践中的样子。

![Blog-JOINS-improvements.001.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_001_be4d4145a8.png)

第一年打好了地基：更快的并行哈希 join、更聪明的计划、更激进的过滤下推，以及局部 JOIN 重排。

> 到 25.4 时，同一份 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch) SF100 JOIN 密集负载已经比 22.4 快 **4.4 倍**。

第二年走得更远。在 25.4 到 26.4 之间，新一轮优化器与执行层改进让同一份负载在默认设置下又快了 6 倍。

> 端到端算下来，ClickHouse 现在在 TPC-H SF100 上比 22.4 时快 **26 倍**。

这篇文章讲我们是怎么走到的。[配套文章](https://clickhouse.com/blog/tpc-h-clickhouse-cloud-vs-snowflake-databricks-bigquery-redshift)讲了它解锁了什么：**ClickHouse Cloud 现在跑 TPC-H 不到一分钱**，并在 SF100 上与 Snowflake、Databricks、BigQuery 和 Redshift 正面竞争。

## 第一年：打地基

一年前，在[我们于旧金山举办的首届 Open House 用户大会](https://clickhouse.com/blog/highlights-from-open-house-our-first-user-conference)上，ClickHouse JOIN 工程负责人 Robert Schulze 讲了第一年的 JOIN 性能工作。

<iframe width="768" height="432" src="https://www.youtube.com/embed/gd3OyQzB_Fc?si=AQBytxlDmL8EjmoS" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

第一年做的是地基。ClickHouse 在 24.12 把并行哈希 join 变成默认，为两张表的 JOIN 加上了局部自动 JOIN 重排，并交付了一连串底层执行改进。

其中若干改动落在连续的几个版本里：

* **24.7：**[改进哈希表分配，让并行哈希 join 更快](https://clickhouse.com/blog/clickhouse-release-24-07#faster-parallel-hash-join)
* **24.12：**把[并行哈希 join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join) 设为默认策略，并引入[局部自动 JOIN 重排](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering)
* **25.1：**[加速哈希 join 的探测（probe）阶段](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)
* **25.2：**[消除哈希 join 构建（build）阶段的线程竞争](https://clickhouse.com/blog/clickhouse-release-25-02#faster-parallel-hash-join)

合起来，这些改进让同一份 TPC-H SF100 JOIN 密集负载到 25.4 时比 22.4 快 **4.4 倍**。

但第一年只是地基。第二年才是 JOIN 在默认设置下变得戏剧性更好的阶段。

## 第二年：让 JOIN 在默认设置下就有竞争力

今年在 Open House，Robert [又回来了](https://clickhouse.com/uploads/image_cc8a4cd7f3.png)，带来 JOIN 性能故事的第二篇章。

第一年打地基，第二年让 JOIN 在默认设置下具备竞争力。

目标很简单：用户不该被迫改写查询、手工调 JOIN 顺序，或者去了解该打开哪个内部优化。ClickHouse 应当能识别更多 JOIN 密集的 SQL、自动选出更好的计划，并在执行时避免无谓的工作。

下面这张图展示了 25.4 到 26.4 之间默认生效的四项主要改进。合起来，它们让同一份 TPC-H SF100 JOIN 密集负载又快了 6 倍。

![Blog-JOINS-improvements.002.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_002_0f8d32bb46.png)

本文剩下的部分逐一走过这四项改进：

① **JOIN 中的关联子查询**——直接支持更多真实世界的 SQL。

② **惰性列复制**——避免复制 JOIN 产生的重复取值。

③ **运行时过滤器**——在昂贵的哈希表查找之前跳过探测侧的行。

④ **基于统计信息的 JOIN 重排**——自动选择更好的 JOIN 计划。

所有示例都在同一台硬件上跑 [TPC-H SF100](https://clickhouse.com/docs/getting-started/example-datasets/tpch)，即 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存），所以各项改进便于对比。

### ① JOIN 中的关联子查询

两年前，问题不只是有些 JOIN 比我们希望的慢，而是有些重要的 JOIN 密集查询**根本跑不起来**。

#### 为什么这很重要

在我们[第一篇研究论文](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)（发表于 VLDB 2024）的 TPC-H 基准章节里，我们不得不排除七个查询：Q2、Q4、Q13、Q17 以及 Q20–Q22。因为它们用了关联子查询，而当时的 ClickHouse 并未完全支持。

#### 一个关联的 TPC-H 查询

TPC-H Q4 是个好例子。它包含一个针对 `lineitem` 的内层查询，而这个内层查询引用了外层查询的 `orders` 表：

![Blog-JOINS-improvements.001.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_001_d351241bde.png)

这正是它被称为**关联子查询**的原因：内层查询无法孤立地理解，因为它依赖外层查询的取值。

#### 从逐行执行到面向集合的计划

关联子查询很常见，因为它们写起来自然。在生成的 SQL 里它们也越来越常见，包括由 agent 系统产生的查询。但对数据库引擎而言，它们很难高效执行。

最朴素的做法是对外层查询的每一行都求值一次内层查询。这很简单，但性能上往往是灾难。要让这些查询变快，优化器必须对它们做**去关联（decorrelation）**：把查询重写成等价的、面向集合的计划，通常用 join、聚合、半连接（semi join）或反连接（anti join）。

这种重写必须保持 SQL 在重复值、聚合与 NULL 上的语义，所以它比看上去难得多。

#### 结果

> 关联子查询现在是 ClickHouse 里的一等 SQL 公民。此前需要手工改写（包括被排除的那几个 TPC-H 查询）的查询，现在可以直接运行。

### ② JOIN 中的惰性列复制

当 JOIN 在逻辑上多次重复同一批取值时，惰性列复制能降低 CPU 与内存占用。

#### 问题：逻辑上的重复变成了物理上的拷贝

在 JOIN 结果里，一行输入可以产生多行输出。以 TPC-H 为例，每个客户可以有多个订单。当我们把 `orders` 与 `customer` 做 join 时，customer 的列在逻辑上对每一个匹配的订单重复一次。

```sql
SELECT
    o.o_orderkey,
    o.o_orderdate,
    c.c_name,
    c.c_address,
    c.c_comment
FROM orders AS o
INNER JOIN customer AS c
    ON o.o_custkey = c.c_custkey;
```

逻辑上，结果看起来是这样：

![Blog-JOINS-improvements.004.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_004_3a121d9e14.png)

概念上这就是正确结果：同一批 customer 取值出现在每一个匹配订单旁边。

昂贵的是**物理复制**。如果 ClickHouse 把 `c_address` 或 `c_comment` 这类宽值拷进每一行 join 输出，那么 join 就在一遍又一遍地重复复制同一份数据，白白消耗 CPU 周期与内存带宽。而如果后续算子（比如聚合）丢弃了其中大部分行，这些拷贝就更是完全无用。

#### 惰性列复制避免这种急切拷贝

ClickHouse 不在 join 期间物理复制重复取值，而是把原始取值只保留一份在一个小的字典数据结构里，并把被 join 的列表示成一个指回这些取值的紧凑索引：

![Blog-JOINS-improvements.005.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_005_5694c466bf.png)

如果后续查询步骤需要完整物化的列，ClickHouse 仍然能产出它。但许多分析操作可以直接在紧凑表示上工作，于是重复取值根本不需要被拷贝。

这对那些重复宽列（例如字符串）的 JOIN 尤其有用。

#### 基准：避免物理复制

基准里我们对 `orders` 做自连接，制造大量重复的 `o_comment` 取值，然后立刻用 `cityHash64` 消费它们。

首先我们在**未开启**惰性复制的情况下运行下面这个 join 示例。

```sql
SELECT sum(cityHash64(t1.o_comment))
FROM orders AS t1
INNER JOIN orders AS t2
    ON t1.o_custkey = t2.o_custkey
SETTINGS
    enable_lazy_columns_replication = 0,
    allow_special_serialization_kinds_in_output_formats = 0;
```

三次运行中最快的一次：

```text
1 row in set. Elapsed: 5.419 sec. Processed 300.00 million rows, 8.89 GB (55.36 million rows/s., 1.64 GB/s.)
Peak memory usage: 5.27 GiB.
```

然后我们用**开启**惰性列复制的方式跑同一个查询。

这对惰性复制是理想场景：`o_comment` 只需要作为某个函数的输入，所以 ClickHouse 可以直接在紧凑表示上求值 `cityHash64`，而不必物理物化那个重复的字符串列。

```sql
SELECT sum(cityHash64(t1.o_comment))
FROM orders AS t1
INNER JOIN orders AS t2
    ON t1.o_custkey = t2.o_custkey
SETTINGS
    enable_lazy_columns_replication = 1,
    allow_special_serialization_kinds_in_output_formats = 1;
```

三次运行中最快的一次：

```text
1 row in set. Elapsed: 2.847 sec. Processed 300.00 million rows, 8.89 GB (105.36 million rows/s., 3.12 GB/s.)
Peak memory usage: 5.22 GiB.
```

#### 结果

> 结果：惰性列复制让这个 join 快了 **1.9 倍**，运行时间从 5.419 秒降到 2.847 秒，同时峰值内存从 5.27 GiB 略微降到 5.22 GiB。

加速来自直接在紧凑的重复列表示上求值 `cityHash64`，而不是物理拷贝重复字符串。

### ③ JOIN 中的运行时过滤器

运行时过滤器减少哈希 join 里探测侧的无效工作。

它们把 ClickHouse [全排序归并 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#full-sorting-merge-join)已经在用的技术一般化了：在那个算法里，join 真正执行之前，被 join 的表可以[用彼此的 join key 互相过滤](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#filtering-tables-by-each-others-join-key-values-before-joining)。ClickHouse 为默认的并行哈希 join 算法引入了类似的想法。

回顾一下：[并行哈希 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)是[哈希 join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#hash-join) 的一个变体，它把输入数据切分开、并发构建多个哈希表，从而加速构建阶段。

下面的示例里我们设 [max_threads](https://clickhouse.com/docs/operations/settings/settings#max_threads) = 2，于是 ClickHouse 并行构建两个哈希表。实践中 max_threads 通常取自可用的 CPU 核数。

下图展示了一个把 orders 与 customer 做 join 的 TPC-H 查询的物理查询计划，在 ClickHouse 里也叫查询管道（query pipeline）。

![Blog-JOINS-improvements.006.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_006_d7c0b8e7ae.png)

① 作用在 `customer` 上的谓词被下推，并在 join 之前应用。

② 在构建阶段，过滤后的 `customer` 行（join 的右侧）因为 `max_threads = 2` 被切成两个桶。每个桶用来构建一个内存哈希表。

③ 在探测阶段，`orders` 行（join 的左侧）被并行流入，并路由到对应的哈希表做查找。

#### 问题：被浪费的探测侧工作

注意在第 ② 步，构建阶段只有一部分 customer key 被插入哈希表。然而在第 ③ 步，ClickHouse 仍然处理**全部** orders 行。对于那些 customer 已被 customer 过滤条件剔除的 orders 行，查找永远不可能成功。这些行在最终被 join 拒绝之前，仍然消耗 CPU 与内存带宽。

#### 思路：在查找之前先过滤探测行

运行时过滤器正是针对这块浪费的工作。

在 ClickHouse 用过滤后的 customer 行在 DRAM 里构建哈希表的同时，它还会用真正进入构建侧的 join key 造一个紧凑的过滤器（bloom filter 或 min/max 值）。在我们的例子里，意味着只剩下通过了 `c_nation = 'DE'` 的 customer key。

这个过滤器在哈希表查找之前被应用到 orders 侧。如果某行 orders 的 `o_custkey` 不在过滤后的构建侧里，ClickHouse 就能提前丢弃它，而不必把它路由进 join。

运行时过滤器比哈希表本身小得多，所以它能留在靠近 CPU 的地方，通常在 L1 或 L2 缓存里。

#### 运行时过滤器如何嵌入查询管道

更新后的管道是这样的：

![Blog-JOINS-improvements.007.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_007_1cf7d0baf0.png)

更新后的管道多了两步：

② 在读取过滤后的 customer 行时，ClickHouse 用它们的 join key 构建一个运行时过滤器。

④ 在探测哈希表之前，ClickHouse 把这个运行时过滤器应用到 orders 行。

⑤ 只有通过了运行时过滤器的行才继续走向哈希表查找。

并行哈希 join 的结构保持不变，但许多探测侧的行在昂贵的查找之前就被移除了。

![运行时过滤器的两阶段结构：构建侧用过滤后的 customer 行同时产出哈希表与一个更小的过滤器，探测侧先用这个过滤器裁剪 orders 行，再进入哈希表查找——省下的是那些注定匹配不上的行所消耗的 CPU 与内存带宽。](/images/posts/clickhouse/blog-0262-clickhouse-fast-joins/01-flow.svg)

这让并行哈希 join 的结构不变，却移除了那些永远无法匹配的探测侧行。在选择性强的 join 上，这能显著降低 CPU 开销与内存带宽。

#### 在查询计划里它长什么样

用 EXPLAIN plan 可以在逻辑查询计划里看到这一点。

首先，关闭运行时预过滤：

```sql
EXPLAIN plan
SELECT *
FROM orders, customer
WHERE o_custkey = c_custkey
SETTINGS enable_join_runtime_filters = 0;
```

```text
...
Join
...
ReadFromMergeTree (default.orders)
ReadFromMergeTree (default.customer)
```

我们跳过计划的其余部分，只看核心机制。

**从下往上读**输出，可以看到 ClickHouse 计划先从 `orders` 与 `customer` 两张表读取数据，然后做 join。

接着看同一个 join 的逻辑查询计划，但这次**开启运行时预过滤**：

```sql
EXPLAIN plan
SELECT *
FROM orders, customer
WHERE o_custkey = c_custkey
SETTINGS enable_join_runtime_filters = 1;
```

计划里的相关部分看起来是这样：

```text
...
Join
...
Prewhere filter column: __filterContains(_runtime_filter_14211390369232515712_0, __table1.o_custkey)
...
BuildRuntimeFilter (Build runtime join filter on __table2.c_custkey (_runtime_filter_14211390369232515712_0))
...
```

**从下往上读**计划，可以看到 ClickHouse 先 ① 从**右侧**（`customer`）表的 join key 取值构建一个**运行时过滤器**。

这个运行时过滤器随后被 ② 作为 **[PREWHERE](https://clickhouse.com/docs/optimize/prewhere) 过滤器**应用到**左侧**（`orders`）表上，让无关行在 join 执行**之前**就被跳过。

#### 基准：更少的行，更少的内存

为了衡量效果，我们用一个略微扩写的查询：连接 orders、customer 与 nation，计算法国客户的平均订单总额。

先看**关闭运行时预过滤**：

```sql
SELECT avg(o_totalprice)
FROM orders, customer, nation
WHERE (c_custkey = o_custkey) AND (c_nationkey = n_nationkey) AND (n_name = 'FRANCE')
SETTINGS enable_join_runtime_filters = 0;
```

```text
┌──avg(o_totalprice)─┐
│ 151149.41468432106 │
└────────────────────┘

1 row in set. Elapsed: 1.005 sec. Processed 165.00 million rows, 1.92 GB (164.25 million rows/s., 1.91 GB/s.)
Peak memory usage: 1.24 GiB.
```

然后我们再跑一次同样的查询，这次**开启运行时预过滤**：

```sql
SELECT avg(o_totalprice)
FROM orders, customer, nation
WHERE (c_custkey = o_custkey) AND (c_nationkey = n_nationkey) AND (n_name = 'FRANCE')
SETTINGS enable_join_runtime_filters = 1;
```

```text
┌──avg(o_totalprice)─┐
│ 151149.41468432106 │
└────────────────────┘

1 row in set. Elapsed: 0.471 sec. Processed 165.00 million rows, 1.92 GB (350.64 million rows/s., 4.08 GB/s.)
Peak memory usage: 185.18 MiB.
```

#### 结果

> 运行时预过滤让这个查询快了 **2.1 倍**，运行时间从 1.005 秒降到 0.471 秒，同时峰值内存从 1.24 GiB 降到 185 MiB。

通过提前过滤行，ClickHouse 避免了不可能产生匹配的探测侧工作，同时降低了 CPU 开销与内存占用。

> 💡 **译注**：为什么「先过滤再查找」能省这么多？哈希 join 的成本有两块——构建哈希表和逐行探测。构建侧只装得下通过了 `n_name = 'FRANCE'` 的那一小撮 customer key，探测侧却仍然要把 orders 全表（1.65 亿行）的 `o_custkey` 一个个拿去查哈希表，而绝大多数注定查不到。运行时过滤器把「查不到」这个判断从「哈希表随机访问 + 缓存未命中」降级成「L1/L2 里的位图判断」，所以性能瓶颈从内存带宽变成了 CPU 指令吞吐——这也是内存能降 6 倍多的原因：不再需要为那些无效探测行维护中间状态。

### ④ 基于统计信息的 JOIN 重排

ClickHouse 现在可以跨几十张表、针对[所有主流 join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)重排复杂的 join 图。

这很重要，因为 SQL 的 join 是[可交换结合的（associative）](https://en.wikipedia.org/wiki/Associative_property)：同一个逻辑查询常常可以用许多不同的 join 顺序执行。结果相同，但运行时间可能天差地别。

#### 问题：join 顺序很关键

下图展示了同一个 join 查询的三种不同 join 顺序以及由此产生的哈希 join 树。三种情况下查询结果都相同。

![Blog-JOINS-improvements.008.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_008_6eab572778.png)

查询连接的表的数量越多，join 顺序就越重要。

如前文所述，在哈希 join 里右侧用来构建内存哈希表，左侧去探测它。把小的一侧放在构建侧通常效率高得多。

在某些情况下，**好的与坏的 join 顺序在运行时间上能差好几个数量级**！

#### 找一个好的 join 顺序

找一个好的 join 顺序很难，因为搜索空间增长极快。仅仅 12 张被 join 的表，就已经有 **28 万亿**种可能的 join 顺序。

因此 ClickHouse 使用一个 join 顺序优化器。粗粒度地说，它枚举候选 join 树、估计代价，然后挑一个好的。

![Blog-JOINS-improvements.009.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_009_b14a1bc01e.png)

#### 列统计信息让优化器真正有效

优化器需要基数估计：经过过滤与 join 谓词之后，每个中间 join 结果预计包含多少行。

这些估计来自[列统计信息](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#available-types-of-column-statistics)。从 26.4 起，ClickHouse 会自动为所有表生成这些统计信息，这让基于统计信息的 JOIN 重排在默认设置下就能生效。

对小规模的 join 图，ClickHouse 可以用穷举的动态规划（DPSize）找最优顺序。对更大的 join 图，它用贪心搜索——快得多，但不保证找到最优解。

![Blog-JOINS-improvements.010.png](https://clickhouse.com/uploads/Blog_JOINS_improvements_010_3fb770935a.png)

#### 基准：从一小时到 2.7 秒

为了衡量影响，我们把同一个六表 TPC-H 查询跑了两次：

1. 不带统计信息：表用[默认 DDL](https://clickhouse.com/docs/getting-started/example-datasets/tpch#data-generation-and-import) 创建。

2. 带统计信息：表用[启用列统计信息的扩展 DDL](https://pastila.nl/?01031010/7475d7ba575a41d9fd86eaaff97cb201#SGYcmaof4DoQzewNH3tBKA==) 创建。

两次运行使用同一个查询与同样的 join 顺序优化器设置。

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
  revenue DESC;
```

首先，我们在**不带统计信息**的表上执行查询：

```text
USE tpch_no_stats;
SET query_plan_optimize_join_order_limit = 10;
SET allow_statistics_optimize = 1;
<TEST-QUERY>
```

```text
┌─n_name────┬─────────revenue─┐
│ VIETNAM   │  5310749966.867 │
│ INDIA     │ 5296094837.7503 │
│ JAPAN     │ 5282184528.8254 │
│ CHINA     │ 5270934901.5602 │
│ INDONESIA │ 5270340980.4608 │
└───────────┴─────────────────┘

5 rows in set. Elapsed: 3903.678 sec. Processed 766.04 million rows, 16.03 GB (196.23 thousand rows/s., 4.11 MB/s.)
Peak memory usage: 99.12 GiB.
```

那花了一个多小时！🐌 而且用掉了 99 GiB 主内存。

然后我们在**带统计信息**的表上重复同一个查询：

```text
USE tpch_stats;
SET query_plan_optimize_join_order_limit = 10;
SET allow_statistics_optimize = 1;
<TEST-QUERY>
```

```text
┌─n_name────┬─────────revenue─┐
│ VIETNAM   │  5310749966.867 │
│ INDIA     │ 5296094837.7503 │
│ JAPAN     │ 5282184528.8254 │
│ CHINA     │ 5270934901.5602 │
│ INDONESIA │ 5270340980.4608 │
└───────────┴─────────────────┘

5 rows in set. Elapsed: 2.702 sec. Processed 638.85 million rows, 14.76 GB (236.44 million rows/s., 5.46 GB/s.)
Peak memory usage: 3.94 GiB.
```

#### 结果

> 有了基于统计信息的 JOIN 重排，这个六表 TPC-H 查询从 3903.7 秒降到 2.7 秒——大约快 **1450 倍**——同时峰值内存从 99.1 GiB 降到 3.9 GiB。

## 这解锁了什么

两年前，我们决定把 JOIN 做成 ClickHouse 的一等强项。

第一年打地基：更快的并行哈希 join、更聪明的构建/探测侧选择、更好的计划、更激进的过滤下推，以及局部 JOIN 重排。到 25.4 时，同一份 TPC-H SF100 JOIN 密集负载已经比 22.4 快 **4.4 倍**。

第二年让 JOIN 又好了很多。在 25.4 到 26.4 之间，新一轮优化器与执行层改进让同一份负载在默认设置下**又快了 6 倍**。

上面讲的四项改进各自攻击 JOIN 问题的不同部位：

**① 关联子查询** 补上了一个重要的 SQL 兼容性缺口。ClickHouse 现在能跑 `SELECT`、`WHERE` 与 `HAVING` 里的关联子查询，包括那些此前需要手工改写或只能被整体排除的 TPC-H 查询。

**② 惰性列复制** 避免物理拷贝 JOIN 产生的重复取值。在我们的 TPC-H 示例里，它让 join 快了 **1.9 倍**。

**③ 运行时过滤器** 在行到达哈希表查找之前就过滤掉它们，减少探测侧的无效工作。在我们的基准里，运行时预过滤让查询快了 **2.1 倍**，峰值内存降低了**接近 7 倍**。

**④ 基于统计信息的 JOIN 重排** 让 ClickHouse 自动选择更好的物理 join 计划。在六表 TPC-H 查询里，运行时间从 **3903.7 秒降到 2.7 秒**——大约快 **1450 倍**——同时峰值内存从 **99.1 GiB 降到 3.9 GiB**。

合起来，这些改动把 JOIN 从「ClickHouse 能做的事」变成了 ClickHouse 能**有竞争力地、自动地、在默认设置下**做的事。

这正是[配套基准](https://clickhouse.com/blog/tpc-h-clickhouse-cloud-vs-snowflake-databricks-bigquery-redshift)得以成立的原因：ClickHouse Cloud 现在能又快又省钱地跑完整的 JOIN 密集 TPC-H 负载，与 Snowflake、Databricks、BigQuery 和 Redshift 正面竞争，**花费不到一分钱**。

![Blog-JOINS-results.005.png](https://clickhouse.com/uploads/Blog_JOINS_results_005_f2a4c0e257.png)

## 接下来

ClickHouse 在 JOIN 上已经走了很远。

两年前，TPC-H SF100 负载看起来完全是另一副样子。在专注 JOIN 工程的第一年之后，它已经快了 **4.4 倍**。第二年之后，它现在比 22.4 时快 **26 倍**，其中仅过去一年就在默认设置下又贡献了 **6 倍**。

这就是本文讲的故事：把 JOIN 做成 ClickHouse 一等强项的头两年。

但我们才刚开始。第三年已经启动，[分布式 JOIN](https://clickhouse.com/blog/multi-stage-distributed-query-execution-clickhouse-cloud)是迈向 TPC-H SF1000 及更大负载的下一步之一。

一年后我们再汇报。

> "When will you stop optimizing join performance? We will never stop!" — Alexey Milovidov，ClickHouse 的发明者，[在 ClickHouse 25.10 版本发布会上](https://www.youtube.com/live/cV2hiOCzDG4?si=hEjfRABUz6ZIfp-w&t=1866)
>（你们什么时候会停止优化 join 性能？我们永远不会停！）

---

## 总结

- **两段式进步，量级不同**：第一年（22.4 → 25.4）拿到 4.4 倍，靠的是并行哈希 join 默认化、哈希表分配改进、探测/构建阶段去竞争这些底层工程；第二年（25.4 → 26.4）在默认设置下又拿到 6 倍，靠的是优化器与执行模型层面的重构。后者才是把 JOIN 从「能用」推到「有竞争力」的关键。
- **优化器比执行器更值钱**：六表 TPC-H 查询 3903 秒 → 2.7 秒（约 1450 倍），是四项改进里最大的一笔。原因不是执行变快了，而是计划从「近乎笛卡尔式的坏顺序」换成了「小表进构建侧」的正确顺序。基数是这一切的前提，所以 26.4 自动生成列统计信息这条「小改动」实际上是整条链路的开关。
- **省内存和省 CPU 是两个独立收益**：惰性列复制主要省 CPU（1.9 倍），峰值内存几乎不动（5.27 → 5.22 GiB），因为它避免的是无用的内存拷贝而非减少驻留数据；运行时过滤器则两者兼得（2.1 倍 + 内存降近 7 倍），因为它直接从流水线里删掉了行。判断某项 JOIN 优化对你是否有效，要看你的瓶颈是哪一个。
- **适用边界要清楚**：`enable_lazy_columns_replication` 的理想场景是「重复的宽列只作为函数输入」；如果查询最后要把这些列完整输出成结果，惰性表示仍需物化，收益会打折。运行时过滤器的收益与 join 的选择性成正比——选择性接近 1 的 join 上没有多少行可省。
- **默认值即产品**：作者反复强调「with default settings」，因为让用户去开 flag 等于没有优化。如果你的负载跑在老版本上，升级到 26.4 拿到的不是几个百分点的调优，而是数量级差异。
- 一句话概括：ClickHouse 用两年时间把 JOIN 从「能跑」做到「默认就跑得快」，而剩下的一步是把这套能力推进到分布式场景（TPC-H SF1000）。
