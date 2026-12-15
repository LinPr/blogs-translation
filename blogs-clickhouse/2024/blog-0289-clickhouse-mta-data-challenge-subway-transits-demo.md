# ClickHouse 与 MTA 数据挑战赛

> 原文标题：ClickHouse and the MTA Data Challenge
> 原文链接：https://clickhouse.com/blog/clickhouse-mta-data-challenge-subway-transits-demo
> 发布日期：2024-10-24
> 原文作者：PME Team

---

## 核心要点

- MTA 的开放数据挑战赛有 **176 个数据集**，但大多只有几百行；ClickHouse 选了其中最大的一个——**9890 万行**的纽约地铁闸机（turnstile）数据。
- 加载靠 `s3()` / `s3Cluster()` 直读公共 bucket 上的 TSV 做 schema 推断，再用 `INSERT INTO SELECT` 落地，**39 秒写入 9488 万行（13.82 GB）**。
- 清洗的最大障碍是**累计值**：闸机计数像里程表，每 4 小时报一次，会回绕、会重置。用窗口函数 `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` 求前后差，负数与超过 **每小时 1000 人**的异常值一律置 0。
- 站点名在 2022 年数据中缺失，且同一闸机的写法不一致（`18 AV` 与 `18 AVE` 并存）；用 `complex_key_hashed` 布局的字典按 `(ca, unit, scp)` 映射到最长站点名。
- 最终交付两版数据：噪声大但覆盖 2014–2022 的清洗版，以及质量更高的 2022 版 `transit_data`；全部放进 [ClickHouse playground](https://sql.clickhouse.com)，附带 220+ 条查询与 35 个数据集。

## 导读

开放数据挑战的常见陷阱是"数据量不够大，练不出真本事"。这篇记录的是 ClickHouse 团队如何挑中纽约地铁闸机这个 9890 万行、字段脏到出名的数据集，并把它变成一份可复用、可复现的清洗流程。你会看到三件事：如何用 S3 直读加 schema 推断省掉下载；为什么累计计数必须用窗口函数求差分、以及阈值该定在哪里；还有用字典解决站点名不一致的具体写法。所有步骤都能用 `clickhouse-local` 一条条跑通，SQL 可以原样搬到你自己的数据上。

---

ClickHouse 的同事们很喜欢[开放数据挑战](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)，所以当我们看到 MTA（大都会运输署）在官网上[宣布了这样一个挑战](https://new.mta.info/article/mta-open-data-challenge)时，实在按捺不住想参与。我们聚焦在闸机数据集上，它可以用来分析纽约市的地铁使用情况；我们已经把它放进新的 playground，用户可以在那里免费查询这些数据。

> MTA（大都会运输署）运营纽约市的公共交通系统，包括地铁、公交和通勤铁路，每天服务数百万乘客。MTA 开放数据挑战是一个为期一个月的比赛，面向开发者与数据爱好者。MTA 鼓励参与者用自己的数据集创作项目，以有创意的方式利用这些数据，形式可以是 web 应用、可视化或报告。参评作品必须使用来自 data.ny.gov 的至少一个数据集，并按创意性、实用性、完成度与透明度评分。

MTA 这个挑战提供了 176 个数据集可以玩，但它们大多很小，只有几百行。它们仍然是很好的资源，但不是 ClickHouse 最擅长的那种数据量级。

ClickHouse 是为规模而设计的 OLAP 数据库，所以我们想找到最大的那个数据集来探索！最大的是[闸机数据集](https://data.ny.gov/browse?q=turnstile&sortBy=relevance)，所有年份加起来有 1 亿行。这个数据集记录了纽约市各闸机的进出数值，因此可以用来分析城市中人员的流动。乍看之下这个数据集相当简单，但我们发现，把它清洗成可用的形式所需的功夫远超预期。

> 数据集本身覆盖 2014 到 2022 年。较近的年份另有一份（干净得多的）闸机数据。我们也加载了这份数据并提供了示例查询。不过为了让所有数据都可用，本文聚焦在历史数据上。

本文会走一遍加载与清洗这份数据、使其可用于后续分析的步骤，以便别人能在自己的 ClickHouse 实例里复现。这也顺带展示了 ClickHouse 为数据工程提供的一些关键能力，其中不少步骤和查询可以复用到其他数据集上。

![example_sql_clickhouse.png](https://clickhouse.com/uploads/example_sql_clickhouse_6b6cac3cb8.png)

只对最终数据集感兴趣的人，我们把它放进了新的 [ClickHouse playground](https://sql.clickhouse.com)，那里有 220 多条查询和 35 个数据集[等你来试](https://sql.clickhouse.com/?query_id=HPN5AHXEHK1NM2NB9S3AV2)。想贡献新查询和数据集，请[访问这个 demo 仓库](https://github.com/ClickHouse/sql.clickhouse.com)。

> 本文所有步骤都可以用 [clickhouse-local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local) 复现。它是 ClickHouse 的一个易用版本，非常适合需要不装完整数据库服务器、直接用 SQL 对本地与远程文件做快速处理的开发者。

## 初步探索与加载

为了简化加载，我们把闸机数据（以 TSV 文件形式分发）放在了一个公共 bucket 上。用一条简单的 S3 查询就能探索有哪些列。这里依赖 ClickHouse 的 schema 推断来推断列类型：

```sql
DESCRIBE TABLE s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/mta/*.tsv')
SETTINGS describe_compact_output = 1

┌─name───────────────────────────────────────────────────────┬─type────────────────────┐
│ C/A                                                        │ Nullable(String)        │
│ Unit                                                       │ Nullable(String)        │
│ SCP                                                        │ Nullable(String)        │
│ Station                                                    │ Nullable(String)        │
│ Line Name                                                  │ Nullable(String)        │
│ Division                                                   │ Nullable(String)        │
│ Date                                                       │ Nullable(DateTime64(9)) │
│ Time                                                       │ Nullable(String)        │
│ Description                                                │ Nullable(String)        │
│ Entries                                                    │ Nullable(Int64)         │
│ Exits                                                      │ Nullable(Int64)         │
└────────────────────────────────────────────────────────────┴─────────────────────────┘

11 rows in set. Elapsed: 0.309 sec.
```

如果我们抽样看看数据、再读一下[数据集说明](https://data.ny.gov/api/views/i55r-43gk/files/e348e3e7-9998-4e5e-926b-bdf04b62610e?download=true&filename=MTA_SubwayTurnstileUsageData2014_Overview.pdf)，可以看到每一行代表某个闸机在特定时间上报的进、出计数。说明里强调这些计数是周期性上报的，所以这些统计值代表的是上一个周期。下面我们直接在 S3 上（就地）查询这份数据：

```sql
SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/mta/*.tsv')
LIMIT 1
FORMAT Vertical

Row 1:
──────
C/A:                                                        A002
Unit:                                                       R051
SCP:                                                        02-00-00
Station:                                                    LEXINGTON AVE
Line Name:                                                  NQR456
Division:                                                   BMT
Date:                                                       2014-12-31 00:00:00.000000000
Time:                                                       23:00:00
Description:                                                REGULAR
Entries:                                                    4943320
Exits:                                                      1674736

1 rows in set. Elapsed: 1.113 sec.
```

为了方便处理、也避免反复下载同一份数据，我们可以把它加载进一张本地表。要根据推断出的 schema 建表并加载数据，可以这样做：

```sql
CREATE TABLE subway_transits_2014_2022_raw
ENGINE = MergeTree
ORDER BY tuple() EMPTY
AS SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/mta/*.tsv')
```

这会用该 schema 建一张空表。我们只把它当作数据探索用的暂存表，暂时也[不设排序键](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。加载数据就变成一句简单的 `INSERT INTO SELECT`：

```sql
INSERT INTO subway_transits_2014_2022_raw
SETTINGS max_insert_threads = 16, parallel_distributed_insert_select = 2
SELECT *
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/mta/*.tsv')
SETTINGS max_insert_threads = 16, parallel_distributed_insert_select = 2

0 rows in set. Elapsed: 39.236 sec. Processed 94.88 million rows, 13.82 GB (2.42 million rows/s., 352.14 MB/s.)
Peak memory usage: 1.54 GiB.

SELECT count()
FROM subway_transits_2014_2022_raw

┌──count()─┐
│ 94875892 │ -- 94.88 million
└──────────┘

1 row in set. Elapsed: 0.002 sec.
```

> 为了加快这次加载，我们做了几处简单的优化，比如使用 `s3Cluster` 函数。更多细节可以读[《优化 S3 插入与读取性能》指南](https://clickhouse.com:8443/docs/en/integrations/s3/performance)。上面的耗时（以及后文的耗时）来自我们的 sql.clickhouse.com 环境，它由 3 个节点组成、每节点 30 vCPU。你的性能会不同，而且考虑到数据集规模，它很大程度上取决于网络连接。

## 改进 schema

检查一下表结构，就能发现大量优化空间。

```sql
SHOW CREATE TABLE subway_transits_2014_2022_raw
CREATE TABLE subway_transits_2014_2022_raw
(
	`C/A` Nullable(String),
	`Unit` Nullable(String),
	`SCP` Nullable(String),
	`Station` Nullable(String),
	`Line Name` Nullable(String),
	`Division` Nullable(String),
	`Date` Nullable(DateTime64(9)),
	`Time` Nullable(String),
	`Description` Nullable(String),
	`Entries` Nullable(Int64),
	`Exits` Nullable(Int64)
)
ENGINE = SharedMergeTree('/clickhouse/tables/{uuid}/{shard}', '{replica}')
ORDER BY tuple()
```

除了列名不太理想（更希望是小写、不带特殊字符），`Nullable` 类型也并非必需。它[会额外占用空间](https://clickhouse.com/docs/en/cloud/bestpractices/avoid-nullable-columns)来区分 Null 与空值，应当避免。此外，我们的 `Date` 和 `Time` 应该合并成一个 `date_time` 列——ClickHouse 有丰富的[日期时间函数](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions)，可以让 DateTime 类型按时间、按日期或同时按两者来查询。

快速查一下[数据的列说明](https://data.ny.gov/api/views/ug6q-shqc/files/5fea1a03-cb1b-45af-b05f-a121019e949e?download=true&filename=MTA_SubwayTurnstileUsageData2015_DataDictionary.pdf)，还会发现更多优化机会。进出计数不会超过 Int32，超过之后会回绕（这是另一个问题），而且只能是正数。多数 String 列基数也很低，这一点可以用一条简单查询确认：

```sql
SELECT
    uniq(`C/A`),
    uniq(Unit),
    uniq(SCP),
    uniq(Station),
    uniq(`Line Name`),
    uniq(Division),
    uniq(Description)
FROM subway_transits_2014_2022_raw
FORMAT Vertical

Query id: c925aaa4-6302-41e4-9f1e-1ba88587c3bc

Row 1:
──────
uniq(C/A):         762
uniq(Unit):        476
uniq(SCP):         334
uniq(Station):     579
uniq(Line Name):   130
uniq(Division):    7
uniq(Description): 2

1 row in set. Elapsed: 0.959 sec. Processed 94.88 million rows, 10.27 GB (98.91 million rows/s., 10.71 GB/s.)
```

因此把它们改成 `LowCardinality(String)` 是有意义的，[这能带来更好的压缩和更快的查询](https://clickhouse.com/docs/en/data-compression/compression-in-clickhouse)！

熟悉纽约的人也会知道线路的命名体系。`Line Name` 列表示该闸机对应的线路，也就是：

"停靠该站的列车线路，例如 456"

![4523572781_c8f1c3a4b6_o.jpg](https://clickhouse.com/uploads/4523572781_c8f1c3a4b6_o_711cf233fc.jpg)
所以 456 代表 4、5、6 三条线。扫一遍数据会发现它们并不是一致排序的。例如 `456NQR` 和 `NQR456` 是同一个意思：

```sql
SELECT `Line Name`
FROM subway_transits_2014_2022_raw
WHERE (`Line Name` = 'NQR456') OR (`Line Name` = '456NQR')
LIMIT 1 BY `Line Name`

┌─Line Name─┐
│ NQR456    │
│ 456NQR    │
└───────────┘

2 rows in set. Elapsed: 0.059 sec. Processed 94.88 million rows, 1.20 GB (1.60 billion rows/s., 20.20 GB/s.)
Peak memory usage: 105.88 MiB.
```

为了简化后续查询，我们把这个字符串切成 `Array(LowCardinality(String))` 并对值排序。

最后，`station` 和 `date_time` 看起来是[排序键](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)的合理首选。

于是表结构变成：

```sql
CREATE TABLE subway_transits_2014_2022_v1
(
   `ca` LowCardinality(String),
   `unit` LowCardinality(String),
   `scp` LowCardinality(String),
   `station` LowCardinality(String),
   `line_names` Array(LowCardinality(String)),
   `division` LowCardinality(String),
   `date_time` DateTime32,
   `description` LowCardinality(String),
   `entries` UInt32,
   `exits` UInt32
)
ENGINE = MergeTree
ORDER BY (station, date_time)
```

我们可以读取前面的 `subway_transits_2014_2022_raw` 表，用 `SELECT` 转换行，把数据加载进来。

```sql
INSERT INTO subway_transits_2014_2022_v1 SELECT
	`C/A` AS ca,
	Unit AS unit,
	SCP AS scp,
	Station AS station,
	arraySort(ngrams(assumeNotNull(`Line Name`), 1)) AS line_names,
	Division AS division,
	parseDateTimeBestEffort(trimBoth(concat(CAST(Date, 'Date32'), ' ', Time))) AS date_time,
	Description AS description,
	Entries AS entries,
	`Exits` AS exits
FROM subway_transits_2014_2022_raw
SETTINGS max_insert_threads = 16

0 rows in set. Elapsed: 4.235 sec. Processed 94.88 million rows, 14.54 GB (22.40 million rows/s., 3.43 GB/s.)
```

## 清洗 MTA 交通数据集

现在我们过一遍清洗数据的步骤。我们发现了两个主要问题，下面逐个说明。

### 挑战 1：累计值与异常值

MTA 提供了一份更详细的[数据说明](https://data.ny.gov/api/views/ug6q-shqc/files/29edbef3-268e-461d-95f1-374b1c8a6f9d?download=true&filename=MTA_SubwayTurnstileUsageData2015_Overview.pdf)，其中揭示了一些数据质量问题和挑战。尤其是 `entries` 与 `exits` 的值是累计的。

> *大约每四小时提供一次每个闸机进出累计寄存器的数值，类似于里程表读数。由于需要错峰以免所有审计读数同时涌入系统，四小时的间隔在不同车站之间会有差异。全系统范围内，车站被设定在 00 至 03 点之间开始发送审计数据，之后在当天第一次审计之后每四小时一次。某个时段内通过某个闸机的人数，可以通过与更早的一次读数比较得到。*

这些累计值很难直接用，需要为每个闸机计算按时间排序的导数。要注意的是，四小时一次的周期投递会让"把车站用量归因到具体时段"仍然很不精确。这一点我们无法解决，因此低于该周期粒度的计数不太可能准确。

这些值还有一些明显的数据质量问题：

> *闸机审计经常不是每四小时都有，闸机有时会倒着计数，进出计数器会周期性重置，而且不同闸机的审计时间戳并不一致。此外数据是 10 位长，溢出后会翻回零。*

理想情况下，我们想基于某个闸机前一个时间值之差，算出每一行的进、出人数。这要求我们能可靠地识别一个闸机。

闸机虽然有一个 `scp` 标识，但它在不同车站之间并不唯一。我们可以改用 `scp`、`ca`（车站内的闸机房标识）与 `unit`（车站的远程单元 ID）的组合来识别具体闸机。

要计算每个闸机的进出人数，需要[窗口函数](https://clickhouse.com/docs/en/sql-reference/window-functions)。下面的查询为每一行计算 `entries_change` 和 `exits_change` 列。

```sql
WITH 1000 AS threshold_per_hour
SELECT
    *,
    any(date_time) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_date_time,
    any(entries) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_entries,
    any(exits) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_exits,
    dateDiff('hour', p_date_time, date_time) AS hours,
    if((entries < p_entries) OR (((entries - p_entries) / if(hours > 0, hours, 1)) > threshold_per_hour), 0, entries - p_entries) AS entries_change,
    if((exits < p_exits) OR (((exits - p_exits) / if(hours > 0, hours, 1)) > threshold_per_hour), 0, exits - p_exits) AS exits_change
FROM subway_transits_2014_2022_v1
ORDER BY
    ca ASC,
    unit ASC,
    scp ASC,
    date_time ASC
```

关于这条查询，有几个要点：

* 我们按 `ca`、`unit`、`scp`、`date_time`（升序）排序。这确保每个闸机的行按时间递增顺序一起处理，从而能算出差值。
* 函数用 `PARTITION BY ca, unit, scp` 为每个闸机建一个窗口。每个窗口内数据同样按时间递增排序。`ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` 子句用来附加 `p_entries` 与 `p_exits` 列，它们含有每一行上一行的进出值。上一行的时间被记在 `p_date_time` 里。
* `entries_change` 与 `exits_change` 列分别含有进出值相对上一次的变化量。重要的是：如果变化为负，我们返回 0，把它当作回绕。此外，对数据的分析揭示了**显著的异常值**——变化量会高得不合实际，比如一小时内有一万人通过某个闸机。如果变化超过每小时 N（这里是 1000）的阈值，我们也返回 0 以过滤掉这些值。选择这个阈值是基于一小时内现实中有多少人能通过闸机（[每分钟 10–15 人](https://www.turnstiles.us/turnstile-passthrough-rates-how-many-people-can-pass-per-minute/)）。这个做法并不完美，考虑历史趋势的更精细方法也是可能的。

### 挑战 2：缺失/不一致的站点名

虽然每年的数据集都用同一套 schema，但 [2022 年的数据集](https://data.ny.gov/Transportation/MTA-Subway-Turnstile-Usage-Data-2022/k7j9-jnct/about_data)缺了站点名。

```sql
SELECT toYear(date_time) AS year
FROM mta.subway_transits_2014_2022_v1
WHERE station = ''
GROUP BY year

   ┌─year─┐
1. │ 2022 │
   └──────┘

1 row in set. Elapsed: 0.016 sec. Processed 10.98 million rows, 54.90 MB (678.86 million rows/s., 3.39 GB/s.)
Peak memory usage: 98.99 MiB.
```

为了让这份数据更好用，理想做法是基于"唯一闸机 ID → 站点名"的映射（用更早年份的数据填充）把 2022 年的站点名补上。

然而，如果分析一下站点名，就会发现它们很少一致，哪怕是同一个闸机！例如 "avenue" 时而写作 `AV`、时而写作 `AVE`，看起来就导致同一个车站出现多条记录。

```sql
SELECT DISTINCT station
FROM subway_transits_2014_2022_v1
WHERE station LIKE '%AV%'
ORDER BY station ASC
LIMIT 10
FORMAT PrettyCompactMonoBlock

┌─station──────┐
│ 1 AV         │
│ 1 AVE        │
│ 138 ST-3 AVE │
│ 14 ST-6 AVE  │
│ 149 ST-3 AVE │
│ 18 AV        │
│ 18 AVE       │
│ 2 AV         │
│ 2 AVE        │
│ 20 AV        │
└──────────────┘

10 rows in set. Elapsed: 0.024 sec. Processed 36.20 million rows, 41.62 MB (1.53 billion rows/s., 1.75 GB/s.)
Peak memory usage: 26.68 MiB.
```

如果能建立"闸机 → 站点名"的映射，我们就可以通过一致地挑选其中一个名字（例如总是取最长的那个）并重映射所有数据，来解决这类简单问题。注意这解决不了更复杂的映射，比如把 '42 ST-TIMES SQ' 和 'TIMES SQ-42 ST' 都映射成 "TIMES SQ"。这些暂时可以留到查询时处理。

我们可以用一个字典来保存这层映射。这个内存结构允许用 `(ca, unit, scp)` 元组查询站点名。下面的查询填充这个字典，为每个闸机选出最长的站点名。后者是通过 `groupArrayDistinct` 函数为每个 `(ca, unit, scp)` 生成一个去重的站点名列表实现的。然后按长度排序，取第一条（最长的）。

```sql
CREATE DICTIONARY station_names
(
`ca` String,
`unit` String,
`scp` String,
`station_name` String
)
PRIMARY KEY (ca, unit, scp)
SOURCE(CLICKHOUSE(QUERY $query$
   SELECT
       ca,
       unit,
       scp,
       arrayReverseSort(station -> length(station), groupArrayDistinct(station))[1] AS station_name
   FROM subway_transits_2014_2022_v1
   WHERE station != ''
   GROUP BY
       ca,
       unit,
       scp
$query$))
LIFETIME(MIN 0 MAX 0)
LAYOUT(complex_key_hashed())
```

> 关于字典的更多细节，包括可用的类型与配置方式，见字典文档。

我们可以用 `dictGet` 函数高效地取某个站点名。例如：

```sql
SELECT dictGet(station_names, 'station_name', ('R148', 'R033', '01-04-01'))

┌─name───────────┐
│ 42 ST-TIMES SQ │
└────────────────┘

1 row in set. Elapsed: 0.001 sec.
```

> 注意字典第一次被调用时请求可能较慢，这取决于数据是在创建时主动加载还是在首次请求时惰性加载。这可以通过 [dictionaries_lazy_load](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#dictionaries_lazy_load) 配置。

### 合并方案，得到最终数据

现在可以把窗口函数与字典查询组合起来，产出数据的最终版本。思路很简单：对 v1 表执行一条同时用到窗口函数与 `dictGet` 的查询，把结果插入一张新表。最终表结构：

```sql
CREATE TABLE mta.subway_transits_2014_2022_v2
(
    `ca` LowCardinality(String),
    `unit` LowCardinality(String),
    `scp` LowCardinality(String),
    `line_names` Array(LowCardinality(String)),
    `division` LowCardinality(String),
    `date_time` DateTime,
    `description` LowCardinality(String),
    `entries` UInt32,
    `exits` UInt32,
    `station` LowCardinality(String),
    `entries_change` UInt32,
    `exits_change` UInt32
)
ENGINE = MergeTree
ORDER BY (ca, unit, scp, date_time)
```

用一次 `INSERT INTO SELECT`：

```sql
INSERT INTO mta.subway_transits_2014_2022_v2 WITH 2000 AS threshold_per_hour  SELECT
   ca, unit, scp, line_names, division, date_time, description, entries, exits,
   dictGet(station_names, 'station_name', (ca, unit, scp)) as station,
   entries_change, exits_change
FROM
(
  SELECT
       *,
       any(date_time) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_date_time,
       any(entries) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_entries,
       any(exits) OVER (PARTITION BY ca, unit, scp ORDER BY date_time ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS p_exits,
       dateDiff('hour', p_date_time, date_time) AS hours,
       if((entries < p_entries) OR (((entries - p_entries) / if(hours > 0, hours, 1)) > threshold_per_hour), 0, entries - p_entries) AS entries_change,
       if((exits < p_exits) OR (((exits - p_exits) / if(hours > 0, hours, 1)) > threshold_per_hour), 0, exits - p_exits) AS exits_change
   FROM subway_transits_2014_2022_v1
   ORDER BY
       ca ASC,
       unit ASC,
       scp ASC,
       date_time ASC

) SETTINGS max_insert_threads=16

0 rows in set. Elapsed: 24.305 sec. Processed 94.88 million rows, 2.76 GB (3.90 million rows/s., 113.67 MB/s.)
```

我们的最终表：

```sql
SELECT *
FROM mta.subway_transits_2014_2022_v2
LIMIT 1
FORMAT Vertical

Row 1:
──────
ca:             A002
unit:           R051
scp:            02-00-00
line_names:     ['4','5','6','N','Q','R']
division:       BMT
date_time:      2014-01-02 03:00:00
description:    REGULAR
entries:        4469306
exits:          1523801
station:        LEXINGTON AVE
entries_change: 0
exits_change:   0

1 rows in set. Elapsed: 0.005 sec.
```

{{< figure src="/images/posts/clickhouse/blog-0289-clickhouse-mta-data-challenge-subway-transits-demo/01-flow.svg" caption="清洗链路：原始 TSV 经 S3 直读推断 schema 落入 raw 表，第一次 INSERT 做类型收紧与线路分词得到 v1，第二次 INSERT 用窗口函数求差分并用字典补站点名，产出 v2。" >}}

## MTA 交通数据集的示例查询

下面这些查询可以直接在 ClickHouse playground 里运行。我们为每条查询都准备了默认图表，方便你上手。

**如果你想为 MTA 数据集或其他数据集建议更多查询或改进，欢迎随时在[这个 demo 的仓库](https://github.com/ClickHouse/sql.clickhouse.com)提 issue。**

先确认最热门的车站与官方数字是否吻合。比如用 2018 年的数据：

```sql
SELECT
    station,
    sum(entries_change) AS total_entries,
    formatReadableQuantity(total_entries) AS total_entries_read
FROM mta.subway_transits_2014_2022_v2
WHERE toYear(date_time) = '2018'
GROUP BY station
ORDER BY sum(entries_change) DESC
LIMIT 10
```

![query_1.png](https://clickhouse.com/uploads/query_1_cb5c5d11bc.png)

结果质量同时受两方面影响：数据本身极其嘈杂，以及我们剔除异常值所用的方法。不过这些数字看起来与 [MTA 公布的宏观数字](https://new.mta.info/agency/new-york-city-transit/subway-bus-ridership-2022)是一致的。另外要注意，某些车站的入口在我们的数据里是分开的，比如时代广场市就有 '42 ST-TIMES SQ' 和 'TIMES SQ-42 ST' 两个站名，我们把它归到 'TIMES SQ'。这个清理我们留作待办，目前是在查询时用条件判断解决。

如果看全时段内前 10 大车站的客流，COVID 带来的下滑非常明显：

```sql
SELECT
    station,
    toYear(date_time) AS year,
    sum(entries_change) AS total_entries
FROM mta.subway_transits_2014_2022_v2
WHERE station IN (
    SELECT station
    FROM mta.subway_transits_2014_2022_v2
    GROUP BY station
    ORDER BY sum(entries_change) DESC
    LIMIT 10
)
GROUP BY
    year,
    station
ORDER BY year ASC
```

![query_2.png](https://clickhouse.com/uploads/query_2_cd8cd4544f.png)

尽管做了努力，这份数据仍然非常嘈杂。有明显异常需要进一步处理——我们很欢迎关于方法的建议。反过来说，2022 年的交通数据看起来可靠得多、质量也更高。我们也把它加载进了 `transit_data` 表，并提供了若干示例查询。

用这份数据，我们可以观察日常通勤模式，看哪些车站在哪个高峰时段最繁忙：

```sql
SELECT
    station_complex,
    toHour(hour_of_day) AS hour,
    CAST(avg(total_entries), 'UInt64') AS avg_entries
FROM
(
    SELECT
        toStartOfHour(transit_timestamp) AS hour_of_day,
        station_complex,
        sum(ridership) AS total_entries
    FROM mta.transit_data
    WHERE toDayOfWeek(transit_timestamp) <= 5
    GROUP BY
        station_complex,
        hour_of_day
)
GROUP BY
    hour,
    station_complex
ORDER BY
    hour ASC,
    avg_entries DESC
LIMIT 3 BY hour
```

![query_3.png](https://clickhouse.com/uploads/query_3_571e11865d.png)

我们也可以很容易地比较周末与工作日的客流。这会凸显出一年中某些显而易见的时间点，例如 7 月 4 日，那天通勤客流显著下降。

```sql
SELECT
    toStartOfWeek(transit_timestamp) AS week,
    'weekday' AS period,
    sum(ridership) AS total
FROM mta.transit_data
WHERE toDayOfWeek(transit_timestamp) <= 5
GROUP BY week
ORDER BY week ASC
UNION ALL
SELECT
    toStartOfWeek(transit_timestamp) AS week,
    'weekend' AS period,
    sum(ridership) AS total
FROM mta.transit_data
WHERE toDayOfWeek(transit_timestamp) > 5
GROUP BY week
ORDER BY week ASC
```

![query_4.png](https://clickhouse.com/uploads/query_4_07bce635ab.png)

## 结论

我们在 MTA 挑战上做得很开心（至少是清洗数据时能有的那种开心），希望我们的工作能让大家更容易地对这些数据做一些有趣的分析。

如果你写出了任何查询（和图表），我们很想看到你把它们分享到[这个 demo 仓库](https://github.com/ClickHouse/sql.clickhouse.com)。

## 总结

- **数据工程的瓶颈往往在"理解字段语义"，不在查询性能**。9890 万行的加载只用了 39 秒；真正花时间的是搞清楚 `entries` 是里程表式的累计值、`scp` 不唯一、站点名有多种写法。
- **累计计数必须转成增量才能用**。用 `PARTITION BY ca, unit, scp ORDER BY date_time` 加 `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` 求前后差，是这类"仪表读数"数据的标准解法。
- **异常值过滤的阈值要有物理依据**。每小时 1000 人的上限来自"闸机每分钟可过 10–15 人"这个现实约束；没有依据的阈值只是另一种噪声源。
- **`LowCardinality` 与正确的排序键是规模上去之后的收益来源**。基数只有 762/476/579 的字符串列改用字典编码，压缩率和扫描速度都会明显改善；`ORDER BY (station, date_time)` 让按站按时的查询能跳过大部分数据。
- **清洗的残留问题要如实标注而不是掩盖**。四小时上报粒度决定了分钟级结论不可靠，时代广场的双入口也仍在查询时用条件判断处理——把边界写清楚，别人复现时才不会误解数字。

> 💡 **译注**：为什么这些闸机数据必须做"差分"而不能直接 `sum(entries)`？因为 `entries` 是**累计寄存器值**，和汽车里程表一样只会往上涨（偶尔溢出归零）。直接把每天的读数加起来，等于把里程表读数当行驶距离累加，结果会大出好几个数量级。正确做法是对每个闸机按时间排序，用当前读数减去上一次读数，得到这一区间的实际增量——这正是窗口函数那段 SQL 在做的事。也正因为如此，任何"负增量"都只能解释为计数器重置或溢出，丢弃（置 0）比保留更安全。
