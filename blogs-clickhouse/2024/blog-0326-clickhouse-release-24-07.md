# ClickHouse 24.7 版本发布

> 原文标题：ClickHouse Release 24.7
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-07
> 发布日期：2024-08-08
> 原文作者：ClickHouse

---

## 核心要点

- 24.7 共包含 **18 项新功能、12 项性能优化、76 个 bug 修复**。
- 新设置 `read_in_order_use_buffering`（默认开启）在 merge 步骤之前缓冲 data part 的数据，让带高选择性过滤的 `optimize_read_in_order` 查询最高提速 10 倍；100M 行 ClickBench 实测从 0.590 s 降到 0.097 s，代价是峰值内存从 17.82 MiB 涨到 48.37 MiB。
- 并行 hash join 现在会缓存哈希表最终的尺寸（缓存键由右表名和 join 列名组成），后续查询直接按记忆中的尺寸预分配，省掉反复扩容的中间步骤；ClickBench self-join 从 5.112 s 降到 0.517 s，约 10 倍。
- ASOF JOIN 新增 `full_sorting_merge` 算法支持，不再局限于内存受限的 hash / parallel hash；1 亿行 self ASOF JOIN 实测从 11.849 s、6.49 GiB 降到 5.041 s、2.41 GiB。
- 新增窗口函数 `percent_rank`，返回行在窗口分区内的相对排名（即百分位）。
- 元组元素用 `AS` 起别名后会自动变成命名元组：`toTypeName` 会显示字段名，`toJSONString` 输出 JSON 对象而非数组。

## 导读

又是一月一度的版本发布。24.7 的三条主线很清楚：让「已经有序的数据」读得更快（`read_in_order` 缓冲）、让 hash join 少做无用功（哈希表尺寸缓存），以及让 ASOF JOIN 第一次能跑在不吃内存的排序归并算法上。每个特性都附了可复现的 ClickBench 1 亿行实测数据，能直接看出性能与内存的取舍。此外还有 `percent_rank` 窗口函数和自动命名元组两个小改动，后者会改变 `Tuple` 的 JSON 输出形态，升级时值得留意。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.7 包含 **18 项新功能** 🎁 **12 项性能优化** 🛷 **76 个 bug 修复** 🐛

## 新贡献者

一如既往，我们要特别欢迎 24.7 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

_0x01f, AntiTopQuark, Daniel Anugerah, Elena Torró Martínez, Filipp Bakanov, Gosha Letov, Guspan Tanadi, Haydn, Kevin Song, Linh Giang, Maksim Galkin, Max K., Nathan Clevenger, Rodolphe Dugé de Bernonville, Tobias Florek, Yinzuo Jiang, Your Name, Zawa-II, cw5121, gabrielmcg44, gun9nir, jiaosenvip, jwoodhead, max-vostrikov, maxvostrikov, nauu, 忒休斯~Theseus_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/GerQFdJCk7A?si=N19xBo7Q7bUKxUwI" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.7/)。

## 顺序读取的优化

### 由 Anton Popov 贡献

从表中读取数据时，ClickHouse 默认会施加一些优化。其中之一是 [optimize_read_in_order](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by#optimization-of-data-reading)：如果查询的 `ORDER BY` 列构成表主键的前缀，或者在[全排序归并 join](https://clickhouse.com/blog/clickhouse-release-24-07#merge-join-algorithm-for-asof-join) 中一张或两张被 join 表的物理行序与 join key 的排序一致，那么数据可以按磁盘顺序读取，排序操作就能被跳过。这通常对内存占用也有好处：不需要做完整的内存内排序，所需内存更少。此外，当查询带 `LIMIT` 子句时还能[短路](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes#utilize-indexes-for-preventing-resorting-and-enabling-short-circuiting)。

`optimize_read_in_order` 优化虽然避免了数据被重新排序，却降低了读取表数据的并行度。[通常](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)表数据会被切成互不重叠的区间，由 `N` 个线程并行地[流式读取](https://clickhouse.com/docs/en/sql-reference/statements/select#implementation-details)进查询引擎做后续处理（N 由 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#max_threads) 设置控制）。

下图说明了为什么这种做法对 `optimize_read_in_order` 优化不可行：

![Blog-release-24.7.001.png](https://clickhouse.com/uploads/Blog_release_24_7_001_3974ac87bd.png)

上图勾勒了某张表的几个 data part，这些 part 在磁盘上的行先按 `CounterID` 列排序（每个 part 内部）。图中展示了[查询管道](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)（物理执行计划）执行一条 `ORDER BY` 与表的物理磁盘行序一致的查询。因此不需要重新排序数据，而是把各 data part 中已经（局部）有序的行，通过在 part 内部与 part 之间做交错的线性扫描来归并。这意味着数据不是并发流式读取，而是串行读取。

ClickHouse 24.7 引入了在 merge 步骤之前缓冲表 part 数据的能力，由设置 `read_in_order_use_buffering` 控制（默认开启）。它提高了内存用量，但也提高了查询执行的并行度——因为数据可以在被归并进最终结果之前，先并发地流入缓冲区：

![Blog-release-24.7.002.png](https://clickhouse.com/uploads/Blog_release_24_7_002_bd68cd8d6e.png)

如果查询使用了高选择性的过滤条件（这会大幅减少被流式和缓冲的数据量），该特性可以把应用了 `optimize_read_in_order` 优化的查询性能提升最多 10 倍。

> 💡 **译注**：`optimize_read_in_order` 之所以没法并行，是因为它承诺的是「全局有序输出」，而多个线程各自读到一段区间，无法保证交错合并后仍保持顺序，于是只能退化成单线程串行归并。缓冲把「读」和「归并」两个阶段解耦：多个线程先把各自区间灌进缓冲区，归并阶段再从缓冲区里按序取——并行度回来了，代价是缓冲区占内存。这也解释了为什么收益与「过滤后剩多少数据」强相关：高选择性过滤意味着真正需要缓冲的行很少，于是几乎白赚并行度；而全表扫描时缓冲区会膨胀，就不划算了。

我们来看实际效果。[Anonymized Web Analytics Data 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica)包含 1 亿条匿名页面点击记录，[ClickBench](https://github.com/ClickHouse/ClickBench/tree/main?tab=readme-ov-file#clickbench-a-benchmark-for-analytical-databases) 也使用这份数据集，我们可以用[提供的 DDL 语句](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse/create.sql)创建表。

注意该表的主键如下：

```
PRIMARY KEY (CounterID, EventDate, UserID, EventTime, WatchID)
```

接下来插入数据：

```
INSERT INTO hits SELECT * FROM s3('s3://clickhouse-public-datasets/hits_compatible/hits.parquet');
```

我们把这份数据集加载到运行在 AWS c6a.8xlarge 实例上的 ClickHouse 里。

先写一条不使用新缓冲方式的查询（注意我们禁用了文件系统缓存，以便更好地对比本次与下次查询的运行）：

```
SELECT
    CounterID,
    UserID
FROM hits_100m_obfuscated
WHERE RegionID = 2
ORDER BY CounterID ASC
FORMAT `Null`
SETTINGS enable_filesystem_cache = 0,
         read_in_order_use_buffering = 0

0 rows in set. Elapsed: 0.590 sec. Processed 100.00 million rows, 1.58 GB (169.48 million rows/s., 2.67 GB/s.)
Peak memory usage: 17.82 MiB.
```

这条查询耗时约 0.6 秒，使用 18 MB 内存。现在开启缓冲：

```
SELECT
    CounterID,
    UserID
FROM hits_100m_obfuscated
WHERE RegionID = 2
ORDER BY CounterID ASC
FORMAT `Null`
SETTINGS enable_filesystem_cache = 0,
         read_in_order_use_buffering = 1


0 rows in set. Elapsed: 0.097 sec. Processed 100.00 million rows, 1.58 GB (1.04 billion rows/s., 16.35 GB/s.)
Peak memory usage: 48.37 MiB.
```

查询时间降到 0.1 秒以内，内存用量为 48 MB。也就是说，缓冲特性让这条查询快了 5 倍，代价是 3 倍内存。

## 更快的并行 Hash Join

### 由 Nikita Taranov 贡献

每个 ClickHouse 版本都会带来 JOIN 方面的改进。

在这个版本里，我们改进了并行 hash join 算法的[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)分配方式。

回顾一下：[并行 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join) 是 hash join 的一个变体，它把输入数据切分，并发地构建多个哈希表，以更高的内存开销换取 build 阶段的加速。

[默认的 hash join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#hash-join) 算法比并行 hash join 算法[需要更少](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#summary)的内存，因为它只用一张哈希表来[填充](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description) JOIN 右侧表的数据。为此，右侧表的数据可以被切分并由[多个线程并行读取](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#description)，但只能由单个线程把这些数据填入哈希表，因为哈希表在插入时不是[线程安全](https://en.wikipedia.org/wiki/Thread_safety)的。如果右侧表很大，这就可能成为 JOIN 运行时的瓶颈。

下图展示了并行 hash join 算法如何绕过这个瓶颈：

![Blog-release-24.7.003.png](https://clickhouse.com/uploads/Blog_release_24_7_003_05208133bc.png)

在算法的 ① build 阶段，右侧表的数据被切分，并由 `N` 个流并行流式读取（N 由 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#max_threads) 设置控制），以并行填充 `N` 张哈希表。每个流的行通过对每行的 join key 施加哈希函数，被路由到 `N` 张哈希表中的某一张。用于把行分到哈希表的哈希函数，与哈希表内部使用的哈希函数不同。

在算法的 ② probe 阶段，左侧表的数据被切分，同样由 `N` 个流并行流式读取（`N` 仍由 `max_threads` 设置控制）。对每行的 join key 施加与步骤 ① 相同的「桶哈希函数」以确定对应的哈希表，然后通过在对应哈希表中查找来完成 join。

为避免浪费内存，哈希表会以有限的初始尺寸预分配。如果某张表写满了，就分配一张更大的新哈希表，把旧表的数据拷过去，再释放旧表。新哈希表的更大尺寸总是通过乘以一个内部倍数从上一张表的尺寸得到。

在 ClickHouse 24.7 中，并行 hash join 结束时，哈希表的最终尺寸会被收集并缓存（以 JOIN 右表名和所用 join 列名作为查找键的输入）。在此后的查询执行中，哈希表会基于上次查询运行记住的尺寸预分配。这省掉了多余的中间扩容步骤，从而节省时间。下图可视化了这一过程：

![Blog-release-24.7.004.png](https://clickhouse.com/uploads/Blog_release_24_7_004_7584bddc83.png)

用一个具体例子来演示。

我们使用 [ClickBench](https://github.com/ClickHouse/ClickBench/tree/main?tab=readme-ov-file#clickbench-a-benchmark-for-analytical-databases) 表，它包含 1 亿条匿名页面点击记录。

首先运行[提供的 DDL 语句](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse/create.sql)建表，然后插入数据：

```
INSERT INTO hits SELECT * FROM s3('s3://clickhouse-public-datasets/hits_compatible/hits.parquet');
```

数据加载完成后，表里应有约 1 亿行：

```
SELECT count()
FROM hits;

   ┌──count()─┐
1. │ 99997497 │ -- 100.00 million
   └──────────┘
```

我们运行一条做 self-join 的 JOIN 查询。注意这条 JOIN 默认使用 [hash join 算法](https://clickhouse.com/docs/en/operations/settings/settings#join_algorithm)：

```
SELECT count()
FROM hits AS t1
INNER JOIN hits AS t2 ON t1.ClientIP = t2.RemoteIP
WHERE t1.ClientIP != 0;

   ┌─count()─┐
1. │ 3395861 │ -- 3.40 million
   └─────────┘

1 row in set. Elapsed: 5.112 sec. Processed 199.99 million rows, 799.98 MB (39.12 million rows/s., 156.49 MB/s.)
Peak memory usage: 3.25 GiB.
```

现在用并行 hash join 算法运行同一条 JOIN：

```
SELECT count()
FROM hits AS t1
INNER JOIN hits AS t2 ON t1.ClientIP = t2.RemoteIP
WHERE t1.ClientIP != 0
SETTINGS join_algorithm = 'parallel_hash';

   ┌─count()─┐
1. │ 3395861 │ -- 3.40 million
   └─────────┘

1 row in set. Elapsed: 0.517 sec. Processed 199.99 million rows, 799.98 MB (387.03 million rows/s., 1.55 GB/s.)
Peak memory usage: 3.44 GiB.
```

可以看到，同样硬件上这条查询快了 10 倍。

如果我们在 ClickHouse 进程启动后第一次运行该查询，使用并行 hash join 算法并开启 trace 级日志，就能看到 ClickHouse 正在收集并缓存哈希表尺寸统计的日志：

```
SELECT count()
FROM hits AS t1
INNER JOIN hits AS t2 ON t1.ClientIP = t2.RemoteIP
WHERE t1.ClientIP != 0
SETTINGS
  join_algorithm = 'parallel_hash',
  send_logs_level = 'trace';

...
<Trace> HashTablesStatistics: Statistics updated for key=18113390195926062714: new sum_of_sizes=9594872, median_size=149909
...
```

当我们重新运行该查询（期间不重启 ClickHouse 进程）并开启 trace 级日志时，可以观察到 ClickHouse 在预分配之前读取了缓存的哈希表统计：

```
SELECT count()
FROM hits AS t1
INNER JOIN hits AS t2 ON t1.ClientIP = t2.RemoteIP
WHERE t1.ClientIP != 0
SETTINGS
  join_algorithm = 'parallel_hash',
  send_logs_level = 'trace';

...
<Trace> HashTablesStatistics: An entry for key=18113390195926062714 found in cache: sum_of_sizes=9594872, median_size=149909
...
```

## ASOF JOIN 的 Merge Join 算法

### 由 Vladimir Cherkasov 贡献

ClickHouse 是第一个引入 [ASOF JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#asof-join) 的 SQL DBMS，时间是 2019 年 4 月。

回顾一下：ASOF JOIN 提供非精确匹配能力。如果左侧表的某一行在右侧表中找不到精确匹配，则用右侧表中最接近的匹配行代替。

这对时序分析特别有用，可以大幅降低查询复杂度。

另外，当 [ClickHouse 被用作机器学习的特征存储](https://clickhouse.com/blog/modeling-machine-learning-data-in-clickhouse)时，ASOF JOIN 也很方便。它可以[轻松地组合特征](https://clickhouse.com/blog/modeling-machine-learning-data-in-clickhouse#joining-and-aligning-features)，产出特征向量集合。

在此之前，ASOF JOIN 只支持受内存约束的 [hash](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#hash-join) 与 [parallel hash](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part2#parallel-hash-join) join 算法。

从 ClickHouse 24.7 起，ASOF JOIN 也可以使用不受内存约束的[全排序归并](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3#full-sorting-merge-join) join 算法。回顾一下该算法的 join 策略：它要求先把被 join 的数据按 join key 排序，之后才能通过对两张表的行块做交错的线性扫描与归并来识别 join 匹配：

![Blog-release-24.7.005.png](https://clickhouse.com/uploads/Blog_release_24_7_005_ab9826afde.png)

全排序归并 join 可以利用一张或两张表的物理行序，从而跳过排序（还能受益于[上面介绍的顺序读取新优化](https://clickhouse.com/blog/clickhouse-release-24-07#optimizations-for-reading-in-order)）。这种情况下，join 性能可以与 hash join 算法竞争，同时通常需要显著更少的内存。反之，全排序归并 join 需要先对表的行做完整排序才能识别 join 匹配。排序可以在内存中进行，且内存用量通常[与](https://clickhouse.com/blog/clickhouse-fully-supports-joins-full-sort-partial-merge-part3#description)被 join 表的大小无关。

> 💡 **译注**：hash 系 join 必须把右表整个装进内存里建哈希表，所以内存随右表线性增长；排序归并则只在排序阶段占用一个受 `max_bytes_before_external_sort` 之类参数限制的缓冲，超额就落盘，因此「内存与表大小无关」。代价是必须有序——如果表本身按 join key 有序（例如 `MergeTree` 的 `ORDER BY` 正好覆盖 join key），排序可以直接省掉，这时排序归并几乎稳赢；否则要付一次全量排序的时间。

看一个具体例子。

假设我们在 `hits` 表里跟踪互联网用户的网站点击事件，在 `sessions` 表里跟踪用户会话。那么可以用 ASOF JOIN 简洁地写出「找出每个会话的第一个用户点击事件」的查询：

```
SELECT ...
FROM hits h ASOF JOIN sessions s
ON h.UserID = s.UserID AND h.EventTime > s.StartTime;
```

我们用 `hits` 表来模拟 `sessions` 表，把上面的查询改写成 self ASOF JOIN：

```
SELECT ...
FROM hits t1 ASOF JOIN hits t2
ON t1.UserID = t2.UserID AND t1.EventTime < t2.EventTime;
```

为运行这条查询，我们用 [ClickBench](https://github.com/ClickHouse/ClickBench/tree/main?tab=readme-ov-file#clickbench-a-benchmark-for-analytical-databases) 提供的 [DDL 语句](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse/create.sql)创建 `hits` 表。

接着插入数据（1 亿行）：

```
INSERT INTO hits SELECT * FROM s3('s3://clickhouse-public-datasets/hits_compatible/hits.parquet');
```

现在可以运行上面的 ASOF join 查询了，先用默认的 hash join 算法：

```
SELECT count()
FROM hits t1 ASOF JOIN hits t2
ON t1.UserID = t2.UserID AND t1.EventTime < t2.EventTime;

   ┌──count()─┐
1. │ 81878322 │ -- 81.88 million
   └──────────┘

1 row in set. Elapsed: 11.849 sec. Processed 199.99 million rows, 2.40 GB (16.88 million rows/s., 202.55 MB/s.)
Peak memory usage: 6.49 GiB.
```

改用 `full sorting merge join` 算法运行同一条查询：

```
SELECT count()
FROM hits t1 ASOF JOIN hits t2
ON t1.UserID = t2.UserID AND t1.EventTime < t2.EventTime
SETTINGS
    join_algorithm = 'full_sorting_merge';

   ┌──count()─┐
1. │ 81878322 │ -- 81.88 million
   └──────────┘

1 row in set. Elapsed: 5.041 sec. Processed 199.99 million rows, 2.40 GB (39.68 million rows/s., 476.11 MB/s.)
Peak memory usage: 2.41 GiB.
```

可以看到，就我们的特定数据集而言，用 `full sorting merge join` 算法实现的 ASOF join 比 `hash join` 算法快两倍多，峰值主内存消耗也少两倍多。不过这不是普遍规律，最好用你自己的数据集实测。

## percent_rank

### 由 lgbo-ustc 贡献

`percent_rank` 返回行在窗口分区内的相对排名（即百分位）。

我们借助一份合成的足球球员工资数据集看看它怎么工作。先创建 `salaries` 表：

```
CREATE TABLE salaries
ORDER BY team AS
SELECT *
FROM url(
'https://raw.githubusercontent.com/ClickHouse/examples/main/LearnClickHouseWithMark/WindowFunctions-Ranking/data/salaries.csv'
)
SETTINGS schema_inference_make_columns_nullable=0;
```

然后可以计算这些工资的 `rank` 和 `percent_rank`：

```
SELECT
    team, player, weeklySalary AS salary, position AS pos,
    rank() OVER (ORDER BY salary DESC) AS rank,
    round(percent_rank() OVER (ORDER BY salary DESC), 6) AS percentRank
FROM salaries
ORDER BY salary DESC
LIMIT 10
```

```text
┌─team─────────────────────────┬─player──────────┬─salary─┬─pos─┬─rank─┬─percentRank─┐
│ North Pamela Trojans         │ Robert Griffin  │ 399999 │ GK  │    1 │           0 │
│ Jimmyville Legionnaires      │ Nathan Thompson │ 399998 │ D   │    2 │    0.000004 │
│ Stephaniemouth Trojans       │ Benjamin Cline  │ 399998 │ D   │    2 │    0.000004 │
│ Maryhaven Generals           │ Scott Chavez    │ 399998 │ M   │    2 │    0.000004 │
│ Michaelborough Rogues        │ Dan Conner      │ 399998 │ M   │    2 │    0.000004 │
│ Nobleview Sages              │ William Rubio   │ 399997 │ M   │    6 │     0.00002 │
│ North Christinaview Archers  │ Robert Cook     │ 399991 │ M   │    7 │    0.000024 │
│ North Krystal Knights-Errant │ Juan Bird       │ 399986 │ GK  │    8 │    0.000028 │
│ Claireberg Vikings           │ Benjamin Taylor │ 399985 │ M   │    9 │    0.000032 │
│ Andreaberg Necromancers      │ John Lewis      │ 399985 │ D   │    9 │    0.000032 │
└──────────────────────────────┴─────────────────┴────────┴─────┴──────┴─────────────┘
```

## 自动命名元组

### 由 Amos Bird 贡献

如果你为元组元素指定了别名（用 `AS`），就会创建命名元组。看看在 24.6 里它以前是怎么工作的：

```
docker run --rm clickhouse/clickhouse-server:24.6 \
  clickhouse-local \
  --query \
  "SELECT ('Hello' AS a, 123 AS b) AS x,
          toTypeName(x) AS type,
          toJSONString(x) AS json
   FORMAT Vertical"
```

```
Row 1:
──────
x:    ('Hello',123)
type: Tuple(String, UInt8)
json: ["Hello",123]

```

再看 24.7：

```
docker run --rm clickhouse/clickhouse-server:24.7 \
  clickhouse-local \
  --query \
  "SELECT ('Hello' AS a, 123 AS b) AS x,
          toTypeName(x) AS type,
          toJSONString(x) AS json
   FORMAT Vertical"
```

```
Row 1:
──────
x:    ('Hello',123)
type: Tuple(
    a String,
    b UInt8)
json: {"a":"Hello","b":123}
```

> 💡 **译注**：命名元组让 `Tuple` 从「位置容器」变成「带字段名的结构体」，于是 `x.a` 可以按名取字段，`toJSONString` 也能输出成对象而不是数组。这是一个行为变更：如果下游依赖 `["Hello",123]` 这种数组形态（例如按位置解析 JSON 的管道），升级到 24.7 后输出会变成 `{"a":"Hello","b":123}`，需要检查消费端。想保持数组形态，可以显式去掉别名或改用 `tuple()` 构造。

---

## 总结

- **顺序读取的瓶颈是并行度，不是排序**：`read_in_order_use_buffering` 把「流式读取」和「归并」解耦，高选择性过滤场景最高 10 倍提速；全表扫描时缓冲区会膨胀，别期待同样的收益。
- **哈希表尺寸缓存只在同一条查询反复跑时生效**，缓存键是「右表名 + join 列名」，进程重启即失效；版本里那个 10 倍提升主要来自 `parallel_hash` 本身，缓存省的是后续运行的扩容开销。
- **ASOF JOIN 现在可以不进内存**：`full_sorting_merge` 在 1 亿行 self ASOF JOIN 上快 2 倍、内存少 2.6 倍，但前提是数据能高效排序；如果 join key 与表排序键不一致，全量排序的成本可能吃掉收益，官方也明确说这不是普遍规律。
- **`percent_rank` 与 `rank` 的差异在分母**：`rank` 给出整数名次，`percent_rank` 归一化到 `[0,1]`，适合做跨分区的相对比较。
- **自动命名元组是隐性行为变更**：`Tuple` 的 `toTypeName` 显示与 `toJSONString` 输出形态都会变化，升级前要检查依赖元组 JSON 数组形态的下游管道。
- 24.7 是常规版本而非 LTS，功能可放心试用但不宜作为长期支持基线——需要 LTS 的话看 24.8。
