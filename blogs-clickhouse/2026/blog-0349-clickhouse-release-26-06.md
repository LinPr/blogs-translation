# ClickHouse 26.6 发布：假设性 skip index、级联可刷新物化视图与流式查询

> 原文标题：ClickHouse Release 26.6
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-06
> 发布日期：2026-07-17
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.6 是**破纪录的一个版本**：**56** 个新功能、**79** 项性能优化、**366** 个 bug 修复，恰逢 [ClickHouse 开源十周年](https://clickhouse.com/blog/open-source-10)。
- **假设性 skip index**（`CREATE HYPOTHETICAL INDEX` + `EXPLAIN WHATIF`）让你在**不真正建索引**的前提下估算收益：UK 房价数据集上，每 granule 一个 set 索引可跳过 92% 的 granule，每 128 granule 一个只能跳过 77%。索引只活在当前会话里。
- **可刷新物化视图支持级联刷新**：下游视图可以只写 `REFRESH DEPENDS ON <上游视图>`，不再需要自己的定时器，避免各阶段因调度漂移而积压整轮刷新周期。
- `ALTER TABLE … MODIFY COLUMN … ADD ENUM VALUES(...)` 可以只追加新的枚举值，不必重复列出所有旧值。
- CLI 内置 `help <topic>`，背后是新表 `system.documentation`（Function 1593 条、Setting 1549 条、Server Setting 412 条等）。
- clickhouse-local 可用 `SYSTEM START LISTEN TCP/HTTP` 临时变成服务端；`PNG` 输出格式、GeoJSON 与 MVT 地图瓦片函数、实验性流式查询（`STREAM`）、`aiEmbed`、量化编解码函数，以及 workload 级内存预留也一并加入。

## 导读

26.6 最有意思的不是某个单点提速，而是几个「先试再上」的能力：假设性索引让你在花几小时重建索引之前就知道能跳掉多少 granule；`SYSTEM START LISTEN` 让 clickhouse-local 从一次性分析工具变成可以连上去调一会儿的临时服务；流式查询则把「查询会结束」这个前提拿掉了。同时也有两个面向生产的改动：可刷新物化视图的依赖调度被重写，workload 调度器开始管内存。读完这篇你会知道哪些功能现在可以放心用、哪些还挂着 experimental 标签。

---

又过了一个月，又到了发布新版本的时候，而这个版本很特别——它是 [ClickHouse 开源的十周年](https://clickhouse.com/blog/open-source-10)。

ClickHouse 26.6 版本是一个**破纪录的版本**，包含 56 个新功能 🌞、79 项性能优化 🏖️、366 个 bug 修复 🍦。

本次发布引入了假设性 skip index、级联可刷新物化视图、对流式查询的实验性支持，以及更多内容！

## 新贡献者 {#new_contributors}

特别欢迎 26.6 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Aditya Chopra, Alasdair Brown, Almaz Kunpeissov, Andriy Yakovlev, Antonio Filipovic, Asya Shneerson, Avenir Voronov, Dmitriy Borisenko, Elian Gidoni, Hanzi Jiang, Harikrishnan Prabakaran, Joe Smith, Joey Yu, Le Zhang, Lefteris Gilmaz, Maksim Dergousov, Maksim Moisiuk, Mathuranath Metivier, Minh Vu, Mohamed Abdelhalim, Mohamed Hussain, MunMunMiao, Patrick Pichler, Ramarajusairajesh, Rory Shanks, SKULLFIRE07, Saarthak Gupta, Sacheendra Talluri, Sergey Kuznetsov, Thomas Cabral, Valerii Mordovskii, Valerii Petrov, Varoon Pazhyanur, Venkata Vineel, Vinayak Joshi, Walt Ribeiro, Youssef Kadry, abdelhalim, abduldjafar, alexbakharew, andyzzhao, bernardlim, daxzel, harikrishnan94, leonard9893, linjiayu, mzitnik, ofeliacode, siwakorn.r, sugaf1204, thewisenerd, uber, uwezkhan, valerypetrov, yousefQadry, zhiqiang-hhhh*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=-NmqMH9y4EY)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.6)。

## 假设性 skip index {#hypothetical_skip_indexes}

### 由 Yarik Briukhovetskyi 贡献

从 ClickHouse 26.6 起，可以在**不真正建索引**的情况下问「如果我加了这个 skip index 会怎样」。

假设性索引只存在于当前会话中，对其他会话不可见，会话结束即丢弃。

> 功能演示视频：[YouTube](https://www.youtube.com/watch?v=sm5f0vpiCRE)

我们在 [UK 房产数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)上试了试，先复制了几次分区，好有更多行可以折腾：

```sql
ALTER TABLE uk_price_paid
ATTACH PARTITION ID 'all'
FROM uk_price_paid;
```

现在有接近 5 亿行：

```sql
SELECT count() FROM uk_price_paid;
```

```plaintext
┌───count()─┐
│ 487239408 │ -- 487.24 million
└───────────┘

1 row in set. Elapsed: 0.006 sec.
```

我们跑下面这条查询找出伦敦成交最多的区：

```sql
SELECT district, count(), round(avg(price)) AS avgPrice
FROM uk_price_paid
WHERE town = 'LONDON'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```plaintext
┌─district────────────┬─count()─┬─avgPrice─┐
│ WANDSWORTH          │ 3258048 │   496367 │
│ LAMBETH             │ 2354352 │   402424 │
│ CITY OF WESTMINSTER │ 2164304 │  1215976 │ -- 1.22 million
│ TOWER HAMLETS       │ 2098864 │   473783 │
│ LEWISHAM            │ 2022208 │   291688 │
│ SOUTHWARK           │ 1998816 │   462604 │
│ BARNET              │ 1942384 │   449124 │
│ GREENWICH           │ 1874464 │   316369 │
│ WALTHAM FOREST      │ 1813360 │   270709 │
│ NEWHAM              │ 1706352 │   284768 │
└─────────────────────┴─────────┴──────────┘

10 rows in set. Elapsed: 0.317 sec. Processed 487.24 million rows, 1.20 GB (1.54 billion rows/s., 3.80 GB/s.)
Peak memory usage: 894.97 KiB.
```

我们大概可以通过在 `town` 列上加一个 set skip index 来改善这条查询的性能。

set skip index 会为指定数量的 granule 存储该列的唯一值。查询时，ClickHouse 可以查这个 skip index 集合，判断是否需要扫描某个（些）granule。

在 26.6 之前，我们得先真建出这个 skip index 再测试；而现在可以改建成一个假设性索引。而且我们打算建两个假设性索引，这样就能看出「每 granule 建一个索引」和「每 128 个 granule 建一个索引」的差别：

```sql
CREATE HYPOTHETICAL INDEX town_set_10_granularity_1
ON uk_price_paid (town)
TYPE set(10)
GRANULARITY 1;

CREATE HYPOTHETICAL INDEX town_set_10_granularity_128
ON uk_price_paid (town)
TYPE set(10)
GRANULARITY 128;
```

建好之后，我们就可以给按区统计的查询加上 `EXPLAIN WHATIF` 前缀：

```sql
EXPLAIN WHATIF
SELECT district, count(), round(avg(price)) AS avgPrice
FROM uk_price_paid
WHERE town = 'LONDON'
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

运行这条查询时，ClickHouse 会读取表数据来在内存里构建候选索引，并把这期间的读取量计入会话的读取限额与配额。运行输出如下：

```text
┌─explain───────────────────────────────────────────────┐
│ Baseline (after PK + partition + existing indexes):   │
│   table:       default.uk_price_paid                  │
│   parts:       3                                      │
│   marks:       59479                                  │
│   est_bytes:   831.90 MiB                             │
│                                                       │
│ With town_set_10_granularity_128 (set, hypothetical): │
│   status:       applicable                            │
│   marks:        13702                                 │
│   est_bytes:    191.64 MiB                            │
│   skip_ratio:   77.0%                                 │
│                                                       │
│ Estimation:                                           │
│   source:           empirical                         │
│   empirical_status: ok                                │
│   sampled_parts:    3 / 3                             │
│   sampled_marks:    59479 / 118964                    │
│   elapsed_us:       3826267                           │
│                                                       │
│ With town_set_10_granularity_1 (set, hypothetical):   │
│   status:       applicable                            │
│   marks:        4663                                  │
│   est_bytes:    65.22 MiB                             │
│   skip_ratio:   92.2%                                 │
│                                                       │
│ Estimation:                                           │
│   source:           empirical                         │
│   empirical_status: ok                                │
│   sampled_parts:    3 / 3                             │
│   sampled_marks:    59479 / 118964                    │
│   elapsed_us:       4283731                           │
│                                                       │
└───────────────────────────────────────────────────────┘

32 rows in set. Elapsed: 8.115 sec. Processed 974.48 million rows, 1.95 GB (120.08 million rows/s., 240.11 MB/s.)
Peak memory usage: 269.35 KiB.
```

如果看第 12 行，可以看到 128 granule 粒度的索引对这条查询会跳过 77% 的 granule；而第 25 行显示，每 granule 一个索引会跳过 92% 的 granule。

这就在「是否要建 skip index、用哪些设置」这个决定之前，先给了我们有用的信息。

> 💡 **译注**：为什么「先估算再建」这件事在 ClickHouse 里特别值钱？因为 skip index 的代价是**不可逆的写放大**：建索引要重写全部 part（本文这种 5 亿行的表要跑好几分钟到十几分钟），建错了想删掉又得再重写一次，期间还会占用 merge 的资源。假设性索引把「建 → 测 → 发现没用 → 删」这个循环压缩成一次 `EXPLAIN WHATIF`，代价只是把数据读一遍。注意它给出的 `marks` 是**基于采样的经验估算**（`source: empirical`），不是精确值，所以拿它做「建还是不建」的决策可以，拿它当 SLA 数字不行。

## 级联可刷新物化视图 {#cascading_refreshable_materialized_views}

### 由 Michael Kolupaev 贡献

ClickHouse 26.6 对可刷新物化视图的依赖机制做了一次重构。

在这个版本之前，虽然可以在可刷新物化视图之间建立依赖关系，但被依赖的视图仍然按自己独立的定时器运行。这意味着一旦调度漂移，延迟就会在各级之间累积，视图可能整整跳过或滞后一个刷新周期。

我们来看看如何用下面这组表示 IMDB 数据的表来搭建：

```sql
CREATE TABLE actor_summary
(
    `id` UInt32,
    `name` String,
    `movies` UInt16,
    `avg_rank` Float32,
    `genres` UInt16,
    `directors` UInt16,
    `updated_at` DateTime
)
ENGINE = MergeTree
ORDER BY movies;
```

```sql
CREATE TABLE actor_rank
(
    `id` UInt32,
    `name` String,
    `movies` UInt16,
    `avg_rank` Float32,
    `genres` UInt16,
    `directors` UInt16,
    `updated_at` DateTime
)
ENGINE = MergeTree
ORDER BY movies;
```

```sql
CREATE TABLE actor_rank_over_time
(
    `id` UInt32,
    `name` String,
    `avg_rank` Float32,
    `as_of` DateTime
)
ENGINE = MergeTree
ORDER BY as_of;
```

我们此前是这样填充这些表的：

```sql
CREATE MATERIALIZED VIEW actor_summary_mv
REFRESH EVERY 2 MINUTES TO actor_summary AS
...
```

```sql
CREATE MATERIALIZED VIEW actor_rank_mv
REFRESH EVERY 1 MINUTE DEPENDS ON actor_summary_mv
TO imdb.actor_rank AS
SELECT *
FROM actor_summary
WHERE movies > 10
ORDER BY avg_rank DESC
LIMIT 5;
```

```sql
CREATE MATERIALIZED VIEW actor_rank_over_time_mv
REFRESH EVERY 1 MINUTE DEPENDS ON actor_rank_mv
APPEND
TO imdb.actor_rank_over_time AS
SELECT id, name, avg_rank, now() AS as_of
FROM actor_rank
ORDER BY avg_rank DESC
LIMIT 1;
```

现在，只有 `actor_summary_mv` 有定时器，而 `actor_rank_mv` 和 `actor_rank_over_time_mv` 都不需要再指定定时器。于是最终写法变成这样：

```sql
CREATE MATERIALIZED VIEW actor_summary_mv
REFRESH EVERY 2 MINUTES TO actor_summary AS
...
```

```sql
CREATE MATERIALIZED VIEW actor_rank_mv
REFRESH DEPENDS ON actor_summary_mv
TO imdb.actor_rank AS
SELECT *
FROM actor_summary
WHERE movies > 10
ORDER BY avg_rank DESC
LIMIT 5;
```

```sql
CREATE MATERIALIZED VIEW actor_rank_over_time_mv
REFRESH DEPENDS ON actor_rank_mv
APPEND
TO actor_rank_over_time AS
SELECT id, name, avg_rank, now() AS as_of
FROM imdb.actor_rank
ORDER BY avg_rank DESC
LIMIT 1;
```

{{< figure src="/images/posts/clickhouse/blog-0349-clickhouse-release-26-06/01-flow.svg" caption="级联刷新的依赖链：只有最上游视图持有定时器，刷新完成后沿依赖边逐级触发下游，下游不再与上游各自计时因而不会漂移。" >}}

## ALTER TABLE … ADD ENUM VALUES {#alter_table_add_enum_values}

### 由 Ilya Golshtein 贡献

我们可以用下面的查询找出 `uk_price_paid` 表里的枚举列：

```sql
SELECT name, type
FROM system.columns
WHERE table = 'uk_price_paid'
  AND database = 'default'
  AND type LIKE 'Enum%'
FORMAT Vertical;
```

```plaintext
Row 1:
──────
name: type
type: Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4)

Row 2:
──────
name: duration
type: Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2)
```

在 ClickHouse 26.6 之前，如果我们想新增一个枚举值，就必须同时把已有的值也列出来：

```sql
ALTER TABLE uk_price_paid
MODIFY COLUMN type Enum8(
 'other' = 0,
 'terraced' = 1,
 'semi-detached' = 2,
 'detached' = 3,
 'flat' = 4,
 'royal' = 5
);
```

现在可以用 `ADD ENUM VALUES` 语法只追加新值：

```sql
ALTER TABLE uk_price_paid
MODIFY COLUMN type
ADD ENUM VALUES('royal' = 5);
```

如果再跑一遍查看枚举列的查询：

```plaintext
Row 1:
──────
name: type
type: Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'royal' = 5)

Row 2:
──────
name: duration
type: Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2)

2 rows in set. Elapsed: 0.006 sec.
```

## CLI 里的 help {#help_in_the_cli}

### 由 Alexey Milovidov 贡献

如果你正待在 ClickHouse 的世界里、需要查点文档，不必离开 CLI 去搜文档或问你的 AI agent。直接输入 `help` 加上主题，就能拿到行内的文档。

```bash
help Geometry;
```

```plaintext
GEOMETRY  (Data Type)
─────────────────────────────────────────────────────────────────────────────────────────

Alias of Geometry.

Geometry  (Data Type)
─────────────────────────────────────────────────────────────────────────────────────────

Geometry is a Variant type that can hold any of the geometric data types: Point,
LineString, MultiLineString, Polygon, MultiPolygon, or Ring.

Syntax

    Geometry

Related: Point
```

这背后是新的 `system.documentation` 表，你也可以直接查询它：

```sql
SELECT type, count()
FROM system.documentation
GROUP BY type
ORDER by count() DESC
LIMIT 10;
```

```plaintext
┌─type───────────────┬─count()─┐
│ Function           │    1593 │
│ Setting            │    1549 │
│ Server Setting     │     412 │
│ MergeTree Setting  │     316 │
│ Aggregate Function │     197 │
│ Data Type          │     140 │
│ Format             │     109 │
│ Table Engine       │      79 │
│ Table Function     │      66 │
│ Dictionary Layout  │      19 │
└────────────────────┴─────────┘

10 rows in set. Elapsed: 0.019 sec. Processed 4.54 thousand rows, 4.36 MB (240.42 thousand rows/s., 230.69 MB/s.)
Peak memory usage: 6.18 MiB.
```

## 把 clickhouse-local 变成服务端 {#transform_clickhouse_local_to_a_server}

### 由 Alexey Milovidov 贡献

[clickhouse-local](https://clickhouse.com/docs/concepts/features/tools-and-utilities/clickhouse-local) 是我们做临时数据分析的首选工具，但有时你会想把自己这个 ClickHouse 实例接到外部工具上，而此前这并不方便。

从 26.6 起，你可以让 clickhouse-local 当场监听连接：

```sql
SYSTEM START LISTEN TCP;
SYSTEM START LISTEN HTTP;
```

然后就可以像连接 ClickHouse Server 那样，用 ClickHouse Client 连上去：

```bash
./clickhouse client -mn
```

```plaintext
ClickHouse client version 26.7.1.22 (official build).
Connecting to localhost:9000 as user default.
Connected to ClickHouse server version 26.7.1.
```

```bash
SHOW TABLES;
```

```plaintext
┌─name──────────┐
│ uk_price_paid │
└───────────────┘

1 row in set. Elapsed: 0.002 sec.
```

我们也可以访问 http://localhost:8123 打开 Web UI。在这里可以点 `Schema visualizer`，看到一个新的界面，它会画出你数据库的依赖图，包含表、物化视图和字典。我们这张图没什么意思，因为只有一张表：

![Screenshot 2026-07-02 at 09.51.19.png](https://clickhouse.com/uploads/Screenshot_2026_07_02_at_09_51_19_284793b97a.png)

希望你的图更好看！

用完之后，停止监听这些端口也很简单：

```sql
SYSTEM STOP LISTEN TCP;
SYSTEM STOP LISTEN HTTP;
```

## 更轻更快的查询启动 {#lighter_faster_query_startup}

### 由 Raúl Marín、Dmitry Novik、Max Justus Spransy、Azat Khuzhin 贡献

26.6 里有一系列改进，显著降低了简单查询的每查询开销。

尤其是深层嵌套的查询，现在的分析效率更高了。我们来跑下面这条（没必要这么复杂的）查询：

```sql
SELECT * FROM (SELECT * FROM (SELECT * FROM (SELECT * FROM (
SELECT * FROM (SELECT * FROM (SELECT * FROM (SELECT * FROM (
SELECT * FROM (SELECT * FROM (SELECT * FROM (SELECT * FROM (
SELECT * FROM (SELECT * FROM (SELECT * FROM (SELECT * FROM (
SELECT * FROM (SELECT * FROM (SELECT * FROM (
    SELECT * FROM uk_price_paid LIMIT 10
))))))))))))))))))));
```

在 26.5 上：

```plaintext
10 rows in set. Elapsed: 0.098 sec.
10 rows in set. Elapsed: 0.102 sec.
10 rows in set. Elapsed: 0.100 sec.
```

在 26.6 上：

```plaintext
10 rows in set. Elapsed: 0.030 sec.
10 rows in set. Elapsed: 0.036 sec.
10 rows in set. Elapsed: 0.050 sec.
```

26.6 上的最好成绩是 30 毫秒，26.5 上是 98 毫秒，约 3 倍提升。

## 流式查询（Continuous queries） {#continuous_queries}

### 由 Mikhail Artemenko 贡献

我们还以实验模式引入了流式查询。现在你可以通过在查询末尾加上 `STREAM` 写出一条永不结束的查询。随着新行被插入，这条查询会持续输出它们。

要启用这个功能，可以用下面这个设置：

```bash
SET enable_streaming_queries = 1;
```

然后就可以写一条会阻塞、并持续流出新行的查询：

```sql
SELECT id, msg
FROM live_events STREAM;
```

随着新行被写入 `live_events`，它们会被上面这条查询返回。

这个功能还可以用在带游标（cursor）的更高级模式里：

```sql
SELECT _block_number AS bn, _block_offset AS bo, id, msg
FROM events STREAM
CURSOR {'all': {'block_number': 2, 'block_offset': 0}};
```

## PNG 输出格式

### 由 Maksim Dergousov 贡献

26.6 引入了 `PNG` 输出格式，可以把查询结果渲染成一张图片。它按「一行一个像素（r、g、b 或 v）」工作，像素坐标（x、y）可以隐式或显式给出。例如：

```sql
WITH number DIV 1024 AS y, number MOD 1024 AS x,
  L2Norm((x - 512, y - 512)) / 512 AS radius, 60 AS stripe_size,
  round((atan2(x - 512, y - 512) / pi() * 180 + exp(radius) * 90)
    / stripe_size) * stripe_size AS alpha,
  radius <= 1 ? abs(1 - (radius - 0.5) * (radius - 0.5) * 4) : 0 AS a,
  colorOKLCHToSRGB((0.7, 0.15, alpha)) AS rgb
SELECT rgb.1::UInt8 AS r, rgb.2::UInt8 AS g, rgb.3::UInt8 AS b, a
FROM numbers(1048576) FORMAT PNG
```

![ClickHouse Query Result.png](https://clickhouse.com/uploads/Click_House_Query_Result_26f12077ea.png)

在这项能力的基础上，Alexey 做了 [RayTracer](https://github.com/ClickHouse/RayTracer)——一个完全用 ClickHouse SQL 查询写成的路径追踪渲染器，直接渲染输出 PNG。

## 地理空间（Geospatial）改进

### 由 Mark Needham、Alexey Milovidov、Saarthak Gupta 贡献

从 ClickHouse 26.6 起，你可以读取一个 GeoJSON feature collection，它会为每个 feature 生成一行：

```sql
SELECT id, properties.name, toTypeName(geometry)
FROM file('places.geojson', GeoJSON);
```

| id | properties.name | geometry |
|----|----------------|----------|
| 1 | London | Geometry (Point) |
| 2 | square | Geometry (Polygon) |

Point、LineString、MultiLineString、Polygon 和 MultiPolygon 都原生支持。

你还可以用新的 MVT 函数直接从 ClickHouse 提供地图瓦片。

把经纬度投影到某个瓦片的像素空间：

```sql
SELECT MVTEncodeGeom((13.37, 52.52)::Point, 10, 550, 335);
```

```plaintext
┌─MVTEncodeGeo⋯, 550, 335)─┐
│ (124,3384)               │
└──────────────────────────┘
```

把一组几何聚合成一个二进制瓦片：

```sql
SELECT MVTEncode(geom_in_tile_space) FROM ...;
```

为 WHERE 子句取瓦片的包围盒：

```sql
SELECT MVTBoundingBox(12, 1205, 2557);
```

```plaintext
┌─MVTBoundingBox(12, 1205, 2557)───┐
│ {                               ↴│
│↳  "min_lon": -74.091796875,     ↴│
│↳  "min_lat": -40.84706035607121,↴│
│↳  "max_lon": -74.00390625,      ↴│
│↳  "max_lat": -40.78054143186031 ↴│
│↳}                                │
└──────────────────────────────────┘
```

支持的几何类型是 Point、线和多边形。

## aiEmbed

### 由 George Larionov 贡献

26.6 给 ClickHouse 里的一组实验性 AI 函数新增了 `aiEmbed`。

> 功能演示视频：[YouTube](https://www.youtube.com/watch?v=ZivamyYM_Tc)

我们用 Ollama 在本地看看怎么用它。首先配置一个命名集合（named collection），指向 Ollama 的 embedding API 端点，使用 `qwen3-embedding` 模型：

```sql
CREATE NAMED COLLECTION ollama_credentials AS
    provider = 'openai',
    endpoint = 'http://localhost:11434/v1/embeddings',
    model = 'qwen3-embedding',
    api_key = 'ollama';
```

然后配置 AI 函数和我们的凭据：

```sql
SET allow_experimental_ai_functions = 1;
SET ai_function_credentials = 'ollama_credentials';
```

接着就可以调用 `aiEmbed` 函数了：

```sql
SELECT arraySlice(aiEmbed('Hello world'), 1, 10)
FORMAT Vertical;
```

```plaintext
Row 1:
──────
arraySlice(a⋯d'), 1, 10): [0.02529167,0.017939178,-0.017299227,-0.021381723,0.017130155,-0.025205782,-0.028271621,0.011541649,-0.02053676,0.021490935]

1 row in set. Elapsed: 0.192 sec.
```

## 量化（Quantization）函数

### 由 Alexey Milovidov 贡献

26.6 还加入了一个标量编解码器，可以把 embedding 的分量压缩到 8 位及以下：

```sql
SELECT quantizeBFloat16ToInt8(1.5::BFloat16);
```

```plaintext
┌─quantizeBFlo⋯BFloat16'))─┐
│                      107 │
└──────────────────────────┘
```

```sql
WITH quantizeBFloat16ToInt8(1.5::BFloat16) AS quantized
SELECT dequantizeInt8ToBFloat16(quantized);
```

```plaintext
┌─dequantizeIn⋯(quantized)─┐
│                      1.5 │
└──────────────────────────┘
```

我们可以用这个函数把向量索引缩小 4 倍（甚至更多），让相似度搜索更便宜。

## workload 的内存预留

### 由 Sergei Trifonov 贡献

从 ClickHouse 26.6 起，此前已经在管理 CPU、I/O 和并发的 workload 调度器，现在也管理内存。

我们先创建一个资源：

```sql
CREATE RESOURCE memory (MEMORY RESERVATION);
```

然后定义各种 workload：

```sql
CREATE WORKLOAD all;
CREATE WORKLOAD prod IN all SETTINGS max_memory = '100G';
CREATE WORKLOAD reports IN all SETTINGS max_memory = '20G';
CREATE WORKLOAD vasya IN reports SETTINGS weight = 1;
CREATE WORKLOAD petya IN reports SETTINGS weight = 2;
```

写查询时，可以这样把查询路由到某个 workload：

```sql
SELECT …
SETTINGS workload = 'prod';
```

---

## 总结

- **假设性 skip index 是这版最有实用价值的「省时间」功能**：`CREATE HYPOTHETICAL INDEX` + `EXPLAIN WHATIF` 能在不付重建索引代价的前提下拿到 `skip_ratio`；但它给的是基于采样的经验估算，且索引仅存活于当前会话，重启即消失。
- **级联可刷新物化视图解决了「调度漂移」而不是「刷新变快」**：只有最上游视图持有定时器，下游由依赖边驱动；收益体现在多级流水线的延迟稳定性上，单级视图用不到。
- **`ADD ENUM VALUES` 是纯语法糖，但省的是重复劳动**：枚举值多的时候，每次追加都要抄一遍全部旧值很容易出错；旧写法仍然可用，两者等价。
- **`system.documentation` 让文档变成了可查询的数据**：1593 个函数、1549 个设置的条目都在里面，可以按类型统计、按名字过滤，适合给内部平台做「设置项说明」的自动补全。
- **流式查询与 `aiEmbed` 仍带 experimental 标签**：前者要 `SET enable_streaming_queries = 1`，后者要 `allow_experimental_ai_functions`，不建议作为生产依赖，但适合评估「ClickHouse 能不能直接做持续查询/向量化」这类问题。
