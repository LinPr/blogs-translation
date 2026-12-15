# Goldsky：ClickHouse 与 Redpanda 的黄金标准架构

> 原文标题：Goldsky - A Gold Standard Architecture with ClickHouse and Redpanda
> 原文链接：https://clickhouse.com/blog/clickhouse-redpanda-architecture-with-goldsky
> 发布日期：2023-12-19

---

## 核心要点

- Goldsky 的多租户链路是 **Redpanda → Apache Flink → ClickHouse** 三段式：索引器把链上区块、交易、trace、日志写入 Redpanda，Flink 用 FlinkSQL 做租户自定义转换，再把结果投递给 ClickHouse。
- Redpanda 被选中的核心理由是**分层存储**：数据以低成本常驻对象存储，同时仍能以 **GiB/s** 下发给下游，避免传统 Kafka 共享无盘架构中为峰值买单。
- Flink 在保持 **50 万事件/秒**写入速率的同时提供跨流 Join、TopN 计数与 `MATCH_RECOGNIZE` 模式识别。
- ClickHouse 侧的主力表引擎是 `ReplacingMergeTree`，通过模拟 `PREWHERE`、按分区裁剪、限制 `FINAL` 线程数来把更新与重复事件的开销压下去。
- 回填场景用**自定义 hybrid source** 同时读 ClickHouse（历史全量）与 Redpanda（增量），用户的聚合逻辑无需感知数据来自哪一侧。
- 公开数据集落在 `sql.clickhouse.com` 的 `base` 库：`base_raw_traces` 约 **12.5 亿行 / 未压缩 816.71 GiB**，`base_decoded_traces` 未压缩已超 **1 TiB**，压缩比最高 **21.28**。

## 导读

这篇文章是一次客户访谈的产物：ClickHouse 团队在与 Goldsky 交流时发现了一套值得公开的部署模式，于是把 Redpanda、Apache Flink、ClickHouse 三者如何拼接讲了一遍。它回答的问题是：当同一条 TiB 级区块链数据集要按不同租户的规则裁剪、转换，并投递到可能上万个 ClickHouse 实例时，管线该怎么设计。读完之后你能拿到三段式链路的取舍理由（为什么是 Redpanda 的分层存储、为什么是 FlinkSQL、为什么 ClickHouse 承担分析），以及把区块链数据直接跑起来的公开数据集入口。

---

## 引言

作为一家根植于开源的公司，我们发现用户往往是最先识别并开发出新技术架构模式或应用的人。我们也许是 ClickHouse 的专家，但几乎不可能把每一种可能的集成技术都试一遍，也不可能拿覆盖所有用例的数据集做实验。因此每次做客户访谈，我们总是很期待听到新兴的部署模式，尤其是与其他流行开源项目的组合。在与客户 Goldsky 交流、听到这样一套模式之后，我们决定分享他们用 Redpanda、Apache Flink 和 ClickHouse 搭出的部署架构。我们认为它对那些需要把数据集的转换后子集交付给多个终端客户的用户来说，具有相当广泛的适用性。

**为了展示这套架构的能力，Goldsky 慷慨地在一个公开可访问的 ClickHouse 实例上共享了被广泛使用的区块链 Base 的数据。这样一来，有兴趣用区块链数据开发功能、产品或平台的用户，可以借助这份免费且持续更新的数据源轻松做出一个概念验证（PoC），这要感谢 Goldsky 平台。我们消除了对接入管线、基础设施搭建的顾虑，也消除了直接通过 BigQuery 使用这些数据所带来的成本顾虑，希望这个概念验证能成为一份有价值的示例，说明用 ClickHouse 与 Goldsky 做区块链分析时能达到的效率。**

## Goldsky 是谁

Goldsky 提供「加密数据即服务」，把来自 15 条以上最流行区块链的数据投递到客户自己的数据存储中。这包括区块链索引、subgraph 以及数据流式管线。通过让开发者能够创建简单的 API，这些数据可以暴露在强大的 dApp（去中心化应用）中，而开发者不必操心所需的基础设施、数据管理以及提取有用信息所需的逻辑。传统做法通常涉及远程过程调用（RPC）提供方与 API，既复杂又难以建模。

通过提供「数据管线即服务」，Goldsky 允许用客户专属逻辑对区块链数据做过滤与转换，从而只把某条链的一个特定子集投递到智能 API 端点。用户通常会在 Goldsky 投递的数据之上暴露 API 端点，但当需要更复杂的查询时，ClickHouse 越来越多的被视为首选的 analytics 数据库。这种情况下，Goldsky 需要把一份区块链数据集投递到一个专用的 ClickHouse（往往是 Cloud）集群。这份数据集通常只是某条链的一个子集，例如与某个地址相关的全部区块，或某个钱包的余额。除了过滤、或只从某个时间点开始推流之外，用户还需要在写入 ClickHouse 之前做预聚合的能力。

这些处理能力都内建在 Goldsky 服务里，但从数据工程的角度看，这带来了一个挑战——如何高效地把同一份 TiB 级数据集流式投递给可能上万个 ClickHouse 实例，同时提供只针对子集的、与客户无关的处理逻辑。

## 架构

![gold_sky_architecture.png](https://clickhouse.com/uploads/gold_sky_architecture_8455529196.png)

Goldsky 的架构由 Redpanda、Apache Flink 和 ClickHouse 组成。数据由可以直接抽取区块、交易、trace、日志等结构的索引器推入 Redpanda。每条区块链在 Redpanda 上表现为多个 topic（每种数据类型一个），Apache Flink 从这些 topic 消费并转换事件。用户写 FlinkSQL 来转换特定数据集，还可以从 topic 上的指定位置开始，从而对数据做时间上的限定。转换在流中完成，之后数据才被投递到 ClickHouse 做分析。这套多租户架构让 Goldsky 能高效处理并把任意加密数据集投递给可能上千个 ClickHouse 集群。所有这些都通过一个简单接口或 API 暴露，隐藏了复杂性，让用户只需用 SQL 自然地写转换逻辑。

> 读者可能会注意到上图中的 subgraph 模块。Subgraph 是一种单线程的索引方式，允许用户用 TypeScript 写 WebAssembly 逻辑，顺序地处理区块链。它通过读写状态来支持自定义聚合，作为起步范式可能更容易。它还允许在索引过程中发起额外的 HTTP 调用，从以太坊网络拉取合约状态。这些 subgraph 反过来可以用于暴露 API，或写入 ClickHouse 做分析。更多细节见[这里](https://docs.goldsky.com/mirror/sources/subgraphs)。

{{< figure src="/images/posts/clickhouse/blog-0306-clickhouse-redpanda-architecture-with-goldsky/01-flow.svg" caption="Goldsky 的三段式链路：索引器按链与数据类型写入 Redpanda topic，Flink 在流中执行租户自定义转换，结果再投递给 ClickHouse 分析集群。" >}}

下面我们逐一探讨这些技术选型。

### Redpanda 作为后备存储

Goldsky 投入了大量精力，确保所有流行区块链都被转换成一种能被 ClickHouse 等其他服务轻松消费的格式。schema 驱动的 Avro 格式是他们当前首选的格式。一条链的数据被转换之后，还有几个主要挑战：

* 高效存储转换后的数据，供客户后续消费，且此处的保留期是无限的
* 让数据保持最新，使用户能访问到最新的交易与区块
* 确保数据能以最小的端到端延迟投递到任意数量的目的地，包括 ClickHouse

由于所有区块链数据本质上都是时序、有序且不可变的，加上此前已有 Kafka 的经验，Goldsky 团队把 Redpanda 选为首选的 Kafka 实现。这个选择背后的主要动机是它的[分层存储架构](https://docs.redpanda.com/current/manage/tiered-storage/)。它让数据能以低成本常驻对象存储，同时仍以下游所需的速度（GiB/s 级）投递数据，而不必像传统 Kafka 共享无盘架构那样为并不需要的硬件付费。再加上经近期 [Jepsen 测试](https://redpanda.com/blog/redpanda-official-jepsen-report-and-analysis)验证的高持久性，这个特性恰好贴合 Goldsky 的典型访问模式：较新的区块最受关注，数据需要按顺序流式读取。

> 💡 **译注**：这里的关键在于「无限保留」与「按顺序回放」这对需求的组合。传统 Kafka 把分区副本放在本地盘上，要保留历史就得为每一份副本都配上容量，成本随保留期线性上涨；分层存储把冷段搬到对象存储，本地只留热段，于是「存得久」和「读得快」可以分开定价。区块链数据只追加、不改写、按时间顺序消费，正好是分层存储最擅长的访问模式——热段服务最新区块，冷段只在回填时才被顺序扫过。

关于 Goldsky 选择 Redpanda 的更多细节，推荐阅读博客[《How Goldsky democratizes streaming data for Web3 developers with Redpanda》](https://redpanda.com/blog/democratize-streaming-data-web3-goldsky-redpanda)。

### Apache Flink 负责处理

为了满足用户过滤与转换数据的需求，Goldsky 使用 Apache Flink®，把 FlinkSQL 暴露给用户。虽然写后转换（post transformation）可以很简单，例如把数据过滤到某个合约，但 Flink 在需要时提供更复杂的流处理能力，如流内 Join、TopN 计数甚至[模式识别](https://nightlies.apache.org/flink/flink-docs-release-1.17/docs/dev/table/sql/queries/match_recognize/)。这些能力是在保持对 ClickHouse 高写入性能的前提下提供的，写入速率可达 50 万事件/秒。

关于 Goldsky 选择 Flink 的更多细节，推荐阅读博客[《Using Changelogs and Streams to Solve Blockchain Data Challenges》](https://goldsky.com/blog/changelogs-streams-blockchain-data)，尤其是其中关于如何高效处理区块链重组（reorg）的部分。

### ClickHouse 负责分析

ClickHouse 并不是用户要求投递事件的唯一数据库，但当需要在大型数据集上做查询分析时，它就是主要选择。ClickHouse 在加密分析领域的应用广为人知，用户利用它无可匹敌的查询性能、成本效率以及增强的 SQL 来处理常常达到 TiB 量级的数据集。用 SQL 查询区块链数据很直观，也已被 [dune](https://dune.com/docs/data-tables/raw/solana/blocks/) 这类服务普及开来。

### ClickHouse 负责回填

最近，Goldsky 开始探索用 ClickHouse 做数据回填。这通常是需要完整或过滤后数据集的客户提出的需求。在这些情况下，ClickHouse 可以用来高效地识别出子集，并重定向到 Goldsky 的管线，后续更新则由 Redpanda 承担。这是通过一个自定义 hybrid source 实现的，它能同时从两个来源消费数据：回填走 ClickHouse，增量走 Redpanda。管线中定义的任何聚合都能同时作用于 ClickHouse 与 Redpanda 两侧，而用户无需知道数据来自哪里。

{{< figure src="/images/posts/clickhouse/blog-0306-clickhouse-redpanda-architecture-with-goldsky/02-backfill.svg" caption="回填与增量混合读取：hybrid source 把 ClickHouse 的全量历史与 Redpanda 的实时增量拼成一条输入流，聚合逻辑对两路一视同仁。" >}}

## 挑战与经验

Goldsky 在 ClickHouse 上最主要的挑战是使用 [ReplacingMergeTree](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1) 引擎类型，并学会如何最优地使用它。这个引擎选择保证了更新（或重复事件）能被高效处理。为了优化，Goldsky 特别利用了：

* 为 ReplacingMergeTree [模拟 `PREWHERE` 条件](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#final-performance)的能力
* 利用分区做[高效查询](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#exploiting-partitions)
* 近期加入的[控制线程数](https://clickhouse.com/docs/en/operations/settings/settings#max-final-threads)能力，用于 `FINAL` 算子

此外，Goldsky 允许用户自定义 `ORDER BY` 键，使其与自己的访问模式对齐，通常是区块时间戳或某个地址。未来他们希望能利用 [ReplacingMergeTree 引擎的 projection 支持](https://github.com/ClickHouse/ClickHouse/issues/33678)。

> 💡 **译注**：ReplacingMergeTree 只在后台合并时才去重，查询时若不加 `FINAL` 就可能看到同一个 key 的多份版本。而 `FINAL` 的开销主要来自要在线做合并，所以这里的三个优化其实指向同一件事：把「必须比较的行」压到最少。模拟 `PREWHERE` 让过滤条件尽早生效、分区裁剪让扫描范围变小、限制 `FINAL` 线程数则避免一次查询把整机的并行度吃满——代价是单查询变慢，但多租户下整体更稳。

### 一个示例数据集

在 ClickHouse，我们一直在寻找可以放到公开实例上的大数据集。为了测试 Goldsky 的服务，我们对 Goldsky 愿意把一条区块链送到我们某个公开实例上感到兴奋。我们需要一条被广泛采用、交易量可观的链，最终选定了 Base。

Base 区块链是基于 Ethereum L2 的去中心化账本。它采用一种名为「Proof of Participation」的独特共识机制，融合了 PoS 与 PoW 的要素，在保持稳健安全性的同时实现高效的交易处理与共识。这条链还引入智能合约与去中心化应用（DApp）等特性以覆盖广泛用例，使其成为区块链应用与服务的一个通用平台。由 Coinbase 推动，这条链采用度很高，截至本文写作时已有接近 7200 万笔交易。

用户可以在 [sql.clickhouse.com](https://sql.clickhouse.com) 访问这份实时更新的数据集。我们提供 blocks、logs、transactions 和 traces 表，规模从不到 1000 万行、几个 GiB，到超过 10 亿行、未压缩接近 1 TiB。

```sql
SELECT
    table,
    formatReadableQuantity(sum(rows)) AS total_rows,
    round(sum(rows) / 42) AS events_per_day,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.parts
WHERE (database = 'base') AND active
GROUP BY table
ORDER BY sum(rows) ASC

┌─table───────────────┬─total_rows─────┬─events_per_day─┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ base_blocks         │ 7.46 million   │         177546 │ 2.11 GiB        │ 7.60 GiB          │  3.61 │
│ base_transactions   │ 72.89 million  │        1735559 │ 7.02 GiB        │ 56.19 GiB         │     8 │
│ base_decoded_logs   │ 405.76 million │        9660852 │ 22.03 GiB       │ 336.46 GiB        │ 15.27 │
│ base_raw_logs       │ 408.87 million │        9734901 │ 13.53 GiB       │ 216.64 GiB        │ 16.01 │
│ base_decoded_traces │ 1.14 billion   │       27151103 │ 51.70 GiB       │ 1.04 TiB          │ 20.64 │
│ base_raw_traces     │ 1.25 billion   │       29687205 │ 38.38 GiB       │ 816.71 GiB        │ 21.28 │
└─────────────────────┴────────────────┴────────────────┴─────────────────┴───────────────────┴───────┘

6 rows in set. Elapsed: 0.008 sec.
```

用户可以在集群上执行分析查询并得到实时响应。例如统计 6 月以来每天的交易数。

```sql
SELECT
    toStartOfDay(block_timestamp) AS day,
    COUNT(*) AS txns,
    ROUND(AVG(txns) OVER (ORDER BY day ASC ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)) AS `7d avg`
FROM base_transactions
WHERE day > '2023-07-12'
GROUP BY 1
ORDER BY 1 DESC

┌─────────────────day─┬────txns─┬──7d avg─┐
│ 2023-12-04 00:00:00 │  165727 │  252691 │
│ 2023-12-03 00:00:00 │  283293 │  270246 │
│ 2023-12-02 00:00:00 │  302197 │  275016 │
│ 2023-12-01 00:00:00 │  236117 │  277115 │
│ 2023-11-30 00:00:00 │  263169 │  286202 │
│ 2023-11-29 00:00:00 │  265525 │  290758 │

...

│ 2023-07-17 00:00:00 │   59162 │   62133 │
│ 2023-07-16 00:00:00 │   67629 │   62876 │
│ 2023-07-15 00:00:00 │   77912 │   61291 │
│ 2023-07-14 00:00:00 │   61859 │   52981 │
│ 2023-07-13 00:00:00 │   44103 │   44103 │
└─────────────────────┴─────────┴─────────┘

145 rows in set. Elapsed: 0.070 sec. Processed 72.90 million rows, 291.58 MB (1.04 billion rows/s., 4.15 GB/s.)
```

我们推荐用户在[这里](https://dune.com/watermeloncrypto/base)浏览 Dune 看板，寻找查询灵感。Dune 并不提供实时查询能力（上面的查询 0.070 秒就返回了），但它的查询可以很容易地翻译成 ClickHouse 语法，并在上述服务上执行。

## 结论

本文介绍了 Goldsky 的架构，探讨了他们为什么在多租户 ClickHouse 部署中选择 Redpanda、Apache Flink 和 ClickHouse。流式概念天然贴合区块链数据以及 Top-N、撤回（retraction）、限定时间的 Join 等问题，而 ClickHouse 可以通过在子集或整条链上提供实时查询能力，进一步增强这套架构。这些技术自然而然地相互补充，让 Goldsky 能提供一流的区块链分析服务。作为这项服务的证明，也为了回馈社区，我们借助 Goldsky [在 Base 区块链上免费提供分析能力](https://sql.clickhouse.com)。请期待我们把更多区块链免费开放出来！

## 总结

- 这套架构的价值不在单个组件，而在三段职责切分：Redpanda 负责「无限保留 + 可回放」，Flink 负责「按租户规则裁剪与转换」，ClickHouse 负责「实时分析与回填」。
- Redpanda 的分层存储是选型的决定性因素——它把保留成本转移到对象存储，换来了「保留期无限」与「GiB/s 下发」兼得，这在传统 Kafka 共享无盘架构里要付双份硬件成本。
- 多租户的关键抽象是「用户只写 FlinkSQL」：从 topic 位点限定时间范围、过滤、预聚合都在流里完成，ClickHouse 只收到已经裁剪好的子集。
- 回填不要另建一条管线：用 hybrid source 把 ClickHouse 的历史与 Redpanda 的增量拼成一路输入，聚合逻辑就能对两路复用。
- 用 `ReplacingMergeTree` 时，性能主要花在 `FINAL` 上。模拟 `PREWHERE`、按分区裁剪、限制 `FINAL` 线程数这三招的目标都是减少必须比较的行数。
- 数据集本身可以直接试用：`sql.clickhouse.com` 上的 `base` 库实时更新，从不到 1000 万行的 blocks 到 12.5 亿行的 raw traces 都有，适合直接做 PoC。
