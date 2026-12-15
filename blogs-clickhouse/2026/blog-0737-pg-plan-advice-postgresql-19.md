# 提示与陷阱：PG19 中的 pg_plan_advice

> 原文标题：Hints and hazards: pg_plan_advice in PG19
> 原文链接：https://clickhouse.com/blog/pg-plan-advice-postgresql-19
> 发布日期：2026-11-25
> 原文作者：Colton Shepard

---

## 核心要点

- PostgreSQL 19 带来两个新 contrib 模块：[pg_plan_advice](https://www.postgresql.org/docs/19/pgplanadvice.html) 在会话级用 `SET` 指定下一条查询怎么规划，[pg_stash_advice](https://www.postgresql.org/docs/19/pgstashadvice.html) 把同样的提示绑定到 query identifier 上。
- 它们能指定扫描方式、join 顺序、join 方式、并行度、partitionwise join 和 semijoin 唯一性——能力比 `enable_*` 系列开关大得多、也细得多。
- 机制是「排除法」：告诉 planner 不要选你没选中的选项，而不是强制它选中某个选项；因此提示可能被部分或完全忽略，而且**没有任何检查会阻止你给出让性能变差的建议**。
- 实测三个场景：`ORDER BY … LIMIT` 从 1461 ms 降到 9.7 ms；join 顺序错判从 3837 ms 降到 20 ms（约 200 倍）；但数据分布一变，同一条提示会让原本 0.052 ms 的查询变成 368 ms，**慢了 7000 倍**。
- 提示生效时 `EXPLAIN` 会输出 `Supplied Plan Advice: … /* matched */`，但它只表示「被采用了」，不表示「带来了好处」。

## 导读

过去十年里，Postgres 社区最纠结的功能请求之一就是查询提示（query hints）：planner 绝大多数时候判断得很准，但它确实会错，而错误往往没法用调参救回来。PG19 用两个 contrib 模块给出了一种折中实现——`pg_plan_advice` 与 `pg_stash_advice`，它们不改变 SQL 语法，只在会话或 query ID 级别告诉 planner「别选这些选项」。这篇文章是实测报告：作者构造了三个能稳定难住 planner 的场景，逐一对比加提示前后的 `EXPLAIN` 与实际执行时间，最后得出一个很务实的结论——这工具很强，但必须定期复查，否则你今天修好的性能问题会变成明天的性能事故。

---

过去十年里，Postgres 最富争议的功能请求之一就是查询提示。planner 在做出好决策方面表现出色，但它并不总是如此，而查询提示被提议作为填补这一空白的手段。多年来它们一直是其他数据库上的热门功能，有人会说它们对生产使用至关重要，能确保索引被有效利用、查询被合理地规划。虽然 [pg_hint_plan](https://www.postgresql.org/about/news/pg_hint_plan-v160-released-2712/) 已经存在了一段时间，但 Postgres 社区在这个话题上历来存在分歧，普遍共识是：planner 的失败是 bug，应该修掉，而不是绕过。

Postgres 19 带来 2 个新的 contrib 模块，它们合起来提供了「计划提示」的体验，同时不影响所有查询，也不改动 SQL 语法。[pg_plan_advice](https://www.postgresql.org/docs/19/pgplanadvice.html) 在会话级工作，允许你直接 SET 接下来几条查询将如何被规划。这项技术支持相当多的能力：指定扫描方式、join 顺序、join 方式、并行度、partitionwise join，以及 semijoin 唯一性。

配套提供的扩展是 [pg_stash_advice](https://www.postgresql.org/docs/19/pgstashadvice.html)。它的目标是把提示应用到 query identifier 上，而不是某条具体查询——所以你不用 `SET` 来加提示，而是找出某个 query identifier，然后告诉 Postgres 永远只对那条查询应用你的提示。它在影响查询计划方面的能力与 pg_plan_advice 相同，所以本文的大部分内容对它同样适用。

底层机制上，这些扩展的工作方式是告诉 planner：它不应该选中那些你没选的选项。这实际上并不能强迫 Postgres 采用你真正想要的那个计划，所以如果提示没有可行的落地方式，建议会被部分或完全忽略。此外，也没有任何检查来确认建议是好的——planner 会欣然接受那些会主动拖慢查询性能的输入。在实践中，这意味着它和你可能已经用过的、用于强制某些查询计划的 `enable_` 开关有些相似。举个例子，如果你想说服 planner 使用某个索引，下面是你会考虑的旧办法和新办法。它们做的事情类似，但 advice 扩展提供的能力和粒度要大得多：

```sql
SET enable_seqscan = off;
SELECT...;

SET pg_plan_advice.advice = 'INDEX_SCAN(my_table my_table_some_idx)';
SELECT...;
```

> 💡 **译注**：为什么设计成「排除法」而不是「强制法」？因为强制 planner 走某条路径，就等于要求它在统计信息与代价模型之外保证一个它无法验证的计划是可执行的——一旦索引被删、列被改类型，强制提示会直接让查询报错或产出错误结果。排除法保留了 planner 的最终否决权：它只缩小候选空间，仍然由代价模型在剩余选项里挑一个可行的，所以「提示无法落地」时能安全退化为原计划。

## 场景 {#the_scenarios}

我整理了几个你可能想考虑使用 pg_plan_advice 的查询示例，并做了一些测试看看它在实践中效果如何。所有测试都跑在 ClickHouse Managed Postgres 上，机器是 m6gd.xlarge，4 vCPU、16GB 内存、237GB 本地 NVMe 盘。这些测试相当人造，因为 planner 相当聪明，要构造出能稳定让它为难的场景出奇地难。

pg_plan_advice 以 contrib 模块形式发布，所以你大概会想把它加入服务器的 `shared_preload_libraries`，或者采取下面某一步，让它在 PG19 环境里生效：

```sql
-- session-level enablement
LOAD 'pg_plan_advice';

-- if updating PG configs is impractical, this may be a reasonable alternative.
-- keep in mind that this overwrites, so add your existing libraries too
ALTER ROLE <test_role> SET session_preload_libraries = 'pg_plan_advice';
```

本文为了演示用了大量 `SET` 命令。如果你想在生产系统里使用 pg_plan_advice，请注意这些通常应该写成事务内的 `SET LOCAL`，以避免对其他查询产生意料之外的影响。

## 场景 1：`ORDER BY… LIMIT` {#scenario_1_order_by_limit}

planner 通常假设表中的行分布得比较均匀。不幸的是，「ISO 标准用户」并不真实存在，所以大量数据库写入都聚集在一阵阵相关的活动里。这会导致这样一种场景：planner 知道有百分之几的行匹配某个过滤条件，于是开始沿着主键列往下走去找它们，结果在凑够足够多的命中行之前，几乎扫完了整个索引。

```sql
CREATE TABLE events (
  id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  status  text NOT NULL,
  payload text
);
-- let's insert generic background rows here
INSERT INTO events (status, payload)
SELECT 'done', repeat('x', 100) FROM generate_series(1, 10_000_000);

-- now, let's insert the rare rows, all clustered at the end
INSERT INTO events (status, payload)
SELECT 'failed', repeat('x', 100) FROM generate_series(1, 50_000);
CREATE INDEX events_status_idx ON events (status);
VACUUM ANALYZE events;
```

下面是这个场景要用的查询：

```sql
SELECT * FROM events WHERE status = 'failed' ORDER BY id LIMIT 10;
```

跑一下，我们确实得到了一个糟糕的计划。

```shell
Limit  (cost=0.43..66.77 rows=10 width=114) (actual time=1461.915..1461.919 rows=10.00 loops=1)
  Buffers: shared hit=209144
  ->  Index Scan using events_pkey on events  (cost=0.43..388915.84 rows=58625 width=114) (actual time=1461.914..1461.916 rows=10.00 loops=1)
        Filter: (status = 'failed'::text)
        Rows Removed by Filter: 10000000
        Index Searches: 1
        Buffers: shared hit=209144
Planning Time: 0.091 ms
Generated Plan Advice:
  INDEX_SCAN(events public.events_pkey)
  NO_GATHER(events)
Execution Time: 1461.947 ms
```

很好，我们复现了这个失败！索引扫描看起来本该是合理的，代价 66.77 也微不足道：planner 显然以为能立刻找到它需要的 10 行。不幸的是，它不得不先取回并丢弃 10,000,000 行才找到一个有用的结果，这显然比预期慢得多。

你可能也注意到了这段 explain 里的 "Generated Plan Advice" 部分。这是另一个新特性；我们这里用的是 `EXPLAIN (ANALYZE, BUFFERS, PLAN_ADVICE)`。由于我们没有提供 plan advice，这段输出只是展示它实际使用的计划。

我们当然可以靠加一个新索引来解决这个问题，但在野外遇到这类情况时，那并不总是一个好选择——所以我们试试 bitmap heap scan。它的工作方式是先用 bitmap index scan 构建一个候选行位置的位图，再解码位图去取底层数据。它更适合批量操作，所以考虑到索引扫描表现如此不配合，这是个不错的赌注。要真正用上它，我们只需要这么做：

```sql
SET LOCAL pg_plan_advice.advice = 'BITMAP_HEAP_SCAN(events)';
```

新的 EXPLAIN 如下。

```shell
Limit  (cost=89034.29..89035.45 rows=10 width=114) (actual time=7.285..9.655 rows=10.00 loops=1)
  Buffers: shared hit=1009
  ->  Gather Merge  (cost=89034.29..95705.84 rows=57283 width=114) (actual time=7.284..9.653 rows=10.00 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=1009
        ->  Sort  (cost=88034.26..88093.93 rows=23868 width=114) (actual time=4.096..4.098 rows=10.00 loops=3)
              Sort Key: id
              Sort Method: top-N heapsort  Memory: 27kB
              Buffers: shared hit=1009
              Worker 0:  Sort Method: top-N heapsort  Memory: 27kB
              Worker 1:  Sort Method: top-N heapsort  Memory: 27kB
              ->  Parallel Bitmap Heap Scan on events  (cost=498.29..87518.48 rows=23868 width=114) (actual time=0.704..2.586 rows=16666.67 loops=3)
                    Recheck Cond: (status = 'failed'::text)
                    Heap Blocks: exact=464
                    Buffers: shared hit=995
                    Worker 0:  Heap Blocks: exact=224
                    Worker 1:  Heap Blocks: exact=222
                    ->  Bitmap Index Scan on events_status_idx  (cost=0.00..483.96 rows=57284 width=0) (actual time=1.743..1.743 rows=50000.00 loops=1)
                          Index Cond: (status = 'failed'::text)
                          Index Searches: 1
                          Buffers: shared hit=45
Planning Time: 0.104 ms
Supplied Plan Advice:
  BITMAP_HEAP_SCAN(events) /* matched */
Generated Plan Advice:
  BITMAP_HEAP_SCAN(events)
  GATHER_MERGE(events)
Execution Time: 9.687 ms
```

并行让它读起来有点费劲，但有几件事很突出。第一，执行时间降到了 10 ms 以内，说明 bitmap heap scan 确实有帮助。第二，我们现在能在 EXPLAIN 输出底部看到提供的 plan advice，而 `matched` 反馈（没有 failed 标记）清楚表明 planner 确实采用了我们的建议。请注意，这并不必然意味着 planner 从建议中获益了。

## 场景 2：`JOIN` 相关性 {#scenario_2_join_correlation}

JOIN 可能是 planner 复杂度的来源，因为统计信息坚定地是单表粒度的。planner 对「JOIN 表上的过滤条件会剪掉多少行」的预测能力有限，所以在选择率上可能错得离谱。一般来说，它假设不同表上的过滤条件彼此独立——用下面这套设置很容易打破这个假设：

```sql
CREATE TABLE accounts (id int PRIMARY KEY, plan text NOT NULL);
INSERT INTO accounts
SELECT g, CASE WHEN g % 100 = 0 THEN 'enterprise' ELSE 'standard' END
FROM generate_series(1, 1_000_000) g;
CREATE INDEX ON accounts (plan);

CREATE TABLE actions (id bigint PRIMARY KEY, account_id int NOT NULL, kind text NOT NULL, created_at timestamptz NOT NULL);
-- baseline rows
INSERT INTO actions
SELECT g, 1 + (random() * 999999)::int,
       (ARRAY['login','view','edit','sync'])[1 + (g % 4)],
       now() - random() * interval '90 days'
FROM generate_series(1, 10_000_000) g;
-- trial_start rows, randomly spread across non-enterprise accounts
INSERT INTO actions
SELECT 10_000_000 + g,
       (1 + (random() * 999998)::int) / 100 * 100 + 1 + (random() * 98)::int,  -- never a multiple of 100
       'trial_start',
       now() - random() * interval '90 days'
FROM generate_series(1, 500_000) g;
-- a handful of trial_start rows for enterprise accounts, also scattered randomly
INSERT INTO actions
SELECT 20_000_000 + g, 100 * (1 + (random() * 9999)::int), 'trial_start',
       now() - random() * interval '90 days'
FROM generate_series(1, 20) g;

CREATE INDEX actions_created_at_idx   ON actions (created_at);
CREATE INDEX actions_account_kind_idx ON actions (account_id, kind);
CREATE INDEX actions_kind_idx         ON actions (kind);
VACUUM ANALYZE accounts, actions;
```

这是我们的基线查询。它只是一个简单的 join、过滤和 limit：

```sql
SELECT act.*
FROM actions act JOIN accounts a ON a.id = act.account_id
WHERE a.plan = 'enterprise' AND act.kind = 'trial_start'
ORDER BY act.created_at DESC
LIMIT 10;
```

这是我们的第一个计划，planner 帮我们扛下了重活：

```shell
  Limit  (cost=0.86..1017.87 rows=10 width=25) (actual time=742.602..3836.972 rows=10.00 loops=1)
    Buffers: shared hit=4765176
    ->  Nested Loop  (cost=0.86..537793.14 rows=5288 width=25) (actual time=742.602..3836.963 rows=10.00 loops=1)
          Buffers: shared hit=4765176
          ->  Index Scan Backward using actions_created_at_idx on actions act  (cost=0.43..300345.83 rows=513441 width=25) (actual time=0.012..3153.670 rows=190851.00 loops=1)
                Filter: (kind = 'trial_start'::text)
                Rows Removed by Filter: 3800104
                Index Searches: 1
                Buffers: shared hit=4001812
          ->  Index Scan using accounts_pkey on accounts a  (cost=0.42..0.46 rows=1 width=4) (actual time=0.003..0.003 rows=0.00 loops=190851)
                Index Cond: (id = act.account_id)
                Filter: (plan = 'enterprise'::text)
                Rows Removed by Filter: 1
                Index Searches: 190851
                Buffers: shared hit=763364
  Planning:
    Buffers: shared hit=16
  Planning Time: 0.262 ms
  Generated Plan Advice:
    JOIN_ORDER(act a)
    NESTED_LOOP_PLAIN(a)
    INDEX_SCAN(act public.actions_created_at_idx a public.accounts_pkey)
    NO_GATHER(act a)
  Execution Time: 3837.021 ms
```

老实说，这个计划相当糟糕。planner 正确地理解到大约有 50 万行 `trial_start`，并且 1% 的客户是 `enterprise` 客户。然后它把这些数字互相乘起来，于是预测有 5000 行会匹配，而它只需要 10 行。不幸的是，过滤条件并不像它估计的那样独立，50 万行里其实只有 20 行真正具备它要找的值。于是它最终扫描的行数远超预期才拿到结果。你在上面的行数估计里就能看到这一点：planner 预测 5288 行，而我们已知只有 20 行——这正好与那套乘法算出来的结果吻合。

要修这个问题，我们来试着给一点 plan advice。我们希望 join 顺序优先处理 `accounts`，这样就能得到一个选择性高得多的过滤条件来压缩行数。

```sql
SET LOCAL pg_plan_advice.advice = 'JOIN_ORDER(a act)';
```

它给了我们这样的结果：

```shell
  Limit  (cost=16804.99..16806.16 rows=10 width=25) (actual time=17.673..20.267 rows=10.00 loops=1)
    Buffers: shared hit=35486
    ->  Gather Merge  (cost=16804.99..17420.75 rows=5287 width=25) (actual time=17.672..20.264 rows=10.00 loops=1)
          Workers Planned: 2
          Workers Launched: 2
          Buffers: shared hit=35486
          ->  Sort  (cost=15804.97..15810.48 rows=2203 width=25) (actual time=14.854..14.856 rows=5.00 loops=3)
                Sort Key: act.created_at DESC
                Sort Method: quicksort  Memory: 25kB
                Buffers: shared hit=35486
                Worker 0:  Sort Method: quicksort  Memory: 25kB
                Worker 1:  Sort Method: quicksort  Memory: 25kB
                ->  Nested Loop  (cost=90.58..15757.36 rows=2203 width=25) (actual time=2.455..14.835 rows=6.67 loops=3)
                      Buffers: shared hit=35470
                      ->  Parallel Bitmap Heap Scan on accounts a  (cost=90.15..5425.23 rows=4292 width=4) (actual time=0.724..3.204 rows=3333.33 loops=3)
                            Recheck Cond: (plan = 'enterprise'::text)
                            Heap Blocks: exact=1986
                            Buffers: shared hit=5457
                            Worker 0:  Heap Blocks: exact=1713
                            Worker 1:  Heap Blocks: exact=1707
                            ->  Bitmap Index Scan on accounts_plan_idx  (cost=0.00..87.57 rows=10300 width=0) (actual time=1.202..1.202 rows=10000.00 loops=1)
                                  Index Cond: (plan = 'enterprise'::text)
                                  Index Searches: 1
                                  Buffers: shared hit=11
                      ->  Index Scan using actions_account_kind_idx on actions act  (cost=0.43..2.40 rows=1 width=25) (actual time=0.003..0.003 rows=0.00 loops=10000)
                            Index Cond: ((account_id = a.id) AND (kind = 'trial_start'::text))
                            Index Searches: 10000
                            Buffers: shared hit=30013
  Planning:
    Buffers: shared hit=16
  Planning Time: 0.269 ms
  Supplied Plan Advice:
    JOIN_ORDER(a act) /* matched */
  Generated Plan Advice:
    JOIN_ORDER(a act)
    NESTED_LOOP_PLAIN(act)
    BITMAP_HEAP_SCAN(a)
    INDEX_SCAN(act public.actions_account_kind_idx)
    GATHER_MERGE((act a))
  Execution Time: 20.309 ms
```

接近 200 倍的提升，好得有点离谱。通过调整 join 顺序，我们能充分利用 `accounts` 表上匹配 `enterprise` 的行数少得多这一事实，从而大幅削减要扫描的行数。在大多数生产场景下你大概拿不到这么大的加速比，但这个模式确实时不时会出现，有个工具能处理它就非常有价值。

这大概是最适合 plan advice 特性的用例。它很罕见，但处理它并没有太多好的替代方案。我自己遇到过类似挑战大约五六次，虽然都找到了变通办法，但那些办法变得相当 hacky、也很难推理。

> 💡 **译注**：为什么「统计信息是单表的」这件事必然导致这类误判？因为 planner 手里只有每张表的直方图和 ndistinct，没有跨表的联合分布。它唯一能做的就是假设各过滤条件独立，然后把选择率相乘——500,000 × 1% = 5,000。而真实数据里「enterprise 客户几乎不产生 trial_start」这条业务约束，从来没有被采集进统计信息。即使建了多列统计（`CREATE STATISTICS`），也只能覆盖同一张表内的列相关性，跨表的相关性至今没有通用解法，这正是 plan advice 存在的结构性理由。

## 场景 3：处理过期的提示 {#scenario_3_handling_stale_hints}

场景 1 里我们拿到了不错的结果，但如果数据变得没那么「结块」了，而我们的提示还在生效，会怎样？为了测试，我们把每三行设成 failed 状态：

```sql
UPDATE events SET status = 'failed' WHERE id % 3 = 0;
VACUUM ANALYZE events;
```

这意味着我们只需走几行就能拿到想要的结果，所以 planner 的估算应该能给出一个好结果。果然，不带任何提示跑，我们得到：

```shell
Limit  (cost=0.43..1.86 rows=10 width=114) (actual time=0.021..0.031 rows=10.00 loops=1)
  Buffers: shared hit=23
  ->  Index Scan using events_pkey on events  (cost=0.43..497822.11 rows=3496879 width=114) (actual time=0.020..0.029 rows=10.00 loops=1)
        Filter: (status = 'failed'::text)
        Rows Removed by Filter: 20
        Index Searches: 1
        Buffers: shared hit=23
Planning Time: 0.091 ms
Generated Plan Advice:
  INDEX_SCAN(events public.events_pkey)
  NO_GATHER(events)
Execution Time: 0.052 ms
```

这才是我们一开始就想看到的那种结果！现在看看把之前那条「用 bitmap heap scan」的提示留着会怎样：

```shell
Limit  (cost=357696.74..357697.90 rows=10 width=114) (actual time=365.137..368.829 rows=10.00 loops=1)
  Buffers: shared hit=64540
  ->  Gather Merge  (cost=357696.74..764965.92 rows=3496879 width=114) (actual time=365.136..368.826 rows=10.00 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=64540
        ->  Sort  (cost=356696.71..360339.30 rows=1457033 width=114) (actual time=361.889..361.890 rows=7.00 loops=3)
              Sort Key: id
              Sort Method: top-N heapsort  Memory: 27kB
              Buffers: shared hit=64540
              Worker 0:  Sort Method: top-N heapsort  Memory: 27kB
              Worker 1:  Sort Method: top-N heapsort  Memory: 27kB
              ->  Parallel Bitmap Heap Scan on events  (cost=31349.45..325210.75 rows=1457033 width=114) (actual time=102.727..260.178 rows=1127777.67 loops=3)
                    Recheck Cond: (status = 'failed'::text)
                    Rows Removed by Index Recheck: 2
                    Heap Blocks: exact=9604 lossy=10957
                    Buffers: shared hit=64526
                    Worker 0:  Heap Blocks: exact=9577 lossy=11034
                    Worker 1:  Heap Blocks: exact=9675 lossy=10972
                    ->  Bitmap Index Scan on events_status_idx  (cost=0.00..30475.23 rows=3496879 width=0) (actual time=100.233..100.234 rows=3383333.00 loops=1)
                          Index Cond: (status = 'failed'::text)
                          Index Searches: 1
                          Buffers: shared hit=2667
Planning Time: 0.127 ms
Supplied Plan Advice:
  BITMAP_HEAP_SCAN(events) /* matched */
Generated Plan Advice:
  BITMAP_HEAP_SCAN(events)
  GATHER_MERGE(events)
Execution Time: 368.866 ms
```

差了 7,000 倍，而反馈并没有显示有问题，因为它仍然是 `matched`。既然当初误导 planner 的那个人造数据条件已经不存在了，planner 完全有能力做得比我们提示的这个替代方案更好。这很好地提醒我们：所有提示都应该定期检查是否仍然必要——否则，你为性能做的修复反而会导致性能问题。

## 结论 {#conclusion}

我们走过了几个场景，可以清楚看到 `pg_plan_advice` 是个强大但依赖场景的工具。要构造出能稳定迷惑 planner 的场景并不容易，但它们在生成环境里出现得足够频繁，所以有一个工具来应对是值得的。pg_plan_advice 太新了，很难下定论，但基于我在这里展示的内容，我敢打赌下面这套工作流会对你有用：

1. 如果你遇到一条莫名很慢的查询，而调优没能拿到你想要的结果，那么 plan advice 是值得一试的。

2. 如果它有效，那么用 `SET LOCAL` 把它写进事务里是个提升性能的好办法。

    1. 你也可以用 `pg_stash_advice` 把它绑定到 query ID 上。如果这么做，注意它在 HA 故障转移时需要特殊处理，因为它不写 WAL，而且这方面还没有被充分探索。

3. 如果你确实设置了 advice，几个月后复查一次，因为数据分布和查询模式的变化会让它变得适得其反。

{{< figure src="/images/posts/clickhouse/blog-0737-pg-plan-advice-postgresql-19/01-flow.svg" caption="推荐的 pg_plan_advice 工作流：提示只在特定数据分布下有效，所以「固化」之后必须留一条定时复查的回路，否则它会从解药变成毒药。" >}}

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-3183-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=3183)

---

## 总结

- **它是排除法，不是强制法**。advice 只是告诉 planner「别选这些」，planner 仍保留最终否决权，所以提示无法落地时会被部分或完全忽略，而不会报错。
- **没有任何东西阻止你写出有害的建议**。planner 会照单全收，所以「`/* matched */`」只证明建议被采纳了，不证明它带来了收益——判断收益只能看实际执行时间。
- **最值得用的场景是跨表相关性**。`ORDER BY … LIMIT` 与 join 顺序是典型受益者，尤其是当业务约束（比如「某类客户几乎不产生某类事件」）无法被单表统计信息表达时。
- **提示会过期**。文中第三个场景里，数据分布一变，同一条提示让 0.052 ms 变成 368 ms；数据重分布、索引变更、版本升级之后，历史提示都可能从解药变成毒药。
- **生产用法是 `SET LOCAL` 而不是 `SET`**。`SET` 会泄漏到会话里之后的所有查询；`pg_stash_advice` 绑定 query ID 的路线更精确，但它不写 WAL，HA 故障转移场景下的行为尚未被充分验证。
- **调优顺序不要颠倒**：先看统计信息、索引和查询写法，plan advice 是「调优救不回来」之后的最后一招，不是第一步。
