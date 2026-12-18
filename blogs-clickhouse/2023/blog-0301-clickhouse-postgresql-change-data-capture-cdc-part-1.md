# 用 PostgreSQL 和 ClickHouse 实现变更数据捕获（CDC）——第 1 部分

> 原文标题：Change Data Capture (CDC) with PostgreSQL and ClickHouse - Part 1
> 原文链接：https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1
> 发布日期：2023-06-15

---

## 核心要点

- 本文是两篇系列的第一篇，讲清 Postgres → ClickHouse 的 CDC 积木：Postgres 的 WAL 与逻辑解码、Debezium、Kafka、以及 ClickHouse 的 `ReplacingMergeTree`；除 Debezium 和 Kafka 外不需要额外组件。
- 路线选择是 **push 模型**：Postgres 用复制槽 + `pgoutput` 插件（Postgres 10 起内置，无需装库）把 WAL 解成有序变更流，Debezium 读出来转成事件，Kafka 负责缓冲与解耦，ClickHouse 用 `ReplacingMergeTree(version, deleted)` 异步合并。
- 更新/删除的模拟方式是不改写数据：插入 key 相同、`version` 更大的新行，删除则插一条 `deleted=1` 的行，靠后台 merge 按 `ORDER BY` 去重并保留最高 version。
- **删除行默认不会被真正清掉**：表级设置 `clean_deleted_rows` 默认是 `Never`；设成 `Always` 在 23.5 有[已知 bug](https://github.com/ClickHouse/ClickHouse/issues/50346)（可能删错行），所以要清删除行得手工调度 `OPTIMIZE TABLE ... FINAL CLEANUP`（I/O 很重）。
- 由此得出推荐边界：**CDC 流水线只适用于删除比例低到中等（小于 10%）的表**；如果依赖删除清理，同一 Postgres 行的变更必须**按序**送达，否则 `OPTIMIZE FINAL CLEANUP` 与乱序 update 会叠加出[竞态](https://pastila.nl/?02774cdc/2d18c85b8531bb89c1cdbcd6dfd82637)，让已删行"复活"。
- `ORDER BY` 的列必须是**不可变**的行唯一标识（通常含 Postgres 主键），可以额外声明更短的 `PRIMARY KEY` 以减少常驻内存；查正确结果必须加 `FINAL`，代价实测 **0.075 秒 → 0.725 秒**（超过 20 倍）。

## 导读

这篇文章要解决的是「Postgres 里不断被 update/delete 的表，怎么近实时地同步到 ClickHouse」这个实际问题。作者没有直接给一套 Docker Compose，而是先把每个环节的约束摊开：为什么必须用逻辑解码而不是裸 WAL、为什么复制槽的顺序保证对去重至关重要、`ReplacingMergeTree` 的 version/deleted 语义到底是什么、以及 `FINAL` 为什么会把查询拖慢 20 倍。这些约束合起来决定了 CDC 能用在哪些表上——删除比例低、`ORDER BY` 列不可变、同一行事件按序到达。第二篇才会把这些积木拼成可运行的流水线。

---

> 虽然本文中的许多方法仍然有效，但内容来自 2023 年。关于从 Postgres 迁移数据到 ClickHouse 的最新指引，建议查阅更新的资料——主要是 ClickPipes（ClickHouse Cloud 的托管数据摄取流水线）现在如何[支持通过 CDC 从 Postgres 摄取数据到 ClickHouse](https://clickhouse.com/docs/integrations/clickpipes/postgres)。

本博客的第二部分见 [Change Data Capture (CDC) with PostgreSQL and ClickHouse - Part 2](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-2)。

## 引言

在[之前的文章](https://clickhouse.com/blog/adding-real-time-analytics-to-a-supabase-application)中，我们讨论了 [OLTP 数据库（如 Postgres）与 OLAP 数据库（如 ClickHouse）之间的差异](https://clickhouse.com/resources/engineering/oltp-vs-olap)，以及用户为什么可能想把分析负载迁到后者。

本文是一份用 Postgres 和 ClickHouse 实现变更数据捕获的入门指南。对不熟悉的人来说，变更数据捕获（CDC）就是让两张表在两个数据库之间保持同步的过程。本系列提出的方案只使用 ClickHouse 的原生特性。除了 Debezium 和 Kafka，不需要任何额外组件。

这篇开篇文章介绍 Postgres 到 ClickHouse CDC 流水线的概念与积木。系列的下一篇会把这些概念组装成一个可运行的流水线。虽然后一篇博客理论上可以独立阅读，但我们建议用户先读这篇，理解概念和约束，以避免可能出现的问题。

我们的示例使用 ClickHouse Cloud 集群中的一个开发实例，以及一个 AWS Aurora 的 Postgres 实例。不过这些示例在同等规模的自管理集群上也应该可以复现。或者，[现在就启动你的 ClickHouse Cloud](https://clickhouse.cloud/signUp) 集群，获得 300 美元额度。基础设施的事交给我们，你只管查询。

## 方案

当数据是静态的或不可变的、只追加时，CDC 可以很简单。通常 ClickHouse 的原生函数（比如 [postgresql 函数](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)）就足以在实例之间搬数据：用一个带时间戳的列或单调递增的 id，周期性地识别哪些行需要从 OLTP 数据库读出并插入 ClickHouse。

然而，对于那些会经历更新和删除等更复杂负载的表，用户需要在源 Postgres 数据库里识别并跟踪所有这些可能的变更，以便近实时地把它们应用到 ClickHouse。

这类问题的解决方案通常既依赖于源端也依赖于目标端：利用源端的特性来识别变更，并基于目标端的最优使用模式尽可能高效地体现这些变更。下面我们描述几种方案。

### 拉取式（Pull-based）

在拉取式 CDC 中，目标数据库从源端拉取变更，通常是利用记录在表某一列上的变更。这对源端压力更小，但需要在目标端实现一种轮询机制。

在数据不可变且只追加的场景里，一个由 cron 调度的 postgresql 函数在 Postgres 和 ClickHouse 之间搬数据，就可以视为一种拉取实现。

用户可以选择性地增加一个消息系统，以确保即使目标系统不可用，变更投递也是可靠的。由于变更是定期批量应用的，这种方案的主要问题在于源端与目标端之间可见性存在延迟。此外，这种方案需要网络访问源数据库，而源数据库无法控制数据何时、以何种方式被拉取。在生产关键系统里这通常不可接受，管理员不愿开放这种访问。

![pull_based_cdc.png](https://clickhouse.com/uploads/CH_pull_rows_5b097c7f6d.png)

### 推送式：通过实时事件流

在推送式 CDC 流水线中，源系统捕获表中列的变更，把它们发送给目标系统，在那里应用到当前数据上。在任意时刻，两个系统应该几乎一致，变更近乎实时地应用。这种方案假设变更可以可靠投递——要么通过 [exactly-once](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once#delivery-semantics) 语义，要么通过 [at-least-once](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once#delivery-semantics) 投递并让目标端具备正确处理重复的能力。虽然不一定必需，但这种方法通常会引入 Kafka 这类消息系统来保证可靠的消息投递。

![push_based_cdc.png](https://clickhouse.com/uploads/push_based_cdc_ef60a19c2e.png)

下面我们提出一种推送式 CDC 方案，用于近实时地把变更从 Postgres 搬到 ClickHouse。为此，我们利用 Postgres 的原生特性：它在存储层识别变更，并把变更转换成可消费的变更流。

## 在 PostgreSQL 中跟踪变更

任何 CDC 方案都要求源数据库提供健壮可靠的手段，在行级和列级跟踪特定表的变更。PostgreSQL 通过两个基础特性暴露这些变更：

* [Write-Ahead Log](https://www.postgresql.org/docs/current/wal.html)（WAL）是数据库所有变更的顺序日志。每当事务修改数据库，变更先被写入 WAL，然后才应用到实际数据文件。这个过程称为 write-ahead logging。它为数据库事务提供持久性和崩溃恢复能力，是 PostgreSQL 事务处理机制的关键组成部分。通过 WAL，PostgreSQL 确保在认为事务已提交之前，变更已持久化到磁盘。WAL 对 PostgreSQL 的各种复制技术也至关重要：这些技术利用 WAL 捕获主库上的变更并应用到副本，保证多个数据库实例之间的一致性。然而，在其原生格式下，这个日志并没有为外部进程做优化，因此很难消费。
* Postgres 的[逻辑解码](https://www.postgresql.org/docs/current/logicaldecoding-explanation.html)把 WAL 的内容解码成连贯、易懂的格式，比如元组流或 SQL 语句流。这需要使用复制槽（replication slot），它代表一个有序的变更流，通常用于在客户端和服务器之间重放事件，也就是 Postgres 的常规复制。关键在于，这些复制槽保证变更按它们在源数据库上被应用的顺序投递。这个顺序基于内部的 LSN（Log Sequence Number），它是 WAL 日志中某个位置的指针。该过程对崩溃是健壮的，通过检查点推进位置。重要的是，任何消费者都必须能处理由于检查点之间的重启而可能出现的重复消息（Postgres 会退回到更早的已检查点 LSN 位置）。

逻辑解码执行的解码过程，以及复制槽中消息的后续格式，都可以通过插件控制。虽然还有[其他选项](https://debezium.io/documentation/reference/stable/postgres-plugins.html)，但从 Postgres 10 起就内置了标准逻辑解码插件 `pgoutput`，它不需要安装额外库，内部复制也用它。有了这条变更消息流，我们需要一个能读取它们并发送给 ClickHouse 的系统。为此我们使用开源工具 Debezium。

## Debezium

Debezium 是一组用于捕获数据库变更的服务。Debezium 把数据库表内所有行级变更记录成一个有序事件流，发送给下游系统消费。它支持一个[连接器](https://debezium.io/documentation/reference/stable/connectors/index.html)库，目标是产生与源 DBMS 无关的消息格式，从而让事件的消费者不管来源是什么都能使用相似逻辑。虽然我们还没测试其他数据库连接器（如 MySQL、MSSQL），但这意味着下面的 ClickHouse 配置应该是可复用的。

这个架构要求每个连接器利用各源数据库里合适的变更捕获特性。对 Postgres 来说，[连接器](https://debezium.io/documentation/reference/stable/connectors/postgresql.html)利用上面描述的逻辑解码特性以及复制槽暴露的消息。它配合自定义 Java 代码，使用 [JDBC driver](https://github.com/pgjdbc/pgjdbc) 和[流式复制协议](https://www.postgresql.org/docs/current/static/logicaldecoding-walsender.html)读取变更流并生成事件。在标准架构中，这些事件被发送到 Kafka，由[下游 sink](https://docs.confluent.io/platform/current/connect/index.html#how-kafka-connect-works) 消费。

总之，Debezium 会为 Postgres 中发生的每一次 insert、update、delete 生成一个行变更事件。这些事件随后必须被应用到 ClickHouse 实例里对应的表上，以保证数据一致。注意这里的表映射是 1:1 的。最简单的形式是每张表部署一个 Debezium 连接器，虽然多表配置也是可能的。

### Kafka 与队列的作用

通常会在源系统和目标系统之间实现一个消息系统，这样变更事件可以被缓冲并保留，直到它们被提交到目标端。这个队列减轻了 Postgres Write-Ahead Log 的压力，并解耦了两个系统。在 ClickHouse 不可用的情形下（比如网络连接问题），这避免了 Postgres WAL 日志增长且无法回收的潜在问题（它不会被无限期保留，事件不再需要后就可以裁剪）。

[基于 Kafka Connect 框架开发](https://debezium.io/documentation/reference/stable/architecture.html)，Debezium 天然支持 Apache Kafka，这使它成为我们 CDC 方案里显然的消息系统选择——尤其是考虑到把 Kafka 与 ClickHouse 集成有丰富的选项。部署和配置 Kafka 超出本文范围，但 Debezium 文档里有关于 topic [配置](https://debezium.io/documentation/reference/stable/transformations/topic-routing.html#topic-routing)和[命名](https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-topic-names)的建议。

![cdc_with_clickHouse_Kafka.png](https://clickhouse.com/uploads/cdc_with_click_House_Kafka_21a14264f0.png)

注意 Debezium 也支持 [Server 模式](https://debezium.io/documentation/reference/stable/operations/debezium-server.html#_sink_configuration)，可以把事件发送到任何消息系统，比如 [Kinesis 或 Google Pub Sub](https://debezium.io/documentation/reference/stable/operations/debezium-server.html#_sink_configuration)。虽然我们还没测试这些架构，但只要 Debezium 和 Postgres 配置保持一致、产出的消息格式相同，用户应该能用同样的 ClickHouse 配置和 CDC 方案。

![debezium_server_mode.png](https://clickhouse.com/uploads/debezium_server_mode_d71bf5f4e9.png)

## ReplacingMergeTree

上面我们描述了 Debezium 如何通过 `pgoutput` 插件和复制槽利用 WAL 日志，从 Postgres 产出一条 insert、update、delete 事件流。

有了这条消息流，我们来描述如何把这些变更应用到 ClickHouse。由于 ClickHouse 尚未针对删除和更新负载做优化，我们使用 `ReplacingMergeTree` 表引擎来高效处理这条变更流。作为其中的一部分，我们也会讨论使用这个表引擎的一些重要考量，以及最近的进展和这种方案在什么条件下能最优工作。

### 优化删除与更新

虽然 Postgres 这类 OLTP 数据库针对[事务性的更新与删除负载](https://clickhouse.com/blog/adding-real-time-analytics-to-a-supabase-application#oltp-vs-olap)做了优化，OLAP 数据库对这类操作提供的保证较弱，而是为批量插入的不可变数据做优化，以换取显著更快的分析查询。虽然 ClickHouse 通过 [mutation 提供更新操作](https://clickhouse.com/docs/en/sql-reference/statements/alter)，也有[轻量级删除行的手段](https://clickhouse.com/docs/en/guides/developer/lightweght-delete)，但它的列式结构意味着这些操作需要谨慎调度。这些操作是异步处理的、用单线程执行、并且（对更新而言）需要把数据在磁盘上重写。因此它们不该用于大量的小变更。

为了处理一条更新和删除行的流，同时避免上述使用模式，我们可以使用 ClickHouse 表引擎 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)。

这个表引擎允许对行应用更新，而不需要使用低效的 ALTER 或 DELETE 语句：它让用户可以插入同一行的多个副本，并把其中一个标记为最新版本。之后一个后台进程异步地移除同一行的旧版本，用不可变插入高效地模拟更新操作。

这依赖于表引擎能够识别重复行。这是通过 `ORDER BY` 子句来确定唯一性的：如果两行在 `ORDER BY` 指定的列上取值相同，就被视为重复行。建表时指定的版本列，让两行被识别为重复时保留最新的版本，即保留版本值最大的那一行。

此外还可以指定一个 deleted 列。它的值可以是 0 或 1，1 表示该行（及其重复行）应被移除，0 则不然。

我们用下面的例子说明这个过程。这里行由 `A` 列唯一标识（也就是表的 `ORDER BY`）。假设这些行分两批插入，因此在磁盘上形成了两个 data [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)。之后在一个异步后台过程中，这些 part 被合并到一起。在这个过程中，会发生以下事情：

* `A` 列值为 1 的那一行，同时有一条版本 2 的更新行，和一条版本 3（且 `deleted` 列值为 1）的删除行。因此这个 key 的所有行都被移除。
* `A` 列值为 2 的那一行，有一条版本 2 的更新行。因此保留后者，它的 `price` 列值为 6。
* `A` 列值为 3 的那一行，有一条版本 2 的更新行。因此保留后者，它的 `price` 列值为 3。

这个合并过程的结果是，我们有两行代表最终状态。

![replacing merge tree.png](https://clickhouse.com/uploads/replacing_merge_tree_8e6e8e9f94.png)

如前所述，这个去重过程发生在[合并时](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)，在后台异步进行，只提供最终一致性。或者，可以在查询时使用特殊的 FINAL 语法来保证结果准确——见[在 ClickHouse 中查询](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#querying-in-clickhouse)。

除了用于去重，这个表引擎的特性也可以用来处理更新和删除负载。假设我们在 ClickHouse 里有下面这张简单的表和一行数据。注意 `ORDER BY` 子句定义了行的唯一性，这里设置为 `key` 列。我们还在引擎创建语句里定义了 `version` 和 `deleted` 列：

```sql
CREATE TABLE test
(
	`key` String,
	`price` UInt64,
	`version` UInt64,
	`deleted` UInt8
)
ENGINE = ReplacingMergeTree(version, deleted)
ORDER BY key
```

```json
{"version":1,"deleted":0,"key":"A","price":100}
```

假设我们需要更新这一行的 price 列（因为它在 Postgres 里变了）。为此我们插入下面这一行。注意 key 值完全相同，但 version 值增加了。

```json
{"version":2,"deleted":0,"key":"A","price":200}
```

如果之后想删除这一行，我们同样插入一条重复行，key 值相同，version 更高，deleted 列值为 1。

```json
{"version":3,"deleted":1,"key":"A","price":200}
```

这种更新和删除的方式让我们可以明确避开低效的 ALTER 和 DELETE 命令，转而通过插入不可变行来模拟这些操作，让 ClickHouse 异步地调和变更。

### 删除相关的限制

#### 移除已删除的行

只有当表级设置 `clean_deleted_rows` 为 `Always` 时，已删除的行才会在合并时被移除。默认情况下这个值是 `Never`，意味着行永远不会被删除。从 ClickHouse 23.5 起，当该值设为 `Always` 时这个特性有一个[已知问题](https://github.com/ClickHouse/ClickHouse/issues/50346)，可能导致删掉错误的行。

因此，目前我们建议使用如图所示的 `Never` 值——这会让已删除的行不断累积，在低数据量下也许可以接受。要强制移除已删除的行，用户可以定期对表调度 `OPTIMIZE FINAL CLEANUP` 操作，即：

```sql
OPTIMIZE TABLE uk_price_paid FINAL CLEANUP
```

这是一个 I/O 密集的操作，应在空闲时段谨慎调度。

因此，在上述问题解决之前，**我们建议我们的 CDC 流水线只用于删除数量低到中等（少于 10%）的表**。

#### 仅支持按序投递

如果要支持删除，并依赖 `OPTIMIZE FINAL CLEANUP` 或 `clean_deleted_rows=Always`（在上述问题解决后）来移除行，那么变更必须对**每一行 Postgres 行**按序投递。更准确地说，对于配置的 `ORDER BY` 列上取某组特定值的行，必须按它们在 Postgres 中发生的顺序插入。

如果这个约束不满足，那么在一次删除已被后台合并或调度的 `OPTIMIZE FINAL CLEANUP` 处理之后，如果又来了一个更新，行就可能被错误地保留。考虑下面这个事件序列：

![race condition.png](https://clickhouse.com/uploads/race_condition_0477669203.png)

如上所示，先收到唯一键值为 A 的行的插入，接着收到删除事件。一次 `OPTIMIZE FINAL CLEANUP`（或后台合并）发生，把两行都移除了。随后因为乱序插入，收到一个版本号低于此前删除事件的更新事件。这一行就被错误地保留了。这个问题[很容易](https://pastila.nl/?02774cdc/2d18c85b8531bb89c1cdbcd6dfd82637)复现。注意如果按目前推荐的那样设 `clean_deleted_rows=Never`，这个问题不会发生，因为已删除的行被保留了下来。

为了解决这个问题，Debezium 默认[为其 Kafka topic 使用单个分区](https://debezium.io/documentation/faq/#how_are_events_for_a_database_organized)，从而确保按序投递（同时也只用一个 Kafka task）。这对大多数负载已经够用，但更高的吞吐可能需要多个分区。

如果需要多个分区，用户可以探索 [topic 分区路由](https://debezium.io/documentation/reference/stable/transformations/partition-routing.html)，对 `ORDER BY` 列做哈希，确保同一行的所有变更事件进入同一个分区，从而保证按序投递。这虽然不保证所有事件之间的顺序，但能保证对某个特定 Postgres 行、某组特定 `ORDER BY` 值的变更按序投递——足以避免上述竞态。注意：我们没有测试这种多 topic 配置。

或者，用户可以不用 `OPTIMIZE FINAL CLEANUP`，直接让已删除的行累积，或者确保它被谨慎执行，比如：暂停 Postgres 上的变更，让 Kafka 队列清空，在开始对 Postgres 的变更之前完成删除清理。用户也可以只对不再发生变更的特定分区执行 `OPTIMIZE FINAL CLEANUP`。

### 行的要求

因此，为了让我们的 Postgres 到 ClickHouse CDC 流水线支持更新和删除，发送到 ClickHouse 的任何行都需要满足以下条件：

* ClickHouse `ORDER BY` 子句里各列的值必须能唯一标识 Postgres 中的一行。
* 发送任何变更事件行时，无论是更新还是删除，它都必须对 ORDER BY 子句里的列持有相同的值，这些值唯一标识该行。**这些值不能改变，应视为不可变。**`ORDER BY` 子句通常会包含 Postgres 的主键列。用户还会希望包含与查询访问模式一致的列，以优化查询性能。更新不能改变这些列——见[选择主键](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#choosing-a-primary-key)。
* 发送更新行时，它必须包含表中所有列的值（取该行的最终状态），以及 `deleted` 列的 0 值，和一个高于此前各行的 `version` 值。
* 发送删除行时，它必须包含 `ORDER BY 子句`里的所有列，deleted 列值为 1，以及比此前各行更高的 `version` 值。
* 插入必须包含所有列的值、`deleted` 列的 0 值，以及一个保证低于后续更新的 `version` 号。

Postgres 行的变更事件可以独立地发送到 ClickHouse。如果用户允许已删除的行累积，某个特定行的变更事件也可以**乱序**发送。如果要移除删除事件，那么任何特定 Postgres 行的变更事件必须**按序**发生[如上所述](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1#in-order-delivery-only)（但不同 Postgres 行之间不必如此）。在设计多线程/多进程从 Kafka 消费消息的方案时，必须考虑这些约束。

以上所有要求都需要一个版本号，它要满足所需属性：单调递增，并反映特定行的事件在 Postgres 中的顺序。

在下一篇中，我们将讨论如何转换 Debezium 的变更事件消息，以满足 ReplacingMergeTree 的上述要求。

### 选择主键

上面我们强调了一个必须满足的额外约束（针对 `ReplacingMergeTree`）：`ORDER BY` 各列的值必须能跨变更唯一标识一行 Postgres 行。因此 Postgres 主键应该包含在 ClickHouse 的 `ORDER BY` 子句中。

ClickHouse 用户会熟悉通过选择表 `ORDER BY` 子句里的列来优化查询性能。通常，这些列应根据你[频繁的查询、并按基数递增的顺序排列](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。重要的是，ReplacingMergeTree 施加了一个额外约束——这些列必须不可变，即只把底层 Postgres 数据中**不会改变**的列加入这个子句。其他列可以变化，但这些列必须保持一致以唯一标识行。

对分析负载来说，Postgres 主键通常用处不大，因为用户很少做点查（这是 OLAP 数据库不擅长的，不像 OLTP 数据库）。鉴于我们建议列按基数递增排序，也鉴于[对 ORDER BY 中靠前列的匹配通常更快](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#secondary-key-columns-can-not-be-inefficient)，Postgres 主键应该追加到 `ORDER BY` 的末尾（除非它有分析价值）。如果 Postgres 中多个列构成主键，它们应被追加到 `ORDER BY`，并遵循基数和查询取值的可能性。用户也可能希望通过 MATERIALIZED 列把多个值拼接起来，生成一个唯一主键。

考虑 [UK property prices 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)的下面这个 schema。这里 `id` 列代表 Postgres 中的唯一主键（为示例目的加入数据集）。`postcode1`、`postcode2`、`addr1`、`addr2` 列代表分析查询中常用的列。因此 `id` 列被追加到 `ORDER BY` 子句末尾，这些常用列在前。

```sql
CREATE TABLE default.uk_price_paid
(
	`id` UInt64,
	`price` UInt32,
	`date` Date,
	`postcode1` LowCardinality(String),
	`postcode2` LowCardinality(String),
	`type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
	`is_new` UInt8,
	`duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
	`addr1` String,
	`addr2` String,
	`street` LowCardinality(String),
	`locality` LowCardinality(String),
	`town` LowCardinality(String),
	`district` LowCardinality(String),
	`county` LowCardinality(String),
	`version` UInt64,
	`deleted` UInt8
)
ENGINE = ReplacingMergeTree(version, deleted)
PRIMARY KEY (postcode1, postcode2, addr1, addr2)
ORDER BY (postcode1, postcode2, addr1, addr2, id)
```

`ORDER BY` 子句配置数据在磁盘上的顺序。**默认情况下，如果未指定，`PRIMARY KEY` 子句也会被设为相同的值。**这个子句配置关联的[稀疏主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#introduction)。`ORDER BY` 必须包含 `PRIMARY KEY` 作为前缀，因为后者假设数据已排序。

为了性能，这个主索引常驻内存，并通过[标记（mark）间接寻址来压缩](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#mark-files-are-used-for-locating-granules)大小。在 ReplacingMergeTree 里用 `ORDER BY` key 去重，可能让这个 key 变得很长，从而增加内存占用。如果这成为问题，用户可以直接指定 `PRIMARY KEY`，限制载入内存的列，同时保留 `ORDER BY` 以最大化压缩并强制唯一性。

用这种方法，Postgres 主键列可以从 `PRIMARY KEY` 中省略——节省内存而不影响查询性能。我们在上面的示例中也这样做了。

### 在 ClickHouse 中查询

在[合并时](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)，ReplacingMergeTree 用 `ORDER BY` 的值作为唯一标识来识别重复行，要么只保留最高版本，要么在最新版本表示删除时移除所有重复行（有待前述[已知问题](https://github.com/ClickHouse/ClickHouse/issues/50346)的解决）。然而，这只提供最终正确性——它不保证行一定会被去重，你不应依赖它。因此查询可能因为 `update` 和 `delete` 行被计入而给出错误答案。

要得到正确答案，用户需要在后台合并之外，在查询时补上去重和删除移除。这可以用 FINAL 算子实现。考虑下面这些使用 [UK property prices 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)的例子。

```sql
postgres=> select count(*) FROM uk_price_paid;
  count
----------
 27735104
(1 row)

postgres=> SELECT avg(price) FROM uk_price_paid;
      	avg
---------------------
 214354.531780374791
(1 row)

– no FINAL, incorrect result
SELECT count()
FROM uk_price_paid

┌──count()─┐
│ 27735966 │
└──────────┘

– FINAL, correct result
SELECT count()
FROM uk_price_paid
FINAL

┌──count()─┐
│ 27735104 │
└──────────┘


– no FINAL, incorrect result
SELECT avg(price)
FROM uk_price_paid

┌─────────avg(price)─┐
│ 214353.94542901445 │
└────────────────────┘


– FINAL, correct result with some precision
SELECT avg(price)
FROM uk_price_paid
FINAL

┌────────avg(price)─┐
│ 214354.5317803748 │
└───────────────────┘
```

#### FINAL 的性能

尽管 22.6 有[改进](https://github.com/ClickHouse/ClickHouse/pull/36396)让去重步骤变成多线程，FINAL 算子仍会给查询带来性能开销。当查询没有在主键列上过滤时，这个开销最明显，因为会读到更多数据、去重开销也更大。如果用户用 WHERE 条件在 key 列上过滤，载入并送去除重的数据会减少。

如果 WHERE 条件没有使用 key 列，ClickHouse 目前在使用 FINAL 时不会利用 PREWHERE 优化。这个优化旨在减少非过滤列的读取行数。查询运行时，先用表主键识别需要读取的 granule。这就确定了一组 granule，每个包含一定数量的行（默认 8192 行）。然而，这些 granule 内部并非所有行都匹配主键上的过滤条件——因为一个 granule 可能包含一个值范围，或者因为 WHERE 条件没有使用主键。为了识别正确的行，在读取 SELECT 列之前还需要额外过滤。这在读取的第二阶段用 PREWHERE 完成，它允许对 WHERE 子句中主键列和非主键列进一步过滤。ClickHouse 通常基于内部启发式把列移到 PREWHERE 阶段。然而这个优化在使用 FINAL 时[目前不会被应用](https://github.com/ClickHouse/ClickHouse/issues/31411)。关于 `PREWHERE` 最近改进的更多细节在[这里](https://clickhouse.com/blog/clickhouse-release-23-02)。

![PREWHERE.png](https://clickhouse.com/uploads/PREWHERE_94876e7166.png)

为了模拟这个优化，用户可以改写查询以使用子查询。例如，考虑下面这条查询，它求伦敦房产的平均价格：

```sql
–establish correct answer in postgres
postgres=> SELECT avg(price)
FROM uk_price_paid WHERE town = 'LONDON';
		 avg
---------------------
 474799.921480528985
(1 row)


SELECT avg(price)
FROM uk_price_paid
WHERE town = 'LONDON'

┌─────────avg(price)─┐
│ 474797.35553246835 │
└────────────────────┘

1 row in set. Elapsed: 0.033 sec. Processed 27.74 million rows, 39.93 MB (835.45 million rows/s., 1.20 GB/s.)

EXPLAIN SYNTAX
SELECT avg(price)
FROM uk_price_paid
WHERE town = 'LONDON'

┌─explain──────────────────┐
│ SELECT avg(price)    	│
│ FROM uk_price_paid   	│
│ PREWHERE town = 'LONDON' │
└──────────────────────────┘

3 rows in set. Elapsed: 0.002 sec.
```

虽然不加 FINAL 这个结果不正确，但可以看到 `PREWHERE` 优化被应用了，帮助达到 0.075 秒的执行时间。下面用 FINAL 返回了正确答案，但性能下降了 20 倍以上。

```sql
SELECT avg(price)
FROM uk_price_paid
FINAL
WHERE town = 'LONDON'

┌───────avg(price)─┐
│ 474799.921480529 │
└──────────────────┘

1 row in set. Elapsed: 0.725 sec. Processed 29.65 million rows, 1.41 GB (40.88 million rows/s., 1.94 GB/s.)


EXPLAIN SYNTAX
SELECT avg(price)
FROM uk_price_paid
FINAL
WHERE town = 'LONDON'

┌─explain───────────────┐
│ SELECT avg(price) 	│
│ FROM uk_price_paid	│
│ FINAL             	│
│ WHERE town = 'LONDON' │
└───────────────────────┘

4 rows in set. Elapsed: 0.004 sec.
```

我们可以用一个子查询返回主键、并只在外层查询使用 FINAL 的方式，部分模拟 PREWHERE，如下所示。这达不到前面那条（不准确的）查询的性能，但相对于增加的那点复杂度还是提供了改善：

```sql
SELECT avg(price)
FROM uk_price_paid
FINAL
WHERE ((postcode1, postcode2) IN (
	SELECT
    	postcode1,
    	postcode2
	FROM uk_price_paid
	WHERE town = 'LONDON'
	GROUP BY
    	postcode1,
    	postcode2
)) AND (town = 'LONDON')

┌───────avg(price)─┐
│ 474799.921480529 │
└──────────────────┘

1 row in set. Elapsed: 0.287 sec. Processed 31.55 million rows, 230.30 MB (109.88 million rows/s., 802.08 MB/s.)
```

当内层查询只返回主键值的一个小子集时，这个变通方法最有效。

#### 利用分区

ClickHouse 里的数据合并发生在分区级别。使用 ReplacingMergeTree 时，

我们建议用户按照[最佳实践](https://clickhouse.com/docs/en/optimize/partitioning-key)对表分区，前提是用户能确保这个**分区键对某一行不会改变**。这能确保针对同一行的更新会被送到同一个 ClickHouse 分区。

假设情况如此，用户可以使用设置 `do_not_merge_across_partitions_select_final=1` 来改善 FINAL 查询性能。这个设置让各分区在使用 FINAL 时被独立合并和处理。考虑下面这张表，我们按年份对数据分区，并计算跨多个分区的平均价格。

```sql
CREATE TABLE default.uk_price_paid_year
(
	`id` UInt64,
	`price` UInt32,
	`date` Date,
	`postcode1` LowCardinality(String),
	`postcode2` LowCardinality(String),
	`type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
	`is_new` UInt8,
	`duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
	`addr1` String,
	`addr2` String,
	`street` LowCardinality(String),
	`locality` LowCardinality(String),
	`town` LowCardinality(String),
	`district` LowCardinality(String),
	`county` LowCardinality(String),
	`version` UInt64,
	`deleted` UInt8
)
ENGINE = ReplacingMergeTree( version, deleted) PRIMARY KEY (postcode1, postcode2, addr1, addr2)
ORDER BY (postcode1, postcode2, addr1, addr2, id) PARTITION BY toYear(date)

INSERT INTO default.uk_price_paid_year SELECT * FROM default.uk_price_paid

——query on original table

SELECT avg(price)
FROM uk_price_paid
FINAL
WHERE (toYear(date) >= 1990) AND (toYear(date) <= 2000)

┌────────avg(price)─┐
│ 85861.88784270117 │
└───────────────────┘

1 row in set. Elapsed: 0.702 sec. Processed 29.65 million rows, 1.44 GB (42.23 million rows/s., 2.05 GB/s.)

-– query on partitioned table

SELECT avg(price)
FROM uk_price_paid_year
FINAL
WHERE (toYear(date) >= 1990) AND (toYear(date) <= 2000)

┌────────avg(price)─┐
│ 85861.88784270117 │
└───────────────────┘

1 row in set. Elapsed: 0.492 sec. Processed 9.27 million rows, 443.09 MB (18.83 million rows/s., 900.24 MB/s.)

-— performance with do_not_merge_across_partitions_select_final = 1

SET do_not_merge_across_partitions_select_final = 1

SELECT avg(price)
FROM uk_price_paid_year
FINAL
WHERE (toYear(date) >= 1990) AND (toYear(date) <= 2000)

┌────────avg(price)─┐
│ 85861.88784270117 │
└───────────────────┘

1 row in set. Elapsed: 0.230 sec. Processed 7.62 million rows, 364.26 MB (33.12 million rows/s., 1.58 GB/s.)
```

如上所示，分区改善了性能，因为我们的查询只针对 10 个分区，减少了需要读取的数据。把查询时的去重限制在各分区内独立进行，进一步改善了性能。

## 结论

在这篇博客中，我们探索了用 Debezium 在 Postgres 和 ClickHouse 之间搬数据的拉取式 CDC 流水线的各个积木。这包括介绍如何在 Postgres 中跟踪变更、Debezium 以及 ReplacingMergeTree。这些概念可以组合成下面这条流水线。

![Final CDC schema.png](https://clickhouse.com/uploads/Final_CDC_schema_021b49888b.png)

![Postgres 的 WAL 经复制槽与 pgoutput 解码成有序变更流，Debezium 转成事件写入 Kafka，ClickHouse 用 ReplacingMergeTree 按 ORDER BY 去重。](/images/posts/clickhouse/blog-0301-clickhouse-postgresql-change-data-capture-cdc-part-1/01-flow.svg)

在系列的下一篇中，我们将为一个测试数据集构建可运行的流水线，重点讲保证各组件正确交互的重要配置项。敬请期待。

> 💡 **译注**：为什么复制槽的顺序保证是整套 CDC 能成立的隐含前提？`ReplacingMergeTree` 只按 `ORDER BY` 去重并保留最大 `version`，它并不理解"事件发生的先后"——顺序信息完全来自 `version` 列。而 `version` 又必须由 Debezium 从 Postgres 的 LSN（或事务提交时间）推导出来。一旦同一行的事件乱序到达 ClickHouse，去重逻辑拿到的就是"版本最高的那条"，而不是"最后发生的那条"。再加上删除行清理（`OPTIMIZE FINAL CLEANUP`）是异步的、且可能发生在乱序 update 之前，就会永久丢掉本应保留的更新。这也解释了为什么 Debezium 默认只用单个 Kafka 分区：它牺牲并行度换取按键有序，而按键有序正是去重的正确性来源。

## 总结

- **这套 CDC 的核心不是"同步数据"，而是"用不可变插入模拟可变状态"**。`ReplacingMergeTree(version, deleted)` 靠 `ORDER BY` 判重、靠 `version` 取最新、靠 `deleted` 表达删除，把 update/delete 全部转成 append。理解了这一点，后面所有约束（version 单调、ORDER BY 不可变、按序投递）都是它的直接推论。
- **`ORDER BY` 的列必须同时满足两个互相拉扯的要求**：能唯一标识一行（所以要含 Postgres 主键），且永不改变（所以主键通常追加到末尾而不是放在开头）；同时还要按基数递增排列以服务查询。这三条一起决定了 `ORDER BY` 的最终形状。可以额外声明更短的 `PRIMARY KEY` 来把主键列排除出常驻内存的稀疏索引。
- **删除是这套方案最脆弱的地方**。默认 `clean_deleted_rows=Never` 意味着删除行会一直累积；改成 `Always` 在 23.5 有删错行的[已知问题](https://github.com/ClickHouse/ClickHouse/issues/50346)。现实做法是定期 `OPTIMIZE FINAL CLEANUP`，但它是 I/O 密集且需要"变更静默期"的操作。这就是为什么作者把适用范围限定在删除比例 < 10% 的表。
- **正确性必须靠 `FINAL` 换来，而 `FINAL` 很贵**。同一个 `avg(price)` 查询，不加 FINAL 0.033 秒但结果偏低，加了 FINAL 0.725 秒才正确（超过 20 倍差距），原因是 FINAL 下 PREWHERE 优化不会被应用。用子查询先把主键值缩小、再在外层 `FINAL`，能拿回一部分性能（0.287 秒），代价是 SQL 变复杂。
- **分区是 FINAL 性能的第二个杠杆**。只要分区键对一行不变，对同一行的更新就会落到同一分区，此时 `do_not_merge_across_partitions_select_final=1` 可以把去重限制在各分区内独立进行：示例里 0.492 秒 → 0.230 秒，扫描行数从 927 万降到 762 万。
- 一句话概括：这套流水线适合"删除少、`ORDER BY` 稳定、事件能按行有序"的表；不满足任何一条，就该考虑托管方案（如 ClickPipes 的 Postgres CDC）而不是自己拼 Debezium + Kafka。
