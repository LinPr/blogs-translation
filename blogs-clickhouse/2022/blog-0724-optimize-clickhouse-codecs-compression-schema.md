# 用 Schema 与 Codec 优化 ClickHouse

> 原文标题：Optimizing ClickHouse with Schemas and Codecs
> 原文链接：https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema
> 发布日期：2022-12-14

---

## 核心要点

- 同一份 10 亿行的 NOAA 气象数据，仅靠**收紧字段类型**（Int64 → Int16/UInt16/UInt8、String → Enum8/LowCardinality、Point → 两个 Float32），未压缩体积就从 **131.6 GiB 降到 35.3 GiB**。
- 再叠加列级编解码器（`CODEC(Delta, ZSTD)`、`CODEC(T64, ZSTD(1))`、`CODEC(DoubleDelta, ZSTD(1))`），压缩后体积从 **4.07 GiB 降到 1.42 GiB**，整体压缩比从 32.36 升到 25.36（相对于更小的未压缩基数）。
- `date` 字段最能说明问题：`Date32` 按天等间隔递增，用 `DoubleDelta` 后从 2.2 GiB 压到 **24 MiB**，单个字段就贡献了压缩体积降幅的绝大部分。
- 结果反直觉但重要：除了 `date`，其他列上 codec 带来的收益很小；**裸 ZSTD(1) 常常排到第二好**，只有和 Delta 类编码组合时才稳定获益。
- T64 适合「稀疏」或「块内取值范围小」的列——这两类条件在这份数据上大量成立，因此 `tempMax`、`precipitation`、`maxWindSpeed` 等列用 `CODEC(T64, ZSTD(1))` 效果最好。
- 把 ZSTD 级别从 1 提到 3/6/9 几乎没有额外收益，不值得为此付出查询时的解压开销。

## 导读

这篇文章用一个可复现的真实数据集，把「schema 优化」拆成两步：先改类型，再改编解码器。作者先给出未优化 schema 的基线，然后逐版演进，每一版都附上完整的建表语句、体积统计和同一个测试查询的执行时间，让读者能看清每一步到底换来了什么。最有价值的部分是那些**失败**的实验：Gorilla、FPC 在 Float32 上加体积，Delta 对稀疏列的压缩比反而变差，ZSTD 提到 9 级几乎无效。读完你会知道什么情况下值得动 codec、什么时候裸 ZSTD 就是最优解，以及为什么「先理解数据分布」比「先选算法」更重要。

---

## 引言

本文要说明的是：花时间打磨 ClickHouse 的 schema——用严格的类型和编解码器——是值得的，它能减少存储占用并提升查询性能。

为此我们使用之前某篇文章里的数据集：探索真实世界的大型数据集——[ClickHouse 中的 100 多年气象记录](https://clickhouse.com/blog/real-world-data-noaa-climate-data)。这个数据集的每一行描述了最近 100 年中某个特定时间、特定地点的气象测量值。

本文所有示例都可以在我们的 [play.clickhouse.com](https://sql.clickhouse.com?query_id=HZZD59S222CCIUI7MVW8AR) 环境中复现（见 `blogs` 数据库）。或者，如果你想更深入地研究这个数据集，[ClickHouse Cloud](https://clickhouse.com/cloud) 是个不错的选择——用免费试用起一个集群、加载数据，基础设施交给我们，你只管查。

## 数据集

下面是该数据集 schema 的简化版，这就是我们的起始 schema。

```sql
CREATE TABLE noaa_codec_v1
(
   `station_id` String COMMENT 'Id of the station at which the measurement as taken',
   `date` Date32,
   `tempAvg` Int64 COMMENT 'Average temperature (tenths of a degrees C)',
   `tempMax` Int64 COMMENT 'Maximum temperature (tenths of degrees C)',
   `tempMin` Int64 COMMENT 'Minimum temperature (tenths of degrees C)',
   `precipitation` Int64 COMMENT 'Precipitation (tenths of mm)',
   `snowfall` Int64 COMMENT 'Snowfall (mm)',
   `snowDepth` Int64 COMMENT 'Snow depth (mm)',
   `percentDailySun` Int64 COMMENT 'Daily percent of possible sunshine (percent)',
   `averageWindSpeed` Int64 COMMENT 'Average daily wind speed (tenths of meters per second)',
   `maxWindSpeed` Int64 COMMENT 'Peak gust wind speed (tenths of meters per second)',
   `weatherType` String,
   `location` Point,
   `elevation` Float64,
   `name` String
) ENGINE = MergeTree() ORDER BY (station_id, date)
```

这比我们在上一篇文章里用的 schema 更不优化——我们故意用一个较差的 schema，来展示认真对待类型的收益。选这个数据集是因为它的字段类型数量和多样性都不错。

我们的数据集总量约 [10 亿行](https://sql.clickhouse.com?query_id=9IZCFAXDJXUUZTFM1E2H6S)。要评估数据在磁盘上的大小，可以用 [system.columns](https://clickhouse.com/docs/en/operations/system-tables/columns/) 表计算每一列的[压缩比](https://en.wikipedia.org/wiki/Data_compression_ratio)。

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v1'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC
```

```text
┌─name─────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ date             │ 2.24 GiB        │ 3.93 GiB          │    1.76 │
│ tempMax          │ 522.77 MiB      │ 7.87 GiB          │   15.41 │
│ tempMin          │ 519.53 MiB      │ 7.87 GiB          │   15.51 │
│ precipitation    │ 494.41 MiB      │ 7.87 GiB          │   16.29 │
│ tempAvg          │ 130.69 MiB      │ 7.87 GiB          │   61.64 │
│ snowDepth        │ 62.33 MiB       │ 7.87 GiB          │  129.26 │
│ weatherType      │ 37.87 MiB       │ 6.87 GiB          │   185.7 │
│ snowfall         │ 32.94 MiB       │ 7.87 GiB          │  244.56 │
│ location         │ 14.89 MiB       │ 15.73 GiB         │ 1081.94 │
│ averageWindSpeed │ 14.64 MiB       │ 7.87 GiB          │  550.29 │
│ maxWindSpeed     │ 11.09 MiB       │ 7.87 GiB          │  726.54 │
│ name             │ 9.63 MiB        │ 14.58 GiB         │ 1549.63 │
│ elevation        │ 7.95 MiB        │ 7.87 GiB          │ 1012.79 │
│ station_id       │ 7.60 MiB        │ 11.80 GiB         │ 1589.03 │
│ percentDailySun  │ 6.59 MiB        │ 7.87 GiB          │ 1222.67 │
└──────────────────┴─────────────────┴───────────────────┴─────────┘

15 rows in set. Elapsed: 0.005 sec.
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v1'
```

```text
┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 4.07 GiB        │ 131.58 GiB        │ 32.36 │
└─────────────────┴───────────────────┴───────┘

1 row in set. Elapsed: 0.004 sec.
```

我们会在全文中引用这些数字，并反复用这些查询来度量每一次 schema 改动的影响。最终目标是同时降低 `uncompressed_size` 和 `compressed_size`。这么做的好处不止是省存储成本。磁盘上的数据变小意味着查询时 I/O 更少，可能加速查询。虽然 ClickHouse Cloud 是存算分离的，但使用 s3 这类对象存储时也会利用本地缓存来降低访问模式相近的查询的延迟。压缩率更高意味着缓存里能装更多数据，也就有更多查询可以受益于不必从对象存储下载 parts。`uncompressed_size` 同样重要：数据在被查询处理之前必须先解压。解压后体积越大，查询执行占用的内存就越多，CPU 缓存效率也可能下降——两者都会拖慢查询。

对压缩比的初步分析表明，ClickHouse 的列式设计开箱就能带来很好的压缩，无需任何调优，就能把这个数据集压到三十二比一、超过 96%*。不过我们还能做得更好。最初的重点大概应该放在最大的几列上，它们目前的压缩率只能算中等：`date`、`tempMax`、`tempMin` 和 `precipitation`。

> **Note**
>
> *请注意这些度量是在 ClickHouse Cloud 上取得的，那里默认启用 ZSTD(1)（见下文）。

下面这个示例查询会在每次改动前后各跑一次，用来评估查询性能。它计算每 100 米海拔区间的气象统计。我们不输出任何结果，因为只关心运行时间——所以用 `FORMAT Null`。

```sql
SELECT
    elevation_range,
    uniq(station_id) AS num_stations,
    max(tempMax) / 10 AS max_temp,
    min(tempMin) / 10 AS min_temp,
    sum(precipitation) AS total_precipitation,
    avg(percentDailySun) AS avg_percent_sunshine,
    max(maxWindSpeed) AS max_wind_speed,
    sum(snowfall) AS total_snowfall
FROM noaa_codec_v1
WHERE (date > '1970-01-01') AND (station_id IN (
    SELECT station_id
    FROM stations
    WHERE country_code = 'US'
))
GROUP BY floor(elevation, -2) AS elevation_range
ORDER BY elevation_range ASC
FORMAT `Null`
```

```text
Ok.

0 rows in set. Elapsed: 1.615 sec. Processed 331.11 million rows, 23.19 GB (204.98 million rows/s., 14.36 GB/s.)
```

## 严格对待类型

我们对起始 schema 的第一点观察是：大多数整数字段用了不必要的宽位表示。先确定这些字段的取值范围，再按[各自支持的区间](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint/#uint-ranges)把 schema 收窄到合适的整数长度：

```sql
SELECT
    COLUMNS('Wind|temp|snow|pre') APPLY min,
    COLUMNS('Wind|temp|snow|pre') APPLY max
FROM blogs.noaa
FORMAT Vertical
```

```text
Row 1:
──────
min(tempAvg):          -836
min(tempMax):          -830
min(tempMin):          -861
min(precipitation):    0
min(snowfall):         0
min(snowDepth):        0
min(averageWindSpeed): 0
min(maxWindSpeed):     0
max(tempAvg):          567
max(tempMax):          567
max(tempMin):          433
max(precipitation):    17500
max(snowfall):         1905
max(snowDepth):        11300
max(averageWindSpeed): 500
max(maxWindSpeed):     1131

1 row in set. Elapsed: 1.100 sec. Processed 1.08 billion rows, 34.46 GB (978.89 million rows/s., 31.32 GB/s.)
```

```sql
CREATE TABLE noaa_codec_v2
(
  `station_id` String COMMENT 'Id of the station at which the measurement as taken',
  `date` Date32,
  `tempAvg` Int16 COMMENT 'Average temperature (tenths of a degrees C)',
  `tempMax` Int16 COMMENT 'Maximum temperature (tenths of degrees C)',
  `tempMin` Int16 COMMENT 'Minimum temperature (tenths of degrees C)',
  `precipitation` UInt16 COMMENT 'Precipitation (tenths of mm)',
  `snowfall` UInt16 COMMENT 'Snowfall (mm)',
  `snowDepth` UInt16 COMMENT 'Snow depth (mm)',
  `percentDailySun` UInt8 COMMENT 'Daily percent of possible sunshine (percent)',
  `averageWindSpeed` UInt16 COMMENT 'Average daily wind speed (tenths of meters per second)',
  `maxWindSpeed` UInt16 COMMENT 'Peak gust wind speed (tenths of meters per second)',
  `weatherType` String,
  `location` Point,
  `elevation` Int16,
  `name` String
) ENGINE = MergeTree() ORDER BY (station_id, date)
```

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v2'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC
```

```text
┌─name─────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ date             │ 2.23 GiB        │ 3.92 GiB          │    1.76 │
│ precipitation    │ 467.24 MiB      │ 1.96 GiB          │     4.3 │
│ tempMax          │ 449.87 MiB      │ 1.96 GiB          │    4.46 │
│ tempMin          │ 435.73 MiB      │ 1.96 GiB          │    4.61 │
│ tempAvg          │ 119.98 MiB      │ 1.96 GiB          │   16.74 │
│ snowDepth        │ 42.62 MiB       │ 1.96 GiB          │   47.11 │
│ weatherType      │ 37.72 MiB       │ 6.85 GiB          │  185.85 │
│ snowfall         │ 32.45 MiB       │ 1.96 GiB          │   61.87 │
│ location         │ 14.84 MiB       │ 15.69 GiB         │ 1082.21 │
│ averageWindSpeed │ 10.26 MiB       │ 1.96 GiB          │   195.8 │
│ name             │ 9.60 MiB        │ 14.53 GiB         │ 1549.76 │
│ station_id       │ 7.58 MiB        │ 11.77 GiB         │ 1589.08 │
│ maxWindSpeed     │ 6.29 MiB        │ 1.96 GiB          │  319.41 │
│ elevation        │ 1.88 MiB        │ 1.96 GiB          │  1066.4 │
│ percentDailySun  │ 1.51 MiB        │ 1004.00 MiB       │  666.23 │
└──────────────────┴─────────────────┴───────────────────┴─────────┘
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v2'
```

```text
┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 3.83 GiB        │ 71.38 GiB         │ 18.63 │
└─────────────────┴───────────────────┴───────┘
```

这里对 `uncompressed_size` 的影响相当剧烈，几乎减半。这说得通：我们降低了整数精度，因而每个值所需的位数变少。之前那些填充了大量前导零的值本来就压得很好——所以 `compressed_size` 只是大致相当。你可能也注意到 `elevation` 字段从 `Float64` 变成了 `Int16`。这里可能有些精度损失，但大概没有哪种分析需要比 1 米更精确的海拔。这一改还在未压缩状态下省下了 6 GB 空间。

在考虑编解码器之前，先整理一下 `String` 类型。天气类型可以用 [Enum](https://clickhouse.com/docs/en/sql-reference/data-types/enum) 表示，把 N 字节的变长字符串压到每值 8 位。我们还可以用 [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality) 超类型对 `name` 和 `station_id` 两列做字典编码。这个类型通常在基数几十万以内都有效，但我们始终建议实测。本例中这两个字段约有 10 万个不同取值。

最后，`location` 字段开销很大，未压缩超过 15GB。原因是 [Point](https://clickhouse.com/docs/en/sql-reference/data-types/geo/#point) 类型被表示为两个 Float64。抽样数据并查看[原始规范](https://github.com/awslabs/open-data-docs/tree/main/docs/noaa/noaa-ghcn#format-of-ghcnd-stationstxt-file)后可以看到，经纬度的小数位都不会超过 5 位。因此可以表示成两个 Float32 字段。不过这意味着如果我们之后要做地理查询，可能需要在查询时手工拼出 tuple——这点运行时开销应该可以忽略。

```sql
CREATE TABLE noaa_codec_v3
(
 `station_id` LowCardinality(String) COMMENT 'Id of the station at which the measurement as taken',
 `date` Date32,
 `tempAvg` Int16 COMMENT 'Average temperature (tenths of a degrees C)',
 `tempMax` Int16 COMMENT 'Maximum temperature (tenths of degrees C)',
 `tempMin` Int16 COMMENT 'Minimum temperature (tenths of degrees C)',
 `precipitation` UInt16 COMMENT 'Precipitation (tenths of mm)',
 `snowfall` UInt16 COMMENT 'Snowfall (mm)',
 `snowDepth` UInt16 COMMENT 'Snow depth (mm)',
 `percentDailySun` UInt8 COMMENT 'Daily percent of possible sunshine (percent)',
 `averageWindSpeed` UInt16 COMMENT 'Average daily wind speed (tenths of meters per second)',
 `maxWindSpeed` UInt16 COMMENT 'Peak gust wind speed (tenths of meters per second)',
 `weatherType` Enum8('Normal' = 0, 'Fog' = 1, 'Heavy Fog' = 2, 'Thunder' = 3, 'Small Hail' = 4, 'Hail' = 5, 'Glaze' = 6, 'Dust/Ash' = 7, 'Smoke/Haze' = 8, 'Blowing/Drifting Snow' = 9, 'Tornado' = 10, 'High Winds' = 11, 'Blowing Spray' = 12, 'Mist' = 13, 'Drizzle' = 14, 'Freezing Drizzle' = 15, 'Rain' = 16, 'Freezing Rain' = 17, 'Snow' = 18, 'Unknown Precipitation' = 19, 'Ground Fog' = 21, 'Freezing Fog' = 22),
 `lat` Float32,
 `lon` Float32,
 `elevation` Int16,
 `name` LowCardinality(String)
) ENGINE = MergeTree() ORDER BY (station_id, date)

INSERT INTO noaa_codec_v3 SELECT station_id, date, tempAvg, tempMax, tempMin, precipitation, snowfall, snowDepth, percentDailySun, averageWindSpeed, maxWindSpeed, weatherType, location.2 as lat, location.1 as lon, elevation, name FROM noaa
```

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v3'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC
```

```text
┌─name─────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ date             │ 2.24 GiB        │ 3.94 GiB          │    1.76 │
│ precipitation    │ 469.11 MiB      │ 1.97 GiB          │     4.3 │
│ tempMax          │ 451.33 MiB      │ 1.97 GiB          │    4.47 │
│ tempMin          │ 437.15 MiB      │ 1.97 GiB          │    4.61 │
│ tempAvg          │ 120.28 MiB      │ 1.97 GiB          │   16.76 │
│ snowDepth        │ 42.80 MiB       │ 1.97 GiB          │    47.1 │
│ snowfall         │ 32.61 MiB       │ 1.97 GiB          │   61.81 │
│ weatherType      │ 16.48 MiB       │ 1008.00 MiB       │   61.16 │
│ averageWindSpeed │ 10.27 MiB       │ 1.97 GiB          │  196.24 │
│ maxWindSpeed     │ 6.31 MiB        │ 1.97 GiB          │  319.57 │
│ name             │ 3.99 MiB        │ 1.92 GiB          │  492.99 │
│ lat              │ 3.57 MiB        │ 3.94 GiB          │ 1127.84 │
│ lon              │ 3.57 MiB        │ 3.94 GiB          │ 1130.25 │
│ station_id       │ 3.40 MiB        │ 1.92 GiB          │   577.5 │
│ elevation        │ 1.89 MiB        │ 1.97 GiB          │ 1065.35 │
│ percentDailySun  │ 1.51 MiB        │ 1008.00 MiB       │  667.67 │
└──────────────────┴─────────────────┴───────────────────┴─────────┘
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v3'
```

```text
┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 3.81 GiB        │ 35.34 GiB         │  9.28 │
└─────────────────┴───────────────────┴───────┘
```

不错！未压缩体积又减半了，`location`（-50%）、`weatherType`（-85%）和几个 `String` 列都收益明显。我们也试过对 `station_id` 用 `FixedString(11)`，但性能更差（压缩后 7.55 MiB，未压缩 10.92 GiB）。现在来看看原始查询的性能。

```sql
SELECT
    elevation_range,
    uniq(station_id) AS num_stations,
    max(tempMax) / 10 AS max_temp,
    min(tempMin) / 10 AS min_temp,
    sum(precipitation) AS total_precipitation,
    avg(percentDailySun) AS avg_percent_sunshine,
    max(maxWindSpeed) AS max_wind_speed,
    sum(snowfall) AS total_snowfall
FROM noaa_codec_v3
WHERE (date > '1970-01-01') AND (station_id IN (
    SELECT station_id
    FROM blogs.stations
    WHERE country_code = 'US'
))
GROUP BY floor(elevation, -2) AS elevation_range
ORDER BY elevation_range ASC
Format Null
```

```text
0 rows in set. Elapsed: 1.132 sec. Processed 330.29 million rows, 6.39 GB (291.78 million rows/s., 5.64 GB/s.)
```

通过一些不起眼的改动和认真对待类型，我们把未压缩数据从 134GB 降到了 35GB。

## 专用编解码器

到此为止我们只做了类型改动。而通过[列压缩编解码器](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#column-compression-codecs)，我们可以改变每一列所用的编码与压缩算法（及其设置）。

编码（encoding）与压缩（compression）的实现略微不同，但目标一致：减小数据体积。编码是对数据施加一种映射，利用数据类型的特性、按某个函数变换取值。而压缩使用通用算法在字节层面压缩数据。

通常先做编码，再压缩。不同的编码与压缩算法对不同的取值分布有效，所以我们必须理解自己的数据。

![编码与压缩的关系](https://clickhouse.com/uploads/encode_compress_ac197d09d2.png)

在 ClickHouse Cloud 中，我们[默认](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#server-settings-compression)使用 [ZSTD 压缩算法](https://en.wikipedia.org/wiki/Zstd)（级别默认为 1）。这个算法的压缩速度会随级别变化（级别越高越慢），但它的优势是解压速度始终很快（波动约 [20%](https://engineering.fb.com/2016/08/31/core-data/smaller-and-faster-data-compression-with-zstandard/)），并且还能并行化。我们历史测试还表明，这个算法通常已经足够有效，甚至能胜过 LZ4 与某个 codec 的组合。它对大多数数据类型和信息分布都有效，因此是一个明智的通用默认值——这也是我们最初的压缩结果已经很不错的原因。在下面的结果中，这个取值记为 "DEFAULT(ZSTD)"。

不过如果我们理解自己的数据，就可以尝试使用更[专用的 codec](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#specialized-codecs)，之后再叠加压缩算法。[Delta](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#delta) 压缩对缓慢变化的数值很有效，它用相邻两个值之差替换原值（第一个值保持不变）。这会产生更小的数，存储时需要的位数更少。[DoubleDelta](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#doubledelta) 取二阶导数。当一阶 delta 很大但恒定时特别有效，例如按固定间隔出现的日期。

![Delta 编码示意](https://clickhouse.com/uploads/delta_encoding_074dd1dbc7.png)

鉴于我们的数据按 `station_id` 和 `date`（我们的主键）排序，像温度这样的测量值理论上应该变化很慢——也就是说，除非遇到极端天气事件这种少见情况，雪、降水和温度等测量值的日变化导数应该很小。下面我们把 Delta 压缩应用到整数测量字段上。你也会注意到我们仍然对测量字段施加 ZSTD 压缩——`CODEC(Delta, ZSTD)` 使用一条流水线：先编码数据，再压缩结果。Delta 编码通常能改善 ZSTD 的效果，这种组合很常见。

最后，你会注意到我们也用同样的技术压缩 `date` 字段。Date32 本质是 UInt32，对大多数站点来说应该以恒定的 1 天为间隔。在我们之前的配置里，它用裸 ZSTD 压得并不好，占了 2.2GB、也就是压缩体积的 60%。

```sql
CREATE TABLE noaa_codec_v4
(
    `station_id` LowCardinality(String),
    `date` Date32 CODEC(Delta, ZSTD),
    `tempAvg` Int16 CODEC(Delta, ZSTD),
    `tempMax` Int16 CODEC(Delta, ZSTD),
    `tempMin` Int16 CODEC(Delta, ZSTD),
    `precipitation` UInt16 CODEC(Delta, ZSTD),
    `snowfall` UInt16 CODEC(Delta, ZSTD),
    `snowDepth` UInt16 CODEC(Delta, ZSTD),
    `percentDailySun` UInt8 CODEC(Delta, ZSTD),
    `averageWindSpeed` UInt16 CODEC(Delta, ZSTD),
    `maxWindSpeed` UInt16 CODEC(Delta, ZSTD),
    `weatherType` Enum8('Normal' = 0, 'Fog' = 1, 'Heavy Fog' = 2, 'Thunder' = 3, 'Small Hail' = 4, 'Hail' = 5, 'Glaze' = 6, 'Dust/Ash' = 7, 'Smoke/Haze' = 8, 'Blowing/Drifting Snow' = 9, 'Tornado' = 10, 'High Winds' = 11, 'Blowing Spray' = 12, 'Mist' = 13, 'Drizzle' = 14, 'Freezing Drizzle' = 15, 'Rain' = 16, 'Freezing Rain' = 17, 'Snow' = 18, 'Unknown Precipitation' = 19, 'Ground Fog' = 21, 'Freezing Fog' = 22),
    `lat` Float32,
    `lon` Float32,
    `elevation` Int16,
    `name` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (station_id, date)

INSERT INTO noaa_codec_v4 SELECT station_id, date, tempAvg, tempMax, tempMin, precipitation, snowfall, snowDepth, percentDailySun, averageWindSpeed, maxWindSpeed, weatherType, location.2 as lat, location.1 as lon, elevation, name FROM noaa
```

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_v4'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC
```

```text
┌─name─────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ precipitation    │ 604.01 MiB      │ 1.99 GiB          │    3.38 │
│ tempMax          │ 451.59 MiB      │ 1.99 GiB          │    4.52 │
│ tempMin          │ 443.79 MiB      │ 1.99 GiB          │     4.6 │
│ tempAvg          │ 111.47 MiB      │ 1.99 GiB          │    18.3 │
│ snowDepth        │ 44.88 MiB       │ 1.99 GiB          │   45.45 │
│ snowfall         │ 42.50 MiB       │ 1.99 GiB          │      48 │
│ date             │ 24.55 MiB       │ 3.98 GiB          │  166.18 │
│ weatherType      │ 16.73 MiB       │ 1020.00 MiB       │   60.96 │
│ averageWindSpeed │ 12.28 MiB       │ 1.99 GiB          │  166.14 │
│ maxWindSpeed     │ 8.38 MiB        │ 1.99 GiB          │  243.41 │
│ name             │ 4.11 MiB        │ 1.94 GiB          │  482.25 │
│ lat              │ 3.62 MiB        │ 3.98 GiB          │ 1127.58 │
│ lon              │ 3.61 MiB        │ 3.98 GiB          │ 1129.96 │
│ station_id       │ 3.53 MiB        │ 1.94 GiB          │  561.62 │
│ percentDailySun  │ 2.01 MiB        │ 1020.00 MiB       │  507.31 │
│ elevation        │ 1.92 MiB        │ 1.99 GiB          │ 1065.16 │
└──────────────────┴─────────────────┴───────────────────┴─────────┘

16 rows in set. Elapsed: 0.007 sec.
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    sum(data_uncompressed_bytes) / sum(data_compressed_bytes) AS compression_ratio
FROM system.columns
WHERE table = 'noaa_codec_v4'
```

```text
┌─compressed_size─┬─uncompressed_size─┬─compression_ratio─┐
│ 1.74 GiB        │ 35.75 GiB         │ 20.57648186922219 │
└─────────────────┴───────────────────┴───────────────────┘

1 row in set. Elapsed: 0.005 sec.
```

不错，压缩体积减少了一半以上。不过这几乎完全归功于 `date` 字段——它降到了 22.41MB！（这很有效，因为 1 天的间隔把数据压到了个位数。）其他列的压缩比并没有改善，有些还变差了，例如 `precipitation`。这初看有点意外，但很大程度上可以归因于数据稀疏（以及裸 ZSTD 的有效性！）：很多列里有大量 0，也就是很多站点只做过一两次测量。

```sql
SELECT
    countIf(precipitation = 0) AS num_empty,
    countIf(precipitation > 0) AS num_non_zero,
    num_empty / (num_empty + num_non_zero) AS ratio
FROM noaa
```

```text
┌─num_empty─┬─num_non_zero─┬──────────────ratio─┐
│ 792201587 │    284680862 │ 0.7356435121917378 │
└───────────┴──────────────┴────────────────────┘
```

```sql
SELECT
    countIf(snowDepth = 0) AS num_empty,
    countIf(snowDepth > 0) AS num_non_zero,
    num_empty / (num_empty + num_non_zero) AS ratio
FROM noaa
```

```text
┌──num_empty─┬─num_non_zero─┬──────────────ratio─┐
│ 1032675925 │     44206524 │ 0.9589495361902773 │
└────────────┴──────────────┴────────────────────┘
```

```sql
SELECT
    countIf(maxWindSpeed = 0) AS num_empty,
    countIf(maxWindSpeed > 0) AS num_non_zero,
    num_empty / (num_empty + num_non_zero) AS ratio
FROM noaa
```

```text
┌──num_empty─┬─num_non_zero─┬────────────ratio─┐
│ 1071299364 │      5583085 │ 0.99481551119606 │
└────────────┴──────────────┴──────────────────┘
```

```sql
-- (与 tempMin 类似)
SELECT
    countIf(tempMax = 0) AS num_empty,
    countIf(tempMax > 0) AS num_non_zero,
    num_empty / (num_empty + num_non_zero) AS ratio
FROM noaa
```

```text
┌─num_empty─┬─num_non_zero─┬──────────────ratio─┐
│ 639614575 │    396462468 │ 0.6173426767067167 │
└───────────┴──────────────┴────────────────────┘
```

到这一步，我们决定试试整数还支持的其他编码。下面给出 [Gorilla](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#gorilla)、[DoubleDelta](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#doubledelta) 和 [T64](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#t64) 的效果。我们还测试了它们与 LZ4、ZSTD 压缩组合时的有效性。

[![各列在所有 codec 组合下的压缩体积对比](https://clickhouse.com/uploads/all_columns_codecs_f9e774e861.png)](https://docs.google.com/spreadsheets/d/e/2PACX-1vT9oJUy8Au8Nyn4coQq2wP_VOk2xyT_ka3QES1FW-ouykEKPAMUjBhKFheuwZgtSigL7X1zaue0OuLX/pubchart?oid=946997342&format=interactive)

不带 codec 的 `date` 取值显然让这张图很难读。把这些值去掉，就能更清楚地看出哪些 codec 有效。

[![去掉 date 列后各 codec 的压缩体积对比](https://clickhouse.com/uploads/codecs_compressed_no_date_23744f454a.png)](https://docs.google.com/spreadsheets/d/e/2PACX-1vT9oJUy8Au8Nyn4coQq2wP_VOk2xyT_ka3QES1FW-ouykEKPAMUjBhKFheuwZgtSigL7X1zaue0OuLX/pubchart?oid=1358838174&format=interactive)

一眼就能看出，除了 `date`，没有一个 codec 带来剧烈的节省；但 T64 与 ZSTD 组合时，通常能让我们最大的几个整数字段体积减少约 25%。T64 把数据分成 64 个整数一块，放进 64×64 的位矩阵，做转置，然后截掉高位上「没用到的」0 位。

![Gorilla 与 T64 的编码思路](https://clickhouse.com/uploads/gorilla_v2_d37069f514.png)

一个块里的最大值越小，压缩就越好。这意味着 T64 在两种情况下有效：真实取值远小于数据类型能表达的范围，或者该列填充很稀疏（只有极少数非零值）。我们的列满足其中之一——要么非常稀疏，要么取值相对 UInt16 的范围来说很小。这正好印证了我们的观点：codec 必须匹配你的数据分布才有效！

有意思的是，在 ZSTD 存在的情况下，大多数 codec 基本无效，裸 ZSTD（不用 codec，也是 Cloud 的默认值）在很多情况下反而是第二好的压缩。ZSTD 只有在与 Delta 编码组合时才稳定获益。

一个简单的查询就能确认每列最有效的 codec。

```sql
SELECT
    name,
    if(argMin(compression_codec, data_compressed_bytes) != '', argMin(compression_codec, data_compressed_bytes), 'DEFAULT') AS best_codec,
    formatReadableSize(min(data_compressed_bytes)) AS compressed_size
FROM system.columns
WHERE table LIKE 'noaa%'
GROUP BY name
```

```text
┌─name─────────────┬─best_codec──────────────────┬─compressed_size─┐
│ snowfall         │ CODEC(T64, ZSTD(1))         │ 28.35 MiB       │
│ tempMax          │ CODEC(T64, ZSTD(1))         │ 394.96 MiB      │
│ lat              │ DEFAULT                     │ 3.46 MiB        │
│ tempMin          │ CODEC(T64, ZSTD(1))         │ 382.42 MiB      │
│ date             │ CODEC(DoubleDelta, ZSTD(1)) │ 24.11 MiB       │
│ tempAvg          │ CODEC(T64, ZSTD(1))         │ 101.30 MiB      │
│ lon              │ DEFAULT                     │ 3.47 MiB        │
│ name             │ DEFAULT                     │ 4.20 MiB        │
│ location         │ DEFAULT                     │ 15.00 MiB       │
│ weatherType      │ DEFAULT                     │ 16.30 MiB       │
│ elevation        │ DEFAULT                     │ 1.84 MiB        │
│ station_id       │ DEFAULT                     │ 2.95 MiB        │
│ snowDepth        │ CODEC(ZSTD(1))              │ 41.74 MiB       │
│ precipitation    │ CODEC(T64, ZSTD(1))         │ 408.17 MiB      │
│ averageWindSpeed │ CODEC(T64, ZSTD(1))         │ 9.33 MiB        │
│ maxWindSpeed     │ CODEC(T64, ZSTD(1))         │ 6.14 MiB        │
│ percentDailySun  │ DEFAULT                     │ 1.46 MiB        │
└──────────────────┴─────────────────────────────┴─────────────────┘
```

目前的改动已经带来可观的存储节省。如果存储密度是首要目标，还有几种办法可以继续改进。一个选择是把 ZSTD 压缩级别调高。我们用上面的 schema 建表，但提高 ZSTD 压缩级别。下面展示级别 `3`、`6`、`9` 的差异。

[![ZSTD 压缩级别 3、6、9 的存储收益对比](https://clickhouse.com/uploads/compression_impact_c24d5fb6ef.png)](https://docs.google.com/spreadsheets/d/e/2PACX-1vTkXHNnZwnihIB3UfsdD-4vUYiD5QF8KlF_h7O9fM7DExEmFgPkqDrmVYfhX_rzfdVEbV4_Dd2Va5GJ/pubchart?oid=903545108&format=interactive)

很明显，在这个案例里提高压缩级别带来的存储减少很小，即使继续提高（[最高 22](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#zstd)）也几乎不会有改善。我们不太可能为这点收益去承担查询时的解压代价。

> **Note**
>
> 这里还可以进一步探索 `min_compress_block_size` 和 `max_compress_block_size` 这两个设置。调大它们可能改善压缩，但代价是那些只命中少量 block 的查询读取延迟变大，因为需要解压更多数据。这个练习留给读者。

我们的最后一个测试是看能否用浮点 codec Gorilla 和 FPC 压缩原先的 `location` 字段。结果如下，分别展示带与不带 ZSTD、LZ4 的情况。注意我们仍把 `location` 拆成代表经纬度的两个 `Float32` 列，因为不需要 `Float64` 的精度，也不想承担 `Point` 浪费的位数。

[![Gorilla 与 FPC 在浮点列上的压缩效果](https://clickhouse.com/uploads/float_compression_84007a0cc8.png)](https://docs.google.com/spreadsheets/d/e/2PACX-1vTkXHNnZwnihIB3UfsdD-4vUYiD5QF8KlF_h7O9fM7DExEmFgPkqDrmVYfhX_rzfdVEbV4_Dd2Va5GJ/pubchart?oid=1623502978&format=interactive)

可能有点意外：FPC 和 Gorilla 反而增加了存储需求。把这些列去掉之后，裸 ZSTD 胜过任何 codec。把 ZSTD 压缩级别提到 3 也没有真正的好处。

[![lat / lon 两列在各种浮点 codec 下的体积](https://clickhouse.com/uploads/lat_lon_compression_2d6017b09e.png)](https://docs.google.com/spreadsheets/d/e/2PACX-1vTkXHNnZwnihIB3UfsdD-4vUYiD5QF8KlF_h7O9fM7DExEmFgPkqDrmVYfhX_rzfdVEbV4_Dd2Va5GJ/pubchart?oid=2008910962&format=interactive)

所以最终的 schema 是：

```sql
CREATE TABLE noaa_codec_optimal
(
   `station_id` LowCardinality(String),
   `date` Date32 CODEC(DoubleDelta, ZSTD(1)),
   `tempAvg` Int16 CODEC(T64, ZSTD(1)),
   `tempMax` Int16 CODEC(T64, ZSTD(1)),
   `tempMin` Int16 CODEC(T64, ZSTD(1)) ,
   `precipitation` UInt16 CODEC(T64, ZSTD(1)) ,
   `snowfall` UInt16 CODEC(T64, ZSTD(1)) ,
   `snowDepth` UInt16 CODEC(ZSTD(1)),
   `percentDailySun` UInt8,
   `averageWindSpeed` UInt16 CODEC(T64, ZSTD(1)),
   `maxWindSpeed` UInt16 CODEC(T64, ZSTD(1)),
   `weatherType` Enum8('Normal' = 0, 'Fog' = 1, 'Heavy Fog' = 2, 'Thunder' = 3, 'Small Hail' = 4, 'Hail' = 5, 'Glaze' = 6, 'Dust/Ash' = 7, 'Smoke/Haze' = 8, 'Blowing/Drifting Snow' = 9, 'Tornado' = 10, 'High Winds' = 11, 'Blowing Spray' = 12, 'Mist' = 13, 'Drizzle' = 14, 'Freezing Drizzle' = 15, 'Rain' = 16, 'Freezing Rain' = 17, 'Snow' = 18, 'Unknown Precipitation' = 19, 'Ground Fog' = 21, 'Freezing Fog' = 22),
   `lat` Float32,
   `lon` Float32,
   `elevation` Int16,
   `name` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (station_id, date)
```

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_optimal'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC
```

```text
┌─name─────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ precipitation    │ 416.51 MiB      │ 2.01 GiB          │    4.93 │
│ tempMax          │ 400.70 MiB      │ 2.01 GiB          │    5.13 │
│ tempMin          │ 388.00 MiB      │ 2.01 GiB          │    5.29 │
│ tempAvg          │ 101.50 MiB      │ 2.01 GiB          │   20.24 │
│ snowDepth        │ 43.48 MiB       │ 2.01 GiB          │   47.24 │
│ snowfall         │ 28.72 MiB       │ 2.01 GiB          │   71.51 │
│ date             │ 24.28 MiB       │ 4.01 GiB          │  169.17 │
│ weatherType      │ 16.90 MiB       │ 1.00 GiB          │   60.76 │
│ averageWindSpeed │ 9.37 MiB        │ 2.01 GiB          │  219.32 │
│ maxWindSpeed     │ 6.17 MiB        │ 2.01 GiB          │  332.67 │
│ name             │ 5.07 MiB        │ 1.98 GiB          │  400.41 │
│ station_id       │ 4.52 MiB        │ 1.97 GiB          │  447.45 │
│ lat              │ 3.64 MiB        │ 4.01 GiB          │ 1128.65 │
│ lon              │ 3.63 MiB        │ 4.01 GiB          │ 1130.98 │
│ elevation        │ 1.93 MiB        │ 2.01 GiB          │ 1066.81 │
│ percentDailySun  │ 1.56 MiB        │ 1.00 GiB          │  658.76 │
└──────────────────┴─────────────────┴───────────────────┴─────────┘
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'noaa_codec_optimal'
```

```text
┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 1.42 GiB        │ 36.05 GiB         │ 25.36 │
└─────────────────┴───────────────────┴───────┘
```

从最初未优化的 schema 出发，我们通过类型优化把未压缩体积从 135GB 降到约 36GB，又通过 codec 把压缩体积从 4GB 降到 1.4GB。

{{< figure src="/images/posts/clickhouse/blog-0724-optimize-clickhouse-codecs-compression-schema/01-flow.svg" caption="四版 schema 的演进：先按取值范围收紧整数类型，再改编码表示（Enum8 / LowCardinality / Point 拆成两个 Float32），最后叠加列级 codec，未压缩体积降到约三分之一、压缩体积降到约三分之一。" >}}

在托管 play.clickhouse.com 的大规格实例上，我们不指望查询性能有多大变化——即便是原来 4GB 的压缩体积也能放进本地文件系统缓存。反过来说，这个存储优化后的 schema 对我们的测试查询性能也没有负面影响（实际上还需要测更多查询）：

```sql
SELECT
    elevation_range,
    uniq(station_id) AS num_stations,
    max(tempMax) / 10 AS max_temp,
    min(tempMin) / 10 AS min_temp,
    sum(precipitation) AS total_precipitation,
    avg(percentDailySun) AS avg_percent_sunshine,
    max(maxWindSpeed) AS max_wind_speed,
    sum(snowfall) AS total_snowfall
FROM noaa_codec_optimal
WHERE (date > '1970-01-01') AND (station_id IN (
    SELECT station_id
    FROM stations
    WHERE country_code = 'US'
))
GROUP BY floor(elevation, -2) AS elevation_range
ORDER BY elevation_range ASC
FORMAT `Null`
```

```text
0 rows in set. Elapsed: 1.235 sec. Processed 330.20 million rows, 6.48 GB (267.28 million rows/s., 5.25 GB/s.)
```

> 💡 **译注**：为什么「未压缩体积」在这份优化里比「压缩体积」更重要？因为 ClickHouse 的读取路径是：从磁盘或缓存取出压缩块 → 解压 → 在解压后的列数据上做向量化计算。查询耗时和内存峰值主要取决于解压后的数据量，而压缩后体积只影响 I/O 和缓存能装多少。这也解释了文中为什么把 `Int64` 换成 `Int16` 收益那么直接——不是压缩算法更聪明了，而是每行要解压的字节数本身就少了一半。反过来说，如果某个字段的值域确实需要 64 位，改用 `Int16` 就是错误优化，会静默截断。

## 一些通用建议

选择哪个 codec 和压缩算法，最终取决于你是否理解数据的特征以及 codec 与压缩算法的特性。我们鼓励你实测，同时也发现下面这些通用准则可以作为起点：

- **一路 ZSTD**——不带 codec 的 ZSTD 在压缩上常常胜过其他方案，至少也很有竞争力，对浮点数尤其如此。因此这是我们 ClickHouse Cloud 的默认压缩。
- **Delta 用于整数序列**——只要存在单调序列或相邻值之间的小 delta，基于 Delta 的 codec 就表现良好。更具体地说，只要导数是小数值，Delta codec 就有效。如果不是，值得试试 DoubleDelta（如果 Delta 得到的一阶导数已经很小，它通常加成不大）。单调增量恒定的序列压缩得更好——看看我们 `date` 字段上那戏剧性的节省就知道了。
- **未知模式可以试试 Gorilla 和 T64**——如果数据模式未知，值得试 Gorilla 和 T64。Gorilla 主要面向取值变化很小的浮点数据。它专门计算当前值与前一值的 XOR，并以紧凑二进制形式写出：相邻值相同时效果最好。更多信息参见 [Gorilla: A Fast, Scalable, In-Memory Time Series Database](http://www.vldb.org/pvldb/vol8/p1816-teller.pdf) 中关于 Compressing Values 的部分。它也可用于整数。不过在我们的测试里，裸 ZSTD 即使与它们组合也仍然胜过这些 codec。
- **T64 用于稀疏或小范围**——上文已经展示，T64 对稀疏数据或块内范围很小的数据有效。随机数请避开 T64。
- **浮点与 gauge 数据或许可用 Gorilla**——其他文章强调过 Gorilla 在浮点数据上的有效性，尤其是表示 gauge 读数（即随机尖峰）的数据。这与算法的性质相符，尽管我们上面的数据集里没有字段可以验证。我们上面的测试表明，至少在 Float32 上，ZSTD 提供了最好的浮点压缩。
- **Delta 改善 ZSTD**——ZSTD 对 delta 数据是有效的压缩器；反过来，delta 编码也能改善 ZSTD 的压缩。压缩级别高于 `3` 很少带来显著收益，但我们建议实测。在 ZSTD 存在时，其他 codec 很少能进一步改善——上面的结果已经证明了这一点。我们也见过报告称，在人工数据集上 LZ4 对 DoubleDelta 编码数据的压缩优于 ZSTD，但我们在真实数据集上还没找到证据。
- **能选 LZ4 就别选 ZSTD**——如果你在 LZ4 与 ZSTD 之间得到相当的压缩率，优先选前者，因为它解压更快、占用 CPU 更少。不过大多数情况下 ZSTD 会以明显优势胜过 LZ4。某些 codec 与 LZ4 组合时可能更快，同时提供与「不带 codec 的 ZSTD」相当的压缩率。不过这取决于具体数据，需要实测。

## 总结

- **先改类型，再改 codec**：这份数据上，类型优化把未压缩体积从 131.6 GiB 砍到 35.3 GiB（约 3.7 倍），codec 才把压缩体积从 3.81 GiB 压到 1.42 GiB。顺序反了会事倍功半——类型不对时，codec 是在为浪费的位数买单。
- **未压缩体积决定查询成本**：解压后的数据量才是向量化计算真正要处理的数据量，也决定内存峰值；压缩体积只影响 I/O 与缓存命中。两者都要看，但别只盯 `compressed_size`。
- **裸 ZSTD 是被低估的默认值**：除了等间隔日期这类强模式列，codec 的收益普遍有限；在浮点列上 Gorilla 和 FPC 甚至会让体积变大。
- **T64 的适用条件是「块内最大值很小」**：稀疏填充或值域远小于类型范围的列才有效，随机数上不要用。
- **压缩级别不是旋钮**：从 1 提到 3/6/9 收益极小，却要付出查询时解压变慢的代价；默认 1 级在这个场景已经是正确选择。
- 文中所有数字都在 `play.clickhouse.com` 的 `blogs` 库上可复现，迁移到自己数据前请用等价查询重测——不同分布的结论可能完全相反。
