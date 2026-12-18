# PostgreSQL 19 交互式漫游

> 原文标题：PostgreSQL 19 interactive tour
> 原文链接：https://victoriametrics.com/blog/postgres-19/
> 发布日期：2026-09-07

---


## 核心要点

- 外键检查有了快路径，按 beta 1 公告的说法，在有外键的表上插入性能最多提升 2 倍
- 大于 1 表示它到期了：vacuum_score 为 1.65 意味着它的死元组比触发 vacuum 所需的量还多 65%
- orders 有 100,000 行，分布在 100 个不同的 dim_id 值上
- I/O 描述读取本身：24 次 I/O 操作，平均每次 13.33 个块，其中 6 次扫描不得不真正等待；其余的在需要时已经完成了
- 它显示 planner 预期 100 个不同 key、100,000 次查找、99.9% 的命中率，这正是 Memoize 胜出的原因

## 导读

PostgreSQL 19 处于 beta 阶段，正式发布（GA）预计在 2026 年 9 月或 10 月左右，所以现在正是提前了解新特性的好时机。[官方 release notes](https://www.postgresql.org/docs/19/release-19.html) 才是权威记录：它被精心汇编，细到每一个 commit 与每个改动背后的贡献者。本文是它们的动手式伴侣：从那些条目里挑出一部分，逐条变成可运行的示例，让你看到新行为实际是怎么工作的。（全文分 20 个小节展开。）

---

在开始挖新特性之前，我们先设定一下背景。

本文基于官方 release notes 与 PostgreSQL 源码，遵循 [PostgreSQL License](https://www.postgresql.org/about/licence/) 授权。这不是一份穷尽的清单；穷尽清单请见[官方 release notes](https://www.postgresql.org/docs/19/release-19.html)。

下文每个示例都是在 **PostgreSQL 19 beta 3**（发布于 2026-08-13）上跑过的，输出就是那台服务器实际打印的内容。

链接分别指向文档（𝗗）、最相关的 commit（𝗖）与作者（𝗔）；想了解动机、用法与实现细节，点进去看。作者（𝗔）是 release notes 中为该特性署名的人，通常意味着 patch 的作者们，而不是唯一的「主作者」。

背景设好，我们开始探索新特性。

## 属性图查询（beta 3 之后被回退）

**注意：** 该特性在 2026-09-07 [被回退](https://github.com/postgres/postgres/commit/b1f106c80)，也就是 beta 3 之后的三周半。它不会出现在 19 里，最早也要等到 20。示例在 beta 3 上仍可运行，所以把它们当作预览。

这原本会是本版本的头条。PostgreSQL 19 实现了 [SQL/PGQ](https://www.postgresql.org/docs/19/queries-graph.html)，即 SQL:2023 中的属性图（property graph）部分。你在已有表之上声明一个*属性图*，然后用模式匹配去查询它，而不用自己写 join。

两张普通表，在它们之上建一张图：

```
CREATE PROPERTY GRAPH social
    VERTEX TABLES (
        person KEY (id) LABEL person PROPERTIES (id, name)
    )
    EDGE TABLES (
        follows KEY (follower, followee)
            SOURCE KEY (follower) REFERENCES person (id)
            DESTINATION KEY (followee) REFERENCES person (id)
            LABEL follows
    );
```

什么都没被复制：`social` 是个类似 view 的对象，它只是说「`person` 的行是顶点，`follows` 的行是边」。现在你可以用 `GRAPH_TABLE` 做模式匹配，其中 `-[...]->` 表示一条有向边：

```
SELECT * FROM GRAPH_TABLE (social
    MATCH (a IS person)-[IS follows]->(b IS person)
    COLUMNS (a.name AS follower, b.name AS followee)
) ORDER BY follower, followee;
```

```
┌──────────┬──────────┐
│ follower │ followee │
├──────────┼──────────┤
│ Ada      │ Bo       │
│ Ada      │ Dee      │
│ Bo       │ Cleo     │
│ Cleo     │ Dee      │
└──────────┴──────────┘
(4 rows)
```

真正的收益是多跳模式。串联两条边就得到「朋友的朋友」，而不需要 self-join；空的 `()` 表示「某个我不关心名字的顶点」：

```
SELECT * FROM GRAPH_TABLE (social
    MATCH (a IS person WHERE a.name = 'Ada')-[IS follows]->()-[IS follows]->(c IS person)
    COLUMNS (a.name AS start, c.name AS friend_of_friend)
);
```

```
┌───────┬──────────────────┐
│ start │ friend_of_friend │
├───────┼──────────────────┤
│ Ada   │ Cleo             │
└───────┴──────────────────┘
(1 row)
```

这里没有新的执行引擎，而这正是重点。`GRAPH_TABLE` 会被改写成普通的关系查询，所以你已经熟悉的 planner、统计信息与索引选择全都照样适用：

```
EXPLAIN (COSTS OFF)
SELECT * FROM GRAPH_TABLE (social
    MATCH (a IS person)-[IS follows]->(b IS person)
    COLUMNS (a.name AS follower, b.name AS followee)
);
```

```
┌───────────────────────────────────────────────────┐
│                    QUERY PLAN                     │
├───────────────────────────────────────────────────┤
│ Hash Join                                         │
│   Hash Cond: (follows.followee = person_1.id)     │
│   ->  Hash Join                                   │
│         Hash Cond: (follows.follower = person.id) │
│         ->  Seq Scan on follows                   │
│         ->  Hash                                  │
│               ->  Seq Scan on person              │
│   ->  Hash                                        │
│         ->  Seq Scan on person person_1           │
└───────────────────────────────────────────────────┘
(9 rows)
```

在你计划从图数据库迁移之前，有一个限制要知道：这第一版没有变长路径。`-[IS follows]->{1,3}` 这类量词能解析，但会被以 `element pattern quantifier is not supported` 拒绝，所以一个模式必须把每一跳都写出来。

- 𝗗 [Graph Queries](https://www.postgresql.org/docs/19/queries-graph.html)、[Property Graphs](https://www.postgresql.org/docs/19/ddl-property-graphs.html)、[CREATE PROPERTY GRAPH](https://www.postgresql.org/docs/19/sql-create-property-graph.html)
- 𝗖 [2f094e7](https://github.com/postgres/postgres/commit/2f094e7ac)、[c5b3253](https://github.com/postgres/postgres/commit/c5b3253b8)、[a0dd070](https://github.com/postgres/postgres/commit/a0dd0702e)，被 [b1f106c](https://github.com/postgres/postgres/commit/b1f106c80) 回退
- 𝗔 Peter Eisentraut、Ashutosh Bapat

## 时间段更新与删除

`UPDATE` 与 `DELETE` 上新增的 [`FOR PORTION OF`](https://www.postgresql.org/docs/19/sql-update.html) 子句，作用于 range 列的一小段。你不必重写整个有效期，只要指出一个子区间，PostgreSQL 会替你把行拆开。

表起初只有一行：一个覆盖 2026 年全年的价格。只改 7 月，然后重新查询：

```
SELECT * FROM price ORDER BY valid_at;

UPDATE price
    FOR PORTION OF valid_at FROM '2026-07-01' TO '2026-08-01'
    SET amount = 7.99;

SELECT * FROM price ORDER BY valid_at;
```

```
┌────────┬─────────────────────────┬────────┐
│  sku   │        valid_at         │ amount │
├────────┼─────────────────────────┼────────┤
│ widget │ [2026-01-01,2027-01-01) │   9.99 │
└────────┴─────────────────────────┴────────┘
(1 row)

UPDATE 1
┌────────┬─────────────────────────┬────────┐
│  sku   │        valid_at         │ amount │
├────────┼─────────────────────────┼────────┤
│ widget │ [2026-01-01,2026-07-01) │   9.99 │
│ widget │ [2026-07-01,2026-08-01) │   7.99 │
│ widget │ [2026-08-01,2027-01-01) │   9.99 │
└────────┴─────────────────────────┴────────┘
(3 rows)
```

一行进，三行出，未被触碰的时段保留旧价格。

`DELETE` 也是同样的机制，只是做裁剪而非分裂。下面这段从同样未被触碰的整年行开始；删掉 12 月到「时间尽头」，留下的就是更早的那部分：

```
SELECT * FROM price ORDER BY valid_at;

DELETE FROM price
    FOR PORTION OF valid_at FROM '2026-12-01' TO NULL;

SELECT * FROM price ORDER BY valid_at;
```

```
┌────────┬─────────────────────────┬────────┐
│  sku   │        valid_at         │ amount │
├────────┼─────────────────────────┼────────┤
│ widget │ [2026-01-01,2027-01-01) │   9.99 │
└────────┴─────────────────────────┴────────┘
(1 row)

DELETE 1
┌────────┬─────────────────────────┬────────┐
│  sku   │        valid_at         │ amount │
├────────┼─────────────────────────┼────────┤
│ widget │ [2026-01-01,2026-12-01) │   9.99 │
└────────┴─────────────────────────┴────────┘
(1 row)
```

作为边界的 `NULL` 表示无界，所以 `TO NULL` 就是「从 12 月起」。这个特性伴随着[一份新的时序表文档章节](https://www.postgresql.org/docs/19/ddl-temporal-tables.html)一起落地，如果你用 range 列保存历史，值得一读。

- 𝗗 [Temporal Tables](https://www.postgresql.org/docs/19/ddl-temporal-tables.html)、[UPDATE](https://www.postgresql.org/docs/19/sql-update.html)
- 𝗖 [8e72d91](https://github.com/postgres/postgres/commit/8e72d914c)、[b6ccd30](https://github.com/postgres/postgres/commit/b6ccd30d8)
- 𝗔 Paul A. Jungwirth

## 能把你「输给」的那行返回的 upsert

`INSERT ... ON CONFLICT DO NOTHING ... RETURNING` 一直有个恼人的窟窿：冲突的行根本不出现在结果里，所以你无法区分「本来就有」和「压根没发生」。要修这个，你可以用 `ON CONFLICT DO UPDATE`，但那只有在你愿意写每一个冲突行时才成立。

PostgreSQL 19 新增了 [`ON CONFLICT DO SELECT`](https://www.postgresql.org/docs/19/sql-insert.html)，它把**已存在**的行返回给你，而不去动它们。这里 `widget` 已存在，`qty = 7`：

```
INSERT INTO inventory VALUES ('widget', 1), ('gadget', 3)
    ON CONFLICT (sku) DO SELECT
    RETURNING sku, qty;
```

```
┌────────┬─────┐
│  sku   │ qty │
├────────┼─────┤
│ widget │   7 │
│ gadget │   3 │
└────────┴─────┘
(2 rows)

INSERT 0 2
```

两行都回来了，而 `widget` 报的是 `7`（表里已有的值），不是我们试图插入的 `1`。

`DO SELECT` 还接受加锁子句，所以 `FOR UPDATE` 会锁住冲突行，让你在决定怎么处理它们时它们不会跑掉。它也给了你区分两类行的办法：给行加锁会盖上 `xmax` 戳，所以 [`xmax = 0` 这个技巧](https://stackoverflow.com/questions/39058213/differentiate-inserted-and-updated-rows-in-upsert-using-system-columns)能告诉你哪些行是真插入的：

```
INSERT INTO inventory VALUES ('widget', 1), ('gadget', 3)
    ON CONFLICT (sku) DO SELECT FOR UPDATE
    RETURNING sku, qty, xmax = 0 AS was_inserted;
```

```
┌────────┬─────┬──────────────┐
│  sku   │ qty │ was_inserted │
├────────┼─────┼──────────────┤
│ widget │   7 │ f            │
│ gadget │   3 │ t            │
└────────┴─────┴──────────────┘
(2 rows)

INSERT 0 2
```

让这一切成立的就是那个加锁子句：没有加锁就没有戳可盖，冲突行上的 `xmax` 也会保持 `0`，于是每一行都声称 `was_inserted = t`。任何加锁子句都行，包括 `FOR SHARE`。

- 𝗗 [INSERT](https://www.postgresql.org/docs/19/sql-insert.html)
- 𝗖 [8832709](https://github.com/postgres/postgres/commit/88327092f)
- 𝗔 Andreas Karlsson、Marko Tiikkaja、Viktor Holmberg

## 窗口函数可以跳过 NULL

`lead()`、`lag()`、`first_value()`、`last_value()` 与 `nth_value()` 现在接受 SQL 标准的 [`IGNORE NULLS`](https://www.postgresql.org/docs/19/functions-window.html) 子句（以及默认的对应物 `RESPECT NULLS`）。

经典用法是填充稀疏数据里的空洞。这里一个传感器只在温度变化时上报，中间留下 NULL：

```
SELECT ts, temp,
       last_value(temp) IGNORE NULLS OVER (ORDER BY ts) AS carried,
       lag(temp)        IGNORE NULLS OVER (ORDER BY ts) AS prev_reported
FROM readings
ORDER BY ts;
```

```
┌────┬──────┬─────────┬───────────────┐
│ ts │ temp │ carried │ prev_reported │
├────┼──────┼─────────┼───────────────┤
│  1 │   20 │      20 │               │
│  2 │      │      20 │            20 │
│  3 │      │      20 │            20 │
│  4 │   23 │      23 │            20 │
│  5 │      │      23 │            23 │
└────┴──────┴─────────┴───────────────┘
(5 rows)
```

`carried` 是「前值填充（last observation carried forward）」，而 `prev_reported` 是上一个**真实**读数，而不是上一行。19 之前这需要套一层子查询，并在 `count(temp)` 上玩分组技巧；现在它只是一个关键字。

- 𝗗 [Window Functions](https://www.postgresql.org/docs/19/functions-window.html)
- 𝗖 [25a30bb](https://github.com/postgres/postgres/commit/25a30bbd4)
- 𝗔 Oliver Ford、Tatsuo Ishii

## REPACK

`VACUUM FULL` 与 `CLUSTER` 做的事几乎一样（重写一张表以回收空间），却有两个让人困惑的名字，而且都没法避免 `ACCESS EXCLUSIVE` 锁。PostgreSQL 19 把它们统一到 [`REPACK`](https://www.postgresql.org/docs/19/sql-repack.html) 之下。

拿一张删掉了一半行的表来说：

```
SELECT pg_size_pretty(pg_table_size('events')) AS size;

REPACK events;

SELECT pg_size_pretty(pg_table_size('events')) AS size;
```

```
┌────────┐
│  size  │
├────────┤
│ 736 kB │
└────────┘
(1 row)

REPACK
┌────────┐
│  size  │
├────────┤
│ 360 kB │
└────────┘
(1 row)
```

重要的部分是新增的 `CONCURRENTLY` 选项，它能在不加 `ACCESS EXCLUSIVE` 锁的情况下重建表。它的做法是把重建期间落地的改动解码出来再重放，所以读**和写**都能继续：

```
-- No ACCESS EXCLUSIVE lock: readers and writers keep working.
REPACK (CONCURRENTLY) events;
```

这一条在这里跑不了：解码要求 `wal_level` 为 `replica` 或更高，而沙箱跑的是 `minimal`。它还意味着 `CONCURRENTLY` 会占用一个 replication slot；新设置 `max_repack_replication_slots`（默认 5）限制了同时能跑多少个。

`CLUSTER` 以前做的事（按索引物理排序行）现在的写法是 `REPACK ... USING INDEX`。加上 `VERBOSE` 会让命令报告它是怎么重写表的：要么走 index scan，要么先顺序扫描再排序。

```
-- Physically order the rows by an index (the old CLUSTER behavior).
REPACK (VERBOSE) events USING INDEX events_pkey;
```

```
INFO:  repacking "public.events" using index scan on "events_pkey"
INFO:  "public.events": found 6 removable, 2500 nonremovable row versions in 87 pages
DETAIL:  0 dead row versions cannot be removed yet.
CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.00 s.
REPACK
```

`VACUUM FULL` 与 `CLUSTER` 仍然能用，所以什么都不会断；它们现在只是旧写法。

`CONCURRENTLY` 的关键在于「重建期间不能让数据丢失」，至于它靠什么做到，下图示意两条路径的差异：

```
  普通 REPACK
  ┌──────────────────────────────────────────────┐
  │ ACCESS EXCLUSIVE 锁                          │
  │   读 ✗   写 ✗                                │
  │ 整表重建 → 结束 → 解锁                        │
  └──────────────────────────────────────────────┘

  REPACK (CONCURRENTLY)
  ┌──────────────────────────────────────────────┐
  │ 不加 ACCESS EXCLUSIVE                        │
  │   读 ✓   写 ✓                                │
  │                                              │
  │  ① 建新表 ──▶ ② 拷贝旧数据                   │
  │                    │                         │
  │  ③ 解码期间的 WAL 变更（逻辑解码）           │
  │                    │                         │
  │  ④ 把变更重放到新表 ──▶ ⑤ 切换            │
  └──────────────────────────────────────────────┘
```

- 𝗗 [REPACK](https://www.postgresql.org/docs/19/sql-repack.html)
- 𝗖 [ac58465](https://github.com/postgres/postgres/commit/ac58465e0)、[28d534e](https://github.com/postgres/postgres/commit/28d534e2a)、[8fb95a8](https://github.com/postgres/postgres/commit/8fb95a8ab)、[e76d8c7](https://github.com/postgres/postgres/commit/e76d8c749)
- 𝗔 Antonin Houska、Mihail Nikalayeu、Álvaro Herrera

## 合并与拆分分区（beta 3 之后被回退）

**注意：** 该特性在 2026-08-27 [被回退](https://github.com/postgres/postgres/commit/3e8bcc864)，也就是 beta 3 之后两周，「由于多个设计问题，在本发布周期内太晚修复」。它不会出现在 19 里，最早也要等到 20。示例在 beta 3 上仍可运行，所以把它们当作预览。

重塑一张分区表，过去是一套手工舞蹈：`DETACH`、创建、`INSERT ... SELECT`、`ATTACH`。新的 [`ALTER TABLE ... MERGE PARTITIONS`](https://www.postgresql.org/docs/19/sql-altertable.html) 与 `ALTER TABLE ... SPLIT PARTITION` 一条语句就能做完，还会替你搬行。

```
SELECT tableoid::regclass AS partition, * FROM metrics ORDER BY id;

ALTER TABLE metrics MERGE PARTITIONS (metrics_lo, metrics_hi) INTO metrics_all;

SELECT tableoid::regclass AS partition, * FROM metrics ORDER BY id;
```

```
┌────────────┬────┬───┐
│ partition  │ id │ v │
├────────────┼────┼───┤
│ metrics_lo │  1 │ a │
│ metrics_hi │  5 │ b │
└────────────┴────┴───┘
(2 rows)

ALTER TABLE
┌─────────────┬────┬───┐
│  partition  │ id │ v │
├─────────────┼────┼───┤
│ metrics_all │  1 │ a │
│ metrics_all │  5 │ b │
└─────────────┴────┴───┘
(2 rows)
```

拆分的机制正好相反。这个示例从一张 `metrics` 表出发，它只有一个覆盖整个范围的超大分区：

```
SELECT tableoid::regclass AS partition, * FROM metrics ORDER BY id;

ALTER TABLE metrics SPLIT PARTITION metrics_all INTO (
    PARTITION metrics_lo FOR VALUES FROM (1) TO (4),
    PARTITION metrics_hi FOR VALUES FROM (4) TO (7)
);

SELECT tableoid::regclass AS partition, * FROM metrics ORDER BY id;
```

```
┌─────────────┬────┬───┐
│  partition  │ id │ v │
├─────────────┼────┼───┤
│ metrics_all │  2 │ x │
│ metrics_all │  6 │ y │
└─────────────┴────┴───┘
(2 rows)

ALTER TABLE
┌────────────┬────┬───┐
│ partition  │ id │ v │
├────────────┼────┼───┤
│ metrics_lo │  2 │ x │
│ metrics_hi │  6 │ y │
└────────────┴────┴───┘
(2 rows)
```

行会自动落到正确的分区，依据是你声明的边界。

两者都会在父表上加 `ACCESS EXCLUSIVE` 锁并重写数据，所以这是维护窗口操作，不是在线操作。对「按月分区太细了，把它们滚成按季度」这种常见清理来说很方便。

- 𝗗 [ALTER TABLE](https://www.postgresql.org/docs/19/sql-altertable.html)
- 𝗖 [f2e4cc4](https://github.com/postgres/postgres/commit/f2e4cc427)、[4b3d173](https://github.com/postgres/postgres/commit/4b3d17362)，被 [3e8bcc8](https://github.com/postgres/postgres/commit/3e8bcc864) 回退
- 𝗔 Dmitry Koval、Alexander Korotkov、Tender Wang、Richard Guo、Dagfinn Ilmari Mannsåker、Fujii Masao、Jian He

## autovacuum 有了优先级

autovacuum 过去按它找到表的顺序一张张处理，这意味着那张即将引发 wraparound 紧急事件的表，要排在一堆无关紧要的表后面。PostgreSQL 19 给每张表一个[分数](https://www.postgresql.org/docs/19/routine-vacuuming.html#AUTOVACUUM-PRIORITY)，优先处理分数最高的，并把整个计算过程暴露在一个新视图里。

这里有一张 20,000 行的表，刚删掉其中三分之一的行（为了可读性做了四舍五入，因为那些列是 `double precision`）：

```
SELECT relname,
       round(score::numeric, 2)          AS score,
       round(vacuum_score::numeric, 2)   AS vacuum_score,
       round(analyze_score::numeric, 2)  AS analyze_score,
       do_vacuum, do_analyze, for_wraparound
FROM pg_stat_autovacuum_scores
WHERE relname = 'churn';
```

```
┌─────────┬───────┬──────────────┬───────────────┬───────────┬────────────┬────────────────┐
│ relname │ score │ vacuum_score │ analyze_score │ do_vacuum │ do_analyze │ for_wraparound │
├─────────┼───────┼──────────────┼───────────────┼───────────┼────────────┼────────────────┤
│ churn   │ 13.01 │         1.65 │         13.01 │ t         │ t          │ f              │
└─────────┴───────┴──────────────┴───────────────┴───────────┴────────────┴────────────────┘
(1 row)
```

把分数读成「这张表超出阈值多少」。大于 1 表示它到期了：`vacuum_score` 为 1.65 意味着它的死元组比触发 vacuum 所需的量还多 65%。总分 `score` 只是各分量里的最大值，所以你可以按它排序看队列。视图里还有更多分量（`xid_score`、`mxid_score`、`vacuum_insert_score`），这才终于让「autovacuum 为什么老在*那张*表上忙」变得可回答。

每个分量都有可调的权重，比如在你的负载里 freezing 比死元组更要紧，或者把它们全设成 `0.0` 以取回 19 之前的排序：

```
SELECT name, setting FROM pg_settings
WHERE name LIKE 'autovacuum%score_weight'
ORDER BY name;
```

```
┌──────────────────────────────────────────┬─────────┐
│                   name                   │ setting │
├──────────────────────────────────────────┼─────────┤
│ autovacuum_analyze_score_weight          │ 1       │
│ autovacuum_freeze_score_weight           │ 1       │
│ autovacuum_multixact_freeze_score_weight │ 1       │
│ autovacuum_vacuum_insert_score_weight    │ 1       │
│ autovacuum_vacuum_score_weight           │ 1       │
└──────────────────────────────────────────┴─────────┘
(5 rows)
```

- 𝗗 [Autovacuum priority](https://www.postgresql.org/docs/19/routine-vacuuming.html#AUTOVACUUM-PRIORITY)、[Autovacuum configuration](https://www.postgresql.org/docs/19/runtime-config-autovacuum.html)
- 𝗖 [d7965d6](https://github.com/postgres/postgres/commit/d7965d65f)、[87f61f0](https://github.com/postgres/postgres/commit/87f61f0c8)
- 𝗔 Nathan Bossart、Sami Imseih

## 官方出品的执行计划建议

PostgreSQL 在它整个历史里都拒绝查询 hint。新的 [`pg_plan_advice`](https://www.postgresql.org/docs/19/pgplanadvice.html) 模块是一个折中：不是覆盖 planner 的 hint，而是让你**记录**下当前计划，然后约束 planner 去匹配它。

它是一个可加载模块（loadable module）而不是扩展，所以用 `LOAD` 加载它（或加入 `shared_preload_libraries`），然后 `EXPLAIN` 就多出一个 `PLAN_ADVICE` 选项：

```
EXPLAIN (COSTS OFF, PLAN_ADVICE)
SELECT * FROM fact f JOIN dim d ON f.dim_id = d.id;
```

```
┌────────────────────────────────┐
│           QUERY PLAN           │
├────────────────────────────────┤
│ Hash Join                      │
│   Hash Cond: (f.dim_id = d.id) │
│   ->  Seq Scan on fact f       │
│   ->  Hash                     │
│         ->  Seq Scan on dim d  │
│ Generated Plan Advice:         │
│   JOIN_ORDER(f d)              │
│   HASH_JOIN(d)                 │
│   SEQ_SCAN(f d)                │
│   NO_GATHER(f d)               │
└────────────────────────────────┘
(10 rows)
```

那个区块就是用一门小小的 advice 语言写出来的计划：从 `f` 驱动，把 `d` join 进来，`d` 在内侧做 hash join，走顺序扫描，不用并行。把这样的字符串送回 `pg_plan_advice.advice`，planner 就会被约束去匹配它。通常你只保留真正在意的部分：

```
SET pg_plan_advice.advice = 'JOIN_ORDER(d f) NESTED_LOOP_PLAIN(f) INDEX_SCAN(f fact_dim_id_idx)';

EXPLAIN (COSTS OFF)
SELECT * FROM fact f JOIN dim d ON f.dim_id = d.id;
```

```
SET
┌──────────────────────────────────────────────────┐
│                    QUERY PLAN                    │
├──────────────────────────────────────────────────┤
│ Nested Loop                                      │
│   ->  Seq Scan on dim d                          │
│   ->  Index Scan using fact_dim_id_idx on fact f │
│         Index Cond: (dim_id = d.id)              │
│ Supplied Plan Advice:                            │
│   INDEX_SCAN(f fact_dim_id_idx) /* matched */    │
│   JOIN_ORDER(d f) /* matched */                  │
│   NESTED_LOOP_PLAIN(f) /* matched */             │
└──────────────────────────────────────────────────┘
(8 rows)
```

计划翻转成由 `dim` 驱动的 nested loop，并且每一条建议都报 `/* matched */`。这个反馈是这个设计最棒的部分：不适用的建议会明说，而不是悄悄什么都不做。如果你要求不可能的事，它会告诉你，还会给出一个标记 `Disabled: true` 的计划：

```
-- x is not in the query at all.
SET pg_plan_advice.advice = 'JOIN_ORDER(x f d)';

EXPLAIN (COSTS OFF)
SELECT * FROM fact f JOIN dim d ON f.dim_id = d.id;
```

```
SET
┌──────────────────────────────────────────────────┐
│                    QUERY PLAN                    │
├──────────────────────────────────────────────────┤
│ Nested Loop                                      │
│   Disabled: true                                 │
│   ->  Seq Scan on dim d                          │
│   ->  Index Scan using fact_dim_id_idx on fact f │
│         Index Cond: (dim_id = d.id)              │
│ Supplied Plan Advice:                            │
│   JOIN_ORDER(x f d) /* partially matched */      │
└──────────────────────────────────────────────────┘
(7 rows)
```

从机制上说，advice 从不**新增**计划；它只会删掉 planner 本来会考虑的候选。所以你永远无法强制出一个 planner 认为非法的计划，而不可能的建议会退化成「糟糕但正确」的计划，而不是报错。

配套的 [`pg_stash_advice`](https://www.postgresql.org/docs/19/pgstashadvice.html) 扩展让这件事变得可运维：它按 query ID 保存 advice 并自动应用，于是你不必从应用里 `SET` 任何东西。

- 𝗗 [pg\_plan\_advice](https://www.postgresql.org/docs/19/pgplanadvice.html)、[pg\_stash\_advice](https://www.postgresql.org/docs/19/pgstashadvice.html)
- 𝗖 [5883ff3](https://github.com/postgres/postgres/commit/5883ff30b)、[6455e55](https://github.com/postgres/postgres/commit/6455e55b0)、[e8ec19a](https://github.com/postgres/postgres/commit/e8ec19aa3)、[c10edb1](https://github.com/postgres/postgres/commit/c10edb102)
- 𝗔 Robert Haas、Lukas Fittl

## 先聚合再 join

也叫 eager aggregation。当你按 join 一侧的某列分组时，planner 现在可以把一个部分聚合**推到 join 下面**，缩小 join 需要处理的行数，然后在上面做 finalize。

```
EXPLAIN (COSTS OFF)
SELECT d.label, count(*)
FROM orders o JOIN dim d ON o.dim_id = d.id
GROUP BY d.label;
```

```
┌──────────────────────────────────────────────┐
│                  QUERY PLAN                  │
├──────────────────────────────────────────────┤
│ Finalize GroupAggregate                      │
│   Group Key: d.label                         │
│   ->  Sort                                   │
│         Sort Key: d.label                    │
│         ->  Hash Join                        │
│               Hash Cond: (o.dim_id = d.id)   │
│               ->  Partial HashAggregate      │
│                     Group Key: o.dim_id      │
│                     ->  Seq Scan on orders o │
│               ->  Hash                       │
│                     ->  Seq Scan on dim d    │
└──────────────────────────────────────────────┘
(11 rows)
```

`orders` 有 100,000 行，分布在 100 个不同的 `dim_id` 值上。`Partial HashAggregate` 在 join **之前**把它们收成 100 行，于是 hash join 处理 100 行而不是 100,000 行。在 PostgreSQL 18 上，同样的查询只在顶层聚合：

```
┌──────────────────────────────────────┐
│              QUERY PLAN              │
├──────────────────────────────────────┤
│ HashAggregate                        │
│   Group Key: d.label                 │
│   ->  Hash Join                      │
│         Hash Cond: (o.dim_id = d.id) │
│         ->  Seq Scan on orders o     │
│         ->  Hash                     │
│               ->  Seq Scan on dim d  │
└──────────────────────────────────────┘
(7 rows)
```

这是基于代价的，所以 planner 只在预聚合预期能回本时才做。收益的大小随分组把输入收缩多少而变。它有自己的开关 `enable_eager_aggregate`，默认 `on`；设成 `off` 就取回 PostgreSQL 18 的计划，这也是快速检查它到底帮助还是伤害某个查询的办法。

- 𝗗 [enable\_eager\_aggregate](https://www.postgresql.org/docs/19/runtime-config-query.html)
- 𝗖 [8e11859](https://github.com/postgres/postgres/commit/8e1185910)、[bd94845](https://github.com/postgres/postgres/commit/bd94845e8)、[3a08a2a](https://github.com/postgres/postgres/commit/3a08a2a8b)
- 𝗔 Richard Guo、Antonin Houska

## NOT IN 终于变成 anti-join

`NOT IN (subquery)` 一直是性能陷阱。因为 SQL 的三值逻辑会让子查询可能产出 NULL 时的 `NOT IN` 行为诡异，planner 拒绝把它变成 anti-join，而是退化成 hashed subplan。

PostgreSQL 19 在能证明的时候把 NULL 情形排除掉。两列都带 `NOT NULL`：

```
EXPLAIN (COSTS OFF)
SELECT * FROM orders WHERE id NOT IN (SELECT id FROM cancelled);
```

```
┌─────────────────────────────────────────┐
│               QUERY PLAN                │
├─────────────────────────────────────────┤
│ Hash Anti Join                          │
│   Hash Cond: (orders.id = cancelled.id) │
│   ->  Seq Scan on orders                │
│   ->  Hash                              │
│         ->  Seq Scan on cancelled       │
└─────────────────────────────────────────┘
(5 rows)
```

PostgreSQL 18 对同一查询产出的是这个：

```
┌──────────────────────────────────────────────────────┐
│                      QUERY PLAN                      │
├──────────────────────────────────────────────────────┤
│ Seq Scan on orders                                   │
│   Filter: (NOT (ANY (id = (hashed SubPlan 1).col1))) │
│   SubPlan 1                                          │
│     ->  Seq Scan on cancelled                        │
└──────────────────────────────────────────────────────┘
(4 rows)
```

关键在前提条件：外层表达式与子查询输出**两者**都必须可证明非空，实践中就是 `NOT NULL` 列。去掉约束，你就退回 subplan——这也算是「能声明 `NOT NULL` 就声明」的一个不错的论据。

随之还有两个小的优化器改动：更多 `LEFT JOIN ... WHERE right.col IS NULL` 模式现在会变成 anti-join；常量折叠器会在输入不可能为 NULL 时，把 `IS [NOT] DISTINCT FROM` 化简成普通操作符：

```
EXPLAIN (COSTS OFF)
SELECT * FROM cancelled WHERE id IS DISTINCT FROM 42;
```

```
┌───────────────────────┐
│      QUERY PLAN       │
├───────────────────────┤
│ Seq Scan on cancelled │
│   Filter: (id <> 42)  │
└───────────────────────┘
(2 rows)
```

在 18 上 filter 保持为 `(id IS DISTINCT FROM 42)`，那样既用不了索引，也用不了普通操作符的统计信息。现在它就是普通的 `<>`。

- 𝗗 [Release notes: Optimizer](https://www.postgresql.org/docs/19/release-19.html#RELEASE-19-OPTIMIZER)
- 𝗖 [383eb21](https://github.com/postgres/postgres/commit/383eb21eb)、[cf74558](https://github.com/postgres/postgres/commit/cf74558fe)、[0a37961](https://github.com/postgres/postgres/commit/0a3796125)
- 𝗔 Richard Guo、Tender Wang

## EXPLAIN 知道得更多

[`EXPLAIN`](https://www.postgresql.org/docs/19/sql-explain.html) 里有三个值得知道的新增项。

最大的一个是新的 **`IO`** 选项，它报告异步 I/O 实际做了什么。PostgreSQL 18 引入了 AIO；现在你能看见它了。下面那张表扫描时还有一部分仍在 shared buffers 里，所以只有一部分来自磁盘；新的计数器描述的就是那一部分：

```
EXPLAIN (ANALYZE, IO, COSTS OFF, TIMING OFF, SUMMARY OFF)
SELECT count(*) FROM io_demo;
```

```
┌─────────────────────────────────────────────────────────────────┐
│                           QUERY PLAN                            │
├─────────────────────────────────────────────────────────────────┤
│ Aggregate (actual rows=1.00 loops=1)                            │
│   Buffers: shared hit=2048 read=320 dirtied=320 written=1       │
│   ->  Seq Scan on io_demo (actual rows=120000.00 loops=1)       │
│         Prefetch: avg=11.35 max=64 capacity=204                 │
│         I/O: count=24 waits=6 size=13.33 in-progress=2.33       │
│         Buffers: shared hit=2048 read=320 dirtied=320 written=1 │
│ Planning:                                                       │
│   Buffers: shared hit=9                                         │
└─────────────────────────────────────────────────────────────────┘
(8 rows)
```

多了两行。`Prefetch` 描述读流往前看多远（`avg` 与 `max` 是块数，`capacity` 是 204）。`I/O` 描述读取本身：24 次 I/O 操作，平均每次 13.33 个块，其中 6 次扫描不得不真正**等待**；其余的在需要时已经完成了。

这是本文唯一一个输出不固定的示例：`avg`、`waits` 与 `in-progress` 取决于内核返回读取有多快，而一切都取决于表恰好在缓存里有多少，所以你自己跑的时候数字会不同。把缓存完全预热，`I/O` 那一行就消失了，因为没有任何 I/O 可报。

`auto_explain` 通过 `auto_explain.log_io` 拿到同样的东西。

第二，**Memoize 现在会解释自己**。过去一个 Memoize 节点不会告诉你 planner 为什么选它：

```
SET enable_hashjoin = off;
SET enable_mergejoin = off;

EXPLAIN SELECT * FROM orders o JOIN dim d ON o.dim_id = d.id;
```

```
SET
SET
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                     QUERY PLAN                                      │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ Nested Loop  (cost=0.15..3944.45 rows=100000 width=15)                              │
│   ->  Seq Scan on orders o  (cost=0.00..1443.00 rows=100000 width=8)                │
│   ->  Memoize  (cost=0.15..0.17 rows=1 width=7)                                     │
│         Cache Key: o.dim_id                                                         │
│         Cache Mode: logical                                                         │
│         Estimates: capacity=100 distinct keys=100 lookups=100000 hit percent=99.90% │
│         ->  Index Scan using dim_pkey on dim d  (cost=0.14..0.16 rows=1 width=7)    │
│               Index Cond: (id = o.dim_id)                                           │
└─────────────────────────────────────────────────────────────────────────────────────┘
(8 rows)
```

`Estimates:` 那一行是新的。它显示 planner 预期 100 个不同 key、100,000 次查找、99.9% 的命中率，这正是 Memoize 胜出的原因。当 Memoize 节点在生产里表现不佳时，你现在可以把那个估计放到 `EXPLAIN ANALYZE` 报告的 `Hits`/`Misses` 旁边对比，判断是 planner 猜错了，还是数据在它脚下变了。

第三，`EXPLAIN (ANALYZE, WAL)` 现在把多少 WAL 字节花在 full-page images 上单独列出来，即在已有的 `fpi` 计数旁边给出 `fpi bytes`。检查点刚过时，整页写往往是 WAL 体积的大头，而以前你只能看到次数、看不到大小。

- 𝗗 [EXPLAIN](https://www.postgresql.org/docs/19/sql-explain.html)
- 𝗖 [681daed](https://github.com/postgres/postgres/commit/681daed93)、[3b1117d](https://github.com/postgres/postgres/commit/3b1117d6e)、[e157fe6](https://github.com/postgres/postgres/commit/e157fe6f7)、[4bc62b8](https://github.com/postgres/postgres/commit/4bc62b868)、[5ab0b6a](https://github.com/postgres/postgres/commit/5ab0b6a24)
- 𝗔 Tomas Vondra、Ilia Evdokimov、Lukas Fittl、Shinya Kato

## COPY 长大了

[`COPY`](https://www.postgresql.org/docs/19/sql-copy.html) 有四个彼此独立的改进，合起来覆盖了人们转而写脚本的大部分理由。

`COPY TO` 可以输出 **JSON**，每行一个对象：

```
COPY employee TO STDOUT WITH (FORMAT json);
```

```
{"id":1,"name":"Ada","dept":"eng"}
{"id":2,"name":"Bo","dept":"ops"}
```

这就是 JSON Lines，正是大多数日志与分析流水线想要的。如果你需要一个合法的 JSON 文档，`FORCE_ARRAY` 会把它包起来：

```
COPY employee TO STDOUT WITH (FORMAT json, FORCE_ARRAY true);
```

```
[
 {"id":1,"name":"Ada","dept":"eng"}
,{"id":2,"name":"Bo","dept":"ops"}
]
```

在输入侧，`HEADER` 现在接受一个数字，所以带多行前导的文件不再需要预处理；`ON_ERROR set_null` 把解析不了的值变成 NULL，而不是中止整个加载。两者一起用：

```
COPY reading FROM STDIN WITH (FORMAT csv, HEADER 2, ON_ERROR set_null);
id,val
(units: celsius)
1,10
2,oops
3,30
\.

SELECT * FROM reading ORDER BY id;
```

```
NOTICE:  in 1 row, columns were set to null due to data type incompatibility
COPY 3
┌────┬─────┐
│ id │ val │
├────┼─────┤
│  1 │  10 │
│  2 │     │
│  3 │  30 │
└────┴─────┘
(3 rows)
```

两行表头被跳过，`oops` 悄悄变成 NULL，而 NOTICE 告诉你有多少个值受影响，所以失败不会无声无息。这跟 PostgreSQL 17 的 `ON_ERROR ignore` 正好搭配，后者丢掉整行而不是只丢坏列。

第四：`COPY TO` 终于直接接受**分区表**了。以前你得写 `COPY (SELECT * FROM t) TO ...`，因为 `COPY t TO` 只读你点名的那一个关系。附带的好处是，这也让逻辑复制的初始表同步变快了。

- 𝗗 [COPY](https://www.postgresql.org/docs/19/sql-copy.html)
- 𝗖 [7dadd38](https://github.com/postgres/postgres/commit/7dadd38cd)、[4c0390a](https://github.com/postgres/postgres/commit/4c0390ac5)、[bc2f348](https://github.com/postgres/postgres/commit/bc2f348e8)、[2a525cc](https://github.com/postgres/postgres/commit/2a525cc97)、[4bea91f](https://github.com/postgres/postgres/commit/4bea91f21)
- 𝗔 Joe Conway、Jian He、Andrew Dunstan、Shinya Kato、Fujii Masao、Kirill Reshke、Ajin Cherian

## 带空洞的 range 减法

range 上的 `-` 操作符一直有个尴尬的限制：如果结果中间会有洞，它会报错，因为单个 range 表达不了两段不相连的部分。新的 `range_minus_multi()` 返回 range 的**集合**：

```
-- Subtract a hole out of the middle of a range.
SELECT range_minus_multi('[1,20)'::int4range, '[5,10)'::int4range);
```

```
┌───────────────────┐
│ range_minus_multi │
├───────────────────┤
│ [1,5)             │
│ [10,20)           │
└───────────────────┘
(2 rows)
```

在 PostgreSQL 18 上，`'[1,20)'::int4range - '[5,10)'::int4range` 会报 `result of range difference would not be contiguous`。也有 multirange 版本，把各段收进一个值：

```
SELECT multirange_minus_multi(
    '{[1,20)}'::int4multirange,
    '{[5,10)}'::int4multirange
);
```

```
┌────────────────────────┐
│ multirange_minus_multi │
├────────────────────────┤
│ {[1,5),[10,20)}        │
└────────────────────────┘
(1 row)
```

在任何计算可用性的地方都有用：从营业时间里减去已预订时段，拿回那些空隙。

- 𝗗 [Range Functions](https://www.postgresql.org/docs/19/functions-range.html)
- 𝗖 [5eed8ce](https://github.com/postgres/postgres/commit/5eed8ce50)
- 𝗔 Paul A. Jungwirth

## 更多 jsonpath 字符串方法

`jsonpath` 新增了八个与 SQL 对应物一致的字符串方法：`ltrim()`、`rtrim()`、`btrim()`、`lower()`、`upper()`、`initcap()`、`replace()` 与 `split_part()`。它们可以链式调用，所以你可以直接在 path 表达式里清洗值，而不必先展开：

```
SELECT jsonb_path_query_array('["  ada ", "bo smith"]', '$[*].btrim().initcap()');
SELECT jsonb_path_query('"eng-backend-team"', '$.split_part("-", 2)');
SELECT jsonb_path_query('"hello world"', '$.replace("world", "postgres")');
```

```
┌────────────────────────┐
│ jsonb_path_query_array │
├────────────────────────┤
│ ["Ada", "Bo Smith"]    │
└────────────────────────┘
(1 row)

┌──────────────────┐
│ jsonb_path_query │
├──────────────────┤
│ "backend"        │
└──────────────────┘
(1 row)

┌──────────────────┐
│ jsonb_path_query │
├──────────────────┤
│ "hello postgres" │
└──────────────────┘
(1 row)
```

八个都是 immutable 的，与它们对应的 SQL 函数一样，这意味着它们可以用在表达式索引里。

- 𝗗 [JSON Functions](https://www.postgresql.org/docs/19/functions-json.html)
- 𝗖 [bd4f879](https://github.com/postgres/postgres/commit/bd4f879a9)
- 𝗔 Florents Tselai、David E. Wheeler

## base64url 与 base32hex

`encode()` 与 `decode()` 又学了两个字母表。`base64url` 是 [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648.html) 里 URL 安全的变体：用 `-` 与 `_` 取代 `+` 与 `/`，无填充，所以放进 URL 与 JWT 都不需要后处理：

```
SELECT encode('\xfbff'::bytea, 'base64')    AS base64,
       encode('\xfbff'::bytea, 'base64url') AS base64url;

SELECT encode('\xdeadbeef'::bytea, 'base32hex') AS base32hex;
SELECT decode('-_8', 'base64url') AS round_trip;
```

```
┌────────┬───────────┐
│ base64 │ base64url │
├────────┼───────────┤
│ +/8=   │ -_8       │
└────────┴───────────┘
(1 row)

┌───────────┐
│ base32hex │
├───────────┤
│ RQMRTRO=  │
└───────────┘
(1 row)

┌────────────┐
│ round_trip │
├────────────┤
│ \xfbff     │
└────────────┘
(1 row)
```

`base32hex` 更有意思：与普通 base32 不同，它的字母表（`0-9`、`A-V`）保留了被编码字节的排序顺序，这让它成为一种紧凑且可排序的编码，适合 UUID 这类东西。文档明确指出了一个注意事项：这种顺序只在**按字节**的 collation 下成立。用自然语言 collation 去排序编码后的文本，这个保证就没了，所以依赖它时请用 `COLLATE "C"`。

- 𝗗 [Binary String Functions](https://www.postgresql.org/docs/19/functions-binarystring.html)
- 𝗖 [497c117](https://github.com/postgres/postgres/commit/497c1170c)、[e752a2c](https://github.com/postgres/postgres/commit/e752a2ccc)、[e1d9171](https://github.com/postgres/postgres/commit/e1d917182)
- 𝗔 Andrey Borodin、Aleksander Alekseev、Florents Tselai

## 其他值得注意的改动

- **CHECK 约束可以「不强制」。** `ALTER TABLE ... ALTER CONSTRAINT ... NOT ENFORCED` 现在覆盖 CHECK，而不只是外键，所以你可以先把它退役一会儿，等加载完别扭的数据再恢复。重新启用会重新校验整张表，任何违规行都会让它失败。
- **`GRANT ... GRANTED BY`** 记录另一个角色为授权者，这很重要，因为回收权限取决于是谁授权的。`GRANT SELECT ON report TO intern GRANTED BY boss` 记录成 `intern=r/boss`，但 `boss` 必须已经持有 `WITH GRANT OPTION` 的那个权限。
- **`error_on_null()`** 返回它的参数或者报错，这是 `coalesce()` 表达不了的断言：`error_on_null(NULL::int)` 会以 `null value not allowed` 失败。
- **`WAIT FOR`** 阻塞直到某个 standby 重放到指定 LSN：`WAIT FOR LSN '0/1000000' WITH (TIMEOUT '100ms')`。这就是副本上的 read-your-writes。默认的 `standby_replay` 模式只在恢复中可用，所以在 primary 上它会以 `recovery is not in progress` 失败。
- **`CHECKPOINT` 接受选项。** 在 `CHECKPOINT (MODE SPREAD, FLUSH_UNLOGGED)` 中，`SPREAD` 像计划内检查点那样限流，而不是尽快刷盘（`FAST` 是默认）。
- **`bytea` ↔ `uuid` 转换**现在直接可用，不用再折腾 `encode()`/`replace()`。另外还有 `tid_block()` 与 `tid_offset()`，从 `ctid` 里取出页号与行指针。
- **把角色与数据库变成 DDL。** `pg_get_role_ddl()`、`pg_get_database_ddl()` 与 `pg_get_tablespace_ddl()` 像 `pg_get_viewdef()` 对视图那样重建定义，于是恢复一个角色不再需要 `pg_dumpall --roles-only`。每个属性都被写出来，包括 `NOSUPERUSER` 这类否定属性；密码永远不会。
- **面向日期与时间戳的 `random(min, max)`。** PostgreSQL 17 的有界 `random()` 新增了 `date`、`timestamp` 与 `timestamptz` 版本，测试数据一行搞定。
- **`oid8`**，一个 64 位无符号标识符类型。主要是为未来的 catalog 工作做铺垫，但可用：`'18446744073709551615'::oid8` 在 `bigint` 溢出的地方能工作。
- **publication 有了两种新形状**：`FOR ALL TABLES EXCEPT (TABLE a, TABLE b)` 与 `FOR ALL SEQUENCES`。
- **逻辑复制会复制序列值**，通过 `CREATE SUBSCRIPTION`、`REFRESH PUBLICATION` 或新的 `REFRESH SEQUENCES`。它也不再事先要求 `wal_level = logical`：`replica` 就够，解码会在需要时启用，只读的 `effective_wal_level` 告诉你当前实际生效的是什么。
- **`log_min_messages` 可以按进程类型设置**：`SET log_min_messages = 'warning, autovacuum:debug1'`。必须给一个裸的默认级别，否则会以 `Default log level was not defined` 失败。
- **全文检索新增波兰语与世界语词干器**，荷兰语的也更新了；旧荷兰语词干器仍可通过 `dutch_porter` 使用。
- **Unicode 17。** `unicode_version()` 现在报 `17.0`，PostgreSQL 18 认为未分配的大约 4,800 个码点在 19 里已被分配，如果你用 `unicode_assigned()` 做校验，这一点有影响。`icu_unicode_version()` 没有跟着动，所以 ICU 与内置 provider 可能对一个全新字符的判断不一致。
- **列表型设置可以用 `NULL` 清空。** `SET search_path = NULL` 现在表示「空列表」，而以前这种写法根本不存在。

性能和运维方面：

- **外键检查有了快路径**，按 [beta 1 公告](https://www.postgresql.org/about/news/postgresql-19-beta-1-released-3313/)的说法，在有外键的表上插入性能最多提升 2 倍。
- **读操作现在也维护 visibility map。** on-access pruning 在顺序扫描、TID range 扫描、sample 扫描与 bitmap heap 扫描以及索引扫描的 heap 侧都会置 all-visible 位，而不只是在 `VACUUM` 与 `COPY ... FREEZE` 里。在一张刚加载完的 256 页表上，一句平淡的 `SELECT count(*)` 就把 221 页标记为 all-visible，而 PostgreSQL 18 上一页都没置。
- **`LISTEN`/`NOTIFY` 扩展到大量 channel。** 共享的 channel map 让 `NOTIFY` 只唤醒监听该 channel 的后端，而不是大多数后端。
- **更多增量排序。** `Append` 与 `MergeAppend` 现在会考虑显式增量排序，这主要帮助那些 `ORDER BY` 被索引部分满足的分区表。
- **服务端 SNI。** 新的 `pg_hosts.conf`（由 `hosts_file` 设置定位）把主机名映射到证书/密钥对，于是一台服务器可以按请求的主机名出示不同的 TLS 证书。
- **新的监控视图。** `pg_stat_lock` 报告按锁类型分的等待与等待时间；`pg_stat_recovery` 暴露重放进度、暂停状态以及是否触发了提升。许多已有视图新增了 `stats_reset` 列，`pg_stat_progress_vacuum`/`pg_stat_progress_analyze` 新增了 `started_by`，于是你能分清是 autovacuum 还是手动跑的。
- **`CREATE SUBSCRIPTION ... SERVER`** 从一个 `postgres_fdw` foreign server 与 user mapping 取连接细节，而不是内联连接字符串，从而把凭据挡在 subscription 之外。
- **`postgres_fdw` 下推得更多。** 预备语句里的数组比较现在会下推；新的 `import_stats` 选项让 `ANALYZE` 导入远端统计信息，而不是把行拖过网络。默认关闭，且在 beta 3 里拼写作 `restore_stats`。
- **PL/Python 可以写事件触发器**，以前这需要 PL/pgSQL 或 C。

## 值得知道的不兼容

PostgreSQL 19 改了一批默认值，也移除了一些旧行为。完整清单在[迁移章节](https://www.postgresql.org/docs/19/release-19.html#RELEASE-19-MIGRATION)；下面这些是最可能让你措手不及的：

- **JIT 默认关闭。** 决定何时 JIT 的代价模型不可靠，而一个糟糕的决定很贵。如果你的分析查询受益于 JIT，现在得刻意打开。
- **TOAST 压缩在服务器带 `--with-lz4` 编译时默认为 `lz4`**；否则仍用 `pglz`。已有数据不会被重新压缩，只影响新存的值。
- **`max_locks_per_transaction` 翻倍到 128**——这不是容量增加。锁表的共享内存记账方式变了（见下面的隐藏亮点），于是分配变得确定，对同样的设置你会更早撞到上限。commit 里的经验法则是：如果你曾经调过它，把你的值翻倍。
- **`log_lock_waits` 默认开启**，所以超过 `deadlock_timeout` 的等待会被记录，除非你关掉。
- **`standard_conforming_strings` 强制开启**，`escape_string_warning` 被移除。用它关闭时由 19 之前的 `pg_dump` 导出的 dump 无法加载进 19 服务器；请用更新的工具重新 dump。
- **RADIUS 认证被移除。** 它一直只在 UDP 上工作，而那无法保证安全。没有可直接替换的方案，所以请规划迁到 LDAP、OAuth 或证书。
- **MD5 密码认证在每次成功时都会告警。** `md5_password_warnings` 并不新（18 加了它，用于在**设置**密码时告警）；19 把它复用于登录，这是通往 [`scram-sha-256`](https://www.postgresql.org/docs/19/auth-password.html)（取代它的挑战-响应方案，[RFC 7677](https://datatracker.ietf.org/doc/html/rfc7677)）的下一步提醒。相关：`password_expiration_warning_threshold`（默认 7 天）会在密码过期前告警。
- **`json_array()` 作用于空子查询返回 `[]`**，而不是 NULL。
- **内置的 GiST `inet_ops` 现在是 `inet`/`cidr` 的默认 opclass**，取代了 `btree_gist` 的 `gist_inet_ops` 与 `gist_cidr_ops`——后者可能漏掉本该返回的行。`pg_upgrade` 会拒绝带有基于旧 opclass 索引的集群，而 reindex 帮不上忙：必须先在 `inet_ops` 上 drop 再重建。它同样会拒绝 `MULE_INTERNAL` 编码（已移除）以及数据库、角色或表空间名里的回车或换行（现在不允许）。
- **`pg_stat_subscription_stats.sync_error_count` 改名为** `sync_table_error_count`，因为序列同步错误现在单独统计。`BUFFERPIN` 等待事件类型改名为 `BUFFER`。

## 工具

一堆客户端与工具改进：

- **`psql` 可以按你的喜好显示布尔值**：`\pset display_true yes` 与 `\pset display_false no`，取代简洁的 `t`/`f`。
- **两个新的提示符转义。** `%S` 显示当前 `search_path`（需要 18 或更新的服务器），`%i` 显示你是否在 hot standby 上——防止写错主机的良好护栏。
- **`\dRp+`、`\dRs+` 与 `\dX+` 会显示注释**（publication、subscription 与 extended statistics），另外还有一大批 tab 补全改进，包括 `FOR PORTION OF` 的补全。
- **`vacuumdb --dry-run`** 打印它将要执行的命令而不是执行。另外，`--analyze-only` 与 `--analyze-in-stages` 不再跳过分区表。
- **`pgbench --continue-on-error`** 在 SQL 出错后继续跑，而不是中止客户端，这让基准测试那些预期会有冲突的负载轻松多了。
- **`pg_test_timing` 以纳秒报告**而不是微秒，并在直方图旁边加了一份精确数值的表格（可选的 `--cutoff`）。新的 `timing_clock_source` 设置在 x86 上可以直接选 TSC，让 `EXPLAIN (ANALYZE, TIMING)` 更便宜。
- **`pg_waldump` 与 `pg_verifybackup` 可以从 tar 归档里读 WAL**，于是你不必先解包备份才能检查。
- **`pg_upgrade` 在很多 large object 时快得多**，这正是过去让某些升级耗时数小时的病态情形。它也能处理存放在 `PGDATA` 里的非默认表空间，而不是报错。
- **`pg_dump` 可以导出可恢复的 extended statistics**，于是恢复后的数据库不会一开始就缺少 `CREATE STATISTICS` 对象。
- **「Grease 模式」在 beta 期间跑过，然后就停了。** libpq 新增了若干刻意触发未知参数处理的协议参数，用来揪出那些误处理协议扩展的代理与驱动。它在 19 beta 期间是激活的，从正式版起**不会**再发送，但参数保留位会留给未来使用。如果你维护连接池或 wire protocol 驱动，这是你应该拿来测试的版本。

## 隐藏亮点

上面的一切都来自 release notes。那些注释是刻意精选的：PostgreSQL 18.0 到 19 稳定分支之间有大约 3,400 个 commit 落地，而一份把所有都列出来的 release note 毫无用处。但有些没进清单的改动仍然有趣，所以这里挑几个值得知道的：

- **你终于能查是谁杀了你的后端。** 当一个会话被 `pg_terminate_backend()` 或外部 `SIGTERM` 终止时，服务器日志现在会附上 `DETAIL: Signal sent by PID 142, UID 999.`。它用的是 `errdetail_log()`，所以进日志而不是发给客户端，并且需要 `SA_SIGINFO`（Linux、FreeBSD、多数现代 Unix）。后续工作重做了信号处理，把 `pg_signal_info` 结构体传进每个 handler，而不是把发送者塞进全局变量。
  𝗖 [55890a9](https://github.com/postgres/postgres/commit/55890a91945)、[3e2a149](https://github.com/postgres/postgres/commit/3e2a1496bae) • 𝗔 Jakub Wartak、Andrew Dunstan
- **一次安静的共享内存分配重写。** release notes 记录的是用户可见的那部分，即新的 `ShmemRequestStruct()` API。在它背后，Heikki Linnakangas 基本把每个子系统都转了过去：buffer manager、AIO、SLRU、`lwlock.c`、`predicate.c`、`pg_stat_statements`。那些凑数的余量也去掉了——锁管理器哈希表估计里 10% 的「安全边际」，`predicate.c` 里一个假想的——这正是 `max_locks_per_transaction` 的默认值不得不翻倍的原因。commit 说得很直白：分配变得确定，「但这也意味着你经常会比过去更早撞到某个上限」。
  𝗖 [283e823](https://github.com/postgres/postgres/commit/283e823f9)、[a4b6139](https://github.com/postgres/postgres/commit/a4b6139dcce)、[9b5acad](https://github.com/postgres/postgres/commit/9b5acad3f40)、[3e854d2](https://github.com/postgres/postgres/commit/3e854d2ff1a)、[79534f9](https://github.com/postgres/postgres/commit/79534f906)
- **EXPLAIN 会告诉你一个 `Result` 节点替换了什么。** 一个在计划期就被证明为空的计划，过去会坍缩成一个裸 `Result` 加 `One-Time Filter: false`，丢掉它所代表的关系的一切痕迹。现在它会说 `Replaces: Scan on w`，于是「我的表为什么在这个计划里不见了」变得可回答。
  𝗖 [f2bae51](https://github.com/postgres/postgres/commit/f2bae51dfd5)
- **CI 从 Cirrus CI 搬到了 GitHub Actions。** 不是数据库改动，但它是未来每个 patch 都要在其上测试的基础设施。Cirrus 支持被直接移除，而不是并行保留。
  𝗖 [9c12606](https://github.com/postgres/postgres/commit/9c126063b19)、[68c8a36](https://github.com/postgres/postgres/commit/68c8a365d4d) • 𝗔 Andres Freund
- **集合返回函数（SRF）不再允许出现在窗口函数的 `OVER` 子句里。** 把 SRF 放那里违背了「窗口函数不改变行数」的原则，还引来了两个 bug 报告（#17502 与 #19535）。与其去定义语义，19 直接把它变成错误；请把 SRF 放到 `LATERAL` 的 `FROM` 子句里。值得一提是因为这是对过去「能跑」的代码的硬错误。
  𝗖 [0c15b71](https://github.com/postgres/postgres/commit/0c15b715c65) • 𝗔 Tom Lane
- **multixact 成员偏移变成 64 位。** 加宽 `MultiXactOffset` 解除了 multixact 成员总数 2^32 的上限，也移除了成员空间回绕，以及因耗尽它而产生的紧急 anti-wraparound freezing；multixact ID 本身仍被限制在 2^31。磁盘格式变了，所以 `pg_upgrade` 会重写 `pg_multixact` 文件。相关：回绕告警阈值从 4,000 万事务移到 1 亿事务。
  𝗖 [bd8d9c9](https://github.com/postgres/postgres/commit/bd8d9c9bd)、[48f11bf](https://github.com/postgres/postgres/commit/48f11bfa0) • 𝗔 Maxim Orlov、Nathan Bossart
- **SIMD 继续扩散。** `COPY FROM` 的文本与 CSV 解析、`hex_encode()`/`hex_decode()`、页校验和（AVX2）、以及 ARM 上的 CRC32C 都转向了向量指令。没有 API 变化；只是批量加载与校验和变快了。
  𝗖 [e0a3a3f](https://github.com/postgres/postgres/commit/e0a3a3fd5)、[ec8719c](https://github.com/postgres/postgres/commit/ec8719ccb)、[5e13b0f](https://github.com/postgres/postgres/commit/5e13b0f24)、[fbc57f2](https://github.com/postgres/postgres/commit/fbc57f2bc)
- **AIX 支持回来了**，它在 PostgreSQL 17 被移除过。IBM 带着 buildfarm 动物站了出来；xlc 与 32 位构建没有回来，所以是仅 gcc、仅 64 位。同时最低 C 版本从 C99 移到 C11，Windows 上的底线变成 Visual Studio 2019，而 MSVC 可以为 AArch64 构建。
  𝗖 [4a1b05c](https://github.com/postgres/postgres/commit/4a1b05caa)、[ecae097](https://github.com/postgres/postgres/commit/ecae09725)、[f5e0186](https://github.com/postgres/postgres/commit/f5e0186f8)、[8fd9bb1](https://github.com/postgres/postgres/commit/8fd9bb1d9)、[a516b3f](https://github.com/postgres/postgres/commit/a516b3f00)

## 最后一点想法

PostgreSQL 19 是一个大版本，而且异常地把「你能**看见**的东西」放在前面。有几个主题很突出：

- **查询语言：** `FOR PORTION OF`、`ON CONFLICT DO SELECT` 与 `IGNORE NULLS` 都是小增量，但每一个都消灭了一个众所周知的变通写法。
- **运维：** `REPACK CONCURRENTLY` 与 autovacuum 优先级都攻击同一个问题——维护过去意味着停机。
- **Planner：** eager aggregation 与 `NOT IN` anti-join 在真实查询上是真实收益，而 `pg_plan_advice` 对一个二十年来一直说「不」给 hint 的项目来说是一次显著的哲学转向。
- **可观测性：** `EXPLAIN (ANALYZE, IO)` 终于让 18 引入的异步 I/O 变得可见，而 Memoize 的估计让你能检查 planner 的推理，而不仅仅是它的结论。

默认值的变化也比往常多。JIT 关闭、TOAST 用 `lz4` 压缩、`log_lock_waits` 开启、`max_locks_per_transaction` 翻倍、RADIUS 移除：请在升级**之前**读[迁移说明](https://www.postgresql.org/docs/19/release-19.html#RELEASE-19-MIGRATION)，而不是之后。

P.S. 好奇我们怎么在大规模下处理时序数据？[VictoriaMetrics](https://github.com/VictoriaMetrics) 是为指标、日志与追踪专门构建的数据库。去逛[我们博客的其余部分](https://victoriametrics.com/blog)，看关于存储引擎、查询性能与大规模可观测性的深挖文章。

> 💡 **译注**：文中反复出现的 **planner（查询规划器）**负责把 SQL 变成执行计划，它的选择是「基于代价（cost-based）」的——而 `pg_plan_advice` 的巧妙之处在于，它不是提供 hint 去**新增**一个计划，而是**剪枝**：只从 planner 本来会考虑的候选里删掉不匹配的那些。这就是为什么「不可能的建议」只会得到一个标记 `Disabled: true` 的正确计划，而不会报错——你永远无法让 planner 执行它认为非法的东西。另外，`REPACK (CONCURRENTLY)` 里的「重放变更」依赖逻辑解码，所以它把 `wal_level` 从 `replica` 提升这件事变成了硬前提，并且会占用 replication slot，这也是新参数 `max_repack_replication_slots` 存在的原因。

- [postgresql](https://victoriametrics.com/blog/tags/postgresql/)
- [postgres](https://victoriametrics.com/blog/tags/postgres/)
- [sql](https://victoriametrics.com/blog/tags/sql/)
- [databases](https://victoriametrics.com/blog/tags/databases/)

---

## 总结

**关键结论**

- 外键检查有了快路径，按 beta 1 公告的说法，在有外键的表上插入性能最多提升 2 倍
- 大于 1 表示它到期了：vacuum_score 为 1.65 意味着它的死元组比触发 vacuum 所需的量还多 65%
- orders 有 100,000 行，分布在 100 个不同的 dim_id 值上

**行文脉络**

- 属性图查询（beta 3 之后被回退）
- 时间段更新与删除
- 能把你「输给」的那行返回的 upsert
- 窗口函数可以跳过 NULL
- REPACK
- 合并与拆分分区（beta 3 之后被回退）
- autovacuum 有了优先级
- 官方出品的执行计划建议

*（本段由正文结构与核心要点自动整理。）*
