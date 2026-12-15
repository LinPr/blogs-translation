# Postgres FDW：查询下推是一场谈判

> 原文标题：Postgres FDW: Pushdown is a negotiation
> 原文链接：https://clickhouse.com/blog/postgres-fdw-pushdown-negotiation
> 发布日期：2026-08-17
> 原文作者：Kaushik Iska, David Wheeler and Philip Dubé

---

## 核心要点

- FDW 不会把 Postgres 的原 SQL 直接转发给远端，也不会无脑把所有行拉回来；它要**逐子句决定**哪些能安全改写成 ClickHouse SQL。
- 同一条查询，全下推时 wire 上只走 **100 行**、约 **80 ms**；只要有一个子句没下推，就要**数分钟**——因为上层节点是 all-or-nothing，wire 上会变成数千万行原始行。
- 推下能力靠 Postgres 规划器回调落地：`GetForeignRelSize` / `GetForeignPaths` / `GetForeignPlan` / `GetForeignJoinPaths` / `GetForeignUpperPaths`。
- 文章用同一条查询走完已发布的每一级：scan+WHERE → JOIN → GROUP BY/聚合/ORDER BY/LIMIT → `percentile_cont`→`quantile` → JSON 子列访问 → 窗口函数；每一步都对应一次真实提交。
- 走完全部步骤后，完整查询塌缩成一个 foreign scan，`percentile_cont` 变成 `quantile(0.95)`、`FILTER` 变成 `countIf`、`->>` 变成子列访问。
- 推下不是只增不减：`array_dims`、`array_lower` 等曾因语义泄漏被**撤销**；`postgres_fdw` 也在 PG 17/18 撤销过 `FETCH FIRST ... WITH TIES` 与部分 LIMIT 下推。

## 导读

这是一篇把「下推」从开关讲成协议的文章。作者不满足于告诉你 pg_clickhouse 支持哪些子句，而是拿一条真实的分析查询，从只能下推 WHERE 一路走到整条查询落到 ClickHouse，每一步都标注了对应的 commit 与版本。它回答的核心问题是：为什么「这个表达式怎么还不能下推」——答案是下推需要三方同时点头：Postgres 得暴露钩子、扩展得能等价改写、ClickHouse 得能同语义执行。读完你对 FDW 的内部机制、以及为什么发布说明里会出现「撤销下推」这种条目，都会有清晰的图像。

---

Postgres 的[扩展](https://www.postgresql.org/docs/current/extend-extensions.html)为 Postgres 本身不具备的能力增加功能。例如用于地理空间数据的 [PostGIS](https://postgis.net/)、用于 embedding 的 [pgvector](https://github.com/pgvector/pgvector)、以及用于时序的 [TimescaleDB](https://github.com/timescale/timescaledb)。Postgres 生态通过扩展分发新功能；只要 `CREATE EXTENSION` 就能挂进 Postgres 内部，此后用户基本就忘了它的存在。

[Foreign Data Wrapper](https://www.postgresql.org/docs/current/ddl-foreign-data.html) 扩展，也称「FDW」，教 Postgres 如何去读（有时也写）Postgres 之外的数据。只要声明一张外部表：

```sql
CREATE FOREIGN TABLE events (...)
SERVER my_clickhouse OPTIONS (table 'events');
```

然后 `SELECT * FROM events` 就像查询任何其他表一样。内部实现上，Postgres 会让 FDW 去别处取数据。

[pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 是我们维护的 FDW，它从 [ClickHouse](https://clickhouse.com/) 取数据。人们常常依赖[统一数据栈](https://clickhouse.com/blog/postgres-clickhouse-oss)——Postgres 管事务数据、ClickHouse 管分析——而 pg_clickhouse 会在两个系统上都执行 SQL 查询。过去 6 个月做这个项目的过程中，我们发现大部分工程工作都由一个问题驱动：一条查询里，有多少该以 SQL 的形式跨网络发出去，又有多少该以数据行的形式拉回来？

这个问题涵盖了[下推](https://whatisdatabase.com/optimizing-database-performance-with-pushdown-techniques)的含义：我们能把多少工作「推下」到远端服务？答案看起来很简单：「全发过去！」——`WHERE` 子句、`GROUP BY`、`LIMIT`。但细看就会发现复杂度：有些子句能发，有些只要改写就能发，有些我们曾经发过但后来停了、因为它们返回了错误结果，还有些子句任何 FDW 都永远发不出去，无论投多少工程资源。

我们发现，做这些判断的过程高度依赖迭代。

为了演示，我们来看这种迭代在一条查询上的影响：什么被下推、什么没有、以及我们如何针对这个问题持续修改代码。

目标是给那些听说过 FDW 但不清楚其细节的人讲清 FDW 的内部运作。无论你是对 ClickHouse 好奇的 Postgres 用户、对 Postgres 好奇的 ClickHouse 用户，还是正在考虑自己写一个 FDW，希望这个练习对你有启发。

## 这条查询：80 毫秒，或者 4 分钟 {#the-query-that-takes-80-ms-or-4-minutes}

这条查询按国家和事件名，对过去一周美国、英国、德国最繁忙的 Web 事件做排名。它报告次数、独立用户数、premium 占比、p95 延迟，以及每个事件在各国的排名，最后取全量前 100 行，以提供一个小快照并避免流式返回原始事件。

```sql
SELECT
  u.country,
  e.event_name,
  count(*) AS n,
  count(DISTINCT e.user_id) AS unique_users,
  count(*) FILTER (WHERE e.properties->>'tier' = 'premium') AS premium_count,
  percentile_cont(0.95) WITHIN GROUP (ORDER BY e.duration_ms) AS p95_ms,
  ROW_NUMBER() OVER (PARTITION BY u.country ORDER BY count(*) DESC) AS rank_in_country
FROM events_ch e JOIN users_ch u USING (user_id)
WHERE e.ts >= now() - interval '7 days'
  AND u.country IN ('US', 'UK', 'DE')
  AND e.properties->>'platform' = 'web'
GROUP BY u.country, e.event_name
ORDER BY n DESC
LIMIT 100;
```

`events_ch` 与 `users_ch` 是由 ClickHouse 支撑的外部表。当这条查询里每个子句都被下推时，它大约 **80 毫秒**返回 100 行。

只要有一个子句下推失败，查询就要花上几分钟。我们逐步建立了对窗口函数、percentile、JSON 访问和 FILTER 聚合的下推支持；但在更早的某个时间点，它们每一个都还没被下推。当一个操作不能下推时，查询的其余部分也无法下推；本应在远端完成聚合的行必须流回 Postgres，由它在本地聚合。最终 wire 上要搬的是数千万到上亿行，而不是 100 行。

下推看起来像一个功能，但它实质上是两套 SQL 语法之间的协议，并且随着每个 Postgres 版本修订。这解释了为什么 pg_clickhouse 的发布说明常常看起来像勘误：撤销错误的数组函数下推、增加 `levenshtein`、`soundex` 这类更安全的函数、以及即便远端能跑得更快也遵守 [EvalPlanQual](https://github.com/postgres/postgres/blob/901ed9b/src/backend/executor/execMain.c#L2649-L2676) 这类规划器不变式。

## FDW 到底在协商什么 {#2-what-the-fdw-actually-negotiates}

FDW 不会把 Postgres 的原始查询发给远端数据库；那样做会在 SQL 方言不同的地方报错。但理想情况下，它也不会把每一行都拉回来，除非不得不如此（像 [file_fdw](https://www.postgresql.org/docs/current/file-fdw.html) 这类简单 FDW 那样），因为那样虽然结果正确，执行却很慢。

![示意图：Foreign Data Wrapper 位于应用与远端数据库之间，转发 SQL 查询并返回数据行](https://clickhouse.com/uploads/2026_05_14_12_09_23_7401c62d71.png)

Postgres 并不会直接判定某个 scan、join、aggregate、sort 或 limit 可以在 ClickHouse 中执行。相反，它通过 FDW 的规划回调，让 FDW 向规划器贡献 foreign path。pg_clickhouse 注册了这些规划回调：

```bash
routine->GetForeignRelSize    = clickhouseGetForeignRelSize;
routine->GetForeignPaths      = clickhouseGetForeignPaths;
routine->GetForeignPlan       = clickhouseGetForeignPlan;
routine->GetForeignJoinPaths  = clickhouseGetForeignJoinPaths;
routine->GetForeignUpperPaths = clickhouseGetForeignUpperPaths;
```

`GetForeignPaths`、`GetForeignJoinPaths`、`GetForeignUpperPaths` 告诉规划器什么可以下推。如果规划器选中了其中某条 path，`GetForeignPlan` 就构建计划并生成 ClickHouse SQL。

这些回调只是入口；pg_clickhouse 的回调函数会校验每个子句或表达式能否在不改变结果的前提下被翻译。当然它一开始相当简单：只有从 [postgres_fdw](https://www.postgresql.org/docs/current/postgres-fdw.html) 原始分支继承来的少量子句和表达式。因此 pg_clickhouse 最初能下推 `count(*)`，但不能下推 `count(*) FILTER (...)`，也无法下推 `percentile_cont` 或 `properties->>'platform'` 这样的 JSON 谓词：因为它不知道怎么翻。

因此，下推不是对整条查询的「是/否」判断，而是一连串更小的判断：Postgres 是否暴露了钩子、pg_clickhouse 能否翻译这个表达式、ClickHouse 能否以相同语义执行它？

{{< figure src="/images/posts/clickhouse/blog-0761-postgres-fdw-pushdown-negotiation/01-flow.svg" caption="一条查询的推下协商：应用仍然只连 Postgres，规划器让 FDW 提交 foreign path，选中后由 deparser 生成 ClickHouse SQL，最后只有结果行回传。" >}}

## 演进：一条查询，我们发布过的每一步 {#3-the-progression-one-query-every-step-weve-shipped}

为了回答「为什么 X 不能下推？」，我们拿一条真实的查询，走一遍 pg_clickhouse 发布过的所有能力。同一查询，七步。每步都向 ClickHouse 多推一点；剩下的部分 Postgres 必须把需要的行拉回来之后自行计算。

每一步都看同一条查询。标 ✓ 的行在该步下推；标 ✗ 的行留在本地。每一步也标出一个真实日期，即相应下推落入代码库的时间，或者我们预期发布的时间。每一步都展示截至那个日期查询计划的样子。

### 第 1 步：scan + 简单 WHERE {#step-1-scan-simple-where}

从最初的 clickhouse_fdw 通过初次移植提交 [`e5035bc`](https://github.com/ClickHouse/pg_clickhouse/commit/e5035bc) 继承而来（2025 年 10 月 2 日）。自 pg_clickhouse v0.1.0 起可用（2025 年 12 月 9 日）。

起点刻意保守：pg_clickhouse 只下推它有把握翻译的谓词。`>=` 这样的比较、`IN` 这样的成员判断、以及简单的时间戳算术都可以安全下推，因为 Postgres 与 ClickHouse 对它们有明确等价物。换句话说，这些过滤在 ClickHouse 里执行，而不是把全部行收回来在 Postgres 里判断。

```sql
SELECT
  u.country,                                                                -- ✗
  e.event_name,                                                             -- ✗
  count(*) AS n,                                                            -- ✗
  count(DISTINCT e.user_id) AS unique_users,                                -- ✗
  count(*) FILTER (WHERE e.properties->>'tier' = 'premium') AS …,           -- ✗
  percentile_cont(0.95) WITHIN GROUP (ORDER BY e.duration_ms) AS …,         -- ✗
  ROW_NUMBER() OVER (PARTITION BY u.country ORDER BY count(*)) AS …         -- ✗
FROM events_ch e                                                            -- ✓ scan only
  JOIN users_ch u USING (user_id)                                           -- ✗
WHERE e.ts >= now() - interval '7 days'                                     -- ✓
  AND u.country IN ('US','UK','DE')                                         -- ✓
  AND e.properties->>'platform' = 'web'                                     -- ✗
GROUP BY u.country, e.event_name                                            -- ✗
ORDER BY n DESC                                                             -- ✗
LIMIT 100                                                                   -- ✗
```

此时只有基表过滤被下推。SQL 翻译器（内部称为「deparser」）为 `events` 发出一次带时间戳谓词的远端扫描，为 `users` 发出一次带国家谓词的远端扫描。它把这两条独立查询发给 ClickHouse 并收集结果。所有会合并行或改变行形态的操作——包括 join、分组、聚合、窗口函数、排序与 limit——都在 Postgres 里对取回的行执行。因此 wire 上必须承载过去七天内所有匹配的 `events` 行，加上所有匹配的 `users` 行，然后 Postgres 才能把结果缩减到 100 行。

重点在于：即便最简的下推也已经是一个翻译问题——`now()` 可以原样下推，而 `interval '7 days'` 会被翻译成 `7 * 86400`。这些映射在 [src/custom_types.c](https://github.com/ClickHouse/pg_clickhouse/blob/main/src/custom_types.c) 里，pg_clickhouse 在那里记录它知道如何安全翻译给 ClickHouse 的表达式。下面这些步骤把这个词表从基表过滤扩展到 join、聚合、窗口和 limit。

### 第 2 步：+ JOIN 下推 {#step-2-join-pushdown}

Inner-JOIN 的 deparse 来自最初的 clickhouse_fdw，但继承来的代价估算是占位值，Postgres 规划器常常选择把行拉回来本地 join，而不是下推。提交 [`b345682`](https://github.com/ClickHouse/pg_clickhouse/commit/b345682)（2025 年 12 月 1 日）把它们替换成基于行数的估算，让远程扫描的代价高于 join path，于是规划器能可靠地选中下推的计划。另外 [`6a297ec`](https://github.com/ClickHouse/pg_clickhouse/commit/6a297ec)（2025 年 11 月 13 日）处理 `join_use_nulls` 的外连接语义。这些都随 v0.1.0 发布（2025 年 12 月 9 日）。

在这一步，pg_clickhouse 不再把 `events_ch` 与 `users_ch` 视为两次独立的远端扫描。既然两张表都在同一个 ClickHouse 服务器上、join 条件也有 ClickHouse 等价物，FDW 就可以让 ClickHouse 在 join 之后才把行送过 wire。

```sql
SELECT ...                                                         -- ✗ (still)
FROM events_ch e                                                   -- ✓
  JOIN users_ch u USING (user_id)                                  -- ✓ joins push
WHERE e.ts >= now() - interval '7 days'                            -- ✓
  AND u.country IN ('US','UK','DE')                                -- ✓
  AND e.properties->>'platform' = 'web'                            -- ✗ stays local
GROUP BY u.country, e.event_name                                   -- ✗
ORDER BY n DESC                                                    -- ✗
LIMIT 100                                                          -- ✗
```

远端 SQL 现在大致是 `SELECT * FROM events ALL INNER JOIN users USING (user_id) WHERE …`。`ALL` 关键字是刻意加的：ClickHouse 默认的 join 对每个匹配只返回一行，而 Postgres 的 inner join 返回所有匹配。发出 `ALL INNER JOIN` 才能保住 Postgres 语义。JSON 谓词此时仍无法翻译，所以被排除在远端 `WHERE` 之外，改在返回的行上本地应用。

Postgres 在 9.6 就支持了这类 join 下推（提交 [`e4106b25287`](https://github.com/postgres/postgres/commit/e4106b25287)，2016 年，Etsuro Fujita）。在那之前，FDW 必须更深入地挂钩到规划器里才能实现 join 下推。

对我们的查询而言，仅这一步就把查询时间从约 **30 分钟**降到 **30 秒**，因为 join 在行离开远端之前就把它们过滤掉了。

### 第 3 步：+ GROUP BY + 简单聚合 + ORDER BY + LIMIT {#step-3-group-by-simple-aggregates-order-by-limit}

同样通过 [`e5035bc`](https://github.com/ClickHouse/pg_clickhouse/commit/e5035bc) 继承。GROUP BY、基础聚合（`count`、`sum`、`min`、`max`、`avg`）、ORDER BY 与 LIMIT 自 v0.1.0（2025 年 12 月 9 日）起全部下推。

这一步强调的是「结果塑形」工作：对行分组、计算基础聚合、对分组结果排序、应用最终 limit。Postgres 把这些操作暴露为「upper」规划阶段，当整个阶段能在 ClickHouse 中表达时，FDW 就可以为它提供一个远端版本。聚合下推在 Postgres 10 到来（提交 [`7012b132d07`](https://github.com/postgres/postgres/commit/7012b132d07)）；ORDER BY 与 LIMIT 下推在 Postgres 12 跟进。

不过此时 pg_clickhouse 仍无法下推全部操作：分组阶段必须涵盖整个 SELECT 列表，而它还没有接上三个表达式的下推：

- `count(*) FILTER (WHERE e.properties->>'tier' = 'premium')`：FILTER 体里有一个 JSON 操作，没有对应的下推映射
- `percentile_cont(...) WITHIN GROUP (ORDER BY ...)`：ClickHouse 有等价函数，但 pg_clickhouse 还没做映射
- `ROW_NUMBER() OVER (...)`：窗口函数完全还没有映射到 ClickHouse 的等价物

注意，分组下推对某个分组结果是 all-or-nothing 的。所以尽管 `count(*)`、`count(DISTINCT)`、`GROUP BY`、`ORDER BY`、`LIMIT` 单独看都没问题，这条查询的分组部分仍留在本地。

```sql
SELECT
  u.country, e.event_name,                                          -- ✗ grouped result blocked
  count(*) AS n,                                                    -- ✗ blocked
  count(DISTINCT e.user_id) AS unique_users,                        -- ✗ blocked
  count(*) FILTER (WHERE e.properties->>'tier' = 'premium') AS …,   -- ✗ FILTER body has JSON
  percentile_cont(...) AS p95_ms,                                   -- ✗ no mapping yet
  ROW_NUMBER() OVER (...) AS rank_in_country                        -- ✗ window not remote yet
FROM events_ch e                                                    -- ✓
  JOIN users_ch u USING (user_id)                                   -- ✓
WHERE e.ts >= ... ✓ AND u.country IN (...)                          -- ✓
  AND e.properties->>'platform' = 'web'                             -- ✗
GROUP BY u.country, e.event_name                                    -- ✗ blocked
ORDER BY n DESC                                                     -- ✗ blocked
LIMIT 100                                                           -- ✗ blocked
```

这条查询的一个更简单子集（去掉 FILTER、percentile 和 ROW_NUMBER）在此时就能完全下推：

```sql
-- The subset that DOES push down at Step 3:
SELECT u.country, e.event_name, count(*) AS n, count(DISTINCT e.user_id) AS unique_users
FROM events_ch e JOIN users_ch u USING (user_id)
WHERE e.ts >= now() - interval '7 days' AND u.country IN ('US','UK','DE')
GROUP BY u.country, e.event_name
ORDER BY n DESC LIMIT 100;
```

那个子集会 deparse 成单条 ClickHouse SELECT 语句，其中 `count(DISTINCT e.user_id)` 被输出为 ClickHouse 的 `count(DISTINCT user_id)`。而完整、更丰富的查询还需要三步才能完全落地。

### 第 4 步：+ 有序集聚合（`percentile_cont` → `quantile`） {#step-4-ordered-set-aggregates}

提交 [`087cfdc`](https://github.com/ClickHouse/pg_clickhouse/commit/087cfdc)（2025 年 11 月 10 日），在 v0.1.0 中。此前，`percentile_cont` 会阻塞任何用到它的查询的 upper rel。

这一步教给 pg_clickhouse 另一条聚合翻译：Postgres 的 `percentile_cont(p) WITHIN GROUP (ORDER BY x)` 可以表达为 ClickHouse 的 `quantile(p)(x)`。这个改动把 percentile 从阻塞项列表里移除了。允许列表仍然很窄：例如 pg_clickhouse 依然拒绝 `string_agg(... ORDER BY ...)`，因为 ClickHouse 最接近的等价物并不保持同样的组内排序语义。

```sql
SELECT
  ...                                             -- ✗ still blocked
  percentile_cont(...) AS p95_ms,                 -- ✓ now shippable
  ROW_NUMBER() OVER (...) AS rank_in_country      -- ✗ window not remote yet
FROM ...                                          -- (everything else unchanged from Step 2-3)
```

`percentile_cont` 单独变得可下发是必要但不充分的。分组结果仍不能下推，因为还剩两个阻塞项：带 JSON 的 FILTER，以及 ROW_NUMBER 窗口函数。

但请注意贯穿这些步骤的一个反复出现的模式：一次翻译只解除一个下推阻塞项，而整条查询的下推只有在所有这类阻塞项都被解决之后才会发生。这解释了为什么一连串单个翻译改动——单独看都很微小——会随时间累积，突然让一条此前完全在本地跑的查询整体下推。

### 第 5 步：+ JSON 子列访问（`->`、`->>`） {#step-5-json-sub-column-access}

提交 [`0b4c03e`](https://github.com/ClickHouse/pg_clickhouse/commit/0b4c03e)（2026 年 4 月 2 日）与 [`669924a`](https://github.com/ClickHouse/pg_clickhouse/commit/669924a)（4 月 3 日），在 v0.1.6 / v0.2.0 中。此前，每个 `->`/`->>`/`jsonb_extract_path` 都是本地过滤；连 `e.properties->>'platform' = 'web'` 都无法下推。

这一步把 JSON 字段访问加入共享词表。像 `e.properties->>'platform'` 这样的 Postgres JSON 访问表达式，现在会翻译成 ClickHouse 的子列表达式 `e.properties.platform`，于是 JSON 谓词不必再等行被拉回 Postgres。

```sql
SELECT
  u.country, e.event_name,                                          -- ✗ still blocked (window)
  count(*) AS n, count(DISTINCT e.user_id) AS unique_users,         -- ✗ blocked (window)
  count(*) FILTER (WHERE e.properties->>'tier' = 'premium') AS …,   -- ✓ FILTER body now lifts
  percentile_cont(...) AS p95_ms,                                   -- ✓
  ROW_NUMBER() OVER (...) AS rank_in_country                        -- ✗ window still blocks
FROM events_ch e                                                    -- ✓
JOIN users_ch u USING (user_id)                                     -- ✓
WHERE ...
  AND e.properties->>'platform' = 'web'                             -- ✓ JSON qual lifts
GROUP BY u.country, e.event_name                                    -- ✗ still blocked
ORDER BY n DESC                                                     -- ✗ blocked
LIMIT 100                                                           -- ✗ blocked
```

同时发生了两件事：

- `properties->>'platform' = 'web'` 谓词以 `properties.platform = 'web'` 下发，于是 ClickHouse 可以在把行送回来之前就过滤掉它们。
- 过滤聚合 `count(*) FILTER (WHERE properties->>'tier' = 'premium')` 下推为 `countIf(properties.tier = 'premium')`，用的是 ClickHouse 的条件聚合形式。

分组结果仍然没有下推，但现在只剩一个阻塞项：`ROW_NUMBER`。

### 第 6 步：+ 窗口函数 {#step-6-window-functions}

提交 [`0caf913`](https://github.com/ClickHouse/pg_clickhouse/commit/0caf913)（2026 年 4 月 2 日，与 JSON 子列访问同一天），在 v0.1.6 / v0.2.0 中。此前，任何 `OVER (...)` 子句都会阻塞 upper rel。

这一步让 pg_clickhouse 能为窗口函数提供远端计划。`ROW_NUMBER`、`RANK`、`DENSE_RANK`、`LEAD`、`LAG`、`FIRST_VALUE`、`LAST_VALUE`、`NTH_VALUE` 以及 `MIN/MAX OVER`，只要它们的分区键和排序键也能翻译，就全部在 ClickHouse 中执行。

在这里 pg_clickhouse 超越了它的祖先 `postgres_fdw`——后者不下推窗口函数。但 ClickHouse 执行窗口函数很快、而且贴近数据，这个收益远大于翻译这些函数带来的开销。

```sql
SELECT
  u.country,                                                        -- ✓
  e.event_name,                                                     -- ✓
  count(*) AS n,                                                    -- ✓
  count(DISTINCT e.user_id) AS unique_users,                        -- ✓
  count(*) FILTER (WHERE e.properties->>'tier' = 'premium') AS …,   -- ✓
  percentile_cont(0.95) WITHIN GROUP (ORDER BY e.duration_ms) AS …, -- ✓
  ROW_NUMBER() OVER (PARTITION BY u.country ORDER BY count(*)) AS …,-- ✓
FROM events_ch e                                                    -- ✓
  JOIN users_ch u USING (user_id)                                   -- ✓
WHERE e.ts >= now() - interval '7 days'                             -- ✓
  AND u.country IN ('US','UK','DE')                                 -- ✓
  AND e.properties->>'platform' = 'web'                             -- ✓
GROUP BY u.country, e.event_name                                    -- ✓
ORDER BY n DESC                                                     -- ✓
LIMIT 100                                                           -- ✓
```

已不存在下推的阻碍。join、分组、聚合、窗口函数、排序与 limit 全部合并成一条 ClickHouse 查询。原本那个由独立 Limit / Sort / WindowAgg / Group / Join / Scan / Scan 节点组成的 Postgres 计划，塌缩成单个 foreign scan，其远端 SQL 大致如下：

```sql
-- What lands on the ClickHouse wire:
SELECT
  u.country,
  e.event_name,
  count(*) AS n,
  count(DISTINCT e.user_id) AS unique_users,
  countIf(e.properties.tier = 'premium') AS premium_count,
  quantile(0.95)(e.duration_ms) AS p95_ms,
  ROW_NUMBER() OVER (PARTITION BY u.country ORDER BY count(*) DESC) AS rank_in_country
FROM events e
  ALL INNER JOIN users u USING (user_id)
WHERE e.ts >= now64(9, 'UTC') - INTERVAL 7 DAY
  AND u.country IN ('US','UK','DE')
  AND e.properties.platform = 'web'
GROUP BY u.country, e.event_name
ORDER BY n DESC
LIMIT 100;
```

（近似；`count(DISTINCT)` 与 `countIf` 的精确 deparse 还有一些此处未展示的边界情况。）

wire 上承载 100 行。Postgres 收到它们并返回给客户端。与第 1 步 wire 上要搬数千万行相比，差距是几个数量级。

{{< figure src="/images/posts/clickhouse/blog-0761-postgres-fdw-pushdown-negotiation/02-compare.svg" caption="一个子句决定数量级差异：上层节点是 all-or-nothing，只要窗口函数没被映射，整个分组结果就得回落本地计算，wire 上也就从 100 行变成数千万行。" >}}

### 历史背景 {#historical-context}

我们有时会看到这样的反应：「我很惊讶这个表达式没有从第一天就下推」——这是只看 v0.2 的变更列表、不看历史脉络才会有的感受。把这条查询走一遍那段历史，能暴露出仅看变更清单看不到的几件事，即：

- 下推是细粒度的。每个子句都必须被独立协商。一个看起来「显然」的子句可能因为单个子表达式而下推失败：`count(*) FILTER (WHERE json_op)` 要等 JSON 操作，尽管 count 和 FILTER 单独看都没问题。
- 下推在 upper-rel 层面是 all-or-nothing 的。一个分组查询只有在整个分组关系能被安全地表达为 ClickHouse SQL 时才可下推。一个不支持的聚合或子表达式就能阻塞整个分组计划。换个说法：为一个小小的缺失翻译增加支持，就能解锁整条查询的下推。
- 大多数「改进」是翻译，不是新功能。`percentile_cont`、`ROW_NUMBER`、`->>`。Postgres 有，ClickHouse 也有。缺的是连接两套语法的 deparser 代码。这些改进看起来像新能力，但内部只是 `custom_types.c` 里的新映射，以及翻译它们的代码。
- 有些下推会被撤销。pg_clickhouse 与 `postgres_fdw` 都有因语义泄漏而被移除的下推列表。在我们的 v0.2.0 里，撤销了 `array_dims`、`array_lower` 及其同类的下推。在 postgres_fdw 一侧，[`8cfbac1492b`](https://github.com/postgres/postgres/commit/8cfbac1492b)（PG 17）拒绝了 `FETCH FIRST n WITH TIES`；[`5c571a34d0e`](https://github.com/postgres/postgres/commit/5c571a34d0e)（PG 18）拒绝了在需要反向游标扫描时下推 LIMIT。这是系统在正常运作：拿不准语义时把行拉回来，好过快速发出错误的结果。

如果 deparse 契约被违反，我们会报错而不是猜。

## 结论 {#4-conclusion}

从外面看，下推是二元的：一个子句要么在远端跑，要么不跑。但在 FDW 内部，它是一份契约。Postgres 必须暴露正确的规划器钩子，pg_clickhouse 必须在不改变语义的前提下翻译表达式，ClickHouse 必须支持同样的语义。这条链上任何一环缺失，安全的做法就是把工作留在本地，或者大声失败。

因此 FDW 的工作从外面看往往显得增量式。JSON 子列、`percentile_cont`、过滤聚合、窗口函数、join 语义、DML 支持：每一个都代表两个 SQL 系统之间的一份小协议。但一旦最后一个下推阻塞项解除，效果一点也不小。一条原本要把数百万行流进 Postgres 的查询，可以塌缩成一条返回 100 行的 ClickHouse SELECT。

下推不是一场把所有子句都搬到远端的竞速。有些翻译被加入，有些被撤销，有些在等 Postgres 规划器的支持，有些在等 ClickHouse 引擎的行为，还有一些永远不该下推——因为远端系统无法诚实地保证给出 Postgres 会给出的同一个答案。

这项工作不是让 ClickHouse 假装成 Postgres。这项工作是逐子句决定，两个系统能在哪里达成一致。

每一字节没有上 wire 的数据，都是三方一致同意省略的结果。

> 💡 **译注**：为什么「上层节点 all-or-nothing」这件事比单个函数是否被支持更关键？因为 Postgres 的规划器把分组/排序/limit 当作一个整体阶段（upper rel）交给 FDW，FDW 只能回答「这个完整阶段我能不能远程做」。它不能回答「这个阶段里的 `count(*)` 我做、`percentile_cont` 你本地做」——一旦拆分，结果行就不是分组后的 100 行，而是分组前的原始行。这也是为什么新增一个翻译的收益是非线性的：只有当阻塞项全部解除，前面所有单项翻译的价值才一次性兑现。反过来，这也是「撤销下推」必须果断的原因：错误的远程结果不会被上层节点发现，只会安静地算错。

## 总结

- **下推的粒度是子句，不是查询**：判断链有三段——Postgres 有没有暴露钩子、扩展能不能等价翻译、ClickHouse 能不能同语义执行；任何一段断开就回落本地或显式报错。
- **性能断崖来自 upper rel 的 all-or-nothing**：80 ms 与 4 分钟之间没有中间地带，因为失败的不是「少推一个函数」，而是整段分组计划回落到 Postgres 重算。
- **六级演进对应真实提交，可当作阅读路线图**：`e5035bc`（scan）→ `b345682`（join 代价）→ `e5035bc`（GROUP BY）→ `087cfdc`（percentile）→ `0b4c03e`/`669924a`（JSON）→ `0caf913`（窗口）。
- **翻译的正确性靠「不改语义」而非「跑得更快」**：`ALL INNER JOIN`、拒绝 `string_agg(... ORDER BY ...)`、遵守 EvalPlanQual，都是宁可慢也不能错的例子。
- **发布说明里的「撤销」是特性不是缺陷**：`array_dims`/`array_lower` 被撤、PG 17 撤 `WITH TIES`、PG 18 撤部分 LIMIT，都是发现语义泄漏后的主动收缩。
- **调优方向要顺着这条契约走**：遇到慢查询先用 `EXPLAIN` 看哪些节点还在本地，再对照阻塞项（多半是某个子表达式里的 JSON 或窗口函数），比盲目改写 SQL 有效。
