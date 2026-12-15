# 用 Apache Iceberg 与 ClickHouse 探索全球互联网速度

> 原文标题：Exploring Global Internet Speeds using Apache Iceberg and ClickHouse
> 原文链接：https://clickhouse.com/blog/exploring-global-internet-speeds-with-apache-iceberg-clickhouse
> 发布日期：2024-02-08
> 原文作者：Dale McDiarmid

---

## 核心要点

- Ookla 的开放数据集以 **Iceberg** 格式放在公开 S3 桶里，共 **1.28 亿（128,006,990）** 行、**3.75 GB**，每行是一个多边形（WKT）+ 平均上下行速率；用 `iceberg()` 表函数可以直接查询，`DESCRIBE` 走元数据、不采样数据。
- 洞见之一是**纯 SQL 出图**：`SVG()` 函数把 `Ring` 转成 `<polygon>`，配合自写的 `mercator`、`centroid`、`signed_area` UDF 和 ClickHouse 内置的 `h3` 函数，可以只靠一条 SQL 生成整张世界地图。
- 直接渲染 1.28 亿个多边形会得到 **31 GB** 的 SVG，任何浏览器都打不开；把数据聚合成**国家**维度后降到 **9.2 MB**，查询耗时 **1.4 秒**。
- 用 **h3 索引**可以在「精度」和「体积」之间连续调节：resolution 6 → 1418 万个六边形、165 MB、Chrome 渲染约 1 分钟；resolution 4 → 9.2 MB、几乎瞬时。
- 想要更高分辨率就得**栅格化**：每个 centroid 算一个像素，2048×2048 的图像只有约 **16 MB** 的 RGBA 数据，用 `RowBinary` + Canvas `putImageData` 直接铺到画布上。
- 当时的 Iceberg 支持还有四个明确短板：不支持**行级删除（v2）**与 **schema 演进**、查询时**不利用分区裁剪**、实现**绑定 S3**、**不利用 Iceberg 的排序信息**跳文件。

## 导读

这篇文章表面上是在玩一份互联网测速数据，实际上是一条完整的「用数据库做数据探索」的示范路径：怎么从对象存储直接查 Iceberg、怎么把地理数据在内存里补齐（centroid 用 UDF 算）、怎么在体积和精度之间做取舍。作者没有停在「能查」，而是一路推到「能看图」——先用国家多边形做粗粒度汇总，再用 h3 六边形网格做分辨率可调的版本，最后发现 SVG 撑不住就换成栅格化。读完之后你拿到的不是一张地图，而是三种可复用的手法：多边形字典做点归属、h3 做分辨率旋钮、以及把 SQL 结果直接当像素流喂给浏览器。

---

在 ClickHouse，我们经常需要下载并探索越来越大的数据集，而这些数据集总归需要一条够快的网线。当我在考虑搬家、换城市甚至换国家，需要确认当地的网速时，发现了这份体量可观的 [Ookla 数据集](https://www.ookla.com/ookla-for-good/open-data)，它提供了全球各地的互联网性能数据。这份数据集是世界上最大的众包网络测速来源，覆盖固定宽带与移动网络，范围涵盖全球大部分陆地表面。

Ookla 其实已经提供了[相当好用的工具](https://www.ookla.com/ookla-for-good/open-data#interactive-map)，可以按地理位置探索这份数据集的互联网性能。但它同时也是一个很好的机会，让我们去验证 ClickHouse 的 Apache Iceberg 支持，以及不断扩充的地理函数。

再把范围收窄一点：我很好奇**只用 SQL 就完成地理数据可视化**——也就是把地理多边形转成 SVG——到底可不可行。这会带我们走一遍 h3 索引、多边形字典、墨卡托投影、颜色插值，以及用 UDF 计算质心。如果你好奇我们是怎么只用 SQL 得到下面这张图的，请继续往下读……

![h3_as_svg_highres.png](https://clickhouse.com/uploads/h3_as_svg_highres_25510a0a73.png)

> **Note**：ClickHouse 支持多种可视化工具，这份数据集用起来都很合适，包括但不限于 Superset。我们这里刻意限制成「只用 SQL」，纯粹是为了好玩！

在深入数据集之前，我们先快速回顾一下 Apache Iceberg 的价值，以及它与 ClickHouse 的关系。已经熟悉这个话题的读者，可以直接[跳到开始查询的部分](/blog/exploring-global-internet-speeds-with-apache-iceberg-clickhouse#exploring-the-data)。

## Apache Iceberg

Apache Iceberg 近几年获得了大量关注，它对「数据湖」向「Lake House」演进这件事至关重要。通过为数据提供一种高性能的表格式，Iceberg 把「表」的语义带到了存储在数据湖里的结构化数据上。更具体地说，这种开放表格式与厂商无关，能让通常是结构化 Parquet 的数据文件以表的形式暴露出来，并支持 schema 演进、删除、更新、事务乃至 ACID 合规。相比基于 Hadoop、Hive 这类技术的传统数据湖，这是一次合乎逻辑的演进。

或许最重要的是，这种数据格式让 Spark、Trino 这类查询引擎能够安全地、同时地操作同一批表，同时还提供分区等能力——查询规划器有可能利用分区来加速查询。

## ClickHouse 的支持

ClickHouse 远不只是一个查询引擎，但我们同样认可这些开放标准的重要性：它们让用户避免被厂商锁定，也为其他工具提供了合理的数据交换格式。正如最近一篇博客[《The Unbundling of the Cloud Data Warehouse》](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse#the-unbundling-of-the-cloud-data-warehouse)中所讨论的，我们认为 lake house 是现代数据架构中的基础组件，它与实时分析数据库完美互补。在这个架构里，lake house 提供成本友好的冷存储和统一的「事实来源」，并支持即席查询。

不过，对于要求更高的场景——例如面向用户的数据密集型应用，需要低延迟查询和高并发支持——可以把数据子集搬到 ClickHouse 里。这样用户既能享受 Iceberg 作为冷存储与长期保留的开放交换格式，又能在查询性能关键时把 ClickHouse 当作实时数据仓库。

![real_time_datawarehouse_iceberg.png](https://clickhouse.com/uploads/real_time_datawarehouse_iceberg_7e8a1f4692.png)

### 用 ClickHouse 查询 Iceberg

要实现这个愿景，前提是能从 ClickHouse 里查询 Iceberg 文件。作为一种 lake house 格式，目前这一能力通过专门的 [`iceberg`](https://clickhouse.com/docs/en/sql-reference/table-functions/iceberg) 表函数提供。它假定数据托管在兼容 S3 的服务上，例如 AWS S3 或 Minio。

在我们的示例里，已经把 Ookla 数据集放在了下面这个公开 S3 桶里，供读者自行试验。

[s3://datasets-documentation/ookla/iceberg/](https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/)

我们可以用一个 `DESCRIBE` 查询来查看 Ookla 数据的 schema，只要把表名换成 `iceberg` 函数。与 Parquet 依赖采样真实数据不同，这里的 schema 是从 Iceberg 元数据文件中读出来的。

```sql
DESCRIBE TABLE iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')
SETTINGS describe_compact_output = 1

┌─name────────────┬─type─────────────┐
│ quadkey     	  │ Nullable(String) │
│ tile        	  │ Nullable(String) │
│ avg_d_kbps  	  │ Nullable(Int32)  │
│ avg_u_kbps  	  │ Nullable(Int32)  │
│ avg_lat_ms  	  │ Nullable(Int32)  │
│ avg_lat_down_ms │ Nullable(Int32)  │
│ avg_lat_up_ms   │ Nullable(Int32)  │
│ tests       	  │ Nullable(Int32)  │
│ devices     	  │ Nullable(Int32)  │
│ year_month  	  │ Nullable(Date)   │
└─────────────────┴──────────────────┘

10 rows in set. Elapsed: 0.216 sec.
```

同样地，查行也可以用标准 SQL，只是把表名换成表函数。下面我们采样几行，并统计数据集的总行数。

```sql
SELECT *
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')
LIMIT 1
FORMAT Vertical

Row 1:
──────
quadkey:     	1202021303331311
tile:        	POLYGON((4.9163818359375 51.2206474303833, 4.921875 51.2206474303833, 4.921875 51.2172068072334, 4.9163818359375 51.2172068072334, 4.9163818359375 51.2206474303833))
avg_d_kbps:  	109291
avg_u_kbps:  	15426
avg_lat_ms:  	12
avg_lat_down_ms: ᴺᵁᴸᴸ
avg_lat_up_ms:   ᴺᵁᴸᴸ
tests:       	6
devices:     	4
year_month:  	2021-06-01

1 row in set. Elapsed: 2.100 sec. Processed 8.19 thousand rows, 232.12 KB (3.90 thousand rows/s., 110.52 KB/s.)
Peak memory usage: 4.09 MiB.


SELECT count()
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')

┌───count()─┐
│ 128006990 │
└───────────┘

1 row in set. Elapsed: 0.701 sec. Processed 128.01 million rows, 21.55 KB (182.68 million rows/s., 30.75 KB/s.)
Peak memory usage: 4.09 MiB
```

可以看到，Ookla 用 [WKT 格式](https://en.wikipedia.org/wiki/Well-known_text_representation_of_geometry)把地球表面切成了一个个多边形。这部分我们留到本文后半段展开；现在先用一个聚合把简单示例收尾——计算每个多边形上的平均设备数，以及下载速度的 p50、p90、p99、p99.9 分位。

```sql
SELECT
    round(avg(devices), 2) AS avg_devices,
    arrayMap(m -> round(m / 1000), quantiles(0.5, 0.9, 0.99, 0.999)(avg_d_kbps)) AS download_mbps
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')

┌─avg_devices─┬─download_mbps────┐
│   	 5.64 │ [51,249,502,762] │
└─────────────┴──────────────────┘

1 row in set. Elapsed: 4.704 sec. Processed 128.01 million rows, 3.75 GB (27.21 million rows/s., 797.63 MB/s.)
Peak memory usage: 22.89 MiB.
```

上面这些例子简单演示了「实时数据仓库」可能怎么运作：冷的 Iceberg 数据放在 lake house 里，热的实时分析查询交给 ClickHouse。

### 几处限制

上面的查询都很简单。在进入「如何可视化这些数据」这个更深的话题之前，值得先点出 ClickHouse 的 Iceberg 支持还有哪些地方需要（也已经有计划）改进。

* 目前 ClickHouse 不会读取带[行级删除](https://iceberg.apache.org/spec/)（v2）的 Iceberg 文件，也不会读取 [schema 已经演进过](https://iceberg.apache.org/docs/latest/evolution/)的文件。遇到这类文件时用户会收到读取异常，除非[显式请求忽略](https://clickhouse.com/docs/en/operations/settings/settings#iceberg_engine_ignore_schema_evolution)。
* 在查询求值期间，ClickHouse 目前**不会利用分区来裁剪**扫描的数据。这是一个提升查询执行的显著机会，也与[近期对 Parquet 的改进](https://clickhouse.com/blog/clickhouse-release-23-07)方向一致。
* 当前实现绑定在 S3 上。未来我们预期会解除这层耦合，支持 ClickHouse 所支持的任何对象存储。
* 与 ClickHouse 的排序键类似，Iceberg 也支持对数据排序的能力。如果能保证 Iceberg 表内的数据文件按序切分和排序，查询就有可能在执行期间跳过文件。这有潜力进一步减少扫描的数据量、提升性能。

## 探索数据

基础部分讲完，我们把这篇博客的重心稍微挪一下，更细致地探索 Ookla 数据，目标是**只用 SQL 可视化互联网速度**。

### 读取与补全

如前所述，Ookla 数据把地球切成大小不一的多边形，并在这些多边形上收集互联网性能统计。这些多边形用 [WKT 格式](https://en.wikipedia.org/wiki/Well-known_text_representation_of_geometry)定义，这是一种表示空间对象的标记语言。对 Iceberg 和数据分发来说这个格式是合理的，因为底层的 Parquet 文件本身没有原生多边形类型。

```sql
POLYGON((-160.02685546875 70.6435894914449, -160.021362304688 70.6435894914449, -160.021362304688 70.6417687358462, -160.02685546875 70.6417687358462, -160.02685546875 70.6435894914449))
```

不过要查询它，就需要转换成数值表示。对 ClickHouse 来说，这可以用 [`readWKTPolygon`](https://clickhouse.com/docs/en/sql-reference/functions/geo/polygons#readwktpolygon) 函数完成。如下所示，它把文本表示转换成 [`Polygon`](https://clickhouse.com/docs/en/sql-reference/data-types/geo#polygon) 类型，之后就可以在其上使用 [ClickHouse 丰富的地理函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/polygons)。注意这些多边形包含的是经度和纬度值。

```sql
SELECT readWKTPolygon(assumeNotNull(tile)) AS poly, toTypeName(poly) as type
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')
LIMIT 1
FORMAT Vertical

Row 1:
──────
poly:                                        	[[(4.9163818359375,51.2206474303833),(4.921875,51.2206474303833),(4.921875,51.2172068072334),(4.9163818359375,51.2172068072334),(4.9163818359375,51.2206474303833)]]
type: Polygon

1 row in set. Elapsed: 1.920 sec. Processed 8.19 thousand rows, 232.12 KB (4.27 thousand rows/s., 120.91 KB/s.)
Peak memory usage: 4.10 MiB.
```

关于多边形与 WKT 解析的入门讲解，我们推荐自家 [「Data with Mark」](https://www.youtube.com/playlist?list=PL0Z2YDlm0b3gcY5R_MUo4fT5bPqUQ66ep) 频道的这期视频：[https://www.youtube.com/watch?v=BKml8WUKb1c](https://www.youtube.com/watch?v=BKml8WUKb1c)

> **Note**：上面这期视频使用的是 Ookla 数据集里较新的文件，那些文件已经自带质心。

虽然较新版本的 Ookla 数据集（从 2023 年第二季度起）包含每个多边形预先算好的质心，但这份数据可以回溯到 2019 年。后面会看到，这个质心（一对经纬度）在渲染数据时很有用。好在这件事[算起来相对简单](https://en.wikipedia.org/wiki/Centroid#Of_a_polygon)，因为我们的多边形都是不自交、闭合的。给好奇的读者附上一段示例 Python 代码（[出处](https://stackoverflow.com/questions/75699024/finding-the-centroid-of-a-polygon-in-python)）：

```python
def centroid(vertices):
	x, y = 0, 0
	n = len(vertices)
	signed_area = 0
       # computes the signed area and y and x accumulators - signed_area UDF function
	for i in range(len(vertices)):
    	  x0, y0 = vertices[i]
    	  x1, y1 = vertices[(i + 1) % n]
    	  # shoelace formula - maps to area function below
    	  area = (x0 * y1) - (x1 * y0)
    	  signed_area += area
    	  x += (x0 + x1) * area
    	  y += (y0 + y1) * area
       # final step of centroid function
	signed_area *= 0.5
	x /= 6 * signed_area
	y /= 6 * signed_area
	return x, y

x, y = centroid([(-160.037841796875, 70.6363054807905), (-160.032348632812, 70.6363054807905),(-160.032348632812, 70.6344840663086), (-160.037841796875, 70.6344840663086), (-160.037841796875, 70.6363054807905)])
print(x,y)
```

```bash
python centroid.py
-160.03509089358298 70.63539286610323
```

要把它变成一个可以在查询时使用的 SQL UDF，最简单的做法是把问题拆成几个函数。

```sql
CREATE FUNCTION area AS (v1,v2) -> ((v1.1 * v2.2) - (v2.1 * v1.2))

CREATE FUNCTION signed_area AS polygon ->
   (
       arrayFold((acc, x) -> (
       (acc.1) + ((((x.1).1) + ((polygon[((x.2) + 1) % (length(polygon) + 1)]).1)) * area(x.1, polygon[((x.2) + 1) % (length(polygon) + 1)])),
       (acc.2) + ((((x.1).2) + ((polygon[((x.2) + 1) % (length(polygon) + 1)]).2)) * area(x.1, polygon[((x.2) + 1) % (length(polygon) + 1)])),
       (acc.3) + area(x.1, polygon[((x.2) + 1) % (length(polygon) + 1)])), arrayZip(polygon, range(1, length(polygon) + 1)), (0.0, 0.0, 0.0)
   )
)

CREATE FUNCTION centroid as polygon -> ((signed_area(polygon).1) / ((6 * (signed_area(polygon).3)) * 0.5), (signed_area(polygon).2) / ((6 * (signed_area(polygon).3)) * 0.5))
```

快速测试一下，确认 UDF 给出的结果与 Python 实现一致。

```sql
SELECT centroid([(-160.037841796875, 70.6363054807905), (-160.032348632812, 70.6363054807905), (-160.032348632812, 70.6344840663086), (-160.037841796875, 70.6344840663086), (-160.037841796875, 70.6363054807905)]) AS centroid

┌─centroid────────────────────────────────┐
│ (-160.03509089358298,70.63539286610323) │
└─────────────────────────────────────────┘

1 row in set. Elapsed: 0.017 sec.
```

有了这些函数，我们就可以读取多边形数据，并算出一个由经度和纬度组成的质心。后面会看到，在可视化数据时这些质心能派上用场。

### 加载数据

下面所有查询其实都可以直接用 `iceberg` 表函数跑，但那样每次查询都要重新下载数据，性能往往受限于网络带宽。由于我们要跑不少查询，把数据加载进 ClickHouse、享受前面提到的性能优势是更合理的做法。我们修改表结构，加入转换后的多边形（一个 [Ring 类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo#ring)，见下文）和质心（一个 [Point 类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo#point)），并用上面的函数把它们提取出来。

```sql
CREATE TABLE default.ookla
(
	`quadkey` Nullable(String),
	`polygon` Ring,
	`centroid` Point,
	`avg_d_kbps` Nullable(Int32),
	`avg_u_kbps` Nullable(Int32),
	`avg_lat_ms` Nullable(Int32),
	`avg_lat_down_ms` Nullable(Int32),
	`avg_lat_up_ms` Nullable(Int32),
	`tests` Nullable(Int32),
	`devices` Nullable(Int32),
	`year_month` Nullable(Date)
)
ENGINE = MergeTree ORDER BY tuple()

INSERT INTO ookla SELECT
	quadkey,
	readWKTPolygon(assumeNotNull(tile))[1] AS polygon,
	centroid(polygon) AS centroid,
	avg_d_kbps,
	avg_u_kbps,
	avg_lat_ms,
	avg_lat_down_ms,
	avg_lat_up_ms,
	tests,
	devices,
	year_month
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ookla/iceberg/')

0 rows in set. Elapsed: 549.829 sec. Processed 128.01 million rows, 3.75 GB (232.81 thousand rows/s., 6.82 MB/s.)
Peak memory usage: 2.16 GiB.
```

> **Note**：读者可能注意到我们只取了 `readWKTPolygon` 返回数组的第一个元素。多边形可以由多个环（ring）组成，每个环都是一块闭合区域。第一个元素描述外轮廓，后续元素描述内部空洞。由于我们的多边形都是闭合的、没有内部空洞，所以只有单个元素——这让我们可以把多边形映射到更简单的 `Ring` 类型。

我们这个示例只包含固定设备的数据。移动设备的数据也存在，好奇的读者可以自己试。

### 从多边形到 SVG

如前所述，现在我们已经可以借助若干可视化工具来渲染这些数据。但这些工具都有成本——安装，以及更重要的，花时间熟悉并掌握它们。既然 SVG 本身就是一种能渲染多边形的矢量格式，那我们能不能直接把这些多边形转成 SVG，从而用 2D 的方式把数据画成地图？

这需要一个把每个多边形转成 [SVG polygon 条目](https://www.w3schools.com/graphics/svg_polygon.asp)的手段。理想情况下，我们还希望能设置每个多边形的样式来表达某个指标，比如下载速度。和往常一样，社区早就想到了这个问题——ClickHouse 提供了 [SVG 函数](https://clickhouse.com/docs//sql-reference/functions/geo/svg)！

它能把 ClickHouse 里的 `Polygon` 转成 SVG polygon，并且可以传入样式：

```sql
SELECT SVG([(-160.037841796875, 70.6363054807905), (-160.032348632812, 70.6363054807905), (-160.032348632812, 70.6344840663086), (-160.037841796875, 70.6344840663086), (-160.037841796875, 70.6363054807905)], 'fill: rgb(255, 55,38);') AS svg FORMAT Vertical

Row 1:
──────
svg: <polygon points="-160.038,70.6363 -160.032,70.6363 -160.032,70.6345 -160.038,70.6345 -160.038,70.6363" style="fill: rgb(255, 55,38);"/>

1 row in set. Elapsed: 0.002 sec.
```

### 从点到像素

上面看起来很可行，但如果要画成 2D 地图，我们不能直接把坐标当成横纵坐标用。这些坐标表示的是三维曲面（也就是地球表面）上的位置，而不是二维平面。把经纬度转换到地图或屏幕这类二维平面上的技术叫投影（projection），有很多种。这个过程必然包含某种折中或形变——因为要把球面摊平，不可能完全不拉伸或压缩地表。

地图上最常用的投影之一是[墨卡托投影](https://en.wikipedia.org/wiki/Mercator_projection)。它有不少优点：最主要的是在局部尺度上保持角度和形状，这让它非常适合导航；它还有一个好处是等角航线（恒定方位）是直线，导航起来简单。最后，虽然墨卡托投影在赤道附近能准确表示面积，但越往两极，它对大小和形状的扭曲就越严重。格陵兰、南极洲这些陆块看起来会比现实中大得多。

ClickHouse 没有内置的墨卡托函数，但我们可以用另一个 SQL UDF 解决。这里我们把点投影到 1024x1024 的像素空间。

```sql
-- coord (lon, lat) format
CREATE OR REPLACE FUNCTION mercator AS (coord, width, height) -> (
   ((coord.1) + 180) * (width / 360),
   (height / 2) - ((width * ln(tan((pi() / 4) + ((((coord.2) * pi()) / 180) / 2)))) / (2 * pi()))
)

SELECT mercator((-160.037841796875, 70.6363054807905), 1024, 1024) AS pixel_coords

┌─pixel_coords──────────────────┐
│ (56.78125,223.79687511938704) │
└───────────────────────────────┘

1 row in set. Elapsed: 0.001 sec.
```

要把投影应用到整个多边形上，可以用 [`arrayMap`](https://clickhouse.com/docs/en/sql-reference/functions/higher-order-functions#arraymap) 函数。

```sql
SELECT polygon, arrayMap(p -> mercator(p, 1024, 1024), polygon) AS pixels
FROM ookla
LIMIT 1
FORMAT Vertical

Row 1:
──────
polygon: [(-51.30615234375,-30.0358110426678),(-51.3006591796875,-30.0358110426678),(-51.3006591796875,-30.0405664305846),(-51.30615234375,-30.0405664305846),(-51.30615234375,-30.0358110426678)]
pixels:  [(366.0625,601.6406251005949),(366.078125,601.6406251005949),(366.078125,601.6562501003996),(366.0625,601.6562501003996),(366.0625,601.6406251005949)]

1 row in set. Elapsed: 0.012 sec.
```

### 体积限制

有了 SVG 和墨卡托函数，我们已经可以生成第一张 SVG 了。下面的查询遍历完整的 1.28 亿个多边形，把它们转成 `svg` 元素。我们还输出开头的 `<svg>` 和结尾的 `</svg>` 标签，其中包含背景色和 [viewBox](https://developer.mozilla.org/en-US/docs/Web/SVG/Attribute/viewBox) 的坐标。

这第一个查询我们想确认渲染手法本身是否可行，所以用固定样式、暂时不考虑任何指标。我们把查询输出重定向到文件。注意这里用了 [CustomSeparated](https://clickhouse.com/docs/en/sql-reference/formats#format-customseparated) 输出格式来生成 `svg` 的开闭标签。

```bash
clickhouse client --query "SELECT SVG(arrayMap(p -> mercator(p, 1024, 1024), polygon), 'fill: rgb(255, 55,38);')
FROM ookla
FORMAT CustomSeparated
SETTINGS format_custom_result_before_delimiter = '<svg style=\"background-color: rgb(17,17,17);\" viewBox=\"0 0 1024 1024\" xmlns:svg=\"http://www.w3.org/2000/svg\" xmlns=\"http://www.w3.org/2000/svg\">', format_custom_result_after_delimiter = '</svg>', format_custom_escaping_rule = 'Raw'" > world.svg
```

很多人可能已经猜到了：1.28 亿个多边形会生成一个相当大的 SVG 文件！

```bash
(base) clickhouse@ClickHouse-MacBook-Pro ookla % ls -lh world.svg
-rw-r--r--  1 dalemcdiarmid  wheel	31G  2 Feb 17:04 world.svg
```

31 GB，这在大多数机器上浏览器或工具都渲染不了，用 [ImageMagick](https://www.imagemagick.org/script/index.php) 这类工具转成压缩格式也不现实。如果你有办法做到，欢迎告诉我们！

### 用字典做汇总

第一反应可能是把数据汇总成代表地理区域的更大的多边形。为此我们需要一种手段，判断每个小多边形落在哪个大多边形里。用 [`polygonsWithinCartesian`](https://clickhouse.com/docs/en/sql-reference/functions/geo/polygons#polygonswithincartesian) 这类函数是可行的，但对 1.28 亿个多边形来说计算代价会很高。

幸运的是，ClickHouse 有[多边形字典（Polygon Dictionaries）](https://clickhouse.com/docs/en/sql-reference/dictionaries/external-dictionaries/external-dicts-dict-polygon/)正好解决这个问题。它让用户可以高效地查找包含某个特定点的多边形。这就要求我们每个小多边形都由单个点来代表，比如质心 :)

举个例子，假设我们想把这些多边形汇总到国家维度。我们把目标多边形存进一张 `countries` 表：

```sql
CREATE TABLE countries
(
  `name` String,
  `coordinates` MultiPolygon
)
ENGINE = MergeTree
ORDER BY name

INSERT INTO countries
SELECT name, coordinates
FROM (
SELECT JSONExtractString(JSONExtractString(json, 'properties'), 'ADMIN') as name,
JSONExtractString(JSONExtractRaw(json, 'geometry'), 'type') as type,
if(type == 'Polygon', [JSONExtract(JSONExtractRaw(JSONExtractRaw(json, 'geometry'), 'coordinates'), 'Polygon')], JSONExtract(JSONExtractRaw(JSONExtractRaw(json, 'geometry'), 'coordinates'), 'MultiPolygon')) as coordinates
 	FROM (SELECT arrayJoin(JSONExtractArrayRaw(json, 'features')) as json
       	FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/countries/countries.geojson', JSONAsString)))
```

我们的国家多边形以 geoJSON 表示，可以在这里拿到。上面的 `INSERT SELECT` 用 `JSONExtract*` 系列函数从 JSON 里抽出这些多边形，存进 `countries` 表。

这个主题同样有一期视频，讲这个查询和随后的字典：[https://www.youtube.com/watch?v=FyRsriQp46E](https://www.youtube.com/watch?v=FyRsriQp46E)

```sql
CREATE DICTIONARY country_polygons
(
    `coordinates` MultiPolygon,
    `name` String
)
PRIMARY KEY coordinates
SOURCE(CLICKHOUSE(TABLE 'countries'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(POLYGON(STORE_POLYGON_KEY_COLUMN 1))
```

这个字典以多边形的坐标为索引，允许我们通过 [`dictGet`](https://clickhouse.com/docs/en/sql-reference/functions/ext-dict-functions#dictGet) 函数检索某个经纬度所属的多边形。例如：

```sql
SELECT dictGet(country_polygons, 'name', (-2.72647, 55.599621)) AS location

┌─location───────┐
│ United Kingdom │
└────────────────┘
1 row in set. Elapsed: 0.012 sec.
```

注意这里的检索速度。除了在后面可视化时有用，这个字典还让我们能快速了解不同国家的互联网速度。比如我们可以很快确定，南乔治亚群岛也许是追求快网速的最佳居住地！

```sql
SELECT dictGet(country_polygons, 'name', centroid) AS country,
    avg(avg_d_kbps) AS download_speed,
    sum(devices) AS total_devices
FROM ookla
GROUP BY country
ORDER BY download_speed DESC
LIMIT 10

┌─country──────────────────────────────────┬─────download_speed─┬─total_devices─┐
│ South Georgia and South Sandwich Islands │    		 198885 │    		 4  │
│ Singapore                       		   │ 197264.31481017102 │  	    3591446 │
│ Hong Kong S.A.R.                		   │   166375.523948868 │  	    3891226 │
│ China                           		   │ 158978.10242450528 │ 	   53841880 │
│ Thailand                        		   │ 155309.49656953348 │ 	   27506456 │
│ Iceland                         		   │ 152290.62935414084 │   	 281514 │
│ United States of America        		   │ 149532.95964270137 │     246966470 │
│ South Korea                     		   │  149115.5647068738 │  	    2129690 │
│ United Arab Emirates            		   │  148936.4285346194 │  	    8380900 │
│ Jersey                          		   │ 146030.67963711882 │   	 100902 │
└──────────────────────────────────────────┴────────────────────┴───────────────┘

10 rows in set. Elapsed: 5.467 sec. Processed 256.01 million rows, 6.66 GB (46.83 million rows/s., 1.22 GB/s.)
Peak memory usage: 129.74 MiB.
```

最后，后面会看到，能按国家名高效地取回该国多边形也很有帮助。用一个基于同一张 `countries` 表的简单字典就能做到。

```sql
CREATE DICTIONARY default.country_names
(
	`coordinates` MultiPolygon,
	`name` String
)
PRIMARY KEY name
SOURCE(CLICKHOUSE(TABLE 'countries'))
LIFETIME(MIN 0 MAX 0)
LAYOUT(COMPLEX_KEY_HASHED())

SELECT dictGet(country_names, 'coordinates', 'Yemen') AS coords

[[[(53.308239457000155,12.11839453700017),(53.310267307000146,12.11144367200015)..

1 row in set. Elapsed: 0.007 sec.
```

关于字典的更多细节，推荐这篇[博客](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)。

### 全球 SVG

有了字典、质心、墨卡托 UDF 和 SVG 函数，我们可以生成第一张（可用的）SVG 了。

![country_svg.png](https://clickhouse.com/uploads/country_svg_03800935c7.png)

上面这张 SVG 是 9.2 MB，由下面这条查询生成，耗时 11 秒。如图例所示，红色代表慢的下载速度，绿色代表更快的连接速度。

```sql
WITH
   -- settings determining height, width and color range
   1024 AS height, 1024 AS width, [234, 36, 19] AS lc, [0, 156, 31] AS uc,
   country_rates AS
   (
       -- compute the average download speed per country using country_polygons dictionary
       SELECT
           dictGet(country_polygons, 'name', centroid) AS country,
           avg(avg_d_kbps) AS download_speed
       FROM ookla
       -- exclude 'Antarctica' as polygon isnt fully closed
       WHERE country != 'Antarctica'
       GROUP BY country
   ),
   (
       -- compute min speed over all countries
       SELECT min(download_speed)
       FROM country_rates
   ) AS min_speed,
   (
       -- compute max speed over all countries
       SELECT max(download_speed)
       FROM country_rates
   ) AS max_speed,
   country_colors AS
   (
       SELECT
           country,
           download_speed,
           (download_speed - min_speed) / (max_speed - min_speed) AS percent,
           -- compute a rgb value based on linear interolation between yellow and red
           format('rgb({},{},{})', toUInt8((lc[1]) + (percent * ((uc[1]) - (lc[1])))), toUInt8((lc[2]) + (percent * ((uc[2]) - (lc[2])))), toUInt8((lc[3]) + (percent * ((uc[3]) - (lc[3]))))) AS rgb,
           --  get polygon for country name and mercator project every point
           arrayMap(p -> arrayMap(r -> arrayMap(x -> mercator(x, width, height), r), p), dictGet(country_names, 'coordinates', country)) AS pixel_poly
       FROM country_rates
   )
-- convert country polygon to svg
SELECT SVG(pixel_poly, format('fill: {};', rgb))
FROM country_colors
-- send output to file
INTO OUTFILE 'countries.svg'
FORMAT CustomSeparated
SETTINGS format_custom_result_before_delimiter = '<svg style="background-color: rgb(17,17,17);" viewBox="0 0 1024 1024" xmlns:svg="http://www.w3.org/2000/svg" xmlns="http://www.w3.org/2000/svg">', format_custom_result_after_delimiter = '</svg>', format_custom_escaping_rule = 'Raw'

246 rows in set. Elapsed: 1.396 sec. Processed 384.02 million rows, 8.06 GB (275.15 million rows/s., 5.78 GB/s.)
Peak memory usage: 39.54 MiB.
```

虽然只是把前面这些概念拼起来，但这条查询里发生的事不少。我们在 SQL 里加了注释，应该有帮助，不过总结一下：

* 第一个 CTE 里声明若干常量，比如颜色梯度（`lc` 对应什么、`uc` 对应什么）和图像高度宽度。
* 对每个国家，我们用 `country_polygons` 字典算出平均速度，和前面那条查询类似。
* 基于上面的取值，算出最大和最小网速。这两个值用来给每个国家生成颜色，方式是颜色区间上的简单[线性插值](https://en.wikipedia.org/wiki/Linear_interpolation)。
* 对每个国家，用国家名通过反向字典 `country_names` 取回多边形。这些多边形很复杂，包含许多以 Ring 表示的内部空洞，因此需要用嵌套的 `arrayMap` 配合墨卡托投影函数来逐点投影。
* 最后，用 `SVG` 函数和 RGB 值把投影后的国家多边形转成 SVG，并通过 `INTO OUTFILE` 写到本地文件。

> 💡 **译注**：这里真正的技巧不是 `SVG()` 函数本身，而是**把多边形字典当成「点在多边形内」的加速结构**。1.28 亿个点逐一对 246 个国家多边形做包含判定是 O(n×m)，而 POLYGON 布局的字典把多边形建成空间索引（内部是网格 + 边界框剪枝），一次 `dictGet` 就是近似 O(1)。这也是为什么必须先有质心：字典的接口只接受单个点，不吃多边形——「先降维成一个点，再做归属」，是这类地理汇总的通用套路。

### 用 h3 索引做汇总

上面这条查询证明了「从地理数据渲染 SVG」这个思路可行，但它的汇总粒度太粗了。按国家看互联网速度虽然有趣，却只是比前面「按国家列出网速」的查询多走了一小步。

我们可以考虑用[公开来源](https://www.google.com/search?q=polygons+earth&oq=polygons+earth+&gs_lcrp=EgZjaHJvbWUyDAgAEEUYDxgWGB4YOTIICAEQABgWGB4yCAgCEAAYFhgeMg0IAxAAGIYDGIAEGIoFMg0IBBAAGIYDGIAEGIoFMg0IBRAAGIYDGIAEGIoFMg0IBhAAGIYDGIAEGIoF0gEINjM5MWowajSoAgCwAgA&sourceid=chrome&ie=UTF-8)的更大的多边形来填充 `country_polygons` 字典。但这有点受限；理想情况下，我们希望能按指定分辨率生成自己的矢量，由分辨率来控制所渲染多边形的大小。

[H3](https://eng.uber.com/h3/) 是 Uber 开发的地理索引系统，它把地球表面划分成均匀六边形单元的网格。这个系统是层次化的：顶层每个六边形（「父」）都能拆成七个更小的六边形（「子」），以此类推。使用这个索引系统时，我们指定 0 到 15 之间的分辨率。分辨率越大，每个六边形越小，覆盖地球表面需要的数量也越多。

不同分辨率对应的多边形数量差异，可以用一条简单的 ClickHouse 查询说明，其中用到 [`h3NumHexagons`](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3#h3numhexagons) 函数，它返回每个分辨率下的六边形数量。

```sql
SELECT h3NumHexagons(CAST(number, 'UInt8')) AS num_hexagons
FROM numbers(0, 16)

┌─res─┬────num_hexagons─┐
│   0 │    		    122 │
│   1 │    		    842 │
│   2 │   		   5882 │
│   3 │  		  41162 │
│   4 │ 		  88122 │
│   5 │		    2016842 │
│   6 │   	   14117882 │
│   7 │   	   98825162 │
│   8 │  	  691776122 │
│   9 │ 	 4842432842 │
│  10 │     33897029882 │
│  11 │    237279209162 │
│  12 │   1660954464122 │
│  13 │  11626681248842 │
│  14 │  81386768741882 │
│  15 │ 569707381193162 │
└─────┴─────────────────┘

16 rows in set. Elapsed: 0.001 sec.
```

ClickHouse 通过[一系列函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3)支持 h3，其中包括用 [`geoToH3`](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3#geotoh3) 把经纬度按指定分辨率转成 h3 索引。借此我们可以把质心转成 h3 索引，在其上聚合、计算平均下载速度等统计量。聚合完成后，再用 [`h3ToGeoBoundary`](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3#h3togeoboundary) 逆向：把 h3 索引和它的六边形转回多边形。最后用墨卡托投影和 `SVG` 函数产出 SVG。整个过程如下：

{{< figure src="/images/posts/clickhouse/blog-0471-exploring-global-internet-speeds-with-apache-iceberg-clickhouse/01-flow.svg" caption="纯 SQL 出图的完整链路：多边形按鞋带公式算出质心，质心转成 h3 索引后按六边形聚合，再用 h3ToGeoBoundary 取回边界、逐点做墨卡托投影，最后由 SVG() 拼成一行行 polygon 标签写进文件。" >}}

上图展示的是分辨率为 6 时的结果，共产出 14,117,882 个多边形，文件大小 165MB。在 Macbook M2 上，Chrome 渲染大约需要 1 分钟。
通过调整分辨率，我们可以控制多边形大小和可视化细节的粒度。如果把分辨率降到 4，文件大小也随之降到 9.2MB，图像变粗，Chrome 几乎可以瞬时渲染。

![h3_as_svg_res_4.png](https://clickhouse.com/uploads/h3_as_svg_res_4_758b1401ef.png)

这里的查询：

```sql
WITH
   1024 AS height, 1024 AS width, 6 AS resolution, 30 AS lc, 144 AS uc,
   h3_rates AS
   (
       SELECT
           geoToH3(centroid.1, centroid.2, resolution) AS h3,
           avg(avg_d_kbps) AS download_speed
       FROM ookla
       – filter out as these are sporadic and don’t cover the continent
       WHERE dictGet(country_polygons, 'name', centroid) != 'Antarctica'
       GROUP BY h3
   ),
   (
       SELECT min(download_speed) FROM h3_rates
   ) AS min_speed,
   (
       SELECT quantile(0.95)(download_speed) FROM h3_rates
   ) AS max_speed,
   h3_colors AS
   (
       SELECT
           -- sqrt gradient
           arrayMap(x -> (x.2), arrayConcat(h3ToGeoBoundary(h3), [h3ToGeoBoundary(h3)[1]])) AS longs,
           sqrt(download_speed - min_speed) / sqrt(max_speed - min_speed) AS percent,
           -- oklch color with gradient on hue
           format('oklch(60% 0.23 {})', toUInt8(lc + (percent * (uc - lc)))) AS oklch,
           arrayMap(p -> mercator((p.2, p.1), width, height), h3ToGeoBoundary(h3)) AS pixel_poly
       FROM h3_rates
       -- filter out points crossing 180 meridian
       WHERE arrayExists(i -> (abs((longs[i]) - (longs[i + 1])) > 180), range(1, length(longs) + 1)) = 0
   )
SELECT SVG(pixel_poly, format('fill: {};', oklch))
FROM h3_colors
INTO OUTFILE 'h3_countries.svg' TRUNCATE
FORMAT CustomSeparated
SETTINGS format_custom_result_before_delimiter = '<svg style="background-color: rgb(17,17,17);" viewBox="0 0 1024 1024" xmlns:svg="http://www.w3.org/2000/svg" xmlns="http://www.w3.org/2000/svg">', format_custom_result_after_delimiter = '</svg>', format_custom_escaping_rule = 'Raw'

55889 rows in set. Elapsed: 10.101 sec. Processed 384.02 million rows, 8.06 GB (38.02 million rows/s., 798.38 MB/s.)
Peak memory usage: 23.73 MiB.
```

除了把质心转成 h3 索引并聚合之外，这条查询还有几个有意思的地方：

* 我们把经度抽成单独的数组，并把第一个元素追加到末尾，即 `arrayMap(x -> (x.2), arrayConcat(h3ToGeoBoundary(h3), [h3ToGeoBoundary(h3)[1]]))`。这样就能检查相邻经度点对，过滤掉跨越 180 度经线的那些（它们会渲染成一道道毁掉画面的线），即 `WHERE arrayExists(i -> (abs((longs[i]) - (longs[i + 1])) > 180), range(1, length(longs) + 1)) = 0`。
* 我们没有使用 RGB 颜色梯度，而是选了 Oklch。它相比 RGB（以及 HSL）有[若干优势](https://evilmartians.com/chronicles/oklch-in-css-why-quit-rgb-hsl)：结果更符合预期、梯度更平滑，而且更好生成——调色只需要改动一个维度（色相）。上面的调色从红色（低带宽）到绿色（高带宽），色相在 30 到 144 之间按平方根梯度变化。这里用 `sqrt` 是为了让数值分布更均匀——线性映射时数值会自然聚成一团——从而能区分开不同区域。上限取 p95 也有同样的帮助。

### 换用栅格化

上面的 h3 索引方案很灵活，在分辨率大约 7 以内时渲染图像是现实的。更高的分辨率产出的文件大多数浏览器都渲染不了：比如 7 和 8 分别产出 600MB（勉强能渲染！）和 1.85GB。在这些高分辨率下，某些地理区域（例如非洲）缺数据的问题也会更明显——每个质心对应的多边形变小了，也就是更多空间其实是空的。

另一种做法是[把图像栅格化](https://en.wikipedia.org/wiki/Rasterisation)：为每个质心生成一个像素，而不是一个多边形。这个方案可能更灵活——当我们通过墨卡托函数指定期望分辨率时，它直接对应到用来表示质心的像素数量。在等效的多边形数量下，数据的磁盘占用也应该更小。

原理很简单。用墨卡托函数投影每个质心，指定分辨率并对 x、y 值取整。每一对 x、y 就是一个像素，在其上用简单的 `GROUP BY` 就能算出平均下载速率之类的统计量。下面这条查询用这个思路计算每个 x,y 像素的平均下载速率（分辨率 2048×2048），并按行列顺序返回像素。

```sql
SELECT
	(y * 2048) + x AS pos,
	avg(avg_d_kbps) AS download_speed
FROM ookla
GROUP BY
	round(mercator(centroid, 2048, 2048).1) AS x,
	round(mercator(centroid, 2048, 2048).2) AS y
ORDER BY pos ASC WITH FILL FROM 0 TO 2048 * 2048
```

沿用前面描述的思路，下面这条查询基于下载速度的最小/最大范围计算颜色梯度，为每个像素输出一个 RGBA 值。我们把 alpha 通道固定为 255，颜色梯度用线性函数、上界取 p95（有助于压缩梯度）。这里我们用这条查询创建了一个视图 `ookla_as_pixels`，简化后续可视化步骤。注意我们用背景色 (17, 17, 17, 255) 表示下载速度为空值的像素（即没有数据点），并确保 RGBA 值都是 `UInt8`。

```sql
CREATE OR REPLACE VIEW ookla_as_pixels AS
WITH [234, 36, 19] AS lc, [0, 156, 31] AS uc, [17,17,17] As bg,
pixels AS
(
	SELECT (y * 2048) + x AS pos,
    	avg(avg_d_kbps) AS download_speed
	FROM ookla
	GROUP BY
    	round(mercator(centroid, 2048, 2048).1) AS x,
    	round(mercator(centroid, 2048, 2048).2) AS y
	ORDER BY
    	pos WITH FILL FROM 0 TO 2048 * 2048
),
(
	SELECT min(download_speed)
	FROM pixels
) AS min_speed,
(
	SELECT quantile(0.95)(download_speed)
	FROM pixels
) AS max_speed,
pixel_colors AS (
	SELECT
	least(if(isNull(download_speed),0, (download_speed - min_speed) / (max_speed - min_speed)), 1.0) AS percent,
	if(isNull(download_speed),bg[1], toUInt8(lc[1] + (percent * (uc[1] - lc[1])))) AS red,
	if(isNull(download_speed),bg[2], toUInt8(lc[2] + (percent * (uc[2] - lc[2])))) AS green,
	if(isNull(download_speed),bg[3], toUInt8(lc[3] + (percent * (uc[3] - lc[3])))) AS blue
	FROM pixels
) SELECT red::UInt8, green::UInt8, blue::UInt8, 255::UInt8 as alpha FROM pixel_colors
```

把这份数据转成图像，最简单的方式是用 [Canvas 元素](https://www.w3schools.com/html/html5_canvas.asp)加一点简单的 JS。我们实际上每个像素 4 个字节，总共 2048 x 2048 x 4 字节，约 16MB。用 `putImageData` 就能把这份数据直接铺进 canvas。

```html
<!doctype html>
<html>
<head>
   <meta charset="utf-8">
   <link rel="icon" href="favicon.png">
   <title>Simple Ookla Visual</title>
</head>
<body>
   <div id="error"></div>
   <canvas id="canvas" width="2048" height="2048"></canvas>
   <script>
       async function render(tile) {
           const url = `http://localhost:8123/?user=default&default_format=RowBinary`;
           const response = await fetch(url, { method: 'POST', body: 'SELECT * FROM ookla_as_pixels' });
           if (!response.ok) {
               const text = await response.text();
               let err = document.getElementById('error');
               err.textContent = text;
               err.style.display = 'block';
               return;
           }
           buf = await response.arrayBuffer();
           let ctx = tile.getContext('2d');
           let image = ctx.createImageData(2048, 2048);
           let arr = new Uint8ClampedArray(buf);

           for (let i = 0; i < 2048 * 2048 * 4; ++i) {
               image.data[i] = arr[i];
           }
           ctx.putImageData(image, 0, 0, 0, 0, 2048, 2048);
           let err = document.getElementById('error');
           err.style.display = 'none';
       }
       const canvas = document.getElementById("canvas");
       render(canvas).then((err) => {
           if (err) {
               let err = document.getElementById('error');
               err.textContent = text;
           } else {
               err.style.display = 'none'
           }
       })
   </script>
</body>
</html>
```

> **Note**：这段代码[由](https://github.com/ClickHouse/adsb.exposed/blob/main/index.html#L407) Alexey Milovidov 提供，他把这件事推到了一个全新的高度：[ADS-B 数据上的交互式可视化与分析](https://github.com/ClickHouse/adsb.exposed/tree/main)。

上面这段利用了 ClickHouse 的 [HTTP 接口](https://clickhouse.com/docs/en/interfaces/http)以及以 [RowBinary 格式](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#exporting-to-rowbinary)返回结果的能力。创建视图把 SQL 大幅简化成 `SELECT * FROM ookla_as_pixels`。结果图如下：

![h3_raster](https://clickhouse.com/uploads/h3_raster_c5c7db39fa.png)

相比 SVG 方案，这是一个不错的替代选择——尽管我们确实用了一点点 SQL 之外的东西 :)

## 结语

这篇文章介绍了 Iceberg 数据格式，讨论了 ClickHouse 当前的支持状况，并给出了查询与导入数据的示例。我们探索了以 Iceberg 格式分发的 Ookla 互联网速度数据集，并借此机会走了一遍 h3 索引、多边形字典、墨卡托投影、颜色插值和用 UDF 计算质心——所有这些都服务于一个目标：只用 SQL 可视化这些数据。

我们主要关注了下载速度和固定设备，但很希望看到其他人用类似的方法去探索其他指标。或者，也欢迎对上面这些做法提出改进建议！

---

## 总结

- **Iceberg 对 ClickHouse 的价值在「冷热分层」而不是取代**：冷数据留在湖里、长期保留且开放可读，热数据搬到 ClickHouse 换低延迟和高并发；`iceberg()` 表函数是这条路径的入口。
- **当时的四个限制要记住**：不支持行级删除（v2）与 schema 演进、不利用分区裁剪、绑定 S3、不利用排序信息跳文件——评估生产可用性时这四点比功能列表更重要。
- **「多边形 → 点 → 索引 → 多边形」是这类地理汇总的通用骨架**：质心把二维形状压成一个点，字典或 h3 把点映射到更高层级的单元，`h3ToGeoBoundary` / `dictGet` 再把单元还原成可渲染的几何。
- **分辨率是唯一的成本旋钮**：h3 分辨率从 4 到 6，多边形数从 8.8 万涨到 1418 万、文件从 9.2 MB 涨到 165 MB；再往上（7、8）文件到 600 MB 和 1.85 GB，浏览器基本就顶不住了。
- **SVG 方案的天花板是渲染器而不是数据库**：31 GB 的「全量多边形」SVG 说明了这一点——瓶颈在浏览器解析几何，不在查询。栅格化把同一份数据压成 16 MB 的 RGBA 字节流，绕开了这个瓶颈。
- **性能数字可以当参照**：加载 1.28 亿行（3.75 GB）到 MergeTree 用了 550 秒（约 23 万行/秒），但瓶颈是网络而不是计算——这也解释了为什么本地表能把后续查询压到秒级。
