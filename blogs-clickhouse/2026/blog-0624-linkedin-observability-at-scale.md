# LinkedIn 如何把 ClickHouse 从分布式追踪扩展到指标发现与分析

> 原文标题：How LinkedIn extended ClickHouse from distributed tracing to metric discovery and analytics
> 原文链接：https://clickhouse.com/blog/linkedin-observability-at-scale
> 发布日期：2026-10-01

---

## 核心要点

- LinkedIn 的可观测性团队先在分布式追踪上验证 ClickHouse，再把「指标元数据发现与分析」也迁到同一套技术栈上。
- 即使只做 **1% 头部采样**，追踪系统每天仍产生约 **0.8 万亿条 span**、**200 TB** 未压缩数据；部署跨 **3 个数据中心**，每个数据中心一个 ClickHouse 集群。
- 新指标元数据索引把原先**三套系统**（自研内存搜索引擎、Elasticsearch、自研内存 KV）合并成**单一 ClickHouse 集群**，承载 **130 亿+ 指标**、每天约 **30% 更替**。
- 该索引目前每分钟服务 **15 万+ 查询**，平均延迟 **68 ms**，且这个均值已包含旧系统根本跑不动的重聚合查询。
- 迁移后内存降至原三套系统的约 **1/5**、算力降至约 **2/3**，并留有把指标量**翻倍**的余量；因为索引是**单分片**，团队无需再考虑 reshard。
- 迁移之所以「透明」，是因为公司内所有工具本来就都经过同一个网关——网关从「扇出到三套系统」改成「写 SQL 打 ClickHouse」，下游零改动。

## 导读

这篇讲的是一个很少被讲清楚的迁移逻辑：先拿一个高压场景（分布式追踪）把新数据库在生产里跑通、让多个团队熟悉它，再用积攒的信任去替换一套「谁都不敢动」的遗留系统。LinkedIn 的指标元数据索引仍用 RRD 语义承载 130 亿指标，三套系统各有各的天花板，而 ClickHouse 一次把三者收掉。读完你能看到迁移的**顺序**比选型更关键，以及「把网关当唯一入口」这种历史包袱如何反过来变成迁移的捷径。

---

LinkedIn 在全球有超过 10 亿会员和数千个相互调用的服务，一次信息流加载或职位搜索就会触及几十个后端系统。当其中某个变慢时，要找出元凶就得能看进所有这些系统内部。

这份可见性由公司的可观测性团队负责，他们掌管着让平台可被度量的整个技术栈：从主机、容器、服务、存储，一直到在线、近线与离线工作流以及真实用户监控，还有构建在其上的摄入、告警、分诊、on-call 和可视化层。这套栈覆盖各类可观测性信号，包括指标、日志、追踪、事件、profile 和异常。

LinkedIn 的 ClickHouse 之旅始于两年前的分布式追踪。正如 Arun Gupta 在 [2026 年 4 月旧金山 ClickHouse meetup](https://clickhouse.com/videos/meetupsjapril20262) 上详述的，团队把它部署到三个数据中心的生产环境，构建出一套每天处理约 8000 亿条 span 的系统，为工程师提供近乎实时的排障界面。"对 LinkedIn 的 ClickHouse 来说，这只是开始，"Arun 当时说。

（本次分享的演讲录像：[YouTube](https://www.youtube.com/watch?v=eSPy8uDQq0s)）

在 [Open House SF 2026](https://clickhouse.com/openhouse/san-francisco) 上，staff software engineer Jacob Zelek 接过了话头，分享 LinkedIn 可观测性之旅的下一步：团队如何把一套遗留的指标元数据系统合并到单一 ClickHouse 索引上，得到一个运行成本更低、能回答旧栈答不出的问题、而且还有充足增长空间的系统。

## LinkedIn 与 ClickHouse 的第一章 {#linkedins_initial_chapter_with_clickhouse}

2024 年，Arun 和团队正在推进一套基于 OpenTelemetry 的分布式追踪系统，端到端跟踪一个请求——从会员的 app 一路向下穿过它触及的每个后端服务。即使只做 1% 头部采样，这套系统每天也产生约 0.8 万亿条 span、200 TB 未压缩数据。他们需要的存储要能在写侧跟上这个量级，在读侧又要保持够快，因为正如 Arun 所说："当有人看到问题，或者工程师在调试自己正在加的功能时，他们应该能用我们的应用，并且很快看到 trace 在显示什么。"

在系统目标里，端到端摄入必须在 10 秒内完成，在两小时窗口内列出 trace 必须在 P99 下 2.5 秒内返回，按 ID 拉取完整 trace 必须在 750 毫秒内返回。他们还想要 [7 天保留策略](https://clickhouse.com/docs/guides/developer/ttl)、[分层存储](https://clickhouse.com/docs/observability/managing-data)、[可定制索引](https://clickhouse.com/docs/optimize/skipping-indexes)和[查询负载隔离](https://clickhouse.com/docs/operations/workload-scheduling)。最后，无论选什么方案，都必须支持 [KQL](https://clickhouse.com/docs/guides/developer/alternative-query-languages#kusto-query-language-kql)——LinkedIn 偏爱的查询语言之一。

如今这套部署横跨三个数据中心。每个数据中心有自己的 ClickHouse 集群，22 个 shard，由 PubSub 和一层 ingester 供数。团队跑的是红黑（red-black）配置，同时写入两个集群、从一个集群读，第二个随时准备在主集群出问题时接管，第三个负责验证。schema 是扁平化的，span 属性一并携带，在分布式表上做 3 副本本地复制。压缩比约 5 倍。每个节点稳态下每秒摄入 35 万条 span，峰值负载时冲出 120 万条。

![](https://clickhouse.com/uploads/01_pubsub_cross_data_center_ingestion_1_f66f781550.jpg)

*每个数据中心的 PubSub 向全部三个数据中心的 ingester 供数，其中一个集群专门用于验证。*

团队重排了表，把低基数列放到最前，按他们实际查询的字段[重新分区](https://clickhouse.com/docs/optimize/partitioning-key)，并在成本允许的列上收紧了 [Bloom filter](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types) 的误判率，把查询压到 2 秒以内。"这对我们来说意义重大，"Arun 说。

同样重要的是，这个项目把 ClickHouse 大规模推上了生产，并让好几个团队都能熟练使用它。当 LinkedIn 的可观测性团队把它从分布式追踪扩展到指标发现与分析时，这股势能证明是关键。

## 下一个挑战：遗留的指标元数据 {#the_next_challenge_legacy_metric_metadata}

多年前，LinkedIn 依赖一套名为 [RRDtool](https://en.wikipedia.org/wiki/RRDtool) 的遗留时序数据记录与绘图系统。然而它引入的命名约定从未消失，并且以 LinkedIn 的规模与体量一直留到了今天。

今天，这类指标仍然用 RRD 引用——一个把 2 到 6 个标准化维度拼接起来的字符串（例如 "my-server/responses.status.200.rrd"）。最初用户可以只指向单个指标，但后来某个时点团队引入了「对多个指标套正则」的能力，以便在一张图里生成多条序列，或每个匹配各生成一张图。"你能看出为什么这开始变成问题，"Jacob 说。

这个问题被 LinkedIn 的运营规模进一步放大。公司有超过 130 亿个仍在用 RRD 语义引用的指标，每天约 30% 的更替率。数以百万计的图和告警是这样定义的，仍有几十个工具和服务在查询 RRD 指标。与此同时，指标数量还在攀升，新的工具、服务和用例不断被接入。

对 LinkedIn 可观测性团队来说，挑战在于让人能在这一切之上做发现和分析。例如，工程师可能想问：哪些主机发出某个指标、某个服务发出哪些 RRD、哪些指标在全服务范围内匹配某个模式、以及唯一指标数在如何变化以追踪增长。"最大的问题是，"Jacob 说，"我们需要让人能查这些东西，直到我们最终把所有人迁走。"

旧栈已经长成了单一网关背后的三个独立服务。Jacob 加入时，那里有一个自研的内存搜索索引和一个自研的内存 KV 存储。他后来引入 Elasticsearch，希望它能服务所有查询、从而把其他服务去掉。"不幸的是，它变成了又一个需要服务这些查询的服务，"他说，并指出 Elasticsearch 处理较大的跨维度聚合并不好，返回大结果集意味着要在内存里序列化它们。

![](https://clickhouse.com/uploads/02_query_gateway_before_clickhouse_1_3b9887c42e.jpg)

*在 ClickHouse 之前，查询经单一网关进入，再扇出到三套独立系统：自研内存搜索索引、Elasticsearch 和自研内存 KV 存储。*

到 2025 年，三套现有服务都撞上了各自的扩展上限，管理三套独立系统成了运维负担，而且即使合在一起，它们也无法服务工程师提出的一部分查询。他们需要一个更好的方案。

{{< figure src="/images/posts/clickhouse/blog-0624-linkedin-observability-at-scale/01-compare.svg" caption="指标元数据索引迁移前后：三套各自撞到扩展上限的系统，被收拢为单一 ClickHouse 索引，并顺带拿到了旧栈答不出的分析能力。" >}}

## 在 LinkedIn 构建 ClickHouse 生态 {#developing_a_clickhouse_ecosystem_at_linkedin}

团队考虑过若干选项。再自研一套方案没有吸引力，因为正如 Jacob 所说，"它永远不可能像通用方案那样灵活"，而且相关专长只会局限在少数几个开发者手里。"我们已经做过这条路，不想再走一遍，"他补充道。

分片 MySQL 是熟悉的东西，但原因不对——团队此前用 Vitess 当权威数据源，发现它撑不住读扩展。Elasticsearch 已经手上有、也已经试过，但早先那次把流量迁上去的尝试失败了，团队只能把它留着做探索用途。

而 ClickHouse 支持全部现有查询。拿自研内存数据库做基准对比，大部分查询在 ClickHouse 上跑得更快，跑得慢的那些也仍落在可接受范围内。它的 quota 和 query log 让团队能看到是哪支团队或哪个服务在驱动每条查询，并且正如 Jacob 所说，"不仅能叫停滥用型查询，还能和那些团队一起把查询改写得更高效率"。作为一个持有全部维度的通用 OLAP 存储，它让团队能支持一些他们从没想到过的分析查询，其中有些还可以作为现有查询更高效的替代。

> "从追踪场景使用 ClickHouse 获得的经验，让接入新项目变得非常容易。我们正在 LinkedIn 构建一个 ClickHouse 生态。" —— Jacob Zelek，Staff Software Engineer

"对我们来说，扩展 ClickHouse 比引入另一个像 Elasticsearch 这样大家正在迁离的系统、或者自研一套只有我们团队才懂的东西，要舒服得多，"Jacob 说。

## 基于 ClickHouse 的新指标元数据架构 {#the_new_clickhousebased_architecture_for_legacy_metric_metadata}

当前架构"相当简单"，Jacob 说。团队的时序数据库通过一套持续变更捕获系统向 ClickHouse 供数，而原先为每一条元数据查询做前置的那个网关，现在会把这些查询改写成 SQL 并在 ClickHouse 上执行。

![](https://clickhouse.com/uploads/03_query_gateway_after_clickhouse_1_36a7379bb9.jpg)

*迁移之后，同一个网关把查询路由到单一 ClickHouse 索引，由时序数据库持续同步保持数据最新。*

Jacob 说，那个网关让迁移变得"透明"。公司里每个工具和服务本来就走它，所以当网关不再扇出到三套独立服务、而是改为向 ClickHouse 写 SQL 时，下游什么都不用改。"任何在用 RRD 的人，其实已经在用 ClickHouse 了，"他说。

底层是一张复制的 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 表，排序键围绕「让发现维度高效」来设计，并按唯一 ID 去重。变更捕获流是 at-least-once 投递，所以重复不可避免；让 ClickHouse 在 merge 期间把重复丢掉，意味着团队不必为这套语义加额外管道就能容忍它。管道先离线时序数据库构建一张全新的当日表，再用变更捕获数据把它追平，然后用别名切换表指针、在删除旧表之前完成流量切换。

[Projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection)承接旧系统跑不动的那批更重的聚合，包括 service 到 metric 的计数、service 到唯一 RRD 的计数，以及数据中心到主机的清单。schema 还直接暴露了各个维度，因此过去要对完整 RRD 字符串跑正则的工程师，现在改成在某一列上过滤。"这要高效得多，"Jacob 说。

{{< figure src="/images/posts/clickhouse/blog-0624-linkedin-observability-at-scale/02-flow.svg" caption="指标元数据的数据供给链路：时序数据库经变更捕获写入 ReplacingMergeTree，网关把元数据查询改写成 SQL，下游数十个工具无需改动即完成迁移。" >}}

> 💡 **译注**：这里最值得学的是「别名切换表指针」这一步。指标元数据是**被几十个下游系统实时依赖**的，所以不可能停机重建。做法是：先离线把当日全量数据在另一张表里建好，用变更捕获流把它追到跟线上齐平，然后把「别名」指向新表——切换本身是一次元数据操作，近乎瞬时；旧表在确认无流量后再删。这套「影子表 + 追平 + 别名切换」的模式在 ClickHouse 里很常见，原因是它能绕开「大表 ALTER 要重写数据」这个代价，把重建成本摊到离线链路上。代价则是有两倍存储峰值，以及切换瞬间的一次跳变需要验证。

## 结果与未来 {#the_results_and_the_road_ahead}

今天，这个合并后的索引在整个集群上每分钟服务超过 15 万条查询，平均延迟 68 毫秒。正如 Jacob 指出的，这个均值覆盖了所有查询类型，包括旧系统根本服务不了的那些缓慢、深度的分析查询。"如果你把它拆开看，会看到一些个位数毫秒的查询，"他说。它是在全部 130 亿+ 指标、且带着 LinkedIn 每天 30% 更替的情况下做到这一点的，而且只用了**一个分片**。

在资源方面，Jacob 估计迁移把内存用量降到原先三系统栈所需的大约五分之一，算力降到约三分之二。由于这个元数据索引是单一分片，团队不用再操心 reshard，它还有足够余量把指标量翻倍——这与已经撞到扩展上限的旧架构是一个很大的反差。

既然每个维度都可查询，大客户正在把他们旧的、正则密集的查询改写成更高效的索引原生查询。这意味着即使指标量继续增长，集群实际上可能随时间缩容。随着 LinkedIn 把图和告警从 RRD 语义迁到原生语义，同一个索引正在成为一种工具，帮助工程师发现并推理自己的指标——这加速了 Jacob、Arun 和可观测性团队多年努力推进的那场更大规模的迁移。

## 立即开始

你不需要 LinkedIn 那样的工程团队才能上手。用 ClickHouse Cloud 里的 Managed ClickStack 走个捷径，基础设施它替你管。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2479-get-started-today-sign-up&utm_blogctaid=2479)

## 总结

- **迁移的顺序比选型更重要**：LinkedIn 先用分布式追踪这个高压场景把 ClickHouse 跑进生产、培养了多个团队的经验，再去动「谁都不敢碰」的遗留指标系统。技术选型成立只是必要条件，组织信任才是充要条件。
- **单分片是这套方案的隐藏红利**：130 亿指标、每天 30% 更替、每分钟 15 万查询能跑在单一分片上，意味着不需要 reshard、不需要跨分片聚合，运维复杂度直接降一个量级。
- **网关是迁移的抓手**：所有下游本来就经过同一入口，把入口的「扇出三套系统」改成「写 SQL 给 ClickHouse」，迁移对数十个工具与服务就是透明的。遗留架构的耦合有时反而能变成迁移的捷径。
- **ReplacingMergeTree + at-least-once 是务实的组合**：既然变更捕获流本身允许重复，就把去重下推给 merge 阶段，不为「恰好一次」付出额外管道成本。
- **适用边界**：这套方案成立的前提是「元数据类查询以维度发现和聚合为主」。如果负载变成高并发点查或频繁的小范围更新，单分片 ReplacingMergeTree 会重新成为瓶颈。
- **一句话**：把三套各有天花板的系统换成一个还有余量的索引，收益不只是省了 4/5 内存，而是重新获得了「问新问题」的能力。
