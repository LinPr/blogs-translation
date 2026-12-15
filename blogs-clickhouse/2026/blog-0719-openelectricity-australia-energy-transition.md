# 查询快 92 倍：Open Electricity 如何用 ClickHouse 实时追踪澳大利亚的能源转型

> 原文标题：92x faster queries: How Open Electricity uses ClickHouse to track Australia's energy transition in real time
> 原文链接：https://clickhouse.com/blog/openelectricity-australia-energy-transition
> 发布日期：2026-06-17
> 原文作者：ClickHouse

---

## 核心要点

- Open Electricity 用 ClickHouse 支撑一个开放平台与公共 API，对外提供澳大利亚实时能源数据，总量约 **10 亿条**记录，每天新增 **50 万条**。
- 从 Postgres + TimescaleDB 迁到 ClickHouse 后，同一个基准查询从 **313 秒**降到 **3.4 秒**，约快 **92 倍**；命中月度物化视图后进一步降到 **60 毫秒**。
- 硬件反而是「降配」：ClickHouse 跑在 **4 核 / 4 GB 内存 / 200 GB 磁盘**上，Postgres 用的是 **16 核 / 32 GB / 1.6 TB**。
- 架构核心是两张 `ReplacingMergeTree` 基表（`unit_intervals` 与 `market_summary`）加上**20 多张物化视图**，每张按一种聚合形态定制。
- 三个真实踩过的坑：`ReplacingMergeTree` 查询时不去重（要显式加 `FINAL`）、自动填充的物化视图与 `ReplacingMergeTree` 组合会产生「版本号抽奖」、以及横跨东西海岸时区的日期处理。
- 迁移采取灰度策略：新旧系统并行、按 endpoint 用 feature flag 切换，API 输出保持一致，用户完全感觉不到后端换了。

## 导读

这是一篇客户案例，来自 2026 年 2 月墨尔本 ClickHouse meetup 上 Open Electricity 开发者 Nik Cubrilovic 的分享。它回答的问题是：当一张表有十亿行、每五分钟就有一批新数据进来、还要对全球三百家机构实时提供 API 时，Postgres 加 TimescaleDB 的组合会在哪里撑不住，换成一个真正的 OLAP 引擎又能换来什么。文的三个数字很清楚——92 倍、60 毫秒、四分之一不到的硬件——但更值得一读的是「迁移踩坑」那一节：`FINAL` 陷阱、物化视图的版本号 hack、时区被揉烂的二十处。这些细节对任何准备把分析负载从 Postgres 挪出来的人都直接可用。

---

## 摘要

* Open Electricity 用 ClickHouse 支撑一个开放平台与公共 API，对外提供澳大利亚的实时能源数据，规模约 10 亿条记录。
* 从 Postgres 与 TimescaleDB 迁到 ClickHouse 带来了 92 倍的查询提速，一个基准查询从超过 5 分钟降到 3 秒出头——走物化视图则是 60 毫秒。
* ClickHouse 用的硬件明显更少：4 核、4 GB 内存、200 GB 磁盘，对比 Postgres 的 16 核、32 GB 内存、1.6 TB，成本只是零头。

澳大利亚的电网正在发生一件值得注意的事。在这场大规模转型之中，它已经成为全球最受关注的能源系统之一。

「二十年前，电网挺无聊的，」Nik Cubrilovic 说。他是 [Open Electricity](https://openelectricity.org.au/) 的开发者，这个开放平台专门追踪澳大利亚的电力转型。那时候全国有一百来个发电设施——燃煤电站、Snowy 水电计划、几座燃气电厂。「大概一年新增或退役一个设施，」Nik 说。

仅 2025 年一年，澳大利亚就登记了 40 个新设施。而且电网不只是变大。「电网的构成也在变化，」Nik 强调说，这些新设施里超过一半是电池储能。「燃煤电站的装机容量在下降，而电池、光伏和风电真的起来了。」

![](https://clickhouse.com/uploads/openelectricity_jun2026_image1_a384eadde2.png)

*1999 年以来澳大利亚按燃料类型划分的发电装机容量。煤电（黑煤与褐煤）下降，电池（深蓝）、光伏（黄）和风电（绿）在近几年大幅上升。*

「这正是我们的电网有意思的地方，不只是对澳大利亚，对全球都是，」Nik 说。「全世界有很多监管机构和研究人员都关注澳大利亚的能源数据，想看我们如何应对由此产生的那些挑战。」

在 [2026 年 2 月的墨尔本 ClickHouse meetup](https://clickhouse.com/videos/202602-melbourne-meetup-openelectricity) 上，Nik 分享了 Open Electricity 如何让这些数据变得可用、是什么促使他们把十亿多行数据迁到 ClickHouse，以及为什么他认为 ClickHouse 加 Postgres 是一对「魔法组合」。

## 十亿行，还在涨

Open Electricity 的数据来自两个电网：覆盖东部各州（从塔斯马尼亚到昆士兰北部）的 NEM，即国家电力市场（National Electricity Market）；以及西澳大利亚的 WEM，即批发电力市场（Wholesale Electricity Market）。每五分钟，每个发电机组就上报一次它发了多少电，监管机构随后把这些数据发布成 Nik 形容的「非常别扭的 CSV 文件」，Open Electricity 必须解析并富化它们。

Nik 解释说，电网是有层级的。每个网络由设施组成，每个设施由机组组成，每个机组有自己的燃料技术类型。「一座燃煤电站可能有四台不同的机组，」他说。「一个风电场可能有 30 台不同的风力发电机。」

数据分成三类：市场数据（每个地区的价格、需求、发电量和预测）、按机组按时间间隔记录的发电数据（可回溯到 1999 年），以及 Open Electricity 在监管机构的四位数字代码之上整理出的设施数据，每个设施覆盖 100 多个字段。加起来大约 10 亿条记录，平台每天再增加 50 万条。

只要到 Open Electricity [网站](https://openelectricity.org.au/)上随便点开几张图，就能感受到这个规模。默认的 7 天视图要画三万两千多个数据点——每小时 12 个五分钟区间、一天 24 小时、七天、跨 16 个燃料技术分组。而回溯到 1999 年的全时段视图，需要从那张十亿行的表里聚合大约 4500 万个数据点，用户还可以按地区、燃料类型或可再生/不可再生来切分。所有这些都通过一个公共 API 实时提供，使用者是约 300 家公司和机构。

![](https://clickhouse.com/uploads/openelectricity_jun2026_image3_238c75f05e.png)

*Open Electricity 的默认视图，展示七天内按燃料技术类型划分的发电量。*

![](https://clickhouse.com/uploads/openelectricity_jun2026_image2_e5175d3c0f.png)

*全时段视图，从可回溯到 1999 年的数十亿个五分钟数据点聚合而来。*

对 Nik 来说——他在金融、加密以及两者之间的各种领域都工作过——能源数据在强度和复杂度上没有对手。「电力网络极其复杂，要从数据里讲出它的故事，解析过程本身就很精细。」

这种复杂度不会因为你把数据放进数据库就消失。对一个要向全球数百家机构、每天每五分钟提供实时数据的小团队来说，把基础设施做对极其重要。

## 从 TimescaleDB 到 ClickHouse

多年来，Open Electricity 跑在 Postgres 与 TimescaleDB 的组合上。但面对十亿行还在增长的规模，这套配置开始吃紧，有些查询要跑五分钟以上。最糟的是市场数据与发电数据之间的 join。正如 Nik 所说，「基于一个时间区间做 join、然后又要扫过十亿行，很快就变得非常昂贵。」

TimescaleDB 确实缓解了一部分。它的时序函数，尤其是 `time_bucket` 和 `time_bucket_gapfill`，对一个充满空洞的数据集很有用——因为发电机组并不是持续运行的，join 之前先补 null 是常态需求。

但它也有严重限制。连续聚合（continuous aggregates）不支持 `time_bucket_gapfill`，物化视图里也没有时区处理——这是个问题，因为正如 Nik 解释的，「我们要处理东海岸时区，又要把它和西海岸时区加总，还得在其上给出一个全澳视图。」在连续聚合上查询依然慢，刷新物化视图会锁表。团队最后只能把大查询单独 select 出来、手工把结果写进另外的表。

物化的思路是对的。他们需要的是一个专门为 OLAP 打造的引擎。「我用 ClickHouse 的时间比 ClickHouse 成为一家公司的时间还长，」Nik 说。「它是列存，压缩很好，查询也容易得多……如果你会 SQL，很快就能上手那些 ClickHouse 特有的函数。」

它还提供了针对不同聚合模式的[多种引擎类型](https://clickhouse.com/docs/engines/table-engines)、[明确的性能收益](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast)，以及 Nik 和团队充分利用的[物化视图](https://clickhouse.com/docs/materialized-views)。「我们有太多种方式来表示能源数据，基表建好之后，在 ClickHouse 里建物化视图的代价非常低，」他说。「我们现在跑了 20 多张，而且一直在加。如果发现某个查询是热点，我们就为它新建一张物化视图，然后把查询指过去。」

## 快 92 倍的新架构

把 ClickHouse 加进技术栈之后，Open Electricity 的架构干净地分好了工：Nik 称之为「两全其美——重的交易型数据还在 Postgres，但所有分析型负载现在都跑在 ClickHouse 上。你很难找到什么负载是它啃不动的。」

ClickHouse 配置的核心是两张表：`unit_intervals` 存每台机组每五分钟的发电量、排放和市场价值数据；`market_summary` 存每个地区的价格与需求。两张表都用 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)，这是 ClickHouse 专为去重设计的引擎类型之一。「ClickHouse 的[文档](https://clickhouse.com/docs/)和围绕它的 [GitHub 社区](https://github.com/ClickHouse/ClickHouse/discussions)都非常好，」Nik 说。「你可以从中了解各种引擎类型以及各自该在什么时候用。」

在这两张基表之上是一组有层级的物化视图，每一张都为一种聚合模式做了调优。「查询非常快，」Nik 说。「那些在 Postgres 上要花几分钟的查询，现在毫秒级返回。」

为了认真做性能对比，团队在两个系统上跑同一个查询：按燃料技术聚合全时段能源数据、按月份分组、回溯到 1999 年。Postgres 用了 313 秒，ClickHouse 用了 3.4 秒。「所以大约快 92 倍，」Nik 说。「而且还能更好，」他补充道，指出走月度物化视图时同一个查询只需 60 毫秒就返回。

Nik 很快指出，这个基准并不是同硬件的对比。Postgres 跑在 16 核、32 GB 内存、1.6 TB 磁盘上；ClickHouse 跑在 4 核、4 GB 内存、200 GB 磁盘上——硬件只是零头，成本也是零头。

## 迁移中学到的

Nik 和团队选择了渐进迁移：新旧系统并行运行，流量一点一点切过去。feature flag 让他们能按 endpoint 在两个系统间切换，同时保持 API 输出完全一致，用户从不知道自己在打哪个库。他们可以把一定比例的用户分到其中一边，对比结果，确认无误后再往前切一步。

「ClickHouse 的运行成本低到你可以在需要的时间里一直并行跑着把它打磨好，」Nik 说。「你完全可以在上班时间起一套 ClickHouse schema、让它跟现有负载并行跑，然后一点一点切过来。」

虽然他们对最终结果很满意，但过程中不得不绕过几个「坑」。第一个是 Nik 称为「FINAL 陷阱」的东西。ClickHouse 的 ReplacingMergeTree 引擎在查询时并不会去重，除非你在查询里显式加上 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier)。「理解 ClickHouse 的架构方式很重要，」Nik 说，否则你可能会「某天早上醒来发现所有数据都翻倍了」。

第二个更微妙一些。把自动填充的物化视图与 ReplacingMergeTree 组合在一起，按 Nik 的说法会变成一场「灾难」：部分完成的日聚合会在「版本号抽奖」中赢过完整的聚合。团队想出了一个巧妙的 hack：把数据完整度直接编进版本号，这样一个含 288 个区间的完整当日回填永远排在只有 10 个区间的自动填充聚合之上。

时区也带来了麻烦。东西海岸的数据流过 Python 后端、多个 driver 和一个 JavaScript 前端，整条链路里大约有 20 处会碰日期。「如果你在带时区和不带时区的字段之间来回倒，它一定会被揉烂，」Nik 说。他建议从第一天起就把 [DateTime64](https://clickhouse.com/docs/sql-reference/data-types/datetime64) 统一成 UTC。

其他坑包括回填期间的内存管理（ClickHouse 偏好[批量插入](https://clickhouse.com/docs/optimize/bulk-inserts)，团队发现把数据切成 3 天一个窗口、每批 2 万条记录是最高效的做法），以及磁盘空间——那些「out of memory」错误往往其实是 ClickHouse 在大操作时把临时磁盘空间用完了。Nik 还建议把超时时间与操作类型匹配：面向用户的查询几秒就超时，而回填和优化这类长任务要给足空间。

「这里每一处细节我都能讲上好几天——我们的代码库里积累了大量的经验，」他笑着说。

> 💡 **译注**：这里的「版本号抽奖」值得展开，因为它是把增量聚合硬塞进 `ReplacingMergeTree` 时最容易踩的坑。`ReplacingMergeTree` 只保证「同一个排序键、版本最大的那行胜出」，它不知道哪一行的语义更完整。自动填充的物化视图按批次触发，很可能在当天只来了一小部分数据时就写出一行「今天的聚合」，而这行的版本号比后来那份完整回填更大——于是最终留下的是那份残缺结果。把区间数量（288 表示完整的一天）编进版本号，等于把「完整度」这个业务语义提升成排序键的一部分，让引擎的规则和你的规则对齐。这也解释了为什么迁移前要先想清楚「同一排序键下多个版本代表什么」，而不只是「有没有重复」。

## ClickHouse + Postgres =「魔法组合」

迁移到 ClickHouse 让 Open Electricity 团队能以过去不现实的方式查询数据——实时、大规模、十亿行、毫秒级。

Nik 用两个 demo 结束了演讲，展示这种速度和灵活性：一个是澳大利亚每座燃煤发电机的实时状态页，按每个五分钟区间显示容量与出力；另一个是一位前端开发者在同一天做出来的光伏发电热力图，逐小时追踪 2016 到 2025 年的光伏出力。「我们现在说的是毫秒级的查询，」Nik 说。

「Postgres 加上 ClickHouse 是一对魔法组合，」他继续说。「Postgres 承接所有关系型负载，ClickHouse 承接所有分析型负载。这套方案对我们非常有效，让我们能以过去做不到的方式查询数据。」

对一个追踪着全球最受关注能源转型之一的非营利小团队来说，正是这套组合让研究人员、记者和政策制定者能实时看到澳大利亚电网正在发生什么，并把这幅图景分享给世界其他地方。

---

## 开始使用

想知道 ClickHouse 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-897-get-started-today-sign-up&utm_blogctaid=897)

---

## 总结

- **92 倍这个数字要连带硬件一起读。**313 秒到 3.4 秒是在 Postgres 用 16 核 / 32 GB、ClickHouse 用 4 核 / 4 GB 的条件下得到的，也就是说性价比的改善比 92 倍还大。评估自己的迁移时，应该按「同样的查询、更少的机器」去比较，而不是两台同规格机器。
- **`FINAL` 不是一个可选优化项，而是 `ReplacingMergeTree` 语义的一部分。**不加 `FINAL` 就读不到去重后的结果——后台归并是异步的，随时可能有一批重复行还躺在里面。这一点与「已经 merge 过了」的直觉正好相反，是这套引擎最常见的误解来源。
- **物化视图 + 去重引擎的组合要设计版本号语义。**自动填充的视图按批次触发，天然会在数据不完整时写出结果；如果不把「完整度」编进版本号或排序键，「版本最大者胜」的规则就会挑中残缺的那一行。
- **时区应该在链路入口统一成 UTC。**二十处会碰日期的环节、跨东西海岸的聚合、再加上前端 JS，任何一处时区不一致都会被放大成看起来「数据错了」的问题。作者的方案是从第一天起统一 `DateTime64` + UTC。
- **「Postgres 管关系、ClickHouse 管分析」是可复用的分工。**这个划分让每一边都在自己擅长的负载上工作，也解释了为什么灰度迁移可以做得这么从容：两边输出一致的 API，切换成本就只剩 flag。
- 一句话概括：这个案例的价值不在 92 倍本身，而在它把「从 Postgres 迁到 ClickHouse 会遇到的三个具体坑」写清楚了——那些坑与引擎的架构假设有关，与 SQL 写得好不好无关。
