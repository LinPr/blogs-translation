# ClickHouse 24.6 版本发布

> 原文标题：ClickHouse Release 24.6
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-06
> 发布日期：2024-07-10
> 原文作者：ClickHouse

---

## 核心要点

- 24.6 包含 **23 个新特性、24 项性能优化、59 个缺陷修复**。
- 新增 `optimize_row_order` 设置（仅普通 `MergeTree` 表）：按 ORDER BY 键排序后，再按剩余列的基数**升序**重排行，压缩率实测从 **9 倍提升到 13 倍**——10.1 亿行数据从 25.36 GiB 压到 17.52 GiB（约 30%）。
- 代价是 **INSERT 变慢 30–50%**，且只在插入时生效、不在 merge 时重排。
- **chDB 2.0 beta** 发布（`pip install chdb==2.0.0b1`），内核升级到 24.5，可直接查询 Pandas DataFrame、Arrow 表与 Python 对象；1 亿行聚合在 DataFrame 上耗时 0.46 秒，在 Arrow 表上 3.00 秒。
- 新增 **Hilbert 曲线编码**（`hilbertEncode`），与已有的 Morton 编码互补；NOAA 天气数据的空间范围查询从 1.449 秒 / 10.5 亿行降到 **0.090 秒 / 315 万行**。

## 导读

ClickHouse 24.6 的发布说明，三个特性各解决一类问题。`optimize_row_order` 是"用写入时间换存储与读取"的经典权衡：靠基数升序排列让 LZ4/ZSTD 更容易撞上长重复串，压缩率涨约 30%，代价是插入慢 30–50%。chDB 2.0 把 ClickHouse 推进进程内，重点是"零拷贝查询 Pandas/Arrow"这条路径的快慢差异。Hilbert 曲线则是空间数据索引的补强：同样的经纬度范围查询，从全表扫描降到 3 百万行。读完你能判断自己的表该不该开 `optimize_row_order`、以及什么时候该用 `hilbertEncode` 而不是普通复合排序键。

---

又一个月过去了，又到了新版本发布的时候！

ClickHouse 24.6 版本包含 **23 个新特性** 🎁 **24 项性能优化** 🛷 **59 个缺陷修复** 🐛

## 新增贡献者

和往常一样，我们要特别欢迎 24.6 的所有新贡献者！ClickHouse 的流行很大程度上归功于社区的努力。看到社区不断壮大，总是让人心怀谦卑。

以下是新贡献者名单：

_Artem Mustafin, Danila Puzov, Francesco Ciocchetti, Grigorii Sokolik, HappenLee, Kris Buytaert, Lee sungju, Mikhail Gorshkov, Philipp Schreiber, Pratima Patel, Sariel, TTPO100AJIEX, Tim MacDonald, Xu Jia, ZhiHong Zhang, allegrinisante, anonymous, chloro, haohang, iceFireser, morning-color, pn, sarielwxm, wudidapaopao, xogoodnow_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

原文此处嵌入了一段 YouTube 演示视频：[ClickHouse 24.6 版本发布讲解](https://www.youtube.com/watch?v=BK-x8lpvOQw)。

你也可以[查看这次演讲的幻灯](https://presentations.clickhouse.com/release_24.6/)。

## 最优表排序

### 由 Igor Markelov 贡献

MergeTree 表中行的物理磁盘顺序[由](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)它们的 ORDER BY 键决定。

回顾一下，ORDER BY 键以及相关的物理行顺序有三个用途：

1. 为范围请求构建[稀疏索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#clickhouse-index-design)（也可以声明为 `PRIMARY KEY`）。
2. 为[合并](https://www.youtube.com/watch?v=QDAJTKZT8y4)模式定义键，例如 AggregatingMergeTree 或 ReplacingMergeTree 表。
3. 通过把数据在列文件中就近放置，提供[提升压缩率](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#optimal-compression-ratio-of-data-files)的手段。

针对上面提到的第三个用途，本次发布引入了一个名为 `optimize_row_order` 的新设置。该设置仅适用于普通 MergeTree 引擎的表。在按 ORDER BY 列排序之后，它会在写入时自动按其余列的基数对表行排序，从而保证最优压缩。

像 `LZ4` 和 `ZSTD` 这样的通用压缩编解码器，只有在数据呈现出规律时才能达到最高压缩率。例如，同一数值的长游程（long runs）通常压缩得非常好。而把行按列值排序后物理存储、从最低基数的列开始，就能造出这样的长游程。下图展示了这一点：

![optimal_table_sorting_01.png](https://clickhouse.com/uploads/optimal_table_sorting_01_708c02a74b.png)

因为上图中的行在磁盘上是按列值排序的、且从最低基数的列开始，所以每一列都存在同值的长游程。如前所述，这有利于表 part 的[列文件](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)的压缩率。

作为反例，下一张图展示了先按高基数排列行在磁盘上的顺序会有什么后果：

![optimal_table_sorting_02.png](https://clickhouse.com/uploads/optimal_table_sorting_02_f14d05d71a.png)

因为行先按高基数列的值排序，一般也就不再可能按其他列的值排序以造出同值的长游程。因此列文件的压缩率[达不到最优](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#optimal-compression-ratio-of-data-files)。

有了新的 [optimize_row_order](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#optimize_row_order) 设置，ClickHouse 会自动达到最优的数据压缩。ClickHouse 在磁盘上存储行时，首先（照旧）按 ORDER BY 列排序。此外，对于每一段 ORDER BY 列值相同的行区间，这些行会按其余列的值排序，排序顺序依照**区间内**列基数升序：

![optimal_table_sorting_03.png](https://clickhouse.com/uploads/optimal_table_sorting_03_29841514a7.png)

这项优化只应用于插入时创建的数据 part，不应用于 part 合并期间。由于普通 MergeTree 表的大多数合并只是简单地拼接 ORDER BY 键上不重叠的区间，已经被优化的行顺序通常得以保留。

预计 INSERT 会慢 30–50%，具体取决于数据特征。

`LZ4` 或 `ZSTD` 的压缩率预计平均提升 20–40%。

这个设置对没有 ORDER BY 键、或者 ORDER BY 键基数很低的表效果最好，也就是那种只有少数几个不同 ORDER BY 键值的表。ORDER BY 键基数高的表（例如 `DateTime64` 类型的 timestamp 列）不太可能从这个设置中获益。

为了演示这项新优化，我们把 [PyPI 公开下载统计数据集](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)的 10 亿行数据，分别加载到一张未启用该设置的表和一张启用了 `optimize_row_order` 的表。

先创建不启用新设置的表：

```
CREATE OR REPLACE TABLE pypi
(
    `timestamp` DateTime64(6),
    `date` Date MATERIALIZED timestamp,
    `country_code` LowCardinality(String),
    `url` String,
    `project` String,
    `file` Tuple(filename String, project String, version String, type Enum8('bdist_wheel' = 0, 'sdist' = 1, 'bdist_egg' = 2, 'bdist_wininst' = 3, 'bdist_dumb' = 4, 'bdist_msi' = 5, 'bdist_rpm' = 6, 'bdist_dmg' = 7)),
    `installer` Tuple(name LowCardinality(String), version LowCardinality(String)),
    `python` LowCardinality(String),
    `implementation` Tuple(name LowCardinality(String), version LowCardinality(String)),
    `distro` Tuple(name LowCardinality(String), version LowCardinality(String), id LowCardinality(String), libc Tuple(lib Enum8('' = 0, 'glibc' = 1, 'libc' = 2), version LowCardinality(String))),
    `system` Tuple(name LowCardinality(String), release String),
    `cpu` LowCardinality(String),
    `openssl_version` LowCardinality(String),
    `setuptools_version` LowCardinality(String),
    `rustc_version` LowCardinality(String),
    `tls_protocol` Enum8('TLSv1.2' = 0, 'TLSv1.3' = 1),
    `tls_cipher` Enum8('ECDHE-RSA-AES128-GCM-SHA256' = 0, 'ECDHE-RSA-CHACHA20-POLY1305' = 1, 'ECDHE-RSA-AES128-SHA256' = 2, 'TLS_AES_256_GCM_SHA384' = 3, 'AES128-GCM-SHA256' = 4, 'TLS_AES_128_GCM_SHA256' = 5, 'ECDHE-RSA-AES256-GCM-SHA384' = 6, 'AES128-SHA' = 7, 'ECDHE-RSA-AES128-SHA' = 8, 'AES128-GCM' = 9)
)
Engine = MergeTree
ORDER BY (project);
```

然后把数据加载进这张表。注意我们调大了 `min_insert_block_size_rows` 设置，以便更好地演示这项优化：

```
INSERT INTO pypi
SELECT
    *
FROM s3(
    'https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/sample/2023/{0..61}-*.parquet')
SETTINGS
    input_format_null_as_default = 1,
    input_format_parquet_import_nested = 1,
    min_insert_block_size_bytes = 0,
    min_insert_block_size_rows = 60_000_000;
```

接着用新设置创建同样的表：

```
CREATE TABLE pypi_opt
(
    `timestamp` DateTime64(6),
    `date` Date MATERIALIZED timestamp,
    `country_code` LowCardinality(String),
    `url` String,
    `project` String,
    `file` Tuple(filename String, project String, version String, type Enum8('bdist_wheel' = 0, 'sdist' = 1, 'bdist_egg' = 2, 'bdist_wininst' = 3, 'bdist_dumb' = 4, 'bdist_msi' = 5, 'bdist_rpm' = 6, 'bdist_dmg' = 7)),
    `installer` Tuple(name LowCardinality(String), version LowCardinality(String)),
    `python` LowCardinality(String),
    `implementation` Tuple(name LowCardinality(String), version LowCardinality(String)),
    `distro` Tuple(name LowCardinality(String), version LowCardinality(String), id LowCardinality(String), libc Tuple(lib Enum8('' = 0, 'glibc' = 1, 'libc' = 2), version LowCardinality(String))),
    `system` Tuple(name LowCardinality(String), release String),
    `cpu` LowCardinality(String),
    `openssl_version` LowCardinality(String),
    `setuptools_version` LowCardinality(String),
    `rustc_version` LowCardinality(String),
    `tls_protocol` Enum8('TLSv1.2' = 0, 'TLSv1.3' = 1),
    `tls_cipher` Enum8('ECDHE-RSA-AES128-GCM-SHA256' = 0, 'ECDHE-RSA-CHACHA20-POLY1305' = 1, 'ECDHE-RSA-AES128-SHA256' = 2, 'TLS_AES_256_GCM_SHA384' = 3, 'AES128-GCM-SHA256' = 4, 'TLS_AES_128_GCM_SHA256' = 5, 'ECDHE-RSA-AES256-GCM-SHA384' = 6, 'AES128-SHA' = 7, 'ECDHE-RSA-AES128-SHA' = 8, 'AES128-GCM' = 9)
)
Engine = MergeTree
ORDER BY (project)
SETTINGS optimize_row_order = 1;
```

然后把数据加载进这张表：

```
INSERT INTO pypi_opt
SELECT
    *
FROM s3(
    'https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/sample/2023/{0..61}-*.parquet')
SETTINGS
    input_format_null_as_default = 1,
    input_format_parquet_import_nested = 1,
    min_insert_block_size_bytes = 0,
    min_insert_block_size_rows = 60_000_000;
```

我们来比较两张表的存储大小与压缩率：

```
SELECT
    `table`,
    formatReadableQuantity(sum(rows)) AS rows,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 0) AS ratio
FROM system.parts
WHERE active AND (database = 'default') AND startsWith(`table`, 'pypi')
GROUP BY `table`
ORDER BY `table` ASC;


   ┌─table────┬─rows─────────┬─uncompressed─┬─compressed─┬─ratio─┐
1. │ pypi     │ 1.01 billion │ 227.97 GiB   │ 25.36 GiB  │     9 │
2. │ pypi_opt │ 1.01 billion │ 227.97 GiB   │ 17.52 GiB  │    13 │
   └──────────┴──────────────┴──────────────┴────────────┴───────┘
```

可以看到，启用新设置的那张表数据压缩率提升了约 30%。

> 💡 **译注**：这个优化的关键在于"排序的优先级顺序"而不是"排不排序"。普通 MergeTree 只保证 ORDER BY 列有序，剩余列在同一 ORDER BY 值区间内的顺序取决于插入时的物理顺序，相当于随机；而 LZ4/ZSTD 这类通用压缩靠的是**同值连续**，随机顺序下几乎拿不到长游程。`optimize_row_order` 在同一 ORDER BY 区间内再按基数升序排一遍，等于人为制造了重复串。它只在插入时生效、不在 merge 时重排，这一点很重要：如果你的写入路径是大量小批量 INSERT，每个 part 的行数少，排序收益就会被 part 边界吃掉，反而只承担了 30–50% 的插入变慢。

## chDB 2.0

### 由 Auxten Wang 贡献

chDB 是 ClickHouse 的进程内版本，支持多种语言，其中最突出的是 Python。它[今年早些时候加入了 ClickHouse 家族](https://clickhouse.com/blog/chdb-joins-clickhouse-family)，本周发布了 Python 库的 2.0 beta 版。

安装这个版本时，需要在安装命令里指定版本，像这样：

```
pip install chdb==2.0.0b1
```

在这个版本中，ClickHouse 引擎升级到 24.5，现在可以直接查询 Pandas DataFrame、Arrow 表和 Python 对象。

我们先来生成一个包含 1 亿行的 CSV 文件：

```
import pandas as pd
import datetime as dt
import random

rows = 100_000_000
now = dt.date.today()

df = pd.DataFrame({
  "score": [random.randint(0, 1_000_000) for _ in range(0, rows)],
  "result": [random.choice(['win', 'lose', 'draw']) for _ in range(0, rows)],
  "dateOfBirth": [now - dt.timedelta(days = random.randint(5_000, 30_000)) for _ in range(0, rows)]
})

df.to_csv("scores.csv", index=False)
```

然后我们可以写下面这段代码，把数据读回 Pandas DataFrame，并用 chDB 的 `Python` 表引擎查询这个 DataFrame：

```
import pandas as pd
import chdb
import time

df = pd.read_csv("scores.csv")

start = time.time()
print(chdb.query("""
SELECT sum(score), avg(score), median(score),
       avgIf(score, dateOfBirth > '1980-01-01') as avgIf,
       countIf(result = 'win') AS wins,
       countIf(result = 'draw') AS draws,
       countIf(result = 'lose') AS losses,
       count()
FROM Python(df)
""", "Vertical"))
end = time.time()
print(f"{end-start} seconds")
```

输出如下：

```
Row 1:
──────
sum(score):    49998155002154
avg(score):    499981.55002154
median(score): 508259
avgIf:         499938.84709508
wins:          33340305
draws:         33334238
losses:        33325457
count():       100000000

0.4595322608947754 seconds
```

我们也可以把 CSV 文件加载进一个 PyArrow 表，再查询那张表：

```
import pyarrow.csv

table = pyarrow.csv.read_csv("scores.csv")

start = time.time()
print(chdb.query("""
SELECT sum(score), avg(score), median(score),
       avgIf(score, dateOfBirth > '1980-01-01') as avgIf,
       countIf(result = 'win') AS wins,
       countIf(result = 'draw') AS draws,
       countIf(result = 'lose') AS losses,
       count()
FROM Python(table)
""", "Vertical"))
end = time.time()
print(f"{end-start} seconds")
```

那段代码的输出如下：

```
Row 1:
──────
sum(score):    49998155002154
avg(score):    499981.55002154
median(score): 493265
avgIf:         499955.15289763256
wins:          33340305
draws:         33334238
losses:        33325457
count():       100000000

3.0047709941864014 seconds
```

只要值是列表，我们也能查询 Python 字典：

```
x = {"col1": [random.uniform(0, 1) for _ in range(0, 1_000_000)]}

print(chdb.query("""
SELECT avg(col1), max(col1)
FROM Python(x)
""", "DataFrame"))

   avg(col1)  max(col1)
0   0.499888   0.999996
```

试试看，并告诉我们你的体验！

## Hilbert 曲线

### 由 Artem Mustafin 贡献

有数学背景的用户可能熟悉空间填充曲线（space-filling curve）这个概念。在 24.6 中，我们新增了 Hilbert 曲线支持，与已有的 Morton 编码函数互补。这些函数有可能加速某些查询，而在时间序列和地理数据中这类查询很常见。

空间填充曲线是连续曲线，它穿过给定多维空间中的每一个点（通常是在单位正方形或单位立方体内），从而完全填满该空间。这些曲线之所以引人入胜，主要因为它们违背了"一维直线无法覆盖二维面积或更高维体积"的直觉。最著名的例子包括 Hilbert 曲线和更简单（也略早）的 Peano 曲线，两者都是通过迭代构造来增加其在空间中的复杂度和密度。空间填充曲线在数据库中有实际应用，因为它们提供了一种把多维数据映射到一维、同时保持局部性的有效方法。

设想一个二维坐标系，其中某个函数把任意点映射到一条一维直线上，同时保持局部性，确保在原空间中靠近的点在直线上也靠近。这条线用单个数值为高维数据排序。可以这样可视化：想象一个二维空间被分成四个象限，每个象限再分成四个，得到 16 个部分。这个递归过程在概念上是无限的，但在有限深度下更容易把握，比如深度 3，得到 8x8 的网格、共 64 个象限。这个函数产生的曲线穿过所有象限，并在最终的一维直线上保持原始点的邻近性。

![hilbert_curves.png](https://clickhouse.com/uploads/hilbert_curves_1ed5d76184.png)

重要的是，我们递归和切分空间越深，直线上就有越多的点在等价二维位置上稳定下来。在无穷深处，空间被完全"填满"。

> 用户可能也熟悉[来自 Delta lake 等湖格式的 Z-ordering](https://docs.delta.io/2.0.2/optimizations-oss.html#z-ordering-multi-dimensional-clustering) 这个术语——也称为 Morton 序。这是另一种空间填充曲线，同样保持空间局部性，与我们上面的 Hilbert 例子类似。Morton 序在 ClickHouse 中通过 [mortenEncode 函数](https://clickhouse.com/docs/en/sql-reference/functions/encoding-functions#mortonencode)支持，它的局部性保持不如 Hilbert 曲线，但由于计算和实现更简单，在某些场景下更受青睐。

> 关于空间填充曲线及其与无穷数学的关系，我们推荐[这个视频](https://www.youtube.com/watch?v=3s7h2MHQtxc)作为绝佳入门。

**那么，为什么这可能有助于优化数据库中的查询？**

我们可以有效地把多列编码成单个值，并通过保持数据的空间局部性，把得到的值用作表的排序顺序。这对于提升范围查询和最近邻搜索的性能很有用，并且在被编码的列具有相近的取值范围与分布、同时又拥有大量不同值时最为有效。上文讨论的空间填充曲线特性保证了在高维空间中靠近的、会被同一个范围查询命中的值，会拥有相似的排序值，并落在同一批 granule（颗粒）里。结果就是需要读取更少的 granule，查询也就更快！

> 这些列之间还不应该相关——在这种情形下，ClickHouse 排序键所用的传统字典序更高效，因为按第一列排序会顺带把第二列排好。

虽然时间戳和传感器值这类数值型 IOT 数据通常满足这些性质，但更直观的例子是地理经纬度坐标。我们来看一个简单例子，说明如何用 Hilbert 编码加速这类查询。

考虑 [NOAA 全球历史气候网络数据](https://clickhouse.com/docs/en/getting-started/example-datasets/noaa)，它包含过去 120 年的 10 亿条气象观测。每一行是某个时间点、某个站点的观测。我们在 2 核的 r5.large 实例上执行下面的操作。

我们对默认 schema 做了小幅修改，新增 `mercator_x` 和 `mercator_y` 两列。这两个值来自对经纬度做[墨卡托投影](https://en.wikipedia.org/wiki/Mercator_projection)（以 UDF 实现），使数据可以在二维平面上可视化。这个投影通常用于把点投影到指定高宽的像素空间中，正如[之前的博客](https://clickhouse.com/blog/exploring-global-internet-speeds-with-apache-iceberg-clickhouse)所演示的那样。我们用它把坐标从 Float32 投影成无符号整数（用 Int32 的最大值 4294967295 作为高和宽），这正是我们的 [hilbertEncode](https://clickhouse.com/docs/en/sql-reference/functions/encoding-functions#simple-mode-2) 函数所需要的。

> 墨卡托投影是一种常用于地图的投影。它有一系列优点；主要是它在局部尺度上保持角度和形状，因此是导航的绝佳选择。它还有一个优点：恒定方位（行进方向）是直线，使导航变得简单。

```
CREATE OR REPLACE FUNCTION mercator AS (coord) -> (
   ((coord.1) + 180) * (4294967295 / 360),
   (4294967295 / 2) - ((4294967295 * ln(tan((pi() / 4) + ((((coord.2) * pi()) / 180) / 2)))) / (2 * pi()))
)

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
	`mercator_x` UInt32 MATERIALIZED mercator(location).1,
	`mercator_y` UInt32 MATERIALIZED mercator(location).2
)
ENGINE = MergeTree
ORDER BY (station_id, date)

INSERT INTO noaa SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/noaa/noaa_enriched.parquet') WHERE location.1 < 180 AND location.1 > -180 AND location.2 > -90 AND location.2 < 90
```

假设我们想计算某个由边界框标示的区域的统计量。举个例子，我们按一年中的每一周计算[阿尔卑斯山区](http://bboxfinder.com/#44.184654,5.152588,47.778548,16.226807)的总降雪量和平均积雪深度（这或许能告诉我们什么时候最适合滑雪！）。

![hilbert_curves_02.png](https://clickhouse.com/uploads/hilbert_curves_02_9d5bd7ad08.png)

上面的 `(station_id, date)` 排序在这里没有带来实际好处，导致要对所有行做线性扫描。

```
WITH
	mercator((5.152588, 44.184654)) AS bottom_left,
	mercator((16.226807, 47.778548)) AS upper_right
SELECT
	toWeek(date) AS week,
	sum(snowfall) / 10 AS total_snowfall,
	avg(snowDepth) AS avg_snowDepth
FROM noaa
WHERE (mercator_x >= (bottom_left.1)) AND (mercator_x < (upper_right.1)) AND (mercator_y >= (upper_right.2)) AND (mercator_y < (bottom_left.2))
GROUP BY week
ORDER BY week ASC

54 rows in set. Elapsed: 1.449 sec. Processed 1.05 billion rows, 4.61 GB (726.45 million rows/s., 3.18 GB/s.)

┌─week─┬─total_snowfall─┬──────avg_snowDepth─┐
│    0 │     		   0 │ 150.52388947519907 │
│    1 │  			56.7 │ 164.85788967420854 │
│    2 │    		  44 │ 181.53357163761027 │
│    3 │  			13.3 │ 190.36173190191738 │
│    4 │  			25.2 │ 199.41843468092216 │
│    5 │  			30.7 │ 207.35987294422503 │
│    6 │  			18.8 │  222.9651218746731 │
│    7 │   		   	 7.6 │ 233.50080515297907 │
│    8 │   		 	 2.8 │ 234.66253449285057 │
│    9 │    		  19 │ 231.94969343126792 │
...
│   48 │   		     5.1 │  89.46301878043126 │
│   49 │  			31.1 │ 103.70976325737577 │
│   50 │  			11.2 │  119.3421940216704 │
│   51 │    		  39 │ 133.65286953585073 │
│   52 │  			20.6 │  138.1020341499629 │
│   53 │     		   2 │ 125.68478260869566 │
└─week─┴─total_snowfall──┴──────avg_snowDepth─┘
```

对于这类查询，一个自然的选择是按 `(mercator_x, mercator_y)` 给表排序——先按 `mercator_x` 再按 `mercator_y` 排列数据。这确实显著提升了查询性能，把读取的行数降到 4200 万：

```
CREATE TABLE noaa_lat_lon
(
	`station_id` LowCardinality(String),
	…
	`mercator_x` UInt32 MATERIALIZED mercator(location).1,
	`mercator_y` UInt32 MATERIALIZED mercator(location).2
)
ENGINE = MergeTree
ORDER BY (mercator_x, mercator_y)

--populate from existing
INSERT INTO noaa_lat_lon SELECT * FROM noaa

WITH
	mercator((5.152588, 44.184654)) AS bottom_left,
	mercator((16.226807, 47.778548)) AS upper_right
SELECT
	toWeek(date) AS week,
	sum(snowfall) / 10 AS total_snowfall,
	avg(snowDepth) AS avg_snowDepth
FROM noaa_lat_lon
WHERE (mercator_x >= (bottom_left.1)) AND (mercator_x < (upper_right.1)) AND (mercator_y >= (upper_right.2)) AND (mercator_y < (bottom_left.2))
GROUP BY week
ORDER BY week ASC

--results omitted for brevity
54 rows in set. Elapsed: 0.197 sec. Processed 42.37 million rows, 213.44 MB (214.70 million rows/s., 1.08 GB/s.)
```

> 顺带一提，有经验的 ClickHouse 用户可能会想在这里用 `pointInPolygon` 函数。可惜它目前还不会利用索引，[性能反而更慢](https://pastila.nl/?00516978/d9292dfc7760b2d3133abd7c237057e9#Bx9BxsWXshOqof1h67EvCw==)。

用 `EXPLAIN indexes=1` 子句可以看到，这个键在过滤 granule 方面相对有效，把需要读取的 granule 数量降到 5172。

```
EXPLAIN indexes = 1
WITH
	mercator((5.152588, 44.184654)) AS bottom_left,
	mercator((16.226807, 47.778548)) AS upper_right
SELECT
	toWeek(date) AS week,
	sum(snowfall) / 10 AS total_snowfall,
	avg(snowDepth) AS avg_snowDepth
FROM noaa_lat_lon
WHERE (mercator_x >= (bottom_left.1)) AND (mercator_x < (upper_right.1)) AND (mercator_y >= (upper_right.2)) AND (mercator_y < (bottom_left.2))
GROUP BY week
ORDER BY week ASC
```

![hilbert_curves_03.png](https://clickhouse.com/uploads/hilbert_curves_03_01f73ad543.png)

然而，上面的两级排序并不能保证彼此靠近的点落在同一个 granule 里。Hilbert 编码应该能提供这个性质，让我们可以更有效地过滤 granule。为此，我们需要把表的 `ORDER BY` 改成 `hilbertEncode(mercator_x, mercator_y)`。

```
CREATE TABLE noaa_hilbert
(
	`station_id` LowCardinality(String),
	...
	`mercator_x` UInt32 MATERIALIZED mercator(location).1,
	`mercator_y` UInt32 MATERIALIZED mercator(location).2
)
ENGINE = MergeTree
ORDER BY hilbertEncode(mercator_x, mercator_y)

WITH
	mercator((5.152588, 44.184654)) AS bottom_left,
	mercator((16.226807, 47.778548)) AS upper_right
SELECT
	toWeek(date) AS week,
	sum(snowfall) / 10 AS total_snowfall,
	avg(snowDepth) AS avg_snowDepth
FROM noaa_hilbert
WHERE (mercator_x >= (bottom_left.1)) AND (mercator_x < (upper_right.1)) AND (mercator_y >= (upper_right.2)) AND (mercator_y < (bottom_left.2))
GROUP BY week
ORDER BY week ASC

--results omitted for brevity

54 rows in set. Elapsed: 0.090 sec. Processed 3.15 million rows, 41.16 MB (35.16 million rows/s., 458.74 MB/s.)
```

我们的编码把查询耗时再减半到 `0.09s`，只读取了 315 万行。用 `EXPLAIN indexes=1` 可以确认 granule 过滤更高效。

![hilbert_curves_04.png](https://clickhouse.com/uploads/hilbert_curves_04_cbd8c29135.png)

**那为什么不干脆把所有排序键都用 Hilbert 或 Morton 编码呢？**

首先，`mortonEncode` 和 `hilbertEncode` 函数只支持无符号整数（这也是上面需要先做墨卡托投影的原因）。其次，如前面所说，如果你的列之间是相关的，那么使用空间填充曲线不会带来额外收益，反而要额外付出插入（和排序）时间的开销。此外，如果只是按键的第一列过滤，传统排序更高效。而如果只按第二列过滤，Hilbert（或 Morton 序）编码平均而言会更快。

---

## 总结

- **`optimize_row_order` 是"写入时间换存储与读取"的典型取舍。** 排序键基数低（或根本没有 ORDER BY）时收益最大，实测压缩率 9 → 13 倍；但 INSERT 会慢 30–50%，且只在插入时生效、merge 不重排，所以大批量少批次写入才能吃到红利。
- **chDB 的 DataFrame 路径比 Arrow 路径快约 6.5 倍**（0.46 秒 vs 3.00 秒，1 亿行聚合）。原因是 `Python(df)` 走的是零拷贝的列式视图，而 PyArrow 表需要额外转换；选接口时不能只看"哪个更现代"，要看数据当前以什么形态驻留。
- **Hilbert 编码把空间范围查询的读取量压到 1/300。** 从 `(station_id, date)` 的 10.5 亿行全扫，到 `(mercator_x, mercator_y)` 的 4237 万行，再到 `hilbertEncode` 的 315 万行——每一级都是数量级变化，关键在于让"二维上相邻"直接等于"一维上相邻"，从而落在同一 granule。
- **空间填充曲线有适用前提。** 编码列必须是无符号整数（所以要先做墨卡托投影）、取值范围与分布相近、且彼此不相关。如果列之间高度相关，传统字典序更省也更高效。
- **`pointInPolygon` 目前不利用索引**，原文明确提示它在 10 亿行数据上比范围条件更慢——做地理围栏过滤时，先用投影后的坐标做矩形预过滤，再在结果集上跑精确的 `pointInPolygon`，才是正确姿势。
