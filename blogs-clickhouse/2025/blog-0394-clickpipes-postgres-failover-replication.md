# Postgres 版 ClickPipes 现在支持可故障转移的复制槽

> 原文标题：ClickPipes for Postgres now supports failover replication slots
> 原文链接：https://clickhouse.com/blog/clickpipes-postgres-failover-replication
> 发布日期：2025-11-11
> 原文作者：Kevin Biju Kizhake Kanichery

---

## 核心要点

- Postgres ClickPipes 新增一个开关，用来创建**启用 failover 的逻辑复制槽**，让 CDC 链路跟着高可用（HA）集群一起切换。
- 这个能力建立在两级 Postgres 特性之上：**Postgres 16（2023）**让 hot standby 具备逻辑解码能力，**Postgres 17（2024）**让逻辑复制槽本身可以故障转移。
- 启用不是点一下开关就完事，需要 5 项前置条件：主备都跑 PG17+、物理复制槽、`synchronous_standby_names` + `synchronous_commit`、备库上的 `hot_standby_feedback` 与 `sync_replication_slots`、主库的 `synchronized_standby_slots`。
- 配置成功后，备库上 `pg_replication_slots` 会出现一个以 `mirror_` 开头的槽，其 UUID 与 ClickPipe 的 UUID 相同，`synced` 与 `failover` 均为 `true`。
- 托管 Postgres 用户需要确认服务商是否已调好这些参数；PlanetScale for Postgres 等已经把 failover 纳入日常维护，因此直接支持。

## 导读

这篇短公告回答一个很具体的运维问题：当 Postgres 主库挂掉、备库被提升为新主库时，跑在它上面的 CDC 管道会不会跟着断。在 Postgres 17 之前答案是不会自己好——逻辑复制槽只在原集群上有效，不会被复制到备库，所以管道必须从头重建。文章先交代背景（PG16 让备库能逻辑解码、PG17 让槽能故障转移），再给出完整的五项前置条件与验证方法。读完你能判断自己那套 Postgres 是否具备启用条件，以及启用后怎么确认槽真的同步过去了。

---

## 引言

为了继续给所有 Postgres ClickPipes 用户提供最高级别的可靠性与灵活性，我们新增了一个开关，用于创建启用 failover 的逻辑复制槽。这让 ClickPipes 可以与高可用（HA）集群无缝配合，在故障转移之后保留复制槽。

## 背景

Postgres 有一个叫 [hot standby](https://www.postgresql.org/docs/current/hot-standby.html) 的特性，可以启动实例的「只读副本」来承接查询。hot standby 最近获得了执行逻辑解码的能力（该能力引入于 Postgres 16，2023 年发布），这让用户可以把 CDC 工作负载从主库上移走。但这还不足以让 CDC 获得高可用性，因为创建出来的槽只属于那一个集群，不会以任何方式被复制。到了 Postgres 17（2024 年发布），这个问题通过启用逻辑复制 failover 得到解决：它会把主库上选定的槽周期性地同步到一个或多个备库，使得备库被提升后逻辑解码可以干净地继续。

## 为什么你会需要它？

Postgres 本质上是事务处理场景的「核心」数据库，这往往要求通过备库来实现高可用（因为 Postgres 是单写入者设计）。不过随着查询负载多样化，通过 CDC 把 Postgres 的数据复制到其他系统以发挥那些系统的长处，正变得越来越常见。直到最近，Postgres 本身是高可用的，但这些管道不是。逻辑复制 failover 现在让这件事成为现实。

## 处理流程

虽然 ClickPipe 本身只包含一个启用 failover 的开关，但把 failover 槽准备到可用状态的全过程要复杂得多，且有若干前置条件。如果你用的是自建 Postgres，可以按下面的步骤配置。如果你通过托管服务商（例如 [AWS RDS](https://aws.amazon.com/rds/) 或 [Google CloudSQL](https://cloud.google.com/sql?hl=en)）运行 Postgres，则需要与服务商协作，确认这些 Postgres 配置项被正确调整。像 [PlanetScale for Postgres](https://planetscale.com/postgres) 这样的服务商已经[支持](https://planetscale.com/docs/postgres/integrations/logical-cdc#configure-planetscale-cluster-for-failover)这个特性，因为它们的故障转移本身就是定期维护的一部分。

1. 主库和 hot standby 都应运行 Postgres 17 或更高版本。hot standby 应使用**物理复制槽**从主库接收变更（而不是靠 WAL 归档与恢复）。大多数托管服务已经用这种方式配置只读副本。

2. 为确保备库能应对主库崩溃，你应同时配置好 [synchronous_standby_names](https://postgresqlco.nf/doc/en/param/synchronous_standby_names/) 与 [synchronous_commit](https://postgresqlco.nf/doc/en/param/synchronous_commit/)，使主库在确认提交之前必须先获得某个备库对 WAL 的接收确认。这样除非主库和备库同时宕机，变更都是持久化的。同样，大多数托管服务已经这样配置，但可以根据你需要的具体保证做调整。

3. 你需要在备库上启用 [hot_standby_feedback](https://postgresqlco.nf/doc/en/param/hot_standby_feedback/) 与 [sync_replication_slots](https://postgresqlco.nf/doc/en/param/sync_replication_slots/)。`sync_replication_slots` 会让备库启动一个 slotsync worker，从主库同步槽。而这个设置又需要 `hot_standby_feedback` 才能可靠地完成这件事。

4. 你需要把 hot standby 正在使用的物理复制槽加入主库的 [synchronized_standby_slots](https://postgresqlco.nf/doc/en/param/synchronized_standby_slots/)。这确保备库先确认收到了包含变更的 WAL，这些变更才会被发送到 ClickPipe 所使用的逻辑复制槽上。没有这一项，备库可能「落后」于 ClickPipe，导致故障转移后无法正确恢复。

5. 创建 ClickPipe 时，确保勾选[创建启用 failover 的复制槽](https://clickhouse.com/docs/integrations/clickpipes/postgres/faq#failover-slot)这个选项。

{{< figure src="/images/posts/clickhouse/blog-0394-clickpipes-postgres-failover-replication/01-flow.svg" caption="failover 逻辑复制槽的作用链：物理流复制把槽的元数据同步到备库，备库上的 slotsync worker 据此生成 mirror_ 槽，主库被提升后 CDC 直接从同一个槽位点续读。" >}}

> 💡 **译注**：为什么需要 `synchronized_standby_slots` 这一项？逻辑复制槽本质上只是「一个 WAL 位点 + 一堆 catalog 状态」，它本身不保证数据在备库上已经落地。如果主库在备库还没收到某段 WAL 时就把逻辑变更推给了 CDC，那么一旦主备切换，新主库上并没有这些变更的物理痕迹，逻辑解码就会从一个「未来」的位点开始，数据静默丢失。把物理槽加进 `synchronized_standby_slots`，等于给逻辑槽加了一道闸门：逻辑解码位置不允许超过备库已确认的物理位置。

> 原文此处有一段演示视频，展示在 ClickPipes 界面中启用该选项并验证槽状态的过程（`https://clickhouse.com/uploads/failover_clickpipes_hq_f2ca4ab62c.mp4`），可回到原文页面查看。

6. ClickPipe 创建完成并处于 Running 状态后，在备库上查询 `pg_replication_slots`，你会看到一个以 `mirror_` 开头的槽（该槽的 UUID 与 ClickPipe 的 UUID 相同）。这个槽是从主库同步过来的，其 `synced` 与 `failover` 均为 `true`。当备库被提升时，这个槽就可以直接使用了。

## 结语

ClickPipes 团队正在持续改进现有连接器，同时提供更多把数据复制到 ClickHouse 的方式。有了逻辑复制 failover 的支持，用户现在可以放心地依赖 Postgres ClickPipes 来复制关键数据，并为实时分析场景拿到 ClickHouse 查询性能带来的全部好处。我们同时也继续支持直接从 hot standby 复制，这有助于缓解主库在其他工作负载上的压力。

如果你想在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上直接查询存放在 Postgres 里的数据，我们推荐 [ClickPipes for Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres)，它提供可靠的实时复制，且无需管理基础设施。自建 ClickHouse 用户则应考虑 [PeerDB](https://github.com/PeerDB-io/peerdb)——这款久经实战检验的 CDC 工具，正是所有 Postgres ClickPipes 的底层引擎。

## 总结

- **这次发布补上的是 CDC 的高可用缺口**：在 PG17 之前，Postgres 本身可以靠备库做 HA，但逻辑复制槽不会被复制，主备切换后管道必须重建。failover 槽把这一层补齐了。
- **版本门槛是硬的**：主库与 hot standby 都必须 PG17 及以上，且备库必须通过**物理复制槽**接收 WAL；靠 WAL 归档 + 恢复的备库不满足条件。
- **五项前置条件缺一不可**，其中最容易漏的是主库上的 `synchronized_standby_slots`——它决定了逻辑槽的推进不会跑在备库已确认的物理位置之前。
- **托管服务的差异要自己核实**：RDS / CloudSQL 需要与服务商确认参数，PlanetScale for Postgres 已内置支持；别假设「托管版就自动具备」。
- **验证方式很直接**：ClickPipe 进入 Running 后，在备库 `pg_replication_slots` 里找 `mirror_<UUID>`，`synced = true` 且 `failover = true` 才算配置成功。
- **还有一个常被忽略的选项**：即使不开 failover，也仍可直接从 hot standby 复制，把 CDC 的读压力从主库挪走。
