# 打造 Chronicle：Temporal 如何用 ClickHouse 大幅强化可观测性

> 原文标题：Building Chronicle: How Temporal supercharged their observability with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-chronicle-how-temporal-supercharged-their-observability-with-clickhouse
> 发布日期：2026-05-14
> 原文作者：ClickHouse

---

## 核心要点

- Temporal 用 ClickHouse 重建了可观测性系统 Chronicle，写入吞吐达到**每秒 15 万行**，单核在峰值效率下可处理**每秒 6 万行**。
- 使用**异步插入（async inserts）配合 5 秒等待窗口**后，同样的计算资源可以吞下明显更多的数据，Sean 称其「极其重要」。
- 最大的表压缩比达到 **36.59 倍**，约为 ClickHouse 官网宣传数字的三倍，主要归功于对 tenant ID 等低基数字符串的高效处理。
- 写时聚合（materialized view）让请求耗时热力图这类仪表盘查询在 **50 毫秒**内渲染完，写聚合表的查询结果在 **200 毫秒**内返回。
- 切换 ClickHouse 的首要目标是**把字段基数从扩展性顾虑里彻底移除**——「让可观测性系统拥抱基数」。
- 全局 14 个区域的数据收敛到 **5 个中心 hub**，每个 hub 一个独立的 ClickHouse Cloud 服务，并靠 AWS PrivateLink 压低跨区出口费用。

## 导读

这是一份客户案例：一个以持久化执行为核心的 SaaS 平台，怎么把可观测性从「基数一涨就崩」变成「基数随便涨」。Temporal 的 Chronicle 团队在 2023 年动手，到 2024 年西雅图 meetup 上公开结果。文章给出的不是抽象的架构图，而是四个具体的工程决定：用分布式表把查询推到数据所在区域、用 `cluster, namespace, timestamp` 作排序键服务调查型查询、写时聚合给仪表盘兜底、异步插入换吞吐。读完你能判断「字段基数」到底是不是必须牺牲的东西，以及 write-time 与 read-time 聚合各自该放在什么场景。

---

[Temporal](https://temporal.io/) 是一个持久化执行（durable execution）平台，帮助企业构建可扩展的应用，同时不牺牲生产力或可靠性。公司由两位长期合作、在面向开发者的关键业务平台上积累了 15 年以上经验的创始人创办，2019 年以开源方案的形式推出，用于管理复杂的长时间运行工作流。此后，它被 1500 多个用户采纳，覆盖多个行业，其中包括 Netflix、Nvidia、Datadog、OpenAI 这样的创新公司——当然，也包括 ClickHouse。

随着公司成长并于 2022 年推出 SaaS 产品 Temporal Cloud，团队意识到需要更先进的可观测性工具来监控其多租户架构、支撑平台扩张。具体来说，他们需要一个能高效处理海量数据集、同时提供实时洞察而不推高成本的系统。

在[ 2024 年 8 月的西雅图 meetup](https://clickhouse.com/videos/supercharged-observability-clickhouse) 上，Temporal 的资深软件工程师 Sean Gillespie 讲解了团队如何构建一套创新的可观测性系统，他们称之为 Chronicle。借助 ClickHouse，他们做到了查询保持快速、基础设施成本保持低位，同时还能扩展以满足不断增长的需求。

## 现代可观测性的挑战

可观测性对理解云上系统的健康状况至关重要——但它自带挑战，在 Temporal Cloud 这种高度多租户的环境里尤其如此。

可观测性的核心，在于能否收集并分析日志、指标和 trace，从而获得对系统性能和用户体验的洞察。「可观测性不只是理解 bug 和故障，」Sean 引用 Honeycomb.io 创始人 Charity Majors 的[说法](https://charity.wtf/2024/08/07/is-it-time-to-version-observability-signs-point-to-yes/)：「它是主动理解我们的软件、以及用户正在如何体验它——通过我们能收集、并且借助 ClickHouse 能高效查询的原始数据。」

对 Temporal 来说，最初的挑战是处理基数问题——它源于需要跟踪唯一值（例如 tenant ID），而这些值的数量会随租户数呈指数增长。在多租户系统里，租户与系统指标的每一种组合都会让数据集成倍膨胀，导致存储需求水涨船高、查询性能下降。

「在我们的场景里，如果你有一堆租户进入系统，又为了容纳新租户而加节点，那么系统产生的指标量是按平方增长的，」Sean 说。「这对我们是个巨大的问题。」

更复杂的是，还需要按租户和环境切分数据，以便快速定位并解决影响特定客户的问题。Sean 和 Temporal 团队意识到，要这样扩展可观测性，必须有一套全新的方案——一套能在实时条件下高效管理和查询如此海量数据的方案。

## 用 ClickHouse 构建 Chronicle

2023 年，Temporal 开始构建新的可观测性系统 Chronicle。他们选择了 ClickHouse 这个面向列的 OLAP 数据库，原因是它相对 Prometheus、Graphite 这类传统时序数据库有优势，也因为 Sean 所说的 ClickHouse「相当出色的技术」这一口碑。

据 Sean 说，项目开始时团队两个主要目标之一，是让字段基数不再成为扩展性顾虑。「我们希望可观测性系统拥抱基数，尽可能吞下更多数据，」他说。

Temporal 的另一个主要目标，是启用过去不可能实现的新查询模式。「这对我们的开发者成功（developer success）组织非常重要，」Sean 说。「我们想深入进去，看清客户究竟遇到了哪类问题。」

在西雅图 meetup 上，Sean 进一步分享了 Chronicle 的三个关键组成部分：分布式表、表结构优化，以及写读聚合。

## 分布式表

Chronicle 最重要的特性之一，是它在 ClickHouse 内部对[分布式表](https://clickhouse.com/docs/en/engines/table-engines/special/distributed)的使用。Temporal 的业务横跨全球 14 个区域，但为了控制成本，他们把可观测性数据收敛到五个中心 hub，每个 hub 各有一个专用的 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务。

通过使用 AWS PrivateLink，他们把数据在区域之间流动时的出口费用降到最低——离开某个区域的全部带宽，费用通常在每 GB 2 到 9 美分之间。取而代之的做法是：把查询推到数据所在的区域，从而在不搬运大量跨区数据的前提下完成高效处理。

「我们努力让数据保持静止，留在它产生时所在的那个可用区，这样就不会因为数据每次离开该区而被计费，」Sean 说。「这套系统在设计上就是要尽可能便宜地把数据送进 ClickHouse。」

## 表结构优化

Chronicle 的表结构经过精心设计，针对 Temporal 最常见的查询做优化。日志用基于 cluster、namespace 和 timestamp 的排序键组织，确保针对特定租户或环境的查询能高效执行。这个结构意味着，即便在大数据集上跑复杂的调查型查询，Temporal 也能维持高性能。

正如 Sean 所解释的：「这个排序键的选择为调查型查询提供了非常扎实的性能」，让下钻到特定日志或指标变得更容易。这种「表结构优先」的做法，是帮助 Chronicle 随 Temporal 客户群一同扩展的关键。

> 💡 **译注**：这里把 `cluster, namespace, timestamp` 放在排序键前缀，本质上是拿「谁在看」当第一维度而不是「什么时候」。可观测性查询通常从「某个租户在某段时间出了什么问题」出发，tenant/cluster 的过滤性远强于时间——一个租户的数据往往只占全量的千分之一甚至更少。反过来若以 `timestamp` 打头，虽然时间范围能收窄扫描，但同一租户的数据会被打散在所有 part 里，调查型查询就退化成大范围扫描。这也是为什么 Dash0 那类平台会选 `ResourceHash` 在前、再靠按天分区补时间维度。

## 写时聚合

Temporal 还受益于 ClickHouse 对[物化视图（materialized view）](https://clickhouse.com/docs/en/materialized-view)的支持——它同时允许写时聚合和读时聚合。许多可观测性工具因为灵活性而选择读时聚合，Temporal 则策略性地两者都用。写时聚合用于需要快速加载的仪表盘，为常见查询提供实时响应；读时聚合用于更偏探索性的查询。

举例来说，在 ClickHouse 上，与请求耗时相关的查询——比如展示延迟模式的热力图——可以在 50 毫秒内渲染完成，从而带来更好的系统监控，也就是 Sean 所说的「真正的实时性能」。

「我们用这个来优化常见仪表盘查询，让仪表盘几乎瞬间加载，」他说。「我们能做到这点，是因为在 ClickHouse 摄取算力的整体盘子里，物化视图的操作相对便宜。」

## 性能的大幅提升

用 ClickHouse 实现 Chronicle 之后，Temporal 取得了一系列显著成果。他们的摄取系统现在每秒处理多达 15 万行，单个 CPU 核在峰值效率下能处理每秒 6 万行。Sean 说[异步插入](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts)「重要得难以置信」，他解释道：「我们发现，使用带五秒等待窗口的异步插入，在同样的计算配置下可以摄取多得多的数据。」

除了摄取速度，系统还交付了「极快」的查询性能，写聚合表的查询结果在 200 毫秒内返回——这对实时监控仪表盘尤其有价值。Chronicle 在数据压缩上也表现亮眼，其最大的表达到 36.59 倍的压缩比（Sean 指出这「是 ClickHouse 官网宣传数字的三倍」），很大程度上归功于对 tenant ID 及其他低基数字符串的高效处理。

最后，Sean 强调团队对整体系统优化很满意：「ClickHouse 的写时聚合在查询性能上尤其令人印象深刻，让我们的内部仪表盘显得非常敏捷。」

## 前路

在 Chronicle 成功的基础上，Temporal 继续探索强化可观测性的方式。Sean 提到一个潜在的改进方向是走向无 schema 摄取（schemaless ingestion），这可以降低新数据源接入时管理表结构的开销。Temporal 在探索的另一个想法，是把查询和摄取的计算池分开。这一改动能确保重查询不干扰摄取过程，从而带来更高的系统稳定性。

「我对 Temporal 使用 ClickHouse 的方式非常兴奋，」Sean 说。随着团队持续创新，他们有信心 ClickHouse 会继续是其可观测性战略的基石。它的灵活性与性能已经对 Chronicle 的扩展至关重要，而这个数据库也有望支撑平台的持续增长，让他们以难以匹敌的速度、效率和可扩展性处理不断增长的数据量。

想更深入了解 ClickHouse，看看它如何为你的组织带来实时可观测性？[免费试用 ClickHouse Cloud 30 天。](https://clickhouse.com/cloud)

## 总结

- **基数不是必须牺牲的东西**：把「字段基数」当作设计约束而非要绕开的敌人，才能真正支撑多租户可观测性；代价是要接受 schema 与排序键必须重设计。
- **数据不动、查询动**：14 个区域收敛到 5 个 hub、把查询推到数据所在处、用 PrivateLink 走内网，这套组合是控制跨区出口费用的核心手段。
- **写时与读时聚合不是二选一**：固定仪表盘走 materialized view 换毫秒级加载，探索性查询保留读时聚合换灵活性，两者的算力成本结构完全不同。
- **吞吐的关键在批量而非机器**：5 秒等待窗口的异步插入让同样的计算配置吞吐显著提升，说明「攒批」这件事对 ClickHouse 写入路径的收益往往大于堆硬件。
- **压缩比会好于预期**：低基数字符串（tenant ID 这类）是列存压缩的最佳素材，36.59 倍这个数字提示实际部署中的存储成本估算可以更乐观一些。
- **下一步的瓶颈在隔离**：分离查询与摄取的计算池、走向 schemaless 摄取，都指向同一个方向——让重查询不再与写入争抢同一批资源。
