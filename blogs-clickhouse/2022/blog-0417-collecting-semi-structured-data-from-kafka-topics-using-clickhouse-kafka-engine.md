# 用 ClickHouse Kafka Engine 从 Kafka Topic 采集半结构化数据

> 原文标题：Collecting Semi-structured Data from Kafka Topics Using ClickHouse Kafka Engine
> 原文链接：https://clickhouse.com/blog/collecting-semi-structured-data-from-kafka-topics-using-clickhouse-kafka-engine
> 发布日期：2022-07-11
> 原文作者：Marijan Ralasic

---

## 核心要点

- Superology 用 **Google Protobuf** 序列化批量事件，一条 message 里可以打包多个事件与事件类型；数据结构会变，所以用 **oneof 字段**承载动态属性，保证同一时刻只有一个分支被设置。
- ClickHouse 内置的 [Kafka engine](https://clickhouse.tech/docs/en/engines/table-engines/integrations/kafka/) 支持 [Protobuf](https://clickhouse.com/docs/en/interfaces/formats/#protobuf) 输入格式，该格式**需要外部 schema 文件**，且 schema 会在查询之间被缓存；ClickHouse 会自动跟踪已投递的消息，同一个 group 里每条消息只被计入一次。
- schema 演进策略是**只增不改**：只允许新增字段，绝不修改已有字段，从而保证向后兼容；新增列用 `ALTER TABLE ... ADD COLUMN` 完成，废弃字段则把 proto 里对应的字段标为 deprecated、并给 origin 表的列加注释，历史数据保持完整。
- 数据先在本地磁盘保存一段时间，再通过**分层存储（tiered storage）**下沉到 S3。
- origin 表之上用 **materialized view** 做过滤与转换：按 oneof 里的具体事件类型筛出想分析的行为（比如页面点击），同时保留对特定事件或流消息的回溯能力，便于排查与深度分析。
- 实验能力靠 ClickHouse 的内置统计函数（`welchTTest`、`mannWhitneyUTest` 等）加架构优势，支撑计算代价更高的**贝叶斯 A/B 测试**流程。

## 导读

这是一篇来自 Superology 数据架构师 Marijan Ralasic 的客座文章，讲的是「Kafka 里躺着半结构化的 Protobuf 事件流，怎么把它变成可查询的宽表」这个很具体的问题。文章的答案不复杂：用 ClickHouse 内置的 Kafka engine 直接把 topic 当表读，用 external schema 解析 Protobuf，落进 origin 表，再用 materialized view 逐层变换成聚合视图。真正值得借鉴的是它给出的**演进策略**——只加字段、用 `oneof` 承载变化、废弃字段靠注释保留——这套办法让一个每天在变的埋点 schema 不必停机重构。如果你正在纠结「要不要先落一个数据湖再进 OLAP」，这篇提供了一个更省事但边界明确的选项。

---

_我们欢迎 [Superology](https://superology.com/) 的数据架构师 Marijan Ralasic 作为客座作者来到我们的博客。请继续阅读，了解 Superology 如何把 ClickHouse 与 Kafka 搭配使用，为面向客户的定量数据提供动力。_

Superology 是一家经验丰富的产品科技公司。自 2012 年以来，我们一直在体育博彩行业创新。2017 年被 Superbet 集团收购后，我们成为该行业的领先力量之一。今天，我们的平台被数十万人使用，每天处理数百万笔交易。为了满足用户需求、达成业务目标，我们在各个层级的工作中都采用数据驱动的做法。

我们重视个人成长，如同重视公司成长。这就是为什么我们不遵循传统的企业模式，而是赋权员工发挥才干、端到端地拥有自己的工作。

## 采集客户定量数据

定量数据是企业可以轻松计数或度量的东西：具体、不带偏见的数据点。Superology 用定量数据来制作报表、用统计工具分析它，并构建随机化实验流程。从 Superology 的视角看，定量数据包括以下指标：App 或站点的访问次数、客户在特定页面的点击、社交板块中的评论数与关注者数，以及各种转化事件与跳出率。我们用这些数据来改进客户体验，提升应用的满意度与实用性。我们希望为那些想看体育统计数据、参与社交互动、总体上享受体育娱乐产业的人，提供最好的体验。

![example4.webp](https://clickhouse.com/uploads/example4_b9b3be0d41.webp)

## Google protobuf

为了采集这些数据，我们使用 Google protocol buffers。Protocol Buffers（Protobuf）是一种免费、开源、跨平台的数据格式，用于序列化结构化数据。这套方法包含一个接口描述语言，用来描述某些数据的结构，以及一个程序：它根据这份描述生成源代码，用来生成或解析表示结构化数据的字节流。由于我们采集的数据在结构上可能变化，我们决定用 oneof 字段来处理动态属性，并规定在一个 message 里只能设置一组字段中的一个。我们的数据是批量序列化的，因此一条 protobuf message 可以包含多个事件和事件类型。下面是我们使用的 proto schema 示例。

```
syntax = "proto3";
import "google/protobuf/wrappers.proto";

// This is base event for analytics
message BaseMessage {
  string id = 1;
  oneof Events {
    Event1 event_1 = 101;
    Event2 event_2 = 201;
    Event3_SubEvent1 event_subevent_1 = 301;
    Event3_SubEvent2 event_subevent_2 = 302;
…
    Event4 event_4 = 401;
…
  };
  string event_type = 3;
  string session_id = 4;
  bool gdpr_accepted = 5;
}
message Event1 {

}
message Event2 {
  bool property1 = 1;
}
message Event3_SubEvent1 {
  string property1 = 1;
  string property2 = 2;
…
}
message Event3_SubEvent2 {
  string property1 = 1;
  string property2 = 2;
…
}
message Event4 {
 google.protobuf.FloatValue property1 = 1;
}
}
```

## ClickHouse Kafka Engine 与 Protocol Buffers

ClickHouse 内置了 Kafka 连接器，即 [Kafka engine](https://clickhouse.tech/docs/en/engines/table-engines/integrations/kafka/)，而 ClickHouse 实现的输入类型之一就是 [Protobuf](https://clickhouse.com/docs/en/interfaces/formats/#protobuf)。这个格式需要一份外部的 format schema，并且要注意 schema 会在查询之间被缓存。使用给定的 protobuf schema，ClickHouse 会自动跟踪已投递的消息，因此同一个 group 里的每条消息只会被计数一次。快而可靠正是我们在找的方案，ClickHouse 做到了。我们的 ClickHouse 部署允许我们轻松地横向和纵向扩展。每一条被生产出来的消息都会被摄取进我们的「大」origin 表，而在这里 ClickHouse 的列式结构为我们提供了极好的可扩展性。由于数据容易发生变化，我们确实允许对 proto schema 做改动，但我们只允许添加新字段、扩展 schema。这样一来，我们可以确定自己始终向后兼容。往 origin 表里加列/字段极其简单，用 `ALTER TABLE ... ADD COLUMN` 即可。如果我们想停止使用某个属性，就在 protoscheme 里把对应字段标记为 deprecated，并在 origin 表里给那一列加上「已废弃」的注释。这样我们既保持历史数据完整，摄取也照常进行。数据在我们的磁盘上保留一段时间，之后通过分层存储发送到 S3。

![clikstream_architecture_clickhouse_layer.webp](https://clickhouse.com/uploads/clikstream_architecture_clickhouse_layer_9493dae679.webp)

## 过滤与转换我们的数据

origin 表通过 materialized view 进一步扩展，并把我们真正想分析的数据过滤出来。我们利用 oneof 字段里定义的事件来过滤数据，从而让这个视图只呈现客户行为的某个特定切面，比如页面点击。借助过滤选项，我们保留了对特定事件或流消息的回溯能力，这给了我们更多调试与深度分析的选项。最后，我们按需求对数据做变换，从而支持漏斗分析、客户分群等不同视角。最终的变换是特定行为的聚合视图，它会作为报表看板上的某个数值呈现出来。

{{< figure src="/images/posts/clickhouse/blog-0417-collecting-semi-structured-data-from-kafka-topics-using-clickhouse-kafka-engine/01-flow.svg" caption="Superology 的采集链路：Protobuf 批量事件写入 Kafka，Kafka engine 表按外部 schema 解析后落进 origin 表，再经 materialized view 过滤与逐层聚合，最终成为看板上的数值；origin 表的数据分层下沉到 S3。" >}}

## 实验

我们不只用这些数据做报表，还在上面做大量研究。ClickHouse 在管理 AB 测试和其他实验方面帮了我们很多，不仅因为它内置的统计函数，比如 `welchTTest`、`mannWhitneyUTest` 以及其他有用的函数，也因为它让我们能借 ClickHouse 的架构更轻松、更高效地做 AB 测试。我们经常使用[贝叶斯 A/B 测试](https://arxiv.org/pdf/2003.02769.pdf)方法来支撑业务决策。这些方法比传统方法计算代价更高，但 ClickHouse 加它丰富的统计函数集，让我们得以构建一套工作流，做出快速、可解释且准确的决策。

> 💡 **译注**：为什么贝叶斯方法需要 ClickHouse 这类引擎？因为贝叶斯 A/B 测试不是算一个 p 值就结束，而是要对每个变体做后验采样（常见做法是蒙特卡洛，几千到几万次抽样），再比较两个分布。这个代价随「样本量 × 变体数 × 抽样次数」一起涨，在行式数据库上几乎不可行。放在 ClickHouse 里，可以把后验所需的每次曝光/转化预聚合成「每个变体的成功数与总数」，让昂贵的部分只在几十行的聚合结果上跑，而不是在几亿行原始事件上跑。

## 未来

我们计划把 ClickHouse 架构与 MindsDB 结合，从而在数据库层面构建机器学习架构。此外，我们计划把 ClickHouse 的转换结果推回 Kafka 流，让我们能在下游应用中使用这些数据，并丰富其他数据流。我们期待 JSON 数据类型等新特性的到来，也希望与 ClickHouse Inc. 保持长久而成功的关系。

## 总结

- **核心链路很短**：Kafka topic → Kafka engine 表（Protobuf + 外部 schema）→ origin 表 → materialized view → 聚合视图。没有额外的 ETL 集群，代价是把「解析」和「演进」的责任压到了数据库侧。
- **`oneof` 是应对半结构化数据的实用手段**：一条消息只允许一个分支生效，既省空间又让「事件类型」显式化，后续按分支过滤比按 JSON key 猜类型更可靠。
- **只做加法是这套方案能长期活下去的关键**：只加字段、不改字段；废弃靠 proto 里的 deprecated 标记加列注释。这保证了新旧数据能共存于同一张表，也避免了下游视图跟着 schema 一起改。
- **要注意 Protobuf 格式的 schema 会被缓存**：这意味着改了 schema 之后需要关注消费端何时重新加载，否则可能用旧 schema 去解析新消息。
- **分层存储把热/冷分开**：本地磁盘只放最近一段时间的数据，其余下沉到 S3，是控制成本最直接的手段。
- 需要留意的边界：这套做法把 schema 变更的纪律责任完全交给了生产者——一旦有人违反「只加不改」，历史数据就会在解析时出错。另外文章没有给出具体的表引擎参数、materialized view 定义与吞吐数字，无法据此复现性能。
