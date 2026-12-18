# OpenMeter：由 ClickHouse Cloud 驱动的实时用量计费

> 原文标题：OpenMeter: Real-time usage-based billing powered by ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/openmeter-real-time-usage-based-billing-powered-by-clickhouse-cloud
> 发布日期：2024-06-12
> 原文作者：Peter Marton, CEO and Co-Founder of OpenMeter

---

## 核心要点

- OpenMeter 是一个开源的实时计量与计费平台，帮助 AI 与云厂商落地按用量定价，其计量系统建在 **ClickHouse Cloud** 之上，目标吞吐是**每秒数百万条**可计费事件。
- 旧架构是 **Kafka + ksqlDB + Postgres**：ksqlDB 不支持集群化，只能手工分片、跑多个独立实例，资源消耗大且运维复杂。
- 新架构只用三件套：**Kafka** 做事件缓冲与背压管理，改造过的 **ClickHouse Kafka Connect Sink** 做事件去重，**物化视图 + AggregatingMergeTree** 把原始事件转成一分钟滚动窗口并长期存储。
- 计量数据与可观测性指标有本质差异：**不能在采集时采样，也不能过一段时间就降精度汇总**，因为计费要精确到每一条事件。
- 数据要经过采集、清洗、统一到相同的**一分钟 tumbling window**、去重，并长期保留。
- Kafka topic 按**每个客户分区**是去重与批处理设计里的关键细节。

## 导读

这是 ClickHouse 旧金山 meetup 上一场分享的纪要，主讲人是 OpenMeter 的 CEO 兼联合创始人 Peter Marton。它回答的问题很具体：要做按用量计费，为什么不直接用 Postgres 加流处理，而要在中间插一个 ClickHouse。文章交代了 OpenMeter 的业务背景（AI 公司需要实时执行用量上限）、旧架构在 ksqlDB 上的具体痛点，以及新架构里三个组件各自负责什么。篇幅不长，但对正在设计计量或计费链路的团队来说，它把「哪一步必须精确、哪一步可以近似」这条界线画得很清楚。

---

我们很高兴听到 OpenMeter 的 CEO 兼联合创始人 Peter Marton 在[最近一次 ClickHouse 旧金山 meetup](https://clickhouse.com/videos/kafka-and-clickhouse) 上分享他们公司的数据摄取方案，重点是他们的 Kafka + ClickHouse 架构。

[OpenMeter](https://openmeter.io) 帮助 AI 与云公司采用按用量定价的模式。为了满足 AI 业务的需求、支撑用量上限执行这类实时场景，OpenMeter 团队打造了一套可扩展、健壮的计量系统，能够处理每秒数百万条可计费事件，底层建在 ClickHouse Cloud 之上。今天，按用量定价与计费对许多云基础设施、开发者工具和 AI SaaS 服务来说都是关键能力。然而很多采用这种模式的公司都会在两点上遇到挑战：一是保证计量精确以支撑准确计费，二是向用户提供实时的用量反馈。

Peter 把自己的可观测性与基础设施背景视为 OpenMeter 这个想法的源头。在 Stripe 工作期间，他意识到从基础设施组件收集用量数据很难，因为缺少标准化的计量方式。高质量的数据是必需的，但收集、聚合和分析用量既费时又费力。随着 AI 与按用量定价模式的普及，计量已经成为支撑计费、成本与收入运营的关键环节。这个认知促成了 OpenMeter 的诞生——一个提供实时计量与计费解决方案的开源平台。

![openmeter-1.png](https://clickhouse.com/uploads/openmeter_1_81d9284eab.png)

旧金山 meetup 上的这场演讲探讨了计量的一些挑战。数据需要被收集、清洗、统一到相同的一分钟「滚动窗口」（tumbling window）、去重，并长期保留。与 DevOps 采集的可观测性指标不同，这些数据不能在摄取时采样，也不能过一段时间就降精度汇总。

在 ClickHouse 之前，OpenMeter 的架构昂贵且难以维护，尤其是在平台用户数增长之后。那套架构用 Kafka 做事件流，用 ksqlDB 聚合到一分钟滚动窗口，用 Postgres 存储预聚合后的事件。这个方案有不少问题——主要源于 ksqlDB 不支持集群化，团队只能手工分片、运行多个独立的 ksqlDB 实例，既消耗资源，运维也复杂。

对于新架构，健壮且可扩展的计量事件采集被确定为一项关键需求；而在此之上做查询时的快速聚合同样关键——对面向客户的仪表盘来说，用户想实时看到用量对成本的影响。

OpenMeter 最终确定的技术架构是：用 Kafka 做事件缓冲与背压管理，用改造过的 [ClickHouse Kafka Connect Sink](https://github.com/ClickHouse/clickhouse-kafka-connect) 处理事件去重，用 ClickHouse [物化视图](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)配合 [AggregatingMergeTree 表引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree)把原始事件转成滚动窗口，同时承担长期的分析数据存储。Peter 还讲了去重与批量数据处理中的一些细节，并强调要把 Kafka topic 按每个客户分区。

![HIW_light_b.png](https://clickhouse.com/uploads/HIW_light_b_71514fc939.png)

总的来说，这场演讲非常有用地展示了 OpenMeter 如何应对高吞吐计量事件摄取中的几个关键挑战，也展示了他们如何借助 Kafka 与 ClickHouse 绕过障碍、优化架构。他们现在拥有了一套健壮的数据库摄取架构，适合其实时分析场景，也帮助他们满足客户不断变化的需求。

> 💡 **译注**：为什么计量数据不能像可观测性指标那样采样和降精度？因为一条被丢掉的事件对应的就是一份没被计费的钱。可观测性指标丢一点还能看出趋势，计费用的采样则直接等于收入漏损和账单争议。这也是为什么整套架构的重心放在「去重」而不是「采样」上：Kafka 按客户分区，保证了同一个客户的同一类事件落在同一个分区、按顺序被消费，去重才有确定的边界；而 `AggregatingMergeTree` 配上物化视图，则让「一分钟窗口」这类聚合在写入时就完成，避免查询时再扫全量原始事件。

---

## 总结

- **计费的约束与监控不同：精度不可妥协。**不能采样、不能降精度汇总，每一条事件都要能落到账单上。这条约束决定了整条链路必须为「不丢、不重」设计，而不是为「大致准确」设计。
- **ksqlDB 的短板是运维性的，不是功能性的。**它不支持集群化，于是团队只能手工分片并维护多个独立实例——随着客户增长，这套东西的成本会以实例数量线性上升，最终把工程时间吃光。
- **三个组件各有明确分工。**Kafka 负责缓冲与背压（挡住在流量尖峰时的写入压力），改造过的 Kafka Connect Sink 负责去重（在进入数据库前解决重复），`AggregatingMergeTree` 加物化视图负责窗口聚合与长期存储。把职责切开，才可能各自替换而不影响全局。
- **按客户分区是去重的前提。**同一客户的同类事件路由到同一分区，去重逻辑才有一个确定的、可重放的范围；否则跨分区的重复只能靠全表比对，代价高且容易出现竞态。
- 对准备自建计量的团队，这篇文章的实用价值在于它给了一条最小可行路径：Kafka + ClickHouse 两个成熟组件，加上一个去重用的 sink，就能覆盖采集到聚合的全部环节，剩下的是业务口径问题。
