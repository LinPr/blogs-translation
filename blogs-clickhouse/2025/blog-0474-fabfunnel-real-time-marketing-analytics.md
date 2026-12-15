# FabFunnel 如何用 ClickHouse Cloud 支撑实时营销分析

> 原文标题：How FabFunnel powers real-time marketing analytics with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/fabfunnel-real-time-marketing-analytics
> 发布日期：2025-11-20
> 原文作者：Anmol Jain（Idea Clan 全栈开发工程师 SDE 2）、Siddhant Gaba（Idea Clan Python 开发工程师 SDE 2）

---

## 核心要点

- FabFunnel 把报表栈从 MySQL 迁到 ClickHouse Cloud：原本查最近一个月要 **11 秒**、查一年数据会让浏览器直接崩溃，现在同类查询在**亚秒级**返回。
- 摄取链路换成 Confluent Kafka + **ClickPipes** 持续写入，取代原来每 15–30 分钟「删行再插行」的批量刷新循环。
- 存储层用 **ReplacingMergeTree** 按键自动保留最新记录，用 **refreshable materialized views** 把数据预聚合成单张报表表，再用 **buffer table** 承接实时点击数据。
- 一个月内系统处理 **1920 万条查询**，读取 **11.67 万亿行 / 606 TB**，写入 **51.5 亿行**，而实际存储只占 **1.32 TB**。
- 平均 **1.1 秒**处理 **1.11 亿行**；即使查询扫描 **1.7–2.1 GB** 数据，也在 1 秒内完成。
- 计费与营收数据分库存储，再在下游合并，既压住并发查询压力，又不牺牲性能。

## 导读

这是一篇客户案例，讲的是数字营销公司 IdeaClan 旗下新产品 FabFunnel 的报表架构迁移。文章回答的问题是：当一套规范化（normalized）的 MySQL 报表库既要做秒级刷新、又要承受动辄跨年的聚合查询时，瓶颈到底在哪、该换成什么。结论是把摄取交给 Kafka + ClickPipes、把「更新」交给 ReplacingMergeTree 的键去重、把聚合交给可刷新物化视图，最终让查询从 11 秒降到亚秒级。对正在评估「MySQL/Postgres 做分析到底能撑多久」的团队，这篇给出了带具体行数、字节数和并发场景的对照数据。

---

设想一下：联盟营销人员能不能按需秒出全新素材、几分钟内上线几百个广告活动、并实时自动化扩量规则——全都在一个面板里完成？

这就是 [FabFunnel](https://fabfunnel.com/) 背后的想法，它是数字营销机构 [IdeaClan](https://ideaclan.com/) 的最新产品。该平台于 2025 年 9 月 [在布达佩斯 Affiliate World 大会上发布](https://ideaclan.com/fabfunnel-launches-at-affiliate-world-budapest-2025-ideaclan-highlights/)，把广告活动上线、报表、自动化和素材工作流汇聚到一处，并内置了 Facebook、TikTok、Newsbreak、Google 等广告平台的集成。

要做到这一点，FabFunnel 必须持续从多个广告网络流式汇入花费与营收数据，并实时回显给用户。这意味着要处理数百万次广告活动更新、在几分钟内同步广告花费，还要让报表面板在很长的统计窗口下依然保持响应。对管理着每季度数百万美元投放的媒介采购来说，速度和可靠性没有妥协余地。

在今年早些时候[德里的一场 ClickHouse meetup](https://clickhouse.com/videos/gurgaon-meetup-fabfunnel-and-clickhouse-delivering-real-time-marketing-analytics) 上，Idea Clan 的工程师 [Anmol Jain](https://www.linkedin.com/in/anmoljain987) 和 [Sidhant Gaba](https://www.linkedin.com/in/siddhant-gaba-37a228191/) 解释了 FabFunnel 原有基于 MySQL 的报表架构为何跟不上，以及迁到 [ClickHouse Cloud](https://clickhouse.com/cloud) 之后如何获得了交付实时营销分析所需的速度与效率。

[观看这场演讲的视频](https://www.youtube.com/watch?v=w2_xEX9LGCo)

## 撞上 MySQL 的天花板

迁移之前，FabFunnel 的报表栈完全跑在 MySQL 上。来自 Meta、TikTok、Newsbreak、Google 及其他流量源的数据每 20 到 30 分钟落到各自的表里。为了让报表保持最新，系统依赖一轮笨拙的循环：每 15 到 30 分钟删掉行再重新插入。这对小查询还能应付，但只要用户想看的时间范围稍稍超出窄窗口，管线就撞墙。

由于 schema 是规范化的，查询高度依赖 join。于是响应慢、CPU 占用高，跑大报表的用户体验极差。「用户查最近一个月的数据，要 11 秒」，Anmol 说。「如果他们要一年的数据，浏览器会直接崩，因为所有合并都在客户端做。」用低端设备的人就更惨了。

![User Story Idea Clan Issue 1204 (1).png](https://clickhouse.com/uploads/User_Story_Idea_Clan_Issue_1204_1_19bf1a6a2c.png)

*FabFunnel 原先基于 MySQL 的架构：慢、脆弱、拥塞。*

刷新循环只是雪上加霜。营销数据是持续变化的——以秒为单位，而不是以小时为单位——MySQL 并不是为这种节奏设计的。「更新数据非常困难」，Anmol 说。要让分组级指标保持准确，就得不停搬运行，这造成了拥塞，也让面板离「实时」二字越来越远。

## 寻找更快、更聪明的数据库

FabFunnel 团队清楚，他们需要的不是打补丁，而是一个能扛住高速、高吞吐写入，并且能在数十亿行上跑聚合、又不被 join 或客户端合并拖垮的数据库。同样重要的是，它必须提供亚秒级查询，让面板感觉是即时的，而不是延迟的。

对一支小型工程团队来说，迁移还必须是现实的：语法熟悉、运维开销要小。「我们想要更快、支持实时插入和分析的东西」，Anmol 解释，「而且要好迁移。」

[ClickHouse Cloud](https://clickhouse.com/cloud) 成了显而易见的选择。它的[列式模型](https://clickhouse.com/docs/faq/general/columnar-database)天然契合 FabFunnel 的反规范化数据，[SQL 兼容性](https://clickhouse.com/docs/sql-reference)让迁移和上手都很直接。这项托管服务还解决了另一个迫在眉睫的问题：基础设施。团队不必再去纵向扩容 MySQL 服务器或折腾自建集群，而是可以依靠 ClickHouse Cloud 来扛住规模化的摄取、存储与性能调优。

对一个以速度为定义的营销平台而言，FabFunnel 的这个数据库决策既是关于效率，也是关于原始算力——而 ClickHouse Cloud 两者都给了。

## 用 ClickHouse Cloud 重建

方向定了之后，第一步是重新设计摄取。在新架构里，花费侧和营收侧的数据都通过 Confluent Kafka 持续流入 ClickHouse，用的是 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——这个云原生集成引擎让从不同来源摄取海量数据变得很容易。Kafka 与 ClickPipes 一起，保证了来自广告平台和供应商的实时数据流稳定不断。

![User Story Idea Clan Issue 1204 (2).png](https://clickhouse.com/uploads/User_Story_Idea_Clan_Issue_1204_2_1ee6a96360.png)

*FabFunnel 新的基于 ClickHouse 的架构：快、可扩展、可靠。*

存储侧，团队用 [ReplacingMergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)取代了脆弱的「删了再插」循环，这种引擎会自动为每个 key 保留最新的一条记录。仅这一项改动就削减了拥塞，让系统能在不拖慢自身的前提下实时处理更新。

接下来是查询速度。为了绕开困扰旧架构的浏览器端合并与 join，工程师们转向了[可刷新物化视图（refreshable materialized views）](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。它把数据预聚合进一张报表表，用户查询不再需要现场拼装结果。「我们不想在每次插入之后都合并数据」，Sidhant 说——而现在他们确实不必了。

新设计还为实时点击数据引入了 [buffer table](https://clickhouse.com/docs/engines/table-engines/special/buffer)。这意味着对其他服务的依赖更少、与 ClickHouse 的同步更快。花费数据与营收数据被放进不同的数据库以提升效率，再在下游合并，从而在不牺牲性能的前提下给用户一个统一的视图。

这些改动叠加起来，把 FabFunnel 的管线变成了一套为实时规模而生的系统：持续摄取、扛住高并发查询负载、把响应交付在亚秒级，同时把基础设施开销压得很低。

> 💡 **译注**：这套组合之所以能替掉 MySQL 的「删了再插」，关键在于把两次昂贵操作都挪到了写侧之外的时机。`ReplacingMergeTree` 不在写入时做去重，而是交给后台 merge 按排序键收敛出最新版本，所以高频更新只表现为「又追加了一批 part」，不产生锁竞争和随机 I/O；`refreshable materialized view` 则把「join 完再聚合」的成本从每次查询挪到每次刷新，用户查的是已经算好的那一张报表表。代价是数据有可见性延迟（去重要等 merge、物化视图要等刷新周期），这也正是为什么还需要一张 buffer table 来兜住实时点击这种不容延迟的数据。

## 大规模下的实时性

迁移带来的回报很可观。数据在 ClickHouse Cloud 中预聚合并落在单张报表表里之后，过去要好几秒——甚至直接把浏览器搞崩——的查询，现在不到一秒就返回。「迁到 ClickHouse 之后，我们的查询效率提升非常明显」，Sidhant 说。「我们现在能给客户展示[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)了。」

数字能说明问题。一个月内，FabFunnel 的系统处理了 **1920 万条查询**，读取 **11.67 万亿行**、合计 **606 TB** 数据，写入 **51.5 亿行**，而存储占用只有 **1.32 TB**。团队现在平均能在 **1.1 秒**内处理 **1.11 亿行**；即便查询要扫描 **1.7 到 2.1 GB** 数据，也仍能在 1 秒内完成。

ClickHouse Cloud 还给了团队处理大量并发查询的余量——这对一个同时服务联盟营销者和代理机构的多租户平台至关重要。而且由于这项托管服务的扩缩是可预期的，FabFunnel 可以持续增长，而不必担心基础设施成本失控。

对用户来说，好处是显而易见的：即时报表、几分钟内同步的广告花费、跑在新鲜数据上的自动化规则。对 Idea Clan 的工程师来说，这意味着少花时间跟基础设施搏斗，多花时间给联盟营销者和媒介采购做功能。

---

## 立即上手

想知道 ClickHouse 在你的数据上跑起来是什么样？几分钟就能开始使用 ClickHouse Cloud，并获赠 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-11-get-started-today-sign-up&utm_blogctaid=11)

---

## 总结

1. **瓶颈不是「MySQL 不够快」，而是「更新方式不对」**：每 15–30 分钟删行重插，在秒级变化的营销数据上等于制造拥塞，再把压力转嫁给查询端。
2. **三类问题三个解法**：高频更新交给 `ReplacingMergeTree` 的后台去重，跨期聚合交给 `refreshable materialized views`，低延迟点击流交给 `buffer table`——没有一个靠「加索引」解决。
3. **反规范化 + 列式存储是速度的一半**：把 `name`、`location` 这类维度直接摊到事实行上，是 ClickHouse 里常见且划算的取舍，省掉大量 join。
4. **收益量级**：单月 1920 万查询、11.67 万亿行读取、1.32 TB 存储占用，查询从 11 秒降到亚秒；这也是「官网页面上的实时」和「真正能用的实时」之间的差别。
5. **适用边界**：去重与物化视图都引入可见性延迟，报表类面板（容忍秒级到分钟级滞后）适合这套模式；对账、计费这类必须强一致的场景仍应走单点写入或事务型库。
