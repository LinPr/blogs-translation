# 探索超大规模真实数据集：ClickHouse 里 100 多年的气象记录

> 原文标题：Exploring massive, real-world data sets: 100+ Years of Weather Records in ClickHouse
> 原文链接：https://clickhouse.com/blog/real-world-data-noaa-climate-data
> 发布日期：2022-09-07
> 原文作者：Dale McDiarmid & Tom Schreiber

---

## 核心要点

- 数据集来自 NOAA Global Historical Climatology Network，1900–2022 共 123 个 gz 文件、29.6 亿行；按质量标志过滤后留下 26.8 亿行，只丢 0.3%。
- 原始格式是「一行一个测量值」，需用 `anyIf` 配合 `GROUP BY` 透视成「一行一站点一天」，最终 10.76 亿行、83GB TSV、入库后 82GB。
- 单线程 `INSERT` 耗时 195 秒（约 420MB/s）；拆成 16 份并行插入降到 135 秒（约 620MB/s），已达客户端磁盘的读带宽上限，而拆分本身要 6 分 36 秒，所以这招只在文件本来就分片时划算。
- 首次查询就验证了历史纪录：最高气温 56.7 °C 出现在 1913-07-10 的加州 Furnace Creek（Greenland Ranch），10.8 亿行扫描仅 0.107 秒。
- 用 `arrayExists` + `pointInPolygon` 判定国家归属要 3388 秒；改用 Polygon 字典 + `dictGet` 后降到 14.5 秒，且性能与多边形复杂度无关（加拿大 410 个多边形与葡萄牙 17 个一样快）。
- 站点 ID 的前两个字母就是国家代码，因此 `substring(station_id, 1, 2) = 'CA'` 只需 3 秒——这是「先了解数据再写查询」省下的 5 倍。

## 导读

这是一篇把 100 多年全球气象记录搬进 ClickHouse 的完整实操记录，从下载、采样、清洗、透视、补地理位置一路做到建表入库和查询优化。它真正想演示的不是某个函数，而是一条数据工程的标准路径：先用 `clickhouse-local` 在文件上把数据揉成合适的形状，再入库；以及当查询慢下来时，如何从「换算法」而不是「加机器」的角度解决。文末用几个查询验证了历史气象纪录，并顺手把 56 分钟的地理归属查询优化到 14.5 秒。读完你既能复现整条链路，也能掌握 `anyIf` 透视、Polygon 字典这两个实用技巧。

---

![highway.jpg](https://clickhouse.com/uploads/highway_c87fa25593_a5a5d584a9.jpg)

把一个真实数据集加载进 ClickHouse，通常要走过一系列简单步骤。本文是这个系列的第一篇，我们会在其中探索这类数据集——这次用的是来自 [NOAA Global Historical Climatology Network](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn) 的 10 亿行气候数据——走一遍采样、准备、富化、加载的典型流程，再针对具体查询优化 schema。我们认为探索数据集是改进 ClickHouse 的关键一环：不仅能发现边界情况下的问题，也能识别出哪些特性会让用户的日子更好过。我们甚至用一个专门的 [GitHub 标签](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Aopen+is%3Aissue+label%3Adataset) 在主仓库里跟踪「可以拿来玩一玩」的机会。

本文源于去年为探索 NOAA 气象数据集而创建的[一个 issue](https://github.com/ClickHouse/ClickHouse/issues/22564)。这份数据存在多种格式的版本，质量参差不齐。这里我们使用[由 awslabs 分发的版本](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn)，它由众多来源的气候记录合成、合并，并经过一套统一的质量保证审查。我们重点是把数据清洗干净并加载进 ClickHouse，然后发出一些基础查询来确认[历史气象纪录](https://en.wikipedia.org/wiki/List_of_weather_records#Highest_temperatures_ever_recorded)，也会用到一些更高级的特性来插入辅助数据集。

客户端机器我们用的是 [c5ad.4xlarge](https://aws.amazon.com/ec2/instance-types/c5/)，16 核 32GB 内存。ClickHouse 跑在一台 AWS [m5d.4xlarge](https://aws.amazon.com/ec2/instance-types/m5/) 上，16 核 64GB 内存。我们也把这份数据加载到了 [sql.clickhouse.com](https://sql.clickhouse.com?query_id=MH8X8UBKWAEPZJD7JHA1RH) 供用户实验，并在权限允许处给出了示例查询的链接。

## 下载数据

![weather_data-01-dark.png](https://clickhouse.com/uploads/weather_data_01_dark_86f3829f28.png)

ClickHouse [最近新增](https://github.com/ClickHouse/ClickHouse/pull/39425)了对 1900 年起日期的支持，因此我们可以下载 1900 到 2022 年的数据。如果用的是更早的 ClickHouse 版本，请把范围限制到 1925——后续查询结果自然会有所不同。数据集同时提供 csv 与压缩后的 gz 两种格式。由于 ClickHouse 能原生读取 gz，我们更偏好后者，因为它小得多（12GB 对 100GB）。

```bash
for i in {1900..2022}; do wget https://noaa-ghcn-pds.s3.amazonaws.com/csv.gz/${i}.csv.gz; done
```

下载这份数据集大约需要 10 分钟，取决于你的网络。

## 采样数据

过去一百年里，人类围绕气象的数据收集力度急剧增加：代表 1900 年的文件有 460 万行，而 2022 年的文件有接近 3600 万行。抽样看数据，可以发现它是「一行一个测量值」的格式，即：

```bash
zcat 2021.csv.gz | head
AE000041196,20210101,TMAX,278,,,S,
AE000041196,20210101,PRCP,0,D,,S,
AE000041196,20210101,TAVG,214,H,,S,
AEM00041194,20210101,TMAX,266,,,S,
AEM00041194,20210101,TMIN,178,,,S,
AEM00041194,20210101,PRCP,0,,,S,
AEM00041194,20210101,TAVG,217,H,,S,
AEM00041217,20210101,TMAX,262,,,S,
AEM00041217,20210101,TMIN,155,,,S,
AEM00041217,20210101,TAVG,202,H,,S,
```

总结一下[格式文档](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#summary-of-the-day-format)，各列依次是：

* 11 个字符的站点标识码。它本身就编码了一些[有用的信息](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#format-of-ghcnd-stationstxt-file)
* YEAR/MONTH/DAY = 8 个字符的日期，格式为 YYYYMMDD（例如 19860529 = 1986 年 5 月 29 日）
* ELEMENT = 4 个字符的元素类型标识，实际上就是测量类型。虽然[可选](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#full-explanation-of-the-elements-variable)的测量很多，我们选择以下几种：
    * PRCP - 降水量（十分之一毫米）
    * SNOW - 降雪量（毫米）
    * SNWD - 积雪深度（毫米）
    * TMAX - 最高气温（十分之一摄氏度）
    * TAVG - 平均气温（十分之一摄氏度）
    * TMIN - 最低气温（十分之一摄氏度）
    * PSUN - 当日可能日照百分比（百分比）
    * AWND - 日均风速（十分之一米每秒）
    * WSFG - 阵风峰值风速（十分之一米每秒）
    * WT** = 天气类型，其中 ** 表示具体天气类型。完整列表在[这里](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#full-explanation-of-the-elements-variable)。
* DATA VALUE = ELEMENT 对应的 5 个字符数据值，即测量值。
* M-FLAG = 1 个字符的测量标志，有 10 个可能取值。其中一些取值表示数据准确性存疑。我们接受该字段为 "P" 的数据——它表示「缺失但推定为 0」，因为这个标志只与 PRCP、SNOW、SNWD 三种测量相关。
* Q-FLAG 是测量质量标志，有 14 个可能取值。我们只关心空值的数据，即没有在任何质量保证检查中失败的数据。
* S-FLAG 是观测的来源标志。对我们的分析没用，忽略。
* OBS-TIME = 4 个字符的观测时间，格式为时分（即 0700 = 上午 7:00）。较老的数据里通常没有。本文用途下忽略。

借助 [clickhouse-local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local/)——一个能处理本地文件的优秀工具——我们可以筛出感兴趣的测量行、满足质量要求，同时完全不必安装和运行 ClickHouse。

```bash
clickhouse-local --query "SELECT count()
FROM file('*.csv.gz', CSV, 'station_id String, date String, measurement String, value Int64, mFlag String, qFlag String, sFlag String, obsTime String') WHERE qFlag = '' AND (measurement IN ('PRCP', 'SNOW', 'SNWD', 'TMAX', 'TAVG', 'TMIN', 'PSUN', 'AWND', 'WSFG') OR startsWith(measurement, 'WT'))"

2679255970
```

超过 26 亿行，这条查询并不快，因为它要解析所有文件。在我们的客户端机器上大约花 160 秒。

注意：完整数据集包含 2,956,750,089 行。通过排除质量有问题的数据，我们只丢掉了 0.3% 的行。

## 准备数据

![weather_data-02-dark.png](https://clickhouse.com/uploads/weather_data_02_dark_76ee27c66a.png)

虽然「一行一个测量值」的结构在 ClickHouse 里也能用，但它会让后续查询不必要地复杂。理想情况下，我们需要「一行一个站点 ID + 日期」，每种测量类型及其对应值各占一列，即：

```bash
"station_id","date","tempAvg","tempMax","tempMin","precipitation","snowfall","snowDepth","percentDailySun","averageWindSpeed","maxWindSpeed","weatherType"
"AEM00041194","2022-07-30",347,0,308,0,0,0,0,0,0,0
"AEM00041194","2022-07-31",371,413,329,0,0,0,0,0,0,0
"AEM00041194","2022-08-01",384,427,357,0,0,0,0,0,0,0
"AEM00041194","2022-08-02",381,424,352,0,0,0,0,0,0,0
```

用 clickhouse-local 加一个简单的 `GROUP BY`，我们就能把数据透视成这个结构。

```bash
clickhouse-local --query "SELECT station_id,
       toDate32(date)  as date,
       anyIf(value, measurement = 'TAVG') as tempAvg,
       anyIf(value, measurement = 'TMAX') as tempMax,
       anyIf(value, measurement = 'TMIN') as tempMin,
       anyIf(value, measurement = 'PRCP') as precipitation,
       anyIf(value, measurement = 'SNOW') as snowfall,
       anyIf(value, measurement = 'SNWD') as snowDepth,
       anyIf(value, measurement = 'PSUN') as percentDailySun,
       anyIf(value, measurement = 'AWND') as averageWindSpeed,
       anyIf(value, measurement = 'WSFG') as maxWindSpeed,
       toUInt8OrZero(replaceOne(anyIf(measurement, startsWith(measurement, 'WT') AND value = 1), 'WT', '')) as weatherType
FROM file('./raw/*.csv.gz', CSV, 'station_id String, date String, measurement String, value Int64, mFlag String, qFlag String, sFlag String, obsTime String')
WHERE qFlag = ''
GROUP BY station_id, date
ORDER BY station_id, date FORMAT CSVWithNames;" > noaa.csv
```

这是一条内存开销极大的查询。为了也能在较小的机器上完成这项工作，我们可以用 [`max_bytes_before_external_group_by`](https://clickhouse.com/docs/en/operations/settings/query-complexity/#settings-max_bytes_before_external_group_by) 设置让聚合溢出到磁盘，或者干脆一次只算一个文件：

```bash
for i in {1900..2022}
do
clickhouse-local --query "SELECT station_id,
       toDate32(date) as date,
       anyIf(value, measurement = 'TAVG') as tempAvg,
       anyIf(value, measurement = 'TMAX') as tempMax,
       anyIf(value, measurement = 'TMIN') as tempMin,
       anyIf(value, measurement = 'PRCP') as precipitation,
       anyIf(value, measurement = 'SNOW') as snowfall,
       anyIf(value, measurement = 'SNWD') as snowDepth,
       anyIf(value, measurement = 'PSUN') as percentDailySun,
       anyIf(value, measurement = 'AWND') as averageWindSpeed,
       anyIf(value, measurement = 'WSFG') as maxWindSpeed,
       toUInt8OrZero(replaceOne(anyIf(measurement, startsWith(measurement, 'WT') AND value = 1), 'WT', '')) as weatherType
FROM file('$i.csv.gz', CSV, 'station_id String, date String, measurement String, value Int64, mFlag String, qFlag String, sFlag String, obsTime String')
WHERE qFlag = ''
GROUP BY station_id, date
ORDER BY station_id, date FORMAT TSV" >> "noaa.tsv";
done
```

这条查询会花些时间。要加速有几种选择：按文件并行处理，或者把数据加载进一个 ClickHouse 实例、用 `INSERT SELECT` 把数据重新转向成需要的形状。后一种做法我们在「最后的富化」一节里探索。

## 富化数据

![weather_data-03-dark.png](https://clickhouse.com/uploads/weather_data_03_dark_a2b85c51e8.png)

当前数据除了站点 ID（其中含国家代码前缀）之外，没有任何位置信息。理想情况下每个站点都应该带上经纬度。为此，NOAA 很贴心地以单独文件 [ghcnd-stations.txt](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#format-of-ghcnd-stationstxt-file) 的形式提供了每个站点的详情。这个文件有[若干列](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#format-of-ghcnd-stationstxt-file)，其中五列对我们后续分析有用：id、latitude、longitude、elevation、name。

要解析这个文件，我们使用 [Regexp](https://clickhouse.com/docs/en/interfaces/formats/#data-format-regexp) 格式，用简单的正则分组捕获每一列。再把它 join 到我们刚创建的 noaa.tsv 上。

```bash
wget http://noaa-ghcn-pds.s3.amazonaws.com/ghcnd-stations.txt
```

```bash
clickhouse-local --query "WITH stations AS (SELECT id, lat, lon, elevation, name FROM file('ghcnd-stations.txt', Regexp, 'id String, lat Float64, lon Float64, elevation Float32, name String'))
SELECT station_id,
       date,
       tempAvg,
       tempMax,
       tempMin,
       precipitation,
       snowfall,
       snowDepth,
       percentDailySun,
       averageWindSpeed,
       maxWindSpeed,
       weatherType,
       tuple(lon, lat) as location,
       elevation,
       name
FROM file('noaa.tsv', TSV,
          'station_id String, date Date32, tempAvg Int32, tempMax Int32, tempMin Int32, precipitation Int32, snowfall Int32, snowDepth Int32, percentDailySun Int8, averageWindSpeed Int32, maxWindSpeed Int32, weatherType UInt8') as noaa LEFT OUTER
         JOIN stations ON noaa.station_id = stations.id FORMAT TSV SETTINGS format_regexp='^(.{11})\s+(\-?\d{1,2}\.\d{4})\s+(\-?\d{1,3}\.\d{1,4})\s+(\-?\d*\.\d*)\s+(.*?)\s{2,}.*$'" > noaa_enriched.tsv
```

注意我们如何把经纬度捕获成一个 Point，表示为 tuple `location`。join 后的数据大约 83GB。

## 创建表

刚超过 10 亿行，对 ClickHouse 来说这算是相当小的数据集，单节点加一个 MergeTree 表就能管住。提醒使用 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 的用户：下面的 DDL 语句会透明地创建一个 Replicated MergeTree（甚至 ENGINE 都可以省略）。我们会在后续博客里优化 schema，眼下先用一个直白的定义。Enum 让我们可以把不同类型的天气事件捕获下来。

```bash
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
) ENGINE = MergeTree() ORDER BY (station_id, date);
```

{{< figure src="/images/posts/clickhouse/blog-0801-real-world-data-noaa-climate-data/01-flow.svg" caption="整条链路：下载的 123 个 gz 先在 clickhouse-local 里筛选并透视成「一行一站点一天」，再 join 站点经纬度，最后才一次性 INSERT 进单张 MergeTree 表——中间产物从不进数据库。" >}}

## 加载数据

![weather_data-04-dark.png](https://clickhouse.com/uploads/weather_data_04_dark_556464fe2e.png)

前面透视和清洗的工作，保证了此刻的加载变得很平凡。最简单的加载方式依赖 `INFILE` 子句，它接受一个本地文件路径。我们在 clickhouse-client 里执行，以便拿到执行耗时、每秒行数这类细节。

```bash
INSERT INTO noaa(station_id, date, tempAvg, tempMax, tempMin, precipitation, snowfall, snowDepth, percentDailySun, averageWindSpeed, maxWindSpeed, weatherType, location, elevation, name) FROM INFILE '/data/blog/noaa_enriched.tsv' FORMAT TSV;

1076229294 rows in set. Elapsed: 195.762 sec.
```

195 秒写 82GB，对更有经验的 ClickHouse 用户来说可能显得有点慢。我们可以从几个方向加速，最快的办法是并行插入。这需要我们把文件切分，然后对每份调用 clickhouse-client。完整的优化任务超出了本文范围，但下面演示了把文件切成 16 等份后并行对每份调用客户端。

![weather_data-05-dark.png](https://clickhouse.com/uploads/weather_data_05_dark_263dd12478.png)

```bash
// split the file into roughly 16 equal parts
time split -l 67264331 noaa_enriched_2.tsv noaa_split

real    6m36.569s

// insert each file via clickhouse-client using a 16 separate process for each client
time find . -type f -name 'noaa_split*' | xargs -P 16 -n 1 -I {} sh -c "clickhouse-client --query 'INSERT INTO noaa(station_id, date, tempAvg, tempMax, tempMin, precipitation, snowfall, snowDepth, percentDailySun, averageWindSpeed, maxWindSpeed, weatherType, location, elevation, name) FORMAT TSV' < '{}'"

real    2m15.047s
```

这个简单的改动——虽然大概并不必要——把加载时间降到了 135 秒，约 620 mb/sec。对更偏技术的读者来说，这与我们用 fio 测出的 [c5ad.4xlarge](https://aws.amazon.com/ec2/instance-types/c5/) 客户端磁盘在顺序读负载下的最大读性能相当（测量步骤基于[这里](https://cloud.google.com/compute/docs/disks/benchmarking-pd-performance)）。而任何收益都会被切分文件所花的时间抵消，所以这个办法只有在你文件本来就是多份时才说得通。我们本可以在富化步骤就生成多个文件，方便后续利用这个优化。

## 几个简单查询

数据加载完之后，我们很想看看它和[有据可查的历史气象纪录](https://en.wikipedia.org/wiki/List_of_weather_records)是否对得上。虽然有争议，但「根据[世界气象组织](https://en.wikipedia.org/wiki/World_Meteorological_Organization)（WMO）的说法，有记录以来的最高气温是 56.7 °C（134.1 °F），出现在 1913 年 7 月 10 日美国加州[弗内斯溪](https://en.wikipedia.org/wiki/Furnace_Creek,_California)（Greenland Ranch）」。

让我们用一个简单的查询来确认——注意我们把第一个达到该温度的地点排在前面（数据集里自 1913 年以来有几处地点都达到过 56.7），并筛选出气温记录大于 50 °C 的地点：

```bash
SELECT
    tempMax / 10 AS maxTemp,
    location,
    name,
    date
FROM blogs.noaa
WHERE tempMax > 500
ORDER BY
    tempMax DESC,
    date ASC
LIMIT 5

┌─maxTemp─┬─location──────────┬─name─────────────┬───────date─┐
│    56.7 │ (-116.8667,36.45) │ CA GREENLAND RCH │ 1913-07-10 │
│    56.7 │ (-115.4667,32.55) │ MEXICALI (SMN)   │ 1949-08-20 │
│    56.7 │ (-115.4667,32.55) │ MEXICALI (SMN)   │ 1949-09-18 │
│    56.7 │ (-115.4667,32.55) │ MEXICALI (SMN)   │ 1952-07-17 │
│    56.7 │ (-115.4667,32.55) │ MEXICALI (SMN)   │ 1952-09-04 │
└─────────┴───────────────────┴──────────────────┴────────────┘

5 rows in set. Elapsed: 0.107 sec. Processed 1.08 billion rows, 4.35 GB (10.03 billion rows/s., 40.60 GB/s.)
```

令人放心的是，结果与[有记载的纪录](https://en.wikipedia.org/wiki/List_of_weather_records#Highest_temperatures_ever_recorded)一致，位置就在[弗内斯溪](https://www.google.com/maps/place/36%C2%B027'00.0%22N+116%C2%B052'00.1%22W/@36.1329666,-116.1104099,8.95z/data=!4m5!3m4!1s0x0:0xf2ed901b860f4446!8m2!3d36.45!4d-116.8667)。

![furnace_creek.png](https://clickhouse.com/uploads/furnace_creek_273b3567e1.png)

## 最后的富化

未来任何更复杂的气象分析，大概都需要能识别某个特定地理区域内的气象事件。一个区域理论上可以用经纬度坐标的 [Polygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo/#polygon)，甚至 [MultiPolygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo/#multipolygon)（Polygon 的数组）来定义。[pointinpolygon](https://clickhouse.com/docs/en/sql-reference/functions/geo/coordinates/#pointinpolygon) 查询可以用来判断某个气象事件是否属于某个多边形。我们会在后续博客里用这个特性处理更有意思的多边形，眼下先考虑国家。

[Datahub.io](https://datahub.io) 提供了不少有用的小数据集，其中包括以 [geojson 分发](https://datahub.io/core/geo-countries/)的全球各国多边形列表。这让我们可以演示如何用 [url](https://clickhouse.com/docs/en/sql-reference/table-functions/url/) 函数导入，并在插入时做数据转换。

这个单独的 JSON 文件把各国多边形作为数组 "features" 的元素存放。要得到「一行一个国家、附带其多边形」，我们要用 [arrayJoin](https://clickhouse.com/docs/en/sql-reference/functions/array-join/) 和 [JSONExtractArrayRaw](https://clickhouse.com/docs/en/sql-reference/functions/json-functions/#jsonextractarrayrawjson-indices_or_keys) 两个函数。

```bash
SELECT arrayJoin(JSONExtractArrayRaw(json, 'features')) AS json
FROM url('https://datahub.io/core/geo-countries/r/0.geojson', JSONAsString)
LIMIT 1
FORMAT JSONEachRow

{"json":"{\"type\":\"Feature\",\"properties\":{\"ADMIN\":\"Aruba\",\"ISO_A3\":\"ABW\"},\"geometry\":{\"type\":\"Polygon\",\"coordinates\":[[[-69.99693762899992,12.577582098000036],[-69.93639075399994,12.53172435100005],[-69.92467200399994,12.519232489000046],[-69.91576087099992,12.497015692000076],[-69.88019771999984,12.453558661000045],[-69.87682044199994,12.427394924000097],[-69.88809160099993,12.417669989000046],[-69.90880286399994,12.417792059000107],[-69.93053137899989,12.425970770000035],[-69.94513912699992,12.44037506700009],[-69.92467200399994,12.44037506700009],[-69.92467200399994,12.447211005000014],[-69.95856686099992,12.463202216000099],[-70.02765865799992,12.522935289000088],[-70.04808508999989,12.53115469000008],[-70.05809485599988,12.537176825000088],[-70.06240800699987,12.546820380000057],[-70.06037350199995,12.556952216000113],[-70.0510961579999,12.574042059000064],[-70.04873613199993,12.583726304000024],[-70.05264238199993,12.600002346000053],[-70.05964107999992,12.614243882000054],[-70.06110592399997,12.625392971000068],[-70.04873613199993,12.632147528000104],[-70.00715084499987,12.5855166690001],[-69.99693762899992,12.577582098000036]]]}}"}
```

这样我们仍然是一个国家一个 JSON blob。标识国家及其 ISO 代码的字段很明确：分别是 ADMIN 和 ISO_A3。国家可能是单个连片陆地的 Polygon，也可能是像希腊及其岛屿那样地形复杂的 MultiPolygon。幸运的是，`type` 字段指明了属于哪种。为了让后续查询更简单，我们用一些简单的[条件](https://clickhouse.com/docs/en/sql-reference/functions/conditional-functions/)逻辑把所有 Polygon 转成 MultiPolygon。我们把这个语句放进 [INSERT SELECT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into/#inserting-the-results-of-select)——我们在过去文章里用过的特性——把国家数据插入一张表。

```bash
CREATE TABLE countries
(
    `name` String,
    `coordinates` MultiPolygon
)
ENGINE = MergeTree
ORDER BY name

INSERT INTO countries SELECT
    name,
    coordinates
FROM
(
    SELECT
        JSONExtractString(JSONExtractString(json, 'properties'), 'ADMIN') AS name,
        JSONExtractString(JSONExtractRaw(json, 'geometry'), 'type') AS type,
        if(type = 'Polygon', [JSONExtract(JSONExtractRaw(JSONExtractRaw(json, 'geometry'), 'coordinates'), 'Polygon')], JSONExtract(JSONExtractRaw(JSONExtractRaw(json, 'geometry'), 'coordinates'), 'MultiPolygon')) AS coordinates
    FROM
    (
        SELECT arrayJoin(JSONExtractArrayRaw(json, 'features')) AS json
        FROM url('https://datahub.io/core/geo-countries/r/0.geojson', JSONAsString)
    )
)
```

有了这个辅助数据集，我们就可以用 [pointInPolygon](https://clickhouse.com/docs/en/sql-reference/functions/geo/coordinates/#pointinpolygon) 函数识别出发生在某个国家（比如葡萄牙）多边形内的气象事件。注意我们必须用 [arrayExists](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arrayexistsfunc-arr1-) 遍历 multipolygon 字段的各个多边形。葡萄牙本身有 17 个多边形来刻画其边界——结果就是每个气象事件都要做这么多次比较，才能找出有记录以来最热的一天。

```bash
WITH (
      SELECT coordinates
      FROM countries
      WHERE name = 'Portugal'
  ) AS pCoords
SELECT
    tempMax,
    station_id,
    date,
    location
FROM noaa
WHERE arrayExists(cord -> pointInPolygon(location, cord), pCoords)
ORDER BY tempMax DESC
LIMIT 5

┌─tempMax─┬─station_id──┬───────date─┬─location──────────┐
│     458 │ PO000008549 │ 1944-07-30 │ (-8.4167,40.2)    │
│     454 │ PO000008562 │ 2003-08-01 │ (-7.8667,38.0167) │
│     452 │ PO000008562 │ 1995-07-23 │ (-7.8667,38.0167) │
│     445 │ POM00008558 │ 2003-08-01 │ (-7.9,38.533)     │
│     442 │ POM00008558 │ 2022-07-13 │ (-7.9,38.533)     │
└─────────┴─────────────┴────────────┴───────────────────┘

10 rows in set. Elapsed: 3388.576 sec. Processed 1.06 billion rows, 46.83 GB (314.06 thousand rows/s., 13.82 MB/s.
```

虽然结果与[葡萄牙的历史纪录](https://en.wikipedia.org/wiki/List_of_weather_records#Europe)一致，但这条查询慢得离谱，接近一小时。对地形更复杂的国家，比如加拿大，这条查询就不可行了。

```bash
SELECT
   name,
   length(coordinates) AS num_coordinates
FROM countries
ORDER BY num_coordinates DESC
LIMIT 5

┌─name─────────────────────┬─num_coordinates─┐
│ Canada                   │             410 │
│ United States of America │             346 │
│ Indonesia                │             264 │
│ Russia                   │             213 │
│ Antarctica               │             179 │
└──────────────────────────┴─────────────────┘
```

要加速这条查询，我们可以用 [Polygon 字典](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-polygon/)。它让用户可以高效地查找包含指定点的多边形。我们大体上用默认值定义字典，以 countries 表作为数据源。

```bash
CREATE DICTIONARY country_polygons
(
   `name` String,
   `coordinates` MultiPolygon
)
PRIMARY KEY coordinates
SOURCE(CLICKHOUSE(TABLE 'countries'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(POLYGON(STORE_POLYGON_KEY_COLUMN 1))
```

随后我们的查询变成：

```bash
SELECT
    tempMax / 10 AS maxTemp,
    station_id,
    date,
    location
FROM noaa
WHERE dictGet(country_polygons, 'name', location) = 'Portugal'
ORDER BY tempMax DESC
LIMIT 5

Query id: bfb88bc1-4c1d-4808-bd2d-3a2406d387c3

┌─maxTemp─┬─station_id──┬───────date─┬─location──────────┐
│    45.8 │ PO000008549 │ 1944-07-30 │ (-8.4167,40.2)    │
│    45.4 │ PO000008562 │ 2003-08-01 │ (-7.8667,38.0167) │
│    45.2 │ PO000008562 │ 1995-07-23 │ (-7.8667,38.0167) │
│    44.5 │ POM00008558 │ 2003-08-01 │ (-7.9,38.533)     │
│    44.2 │ POM00008558 │ 2022-07-13 │ (-7.9,38.533)     │
└─────────┴─────────────┴────────────┴───────────────────┘

5 rows in set. Elapsed: 14.498 sec. Processed 1.06 billion rows, 46.83 GB (73.40 million rows/s., 3.23 GB/s.)
```

好多了*！那么最坏情况的加拿大呢？

> *注意这条查询第一次执行时，字典会被加载进内存——大约需要 5 秒。后续查询应该会稳定下来。要预先用一条简单查询加载字典，我们可以发一个简单的 [dictGet](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions/#dictget-dictgetordefault-dictgetornull)，例如 `SELECT dictGet(country_polygons, 'name', (-9.3704, 38.8027));`

```bash
SELECT
   tempMax / 10 AS maxTemp,
   station_id,
   date,
   location
FROM noaa
WHERE dictGet(country_polygons, 'name', location) = 'Canada'
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─location───────┐
│    47.3 │ CA001163780 │ 2021-06-30 │ (-120.45,50.7) │
│    46.6 │ CA001163780 │ 2021-07-01 │ (-120.45,50.7) │
│    46.2 │ CA001163842 │ 2021-06-30 │ (-120.45,50.7) │
│    45.3 │ CA001163842 │ 2021-07-01 │ (-120.45,50.7) │
│      45 │ CA004015160 │ 1937-07-05 │ (-103.4,49.4)  │
└─────────┴─────────────┴────────────┴────────────────┘

5 rows in set. Elapsed: 14.481 sec. Processed 1.06 billion rows, 46.83 GB (73.49 million rows/s., 3.23 GB/s.)
```

性能相近，而且与多边形的复杂度无关！结果同样[与加拿大的纪录一致](https://en.wikipedia.org/wiki/List_of_weather_records#North_America)——虽然位置和具体温度[略有偏差](https://www.google.com/maps/dir/Lytton,+BC,+Canada/50.7,-120.45/@50.5613228,-121.3929932,10z/data=!3m1!4b1!4m9!4m8!1m5!1m1!1s0x548104def8a97acb:0x3c5d348aebaad428!2m2!1d-121.581404!2d50.233258!1m0!3e0)。

在实现这条特定查询时我们才发现，station_id 的前两个字母代表国家——这是一个「先了解你的数据」的教训。下面是对应上面查询的一个更简单（也更快）的版本。不过 Polygon 字典确实提供了更灵活的方案，因为它让我们有可能匹配任意陆地区域。

```bash
SELECT
   tempMax / 10 AS maxTemp,
   station_id,
   date,
   location
FROM noaa
WHERE substring(station_id, 1, 2) = 'CA'
ORDER BY tempMax DESC
LIMIT 5

┌─maxTemp─┬─station_id──┬───────date─┬─location───────┐
│    47.3 │ CA001163780 │ 2021-06-30 │ (-120.45,50.7) │
│    46.6 │ CA001163780 │ 2021-07-01 │ (-120.45,50.7) │
│    46.2 │ CA001163842 │ 2021-06-30 │ (-120.45,50.7) │
│    45.3 │ CA001163842 │ 2021-07-01 │ (-120.45,50.7) │
│      45 │ CA004015160 │ 1937-07-05 │ (-103.4,49.4)  │
└─────────┴─────────────┴────────────┴────────────────┘

5 rows in set. Elapsed: 3.000 sec. Processed 1.06 billion rows, 22.71 GB (354.76 million rows/s., 7.57 GB/s.)
```

{{< figure src="/images/posts/clickhouse/blog-0801-real-world-data-noaa-climate-data/02-compare.svg" caption="同一个「点属于哪个国家」的问题，两种做法的差距有 230 倍：逐个多边形试的代价随多边形数量线性增长，而 Polygon 字典把边界预先建成索引，查一次就出结果，与形状复杂度无关。" >}}

> 💡 **译注**：这里 3388 秒变 14.5 秒的根源不是 ClickHouse 变快了，而是算法的复杂度变了。`arrayExists(pointInPolygon, ...)` 对每一行都要把 17（或 410）个多边形挨个试一遍，代价是 行数 × 多边形数；Polygon 字典则在加载时把边界一次性建成可做包含判定的索引，单次查询基本是 O(1)。这也是为什么加拿大的耗时和葡萄牙一样——字典的索引结构抹平了形状差异。反过来说，字典的代价落在内存与加载时间上，边界特别碎的地图要留意内存占用。

最后，作为一个滑雪爱好者，我个人很好奇过去 5 年美国境内最适合滑雪的地方在哪。

我们用一份[美国滑雪场列表](https://gist.github.com/Ewiseman/b251e5eaf70ca52a4b9b10dce9e635a4)及其位置，把它们与过去 5 年中任意单月降雪量最高的 1000 个气象站做 join。用 [geoDistance](https://clickhouse.com/docs/en/sql-reference/functions/geo/coordinates/#geodistance) 对这个 join 排序，并把结果限制在距离小于 20km 的记录内，我们为每个雪场取最靠前的一条，再按总降雪量排序。注意我们同时把雪场限制在海拔 1800m 以上，作为雪况良好的粗略指标。

```bash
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

┌─resort_name──────────┬─total_snow_m─┬─resort_location─┬─month_year─┐
│ Sugar Bowl, CA       │        7.799 │ (-120.3,39.27)  │     201902 │
│ Donner Ski Ranch, CA │        7.799 │ (-120.34,39.31) │     201902 │
│ Boreal, CA           │        7.799 │ (-120.35,39.33) │     201902 │
│ Homewood, CA         │        4.926 │ (-120.17,39.08) │     201902 │
│ Alpine Meadows, CA   │        4.926 │ (-120.22,39.17) │     201902 │
└──────────────────────┴──────────────┴─────────────────┴────────────┘

5 rows in set. Elapsed: 2.119 sec. Processed 989.55 million rows, 24.99 GB (467.07 million rows/s., 11.80 GB/s.)
```

请不要把这些结果当作规划未来假期的建议，尤其因为海拔和降雪量并不等于滑雪质量。

本系列的下一篇里，我们会更深入地挖掘这个数据集，尝试回答一些更有意思的问题，并探索地理数据的一些可视化技法。

## 致谢

我们要感谢 Global Historical Climatology Network 在准备、清洗和分发这份数据上的努力。感谢你们的付出。

Menne, M.J., I. Durre, B. Korzeniewski, S. McNeal, K. Thomas, X. Yin, S. Anthony, R. Ray, R.S. Vose, B.E.Gleason, and T.G. Houston, 2012: Global Historical Climatology Network - Daily (GHCN-Daily), Version 3. [indicate subset used following decimal, e.g. Version 3.25]. NOAA National Centers for Environmental Information.[ http://doi.org/10.7289/V5D21VHZ](http://doi.org/10.7289/V5D21VHZ) [17/08/2020]

---

## 总结

- **先揉数据再入库**：透视、筛选、join 这些一次性的重活放在 `clickhouse-local` 里做，ClickHouse 只负责存最终结果与查询，能省掉大量中间表和反复写入。
- **`anyIf` 是行转列的常用手法**：把「一行一测量」窄表转成「一行一实体多列」宽表时，`anyIf(value, condition)` 配合 `GROUP BY` 比多次 self-join 干净得多。
- **并行插入的收益要看数据布局**：16 路并行把 195 秒降到 135 秒，但切分本身要 6 分半；只有当源文件本来就分好片时这才是免费午餐。
- **慢查询先换算法**：地理归属从 3388 秒到 14.5 秒，靠的是把「逐多边形试」换成「预先建索引的字典」，而不是加机器；字典的代价转移到内存和首次加载。
- **先了解数据能省掉一层复杂度**：station_id 前两位就是国家代码，直接用 `substring` 比建多边形字典快 5 倍；字典的价值在于支持任意自定区域，而不是替代简单的字段判断。
- **查询速度的参照系**：10.8 亿行扫描 0.107 秒、每秒百亿行级吞吐，说明在这个数据规模上，真正决定体验的是 schema 与查询写法，而非集群规模。
