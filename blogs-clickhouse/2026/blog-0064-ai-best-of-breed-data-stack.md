# AI 需要 best-of-breed 数据栈：Postgres 与 ClickHouse

> 原文标题：AI needs the best-of-breed data stack: Postgres and ClickHouse
> 原文链接：https://clickhouse.com/blog/ai-best-of-breed-data-stack
> 发布日期：2026-07-07
> 原文作者：Sai Srirampur

---

## 核心要点

- 在一批同时使用 Postgres 与 ClickHouse 的 AI 原生公司样本中，数据量在**六个月内平均增长超过 1,000%**，新增数据**超过 85 TB**。
- 传统「每小时 / 每分钟跑一次 ETL 搬到数仓」的模式已经不够：事务库写入的数据必须**在秒级**对分析查询可见，否则欺诈判断、线上事故定位都来不及。
- 作者的主张是 best-of-breed：Postgres 负责 OLTP（低延迟 CRUD、ACID、丰富索引、庞大 ORM 生态），ClickHouse 负责 OLAP（列存、skip index、增量物化视图、分布式缓存、原生 JSON 与全文检索、lazy materialization）。
- 两者之间由三条产品线连接：**PeerDB / ClickPipes** 做 Postgres CDC（个位数秒级复制，1000+ 家公司验证、支持多 TB 级 Postgres）、**`pg_clickhouse`** 让 Postgres 作为统一查询入口、**`pg_stat_ch`** 把 Postgres 查询遥测写进 ClickHouse。
- 新增的 **Postgres managed by ClickHouse** 把 Postgres 与本地 NVMe 存储结合，内置高可用、PITR、只读副本、fork 与端到端加密。
- 文章明确反对「单一引擎统一 OLTP + OLAP」与「在数据湖上加运维能力」两条路线：行存与列存本就为不同访问模式优化，通用存储层很难追上 MergeTree 这类专用引擎的实时分析性能。

## 导读

这是一篇立场鲜明的架构观点文章，回答的问题是：当 AI 应用把数据量和查询并发同时推高两个数量级时，数据层应该长什么样。作者给出的答案是「不要合并，而要拼接」——保留两个为各自负载专门设计的开源数据库，靠 CDC 与查询下推把它们连成一个体验上统一的数据栈。文章的价值不在跑分，而在于它把每个组件的**分工边界**讲清楚了：谁负责写、谁负责算、谁负责把两边接起来，以及为什么「统一存储」路线在实时分析上总会留下性能缺口。读完后你能判断自己的场景该选 best-of-breed 还是单一引擎。

---

过去几年里，我和成千上万家公司一起做 [Postgres](https://www.postgresql.org/) 与 [ClickHouse](https://clickhouse.com/) 相关的工作，亲眼看到 AI 改变了应用对数据库的要求。每个 AI 应用本质上都是一个数据应用：agent 产生海量的运维数据，而用户期望基于这些数据、往往在同一个请求里就拿到实时答案。这就改变了应用对数据库的要求。

在这篇文章里，我想探讨 AI 应用到底需要数据层提供什么、为什么 Postgres 与 ClickHouse 正在成为这类负载的天然组合，以及我们为了让这个组合对开发者足够易用做了哪些投入。

**TL;DR** AI 正以前所未有的规模加速数据增长，并且正在消解事务型（OLTP）与分析型（OLAP）[负载](https://clickhouse.com/resources/engineering/oltp-vs-olap)之间的传统分界线。要满足这些需求，需要 best-of-breed 的数据库——[Postgres](https://www.postgresql.org/) 与 ClickHouse，各自在它被设计来做的事情上做到极致，同时又能无缝协作。

## AI 需要什么，以及它如何改变数据格局 {#what-ai-needs-and-how-its-changing-the-data-landscape}

### AI 正在把数据层推向新的极限 {#ai_is_pushing_the_data_layer_to_new_limits}

AI 原生应用产生的数据远多于传统软件。每一次 prompt、响应、工具调用、评估和用户交互都会变成数据，推动数据量和查询并发双双爆炸式增长。

这里有一个能说明规模的数据点。在我们抽样的一批同时使用 Postgres 与 ClickHouse 的 AI 原生公司中，我们观察到数据量在**六个月内平均增长超过 1,000%**，新增数据**超过 85 TB**。

![AI 原生公司的数据量在六个月内平均增长超过 1,000%，新增超过 85 TB。](https://clickhouse.com/uploads/postgres_clickhouse_jul2026_image4_a4cd08fde5.png)

另外，随着 AI 从「vibe coding 出来的应用」走向生产系统，权衡也在变化。应用开始做的是关键业务决策，运行在更大的表面积和更大的规模上，这对数据层的可靠性和安全性提出了更高要求。

为了跟上这些需求，AI 需要一个能够实时摄入、处理和查询海量数据、并且始终可用且安全的数据层。快速开通和即时分支固然好，但如果底层数据栈不够快、不够可靠或不够安全，这些就没什么意义。

### AI 需要 OLTP 与 OLAP 实时协作 {#ai_needs_oltp_and_olap_working_together_in_real_time}

由 LLM 驱动的应用、AI 生成的洞察、异常检测、推荐引擎和自然语言界面，都要求在事务库与分析库之间建立紧得多的反馈回路。写入事务库的数据几乎必须立刻可被分析查询使用——无论是为了判断一笔可疑交易，还是为了诊断一次线上事故。

在这些场景下，传统「按小时或按分钟用 ETL 把数据搬进数仓」的模式已经不够了。事务库和分析库必须实时运转，从数据写入到可供分析之间只隔几秒。

### 开源基础与成本很重要 {#open_source_foundations_and_costs_matter}

AI 基础设施也在发生类似转变。随着团队越来越警惕专有 LLM 的锁定和不断上涨的 token 成本，他们也在重新思考数据栈的灵活性和经济性。开源数据库同时解决这两点：既支持自建也支持托管部署，需要变化时可以自由更换供应商，而且成本通常显著更低。

## 为什么 Postgres + ClickHouse 正在胜出 {#why-postgres-clickhouse-is-winning}

上面这些需求正在重塑 AI 原生公司选择的数据栈。Postgres 与 ClickHouse 正在成为默认选择：在坚实的开源基础上，把业界最好的实时事务与实时分析结合在一起。

我们来看看为什么会这样。

### Postgres 与 ClickHouse 都是各自领域的 best-of-breed 开源数据库 {#postgres_and_clickhouse_are_best_of_breed_open_source_databases}

**Postgres** 是世界上最流行的开源事务数据库。它为事务提供了极其可靠的支持，包括低延迟的 CRUD 操作、ACID 合规、丰富的索引、几乎支持任意查询的完整 SQL 接口、健壮的扩展框架，以及庞大的 ORM 与应用生态，这使它成为各地 Web 与 AI 应用的默认后端。

**ClickHouse** 则是这个星球上最快的分析数据库。它提供了一批专用能力：列式存储、skip index、增量物化视图、分布式缓存、原生 JSON 与全文检索、最近引入的 lazy materialization，以及数百项优化，全部聚焦于极致的实时分析性能。

两者都是企业级的，在高可用、可靠性和安全性上都有经过验证的能力。

除此之外，它们共享同一种开源哲学，背后都有庞大而活跃的社区。一个有趣的巧合：Postgres 最近刚庆祝了它作为开源数据库的 30 周年，而 ClickHouse 是 10 周年。

![Postgres 30 周年、ClickHouse 10 周年。](https://clickhouse.com/uploads/postgres_clickhouse_jul2026_image3_e41dbaac37.png)

这是 GitLab 联合创始人写的[博客](https://about.gitlab.com/blog/two-sizes-fit-most-postgresql-and-clickhouse/)，讲 Postgres 与 ClickHouse 如何互补、如何解决大多数数据问题。

#### 开发者喜欢 Postgres 与 ClickHouse {#developers_love_postgres_and_clickhouse}

Postgres 提供了业界最丰富的工具与集成生态之一，而 ClickHouse 结合了熟悉的 SQL、单二进制文件带来的轻松本地开发，以及几乎不需要大量调优的分析性能。两者一起带来了令人耳目一新的开发体验：「它就是能用」。这一点也反映在它们的广泛采用上——从数万家创业公司和 AI 原生公司，到 [GitLab](https://about.gitlab.com/blog/two-sizes-fit-most-postgresql-and-clickhouse/)、[Instacart](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4) 和 [Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/) 这样的企业。

![DB-Engines 排名：Postgres 与 ClickHouse 分别是最流行的开源 OLTP 与 OLAP 数据库。](https://clickhouse.com/uploads/postgres_clickhouse_jul2026_image1_44ca825776.png)

[DB-Engines](https://db-engines.com/en/ranking) 显示 Postgres 与 ClickHouse 分别是当今最流行的开源 OLTP 与 OLAP 数据库，两者的热度都还在上升。

### 用 Postgres 与 ClickHouse 统一 OLTP 与 OLAP {#unifying_oltp_and_olap_with_postgres_and_clickhouse}

***我们的思路很简单：把 Postgres 与 ClickHouse 作为 OLTP 与 OLAP 各自领先的开源数据库，并让它们之间的集成尽可能无缝、尽可能原生。***

我们一直在整个栈上投入来实现这一点。在数据搬迁方面，我们有 [PeerDB](https://github.com/PeerDB-io/peerdb)，它驱动了面向 Postgres 的 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes/postgres)，提供个位数秒级复制的变更数据捕获（CDC）。它经过 1,000 多家运行多 TB 级 Postgres 部署的公司实战检验。它实现了 [parallel snapshotting](https://clickhouse.com/docs/integrations/clickpipes/postgres/parallel_initial_load)、自动 schema 演进、原生的 Postgres 与 ClickHouse 监控以及有韧性的复制等专用能力，让企业级 CDC 对客户来说几乎是「魔法」。

在查询方面，我们有 [`pg_clickhouse`](https://github.com/clickHouse/pg_clickhouse) 扩展，让应用可以直接从 Postgres 查询 ClickHouse，使 Postgres 成为事务型和分析型负载的统一入口，同时把分析查询透明地下推到 ClickHouse。

在可观测性方面，[`pg_stat_ch`](https://github.com/ClickHouse/pg_stat_ch) 把 Postgres 查询遥测流式写入 ClickHouse，从而补齐整个栈，实现低开销、长期的观测与性能分析。因为遥测数据存在 ClickHouse 而不是 Postgres 自己身上，你可以保留数月的执行统计并做高基数分析，而不影响 OLTP 性能。

我们还发布了 [**Postgres managed by ClickHouse**](https://clickhouse.com/cloud/postgres)：一个完全托管的 Postgres 服务，把 Postgres 与本地 NVMe 存储结合，实现[业界领先的 OLTP 性能](https://clickhouse.com/blog/postgresbench)，并通过 CDC 和 pg_clickhouse 与 ClickHouse 原生集成。高可用、PITR、只读副本、fork 和端到端加密都是内置的，为开发者提供一个[企业级](https://clickhouse.com/blog/enterprise-postgres-service-in-clickhouse-cloud)的统一数据栈。

还有许多其他举措在加深 Postgres 与 ClickHouse 的集成，同时继续让它们各自做自己最擅长的事。

下图的 Unified Data Stack 展示了 Postgres 负责 OLTP、ClickHouse 负责 OLAP、两者之间持续复制，以及通过 pg_clickhouse 扩展提供的统一查询层。

![Unified Data Stack：Postgres 负责 OLTP，ClickHouse 负责 OLAP，两者之间持续复制，并由 pg_clickhouse 提供统一查询层。](https://clickhouse.com/uploads/postgres_clickhouse_jul2026_image2_9947261abd.png)

{{< figure src="/images/posts/clickhouse/blog-0064-ai-best-of-breed-data-stack/01-fanout.svg" caption="三条连接线各有分工：ClickPipes / PeerDB 在写侧把 Postgres 的变更流复制进 ClickHouse，pg_clickhouse 在读侧让 Postgres 只做入口、把分析查询下推，pg_stat_ch 则单独把查询遥测引流到 ClickHouse，避免观测本身拖慢 OLTP。" >}}

#### 对比 best-of-breed 与统一存储架构 {#comparing_best_of_breed_and_unified_storage_architectures}

过去十年里，数据库行业多次尝试把 OLTP 与 OLAP 统一到单一数据库引擎中。更近一些，我们还看到围绕统一存储和数据湖构建的架构。

这些做法在技术上很有意思，但它们同时也把开发者绑在专有平台上，并且要求单一系统去为需求根本不同的负载做优化。OLTP 和 OLAP 的存在是有原因的：行存与列存各自为不同的访问模式和性能特征做过优化。

同样的道理，数据湖擅长的是数据仓库场景，它们并不是为实时、面向客户与 agent 的应用所需的低延迟、高并发而设计的。你可以在这些架构之上再叠一层运维能力，但它们仍然受制于「必须支持开放表格式和通用存储层」这一点。结果是它们不可避免地要付出取舍，很难追上 MergeTree 这类专为实时分析打造的存储引擎的性能。

这种区别也体现了我们在 ClickHouse 的策略：best-of-breed。我们专注于让 MergeTree 成为实时分析的最佳引擎，同时围绕数据仓库场景持续在开放表格式上创新。

> 💡 **译注**：这篇文章的核心论点是「不要合并，而要拼接」，而拼接的技术前提是 CDC 能把延迟压到秒级。传统 ETL 之所以不够用，不只是延迟高，更是因为它按批次对数据做快照，事务库上的中间状态（一笔订单先创建后取消）在两次同步之间会被压平，分析侧看到的永远是过期视图。CDC 读的是预写日志（WAL）这样的变更流，顺序和中间状态都保留下来，这正是「同一个请求里先写后查」能够成立的原因——也解释了为什么这条路线里最难的工程都在复制链路（schema 演进、并行快照、断点续传）而不是查询侧。

## AI 的未来是 best-of-breed 数据栈 {#the-future-of-ai-is-a-best-of-breed-data-stack}

AI 并没有让 OLTP 与 OLAP 的区分消失，反而让它比以往更重要。定义这个时代的应用，需要能可靠捕获每一次交互的事务数据库、能实时处理这些数据的分析数据库，以及两者之间无缝的集成。

我们相信未来不是某个试图同时优化根本不同负载的单一专有平台，而是一个开放、best-of-breed 的数据栈，构建在 Postgres 与 ClickHouse 之上——每个数据库做自己最擅长的事，同时作为一个整体协同工作。

这就是我们正在构建的愿景。从 PeerDB 与 ClickPipes 提供的企业级 CDC，到 `pg_clickhouse`、`pg_stat_ch` 和 **Postgres managed by ClickHouse**，每一笔投入都指向同一个目标：让 Postgres 与 ClickHouse 对开发者而言像一个统一、集成的栈。

---

## 试用 Postgres managed by ClickHouse

ClickHouse + Postgres 已经成为可规模化应用的统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 中可用，这个数据栈已经是一个第一天就该做的决定。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1224-try-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=1224)

---

## 总结

- **判断依据是负载形态，不是流行度**：写多、要求低延迟点查与强事务的放 Postgres；扫描大、要做聚合与高基数分析的放 ClickHouse。作者的立场很明确——行存与列存为不同访问模式优化，把两者塞进一个引擎，必然在某一侧妥协。
- **「实时」的门槛是秒级，这决定了同步方式**：按小时 / 按分钟的 ETL 无法支撑「同一请求内先写后查」，必须用 CDC。文中给出的具体指标是个位数秒级复制，且方案要在 1000+ 家、多 TB 级 Postgres 部署上验证过。
- **集成的三个面要对齐**：数据搬运（PeerDB / ClickPipes）、查询入口（`pg_clickhouse` 让 Postgres 成为统一接口并下推分析查询）、观测（`pg_stat_ch` 把 Postgres 遥测写进 ClickHouse，避免观测本身拖累 OLTP）。缺任何一面，开发者就得自己写胶水。
- **统一存储路线的代价是「通用」**：它必须同时支持开放表格式和通用存储层，因此很难追上为实时分析专门设计的 MergeTree。这不是功能缺失，而是抽象层次带来的结构性开销。
- **数据量增长的量级值得记住**：样本中六个月平均 +1,000%、新增 85 TB 以上。这个斜率意味着容量规划与「先选一个引擎、以后再拆」的思路都很难走通，数据层在项目早期就要按双引擎设计。