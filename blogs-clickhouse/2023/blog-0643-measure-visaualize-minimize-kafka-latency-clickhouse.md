# Kafka、延迟与你：用 Kafka + ClickHouse 把延迟压到最低

> 原文标题：Kafka, Latency, and You: Minimizing Latency with Kafka & ClickHouse
> 原文链接：https://clickhouse.com/blog/measure-visaualize-minimize-kafka-latency-clickhouse
> 发布日期：2023-09-07

---

## 核心要点

- 延迟要先能量、再能看、最后才谈优化：用 Kafka 的 Single Message Transform（SMT）在管道各段打时间戳，再用 ClickHouse 的 `DEFAULT now()` 记录落行时刻，两相比较就能定位延迟发生在哪一段。
- 一条 `SELECT` 按分钟聚合 `median` / `p75` / `p95` 就能画出趋势图；文中示例里延迟缓慢爬升的画面本身就是最有力的告警。
- Kafka → Kafka Connect 段的主要旋钮是抓取与批量（`consumer.fetch.min.bytes`、`consumer.fetch.max.bytes`、`consumer.fetch.max.wait.ms`）、poll 上限（默认 500 条）和分区/任务数；分区越多不一定越好。
- ClickHouse 喜欢批量：建议每次插入至少 1,000 行，理想区间是 10,000–100,000 行；太碎的小插入会撞上 "Too Many Parts"。
- Kafka Connect → ClickHouse Cloud 段还有三个变量：实例休眠（需调大 idle timeout）、实例规格、以及同步 vs 异步插入——异步更快但最多只保证 at-least-once。
- 结论不是「消灭延迟」，而是先定义可接受的延迟边界（最好写进 SLA），再在硬件/软件/网络三层约束下把它稳住。

## 导读

这篇是 ClickHouse 官方对社区提问的一次系统性回答：官方 Kafka Connector 上线、Confluent Cloud 支持之后，很多人跑来问「怎么测量和降低 Kafka 到 ClickHouse Cloud 的延迟」。文章先把 Kafka 与 ClickHouse 的连接链路拆成三段独立的网络边界，然后给出测量手段（SMT 打时间戳 + `now()` 默认列）、可视化查询（按分钟算中位数和分位数），最后逐段列出可调的配置项。读完你会得到两条有用的东西：一套可以直接抄的延迟观测 SQL，以及一张「哪一段慢该拧哪个旋钮」的对照表。

---

## 引言

ClickHouse 的很多博客选题都来自社区互动，比如我们的[公开 Slack 频道](https://clickhouse.com/slack)。随着我们[官方 Kafka Connector](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once)的发布，以及它在 [Confluent Cloud 中的支持](https://clickhouse.com/blog/real-time-event-streaming-with-kafka-connect-confluent-cloud-clickhouse)，陆续有人来问：用 Kafka 往 ClickHouse Cloud 传数据时，怎么测量和缓解延迟？这是个值得展开的话题，所以我们把它写成这篇博客来回答——开始吧。

## Kafka Connector 是怎么工作的？

先说清楚 Kafka 与 ClickHouse 之间的连接是怎么建立的（以及我们的 connector 处在哪个位置）。一张示例数据流图大概长这样：

![kafka_clickhouse_flow.png](https://clickhouse.com/uploads/kafka_clickhouse_flow_0cfec94deb.png)

本质上，producer 把数据写入 topic（A），"Kafka Connect" 通过轮询把数据取出并交给 connector（B），connector 再把记录推给 ClickHouse（C）。在上图里，A 与 B 是分离的，B 与 C 也是分离的——三个彼此独立的系统，之间靠网络连接。

实现方式当然可以千差万别，但这里我们先按最宽泛的部署形态来讲，以便覆盖尽可能多的情况——如果你的部署里没有某个组件，跳过对应的部分就行。

## 什么是延迟？

这听起来是废话，但值得重复：在这个语境下，延迟是数据从 A 点传到 B 点所花的时间。它由多个因素造成，最常见的三类是硬件、软件和网络。

硬件因素通常是物理限制——虚拟机规格、处理器速度等等。这部分留给读者自行解决，我们专注于 Connector 自身可控的变量。

软件因素更多是设计限制而非物理问题——线程数、数据结构、配置项等等。这类最普遍，也是本篇主要讨论的对象。

网络因素通常是节点之间的物理网络、虚拟机之间的虚拟连接、客户端到服务器的距离等等。

## 什么时候该关心延迟？

在讲**怎么做**之前，有必要先简单说说**什么时候**和**为什么**：「我为什么要关心延迟？什么时候延迟才算问题？」

你的用例你才是专家，但我们要提醒一句：不要对延迟设定不切实际的期望。人很容易过度执着于延迟上的微小差异——而这些差异不太可能有显著的业务影响——以至于一秒钟的偏差就触发告警。请记住，在网络分布式环境里必然存在一定量的延迟；任务的重点是在可能的时机和位置上缓解、稳定它，而不是彻底消灭它。理想情况下，你能确定什么是可接受的延迟，并保证它维持在既定边界内——最好有一条 SLA 兜着。

同样，不同用例对延迟的容忍度差别很大——如果你是每周对数据做一次分析，那能容忍的延迟远高于实时分析。即使是实时分析，「实时」到底指什么也需要你自己定义——再说一次，你的用例你才是专家；只要记住硬件/软件/网络都有各自的限制。

## 怎么测量延迟？

要判断你的 Kafka 管道是否存在延迟问题，首先得能测出来。

最简单的做法是在 Kafka 管道的各个位置给消息追加时间戳。之后把这些时间戳拿来比较、做可视化，就能看出可能的瓶颈步骤。

我们见过一种非常有效的实现方式（注 1），是使用 [single message transformers](https://docs.confluent.io/platform/current/connect/transforms/overview.html)：

![message_transform.png](https://clickhouse.com/uploads/message_transform_98ad734849.png)

*注 1：还有别的选择，比如 JMX，但我们发现 SMT 已经够用——效果因人而异。*

这个 transform 会取出几个开箱即用的字段（Offset、Partition、Timestamp、Topic）并加进对象里，让 connector 把它们传给 ClickHouse，而无需改动消息的 producer。这个 transformer 可以配置在不同的步骤上运行，从而让你把延迟归因到处理管道上的具体环节。

![kafka_data_transformed.png](https://clickhouse.com/uploads/kafka_data_transformed_5674bc6163.png)

上面的 transform 让我们能识别 Kafka 管道各阶段的时刻。我们还可以记录一条消息被插入 ClickHouse 成为一行的确切时刻，做法是用 `DEFAULT` 表达式生成插入时间戳，再与 transform 更早加上的时刻做比较：

```sql
CREATE TABLE data_testing
(
  `raw` String,
  `generationTimestamp` DateTime64(3),
  `insertTime` DateTime64(3) DEFAULT now()
)
ENGINE = MergeTree
ORDER BY insertTime
```

注意我们用的是 `DEFAULT now()`，这样时间由 ClickHouse 生成、而不是消息里自带——这正是插入时刻。

如果你的消息自带生成时间戳，你还可以跟踪：消息生成 <-> 写入 Kafka <-> 插入 ClickHouse 之间的耗时。

> 💡 **译注**：为什么用 `DEFAULT now()` 而不是在应用侧写时间？因为 `now()` 在 ClickHouse 服务端求值，落在「行真正被写入」的那一刻，从而把网络传输、connector 排队、批量攒批这些都算进差值里。如果用应用侧时间，你测到的是「应用以为的写入时间」，一旦连接器排队或重试，差值就会被低估。这也是为什么文中强调 `generationTimestamp` 与 `insertTime` 必须来自两个不同的时钟源。

## 怎么可视化延迟？

一种常见做法是用 ClickHouse Cloud 上 SQL Console 自带的内置表：

![sql-ui-kafka_increasing_latency.png](https://clickhouse.com/uploads/sql_ui_kafka_increasing_latency_08fc385a2b.png)

这张图的数据来自一条相当简单的查询，计算中位数、75 分位和 99 分位：

```sql
SELECT formatDateTime(insertTime, '%F %k:%i') as byMinutes,
    median(dateDiff('second', generationTimestamp, insertTime)) AS median,
    median(.75)(dateDiff('second', generationTimestamp, insertTime)) AS p_75,
    median(.95)(dateDiff('second', generationTimestamp, insertTime)) AS p_95
FROM default.kafka_data
WHERE insertTime > now() - interval 60 MINUTE
GROUP BY byMinutes
ORDER BY byMinutes ASCENDING
```

`insertTime` 来自前面提到的默认列（用 `now()` 的那个），`generationTimestamp` 则是我们生成数据时设置的列——你完全可以换成 transform 生成的 `kafkaField` 之类的字段。

注意：示例图中的数据显示延迟在缓慢上升，光看到这一点就足以提示可能存在问题了——这就是可视化的力量。

## 怎么处理延迟？

我们下面会讲几种处理延迟的方法，但请记住这不是穷举——你可能会发现别的方法更管用。如果确实如此，请告诉我们——信息越多，我们越能帮到其他人。

延迟可能出现在系统的多个环节。下面我们逐段看潜在原因。

### Kafka 与 Kafka Connect 之间的延迟

#### 抓取与批量大小

记录由 Kafka Connect 独立于 connector 抓取，你可以通过 **consumer.fetch.min.bytes** 和 **consumer.fetch.max.bytes** 调整。可以想见这里存在一个平衡：理想情况下你抓取的记录数要多于批量大小，这样才有足够的记录填满一个批次。你甚至可以调整抓取发生的频率——用 **consumer.fetch.max.wait.ms**：等待时间更长，抓取更有可能命中最大字节数（从而优化需要建立的连接数），尤其是在你发现消息产生频率并不高的时候。

同样地，在另一端，connector 收到的批次由轮询控制（默认 500）：

```
consumer.max.poll.records=[NUMBER OF RECORDS]
consumer.max.partition.fetch.bytes=[NUMBER OF RECORDS * RECORD SIZE IN BYTES]
```

不同的 Kafka Connect 部署调整方式不同——例如 Confluent 就推荐[他们自己的做法](https://docs.confluent.io/cloud/current/connectors/bring-your-connector/custom-connector-manage.html#override-configuration-properties)。

#### 分区数量

topic 的分区数会影响插入量和批量大小（可以想见，也会增加网络往返的频繁程度）。一百条消息分散在一百个分区上，影响要比集中在单个分区大，尤其是在任务/worker 数量既定的情况下。由于上述 poll 与 fetch 过程是**按任务**执行的（见下文），更多分区可能延长填满一个批次所需的时间（如果按下面的建议一个分区一个任务），从而可能抬高延迟。因此我们一般建议（在合理范围内）宁可分区少一些，而不是多一些，但这件事没有固定规则可依。

我们一般建议以相当大的批次插入数据，每次至少 1,000 行，理想区间是 10,000 到 100,000 行（详见我们的[最佳实践](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts)）。

#### 任务数量

在 Kafka Connect 里，task 是真正负责复制数据的 worker——我们见过这样的建议：任务数至少与分区数相等，以确保每条「通道」都能顺畅流动。

如果你想深入了解 Task，可以看 [Confluent 关于这个主题的文档](https://docs.confluent.io/platform/current/connect/index.html#tasks)。

#### Too Many Parts

我们遇到过 "Too Many Parts" 错误——ClickHouse 是为大批量（经过恰当攒批的）数据优化的，而不是为高频的小插入（经典的「碎而频繁」对「大而批量」之争）。插入是**按任务**处理的——每个任务负责把它那部分数据插进 ClickHouse——所以更多分区/任务并不总是更好。

{{< figure src="/images/posts/clickhouse/blog-0643-measure-visaualize-minimize-kafka-latency-clickhouse/01-flow.svg" caption="数据从 producer 经 topic、Kafka Connect 落到 ClickHouse，两段网络边界各有独立的抓取、攒批与确认逻辑，延迟要分段测量、分段调。" >}}

### Kafka Connect 与 ClickHouse Cloud 之间的延迟

#### 实例休眠

当服务上没有查询时，ClickHouse Cloud 会让实例休眠（以便替你省下 credit）。这意味着当插入和查询活动出现空档时，实例可能已被暂停。反过来，如果此时涌入新数据，实例被重新拉起的过程就会带来延迟。

如果这个延迟不可接受，用户可以按工作负载[调整空闲超时](https://clickhouse.com/docs/en/manage/scaling)——调大它，让较短的空闲期不触发休眠。

#### 实例规格

数据越多需要越多容量——尽管 ClickHouse 非常高效，这条普遍规律依然成立。ClickHouse Cloud 一般会替你处理扩缩容——详见[我们的文档](https://clickhouse.com/docs/en/about-us/cloud#clickhouse-cloud-benefits)。

#### 异步插入 vs 同步插入

默认情况下，我们的 connector 走同步插入——等确认之后再继续。从防数据丢失的角度这更安全，但由于每次插入都需要成功确认，它确实会引入一定延迟。

反过来，异步插入可以配置成提交数据就走、不等确认——[可能提升吞吐](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#fire-and-forget-return-behavior)。如果潜在的消息丢失不是问题（比如你做的消费者分析只需要一个总体量级，而不在乎具体某条记录），这可能是一条更快的路径。注意这种方式意味着[更低的持久性保证](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#default-return-behavior)，最多只提供 at-least-once 语义。

配置细节见我们的[文档](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)。

## 结语

这篇里我们讲了延迟——它在 Kafka 与 ClickHouse 架构里确实可能成为问题。我们不仅指出了延迟的成因和缓解方法，还先给出了一套简单的手段来测量和可视化它。

希望这对你的 ClickHouse 之旅有所帮助——后续还有更多内容。

---

## 总结

- **先测再调。** 没有时间戳就没有延迟数字。最小可用方案是：producer 侧不动，用 SMT 在 Kafka 管道各段塞入 Offset/Partition/Timestamp/Topic，ClickHouse 侧用 `DEFAULT now()` 记录落行时刻，两个时钟源相减即得端到端耗时。
- **可视化本身就是告警。** 一条 `GROUP BY` 分钟的 `median` / `p75` / `p95` 查询就足以看出「延迟在缓慢爬升」这种趋势性问题，不需要额外搭监控系统。
- **第一段（Kafka → Connect）的旋钮**：抓取的 min/max bytes 与 max wait、poll 记录数（默认 500）、分区数（宁少勿多）、任务数（至少等于分区数）。核心目标是让每次抓取都能填满一个批次。
- **第二段（Connect → ClickHouse）的旋钮**：实例休眠超时（默认可能让你误以为是延迟，其实是冷启动）、实例规格、同步 vs 异步插入（异步快但最多 at-least-once）。
- **批量是 ClickHouse 的硬约束**：每次插入至少 1,000 行，理想 10,000–100,000 行；否则 "Too Many Parts" 会让你在延迟之前先撞上写入失败。
- **别追求零延迟。** 分布式系统里延迟必然存在，正确做法是先定义可接受边界（最好写进 SLA），然后在这个边界内把它稳住，而不是被一两秒的抖动牵着走。
