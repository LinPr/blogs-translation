# ClickHouse vs. Elasticsearch：count 聚合的机制对比

> 原文标题：ClickHouse vs. Elasticsearch: The Mechanics of Count Aggregations
> 原文链接：https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations
> 发布日期：2024-05-06
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse 在 ① 列值 ② 表内 data part ③ 表分片三个层级并行化 `count(*)` 等全站 90+ 聚合函数，用 `partial aggregation states`（部分聚合状态）把各执行通道的结果合并。
- Elasticsearch 的 `terms aggregation` 无论机器有多少核，每个 shard 只用一个 CPU 线程算本地 `top n`，再由协调节点合并——这个模型同时带来两个后果：**计数跨分片时默认近似**，以及**必须指定 `size`**。
- 精度上 ClickHouse 的 `count(*)` 完全精确、无需配置；Elasticsearch 要提精度得分析 `count errors` 并调大 `shard_size`，代价是内存与耗时同步上升。
- 结果条数上 ClickHouse 不受 size 限制，还能在内存超阈值时把临时结果溢写磁盘；Elasticsearch 受 `max_buckets` 限制，绕过只能靠昂贵的 composite aggregation 分页。
- 持续汇总上，ClickHouse 用物化视图 + `AggregatingMergeTree` 做**增量**聚合，每条原始值只聚合一次；Elasticsearch 的 transforms 依赖不断增长的源索引反复重算。
- 回填同一份聚合结果：Elasticsearch `batch` transform 用了 **5 整天**，ClickHouse 的 `INSERT INTO SELECT` 只要 **20 秒**——10 亿行数据集量级。

## 导读

这篇文章回答一个被 benchmark 数据反复勾起的问题：同样一条 `count(*) + GROUP BY`，为什么 ClickHouse 能快出一个数量级？作者的答案不在「实现更快」这种空话，而在三处结构性差异——并行化发生在什么粒度、结果是否精确、汇总能否增量。文中用英国房价数据集和 100 亿行 PyPI 数据把这三条逐一拆开，并给出 `-State` / `-Merge` 组合器的具体写法。读完你能判断自己的场景该用哪一种，以及迁移时哪些「配置项」其实根本不需要。

---

## 引言

![Elasticsearch_blog2_header.png](https://clickhouse.com/uploads/Elasticsearch_blog2_header_34fa3d5ee0.png)

在另一篇博客中，我们[考察](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)了 ClickHouse 与 Elasticsearch 在一个常见于大规模数据分析与可观测性场景的负载上的性能——对上十亿行表数据做 `count(*)` 聚合。我们展示了 ClickHouse 在大数据量上运行聚合查询的表现远超 Elasticsearch。具体来说：

ClickHouse 中的 `count(*)` 聚合查询对硬件的利用效率极高，[使得](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#summary)聚合大数据集时**延迟至少低 5 倍**，并因此在同等 Elasticsearch 延迟下只需要更小、**便宜 4 倍**的硬件。

出于上述原因，我们越来越多地看到用户从 Elasticsearch 迁移到 ClickHouse，客户案例强调：

* 在 PB 级可观测性场景中大幅降低成本：

> 「从 Elasticsearch 迁移到 ClickHouse，让我们可观测性硬件的成本降低了 30% 以上。」[Didi Tech](https://clickhouse.com/blog/didi-migrates-from-elasticsearch-to-clickHouse-for-a-new-generation-log-storage-system)

* 解除数据分析应用的技术限制：

> 「这释放了新功能、增长和更易扩展的潜力。」[Contentsquare](https://clickhouse.com/blog/contentsquare-migration-from-elasticsearch-to-clickhouse)

* 监控平台的可扩展性与查询延迟大幅改善：

> 「ClickHouse 帮我们把每月数百万行扩展到数十亿行。」<br/> 「切换之后，我们的平均读延迟改善了 100 倍」[The Guild](https://clickhouse.com/blog/100x-faster-graphql-hive-migration-from-elasticsearch-to-clickhouse)

你大概会想：「为什么 ClickHouse 比 Elasticsearch 快这么多、效率高这么多？」本文会给你一个深入的技术回答。

## ClickHouse 与 Elasticsearch 中的 count 聚合

数据分析场景中一个常见的聚合用法，是计算并排序数据集中各个取值的出现频率。举例来说，[ClickPy 应用](https://clickpy.clickhouse.com/)（分析近 9000 亿行 [Python 包下载事件](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#id10)）这张截图里的所有数据可视化，[底层](https://youtu.be/j_kKKX1bguw?si=8-kFAU9aaBJjVtlJ)用的都是 SQL `GROUP BY` 子句配合 `count(*)` 聚合：

![Elasticsearch_blog2_01.png](https://clickhouse.com/uploads/Elasticsearch_blog2_01_8f28278d09.png)

类似地，在[日志场景](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)（或者更一般地说[可观测性场景](https://clickhouse.com/blog/overview-of-highlightio)）中，聚合最常见的用途之一就是统计特定日志消息或事件出现的频率（并在频率[异常](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/configure/outlier-detection/)时告警）。

Elasticsearch 中与 ClickHouse 的 `SELECT count(*) FROM ... GROUP BY ...` 等价的，是 [terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html)，它属于 Elasticsearch 的 [bucket aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket.html)。

ClickHouse 的带 `count(*)` 的 `GROUP BY` 与 Elasticsearch 的 `terms aggregation` 在功能上大致等价，但它们在实现、性能和结果质量上差异巨大，下面逐一说明。

我们在[配套的博客文章](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)中比较了 count 聚合的性能。

> 除了 bucket 聚合，Elasticsearch 还提供 [metric 聚合](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-metrics.html)。ClickHouse 与 Elasticsearch 在 metric 场景下的对比，我们留到另一篇博客。

## count 聚合的实现路径

### 并行化

#### ClickHouse

ClickHouse [从最开始](https://youtu.be/ZOZQCQEtrz8?si=XrQ-vMDiHEsgsrYq&t=103)就是为了尽可能快、尽可能[高效](https://clickhouse.com/docs/en/faq/general/why-clickhouse-is-so-fast)地过滤和**聚合**互联网规模的数据而构建的。为此，ClickHouse 在三个层级并行化 SELECT 查询（包括 `count(*)` 以及全部其他 [90+](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference) 聚合函数）：① 列值、② 表内 data part、③ 表分片。

![Elasticsearch_blog2_02.png](https://clickhouse.com/uploads/Elasticsearch_blog2_02_fd9e5b0dd8.png)

##### ① SIMD 并行化

ClickHouse 利用 CPU 的 [SIMD 单元](https://en.wikipedia.org/wiki/Single_instruction,_multiple_data)（例如 [AVX512](https://en.wikipedia.org/wiki/AVX-512)），对一列中连续的值施加相同的操作。[这篇](https://clickhouse.com/blog/cpu-dispatch-in-clickhouse)博客详细说明了其原理。

##### ② 多核并行化

在一台有 `n` 个 CPU 核的机器上，ClickHouse 会用 `n` 条[并行执行通道](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/query-processing/README.md#clickhouse)来跑一条聚合查询（用户也可以按需通过 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings#max_threads) 设置指定更少或更多）：

![Elasticsearch_blog2_03.png](https://clickhouse.com/uploads/Elasticsearch_blog2_03_2f10f45c58.png)

上图展示了 ClickHouse 如何并行处理 `n` 个互不重叠的数据区间。这些区间可以是任意的，例如不必按分组键来划分。当聚合查询含有 `WHERE` 形式的过滤条件，且该条件可以利用[主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)求值时，ClickHouse 会定位匹配的表数据区间，并把它们[动态](https://youtu.be/hP6G2Nlz_cA?si=FeCadjUfzgiw-Qph&t=633)分摊到 `n` 条执行通道上。

这种并行化之所以可行，靠的是[部分聚合状态](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)：`n` 条执行通道各自产出部分聚合状态，这些部分状态最终被合并成最终聚合结果。

对 `count(*)` 聚合而言，部分聚合状态就是一个递增更新的计数变量。事实上 `count(*)` 是最简单的一类聚合，即便没有部分聚合状态的概念，它内部也能并行化。为给出一个真正依赖部分聚合状态才能并行的具体例子，我们用下面这条查询来[计算](https://sql.clickhouse.com?query_id=EAI3T1FVZSGSRJFSSDCCQP)英国各城镇的平均房价（基于 [UK property prices 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)）：

```sql
SELECT
    town,
    avg(price) AS avg_price
FROM uk_price_paid
GROUP BY town;
```

假设数据库要用两条并行执行通道来计算 `London` 的平均房价：

![Elasticsearch_blog2_04.png](https://clickhouse.com/uploads/Elasticsearch_blog2_04_cffa2ff47a.png)

执行通道 1 对它负责的数据区间内所有 London 行求平均，该区间包含两条记录。`avg` 的 `部分聚合状态` 一般由两部分组成：

- 一个 `sum`（这里执行通道 1 是 `500,000`，即 London 房价的合计）
- 一个 `count`（这里执行通道 1 是 `2`，即处理过的 London 记录数）

执行通道 2 计算出类似的部分聚合状态。这两个部分状态被合并，最终结果随之产生：London 记录的平均房价为 `(500,000 + 400,000) / (2 + 1)` = `900,000 / 3` = `300,000`。

部分聚合状态是正确计算的必要条件。简单地对各子区间的平均值再求平均会得到错误结果。例如把第一个子区间的平均值（`250,000`）与第二个子区间的平均值（`400,000`）再求平均，得到 `(650,000 / 2)` = `325,000`，这是错的。

ClickHouse 把全部 [90+ 聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference) 以及它们与[聚合函数组合器](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators)的组合，跨越全部可用 CPU 核并行化。

##### ③ 多节点并行化

如果聚合查询的源表是[分片](https://youtu.be/vBjCJtw_Ei0?si=lZYrLGN04R7l0Uhq)的、分布在多个节点上，ClickHouse 就会跨越所有可用节点的所有可用 CPU 核来并行化聚合函数。

每个节点（并行地）用前述多核并行化技术在本地完成聚合。产出的部分聚合状态被流式发往发起节点（最初接收到这条聚合查询的节点）并由它合并：

![Elasticsearch_blog2_05.png](https://clickhouse.com/uploads/Elasticsearch_blog2_05_8cba60d720.png)

作为一项[优化](https://clickhouse.com/docs/en/operations/settings/settings#distributed-group-by-no-merge)，如果聚合查询的 GROUP BY 键是[分片键](https://clickhouse.com/docs/en/architecture/horizontal-scaling#shard)的前缀，发起节点就不必再合并部分聚合状态：合并作为最后一步在各节点本地完成，最终的聚合结果直接回流给发起节点。

##### 增量聚合

到目前为止讨论的所有技术都作用在「查询时」，也就是用户执行 `SELECT count(*) FROM ... GROUP BY ...` 的那一刻。如果同一条昂贵的聚合查询会被反复执行（比如每小时一次），或者要求亚秒级延迟但被查询的数据集太大，ClickHouse 还提供一项优化，把负载从查询时转移到写入时以及（主要是）后台 merge 时。具体来说，[前面提到的](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)部分聚合技术（基于 `partial aggregation states`）同样可以用在 [data part](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures-1) 层级，作用在（[并行](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#background_pool_size)的）[后台 part merge](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#insert-processing-1) 过程中。

这就产生了一种强大、高度可扩展的[持续数据汇总技术](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#approaches-for-continuous-data-summarization)，其结果是聚合查询会发现大部分数据已经被聚合过了。下图描绘了这一过程：

![Elasticsearch_blog2_06.png](https://clickhouse.com/uploads/Elasticsearch_blog2_06_8a694b0035.png)

① 用 [-State](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-state) 聚合函数组合器，可以让 ClickHouse 查询引擎只合并（并行执行通道[产出的](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)）部分聚合状态，[而不](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)去合并并计算最终结果：

```sql
 SELECT
    town,
    avgState(price) AS avg_price_state
FROM uk_price_paid
GROUP BY town;
```

> 当你在[执行](https://sql.clickhouse.com?query_id=EAI3T1FVZSGSRJFSSDCCQP)这条查询时，`avg_price_state` 里的部分聚合状态其实并不适合打印到屏幕上。

这些合并后的部分聚合状态随后可以作为 [data part](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#logical-and-physical-on-disk-data-structures-1) 写入一张引擎为 [AggregatingMergeTree](https://youtu.be/QDAJTKZT8y4) 的表：

```sql
INSERT INTO <table with AggregatingMergeTree engine>
SELECT
    town,
    avgState(price) AS avg_price_state
FROM uk_price_paid
GROUP BY town;
```

② 该表引擎会在后台 part merge 期间[继续](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#clickhouse)（并且[并行](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#background_pool_size)地）[增量](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#clickhouse)做部分聚合。合并后的结果，等价于对全部原始数据跑一遍聚合查询。

> [Materialized View](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse-3) 会自动完成上面的插入步骤。基于前面「各城镇平均房价」的例子，[这里](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#clickhouse-materialized-views)有一个具体示例。

③ 查询时，用 [-Merge](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-merge) 聚合函数组合器可以把部分聚合状态合并成最终的聚合值：

```sql
SELECT
    town,
    avgMerge(avg_price_state) AS avg_price
FROM <table with AggregatingMergeTree engine>
GROUP BY town;
```

{{< figure src="/images/posts/clickhouse/blog-0380-clickhouse_vs_elasticsearch_mechanics_of_count_aggregations/02-flow.svg" caption="增量聚合的三步：写入时用 -State 把部分聚合状态存进 AggregatingMergeTree，后台 merge 持续把这些状态两两合并（每条原始值只参与一次聚合），查询时用 -Merge 把状态折叠成最终值。" >}}

#### Elasticsearch

与 ClickHouse 相比，Elasticsearch 为其 [terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html)（Elasticsearch 中[用来](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#count-aggregations-in-clickhouse-and-elasticsearch)计算计数的机制）采用了完全不同的并行化方式。这导致其硬件利用效率低于 ClickHouse：

![Elasticsearch_blog2_07.png](https://clickhouse.com/uploads/Elasticsearch_blog2_07_fc1d7751f7.png)

`terms aggregation` 总是需要 size 参数（下文记作 `n`），而 Elasticsearch 用**每个 [shard](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch) 一个 CPU 线程**来跑这个聚合，与 CPU 核数无关。每个线程根据它处理的 shard 计算 shard 本地的 `top n` 结果（[默认](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#search-aggregations-bucket-terms-aggregation-order)按每组 `count` 从大到小）。shard 本地结果最终被汇总成全局 `top n` 最终结果。

Elasticsearch 对 `terms aggregation` 的多节点并行也类似。当 shard 分布在多个节点上时，每个节点（用上述技术）产出节点本地的 `top n` 结果，这些本地结果由协调节点（最初接收到聚合查询的节点）汇总为最终全局结果。

取决于数据在 shard 之间的分布，这种并行化方式存在潜在的精度问题。我们用一个例子说明：

![Elasticsearch_blog2_08.png](https://clickhouse.com/uploads/Elasticsearch_blog2_08_3f35a3f165.png)

我们假设要基于 [UK property prices 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)计算售出房产最多的前两个城镇。数据分布在两个 shard 上。上图抽象地展示了 ① 每个城镇的房产成交记录在 shard 本地的计数。每个处理线程 ② 返回 shard 本地的 `top 2` 结果，这些结果被 ③ 汇总成最终的全局 `top 2` 结果。但这个结果是错的。基于 shard 全局数据，正确的每城镇记录数是：

* `Town 1`：`11`
* `Town 2`：`8`
* `Town 3`：`9`
* `Town 4`：`9`

Elasticsearch 算出的 ③ 结果里，`Town 2` 的计数值和排名都是错的。精度可以通过分析返回的 [count errors](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#terms-agg-doc-count-error) 并调整 [shard size](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#search-aggregations-bucket-terms-aggregation-shard-size) 参数来提高——该参数让每个处理线程从每个 shard 返回比查询请求更大的 `top n` 结果，代价是内存占用与运行时长的增加。

> Elasticsearch 也会利用 SIMD 硬件单元，它[基于](https://cr.openjdk.org/~vlivanov/talks/2019_CodeOne_MTE_Vectors.pdf) JVM 的自动向量化和 Java [Panama Vector API](https://github.com/apache/lucene/pull/12311)。此外，[从](https://www.elastic.co/blog/whats-new-elasticsearch-platform-8-12-0) Elasticsearch 8.12 起，查询处理线程可以并行搜索[段（segment）](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)，但 `terms aggregation` 是[例外](https://www.elastic.co/blog/whats-new-elasticsearch-platform-8-12-0)。因为把上述技术作用在 segment 而不是 shard 上，会带来同样的精度问题。由于一个 shard 由多个 segment 组成，这还会让每个处理线程的工作量随 `shard size` 参数一起成倍增加。

{{< figure src="/images/posts/clickhouse/blog-0380-clickhouse_vs_elasticsearch_mechanics_of_count_aggregations/01-compare.svg" caption="两种 count 聚合模型的对照：ClickHouse 在列值、part、分片三级并行并精确合并部分聚合状态；Elasticsearch 每个 shard 固定一个线程算本地 top n，跨分片时计数默认近似，精度只能靠调大 shard_size 换取。" >}}

### 精度

#### Elasticsearch

如[上文](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#elasticsearch)所述，当被查询的数据分布在多个 [shard](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch) 上时，Elasticsearch 的 [terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html) 里的计数值[默认](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#terms-agg-doc-count-error)是**近似**的。结果精度可以通过分析返回的 [count errors](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#terms-agg-doc-count-error) 并调整 [shard size](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#search-aggregations-bucket-terms-aggregation-shard-size) 参数来提升，但这会增加运行时长与内存需求。

#### ClickHouse

ClickHouse 的 `count(*)` 聚合函数给出完全精确的结果。

ClickHouse 的 `count(*)` 聚合使用简单，不需要像 Elasticsearch 那样额外配置。

### （没有）limit 子句

#### Elasticsearch

受其[执行模型](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#elasticsearch)限制，不带 limit 子句的 count 聚合在 Elasticsearch 中是不可能的——用户必须始终指定 [size](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html#search-aggregations-bucket-terms-aggregation-size) 设置。即便把 size 设得很大，对高基数数据集的 bucket 聚合仍受 [max_buckets](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-settings.html#search-settings-max-buckets) 设置约束，否则就得用[昂贵的](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-composite-aggregation.html) composite aggregation[逐页翻结果](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-composite-aggregation.html)。

#### ClickHouse

ClickHouse 的 `count(*)` 聚合不受 size 限制。此外，当查询内存消耗超过用户指定的（可选）最大内存[阈值](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings-max_bytes_before_external_group_by)时，它[支持](https://clickhouse.com/docs/en/sql-reference/statements/select/group-by#group-by-in-external-memory)把临时结果溢写到磁盘。另外，与数据集大小无关，如果聚合中的分组列构成主键的前缀，ClickHouse [可以](https://clickhouse.com/docs/en/sql-reference/statements/select/group-by#group-by-optimization-depending-on-table-sorting-key)以极小的内存需求完成聚合。

再次说明，ClickHouse 的 `count(*)` 聚合相比 Elasticsearch 复杂度更低。

## 持续数据汇总的几种做法

无论数据库的聚合与查询处理效率多高，聚合[数十亿](https://clickhouse.com/blog/clickhouse-one-billion-row-challenge)甚至[数万亿](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)行（在[现代数据分析](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)场景中很典型）本质上都是昂贵的，因为要处理的数据量就摆在那里。

因此，专注分析型负载的数据库通常会把数据汇总作为一项构建块提供给用户，用来把写入的数据自动变换成一份汇总数据集——以[预聚合](https://www.youtube.com/watch?v=QUigKP7iy7Y&t=1s)的、通常[显著更小](https://youtu.be/QUigKP7iy7Y?si=1QyGJdYTdE7q16gH&t=179)的形式表示原始数据。查询利用这份预先算好的数据，在交互式场景中提供亚秒级延迟，例如前面提到的 [ClickPy 应用](https://clickpy.clickhouse.com/)。

Elasticsearch 与 ClickHouse 都内置了自动持续数据汇总的技术。它们的功能能力相同，但在实现、效率以及由此带来的计算成本上差异巨大。

### Elasticsearch

Elasticsearch 提供一种叫 [transforms](https://www.elastic.co/guide/en/elasticsearch/reference/current/transforms.html) 的机制，可以把已有索引批量转换成汇总索引，或者持续转换写入的数据。

基于 Elasticsearch 的[磁盘格式](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch)，我们在[这里](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#elasticsearch)详细描述了 transforms 的工作原理。

我们注意到 Elasticsearch 这种做法有三个缺点，即：

* **必须保留旧原始数据**：否则 transforms 无法正确重算聚合。

* **可扩展性差、计算成本高**：一旦在某个 [checkpoint](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#elasticsearch) 之后检测到某个 bucket 有新的原始文档，该 bucket 的全部数据都会被从不断增长的原始数据源索引里查出来并重新聚合。这无法扩展到十亿级、更不用说万亿级的文档集，并且会带来高昂的计算成本。

* **不是实时的**：在下一个[检查间隔](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#elasticsearch)到来之前，transforms 的预聚合目标索引与原始数据源索引并非同步。

> 仅针对时间序列 metric 数据，Elasticsearch 还提供 [downsampling](https://www.elastic.co/guide/en/elasticsearch/reference/current/downsampling.html) 技术，通过以更低粒度存储数据来缩减其占用。downsampling 是 [rollups](https://www.elastic.co/guide/en/elasticsearch/reference/8.13/xpack-rollup.html) 的后继，等价于一个 transform：把 metric 数据文档按其时间戳截断到固定时间间隔（例如小时、天、月或年）后分组，再施加一组固定聚合（`min`、`max`、`sum`、`value_count` 和 `average`）。它与 ClickHouse [链式物化视图](https://clickhouse.com/blog/chaining-materialized-views)的对比可以作为未来博客的主题。

### ClickHouse

ClickHouse 用[物化视图](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)配合 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree#aggregatingmergetree) 表引擎与[部分聚合状态](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)来做自动的、（与 Elasticsearch 相反）**增量**的数据变换。

基于 ClickHouse 的[磁盘格式](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#clickhouse)，我们在[这里](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#clickhouse)详细解释了增量物化视图的机制。

ClickHouse 物化视图相比 Elasticsearch transforms 有三个关键优势：

* **不依赖原始数据**：源表中的原始数据永远不会被查询，即使用户要执行精确的聚合计算也不会。这使得源表和预聚合目标表可以应用不同的 [TTL](https://clickhouse.com/docs/en/guides/developer/ttl) 设置。更进一步，在只需要执行同一组聚合查询的场景下，用户可以在预聚合完成后彻底丢弃源数据（用 [Null 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/null)）。

* **高可扩展性与低计算成本**：增量聚合专门为源表含数十亿甚至数万亿行的场景而设计。当某组出现新的原始数据行时，ClickHouse 不是去反复查询不断增长的源表、从属于同一组的全部既有行重算聚合值，而是只从新插入的原始数据行的取值算出[部分聚合状态](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-multi-core-parallelization)。这个状态会在后台与先前算出的状态[增量合并](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/continuous-data-transformation/README.md#clickhouse)。换句话说——每个原始数据值与其他原始数据值恰好只聚合一次。与对原始数据暴力聚合相比，这带来了急剧降低的计算成本。

* **实时**：当对原始数据源表的插入被成功确认时，预聚合目标表保证已是最新。

### 回填预聚合结果

在我们的[配套 benchmark 博客](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)中，我们用 Elasticsearch 的持续 transform 与 ClickHouse 中等价的物化视图，把写入的数据实时预聚合成独立的数据集。有时这样做并不可行。例如当很大一部分数据已经写入、重新摄入不可能或太昂贵，而新的、能从预聚合格式受益的查询又出现了。

#### Elasticsearch

我们在 Elasticsearch 中模拟这一场景：对已经摄入的[100 亿行数据集](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup#data)跑一个 `batch` transform，把计数预先算到独立数据集里，以加速 benchmark 中的一条聚合查询。`continuous` 与 `batch` transform 都使用前述基于 checkpoint 的机制。由于该机制的缺点——相同的值在 checkpoint 处被反复查询和聚合：

**通过 batch transform 回填花了整整 5 天**（并伴随可观的计算成本）。要等这么久，查询才能享受到预聚合数据的好处。

#### ClickHouse

在 ClickHouse 中，回填预聚合的做法是用一条 [INSERT INTO SELECT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select) 语句，[借助](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#variant-1---directly-inserting-into-the-target-table-by-using-the-materialized-views-transformation-query)物化视图的 SELECT 查询（变换逻辑）直接写入物化视图的目标表：

**对这份 100 亿行数据集，这只需要 [20 秒](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#variant-1---directly-inserting-into-the-target-table-by-using-the-materialized-views-transformation-query)，而不是整整 5 天**。

这 20 秒包含了对完整 100 亿行数据集做聚合、并把结果（以部分聚合状态的形式）写入目标表——此后物化视图就用这份结果来处理后续流入的数据。视原始数据集的基数而定，这可能是一种内存密集的做法，因为整个原始数据集被一次性聚合。用户也可以改用一种[需要极少内存的变体](https://github.com/ClickHouse/examples/tree/main/blog-examples/clickhouse-vs-elasticsearch#variant-2---table-to-table-copy-into-a-null-table-engine-table-with-a-connected-materialized-view)。

注意，这种「手工聚合原始数据集并把结果直接插入目标表」的 `20 秒 ClickHouse 方案`在 Elasticsearch 里不可行。理论上可以用 [reindex](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html)（索引到索引的复制）操作实现。但那样就要求原始数据集保留 [_source](https://github.com/ClickHouse/examples/blob/main/blog-examples/clickhouse-vs-elasticsearch/on-disk-format-and-insert-processing/README.md#elasticsearch) 数据（需要多得多的存储空间），还需要一套手工创建必要 checkpoint 的机制，以便在流式数据开始时正确接续预聚合过程。而在 ClickHouse 中，我们按上述方式完成回填后，物化视图会直接对新的流入数据继续做增量聚合。

## ClickHouse 中的高性能聚合

包括 ClickHouse 在内，大多数数据库实现 `GROUP BY` 时都用某种哈希聚合算法的变体：输入行的聚合值以分组列为键，存放在[哈希表](https://en.wikipedia.org/wiki/Hash_table)中并不断更新。选对哈希表的类型对性能至关重要。在底层，ClickHouse 用一个精巧的[哈希表框架](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)来实现聚合。视分组列的数据类型、估算基数及其他因素，每条聚合查询都会从 30 多种（截至 2024 年 4 月）不同实现中单独挑出最快的那个哈希表。ClickHouse 就是为在海量数据上做高性能聚合而专门构建的。

ClickHouse 是当今市场上[最快](https://benchmark.clickhouse.com/)的数据库之一，在数据分析上有若干鲜明特性：

* 最先进的[向量化](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#-simd-parallelization)查询引擎，跨全部服务器与集群资源[并行执行](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#clickhouse)，[把](https://clickhouse.com/blog/testing-the-performance-of-click-house)硬件压到理论极限

* [现代 SQL](https://www.youtube.com/watch?v=zhrOYQpgvkk) 方言与[丰富的数据类型](https://clickhouse.com/docs/en/sql-reference/data-types)，包括 map 和 array（外加 80 多个[处理](https://clickhouse.com/docs/en/sql-reference/functions/array-functions)数组的函数），让建模和[求解](https://clickhouse.com/blog/clickhouse-release-23-10#arrayfold)各类问题变得优雅而简单

* 90 多个内置[聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)，支持大数据集的增量聚合，外加强大的[聚合组合器](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators)用于[扩展](https://www.youtube.com/watch?v=7ApwD0cfAFI)其他聚合函数的行为

* 1000 多个常规数据处理[函数](https://clickhouse.com/docs/en/sql-reference/functions)，覆盖数学、地理、机器学习、时间序列等领域

* 完全[并行化的窗口函数](https://clickhouse.com/blog/clickhouse-release-23-11#parallel-window-functions)

* [并行 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)

* 原生支持从几乎[任意数据源](https://clickhouse.com/docs/en/engines/table-engines/integrations)加载 [90+ 种文件格式](https://clickhouse.com/docs/en/interfaces/formats)的数据

## 小结

本文对一个问题给出了深入的技术回答：为什么 ClickHouse 在处理 count 聚合（数据分析与日志/可观测性场景中的常见需求）时比 Elasticsearch [快得多、高效得多](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)。

我们解释了 ClickHouse 与 Elasticsearch 在 count 聚合上的并行化路径、结果质量差异与使用复杂度差异，也探讨了两者预计算计数的内置机制，并说明为什么 ClickHouse 的物化视图比 Elasticsearch 的 transforms 更高效、更适合处理十亿/万亿级行集。

我们建议阅读配套博客 [ClickHouse vs. Elasticsearch: The Billion-Row Matchup](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup)，看 ClickHouse 高性能聚合的实际表现。作为预告，这里给出部分 benchmark 结果：

![Elasticsearch_blog2_09.png](https://clickhouse.com/uploads/Elasticsearch_blog2_09_1eb54d8d50.png)

![Elasticsearch_blog2_10.png](https://clickhouse.com/uploads/Elasticsearch_blog2_10_6046d8912e.png)

![Elasticsearch_blog2_11.png](https://clickhouse.com/uploads/Elasticsearch_blog2_11_554086f6b8.png)

> 💡 **译注**：为什么 `terms aggregation` 天生无法精确？关键在于它返回的是「top n」而不是「全部分组的计数」。为了让协调节点能用有限内存合并，每个 shard 只回传自己认为最大的 n 个 bucket；如果某个词在 A 分片排第 4、在 B 分片排第 1，两边都只回传 top 3 时它就被丢掉了，合并后的全局排名自然失真。这也是为什么提高精度只能靠 `shard_size`——让每个 shard 多回传一些候选，代价是网络与内存。ClickHouse 的 `count(*)` 没有这个结构性缺陷，因为它回传的是完整的部分聚合状态（分组键 + 计数），合并是精确的。

## 总结

- 并行化粒度是分水岭：ClickHouse 并行到「列值 / part / 分片」三级并靠部分聚合状态精确合并；Elasticsearch 的 `terms aggregation` 卡在「每 shard 一线程」。
- 精度是结构性差异，不是配置问题：Elasticsearch 的近似来自 top n 的截断语义，`shard_size` 只能缓解；ClickHouse 的 `count(*)` 精确且零配置。
- 使用复杂度也不同：Elasticsearch 必须给 `size`，高基数还会撞上 `max_buckets`；ClickHouse 无 size 限制，内存超阈值可溢写磁盘。
- 持续汇总要选增量方案：ClickHouse 物化视图 + `AggregatingMergeTree` 让每条原始值只聚合一次，且不依赖源表留存。
- 回填成本差距最直观：同一份 100 亿行预聚合，Elasticsearch batch transform 5 天，ClickHouse `INSERT INTO SELECT` 20 秒。
- 适用边界：Elasticsearch 的优势在全文检索与倒排索引，把 `terms aggregation` 当作唯一计数手段时，硬件成本会被执行模型放大。
