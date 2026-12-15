# 荷兰的 Postgres 一周：PGDay Lowlands 与 Percona Live 2026

> 原文标题：Postgres week in the Netherlands: PGDay Lowlands & Percona Live 2026
> 原文链接：https://clickhouse.com/blog/postgres-week-in-the-netherlands-pgday-lowlands-percona-live-2026
> 发布日期：2026-09-18
> 原文作者：Gülçin Yıldırım Jelínek

---

## 核心要点

- 作者在荷兰三天讲了两场：9 月 10 日（周四）乌得勒支 PGDay Lowlands 的 5 分钟闪电演讲，9 月 11 日（周五）阿姆斯特丹 Percona Live 的 30 分钟 Session。
- 闪电演讲主题是「不离开 Postgres 做分析」，讲 ClickHouse 维护的两个 Apache 2.0 扩展：`pg_clickhouse`（外部数据包装器）与 `pg_stat_ch`（查询遥测到 ClickHouse）。
- `pg_clickhouse` 让 ClickHouse 表以 foreign table 形式出现，改 `search_path` 后现有查询、ORM、看板可原样运行；TPC-H scale factor 1 的 22 条查询里已有 **15 条**完全下推。
- `pg_stat_ch` 反向走：Postgres hook 捕获每次执行的原始事件，写共享内存环形缓冲，后台 worker 走原生协议批量送 ClickHouse，**无背压**——ClickHouse 慢就丢事件并计数，Postgres 永不等待。
- Percona Live 收官日上午是 Peter Zaitsev 主持的《The Columnstore Revolution》炉边谈，嘉宾为 ClickHouse CTO Alexey Milovidov 与 DuckDB 联合创始人 Hannes Mühleisen。
- 作者的 Session 按五块讲 PostgreSQL 19 的监控变化：日志、WAL 与 I/O、`WAIT FOR`、新系统视图、Multixact 与 wraparound；并提到 PostgreSQL 20 已提交的 `pg_stat_get_backend_lock()`。

## 导读

这是一篇会议纪行，回答的是「荷兰这一周 Postgres 圈在聊什么」。作者先讲 PGDay Lowlands（一日、单轨道、全英文），把精力放在两场她认为最有价值的分享上：Michael Banck 的 PostgreSQL 优化器 hint 现状，以及她自己关于 `pg_clickhouse` / `pg_stat_ch` 的闪电演讲；再转到 Percona Live 的收官日，记录与 DuckDB、ClickHouse 同台的列存讨论，并概述她那份「PostgreSQL 19 监控有什么新东西」的演讲提纲。读完你能拿到几份可追的录音与幻灯片入口，也能看清 Postgres 生态当前两个方向的张力：一是把分析外推给列存引擎而不改应用，二是把执行计划与锁行为变得可观测、可固定。

上周我在荷兰待了三天，在两场会议上做了两场分享：9 月 10 日（周四）在乌得勒支 [PGDay Lowlands](https://2026.pgday.nl/) 的闪电演讲，以及 9 月 11 日（周五）在阿姆斯特丹 [Percona Live](https://perconalive.com/2026-amsterdam/) 的一场 Session。这篇博客里我把两边的笔记整理出来。

会议（其实任何大型活动都一样）常常在出发前先给你设个小关卡。9 月 9 日周三，也就是 PGDay Lowlands 的前一天，一场全国性的 24 小时公共交通罢工让全国的火车、公交、有轨电车和地铁全部停摆。对一场吸引全球参会者的会议来说，这算不上理想的热身，但到了周四早上一切恢复运转，活动按计划进行。太好了！

## PGDay Lowlands，乌得勒支 {#pgday_lowlands_utrecht}

PGDay Lowlands 是一个为期一天的荷兰 PostgreSQL 会议（不过所有演讲都是英文），由 [PostgreSQL Europe](https://2026.pgday.nl/organisation/) 组织。这是它的第三届，而且会址在换：去年在鹿特丹的 Blijdorp 动物园；今年在乌得勒支市中心的音乐场馆 TivoliVredenburg，主会场在一间叫 Cloud Nine 的厅里。

去年我做了一场完整的 45 分钟演讲，就是我那场如今挺有名的 [PostgreSQL 表级锁剖析](https://www.postgresql.eu/events/pgdaynl2025/schedule/session/6730-anatomy-of-table-level-locks-in-postgresql/)（录像在 [YouTube](https://youtu.be/2Zsjn47a7b8) 上）。今年我走到了另一个极端：5 分钟的闪电演讲。这是我最不适应的形式，但我还是试了。

## 不离开 Postgres 做分析 {#analytics_without_leaving_postgres}

5 分钟不多，所以我只讲我们在 ClickHouse 维护的两个开源扩展（[pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 和 [pg_stat_ch](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse)），两者都是 Apache 2.0 许可。它们的共同想法是：让 Postgres 继续当你的前门和系统记录（system of record），把分析的重活交给背后的 ClickHouse。

![](https://clickhouse.com/uploads/postgres_conferences_sep2026_image2_213d5d5fd7.jpg)
*说句私人的，这是我作为 ClickHouse 新员工的第一场演讲 😀 [摄影：Tom](https://www.honkingelephant.com/)*

[pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 是一个外部数据包装器（foreign data wrapper）。你 `CREATE SERVER` 指向 ClickHouse，加上带凭据的 `USER MAPPING`，再 `IMPORT FOREIGN SCHEMA`：ClickHouse 的表就以 foreign table 的形式出现在你指定名字的 Postgres schema 里，列名一致，ClickHouse 类型映射成 Postgres 类型。把 `search_path` 切到那个 schema，现有的读查询、ORM 和看板都能不加修改地跑起来。在查询可下推的情况下，Postgres 的查询计划器会把整条语句作为 ClickHouse SQL 发过去，拿回聚合后的结果；否则就尽量下推能推的部分，剩下的在本地完成。

`pg_clickhouse` 的意图很简单：把数据搬到 ClickHouse 很容易，但重写积累多年的看板与 ORM 生成的 SQL 很难。这个扩展让现有的 PostgreSQL 查询能跑在 ClickHouse 上，所以改进查询下推是路线图上的首要任务。目前 TPC-H scale factor 1 的 22 条查询中，有 15 条是完全下推的。

![](https://clickhouse.com/uploads/postgres_conferences_sep2026_image3_f67eafeb23.png)
*闪电演讲的主幻灯片：不离开 Postgres 做分析*

[pg_stat_ch](https://github.com/ClickHouse/pg_stat_ch) 走的是相反方向。Postgres 的 hook 把每次查询执行捕获成原始事件（`timing, buffers, WAL, CPU, errors, application, client`），写进共享内存的环形缓冲，再由一个后台 worker 通过原生协议批量排空到 ClickHouse，聚合在那里发生。它使用与 `pg_stat_statements` 相同的 `query_id`，所以两者可以互相关联；但你拿到的是按查询的历史，可以按时间和应用维度切分，有真实的百分位和错误跟踪。`pg_stat_statements` 给不了这些，因为它只保留累计计数器。按设计这里没有背压：如果 ClickHouse 慢或不可达，事件会被丢弃并计数，Postgres 永不等待。

> 💡 **译注**：为什么刻意不做背压？监控组件最忌讳把自己变成被测系统的单点故障。一旦给遥测链路加了背压，ClickHouse 抖动就会通过「发送方阻塞」传播回业务 SQL 的延迟曲线上，观测行为本身制造了故障。丢事件 + 计数是典型的「观测性降级」折中：你损失的是采样完整性（丢了多少可从计数看出），换来的是数据库延迟不受影响；这也解释了为什么这类工具在高吞吐下会呈现「事件有缺口但曲线仍可信」的表现。

### 闪电演讲环节的其他内容

闪电演讲看着非常过瘾，所以我留满了整个环节。

![](https://clickhouse.com/uploads/postgres_conferences_sep2026_image5_0f6cdfdd15.jpg)
*闪电演讲环节的观众席。看我多开心 😀 [摄影：Tom](https://www.honkingelephant.com/)*

[Cornelia Biacsics](https://www.postgresql.eu/events/pgdaynl2026/schedule/session/7779-my-lightning-talk-disaster/) 以《我的闪电演讲灾难》开场，在整整一年后回望自己的首次演讲经历。这也提醒了大家：5 分钟这种形式虽被宣传为新讲者的低门槛入口，却并非没有风险，对内向的人尤其如此。作为外向者我可以确认，对我来说这也是最难的格式，正如我上面提到的。[Ellert van Koperen](https://www.postgresql.eu/events/pgdaynl2026/schedule/session/7881-when-partitioning-has-a-side-effect/) 讲了一个真实案例：分区——那个对「表一直在长大」的默认答案——带来了连锁反应和严重后果，以及最终解决问题的简单修法。[Jan Wieremjewicz](https://www.postgresql.eu/events/pgdaynl2026/schedule/session/7795-tde-status-update/) 汇报了 [pg_tde](https://github.com/percona/pg_tde) 的进展：今天什么能用、什么还没定、怎么参与。[Dave Pitts](https://www.postgresql.eu/events/pgdaynl2026/schedule/session/8512-behind-the-soundtrack-of-the-pgday-lowlands-trilogy/) 用完全不同的内容收尾：PGDay Lowlands 会议歌曲的幕后故事——用数字乐器和一台真正的钢琴键盘做出来，而不是 AI 生成的。没错，这个会议有自己的配乐！

整天都有[直播](https://www.youtube.com/watch?v=mXndwAOrH7g)和录制，单场演讲之后可以点播。

### Michael Banck 讲 PostgreSQL 里的优化器 hint

午饭前我听了 [Michael Banck](https://www.postgresql.eu/events/pgdaynl2026/schedule/speaker/301-michael-banck/) 的[《PostgreSQL 中的优化器 Hint》](https://www.postgresql.eu/events/pgdaynl2026/schedule/session/7815-optimizer-hints-in-postgresql/)，非常喜欢。Postgres 几十年来著名地拒绝加入优化器 hint，理由是计划器的问题属于该被修掉的 bug。Michael 梳理了今天你能做什么：`enable_*` 系列参数（在 PostgreSQL 18 中被重做，被禁用的节点类型改为计一个罚分，而不是加上一个巨大的代价），以及 [pg_hint_plan](https://github.com/ossc-db/pg_hint_plan)——它支持 `/*+ ... */` 注释和按查询 ID 索引的 hints 表。

我觉得最有意思的是 Robert Haas 贡献的两个 PostgreSQL 19 contrib 模块：[pg_plan_advice](https://www.postgresql.org/docs/19/pgplanadvice.html) 和 [pg_stash_advice](https://www.postgresql.org/docs/19/pgstashadvice.html)。它们的目标是计划稳定化，而不是经典意义上的 hint。

`EXPLAIN (PLAN_ADVICE)` 会打印一个紧凑的「建议串」，描述你实际得到的计划（连接顺序、连接方法、扫描方法、并行度）。你可以把这个字符串通过 `pg_plan_advice.advice` 喂回去，把计划钉住；`pg_stash_advice` 则按查询 ID 把建议存进共享内存，从而自动生效，并且能跨重连与重启存活。

实现方式是通过约束计划器而不是替换它，所以你只能得到计划器本来也会考虑的计划。Michael 的论点是：真正的麻烦是计划翻转，而稳定的计划往往值得牺牲一点性能。他的[幻灯片](https://www.postgresql.eu/events/pgdaynl2026/sessions/session/7815/slides/895/postgresql-optimizer-hints.pdf)值得一读。

## 阿姆斯特丹的讲者晚宴 {#speaker_dinner_in_amsterdam}

从乌得勒支我直接去了阿姆斯特丹，参加周四晚上的 Percona Live 讲者晚宴。这是抵达一场会议的好方式（我是第一次参加）：先在晚宴上认识其他讲者，第二天早上出现时已经认得几张脸了。

![](https://clickhouse.com/uploads/cropped_dinner_4486c6c572.png)
*在 De Bekeerde Suster 的 Percona Live 讲者晚宴——找我，我正认真听 Alastair Turner 说话 🙂*

## Percona Live，阿姆斯特丹 {#percona_live_amsterdam}

[Percona Live 2026](https://perconalive.com/2026-amsterdam/) 于 9 月 9 日至 11 日在阿姆斯特丹市中心的 Mövenpick Hotel 举行。这是一场多数据库会议，MySQL、PostgreSQL、MongoDB 和 Valkey 几条轨道并行，听众比 PGDay 更杂。我只参加了最后一天。

最后一天的上午以一场炉边谈开场，题为[《The Columnstore Revolution》](https://perconalive.com/2026-amsterdam/talks/fireside-chat-the-columnstore-revolution/)，由 Percona 创始人 Peter Zaitsev 主持，ClickHouse CTO Alexey Milovidov 与 DuckDB 联合创始人 Hannes Mühleisen 一起讨论列式数据库的复兴，以及它对现代数据负载意味着什么。

![](https://clickhouse.com/uploads/postgres_conferences_sep2026_image4_71742f0946.jpg)
*我原本不知道我们的 CTO Alexey Milovidov 也会在场，是 Peter Zaitsev 在讲者晚宴上告诉我的，所以这也是个惊喜。*

## PostgreSQL 19 的监控有什么新东西 {#whats_new_with_monitoring_in_postgresql_19}

我的[这场 Session](https://perconalive.com/2026-amsterdam/talks/whats-new-with-monitoring-in-postgresql-19/) 是十月 [PGConf.EU 演讲](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/8182-whats-new-with-monitoring-in-postgresql-19/)的 30 分钟版本。

我把这些变化归成五块：

* **日志**：`log_lock_waits` 现在默认开启；`log_min_messages` 支持为每种进程类型设置不同的日志级别；autoanalyze 的日志通过与 `log_autoanalyze_min_duration` 从 autovacuum 里拆出来；来自远端服务器的消息——无论走复制、`postgres_fdw` 还是 `dblink`——现在都按本地消息的格式排版。
* **WAL 与 I/O**：新的 `wal_fpi_bytes` 计数器出现在 `pg_stat_wal`、per-backend 统计、`VACUUM` 与 `ANALYZE` 的日志行，以及 `EXPLAIN (ANALYZE, WAL)` 里。`COPY TO` / `FROM` 的文件、管道和程序现在有了自己的等待事件。
* **`WAIT FOR`**：一个新命令，用于在异步 standby 上实现 read-your-writes 语义，并为 WAL 的写入、刷盘、重放三个阶段提供等待事件。
* **新系统视图**：`pg_stat_lock`、`pg_stat_recovery` 和 `pg_stat_autovacuum_scores`。
* **Multixact 与 wraparound**：新增 `pg_get_multixact_stats()`；XID wraparound 的告警阈值从 4000 万事务提高到 1 亿事务。

我最后讲了 PostgreSQL 20 中已经提交的部分（`pg_stat_get_backend_lock()`，让你按 backend 拿到 `pg_stat_lock`）。我也提到了等待事件统计，hackers 邮件列表上的讨论正朝着采样而不是计数器演进。

如果你想要长版本，我已经把大部分内容写进三篇文章：[PostgreSQL 19 监控有什么新东西](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)、[Read your writes：PostgreSQL 19 中的 WAIT FOR](https://clickhouse.com/blog/postgresql-19-wait-for-read-your-writes)、[PostgreSQL 19 的新系统视图](https://clickhouse.com/blog/postgres-19-new-system-views)。

## 接下来 {#whats_next}

两场活动都会在 2027 年回归，日期与地点待定。

感谢让 PGDay Lowlands 得以举办的人：Floor Drees、Derk van Veen、Teresa Lopes、Boriss Mejías、Sarah Conway、Stacy Raspopina、Jos van Schouten、Chelsea Dole、Stefan Fercot 和 Ellert van Koperen。也感谢 Percona 团队的 Peter Zaitsev、Alastair Turner、Jan Wieremjewicz 和 Kai Wagner 邀请我，以及所有来听我演讲的人。瓦伦西亚见！

---

## 立即开始

想看看 ClickHouse 在你的数据上跑得如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2214-get-started-today-sign-up&utm_blogctaid=2214)

---

## 总结

- **两场会议的定位差别很清楚**：PGDay Lowlands 是单日单轨道、面向 Postgres 专职人员，讲的是锁、分区、优化器这类纵深题目；Percona Live 是多数据库并轨，听众更杂，适合讲跨引擎的整合方案。
- **`pg_clickhouse` 的价值在「不改应用」**：数据搬迁容易、SQL 重写难，所以它把 ClickHouse 伪装成 foreign table，用 `search_path` 切换；22 条 TPC-H 查询已有 15 条全下推，说明下推覆盖率就是这类扩展的成熟度指标。
- **`pg_stat_ch` 与 `pg_stat_statements` 不是替代关系**：共享 `query_id` 让两者可关联，前者补上了按时间/应用切分、真实百分位与错误跟踪这些累计计数器给不了的维度。
- **「丢事件不阻塞」是监控组件的正确默认**：无背压换来的是被测数据库延迟不受观测链路影响，代价是采样缺口；可观测性工具应当永远是可降级的旁路。
- **PostgreSQL 18/19 的监控改动集中在可观测性与可控性**：`enable_*` 罚分重做、`log_lock_waits` 默认开启、`wal_fpi_bytes` 与 `WAIT FOR` 等待事件、`pg_plan_advice` 钉住计划，方向都是「让运行时行为变得可解释、可固定」。
- **想跟细节可以看原文链接的三篇长文与幻灯片**：会议演讲只是索引，具体参数语义与边界还得回到 `pg_plan_advice` / `pg_stat_lock` 的官方文档。
