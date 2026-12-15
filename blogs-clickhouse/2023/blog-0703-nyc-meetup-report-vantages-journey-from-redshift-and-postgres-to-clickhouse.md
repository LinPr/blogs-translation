# Vantage 从 Redshift、Postgres 迁移到 ClickHouse 的历程

> 原文标题：Vantage's Journey from Redshift and Postgres to ClickHouse
> 原文链接：https://clickhouse.com/blog/nyc-meetup-report-vantages-journey-from-redshift-and-postgres-to-clickhouse
> 发布日期：2023-07-12

---

## 核心要点

- Vantage 是一家云成本优化平台，覆盖 AWS、Azure、Google Cloud、Datadog、New Relic、Snowflake 等 **10 家**云基础设施与服务商，其 Autopilot 托管服务最高可省 **72%** 的 AWS 账单。
- 最早用的 Postgres 在快速增长期被 `vacuum` 拖垮：频繁删改让清理进程长期占用资源、索引因持续变动难以常驻内存，最终「撞墙」。
- 换到 Redshift 后又遇到新问题：数据必须以排序顺序插入才能保证性能，高频删除与更新下只能不断跑 vacuum sort 并开分区，最后发展成 Redshift 做数仓、Postgres 做缓存的混合架构，每天需要在两者之间搬运**数十亿条**记录。
- 迁移用了 **60 天**，主要精力花在数据质量与正确性校验上；改造成败笔为「版本化导入 + `ReplacingMergeTree`」，用随每次导入递增的 import version 列替代夜间删了重插。
- 迁到 ClickHouse Cloud 后，在接近 Redshift 的价格水平上把资源翻了一倍，查询性能可与 RDS Postgres 中「建好索引 + 预聚合」的表相当，同时省掉了带停机窗口的强制升级。

## 导读

这是 Vantage 联合创始人兼 CTO Brooke McKim 在纽约 meetup 上的分享复盘，讲的是一家快速增长的 SaaS 公司被两次「差一点就对」的数据库选择反复折腾，最后落到 ClickHouse 的故事。文章的价值在于它没有停在「ClickHouse 更快」这个结论上，而是逐个拆开 Postgres 的 `vacuum`、Redshift 的排序插入要求、混合架构的跨库搬运成本，说明每一层代价具体由什么引起。读完你会明白「行级更新频繁 + 报表批量生成」这个组合为什么特别难伺候，以及 `ReplacingMergeTree` 的版本化导入思路为什么能一次性去掉删除和重插这两个动作。

---

## Vantage 的迁移历程

> 演讲视频：[YouTube](https://www.youtube.com/watch?v=gBgXcHM_ldc)

Vantage 联合创始人兼 CTO Brooke McKim 分享了他们从 Redshift 和 Postgres 迁移到 ClickHouse 的经历。在演讲中，他们完整讲了 Vantage 的历程：旧架构遇到的挑战、决定转向 ClickHouse 的过程，以及迁移之后看到的好处。

[Vantage](https://vantage.sh/) 是一个云成本优化平台，帮助团队管理并优化跨十家云基础设施与服务商的云成本，其中包括 AWS、Azure、Google Cloud、Datadog、New Relic、Snowflake、Databricks、Fastly、MongoDB Atlas 和 Kubernetes。他们的 Autopilot 托管服务通过自动买卖金融承诺（financial commitments）来优化 AWS 账单，最高可节省 72%。

Vantage 的用户界面（UI）提供所有相关数据的完整视图，支持过滤、聚合和报表。其中一个突出能力是可以下钻到具体维度：比如你正在看 Amazon S3 服务的成本，可以点进这个类别继续往下拆。即使是拥有数十亿条记录、时间跨度六到十二个月的大客户账户，你也能钻到具体资源，从而在大规模下获得成本数据的深度视角。

![Vantage UI](https://clickhouse.com/uploads/Vantage_UI_5eba58e23e.png)
_Vantage UI 提供云成本的细致视图，并具备独特的逐层下钻能力，可用于深度数据分析。_

## Redshift 与 Postgres 带来的挑战

Vantage 一开始用的是 Postgres，起初看起来够用。但 McKim 解释说，随着业务开始扩张，他们很快就撞上了性能问题。「我们当时处在增长阶段，几乎每周或每个月都会来一个比上一个客户大一个数量级的客户。很多时间都花在追性能问题上。最终我们在 Postgres 上撞了墙，必须另找方案。」

Postgres 用一个叫 `vacuum` 的进程从磁盘空间里清除已删除的记录。但 Vantage 的数据删除与插入非常频繁，这个 vacuum 进程几乎一直在跑，占掉资源、拖慢性能。由于数据持续变动，系统难以把索引保持在内存里，导致响应时间变慢。这促使 Vantage 去寻找能提供类似功能但更高效的替代方案。

Vantage 团队希望找一个和 Postgres 相似、能快速切换且运维开销最小的方案。出于熟悉度考虑，他们选了 Redshift——它基于一个较早版本的 Postgres。但 [Redshift 也带来了自己的问题](https://clickhouse.com/blog/redshift-vs-clickhouse-comparison)：它虽然能处理更大的数据量，却应付不了 Vantage 那种持续的删除与更新，而且为获得最佳性能，数据必须始终按排序顺序插入。团队尝试通过频繁执行 vacuum sort 操作和对表做分区来缓解。他们还搭了一个混合架构：Redshift 做数据仓库、Postgres 做缓存。但这导致用户体验受限，并且每天需要在 Redshift 和 Postgres 之间搬运数十亿条记录。相比之下，ClickHouse 的 `ReplicatedMergeTree` 表引擎能以高效且透明的方式处理行级更新。

![Vantage 的 Redshift 架构](https://clickhouse.com/uploads/Vantage_Redshift_cf31a64863.png)

为了把成本数据呈现给用户，Vantage 每晚要生成数万份报表，导致大量数据从 Postgres 删掉又被重新插入。这带来了很高的云成本——由于要预留 IOPS 且写操作极多，Postgres 的成本最终超过了 Redshift。他们本可以继续往上扩，但撞到了一条不愿越过的成本上限。这还催生了一堆按不同数据变体切分的「roll up」表。McKim 提到：「我们往 Redshift 里插数据，数据是未排序的。我们还得回头跑一个作业来排序，这个作业非常贵，尤其当表变得很大时。」

## 发现 ClickHouse Cloud 这个替代方案

Vantage 开始寻找替代方案后，在 AWS re:Invent 大会上遇到了 ClickHouse 团队。他们被 ClickHouse Cloud 的易用性、低运维开销和完整文档吸引。

「和 ClickHouse 合作一直很愉快。我觉得刚接触 ClickHouse 时有一点学习曲线，但一旦理解了它与传统关系型数据库的一些差异、以及不同引擎的工作方式，实际上迁移过来相当容易。」McKim 解释说。

团队启动了一个为期 60 天的迁移过程，其中大部分工作是在保证数据的质量和正确性。McKim 提到：「文档比你在 AWS 上拿到的任何 Redshift 资料都更全面、技术上也更深入，这非常有帮助，因为你能真正理解系统是怎么工作的。」

## 迁移到 ClickHouse 与解决数据摄取难题

用上 ClickHouse 之后，Vantage 不再为了夜间报表生成而删除并重新插入数据。他们改用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎来做「版本化导入」，并增加了一个随每次数据导入递增的 import version 列。这个做法让他们在保持高性能的同时降低了运维开销、削减了成本。McKim 说：「ClickHouse 会拿表里已有的数据，和任何新插入的数据自动做合并，这很棒，省掉了我们自己删行和更新行的麻烦。」

与 Redshift 不同，ClickHouse 会自动排序和合并数据，省下时间和资源。他们同样看重 ClickHouse 全面的文档、无停机更新，以及把数据存在 S3 上带来的成本优势。他们把这些与 Redshift 的经历做了对比：Redshift 的强制更新会带来停机，可能造成服务中断，而且看起来不太适合实时分析。

![Vantage 使用 ClickHouse Cloud 的收益](https://clickhouse.com/uploads/Vantage_Click_House_Cloud_benefits_d31c7c436c.png)

迁移到 ClickHouse Cloud 之后，Vantage 获得了显著的成本节省和性能提升。他们以接近 Redshift 方案的价格，把 ClickHouse 上的资源翻了一倍。此外，ClickHouse 上看到的性能可与 RDS Postgres 中一张建好索引、做过预聚合的表相当，而后者也比他们此前的 Postgres 方案更便宜。

> 💡 **译注**：`ReplacingMergeTree` 的关键在「合并是异步的」——它不会在 `INSERT` 时立刻去重，而是在后台 merge 时按排序键保留 version 最大的那一行。所以查询侧通常还要配 `FINAL` 或 `argMax` 之类的写法才能保证看到唯一结果，或者说服自己「重复行不影响聚合结果」。Vantage 之所以能用它替掉「删了重插」，是因为他们的报表按维度聚合，重复行不会改变 `sum`/`count` 的语义；如果业务需要严格的行级唯一读，就必须显式处理未合并的中间状态。

## 展望与 ClickHouse 的更多可能性

Vantage 对进一步降低运维开销的潜力感到兴奋，也对 ClickHouse 团队的创新速度表示认可——产品一直在改进和扩展。他们同样期待探索新的使用场景，利用 ClickHouse 的能力进一步增强平台、更好地服务客户。

Vantage 从 Redshift、Postgres 迁移到 ClickHouse 的历程说明了这样一个道理：找到更贴合公司具体需求的数据库方案是有价值的。借助 ClickHouse Cloud，Vantage 找到了一个更具成本效益、更高性能的方案，支撑他们继续增长并改进平台。

## 更多信息

- 本演讲于 2023 年 4 月 26 日在纽约的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-new-york-user-group/events/292517734/) 上进行
- 演示材料见 [GitHub](https://github.com/ClickHouse/clickhouse-presentations/blob/master/meetup72/Vantage_%20Our%20Journey%20from%20Redshift%20to%20Clickhouse.pdf)

## 总结

- **两次换库的根因不同**：离开 Postgres 是因为 `vacuum` 与高频删改互相消耗；离开 Redshift 是因为它要求「按排序键插入」才能有性能，而这与「每晚重算数万份报表」的写入模式天然冲突。
- **混合架构的隐性成本最高**：Redshift 做数仓 + Postgres 做缓存看起来能各取所长，但每天数十亿条记录的跨库搬运直接把成本和复杂度推到了不可接受的水平。
- **`ReplacingMergeTree` + import version 是这次迁移的关键改造**：把「删了重插」换成「追加新版本」，一次去掉删除和更新两个动作，运维开销与成本同时下降。
- **迁移的真实工作量在数据正确性**：60 天里大部分时间用于校验数据质量与结果一致性，而不是改写查询——评估迁移预算时这部分最容易被低估。
- **成本对比要看「同等价格下能买到的资源」**：Vantage 的结论不是单价更低，而是在接近 Redshift 的支出水平上把资源翻倍，并且性能对标 RDS Postgres 里建好索引加预聚合的表。
