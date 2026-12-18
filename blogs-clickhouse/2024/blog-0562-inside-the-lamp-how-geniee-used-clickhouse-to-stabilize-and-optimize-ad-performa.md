# 神灯之内：GENIEE 如何用 ClickHouse 稳定并优化广告效果报表

> 原文标题：Inside the lamp: How GENIEE used ClickHouse to stabilize and optimize ad performance reporting
> 原文链接：https://clickhouse.com/blog/inside-the-lamp-how-geniee-used-clickhouse-to-stabilize-and-optimize-ad-performance-reporting
> 发布日期：2024-10-03

---

## 核心要点

- GENIEE 自 2017 年起把 ClickHouse 当作中央报表数据库；2021 年之前，报表链路是 Kafka 流式接入 + Flink 聚合 + ClickHouse 出报表。
- 旧链路的核心痛点有两个：Flink 频繁失败导致报表不完整、需要人工重算；高峰期生成一份报表最长要 **40 分钟**。
- 2024 年 6 月东京 meetup 上，工程师 Takafumi Kataoka 讲了这个决定：把聚合也交给 ClickHouse，评估过 Google BigQuery 后仍留在 ClickHouse，理由是成本效率与团队熟悉度。
- 新架构是两套 ClickHouse 集群（一套日志聚合、一套报表），Kafka 通过 **Kafka table engine** 直写，Materialized View 预聚合 impressions/clicks，查询从小时级降到**几分钟**。
- **SummingMergeTree** 自动完成 impressions、cost 等指标的聚合，消除了旧系统的人工重算；dictionaries 把广告主元数据映射成属性值，减少数据重复并加快实时查找。
- 结果是三重收益：报表更快、Flink 时代的失败点消失、服务器数量与基础设施成本下降，工程师从运维调参回到功能开发。

## 导读

这是一篇典型的用户故事：一家日本广告技术公司在 2021 年前后把「聚合」这一层从 Flink 搬到 ClickHouse，从而甩掉了频繁失败和数据重算。文章回答的问题是——当报表链路的复杂度集中在流处理的聚合环节时，是该换一个更强的流引擎，还是干脆让分析型数据库自己承担聚合？GENIEE 选了后者，并在与 BigQuery 的对比中确认了这个选择。读完你能看到一条具体路径：Kafka 表引擎负责接入、物化视图负责预聚合、SummingMergeTree 负责后台合并，三者叠加把「小时级报表」压到「分钟级报表」。

---

[观看 Takafumi Kataoka 在 2024 年 6 月东京 meetup 上的演讲](https://www.youtube.com/watch?v=JsXrPfgcIhY)

[GENIEE](https://en.geniee.co.jp/) 的使命是创造一个任何人都能在营销中取得成功世界。公司 2010 年成立于东京，提供一整套广告技术与数字营销解决方案，帮助发布商、广告主、代理商和应用开发者优化广告策略、最大化广告收入。

在数字营销中，数据是有效广告策略的基石。GENIEE 的客户依赖海量实时数据——从 impressions、clicks 到 conversions 和 costs——来微调投放、最大化回报。每天产生的数据点有数十亿个，GENIEE 需要一个能高效处理、存储和分析这些信息的数据库管理系统。只有这样才能交付准确的实时洞察，让广告主快速做出有依据的决策。

自 2017 年以来，ClickHouse 一直是 GENIEE 数据运营的核心，承担中央报表数据库的角色。在 [2024 年 6 月的东京 meetup](https://clickhouse.com/videos/tokyo-meetup-accelerate-advertising-performance-reporting-with-clickhouse) 上，工程师 Takafumi Kataoka 讲述了团队最近的决定：把 ClickHouse 的使用范围扩展到数据聚合。这一举措带来了更快的报表、更好的系统稳定性和更低的成本。

## 旧系统已经不够用了

直到 2021 年，GENIEE 的广告效果报表系统还是 Apache Kafka 负责流式数据、Apache Flink 负责数据聚合的组合。在这套架构里，Flink 承担「把大量广告数据聚合起来」这件复杂的事，聚合结果再交给 ClickHouse 出报表。但随着数据规模增长，系统开始面对若干长期存在的问题，拖累了效率与可靠性。

最大的问题之一是 Flink 频繁失败。这些中断会让报表变得不完整或不准确，往往需要 GENIEE 工程团队人工重算、核对数据——既费人力又费时间。报表延迟是另一个问题：高峰期生成一份报表最长要 40 分钟，有时还更久，这让他们很难向客户提供实时洞察。

![GENIEE 旧架构](https://clickhouse.com/uploads/geniee_img1_31d67e3976.png)

*GENIEE 的旧架构：数据经 Kafka 流式写入，用 Flink 聚合，存进 ClickHouse 出报表。*

旧系统还非常吃服务器资源，团队为了维持稳定性和性能不断加机器，运营成本随之上升。工程师不得不手工翻日志定位问题，进一步拖慢流程、加重负担。

「当时的情况并不理想，」Takafumi 说。「我们想解决根因，但数据的复杂度和规模让这件事很难。」

他们意识到，要支撑 GENIEE 的长期增长、交付客户期待的那种前沿广告技术与数字营销方案，就需要一个更稳定、更高效的数据库管理方案。

## 选择 ClickHouse 而不是 BigQuery

Takafumi 和团队在着手重构广告效果报表系统时，考察过几个替代方案，包括 Google BigQuery。BigQuery 确实有一些优势，但 GENIEE 认为最好的路是把 ClickHouse 用得更多。

这个决定背后的主要因素之一是团队对 ClickHouse 的熟悉程度——他们已经把它当报表数据库用了好几年。长期的磨合与这套技术栈的落地经验（包括那些进阶能力），让他们把 ClickHouse 扩展到数据聚合时，迁移过程更平滑。

此外，Takafumi 说 ClickHouse 在成本效率上更优——在公司正想削减服务器资源和运营开支的时候，这一点很关键。

在「已经信任、已经熟悉」的系统上继续搭建，让 GENIEE 做出了一个在性能、稳定性和成本之间取得平衡的战略选择。用 ClickHouse 同时承担报表和聚合，意味着不必再引入一个全新平台，就能把数据运营整体优化到位。

「最终来看，选 ClickHouse 而不是 BigQuery 是正确的决定，」Takafumi 说。

## 一套新的、更好的数据架构

GENIEE 的新数据架构以两套 ClickHouse 集群为中心——一套做日志聚合，一套做报表——两者协同工作，让数据处理更顺畅、更稳定。数据流从 Kafka 开始：它接收实时数据，再把数据路由到 ClickHouse，同时用于聚合和报表。把这些功能集中到一处之后，GENIEE 现在可以快速、准确地处理海量广告效果数据。

![GENIEE 新架构](https://clickhouse.com/uploads/geniee_img2_7a7a462af7.png)

*GENIEE 的新架构：数据经 Kafka 流式写入，由 ClickHouse 完成聚合与解析，存储后用于实时报表。*

下面看看系统的几个关键组件：

### Kafka 表引擎

GENIEE 仍然用 Kafka 做实时数据接入，但现在通过 [Kafka table engine](https://clickhouse.com/docs/en/integrations/kafka/kafka-table-engine) 把日志直接写进 ClickHouse。这条精简后的路径意味着系统能以极低延迟承接大量写入数据。

### Materialized View（物化视图）

ClickHouse 的 [materialized views](https://clickhouse.com/docs/en/materialized-view) 让 GENIEE 可以预先聚合 impressions、clicks 这类广告数据，把查询时间从小时级压到分钟级。物化视图会触发自动的数据解析与聚合，报表流程因此进一步简化。

> 💡 **译注**：Flink 时代之所以频繁失败，是因为「聚合」是一个有状态的长期运行作业：作业重启、checkpoint 失效、算子状态不一致，都会让结果错位，只能人工重算。换成 ClickHouse 的增量物化视图后，聚合变成「写入时顺带算一遍、写进目标表」的普通 INSERT 路径——作业崩了重跑一批数据即可，不需要恢复一个长期状态机。再叠加 SummingMergeTree 在后台把同一个 GROUP BY key 的部分聚合结果合并成一行，正确性就不再依赖某个进程一直活着。

### SummingMergeTree 引擎

借助 ClickHouse 的 [SummingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/summingmergetree) 引擎，GENIEE 把 impressions、costs 这类指标的聚合完全自动化了。旧系统里那种人工处理和重算，从此不必再做。

### 字典与元数据处理

通过 ClickHouse 的 [dictionaries 功能](https://clickhouse.com/docs/en/sql-reference/dictionaries)，GENIEE 可以高效地把 key 映射为属性值，尤其是广告主元数据。这减少了数据重复、加快了实时查找，进一步提升了整体数据架构的效率。

## 速度、稳定性与可扩展性

按 Takafumi 的说法，以 ClickHouse 为中心的新数据架构已经在业务的几个关键方面带来了收益。

旧系统下生成报表要花几个小时，而这些同样的查询现在只需要几分钟就完成。这意味着 GENIEE 的客户可以更快、更有依据地做决策，实时优化广告策略和预算。

系统稳定性也大幅改善。GENIEE 过去在 Flink 上频繁遇到的失败已成为历史。转到 ClickHouse 的聚合引擎之后，数据流被简化，失败点减少，系统可靠性提高。

成本效率是另一个大赢面，无论是运营层面还是财务层面。ClickHouse 的 SummingMergeTree 引擎让 GENIEE 把指标聚合自动化，不再需要人工介入，工程师也被释放出来去做更有战略价值的事。新架构在资源上也高效得多，所需服务器更少，公司的基础设施成本随之下降。

整体来看，新系统简化了流程、提高了可靠性、降低了成本，也让 GENIEE 能给客户交付更及时、更有价值的洞察。

## 与 ClickHouse 一起成长

展望未来，Takafumi 说团队很期待继续探索和利用 ClickHouse 的特性。一个重点是进一步优化查询性能：试验 projections，优化压缩算法以缩短处理时间。他们也在考虑把日志格式从 JSON 换成二进制格式，希望借此提升性能、让数据处理更高效。

凭借 ClickHouse 的灵活性与可扩展性，GENIEE 完全有条件继续增长，为客户交付更快、更可靠的洞察。随着业务演进，Takafumi 和团队相信 ClickHouse 仍会是他们数据基础设施的基石，让他们在广告技术与数字营销领域保持领先。

想进一步了解 ClickHouse 如何让你的数据运营更快、更高效，可以[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)，或者[加入我们的开源社区](https://clickhouse.com/docs/en/getting-started/quick-start)。

---

## 总结

- **聚合不该由一个长期有状态的作业独占**。GENIEE 的老链路把聚合放在 Flink 里，一旦作业失败就得人工重算；把聚合搬进 ClickHouse 后，聚合变成写入路径上的普通 ETL 动作，失败面小得多。
- **三个组件各管一段**：Kafka 表引擎负责把 Kafka 的消费位点交给 ClickHouse 自己管；物化视图负责写入时的预聚合；SummingMergeTree 负责后台把部分聚合结果合并。缺一段，延迟或正确性就会回退。
- **成本效率是这次选择的显性理由**。原文没有给出具体金额，但明确说服务器更少、基础设施成本更低，而且工程师不再把时间花在集群调优和日志排查上。
- **适用边界**：这条路径适合「实时写入 + 预聚合指标 + 低延迟报表」的广告/事件分析场景。如果聚合逻辑需要复杂的状态机、跨流 join 或精确一次的事件时间语义，仍应评估流引擎与 ClickHouse 的分工。
- **踩坑提醒**：物化视图只是把 SELECT 的结果写进目标表，它不会替你修正历史数据；改聚合口径时要重算目标表。SummingMergeTree 的合并是后台异步的，查询侧仍需用 `sum()` 兜住尚未合并的部分聚合行。
