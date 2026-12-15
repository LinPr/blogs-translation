# 面向 Amazon Kinesis 的 ClickPipes

> 原文标题：ClickPipes for Amazon Kinesis
> 原文链接：https://clickhouse.com/blog/clickpipes-amazon-kinesis
> 发布日期：2024-05-09
> 原文作者：Ryadh Dahimene

---

## 核心要点

- **ClickPipes 的 Amazon Kinesis 连接器进入 beta**，可以把 Kinesis Data Streams 的数据直接灌进 ClickHouse Cloud，这是社区呼声最高的集成之一。
- Kinesis 连接器**复用了 ClickPipes 现有的 Kafka 流式摄取基础设施**，只在两处不同：checkpoint 由消费端负责、并发按 shard 划分。
- 读取进度（**SequenceNumbers**）**写进客户自己的 ClickHouse 实例**，借助 ClickHouse 的 key-value 存储 [KeeperMap](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map)，因此进度不依赖 ClickPipes 服务内部状态。
- shard 有固定吞吐与硬上限，Kinesis 靠**增删 shard** 来伸缩；ClickPipes 会持续核对 shard 数量，并对每个 shard 分别读取。
- 与 S3 / GCS 的批量加载连接器配合，AWS 用户可以在**几乎不增加架构占地**的前提下同时覆盖历史批数据与近实时流数据，这正是 Kappa 架构想要的形状。
- 路线图上的下一批：PostgreSQL CDC、对象存储连接器的 continuous 模式、Kafka offset 控制、ClickPipes 复制、公开 API、以及更好的可观测性与告警。

## 导读

这篇是 ClickHouse 2024 年 5 月 launch week 的第一篇，宣布 ClickPipes 支持 Amazon Kinesis。它回答的问题很具体：已经用 Kinesis 承接事件流的团队，能不能不自己写消费者、不维护中间层，就把数据送进 ClickHouse。答案是能，而且实现路径值得一读——Kinesis 没有 Kafka 那样的消费组与 offset 服务端语义，所以 ClickPipes 把 checkpoint 挪到了消费侧，用 ClickHouse 自己的 KeeperMap 存 SequenceNumbers，再按 shard 并发读并跟随 shard 伸缩。读完你会理解这个连接器为什么能复用 Kafka 的那套管道，以及「checkpoint 放在哪」为什么会决定一条流式链路的可靠性上限。

---

欢迎来到 [launch week](https://clickhouse.com/launch-week/may-2024)！本周我们每天都会公布一项 ClickHouse Cloud 的新功能。那就开始吧。

首先，我们很高兴宣布 ClickPipes 的 Amazon Kinesis 连接器进入 beta。
作为我们被要求最多的集成之一，它提供了一种省心的方式，把 Kinesis Data Streams 的数据摄取进 ClickHouse Cloud 服务。

![select-data-source.png](https://clickhouse.com/uploads/select_data_source_fa04ed344a.png)

我们还做了一个短视频展示这一切如何运作，可以在下面观看。

<iframe width="768" height="432" src="https://www.youtube.com/embed/IVmf5dO8EAI?si=8P0Kdig53VU-VYZ-" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 对「流」的需求

Amazon Web Services（AWS）云生态提供了强大的积木，用来搭建复杂的数据架构与管道。数据可以以各种形态出现、来自不同介质——从对象存储到数据库再到流式系统。在 ClickHouse，ClickPipes 代表了我们「到用户所在之处去见他们」的承诺。通过提供托管的数据摄取能力，我们把用户解放出来，去专注分析用例，而不是去构建和维护复杂的数据管道。

例如，我们最近发布了针对 Amazon S3 的批量数据加载连接器，让用户可以可靠地加载大批量数据和历史上传。今天，随着面向 ClickPipes 的 Amazon Kinesis 连接器到来，AWS 用户可以补齐最后一块拼图：近实时的数据流能力，从而解锁基于事件的用例与管道，同时把架构占地保持在最小。

![kinesis.gif](https://clickhouse.com/uploads/kinesis_dd7e924579.gif)

## Lambda、Kappa 架构？少一点希腊字母，多一点洞察

Lambda 架构把批处理与流处理结合起来，以同时服务历史数据和实时数据；Kappa 架构则简化这一点，只依赖流处理，去掉批处理层（[来源](https://www.kai-waehner.de/blog/2021/09/23/real-time-kappa-architecture-mainstream-replacing-batch-lambda/)）。无论处理流式还是批量数据，在 ClickHouse Cloud 里这套架构都被大幅简化：ClickPipes 把数据无缝摄取进一个高效的存储引擎，而该引擎具备丰富的查询执行能力。把你的静态 bucket 或实时流当作数据源，ClickPipes 会自动让它们保持同步，于是你可以专注于从数据中提炼洞察。这是迈向[实时数据仓库](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)用例的又一步——在仓库层面把数据统一起来。

![rtdwh.png](https://clickhouse.com/uploads/rtdwh_39cce2d0ca.png)

## 内部实现：以可靠性为重点

面向 Kinesis 的 ClickPipes 复用了我们已有的 Apache Kafka 流式摄取基础设施来摄取 Kinesis Data Streams。我们的 Kinesis 消费者实现与 Kafka 有两处主要差异：

第一，**checkpoint 在消费侧完成**。为支持这一点，我们把读取进度（称为 SequenceNumbers）写进客户自己的 ClickHouse 数据库实例，借助 ClickHouse 的 key-value 存储 [KeeperMap](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map) 来实现。

第二，**为了读取 Kinesis 流，ClickPipes 通过 Kinesis 流提供的多个 shard 并发读取**。shard 有固定的吞吐和硬上限，所以 Kinesis 通过增删 shard 来自行伸缩。我们会持续检查 shard 数量，并在伸缩过程中逐个读取每个 shard。

{{< figure src="/images/posts/clickhouse/blog-0388-clickpipes-amazon-kinesis/01-flow.svg" caption="Kinesis 摄入路径：ClickPipes 按 shard 并发读，把读取进度以 SequenceNumber 形式写进客户的 KeeperMap，再落盘到目标表，因此 checkpoint 存在于消费端而非 Kinesis 服务端。" >}}

> 💡 **译注**：为什么「checkpoint 放在消费侧」值得单独强调？Kafka 的消费进度由 broker 侧的 `__consumer_offsets` 管理，消费者只要提交就行；Kinesis 没有等价的服务端机制，读取位置必须由消费者自己记录。这带来一个直接后果：如果把 checkpoint 存在 ClickPipes 服务自身的实例里，那么「数据已写入 ClickHouse」与「进度已记录」就落在两个互不相关的事务域里，一旦中间崩掉，两者必然出现偏差。把 SequenceNumbers 写进客户自己的 ClickHouse 实例（借助 KeeperMap 这种基于 Keeper 的 key-value 表）就把进度和数据放到了同一个可观测、可备份、可迁移的边界内；代价是每个 ClickPipe 的目标服务必须能写 KeeperMap，收益是重放与幂等的语义终于有据可查。

![clickpipes-kinesis-arch.png](https://clickhouse.com/uploads/clickpipes_kinesis_arch_d9a3dd424e.png)

## 不断壮大的托管连接器生态

对 ClickPipes 团队来说这是忙碌的一个季度。在为 Kafka 连接器集合加上 Avro 支持、发布面向 Amazon S3 和 Google Cloud Storage（GCS）的批量数据加载连接器、以及现在的 Amazon Kinesis 支持之后，ClickPipes 生态在深度和广度上都在持续扩张。路线图上接下来是：

* 面向 ClickPipes 的 PostgreSQL Change Data Capture（CDC）连接器
* 面向 Amazon S3 和 Google Cloud Storage 的批量数据加载连接器的 continuous 模式（可以监控远端 bucket 并摄取新增文件）
* ClickPipes Kafka 连接器的 offset 控制
* ClickPipes 复制（允许从已有配置创建新的 ClickPipes）
* ClickPipes 公开 API
* 改进的可观测性与通知

这远不能代表接下来几个季度会带来的全部内容。一如既往，我们鼓励你分享自己的用例与需求，帮助我们塑造路线图。欢迎随时联系我们！

---

## 总结

- **这个连接器不是新写的一条摄取栈**，而是把 Kinesis 接进已有的 Kafka 流式摄取基础设施，所以两者共享同一套可靠性机制、监控与调优经验；差异只有 checkpoint 位置与并发模型两处。
- **checkpoint 落在 KeeperMap 是设计上的关键选择**：SequenceNumbers 写进客户自己的 ClickHouse 实例，让「已消费到哪」与「已写入什么」处在同一个可备份、可审计的边界内，而不是散落在托管服务的内部状态里。
- **shard 伸缩是被动的，读取必须主动跟随**：shard 有固定吞吐与硬上限，Kinesis 靠增删 shard 扩容缩容，所以消费端必须持续核对 shard 数量并为每个 shard 单独读——这也是为什么并发读是这版实现的第二条主要差异。
- **流 + 批要一起看**：单有 Kinesis 只解决近实时，配上 S3 / GCS 的批量加载连接器才覆盖历史回填，这也是文中反复提到 Kappa / 实时数据仓库的原因。
- **注意 beta 的边界**：本篇没有给出 SLA、延迟指标或吞吐上限的具体数字，评估生产可用性时不能只凭这篇的措辞，需要结合文档与实测。
