# Appcues 用 ClickHouse Cloud 交付个性化客户互动分析

> 原文标题：Appcues delivers personalized customer engagement with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/appcues-customer-engagement-analytics
> 发布日期：2026-06-18
> 原文作者：ClickHouse

---

## 核心要点

- Appcues 用 ClickHouse Cloud 支撑实时分析与分群，管理 **1.31 PB** 数据、已处理 **4100 亿**个事件，并持续更新 **10 亿+**用户画像。
- P95 查询时间从 20 秒以上降到 **2 秒以内**，改善 90%；摄取延迟从 10 分钟以上降到约 **5 秒**，改善 99%。
- 即便在 ClickHouse 上叠加了新的分群与邮件负载，整体分析栈成本仍下降 **23%**。
- 迁移前的技术栈是 Airflow + Snowflake：Airflow 每 5–10 分钟做一次汇总预处理，导致客户看到的数据被锁定在 10 分钟窗口里，且维护成本随 job 数量增长。
- 概念验证阶段 ClickHouse 跑分群查询比调优后的原云数仓快 **73%**；最终方案用 Kafka + 自研 `clickwriter` 消费端做轻量去重，用 `clickclient`（基于 Elixir 的 Ecto）统一生成复杂查询。
- 两个关键引擎决策：画像数据用 `SharedReplacingMergeTree`，并用 `argMax` 替代 `FINAL` 降低开销；删除难题靠 **ClickHouse 25.6** 的轻量级删除（lightweight deletes）解决，绕开了昂贵的前台 merge 与 GDPR 30 天删除时限的双重压力。

## 导读

这是一篇客户案例，讲的是一个已经跑在 Snowflake 上的 SaaS 产品分析平台，为什么以及如何把实时分析迁到 ClickHouse Cloud。驱动迁移的不是「Snowflake 不行」，而是一个具体的产品需求：加邮件渠道之后，系统要能在数百个分群上、以历史行为和否定条件（「30 天没出现」）快速算出「某个分群里的所有用户」，这跟原来「这个用户属于哪些分群」的查询模式完全不同。文章给出了非常具体的量化结果（查询延迟降 90%、摄取延迟降 99%、成本降 23%），也给出了架构层面的可复制细节：Kafka 消费端、物化视图替代 Airflow 汇总、`argMax` 替代 `FINAL`、轻量级删除。读完你能拿到的是一份「从预置型云数仓切到 ClickHouse Cloud」的决策清单和踩坑顺序。

---

## 摘要

- Appcues 用 ClickHouse Cloud 在 **1.31 PB** 数据、**4100 亿**事件的规模上支撑实时分析与分群。
- 他们原先的技术栈（包含 Airflow 与 Snowflake）在批量报表和看板上表现良好，但 Appcues 希望创新，交付面向客户的实时分析。
- 现在 Appcues 把 P95 查询时间从 20 秒以上降到 2 秒以内，改善 90%；把摄取延迟从 10 分钟以上降到 5 秒，改善 99%。
- 即便工作负载扩展到支撑新能力，Appcues 仍把分析支出降低了 23%。

[Appcues](https://www.appcues.com/) 是一个帮助 SaaS 公司触达其客户以推动增长的平台，它活在客户的产品内部，驱动新手引导流程、提示气泡、清单、横幅、邮件和推送通知等功能。客户从 SDK、Segment 流、CRM 和公开 API 把数据发给 Appcues，好让 Appcues 帮他们——用工程副总裁 Chris Brookins 的话说——“在正确的时间向正确的客户交付正确的体验”。

今天，Appcues 管理着 1.31 PB 数据，已处理 4100 亿个事件，并持续更新超过 10 亿份用户画像。“我们从所有这些应用里摄取大量数据，”Chris 说，“而且我们需要提供相当多的可观测性。”其中很大一部分数据出现在 Appcues Studio 里，客户在那里追踪表现与结果。

> “把所有这些信息聚合起来、为超过十亿份用户画像快速交付，这非常重要。页面加载时间必须近乎即时。”
>
> —— Chris Brookins，Appcues 工程副总裁

Appcues 曾花数年时间，把分析平台跑在一套包含 Airflow 与 Snowflake 的技术栈上。虽然 Snowflake 在 BI 与报表方面仍是强力方案，但要交付客户日益期待的实时产品分析体验，需要另一种做法。在我们的波士顿 meetup 上，Chris 分享了最终把他们带到 AWS 上 [ClickHouse Cloud](https://clickhouse.com/cloud) 的这段历程。

## 交付愉悦产品体验的挑战

从最开始，这个平台就跑在两个主数据库上。DynamoDB 负责亚秒级的工作——把实时访客匹配到分群，好让 Appcues 能在下一次页面加载之前就决定展示哪些体验。Snowflake 支撑分析，包括看板、性能图表、NPS 结果，以及客户用来判断其体验是否真的有效的报表。

“我们的目标是为客户打造愉悦的产品体验，”Chris 说。然而随着 Appcues 扩展到摄取越来越多的数据，查询时间涨到了 20 秒，成本也变得难以管理，因为他们原先的技术栈并不是为大规模低延迟分析而设计的。

为了提高查询速度，Appcues 依赖 Airflow。每 5 到 10 分钟，一批 job 会把数据汇总、预处理后再写回。这交付了他们想要的产品体验，但增加了成本，也意味着要维护一张不断扩张的 job 与服务器网络。这套设置还意味着客户只能看到 10 分钟窗口内的数据。

当团队决定引入邮件时，Chris 的团队知道他们需要一个在实时分析上高性能、同时成本高效的新方案。“那是一个全新的渠道，带着各种各样的新事件和额外的分群需求，”Chris 说。历史上，Appcues 的优化方向是回答一个直接的实时问题：*这个用户属于哪些分群*？但有了邮件之后，他们需要非常快地算出*某个分群里的所有用户*，跨每个客户的数百个分群，条件基于历史行为、甚至包含“30 天内未出现”这样的否定逻辑。

## 把 ClickHouse 推上测试台

他们从一张必备条件清单开始。作为一个小团队，他们希望运维开销最小。他们也要一个开源引擎，以保证透明度和可选择性。在经历过上一朵云数仓之后，规模下的成本效率是重中之重。而且任何方案都必须支持 HIPAA 合规负载，以及未来的欧盟数据中心区域。“要求很多，”Chris 承认，“我们想把所有能压测的都压测一遍。”他派首席工程师 Andy LeClair 去参加一场 ClickHouse meetup 多了解一些，那些交流成了评估计划的起点。

第一步是把 Snowflake 的全部数据以 Parquet 导出到 S3，再加载进 ClickHouse。Appcues 还通知了客户：由于平台存储大量个人可识别信息（PII），ClickHouse 将作为新的子处理者（sub-processor）。

概念验证聚焦在邮件分群这个挑战上。“这些分群里很多都非常复杂，”Chris 解释道，“它们有 AND/OR 条件、嵌套条件。它们可能引用其他用户分群，或者历史事件，比如‘过去三个月里这件事是否发生过？’工作量很大。”

与此同时，团队开始为生产打地基。事件经 Kafka 流入一个新的 “clickwriter” 消费端，做轻量去重与快速插入。在应用侧，分群逻辑被固化成 “clickclient” 库，构建在 Elixir 的 Ecto 之上，给团队一条受控的统一途径来生成复杂的 ClickHouse 查询。

在同时测试原云数仓与 ClickHouse 的过程中，他们把两个平台都调到了极限。就 ClickHouse 而言，[SharedReplacingMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree) 这类特性被证明“对提升性能起了巨大作用”，Chris 说。

到最后，结果是清楚的：ClickHouse 跑这些分群查询**快 73%**。

> “不管我们怎么调那朵云数仓，ClickHouse 都更快。我们就想，‘行，这事可以干。’”
>
> —— Chris Brookins，Appcues 工程副总裁

## 迁移到 ClickHouse Cloud

从那时起，项目变成了一场历时一年、边飞边换引擎的迁移。“我们是在飞机飞着的时候做这件事的，”Chris 说，“整个过程中我们必须保证准确性。”

历史数据既已加载进 ClickHouse，下一阶段就是一个由验证与迭代构成的稳定循环。团队打磨 schema，学习 ClickHouse 希望数据怎么建模，并与 ClickHouse 团队紧密合作来挑选合适的[表引擎](https://clickhouse.com/docs/engines/table-engines)和[物化视图](https://clickhouse.com/docs/materialized-views)。“这场迁移教给我们很多好的实践。在搬到 ClickHouse 的过程中，我们在数据管理方面培养出了很强的纪律性，”Chris 说。

这份纪律很重要，因为 Appcues 的数据几乎谈不上整齐。“客户可以发给我们任何东西，”Chris 说，“就是一堆键值对。”报表必须在差异极大的客户数据形状之间工作，从小的初创公司到大型企业。团队在各个账户上持续测试，用边界情况对系统施压，然后才大范围暴露。

随着信心增长，他们开始认真把 ClickHouse Cloud 投入运营。不同的工作负载被隔离到规模合适的服务里，[自动扩缩容](https://clickhouse.com/docs/manage/scaling)规则被调优，团队反复“洗了又洗”，直到稳定。到那时他们才开始分批切换客户。

尤其是对那些企业客户，差别是天壤之别。“用我们以前那套设置，有些查询要跑一个星期才能完成，还有些事他们根本做不了，”Chris 说，“我们最大的客户非常满意。”

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-962-get-started-today-sign-up&utm_blogctaid=962)

---

## Appcues 基于 ClickHouse 的新架构

到 Chris 在波士顿登台时，Appcues 的分析系统已经大不一样。从高层看，它现在把一条嘈杂的键值事件流，变成快速、可查询的表，以匹配产品实际需要推理用户与体验的方式。

所有事件经 Kafka 流入 Appcues 的 “clickwriter” 消费端，后者做轻量去重后才把数据插入 ClickHouse。从那里，数据被分成两大家族：体验分析——印象、完成、问卷以及绑定客户工作流的转化结果；以及用户与群组画像——由一条条属性更新流构建，最终必须收敛成干净、当前状态的视图。

部署模型反映了 Appcues 的规模与合规需求。他们的主 ClickHouse 数仓跑五个服务，每个服务两到三个副本，共十三个副本。这些服务受益于 Chris 所称的“ClickHouse 非常快的扩容与缩容”——从 16 GB 内存、4 vCPU 的普通实例，在峰值需求时扩到内存超 1 TB、数百核的机器，然后再缩回来控制成本。另有一个完全隔离的数仓服务 HIPAA 客户。

[物化视图](https://clickhouse.com/docs/materialized-views)是让这套东西在规模下成立的关键。Airflow 曾经每几分钟汇总一次数据，现在 ClickHouse 在插入时就把 count 和 sum 预计算好。“那显著改善了我们所有查询，”Chris 说，“我们得以砍掉整个 Airflow 基础设施——所有那些成本，以及最重要的，所有那些延迟。”

对画像数据，[SharedReplacingMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree) 处在设计的核心。更新以事件形式到达，ClickHouse 把它们收敛成扁平的画像表。一项重要的优化是学会了什么时候**不**用 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier)。“我们想实时完成这一切，同时不拖慢任何东西，”Chris 说，“我们发现改用 [argMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax) 能给系统减压，同时以最小开销拿到最新的用户画像。”

项目后期浮现了最后一道难题：删除。Appcues 提供自助 API 来处理 GDPR 与测试数据删除，而有些客户会生成源源不断的删除请求。传统删除会触发昂贵的后台 merge，随着量增长，他们发现自己面对不断积压的队列，而 GDPR 的 30 天删除时钟还在走。

解法随 [ClickHouse 25.6](https://clickhouse.com/blog/clickhouse-release-25-06) 到来，引入了[轻量级删除](https://clickhouse.com/docs/guides/developer/lightweight-delete)。“它的轻量级 patch-part 机制让我们能立刻消化这些删除，”Chris 说，“突然间，我们就越过了最大的挑战。那太棒了。”

> 💡 **译注**：`FINAL` 与 `argMax` 的取舍值得展开。`ReplacingMergeTree` 在后台 merge 完成前并不保证去重，所以想拿到「每个用户的最新一行」最直觉的写法是 `SELECT ... FROM t FINAL`。但 `FINAL` 需要在查询时做跨 part 的合并去重，在宽表、高并发、镜像很多分片的场景下，这笔开销会直接压在查询延迟上，而这正是 Appcues 最不能让步的指标。改用 `argMax(column, version)` 配合 `GROUP BY user_id`，把「取最新」变成一次普通的聚合——聚合可以流式做，不需要把整个 part 集合并成一个视图，于是同样的语义、低得多的成本。代价是 SQL 更啰嗦，并且需要显式带上版本列。

## 更快的查询、更新的数据、更低的成本

此前，P95 查询时间徘徊在 20 秒左右。在 ClickHouse 上，P95 低于两秒——改善 90%——尽管 Appcues 在这套系统之上还加了更多负载和功能。Chris 说，即便是 P99 和最大延迟，“也没有高太多……非常合理”。

摄取延迟的改善更加亮眼。以前由于那些基于 Airflow 的汇总，新事件可能要 10 分钟甚至更久才出现在报表里。而在 ClickHouse 上，这个数字接近五秒。“从事件到达我们的服务器，到你能在 ClickHouse 里查到结果，快了 99%，”Chris 说。

与此同时，成本显著下降，而能力还在扩展。即便把新的分群与邮件负载都压到 ClickHouse 上、整体分析栈缩减了 23%，成本随用量增长的可预测性反而更好。

这在一定程度归因于[云数仓如何为计算计费](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)以及[不同的执行与扩缩模型如何把性能换算成成本](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)的基本经济学。在预置式的“数仓”模型里，扩性能、扩并发往往意味着把计价表一起扩。ClickHouse Cloud 给 Appcues 一种更灵活的方式，按他们实际拥有的工作负载来选规格与自动扩缩。

对 Chris 和 Appcues 团队来说，这仅仅是开始。“我们没有就此停手，”他说，“这不只是一个追平项目。”团队已经开始把平台推得更远：推出新的漏斗报表，用 ClickHouse 的[窗口函数](https://clickhouse.com/docs/sql-reference/window-functions)展示用户在工作流与消息管道中的推进情况。他们还加入了 AI 驱动的自然语言洞察，让 agent 利用 “clickclient” 查询库来回答客户关于产品与用户活动、基准对比以及产品采用情况的问题。

现在有了 ClickHouse Cloud，Appcues 终于有了一个能跟上实时产品决策、支撑新渠道与新功能、并高效扩展而不会成为业务拖累的分析平台。

> “我们对结果非常满意，也对 ClickHouse 团队给我们的支持非常满意。”
>
> —— Chris Brookins，Appcues 工程副总裁

---

## 总结

- **迁移的触发点是一个查询模式的翻转**：从「这个用户属于哪些分群」（单用户、亚秒级、DynamoDB 就够）变成「这个分群里的所有用户」（跨数百个分群、带历史与否定条件）。后者是典型的分析型聚合，正是按行扫描、按计算计费的预置式数仓最不擅长的形状。
- **量化收益可以直接当验收标准**：P95 从 20 s+ 到 <2 s（-90%）、摄取从 10 min+ 到 ~5 s（-99%）、成本 -23%，且是在负载增加的前提下达成的。评估阶段更早的一个里程碑是分群查询快 73%——先用一个具体查询定胜负，再谈整体迁移。
- **架构上最省事的一步是干掉 Airflow**：用物化视图在插入时预计算 count/sum，替代每 5–10 分钟一轮的汇总 job。这一步同时消掉了成本、延迟和「数据只到 10 分钟窗口」这个产品限制。
- **画像场景的两个具体选择**：`SharedReplacingMergeTree` 承载属性更新流，用 `argMax` 取代 `FINAL` 把「取最新一行」变成可流式聚合；后者是延迟敏感场景里最容易忽视的一处开销。
- **删除是最后的硬骨头**：GDPR 自助删除 API 会产生持续的事件流，传统删除触发后台 merge 并积压。ClickHouse 25.6 的轻量级删除用 patch-part 机制绕开这一点——如果你的场景也有「高频小量删除 + 法定时限」，这条要提前规划而不是留到最后。
- **适用边界**：这是一个「Snowflake 负责 BI、ClickHouse 负责面向客户的实时分析」的分工，不是替换关系。若你的查询以批量报表与看板为主、延迟要求不苛刻，迁移的收益不会这么显著。
