# 用 ClickHouse 可视化 Foursquare 地点数据

> 原文标题：Visualizing Foursquare places with ClickHouse
> 原文链接：https://clickhouse.com/blog/fsq
> 发布日期：2025-05-06
> 原文作者：Alexey Milovidov

---

## 核心要点

- Foursquare 开源地点数据集（`opensource.foursquare.com/os-places/`，Apache 2.0）约 **1 亿行**，用 `INSERT INTO ... SELECT * FROM s3(...)` 全量导入 ClickHouse 只需 **42 秒**，落盘 **11 GB**。
- 建表时把经纬度转成 Web Mercator 投影的两个 `UInt32`（`mercator_x` / `mercator_y`）物化列，按 `mortonEncode(mercator_x, mercator_y)` 排序，并各配一个 `minmax` 跳数索引，列存天然适合按瓦片切分地图。
- 复用的可视化工具是作者此前为 ADS-B 航班数据写的 [adsb.exposed](https://adsb.exposed/)，本次只改了 **48 行**，基本是换表名加示例查询。
- 与 Foursquare Studio 的对比：后者用 H3 六边形聚合、加载慢、分辨率低；这套方案按**单像素**级别聚合，在浏览器里加载栅格化的瓦片，因此不会卡顿。
- 与 Kepler.gl 的对比：Kepler.gl 在 MacBook Pro M3 上处理 100 万行就会卡；与 DuckDB / Mark 的静态方案相比，本方案的关键差别是**可交互**。
- 规模参照：ADS-B 数据集已有 **1300 亿行**，ClickHouse 客户的生产数据集可达**数十万亿行**。

## 导读

这是一篇「两小时黑客松」的实战记录：作者拿 Foursquare 开放的 1 亿条全球地点数据，在 ClickHouse 上做了一套可交互的地图可视化。文章回答的问题是——面对一个「对 ClickHouse 来说不算大」但条目极多的地理数据集，怎样用最少的建表技巧换来亚秒级的地图钻取，以及这套做法与 Foursquare Studio、Kepler.gl、DuckDB 等既有方案究竟差在哪。读完你能拿到一条可复现的路径：`s3` 表函数预览、`DESCRIBE` 看推断 schema、Mercator 投影 + 空间填充曲线排序、再交给前端拉瓦片。

---

最近我们办了一次全员线下聚会，大部分人聚到了一起。我总爱借这种场合组织黑客松。这次是数据可视化黑客松，规则很简单：给你两小时，挑一个数据集，在它上面用 ClickHouse 做一个漂亮的 demo。我也参加了，[这是我做出来的东西](https://adsb.exposed/?dataset=Places&zoom=5&lat=52.3488&lng=4.9219)

![Screenshot_20250506_230316.png](https://clickhouse.com/uploads/Screenshot_20250506_230316_0a16182f12.png)

## 数据集

数据集的[位置在这里](https://opensource.foursquare.com/os-places/)，可以下载并免费使用，遵循 Apache 2.0 许可。它包含地图上的地点信息——商店、餐厅、公园、游乐场、纪念碑——外加分类、邮箱等元数据。从 ClickHouse 的视角看它并不大，也就是 1 亿条出头。不过这大概是同类开源数据集里最大的一个了。

前不久我为[航班流量做了一套可视化工具](https://clickhouse.com/blog/interactive-visualization-analytics-adsb-flight-data-with-clickhouse)，它实时跑在一个**大 1000 倍**的数据集上（目前是 1300 亿条）。所以可视化 Foursquare 这点小数据根本不用费脑子，我决定直接复用同一套工具。

### 先看看数据

要预览数据集、直接查询它，可以用 `s3` 表函数：

```
:) SELECT * FROM s3('s3://fsq-os-places-us-east-1/release/dt=2025-04-08/places/parquet/*') LIMIT 10

Row 1:
──────
fsq_place_id:        4ed7a0b89adf06cbf6d71fec
name:                Частная Бильярдная
latitude:            55.82704778252206
longitude:           37.44663365528853
address:             ᴺᵁᴸᴸ
locality:            ᴺᵁᴸᴸ
region:              ᴺᵁᴸᴸ
postcode:            ᴺᵁᴸᴸ
admin_region:        ᴺᵁᴸᴸ
post_town:           ᴺᵁᴸᴸ
po_box:              ᴺᵁᴸᴸ
country:             RU
date_created:        2011-12-01
date_refreshed:      2013-01-13
date_closed:         ᴺᵁᴸᴸ
tel:                 ᴺᵁᴸᴸ
website:             ᴺᵁᴸᴸ
email:               ᴺᵁᴸᴸ
facebook_id:         ᴺᵁᴸᴸ
instagram:           ᴺᵁᴸᴸ
twitter:             ᴺᵁᴸᴸ
fsq_category_ids:    ['4bf58dd8d48988d1e3931735']
fsq_category_labels: ['Arts and Entertainment > Pool Hall']
placemaker_url:      https://foursquare.com/placemakers/review-place/4ed7a0b89adf06cbf6d71fec
geom:                @B�+J�`�@K�ܳ��
bbox:                (37.44663365528853,55.82704778252206,37.44663365528853,55.82704778252206)

:) SELECT * FROM s3('s3://fsq-os-places-us-east-1/release/dt=2025-04-08/places/parquet/*')
   WHERE address IS NOT NULL AND postcode IS NOT NULL AND instagram IS NOT NULL LIMIT 10

Row 1:
──────
fsq_place_id:        643c2e2fc5a3b53de7ddfea7
name:                VIBE Nagymaros
latitude:            47.781879
longitude:           18.946042
address:             Szamaras Utca
locality:            Nagymaros
region:              PE
postcode:            2626
admin_region:        ᴺᵁᴸᴸ
post_town:           ᴺᵁᴸᴸ
po_box:              ᴺᵁᴸᴸ
country:             HU
date_created:        2023-04-16
date_refreshed:      2024-10-18
date_closed:         ᴺᵁᴸᴸ
tel:                 ᴺᵁᴸᴸ
website:             http://www.vibenagymaros.hu
email:               ᴺᵁᴸᴸ
facebook_id:         ᴺᵁᴸᴸ
instagram:           vibenagymaros
twitter:             ᴺᵁᴸᴸ
fsq_category_ids:    ['56aa371be4b08b9a8d5734e1']
fsq_category_labels: ['Travel and Transportation > Lodging > Vacation Rental']
placemaker_url:      https://foursquare.com/placemakers/review-place/643c2e2fc5a3b53de7ddfea7
geom:                @2�/���v@G��o6�
bbox:                (18.946042,47.781879,18.946042,47.781879)

```

用 [clickhouse-local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 分析本地和外部数据集非常方便——它是个小命令行工具，却提供了完整的 ClickHouse 引擎。

`DESCRIBE` 查询会给出自动推断出来的 schema：

```
:) DESCRIBE s3('s3://fsq-os-places-us-east-1/release/dt=2025-04-08/places/parquet/*')

    ┌─name────────────────┬─type────────────────────────┐
 1. │ fsq_place_id        │ Nullable(String)            │
 2. │ name                │ Nullable(String)            │
 3. │ latitude            │ Nullable(Float64)           │
 4. │ longitude           │ Nullable(Float64)           │
 5. │ address             │ Nullable(String)            │
 6. │ locality            │ Nullable(String)            │
 7. │ region              │ Nullable(String)            │
 8. │ postcode            │ Nullable(String)            │
 9. │ admin_region        │ Nullable(String)            │
10. │ post_town           │ Nullable(String)            │
11. │ po_box              │ Nullable(String)            │
12. │ country             │ Nullable(String)            │
13. │ date_created        │ Nullable(String)            │
14. │ date_refreshed      │ Nullable(String)            │
15. │ date_closed         │ Nullable(String)            │
16. │ tel                 │ Nullable(String)            │
17. │ website             │ Nullable(String)            │
18. │ email               │ Nullable(String)            │
19. │ facebook_id         │ Nullable(Int64)             │
20. │ instagram           │ Nullable(String)            │
21. │ twitter             │ Nullable(String)            │
22. │ fsq_category_ids    │ Array(Nullable(String))     │
23. │ fsq_category_labels │ Array(Nullable(String))     │
24. │ placemaker_url      │ Nullable(String)            │
25. │ geom                │ Nullable(String)            │
26. │ bbox                │ Tuple(                     ↴│
    │                     │↳    xmin Nullable(Float64),↴│
    │                     │↳    ymin Nullable(Float64),↴│
    │                     │↳    xmax Nullable(Float64),↴│
    │                     │↳    ymax Nullable(Float64)) │
    └─────────────────────┴─────────────────────────────┘
```

## 导入 ClickHouse

我建了下面这张表：

```
CREATE TABLE foursquare_mercator
(
    fsq_place_id String,
    name String,
    latitude Float64,
    longitude Float64,
    address String,
    locality String,
    region LowCardinality(String),
    postcode LowCardinality(String),
    admin_region LowCardinality(String),
    post_town LowCardinality(String),
    po_box LowCardinality(String),
    country LowCardinality(String),
    date_created Nullable(Date),
    date_refreshed Nullable(Date),
    date_closed Nullable(Date),
    tel String,
    website String,
    email String,
    facebook_id String,
    instagram String,
    twitter String,
    fsq_category_ids Array(String),
    fsq_category_labels Array(String),
    placemaker_url String,
    geom String,
    bbox Tuple(
        xmin Nullable(Float64),
        ymin Nullable(Float64),
        xmax Nullable(Float64),
        ymax Nullable(Float64)),

    category LowCardinality(String) ALIAS fsq_category_labels[1],
    mercator_x UInt32 MATERIALIZED 0xFFFFFFFF * ((longitude + 180) / 360),
    mercator_y UInt32 MATERIALIZED 0xFFFFFFFF * ((1 / 2) - ((log(tan(((latitude + 90) / 360) * pi())) / 2) / pi())),
    INDEX idx_x mercator_x TYPE minmax,
    INDEX idx_y mercator_y TYPE minmax
)
ORDER BY mortonEncode(mercator_x, mercator_y)
```

结构大体与源数据一致。此外我建了两个物化列 `mercator_x` 和 `mercator_y`，把经纬度映射到 [Web Mercator](https://en.wikipedia.org/wiki/Web_Mercator_projection) 投影。Mercator 投影上的坐标用两个 `UInt32` 表示，这样更容易把地图切成分块（tile）。我还把表的排序键设成这两个数上的[空间填充曲线](https://en.wikipedia.org/wiki/Space-filling_curve)，并建了两个 `minmax` 索引加速查找。做实时地图应用需要的一切，ClickHouse 都自带！

然后我用下面这条查询把数据导进来：

```
INSERT INTO foursquare_mercator SELECT * FROM s3('s3://fsq-os-places-us-east-1/release/dt=2025-04-08/places/parquet/*')
```

整个数据集导入耗时 **42 秒**，占用 **11 GB**。

{{< figure src="/images/posts/clickhouse/blog-0490-fsq/01-flow.svg" caption="从 S3 上的 Parquet 原样读入，写入时物化为 Mercator 坐标并按 Morton 曲线排序，前端按瓦片范围做 minmax 剪枝后栅格化成图。" >}}

> 💡 **译注**：这里的关键不是「加索引」，而是**让存储顺序等于访问顺序**。地图前端一次只请求一个矩形瓦片，而 `ORDER BY mortonEncode(mercator_x, mercator_y)` 让二维相邻的点在磁盘上大体相邻，于是同一个瓦片的数据落在少量连续的 granule 里，`minmax` 索引才能把绝大部分数据直接跳过。如果换成按 `fsq_place_id` 排序，即便有索引也要扫遍全表——列存数据库的排序键本质上就是「预建的聚簇索引」。

## 可视化

我只[稍微改了一下](https://github.com/ClickHouse/adsb.exposed/compare/main...foursquare) [adsb.exposed](https://adsb.exposed/) 这个工具，一共 48 行，主要内容是换表名和加新的示例查询。

打开页面的时候，我被它的漂亮程度惊到了！

![Screenshot_20250506_025216.png](https://clickhouse.com/uploads/Screenshot_20250506_025216_949653b810.png)

![Screenshot_20250506_230749.png](https://clickhouse.com/uploads/Screenshot_20250506_230749_b4396c9cc5.png)

它给出的信息相当有意思。比如，在东京范围内画个矩形选择，然后到全球范围内筛出所有[清酒吧（Sake bars）](https://adsb.exposed/?dataset=Places&zoom=5&lat=38.4622&lng=135.8789&query=dde166991e51d41998feef29f2c3c409)！或者找出[ATM 机](https://adsb.exposed/?dataset=Places&zoom=5&lat=45.0735&lng=9.8877&query=33830e2b3973c97d1c2023234216a9ae)最多和最少的国家。


## 与其他工具的比较

这种可视化并不新鲜——类似的项目已经有人做过几次了。

[Foursquare Studio](https://studio.foursquare.com/map/public/32a54c6d-81fb-47b6-a9c7-12fdea15f9a0) 里的可视化看起来差不多。但它加载慢得多，分辨率也低。他们按 [H3 六边形](https://clickhouse.com/docs/sql-reference/functions/geo/h3)聚合数据，而我是做到单像素级别。细节差异在阿尔卑斯山区最明显。

![Screenshot_20250506_213050.png](https://clickhouse.com/uploads/Screenshot_20250506_213050_da85c5c5e9.png)

![Screenshot_20250506_213010.png](https://clickhouse.com/uploads/Screenshot_20250506_213010_32cd59a735.png)

坦白说，我的可视化在比较不同纬度区域的点密度时并不准确，而原版可视化处理得是对的。另一个差别是，我的工具通过加载栅格化瓦片在浏览器里跑得很快，而原版可视化会让浏览器卡顿。

[Simon Wilson](https://simonwillison.net/2024/Nov/20/foursquare-open-source-places/) 的这套可视化用 DuckDB 做了一个相当基础的版本。

这是 [Mark 的博客](https://tech.marksblogg.com/foursquare-open-global-poi-dataset.html)里的可视化。它很漂亮，和我的很像，但不可交互。

[Kepler.gl](https://kepler.gl/demo) 是一个在浏览器里用 GPU 可视化本地数据集的工具。我在 MacBook Pro M3 上试的时候，它只能处理数据的一小部分（100 万条），而且浏览器渲染起来就卡得厉害。说实话，Kepler.gl 能做出很多很酷的可视化，但数据处理能力有限。


## 结论

ClickHouse 是大规模地理数据集分析的好选择。Foursquare 数据集有 1 亿条记录，而 ADS-B 数据集有 1300 亿条而且还在增长。ClickHouse 的客户在生产中使用的数据集超过数十万亿条。ClickHouse 眨眼之间就算完查询，而且算得优雅！

---

## 总结

1. **地理可视化的胜负手在建表**：Mercator 投影的两个 `UInt32` 物化列 + 空间填充曲线排序 + `minmax` 跳数索引，三者合起来才让「按瓦片取数」变成连续小范围扫描，而不是全表扫。
2. **导入成本可以忽略**：1 亿行 Parquet 从 S3 直接 `INSERT ... SELECT`，42 秒、11 GB。这意味着换一种排序键重新建表是分钟级的事，可以放心试错。
3. **`LowCardinality` 和 `ALIAS` 是省事的地基**：国家、邮编、地区这类低基数字段用 `LowCardinality(String)`，把「取第一个分类」这种常用派生列做成 `ALIAS` 不占存储。
4. **分辨率的取舍要讲清楚**：单像素聚合比 H3 六边形细，但本文的可视化没有按纬度做面积/密度校正，高纬度地区的点在视觉上会被高估——这是作者自己承认的边界。
5. **工具边界**：这套方案强在「大数据集 + 可交互 + 浏览器不卡」，弱在相关性排序与复杂 GIS 运算；要真正的空间分析（缓冲区、多边形叠加）仍应看 ClickHouse 的地理函数或专门的 GIS 工具。
