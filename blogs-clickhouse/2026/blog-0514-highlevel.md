# HighLevel 如何在 ClickHouse Cloud 上重建兼顾速度、规模与简洁的数据平台

> 原文标题：How HighLevel rebuilt its data platform for speed, scale, and simplicity on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/highlevel
> 发布日期：2026-01-12
> 原文作者：ClickHouse

---

## 核心要点

- 线索活动（lead activity）表从 MySQL 的 **11 TB** 压到 **1.3 TB**（**-88%**），P99 延迟从 6 秒以上降到 **200 毫秒以内**，5xx 超时基本消失。
- 工作流日志从 Elasticsearch 的 **60 TB** 压到 **6.27 TB**（**-88%**），原先需要 12 个、最多 25 个节点，现在 **3 个副本**就扛住每天约 1 TB（6 亿行）的新增数据。
- 通知场景把不可变原始数据、可变的已读/删除状态、按位置与联系人维度的删除拆成三张表（MergeTree + ReplacingMergeTree + 物化视图），存储从 1.6 TB × 2 降到 **644 GB**（**-60%**），P95 从峰值 4–8 秒降到 **500 毫秒以内**，也省掉了原来 **每月 21,000 美元**的基础设施账单。
- 账单与营收仪表盘从"写文档库 + 每日 cron 回灌"改成 GCS → ClickHouse → SummingMergeTree 物化视图的实时链路，每天 **7,000 万条批量记录 + 4,000 万条实时记录**，P95 落在 **50–100 毫秒**，取代了原先整整一天的延迟。
- 两个关键优化：用 `argMax` 替代 `FINAL` 做"取最新状态"，避免昂贵 merge；分区周期从周/双周（段太多）与季度（太大）改为**两个月**，正好匹配用户常看的三个月历史。
- 团队沉淀的四条原则：尽量避开 update 密集模式、每张表 schema 至少迭代 **2–3 轮**、坚持批量写入、把客户端可观测性当产品的一部分。

## 导读

这是一篇客户案例：HighLevel 用一套 MySQL、Elasticsearch、Firestore 加文档数据库的组合支撑 9 万家代理商、300 万家小企业，每天 40 亿次 API 请求、25 亿条消息事件、250 TB 数据。随着规模上涨，五个存储分别在读延迟、分片重平衡、索引膨胀上撞到墙，其中文档数据库仅索引就比数据本身还大。文章按四个高频用例复盘他们如何在 ClickHouse Cloud 上重做数据建模，并给出了压缩比、P99 延迟、副本数量和成本的对照数字。对正在评估"把运维与分析收敛到一套系统"的团队，这篇提供了迁移决策与表设计的完整参照。

---

## 摘要

HighLevel 的营销平台用 ClickHouse Cloud 支撑大规模的实时线索活动、工作流日志、通知和营收仪表盘。他们把关键负载从 MySQL、Elasticsearch、Firestore 和一款文档数据库上迁走，把运维与分析统一到同一个低延迟平台上。他们实现了 88% 的存储下降、200 毫秒以内的查询（MySQL 时代约 6 秒），并且只用几个副本就能处理每天数十亿条事件。

[HighLevel](https://www.gohighlevel.com/) 是一体化营销与销售平台，为客户提供捕获、培育和成交线索所需的全部能力。今天，它是 9 万多家代理商的"操作系统"，服务 300 万家小企业，每天处理约 40 亿次 API 请求和 25 亿条消息事件。在背后，它管理着 250 TB 数据，支撑 250 多个后端服务，服务超过一百万个主机名。

在这种规模下，任何一点小的低效都会变成真正的问题——有一段时间，HighLevel 遇到的正是这种情况。随着用量飙升，系统的不同部分在不同时间点先后撞到上限。查询变慢。日志堆积。曾经看起来可控的负载，开始暴露出水面之下的架构张力。很明显，支撑平台的那套老旧数据库组合——MySQL、Elasticsearch、Firestore 和一款文档数据库——已经带不了他们走更远。

在[2025 年 10 月班加罗尔的 Open House 路演](https://clickhouse.com/videos/open-house-bangalore-highlevel)上，HighLevel 工程副总裁 Kiran Raparti 和资深工程师 Pragnesh Bhavsar 完整讲述了他们为什么决定把运维与分析统一到 [ClickHouse Cloud](https://clickhouse.com/cloud)，以及这次转变对他们几个最高频的用例意味着什么。

<iframe width="768" height="432" src="https://www.youtube.com/embed/AzWK-2e5luk?si=v9uSUwwdiWvgi8Dq" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 把他们带到 ClickHouse 的那些痛点

迁移到 ClickHouse 之前，HighLevel 跑着五套不同的数据存储。随着用量飙升，其中三套——MySQL、Elasticsearch 和文档数据库——开始以可预测但越来越难收拾的方式失效。

就 MySQL 而言，Kiran 回忆说："它慢到了那种程度——已经在爬行，任何查询都不响应了。"本该瞬间返回的读操作往往要花上几秒，尤其是在高峰时刻每秒 65,000 次插入的重压之下。

Elasticsearch 带来的是另一种挑战。它的分片布局必须不停重平衡才能勉强维持。"我们最后一遍遍地重新分片，几乎要放弃了，"Kiran 说。

而文档数据库则受困于严重的索引膨胀。随着负载增长，需要的索引数量也在增长——直到如 Kiran 所说，"索引大小超过了真实数据大小"。

团队清楚他们需要一块不同的地基。Kiran 说，他们想要的是一套能同时提供"高吞吐、低延迟、低运维开销"的数据库。同样重要的是，它得让归档更简单，并且有一款对日志友好的时序引擎。

成本虽然不是决定因素，但在他们最终采用 [ClickHouse Cloud](https://clickhouse.com/cloud) 之后，成了一个意外收获。"我们一开始没看成本，因为想先把客户服务好，再谈优化，"Kiran 说，"但成本成了一个副产品。"

## 用例 1：线索活动

Kiran 和 Pragnesh 详细讲的第一个用例是线索活动——流经 HighLevel 平台的每一次点击、表单提交、问卷回答、通话和转化事件。

多年来，这些数据全都住在一张 MySQL 表里，静悄悄地长到了 11 TB。每天新增 3,000 万行，读流量爬到每秒 150 次查询，性能开始吃紧。"当一个联系人或线索拥有太多活动记录时，就会产生延迟问题，"Pragnesh 解释说，"读一次可能要 50 或 60 秒，有时甚至直接超时。"

连例行的 schema 变更都很痛苦。新增一种活动类型意味着加一列，而在这种体量的表上加一列，本身就是一次运维事件。"更别提建索引了，"Pragnesh 说。随着数据集增长，维护要求越来越高，性能却持续恶化。

迁到 ClickHouse Cloud 之后，变化几乎是立刻发生的。同样 11 TB 的表压缩到 1.3 TB——"足足降了 88%，"Pragnesh 说——同时团队获得了[存储计算分离](https://clickhouse.com/docs/guides/separation-storage-compute)带来的弹性。"我们再也不用担心扩算力了，"他说，"流量涨上来，加副本就行。"

从性能上看，MySQL 时代一度超过 6 秒的 P99 延迟降到 200 毫秒以内，曾经折磨系统的 5xx 超时基本消失了。"这对我们来说是个很了不起的成绩，"Pragnesh 说。

### 用例 2：工作流日志

接下来是工作流日志，它记录客户营销活动中每一个自动化步骤。在 HighLevel 的体量下，这些日志增长极快——每天大约新增 1 TB 数据（约 6 亿行），并且每年翻一倍。团队最初把这份数据放在文档数据库里，但正如 Pragnesh 所说，"六个月后我们就意识到那完全行不通"。

他们把这部分负载迁到了 Elasticsearch，但新问题随之出现。存储膨胀到接近 60 TB。写入吞吐压力很大，扩容需要不停加节点——不是为了 CPU 或内存，而仅仅是为了突破 EBS 卷的容量上限。"假设今天我们跑着 12 个节点，"Pragnesh 说，"下个月我得再加两个节点才能把 EBS 容量提上去，而 CPU 使用率仍然低于 10%。"

用上 ClickHouse Cloud 之后，那 60 TB 的数据集缩到 6.27 TB——下降 88%。而且不再需要跑十几个（有时多达 25 个）Elasticsearch 节点，HighLevel 现在只用三个 ClickHouse 副本就承载了整个负载。存储与计算分离之后，扩容变得可预测、高效且省钱。

## 用例 3：通知

通知被证明是最棘手的迁移之一——不是因为核心数据频繁变化，而是因为它*几乎*不变。正如 Pragnesh 解释的，通知对象本身是不可变的，但它周围的*状态*不是。"当用户点击一条通知时，我们需要记录它是否已读，"他说，"而当某个客户被停用时，我们要删掉该用户的所有通知。"这种组合——写一次的事件加上可变的已读/删除元数据——给他们旧有的系统带来了挑战。

起初，这部分负载分散在 Firestore 和文档数据库上。Firestore 存原始通知，但支撑不了团队需要的聚合查询。于是他们把最近三个月的通知推入文档数据库。可随着用量增长，它撞上了纵向扩展的天花板：索引越多，磁盘 IOPS 越高，基础设施成本爬到每月 21,000 美元，而且即使一路扩到 48 vCPU 的 M140 实例，延迟依然飙升。"我们只是在给数据库做纵向扩容，"Pragnesh 说，"为了永久解决这些问题，我们开始探索 ClickHouse。"

设计出正确的表结构，是让通知在 ClickHouse 上跑起来的关键。团队把负载拆到三张表：一张 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表存不可变的原始通知，一张 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 表存已读/删除状态，第三张表通过[物化视图](https://clickhouse.com/docs/materialized-views)填充，用于按位置和联系人维度的删除。这样数据模型就和真实的查询模式对上了：时间线拉取、未读数统计，以及高效的多步 join。

接下来他们专注于性能优化。早期他们靠 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 解析已读/删除状态——但正如 Pragnesh 所说，"它制造了太多 merge 工作，反而拖垮了性能。"改用 [argMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax) 之后，他们拿到了同样的"取最新状态"语义，却不触发昂贵的 merge。他们还在高选择性的字段上加了 [Bloom filter](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier)，并重新设计了[分区](https://clickhouse.com/docs/partitions)策略——因为按周或双周分区会产生太多分段，按季度分区又太大。两个月的分区给了他们最好的平衡：用户通常只看三个月历史，因此只需扫描必要的那部分。

> 💡 **译注**：这里的关键是"状态更新"在 ClickHouse 里到底怎么落地。`FINAL` 的语义是"查询时就把重复主键合并掉"，代价是每次读都要触发 merge 逻辑，写得多、读得也多的状态表会被它拖垮；`argMax(state, ts)` 则把"取最新版本"变成一个普通聚合，读时不算账、后台异步合并照常进行，所以延迟更稳。Bloom filter 那一项同理——它让 `WHERE notification_id = ...` 这类点查能跳过大量 granule，而不必依赖主键前缀。

迁移到 ClickHouse 并做了上述优化之后，存储从 Firestore 与文档数据库各自约 1.6 TB（合计约 3.2 TB）降到 ClickHouse 里的 644 GB，降幅 60%。曾经在高峰时段要 4–8 秒的 P95 查询，现在 500 毫秒以内返回。而且不必再把文档数据库推到 48 vCPU 的 M140 实例——整个负载以水平方式跑在五个 ClickHouse 副本上。

## 用例 4：用量汇总、实时通知与营收仪表盘

最后一个用例聚焦在 HighLevel 代理商账单仪表盘背后的数据。在旧架构里，一切都流经文档数据库：事务记录先写进去，然后由每日 cron 任务把同样的记录重新插入新的集合，以支撑下游查询。结果可预测但很痛苦：整整一天的延迟、持续的重处理，以及一个本来就不是为分析负载建造的数据库。更糟的是，每新增一个用于报表的索引，写入都变得更贵，进一步压榨系统。

用 ClickHouse 之后，团队把整条链路换成了一条更干净、实时的管线。在新架构里，事件流入 Google Cloud Storage，被摄入 ClickHouse，再喂给驱动各张仪表盘的物化视图。

现在，每天有超过 7,000 万条批量记录和 4,000 万条实时记录通过这条管线，用的是 Pragnesh 所说的"加了猛料的物化视图"——以 [SummingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/summingmergetree) 做快速汇总。P95 延迟落在 50 到 100 毫秒之间——相比旧架构整整一天的延迟，这是巨大的改进。

## 客户端可观测性：覆盖所有用例

有这么多微服务查询同样的 ClickHouse 集群，HighLevel 需要清楚地看到*谁*在*做什么*——哪个服务发起了哪条查询、频率如何、延迟多少。"我们不知道是哪个实例、哪个微服务在调它，他们发了多少次 API 调用或数据库调用，也不知道用了哪些方法，"Pragnesh 说。没有这种可见性，排障基本靠猜。

团队把一层轻量的客户端可观测性直接做进了他们的 Node.js ClickHouse 客户端。他们用代理包住了核心数据库操作——`query`、`insert`、`exec` 和 `command`——为每次调用发出结构化元数据。这些事件流入 Grafana，工程师可以按微服务、表或操作拆分延迟直方图、错误计数和查询量。

结果是覆盖所有 ClickHouse 负载的端到端可见性。正如 Pragnesh 所说："它能显示应用在做什么、碰的是哪张表，以及每条查询表现如何。"

## 经验教训与下一步

走完四次差异巨大的迁移之后，Kiran 和 Pragnesh 总结出几条原则，如今指导着 HighLevel 每一个新的 ClickHouse 项目。

第一条很简单：尽可能避开以 update 为主的模式。除了通知这种状态必须变化的场景，几乎所有数据都建模为不可变，这正好发挥 ClickHouse 的长处。第二条是把 schema 做对的重要性。"每张表在进生产之前都要过两到三轮迭代，"Pragnesh 说。[主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)、[ORDER BY 子句](https://clickhouse.com/docs/sql-reference/statements/select/order-by)和[分区](https://clickhouse.com/docs/partitions)都是照着真实查询模式来优化的。

他们还强调了[批量插入](https://clickhouse.com/docs/optimize/bulk-inserts)的价值——它让 merge 保持高效、让大规模摄入保持顺畅。最后，可观测性——覆盖客户端、集群和查询——现在被当作产品的一部分，而不是事后补丁。

把这些经验合在一起看，反映的是一次更大的转变。曾经像是在半打系统之间无休止"救火"的日子，变成了一个统一、可预测、高性能的数据平台——它终于能和 HighLevel 的增长同速前进。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-35-get-started-today-sign-up&utm_blogctaid=35)

---

## 总结

- **五套存储收敛成一套**：MySQL（线索活动）、Elasticsearch（工作流日志）、Firestore + 文档数据库（通知）三组负载先后迁入 ClickHouse Cloud，压缩比稳定在 60%–88%，副本数从十几个降到 3–5 个。
- **两类延迟目标都达成**：点查型负载（线索活动）P99 从 6 秒以上降到 200 ms 内，聚合型负载（通知、仪表盘）P95 从 4–8 秒降到 50–500 ms。
- **表设计比调参更重要**：通知场景靠"不可变原始表 + ReplacingMergeTree 状态表 + 物化视图"的三表拆分，把写一次、改状态的混合负载变成两件各自擅长的事；没有这个拆分，任何参数调优都救不回来。
- **两个容易踩的坑**：`FINAL` 在高写入表上会因 merge 压力拖慢查询，应优先考虑 `argMax`；分区粒度要匹配真实查询范围（这里是三个月历史 → 两个月分区），按周太碎、按季度太大。
- **适用边界**：这套方案的收益建立在"事件基本不可变 + 写入按批 + 查询总是带 symbol/时间一类的过滤条件"之上；如果业务本质是随机点更新，收益会显著缩水。
- 一句话：HighLevel 的迁移不是换数据库，而是把"运维与分析各用一套系统"改为"同一套系统用不同表结构承载"，成本下降是随之而来的副产品。
