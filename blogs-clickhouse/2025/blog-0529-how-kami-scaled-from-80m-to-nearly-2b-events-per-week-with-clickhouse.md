# Kami 如何用 ClickHouse 把周事件量从 8000 万扩到近 20 亿

> 原文标题：How Kami scaled from 80M to nearly 2B events per week with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-kami-scaled-from-80m-to-nearly-2b-events-per-week-with-clickhouse
> 发布日期：2025-05-16
> 原文作者：ClickHouse

---

## 核心要点

- 2020 年疫情把新西兰教育科技公司 Kami 的周事件量从约 **8000 万**推到近 **20 亿**，涨幅 **23 倍**，基于 Postgres 的事件系统彻底崩掉。
- 试过 Citus、Debezium 等方案都不够用，最终选 ClickHouse，决定性因素是**列式存储 + 高写入吞吐 + 开源可本地跑**。
- 迁移没有走 CDC，而是自研 Java Kafka consumer 把 JSONB 展开成结构化列，再做手工抽取 + 回填把多年历史数据灌进 ClickHouse。
- 曾经需要预聚合汇总表的查询，现在直接在 **1400 亿行以上**的表上跑，几分钟出结果而不是几小时。
- 引入 dbt 做聚合（每用户每天一行，13 亿行）后，DAU 查询从 **3–4 分钟**降到 **1 秒**。
- 正在从 `MaterializedPostgreSQL` 迁向 PeerDB 提升同步可靠性；CockroachDB 里的 CRM 数据通过 ClickHouse 的 Kafka 集成实时接入。

## 导读

这是一篇来自 2025 年 2 月奥克兰 ClickHouse meetup 的客户分享，讲 Kami 从 Postgres 崩盘到 ClickHouse 落地的完整过程。文章回答的问题是：当一个 CTO 只有两名工程师、系统刻意做简的团队，突然被疫情推着承接 23 倍流量时，是继续给 Postgres 打补丁，还是换一套为分析而生的引擎。结论是换——因为 Postgres 的事务设计已经不在自己的能力区间里，而 ClickHouse 的列式模型让「1400 亿行上直接查」成为默认做法，而不是必须预聚合的例外。读完能拿到的是：迁移 JSONB 到列式 schema 的具体做法、跳开 CDC 工具的原因，以及 DAU 查询从分钟级到秒级的量化收益。

---

2020 年初，[Kami](https://www.kamiapp.com/) 在稳步增长。这家新西兰教育科技公司为学校提供一套数字批注与协作工具。联合创始人兼 CTO Jordan Thoms 说，他们基于 Postgres 的事件追踪系统运行得「还算凑合」，能让他们了解世界各地课堂里的功能使用情况和用户行为。

![Kami 2015–2019 周事件量](https://clickhouse.com/uploads/kami1_dd42d08062.png)

*2015 年到 2019 年，Kami 的周事件量稳步增长。*

然后到了 2020 年 3 月，一切都变了。COVID-19 疫情让学校一夜之间转到线上，Kami 成了远程学习的必备工具。周事件量从约 8000 万猛增到近 20 亿——**23 倍**的增长。本来就已经吃力（但至少还能用）的 Postgres 成了主要瓶颈。查询要跑太久，数据实际上变得不可用。「所有东西全都崩了，」Jordan 说。

![Kami 2019–2020 周事件量 23 倍增长](https://clickhouse.com/uploads/kami2_17c4d07edd.png)

*2019 年到 2020 年，Kami 的周事件量暴涨 23 倍。*

在 [2025 年 2 月的奥克兰 ClickHouse meetup](https://clickhouse.com/videos/auckland-meetup-kami-ingesting-clickstream-data-into-clickhouse) 上，Jordan 和数据负责人 Chuan-Zheng Lee 分享了 Kami 的数据历程——从 Postgres 的崩溃点，到迁移 ClickHouse，以及随之而来的扩展性与性能提升。

（原文此处嵌入了一段 meetup 演讲视频：[YouTube 视频播放器](https://www.youtube.com/embed/_pxI3JbEvtg)）

## Postgres 撞到极限

2014 年，Kami 决定把事件追踪收回来自己做，替换掉 Google Analytics 和 Mixpanel 这类第三方方案。「我们希望对数据有更多所有权和控制权，」Jordan 说，「对我们来说，这意味着能自由灵活地跑我们需要的查询。也意味着对成本有更多控制——随着规模扩大，这一点变得更关键。」

![Kami 最初的 Postgres 数据架构](https://clickhouse.com/uploads/Blog_Kami_Diagrams_202505_FNL_1_939096e61c.png)

*Kami 最初的、基于 Postgres 的数据架构。*

当时公司很小——Jordan 是仅有的两名工程师之一——所以最初的系统被设计得尽可能简单。事件从前端发到他们的 Rails 后端，直接写入 Postgres。schema 也很直白：一张事件表，用一个 **JSONB** 列存任意事件元数据。要分析数据时，他们用 Redash 对 Postgres 写 SQL。

这套轻量架构一开始运转良好，但随着事件量增长，查询变慢，Postgres 开始在负载下挣扎。为了缓解，团队做了一系列渐进式改进：加只读副本把分析查询与生产负载分开，引入消息队列缓冲传入事件，还试验过 SSD 和 NVMe 存储来改善查询性能。

![Kami 优化后的 Postgres 架构](https://clickhouse.com/uploads/Blog_Kami_Diagrams_202505_FNL_2_060fd2ec66.png)

*Kami 加了优化之后的 Postgres 架构。*

这些优化为他们赢得了时间，但 Jordan 和团队清楚，他们是在把 Postgres 推出它事务型设计的边界。「我们设法把它 hack 住、让它多撑了一段时间，但很清楚，我们是在把 Postgres 推出它真正擅长的领域，」Jordan 说。

Kami 的数据架构最终在 2020 年疫情期间到达断裂点。随着远程学习把用量推到此前从未见过的 5 倍、10 倍、20 倍，Postgres 再也跟不上。写入还在继续，但查询慢得令人痛苦，分析仪表盘几乎失去意义。

「我们的事件库足以收集事件，但要分析那些数据几乎不可能，因为以我们当时收集的数据量，任何查询都要跑太久，」Jordan 说，「显然我们需要另一个方案。」

## 为规模而解

2020 年底，Jordan 和团队开始寻找一套能处理海量数据量、支撑 Kami 持续增长的架构。他们考察了几种扩展现有 Postgres 系统的方案，包括为分布式负载设计的 Postgres 扩展 **Citus**。但测试之后，Jordan 说：「没有一个能提供我们需要的性能，去处理当时那种体量的数据。」

具体来说，他们需要一个系统，能每秒接入数百万事件，同时还能在数十亿行的表上跑出快速、复杂的查询。在读写失衡的重压之下和 Postgres 缠斗多年后，他们知道自己需要的是一套为高速聚合和分析查询而生的系统，而不只是事务处理。

开源的灵活性也很重要——他们想要一套能在本地跑起来做开发和测试的系统，而不是依赖某个只提供云端的专有方案。正如 Jordan 解释的：「我们希望本地跑代码的开发者能拥有整套系统，包括数仓，这样他们才能验证数据是否正确流转、是否正确与查询它的那部分系统集成。」

ClickHouse 满足了所有条件。它的[列式存储模型](https://clickhouse.com/docs/faq/general/columnar-database)带来高效压缩和极快的查询，即使在超大数据集上也是如此。它高速的写入能力意味着 Kami 可以处理实时事件数据而不会压垮基础设施。同样重要的是它是[开源](https://clickhouse.com/docs/getting-started/quick-start)的，团队因此可以自由实验、迭代、精调性能，而不会被厂商锁定。

「测试了多个选项之后，我们认为 ClickHouse 最适合我们的需求，而且真的是唯一能撑住我们规模的方案，」Jordan 说。

## 迁移到 ClickHouse

决定做了，下一个挑战是迁移。Kami 现有的事件数据以 JSONB 存在 Postgres 里，这带来了灵活、自由格式的事件追踪能力。但 ClickHouse 的列式模型要求结构化 schema，意味着数据不能原样搬过去。为了跨过这道沟，Jordan 和团队写了一个自定义的 Java Kafka consumer：抽取原始事件数据、把 JSON 转成结构化列、处理不一致，再写进 ClickHouse。Jordan 说，这次迁移也给了他们机会，清理掉多年来在系统里积累的「糟糕、奇怪的脏数据」。

迁移历史数据本身又有一堆难题。「我们本可以用 [PeerDB](https://www.peerdb.io/)，但那会儿它还不存在，」Jordan 笑着说。于是他们试了 Debezium 和其他变更数据捕获（CDC）工具，但「没有哪个能勉强处理我们说的那个数据量」。最终他们写了一套手工抽取加回填的流程，把多年的事件日志从 Postgres 拉出来、流式写入 ClickHouse。把历史数据保留在 Kafka 里也带来一个好处：在需要改 schema 时可以高效地重新处理事件。

![Kami 第一版 ClickHouse 架构](https://clickhouse.com/uploads/Blog_Kami_Diagrams_202505_FNL_3_e92064aa08.png)

*Kami 第一版基于 ClickHouse 的数据架构。*

有了新的 Kafka-to-ClickHouse 管线，Kami 终于获得了自 2014 年把事件追踪收回自研以来就一直设想的分析能力。但这次切换的真正影响，只有在把新系统真正投入使用之后才显现出来。

> 💡 **译注**：这里选择「自建 Java consumer 把 JSONB 展开成列」而不是通用 CDC，原因在 ClickHouse 的写入模型上。ClickHouse 的 `JSON`/`String` 列虽然也能存整块 JSON，但查询时每行都要现场解析，列存压缩和跳数索引全部失效；而 CDC 工具（Debezium、PeerDB）的目标是忠实复制行变更，不做「JSON 键 → 列」的 schema 演进。要拿到列存的收益，就必须在写入前把结构固定下来——这正是他们那段自定义转换逻辑存在的原因。

## 新的事件架构

ClickHouse 的效果立刻显现。即使在超大数据量下，它也能提供 Kami 需要的性能，而不需要大量预聚合。「一开始我们没怎么认真考虑预聚合——有一阵子就靠 ClickHouse 的速度吃饭，」Chuan-Zheng 解释。过去在 Postgres 里需要预聚合汇总表才能跑的查询，现在可以直接在 **1400 亿行以上**的表上执行，几分钟出结果，而不是几小时。

查询速度不再是瓶颈之后，Kami 把注意力转到了引入更多上下文数据上，以获得更深的洞察。「有用户数据很好，」Chuan-Zheng 说，「但要拿到真正理解业务所需的洞察，我们必须把它和其他东西 join 起来。」他们接入了 CRM、生产数据库和学区记录的数据，从而不仅能看到用户如何与产品交互，还能看到互动情况如何随学校、州、国家、用户套餐和用户分层而变化。

随着数据架构扩张，Kami 团队也在持续优化接入与同步流程。他们目前用 ClickHouse 的 `MaterializedPostgreSQL` 引擎从 Postgres 同步数据，但计划迁到 PeerDB，以获得更好的扩展性和可靠性。对于存在 CockroachDB 里的 CRM 数据，他们用 [ClickHouse 的 Kafka 集成](https://clickhouse.com/docs/integrations/kafka)，实时接入变更数据而不增加复杂度。

![Kami 当前 ClickHouse 架构](https://clickhouse.com/uploads/Blog_Kami_Diagrams_202505_FNL_4_e20674038b.png)

*Kami 当前基于 ClickHouse 的数据架构。*

为进一步提升性能，Kami 最近引入了由 dbt 驱动的聚合，按「每用户每天一行」存储，而不是查询原始事件数据。这让日活/周活用户（DAU、WAU）查询「大幅加速」：DAU 查询的执行时间从在 1400 亿行上跑 **3–4 分钟**，降到在 13 亿行上跑 **1 秒**。

当然，任何平台的扩展都伴随挑战。随着团队变大，数据治理和清晰的指标定义也变得更必要。即便是看起来简单的分类——比如区分学生和老师——也比预期复杂得多。「结果发现学生并不总是说实话，」Chuan-Zheng 开玩笑说。在全公司提升数据素养正在成为更大的优先事项。但 Chuan-Zheng 把这看作积极的转变。「这是一家公司正在成长的标志，」他说，「所以这是个挺好的问题。」

## 为未来扩展

迁移到 ClickHouse 之后，一场由疫情引发的应急，变成了长期增长的基础。Kami 的新系统按「处理数十亿事件、秒级跑复杂查询」来构建，把他们的关注点从「跟上需求」转向「挖掘更深的洞察」。而得益于 ClickHouse 的灵活性，他们可以随着数据需求演进，持续改进接入、聚合和查询性能。

往前看，团队打算继续扩。迁到 PeerDB 会提升可靠性，对转换管线的持续优化会让一切更高效。随着 Kami 扩展产品与用户群，他们由 ClickHouse 支撑的数据栈能保证接住这种增长。最重要的是，Kami 有能力继续服务全世界的课堂，为每天依赖这个平台的数百万教师和学生提供顺畅、数据驱动的学习体验。

想看看 ClickHouse 能为你们团队数据操作的性能和扩展性做什么，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **瓶颈换位，不是消灭**：Postgres 崩掉不是因为写入不够快，而是分析查询跑不动。换 ClickHouse 后写入依旧轻松，真正的变化是「1400 亿行上直接查」成为默认，预聚合从必需变成可选。
- **迁移的真正成本在 schema**：JSONB → 结构化列需要自建转换逻辑，通用 CDC 工具在当时既不存在也难以承受这个量级。这是所有「从 Postgres 迁 ClickHouse」项目都会碰到的一段自研工作。
- **1400 亿行到 13 亿行的跃迁靠聚合**：dbt 生成「每用户每天一行」的聚合表后，DAU 查询从 3–4 分钟降到 1 秒——省下的是扫描行数，不是引擎速度。
- **开源可本地跑是硬需求**：Kami 明确要求开发者能在本地拿到完整系统（含数仓）来验证数据流，这排除了只提供云端的方案。
- **扩展的下一个瓶颈是治理**：当数据规模不再是问题时，「学生 vs 老师」这类指标口径反而成为最难的部分。
- 一句话：ClickHouse 在这里不是「更快的 Postgres」，而是一次范式切换——把预聚合从设计前提降级为事后优化。
