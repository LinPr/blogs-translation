# 推出 WalShadow：从物理 WAL 做亚秒级 Postgres 复制到 ClickHouse

> 原文标题：Introducing WalShadow: Sub-second Postgres replication to ClickHouse from physical WAL
> 原文链接：https://clickhouse.com/blog/introducing-walshadow
> 发布日期：2026-09-10

---

## 核心要点

- WalShadow 是开源的 Postgres→ClickHouse 复制引擎，**直接消费物理 WAL**，不走逻辑复制、不需要 logical replication slot、不用 Kafka、不做 JSON 序列化。
- 基准中 Postgres 提交到 ClickHouse 可见的延迟约 **200 ms**（原生物理备库约 50 ms，PeerDB 约 10 秒，约 50 倍差距）。
- 持续吞吐 **289,000 行/秒**，几乎追平源库自身的 **290,000 行/秒**；PeerDB 约 **120,000 行/秒**，约为源速率的 40%。
- 消费物理 WAL 意味着源库的负载特征接近物理备库，显著降低对源 Postgres 的资源占用和运维开销。
- 支持完整复制生命周期：初始加载、持续复制、schema 演进（`ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN`、`CREATE TABLE`）、重启恢复、源端计划内切换。
- 并行解码会带来乱序，WalShadow 给每行附上源端 WAL 位置 `_lsn` 让 ClickHouse 收敛到最新版本；schema 变更、truncate 这类强顺序操作以 barrier 等待之前的数据全部落盘。

## 导读

ClickHouse 和 Postgres 分别擅长 OLAP 和 OLTP，两者之间的复制管道一直是工程上的痛处：过去走逻辑复制，延迟稳定在秒级、吞吐受管道上限约束，还要维护 replication slot、承担源库解码开销。WalShadow 换了个思路——既然 Postgres 物理备库读的就是 WAL，那 ClickHouse 也能读同一条流，自己做解码。这篇文章公布了架构（四级流水线）、与 PeerDB 的基准对比数字，以及在 ClickHouse Managed Postgres 上的私有预览。读完你能判断物理 WAL 路线为什么能同时拿到低延迟和高吞吐，以及它对托管 Postgres 服务的依赖意味着什么。

---

今天我们宣布 [WalShadow](https://github.com/ClickHouse/walshadow)——一个直接从物理 WAL 把 Postgres 数据复制到 ClickHouse 的开源引擎。

在我们的基准测试中，Postgres 里提交的事务大约 200 ms 后就在 ClickHouse 里可见，同时 WalShadow 持续跑到 289K 行/秒，实际上追平了源 Postgres 实例的处理速度。

与传统基于 CDC 的系统不同，WalShadow 不使用 Postgres 的逻辑复制。它消费的是 Postgres 副本所使用的同一条物理 WAL 流，在源数据库之外解码，并把 ClickHouse 原生 block 直接写入 ClickHouse。最终得到的复制架构，在延迟和吞吐上接近 Postgres 物理备库，同时让数据在 ClickHouse 中立即可用于分析。

WalShadow 支持完整的复制生命周期，包括初始加载、持续复制、schema 演进、重启恢复以及源端的计划内切换。

通过直接消费物理 WAL，WalShadow 不再需要逻辑复制槽（replication slot），消除了与逻辑复制相关的大量运维开销，并显著降低源 Postgres 实例的资源消耗。它还支持复杂 schema 变更，例如 `ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN` 和 `CREATE TABLE`。

WalShadow 完全开源，今天就可以在 [GitHub](https://github.com/ClickHouse/walshadow) 上获取。

## 把 WalShadow 带到 ClickHouse Managed Postgres {#bringing_walshadow_to_clickhouse_managed_postgres}

为了获得全托管的体验，我们同时为 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres/walshadow) 推出了 WalShadow 私有预览。

[在 YouTube 上观看配套视频](https://www.youtube.com/watch?v=RK0yBeK2OPw)

物理 WAL 是 WalShadow 架构的关键，但大多数托管 Postgres 服务并不向客户暴露它，这使得 WalShadow 在这类服务上无法使用。ClickHouse Managed Postgres 同时管理这套栈的两端，这让我们可以把 WalShadow 直接集成进 Postgres 复制层，提供一条从 Postgres WAL 到 ClickHouse 的原生通路。

[报名 ClickHouse Managed Postgres 上 WalShadow 的私有预览。](http://clickhouse.com/cloud/postgres/walshadow)

## 架构：从物理 WAL 到 ClickHouse 原生 block {#architecture_from_physical_wal_to_clickhousenative_blocks}

![WalShadow Schema Decoder Clickhouse.png](https://clickhouse.com/uploads/Wal_Shadow_Schema_Decoder_Clickhouse_70652d1a69.png)

> WalShadow 为 Postgres 到 ClickHouse 的复制开辟了一条新路径，实质上把 ClickHouse 变成了一个分析型的物理备库。

WalShadow 消费的正是 Postgres 为物理复制和崩溃恢复所生成的那条 WAL 流。它不要求源数据库把变更解码成逻辑事件，而是在源之外分四个阶段处理 WAL：

1. **跟踪实时 schema。** WalShadow 过滤出 catalog 的 WAL 记录，回放进一个只有 schema 的影子 Postgres 实例。随着源端 schema 演进，这个实例持续维护一份最新的表、列和 Postgres 类型目录。
2. **并行解码数据变更。** 堆（heap）记录被分发到一个 Rust 解码器池，完全不经过影子 Postgres 实例。
3. **构造 ClickHouse 原生 block。** 一个 batcher 按表把解码后的行攒成完整的 ClickHouse 原生 block，全程保持数据保真，不做中间格式转换。
4. **并行插入。** 一个独立的 inserter 池把多个 block 并发写入 ClickHouse，使解码和插入可以各自独立伸缩。

这就形成了一条从 Postgres 到 ClickHouse 的直通路：没有逻辑解码输出插件，没有 Kafka，也没有 JSON 序列化或单独的正规化步骤。

由于 WalShadow 并行处理 block，它们到达 ClickHouse 的顺序可能是乱的。WalShadow 通过给每一行附上源端 WAL 位置（`_lsn`）来保证正确性，让 ClickHouse 为每个 key 保留最新版本。需要严格顺序的操作——例如 schema 变更和 truncate——会引入 barrier，等前面所有数据都持久化之后才被应用。

> **源端只需要发送物理 WAL，因此负载特征与物理备库类似，同时变更能在一秒内抵达 ClickHouse。**

关于架构的详细说明见[架构文档](https://github.com/ClickHouse/walshadow/tree/main/architecture)。想了解影响性能和功能的各项调优设置，见[配置指南](https://github.com/ClickHouse/walshadow/blob/main/docs/configuration.md)。

{{< figure src="/images/posts/clickhouse/blog-0587-introducing-walshadow/01-flow.svg" caption="WalShadow 的四级流水线：catalog 记录走影子 schema 库维护表结构，堆记录走独立的 Rust 解码器池，再攒成 ClickHouse 原生 block 并发写入，两条路只在产出 block 时汇合。" >}}

> 💡 **译注**：为什么分成「schema 路」和「数据路」两条？因为解码 heap 记录必须知道当时的表结构（哪一列是什么类型、字段顺序、有没有被 ALTER 过），而 schema 变更信息只存在于 catalog 记录里。把 catalog 记录回放进一个空库拿到 schema 快照，就可以让解码器池完全无状态地并行跑——这正是吞吐能追平源库的前提；如果所有解码都要串行走一遍数据库，物理 WAL 的低开销优势就没了。

## 性能基准 {#performance_benchmarks}

我们把 WalShadow 与 [PeerDB](https://github.com/PeerDB-io/peerdb) 做了对比，后者是我们最先进的 Postgres→ClickHouse CDC 工具，基于逻辑复制，也是 ClickPipes 的动力来源。

对我来说，这个对比心情复杂。PeerDB 是我们创造的、服务着数千客户的产品，我们为此自豪。WalShadow 从物理 WAL 直接重想复制这件事，把这段旅程继续推向前，让我们离统一的 Postgres + ClickHouse 技术栈更近一步。

基准复制的是一张表的持续变更流，Postgres、ClickHouse 和每个复制工具都部署在同一区域内。我们使用了规格不大的 `c8i.2xlarge` 实例，每个 8 vCPU。性能会随负载变化，但这些结果能提供一个大致的参考。

### 提交到可见约 200 ms

![](https://clickhouse.com/uploads/walshadow_sep2026_image3_b60715f13f.png)

提交到可见延迟（commit-to-visible latency）衡量的是事务在 Postgres 中提交，到它的行在 ClickHouse 中可见之间的时间。原生 Postgres 物理备库给出的实用基线约为 50 ms。WalShadow 达到约 200 ms，而 PeerDB 约为 10 秒——在这个基准里延迟低约 50 倍。

### 持续吞吐 289,000 行/秒

![](https://clickhouse.com/uploads/walshadow_sep2026_image1_fbe85a67f2.png)

源 Postgres 实例持续承担约 290,000 行/秒的插入，这构成了复制管道能处理的上限速率。WalShadow 复制的速率是 289,000 行/秒，实际上与源持平，没有成为瓶颈。PeerDB 持续约 120,000 行/秒，约为源速率的 40%。

这些结果表明，低延迟不必以吞吐为代价：WalShadow 在保持数据实时性的同时，运行速度几乎等于源端全速。

## 结论与愿景 {#conclusion_and_vision}

在 ClickHouse，我们已经采取了几项重大举措来拉近 Postgres 与 ClickHouse 的距离：收购 [PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)、在 ClickPipes 中推出 [Postgres CDC](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-ga)、以及推出 [ClickHouse Managed Postgres](https://clickhouse.com/blog/postgres-managed-by-clickhouse)——一个基于本地 NVMe 存储构建的企业级 Postgres 服务，为快速 OLTP 而生，并与 ClickHouse 原生集成以支持快速 OLAP。

这些努力共享同一个目标：给开发者一套统一的数据栈，用 Postgres 做事务、用 ClickHouse 做分析，且不增加额外复杂度。

WalShadow 是通向这个愿景的一个重要里程碑。通过直接从物理 WAL 复制成 ClickHouse 原生 block，它带来亚秒级分析能力，消除了逻辑复制的大量运维开销，并支持那些用常规逻辑解码管道很难处理的复杂 schema 变更。

在接下来的几个月里，我们会与客户紧密合作，在真实负载中加固 WalShadow。我们已经和第一批设计伙伴在协作，现在准备扩大开放范围。

[**报名私有预览**](http://clickhouse.com/cloud/postgres/walshadow)**，我们会在一两天内给你开通权限。**

WalShadow 是让 Postgres 与 ClickHouse 无缝协同的若干举措之一。敬请期待后续。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1940-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1940)

---

## 总结

- **物理 WAL 是这套方案的根。** 它绕开了逻辑复制的三个结构性成本：源端解码的 CPU、replication slot 造成的 WAL 堆积、以及「变更必须先变成逻辑事件」这个中间层。
- **延迟数字要放在基线里看。** 200 ms 是物理备库 50 ms 的 4 倍，但对分析场景足够；它真正拉开差距的对象是逻辑复制路线的秒级延迟。
- **吞吐能追平源库，是因为解码从源库搬走了。** 源端只负责发 WAL，Rust 解码器池可以横向扩，batcher 和 inserter 各自独立伸缩，插入 ClickHouse 不再是串行下游。
- **乱序是并行解码的必付代价。** 每行带 `_lsn`，由 ClickHouse 自身按 key 收敛最新版本；这要求目标表使用 ReplacingMergeTree 之类的引擎，查询侧也要接受 `FINAL` 或最终一致的语义。
- **强顺序操作靠 barrier。** schema 变更、truncate 会等前面所有数据持久化后才生效，所以这类操作在延迟上与普通行变更不同，别把它们放进高频路径。
- **适用边界**：需要源端暴露物理 WAL。自建 Postgres 或 ClickHouse Managed Postgres 可以，多数托管 Postgres 服务不向客户开放物理 WAL，这种情况下只能继续用基于逻辑复制的 ClickPipes/PeerDB。
