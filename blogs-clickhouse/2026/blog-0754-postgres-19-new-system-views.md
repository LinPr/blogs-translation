# PostgreSQL 19 的新系统视图

> 原文标题：New system views in PostgreSQL 19
> 原文链接：https://clickhouse.com/blog/postgres-19-new-system-views
> 发布日期：2026-09-02
> 原文作者：Gülçin Yıldırım Jelínek

---

## 核心要点

- PostgreSQL 19 新增四个系统视图：`pg_stat_lock`、`pg_stat_recovery`、`pg_stat_autovacuum_scores`、`pg_dsm_registry_allocations`，是 PG13/PG14 之后系统视图第一次被单列一节。
- `pg_stat_lock` 按 `locktype` 汇总集群级锁等待，覆盖 12 种可锁对象；但 `waits` / `wait_time` **只统计等待超过 `deadlock_timeout`（默认 1s）且最终成功获取的锁**，不是每一次等待。
- `fastpath_exceeded` 计数的是快速路径槽位耗尽、退到共享锁表的次数；默认 `max_locks_per_transaction` 从 64 翻倍到 128，分区表多的负载应据此调参。
- `pg_stat_recovery` 把过去要靠 4 个函数分 4 次读取的备库状态收进**一行原子快照**，并首次暴露「晋升已触发」「正在重放的记录起止 LSN 与时间线」这些原来在 SQL 层看不到的信息。
- autovacuum 19 起不再按 `pg_class` 顺序处理，而是**按分数排序**（XID 年龄、multixact 年龄、死元组、插入、analyze 陈旧度）；五个 `autovacuum_*_score_weight` 全设为 `0.0` 可退回旧行为。
- `pg_dsm_registry_allocations` 让 DSM registry 里由扩展申请的动态共享内存第一次能从 SQL 看到名称、类型（`segment` / `area` / `hash`）与字节大小。

## 导读

PostgreSQL 19 把系统视图重新当成一件正经事来做：四个新视图分别对准锁竞争、备库恢复状态、autovacuum 优先级、动态共享内存分配这四块过去只能靠猜的区域。它们的共同点是把「分散在多个函数、多次读取、彼此不一致」的信息收成一行一致的快照，或者把原本完全没有 SQL 接口的内核状态暴露出来。这篇作者逐视图讲了列的含义与陷阱，用可复现的 psql 会话验证了计数阈值与打分公式——包括为什么 140 个分区的一次 `count(*)` 会记到 422 次快速路径溢出——并提醒这些列名在 beta 期间已经改过一轮。读完你能判断哪个视图值得加进自己的监控，以及哪些数字不能按直觉解读。

---

在写 [PostgreSQL 19 监控改进](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)那篇、并为十月的 [PostgreSQL Conference Europe](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/8182-whats-new-with-monitoring-in-postgresql-19/) 准备我做 Postgres 可观测性的新演讲时，我注意到[系统视图](https://www.postgresql.org/docs/19/release-19.html#RELEASE-19-SYSTEM-VIEWS)在这个版本里有了自己单独的一节。上一次它们被这样单独提出来还是 PG13 和 PG14。于是我决定，系统视图值得单独写一篇，把变化过一遍。PostgreSQL 19 增加了四个新视图：[pg_stat_lock](https://www.postgresql.org/docs/19/monitoring-stats.html#PG-STAT-LOCK-VIEW)、[pg_stat_recovery](https://www.postgresql.org/docs/19/monitoring-stats.html#PG-STAT-RECOVERY-VIEW)、[pg_stat_autovacuum_scores](https://www.postgresql.org/docs/19/monitoring-stats.html#PG-STAT-AUTOVACUUM-SCORES-VIEW) 和 [pg_dsm_registry_allocations](https://www.postgresql.org/docs/19/view-pg-dsm-registry-allocations.html)，每一个在我那篇[监控博客](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)里都只值一句话，实在太委屈了，所以这里做一次完整巡览。

***免责声明：** 写这篇文章时 PostgreSQL 19 仍处于 beta 阶段，而且这个区域的列名在开发周期中已经改过一轮；到 GA 之前仍可能变化或被回退。[发布说明](https://www.postgresql.org/docs/19/release-19.html#RELEASE-19-SYSTEM-VIEWS)才是最终依据。*

## pg_stat_lock {#pg_stat_lock}

锁是我的特殊爱好 😀 去年我跑了 16 场会议，演讲题目叫「PostgreSQL 中表级锁的解剖」。感兴趣的话，其中几场有录像，[在 YouTube 上可以看](https://www.youtube.com/watch?v=DLwGuv1QVQU)。所以你可以想象，看到 PostgreSQL 19 里出现一个新的锁视图时我有多兴奋。

在此之前，想理解锁竞争只有两个选择：[`pg_locks`](https://www.postgresql.org/docs/19/view-pg-locks.html)（**此刻**的快照，没有历史）和 `log_lock_waits` 的输出（有历史，但你得自己解析日志才能聚合，尽管 PostgreSQL 19 现在默认开启它——这个变化我在[监控那篇](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)里写过）。

PostgreSQL 19 新增 `pg_stat_lock`（补丁来自 Bertrand Drouvot [§](https://postgr.es/c/4019f725f)）：集群范围的累计锁统计，每种锁类型（`locktype`）一行。`locktype` 这个名字可能有点容易误会。它不是锁模式（比如 ACCESS EXCLUSIVE 或 ROW SHARE），而是**可加锁对象的种类**（也就是「锁的是什么」），一共 12 种：`relation`、`transactionid`、`tuple`、`extend`、`page`、`object`、`advisory`、`virtualxid`、`spectoken`、`applytransaction`、`frozenid`、`userlock`。

视图本身只是新函数 `pg_stat_get_lock()` 的一层薄包装。

> **Note**
>
> 新引入的 `pg_stat_get_lock()` 函数没有文档页，因为和大多数 `pg_stat_get_*` 函数一样，它存在的目的就是给视图供数，但你想直接查它也是可以的。

***表 1：** [pg_stat_lock 视图](https://www.postgresql.org/docs/19/monitoring-stats.html#MONITORING-PG-STAT-LOCK-VIEW)*

| 列 | 类型 | 说明 |
| :---- | :---- | :---- |
| `locktype` | text | 可加锁对象的类型。详见 [`pg_locks`](https://www.postgresql.org/docs/19/view-pg-locks.html)。 |
| `waits` | bigint | 该类型锁因与冲突锁相撞而不得不等待的次数。仅在等待时间超过 `deadlock_timeout` 且最终成功获得锁时才递增。 |
| `wait_time` | double precision | 该类型锁的累计等待时间，单位毫秒。仅在等待时间超过 `deadlock_timeout` 且最终成功获得锁时才递增。 |
| `fastpath_exceeded` | bigint | 该类型锁因为快速路径槽位耗尽而无法走 fast path 的次数。增大 `max_locks_per_transaction` 可以降低这个数字。 |
| `stats_reset` | timestamp with time zone | 这些统计上次被重置的时间。 |

> **Note**
>
> 一个重要的细节：`waits` 和 `wait_time` 只统计**等待时间超过 `deadlock_timeout`（默认 1 秒）且最终成功获得锁**的情况，所以 `pg_stat_lock` 并不是「每一次锁等待」的计数器。

我们来跑几个查询。我开了两个 psql 会话演示锁竞争。第一个会话在演示表上加锁，并通过保持事务打开来持有它：

```sql
-- session 1
BEGIN;
LOCK TABLE demo;
SELECT pg_sleep(2.5);  -- hold the lock for 2.5 seconds
COMMIT;
```

第二个会话尝试锁同一张表，但拿不到（直到会话 1 提交）：

```sql
-- session 2
LOCK TABLE demo;   -- waits here until session 1 commits
```

2.5 秒后，会话 1 提交，会话 2 终于拿到锁。因为这段等待超过了默认的 1 秒 `deadlock_timeout`，并且以成功获取结束，所以它会被计入。我们查一下视图看看：

在开始演示之前，我用 `pg_stat_reset_shared('lock')` 重置了锁统计，因此下面的数字只来自这一个场景。

> **Note**
>
> [`pg_stat_reset_shared()`](https://www.postgresql.org/docs/19/monitoring-stats.html#MONITORING-STATS-FUNCTIONS) 用于重置某个目标的集群级统计，比如 `'wal'`、`'io'` 或 `'bgwriter'`。`'lock'` 这个目标是 PostgreSQL 19 新增的，与 `pg_stat_lock` 视图一并加入。

```sql
SELECT waits, wait_time
FROM pg_stat_lock
WHERE locktype = 'relation';
```

```bash
waits | wait_time
-------+-----------
     1 |  2201.783
(1 row)
```

这个结果说明会话 2 为了拿到锁等了 2.2 秒（而会话 1 把表占了 2.5 秒）。差的这 0.3 秒，是会话 2 在会话 1 加锁之后过了一会儿才来请求锁的那段间隔。

在真实系统里我们不会追单次等待，所以得把锁类型和等待次数放在一起查：

```sql
SELECT locktype, waits, wait_time,
      round(wait_time::numeric / NULLIF(waits, 0), 1) AS avg_wait_ms
FROM pg_stat_lock
WHERE waits > 0
ORDER BY wait_time DESC;
```

```bash
locktype | waits | wait_time | avg_wait_ms
----------+-------+-----------+-------------
relation |     1 |  2201.783 |      2201.8
(1 row)
```

> **查询洞察**
>
> `pg_stat_lock` 视图总是返回全部 12 种锁类型，`WHERE waits > 0` 把没有记录到竞争的过滤掉。接着按总等待时间排序，并算出每种类型的平均等待。总等待时间高，说明这个锁类型被频繁争用；平均等待高，则说明争用次数少但每次卡得久。

### fastpath_exceeded

我觉得 `pg_stat_lock` 里的 `fastpath_exceeded` 计数器值得单独挖一挖，所以给它开了一节 🙂 为了速度，每个 backend 会持有一小组快速路径槽位，用来放最常见、几乎从不冲突的锁。当一次查询需要的锁超过槽位容量时，多出来的部分回退到较慢的共享锁表，这个计数器就加一（每次都加，这里没有 `deadlock_timeout` 阈值）。

`fastpath_exceeded` 对分区很多的负载特别有意思，因为一次查询可能要锁非常多关系。

> **Note**
>
> 如果你在分区密集的负载上看到 `fastpath_exceeded` 增长，那就是一条直接提示：该调大 `max_locks_per_transaction` 了。从 PostgreSQL 18 起，快速路径槽位数由它推导（在此之前固定为 16；Christophe Pettus 有[一篇讲那个年代的精彩文章](https://thebuild.com/blog/sixteen-locks-ought-to-be-enough-for-anybody/)）。PostgreSQL 19 把 `max_locks_per_transaction` 的默认值从 64 翻倍到了 128（Heikki Linnakangas [§](https://postgr.es/c/79534f906)）。

为了让演示简单，我们建一张分区数超过快速路径槽位容量的分区表。我选了 140 个分区，比新的默认值 128 多。（Postgres 自己的回归测试用了同样的花招，建 `max_locks_per_transaction` + 10 个分区。）

```sql
CREATE TABLE part_demo (id int) PARTITION BY RANGE (id);

DO $$
BEGIN
  FOR i IN 1..140 LOOP
    EXECUTE format(
      'CREATE TABLE part_demo_%s PARTITION OF part_demo
      FOR VALUES FROM (%s) TO (%s)',
      i, (i-1)*1000, i*1000);
  END LOOP;
END $$;
```

然后再次重置计数器以取得干净的读数，并扫描一次表；一个普通的 `SELECT count(*)` 必须锁住父表和每一个分区：

```sql
SELECT pg_stat_reset_shared('lock');
SELECT count(*) FROM part_demo;
```

现在查我们的视图：

```sql
SELECT locktype, fastpath_exceeded
FROM pg_stat_lock
WHERE fastpath_exceeded > 0;
```

```bash
locktype | fastpath_exceeded
----------+-------------------
relation |               422
(1 row)
```

计数超过 140，是因为 Postgres 统计的是每一次超限的加锁尝试，而分区在**规划**和**执行**两个阶段都可能被加锁。具体数字每次跑可能不同；重要的是它非零，说明这个负载溢出了快速路径。

> 💡 **译注**：为什么这里要强调「非零」而不是「等于 140」？因为 `fastpath_exceeded` 是一个**计数信号**而不是精确的锁数量：它只告诉你「快速路径不够用了」，具体溢出多少次取决于规划器访问关系的顺序、执行器什么时候裁剪分区、以及是否命中缓存。把它当布尔指标用（0 = 够用，>0 = 该调参），比试图解释具体数值更可靠。也正因为如此，这一列没有 `deadlock_timeout` 那样的阈值过滤——溢出本身就是事件，不存在「等待太短可以不记」的问题。

## pg_stat_recovery {#pg_stat_recovery}

如果你写过备库健康检查，大概用过下面这些函数中的一部分或全部来检查备库状态：`pg_is_in_recovery()`、`pg_last_wal_replay_lsn()`、`pg_last_xact_replay_timestamp()`、`pg_get_wal_replay_pause_state()`。每个函数都在自己的锁下、在略微不同的时刻读取共享的恢复状态。即使你把它们包进一个视图——我们 DBA 过去就是这么干的——这些值也不保证彼此一致，因为两次调用之间重放还在往前走。

`pg_stat_recovery`（Xuneng Zhou [§](https://postgr.es/c/01d485b14)，Shinya Kato 修复 [§](https://postgr.es/c/2d4ead6f4)）把所有这些信息装进一行，作为**一次原子快照**读出，所以所有字段彼此一致。

***表 2：** [pg_stat_recovery 视图](https://www.postgresql.org/docs/19/monitoring-stats.html#MONITORING-PG-STAT-RECOVERY-VIEW)*

| 列 | 类型 | 说明 |
| :---- | :---- | :---- |
| `promote_triggered` | boolean | 如果已触发晋升（promotion）则为真。 |
| `last_replayed_read_lsn` | pg_lsn | 最后一条成功重放的 WAL 记录的起始 write-ahead log 位置。 |
| `last_replayed_end_lsn` | pg_lsn | 最后一条成功重放的 WAL 记录的结束位置加一。 |
| `last_replayed_tli` | integer | 最后一条成功重放的 WAL 记录所在的时间线。 |
| `replay_end_lsn` | pg_lsn | 当前正在重放的记录的 write-ahead log 位置（结束位置加一）。当没有记录正在被主动重放时，等于 `last_replayed_end_lsn`。 |
| `replay_end_tli` | integer | 当前正在重放的 WAL 记录所在的时间线。当没有记录正在被主动重放时，等于 `last_replayed_tli`。 |
| `recovery_last_xact_time` | timestamptz | 恢复期间重放的最后一条事务提交或中止记录的时间戳。这是该事务的提交或中止 WAL 记录在主库上生成的时间。 |
| `current_chunk_start_time` | timestamptz | 启动进程观察到重放已追上从流复制收到的最新 WAL chunk 的时间。用于恢复冲突计时与重放/应用延迟诊断。如果尚未收到流式 WAL 或时间不可用则为 NULL。 |
| `pause_state` | text | 恢复暂停状态。可能的值：`not paused`、`pause requested`、`paused`。 |

```sql
SELECT last_replayed_end_lsn, last_replayed_tli,
      recovery_last_xact_time, pause_state, promote_triggered
FROM pg_stat_recovery;
```

```bash
last_replayed_end_lsn | last_replayed_tli |    recovery_last_xact_time    | pause_state | promote_triggered
-----------------------+-------------------+-------------------------------+-------------+-------------------
0/03001E20            |                 1 | 2026-08-31 15:43:27.762621+02 | not paused  | f
(1 row)
```

> **💡**
>
> `pg_stat_recovery` 视图还暴露了过去完全没有 SQL 接口的信息：最后一条重放记录的起始 LSN、重放时间线、当前正在重放记录的结束位置，以及是否已经触发了晋升。以前 SQL 只能通过 `pg_is_in_recovery()` 返回 `false` 得知「晋升已经完成」，而无法得知「晋升已经在进行中」。

几条实用说明：

* 该视图在主库上返回零行，所以要查它得在备库上查。
* 需要 `pg_read_all_stats` 权限才能看到数据。
* 旧函数都还在，这纯粹是增量改动。

如果你维护 HA 工具，现在是个好时机去更新它。如果你每几秒跑一次健康检查，用一条查询而不是几条拿到一致的恢复状态视图，是个不大但很舒服的改进。

## pg_stat_autovacuum_scores {#pg_stat_autovacuum_scores}

这一节我讲两个变化：一个新的 autovacuum 行为，以及一个用来看它的视图（`pg_stat_autovacuum_scores`）。

先说行为。PostgreSQL 19 改变了***autovacuum 决定先处理谁的方式***。在 PostgreSQL 19 之前，autovacuum 按它在 `pg_class` 里遇到的顺序处理表。现在，每个 worker 会为每张表打一个分数，依据是它离自己的 autovacuum 阈值有多近（或超出多少）：XID 年龄、multixact 年龄、死元组、插入、analyze 陈旧度。分数最高的先处理，所以最需要关注的表优先。

五个新的 `autovacuum_*_score_weight` 参数（默认都是 `1.0`）可以给各个分量设权重。把它们全设为 `0.0` 就恢复 19 之前的顺序。Nathan Bossart 的提交把这件事称为[「迈向更聪明的 autovacuum worker 的一小步」](https://postgr.es/c/d7965d65f)。

第二个变化把这些统计呈现出来：`pg_stat_autovacuum_scores`（Sami Imseih [§](https://postgr.es/c/87f61f0c8)）在当前数据库里按表（含 TOAST 表和系统目录）暴露这些分数，让你看到 autovacuum 到底优先处理哪些表。

***表 3：** [pg_stat_autovacuum_scores 视图](https://www.postgresql.org/docs/19/monitoring-stats.html#MONITORING-PG-STAT-AUTOVACUUM-SCORES-VIEW)*

| 列 | 类型 | 说明 |
| :---- | :---- | :---- |
| `relid` | oid | 表的 OID。 |
| `schemaname` | name | 表所在 schema 的名字。 |
| `relname` | name | 表名。 |
| `score` | double precision | 所有分量分数的最大值。这就是 autovacuum 用来对待处理表列表排序的值。 |
| `xid_score` | double precision | 事务 ID 年龄分量分数。分数大于等于 `autovacuum_freeze_score_weight` 表示 autovacuum 会为防止事务 ID 回卷而 vacuum 该表。 |
| `mxid_score` | double precision | Multixact ID 年龄分量分数。分数大于等于 `autovacuum_multixact_freeze_score_weight` 表示 autovacuum 会为防止 multixact ID 回卷而 vacuum 该表。 |
| `vacuum_score` | double precision | Vacuum 分量分数。分数大于等于 `autovacuum_vacuum_score_weight` 表示 autovacuum 会 vacuum 该表（除非 autovacuum 被禁用）。 |
| `vacuum_insert_score` | double precision | Vacuum insert 分量分数。分数大于等于 `autovacuum_vacuum_insert_score_weight` 表示 autovacuum 会 vacuum 该表（除非 autovacuum 被禁用）。 |
| `analyze_score` | double precision | Analyze 分量分数。分数大于等于 `autovacuum_analyze_score_weight` 表示 autovacuum 会 analyze 该表（除非 autovacuum 被禁用）。 |
| `do_vacuum` | boolean | autovacuum 是否会 vacuum 该表。注意即使分量分数表明会 vacuum，如果 autovacuum 被禁用，这里也可能是 false。 |
| `do_analyze` | boolean | autovacuum 是否会 analyze 该表。注意即使分量分数表明会 analyze，如果 autovacuum 被禁用，这里也可能是 false。 |
| `for_wraparound` | boolean | autovacuum 是否会为防止回卷而 vacuum 该表。 |

我们跑几个查询看看它工作。我建了一张 1000 行的表，analyze 它，然后删掉 400 行：

```sql
CREATE TABLE av_demo AS
  SELECT g AS id, md5(g::text) AS payload FROM generate_series(1, 1000) g;
ANALYZE av_demo;
DELETE FROM av_demo WHERE id <= 400;
```

然后问 `pg_stat_autovacuum_scores` 视图，autovacuum 怎么看我这些表：

```sql
SELECT relname, round(score::numeric,2) AS score,
      do_vacuum, do_analyze, for_wraparound
FROM pg_stat_autovacuum_scores
WHERE schemaname = 'public' AND (do_vacuum OR do_analyze)
ORDER BY score DESC;
```

```bash
relname | score | do_vacuum | do_analyze | for_wraparound
--------+-------+-----------+------------+----------------
av_demo |  2.67 | t         | t          | f
(1 row)
```

2.67 从哪来？autovacuum 用根据表行数算出的[阈值](https://www.postgresql.org/docs/19/routine-vacuuming.html#AUTOVACUUM)决定何时行动。对 analyze 来说，默认是 50 + 0.1 × 行数 → 对这张 1000 行的表就是 150。我们改了 400 行，所以 analyze 分数是 400 / 150 = 2.67。

删除量也越过了 vacuum 阈值：50 + 0.2 × 1000 = 250，于是 400 / 250 = 1.60。由于总分取各分量中的最大值，`av_demo` 得到 2.67，同时满足 vacuum 和 analyze 条件。

`for_wraparound` 来自完全不同的计算，不是看行变化，而是看年龄——也就是这张表最老的未冻结事务 ID 距离 `autovacuum_freeze_max_age`（默认 2 亿个事务）还有多远。我们刚建的表离那个阈值差得远，所以是 false。

> **Note**
>
> `pg_stat_autovacuum_scores` 用*当前*统计计算分数，而 autovacuum worker 是在每次醒来时打分。这两个时刻可能不同，所以把这个视图当作「autovacuum 会优先处理什么」的强提示，而不是保证。

{{< figure src="/images/posts/clickhouse/blog-0754-postgres-19-new-system-views/01-flow.svg" caption="PG19 autovacuum 的优先级决策链：五个分量各自按「当前值 / 阈值」算分，取最大值作为总分，worker 按总分从高到低取表。" >}}

## pg_dsm_registry_allocations {#pg_dsm_registry_allocations}

再讲一个小一点的：扩展越来越多地通过 DSM registry 申请共享内存，这样它们就不必为了拿到共享内存而把自己塞进 `shared_preload_libraries`（以及重启一次）。在此之前，那块内存从 SQL 里是看不见的。

> **什么是 DSM registry？**
>
> DSM 指 dynamic shared memory：在运行时创建的共享内存，与主共享内存区不同——后者在服务启动时一次性分配（这也是为什么需要共享状态的扩展传统上得靠 `shared_preload_libraries` 加重启）。DSM registry 在 PostgreSQL 17 引入（Nathan Bossart [§](https://postgr.es/c/8b2bcf3f2)），让 backend 能按名字创建、查找并挂载这些共享内存段。这意味着扩展用一个普通的 `CREATE EXTENSION` 就能拿到共享状态，无需重启。更多细节见文档：[Requesting Shared Memory After Startup](https://www.postgresql.org/docs/19/xfunc-c.html#XFUNC-SHARED-ADDIN-AFTER-STARTUP)。

这个新的 `pg_dsm_registry_allocations` 视图（Florents Tselai [§](https://postgr.es/c/167ed8082)，由 Nathan Bossart 扩展 [§](https://postgr.es/c/f894acb24)）列出每个 registry 条目的名称、类型（`segment`、`area` 或 `hash`）和大小。大小为 `NULL` 表示该条目初始化失败。

***表 4：** [pg_dsm_registry_allocations 视图](https://www.postgresql.org/docs/19/view-pg-dsm-registry-allocations.html#VIEW-PG-DSM-REGISTRY-ALLOCATIONS)*

| 列 | 类型 | 说明 |
| :---- | :---- | :---- |
| `name` | text | 该分配在 DSM registry 中的名字。 |
| `type` | text | 分配的类型。可能的值是 `segment`、`area` 和 `hash`，分别对应动态共享内存段、区域和哈希表。 |
| `size` | int8 | 分配的字节大小。初始化失败的条目为 NULL。 |

## 结语 {#outro}

谢谢读到这里的你！希望这些新系统视图能像我一样让你兴奋。我们都在倒计时等 PostgreSQL 19，我已经提前祝大家升级愉快了！

十月我会在 [PostgreSQL Conference Europe](https://2026.pgconf.eu/) 讲 PostgreSQL 19 的可观测性，这里聊到的几个主题都会出现。如果你打算去瓦伦西亚，来打个招呼！👋

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你自己的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1711-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1711)

---

## 总结

- **四个视图解决的是同一类问题：把「多次不一致读取」换成「一次一致快照」。** `pg_stat_recovery` 是最典型的例子，四个 `pg_*` 函数各自加锁读共享状态，重放还在推进，值天然不自洽；收成一行后才有资格做复制的延迟与冲突判定。
- **`pg_stat_lock` 的计数条件必须记住。** `waits` / `wait_time` 只记「等超过 `deadlock_timeout` 且最终成功」的锁，短等待和超时失败的都不算；想抓全量等待仍然得靠 `log_lock_waits` 日志。默认 1 秒这个门槛意味着它天生偏向「已经影响到用户」的长等待。
- **`fastpath_exceeded` 当布尔指标用，别当精确计数。** 分区多的负载里同一次查询可能在规划和执行两个阶段重复溢出，数量级不具可比性；有非零就去查 `max_locks_per_transaction`（19 的默认值是 128）。
- **autovacuum 的打分是「接近阈值的比例」，不是绝对工作量。** 分数 2.67 表示改动量是阈值的 2.67 倍，权重参数调的是各分量相对重要性，全设 0 就退回 19 之前的 `pg_class` 顺序。
- **视图不保证与 worker 同步。** `pg_stat_autovacuum_scores` 用查询时刻的统计算分，worker 在自己醒来时算分，两者可能不同——用它做容量趋势判断可以，用它断言「下一轮一定会 vacuum 这张表」不行。
- **Beta 期间列名还会动。** 作者明说这个区域已经改过一轮命名，落进生产监控前先对着 release notes 核对字段，别把 beta 文档当契约。
