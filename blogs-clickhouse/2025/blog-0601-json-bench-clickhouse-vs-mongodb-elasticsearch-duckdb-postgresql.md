# 十亿文档 JSON 挑战赛：ClickHouse vs. MongoDB、Elasticsearch 及其他

> 原文标题：The billion docs JSON Challenge: ClickHouse vs. MongoDB, Elasticsearch, and more
> 原文链接：https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql
> 发布日期：2025-01-28
> 原文作者：Tom Schreiber

---

## 核心要点

- 新基准 JSONBench 在 32 核 / 128 GB 的单机上，把**十亿条 Bluesky JSON 文档**分别灌进 ClickHouse、MongoDB、Elasticsearch、DuckDB、PostgreSQL，只测存储占用与 5 条典型分析查询。
- 存储：ClickHouse 用 `zstd` 只占 **99 GB**，比原始 JSON 文件 `zstd` 压缩后的 124 GB 还小 **20%**；MongoDB 158 GB（+40%）、Elasticsearch 220 GB（2 倍多）、DuckDB 472 GB（近 5 倍）、PostgreSQL 622 GB（6 倍多）。
- 查询①（全量 `count` 分组）：ClickHouse 冷跑 **405 ms**、热跑 **394 ms**，约 **每秒 25 亿条文档**；MongoDB 约 16 分钟（慢 **2500 倍**）、Elasticsearch 约 5 秒（12 倍）、DuckDB 与 PostgreSQL 各约 1 小时（**9000 倍**）。
- 查询②（`count_distinct`）：ClickHouse 11.85 s / 5.63 s，比 MongoDB 快 **3800 倍**、比 Elasticsearch 快 **8 倍**、比 DuckDB 快 **640 倍**、比 PostgreSQL 快 **5700 倍**。
- 差距的根因是存储模型：ClickHouse 把每个唯一 JSON 路径落成独立原生列、逐列压缩、路径可作主键排序；文档型/行式系统要么整条文档存，要么把 JSON 当字符串。
- 基准全程不调优、结果缓存每轮清空、只保留一个 JSON 字段列，五个系统同机同配置；但 MongoDB 开了覆盖索引扫描（结果属于下界），且允许装载率不完美（各系统装入 8 亿–10 亿条不等）。

## 导读

这篇是 ClickHouse 官方对「半结构化 JSON 该存哪儿」给出的一份可复现答卷。它把 Gunnar Morling 的 One Billion Row Challenge 换了个赛道：不比文本聚合，而比十亿条真实 JSON 文档的存储效率和分析查询延迟。文章前半部分是五个系统的 JSON 能力盘点——ClickHouse 的路径即列、MongoDB 的 BSON + 覆盖索引扫描、Elasticsearch 的 segment 里 `_source` 与 `doc_values` 的分工、DuckDB 把 JSON 当字符串、PostgreSQL 的 TOAST 压缩边界；后半部分是完整的基准方法论（不调优、清缓存、复合索引、允许近似装载率）与逐条查询的结果拆解。想判断自己的 JSON 工作负载该不该迁到列式引擎，或者只想搞清楚「为什么同样的 zstd、ClickHouse 还能比压缩文件更小」，这篇的两节机制说明比排名更有价值。

---

## 引言

差不多正好一年前，我们[接下了](https://clickhouse.com/blog/clickhouse-one-billion-row-challenge) Gunnar Morling 的 [One Billion Row Challenge](https://github.com/gunnarmorling/1brc)：测试一个十亿行的文本文件能被多快聚合出来。

现在，我们推出一个新挑战：**One Billion Documents JSON Challenge**，衡量数据库存储和聚合大规模半结构化 JSON 文档数据集的能力。

要应对这个挑战，我们需要一个高效的 JSON 实现。我们最近[深入介绍过](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)如何从零为 ClickHouse 打造一个强大的新 JSON 数据类型，并说明了为什么它是面向列式存储的最优 JSON 实现。

本文把 ClickHouse 的 JSON 实现与其他支持 JSON 的数据存储做对比。结果可能会让你意外。

为此我们开发了 [JSONBench](https://jsonbench.com/)——一个完全可复现的基准，把相同的 JSON 数据集加载进五个对 JSON 有一等支持的主流数据存储：

1. **ClickHouse**
2. **MongoDB**
3. **Elasticsearch**
4. **DuckDB**
5. **PostgreSQL**

JSONBench 评估的是加载后 JSON 数据集的存储大小，以及 5 条典型分析查询的查询性能。

下面是存储和查询十亿条 JSON 文档的[基准结果](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-results)预览。

* 相比 `MongoDB`，ClickHouse 的**存储效率高 40%**、**聚合快 2500 倍**。

![JSON-Benchmarks.001.png](https://clickhouse.com/uploads/JSON_Benchmarks_001_114bb1d888.png)

* 相比 `Elasticsearch`，ClickHouse 需要的**存储空间少一半**、**聚合快十倍**。

![JSON-Benchmarks.002.png](https://clickhouse.com/uploads/JSON_Benchmarks_002_b6533a4196.png)

* 相比 `DuckDB`，ClickHouse 需要的**磁盘空间少五倍、分析查询快九千倍**。

![JSON-Benchmarks.003.png](https://clickhouse.com/uploads/JSON_Benchmarks_003_c305e9705a.png)

* 相比 `PostgreSQL`，ClickHouse 使用的**磁盘空间少六倍**、分析查询**快九千倍**。

![JSON-Benchmarks.004.png](https://clickhouse.com/uploads/JSON_Benchmarks_004_a3be78fbff.png)

最后但同样重要：即便是用同样的压缩算法，ClickHouse 存储 JSON 文档也比把同样的文档存成 `磁盘上的压缩文件` **紧凑 20%**。

![JSON-Benchmarks.005.png](https://clickhouse.com/uploads/JSON_Benchmarks_005_a59ea54096.png)

本文余下部分会先描述测试用的 JSON 数据集，并简要概览每个候选系统的 JSON 能力（如果对这些技术细节不感兴趣，可以随时[跳过](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-setup)）。然后说明基准的搭建、查询与方法论。最后给出并分析[基准结果](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-results)。

## JSON 数据集——十亿条 Bluesky 事件

我们的测试 JSON 数据集来自社交媒体平台 [Bluesky](https://bsky.social/about) 抓取的事件流。在另一篇文章里，我们详细讲了[如何用 Bluesky API 取数](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#reading-bluesky-data)。数据天然就是 JSON 文档格式，每条文档[代表](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#sampling-the-data)一个具体的 [Bluesky 事件](https://github.com/bluesky-social/jetstream?tab=readme-ov-file#example-events)（例如 `post`、`like`、`repost` 等）。

基准把下面 8 个 Bluesky 事件数据集（下图中 ① 到 ⑧）分别加载进每个候选系统：

![JSON-Benchmarks.006.png](https://clickhouse.com/uploads/JSON_Benchmarks_006_028b4d7bcb.png)

## 参评系统

本节概览各参评系统的 JSON 能力、数据压缩手段和查询加速特性（如索引与缓存）。理解这些技术细节，有助于看清我们是如何配置每个系统、以保证基准公平准确的。

> 如果你对这些细节不感兴趣，可以[跳过](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-setup)本节。

### ClickHouse

ClickHouse 是一个列式分析数据库。本文把它与其他候选做对比，是为了凸显它在处理 JSON 数据上的出色能力。

#### JSON 支持

我们最近为 ClickHouse [构建](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)了一个强大的新 JSON 数据类型，具备真正的列式存储、支持动态变化的数据结构而[无需](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-2-dynamically-changing-data-without-type-unification)类型统一，并且能非常快地查询单个 JSON 路径。

#### JSON 存储

ClickHouse 把每个唯一 JSON 路径的值[存成原生列](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#traditional-data-storage-in-clickhouse)，从而实现高压缩比，并且正如本文将要演示的，保持与经典类型相同的[高查询性能](https://benchmark.clickhouse.com/)：

![JSON-Benchmarks.007.png](https://clickhouse.com/uploads/JSON_Benchmarks_007_6ec81b11c0.png)

上图勾勒了每个唯一 JSON 路径的值如何在磁盘上落入独立的（高度压缩的）列文件（位于一个[数据 part](https://clickhouse.com/docs/en/parts#what-are-table-parts-in-clickhouse) 内）。这些列可以被独立访问，从而把只引用少量 JSON 路径的查询产生的无谓 I/O 降到最低。

> 💡 **译注**：为什么「路径即列」能同时赢下压缩率和查询速度？列式存储的压缩效果取决于同一列内相邻值的相似程度——把 `commit.collection` 的上亿个值排在一起，`post`/`like`/`repost` 这种低基数文本会被压到几乎不占空间；而把整条 JSON 文档作为一行，字段随机交错，压缩器只能在很短的窗口里找重复。查询侧的道理是对称的：一条只要 `kind` 和 `did` 的聚合，在列式布局下只需读这两个列文件的对应 granule，其余几十个路径的字节根本不产生 I/O；文档型存储则必须把每条文档读出来、解析、再丢弃无用字段。这也解释了为什么 ClickHouse 的落盘（99 GB）能比同算法的 `zstd` 压缩文件（124 GB）还小：压缩文件是按文档流式压的，而 ClickHouse 是先按列重组再逐列压。

#### 数据排序与压缩

ClickHouse 的 JSON 类型允许把 JSON 路径用作[主键](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes)列。这保证了写入的 JSON 文档在每个 table part 内、在磁盘上按这些路径的值[有序](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)存放。此外，ClickHouse 会生成[稀疏主索引](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#introduction)，自动[加速](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)那些按这些主键列做过滤的查询：

![JSON-Benchmarks.008.png](https://clickhouse.com/uploads/JSON_Benchmarks_008_3e7fba21fe.png)

用 JSON 子列作主键列，能让相似数据在每个列文件内更好地聚在一起，从而[提高](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#optimal-compression-ratio-of-data-files)这些列文件的压缩率——前提是主键列按基数升序[排列](https://clickhouse.com/docs/en/guides/best-practices/sparse-primary-indexes#optimal-compression-ratio-of-data-files)。磁盘上的数据有序还[能](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes#utilize-indexes-for-preventing-resorting-and-enabling-short-circuiting)避免重排序，并在查询的搜索排序与物理数据顺序一致时短路。

#### 灵活的压缩选项

默认情况下，ClickHouse 在自管版本里对每个数据列文件逐个、按[块](https://clickhouse.com/docs/en/data-compression/compression-modes#block)应用 `lz4` 压缩，在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里则用 `zstd`。

也可以[在](https://clickhouse.com/docs/en/sql-reference/statements/create/table#column_compression_codec) `CREATE TABLE` 查询里为单个列定义压缩编解码器。ClickHouse 支持[通用](https://clickhouse.com/docs/en/sql-reference/statements/create/table#general-purpose-codecs)、[专用](https://clickhouse.com/docs/en/sql-reference/statements/create/table#specialized-codecs)和[加密](https://clickhouse.com/docs/en/sql-reference/statements/create/table#encryption-codecs)编解码器，它们还可以[串联](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)使用。

对于 JSON 类型，ClickHouse 目前支持对整个 JSON 字段定义编解码器（例如[这里](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/ddl_zstd.sql#L8)我们把编解码器从默认的 `lz4` 改成 `zstd`）。我们[计划](https://github.com/ClickHouse/ClickHouse/issues/68428)支持按 JSON 路径指定编解码器。

#### 灵活的 JSON 格式选项

ClickHouse 支持[20 多种不同的 JSON 格式](https://clickhouse.com/docs/en/interfaces/formats)用于写入数据和返回查询结果。

#### 查询处理

由于 ClickHouse 在[基准结果](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-results)中的出色表现，我们在这里简要解释它如何处理基于 JSON 数据的查询。

如前所述，ClickHouse 存储每个唯一 JSON 路径的值的方式与传统数据类型（如整数）类似，从而能对 JSON 数据做[高性能聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#high-performance-aggregations-in-clickhouse)。

ClickHouse 是为互联网规模的分析[设计](https://youtu.be/ZOZQCQEtrz8?si=XrQ-vMDiHEsgsrYq&t=103)的，它通过把 [90 多个](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)内置聚合函数充分并行化，用满可用资源来高效过滤和聚合数据。这个思路可以用 `avg` 聚合函数来说明：

![JSON-Benchmarks.009.png](https://clickhouse.com/uploads/JSON_Benchmarks_009_d2d2163ae6.png)

上图展示了 ClickHouse ① 如何处理一个引用两个 JSON 路径 `c.a` 和 `c.b` 的 `avg` 聚合查询。ClickHouse 只使用对应的数据列 `a.bin` 和 `b.bin`，在单台服务器的 `N` 个 CPU 核上并行处理 `N` 个不重叠的数据区间。这些数据区间与分组键无关，并被[动态均衡](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)以优化负载分配。这种并行化之所以可行，是因为使用了[部分聚合状态](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)。

在针对 ClickHouse 的基准中，我们还[跟踪](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/physical_query_plans.sh)了[物理执行计划](https://youtu.be/hP6G2Nlz_cA)，以此窥探这种并行化方式。例如在[这里](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_physical_query_plans/_m6i.8xlarge_bluesky_1000m_zstd.physical_query_plans#L15)，你可以看到 ClickHouse 如何在 32 核的[测试机](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#hardware-and-operating-system)上用 32 条并行执行通道处理[基准查询 ①](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L2)的全数据集聚合。

#### 多节点并行化

虽然本文的基准只关注单节点性能，但为了完整起见值得说明：如果一个聚合查询的 JSON 源数据分布在多个节点上（以表分片的形式），ClickHouse 会无缝地把聚合函数并行化到所有节点上的[全部](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)可用 CPU 核：

![JSON-Benchmarks.010.png](https://clickhouse.com/uploads/JSON_Benchmarks_010_777404b2fb.png)

#### 缓存

执行查询时，ClickHouse 会[使用](https://www.youtube.com/watch?v=-N6N-WKEiLs)各种[内置缓存](https://clickhouse.com/docs/en/operations/caches)，以及操作系统的页缓存。例如，ClickHouse 提供了[查询结果缓存](https://clickhouse.com/docs/en/operations/query-cache)，尽管它[默认关闭](https://clickhouse.com/docs/en/operations/settings/settings#use_query_cache)。

### MongoDB

[MongoDB](https://www.mongodb.com/) 是最知名的 [JSON 数据库](https://clickhouse.com/engineering-resources/json-database)之一。

#### JSON 支持

MongoDB 把全部数据原生存为 [BSON](https://www.mongodb.com/resources/basics/json-and-bson) 文档集合，BSON [是](https://en.wikipedia.org/wiki/BSON) JSON 文档的二进制表示。

#### JSON 存储

MongoDB 的默认存储引擎 [WiredTiger](https://www.mongodb.com/docs/manual/core/wiredtiger/#wiredtiger-storage-engine) 把磁盘上的数据组织成块，这些块[代表](https://source.wiredtiger.com/11.0.0/arch-data-file.html) [B-Tree](https://en.wikipedia.org/wiki/B-tree) 的页。根节点和内部节点存键与指向其他节点的引用，叶子节点存放已存 BSON 文档的数据块：

![JSON-Benchmarks.011.png](https://clickhouse.com/uploads/JSON_Benchmarks_011_1c3970b491.png)

MongoDB 允许用户在 JSON 路径上建二级[索引](https://www.mongodb.com/docs/manual/indexes/#details)，以加速按这些路径过滤的查询。这些索引[被](https://www.slideshare.net/slideshow/mongodb-days-uk-indexing-and-performance-tuning/54794973#2)组织成 B-Tree，每个条目对应一条写入的 JSON 文档，并存放被索引 JSON 路径的值。这些索引被加载进内存，让查询规划器能[快速](https://www.slideshare.net/slideshow/mongodb-days-uk-indexing-and-performance-tuning/54794973#2)遍历树定位匹配文档，随后再从磁盘加载这些文档进行处理。

#### 覆盖索引扫描

如果查询只引用被索引的 JSON 路径，MongoDB 可以完全用内存中的 B-Tree 索引满足它，而不必从磁盘加载文档。这种被称为[覆盖索引扫描](https://www.slideshare.net/slideshow/mongodb-days-uk-indexing-and-performance-tuning/54794973#2)的优化，由[覆盖查询](https://www.mongodb.com/docs/manual/core/query-optimization/#covered-query)触发：

![JSON-Benchmarks.012.png](https://clickhouse.com/uploads/JSON_Benchmarks_012_ac6786dc13.png)

> 我们在 MongoDB 上的全部 5 条基准查询都是覆盖查询。原因是我们为所有集合[创建](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/ddl_zstd.js#L6)的[默认复合索引](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#some-json-paths-can-be-used-for-indexes-and-data-sorting)包含了查询所需的每一个字段。为了遵循[最佳实践](https://www.mongodb.com/docs/manual/core/query-optimization/#performance)，我们还显式[开启](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#no-tuning)了覆盖索引扫描。

你可以通过查看[查询执行计划](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_index_usage)来确认这一点。例如，针对十亿文档集合的查询[显示](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_index_usage/_m6i.8xlarge_bluesky_1000m_zstd.index_usage)只有 `IXSCAN` 阶段，没有 `COLLSCAN` 或 `FETCH` [阶段](https://www.mongodb.com/docs/manual/reference/explain-results/#explain-output-structure)。相比之下，[更早的计划](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/_index_usage)——在开启覆盖索引扫描之前——[包含](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/_index_usage/_m6i.8xlarge_bluesky_1000m_zstd.index_usage) `COLLSCAN` 或 `FETCH`，说明当时文档确实是从磁盘加载的。

这种方法依赖索引能放进内存。在我们那台有 128 GB 内存的[测试机](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#hardware-and-operating-system)上，最大数据集对应的 [27 GB 索引](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L20)轻松装得下。不过在[分片部署](https://www.mongodb.com/docs/manual/sharding/)中，覆盖索引扫描要求索引[包含](https://www.mongodb.com/docs/manual/core/query-optimization/#restrictions-on-sharded-collection)分片键。

#### 数据压缩

WiredTiger 默认对集合使用 [snappy](https://google.github.io/snappy/) 库做块压缩，对 B-Tree 索引使用[前缀压缩](https://www.mongodb.com/docs/manual/reference/glossary/#std-term-prefix-compression)。也可以为集合启用 `zstd` 压缩以获得更高的压缩率。

#### 数据排序

MongoDB 支持[聚簇集合](https://www.mongodb.com/docs/manual/core/clustered-collections/)，它会按指定的[聚簇索引](https://www.mongodb.com/docs/manual/reference/method/db.createCollection/#std-label-db.createCollection.clusteredIndex)顺序存放文档，有助于把相似数据聚在一起、改善压缩。但由于聚簇索引键[必须](https://www.mongodb.com/docs/manual/core/clustered-collections/#set-your-own-clustered-index-key-values)唯一，且最大只能 8 MB，我们的测试数据用不了它。

#### 缓存

MongoDB 同时依赖 [WiredTiger 内部缓存](https://www.mongodb.com/docs/manual/core/wiredtiger/#memory-use)和操作系统页缓存，但没有查询结果缓存。WiredTiger 缓存存放最近访问的数据与索引，独立于 OS 页缓存运作。默认大小[设为](https://www.mongodb.com/docs/manual/core/wiredtiger/#memory-use)可用内存的 50% 减去 1 GB。这个缓存只能通过重启 MongoDB 服务来清空。

#### 局限

我们 [Bluesky 测试数据](https://clickhouse.com/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#the-json-dataset---a-billion-bluesky-events)里的 `time_us` JSON 路径存放微秒精度的时间戳。MongoDB 目前只支持[毫秒](https://www.mongodb.com/docs/manual/reference/method/Date/#behavior)精度，而 ClickHouse 能处理[纳秒](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64)。

另外，MongoDB 的聚合框架没有内置 `COUNT DISTINCT` 算子。作为变通，我们在基准[查询 ②](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L31)里用了效率较低的 [$addToSet](https://www.mongodb.com/docs/manual/reference/operator/aggregation/addToSet/)。

### Elasticsearch

[Elasticsearch](https://www.elastic.co/elasticsearch) 是一个基于 JSON 的搜索与分析引擎。

#### JSON 支持

Elasticsearch [接收](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-index_.html)的所有写入数据，原生形式就是 JSON 文档。

#### JSON 存储与数据压缩

写入 Elasticsearch 的 JSON 数据会被索引并存入[各种](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#logical-and-physical-on-disk-data-structures)针对特定访问模式优化的数据结构。这些结构位于一个 [segment](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#logical-and-physical-on-disk-data-structures) 内——它是 [Lucene](https://lucene.apache.org/) 的核心索引单元，而 Lucene 正是为 Elasticsearch 的搜索与分析能力提供支撑的 Java 库：

![JSON-Benchmarks.013.png](https://clickhouse.com/uploads/JSON_Benchmarks_013_0c4a7cf1a0.png)

① [Stored fields](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-store.html) 充当文档存储，用于在查询响应里返回字段的原始值。默认情况下它们还会存 ② [_source](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html)，其中包含写入时的原始 JSON 文档。Stored fields 用 [index.codec](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules.html) 设置指定的算法压缩——默认 `lz4`，或选 `zstd` 以获得更高压缩率（代价是性能下降）。

③ [Doc_values](https://www.elastic.co/guide/en/elasticsearch/reference/current/doc-values.html) 把写入的 JSON 文档里的值存放在面向列的磁盘结构中，针对聚合与排序这类分析查询做过优化。注意 `doc_values` 并没有用 `lz4` 或 `zstd` 压缩。相反，每一列都[会](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/codecs/lucene90/Lucene90DocValuesFormat.html)根据该列值的数据类型、基数等，用专门的编解码器单独编码。

在[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#logical-and-physical-on-disk-data-structures)，我们更详细地描述了 Lucene segment 的其他数据结构，比如 ④ `inverted index`、⑤ `Bkd-trees` 和 ⑥ `HNSW graphs`。

#### `_source` 的作用

在 Elasticsearch OSS 中，`_source` 字段对[重建索引](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html)、把索引[升级](https://www.elastic.co/guide/en/elasticsearch/reference/current/setup-upgrade.html#upgrade-index-compatibility)到新的大版本这类操作是必需的，对需要返回原始文档的查询也有用。禁用 `_source` 能显著降低磁盘占用，但会失去这些能力。

在 Elasticsearch 企业版中，[synthetic _source](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html#synthetic-source) 特性允许按需从其他 Lucene 数据结构重建 `_source`。

我们的[基准查询](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-queries)使用 `doc_values` 而不需要 `_source`，因为它们返回的是聚合值而不是原始文档。因此我们通过禁用 `_source` 来模拟 `synthetic _source` 带来的存储节省。作为对比，我们也在 `_source` 开启、各种压缩级别下做了测试。

#### 为公平的存储对比配置 Elasticsearch

如前所述，Elasticsearch 会把数据索引并存入各种针对特定访问模式优化的结构。由于我们的基准聚焦数据聚合，我们把 Elasticsearch 配置成最贴合这个用例：

* **最小化倒排索引体积**：我们把所有字符串都[映射](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L53)成 [keyword](https://www.elastic.co/guide/en/elasticsearch/reference/current/keyword.html) 类型，从而关掉全文检索。这样做仍然能对我们的基准查询做有效过滤，同时也填充 `doc_values` 以支持高效聚合。

* **日期字段映射**：写入文档的日期字段被[映射](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L79)为 Elasticsearch 的 date 类型，从而[利用](https://www.elastic.co/blog/numeric-and-date-ranges-in-elasticsearch-just-another-brick-in-the-wall) Lucene 的 [Bkd](https://users.cs.duke.edu/~pankaj/publications/papers/bkd-sstd.pdf) 树做日期范围查询。

* **减少存储开销**：我们[禁用](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/filebeat.yml#L82)了所有 meta 字段，确保只存写入的 JSON 数据里的字段。存储大小是在禁用 `_source` 下测的，以模拟 synthetic `_source`。

* **索引排序**：我们[开启](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_source_best_compression.json#L28)了索引排序，所用字段与 [ClickHouse 的排序键](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/ddl_zstd.sql#L10)相同，以优化数据压缩和查询性能。

* **单节点优化**：由于我们在单节点上运行 Elasticsearch，副本被[关闭](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L44)。

* **优化 rollover 与 merge**：我们针对索引 rollover 和 merge [应用](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/ilm.json#L7)了[最佳实践](https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html#shard-size-recommendation)。

下一张图总结了我们对 Elasticsearch 数据结构的基准配置：

![JSON-Benchmarks.014.png](https://clickhouse.com/uploads/JSON_Benchmarks_014_16218543f4.png)

注意，禁用 `_source` 实际上让 `index.codec` 设置失效了。选 `lz4` 还是 `zstd` 都不重要，因为没有可供这些算法压缩的数据。

#### 数据排序

为了[提高](https://www.elastic.co/guide/en/elasticsearch/reference/current/tune-for-disk-usage.html#_use_index_sorting_to_colocate_similar_documents) `stored fields` 和 `doc_values` 的压缩率，Elasticsearch 允许在压缩前可选地配置磁盘上的[数据排序](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-index-sorting.html)。与 ClickHouse 类似，这种排序也通过[启用](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#on-disk-data-ordering)提前终止来提升查询性能。

#### 缓存

Elasticsearch [使用](https://www.elastic.co/blog/elasticsearch-caching-deep-dive-boosting-query-speed-one-cache-at-a-time)操作系统页缓存，外加两种查询结果缓存：分片级的 [request cache](https://www.elastic.co/guide/en/elasticsearch/reference/current/shard-request-cache.html) 和 segment 级的 [query cache](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-cache.html)。

此外，Elasticsearch 的所有查询都在 Java JVM 内执行，启动时通常分配可用物理内存的一半，[上限](https://www.elastic.co/guide/en/elasticsearch/guide/current/heap-sizing.html#compressed_oops)是 32 GB 堆。这个上限是为了让[对象指针](https://docs.oracle.com/javase/7/docs/technotes/guides/vm/performance-enhancements-7.html#compressedOop)更省内存。超出该上限的剩余物理内存，则被间接用于在操作系统页缓存里缓存从磁盘读取的数据。

#### 局限

大规模数据分析与可观测性场景中[常见](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#count-aggregations-in-clickhouse-and-elasticsearch)的查询负载，几乎总是对数十亿行表做 `count(*)` 和 `count_distinct(...)` 聚合。

为了反映真实场景，我们的[基准查询](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-queries)大多包含 `count(*)` 聚合，其中`查询 ②` 还包含一个 `count_distinct(...)` 聚合。

在 Elasticsearch 里，当数据跨多个[分片](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#elasticsearch)时，`count(*)` 聚合是[近似](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#elasticsearch)的。类似地，ES|QL 的 [COUNT_DISTINCT](https://www.elastic.co/guide/en/elasticsearch/reference/current/esql-functions-operators.html#esql-count_distinct) 聚合函数也是近似的，依赖 [HyperLogLog++](https://static.googleusercontent.com/media/research.google.com/fr//pubs/archive/40671.pdf) 算法。

相比之下，ClickHouse 对 `count(*)` 聚合给出完全精确的结果。此外，ClickHouse 的 `count_distinct(...)` 函数同时提供[近似](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniq#agg_function-uniq)和[精确](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniqexact)两种版本。对`查询 ②`，我们选了精确版以保证准确性。

我们 [Bluesky 测试数据集](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#the-json-dataset---a-billion-bluesky-events)里的 `time_us` JSON 路径存放微秒精度的时间戳。虽然 Elasticsearch 支持用 [date_nanos](https://www.elastic.co/guide/en/elasticsearch/reference/current/date_nanos.html) 类型存这类时间戳，但它的 ES|QL [日期与时间函数](https://www.elastic.co/guide/en/elasticsearch/reference/current/esql-functions-operators.html)只支持[毫秒](https://www.elastic.co/guide/en/elasticsearch/reference/current/date.html)精度的 `date` 类型。作为变通，我们在 Elasticsearch 里把 `time_us` [存成](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/filebeat.yml#L88)精度降级的 `date` 类型。

ClickHouse 的[日期与时间函数](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions)能处理纳秒精度的时间戳。

### DuckDB

[DuckDB](https://duckdb.org/) 是一个面向单节点环境的列式分析数据库。

#### JSON 支持

DuckDB 在 2022 年通过 [JSON 逻辑类型](https://duckdb.org/docs/data/json/json_type.html)引入了 JSON 支持。

#### JSON 存储

DuckDB [是](https://www.youtube.com/watch?v=bZOvAKGkzpQ)一个[列式数据库](https://clickhouse.com/engineering-resources/what-is-columnar-database)。但与 ClickHouse 不同，DuckDB 存储 JSON 数据的方式不一样。在含 JSON 列的 DuckDB 表里，写入的 JSON 文档被存成普通字符串，而不是被分解或针对列式存储优化：

![JSON-Benchmarks.015.png](https://clickhouse.com/uploads/JSON_Benchmarks_015_08bf8f39b1.png)

DuckDB 会自动为通用数据类型列[创建](https://duckdb.org/docs/guides/performance/indexing.html)[min-max 索引](https://en.wikipedia.org/wiki/Block_Range_Index)，为每个 [row group](https://duckdb.org/docs/guides/performance/how_to_tune_workloads.html#the-effect-of-row-groups-on-parallelism) 存最小值和最大值，以加速过滤与聚合查询。

它[还](https://duckdb.org/docs/guides/performance/indexing.html#art-indexes)会为带 `PRIMARY KEY`、`FOREIGN KEY` 或 `UNIQUE` 约束的列生成[自适应基数树（ART）](https://db.in.tum.de/~leis/papers/ART.pdf)索引。ART 索引可以显式加到其他列上，但有[限制](https://duckdb.org/docs/guides/performance/indexing.html#art-indexes)：它们会存一份数据的二级副本，且只对点查或针对约 0.1% 及更少行的高选择性过滤有效。

#### 数据压缩

DuckDB 会根据类型、基数等因素，自动对列数据[应用](https://duckdb.org/docs/internals/storage.html#compression)[轻量级压缩算法](https://duckdb.org/2022/10/28/lightweight-compression.html)。

#### 数据排序

DuckDB 文档[建议](https://duckdb.org/docs/guides/performance/indexing.html#the-effect-of-ordering-on-zonemaps)在插入时对数据预排序，把相似值聚在一起，以提高压缩率并增强 min-max 索引的[有效性](https://duckdb.org/docs/guides/performance/indexing.html#the-effect-of-ordering-on-zonemaps)。不过 DuckDB 不提供自动数据排序。

#### 缓存

DuckDB 依赖操作系统页缓存，以及它自己的[缓冲区管理器](https://duckdb.org/2024/07/09/memory-management.html)来缓存持久化存储中的页。

### PostgreSQL

[PostgreSQL](https://www.postgresql.org/) 是一个久经考验的[面向行](https://clickhouse.com/engineering-resources/what-is-columnar-database#row-based-vs-column-based)的关系数据库，对 JSON 有一等支持。我们选它作为行式系统的代表，以对比它与 ClickHouse、DuckDB 这类现代列式数据库在性能和存储上的差异。话说回来，PostgreSQL 并非为 JSONBench 测试的这种大规模分析负载设计的，在这个语境下与其他系统并不构成直接竞争。

#### JSON 支持

PostgreSQL 通过 JSON 和 JSONB 数据类型原生支持 JSON 数据。

[JSON 类型](https://www.postgresql.org/docs/current/datatype-json.html)在 PostgreSQL 9.2（2012 年）引入，它把 JSON 文档存成文本，处理函数每次执行都要重新解析文档——[类似](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#duckdb)于 DuckDB 现在的 JSON 逻辑类型。

2014 年，PostgreSQL 9.4 引入了 [JSONB 类型](https://www.postgresql.org/docs/current/datatype-json.html)，它使用类似 MongoDB BSON 的分解式二进制格式。由于性能和功能都更好，JSONB 现在是 PostgreSQL 中处理 JSON 数据的[推荐](https://www.postgresql.org/docs/current/datatype-json.html)选项。

#### JSON 存储

PostgreSQL [是](https://www.postgresql.org/docs/8.1/storage.html)一个[行式](https://clickhouse.com/engineering-resources/what-is-columnar-database#row-based-vs-column-based)数据存储，因此它把写入的 JSON 文档以 JSONB 元组的形式顺序存放在磁盘上：

![JSON-Benchmarks.016.png](https://clickhouse.com/uploads/JSON_Benchmarks_016_3b37162b4d.png)

用户可以在特定 JSON 路径上[创建](https://www.postgresql.org/docs/current/sql-createindex.html)二级索引，加速按这些路径过滤的查询。默认情况下，PostgreSQL 会创建 B-Tree 索引数据结构，为每条写入的 JSON 文档保留一个条目，每个 B-Tree 条目存放对应文档里被索引 JSON 路径的值。

#### 仅索引扫描

PostgreSQL 支持用 B-tree 索引做[仅索引扫描](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)，[类似](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#covered-index-scans) MongoDB，适用于只引用索引中已存 JSON 路径的查询。但这个优化不是自动生效的，它[取决于](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)表数据是否稳定、行是否在表的 `visibility map` 中被标记为可见。这允许直接从索引读取数据，而不必回主表做额外检查。

想确认 PostgreSQL 的查询规划器是否对特定基准查询用了仅索引扫描，可以查看我们为 PostgreSQL 跟踪的[查询执行计划](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_index_usage)。

#### 数据压缩

PostgreSQL 把数据按行存在磁盘上 8 KB 的[页](https://en.m.wikipedia.org/wiki/Page_(computer_memory))里，目标是让每页填满元组。为了最优存储，元组最好控制在 2 KB 以内。任何超过 2 KB 的元组都会经 [TOAST](https://www.postgresql.org/docs/current/storage-toast.html) 处理，由它[压缩](https://www.postgresql.org/docs/17/sql-createtable.html#SQL-CREATETABLE-PARMS-COMPRESSION)并把数据切成更小的块。被 TOAST 的元组支持的压缩方法[包括](https://www.postgresql.org/docs/17/sql-createtable.html#SQL-CREATETABLE-PARMS-COMPRESSION) `pglz` 和 `lz4`，而 2 KB 以内的元组保持不压缩。

#### 数据排序

PostgreSQL 支持[聚簇表](https://www.postgresql.org/docs/current/sql-cluster.html)，数据按某个索引的元组顺序做物理重排。但与 ClickHouse 和 Elasticsearch 不同，PostgreSQL 的压缩率不会因表数据有序而提高。原因如上所述：压缩是按元组应用的（只针对大于 2 KB 的元组），与数据顺序无关。此外，PostgreSQL 的行式存储无法把相似数据在列内聚起来——而后者本可以通过把相似值分组来提升压缩。

#### 缓存

PostgreSQL 用内部缓存加速数据访问，包括缓存[查询执行计划](https://www.postgresql.org/docs/current/plpgsql-implementation.html#PLPGSQL-PLAN-CACHING)和[频繁访问的表与索引数据块](https://www.postgresql.org/docs/current/pgbuffercache.html)。与其他基准候选一样，它也利用操作系统页缓存。不过 PostgreSQL 没有专门用于查询结果的缓存。

## 基准搭建

受 [ClickBench](https://benchmark.clickhouse.com/) 启发，我们创建了 [JSONBench](https://jsonbench.com/)——一个完全可复现的基准，你可以在自己的机器上几分钟内搭好并跑起来。详细说明[在这里](https://github.com/ClickHouse/JSONBench/?tab=readme-ov-file#usage)。

### 硬件与操作系统

作为每个基准候选的测试机，我们使用了一台专用的 AWS EC2 **m6i.8xlarge** 实例，**32 个 CPU 核**、**128 GB 内存**、**10 TB gp3 卷**，运行 **Ubuntu Linux 24.04 LTS**。

### 参评系统版本

我们基准了以下对 JSON 有一等支持的 OSS 版本：

* ClickHouse 25.1.1
* MongoDB 8.0.3
* Elasticsearch 8.17.0
* DuckDB 1.1.3
* PostgreSQL 16.6

### 测量项

我们的基准同时评估**存储大小**和**查询性能**，对每个系统分别测试其**默认数据压缩**设置和**最佳可用压缩**选项。

取决于候选系统的自省能力，我们还跟踪：

* **索引的存储大小**
    * [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L19) 示例
    * [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L19) 示例
    * [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L19) 示例

* **不含索引的纯数据存储大小**
    * [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L17) 示例
    * [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L17) 示例
    * [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L17) 示例

* **总存储大小**（数据 + 索引）
    * [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L15) 示例
    * [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L15) 示例
    * [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L15) 示例
    * [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L15) 示例
    * [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L15) 示例

* **所有查询的查询执行计划**（用于窥探**索引使用**等）
    * ClickHouse [逻辑计划](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_index_usage)、[物理计划](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_physical_query_plans) 示例
    * [MongoDB](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_index_usage) 示例
    * [DuckDB](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_physical_query_plans) 示例
    * [PostgreSQL](https://github.com/ClickHouse/JSONBench/tree/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_index_usage) 示例

* **每条查询的峰值内存使用**
    * [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L36) 示例

## 基准查询

对每个基准候选，我们测试 5 条典型分析查询在[8 个配置好的数据集](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#the-json-dataset---a-billion-bluesky-events)上顺序执行的[冷热性能](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#cold-and-hot-query-runtimes)。

我们为 ClickHouse、DuckDB 和 PostgreSQL 用 SQL 编写了这些查询，为 MongoDB 用了等价的[聚合管道](https://www.mongodb.com/docs/manual/aggregation/#std-label-aggregation-pipeline-intro)查询，为 Elasticsearch 用了等价的 [ES|QL](https://www.elastic.co/guide/en/elasticsearch/reference/current/esql.html) 查询。作为这些查询确实等价的证据，我们还附上了在 100 万条 JSON 文档数据集上运行这些查询的结果链接（因为 100 万条 JSON 文档的[数据质量](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#approximate-dataset-counts-are-allowed)在[所有系统上都是 100%](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwIiwibWV0cmljIjoicXVhbGl0eSIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)）。

#### 查询 ① - Bluesky 事件类型 Top 榜

* [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L2) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L2)
* [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L2) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_query_results/_m6i.8xlarge_bluesky_1m_snappy.query_results#L2)
* [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/queries_formatted.txt#L1) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/_query_results/_m6i.8xlarge_bluesky-no_source_best_compression-1m.query_results#L2)
* [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/queries_formatted.sql#L2) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_query_results/_m6i.8xlarge_bluesky_1m.query_results#L2)
* [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/queries_formatted.sql#L2) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L2)

#### 查询 ② - Bluesky 事件类型 Top 榜，附每种事件类型的去重用户数

* [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L12) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L22)
* [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L17) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_query_results/_m6i.8xlarge_bluesky_1m_snappy.query_results#L67)
* [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/queries_formatted.txt#L10) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/_query_results/_m6i.8xlarge_bluesky-no_source_best_compression-1m.query_results#L23)
* [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/queries_formatted.sql#L12) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_query_results/_m6i.8xlarge_bluesky_1m.query_results#L27)
* [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/queries_formatted.sql#L12) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L24)

#### 查询 ③ - 人们什么时候用 Bluesky

* [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L25) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L40)
* [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L47) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_query_results/_m6i.8xlarge_bluesky_1m_snappy.query_results#L150)
* [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/queries_formatted.txt#L20) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/_query_results/_m6i.8xlarge_bluesky-no_source_best_compression-1m.query_results#L42)
* [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/queries_formatted.sql#L25) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_query_results/_m6i.8xlarge_bluesky_1m.query_results#L50)
* [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/queries_formatted.sql#L25) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L44)

#### 查询 ④ - 发帖最资深的三位

* [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L39) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L48)
* [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L85) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_query_results/_m6i.8xlarge_bluesky_1m_snappy.query_results#L176)
* [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/queries_formatted.txt#L30) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/_query_results/_m6i.8xlarge_bluesky-no_source_best_compression-1m.query_results#L51)
* [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/queries_formatted.sql#L40) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_query_results/_m6i.8xlarge_bluesky_1m.query_results#L61)
* [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/queries_formatted.sql#L39) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L54)

#### 查询 ⑤ - 活跃跨度最长的三位用户

* [ClickHouse](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/queries_formatted.sql#L53) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L56)
* [MongoDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L117) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/_query_results/_m6i.8xlarge_bluesky_1m_snappy.query_results#L193)
* [Elasticsearch](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/queries_formatted.txt#L41) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/_query_results/_m6i.8xlarge_bluesky-no_source_best_compression-1m.query_results#L60)
* [DuckDB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/queries_formatted.sql#L55) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/_query_results/_m6i.8xlarge_bluesky_1m.query_results#L72)
* [PostgreSQL](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/queries_formatted.sql#L56) 版本 + [结果](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/_query_results/_m6i.8xlarge_bluesky_1m_lz4.query_results#L64)

## 基准方法论

本文分析并对比了**最多十亿条写入的 Bluesky JSON 文档**的存储大小，以及在写入数据上**顺序执行的五条典型分析查询**的查询性能。

评估在**五个不同的开源数据存储**上进行，每个都是**单节点**运行，遵循一套定义清晰的方法论，下面加以说明。

### 不做调优

与 [ClickBench](https://github.com/ClickHouse/ClickBench?tab=readme-ov-file#installation-and-fine-tuning) 类似，我们让所有系统都在标准配置下运行，不施加任何微调措施。

MongoDB 是个例外：我们最初跑[查询 ②](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/queries_formatted.js#L17)时报了错：

```shell
MongoServerError[ExceededMemoryLimit]: PlanExecutor error during aggregation :: caused by :: Used too much memory for a single array. Memory limit: 104857600. Current set has 2279516 elements and is 104857601 bytes.
```

问题出在 [$addToSet](https://www.mongodb.com/docs/manual/reference/operator/aggregation/addToSet/) 算子——它被用作 MongoDB 缺失 `COUNT DISTINCT` 算子的[变通](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#limitations)。默认情况下，该算子对内存集合（以数组实现）的大小有 100 MB 限制，查询执行时超了。为此我们[调大](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/run_queries.sh#L24)了 `internalQueryMaxAddToSetBytes` 的值。

另外，为了遵循[最佳实践](https://www.mongodb.com/docs/manual/core/query-optimization/#performance)——类似 [ClickBench 里的 MongoDB 配置](https://github.com/ClickHouse/ClickBench/blob/96994da9b0cd61b04e543224dd89c9de32486415/mongodb/benchmark.sh#L14)——我们[开启](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/run_queries.sh#L36)了 [internalQueryPlannerGenerateCoveredWholeIndexScans](https://github.com/mongodb/mongo/blob/8a2f52590d92482624723086b88151c93ee56f1c/src/mongo/db/query/query_knobs.idl#L285) 设置。这允许查询规划器生成[覆盖索引扫描](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#covered-index-scans)，确保 MongoDB 里全部五条基准查询都是覆盖查询。相应地，报告的查询运行时长属于下界，因为不开这个优化会明显更慢。

### 不使用查询结果缓存

查询结果缓存开启时，像 Elasticsearch 和 ClickHouse 这样的系统可以直接从缓存取结果、瞬间返回。这虽然高效，但对我们的基准给不出有意义的性能洞察。为保证一致性，我们在每次执行后禁用或清空查询结果缓存。

### 不抽取顶层字段

我们的目标只是测试不同系统上 JSON 数据类型的性能。为保证一致性，每个被测系统和数据配置都限制为使用一张只有单个 JSON 类型字段的表*。

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/ddl_zstd.sql#L1) **ClickHouse** 中：

```sql
CREATE TABLE bluesky (
    data JSON
) ORDER BY();
```

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/ddl.sql#L1) **DuckDB** 中：

```sql
CREATE TABLE bluesky (
    data JSON
);
```

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/ddl_lz4.sql#L1) **PostgreSQL** 中：

```sql
CREATE TABLE bluesky (
    data JSONB
);
```

\*虽然我们聚焦于测试各系统的 JSON 数据类型，但要注意 MongoDB 和 Elasticsearch 不是关系数据库，它们处理 JSON 数据的方式不同。

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L2) **Elasticsearch** 中，所有 JSON 路径的叶子值会被自动存进[多种数据结构](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage-and-data-compression)以加速查询。

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/ddl_zstd.js#L1) **MongoDB** 中，所有文档都原生[存](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage-1)为 BSON 文档，针对其文档型架构做过优化。

**在链接的 ClickHouse DDL 文件里，特定 JSON 路径被定义为主键列，必要类型提示写在 JSON 类型子句中。这与 DuckDB 和 PostgreSQL 不同——它们用二级索引达到类似目的，索引定义在 `CREATE TABLE` 语句之外。见下一节。

### 部分 JSON 路径可用于索引与数据排序

为了加速基准查询，每个系统都可以在以下 JSON 路径上创建索引：

* **kind**：`kind` 路径很大程度上[决定](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse)了后续结构，用于承载 `commit`、`identity`、`account` 这几类事件

* **commit.operation**：`commit` 事件下——它是 `create`、`delete` 还是 `update` 事件

* **commit.collection**：`commit` 事件下——具体的 Bluesky 事件，例如 `post`、`repost`、`like` 等

* **did**：触发该事件的 `Bluesky 用户 ID`

* **time_us**：为了简化处理 Bluesky 时间戳[不一致的路径结构](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#challenges-with-bluesky-data)，我们假定它是 `事件时间戳`，尽管它其实是[我们抓取该事件的时间](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse#reading-bluesky-data)

在除 DuckDB 和 Elasticsearch 之外的所有被测系统里，我们都对上述全部路径创建了单个复合索引，按基数从低到高排序：

```sql
(kind, commit.operation, commit.collection, did, time_us)
```

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/ddl_zstd.sql#L10) **ClickHouse** 中，我们用对应的主键 / 排序键来[创建](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#data-sorting-and-compression)索引：

```sql
ORDER BY (
    data.kind,
    data.commit.operation,
    data.commit.collection,
    data.did,
    fromUnixTimestamp64Micro(data.time_us));
```

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/ddl_snappy.js#L6) **MongoDB** 中，我们创建一个二级索引：

```sql
db.bluesky.createIndex({
    "kind": 1,
    "commit.operation": 1,
    "commit.collection": 1,
    "did": 1,
    "time_us": 1});
```

[在](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/ddl_lz4.sql#L5) **PostgreSQL** 中，我们也创建一个二级索引：

```sql
CREATE INDEX idx_bluesky
ON bluesky (
    (data ->> 'kind'),
    (data -> 'commit' ->> 'operation'),
    (data -> 'commit' ->> 'collection'),
    (data ->> 'did'),
    (TO_TIMESTAMP((data ->> 'time_us')::BIGINT / 1000000.0))
);
```

对 **DuckDB**，我们的基准查询不会从[可用的索引类型](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage-2)中受益，而且 DuckDB 不提供自动数据排序。

**Elasticsearch** 没有二级索引，但会自动把所有 JSON 路径叶子值存进[各种数据结构](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage-and-data-compression)以优化查询性能。不过我们[用](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L28)列出的这些 JSON 路径做[索引排序](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-index-sorting.html)——正如[前面解释过的](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#data-sorting-1)，这能大幅提升 `stored fields` 和 `doc_values` 磁盘存储的压缩率。

#### 为 MongoDB 和 PostgreSQL 开启仅索引扫描

我们大多数[基准查询](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#benchmark-queries)都按 `kind`、`commit.operation` 和 `commit.collection` 过滤（三条路径在同一查询内），依赖它们被包含在同一个复合索引里。

虽然 `did` 和 `time_us` 没有在任何查询里用作过滤条件，我们还是把它们放进索引，以支持 [MongoDB](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#covered-index-scans) 和 [PostgreSQL](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#index-only-scans) 的仅索引扫描，因为它们的查询规划器依赖这些字段被索引。此外我们也在 ClickHouse 的索引里放了 `did` 和 `time_us`，以便更好地展示数据与索引之间磁盘大小的差异。

#### 我们跟踪查询执行计划以验证索引使用

如[前面](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#measurements)所述，我们根据各系统的自省能力分析查询执行计划，以确保基准查询在所有候选上都有效用到了指定的索引。

### 允许近似的数据集条数

处理大规模 JSON 数据集时，某些系统在解析个别文档时遇到问题并不罕见。这类问题可能来自 JSON 实现的差异、文档格式的边界情况，或其他意料之外的数据特征。

对于这个基准，我们决定不必追求完美的 100% 加载率。只要成功写入的文档总数与数据集大小大致相符，结果对性能与存储对比就是有效的。

在结果里，我们跟踪被测数据集大小（`dataset_size` 字段）与实际加载的文档数（`num_loaded_documents` 字段）。

举例来说，以下是各系统在 **10 亿文档**数据集上成功加载的 Bluesky JSON 文档数：

* ClickHouse: [999,999,258](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L13)
* MongoDB: [893,632,990](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L13)
* Elasticsearch: [999,998,998](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L13)
* DuckDB: [974,400,000](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L13C27-L13C36)
* PostgreSQL: [804,000,000](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L13)

在 [JSONBench 在线看板](https://jsonbench.com/)里，我们把每个系统成功加载的 Bluesky JSON 文档数作为 `Data Quality` 指标跟踪。以下是 [100 万](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwIiwibWV0cmljIjoicXVhbGl0eSIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)、[1000 万](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMCIsIm1ldHJpYyI6InF1YWxpdHkiLCJxdWVyaWVzIjpbdHJ1ZSx0cnVlLHRydWUsdHJ1ZSx0cnVlXX0=)、[1 亿](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAiLCJtZXRyaWMiOiJxdWFsaXR5IiwicXVlcmllcyI6W3RydWUsdHJ1ZSx0cnVlLHRydWUsdHJ1ZV19) 和 [10 亿](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAwIiwibWV0cmljIjoicXVhbGl0eSIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==) 条 Bluesky JSON 文档数据集的数据质量记录。

我们欢迎 pull request 来改进文档加载方式、减少各系统的解析问题。

### 查询的冷热运行时长

与 [ClickBench](https://github.com/ClickHouse/ClickBench?tab=readme-ov-file#results-usage-and-scoreboards) 一样，我们在每个系统和每种数据配置上把每条基准查询执行三次，分别代表冷跑和热跑。第一次运行的时长记为 `cold runtime`，`hot runtime` 取第二、三次运行中的最小值。

在第一次运行之前，我们会清空操作系统级页缓存（例如 [ClickHouse 的这个流程](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/run_queries.sh#L16C5-L16C40)）。

## 基准结果

是时候深入基准结果了——你一直在等的时刻！按照上面阐述的方法论，我们给出**十亿条 JSON 文档数据集的结果**，聚焦真实的数据规模。

为了简洁和相关，我们只展示各系统用**最佳可用压缩**选项压缩数据后的结果。这样不仅让对比更直接——因为大多数系统都用同一个 `zstd` 算法——也更贴合真实的 PB 级场景：在那种规模下，压缩对降低存储成本至关重要。

我们省略了更小数据集的结果，既避免重复，也因为那类规模的相关性较低。比如像 Bluesky 这样的平台每秒能产生数百万事件，较小的数据集多少有些不现实。

> 感兴趣的话，包括默认压缩选项和更小数据集在内的全部结果都在 [JSONBench 在线看板](https://jsonbench.com/)上，你可以方便地分析并对比所有系统：
> * 100 万条 JSON 文档：[存储大小](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwIiwibWV0cmljIjoic2l6ZSIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)、[冷跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwIiwibWV0cmljIjoiY29sZCIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)、[热跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwIiwibWV0cmljIjoiaG90IiwicXVlcmllcyI6W3RydWUsdHJ1ZSx0cnVlLHRydWUsdHJ1ZV19)
> * 1000 万条 JSON 文档：[存储大小](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMCIsIm1ldHJpYyI6InNpemUiLCJxdWVyaWVzIjpbdHJ1ZSx0cnVlLHRydWUsdHJ1ZSx0cnVlXX0=)、[冷跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMCIsIm1ldHJpYyI6ImNvbGQiLCJxdWVyaWVzIjpbdHJ1ZSx0cnVlLHRydWUsdHJ1ZSx0cnVlXX0=)、[热跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMCIsIm1ldHJpYyI6ImhvdCIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)
> * 1 亿条 JSON 文档：[存储大小](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAiLCJtZXRyaWMiOiJzaXplIiwicXVlcmllcyI6W3RydWUsdHJ1ZSx0cnVlLHRydWUsdHJ1ZV19)、[冷跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAiLCJtZXRyaWMiOiJjb2xkIiwicXVlcmllcyI6W3RydWUsdHJ1ZSx0cnVlLHRydWUsdHJ1ZV19)、[热跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAiLCJtZXRyaWMiOiJob3QiLCJxdWVyaWVzIjpbdHJ1ZSx0cnVlLHRydWUsdHJ1ZSx0cnVlXX0=)
> * 10 亿条 JSON 文档：[存储大小](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAwIiwibWV0cmljIjoic2l6ZSIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)、[冷跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAwIiwibWV0cmljIjoiY29sZCIsInF1ZXJpZXMiOlt0cnVlLHRydWUsdHJ1ZSx0cnVlLHRydWVdfQ==)、[热跑时长](https://jsonbench.com/#eyJzeXN0ZW0iOnsiQ2xpY2tIb3VzZSAobHo0KSI6dHJ1ZSwiQ2xpY2tIb3VzZSAoenN0ZCkiOnRydWUsIkR1Y2tEQiI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBiZXN0IGNvbXByZXNzaW9uKSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAobm8gc291cmNlLCBkZWZhdWx0KSI6dHJ1ZSwiRWxhc3RpY3NlYXJjaCAoYmVzdCBjb21wcmVzc2lvbikiOnRydWUsIkVsYXN0aWNzZWFyY2ggKGRlZmF1bHQpIjp0cnVlLCJFbGFzdGljc2VhcmNoIjp0cnVlLCJNb25nb0RCIChzbmFwcHksIGNvdmVyZWQgaW5kZXgpIjp0cnVlLCJNb25nb0RCICh6c3RkLCBjb3ZlcmVkIGluZGV4KSI6dHJ1ZSwiTW9uZ29EQiAoc25hcHB5KSI6dHJ1ZSwiTW9uZ29EQiAoenN0ZCkiOnRydWUsIlBvc3RncmVTUUwgKGx6NCkiOnRydWUsIlBvc3RncmVTUUwgKHBnbHopIjp0cnVlfSwic2NhbGUiOiIxMDAwMDAwMDAwIiwibWV0cmljIjoiaG90IiwicXVlcmllcyI6W3RydWUsdHJ1ZSx0cnVlLHRydWUsdHJ1ZV19)

下面给出 `10 亿条 JSON 文档`数据集在各系统以`最佳可用压缩`写入后的[总](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#measurements)存储大小与分析查询性能。

### 最佳压缩下的存储大小

![JSON-Benchmarks.017.png](https://clickhouse.com/uploads/JSON_Benchmarks_017_1e36137288.png)

我们从左到右依次分析上图七根柱子所代表的存储大小。

[Bluesky](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#the-json-dataset---a-billion-bluesky-events) 的 **JSON 文件**未压缩时占用磁盘 [482 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/_files_json/results/_files_bluesky_json_1000m.json#L13)，用 `zstd` 压缩后降到 [124 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/_files_zstd/results/_files_bluesky_zstd_1000m.json#L13)。

把这些文件以 [配置](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/ddl_zstd.sql#L8)了 `zstd` 压缩的方式写进 **ClickHouse**，总磁盘大小为 [99 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L15)。

> 值得注意的是，ClickHouse 存下来的数据比用同样算法压缩的源文件还小。正如[上文](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage)解释的，ClickHouse 的存储优化来自：把每个唯一 JSON 路径的值存成原生列，并对每列单独压缩。此外，使用主键时相似数据会在列内按排序聚在一起，进一步提升压缩率。

**MongoDB** [启用](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/ddl_zstd.js#L3) `zstd` 压缩后，存 JSON 数据需要 [158 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L16) 磁盘空间，比 ClickHouse 多 40%。

**Elasticsearch** 已针对我们的基准场景[尽可能公平地配置](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#configuring-elasticsearch-for-fair-storage-comparison)。在不用 `_source`、[配置](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/config/index_template_no_source_best_compression.json#L12) `zstd` 压缩的情况下，Elasticsearch 需要 [220 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L16) 磁盘空间，是 ClickHouse 需要量的两倍多。

正如[前文](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#json-storage-and-data-compression)解释的，配置的压缩算法只作用于 `_source` 这类 `stored fields`。因此 `_source` 一关，压缩就失效了。对比同一套 Elasticsearch 配置在 `lz4` 压缩下的[数据大小](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_default_compression.json#L16)即可验证。

如果 `_source` 是[必需的](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#the-role-of-_source)（例如 OSS 版本里没有企业版的 `synthetic _source`），我们也测了按上述配置、但开启 `_source` 时所需的磁盘空间：[360 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_source_1000m_best_compression.json#L16)，是 ClickHouse 的三倍多。开启 `_source` 时用默认的 `lz4` 压缩，磁盘占用更高，达 [455 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_source_1000m_default_compression.json#L16)。

**DuckDB** [没有](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#data-compression-1)压缩算法选项，但会自动应用轻量级压缩算法。写入的 JSON 文档占用 [472 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L16) 磁盘空间，几乎是 ClickHouse 的五倍。

**PostgreSQL** [只在](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#data-compression-2)"过大"的元组上、且按元组做压缩。如果像我们的数据集这样几乎所有元组都低于阈值，压缩就是无效的。用最佳可用的 `lz4` 压缩，存储写入的 JSON 数据需要 [622 GB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L16)，与默认 `pglz` 选项[所需](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_pglz.json#L16)的空间几乎相同，是 ClickHouse 的 6 倍多。

![同一份十亿文档的 JSON：左边 ClickHouse 把每条路径拆成独立列分别压缩与排序，右边文档型/行式系统以整条文档为单位存放，存储与聚合差距主要由此产生。](/images/posts/clickhouse/blog-0601-json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql/01-flow.svg)

接下来，我们给出各系统在这批写入的 JSON 数据上运行基准查询的时长。

### 查询 ① 的聚合性能

这张图展示了在**十亿条 JSON 文档**数据集上运行基准[查询 ①](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#query--top-bluesky-event-types)的[冷热运行时长](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#cold-and-hot-query-runtimes)，数据在各系统中以最佳可用压缩存储。查询 ① 对全数据集做 `count` 聚合，算出最受欢迎的 Bluesky 事件类型。

![JSON-Benchmarks.018.png](https://clickhouse.com/uploads/JSON_Benchmarks_018_4572dccd94.png)

我们从左到右依次分析图中 5 个区段所代表的运行时长。

**ClickHouse** 跑查询 ① 冷跑 [405 毫秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L29)、热跑 [394 毫秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L29)。这相当于每秒处理 24.7 亿和 25.4 亿条 JSON 文档。对 ClickHouse，我们还能[跟踪](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#measurements)每次查询运行的峰值内存使用，冷跑和热跑都[不到 3 MB](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L43)。

对 **MongoDB**，我们为所有基准查询启用了[覆盖索引扫描](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#covered-index-scans)。这样 MongoDB 跑查询 ① 冷热都是[约 16 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L29)，比 ClickHouse 慢约 2500 倍。在覆盖索引扫描下，查询所需的所有数据都已作为索引的一部分驻留内存，无需从磁盘加载任何数据。因此冷跑和热跑时长几乎一样。

为完整起见，我们也列出 MongoDB 在不开覆盖索引扫描时查询 ① 的时长：[约 28 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/m6i.8xlarge_bluesky_1000m_zstd.json#L29)（冷热相同），比 ClickHouse 慢 4200 倍。

**Elasticsearch** 跑查询 ① 的 ES|QL 版本，冷热都是[约 5 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L18)，比 ClickHouse 慢 12 倍。

**DuckDB** 跑查询 ① 冷热都是[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L25)，比 ClickHouse 慢 9 千倍。

**PostgreSQL** 跑查询 ① 同样需要[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L29)（冷热相同），也比 ClickHouse 慢 9 千倍。

> **DuckDB** 和 **PostgreSQL** 在十亿文档规模处理 JSON 数据时明显吃力，查询执行时间始终极长。这个问题在全部五条基准查询上都出现。所有系统都在同一硬件、默认配置下测试。我们尚未排查潜在瓶颈，欢迎专家提供意见或 pull request。

### 查询 ② 的聚合性能

[查询 ②](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#query--top-bluesky-event-types-with-unique-users-per-event-type)在查询 ① 的基础上加了一个过滤和额外的 `count_distinct` 聚合，为查询 ① 的结果标注每种热门 Bluesky 事件的去重用户数。

![JSON-Benchmarks.019.png](https://clickhouse.com/uploads/JSON_Benchmarks_019_8712fddefd.png)

**ClickHouse** 跑查询 ② 用 [11.85 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L30)（冷）和 [5.63 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L30)（热）。也就是：

* 比 **MongoDB** 快 3800 倍（[约 6 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L30)，冷热相同）。
* 比不开覆盖索引扫描的 **MongoDB** 快 7000 倍（[约 11 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/m6i.8xlarge_bluesky_1000m_zstd.json#L30)，冷热相同）
* 比 **Elasticsearch** 快 8 倍（[51.49 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L19)冷、[45.51 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L19)热）。
* 比 **DuckDB** 快 640 倍（[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L26)，冷热相同）
* 比 **PostgreSQL** 快 5700 倍（[约 9 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L30)，冷热相同）

### 查询 ③ 的聚合性能

[查询 ③](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#query--when-do-people-use-bluesky)从事件时间戳里抽出一天中的小时分量，并按它分组，以算出一天中各时段哪些 Bluesky 事件最受欢迎。

![JSON-Benchmarks.020.png](https://clickhouse.com/uploads/JSON_Benchmarks_020_4c4fcd7d08.png)

**ClickHouse** 跑查询 ③ 用 [28.90 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L31)（冷）和 [2.47 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L31)（热）。也就是：

* 比 **MongoDB** 快 480 倍（[约 20 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L31)，冷热相同）。
* 比不开覆盖索引扫描的 **MongoDB** 快 2100 倍（[约 1.5 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/m6i.8xlarge_bluesky_1000m_zstd.json#L31)，冷热相同）
* 比 **Elasticsearch** 快 16 倍（[约 41 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L20)，冷热相同）。
* 比 **DuckDB** 快 1400 倍（[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L27)，冷热相同）
* 比 **PostgreSQL** 快 1400 倍（[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L31)，冷热相同）

### 查询 ④ 的聚合性能

[查询 ④](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#query--top-3-post-veterans)对数据集做 `min` 聚合，查询发帖最资深的三位，即发帖时间最早的 3 位 Bluesky 用户。

![JSON-Benchmarks.021.png](https://clickhouse.com/uploads/JSON_Benchmarks_021_2ec0abac90.png)

**ClickHouse** 跑查询 ④ 用 [5.38 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L32)（冷）和 [596 毫秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L32)（热）。也就是：

* 比 **MongoDB** 快 270 倍（[约 2.7 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L32)，冷热相同）。
* 比不开覆盖索引扫描的 **MongoDB** 快 2800 倍（[约 28 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/m6i.8xlarge_bluesky_1000m_zstd.json#L32)，冷热相同）
* 比 **Elasticsearch** 快 14 倍（[8.81 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L21)，冷热相同）。
* 比 **DuckDB** 快 6000 倍（[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L28)，冷热相同）
* 比 **PostgreSQL** 快 10000 倍（[约 1.75 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L32)，冷热相同）

### 查询 ⑤ 的聚合性能

[查询 ⑤](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#query--top-3-users-with-the-longest-activity-span)通过一个 `date_diff` 聚合，返回在 Bluesky 上活跃跨度最长的前 3 位用户。

![JSON-Benchmarks.022.png](https://clickhouse.com/uploads/JSON_Benchmarks_022_f10b5ed242.png)

**ClickHouse** 跑查询 ⑤ 用 [5.41 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L33)（冷）和 [637 毫秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/clickhouse/results/m6i.8xlarge_bluesky_1000m_zstd.json#L33)（热）。也就是：

* 比 **MongoDB** 快 260 倍（[2.76 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results/m6i.8xlarge_bluesky_1000m_zstd.json#L33)，冷热相同）。
* 比不开覆盖索引扫描的 **MongoDB** 快 2600 倍（[约 28 分钟](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/mongodb/results_without_covered_index_scans/m6i.8xlarge_bluesky_1000m_zstd.json#L33)，冷热相同）
* 比 **Elasticsearch** 快 15 倍（[约 9.5 秒](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/elasticsearch/results/m6i.8xlarge_bluesky_no_source_1000m_best_compression.json#L22)，冷热相同）。
* 比 **DuckDB** 快 5600 倍（[约 1 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/duckdb/results/m6i.8xlarge_bluesky_1000m.json#L29)，冷热相同）
* 比 **PostgreSQL** 快 9900 倍（[约 1.75 小时](https://github.com/ClickHouse/JSONBench/blob/c7afa7078aed72c55ff4441a2da635424fde7724/postgresql/results/m6i.8xlarge_bluesky_1000m_lz4.json#L33)，冷热相同）

## 小结

在我们的基准里，ClickHouse 在存储效率和查询性能两方面都稳定胜过所有其他被测的、支持 JSON 的数据存储。

对分析查询来说，它不只是更快——比 MongoDB 这类领先的 JSON 数据存储快数千倍，比 DuckDB 和 PostgreSQL 快数千倍，比 Elasticsearch 快一到两个数量级。ClickHouse 在达到这种性能的同时还保持了存储效率——ClickHouse 里的 JSON 文档甚至比磁盘上的压缩文件更紧凑，从而降低大规模分析用例的总拥有成本。

使用 ClickHouse 的[原生 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)可以两者兼得：既快的分析查询，又优的磁盘压缩，而且不需要事先设计并打磨 schema。这使 ClickHouse 成为一个无与伦比的通用 JSON 数据存储——尤其适合事件常以 JSON 格式出现、且成本效率与分析查询性能都至关重要的场景，比如[基于 SQL 的可观测性](https://clickhouse.com/blog/evolution-of-sql-based-observability-with-clickhouse)。

我们希望本文对支持一等 JSON 的主流数据存储的特性与性能做了一次有见地的探索。如果你想参与进来，我们热情邀请你为 [JSONBench](https://github.com/ClickHouse/JSONBench/) 这个开源 JSON 基准做贡献——无论是改进现有系统的基准，还是加入新的候选系统、挑战 [The Billion Docs JSON Challenge](https://jsonbench.com/)！🥊

## 总结

- **存储：ClickHouse 是最省的那个，而且省得反直觉**。十亿条 Bluesky 文档落盘 99 GB，比同一批文件用同一种 `zstd` 压缩后的 124 GB 还小 20%；对比 MongoDB 158 GB、Elasticsearch 220 GB（关 `_source`）、DuckDB 472 GB、PostgreSQL 622 GB。
- **聚合：数量级的差距，不是百分比**。全量 `count` 分组查询冷跑 405 ms（约每秒 24.7 亿条文档），MongoDB 约 16 分钟、DuckDB/PostgreSQL 各约 1 小时；`count_distinct` 这条 MongoDB 要 6 小时、PostgreSQL 9 小时，ClickHouse 11.85 s 冷 / 5.63 s 热。
- **便宜的原因在存储模型**：每个唯一 JSON 路径落成一个独立列文件、逐列压缩；JSON 路径可作主键，按基数升序排列后相似数据在列内聚集，既提压缩率又让稀疏主索引能跳过 granule。文档型系统整条文档存 BSON / `_source`，行式系统按元组压缩且只在超过 2 KB 时才压。
- **公平性上做了让步，读结果时要记住**：MongoDB 开了覆盖索引扫描（且五条查询都是覆盖查询），所以它的数字是**下界**；预热只清 OS 页缓存，不做别的「作弊」；各系统版本固定（ClickHouse 25.1.1 / MongoDB 8.0.3 / Elasticsearch 8.17.0 / DuckDB 1.1.3 / PostgreSQL 16.6）。
- **装载率不完美但被允许**：十亿条里 ClickHouse 装入 999,999,258、MongoDB 893,632,990、PostgreSQL 804,000,000——基准明确认为「量级相符即可」。跨系统比较时要意识到 MongoDB/PostgreSQL 实际处理的数据量少了一到两成，这会让它们的成绩偏「好看」而不是偏「难看」。
- **适用边界**：结论成立的前提是「JSON 事件 + 分析型聚合 + 需要低成本」。如果负载是点查、事务写入或全文检索，或者必须保留原始文档返回（`_source` 不可关），跨系统比较的意义就要打折扣——Elasticsearch 开启 `_source` 后存储涨到 360–455 GB 就是例子。
