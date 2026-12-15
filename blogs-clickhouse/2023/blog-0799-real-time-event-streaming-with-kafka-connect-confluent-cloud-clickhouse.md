# 用 ClickHouse、Kafka Connect 与 Confluent Cloud 做实时事件流

> 原文标题：Real-time Event Streaming with ClickHouse, Kafka Connect and Confluent Cloud
> 原文链接：https://clickhouse.com/blog/real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse
> 发布日期：2023-06-22
> 原文作者：Dale McDiarmid

---

## 核心要点

- 官方开源 ClickHouse Kafka Connector 基于 Kafka Connect 框架、用 Keeper Map 表引擎实现 exactly-once，已通过 Confluent Cloud 测试，并以「Custom Connector」形式上架。
- 整条流水线零代码：Pub/Sub Source Connector 把 Google 公开的 Ethereum 事件流写进 Kafka，ClickHouse Sink Connector 再把 JSON 消息写进 ClickHouse Cloud。
- 消息格式是 `MessageData`（转义 JSON 字符串）+ `AttributesMap`，因此需要一张 `Null` 引擎的接收表加一个物化视图，用 `JSONExtract` 系列函数在插入时解析。
- `allow_simdjson=0` 是必须的：默认的 simdjson 无法解析超过 UInt64 范围的整数（`total_difficulty` 就是这种值），要退回 RapidJSON。
- 订阅的 ack deadline 必须从默认 10 秒调到 60 秒，否则连接器来不及确认，会产生重复消息——这是实测踩到的坑，也符合 Confluent 的建议。
- 吞吐调优的关键在 task 数：每个 task 单线程、独占 partition，task 数超过 partition 数没有收益；而 Confluent 自定义连接器默认每批最多 500 行，可能把插入频率推到每秒 1 次以上，需要开启 Asynchronous Inserts 避免 "too many parts"。整套成本很小：Google Cloud 侧每月不到 $1，Confluent 侧每天约 $6。

## 导读

这篇文章讲怎么用纯 UI 配置（不写一行代码）把 Google Pub/Sub 上的 Ethereum 事件流接进 ClickHouse Cloud：Confluent Cloud 提供托管的 Kafka 与 Kafka Connect，ClickHouse 提供官方 connector，中间用 Pub/Sub Source Connector 打通。价值不只在「比特币数据怎么进 ClickHouse」，更在于它把一条生产级流式管道的全部关键决策点摊开讲了——ack deadline 为什么必须调、exactly-once 为什么在这个场景下该关掉、task 数为什么要等于 partition 数、以及默认 500 行的批大小为什么会把 ClickHouse 逼出 "too many parts"。读完你可以照抄这套配置，也能理解每一处配置背后的约束。

---

## ClickHouse Kafka Connector 简介

[今年早些时候](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once)，我们发布了一个新的官方开源 ClickHouse Kafka connector，基于 Kafka Connect 框架。这个 connector 被设计为利用 ClickHouse 的新特性，特别是 Keeper Map 表引擎，来提供 exactly-once 语义。我们很高兴地宣布，这个 connector 已在 Confluent Cloud 中测试通过，现在可以通过「[Confluent Cloud Custom Connectors](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/overview.html)」产品使用。

本文演示如何用这种新的部署方式，把 Ethereum 加密货币事件从 Google Pub/Sub 经 Confluent Cloud 的 Kafka topic 可靠地流式送入 ClickHouse Cloud。我们做到这一点不需要写任何代码，只用 UI 配置。

示例使用一个 ClickHouse Cloud 集群的开发实例。不过这些示例在同等规模的自建集群上应当可以复现。注意托管完整的 Ethereum 数据集需要更大的实例——参见我们关于这个主题的[专门博客](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)。或者，[现在就开通你的 ClickHouse Cloud](https://clickhouse.cloud/signUp?utm_source=clickhouse&utm_medium=blog) 集群，领取 $300 额度。基础设施的事交给我们，你只管查询。

示例假定你已有 Google Cloud 与 Confluent 账号。这些示例只使用数据的最小子集，Google Cloud 侧每月成本应低于 $1，Confluent 侧每天约 $6。

## Confluent Cloud 与 Custom Connectors

Apache Kafka 是一个无处不在的开源分布式事件流平台，数千家公司用它做高性能数据管道、流式分析、数据集成和关键业务应用。

除了维护和分发 Kafka 的企业版，Confluent 还提供一个全托管的云环境，用户可以在其中部署 Kafka。这包括 Kafka Connect 框架的托管产品——Kafka Connect 是 Kafka 的一个组件，充当集中式数据枢纽，用于在数据库、键值存储、搜索索引和文件系统之间做简单的数据集成。过去，用户在 Confluent Cloud 里只能部署官方支持的 connector，只需定义并行度（task 数），不必操心相关基础设施的管理。

最近，Confluent 扩展了这一产品，支持 [Custom Connectors](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/overview.html)。这让用户可以部署任何基于 Kafka Connect 框架构建的 Java connector，只需上传编译好的包并指定关键配置项。这些 connector 反过来又能用与 Confluent 自有官方 connector 相同的托管产品来部署。

在 ClickHouse，我们经常看到用户用 Kafka 的流式能力来先处理和缓冲事件，再插入 ClickHouse 做[实时分析](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)。因此这个产品对 ClickHouse Cloud 用户和现有的 Confluent 客户都值得兴奋——他们现在可以用官方 ClickHouse Kafka Connect connector 在自己的 Kafka topic 与 ClickHouse 实例之间轻松流式传输数据，而不用操心基础设施管理。

Confluent Custom Connector 的完整文档以及目前支持的 AWS 区域可以在这里找到。

## 测试数据集

测试数据集使用 Google 在一个公开项目中提供的 Ethereum 加密货币数据集。

阅读本文不需要任何加密货币方面的经验，但感兴趣的话，Ethereum 入门是一份有用的概览，Google 那篇讲[这份数据集](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset)如何构建的博客也值得看。

概括来说，我们的数据集包含 4 张表。它是完整数据的一个子集，但足以回答大多数常见问题：

* Blocks —— 区块是一批交易的集合，并带有前一个区块的哈希。约 1700 万行，每天增长 7k。
* Transactions —— 交易是来自账户的、经过密码学签名的指令。账户发起交易以更新 Ethereum 网络的状态，例如把 ETH 从一个账户转给另一个账户。超过 20 亿行，每天新增约 100 万。
* Traces —— 内部交易，可以借此查询所有 Ethereum 地址及其余额。超过 70 亿行，每天新增 500 万。
* Contracts —— 「智能合约」就是运行在 Ethereum 区块链上的程序。超过 6000 万行，每天新增约 5 万。

## 从批处理到流式

我们在更早的一篇博客里已经详细探索过这份数据集，把 [BigQuery 与 ClickHouse 做了对比](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)，其中提出了一种基于批处理的方式让这份数据集在 ClickHouse 里保持最新。做法是通过一个定时查询[定期从公开的 BigQuery 表导出数据](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries#scheduling-data-export)到 GCS，再用一个简单的定时 cron 任务[把它导入 ClickHouse](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries#scheduling-data-import)。

![定时导出方案](https://clickhouse.com/uploads/Scheduled_Export_27ac957720.png)

这在当时足够满足我们的需求，也一直被用来为我们的公开 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 环境保持最新、服务我们的加密货币爱好者用户；但它引入了令人不满意的延迟——数据在区块链和 BigQuery 上可用、到能在 ClickHouse 里查询之间，大约差 30 分钟。

幸运的是，Google 也把这份数据集提供在了若干[公开 Pub/Sub topic](https://medium.com/google-cloud/live-ethereum-and-bitcoin-data-in-google-bigquery-and-pub-sub-765b71cd57b5) 上，提供了一条可消费的事件流。距 Ethereum 区块链只有 4 分钟延迟，这个数据源能让我们提供与 BigQuery 相当的服务。

要一条健壮的管道把这些公开 Pub/Sub topic 接到 ClickHouse，同时又想尽量少做前期工作、少背未来的维护负担，用我们的新 connector、由 Confluent 托管基础设施的云上方案看起来是理想解。除了降低数据在 ClickHouse 里可用的延迟，Kafka 还让我们能缓冲多达 N 天的数据，并在需要时提供重放能力。

要实现这套架构，我们还需要一种可靠的方式把消息从 Pub/Sub 送到 Kafka。Confluent 为此提供了一个 source connector，同样是零代码部署。把这些 connector 组合起来，就得到下面这套简单架构：

![Pub/Sub 导出方案](https://clickhouse.com/uploads/Pub_Sub_Export_1_579ea9c537.png)

{{< figure src="/images/posts/clickhouse/blog-0799-real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse/01-flow.svg" caption="零代码实时流水线：Pub/Sub 订阅被 Source 连接器拉取后写入 Kafka topic，再由 ClickHouse Sink 连接器写入 Null 接收表并触发物化视图。" >}}

## 几个简单步骤

示例使用 Ethereum 的 `blocks` 数据集。这是可用的 Ethereum 数据集中最小的一个，约 1700 万行，每天新产生 7000 个区块。不过我们对其他 Ethereum 数据集用同样的方法，必要时会引用配置文件，其中包括最大的表 `traces`——它有 70 多亿行，每天新增约 550 万行。

这份数据非常适合 ClickHouse：不可变的区块链产生的正是 append-only 的行。无论哪个数据集，一个 Pub/Sub connector 的 worker 加一个 ClickHouse Kafka Connector 的 worker 就足以支撑这个吞吐。

### 创建 Pub/Sub 订阅

[Google Pub/Sub](https://cloud.google.com/pubsub/docs/overview) 是一个异步、可扩展的消息服务，它把生产消息的服务与处理消息的服务解耦。和 Kafka 一样，**publisher** 向一个 topic 生产消息，不必关心后续如何处理；**subscriber** 通过**subscription** 异步消费。

![Pub/Sub 架构](https://clickhouse.com/uploads/google_pub_sub_4034b82ab2.png)

_来源：https://cloud.google.com/pubsub/architecture_

Google 把每个 Ethereum 数据集都作为一个公开 topic 提供，我们可以为其注册订阅。这个 topic 上的每条消息等价于 ClickHouse 中的一行。

> Pub/Sub 中前 10GB 的[吞吐数据](https://cloud.google.com/pubsub/pricing#throughput_costs)是免费的，之后 Google 收费约 $40/TB。Ethereum traces 每月约 120GB，因此大约是每月 $4。重要的是，消息一旦投递到 Kafka 我们就不再保留已确认的消息，订阅里只保留七天的[未确认消息（也是免费的）](https://cloud.google.com/pubsub/pricing#storage_costs)。

公开 topic 的命名规则如下，便于你定位：

**projects/crypto-public-data/topics/crypto_{chain}.{table_name}**

其中：

`chain` 可以是 `ethereum`、`bitcoin`、`zcash`、`litecoin`、`dogecoin` 或 `dash` 之一。我们的用途取 `ethereum`。
`table_name` 可以是 `blocks` 或 `transactions` 之一。此外对 Ethereum 还支持 `logs`、`token_transfers`、`traces`、`contracts` 和 `tokens`。我们提供了 `blocks`、`transactions`、`traces` 和 `contracts` 的配置，示例中聚焦 `blocks`。

假设你已[安装 Google Cloud CLI](https://cloud.google.com/sdk/docs/install)、[完成认证](https://cloud.google.com/sdk/docs/authorizing)并选定了具备[相关权限](https://cloud.google.com/pubsub/docs/create-subscription)的项目，那么可以用下面的命令创建一个 id 为 `ethereum.blocks` 的订阅：

```bash
gcloud pubsub subscriptions create ethereum.blocks --topic=crypto_ethereum.blocks --topic-project=crypto-public-data --ack-deadline 60

Created subscription [projects/pmm-project-377716/subscriptions/ethereum.blocks].
```

用户可以用下面的命令确认消息正在投递：

```bash
gcloud pubsub subscriptions pull ethereum.traces --format=json
[
  {
    "ackId": "FixdRkhRNxkIaFEOT14jPzUgKEUSBAgUBXx9dUJfdV1acGhRDRlyfWB9YggQUABCUi8KURkLb1xWdRVgDQGo4vPhXHgzBgtEVHheUhwIa1lUdQBWBTG5nJjfycfSPxh5a6TAyY87SOnenLpiZiw9XxJLLD5-IC1FQV5AEkwrGERJUytDCypYEU4EISE-MD5FU0RQBg",
    "message": {
      "attributes": {
        "item_id": "block_0x91af5d194d1f6450597cfe84895692cba1615487528f9aeea81bb6caecf24049",
        "item_timestamp": "2023-06-13T16:19:11Z"
      },
      "data": "eyJ0eXBlIjoiYmxvY2siLCJudW1iZXIiOjE3NDcyMjE1LCJoYXNoIjoiMHg5MWFmNWQxOTRkMWY2NDUwNTk3Y2ZlODQ4OTU2OTJjYmExNjE1NDg3NTI4ZjlhZWVhODFiYjZjYWVjZjI0MDQ5IiwicGFyZW50X2hhc2giOiIweGI0MGQ3YWExNzJmNWZmNjZhNGE5YzY1ZGE0ODY4NGI1MWVlMjI2NTU4NmJkYzZlN2RiYThkMjMzNzMzYWEzNjUiLCJub25jZSI6IjB4MDAwMDAwMDAwMDAwMDAwMCIsInNoYTNfdW5jbGVzIjoiMHgxZGNjNGRlOGRlYzc1ZDdhYWI4NWI1NjdiNmNjZDQxYWQzMTI0NTFiOTQ4YTc0MTNmMGExNDJmZDQwZDQ5MzQ3IiwibG9nc19ibG9vbSI6IjB4MDhmZjFiMjZlMGEwYTVlYzUxMGM5NDhhZWEwYzBmNjMxMWVmMTkzZmVjMWEzMmE1MjMwZGMwNWJjNDdjNGVjMDE0NDcxYjgyYzQ3ODMxMzUwZjVmNTMzODc5MWM0NTg0M2FkMThjMGNjODAzYmVhNTQ1MjA3ZWEyOTBhOTczMTEwZDY3NzAwOTE5MGNjODJkNGQzMzU2ZWUwMDg1MmJhZDIwODkwODY1MTI1MzljNDgwYzcyZmMwNDhjZTUxNDIxNWFiYWM2Y2YwYjAzYWY0MjI0NDEzODA3MTIwYzQ5Y2EzZmM4NWFiMDBjOTk2YzI2OWFjMTE3ZmM2MDVjMmYzYzBiOGE0NDQxMzgyNmE5NDEyNGVkODg5ZTg5NjNhZjI2NTEyYTE0MzFiYmIxZTI1ZjhkMjkzNzRhMDliNDUyYmY4YWIyMjYzZTljY2QyMDc1MTYwMzRjY2RiNDAxMjVkMmE2NDNkODIxMGYyODA0MGYwMDcwNjYzMjRjY2MwMDVjYzJjZWNjNmE2NzhhNGFjYjIwNDE4YzUzZDYyNzEyZTIxY2NjMGI2YTE2MmIwYTE0MTNlNTkxNDI4OTMyMjEwZjY4M2JhMDZjZDlkODg2Mjg4MTA3NTA2YjBjMDliYmM2NGY2OTE2ODliNTJiMTZmNDk0MDllNjE1NDgyOTdjNDEiLCJ0cmFuc2FjdGlvbnNfcm9vdCI6IjB4YTUyOTA4YWFkYWRhNzkwZWFjYjYyNzFlZTZhMTRiMjE1ZTVkZGJmZDFhNTcwZmUzNDk2MWIyYTE4YTliMDg4NyIsInN0YXRlX3Jvb3QiOiIweGE5OGM0YTMzNWYzYzE1ZTQ4NGE3YjY0MmMxZTMyMzNlMGFlM2ExZjFhZWYwZTYxZWRmMTFmYWRhNjU3YjZjMWYiLCJyZWNlaXB0c19yb290IjoiMHg5MGJkYzkwMTY3OTM5Yzg3MjQ4ZDgzYzQ3Nzk0OTJkNWYyNmY0NTlmZWU3ZGM2ZmJhNDAxMmU4NDA3YjliOTk1IiwibWluZXIiOiIweDM4OGM4MThjYThiOTI1MWIzOTMxMzFjMDhhNzM2YTY3Y2NiMTkyOTciLCJkaWZmaWN1bHR5IjowLCJ0b3RhbF9kaWZmaWN1bHR5Ijo1ODc1MDAwMzcxNjU5ODM2MDAwMDAwMCwic2l6ZSI6NTIxMzUsImV4dHJhX2RhdGEiOiIweDYyNjU2MTc2NjU3MjYyNzU2OTZjNjQyZTZmNzI2NyIsImdhc19saW1pdCI6MzAwMDAwMDAsImdhc191c2VkIjoxMjg3Njk1NCwidGltZXN0YW1wIjoxNjg2NjczMTUxLCJ0cmFuc2FjdGlvbl9jb3VudCI6MTg3LCJiYXNlX2ZlZV9wZXJfZ2FzIjozODA2NTQ1NTgwMywid2l0aGRyYXdhbHNfcm9vdCI6IjB4YzYyMjVmYzYwMmFkMDZiNDk5ZmE5OTI0MjNkNjg3MmFlODJkZDM5YTZkZmY1MmQwMWQyZWIyMzQyYmMwMmRiZiIsIndpdGhkcmF3YWxzIjpbXSwia...",
      "messageId": "7917619753580778",
      "publishTime": "2023-06-13T16:22:52.230Z"
    }
  }
]
```

注意这里主消息体是 base64 编码的。用一点 bash 就能确认载荷结构。

```bash
gcloud pubsub subscriptions pull ethereum.blocks --format=json | jq -r '.[].message.data' | base64 -d | jq
```

```json
{
  "type": "block",
  "number": 17472215,
  "hash": "0x91af5d194d1f6450597cfe84895692cba1615487528f9aeea81bb6caecf24049",
  "parent_hash": "0xb40d7aa172f5ff66a4a9c65da48684b51ee2265586bdc6e7dba8d233733aa365",
  "nonce": "0x0000000000000000",
  "sha3_uncles": "0x1dcc4de8dec75d7aab85b567b6ccd41ad312451b948a7413f0a142fd40d49347",
  "logs_bloom": "0x08ff1b26e0a0a5ec510c948aea0c0f6311ef193fec1a32a5230dc05bc47c4ec014471b82c47831350f5f5338791c45843ad18c0cc803bea545207ea290a973110d677009190cc82d4d3356ee00852bad2089086512539c480c72fc048ce514215abac6cf0b03af4224413807120c49ca3fc85ab00c996c269ac117fc605c2f3c0b8a44413826a94124ed889e8963af26512a1431bbb1e25f8d29374a09b452bf8ab2263e9ccd207516034ccdb40125d2a643d8210f28040f007066324ccc005cc2cecc6a678a4acb20418c53d62712e21ccc0b6a162b0a1413e591428932210f683ba06cd9d886288107506b0c09bbc64f691689b52b16f49409e61548297c41",
  "transactions_root": "0xa52908aadada790eacb6271ee6a14b215e5ddbfd1a570fe34961b2a18a9b0887",
  "state_root": "0xa98c4a335f3c15e484a7b642c1e3233e0ae3a1f1aef0e61edf11fada657b6c1f",
  "receipts_root": "0x90bdc90167939c87248d83c4779492d5f26f459fee7dc6fba4012e8407b9b995",
  "miner": "0x388c818ca8b9251b393131c08a736a67ccb19297",
  "difficulty": 0,
  "total_difficulty": 58750003716598360000000,
  "size": 52135,
  "extra_data": "0x6265617665726275696c642e6f7267",
  "gas_limit": 30000000,
  "gas_used": 12876954,
  "timestamp": 1686673151,
  "transaction_count": 187,
  "base_fee_per_gas": 38065455803,
  "withdrawals_root": "0xc6225fc602ad06b499fa992423d6872ae82dd39a6dff52d01d2eb2342bc02dbf",
  "withdrawals": [
  ],
  "item_id": "block_0x91af5d194d1f6450597cfe84895692cba1615487528f9aeea81bb6caecf24049",
  "item_timestamp": "2023-06-13T16:19:11Z"
}
```

另一种方式是通过 Google 控制台创建订阅并确认消息投递，如下图所示。注意我们给订阅使用的是 [pull 策略](https://cloud.google.com/pubsub/docs/pull)（前面命令中的默认值），与 Confluent 的 Pub/Sub connector 兼容。相比 [push 策略](https://cloud.google.com/pubsub/docs/push)，它[效率更高](https://cloud.google.com/pubsub/docs/subscriber#subscription_type_comparison)，在最小化延迟的同时不需要把 Confluent 的 endpoint 暴露到公网。

我们没有改动未确认消息[默认 7 天的保留期](https://cloud.google.com/pubsub/docs/replay-overview)（被 connector 确认的消息会立即移除），但确实修改了确认截止时间，把它设为 60 秒（见下）。

![创建订阅](https://clickhouse.com/uploads/create_subscription_a8ee93bb39.gif)

上面的做法可以按需适配到其他 Ethereum 数据类型，例如 traces。

上面的示例里我们把确认截止时间设为 60 秒。超过这个时间仍未确认的消息会被重新投递。在测试 Pub/Sub connector 时，我们发现默认值 10 秒会导致重复消息投递——connector 来不及在时限内确认消息。提高这个值[与 Confluent 的建议一致](https://docs.confluent.io/kafka-connectors/gcp-pubsub/current/overview.html#too-many-duplicates)。更高的值确实可能延迟失败消息的投递，但在我们的用例里这不太会影响。对于想调这个值的用户：过期确认数量很高通常说明存在重复。这可以在订阅的 Health 面板里看到。如下图所示，在我们的用例里 10 秒的值确实造成了重复。

![过期的确认](https://clickhouse.com/uploads/expired_acks_97a70b1a93.png)

### 创建服务凭据

为了让外部服务能从我们的 Pub/Sub 订阅读取消息，需要创建一个服务账号并授予它所需的 [subscriber 角色](https://cloud.google.com/iam/docs/understanding-roles#pubsub.subscriber)。相关步骤文档在这里，下图也展示了：

![创建服务账号](https://clickhouse.com/uploads/create_service_account_beb282b4c9.gif)

或者，用户也可以使用下面的 `gcloud` 命令：

```bash
# create service account
gcloud iam service-accounts create ethereum --display-name="ethereum"

#assign Pub/Sub Subscriber role
gcloud projects add-iam-policy-binding <project_id> --member="serviceAccount:ethereum@<project_id>.iam.gserviceaccount.com" --role="roles/pubsub.subscriber"
```

订阅的连接信息加上上面的凭据，可以导出为一个单独的 key，用于与我们的 Confluent Cloud Pub/Sub Connector 共享，如下图所示。

![创建服务 key](https://clickhouse.com/uploads/create_service_key_007184117f.gif)

## 在 Confluent Cloud 部署 Pub/Sub Connector

Kafka Connect 的 Google Cloud Pub/Sub Source Connector 用 [pull 策略](https://cloud.google.com/pubsub/docs/pull)从 Pub/Sub topic 读取消息，并把它们写入一个 Kafka topic。消息投递是异步的，也就是说消息在 Pub/Sub 订阅上可用与投递给 connector 这两件事相互独立。这个 connector 提供 [at-least-once](https://docs.confluent.io/kafka-connectors/gcp-pubsub/current/overview.html#at-least-once-delivery) 语义，且[不保证顺序](https://cloud.google.com/pubsub/docs/ordering)。这些特性对我们的用例足够——行可以乱序出现，偶尔的重复也不太会影响后续的数据分析。

在 Confluent Cloud 部署 Pub/Sub Connector 之前，确保你已备好以下信息：

* Pub/Sub 订阅所在的项目 Id
* Pub/Sub 中的原始 topic id —— **crypto_ethereum.blocks**
* 订阅 id —— 上面的情况下是 **ethereum.blocks**
* 上一步导出的服务账号 key

这些可以按目标数据类型适配。下面的示例里我们用这些信息创建一个 Pub/Sub connector 实例，分配给它一个 task，并创建一个 Kafka topic `block_messages`。

![创建 Pub/Sub connector](https://clickhouse.com/uploads/create_pub_sub_connector_13410daa41.gif)

创建之后，我们可以进入目标 `block_messages` topic 抽样查看消息，如下图所示。这个 source connector 产出的消息是 JSON 格式、不带 schema。

![抽样消息](https://clickhouse.com/uploads/sample_messages_fe5f98609d.gif)

在把这份数据发给 ClickHouse 之前，我们需要确保数据格式正确，并且目标表已经存在。

## 准备 ClickHouse

### 创建表

我们为 blocks 表提出的 schema 如下。

```sql
SET flatten_nested=0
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
    `base_fee_per_gas` UInt64,
         `withdrawals_root` String,
         `withdrawals` Nested(index Int64, validator_index Int64, address String, amount String)
)
ENGINE = MergeTree
ORDER BY timestamp
```

其他数据类型的等价 schema 可以在[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/streaming/schemas)找到。

上面的 schema 与我们[早先那篇博客](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)提出的略有不同，`withdrawals_root` 和 `withdrawals` 两列是最近才加入规范的[[1][2]](https://ethereum.org/en/staking/withdrawals)。我们还把设置 `flatten_nested` 设为 `0`，以保留 `withdrawals` 列的 Nested 结构。这让我们可以把这一列作为一个嵌套 JSON 结构插入。

下面展示的是 Kafka topic `block_messages` 上一条消息的样子。

```json
{
  "MessageData": "{\"type\": \"block\", \"number\": 17477635, \"hash\": \"0x6c0e971090f48adfc04303b302e5f14895c104e9a60ec6126b96579194a2c14b\", \"parent_hash\": \"0xdf90825e84c50550be12143d998090883bb92deecbdb5bd84235023f8fcad9c5\", \"nonce\": \"0x0000000000000000\", \"sha3_uncles\": \"0x1dcc4de8dec75d7aab85b567b6ccd41ad312451b948a7413f0a142fd40d49347\", \"logs_bloom\": \"0xc0210585c002844400c000f0a011e324186195244041200041031242148ec051808106400d3030600c384180050003c20a41078488403c3022880000147ea8a348110c0ad50001086800430b83d120e89010000024445881003000848023a010562881021302a60118003c19400c099206904e7008b104301214001042fc007608271140460524a0904e3142174c250174070921a90006686244236043b080468f90b161e00364a20a8b48b15cb205a50c44082cc100040b02812017008c016501800162115c06022539a2401c0ef20020680a00002c201c0010c8920210a0000895a11c0a1844860a00208045810604a0301013015ea86219aa98831e027440\", \"transactions_root\": \"0xefaf112480278167af853214fc55a7fcaff4a879c1e97357be77d95fd114c046\", \"state_root\": \"0x2b5fa13bcecb133578e5e6c328944a551ccb497275ba4263d5b52d9f88bab2e1\", \"receipts_root\": \"0x2ef3cb89ab21d6d861777087ee1791c5a6197d5b6e9f8e0228717b064ad60efe\", \"miner\": \"0xbaf6dc2e647aeb6f510f9e318856a1bcd66c5e19\", \"difficulty\": 0, \"total_difficulty\": 58750003716598352816469, \"size\": 38091, \"extra_data\": \"0x4d616465206f6e20746865206d6f6f6e20627920426c6f636b6e6174697665\", \"gas_limit\": 30000000, \"gas_used\": 6452970, \"timestamp\": 1686739043, \"transaction_count\": 83, \"base_fee_per_gas\": 14420785730, \"withdrawals_root\": \"0x71fbe84200d685e619f28a7f3aedfcacadf5f8bde9be2c20f9d146110f66e558\", \"withdrawals\": [{\"index\": 7083728, \"validator_index\": 649036, \"address\": \"0x07fac54a901409fe10e56c899be3dcf2471ae321\", \"amount\": 13657565}]}",
  "AttributesMap": {
    "item_id": "block_0x6c0e971090f48adfc04303b302e5f14895c104e9a60ec6126b96579194a2c14b",
    "item_timestamp": "2023-06-13T18:44:47Z"
  }
}
```

主体放在 `MessageData` 字段里，是一段转义过的 JSON 字符串。这个格式与上面的 schema 不兼容，需要在插入前做转换。为此我们使用一个物化视图。

### 用物化视图转换消息

ClickHouse 的物化视图可以在插入时转换行。视图在接收整块行的表发生插入时触发，对这块数据执行一次 SELECT，结果发送到目标表。

![物化视图](https://clickhouse.com/uploads/mv_787e99fe4a.png)

这个做法依赖一张兼容 schema 的表来接收插入的消息。这张表 `block_messages` 如下。

```sql
CREATE TABLE ethereum.block_messages
(
    `MessageData` String,
    `AttributesMap` Tuple(item_id String, item_timestamp String)
)
ENGINE = Null
```

如你所见，这张表使用 [Null 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/null)。这确保原始插入的行不会被保留——除了最初的调试之外我们并不需要它们。物化视图仍会在向这张表插入时触发，把转换后的消息转发到我们想要的目标表 `blocks`。

下面这个物化视图 `blocks_mv` 在向表 `block_messages` 插入行时触发。上面视图的 SELECT 查询把这些行转换成表 `ethereum.blocks` 与前面给出的 schema 所期望的格式。目标表通过 `TO` 语法指定。

```sql
CREATE MATERIALIZED VIEW ethereum.blocks_mv TO ethereum.blocks
(
    `number` UInt32,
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
    `size` UInt32,
    `extra_data` String,
    `gas_limit` UInt32,
    `gas_used` UInt32,
    `timestamp` DateTime,
    `transaction_count` UInt16,
    `base_fee_per_gas` UInt64,
    `withdrawals_root` String,
    `withdrawals` Nested(index UInt64, validator_index Int64, address String, amount UInt64)
) AS
SELECT
JSONExtract(MessageData, 'number', 'UInt32') AS number,
JSONExtractString(MessageData, 'hash') AS hash,
JSONExtractString(MessageData, 'parent_hash') AS parent_hash,
JSONExtractString(MessageData, 'nonce') AS nonce,
JSONExtractString(MessageData, 'sha3_uncles') AS sha3_uncles,
JSONExtractString(MessageData, 'logs_bloom') AS logs_bloom,
JSONExtractString(MessageData, 'transactions_root') AS transactions_root,
JSONExtractString(MessageData, 'state_root') AS state_root,
JSONExtractString(MessageData, 'receipts_root') AS receipts_root,
JSONExtractString(MessageData, 'miner') AS miner,
JSONExtract(MessageData, 'difficulty', 'Decimal(38, 0)') AS difficulty,
JSONExtract(MessageData, 'total_difficulty', 'Decimal(38, 0)') AS total_difficulty,
JSONExtract(MessageData, 'size', 'UInt32') AS size,
JSONExtractString(MessageData, 'extra_data') AS extra_data,
JSONExtract(MessageData, 'gas_limit', 'UInt32') AS gas_limit,
JSONExtract(MessageData, 'gas_used', 'UInt32') AS gas_used,
JSONExtract(MessageData, 'timestamp', 'UInt64') AS timestamp,
JSONExtract(MessageData, 'transaction_count', 'UInt16') AS transaction_count,
JSONExtract(MessageData, 'base_fee_per_gas', 'UInt64') AS base_fee_per_gas,
JSONExtract(MessageData, 'withdrawals_root', 'String') AS withdrawals_root,
JSONExtract(MessageData, 'withdrawals', 'Nested(index UInt64, validator_index Int64, address String, amount UInt64)') AS withdrawals
FROM ethereum.block_messages
SETTINGS allow_simdjson = 0
```

这里我们依靠 `JSONExtract` 系列函数从 JSON 字符串列 `MessageData` 中提取字段。我们选用合适的变体来确保值被正确转换，例如 `JSONExtract(MessageData, 'difficulty', 'Decimal(38, 0)') AS difficulty` 从 `MessageData` 列中以 `Decimal(38, 0)` 提取字段 `difficulty`，并把结果别名设为 `difficulty`。这个 SELECT 的结果与我们前面那张表的 schema 兼容。

> 上面的写法里我们用了设置 `allow_simdjson=0`。这是必要的，因为默认的 [simdjson](https://github.com/simdjson/simdjson) JSON 解析实现无法解析大于 UInt64 的整数。把这个值设为 0 会启用 [RapidJSON](https://rapidjson.org/) 解析，虽然性能不如前者，但对我们的需求已经足够。另一种选择 [visitParam](https://clickhouse.com/docs/en/sql-reference/functions/json-functions#visitparamhasparams-name) 系列函数需要更复杂的表达式，而且对我们的 JSON 字符串中出现的空格更不宽容。

为了测试这个流程，我们可以用 `JSONEachRow` 格式向表 `block_messages` 插入一条消息，并确认它被目标表 `blocks` 收到。下面的例子里，文件 `eth.json` 包含我们[前面那条 Kafka 消息的 ndJSON 格式](https://pastila.nl/?02bae86a/561e37de66479bbd5cde5e558379a15b)。

```bash
clickhouse-client --query "INSERT INTO ethereum.block_messages FORMAT JSONEachRow" < eth.json
```

```sql
SELECT *
FROM ethereum.block
FORMAT Vertical

Row 1:
──────
number:            17477635
hash:              0x6c0e971090f48adfc04303b302e5f14895c104e9a60ec6126b96579194a2c14b
parent_hash:       0xdf90825e84c50550be12143d998090883bb92deecbdb5bd84235023f8fcad9c5
nonce:             0x0000000000000000
sha3_uncles:       0x1dcc4de8dec75d7aab85b567b6ccd41ad312451b948a7413f0a142fd40d49347
logs_bloom:        0xc0210585c002844400c000f0a011e324186195244041200041031242148ec051808106400d3030600c384180050003c20a41078488403c3022880000147ea8a348110c0ad50001086800430b83d120e89010000024445881003000848023a010562881021302a60118003c19400c099206904e7008b104301214001042fc007608271140460524a0904e3142174c250174070921a90006686244236043b080468f90b161e00364a20a8b48b15cb205a50c44082cc100040b02812017008c016501800162115c06022539a2401c0ef20020680a00002c201c0010c8920210a0000895a11c0a1844860a00208045810604a0301013015ea86219aa98831e027440
transactions_root: 0xefaf112480278167af853214fc55a7fcaff4a879c1e97357be77d95fd114c046
state_root:        0x2b5fa13bcecb133578e5e6c328944a551ccb497275ba4263d5b52d9f88bab2e1
receipts_root:     0x2ef3cb89ab21d6d861777087ee1791c5a6197d5b6e9f8e0228717b064ad60efe
miner:             0xbaf6dc2e647aeb6f510f9e318856a1bcd66c5e19
difficulty:        0
total_difficulty:  58750003716598355985296
size:              38091
extra_data:        0x4d616465206f6e20746865206d6f6f6e20627920426c6f636b6e6174697665
gas_limit:         30000000
gas_used:          6452970
timestamp:         2023-06-14 10:37:23
transaction_count: 83
base_fee_per_gas:  14420785730
withdrawals_root:  0x71fbe84200d685e619f28a7f3aedfcacadf5f8bde9be2c20f9d146110f66e558
withdrawals:       [(7083728,649036,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13657565),(7083729,649037,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13749238),(7083730,649038,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13636849),(7083731,649039,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13700532),(7083732,649040,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13647987),(7083733,649041,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13712208),(7083734,649042,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13748808),(7083735,649043,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13720541),(7083736,649044,'0x07fac54a901409fe10e56c899be3dcf2471ae321',49166908),(7083737,649045,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13747911),(7083738,649046,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13701501),(7083739,649047,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13695932),(7083740,649048,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13708868),(7083741,649049,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13676192),(7083742,649050,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13594476),(7083743,649051,'0x07fac54a901409fe10e56c899be3dcf2471ae321',13716126)]

1 row in set. Elapsed: 0.025 sec.
```

其他数据类型的等价物化视图可以在[这里](https://github.com/ClickHouse/examples/tree/main/ethereum/schemas/streaming)找到。

## 在 Confluent Cloud 部署 ClickHouse Connector

消息已经发到 Kafka topic，ClickHouse 也已配置好接收并转换插入，接下来就可以部署 ClickHouse connector 了。Confluent 的 [Cloud Custom Connector](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/overview.html) 产品要求以 zip 格式上传 connector 包。最新的发行包可以从[这里](https://github.com/ClickHouse/clickhouse-kafka-connect/releases)下载。

下面我们演示这个过程并指出重要的设置。完整步骤见 [Confluent 文档](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/custom-connector-qs.html#uploading-and-launching-the-connector)。

![上传 connector](https://clickhouse.com/uploads/upload_connector_c6b67d267b.gif)

- `Connector Class` —— `com.clickhouse.kafka.connect.ClickHouseSinkConnector`
- `Connector type` —— Sink
- `Sensitive properties` —— `password`。这会确保 ClickHouse 密码在配置界面和日志中被打码。

上传之后就可以创建 connector 实例。下面我们演示这个过程，并给出这个具体任务所用的 JSON 配置。

![创建 ClickHouse connector](https://clickhouse.com/uploads/create_clickhouse_connector_76a768a94a.gif)

```json
{
  "database": "ethereum",
  "exactlyOnce": "false",
  "hostname": "<hostname>",
  "key.converter": "org.apache.kafka.connect.storage.StringConverter",
  "password": "<password>",
  "port": "8443",
  "schemas.enable": "false",
  "security.protocol": "SSL",
  "ssl": "true",
  "topics": "block_messages",
  "username": "default",
  "value.converter": "org.apache.kafka.connect.json.JsonConverter",
  "value.converter.schemas.enable": "false"
}
```

截至本文写作时，connector 要求 topic 与目标表同名。因此在前面的例子里，我们的接收表被建成了 `block_messages`——按数据类型适配这一点。上面的例子里我们指定 `ethereum` 数据库以与之前的配置保持一致，并关闭了 exactly-once 语义。虽然它受支持，但会带来[额外开销](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md)，而在我们的场景里没有必要——毕竟 Pub/Sub connector 最多只提供 at-least-once 投递。最后注意主载荷使用了 JSON converter。完整的配置项列表见[这里](https://clickhouse.com/docs/en/integrations/kafka#clickhouse-kafka-connect-sink)。

## 测试

Ethereum 区块链大约每分钟产生 4 到 5 个新区块，每个区块一行。把上面的流程跑几分钟后，用户应当能确认数据在流动：

```sql
SELECT
    count(),
    toStartOfMinute(timestamp) AS min
FROM ethereum.blocks_test
GROUP BY min
ORDER BY min DESC
LIMIT 10

┌─count()─┬─────────────────min─┐
│       2 │ 2023-06-14 16:45:00 │
│       2 │ 2023-06-14 16:44:00 │
│       2 │ 2023-06-14 16:40:00 │
│       4 │ 2023-06-14 16:39:00 │
│       4 │ 2023-06-14 16:38:00 │
│       5 │ 2023-06-14 16:37:00 │
│       5 │ 2023-06-14 16:36:00 │
│       5 │ 2023-06-14 16:35:00 │
│       5 │ 2023-06-14 16:34:00 │
│       3 │ 2023-06-14 16:33:00 │
└─────────┴─────────────────────┘

10 rows in set. Elapsed: 0.029 sec.
```

虽然这些量很小，但同样的部署架构在维护我们公开 [sql.clickhouse.com](https://crypto.clickhouse.com?query=U0hPVyBUYWJsZXMgZnJvbSBldGhlcmV1bQ&) 环境里的 trace、contract 和 transaction 数据集。举例来说，我们推荐参考早先的[博客文章](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)和[文档化的示例](https://github.com/ClickHouse/examples/tree/main/ethereum)来找查询灵感。

## 提示与技巧

* Connector 利用 Kafka Connect 的[基于 task](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/overview.html) 模型来扩展吞吐。每个 task 是单线程的，从一个或多个 partition 消费消息。两个 task 不能从同一个 partition 消费。为了最优吞吐，用户应把 task 数配置成与 partition 数相同。超过 partition 数不会带来额外收益，只会产生空闲 task。在这个场景里要进一步提升吞吐，需要在源 topic 上增加 partition 数。我们最大的 traces topic 需要 3 个 partition。
* 如果用 custom connector 产品在 Confluent Cloud 部署 connector，截至本文写作时，控制投递给每个 task 的批次大小的设置无法由用户修改。这些设置属于 Kafka Connect 框架而非 connector 本身。默认情况下，每个 connector task 从框架收到最多 500 行的批次。connector 内部在向 ClickHouse 插入之前不做任何攒批。这意味着插入 ClickHouse 的批次可能比[推荐大小](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts)小得多。更重要的是，这个默认值可能导致插入频率高于每秒 1 次。当为提升吞吐而增加 task 数时，上述情况可能引发「[too many parts](https://clickhouse.com/docs/knowledgebase/exception-too-many-parts)」之类的问题。

    为解决这个问题，用户应当在 ClickHouse 中启用 [Asynchronous Inserts](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts)。这会让 ClickHouse 在插入底层表之前用基于磁盘的缓冲区攒批。这样能确保插入较大的数据块，避免「too many parts」之类的问题。不过这种做法目前与 connector 的 exactly-once 语义不兼容——后者[依赖普通插入的去重特性](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md)（即相同数据的插入会在一个时间窗口内被去重）。虽然较新版本的 ClickHouse 支持异步插入的去重，但该特性是实验性的，尚未与 connector 的 exactly-once 模式一起测试过。

    > 我们正在与 Confluent 合作，把相关的 Kafka Connect 设置暴露出来，以便投递更大的批次。

* 截至本文写作时，Confluent 的 custom connector 界面只提供概要日志。这些日志往往不足以诊断问题。幸运的是，所有 connector 都会创建一个包含日志的 topic。这个 topic 里的日志消息可以下载并检查，用于调试。我们计划[确保在概要日志中呈现相关调试信息](https://github.com/ClickHouse/clickhouse-kafka-connect/issues/121)，把诊断问题所需的功夫降到最低，以此改善这项体验。

> 💡 **译注**：这里两个约束其实是同一个物理事实的两面。Kafka Connect 的批次大小由框架而非 connector 决定（默认 500 行），而 ClickHouse 的写入代价主要取决于**每次 INSERT 生成的 part 数**而不是行数——每秒若产生好几个小 part，后台合并跟不上，就会撞上 "too many parts"。所以要么让框架给更大的批次，要么让 ClickHouse 自己在服务端攒批（Asynchronous Inserts）。但服务端攒批会绕过「相同 INSERT 幂等去重」这条 exactly-once 的根基，因此这两个优化在当前版本里互斥：吞吐优先就关 exactly-once，去重优先就接受小批次。选哪个取决于上游是否已经保证至少一次且能容忍重复——本例中 Pub/Sub connector 只保证 at-least-once，所以关掉 exactly-once 是合理选择。

## 结论

本文探索了如何用 Confluent Cloud 新的 Custom Connector 产品构建一条零代码的 Kafka 管道，把数据从 Google Pub/Sub 搬到 ClickHouse Cloud。作为示例数据集，我们用了 Google 提供的 Ethereum 区块链事件，以及那条用于近实时维护 sql.clickhouse.com 公开数据集的管道。

clickhouse-kafka-connect sink 目前正在积极开发中，这得益于用户在[仓库](https://github.com/ClickHouse/clickhouse-kafka-connect/issues)或我们的[社区 Slack](https://clickhouse.com/slack) 中给出的宝贵反馈。我们的计划是在接下来几个月里继续提升这个 connector 的生产可用度，目标是今年 Q3 发布 GA 版本。如果你想加入这项工作，欢迎随时联系我们！和 ClickHouse 一贯的做法一样，任何贡献都受欢迎！

## 总结

- **整条管道零代码。** Pub/Sub Source Connector 与 ClickHouse Sink Connector 都以托管 connector 形式部署在 Confluent Cloud，客户端只负责提供凭据与配置。
- **解析在库内完成。** `block_messages` 用 `Null` 引擎接收原始 JSON 字符串，物化视图在插入时用 `JSONExtract` 解析并写入目标表，原始行不落盘。
- **两个必须调对的参数。** ack deadline 从默认 10 秒提到 60 秒（否则重复投递），`allow_simdjson=0`（否则大于 UInt64 的整数解析失败）；这两个都是不看文档就会踩到的坑。
- **exactly-once 要看上游语义。** 上游 Pub/Sub connector 只保证 at-least-once，因此本例关掉 exactly-once 以省掉开销；反过来，一旦启用 Asynchronous Inserts 做服务端攒批，去重基础就没了。
- **吞吐靠 partition 数封顶。** task 数等于 partition 数即为上限，本例最大的 traces topic 只需要 3 个 partition，单 worker 就够。
- **成本可忽略。** Google Cloud 侧每月不到 $1，Confluent 侧每天约 $6，适合做演示与公开环境。
