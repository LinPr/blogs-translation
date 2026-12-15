# Bullet 如何用 ClickHouse Cloud 为 DeFi 最快交易所提供实时分析

> 原文标题：How Bullet uses ClickHouse Cloud to give DeFi's fastest exchange real-time analytics
> 原文链接：https://clickhouse.com/blog/bullet-real-time-analytics
> 发布日期：2026-07-14
> 原文作者：ClickHouse

---

## 核心要点

- Bullet 用 ClickHouse Cloud 为每小时处理 **1.5 亿+ 行**事件的 DeFi 永续合约交易所做事件索引、实时分析与监控。
- 从 Databricks 迁移过来后查询延迟降低约 **10,000 倍**（10–15 秒 → 毫秒级），并**彻底省掉 DynamoDB 服务层**。
- 数据新鲜度从 **1–2 小时**缩短到 **5 秒以内**，成本与原来相当，却要处理**多 1000 倍**的数据、覆盖 staging/testnet/mainnet 三套环境。
- 接入链路：Rust indexer 从 sequencer 抓事件 → Kafka（AWS MSK）→ Redpanda Connect 分类路由 → ClickHouse Cloud 专用表，另有并行 S3 Glacier 灾备；已压测到 **每秒 300 万笔交易且零消息丢失**。
- 用 **ReplacingMergeTree** 解决去重，让整条管线变成幂等——出问题可以从 rollup 重放，ClickHouse 自动去重，不再需要 Spark 里那套全内存去重作业。
- 重计算的排行榜从 Databricks 上「60 分钟一次的 cron、跑 20–30 分钟」改成**每 10 分钟刷新的 refreshable materialized view**，必要时可提到每分钟。

## 导读

DeFi 一直卡在一个两难：链上结算慢、贵，而中心化交易所快但要托管资产——FTX 的崩塌把后者的风险摆到了台面上。Bullet 在 Solana 上以纯 Rust 的 app-specific rollup 做到 p50 约 500 微秒、p99 约 650 微秒的撮合速度，但「快」也带来一个新问题：区块链是状态机，不保留历史，用户想查上周的成交或报税记录时数据已经没了。这篇文章讲的是 Bullet 如何用 ClickHouse Cloud 补上这层历史与实时分析能力，以及从 Databricks 迁走之后延迟、新鲜度、成本各发生了什么变化。适合正在为「交易类实时应用」选分析引擎的团队。

---

当 Tristan Frizza 和联合创始人创办 [Bullet](https://www.bullet.xyz/) 时，他们心里有一个明确的缺口。过去五年，永续合约（perps）已经成为加密世界的主导交易产品，但大多集中在中心化交易所。FTX 这样的平台暴露了这个模式的风险：当你在中心化交易所交易时，资产由他们托管。FTX 崩塌时，交易者失去了一切。

替代方案 DeFi（去中心化金融）在理论上存在，但在实践中太慢、太贵，吸引不到严肃的交易者。在早期基于以太坊的交易所上，一笔交易可能花 20 美元、还要一分钟才结算。「对习惯了 Robinhood 或 Coinbase 的普通用户来说，这是巨大的倒退」，Tristan 说。

Bullet 是团队对 DeFi 能变成什么的押注。这个平台在同一个交易所里提供永续、现货和借贷。交易在区块链上结算，用户自己托管资产，整件事快到能让专业交易者用。用 Tristan 的话说：「我们想造一个『万有交易所』，你要的它都有，全部跑在区块链上，而且都很快……所以这个目标相当高远。」

Tristan 在 [2026 年 1 月新加坡的 ClickHouse meetup](https://clickhouse.com/videos/singapore-meetup-sierraresearch) 上讲了话，介绍了 Bullet 的亚毫秒级交易架构。他也分享了他们如何用 [ClickHouse Cloud](https://clickhouse.com/cloud) 做事件索引、实时分析、监控，以及从 Databricks 迁过来之后，查询延迟如何从 10–15 秒降到毫秒级、整整省掉一层服务层，同时处理的数据量多出 1000 倍而成本相当。

演讲视频见 [YouTube](https://www.youtube.com/embed/AmGnllMOM-0)。

## DeFi 核心处的延迟问题

在交易里，市场信息以光速传播。这也是华尔街公司花数百万美元在光纤线路和微波塔上的原因——只为了把价格信息在交易所之间传输的时间削掉几微秒。如果你在一个慢平台上做市报价，你就时刻暴露在风险里：套利者可以比你撤销报价更快地吃掉你的陈旧报价。做市商要求低延迟正是这个原因，也是深度好、流动性强的市场总是聚集在最快场所的原因。

这历来是 DeFi 的阿喀琉斯之踵。以太坊 L1 结算约需 15 秒。Solana 把它降到 400 毫秒，发布时令人惊艳，但对衍生品交易来说仍然太慢。近年最成功的 DeFi 交易平台之一 Hyperliquid，靠把基础设施在地理上集中，做到约 70 毫秒。币安作为中心化交易所可以做到 10–20 毫秒，但代价是放弃了让 DeFi 有价值的那种自托管与透明性。

「我们想，区块链历史上一直挺慢的」，Tristan 说。「我们能做得更好吗？能让它更快吗？能让市场信息传播得快得多，但用区块链的方式——人们拥有自己的资产，而不是把它放在某台中央服务器上？」他补充说，提速之后，「我们能获得多得多的流动性，能形成良好的市场，最终消费者能拿到非常好的深度，可以下很大的单，而不会承受大量滑点、在每笔交易上吃亏。」

Bullet 在 Solana 上作为 app-specific rollup 运行、纯 Rust 实现，达到亚毫秒级速度，比 Hyperliquid 或币安都快，其中 p50 约 500 微秒、p99 约 650 微秒。Tristan 强调了 p99 这个数字的价值：「如果你的中位数是一毫秒，但最坏情况是一秒，那你永远会在最坏情况上输掉」，他说。低抖动（可预测的成交，而不只是快）才是让做市商愿意提供流动性的原因，而流动性才让一个交易所有交易的价值。

![](https://clickhouse.com/uploads/bullet_jul2026_image2_bb6fd7343b.png)

*Bullet 主网的订单处理耗时：p50（绿）维持在 500μs 左右，p99（黄）约 650μs，六小时实盘交易中两者始终相差在 150μs 以内。*

## 为什么 ClickHouse 正好合适

Bullet 的交易基础设施解决了执行问题，却制造了另一个问题。区块链是状态机：它们处理交易并进入下一个状态，但不保留历史。「如果某人完成了一笔交易」，Tristan 说，「而他想回头为报税做审计，或者回看上周我做了哪些交易，那些信息基本已经没了，因为在这个意义上是无状态的。」

这正是 ClickHouse 的用武之地。Bullet 用 [ClickHouse Cloud](https://clickhouse.com/cloud) 把交易所发出的每一个事件都索引起来，让它在毫秒内可查。这些数据支撑三类主要用途：面向用户的功能，比如成交历史、盈亏图表和审计日志；实时分析，比如 24 小时成交量、排行榜名次和推荐奖励；以及内部监控——每分钟一次的状态快照喂给 Grafana 看板，在出问题之前通过 Slack 和 PagerDuty 告警团队（Tristan 在新加坡演讲*期间*就被 paged 了一次；「这说明它在工作」，他开玩笑说）。

区块链数据是只追加的，意味着 Bullet 从不更新旧记录，只增加新记录。每小时超过 1.5 亿行，这个体量很快堆起来。Tristan 说，ClickHouse 的[列式存储](https://clickhouse.com/resources/engineering/what-is-columnar-database)模型对这类负载是「完美契合」。这个数据库能在时序数据上做亚秒级查询，同时其「惊人的压缩比」相比 Bullet 之前把未压缩 JSON 存在 S3 里的做法，大幅降低了存储成本。同样，ClickHouse 的[原生 Kafka 集成](https://clickhouse.com/docs/integrations/kafka)「开箱即用」，让数据从 Bullet 的事件流直接流进数据库，不需要自建管道。

ClickHouse Cloud 的可靠性和易用性，与 Bullet 之前的处境判若云泥。「东西老是坏，而我得全维护，休假的时候也是……简直就是噩梦」，Tristan 说。「ClickHouse 很棒。我们把事件放进去，把分析放进去，监控、还有一堆别的东西。技术栈里的大部分事情我们都用它。它已经成了我们很多东西的一站式方案。」

## 把数据接进来：接入与去重

Bullet 的接入管线从 rollup 的 sequencer 开始。一个 Rust indexer 通过 WebSocket 监听 Tristan 所说的「每秒数千事件的疯狂消防水管」，把所有东西攒批进一个跑在 AWS MSK 上的 Kafka topic。Redpanda Connect 负责事件分类：读取每个事件、判断它是什么类型，并路由到相应的 Kafka topic（同时并行投一份到 S3 Glacier 做灾难恢复）。ClickHouse Cloud 直接消费这些 topic，把事件写进各自的专用表，而不是一个大而杂的数据库。Tristan 说，这让查询「非常快」，因为每张表都能按对该类事件最重要的字段来排序。

![](https://clickhouse.com/uploads/bullet_jul2026_image1_9844a0777c.png)

*Bullet 的接入管线：事件经 Rust indexer 进入 Kafka，Redpanda Connect 对它们分类并路由到 ClickHouse Cloud 的专用表，同时并行备份到 S3 以便恢复。*

这条管线已经压测到每秒 300 万笔交易、零消息丢失。在生产环境中，事件从 sequencer 发出到抵达 ClickHouse 不超过一秒。「它扩展得很好，也能很好地插进 ClickHouse」，Tristan 说。

Bullet 用到的更重要的模式之一是 ClickHouse 的 [ReplacingMergeTree 表引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)，它解决了去重问题。在高吞吐管线里，同一个事件可能到达不止一次（比如网络抖动、重试、重建索引）。在用 ClickHouse 之前，Bullet 用 Spark 跑去重作业，把所有东西都处理在内存里。这既贵、又难扩、还占时间——而创始人同时还在经营公司。用 ReplacingMergeTree 之后，每笔交易都有唯一的自增事件编号和交易哈希；ClickHouse 对 key 相同的记录只保留最新版本，用带索引的时间戳做决胜。

实际效果（Tristan 称之为 ReplacingMergeTree 的「超能力」）是整条管线变得幂等。如果哪里坏了，Bullet 可以从 rollup 重新索引，ClickHouse 会自动去重。「这替我们卸下了很多认知负担」，Tristan 说。「我们知道 trades 表里没有重复，数据是干净的，我们可以直接重跑管线、回填、做所有这些事。」

> 💡 **译注**：为什么「幂等」在这里比「去重」更值钱？去重只是删掉重复行，而幂等意味着**重放是安全的操作**——出故障时你不用先想清楚「重跑到哪一步了、哪些批次已写过」，直接从头再灌一遍即可。ReplacingMergeTree 用「相同排序键保留最新版本」把这件事交给存储引擎，去重不再是业务代码里的一个状态机。代价要说清：它在后台 merge 时才真正去重，`SELECT` 不保证立刻看不到重复行，因此查询侧通常要配 `FINAL` 或 `argMax` 去拿确定结果——那是为了换取写入路径的简单与吞吐。

## 简化后的服务层基础设施

在用 ClickHouse 之前，Bullet 在 Databricks 上跑分析。架构能跑通，但存在一个根本性的错配。正如 Tristan 解释的，Spark 光启动 JVM 和规划查询就要 5 到 30 秒。这使它太慢，无法向前端供数——而用户期待的是毫秒级出结果。

他的变通办法是每小时批量算好结果、推进 DynamoDB，再从那里提供查询。这也能跑通，但意味着要维护两套系统：一条批量管线和一个独立的键值服务层，而且数据永远是至少一小时之前的。「它有点不稳，我从来没为它感到骄傲」，他补充道。

ClickHouse 让 DynamoDB 这一层变得不必要了。查询在毫秒内返回，所以 Bullet 现在直接从 API 层调用 ClickHouse，连缓存都不用。「我被它的速度震到了」，Tristan 说。「你在 ClickHouse 上随便发个查询，大约 10 毫秒就回来了。我们甚至不再需要服务层。」

对更重的计算，Bullet 用 ClickHouse 的[可刷新物化视图](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)，它让你能按固定间隔调度视图重算，而不是每次插入都触发。交易排行榜是个好例子。计算盈亏排名需要把账户快照与存取款历史做 join，还要考虑存入的钱不应计入收益。这个查询横跨六个 CTE，带窗口函数和多个 join。

在 Databricks 里，这个查询作为 60 分钟一次的 cron 作业运行，执行本身要花 20–30 分钟，意味着排行榜数据更新时已经陈旧了最多 90 分钟。「这是个巨大的头痛」，Tristan 说。「对一个实时交易应用来说，这让它变得有点无聊、对很多人来说不够有吸引力」，他补充道。

在 ClickHouse 里，等价的 refreshable materialized view 每 10 分钟刷新一次，需要的话还能提到每分钟。正如 Tristan 所说：「它容易维护，而且开箱就跑得很好。」

## 结果：数据更快，活动部件更少

最终，从 Databricks 迁到 ClickHouse Cloud 把查询延迟从 10–15 秒降到毫秒级，约 **10,000 倍**的提升。「如果你在意构建实时应用或做实时分析，这正是 ClickHouse 真正发光的地方」，Tristan 说。「你能以疯狂的速度查数据。不用去用 Spark 这种要等很久的东西，你在毫秒内就能拿到结果。」

与此同时，数据新鲜度从 1–2 小时变成 5 秒以内，意味着交易者能近实时地看到自己的排行榜名次、推荐奖励和盈亏图表。月度成本与 Databricks 相当，但 ClickHouse 现在处理的数据多出 1000 倍，且横跨 staging、testnet 和 mainnet 三套环境。「这已经不是一个公平的比较了」，Tristan 说。

对一个精简的数据工程团队来说，ClickHouse Cloud 卸掉了大量与基础设施管理相关的维护负担。「作为一家快速成长的创业公司，能把这些工作尽量外包出去是件好事」，他说。「我不想一边坐在那儿跑集群、调参数、干这些活，一边还要招人、经营公司。」

有了 [ClickHouse Cloud](https://clickhouse.com/cloud)，Tristan 和团队简化了整个数据栈，用一个数据库取代了脆弱的多系统架构，规模化地承担接入、分析和监控。他们可以专注于构建 DeFi 里最快、功能最丰富的交易交易所，而不必让「一个人的数据工程团队」成为瓶颈。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1318-get-started-today-sign-up&utm_blogctaid=1318)

---

## 总结

- **低延迟交易所会「漏掉历史」，那是另一类数据库的活。** 状态机只保证当前状态，审计、报税、回看盈亏这些需求必须在链下留一份可查的不可变日志，只追加的列式存储正好对口。
- **把服务层干掉，比优化服务层更彻底。** 当查询只要 10 毫秒时，DynamoDB 那层「预计算 + 键值读取」的缓存架构就失去了存在理由，少一套系统就少一类故障和一份延迟。
- **幂等比去重更有价值。** ReplacingMergeTree 让重放成为安全操作，故障恢复从「小心地续跑」变成「直接重来」；但要注意它靠后台 merge 生效，查询侧仍需 `FINAL`/`argMax` 拿确定结果。
- **常规聚合与重计算要分开处理。** 大多数看板查询按需直查即可；只有跨多表 join、带窗口函数的排行榜这类重活才需要 refreshable materialized view 定时物化，刷新间隔就是数据新鲜度的下限。
- **「成本相当但数据量多 1000 倍」比单纯降价更说明问题。** 换了引擎之后不是把同一件事做便宜了，而是原来付不起的分析现在能做了——这才是评估迁移时该看的指标。
