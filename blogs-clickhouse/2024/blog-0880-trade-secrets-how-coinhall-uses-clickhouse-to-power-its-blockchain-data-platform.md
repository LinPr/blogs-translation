# 商业机密：Coinhall 如何用 ClickHouse 支撑其区块链数据平台

> 原文标题：Trade secrets: How Coinhall uses ClickHouse to power its blockchain data platform
> 原文链接：https://clickhouse.com/blog/trade-secrets-how-coinhall-uses-clickhouse-to-power-its-blockchain-data-platform
> 发布日期：2024-08-14
> 原文作者：ClickHouse

---

## 核心要点

- Coinhall 是一个聚合 **23 条区块链** swap 数据的全链交易终端，2021 年成立，最初建在 BigQuery 上。
- 迁移动因很直接：BigQuery 上查询平均要 **2 秒**，且每天跑 **200 万次查询**、扫描 **150 TB+** 数据，每月花费数千美元却拿不到理想性能。
- 2021 年 10 月先迁到 QuestDB（比 BigQuery 好，但 2022 年中因开发资源和功能不足而不满），2022 年 7 月开始迁 ClickHouse，10 月完成主力切换。
- 选型对比 Rockset、SingleStore、Snowflake、ClickHouse：K 线查询 **20 ms** 对比其他方案 **400 ms 以上**；最新价查询 **8 ms**（SingleStore 45 ms）；`ASOF JOIN` **50 ms**，而 Snowflake 要 **20 分钟**、Rockset 直接超时。
- 成本对比同样悬殊：三个托管方案每月最高 **2000 美元**，自托管 ClickHouse 只要 **50 美元**，且只需 **4 vCPU / 16 GB RAM**。
- 三项关键优化：按[稀疏主索引指南](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)调优查询、用 `AggregatedMergeTree` 加物化视图解决 `LIMIT BY` 全表扫描、尽量规避 sort-merge join。

## 导读

这是一篇客户案例，讲的是新加坡团队 Coinhall 在两年内换了三次数据库的完整路径：BigQuery → QuestDB → ClickHouse。故事的有价值之处不在于「ClickHouse 更快」这个结论，而在于它把三类典型负载的性能差距量化了——K 线图、最新价、`ASOF JOIN`，分别对应范围扫描、点查和区间对齐，正好覆盖了交易类产品的主要查询形态。同时它也诚实地记录了迁移的代价：三四个服务同时搬、花了三个月、以及「数据库只和它最慢的那条查询一样快」这个现实。对正在评估时序/行情类数据库的团队，这篇给的是可以直接对照的数字。

---

原文此处嵌入了一段 YouTube 视频：[Aaron Choo 在 meetup 上的分享](https://www.youtube.com/watch?v=za59qlT54T8)。

[Coinhall](https://coinhall.org) 是一个全链交易终端，提供实时价格图表，并通过聚合 **23 条不同区块链网络**的 swap 数据来优化交易机会。该平台成立于 2021 年，为用户提供全面的交易工具，以及去中心化交易所上尽可能优的 swap 汇率。

要管理来自多个来源的海量区块链数据，Coinhall 需要一流的性能与可扩展性。速度决定了实时分析能否成立，也决定用户能否及时做出交易决策；而成本效率则让运营开销保持在低位，帮助公司维持竞争力、有效配置资源，并支撑未来增长。

两年前，Coinhall 联合创始人兼 CTO Aaron Choo 主导了 Coinhall 数据架构的改造。在最近一次[新加坡 meetup](https://clickhouse.com/videos/powering-coinhalls-real-time-blockchain-data-platform) 上，Aaron 详细讲述了这次转型，包括他们实施 ClickHouse 以来取得的亮眼成果。

## 最初的样子

Aaron 在 2021 年 8 月把 Coinhall 做成了一个他自己所说的「单人周末项目」。当时他还是新加坡国立大学计算机科学专业的学生，几乎没有职业经验，更谈不上数据库管理系统的知识。

他最初把平台建在 BigQuery 上，因为他在大学里用过 Google Cloud Platform，而且 BigQuery 提供了还不错的免费额度。Aaron 说，这套方案运行了一段时间都还不错，但团队最终撞上了问题，最明显的是性能与成本。

「查询平均要跑大约两秒」，Aaron 说。「对其他场景这可能不是问题，但我们是一个面向消费者的交易产品，如果光是加载数据就要等上几秒，那就是个问题。」

他们也很快用光了 BigQuery 的免费额度——每天执行 200 万次查询、扫描超过 150 TB 数据。发现自己每月花几千美元却换来平庸的性能后，他们知道该变了。

### 选择 ClickHouse

Aaron 很快 Google 了「time series database」，找到几个选项，在 2021 年 10 月把平台迁到了 QuestDB。选择 QuestDB 的部分原因是，他想要一个能自己管理的方案。相比 BigQuery 它是个进步，但到 2022 年中，他开始对这个数据库缺乏开发者资源和功能感到沮丧。

这一次，为了找到真正能长期使用的方案，他做了更全面的调研，对比网上的评测和第三方 benchmark，寻找最契合 Coinhall 需求的选项。在这个早期评估阶段，他发现 ClickHouse 除了复杂度之外在各方面都有优势——而复杂度这件事，他知道自己能掌控。

「作为开发者，你总是可以学习、改进，让自己的体验变好」，他说。

在评估过程中，Aaron 重点考察了各个数据库处理 K 线（candlestick）查询的能力。K 线图对 Coinhall 这类交易平台至关重要，它把一段时间内的价格变动可视化，展示每个交易周期的开盘价、最高价、最低价和收盘价。要让 Coinhall 提供实时交易洞察，它需要一个能快速、规模化执行这类查询的数据库。

Aaron 把选择范围缩小到 Rockset、SingleStore、Snowflake 和 ClickHouse。性能上 ClickHouse 是明显的赢家：K 线查询 **20 毫秒**，其他数据库要 **400 毫秒**以上；最新价查询 **8 毫秒**，第二名 SingleStore 是 **45 毫秒**；`ASOF JOIN` 查询 **50 毫秒**，而 Snowflake 要 **20 分钟**，Rockset 直接超时。

在成本效率上 ClickHouse 同样轻松胜出。另外三个托管服务每月最高要 **2000 美元**，而自托管 ClickHouse 是成本最低的选项，每月只要 **50 美元**。拿到这些结果只用了 **4 vCPU 和 16 GB 内存**——对 Coinhall 这样规模不大但正在成长的初创公司来说，这是理想选择：既要压低运营成本，又要保证高性能。

![coinhall-img1.png](https://clickhouse.com/uploads/coinhall_img1_ac81e33cc1.png)

### 经验与优化

Aaron 和团队在 2022 年 7 月开始把平台迁到 ClickHouse。用 Aaron 的话说，「这并不容易，因为我们有三四个服务在跑。」但到 10 月，他们已经全面切换到 ClickHouse 作为主数据库管理系统。

随着使用越来越熟练，Aaron 和团队做了一系列以提升速度和效率为目标的优化：

### 性能调优

正如 Aaron 所说，「一个数据库只和它最慢的那条查询一样快。」在实施早期，团队还在适应 ClickHouse 与其他数据库的一些差异时，遇到了拖慢某些查询的性能瓶颈。

Aaron 转向 ClickHouse 的文档，尤其是其中[关于稀疏主索引的指南](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)，他称这是「如果你想用 ClickHouse，最好的资源」。通过遵循最佳实践并精细调整查询，Aaron 和团队缩短了查询耗时，确保即使最复杂的操作也能高效执行。

### 高效的数据检索

团队面临的主要挑战之一，是 `Limit By` 子句的低效——取每个资产的最新价格必须用它，但它本质上会扫描整张表，从而造成性能瓶颈。

为了解决这个问题，他们引入了两项 ClickHouse 特性：`AggregatedMergeTree` 和物化视图。前者专为高效存储聚合数据而设计，让系统只保存最近的数据点，减少查询时需要扫描的行数。物化视图则会在新数据插入表时自动更新。通过创建只取最新数据的物化视图，Aaron 和团队确保查询执行时只扫描相关的行。

正如 Aaron 所指出的，这个组合通过降低取最新价格所需的计算量，提升了查询性能。结果是数据检索过程快得多、也高效得多，这对维持实时分析至关重要。

> 💡 **译注**：为什么 `LIMIT 1 BY` 会成为瓶颈，而不是简单的「加个索引」就能解决？因为 `LIMIT N BY expr` 的语义是「在按 `expr` 分组后每组取前 N 行」，它要求引擎先看到所有候选行才能确定哪一行最新——优化器没法靠主索引裁剪掉旧数据点。`AggregatedMergeTree` 配上物化视图的思路正好相反：**在写入时就把「每个资产只剩最新一条」这件事做完**，让表里的行数本身就只有资产的量级（几百到几千），查询时扫的行数从「全部历史成交」降到「资产个数」。代价是丢失历史明细，所以它只适合「最新价」这类只关心当前状态的查询；一旦要回溯历史，还是得去查原始明细表。

### 处理复杂 join

Coinhall 团队面对的第三个挑战是管理复杂的 join 操作，尤其是 sort-merge join——先把各表分别排序再合并。由于 ClickHouse 处理 merge join 的方式与其他数据库不同，Aaron 采用了另一种思路：尽可能避免 join，或者降低 join 的复杂度。

通过重新设计数据查询以减少对 join 的依赖，他们得以在不牺牲数据准确性或完整性的前提下保持高性能。

## 面向未来

在试过多个数据库之后，Aaron 和团队在 ClickHouse 上找到了理想的长期方案，让他们能基于实时分析交付一流的交易体验。展望未来，他们计划继续优化并扩大 ClickHouse 的使用范围，利用更多特性来增加新的交易工具、改善用户体验，并为 Coinhall 在未来数年成长为数据平台做好布局。

Coinhall 的 CTO Aaron Choo 表示："在 Coinhall，高效管理海量区块链数据对我们的消费者交易平台至关重要。最初我们用 BigQuery，但随着数据增长，它的成本和性能问题也随之而来。在探索了多个替代方案后，我们发现 ClickHouse 是明显的赢家。ClickHouse 在我们测试过的 Snowflake、Rockset、SingleStore 等数据库中性能大幅领先，并带来了 40 倍的成本节省。"

在此可以查看 Aaron Choo 在 meetup 上的[幻灯片](https://aaroncql.github.io/clickhouse-presentation-110724/1)。

想进一步了解 ClickHouse 以及它如何让数据操作更快、更高效，欢迎[加入我们的开源社区](https://clickhouse.com/slack)，或[免费试用 ClickHouse Cloud 30 天](https://clickhouse.cloud/signUp?loc=coinhall-blog)。

---

## 总结

- **交易类产品的查询形态很固定，可以据此选型。** K 线（范围扫描 + 聚合）、最新价（点查）、`ASOF JOIN`（区间对齐）三类负载覆盖了大部分行情查询，把这三条测出来基本就能判断数据库合不合适。
- **单位成本比绝对价格更重要。** 每月 50 美元对 2000 美元，差距不是靠压价拿到的，而是「4 vCPU / 16 GB 自托管」对「托管服务」这条路线差异带来的。
- **「查询平均 2 秒」在交易产品里就是硬伤。** 面向消费者的产品对首屏加载有心理阈值，几秒的等待会直接转化成流失，这类体验指标应当作为选型的硬约束而非参考项。
- **`LIMIT BY` 是最容易踩的性能坑。** 它语义上就是「每组取最新」，但实现上会扫全表；用 `AggregatedMergeTree` 配物化视图把数据预先收窄，是 ClickHouse 上标准的解法。
- **join 能少则少。** ClickHouse 的 sort-merge join 行为与其他数据库不同，把查询重写成宽表 + 预聚合，往往比重度调优 join 更划算。
- **迁移周期要按服务数来估。** 三四个服务、三个月，是 Coinhall 的实际节奏；不要指望能在一个 sprint 内搬完并调优到位。
