# 用 Trackingplan 与 ClickHouse 做规模化分析

> 原文标题：Better Analytics at Scale with Trackingplan and ClickHouse
> 原文链接：https://clickhouse.com/blog/trackingplan-web-analytics-with-clickhouse
> 发布日期：2024-01-23
> 原文作者：Trackingplan

---

## 核心要点

- Trackingplan 把分析埋点校验平台从 DynamoDB + Python/PySpark 预计算搬到 ClickHouse，为的是能对**全量原始数据**做计划外的即席查询。
- 选型阶段对比了 Snowflake、BigQuery、Athena、Redshift：Snowflake 与 BigQuery 因价格是其他方案数倍被排除；Redshift 实测明显更慢；**Athena 的查询比 ClickHouse 慢 20 倍**。
- 在没建物化视图、只能线性扫描的即席查询上，ClickHouse 也能给出毫秒级；最复杂的 `GROUP BY` 在数亿行上仍是低秒级。
- 目前库里有约 **300 亿行**，数据量以每年 **400% 以上**的速度增长；当前访问模式只用最近 **30 天**，但高压缩率让保留全部原始事件成为可能。
- 多租户用最简方案：单套表 + 把 customer id 放进排序键；需要物理隔离的客户则单独开一个 ClickHouse Cloud service。
- 优化路径是「先学排序键，再上物化视图」：发现高频查询就建视图，然后用视图的查询加 `INSERT INTO SELECT` 回填 30 天历史。

## 导读

这是一篇客户案例，讲的是埋点质量平台 Trackingplan 为什么放弃 DynamoDB、又如何从 4 个候选分析型数据库里挑中 ClickHouse。文章要回答的问题是：当一个产品必须向用户解释「你的埋点到底哪里错了」，而这类问题无法事先穷举时，数据库该怎么选。结论是预计算路线走不通——每新增一项统计都要重跑历史数据，而解释问题往往需要全量原始数据。文章还给出了几个可以直接抄的实践：把 customer id 放进排序键做多租户、用物化视图加速仪表盘、用 `INSERT INTO SELECT` 回填、以及按可预测的流量高峰弹性扩缩。

---

## 引言

对许多企业来说，网站本身就是关键产品，而分析既关系到营收，也关系到能否做出有依据的商业决策。[Trackingplan](https://www.trackingplan.com/) 提供了一套完整的分析测试方案，覆盖 Web、iOS、Android 与后端分析，底层由 ClickHouse 驱动。

通过拦截并抽样发往 Google Analytics、Segment、MixPanel 等平台的数据，以及社交媒体广告归因工具的数据，Trackingplan 能够发现营销与产品「埋点计划」（tracking plans）中出现的问题——这些问题往往源自需求变更和第三方库升级。通过确保这些数据完整、且与从历史样本中学到的模式一致，Trackingplan 保证那些任务关键的营销报表能被准确、稳健地生成。这些能力涵盖从简单的数据流缺失检测，到更复杂的 schema 不一致或异常事件检测。Trackingplan 的用户可以放心地汇报营销漏斗指标，因为这些指标已被完整测试，且在所有数据源之间保持一致。

ClickHouse 构成了 Trackingplan 产品的骨干——它用来存储用户产生的分析事件。ClickHouse 极快的聚合能力与为分析而设计的分析函数，让数据不一致问题能被迅速发现并修正。

![debug_warning_tracking_plan.png](https://clickhouse.com/uploads/debug_warning_tracking_plan_e115da2dac.png)

## 从 DynamoDB 迁移

Trackingplan 最初的产品建在 AWS DynamoDB 之上。在还不清楚数据访问模式、也还没确定确切查询需求的时候，这是一个简单的起步方式。DynamoDB 在按键取行时读取很快，但分析能力有限，这迫使 Trackingplan 在写入之前就用基于 Python（PySpark）的 ETL 管线完成大部分处理。这意味着所有需要的统计量都要在插入之前预先算好，从而让 Dynamo 只需提供简单、快速的读取。

这种做法起初够用，但有明显的局限。要计算新的统计量，就必须重新处理并回填数据。这种灵活性不足又被 Trackingplan 不断变强的产品能力放大了——产品需要解释问题产生的原因。随着算出的统计量越来越多，一个事实变得清晰：要向终端用户解释一个已发现的问题，往往需要全量数据。

意识到需要一个能在全量数据上服务动态查询的分析型数据库之后，Trackingplan 开始了方案评估。

> "我们希望能回答那些无法预判用户会问的问题。我们不可能事先知道用户需要哪些用例和功能，所以我们需要一个分析型方案。"

> 💡 **译注**：这里点出了「预计算」路线的根本死穴：预计算的前提是你能穷举查询。DynamoDB 不是慢在读取，而是慢在「没预先算过的维度就没法查」。一旦产品定位是「帮你找出埋点哪里错了」，用户的问题天然不可穷举，只能退回原始数据现场聚合——这正是列式分析库存在的理由。

## 选择 ClickHouse

在决定用 ClickHouse 之前，Trackingplan 评估了 4 个替代方案：Snowflake、BigQuery、Athena 和 Redshift。Snowflake 与 BigQuery 被排除，因为它们的价格是其他方案的数倍，而 Trackingplan 的查询负载是持续不断的，预计无法从这两家「空闲不计费」或「只按扫描字节计费」的特性中获益。Redshift 虽然也在考虑范围内，但测试确认它在样本查询上明显比 ClickHouse 慢。Athena 的查询比 ClickHouse 慢 20 倍。

**在即席数据分析场景下，Trackingplan 发现 ClickHouse 比 Athena 快 20 倍。**

与此同时，ClickHouse 在即席分析查询上提供了无与伦比的性能——即便是那些没有做任何优化（例如没建物化视图）、必须线性扫描的查询。优化过的仪表盘查询是毫秒级，最复杂的即席 `GROUP BY` 在数亿行数据上也只要低秒级，这让 Trackingplan 决定在 ClickHouse 上构建下一代产品。

> "有了 ClickHouse 这个快速 OLAP，我们可以回答计划外的查询。即便没有提前处理过，查询也总能跑通，哪怕要花上几秒。这种能直接检视并处理原始数据的能力，是决定性的。"

在选定 ClickHouse 作为首选数据库之后，Trackingplan 评估了供应商。他们更希望用原生的 ClickHouse 服务，而不是一个基于 ClickHouse 的平台；同时也更愿意与这项技术的维护者合作，于是选了 ClickHouse Cloud。存算分离带来的成本优势，是他们选择 Cloud 而非 OSS 的另一个有力理由。

## 采用 ClickHouse

ClickHouse 原生的 SQL 接口让采用过程变得简单——Trackingplan 全体开发团队都具备这项技能。ClickHouse 额外提供的专用分析函数进一步降低了门槛，它们能大幅简化分析查询。

虽然 ClickHouse 灵活的查询能力受到认可，Trackingplan 仍然意识到需要对部分查询做优化。在 Dynamo 时代用 Python 做的统计量预计算，可以很自然地映射为 ClickHouse 的物化视图。这些视图的增量特性对 Trackingplan 的场景尤其契合——他们的数据本质上是时间序列。通过在插入时预计算聚合结果，并保证新数据写入时结果随之更新，Trackingplan 得以加速特定的重要查询，同时降低它们所需的资源占用。具体来说，物化视图被用来加速最常见的、展示实时统计的仪表盘查询——这让仪表盘既能保持高响应，又依然可交互。

![tracking_plan_health_summary.png](https://clickhouse.com/uploads/tracking_plan_health_summary_02f22f00eb.png)

> 对于可预见的用例，我们仍然可以像当年用 Dynamo 那样，通过物化视图预计算统计量来优化查询

一旦用户需要对数据做更深入的分析，例如查某个具体页面的点击率，物化视图的组合就会膨胀到不可行的规模。这时，Trackingplan 依靠 ClickHouse 的即席查询能力，配上合理的排序键（primary key），保证大多数查询仍在毫秒级返回。

![tracking_plan_properties.png](https://clickhouse.com/uploads/tracking_plan_properties_646379ce54.png)

分析数据的动态特性意味着 schema 必须灵活。为了捕捉用户自定义的动态属性，Trackingplan 用上了 ClickHouse 的 `Map` 与 `Array` 类型。针对这些类型的聚合函数，让他们能回答哪怕最复杂的问题。

## 持续增长的体量

Trackingplan 目前在 ClickHouse 里存了约 **300 亿行**数据。这个体量还在以每年 **400% 以上**的速度增长。虽然当前的访问模式只用到最近 **30 天**的数据，但 ClickHouse 的高压缩率或许能让 Trackingplan 保留全部原始事件，为将来涉及历史分析的使用场景打开空间。

目前所有数据都存放在单套表里，把 customer id 作为排序键的一部分。这是针对最常见访问模式——按用户做分析——的优化。这种多租户做法是最简单的一种；按客户一表也是可行的。如果客户需要在存储层做彻底的数据隔离，ClickHouse Cloud 允许 Trackingplan 为每个客户单独创建一个 service 来实现。

## 技巧与未来改进

Trackingplan 建议先学好 ClickHouse 的排序键（ordering key）以提升查询性能。虽然还有很多其他优化技巧，但他们认为这是最有效的第一步，且在多数情况下已足以获得良好的查询性能。

一旦识别出用户的高频查询模式，或有新的统计量需要对外暴露，Trackingplan 就会建一个物化视图来优化该查询、降低集群负载。视图建好之后，用该视图的查询配合 `INSERT INTO SELECT` 回填过去 30 天的数据。之所以能做到这一点，是因为原始数据就在 ClickHouse 里。

Trackingplan 利用了 ClickHouse Cloud 的扩缩容 API，以及它在不同地理区域数据中心中的广泛部署——这对满足各地隐私法规至关重要。由于他们的高使用期是可预测的（例如黑色星期五），他们会在高峰到来之前先扩容服务。一旦检测到使用量回落到较低水平，就主动缩容以降低开销。

最后，Trackingplan 对 ClickHouse Cloud 正在开发的一系列特性感到兴奋。他们尤其期待能把插入与查询的计算分开——两者各用独立的 service，从而让这些功能各自的资源可以独立扩缩。

## 进一步了解 Trackingplan

用 [Trackingplan](https://www.trackingplan.com/) 在源头修正用户数据、弄清你采集的数据到底是什么、强制执行你的业务规则，并在 bug 影响报表与决策之前把它们修掉。在[这里](https://www.trackingplan.com/pricing)获取免费套餐与企业试用。

---

## 总结

- **选型要以真实负载为准。** Snowflake 与 BigQuery 的「按扫描量计费」对持续查询型产品没有优势，价格却是数倍；Athena 慢 20 倍；Redshift 在样本查询上也不如 ClickHouse——排除法之后答案很明确。
- **排序键是第一优先级，物化视图是第二层。** Trackingplan 的建议很直接：先把 ordering key 学明白，多数场景就够用了；只有识别出明确的高频查询，才值得为它单独建物化视图。
- **多租户从简单做起。** 单套表把 customer id 纳入排序键，满足绝大多数需求；只有客户要求存储层物理隔离时，才在 ClickHouse Cloud 上单独开 service。
- **预计算与即席查询是互补而非替代。** 仪表盘走物化视图拿到毫秒级，深度探索退回全量原始数据做即席查询——两条路径并存，才既快又不丢灵活性。
- **保留原始数据是一项期权。** 现在只用 30 天，但凭借 ClickHouse 的压缩率把全量留下，未来做历史分析时不必回头补数据。
- **弹性要按可预测的节奏来。** 在大促前主动扩容、回落后主动缩容，是控制成本最简单也最有效的做法。
