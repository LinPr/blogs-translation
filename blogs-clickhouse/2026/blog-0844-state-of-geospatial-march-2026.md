# ClickHouse 地理空间能力现状（2026 年 3 月）

> 原文标题：State of Geospatial in ClickHouse in March 2026
> 原文链接：https://clickhouse.com/blog/state-of-geospatial-march-2026
> 发布日期：2026-07-30

---

## 核心要点

- ClickHouse 的地理空间能力是逐年长出来的，不是一次成型：`system.functions` 里带 Geo 分类的函数已超 **90 个**，2021（v21.x）一年就新增了 **39 个**。
- 六个具体几何类型（`Point`/`Ring`/`LineString`/`MultiLineString`/`Polygon`/`MultiPolygon`）**都是原语类型的别名**，底层是 `Tuple(Float64, Float64)` 与 `Array(T)`，可用 `::` 零成本互转；v25.11 的 `Geometry` 则是 `Variant(...)`，一列之内可混装多种几何，但点号访问返回 `Nullable(T)`，需再 `::Point` 剥掉 `Nullable`。
- 坐标顺序是最大的坑：几何函数统一按 **(longitude, latitude)** 取值，而 `geoToH3` 与 `h3ToGeoBoundary` 反着来、按 **(latitude, longitude)**，数据源（GPS、OpenStreetMap）也常是 lat/lon。
- 生产上最重要的加速手段是 **polygon dictionary**：用 `dictGet` 做索引查找，替代对多边形表逐行 `pointInPolygon` 全表比对；NYC 出租车 1000 万行按行政区聚合因此可行。
- 三种网格系统里 H3 是默认选择（40+ 函数、六边形、近似等面积），Geohash 只剩 3 个函数、单元格是矩形且不等面积，S2 主要用于与 BigQuery / Google Maps 互通。
- 明确的边界：**没有 R-tree、没有 CRS 感知、`areaSpherical` 返回球面度而非平方米、没有索引级的临时空间 join**；这些场景该上 PostGIS。

## 导读

这篇文章盘点了 2026 年 3 月时 ClickHouse 地理空间能力的全貌：历史演进、类型系统、WKT/WKB 摄取导出、空间运算、三套网格索引，以及它明确做不到什么。作者的核心判断是——ClickHouse 的强项是「把海量位置观测离散到网格里再聚合」，这正好对上它的列式聚合模型；而精确几何拓扑、坐标重投影、大表之间的临时空间 join 则是 PostGIS 的地盘。文中所有查询都带真实输出，NYC 出租车例子还给出了 H3 索引相对包围盒查询约 **12 倍**的实测差距。

---

ClickHouse 最广为人知的身份是为大规模速度而生的分析引擎，但过去几年里，它长出了一套完整得令人意外的地理空间能力。

本文将带你看一遍现状：类型系统、函数、那些扎手的边角，以及 ClickHouse 适合什么、不适合什么。

## 简史 {#a-brief-history}

ClickHouse 的地理空间支持是随时间稳步生长的，而不是一次性到位。

ClickHouse 采用 YY.MM 版本号方案——20.1 发布于 2020 年 1 月，21.9 发布于 2021 年 9 月，以此类推。最早的地理空间函数早于这套方案，在函数目录里显示为 1.x 版本。

那些早期函数只是寥寥几个坐标距离函数：`greatCircleDistance`，以及后来加入的 `geoDistance`。当时没有几何类型——函数直接接收原始坐标值作为参数。

2020 年（20.1 版本）引入了基于网格的索引系统：`geohashEncode`/`geohashDecode` 与 [H3](https://h3geo.org/)（Uber 的六边形层次网格）都在那个版本落地。[S2](https://s2geometry.io/)（Google 的球面几何库）随后在 2021 年（21.9 版本）跟进。这几套东西覆盖了现实世界空间分析的绝大部分场景——把观测值分箱到单元格、按选定分辨率做区域聚合、邻近查找——而 ClickHouse 处理这些极快。

`Point`、`Ring`、`Polygon` 和 `MultiPolygon` 在 v20.5（2020 年 5 月）到来，最初藏在实验性开关后面。它们是叠加在 ClickHouse 已有原语——`Tuple` 与 `Array`——之上的自定义名字，而不是一种独立的存储格式。实验性开关在 v23.5 被移除，它们正式可用于生产。像 `readWKTPolygon` 与 `svg` 这类 WKT 解析函数在 v21.4 跟进。`LineString` 更晚，到 v24.6 才加入。

最近两项最重要的补充都发生在 2025 年。v25.11 引入的 `Geometry` 类型使用了 [`Variant`](https://clickhouse.com/docs/en/sql-reference/data-types/variant) 类型，可以在单列里容纳任意几何子类型——点、多边形、线串并存——而不必拆成多列或多表。WKB（Well-Known Binary）支持几乎同期到来（v25.7–v25.12），使得从 [PostGIS](https://postgis.net) 和其他 GIS 工具直接导入成为可能，不需要再走一趟文本解析。

如果你想自己追溯这段历史，可以查 `system.functions` 表，它记录了每个函数是在哪个版本引入的：

```sql
SELECT
    splitByChar('.', introduced_in)[1] AS major_version,
    count(),
    bar(count(), 0, 40, 40) AS chart
FROM system.functions
WHERE categories LIKE '%Geo%'
GROUP BY major_version
ORDER BY major_version ASC
```

```shell
┌─major_version─┬─count()─┬─chart───────────────────────────────────┐
│ 1             │       5 │ █████                                   │
│ 20            │      17 │ █████████████████                       │
│ 21            │      39 │ ███████████████████████████████████████ │
│ 22            │      23 │ ███████████████████████                 │
│ 25            │      15 │ ███████████████                         │
└───────────────┴─────────┴─────────────────────────────────────────┘
```

2021 年那一大批函数，反映的是 WKT 解析函数、S2 支持以及更多 H3 函数在同一年内集中落地。

要查看带精确版本的完整列表，可以用 [`sortableSemVer`](https://clickhouse.com/blog/semantic-versioning-udf) 来正确排序版本字符串（例如 ClickHouse 内置的 `version` 类型按字典序排不出 `20.1` 在 `21.4` 之前）：

```sql
CREATE FUNCTION sortableSemVer AS version ->
    arrayMap(
        x -> toUInt32OrZero(x),
        splitByChar('.', extract(version, '(\d+(\.\d+)+)'))
    );

SELECT name, introduced_in
FROM system.functions
WHERE categories LIKE '%Geo%'
ORDER BY sortableSemVer(introduced_in) ASC;
```

函数总数超过 90 个，这里不逐一列出。

## 类型系统 {#the-type-system}

截至 26.1 版本，ClickHouse 有六个[具体几何类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo)。每一个都是某个原语类型的具名别名：

| 类型 | 存储形态 | 说明 |
|---|---|---|
| `Point` | `Tuple(Float64, Float64)` | 单个 (x, y) 坐标 |
| `Ring` | `Array(Point)` | 不带洞的闭合多边形环 |
| `LineString` | `Array(Point)` | 开放或闭合的折线 |
| `MultiLineString` | `Array(LineString)` | 多条线 |
| `Polygon` | `Array(Ring)` | 一个多边形；第一个环是外边界，后续环是洞 |
| `MultiPolygon` | `Array(Polygon)` | 多个多边形 |

正因为它们是原语之上的别名，你可以用 `::` 语法从底层原语类型转型到具名地理类型：

{{< figure src="/images/posts/clickhouse/blog-0844-state-of-geospatial-march-2026/01-flow.svg" caption="几何类型的三层结构：六个具名类型只是 Tuple/Array 的别名（不新增存储格式），Geometry 再用 Variant 把这些子类型收进同一列，所以转型是元数据层面的改名而非数据重编码。" >}}

```sql
SELECT
    (51.5, -0.12) AS tuple, toTypeName(tuple),
    tuple::Point AS point, toTypeName(point),
    [(0,0),(1,1),(2,0)] AS arr, toTypeName(arr),
    arr::LineString AS linestring, toTypeName(linestring);
```

```shell
Row 1:
──────
tuple:                  (51.5,-0.12)
toTypeName(tuple):      Tuple(Float64, Float64)
point:                  (51.5,-0.12)
toTypeName(point):      Point
arr:                    [(0,0),(1,1),(2,0)]
toTypeName(arr):        Array(Tuple(UInt8, UInt8))
linestring:             [(0,0),(1,1),(2,0)]
toTypeName(linestring): LineString
```

几何类型本身不关心顺序——`Point` 就是个 `Tuple(Float64, Float64)`，内置并不区分哪个值是经度、哪个是纬度。不过 ClickHouse 的地理函数遵循 **(longitude, latitude)** 约定——x 在前、y 在后。这一点坑了不少习惯于 GPS 或地图 API 里 lat/lon 约定的人。

你可以直接创建带类型的列。例如下面这张表有一个 `Point` 列和一个 `Polygon` 列：

```sql
CREATE TABLE places (
    name    String,
    location Point,
    boundary Polygon
)
ORDER BY name;
```

### `Geometry` 类型 {#the-geometry-type}

`Geometry` 就是 [`Variant`](https://clickhouse.com/docs/en/sql-reference/data-types/variant)`(Point, LineString, MultiLineString, Ring, Polygon, MultiPolygon)`。它能在单列里容纳上述任意类型，这意味着你可以存混合几何数据——点、多边形、线串并存——而不必拆成多列或多表。

（视频：https://www.youtube.com/watch?v=pO8PPAl2Dr0）

你可以把任意具体类型转型为 `Geometry`，再用点号语法把它取回来：

```sql
SELECT
    (51.5, -0.12)::Point AS point, toTypeName(point),
    point::Geometry AS geom, toTypeName(geom),
    geom.Point AS point2, toTypeName(point2)
FORMAT Vertical;
```

```shell
Row 1:
──────
point:              (51.5,-0.12)
toTypeName(point):  Point
geom:               (51.5,-0.12)
toTypeName(geom):   Geometry
point2:             (51.5,-0.12)
toTypeName(point2): Nullable(Point)
```

点号语法返回的是 `Nullable(T)` 而不是 `T`——因为在真实表里，某一行可能存的是 `Polygon` 或 `LineString` 而非 `Point`，那时 `geom.Point` 就是 `NULL`。如果我们需要一个纯粹的 `Point`，可以用 `::Point` 转型把 `Nullable` 剥掉：

```sql
SELECT
    (51.5, -0.12)::Point AS point, toTypeName(point),
    point::Geometry AS geom, toTypeName(geom),
    geom.Point::Point AS point2, toTypeName(point2)
FORMAT Vertical;
```

```shell
Row 1:
──────
point:              (51.5,-0.12)
toTypeName(point):  Point
geom:               (51.5,-0.12)
toTypeName(geom):   Geometry
point2:             (51.5,-0.12)
toTypeName(point2): Point
```

> 💡 **译注**：`Nullable(Point)` 这个返回类型不是多余的防御——`Variant` 的每个分支只在对应行上有值，其他行取该分支时必然为空，所以类型系统必须表达「可能没有」。而 `Nullable` 会带来额外的空值位图开销并影响某些函数的可用性，因此一旦你确认某列的 `variantType()` 全是 `Point`，用 `::Point` 剥掉 `Nullable` 能在后续运算里省掉一层判空。同理，往 `Geometry` 列里写值可以直接给原语形态（元组、元组数组、环数组），不需要先显式转型。

看个例子。下面这张表有一个 `Geometry` 列：

```sql
CREATE TABLE geo (
    id UInt32,
    geom Geometry
)
ORDER BY id;
```

我们可以用它们的底层原语表示往表里摄各种地理值——点的元组、线串的元组数组、多边形的环数组：

```sql
-- 一个 Point
INSERT INTO geo VALUES (1, (51.5, -0.12));

-- 一个 LineString
INSERT INTO geo VALUES (3, [(0,0),(1,1),(2,0)]);

-- 一个 Polygon
INSERT INTO geo VALUES (2, [[(0,0),(1,0),(1,1),(0,1),(0,0)]]);
```

因为 `Geometry` 是 [`Variant`](https://clickhouse.com/docs/sql-reference/data-types/variant)，你可以在查询时检查并抽取底层类型。[`variantType`](https://clickhouse.com/docs/sql-reference/data-types/variant) 返回每一行的具体类型，点号访问（例如 `geom.Polygon`、`geom.LineString`）把值按该子类型取出——如果该行存的是别的类型，则返回空值：

```sql
SELECT geom, toTypeName(geom), variantType(geom),
       geom.Polygon, geom.LineString, geom.Point
FROM geo;
```

```shell
Row 1:
──────
geom:              [[(0,0),(1,0),(1,1),(0,1),(0,0)]]
toTypeName(geom):  Geometry
variantType(geom): Polygon
geom.Polygon:      [[(0,0),(1,0),(1,1),(0,1),(0,0)]]
geom.LineString:   []
geom.Point:        ᴺᵁᴸᴸ

Row 2:
──────
geom:              (51.5,-0.12)
toTypeName(geom):  Geometry
variantType(geom): Point
geom.Polygon:      []
geom.LineString:   []
geom.Point:        (51.5,-0.12)

Row 3:
──────
geom:              [(0,0),(1,1),(2,0)]
toTypeName(geom):  Geometry
variantType(geom): LineString
geom.Polygon:      []
geom.LineString:   [(0,0),(1,1),(2,0)]
geom.Point:        ᴺᵁᴸᴸ
```

## 通过 WKT 摄取地理数据 {#ingesting-geospatial-data-via-wkt}

[WKT（Well-Known Text）](https://en.wikipedia.org/wiki/Well-known_text_representation_of_geometry)是几何的标准文本格式，PostGIS、[QGIS](https://qgis.org) 以及大多数 GIS 工具都用它。
我们可以用 [`readWKT`](https://clickhouse.com/docs/sql-reference/functions/geo/geometry) 函数把 WKT 字符串解析成 `Geometry` 值：

```sql
SELECT readWKT('POINT(0.1 51.5)') AS geom, toTypeName(geom)
UNION ALL
SELECT readWKT('POLYGON((0 0,1 0,1 1,0 1,0 0))') AS geom, toTypeName(geom)
UNION ALL
SELECT readWKT('MULTIPOLYGON(((0 0,1 0,1 1,0 1,0 0)))') AS geom, toTypeName(geom);
```

```shell
┌─geom────────────────────────────────┬─toTypeName(geom)─┐
│ (0.1,51.5)                          │ Geometry         │
│ [[[(0,0),(1,0),(1,1),(0,1),(0,0)]]] │ Geometry         │
│ [[(0,0),(1,0),(1,1),(0,1),(0,0)]]   │ Geometry         │
└─────────────────────────────────────┴──────────────────┘
```

除了 `readWKT`，还有一批返回具体子类型的专用函数：

```sql
SELECT readWKTPoint('POINT(0.1 51.5)') AS geom, toTypeName(geom)
UNION ALL
SELECT readWKTPolygon('POLYGON((0 0,1 0,1 1,0 1,0 0))') AS geom, toTypeName(geom)
UNION ALL
SELECT readWKTLineString('LINESTRING(0 0,1 1,2 0)') AS geom, toTypeName(geom)
UNION ALL
SELECT readWKTMultiPolygon('MULTIPOLYGON(((0 0,1 0,1 1,0 1,0 0)))') AS geom,
       toTypeName(geom)
UNION ALL
SELECT readWKTMultiLineString('MULTILINESTRING((0 0,1 1),(2 0,3 1))') AS geom,
    toTypeName(geom);
```

```shell
┌─geom────────────────────────────────┬─toTypeName(geom)─┐
│ (0.1,51.5)                          │ Point            │
│ [[(0,0),(1,0),(1,1),(0,1),(0,0)]]   │ Polygon          │
│ [(0,0),(1,1),(2,0)]                 │ LineString       │
│ [[[(0,0),(1,0),(1,1),(0,1),(0,0)]]] │ MultiPolygon     │
│ [[(0,0),(1,1)],[(2,0),(3,1)]]       │ MultiLineString  │
└─────────────────────────────────────┴──────────────────┘
```

如果想从具体子类型转到 `Geometry`，用 `::Geometry` 转型即可：

```sql
SELECT readWKTPoint('POINT(0.1 51.5)') AS subtype, toTypeName(subtype),
       subtype::Geometry AS geom, toTypeName(geom)
UNION ALL
SELECT readWKTPolygon('POLYGON((0 0,1 0,1 1,0 1,0 0))') AS subtype, toTypeName(subtype),
       subtype::Geometry AS geom, toTypeName(geom)
UNION ALL
SELECT readWKTLineString('LINESTRING(0 0,1 1,2 0)') AS subtype, toTypeName(subtype),
       subtype::Geometry AS geom, toTypeName(geom)
FORMAT Vertical;
```

```shell
Row 1:
──────
subtype:             (0.1,51.5)
toTypeName(subtype): Point
geom:                (0.1,51.5)
toTypeName(geom):    Geometry

Row 2:
──────
subtype:             [[(0,0),(1,0),(1,1),(0,1),(0,0)]]
toTypeName(subtype): Polygon
geom:                [[(0,0),(1,0),(1,1),(0,1),(0,0)]]
toTypeName(geom):    Geometry

Row 3:
──────
subtype:             [(0,0),(1,1),(2,0)]
toTypeName(subtype): LineString
geom:                [(0,0),(1,1),(2,0)]
toTypeName(geom):    Geometry
```

## 通过 WKB 摄取地理数据 {#ingesting-geospatial-data-via-wkb}

[WKB（Well-Known Binary）](https://en.wikipedia.org/wiki/Well-known_text_representation_of_geometry#Well-known_binary)是 WKT 的二进制对应物。你会在这几种场合遇到它：从 PostGIS 拉数据时（`ST_AsBinary` 或 `ST_AsEWKB` 给你的就是原始字节）、读取 [GeoParquet](https://geoparquet.org) 文件时（GeoParquet 把几何以 WKB 存在一个二进制列里，已经成为 [Overture Maps](https://overturemaps.org)、[Natural Earth](https://www.naturalearthdata.com) 这类大型地理数据集的标准交换格式），或者任何使用 [OGR/GDAL](https://gdal.org) 的 GIS 管道。

我们可以用 `readWKB` 函数把 WKB 字节解析成 `Geometry` 值：

```sql
SELECT readWKB(wkb_bytes);
SELECT readWKBPolygon(wkb_bytes);
```

在即将发布的 26.3 版本中，ClickHouse 将能够直接解析 GeoParquet 文件，包括几何类型混合的列（例如同一列里既有 `Polygon` 又有 `MultiPolygon`）：

```sql
SELECT
    left(toString(geometry), 50),
    toTypeName(geometry),
    variantType(geometry) AS variant_type
FROM url('https://github.com/opengeospatial/geoparquet/raw/main/examples/example.parquet')
SETTINGS max_http_get_redirects = 10;
```

```shell
Row 1:
──────
left(toString(geometry), 50): [[[(180,-16.067132663642447),(180,-16.555216566639
toTypeName(geometry):         Geometry
variant_type:                 MultiPolygon

Row 2:
──────
left(toString(geometry), 50): [[(33.90371119710453,-0.9500000000000001),(34.0726
toTypeName(geometry):         Geometry
variant_type:                 Polygon

Row 3:
──────
left(toString(geometry), 50): [[(-8.665589565454809,27.656425889592356),(-8.6651
toTypeName(geometry):         Geometry
variant_type:                 Polygon

Row 4:
──────
left(toString(geometry), 50): [[[(-122.84000000000003,49.000000000000114),(-122.
toTypeName(geometry):         Geometry
variant_type:                 MultiPolygon

Row 5:
──────
left(toString(geometry), 50): [[[(-122.84000000000003,49.000000000000114),(-120,
toTypeName(geometry):         Geometry
variant_type:                 MultiPolygon
```

在 26.3 之前的版本上，几何类型混合的列会报错：`ClickHouse does not support multiple geo types in one column`。变通做法是关掉 GeoParquet 解析器，显式使用 `readWKB`：

```sql
SELECT readWKB(geometry) AS geom
FROM url(
    'https://github.com/opengeospatial/geoparquet/raw/main/examples/example.parquet',
    Parquet,
    'geometry String'
)
SETTINGS max_http_get_redirects = 10,
         input_format_parquet_allow_geoparquet_parser = 0;
```

## 坐标顺序问题 {#the-coordinate-order-problem}

ClickHouse 的几何函数期望 **(longitude, latitude)**——x 在前、y 在后——这遵循数学惯例与 WKT/WKB 标准。而很多数据源，尤其是 GPS 轨迹、[OpenStreetMap](https://www.openstreetmap.org) 导出以及各类 API，给你的却是 (latitude, longitude)。如果你的点本该在陆地上却出现在海里，原因就在这里。

用 `flipCoordinates` 把它们交换过来：

```sql
SELECT flipCoordinates(readWKT('POINT(51.5 -0.12)'));
```

```shell
┌─flipCoordina⋯5 -0.12)'))─┐
│ (-0.12,51.5)             │
└──────────────────────────┘
```

`flipCoordinates` 对所有几何类型都有效，包括 `Geometry`。

## 把地理数据导出为 WKT {#exporting-geospatial-data-as-wkt}

`wkt()` 把任意几何值转回 WKT 字符串——是 `readWKT` 的逆操作。它既接受 `Geometry`，也接受具体子类型：

```sql
SELECT wkt(geom)
FROM geo;
```

```shell
┌─wkt(geom)──────────────────────────────┐
│ POINT(51.5 -0.12)                      │
│ MULTILINESTRING((0 0,1 0,1 1,0 1,0 0)) │
│ LINESTRING(0 0,1 1,2 0)                │
└────────────────────────────────────────┘
```

## 把地理数据导出为 WKB {#exporting-geospatial-data-as-wkb}

`wkb()` 是 `readWKB` 的逆操作——它把任意几何值转成 WKB 二进制表示。原始输出不是人类可读的：

```sql
SELECT wkb(geom)
FROM geo;
```

```shell
Row 1:
──────
wkb(geom): �I@���Q���

Row 2:
──────
wkb(geom): �?�?�?�?

Row 3:
──────
wkb(geom): �?�?@
...
```

我们可以用 `hex()` 包一层，拿到可打印的表示：

```sql
SELECT hex(wkb(geom))
FROM geo;
```

```shell
Row 1:
──────
hex(wkb(geom)): 01050000000100000001020000000500000000000000000000000000000000000000000000000000F03F0000000000000000000000000000F03F000000000000F03F0000000000000000000000000000F03F00000000000000000000000000000000

Row 2:
──────
hex(wkb(geom)): 01010000000000000000C04940B81E85EB51B8BEBF

Row 3:
──────
hex(wkb(geom)): 01020000000300000000000000000000000000000000000000000000000000F03F000000000000F03F00000000000000400000000000000000
```

实际用途是导出到 GeoParquet 文件。把 WKB 列命名为 `geometry` 并设置 `output_format_parquet_geometadata = 1`，就会写出让文件成为合法 GeoParquet 的几何列元数据：

```sql
SELECT id, wkb(geom) AS geometry
FROM geo
INTO OUTFILE 'geo_export.parquet'
FORMAT Parquet
SETTINGS output_format_parquet_geometadata = 1;
```

任何能读 GeoParquet 的工具（QGIS、GeoPandas、ClickHouse 等）现在都可以直接消费这个文件。

## 空间运算 {#spatial-operations}

ClickHouse 还有一批用于空间运算的函数。

### 距离 {#distance}

ClickHouse 有两个做点到点距离的函数：`greatCircleDistance` 与 `geoDistance`。两者都接收以度为单位的 (lon1, lat1, lon2, lat2)，返回米：

`greatCircleDistance` 使用 Haversine 公式（球形地球）。下面这条查询算出伦敦到巴黎的距离，约 342 公里：

```sql
SELECT greatCircleDistance(-0.12, 51.5, 2.35, 48.86);
```

```shell
┌─greatCircleD⋯.35, 48.86)─┐
│        342211.3799805301 │
└──────────────────────────┘
```

如果你有 `Point` 列，用 `.1`（经度）和 `.2`（纬度）把坐标取出来：

```sql
WITH
    (-0.12, 51.5)::Point AS london,
    (2.35, 48.86)::Point AS paris
SELECT greatCircleDistance(london.1, london.2, paris.1, paris.2);
```

这条查询会返回和上一条相同的输出。

我们也可以使用 `geoDistance`，它使用 WGS-84 椭球。这个函数更精确，但可能略慢一些：

```sql
SELECT geoDistance(-0.12, 51.5, 2.35, 48.86);
```

```shell
┌─geoDistance(⋯.35, 48.86)─┐
│       342580.40445145103 │
└──────────────────────────┘
```

对大多数场景来说两者差异很小。`geoDistance` 在两极附近更准确。

### 面积与周长 {#area-and-perimeter}

计算面积与周长时，ClickHouse 有四个函数，覆盖两套坐标系：

| 函数 | 坐标系 | 单位 |
|---|---|---|
| `areaCartesian(geom)` | 平面/2D | 坐标单位的平方 |
| `perimeterCartesian(geom)` | 平面/2D | 坐标单位 |
| `areaSpherical(geom)` | 球面 | 球面度（单位球） |
| `perimeterSpherical(geom)` | 球面 | 弧度（单位球） |

`areaSpherical` 与 `perimeterSpherical` 在半径为 1 的单位球上运算，分别返回球面度和弧度。它们不返回平方米或米。要拿到物理单位，你得自己乘以地球半径：

```sql
WITH readWKTPolygon(
    'POLYGON((-0.1 51.5, 0.0 51.5, 0.0 51.6, -0.1 51.6, -0.1 51.5))'
) AS geom
SELECT
    abs(areaSpherical(geom)) * pow(6371007.18, 2) AS area_m2,
    abs(areaSpherical(geom)) * pow(6371007.18, 2) / 1e6 AS area_km2,
    perimeterSpherical(geom) * 6371007.18 AS perimeter_m;
```

```shell
┌──────────area_m2─┬──────────area_km2─┬───────perimeter_m─┐
│ 76885325.3526875 │ 76.88532535268749 │ 36067.92002218744 │
└──────────────────┴───────────────────┴───────────────────┘
```

这里必须加 `abs()`，因为面积的符号取决于多边形顶点的环绕方向（顺时针还是逆时针）。来自大多数外部数据源的值会是负数。

### 点在多边形内 {#point-in-polygon}

接下来看看某个点是否落在多边形内，用 `pointInPolygon` 函数。
伦敦塔（Tower of London）以位于伦敦城（City of London）范围内而闻名，我们来验证一下：

```sql
WITH
    (-0.0759, 51.5081)::Point AS towerOfLondon,
    [(-0.1, 51.5), (0.0, 51.5), (0.0, 51.6), (-0.1, 51.6), (-0.1, 51.5)] AS centralLondon
SELECT pointInPolygon(towerOfLondon, centralLondon);
```

```shell
┌─pointInPolyg⋯tralLondon)─┐
│                        1 │
└──────────────────────────┘
```

`pointInPolygon` 优化得很好，并且能正确处理非凸多边形。对单个多边形这没问题，但如果你需要把点与一张存有大量边界多边形的大表匹配——比如给几百万个 GPS 坐标补上所属行政区或街区——那用 polygon dictionary 是更好的办法。

### 多边形字典 {#polygon-dictionaries}

[polygon dictionary](https://clickhouse.com/docs/en/sql-reference/dictionaries) 是一种由空间索引支撑的专用 ClickHouse 字典。它不是对多边形表逐行调用 `pointInPolygon`（一次全表扫描），而是让 `dictGet` 用索引解析出点落在哪个多边形里——从而让针对大量边界的点在多边形内查找变得很快。

（视频：https://www.youtube.com/watch?v=FyRsriQp46E）

为了演示，我们给 NYC 出租车的上车点补上每趟行程起始的行政区。首先需要一张存行政区边界的源表。[NYC Open Data 行政区边界](https://gist.githubusercontent.com/ix4/6f44e559b29a72c4c5d130ac13aad317/raw/a7a3a37f2fe054ebc18871b34b023d312668f035/nyc.geojson)以 [GeoJSON](https://geojson.org/) 提供，所以我们可以直接用 `url()` 查询它：

```sql
WITH arrayJoin(json.features::Array(JSON)) AS feature,
     JSONExtract(assumeNotNull(
        toJSONString(feature.geometry.coordinates)), 'MultiPolygon') AS polygon
SELECT
    feature.properties.boro_name AS name,
    left(wkt(polygon), 50)
FROM url('https://gist.githubusercontent.com/ix4/6f44e559b29a72c4c5d130ac13aad317/raw/a7a3a37f2fe054ebc18871b34b023d312668f035/nyc.geojson', JSONAsObject)
SETTINGS max_http_get_redirects = 10;
```

```shell
┌─name──────────┬─left(wkt(polygon), 50)─────────────────────────────┐
│ Bronx         │ MULTIPOLYGON(((-73.8968 40.7958,-73.898 40.7956,-7 │
│ Staten Island │ MULTIPOLYGON(((-74.0531 40.5777,-74.0549 40.5778,- │
│ Queens        │ MULTIPOLYGON(((-73.8367 40.5949,-73.833 40.5927,-7 │
│ Manhattan     │ MULTIPOLYGON(((-74.005 40.6876,-74.0056 40.6868,-7 │
│ Brooklyn      │ MULTIPOLYGON(((-73.8671 40.5821,-73.869 40.5817,-7 │
└───────────────┴────────────────────────────────────────────────────┘
```

看起来不错！接下来建一张表：

```sql
CREATE TABLE nyc_boroughs (
    name    String,
    polygon MultiPolygon
)
ORDER BY name;
```

然后把这些行政区多边形摄进去：

```sql
INSERT INTO nyc_boroughs
WITH arrayJoin(json.features::Array(JSON)) AS feature,
     JSONExtract(assumeNotNull(
        toJSONString(feature.geometry.coordinates)), 'MultiPolygon') AS polygon
SELECT feature.properties.boro_name AS name, polygon
FROM url('https://gist.githubusercontent.com/ix4/6f44e559b29a72c4c5d130ac13aad317/raw/a7a3a37f2fe054ebc18871b34b023d312668f035/nyc.geojson', JSONAsObject)
SETTINGS max_http_get_redirects = 10;
```

现在用这张表创建 polygon dictionary。`POLYGON` 布局负责构建空间索引；`STORE_POLYGON_KEY_COLUMN 1` 让多边形几何本身与属性一起保留，可被访问：

```sql
CREATE DICTIONARY nyc_borough_dict (
    name    String,
    polygon MultiPolygon
)
PRIMARY KEY polygon
SOURCE(CLICKHOUSE(TABLE 'nyc_boroughs'))
LAYOUT(POLYGON(STORE_POLYGON_KEY_COLUMN 1))
LIFETIME(MIN 0 MAX 0);
```

字典就位后，`dictGet` 用一次索引查找就能解析出任意点所属的行政区：

```sql
SELECT
    dictGet('nyc_borough_dict', 'name', (pickup_longitude, pickup_latitude)) AS borough,
    pickup_longitude,
    pickup_latitude
FROM trips_small
LIMIT 5;
```

```shell
┌─borough───┬───pickup_longitude─┬───pickup_latitude─┐
│ Manhattan │ -73.97540283203125 │ 40.75189971923828 │
│ Manhattan │ -73.98404693603516 │ 40.73202133178711 │
│ Manhattan │ -73.97335052490234 │ 40.76108932495117 │
│ Manhattan │  -73.9787368774414 │ 40.78765869140625 │
│ Manhattan │  -74.0101089477539 │ 40.72054672241211 │
└───────────┴────────────────────┴───────────────────┘
```

现在我们可以按行政区对全部 1000 万趟行程做聚合了——如果没有字典，这需要对多边形表做一次完整的 `pointInPolygon` 扫描：

```sql
SELECT
    dictGet('nyc_borough_dict', 'name', (pickup_longitude, pickup_latitude)) AS borough,
    count() AS trips,
    round(avg(fare_amount), 2) AS avg_fare
FROM trips_small
WHERE pickup_longitude IS NOT NULL
GROUP BY borough
ORDER BY trips DESC;
```

```shell
┌─borough───────┬───trips─┬─avg_fare─┐
│ Manhattan     │ 9044239 │     11.6 │
│ Queens        │  625563 │    34.26 │
│ Brooklyn      │  174932 │    13.95 │
│               │  148193 │    16.39 │
│ Bronx         │    7768 │     14.4 │
│ Staten Island │     145 │    29.58 │
└───────────────┴─────────┴──────────┘
```

那行空的 borough 值得深究——当没有多边形匹配时，`dictGet` 返回空字符串。我们可以看看这些未匹配的行程在地理上都在哪儿：

```sql
SELECT
    round(pickup_longitude, 2) AS lon,
    round(pickup_latitude, 2) AS lat,
    count() AS trips
FROM trips_small
WHERE pickup_longitude IS NOT NULL
  AND dictGet('nyc_borough_dict', 'name', (pickup_longitude, pickup_latitude)) = ''
GROUP BY lon, lat
ORDER BY trips DESC
LIMIT 10;
```

```shell
┌────lon─┬───lat─┬──trips─┐
│      0 │     0 │ 136783 │
│ -73.95 │ 40.77 │    712 │
│ -73.96 │ 40.76 │    640 │
│ -73.95 │ 40.76 │    593 │
│ -74.18 │ 40.69 │    450 │
│ -74.01 │  40.7 │    362 │
│ -74.01 │ 40.75 │    282 │
│    -74 │ 40.77 │    264 │
│ -74.04 │ 40.73 │    264 │
│ -74.18 │  40.7 │    206 │
└────────┴───────┴────────┘
```

最主要的簇在 (0, 0)。我们可以确认到底有多少行程是真的坐标有问题，多少只是「看着合理但在 NYC 之外」：

```sql
SELECT
    countIf(pickup_longitude = 0 OR pickup_latitude = 0) AS zero_coords,
    countIf(pickup_longitude NOT BETWEEN -75 AND -72) AS bad_lon,
    countIf(pickup_latitude NOT BETWEEN 39 AND 42) AS bad_lat
FROM trips_small
WHERE dictGet('nyc_borough_dict', 'name', (pickup_longitude, pickup_latitude)) = '';
```

```shell
┌─zero_coords─┬─bad_lon─┬─bad_lat─┐
│      136783 │  136954 │  136943 │
└─────────────┴─────────┴─────────┘
```

在 148,193 趟未匹配行程中，有 136,783 趟坐标正好是 (0, 0)——也就是缺失的 GPS 数据被存成零而不是 `NULL`。

剩下的约 11,000 趟坐标看着合理，只是落在行政区边界之外，主要是新泽西的上车点（坐标聚集在 Newark/Bayonne 一带）。这些可以通过扩充字典来覆盖——比如从美国人口普查局的 TIGER/Line 文件里引入新泽西的郡界。

无论如何，零坐标的行程是无法挽回的脏数据。这是 `dictGet` 自然暴露出来的数据质量问题：那些零坐标返回不匹配，而不是像 H3 表里用 `ifNull(pickup_longitude, 0)` 变通时那样，被静默分到一个合法单元格里。

### 多边形集合运算 {#polygon-set-operations}

ClickHouse 有一组多边形运算函数，用于计算交集、并集、差集与凸包。所有函数都有 `Cartesian` 与 `Spherical` 两个版本——投影坐标用 `Cartesian`，经纬度用 `Spherical`。

我们用两个重叠的正方形来演示：一个位于原点的 2×2 正方形，和另一个向右平移一个单位的 2×2 正方形：

```sql
WITH
    [[(0,0),(2,0),(2,2),(0,2),(0,0)]]::Polygon AS poly1,
    [[(1,0),(3,0),(3,2),(1,2),(1,0)]]::Polygon AS poly2
SELECT
    polygonsIntersectCartesian(poly1, poly2) AS intersects,
    wkt(polygonsUnionCartesian(poly1, poly2)) AS union_wkt,
    wkt(polygonsIntersectionCartesian(poly1, poly2)) AS intersection_wkt,
    wkt(polygonsSymDifferenceCartesian(poly1, poly2)) AS sym_diff_wkt,
    polygonsWithinCartesian(poly1, poly2) AS poly1_within_poly2
FORMAT Vertical;
```

```shell
Row 1:
──────
intersects:         1
union_wkt:          MULTIPOLYGON(((3 2,3 0,1 0,0 0,0 2,3 2)))
intersection_wkt:   MULTIPOLYGON(((1 2,2 2,2 0,1 0,1 2)))
sym_diff_wkt:       MULTIPOLYGON(((1 2,1 0,0 0,0 2,1 2)),((2 2,3 2,3 0,2 0,2 2)))
poly1_within_poly2: 0
```

交集是两个正方形重叠的那条 1×2 竖条（x 从 1 到 2）。对称差是两个互不重叠的部分。两个多边形谁也没有完全包含对方，所以 `polygonsWithinCartesian` 返回 0。

`polygonConvexHullCartesian` 返回包含所有顶点的最小凸多边形：

```sql
WITH [[(0,0),(2,0),(1,2),(0,0)]]::Polygon AS concave_poly
SELECT wkt(polygonConvexHullCartesian(concave_poly));
```

```shell
┌─wkt(polygonCo⋯ncave_poly))─┐
│ POLYGON((0 0,1 2,2 0,0 0)) │
└────────────────────────────┘
```

## 基于网格的空间分析 {#grid-based-spatial-analytics}

这可以说是 ClickHouse 在地理空间上最强的地方。它不追求精确的几何运算，而是把空间离散成网格再聚合——这与 ClickHouse 的列式聚合模型完美契合。

ClickHouse 支持三套网格系统：Geohash、S2 和 H3。我们逐个来看。

### Geohash {#geohash}

Geohash 是一种地理编码系统，把一对纬度/经度编码成一个短的 base-32 字符串。例如坐标 `(40.7128, -74.0060)`——纽约市——在精度 7 下编码为 `dr5regw`。字符串越长，单元格越小、越精确。

下图展示了旧金山一带的 geohash 网格。每个单元格由一个短字符串标识，可以通过追加更多字符递归细分：

![Geohash rectangular grid cells around San Francisco](https://clickhouse.com/uploads/2026_02_26_10_34_02_ab51e8c492.png)

ClickHouse 有[三个 geohash 函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/geohash)。我们可以用 `geohashEncode` 按给定精度（1–12）编码一个点：

```sql
SELECT geohashEncode(-0.12, 51.5, 6);
```

```shell
┌─geohashEncode(-0.12, 51.5, 6)─┐
│ gcpuvr                        │
└───────────────────────────────┘
```

然后可以用 `geoHashDecode` 函数解码回该单元格中心点的 (longitude, latitude)：

```sql
SELECT geohashDecode('gcpuvr');
```

```shell
┌─geohashDecode('gcpuvr')──────────┐
│ {                               ↴│
│↳  "longitude": -0.1153564453125,↴│
│↳  "latitude": 51.50115966796875 ↴│
│↳}                                │
└──────────────────────────────────┘
```

我们还可以用 `geohashesInBox` 函数，找出给定精度下某个包围盒内的所有 geohash 单元格：

```sql
SELECT geohashesInBox(-0.5, 51.3, 0.3, 51.7, 4);
```

```shell
Row 1:
──────
geohashesInB⋯3, 51.7, 4): ['gcpe','gcps','gcpt','gcpw','gcpg','gcpu','gcpv','gcpy','u105','u10h','u10j','u10n']
```

Geohash 单元格是矩形，不等面积，而且同一层级的单元格大小随纬度变化。它简单、支持面广，但如果你关心的是等面积分箱聚合，它并不理想。

### H3 {#h3}

[H3](https://h3geo.org/) 是 Uber 的六边形层次索引系统。六边形无缝隙地铺满平面，在给定分辨率下近似等面积，层次结构也很干净——在下一个更细的分辨率上，每个单元格恰好有 7 个子单元格（有少量五边形例外）。

下图来自 [H3 文档](https://h3geo.org/docs/highlights/indexing)，展示索引系统应用在旧金山一部分区域上的效果：

![H3 parent-child cell indexing applied to part of San Francisco](https://clickhouse.com/uploads/Parent_Child_Indexing_df09b3ab4c.png)

ClickHouse 有 [40+ 个 H3 函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3)。我们可以用 `geoToH3` 把点按给定分辨率编码成 H3 索引。注意与大多数 ClickHouse 地理函数不同，`geoToH3` 接收的是 **(latitude, longitude)** 顺序——与 H3 自己的约定一致：

```sql
SELECT geoToH3(51.5, -0.12, 9);
```

```shell
┌─geoToH3(51.5, -0.12, 9)─┐
│      617438095026421759 │
└─────────────────────────┘
```

然后可以用 `h3ToGeo` 解码回单元格中心点：

```sql
SELECT h3ToGeo(617438095026421759);
```

```shell
┌─h3ToGeo(617438095026421759)────────┐
│ {                                 ↴│
│↳  "latitude": 51.50008600604051,  ↴│
│↳  "longitude": -0.1214503427323559↴│
│↳}                                  │
└────────────────────────────────────┘
```

我们可以用 `h3kRing` 找到 k-ring——即单元格本身以及 k 步以内的所有单元格：

```sql
SELECT h3kRing(617438095026421759, 2);
```

```shell
Row 1:
──────
h3kRing(6174⋯6421759, 2): [617438095026421759,617438095026159615,617438095025111039,617438095025373183,617438095021441023,617438095022489599,617438095522922495,617438095522660351,617439388697624575,617438095026683903,617438095025635327,617438095025897471,617438095014100991,617438095013576703,617438095021703167,617438095020916735,617438095021965311,617438095522398207,617438095522136063]
```

我们可以用 `h3ToParent` 找到更粗分辨率上的父单元格：

```sql
SELECT h3ToParent(617438095026421759, 6);
```

```shell
┌─h3ToParent(6⋯6421759, 6)─┐
│       603927296197263359 │
└──────────────────────────┘
```

我们可以用 `h3CellAreaM2` 得到单元格面积（平方米）：

```sql
SELECT h3CellAreaM2(617438095026421759);
```

```shell
┌─h3CellAreaM2⋯5026421759)─┐
│         94179.9099582598 │
└──────────────────────────┘
```

我们可以用 `h3Distance` 得到两个单元格之间的网格距离：

```sql
SELECT h3Distance(geoToH3(51.5, -0.12, 9), geoToH3(51.51, -0.11, 9));
```

```shell
┌─h3Distance(g⋯ -0.11, 9))─┐
│                        6 │
└──────────────────────────┘
```

H3 非常适合按地理聚合观测、计算覆盖范围、构建六边形热力图。ClickHouse 覆盖了完整的 H3 API。这里没有把它们全讲一遍——其他有用的还有 `h3PolygonToCells`（覆盖某个多边形的所有单元格）、`h3ToChildren`（`h3ToParent` 的逆操作）、`h3ToGeoBoundary`（单元格的多边形边界，可视化时很有用）以及 `h3IsValid`（校验单元格 ID）。

### S2 {#s2}

[S2](https://s2geometry.io/) 是 Google 的球面几何库。它先把立方体的六个面投影到单位球上，得到六个顶层单元格。之后每个单元格递归细分成四个子单元格，形成层级越来越细的四边形单元格。

下图来自 [S2 文档](https://s2geometry.io/devguide/s2cell_hierarchy)，展示了六个面单元格中的两个，其中一个已被细分若干次：

![Two S2 face cells, one subdivided several times to show the cell hierarchy](https://clickhouse.com/uploads/S2_Cells_Hierarchy_29a58ffc32.png)

S2 被用在 Google Maps 和 BigQuery 里。

ClickHouse 有 [10+ 个 S2 函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/s2)。我们可以用 `geoToS2` 把点编码成 S2 单元格 ID：

```sql
SELECT geoToS2(-0.12, 51.5);
```

```shell
┌─geoToS2(-0.12, 51.5)─┐
│  5221366071371671575 │
└──────────────────────┘
```

我们可以用 `s2ToGeo` 解码回单元格中心点的 (longitude, latitude)：

```sql
SELECT s2ToGeo(5221366071371671575);
```

```shell
┌─s2ToGeo(5221366071371671575)──────────────┐
│ (-0.11999997687890043,51.499999963181374) │
└───────────────────────────────────────────┘
```

我们可以用 `s2GetNeighbors` 找到相邻单元格：

```sql
SELECT s2GetNeighbors(5221366071371671575);
```

```shell
Row 1:
──────
s2GetNeighbo⋯1371671575): [5221366071371671613,5221366071371671577,5221366071371671569,5221366071371671573]
```

我们可以用 `s2CellsIntersect` 检查两个单元格是否共享任何面积：

```sql
SELECT s2CellsIntersect(5221366071371671575, 5221366071371671613);
```

```shell
┌─s2CellsInter⋯1371671613)─┐
│                        0 │
└──────────────────────────┘
```

相邻单元格共享一条边而非面积，所以 `s2CellsIntersect` 返回 0。

对大多数场景来说，H3 是更好的选择。要用 S2 的主要理由是你的数据来自 BigQuery、或者需要与它互操作——BigQuery 原生通过 `S2_CELLIDFROMPOINT` 和 `S2_COVERINGCELLIDS` 使用 S2。

### 该用哪套网格系统？ {#which-grid-system-to-use}

| | Geohash | H3 | S2 |
|---|---|---|---|
| 单元格形状 | 矩形 | 六边形 | 正方形（投影后） |
| 等面积？ | 否 | 近似 | 近似 |
| 层次结构 | 干净 | 干净（×7） | 干净（×4） |
| ClickHouse 支持 | [3 个函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/geohash) | [40+ 个函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/h3) | [10+ 个函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/s2) |
| 生态 | 支持面非常广 | 支持面广 | Google 生态 |

对新项目来说，H3 通常是正确的选择。当你需要和已经在用 geohash 的系统互操作时，geohash 是好选择。如果你在处理 BigQuery 或 Google Maps 的数据，那就用 S2。

## 可视化几何 {#visualizing-geometry}

`svg()` 把几何转成 SVG 元素片段——`Point` 变成 `<circle>`，`Polygon` 变成 `<path>`，`LineString` 变成 `<polygon>`。这里我们对一个简化的伦敦边界多边形和伦敦塔的点调用它：

```sql
SELECT 'london' AS name, svg(readWKT('POLYGON((-0.51 51.63,-0.10 51.69,0.26 51.65,0.33 51.52,0.25 51.30,-0.06 51.28,-0.33 51.32,-0.51 51.45,-0.51 51.63))')) AS fragment
UNION ALL
SELECT 'tower_of_london' AS name, svg((-0.0759, 51.5081)) AS fragment;
```

```shell
Row 1:
──────
name:     london
fragment: <g fill-rule="evenodd"><path d="M -0.51,51.63 L -0.1,51.69 L 0.26,51.65 L 0.33,51.52 L 0.25,51.3 L -0.06,51.28 L -0.33,51.32 L -0.51,51.45 L -0.51,51.63 z " style=""/></g>

Row 2:
──────
name:     tower_of_london
fragment: <circle cx="-0.0759" cy="51.5081" r="5" style=""/>
```

要构建一个可查看的 SVG，我们可以把这些片段包进一个 `<svg>` 标签，并用 `viewBox` 覆盖我们的坐标范围。有两件事要处理：

1. SVG 的 Y 轴指向下方，而纬度向北递增。这可以用 `scale(1,-1)` 变换修正。
2. `svg()` 对圆使用硬编码的 `r="5"`，相对地理视口来说大得离谱。这可以用 `replaceOne` 函数修正。

最终得到的查询如下，它还把点染成深色以便看清：

```sql
WITH
    readWKT('POLYGON((-0.51 51.63,-0.10 51.69,0.26 51.65,0.33 51.52,0.25 51.30,-0.06 51.28,-0.33 51.32,-0.51 51.45,-0.51 51.63))') AS london,
    (-0.0759, 51.5081) AS tower_of_london,
    replaceOne(svg(london), 'style=""', 'style="fill:#FAFF69;stroke:#1A1A2E;stroke-width:0.005"') AS london_svg,
    replaceOne(replaceOne(svg(tower_of_london), 'r="5"', 'r="0.02"'), 'style=""', 'style="fill:#161517;"') AS tower_svg
SELECT concat(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.55 51.24 0.92 0.49" width="600" height="300">',
    '<g transform="scale(1,-1) translate(0,-102.97)">',
    london_svg,
    tower_svg,
    '</g></svg>');
```

这条查询的输出如下：

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.55 51.24 0.92 0.49" width="600" height="300"><g transform="scale(1,-1) translate(0,-102.97)"><g fill-rule="evenodd"><path d="M -0.51,51.63 L -0.1,51.69 L 0.26,51.65 L 0.33,51.52 L 0.25,51.3 L -0.06,51.28 L -0.33,51.32 L -0.51,51.45 L -0.51,51.63 z " style="fill:#FAFF69;stroke:#1A1A2E;stroke-width:0.005"/></g><circle cx="-0.0759" cy="51.5081" r="0.02" style="fill:#161517;"/></g></svg>
```

如果我们想生成一个 SVG 文件并在浏览器里打开，可以跑下面这条命令：

```shell
clickhouse --query "
  WITH
      readWKT('POLYGON((-0.51 51.63,-0.10 51.69,0.26 51.65,0.33 51.52,0.25 51.30,-0.06 51.28,-0.33 51.32,-0.51 51.45,-0.51 51.63))') AS
  london,
      (-0.0759, 51.5081) AS tower_of_london,
      replaceOne(svg(london), 'style=\"\"', 'style=\"fill:#FAFF69;stroke:#1A1A2E;stroke-width:0.005\"') AS london_svg,
      replaceOne(replaceOne(svg(tower_of_london), 'r=\"5\"', 'r=\"0.02\"'), 'style=\"\"', 'style=\"fill:#161517;\"') AS tower_svg
  SELECT concat(
      '<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"-0.55 51.24 0.92 0.49\" width=\"600\" height=\"300\">',
      '<g transform=\"scale(1,-1) translate(0,-102.97)\">',
      london_svg,
      tower_svg,
      '</g></svg>')" > output.svg && open output.svg
```

生成的 SVG 如下：

![London polygon with the Tower of London marked as a dark circle](https://clickhouse.com/uploads/output_a02db73401.svg)

## 实践中的空间分析：NYC 出租车 {#spatial-analytics-in-practice-nyc-taxis}

为了让概念落地，我们使用 [NYC 出租车示例数据集](https://clickhouse.com/docs/getting-started/example-datasets/nyc-taxi)，约有 1000 万趟行程，每趟都带上车与下车坐标。我们会构建一张带 H3 索引的表、生成六边形热力图、找出最繁忙的上车热点、跑一次半径查询——展示前面几节的概念在实践中如何串起来。

首先是基础表，按 `pickup_datetime` 排序，这也是它正常的排序键：

```sql
CREATE TABLE trips_small (
    trip_id             UInt32,
    pickup_datetime     DateTime,
    dropoff_datetime    DateTime,
    pickup_longitude    Nullable(Float64),
    pickup_latitude     Nullable(Float64),
    dropoff_longitude   Nullable(Float64),
    dropoff_latitude    Nullable(Float64),
    passenger_count     UInt8,
    trip_distance       Float32,
    fare_amount         Float32,
    extra               Float32,
    tip_amount          Float32,
    tolls_amount        Float32,
    total_amount        Float32,
    payment_type        Enum('CSH' = 1, 'CRE' = 2, 'NOC' = 3, 'DIS' = 4, 'UNK' = 5),
    pickup_ntaname      LowCardinality(String),
    dropoff_ntaname     LowCardinality(String)
) ENGINE = MergeTree
ORDER BY (pickup_datetime, dropoff_datetime);
```

插入数据：

```sql
INSERT INTO trips_small
SELECT * FROM s3(
    'https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/trips_{0..9}.gz',
    'TabSeparatedWithNames'
);
```

```shell
10000840 rows in set. Elapsed: 11.355 sec. Processed 10.00 million rows, 842.03 MB (880.76 thousand rows/s., 74.16 MB/s.)
Peak memory usage: 584.77 MiB.
```

我们可以用下面这条查询确认导入了多少行：

```sql
SELECT count()
FROM trips_small;
```

```shell
┌──count()─┐
│ 10000840 │ -- 10.00 million
└──────────┘
```

现在做 H3 版本。我们加上 `pickup_h3` 与 `dropoff_h3` 两个 `MATERIALIZED` 列——在摄取时由坐标自动计算——并把 `pickup_h3` 放在 `ORDER BY` 的第一位，让空间查询能用到主键索引。注意因为有 `Nullable` 坐标列，需要 `ifNull` 包一层：

```sql
CREATE TABLE trips_small_h3 (
    trip_id             UInt32,
    pickup_datetime     DateTime,
    dropoff_datetime    DateTime,
    pickup_longitude    Nullable(Float64),
    pickup_latitude     Nullable(Float64),
    dropoff_longitude   Nullable(Float64),
    dropoff_latitude    Nullable(Float64),
    passenger_count     UInt8,
    trip_distance       Float32,
    fare_amount         Float32,
    extra               Float32,
    tip_amount          Float32,
    tolls_amount        Float32,
    total_amount        Float32,
    payment_type        Enum('CSH' = 1, 'CRE' = 2, 'NOC' = 3, 'DIS' = 4, 'UNK' = 5),
    pickup_ntaname      LowCardinality(String),
    dropoff_ntaname     LowCardinality(String),
    pickup_h3           UInt64 MATERIALIZED geoToH3(ifNull(pickup_latitude, 0), ifNull(pickup_longitude, 0), 9),
    dropoff_h3          UInt64 MATERIALIZED geoToH3(ifNull(dropoff_latitude, 0), ifNull(dropoff_longitude, 0), 9)
) ENGINE = MergeTree
ORDER BY (pickup_h3, pickup_datetime);
```

我们把数据插进这张表，直接从 `trips_small` 加载而不是 S3，速度会快一些：

```sql
INSERT INTO trips_small_h3
SELECT *
FROM trips_small;
```

```shell
10000840 rows in set. Elapsed: 9.766 sec. Processed 10.00 million rows, 723.35 MB (1.02 million rows/s., 74.06 MB/s.)
Peak memory usage: 424.98 MiB.
```

我们可以把 `h3ToGeoBoundary` 与 `svg()` 结合起来，直接在 ClickHouse 里把 H3 网格可视化。`h3ToGeoBoundary` 返回单元格边界，是一个 **(latitude, longitude)** 顺序的 `Ring`，所以要用 `arrayMap` 交换坐标，再包成 `Polygon` 交给 `svg()`。另外我们还要翻转 y 轴，因为 SVG 的 y 向下增大而纬度向上增大。

在下面的查询里，我们构建一张出租车行程热力图，每个 H3 单元格按 `log(行程数)` 上色，并输出为 SVG 格式：

```sql
WITH cells AS (
    SELECT
        assumeNotNull(geoToH3(pickup_latitude, pickup_longitude, 9)) AS cell,
        count() AS trips
    FROM trips_small
    WHERE pickup_latitude BETWEEN 40.4 AND 40.95
      AND pickup_longitude BETWEEN -74.3 AND -73.7
    GROUP BY cell
    HAVING trips >= 10
),
max_trips AS (SELECT max(log(trips)) AS max_log FROM cells)
SELECT concat(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-74.05 40.58 0.32 0.35" width="650" height="1000" preserveAspectRatio="none">',
    '<rect x="-74.05" y="40.58" width="0.32" height="0.35" fill="#0a1628"/>',
    '<g transform="scale(1,-1) translate(0,-81.51)">',
    arrayStringConcat(groupArray(
        replaceAll(
            svg([arrayMap(p -> (p.2, p.1), h3ToGeoBoundary(cell))]::Polygon),
            'style=""',
            concat('style="fill:rgba(56,139,230,', toString(round(log(trips) / max_log, 3)), ');stroke:none"')
        )
    ), ''),
    '</g></svg>'
)
FROM cells, max_trips
FORMAT TSVRaw;
```

末尾的 `FORMAT TSVRaw` 输出的是不带表格边框的原始字符串值——没有它，ClickHouse 会用 `┌─┐` 这些字符把结果包起来，从而破坏 SVG 文件。

由于查询里含有单引号字符串，把它保存到文件（例如 `h3_heatmap.sql`），再用 `--queries-file` 运行。把输出重定向到 SVG 文件并在浏览器中打开：

```shell
clickhouse --queries-file h3_heatmap.sql > h3_heatmap.svg
```

![NYC taxi pickup density as an H3 hexagonal heatmap](https://clickhouse.com/uploads/h3_nyc_15bdb90bcb.svg)

曼哈顿就是那条从东北延伸到西南的亮色斜带——它的网格相对真北倾斜了约 29°。布鲁克林向右下展开，皇后区在右侧，两个孤立的亮色簇分别是 LaGuardia（上方）和 JFK（下方）机场。

现在我们可以按 H3 单元格分组，找出上车热点：

```sql
SELECT pickup_h3, count() AS trips
FROM trips_small_h3
WHERE pickup_h3 != 0
GROUP BY pickup_h3
ORDER BY trips DESC
LIMIT 10;
```

```shell
┌──────────pickup_h3─┬──trips─┐
│ 617733123811311615 │ 168301 │
│ 619056821840379903 │ 136783 │
│ 617733123811835903 │ 122822 │
│ 617733124072407039 │  96570 │
│ 617733150971789311 │  92725 │
│ 617733123872391167 │  92066 │
│ 617733124388552703 │  90773 │
│ 617733123870818303 │  88238 │
│ 617733150972837887 │  83712 │
│ 617733123869507583 │  83588 │
└────────────────────┴────────┘

10 rows in set. Elapsed: 0.033 sec.
```

第二行——单元格 `619056821840379903` 上的 136,783 趟行程——就是我们前面遇到过的坏坐标桶：那些 `(0, 0)` 的 GPS 失败点被 `geoToH3` 映射到了赤道附近的一个单元格。我们可以通过检查单元格中心是否落在合理的纬度区间来把它过滤掉。

我们可以在上面构建的同一张热力图上标出这些热点，把有效的 top 10 单元格用白色高亮：

```sql
WITH all_cells AS (
      SELECT
          assumeNotNull(geoToH3(pickup_latitude, pickup_longitude, 9)) AS cell,
          count() AS trips
      FROM trips_small
      WHERE pickup_latitude BETWEEN 40.4 AND 40.95
        AND pickup_longitude BETWEEN -74.3 AND -73.7
      GROUP BY cell
      HAVING trips >= 10
  ),
  max_log AS (SELECT max(log(trips)) AS max_log FROM all_cells),
  top_cells AS (
      SELECT pickup_h3 AS cell, count() AS trips
      FROM trips_small_h3
      WHERE pickup_h3 != 0
      GROUP BY cell
      HAVING h3ToGeo(cell).latitude BETWEEN 40.0 AND 42.0
      ORDER BY trips DESC
      LIMIT 10
  ),
  background AS (
      SELECT replaceAll(
          svg([arrayMap(p -> (p.2, p.1), h3ToGeoBoundary(cell))]::Polygon),
          'style=""',
          concat('style="fill:rgba(250,255,105,', toString(round(log(trips) / max_log, 3)), ');stroke:none"')
      ) AS fragment
      FROM all_cells, max_log
  ),
  highlights AS (
      SELECT replaceAll(
          svg([arrayMap(p -> (p.2, p.1), h3ToGeoBoundary(cell))]::Polygon),
          'style=""',
          'style="fill:rgba(255,255,255,0.9);stroke:#161517;stroke-width:0.0005"'
      ) AS fragment
      FROM top_cells
  )
  SELECT concat(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-74.05 40.58 0.32 0.35" width="650" height="1000" preserveAspectRatio="none">',
      '<rect x="-74.05" y="40.58" width="0.32" height="0.35" fill="#161517"/>',
      '<g transform="scale(1,-1) translate(0,-81.51)">',
      arrayStringConcat((SELECT groupArray(fragment) FROM background), ''),
      arrayStringConcat((SELECT groupArray(fragment) FROM highlights), ''),
      '</g></svg>'
  )
  FORMAT TSVRaw;
```

照之前那样保存到文件并输出为 SVG：

```shell
clickhouse --queries-file h3_hotspots.sql > h3_hotspots.svg
```

![Top 10 H3 pickup hotspots (white) overlaid on the NYC taxi pickup heatmap](https://clickhouse.com/uploads/h3_hotspots_1c45d17ee7.svg)

左侧簇里的白色单元格全在曼哈顿中城——Penn Station、Grand Central 和 Times Square 周边的街区。右侧两个孤立的白色单元格位于 LaGuardia 机场。

如果要做一个半径查询——找出 Times Square 两个 H3 单元格距离内的所有上车点——`h3kRing` 给我们一组要查询的单元格，剩下的交给主键索引：

```sql
SELECT count() AS trips
FROM trips_small_h3
WHERE pickup_h3 IN (
    SELECT arrayJoin(h3kRing(geoToH3(40.758, -73.985, 9), 2))
);
```

```shell
┌───trips─┐
│ 1144573 │ -- 1.14 million
└─────────┘

1 row in set. Elapsed: 0.006 sec.
```

在基础表上做等价查询只能用包围盒，因为没有 H3 索引可以依赖：

```sql
SELECT count() AS trips
FROM trips_small
WHERE pickup_latitude BETWEEN 40.7525 AND 40.7633
AND pickup_longitude BETWEEN -73.9925 AND -73.97
```

```shell
┌──trips─┐
│ 951983 │
└────────┘

1 row in set. Elapsed: 0.074 sec.
```

在 1000 万行数据上，H3 版本大约快 12 倍——随着数据量增长，这个差距会显著拉大。两者计数不同是因为包围盒是矩形而 H3 k-ring 是六边形——它们覆盖面积相近但形状不同——包围盒漏掉了最外层六边形单元格角落里的部分行程。

## 2026 年 3 月，什么时候该用 ClickHouse 做地理空间 {#when-to-use-clickhouse-for-geospatial}

当瓶颈是超大数据集上的聚合查询速度时，ClickHouse 在地理空间问题上表现出色。如果你要把数十亿条位置观测分箱到 H3 或 geohash 单元格里、做大规模的距离计算或半径查询、构建六边形热力图，或者用 polygon dictionary 给点补上固定的多边形边界集合，ClickHouse 是非常合适的选择。

## 2026 年 3 月，ClickHouse 在地理空间上做不到什么 {#what-clickhouse-doesnt-do}

ClickHouse 不支持 [PostGIS](https://postgis.net) 的完整功能集，而对大多数分析型负载来说这没关系，因为已支持部分带来的性能优势是巨大的。但仍然值得知道哪些能力目前还不具备。

**没有传统空间索引。** 没有 [R-tree](https://en.wikipedia.org/wiki/R-tree) 索引，但 ClickHouse 有有效的替代方案。把 H3 或 geohash 值放进主键——就像上面 NYC 出租车例子那样——本身就是一种空间索引：主键上的范围扫描能高效地解出空间查询。`quadtreemortonEncode(x, y)` 为笛卡尔坐标提供 Morton 编码的四叉树索引。代价是这些做法要求你在表设计阶段就知道查询模式。

**没有坐标参考系（CRS）感知。** ClickHouse 把所有坐标都当作数字。没有重投影，不支持 EPSG 代码，也不关心你的数据是 [WGS-84](https://en.wikipedia.org/wiki/World_Geodetic_System) 还是 [Web Mercator](https://en.wikipedia.org/wiki/Web_Mercator_projection)。你有责任在摄取前确保数据处于一致的 CRS。

**`areaSpherical` 不返回米。** 正如本文前面所述，球面函数在单位球上运算，这一点乍看并不明显。

**没有索引级的临时空间 join。** 在查询时把一张几百万点的表与一张几百个多边形的表做 join，需要对每个行组合调用 `pointInPolygon`。对于用固定边界集（行政区、区域、Zone）给点做富化这个常见场景，上文介绍的 [polygon dictionary](https://clickhouse.com/docs/reference/statements/create/dictionary/layouts/polygon) 方案用索引查找就能解决。但如果要在查询时对两张动态大表做任意空间 join，没有与空间索引 join 等价的东西。

**函数命名。** 如果你来自 PostGIS 或任何符合 OGC 的数据库，函数名是不一样的。例如是 `pointInPolygon` 而不是 `ST_Contains`，是 `wkt()` 而不是 `ST_AsText`，是 `readWKTPolygon` 而不是 `ST_GeomFromText`。

如果你的负载需要 CRS 感知的重投影、复杂拓扑操作（吸附、校验、简化），或者在查询时对两张大型动态表做临时空间 join，那你大概需要 [PostGIS](https://postgis.net) 或一个专门的 GIS 工具。

## 接下来往哪走 {#where-things-are-heading}

2025 年引入的 [`Geometry`](https://clickhouse.com/docs/en/sql-reference/data-types/geo) 变体类型，是 ClickHouse 地理空间支持数年来最重要的架构性变化。它让类型系统真正可组合——你可以写出接受任意几何类型的函数、自然地存混合数据、在事先不知道几何类型的情况下从外部源摄取。近期让所有几何函数同时接受 `Geometry` 与各个子类型的工作，则在持续磨平那些粗糙的边角。

对于大规模位置数据分析，ClickHouse 已经是极好的选择。工具链成熟，性能很难被超越，而 2025 年的类型系统改进意味着人体工程学比过去好得多。

---

## 立即上手

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1448-get-started-today-sign-up&utm_blogctaid=1448)

---

## 总结

- **几何类型是零成本的别名**：六个具体类型底层就是 `Tuple`/`Array`，`::` 转型不重编码数据；`Geometry` 用 `Variant` 把子类型收进一列，代价是点号访问返回 `Nullable(T)`。
- **坐标顺序必须逐函数确认**：几何/WKT 系列是 (lon, lat)，`geoToH3` 与 `h3ToGeoBoundary` 是 (lat, lon)，两者混用时用 `flipCoordinates` 显式纠正，别靠猜。
- **点数 × 多边形数的组合，用字典而不是函数**：`pointInPolygon` 适合单多边形判断，批量富化必须走 polygon dictionary，否则就是全表笛卡尔扫描。
- **球面函数返回的是无量纲值**：`areaSpherical` 给球面度、`perimeterSpherical` 给弧度，要物理单位得自己乘地球半径；`abs()` 也不可省，因为符号取决于环绕方向。
- **网格索引是这个引擎的主场**：新项目默认 H3；需要与已有 geohash 系统互通时用 geohash；只有和 BigQuery / Google Maps 打交道才选 S2。
- **边界要认**：无 R-tree、无 CRS 重投影、无索引级空间 join、函数名与 OGC 不一致——这些需求该交给 PostGIS，而不是硬在 ClickHouse 里绕。

一句话概括：ClickHouse 地理空间的定位很清晰——把位置数据离散成网格再高速聚合是它的强项，精确几何与投影是别人的地盘。
