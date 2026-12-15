# ClickHouse 25.10 发布：四项 JOIN 优化、QBit 向量类型与索引延迟物化

> 原文标题：ClickHouse Release 25.10
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-10
> 发布日期：2025-11-06
> 原文作者：ClickHouse

---

## 核心要点

- 25.10 包含 **20 项新功能、30 项性能优化、103 个 bug 修复**。
- **懒列复制**（lazy columns replication）让 JOIN 结果中重复的大列不再被物理复制，而是用「原列 + 指向它的紧凑索引列」表达：hits 自连接实测从 **83.396 秒** 降到 **4.078 秒**（**20 倍以上**），峰值内存 4.88 GiB → 4.57 GiB。
- **JOIN 中的布隆过滤器**：运行时用右表 join key 构建过滤器，作为 `PREWHERE` 下推到左表扫描；TPC-H 查询从 **1.005 秒 / 1.24 GiB** 降到 **0.471 秒 / 185.18 MiB**（**快 2.1 倍、内存少近 7 倍**）。
- **复杂 OR 条件下推**：当 OR 的每个分支都含参与 join 的两侧谓词时，可拆成各自的过滤条件提前下推；实测从 **0.240 秒 / 261.30 MiB** 降到 **0.010 秒 / 4.30 MiB**（**快 24 倍、内存少 60 倍以上**）。
- **MergeTree 自动构建列统计**（`auto_statistics_types`，可选 `minmax` / `uniq` / `countmin`），补上了 25.9 全局 join 重排序「必须手工建统计」这个前提。
- 其他：**QBit** 向量类型可在查询时选择精度、`<=>`（IS NOT DISTINCT FROM）通用化、负数 `LIMIT` / `OFFSET`、`LIMIT BY ALL`、Arrow Flight 客户端与服务端互通、二级索引可延迟物化（`exclude_materialize_skip_indexes_on_insert`）。

## 导读

25.10 是一份「JOIN 专场」，但四项优化针对的是四个不同的成本来源：懒列复制省的是结果物化的内存拷贝，布隆过滤器省的是不该读的行，OR 条件下推省的是过滤发生的时机，自动统计省的是优化器「猜错基数」的概率。每项都有可对照的实测数字，最大的一个是 24 倍。除 JOIN 之外，QBit 值得单独留意——它把「精度」从建索引时的静态选择变成了查询时的参数，这在向量检索里是很不一样的设计取舍。读完你能知道哪几项可以按需打开、哪几项要留意实验状态。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 25.10 版本包含 **20 个新功能** 👻 **30 项性能优化** 🔮 **103 个 bug 修复** 🎃

本次发布带来了一组 JOIN 改进、用于向量搜索的新数据类型、二级索引的延迟物化，以及更多内容！

## 新贡献者

特别欢迎 25.10 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

以下是新贡献者的名字：

*0xgouda, Ahmed Gouda, Albert Chae, Austin Bonander, ChaiAndCode, David E. Wheeler, DeanNeaht, Dylan, Frank Rosner, GEFFARD Quentin, Giampaolo Capelli, Grant Holly, Guang, Guang Zhao, Isak Ellmer, Jan Rada, Kunal Gupta, Lonny Kapelushnik, Manuel Raimann, Michal Simon, Narasimha Pakeer, Neerav, Raphaël Thériault, Rui Zhang, Sadra Barikbin, copilot-swe-agent[bot], dollaransh17, flozdra, jitendra1411, neeravsalaria, pranav mehta, zlareb1, |2ustam, Андрей Курганский, Артем Юров*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=cV2hiOCzDG4)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.10/)。

## JOIN 中的懒列复制

### 由 Pavel Kruglov 贡献

> 「你们什么时候才停止优化 join 性能？」
> 永远不会！

这个版本再次带来 JOIN 性能优化。

25.10 的第一项 join 改进是**懒列复制**（lazy columns replication）——一项新的优化，在 JOIN 产生大量重复值时降低 CPU 与内存开销。

执行 JOIN 查询时（包括使用 [arrayJoin](https://clickhouse.com/docs/sql-reference/functions/array-join) 函数的查询），输入表的值常常在结果中被复制多份，尤其是某个键有很多匹配时。

举个例子，考虑一张包含[匿名化 Web 分析数据](https://clickhouse.com/docs/getting-started/example-datasets/metrica)的 `hits` 表，下图示意了其中的 `ClientIP` 与 `URL` 两列：

![25.10-image1.png](https://clickhouse.com/uploads/25_10_image1_63adbec231.png)

当我们做自连接：

```sql
SELECT ...
FROM
    hits AS t1 INNER JOIN hits AS t2
    ON t1.ClientIP = t2.ClientIP;
```

结果可能大量重复来自两侧的取值：

![25.10-image2.png](https://clickhouse.com/uploads/25_10_image2_cb252579b2.png)

对于 `URL` 这样的宽列，这种复制会消耗可观的 CPU 周期与内存，因为相同的值在内存里被反复拷贝。

在 **25.10** 中，ClickHouse 不再在 JOIN 期间花费 CPU 和内存去复制重复值。

我们为 `URL` 这类被复制的列引入了**新的内部表示**。

ClickHouse 现在不再物理复制数据，而是保留**原始未复制的列**，并配上一个**指向它的紧凑索引列**：

![25.1-image3.png](https://clickhouse.com/uploads/25_1_image3_362ce06d45.png)

我们把这个机制叫作**懒列复制**：它把物理值的复制推迟到真正需要时（而往往永远不需要）。

要控制该行为，使用这两个设置：

* [enable_lazy_columns_replication](https://clickhouse.com/docs/operations/settings/settings#enable_lazy_columns_replication)
* [allow_special_serialization_kinds_in_output_formats](https://clickhouse.com/docs/operations/settings/settings#allow_special_serialization_kinds_in_output_formats)

### 实际效果观察

为了量化效果，我们在 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存）上，用 [hits 表](https://clickhouse.com/docs/getting-started/example-datasets/metrica)做了基准测试。

*这里说明如何自行[创建](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse-cloud/create.sql)并[导入](https://github.com/ClickHouse/ClickBench/blob/54b1b9f0b81093aa74406c3d844c410205b89817/clickhouse-cloud/benchmark.sh#L17)这张表。*

首先，**不开启懒复制**跑示例自连接：

```sql
SELECT sum(cityHash64(URL))
FROM
    hits AS t1 INNER JOIN hits AS t2
    ON t1.ClientIP = t2.ClientIP
SETTINGS
    enable_lazy_columns_replication = 0,
    allow_special_serialization_kinds_in_output_formats = 0;
```

```text
┌─sum(cityHash64(URL))─┐
│  8580639250520379278 │
└──────────────────────┘

1 row in set. Elapsed: 83.396 sec. Processed 199.99 million rows, 10.64 GB (2.40 million rows/s., 127.57 MB/s.)
Peak memory usage: 4.88 GiB.
```

然后**开启懒列复制**跑同一条查询：

```sql
SELECT sum(cityHash64(URL))
FROM
    hits AS t1 INNER JOIN hits AS t2
    ON t1.ClientIP = t2.ClientIP
SETTINGS
    enable_lazy_columns_replication = 1,
    allow_special_serialization_kinds_in_output_formats = 1;
```

```text
┌─sum(cityHash64(URL))─┐
│  8580639250520379278 │
└──────────────────────┘

1 row in set. Elapsed: 4.078 sec. Processed 199.99 million rows, 10.64 GB (49.04 million rows/s., 2.61 GB/s.)
Peak memory usage: 4.57 GiB.
```

**结果：** 懒列复制让这个自连接**快了 20 倍以上**，同时因为避免了大型字符串值的无谓拷贝，峰值内存还略有下降。

## JOIN 中的布隆过滤器

### 由 Alexander Gololobov 贡献

下一项 join 优化推广了 ClickHouse [全排序归并 JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#full-sorting-merge-join) 算法中已经在用的技术：在真正执行 join 之前，让被 join 的表[按对方的 join key 互相过滤](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#filtering-tables-by-each-others-join-key-values-before-joining)。

在 **25.10** 中，类似的优化被引入了 ClickHouse 最快的 join 算法——[并行哈希 JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)。

加速方式是：① 在运行时用 join 右侧的 join key 数据构建一个布隆过滤器，并把这个过滤器传给 ② join 左侧数据的扫描。下图勾勒了并行哈希 JOIN 的物理查询计划（「query pipeline」）中的这一过程。*其余部分的运作方式可以读[这里](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)。*

![25.10-image3.png](https://clickhouse.com/uploads/25_10_image3_1ce948e652.png)

该优化由设置 [enable_join_runtime_filters](https://clickhouse.com/docs/operations/settings/settings#enable_join_runtime_filters) 控制。

我们在 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存）上，用 scale factor 100 的 [TPC-H 数据集](https://clickhouse.com/docs/getting-started/example-datasets/tpch)做了基准测试。下面先看这项优化如何改变查询计划，再实测它的影响。

### 观察逻辑计划

窥探 JOIN 查询底层最简便的方式，是用 `EXPLAIN plan` 查看它的**逻辑查询计划**。

我们对 TPC-H 的 `orders` 与 `customer` 表按 `custkey` 列做一次简单 join，并**关闭**基于布隆过滤器的预过滤：

```sql
EXPLAIN plan
SELECT *
FROM orders, customer
WHERE o_custkey = c_custkey
SETTINGS enable_join_runtime_filters = 0;
```

计划中相关的部分是这样的：

```text
...
Join
...
ReadFromMergeTree (default.orders)
ReadFromMergeTree (default.customer)
```

我们跳过计划的其余部分，聚焦核心机制。

**从下往上**读输出，可以看到 ClickHouse 计划读取 `orders` 和 `customer` 两张表的数据，然后执行 join。

接着，我们查看同一个 join 在**开启运行时预过滤**时的逻辑查询计划：

```sql
EXPLAIN plan
SELECT *
FROM orders, customer
WHERE o_custkey = c_custkey
SETTINGS enable_join_runtime_filters = 1;
```

计划中相关的部分是这样的：

```text
...
Join
...
Prewhere filter column: __filterContains(_runtime_filter_14211390369232515712_0, __table1.o_custkey)
...
BuildRuntimeFilter (Build runtime join filter on __table2.c_custkey (_runtime_filter_14211390369232515712_0))
...
```

**从下往上**读，可以看到 ClickHouse 首先 ① 用**右侧**（`customer`）表的 join key 值构建了一个**布隆过滤器**。

这个运行时过滤器随后 ② 作为 [**PREWHERE**](https://clickhouse.com/docs/optimize/prewhere) **过滤条件**应用在**左侧**（`orders`）表上，让无关的行在 join 执行**之前**就被跳过。

{{< figure src="/images/posts/clickhouse/blog-0341-clickhouse-release-25-10/01-flow.svg" caption="运行时过滤器的数据流：先用 build 侧的 join key 建布隆过滤器，再把它作为 PREWHERE 下推到 probe 侧扫描，多读的行在 join 之前就被剪掉。" >}}

> 💡 **译注**：为什么一个布隆过滤器能同时省时间又省内存？因为 join 的 probe 侧本来要扫描整张左表，而左侧绝大多数行在右侧根本没有匹配——这些行被读进来、解压、算 hash 之后才发现没戏。布隆过滤器是「可能不存在」的紧凑摘要，能在扫描阶段就否掉大部分 granule（`__filterContains` 作为 PREWHERE 生效）。省掉的不只是 CPU，还有这些行在哈希表里产生的中间状态，所以峰值内存从 1.24 GiB 掉到 185 MiB。

### 有无运行时过滤的查询对比

现在我们实际运行那条 join 查询的一个稍作扩展的版本，这次 join `orders`、`customer` 和 `nation`，计算来自法国的客户的平均订单总额。

先**关闭运行时预过滤**：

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

然后**开启运行时预过滤**，再跑同一条查询：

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

**结果：**

开启运行时预过滤后，同一条查询**快了 2.1 倍**，内存占用**少了近 7 倍**。

通过在早期用布隆过滤器过滤行，ClickHouse 避免扫描和处理不必要的数据，从而带来更快的 join 和更低的资源占用。

## JOIN 中复杂条件的下推

### 由 Yarik Briukhovetskyi 贡献

ClickHouse 现在可以把 JOIN 查询中的**复杂 OR 条件下推**，在 join 真正发生之前就提前过滤各张表。

这项优化的生效条件是：OR 条件的每个分支里，都至少包含针对参与 join 的每张表的一个过滤谓词。

例如：

```sql
(t1.k IN (1,2) AND t2.x = 100)
OR
(t1.k IN (3,4) AND t2.x = 200)
```

在这个例子里，join 的两侧（t1 与 t2）在每个分支中都有谓词。

于是 ClickHouse 可以把它们**合并并下推**为：

* 左表用 `t1.k IN (1,2,3,4)`

* 右表用 `t2.x IN (100,200)`

这让两张表都能在 **join 之前被预过滤**，减少读取的数据量并提升性能。

该优化由设置 [use_join_disjunctions_push_down](https://clickhouse.com/docs/operations/settings/settings#use_join_disjunctions_push_down) 控制。

为了看它在实践中如何工作，我们用一个简单的例子，基于 [**TPC-H 数据集**](https://clickhouse.com/docs/getting-started/example-datasets/tpch)（scale factor 100）、在 **AWS EC2 m6i.8xlarge 实例**（32 vCPU、128 GiB 内存）上演示。

我们把 customer 与 nation 两表按 `c_nationkey` join，条件里包含两个 OR 分支，每个分支都同时过滤 join 两侧。

### 观察逻辑计划

首先，在**不开启**下推优化的情况下查看这条查询的**逻辑查询计划**：

```sql
EXPLAIN plan
SELECT *
FROM customer AS c
INNER JOIN nation AS n
    ON c.c_nationkey = n.n_nationkey
WHERE (c.c_name LIKE 'Customer#00000%' AND n.n_name = 'GERMANY')
   OR (c.c_name LIKE 'Customer#00001%' AND n.n_name = 'FRANCE')
SETTINGS use_join_disjunctions_push_down = 0;
```

在这个计划里，ClickHouse 只是读取两张表的数据，并在 join **过程中**应用完整过滤条件：

```text
Join
...
ReadFromMergeTree (default.customer)
ReadFromMergeTree (default.nation)
```

现在打开新优化：

```sql
EXPLAIN plan
SELECT *
FROM customer AS c
INNER JOIN nation AS n
    ON c.c_nationkey = n.n_nationkey
WHERE (c.c_name LIKE 'Customer#00000%' AND n.n_name = 'GERMANY')
   OR (c.c_name LIKE 'Customer#00001%' AND n.n_name = 'FRANCE')
SETTINGS use_join_disjunctions_push_down = 1;
```

这一次，ClickHouse 识别出两个分支都对两张表含有谓词。

它为每一侧**推导出独立的过滤条件**并下推，让 customer 和 nation 都在 join **之前**完成过滤：

```text
Join
...
Filter
ReadFromMergeTree (default.customer)
...
Filter
ReadFromMergeTree (default.nation)
```

### 基准测试

接着，我们实际运行查询，对比关闭与开启优化的差别。

**不开启下推：**

```sql
SELECT *
FROM customer AS c
INNER JOIN nation AS n
    ON c.c_nationkey = n.n_nationkey
WHERE (c.c_name LIKE 'Customer#00000%' AND n.n_name = 'GERMANY')
   OR (c.c_name LIKE 'Customer#00001%' AND n.n_name = 'FRANCE')
SETTINGS use_join_disjunctions_push_down = 0;
```

```text
788 rows in set. Elapsed: 0.240 sec. Processed 15.00 million rows, 2.93 GB (62.56 million rows/s., 12.21 GB/s.)
Peak memory usage: 261.30 MiB.
```

**开启下推：**

```sql
SELECT *
FROM customer AS c
INNER JOIN nation AS n
    ON c.c_nationkey = n.n_nationkey
WHERE (c.c_name LIKE 'Customer#00000%' AND n.n_name = 'GERMANY')
   OR (c.c_name LIKE 'Customer#00001%' AND n.n_name = 'FRANCE')
SETTINGS use_join_disjunctions_push_down = 0;
```

```text
788 rows in set. Elapsed: 0.010 sec. Processed 24.60 thousand rows, 4.81 MB (2.47 million rows/s., 482.53 MB/s.)
Peak memory usage: 4.30 MiB.
```

**结果：**

开启下推后，同一条查询**快了 24 倍**，内存占用**少了 60 倍以上**。

> 💡 **译注**：注意「开启下推」那段示例 SQL 里写的仍是 `use_join_disjunctions_push_down = 0`，与上下文矛盾，应为原文笔误（正确值是 `1`）。也正因为下推把谓词变成了两表各自的 `Filter` 节点，处理的数值从 1500 万行 / 2.93 GB 掉到 2.46 万行 / 4.81 MB——读的量级已经不是「优化了扫描」，而是「根本不扫」。

通过把 join 两侧的过滤条件都下推到表扫描，ClickHouse 避免了读取和处理数百万行无关数据。

## 为 MergeTree 表自动构建列统计

### 由 Anton Popov 贡献

这是本版本第四项与 join 相关的优化，只不过是间接的。

在上一个版本中，ClickHouse 引入了[**自动全局 join 重排序**](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering)，让引擎能高效重排横跨几十张表的复杂 join 图。这带来了显著改进，例如某条 TPC-H 示例查询上[提速 **1,450 倍**、内存占用降低 **25 倍**](https://clickhouse.com/blog/clickhouse-release-25-09#benchmarks-tpc-h-results)。

全局 join 重排序在 join 键与过滤涉及的列有[**列统计信息**](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#available-types-of-column-statistics)时效果最好。直到现在，这些统计信息必须为每一列手工创建。

从 **25.10** 开始，ClickHouse 可以用新的表级设置 [auto_statistics_types](https://clickhouse.com/docs/operations/settings/merge-tree-settings#auto_statistics_types)**自动为 MergeTree 表中所有合适的列创建统计信息**。

该设置定义要构建哪些类型的统计（例如 `minmax`、`uniq`、`countmin`）：

```sql
CREATE TABLE tpch.orders (...) ORDER BY (o_orderkey)
SETTINGS auto_statistics_types = 'minmax, uniq, countmin';
```

这会为表中所有列自动启用统计信息生成。

也可以在你的服务端配置里为所有 MergeTree 表全局配置：

```bash
$ cat /etc/config.d/merge_tree.yaml
```

```text
merge_tree:
    auto_statistics_types: 'minmax, uniq, countmin'
```

通过自动保持统计信息最新，ClickHouse 能做出更聪明的 join 与过滤决策，改进查询规划，并在无需手工调优的情况下同时降低内存占用与运行时间。

> 这四个特性（**懒列复制**、**JOIN 中的布隆过滤器**、**复杂条件下推**、**自动列统计**）是 ClickHouse 一长串 JOIN 优化中的最新一批，而且不会是最后一批。

## QBit 数据类型

### 由 Raufs Dunamalijevs 贡献

QBit 是用于向量嵌入的数据类型，允许你在运行时调整搜索精度。它采用位切片的数据布局——每个数值按位切开，查询时指定要取多少（最高有效）位。

```sql
CREATE TABLE vectors (
    id UInt64, name String, ...
    vec QBit(BFloat16, 1536)
) ORDER BY ();
```

```sql
SELECT id, name FROM vectors
ORDER BY L2DistanceTransposed(vector, target, 10)
LIMIT 10;
```

Raufs Dunamalijevs 在博客「[我们做了一个能在查询时选择精度的向量搜索引擎](https://clickhouse.com/blog/qbit-vector-search)」中详细写了 QBit。

## SQL 更新

### 由 Nihal Z. Miaji、Surya Kant Ranjan、Simon Michal 贡献

ClickHouse 25.10 对支持的 SQL 语法做了若干增补。

> 视频：[SQL 新语法演示](https://www.youtube.com/watch?v=zfLyRys1IEc)

首先是 `<=>`（IS NOT DISTINCT FROM）运算符的通用化支持——此前它只在查询的 `JOIN ON` 部分可用。该运算符提供把 NULL 视为相同的等值比较。看看它怎么工作：

```sql
SELECT NULL <=> NULL, NULL = NULL;
```

```text
┌─isNotDistinc⋯NULL, NULL)─┬─equals(NULL, NULL)─┐
│                        1 │ ᴺᵁᴸᴸ               │
└──────────────────────────┴────────────────────┘
```

接下来是[负数 limit 与 offset](https://clickhouse.com/docs/sql-reference/statements/select/limit)。这在我们想取出 `n` 条最新记录、但要以升序返回时很有用。我们用[英国房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)来探索这个特性。

假设我们想找出 2024 年以来成交价超过 1000 万英镑的房产，按日期降序排列。可以这样写：

```sql
SELECT date, price, county, district
FROM uk.uk_price_paid
WHERE date >= '2024-01-01' AND price > 10_000_000
ORDER BY date DESC LIMIT 10;
```

```text
┌───────date─┬────price─┬─county────────────────────┬─district──────────────────┐
│ 2025-03-13 │ 12000000 │ CHESHIRE WEST AND CHESTER │ CHESHIRE WEST AND CHESTER │
│ 2025-03-06 │ 18375000 │ STOKE-ON-TRENT            │ STOKE-ON-TRENT            │
│ 2025-03-06 │ 10850000 │ HERTFORDSHIRE             │ HERTSMERE                 │
│ 2025-03-04 │ 11000000 │ PORTSMOUTH                │ PORTSMOUTH                │
│ 2025-03-04 │ 18000000 │ GREATER LONDON            │ HAMMERSMITH AND FULHAM    │
│ 2025-03-03 │ 12500000 │ ESSEX                     │ BASILDON                  │
│ 2025-02-20 │ 16830000 │ GREATER LONDON            │ CITY OF WESTMINSTER       │
│ 2025-02-13 │ 13950000 │ GREATER LONDON            │ KENSINGTON AND CHELSEA    │
│ 2025-02-07 │ 81850000 │ ESSEX                     │ EPPING FOREST             │
│ 2025-02-07 │ 24920000 │ GREATER LONDON            │ HARINGEY                  │
└────────────┴──────────┴───────────────────────────┴───────────────────────────┘
```

但假设我们想拿到同样这 10 笔最新成交，却要求按日期升序排列。这正是负数 limit 派上用场的地方。我们可以这样调整查询的 `ORDER BY` 与 `LIMIT` 部分：

```sql
SELECT date, price, county, district
FROM uk.uk_price_paid
WHERE date >= '2024-01-01' AND price > 10_000_000
ORDER BY date LIMIT -10;
```

然后会看到下面的结果：

```text
┌───────date─┬────price─┬─county────────────────────┬─district──────────────────┐
│ 2025-02-07 │ 29240000 │ GREATER LONDON            │ MERTON                    │
│ 2025-02-07 │ 75960000 │ WARRINGTON                │ WARRINGTON                │
│ 2025-02-13 │ 13950000 │ GREATER LONDON            │ KENSINGTON AND CHELSEA    │
│ 2025-02-20 │ 16830000 │ GREATER LONDON            │ CITY OF WESTMINSTER       │
│ 2025-03-03 │ 12500000 │ ESSEX                     │ BASILDON                  │
│ 2025-03-04 │ 11000000 │ PORTSMOUTH                │ PORTSMOUTH                │
│ 2025-03-04 │ 18000000 │ GREATER LONDON            │ HAMMERSMITH AND FULHAM    │
│ 2025-03-06 │ 18375000 │ STOKE-ON-TRENT            │ STOKE-ON-TRENT            │
│ 2025-03-06 │ 10850000 │ HERTFORDSHIRE             │ HERTSMERE                 │
│ 2025-03-13 │ 12000000 │ CHESHIRE WEST AND CHESTER │ CHESHIRE WEST AND CHESTER │
└────────────┴──────────┴───────────────────────────┴───────────────────────────┘
```

我们也可以在负数 limit 之外再给一个负数 offset，用来翻页。要按日期升序看接下来 10 笔最新成交，可以这样写：

```sql
SELECT date, price, county, district
FROM uk.uk_price_paid
WHERE date >= '2024-01-01' AND price > 10_000_000
ORDER BY date LIMIT -10 OFFSET -10;
```

```text
┌───────date─┬─────price─┬─county──────────┬─district────────────┐
│ 2025-01-21 │  10650000 │ NOTTINGHAMSHIRE │ ASHFIELD            │
│ 2025-01-21 │  22722671 │ GREATER LONDON  │ CITY OF WESTMINSTER │
│ 2025-01-22 │ 109500000 │ GREATER LONDON  │ CITY OF LONDON      │
│ 2025-01-24 │  11700000 │ THURROCK        │ THURROCK            │
│ 2025-01-25 │  75570000 │ GREATER LONDON  │ CITY OF WESTMINSTER │
│ 2025-01-29 │  12579711 │ SUFFOLK         │ MID SUFFOLK         │
│ 2025-01-31 │  29307333 │ GREATER LONDON  │ EALING              │
│ 2025-02-07 │  81850000 │ ESSEX           │ EPPING FOREST       │
│ 2025-02-07 │  24920000 │ GREATER LONDON  │ HARINGEY            │
│ 2025-02-07 │ 151420000 │ GREATER LONDON  │ MERTON              │
└────────────┴───────────┴─────────────────┴─────────────────────┘
```

如果还想看再下一批 10 条，就把查询最后一行改成 `LIMIT -10 OFFSET -20`，以此类推。

最后，ClickHouse 现在支持 [`LIMIT BY ALL`](https://clickhouse.com/docs/sql-reference/statements/select/limit-by#limit-by-all)。看一个能用上这个子句的例子。下面这条查询返回大伦敦地区成交价超过 1000 万英镑的住宅房产信息：

```sql
SELECT town, district, type
FROM uk.uk_price_paid
WHERE county = 'GREATER LONDON' AND price > 10_000_000 AND type <> 'other'
ORDER BY price DESC
LIMIT 10;
```

```text
┌─town───┬─district───────────────┬─type─────┐
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ CITY OF WESTMINSTER    │ terraced │
│ LONDON │ CITY OF WESTMINSTER    │ flat     │
│ LONDON │ KENSINGTON AND CHELSEA │ terraced │
│ LONDON │ CITY OF WESTMINSTER    │ terraced │
│ LONDON │ KENSINGTON AND CHELSEA │ flat     │
└────────┴────────────────────────┴──────────┘
```

City of Westminster 出现了很多次，这很合理，因为它是城里房价高昂的区域。假设我们只想让每种 `(town,district,type)` 组合返回一次。可以用 `LIMIT BY` 语法做到：

```sql
SELECT town, district, type
FROM uk.uk_price_paid
WHERE county = 'GREATER LONDON' AND price > 10_000_000 AND type <> 'other'
ORDER BY price DESC
LIMIT 1 BY town, district, type
LIMIT 10;
```

```text
┌─town───┬─district───────────────┬─type──────────┐
│ LONDON │ CITY OF WESTMINSTER    │ flat          │
│ LONDON │ CITY OF WESTMINSTER    │ terraced      │
│ LONDON │ KENSINGTON AND CHELSEA │ terraced      │
│ LONDON │ KENSINGTON AND CHELSEA │ flat          │
│ LONDON │ KENSINGTON AND CHELSEA │ detached      │
│ LONDON │ SOUTHWARK              │ flat          │
│ LONDON │ KENSINGTON AND CHELSEA │ semi-detached │
│ LONDON │ CITY OF WESTMINSTER    │ detached      │
│ LONDON │ CAMDEN                 │ detached      │
│ LONDON │ CITY OF LONDON         │ detached      │
└────────┴────────────────────────┴───────────────┘
```

或者，与其在 `LIMIT BY` 后面把所有字段名都列出来，我们可以用 `LIMIT BY ALL`：

```sql
SELECT town, district, type
FROM uk.uk_price_paid
WHERE county = 'GREATER LONDON' AND price > 10_000_000 AND type <> 'other'
ORDER BY price DESC
LIMIT 1 BY ALL
LIMIT 10;
```

这样会返回同一批记录。

## Arrow Flight 服务端与客户端兼容

### 由 zakr600、Vitaly Baranov 贡献

在 ClickHouse 25.8 中，我们引入了 [Arrow Flight 集成](https://clickhouse.com/blog/clickhouse-release-25-08#arrow-flight-integration)，让 ClickHouse 可以作为 Arrow Flight 服务端或客户端使用。

该集成最初相当初级，但这两个月里持续在开发。到 ClickHouse 25.10，我们可以用 ClickHouse 的 Arrow Flight 客户端去查询 ClickHouse 的 Arrow Flight 服务端。

可以在 ClickHouse Server 里加一个包含下面内容的配置文件：

```yaml
arrowflight_port: 6379
arrowflight:
  enable_ssl: false
  auth_required: false
```

这样就会有一个 Arrow Flight 服务端跑在 6379 端口。目前它只能查询 `default` 库，但我们可以用新的 [alias 表引擎](https://clickhouse.com/docs/engines/table-engines/special/alias)绕开这个限制：

```sql
CREATE TABLE uk_price_paid
ENGINE = Alias(uk, uk_price_paid);
```

然后就能用 Arrow 客户端查询这张表：

```sql
SELECT max(price), count()
FROM arrowflight('localhost:6379', 'uk_price_paid', 'default', '');
```

```text
┌─max(price)─┬──count()─┐
│  900000000 │ 30452463 │
└────────────┴──────────┘
```

## 二级索引的延迟物化

### 由 George Larionov 贡献

25.10 还引入了允许推迟二级索引物化的设置。如果表里有构建起来很慢的索引（例如[近似向量搜索索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/annindexes)），我们可能就想这么做。

我们借助一些 DBpedia 嵌入向量来看它怎么工作。把它们导入下面这张表：

```sql
CREATE OR REPLACE TABLE dbpedia
(
  id      String,
  title   String,
  text    String,
  vector  Array(Float32) CODEC(NONE),
  INDEX vector_idx vector TYPE vector_similarity('hnsw', 'L2Distance', 1536)
) ENGINE = MergeTree
ORDER BY (id);
```

然后下载一个 Parquet 文件，里面约有 4 万条嵌入向量：

```bash
wget https://huggingface.co/api/datasets/Qdrant/dbpedia-entities-openai3-text-embedding-3-large-1536-1M/parquet/default/train/0.parquet
```

现在把这些记录插进表里：

```sql
INSERT INTO dbpedia
SELECT `_id` AS id, title, text,
       `text-embedding-3-large-1536-embedding` AS vector
FROM file('0.parquet');
```

```text
0 rows in set. Elapsed: 6.161 sec. Processed 38.46 thousand rows, 367.26 MB (6.24 thousand rows/s., 59.61 MB/s.)
Peak memory usage: 932.41 MiB.
```

导入这些记录花了 6 秒多一点，同时还在物化 HNSW 索引。

现在复制一份 `dbpedia` 表：

```sql
create table dbpedia2 as dbpedia;
```

我们可以通过下面的设置推迟索引物化的时机：

```sql
SET exclude_materialize_skip_indexes_on_insert='vector_idx';
```

如果我们把之前的插入语句在 `dbpedia2` 上重复一遍：

```sql
INSERT INTO dbpedia2
SELECT `_id` AS id, title, text,
       `text-embedding-3-large-1536-embedding` AS vector
FROM file('0.parquet');
```

可以看到它明显更快：

```text
0 rows in set. Elapsed: 0.522 sec. Processed 38.46 thousand rows, 367.26 MB (73.68 thousand rows/s., 703.59 MB/s.)
Peak memory usage: 931.08 MiB.
```

我们可以用下面这条查询看索引是否已被物化：

```sql
SELECT table, data_compressed_bytes, data_uncompressed_bytes, marks_bytes FROM system.data_skipping_indices
WHERE name = 'vector_idx';
```

```text
┌─table────┬─data_compressed_bytes─┬─data_uncompressed_bytes─┬─marks_bytes─┐
│ dbpedia  │             124229003 │               128770836 │          50 │
│ dbpedia2 │                     0 │                       0 │           0 │
└──────────┴───────────────────────┴─────────────────────────┴─────────────┘
```

在 `dbpedia2` 里，可以看到占用的字节数是 0，这正是我们预期的。索引会在后台 merge 过程中物化；如果想让它立刻发生，可以运行这条查询：

```sql
ALTER TABLE dbpedia2 MATERIALIZE INDEX vector_idx
SETTINGS mutations_sync = 2;
```

再次查询 `data_skipping_indices` 表会返回：

```text
┌─table────┬─data_compressed_bytes─┬─data_uncompressed_bytes─┬─marks_bytes─┐
│ dbpedia  │             124229003 │               128770836 │          50 │
│ dbpedia2 │             124237137 │               128769912 │          50 │
└──────────┴───────────────────────┴─────────────────────────┴─────────────┘
```

另外，如果我们想看某个 part 上是否已经物化了索引，可以查询 `system.parts` 表：

```sql
SELECT name, table, secondary_indices_compressed_bytes, secondary_indices_uncompressed_bytes, secondary_indices_marks_bytes
FROM system.parts;
```

```text
Row 1:
──────
name:                                 all_1_1_0
table:                                dbpedia
secondary_indices_compressed_bytes:   124229003 -- 124.23 million
secondary_indices_uncompressed_bytes: 128770836 -- 128.77 million
secondary_indices_marks_bytes:        50

Row 2:
──────
name:                                 all_1_1_0_2
table:                                dbpedia2
secondary_indices_compressed_bytes:   124237137 -- 124.24 million
secondary_indices_uncompressed_bytes: 128769912 -- 128.77 million
secondary_indices_marks_bytes:        50
```

我们甚至可以用下面的设置在 merge 期间不构建索引：

```sql
CREATE TABLE t (...)
SETTINGS materialize_skip_indexes_on_merge = false;
```

或者把某些（重量级）索引排除在计算之外：

```sql
CREATE TABLE t (...)
SETTINGS exclude_materialize_skip_indexes_on_merge = 'vector_idx';
```

## 总结

- **四项 JOIN 优化针对四种不同成本**：懒列复制省结果物化的拷贝（20 倍）、布隆过滤器省不该读的行（2.1 倍、内存少近 7 倍）、OR 条件下推让过滤发生在扫描阶段（24 倍）、自动统计让优化器不再猜错基数。前三项都能用设置单独开关，便于 A/B。
- **懒列复制需要两个设置一起开**：`enable_lazy_columns_replication` 和 `allow_special_serialization_kinds_in_output_formats`。前者决定表示，后者决定输出格式能否接受这种特殊序列化，只开一个可能看不到效果。
- **自动列统计补上了 25.9 的前置条件**：`auto_statistics_types` 可设 `minmax` / `uniq` / `countmin`，既可建表时指定，也可在 `merge_tree` 配置里全局设置。建统计本身有成本，宽表上要权衡写入放大。
- **QBit 的核心是「精度变成查询时参数」**：位切片布局让 `L2DistanceTransposed(vec, target, 10)` 只用前 10 位，召回率和速度的权衡从建索引时移到了每次查询。
- **索引延迟物化对向量索引尤其有用**：`exclude_materialize_skip_indexes_on_insert` 让导入从 6.161 秒降到 0.522 秒，代价是索引在后台 merge 才建好；要立刻可用就 `ALTER TABLE ... MATERIALIZE INDEX ... SETTINGS mutations_sync = 2`。
- 一句话：25.10 让 JOIN 的四个成本项同时下降，并把「什么时候付索引构建的钱」交回给用户决定。
