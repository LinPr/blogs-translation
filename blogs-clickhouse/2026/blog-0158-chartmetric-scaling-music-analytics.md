# 音乐背后：Chartmetric 如何用 ClickHouse 扩展音乐分析

> 原文标题：Behind the music: How Chartmetric is scaling music analytics with ClickHouse
> 原文链接：https://clickhouse.com/blog/chartmetric-scaling-music-analytics
> 发布日期：2026-01-08

---

## 核心要点

- Chartmetric 用 ClickHouse Cloud 承载整个生产栈：播放列表缓存表已达 **55 亿行**、每天新增 **1500 万行**，31 个列的压缩后总大小只有 **340 GB**。
- 把 8 张时序表从 Aurora RDS 迁出后，RDS 占用从 **28 TB 降到 18 TB**（节省 36%），扫描 2016 年以来全部数据的查询从「一分钟超时」变成 **3 秒以内**。
- `projection` 是解决同步痛点的关键：一个按最近修改行排序、一个按 ISRC 排序，本质是 ClickHouse 自己维护的小表，让写入模式与 API 访问模式可以同时被优化。
- 把大 `JOIN` 改写成 `WHERE` + `IN` 的 ID 列表并配合 `LIMIT`/`OFFSET` 分批后，Taylor Swift 曲目元数据查询从扫描 17,000+ granule、申请近 30 GB 内存（直接报错）降到 <400 granule、300 MB、**98 毫秒**。
- 播放列表缓存管线从每小时一次提升为**每 5 分钟一次**（实际常低于 2 分钟）；top-artist 查询从 Snowflake 的约 20 秒降到 ClickHouse 的约 **1.5 秒**。
- 结论不是「ClickHouse 替换一切」：Postgres 继续管一致性与复杂关系查询，Snowflake 继续做黑盒分析，ClickHouse 专门吃时序与实时分析这层。

## 导读

这是一篇客户案例的续篇：2025 年 3 月 Chartmetric 分享过「从 Postgres 和 Snowflake 迁到 ClickHouse」的初步经验，九个月后他们在多伦多 meetup 上讲了迁移之后真正难的部分。文章的重点不是「快了多少倍」，而是两个具体的工程坑——`projection` 如何替代 Postgres 的 B-tree 索引来支撑每小时同步，以及大 `JOIN` 为什么会 OOM、为什么改成 `WHERE` + `IN` 加分批就能把内存压下去两个数量级。读完你会拿到一组可以直接对号入座的模式：什么时候加 projection、什么时候放弃 join、以及 `VersionedCollapsingMergeTree` 加 `row_active` 标记如何在不依赖 `FINAL` 的前提下实现更新与删除。

---

## 摘要

Chartmetric 用 ClickHouse Cloud 为数十亿行音乐、播放列表与互动数据提供实时分析。他们从 Postgres 和 Snowflake 迁移过来，以提升速度并降低存储成本；如今查询速度快了 10–15 倍，成本却低得多。今天，ClickHouse 支撑着一个 55 亿行的播放列表缓存——每天摄入 1500 万以上新行——以及面向 LLM 的查询，后者使用批量化的 `WHERE` + `IN` 过滤与 projection。

[Chartmetric](https://chartmetric.com/) 追踪着音乐行业的脉搏。这个平台每天从流媒体服务、社交媒体和音乐榜单摄入数百万行数据，为 A&R 团队的仪表盘、唱片公司的报告，以及正在规划下一步的艺人提供洞察。

到 2024 年，这份数据体量已经膨胀到数十亿行，而他们的系统扩展速度跟不上。[去年三月](https://clickhouse.com/blog/chartmetric-uses-clickhouse-to-turn-artist-data-into-music-intelligence)，首席工程师 Peter Gomez 分享了团队如何应对这一挑战：把时序负载从 Postgres 和 Snowflake 迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud)。这次迁移让慢查询变快，并把 RDS 存储削减了 10 TB。

在那之后，团队走得更远了。如今 ClickHouse 支撑着全公司的生产负载，从面向 LLM 的查询，到每五分钟刷新一次的超大播放列表缓存管线。起初只是一次有针对性的性能修复，如今已演变成 Chartmetric 实时数据栈的基础组成部分。

在[2025 年 9 月的多伦多 meetup](https://clickhouse.com/videos/toronto-meetupSep1) 上，首席数据工程师 Umang Sharaf 分享了这一演进今天的样子。他讲解了团队的架构、新的查询模式，以及扩展一个每天摄入 1500 万以上新行的播放列表缓存所做的取舍。

## Chartmetric 走向 ClickHouse 之路

今天，Chartmetric 每小时处理约 300,000 个请求——大约每秒 80 个——分布在 Web 应用、外部 API 和一个小型公共 API 上。平台追踪超过 1200 万位艺人、1.4 亿首曲目、4500 万张专辑，以及近 3000 万个播放列表。

「这些数字增长得非常快，」Umang 说。「仅仅一年，艺人数量就增长了 13%，因为新艺人不断加入 Spotify、Apple Music、Amazon 等平台。」

2024 年之前，团队依赖 Postgres、Snowflake、Elasticsearch 和 Airflow 的组合。Postgres 承载核心应用数据与业务逻辑，Snowflake 支撑分析，Elasticsearch 驱动搜索与过滤，Airflow 编排数据管线。但这些系统都不是为 Chartmetric 所需的规模与灵活性而设计的。

「存储很贵，而且有大量低频访问和冷数据，」Umang 说，并指出他们的 AWS Aurora RDS 占用中包含 28 TB 历史数据。Snowflake 每天要跑 700 多张缓存表和转换表，「非常昂贵，而且显然不适合我们的 API 延迟要求」。与此同时，Elasticsearch 又快又灵敏，但「只适用于特定场景——而且写 JSON 不像写 SQL 那么容易」，他补充道。

Chartmetric 的 ClickHouse 之旅始自一台小小的 EC2 实例。「但随着我们越用越多，」Umang 说，「我们的用量和基础设施需求也跟着上去了。」2024 年夏天，他们迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud)。如今他们按负载类型使用多个 warehouse：「一个给应用和 API（只读），一个给数据科学与分析，一个给数据工程任务，比如同步和 ETL」，Umang 说。

## projection 的重要性

去年三月，Peter 描述了把时序数据从 Postgres 和 Snowflake 迁到 ClickHouse 如何带来 10 TB 的存储缩减和查询速度的大幅提升。在多伦多 meetup 上，Umang 更深入地讲了随之而来的挑战与优化。

如 Umang 所解释的，他们遇到的问题不是摄入性能。「ClickHouse 摄入新数据的效率非常高，」他说。「那部分毫无波折。」

真正的挑战是同步。这些表是按 API 访问的需求排序的，而不是按更新模式。在 Postgres 里，B-tree 索引能很好地处理这件事。但在 ClickHouse 里，每小时运行的同步任务开始遇到超时和内存问题。

解决方案是 [projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection)，Umang 把它描述为「不太算聚簇，也不太算索引……它们本质上是 ClickHouse 直接维护的小表——一种很好的免运维实现，这样就不用从 API 代码里去创建、维护和引用多个视图，一切都存在于基表自身之内。」

一个 projection 暴露最近修改过的行，另一个按 ISRC 排序——ISRC 是音乐行业里相当于书的 ISBN 的标识。这些让精确查询不必做全扫描。团队常常根据负载给一张表配多个 projection。虽然 Umang 指出 projection 会让删除变复杂，但这个取舍是值得的。「相比 Snowflake 只能有一个聚簇键，这带来了巨大的灵活性，」他说。

用这个办法，仅迁移 8 张时序表就把他们的 RDS 占用从 28 TB 降到 18 TB——节省了 36%。而那些需要回溯到 2016 年数据的查询，在 Postgres 和 Snowflake 里常常一分钟后就超时，现在 3 秒内就能跑完。

> 💡 **译注**：projection 之所以能在这里替代 B-tree 索引，是因为 ClickHouse 的稀疏主键只能按建表时的 `ORDER BY` 键快速定位，而同步任务恰恰需要「按最后修改时间取最新一批行」这种与主键无关的访问路径。如果改用物化视图，就得在 API 代码里记住该查哪个视图、删除时还要同步维护；projection 把这些小表挂在基表上，由 ClickHouse 自己保证与基表一致，代价是删除操作不能直接穿透到 projection。换句话说，它换来的是「写一次、按多种顺序读」，而付出的代价是「删除要绕路」。

## 用 WHERE + IN 重新思考 JOIN

随着 Chartmetric 把 ClickHouse 的用途扩展到时序负载之外，他们开始创建[扁平化、反范式的表](https://clickhouse.com/docs/data-modeling/denormalization)，以支撑一个基于 LLM 的艺人与曲目数据查询界面。但要 join 大型数据集——曲目元数据、指标、播放列表历史——说起来容易做起来难。「我们经常撞上内存溢出，」Umang 说。

今年早些时候，Peter 分享过几条限制 `JOIN` 复杂度的初步经验：尽可能预连接、每次查询不要 join 超过一张大表、用 projection 加速扫描。不过团队仍觉得还有改进空间。

突破口来自把 join 换成 [WHERE](https://clickhouse.com/docs/sql-reference/statements/select/where) 与 [IN](https://clickhouse.com/docs/sql-reference/operators/in) 过滤。他们不再直接在艺人和曲目表上做 join，而是先取出相关曲目 ID 的列表，再用这个列表过滤主表。为了降低内存压力，他们用 [LIMIT](https://clickhouse.com/docs/sql-reference/statements/select/limit) 和 [OFFSET](https://clickhouse.com/docs/sql-reference/statements/select/offset) 把查询拆成更小的批次。

效果非常显著。一个拉取 Taylor Swift 歌曲曲目元数据的查询，起初扫描了 17,000 多个 granule，试图使用近 30 GB 内存，最终报错。改成 WHERE + IN 之后，同一个查询扫描不到 400 个 granule，98 毫秒跑完，只用了 300 MB 内存。

团队进一步在这些过滤之上叠加了分批。对于一个拉取 Swift 曲目自 2016 年以来全部播放列表历史的查询，原始 join 耗时 107 秒、占用 5 GB 内存。分批之后，每个子查询在 0.5 秒内完成，只用了 44 MB 内存。

「时间少了 50%，内存少了 99% 以上，」Umang 说。「有些情况下它比普通 join 还慢，但这些是隔夜跑的查询，所以无所谓。降低内存占用对我们是个重要目标，而这真的帮了大忙。」

## 打磨播放列表缓存

播放列表缓存是 Chartmetric 最重要也最复杂的表之一。它追踪哪些艺人出现在近 30,000 个播放列表中、出现频率、位次，以及播放列表的类型（例如编辑精选、算法生成、品牌合作）。它支持按艺人、曲目、专辑或播放列表 ID 过滤，并存储了近十年的数据。用户靠它看到接近实时的变化，尤其是在周五——Spotify 等平台会在那天刷新热门播放列表。

在 Peter 三月演讲时，这张表约有 20 亿行，每天新增超过一百万行。管线每小时跑一次，删除标记在 Snowflake 中生成后同步进 ClickHouse。为此，团队用了 [VersionedCollapsingMergeTree 引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/versionedcollapsingmergetree)，这让他们可以用 `row_active` 标志把旧行「置为无效」并插入更新后的版本，而不必依赖 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 查询或后台去重。

自那以后，系统规模显著扩大，团队也在持续打磨它。七月，他们把整条摄入管线搬到了 ClickHouse 上。「我们现在能每五分钟跑一次，扩展性非常好，」Umang 说。「实际上我们是每五分钟跑一次，但经常两分钟以内就跑完。」

今天，播放列表缓存表有 55 亿行，每天摄入 1500 万条新记录。它包含 31 个列，覆盖从播放列表类型到位次历史的各类信息，而整张表压缩后只有 340 GB。「跟 Postgres 比比，」Umang 说，「那边只有七个列的原始数据就占了半 TB。」

查询性能也有了巨大跃升。在 Postgres 里查询常常在 60 秒左右超时，Snowflake 上 top-artist 查询要花 20 秒左右，而现在同样的查询在 ClickHouse 里约 1.5 秒返回，即便带上复杂的过滤条件。「这对我们的应用和 API 来说太棒了，」Umang 说。

## 快、灵活、可组合

用 Umang 的话说，「ClickHouse 作为多系统数据栈的一环工作得非常好。」Postgres 仍然是保持一致性和运行复杂关系查询的必需品，Snowflake 继续支撑黑盒分析——而 ClickHouse 已被证明「非常适合时序数据」，且成本低得多。

他把 VersionedCollapsingMergeTree 引擎称为「改变游戏规则的东西」，并补充说：「从 20 秒提速到 1.5 秒非常有意义。」虽然他们最初在大 `JOIN` 上吃了苦头，但靠分批和 projection 克服了这些困难。「ClickHouse 对我们来说非常灵活，」他说，并特意感谢了 ClickHouse Cloud 的支持团队。

对 Chartmetric 而言，结果是一个既快又可扩展、完全适配实时分析的系统，同时能与栈里的其他工具干净地集成。

---

## 立即开始

你的团队的数据栈需要提速吗？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-34-get-started-today-sign-up&utm_blogctaid=34)

## 总结

- **迁移不是一次性的，而是持续演进**：Chartmetric 从一台 EC2 上的开源版起步，2024 年夏天转入 ClickHouse Cloud，2025 年 7 月把播放列表摄入管线整体搬进 ClickHouse，把刷新频率从每小时提到每五分钟。每一步都在扩大 ClickHouse 的职责边界，而不是推翻上一步。
- **写入模式与读取模式冲突时，先想 projection**：按 API 需求排序的表支撑不了按修改时间同步，加 projection 比改主键或维护物化视图更省事，代价是删除路径要额外设计。
- **大 JOIN 在 ClickHouse 里要主动改写**：先查出 ID 列表再用 `WHERE` + `IN` 过滤，配合 `LIMIT`/`OFFSET` 分批，能把 30 GB 级内存申请压到 300 MB 级。这条经验对面向 LLM 的自动生成 SQL 尤其重要——模型最容易写出的就是多表 join。
- **压缩率本身就是成本项**：55 亿行、31 列压到 340 GB，对比 Postgres 七列半 TB，存储账单和扫描量的差距是数量级的。
- **适用边界**：Postgres 仍负责一致性约束与复杂关系查询，Snowflake 仍负责黑盒分析；ClickHouse 的位置是「时序 + 实时分析 + 高压缩」，把它当万能替代品会在 join 和删除上翻车。
