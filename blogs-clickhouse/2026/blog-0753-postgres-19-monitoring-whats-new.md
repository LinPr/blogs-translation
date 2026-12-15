# PostgreSQL 19 监控能力有哪些新变化

> 原文标题：What's New with Monitoring in PostgreSQL 19
> 原文链接：https://clickhouse.com/blog/postgres-19-monitoring-whats-new
> 发布日期：2026-08-18

---

## 核心要点

- `log_lock_waits` 的默认值在 PostgreSQL 19 从 `off` 改为 `on`（commit `2aac62be8`，Laurenz Albe），锁竞争从此默认可见。
- `log_min_messages` 支持 `process type:level` 列表语法，可只给 checkpointer 开 `DEBUG2`、给 autovacuum 开 `DEBUG1`，其余进程保持 `WARNING`；裸级别的旧写法继续有效。
- 新增 `log_autoanalyze_min_duration`，把 autoanalyze 的日志从 `log_autovacuum_min_duration` 里拆出来，两者默认都是 `10min`，可设 `0`（全记）与 `-1`（关闭），并支持按表覆盖。
- 新增 `wal_fpi_bytes` 计数器（Shinya Kato 的系列补丁），可在 `pg_stat_wal`、`pg_stat_get_backend_wal()`、`EXPLAIN (ANALYZE, WAL)` 以及 VACUUM/ANALYZE 日志中看到全页镜像到底占了多少字节。
- 新增等待事件 `WaitForWalWrite`、`CopyFromRead`、`CopyToWrite`；`WaitForWalFlush` 过去只在主库出现，现在 standby 上也能看到。
- 新增 `pg_get_multixact_stats()`，直接暴露 `num_mxids`、`num_members`、`members_size`、`oldest_multixact`；事务 ID 与 multixact ID 的 wraparound 告警阈值从 **4000 万**提高到 **1 亿**。

## 导读

PostgreSQL 19 这轮改动里，真正影响日常运维的不是某个新特性，而是一批「让原本看不见的东西变得可见」的观测性补丁：锁等待默认进日志、日志级别可以按进程类型分别设置、autovacuum 与 autoanalyze 分开记日志、WAL 全页镜像有了字节数、WAL 与 COPY 的等待终于有事件名、multixact 膨胀有了函数可查。这篇文章按「改了什么 → 为什么重要 → 升级时会踩到什么」逐个讲完，最后给出一份面向日志解析器、指标采集器、等待事件字典和告警规则的可执行升级清单。作者同时是 pg_stat_ch 维护者，清单里的每一条都是他们真的踩过的。

---

PostgreSQL 19 就要发布了，我会在即将召开的 [PostgreSQL Conference Europe](https://2026.pgconf.eu/) 上讲可观测性方面的改进。我还在会议最后一天、10 月 23 日星期五的[社区活动日](https://2026.pgconf.eu/community-day/)上联合组织 PostgreSQL Observability Summit。所以我觉得现在正好把这些想法整理成一篇博文。

***免责声明：** 写这篇文章时 PostgreSQL 19 还在 beta 阶段，因此下面的一些细节在正式发布前可能变化。[release notes](https://www.postgresql.org/docs/19/release-19.html) 才是 19.0 GA 之后的最终依据。*

铺垫到此为止，我们来看看 PostgreSQL 19 里我认为最有用、最有趣的监控与可观测性改进。

## 锁竞争现在默认可见 {#lock_contention_is_now_visible_by_default}

`log_lock_waits` 控制的是：当一个会话等待获取锁的时间超过 `deadlock_timeout`（默认 1 秒）时，是否记一条日志。检查死锁的代价相对较高，所以建议设置一个等待时长之后再做这项检查，理想情况下这个时长要长于你常规事务的时间。这就是 `deadlock_timeout` 与 `log_lock_waits` 之间的关系（Robert Haas 甚至[建议过](https://postgr.es/m/CA+TgmobPaKeiXQ3q2Qb-ToLGPxy1kkOwi1AS16ZS0ryPKvPHTw@mail.gmail.com)把两者拆开）。简言之，打开 `log_lock_waits` 就为 Postgres 提供了一个廉价的锁竞争探测器，但直到现在它的默认值都是关。

PostgreSQL 19 把默认值翻成了 `on`（commit [`2aac62be8`](https://postgr.es/c/2aac62be8)，Laurenz Albe）。我很喜欢那条 commit message 里的理由：

> 如果有人被一把锁卡住超过一秒，那几乎总是值得记一条日志的问题。

## 按进程类型设置不同的日志级别 {#different_log_verbosity_per_process_type}

`log_min_messages` 一直是个单一的全局旋钮。如果你想要 checkpointer 的 `DEBUG2` 输出，你就得到处都是 `DEBUG2`，然后祝你能从中找到你关心的那一行。

从 PostgreSQL 19 开始，`log_min_messages` 接受一个逗号分隔的 `process type:level` 列表，外加一个必填的级别，用于所有未列出的进程类型。只写一个裸级别依然有效，所以旧语法继续可用。

```sql
-- DEBUG2 for the checkpointer, DEBUG1 for autovacuum, WARNING for everything else
ALTER SYSTEM SET log_min_messages = 'warning, checkpointer:debug2, autovacuum:debug1';
```

可识别的进程类型有 `archiver`、`autovacuum`、`backend`、`bgworker`、`bgwriter`、`checkpointer`、`checksums`、`ioworker`、`postmaster`、`slotsyncworker`、`startup`、`syslogger`、`walreceiver`、`walsender`、`walsummarizer` 和 `walwriter`。注意 `autovacuum` 同时覆盖 launcher 和 worker。

## autoanalyze 有了独立的日志开关 {#separate_logging_for_autoanalyze}

在此之前，`log_autovacuum_min_duration` 同时控制 autovacuum 执行的 VACUUM 和 ANALYZE 的日志输出。这是两种非常不同的操作：autoanalyze 的运行通常短得多，所以为了抓慢 VACUUM 而调出的阈值，会把几乎所有 ANALYZE 活动静默丢弃。

PostgreSQL 19 新增 `log_autoanalyze_min_duration`，用于控制 ANALYZE 的日志输出。`log_autovacuum_min_duration` 现在只控制 VACUUM 的日志。两者的默认值都是 `10min`，都接受 `0`（全部记录）和 `-1`（禁用）。你还可以按表覆盖：

```sql
-- For this table log every autoanalyze, regardless of the global setting
ALTER TABLE events SET (log_autoanalyze_min_duration = 0);
```

**升级注意事项：** 如果你的工具在解析 autovacuum 日志，请记住升级之后单靠 `log_autovacuum_min_duration` 不再能报告 analyze 运行。如果你在 UI 里展示日志相关参数，考虑把 `log_autoanalyze_min_duration` 也一并显示出来。

## VACUUM 与 ANALYZE 日志里新增 WAL 全页写字节数 {#wal_full_page_write_bytes_to_vacuum_and_analyze_logging}

全页镜像（full-page image）常常是 WAL 体积的主要组成部分，而 VACUUM 会产生大量全页镜像。如果你不清楚原因，我试着解释一下。一个页面在某次 checkpoint 之后第一次被修改时，Postgres 会把整个 8kB 页面写进 WAL，而不是只写那一小点改动，这样崩溃恢复就永远不必信任磁盘上可能被撕裂的页面。这意味着，如果对一行 50 字节数据的微小更新恰好是该页面自上次 checkpoint 以来的第一次触碰，它就能产生约 8kB 的 WAL。VACUUM 会爬过并弄脏大量冷页面，因此触发大量全页镜像——这就是为什么 vacuum 一张又大又冷的表，产生的 WAL 可能远多于它实际改动的数据量。

Postgres 之前只报告全页镜像的数量（`wal_fpi`），不报告其大小，所以想知道实际字节数，你得用 `pg_waldump` 或 `pg_walinspect` 去翻 WAL。

PostgreSQL 19 新增了一个 `wal_fpi_bytes` 计数器，由 Shinya Kato 通过一系列补丁加上。你可以在 `pg_stat_wal` 里看到集群级的数值（你的指标采集器轮询的就是它），通过 `pg_stat_get_backend_wal()` 看到按会话的数值（当你想知道哪个连接在产生所有这些 WAL 时，和 `pg_stat_activity` 关联很方便），在 `EXPLAIN (ANALYZE, WAL)` 里看到按查询的数值，以及在 VACUUM 和 ANALYZE 的日志输出里看到按操作的数值，现在长这样：

```bash
WAL usage: 2841 records, 1904 full page images, 15735621 bytes,
           15242880 full page image bytes, 3 buffers full
```

把 `wal_fpi_bytes` 与 `wal_bytes` 对比，就能知道你的 WAL 里有多大比例是全页镜像，以及收益该从 `wal_compression`、checkpoint 间隔还是维护调度上去找。

## 新等待事件：WAL LSN 与 COPY I/O {#new_wait_events_wal_lsns_and_copy_io}

Postgres 19 增加了几个新的等待事件，让过去难以察觉的等待在 `pg_stat_activity` 里变得可见。

作为新 `WAIT FOR` 命令背后基础设施的一部分（我打算另写一篇博文详述），PostgreSQL 现在能报告会话是否在等待 WAL 推进到某个特定的 Log Sequence Number（LSN）。新的 `WaitForWalWrite` 等待事件覆盖等待 WAL 被写入，而既有的 `WaitForWalFlush`（过去只在主库出现）现在也覆盖 standby。加上 `WaitForWalReplay`（顾名思义，等待 WAL 被回放），就能分辨一个会话在等 WAL 处理的哪个阶段（写入 → 刷盘 → 回放）。

Postgres 19 还补上了一个围绕 `COPY` 的类似观测盲区。以前对文件、管道或程序执行 `COPY FROM/TO` 时的读写完全没有等待事件，所以后端卡住时我们毫无可见性。现在，新的 `CopyFromRead` 和 `CopyToWrite` 等待事件让这些路径可观测。走线协议的 `COPY` 本来就被 `ClientRead`/`ClientWrite` 覆盖，所以这次补上的是批量加载和 ETL 管道常用的文件、管道与程序路径。

{{< figure src="/images/posts/clickhouse/blog-0753-postgres-19-monitoring-whats-new/01-wal-waits.svg" caption="WAL 处理分为写入、刷盘、回放三段，PostgreSQL 19 为每段配了独立的等待事件，于是 pg_stat_activity 能直接指出会话卡在哪一段。" >}}

## 来自远程 Postgres 服务器的消息日志更好了 {#better_logging_for_messages_from_remote_postgres_servers}

这个改动比较细微，但任何跑逻辑复制或重度使用 FDW 的人都会受益。来自远程服务器的 NOTICE、WARNING 及类似消息（经由复制、`postgres_fdw` 或 `dblink` 连接）过去被直接打印到本地服务器的 `stderr`。因此它们得不到常规的日志格式化，比如 `log_line_prefix`，这使它们更难与相邻日志条目关联起来。

PostgreSQL 19 像处理本地服务器消息那样，把这些消息通过 `ereport()` 走一遍。它们会得到常规的日志格式化，并带上来源前缀：`received message via replication` 或 `received message via remote connection`。这让跨服务器的日志关联显著变容易。

## 用 pg_get_multixact_stats() 观测 multixact 活动 {#multixact_activity_with_pg_get_multixact_stats}

当多个事务锁住同一行元组时（想想外键检查和 `SELECT ... FOR SHARE`），Postgres 会创建 multixact，而这长期是个可观测性盲区。当 `pg_multixact/members/` 开始吃磁盘时，你的选择只有翻文件系统和凭经验猜。

PostgreSQL 19 新增 `pg_get_multixact_stats()`：

```sql
SELECT *, pg_size_pretty(members_size) AS members_size_pretty
FROM pg_get_multixact_stats();

 num_mxids | num_members | members_size | oldest_multixact | members_size_pretty
-----------+-------------+--------------+------------------+---------------------
 311740299 |  2785241176 |  13926205880 |                2 | 13 GB
```

这给了我们直接观察 multixact 活动的窗口：`num_mxids` 显示当前在用多少个 multixact ID，`num_members` 显示它们包含多少条目，`members_size` 显示这些成员占了多少磁盘空间。`oldest_multixact` 帮助追踪集群仍需要的最老 multixact 有多老。

`num_mxids` 的尖峰指向并发的行锁负载；`oldest_multixact` 不动而 `num_members` 增长，则说明有个长事务在阻塞清理。该函数需要 `pg_read_all_stats`，所以能直接塞进监控角色。

## wraparound 之前留出更多提前量 {#more_lead_time_before_wraparound}

最后，事务 ID 与 multixact ID 的 wraparound 告警阈值都从 4000 万笔提高到 1 亿笔。4000 万这个数字来自事务速率低得多的年代：一个每秒烧掉 10,000 个 XID 的系统大约一小时就能用完它，这点余量根本不够你发现问题、做出反应并让一次激进的 vacuum 跑完。

重要的是，这并没有改变 wraparound 何时发生；它只是让 Postgres 更早开始警告你。如果你的 `age(datfrozenxid)` 告警用的是由旧告警点推导出的阈值，请重新审视。

> 💡 **译注**：这一条最容易被误读成「Postgres 19 修好了 wraparound 风险」，实际恰恰相反——它只是把「提前示警的窗口」从 4000 万 XID 拉长到 1 亿，真正的清理由 autovacuum 负责，冻结逻辑没变。为什么这个改动重要？因为告警阈值和「还能撑多久」是两件事：阈值往前挪，意味着原本在 4000 万时才响的告警现在在 1 亿时就响，运营团队多了 1.5 倍的反应时间；但如果你把自己定义的 `age(datfrozenxid)` 阈值写死在旧数值附近，反而可能比内置告警更晚触发，或者更早误报。升级时正确做法是把自定义阈值对齐到新的 1 亿基准，并确认 autovacuum 的 `autovacuum_freeze_max_age` 与 `vacuum_freeze_table_age` 没有被历史调优改成异常值。

## 对工具意味着什么：一份升级清单 {#what_this_means_for_tooling_an_upgrade_checklist}

我知道这些信息量挺大，所以决定用一份可执行清单来收尾。如果你在维护观测性工具，升级前请检查这些（或者把这份清单交给你的 agent 们 🙂）：

***免责声明：** 这份清单对我本人也不是纸上谈兵：我们在维护 [pg_stat_ch](https://github.com/ClickHouse/pg_stat_ch)，一个把查询统计从 Postgres 流式送入 ClickHouse 的开源扩展，要支持 PostgreSQL 19 就得原封不动地走一遍这份清单：新的 WAL 字段、新的等待事件，全部都要。*

**日志解析器**

* 更新 VACUUM/ANALYZE 日志行的匹配模式；它多了一个字段：`... bytes, N full page image bytes, N buffers full`。
* 把所有读 autovacuum 日志的地方都加上 `log_autoanalyze_min_duration`，单靠 `log_autovacuum_min_duration` 已不再报告 analyze 运行。
* 预期会出现新的条目类型：
  * 那些从来没记过锁等待的集群上会出现 `still waiting for lock` 消息
  * `received message via replication` / `received message via remote connection` 条目（后者总是本地 `LOG` 级别，所以按级别过滤抓不到远程的 WARNING）

**指标采集器**

* 开始从 `pg_stat_wal` 采集 `wal_fpi_bytes`，并跟踪它与 `wal_bytes` 的比值。
* 把 `pg_get_multixact_stats()` 加进你的查询；监控角色需要 `pg_read_all_stats`，没有它时该函数返回 NULL 而不是报错，于是指标静默变空。

**等待事件字典**

* 加上 `CopyFromRead`、`CopyToWrite` 和 `WaitForWalWrite`；注意 `WaitForWalFlush` 现在也会出现在 standby 上。

**配置校验与 UI**

* 接受 `log_min_messages` 新的 `type:level` 列表语法，并把 `log_autoanalyze_min_duration` 展示在它的 autovacuum 兄弟参数旁边。

**告警**

* 按新的 1 亿告警点重新校准 `age(datfrozenxid)` 的告警阈值，让你的告警仍然在服务器开始抱怨之前触发。

PostgreSQL 19 还引入了新的系统视图（`pg_stat_lock`、`pg_stat_recovery`、`pg_stat_autovacuum_scores`），并改进了几个既有视图。我打算另写一篇博文讲这些，但提前熟悉一下并不是坏主意。

## 结语 {#outro}

说点个人的：可观测性恰好是我的 Postgres 世界和日常工作交汇的地方。在 [ClickHouse](https://clickhouse.com/)，我们在构建一个[托管的 Postgres 服务](https://clickhouse.com/cloud/postgres)，而 ClickHouse 本身正是许多工程团队用来存储和分析 Postgres 这类系统产生的日志、指标和 trace 的工具。所以我有机会同时思考可观测性的两侧：发出信号的数据库，以及存储和分析这些信号的数据库。

如果你想聊其中任何一点，10 月 20-23 日来瓦伦西亚的 [PGConf.EU](http://PGConf.EU) 找我！

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你自己的数据上表现如何？几分钟内就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1565-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1565)

---

## 总结

- **这一版的主题是「让盲区可见」而不是加功能**：锁等待默认进日志、WAL 全页镜像有字节数、WAL 与 COPY 有等待事件、multixact 有统计函数，改的都是过去只能靠猜或靠外部工具推断的地方。
- **默认值翻转是影响面最大的改动**：`log_lock_waits` 默认 `on`，意味着所有集群升级后日志量都会变化。日志采集与存储成本需要提前评估，尤其是那些锁竞争本来就多的系统。
- **`log_min_messages` 的列表语法把调试粒度收到进程级**：只给 checkpointer 开 `DEBUG2` 才真正可用，否则全局 `DEBUG2` 的噪声会淹没信息。注意裸级别写法仍然有效，向后兼容没有破坏。
- **升级的真实风险在解析器而不在数据库**：VACUUM/ANALYZE 日志多了一个字段、autovacuum 日志不再包含 analyze、远程消息多了一种条目且恒为 `LOG` 级别——这三处任何一处没跟上，监控就会静默失真。
- **`pg_get_multixact_stats()` 缺权限时返回 NULL 而不是报错**：这是最容易埋雷的细节，采集器里必须额外校验返回值是否为空，否则 multixact 膨胀会以「指标一直正常」的形式被忽略。
- **wraparound 阈值提高只是提前量**：从 4000 万到 1 亿不改变何时发生，只改变你多早被通知；自定义告警阈值需要同步校准，否则可能反而比内置告警更晚触发。
