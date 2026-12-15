# ClickHouse 25.3 发布：Glue / Unity catalog、查询条件缓存与 S3 查询自动并行

> 原文标题：ClickHouse Release 25.3
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-03
> 发布日期：2025-03-28
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.3 包含 **18** 个新功能、**13** 项性能优化、**48** 个 bug 修复。
- `DataLakeCatalog` 数据库引擎新增 **AWS Glue** 与 **Unity** 两种 catalog 类型，可直接查询注册在 Glue 上的 Apache Iceberg 表、以及 Databricks Unity 上的 Iceberg / Delta Lake 表。
- 新的 **JSON 数据类型**及其基石 **Variant**、**Dynamic** 类型全部转为生产可用（production-ready），并与 ClickHouse 的查询加速特性完整集成。
- 新的**查询条件缓存**（query condition cache）缓存「选择性 `WHERE` 条件」的扫描结果，同一谓词换个聚合方式即可直接复用，适合 dashboard 与可观测性场景。
- 查询 S3 等外部数据源**自动并行化**：10 节点集群上同一查询从 **64.9 秒**降到 **16.7 秒**（约 4 倍）；不需要时可用 `parallel_replicas_for_cluster_engines = 0` 关闭。
- 新增 `arraySymmetricDifference` 与 `estimateCompressionRatio` 两个函数，后者能在数据尚未导入 ClickHouse 时估算不同 codec 对该列的压缩比。

## 导读

25.3 是一个「数据湖 + JSON + 查询加速」三条线同时推进的版本。数据湖侧把 `DataLakeCatalog` 从单一后端扩到 AWS Glue 和 Unity，让 ClickHouse 能直接读外部 metastore 里注册的 Iceberg / Delta Lake 表；存储侧把打磨了一年半的新 JSON 实现正式转正，并顺带把作为其底层构件的 Variant、Dynamic 类型也一并转正。查询侧有两个实用的加速器：查询条件缓存解决「同一组 `WHERE` 条件被反复执行」的问题，外部数据源的自动并行则让 `s3()` 这类表函数不必改写成 `s3Cluster()` 就能吃到集群算力。读完这篇你能判断哪些能力值得在现有集群上升级试水。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.3 版本包含 18 个新功能 🌱、13 项性能优化 🐣、48 个 bug 修复 🌦️。

本次发布带来了对 AWS Glue 和 Unity catalog 的查询支持、新的查询条件缓存、查询 S3 时的自动并行化，以及新的数组函数！

## 新贡献者

特别欢迎 25.3 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Andrey Nehaychik, Arnaud Briche, Cheryl Tuquib, Didier Franc, Filipp Abapolov, Ilya Kataev, Jason Wong, Jimmy Aguilar Mena, Mark Roberts, Onkar Deshpande, Shankar Iyer, Tariq Almawash, Vico.Wu, f.abapolov, flyaways, otlxm, pheepa, rienath, talmawash*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=iCKEzp0_Z2Q)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.3/)。

## AWS Glue 与 Unity catalog

### 由 Alexander Sapin 贡献

这个版本增加了对更多 Lakehouse catalog 的支持——AWS Glue 和 Unity。

你可以先创建一个数据库引擎（database engine），然后通过 AWS Glue 查询 Apache Iceberg 表：

```sql
CREATE DATABASE demo_catalog
ENGINE = DataLakeCatalog
SETTINGS catalog_type = 'glue', region = 'us-west-2',
    aws_access_key_id = 'AKIA...', aws_secret_access_key = '...';
```

接着查询数据：

```sql
SHOW TABLES
FROM demo_catalog;

SELECT *
FROM "demo_catalog"."db.table";
```

通过 Unity catalog 则可以查询 Apache Iceberg 和 Delta Lake 表。同样，你得先创建一个数据库引擎：

```sql
CREATE DATABASE unity_demo
ENGINE = DataLakeCatalog(
    'https://endpoint.cloud.databricks.com/api/2.1/unity-catalog')
SETTINGS catalog_type = 'unity',
    warehouse = 'workspace', catalog_credential = '...'
```

之后就能像普通表一样查询它：

```sql
SHOW TABLES
FROM unity_demo;

SELECT *
FROM "unity_demo"."db.table";
```

## JSON 数据类型正式可用于生产

### 由 Pavel Kruglov 贡献

大约一年半前，我们对当时的 JSON 实现并不满意，于是[推倒重来](https://github.com/ClickHouse/ClickHouse/issues/54864)。[一年之后](https://clickhouse.com/blog/clickhouse-release-24-08#json-data-type)，Pavel 交付了一个完全重新设计的、构建在列式存储之上的 JSON 存储实现。这段历程可以在这篇文章里读到：[How we built a new powerful JSON data type for ClickHouse](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

结果是：无与伦比的性能、压缩率和易用性——远超现有 JSON 数据存储所能提供的水准：[The billion docs JSON Challenge: ClickHouse vs. MongoDB, Elasticsearch, and more](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql)。

**一句话总结：** 据我们所知，这是列式存储第一次为半结构化数据做*对*。ClickHouse 新的 JSON 存储：

* 比磁盘上的压缩文件更紧凑
* 比 MongoDB 这类传统 JSON 存储快数千倍，且同样易用
* 是唯一完整支持动态 JSON 路径、且*不会*把它们强制合并成最小公共类型的 JSON 存储

我们新的 [JSON 类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)现在已可用于生产，并与 ClickHouse 的查询加速特性完整集成。更多内容见 [Accelerating ClickHouse queries on JSON data for faster Bluesky insights](https://clickhouse.com/blog/accelerating-clickhouse-json-queries-for-fast-bluesky-dashboards)。

我们还做了 [JSONBench](https://jsonbench.com/)——第一个公平、厂商中立的、针对 JSON 文档分析的基准测试。你大可以去搜搜看有没有可比的——没有第二家。

最后，核心构件 [Variant](https://clickhouse.com/blog/clickhouse-release-24-01#variant-type) 和 [Dynamic](https://clickhouse.com/blog/clickhouse-release-24-05#dynamic-data-type) 类型现在也作为独立特性转为生产可用。它们支撑着我们的 JSON 实现，并为将来支持 XML、YAML 等半结构化格式铺平了道路。

我们迫不及待想看到你用它做出什么。去试试吧——如果你好奇 ClickHouse 里 JSON 接下来会往哪走，[看看我们的路线图](https://github.com/ClickHouse/ClickHouse/issues/68428)。

> 💡 **译注**：这里的「生产可用」不只是摘掉 experimental 标签。此前的 JSON 实现把整个文档当字符串存，读一个字段也要解析全文；新实现按路径把 JSON 拆成子列（真正的列式），于是「只读 `data.commit.record.text` 一列」就真的只读那一列，还能吃到主索引、跳数索引和压缩。这也解释了为什么 benchmark 里的差距是「数千倍」而不是「几倍」——省掉的是 io 与解析，不只是 CPU。

## 查询条件缓存

### 由 ZhongYuanKai 贡献

这个版本增加了[查询条件缓存](https://clickhouse.com/docs/operations/query-condition-cache)，它可以加速那些反复执行的查询——比如 dashboard 或可观测性场景——尤其是带有选择性 `WHERE` 条件、又享受不到主索引的查询。当同一个条件在不同查询间被复用时，效果尤其明显。

举例来说，下面的查询统计所有包含 pretzel（椒盐卷饼）emoji 的 [Bluesky](https://bsky.social/about) 帖子：

```sql
SELECT count()
FROM bluesky
WHERE (data.kind = 'commit')
  AND (data.commit.operation = 'create')
  AND (data.commit.collection = 'app.bsky.feed.post')
  AND (data.commit.record.text LIKE '%🥨%');
```

下面这个查询返回含 pretzel emoji 的帖子的热门语言分布：

```sql
SELECT
    arrayJoin(CAST(data.commit.record.langs, 'Array(String)')) AS language,
    count() AS count
FROM bluesky
WHERE (data.kind = 'commit')
  AND (data.commit.operation = 'create')
  AND (data.commit.collection = 'app.bsky.feed.post')
  AND (data.commit.record.text LIKE '%🥨%')
GROUP BY language
ORDER BY count DESC;
```

两个查询共享同一个谓词：

```sql
WHERE (data.kind = 'commit')
  AND (data.commit.operation = 'create')
  AND (data.commit.collection = 'app.bsky.feed.post')
  AND (data.commit.record.text LIKE '%🥨%')
```

有了查询条件缓存，第一个查询的扫描结果会被缓存，并被第二个查询复用——从而显著提速。
上面这些查询的结果、性能指标，以及查询条件缓存工作原理的深入剖析，都在我们的[专门博文](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)里。

## 外部数据的自动并行化

### 由 Konstantin Bogdanov 贡献

上一节我们看到，在查询已加载进 `MergeTree` 表的 BlueSky 数据集时，如何统计 pretzel emoji 的提及次数。现在我们来看看直接在 S3 上查询这份数据需要多久：

```sql
SELECT count()
FROM s3('https://clickhouse-public-datasets.s3.amazonaws.com/bluesky/file_{0001..0100}.json.gz', 'JSONAsObject')
WHERE (json.kind = 'commit')
AND (json.commit.operation = 'create')
AND (json.commit.collection = 'app.bsky.feed.post')
AND (json.commit.record.text LIKE '%🥨%')
SETTINGS
  input_format_allow_errors_num = 100,
  input_format_allow_errors_ratio = 1;
```

```text
┌─count()─┐
│      69 │
└─────────┘

1 row in set. Elapsed: 64.902 sec. Processed 100.00 million rows, 13.35 GB (1.54 million rows/s., 205.75 MB/s.)
Peak memory usage: 2.68 GiB.
```

刚刚超过 1 分钟！我有一个 10 节点的 ClickHouse Cloud 集群，可以用 `s3Cluster` 表函数把文件读取分散到所有节点上：

```sql
SELECT count()
FROM s3Cluster(default, 'https://clickhouse-public-datasets.s3.amazonaws.com/bluesky/file_{0001..0100}.json.gz', 'JSONAsObject')
WHERE (json.kind = 'commit')
AND (json.commit.operation = 'create')
AND (json.commit.collection = 'app.bsky.feed.post')
AND (json.commit.record.text LIKE '%🥨%')
SETTINGS
  input_format_allow_errors_num = 100,
  input_format_allow_errors_ratio = 1;
```

看看这要多久！

```text
┌─count()─┐
│      69 │
└─────────┘

1 row in set. Elapsed: 16.689 sec. Processed 100.00 million rows, 13.38 GB (5.99 million rows/s., 801.86 MB/s.)
Peak memory usage: 2.06 GiB.
```

时间缩短了 4 倍——不是完全线性，但也不算差！

像 [s3Cluster](https://clickhouse.com/docs/sql-reference/table-functions/s3Cluster)、[azureBlobStorageCluster](https://clickhouse.com/docs/sql-reference/table-functions/azureBlobStorageCluster)、[deltaLakeCluster](https://clickhouse.com/docs/sql-reference/table-functions/deltalakeCluster)、[icebergCluster](https://clickhouse.com/docs/sql-reference/table-functions/icebergCluster) 等 `…Cluster` 函数的分发方式与[并行副本](https://clickhouse.com/docs/deployment-guides/parallel-replicas)类似，但有一个关键区别：并行副本按 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing) 区间切分工作，而 `…Cluster` 函数是在**文件**级别切分。下图用上面这个示例查询做了说明：

![Blog-release-25.3.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_3_001_e098f3d404.png)

接受到查询的 initiator 服务器负责解析文件 glob 模式、连接其他所有服务器，并动态派发文件。其他服务器处理完手上的文件后，再向 initiator 索取新文件，如此反复，直到所有文件处理完毕。每台服务器按自身 CPU 核数开启 N 条并行流，读取并处理每个文件内的不同区间。随后所有局部结果被合并、流回 initiator，由它组装出最终结果。由于协调与合并局部结果的开销，加速比并不总是线性的。

从 25.3 起，你不再需要调用远程数据访问函数的 `…Cluster` 版本才能获得分布式处理。只要启用了并行副本，在集群中调用这些函数时，ClickHouse 会自动分发工作。

如果你不想要分布式处理，可以通过下面这个设置关掉它：

```sql
SET parallel_replicas_for_cluster_engines = 0;
```

> 💡 **译注**：文件级切分是这里加速比不线性的根因——100 个 gzip 文件分给 10 个节点，理想是每个节点 10 个，但文件大小、解压后行数分布不均，最后总会有节点提前干完再向 initiator 要活，尾部就出现等待。而 granule 级切分的粒度细得多，负载更容易摊平，代价是每个副本都要能访问同一份存储的元数据。另外注意 `input_format_allow_errors_num = 100`：公开数据集里混杂了格式错误的行，不设这个参数整个查询会直接失败。

## arraySymmetricDifference

### 由 Filipp Abapolov 贡献

ClickHouse 有一套非常丰富的数组函数，能解决各种问题。其中一类问题是：判断两个数组中有哪些元素只出现在其中一个数组里。

我们可以先算出数组的并集，再把同时出现在交集里的元素删掉：

```sql
WITH
    [1, 2, 3] AS a,
    [2, 3, 4] AS b
SELECT
    arrayUnion(a, b) AS union,
    arrayIntersect(a, b) AS intersect,
    arrayFilter(x -> (NOT has(intersect, x)), union) AS unionButNotIntersect;
```

这样能工作，但我们觉得如果能用一个函数搞定会更酷。于是有了 arraySymmetricDifference：

```sql
WITH
    [1, 2, 3] AS a,
    [2, 3, 4] AS b
SELECT
    arrayUnion(a, b) AS union,
    arrayIntersect(a, b) AS intersect,
    arrayFilter(x -> (NOT has(intersect, x)), union) AS unionNotIntersect,
    arraySymmetricDifference(a, b) AS symmetricDifference;
```

```text
┌─union─────┬─intersect─┬─unionNotIntersect─┬─symmetricDifference─┐
│ [3,2,1,4] │ [2,3]     │ [1,4]             │ [1,4]               │
└───────────┴───────────┴───────────────────┴─────────────────────┘
```

## estimateCompressionRatio

### 由 Tariq Almawash 贡献

这个版本新增的另一个函数是 `estimateCompressionRatio`，它可以评估对某一列施加不同压缩算法后的大致效果。

> 回忆一下 [Why is ClickHouse fast? 的数据压缩章节](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-data-compression)：ClickHouse 是在**列**级别压缩数据的。

我们可以在 [play.clickhouse.com](play.clickhouse.com) 上 `hits` 表的 `CounterID` 列上试试不同的压缩算法，看看效果：

```sql
SELECT round(estimateCompressionRatio('NONE')(CounterID)) AS none,
       round(estimateCompressionRatio('LZ4')(CounterID)) AS lz4,
       round(estimateCompressionRatio('ZSTD')(CounterID)) AS zstd,
       round(estimateCompressionRatio('ZSTD(3)')(CounterID)) AS zstd3,
       round(estimateCompressionRatio('GCD')(CounterID)) AS gcd,
       round(estimateCompressionRatio('Gorilla')(CounterID)) AS gorilla,
       round(estimateCompressionRatio('Gorilla, ZSTD')(CounterID)) AS mix
FROM hits
FORMAT PrettyMonoBlock;
```

查询输出如下：

```text
┏━━━━━━┳━━━━━┳━━━━━━┳━━━━━━━┳━━━━━┳━━━━━━━━━┳━━━━━━┓
┃ none ┃ lz4 ┃ zstd ┃ zstd3 ┃ gcd ┃ gorilla ┃  mix ┃
┡━━━━━━╇━━━━━╇━━━━━━╇━━━━━━━╇━━━━━╇━━━━━━━━━╇━━━━━━┩
│    1 │ 248 │ 4974 │  5110 │   1 │      32 │ 6682 │
└──────┴─────┴──────┴───────┴─────┴─────────┴──────┘
```

专用 codec（`GCD` 和 `Gorilla`）几乎没什么效果。更通用的 codec——`LZ4`，尤其是 `ZSTD`——则显著减少了占用空间。我们还可以调整 `ZSTD` 的级别，值越高压缩越强。压缩级别越高，压缩一个值耗时越长，写入操作的时间也就随之增加。

这个函数也可以用在尚未导入 ClickHouse 的数据上。下面的查询返回 S3 桶中一个 Amazon Reviews Parquet 文件的 schema：

```sql
DESCRIBE  s3(
  'https://datasets-documentation.s3.eu-west-3.amazonaws.com' ||
  '/amazon_reviews/amazon_reviews_2015.snappy.parquet'
)
SETTINGS describe_compact_output=1;
```

```text
┌─name──────────────┬─type─────────────┐
│ review_date       │ Nullable(UInt16) │
│ marketplace       │ Nullable(String) │
│ customer_id       │ Nullable(UInt64) │
│ review_id         │ Nullable(String) │
│ product_id        │ Nullable(String) │
│ product_parent    │ Nullable(UInt64) │
│ product_title     │ Nullable(String) │
│ product_category  │ Nullable(String) │
│ star_rating       │ Nullable(UInt8)  │
│ helpful_votes     │ Nullable(UInt32) │
│ total_votes       │ Nullable(UInt32) │
│ vine              │ Nullable(Bool)   │
│ verified_purchase │ Nullable(Bool)   │
│ review_headline   │ Nullable(String) │
│ review_body       │ Nullable(String) │
└───────────────────┴──────────────────┘
```

下面的查询计算 `product_category` 列的压缩比：

```sql
SELECT round(estimateCompressionRatio('NONE')(product_category)) AS none,
          round(estimateCompressionRatio('LZ4')(product_category)) AS lz4,
          round(estimateCompressionRatio('ZSTD')(product_category)) AS zstd
FROM
 s3(
  'https://datasets-documentation.s3.eu-west-3.amazonaws.com' ||
  '/amazon_reviews/amazon_reviews_2015.snappy.parquet'
);
```

```text
┌─none─┬─lz4─┬─zstd─┐
│    1 │ 227 │ 1750 │
└──────┴─────┴──────┘
```

我们还可以看看，如果把这些数据导入成另一种列类型，压缩效果会怎样：

```sql
SELECT round(estimateCompressionRatio('NONE')(product_category)) AS none,
          round(estimateCompressionRatio('LZ4')(product_category)) AS lz4,
          round(estimateCompressionRatio('ZSTD')(product_category)) AS zstd
FROM
 s3(
  'https://datasets-documentation.s3.eu-west-3.amazonaws.com' ||
  '/amazon_reviews/amazon_reviews_2015.snappy.parquet',
  'Parquet',
  'product_category LowCardinality(String)'
);
```

```text
┌─none─┬─lz4─┬─zstd─┐
│    1 │ 226 │ 1691 │
└──────┴─────┴──────┘
```

或者如果我们改变数据的排序顺序：

```sql
SELECT round(estimateCompressionRatio('NONE')(product_category)) AS none,
          round(estimateCompressionRatio('LZ4')(product_category)) AS lz4,
          round(estimateCompressionRatio('ZSTD')(product_category)) AS zstd
FROM (
  SELECT *
  FROM
   s3(
    'https://datasets-documentation.s3.eu-west-3.amazonaws.com' ||
    '/amazon_reviews/amazon_reviews_2015.snappy.parquet',
    'Parquet',
    'product_category LowCardinality(String)'
  )
  ORDER BY product_category
);
```

```text
┌─none─┬─lz4─┬─zstd─┐
│    1 │ 252 │ 7097 │
└──────┴─────┴──────┘
```

> 💡 **译注**：最后两组的对比值得细看。把 `product_category` 声明成 `LowCardinality(String)` 只让 ZSTD 从 1750 变成 1691，因为 `LowCardinality` 的收益主要在字典编码后减少内存占用与比较开销，而 ZSTD 本来就能把重复字符串压得很好；但加上 `ORDER BY product_category` 之后压缩比从 1691 跳到 7097——排序把相同取值聚到相邻位置，正是通用 codec 最擅长的模式。所以「换个 codec」往往不如「换排序键」有效，这也是 `estimateCompressionRatio` 最实用的用法：在建模阶段，不写数据也能量化排序键与类型的收益。

## 总结

- **数据湖接入变宽**：`DataLakeCatalog` 现在支持 `glue` 和 `unity` 两种 `catalog_type`，用一条 `CREATE DATABASE` 就能把外部 metastore 里的 Iceberg / Delta Lake 表映射成 ClickHouse 数据库。
- **JSON 正式转正**：新 JSON 类型、`Variant`、`Dynamic` 全部 production-ready；它的价值不只在「能存 JSON」，而在于半结构化数据也能得到真正的列式读取与索引加速。
- **重复谓词用缓存兜底**：查询条件缓存适合「同一组选择性 `WHERE` 被不同聚合反复执行」的模式（dashboard、可观测性），前提是条件本身能被复用，一次性查询无收益。
- **外部数据源不必再改函数名**：25.3 起集群中调用 `s3()` 等函数会自动按文件分发，`parallel_replicas_for_cluster_engines = 0` 可退回单节点行为；加速比受文件大小分布影响，不会线性。
- **压缩评估可以前移**：`estimateCompressionRatio` 能直接作用于 `s3()` 表函数，让「用哪个 codec、声明成什么类型、按什么排序」在导入前就能量化，而排序键的收益往往高于换 codec。
