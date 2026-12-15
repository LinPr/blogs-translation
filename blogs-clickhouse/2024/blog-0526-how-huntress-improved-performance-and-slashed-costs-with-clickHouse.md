# 让 SIEM 更简单：Huntress 如何用 ClickHouse 提升性能并把成本砍掉九成

> 原文标题：SIEM made simpler: How Huntress improved performance and slashed costs with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-huntress-improved-performance-and-slashed-costs-with-clickHouse
> 发布日期：2024-11-19
> 原文作者：ClickHouse

---

## 核心要点

- Huntress 把 SIEM 的存储与查询层从 Elasticsearch 换到 ClickHouse Cloud 后，同等负载的月度支出从 **7 万美元以上**降到**约 5 千美元**，整体成本降幅超过 **90%**。
- 新架构的写入吞吐可达**每秒 20 万条记录**，ClickHouse 处理这类批量插入「连眼睛都不眨一下」。
- 管线刻意做薄：Rails 后端 → Vector.dev 攒批与转换 → 通过 HTTP 直接写入 ClickHouse，没有额外的中间层。
- 三条踩坑经验：**分区只用于生命周期管理（TTL），不用于租户分片**；**排序键/主键是性能的第一决定因素**；**跳数索引不是万能药，必须先有正确的数据排序**。
- 团队在 **6–8 个月**内重写了 SIEM 方案，背景是要用 SMB 的预算提供企业级 7×24 安全监控——涉及 300 多万终端、100 多万 Microsoft 365 身份、约 50 万个日志源。

## 导读

这是一篇来自纽约 ClickHouse meetup 的客户分享：一家做托管安全的公司，如何把撑不住的 Elasticsearch 换掉。文章回答的核心问题是——当客户是没有预算、没有安全团队的中小企业，而数据量又是「300 万终端 + 50 万日志源」这个量级时，SIEM 该用什么数据库才既跑得动又付得起。结论是选 ClickHouse Cloud，因为它在不需要大量调优的情况下就能扛住每秒 20 万条写入，且月度账单从 7 万美元量级降到 5 千美元量级。读完能拿到的是一份「换库决策清单」和三条关于分区、排序键、跳数索引的实战教训。

---

[Huntress](https://www.huntress.com/) 的使命是让企业级安全能力人人可用。这家公司 2015 年由一群前美国国家安全局（NSA）的网络作战人员创立，其托管安全平台提供一整套方案，帮中小型企业抵御网络威胁。

但尽管 Huntress 对外把自己定位成一家安全公司，联合创始人兼 CTO Chris Bisnett 半开玩笑地承认：「我们私底下其实是一家大数据公司。」Huntress 管理着 300 多万个终端、100 多万个 Microsoft 365 身份，还有来自约 50 万个数据源的日志——能否分析和响应这个体量的信息，是它成败的关键。

在[纽约的一场 ClickHouse meetup](https://www.youtube.com/watch?v=lhsWNofOcdk) 上，Chris 讲了迁移到 ClickHouse Cloud 之后，Huntress 如何优化性能、解决扩展性难题、简化大数据工作流，同时**每个月省下数万美元**。

（原文此处嵌入了一段演讲视频：[YouTube 视频播放器](https://www.youtube.com/embed/h-dkVkEh5ec)）

## SIEM 的两难

[SIEM（Security Information and Event Management，安全信息与事件管理）](https://clickhouse.com/engineering-resources/siem) 系统用来收集、处理和分析组织网络内各类来源的日志与安全数据。它像一个集中枢纽，把防火墙、云基础设施、身份提供商以及其他设备的信息汇聚起来，实时发现并响应潜在威胁。

但管理 SIEM 在任何时候都不轻松。用 Chris 的话说，挑战是双重的：**体量**与**多样性**。SIEM 必须处理来自多种来源的海量数据，而每个来源都有自己的格式——syslog、JSON、纯文本等等。这要求 Huntress 这样的公司写自定义解析器和 schema，把数据标准化成可用的形态。而随着数据量暴涨，处理与存储的成本也跟着涨，效率与可负担性很难两全。

对 Huntress 来说，通用的 SIEM 难题又被客户画像放大了——这些客户是 IT 资源有限的中小企业。「他们没有大预算，也没有内部安全团队，但他们需要的东西和大型企业几乎一样，」Chris 这样描述 Huntress 的客户，「所以总得在某处做取舍。搞清楚怎么取舍，是我们的活儿。」

要让客户拿到和大企业同等的 7×24 监控与主动威胁防护，Huntress 需要一个更高效的数据库管理系统，既能处理来自数百万终端的日志，又能把成本压住。压力还来自时间表：他们给自己定的是 **6–8 个月**内把 SIEM 方案做出来。

「很多人说这事做不成，」Chris 说，「但我们还是做成了。」

## 寻找更合适的数据库

Chris 和团队开始寻找一个能承接不断增长的数据量、又不至于让成本失控的数据库。他们先从熟悉的选项入手，包括以前用过的 Elasticsearch。Elasticsearch 的搜索能力很强，但按 Huntress 的负载去扩展，用 Chris 的话说「贵得离谱」——每月要 7 万美元以上。他们也考虑过 Postgres，但正如 Chris 解释的：「问题在于，你想扩展就得搞出多个独立的 Postgres 数据库」，这带来了不想要的复杂度和更高的成本。

另一个候选是 Microsoft Sentinel，它在大数据量管理上的能力被短暂评估过。但对 Huntress 来说，在 Sentinel 这类现成方案上搭 SIEM，几乎没有做出差异化的空间。保持竞争优势很重要，他们需要一个贴合自身需求的独特系统，而不是依赖一个预先做好的产品。

就在这段时间，他们注意到 [ClickHouse Cloud](https://clickhouse.com/cloud) 越来越流行。团队决定试一试，结果发现这个托管服务能提供可扩展的方案，在满足 Huntress 数据需求的同时，成本只有 Elasticsearch 的零头——同等负载大约**每月 5 千美元**。ClickHouse 对[物化视图](https://clickhouse.com/docs/en/materialized-view)的支持和强大的查询能力，而且不需要大量配置，让它成为支撑 SIEM 的理想选择：性能、可负担性和客户的具体需求三者兼得。

「最棒的一点是零维护，」Chris 说，「我们只管把海量数据灌进去；它效率极高，还比其他方案便宜得多。所有条件都对上了。」

## Huntress 的新数据基础设施

Huntress 的 ClickHouse 实现，特点就是**简单**。「对我来说，简单通常意味着更便宜、更可靠，」Chris 说，「也意味着出问题的部件更少。」

他们是一家 Ruby on Rails 公司，因此用 Vector.dev（Datadog 开源的工具）在数据进入 ClickHouse 之前做攒批和转换。按 Chris 的说法，Vector 让 Huntress 能处理大规模插入——**每秒最多 20 万条记录**——而 ClickHouse 处理起来「连眼睛都不眨一下」。这套架构体现了 Chris 的理念：把基础设施做薄，减少故障点，降低成本和维护负担。

![Huntress 的数据管线](https://clickhouse.com/uploads/386382601_f9fcb272_9d89_4c88_b29b_6a1900aad069_b49ad86b4c.png)

*Huntress 的数据管线：Rails 与 Vector 先处理数据，再写入 ClickHouse，以获得最佳性能。*

数据源统一汇入 Vector，由它攒批并直接路由进 ClickHouse。团队用 HTTP 作为插入方式，利用 Vector 的模板语言把数据字段动态映射到 ClickHouse 的表结构。这套设置让 Huntress 的数据接入可以平滑扩展，不增加复杂度，也没有额外开销。

## 一路踩过的坑

对 Huntress 团队来说，落地和扩展 ClickHouse 并非一帆风顺。在纽约的演讲里，Chris 分享了几条关键经验：

### 分区

一开始，Huntress 按租户和天来做分区，这是 Postgres 等数据库里的常见做法。但他们很快撞上了限制，因为 ClickHouse 对单次插入涉及的分区数有限制。Chris 解释说，他们学到的教训是：ClickHouse 里的分区最适合用于**生命周期管理**，比如 time-to-live（TTL）配置，而不是用于主数据分片。

### 表的排序

定义好排序键对性能至关重要。Huntress 发现，按租户 ID 和其他常用字段对表排序，能大幅提升查询速度。正如 Chris 所说：「你的数据顺序、主键和排序键极其重要。这可能是 ClickHouse 里影响性能的最大因素。」

ClickHouse 能依据排序键跳过无关数据，这是很强的特性，但它要求你在最开始就把键定准。Chris 指出，事后修正表的排序既复杂又耗时——Huntress 团队亲身经历过这一点。

> 💡 **译注**：这里的关键在于 ClickHouse 的 MergeTree 是**按主键顺序物理存储**的，稀疏索引只记录每个 granule（约 8192 行）首行的主键值。因此排序键决定了「查询能否用二分定位到少数 granule 并跳过其余」，它的收益远大于事后补建任何二级索引。分区则只是目录级的目录切分，一旦分区数过多，每次插入都要为大量分区各开一个 part，写入会被放大——这正是「分区只做 TTL、排序键才做分片」的原因。

### 数据跳数索引

ClickHouse 的[数据跳数索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)能通过忽略无关 granule 来提升查询性能，但 Chris 说它们「并不魔法」。团队发现这类索引的工作方式和 Postgres 的二级索引不同：要让它生效，数据必须排序正确，索引也要有策略地用。设置不当时，Huntress 团队几乎看不到性能改善。「真正的性能问题在于，我们不得不访问多个 part 才能找到需要的数据，」Chris 说。

## 建一个可扩展、够高效的未来

通过迁移到 ClickHouse Cloud，Huntress 改变了数据管理的方式：成本削减超过 90%，性能同时提升。新设置能轻松处理每秒 20 万条记录，让 Huntress 可以随客户增长而扩展。物化视图和强大的查询能力等特性，给团队提供了所需的基础和框架，使他们能做出一个精简、低维护、既满足当下也面向未来的系统。

迁移到 ClickHouse 不仅增强了 Huntress 交付快速、准确威胁检测的能力，也强化了他们「让企业级安全人人可用」的使命。有了可扩展、高效的数据基础设施，Huntress 可以继续扩展服务，让全世界的中小型企业都能拿到全面而负担得起的防护。

（原文此处嵌入了一段 meetup 视频：[YouTube 视频播放器](https://www.youtube.com/embed/lhsWNofOcdk)）

> 想进一步了解 ClickHouse 如何在降低成本的同时提升性能与扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **换库的收益主要在「省调优」上**：Chris 反复强调「零维护」，说明 Huntress 最看重的不是极限性能，而是在不做大量索引设计和参数调优的前提下就能跑起来——这正是他们从 Elasticsearch 迁移后成本从 7 万降到 5 千美元/月的结构性原因。
- **管线越薄越可靠**：Rails → Vector → HTTP 直插 ClickHouse，没有额外的 ETL 服务或消息中间件。字段映射交给 Vector 的模板语言，省掉了自定义消费者。
- **分区 ≠ 分片**：ClickHouse 的分区是目录级切分，用于 TTL 和冷热分层；拿它做租户隔离会撞上「单次插入分区数」的限制，反而拖慢写入。
- **排序键要一次定对**：主键/排序键决定稀疏索引能否跳过 granule，事后修改代价高。按租户 ID + 高频过滤字段排序，是这篇案例里收益最大的一步。
- **跳数索引建立在排序之上**：跳数索引只是「在 granule 级别再加一层过滤」，如果数据本身没排好，查询仍要访问多个 part，索引几乎不产生收益。
- 一句话：当 SIEM 的瓶颈从「查得快不快」变成「付不付得起」时，把存储层换成列式、按排序键聚簇、写入吞吐上不封顶的 ClickHouse，是这篇案例给出的答案。
