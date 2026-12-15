# Lyft 如何用 ClickHouse Cloud 支撑批处理与实时分析

> 原文标题：How Lyft powers batch and real-time analytics with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/lyft-analytics-clickhouse-cloud
> 发布日期：2025-09-10
> 原文作者：ClickHouse

---

## 核心要点

- Lyft 把批处理与实时两条链路都放在 ClickHouse Cloud 上：每天读取超过 **450 TB** 数据、写入约 **4 TB**，平均每秒数百个查询，高峰期可达数千 QPS。
- 替换对象是 Apache Druid。2023 年 marketplace 团队先为特定场景引入 ClickHouse，随后公司层面评估将其作为 Druid 的替代品，从自建部署最终迁到托管服务。
- 批处理作业由一份 TOML 文件定义（源数据集、通常是 Trino SQL 的聚合逻辑、目标表的引擎/分区/投影/列定义），用 `s3` 表函数读 S3、写入临时表、再换入新 partition。
- 实时链路由 Apache Flink 担任处理层，从 Kafka 与 Kinesis 读事件；新方案用 Java 反射在运行时反序列化 protobuf 嵌套消息，不再需要把 IDL 手工搬进 ClickHouse 并持续保持同步。
- 迁移有真实的摩擦：`join` 表引擎不可用时改用 dictionaries，`ClickPipes` 尚在预览、基于 `Kafka` 表引擎的系统需要重做，旧版本加 ZooKeeper 也带来限制。

## 导读

这是一篇客户案例，讲 Lyft 为什么放弃 Apache Druid、把批处理与实时分析统一到 ClickHouse Cloud，以及两条摄取链路各自是怎么搭的。文章的落点不在功能清单，而在两个具体工程决定：批处理用「TOML 定义作业 + `s3` 表函数 + 换 partition」把 schema 变更变成可重复的例行工作；实时链路用 Java 反射消掉了 protobuf IDL 与表结构之间的手工同步。读者能拿到一套可对照的规模数字（450 TB/天读取、数千 QPS 峰值），也能看到迁移中真实踩到的坑——`join` 表引擎缺失、`ClickPipes` 未就绪、ZooKeeper 依赖——这些比成功叙事更有参考价值。

---

Lyft 的使命很简单：服务与连接。去年，这家网约车巨头在美国和加拿大为超过 4000 万人提供了 8 亿多次行程，既帮乘客到达目的地，也帮司机按自己的方式赚钱。

每一次行程背后都是一座数据大山。从实验分析、预测，到营销活动定向与 marketplace 健康度，Lyft 各团队都依赖快速、准确的洞察来做决策、改进服务、推动业务前进。

而像运送数百万人一样，把这洞察在规模化下交付出去是一项艰巨任务。Lyft 每天处理数百 TB 数据，既要支持深度的历史分析，也要支持对新鲜度极其敏感的实时决策。他们需要一个能同时兼顾两者、又不至于变成运维噩梦的分析系统。

在 [Open House](https://clickhouse.com/openhouse#video-lyft) 上，工程师 Jeana Choi 与 Ritesh Varyani 完整讲述了 Lyft 采用 [ClickHouse Cloud](https://clickhouse.com/cloud) 的决策过程，包括摄取管道的演进，以及 ClickHouse 如何给他们足够的性能与扩展性来满足 Lyft 不断增长的需求。

<iframe width="768" height="432" src="https://www.youtube.com/embed/DWkuhCBA7B4?si=hnwiT_BX8aGOBf-L" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
## 从 Druid 到 ClickHouse Cloud

多年来，Lyft 依赖 Apache Druid 对时序数据做快速、交互式分析。但随着系统越来越复杂、维护成本越来越高，采用率开始停滞：新团队接入需要陡峭的学习曲线，日常运维也越来越难以扩展。

2023 年，在 Lyft 的 marketplace 团队已经为某个特定用例采用了 ClickHouse 之后，公司开始[评估用 ClickHouse 替代 Druid](https://eng.lyft.com/druid-deprecation-and-clickhouse-adoption-at-lyft-120af37651fd)。"ClickHouse 最突出的因素之一是它的高性能，而这来自一系列因素的组合，例如列式数据存储与处理、数据压缩和索引，"Jeana 和 Ritesh 当时写道。

除了高性能，团队的测试还显示 ClickHouse 带来了几项明确优势：更简单的基础设施、更低的学习曲线、内置的数据去重、更低的运营成本，以及对专用引擎的支持。

"我们判断迁移到 ClickHouse 是更好的选择，"Jeana 说。

迁移从自建部署开始。但随着采用范围扩大、运维需求持续上升，Lyft 把分析负载迁到了 [ClickHouse Cloud](https://clickhouse.com/cloud)。今天，ClickHouse 的托管服务同时支撑批处理与实时两条管道：数据来自 S3（通过 Trino）、Kafka 和 Kinesis；查询则来自客户端应用、Grafana 这类可观测性工具、内部分析工具，以及 ClickHouse Cloud 的控制台 UI。

下图展示了 Lyft 如何用 ClickHouse Cloud 摄取、处理并查询数据：
![unnamed.png](https://clickhouse.com/uploads/unnamed_6e055a25a5.png)

"任何想快速上手玩一玩的人，我们都会大量使用控制台 UI，"Jeana 说。为了支撑安全且可扩展的访问，团队还实现了自动化的基于角色的权限：新用户自动以只读权限接入，需要更高权限的团队则通过内部工作流申请。这样既能快速开通，又符合 Lyft 的访问控制策略。

今天，Lyft 的分析系统平均每秒处理数百个查询，并且"在持续增长，峰值可达数千"，Jeana 说。它每天读取超过 450 TB 数据、写入约 4 TB，为 Lyft 内部团队提供的体验比过去那套基于 Druid 的系统更顺畅、更快速。

> 💡 **译注**：这里 450 TB 读、4 TB 写的不对称比例很关键——它说明这套系统的负载重心在「扫描」而不是「写入」，也就是典型的分析型负载。列式存储之所以能赢，正是因为一次查询只需读取命中的列，压缩后的列数据又能把 IO 量再压一个数量级；反过来，如果写入也达到同量级，瓶颈就会转移到 merge 与 part 管理上，那是另一套调优故事。

## 批处理摄取：支撑业务洞察

在 Open House 上，Jeana 讲解了 Lyft 分析平台的批处理摄取部分。它的核心是一套灵活、可重复的摄取流程，专为应对 schema 变更、大规模聚合和高效的长期存储而设计。

每个批处理摄取作业由一份 TOML 文件定义，其中指定源数据集、聚合逻辑（通常是一段 Trino SQL 查询），以及目标 ClickHouse 表应该怎么建——引擎类型、分区、投影、列定义等等。"这只是我们组织所有信息的一种很好的方式，"Jeana 说。作业按计划运行，自动把新数据写入 ClickHouse。"如果我们想改列或者别的什么，这个 cron 会自己算出来帮我们解决。"

下图展示了 Lyft 如何用 Trino 和 ClickHouse 的 S3 表函数摄取批处理数据：
![unnamed (1).png](https://clickhouse.com/uploads/unnamed_1_6d295496dd.png)

实际执行摄取时，团队用 ClickHouse 内置的 [s3 表函数](https://clickhouse.com/docs/sql-reference/table-functions/s3)从 S3 读数据，先装载到临时表，然后换入更新后的 partition。"用起来超级简单，想读哪个 S3 bucket 都行，"Jeana 说。

正如 Jeana 所解释的，Lyft 对批处理数据的主要用例是仪表盘。"我们的仪表盘使用数 TB 的历史 ClickHouse 数据来支撑业务洞察。能够在数年或数月的时间跨度上随意切分这些数据、很快看出关键趋势，这一点非常好。"

批处理摄取还帮 Lyft 高效利用资源。"对于并不需要实时性的负载，我们可以针对性地优化资源，"她补充道。

和任何迁移一样，转向 ClickHouse Cloud 并非没有挑战。团队在若干处与现有自研系统存在功能对齐问题，必须改造一些内部表结构来适配云上功能可用性的差异。例如，当 [join 表引擎](https://clickhouse.com/docs/engines/table-engines/special/join)不可用时，他们发现 [dictionaries](https://clickhouse.com/docs/sql-reference/dictionaries) 其实更适合他们那份相对静态的查找数据。

尽管有这些磕碰，结果是一套更具扩展性、更易维护的系统，可以轻松处理数 TB 的批处理数据。

> 💡 **译注**：`Join` 引擎把整张右表常驻内存、只适合小表，而且不参与主键索引；`Dictionary` 走的正是另一条路——它把数据缓存在内存里并支持多种布局（flat / hashed / complex_key_hashed 等），还有 `LIFETIME` 自动刷新。对「相对静态的查找数据」来说，dictionary 既能用 `dictGet` 直接取字段，又不必承担 JOIN 的执行开销，这就是为什么它在这里比 `Join` 引擎更合适。

## 实时摄取：支撑快速决策

批处理数据支撑战略洞察，实时分析则驱动 Lyft 的日常运营。在 Open House 上，Ritesh 分享了团队如何构建为速度、可靠性和规模化灵活性而设计的流式管道。

这套系统支持两个主要数据源——Kafka 与 Kinesis，它们驱动实验分析和预测等内部用例。两种情况下，Apache Flink 都担任处理层。Flink 作业反序列化事件，用 Lyft 集中的 protobuf IDL（接口定义语言）做字段富化，然后把数据发送到 ClickHouse Cloud。

下图勾勒了 Lyft 如何用 Flink 把 Kafka 与 Kinesis 的实时数据流进 ClickHouse Cloud：
![unnamed (2).png](https://clickhouse.com/uploads/unnamed_2_d5d0877368.png)

Ritesh 强调的一大演进是：不再需要手工把 protobuf schema 定义同步到 ClickHouse。"每一个事件、每一条消息，你都有一个集中的仓库来存放它，"他解释道。在旧方案里，工程师必须把那些 protobuf 定义手工复制进 ClickHouse 并保持同步。"那真是麻烦事"，尤其是遇到嵌套消息或频繁的 schema 更新时。

新方案利用 Java 反射，在运行时根据事件专属配置动态反序列化嵌套消息。这意味着不再需要手工摊平（flatten），即使 protobuf IDL 演进，ClickHouse 侧也能保持同步。

下面是一份示例配置，把 Kafka 事件映射到 ClickHouse 表，并带上反序列化与灰度发布规则：
![unnamed (3).png](https://clickhouse.com/uploads/unnamed_3_928ace8dbc.png)

这条实时管道支撑着各种各样的日常决策。实验团队用它近乎即时地评估处理效应；marketplace 团队依赖它跟踪供需；营销活动经理则利用实时信号现场调整定向。

同样地，迁到 ClickHouse Cloud 也不是毫无摩擦。Lyft 不得不重做围绕 [Kafka 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/kafka)构建的系统，因为当时 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 还在预览阶段、尚未完全可用于生产。运行较旧版本的 ClickHouse 并依赖 ZooKeeper 也带来了若干限制。此外团队还得调 batch size、改善数据新鲜度，并处理与 IDL 管道之间过紧的耦合。

这套技术栈仍在演进——"六个月后它还会是现在这个样子吗？大概不会，"Ritesh 说——但它已经成为 Lyft 数据驱动文化的基石。

> 💡 **译注**：用反射替代手工摊平的收益不只是省事。旧方案下 IDL 一旦改动，Flink 侧的映射代码和 ClickHouse 表结构必须同时改、同时上线，任何一侧滞后都会导致写入报错或字段错位；新方案把「结构」交给运行时的配置表，IDL 变更只需更新配置，这本质上是把编译期耦合改成了运行期绑定——代价是要在 Flink 侧承担反射开销，并保证配置本身被正确版本管理。

## Lyft 与 ClickHouse 的下一步

随着 ClickHouse 在 Lyft 内部采用范围不断扩大，Jeana、Ritesh 和他们的团队正专注于扩容以满足需求。近期的更新，例如改进的访问控制、[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)和自定义 batch size，正在帮他们为更高的流量和更重的负载做准备。

但更大的变化还在前面：与 Lyft 更广泛的数据平台做更深入的集成。"我们不想让 ClickHouse Cloud 停留在孤立的产品形态，"Ritesh 说。团队正在做端到端的数据完整性检查、新的数据发现工具，以及从离线数据集直接导出到 ClickHouse。这些工作共同的目标，是让这个平台在全公司范围内更易用、更有影响力。

回顾到目前为止与 ClickHouse 的进展，Ritesh 说有很多值得庆祝，未来还有更多。"这段旅程真的很有革命性，"他说。"我们期待继续合作。"

想进一步了解 ClickHouse、看看它如何提升你们团队数据操作的速度与扩展性？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **一套系统吃两种负载**：Lyft 用 ClickHouse Cloud 同时承载批处理（Trino + S3 + 换 partition）与实时（Flink + Kafka/Kinesis）两条链路，避免了为两种延迟需求各维护一套引擎。
- **规模数字可作为参照**：每天读 450 TB、写 4 TB，平均数百 QPS、峰值数千 QPS——这是「读远重于写」的分析型负载画像，也是列式存储与压缩发挥价值的前提。
- **批处理的秘诀在于可重复**：用 TOML 声明式描述作业、用 `s3` 表函数读对象存储、用换 partition 完成原子更新，把 schema 变更变成例行工作而不是一次性脚本。
- **实时链路的真正负担在 schema 同步**：手工摊平 protobuf 嵌套结构是长期痛点，改用 Java 反射 + 事件级配置后，IDL 演进不再需要双端同时改代码。
- **迁移的坑往往来自功能可用性差异**：`Join` 引擎缺失要换 dictionary，`ClickPipes` 未就绪要重做 `Kafka` 表引擎方案，旧版本 + ZooKeeper 又添限制。评估托管服务时，把这些差异提前列成清单比看性能基准更有用。
