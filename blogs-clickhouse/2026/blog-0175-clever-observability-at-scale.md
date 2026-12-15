# Clever 用 ClickHouse Cloud 在同等成本下多摄入 200 倍日志

> 原文标题：Clever ingests 200x more logs at the same cost with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/clever-observability-at-scale
> 发布日期：2026-07-01
> 原文作者：ClickHouse

---

## 核心要点

- Clever 是美国 K-12 教育领域最大的身份平台，覆盖全美 77% 的 K-12 学校、2900 万以上师生；它在 400 个 AWS Fargate 服务与 200 个 AWS Lambda 上每月产生约 **150 TB 未压缩日志**。
- 从 Datadog 迁到 ClickHouse Cloud 后，可索引日志从**只索引 10%** 变成**全量索引**，保留期从 **3 天延长到 60 天**，检索量因此扩大 **200 倍**，而成本零增长。
- 自研查询层 **Q-Layer** 把 Grafana 的 LogQL 子集翻译成 ClickHouse SQL，工程师无需学 SQL 也能用熟悉的方式查日志。
- Schema 的关键三招：把 `level`、`service` 等高频字段抽成独立列；其余字段以「原始 JSON + attributes Map」双写；`ORDER BY` 用**负 Unix 时间戳倒序**存储，查询耗时提升 **8–10 倍**。
- 韧性靠三件事：prod / dev 日志物理隔离、跨 us-east 与 us-west 双区域写入并用 `remoteSecure` + Merge 表拼接、全栈 Terraform + Goose 代码化管理。
- 月均 150 TB 日志压到 **10 倍压缩比**；反向排序看似反直觉，却是这套系统最划算的一次优化。

## 导读

这是一篇客户案例，讲 Clever 的工程师 Jake Gutierrez 如何把一套「双脑」日志系统——Datadog 只存 3 天且只索引 10%，剩下的扔进 Athena 要写 SQL 才能查——重建成一套所有工程师都能用的日志平台。文章的干货不在「换了什么产品」，而在他们为了让 ClickHouse 适应结构化 JSON 日志所做的具体决策：为什么把时间戳取负排序、为什么主键已经有序还要在时间戳上再加一个 minmax 索引、为什么 dev 环境必须单独一个服务。读完你能拿到一份可直接照抄的日志 Schema 设计清单，以及一个判断依据：什么时候该自研查询层，什么时候 ClickStack 的默认 Schema 就够了。

---

[Clever](https://www.clever.com/) 的使命是把每个学生连接到广阔的学习世界。作为 K-12 教育领域领先的身份平台，Clever 为超过 2900 万师生提供安全的数字化学习体验，覆盖全美 77% 的 K-12 学校。

在这样的规模下，日志增长得非常快。Clever 在 AWS Fargate 上运行 400 个服务和 worker，同时还有 200 个 AWS Lambda，每月产生约 150 TB 日志。对高级软件工程师 Jake Gutierrez 来说，如何让这些日志对 Clever 其他工程团队保持可用，本身已经成了一个问题。

Jake 与解决方案架构师 Jake Vernon 一起参加了一场[网络研讨会](https://clickhouse.com/videos/clever-observability-at-scale)，会上他们详细讲解了如何重建日志基础设施，以及从 Datadog 迁移到 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 之后，如何在零额外成本的前提下多索引 200 倍的日志。

## 一套令人沮丧、彼此割裂的日志系统

在 ClickHouse 之前，Clever 把所有日志都发给 Datadog。问题在于 Datadog 只索引了 Clever 约 10% 的日志，而且只保留三天。剩下 90% 进了 AWS Athena，在那里可以保留最多 60 天，但必须写 SQL 才能访问。任何想排查问题的工程师，都得先判断自己是不是要看三天保留窗口之外的数据，然后切换工具。

> 「这套双脑系统被证明非常令人困惑，」Jake 说。「工程师会说『我的日志去哪了』，因为我们没有索引 debug 日志。或者他们会说『这个错误日志是三天前开始的』，而实际上开始得早得多。如果他们想看 30 天的趋势，那会非常困难——只能去 Athena 查。」

## 把他们引向 ClickHouse 的三个要求

为了找到更好的方案，Clever 团队从三个要求出发。

第一，他们希望能把所有日志存在一个地方并保留 60 天。这样才能为工程师提供发现趋势、有把握地排查问题所需的历史上下文。

第二，方案必须价格有竞争力、高可用，最好是托管服务，用 Jake 的话说，「这样我们不用承担那部分运维开销」。

第三，必须易用。Clever 的大多数工程师日常并不写 SQL。Jake 说，新系统需要「非常直白，类似 Datadog，性能也在同一水平」。

[ClickHouse Cloud](https://clickhouse.com/cloud) 满足了这些条件。Jake 回忆道：「我们遇到 ClickHouse，是因为最近出现了很多备受关注的可观测性用例。」他们也评估了其他几个基于 ClickHouse 的方案，但都因为「存储全量数据集太贵」而排除。ClickHouse 的托管服务达成了恰当的平衡：既给了 Clever 需要的性能，又把成本与运维负担压得很低。

## 面向可观测性的 ClickHouse Schema 设计

正如 Jake 所说，[Schema 设计](https://clickhouse.com/docs/use-cases/observability/schema-design)是 ClickHouse 社区里比较有意思的话题之一。「在 ClickHouse 里存日志有很多种不同方式，」他说。Clever 的日志大部分是结构化 JSON，因此团队希望有一种方式能在**写入时**就建好索引，而不是在**查询时**才解析。

接着，像 `level` 和 `service` 这类会被频繁查询的字段被直接抽取到独立列里。对于其余字段，团队采用了 Jake 所说的混合方案：把完整日志同时存成原始 JSON 字符串和一个 attributes Map。这个 Map 只包含尚未抽取到独立列的字段，因此工程师既能快速取到顶层字段，又只在需要更多细节时才展开原始 JSON。

Clever 使用了多种[数据跳过索引](https://clickhouse.com/docs/optimize/skipping-indexes#minmax)。时间戳列上的 [minmax](https://clickhouse.com/docs/optimize/skipping-indexes#minmax) 索引让常规的时间戳过滤依然正常工作。body 字段上的 token [bloom filter](https://clickhouse.com/docs/optimize/skipping-indexes#minmax) 让大小写不敏感的全文本搜索变得很快。Map 键上的 bloom filter 与 Map 值上的 token bloom filter，把这种可搜索性延伸到属性里。通过内部基准测试，Jake 确定 body 与属性值索引的粒度为 **32** 时，性能与索引体积之间的平衡最好。

用 Jake 的话说，[分区](https://clickhouse.com/docs/partitions)「挺直白的」——按日期分区，配合 60 天 TTL，并启用 [`ttl_only_drop_parts`](https://clickhouse.com/docs/use-cases/observability/clickstack/ttl)。「这样整分区丢弃的性能相当好，」他指出。

接下来是[主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)与 [ORDER BY](https://clickhouse.com/docs/sql-reference/statements/select/order-by)。「这里就有意思了，」Jake 说。Clever 没有按时间正序存储记录，而是**反序**存储，按负的 Unix 时间戳排序。这意味着 ClickHouse 会在数据的前端就找到目标，而不必一路扫描过去。结果是查询时间提升 **8–10 倍**。时间戳列上的 minmax 索引（Jake 指出，考虑到主键，它看起来可能是冗余的）正是让常规时间戳过滤继续正常工作、同时不必让工程师把查询条件反过来写的原因。

> 💡 **译注**：为什么「取负排序」能快一个数量级，而不是简单的「运气好」？ClickHouse 的稀疏主键索引把数据按 `ORDER BY` 切成 granule，查询时先二分索引定位到可能命中的 granule 范围，再顺序扫。可观测性查询几乎总带「最近 N 分钟」这个条件——按时间正序存，最新数据排在最后，最近窗口恰好落在索引的末端，却仍然是一段连续的远端数据；更要命的是写入持续追加，最近的 part 不断新增，查询要跨很多 part。取负号之后，最新数据排在**最前**，最近窗口变成索引最前面的一小段，二分几乎立刻定位、扫描范围最小。代价是所有查询条件都得跟着反转，所以团队才保留时间戳上的 minmax 索引——让工程师写正常的时间条件，由索引负责剪枝。这是一次典型的「用存储布局换查询延迟」的取舍：写入时多算一个负号，读时省掉一个数量级的 IO。
>
> 但也要看清边界：这套布局是**为「总是查最近」这一访问模式定制的**。如果你的查询大多是大范围历史回溯、或者按 `service`、`trace_id` 这类非时间维度检索，倒序带来的收益会小得多，甚至因为时间条件与排序键不一致而需要额外的 minmax 索引兜底。先确认访问模式，再决定要不要学这一招。

时间戳同时以秒和毫秒两种精度存储。「我们先按秒过滤时间戳，再用毫秒在这个范围内收窄，」他解释。「这样性能和压缩都相当好。」

最后，Clever 启用了 ClickHouse Cloud 的 [`cache_populated_by_fetch`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#cache_populated_by_fetch) 设置，它会在数据摄入时主动在副本上填充 filesystem cache。这有助于保证无论请求落在哪个副本上，查询性能都一致。正如 Jake 所说，「发往任意一个副本的 SELECT 查询，结果和性能都应该是一致的。」

## 保持系统的韧性

「可观测性是任何系统最重要的部分之一，」Jake 说，「这意味着它必须能抗故障、必须高可用。」他梳理了 Clever 的三条韧性要求：生产与开发日志分离、写入多个区域、以及把整套系统当作代码来管理。

他说，分离 prod 与 dev 日志主要目的是「避免争抢」。例如某位开发者跑压测可能让日志量暴增，把生产日志系统打挂。一个独立的 dev ClickHouse 服务消除了这个风险，为团队提供一个可以安全测试日志管道变更、又不影响生产的环境。

![clever_jul2026_image1.jpg](https://clickhouse.com/uploads/clever_jul2026_image1_96612a9bda.jpg)

*生产日志按区域拆分到两个 ClickHouse 服务，而 Dev 日志存放在另一个独立的 ClickHouse 服务中。*

由于 Clever 跨多个 AWS 区域运行，团队希望日志系统也是多区域的。Jake 说，这样「如果 ClickHouse 在 us-east-1 出问题或者有连通性问题，我们不会一下子丢掉那个区域的全部日志」。生产日志按区域和环境拆分：us-east 和 us-west 各有一个 ClickHouse Cloud 服务，第三个服务承载 dev 日志。ClickHouse 的 [remoteSecure](https://clickhouse.com/docs/sql-reference/table-functions/remote) 表函数与 [Merge 表](https://clickhouse.com/docs/engines/table-engines/special/merge)把两个生产服务拼成一个可查询的表面，读取在两个区域之间做负载均衡。

> 「ClickHouse Cloud 的多区域可用性给了我们所需的业务连续性与灾难恢复能力。一旦发生故障，我们可以轻松停止并把所有读写重定向到其中一个服务，韧性高得多。」—— Jake Gutierrez，Clever 高级软件工程师

基础设施即代码这条要求是为了让系统易于复现。每个 ClickHouse 服务、密钥和 KMS key 都由 Terraform 提供。Schema 变更通过 Goose 用增量 SQL 迁移文件管理，凡是需要动态创建资源的部分（例如连接各区域服务的 remote 表）则由基于 Go 的迁移补充。「Go 函数在拉取凭证时也很有用，这样我们不必把明文密码存在 GitHub 上，」Jake 说。

## 让 ClickHouse 用起来像家里一样顺

Jake 讲的第三个方面是查询体验。「我们想要类似 Datadog 的东西，让工程师能轻松上手这套新系统，没有陡峭的学习曲线，」Jake 说。虽然直接对 ClickHouse 写 SQL 很强大，但 Clever 的大多数工程师日常并不写 SQL。他们熟悉 Grafana 并希望继续用它，然而官方的 ClickHouse Grafana 插件不支持他们这种非标准 Schema。

于是 Clever 团队自建了查询层。这个被称为「Q-Layer」的服务实现了 Grafana LogQL 的一个子集，并在背后把这些查询翻译成 ClickHouse SQL。工程师用熟悉的、类 Datadog 的语法写查询，Q-Layer 负责翻译。正如 Jake 指出的，「更复杂的查询仍然可以直接写 SQL，而且工程师随时可以请求改进 LogQL 的实现。」[Projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection) 支撑日志量图表的快速计数查询，而[物化视图](https://clickhouse.com/docs/materialized-views)驱动日志标签的 IntelliSense 式自动补全。

用 Jake 的话说，结果是工程师可以随手查询、不必去想底下跑的是什么的一套日志系统。

> 💡 **译注**：为什么「自研一个 LogQL → SQL 的翻译层」对这类团队来说往往是理性的，而不是重复造轮子？关键在于**迁移成本落在谁身上**。400 个服务、上百名工程师，如果换系统意味着每个人都要学 SQL 并重写 dashboard 和告警查询，迁移的真实阻力不是存储成本，而是「几百个人同时被打断」的组织成本。把复杂度集中到一个两人维护的 Q-Layer 里，等于把一次性的、可控的工程投入，换成所有人零学习成本——这是一笔很划算的账。代价同样明确：LogQL 子集之外的表达能力要靠「请求改进」来补，长期看这个服务会变成必须有人维护的资产；如果团队本来就愿意学 ClickHouse SQL，直接用官方 Grafana 插件或 ClickStack 会更省事。

## 200 倍日志，0% 成本增长

在 ClickHouse 就位之后，Clever 每月 150 TB 的日志获得了 **10 倍压缩比**。而 Datadog 只索引这些日志中的 10%，ClickHouse 却索引全部，可检索日志量因此增长 **200 倍**。

> 「用 ClickHouse，我们看到 10 倍压缩比和 200 倍的可索引日志量。这些日志对所有工程师都易于获取；他们不用再想是去 Grafana、Athena、Datadog 还是别的地方。而这一切都在成本零增长的情况下达成。」—— Jake Gutierrez，Clever 高级软件工程师

对于想搭类似系统的人，Jake 的建议很简单：直接开始。「在本地起一个 ClickHouse 自己试试，」他说。「哪怕只是往表里插些随机记录，或者把一部分日志回填进 ClickHouse 集群，对我帮助都很大。」Jake 还建议初期并行跑两套系统。「这帮助我们确保要迁过去的那套确实比现有的更好，」他说。

Clever 为他们自己的结构化 JSON 日志定制了 Schema，但并不是每个团队都需要从零开始。对于使用 OpenTelemetry 的团队，[ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview) 开箱即提供一套优化过的 Schema，专为每天数十 TB 级别的可观测性负载设计。Clever 采用的许多技术，包括抽取高频查询字段、使用数据跳过索引、针对常见访问模式优化排序顺序，也正是我们在为更大规模部署调优 ClickStack 时推荐的原则。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1158-get-started-today-sign-up&utm_blogctaid=1158)

---

## 总结

- **200 倍不是靠更快的数据库换来的，是靠「原来只索引了 10%」这个前提**：真实增量是全量索引 + 保留期 3 天 → 60 天，成本没涨才是关键结论，读者照抄时应先核对自己的基线到底是什么。
- **Schema 四件套可直接复用**：高频字段抽列、原始 JSON + 剩余属性 Map 双写、body/属性值上 token bloom filter（粒度 32）、按日期分区 + 60 天 TTL + `ttl_only_drop_parts`。
- **倒序时间戳是性价比最高的一招**（8–10 倍），但它绑定「总查最近」的访问模式；同时必须保留时间戳上的 minmax 索引，否则工程师得手写反向条件。
- **`cache_populated_by_fetch` 值得默认打开**：多副本场景下它让命中哪个副本不再是性能抽奖，牺牲的是写入侧的一点额外 IO。
- **韧性三件套是组织问题不是技术问题**：dev 单独一个服务避免压测打挂生产；跨区写 + `remoteSecure`/Merge 表拼一个查询面；Terraform + Goose 保证整套能被复现。
- **不是所有人都要自研 Q-Layer**：本文作者自己就指出，用 OpenTelemetry 的团队直接用 ClickStack 的开箱 Schema 更省事；自研翻译层的价值只在「几百名工程师的学习成本」远大于维护成本时才成立。
