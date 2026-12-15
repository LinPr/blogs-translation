# 正式发布全新的官方 ClickHouse Kafka 连接器

> 原文标题：Announcing a New Official ClickHouse Kafka Connector
> 原文链接：https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once
> 发布日期：2023-01-12

---

## 核心要点

- ClickHouse 发布开源 **Kafka Connect Sink for ClickHouse** 的 beta 版，目标是**推（push）架构**、**支持全部 ClickHouse 类型**、并实现 **exactly-once 投递语义**——这三点现有方案都至少缺一项。
- 现有方案（Kafka 表引擎、Vector、JDBC/HTTP Sink）**最好也只能做到 at-least-once**；JDBC Sink 还受社区许可证与缺乏 ClickHouse dialect 限制，只支持 `Int32` 这类基本类型。
- 核心思路是把 Kafka Connect 的 at-least-once 语义「加固」：用状态机保证每次重放构造出**一致的批次**，再借 ClickHouse 的**插入去重（insert deduplication）**吸收重复。
- 连接器需要强一致的存储来保存 offset，最终选择 **ClickHouse Keeper**；为避免额外组件开销，专门通过新表引擎 **KeeperMap**（PR #39976）以受控方式暴露 Keeper。
- 用 KeeperMap 的 in-memory 模式可以做无 Keeper 的测试，但**该模式不提供任何 exactly-once 保证**，仅供测试。
- 无 schema 时数据先转 JSON 再插入；有 schema 时用 **RowBinary** 格式以获得最佳性能，两者都走 ClickHouse HTTP 接口。

## 导读

这篇文章回答一个很具体的问题：ClickHouse 官方为什么要再写一个 Kafka 连接器？答案藏在「exactly-once」这三个字里——Kafka 本身能保证，但所有把数据搬进 ClickHouse 的现有通道都会把它降级成 at-least-once。作者先解释三种投递语义的代价，再逐个点评 Kafka 表引擎、Vector、JDBC/HTTP Sink 的短板，然后给出自己的设计：让连接器在失败时**必然产生重复**，再用 ClickHouse 的插入去重把这些重复吃掉。这条路径的关键前提是 offset 必须存进一个强一致的组件，于是 ClickHouse Keeper 和 KeeperMap 表引擎登场。读完能理解为什么「去重」比「不重复」更容易实现，以及什么时候该选哪个连接方案。

---

![Kafka-Connector.png](https://clickhouse.com/uploads/Kafka_Connector_7fb5989c6d.png)

作为一家根植于开源的公司，我们相信要让用户有机会参与协作、试用新特性。本着这一精神，我们宣布开源版 [Kafka Connect Sink for ClickHouse](https://github.com/ClickHouse/clickhouse-kafka-connect) 的 beta 发布，并邀请社区开始测试，就设计和可能的改进方向提供反馈。下面我们讨论开发这个连接器的原因，以及我们打算如何解决 **exactly-once** 投递语义的问题。

Apache Kafka 是一个无处不在的开源分布式事件流平台，数千家公司用它构建高性能数据管道、流式分析、数据集成和关键业务应用。

ClickHouse 与 Kafka 是互补的：用户需要把来自 Kafka 的数据插入 ClickHouse 以便做大规模分析。这个问题已有现成方案，那么让我们深入看看为什么我们还要再造一个连接器。

## 为什么要再造一个方案？

在逐一审视当下的 ClickHouse–Kafka 方案之前，让我们先回顾一下 exactly-once 投递到底意味着什么、它与其他选项是什么关系，以及各自适合什么场合。

### 投递语义

Apache Kafka 支持三种消息投递语义，这里按实现复杂度从低到高排列：

* **At-most-once（至多一次）**：消息要么只投递一次，要么完全不投递。\
  该场景通过把消息传递的额外开销压到最低，以牺牲数据一致性换取性能与吞吐。它适合大规模的日志与指标采集，例如 IoT 领域。在这种情况下，即使丢失部分事件，仍能从统计上显著的观测中得出一些结论。
* **At-least-once（至少一次）**：消息可能被投递一次或多次，但保证永不丢失。这种做法是一种有意思的折中：对重复的容忍降低了运维复杂度。数据存储侧则需要在查询层做补偿，或者提供去重能力，以确保重复不会影响业务结论。这是目前绝大多数场景（例如可观测性）中最常见的做法。
* **Exactly-once（恰好一次）**：消息永远只会被投递一次。这种做法对金融分析这类业务关键应用至关重要——准确性不容妥协，且接收端无法自行去重。它带来显著的运维开销，因为必须跟踪众多会变化的组件，才能在部分状态之后恢复摄入。

### ClickHouse 与 Kafka 的现状

ClickHouse 支持[多种技术手段](https://clickhouse.com/docs/en/integrations/kafka#choosing-an-approach)来从 Kafka 摄入数据，各有优劣。

[Kafka 表引擎](https://clickhouse.com/docs/en/integrations/kafka/kafka-table-engine)提供了原生的 ClickHouse 集成，可用于把数据从 Kafka 插入 ClickHouse，反之亦然。作为又一个表引擎，它的架构简洁性对刚入门的用户很有吸引力，因为不需要任何额外组件。但它也确实有几个缺点。调试报错、内省当前行为可能颇具挑战——尽管我们计划改进。此外，它会给 ClickHouse 集群增加额外负载，用户必须把这一点与常规的插入和查询负载一并考虑。从架构上，我们经常看到用户希望把这些任务分开。最重要的是，作为拉（pull）架构，它要求 ClickHouse 集群与 Kafka 之间具备双向连通性——如果存在网络隔离，例如 ClickHouse 在云上而 Kafka 是自管理的，出于合规与安全考虑，你可能会对开放双向连通性有所犹豫。

对于需要推（push）架构和/或希望分离架构关注点的用户，[Vector](https://vector.dev/) 和 [Kafka Connect](https://docs.confluent.io/platform/current/connect/index.html) 也是现成的选项。

Vector 使用其 [Kafka input](https://vector.dev/docs/reference/configuration/sources/kafka/) 与 [ClickHouse output](https://vector.dev/docs/reference/configuration/sinks/clickhouse/)，是出色的方案，但它是专注于可观测性的工具，并不适用于所有场景。

Kafka Connect 是 Apache Kafka 的一个免费开源组件，作为集中式的数据枢纽，在数据库、键值存储、搜索索引和文件系统之间做简单的数据集成。该框架支持两类连接器：sink（从 Kafka 到目标端）与 source（从源端到 Kafka）。对 ClickHouse 而言，可以用 HTTP 与 JDBC 连接器来集成。但这些同样带来挑战。[JDBC 连接器](https://docs.confluent.io/kafka-connectors/jdbc/current/index.html#jdbc-connector-source-and-sink-for-cp)既是 sink 也是 source，并以[社区许可证](https://www.confluent.io/confluent-community-license)分发。然而目前它不支持 [ClickHouse dialect](https://github.com/confluentinc/kafka-connect-jdbc/tree/master/src/main/java/io/confluent/connect/jdbc/dialect)，这意味着它只能处理 ClickHouse 的基本类型，例如 `Int32`。反过来，[HTTP Sink](https://docs.confluent.io/kafka-connectors/http/current/overview.html) 通过 JSON 与 ClickHouse 的 HTTP 接口工作，支持所有类型，但采用商业许可证。

**最重要的是，以上所有方案最多只能提供 at-least-once 投递。**

### 我们的做法

归根结底，我们希望给用户一个**推架构**的连接器，同时支持**全部 ClickHouse 类型**和 **exactly-once 投递语义**。遗憾的是，在实现一个 Kafka 连接器时，at-least-once 往往是一个根本性的设计决定。虽然我们可以通过增强现有连接器来解决前面提到的一部分挑战（例如给 JDBC sink 加上 dialect 支持），但那无法满足 exactly-once 的要求。

面对上述所有挑战，我们决定构建一个新的连接器。接下来要决定的是：做一个独立组件，还是使用现成框架。考虑到 Kafka Connect 框架的普及度，以及它在 [MSK](https://aws.amazon.com/msk/) 和 [Confluent Cloud](https://www.confluent.io/confluent-cloud) 上的支持——这两者在我们用户中越来越受欢迎——我们决定为 Kafka Connect 框架构建一个新连接器，并对 ClickHouse Cloud 提供一等支持。

![clickhouse-kafka-connect.png](https://clickhouse.com/uploads/clickhouse_kafka_connect_e51bf40f1a.png)

在我们的各项要求中，实现 exactly-once 投递语义是最大的挑战。在说明我们打算如何做到之前，先回顾一下 at-least-once 语义为什么有时会产生重复。原因往往因连接器而异，但大体可归为两类模式，二者都与「如何从 Kafka 消费消息」以及「如何跟踪消息队列上的当前位置（offset）」有关：

* 一个[消费者](https://docs.confluent.io/platform/current/clients/consumer.html)处理了一条 Kafka 消息，把它发送给 ClickHouse，并提交了 offset，然后崩溃、丢失了内存中的 offset。这种情况下 Kafka 被配置为[自动提交 offset](https://docs.confluent.io/platform/current/clients/consumer.html#id1)（默认行为），但还没来得及执行它从消费者那里收到的 offset 提交（[这是周期性的](https://docs.confluent.io/platform/current/clients/consumer.html#id1)）。消费者重启后，就会从它已经消费过的、最后提交的 offset 开始重新投递消息。
* 消费者使用 commit API（关闭自动提交），自行承担向 Kafka 提交 offset 的责任。它处理了一条 Kafka 消息、发送给 ClickHouse，但在向 Kafka 提交 offset 之前崩溃了。一旦重启，Kafka 会从上一个 offset 开始投递，导致重复数据被发送到 ClickHouse。

注意这些情况都假设 offset 是在 Kafka 内部跟踪的。确切原因往往取决于具体的集成方式、[offset 提交策略](https://docs.confluent.io/platform/current/clients/consumer.html#offset-management)以及[所使用的 API](https://kafka.apache.org/31/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)。延伸阅读见[这里](https://docs.confluent.io/platform/current/clients/consumer.html)。

该问题的一个[常见解法](https://docs.confluent.io/platform/current/clients/consumer.html#offset-management)是在目标数据存储中管理 offset。这可以涉及多种方式，往往取决于目标数据存储的特性。例如，如果数据存储提供 ACID 事务，连接器可以把 offset 与消息一起提交。在没有 ACID 事务的情况下，用另一个存储保存 offset、采用两阶段提交也许可行。通常这些做法都会带来额外开销并降低吞吐。

## 高层设计

在考虑方案时，我们希望它依赖最少、架构简单，并且能利用 ClickHouse 已有的特性。完整设计见[这里](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md)。随着我们加大测试力度并走向正式可用（GA），欢迎提供反馈。

简而言之，我们的 exactly-once 设计依赖三个支点：利用 [ClickHouse 的插入去重特性](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md#high-level-approach)；用状态机确保我们**始终为插入构造出一致的批次**；以及使用 Kafka Connect API 开发连接器，从而**在失败时我们总会收到重复**。这套做法强化了 Kafka Connect 的 at-least-once 语义——通过保证重复记录被去重，最终达成 exactly-once 投递。

![kafka-connect-clickhouse-architecture.png](https://clickhouse.com/uploads/kafka_connect_clickhouse_architecture_7aaa9a2ec7.png)

{{< figure src="/images/posts/clickhouse/blog-0607-kafka-connect-connector-clickhouse-with-exactly-once/01-flow.svg" caption="exactly-once 的状态机：失败后从上一个已提交 offset 重放，只要重放构造出的数据块完全一致，ClickHouse 的插入去重就能把重复吸收掉，从而把 at-least-once 加固成 exactly-once。" >}}

> 💡 **译注**：这里有个反直觉的取舍——想「不产生重复」需要在 Kafka 侧做事务、两阶段提交，成本和吞吐代价都高；而想「产生了重复也能去掉」只需要两件事：写入端可重放出一模一样的块，存储端有块级去重。ClickHouse 的插入去重按数据块的哈希判重，所以「一致性」是这里的第一性要求：块内容只要差一个字节，去重就失效。

## 使用 ClickHouse Keeper 与新表引擎

[ClickHouse Keeper](https://clickhouse.com/docs/en/operations/clickhouse-keeper/) 为与 ClickHouse 集群协调系统相关的数据提供强一致存储，是让 ClickHouse 作为分布式系统运行的基础。它支撑着[数据复制](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replication)、[分布式 DDL](https://clickhouse.com/docs/en/sql-reference/distributed-ddl) 查询执行、leader 选举和服务发现等服务。ClickHouse Keeper 与 ZooKeeper 兼容，后者是 ClickHouse 中用于该功能的传统组件。与 ZooKeeper 一样，ClickHouse Keeper 支持[写入的线性一致性](https://en.wikipedia.org/wiki/Linearizability)与[读取的顺序一致性](https://en.wikipedia.org/wiki/Sequential_consistency)。但它相对 ZooKeeper 有明显优势：主要是压缩日志、更轻量的安装、更低的内存占用（不需要 JVM），甚至可以选择读取的线性一致性。这些特性使它非常适合在需要高一致存储时持久化小体量数据。

我们提出的连接器设计要求把状态存进一个具备顺序一致性与线性一致写入的强一致存储。最初我们考虑过 ClickHouse，但很快排除了，原因有几点。首先，ClickHouse 默认不是强一致的，只提供最终一致的复制。不过通过精心配置，你可以为[复制表](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replication#table_engines-replication)确保[插入的线性一致性](https://clickhouse.com/docs/en/operations/settings/settings/#settings-insert_quorum)与 [SELECT 的顺序一致性](https://clickhouse.com/docs/en/operations/settings/settings/#settings-select_sequential_consistency)。然而这种 ClickHouse 配置会显著增加插入延迟，主要原因是需要与 ClickHouse Keeper 进行更多通信来协调写入以及随后的数据复制。这个设计实际上引入了一个冗余组件和不必要的开销——也就是 ClickHouse 的表存储。既然我们只需要存储极少量状态，直接使用 ClickHouse Keeper 看起来完美契合这些要求。

这条路子的挑战在于，该组件通常不会在集群中暴露出来。例如它在 ClickHouse Cloud 中并不暴露，而且对它的访问与使用应当被谨慎控制，以免影响集群运行与稳定性。与 ClickHouse 核心团队合作后，我们决定通过一个表引擎以受控方式暴露 ClickHouse Keeper（用于需要线性一致插入与顺序一致性的场景）——这就是 [KeeperMap 引擎](https://github.com/ClickHouse/ClickHouse/pull/39976)。它为我们提供了一种集成且轻量的状态存储手段。

注意，你可以在不使用 KeeperMap 的情况下以 in-memory 模式测试连接器。这只是用于测试，在发生故障时不提供任何 exactly-once 保证。

## 下一步

在接下来的几个月里，我们计划在各种故障场景下对连接器做广泛测试。一旦我们对设计与实现有信心，并收集到来自你们（我们的用户）的反馈，连接器就会正式可用。

尽管还处于 beta，连接器已经功能丰富：支持[大多数 ClickHouse 类型](https://github.com/ClickHouse/clickhouse-kafka-connect#supported-data-types)（包括 Array 和 Map），并且允许带 schema 或不带 schema 插入数据。在没有 schema 的情况下，数据会先被转换成 JSON 再插入。对有 schema 的数据，我们使用 RowBinary 格式以获得最佳性能。两种方式都走 ClickHouse 的 HTTP 接口，我们也持续针对 ClickHouse Cloud 做测试。

最后，除了一些[当前限制](https://github.com/ClickHouse/clickhouse-kafka-connect#limitations)之外，我们还计划增加[对删除操作的支持](https://github.com/ClickHouse/clickhouse-kafka-connect/issues/31)、允许[把 Redis 用作状态存储](https://github.com/ClickHouse/clickhouse-kafka-connect/issues/34)，以及支持 [JSON 类型](https://github.com/ClickHouse/clickhouse-kafka-connect/issues/6)。

## 结论

在这篇博文中，我们探讨了如何以及为何为 ClickHouse 构建一个新的 Kafka 连接器。我们解释了实现 exactly-once 投递语义的拟定方案，以及它如何克服现有方案的局限。试试这个新连接器吧，欢迎反馈！

---

## 总结

- **为什么还要一个连接器**：现有方案（Kafka 表引擎、Vector、JDBC/HTTP Sink）在「推架构 / 全类型 / exactly-once」这三项上至少缺一项，没有一个能同时满足。
- **exactly-once 的实现路径**：不追求「不产生重复」，而是让失败时**必然产生重复且数据块保持一致**，再用 ClickHouse 的插入去重把重复吸收掉——代价从 Kafka 侧事务转移到了存储侧的块哈希。
- **offset 存哪里**：需要顺序一致读 + 线性一致写的存储，ClickHouse 自身配置成本太高（插入延迟显著上升），于是选用 ClickHouse Keeper，并通过 KeeperMap 表引擎以受控方式访问。
- **适用边界**：in-memory 模式仅供测试，不提供 exactly-once；KeeperMap 是必要组件，在 Keeper 不可直接暴露的环境（如 ClickHouse Cloud）里由引擎代为实现。
- **格式选择**：有 schema 用 RowBinary 拿性能，无 schema 先转 JSON；两条路径都走 HTTP 接口，也都在 ClickHouse Cloud 上持续验证。
- **还需补齐的坑**：删除支持、Redis 作为状态存储、JSON 类型当时都还在计划中，beta 阶段不要假设这些都可用。

