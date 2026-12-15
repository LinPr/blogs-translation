# 发布 CryptoHouse：由 ClickHouse 与 Goldsky 驱动的免费区块链分析

> 原文标题：Announcing CryptoHouse: Free Blockchain Analytics powered by ClickHouse and Goldsky
> 原文链接：https://clickhouse.com/blog/announcing-cryptohouse-free-blockchain-analytics
> 发布日期：2024-08-06

---

## 核心要点

- ClickHouse 与 Goldsky 联合推出 **CryptoHouse**（crypto.clickhouse.com），完全免费，用 SQL 直接查 Solana 与 Ethereum 链上数据，查询**实时返回**，不需要像既有公共服务那样提交任务后异步等待结果。
- Solana 侧开放 6 张表：`blocks`、`transactions`、`token_transfers`、`block_rewards`、`accounts`、`tokens`；Ethereum 提供同类数据集。
- 数据体量：`transactions` 未压缩 **468.91 TiB**（压缩后 79.34 TiB，压缩比 5.91），`transactions_non_voting` 未压缩 162.20 TiB；Goldsky 以 **10 个 worker** 一条管道处理全部边数据，约 **6000 行/秒**写入，回填阶段最高接近 **50 万行/秒**。
- 免费额度靠 ClickHouse 配额实现：单条查询最多扫描 **100 亿行**、必须 **60 秒**内完成、每用户每小时 **60 条**查询，另有内存上限。
- 用 `Null` 表引擎 + `Materialized View` 在写入侧把 JSON 字符串转成 tuple，是绕开 Mirror 管道不支持嵌套类型的实用手法。
- 同一份明细查询扫 21 亿行耗时 **1.783 秒**，走物化视图的等价查询只需 **0.007 秒**——这是 CryptoHouse 敢开放给任意用户的性能基础。

## 导读

公共区块链分析服务长期有个体验断层：你要么排队等异步任务跑完再取结果，要么自己搭一套数据管道。CryptoHouse 想解决的就是这个——把 ClickHouse 的实时分析能力包上一层免费 UI，让任何人都能敲一句 SQL 拿到链上数据。这篇是官方的发布说明兼技术复盘，讲清了两件事：Goldsky 如何把 Solana 每秒 3000–4000 笔交易整理成行式数据集，以及 ClickHouse 侧如何用配额、物化视图和 `ReplacingMergeTree` 在「人人可查」和「不被打爆」之间取得平衡。读完你能理解一条从链上节点到浏览器表格的完整链路，以及为什么免费服务必须在写入侧就把计算做掉。

---

**TL;DR：** 我们很高兴发布 CryptoHouse，访问地址 [crypto.clickhouse.com](https://crypto.clickhouse.com)，这是由 ClickHouse 驱动的免费区块链分析服务。

现有的公共区块链分析服务需要提交排期任务、异步执行查询，而 ClickHouse 提供的是实时分析——即时返回查询响应，等于把数据访问权民主化了。用户可以用 SQL 查询这些数据，数据由 [Goldsky](https://goldsky.com/) 实时更新，而且不收费。我们自研的 UI 支持保存和分享查询、提供基础图表能力，并附带一批示例帮用户上手。我们欢迎外部向[示例查询库](https://github.com/ClickHouse/CryptoHouse)贡献内容，共同推进这件事。

从今天起，CryptoHouse 用户可以免费查询 Solana 的[区块](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS5ibG9ja3MKTElNSVQKICAgIDEwMDA)、[交易](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS50cmFuc2FjdGlvbnMKTElNSVQKICAgIDEwMDA)、[代币转账](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS50b2tlbl90cmFuc2ZlcnMKTElNSVQKICAgIDEwMDA)、[出块奖励](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS5ibG9ja19yZXdhcmRzCkxJTUlUCiAgICAxMDAw)、[账户](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS5hY2NvdW50cwpMSU1JVAogICAgMTAwMA)和[代币](https://crypto.clickhouse.com?query=U0VMRUNUCiAgICAqCkZST00KICAgIHNvbGFuYS50b2tlbnMKTElNSVQKICAgIDEwMDA)数据。Ethereum 也提供类似的数据集。我们计划在未来几个月扩展数据范围、接入更多区块链。

![cryptohouse_screenshot.png](https://clickhouse.com/uploads/cryptohouse_screenshot_b1440c9cc9.png)

如果你好奇我们为什么做、又是怎么做出这个服务的，接着往下读……

## 区块链分析的需求

区块链是复杂的实体，每秒能处理数千笔交易和智能合约执行。理解它们的变化与状态，对做投资决策的投资人和编写这些合约的开发者都至关重要。

SQL 是做这类分析的天然语言，但这带来两个显著挑战：（1）把区块链实体转换成结构化的行式格式；（2）找到一个数据库，既能扛住高吞吐、可能达到 PB 级的数据量，又能服务用户需要的分析查询。

## ClickHouse 是区块链分析的标准选择

作为一个开源 OLAP 数据库，ClickHouse 的列式设计与高度并行的执行引擎让它非常适合存储区块链数据。这让查询能扫过数 TB 数据，在完整数据集上给出快速分析。也正因如此，我们看到 ClickHouse 越来越多地被用于区块链分析，Goldsky、Nansen 等公司都把 ClickHouse 放在其产品的核心位置。

## 构建一个公共服务

关注 ClickHouse、熟悉我们那些公开 demo 的人都知道，我们喜欢拿大数据集做文章、并在上面搭服务。今年早些时候我们发布了 [ClickPy](https://clickpy.clickhouse.com/)，提供 Python 包下载量的免费分析。更近一些，[adsb.exposed](https://adsb.exposed/) 用飞行数据做出的视觉效果惊艳了整个社区。

我们早就知道区块链有可能满足我们对大型复杂数据集的胃口。在主流区块链里，我们知道 Solana 网络兼具规模与复杂度。虽然市面上已有公共区块链分析服务，但用户通常得安排查询、等它异步执行完，再把结果持久化下来稍后取用。作为 ClickHouse 的维护者，我们清楚自己能做得更好——以极低的成本提供链上实时分析，让用户写查询、实时拿响应，把数据访问权民主化。

ClickHouse 这一侧我们心里有底，但坦率地说，我们并不是加密领域的专家。把 Solana 区块链转换成结构化行式格式，看起来牵扯不少领域知识。于是这个「挑战」一直挂起，直到今年早些时候的几场偶遇。

## Goldsky 登场

[Goldsky](https://goldsky.com/) 是一家专注加密货币数据基础设施的产品，为开发者提供工具，用来自 Solana 和其他区块链网络的数据构建出色的实时应用。他们的平台通过以结构化格式实时流式传输区块链事件、并直接投递到数据库等服务，帮助开发者构建可靠、数据驱动的 Web3 应用。

Goldsky 自己内部业务使用 ClickHouse 已有一段时间，同时他们的客户经常要求把区块链数据发送到自己那些想做分析的 ClickHouse 集群里。去年年底我们为[一篇用户故事](https://clickhouse.com/blog/clickhouse-redpanda-architecture-with-goldsky)采访 Goldsky CTO Jeff Ling 时，分享了我们想构建后来成为 CryptoHouse 的这个想法。出乎意料的是，Jeff 非常想参与，主动承担了问题里的数据工程部分！

## 数据工程的挑战

Solana 每秒产生 3000–4000 笔交易，这些数据需要直接从节点抽取。最初 Goldsky 用开源软件落地了 Solana 支持，本质上就是抓取区块链节点内置的 API。这个做法形成的架构是：检测到新块就放进队列，由多个 worker 负责拉取所有需要的交易，然后以尽可能低的延迟写入 [Goldsky Mirror 数据流平台](https://goldsky.com/products/mirror)。

实践中，每笔交易还会被抽取成额外的数据集，比如代币转账和账户变更。因此接入框架也做了调整，以覆盖所有下游需要的转换。

数据现在已实时流入平台，接着我们为所有想支持的表分别创建了 mirror 管道配置。其中需要一些转换，把数据对齐到表结构——这些表结构针对高效存储做了优化，并瞄准用户最常跑的那类查询。

```yaml
# blocks 表的示例管道 —— 所有表都按这个模式重复一遍
name: clickhouse-partnership-solana
sources:
  blocks:
    dataset_name: solana.edge_blocks
    type: dataset
    version: 1.0.0
transforms:
  blocks_transform:
    sql: >
      SELECT hash as block_hash, `timestamp` AS block_timestamp, height, leader, leader_reward, previous_block_hash, slot, transaction_count
      FROM blocks
    primary_key: block_timestamp, slot, block_hash
sinks:
  solana_blocks_sink:
    type: clickhouse
    table: blocks
    secret_name: CLICKHOUSE_PARTNERSHIP_SOLANA
    from: blocks_transform
```

最后，由于最终 schema 里需要 tuple，我们很难把数据集里的 JSON 转成正确的格式。解决办法是组合使用 [Null 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/null)和 Materialized View，在 ClickHouse 内做 JSON 字符串到 tuple 的专属转换。例如下面这个视图和 Null 表负责接收 tokens 数据集的插入，物化视图的结果再写进最终的 `solana.tokens` 表：

```sql
CREATE TABLE solana.stage_tokens
(
	`block_slot` Int64,
	`block_hash` String,
	`block_timestamp` DateTime64(6),
	`tx_signature` String,
	`retrieval_timestamp` DateTime64(6),
	`is_nft` Bool,
	`mint` String,
	`update_authority` String,
	`name` String,
	`symbol` String,
	`uri` String,
	`seller_fee_basis_points` Decimal(38, 9),
	`creators` String,
	`primary_sale_happened` Bool,
	`is_mutable` Bool
)
ENGINE = Null

CREATE MATERIALIZED VIEW solana.stage_tokens_mv TO solana.tokens
(
	`block_slot` Int64,
	`block_hash` String,
	`block_timestamp` DateTime64(6),
	`tx_signature` String,
	`retrieval_timestamp` DateTime64(6),
	`is_nft` Bool,
	`mint` String,
	`update_authority` String,
	`name` String,
	`symbol` String,
	`uri` String,
	`seller_fee_basis_points` Decimal(38, 9),
	`creators` Array(Tuple(String, UInt8, Int64)),
	`primary_sale_happened` Bool,
	`is_mutable` Bool
)
AS SELECT block_slot, block_hash, block_timestamp, tx_signature, retrieval_timestamp, is_nft, mint, update_authority, name, symbol, uri, seller_fee_basis_points, arrayMap(x -> (x.1, (x.2) = 1, x.3), CAST(creators, 'Array(Tuple(String, Int8, Int64))')) AS creators,primary_sale_happened, is_mutable
FROM solana.stage_tokens
```

这个做法极其高效，还给了我们很大灵活性，让我们能以接近 **50 万行/秒**的速度回填数据。

在边缘侧，我们可以轻松优化成只用一条管道、10 个 worker 来处理全部边数据，相当于每秒写入约 **6000 行**。

想深入了解 ClickHouse 里增量物化视图如何工作的用户，我们推荐看[这份文档](https://clickhouse.com/docs/en/materialized-view)或[这个视频](https://www.youtube.com/watch?v=QUigKP7iy7Y)。

> 查询时用户可能注意到，部分 Solana 区块和交易的 `timestamp` 值是 `1970-01-01`、`height` 为 0。Goldsky 提供的是新数据，而 2024 年 6 月之前的行是从 BigQuery 回填的。那份数据里某些 timestamp 和 height 是 Null，在 ClickHouse 里就变成了对应类型的默认值——Date 和 Int64。我们打算长期修复这些数据质量问题。

{{< figure src="/images/posts/clickhouse/blog-0090-announcing-cryptohouse-free-blockchain-analytics/01-flow.svg" caption="CryptoHouse 的数据链路：Goldsky 从 Solana 节点抽取事件、经 Mirror 管道以 ClickHouse sink 写入，ClickHouse 侧再用 Null 表加物化视图把 JSON 转成 tuple，最终由 CryptoHouse UI 用 SQL 实时查询。" >}}

## ClickHouse 侧的挑战

### 保证公平使用

Solana 区块链的数据量对 ClickHouse 来说并不惊人——最大的 transactions 表约 500TiB（如下所示）——但我们想提供一种「任何人都能写 SQL 查询」的能力。这就带来了如何在所有用户之间公平管理资源、并确保单条查询不会吃掉全部内存或 CPU 的问题。

```sql
SELECT
   `table`,
   formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
   formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
   round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.parts
WHERE (database = 'solana') AND active
GROUP BY `table`
ORDER BY sum(data_compressed_bytes) DESC

┌─table─────────────────────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ transactions                  │ 79.34 TiB       │ 468.91 TiB        │  5.91 │
│ transactions_non_voting       │ 17.89 TiB       │ 162.20 TiB        │  9.07 │
│ token_transfers               │ 3.08 TiB        │ 18.84 TiB         │  6.11 │
│ block_rewards                 │ 1.31 TiB        │ 10.85 TiB         │  8.28 │
│ accounts                      │ 47.82 GiB       │ 217.88 GiB        │  4.56 │
│ blocks                        │ 41.17 GiB       │ 82.64 GiB         │  2.01 │
│ tokens                        │ 3.42 GiB        │ 10.10 GiB         │  2.96 │
└───────────────────────────────┴─────────────────┴───────────────────┴───────┘

10 rows in set. Elapsed: 0.009 sec. Processed 1.42 thousand rows, 78.31 KB (158.79 thousand rows/s., 8.74 MB/s.)
Peak memory usage: 99.91 KiB.
```

为了保证公平使用（以及成本可预测），我们施加了 [ClickHouse 使用配额](https://clickhouse.com/docs/en/operations/quotas)，把单条查询能扫描的行数限制在 **100 亿行**。查询还必须在 **60 秒**内完成（得益于 ClickHouse 的性能，大多数都能做到），并且每个用户每小时最多 **60 条**查询。其他关于内存使用的限制同样是为了服务稳定与公平使用。

### 用物化视图加速查询

有些查询天生比其他查询的计算开销更大。区块链查询还常常需要扫描海量数据，在数千亿行上算汇总统计。为了让这类查询可行，我们提供 ClickHouse Materialized View——它把计算从查询时挪到写入时。这能极大加速特定查询，并让用户拿到在整个数据集上预先算好的统计。这些视图会随着数据插入实时增量更新。举例来说，考虑[下面这个查询](https://crypto.clickhouse.com?query=U0VMRUNUCiAgdG9TdGFydE9mSG91cihibG9ja190aW1lc3RhbXApIGFzIGhvdXIsCiAgYXZnKGZlZSAvIDFlOSkgQVMgYXZnX2ZlZV9zb2wsCiAgc3VtKGZlZSAvIDFlOSkgYXMgZmVlX3NvbApGUk9NCiAgc29sYW5hLnRyYW5zYWN0aW9uc19ub25fdm90aW5nCldIRVJFIGJsb2NrX3RpbWVzdGFtcCA-IHRvZGF5KCkgLSBJTlRFUlZBTCAxIE1PTlRICkdST1VQIEJZCiAgMQpPUkRFUiBCWQogIDEgQVND)，它计算过去一个月里每一天的手续费：

```sql
SELECT
  toStartOfDay(block_timestamp) as day,
  avg(fee / 1e9) AS avg_fee_sol,
  sum(fee / 1e9) as fee_sol
FROM
  solana.transactions_non_voting
WHERE block_timestamp > today() - INTERVAL 1 MONTH
GROUP BY
  1
ORDER BY 1 DESC

31 rows in set. Elapsed: 1.783 sec. Processed 2.12 billion rows, 50.98 GB (1.19 billion rows/s., 28.58 GB/s.)
Peak memory usage: 454.44 MiB.
```

这个查询扫了约 21 亿行，2 秒完成。用户也可以用某个[示例查询](https://crypto.clickhouse.com?query=LS1EYWlseSBmZWVzLiBUaGlzIHVzZXMgYSBtYXRlcmlhbGl6ZWQgdmlldywgZ3JvdXBpbmcgYnkgZGF5LiBGb3IgbW9yZSBncmFudWxhciBwZXJpb2RzIHVzZSB0aGUgc29sYW5hLnRyYW5zYWN0aW9uc19ub25fdm90aW5nIHRhYmxlIGUuZy4gaHR0cHM6Ly9jcnlwdG8uY2xpY2tob3VzZS5jb20_cXVlcnk9VTBWTVJVTlVJSFJ2VTNSaGNuUlBaa2h2ZFhJb1lteHZZMnRmZEdsdFpYTjBZVzF3S1NCaGN5Qm9iM1Z5TENCaGRtY29abVZsTHpGbE9Ta2dRVk1nWVhablgyWmxaVjl6YjJ3c0lITjFiU2htWldVdk1XVTVLU0JoY3lCbVpXVmZjMjlzSUVaU1QwMGdjMjlzWVc1aExuUnlZVzV6WVdOMGFXOXVjMTl1YjI1ZmRtOTBhVzVuSUZkSVJWSkZJR0pzYjJOclgzUnBiV1Z6ZEdGdGNEbzZaR0YwWlNBOUlDQW5NakF5TkMwd055MHlOaWNnSUVkU1QxVlFJRUpaSURFZ1QxSkVSVklnUWxrZ01TQkJVME0KU0VMRUNUCiAgZGF5LAogIGF2Z01lcmdlKGF2Z19mZWVfc29sKSBhcyBhdmcsCiAgc3VtTWVyZ2UoZmVlX3NvbCkgYXMgZmVlX3NvbApGUk9NCiAgc29sYW5hLmRhaWx5X2ZlZXNfYnlfZGF5IFdIRVJFIGRheSA-IHRvZGF5KCkgLSBJTlRFUlZBTCAxIE1PTlRICkdST1VQIEJZCiAgZGF5Ck9SREVSIEJZCiAgZGF5IERFU0M)得到同样的结果，该示例利用了物化视图：

```sql
SELECT day,
	avgMerge(avg_fee_sol) AS avg,
	sumMerge(fee_sol) AS fee_sol
FROM solana.daily_fees_by_day
WHERE day > today() - INTERVAL 1 MONTH
GROUP BY day
ORDER BY day DESC

31 rows in set. Elapsed: 0.007 sec. Processed 1.38 thousand rows, 60.54 KB (184.41 thousand rows/s., 8.11 MB/s.)
Peak memory usage: 4.88 MiB.
```

这条 0.007 秒完成。注意该视图是按天聚合的，所以对需要更细粒度统计的查询（比如某一天的按小时统计），我们建议直接用源表 `solana.transactions_non_voting`。

现有的视图是与 [Solana Foundation](https://solana.org/) 合作开发、并在测试中不断优化的。如果用户发现某条查询撞上配额上限、而自己认为社区会从中受益，只要在项目仓库[这里](https://github.com/ClickHouse/CryptoHouse)提个 issue 即可。我们可以按需创建视图并回填数据。未来我们希望能把这套流程自动化，并提供一个构建系统，让用户通过 PR 提交视图提案或示例查询。

> 💡 **译注**：这里的取舍是「谁来付计算的钱」。明细查询把成本压在查询侧，任何人都可能用一次 `SELECT *` 扫掉几百 GB；物化视图把成本挪到写入侧，一次性算好并增量维护，查询时只读几千行。对一个免费开放给公众的服务来说，这是唯一能把单用户成本压到可忽略的做法——代价是灵活性：视图按天聚合后，想要按小时或按账户维度就得回到源表，而源表恰恰是最容易撞配额的地方。

### 数据去重

为了高效投递事件，Goldsky 提供的是 at-least-once 语义。意思是虽然我们能保证收到链上发生的所有数据，但在极少数情况下同一个事件可能收到不止一次。为此，我们的表使用 [ReplacingMergeTree 引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)。

![replacingMergeTree.png](https://clickhouse.com/uploads/replacing_Merge_Tree_620ff642aa.png)

这类引擎会对表排序键取值相同的事件去重（多数情况下就是 `block_timestamp` 和 `slot`）。去重过程在后台异步进行，是最终一致的。如果插入了重复事件，一段时间内结果可能略有偏差，但考虑到行数之大、重复占比之小，我们预计这很少成为问题——大多数查询也不需要行级精确。关于 ReplacingMergeTree 的工作细节，见[这里](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)。

### 使用 ClickHouse Cloud

支撑这个服务的实例托管在 ClickHouse Cloud 上。这带来多项好处，尤其是存储与计算分离。数据只在对象存储里存一份，我们就能按用户需求独立扩缩 CPU 和内存。如果看到这个服务的用户需求上涨，我们只要加节点——不需要重新分片或重新分布数据。除了简化运维，用对象存储还意味着我们既能（实际上是）无限扩展，又能以低成本交付这个服务。

![storage_and_compute.png](https://clickhouse.com/uploads/storage_and_compute_855fb7afc0.png)

最后，我们还利用了今年早些时候进入开源的 [ClickHouse 查询缓存](https://clickhouse.com/docs/en/operations/query-cache)。

## 构建 UI

数据工程和 ClickHouse 侧的挑战都解决之后，我们想提供一个用户喜欢用的服务，于是做了一个简单 UI，让用户能编写和分享查询。

![cryptohouse query editor](https://clickhouse.com/uploads/cryptohouse_9af043ee72.gif)

考虑到用户经常需要可视化结果，这个 UI 还支持简单的多维图表，由 e-charts 驱动。

![cryptohouse charts](https://clickhouse.com/uploads/cryptohouse_v2_4ce990d368.gif)

注意，用户可以把查询与自带的示例一起保存。不过这些查询不会持久化在服务端，只存在于浏览器本地存储里。

## 查询技巧

为了避免撞上配额上限，我们建议用户：

* **用物化视图**。它们刻意把计算挪到写入时，把用户查询需要读的行数降到最低。许多视图使用 AggregateFunction 类型，用于存储聚合的中间结果。查询时需要配合 `-Merge` 函数使用，例如这里。
* **在主表上带日期过滤** —— 物化视图按天聚合。需要更细粒度分析时，请看基础表，比如 transactions。这些表包含每个事件，因此有数千亿行。查询这些表时一定带上日期过滤，避免超过一个月的时间跨度。

## 如果用户想要更多……

虽然我们尽力把配额给得足够宽松，但预计有些用户会想跑比 CryptoHouse 所能提供的更强算力的查询。CryptoHouse 定位是社区用途，不面向要做服务或商业产品化的组织，因此不支持更高查询量。

如果你需要更高配额、或出于上述目的需要发更多查询，我们建议[联系 Goldsky](https://goldsky.com/pricing)，他们可以在专属 ClickHouse 实例里提供数据。这个实例还能按你的访问模式与需求调优，带来更优性能和更低查询延迟。

## 结论

我们很高兴宣布 CryptoHouse 现已面向我们的用户和加密社区开放。这篇博客覆盖了部分技术细节。

想了解更多细节的读者，我们将在 [9 月的 Solana Breakpoint](https://solana.com/breakpoint) 与 Goldsky 一起做一场面向开发者的分享，讲这个服务的内部实现和遇到的挑战。

欢迎用户在[公开仓库](https://github.com/ClickHouse/CryptoHouse)里提 issue 和讨论。

## 总结

- **CryptoHouse 的核心卖点是「实时」而非「免费」**：既有公共服务要求用户提交排期任务、异步取结果，ClickHouse 把响应时间压到亚秒级，这才让「随便问问」式的探索成为可能。
- **免费额度是设计的一部分，不是妥协**：100 亿行扫描上限、60 秒超时、每小时 60 条查询、内存上限，四条限制共同保证单个用户无法拖垮共享实例。
- **物化视图是免费服务的成本开关**：明细查询 1.783 秒扫 21 亿行，走视图 0.007 秒；把计算挪到写入侧，是把边际查询成本降到接近零的唯一办法。
- **`Null` 表 + 物化视图解决的是「入库类型不匹配」**：Mirror 管道送出的是 JSON 字符串，目标表要 tuple，用 `Null` 引擎当接收器、物化视图做 `CAST` 与 `arrayMap`，顺带拿到接近 50 万行/秒的回填速度。
- **at-least-once 语义必须配 `ReplacingMergeTree`**：重复事件靠排序键（通常是 `block_timestamp` + `slot`）在后台异步去重，因此结果是最终一致而非立即精确。
- **2024 年 6 月之前的回填数据存在质量瑕疵**：`timestamp` 为 `1970-01-01`、`height` 为 0 的行来自 BigQuery 的 Null 值落到 ClickHouse 默认值，做历史分析时要把这些行排除。
