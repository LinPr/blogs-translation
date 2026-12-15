# 用 ClickHouse、Confluent Cloud 与 ClickPipes 做实时事件流

> 原文标题：Real-time event streaming with ClickHouse, Confluent Cloud and ClickPipes
> 原文链接：https://clickhouse.com/blog/real-time-event-streaming-with-confluent-cloud-clickhouse-and-clickpipes
> 发布日期：2023-07-20
> 原文作者：Dale McDiarmid

---

## 核心要点

- ClickPipes 是 ClickHouse Cloud 原生的**全托管摄取服务**，当前只支持 Kafka，但把上一版架构里的 Kafka Connect sink 连接器整个省掉了。
- 架构从「Pub/Sub Source 连接器 + ClickHouse Sink 连接器」两个组件，缩成「Source 连接器 + 一个 ClickPipe」，接收表与物化视图逻辑完全不变。
- 数据仍是 Google 公开的 Ethereum 数据集，四张表规模分别是 Blocks 约 1700 万行（日增 7k）、Transactions 20 亿+（日增约 100 万）、Traces 70 亿+（日增 500 万）、Contracts 6000 万+（日增约 5 万）。
- 消息以 JSON 字符串放在 `MessageData` 列里，靠 `JSONExtract` 系列函数在物化视图里解析并写入最终表，无需在客户端定义 schema。
- 上一版方案的硬约束是「全部组件都必须在 Confluent Cloud 上」；ClickPipes 让自建 Kafka 或 MSK 的用户也能用同一条路径。
- 该版本发布时 ClickPipes 仍处于 private preview，需要加入 waitlist。

## 导读

上一篇里，作者用 Confluent Cloud 的自定义连接器把官方 ClickHouse Kafka Connector 跑起来，从 Google Pub/Sub 一路把 Ethereum 事件送进 ClickHouse Cloud。那套架构能用，但要求所有组件都放在 Confluent Cloud 上，而且多一个需要在 ClickHouse 侧维护的 sink 连接器。这篇讲的是把它简化：ClickPipes 让 ClickHouse Cloud 直接从 Kafka topic 拉数据，接收端只需要建表和一个物化视图。读完你能看到两条架构的差异在哪、ClickPipe 具体怎么配，以及为什么「谁来拉数据」这个方向的改变能省掉一个组件。

---

## 引言

在最近的一篇文章里，我们探索了一个实时流式用例，用的是部署在 Confluent Cloud 自定义连接器产品上的官方 ClickHouse Kafka Connector。当时我们用了一份由 Google 发布、托管在公开 pub/sub 上的 Ethereum 区块链数据集。

本文用 ClickPipes 简化这套架构——它是 ClickHouse Cloud 最近发布的全托管摄取服务。这让我们降低了架构复杂度，也绕开了此前的一些限制。

## ClickPipes

[ClickPipes](https://clickhouse.com/cloud/clickpipes) 是 ClickHouse Cloud 的一项原生功能，让用户能连接到远程 Kafka broker，并立刻开始把数据摄取到自己的 ClickHouse service 中。这释放了 ClickHouse Cloud 的全部潜力，让用户能利用近实时数据做洞察与分析。目前只支持 Kafka，但我们计划扩展支持的数据源与系统列表，把 ClickPipes 变成 ClickHouse Cloud 的完整连接平台。更多细节推荐看我们的[发布文章](https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service)。

## 数据集

测试数据集用的是 Google 在公开项目里提供的 Ethereum 加密货币数据集。

阅读本文不需要任何加密货币方面的经验，但感兴趣的话，[Ethereum 入门](https://ethereum.org/en/developers/docs/intro-to-ethereum/)是一份有用的概览，Google 那篇讲[这份数据集如何构建](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset)的博客也值得看。

简单回顾一下，我们的数据集包含 4 张表。它是完整数据的一个子集，但足以回答大多数常见问题：

* **Blocks** —— 区块是一批交易的集合，并带有前一个区块的哈希。约 1700 万行，每天增长 7k。
* **Transactions** —— 交易是来自账户的、经过密码学签名的指令。账户发起交易以更新 Ethereum 网络的状态，例如把 ETH 从一个账户转给另一个账户。超过 20 亿行，每天新增约 100 万。
* **Traces** —— 内部交易，可以借此查询所有 Ethereum 地址及其余额。超过 70 亿行，每天新增 500 万。
* **Contracts** —— 「智能合约」就是运行在 Ethereum 区块链上的程序。超过 6000 万行，每天新增约 5 万。

## 架构演进

在更早的一篇博客里，我们详细探索过这份数据集，把 [BigQuery 与 ClickHouse 做了对比](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)，其中提出了一种基于批处理的方式让这份数据集在 ClickHouse 里保持最新。做法是通过一个定时查询[定期从公开的 BigQuery 表导出数据](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries#scheduling-data-export)到 GCS，再用一个简单的定时 cron 任务[把它导入 ClickHouse](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries#scheduling-data-import)。

![定时导出方案](https://clickhouse.com/uploads/Scheduled_Export_27ac957720.png)

这在当时足够满足我们的需求，也一直被用来为我们的公开 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 环境保持最新、服务我们的加密货币爱好者用户；但它引入了令人不满意的延迟——数据在区块链和 BigQuery 上可用、到能在 ClickHouse 里查询之间，大约差 30 分钟。

幸运的是，Google 也把这份数据集提供在了若干[公开 Pub/Sub topic](https://medium.com/google-cloud/live-ethereum-and-bitcoin-data-in-google-bigquery-and-pub-sub-765b71cd57b5) 上，提供了一条可消费的事件流。距 Ethereum 区块链只有 4 分钟延迟，这个数据源能让我们提供与 BigQuery 相当的服务。

要一条健壮的管道把这些公开 Pub/Sub topic 接到 ClickHouse，同时又想尽量少做前期工作、少背未来的维护负担，用我们的 Kafka Connect 连接器、由 Confluent 托管基础设施的云上方案看起来是理想解。除了降低数据在 ClickHouse 里可用的延迟，Kafka 还让我们能缓冲多达 N 天的数据，并在需要时提供重放能力。

要实现这套架构，我们还需要一种可靠的方式把消息从 Pub/Sub 送到 Kafka。Confluent 为此提供了一个 source 连接器，同样是零代码部署。把这些连接器组合起来，就得到下面这套简单架构：

![Pub/Sub 导出方案](https://clickhouse.com/uploads/Pub_Sub_Export_1_579ea9c537.png)

关于实现这套架构的更多细节，见我们的[上一篇博客](https://clickhouse.com/blog/real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse)。

这套架构虽然满足我们的需求，但它要求用户在所有组件上都使用 Confluent Cloud。对我们这个具体问题这不算问题，但对使用自建 Kafka 或 MSK 搭配 ClickHouse Cloud 的用户来说，ClickPipes 提供了更简单的方案。

有了 ClickPipes，我们可以把这套架构再简化一步。不必部署 Kafka Connector 把数据发到 ClickHouse Cloud，我们只要从 Kafka topic 里拉数据即可。如下图所示：

{{< figure src="/images/posts/clickhouse/blog-0798-real-time-event-streaming-with-confluent-cloud-clickhouse-and-clickpipes/01-compare.svg" caption="两种把 Kafka 数据送进 ClickHouse 的方式：上一版要在 ClickHouse 侧部署 sink 连接器，ClickPipes 则由 ClickHouse Cloud 自己从 topic 拉取。" >}}

## 认识 ClickPipes

消息由 Pub/Sub Connector 以 JSON 格式投递到我们的 Kafka topic，每种数据类型一个 topic。关于如何配置它们的更多细节可以在[这里](https://clickhouse.com/blog/real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse#create-a-pubsub-subscription)找到。

### 管道回顾

在新架构里，我们为每个 Kafka topic 创建一个 ClickPipe，把数据送到与之前相同的接收表。提醒一下：这些表假定数据以 JSON 字符串形式放在 `MessageData` 列里。以 Blocks 数据为例：

```sql
CREATE TABLE default.block_messages
(
  `MessageData` String,
  `AttributesMap` Map(String, String)
)
ENGINE = MergeTree
ORDER BY tuple()

SELECT *
FROM default.block_messages
LIMIT 1
FORMAT PrettyJSONEachRow
```

```json
{
    "MessageData": "{\"type\": \"block\", \"number\": 17635706, \"hash\": \"0x44886d4a33deea1b76564ac6068357ee7e167a4e2b625d47e0bd048e7592bdee\", \"parent_hash\": \"0xbabfb51d4d645081c6fb28eccebf27543de094e4bb8e31d1b884a72a0a948f9b\", \"nonce\": \"0x0000000000000000\", \"sha3_uncles\": \"0x1dcc4de8dec75d7aab85b567b6ccd41ad312451b948a7413f0a142fd40d49347\", \"logs_bloom\": \"0x3061030f...\", \"transactions_root\": \"0xe61ff16a082b53be8893e64224b0840de8f4ba246b7f2e1021227496750ce37d\", \"state_root\": \"0xdcb4abc3f10a51bb1691f5aa6b94d841360d454e44c848e04040e00d492c7a93\", \"receipts_root\": \"0x6376166e9180aa437e67b27c7119ceef073a99bcdbbbca00e5322c92661d7f4f\", \"miner\": \"0x4675c7e5baafbffbca748158becba61ef3b0a263\", \"difficulty\": 0, \"total_difficulty\": 58750003716598352816469, \"size\": 84025, \"extra_data\": \"0x6265617665726275696c642e6f7267\", \"gas_limit\": 30000000, \"gas_used\": 14672410, \"timestamp\": 1688657471, \"transaction_count\": 168, \"base_fee_per_gas\": 36613178634, \"withdrawals_root\": \"0xf213df7058a0ee7055c61c1703db0d27cfbec98a930ec0b46ae60f228aec3f16\", \"withdrawals\": [{\"index\": 9612515, \"validator_index\": 147393, \"address\": \"0x5363aedb6dcd082c77642d5bf663eabe916031f7\", \"amount\": 14340397}]}",
    "AttributesMap": {
        "item_id": "block_0x44886d4a33deea1b76564ac6068357ee7e167a4e2b625d47e0bd048e7592bdee",
        "item_timestamp": "2023-07-06T15:31:11Z"
    }
}
```

为了把这份数据抽取到最终表，我们用一个物化视图，利用 [JSONExtract 系列函数](https://clickhouse.com/docs/en/sql-reference/functions/json-functions)。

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
  `base_fee_per_gas` UInt64,
  `withdrawals_root` String,
  `withdrawals.index` Array(UInt64),
  `withdrawals.validator_index` Array(Int64),
  `withdrawals.address` Array(String),
  `withdrawals.amount` Array(UInt64)
)
ENGINE = MergeTree
ORDER BY timestamp
```

这个视图会在行被插入 `block_messages` 表时执行，转换数据并把结果插入最终的 `blocks` 表。我们的目标 `blocks` 表 schema 如下：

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
  `base_fee_per_gas` UInt64,
  `withdrawals_root` String,
  `withdrawals.index` Array(UInt64),
  `withdrawals.validator_index` Array(Int64),
  `withdrawals.address` Array(String),
  `withdrawals.amount` Array(UInt64)
)
ENGINE = MergeTree
ORDER BY timestamp
```

其余数据类型——traces、transactions 和 contracts——走同样的流程。

![物化视图流程](https://clickhouse.com/uploads/mv_flow_044b62d925.png)

### 配置 ClickPipes

配置 ClickPipes 很简单。首先我们要从 Confluent 集群拿到 API key 和 endpoint。注意记下下面看到的 bootstrap server 地址。

![在 Confluent Cloud 中获取连接信息](https://clickhouse.com/uploads/clickpipes_confluent_details_ffd8b7bafe.gif)

记下这些凭据与 endpoint 之后，我们就能在 Cloud Console 里创建 ClickPipe。下面我们为 blocks 数据集创建一个 ClickPipe，从 Confluent Cloud 的 `block_messages` Kafka topic 消费消息，并插入到同名的表里。选择 Confluent Cloud 作为源时请注意以下几点提示，我们希望在未来版本中改进：

* 用 API key 和 secret 分别作为 Login 和 Password
* 确保 Consumer Group 设置为一个唯一的字符串。未来版本中我们可能会预填这个设置。
* 用先前复制的 bootstrap endpoint 作为 Server 地址。

![在控制台创建 ClickPipe](https://clickhouse.com/uploads/clickpipes_ethereum_a4a4c9a962.gif)

如图所示，我们把 Kafka topic 映射到已有的表——在我们的例子里这张表是预先建好的。用户也可以按需新建表，把消息字段映射到不同名字的列上。

> 💡 **译注**：这里省掉的不只是一个组件，而是一整段「谁负责推进 offset」的责任。用 Kafka Connect sink 时，连接器作为 Kafka 的消费者运行在 Confluent 的执行器里，它必须把消费位点与 ClickHouse 的插入结果对齐；而 ClickPipes 把消费者搬进了 ClickHouse Cloud，位点管理与目标表的写入在同一个控制面里，所以配置项从「一整套连接器 JSON」变成了「地址 + 凭据 + topic → 表」。代价是方向固定：只在 ClickHouse Cloud 上可用，自建集群用不了这条路。

## 结论

本文演示了 ClickHouse Cloud 的新能力 ClickPipes，以及如何用它简化上一篇博客中提出的流式架构。ClickPipes 是 ClickHouse Cloud 的原生能力，目前处于 private preview。想试用 ClickPipes 的用户可以[在这里加入 waitlist](https://clickhouse.com/cloud/clickpipes#joinwaitlist)。

你可以按[文档中的说明](https://clickhouse.com/docs/en/integrations/clickpipes)创建第一个 ClickPipes。更多细节见：

* [ClickPipes 网站](https://clickhouse.com/cloud/clickpipes)
* [视频演示](https://www.youtube.com/watch?v=rSUHqyqdRuk)
* [文档](https://clickhouse.com/docs/en/integrations/clickpipes)
* [发布博客](https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service)

## 总结

- **省掉的是 sink 连接器，不是数据流。** Pub/Sub → Kafka 这一段还是要靠 Confluent 的 source 连接器；变的只是 Kafka → ClickHouse 这一段由 ClickHouse Cloud 自己拉。
- **接收端逻辑零改动。** `block_messages` 表结构、`JSONExtract` 物化视图、目标 `blocks` 表都和上一版完全一样，ClickPipe 只负责把消息推进来。
- **方向决定适用面。** Kafka Connect 方案要求全部组件都在 Confluent Cloud；ClickPipes 只要求 ClickHouse Cloud 能连到 Kafka，自建 Kafka 与 MSK 因此都能接入。
- **解析放在库内。** 消息体是一段转义过的 JSON 字符串，schema 由物化视图在插入时解析，客户端不需要维护 schema registry。
- **当时仍是 private preview。** 想用要加入 waitlist，只支持 Kafka，其他数据源属于后续规划。
