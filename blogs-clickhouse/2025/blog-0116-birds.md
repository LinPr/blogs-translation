# 云中的鸟

> 原文标题：Birds in the cloud
> 原文链接：https://clickhouse.com/blog/birds
> 发布日期：2025-06-04
> 原文作者：Alexey Milovidov

---

## 核心要点

- Cornell Lab of Ornithology 的 [eBird 项目](https://science.ebird.org/en/use-ebird-data)公开了 **15 亿条**全球鸟类观测记录，每月更新；原始 zip 文件 **58 GB**，解压后的 CSV 达 **440 GB**。
- 用 **clickhouse-local** 直接 `DESCRIBE file('2023-eBird-dwca-1.0.zip :: *.csv')`，**不用解压**就能推断出全部 28 列的 schema，`::` 语法让 ClickHouse 直接在压缩包内读文件。
- 建表时把大部分 `String` 换成 `LowCardinality(String)` 做字典编码（例如 `country` 只有 **253** 个不同值），并把经纬度**物化**成 Web Mercator 投影下的两个 `UInt32` 列。
- 排序键用 `mortonEncode(mercator_x, mercator_y)` 这条[空间填充曲线](https://en.wikipedia.org/wiki/Space-filling_curve)，再配两个 `minmax` 索引，地图瓦片查询因此能退化为主键范围扫描。
- 15 亿行在 ClickHouse 里只占 **16.8 GB**（1,512,208,407 行 / 16,847,994,349 字节），比 58 GB 的 zip 还小，平均每条观测 **11 字节**。
- 接入交互式地图只改了 adsb.exposed 的一个[配置 PR](https://github.com/ClickHouse/adsb.exposed/pull/42)，说明「大规模地理数据集 → 可探索的地图」这条路的成本已经很低。

## 导读

这是一篇短小的实操记录：作者在 eBird 上发现了一份 15 亿行的全球鸟类观测数据集，用 clickhouse-local 就地查询、用 clickhouse-server 建表加载，最后接进自己已有的地图可视化站点。文章真正的价值不在鸟类本身，而在于它把「大地理数据集上做实时地图」的几个关键手法压缩在了一页里：不解压直接读 zip 里的 CSV、用 EPHEMERAL/MATERIALIZED 列在写入时完成派生、把经纬度映射成 Mercator 下的整数以便分瓦片、再用 Morton 曲线排序配合 minmax 索引裁剪数据。读完你会知道一份 440 GB 的 CSV 为什么能压到 16.8 GB，以及为什么地图类查询特别适合这套组合。

---

我此前从没听说过观鸟这件事，直到昨天偶然撞上 Cornell Lab of Ornithology 的 [eBird 项目](https://science.ebird.org/en/use-ebird-data)。它提供了全球范围的鸟类观测数据集，包含 15 亿条记录，每月更新。

我立刻把这份数据加载进了自己的[可视化工具](https://adsb.exposed/?dataset=Birds&zoom=5&lat=52.2278&lng=5.0977)。[adsb.exposed](https://adsb.exposed/) 上原本已经有超过 1300 亿条记录的[空中交通数据集](https://clickhouse.com/blog/interactive-visualization-analytics-adsb-flight-data-with-clickhouse)，以及一份 [Foursquare 地点数据](https://clickhouse.com/blog/fsq)。鸟的数量当然远多于飞机，但鸟类观测数据集比飞机轨迹小了一百倍，所以加载和分析都很轻松。

[![Screenshot_20250510_040906.png](https://clickhouse.com/uploads/Screenshot_20250601_185629_ba64647feb.png)](https://adsb.exposed/?dataset=Birds&zoom=5&lat=52.2278&lng=5.0977)

## 数据集

数据集在[这里](https://hosted-datasets.gbif.org/eBird/2023-eBird-dwca-1.0.zip)，是一个 58 GB 的 zip 文件，里面包含一个 440 GB 的 CSV 文件。

### 下载数据集

```bash
wget 'https://hosted-datasets.gbif.org/eBird/2023-eBird-dwca-1.0.zip'
```

用 [clickhouse-local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 分析本地和外部数据集非常方便——它是个小命令行工具，却带着完整的 ClickHouse 引擎。

### 下载 clickhouse-local

```bash
curl https://clickhouse.com/ | sh
sudo ./clickhouse install # 或者不安装，直接以 ./clickhouse 运行
```

### 先看一下数据结构

ClickHouse 可以在不解压的情况下处理压缩包内的文件。

```sql
DESCRIBE file('2023-eBird-dwca-1.0.zip :: *.csv');
```

```text
    ┌─name──────────────┬─type──────────────┐
 1. │ basisofrecord     │ Nullable(String)  │
 2. │ institutioncode   │ Nullable(String)  │
 3. │ collectioncode    │ Nullable(String)  │
 4. │ catalognumber     │ Nullable(String)  │
 5. │ occurrenceid      │ Nullable(String)  │
 6. │ recordedby        │ Nullable(String)  │
 7. │ year              │ Nullable(Int64)   │
 8. │ month             │ Nullable(Int64)   │
 9. │ day               │ Nullable(Int64)   │
10. │ publishingcountry │ Nullable(String)  │
11. │ country           │ Nullable(String)  │
12. │ stateprovince     │ Nullable(String)  │
13. │ county            │ Nullable(String)  │
14. │ decimallatitude   │ Nullable(Float64) │
15. │ decimallongitude  │ Nullable(Float64) │
16. │ locality          │ Nullable(String)  │
17. │ kingdom           │ Nullable(String)  │
18. │ phylum            │ Nullable(String)  │
19. │ class             │ Nullable(String)  │
20. │ order             │ Nullable(String)  │
21. │ family            │ Nullable(String)  │
22. │ genus             │ Nullable(String)  │
23. │ specificepithet   │ Nullable(String)  │
24. │ scientificname    │ Nullable(String)  │
25. │ vernacularname    │ Nullable(String)  │
26. │ taxonremarks      │ Nullable(String)  │
27. │ taxonconceptid    │ Nullable(String)  │
28. │ individualcount   │ Nullable(Int64)   │
    └───────────────────┴───────────────────┘
```

`DESCRIBE` 查询给出的是自动推断出的 schema。`file` 表函数让你能处理本地文件系统上的文件，而 `::` 记法让你能处理压缩包里的文件。所有文件名都支持 `*`、`?`、`**`、`{0..9}`、`{abc,def}` 这类 glob 展开。对 CSV 文件，ClickHouse 会自动判断有没有表头，有就用；它也会自动推断列的数据类型。有了这些便利，ClickHouse 让数据处理变得顺手。

### 预览数据

```sql
SELECT * FROM file('2023-eBird-dwca-1.0.zip :: *.csv') LIMIT 1;
```

```text
Row 1:
──────
basisofrecord:     HumanObservation
institutioncode:   CLO
collectioncode:    EBIRD_ARG
catalognumber:     OBS602415301
occurrenceid:      URN:catalog:CLO:EBIRD_ARG:OBS602415301
recordedby:        obsr904254
year:              1989
month:             4
day:               23
publishingcountry: AR
country:           Argentina
stateprovince:     Salta
county:            Anta
decimallatitude:   -24.7
decimallongitude:  -64.63333
locality:          PN El Rey
kingdom:           Animalia
phylum:            Chordata
class:             Aves
order:             Pelecaniformes
family:            Threskiornithidae
genus:             Theristicus
specificepithet:   caudatus
scientificname:    Theristicus caudatus
vernacularname:    Buff-necked Ibis
taxonremarks:      ᴺᵁᴸᴸ
taxonconceptid:    avibase-5E393799
individualcount:   ᴺᵁᴸᴸ

1 row in set. Elapsed: 0.008 sec.
```

这就是阿根廷的一只[彩鹮（ibis）](https://adsb.exposed/?dataset=Birds&zoom=5&lat=-16.3623&lng=-60.9525&query=35198a853912e85c5a96e9767ebe7e0c&box=-17.0568,-65.6250,-19.8356,-62.2266)！

[![Screenshot_20250601_181745.png](https://clickhouse.com/uploads/Screenshot_20250601_181745_88f6c3a588.png)](https://adsb.exposed/?dataset=Birds&zoom=5&lat=-16.3623&lng=-60.9525&query=35198a853912e85c5a96e9767ebe7e0c&box=-17.0568,-65.6250,-19.8356,-62.2266)

## 加载进 ClickHouse

你可以用 **clickhouse-local** 直接分析数据，但要做一个交互式网站，我们要把它加载进 **clickhouse-server**。顺带说一句，**clickhouse-local** 和 **clickhouse-server** 几乎没有区别——它们是同一个可执行文件。主要差别在于 **clickhouse-server** 会监听连接。

### 表结构

我建了下面这张表：

```sql
CREATE TABLE birds_mercator
(
    basisofrecord LowCardinality(String),
    institutioncode LowCardinality(String),
    collectioncode LowCardinality(String),
    catalognumber String,
    occurrenceid String,
    recordedby String,
    year UInt16 EPHEMERAL,
    month UInt8 EPHEMERAL,
    day UInt8 EPHEMERAL,
    publishingcountry LowCardinality(String),
    country LowCardinality(String),
    stateprovince LowCardinality(String),
    county LowCardinality(String),
    decimallatitude Float32,
    decimallongitude Float32,
    locality LowCardinality(String),
    kingdom LowCardinality(String),
    phylum LowCardinality(String),
    class LowCardinality(String),
    order LowCardinality(String),
    family LowCardinality(String),
    genus LowCardinality(String),
    specificepithet LowCardinality(String),
    scientificname LowCardinality(String),
    vernacularname LowCardinality(String),
    taxonremarks LowCardinality(String),
    taxonconceptid LowCardinality(String),
    individualcount UInt32,

    date Date32 MATERIALIZED makeDate32(year, month, day),
    mercator_x UInt32 MATERIALIZED 0xFFFFFFFF * ((decimallongitude + 180) / 360),
    mercator_y UInt32 MATERIALIZED 0xFFFFFFFF * ((1 / 2) - ((log(tan(((decimallatitude + 90) / 360) * pi())) / 2) / pi())),
    INDEX idx_x mercator_x TYPE minmax,
    INDEX idx_y mercator_y TYPE minmax
)
ORDER BY mortonEncode(mercator_x, mercator_y)
```

结构与从 CSV 推断出来的一模一样，大部分没动。

我去掉了 `Nullable`，因为不需要——用空字符串代替 NULL 更好，这也是通常的良好实践。

我把 `year`、`month`、`day` 换成了 `EPHEMERAL` 列，并加了一个由它们计算出来的 `date` 列：`date Date MATERIALIZED makeDate(year, month, day)`。`EPHEMERAL` 列只在 `INSERT` 查询里可用，但不存储在表中——它们的作用是为其他列计算表达式，从而在写入那一刻完成转换。相反，`MATERIALIZED` 列不能出现在 INSERT 查询里，但总是由表达式计算得出。

> 💡 **译注**：这套 EPHEMERAL/MATERIALIZED 的分工解决的是「派生值该在哪算」的问题。如果 `date` 是普通列，客户端每次插入都得自己拼出正确格式，格式漂移和时区错误迟早出现；如果客户端自己算好存进去，又白白多占一份存储、还要保证不被写错。把 `date` 声明成 MATERIALIZED，等于把「`year`/`month`/`day` → `date`」这条规则固化在表定义里，插入端只需要给原始三列，服务端负责计算、合并时也会保持一致。而 `year`/`month`/`day` 本身声明 EPHEMERAL，是因为它们除了算 `date` 之外不再被查询使用——不落盘，就省下了三列的空间。这也解释了为什么这张表最终只有每行 11 字节。

我分析了各列不同取值的数量，把很多 `String` 类型换成了 `LowCardinality(String)` 以启用字典编码。例如 `country` 列只有 253 个不同值。

此外，我还创建了两个物化列 `mercator_x` 和 `mercator_y`，把经纬度映射到 [Web Mercator](https://en.wikipedia.org/wiki/Web_Mercator_projection) 投影。Mercator 投影上的坐标用两个 `UInt32` 表示，便于把地图切成瓦片。更进一步，我用一条[空间填充曲线](https://en.wikipedia.org/wiki/Space-filling_curve)按这两个数给表排序，并建了两个 `minmax` 索引加速检索。做实时地图应用需要的一切，ClickHouse 都有！

{{< figure src="/images/posts/clickhouse/blog-0116-birds/02-layers.svg" caption="四个表设计决策叠在一起：Morton 排序键决定物理相邻性，两个 minmax 索引补单维度过滤，MATERIALIZED 列固化派生规则，EPHEMERAL 列让原始字段不落盘。" >}}

> 💡 **译注**：这段是整篇的技术核心，值得拆开看「为什么」。地图上的用户视口是一个矩形，但 ClickHouse 的主键是**一维**的——你没法直接说「取出经度在 A~B、纬度在 C~D 之间的行」。Morton 编码（Z-order 曲线）的作用就是把二维坐标映射成一维整数，同时尽可能保持空间邻近性：地理上挨得近的点，编码出来的值也大致相邻。这样一来，`ORDER BY mortonEncode(...)` 就把表按空间局部性排好了序，视口查询退化成主键上的几个**连续区间**，ClickHouse 只需读这些 granule。坐标系选 UInt32 而不是浮点，一是让编码可逆、可精确比较，二是 32 位整数正好对齐 Web Mercator 的瓦片网格（z/x/y），瓦片边界和数值边界能对上。两个 `minmax` 索引则是补充：当查询只按经度或只按纬度过滤时，Morton 排序不再完全适用，minmax 能给出「这个 granule 里 x 的范围」，帮助跳过不可能命中的数据。

### 加载数据

然后我用下面这条查询加载数据：

```bash
ch --progress --query "
    SELECT * FROM file('2023-eBird-dwca-1.0.zip :: eod.csv')
    WHERE decimallatitude BETWEEN -89 AND 89
      AND decimallongitude BETWEEN -180 AND 180
    FORMAT Native" \
| clickhouse-client --host ... --query "INSERT INTO birds_mercator (basisofrecord, institutioncode, collectioncode, catalognumber, occurrenceid, recordedby, year, month, day, publishingcountry, country, stateprovince, county, decimallatitude, decimallongitude, locality, kingdom, phylum, class, order, family, genus, specificepithet, scientificname, vernacularname, taxonremarks, taxonconceptid, individualcount) FORMAT Native"
```

这里我用 `clickhouse-local`（安装后可通过 `ch` 别名调用）过滤掉超出范围的经纬度（Mercator 投影要求如此），并把结果转成 `Native` 格式——插入时的最优格式。结果通过管道送进 `clickhouse-client`，插入到我在 ClickHouse Cloud 里的服务器。

{{< figure src="/images/posts/clickhouse/blog-0116-birds/01-flow.svg" caption="加载链路：clickhouse-local 在不解压的前提下读 zip 内的 CSV、滤掉越界经纬度并以 Native 格式流出，clickhouse-client 把它灌进 clickhouse-server，之后地图查询直接走 Morton 排序键。" >}}

这张表在 ClickHouse 里只占了 **16.8 GB**，远小于 58 GB 的 zip 文件，这正是 ClickHouse 压缩的功劳！对 15 亿条鸟类观测记录平摊下来，每条平均只花 **11 字节**。

```sql
SELECT name, total_rows, total_bytes FROM system.tables WHERE name = 'birds_mercator'
```

```text
┌─name───────────┬─total_rows─┬─total_bytes─┐
│ birds_mercator │ 1512208407 │ 16847994349 │
└────────────────┴────────────┴─────────────┘
```

## 可视化

我用这个[配置改动](https://github.com/ClickHouse/adsb.exposed/pull/42)把数据集加了进去，然后马上就能探索它了！

比如，你可以按不同的「目」给地图上色：

[![Screenshot_20250601_175622.png](https://clickhouse.com/uploads/Screenshot_20250601_175622_72b4e2860f.png)](https://adsb.exposed/?dataset=Birds&zoom=5&lat=40.0949&lng=-98.3936&query=3e17d5bb45e8755d4cd4251592e68645)

也可以只显示海鸟：

[![Screenshot_20250601_175947.png](https://clickhouse.com/uploads/Screenshot_20250601_175947_63034472a9.png)](https://adsb.exposed/?dataset=Birds&zoom=5&lat=40.0949&lng=-98.3936&query=bb05ddabf821cbe7cec445f9da640ef0)

看看巴塔哥尼亚附近南大西洋上鸟类的路径很有意思：

[![Screenshot_20250601_173052.png](https://clickhouse.com/uploads/Screenshot_20250601_173052_091a856992.png)](https://adsb.exposed/?dataset=Birds&zoom=4&lat=-55.8011&lng=-55.2667&query=3e17d5bb45e8755d4cd4251592e68645&box=-52.7140,-40.0616,-55.9573,-33.5577)

还有新西兰：

[![Screenshot_20250601_173133.png](https://clickhouse.com/uploads/Screenshot_20250601_173133_4b4ddca18a.png)](https://adsb.exposed/?dataset=Birds&zoom=5&lat=-50.4464&lng=167.7278&query=3e17d5bb45e8755d4cd4251592e68645&box=-51.5662,167.7425,-53.4384,171.2581)

只过滤企鹅看看：

[![Screenshot_20250601_173836.png](https://clickhouse.com/uploads/Screenshot_20250601_173836_116f64597d.png)](https://adsb.exposed/?dataset=Birds&zoom=4&lat=-50.9351&lng=-68.3380&query=844348dc6ec476336aea65733124908f&box=-59.8664,-65.0227,-65.1026,-48.6165)

在过滤条件里加上 `AND family = 'Apterygidae'`，就能看到各种几维鸟：

[![Screenshot_20250601_174117.png](https://clickhouse.com/uploads/Screenshot_20250601_174117_59e5c0b5dc.png)](https://adsb.exposed/?dataset=Birds&zoom=6&lat=-42.1064&lng=169.8710&query=93e36cb2404198e1ddf67f2562c8993d&box=-42.5261,171.1011,-43.1811,172.3169)

如果你看到这只鸟，你不会后悔的！

[![Screenshot_20250601_174318.png](https://clickhouse.com/uploads/Screenshot_20250601_174318_87d5a96f3e.png)](https://adsb.exposed/?dataset=Birds&zoom=6&lat=-42.1064&lng=169.8710&query=93e36cb2404198e1ddf67f2562c8993d&box=-42.5261,171.1011,-43.1811,172.3169)

这种乌鸦只生活在亚洲：

[![Screenshot_20250601_174438.png](https://clickhouse.com/uploads/Screenshot_20250601_174438_81874b8582.png)](https://adsb.exposed/?dataset=Birds&zoom=4&lat=12.3400&lng=107.8357&query=7ae201133e87a312efe1957075f7e519&box=17.3087,73.0817,3.1625,85.7380)

## 与其他工具的比较

eBird 自己提供了基础的[地图可视化](https://ebird.org/map)，但交互性没这么强，也不提供这种粒度的数据细节，更没有直接的 SQL 查询。

## 结论

对大规模地理数据集上的分析来说，ClickHouse 是个好选择。eBird 数据集有 15 亿条记录，而 ADS-B 数据集有 1300 亿条并且还在增长。ClickHouse 的客户在用超过数十万亿条记录的数据集。ClickHouse 让大数据集飞起来！

> **数据出处**：eBird. 2021. eBird: An online database of bird distribution and abundance [web application]. eBird, Cornell Lab of Ornithology, Ithaca, New York. 来源：https://www.ebird.org 。（访问日期：2025 年 6 月 1 日）

---

## 总结

- **不解压就能查**是这份数据集能被「随手分析」的前提。`file()` 表函数配 `::` 记法直接读 zip 内的 CSV，`DESCRIBE` 自动推断 schema，`SELECT ... LIMIT` 先看几行——从下载到看清数据长什么样只需要两条命令。
- **表设计比查询技巧更重要**。LowCardinality 字典编码吃掉重复的字符串，EPHEMERAL 列让原始时间字段不落盘，MATERIALIZED 列在写入时就固定派生规则，三者合起来把每行压到 11 字节。
- **地图类负载的关键是把二维问题变一维**。经纬度先转 Web Mercator 的 UInt32，再用 Morton 编码排序，视口查询就退化成主键上的区间扫描；`minmax` 索引补上单维度过滤的场景。
- **坐标过滤要在入库前做**。Mercator 投影对极点无定义，所以加载管道里显式加了 `decimallatitude BETWEEN -89 AND 89`，把越界记录挡在表外，避免后续算出无穷大。
- **适用边界**：这套手法适合「数据量大、查询以空间/时间范围裁剪为主」的场景。真正的几何运算（多边形相交、路径相似度）不在本文覆盖范围内，仍需要专门的函数或后处理。
- 一句话：15 亿条观测记录、16.8 GB 存储、一个配置 PR 就在地图上跑起来——大规模地理数据的门槛，现在主要落在 schema 设计这一层。
