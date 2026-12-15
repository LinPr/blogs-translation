# ClickHouse 对比 BigQuery：用 ClickHouse 在 BigQuery 数据之上提供实时查询

> 原文标题：ClickHouse vs BigQuery: Using ClickHouse to Serve Real-Time Queries on Top of BigQuery Data
> 原文链接：https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries
> 发布日期：2023-02-27
> 原文作者：Dale McDiarmid

---

## 核心要点

- BigQuery 与 ClickHouse 是**互补**而非替代关系：BigQuery 擅长低 QPS、访问模式未知的深度分析，ClickHouse 擅长**已知访问模式下的亚秒级查询**与高并发。
- 用 GCS 做中转完成批量迁移，**4TB 数据不到 1 小时**搬完：BigQuery 导出合计 **8 分 3 秒**、ClickHouse 导入合计 **53 分 45 秒**，共 **23577** 个 Parquet 文件。
- ClickHouse 压缩率约为 **8 倍**，比 BigQuery 的物理存储效率还高约 **30%**（例如 traces 表：BigQuery 压缩比 5.7，ClickHouse 7.74）。
- 增量同步有两种路子：**BigQuery 定时查询**按小时导出 `[now-75min, now-15min]` 窗口，配 cron 导入；或用 **Dataflow（Apache Beam）** 做批处理管道。
- 时间窗口要用 `@run_time` 而不是执行时间来计算，且**首次增量导出必须在批量导入后至少 75 分钟**启动，否则会产生重复数据。
- 同一批查询从 BigQuery 挪到 ClickHouse 后延迟从 **6 秒降到 0.009 秒**（ether supply by day，用了 projection），关键收益来自主键与投影这类「针对特定访问模式」的优化。

## 导读

这篇文章回答的是一个非常具体的架构问题：如果 BigQuery 已经是我数据的权威来源，我能不能只在它上面加一层 ClickHouse 专门扛实时查询？答案是能，而且作者把整条链路从「表结构怎么映射」到「增量怎么补洞」都写成了可执行步骤。文中用的是 4TB 的以太坊公开数据集，给出了真实的迁移耗时、压缩率对比和查询延迟数字。读完你会拿到一套完整的批量迁移 + 增量同步方案，以及它各个失效点（重复、缺口、导出失败）的处理办法。

---

![big_query_clickhouse.png](https://clickhouse.com/uploads/big_query_clickhouse_7f63937081.png)

Google BigQuery 是一个无服务器的云数据仓库，能在 PB 级数据上做可扩展的分析。它与 GCP 生态集成良好，已被应用于广泛的报表与批量分析场景。

如今有越来越多的场景，用户需要在高吞吐的流式数据源之上获得**亚秒级的交互性能**。为满足这些需求，我们越来越多地看到用户[把 ClickHouse 与 BigQuery 并排部署](https://clickhouse.com/blog/hifis-migration-from-bigquery-to-clickhouse)，以加速支撑面向客户的应用与内部分析的查询。因此，对于构建现代分析栈的企业来说，ClickHouse 与 BigQuery 是互补的技术。

本文探讨在 BigQuery 与 ClickHouse 之间同步数据的几种方案，既包括批量搬运数据，也包括用 BigQuery 的定时查询和 [Google DataFlow](https://cloud.google.com/dataflow)（[Apache Beam](https://beam.apache.org/) 的一个 runner）持续追加新数据。我们还会介绍如何用 ClickHouse 做基础的数据分析。

## 对比 ClickHouse 与 BigQuery 的适用场景

BigQuery 擅长的，是在 PB 级数据上、面对多样化的查询访问模式时交付可预期的性能。它共享计算、shuffle 数据、溢写磁盘的能力，意味着即便最复杂的深度分析查询也能在分析师与业务报表可接受的时间内完成。这些能力非常适合经典数据仓库所对应的低（较低）QPS 场景下的即席查询，尤其是在查询访问模式未知或高度多变的时候。

相比之下，ClickHouse 针对的是需要以下能力的场景：

* **亚秒级分析查询**，服务于访问模式已知且可预期的用户侧应用。这有时只是 Big Query 中数据的一个子集，有时则是针对一组聚焦分析查询的完整数据集。注意，BigQuery 虽然从不「慢」，但它通常以**秒**为量级交付性能，这让构建动态实时应用更具挑战。
* **随应用使用增长而可能无上限的 QPS**。ClickHouse 被设计为以高并发服务查询，且不对并行查询数量施加硬性限制。
* **支持高写入速率**，同时仍能在最新数据上实现低延迟的并发查询——这正是 BigQuery 这类数据仓库传统上未做优化的部分。

这些特性在需要呈现近实时分析的外部或内部应用中很常见。

定价模型也可能成为技术选型的因素。BigQuery 按扫描的数据量计费，这对即席分析查询很合适，但对实时分析负载可能显得昂贵。相反，ClickHouse 是[开源](https://clickhouse.com/clickhouse)的，可以部署在你自己的基础设施上，也可以托管在 [ClickHouse Cloud](https://clickhouse.com/cloud)——后者只按消耗的计算与存储计费。注意，BigQuery 的部分定价问题可以通过[预留 slot](https://cloud.google.com/bigquery/docs/reservations-intro) 缓解，但那需要很高的使用量门槛，并非所有用户都能达到。

> 💡 **译注**：这里的区别不在「谁更快」，而在**计费维度与查询模式是否可预测**。BigQuery 按扫描字节计费，等价于对「随便问」这种用法友好——你不需要事先知道要查什么；ClickHouse 按计算资源计费，等价于对「固定几种查询被反复执行」友好。所以文中反复强调「访问模式已知且可预期」：一旦查询形状固定下来，主键、投影、编码这些优化才有着力点，收益也才能做到 10 倍以上。反过来说，如果你的场景是分析师每天临时想新问题，把工作负载全搬到 ClickHouse 并不划算。

## 环境与数据集

本文的示例使用 [ClickHouse Cloud](https://clickhouse.cloud/signUp?ajs_aid=b44bb600-929d-4c35-9f15-21edd1872094)，它有免费试用，足以完成我们覆盖的场景。我们使用 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 上一个公开可用的云环境，它总共有 720 GB 内存和 180 个 vCPU。所有指令也兼容运行最新版本（23.1）的自管理 ClickHouse 部署。

我们的数据集使用 [BigQuery 公共项目](https://console.cloud.google.com/marketplace/details/ethereum/crypto-ethereum-blockchain?filter=solution-type:dataset&filter=category:finance&project=clickhouse-cloud)中可用的以太坊加密货币数据集。对这个数据集的详细探索我们留到后续博客，但建议读一下 Google 关于[它是如何构建的](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset)这篇博客，以及[随后这篇](https://cloud.google.com/blog/products/data-analytics/introducing-six-new-cryptocurrencies-in-bigquery-public-datasets-and-how-to-analyze-them)关于查询这个及其他加密数据集的文章。阅读本文不需要任何加密货币方面的经验，但感兴趣的读者可以从[以太坊简介](https://ethereum.org/en/developers/docs/intro-to-ethereum)获得有用的概览。Google 在这个数据集上记录了不少优秀的查询，我们在本文后面会引用，同时我们把等价的 ClickHouse 查询整理在[这里](https://github.com/ClickHouse/examples/tree/main/ethereum)，欢迎贡献。

总之，我们的数据集包含 4 张表。这是完整数据的一个子集，但足以回答大多数常见问题：

* [Blocks（区块）](https://ethereum.org/en/developers/docs/blocks/) - 区块是交易的批次，其中包含链上前一个区块的哈希。
* [Transactions（交易）](https://ethereum.org/en/developers/docs/transactions/) - 交易是来自账户的、经过加密签名的指令。账户会发起交易来更新以太坊网络的状态，例如把 ETH 从一个账户转到另一个账户。
* [Traces（内部交易）](https://medium.com/google-cloud/how-to-query-balances-for-all-ethereum-addresses-in-bigquery-fb594e4034a7) - 内部交易，可用于查询所有以太坊地址及其余额。
* [Contracts（合约）](https://ethereum.org/en/developers/docs/smart-contracts/) - 「智能合约」就是一段运行在以太坊区块链上的程序。

对于想绕过 BigQuery 直接插入这份数据的用户，可以用优秀的 [Ethereum ETL](https://github.com/blockchain-etl/ethereum-etl) 工具生成，其中已提交了一个支持[以 ClickHouse 为目标](https://github.com/blockchain-etl/ethereum-etl/pull/422)的 PR。上面这些表只是一个子集，覆盖了最常见的查询，同时提供可观的体量。另一种方式是，这份数据在 BigQuery 的公共项目中可用——用户只需为查询付费，按扫描的数据量计费，[每月有 1TB 免费额度](https://cloud.google.com/bigquery/public-data)。这份数据[持续更新](https://medium.com/google-cloud/live-ethereum-and-bitcoin-data-in-google-bigquery-and-pub-sub-765b71cd57b5)并由 Google 维护，更新通常只落后实时区块链 4 分钟。为了让用户能复现示例，我们也把这份数据放到了 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 供查询，以及公共桶 `gs://clickhouse_public_datasets/ethereum` 中。

## 前提假设

在选择哪些数据存 ClickHouse、哪些留在 BigQuery 时，我们通常看到用户会先找出实时分析应用最常用的那些查询。对于流式分析数据，这通常是按时间维度切出的一个数据子集。

在本文余下部分，我们做以下假设：

- 数据持续生成并存储在 BigQuery 中，且需要把新行持续流式写入 ClickHouse。
- 数据是只追加、不可变的。没有选择性更新某些行的需求，但丢弃较旧的数据是预期之内的，下文会描述。
- 数据上存在时间维度或递增的数值标识符，使我们可以识别出需要复制到 ClickHouse 的新行。

以太坊区块链数据天然满足这些性质。在我们的场景里，使用的就是区块时间戳。下面我们既讨论如何把历史数据从 Big Query 迁移到 ClickHouse，也讨论如何持续追加新数据。

## BigQuery 与 ClickHouse 数据类型和表结构的差异

在 ClickHouse 与 BigQuery 之间搬数据的用户会立刻注意到，ClickHouse 在数值类型上提供了更细的精度。例如 BigQuery 提供的数值类型是 [INT64、NUMERIC、BIGNUMERIC 和 FLOAT64](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#numeric_types)。对比来看，ClickHouse 为 decimal、[float](https://clickhouse.com/docs/en/sql-reference/data-types/float) 和 [int](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint) 提供了多种精度。借此，ClickHouse 用户可以优化存储与内存开销，从而获得更快的查询和更低的资源消耗。下面我们把每种 BigQuery 类型映射到等价的 ClickHouse 类型：

| **BigQuery** | **ClickHouse** |
|---|---|
| [ARRAY](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#array_type) | [Array(t)](https://clickhouse.com/docs/en/sql-reference/data-types/array) |
| [NUMERIC](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#decimal_types) | [Decimal(P, S), Decimal32(S), Decimal64(S), Decimal128(S)](https://clickhouse.com/docs/en/sql-reference/data-types/decimal) |
| [BIG NUMERIC](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#decimal_types) | [Decimal256(S)](https://clickhouse.com/docs/en/sql-reference/data-types/decimal) |
| [BOOL](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#boolean_type) | [Bool](https://clickhouse.com/docs/en/sql-reference/data-types/boolean) |
| [BYTES](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#bytes_type) | [FixedString](https://clickhouse.com/docs/en/sql-reference/data-types/fixedstring) |
| [DATE](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#date_type) | [Date32](https://clickhouse.com/docs/en/sql-reference/data-types/date32)（范围更窄） |
| [DATETIME](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#datetime_type) | [DateTime](https://clickhouse.com/docs/en/sql-reference/data-types/datetime)、[DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64)（范围更窄、精度更高） |
| [FLOAT64](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#floating_point_types) | [Float64](https://clickhouse.com/docs/en/sql-reference/data-types/float) |
| [GEOGRAPHY](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#geography_type) | [Geo 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/geo) |
| [INT64](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#integer_types) | [UInt8, UInt16, UInt32, UInt64, UInt128, UInt256, Int8, Int16, Int32, Int64, Int128, Int256](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint) |
| [INTERVAL](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#integer_types) | 不支持独立类型，[可作为表达式使用](https://clickhouse.com/docs/en/sql-reference/data-types/special-data-types/interval/#usage-remarks)，或[通过函数](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions/#addyears-addmonths-addweeks-adddays-addhours-addminutes-addseconds-addquarters)实现 |
| [JSON](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#json_type) | [JSON](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-semi-structured/#relying-on-schema-inference) |
| [STRING](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#string_type) | [String（字节）](https://clickhouse.com/docs/en/sql-reference/data-types/string) |
| [STRUCT](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#constructing_a_struct) | [Tuple](https://clickhouse.com/docs/en/sql-reference/data-types/tuple)、[Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested) |
| [TIME](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#time_type) | [DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |
| [TIMESTAMP](https://cloud.google.com/bigquery/docs/reference/standard-sql/data-types#timestamp_type) | [DateTime64](https://clickhouse.com/docs/en/sql-reference/data-types/datetime64) |

当 ClickHouse 类型有多个候选时，考虑数据的实际范围，选所需精度最低的那个。同时考虑使用[合适的 codec](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 进一步压缩。

BigQuery 表的当前表结构可以用下面的查询获取：

```sql
SELECT table_name, ddl FROM `bigquery-public-data`.crypto_ethereum.INFORMATION_SCHEMA.TABLES
WHERE  table_name = 'blocks';
```

原始的 BigQuery 表结构可以在[这里](https://github.com/blockchain-etl/ethereum-etl/blob/develop/docs/schema.md#blockscsv)找到。利用上面查询的结果，我们可以基于各列已知的取值范围，创建一张类型合适的 ClickHouse 表。你可以再跑一个查询来识别数据范围与基数，例如：

```sql
SELECT
 MAX(number) AS max_number,
 MIN(number) AS min_number,
 MAX(size) AS max_size,
 MIN(size) AS min_size
FROM bigquery-public-data.crypto_ethereum.blocks

max_number    min_number    max_size    min_size
16547585    0    1501436    514
```

我们对这些表结构做了一些基础优化，采用合适的类型与 codec 以最小化存储，但完整分析留到后续专门讲这个数据集的博客。blocks 的表结构：

```sql
CREATE TABLE ethereum.blocks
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

其他表的表结构可以在[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/schemas)找到。注意我们没有把列设为 Nullable，尽管它们在原始 BigQuery 表结构里是可空的。对大多数查询来说，并不需要区分默认值与 Null 值。通过使用默认值，我们避开了 Nullable 额外的 [UInt8 列开销](https://clickhouse.com/docs/en/optimize/avoid-nullable-columns)。我们还为这些表选了主键，以优化预期的查询。最后，鉴于 BigQuery 按[物理或逻辑大小](https://cloud.google.com/bigquery/docs/information-schema-table-storage#forecast_storage_billing)对数据存储计费，记录这些表各自的大小是有价值的。这些信息可以[从 UI](https://cloud.google.com/bigquery/docs/information-schema-table-storage) 选中表并查看详情获得，也可以用一条简单查询：

```sql
SELECT
table_name, total_rows, round(total_physical_bytes / power(1024, 3),2) as total_physical_gb, round(total_logical_bytes /power(1024, 3),2)  as total_logical_gb
FROM
 `<project id>.region-<region>.INFORMATION_SCHEMA.TABLE_STORAGE` WHERE table_name IN ('transactions', 'contracts', 'blocks', 'traces') AND table_schema='crypto_ethereum'
```

注意这条查询不能在 `bigquery-public-data` 项目上执行，需要先把表复制到你自己的项目。

下表展示了 2023 年 2 月 1 日采集的、存储在 BigQuery 中的数据集统计信息。BigQuery 的「物理」与「逻辑」大小，大致分别等价于 ClickHouse 的「压缩后」与「未压缩」大小。

| **table_name** | **total_rows** | **total_physical_gb** | **total_logical_gb** |
|---|---|---|---|
| transactions | 1,852,951,870 | 332.62 | 695.99 |

## 通过 Google Cloud Storage（GCS）批量加载

![big_query_gcs_clickhouse.png](https://clickhouse.com/uploads/big_query_gcs_clickhouse_51dcc1c1ba.png)

BigQuery 支持把数据导出到 Google 的对象存储（GCS）。在这个例子里，把公开表 `blocks`、`traces`、`transactions` 和 `contracts` 导出到 GCS，然后再把数据导入 ClickHouse Cloud。我们使用 [s3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)，因为 GCS 与 [Amazon Simple Storage Service（S3）](https://cloud.google.com/storage/docs/interoperability)是可互操作的。这个做法有一系列好处：

* BigQuery 的导出功能支持用过滤器只导出数据的一个子集。
* BigQuery 支持导出为 [Parquet、Avro、JSON 和 CSV](https://cloud.google.com/bigquery/docs/exporting-data) 等格式，以及多种[压缩类型](https://cloud.google.com/bigquery/docs/exporting-data)——这些 ClickHouse 全都支持。
* GCS 支持[对象生命周期管理](https://cloud.google.com/storage/docs/lifecycle)，可以把已导出并导入 ClickHouse 的数据在指定时间后删除。
* [Google 允许每天免费向 GCS 导出最多 50TB](https://cloud.google.com/bigquery/quotas#export_jobs)。用户只需为 GCS 存储付费。
* 导出会自动产出多个文件，每个文件最多包含 1GB 的表数据。这对 ClickHouse 有利，因为导入可以并行化。

在尝试下面的示例之前，我们建议用户先阅读[导出所需的权限](https://cloud.google.com/bigquery/docs/exporting-data#required_permissions)以及[位置（locality）建议](https://cloud.google.com/bigquery/docs/exporting-data#data-locations)，以最大化导出与导入的性能。

### 把数据导出到 GCS

在我们的示例里，使用 BigQuery SQL 界面——关于 `bq` 等替代方式见[这里](https://cloud.google.com/bigquery/docs/exporting-data#exporting_data_stored_in)。下面我们用 [EXPORT DATA 语句](https://cloud.google.com/bigquery/docs/reference/standard-sql/other-statements#export_data_statement)把 blocks 表导出到指定的 GCS 桶。虽然下面的例子导出的是整个数据集，但 SELECT 语句允许只导出一个子集。

```sql
EXPORT DATA
  OPTIONS (
    uri = 'gs://clickhouse_public_datasets/ethereum/blocks/*.csv.gz',
    format = 'CSV',
    compression = 'GZIP',
    overwrite = true,
    header = true,
    field_delimiter = ',')
AS (
  SELECT *
  FROM bigquery-public-data.crypto_ethereum.blocks
  ORDER BY number ASC
);
```

我们导出为 CSV，并要求文件用 GZIP 压缩。对区块数据来说，这大概需要 1 分钟。我们的 `uri` 参数里还有一个 `*` 字符。这确保输出被[分片成多个文件](https://cloud.google.com/bigquery/docs/exporting-data#data-locations)，带数值递增的后缀——只要导出超过 1GB 数据就会发生。

![exporting_data_bigquery.gif](https://clickhouse.com/uploads/exporting_data_bigquery_d8f7840398.gif)

### 从 GCS 把数据导入 ClickHouse

导出完成后，就可以把这些数据导入 ClickHouse 表。注意我们在执行下面的 INSERT INTO blocks 之前会先建好表。

```sql
SET parallel_distributed_insert_select = 1

INSERT INTO blocks
SELECT number, hash, parent_hash, nonce, sha3_uncles, logs_bloom, transactions_root, state_root, receipts_root, miner, difficulty, total_difficulty, size, extra_data, gas_limit, gas_used, timestamp, transaction_count, base_fee_per_gas
FROM s3Cluster('default', 'https://storage.googleapis.com/clickhouse_public_datasets/ethereum/blocks/*.gz', 'CSVWithNames', 'timestamp DateTime, number Int64, hash String, parent_hash String, nonce String, sha3_uncles String, logs_bloom String, transactions_root String, state_root String, receipts_root String, miner String, difficulty Decimal(38, 0), total_difficulty Decimal(38, 0), size Int64, extra_data String, gas_limit Int64,gas_used Int64,transaction_count Int64,base_fee_per_gas Int64')

0 rows in set. Elapsed: 22.712 sec. Processed 16.54 million rows, 19.52 GB (728.29 thousand rows/s., 859.50 MB/s.)
```

我们使用 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 函数，它是 s3 函数的分布式变体，允许把 ClickHouse Cloud 的整个集群资源用于读取与写入。设置 `parallel_distributed_insert_select=1` 确保插入被并行化，并且数据被插入到读取它的同一个节点（写入时跳过发起节点）。

上面的例子里我们没有提供认证密钥，因为桶是公开的。使用私有桶[也是支持的](https://clickhouse.com/docs/en/sql-reference/table-functions/s3/)，只要用户为该桶生成 [HMAC 密钥](https://cloud.google.com/storage/docs/authentication/managing-hmackeys)——服务级或用户级均可。其中 `Access key` 和 `Secret` 可以分别代入 `aws_access_key_id`、`aws_secret_access_key`。在下面这个需要认证的例子中，我们原地查询数据——这是即席分析的一种典型访问模式：

```sql
SELECT max(number) AS max_block_number
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/ethereum/blocks/*.csv.gz', 'CSVWithNames')

┌─max_block_number─┐
│       16542640 │
└──────────────────┘

1 row in set. Elapsed: 15.926 sec. Processed 16.54 million rows, 148.88 MB (1.04 million rows/s., 9.35 MB/s.)
```

上面用 CSV 作为交换格式是次优的。[Parquet](https://clickhouse.com/docs/en/sql-reference/formats/#data-format-parquet) 作为列式格式是更好的交换格式，因为它天然压缩，对 BigQuery 导出和 ClickHouse 查询都更快。如果使用 Parquet，你需要把 Nullable 列映射为非 Null 等价类型（因为上面表结构的选择），或者在 ClickHouse 里使用 Nullable 列。例如下面我们用 [`ifNull`](https://clickhouse.com/docs/en/sql-reference/functions/functions-for-nulls/#ifnull) 函数把 `base_fee_per_gas` 的空值映射为 0。导出到 Parquet 时[还可选用](https://cloud.google.com/bigquery/docs/exporting-data#data-locations)其他压缩算法，可能进一步提升效果，但我们把这个练习留给读者。

```sql
INSERT INTO blocks
SELECT number, hash, parent_hash, nonce, sha3_uncles, logs_bloom, transactions_root, state_root, receipts_root, miner, difficulty, total_difficulty, size, extra_data, gas_limit, gas_used, timestamp, transaction_count, ifNull(base_fee_per_gas, 0) AS base_fee_per_gas
FROM s3Cluster('default', 'https://storage.googleapis.com/bigquery_ethereum_export/blocks/*.parquet', 'REDACTED（原文公开示例凭据，已省略）', 'REDACTED（原文公开示例凭据，已省略）')
```

我们对每张表重复了上面的过程，下面是使用 Parquet 格式记录的耗时。用这个办法，我们**在不到一小时内把 4TB 数据从 BigQuery 传到了 ClickHouse**！

| **表** | **行数** | **导出文件数** | **数据大小** | **BigQuery 导出** | **Slot 时间** | **ClickHouse 导入** |
|---|---|---|---|---|---|---|
| [blocks](https://github.com/ClickHouse/examples/blob/main/ethereum/schemas/blocks.md) | 16,569,489 | 73 | 14.53GB | 23 秒 | 37 分 | 15.4 秒 |
| [transactions](https://github.com/ClickHouse/examples/blob/main/ethereum/schemas/transactions.md) | 1,864,514,414 | 5169 | 957GB | 1 分 38 秒 | 1 天 8 小时 | 18 分 5 秒 |
| [traces](https://github.com/ClickHouse/examples/blob/main/ethereum/schemas/traces.md) | 6,325,819,306 | 17,985 | 2.896TB | 5 分 46 秒 | 5 天 19 小时 | 34 分 55 秒 |
| [contracts](https://github.com/ClickHouse/examples/blob/main/ethereum/schemas/contracts.md) | 57,225,837 | 350 | 45.35GB | 16 秒 | 1 小时 51 分 | 39.4 秒 |
| **Total** | 8.26 billion | 23,577 | 3.982TB | 8 分 3 秒 | > 6 天 5 小时 | 53 分 45 秒 |

{{< figure src="/images/posts/clickhouse/blog-0225-clickhouse-bigquery-migrating-data-for-realtime-queries/01-sync-flow.svg" caption="同步链路：BigQuery 用 EXPORT DATA 把数据按 1GB 分片写成 GCS 上的 Parquet，ClickHouse 再用 s3Cluster 并行读取写入 MergeTree，查询侧靠主键与投影拿到亚秒级延迟。" >}}

### ClickHouse 与 BigQuery 的存储效率对比

如下图所示，ClickHouse 实现了大约 **8 倍**的压缩，比 BigQuery 的存储效率高出最多 **30%**。

```sql
SELECT table,
formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE database = 'ethereum'
GROUP BY table
ORDER BY sum(data_compressed_bytes) DESC

┌─table────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ traces       │ 509.39 GiB      │ 3.85 TiB          │  7.74 │
│ transactions │ 228.52 GiB      │ 1.14 TiB          │  5.09 │
│ blocks       │ 5.37 GiB        │ 15.62 GiB         │  2.92 │
│ contracts    │ 2.98 GiB        │ 15.78 GiB         │  5.3  │
└──────────────┴─────────────────┴───────────────────┴───────┘
```

总结如下，可以看到 ClickHouse 的压缩率比 BigQuery 好约 30%。

| **表** | **BigQuery 逻辑大小** | **BigQuery 物理大小** | **BigQuery 压缩比** | **ClickHouse 未压缩大小** | **ClickHouse 压缩后大小** | **ClickHouse 压缩比** |
|---|---|---|---|---|---|---|
| transactions | 695.99 GB | 332.62 GB | 2.09 | 1.14TiB | 228.52 GB | 5.09 |
| blocks | 17.05 GB | 6.25 GB | 2.73 | 15.62GB | 5.37 GB | 2.92 |
| traces | 4212.71 GB | 738.45 GB | 5.7 | 3.85 TiB | 509.39 GB | 7.74 |
| contracts | 51.33 GB | 3.54 GB | 14.5 | 15.78 GB | 2.98 GB | 5.3 |

## 使用定时查询

上面的做法对批量加载数据很有效，适合开发与实验。但它没有解决一个事实：我们的 BigQuery 表一直在收到新数据。所以生产环境需要另一种方案，来处理持续追加新数据。

### 调度数据导出

一种做法是简单地用 Big Query 的[定时查询（scheduled query）](https://cloud.google.com/bigquery/docs/scheduling-queries)功能，周期性地安排导出。只要你能接受数据进入 ClickHouse 有一些延迟，这个做法实现和维护都很容易。

在我们的例子里，会每小时调度一次导出。每小时我们导出最近 60 分钟的数据。不过我们把这个窗口做了偏移，以便容忍区块被提交到区块链并出现在 BigQuery 中的延迟。这个延迟通常不超过 4 分钟，我们保守地取 15 分钟。因此每次运行导出时，我们导出的是从 `now-75mins` 到 `now-15mins` 的所有行。可视化如下：

![scheduled_big_query_export.png](https://clickhouse.com/uploads/scheduled_big_query_export_bbeb902807.png)

为了确保我们的窗口查询不会漏掉任何数据，我们需要把区间计算**锚定在调度时间**上——它可通过一个叫 [`run_time`](https://cloud.google.com/bigquery/docs/scheduling-queries) 的变量获得——而不是锚定在实际执行时间上，后者可能略有偏差。

现在我们可以调度下面的查询，每小时运行一次，导出以太坊区块数据。**务必把你第一次导出任务的开始时间安排在导入之后至少 75 分钟，以避免重复！**

```sql
DECLARE
 export_time_lower TIMESTAMP DEFAULT TIMESTAMP_SUB(@run_time, INTERVAL 75 MINUTE);
DECLARE
 export_time_upper TIMESTAMP DEFAULT TIMESTAMP_SUB(@run_time, INTERVAL 15 MINUTE);

EXPORT DATA
 OPTIONS ( uri = CONCAT('gs://clickhouse_public_datasets/ethereum/blocks/increment-', CAST(UNIX_SECONDS(TIMESTAMP_TRUNC(CURRENT_TIMESTAMP(), HOUR)) AS STRING), '*.parquet'),
   format = 'PARQUET', overwrite = true) AS (
 SELECT
   *
 FROM
   bigquery-public-data.crypto_ethereum.blocks
 WHERE
   timestamp > export_time_lower
   AND timestamp <= export_time_upper
 ORDER BY
   number ASC );
```

![scheduling_queries_bigquery.gif](https://clickhouse.com/uploads/scheduling_queries_bigquery_d14103dc91.gif)

这个增量导出完成得快得多（多数情况下几分钟），因为 BigQuery 的表按 timestamp 列做了分区，这些过滤条件能快速生效。

关于查询语法的一些细节：

* 上面的查询只导出 blocks。其他表的等价查询非常相似，只是要用 `block_timestamp` 列代替 `timestamp`。
* 导出文件带 `increment-` 前缀。这让我们在导入时能只定位增量文件（见下文）。
* 我们在文件名里带上当前时间的 epoch 秒，用的是表达式 `CAST(UNIX_SECONDS(TIMESTAMP_TRUNC(CURRENT_TIMESTAMP(), HOUR)) AS STRING)`。这让我们在导入时能定位到具体文件（见下文）。

### 调度数据导入

截至本文写作时，ClickHouse 还没有内置的导入调度方式（[提案](https://github.com/ClickHouse/ClickHouse/issues/33919)正在讨论中），但我们可以用外部任务来调度这个导入。这有多种实现方式——用 lambda 函数、[Cloud Run](https://cloud.google.com/run/docs/triggering/using-scheduler)，甚至 [dbt 中的增量物化](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar)——但为了演示简单，我们用一个简单的 cron。

下面这个 bash 脚本可以由 cron 在导出完成后周期性运行。这个例子处理 blocks 表，但很容易改成其他表。

```bash
#!/bin/bash

max_date=$(clickhouse-client --query "SELECT toInt64(toStartOfHour(toDateTime(max(block_timestamp))) + toIntervalHour(1)) AS next FROM ethereum.transactions");

clickhouse-client --query "INSERT INTO blocks SELECT number, hash, parent_hash, nonce, sha3_uncles, logs_bloom, transactions_root, state_root, receipts_root, miner, difficulty, total_difficulty, size, extra_data, gas_limit, gas_used, timestamp, transaction_count, ifNull(base_fee_per_gas, 0) AS base_fee_per_gas
FROM s3(''https://storage.googleapis.com/clickhouse_public_datasets/ethereum/blocks/increment-' || toString(${max_date}) || '-*.parquet')"
```

这里第一行找出 ClickHouse 中数据的当前最大时间。我们用 [`toStartOfHour`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions/#tostartofhour) 函数把它取整到小时，加一小时，再把值转成 Int64。这给我们一个 epoch 秒值。与 `increment-` 前缀拼接后，它就定位到 cron 任务执行时当前小时对应的文件。下一行用 s3 函数把这个文件简单导入表中。

这个做法的一个替代方案是导入所有 `increment-*` 中时间戳大于 `max_date` 的行，即 `WHERE timestamp > ${max_date}`。但这要求我们扫描所有增量文件。虽然起初很快，但随着文件数量增长，性能会随时间退化。

### 填补缺口

如果我们先做批量导入，再调度上面的导入与导出查询，那么在批量加载完成到增量加载开始之间，数据里必然会有一段「缺口」。再次强调，把增量导出安排在批量数据导入之后 75 分钟开始、以避免重复，这一点很重要。

这个缺口可以按下面的步骤轻松补上。我们以 blocks 数据集为例，但对其他表用 `block_timestamp` 列，流程完全相同。注意我们在把增量数据加载进 ClickHouse **之前**做这件事。

1. 查询 ClickHouse 中数据的最大时间戳，确定缺口的**下界**。

```sql
SELECT max(timestamp)
FROM blocks
┌──────max(timestamp)─┐
│ 2023-02-02 13:34:11 │
└─────────────────────┘
```

2. 假设上面的查询已按调度执行、且一次增量导入已完成，找出导出文件中的最小时间戳，即缺口的**上界**。

```sql

SELECT min(timestamp)
FROM s3('https://storage.googleapis.com/bigquery_ethereum_export/blocks/increment-*.parquet')
┌─────────────min(timestamp)─┐
│ 2023-02-02 14:22:47.000000 │
└────────────────────────────┘
```

3. 导出 (2) 中识别出的时间区间之间的数据。用一个便于识别的前缀，例如 `gap`。

```sql
EXPORT DATA
 OPTIONS ( uri = CONCAT('gs://bigquery_ethereum_export/blocks/gap-*.parquet'),
   format = 'PARQUET',
   overwrite = TRUE) AS (
 SELECT * FROM
   bigquery-public-data.crypto_ethereum.blocks
 WHERE
   timestamp > '2023-02-02 13:34:11' AND timestamp < '2023-02-02 14:22:47'
 ORDER BY
   number ASC );
```

4. 用正确的 `gap-` 前缀把这些文件导入表中。

```sql
INSERT INTO blocks SELECT number, hash, parent_hash, nonce, sha3_uncles, logs_bloom, transactions_root, state_root, receipts_root, miner, difficulty, total_difficulty, size, extra_data, gas_limit, gas_used, timestamp, transaction_count, ifNull(base_fee_per_gas, 0) AS base_fee_per_gas
FROM s3('https://storage.googleapis.com/bigquery_ethereum_export/blocks/gap-*.parquet')
```

### 处理失败

上面的做法在导出失败时需要人工介入。导入任务则更健壮，它永远不会把同一个文件导入多次。如果最新文件已经导入，或者当前小时的文件导出失败，它就不做任何操作。如果导出失败之后被修复，这个脚本可以按需运行任意多次，补齐缺失的小时并追赶上来。

以目前的形式，前面那个脚本意味着 ClickHouse 中的以太坊数据最多落后区块链 **85 分钟**——假设我们在增量导出完成后 10 分钟执行 cron。我们可以改造上面的流程，[把导出降到分钟级](https://cloud.google.com/appengine/docs/flexible/scheduling-jobs-with-cron-yaml#formatting_the_schedule)。但那需要改造上面的导入脚本，很可能要加一个过滤条件——这个练习留给读者，或者考虑换个工具……

> 💡 **译注**：这段看起来像是实现细节，其实是整条链路最容易出错的地方，值得讲清「为什么」。这里的核心约束是：**导出端按时间窗口切分，导入端按文件名匹配**，两端各自的幂等性来源不同。导出端不幂等——同一小时可能被导出两次（重跑、补洞），所以只能靠「首次导出延后 75 分钟 + 只导出 `[now-75, now-15]`」这种窗口设计来避免重叠。导入端则是幂等的——脚本用 ClickHouse 里已有的 `max_date` 推出「下一个该导入的小时」，所以重复执行不会重复导入。这也解释了为什么缺口的上下界要分别从 ClickHouse 和导出文件两侧去取：一侧是导入进度，一侧是导出进度，中间的洞只能靠一次定向补导来填。而 85 分钟这个数字就是延迟的账：75 分钟窗口 + 10 分钟 cron 间隔。

## 用 Dataflow 在 BigQuery 与 ClickHouse 之间流式传输数据

[Google Cloud Dataflow](https://cloud.google.com/dataflow) 是一个全托管服务（Apache Beam 的[一个 Runner](https://beam.apache.org/documentation/basics/#runner)），用于在 Google Cloud Platform 生态内执行 Apache Beam 管道。[Apache Beam](https://beam.apache.org/) 是一个开源统一编程模型（由 Google 开发），用于定义并执行数据处理管道，包括 ETL、批处理与流（连续）处理。基于 [Dataflow 模型论文](http://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf)，Dataflow 允许用户用 [Python](https://beam.apache.org/documentation/sdks/python/)、[Go](https://beam.apache.org/documentation/sdks/go/) 或 [Java](https://beam.apache.org/documentation/sdks/java/) 开发管道，并部署到 GCE 上运行。这些管道由 [I/O 连接器](https://beam.apache.org/documentation/io/connectors/)（连接数据源、提供读（source）与写（sink）操作）以及[转换操作](https://beam.apache.org/documentation/programming-guide/#applying-transforms)（便于数据处理）组成。关键在于，这个框架提供的原语让这些管道及其操作能以[并行方式](https://beam.apache.org/documentation/runtime/model/)在批处理或流式模式下执行。如果你对这个方向感兴趣，我们强烈建议先读[基本概念](https://beam.apache.org/documentation/basics/#runner)。

其他数据集可能需要更多转换逻辑，但我们只是想在 BigQuery 与 ClickHouse 之间流式传输数据。除了把行分组成批（为了高效插入 ClickHouse），不需要其他转换。BigQuery 有一个[核心 I/O 连接器](https://beam.apache.org/documentation/io/built-in/google-bigquery/)，提供[简单的读取行的 source 接口](https://beam.apache.org/documentation/io/built-in/google-bigquery/#reading-from-bigquery)。ClickHouse 在 Apache Beam 中通过一个[官方 IO 连接器](https://beam.apache.org/releases/javadoc/2.10.0/org/apache/beam/sdk/io/clickhouse/ClickHouseIO.html)获得支持，但仅限 Java SDK。目前它只提供 sink 支持，且要求目标表已存在。虽然 Python SDK 没有内置 ClickHouse 支持，但 Beam 提供了简便的方式，通过一个 [ParDo sink 连接器](https://beam.apache.org/documentation/io/developing-io-overview/#sinks)转换来编写。[Apache Beam 对外部库的支持](https://medium.com/google-cloud/installing-python-dependencies-in-dataflow-fe1c6cf57784)让我们可以使用 ClickHouse Python 客户端来执行向 ClickHouse 的插入。最后，一个简单的 [BatchElements](https://beam.apache.org/releases/pydoc/2.22.0/apache_beam.transforms.util.html#apache_beam.transforms.util.BatchElements) 转换让我们能在插入 ClickHouse 之前把行分组。下面展示一个基础实现的关键部分，以说明这个方向的潜力。完整示例在[这里](https://github.com/ClickHouse/examples/blob/main/ethereum/batch/beam_dataflow/sync_clickhouse.py)。

![clickhouse_data_flow.png](https://clickhouse.com/uploads/clickhouse_data_flow_6052a93ed8.png)

要执行这个管道来迁移 blocks 表，需要按下面这样运行 Python 代码。这假设你已经把机器配置好、[能使用 Google Dataflow 并具备所需权限](https://cloud.google.com/dataflow/docs/quickstarts/create-pipeline-python)：

```sql
python -m sync_clickhouse --target_table ethereum.blocks --clickhouse_host <clickhouse_host> --clickhouse_password <password> --region us-central1 --runner DataflowRunner --project <GCE project> --temp_location gs://<bucket> --requirements_file requirements.txt
```

注意还需要通过 [requirements.txt](https://github.com/ClickHouse/examples/blob/main/ethereum/batch/beam_dataflow/requirements.txt) 提供依赖，并提供一个可以缓存数据的 GCS 桶，因为 BigQuery 连接器的工作方式就是先把数据导出到桶里、再以它为中间存储——有点像我们前面的做法。GCE 控制台提供了不错的过程可视化。

![dataflow_execution.png](https://clickhouse.com/uploads/dataflow_execution_abb63d43da.png)

上面的做法有以下局限，我们把这些改进留作读者的练习：

* 理想方案是利用持续运行、随着源不断新增数据而工作的流式管道。然而流式管道需要一个[无界源](https://beam.apache.org/documentation/basics/#pcollection)，而 BigQuery 的源是有界的，所以不能用于流式管道。我们改用批处理管道，它基于一个快照运行到完成然后停止。这里最简单的方案是让管道在启动时识别 ClickHouse 中的当前最大时间戳，并把它作为传给 BigQuery 的过滤条件。之后管道可以很容易地用 [Cloud Scheduler](https://cloud.google.com/community/tutorials/schedule-dataflow-jobs-with-cloud-scheduler) 调度运行。
* 我们的 ClickHouse 连接器必须把行组织成二维数组，以便 ClickHouse Python 客户端使用。这项工作也可以做成一个并行的 ParDo。
* 我们用 [BatchElements 转换](https://beam.apache.org/releases/pydoc/2.22.0/apache_beam.transforms.util.html#apache_beam.transforms.util.BatchElements)以固定大小 10000k 分批。其他数据集可能需要调整。注意这个转换也支持自适应分批。
* 我们通过 requirements.txt 文件提供依赖。这是最简单的上手方式，但在[生产环境](https://medium.com/google-cloud/installing-python-dependencies-in-dataflow-fe1c6cf57784)中不推荐。

## 关于持续数据加载的说明

对这个特定数据集来说，实现持续数据加载的上述做法实际上可以更简单一些，因为 Google 已通过其他途径提供了这份数据。以太坊数据[由 Google 发布在一个公共 Pub/Sub topic 上](https://medium.com/google-cloud/live-ethereum-and-bitcoin-data-in-google-bigquery-and-pub-sub-765b71cd57b5)，可以在数据可用时消费。我们仍然会用下面的技术把历史以太坊数据加载到 ClickHouse，但之后大概会写一个 Google Dataflow 任务，或者用 Vector——它同时支持[把 pub/sub 作为 source](https://vector.dev/docs/reference/configuration/sources/gcp_pubsub/) 和[把 ClickHouse 作为 sink](https://vector.dev/docs/reference/configuration/sinks/clickhouse/)。这个问题可能还有其他解法，我们欢迎建议。

## 在 ClickHouse 中丢弃较旧的数据

对大多数部署来说，ClickHouse 出色的数据压缩意味着你可以长期以细粒度格式存储数据。对我们的以太坊数据集来说，这大概没什么特别的好处，因为我们很可能需要保留区块链的完整历史以供许多查询使用，例如计算账户余额。

不过，有一些简单且可扩展的丢弃旧数据的方法，可能适用于其他数据集。例如，可以[使用 TTL 特性](https://clickhouse.com/blog/using-ttl-to-manage-data-lifecycles-in-clickhouse)在 ClickHouse 中让旧数据过期，粒度可以是行级或列级。通过[按日期分区](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)可以做得更高效，从而按设定间隔高效删除数据。作为示例，我们在下面把 `blocks` 表的结构改为按月分区。超过五年的行则通过 TTL 特性高效过期。设置项 [ttl_only_drop_parts](https://clickhouse.com/docs/en/operations/settings/settings/#ttl_only_drop_parts) 确保只有当某个 part 内所有行都过期时才丢弃该 part。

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

注意分区对查询[既有正面也有负面影响](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)，更应把它看作数据管理特性，而不是优化查询性能的工具。

## 在 ClickHouse 中运行查询

这个数据集值得用一整篇博客来讨论可能的查询。[etherium-etl 工具](https://github.com/blockchain-etl/ethereum-etl)的作者（正是用它把数据加载进 BigQuery）[发表了](https://evgemedvedev.medium.com/)一份很棒的博客列表，聚焦于这个数据集上的洞察。在后续博客中，我们会覆盖这些查询，展示它们如何转换成 ClickHouse 语法，以及其中一些如何能显著加速。目前我们先给出几个更简单的查询作为起点。

### 每日以太坊供应量

原始的 BigQuery 查询记录在 [Awesome BigQuery views](https://github.com/blockchain-etl/awesome-bigquery-views/blob/master/ethereum/ether-supply-by-day.sql) 中，并在[这里](https://medium.com/google-cloud/how-to-query-ether-supply-in-bigquery-90f8ae795a8)讨论过，执行需要 6 秒。优化后的 ClickHouse 查询只需 **0.009 秒**——这就是对比 ClickHouse 与 BigQuery 时的巨大差异。

![ether_supply.png](https://clickhouse.com/uploads/ether_supply_26efdd3501.png)

```sql
ALTER TABLE traces ADD PROJECTION trace_type_projection (
                    SELECT trace_type,
                    toStartOfDay(block_timestamp) as date, sum(value) as value GROUP BY trace_type, date
                    )
ALTER TABLE traces MATERIALIZE PROJECTION trace_type_projection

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

┌────────────────date─┬────────────supply─┐
│ 1970-01-01 00:00:00 │ 72009990.49948001 │
│ 2015-07-30 00:00:00 │ 72049301.59323001 │
│ 2015-07-31 00:00:00 │    72085493.31198 │
│ 2015-08-01 00:00:00 │    72113195.49948 │
│ 2015-08-02 00:00:00 │    72141422.68698 │
...

3 rows in set. Elapsed: 0.009 sec. Processed 11.43 thousand rows, 509.00 KB (1.23 million rows/s., 54.70 MB/s.)
```

![ether_supply_console.png](https://clickhouse.com/uploads/ether_supply_console_a873b69514.png)

注意这个查询已经[用 projection 做了优化](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple#option-3-projections)——这是 ClickHouse 中为特定工作负载做优化的众多工具之一。

### 随时间变化的平均以太坊成本

摘自这个数据集在 Kaggle 上[最流行的 notebook](https://www.kaggle.com/code/mrisdal/visualizing-average-ether-costs-over-time)。我们最初重写这个查询时加入了一个 left anti-join，不过[看起来并不需要](https://gist.github.com/gingerwizard/f3f6f7bcec5bf6ba62763b75e4385c89)。因此这里使用的是更优化的版本：

![avg_ether_costs.png](https://clickhouse.com/uploads/avg_ether_costs_a5b3a447ff.png)

```sql
SELECT
    SUM(value / POWER(10, 18)) AS sum_tx_ether,
    AVG(gas_price * (receipt_gas_used / POWER(10, 18))) AS avg_tx_gas_cost,
    toStartOfDay(block_timestamp) AS tx_date
FROM transactions
WHERE (receipt_status = 1) AND (value > 0) AND (block_timestamp > '2018-01-01') AND (block_timestamp <= '2018-12-31')
GROUP BY tx_date
ORDER BY tx_date ASC

┌───────sum_tx_ether─┬───────avg_tx_gas_cost─┬─────────────tx_date─┐
│  8246871.766893768 │ 0.0005370300954867644 │ 2018-01-01 00:00:00 │
│ 13984780.926949782 │ 0.0005844979818261873 │ 2018-01-02 00:00:00 │
│ 13975588.850788314 │ 0.0006050748915709839 │ 2018-01-03 00:00:00 │
│ 20231765.935660254 │ 0.0007000256320466776 │ 2018-01-04 00:00:00 │

364 rows in set. Elapsed: 0.673 sec. Processed 250.90 million rows, 8.28 GB (373.01 million rows/s., 12.31 GB/s.)
```

![avg_ether_costs_console.png](https://clickhouse.com/uploads/avg_ether_costs_console_cf7a93027a.png)

### 最受欢迎的 10 个以太坊收藏品（[ERC721](https://wirexapp.com/blog/post/erc20-vs-erc721-whats-the-difference-0341)）

这个查询由 [BigQuery 市场](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-public-dataset-smart-contract-analytics)中列出的数据集推广，可以在[这里](https://console.cloud.google.com/bigquery?sq=283459204595:76c4e247fba2463cabc746e19c114cc9&project=clickhouse-cloud)加载。

![most_popular_collectables.png](https://clickhouse.com/uploads/most_popular_collectables_95a5920968.png)

```sql
SELECT to_address, count() AS tx_count
FROM transactions
WHERE to_address IN (
    SELECT address
    FROM contracts
    WHERE is_erc721 = true
)
GROUP BY to_address
ORDER BY tx_count DESC
LIMIT 5

┌─to_address─────────────────────────────────┬─tx_count─┐
│ 0x06012c8cf97bead5deae237070f9587f8e7a266d │  4949539 │
│ 0x06a6a7af298129e3a2ab396c9c06f91d3c54aba8 │   646405 │
│ 0xd73be539d6b2076bab83ca6ba62dfe189abc6bbe │   443184 │
│ 0x1a94fce7ef36bc90959e206ba569a12afbc91ca1 │   181073 │
│ 0xf5b0a3efb8e8e4c201e2a935f110eaaf3ffecb8d │   148123 │
└────────────────────────────────────────────┴──────────┘

10 rows in set. Elapsed: 0.804 sec. Processed 374.39 million rows, 19.09 GB (465.46 million rows/s., 23.74 GB/s.)
```

这三个查询的延迟都因把执行卸载到 ClickHouse 而有不同程度的改善。改善幅度会有所不同：访问模式已知、且聚焦于单表分析的查询受益最大。上面这些查询就是完美的例子，可以想象它们为一个应用提供支撑。在这些情况下，可以利用 ClickHouse 的主键和 projection 等特定特性，获得 **10 倍以上**的性能提升。

## 结论

在这篇博客中，我们探讨了如何把数据从 BigQuery 搬移到 ClickHouse 进行分析，以及这两种技术如何互补。我们展示了多种加载数据、保持同步的做法，以及如何利用 ClickHouse 在这份数据之上做实时分析。后续的文章里，我们会更详细地探索这个以太坊数据集。

与此同时，我们把这份数据集放到了一个公开的 ClickHouse 部署中供探索（[sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&)），也放在公共 GCS 桶 `gs://clickhouse_public_datasets/ethereum` 中。欢迎你[下载免费的开源版 ClickHouse](https://clickhouse.com/clickhouse#getting_started) 自行部署试用，或者开一个 [ClickHouse Cloud 免费试用](https://clickhouse.cloud/signUp)。ClickHouse Cloud 是基于 ClickHouse 的全托管无服务器产品，你可以在其中轻松开始构建实时应用，而不必操心基础设施的部署与管理。

## 资源

关于以太坊与查询这个数据集，我们推荐以下资源。

- [How to replay time series data from Google BigQuery to Pub/Sub](https://medium.com/google-cloud/how-to-replay-time-series-data-from-google-bigquery-to-pub-sub-c0a80095124b)
- [Evgeny Medvedev series on the blockchain analysis](https://evgemedvedev.medium.com/)
- [Ethereum in BigQuery: a Public Dataset for smart contract analytics](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-public-dataset-smart-contract-analytics)
- [Awesome BigQuery Views for Crypto](https://github.com/blockchain-etl/awesome-bigquery-views)
- [How to Query Balances for all Ethereum Addresses in BigQuery](https://medium.com/google-cloud/how-to-query-balances-for-all-ethereum-addresses-in-bigquery-fb594e4034a7)
- [Visualizing Average Ether Costs Over Time](https://www.kaggle.com/code/mrisdal/visualizing-average-ether-costs-over-time)
- [Plotting Ethereum Address Growth Chart in BigQuery](https://medium.com/google-cloud/plotting-ethereum-address-growth-chart-55cc0e7207b2)
- [Comparing Transaction Throughputs for 8 blockchains in Google BigQuery with Google Data Studio](https://evgemedvedev.medium.com/comparing-transaction-throughputs-for-8-blockchains-in-google-bigquery-with-google-data-studio-edbabb75b7f1)
- [Introducing six new cryptocurrencies in BigQuery Public Datasets—and how to analyze them](https://cloud.google.com/blog/products/data-analytics/introducing-six-new-cryptocurrencies-in-bigquery-public-datasets-and-how-to-analyze-them)

---

## 总结

- **定位分工**：BigQuery 留作权威存储与探索式深度分析；ClickHouse 只承载「访问模式固定、要求亚秒响应、QPS 高」的那部分查询。把全量分析负载搬过去反而不划算。
- **批量迁移走 GCS + Parquet**：`EXPORT DATA` 按 1GB 自动分片，ClickHouse 用 `s3Cluster` 并行读入；4TB 数据不到 1 小时，瓶颈在导入（53 分钟）而非导出（8 分钟）。
- **结构设计的三条约定**：选精度最低的数值类型、不用 Nullable（用默认值省掉 UInt8 开销）、按预期查询选主键——压缩率因此比 BigQuery 高约 30%。
- **增量同步的两个坑**：一是时间窗口必须锚定 `@run_time` 而非执行时间；二是首次导出至少要等批量导入后 75 分钟，否则重叠数据会重复导入。
- **缺口必须单独补**：批量导入与增量开始之间必然有空档，处理方式是从 ClickHouse 取 `max(timestamp)` 作下界、从导出文件取 `min(timestamp)` 作上界，用 `gap-` 前缀定向补导。
- **把 BigQuery 查询改写成 ClickHouse 时要吃透访问模式**：ether supply by day 从 6 秒到 0.009 秒的关键不是引擎更快，而是加了 projection——同样的查询不加投影收益会小得多。
