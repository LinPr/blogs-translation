# ClickHouse 25.9 发布：全局 JOIN 重排序、二级索引流式读与新文本索引

> 原文标题：ClickHouse Release 25.9
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-09
> 发布日期：2025-10-01
> 原文作者：ClickHouse

---

## 核心要点

- 25.9 包含 **25 项新功能、22 项性能优化、83 个 bug 修复**。
- **全局 JOIN 重排序**上线：可以重排横跨几十张表、覆盖 inner / left / right outer / cross / semi / anti 等类型的 join 图。TPC-H（SF=100）六表 join 在**有列统计**时从 **3903.678 秒 / 99.12 GiB** 降到 **2.702 秒 / 3.94 GiB**，约 **1,450 倍**，内存省约 25 倍。
- 该特性目前依赖**手工创建的列统计信息**；两个开关是 `query_plan_optimize_join_order_limit`（限制参与重排的最大表数）和 `allow_statistics_optimize`。
- **二级索引改成流式读取**（`use_skip_indexes_on_data_read`）：索引检查与数据读取交错进行，不再先扫完整个索引；10 亿行表 + 2 GiB 以上布隆过滤器索引上，`LIMIT 1` 查询从 10 秒降到 2.4 秒（**4 倍以上**）。
- **新一代文本索引**（实验，`allow_experimental_full_text_index`）按 skip index granule 组织数据、面向流式读取；Hacker News 的 2873 万行数据上 `hasToken(text, 'OpenAI')` 聚合查询耗时 **0.026 秒**，无索引时约 **1.545 秒**（约 10 倍差距），`searchAll` 为 0.012 秒。
- 其他：Data Lake 支持 `ALTER UPDATE` / `DROP TABLE`、新增 `iceberg_metadata_log` 系统表、`arrayExcept` 函数、布尔设置可省略 `= true`、S3 可指定 storage class。

## 导读

25.9 把三件「查询引擎的老难题」各推进了一步。第一是 JOIN 顺序：24.12 只做两表间的局部重排，这版扩展到多表全局重排，代价是必须知道各表基数——于是列统计从「可选优化」变成「必须准备好的前提」。第二是二级索引：过去索引先扫完再读数据，`LIMIT` 短路等于白等，改成流式交错后索引的启动开销消失。第三是全文索引：放弃 FST 换成面向 granule 的流式结构。三个改动的共同点都是「别再串行地先做完 A 再做 B」。读完你能判断该打开哪些设置，以及哪里还缺前置条件。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 25.9 版本包含 **25 个新功能** 🍎 **22 项性能优化** 🍁 **83 个 bug 修复** 🌿

本次发布带来了自动全局 JOIN 重排序、二级索引的流式读取、新的文本索引，以及更多内容！

## 新贡献者

特别欢迎 25.9 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

以下是新贡献者的名字：

*Aly Kafoury, Christian Endres, Dmitry Prokofyev, Kaviraj, Max Justus Spransy, Mikhail Kuzmin, Sergio de Cristofaro, Shruti Jain, c-end, dakang, jskong1124, polako, rajatmohan22, restrry, shruti-jain11, somrat.dutta, travis, yanglongwei*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=LCHEPNXo8kQ)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.9/)。

## JOIN 重排序

### 由 Vladimir Cherkasov 贡献

许多 ClickHouse 用户长期以来的梦想在这个版本实现了：**自动全局 JOIN 重排序**。

ClickHouse 现在可以重排横跨几十张表、覆盖最常见 join [类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)（inner、left/right outer、cross、semi、anti）的复杂 join 图。自动全局 JOIN 重排序利用了「三张表以上的 join 满足[结合律](https://en.wikipedia.org/wiki/Associative_property)」这一事实。

### 为什么 join 顺序很重要

例如，数据库可以选择先 join 表 `A` 和 `B`，再把结果和表 `C` join：

![A join B then C](https://clickhouse.com/uploads/0_25_9_8dc99321f7.png)

也可以先 join `B` 和 `C`，再把结果和 `A` join：

![B join C then A](https://clickhouse.com/uploads/1_25_9_8d708bb7bd.png)

或者先 join `A` 和 `C`，再把结果和 `B` join：

![A join C then B](https://clickhouse.com/uploads/2_25_9_192de5c4c1.png)

三种情况的最终结果相同。

参与 join 的表越多，全局 join 顺序就越重要。

在某些情况下，**好的与坏的 join 顺序在运行时间上能相差好几个数量级**！

要理解 join 顺序为何如此重要，我们先简单回顾 ClickHouse 如何执行 join。

### ClickHouse 的 join 如何工作

简单回顾：ClickHouse [最快](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5#imdb-large-join-runs)的那些 join 算法——包括默认的[**并行哈希 JOIN**](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)——都有两个阶段：

1. **Build 阶段：** 把右侧表加载进内存中的哈希表。
2. **Probe 阶段：** 流式读取左侧表，并在哈希表中查找。

![3_25.9.png](https://clickhouse.com/uploads/3_25_9_abe186190e.png)

> 因为 build 侧会被整体加载进内存，把较小的表放在 join 的右侧通常高效得多。

其他 [join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5#overview-of-clickhouse-join-algorithms)（比如用外部排序而非内存哈希表的[**部分归并 JOIN**](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#partial-merge-join)）同样有 build 与 probe 阶段。在这些算法里，把小表放在 build 侧也一样能加快执行。

### 局部 join 重排序

针对两张表的自动**局部** join 重排序最早在 24.12 [引入](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering)。该优化把两张表中较小的那张挪到右侧（**build**）侧，从而减少构建哈希表的工作量。

### 全局 join 重排序

在 25.9 中，ClickHouse 引入了**全局** join 重排序，在查询优化阶段为超过两张表的情况决定最优 join 顺序（build 与 probe 的分配）。

![4_25.9.png](https://clickhouse.com/uploads/4_25_9_a2eacad52f.png)

全局 join 顺序优化比局部优化难得多。由于可能的 join 顺序数量随表数指数增长，ClickHouse 无法穷举搜索空间。数据库改为运行贪心优化算法，快速收敛到一个「足够好」的 join 顺序。

该优化算法还需要 join 列的基数估计——即在（考虑额外 WHERE 过滤后）两张被 join 的表预计各有多少行。基数估计来自存储引擎的行数估计，或[列统计信息](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#available-types-of-column-statistics)（如果有的话）。

截至目前，列统计信息必须手工创建（见下面的例子）。我们计划在后续版本中为新表自动创建列统计信息。

{{< figure src="/images/posts/clickhouse/blog-0340-clickhouse-release-25-09/01-flow.svg" caption="全局 join 重排序的决策路径：从候选 join 图出发，用行数估计与列统计估基数，再用贪心算法收敛出 build 与 probe 的分配。" >}}

> 💡 **译注**：为什么「有统计」和「没统计」能差 1,450 倍？因为 join 顺序优化的输入是基数估计，而没统计时 ClickHouse 只能用存储引擎的行数这类粗粒度信息，六表 join 里三四个数量级的误判会叠加——一旦把小表放到 probe、大表塞进 build 侧，就会真的把 99 GiB 内存的哈希表建出来。这也是为什么这版把 `auto_statistics_types`（25.10 引入）视为这套优化真正可用的前提，而不是可选装饰。

### 控制 join 重排序

两个新设置控制全局 join 重排序：

* [query_plan_optimize_join_order_limit](https://clickhouse.com/docs/operations/settings/settings#query_plan_optimize_join_order_limit) —— 取值是要应用重排序的最大表数。

* [allow_statistics_optimize](https://clickhouse.com/docs/operations/settings/settings#allow_statistics_optimize) —— 允许使用统计信息优化 join 顺序。

### 基准：TPC-H 结果

我们来看它在经典 [**TPC-H** join 基准](https://clickhouse.com/docs/getting-started/example-datasets/tpch)上的表现。

为了评估带列统计的全局 join 重排序的影响，我们在 AWS EC2 m6i.8xlarge 实例（32 vCPU、128 GiB 内存）上创建了两套 TPC-H schema（scale factor 100）：

1. **无统计：** 用[默认 DDL](https://clickhouse.com/docs/getting-started/example-datasets/tpch#data-generation-and-import) 创建的 8 张 TPC-H 表。

2. **有统计：** 同样 8 张表，但[扩展了列统计信息](https://pastila.nl/?01031010/7475d7ba575a41d9fd86eaaff97cb201#SGYcmaof4DoQzewNH3tBKA==)。

表建好之后，可以用[这个脚本里的命令](https://pastila.nl/?003e78ba/abfe6ec788901e3755ade78c516878c5#/d8OIS+RA2PIkS+N9Sw9bQ==)导入数据。

> 如果你想跟着做，上面链接里包含了建表和导入数据的命令。

```sql
CREATE DATABASE tpch_no_stats;
USE tpch_no_stats;
-- Create the 8 tables with the default DDL
-- Load data
```

```sql
CREATE DATABASE tpch_stats;
USE tpch_stats;
-- Create the 8 tables with extended DDL (with column statistics)
-- Load data
```

然后我们跑下面这条 TPC-H 查询（它包含跨六张表的 join）作为测试查询：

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

首先，在**无统计**的表上执行：

```sql
USE tpch_no_stats;
SET query_plan_optimize_join_order_limit = 10;
SET allow_statistics_optimize = 1;

-- test_query
```

```text
   ┌─n_name────┬─────────revenue─┐
1. │ VIETNAM   │  5310749966.867 │
2. │ INDIA     │ 5296094837.7503 │
3. │ JAPAN     │ 5282184528.8254 │
4. │ CHINA     │ 5270934901.5602 │
5. │ INDONESIA │ 5270340980.4608 │
   └───────────┴─────────────────┘

5 rows in set. Elapsed: 3903.678 sec. Processed 766.04 million rows, 16.03 GB (196.23 thousand rows/s., 4.11 MB/s.)
Peak memory usage: 99.12 GiB.
```

那花了**一个多小时**！🐌 而且用掉了 99 GiB 主存。

然后在**有统计**的表上重复同一条查询：

```sql
USE tpch_stats;
SET query_plan_optimize_join_order_limit = 10;
SET allow_statistics_optimize = 1;

-- test_query
```

```text
Query id: 5c1db564-86d0-46c6-9bbd-e5559ccb0355

   ┌─n_name────┬─────────revenue─┐
1. │ VIETNAM   │  5310749966.867 │
2. │ INDIA     │ 5296094837.7503 │
3. │ JAPAN     │ 5282184528.8254 │
4. │ CHINA     │ 5270934901.5602 │
5. │ INDONESIA │ 5270340980.4608 │
   └───────────┴─────────────────┘

5 rows in set. Elapsed: 2.702 sec. Processed 638.85 million rows, 14.76 GB (236.44 million rows/s., 5.46 GB/s.)
Peak memory usage: 3.94 GiB.
```

现在只用了 2.7 秒。**比之前快约 1,450 倍**，内存占用少约 25 倍。

### join 重排序的下一步

这只是 ClickHouse 全局 join 重排序的**第一步**。目前它需要手工创建的统计信息。后续步骤包括：

* **自动创建统计信息** —— 免除手工设置。
* **支持更多 join 类型（如 outer join）以及对子查询的 join**
* **更强的 join 重排序算法** —— 处理更大的 join 图和更复杂的场景。

敬请期待。

## 二级索引的流式读取

### 由 Amos Bird 贡献

在 ClickHouse 25.9 之前，**二级索引**（minmax、set、布隆过滤器、vector、text 等）是在读取底层表数据**之前**完成求值的。这种串行过程有几个缺点：

* **对 LIMIT 不友好：** 即使查询提前结束，ClickHouse 仍要先把整个索引扫完。
* **启动延迟：** 索引分析发生在查询执行开始之前。
* **索引扫描过重：** 某些场景下，扫索引的成本甚至超过处理实际数据。

ClickHouse 25.9 通过**把数据读取与索引检查交织进行**消除了这些缺点。当 ClickHouse 准备读取某个表数据 granule 时，它先检查对应的二级索引项；如果索引表明该 granule 可跳过，就根本不去读它。否则读取并处理该 granule，同时继续扫描后续 granule。

这种并发执行消除了启动延迟，也避免了无用功。对带 `LIMIT` 的查询，只要结果凑齐，ClickHouse 就会停止索引检查和 granule 读取。

**结果：** 在一个 10 亿行、布隆过滤器索引超过 2 GiB 的表上测试，开启流式索引后一条简单的 `LIMIT 1` 查询**快了 4 倍以上**（2.4 秒 vs 10 秒）。

该特性由 [use_skip_indexes_on_data_read](https://clickhouse.com/docs/operations/settings/settings#use_skip_indexes_on_data_read) 设置控制。

**[阅读关于流式二级索引的完整深潜 →](https://clickhouse.com/blog/streaming-secondary-indices)**

## 新的文本索引

### 由 Anton Popov、Elmi Ahmadov、Jimmy Aguilar Mena 贡献

自 2025 年 8 月发布[那篇关于重做全文搜索的博客](https://clickhouse.com/blog/clickhouse-full-text-search)以来，我们又通过大量测试学到了更多。一些我们以为「已完成」的方案，实际上是通往更好设计的垫脚石。我们认为这也是 ClickHouse 的 DNA 的一部分：我们早早分享、严格测试，不断改进，直到确信交付了可能最快的方案。

此前基于 FST 的实现优化了空间，但效率不高：它需要把大块数据加载进内存，也没有围绕 skip index granule 来组织，使查询分析更困难。

新设计让 ClickHouse 的文本索引对**流式**友好，并围绕 skip index granule 组织数据，从而让查询更高效。在 ClickHouse 25.9 中，我们交付这个新的实验性文本索引，提供更高效可靠的全文本搜索。

启用文本索引需要设置：

```sql
SET allow_experimental_full_text_index;
```

我们用 [Hacker News 示例数据集](https://clickhouse.com/docs/getting-started/example-datasets/hacker-news)来探索这个特性。可以这样下载 CSV 文件：

```bash
wget https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz
```

接着在 `text` 列上建一个带文本索引的表：

```sql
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
    TYPE text(tokenizer = 'default')
    GRANULARITY 128
)
ENGINE = MergeTree
ORDER BY time;
```

现在导入数据：

```sql
INSERT INTO hackernews
SELECT *
FROM file('hacknernews.csv.gz', CSVWithNames);
```

看一下表里有多少记录：

```sql
SELECT count()
FROM hackernews;
```

```text
┌──count()─┐
│ 28737557 │ -- 28.74 million
└──────────┘
```

差不多 3000 万条记录可以拿来玩。

现在看看怎么查 `text` 列。[hasToken](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hastoken) 函数在有文本索引时会用它。[searchAll](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#searchall) 和 [searchAny](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#searchany) 只在字段有文本索引时才能工作。

要找出最常提到 OpenAI 的用户，可以这样写：

```sql
select by, count()
FROM hackernews
WHERE hasToken(text, 'OpenAI')
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```text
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

10 rows in set. Elapsed: 0.026 sec.
```

如果在一个没有文本索引的表上跑同样的查询，耗时要多约 10 倍：

```text
10 rows in set. Elapsed: 1.545 sec. Processed 27.81 million rows, 9.47 GB (17.99 million rows/s., 6.13 GB/s.)
Peak memory usage: 172.15 MiB.
```

我们也可以写下面这条查询，找出发帖最多的、同时包含 OpenAI 和 Google 的用户：

```sql
select by, count()
FROM hackernews
WHERE searchAll(text, ['OpenAI', 'Google'])
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```text
┌─by──────────────┬─count()─┐
│ thejash         │      17 │
│ boulos          │       8 │
│ p1esk           │       6 │
│ sillysaurusx    │       5 │
│ colah3          │       5 │
│ nl              │       5 │
│ rvz             │       4 │
│ Voloskaya       │       4 │
│ visarga         │       4 │
│ YeGoblynQueenne │       4 │
└─────────────────┴─────────┘

10 rows in set. Elapsed: 0.012 sec.
```

## 数据湖改进

### 由 Konstantin Vedernikov、Smita Kulkarni 贡献

ClickHouse 25.9 对数据湖提供了更多支持，包括：

* Apache Iceberg 支持 `ALTER UPDATE` 与 `DROP TABLE` 子句
* 新增 `iceberg_metadata_log` 系统表
* Apache Iceberg 数据文件支持 ORC 与 Avro
* Azure 上的 Unity catalog
* 数据湖的分布式 `INSERT SELECT`

## arrayExcept

### 由 Joanna Hulboj 贡献

ClickHouse 25.9 引入 `arrayExcept` 函数，可以求两个数组的差集。示例如下：

```sql
SELECT arrayExcept([1, 2, 3, 4], [1, 3, 5]) AS res;
```

```text
┌─res───┐
│ [2,4] │
└───────┘
```

## 布尔设置

### 由 Thraeka 贡献

ClickHouse 25.9 还允许定义布尔设置时不指定参数。也就是说我们可以让 `DESCRIBE` 输出紧凑化，像这样：

```sql
SET describe_compact_output;
```

不再像 25.9 之前那样必须显式写 `true`：

```sql
SET describe_compact_output = true;
```

要关闭某个设置，仍需把参数写成 `false`。

## S3 的 Storage Class 指定

### 由 Alexander Sapin 贡献

ClickHouse 25.9 允许在使用 S3 表引擎或表函数时指定 [AWS S3 storage class](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)。

例如，如果我们希望 AWS 通过自动把数据迁移到最具成本效益的访问层来优化存储成本，可以使用[智能分层](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)。

```sql
CREATE TABLE test (s String)
ENGINE = S3('s3://mybucket/test.parquet',
            storage_class_name = 'INTELLIGENT_TIERING');

INSERT INTO test VALUES ('Hello');
```

```sql
INSERT INTO FUNCTION s3('s3://mybucket/test.parquet',
            storage_class_name = 'INTELLIGENT_TIERING')
VALUES('test');
```

## 总结

- **全局 join 重排序的前提是统计信息**：25.9 让多表 join 图的顺序可以自动优化，但基数估计来自行数估计或列统计。TPC-H 六表 join 的 1,450 倍差异，本质上是「有没有统计」的差异。上线前请先用 `query_plan_optimize_join_order_limit` 与 `allow_statistics_optimize` 显式打开，并确认 join 键上有统计。
- **列统计目前要手工建**，官方也明确说后续版本才会自动创建。这意味着 25.9 上的这套优化更适合已有统计基础设施的集群，而非开箱即用。
- **二级索引流式读取**解决了「索引先扫完才能开始」的启动开销，对带 `LIMIT` 的查询收益最大（10 亿行 + 2 GiB 布隆过滤器上 4 倍以上）。开关是 `use_skip_indexes_on_data_read`。
- **新文本索引是实验特性**，需要 `allow_experimental_full_text_index`；它放弃了 FST，改为围绕 granule 组织、对流式友好。`hasToken` 会自动用索引，`searchAll` / `searchAny` 则要求字段上已有文本索引。
- **小改动也值得留意**：`arrayExcept` 补上了数组差集；布尔设置可以省略 `= true`（但关闭仍需写 `false`）；S3 可指定 `storage_class_name`，配合智能分层能降低冷数据存储成本。
- 一句话：25.9 的三项核心改进都在做同一件事——不要让一个阶段阻塞另一个阶段。
