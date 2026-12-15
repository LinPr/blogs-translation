# 从批处理到流式：AMP 从开源版走向 ClickHouse Cloud 的数据之旅

> 原文标题：From batch processing to streaming: AMP’s data journey from open-source to ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/amp-clickhouse-oss-to-clickhouse-cloud
> 发布日期：2025-01-20
> 原文作者：Chris Lawrence

---

## 核心要点

- AMP 的分析产品 Lifetimely 服务 Ridge、True Classic、Hydroflask 等大量 Shopify 头部品牌，早期全部依赖**一台小 Postgres 服务器**，规模上来后报表性能开始拖不动。
- 旧架构是「每两小时把 Shopify 数据拉进 Postgres，每天两次同步到 ClickHouse」的批处理，数据经常**落后 30 小时**，故障时长达 **48–72 小时**，同步进程还需要一台 **1.2 TB 内存**的机器。
- 迁移到 ClickHouse Cloud 后改用 `Shopify webhook → Amazon EventBridge → AWS Lambda → Kinesis Data Firehose → S3 → ClickHouse Cloud` 的持续流式管道，彻底摆脱批处理。
- 关键表引擎是 **ReplacingMergeTree**，允许直接插入更新、由 ClickHouse 负责去重合并；小批插入会成为瓶颈，因为 ClickHouse 更偏好**至少 1,000 行**的批次。
- 两个补丁解决了小批问题：**Firehose** 把零散更新缓冲成 S3 上的 JSON 文件，以及**异步插入（asynchronous inserts）**先在内存中攒批再落盘。
- 运维侧用 ClickHouse Cloud 的 **Terraform provider** 做 IaC，一套配置就能在 dev / testing / staging / production 各环境一键复现实例，配合自动扩缩容与自动更新。

## 导读

AMP 是一家为 Shopify 商家做电商增长分析的公司，它的旗舰产品要实时回答「这个 SKU 到底赚不赚钱」。这篇文章是 AMP 高级软件工程师 Chris Lawrence 在 2024 年 8 月墨尔本 ClickHouse meetup 上的分享整理。它讲了一个很典型的迁移故事：一开始把 ClickHouse 当作 Postgres 的「查询副本」用，结果被批处理同步的延迟和脆弱性折磨；最后用 webhook 加事件流做成了真正的实时管道。文中给出了每一步的具体技术选型和踩过的坑——尤其是「小批插入会拖垮 ClickHouse」这个几乎所有实时写入场景都会遇到的问题，以及他们如何用 Firehose 和异步插入绕过去。

---

> 视频：[Watch on YouTube](https://www.youtube.com/watch?v=3xK3AVjLMDc)

[AMP](https://useamp.com/) 是一个电商增长平台，为 Shopify 商家提供分析和优化店铺表现所需的工具。它诞生于一个朴素的想法：让那些往往要管理几十个互不相通应用的线上零售商日子好过一点。今天，AMP 支撑着 Shopify 上一些最大的品牌，包括 Ridge、True Classic、Hydroflask 等等。

AMP 的旗舰分析产品 [Lifetimely](https://useamp.com/products/analytics) 提供损益（P&L）、客户获取成本（CAC）、生命周期价值（LTV）和客户行为方面的洞察，帮助商家快速做出数据驱动的决策、提升盈利能力。但随着 AMP 的用户规模和平台扩张，对数据基础设施的要求也随之上升。数据复杂度和体量的增长，让提供商家所依赖的实时洞察变得困难，于是 AMP 开始寻找一个更可扩展的长期方案。

AMP 高级软件工程师 Chris Lawrence 在[2024 年 8 月墨尔本的 ClickHouse meetup](https://clickhouse.com/videos/amp-from-batch-processing-to-streaming) 上做了分享。他讲述了公司如何通过落地 [ClickHouse Cloud](https://clickhouse.com/cloud)，把数据管道从批处理转变成实时流式，同时提升了分析平台的速度与可靠性。

## 对一个长期方案的需求

在引入 ClickHouse 之前，AMP 依赖的是「一台小小的 Postgres 服务器」，Chris 说。它早期足以应付数据需求，但当 AMP 平台增长到支撑数千家 Shopify 店铺时，数据的复杂度和规模也跟着涨了上来。

「当你达到一定规模，性能就开始变慢，尤其是那种非常实时、非常动态的报表，」Chris 说。「它让我们没法做很多必要的预处理，而那些预处理正是为了交付商家真正看重的、快速而详细的报表。」

为了解决这些问题，AMP 最初是把 ClickHouse 作为 Postgres 的补充加进来。「我们把整个 Postgres 实例克隆进 ClickHouse，纯粹为了查询，」Chris 说，并称之为「一根了不得的数据管」。这种混合架构让 AMP 能处理更复杂的查询，也把压力从 Postgres 上卸下来——但它并不是完美的方案。

在批处理工作流下，来自 Shopify 店铺的数据每两小时被拉进 Postgres，每天两次把这些数据同步到 ClickHouse 供查询。这个过程「通常相当慢」，Chris 解释说，在两个系统之间传输和处理大量数据要花上好几个小时。

![diagram_1.png](https://clickhouse.com/uploads/diagram_1_23516d6002.png)

数据新鲜度成了大问题，尤其是 AMP 的商家期待实时洞察。「客户痴迷（customer obsession）是我们的核心价值观之一；我们真的很想给客户好的体验，」Chris 说。「而且习惯性地让数据落后 30 小时——因为把它从 Postgres 同步出来、通过网络传过去、再装进 ClickHouse 要花这么久——这绝不是什么好体验。」

这个过程还「相当脆弱」，Chris 补充说——同步过程中哪怕只出一次故障，系统就可能崩溃、需要重启。「我们经常遇到数据陈旧 48 到 72 小时的事故，」Chris 说。新客户在 Shopify 店铺里安装了 AMP 之后，要等两三天才能看到任何报表。

资源占用是另一个挑战。同步过程消耗大量算力，需要一台内存超过 1.2 TB 的服务器才能撑住数据负载。这种资源压力，加上长期存在的数据新鲜度问题，促使 AMP 团队去寻找一个更可扩展的长期数据方案，以支撑他们的持续增长。

## 迁移到 ClickHouse Cloud

AMP 迁移到 ClickHouse Cloud 由两个主要目标驱动：为客户保持数据的新鲜与灵活，以及构建一个可扩展的实时数据架构。

对商家而言，AMP 想砍掉报表延迟，并确保数据始终准确。旧系统一旦出现数据不一致，就要从 Shopify 全量重新摄取一遍——Chris 形容这个过程又慢、又靠人工、又莫名其妙地不透明。借助 ClickHouse Cloud 的实时架构，AMP 可以提供库存、客户行为和业绩方面的洞察，让商家快速而自信地采取行动。

在技术和「更有趣」的一面，按 Chris 的说法，AMP 的目标是用实时流式加速数据摄取、支持事件重放和数据备份，并把基础设施管理自动化。借助 Shopify 的 webhook 和 AWS 的事件流能力，他们着手构建一个灵活、可复现、由基础设施即代码（IaC）管理的数据环境。

![diagram_2.png](https://clickhouse.com/uploads/diagram_2_3a618cd04f.png)

AMP 转向 ClickHouse Cloud 的过程包含了一些巧妙的问题拆解和几个关键的 ClickHouse 特性。他们先用 Shopify webhook 接收实时更新，经由 Amazon EventBridge 路由，再用 AWS Lambda 处理。这套持续流式的架构让他们得以摆脱过时的批处理。

为了实时更新数据，AMP 使用了 ClickHouse 的 [ReplacingMergeTree 表引擎](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)，它允许直接插入更新、由 ClickHouse 负责去重（depublication）——这对快速准确的报表很有帮助。他们确实碰到了一个磕绊：用较小的批次插入数据会导致瓶颈，因为 ClickHouse 在**至少 1,000 行**的较大批次下表现最好。

![amp_1.png](https://clickhouse.com/uploads/amp_1_a6e368a904.png)

他们的解决办法是加入 Amazon Kinesis Data Firehose：它把较小的更新缓冲成 S3 上的 JSON 文件，在把数据送进 ClickHouse 之前消掉这些低效。他们还加了[异步插入](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)——Chris 称之为「一个非常棒、相当优雅的方案」——它先把数据暂存在内存里再写到磁盘。这缓解了频繁小批插入带来的压力，帮助 AMP 保持效率、让数据顺畅流动。

![amp2.png](https://clickhouse.com/uploads/amp2_9815fa59dd.png)

最后，借助 ClickHouse Cloud 的 Terraform provider，他们把基础设施管理变得顺畅得多。Chris 说，有了 IaC，他们可以创建可复现的实例，「覆盖我们所有环境——dev、测试、staging、生产，随你怎么叫——全都一键搞定」。再加上 ClickHouse Cloud 的监控、自动扩缩容和自动更新，AMP 现在有了支撑增长所需的灵活性，而无须承受通常的基础设施头疼。

{{< figure src="/images/posts/clickhouse/blog-0074-amp-clickhouse-oss-to-clickhouse-cloud/01-flow.svg"
    caption="AMP 的实时管道：Shopify webhook 触发事件，经 EventBridge 与 Lambda 处理后由 Firehose 缓冲成 S3 上的 JSON 批，再以异步插入写入 ClickHouse Cloud。" >}}

> 💡 **译注**：为什么「攒批」是这套架构里最关键的转折点？ClickHouse 的写入路径以 part 为单位：每次插入都会生成新的 data part，而后台 merge 要不断把 part 合并。小批高频插入会产生大量细碎 part，后台合并线程跟不上，查询时待合并的 part 越多、要扫描的文件就越多，最终表现为写入排队、查询变慢——这就是典型的 "too many parts"。把更新在 Firehose/S3 或异步插入缓冲区里先攒到千行以上，本质上是在用延迟换 part 数量，而这点延迟（秒级）相比旧架构的 30 小时完全不是一个量级。

## 一个对未来友好的数据基础

迁移到 ClickHouse Cloud 帮助 AMP 重新定义了自己的数据平台，也让 Shopify 商家拿到了保持竞争力所需的实时洞察。从容易产生延迟的批处理架构转向持续流式架构之后，AMP 能够交付及时的 analytics，帮助商家做出快速、自信、数据驱动的决策。

对 Chris 和 AMP 的工程团队来说，这次迁移简化了运维，也为增长打下了坚实可扩展的基础。新架构让基础设施管理更直接，同时保留了灵活性，使 AMP 能按需拉起实例、适应波动的数据负载。自动化的监控、更新和扩缩容意味着团队可以把精力放在创新而不是维护上。

借助 ClickHouse Cloud，AMP 构建了一个对未来友好的数据基础，让他们能够坚守对「客户痴迷」的承诺，为商家提供在当今电商格局中蓬勃发展所需的速度、准确性和适应性。

想了解更多关于 ClickHouse 的信息，以及它如何提升你公司数据基础设施的速度与可扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/blog/clickhouse-cloud-generally-available)。

---

## 总结

- **「把 ClickHouse 当 Postgres 的查询副本」只是过渡方案**：这个架构能缓解查询压力，但批处理同步本身仍是延迟和脆弱性的来源，AMP 最终必须换成事件驱动的持续写入。
- **ReplacingMergeTree + 直接插入更新**是实时场景的常用组合：写入侧不做 upsert，交给后台 merge 按排序键去重，读取侧用 `FINAL` 或聚合拿到最新值。
- **小批插入是这类架构的头号坑**：目标是让每批至少 1,000 行；Firehose 的 S3 缓冲和异步插入都是在写入侧做「攒批」，代价是秒级延迟。
- **运维复杂度交给云**：Terraform provider 让多环境实例可复现，自动扩缩容与自动更新让团队不必为容量规划投入人力——这是从自建集群换成 Cloud 最直接的收益。
- 适用边界：这套方案适合「数据源是事件流、读侧要求秒级新鲜」的 SaaS 分析场景；如果数据本身是天级批量（如对账、离线建模），批处理反而更省成本。
- 一句话：AMP 的迁移不是换了个更快的数据库，而是把「定时搬运数据」改成了「让数据自己流过来」。
