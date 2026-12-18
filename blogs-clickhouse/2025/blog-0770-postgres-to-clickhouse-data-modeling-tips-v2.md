# 从 Postgres 到 ClickHouse：数据建模技巧 V2

> 原文标题：Postgres to ClickHouse: Data Modeling Tips V2
> 原文链接：https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2
> 发布日期：2025-03-05
> 原文作者：Lionel Palacin & Sai Srirampur

---

## 核心要点

- Postgres 跑事务、ClickHouse 跑分析已成为常见组合，两者的桥梁是 CDC（变更数据捕获）——通过 `PeerDB` 或 ClickHouse Cloud 里的 `ClickPipes` 把 INSERT / UPDATE / DELETE 持续复制到 ClickHouse。
- ClickPipes 用 `ReplacingMergeTree(_peerdb_version)` 建表：UPDATE 变成「更高版本号的新行」，DELETE 变成「更高版本号 + `_peerdb_is_deleted = 1` 的新行」，去重在后台 merge 时发生。
- 查询侧保证一致性的默认做法是 `FINAL` 修饰符（多次版本已优化，见 PR #73132 / #73682 / #58120 / #47915），想少写 `FINAL` 可用 `SETTINGS final = 1`、普通 `VIEW`、ROW POLICY 或 Refreshable Materialized View。
- 自定义 `ORDER BY` 会破坏去重，因为 ClickHouse 的排序键同时充当去重键；`REFRESH EVERY` 的刷新式物化视图是最省事的解法，否则须选「行内不变」的列，并在 Postgres 侧把该索引设为 `REPLICA IDENTITY`。
- 投影（Projection）能把扫描行数从 469 万降到 38.7 万（0.617s → 0.438s，峰值内存 147 MiB → 79 MiB），但它会被 `FINAL` 跳过，因此不适用于仍存在更新/删除的表。
- JOIN 算法选择影响显著：同一查询 `partial_merge` 用 7.202s / 1.99 GiB，`parallel_hash` 用 2.160s / 5.44 GiB，内存换速度的取舍要对准场景。

## 导读

这篇文章回答一个很具体的问题：把 Postgres 的分析数据通过 CDC 复制进 ClickHouse 之后，表该怎么建、查询该怎么写，才能既拿到 ClickHouse 的速度又不丢 Postgres 的事务语义。作者用 StackOverflow 数据集在 `users` / `posts` / `votes` / `comments` 上完整演示了复制机制、去重策略、排序键取舍、JOIN 优化和反范式化五件事。它是去年那篇 v1 的进阶版，重点补上了刷新式物化视图、`REPLICA IDENTITY` 和增量物化视图下 `AggregatingMergeTree` 的聚合去重。如果你正把一套报表从 Postgres 迁到 ClickHouse，这篇可以直接当迁移检查表用。

---

![Postgres 到 ClickHouse 数据建模](https://clickhouse.com/uploads/Blog_Postgres_To_Clickhouse_Data_Modeling_Tips_V2_202502_V2_1_c6a099b47b.png)

客户同时使用 Postgres 和 ClickHouse 已经[越来越普遍](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database#the-two-sides-of-the-data-coin)：Postgres 支撑事务型负载，ClickHouse 支撑分析型负载。两者都是为各自负载专门优化的数据库。把 Postgres 和 ClickHouse 集成起来的常见做法是 CDC（Change Data Capture，变更数据捕获）。CDC 持续跟踪 Postgres 中的插入、更新和删除，并把它们复制到 ClickHouse，从而实现实时分析。

你可以用开源复制工具 [PeerDB](https://github.com/PeerDB-io/peerdb) 自己实现 Postgres 到 ClickHouse 的 CDC，也可以直接用 ClickHouse Cloud 里完全集成的 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes/postgres)。**由于 Postgres 和 ClickHouse 是两种不同的数据库，除了复制本身，另一个重要方面是如何在 ClickHouse 里有效地建模表和查询，以最大化性能。**

本文深入探讨 Postgres 到 ClickHouse 的 CDC 在内部是怎么工作的，并深入讨论数据建模与查询调优的最佳实践。**我们会覆盖数据去重策略、自定义排序键的处理、JOIN 优化、物化视图（MV，包括刷新式 MV）、反范式化等主题。** 这些经验同样适用于从 Postgres 做一次性迁移（而非 CDC），所以任何想用 ClickHouse 做分析的 Postgres 用户都能从中受益。去年年底我们发过这篇博客的 [v1](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips)，本文是它的进阶版。

#### 数据集

本文全程使用一个真实数据集来演示这些策略，具体是知名 StackOverflow 数据集的一个子集，我们会把它加载进 PostgreSQL。这个数据集在 ClickHouse 文档中被广泛使用，更多信息见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/stackoverflow)。我们还写了一个 Python 脚本模拟 StackOverflow 上的用户活动。复现实验的说明见 [GitHub](https://github.com/ClickHouse/examples/tree/main/postgresql-clickhouse-data-modeling)。

## 数据是怎么被复制的？

### PostgreSQL 逻辑解码

ClickPipes 和 PeerDB 使用 [Postgres 逻辑解码](https://www.pgedge.com/blog/logical-replication-evolution-in-chronological-order-clustering-solution-built-around-logical-replication)来消费 Postgres 中发生的变更。Postgres 的逻辑解码过程让 ClickPipes 这类客户端能以人类可读的格式接收变更，也就是一系列 INSERT、UPDATE 和 DELETE。想进一步了解逻辑解码的工作原理，可以读我们的一篇[博客](https://www.pgedge.com/blog/logical-replication-evolution-in-chronological-order-clustering-solution-built-around-logical-replication)，里面有完整细节。

作为复制流程的一部分，ClickPipes 会自动创建对应的表，采用最[原生的数据类型映射](https://docs.peerdb.io/datatypes/datatype-matrix)，并以极高的[效率](https://blog.peerdb.io/parallelized-initial-load-for-cdc-based-streaming-from-postgres#heading-parallelized-initial-snapshot-for-cdc-based-streaming)完成初始快照/回填。

### ReplacingMergeTree

ClickPipes 使用 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 引擎把 Postgres 表映射到 ClickHouse。ClickHouse 在只有追加写入的负载下表现最好，且[不建议](https://clickhouse.com/docs/guides/developer/mutations)频繁执行 UPDATE。这正是 ReplacingMergeTree 特别强大的地方。

在 ReplacingMergeTree 中，更新被建模为「插入一行带有更新版本号（`_peerdb_version`）的记录」，删除则被建模为「插入一行带有更新版本号、且 `_peerdb_is_deleted` 标记为 true 的记录」。ReplacingMergeTree 引擎在后台做去重/合并，对给定主键（id）只保留该行的最新版本，从而把 UPDATE 和 DELETE 高效地处理成版本化插入。

下面是 ClickPipes 在 ClickHouse 中建表时执行的一条 CREATE TABLE 语句示例。

```sql
CREATE TABLE users
(
    `id` Int32,
    `reputation` String,
    `creationdate` DateTime64(6),
    `displayname` String,
    `lastaccessdate` DateTime64(6),
    `aboutme` String,
    `views` Int32,
    `upvotes` Int32,
    `downvotes` Int32,
    `websiteurl` String,
    `location` String,
    `accountid` Int32,
    `_peerdb_synced_at` DateTime64(9) DEFAULT now64(),
    `_peerdb_is_deleted` Int8,
    `_peerdb_version` Int64
)
ENGINE = ReplacingMergeTree(_peerdb_version)
PRIMARY KEY id
ORDER BY id;
```

> 💡 **译注**：这里的关键设计是「不原地改数据」。ClickHouse 的列式 part 一旦落盘就不可变，原地 UPDATE 代价极高，所以 CDC 把每次变更都写成一条新行，用 `_peerdb_version` 单调递增来标识新旧。代价是同一主键会出现多条物理行，必须靠 `FINAL` 或后台 merge 把逻辑上的「最新版本」还原出来——这也是后文所有去重话题的根源。

![Postgres CDC 到 ClickHouse 的复制链路：逻辑解码把变更交给 ClickPipes/PeerDB，后者以版本化插入写入 ReplacingMergeTree。](/images/posts/clickhouse/blog-0770-postgres-to-clickhouse-data-modeling-tips-v2/01-flow.svg)

### 举例说明

下图演示了用 ClickPipes 在 PostgreSQL 和 ClickHouse 之间同步 `users` 表的一个基本例子。

![CDC 同步示例](https://clickhouse.com/uploads/postgres_cdc_data_modelling_004_d06ef24091.png)

**步骤 1** 展示了 PostgreSQL 中 2 行的初始快照，以及 ClickPipes 把这 2 行初始加载到 ClickHouse。可以看到，两行都是原样复制过去的。

**步骤 2** 展示了针对 users 表的三个操作：插入一行新数据、更新一行已有数据、删除另一行数据。

**步骤 3** 展示了 ClickPipes 如何把 INSERT、UPDATE、DELETE 操作作为版本化插入复制到 ClickHouse。UPDATE 表现为 ID 为 2 的行多了一个新版本，DELETE 表现为 ID 为 1 的行多了一个新版本、且 `_is_deleted` 标记为 true。因此 ClickHouse 里的行数比 PostgreSQL 多了三行。

结果就是，执行 `SELECT count(*) FROM users;` 这样简单的查询，在 ClickHouse 和 PostgreSQL 中可能得到不同的结果。根据 [ClickHouse merge 文档](https://clickhouse.com/docs/en/merges#replacing-merges)，过期的行版本最终会在 merge 过程中被丢弃。但这个 merge 的时机不可预测，意味着在它发生之前，ClickHouse 里的查询可能返回不一致的结果。

那么我们怎么保证 ClickHouse 和 PostgreSQL 的查询结果完全一致？

## 去重策略

本节讨论多种方法，确保 ClickHouse 中的查询结果与 PostgreSQL 一致。

### 默认做法：使用 FINAL 关键字

在 ClickHouse 查询中去重的推荐做法是使用 [FINAL 修饰符](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier)。它保证只返回去重后的行，这对于通过 Postgres CDC 同步的 ClickHouse 表来说是理想选择。在你的查询里加上 FINAL 即可。

FINAL 会给查询增加一些开销，但 ClickHouse 依然很快。FINAL 的性能在多个版本中已被显著改善（[#73132](https://github.com/ClickHouse/ClickHouse/pull/73132)、[#73682](https://github.com/ClickHouse/ClickHouse/pull/73682)、[#58120](https://github.com/ClickHouse/ClickHouse/pull/58120)、[#47915](https://github.com/ClickHouse/ClickHouse/pull/47915)）。

下面看怎么把它用到三种不同的查询上。

_注意以下查询里的 WHERE 子句用于过滤掉已删除的行。_

- **简单的计数查询**：统计帖子数量。

这是检查同步是否正常最简单的查询。两个查询应该返回相同的计数。

```sql
-- PostgreSQL
SELECT count(*) FROM posts;

-- ClickHouse
SELECT count(*) FROM posts FINAL where _peerdb_is_deleted=0;
```

- **带 JOIN 的简单聚合**：累计浏览量最多的前 10 位用户。

这是单表聚合的例子。如果这里有重复数据，会极大地影响 sum 函数的结果。

```sql
-- PostgreSQL
SELECT
    sum(p.viewcount) AS viewcount,
    p.owneruserid as user_id,
    u.displayname as display_name
FROM posts p
LEFT JOIN users u ON u.id = p.owneruserid
WHERE p.owneruserid > 0
GROUP BY user_id, display_name
ORDER BY viewcount DESC
LIMIT 10;

-- ClickHouse
SELECT
    sum(p.viewcount) AS viewcount,
    p.owneruserid AS user_id,
    u.displayname AS display_name
FROM posts AS p
FINAL
LEFT JOIN users AS u
FINAL ON (u.id = p.owneruserid) AND (u._peerdb_is_deleted = 0)
WHERE (p.owneruserid > 0) AND (p._peerdb_is_deleted = 0)
GROUP BY
    user_id,
    display_name
ORDER BY viewcount DESC
LIMIT 10
```

#### FINAL 设置项

与其在查询里给每个表名都加 FINAL 修饰符，不如用 [FINAL 设置项](https://clickhouse.com/docs/operations/settings/settings#final)自动对所有表生效。

这个设置可以按查询生效，也可以对整个会话生效。

```sql
-- Per query FINAL setting
SELECT count(*) FROM posts SETTINGS final = 1;

-- Set FINAL for the session
SET final = 1;
SELECT count(*) FROM posts;
```

#### 行策略

隐藏冗余的 `_peerdb_is_deleted = 0` 过滤条件，一个简单办法是用[行策略](https://clickhouse.com/docs/operations/access-rights#row-policy-management)。下面是一个例子，创建一个行策略，把已删除的行从 votes 表的所有查询中排除。

```sql
-- Apply row policy to all users
CREATE ROW POLICY cdc_policy ON votes FOR SELECT USING _peerdb_is_deleted = 0 TO ALL;
```

> 行策略作用于一组用户和角色。这里我们把它应用给所有用户和角色，但根据你的环境，应该只应用给特定的用户或角色。

### 像 Postgres 一样查询——把迁移工作量降到最低

把分析数据集从 PostgreSQL 迁到 ClickHouse，往往需要修改应用查询，以适配数据处理和查询执行上的差异。如上一节所述，PostgreSQL 的查询可能需要调整，才能在 ClickHouse 里正确去重。

本节探讨在保持原有查询不变的前提下做去重的几种技术。

#### 视图

[视图](https://clickhouse.com/docs/sql-reference/statements/create/view#normal-view)是把 FINAL 关键字藏在查询背后的好办法，因为视图不存数据，每次访问只是从另一张表读取。

下面是为本库每张表在 ClickHouse 中创建视图的例子，视图带 FINAL 关键字并过滤已删除的行。

```sql
CREATE VIEW posts_view AS SELECT * FROM posts FINAL where _peerdb_is_deleted=0;
CREATE VIEW users_view AS SELECT * FROM users FINAL where _peerdb_is_deleted=0;
CREATE VIEW votes_view AS SELECT * FROM votes FINAL where _peerdb_is_deleted=0;
CREATE VIEW comments_view AS SELECT * FROM comments FINAL where _peerdb_is_deleted=0;
```

然后我们就可以用与 PostgreSQL 里完全相同的查询去查视图。

```sql
-- Most viewed posts
SELECT
    sum(viewcount) AS viewcount,
    owneruserid
FROM posts_view
WHERE owneruserid > 0
GROUP BY owneruserid
ORDER BY viewcount DESC
LIMIT 10
```

#### 刷新式物化视图

另一种做法是使用[刷新式物化视图](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)，它可以按计划执行查询、把去重后的行存进目标表。每次按计划刷新时，目标表都会被替换成最新的查询结果。

这个方法的关键优势在于，带 FINAL 关键字的查询只在刷新时执行一次，目标表上的后续查询不必再带 FINAL。

但缺点是目标表的数据只与最近一次刷新时一样新。不过对很多场景而言，几分钟到几小时的刷新间隔已经足够。

```sql
-- Create deduplicated posts table
CREATE table deduplicated_posts AS posts;

-- Create the Materialized view and schedule to run every hour
CREATE MATERIALIZED VIEW deduplicated_posts_mv REFRESH EVERY 1 HOUR TO deduplicated_posts AS
SELECT * FROM posts FINAL where _peerdb_is_deleted=0
```

然后就可以正常查询 `deduplicated_posts` 表了。

```sql
SELECT
    sum(viewcount) AS viewcount,
    owneruserid
FROM deduplicated_posts
WHERE owneruserid > 0
GROUP BY owneruserid
ORDER BY viewcount DESC
LIMIT 10;
```

### 进阶：调整 merge 设置

ReplacingMergeTree 引擎表会周期性地删除重复数据，准确地说是在 merge 时，详见[此处](https://clickhouse.com/docs/guides/replacing-merge-tree#tuning-merges-for-better-query-performance)。

默认情况下 merge 发生得并不频繁，不足以作为可靠的去重手段。但你可以通过修改表配置来调整 merge 时机。

ReplacingMergeTree 文档[这里](https://clickhouse.com/docs/guides/replacing-merge-tree#tuning-merges-for-better-query-performance)描述了三个可以调整、让数据更频繁 merge 的设置项：

- [min_age_to_force_merge_seconds](https://clickhouse.com/docs/operations/settings/merge-tree-settings#min_age_to_force_merge_seconds)：ClickHouse 会考虑合并「存活时间」超过该值的 part。默认 0，即禁用。
- [min_age_to_force_merge_on_partition_only](https://clickhouse.com/docs/operations/settings/merge-tree-settings#min_age_to_force_merge_on_partition_only)：`min_age_to_force_merge_seconds` 是否只作用于整个分区、而不作用于分区的子集。默认 false。

我们可以用 ALTER TABLE 语句把这两个值设到已有表上。比如，对 posts 表可以用下面的命令把 `min_age_to_force_merge_seconds` 设为 `10 seconds`、`min_age_to_force_merge_on_partition_only` 设为 `true`。

```sql
-- Tune merge settings
ALTER TABLE posts MODIFY SETTING min_age_to_force_merge_seconds=10;
ALTER TABLE posts MODIFY SETTING min_age_to_force_merge_on_partition_only=true;
```

> 调整这些设置会提高 merge 频率，能大幅减少重复数据，但并不能保证完全没有重复。对某些分析型负载来说，这是可以接受的。

## 排序键

[排序键](https://clickhouse.com/docs/migrations/postgresql/designing-schemas#primary-ordering-keys-in-clickhouse)（Ordering Key，也叫 sorting key）定义了 ClickHouse 中一张表的数据在磁盘上如何排序、如何建索引。从 Postgres 复制时，ClickPipes 会把 Postgres 表的主键设为 ClickHouse 对应表的排序键。在大多数情况下，Postgres 主键就足以充当排序键，因为 ClickHouse 本就为快速扫描做过优化，通常不需要自定义排序键。

对规模更大的场景，你应该在 ClickHouse 的排序键里加上 Postgres 主键之外的列来优化查询。默认情况下，选择与 Postgres 主键不同的排序键会导致 ClickHouse 里的数据去重问题。这是因为 ClickHouse 的排序键身兼两职：既控制数据的索引与排序，又充当去重键。关于这个坑可以看[这里](https://docs.peerdb.io/mirror/ordering-key-different)。最简单的解决办法是定义刷新式物化视图。

> 💡 **译注**：为什么会「一脚踩两坑」？ReplacingMergeTree 判断「同一行」靠的是排序键相等，而不是主键。一旦你把 `owneruserid` 加进排序键，ClickHouse 眼里的行身份就从 `id` 变成了 `(owneruserid, id)`：如果 `owneruserid` 在某个 UPDATE 里被改了，旧行和新行的排序键不同，去重就会同时留下两条，计数直接翻倍。这也解释了后文为什么反复强调「选行内不变的列」。

### 使用刷新式物化视图

定义自定义排序键（ORDER BY）的一个简单办法是用刷新式物化视图（MV）。它允许你周期性地（比如每 5 分钟或 10 分钟）把整张表按期望的排序键复制一份。更多细节和注意事项见[上文](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2#refreshable-material-view)。

下面是一个带自定义 ORDER BY 及必要去重的刷新式 MV 示例：

```sql
CREATE MATERIALIZED VIEW posts_final
REFRESH EVERY 10 second ENGINE = ReplacingMergeTree(_peerdb_version)
ORDER BY (owneruserid,id) -- different ordering key but with suffixed postgres pkey
AS
SELECT * FROM posts FINAL
WHERE _peerdb_is_deleted = 0; -- this does the deduplication
```

### 不用刷新式物化视图的自定义排序键

如果受数据规模所限刷新式物化视图走不通，以下是在大表上定义自定义排序键、并绕开去重[问题](https://docs.peerdb.io/mirror/ordering-key-different)的几条建议。

**选择对给定行不会变化的排序列**

在 ClickHouse 排序键中加入 Postgres 主键之外的额外列时，我们建议选择对每一行都不会变化的列。这有助于避免 ReplacingMergeTree 的数据一致性与去重问题。

例如，在多租户 SaaS 应用中，用 (`tenant_id`, `id`) 作为排序键是个好选择。这两列唯一标识每一行，而且即使其他列变化，`tenant_id` 对某个 `id` 也保持不变。由于「按 id 去重」与「按 (tenant_id, id) 去重」是等价的，这样就能避开 `tenant_id` 变化时可能出现的[去重问题](https://docs.peerdb.io/mirror/ordering-key-different)。

**注意**：如果你的场景确实需要把会变化的列纳入排序键，请通过 support@clickhouse.com 联系我们。有进阶方法来处理这种情况，我们会和你一起找出方案。

**把 Postgres 表的 Replica Identity 设为自定义排序键**

要让 Postgres CDC 按预期工作，把表上的 `REPLICA IDENTITY` 改成包含排序键列很重要。这对准确处理 DELETE 至关重要。

如果 `REPLICA IDENTITY` 不包含排序键列，Postgres CDC 将不会捕获主键之外其他列的值——这是 Postgres 逻辑解码的限制。除 Postgres 主键之外的排序键列都会是 null。这会影响去重，意味着该行的旧版本可能无法与最新的删除版本（`_peerdb_is_deleted` 置为 1）完成去重。

在上面 `owneruserid` 和 `id` 的例子中，如果主键本身不包含 `owneruserid`，你需要在 (`owneruserid`, `id`) 上建一个 `UNIQUE INDEX`，并把它设为该表的 `REPLICA IDENTITY`。这能确保 Postgres CDC 捕获复制与去重所需的列值。

下面是在 events 表上如何操作的示例。务必对所有改过排序键的表都这样做。

```sql
-- Create a UNIQUE INDEX on (owneruserid, id)
CREATE UNIQUE INDEX posts_unique_owneruserid_idx ON posts(owneruserid, id);
-- Set REPLICA IDENTITY to use this index
ALTER TABLE posts REPLICA IDENTITY USING INDEX posts_unique_owneruserid_idx;
```

### 另一种选择：投影

如 ClickHouse [文档](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection)所述，投影响用于在非主键列上执行查询。

> 投影最大的坑是：用 FINAL 关键字查询该表时投影会被跳过，不参与去重。这可以适用于少数不存在重复数据（更新、删除）或重复不常见的场景。

投影定义在我们要加自定义排序键的表上。之后每次在该表上执行查询时，ClickHouse 会判断这次查询执行能否受益于已有的某个投影。

举一个例子：我们想按 `creationdate` 字段而不是当前的 `id` 给 posts 表排序。这会加快按日期范围过滤的查询。

看下面这个查询，它找出 2024 年提到 "clickhouse" 且浏览量最高的帖子。

```sql
SELECT
    id,
    title,
    viewcount
FROM stackoverflow.posts
WHERE (toYear(creationdate) = 2024) AND (body LIKE '%clickhouse%')
ORDER BY viewcount DESC
LIMIT 5

5 rows in set. Elapsed: 0.617 sec. Processed 4.69 million rows, 714.67 MB (7.60 million rows/s., 1.16 GB/s.)
Peak memory usage: 147.04 MiB.
```

默认情况下，由于 order by 是 `id`，ClickHouse 需要对表做全扫描；可以看到上一个查询处理了 469 万行。
现在，我们加一个按 `creationdate` 排序的投影。

```sql
-- Create the Projection
ALTER TABLE posts ADD PROJECTION creation_date_projection (
SELECT
*
ORDER BY creationdate
);

-- Materialize the Projection
ALTER TABLE posts MATERIALIZE PROJECTION creation_date_projection;
```

然后我们再跑一次同样的查询。

```sql
SELECT
    id,
    title,
    viewcount
FROM stackoverflow.posts
WHERE (toYear(creationdate) = 2024) AND (body LIKE '%clickhouse%')
ORDER BY viewcount DESC
LIMIT 5

5 rows in set. Elapsed: 0.438 sec. Processed 386.80 thousand rows, 680.42 MB (882.29 thousand rows/s., 1.55 GB/s.)
Peak memory usage: 79.37 MiB.
```

ClickHouse 使用了投影来执行查询，扫描行数从之前的 469 万降到只有 38.6 万，同时也降低了内存占用。

## JOIN 与反范式化

由于 Postgres 是关系型数据库，它的数据模型高度[范式化](https://en.wikipedia.org/wiki/Database_normalization)，往往涉及数百张表。用户常问的一个问题是：同一套数据模型在 ClickHouse 里是否适用，以及如何优化 JOIN 性能。

### 优化 JOIN

ClickHouse 一直在 JOIN 性能上大量[投入](https://clickhouse.com/docs/whats-new/changelog/2024#performance-improvement)。对大多数场景而言，直接在 ClickHouse 的原始数据上执行带 JOIN 的查询（和在 Postgres 里一样），性能就应该显著优于 Postgres。

你可以不做任何改动直接跑 JOIN 查询，看看 ClickHouse 的表现。

如果你想进一步优化，可以试试下面几种技巧：

- **用子查询或 CTE 做过滤**：把 JOIN 改写成子查询，先在子查询里过滤表，再交给查询计划器。这通常没有必要，但有时值得一试。下面是一个用子查询的 JOIN 示例。

```sql
-- Use a subquery to reduce the number of rows to join
SELECT
    t.id AS UserId,
    t.displayname,
    t.views,
    COUNTDistinct(multiIf(c.id != 0, c.id, NULL)) AS CommentsCount
FROM (
    SELECT id, displayname, views
    FROM users
    ORDER BY views DESC
    LIMIT 10
) t
LEFT JOIN comments c ON t.id = c.userid
GROUP BY t.id, t.displayname, t.views
ORDER BY t.views DESC
SETTINGS final=1;
```

- **优化排序键**：考虑把 JOIN 用到的列纳入表的 `Ordering Key`。更多细节见上文关于修改 `Ordering Key` 的小节。

- **把维度表做成字典**：考虑从 ClickHouse 中的某张表创建[字典](https://clickhouse.com/docs/sql-reference/dictionaries)，以提升查询执行时的查找性能。在我们的 StackOverflow 数据集里，votes 表很适合转成字典。这份[文档](https://clickhouse.com/docs/dictionary#speeding-up-joins-using-a-dictionary)给出了用字典优化 StackOverflow 数据集上 JOIN 查询的示例。

- **JOIN 算法**：ClickHouse 提供多种表连接算法，选哪一种取决于具体场景。这篇[博客](https://clickhouse.com/blog/clickhouse-fully-supports-joins-how-to-choose-the-right-algorithm-part5)讲了如何选择最合适的算法。下面是两个针对不同场景选用不同算法的 JOIN 查询示例：第一个的目标是降低内存占用，所以用 `partial_merge` 算法；第二个关注性能，用 `parallel_hash` 算法。注意两者内存用量的差别。

```sql
-- Use partial merge algorithm
SELECT
    sum(p.viewcount) AS viewcount,
    p.owneruserid AS user_id,
    u.displayname AS display_name
FROM posts AS p
FINAL
LEFT JOIN users AS u
FINAL ON (u.id = p.owneruserid) AND (u._peerdb_is_deleted = 0)
WHERE (p.owneruserid > 0) AND (p._peerdb_is_deleted = 0)
GROUP BY
    user_id,
    display_name
ORDER BY viewcount DESC
LIMIT 10
FORMAT `NULL`
SETTINGS join_algorithm = 'partial_merge'

10 rows in set. Elapsed: 7.202 sec. Processed 60.42 million rows, 1.83 GB (8.39 million rows/s., 254.19 MB/s.)
Peak memory usage: 1.99 GiB.

-- Use parallel hash algorithm
SELECT
    sum(p.viewcount) AS viewcount,
    p.owneruserid AS user_id,
    u.displayname AS display_name
FROM posts AS p
FINAL
LEFT JOIN users AS u
FINAL ON (u.id = p.owneruserid) AND (u._peerdb_is_deleted = 0)
WHERE (p.owneruserid > 0) AND (p._peerdb_is_deleted = 0)
GROUP BY
    user_id,
    display_name
ORDER BY viewcount DESC
LIMIT 10
FORMAT `NULL`
SETTINGS join_algorithm = 'parallel_hash'

10 rows in set. Elapsed: 2.160 sec. Processed 60.42 million rows, 1.83 GB (27.97 million rows/s., 847.53 MB/s.)
Peak memory usage: 5.44 GiB.
```

### 反范式化

用户用来加速查询的另一种做法是在 ClickHouse 里对数据做反范式化，得到一张更扁平的宽表。你可以用刷新式物化视图或增量物化视图来做。

在[用物化视图做反范式化](https://clickhouse.com/docs/data-modeling/denormalization)时主要有两种策略。一种是把原始数据不加转换地扁平化，我们称之为原始反范式化；另一种是在反范式化的同时做聚合、把结果存进物化视图，我们称之为聚合反范式化。

#### 用刷新式物化视图做原始反范式化

用刷新式物化视图扁平化数据很简单，而且能在刷新时一并过滤掉重复数据，方法见[去重策略一节](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2#deduplication-strategy)。

举个把 posts 表和 users 表扁平化的例子。

```sql
-- Create the RMV
CREATE MATERIALIZED VIEW raw_denormalization_rmv
REFRESH EVERY 1 MINUTE ENGINE = MergeTree()
ORDER BY (id)
AS
SELECT p.*, u.* FROM posts p FINAL LEFT JOIN users u FINAL ON u.id = p.owneruserid AND u._peerdb_is_deleted = 0
WHERE p._peerdb_is_deleted = 0;
```

几秒后物化视图里就会有 JOIN 查询的结果。我们可以用不带 JOIN、也不带 FINAL 关键字的查询去查它。

```sql
-- Number of posts and sum view for top 10 most upvoted users
SELECT
    countDistinct(id) AS nb_posts,
    sum(viewcount) AS viewcount,
    u.id as user_id,
    displayname,
    upvotes
FROM raw_denormalization_rmv
GROUP BY
    user_id,
    displayname,
    upvotes
ORDER BY upvotes DESC
LIMIT 10
```

#### 用刷新式物化视图做聚合反范式化

另一种常见策略是把数据聚合后，用刷新式物化视图把结果存进单独的表，从而更快地拿到结果，代价是查询灵活性下降。

考虑一个连接 posts、users、comments、votes 四张表、取出「获赞最多的用户」的帖子数、投票数和评论数的查询。我们将用刷新式物化视图来保存这个查询的结果。

```sql
-- Create the Refreshable materialized view
CREATE MATERIALIZED VIEW top_upvoted_users_activity_mv REFRESH EVERY 10 minute ENGINE = MergeTree()
ORDER BY (upvotes)
AS
SELECT
    u.id AS UserId,
    u.displayname,
    u.upvotes,
    COUNT(DISTINCT CASE WHEN p.id <> 0 THEN p.id END) AS PostCount,
    COUNT(DISTINCT CASE WHEN c.id <> 0 THEN c.id END) AS CommentsCount,
    COUNT(DISTINCT CASE WHEN v.id <> 0 THEN v.id END) AS VotesCount
FROM users AS u
LEFT JOIN posts AS p ON u.id = p.owneruserid AND p._peerdb_is_deleted=0
LEFT JOIN comments AS c ON u.id = c.userid AND c._peerdb_is_deleted=0
LEFT JOIN votes AS v ON u.id = v.userid AND v._peerdb_is_deleted=0
WHERE u._peerdb_is_deleted=0
GROUP BY
    u.id,
    u.displayname,
    u.upvotes
ORDER BY u.upvotes DESC
SETTINGS final=1;
```

这个查询可能要跑几分钟。这种情况下不需要用公共表表达式（CTE），因为我们要处理整个数据集。

为了返回与那个 JOIN 查询相同的结果，我们在物化视图上跑一个简单查询。

```sql
SELECT *
FROM top_upvoted_users_activity_mv
ORDER BY upvotes DESC
LIMIT 10;
```

#### 用增量物化视图做原始反范式化

增量物化视图也能用于原始反范式化，相比刷新式物化视图（RMV）有两大优势：

- 查询只在新插入的行上执行，而不是扫描整个源表，因此适合海量数据集，包括 PB 级别。
- 物化视图随源表新行的插入实时更新，而 RMV 是周期刷新。

但它的限制是无法在插入时完成去重。目标表上的查询仍需 FINAL 关键字来处理重复数据。

```sql
-- Create Materialized view
CREATE MATERIALIZED VIEW raw_denormalization_imv
ENGINE = ReplacingMergeTree(_peerdb_version)
ORDER BY (id)  POPULATE AS
SELECT p.id as id, p.*, u.* FROM posts p LEFT JOIN users u ON p.owneruserid = u.id;
```

查询这个视图时，必须带上 FINAL 修饰符才能去重。

```sql
SELECT count()
FROM raw_denormalization_imv
FINAL
WHERE _peerdb_is_deleted = 0
```

#### 用增量物化视图做聚合反范式化

增量物化视图也能在数据从 PostgreSQL 同步过来的过程中做聚合。不过这要复杂一些，因为聚合时必须考虑重复行和已删除行。ClickHouse 有一个专门的表引擎 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 正是为处理这种进阶场景而设计的。

我们通过一个例子来更好地理解如何实现。考虑一个统计 StackOverflow 每天新增问题数的查询。

```sql
-- Number of Questions and Answers per day
SELECT
    CAST(toStartOfDay(creationdate), 'Date') AS Day,
    countIf(posttypeid = 1) AS Questions,
    countIf(posttypeid = 2) AS Answers
FROM posts
GROUP BY Day
ORDER BY Day DESC
LIMIT 5
```

其中一个挑战是：PostgreSQL 里的每次更新都会在 ClickHouse 中产生一行新记录。如果只是简单地把流入的数据聚合并存进目标表，计数就会重复。

看看在 Postgres CDC 场景下使用物化视图时 ClickHouse 内部发生了什么。

![物化视图与 CDC 的重复计数](https://clickhouse.com/uploads/postgres_cdc_data_modelling_003_427f2177f7.png)

当 `id=6440` 这一行在 PostgreSQL 中被更新时，一个新版本会作为单独一行插入 ClickHouse。由于物化视图只处理新插入的那个数据块、在摄入时无法访问整张表，于是产生了重复计数。

AggregatingMergeTree 通过「每个主键（或排序键）只保留一行，同时保留聚合值和聚合状态」缓解了这个问题。
我们先建一张 `daily_posts_activity` 表来存数据。这张表使用 AggregatingMergeTree 作为表引擎，并为 `Questions` 和 `Answers` 两列使用 [AggregateFunction](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction) 字段类型。

```sql
CREATE TABLE daily_posts_activity
(
    Day Date NOT NULL,
    Questions AggregateFunction(uniq, Nullable(Int32)),
    Answers AggregateFunction(uniq, Nullable(Int32))
)
ENGINE = AggregatingMergeTree()
ORDER BY Day;
```

接下来我们从 posts 表灌入数据。我们用 [uniqState](https://clickhouse.com/docs/sql-reference/data-types/aggregatefunction#data-insertion) 函数来跟踪字段的唯一状态，从而消除重复。

```sql
INSERT INTO daily_posts_activity
SELECT toStartOfDay(creationdate)::Date AS Day,
       uniqState(CASE WHEN posttypeid=1 THEN id END) as Questions,
       uniqState(CASE WHEN posttypeid=2 THEN id END) as Answers
FROM posts FINAL
GROUP BY Day
```

然后我们可以创建物化视图，让它在每个新流入的数据块上持续执行这个查询。

```sql
CREATE MATERIALIZED VIEW daily_posts_activity_mv TO daily_posts_activity AS
SELECT toStartOfDay(creationdate)::Date AS Day,
       uniqState(CASE WHEN posttypeid=1 THEN id END) as Questions,
       uniqState(CASE WHEN posttypeid=2 THEN id END) as Answers
FROM posts
GROUP BY Day
```

要查询 `daily_posts_activity`，我们必须用 [uniqMerge](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction#data-selection) 函数把状态合并起来，才能返回正确的计数。

```sql
SELECT
    Day,
    uniqMerge(Questions) AS Questions,
    uniqMerge(Answers) AS Answers
FROM daily_posts_activity
GROUP BY Day
ORDER BY Day DESC
LIMIT 5
```

这对我们的场景效果很好。

> 💡 **译注**：`uniqState` / `uniqMerge` 这一对函数之所以能救场，是因为它存的是「去重集合的中间状态」而不是最终数字：同一行被更新 N 次，N 条记录里的 `id` 都相同，合并状态时自然只算一次。反过来说，如果你用的是 `count()` / `sum()` 这类即时值，N 条记录就会被累加 N 次，去重无从谈起。

PostgreSQL 中已删除的行不会反映到 `daily_posts_activity` 聚合表里，这意味着这张表报告的是每天「曾经创建过」的帖子总数，而不是最新状态。

## 结语

用 Postgres CDC 把分析数据从 PostgreSQL 复制到 ClickHouse，是扩展业务的一种高效方式，能让大规模数据集获得实时分析能力。把分析查询卸载到 ClickHouse，你既能降低 PostgreSQL 的负载，又能利用 ClickHouse 的高性能。

本文探讨了 ClickHouse 如何利用 CDC 从 PostgreSQL 同步数据、如何处理重复行，以及如何通过自定义排序键、JOIN 查询技巧和反范式化来优化查询性能。

掌握了这些最佳实践，你现在就有能力有效落地 PostgreSQL CDC，并最大化 ClickHouse 的速度与可扩展性。想获得集成体验，可以在 ClickHouse Cloud 上从 [ClickPipes](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector) 开始；想做自建部署，可以试试开源的 [PeerDB](https://github.com/PeerDB-io/peerdb)。

---

## 总结

- **CDC 的本质是「不可变 part + 版本号」**：UPDATE/DELETE 都写成带更高 `_peerdb_version` 的新行，物理上只追加。理解了这一点，后面所有去重手段都只是「在什么时机把逻辑行还原成一行」的不同取舍。
- **默认先上 `FINAL`，再谈优化**：它是唯一无条件正确的做法；性能已经过多次 PR 优化。若嫌到处写麻烦，用 `SETTINGS final = 1`（可按查询或按会话）或包一层普通 `VIEW`，改动面最小。
- **刷新式物化视图是「一次去重、多处受益」的杠杆**：`REFRESH EVERY` 让带 `FINAL` 的查询只在刷新时跑一次，目标表后续查询无需 `FINAL`；代价是数据新鲜度只到上一次刷新，通常几分钟到几小时仍可接受。
- **自定义 `ORDER BY` 必须配 `REPLICA IDENTITY`**：排序键同时是去重键，所以只能选行内不变的列（如 `tenant_id`），并在 Postgres 侧为该列组合建 `UNIQUE INDEX` 后设为 `REPLICA IDENTITY`，否则 DELETE 复制过来排序键列全是 NULL，旧版本去不掉。
- **投影、字典、JOIN 算法都是「定向优化」而非通用解法**：投影会被 `FINAL` 跳过（只有无更新/删除的表能用），`parallel_hash` 快 3 倍但吃 2.7 倍内存。选之前先确认自己的重复数据现状和内存余量。
- **增量 MV 做聚合必须用 `uniqState` / `uniqMerge`**：存中间状态才能让被更新 N 次的行只算一次；同时要接受一个边界——这种聚合表反映的是「历史上创建过多少」，不是「当前还有多少」。
