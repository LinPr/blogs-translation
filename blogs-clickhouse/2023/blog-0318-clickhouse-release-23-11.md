# ClickHouse 23.11 版本发布

> 原文标题：ClickHouse Release 23.11
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-11
> 发布日期：2023-12-21

---

## 核心要点

- 23.11 共包含 **25 个新特性、24 项性能优化、70 个缺陷修复**，同时把二进制体积压到史上最小。
- **S3Queue 表引擎**结束实验期、转为生产可用：文件落进桶后 ClickHouse 自动消费并写入目标表，不写额外代码就能搭出增量管道。
- 新增实验特性**列统计（Column Statistics）**，以 t-digest 形式存放在 part 内的单个 `statistics_<列名>.stat` 文件；配合多级 PREWHERE 后，示例查询扫描量从 **240 MB** 降到 **80 MB**。
- **窗口函数可以按 partition 并行执行**：NOAA 十亿行数据上的移动平均查询从 8.8 秒降到 7.57 秒。
- 同版本还带来任意类型之间的 `concat`、`fileCluster` 函数、Keeper 改进、`system.numbers` 上的索引、S3 请求激进重试等改进。

## 导读

这是一篇月度版本发布说明，回答的是「23.11 里有什么值得升级的东西」。文章没有罗列完整 changelog，而是挑出 S3Queue 转正、列统计、窗口函数并行三件大事做展开，每件都配了可复现的 SQL 和实测数字。读完之后你能判断哪些特性可以立刻上手、哪些还需要打开实验开关，也能理解多级 PREWHERE 的过滤顺序为什么会直接决定扫描量。

---

23.11 里藏了一大堆好东西，我们非常兴奋地要和你分享。

## 版本概要

**25 个新特性、24 项性能优化、70 个缺陷修复。**

下面只列出一小部分重点特性……但这个版本还覆盖了：任意类型之间的 `concat`、`fileCluster` 函数、Keeper 改进、表的异步加载、`system.numbers` 上的索引、并发控制机制、对 S3 请求的激进重试，以及有史以来最小的二进制体积！还有……更多[内容](https://clickhouse.com/docs/en/whats-new/changelog#-clickhouse-release-2311-2023-12-06)。

如果你想先看看本月将要送出的几份特别「礼物」，欢迎参加 12 月 28 日举行的[十二月社区电话会](https://clickhouse.com/company/events/v23-12-community-release-call)。

[YouTube 视频：23.11 发布概览](https://www.youtube.com/watch?v=1HJdjOH4Eis)

## 新贡献者

一如既往，我们特别欢迎 23.11 中所有的新贡献者！ClickHouse 的流行在很大程度上要归功于社区的努力。看着这个社区不断成长，总让人心怀敬意。

如果你在这份名单里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

> Andrej Hoos, Arvind Pj, Chuan-Zheng Lee, James Seymour, Kevin Mingtarja, Oleg V. Kozlyuk, Philip Hallstrom, Sergey Kviatkevich, Shri Bodas, abakhmetev, edef, joelynch, johnnymatthews, konruvikt, melvynator, pppeace, rondo_1895, ruslandoga, slu, takakawa, tomtana, xleoken, 袁焊忠

## S3Queue 已可用于生产

### 由 Sergei Katkovskiy 与 Kseniia Sumarokova 贡献

在 23.8 里我们宣布了 [S3Queue 表引擎的实验性发布](https://clickhouse.com/blog/clickhouse-release-23-08#streaming-consumption-from-s3-sergei-katkovskiy-kseniia-sumarokova)，目标是把从 S3 的增量加载大幅简化。这个新表引擎允许以流式方式消费 S3 上的数据：文件被加入桶之后，ClickHouse 会自动处理这些文件并把它们插入指定的表。有了这个能力，用户不写任何额外代码就能搭起简单的增量管道。

现在我们很高兴地宣布，这个特性自实验版发布以来已被显著改进，**目前已经可用于生产**！为了庆祝，我们的 [YouTube 红人 Mark](https://www.youtube.com/playlist?list=PL0Z2YDlm0b3gcY5R_MUo4fT5bPqUQ66ep) 录了一段视频：

[YouTube 视频：S3Queue 演示](https://www.youtube.com/watch?v=lnbWFjfZxZ4)

### PREWHERE 的列统计

#### 由 Han Fei 贡献

[列统计](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#column-statistics)是一个新的实验特性，能让 ClickHouse 做更好的查询优化。开启后，ClickHouse 会为 MergeTree 系列引擎的表中的列创建（并自动更新）统计信息。这些统计信息存放在表 part 内部一个很小的 `statistics_(column_name).stat` 文件里，该文件是通用容器，为每一个启用了统计的列保存不同类型的统计结果，从而保证访问列统计的开销很低。截至目前，唯一支持的列统计类型是 [t-digest](https://github.com/tdunning/t-digest)。不过更多的类型[已在计划中](https://github.com/ClickHouse/ClickHouse/issues/55065)。

列统计能带来更好优化的第一个例子，是多级 `PREWHERE` 过滤中的列处理顺序。我们用一张图来勾勒：

![column_stats.png](https://clickhouse.com/uploads/column_stats_7a0d061d29.png)

图中左上角的查询里，`WHERE` 子句由多个用 `AND` 连接的过滤条件组成。ClickHouse 有一项优化，会试图用尽可能少的数据扫描来评估这些过滤条件。这项优化叫[多级 PREWHERE](https://clickhouse.com/blog/clickhouse-release-23-02#multi-stage-prewhere--alexander-gololobov)，它的思路是按顺序读取过滤列，也就是一次读一列，每次迭代只检查那些至少包含一行「活过」（即匹配）上一轮过滤的 block。每评估一个过滤条件，需要处理的 block 数量单调递减。

不出所料，这项优化在「产生存活 block 最少的那个过滤条件最先执行」时效果最好——此时 ClickHouse 只需扫描少数几个 block 就能评估剩下的过滤条件。当然，事先不可能知道每个过滤条件会留下多少含匹配行的 block，所以 ClickHouse 只能靠猜测来决定过滤条件的最优执行顺序。有了列统计，ClickHouse 能更精确地估算匹配行数／存活 block 数，因此多级 PREWHERE 这项优化会变得更有效。

在这个例子里，ClickHouse 利用列统计自动判断出 `c2` 列上的过滤条件选择性最高，也就是能砍掉最多 block。于是处理从 `c2` 开始：`c2` 列的所有 block 都会被扫描，并对每一行评估过滤谓词。接下来对 `c3` 列做过滤评估，但只针对那些在 `c2` 对应 block 中至少有一行匹配 `c2` 过滤条件的 block。由于 `c1` 列上的过滤条件选择性最低，这一列的 block 放在最后处理；同样地，只扫描那些在 `c2` 与 `c3` 的对应 block 中都存在谓词匹配的 block（并对每行评估过滤谓词）。对于查询执行还需要扫描和处理的其余所有列，ClickHouse 只需要从磁盘扫描那些所有对应 PREWHERE 列都存在谓词匹配的 block。

我们用一个具体例子来演示。

先建一张示例表并插入 1000 万行：

```sql
CREATE OR REPLACE TABLE example
(
    `a` Float64,
    `b` Int64,
    `c` Decimal64(4),
    `pk` String
)
ENGINE = MergeTree
ORDER BY pk;

INSERT INTO example SELECT
    number,
    number,
    number,
    generateUUIDv4()
FROM system.numbers
LIMIT 10_000_000
```

接下来执行一个 `WHERE` 子句里带多个 `AND` 连接过滤条件的查询。注意这里我们先关掉 `PREWHERE` 优化：

```sql
SELECT count()
FROM example
WHERE b < 10 AND a < 10 AND c < 10
SETTINGS optimize_move_to_prewhere = 0

┌─count()─┐
│      10 │
└─────────┘

1 row in set. Elapsed: 0.057 sec. Processed 10.00 million rows, 240.00 MB (176.00 million rows/s., 4.22 GB/s.)
Peak memory usage: 162.42 KiB.
```

可以看到，这个查询处理了 **240 MB** 的列数据。

现在打开（多级）PREWHERE，跑同一个查询：

```sql
SELECT count()
FROM example
WHERE b < 10 AND a < 10 AND c < 10

┌─count()─┐
│      10 │
└─────────┘

1 row in set. Elapsed: 0.032 sec. Processed 10.00 million rows, 160.42 MB (308.66 million rows/s., 4.95 GB/s.)
Peak memory usage: 171.74 KiB.
```

这一次处理了 **160 MB** 列数据。

接着我们[启用](https://clickhouse.com/docs/en/sql-reference/statements/alter/statistic)列统计特性，并为表中的三个列启用并物化基于 t-digest 的统计信息：

```sql
SET allow_experimental_statistic = 1;
ALTER TABLE example ADD STATISTIC a, b, c TYPE tdigest;
ALTER TABLE example MATERIALIZE STATISTIC a, b, c TYPE tdigest;
```

再打开列统计优化，跑一遍示例查询：

```sql
SELECT count()
FROM example
WHERE b < 10 AND a < 10 AND c < 10
SETTINGS allow_statistic_optimize = 1

┌─count()─┐
│      10 │
└─────────┘

1 row in set. Elapsed: 0.012 sec. Processed 10.00 million rows, 80.85 MB (848.47 million rows/s., 6.86 GB/s.)
Peak memory usage: 160.25 KiB.
```

查询处理了 **80 MB** 列数据。

但这只是开始。列统计之后还会被用于其它有影响力的优化，比如 join 重排序，或者把「低基数」数据类型变成一个自动决策。

敬请期待！

> 💡 **译注**：列统计之所以能压住扫描量，关键在于多级 PREWHERE 的第一步是「猜」——优化器必须先排出过滤条件的执行顺序，而顺序的好坏完全取决于它对「这个条件能砍掉多少 block」的估计。没有统计信息时，ClickHouse 只能用启发式规则去猜；有了 t-digest 这类分位数摘要，它就能用很小的读取代价换到相当准的选择性估计，于是把最狠的过滤条件排到第一位，后面的条件自然只在极少数 block 上评估。收益不来自「读得更快」，而来自「读得更少」。

## 并行窗口函数

### 由 Dmitriy Novik 贡献

凡是用 SQL 认真做过数据分析的人，都会认可窗口函数的价值。窗口函数自 21.5 起就在 ClickHouse 中可用。PostgreSQL 的文档对这项 SQL 能力做了很好的总结：

> 窗口函数是对与当前行有某种关联的一组表行执行计算。这可以和聚合函数做的事情类比。但与普通聚合函数不同，窗口函数的使用不会把行合并成单个输出行——行保留各自的独立身份。窗口函数能访问的也不只是查询结果中的当前行。

虽然窗口函数可以解决相当复杂的问题，但大多数用户遇到它的场景是简单运算，比如移动平均（需要考虑多行）或累计求和。这类查询经常被可视化在 Grafana 等流行工具里，所以每当它们的性能有可观的提升，我们都很乐意宣布。在 23.11 中，ClickHouse 在窗口函数的实现上迈出了一大步：**确保其执行可以并行化**。

这种并行化利用了窗口函数自带的「分桶」能力：分区（partitioning）。当用户指定窗口函数按某列分区时，实际上就为每个分区创建了一个独立的逻辑窗口——如果该列有 N 个不同取值，就需要创建 N 个窗口。在 23.11 中，这些分区可以被有效地并行构建和求值。

举个例子，考虑下面这个使用 NOAA 气象数据集的查询。

```sql
CREATE TABLE noaa
(
	`station_id` LowCardinality(String),
	`date` Date32,
	`tempAvg` Int32 COMMENT 'Average temperature (tenths of a degrees C)',
	`tempMax` Int32 COMMENT 'Maximum temperature (tenths of degrees C)',
	`tempMin` Int32 COMMENT 'Minimum temperature (tenths of degrees C)',
	`precipitation` UInt32 COMMENT 'Precipitation (tenths of mm)',
	`snowfall` UInt32 COMMENT 'Snowfall (mm)',
	`snowDepth` UInt32 COMMENT 'Snow depth (mm)',
	`percentDailySun` UInt8 COMMENT 'Daily percent of possible sunshine (percent)',
	`averageWindSpeed` UInt32 COMMENT 'Average daily wind speed (tenths of meters per second)',
	`maxWindSpeed` UInt32 COMMENT 'Peak gust wind speed (tenths of meters per second)',
	`weatherType` Enum8('Normal' = 0, 'Fog' = 1, 'Heavy Fog' = 2, 'Thunder' = 3, 'Small Hail' = 4, 'Hail' = 5, 'Glaze' = 6, 'Dust/Ash' = 7, 'Smoke/Haze' = 8, 'Blowing/Drifting Snow' = 9, 'Tornado' = 10, 'High Winds' = 11, 'Blowing Spray' = 12, 'Mist' = 13, 'Drizzle' = 14, 'Freezing Drizzle' = 15, 'Rain' = 16, 'Freezing Rain' = 17, 'Snow' = 18, 'Unknown Precipitation' = 19, 'Ground Fog' = 21, 'Freezing Fog' = 22),
	`location` Point,
	`elevation` Float32,
	`name` LowCardinality(String),
	`country` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (country, date)


INSERT INTO noaa SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/noaa/noaa_with_country.parquet')
```

这里可以用一个简单的窗口函数，按国家和日期计算温度的移动平均。这要求我们**按 country 分区**（数据集中共有 214 个国家）并按日期排序。计算移动平均时考虑最近 5 个数据点。

```sql
SELECT
	country,
	day,
	max(tempAvg) AS temperature,
	avg(temperature) OVER (PARTITION BY country ORDER BY day ASC ROWS BETWEEN 5 PRECEDING AND CURRENT ROW) AS moving_avg_temp
FROM noaa
WHERE country != ''
GROUP BY
	country,
	date AS day
ORDER BY
	country ASC,
	day ASC
```

这个简单函数的意图，用一张可视化图来解释最清楚。

![window_function.png](https://clickhouse.com/uploads/window_function_be19f348ad.png)

在 23.11 之前，ClickHouse 基本上已经并行执行了这个函数——唯一显著的例外就是窗口函数本身。当查询不被其它因素（比如 I/O）限制时，这可能成为性能瓶颈。

在 23.10 上，一台 12 核、96GiB 内存的机器上，这个查询在全量 10 亿行上跑大约需要 8.8 秒。

```sql
SELECT
	country,
	day,
	max(tempAvg) AS avg_temp,
	avg(avg_temp) OVER (PARTITION BY country ORDER BY day ASC ROWS BETWEEN 5 PRECEDING AND CURRENT ROW) AS moving_avg_temp
FROM noaa
WHERE country != ''
GROUP BY
	country,
	date AS day
ORDER BY
	country ASC,
	day ASC
LIMIT 10

┌─country─────┬────────day─┬─avg_temp─┬─────moving_avg_temp─┐
│ Afghanistan │ 1900-01-01 │  	-81   │             	-81 │
│ Afghanistan │ 1900-01-02 │ 	-145  │            	   -113 │
│ Afghanistan │ 1900-01-03 │ 	-139  │ -121.66666666666667 │
│ Afghanistan │ 1900-01-04 │ 	-107  │            	   -118 │
│ Afghanistan │ 1900-01-05 │  	-44   │          	 -103.2 │
│ Afghanistan │ 1900-01-06 │     0    │             	-86 │
│ Afghanistan │ 1900-01-07 │  	-71   │  -84.33333333333333 │
│ Afghanistan │ 1900-01-08 │  	-85   │  -74.33333333333333 │
│ Afghanistan │ 1900-01-09 │ 	-114  │  -70.16666666666667 │
│ Afghanistan │ 1900-01-10 │  	-71   │  -64.16666666666667 │
└─────────────┴────────────┴──────────┴─────────────────────┘

10 rows in set. Elapsed: 8.515 sec. Processed 1.05 billion rows, 7.02 GB (123.61 million rows/s., 824.61 MB/s.)
Peak memory usage: 1.13 GiB.
```

从 23.11 起，性能通过并行执行每个分区而提升。同样，用一张示意图来说明最清楚。

![parallell_window_function.png](https://clickhouse.com/uploads/parallell_window_function_f30bcbefd5.png)

你实际的收益取决于多个因素——尤其是有没有足够多的分区、每个分区是否有足够的工作量，让并行化带来显著改善；同时也要假设查询没有被其它因素限制。在下面这个例子里，我们什么都不用做就获得了超过 10% 的提升！

```sql
SELECT
	country,
	day,
	max(tempAvg) AS avg_temp,
	avg(avg_temp) OVER (PARTITION BY country ORDER BY day ASC ROWS BETWEEN 5 PRECEDING AND CURRENT ROW) AS moving_avg_temp
FROM noaa
WHERE country != ''
GROUP BY
	country,
	date AS day
ORDER BY
	country ASC,
	day ASC
LIMIT 10

┌─country─────┬────────day─┬─avg_temp─┬─────moving_avg_temp─┐
│ Afghanistan │ 1900-01-01 │  	-81   │             	-81 │
│ Afghanistan │ 1900-01-02 │ 	-145  │            	   -113 │
│ Afghanistan │ 1900-01-03 │ 	-139  │ -121.66666666666667 │
│ Afghanistan │ 1900-01-04 │ 	-107  │            	   -118 │
│ Afghanistan │ 1900-01-05 │  	-44   │          	 -103.2 │
│ Afghanistan │ 1900-01-06 │     0    │             	-86 │
│ Afghanistan │ 1900-01-07 │  	-71   │  -84.33333333333333 │
│ Afghanistan │ 1900-01-08 │  	-85   │  -74.33333333333333 │
│ Afghanistan │ 1900-01-09 │ 	-114  │  -70.16666666666667 │
│ Afghanistan │ 1900-01-10 │  	-71   │  -64.16666666666667 │
└─────────────┴────────────┴──────────┴─────────────────────┘

10 rows in set. Elapsed: 7.571 sec. Processed 1.05 billion rows, 7.02 GB (139.03 million rows/s., 927.47 MB/s.)
Peak memory usage: 1.13 GiB.
```

## 总结

- **23.11 的三大看点**是 S3Queue 转正、列统计（实验）、窗口函数按 partition 并行；三者分别对应「少写管道代码」「少扫数据」「少等计算」。
- **列统计是选择性估计的基础设施**，不是单一的查询加速开关：t-digest 只是第一种统计类型，后续还会服务 join 重排序、低基数列的自动判定。它需要 `allow_experimental_statistic` 与 `allow_statistic_optimize` 两个开关，并且要 `MATERIALIZE` 才有数据。
- **多级 PREWHERE 的收益取决于过滤条件顺序**，示例里扫描量 240 MB → 160 MB → 80 MB 的三级递减，正对应「无 PREWHERE → 多级 PREWHERE → 多级 PREWHERE + 列统计」。若你的查询过滤条件选择性差距不大，收益会明显变小。
- **窗口函数并行的前提是有足够多的分区**：分区数太少或单个分区工作量太小，并行度上不去；反过来，分区过多会带来调度开销。示例里 214 个国家、10 亿行获得了约 11% 的提升。
- 升级前注意 S3Queue 的语义仍在演进，实验特性（列统计、窗口函数并行的相关设置）需要显式打开，别在未验证的情况下直接压到生产链路。
