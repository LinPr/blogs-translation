# Padlet 如何用 ClickHouse Cloud 支撑实时课堂分析

> 原文标题：How Padlet uses ClickHouse Cloud to power real-time classroom analytics
> 原文链接：https://clickhouse.com/blog/padlet
> 发布日期：2026-03-30

---

## 核心要点

- Padlet 的产品被 **246 个国家中的 242 个**使用，月独立用户约 **4,000 万**，事件量达数十亿级；这样的规模让「用 Postgres 就够了」的简单方案直接出局。
- 需求清单有五条：实时、快、免运维、成本可持续、长期可用；团队约 65 人且**没有专职数据团队**，所以「set up and let it run」是硬约束。
- 选型时 ClickHouse 在摄取速度上表现突出，`MergeTree` / `AggregatingMergeTree` 的紧凑存储与激进裁剪、以及 materialized views 的支持，共同构成了性能收益。
- 交互时长没有用复杂的客户端逻辑推断，而是让活跃会话每 **30 秒**发一个 heartbeat 事件，每个事件代表一段固定长度的参与时长。
- 摄取走 ClickPipes，与既有的内部事件管道在 ClickHouse 汇合；预聚合靠 materialized views，去重计数用 `HyperLogLog`（`uniqCombined` 一类 sketch）。
- 从初始搭建到生产上线约 **1 个月**；上线后单月摄取约 **80 亿**事件，承载约 **14 req/s**（原目标 10），查询延迟中位数 **45 ms**、P99 **690 ms**。

## 导读

这是一篇客户案例，价值不在功能罗列，而在它把「一个小团队能维护的实时分析系统」的边界条件讲清楚了：约 4,000 万月活、数十亿事件、没有数据团队、要求一周内不改代码就上线。文章给出的关键工程决策只有三个——用 heartbeat 事件近似参与时长、用 ClickPipes 省掉自建摄取管道、用 materialized views + HyperLogLog 把查询压到毫秒级。读者可以据此判断自己的场景是否真的需要重型方案，以及「实时」到底该在链路的哪一段兑现。

---

[Padlet](https://padlet.com/) 打造的工具有一个共同目标：帮老师把课程、提示词和课堂活动变成学生能直接参与的东西。产品天然是视觉化的，设计初衷是让课堂材料显得亲切，而不是正式、刻板。这一切都服务于公司自己描述的那句使命——「为好的教育做软件」。

「我们相信好的教育是孩子学会好奇与创造，也是他们学会协作，」Padlet 增长副总裁 Zoheb Jamal 说。「我们想做的产品，是老师能用来创造视觉上惊艳、孩子觉得有趣并愿意参与的内容。」

今天，Padlet 在全世界 246 个国家中的 242 个被使用。「还有四个国家没拿下，」Zoheb 开玩笑说。「我们很有信心把它们拿下。」随着覆盖面扩展到数千万独立用户，团队开始看到一个越来越大的缺口：老师想怎么用课堂数据，和分析实际怎么交付给他们，两者之间对不上。

Zoheb 在我们[最近的新加坡 ClickHouse meetup](https://clickhouse.com/jp/videos/singapore-meetup-padlet-25sep25) 上做了分享，讲 Padlet 如何用 [ClickHouse Cloud](https://clickhouse.com/cloud) 构建一条实时分析链路，让老师立刻看到学生的参与情况，而不是等一份延迟送达的报告。

> 演讲视频：[YouTube](https://www.youtube.com/embed/vM_0B2LT8-4)

## 为什么课堂上「实时」很重要

对在课堂上使用 Padlet 的老师来说，关于参与度的问题自然会出现：学生在和课程内容互动吗？哪些活动引起了共鸣？学生在某个页面上停留了多久？很长一段时间里，想得到答案就得写信给 Padlet，然后等人把数字算出来、发回一份快照。

「那样体验太差了，」Zoheb 说。「想象你想知道银行账户里还有多少钱，却得给银行发封邮件、两天后才拿到一个数字。我们想修的就是这种糟糕体验。」

于是团队把重点放在让老师按需拿到一小组核心指标。目标不是做高级报表和复杂仪表盘，而是让老师能在课程进行中就看到正在发生什么。

但在 Padlet 的规模下，交付这种体验有实打实的技术约束。产品服务约 4,000 万月独立用户，产生数十亿事件。「如果事件量再低一点，我们大可用 Postgres 这类简单方案解决，」Zoheb 说。「那大概是我唯一一次希望用户少一些。」

老师需要的东西和 Padlet 既有技术栈能支撑的东西之间，存在明显缺口。「我们需要一个更强壮的方案，」Zoheb 说。

## Padlet 对分析系统的要求

在开始寻找新数据库时，Padlet 列了一份简单的评分标准，既覆盖功能需求，也覆盖非功能需求。

功能侧，「实时」没有商量余地。「如果老师正在课堂上做一个活动，我们希望他们当场就能拿到数字，而不是隔一天，」Zoheb 说。

速度同样重要。「我说的快，是指点了就出结果，」Zoheb 说。他解释说，性能是整个产品的核心关注点，公司有一个「专职提速团队」，唯一职责就是让 Padlet 保持快。「我不可能偷偷上线一个慢的分析服务，」他开玩笑说。

在运维层面，标准一样高。团队约 65 人、没有专职数据团队，Padlet 希望这套东西基本能自动运行。「我们不想维护服务器、不想打补丁、不想管管道，」Zoheb 说。「我们只想把方案搭起来，然后让它自己跑。」

成本是另一个因素。Padlet 不是要找最便宜的选项，但确实希望随着用量增长仍然负担得起。用 Zoheb 的话说：「我们要的是可持续的方案，今天能用，将来也还付得起。」

最后，长期性很重要。团队此前被分析和 BI 工具伤过——那些工具在被收购后就被放弃或关停。「我们需要一个至少能撑过 21 世纪的东西，」Zoheb 说。「也就是再撑个 70 到 80 年吧。」

## 为什么 Padlet 选择 ClickHouse Cloud

在几周时间里，团队做了一系列 POC，看哪些方案能真正交付。最终，Zoheb 说：「ClickHouse 把所有框都打勾了。」

摄取速度最先脱颖而出。ClickHouse 提供了「快得离谱的摄取」，使得支撑实时课堂场景不需要承受延迟或攒批的代价。「这正是实时所需要的——能非常快地摄取所有那些事件，」Zoheb 说。

查询性能是另一个加分项。团队被 ClickHouse 的专用引擎吸引，比如 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 与 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)，它们紧凑地存储数据、在查询时激进裁剪，于是只需把一小部分数据加载进内存。对 [materialized views](https://clickhouse.com/docs/materialized-views) 的强支持，按 Zoheb 的说法，带来了「性能上的进一步提升」。

自建基础设施从来不在计划里，所以 Padlet 选了 [ClickHouse Cloud](https://clickhouse.com/cloud)。「过去一年它一直在自动运行，」Zoheb 说。当团队确实遇到过一个与[分区（partitioning）](https://clickhouse.com/docs/partitions)有关的早期问题时，问题被很快定位并解决。「那就是我们想找的开箱即用方案，而 ClickHouse 给了我们这个。」

Zoheb 补充说，托管服务定价合理，上手也很直接。「我们想试的时候，完全不需要先和销售团队谈，」他说。

ClickHouse 的成熟度最终敲定了决策。这个数据库十多年前就已开源，如今被世界上许多最大的公司用于[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)。正如 Zoheb 所说：「这给了我们信心，只要实施得当，这个产品我们可以用很久。」

## Padlet 基于 ClickHouse 的分析管道

ClickHouse Cloud 就位后，Padlet 开始搭建实时管道。他们没有从零开始，而是在既有的事件基础设施上扩展，只在需要的地方做延伸，并保持整体设计简单。

Padlet 本来就在追踪页面浏览、访问这类核心交互，但「参与时长」需要另一种做法。他们没有依赖复杂的客户端逻辑去推断学生是否真的在与页面互动，而是选了一个更简单、更可靠的模型：基于「heartbeat」事件。每隔 30 秒，一个活跃会话发出一个小事件，每个事件代表一段固定长度的参与时长。

这些参与事件通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse 原生的摄取服务——写入 ClickHouse。团队选 ClickPipes 是为了不必再搭一套基础设施并维护它，也让摄取保持简单。「配置很容易，成本也相当划算，」Zoheb 说。既有的浏览与访客事件继续走 Padlet 内部的事件管道，两条流最终在 ClickHouse 汇合供分析。

![](https://clickhouse.com/uploads/Padlet_User_Story_Issue_1249_86a2a47bad.png)

*Padlet 的事件管道把浏览、参与时长与独立访客数据汇入 ClickHouse。*

数据落到 ClickHouse 之后，Padlet 依靠 materialized views 让查询保持快速且可预测。浏览数与参与时长按日期预聚合，独立访客则依靠 [HyperLogLog](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/uniqcombined) sketch 来高效地跨时间范围聚合。「我们没做什么花哨的数学，」Zoheb 说。「ClickHouse 原生就有这些，用起来很轻松。」

从初始搭建到生产上线，整条管道大约一个月就成型了。「我们很幸运有一个很强的工程团队，同时也拿到了 ClickHouse 这样扎实的产品，」Zoheb 说。「这才让我们能推进得这么快。」

> 💡 **译注**：用「每 30 秒一个 heartbeat」代替客户端计时，本质上是把一段不可靠的、依赖页面生命周期和网络状态的连续时长，切成一串离散、幂等、可重放的事件。好处有三：页面关闭、崩溃、切后台都不会产生半截记录；同一条事件重复上报可以用去重消化，不会让总时长虚高；而后端做聚合时只需对事件数乘以 30 秒即可，查询侧完全没有状态。代价是精度被 30 秒的粒度封顶，且用户在前台但完全不操作时仍会被计为参与——对于「课堂参与度」这个场景，这个误差方向恰好是可以接受的。

## 极速，且为下一步做好准备

归根结底，Padlet 的目标不是造一个庞大的分析系统，而是一个快、可靠、可扩展、易于运维的东西。结果本身就说明了问题。

正如 Zoheb 在新加坡 meetup 上分享的，Padlet 单月向 ClickHouse 摄入了大约 80 亿个事件。系统现在支撑约 14 req/s（高于最初的 10 这个目标），查询延迟中位数 45 毫秒、P99 响应时间 690 毫秒。对老师来说，参与度数据更像是课程本身的自然延伸，而不是在时机过去之后才送达的东西。「有人点一下，就会立刻看到结果，」Zoheb 说。

展望未来，Padlet 计划把分析能力扩展到远超这个初版的范围。随着新功能和 AI 驱动的工具在产品中陆续上线，老师开始要求更深入地了解这些功能被如何使用、学生又是如何与它们互动的。「我们打算用 ClickHouse 支撑几乎所有这些场景，」Zoheb 说。

有了 ClickHouse Cloud，最初只想呈现几个核心指标的尝试，已经长成一层实时分析底座，同时又足够轻，一个小团队就能运维。随着 Padlet 继续成长，ClickHouse 也将继续是这家公司——以及每天依赖它的老师们——在当下理解并改善学习过程的核心部分。

---

## 今天就开始

有兴趣看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-281-get-started-today-sign-up&utm_blogctaid=281)

---

## 总结

- **规模决定选型**：约 4,000 万月活、数十亿事件、单月摄取约 80 亿，这个量级让 Postgres 这类通用数据库从成本与延迟上都站不住，OLAP 专用引擎才是正解。
- **需求里最重要的是运维**：65 人团队、无专职数据岗，所以「免维护」优先级高于任何单项性能指标；ClickPipes 的价值正在于省掉一整套自建摄取基础设施。
- **heartbeat 是这篇最可复用的技巧**：用固定间隔的小事件替代客户端计时，把连续时长转成可重放、可去重、无状态的离散事件，代价是精度被 30 秒封顶。
- **性能靠三层配合**：`MergeTree` / `AggregatingMergeTree` 的紧凑存储与查询时裁剪、materialized views 的按日期预聚合、HyperLogLog 处理独立访客，三者缺一不可。
- **可验证的成果**：1 个月上线，14 req/s（原目标 10），中位延迟 45 ms、P99 690 ms——这组数字也划定了「实时」的真实含义：P99 是几百毫秒级，不是毫秒级恒定。
- **适用边界**：这套设计假设查询以「按时间范围取少量预聚合指标」为主；若需求变成任意维度下钻或高基数精确去重，预聚合与 HLL 的近似性就会成为约束。
