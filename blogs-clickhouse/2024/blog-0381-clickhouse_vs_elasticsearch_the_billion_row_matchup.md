# ClickHouse vs. Elasticsearch：十亿行对决

> 原文标题：ClickHouse vs. Elasticsearch: The Billion-Row Matchup
> 原文链接：https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup
> 发布日期：2024-05-07
> 原文作者：Tom Schreiber

---

## 核心要点

- 在同一台 **AWS c6a.8xlarge（32 核 / 64 GB / 16k IOPS SSD）** 上，ClickHouse 存储 10 亿到 1000 亿行的 PyPI 数据比 Elasticsearch **省 12–19 倍空间**。
- 对原始数据跑 `count(*)` 聚合，ClickHouse 延迟**至少低 5 倍**，且只需 **8 核（c6a.2xlarge，$0.306/小时）** 就能追平 Elasticsearch 在 32 核（$1.224/小时）上的速度——**硬件便宜 4 倍**。
- 预聚合之后差距进一步拉开：10 亿行上查询 ① 快 **9 倍**、查询 ② 快 **5 倍**；100 亿行上分别快 **12 倍**和 **5 倍**。
- 1000 亿行数据**无法装进** Elasticsearch；ClickHouse 用 `LZ4` 占 **412 GB**、`ZSTD` 占 **142 GB**，预聚合后查询 ① 只需 **25 ms**、查询 ② 只需 **46 ms**。
- ClickHouse Cloud 上 9 个 compute 节点并行时，10 亿行全量聚合吞吐达 **每秒 52 亿行、近 100 GB/s**；100 亿行则为 **每秒 102 亿行 / 192 GB/s**，进入亚秒级。
- Elasticsearch 的装载成本同样悬殊：1000 亿行数据集灌了 4 天只进了约 300 亿行并最终失败；ClickHouse 装完整个 1000 亿行**不到一天**。

## 导读

这篇文章要回答的是一个选型问题：在「对数十亿行做 `count(*)` 聚合」这种数据分析与可观测性的典型负载上，ClickHouse 与 Elasticsearch 的实际差距有多大，差距来自哪里。作者用公开的 PyPI 下载统计数据集，在单节点上把 1 / 10 / 1000 亿行分别装进两边，用两条代表性查询（全量 Top 3、按国家过滤后的 Top 3）在冷缓存下各跑三次取平均。结论很直接：存储省一个数量级、延迟低 5 倍以上、预聚合后能拉开到 12 倍，而且 1000 亿行这个量级 Elasticsearch 根本装不进去。读完你能拿到一组可直接引用的数字，以及一套判断「该不该迁移」的取舍框架。

---

## 引言

![Elasticsearch_blog1_header.png](https://clickhouse.com/uploads/Elasticsearch_blog1_header_d82d199670.png)

这篇博客考察 ClickHouse 与 [Elasticsearch](https://www.elastic.co/) 在一个常见于大规模数据分析与可观测性场景的负载上的性能——对上十亿行表数据做 `count(*)` 聚合。这类分析是许多[时间序列数据库](https://clickhouse.com/resources/engineering/what-is-time-series-database)负载的基础，理解事件随时间的频率在此至关重要。结论显示，ClickHouse 在大数据量上运行聚合查询的表现远超 Elasticsearch。具体来说：

* ClickHouse 的数据压缩远好于 Elasticsearch，大数据集下**存储空间少 12 到 19 倍**，因此可以用更小更便宜的硬件。

![Elasticsearch_blog1_01.png](https://clickhouse.com/uploads/Elasticsearch_blog1_01_1d7bc921fc.png)

* ClickHouse 的 `count(*)` 聚合查询[利用](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse)硬件的效率极高，聚合大数据集时**延迟至少低 5 倍**。这也意味着在同等 Elasticsearch 延迟下只需更小、且如我们[稍后](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#1-billion-rows---raw-data)会展示的**便宜 4 倍**的硬件。

![Elasticsearch_blog1_02.png](https://clickhouse.com/uploads/Elasticsearch_blog1_02_6b61827d7b.png)

* ClickHouse [具备](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse-3)**存储与计算效率都高得多的持续数据汇总技术**——[ClickHouse 物化视图 vs Elasticsearch transforms](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)，进一步压低计算与存储成本。

![Elasticsearch_blog1_03.png](https://clickhouse.com/uploads/Elasticsearch_blog1_03_b1a41a1b91.png)

出于上述原因，我们越来越多地看到用户从 Elasticsearch 迁移到 ClickHouse，客户强调：

* [在 PB 级可观测性场景中大幅降低总拥有成本（TCO）](https://clickhouse.com/resources/engineering/observability-tco-cost-reduction)：

> 「从 Elasticsearch 迁移到 ClickHouse，让我们可观测性硬件的成本降低了 30% 以上。」[Didi Tech](https://clickhouse.com/blog/didi-migrates-from-elasticsearch-to-clickHouse-for-a-new-generation-log-storage-system)

* 解除数据分析应用的技术限制：

> 「这释放了新功能、增长和更易扩展的潜力。」[Contentsquare](https://clickhouse.com/blog/contentsquare-migration-from-elasticsearch-to-clickhouse)

* 监控平台的可扩展性与查询延迟大幅改善：

> 「ClickHouse 帮我们把每月数百万行扩展到数十亿行。」<br/> 「切换之后，我们的平均读延迟改善了 100 倍」[The Guild](https://clickhouse.com/blog/100x-faster-graphql-hive-migration-from-elasticsearch-to-clickhouse)

本文会比较一个典型数据分析场景下的存储大小与 `count(*)` 聚合查询性能。为了让范围适合一篇博客，我们只比较单节点上、孤立地在大数据集上运行 `count(*)` 聚合查询的表现。

下文先说明为什么把火力集中在 `count(*)` 聚合的 benchmark 上，然后描述 benchmark 环境，解释测试查询与方法，最后给出结果。

> 读结果时你大概会问：「为什么 ClickHouse 这么快、这么高效？」简短的回答是：在如何优化与并行化大规模数据存储与聚合执行这件事上，[对无数细节的在意](https://youtu.be/CAS2otEoerM?si=zZtJ1APMMDH1HigI)。关于这个问题的深入技术回答，建议阅读 [ClickHouse vs. Elasticsearch: The Mechanics of Count Aggregations](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations)。

## ClickHouse 与 Elasticsearch 中的 count 聚合

数据分析场景中一个常见的聚合用法，是计算并排序数据集中各个取值的出现频率。举例来说，[ClickPy 应用](https://clickpy.clickhouse.com/)（分析近 9000 亿行 [Python 包下载事件](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)）这张截图里的所有数据可视化，[底层](https://youtu.be/j_kKKX1bguw?si=8-kFAU9aaBJjVtlJ)用的都是 SQL `GROUP BY` 子句配合 `count(*)` 聚合：

![Elasticsearch_blog1_04.png](https://clickhouse.com/uploads/Elasticsearch_blog1_04_0e538c3c21.png)

类似地，在[日志场景](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)（或者更一般地说[可观测性场景](https://clickhouse.com/blog/overview-of-highlightio)）中，聚合最常见的用途之一就是统计特定日志消息或事件出现的频率（并在频率[异常](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/configure/outlier-detection/)时告警）。

Elasticsearch 中与 ClickHouse 的 `SELECT count(*) FROM ... GROUP BY ...` 等价的，是 [terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html)，它属于 Elasticsearch 的 [bucket aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket.html)。

我们在[配套博客](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations)中描述了 Elasticsearch 与 ClickHouse 底层如何处理这类 count 聚合。本文比较的是这些 `count(*)` 聚合的性能。

## benchmark 环境

### 数据

我们使用[公开的 PyPI 下载统计数据](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)。这份（不断增长的）数据集中每一行代表某个用户（通过 `pip` 或类似方式）对某个 Python 包的一次下载。去年，我的同事 [Dale](https://github.com/gingerwizard) 在这份数据之上[构建](https://github.com/ClickHouse/clickpy)了前面提到的分析[应用](https://clickpy.clickhouse.com/)，实时分析近 9000 亿行（截至 2024 年 5 月），[由](https://youtu.be/j_kKKX1bguw?si=kwVFl8itXBIqrAUi) ClickHouse 聚合驱动。

我们使用这份数据集的一个版本，以 Parquet 文件形式托管在一个公开的 GCS 桶里。

我们将从这个桶里分别向 Elasticsearch 与 ClickHouse 装入 `1`、`10` 和 `100`* 十亿行，用来 benchmark 典型数据分析查询的性能。

> *我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 `1000 亿行原始数据` 装进 Elasticsearch。

### 硬件

本文聚焦单节点的数据分析性能，多节点集群的 benchmark 留待后续博客。

我们在同一台专用 AWS [c6a.8xlarge](https://aws.amazon.com/ec2/instance-types/c6a/) 实例上跑 Elasticsearch 与 ClickHouse。配置是 `32 个 CPU 核`、`64 GB 内存`、一块 16k IOPS 的本地挂载 SSD，操作系统为 Ubuntu Linux。

此外，我们还比较了 ClickHouse Cloud 服务在 CPU 核数与内存相近的节点上的表现。

### 数据装载方式

我们从 GCS 桶里的 Parquet 文件装载数据：

![Elasticsearch_blog1_05.png](https://clickhouse.com/uploads/Elasticsearch_blog1_05_9374c8cb06.png)

> 2024 年，Parquet 正日益成为分发分析数据的通用标准。ClickHouse 开箱即支持该格式，而 Elasticsearch 没有原生支持。它推荐的 ETL 工具 Logstash 在写作时同样不支持该格式。

#### Elasticsearch

为了把数据装进 Elasticsearch，我们用了 [clickhouse-local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 和 [Logstash](https://www.elastic.co/logstash)。clickhouse-local 是把 ClickHouse 数据库引擎变成一个（[快得惊人](https://clickhouse.com/blog/worlds-fastest-json-querying-tool-clickhouse-local)的）命令行工具。ClickHouse 数据库引擎原生支持 [90+](https://sql.clickhouse.com?query_id=9WOMEAY1CFZUVQN6DZXRY7) 种文件格式，并提供 [50+](https://sql.clickhouse.com?query_id=9RNS3C9SDFSCDV2AOXW8A6) 个集成表函数与引擎用于连接外部系统与存储位置，意味着它能从几乎任意数据源读取（拉取）几乎所有格式的数据，开箱即用，并且高度[并行](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)。由于 ClickHouse 是关系型数据库引擎，我们可以用 SQL 提供的一切能力，在 `clickhouse-local` 里就地过滤、丰富、变换数据，再发给 `Logstash`。[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#logstash-configuration)是 Logstash 使用的配置文件，而[这条命令行调用](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#load-call)驱动了向 Elasticsearch 的数据装载。

> 我们本可以用 ClickHouse 的 [url 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/url)，通过 clickhouse-local 把数据直接发给 Elasticsearch 的 REST API。但 Logstash 让批量与并行设置的调优更容易，支持把数据发往多个输出（例如设置不同的多个 Elasticsearch data stream），并内置了韧性——包括背压、失败批次的重试、中间缓冲与死信队列。

#### ClickHouse

如上一节所述，ClickHouse 能原生存取大多数云厂商对象存储桶中的 Parquet 文件，所以我们直接用[这条](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#load-sql-query) SQL insert 语句把数据装进 ClickHouse 与 ClickHouse Cloud。对 ClickHouse Cloud，我们进一步[利用](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#parallel-servers)所有服务节点来提升装载并行度。

> 我们没有尝试优化摄取吞吐，因为本文不是比较 ClickHouse 与 Elasticsearch 的摄取吞吐，那留给未来的博客。不过在我们的测试中确实发现，即便对 Logstash 的批量与并行设置做了一些调优，Elasticsearch 装载数据仍显著更慢。当我们尝试为 Elasticsearch 装入那 1000 亿行数据集（原本计划为它提供 benchmark 结果）时，**4 天只装进约 300 亿行**，最终[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把该数据量成功装入。我们的 ClickHouse 实例装入完整 1000 亿行数据集所花时间则显著更少（**不到一天**）。

### Elasticsearch 配置

#### Elasticsearch 参数

我们在单台机器上安装了 Elasticsearch 8.12.2 版本（`GET /` 的[输出](https://gist.github.com/tom-clickhouse/d1dcd582d55ff1e35ee147118b77f4e1)），因此它拥有全部[角色](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-node.html#node-roles)，并默认把可用 64 GB 内存的一半用作内置 JVM 的堆（`GET _nodes/jvm` 的[输出](https://gist.github.com/tom-clickhouse/b7192b3a23b79e6b32ec225ad8f64ba4)）。Elasticsearch 节点启动日志中的 `heap size [30.7gb], compressed ordinary object pointers [true]` 证实 JVM 可以使用空间效率更高的压缩对象指针，因为我们[没有越过](https://www.elastic.co/guide/en/elasticsearch/guide/current/heap-sizing.html#compressed_oops) 32 GB 的堆上限。Elasticsearch 会间接利用机器可用 64 GB 内存的另一半，在操作系统文件系统缓存中缓存从磁盘加载的数据。

#### data stream

我们用 [data stream](https://www.elastic.co/guide/en/elasticsearch/reference/current/data-streams.html) 摄取数据，每个 data stream 由一系列自动[滚动（rollover）](https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-rollover-index.html)的索引支撑。

> 从 8.5 版本起，Elasticsearch 还支持专用于带时间戳 metric 数据的 [time series data stream](https://www.elastic.co/guide/en/elasticsearch/reference/8.5/tsds.html#tsds)。metric 场景的性能对比留待未来博客。

#### ILM 策略

关于滚动阈值，我们使用一个[索引生命周期管理](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-lifecycle-management.html)策略，[按](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#ilm-policy)最优分片大小的[推荐最佳实践](https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html#shard-size-recommendation)进行配置（每分片最多 2 亿文档，或分片大小在 10GB 到 50GB 之间）。此外，为了[提升](https://opster.com/guides/elasticsearch/operations/force-merge-operations/)搜索速度并释放磁盘空间，我们[配置](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#ilm-policy)把已滚动索引的[段（segment）](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)[强制合并](https://www.elastic.co/guide/en/elasticsearch/reference/current/ilm-forcemerge.html)成单个段。

#### 索引设置

##### 分片数量

我们[配置](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#settings) data stream 的底层索引由 1 个主分片与 0 个副本分片组成。如[这里](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#elasticsearch)所述，对于 `terms aggregation`（我们的查询用到的），Elasticsearch 每个分片只用一个并行查询处理线程。因此为了最优的搜索性能，分片数理应与测试机的 32 个 CPU 核匹配。但鉴于摄取的数据量很大（数十亿行），data stream 的自动索引滚动本身就会产生大量分片。而且这也是更贴近真实实时流场景的配置（原始 PyPI 数据集在不断增长）。

##### 索引编解码器

我们可选地测试了更重的 `best_compression`（它使用 `DEFLATE` 而非默认的 `LZ4` 编解码器）下的存储大小。

##### 索引排序

为了给索引编解码器营造[最优](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-data-ordering)的压缩率，并为 [doc_values](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures) 提供紧凑且访问高效的 doc-id 编码，我们启用了[索引排序](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-data-ordering)，并用所有已存在的索引字段对磁盘上的[存储字段](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures)（尤其是 [_source](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures)）与 `doc_values` 排序。我们把索引排序字段按基数升序[列出](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#index-sorting-lz4-codec)（这[确保](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#optimal-compression-ratio-of-data-files)了尽可能高的压缩率）。

#### 索引 mapping

我们用[组件模板](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#templates)为 Elasticsearch [创建](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#data-streams) PyPI data stream。下图描绘了一个 PyPI data stream：

![Elasticsearch_blog1_06.png](https://clickhouse.com/uploads/Elasticsearch_blog1_06_5cc1a30646.png)

插入的文档包含 4 个我们存进索引的字段：

* `country_code`
* `project`
* `url`
* `timestamp`

为了与 ClickHouse 做公平的存储与性能对比，我们通过索引 [mapping](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#mappings) 中只使用 [keyword](https://www.elastic.co/guide/en/elasticsearch/reference/current/keyword.html) 与 [date](https://www.elastic.co/guide/en/elasticsearch/reference/current/date.html) 数据类型，关掉了这些字段除 `inverted index`、`doc_values` 和 `Bkd trees`** 之外的所有[段数据结构](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)。上述这 3 种数据结构与聚合、排序这类数据分析访问模式相关。

`keyword` 类型会填充 `inverted index`（以支持快速过滤）与 `doc_values`（用于聚合与排序）。此外对 `inverted index` 而言，`keyword` 类型意味着字段值没有[归一化](https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-normalizers.html)和[分词](https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-tokenizers.html)，而是原样插入倒排索引，以支持[精确匹配过滤](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-term-query.html)。

> 这样一来，Elasticsearch 的倒排索引（一份字典序排序的全部[唯一](https://www.elastic.co/guide/en/elasticsearch/reference/current/documents-indices.html) token 列表，指向文档 ID 列表，用[二分查找](https://en.wikipedia.org/wiki/Binary_search_algorithm)定位）大致等价于 ClickHouse 的[主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#clickhouse-index-design)（一份稀疏的、字典序排序的主键列值列表，指向行块，用二分查找定位）。

我们本可以进一步优化 Elasticsearch 的存储——对我们[benchmark 查询](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-queries)不做过滤的字段（例如 `project` 和 `url`）禁用 `inverted index`，只需在索引 mapping 中把 `keyword` 类型的 `index` [参数](https://www.elastic.co/guide/en/elasticsearch/reference/current/keyword.html#keyword-params)设为 `false`。但这些字段（`project` 和 `url`）也是我们 ClickHouse 表主键的一部分（因此 ClickHouse 的主索引[数据结构](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures-1) 也会被这些字段的值填充），所以我们也保留了这些字段在 Elasticsearch 中的 `inverted index`。

`date` 类型[在](https://www.elastic.co/guide/en/elasticsearch/reference/current/date.html)内部以 `long` 数字存储，同时存在于 `doc_values`（支持聚合与排序）和 `Bkd trees`（对日期的查询[会](https://www.elastic.co/guide/en/elasticsearch/reference/current/date.html)在内部转成[利用](https://www.elastic.co/blog/numeric-and-date-ranges-in-elasticsearch-just-another-brick-in-the-wall) Bkd trees 的范围查询）。因为我们在 ClickHouse 中也把日期列当作主键列[使用](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#tables)，所以没有在 Elasticsearch 里关掉日期字段的 Bkd trees。

> **本文聚焦于比较面向列的 `doc_values` 数据结构与 ClickHouse 列式存储格式在聚合性能上的差异，其他数据结构的比较留待未来博客。**

##### _source

为了对比 [_source](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html) 对存储的影响，我们用了两种不同的[索引 mapping](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#mappings)：

1. 一种存储 `_source`（见[段数据结构](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)细节）
2. 一种不存储 `_source`

注意，禁用 `_source` 会[减少](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#storage-size)数据存储大小。但 [reindex](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html)（索引到索引的复制）操作（例如事后修改索引 mapping，或把索引[升级](https://www.elastic.co/guide/en/elasticsearch/reference/current/setup-upgrade.html#upgrade-index-compatibility)到新的大版本）和 [update](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-update.html) 操作就[不再可行](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html#disable-source-field)。某些查询在性能上也会受影响，因为在需要取回全部或大部分索引文档字段的场景里，`_source` 是获取字段值最快的方式。尽管 ClickHouse 的存储需求[低得多](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#storage-size)，它始终允许[表到表复制](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select)和[更新](https://clickhouse.com/docs/en/guides/developer/lightweight-update)操作。

#### transforms

为实现[持续数据变换](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)，我们[创建](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch---transforms)了 transforms 来预计算聚合。

我们[优化](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#mappings-for-by-country_code-project-transforms-destination-indexes)了变换目标索引自动推导出的 mapping，以去掉 [_source](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html)。

### ClickHouse 配置

配置 ClickHouse 比 Elasticsearch 简单得多，需要的前期规划与设置代码也更少。

#### ClickHouse 参数

ClickHouse 以原生二进制部署。我们安装 ClickHouse 24.4 版本并使用默认设置，无需配置任何内存设置。ClickHouse 服务器进程大约需要 1 GB 内存，外加所执行查询的峰值内存。与 Elasticsearch 一样，ClickHouse 会把机器剩余可用内存用于在操作系统层文件系统缓存中缓存从磁盘加载的数据。

#### 表

我们[创建](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#tables)了存放不同规模 PyPI 数据集、使用不同压缩编解码器的表。

##### 列压缩编解码器

[与 Elasticsearch 类似](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-codec)，我们可选地测试了更重的 `ZSTD` 而非默认 `LZ4` [列压缩编解码器](https://clickhouse.com/docs/en/sql-reference/statements/create/table#column-compression-codecs)下的存储大小。

##### 表排序

为了公平对比存储，我们采用与 Elasticsearch [相同](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-sorting)的数据排序方案，以给列压缩编解码器带来[最优](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-data-ordering-1)压缩率。为此我们把表的所有列都[加入](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#tables)表的[主键](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)，并按基数升序排列（这[确保](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#optimal-compression-ratio-of-data-files)了尽可能高的压缩率）。

##### 表结构

下图描绘了一张 PyPI 的 ClickHouse 表：

![Elasticsearch_blog1_07.png](https://clickhouse.com/uploads/Elasticsearch_blog1_07_854c24da5c.png)

因为 ClickHouse 跑在单台机器上，每张表默认只包含一个分片。插入会创建[在后台合并的 part](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#clickhouse)。

插入的行包含与写入 Elasticsearch 的文档[完全相同](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-mappings)的 4 个字段，我们把它们存在 ClickHouse 表的 4 个列里：

* `country_code`
* `project`
* `url`
* `timestamp`

基于我们的表[结构](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#tables)，表的所有 4 个列都会生成[列数据文件](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#clickhouse)。一个[稀疏](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#clickhouse-index-design)主索引文件被创建，并由表的[排序键列](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#tables)填充。其他所有 [part 数据结构](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#clickhouse)都必须显式配置，我们的 benchmark 查询也不会用到它们。

注意，我们对 `country_code` 列[使用](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#tables) [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality) 类型，以字典编码其字符串值。这虽然是 ClickHouse 中对低基数列的最佳实践，但并不是本 benchmark 中 ClickHouse 存储需求低得多的主要原因。就这份 PyPI 数据而言，相比对 `country_code` 列使用完整的 `String` 类型，这一存储节省[可以忽略](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse-pypi-table-without-lowcardinality-type)——因为该列基数低，取值只是两字母代码，在数据按 `country_code` [排序](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#table-sorting)后本身就压缩得很好。

#### 物化视图

为实现[持续数据变换](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)，我们[创建](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---materialized-views)了与前述 [Elasticsearch transforms](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#transforms) 等价的物化视图，用于预计算聚合。

### ClickHouse Cloud 配置

作为附带实验，我们也在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上跑了同一套 benchmark。

为此，我们创建了前述相同的表与物化视图，并向一个硬件规格与我们 [EC2 测试机](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#hardware)大致相当的 ClickHouse Cloud 服务装入相同数据量：每个 compute 节点 30 个 CPU 核与 120 GB 内存是最接近的匹配。注意 ClickHouse 采用 1:4 的 CPU 与内存配比。此外，存储与计算是[分离](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)的。所有可横向与纵向扩展的 ClickHouse compute 节点都能访问存放在对象存储中的同一份物理数据，本质上它们是同一个无上限分片的多个副本：

![Elasticsearch_blog1_08.png](https://clickhouse.com/uploads/Elasticsearch_blog1_08_6824cd132d.png)

默认情况下每个 ClickHouse Cloud 服务有三个 compute 节点。进来的查询经负载均衡器路由到某一个具体节点执行。扩缩 compute 节点的规格或数量（手动或自动）都很直接。根据 [parallel replicas](https://clickhouse.com/blog/clickhouse-release-23-03#parallel-replicas-for-utilizing-the-full-power-of-your-replicas-nikita-mikhailov) 设置，一条查询可以由多个节点并行处理，而这不需要对实际数据做任何物理重分片或重平衡。

我们会在 ClickHouse Cloud 服务上分别用单节点与多节点并行来跑部分 benchmark 查询。

{{< figure src="/images/posts/clickhouse/blog-0381-clickhouse_vs_elasticsearch_the_billion_row_matchup/02-layers.svg" caption="ClickHouse Cloud 的存算分离：查询经负载均衡器落到某个 compute 节点，节点本身无状态，所有节点都是对象存储中同一份数据的副本；因此扩缩计算节点不涉及搬数据，parallel replicas 只是让多个节点共同处理同一条查询。" >}}

## benchmark 查询

Elasticsearch 中与 ClickHouse 的 `count(*)` 聚合（SQL `GROUP BY` 子句搭配 `count(*)` 聚合函数）等价的，是 [terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html)。我们在[这里](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations)描述了 Elasticsearch 与 ClickHouse 底层如何处理这类查询。

我们在原始（未预聚合）数据集上测试以下 `count(*)` 聚合查询的（[冷运行](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-methodology)）性能：

* **查询 ① — 最热门的 3 个 PyPI 项目**：这是一次全量数据扫描，聚合整个数据集、对聚合结果排序、返回前 3 个 bucket/分组
    * [ClickHouse SQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse-sql)
    * [Elasticsearch DSL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-query-dsl)
    * [Elasticsearch ESQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-esql)

* **查询 ② — 某个国家最热门的 3 个 PyPI 项目**：这条查询先过滤数据集，再做聚合、排序与 limit。
    * [ClickHouse SQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse-sql-1)
    * [Elasticsearch DSL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-query-dsl-1)
    * [Elasticsearch ESQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-esql-1)

我们进一步测试上述相同查询在[预聚合数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)上运行时的性能：

* **查询 ①**
    * [ClickHouse SQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse-sql-2)
    * [Elasticsearch DSL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-query-dsl-2)**
    * ~~Elasticsearch ESQL 查询~~**（不支持）
* **查询 ②**
    * [ClickHouse SQL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse-sql-3)
    * [Elasticsearch DSL 查询](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-query-dsl-3)**
    * ~~Elasticsearch ESQL 查询~~**（不支持）

注意，在 Elasticsearch 侧我们并没有在 benchmark 中调大 terms aggregation 的 [shard size](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#search-aggregations-bucket-terms-aggregation-shard-size) 参数值。

**在用 Elasticsearch transforms 预计算 bucket 计数时，我们注意到一个小问题**：例如要预计算每个项目的计数，做法是先按 `project` [分组](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#by-project-transforms)，再用一个（同样作用于 `project` 的）[terms aggregation](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#by-project-transforms) 预计算每个项目的计数。transform 写入目标索引的对应文档长这样：

```json
{
  "project_group": "boto3",
  "project": {
    "terms": {
      "boto3": 28202786
    }
  }
}
```

transforms 目标索引的 mapping 是这样：

```json
{
  "project_group": {
    "type": "keyword"
  },
  "project": {
    "properties": {
      "terms": {
        "type": "flattened"
      }
    }
  }
}
```

注意这里用了 [flattened](https://www.elastic.co/guide/en/elasticsearch/reference/current/flattened.html) 字段类型。对 terms aggregation 的结果值来说，用这个类型是合理的。否则每个唯一的项目名都需要自己的 mapping 条目，这既无法事先做到（我们并不知道存在哪些项目），又会在[动态 mapping](http://mapping) 下导致 [mapping 爆炸](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-explosion.html)。

这给我们的 benchmark 查询带来两个问题：

1. flattened 类型目前被 ESQL [支持不了](https://www.elastic.co/guide/en/elasticsearch/reference/current/esql-limitations.html#_unsupported_types)。

2. 所有取值[都](https://www.elastic.co/guide/en/elasticsearch/reference/current/flattened.html#supported-operations)被当作 keyword 处理。排序时这意味着我们预计算出的数值计数值会按字典序而不是数值大小比较。因此跑在 transforms 索引上的 Elasticsearch 查询[需要](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-query-dsl-2)一小段 [painless](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-scripting-painless.html) 脚本，才能对预计算的计数值做数值排序。

## benchmark 方法

在启用缓存（尤其是查询结果缓存）的情况下，Elasticsearch 与 ClickHouse 都能几乎瞬间从缓存返回结果。我们关心的是冷缓存下运行聚合查询——查询处理引擎必须从磁盘加载并扫描数据、从头计算聚合结果。

### 查询运行时

我们在满足以下条件的数据集上运行所有 [benchmark 查询](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-queries)：

* 使用 Elasticsearch 与 ClickHouse 的标准 `LZ4` 编解码器压缩
* 在 Elasticsearch 中不存储 `_source`

所有查询都在冷缓存下执行三次。我们一次只执行一条查询，也就是只测延迟。本文图表中取平均执行时间作为最终结果，并给出详细 benchmark 运行的链接。

#### Elasticsearch

我们通过 [Search REST API](https://www.elastic.co/guide/en/elasticsearch/reference/current/search.html) 运行 Elasticsearch 查询（DSL），并采用 JSON 响应体中的 [took](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-search.html#search-api-response-body) 时间，它代表服务端总执行时间。

ESQL 查询通过 [ESQL REST API](https://www.elastic.co/guide/en/elasticsearch/reference/current/esql-query-api.html) 执行。Elasticsearch ESQL 查询的响应不含任何运行时信息，不过 ESQL 查询的服务端执行时间会记在 Elasticsearch 的[日志文件](https://www.elastic.co/guide/en/elasticsearch/reference/current/logging.html)里。

我们知道查询运行时也会出现在 [search slow log](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-slowlog.html#search-slow-log)，但只有分片级的记录，没有覆盖全部涉及分片的整条查询执行时间的汇总形式。

#### ClickHouse

所有 ClickHouse SQL 查询都通过 [ClickHouse client](https://clickhouse.com/docs/en/interfaces/cli) 执行，服务端执行时间取自 [query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 系统表的 `query_duration_ms` 字段。

### 禁用缓存

#### Elasticsearch

查询处理时，Elasticsearch [利用](https://www.elastic.co/blog/elasticsearch-caching-deep-dive-boosting-query-speed-one-cache-at-a-time)操作系统层的[文件系统缓存](https://en.wikipedia.org/wiki/Page_cache)、分片级的 [request cache](https://www.elastic.co/guide/en/elasticsearch/reference/current/shard-request-cache.html) 与段级的 [query cache](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-cache.html)。

对 DSL 查询，我们通过 request_cache [查询串参数](https://www.elastic.co/guide/en/elasticsearch/reference/current/shard-request-cache.html#_enabling_and_disabling_caching_per_request)按请求禁用 `request cache`。对 ESQL 查询则做不到这一点。

`query cache` 只能[按](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-cache.html#query-cache-index-settings)索引启用或禁用，不能按请求控制。于是我们在每次查询前用 [clear cache API](https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-clearcache.html) 手工清掉 request cache 与 query cache。

Elasticsearch 没有 API 或设置可以丢弃或忽略 `filesystem cache`，所以我们用一个简单的[流程](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#process-for-dropping-filesystem-cache-for-elasticsearch)手工丢弃它。

#### ClickHouse

与 Elasticsearch 一样，ClickHouse 在查询处理中会用到操作系统 `filesystem cache` 与 [query cache](https://clickhouse.com/docs/en/operations/query-cache)。

两者的缓存都可以用 [SYSTEM DROP CACHE 语句](https://clickhouse.com/docs/en/sql-reference/statements/system)手工丢弃。

我们通过查询的 [SETTINGS 子句](https://clickhouse.com/docs/en/sql-reference/statements/select#settings-in-select-query)按查询禁用两种缓存：

`… SETTINGS enable_filesystem_cache=0, use_query_cache=0;`

### 查询峰值内存

#### ClickHouse

我们用 ClickHouse 的 [query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 系统表来跟踪并报告查询的峰值内存消耗（`memory_usage` 字段）。附带地，我们还报告了部分查询的数据处理吞吐（`rows/s` 和 `GB/s`），数据来自 ClickHouse client 的报告。这也可以从 `query_log` 字段算出（例如 `read_rows` 和 `read_bytes` 除以 `query_duration_ms`）。

#### Elasticsearch

Elasticsearch 的所有查询都跑在 Java JVM 里，启动时分配了机器可用 64 GB 内存的一半。Elasticsearch 并不直接跟踪查询在 JVM 内存中的峰值消耗。[search profiling API](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-profile.html)（Kibana 图形化 [search profiler](https://www.elastic.co/guide/en/kibana/current/xpack-profiler.html) 的底层）只剖析查询的 CPU 使用。同样，[search slow log](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-slowlog.html#search-slow-log) 只记录运行时长而不记录内存。[Cluster stats API](https://www.elastic.co/guide/en/elasticsearch/reference/current/cluster-stats.html) 返回集群级与节点级的指标统计，例如当前的 JVM 峰值内存使用，可用下面这个调用取得：

`GET /_nodes/stats?filter_path=nodes.*.jvm.mem.pools.old`

要把这些统计与某次具体查询关联起来并不容易，因为它们是节点级指标，涵盖所有查询以及更广的进程活动——包括可能很吃内存的[后台段合并](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)。因此我们的 benchmark 结果不报告 Elasticsearch 查询的峰值内存。

## benchmark 结果

### 小结

在全量展示 benchmark 结果之前，先给一个简要小结。

#### 10 亿行数据集

| 存储大小 | 聚合性能（查询 ①） | 聚合性能（查询 ②） |
|---|---|---|
| ![1b_r1_01](https://clickhouse.com/uploads/1b_r1_01_65fad11532.png) | ![1b_r1_02](https://clickhouse.com/uploads/1b_r1_02_85e0efd637.png) | ![1b_r1_03](https://clickhouse.com/uploads/1b_r1_03_c25df1c3e4.png) |

在磁盘上存 10 亿行数据集，ClickHouse 所需空间比 Elasticsearch 少 **12 倍**。聚合查询 ①（对全量数据集做聚合）在原始（未预聚合）数据上，ClickHouse 比 Elasticsearch（Query DSL）快 **5 倍**。聚合查询 ②（对过滤后的数据集做聚合）ClickHouse 比 Elasticsearch（Query DSL）快 **6 倍**。

| 存储大小 | 聚合性能（查询 ① 的预聚合数据） |
|---|---|
| ![1b_r2_01](https://clickhouse.com/uploads/1b_r2_01_033d547dba.png) | ![1b_r2_02](https://clickhouse.com/uploads/1b_r2_02_5f60a5dc45.png) |

当 10 亿行数据集以预聚合形式存在以加速聚合查询 ① 时，ClickHouse 所需磁盘空间比 Elasticsearch 少 **10 倍**，在这份数据上跑聚合查询 ① 比 Elasticsearch 快 **9 倍**。

| 存储大小 | 聚合性能（查询 ② 的预聚合数据） |
|---|---|
| ![1b_r3_01](https://clickhouse.com/uploads/1b_r3_01_03f4a511a5.png) | ![1b_r3_02](https://clickhouse.com/uploads/1b_r3_02_3b5c549d6c.png) |

这是在 10 亿行数据集被预聚合以加速聚合查询 ② 时的存储大小差异。ClickHouse 存储这份数据小 **9 倍**，过滤与聚合速度快 **5 倍**。

#### 100 亿行数据集

| 存储大小 | 聚合性能（查询 ①） | 聚合性能（查询 ②） |
|---|---|---|
| ![10b_r1_01](https://clickhouse.com/uploads/10b_r1_01_f929f6949c.png) | ![10b_r1_02](https://clickhouse.com/uploads/10b_r1_02_2b609dd06e.png) | ![10b_r1_03](https://clickhouse.com/uploads/10b_r1_03_cc73cebef2.png) |

ClickHouse 存储原始数据比 Elasticsearch 小 **19 倍**，全量聚合快 **5 倍**、过滤后的聚合快 **7 倍**。

| 存储大小 | 聚合性能（查询 ① 的预聚合数据） |
|---|---|
| ![10b_r2_01](https://clickhouse.com/uploads/10b_r2_01_712e189d9f.png) | ![10b_r2_02](https://clickhouse.com/uploads/10b_r2_02_7f5c37153d.png) |

当原始数据被预聚合以加速聚合查询 ① 时，ClickHouse 所需磁盘空间少 **10 倍**，聚合查询快 **12 倍**。

| 存储大小 | 聚合性能（查询 ② 的预聚合数据） |
|---|---|
| ![10b_r3_01](https://clickhouse.com/uploads/10b_r3_01_7ceda9a23e.png) | ![10b_r3_02](https://clickhouse.com/uploads/10b_r3_02_f74e95893e.png) |

当原始数据被预聚合以加速聚合查询 ② 时，ClickHouse 存储数据小 **7 倍**，过滤与聚合速度快 **5 倍**。

本节余下部分，我们先详细给出 [PyPI 数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#data)在原始（未预聚合）与[预聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)两种形态下的存储大小，然后给出在这些数据集上运行聚合查询的详细运行时。

### 存储大小

#### 原始数据

下面给出 1、10、1000 亿行 PyPI 原始（未预聚合）数据集的存储大小。

##### 10 亿行

![1b.png](https://clickhouse.com/uploads/1b_dd17af2332.png)

当启用 [_source](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch) 时，Elasticsearch 在默认 `LZ4` 压缩下需要 [51.3 GB](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#with-_source-index-sorting-lz4-codec-2)。用 `DEFLATE` 压缩可降至 [44.7 GB](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#with-_source-index-sorting-deflate-codec-2)。如[预期](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-data-ordering)，我们的[索引排序配置](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-sorting)让索引编解码器获得了很高的压缩率：不做索引排序时，索引大小在 `LZ4` 下会是 135.6 GB、在 `DEFLATE` 下是 91.5 GB。

[禁用](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#_source) `_source` 后存储降到 [38.3](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-index-sorting-lz4-codec-2) GB（LZ4）到 [36.3](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-index-sorting-deflate-codec-2) GB（DEFLATE）之间。

> 索引编解码器（`LZ4` 或 `DEFLATE`）[只](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-compression)作用于 `stored fields`（其中[包含](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures) `_source`），[不作用于](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-compression) `doc_values`，而 `doc_values` 才是禁用 `_source` 后我们索引中[剩下](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-mappings)的主要数据结构。在 `doc_values` 内部，每一列[会](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-compression)按数据类型与基数单独编码（不使用 `LZ4` 或 `DEFLATE`）。不过索引排序确实为 `doc_values` 带来了更好的[前缀压缩](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-compression)，并[使能](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#on-disk-compression)了紧凑且访问高效的 doc-id 编码。但总体而言，`doc_values` 的压缩率从索引排序中获益不如 `stored fields` 那么明显：例如不做索引排序且没有 `stored fields`（即禁用 `_source`）时，Elasticsearch 索引的存储大小 [是](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-no-index-sorting-lz4-codec-2) 37.7 GB（LZ4）[和](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-no-index-sorting-deflate-codec) 35.4 GB（DEFLATE）。（这两个值甚至比启用索引排序时还略小，与滚动时间略有不同、导致分片和段的额外开销不同有关。）

与不带 `_source` 字段、压缩级别相当的 Elasticsearch 索引相比（`LZ4 vs. LZ4`、`DEFLATE vs. ZSTD`），ClickHouse 表在 `LZ4` 下所需存储空间约[少 7 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#lz4-compression)，在 `ZSTD` 压缩下约[少 10 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#zstd-compression)。

> 要让 Elasticsearch 在功能上与 ClickHouse 等价，`_source` 字段是必需的（例如启用 `update` 操作、执行 `reindex` 操作——它等价于 ClickHouse 的 `INSERT INTO SELECT`）。在压缩级别相同的情况下（`LZ4 vs. LZ4`、`DEFLATE vs. ZSTD`），**ClickHouse 所需存储空间少 9 到 12 倍**。

##### 100 亿行

![10b.png](https://clickhouse.com/uploads/10b_88746eafa3.png)

与 10 亿事件数据集一样，我们分别测量了带与不带 `_source`、使用默认 `LZ4` 与更重的 `DEFLATE` 编解码器时[Elasticsearch 的存储大小](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch-2)。同样地，索引排序带来了好得多的压缩率（例如不做索引排序且带 `_source` 时，索引大小在 `LZ4` 下会是 1.3 TB）。

与不带 `_source` 字段、压缩级别相当的 Elasticsearch 索引相比（`LZ4 vs. LZ4`、`DEFLATE vs. ZSTD`），ClickHouse 表所需存储比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-index-sorting-lz4-codec-3) [少 9 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#lz4-compression-1)，在 `ZSTD` 压缩下比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-index-sorting-deflate-codec-3) [少 14 倍以上](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#zstd-compression-1)。

不过，当 Elasticsearch 与 ClickHouse 功能等价（即在 Elasticsearch 中保留 `_source`）、且压缩级别相同时（`LZ4 vs. LZ4`、`DEFLATE vs. ZSTD`），**ClickHouse 所需存储空间少 12 到 19 倍**。

##### 1000 亿行

![100b.png](https://clickhouse.com/uploads/100b_4691d69b5b.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 在 `LZ4` 下需要 [412 GB](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#lz4-compression-2)，在 `ZSTD` 压缩下需要 [142 GB](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#zstd-compression-2)。

#### 加速查询 ① 的预聚合数据

为显著加速我们计算 `最热门的 3 个项目` 的聚合查询 ①，我们在 Elasticsearch 中用了 [transforms](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#elasticsearch-3)，在 ClickHouse 中用了[物化视图](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse-3)。它们会自动把写入的原始（未预聚合）数据转换成独立的预聚合数据集。本节给出这些数据集的存储大小。

##### 10 亿行

![1b-pre-q1.png](https://clickhouse.com/uploads/1b_pre_q1_d60cc3352b.png)

按项目预聚合计数的数据集只包含 43.4 万行，而不是原始的 10 亿行——因为每 43.4 万个现存项目各有一行预计算好的计数。Elasticsearch 与 ClickHouse 都使用标准 `LZ4` 压缩编解码器，Elasticsearch 侧禁用了 `_source`。

ClickHouse 所需存储空间约为 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---without-_source-lz4-codec) 的[十分之一](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---lz4-compression)。

##### 100 亿行

![10b-pre-q1.png](https://clickhouse.com/uploads/10b_pre_q1_5b27a316af.png)

按项目预聚合计数的数据集只包含 46.5 万行，而不是 100 亿行——因为每 46.5 万个现存项目各有一行预计算好的计数。Elasticsearch 与 ClickHouse 都使用标准 `LZ4` 压缩编解码器，Elasticsearch 侧禁用了 `_source`。

ClickHouse 所需存储空间比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---without-_source-lz4-codec-1) [少 8 倍以上](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---lz4-compression-2)。

##### 1000 亿行

![100b-pre-q1.png](https://clickhouse.com/uploads/100b_pre_q1_e5d33e11f0.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 在 `LZ4` 压缩下需要 [16 MB](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---lz4-compression-4)。

#### 加速查询 ② 的预聚合数据

同样，为加速 `某个国家最热门的 3 个项目` 聚合查询 ②，我们创建了独立的预聚合数据集，下面列出它们的存储大小。

##### 10 亿行

![1b-pre-q2.png](https://clickhouse.com/uploads/1b_pre_q2_0b1a48fe1d.png)

按国家与项目预聚合计数的数据集包含 350 万行，而不是原始的 10 亿行——因为每个现存的「国家 + 项目」组合各有一行预计算好的计数。Elasticsearch 与 ClickHouse 都使用标准 `LZ4` 压缩编解码器，Elasticsearch 侧禁用了 `_source`。

ClickHouse 所需存储空间约为 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---without-_source-lz4-compression) 的[九分之一](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---lz4-compression-1)。

##### 100 亿行

![10b-pre-q2.png](https://clickhouse.com/uploads/10b_pre_q2_66467379e6.png)

按国家与项目预聚合计数的数据集包含 880 万行，而不是原始的 100 亿行——因为每个现存的「国家 + 项目」组合各有一行预计算好的计数。Elasticsearch 与 ClickHouse 都使用标准 `LZ4` 压缩编解码器，Elasticsearch 侧禁用了 `_source`。

ClickHouse 所需存储空间比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#10-billion-raw-data-set----pre-calculated-downloads-per-country-per-project) [少 7 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---lz4-compression-3)。

##### 1000 亿行

![100b-pre-q2.png](https://clickhouse.com/uploads/100b_pre_q2_101c2913ea.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 在 `LZ4` 压缩下需要 [480 MB](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---lz4-compression-5)。

### 聚合性能

本节给出在原始（未预聚合）与[预聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)数据集上运行[聚合 benchmark 查询](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-queries)的运行时。

#### 查询 ① — 全量数据聚合

本节给出 benchmark 查询 ① 的运行时——它对全量数据集做聚合与排名。

##### 10 亿行 - 原始数据

下面是在[原始（未预聚合）10 亿行数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#1-billion-rows)上运行 `最热门的 3 个项目` 聚合查询的[冷](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-methodology)运行时间：

![q1_1b_raw.png](https://clickhouse.com/uploads/q1_1b_raw_d010128217.png)

用新的 ESQL 查询语言，Elasticsearch 跑这条查询要 [6.8 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#index-with-index-sorting-and-without-_source-1)。通过传统 query DSL，运行时间是 [3.5 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#index-with-index-sorting-and-without-_source)。

我们注意到在这份数据集上，query DSL 似乎比 ESQL 更好地利用了[索引排序](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#index-sorting)。当我们可选地在[未排序索引](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#without-_source-no-index-sorting-lz4-codec-2)上运行这条查询时，query DSL 的运行时是 [9000 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#index-without-index-sorting-and-without-_source)，ESQL 是 [9552 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#index-without-index-sorting-and-without-_source-1)。

在同等机器规格上，ClickHouse 跑这条查询约比 Elasticsearch [快 5 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql)。

在 ClickHouse Cloud 上，用单个（[规格相近](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#clickhouse-cloud-setup)的）compute 节点跑这条查询时，冷运行时间比开源 ClickHouse 略慢（因为数据需要先从对象存储取到节点缓存里）。但开启[节点并行](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#clickhouse-cloud-setup)查询处理后，一个三节点的 ClickHouse Cloud 服务跑这条查询更快。横向扩展还能进一步降低这个运行时：用 9 个 compute 节点并行跑时，ClickHouse 每秒处理 52 亿行，数据吞吐接近每秒 100 GB。

注意我们在 ClickHouse 的运行时上标注了查询的峰值[主内存占用](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#query-peak-memory-usages)——相对于所聚合的数据量而言，这个占用是温和的。

> 我们很好奇：ClickHouse 需要多小的机器，跑这条聚合查询才能与 Elasticsearch 在 32 核 EC2 机器上的速度相当？换句话说，我们想知道资源少到什么程度会让 ClickHouse 变慢、从而与 Elasticsearch 更可比。最简便的方法是向下缩减 Elastic Cloud 的 compute 节点规格，并在单节点上跑查询。**用 8 个而不是 32 个 CPU 核**，这条聚合查询在单个 ClickHouse Cloud 节点上[只需](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse-cloud---1-node-with-8-cpu-cores-per-node---sql) **2763 ms**（禁用缓存的冷运行时间）。32 核的 EC2 机器是 `c6a.8xlarge`，起价 [$1.224/小时](https://instances.vantage.sh/aws/ec2/c6a.8xlarge)。8 核实例是 `c6a.2xlarge`，起价 [$0.306/小时](https://instances.vantage.sh/aws/ec2/c6a.2xlarge)，**便宜 4 倍**。

##### 10 亿行 - 预聚合数据

下面是在[预聚合计数的数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#1-billion-rows-1)（而非原始 10 亿行）上运行 `最热门的 3 个项目` 查询的运行时：

![q1_1b_pre.png](https://clickhouse.com/uploads/q1_1b_pre_741ca51777.png)

如[前面讨论](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#benchmark-queries)的，ESQL 目前不支持 flattened 字段类型，而生成这份预聚合数据的 Elastic transform（不得不）要用到它。

ClickHouse 跑这条查询比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-2) [快 9 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-2)，占用约 75 MB 内存。同样因为查询延迟很低，这条查询不值得动用并行的 ClickHouse Cloud compute 节点。

##### 100 亿行 - 原始数据

下面是在[原始（未预聚合）100 亿行数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#10-billion-rows)上运行 `最热门的 3 个项目` 聚合查询的冷运行时间：

![q1_10b_raw.png](https://clickhouse.com/uploads/q1_10b_raw_a8e2decb8d.png)

用 ESQL 与 query DSL 查询，Elasticsearch 分别需要 [32](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---esql-2) 秒和 [33](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-4) 秒。

ClickHouse 跑这条查询约比 Elasticsearch [快 5 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-4)，占用约 600 MB 内存。

用 9 个 compute 节点并行时，ClickHouse Cloud 对完整的 100 亿行数据集做聚合可提供亚秒级延迟，查询处理吞吐为每秒 102 亿行 / 每秒 192 GB。

##### 100 亿行 - 预聚合数据

下面是在[预聚合计数的数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#10-billion-rows-1)（而非原始 100 亿行）上运行 `最热门的 3 个项目` 查询的运行时：

![q1_10b_pre.png](https://clickhouse.com/uploads/q1_10b_pre_49c58df3e4.png)

ClickHouse 跑这条查询约比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-6) [快 12 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-6)，占用约 67 MB 内存。

##### 1000 亿行 - 原始数据

![q1_100b_raw.png](https://clickhouse.com/uploads/q1_100b_raw_b7cda2fd51.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

这里给出 ClickHouse 的查询运行时仅为完整性：在我们的测试机上，ClickHouse 跑这条查询需要 [83 秒](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---sql-8)。

##### 1000 亿行 - 预聚合数据

![q1_100b_pre.png](https://clickhouse.com/uploads/q1_100b_pre_a35794db12.png)

我们无法把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 跑这条查询只需 [25 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---sql-9)。

#### 查询 ② — 过滤后的数据聚合

本节展示聚合 benchmark 查询 ② 的运行时，它先按某个国家过滤数据集，再按项目做 `count(*)` 聚合并排名。

##### 10 亿行 - 原始数据

下图展示在[原始（未预聚合）10 亿行数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#1-billion-rows)按某个国家过滤后、计算前 3 个项目这条查询的冷运行时间：

![q2_1b_raw.png](https://clickhouse.com/uploads/q2_1b_raw_4278c1e07c.png)

Elasticsearch 的 ESQL 查询运行时间最长，为 [9.2 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---esql-1)。等价的 query DSL 变体则快得多（[256 ms](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-1)）。

ClickHouse 跑这条查询约[快 6 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-1)，并占用不到 20 MB 内存。

因为查询延迟很低，这条查询不值得动用并行的 ClickHouse Cloud compute 节点。

##### 10 亿行 - 预聚合数据

下面是在[预聚合计数的数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#1-billion-rows-2)（而非原始 10 亿行）上运行 benchmark 查询 ②（按国家过滤后计算前 3 个项目）的运行时：

![q2_1b_pre.png](https://clickhouse.com/uploads/q2_1b_pre_2644de1688.png)

ClickHouse 跑这条查询比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-3) [快 5 倍以上](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-3)，占用约 14 MB 内存。

##### 100 亿行 - 原始数据

下图展示在[原始（未预聚合）100 亿行数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#10-billion-rows)上运行 benchmark 查询 ② 的冷运行时间：

![q2_10b_raw.png](https://clickhouse.com/uploads/q2_10b_raw_ba5580ae61.png)

Elasticsearch ESQL 在这条查询上表现不好，运行时间为 [96 秒](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---esql-3)。

与 [Elasticsearch query DSL 的运行时](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-5)相比，ClickHouse 跑这条查询几乎[快 7 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-5)，消耗约 273 MB 内存。

##### 100 亿行 - 预聚合数据

下面是在[预聚合计数的数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#10-billion-rows-2)（而非原始 100 亿行）上运行 benchmark 查询 ② 的运行时：

![q2_10b_pre.png](https://clickhouse.com/uploads/q2_10b_pre_c16368ffcb.png)

ClickHouse 跑这条查询约比 [Elasticsearch](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#elasticsearch---query-dsl-7) [快 5 倍](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/README.md#clickhouse---sql-7)，占用约 19 MB 内存。

##### 1000 亿行 - 原始数据

![q2_100b_raw.png](https://clickhouse.com/uploads/q2_100b_raw_78ce81eda1.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 跑这条查询需要 [2.9 秒](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---sql-9)。

##### 1000 亿行 - 预聚合数据

![q2_100b_pre.png](https://clickhouse.com/uploads/q2_100b_pre_f1f21c496e.png)

我们[无法](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#elasticsearch-3)把 1000 亿行数据集装进 Elasticsearch。

ClickHouse 跑这条查询需要 [46 ms](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#clickhouse---sql-11)。

{{< figure src="/images/posts/clickhouse/blog-0381-clickhouse_vs_elasticsearch_the_billion_row_matchup/01-compare.svg" caption="装载环节的两条路径对比：Elasticsearch 不认识 Parquet，必须先用 clickhouse-local 读出来整形、再由 Logstash 灌入，1000 亿行最终没能装进去；ClickHouse 用一条 INSERT ... SELECT 直连对象存储，1000 亿行不到一天装完。" >}}

> 💡 **译注**：为什么「1000 亿行装不进 Elasticsearch」这件事比延迟倍数更值得警惕？因为这不是调参能解决的问题。Elasticsearch 的写入放大来自倒排索引与 `_source` 双份存储、段合并与 refresh 的持续开销，数据量增大时写入吞吐不会随节点数线性提升，反而被 merge 压力拖住。作者的实测是 4 天只进了约 300 亿行。ClickHouse 侧则因为列式 + 稀疏主索引，写入只是「排序后写列文件」，1000 亿行能在一天内完成。选型时如果只比查询延迟，会漏掉这个更硬的上限。

## 总结

我们的 benchmark 表明，对于现代数据分析场景中典型的大数据集，ClickHouse 能比 Elasticsearch 更高效地存储数据、更快地运行 `count(*)` 聚合查询：

- ClickHouse 所需**存储空间少 12 到 19 倍**，因此可以用更小更便宜的硬件。
- ClickHouse 在原始（未预聚合）与预聚合数据集上运行聚合查询都**至少快 5 倍**，并在同等 Elasticsearch 延迟下**只需便宜 4 倍**的硬件。
- ClickHouse [具备](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse-3)**存储与计算效率都高得多的持续数据汇总技术**，进一步压低计算与存储成本。
- 规模上限不同：1000 亿行原始数据装不进 Elasticsearch（4 天只进了约 300 亿行），ClickHouse 不到一天装完，预聚合后两条查询分别只要 25 ms 与 46 ms。
- 预聚合不是可有可无的优化：同样一份数据，预聚合后 ClickHouse 的领先幅度从 5–6 倍扩大到 9–12 倍，说明增量汇总能力本身就在放大差距。
- 边界与前提：以上都是单节点、冷缓存、`count(*)` 单一查询形态的对比，多节点集群、查询并发、摄取吞吐与 metric 场景原文明确留待后续。

我们的[配套博客](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations)深入解释了 ClickHouse 为什么这么快、这么高效。

后续可以做的对比包括多节点集群性能、查询并发、摄取性能以及 metric 场景。

敬请期待！
