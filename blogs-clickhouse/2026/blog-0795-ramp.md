# 「Just OLAP it」：Ramp 如何在 ClickHouse Cloud 上重建分析平台

> 原文标题：“Just OLAP it”: How Ramp rebuilt its analytics platform on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/ramp
> 发布日期：2026-01-20
> 原文作者：ClickHouse

---

## 核心要点

- Ramp 有 5 万多家客户，原先用 Postgres 支撑交易分析，随着大型企业客户接入，报表查询会慢到 40 秒以上甚至超时。
- 迁移到 ClickHouse 后，同样的图表从超时变成毫秒级返回；工程团队的口头禅变成了「Just OLAP it」——哪里慢就拿 ClickHouse 顶上。
- 选型验证只花了一晚上：本机起一个 ClickHouse 实例，灌入约 6000 万条刷卡交易、按 business ID 分区存成 MergeTree 表，用 ClickHouse SQLAlchemy 库在 32 线程上跑 16000 条随机查询，12 秒跑完。
- 与 ClickHouse 团队沟通后一周半就买下 ClickHouse Cloud；随后组建 4 人「OLAP pod」，4 周内进 QA，感恩节前已对少量客户上生产。
- 生产架构是 Postgres（Debezium CDC）→ Kafka → Python 无状态 enricher 做反范式化 → ClickHouse；库内用 ReplacingMergeTree 去重，配合周期性 `OPTIMIZE` 和 `FINAL` 保证一致性。
- 下一步是把反范式化的「enriched_*」表从消费数据扩展到 tasks、purchase orders、trips、vendors 等所有规范数据类型。

## 导读

这是一篇典型的客户案例，但它讲的重点不是「ClickHouse 有多快」，而是「一个数据分析平台是怎么在几周内换掉底层并撑住大客户」的。Ramp 面临的问题很具体：同一张刷卡交易表，小团队查着没问题，大企业一跑报表就卡死；加索引、调查询只能带来零散的边际改善。文章的看点在两个地方——一是那次一晚就做完的选型压测（6000 万行、16000 条随机查询、12 秒），二是上线后那套「CDC → Kafka → 反范式化 → ClickHouse」的流水线，以及用 ReplacingMergeTree 换来的「最终一致但对在线分析足够」的取舍。

---

## 摘要

Ramp 用 ClickHouse Cloud 支撑面向客户的实时分析，例如 AI 驱动的支出洞察和主动预算管控。在苦苦支撑大型企业客户之后，他们从 Postgres 迁到 ClickHouse，把 40 秒以上的查询变成了毫秒级响应。他们搭了一条 Postgres → Kafka → ClickHouse 的流水线，中间用反范式化的 enricher 加工数据，如今为 5 万家客户提供毫秒级的报表能力。

[Ramp](https://ramp.com/) 的工程师有句口头禅：「Just OLAP it」。这是在说一件已经变成第二本能的事：只要某个接口慢了、某个仪表盘开始卡了，他们就去拿 ClickHouse。

「我们这么干过几百次了，」Ryan Delgado 说。他是工程总监，也自称「ClickHouse 爱好者」。他带领 Ramp 的数据平台团队，专注于构建基础设施和工具，帮助 Ramp 从数据中兑现业务价值。「我们大量使用 ClickHouse，它对我们来说是改变游戏规则的东西。」

今天，ClickHouse 在 Ramp 支撑着大量面向客户的分析功能，从 AI 驱动的支出洞察到主动预算管控。但两年前，这些还都不存在。

Ryan 在最近一场 [Open House Roadshow 纽约站](https://clickhouse.com/blog/open-house-roadshow-nyc-videos)上做了分享，讲了团队如何在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上构建高性能 OLAP 平台、用实时流水线替换 Postgres 的瓶颈，并帮助 Ramp 扩展其分析能力。

（原文此处嵌入一段演讲视频：[Ramp × ClickHouse](https://www.youtube.com/embed/mPZ7Bck_cMI)）

## Ramp 走向 ClickHouse Cloud 的历程

Ramp 拥有 5 万多家客户，提供一套现代化的财务运营平台，帮助企业管控支出、自动化会计流程，并在一处集中管理供应商。

「我们的目标是帮企业减少支出，同时把后台财务里那些历来存在、枯燥重复的活儿自动化掉，」Ryan 说。

今天，这家公司已经无处不在。2025 年，它播出了第一条[超级碗广告](https://www.youtube.com/watch?v=p1Tgsy7D0Jg)，主演是费城老鹰队的跑卫 Saquon Barkley。同年晚些时候，Ramp 又因为一场[营销活动](https://briansoffice.com/)走红——活动让「新任 CFO」Brian Baumgartner（也就是《办公室》里的 Kevin）坐在纽约熨斗区的一个鱼缸里，用「老派方式」填报报销单。

![image2.png](https://clickhouse.com/uploads/image2_c0e288a8a3.png)

最终比分：Ramp 600,000 比 Brian 123。

「过去两年，ClickHouse 在支撑我们增长方面起了关键作用，」Ryan 说。

但在 2023 年，Ramp 面临一个大问题。公司增长很快，不断接入更大的企业客户，而每个大客户都有成千上万的持卡人，产生巨量的交易数据。当这些客户试图在 Postgres 驱动的基础设施上跑报表时，一切都开始变慢。

「我们有一张表，装着每一笔刷卡交易，」Ryan 说。「给一个车库乐队规模的小创业公司在这张表上跑分析，Postgres 表现得非常好。但当一家更大的公司想跑这份报表时，他们就得等更久。有时候，要久得多。」

起初，团队试着优化手上的东西。加索引。调查询。但那只能带来孤立而零散的边际改善。「我们意识到，用的工具不够了，」Ryan 说。「我们得做点别的，而且要快。」

9 月，他联系了自己人脉网络里的一位工程师。他解释了问题，并说自己正考虑换到 Apache Pinot 或 Druid。那位工程师的建议很简单：「你要的是 ClickHouse。」

当天晚上，Ryan 在笔记本上起了一个本地 ClickHouse 实例。（「如果某款开源产品能在本地直接跑起来、不用先签供应商合同，那对任何开源产品来说都是一个巨大的绿灯信号，」他指出。）他往一张按 business ID 分区的 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表里灌了大约 6000 万条刷卡交易，然后用 ClickHouse SQLAlchemy 库在 32 个线程上跑了 16000 条随机查询。「然后我就放着它跑了一会儿，」他说。

「12 秒后，跑完了，」他解释说。「而且它**很快**。我职业生涯里从没见过这样的东西。我当时就知道，这东西很特别。」

他和 [ClickHouse Cloud](https://clickhouse.com/cloud) 团队通了一次电话，想了解更多。「他们只是回答了我们的问题，然后很随意地说，‘对，我们有个云产品。’完全没有推销，」他回忆道。「不用说，一周半之后，我们就把云产品买下来了。」

和 ClickHouse 团队聊完之后，Ramp 立刻组建了一个专门的「OLAP pod」，由「四个超强的工程师全神贯注解决这个问题」。他们建了一套流程，对飞行中的数据做反范式化，搭起基于 Kafka 的流水线，并创建了 Ramp 的第一张分析就绪的 ClickHouse 表：`enriched_spend_events`。

仅用 4 周，ClickHouse 就进了 QA。到感恩节，它已经在生产环境为少数几个客户服务。那些曾经 40 秒后超时的图表，如今毫秒级就返回。「我们在企业客户层面看到的很多性能问题，就这么被直接抹掉了，」Ryan 说。

## Ramp 基于 ClickHouse 的架构

今天，ClickHouse 是 Ramp OLAP 平台的基础组成部分，服务各后端团队，并为多种面向客户的功能提供实时分析能力。

这套架构的起点是 Ramp 的 Postgres 单体，它通过 Debezium 把变更数据捕获（CDC）流写入 Kafka。每张表生成自己的 Kafka topic，轻量、无状态的「enricher」（用 Python 编写）消费这些消息，与相关参考数据做 join，再把反范式化后的记录写到下游 Kafka topic。加工好的数据通过 Kafka-to-ClickHouse connector 落到 ClickHouse。

![Ramp user story Issue 1219.jpg](https://clickhouse.com/uploads/Ramp_user_story_Issue_1219_e39e491b00.jpg)

_Ramp 的 OLAP 流水线：来自 Postgres 的 CDC 经 Kafka enricher 流入 ClickHouse。_

在 ClickHouse 内部，Ramp 使用 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 表对进来的数据去重，并配合周期性的 [OPTIMIZE 语句](https://clickhouse.com/docs/sql-reference/statements/optimize)与 [FINAL 查询后缀](https://clickhouse.com/docs/sql-reference/statements/select/from)来保证一致性。「放在在线分析场景里，它工作得很好，」Ryan 说。

> 💡 **译注**：这里值得说清「为什么是 ReplacingMergeTree + OPTIMIZE + FINAL」这套组合，而不是别的。Kafka 到 ClickHouse 的投递语义是至少一次，同一行 CDC 事件可能重复到达；反范式化又意味着同一条业务记录会被多次更新，而 ClickHouse 不支持原地更新。于是 Ramp 把每次变更都当作新版本追加写入，靠 ReplacingMergeTree 的版本列在后台 merge 时保留最新一条——但 merge 是异步的，什么时候合并完不确定，所以查询侧要加 `FINAL` 才拿到去重后的结果，而 `FINAL` 在大表上代价不低，因此再用周期性的 `OPTIMIZE ... FINAL` 主动触发合并，把 `FINAL` 的扫描成本摊薄。这套做法换来的是「写入无锁、查询最终一致」，代价是读路径上永远存在一个时间窗口，看到的是未完全去重的数据。

这套架构支撑了诸如 [Reporting](https://ramp.com/reporting) 这样的功能，让客户可以在应用内生成临时报表和周期性报表。

此外，ClickHouse 还支撑了 Ramp Budgets——一个为大型、复杂企业客户打造的预测与支出管控功能。「一个大客户可以预测工程部门在第一、二、三、四个月会在差旅和休闲上花多少钱，」Ryan 解释道。「然后他们可以从年初开始，对照分配到的预算跟踪这些支出。」当团队超预算时，Ramp 可以自动触发告警或施加支出管控。

工作还没结束。接下来一年，Ramp 计划把 OLAP 的覆盖面从消费数据扩展到 tasks、purchase orders、trips、vendors 等等。「我希望每一种 Ramp 的规范数据类型都有一个 `enriched_*`，」Ryan 说。「这是我们非常专注在做的事，并且正在整个产品工程组织里推广。」

## 「一个典型的 Ramp 故事」

走完两年 ClickHouse 之旅，当初那场为了修好慢查询的紧急行动，已经变成 Ramp 最重要的工程投资之一。团队只花了几周，就建起一个快速、灵活的 OLAP 平台，支撑着 Ramp 一些最先进的功能，同时毫不费力地扩展到能服务最大的企业客户。

「我有偏见，但我认为这是个好故事——一个典型的 Ramp 故事，」Ryan 说。「我们很喜欢 ClickHouse Cloud。好产品，好团队，好斜率。」

那如果有什么东西慢了呢？他们就直接 OLAP 它。

---

## 准备好扩展你团队的数据运营了吗？

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-38-ready-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=38)

---

## 总结

- **症状比 benchmark 更能说服人**：Ramp 换库的动因不是「想要更快的数据库」，而是「大客户跑报表要等 40 秒以上」。把性能问题落到具体客户、具体报表上，选型和推广都会容易得多。
- **一晚压测就能做决策**：6000 万行真实交易、32 线程、16000 条随机查询——这套压测的形状值得抄。它同时覆盖了数据规模、并发和目标查询分布，而不是跑一个标准 benchmark。
- **「能本地跑起来」是开源产品的重要信号**：不用签合同、不用申请环境就能验证，把决策周期从几周压到了一天。反过来说，需要复杂 PoC 流程的产品，往往会在早期就被排除。
- **反范式化是这条流水线的核心取舍**：把 join 从查询时挪到写入时（enricher 预处理），代价是存储冗余和管道复杂度，收益是查询侧不再需要 join，延迟变得可预测。这个取舍在「面向客户的分析」场景里几乎总是划算的。
- **一致性模型要对客户解释清楚**：ReplacingMergeTree + `OPTIMIZE` + `FINAL` 拿到的是最终一致，不是强一致。对外承诺「实时」时，要确认业务能接受这个去重窗口；如果某个功能必须读到最新值，就得在查询侧显式加 `FINAL`，而不是指望后台合并的时机。
- **迁移的节奏值得注意**：4 周进 QA、感恩节前上生产、先服务少量客户。这种「小范围先跑通再放量」的路径，比一次性切换更适合分析类系统——毕竟报表错了，客户会立刻发现。
