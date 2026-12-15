# 从 Postgres 到 ClickHouse：数据建模要点

> 原文标题：Postgres to ClickHouse: Data Modeling Tips
> 原文链接：https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips
> 发布日期：2026-04-17

---

## 核心要点

- PeerDB 用 **ReplacingMergeTree** 把 Postgres 表映射到 ClickHouse：INSERT 和 UPDATE 都落成带版本号（`_peerdb_version`）的新行，DELETE 落成 `_peerdb_is_deleted = 1` 的新行，去重交给后台合并。
- ReplacingMergeTree 的合并是**异步**的，不保证查询时没有重复版本，所以查询侧必须去重：`FINAL`、`argMax`、窗口函数三选一，或用视图封装起来给 BI 工具用。
- ClickHouse **不会自动存 NULL**，除非显式声明 `Nullable`；否则日期列会给你 `1970-01-01` 这种默认值。PeerDB 提供 `PEERDB_NULLABLE` 开关自动把 Postgres 的可空列标成 `Nullable`。
- 排序键（`ORDER BY`）决定查询性能，选择依据是 **WHERE 子句里最常用的列**，并按**基数升序**排列——区分度最低的列放最前面，压缩率与索引效率都更好。
- `PRIMARY KEY` 与 `ORDER BY` 可以是两套列：前者只定义稀疏索引里的列，后者决定磁盘上的物理序，两者都参与 `ReplacingMergeTree` 的去重。
- 改排序键有两条路：建物化视图（原表主键列放在排序键**末尾**以保证去重不丢数据），或预先建好目标表再 `DROP` + `RENAME` 替换；被删除的行用 `ROW POLICY` 按 `_peerdb_is_deleted = 0` 过滤。

## 导读

如果你正把数据从 Postgres 复制到 ClickHouse，第一个撞上的问题往往不是语法，而是「为什么同一条主键会有好几行具不同版本」。这篇文章就是为这个困惑写的：它从 PeerDB 的复制模型讲起，解释 ReplacingMergeTree 为什么把更新变成追加，再给出查询期去重的三种写法及其取舍。后半部分转向三个真正影响长期性能的设计点——`Nullable` 的显式声明、排序键怎么选、`PRIMARY KEY` 与 `ORDER BY` 为什么要分开，以及改排序键的两种安全做法。这是系列的第一篇，按作者的说法后续会讲 join 和高效 SQL 写法。

---

上个月，我们[收购了 PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)，一家专做 Postgres CDC 的公司。[PeerDB](https://www.peerdb.io/) 让从 [Postgres](https://www.postgresql.org/) 复制数据到 [ClickHouse](https://clickhouse.com/) 又快又简单。PeerDB 用户最常问的一个问题是：复制完成之后，该怎么在 ClickHouse 里建模，才能最大化 ClickHouse 的收益。

这个问题之所以出现，是因为 ClickHouse 和 Postgres 在数据建模上不同——两者都是**为特定负载专门打造**的数据库：Postgres 是事务型（OLTP），ClickHouse 是分析型（OLAP）列式数据库。这篇指南会带从 Postgres 世界过来的用户过一遍 ClickHouse 里最要紧的数据建模概念。请注意这是系列的第 1 篇，后续还会有更多。

## ReplacingMergeTree 表引擎

PeerDB 用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎把 PostgreSQL 表映射到 ClickHouse。ClickHouse 在「只追加」负载上表现最好，并且[不建议](https://clickhouse.com/docs/en/guides/developer/mutations)频繁 UPDATE。这正是 ReplacingMergeTree 特别强大的地方。

`ReplacingMergeTree` 支持同时包含数据写入与修改的负载。每张表都是只追加的，用户的更新以带版本号的 INSERT 形式写入。ReplacingMergeTree 引擎在后台管理去重（合并）。这是 ClickHouse 能交付出色实时写入性能的关键因素之一。

在 PeerDB 中，来自 Postgres 的 INSERT 和 UPDATE 都被捕获为 ClickHouse 里带不同版本号的新行（用 `_peerdb_version`）。`ReplacingMergeTree` 表引擎按排序键（`ORDER BY` 列）在后台定期执行去重，只保留 `_peerdb_version` 最大的那一行。来自 PostgreSQL 的 DELETE 则被传播为标记为已删除的新行（用 `_peerdb_is_deleted` 列）。下面这段是 `public_goals` 表在 ClickHouse 中的目标表定义。

```sql
clickhouse-cloud :) SHOW CREATE TABLE public_goals;
CREATE TABLE peerdb.public_goals
(
    `id` Int64,
    `owned_user_id` String,
    `goal_title` String,
    `goal_data` String,
    `enabled` Bool,
    `ts` DateTime64(6),
    `_peerdb_synced_at` DateTime64(9) DEFAULT now(),
    `_peerdb_is_deleted` Int8,
    `_peerdb_version` Int64
)
ENGINE = SharedReplacingMergeTree
('/clickhouse/tables/{uuid}/{shard}', '{replica}', _peerdb_version)
PRIMARY KEY id
ORDER BY id
SETTINGS index_granularity = 8192
```

> 💡 **译注**：为什么「更新」必须写成「追加」？因为 ClickHouse 的列是独立文件、按 granule 组织并压缩存储，就地改一行意味着把它所在的整段列数据解压、改一个值、再重压重写——代价远高于直接追加。于是把更新表达成「同键的新版本」，把合并问题推迟到后台，才能换来高吞吐写入。这也是为什么 `_peerdb_version` 这类版本列不是可选装饰：没有它，ReplacingMergeTree 无法判断哪一行是最新的。


{{< figure src="/images/posts/clickhouse/blog-0769-postgres-to-clickhouse-data-modeling-tips/01-flow.svg" caption="变更落成可查询最新状态的链路：PeerDB 把每次增删改都写成带版本号的新行，ReplacingMergeTree 异步合并，查询期再用 FINAL、argMax 或窗口函数取每键的最新版本。" >}}

## 你可能仍会看到重复行——怎么办？

ReplacingMergeTree 在后台异步清理重复，但并不保证完全没有重复。所以查询数据时，你仍可能看到同一行或同一主键有多个版本。这是预期行为。想去掉重复，有几种做法：

### 在查询里用 FINAL

ClickHouse 有一个独特的修饰符 [FINAL](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier)，它在查询时执行去重（行合并）。这个去重发生在过滤（WHERE 子句）之后、聚合（GROUP BY）之前。

历史上一直有个担心：FINAL 会拖慢查询性能。它确实会在某种程度影响性能，但 ClickHouse 近几个版本已经[大幅改进](https://github.com/ClickHouse/ClickHouse/issues/11722)了 FINAL 查询的执行。所以不必忌惮使用 FINAL，先测一下你的查询表现。下面是使用 FINAL 的例子：

```sql
SELECT owner_user_id, COUNT(*) FROM goals FINAL
WHERE enabled = true GROUP BY owner_user_id;
```

### 用 argMax 在查询时去重

在 ClickHouse 里，[argMax](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/argmax) 是个很有用的函数，可以在查询执行期间动态去重。当你需要根据版本列或时间戳列保留最新、最相关的那条记录时，它特别合适。

举例来说，如果表的 `id` 是主键、`_peerdb_version` 记录版本，你可以用 argMax 为每个 `id` 挑出 `_peerdb_version` 最大的那行。这样就能在不改动底层数据的前提下高效去掉重复。之后可以在这个去重结果集上再做一层子查询跑聚合。下面是使用 argMax 的例子：

```sql
SELECT
    owned_user_id,
    COUNT(*) AS active_goals_count,
    MAX(ts) AS latest_goal_time
FROM
(
    SELECT
        id,
        argMax(owned_user_id, _peerdb_version) AS owned_user_id,
        argMax(goal_title, _peerdb_version) AS goal_title,
        argMax(goal_data, _peerdb_version) AS goal_data,
        argMax(enabled, _peerdb_version) AS enabled,
        argMax(ts, _peerdb_version) AS ts,
        argMax(_peerdb_synced_at, _peerdb_version) AS _peerdb_synced_at,
        argMax(_peerdb_is_deleted, _peerdb_version) AS _peerdb_is_deleted,
        max(_peerdb_version) AS _peerdb_version
    FROM peerdb.public_goals
    WHERE enabled = true
    GROUP BY id
) AS deduplicated_goals
GROUP BY owned_user_id;
```

### 用窗口函数

你也可以用 ClickHouse 的[窗口函数](https://clickhouse.com/docs/en/sql-reference/window-functions)达到类似效果：在每个 id 分区内挑出 `_peerdb_version` 最大的那一行。例子如下：

```sql
SELECT
    owned_user_id,
    COUNT(*) AS active_goals_count,
    MAX(ts) AS latest_goal_time
FROM
(
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY id ORDER BY _peerdb_version DESC) AS rn
    FROM peerdb.public_goals
    WHERE enabled = true
) AS ranked_goals
WHERE rn = 1
GROUP BY owned_user_id;
```

### 用视图简化去重

把去重逻辑封进[视图](https://clickhouse.com/docs/en/sql-reference/statements/create/view)，BI 工具就能简单地查询最新数据。比如在视图里用窗口函数只保留每一行的最新版本：

```sql
CREATE VIEW goals AS
SELECT * FROM
(
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY id ORDER BY _peerdb_version DESC) AS rn
    FROM peerdb.public_goals
    WHERE enabled = true
) WHERE rn = 1;
```

```sql

SELECT
    owned_user_id,
    COUNT(*) AS active_goals_count,
    MAX(ts) AS latest_goal_time
FROM goals
GROUP BY owned_user_id;
```

## 可空列

如果你来自 Postgres 世界，ClickHouse 有一件事可能让你意外：除非显式把列类型包进 [`Nullable`](https://clickhouse.com/docs/en/sql-reference/data-types/nullable)，否则它不存 NULL。举例来说，日期列不会存 NULL，而是存默认值 `1970-01-01`，这可能很出人意料。这个行为源于一个事实：ClickHouse 是列式数据库，存 NULL 会[影响](https://clickhouse.com/docs/en/sql-reference/data-types/nullable)查询性能。所以 ClickHouse 要求用户显式声明 `Nullable` 类型。

在 PeerDB 里，我们引入了一个叫 `PEERDB_NULLABLE` 的设置，把它设为 `true` 后，PeerDB 会在复制过程中自动识别 Postgres 里的可空列，并在 ClickHouse 里标记为 `Nullable`。这意味着复制时你不需要手工去定义 `Nullable` 类型。这个特性的更多细节可以看这个 [PR](https://github.com/PeerDB-io/peerdb/pull/2001)。

## 数据类型

ClickHouse 提供丰富的数据类型，从数字、文本、时间戳、日期、数组，到最近引入的 [JSON](https://github.com/ClickHouse/ClickHouse/issues/54864) 类型。Postgres 里的许多数据类型都能在 ClickHouse 中原生存储，不需要太多改动。

作为参考，这里是我们在 PeerDB 把数据从 Postgres 复制到 ClickHouse 时使用的[数据类型对照表](https://docs.peerdb.io/datatypes/datatype-matrix)。

## 排序键

### 什么是排序键？

选对排序键对 ClickHouse 的查询性能至关重要。它在建表时由 `ORDER BY` 子句定义，作用类似 Postgres 里的索引，但是为分析场景优化的。Postgres 用的是 B-tree 索引、每个条目指向一行，ClickHouse 用的则是稀疏索引：

1. **数据按排序键排序**：排序键保证磁盘上的数据按指定列有序。这带来更好的[压缩](https://clickhouse.com/docs/en/data-compression/compression-in-clickhouse)，因为相关联的值存放在一起。

2. **排序键同时创建稀疏索引**：排序键还会创建一个稀疏索引，只存列的区间，每个条目指向一组已排序的行。这让索引保持很小，ClickHouse 因此能用二分查找快速定位相关的行组并高效执行查询。更多内容可以看[这里](https://clickhouse.com/docs/en/migrations/postgresql/designing-schemas#primary-ordering-keys-in-clickhouse)。

你可以把排序键理解成类似 Postgres 里的 [BRIN](https://www.postgresql.org/docs/current/indexes-types.html#INDEXES-TYPES-BRIN) 索引，但在 ClickHouse 里，数据是通过 part 的异步合并自动按排序键排好的，所以你不需要在写入时自己处理排序。

### 选择合适的排序键

选排序键时，依据应当是查询过滤条件里最常用的那些列。**优先选经常出现在 WHERE 子句里的列，并按基数升序排列**——从不同值最少的列开始。这种做法能同时优化数据压缩和查询性能。想更深入理解这个主题，可以看[这份详细指南](https://clickhouse.com/docs/en/data-modeling/schema-design#choosing-an-ordering-key)。

### PRIMARY KEY 与排序键的区别

如果回头看 `public_goals` 的表定义，它有一个 `PRIMARY KEY`。你可能会想，`PRIMARY KEY` 和排序键差在哪。我们来理清一下：

1. `PRIMARY KEY` 如果指定了，它定义的是稀疏索引里包含哪些列；而 `ORDER BY` 子句里的列决定数据在磁盘上如何排序。两者也都被 `ReplacingMergeTree` 用于数据去重。

2. 如果没有指定 `PRIMARY KEY`，排序键会自动成为 `PRIMARY KEY`，并由它定义稀疏索引里的列。

> **注意：** `PRIMARY KEY` 里的列必须始终是排序键的前缀。这保证索引与物理数据顺序一致，通过最小化不必要的数据扫描来最大化查询性能。

**一个** `PRIMARY KEY` **可能与排序键不同的例子**

一个 `PRIMARY KEY` 与 `ORDER BY` 列不同的例子是：你的查询主要按 `customer_id` 过滤，而不是按 `id`。这种情况下，你可以把 `PRIMARY KEY` 只定义在 `customer_id` 上，而 `ORDER BY` 定义在 `customer_id, id` 上。这样既得到更小、更高效的稀疏索引用于查询，去重又发生在 `id` 上，保证数据不丢。

> **注意：** 与 Postgres 不同——Postgres 里的 `PRIMARY KEY` 是一个保证唯一性的 B-tree 索引，ClickHouse 里的它并不保证唯一。它只定义哪些列应该成为稀疏索引的一部分。

### 修改排序键

选对[排序键](https://clickhouse.com/docs/en/migrations/postgresql/designing-schemas#primary-ordering-keys-in-clickhouse)对 ClickHouse 的查询性能至关重要，因为它在查数据时充当索引。默认情况下，PeerDB 用 PostgreSQL 的 `PRIMARY KEY` 来定义 ClickHouse 表的排序键，但你可以用下面几种方法改掉它。

### 用物化视图

你可以用物化视图建一张排序键不同的新表，以适配你的负载。把主键列放在排序键的末尾，以保证去重正确——因为 ReplacingMergeTree 用 `ORDER BY` 子句做去重，包含主键列才能确保数据不丢。

```sql
CREATE MATERIALIZED VIEW goals_mv
ENGINE = ReplacingMergeTree(_peerdb_version)
ORDER BY (enabled, ts, id)  POPULATE AS
SELECT * FROM peerdb.public_goals;
```

**注意：** 建完物化视图后，务必按上一节「处理重复行」里描述的步骤来做，确保查询时去重正确。

### 用期望的排序键预定义目标表

要改排序键，你可以先按期望的排序键预定义新表，然后把它和现有表换掉。做法如下：

**1. 建一个 Dummy Mirror：** 在 PeerDB 里建一个 dummy mirror，用它生成带正确元数据列和数据类型的默认表。

**2. 按期望的排序键建新表：** 参照 PeerDB 建出来的表，定义一张带期望排序键的新表。把主键列放在排序键末尾以保证去重正确。例子如下：

```sql
CREATE TABLE public_events_new AS public_events
ENGINE = ReplacingMergeTree(_peerdb_version)
ORDER BY (user_id,id);
```

**3. 删掉旧表：**

```sql
DROP TABLE public_events;
```

**4. 重命名新表：** 把新表改成实际的表名

```sql
RENAME TABLE public_events_new TO public_events;
```

**5. 启动 MIRROR 指向新表：** 把 mirror 配置指向实际的表。PeerDB 在背后用的是 `CREATE TABLE IF NOT EXISTS`，会继续往新表里写入数据。

## 处理 DELETE

如前所述，来自 PostgreSQL 的 DELETE 被传播为标记为已删除的新行（用 `_peerdb_is_deleted` 列）。要在查询里排除掉已删除的行，你可以基于 `_peerdb_is_deleted` 列在 ClickHouse 里建行级策略。例子如下：

```sql
CREATE ROW POLICY policy_name ON table_name
FOR SELECT USING _peerdb_is_deleted = 0;
```

这个策略保证查询该表时只有 `_peerdb_is_deleted` 为 0 的行可见。

## 结语

希望你喜欢这篇博客。我的目标是覆盖你从 PostgreSQL 迁到 ClickHouse 时最常遇到的数据建模难点。下一篇博客里，我打算深入更高级的主题，比如 join、如何写出高效的 SQL 查询等等。另外，如果你希望彻底免去维护两套事务与分析栈的麻烦，可以了解我们的 [Managed Postgres 如何弥合 AI 与实时应用之间的差距](/resources/engineering/managed-postgres-for-ai-and-real-time-apps)。如果你想让 PeerDB 和 ClickHouse 跑起来，开始把数据从 Postgres 复制到 ClickHouse，看看下面的链接，或者直接联系我们！

1. [免费试用 ClickHouse Cloud](https://clickhouse.com/docs/en/cloud-quick-start)

2. [免费试用 PeerDB Cloud](https://auth.peerdb.cloud/signup)

3. [Postgres 到 ClickHouse 复制的文档](https://docs.peerdb.io/mirror/cdc-pg-clickhouse)

4. [直接联系 PeerDB 团队](https://www.peerdb.io/sign-up)

## 总结

- **更新的本质是追加新版本**：ReplacingMergeTree 用排序键找出同一逻辑行，保留 `_peerdb_version` 最大的一条。理解这一点，才能接受「查询时偶尔看到重复」是设计而非 bug。
- **去重必须发生在查询侧**：后台合并是异步的，任何依赖「表里没有重复」的查询都会在某个时刻出错。`FINAL` 最省事，`argMax` 和窗口函数在需要精细控制时更灵活，视图则适合把去重下沉给 BI 工具。
- **`Nullable` 要显式声明**：不声明就不存 NULL，日期会变成 `1970-01-01`、数字会变成 0，这类静默的语义漂移在迁移初期最难发现。复制阶段用 `PEERDB_NULLABLE` 统一处理比事后补列更省事。
- **排序键按「WHERE 常用列 + 基数升序」排**：这个顺序同时决定了压缩率和稀疏索引的剪枝效果。把高基数列放在最前面，是迁移时最常见的性能反模式。
- **`PRIMARY KEY` 不是唯一性约束**：在 ClickHouse 里它只挑选稀疏索引的列，且必须是排序键的前缀。若同时需要「按 `customer_id` 过滤」和「按 `id` 去重」，让 `PRIMARY KEY` 只管前者、`ORDER BY` 覆盖两者。
- **改排序键要保住主键列在末尾**：无论走物化视图还是 `DROP` + `RENAME`，排序键末尾漏掉主键列都会让 ReplacingMergeTree 误判为不同行，导致重复数据残留。
