# Adevinta 用 ClickHouse Cloud 为旗下多个市场提供实时分析

> 原文标题：Serving Real-Time Analytics Across Marketplaces at Adevinta with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/serving-real-time-analytics-across-marketplaces-at-adevinta
> 发布日期：2023-04-24

---

## 核心要点

- Adevinta 在 11 个国家运营 25 个以上在线分类信息平台，需要一个集中式的分析仪表盘，实时监控卖家的广告、跟踪浏览/收藏/点赞等交互，SLA 要求响应时间 **小于 3 秒**。
- 现有生产负载为 **800 亿行 / 18 TB**；实测用单个 **200 亿行、20 TB** 的表、**22 QPS** 跑通了多市场场景，并额外用约 5 倍当前负载压过一遍。
- 成本对比：BigQuery 因按扫描字节计费而贵约 **2 倍**，Cloud Spanner 在相同测试负载下贵约 **6 倍**，ClickHouse Cloud 是最具性价比的选择。
- 选型硬要求包括：无需专职 SRE、schema 可演进、托管可弹性伸缩、云中立、低延迟高吞吐的 SQL 分析接口。
- 团队给出的两条落地建议：`ORDER BY` 键必须与查询访问模式严格对齐；用自己的真实生产数据和查询模式跑基准，不要只看通用 benchmark。

## 导读

这是一篇客户案例，回答的是「一个跨 11 国、25 个以上市场的分类信息平台，怎么给卖家做实时分析仪表盘」。Adevinta 之前自建 ClickHouse，把所有应用迁云时重新评估了 ClickHouse Cloud、Google BigQuery 和 Cloud Spanner 三家。结论是 ClickHouse Cloud 在满足小于 3 秒 SLA 的前提下成本最低，且「不需要专职 SRE」这一点是迁云的核心诉求。文章还给出了他们在 ORDER BY 键、基准测试方法上的经验，读完你能判断这类「中等查询量、超大分析负载」的场景该往哪个方向选型。

---

Adevinta 是领先的在线分类信息平台，在全球 11 个国家运营着 25 个以上平台。旗下知名品牌包括荷兰的 Marktplaats、德国的 Mobile.de 和法国的 Leboncoin，每月触达数亿人。这些平台做的都是「撮合」这件事——帮人们在自己的社区里找到想要的东西：一辆车、一套公寓、一张沙发，或者一份新工作。每一次连接、每一次找到，都在朝「让人们更多地分享、更少地浪费」的世界推进一步。

Adevinta 的使命是为线上买卖商品与服务提供最好的用户体验。为了实现这个目标，Adevinta 需要一个集中式的分析与仪表盘工具，用来监控卖家的广告、跟踪交互情况，并实时改善性能表现。在评估了 Google BigQuery、Cloud Spanner、ClickHouse Cloud 等多个云上数据库服务之后，他们认定 ClickHouse Cloud 是最具性价比的方案，既能在多个市场之间提供高性能，也能提供所需的扩展能力。

## 面向卖家的实时分析与仪表盘

Adevinta 的 Central Data Products 团队负责构建数据与机器学习（ML）产品，支撑旗下各个市场。他们的做法是：先聚焦某个市场的具体问题，设计出数据方案，随后再推广、扩展到其他市场。这带来了一个复杂挑战——他们必须持续考虑可复用性、可用性和可扩展性等方面。

为了满足卖家的需求，Adevinta 需要一个[面向用户的实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)与仪表盘方案，让卖家能实时监控自己的广告。这包括跟踪浏览、收藏和点赞，捕获市场里发生的每一次交互。

![Adevinta image1.png](https://clickhouse.com/uploads/Adevinta_image1_409e3b29ff.png)
_面向用户的性能仪表盘，实时向卖家展示其广告统计_

Apollo Ad-Growth（Central Data Product 旗下团队之一）的工程经理 Varun Krishnani 解释说：「我们需要一个能扩展的方案，同时还要能提供低延迟、高吞吐的面向终端用户的分析能力。」几年前 ClickHouse 就被选中用于[实时分析](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)，并以自管（self-managed）环境的方式落地。然而当 Adevinta 计划把所有应用迁上云时，团队重新评估了多种方案，以确定哪种最贴合他们的需求。

![Adevinta image 2.jpg](https://clickhouse.com/uploads/Adevinta_image_2_8a1904294d.jpg)
_Adevinta 的数据管道使用 Apache Beam Data Flow，运行在 Google DataFlow 上，并配合 Google Cloud Pub Sub 事件总线。数据通过一个 Java client 查询。_

## 迁移到云上

Adevinta 评估了多种云上数据库服务，包括 ClickHouse Cloud、Google BigQuery 和 Cloud Spanner。

他们的主要要求是：

- 成熟的数据库服务——性能好、效率高，具备索引、灾难恢复、备份与恢复等能力
- 运维复杂度低——不需要站点可靠性工程师（SRE），支持 schema 演进
- 托管服务，且易于扩展
- 云中立——加分项
- 易于部署和运维——管理界面（UI）、账单额度等
- 丰富的查询语言
- 低延迟、高吞吐场景，以 3 秒以内的响应时间作为服务等级协议（SLA）
- 当前生产负载——800 亿行（18 TB）
- 具备 SQL 接口的高分析型查询

在评估过程中，他们需要考虑到自身的典型负载形态。有些负载需要在海量数据上处理少量查询，专用产品在这方面很擅长；在光谱的另一端，传统数据库系统擅长在小数据量上处理大量查询。而 Adevinta 的分析负载本质上更偏分析型，每秒有数十到数百个请求，正好落在两者之间。

团队发现 ClickHouse 在他们这个具体场景里表现格外出色——性能好、云中立，而且比其他方案更省钱。相比之下，BigQuery 贵了 2 倍，原因是它的定价模型按扫描字节数计费；Cloud Spanner 在他们测试的负载下则贵了 6 倍。Adevinta 最终选择了 ClickHouse Cloud，因为它落在预算之内，并且在他们需求上的价值最高。

该方案在多个市场之间做过测试，达到每秒 22 次查询，使用的是单张 200 亿行、20 TB 的表。他们有信心 ClickHouse 同样面向未来——因为他们预期每秒查询率和数据量还会继续上升。

![Comparison - Cost excluded.png](https://clickhouse.com/uploads/Comparison_Cost_excluded_61be3e5bd5.png)

> 💡 **译注**：为什么「按扫描字节数计费」会让 BigQuery 贵出一倍，而列式存储 + 稀疏主键索引能让 ClickHouse 省下来？BigQuery 的计价基准是查询实际读取的字节数，而 Adevinta 这类负载是「几十到几百 QPS、每次只切一小片」的分析查询；只要没法把扫描范围裁剪到很小的区间，账单就直接跟着表的总字节数走。ClickHouse 的 `ORDER BY` 键同时是排序键和稀疏主键索引——每个 part 每 8192 行只有一条索引项，查询时能靠它跳过大段不相关的 granule，所以「切一小片」是真的只读那一小片。反过来看，这也解释了后面那条建议为什么重要：如果 `ORDER BY` 键跟查询的过滤条件对不上，索引就跳不过去，同样的查询会把整列读一遍，省钱效果立刻消失。

## 用 ClickHouse Cloud 提升分析性能与扩展性

对 Adevinta 来说，迁到 ClickHouse Cloud 的最大好处是不再需要维护自管环境。「我们的一个重要需求是不要任何专职的站点可靠性支持。如果你不用 ClickHouse Cloud，就没有发挥出 ClickHouse 的潜力。」Ad-Growth 团队这样评价。

Ad-Growth 团队还提到，ClickHouse 很适合把分析方案扩展到 Adevinta 内部的多个市场。「举例来说，想想做那些深度下钻分析，或者 AI 与 ML——数据已经是预先准备好的。ClickHouse 在易集成、把更多数据接入数据库实例这些方面帮了我们大忙。它极其简单，也极其灵活。各个市场不必再花时间去琢磨该用哪门技术来做这件事。」

Adevinta 用大约 5 倍于当前负载的压力测试了这套系统。他们给其他考虑 ClickHouse 的人的建议包括：让 `ORDER BY` 键与查询访问模式匹配，并确保两者紧密结合。此外，他们建议针对各自的负载分别跑基准，以便基于真实的生产数据和查询模式做出数据驱动的决策。他们还指出，ClickHouse 在被优化并针对已知查询访问模式预先配置好时效果最好。

据 Adevinta 说，与 ClickHouse 团队合作是一次正面的体验。

「总的来说，从接入到落地，跟 ClickHouse 合作是一段很有收获的经历。在复杂环境下推广这项技术时，支持团队给了非常出色的帮助。」Ad-Growth 团队表示。

Adevinta 用 ClickHouse Cloud 做实时分析的这段旅程，被证明成功地满足了他们实时监控广告、跟踪交互的需求。总体而言，ClickHouse Cloud 为 Adevinta 的在线分类信息业务提供了一套可靠、可扩展且高效的实时分析方案。

访问：[https://www.adevinta.com/](https://www.adevinta.com/)

## 延伸阅读

- [ClickHouse Benchmarks](https://clickhouse.com/blog/clickhouse-over-the-years-with-benchmarks)

## 总结

- **场景决定选型**：Adevinta 的负载是「每秒数十到数百个、每次切一片」的分析型查询，既不极端偏 OLTP 也不极端偏海量扫描，正好落在 ClickHouse 最擅长的区间。
- **成本差来自计费模型**：按扫描字节计费的 BigQuery 在同类负载下贵约 2 倍，Cloud Spanner 贵约 6 倍；换引擎之前先算清「每次查询实际读多少字节」。
- **省 SRE 是刚需，不是加分项**：团队把「不需要专职站点可靠性支持」列为迁云的核心诉求，托管形态本身就是价值的一部分。
- **`ORDER BY` 键是性能的地基**：它同时是排序键和稀疏主键索引，跟查询访问模式对不上时索引跳不过去，优化收益会整体失效。
- **基准要跑自己的数据**：通用 benchmark 只能筛掉明显不合适的方案，最终决策应当基于真实生产数据和真实查询模式。
- **留出扩展余量**：实测时用了约 5 倍当前负载，为查询率和数据量的增长提前验证。

一句话概括：Adevinta 用 ClickHouse Cloud 把「自管集群 + 迁云」两件事合成一件，以小于 3 秒的 SLA 支撑起 25 个以上市场的卖家实时仪表盘。
