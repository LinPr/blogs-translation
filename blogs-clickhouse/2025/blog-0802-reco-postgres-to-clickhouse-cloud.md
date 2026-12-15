# SaaS 安全规模化：Reco 从 Postgres 迁移到 ClickHouse Cloud

> 原文标题：Scaling SaaS security: Reco's migration from Postgres to ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/reco-postgres-to-clickhouse-cloud
> 发布日期：2025-11-14
> 原文作者：ClickHouse

---

## 核心要点

- Reco 每周摄取 100–120 亿条原始 JSON 事件，每天处理 600 亿次行读取和 300 亿次行写入，还要对每个租户做 PB 级历史数据的持续扫描——Postgres 撑不住，ClickHouse 秒级返回。
- 早期方案是 Postgres + ClickHouse 双库并用、靠 CDC 同步，跑了两年后维护成本失控（schema 迁移、实时 enrich、VACUUM），最终决定收敛到单一数据库。
- ClickHouse 不是关系库、也不满足 ACID，但 Reco 用 ReplacingMergeTree / CollapsingMergeTree 做 upsert 与删除，用幂等 + 最终一致性替代事务，未遇到无法接受的取舍。
- 性能调优三板斧：compute-compute separation 把重分析负载挪到独立 warehouse、内存不足时落盘外部聚合/排序、v25.6 的 `parallel_distributed_insert_select = 2` 降低约三分之一资源需求。
- 通过 ClickHouse OSS 的 EmbeddedRocksDB 引擎，Reco 把 Spark 的状态存储换成了 ClickHouse，已稳定运行约两年。
- 迁移完成后，Reco 把 **90% 以上**的负载从 Postgres 移到 ClickHouse，成本下降、速度提升、客户规模指数级增长。

## 导读

这是一篇客户案例：一家做 SaaS 安全合规的公司在数据量涨到每周百亿级事件之后，发现 Postgres 已经无法支撑实时分析，于是把主负载迁到 ClickHouse Cloud。文章的重点不是「ClickHouse 比 Postgres 快」，而是迁移过程中那些原本被认为必须依赖 RDBMS 的能力——行级安全、upsert、删除、事务、物化视图——如何在 ClickHouse 上被逐一替代或重新设计，以及他们如何在成本与内存之间做取舍。文中给出的具体参数（`max_bytes_before_external_group_by`、`parallel_distributed_insert_select`、数据跳过索引选型）可以直接拿去参考。

---

想要保护现代企业，你不能只看云。你必须深入员工真正工作和生活的 SaaS 应用。

这就是 [Reco](https://www.reco.ai/) 背后的想法——一套 AI 驱动的 SaaS 安全方案，既能发现和保护核心应用，也能覆盖组织内部那批长尾的小众工具。「我们会更深入你的 SaaS 应用，」首席数据工程师 Nir Barak 说，「Microsoft 365、Salesforce、ServiceNow、Workday——基本上所有大型企业应用，还有 Cursor、Monday、Gong 这类小工具——我们都在近实时地监控、检测并响应潜在风险点。」

今天，Reco 支持 215 个以上的集成，可以发现超过 60,000 个应用。它的能力包括应用发现（核心应用、影子应用、已连接的 GenAI 应用与嵌入式 AI）、数据暴露监控、身份与访问治理、威胁检测与响应，以及 SaaS 姿态管理。

「我们把所有这些能力放在一个统一平台上，而今天这个平台主要依靠 ClickHouse 及其性能，」Nir 说。「我们的第一优先级是快、准确、能近实时响应——如果对一个 10 分钟前发生的事情要一周后才告警，那建这套安全系统就没有意义了。」

Nir 在[最近一期网络研讨会](https://www.youtube.com/watch?v=QvKj8-gtP1Q)上和我们一起梳理了 Reco 为什么（以及如何）从 Postgres 转向 [ClickHouse Cloud](https://clickhouse.com/cloud)——包括他们面对的规模挑战、迁移的技术细节，以及一路上的性能收益。

## 撞上 Postgres 的天花板

Reco 平台的运行规模是大多数传统数据库根本处理不了的。每周，它摄取 100 到 120 亿条原始 JSON 事件，对其做 enrich 后存下来供分析。除此之外，系统每天处理 600 亿次行读取和 300 亿次行写入，并针对每个租户在 PB 级历史数据上运行持续的后台扫描。

「Postgres 根本做不到——但 ClickHouse 几秒钟就做完了，」Nir 说。

和许多创业公司一样，Postgres 在早期很好地服务了他们。「它非常适合大海捞针式的查询，比如在特定表里找一个特定 ID，或者做选择性很强的聚合和事务性工作，」Nir 说。「但当你有 TB 级数据、数千亿行，还要在极短时间内做聚合和异常发现时，它就不合适了。这就是 ClickHouse 登场的地方。」

团队曾试图兼顾两个世界：同时运行 Postgres 和 ClickHouse，通过 Change Data Capture 保持同步。「这个方案顺利跑了两年，」Nir 说，「但后来我们开始感受到维护两套独立数据库的痛苦。」schema 迁移、实时 enrich、日常的更新与删除全都变成了障碍，Postgres 里长时间运行的 VACUUM 任务更是雪上加霜。

「这类问题在单一数据源（single source of truth）的数据库里根本不会发生，」Nir 说。团队认定，是时候离开 Postgres、统一到 ClickHouse 上了。

## 把 ClickHouse 当关系库用

当然，把所有东西搬到 ClickHouse 上并不只是换个数据库那么简单。Reco 必须确保它能覆盖人们对 RDBMS 的那些期待——行级安全、upsert、删除、事务、物化视图。

「ClickHouse 不是关系数据库，也不符合 ACID，」Nir 说。「但正如我们发现的，这些并不一定是必须的。我到现在还没遇到真正的拦路虎。」

有些能力比预期更容易平移。比如[行级安全](https://clickhouse.com/docs/knowledgebase/row-column-policy)和[基于角色的访问控制](https://clickhouse.com/docs/operations/access-rights)，结果比 Postgres 里还要灵活。至于 upsert 和删除，Reco 采用了 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 和 [CollapsingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/collapsingmergetree) 这类引擎。他们还微调了设置，以处理迟到的数据——这类数据有时会让更旧的行「赢」下来。

至于事务，Reco 依靠幂等和最终一致性，而不是严格的 ACID 保证。「除非你在银行业或者有监管要求，否则你真的不需要事务，」Nir 说。「数据不是立刻提交也没关系。在我们这个规模上，最终一致性就够了。」

ClickHouse 的[物化视图](https://clickhouse.com/docs/materialized-views)很快成了基石。Postgres 只提供全量刷新，而 ClickHouse 同时支持增量物化视图和[可刷新物化视图](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。Nir 和团队还更进一步，用 [REPLACE PARTITION](https://clickhouse.com/docs/sql-reference/statements/alter/partition#replace-partition) 实现了一套租户级的原子刷新模式，把更新替换进去而无需重算全部数据。

连 join 的表现都好过预期。把[字典（dictionaries）](https://clickhouse.com/docs/sql-reference/dictionaries)放在内存里、配合[排序键](https://clickhouse.com/docs/integrations/clickpipes/postgres/ordering_keys)和[谓词下推（predicate pushdown）](https://clickhouse.com/docs/operations/settings/settings)，join 跑得很好。「我不太明白 join 为什么名声这么差，」Nir 说。「只要你会用，它们真的很快。」

最终，那些看起来像取舍的东西变成了机会。ClickHouse 给了 Reco 它需要的关系型功能，同时提供了 Postgres 给不了的规模。

> 💡 **译注**：把 Postgres 换成 ClickHouse 最容易踩的坑，是把「关系型功能」当成「关系型语义」。ClickHouse 的 ReplacingMergeTree 只是「最终会去重」，在后台 merge 发生之前同 key 的多行依然共存，所以查询要么加 `FINAL`，要么用 `argMax` / `GROUP BY` 自己收敛；删除也同理，是写一个墓碑行而不是立即抹掉数据。Reco 之所以能接受，是因为它做的是安全分析——读的是「最终一致」的结论，而不是账本。如果换成计费或库存，同样的迁移就会出问题。

## 优化性能与成本

在 Reco 的规模上——每天数十亿事件和查询——哪怕最小的配置选择，都可能是「平稳运行」与「OOM 报错」之间的差别。Nir 分享了几项团队用于性能调优和成本优化的技巧。

其中最重要的一项，是 [ClickHouse Cloud](https://clickhouse.com/cloud) 里的 [compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)（计算与计算分离），它让分析型负载跑在独立的集群上。「我们把所有非实时的重分析工作——物化视图刷新、非常大的更新——都卸载到一个独立的 warehouse 上，」Nir 说。「那些数据会自动同步回面向客户的节点。这解决了我们的 OOM 问题，也降低了成本。」

他们还通过把大操作落盘来压缩内存占用，用的是 *max_bytes_before_external_group_by* 和 *max_bytes_before_external_sort* 这类设置。这在不妨碍实时查询的前提下避免了内存瓶颈。而 [ClickHouse v25.6](https://clickhouse.com/blog/clickhouse-release-25-06) 引入的较新特性 *parallel_distributed_insert_select = 2*，把聚合和 join 在多个节点间分片执行。「这让我们的资源需求下降了三分之一，」Nir 说。

最后，他们借助 ClickHouse 的[数据跳过索引（data-skipping indexes）](https://clickhouse.com/docs/optimize/skipping-indexes)来加速查询，而不必承担传统索引的开销。MinMax 索引处理时序数据，set 索引负责低基数（low-cardinality）列，Bloom filter 用于高基数场景。「索引真的很酷，」Nir 说，「而且准得惊人。」

## ClickHouse 作为「额外」的状态存储

Reco 还以一种不那么显眼的方式使用 ClickHouse：作为流式负载的状态存储。

最初，团队把状态放在 Spark 里。但正如 Nir 解释的：「很快我们就内存耗尽了，加上 S3 同步和 checksum 的问题，整件事变成一团乱麻。我们要一直清理损坏的数据。」他们尝试转到 Redis，但他补充说，「从成本上讲这是不可持续的。」

转折点出现在 Nir 发现 [ClickHouse OSS](https://clickhouse.com/docs/getting-started/quick-start/oss) 里包含一个叫 [EmbeddedRocksDB](https://clickhouse.com/docs/engines/table-engines/integrations/embedded-rocksdb) 的引擎。这意味着他们可以把 RocksDB 高性能的键值存储和 ClickHouse 熟悉的 SQL 接口配在一起，并且全部跑在 Kubernetes 里。

在新的流水线中，原始响应经 Kafka 流入 Spark，在那里被转换成模型。碎片化的模型会回流到 Kafka，直到完整为止；同时一个 aggregator 把合并后的模型写入 ClickHouse。之后由 Kafka 把加工好的、enrich 过的模型发布回流水线。

![User Story Reco Issue 1198.png](https://clickhouse.com/uploads/User_Story_Reco_Issue_1198_1c795b5365.png)

Reco 的流式流水线，ClickHouse 在其中充当 Kafka 与 Spark 之间的状态存储。

「这套架构我们跑了大约两年，承载着数十亿的状态和事件，以及各种东西，」Nir 说。「直到这周我都没再想过它。它就是能用。」

## 速度、规模与成本节省

对 Nir 和 Reco 团队来说，迁到 ClickHouse Cloud 带来了根本性的改变。起初只是为了绕开 Postgres 的限制，如今它成了他们安全平台的脊柱，从实时看板到大规模流式负载都由它支撑。

Nir 总结道：「我们把 90% 以上的负载从 Postgres 移到了 ClickHouse，几乎没有任何缺点——只有好处。成本降了，速度升了，我们能服务的客户规模也指数级增长了。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-9-get-started-today-sign-up&utm_blogctaid=9)

---

## 总结

- **先撞墙再迁移，比一开始就选型更常见**。Reco 并不是一开始就排斥 Postgres，而是双库并用跑满两年、维护成本（CDC 同步、schema 迁移、VACUUM）超过收益之后才动手。这也是多数团队的真实路径，值得据此提前规划退出方案。
- **ClickHouse 能替代的「关系型功能」有边界**：行级安全、RBAC、物化视图、upsert、删除都能做，但都是最终一致语义。适合分析类读路径，不适合账本类强一致场景。
- **成本优化的性价比排序**：先做 compute-compute separation 隔离重负载（同时解决 OOM），再调 `max_bytes_before_external_*` 控制内存，最后才考虑 `parallel_distributed_insert_select` 这类并行度开关——后者在 v25.6 上能再砍掉约三分之一资源。
- **跳过索引比传统索引更适合分析**：MinMax 对时序、set 对低基数、Bloom filter 对高基数，按列的数据分布选型，几乎零维护开销。
- **EmbeddedRocksDB 是个被低估的能力**：需要低频写入、高频点查的流式状态时，它能把「再引入一个 Redis/KV 系统」这件事省掉，代价只是多用一个 ClickHouse 引擎。
- 一句话：Reco 的收益不是「换了个更快的库」，而是把原来必须跨两套系统维护的一致性负担，压缩成了一处可接受的最终一致性。
