# TimescaleDB 到 ClickHouse 的复制：场景、特性，以及我们是怎么做出来的

> 原文标题：TimescaleDB to ClickHouse replication: Use cases, features, and how we built it
> 原文链接：https://clickhouse.com/blog/timescale-to-clickhouse-clickpipe-cdc
> 发布日期：2025-09-06
> 原文作者：The ClickPipes Team

---

## 核心要点

- ClickPipes 的 Postgres CDC 连接器（底层是 ClickHouse 收购的 PeerDB）现在支持从 **TimescaleDB** 持续复制到 ClickHouse Cloud，Hypertable 的压缩与非压缩两种形态都能覆盖。
- 三类典型场景：一次性在线迁移、分阶段增量迁移（先迁读、再迁写，两端延迟可低至数秒）、以及 TimescaleDB 与 ClickHouse 长期并存。
- 并行快照（parallel snapshotting）按 `ctid` 切分大表，能把 TB 级数据的初始装载从数天压到数小时；但压缩 Hypertable 不支持 `ctid`，此时自动回落到单线程 + Avro/Zstd 的微优化路径。
- Hypertable 不支持 `publish_via_partition_root`，所以 PeerDB 在处理变更时**显式做父表回查**；把 `_timescaledb_internal` 加进 publication，就能自动捕获未来新建的 chunk。
- 压缩表上跑 `ctid` 并行会报错 `ERROR: transparent decompression only supports tableoid system column`，PeerDB 已提交改动自动检测并绕开该列。

## 导读

TimescaleDB 是 Postgres 的时序扩展，很多团队在数据量和工作负载涨上去之后会撞到它的性能天花板，而调优又需要很深的 DBA 功底。这篇文章讲的是 ClickPipes 团队如何把已有的 Postgres CDC 能力扩展到 TimescaleDB：既要处理 Hypertable 的 chunk 分区模型给逻辑复制带来的麻烦，也要兼容它的压缩存储。读完你会知道三种迁移路径分别适合什么团队、并行初始装载在什么情况下会失效、以及为什么一段「加 schema 进 publication」的前置配置能换来后续完全免运维的复制。

---

ClickPipes 里的 [Postgres CDC 连接器](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)让用户能把 [Postgres](https://www.postgresql.org/) 的数据持续复制到 [ClickHouse Cloud](https://clickhouse.com/cloud)，用于极速的实时分析。这个连接器同时支持一次性迁移和持续复制，底层由 [PeerDB](https://github.com/PeerDB-io/peerdb) 驱动——这是一家开源 Postgres CDC 公司，已被 ClickHouse [收购](https://techcrunch.com/2024/07/30/real-time-database-startup-clickhouse-acquires-peerdb-to-expand-its-postgres-support/)。自从几个月前 GA 发布以来，我们看到大量客户要求把这套 CDC 能力扩展到 [TimescaleDB](https://github.com/timescale/timescaledb)——由 TigerData 维护的 Postgres 时序扩展。

## 使用场景

我们看到的用例既包括一次性迁移，也包括持续复制，大致可归为三类：

1. **从 TimescaleDB 到 ClickHouse 的在线数据迁移**：这类客户已经在 TimescaleDB 上跑分析。当数据量或工作负载（比如高级分析）增长后，TimescaleDB 在不做大量深度调优的情况下性能就跟不上了，而这些调优需要资深数据库/DBA 经验。他们更希望拿到一个开箱即用的方案，直接提供[显著更快的性能](https://benchmark.clickhouse.com/#system=+lik|saB&type=-&machine=-ca2|6t|gle|6ax|ae-|6ale|3al|gel&cluster_size=-&opensource=-&tuned=+n&metric=hot&queries=-)。这正是 ClickHouse 吸引他们的地方——它是一个专门为分析打造的数据库。为了迁移平滑，他们希望有一个从 TimescaleDB 到 ClickHouse Cloud 的一键在线迁移选项。

[![clickbench-cdc-blog-img.png](https://clickhouse.com/uploads/clickbench_timescale_ch_cdc_f00a9e26bc.png)](https://benchmark.clickhouse.com/#system=+lik|saB&type=-&machine=-ca2|6t|gle|6ax|ae-|6ale|3al|gel&cluster_size=-&opensource=-&tuned=+n&metric=hot&queries=-)

2. **从 TimescaleDB 到 ClickHouse 的迭代式迁移**：与上一个场景类似，客户想从 TimescaleDB 迁到 ClickHouse，但希望分步进行。由于应用本身很复杂，他们选择分阶段迁移——每次搬几个工作负载，先把读流量卸下来，再迁写入管道。Postgres CDC 连接器在这类场景里特别有用：它让 TimescaleDB 和 ClickHouse 保持同步，延迟低到几秒，同时把所有工作负载逐步迁到 ClickHouse。下面这条客户证言来自 Kindly，他们正属于这种迭代式迁移。

> “Postgres CDC 连接器让我们无需重新设计整条管道就能迁到 ClickHouse Cloud。它显著提升了仪表盘性能，也让数据探索更快，我们的分析因此变得更高效、更可扩展。” —— Kindly.ai 团队

3. **并存场景**——在这个场景里，客户同时用 TimescaleDB 和 ClickHouse 支撑实时应用。例如事务型或时序型负载跑在 TimescaleDB 上，而 ClickHouse 负责快速的、高级的分析。Postgres CDC 负责把运维数据从 TimescaleDB 可靠地复制到 ClickHouse，支撑极速的实时分析。

## 特性与演示

ClickPipes（以及 PeerDB）里的 Postgres CDC 连接器同时支持初始装载/回填（数据的初始快照）和持续同步/CDC，能从 TimescaleDB Hypertable 复制到 ClickHouse。这得益于 TimescaleDB 原生支持逻辑复制——这是它作为 Postgres 扩展的一个好处。连接器同时支持压缩与未压缩的 Hypertable。主要特性如下：

1. **极快的初始装载** – ClickPipes 的旗舰特性之一是[**并行快照**](https://clickhouse.com/docs/integrations/clickpipes/postgres/parallel_initial_load)，它用多线程迁移单张大表。这让 TB 级数据的搬运从数天缩短到几小时。它对 **TimescaleDB hypertable** 同样有效，但对压缩 Hypertable 不适用，因为后者不支持 `CTID` 列。这种情况下 ClickPipes 会回落到单线程执行——依靠游标、Avro + Zstd 的高效数据传输等一系列微优化，速度依然可观。
2. **同时支持未压缩与压缩 Hypertable** – ClickPipes 的 Postgres CDC 连接器对两种 TimescaleDB Hypertable 都能工作，确保无缝复制到 ClickHouse。
3. **支持 schema 变更** – 连接器还能自动复制来自 TimescaleDB 的 [schema 变更](https://clickhouse.com/docs/integrations/clickpipes/postgres/schema-changes)，包括增加和删除列。
4. **完整的告警与指标** – ClickPipes 提供丰富的指标，包括吞吐量、每张表的 insert/update/delete 数量、延迟，以及 Postgres 原生指标（例如复制槽大小随时间的变化、复制过程中的等待事件）。它还提供高级[告警](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-public-beta#user-facing-alerts)，可通过 Slack 或邮件通知复制槽增长、复制失败等问题。目标是让复制过程具备深度可见性，提供企业级的使用体验。

## 我们是怎么做的？

### 在逻辑复制中处理 hypertable 与 chunk

TimescaleDB 扩展引入了 **hypertable**——自动分区的表，专为时序数据的查询性能优化。和 Postgres 的分区表一样，hypertable 不直接存数据，而是存在被称为 **chunk** 的子表里。这个设计让逻辑复制变复杂了：变更必须在 chunk 层级追踪，而不是在父 hypertable 上。它还要求处理 TimescaleDB 在数据到来时自动创建新 chunk 的情况。

对标准的 [Postgres 分区表](https://blog.peerdb.io/real-time-change-data-capture-for-postgres-partitioned-tables)，逻辑复制依赖 [`publish_via_partition_root`](https://amitlan.com/writing/pg/partition-logical-replication/) 选项，它会把变更重写成看上去来自父表的样子。然而 hypertable 并不支持这个选项。因此 ClickPipes（通过 PeerDB）在处理变更时[显式执行父表回查](https://github.com/PeerDB-io/peerdb/blob/da537889fe9b9bbe84b85799385f3b576b5b34dd/flow/connectors/postgres/cdc.go#L1152)。只要 publication 包含所有子表，就能保证变更被正确路由到 ClickHouse 的目标表。

![timescalediagramfinal.png](https://clickhouse.com/uploads/timescalediagramfinal_cb752d0018.png)

{{< figure src="/images/posts/clickhouse/blog-0875-timescale-to-clickhouse-clickpipe-cdc/01-flow.svg" caption="TimescaleDB 的变更在 chunk 级产生，PeerDB 逐条回查父 hypertable，把它折算成目标 ClickHouse 表的一行。" >}}

要管理新建的 chunk，需要知道 TimescaleDB 把它们放在 `_timescaledb_internal` schema 下。把这个 schema 加进 Postgres publication，我们就能捕获未来所有 chunk。这需要一点前置配置，但一旦配好，用 ClickPipes 就得到**完全免运维的复制体验**。

> 💡 **译注**：为什么非要这个 publication 前置配置？Postgres 逻辑复制只能发布「已在 publication 里的表」所产生的变更，而 TimescaleDB 会随数据写入不断新建 chunk，schema 限定为 `_timescaledb_internal`。如果只把当前已有的 chunk 逐个列进 publication，那么每隔一段时间就会悄悄漏掉一个新 chunk 的写入——而且不会报错，只会表现为「数据少了一块」。把整个 schema 纳入 publication，等于把「未来要出现的表」也一并授权，这正是它换来免运维的原因。

### 支持压缩

TimescaleDB 在原生 Postgres 之外的另一项特性是 **hypertable 压缩**，可以通过透明压缩或更新的 Hypercore 行列混合引擎启用。这些配置带来类似 ClickHouse 这类列式与时序数据库的压缩收益。

但压缩存储也带来挑战。我们基于 `ctid` 分区的并行初始装载策略在这里不成立，会报这样的错：

`ERROR: transparent decompression only supports tableoid system column`

我们最近[提交了一项改进](https://github.com/search?q=repo%3APeerDB-io%2Fpeerdb+timescaledb&type=pullrequests)，用于检测这种情形并自动回落到不依赖 `ctid` 列的代码路径，确保即使面对压缩 Hypertable，复制依然可靠。

## 结论

要开始把 TimescaleDB 工作负载复制或迁移到 ClickHouse，可以参考下面的资料。

1. [在 TimescaleDB 上配置逻辑复制的步骤](https://clickhouse.com/docs/integrations/clickpipes/postgres/source/timescale)
2. [用 ClickPipes 把 TimescaleDB 复制到 ClickHouse Cloud](https://clickhouse.com/docs/integrations/clickpipes/postgres)
3. [用 PeerDB 把 TimescaleDB 复制到开源 ClickHouse](https://github.com/PeerDB-io/peerdb)

*\* 第三方 logo 与商标归各自所有者，此处仅用于标识目的，不暗示任何背书。*

---

## 总结

- **复制能力来自 PeerDB**：ClickPipes 的 Postgres CDC 连接器底座是 PeerDB，TimescaleDB 支持是在这套通用 Postgres CDC 之上叠加 hypertable/chunk 适配的结果。
- **chunk 是核心难点**：hypertable 不存数据、数据在 chunk 里，且不支持 `publish_via_partition_root`，所以必须做父表显式回查，并把 `_timescaledb_internal` 纳入 publication 才能覆盖未来新建的 chunk。
- **并行快照有边界**：按 `ctid` 切分的并行初始装载在压缩 Hypertable 上不可用，会直接报 `transparent decompression only supports tableoid system column`；自动检测 + 单线程回落是目前的答案。
- **迁移策略取决于应用复杂度**：能停机或结构简单的适合一次性迁移；应用复杂、不能一次切换的，选迭代式迁移，靠几秒级延迟让两端并存过渡。
- **前置配置一次，运维成本归零**：publication 里加 schema 这一步必须在迁移前做，漏了不会报错，只会静默丢数据。
