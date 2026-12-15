# MessageBird 如何用 ClickHouse 监控数十亿条消息的投递

> 原文标题：How MessageBird Uses ClickHouse to Monitor the Delivery of Billions of Messages
> 原文链接：https://clickhouse.com/blog/how-messagebird-uses-clickhouse-to-monitor-the-delivery-of-billions-of-messages
> 发布日期：2023-07-27
> 原文作者：Elissa Weve

---

## 核心要点

- MessageBird 自 2017 年起用 ClickHouse 支撑实时分析，服务 29,000+ 客户的短信、通话与邮件投递监控
- 迁移到 ClickHouse Cloud 后，总成本下降约 60–70%，降本来自 SSD 转向 S3 的对象存储，以及维护开销的消除
- 存储从 SSD 换到 S3 后，Projection（预聚合投影）的存储成本大幅下降，原本昂贵的加速手段变得划算
- 同一个 ClickHouse 集群承载内部与对外两类负载，靠不同的 policy 和 quota 隔离超时与资源消耗
- 遇到数据量突增时，控制台扩容后约 20 分钟性能即恢复，而不是像自建时代那样升级为线上事故

## 导读

MessageBird 是一家云通信平台，每天处理海量消息，业务上强依赖低延迟的分析查询——既要给客户看用量与账单，也要给内部看短信投递质量。本文是他们在 2023 年分享的实践：为什么 2017 年从 MySQL 加 cron 的方案换到 ClickHouse，为什么后来又从自建迁到 ClickHouse Cloud。文章给出的关键数字是成本降低 60–70%、扩容恢复时间约 20 分钟，以及 Projections 在 S3 上重新变得可负担。读完能理解「实时分析型数据库 + 对象存储」这套组合在成本结构上到底改变了什么。

---

[MessageBird](https://messagebird.com/) 是一个云通信平台，通过无缝的、有上下文的对话把企业与客户连接起来。它为 29,000+ 客户处理数十亿条消息、通话和邮件，因此高度依赖数据驱动的洞察来维持高效运营。ClickHouse 作为健壮的分析型后端，自 2017 年起就是交付这些洞察的核心组件，支撑着短信投递性能监控、面向客户的仪表盘与 API 等功能。

## 实时分析：驱动面向客户的仪表盘与 API

在 MessageBird，ClickHouse 是公司[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)能力的关键部分。这套系统交付的实时数据直接驱动着面向客户的仪表盘和 API。ClickHouse 支撑高吞吐数据摄入与低响应时间的能力，意味着客户查询能被快速、准确地回答。

理解客户行为、并实时把客户需要的信息交给他们，对 MessageBird 至关重要。无论是用量统计、账单明细还是性能指标，由 ClickHouse 提供的数据都能立即呈现在终端用户面前，从而带动更多交互与更高的参与度。

正如 MessageBird 高级数据工程师 Javier Llorente 所解释的：「当你的场景正好落在那个交叉点上——需要在上巨大的数据集上做分析查询，同时又要求秒级响应——我认为 ClickHouse 真的是最好的方案之一。这正是 ClickHouse 对 MessageBird 而言特别合适的地方。」

## 性能监控：保障运营质量

性能监控对 MessageBird 至关重要。从他们由 ClickHouse 驱动的数据基础设施中取出的指标，让团队能够跟踪短信投递性能并及时发现异常。

ClickHouse 的多面性在同时支撑内部和外部用例时起到关键作用。在 MessageBird 内部，同一个 ClickHouse 集群被用于多种功能。为了保证最佳性能，他们按具体用例设置了不同的 policy 和 quota。Llorente 说：「虽然我们把同一个 ClickHouse 集群用于各种功能，但我们会根据用例配置不同的 policy 和 quota。这让我们可以控制查询超时时间，并有效地管理资源消耗。」

他们对 ClickHouse 的内部使用，让团队能够以接近实时的方式利用数据。正如 MessageBird 高级工程经理 Dennis van der Vliet 所解释的：「当客户反馈某个国家的消息投递有问题时，我们那套由 ClickHouse 驱动的工具就成了了解情况的首选。」

## MessageBird 借助 ClickHouse 的云上转型

MessageBird 于 2017 年首次采用 ClickHouse，起因是原先基于 MySQL 的自定义 cron 方案在可扩展性和延迟上遇到了瓶颈。为了进一步扩展服务、应对不断增长的数据量，MessageBird 又从自管理、本地部署的方案迁移到了 ClickHouse Cloud。这次转型的驱动因素是需要一套更具可扩展性、更有韧性、更高效的数据基础设施，但成本因素也起了相当大的作用。

迁移到 ClickHouse Cloud 带来了显著收益，其中包括从 SSD 存储转向更经济的 S3 存储所带来的可观成本节省。此外，由于 S3 的数据存储成本很低，在 ClickHouse 中使用 [Projection](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection) 也变得更具成本效益。

## ClickHouse Cloud 带来的成本效率

迁到 ClickHouse Cloud 之后，MessageBird 获得了显著的节省，成本下降约 60–70%。这部分节省不仅包括直接成本（例如自托管的费用），也包括与维护和基础设施管理相关的间接开销。以他们的经验看，迁移到 ClickHouse Cloud 在经济上非常划算。

## ClickHouse Cloud 的可扩展性与性能收益

除了成本节省，迁到 ClickHouse Cloud 还带来了可扩展性和性能上的大幅改善。最近就出现过一次情况：数据量增长引发了性能变慢的担忧。在云迁移之前，由于旧的自建方案扩展起来十分复杂，这种状况会升级成一次严重事故。但在 ClickHouse Cloud 上，解决起来非常直接。

van der Vliet 说：「它没有像在以前的自建环境里那样升级成事故——我只是打开电脑，在 ClickHouse Cloud 控制台里把服务扩容，然后告诉他们性能大概 20 分钟后就会改善。」

这个例子很好地说明了基于云的基础设施如何让 MessageBird 快速应对性能抖动，保证服务连续性。

## MessageBird 的 ClickHouse Cloud 架构

![MessageBird 架构图](https://clickhouse.com/uploads/Message_Bird_Architecture_8c3ab5570a.png)

MessageBird 在 ClickHouse Cloud 上的架构整合了若干现代云技术。数据摄入层包含一个 ingestion service，它借助运行在 Google Cloud Dataflow 上的 Apache Beam pipeline，把数据从 Google Pub/Sub 搬进 ClickHouse。用于 lookup 查询的数据存放在 BigTable 中，后者提供低延迟和高吞吐。MessageBird 还利用了 ClickHouse 的 CollapsingMergeTree 表引擎，确保查询到的始终是行的最新版本。

## ClickHouse 的优势：Projections

ClickHouse 的 [Projection](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection) 能够为常用的转换或聚合函数预存计算结果，从而加速查询。这一功能显著改善查询性能，对复杂的分析查询尤其如此——这类查询本来需要扫描大量数据，或执行代价高昂的运算。

> 💡 **译注**：Projection 的价值不只在「算得快」，而在于它把聚合的代价从**查询时**挪到了**写入时**。代价是同一份数据要按另一种排序键再存一份，所以存储成本会翻倍甚至更多。在自建 SSD 环境里每 GB 都很贵，这笔账常常算不过来；换成 S3 之后存储单价降了一个量级，Projection 从「奢侈品」变成「常规优化手段」——这也是为什么存储介质的选择会反过来改变建模策略。

随着迁移到 ClickHouse Cloud，Projection 对 MessageBird 来说变得更加划算。在自管理方案中依赖的是 SSD，为 Projection 维护额外存储会因每 GB 存储的高单价而变得昂贵。而迁到 ClickHouse Cloud、切换到 S3 存储之后，Projection 的成本已经低得多。

## 总结

- **选型逻辑**：MessageBird 2017 年从「MySQL + 自定义 cron」换成 ClickHouse，根因是原方案在数据量增长后同时撞上可扩展性和延迟两道墙；ClickHouse 解决的是「大结果集聚合 + 秒级响应」这个交叉需求。
- **成本结构**：迁到 ClickHouse Cloud 后总成本下降 60–70%，大头不只是自托管费用，还包括维护与基础设施管理的间接开销。
- **存储介质反过来影响建模**：SSD 换 S3 让 Projection 的额外存储变得便宜，于是预聚合从「负担不起」变成默认优化项。
- **多租户靠配置而非多集群**：同一个集群承载内部与对外负载，用不同的 policy 和 quota 控制查询超时与资源占用，避免互相打爆。
- **弹性是最大的运维收益**：数据量突增时控制台扩容约 20 分钟见效，把过去会升级为事故的场景压回到「一次操作」。
- **一个仍然要注意的边界**：CollapsingMergeTree 保证只查最新版本行，但这要求写入端严格遵守「先写 +1 再写 -1」的配对约定，否则旧行会残留。

一句话概括：ClickHouse 提供的是查询引擎，ClickHouse Cloud 提供的是「让这套引擎的存储经济学成立」的那一层。
