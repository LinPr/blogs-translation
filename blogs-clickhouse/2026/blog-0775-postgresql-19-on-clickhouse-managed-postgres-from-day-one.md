# ClickHouse Managed Postgres 从发布首日即支持 PostgreSQL 19

> 原文标题：PostgreSQL 19 on ClickHouse Managed Postgres, from day one
> 原文链接：https://clickhouse.com/blog/postgresql-19-on-clickhouse-managed-postgres-from-day-one
> 发布日期：2026-11-24
> 原文作者：Andrey Chudnovskiy, David Wheeler and Gülçin Yıldırım Jelínek

---

## 核心要点

- PostgreSQL 19 于 2026 年 11 月 19 日发布，ClickHouse Managed Postgres **发布当天即 GA**：不是 preview，也没有 waitlist，可以立刻创建实例。
- 能做到「首日支持」靠的不是发布日突击，而是提前数周的六步工程：readiness 清单、用 RC2 构建 VM 镜像、扩展打包、控制面 feature flag、全套端到端压测、以及镜像灰度发布。
- 引擎侧坚持 **100% 社区 Postgres、不维护分支**：服务端与第三方扩展全部来自 PGDG 的 APT 仓库，自己打包的只有第一方扩展（`pg_clickhouse`、`chdb`、`pg_stat_ch`、`pg_re2`）。
- 最受期待的新特性是 `REPACK` 取代 `VACUUM FULL` 与 `CLUSTER`：带 `CONCURRENTLY` 时大部分工作只持 `SHARE UPDATE EXCLUSIVE` 锁，但**不是 MVCC 安全**，末尾仍需 `ACCESS EXCLUSIVE`。
- `WAIT FOR LSN` 在托管服务上只对 **read replica** 有意义（HA 备库不开放读），默认经对象存储回放 WAL，延迟通常几秒、空闲主库上可接近一分钟，必须配 `TIMEOUT`。
- 性能上 PostgreSQL 19 与 18 基本持平但有提升：带一个同步备库的 PostgresBench 500 GB 场景下 22,814 TPS vs 22,299 TPS，约 **+2%**，接近跑次之间的波动。默认值也有变化：`jit` 关、`default_toast_compression` 为 `lz4`、`log_lock_waits` 开、`max_locks_per_transaction` 为 128，`io_workers` 被 `io_min_workers`/`io_max_workers` 等取代。

## 导读

这篇文章回答一个很具体的工程问题：一个大版本发布当天就能在托管服务上 GA，靠的是什么流程。作者把发布前的六步准备拆开讲，然后挑出 PostgreSQL 19 里对托管 Postgres 用户最重要的特性——`REPACK`、`WAIT FOR`、逻辑复制的 sequence 与 `EXCEPT`、并行 vacuum、可观测性、`pg_plan_advice`——逐条标注「在 ClickHouse Managed Postgres 上的实际表现」。读完之后，你既知道升级路径有哪两条（托管原地升级 / 逻辑复制迁移），也知道哪些新特性在本服务上开箱可用、哪些需要找 support 开。

---

PostgreSQL 19 于 2026 年 11 月 19 日发布，而**它在 ClickHouse Managed Postgres 上自发布日起即已 GA**。不是 preview，也不藏在 waitlist 后面：你现在就可以[创建一个 PostgreSQL 19 实例](https://console.clickhouse.cloud)。下面我们讲两件事：工程侧要付出什么才能在首日支持一个新的主版本，然后梳理我们认为最重要的 PostgreSQL 19 特性，以及每一条对 ClickHouse Managed Postgres 意味着什么。

## 发布日支持 PostgreSQL 19 需要什么 {#what_it_takes_to_support_postgresql_19_on_release_day}

我们把 Postgres 服务端和全部第三方扩展都建立在 PostgreSQL Global Development Group（PGDG）[APT 仓库](https://apt.postgresql.org/)的专业能力之上。这让我们能在发布瞬间就提供 100% 社区版 Postgres，所有受支持的扩展都已更新到位、随时可用。我们自己打包的只有第一方扩展，它们同样针对社区版 Postgres 构建，以便在发布日即刻纳入。

社区侧的打包工作让我们可以专注于更新 ClickHouse Managed Postgres 平台以支持新版本；而敏捷的发布流程配合在完全集成的 staging 环境上持续进行的自动化验证，则让我们在发布日到来时能快速行动。

当然，这些工作不是发布日当天才做的。大致是这几步：

1. **就绪清单（readiness checklist），远早于发布启动。** 每一个触及 Postgres 的组件都必须在新版本上工作：ClickPipes CDC、WalShadow（private preview）、第三方扩展，以及我们的服务端参数默认值。
2. **用 release candidate 构建 VM 镜像。** 我们与 Ubicloud 一起把 PostgreSQL 19 RC2 加进部署所用的 VM 镜像，并让它在我们的开通（provisioning）与集群管理（fleet management）流程中可用。
3. **扩展打包。** 第三方扩展来自 PGDG 仓库，因此只要其维护者发布 PostgreSQL 19 构建，对应扩展就可用了。我们自己的扩展自己打包：[`pg_clickhouse`](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction)、[`chdb`](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/introduction)、[`pg_stat_ch` 与 `pg_re2`](https://clickhouse.com/docs/products/managed-postgres/extensions)。
4. **控制面。** 一个 feature flag 让我们先在 staging 里于控制台、API 与管理工具中点亮 PostgreSQL 19，然后在 GA 时对所有人打开。
5. **测试。** 我们的端到端压力测试套件在 staging 的 AWS 与 GCP 上，用 PostgreSQL 19 跑 Postgres 测试批次。测试矩阵覆盖托管服务特性，例如高可用、扩缩容、read replica、遥测与计费。不同高可用配置下的故障转移在持续压力下测试，并注入硬件与软件故障。到发布日，我们有信心该服务以 GA 质量运行 PostgreSQL 19。
6. **铺开。** 一旦官方 PostgreSQL 19 构建出现在包源中，我们就准备并验证要在集群上部署的 VM 镜像。控制面部署与 VM 镜像部署相互分离，这让我们能在几小时内把新构建的镜像推到生产，同时不牺牲测试矩阵上的验证。

在发布首日就能在完全托管的服务上部署 PostgreSQL 19，对用户是一项优势。作为服务团队，我们优化了流程、控制面与发布流水线，让新主版本以尽可能少的麻烦、风险与中断上线。做到这一点的关键，是我们坚持 100% 开源引擎、不维护任何分支，以及我们的合作伙伴 Ubicloud 和 PGDG 的打包与工具链。

我们很期待你在 ClickHouse Managed Postgres 上试用 PostgreSQL 19——无论是作为独立服务，还是作为与 ClickHouse 分析引擎组成的 OLTP + OLAP 一体化方案的一部分。

**关于 ClickHouse Managed Postgres：** 如果你已经在跑更早的主版本，迁移到 PostgreSQL 19 有两条路。托管的原地主版本升级目前是 private preview：升级由我们代做，切换期间有几分钟停机（想试的话请联系我们）。如果你需要对切换过程有更多控制、并希望把停机压到最低，可以搭一条 Postgres 到 Postgres 的逻辑复制迁移，灌进一个新的 PostgreSQL 19 实例，等副本追上后再把应用切过去。

## PostgreSQL 19 亮点 {#postgresql_19_highlights}

### REPACK

如果只能挑一个特性来代表跑 Postgres 的人说的那句「终于」，那就是它。PostgreSQL 19 新增 [`REPACK`](https://www.postgresql.org/docs/19/sql-repack.html) 命令，用来取代 `VACUUM FULL` 与 `CLUSTER`（Antonin Houska）。那两个老命令在令人困惑的名字下做着非常相似的事，为兼容性仍然可用，但从现在起该用的是 `REPACK`。

更大的新闻是 `CONCURRENTLY` 选项（Antonin Houska、Mihail Nikalayeu、Álvaro Herrera）。没有它时，`REPACK` 会在整个重写过程中持有 `ACCESS EXCLUSIVE` 锁，和 `VACUUM FULL` 一直以来的行为一样。有了它，大部分工作在 `SHARE UPDATE EXCLUSIVE` 锁下进行。`REPACK` 复制表期间产生的变更通过逻辑解码捕获，只有最后一次切换才取 `ACCESS EXCLUSIVE`。

```sql
-- reclaim space from a bloated table without blocking reads and writes
REPACK (CONCURRENTLY, VERBOSE) orders;

-- rewrite and physically order the table by an index (what CLUSTER used to do)
REPACK orders USING INDEX orders_created_at_idx;
```

进度会显示在新的 `pg_stat_progress_repack` 视图里。

因为锁是 Gülçin 最喜欢的话题 😀，我们想在任何人都以为 `CONCURRENTLY` 是免费之前，把细则讲清楚：

- 它**不是 MVCC 安全的**。一旦 repack 提交，对在 repack 开始之前就已取快照的并发事务来说，这张表看起来是空的。
- 它在末尾仍然需要 `ACCESS EXCLUSIVE`，所以表上一条长事务仍然会让它等待，而排在它后面的每个查询也一起等。`lock_timeout` 是你的朋友。
- 它不能用于分区表、unlogged 表、物化视图或系统 catalog，也不能用于没有主键、或没有基于索引的 replica identity 的表。如果期间有人对表执行 DDL 它可能失败；如果运行期间被更新或删除的行超过约 1.04 亿行，它也会失败。
- 它需要一个来自独立池的复制槽（与常规复制槽分开），该池的大小由新设置 `max_repack_replication_slots` 决定。

如果你用过 [`pg_repack`](https://github.com/reorg/pg_repack) 扩展（[我们也有提供](https://clickhouse.com/docs/products/managed-postgres/extensions)），这套路数看起来会很熟悉。区别在于，现在它在核心里了。

**在 ClickHouse Managed Postgres 上：** `REPACK` 在这里尤其有价值。它简化了表大小的主动管理，有助于避免磁盘被写满、避免不得不扩容服务器，而带上 `CONCURRENTLY` 之后，这一切都不会阻塞生产负载。不过它需要工作空间：`REPACK` 会写出表与其索引的新副本，所以你至少需要那么多空闲磁盘，外加并发运行期间捕获变更所需的空间。请在磁盘接近写满之前运行它。

> 💡 **译注**：为什么 `CONCURRENTLY` 一定要用逻辑解码？因为「不阻塞读写」意味着重写过程中表还在被改，而这些新改动不在原始快照里。PostgreSQL 的做法是先记下重写期间的变更（逻辑解码），最后切换时把增量补上；也正因为如此，`CONCURRENTLY` 需要一个专用复制槽池——否则会和常规复制槽抢 `max_replication_slots` 的额度。

### 用 WAIT 实现「读到自己写的」 {#read_your_writes_with_wait}

Gülçin 已经写了一整篇[关于 `WAIT FOR` 的文章](https://clickhouse.com/blog/postgresql-19-wait-for-read-your-writes)，所以这里只讲简短版。新的 [`WAIT` 命令](https://www.postgresql.org/docs/19/sql-wait.html)（语法是 `WAIT FOR LSN ...`）让备库上的会话在读取之前，等待 WAL 回放到某个[给定的 LSN](https://www.postgresql.org/docs/19/glossary.html#GLOSSARY-LOG-SEQUENCE-NUMBER)。这样你在异步副本上也能拿到 read-your-writes，而不必让每次提交都去等副本。

```sql
-- on the primary, right after the write
SELECT pg_current_wal_insert_lsn();

-- on the replica, before the read
WAIT FOR LSN '0/306EE20' WITH (TIMEOUT '2s', NO_THROW);
```

**在 ClickHouse Managed Postgres 上**：`WAIT` [只对 read replica 有意义](https://clickhouse.com/docs/products/managed-postgres/read-replicas)，因为 [HA 备库](https://clickhouse.com/docs/products/managed-postgres/high-availability)不对外提供读。默认情况下，read replica 回放的是通过对象存储传输的 WAL，所以延迟通常是几秒，在空闲主库上可能接近一分钟。`WAIT` 在那里能给出正确结果，但等待时间可能就和这段延迟一样长：务必设置 `TIMEOUT`，并决定超时后怎么办，例如回落到主库。如果你需要亚秒级延迟，[可以通过 support 开通流复制](https://clickhouse.com/docs/products/managed-postgres/read-replicas)。

### 逻辑复制：sequence 与 EXCEPT

两处改动，任何做过基于逻辑复制的迁移或升级的人都会认出来：

- **sequence 终于可以被复制了**（Vignesh C、Tomas Vondra）：`CREATE PUBLICATION ... FOR ALL SEQUENCES` 会把它们发布出去，`ALTER SUBSCRIPTION ... REFRESH SEQUENCES` 会在订阅端同步它们的值。逻辑切换之后忘了推进 sequence 是个经典错误，现在有了内建特性来避开它。两个限制要知道：sequence 的值是在你执行命令时被复制的，不是持续流式同步，所以要在切换前一刻执行 `REFRESH SEQUENCES`；而且发布端必须是 PostgreSQL 19 或更高版本，因此从 17 或 18 迁入 19 时它暂时帮不上忙。
- **publication 支持 `EXCEPT`**（Vignesh C、Shlok Kyal）：`FOR ALL TABLES EXCEPT ...` 让你跳过少数几张表，而不必把其余表全部列出来。

```sql
CREATE PUBLICATION app_pub
    FOR ALL TABLES EXCEPT (TABLE audit_log, session_cache), ALL SEQUENCES;
```

**在 ClickHouse Managed Postgres 上：** 每个实例的 `wal_level` 都设为 `logical`，而且这不是你可以改的设置，所以 PostgreSQL 19 中「从 `wal_level = replica` 切到 `logical` 不再需要重启」这项改动对你没有影响。

### Autovacuum：并行索引清理与评分系统

Autovacuum 现在可以用并行 worker 清理一张表的索引（Daniil Davydov），由 `autovacuum_max_parallel_workers` 与表级存储参数 `autovacuum_parallel_workers` 控制。它只对有两个或更多较大索引的表有帮助；表级参数可以下调服务端上限、或对某张表关掉它，但不能上调。Autovacuum 处理表的顺序现在由评分决定，而不是它碰巧发现的顺序（Nathan Bossart），新的 `pg_stat_autovacuum_scores` 视图（Sami Imseih）会显示它如何给你的表排序。我们在 [New system views in PostgreSQL 19](https://clickhouse.com/blog/postgres-19-new-system-views) 里详细讲过评分系统与该视图。

有一项改动要记住：并行 vacuum worker 现在与它们的 leader 共用基于成本的延迟预算（cost-based delay budget），所以带并行 worker 与 cost-based delay 的 `VACUUM` 可能比过去更慢。

**在 ClickHouse Managed Postgres 上：** `autovacuum_max_parallel_workers` 保持上游默认值 0，所以除非你在 Settings 里调高，autovacuum 不会使用并行索引 worker。worker 从 `max_parallel_workers` 里出，该值在本服务上默认为 4。表级 `autovacuum_parallel_workers` 参数照常用 `ALTER TABLE` 设置。评分系统按上游权重运行，`pg_stat_autovacuum_scores` 可随时查询。五个 `autovacuum_*_score_weight` 参数不在 Settings 里，如果需要修改请联系我们。

### 可观测性

Gülçin 已经写了两篇相关文章（还在 [PGConf.EU 2026 巴伦西亚站讲过](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/8182-whats-new-with-monitoring-in-postgresql-19/)），所以我们长话短说，直接给链接：

- [What's New with Monitoring in PostgreSQL 19](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)：`log_lock_waits` 默认开启、按进程的 `log_min_messages`、`log_autoanalyze_min_duration`、`wal_fpi_bytes`、新的等待事件、`pg_get_multixact_stats()` 以及更早的 wraparound 警告。
- [New system views in PostgreSQL 19](https://clickhouse.com/blog/postgres-19-new-system-views)：`pg_stat_lock`、`pg_stat_recovery`、`pg_stat_autovacuum_scores` 与 `pg_dsm_registry_allocations`。

还有一点要补充：`EXPLAIN (ANALYZE, IO)` 现在会报告异步 I/O 活动，`auto_explain.log_io` 可以把它记录进日志。

**在 ClickHouse Managed Postgres 上：** `pg_stat_ch` 已在 PostgreSQL 19 上验证，`log_lock_waits` 保持上游默认值（`on`），可以在 Settings 里修改。

### pg_plan_advice 与 pg_stash_advice

PostgreSQL 19 附带一个新的 contrib 模块 [`pg_plan_advice`](https://www.postgresql.org/docs/19/pgplanadvice.html)（Robert Haas）。它用一种小的「plan advice」语言描述规划器的关键决策，让你可以复现一个计划或给规划器施加引导。[`pg_stash_advice`](https://www.postgresql.org/docs/19/pgstashadvice.html)（Robert Haas、Lukas Fittl）则按 query ID 自动应用 advice。

```sql
LOAD 'pg_plan_advice';
EXPLAIN (COSTS OFF, PLAN_ADVICE)
SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id;
-- the plan output ends with a "Generated Plan Advice:" section,
-- e.g. JOIN_ORDER(...), HASH_JOIN(...), SEQ_SCAN(...)

-- to change the plan, supply only the items you want to control:
-- here, start from customers and put orders on the inner side of a hash join
SET pg_plan_advice.advice = 'JOIN_ORDER(c o) HASH_JOIN(o)';
EXPLAIN (COSTS OFF)
SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id;
-- the plan output now ends with a "Supplied Plan Advice:" section that
-- reports on each item, e.g. JOIN_ORDER(c o) /* matched */
```

要改变计划，就为你的会话设置 `pg_plan_advice.advice`，如示例的后半段所示。你不需要整串生成的文本：只提供你想控制的那几项（例如连接顺序），其余由规划器决定。目标是查询使用的别名（仅在无别名时用表名），而连接方法项指定的是连接内侧的关系。advice 只会收窄规划器本来就有的选择，因此规划不会失败，但无法被遵守的 advice 可能让你得到一个比不加 advice 更差的计划。`EXPLAIN` 会显示这一点：该项被标记为部分匹配、未匹配或失败，计划节点还可能被标成 `Disabled: true`。在你依赖它之前，先看 `Supplied Plan Advice` 那一节。文档本身也带了警告，我们同意：规划器通常能做出好的决策，而钉死一个计划在你的数据变化时可能适得其反。用它来稳定一个你确知很好的计划，或者用于实验。

**在 ClickHouse Managed Postgres 上：** `pg_plan_advice` 随 PostgreSQL 19 的 contrib 模块一起提供，所以你可以按会话用 `LOAD` 加载，或通过 `session_preload_libraries` 加载。两者都需要超级用户，例如默认的 `postgres` 用户。对应用角色，先用 `postgres` 执行一次 `ALTER ROLE app_user SET session_preload_libraries = 'pg_plan_advice'`，之后该角色的新会话就会自动加载它。`pg_stash_advice` 的加载方式相同，但要先 `CREATE EXTENSION pg_stash_advice`。它的 stash 保存在服务端的共享内存里，重启后重新加载它们需要 `shared_preload_libraries`，而该模块在本服务上目前不支持这个，所以重启或故障转移会清空它们。请把创建 stash 的语句写进可以重复执行的脚本里。

## 性能改进 {#performance_improvements}

来自发布说明的亮点：

- 外键检查更快（Junwang Zhao、Amit Langote、Chao Li）。
- 普通表扫描现在可以在 visibility map 里把页标记为 all-visible，过去只有 `VACUUM` 与 `COPY ... FREEZE` 能做到（Melanie Plageman）。
- 基数排序（radix sort）、`COPY FROM` 文本/CSV 解析的 SIMD，以及 `NOTIFY` 只唤醒监听中的后端。

### 基准测试

在准备发布的过程中，我们把 PostgreSQL 19 加进了性能测试矩阵，并用同一套基准在 PostgreSQL 18 与 19 上并排跑。无 HA 以及 TPC-C 场景下，两个版本的结果稳定一致。带一个同步备库时，[PostgresBench](https://clickhouse.com/blog/postgresbench) 的 500 GB 场景（pgbench 的类 TPC-B 负载，256 个客户端，16 vCPU、64 GiB 内存）在 PostgreSQL 19 上平均 22,814 TPS，而 PostgreSQL 18 上是 22,299 TPS。大约高 2%，接近我们看到的跑次之间波动：

![](https://clickhouse.com/uploads/postgresql19_nov2026_postgresbench_2fa16efa82.png)

我们会在下一版 PostgresBench 发布时公布更详细的 PostgreSQL 19 结果。

### 新的默认值

PostgreSQL 19 还改了几个默认值：`jit` 为 `off`、`default_toast_compression` 为 `lz4`、`log_lock_waits` 为 `on`、`max_locks_per_transaction` 为 128（锁分配方式变了，要保住同样的容量就把旧的自定义值翻倍）。在 `io_method = worker` 下，I/O worker 的数量现在会自动伸缩。`io_workers` 被移除，由 `io_min_workers`、`io_max_workers`、`io_worker_idle_timeout` 与 `io_worker_launch_interval` 取代（Thomas Munro）。

**在 ClickHouse Managed Postgres 上：** 我们保留这些默认值，并以 `io_method = worker` 运行。`default_toast_compression` 在更早的版本上就已经是 `lz4` 了。在 Settings 里，PostgreSQL 19 上 `io_min_workers` 与 `io_max_workers` 取代了 `io_workers`。

### 开发者会喜欢的小东西

- `COPY TO` 可以写 JSON：`COPY orders TO STDOUT (FORMAT json, FORCE_ARRAY);`
- `COPY FROM ... (ON_ERROR SET_NULL)` 把坏输入值设为 `NULL`，而不是让整批加载失败。
- 窗口函数为 `lead()`、`lag()`、`first_value()`、`last_value()` 与 `nth_value()` 增加了 `IGNORE NULLS` / `RESPECT NULLS`。
- `psql` 提示符可以显示 search path（`%S`），以及你是否在热备库上（`%i`）。
- `INSERT ... ON CONFLICT DO SELECT ... RETURNING` 在冲突时返回已存在的行，可选地用 `FOR UPDATE/SHARE` 加锁。不再需要「先插入，若冲突再查一次」这套流程。

## 结语 {#outro}

PostgreSQL 19 是个大版本，社区在其中做了出色的工作。衷心感谢[致谢名单](https://www.postgresql.org/docs/19/release-19.html)里的每一位。祝你升级顺利，如果想今天就试 PostgreSQL 19，可以在 ClickHouse Managed Postgres 上试。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-3131-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=3131)

---

## 总结

- **首日 GA 是流程问题，不是英雄主义。** 六步里最花时间的是远早于发布启动的就绪清单和测试矩阵——它们决定了「镜像能不能推」，而不是「镜像做不做得出来」。
- **不维护分支是这类速度的结构性前提。** 服务端与第三方扩展直接用 PGDG 打包，自己只构建四个第一方扩展；这意味着上游一发版，你就能跟。
- **`REPACK` 是本次最值得提前演练的特性。** 它能免锁重写表，但要求空闲磁盘 ≈ 表 + 索引大小，在分区表上不可用，且不是 MVCC 安全——生产上先测 `lock_timeout` 与磁盘水位。
- **升级路径两条，按停机预算选**：托管原地升级（private preview，切换期几分钟停机，由服务方操作）或逻辑复制迁移（可控、可回滚，但要在切换前 `REFRESH SEQUENCES`，且发布端需为 19+）。
- **两个特性在本服务上的边界要记清**：`WAIT FOR` 只服务 read replica（HA 备库不开放读，且默认对象存储回放延迟可达一分钟）；`pg_stash_advice` 的 stash 存在共享内存，重启或故障转移即清空。
- **性能上没有惊喜也没有退步**：带一同步备库的 500 GB 场景 +2%（22,814 vs 22,299 TPS），属于噪声级差异，升级收益主要来自功能与可观测性而非吞吐。
