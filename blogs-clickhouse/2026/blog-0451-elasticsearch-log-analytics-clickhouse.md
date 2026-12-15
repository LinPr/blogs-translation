# 做日志分析还需要 Elasticsearch 吗？ClickHouse 说不用

> 原文标题：Do you still need Elasticsearch for log analytics? ClickHouse says no.
> 原文链接：https://clickhouse.com/blog/elasticsearch-log-analytics-clickhouse
> 发布日期：2026-05-22
> 原文作者：Tom Schreiber and Lionel Palacin

---

## 核心要点

- ClickHouse 新增了为分析与可观测性设计的全文检索（倒排索引驱动），把多 token 搜索和大规模聚合放进同一个引擎，本文用 **10 亿至 500 亿行**的 OpenTelemetry 日志负载与 Elasticsearch OSS 对比。
- 存储上差距是数量级的：**10 亿 / 100 亿 / 500 亿三档下 ClickHouse 都只用 Elasticsearch 约 1/5 的空间**（49.49 GiB vs 245.06 GiB；2.43 TiB vs 12.01 TiB），原因是列式压缩（**16.3 倍**）与不需要 stored fields / `_source`。
- 冷查询（清空 page cache、重启后首次执行）ClickHouse 快 **4.13×–6.20×**：10 亿行时 1.54s vs 9.55s，500 亿行时 26.2s vs 111.4s。
- 热查询（同一查询连跑三次取最快、关闭结果缓存）优势收窄但仍领先 **1.69×–2.62×**；作者解释 Elasticsearch 的 filter cache 粒度更细（到文档级），ClickHouse 缓存到 granule 级，所以纯检索型查询差距最小。
- 差距最大的是「搜索 + 分析」型查询：Q8–Q9 时间趋势、Q6–Q7 按服务分组，随规模放大而拉大，因为下游聚合才是耗时主体。
- 补充实验：500 亿行 OTel 日志导入单节点 ClickHouse **不到 4 小时**，同样条件下 Elasticsearch 需要**约 5 天**；ClickHouse Cloud 用 parallel replicas 把同一套 500 亿行负载从 19.1s 压到 20 节点上的 3.27s。

## 导读

这篇文章要回答一个具体问题：既然 ClickHouse 现在有了倒排索引，Elasticsearch 在日志分析里还剩什么护城河？作者没有停在「我们更快」上，而是先花大半篇幅讲清楚**两边在磁盘上到底存了什么**——列文件、倒排索引、stored fields、`_source`、points/norms、稀疏主索引——再用这些结构解释后续的体积和延迟数字。这个顺序很关键：存储差 5 倍不是巧合，而是「Elasticsearch 为了检索与打分的通用性多存了两份数据」的直接后果。读的时候要注意作者的自我约束：关闭了完整结果缓存、对齐了排序键和压缩算法、把 Elasticsearch 强制合并成单 segment、单节点无副本，这些都是在尽量给对手公平条件。本文也明确不覆盖 OpenSearch，并说明了为什么这个差异不影响结论方向。

> **TL;DR**
>
> ClickHouse 现在有了为分析与可观测性打造的新全文检索，把快速的多 token 搜索与大规模聚合合进同一个引擎。
>
> 这让它成为日志分析上对 Elasticsearch 的一个有力替代方案。本文的基准测试说明了原因。

## 最后一道护城河也关了

多年来，选择很简单：文本搜索用 Elasticsearch，分析用 ClickHouse。

现在 ClickHouse 两件事都做。

ClickHouse 现已[内置](https://clickhouse.com/blog/full-text-search-ga-release)一套[重新设计](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage)、由倒排索引驱动的全文检索。但与传统搜索引擎不同，命中的文档会被直接喂进同一个向量化分析引擎——那个在过滤、聚合和大规模扫描上本来就[很能打](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)的引擎。

当搜索只是第一步时，这种组合最关键。在[可观测性](https://clickhouse.com/clickstack)场景，尤其是日志分析里，搜索很少只是为了找到文本。用户搜一个错误模式，然后数它出现了多少次、按服务分组、钻进更窄的时间窗口，或者圈出受影响的机器。

换句话说：**日志是恰好包含文本的分析型数据**。

在这份基准测试里，我们在贴近真实的 OpenTelemetry 日志负载上对比 ClickHouse 与 Elasticsearch 的 OSS 版本，数据集最大到 500 亿行。

> **剧透**：在所有测试过的数据规模上，ClickHouse 跑完这套全文检索 + 分析的负载都比 Elasticsearch **快 2–6 倍**。同时 ClickHouse 存储这份 OTel 日志数据集也远比 Elasticsearch 紧凑。

整个基准测试可以从头复现：源数据、表结构、查询、导入脚本和测量结果都发布在我们的[公开 GitHub 仓库](https://github.com/ClickHouse/TextBench/tree/main)里。

下面我们先描述基准测试的设置与方法，然后考察两个系统如何在磁盘上存储 OTel 日志，再对比存储体积与查询运行时间。

---

## 立即上手 Managed ClickStack

对于想把这套东西上生产的团队，Managed ClickStack 把快速日志搜索与高速分析合进一个托管可观测性栈。

[试用 Managed ClickStack](https://clickhouse.com/o11y?intent=o11y&loc=blog-cta-662-get-started-today-with-managed-clickstack-try-managed-clickstack&utm_blogctaid=662)

---

## 基准测试设置

在给出结果之前，这里是完整的测试设置：数据集、查询、硬件和系统配置。

如果你只关心结果，可以直接跳到存储体积和查询运行时间两节。

### 数据集

基准测试使用一份贴近真实的 [OpenTelemetry](https://opentelemetry.io/) 日志数据集，由我们的 [OpenTelemetry demo 应用](https://play-clickstack.clickhouse.com/search)生成，产出与现代化可观测性管道中类似的结构化服务日志。

为了让基准测试完全可复现，源数据以 **Parquet 文件的形式发布在公开的 Amazon S3 存储桶**里。

* **区域：** eu-west-3（欧洲 — 巴黎）
* **公开存储桶：** [s3://public-pme/text_bench](s3://public-pme/text_bench)
* **直连 URL：** [https://public-pme.s3.eu-west-3.amazonaws.com/text_bench/part_{000..009}.parquet](https://public-pme.s3.eu-west-3.amazonaws.com/text_bench/part_{000..009}.parquet)
* **文件布局：** 每个 Parquet 文件包含 **10 亿行**日志，按时间戳排序
* **提示：** 把基准测试用的 EC2 实例放在 **eu-west-3**，以避免跨区域导入延迟和出网费用

从这份源数据出发，我们向 ClickHouse 和 Elasticsearch 加载了完全相同的数据集，共三个规模：

| 数据集 | 行数 |
|----------|------|
| Small    | 10 亿 |
| Medium   | 100 亿 |
| Large    | 500 亿 |

这让我们能够评估两个系统从十亿行级部署一直到**大规模生产可观测性负载**的表现。

### 查询

为了评估真实场景下的全文检索 + 分析性能，我们使用了一套 **9 条 OpenTelemetry 日志查询**，每条都围绕单 token 或多 token 的全文检索构建，且通常后接过滤、计数、分组、排序或基于时间的聚合。

这些查询在两个系统上分别用各自的原生查询语言实现（ClickHouse 用 **SQL**；Elasticsearch 用 **Query DSL** 和 **ES|QL**）。

这套查询旨在反映 [Kibana](https://www.elastic.co/kibana) 或 [ClickStack](https://clickhouse.com/clickstack) 这类工具里**典型的日志分析工作流**：用户搜一条错误信息，然后立刻过滤、计数、分组、排序，或按时间做分析。

查询组合覆盖四种常见的排查模式：

#### Q1–Q3：事件下钻与日志检索

针对给定词项定位匹配的日志行，施加过滤，检视相关事件。

| 查询 | ClickHouse SQL | Elasticsearch Query DSL | Elasticsearch ESQL |
|-------|----------------|-------------------------|---------------------|
| Q1 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L1) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L3) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L3) |
| Q2 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L12) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L25) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L8) |
| Q3 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L25) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L50) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L13) |

#### Q4–Q5：总量级的错误与匹配计数

统计匹配记录的数量，或对比不同子集之间的匹配量。

| 查询 | ClickHouse SQL | Elasticsearch Query DSL | Elasticsearch ESQL |
|-------|----------------|-------------------------|---------------------|
| Q4 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L33) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L64) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L18) |
| Q5 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L39) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L75) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L23) |

#### Q6–Q7：服务维度的拆分

按服务名、主机、severity 等维度对匹配的日志分组，找出问题堆积在哪里。

| 查询 | ClickHouse SQL | Elasticsearch Query DSL | Elasticsearch ESQL |
|-------|----------------|-------------------------|---------------------|
| Q6 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L45) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L88) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L28) |
| Q7 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L53) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L105) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L33) |

#### Q8–Q9：基于时间的趋势分析

把匹配结果聚合进时间桶，揭示尖峰、回归或周期性模式。

| 查询 | ClickHouse SQL | Elasticsearch Query DSL | Elasticsearch ESQL |
|-------|----------------|-------------------------|---------------------|
| Q8 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L61) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L122) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L38) |
| Q9 | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/queries.sql#L70) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries.json#L146) | [链接](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/queries_esql.json#L43) |

合在一起，这些查询覆盖了从选择性日志检索到大规模分析型搜索的典型日志分析任务。

### 硬件与系统版本

两个系统都在**完全相同、相互隔离的单节点环境**上测试，以保证公平的同类对比。每个引擎跑在自己专属的 EC2 实例上，CPU、内存和存储配置一致。

| 系统 | 实例 | CPU / 内存 | 存储 | 版本 |
|--------|----------|-----------|---------|---------|
| ClickHouse | AWS EC2 m6i.8xlarge | 32 vCPU / 128 GiB 内存 | gp3（16k IOPS，1,000 MB/s） | OSS v26.3 |
| Elasticsearch | AWS EC2 m6i.8xlarge | 32 vCPU / 128 GiB 内存 | gp3（16k IOPS，1,000 MB/s） | OSS v9.3.2 |

### 系统配置

#### ClickHouse

ClickHouse 使用一张标准的 MergeTree 表，表结构即 OpenTelemetry 日志[结构](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/create.sql)，包含时间戳、数值、字符串和 map 的原生数据类型。表按以下键[排序](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/create.sql#L22)：

```
(ServiceName, Timestamp)
```

这个排序键改善了常见日志分析查询（按服务和时间范围过滤）的数据局部性，同时也提升了压缩效果。

在 `Body` 列上[创建](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/clickhouse/create.sql#L19)了[全文索引](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage)。

#### Elasticsearch

Elasticsearch 使用一份等价的[索引 mapping](https://github.com/ClickHouse/TextBench/blob/a7bb4e024f4648e90a30b6f0d00ef1223fd7d7e5/elasticsearch/create_indexes.sh#L44)，逻辑结构相同，[物理排序顺序](https://www.elastic.co/docs/reference/elasticsearch/index-settings/sorting)也一致：

```
index.sort = (ServiceName ASC, Timestamp ASC)
```

关键的 mapping 选择：

* `Body` 映射为 `text`，使用标准分析器（可全文检索）
* 结构化字符串维度映射为 `keyword`
* map 形式的属性字段映射为 `flattened`
* `TraceFlags` 和 `SeverityNumber` 映射为 `byte`
* 启用 `codec: best_compression` 以最小化磁盘占用

这是在 Elasticsearch 允许的范围内尽量贴近 ClickHouse 语义，同时遵循存储最佳实践。

为了保证单节点性能稳定，我们使用了以下 [JVM](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/config/jvm.options) 与操作系统设置：

* 堆固定为 `30 GiB`（`-Xms30g -Xmx30g`），以保留 CompressedOops
* `bootstrap.memory_lock: true`
* `vm.max_map_count=262144`

### 分片布局

基准测试使用**单节点、为存储优化的布局**，两个系统都没有副本。

对每个数据集，ClickHouse 使用单分片（单表），Elasticsearch 使用多分片，遵循[最优分片大小的最佳实践](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards#shard-size-recommendation)（每分片 50GB）。

测量前，所有 Elasticsearch 分片都按[最佳实践](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)强制合并成每分片单个 segment。这提升了存储效率，且不妨碍并行搜索执行，因为 [Lucene 在查询时仍可对单个 segment 做逻辑切分](https://www.elastic.co/search-labs/blog/apache-lucene-10-release-highlights)。

### 数据加载

ClickHouse 用原生 Parquet 导入直接加载 Parquet 文件。

Elasticsearch 不支持原生读取 Parquet，所以数据从 Parquet 文件流式读出、转成 NDJSON，再经由 Bulk API 导入。

**关于导入的一点说明：** 本文聚焦**分析型日志搜索性能**，所以没有跑完整、系统的导入基准测试。不过在准备数据的过程中，把 **500 亿行 OTel 日志**导入单节点 ClickHouse 实例**开箱即用不到 4 小时**。在可比的单节点 Elasticsearch 设置上，我们必须调整导入管道与参数才能获得可接受的吞吐，即便如此同样的加载也花了**好几天（约 5 天）**。

[导入吞吐](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)对可观测性系统是个关键的生产问题，所以我们可能用一份专门的后续基准测试来覆盖 OTel 日志导入这一侧。

数据已加载进两个系统，接下来我们看用于公平比较查询性能的方法。

## 方法

为了反映真实的可观测性工作流，我们在冷、热两种条件下测试两个系统。

**冷跑**模拟首次触碰此前未见过的时间范围，所需的日志数据必须从磁盘载入。

**热跑**模拟同一份数据已经在缓存中时的重复执行。

### 本基准测试中考虑的缓存

有三层缓存会影响查询延迟：

1. **Linux page cache**：操作系统的文件缓存，避免重复从磁盘读取数据。

2. **过滤求值缓存**：引擎级缓存，记住此前的谓词/过滤结果，加速重复的过滤工作。
    * ClickHouse：[query condition cache](https://clickhouse.com/docs/operations/query-condition-cache)
    * Elasticsearch：[node query cache](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)

3. **完整查询结果缓存**：为完全相同的重复查询存储完整响应的缓存。
    * ClickHouse：[query cache](https://clickhouse.com/docs/operations/query-cache)
    * Elasticsearch：[shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)

为了聚焦核心执行性能，**我们在基准测试期间关闭了完整查询结果缓存**。否则测到的主要是重复的内存结果查找速度，这在这里没什么意思。但我们保留了过滤求值缓存，因为它们是引擎正常执行路径的一部分。

### 测量冷跑

对一次冷跑，我们把两个系统完全关停、清空 Linux page cache、重启服务器，然后才执行查询。

这意味着：

* 内存中没有缓存任何数据页
* 引擎必须从磁盘加载所需数据
* 运行时间反映了存储效率、裁剪能力和原始执行速度

这套 OTel 日志查询中的每一条都在这样的冷启动条件下执行，报告的冷跑总时间是各查询运行时间之和。

### 测量热跑

热跑让两个系统在多次执行之间保持运行，且不清空 Linux page cache。

对每条查询：

* 同一条查询**连续执行三次**
* 完整查询结果缓存保持关闭
* 过滤求值缓存保持开启
* 记录三次中最**快**的一次作为热跑结果

这样在禁止完整结果复用的前提下，隔离出重复查询的性能。

这套 OTel 日志查询中的每一条都在这些条件下测量，报告的热跑总时间是各查询运行时间之和。

### Elasticsearch Query DSL 与 ES|QL

主图表中展示的 Elasticsearch 结果使用 [Query DSL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/querydsl)。我们同时也用 [ES|QL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) 实现了整套查询，但在测试中观察到它一贯更慢，因此主基准测试全程以 Query DSL 作为 Elasticsearch 更强的基线。

公开的基准测试仓库[包含](https://github.com/ClickHouse/TextBench/tree/main/elasticsearch/results/es_dsl_vs_esql) Query DSL 与 ES|QL 对应的逐查询冷、热对比图。

基准测试方法确定之后，我们接着考察两个系统如何在磁盘上存储 OTel 日志。这个磁盘布局是理解后续结果的关键背景。

### OpenSearch 呢？

本基准测试聚焦 Elasticsearch，不含 OpenSearch。我们选 Elasticsearch 作基线，是因为它仍是全文日志搜索最广为人知的参照点。OpenSearch 与之关系密切，常被希望获得 Elasticsearch 兼容、AWS 原生或更低成本方案的团队选用。

本文没有对 OpenSearch 跑完整基准测试，所以下面的结果严格读作 ClickHouse 与 Elasticsearch 的对比。但对于在 OpenSearch 与 ClickHouse 之间为日志分析做选型的团队，核心架构问题是一样的：搜索通常只是第一步。一旦需要对匹配的日志行做过滤、计数、按服务分组或跨时间聚合，负载就变成了分析型，而这正是 ClickHouse 设计上领先的地方。

## OTel 日志在磁盘上如何存储

为了更好地理解下一节的存储体积结果，我们先看 Elasticsearch 和 ClickHouse 如何存储与压缩导入的 OTel 日志。下图是一个简化示意。

![FTS 与 Elasticsearch 的存储对比示意图](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_001_19f2e37110.png)

在两个系统中，导入的 OTel 日志数据最终都被写进不可变的磁盘单元：

* Elasticsearch 里的 [Lucene segment](https://lucene.apache.org/core/3_0_3/fileformats.html#Segments)
* ClickHouse 里的 [data part](https://clickhouse.com/docs/parts)

这些单元在逻辑上属于分片（图中未画出），并会在后台持续合并成更大的单元。segment 通常增长到约 5 GB，part 约 150 GB，不过两个系统都可能做更大的强制合并。

在 Elasticsearch 中，分片进而组成索引，参见[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#elasticsearch)；ClickHouse 的分片参见[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing#clickhouse)。

在这些磁盘单元内部，两个系统都把数据组织进专门的结构，服务于四个主要目的：快速聚合、全文检索、返回原始文档，以及在查询执行期间裁剪无关数据。

{{< figure src="/images/posts/clickhouse/blog-0451-elasticsearch-log-analytics-clickhouse/01-layers.svg" caption="OTel 日志在两种引擎里的磁盘结构：两侧都只用倒排索引处理 Body，但 Elasticsearch 额外承担 stored fields、_source 与 points/norms 的体积，ClickHouse 则靠列式压缩与稀疏主索引裁剪。" >}}

### 列式存储，为快速聚合

两个系统都使用 **① 列式存储**：聚合查询只读被引用的列，由于按列压缩所以扫描的字节更少，并在连续数据上执行向量化（SIMD）运算。

在 Elasticsearch 的 [doc_values](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/doc-values) 中，每一列都[会](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/codecs/lucene90/Lucene90DocValuesFormat.html)根据数据类型和基数，用 delta、gcd 等专用编解码器独立编码。但[没有](https://github.com/elastic/elasticsearch/issues/78266)应用 lz4 或 zstd 这类通用压缩算法。

在 ClickHouse 中，压缩编解码器也是按 **[列文件](https://clickhouse.com/docs/parts)** 应用的。ClickHouse 支持[通用](https://clickhouse.com/docs/en/sql-reference/statements/create/table#general-purpose-codecs)（如 lz4 和 zstd）、[专用](https://clickhouse.com/docs/en/sql-reference/statements/create/table#specialized-codecs)（如 delta 和 gcd）和[加密](https://clickhouse.com/docs/en/sql-reference/statements/create/table#encryption-codecs)（如 AES_128）编解码器，还可以按列[链式组合](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)。

> 💡 **译注**：为什么「没有通用压缩」是 Elasticsearch 在这份对比里落后 5 倍的主因？doc_values 的专用编码（delta、gcd）只针对「同类型的数字序列」做整数编码，它是**无损的结构编码而非熵编码**，对日志正文这种高熵字符串几乎无能为力；而 ClickHouse 的列文件在专用编码之外还叠一层 zstd/lz4，吃的是「同一列内取值分布高度重复」这个特性——OTel 日志里 `ServiceName`、`SeverityText`、`HostName` 这类维度列基数低，zstd 轻松做到几十倍。这条差异也解释了为什么 ClickHouse 敢把 `Body` 也放进列文件：正文虽然熵高，但按 `(ServiceName, Timestamp)` 排序后相邻行往往来自同一服务的相似日志模板，重复模式被压缩器抓到了。

### 倒排索引，为全文检索

两个系统都用 **② [倒排索引](https://en.wikipedia.org/wiki/Inverted_index)** 作为全文检索的基础数据结构。

### stored fields 与 _source

在 Elasticsearch 中，**③ [stored fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-store)** 充当文档存储，用于在查询响应中返回原始字段值。默认情况下它们还会存储 [_source](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)，其中包含最初导入的原始 JSON 文档。stored fields 用 [index.codec](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) 设置指定的算法压缩：默认 lz4，或选择 zstd 以获得更高压缩比但更慢的性能。

> **为什么 _source 对日志很重要**
>
> 对日志分析来说，返回最初导入的文档通常很关键。在 Elasticsearch OSS 里，这实际上让 _source 难以回避；企业版可以改用 [synthetic _source](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-source-field.html#synthetic-source)。

在 ClickHouse 里没有对应的独立结构：原始行直接从列文件中存储的值重建。

### 稀疏索引，用于裁剪

ClickHouse 使用稀疏索引：因为 OTel 日志记录在磁盘上按排序顺序存储，引擎可以把它们分组成块，在 **③ [稀疏主索引](https://clickhouse.com/docs/primary-indexes)** 中记录每块的值范围，并跳过完全落在请求范围之外的块。

[Lucene 对有序数据有相关的稀疏索引能力](https://www.elastic.co/search-labs/blog/apache-lucene-10-release-highlights)，但 Elasticsearch 没有把它作为独立的存储类别暴露在本次对比使用的 [_disk_usage](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/index-disk-usage) 输出里。

另外注意，在 Elasticsearch 中倒排索引并不只用于全文检索。对除 `Body` 之外的所有字符串字段，我们用了 [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) 类型，而 `Timestamp` 用 [date](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/date) 类型、数值字段用 [numeric](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number) 类型。这些类型默认也会填充倒排索引以支持精确匹配过滤，值按原样索引、不做分析。这意味着对这些字段的过滤可以通过倒排索引高效完成，使它在这次对比中成为与 ClickHouse 稀疏主索引最接近的对应物。

### points 与 norms，用于过滤和打分

在 Elasticsearch 中，**④ [points](https://www.elastic.co/fr/blog/lucene-points-6-0)** 支持对数值和日期字段的高效过滤与范围查询，而 [norms](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/norms) 存储每个文档的文本相关性打分因子。

ClickHouse 不使用独立的 points 结构：数值和日期过滤通过列扫描加上稀疏主索引与[跳数索引](https://clickhouse.com/docs/optimize/skipping-indexes)完成。ClickHouse 目前也不对全文检索结果打分，而这对我们的日志用例并不相关。

存储构件到这里已经清楚，可以看它们对磁盘用量的综合影响了。

## OTel 日志的存储体积

上面的存储结构解释了字节都去了哪里。为了公平比较总体积，我们先对齐了最影响磁盘用量的几个主要变量：

1. **相同的磁盘顺序**：数据在磁盘上按相同键排序——ClickHouse 通过排序键按 (ServiceName, Timestamp)，Elasticsearch 通过[索引排序](https://www.elastic.co/docs/reference/elasticsearch/index-settings/sorting)按相同字段。

2. **相同的压缩算法**：存储原始日志内容的主要结构使用相同压缩算法。ClickHouse 列文件用 ZSTD，Elasticsearch stored fields 也用 ZSTD。

3. **相同的全文倒排索引范围**：两个系统都只在 Body 字段上建全文倒排索引。在 Elasticsearch 中，其余字符串字段都映射为 keyword，即支持精确匹配过滤但不做全文分析。

最后，如前文所述，这次对比使用为存储优化的单节点设置：两个系统都无副本，ClickHouse 单分片，Elasticsearch 多分片（遵循每分片 50GB 的最优分片大小最佳实践），并强制合并成每分片单 segment。

基于这些前提，下图展示两个系统在存储 10 亿、100 亿、500 亿行 OTel 日志时的体积。

![OTel 日志存储体积对比：ClickHouse 与 Elasticsearch](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_002_e35ca8bcac.png)

为了让总量更易解读，图表把它们拆成上一节介绍的各个磁盘数据结构。图例把每个颜色段对应到 Elasticsearch 和 ClickHouse 中的结构，底层数值来自 Elasticsearch 的 [_disk_usage API](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/disk_usage.sh) 和 ClickHouse 的 [parts 系统表](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/_table-size.sql)。

注意：ClickHouse 的稀疏主索引计入总量，但在这个比例尺上看不见（分别为 [6.47 MiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_primary_index_sizes.jsonl) / [64.26 MiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_primary_index_sizes.jsonl) / [320.56 MiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_primary_index_sizes.jsonl)）。

### 总体存储体积

> 总体而言，ClickHouse 存储同一份 OTel 日志数据所需的空间约为 Elasticsearch 的五分之一。

这一点在三个规模上都成立。

* **10 亿：** ClickHouse **[49.49 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[245.06 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 4.95×**
* **100 亿：** ClickHouse **[496.84 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[2.40 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 4.95×**
* **500 亿：** ClickHouse **[2.43 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[12.01 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 4.95×**

### 列式存储体积

主要的列式存储结构本身就已经差距悬殊。仅 Elasticsearch 的 doc_values 就比 ClickHouse 的列文件大得多。

* **10 亿：** ClickHouse **[39.33 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[102.49 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 2.61×**
* **100 亿：** ClickHouse **[393.54 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[1.00 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 2.61×**
* **500 亿：** ClickHouse **[1.92 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** vs Elasticsearch **[5.02 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/elasticsearch_storage_sizes.csv)** → **ClickHouse 少 2.61×**

值得注意的是，ClickHouse 的列文件包含全部 OTel 日志字段，而数据集中最大的字段 `Body` 被排除在 Elasticsearch 的 doc_values 之外，因为它映射为 [text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text)，只填充倒排索引。

### ClickHouse 的压缩效率

这已经暗示了总体存储差距的主要原因：ClickHouse 对列文件的压缩极其充分。

* **10 亿：** 未压缩 **[642.42 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → 压缩后 **[39.33 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → **16.33× 压缩**
* **100 亿：** 未压缩 **[6.26 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → 压缩后 **[393.54 GiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → **16.29× 压缩**
* **500 亿：** 未压缩 **[31.31 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → 压缩后 **[1.92 TiB](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/storage/es_vs_ch/clickhouse_storage_sizes.jsonl)** → **16.29× 压缩**

注意，如果专门为压缩优化数据类型和磁盘排序，可以达到更高的比率。在一个 nginx 日志示例中，[ClickHouse 达到了 178× 压缩](https://clickhouse.com/blog/log-compression-170x)。

### 按数据结构拆分的存储明细

下表汇总两个系统在三个规模上各结构的磁盘体积。

| 规模 | 系统 | 磁盘总量 | 列式存储 | 倒排索引 | stored fields | Points + norms | 稀疏主索引 |
|-------|--------|---------------|----------------|----------------|---------------|----------------|----------------------|
| 10 亿 | Elasticsearch | 245.06 GiB | 102.49 GiB (doc_values) | 68.37 GiB | 61.54 GiB | 12.36 GiB | — |
| 10 亿 | ClickHouse | 49.49 GiB | 39.33 GiB | 10.15 GiB | — | — | 6.47 MiB |
| 100 亿 | Elasticsearch | 2.40 TiB | 1.00 TiB (doc_values) | 690.12 GiB | 616.18 GiB | 123.62 GiB | — |
| 100 亿 | ClickHouse | 496.84 GiB | 393.54 GiB | 103.24 GiB | — | — | 64.26 MiB |
| 500 亿 | Elasticsearch | 12.01 TiB | 5.02 TiB (doc_values) | 3.37 TiB | 3.00 TiB | 617.55 GiB | — |
| 500 亿 | ClickHouse | 2.43 TiB | 1.92 TiB | 515.78 GiB | — | — | 320.56 MiB |

### 为什么 Elasticsearch 的存储体积更大

Elasticsearch 索引更大，部分反映了更广泛的搜索能力，比如短语查询、模糊匹配、通配符搜索，以及与排序相关的元数据——而像本基准测试中这些典型的 OTel 日志分析查询一般并不依赖它们。

为了测试这一点在这里对存储消耗影响有多大，我们还跑了削减功能的 Elasticsearch 变体。

一个[中等程度的变体](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/create_index_v2.sh)关闭了 norms（[norms 参数设为 false](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/norms)），并把主要的 Body 文本字段降为只保留文档级 postings（[index_options 设为 docs](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/index-options)），总体积只降低了[约 2%](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/tuning/storage_1B.png)。

更大的存储下降（[磁盘上约小 20%](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/tuning/storage_1B.png)，仍比 ClickHouse 大 4 倍）需要更[激进地关掉](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/create_index_v3.sh)更多字段的索引（[index 参数设为 false](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-index)），得到的配置已经不太能代表典型的 Elasticsearch 日志部署（例如，在查询集引用的那一小部分字段之外，绝大多数 OTel 字段上的过滤会慢得多）。

在这两种情况下，查询总运行时间都只有[边际变化](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/tuning/cold_total_esql.png)，Query DSL 与 ESQL 冷热运行时间的更多图表在我们的 GitHub 仓库[这里](https://github.com/ClickHouse/TextBench/tree/main/elasticsearch/results/tuning)。

### 不只是存储上的胜利

更小的体积给 ClickHouse 带来几项相对 Elasticsearch 的优势，尤其是在大规模日志分析中：

* **更低的存储成本。** 用少得多的空间存储同一份 OTel 日志数据，直接降低了让大量日志保持在线的成本。
* **更低的查询 I/O。** 磁盘字节更少意味着扫描、过滤和聚合时需要读的数据更少，这部分解释了下一节展示的运行时间优势。
* **更多导入余量。** 更小的磁盘结构降低了对存储子系统的压力，为现代可观测性管道[典型](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)的持续写入吞吐留出更多余量，这也与上面的导入轶事一致——那里 500 亿行的加载在 ClickHouse 中完成得快得多。

这个效应还会进一步放大：ClickHouse OSS 开箱即支持为其原生 MergeTree 引擎使用 [S3 后端存储](https://clickhouse.com/docs/integrations/s3#s3-backed-mergetree)，因此把大量原始日志保持在线在经济上要划算得多。

## OTel 日志查询运行时间

我们先看冷跑总量，然后下钻到逐查询明细来解释它们。最后看热跑，了解数据缓存之后画面如何变化。

### 冷跑总时间

下图展示在存储 10 亿、100 亿、500 亿条记录的数据集上，整套 OTel 日志查询的冷跑总时间。

再次提醒，这套查询反映 Kibana 或 ClickStack 这类工具中典型的日志分析负载，把全文检索与聚合、过滤结合起来排查事件、错误和趋势。

![OTel 日志查询冷跑总时间对比](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_003_b0bb908200.png)

如前文所述，冷跑时我们完全关停两个系统、清空 Linux page cache、重新启动系统，然后才执行查询。这反映的是没有任何数据被缓存、引擎必须从磁盘加载所需数据时的运行时间。

这套 OTel 日志查询中的每一条都在这样的冷启动条件下执行，上面的图表对各查询运行时间求和。

> **冷查询在可观测性里不是边缘情况**
>
> 工程师经常在排查新出现的事件、跳到此前未见过的时间范围，或搜索更早的留存日志。在这些场景下不能假定缓存是热的。

总体而言，ClickHouse 在三个规模上都比 Elasticsearch 显著更快地跑完整套冷查询。

* **10 亿：** ClickHouse **[1.54s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_1b.json)** vs Elasticsearch **[9.55s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_1b.json)** → **ClickHouse 快 6.20×**
* **100 亿：** ClickHouse **[7.41s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_10b.json)** vs Elasticsearch **[30.6s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_10b.json)** → **ClickHouse 快 4.13×**
* **500 亿：** ClickHouse **[26.2s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_50b.json)** vs Elasticsearch **[111.4s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_50b.json)** → **ClickHouse 快 4.25×**

下一个问题是这个领先来自哪里，所以我们把总量按查询形态拆开。

### 逐查询的冷跑时间：ClickHouse 领先最多的地方

逐查询明细显示，ClickHouse 在冷跑中最大的收益出现在「全文过滤 + 更重的下游聚合」这类查询上。

![逐查询冷跑时间对比](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_005_5ebb925312.png)

> 总体而言，负载越是从纯检索转向「搜索 + 分析」——正如典型日志分析查询那样——ClickHouse 的优势就越明显。

* **Q8–Q9 趋势分析查询**在较大规模上差距最大，因为大量匹配行必须被分进时间桶并计数。
* **Q6–Q7 服务拆分查询**也随规模显著拉开，反映的是对大体量结果集做的多维度分组聚合。
* **Q1–Q3 事件下钻查询**相对更接近，因为它们更偏向检索，过滤后的聚合工作更少。

这与我们早先的基准测试一致（[聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)和 [JSON 分析](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql)），在那些测试中 ClickHouse 在大规模 GROUP BY 和计数负载上明显胜过 Elasticsearch。一旦文本匹配完成，同样的聚合优势在这里依然可见。

冷跑凸显的是存储效率与原始执行速度。但可观测性负载也包含对热数据的重复查询，所以接下来对比热跑时间。

### 热跑总时间

下图展示在存储 10 亿、100 亿、500 亿条记录的数据集上，整套 OTel 日志查询的热跑总时间。

![OTel 日志查询热跑总时间对比](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_004_e5b232a45b.png)

提醒一下，与上面的冷跑不同，热跑在多次执行之间保持系统运行，因此 Linux page cache 仍然可用。对每条查询，我们连续执行三次同一条查询，两个系统的查询结果缓存都关闭，但保留等价的过滤求值缓存开启。然后取三次中最快的一次作为热跑结果。

这套 OTel 日志查询中的每一条都在这些条件下测量，上面的图表对各查询运行时间求和。

> **热查询在可观测性里同样重要**
>
> 看板会自动刷新，排查会重复跑类似的过滤条件，交互式下钻也常常反复访问同一个工作集。

有了热缓存，差距收窄，但 ClickHouse 在每个规模上仍然比 Elasticsearch 更快跑完整套查询。

* **10 亿：** ClickHouse **[0.68s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_1b.json)** vs Elasticsearch **[1.78s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_1b.json)** → **ClickHouse 快 2.62×**
* **100 亿：** ClickHouse **[4.54s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_10b.json)** vs Elasticsearch **[7.89s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_10b.json)** → **ClickHouse 快 1.74×**
* **500 亿：** ClickHouse **[20.3s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/m6i.8xlarge_50b.json)** vs Elasticsearch **[34.2s](https://github.com/ClickHouse/TextBench/blob/main/elasticsearch/results/m6i.8xlarge_otel_logs_50b.json)** → **ClickHouse 快 1.69×**

为了理解原因，我们同样按查询类型拆开结果。

### 逐查询的热跑时间：缓存收窄了差距，但并不均匀

有了热缓存，一些查询的差距明显收窄，但逐查询明细显示缓存并没有消除两个系统之间底层的执行模型差异。

![逐查询热跑时间对比](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_006_ac18f0bab2.png)

> 总体而言，缓存收窄了检索密集型查询的差距，但对「搜索 + 分析」负载没有——那里下游聚合仍然占主导。

* **Q1–Q3 事件下钻查询**在热条件下更接近，这与两个系统都受益于缓存谓词求值相一致。

不过，这些等价缓存的**粒度并不相同**：Elasticsearch 缓存的是此前哪些**文档**匹配了某个过滤条件，而 ClickHouse 是在 **granule**（行块）级别缓存过滤结果。因此 ClickHouse 可以快速跳过整个 granule，但仍然需要在存活的 granule 内定位具体匹配的行。

* **Q6–Q9 服务拆分与趋势分析查询**仍显示出明显的 ClickHouse 优势，尤其在较大规模上，因为这些查询在匹配行被定位之后仍要花大量时间做下游聚合。

在较大规模上，Elasticsearch 因更细粒度过滤缓存带来的热跑优势似乎也在减弱。一个合理的解释是缓存压力上升：数据更多、不同工作集更多时，文档级过滤结果的缓存保留效率可能下降，从而削弱那种更细粒度的实际收益。

OSS 版本的对比到此完成。接下来快速看一眼 ClickHouse Cloud 如何为同一套负载简化扩展。

## 附赠：在 ClickHouse Cloud 中扩展同一套负载

在很多分析型负载中，[物化视图](https://clickhouse.com/docs/materialized-views)这类技术可以预聚合数据，减少查询需要扫描的数据量。

日志分析不一样。

在事件响应期间，**工程师往往需要原始事件**：搜一条错误信息、检视周边日志、隔离受影响的主机、按服务拆解结果，并不断用新过滤条件做透视。这让激进的预聚合远不如在传统 BI 负载中那么有用。

当原始数据仍然必须被查询时，更快的务实办法很简单：加算力。

在 [ClickHouse Cloud](https://clickhouse.com/cloud) 中计算与存储分离，因此额外的 replica 节点（复制的是计算而非数据）可以即时加入，无需先重排数据。所有节点读同一份共享对象存储。

[Parallel replicas](https://clickhouse.com/docs/deployment-guides/parallel-replicas) 通过把数据读取分发到 replica 节点队群上，让查询执行[横向扩展](https://clickhouse.com/blog/clickhouse-parallel-replicas)。

（原文此处内嵌两段演示 index sharding 与 parallel replicas 的动画视频：`Blog_Index_Sharding_Animations_01` 与 `Blog_Index_Sharding_Animations_03`。）

参与的节点越多，同一条查询就能扇出到更多机器上，运行时间随之下降。下图展示 500 亿行查询集上的效果。

![ClickHouse Cloud 中 parallel replicas 的扩展效果](https://clickhouse.com/uploads/Blog_FTS_vs_Elasticsearch_007_40ed1c9ddb.png)

与 OSS 单节点基线（[19.1s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/parallel_replicas/50B.OSS.json)）相比，同一套负载在 3 节点上降到 [12.5s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/parallel_replicas/50B.aws.120.3.parallel_replicas.json)，9 节点上 [6.45s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/parallel_replicas/50B.aws.120.9.parallel_replicas.json)，20 节点上 [3.27s](https://github.com/ClickHouse/TextBench/blob/main/clickhouse/results/parallel_replicas/50B.aws.120.20.parallel_replicas.json)。实际效果是日志搜索与分析变得可交互得多，无论是一个人在浏览 [ClickStack](https://clickhouse.com/clickstack) 看板，还是一个 agent 在循环里查日志。

配合 [index sharding](https://clickhouse.com/blog/index-sharding-clickhouse-cloud-petabyte-scale-indexing)，这一点会更强。如存储一节所示，**500 亿行 OTel 数据集上的全文索引已经有约半个 TiB（515.78 GiB）**。index sharding 把这份索引的分析分散到 replica 队群上，与 parallel replicas 分散数据读取的方式相呼应。

在 500 亿行的表上，ClickHouse [测得](https://clickhouse.com/blog/index-sharding-clickhouse-cloud-petabyte-scale-indexing#how-does-index-sharding-increase-analysis-performance)全文索引分析有 **5.8× 加速**。

云端横向扩展是附赠项。即便没有它，单节点 OSS 基准测试也已经讲清楚了故事。

## 更大的图景

这份基准测试补全了图景：[先是](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup) ClickHouse 在聚合上胜过 Elasticsearch，[然后](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql)在 JSON 分析上，现在是全文检索 + 分析。

> ClickHouse 现在既能做搜索，又保住了世界级的聚合引擎

ClickHouse 全文检索是为分析与可观测性专门打造的，能在数十亿到数万亿行上做快速多 token 搜索加聚合。

这份基准测试证实了这一点：在最大 **500 亿行**的贴近真实的 OpenTelemetry 日志负载上，ClickHouse 稳定给出更强的整体结果。

* **远更小的存储体积** —— 磁盘空间约少 **5×**，转化为**更低的存储成本、更低的查询 I/O，以及更多持续导入的余量**。
* **远更快的冷查询** —— 数据必须从磁盘读取时快 **4× 到 6×**，这点重要是因为**冷查询在可观测性中是常态**。
* **更快的热查询** —— 热缓存下仍约快 **1.7× 到 2.6×**，让**看板、下钻和重复分析**保持响应。

最大的差距出现在「文本搜索 + 分组、计数、时间序列拆分」组合的负载上。

在可观测性里，搜索很少是查询的终点。

---

## 这正是 ClickHouse 拉开差距的地方。

对于想把这套东西上生产的团队，Managed ClickStack 把快速日志搜索与高速分析合进一个托管可观测性栈。

[试用 Managed ClickStack](https://clickhouse.com/o11y?intent=o11y&loc=blog-cta-663-that-is-where-clickhouse-pulls-away-try-managed-clickstack&utm_blogctaid=663)

---

*可观测性是一个有力的用例。想要更有趣的例子，试试 [GitTrends](https://gittrends.clickhouse.com/)，那是我们基于 100 亿+ GitHub 事件构建的 ClickHouse 全文检索交互式演示。*

## 总结

- **结论的成立范围要说清楚。** 这是单节点、无副本、开源版的对比，且聚焦「全文检索 + 分析」混合负载。它证明的是「日志分析不再需要单独的搜索引擎」，不是「Elasticsearch 一无是处」——短语查询、模糊匹配、相关性打分这些 Elasticsearch 的强项，本文的查询集并不覆盖。
- **存储差 5 倍的根因是结构而不是压缩算法。** 双方都被对齐到 ZSTD，但 Elasticsearch 多存了 stored fields + `_source`（保留原始 JSON）和 points/norms（数值过滤与打分），而 ClickHouse 从列文件直接重建整行。把 `_source` 关掉确实能省，但会破坏日志场景最常用的「返回原始事件」。
- **冷热差距不同，含义也不同。** 冷跑 4–6 倍体现的是存储效率与裁剪能力，决定「首次排查新时间窗」的体验；热跑 1.7–2.6 倍体现的是执行模型，决定看板刷新的体感。评估自家场景时要先判断负载偏冷还是偏热。
- **缓存粒度是一处容易被忽略的差异。** Elasticsearch 缓存到文档级、ClickHouse 缓存到 granule 级。检索型查询里前者更占优，但规模上去后缓存压力会让这个优势衰减；而一旦查询进入聚合阶段，粒度优势就帮不上了。
- **导入性能是隐藏的第五条结论。** 500 亿行进 ClickHouse 不到 4 小时，进 Elasticsearch 约 5 天。对需要频繁回填历史或做大规模迁移的团队，这个差距可能比查询延迟更影响项目可行性。
- **要更快就加算力，别指望预聚合。** 排查场景需要原始事件，物化视图帮不上；ClickHouse Cloud 的存储计算分离让加 replica 无需重排数据，500 亿行负载从 19.1s 降到 20 节点的 3.27s。
