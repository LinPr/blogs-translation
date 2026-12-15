# ClickHouse 24.5 版本发布

> 原文标题：ClickHouse Release 24.5
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-05
> 发布日期：2024-06-05
> 原文作者：ClickHouse

---

## 核心要点

- 24.5 包含 **19 个新特性、20 项性能优化、68 个缺陷修复**。
- 新增实验性数据类型 **`Dynamic`**，与 24.1 的 `Variant` 类似，但**不必预先声明**可接受的类型；需 `SET allow_experimental_dynamic_type = 1` 开启。
- **S3 上的归档文件可以直接读**：`s3('s3://bucket/*.zip :: *.csv', CSV)` 这种写法在 24.5 里可用，此前只支持本地文件系统上的归档。
- `CROSS JOIN` 内存占用大幅下降：同一查询在 24.4 峰值 51.77 GiB，24.5 关闭压缩是 19.06 GiB，开启默认压缩是 **5.36 GiB**（约 10 倍），并可把右侧表的数据块溢写到磁盘。
- 新增**非等值 JOIN 的实验性支持**，`ON` 子句里可以写 `<` 这类条件，需 `allow_experimental_join_condition = 1`。

## 导读

ClickHouse 24.5 的发布说明，三块内容各管一件不同的事。`Dynamic` 类型是半结构化数据路线图的下一步——和 `Variant` 的区别只在"要不要提前列出类型清单"。S3 归档读取把小文件打包这一常见做法从本地扩展到对象存储，省掉了先解压再导入的一步。最有实操价值的是 `CROSS JOIN` 的内存改造：同一张 10 亿行表的笛卡尔积，内存峰值从 51.77 GiB 一路压到 5.36 GiB，靠的是两档阈值触发 LZ4 压缩存储与溢写磁盘。读完你能判断什么时候该开 `Dynamic`、什么时候该把压缩阈值调成 0。

---

ClickHouse 24.5 版本包含 **19 个新特性** 🎁 **20 项性能优化** 🛷 **68 个缺陷修复** 🐛

## 新增贡献者

和往常一样，我们要特别欢迎 24.5 的所有新贡献者！ClickHouse 的流行很大程度上归功于社区的努力。看到社区不断壮大，总是让人心怀谦卑。

以下是新贡献者名单：

_Alex Katsman, Alexey Petrunyaka, Ali, Caio Ricciuti, Danila Puzov, Evgeniy Leko, Francisco Javier Jurado Moreno, Gabriel Martinez, Grégoire Pineau, KenL, Leticia Webb, Mattias Naarttijärvi, Maxim Alexeev, Michael Stetsyuk, Pazitiff9, Sariel, TTPO100AJIEX, Tomer Shafir, Vinay Suryadevara, Volodya, Volodya Giro, Volodyachan, Xiaofei Hu, ZhiHong Zhang, Zimu Li, anonymous, joe09@foxmail.com, p1rattttt, pet74alex, qiangxuhui, sarielwxm, v01dxyz, vinay92-ch, woodlzm, zhou, zzyReal666_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

原文此处嵌入了一段 YouTube 演示视频：[ClickHouse 24.5 版本发布讲解](https://www.youtube.com/watch?v=dURnKjLuZLg)。

你也可以[查看这次演讲的幻灯](https://presentations.clickhouse.com/release_24.5/)。

## Dynamic 数据类型

### 由 Pavel Kruglov 贡献

本次发布为半结构化数据引入了一个新的实验性数据类型。`Dynamic` 数据类型类似于[24.1 版本引入](https://clickhouse.com/blog/clickhouse-release-24-01)的 `Variant` 数据类型，但你不必预先指定可接受的类型。

举例来说，如果我们想允许 `String`、`UInt64` 和 `Array(String)` 三种值，就需要定义 `Variant(String, UInt64, Array(String))` 这样的列类型。而动态数据类型的等价写法就是 `Dynamic`，并且如果我们愿意，还可以往里面塞任意其他类型的值。

如果你想用这个数据类型，需要设置下面这个配置参数：

```
SET allow_experimental_dynamic_type = 1;
```

假设我们有一个文件 `sensors.json`，里面是传感器读数。这些读数的采集方式并不统一，也就是说值的类型是混杂的。

```
{"sensor_id": 1, "reading_time": "2024-06-05 12:00:00", "reading": 23.5}
{"sensor_id": 2, "reading_time": "2024-06-05 12:05:00", "reading": "OK"}
{"sensor_id": 3, "reading_time": "2024-06-05 12:10:00", "reading": 100}
{"sensor_id": 4, "reading_time": "2024-06-05 12:15:00", "reading": "62F"}
{"sensor_id": 5, "reading_time": "2024-06-05 12:20:00", "reading": 45.7}
{"sensor_id": 6, "reading_time": "2024-06-05 12:25:00", "reading": "ERROR"}
{"sensor_id": 7, "reading_time": "2024-06-05 12:30:00", "reading": "22.5C"}
```

这看起来正是 `Dynamic` 类型的好用场景，所以我们来建一张表：

```
CREATE TABLE sensor_readings (
    sensor_id UInt32,
    reading_time DateTime,
    reading Dynamic
) ENGINE = MergeTree()
ORDER BY (sensor_id, reading_time);
```

现在可以执行下面的查询来导入数据：

```
INSERT INTO sensor_readings
SELECT * FROM 'sensors.json';
```

接下来查询这张表，返回所有列，以及 `reading` 列中存储的值的底层类型：

```
SELECT
    sensor_id,
    reading_time,
    reading,
    dynamicType(reading) AS type
FROM sensor_readings

Query id: eb6bf220-1c08-42d5-8e9d-1f77247897c3

   ┌─sensor_id─┬────────reading_time─┬─reading─┬─type────┐
1. │         1 │ 2024-06-05 12:00:00 │ 23.5    │ Float64 │
2. │         2 │ 2024-06-05 12:05:00 │ OK      │ String  │
3. │         3 │ 2024-06-05 12:10:00 │ 100     │ Int64   │
4. │         4 │ 2024-06-05 12:15:00 │ 62F     │ String  │
5. │         5 │ 2024-06-05 12:20:00 │ 45.7    │ Float64 │
6. │         6 │ 2024-06-05 12:25:00 │ ERROR   │ String  │
7. │         7 │ 2024-06-05 12:30:00 │ 22.5C   │ String  │
   └───────────┴─────────────────────┴─────────┴─────────┘
```

如果我们只想取回使用某个特定类型的行，可以用 `dynamicElement` 函数或者等价的点语法：

```
SELECT
    sensor_id, reading_time,
    dynamicElement(reading, 'Float64') AS f1,
    reading.Float64 AS f2,
    dynamicElement(reading, 'Int64') AS f3,
    reading.Int64 AS f4
FROM sensor_readings;

Query id: add6fbca-6dcd-4413-9f1f-0566c94c1aab

   ┌─sensor_id─┬────────reading_time─┬───f1─┬───f2─┬───f3─┬───f4─┐
1. │         1 │ 2024-06-05 12:00:00 │ 23.5 │ 23.5 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
2. │         2 │ 2024-06-05 12:05:00 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
3. │         3 │ 2024-06-05 12:10:00 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │  100 │  100 │
4. │         4 │ 2024-06-05 12:15:00 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
5. │         5 │ 2024-06-05 12:20:00 │ 45.7 │ 45.7 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
6. │         6 │ 2024-06-05 12:25:00 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
7. │         7 │ 2024-06-05 12:30:00 │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
   └───────────┴─────────────────────┴──────┴──────┴──────┴──────┘
```

如果当类型是 `Int64` 或 `Float64` 时，我们想计算 `reading` 列的平均值，可以写下面这个查询：

```
SELECT avg(assumeNotNull(reading.Int64) + assumeNotNull(reading.Float64)) AS avg
FROM sensor_readings
WHERE dynamicType(reading) != 'String'

Query id: bb3fd8a6-07b3-4384-bd82-7515b7a1706f

   ┌──avg─┐
1. │ 56.4 │
   └──────┘
```

Dynamic 类型是一个更长周期项目的一部分，该项目的目标是[为 ClickHouse 增加半结构化列](https://github.com/ClickHouse/ClickHouse/issues/54864)。

> 💡 **译注**：`Dynamic` 和 `Variant` 的差别不在存储格式，而在"schema 是否提前确定"。`Variant` 要求你列出候选类型，好处是写入时的类型校验严格、列裁剪的代价可预估；`Dynamic` 把类型信息放到每个 granule 的元数据里，写入灵活，但读取时必须先探明每块的真实类型，所以按类型取子列（`reading.Float64`）本质上是一次动态分派、未命中就是 `NULL`。这也解释了为什么示例里要配 `assumeNotNull`——不这样写，`NULL + 数值` 会让整个表达式变成 `Nullable` 并可能返回 `NULL`。

## 从 S3 上的归档文件中读取数据

### 由 Dan Ivanik 贡献

从 23.8 版本起，只要归档文件（例如 zip/tar）位于本地文件系统上，就可以[从归档文件内部读取数据](https://clickhouse.com/videos/querying-archive-files-with-clickhouse)。在 24.5 版本中，这项能力扩展到了存放在 S3 上的归档文件。

我们查询一些包含 CSV 文件的 ZIP 文件，看看它是怎么工作的。先写一个列出内嵌 CSV 文件的查询：

```
SELECT _path
FROM s3('s3://umbrella-static/top-1m-2024-01-*.csv.zip :: *.csv', One)
ORDER BY _path ASC

Query id: 07de510c-229f-4223-aeb9-b2cd36224228

    ┌─_path─────────────────────────────────────────────────┐
 1. │ umbrella-static/top-1m-2024-01-01.csv.zip::top-1m.csv │
 2. │ umbrella-static/top-1m-2024-01-02.csv.zip::top-1m.csv │
 3. │ umbrella-static/top-1m-2024-01-03.csv.zip::top-1m.csv │
 4. │ umbrella-static/top-1m-2024-01-04.csv.zip::top-1m.csv │
 5. │ umbrella-static/top-1m-2024-01-05.csv.zip::top-1m.csv │
 6. │ umbrella-static/top-1m-2024-01-06.csv.zip::top-1m.csv │
 7. │ umbrella-static/top-1m-2024-01-07.csv.zip::top-1m.csv │
 8. │ umbrella-static/top-1m-2024-01-08.csv.zip::top-1m.csv │
 9. │ umbrella-static/top-1m-2024-01-09.csv.zip::top-1m.csv │
10. │ umbrella-static/top-1m-2024-01-10.csv.zip::top-1m.csv │
11. │ umbrella-static/top-1m-2024-01-11.csv.zip::top-1m.csv │
12. │ umbrella-static/top-1m-2024-01-12.csv.zip::top-1m.csv │
13. │ umbrella-static/top-1m-2024-01-13.csv.zip::top-1m.csv │
14. │ umbrella-static/top-1m-2024-01-14.csv.zip::top-1m.csv │
15. │ umbrella-static/top-1m-2024-01-15.csv.zip::top-1m.csv │
16. │ umbrella-static/top-1m-2024-01-16.csv.zip::top-1m.csv │
17. │ umbrella-static/top-1m-2024-01-17.csv.zip::top-1m.csv │
18. │ umbrella-static/top-1m-2024-01-18.csv.zip::top-1m.csv │
19. │ umbrella-static/top-1m-2024-01-19.csv.zip::top-1m.csv │
20. │ umbrella-static/top-1m-2024-01-20.csv.zip::top-1m.csv │
21. │ umbrella-static/top-1m-2024-01-21.csv.zip::top-1m.csv │
22. │ umbrella-static/top-1m-2024-01-22.csv.zip::top-1m.csv │
23. │ umbrella-static/top-1m-2024-01-23.csv.zip::top-1m.csv │
24. │ umbrella-static/top-1m-2024-01-24.csv.zip::top-1m.csv │
25. │ umbrella-static/top-1m-2024-01-25.csv.zip::top-1m.csv │
26. │ umbrella-static/top-1m-2024-01-26.csv.zip::top-1m.csv │
27. │ umbrella-static/top-1m-2024-01-27.csv.zip::top-1m.csv │
28. │ umbrella-static/top-1m-2024-01-28.csv.zip::top-1m.csv │
29. │ umbrella-static/top-1m-2024-01-29.csv.zip::top-1m.csv │
30. │ umbrella-static/top-1m-2024-01-30.csv.zip::top-1m.csv │
31. │ umbrella-static/top-1m-2024-01-31.csv.zip::top-1m.csv │
    └───────────────────────────────────────────────────────┘
```

所以一共有 31 个文件可用。接下来统计这些文件里总共有多少行数据：

```
SELECT
    _path,
    count()
FROM s3('s3://umbrella-static/top-1m-2024-01-*.csv.zip :: *.csv', CSV)
GROUP BY _path

Query id: 07de510c-229f-4223-aeb9-b2cd36224228

    ┌─_path─────────────────────────────────────────────────┬─count()─┐
 1. │ umbrella-static/top-1m-2024-01-21.csv.zip::top-1m.csv │ 1000000 │
 2. │ umbrella-static/top-1m-2024-01-07.csv.zip::top-1m.csv │ 1000000 │
 3. │ umbrella-static/top-1m-2024-01-30.csv.zip::top-1m.csv │ 1000000 │
 4. │ umbrella-static/top-1m-2024-01-16.csv.zip::top-1m.csv │ 1000000 │
 5. │ umbrella-static/top-1m-2024-01-10.csv.zip::top-1m.csv │ 1000000 │
 6. │ umbrella-static/top-1m-2024-01-27.csv.zip::top-1m.csv │ 1000000 │
 7. │ umbrella-static/top-1m-2024-01-01.csv.zip::top-1m.csv │ 1000000 │
 8. │ umbrella-static/top-1m-2024-01-29.csv.zip::top-1m.csv │ 1000000 │
 9. │ umbrella-static/top-1m-2024-01-13.csv.zip::top-1m.csv │ 1000000 │
10. │ umbrella-static/top-1m-2024-01-24.csv.zip::top-1m.csv │ 1000000 │
11. │ umbrella-static/top-1m-2024-01-02.csv.zip::top-1m.csv │ 1000000 │
12. │ umbrella-static/top-1m-2024-01-22.csv.zip::top-1m.csv │ 1000000 │
13. │ umbrella-static/top-1m-2024-01-18.csv.zip::top-1m.csv │ 1000000 │
14. │ umbrella-static/top-1m-2024-01-04.csv.zip::top-1m.csv │ 1000001 │
15. │ umbrella-static/top-1m-2024-01-15.csv.zip::top-1m.csv │ 1000000 │
16. │ umbrella-static/top-1m-2024-01-09.csv.zip::top-1m.csv │ 1000000 │
17. │ umbrella-static/top-1m-2024-01-06.csv.zip::top-1m.csv │ 1000000 │
18. │ umbrella-static/top-1m-2024-01-20.csv.zip::top-1m.csv │ 1000000 │
19. │ umbrella-static/top-1m-2024-01-17.csv.zip::top-1m.csv │ 1000000 │
20. │ umbrella-static/top-1m-2024-01-31.csv.zip::top-1m.csv │ 1000000 │
21. │ umbrella-static/top-1m-2024-01-11.csv.zip::top-1m.csv │ 1000000 │
22. │ umbrella-static/top-1m-2024-01-26.csv.zip::top-1m.csv │ 1000000 │
23. │ umbrella-static/top-1m-2024-01-12.csv.zip::top-1m.csv │ 1000000 │
24. │ umbrella-static/top-1m-2024-01-28.csv.zip::top-1m.csv │ 1000000 │
25. │ umbrella-static/top-1m-2024-01-03.csv.zip::top-1m.csv │ 1000001 │
26. │ umbrella-static/top-1m-2024-01-25.csv.zip::top-1m.csv │ 1000000 │
27. │ umbrella-static/top-1m-2024-01-05.csv.zip::top-1m.csv │ 1000000 │
28. │ umbrella-static/top-1m-2024-01-19.csv.zip::top-1m.csv │ 1000000 │
29. │ umbrella-static/top-1m-2024-01-23.csv.zip::top-1m.csv │ 1000000 │
30. │ umbrella-static/top-1m-2024-01-08.csv.zip::top-1m.csv │ 1000000 │
31. │ umbrella-static/top-1m-2024-01-14.csv.zip::top-1m.csv │ 1000000 │
    └───────────────────────────────────────────────────────┴─────────┘
```

每个文件大约 100 万行。我们来看其中几行。可以用 `DESCRIBE` 子句了解数据结构：

```
DESCRIBE TABLE s3('s3://umbrella-static/top-1m-2024-01-*.csv.zip :: *.csv', CSV)
SETTINGS describe_compact_output = 1

Query id: d5afed03-6c51-40f4-b457-1065479ef1a8

   ┌─name─┬─type─────────────┐
1. │ c1   │ Nullable(Int64)  │
2. │ c2   │ Nullable(String) │
   └──────┴──────────────────┘
```

最后，看几行具体数据：

```
SELECT *
FROM s3('s3://umbrella-static/top-1m-2024-01-*.csv.zip :: *.csv', CSV)
LIMIT 5

Query id: bd0d9bd9-19cb-4b2e-9f63-6b8ffaca85b1

   ┌─c1─┬─c2────────────────────────┐
1. │  1 │ google.com                │
2. │  2 │ microsoft.com             │
3. │  3 │ data.microsoft.com        │
4. │  4 │ events.data.microsoft.com │
5. │  5 │ netflix.com               │
   └────┴───────────────────────────┘
```

## CROSS JOIN 改进

### 由 Maksim Alekseev 贡献

上一个版本已经[带来](https://clickhouse.com/blog/clickhouse-release-24-04#join-performance-improvements)了显著的 JOIN 性能改进。

> 从现在起，你会在**每一个** ClickHouse 版本里都看到 JOIN 的改进。🚀

在这个版本中，我们专注于改进 [CROSS JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#cross-join) 的内存使用。

回顾一下，CROSS JOIN 产生的是两张表的完整[笛卡尔积](https://en.wikipedia.org/wiki/Cartesian_product)，不考虑连接键。也就是说，左表的每一行都会与右表的每一行组合。

正因如此，CROSS JOIN 的实现没有使用[哈希表](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)。它改为：① ClickHouse 把右表的所有[块](https://clickhouse.com/docs/en/development/architecture#block)加载进主内存，然后 ② 对左表的每一行，与右表的所有行做连接：

![CROSS_JOIN_01.png](https://clickhouse.com/uploads/CROSS_JOIN_01_771030de06.png)

现在，在 ClickHouse `24.5` 中，右表的数据块可以选择性地以压缩（`LZ4`）格式加载进主内存，或者在放不进内存时临时写到磁盘。

下图展示了 ClickHouse 如何基于两个新的阈值设置——[cross_join_min_rows_to_compress](https://clickhouse.com/docs/en/operations/settings/settings#cross_join_min_rows_to_compress) 和 [cross_join_min_bytes_to_compress](https://clickhouse.com/docs/en/operations/settings/settings#cross_join_min_bytes_to_compress)——在执行 CROSS join 之前把压缩（`LZ4`）后的右表数据块加载进主内存：

![CROSS_JOIN_02.png](https://clickhouse.com/uploads/CROSS_JOIN_02_e6f8da23e8.png)

为了演示，我们把 [PyPI 公开下载统计](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)中的 10 亿行数据分别加载到 ClickHouse `24.4` 和 `24.5` 的一张表里：

```
CREATE TABLE pypi_1b
(
    `timestamp` DateTime,
    `country_code` LowCardinality(String),
    `url` String,
    `project` String
)
ORDER BY (country_code, project, url, timestamp);

INSERT INTO pypi_1b
SELECT timestamp, country_code, url, project
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/sample/2023/{0..61}-*.parquet');
```

现在在 ClickHouse `24.4` 上跑一个 CROSS JOIN。注意我们把一张只有一行的临时表作为左表，因为我们只关心把右表行加载进主内存的内存消耗：

```
SELECT
    country_code,
    project
FROM
(
    SELECT 1
) AS L, pypi_1b AS R
ORDER BY (country_code, project) DESC
LIMIT 1000
FORMAT Null;

0 rows in set. Elapsed: 59.186 sec. Processed 1.01 billion rows, 20.09 GB (17.11 million rows/s., 339.42 MB/s.)
Peak memory usage: 51.77 GiB.
```

ClickHouse 为执行这个 CROSS JOIN 使用了 **51.77 GiB** 主内存。

我们在 ClickHouse `24.5` 上跑同样的 CROSS JOIN，但关掉压缩（把压缩阈值设为 `0`）：

```
SELECT
    country_code,
    project
FROM
(
    SELECT 1
) AS L, pypi_1b AS R
ORDER BY (country_code, project) DESC
LIMIT 1000
FORMAT Null
SETTINGS
    cross_join_min_bytes_to_compress = 0,
    cross_join_min_rows_to_compress = 0;

0 rows in set. Elapsed: 39.419 sec. Processed 1.01 billion rows, 20.09 GB (25.69 million rows/s., 509.63 MB/s.)
Peak memory usage: 19.06 GiB.
```

可以看到，在 `24.5` 版本中，即使不压缩右表数据块，CROSS JOIN 的内存占用也得到了优化：上面这个查询 ClickHouse 用了 **19.06 GiB** 主内存，而不是 51.77 GiB。此外，CROSS JOIN 比上一版本快 20 秒。

最后，我们用 ClickHouse `24.5` 和（默认开启的）压缩跑一遍这个 CROSS JOIN 示例：

```
SELECT
    country_code,
    project
FROM
(
    SELECT 1
) AS L, pypi_1b AS R
ORDER BY (country_code, project) DESC
LIMIT 1000
FORMAT Null;

0 rows in set. Elapsed: 69.311 sec. Processed 1.01 billion rows, 20.09 GB (14.61 million rows/s., 289.84 MB/s.)
Peak memory usage: 5.36 GiB.
```

因为右表的行数或数据量超过了 [cross_join_min_rows_to_compress](https://clickhouse.com/docs/en/operations/settings/settings#cross_join_min_rows_to_compress) 或 [cross_join_min_bytes_to_compress](https://clickhouse.com/docs/en/operations/settings/settings#cross_join_min_bytes_to_compress) 阈值，ClickHouse 会把右表的数据块以 `LZ4` 压缩后加载进内存，内存占用降到 **5.36 GiB**，相比在 `24.4` 里跑同样的 CROSS JOIN 少了约 **10 倍**。注意压缩带来的额外开销会增加查询运行时间。

另外，从本次发布开始，如果右表数据块的大小超过 [max_bytes_in_join](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings-max_bytes_in_join) 或 [max_rows_in_join](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings-max_rows_in_join) 阈值，ClickHouse 就会把右表数据块从内存溢写到磁盘：

![CROSS_JOIN_03.png](https://clickhouse.com/uploads/CROSS_JOIN_03_57af618001.png)

我们用 ClickHouse `24.5`、开启 `test` 级别日志来演示这一点。注意我们关闭了压缩，并给了较小的 `max_rows_in_join` 值，以强制把右表数据块溢写到磁盘：

```shell
./clickhouse client --send_logs_level=test --query "
SELECT
    country_code,
    project
FROM
(
    SELECT 1
) AS L, pypi_1b AS R
ORDER BY (country_code, project) DESC
LIMIT 1000
FORMAT Null
SETTINGS
    cross_join_min_rows_to_compress=0,
    cross_join_min_bytes_to_compress=0,
    max_bytes_in_join=0,
    max_rows_in_join=10_000;
" 2> log.txt
```

检查生成的 `log.txt` 文件，可以看到这样的记录：

```
TemporaryFileStream: Writing to temporary file ./tmp/tmpe8c8a301-ee67-40c4-af9a-db8e9c170d0c
```

以及整体内存占用与运行时间：

```
Peak memory usage (for query): 300.52 MiB.
Processed in 58.823 sec.
```

可以看到这次查询运行的内存占用非常低，只有 **300.52 MiB**，因为在 CROSS JOIN 处理过程中，每个时间点内存里只保留了右表数据块的一个子集。

## 非等值 JOIN

### 由 Lgbo-USTC 贡献

在 `24.5` 版本之前，ClickHouse 只允许在 JOIN 的 `ON` 子句里使用等值条件。

举个例子，在 ClickHouse `24.4` 上跑下面这个 JOIN 查询会得到异常：

```
SELECT L.*, R.*
FROM pypi_1b AS L INNER JOIN pypi_1b AS R
ON (L.country_code = R.country_code) AND (L.timestamp < R.timestamp)
LIMIT 10
FORMAT Null;

Received exception from server (version 24.4.1): … INVALID_JOIN_ON_EXPRESSION
```

现在，在 `24.5` 版本中，ClickHouse 实验性支持 `ON` 子句里的非等值条件。注意，目前还需要开启 `allow_experimental_join_condition` 设置：

```
SELECT
    L.*,
    R.*
FROM pypi_1b AS L
INNER JOIN pypi_1b AS R ON
     L.country_code = R.country_code AND
     L.timestamp < R.timestamp
LIMIT 10
FORMAT Null
SETTINGS
    allow_experimental_join_condition = 1;
```

敬请期待后续版本中更多 JOIN 改进！

24.5 版本的内容就到这里。我们很希望你能参加 6 月 27 日的 24.6 版本电话会议。[记得注册，以便拿到 Zoom 网络研讨会的全部细节](https://clickhouse.com/company/events/v24-6-community-release-call)。

> 💡 **译注**：CROSS JOIN 之所以吃内存，是因为笛卡尔积没有可复用的连接键，因此无法像哈希 JOIN 那样只把右表压成一张哈希表——右表必须逐块保留、供左表每一行反复扫描，这个约束来自语义本身而不是实现偷懒。24.5 给了三档策略：关掉压缩时的降幅（51.77 → 19.06 GiB）是执行路径本身的重构，原文没有展开细节；开启压缩后用 LZ4 换空间（5.36 GiB），代价是耗时从 39 秒回到 69 秒；溢写磁盘是最后一档安全阀，内存能压到 300 MiB。调参顺序建议是：先用 `max_rows_in_join` 兜住最坏情况，再用压缩阈值权衡内存与延迟，不要一上来就把压缩全开。

---

## 总结

- **`Dynamic` 把"类型清单"从建表时移到写入时。** 它适合采集端类型不统一的场景（示例里的传感器读数），代价是读取子列时要按类型分派、未命中返回 `NULL`，聚合时需要用 `assumeNotNull` 之类的包装。要与其他半结构化方案（`Variant`、`JSON`）对照着选。
- **S3 归档读取省的是"下载—解压—导入"这一整段。** `::` 语法让表函数直接在归档内定位成员文件，配合 `_path` 虚拟列还能把来源文件当作一列参与分组，适合"每天一个 zip"这类落盘习惯。
- **CROSS JOIN 的优化是"三档策略"而不是单一开关。** 未压缩 19.06 GiB、压缩 5.36 GiB、溢写磁盘 300 MiB，三者对应不同的时间/空间权衡，官方示例里耗时从 39 秒升到 69 秒就是压缩的价钱。
- **非等值 JOIN 仍是实验状态。** 现在可以在 `ON` 里写 `<`，但需要显式打开 `allow_experimental_join_condition`，且 24.4 及之前会直接抛 `INVALID_JOIN_ON_EXPRESSION`——跨版本迁移 SQL 时要留意这条。
- **一个容易误读的细节**：`cross_join_min_rows_to_compress` 与 `cross_join_min_bytes_to_compress` 是"触发压缩"的下限，设成 `0` 意味着**关闭**压缩行为，而不是"总是压缩"。
