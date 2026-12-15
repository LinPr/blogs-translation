# 优化分析负载：Redshift 与 ClickHouse 对比

> 原文标题：Optimizing Analytical Workloads: Comparing Redshift vs ClickHouse
> 原文链接：https://clickhouse.com/blog/redshift-vs-clickhouse-comparison
> 发布日期：2026-04-17
> 原文作者：Dale McDiarmid

---

## 核心要点

- 同一份 Ethereum 数据（8.32 亿行、Parquet 990GB），Redshift 压缩后 826.24 GiB，ClickHouse 压缩后 487.99 GiB，整体压缩率是 Redshift 的 2 倍；单表差距最大的是 contracts 表，达到 4.6 倍。
- 在 60 核 ClickHouse Cloud 单节点与 2×dc2.8xlarge（64 核 488GB）Redshift 集群的对比中，ClickBench 的 42 条查询平均快 2.5 倍。
- 具体到 Ethereum 查询：按周统计 Gas 用量的查询 Redshift 66.3 秒、ClickHouse 17 秒；改用近似分位数后 Redshift 直接报 `GROUP BY limit for approximate percentile_disc exceeded`，ClickHouse 只需 1.7 秒。
- Redshift 有两条硬限制让它在实时场景吃亏：每条查询都要编译执行计划（首次执行最多慢 2 秒），以及所有队列合计最多 50 个并发；ClickHouse Cloud 的 `max_concurrent_queries` 默认是 1000。
- 批量迁移走 `UNLOAD` → S3 Parquet → `s3Cluster` 两步式搬运，990GB / 8.32 亿行在 35 分钟内完成（导出 13 分 05 秒，导入 21 分 25 秒）。
- 增量同步有三条路：EventBridge + Redshift Data API 定时 UNLOAD、Lambda + `INSERT SELECT`、AWS Glue Python Shell 单作业直连；作者实际选的是前两者组合，因为 EventBridge 的规则目标无法把 SQL 放进 POST body 发给 ClickHouse。

## 导读

这是一篇站在「AWS 用户为什么把分析负载从 Redshift 搬到 ClickHouse」视角写的对比长文，不是泛泛的特性罗列，而是拿一份真实数据集把压缩率、查询耗时、迁移耗时、增量同步方案全部跑到数字。它回答三个问题：Redshift 在实时分析上到底卡在哪、ClickHouse 快多少、以及真要搬的话数据怎么过去。文中给了两种迁移形态——一次性批量搬，和用 EventBridge / Lambda / Glue 做持续增量——并诚实记录了每条路的限制（包括 EventBridge 那条走不通的原因）。如果你正在评估是否要在既有 Redshift 旁边加一层「加速层」，这篇的数字与坑清单可以直接拿去用。

---

![redshift_vs_clickhouse.png](https://clickhouse.com/uploads/redshift_vs_clickhouse_c34bab5821.png)

## 引言

Amazon Redshift 是一个云数据仓库，为结构化和半结构化数据提供报表与分析能力。它被设计用来在大型数据集上处理分析负载，采用与 ClickHouse 类似的列式数据库原理。作为 AWS 产品线的一部分，它常常是 AWS 用户满足分析数据需求时的默认选择。

虽然 Redshift 与 Amazon 生态的紧密集成对既有 AWS 用户很有吸引力，但把它用来支撑实时分析应用的用户，会发现自己需要一套为此更优化的方案。于是他们越来越多地转向 ClickHouse，以获得更好的查询性能和数据压缩——要么作为替代，要么作为「加速层」与既有 Redshift 负载并行部署。

本文探讨用户为什么把负载从 Redshift 迁到 ClickHouse，给出压缩率与查询性能提升的证据，并说明迁移数据的方式——既能批量搬，也能用 AWS EventBridge、AWS Lambda 和 AWS Glue 持续追加新数据。

## ClickHouse 与 Redshift

对深度投入 AWS 生态的用户来说，面对数据仓库需求时 Redshift 是自然之选。Redshift 与 ClickHouse 有一处重要差别：它的引擎针对的是需要复杂报表与分析查询的数据仓库负载。在所有部署形态下，以下两条限制都让 Redshift 难以承担实时分析负载：

* Redshift [会为每个查询执行计划编译代码](https://docs.aws.amazon.com/redshift/latest/dg/c-query-performance.html)，这给首次查询执行带来显著开销（在我们的测试中最多 2 秒）。当查询模式可预测、编译后的执行计划能存进[查询缓存](https://medium.com/@success.gritfeat/amazon-redshift-query-code-compilation-cache-153319fabef6)时，这份开销是值得的。但它给查询多变的交互式应用带来了麻烦。即便 Redshift 能用上这个代码编译缓存，ClickHouse 在大多数查询上仍更快——见下文「基准测试」与「ClickHouse 与 Redshift 查询对比」。
* Redshift [把所有队列的并发限制在 50](https://docs.aws.amazon.com/redshift/latest/dg/c_workload_mngmt_classification.html)，这对 BI 场景够用，但对高并发的分析应用并不合适。

反过来说，ClickHouse 虽然也能承担复杂分析查询，但它是为实时分析负载优化的——要么直接支撑应用，要么充当[仓库加速层](https://clickhouse.com/resources/engineering/how-to-choose-a-database-for-real-time-analytics-in-2026)。因此 Redshift 用户通常出于以下原因用 ClickHouse 替换或补充 Redshift：

* **ClickHouse 实现了更低的查询延迟**，包括查询模式多变、并发很高、同时承受流式写入的情况。即使在交互式面向用户的分析里不可避免的缓存未命中时，ClickHouse 依然能快速处理。
* **ClickHouse 对并发查询的上限高得多**，这对实时应用体验至关重要。在 ClickHouse 里，无论自管理还是云上，你都可以提升算力配额来达到应用每个服务所需的并发。允许的查询并发级别在 ClickHouse 里[可配置](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#max-concurrent-queries)，ClickHouse Cloud 默认为 1000。
* **ClickHouse 提供更好的数据压缩**，这让用户能减少总存储（从而降低成本），或者用同样的成本存更多数据、从中获得更多实时洞察。见下文「ClickHouse 与 Redshift 的存储效率」。

用户还欣赏 ClickHouse 对实时分析能力的广泛支持，例如：

* **大量专用分析函数**，用来缩短并简化查询语法，例如 [聚合组合子](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)和[数组函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/)
* **为简化分析查询而设计的 SQL 语法**，例如 ClickHouse 不强制 SELECT 里的别名
* **更好的[数据类型](https://clickhouse.com/docs/en/sql-reference/data-types)支持**，包括[超过 65k 字符的 String](https://docs.aws.amazon.com/redshift/latest/dg/r_Character_types.html#r_Character_types-varchar-or-character-varying)、[Enum 与 Array](https://docs.aws.amazon.com/redshift/latest/dg/c_unsupported-postgresql-datatypes.html)——这些在分析查询的 schema 里很常用
* **更好的[文件与数据格式](https://clickhouse.com/blog/data-formats-clickhouse-csv-tsv-parquet-native)支持**，相比 [Redshift 较为有限的选择](https://docs.aws.amazon.com/redshift/latest/dg/r_COPY.html)，分析数据的导入导出更简单
* **更好的[联邦查询能力](https://clickhouse.com/docs/en/engines/table-engines/integrations)**，能对多种数据湖与数据存储做即席查询，包括 [S3](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)、[MySQL](https://clickhouse.com/docs/en/engines/table-engines/integrations/mysql)、[Postgres](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql)、[MongoDB](https://clickhouse.com/docs/en/sql-reference/table-functions/mongodb)、[Delta Lake](https://clickhouse.com/docs/en/engines/table-engines/integrations/deltalake) 等等
* **二级索引与 Projection** —— ClickHouse 支持[二级索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)，其中包括[用于文本匹配的倒排索引](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/invertedindexes#usage)，也支持 [Projection](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#projections)，让用户能针对特定查询做优化。

### Redshift 的部署选项

部署 Redshift 时，用户有几个选项，各自对不同负载有不同优劣：

**[Redshift Serverless](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-serverless.html)** —— 这是 Redshift 产品线近期的新增项（[2022 年 7 月 GA](https://aws.amazon.com/about-aws/whats-new/2022/07/amazon-redshift-serverless-generally-available/)），把存储与计算分离，并根据查询负载自动开通与伸缩仓库容量。它与 [ClickHouse Cloud](https://clickhouse.com/cloud) 类似，都是全托管的、实例会自动升级。可用算力以自定义的 [Redshift Processing Units（RPU）](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-capacity.html)计量（约等于两个 vCPU 加 16GB 内存），用户为其设置上限（默认 128）。计费包括存储的数据量，以及仓库活跃期间消耗的算力，粒度 1 秒、最短计费 1 分钟。虽然[调整 RPU 上限会造成明显的停机](https://chariotsolutions.com/blog/post/first-look-at-amazon-redshift-serverless/)，但这个形态适合性能不敏感、负载有波动且可能有空闲时段的即席分析。不过它不太适合高并发、或者可能无上限且不可预测的查询负载，例如按用户数决定负载的应用。此外，如果延迟很关键，用户通常更倾向前面的预置型选择。

**[Redshift Provisioned](https://docs.aws.amazon.com/redshift/latest/mgmt/overview.html)** —— 这是 Redshift 最初的形态，近期也有新增和改进，给用户几个选择：

* **[DC2 节点](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html)** —— 基于本地 SSD 存储、为计算密集型数据仓库设计，查询延迟是关键。Redshift [建议这类节点用于压缩后小于 1TB 的数据集](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html)。用户可以选择具体的[节点规格与节点数量](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html#rs-upgrading-to-ra3)来提升总容量。
* **[RA3 节点](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html)** —— 这类节点提供更高的存储计算比，并在本地磁盘写满后把数据卸载到 S3，用的是名为 [Managed Storage](https://aws.amazon.com/blogs/big-data/use-amazon-redshift-ra3-with-managed-storage-in-your-modern-data-architecture/) 的特性。这一能力与 ClickHouse Cloud 的 shared-nothing 架构相仿：本地磁盘充当缓存，S3 提供无上限的存储容量。但要注意，与 ClickHouse Cloud 不同，Redshift 里的数据仍与特定节点绑定，存储与计算无法完全独立地伸缩与计费。存储成本与数据实际所在位置（本地磁盘还是 S3）无关，用户[只为用到的 managed storage 付费](https://aws.amazon.com/redshift/pricing/)。

本文余下部分，我们展示 Redshift 用户如何把数据批量迁到 ClickHouse，以及在并行部署时如何让两个系统之间的数据保持同步。

## 环境与数据集

本文示例使用 [ClickHouse Cloud](https://clickhouse.cloud/signUp?loc=blog-redshift)，它有免费试用，足以完成我们覆盖的场景。我们使用 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 上一个公开的云环境，共 720 GB 内存、180 vCPU、三个节点（注意我们的基准测试只用了其中一个节点）。所有步骤也兼容运行最新版本的自管理 ClickHouse 部署。

我们使用 [BigQuery 公开项目](https://console.cloud.google.com/marketplace/details/ethereum/crypto-ethereum-blockchain?filter=solution-type:dataset&filter=category:finance&project=clickhouse-cloud)里可用的 Ethereum 加密货币数据集，这也是我们在早前那篇[对比 ClickHouse 与 BigQuery](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)的文章里用过的。与那篇文章类似，我们把这份数据集的细节探索留到后续博客，但推荐阅读 Google 关于[它是如何构建的](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset)以及[后续那篇](https://cloud.google.com/blog/products/data-analytics/introducing-six-new-cryptocurrencies-in-bigquery-public-datasets-and-how-to-analyze-them)关于查询这份及其他加密数据集的博客。阅读本文不需要任何加密领域的先验知识，感兴趣的读者可以参考 [Ethereum 入门](https://ethereum.org/en/developers/docs/intro-to-ethereum)。Google 在这份数据集上记录了不少优秀查询，我们会在后文引用。我们把等价的 ClickHouse 与 Redshift 查询整理在[这里](https://github.com/ClickHouse/examples/tree/main/ethereum)，欢迎贡献。

数据集包含四张表：

* [Transactions](https://ethereum.org/en/developers/docs/transactions/) —— 来自账户的加密签名指令，例如把货币从一个账户转到另一个账户
* [Blocks](https://ethereum.org/en/developers/docs/blocks/) —— 交易的批次，带有链上前一个区块的哈希
* [Traces](https://medium.com/google-cloud/how-to-query-balances-for-all-ethereum-addresses-in-bigquery-fb594e4034a7) —— 内部交易，可用来查询所有 Ethereum 地址及其余额
* [Contracts](https://ethereum.org/en/developers/docs/smart-contracts/) —— 运行在 Ethereum 区块链上的程序

这些表代表完整数据的一个子集，覆盖了最常见的查询，同时体量可观。由于 AWS 并未提供这份数据集，可以用优秀的 [Ethereum ETL](https://github.com/blockchain-etl/ethereum-etl) 工具生成——已有 PR 支持[以 ClickHouse 作为目标端](https://github.com/blockchain-etl/ethereum-etl/pull/422)。另外，我们也在 s3 bucket `s3://datasets-documentation/ethereum/` 里放了一份数据快照供用户探索，并放在[我们的公开 playground](https://sql.clickhousecom/play?user=play#U0hPVyBUQUJMRVMgSU4gZXRoZXJldW0=) 里持续更新。完整的最新版数据也可以在 gcs bucket `gs://clickhouse_public_datasets/ethereum` 找到。

### 把数据加载进 Redshift

在我们的示例里，假定数据已经加载进 Redshift。感兴趣的读者可以看我们如何用 BigQuery 的[导出能力](https://cloud.google.com/bigquery/docs/omni-aws-export-results-to-s3)把数据从 BigQuery 以 Parquet 格式导出到 S3（Google 维护着一份最新副本）。完整 schema 与加载 Parquet 文件的全部步骤可以看[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/schemas)。选择 Parquet 是因为它是对 [Redshift 最高效的格式](https://docs.aws.amazon.com/redshift/latest/dg/c-spectrum-external-performance.html)。

遗憾的是这项任务我们无法使用 COPY 命令，因为有些列加载不进去（例如字符串长度超过 [Redshift 的 65k 字符上限](https://docs.aws.amazon.com/redshift/latest/dg/r_Character_types.html)），或者加载时需要做日期转换。因此我们的示例使用 Redshift 的[Spectrum 查询 S3 数据能力](https://docs.aws.amazon.com/redshift/latest/dg/c-using-spectrum.html)，用[外部表](https://docs.aws.amazon.com/redshift/latest/dg/c-spectrum-external-tables.html)暴露 s3 文件，再通过 [INSERT INTO SELECT](https://docs.aws.amazon.com/redshift/latest/dg/c_Examples_of_INSERT_30.html)（可以只选部分列并做 CAST）把数据插入最终的表。

schema 用 `ANALYZE COMPRESSION` 命令优化过，以识别最有效的编码。我们使用的排序键与[早前那篇 BigQuery 文章](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)里为这份数据集建立的排序键相同。

## ClickHouse 与 Redshift 的存储效率

对关心数据加载细节、以及想让 ClickHouse 与 Redshift 保持同步的读者，我们在下文提供了相关内容。不过为了突出迁到 ClickHouse 的价值，我们先给出上述数据集在两个系统里的体积汇总。截至写作时，还无法得到 Redshift 中数据的未压缩体积——因此我们只对两边测压缩后体积。完整的表 schema 与所用编码见下文「把 Redshift 表迁移到 ClickHouse」一节。

### 测量 Redshift 表体积

这条信息可以用一个简单查询拿到。

```sql
SELECT "table", size, tbl_rows, unsorted, pct_used, diststyle  FROM SVV_TABLE_INFO WHERE "table" = 'blocks'

?column?    size    tbl_rows    unsorted    pct_used
blocks      11005   16629116    0           0.0005
```

`unsorted` 字段预期为 0。如果不是，用户可以跑一条 [`VACUUM`](https://docs.aws.amazon.com/redshift/latest/dg/r_VACUUM_command.html) 命令在后台对未排序的行排序，以获得更优压缩。返回的 `size` 单位是 MB，可以与 ClickHouse 的压缩后存储比较。查询还返回分布方式，因为它会[影响总体积](https://aws.amazon.com/premiumsupport/knowledge-center/redshift-cluster-storage-space/)。我们的表都配置为 AUTO，让 Redshift 自由分配合适的[分布方式并随表体积调整](https://docs.aws.amazon.com/redshift/latest/dg/c_choosing_dist_sort.html)。除了我们最小的表 blocks，其余表都选中了 [EVEN](https://docs.aws.amazon.com/redshift/latest/dg/c_choosing_dist_sort.html) 分布方式，意味着数据按轮询方式发到各节点。我们按 [`ANALYZE COMPRESSION`](https://docs.aws.amazon.com/redshift/latest/dg/r_ANALYZE_COMPRESSION.html) 为每列选出的最优压缩算法做了配置（见下文「压缩」）。

下表是我们从 serverless 实例采集的 Redshift 存储统计。

| 表名 | 总行数 | 压缩后体积 | 分布方式 |
|------|-------:|-----------:|----------|
| blocks | 16629116 | 10.74GB | AUTO(KEY(number)) |
| contracts | 57394746 | 12.51GB | AUTO(EVEN) |
| transactions | 1874052391 | 187.53GB | AUTO(EVEN) |
| traces | 6377694114 | 615.46GB | AUTO(EVEN) |

### 测量 ClickHouse 表体积

ClickHouse 里表的压缩后体积可以查 `system.columns` 表得到。

```sql
SELECT
    table,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size
FROM system.columns
WHERE database = 'ethereum'
GROUP BY table
ORDER BY sum(data_compressed_bytes) DESC

┌─table───────────┬─compressed_size─┬
│ traces          │ 339.95 GiB      │
│ transactions    │ 139.94 GiB      │
│ blocks          │ 5.37 GiB        │
│ contracts       │ 2.73 GiB        │
└─────────────────┴──────────────────
```

### 对比

下表把我们上面的测量汇总比较，同时列出 Parquet 体积，并算出 ClickHouse 与 Redshift 的存储比。

| 表 | Parquet 体积（SNAPPY） | Redshift 体积（压缩后） | ClickHouse 体积（压缩后） | ClickHouse/Redshift 比 |
|----|------:|------:|------:|-----:|
| transactions | 252.4 GiB | 187.53 GiB | 139.94 GB | 1.3 |
| blocks | 10.9 GiB | 10.74 GiB | 5.37 GB | 2 |
| traces | 710.1 GiB | 615.46 GiB | 339.95 | 1.8 |
| contracts | 16.0 GiB | 12.51 GiB | 2.73 GB | 4.6 |
| **合计** | **989.4 GiB** | **826.24 GiB** | **487.99 GiB** | **2** |

如表中所示，ClickHouse 对数据的压缩比最优配置的 Redshift schema 更高效，在这份数据集上总体达到 2 倍。

## 基准测试

为了给出查询性能对比，我们按 [benchmarks.clickhouse.com](https://benchmark.clickhouse.com) 上详述的方法，在一个 2 节点 dc2.8xlarge 集群上跑了基准测试——总计 64 核、488GB 内存——步骤见[这里](https://github.com/ClickHouse/ClickBench/tree/main/redshift)。AWS 建议该机型用于压缩后小于 1TB 的计算密集型负载。我们把结果与单个 60 核、240GB 内存的 ClickHouse Cloud 节点作对比。该基准的完整方法（在一个 1 亿行的 Web 分析数据集上跑 42 条查询）详见[仓库](https://github.com/ClickHouse/ClickBench/)。结果如下，也可以从 [benchmark.clickhouse.com](https://benchmark.clickhouse.com) 查看交互版本。

![detailed-comparison.png](https://clickhouse.com/uploads/detailed_comparison_771d12a3fb.png)

如所示，我们 60 核的 ClickHouse Cloud 节点平均比可比的 Redshift 集群快 2.5 倍。欢迎在基准站点上探索其他对比——那里有些 Redshift 集群的[资源配置要高得多](https://benchmark.clickhouse.com)。

## 把 Redshift 表迁移到 ClickHouse

Redshift 与 ClickHouse 都建立在列式存储之上，因此两个系统里处理表的方式很相似。

### 数据类型

在 ClickHouse 与 Redshift 之间搬数据的用户会立刻发现，ClickHouse 提供的类型范围更广，限制也更少。Redshift 要求用户指定字符串的可能长度，即便是变长的；ClickHouse 则把这个限制和负担从用户身上卸掉，直接以字节形式存储字符串而不做编码。因此 ClickHouse 的 [String 类型](https://clickhouse.com/docs/en/sql-reference/data-types/string)没有长度上限，也不需要指定长度。

此外用户还能用上 Array、Tuple 和 Enum——这些在 Redshift 里不是一等公民（虽然 Array/Struct 可以用 SUPER 模仿），也是用户常见的抱怨点。ClickHouse 还允许[聚合状态](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states#working-with-aggregation-states)在查询时、甚至存进表里持久化。这让数据可以[预聚合](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction)（通常用物化视图），能显著提升常见查询的性能。

下表把每个 Redshift 类型映射到等价的 ClickHouse 类型：

| Redshift | ClickHouse |
|----------|------------|
| [SMALLINT](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-integer-types) | [Int8](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint)* |
| [INTEGER](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-integer-types) | [Int32](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint)* |
| [BIGINT](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-integer-types) | [Int64](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint)* |
| [DECIMAL](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-decimal-or-numeric-type) | [UInt128、UInt256、Int128、Int256](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint)、[Decimal(P, S)、Decimal32(S)、Decimal64(S)、Decimal128(S)、Decimal256(S)](https://clickhouse.com/docs/en/sql-reference/data-types/decimal)——可支持更高精度与更宽范围 |
| [REAL](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-floating-point-types) | [Float32](https://clickhouse.com/docs/en/sql-reference/data-types/float) |
| [DOUBLE PRECISION](https://docs.aws.amazon.com/redshift/latest/dg/r_Numeric_types201.html#r_Numeric_types201-floating-point-types) | [Float64](https://clickhouse.com/docs/en/sql-reference/data-types/float) |
| [BOOLEAN](https://docs.aws.amazon.com/redshift/latest/dg/r_Boolean_type.html) | [Bool](https://clickhouse.com/docs/en/sql-reference/data-types/boolean) |
| [CHAR](https://docs.aws.amazon.com/redshift/latest/dg/r_Character_types.html#r_Character_types-char-or-character) | [String](https://clickhouse.com/docs/en/sql-reference/data-types/string)、[FixedString](https://clickhouse.com/docs/en/sql-reference/data-types/fixedstring) |
| [VARCHAR](https://docs.aws.amazon.com/redshift/latest/dg/r_Character_types.html#r_Character_types-varchar-or-character-varying)** | [String](https://clickhouse.com/docs/en/sql-reference/data-types/string) |
| [DATE](https://docs.aws.amazon.com/redshift/latest/dg/r_Datetime_types.html#r_Datetime_types-date) | [Date32](https://clickhouse.com/docs/en/sql-reference/data-types/date32) |
| [TIMESTAMP](https://docs.aws.amazon.com/redshift/latest/dg/r_Datetime_types.html#r_Datetime_types-timestamp) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime)、[DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |
| [TIMESTAMPTZ](https://docs.aws.amazon.com/redshift/latest/dg/r_Datetime_types.html#r_Datetime_types-timestamptz) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime)、[DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |
| [GEOMETRY](https://docs.aws.amazon.com/redshift/latest/dg/geospatial-overview.html) | [Geo 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo) |
| [GEOGRAPHY](https://docs.aws.amazon.com/redshift/latest/dg/geospatial-overview.html) | [Geo 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo)（发展程度较低，例如没有坐标系支持——可以用[函数](https://clickhouse.com/docs/en/sql-reference/functions/geo/)模拟） |
| [HLLSKETCH](https://docs.aws.amazon.com/redshift/latest/dg/r_HLLSKTECH_type.html) | [AggregateFunction(uniqHLL12, X)](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction) |
| [SUPER](https://docs.aws.amazon.com/redshift/latest/dg/r_SUPER_type.html) | [Tuple](https://clickhouse.com/docs/en/sql-reference/data-types/tuple)、[Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested)、[Array](https://clickhouse.com/docs/en/sql-reference/data-types/array)、[JSON](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-semi-structured/#relying-on-schema-inference)、[Map](https://clickhouse.com/docs/en/sql-reference/data-types/map) |
| [TIME](https://docs.aws.amazon.com/redshift/latest/dg/r_Datetime_types.html#r_Datetime_types-time) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime)、[DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |
| [TIMETZ](https://docs.aws.amazon.com/redshift/latest/dg/r_Datetime_types.html#r_Datetime_types-timetz) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime)、[DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |
| [VARBYTE](https://docs.aws.amazon.com/redshift/latest/dg/r_VARBYTE_type.html)** | [String](https://clickhouse.com/docs/en/sql-reference/data-types/string) 配合 [Bit](https://clickhouse.com/docs/en/sql-reference/functions/bit-functions) 与 [Encoding](https://clickhouse.com/docs/en/sql-reference/functions/encoding-functions/#hex) 函数 |

\* ClickHouse 还支持范围更宽的无符号整数，即 [UInt8、UInt16、UInt32、UInt64](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint)。

\** ClickHouse 的 String 类型默认无长度限制，但可以用[约束（Constraints）](https://clickhouse.com/docs/en/sql-reference/statements/create/table#constraints)把它限定到特定长度。

面对 ClickHouse 的多个可选类型时，考虑数据的实际范围，选够用的最小那个。

### 压缩

[ClickHouse](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#general-purpose-codecs) 与 [Redshift](https://docs.aws.amazon.com/redshift/latest/dg/c_Compression_encodings.html) 都支持常见压缩算法，包括 `ZSTD`。除了对整数与日期序列使用[增量编码（delta encoding）](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)之外，我们通常发现 `ZSTD` 是适用面最广、在多数情况下效果最好的压缩算法。

Redshift 允许在用 `COPY` 命令加载数据时，通过 `COMPUPDATE ON` 选项自动探测每列的最佳压缩算法（对导入的数据类型有些限制，例如 Parquet 不支持）。我们通常发现它也为大多数列建议 `ZSTD`，与我们的结论一致。另外，用户可以用 [`ANALYZE COMPRESSION`](https://docs.aws.amazon.com/redshift/latest/dg/r_ANALYZE_COMPRESSION.html) 命令请求一份带预计空间节省的最优 schema。我们把这些建议应用到了所有表 schema 上。

目前 ClickHouse 里的编码必须在建表时指定。不过它们可以组合使用（例如 `CODEC(Delta, ZSTD)`）。此外 ClickHouse 允许调整这些压缩算法，通常是用压缩或解压速度换空间（例如 `ZSTD(9)` 相比 `ZSTD(3)` 压缩率更高，代价是压缩更慢，但查询时的解压性能基本一致）。这种更强的可调性帮助 ClickHouse 达到更高的压缩率。

### 排序键

ClickHouse 与 Redshift 都有「排序键」的概念，它定义了数据存储时的排序方式。Redshift 用 [SORTKEY](https://docs.aws.amazon.com/redshift/latest/dg/r_CREATE_TABLE_NEW.html) 子句定义排序键：

```sql
CREATE TABLE some_table(...) SORTKEY (column1, column2)
```

相比之下，ClickHouse 用 ORDER BY 子句指定排序顺序：

```sql
CREATE TABLE some_table(...) ENGINE = MergeTree ORDER BY (column1, column2)
```

在多数情况下，假设你用的是默认的 [COMPOUND 类型](https://docs.aws.amazon.com/redshift/latest/dg/t_Sorting_data.html)，用户可以在 ClickHouse 里沿用与 Redshift 相同的排序键列和顺序。数据写入 Redshift 之后，你应该跑 [VACUUM](https://docs.aws.amazon.com/redshift/latest/dg/r_VACUUM_command.html) 与 [ANALYZE](https://docs.aws.amazon.com/redshift/latest/dg/r_ANALYZE.html) 命令，重新排序新写入的数据并更新查询规划器所需的统计信息——否则未排序的空间会不断增长。ClickHouse 不需要这类过程。

Redshift 为排序键提供了几个便利特性。一是自动排序键（SORTKEY AUTO），入门时可能合适，但[排序键最优](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-cardinality/)时，显式指定排序键才能保证最佳性能与存储效率。二是 [`INTERLEAVED`](https://docs.aws.amazon.com/redshift/latest/dg/r_CREATE_TABLE_NEW.html) 排序键，它给排序键中一部分列相同权重，从而在查询用到一或多个次要排序列时提升性能。ClickHouse 支持显式的 [Projection](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection/)，能达成同样效果，只是配置方式略有不同。

用户需要意识到，「主键」这个概念在 ClickHouse 和 Redshift 里含义不同。在 Redshift 里，主键类似传统关系数据库的[概念](https://en.wikipedia.org/wiki/Primary_key)，意图是施加约束。但 Redshift 并不严格执行它们，而是把它们当作[查询规划器](https://docs.aws.amazon.com/redshift/latest/dg/c_best-practices-defining-constraints.html)与[节点间数据分布](https://docs.aws.amazon.com/redshift/latest/dg/c_choosing_dist_sort.html)的提示。在 ClickHouse 里，主键指用于构建[稀疏主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)的列，用来确保数据在磁盘上有序，从而最大化压缩，同时避免主索引膨胀、浪费内存。

### 示例表

在这个例子里，我们假定数据只存在于 Redshift，并且不熟悉等价的 ClickHouse Ethereum schema。任何 Redshift 表的当前 schema 都可以用下面的查询取出：

```sql
SHOW TABLE <schema>.<table>
```

例如 blocks 表：

```sql
CREATE TABLE public.blocks (
        number bigint NOT NULL ENCODE zstd distkey,
        hash character(66) ENCODE zstd,
        parent_hash character(66) ENCODE zstd,
        nonce character(18) ENCODE zstd,
        sha3_uncles character(66) ENCODE zstd,
        logs_bloom character(514) ENCODE zstd,
        transactions_root character(66) ENCODE zstd,
        state_root character(66) ENCODE zstd,
        receipts_root character(66) ENCODE zstd,
        miner character(42) ENCODE zstd,
        difficulty numeric(38, 0) ENCODE az64,
        total_difficulty numeric(38, 0) ENCODE az64,
        SIZE bigint ENCODE zstd,
        extra_data CHARACTER varying(66) ENCODE zstd,
        gas_limit bigint ENCODE zstd,
        gas_used bigint ENCODE zstd,
        timestamp timestamp WITHOUT TIME ZONE ENCODE RAW,
        transaction_count bigint ENCODE zstd,
        base_fee_per_gas bigint ENCODE zstd,
PRIMARY KEY (number)) DISTSTYLE AUTO SORTKEY (timestamp);
```

完整的 Redshift schema 见[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/schemas)。某些表在插入 Redshift 之前从原始数据集里删掉了一些列，因为它们的长度超过了 Redshift 字符串 65k 的上限，例如 transactions 的 `input` 列。

下面给出 blocks 的 schema，以及在 ClickHouse 里建等价表的语句。如果没有指定编码，则使用 `ZSTD(1)` 作为压缩算法，因为那是 ClickHouse Cloud 的默认设置。

```sql
CREATE TABLE blocks
(
    `number` UInt32 CODEC(Delta(4), ZSTD(1)),
    `hash` String,
    `parent_hash` String,
    `nonce` String,
    `sha3_uncles` String,
    `logs_bloom` String,
    `transactions_root` String,
    `state_root` String,
    `receipts_root` String,
    `miner` String,
    `difficulty` Decimal(38, 0),
    `total_difficulty` Decimal(38, 0),
    `size` UInt32 CODEC(Delta(4), ZSTD(1)),
    `extra_data` String,
    `gas_limit` UInt32 CODEC(Delta(4), ZSTD(1)),
    `gas_used` UInt32 CODEC(Delta(4), ZSTD(1)),
    `timestamp` DateTime CODEC(Delta(4), ZSTD(1)),
    `transaction_count` UInt16,
    `base_fee_per_gas` UInt64
)
ENGINE = MergeTree
ORDER BY timestamp
```

我们为这些 schema 做了基础优化，用合适的类型与编码把存储压到最小。例如我们没有把列设成 Nullable——尽管它们在原始 schema 里是可空的——因为对大多数查询来说，没必要区分默认值和 Null 值。用默认值可以避免 Nullable 带来的额外 [UInt8 列开销](https://clickhouse.com/docs/en/optimize/avoid-nullable-columns)。其他方面我们保留了很多默认设置，包括沿用与 Redshift 相同的 ORDER BY 键。

你可以再跑一条查询来确定数据范围与基数，从而选出最合适的 ClickHouse 类型。博客[「用 Schema 与编码优化 ClickHouse」](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)对这个话题有更深入的探讨。我们已经把 schema 优化的完整分析留到后续专讲这份数据集的博客。

```sql
SELECT
 MAX(number) AS max_number,
 MIN(number) AS min_number,
 MAX(size) AS max_size,
 MIN(size) AS min_size
FROM blocks

max_number    min_number    max_size    min_size
16547585      0             1501436     514
```

{{< figure src="/images/posts/clickhouse/blog-0803-redshift-vs-clickhouse-comparison/01-flow.svg" caption="批量迁移的搬运路径：Redshift 用 UNLOAD 按 slice 并行导出 Parquet 分片到 S3，ClickHouse 再用 s3Cluster 按文件并行读入——两段都能并行，是因为中间落在 S3 上的是一批文件而不是单一大文件。" >}}

## 把数据从 Redshift 搬到 ClickHouse

Redshift 支持通过 [UNLOAD](https://docs.aws.amazon.com/redshift/latest/dg/r_UNLOAD.html) 命令把数据导出到 S3。反过来，数据可以用 [s3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)导入 ClickHouse。这种「经 S3 中转」的两步式做法有几个好处：

* Redshift 的 UNLOAD 功能支持通过标准 SQL 查询过滤，只导出一个子集。
* Redshift 支持导出成 [Parquet、JSON 和 CSV](https://docs.aws.amazon.com/redshift/latest/dg/r_UNLOAD.html) 格式，以及[多种压缩类型](https://docs.aws.amazon.com/redshift/latest/dg/r_UNLOAD.html)——ClickHouse 全都支持。
* S3 支持[对象生命周期管理](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)，可以让已经导出并被 ClickHouse 导入的数据在指定时间后被删除。
* [导出会自动产生多个文件](https://docs.aws.amazon.com/redshift/latest/dg/t_Unloading_tables.html)，让导出可以并行化，每个文件上限 6.2GB。这对 ClickHouse 有利，因为它让导入也能并行。这种并行发生在 slice 层，每个 slice 生成一个或多个文件。
* [AWS 不对卸载到 S3 的数据收费](https://aws.amazon.com/redshift/pricing/)，前提是 Redshift 与该 bucket 在同一 region。不过用户仍需为导出查询消耗的计算资源付费（如果用 Redshift Serverless），以及 S3 的存储费用。

### 从 Redshift 导出数据到 S3

要把 Redshift 表的数据导出到 S3 bucket 里的文件，先确保 bucket 已创建，并[授予 Redshift 访问权限](https://docs.aws.amazon.com/redshift/latest/mgmt/copy-unload-iam-role.html)。我们可以用 UNLOAD 命令把 Redshift 表的数据导出。可以通过 SELECT 语句限制只导出部分列：

```sql
UNLOAD ('SELECT * FROM some_table')
TO 's3://my_bucket_name/some_table_'
iam_role 'arn:aws:...' PARQUET
ALLOWOVERWRITE
```

![Exporting Data from Redshift to S3](https://clickhouse.com/uploads/Exporting_Data_from_Redshift_to_S3_e75fe8d2a2.png)

我们选择面向列的 [Parquet](https://parquet.apache.org/) 格式导出，因为它在存储效率和[导出速度（其他格式的 2 倍）](https://docs.aws.amazon.com/redshift/latest/dg/r_UNLOAD.html)上都是好选择，也便于 ClickHouse 读取优化。这项操作的耗时取决于分配给 Redshift 集群的资源（与 slice 数）以及 region 是否就近。我们把 S3 与 Redshift 放在同一 region 以提高吞吐并控制成本。下面是我们各表在预置型与 serverless（限制 128 RPU）Redshift 集群上的导出耗时。对体积较小的 blocks 数据，我们用 `MAXFILESIZE` 设置把 Parquet 文件限制在 `100MB`。这既让 Redshift 能把导出并行化，也有助于 ClickHouse 导入。其他表我们依赖默认的文件切分，以 6.2GB 为上限生成多个文件。

| 表 | 文件数 | Parquet 体积（GB） | Redshift Serverless（128 RPU） | Redshift（2×dc2.8xlarge） |
|----|------:|------:|------:|------:|
| Blocks | 128 | 10.9GiB | 4.9s | 18.4s |
| Contracts | 128 | 16.0 GiB | 2m 43.9s | 22.5s |
| Transactions | 128 | 252.4 GiB | 4m 40s | 10m 14.1s |
| Traces | 128 | 710.1 GiB | 5m 36.1s | 29m 37.8s |

细心的读者会注意到所有类型都是 128 个文件。这是因为 Redshift 在 slice 层并行（对 UNLOAD 来说似乎相当于一个 RPU），每个 slice 至少产生一个文件，文件超过 6.2GB 时会产生多个。这里用的 serverless 实例可用资源明显更多（约 256 核），这也是它导出快得多的原因。

### 从 S3 导入数据到 ClickHouse

我们用 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)把 S3 里的数据加载进 ClickHouse。在执行下面这条 INSERT 之前，表已经预先建好。

```sql
SET parallel_distributed_insert_select = 1
INSERT INTO blocks
SELECT * FROM s3Cluster('default', 'https://dalem-bucket.s3.eu-west-1.amazonaws.com/export/blocks/*.parquet')

0 rows in set. Elapsed: 14.282 sec. Processed 16.63 million rows, 19.26 GB (1.16 million rows/s., 1.35 GB/s.)
```

我们用了 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 函数，它是 [s3](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/) 函数的分布式变体。这让 ClickHouse Cloud 的全部集群资源都能用于读写。设置 [`parallel_distributed_insert_select=1`](https://clickhouse.com/docs/en/operations/settings/settings#parallel_distributed_insert_select) 确保插入并行化，并且数据被插入到读取它的同一个节点，写入时跳过发起节点。我们没有提供认证密钥，因为用的 bucket 是公开的，但私有 bucket [也是支持的](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)。

某些情况下，你需要把导出的 Parquet 列映射到等价的 ClickHouse 数据类型。例如 Redshift 不支持 Array。对 `function_sighashes` 这类在原始数据集里是数组的列，Redshift 里用 [SUPER 类型](https://docs.aws.amazon.com/redshift/latest/dg/r_SUPER_type.html)表示。这在 Parquet 里没有等价表示，于是该列被导出成 String。下面我们把它在 ClickHouse 里映射回 Array 类型。

```sql
INSERT INTO contracts
SELECT
    address,
    bytecode,
    replaceAll(ifNull(function_sighashes, '[]'), '"', '\'') AS function_sighashes,
    is_erc20,
    is_erc721,
    block_timestamp,
    block_number,
    block_hash
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/ethereum/contracts/*.parquet')

0 rows in set. Elapsed: 21.239 sec. Processed 57.39 million rows, 58.11 GB (2.70 million rows/s., 2.74 GB/s.)
```

我们对每张表都重复了这一过程，并把耗时记录如下。用这个方法，我们在 35 分钟内把约 1TB、83 亿行数据从 Redshift 搬到了 ClickHouse。

| 表 | 行数 | 数据体积（Parquet） | Redshift 导出 | ClickHouse 导入 |
|----|-----:|------:|------:|------:|
| blocks | 16629116 | 10.9GiB | 4.9s | 14.28 s |
| contracts | 57394746 | 16.0 GiB | 2m 43.9s | 21.24 s |
| transactions | 1874052391 | 252.4 GiB | 4m 40s | 5 mins, 15 s |
| traces | 6377694114 | 710.1 GiB | 5m 36.1s | 15 mins 34 s |
| **合计** | **83.2 亿** | **990GB** | **13m 5secs** | **21m 25s** |

## 处理新数据

上面的做法很适合批量加载静态数据集，或者一个有变化的数据集的历史部分。但它没有解决 Redshift 表持续收到新数据、而这些数据又需要导出到 ClickHouse 的情况。

### 前提假设

本文余下部分，我们假设：

* 数据是只追加、不可变的。不需要选择性地更新行，但删除较老的数据是预期内的，下文会说明。
* 数据上存在时间维度或自增的数字标识符，能用来识别需要复制到 ClickHouse 的新行。

这些假设与我们常见的迁移到 ClickHouse 的实时分析数据集的需求一致。例如用户选择让 Redshift 与 ClickHouse 之间的数据保持同步时，通常会基于时间维度同步最近的数据集。我们的示例数据天然满足这些属性，我们用 block 的 timestamp 做同步。

### 调度导出

最简单的方案是定时执行 UNLOAD 查询，识别出新行并导出到 S3，以便插入 ClickHouse。这个做法实现与维护都容易。它假设数据不可变、只有新增行，并且有一个属性（通常是时间戳）能用来识别新数据。对本文示例，假设我们每小时导出最近 60 分钟的数据。这又进一步假设新行会实时插入、没有延迟。多数情况下这不太现实——新行总会有一定延迟与偏移。每次执行导出时，我们需要导出一个相对当前时间偏移过的窗口。例如假设我们确信数据会在 15 分钟内可用，那么就要导出 `<scheduled_time>-75mins` 到 `<scheduled_time>-15mins` 之间的所有行。

![Scheduling Exports](https://clickhouse.com/uploads/Scheduling_Exports_5186906f3e.png)

这个做法依赖数据在 15 分钟内可靠地插入 Redshift。

#### Redshift 原生方式

Redshift 支持原生的[定时查询功能](https://aws.amazon.com/premiumsupport/knowledge-center/redshift-schedule-query/)，但对我们的目的不可行。首先，它不支持引用调度时间，而我们做偏移计算需要它。其次，这个功能[只在预置型集群提供，serverless 集群没有](https://docs.aws.amazon.com/redshift/latest/mgmt/query-editor-schedule-query.html)。对于想做周期性表导出、但不依赖调度时间的用户，Redshift 原生调度可能够用。例如数据集较小的用户可以周期性导出所有行并覆盖整个数据集，但对较大的数据集这不现实。

#### 使用 Amazon EventBridge

[Amazon EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html) 是一个无服务器事件总线，用于连接 AWS 中的应用与服务。对我们的目的而言，特别关注的是 [Amazon EventBridge Scheduler](https://docs.aws.amazon.com/scheduler/latest/UserGuide/what-is-scheduler.html)，它让我们可以通过 API 集中创建、运行和管理定时任务。

![Using Amazon EventBridge](https://clickhouse.com/uploads/Using_Amazon_Event_Bridge_ec0c7f3bc9.png)

要用 EventBridge scheduler 调度一条 UNLOAD 查询，需配置[合适的执行角色](https://docs.aws.amazon.com/scheduler/latest/UserGuide/setting-up.html?icmpid=docs_console_unmapped#setting-up-execution-role)，并确保调度执行所用的角色拥有 [Redshift Data API 的正确权限](https://docs.aws.amazon.com/redshift/latest/mgmt/redshift-iam-access-control-identity-based.html#iam-permission-eventbridge-scheduler)、能运行 [ExecuteStatement 命令](https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_ExecuteStatement.html)，以及运行 UNLOAD 查询把数据导出到 S3 的权限。为便于调试，用户还需要在 SQS 里创建死信队列（DLQ）的权限，失败时消息会被发到那里。调度可以用[控制台、SDK 或 AWS CLI](https://docs.aws.amazon.com/scheduler/latest/UserGuide/getting-started.html)创建。我们的调度依赖 [Amazon EventBridge 能针对 Redshift Data API 运行 ExecuteStatement 命令](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_RedshiftDataParameters.html)这一能力。下面展示创建一个调度，把 `<scheduled_time>-75mins` 到 `<scheduled_time>-15mins` 窗口内的所有行导出。

![create schedule](https://clickhouse.com/uploads/create_schedule_db11fa9967.gif)

这个调度有几个重要组成部分：

* 我们用一个 [cron 表达式调度](https://docs.aws.amazon.com/scheduler/latest/UserGuide/schedule-types.html#cron-based)，在每小时的第 15 分钟执行，表达式为 `15 * * * ? *`，也就是说这次执行[没有任何时间弹性](https://docs.aws.amazon.com/scheduler/latest/UserGuide/managing-schedule-flexible-time-windows.html)。
* 调度使用 `Redshift Data API` 与 `ExecuteCommand` 端点。该 API 的 JSON 载荷如下：

```json
{
  "Database": "dev",
  "ClusterIdentifier": "redshift-cluster-1",
  "Sql": "UNLOAD ('SELECT * FROM blocks WHERE timestamp > \\'<aws.scheduler.scheduled-time>\\'::timestamp - interval \\'75 minutes\\' AND timestamp < \\'<aws.scheduler.scheduled-time>\\'::timestamp - interval \\'15 minutes\\'') TO 's3://datasets-documentation.s3.eu-west-3.amazonaws.com/ethereum/incremental/blocks/<aws.scheduler.execution-id>' iam_role 'arn:aws:iam::925472944448:role/RedshiftCopyUnload' PARQUET MAXFILESIZE 200MB ALLOWOVERWRITE",
  "DbUser": "awsuser"
}
```

* 这里我们对预置型集群里 `default` workgroup 的 `dev` 数据库执行。如果是 serverless 集群，我们要用 [`WorkgroupName`](https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_ExecuteStatement.html#API_ExecuteStatement_RequestSyntax) 代替 `ClusterIdentifier`。`DbUser` 假定使用临时凭据。EventBridge 也支持用 [AWS Secrets Manager 做认证](https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_ExecuteStatement.html#API_ExecuteStatement_RequestSyntax)。
* 上面的载荷用 UNLOAD 命令把 blocks 表里满足特定时间范围的所有行，以 Parquet 格式导出到一个专用 s3 bucket。我们通过[上下文属性 `<aws.scheduler.scheduled-time>`](https://docs.aws.amazon.com/scheduler/latest/UserGuide/managing-schedule-context-attributes.html) 注入调度时间（实际执行时间可能有所偏差），并在 WHERE 子句里做时间运算，平移到所需的时间范围，即 `WHERE timestamp > '<aws.scheduler.scheduled-time>'::timestamp - interval '75 minutes' AND timestamp < '<aws.scheduler.scheduled-time>'::timestamp - interval '15 minutes'`
* 上下文 [`<aws.scheduler.execution-id>`](https://docs.aws.amazon.com/scheduler/latest/UserGuide/managing-schedule-context-attributes.html) 用来给导出的文件加前缀。它每次调度调用都唯一，从而避免文件名冲突。
* 我们选了一个 SQS DLQ，失败时把事件发过去。

要测试这个调度，我们可以往 blocks 表插一行，时间戳调整到匹配下一个周期，然后等导出。

```sql
INSERT INTO blocks(number,hash,parent_hash,nonce,sha3_uncles,logs_bloom,transactions_root,state_root,receipts_root,miner,difficulty,total_difficulty,size,extra_data,gas_limit,gas_used,timestamp,transaction_count,base_fee_per_gas) VALUES(99999999,'','','','','value','','','','',0,58750003716598356000000,74905,'',30000000,13141664,'2023-03-13 18:00:00',152,326697119799)
```

![Objects](https://clickhouse.com/uploads/objects_bfc3194514.png)

{{< figure src="/images/posts/clickhouse/blog-0803-redshift-vs-clickhouse-comparison/02-loop.svg" caption="增量同步的闭环：EventBridge 每小时触发一次，用「计划时间 −75 分钟到 −15 分钟」这个滞后窗口执行 UNLOAD，避开尚未落库的新行；ClickHouse 侧只读 S3 新增目录并用 INSERT SELECT 补齐。" >}}

### 调度导入

我们之前导出的文件以 `execution id` 为前缀。这虽然避免了冲突，却让我们无法从文件名看出它覆盖的时间范围。因此所有这些文件都必须被扫描，才能识别出要导入的行。随着文件数量增长，用户应该[让文件过期](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html)，以免这条查询的成本无限增长。

截至写作时，ClickHouse 没有内置的导入调度方式（[提案](https://github.com/ClickHouse/ClickHouse/issues/33919)仍在讨论中）。下面我们探索从外部周期性导入这些文件的几种方案。

#### 外部脚本

作为最初级的简单方案，也为了说明逻辑，下面这个 bash 脚本可以由 cron 在导出完成后周期性运行。脚本先取 ClickHouse 里当前的最大日期，然后发出 `INSERT INTO blocks SELECT * FROM s3(<存放导出文件的 bucket>) WHERE timestamp > ${max_date}` 查询。这个示例只处理 blocks 表，但很容易适配其他表。这个做法的好处是可以独立于导出、按需频繁运行，但要求任何容器或自管理环境里都有 `clickhouse-client` 可用。调度就留作读者的练习。

```bash
#!/bin/bash

max_date=$(clickhouse-client --query "SELECT toInt64(toStartOfHour(toDateTime(max(block_timestamp))) + toIntervalHour(1)) AS next FROM ethereum.transactions");
Clickhouse-client –query "INSERT INTO blocks SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ethereum/incremental/blocks/*.parquet') WHERE timestamp >= ${max_date}"
```

#### 使用 AWS Lambda

[AWS Lambda](https://aws.amazon.com/lambda/) 是一个事件驱动的无服务器计算平台，由 Amazon Web Services 提供。它是一种计算服务，响应事件运行代码，并自动管理代码所需的计算资源。

这个服务可以用来周期性执行下面这个简单的 python 脚本，它用 Python 复刻了上面的 bash 逻辑。

```python
import requests
import json
CLICKHOUSE_HOST = '<host inc port>'
CLICKHOUSE_PASSWORD = '<password>'
CLICKHOUSE_TABLE = blocks'
TIME_COLUMN = 'timestamp'

def lambda_handler(event, context):
   s = requests.Session()
   s.auth = ('default', CLICKHOUSE_PASSWORD)
   response = s.get(f'https://{CLICKHOUSE_HOST}',
                    params={'query': f'SELECT max({TIME_COLUMN}) as max FROM {CLICKHOUSE_TABLE} FORMAT JSONEachRow'})
   max_time = response.json()['max']
   print(max_time)
   insert_query = f"INSERT INTO {CLICKHOUSE_TABLE} SELECT * FROM " \
                  f"s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/ethereum/incremental/blocks/*.parquet') " \
                  f"WHERE timestamp > '{max_time}'"
   response = s.post(f'https://{CLICKHOUSE_HOST}/?', params={'query': ''}, data=insert_query)
   return f'done. written {json.loads(response.headers["X-ClickHouse-Summary"])["written_rows"]} rows'
```

这个脚本可以[打包并上传到 AWS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html)，连同打包好的 [`requests`](https://pypi.org/project/requests/) 依赖。反过来，AWS EventBridge 可以配置成按所需间隔调度这个 Lambda 函数——如下所示：

![specify schedule](https://clickhouse.com/uploads/specify_schedule_7e983c3b37.gif)

这个导入只依赖 ClickHouse 里最新的时间戳，因此可以独立于前面的导出运行，而且通过 `INSERT INTO SELECT` 把所有工作都下推给 ClickHouse。这段脚本里含有 ClickHouse 集群的用户名和密码。我们建议这份代码的任何生产部署都加以改进，[改用 AWS Secrets Manager](https://aws.amazon.com/blogs/compute/securely-retrieving-secrets-with-aws-lambda/) 安全地存储与读取这些凭据。

#### 使用 AWS EventBridge

我们没有用 AWS EventBridge 处理导入，原因如下。最初我们打算用 [EventBridge API destination](https://aws.amazon.com/blogs/compute/using-api-destinations-with-amazon-eventbridge/) 来实现，因为这个能力允许通过 HTTP 加 Basic Auth 连接外部服务。原本会由一个 [EventBridge 规则](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rules.html)在导出调度触发时，把下面这条查询发给 ClickHouse，利用任务里暴露的 `$.time` 变量（即导出的调度时间）。然而 ClickHouse 里会改数据的查询[必须通过 POST 请求发送](https://clickhouse.com/docs/en/operations/settings/permissions-for-queries/#readonly)。而目前 EventBridge 的规则目标会以 JSON 或带引号的字符串格式发送请求体（即查询），ClickHouse 不支持这种格式。我们正在探索支持官方 ClickHouse 事件源的可能性。

### 补齐数据空隙

如果我们做完批量导入，然后再调度上面的导入与导出查询，那么从批量加载完成到增量开始之间，数据里不可避免会留下一个「空隙」。要解决这个问题，可以用我们在[用 ClickHouse 在 BigQuery 数据之上提供实时查询](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)一文里记录的技术（见「补齐空隙」一节）。

## 用 AWS Glue 在 Redshift 与 ClickHouse 之间流式传数据

上面的做法都假设是一个批式更新过程，导出与导入步骤需要被正确编排。借助 AWS Glue，我们可以避免这个两步过程，把逻辑封装进单个 ETL 作业。

AWS Glue 是一个无服务器数据集成服务，让用户能方便地在多个源之间抽取、转换和加载数据。虽然它可以让用户把数据从 Redshift 搬到 ClickHouse、甚至可能不用写代码，但 AWS Glue 目前[还不支持 ClickHouse 连接器](https://aws.amazon.com/blogs/big-data/developing-testing-and-deploying-custom-connectors-for-your-data-stores-with-aws-glue/)。不过它支持执行 [Python shell 脚本](https://docs.aws.amazon.com/glue/latest/dg/add-job-python.html)，因此我们可以用 [boto3 库](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/redshift-data.html)从 Redshift 读行、用 [`clickhouse-connect`](https://github.com/ClickHouse/clickhouse-connect) 库把数据发给 ClickHouse，从而在两个系统间流式传数据。

实现这一思路、已测试过的 python 脚本见[这里](https://gist.github.com/gingerwizard/319607a98e5d979d8ca43a6a125b54d1)。它会先识别 ClickHouse 里当前的最大日期，然后从 Redshift 请求大于该时间的行。脚本对结果分页，[按批组装以提高插入效率](https://clickhouse.com/docs/en/optimize/bulk-inserts)，再插入 ClickHouse。所有行被消费并插入后，脚本结束。

![aws-glue.png](https://clickhouse.com/uploads/aws_glue_66cfb90020.png)

AWS Glue 需要给脚本执行关联一个 IAM 角色。除了标准[权限](https://docs.aws.amazon.com/glue/latest/dg/configure-iam-for-glue.html)之外，请确保该角色[能访问你的 Redshift 集群](https://docs.aws.amazon.com/redshift/latest/mgmt/redshift-iam-access-control-identity-based.html)，并且能按 [ExecuteStatement 命令的要求](https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_ExecuteStatement.html)使用[临时凭据](https://docs.aws.amazon.com/redshift/latest/mgmt/generating-iam-credentials-overview.html)。下面的示例从预置型集群读取，但如果需要，[也可以改成连接 serverless 集群](https://github.com/aws-samples/getting-started-with-amazon-redshift-data-api/blob/main/quick-start/python/RedShiftServerlessDataAPI.py#L63-L65)。

下面列出把提供的脚本部署到 AWS Glue 的命令。你需要指定 additional-python-modules 参数，确保 `clickhouse-connect` 依赖被安装（boto3 默认已提供）。

```bash
aws glue create-job --name clickhouse-import  --role AWSGlueServiceRoleRedshift --command '{"Name" :  "pythonshell", "ScriptLocation" : "s3://<bucket_path_to_script>"}' --default-arguments '{"--additional-python-modules", "clickhouse-connect"}'

{
    "Name": "clickhouse-import"
}

aws glue start-job-run --job-name "clickhouse-import"
{
    "JobRunId": "jr_a1fbce07f001e760008ded1bad8ee196b5d4ef48d2c55011a161d4fd0a39666f"
}
```

AWS Glue 原生支持通过简单的 cron 表达式[调度这些脚本](https://docs.aws.amazon.com/glue/latest/dg/monitor-data-warehouse-schedule.html)。我们同样建议用户把 ClickHouse 集群凭据存在 [AWS Secret Manager（AWS Glue 支持）](https://docs.aws.amazon.com/glue/latest/dg/connection-properties-secrets-manager.html)里，而不是写在脚本里。只要[配置了所需的 IAM 权限](https://docs.aws.amazon.com/secretsmanager/latest/userguide/auth-and-access_examples.html#auth-and-access_examples_read)，就可以用 [boto3 库](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/secretsmanager.html#client)读取。

同样的思路也可以在 AWS Lambda 函数里实现，或者用 [AWS Glue 的 spark 或流式 ETL 作业](https://docs.aws.amazon.com/glue/latest/dg/add-job.html)。

## 在 ClickHouse 里删除较老的数据

对多数部署来说，ClickHouse 更强的数据压缩意味着你可以用细粒度格式长期保存数据。对我们这份 Ethereum 数据集来说，这大概没什么特别的好处，因为很多查询（例如计算账户余额）很可能需要保留区块链的完整历史。

不过，如果你只希望在 ClickHouse 里保留一个子集，还有一些简单且可扩展的删除老数据的方法，可能适用于其他数据集。例如，可以[用 TTL 特性](https://clickhouse.com/blog/using-ttl-to-manage-data-lifecycles-in-clickhouse)在 ClickHouse 里按行或按列让老数据过期。把[表按日期分区](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)可以让这更高效，从而能按固定间隔高效删除数据。作为示例，我们把下面的 `blocks` 表 schema 改成按月份分区。超过五年的行借助 TTL 特性被高效地过期。设置项 [`ttl_only_drop_parts`](https://clickhouse.com/docs/en/operations/settings/settings/#ttl_only_drop_parts) 确保只有当某个 part 里所有行都过期时才整个丢弃该 part。

```sql
CREATE TABLE blocks
(
...
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(timestamp)
ORDER BY timestamp
TTL timestamp + INTERVAL 60 MONTH DELETE
SETTINGS ttl_only_drop_parts=1
```

分区对查询[既有正面也有负面影响](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)，更应当把它看作数据管理特性，而不是优化查询性能的工具。

## ClickHouse 与 Redshift 的查询对比

这份数据集值得单独写一篇博客来讲可能的查询。[etherium-etl 工具](https://github.com/blockchain-etl/ethereum-etl)的作者[发布](https://evgemedvedev.medium.com/)了一系列优秀博客，围绕这份数据集给出洞察。后续博客里我们会覆盖这些查询，展示它们如何转换成 ClickHouse 语法，以及其中一些如何被显著加速。这里我们从流行的加密可视化站点 [dune.com](https://dune.com) 摘取了几条类似查询。

几个重要说明：

* 表 schema 见[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/schemas)。两边我们使用相同的排序键，类型用前面描述的 Redshift 优化类型。
* Redshift 与 ClickHouse 都提供查询结果缓存能力。为了测缓存未命中的性能，我们在这些测试里[显式关闭了它们](https://docs.aws.amazon.com/redshift/latest/dg/r_enable_result_cache_for_session.html)。Redshift 还能从首次执行后[编译并缓存查询计划](https://docs.aws.amazon.com/redshift/latest/dg/c-query-performance.html)中获益。由于该缓存无上限，我们按 [Amazon 的建议](https://docs.aws.amazon.com/redshift/latest/dg/c-query-performance.html)把每条查询跑两次。
* 我们使用 `psql` 客户端向 Redshift 发查询。这个客户端并未被官方支持，不过耗时与 UI 里一致。用户也可以用 [RSQL 客户端](https://docs.aws.amazon.com/redshift/latest/mgmt/rsql-query-tool-getting-started.html)发查询。
* 这些查询在与前面基准测试相同的硬件上执行
    * ClickHouse Cloud 节点为 60 核、240GB 内存。
    * Redshift 实例是预置型，由 [2×dc2.8xlarge 节点](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html#working-with-clusters-overview)组成，总计 64 核、488GB 内存。这是[压缩后小于 1TB 的计算密集型负载的推荐机型](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html#working-with-clusters-overview)。

### Ethereum 每周 Gas 用量

这条来自 Dune 的[可视化](https://dune.com/queries/892365/1559703)。Gas 的说明见[这里](https://ethereum.org/en/developers/docs/gas/)。我们修改了查询，用 `receipt_gas_used` 代替 `gas_used`。在我们的预置型 Redshift 集群上，这条查询执行了 66.3 秒。

```sql
SELECT
  date_trunc('week', block_timestamp) AS time,
  SUM(receipt_gas_used) AS total_gas_used,
  AVG(receipt_gas_used) AS avg_gas_used,
  percentile_cont(.5) within GROUP (
    ORDER BY
      receipt_gas_used
  ) AS median_gas_used
FROM
  transactions
WHERE
  block_timestamp >= '2015-10-01'
GROUP BY
  time
ORDER BY
  time ASC
LIMIT
  10;

        time         | total_gas_used | avg_gas_used | median_gas_used
---------------------+----------------+--------------+-----------------
 2015-09-28 00:00:00 |  695113747    |      27562    |      21000.0
 2015-10-05 00:00:00 |  1346460245   |      29208    |      21000.0
 2015-10-12 00:00:00 |  1845089516   |      39608    |      21000.0
 2015-10-19 00:00:00 |  1468537875   |      33573    |      21000.0
 2015-10-26 00:00:00 |  1876510203   |      37293    |      21000.0
 2015-11-02 00:00:00 |  2256326647   |      37741    |      21000.0
 2015-11-09 00:00:00 |  2229775112   |      38535    |      21000.0
 2015-11-16 00:00:00 |  1457079785   |      28520    |      21000.0
 2015-11-23 00:00:00 |  1477742844   |      29497    |      21000.0
 2015-11-30 00:00:00 |  1796228561   |      34517    |      21000.0
(10 rows)

Time: 66341.393 ms (01:06.341)
```

相比之下，我们 60 核的 ClickHouse Cloud 节点 17 秒就完成了这条查询。注意这里更简单的[分位数语法](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/quantileexact)，以及我们如何用 `toStartOfWeek` 函数、模式取 1 把周一当作一周的开始。结果与 dune.com 和 Redshift 一致。

```sql
SELECT
    toStartOfWeek(block_timestamp, 1) AS time,
    SUM(receipt_gas_used) AS total_gas_used,
    round(AVG(receipt_gas_used)) AS avg_gas_used,
    quantileExact(0.5)(receipt_gas_used) AS median_gas_used
FROM transactions
WHERE block_timestamp >= '2015-10-01'
GROUP BY time
ORDER BY time ASC
LIMIT 10

┌───────time─┬─total_gas_used─┬─avg_gas_used─┬─median_gas_used─┐
│ 2015-09-28 │  695113747     │     27562    │          21000  │
│ 2015-10-05 │  1346460245    │     29208    │          21000  │
│ 2015-10-12 │  1845089516    │     39609    │          21000  │
│ 2015-10-19 │  1468537875    │     33573    │          21000  │
│ 2015-10-26 │  1876510203    │     37294    │          21000  │
│ 2015-11-02 │  2256326647    │     37742    │          21000  │
│ 2015-11-09 │  2229775112    │     38535    │          21000  │
│ 2015-11-16 │  1457079785    │     28520    │          21000  │
│ 2015-11-23 │  1477742844    │     29498    │          21000  │
│ 2015-11-30 │  1796228561    │     34518    │          21000  │
└────────────┴────────────────┴──────────────┴─────────────────┘

10 rows in set. Elapsed: 17.287 sec. Processed 1.87 billion rows, 14.99 GB (108.39 million rows/s., 867.15 MB/s.)
```

这两个函数都用了百分位数的精确计算。[Redshift](https://docs.aws.amazon.com/redshift/latest/dg/r_APPROXIMATE_PERCENTILE_DISC.html) 与 [ClickHouse](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/quantile) 里等价的估算函数（对可视化来说大概够用）有可能带来更好的性能。遗憾的是对 Redshift 来说，这个函数受集群规模限制，在我们 128 RPU 的 serverless 实例上会报下面的错：

```sql
SELECT
  date_trunc('week', block_timestamp) AS time,
  SUM(receipt_gas_used) AS total_gas_used,
  AVG(receipt_gas_used) AS avg_gas_used,
  APPROXIMATE percentile_disc(.5) within GROUP (
    ORDER BY
      receipt_gas_used
  ) AS median_gas_used
FROM
  transactions
WHERE
  block_timestamp >= '2015-10-01'
GROUP BY
  time
ORDER BY
  time ASC
LIMIT
  10;

ERROR:  1036
DETAIL:  GROUP BY limit for approximate percentile_disc exceeded.
The number of groups returned by the GROUP BY clause exceeds the limit for your cluster size. Consider using percentile_cont instead. (pid:13074)
```

对 ClickHouse 来说，这条查询不到 1.7 秒就返回，提升巨大。

```sql
SELECT
    toStartOfWeek(block_timestamp,1) AS time,
    SUM(receipt_gas_used) AS total_gas_used,
    round(AVG(receipt_gas_used)) AS avg_gas_used,
    quantile(0.5)(receipt_gas_used) AS median_gas_used
FROM transactions
WHERE block_timestamp >= '2015-10-01'
GROUP BY time
ORDER BY time ASC
LIMIT 10

┌───────time─┬─total_gas_used─┬─avg_gas_used─┬─median_gas_used─┐
│ 2015-09-28 │  695113747     │     27562    │          21000  │
│ 2015-10-05 │  1346460245    │     29208    │          21000  │
│ 2015-10-12 │  1845089516    │     39609    │          21000  │
│ 2015-10-19 │  1468537875    │     33573    │          21000  │
│ 2015-10-26 │  1876510203    │     37294    │          21000  │
│ 2015-11-02 │  2256326647    │     37742    │          21000  │
│ 2015-11-09 │  2229775112    │     38535    │          21000  │
│ 2015-11-16 │  1457079785    │     28520    │          21000  │
│ 2015-11-23 │  1477742844    │     29498    │          21000  │
│ 2015-11-30 │  1796228561    │     34518    │          21000  │
└────────────┴────────────────┴──────────────┴─────────────────┘

10 rows in set. Elapsed: 1.692 sec. Processed 1.87 billion rows, 14.99 GB (1.11 billion rows/s., 8.86 GB/s.)
```

### Ethereum 智能合约创建数

这条查询改编自一个 [dune.com 可视化](https://dune.com/queries/649454/1207086)。我们去掉了 `now()` 限制，因为我们的数据有固定上界。由于 Redshift 不支持窗口 RANGE 函数，我们还不得不稍微改动查询来算累计和。ClickHouse 跑这条查询用了 76ms，Redshift 用了 250ms，尽管两张表都按 `trace_type` 排序。

```sql
SELECT
  date_trunc('week', block_timestamp) AS time,
  COUNT(*) AS created_contracts,
  sum(created_contracts) OVER (
    ORDER BY
    time rows UNBOUNDED PRECEDING
  ) AS cum_created_contracts
from
  traces
WHERE
  trace_type = 'create'
GROUP BY
  time
ORDER BY
  time ASC
LIMIT
  10;
        time        | created_contracts | cum_created_contracts
---------------------+-------------------+-----------------------
 2015-08-03 00:00:00 |              139 |                   139
 2015-08-10 00:00:00 |              204 |                   343
 2015-08-17 00:00:00 |              189 |                   532
 2015-08-24 00:00:00 |              204 |                   736
 2015-08-31 00:00:00 |              266 |                  1002
 2015-09-07 00:00:00 |              252 |                  1254
 2015-09-14 00:00:00 |              293 |                  1547
 2015-09-21 00:00:00 |              274 |                  1821
 2015-09-28 00:00:00 |              129 |                  1950
 2015-10-05 00:00:00 |              143 |                  2093
(10 rows)

Time: 236.261 ms
```

```sql
SELECT
    toStartOfWeek(block_timestamp, 1) AS time,
    count() AS created_contracts,
    sum(created_contracts) OVER (ORDER BY time ASC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_created_contracts
FROM traces
WHERE trace_type = 'create'
GROUP BY time
ORDER BY time ASC
LIMIT 10

┌───────time─┬─created_contracts─┬─cum_created_contracts─┐
│ 2015-08-03 │              139  │                  139  │
│ 2015-08-10 │              204  │                  343  │
│ 2015-08-17 │              189  │                  532  │
│ 2015-08-24 │              204  │                  736  │
│ 2015-08-31 │              266  │                  1002 │
│ 2015-09-07 │              252  │                  1254 │
│ 2015-09-14 │              293  │                  1547 │
│ 2015-09-21 │              274  │                  1821 │
│ 2015-09-28 │              129  │                  1950 │
│ 2015-10-05 │              143  │                  2093 │
└────────────┴───────────────────┴───────────────────────┘

10 rows in set. Elapsed: 0.076 sec. Processed 58.08 million rows, 290.39 MB (767.20 million rows/s., 3.84 GB/s.)
```

### 每日 Ether 供应量

原始 BigQuery 查询记录在 [Awesome BigQuery views](https://github.com/blockchain-etl/awesome-bigquery-views/blob/master/ethereum/ether-supply-by-day.sql) 里，并在[这里](https://medium.com/google-cloud/how-to-query-ether-supply-in-bigquery-90f8ae795a8)讨论过，在 Redshift 里执行耗时 428ms。ClickHouse 查询用了 87ms。使用 [Projection](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#projections) 后，这条查询还能进一步优化到 10ms 以内。

```sql
WITH ether_emitted_by_date AS (
  SELECT
    date(block_timestamp) AS date,
    SUM(value) AS value
  FROM
    traces
  WHERE
    trace_type IN ('genesis', 'reward')
  GROUP BY
    DATE(block_timestamp)
)
SELECT
  date,
  SUM(value) OVER (
    ORDER BY
      date ASC ROWS BETWEEN UNBOUNDED PRECEDING
      AND CURRENT ROW
  ) / POWER(10, 18) AS supply
FROM
  ether_emitted_by_date
LIMIT
  10;

    date    |   supply
------------+----------------
 1970-01-01 | 72009990.49948
 2015-07-30 | 72049301.59323
 2015-07-31 | 72085493.31198
 2015-08-01 | 72113195.49948
 2015-08-02 | 72141422.68698
 2015-08-03 | 72169399.40573
 2015-08-04 | 72197877.84323
 2015-08-05 | 72225406.43698
 2015-08-06 | 72252481.90573
 2015-08-07 | 72279919.56198
(10 rows)

Time: 428.202 ms
```

ClickHouse，加与不加 Projection：

```sql
WITH ether_emitted_by_date AS
    (
        SELECT
            date(block_timestamp) AS date,
            SUM(value) AS value
        FROM traces
        WHERE trace_type IN ('genesis', 'reward')
        GROUP BY DATE(block_timestamp)
    )
SELECT
    date,
    SUM(value) OVER (ORDER BY date ASC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / POWER(10, 18) AS supply
FROM ether_emitted_by_date
LIMIT 10
┌───────date─┬────────────supply─┐
│ 1970-01-01 │ 72009990.49948001 │
│ 2015-07-30 │ 72049301.59323001 │
│ 2015-07-31 │  72085493.31198   │
│ 2015-08-01 │  72113195.49948   │
│ 2015-08-02 │  72141422.68698   │

10 rows in set. Elapsed: 0.087 sec. Processed 18.08 million rows, 379.73 MB (207.34 million rows/s., 4.35 GB/s.)

-- add projections

ALTER TABLE traces ADD PROJECTION trace_type_projection (
                 SELECT trace_type,
                 toStartOfDay(block_timestamp) as date, sum(value) as value GROUP BY trace_type, date
                 )
ALTER TABLE traces MATERIALIZE PROJECTION trace_type_projection

-- re-run query
WITH ether_emitted_by_date AS
    (
     SELECT
         date,
         sum(value) AS value
     FROM traces
     WHERE trace_type IN ('genesis', 'reward')
     GROUP BY toStartOfDay(block_timestamp) AS date
    )
SELECT
    date,
    sum(value) OVER (ORDER BY date ASC) / power(10, 18) AS supply
FROM ether_emitted_by_date

3 rows in set. Elapsed: 0.009 sec. Processed 11.43 thousand rows, 509.00 KB (1.23 million rows/s., 54.70 MB/s.)
```

### Ethereum 总市值

这条查询改编自一个 [dune.com 可视化](https://dune.com/queries/662981/1231386)，用于估算 Ethereum 的总市值。这里我们用 [CoinDesk](https://www.coindesk.com/price/ethereum/) 上 `1577.88` 的固定价格，因为我们的数据是快照，最新日期是 `2023-02-14 19:34:59`。在我们的 Redshift 预置型实例上，这条查询如下所示失败了（在 Query UI 里也一样）。

```sql
SELECT
  120529053 - SUM(eb.base_fee_per_gas * et.gas) / 1e18 -- missing  ETH2 rewards for now, awaiting beacon chain data, using estimated 1600 ETH staking issuance /day for now
  + COUNT(eb.number) * 1600 /(24 * 60 * 60 / 12) AS eth_supply
FROM
  transactions et
  INNER JOIN blocks eb ON eb.number = et.block_number
WHERE
  et.block_timestamp >= '2022-09-29'
)
SELECT
  (eth_supply * 1577.88) / 1e9 AS eth_mcap
FROM
  eth_supply;

ERROR:  Numeric data overflow (addition)
DETAIL:
  -----------------------------------------------
  error:  Numeric data overflow (addition)
  code:     1058
  context:
  query:    4602282
  location:  numeric_bound.cpp:180
  process:   query10_500_4602282 [pid=31250]
  -----------------------------------------------
```

在我们 60 核的 ClickHouse Cloud 节点上，这条查询跑了 3.2 秒。

```sql
WITH eth_supply AS
    (
        SELECT (120529053 - (SUM(eb.base_fee_per_gas * et.receipt_gas_used) / 1000000000000000000.)) + ((COUNT(eb.number) * 1600) / (((24 * 60) * 60) / 12)) AS eth_supply
        FROM transactions AS et
        INNER JOIN blocks AS eb ON eb.number = et.block_number
        WHERE et.block_timestamp >= '2022-09-29'
    )
SELECT (eth_supply * 1577.88) / 1000000000. AS eth_mcap
FROM eth_supply
┌───────────eth_mcap─┐
│ 251.42266710943835 │
└────────────────────┘

1 row in set. Elapsed: 3.220 sec. Processed 191.48 million rows, 2.30 GB (59.47 million rows/s., 713.69 MB/s.)
```

这个值与 [dune.com 算出的结果](https://dune.com/queries/662981/1231386)一致。完整的示例查询集合见[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/queries)。欢迎贡献！

> 💡 **译注**：本文所有对比都在「关掉结果缓存 + 让 Redshift 先跑一次以命中编译缓存」的条件下做，这是在刻意给 Redshift 让利，因此 2.5 倍的差距并不是通过取巧得出的。反过来说，Redshift 的编译缓存和结果缓存对固定报表确实有效，真正的分水岭是负载形态：当查询模式无法预测、或者用户并发起来时，这两层缓存都帮不上忙——一个因为未命中，一个因为 50 并发上限。

## 结论

本文我们探讨了如何把数据从 Redshift 搬到 ClickHouse，以加速实时分析的查询。我们展示了几种加载数据并保持同步的做法，以及如何在这份数据之上利用 ClickHouse 做实时分析。后续文章里我们会更深入地探索这份 Ethereum 数据集。

同时，我们已把这份数据集放在一个公开的 ClickHouse 部署里供探索（[sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&)）以及 gcs bucket `gs://clickhouse_public_datasets/ethereum`。欢迎你[下载免费的开源版 ClickHouse](https://clickhouse.com/clickhouse#getting_started) 自行部署，或者开一个 [ClickHouse Cloud 免费试用](https://clickhouse.cloud/signUp) 来试试。ClickHouse Cloud 是一个基于 ClickHouse 的全托管无服务器产品，你可以轻松开始构建实时应用，不必操心部署与管理基础设施。

## 参考资源

关于 Ethereum 与查询这份数据集，我们推荐以下资源。

* [如何把时序数据从 Google BigQuery 重放到 Pub/Sub](https://medium.com/google-cloud/how-to-replay-time-series-data-from-google-bigquery-to-pub-sub-c0a80095124b)
* [Evgeny Medvedev 的区块链分析系列](https://evgemedvedev.medium.com/)
* [BigQuery 里的 Ethereum：用于智能合约分析的公开数据集](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-public-dataset-smart-contract-analytics)
* [面向加密数据的 Awesome BigQuery Views](https://github.com/blockchain-etl/awesome-bigquery-views)
* [如何在 BigQuery 里查询所有 Ethereum 地址的余额](https://medium.com/google-cloud/how-to-query-balances-for-all-ethereum-addresses-in-bigquery-fb594e4034a7)
* [可视化 Ether 平均成本随时间的变化](https://www.kaggle.com/code/mrisdal/visualizing-average-ether-costs-over-time)
* [在 BigQuery 里绘制 Ethereum 地址增长图](https://medium.com/google-cloud/plotting-ethereum-address-growth-chart-55cc0e7207b2)
* [用 Google Data Studio 在 BigQuery 里对比 8 条区块链的交易吞吐](https://evgemedvedev.medium.com/comparing-transaction-throughputs-for-8-blockchains-in-google-bigquery-with-google-data-studio-edbabb75b7f1)
* [BigQuery 公开数据集新增六种加密货币，以及如何分析它们](https://cloud.google.com/blog/products/data-analytics/introducing-six-new-cryptocurrencies-in-bigquery-public-datasets-and-how-to-analyze-them)
* [dune.com：查询灵感来源](https://dune.com/hildobby/ethereum)

---

## 总结

- **先量压缩率再谈迁移成本**：同一份 Parquet 数据，ClickHouse 压到 Redshift 的一半（487.99 比 826.24 GiB），意味着同样的原始数据量下存储账单可以直接减半；差异主要来自可调编码（如 `Codec(Delta, ZSTD(9))`）与更宽松的类型。
- **迁移路径是「经 S3 两步走」**：`UNLOAD` 导出 Parquet 分片、`s3Cluster` 并行读入，990GB 在 35 分钟内搬完；关键是两个环节都按文件并行，所以不要合成一个大文件。
- **增量同步要预留滞后窗口**：导出 `<scheduled_time>-75min` 到 `-15min` 这段，是为了避开尚未落库的新行；窗口设错会静默丢数据，而且补起来很麻烦。
- **EventBridge 直连 ClickHouse 走不通**：它的规则目标只能把查询以 JSON 或引号字符串作为 body 发出，而 ClickHouse 要求改数据的查询走 POST，两者对不上——所以作者退回到「Lambda 发 POST」。
- **Redshift 真正的短板是并发与编译开销**：50 并发上限、每查询执行计划编译（首次最多 2 秒）在固定报表场景无感，但在交互式、并发随用户数增长的应用里是硬约束。
- **schema 迁移不是一一对应**：`String` 无长度限制、Array/Tuple/Enum 是一等公民、聚合状态可持久化，这些差异让 ClickHouse 侧常常可以砍掉原 schema 里为绕限制而生的妥协设计。
