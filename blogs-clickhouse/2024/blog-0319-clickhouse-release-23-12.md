# ClickHouse 23.12 版本发布

> 原文标题：ClickHouse Release 23.12
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-12
> 发布日期：2024-01-10

---

## 核心要点

- 23.12 包含 **21 个新特性、18 项性能优化、37 个缺陷修复**，是 2023 年最后挤进来的一版。
- **可刷新物化视图（Refreshable Materialized View）** 以实验特性登场：用 `REFRESH EVERY 1 MINUTE TO <目标表> AS SELECT ...` 周期性执行整段查询并原子替换结果，支持带 join 的全量重算，也可以用 `DEPENDS` 串成工作流。
- **FINAL 查询被重新分层处理**：按排序键把匹配数据切成「不相交区间」和「相交区间」，不相交部分完全并行、等于没有 FINAL；UK 房产样本（1550 万行）上 FINAL 查询从 0.299 秒降到 0.036 秒，内存从 120.81 MiB 降到 1.62 MiB。
- **min/max 与聚合被进一步向量化**：10 亿整数取最大值从 1.102 秒降到 0.482 秒（约 2.3 倍），NOAA 十亿行的 `max(tempMax)` 从 0.428 秒降到 0.347 秒（25%）。
- 新增 **PASTE JOIN**，按行号而不是 join key 拼接两个数据集，适合把被拆开的 Parquet 列拼回原表。

## 导读

这是 23.12 的月度发布说明，回答的是「这一版最该关注的机制变化是什么」。文章用三个完整案例讲了可刷新物化视图的语法与适用边界、FINAL 为什么能提速一个数量级、以及 SIMD 向量化在什么条件下才真的有用。读完你不仅能判断已有 `FINAL` 查询能否直接升级受益，也能理解「增量物化视图」和「可刷新物化视图」在语义上的分界点。

---

2024 年的第一篇发布说明来了——尽管它讲的其实是一个在 2023 年底悄悄发布的版本！ClickHouse 23.12 包含 **21 个新特性、18 项性能优化和 37 个缺陷修复**。

本文只覆盖其中一小部分新特性，但这个版本还带来了 `ORDER BY ALL`、从数字生成短唯一标识符（SQID）、用新的基于傅里叶变换的 [`seriesPeriodDetectFFT`](https://clickhouse.com/docs/en/sql-reference/functions/time-series-functions#seriesperioddetectfft) 函数找出信号的频率、[支持 SHA-512/256](https://clickhouse.com/docs/en/sql-reference/functions/hash-functions)、ALIAS 列上的索引、通过 [`APPLY DELETED MASK`](https://clickhouse.com/docs/en/sql-reference/statements/alter/apply-deleted-mask) 在轻量删除后清理已删除记录、更低的 hash join 内存占用，以及 Merge 表更快的计数。

在集成方面，我们也改进了 ClickHouse 的 PowerBI、Metabase、dbt、Apache Beam 和 Kafka 连接器。

[YouTube 视频：23.12 发布概览](https://www.youtube.com/watch?v=7TLuT6gt0PQ)

你也可以查看[演示文稿](https://presentations.clickhouse.com/release_23.12)。

## 新贡献者

一如既往，我们特别欢迎 [23.12 中所有的新贡献者](https://pastila.nl/?001e86e5/0c398cd5f018fa258cebb787de4f062d#onV5czHYbiyteYdcm9X0Mg==)！ClickHouse 的流行在很大程度上要归功于社区的努力。看着这个社区不断成长，总让人心怀敬意。

以下是新贡献者的名字：

> Andrei Fedotov, Chen Lixiang, Gagan Goel, James Nock, Natalya Chizhonkova, Ryan Jacobs, Sergey Suvorov, Shani Elharrar, Zhuo Qiu, andrewzolotukhin, hdhoang, and skyoct.

如果你在这份名单里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

## 可刷新物化视图

### 由 Michael Kolupaev、Michael Guzov 贡献

刚接触 ClickHouse 的用户常常会去研究物化视图，用它解决各种各样的数据和查询问题——从加速聚合查询，到在插入时做数据转换。到了这一步，同一批用户往往也会撞上同一个困惑源头：他们以为 ClickHouse 的物化视图与自己在其它数据库里用过的物化视图类似，而实际上它只是**在插入时对新插入的行执行一次查询触发器**！更准确地说，当行以 block 的形式（通常至少 1000 行）插入 ClickHouse 时，物化视图定义的查询会在这个 block 上执行，结果存到另一个目标表。我们同事 Mark 在最近的视频里简洁地描述了这个过程：

[YouTube 视频：ClickHouse 物化视图如何工作](https://www.youtube.com/watch?v=QUigKP7iy7Y)

这个特性极其强大，而且和 ClickHouse 里的大多数东西一样，它是刻意按规模设计的：新数据插入时视图**增量**更新。然而，有些场景并不需要或不适用这种增量过程。有些问题要么与增量方式不兼容，要么根本不需要实时更新——周期性重建更合适。例如，你可能想对全量数据周期性完整重算一个视图，因为它用到了复杂的 join，而 join 与增量方式不兼容。

在 23.12 中，我们很高兴地宣布新增**可刷新物化视图**（实验特性）来应对这些场景！除了允许视图由一个周期性执行的查询构成、结果写入目标表，这个特性还可以用来在 ClickHouse 里跑 cron 任务，比如周期性从外部数据源导入或导出。

这么重要的特性值得单独写一篇博客（敬请期待！），尤其是考虑到它能解决的问题之多。

为了介绍语法，我们来看一个用传统增量物化视图、甚至普通视图都难以处理的问题。

考虑我们[与 dbt 集成](https://clickhouse.com/docs/en/integrations/dbt#dbt)时用的例子。它由一个小型 IMDB 数据集组成，关系模式如下。该数据集来自[关系数据集仓库](https://relational.fit.cvut.cz/dataset/IMDb)。

![movies.png](https://clickhouse.com/uploads/movies_9bed1a31f2.png)

假设你已经按[我们的文档](https://clickhouse.com/docs/en/integrations/dbt#prepare-clickhouse)所述在 ClickHouse 中创建并填充好了这些表，那么下面这个查询可以用来计算每位演员的汇总信息，并按出演电影数排序。

```sql
SELECT
	id,
	any(actor_name) AS name,
	uniqExact(movie_id) AS num_movies,
	avg(rank) AS avg_rank,
	uniqExact(genre) AS unique_genres,
	uniqExact(director_name) AS uniq_directors,
	max(created_at) AS updated_at
FROM
(
	SELECT
    	imdb.actors.id AS id,
    	concat(imdb.actors.first_name, ' ', imdb.actors.last_name) AS actor_name,
    	imdb.movies.id AS movie_id,
    	imdb.movies.rank AS rank,
    	genre,
    	concat(imdb.directors.first_name, ' ', imdb.directors.last_name) AS director_name,
    	created_at
	FROM imdb.actors
	INNER JOIN imdb.roles ON imdb.roles.actor_id = imdb.actors.id
	LEFT JOIN imdb.movies ON imdb.movies.id = imdb.roles.movie_id
	LEFT JOIN imdb.genres ON imdb.genres.movie_id = imdb.movies.id
	LEFT JOIN imdb.movie_directors ON imdb.movie_directors.movie_id = imdb.movies.id
	LEFT JOIN imdb.directors ON imdb.directors.id = imdb.movie_directors.director_id
)
GROUP BY id
ORDER BY num_movies DESC
LIMIT 5

┌─────id─┬─name─────────┬─num_movies─┬───────────avg_rank─┬─unique_genres─┬─uniq_directors─┬──────────updated_at─┐
│  45332 │ Mel Blanc    │   	 909 │ 5.7884792542982515 │   		   19 │   		 148   │ 2024-01-08 15:44:31 │
│ 621468 │ Bess Flowers │   	 672 │  5.540605094212635 │   		   20 │   		 301   │ 2024-01-08 15:44:31 │
│ 283127 │ Tom London   │   	 549 │ 2.8057034230202023 │   		   18 │   		 208   │ 2024-01-08 15:44:31 │
│  41669 │ Adoor Bhasi  │   	 544 │         		    0 │     	    4 │   		 121   │ 2024-01-08 15:44:31 │
│  89951 │ Edmund Cobb  │   	 544 │   2.72430730046193 │   		   17 │   		 203   │ 2024-01-08 15:44:31 │
└────────┴──────────────┴────────────┴────────────────────┴───────────────┴────────────────┴─────────────────────┘

5 rows in set. Elapsed: 1.207 sec. Processed 5.49 million rows, 88.27 MB (4.55 million rows/s., 73.10 MB/s.)
Peak memory usage: 1.44 GiB.
```

平心而论，这不算最慢的查询，但我们假设某位用户需要它对于一个应用来说快得多、计算成本低得多。再假设这个数据集还在不断更新——新电影不断上映，新演员和新导演也不断出现。

这里普通视图帮不上忙，而把它转成增量物化视图会很难：只有 join 左侧表上的变更才会被反映出来，这需要多个链式视图和显著的复杂度。

在 23.12 中，我们可以创建一个可刷新物化视图，让它周期性执行上面的查询，并原子地替换目标表中的结果。它在更新实时性上不如增量视图，但对于不大可能频繁更新的数据集来说大概已经够用。

先为结果创建目标表：

```sql
CREATE TABLE imdb.actor_summary
(
	`id` UInt32,
	`name` String,
	`num_movies` UInt16,
	`avg_rank` Float32,
	`unique_genres` UInt16,
	`uniq_directors` UInt16,
	`updated_at` DateTime
)
ENGINE = MergeTree
ORDER BY num_movies
```

创建可刷新物化视图用的语法与增量视图相同，只是多了一个 `REFRESH` 子句，用来指定查询执行的周期。注意我们去掉了查询里的 `LIMIT`，以便存下完整结果。这种视图类型对 `SELECT` 子句没有任何限制。

```sql
//enable experimental feature
SET allow_experimental_refreshable_materialized_view = 1

CREATE MATERIALIZED VIEW imdb.actor_summary_mv
REFRESH EVERY 1 MINUTE TO imdb.actor_summary AS
SELECT
	id,
	any(actor_name) AS name,
	uniqExact(movie_id) AS num_movies,
	avg(rank) AS avg_rank,
	uniqExact(genre) AS unique_genres,
	uniqExact(director_name) AS uniq_directors,
	max(created_at) AS updated_at
FROM
(
	SELECT
    	imdb.actors.id AS id,
    	concat(imdb.actors.first_name, ' ', imdb.actors.last_name) AS actor_name,
    	imdb.movies.id AS movie_id,
    	imdb.movies.rank AS rank,
    	genre,
    	concat(imdb.directors.first_name, ' ', imdb.directors.last_name) AS director_name,
    	created_at
	FROM imdb.actors
	INNER JOIN imdb.roles ON imdb.roles.actor_id = imdb.actors.id
	LEFT JOIN imdb.movies ON imdb.movies.id = imdb.roles.movie_id
	LEFT JOIN imdb.genres ON imdb.genres.movie_id = imdb.movies.id
	LEFT JOIN imdb.movie_directors ON imdb.movie_directors.movie_id = imdb.movies.id
	LEFT JOIN imdb.directors ON imdb.directors.id = imdb.movie_directors.director_id
)
GROUP BY id
ORDER BY num_movies DESC
```

视图会立刻执行一次，之后每分钟执行一次，以保证源表的更新被反映出来。我们此前用来获取演员汇总的查询，则在语法上更简单、速度上快得多！

```sql
SELECT *
FROM imdb.actor_summary
ORDER BY num_movies DESC
LIMIT 5

┌─────id─┬─name─────────┬─num_movies─┬──avg_rank─┬─unique_genres─┬─uniq_directors─┬──────────updated_at─┐
│  45332 │ Mel Blanc    │   	 909 │ 5.7884793 │   		 19  │   		 148  │ 2024-01-09 10:12:57 │
│ 621468 │ Bess Flowers │   	 672 │  5.540605 │   		 20  │   		 301  │ 2024-01-09 10:12:57 │
│ 283127 │ Tom London   │   	 549 │ 2.8057034 │   		 18  │   		 208  │ 2024-01-09 10:12:57 │
│ 356804 │ Bud Osborne  │   	 544 │ 1.9575342 │   		 16  │   		 157  │ 2024-01-09 10:12:57 │
│  41669 │ Adoor Bhasi  │   	 544 │		   0 │    		  4	 │   		 121  │ 2024-01-09 10:12:57 │
└────────┴──────────────┴────────────┴───────────┴───────────────┴────────────────┴─────────────────────┘

5 rows in set. Elapsed: 0.003 sec. Processed 6.71 thousand rows, 275.62 KB (2.30 million rows/s., 94.35 MB/s.)
Peak memory usage: 1.19 MiB.
```

假设我们往源数据里加一个新演员「Clicky McClickHouse」，而他刚好出演了大量影片！

```sql
INSERT INTO imdb.actors VALUES (845466, 'Clicky', 'McClickHouse', 'M');
```

```sql
INSERT INTO imdb.roles SELECT
	845466 AS actor_id,
	id AS movie_id,
	'Himself' AS role,
	now() AS created_at
FROM imdb.movies
LIMIT 10000, 910

0 rows in set. Elapsed: 0.006 sec. Processed 10.91 thousand rows, 43.64 KB (1.84 million rows/s., 7.36 MB/s.)
Peak memory usage: 231.79 KiB.
```

不到 60 秒之后，目标表就更新了，反映出 Clicky 多产的演艺生涯：

```sql
SELECT *
FROM imdb.actor_summary
ORDER BY num_movies DESC
LIMIT 5

┌─────id─┬─name────────────────┬─num_movies─┬──avg_rank─┬unique_genres─┬─uniq_directors─┬──────────updated_at─┐
│ 845466 │ Clicky McClickHouse │    	910 │ 1.4687939 │        	21 │        	662 │ 2024-01-09 10:45:04 │
│  45332 │ Mel Blanc       	   │    	909 │ 5.7884793 │        	19 │        	148 │ 2024-01-09 10:12:57 │
│ 621468 │ Bess Flowers    	   │    	672 │  5.540605 │        	20 │        	301 │ 2024-01-09 10:12:57 │
│ 283127 │ Tom London      	   │    	549 │ 2.8057034 │        	18 │        	208 │ 2024-01-09 10:12:57 │
│ 356804 │ Bud Osborne     	   │    	544 │ 1.9575342 │        	16 │        	157 │ 2024-01-09 10:12:57 │
└────────┴─────────────────────┴────────────┴───────────┴──────────────┴────────────────┴─────────────────────┘

5 rows in set. Elapsed: 0.003 sec. Processed 6.71 thousand rows, 275.66 KB (2.20 million rows/s., 90.31 MB/s.)
Peak memory usage: 1.19 MiB.
```

这个例子只是可刷新物化视图的一个简单应用。这个特性潜在的应用范围要广得多。查询执行的周期性意味着它可以用来做对外部数据源的周期性导入或导出。此外，这些视图可以用 `DEPENDS` 子句串起来，在视图之间建立依赖关系，从而构建复杂的工作流。更多细节见 [`CREATE VIEW` 文档](https://clickhouse.com/docs/en/sql-reference/statements/create/view#refreshable-materialized-view)。

我们很想知道你是怎么用这个特性、又用它更高效地解决了哪些问题！

> 💡 **译注**：ClickHouse 的普通物化视图只是「插入触发器」，它只在**新 block 插入时**对这批新行跑一次查询，把结果写进目标表；它从来不读源表的存量数据。所以一旦查询里出现 join，或者需要基于全量数据重算，增量视图就无能为力——你没法从「某几行新增」推演出「全表 join 之后的结果变化」。可刷新视图换了一条路：放弃增量，改为按固定周期把**整段查询**重跑一遍，然后原子替换目标表内容。它牺牲了实时性，换来的是对任意 `SELECT` 都成立——这也解释了为什么它还能用来做定时导出这类 cron 任务。

## FINAL 的优化

### 由 Maksim Kita 贡献

自动的增量式后台数据转换是 ClickHouse 中的一个重要概念：当数据 part 在后台[合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)时，持续应用[表引擎特定的数据修改](https://youtu.be/QDAJTKZT8y4)，从而在规模上维持高数据写入速率。例如 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎在 part 合并时，会依据行的排序键列值和其所属 part 的创建时间戳，只保留某一行最近插入的版本；[AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree) 引擎在 part 合并时会把排序键值相同的行折叠成一行聚合结果。

只要表里存在不止一个 part，表数据就处于中间状态——也就是说 ReplacingMergeTree 表里可能存在过期的行，AggregatingMergeTree 表里可能还有行尚未被聚合。在持续写入的场景（比如实时流场景）里，表几乎总是有多个 part。好在 ClickHouse 已经准备好了：它为 `SELECT` 查询的 [`FROM`](https://clickhouse.com/docs/en/sql-reference/statements/select/from) 子句提供了 [`FINAL`](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier) 修饰符（例如 `SELECT ... FROM table FINAL`），在查询时即时补上那些还没做的数据转换。这很方便，也让查询结果与后台合并的进度解耦，但 `FINAL` 也可能拖慢查询、增加内存消耗。

在 ClickHouse 20.5 之前，带 `FINAL` 的 `SELECT` 是单线程执行的：由一个线程按物理顺序（基于表的排序键）从 part 中读取被选中的数据，同时进行合并与转换。

ClickHouse 20.5 [引入](https://clickhouse.com/docs/en/whats-new/changelog/2020#performance-improvement-9)了带 `FINAL` 的 `SELECT` 的并行处理：所有被选中的数据被切分成若干组，每组对应一个互不相同的排序键范围，由多个线程并发处理（读取、合并、转换）。

ClickHouse 23.12 又往前走了一步：它根据排序键值，把匹配查询 `WHERE` 子句的表数据划分为**不相交区间**和**相交区间**。所有不相交的数据区间都并行处理，就像查询里根本没有 `FINAL` 修饰符一样。这样只剩相交区间，对其沿用 ClickHouse 20.5 引入的并行处理方式、套用表引擎的合并逻辑。

此外，对于 `FINAL` 查询，如果表的分区键是表排序键的前缀，ClickHouse 不再尝试跨不同分区合并数据。

下图勾勒了 `SELECT` 查询带 `FINAL` 时的这套新处理逻辑：

![final.png](https://clickhouse.com/uploads/final_9df1bffc31.png)

为了并行处理数据，查询会被转换成一条[查询管道](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#query-pipeline)——即查询的物理算子计划，由多条独立的执行通道组成，并发地流式读取、过滤、聚合和排序所选表数据中互不相交的范围。独立执行通道的数量取决于 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#max_threads) 设置，默认等于可用的 CPU 核数。在上面这个例子里，运行查询的 ClickHouse 服务器有 8 个 CPU 核。

因为查询用了 `FINAL` 修饰符，ClickHouse 在[创建](https://www.youtube.com/watch?v=hP6G2Nlz_cA)物理算子计划时的规划阶段，会利用表中数据 part 的[主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。

首先，part 内所有匹配查询 `WHERE` 子句的数据范围会被[识别](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)出来，并依据表的排序键[切分](https://github.com/kitaisreal/ClickHouse/blob/269e9706fb9fe82d1f2b44167326faa4e76f897e/src/Processors/QueryPlan/PartsSplitter.cpp#L239)成不相交区间和相交区间。不相交区间是只存在于单个 part 中的数据区域，无需转换；相反，相交区间中的行（按排序键值看）可能存在于多个 part 中，需要特殊处理。此外在上面这个例子里，查询规划器可以把被选中的相交区间再切成两组（图中标为蓝色和绿色），每组对应一个互不相同的排序键范围。查询管道建好之后，所有匹配的不相交数据区间（图中标为黄色）会[像平常一样](https://www.youtube.com/watch?v=hP6G2Nlz_cA)并发处理（就好像查询根本没有 `FINAL` 子句），其处理被均匀分摊到若干条可用执行通道上。而被选中的相交区间的数据则按组顺序流式读取，在数据被正常处理之前先套用表引擎特定的合并逻辑。

注意，当排序键值相同的行数很少时，查询性能与不用 `FINAL` 时大致相同。我们用一个具体例子来演示。为此我们对英国房产价格[示例数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)中的表做了[少量修改](https://gist.github.com/tom-clickhouse/8537ad2016dffaadc2f031a30395074c)，并假设该表存的是当前在售房源的报价，而不是已售出的房产。我们使用 ReplacingMergeTree 表引擎，这样就可以通过插入一行排序键值相同的新行来更新在售房源的价格等属性：

```sql
CREATE TABLE uk_property_offers
(
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    street LowCardinality(String),
    addr1 String,
    addr2 String,
    price UInt32,
    …
)
ENGINE = ReplacingMergeTree
ORDER BY (postcode1, postcode2, street, addr1, addr2);
```

接下来我们向表中[插入](https://gist.github.com/tom-clickhouse/359b40dd6368f57e5e5c633f6a5710d8)约 1500 万行。

我们在 ClickHouse 23.11 上跑一个不带 `FINAL` 修饰符的典型分析查询，选出均价最高的三个主要邮编：

```sql
SELECT
    postcode1,
    formatReadableQuantity(avg(price))
FROM uk_property_offers
GROUP BY postcode1
ORDER BY avg(price) DESC
LIMIT 3

┌─postcode1─┬─formatReadableQuantity(avg(price))─┐
│ W1A       │ 163.58 million                     │
│ NG90      │ 68.59 million                      │
│ CF99      │ 47.00 million                      │
└───────────┴────────────────────────────────────┘

3 rows in set. Elapsed: 0.037 sec. Processed 15.52 million rows, 91.36 MB (418.58 million rows/s., 2.46 GB/s.)
Peak memory usage: 881.08 KiB.
```

我们在 ClickHouse 23.11 上跑同一个查询，但带上 `FINAL`：

```sql
SELECT
    postcode1,
    formatReadableQuantity(avg(price))
FROM uk_property_offers FINAL
GROUP BY postcode1
ORDER BY avg(price) DESC
LIMIT 3;

┌─postcode1─┬─formatReadableQuantity(avg(price))─┐
│ W1A       │ 163.58 million                     │
│ NG90      │ 68.59 million                      │
│ CF99      │ 47.00 million                      │
└───────────┴────────────────────────────────────┘

3 rows in set. Elapsed: 0.299 sec. Processed 15.59 million rows, 506.68 MB (57.19 million rows/s., 1.86 GB/s.)
Peak memory usage: 120.81 MiB.
```

注意，带 `FINAL` 的查询慢了约 10 倍，并且占用了显著更多的主存。

我们在 ClickHouse 23.12 上跑带 `FINAL` 修饰符的查询：

```sql
SELECT
    postcode1,
    formatReadableQuantity(avg(price))
FROM uk_property_offers FINAL
GROUP BY postcode1
ORDER BY avg(price) DESC
LIMIT 3;

┌─postcode1─┬─formatReadableQuantity(avg(price))─┐
│ W1A       │ 163.58 million                     │
│ NG90      │ 68.59 million                      │
│ CF99      │ 47.00 million                      │
└───────────┴────────────────────────────────────┘

3 rows in set. Elapsed: 0.036 sec. Processed 15.52 million rows, 91.36 MB (434.42 million rows/s., 2.56 GB/s.)
Peak memory usage: 1.62 MiB.
```

在我们的示例数据上，无论是否使用 `FINAL` 修饰符，23.12 的查询运行时间和内存占用都大致相同！🙂

> 💡 **译注**：`FINAL` 之所以能便宜下来，关键在于它要解决的问题其实只发生在少数地方。ReplacingMergeTree 的合并逻辑需要把排序键相同的行放到一起比较——但如果某段排序键范围只存在于一个 part 里，那里根本不存在「同键多版本」，等价于已经没有待做的工作。23.12 先用主索引把数据切成「只在单 part 出现」和「跨 part 重叠」两类，前者直接按普通并行扫描处理，后者才付合并的代价。这也解释了性能改善为什么取决于数据的重叠程度：如果同一排序键的行散落在很多 part 里，相交区间会变大，收益就会收窄。

## 向量化改进

在 23.12 中，几个常见查询因为使用了 SIMD 指令而获得更充分的向量化，性能显著提升。

### 更快的 min/max

#### 由 Raúl Marín 贡献

由于相关改动让 min 和 max 函数可以用 SIMD 指令向量化，这两个函数变快了。当查询是 CPU 受限、而不是被 I/O 或内存带宽限制时，这些改动会带来性能提升。虽然这类场景可能不常见，但提升幅度可以很可观。考虑下面这个不太真实的例子，我们计算 10 亿个整数中的最大值。以下结果是在支持 Intel AVX 指令的 Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz 上跑出来的。

23.11 中：

```sql
SELECT max(number)
FROM
(
	SELECT *
	FROM system.numbers
	LIMIT 1000000000
)

┌─max(number)─┐
│   999999999 │
└─────────────┘

1 row in set. Elapsed: 1.102 sec. Processed 1.00 billion rows, 8.00 GB (907.50 million rows/s., 7.26 GB/s.)
Peak memory usage: 65.55 KiB.
```

现在是 23.12：

```sql
┌─max(number)─┐
│   999999999 │
└─────────────┘

1 row in set. Elapsed: 0.482 sec. Processed 1.00 billion rows, 8.00 GB (2.07 billion rows/s., 16.59 GB/s.)
Peak memory usage: 62.59 KiB.
```

再看一个更贴近现实的例子，考虑下面这个 [NOAA 气象数据集](https://clickhouse.com/blog/real-world-data-noaa-climate-data)，它包含超过 10 亿行。下面我们计算[有记录以来的最高气温](https://en.wikipedia.org/wiki/Highest_temperature_recorded_on_Earth)。

23.11 中：

```sql
SELECT max(tempMax) / 10
FROM noaa

┌─divide(max(tempMax), 10)─┐
│                 	56.7 │
└──────────────────────────┘

1 row in set. Elapsed: 0.428 sec. Processed 1.08 billion rows, 3.96 GB (2.52 billion rows/s., 9.26 GB/s.)
Peak memory usage: 873.76 KiB.
```

虽然 23.12 的提升不如前面那个人造例子那么夸张，我们依然获得了 25% 的加速！

```sql
┌─divide(max(tempMax), 10)─┐
│                     56.7 │
└──────────────────────────┘

1 row in set. Elapsed: 0.347 sec. Processed 1.08 billion rows, 3.96 GB (3.11 billion rows/s., 11.42 GB/s.)
Peak memory usage: 847.91 KiB.
```

### 更快的聚合

#### 由 Anton Popov 贡献

聚合也变快了，这归功于针对「同一个 block 内分组键完全相同」这一情形的优化。ClickHouse 按 [block](https://clickhouse.com/docs/en/development/architecture#block) 处理数据。在聚合处理过程中，ClickHouse 使用一张[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)，为所处理 block 中每一行的分组键值存放新的聚合值、或更新已有的聚合值。分组键值被用来确定聚合值在哈希表中的位置。当一个被处理的 block 中所有行都有同一个唯一分组键时，ClickHouse 只需要确定一次聚合值的位置，随后在该位置上做一批值更新，而这是可以很好向量化的。

我们在 Apple M2 Max 上试试效果如何。

```sql
SELECT number DIV 100000 AS k,
       avg(number) AS avg,
       max(number) as max,
       min(number) as min
FROM numbers_mt(1000000000)
GROUP BY k
ORDER BY k
LIMIT 10;
```

23.11 中：

```sql
┌─k─┬──────avg─┬────max─┬────min─┐
│ 0 │  49999.5 │  99999 │      0 │
│ 1 │ 149999.5 │ 199999 │ 100000 │
│ 2 │ 249999.5 │ 299999 │ 200000 │
│ 3 │ 349999.5 │ 399999 │ 300000 │
│ 4 │ 449999.5 │ 499999 │ 400000 │
│ 5 │ 549999.5 │ 599999 │ 500000 │
│ 6 │ 649999.5 │ 699999 │ 600000 │
│ 7 │ 749999.5 │ 799999 │ 700000 │
│ 8 │ 849999.5 │ 899999 │ 800000 │
│ 9 │ 949999.5 │ 999999 │ 900000 │
└───┴──────────┴────────┴────────┘

10 rows in set. Elapsed: 1.050 sec. Processed 908.92 million rows, 7.27 GB (865.66 million rows/s., 6.93 GB/s.)
```

23.12 中：

```sql
┌─k─┬──────avg─┬────max─┬────min─┐
│ 0 │  49999.5 │  99999 │      0 │
│ 1 │ 149999.5 │ 199999 │ 100000 │
│ 2 │ 249999.5 │ 299999 │ 200000 │
│ 3 │ 349999.5 │ 399999 │ 300000 │
│ 4 │ 449999.5 │ 499999 │ 400000 │
│ 5 │ 549999.5 │ 599999 │ 500000 │
│ 6 │ 649999.5 │ 699999 │ 600000 │
│ 7 │ 749999.5 │ 799999 │ 700000 │
│ 8 │ 849999.5 │ 899999 │ 800000 │
│ 9 │ 949999.5 │ 999999 │ 900000 │
└───┴──────────┴────────┴────────┘

10 rows in set. Elapsed: 0.649 sec. Processed 966.48 million rows, 7.73 GB (1.49 billion rows/s., 11.91 GB/s.)
```

## PASTE JOIN

### 由 Yarik Briukhovetskyi 贡献

PASTE JOIN 适用于连接多个数据集、且各数据集中序号相同的行指向同一对象的场景——也就是说，第一个数据集里的第 n 行应当与第二个数据集里的第 n 行连接。这样我们就可以**按行号**而不是指定连接键来连接数据集。

我们用 Hugging Face 上 [GLUE 基准](https://huggingface.co/datasets/glue)中的 Quora Question Pairs2 数据集试一下。我们把训练用的 Parquet 文件拆成两个：

- `questions.parquet`，包含 `question1`、`question2` 和 `idx`
- `labels.parquet`，包含 `label` 和 `idx`

然后我们就可以用 PASTE JOIN 把列重新拼回去。

```sql
INSERT INTO FUNCTION file('/tmp/qn_labels.parquet') SELECT *
FROM
(
    SELECT *
    FROM `questions.parquet`
    ORDER BY idx ASC
) AS qn
PASTE JOIN
(
    SELECT *
    FROM `labels.parquet`
    ORDER BY idx ASC
) AS lab

Ok.

0 rows in set. Elapsed: 0.221 sec. Processed 727.69 thousand rows, 34.89 MB (3.30 million rows/s., 158.15 MB/s.)
Peak memory usage: 140.47 MiB.
```

> 💡 **译注**：PASTE JOIN 没有任何连接条件，所以结果是**强依赖于两侧输入的顺序**的——两个子查询都必须显式 `ORDER BY idx`，否则并行读取会让行序不确定，拼出来的列就会错位。这也意味着它不适合当作通用 join 使用：它本质上是「按位置对齐拼接」，加进 `WHERE` 或聚合之后行数一变，语义立刻失效。

## 总结

- **可刷新物化视图补上了 ClickHouse 物化视图的能力空白**：它接受任意 `SELECT`（包括 join），按 `REFRESH EVERY ... TO ...` 周期性全量重算并原子替换目标表，代价是失去增量更新的实时性。适合报表类、周期性导出、cron 式任务；不适合秒级新鲜度要求。
- **FINAL 的收益取决于数据重叠度**：23.12 把「不相交区间」按普通并行扫描处理，只对「跨 part 相交区间」付合并代价。当同一排序键的多版本行很少时，FINAL 几乎免费；反之收益收窄。
- **向量化的红利是有条件的**：min/max 与聚合的提速只在查询 CPU 受限时体现，一旦被 I/O 或内存带宽限制，收益会被吃掉。示例里 2.3 倍是纯计算场景，25% 才是更真实的落点。
- **PASTE JOIN 是按行号拼接，不是按 key 连接**，两侧必须显式排序，行数必须严格对齐，否则会静默错位。
- 升级时注意可刷新物化视图仍是实验特性（`allow_experimental_refreshable_materialized_view`），`FINAL` 的新逻辑默认生效、无需配置，但建议对已有 `FINAL` 查询回归验证结果一致性后再上线。
