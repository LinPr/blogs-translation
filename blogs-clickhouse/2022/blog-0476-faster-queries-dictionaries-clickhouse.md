# 用字典加速查询

> 原文标题：Using Dictionaries to Accelerate Queries
> 原文链接：https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse
> 发布日期：2022-12-07
> 原文作者：Dale McDiarmid

---

## 核心要点

- 在 ClickHouse Cloud 里刚开放的 **Dictionaries** 可以把小维表常驻内存，用 `dictGet` 取属性，从而绕开 ClickHouse 的一个已知限制：JOIN 不参与执行顺序优化，它总是在 `WHERE` 过滤和聚合之前执行。
- 同一份 NOAA 气象数据，把 `name`/`location` 反规范化到事实表上做 `substring(station_id,1,2)='PO'` 过滤要扫 **10.8 亿行 / 7.46 GB / 0.259 秒**；改成 `station_id IN (子查询)` 后降到 **52.2 万行 / 6.64 MB / 0.009 秒**。
- 若改用 `INNER JOIN stations` 补属性，则退回全表扫描：**10.8 亿行 / 14.06 GB / 0.488 秒**——比反规范化版本还慢。
- 用字典版本（子查询 + `dictGet`）只需 **0.012 秒**；在更复杂的滑雪场查询上，从 **0.673 秒**降到 **0.170 秒**，快了一倍多。
- 反面案例同样重要：把 `elevation > 1800` 换成 `dictGet(..., 'elevation', station_id) > 1800` 会**变慢**，因为逐行查字典比让有序列走 `PREWHERE` 更贵。
- `LAYOUT` 选择遵循一条主线：键空间稠密且单调递增用 `flat`（上限 50 万条），否则用 `hashed_array`（省内存）或 `hashed`（属性少时更快），键不是 UInt64 就用 `complex_key_*` 变体。

## 导读

这篇文章回答的是一个具体问题：在 ClickHouse 里遇到 JOIN 性能瓶颈时，字典到底能帮上多少忙、又在什么时候帮倒忙。作者用 100 多年 NOAA 气象记录做例子，把同一目标（查葡萄牙的最高气温、以及最靠近雪场的站点）用四种写法跑了一遍——反规范化、`IN` 子查询、`INNER JOIN`、字典——并把每一次的执行时间和扫描字节数列出来对照。结论是字典的价值不在于「比 JOIN 快」这个笼统判断，而在于它能让你保住子查询带来的主键裁剪，只把「最后几行缺的属性」用小字典补齐。更值得注意的是作者亲手推翻了一个看似聪明的优化，说明了什么时候该老老实实用 ClickHouse 原生的列和索引。

---

## 引言

几个月前我们发过一篇[探索真实世界超大数据集](https://clickhouse.com/blog/real-world-data-noaa-climate-data)的文章，聚焦 ClickHouse 里 100 多年的气象记录。由于我们最近在 ClickHouse Cloud 中启用了[字典（Dictionaries）](https://clickhouse.com/docs/en/sql-reference/dictionaries/)，本文就借这个机会提醒用户字典在加速查询上的威力——尤其是那些含 JOIN 的查询——并附上一些使用技巧。

**想在 ClickHouse Cloud 里试试字典？[立刻开始](https://clickhouse.cloud/signUp?loc=blog)，30 天 300 美元免费额度。**

此外，本文所有例子都可以在我们的 [play.clickhouse.com](https://sql.clickhouse.com) 环境里复现（见 `blogs` 数据库）。或者，如果你想更深入地研究这份数据集，ClickHouse Cloud 是个不错的起点——用免费试用起一个集群、把数据加载进去，基础设施交给我们，你专心查询就行。

## 快速回顾

对刚接触这份气象数据集的人，我们最初的建表语句是这样：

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
   `name` LowCardinality(String)
) ENGINE = MergeTree() ORDER BY (station_id, date)
```

每一行代表某个气象站在某个时间点的观测值——完整的列说明见我们的[原文章](https://clickhouse.com/blog/real-world-data-noaa-climate-data)。[原始数据集](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#summary-of-the-day-format)里并没有站点 `name`、`elevation`、`location` 的概念，每行只有一个 `station_id`。为了让查询简单，我们当初从 [stations.txt](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#format-of-ghcnd-stationstxt-file) 把这些信息反规范化到了每一行上，以确保每条观测都有地理位置和站点名。利用 `station_id` 前两位代表国家代码这一事实，只要知道前缀就能用 [substring](https://clickhouse.com/docs/en/sql-reference/functions/string-functions/#substrings-offset-length-mids-offset-length-substrs-offset-length) 函数找出某个国家的最高气温前 5 名。比如葡萄牙：

```sql
SELECT
    tempMax / 10 AS maxTemp,
    station_id,
    date,
    location,
    name
FROM noaa
WHERE substring(station_id, 1, 2) = 'PO'
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─location──────────┬─name───────────┐
│    45.8 │ PO000008549 │ 1944-07-30 │ (-8.4167,40.2)    │ COIMBRA        │
│    45.4 │ PO000008562 │ 2003-08-01 │ (-7.8667,38.0167) │ BEJA           │
│    45.2 │ PO000008562 │ 1995-07-23 │ (-7.8667,38.0167) │ BEJA           │
│    44.5 │ POM00008558 │ 2003-08-01 │ (-7.9,38.533)     │ EVORA/C. COORD │
│    44.2 │ POM00008558 │ 2022-07-13 │ (-7.9,38.533)     │ EVORA/C. COORD │
└─────────┴─────────────┴────────────┴───────────────────┴────────────────┘

5 rows in set. Elapsed: 0.259 sec. Processed 1.08 billion rows, 7.46 GB (4.15 billion rows/s., 28.78 GB/s.)
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=GIKBNUA8S14RNEJ2SXU4IJ)

遗憾的是，这条查询需要全表扫描，因为它用不上我们的[主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro) `(station_id, date)`。

## 改进数据模型

社区成员很快提出了一个简单的优化：减少从磁盘读取的数据量，从而改善上面这条查询的响应时间。做法是跳过反规范化，把 `station_id` 单独存进一张表，再把查询改成一个简单的子查询。

先为读者回顾一下这个建议。下面我们创建一张 `stations` 表，并用 `url` 函数通过 HTTP 直接把数据插入进去。

```sql
CREATE TABLE stations
(
    `station_id` LowCardinality(String),
    `country_code` LowCardinality(String),
    `state` LowCardinality(String),
    `name` LowCardinality(String),
    `lat` Float64,
    `lon` Float64,
    `elevation` Float32
)
ENGINE = MergeTree
ORDER BY (country_code, station_id)

INSERT INTO stations
SELECT
    station_id,
    substring(station_id, 1, 2) AS country_code,
    trimBoth(state) AS state,
    name,
    lat,
    lon,
    elevation
FROM url('https://noaa-ghcn-pds.s3.amazonaws.com/ghcnd-stations.txt', Regexp, 'station_id String, lat Float64, lon Float64, elevation Float32, state String, name String')
SETTINGS format_regexp = '^(.{11})\\s+(\\-?\\d{1,2}\\.\\d{4})\\s+(\\-?\\d{1,3}\\.\\d{1,4})\\s+(\\-?\\d*\\.\\d*)\\s+(.{2})\\s(.*?)\\s{2,}.*$'

0 rows in set. Elapsed: 1.781 sec. Processed 123.18 thousand rows, 7.99 MB (69.17 thousand rows/s., 4.48 MB/s.)
```

正如我们在原文章里提到的，`stations.txt` 格式并不规整，所以我们用 `Regexp` 类型来解析出各字段值。

现在假设我们的 `noaa` 表不再有 `location`、`elevation`、`name` 三个字段。那么查葡萄牙最高气温前 5 名的查询现在*几乎*可以用一个子查询解决：

```sql
SELECT
    tempMax / 10 AS maxTemp,
    station_id,
    date,
    location,
    name
FROM noaa
WHERE station_id IN (
    SELECT station_id
    FROM stations
    WHERE country_code = 'PO'
)
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─location──────────┬─name───────────┐
│    45.8 │ PO000008549 │ 1944-07-30 │ (-8.4167,40.2)    │ COIMBRA        │
│    45.4 │ PO000008562 │ 2003-08-01 │ (-7.8667,38.0167) │ BEJA           │
│    45.2 │ PO000008562 │ 1995-07-23 │ (-7.8667,38.0167) │ BEJA           │
│    44.5 │ POM00008558 │ 2003-08-01 │ (-7.9,38.533)     │ EVORA/C. COORD │
│    44.2 │ POM00008558 │ 2022-07-13 │ (-7.9,38.533)     │ EVORA/C. COORD │
└─────────┴─────────────┴────────────┴───────────────────┴────────────────┘

5 rows in set. Elapsed: 0.009 sec. Processed 522.48 thousand rows, 6.64 MB (59.81 million rows/s., 760.45 MB/s.)
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=61NDTT5XYXTZEBTVKMN5W2)

这更快，因为子查询用上了 `stations` 表的 `country_code` 主键。更进一步，父查询也能利用自己的主键。只需读取这些列的更小范围、从而从磁盘读取更少数据，就抵消掉了任何 join 成本。正如社区成员指出的那样，在这个场景里保持数据反规范化是有利的。

不过这里有个问题——我们在依赖 `location` 和 `name` 已经被反规范化到气象数据上。假设我们并没有这么做，为了避免去重、并遵循「保持规范化、把维表单独放在 `stations` 表里」的原则，我们就需要一个完整的 join（现实中我们大概还是会保留 `location` 和 `name` 的反规范化，并接受存储成本）：

```sql
SELECT
    tempMax / 10 AS maxTemp,
    station_id,
    date,
    stations.name AS name,
    (stations.lat, stations.lon) AS location
FROM noaa
INNER JOIN stations ON noaa.station_id = stations.station_id
WHERE stations.country_code = 'PO'
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─name───────────┬─location──────────┐
│    45.8 │ PO000008549 │ 1944-07-30 │ COIMBRA        │ (40.2,-8.4167)    │
│    45.4 │ PO000008562 │ 2003-08-01 │ BEJA           │ (38.0167,-7.8667) │
│    45.2 │ PO000008562 │ 1995-07-23 │ BEJA           │ (38.0167,-7.8667) │
│    44.5 │ POM00008558 │ 2003-08-01 │ EVORA/C. COORD │ (38.533,-7.9)     │
│    44.2 │ POM00008558 │ 2022-07-13 │ EVORA/C. COORD │ (38.533,-7.9)     │
└─────────┴─────────────┴────────────┴────────────────┴───────────────────┘

5 rows in set. Elapsed: 0.488 sec. Processed 1.08 billion rows, 14.06 GB (2.21 billion rows/s., 28.82 GB/s.)
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=W7QQFHSZVARIBM8FLCJFJF)

遗憾的是，这比我们之前的反规范化方案更慢，因为它需要全表扫描。原因可以看[我们的文档](https://clickhouse.com/docs/en/sql-reference/statements/select/join/#performance)：

> 执行 JOIN 时，它相对于查询其他阶段的执行顺序并没有优化。join（在右表中做查找）是在 `WHERE` 过滤之前、聚合之前执行的。

文档也把字典列为一种可能的解决方案。既然数据现在是规范化的，我们就来演示如何用字典改善这条查询的性能。

> 💡 **译注**：那句「join 在 `WHERE` 之前执行」是理解全文的关键。ClickHouse 的 join 是「先构建右表哈希表、再拿左表每一行去探测」，并不会因为右表 `country_code = 'PO'` 只命中几十个站点就少扫左表——左表 `noaa` 依然要整表流过 join。而 `IN` 子查询不同：它先把右表算成一个明确的 `station_id` 集合，这个集合随后可以作为左表的索引条件去裁剪 granule。所以「字典比 join 快」的准确表述是：**字典允许你把裁剪做完之后再补属性**，而 join 会在裁剪发生之前就把数据拉齐。

## 创建字典

字典为我们提供了数据的内存键值对表示，并针对低延迟的查找查询做了优化。我们可以利用这个结构来普遍地提升查询性能，其中 JOIN 尤其受益——尤其是当 JOIN 的一侧是能放进内存的查找表时。

### 选择数据源与键

在 ClickHouse Cloud 中，字典本身目前可以从两种来源填充：本地 ClickHouse 表与 HTTP URL\*。字典的内容随后可以配置成周期性重新加载，以反映源数据的变化。

> \* 我们预计未来会把 OSS 版支持的其他数据源也扩展进来。

下面我们用 `stations` 表作为数据源来创建字典。

```sql
CREATE DICTIONARY stations_dict
(
 `station_id` String,
 `state` String,
 `country_code` String,
 `name` String,
 `lat` Float64,
 `lon` Float64,
 `elevation` Float32
)
PRIMARY KEY station_id
SOURCE(CLICKHOUSE(TABLE 'stations'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(complex_key_hashed_array())
```

这里的 `PRIMARY KEY` 是 `station_id`，直观上它代表执行查找所依据的列。值必须唯一，也就是说主键相同的行会被去重。其余列代表属性。你可能注意到我们把 location 拆成了 `lat` 和 `lon`，因为 `Point` 类型目前还不支持作为字典的属性类型。`LAYOUT` 和 `LIFETIME` 就不那么直观了，需要解释一下。

注意：在 ClickHouse Cloud 中，字典会自动在所有节点上创建。对 OSS 版而言，若使用 [Replicated](https://clickhouse.com/docs/en/engines/database-engines/replicated/) 数据库就能获得相同行为。其他配置则需要手工在所有节点上创建字典，或使用 [ON CLUSTER](https://clickhouse.com/docs/en/sql-reference/distributed-ddl) 子句。

### 选择 Layout

字典的 layout 控制它如何存放在内存中，以及主键的索引策略。每种 layout 各有优缺点。

[`flat`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#flat) 类型会分配一个数组，条目数等于最大的键值，例如最大值是 100k，数组就会有 100k 个条目。这非常适合源数据里主键单调递增的情况。在这种场景下它内存极其紧凑，并且访问速度比基于哈希的替代方案**快 4-5 倍**——只需要做一次简单的数组偏移查找。但它的限制是键的大小不能超过 500k——虽然可以通过 [`max_array_size`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#flat) 设置调整。而且在键稀疏分布、量又大的情况下，它天然效率较低，会浪费内存。

如果你有非常多的条目、键值很大、和/或值分布稀疏，那么 [`flat`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#flat) layout 就不太理想了。这时我们通常会推荐基于哈希的字典——具体说是 [`hashed_array`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#dicts-external_dicts_dict_layout-hashed-array) 字典，它可以高效支持数百万条目。这种 layout 比 [`hashed`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#dicts-external_dicts_dict_layout-hashed) layout 更省内存，速度也几乎一样快。它用哈希表结构存放主键，值则提供指向各属性专属数组的偏移位置。这与 [`hashed`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#dicts-external_dicts_dict_layout-hashed) layout 形成对照：后者虽然稍快，但需要为每个属性各分配一张哈希表，从而消耗更多内存。因此在多数情况下我们推荐 [`hashed_array`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#dicts-external_dicts_dict_layout-hashed-array) layout——不过如果你只有少数几个属性，也应该试试 [`hashed`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#dicts-external_dicts_dict_layout-hashed)。

上述所有类型还都要求键可以转换成 `UInt64`。如果不能，比如键是字符串，我们就可以使用哈希字典的复杂变体：[`complex_key_hashed`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#complex-key-hashed) 与 [`complex_key_hashed_array`](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout/#complex-key-hashed-array)，其余规则与上面相同。

我们尝试用下面这张流程图来固化上述逻辑，帮你（在大多数情况下）选对 layout：

![choosing_layout.png](https://clickhouse.com/uploads/choosing_layout_c187d7c55d.png)

对我们的数据来说，主键是字符串 `country_code`，因此选择 `complex_key_hashed_array` 类型，毕竟我们的字典在每种情况下都至少有三个属性。

注意：`hashed` 与 `complex_key_hashed` layout 还有稀疏变体。这种 layout 的目标是通过把主键分组、并在组内递增一个范围来实现常数时间操作。我们很少推荐这种 layout，它只在你只有一个属性时才高效。虽然操作是常数时间，但实际的常数通常高于非稀疏变体。最后，ClickHouse 还提供 [polygon](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-polygon/) 和 [ip_trie](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-layout#ip_trie) 等专用 layout。前者我们已经在[原博客](https://clickhouse.com/blog/real-world-data-noaa-climate-data)里探索过，其余的留待后续文章，因为它们属于更高级的场景。

### 选择 lifetime

上面字典的 DDL 也点出了需要为字典指定 `LIFETIME`。它规定了字典应当以多高的频率重新读取数据源来刷新。可以用秒数指定，也可以写成区间，例如 `LIFETIME(300)` 或 `LIFETIME(MIN 300 MAX 360)`。后一种情况下，取值会在区间内均匀随机地选一个时间点。这样当有多台服务器在更新时，字典数据源上的负载就能分摊开。我们例子里用的 `LIFETIME(MIN 0 MAX 0)` 表示字典内容永不更新——在我们的场景里是合适的，因为数据是静态的。

> 💡 **译注**：这里有个容易照抄出问题的细节。`LIFETIME(MIN 0 MAX 0)` 只在源数据静态（比如从打包文件里一次性导入的维表）时才是对的。如果字典的源是一张会被写入的表，写成 0 就意味字典永远停在创建后第一次加载的那一版，查询会一直命中旧值，而且不会有任何报错。正确写法是给一个刷新区间，或者用下面提到的 `invalidate_query` 让 ClickHouse 每次只重新拉取真正变过的部分。

如果你的数据在变化、需要周期性重新加载，这个行为可以通过 [invalidate_query](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-lifetime) 参数来控制，它会返回一行。如果这一行的值在两次更新周期之间变了，ClickHouse 就知道数据必须重新抓取。这个返回值可以是时间戳，也可以是行数。还有更多选项可以保证只加载自上次更新以来变化的数据——用法的例子见我们的[文档](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-lifetime)里 `update_field` 的说明。

## 使用字典

虽然字典已经建好，但还需要一条查询把数据加载进内存。最简单的两种做法是：发一条简单的 [`dictGet`](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull) 查询取单个值（顺带把数据集加载进字典），或者显式执行 `SYSTEM RELOAD DICTIONARY` 命令。

```sql
SYSTEM RELOAD DICTIONARY stations_dict

0 rows in set. Elapsed: 0.561 sec.

SELECT dictGet(stations_dict, 'state', 'CA00116HFF6')

┌─dictGet(stations_dict, 'state', 'CA00116HFF6')─┐
│ BC                                             │
└────────────────────────────────────────────────┘

1 row in set. Elapsed: 0.001 sec.
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=CSFKIYZ88AJGRHVNXRYYI3)

上面的 [`dictGet`](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull) 例子取的是站点 `CA00116HFF6` 的 `state` 值。

回到我们最初的 join 查询，我们可以把子查询恢复回来，只在 `location` 和 `name` 字段上使用字典。

```sql
SELECT
    tempMax / 10 AS maxTemp,
    station_id,
    date,
    (dictGet(stations_dict, 'lat', station_id), dictGet(stations_dict, 'lon', station_id)) AS location,
    dictGet(stations_dict, 'name', station_id) AS name
FROM noaa
WHERE station_id IN (
    SELECT station_id
    FROM stations
    WHERE country_code = 'PO'
)
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─location──────────┬─name───────────┐
│    45.8 │ PO000008549 │ 1944-07-30 │ (40.2,-8.4167)    │ COIMBRA        │
│    45.4 │ PO000008562 │ 2003-08-01 │ (38.0167,-7.8667) │ BEJA           │
│    45.2 │ PO000008562 │ 1995-07-23 │ (38.0167,-7.8667) │ BEJA           │
│    44.5 │ POM00008558 │ 2003-08-01 │ (38.533,-7.9)     │ EVORA/C. COORD │
│    44.2 │ POM00008558 │ 2022-07-13 │ (38.533,-7.9)     │ EVORA/C. COORD │
└─────────┴─────────────┴────────────┴───────────────────┴────────────────┘

5 rows in set. Elapsed: 0.012 sec. Processed 522.48 thousand rows, 6.64 MB (44.90 million rows/s., 570.83 MB/s.)
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=2APN6W2QFMGF4EVYIMWCC3)

这就好多了！关键在于我们能够利用子查询带来的优化，享受它用上 `country_code` 主键的好处。父查询随后能把 `noaa` 表的读取限制在那些返回的 station id 上，同样利用它的主键把数据读取量降到最低。最后，`dictGet` 只需要对最终的 5 行执行，用来取 `name` 和 `location`。我们把这条路径可视化如下：

{{< figure src="/images/posts/clickhouse/blog-0476-faster-queries-dictionaries-clickhouse/01-flow.svg" caption="子查询先用 stations 的 country_code 主键裁出 station_id 集合，父查询用同一集合裁 noaa 的扫描范围，最后只对结果里的 5 行用 dictGet 从内存字典补齐 name 和 location。" >}}

有经验的字典用户可能会想试试别的写法。比如我们可以：

- 去掉子查询，改用 `dictGet(stations_dict, 'country_code', station_id) = 'PO'` 过滤。这样[并不会更快](https://sql.clickhouse.com?query_id=NJM1DPH69PXZYW6XA5TUKX)（大约 0.5 秒），因为每个站都要做一次字典查找。下面我们看一个类似的例子。
- 利用字典可以像表一样用在 JOIN 子句里这一特性（见下文）。这会遇到和上一个提案相同的难题，性能相当。

我们当然欢迎任何改进！

### 更复杂一点的场景

回想我们原博客里的最后一条查询：

> 用一份美国滑雪场及其各自位置的清单，把它们与过去 5 年内任一月降雪量最多的 1000 个气象站做 join。按 geoDistance 排序这个 join 结果，并把结果限制在距离小于 20km 的记录上，我们为每个滑雪场选出排名第一的结果，再按总降雪量排序。注意我们还把滑雪场限制在海拔 1800m 以上，作为良好滑雪条件的粗略指标。

```sql
SELECT
    resort_name,
    total_snow / 1000 AS total_snow_m,
    resort_location,
    month_year
FROM
(
    WITH resorts AS
        (
            SELECT
                resort_name,
                state,
                (lon, lat) AS resort_location,
                'US' AS code
            FROM url('https://gist.githubusercontent.com/Ewiseman/b251e5eaf70ca52a4b9b10dce9e635a4/raw/9f0100fe14169a058c451380edca3bda24d3f673/ski_resort_stats.csv', CSVWithNames)
        )
    SELECT
        resort_name,
        highest_snow.station_id,
        geoDistance(resort_location.1, resort_location.2, station_location.1, station_location.2) / 1000 AS distance_km,
        highest_snow.total_snow,
        resort_location,
        station_location,
        month_year
    FROM
    (
        SELECT
            sum(snowfall) AS total_snow,
            station_id,
            any(location) AS station_location,
            month_year,
            substring(station_id, 1, 2) AS code
        FROM noaa
        WHERE (date > '2017-01-01') AND (code = 'US') AND (elevation > 1800)
        GROUP BY
            station_id,
            toYYYYMM(date) AS month_year
        ORDER BY total_snow DESC
        LIMIT 1000
    ) AS highest_snow
    INNER JOIN resorts ON highest_snow.code = resorts.code
    WHERE distance_km < 20
    ORDER BY
        resort_name ASC,
        total_snow DESC
    LIMIT 1 BY
        resort_name,
        station_id
)
ORDER BY total_snow DESC
LIMIT 5
```

在用字典优化它之前，我们先把包含滑雪场的那个 CTE 换成一张真实的表。这能保证数据就在我们 ClickHouse 集群本地，从而避免抓取滑雪场数据的 HTTP 延迟。

```sql
CREATE TABLE resorts
(
   `resort_name` LowCardinality(String),
   `state` LowCardinality(String),
   `lat` Nullable(Float64),
   `lon` Nullable(Float64),
   `code` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY state
```

填充这张表时，我们也顺手把 `state` 字段与 `stations` 表对齐（后面会用到）。滑雪场用的是州名，而站点用的是州代码。为了保证一致，我们可以在插入 `resorts` 表时把州名映射成州代码。这就又给了我们一个创建字典的机会——这次数据源是 HTTP。

```sql
CREATE DICTIONARY states
(
    `name` String,
    `code` String
)
PRIMARY KEY name
SOURCE(HTTP(URL 'https://gist.githubusercontent.com/gingerwizard/b0e7c190474c847fdf038e821692ce9c/raw/19fdac5a37e66f78d292bd8c0ee364ca7e6f9a57/states.csv' FORMAT 'CSVWithNames'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(COMPLEX_KEY_HASHED_ARRAY())

SELECT *
FROM states
LIMIT 2

┌─name─────────┬─code─┐
│ Pennsylvania │ PA   │
│ North Dakota │ ND   │
└──────────────┴──────┘

2 rows in set. Elapsed: 0.001 sec.
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=HKEUQL4GMCRQCMTLKDFM6I)

插入时，我们可以用 `dictGet` 函数把滑雪场的州名映射成州代码。

```sql
INSERT INTO resorts SELECT
    resort_name,
    dictGet(states, 'code', state) AS state,
    lat,
    lon,
    'US' AS code
FROM url('https://gist.githubusercontent.com/Ewiseman/b251e5eaf70ca52a4b9b10dce9e635a4/raw/9f0100fe14169a058c451380edca3bda24d3f673/ski_resort_stats.csv', CSVWithNames)

0 rows in set. Elapsed: 0.389 sec.
```

我们的原始查询现在明显简单多了。

```sql
SELECT
    resort_name,
    total_snow / 1000 AS total_snow_m,
    resort_location,
    month_year
FROM
(
    SELECT
        resort_name,
        highest_snow.station_id,
        geoDistance(lon, lat, station_location.1, station_location.2) / 1000 AS distance_km,
        highest_snow.total_snow,
        station_location,
        month_year,
        (lon, lat) AS resort_location
    FROM
    (
        SELECT
            sum(snowfall) AS total_snow,
            station_id,
            any(location) AS station_location,
            month_year,
            substring(station_id, 1, 2) AS code
        FROM noaa
        WHERE (date > '2017-01-01') AND (code = 'US') AND (elevation > 1800)
        GROUP BY
            station_id,
            toYYYYMM(date) AS month_year
        ORDER BY total_snow DESC
        LIMIT 1000
    ) AS highest_snow
    INNER JOIN resorts ON highest_snow.code = resorts.code
    WHERE distance_km < 20
    ORDER BY
        resort_name ASC,
        total_snow DESC
    LIMIT 1 BY
        resort_name,
        station_id
)
ORDER BY total_snow DESC
LIMIT 5

┌─resort_name──────────┬─total_snow_m─┬─resort_location─┬─month_year─┐
│ Sugar Bowl, CA       │        7.799 │ (-120.3,39.27)  │     201902 │
│ Donner Ski Ranch, CA │        7.799 │ (-120.34,39.31) │     201902 │
│ Boreal, CA           │        7.799 │ (-120.35,39.33) │     201902 │
│ Homewood, CA         │        4.926 │ (-120.17,39.08) │     201902 │
│ Alpine Meadows, CA   │        4.926 │ (-120.22,39.17) │     201902 │
└──────────────────────┴──────────────┴─────────────────┴────────────┘

5 rows in set. Elapsed: 0.673 sec. Processed 580.53 million rows, 4.85 GB (862.48 million rows/s., 7.21 GB/s.)
```

[在 play.clickhouse.com 运行这条查询](https://sql.clickhouse.com?query_id=GQVMWG2TB9VOFJPBRXCRPZ)

记下执行时间，看看我们还能不能进一步优化。这条查询仍然假设 `location` 已经反规范化到气象观测记录上。现在我们可以从 `stations_dict` 里读取这个字段了。这同时也方便我们取得站点的 `state`，并用它来和 `resorts` 表做 join，而不是用 `code`。这个 join 更小、希望能更快，也就是说，我们不必把所有站点与所有美国滑雪场做 join，而是只限定在同一州内的滑雪场。

我们的 `resorts` 表其实相当小（364 条）。虽然把它换成字典不太可能给这条查询带来真正的性能收益，但考虑到它的体量，这大概是更合理的存储方式。如前所述，我们选 `resort_name` 作为主键，因为它必须唯一。

```sql
CREATE DICTIONARY resorts_dict
(
    `state` String,
    `resort_name` String,
    `lat` Nullable(Float64),
    `lon` Nullable(Float64)
)
PRIMARY KEY resort_name
SOURCE(CLICKHOUSE(TABLE 'resorts'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(COMPLEX_KEY_HASHED_ARRAY())
```

现在我们改动查询，尽可能用上 `stations_dict`，并在 `resorts_dict` 上做 join。注意我们仍然在 `state` 列上 join，尽管它在 `resorts` 字典里并不是主键。这种情况下我们用的是 JOIN 语法，字典会像表一样被扫描。

```sql
SELECT
    resort_name,
    total_snow / 1000 AS total_snow_m,
    resort_location,
    month_year
FROM
(
    SELECT
        resort_name,
        highest_snow.station_id,
        geoDistance(resorts_dict.lon, resorts_dict.lat, station_lon, station_lat) / 1000 AS distance_km,
        highest_snow.total_snow,
        (resorts_dict.lon, resorts_dict.lat) AS resort_location,
        month_year
    FROM
    (
        SELECT
            sum(snowfall) AS total_snow,
            station_id,
            dictGet(stations_dict, 'lat', station_id) AS station_lat,
            dictGet(stations_dict, 'lon', station_id) AS station_lon,
            month_year,
            dictGet(stations_dict, 'state', station_id) AS state
        FROM noaa
        WHERE (date > '2017-01-01') AND (state != '') AND (elevation > 1800)
        GROUP BY
            station_id,
            toYYYYMM(date) AS month_year
        ORDER BY total_snow DESC
        LIMIT 1000
    ) AS highest_snow
    INNER JOIN resorts_dict ON highest_snow.state = resorts_dict.state
    WHERE distance_km < 20
    ORDER BY
        resort_name ASC,
        total_snow DESC
    LIMIT 1 BY
        resort_name,
        station_id
)
ORDER BY total_snow DESC
LIMIT 5

┌─resort_name──────────┬─total_snow_m─┬─resort_location─┬─month_year─┐
│ Sugar Bowl, CA       │        7.799 │ (-120.3,39.27)  │     201902 │
│ Donner Ski Ranch, CA │        7.799 │ (-120.34,39.31) │     201902 │
│ Boreal, CA           │        7.799 │ (-120.35,39.33) │     201902 │
│ Homewood, CA         │        4.926 │ (-120.17,39.08) │     201902 │
│ Alpine Meadows, CA   │        4.926 │ (-120.22,39.17) │     201902 │
└──────────────────────┴──────────────┴─────────────────┴────────────┘

5 rows in set. Elapsed: 0.170 sec. Processed 580.73 million rows, 2.87 GB (3.41 billion rows/s., 16.81 GB/s.)
```

很好，快了不止一倍！现在敏锐的读者会注意到我们跳过了一个可能的优化：我们是不是也可以把海拔判断 `elevation > 1800` 换成字典查找，也就是 `dictGet(blogs.stations_dict, 'elevation', station_id) > 1800`，从而避免读表？实际上这会**更慢**，因为每一行都要做一次字典查找，比在有序的 elevation 数据上求值更慢——后者还能受益于该条件下推到 [PREWHERE](https://clickhouse.com/docs/en/sql-reference/statements/select/prewhere)。在这个例子里，我们恰恰受益于 `elevation` 已被反规范化。这和我们前面那条查询没有用 `dictGet` 去过滤 `country_code` 是同一个道理。

所以这里的建议是：去测！如果 [dictGet](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull) 会在表中很大比例的行上被要求执行，比如出现在某个条件里，那你可能还不如直接用 ClickHouse 原生的数据结构和索引。

## 最后的技巧

- 我们描述的这些字典 layout 完全驻留在内存中。请注意它们的用量，并对任何 layout 变更做测试。你可以用 [system.dictionaries](https://clickhouse.com/docs/en/operations/system-tables/dictionaries) 表和 `bytes_allocated` 列来跟踪它们的内存开销。这张表还有一个 `last_exception` 列，对排查问题很有用。

```sql
SELECT
    *,
    formatReadableSize(bytes_allocated) AS size
FROM system.dictionaries
LIMIT 1
FORMAT Vertical

Row 1:
──────
database:                           blogs
name:                               resorts_dict
uuid:                               0f387514-85ed-4c25-bebb-d85ade1e149f
status:                             LOADED
origin:                             0f387514-85ed-4c25-bebb-d85ade1e149f
type:                               ComplexHashedArray
key.names:                          ['resort_name']
key.types:                          ['String']
attribute.names:                    ['state','lat','lon']
attribute.types:                    ['String','Nullable(Float64)','Nullable(Float64)']
bytes_allocated:                    30052
hierarchical_index_bytes_allocated: 0
query_count:                        1820
hit_rate:                           1
found_rate:                         1
element_count:                      364
load_factor:                        0.7338709677419355
source:                             ClickHouse: blogs.resorts
lifetime_min:                       0
lifetime_max:                       0
loading_start_time:                 2022-11-22 16:26:06
last_successful_update_time:        2022-11-22 16:26:06
loading_duration:                   0.001
last_exception:
comment:
size:                               29.35 KiB
```

- 虽然 [dictGet](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull) 大概会是你最常用的字典函数，但它还有各种变体，其中 [dictGetOrDefault](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull) 和 [dictHas](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dicthas) 特别有用。另外注意还有按类型区分的函数，例如 [dictGetFloat64](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/)。
- `flat` 字典的大小限制为 50 万条。虽然这个上限可以调高，但请把它当成「该换成哈希 layout 了」的信号。
- 关于如何用 [Polygon 字典](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-polygon/)加速地理查询，我们推荐看[之前的博客文章](https://clickhouse.com/blog/real-world-data-noaa-climate-data)。

> 💡 **译注**：`bytes_allocated` 是判断字典能不能上线的第一道门槛。字典整份常驻内存，且不参与 ClickHouse 的内存配额管理，超了不会像查询那样被 spill 或拒绝，而是直接把实例推向 OOM。上面这个 364 条、29 KiB 的例子无害，但换个思路：如果打算把一个千万行的维表做成 `hashed_array` 字典，先按这个字段估算一下真实占用（注意 `load_factor` 接近 1 时还要考虑哈希表本身的空闲槽位），再决定要不要改用 `flat`，或者干脆保留成表、只在查询里 join。

## 结论

本文演示了保持数据规范化有时反而能带来更快的查询——尤其是配合字典使用时。我们给出了一些简单和更复杂的例子，说明字典在哪些地方有价值，并以一些实用技巧收尾。

## 致谢

特别感谢 [Stefan Käser](https://www.linkedin.com/in/stefan-k%C3%A4ser-344903119/) 提出用字典加速我们原文章中查询的改进方案。

## 总结

1. **ClickHouse 的 JOIN 不参与执行顺序优化**：它总在 `WHERE` 与聚合之前执行，所以拿大事实表去 join 小维表时，裁剪一点也没省下。这是字典在这个场景里真正解决的问题。
2. **最优写法是「子查询裁剪 + dictGet 补属性」**：先用维表主键把事实表的扫描范围压到最小，再只对最终结果行查字典。例子里从 0.259 秒 / 7.46 GB 降到 0.012 秒 / 6.64 MB。
3. **`dictGet` 不是免费操作**：它按行计费。把 `elevation > 1800` 换成字典查找会变慢，因为逐行查字典比让有序列走 `PREWHERE` 更贵；`country_code = 'PO'` 的过滤同理。
4. **layout 选择的经验法则**：键空间稠密且单调 → `flat`（≤50 万条，数组偏移查找，比哈希快 4–5 倍）；条目多或键稀疏 → `hashed_array`（省内存）或 `hashed`（属性少时更快）；键非 `UInt64` → `complex_key_*` 变体。
5. **`LIFETIME` 必须与源数据的可变性匹配**：静态维表用 `LIFETIME(MIN 0 MAX 0)` 没问题；源表会被写入时，若不刷新，字典会一直返回旧值且不报错。需要增量刷新时用 `invalidate_query` + `update_field`。
6. **字典全驻内存且不受查询内存配额约束**：上线前先用 `system.dictionaries` 的 `bytes_allocated` 估量，再用 `last_exception` 排查加载失败——字典加载失败在查询侧往往只表现为「查不到」，不会主动报错。
