# 在 ClickHouse 中处理更新与删除

> 原文标题：Handling Updates and Deletes in ClickHouse
> 原文链接：https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse
> 发布日期：2023-03-10
> 原文作者：Denys Golotiuk

---

## 核心要点

- Lightweight Deletes（`DELETE FROM`，22.8 起引入）是最省成本的删除方式：它只写一列 `_row_exists` 掩码，所有列不必重写；代价是磁盘空间**只有等后台 merge 才真正释放**，时机不确定。
- Mutation（`ALTER TABLE … UPDATE / DELETE`）默认异步执行，会把**所有含目标行的 part 整块重写**，I/O 与集群开销大，但能保证磁盘空间立即回收，适合合规场景。
- `mutations_sync = 1` 可让 mutation 变为同步等待，设为 `2` 时还会等到所有副本都更新完；该设置同样作用于 Lightweight Deletes。
- 整表更新不要用 `WHERE true` 硬来——更优解是 `ADD COLUMN … DEFAULT` 新列、再 `RENAME` 换名并 `DROP` 旧列，绕开重写。
- 需要「upsert + 保留最新版本」用 `ReplacingMergeTree(version)`，频繁单行更新用 `CollapsingMergeTree(sign)`，两者都靠后台 merge 收敛，查询时必须自己加过滤保证正确性。
- 大批量删除优先按分区边界 `DROP PARTITION`，周期过期数据用 `TTL`；分区键**绝不能**用高基数时间列（如毫秒粒度），否则 part 数量爆炸。

## 导读

分析型数据库天生假设数据「写一次、不常改」，但现实里总有一部分数据需要更新或删除——设备维表、客户属性、被撤回的订单。这篇文章把 ClickHouse 里所有可行路径摊开对比：Lightweight Deletes、mutation、整列替换、`Join` 表 + `joinGet`、`DROP PARTITION`、`TTL`、`CollapsingMergeTree`、`ReplacingMergeTree`。每条路径都给出了可直接跑的 SQL、内部机制和代价，读者能据此判断「我的场景该选哪个」。最关键的一条判断标准是：你要不要**立即的磁盘空间回收**——这个答案决定了你在 Lightweight Delete 和 mutation 之间怎么选。

---

![ClickHouse Delete Statement.png](https://clickhouse.com/uploads/Click_House_Delete_Statement_6fd661d851.png)

作为世界最快的实时分析数据库，ClickHouse 上的很多负载涉及大量「写一次、不常修改」的数据（例如 IoT 设备产生的遥测事件，或电商网站产生的用户点击）。这些数据通常不可变，但另一些对分析至关重要的辅助数据集（比如按设备 ID 或客户 ID 存放信息的维表）可能需要修改。

历史上，在 ClickHouse 中更新和删除数据有多种路径，取决于你的目标与性能要求。本文余下部分会逐一介绍每种方法及其取舍，以及 Lightweight Deletes 的近期进展如何解决了一些常见难题。我们会给出推荐的最佳实践，并提示选择方案时需要注意的重要事项。

在往下读之前，先确认更新是否真的是解决你问题的最佳方式。举例来说，对于不常变动的数据，给数据做版本化可能是更好的选择。ClickHouse 在存储效率和查询性能上都是第一名的分析数据库，因此在很多情况下，直接保存多个版本的数据、而不是去更新它，效果可能更好。

## Lightweight Deletes

[Lightweight Deletes](https://clickhouse.com/docs/en/guides/developer/lightweght-delete/#lightweight-delete-internals) 是从 ClickHouse 中移除数据的首选、也是最高效的方式。它通过 [`DELETE FROM`](https://clickhouse.com/docs/en/guides/developer/lightweght-delete/#lightweight-delete-internals) 表语法暴露，用户可以指定条件删除特定行，如下所示：

```sql
DELETE FROM table WHERE col1 = 'Hi' AND col2 = 2
```

该操作默认是异步的，除非把设置 `mutations_sync` 设为 1（见下文）。执行删除时，ClickHouse 会为每一行保存一个掩码，通过 `_row_exists` 列标记它是否已被删除。后续查询则会排除这些被删除的行，如下所示。

![lightweight_deletes_v2.png](https://clickhouse.com/uploads/lightweight_deletes_v2_b891b54446.png)

在内部，ClickHouse 把数据组织成一个个 part，每个 part 包含各列的数据文件和索引。定期的 merge 周期负责合并（merge）并重写这些 part。这保证了文件数量不会随着数据不断插入而持续增长，从而让查询保持快速。这些 merge 会考虑轻量删除，在生成新 part 时排除那些被标记删除的行。

![lightweight-delete-merge(1).png](https://clickhouse.com/uploads/lightweight_delete_merge_1_a2519ab507.png)

Lightweight Deletes 于 22.8 版本发布，截至本文写作时仍是实验特性，预计会在后续某个版本转为生产可用。在此之前，使用轻量删除需要设置 `allow_experimental_lightweight_delete=true`。

用户应当注意：由于依赖常规的后台 merge 周期，行只会**最终**从磁盘上被移除。在被 merge 之前，这些行仍会驻留在磁盘上，只是不出现在搜索结果里。这个过程所需的时间并不确定。这带来几点影响：

- 磁盘空间的回收不会像通过 mutation 删除那样立竿见影——见下文。如果空间节省很关键（例如磁盘空间不足），请考虑使用 mutation。
- 由于没有移除保证，有合规要求的用户可能更希望用 mutation 来确保数据确实被删除。

轻量删除操作的成本取决于 `WHERE` 子句中匹配的行数，以及当前数据 part 的数量。当匹配的行数较少时，该操作最高效。用户还应知道，Lightweight Deletes 在 Wide part 上表现最好——Wide part 中每列的数据文件分开存储——而在 Compact part（所有列数据存在单个文件里）上表现较差。前者允许把掩码 `_row_exists` 存成独立文件，从而可以独立于其他列写入。通常，insert 之后形成的是 compact part。一旦 part 超过[某个大小](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#mergetree-data-storage)（例如由于 merge），就会采用 wide 格式。对大多数负载而言，这不必担心。

最后要注意，Lightweight Delete 复用了我们下面要讲的同一个 mutation 队列和后台线程。关于内部实现的更多细节，建议阅读[这里](https://clickhouse.com/docs/en/guides/developer/lightweght-delete/#lightweight-delete-internals)的文档。

> 💡 **译注**：轻量删除之所以「轻」，是因为它在物理层面只增加了一列 `_row_exists` 的布尔掩码，删一行和删一列的 I/O 量级几乎相同——`DELETE FROM` 本质上是 `ALTER TABLE … UPDATE _row_exists = 0`。这也解释了它两个看似矛盾的特性：写入极快，但空间不会立刻归还。真正删除数据仍然要等 merge 把旧 part 和新掩码合并成新 part，而 merge 是由后台策略驱动的，你说不上它什么时候发生。所以「删得便宜」和「删得干净」在这里是两件事，必须分开考虑。

## Mutations

### 使用 Mutation 更新数据

在 ClickHouse 表里更新数据最简单的方式，是使用 [ALTER…UPDATE](https://clickhouse.com/docs/en/sql-reference/statements/alter/update/) 语句。

```sql
ALTER TABLE table
    UPDATE col1 = 'Hi' WHERE col2 = 2
```

这条查询会用给定的过滤条件，更新 `table` 表上的 `col1` 列。

与某些数据库不同，ClickHouse 的 `ALTER UPDATE` 语句默认是异步的。这意味着更新在后台发生，你不会立刻在表上看到效果。这种更新表的过程叫作 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter/#mutations)。

![mutation_01.png](https://clickhouse.com/uploads/mutation_01_24b8cb7f88.png)

**这里有一点很重要**：更新数据是重查询，因为 ClickHouse 要做大量工作来优化存储与处理。一次 mutation 操作会强制重写所有包含待删除行的数据 part，在生成新 part 时排除目标行。这会带来相当可观的 I/O 和集群开销，因此请谨慎使用，或考虑下文中讨论的替代方案。

### 使用 mutation 删除数据

与更新一样，删除也可以通过 mutation 完成，它是 Lightweight Deletes 之外的另一种选择。在多数情况下，数据移除用 Lightweight Deletes 更合适，因为 mutation 需要重写所有列。更具体地说，与 Lightweight Deletes 不同，mutation 重写的是所有列，而不仅仅是一个 `_row_exists` 掩码列。

不过，考虑到 Lightweight Deletes「最终才从磁盘删除」的特性，用户可能更愿意用这种基于 mutation 的方式来获得确定性的磁盘空间回收。此外，当用户需要保证数据从磁盘上被移除时（例如出于合规原因），这种方式也更合适。

```sql
ALTER TABLE table
    DELETE WHERE col2 = 3
```

在这条查询里，所有 `col2` 值为 `3` 的行都会被删除。与其他 mutation 相似，删除默认也是异步的。可以用上文提到的同一个 `mutations_sync` 设置把它变成同步。

### 检查 Mutation 进度

由于 mutation 异步执行，可以通过 `system.mutations` 表来做监控。用户可以借此查看某个表上某次 mutation 的进度。

```sql
SELECT
    command,
    is_done
FROM system.mutations
WHERE table = 'tablename'

┌─command───────────────────────────────┬─is_done─┐
│ UPDATE col1 = 'Hi' WHERE col2 = 2     │       1 │
│ UPDATE col1 = 'All hi' WHERE col2 > 0 │       0 │
└───────────────────────────────────────┴─────────┘
```

如果某次 mutation 的 `is_done` 值为 `0`，说明它还在执行中。mutation 是按表 part 逐个执行的，完成变异的 part 会立刻变为可用：

![mutation_progress.png](https://clickhouse.com/uploads/mutation_progress_6523b90d1c.png)

### 同步更新

对于需要同步更新的用户，可以把 [mutations_sync](https://clickhouse.com/docs/en/operations/settings/settings/#mutations_sync) 参数设为 `1`（如果还想等所有副本也更新完，则设为 `2`）：

```sql
SET mutations_sync = 1
```

现在更新查询会等待 mutation 完成：

```sql
ALTER TABLE table
    UPDATE col1 = 'bye' WHERE col2 > 0

0 rows in set. Elapsed: 1.182 sec.
```

注意这条查询花了 1 秒才结束，因为 ClickHouse 在等后台 mutation 完成。该参数同样适用于 Lightweight Deletes。

## 更新整张表

在某些情况下，用户需要更新某一整列的值。一开始，用户可能会尝试用不带 `WHERE` 子句的 `ALTER TABLE` 查询来实现。但这样会失败，如下所示：

```sql
ALTER TABLE table UPDATE col1 = 'bye';

Syntax error: failed at position 38 (end of query):
ALTER TABLE table UPDATE col1 = 'bye';
```

ClickHouse 不会让你更新整张表，因为更新太重了。想强制 ClickHouse 接受这个操作，一种办法是给一个恒真过滤条件：

```sql
ALTER TABLE table
    UPDATE col1 = 'bye' WHERE true
```

不过更优的做法是：新建一列，把新值作为默认值，然后把新旧列互换。例如：

```sql
ALTER TABLE table ADD COLUMN col1_new String DEFAULT 'global hi';

ALTER TABLE table
    RENAME COLUMN col1 TO col1_old,
    RENAME COLUMN col1_new TO col1,
    DROP COLUMN col1_old;
```

我们用 `col1_new` 列的默认值来指定想用作更新后的值。这种做法安全得多、也高效得多，因为完全跳过了重量级的 mutation 操作。

## 使用 JOIN 更新与删除

有时我们需要基于关联关系来删除或更新行，因此不得不 join 表。在 ClickHouse 里，用 [Join 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/join/)配合 [joinGet](https://clickhouse.com/docs/en/sql-reference/functions/other-functions/#joinget) 函数是达成这一目标的最佳方式。假设我们有两张表——一张记录所有页面浏览，另一张记录所有登录：

```sql
CREATE TABLE pageviews
(
    `user_id` UInt64,
    `time` DateTime,
    `session_id` UInt64
)
ENGINE = MergeTree
ORDER BY time;

CREATE TABLE logins
(
    `user_id` UInt64,
    `time` DateTime
)
ENGINE = MergeTree
ORDER BY time;
```

两张表的区别在于，`logins` 表每个会话只存一条事件。假设某个时间点，我们决定给 `logins` 表加上 `session_id` 列：

```sql
ALTER TABLE logins
    ADD COLUMN `session_id` UInt64
 ```

现在我们需要用 `user_id` 和 `time` 上的 JOIN，把 `pageviews` 表中对应的值更新到 `logins.session_id` 列里：

```sql
SELECT *
FROM logins AS l
JOIN pageviews AS p ON (p.user_id = l.user_id) AND (p.time = l.time)

┌─user_id─┬────────────────time─┬─p.user_id─┬──────────────p.time─┬─session_id─┐
│       2 │ 2023-01-09 12:23:16 │         2 │ 2023-01-09 12:23:16 │ 2752888102 │
│       1 │ 2023-01-09 13:23:16 │         1 │ 2023-01-09 13:23:16 │ 4135462640 │
└─────────┴─────────────────────┴───────────┴─────────────────────┴────────────┘
```

首先，我们需要创建并填充一张特殊的 [`Join`](https://clickhouse.com/docs/en/engines/table-engines/special/join/) 表：

```sql
CREATE TABLE pageviews_join
ENGINE = Join(ANY, LEFT, user_id, time) AS
SELECT *
FROM pageviews
```

有了这张表，我们就能在执行更新查询时用 `joinGet` 函数按 JOIN 取值：

```sql
ALTER TABLE logins
    UPDATE session_id = joinGet('pageviews_join', 'session_id', user_id, time) WHERE session_id = 0
```

可以看到，`logins` 表已按 JOIN 结果完成了相应更新：

```sql
SELECT * FROM logins

┌─user_id─┬────────────────time─┬─session_id─┐
│       2 │ 2023-01-09 12:23:16 │ 2752888102 │
│       1 │ 2023-01-09 13:23:16 │ 4135462640 │
└─────────┴─────────────────────┴────────────┘
```

由于我们是通过添加 `session_id` 列来改动 `logins` 表的，改动完成后就可以 DROP 掉 `pageviews_join` 表（drop 之前先查一下 `system.mutations` 表确认已完成）：

```sql
DROP TABLE pageviews_join
```

同样的思路也可以用于基于轻量删除或 mutation 的删除。

## 高效删除大批数据块

如果必须删除大块数据，用户可以对表做分区，让分区可以在需要时直接 drop。这是一个轻量操作。假设我们有如下一张表：

```sql
CREATE TABLE hits
(
    `project` String,
    `url` String,
    `time` DateTime,
    `hits` UInt32
)
ENGINE = MergeTree
PARTITION BY project
ORDER BY (project, path, time)
```

这张表按 `project` 列分区，于是我们可以通过 drop 整个分区来删除某个 `project` 值的所有行。我们来删掉 `project` = `c` 的全部数据：

```sql
ALTER TABLE hits
    DROP PARTITION 'c'
```

这里的 `c` 就是我们要删除的 `project` 列值：

![partition_delete.png](https://clickhouse.com/uploads/partition_delete_3ee4669374.png)

可用的分区列表可以在 `system.parts` 表中查到：

```sql
SELECT partition
FROM system.parts
WHERE table = 'hits'

┌─partition─┐
│ c         │
│ a         │
│ b         │
└───────────┘
```

我们还可以用 DETACH 与 ATTACH 语句在表之间移动分区（例如把数据挪到一张 `trash` 表而不是直接删掉）。

在 DDL 里做分区时，要注意一个常见陷阱：不要用高基数的列或表达式做分区键。这会创建出大量 part，引发性能问题。

## 定期删除旧数据

对于[时序数据](https://docs.google.com/document/d/1CAmuBror9fGLZwFCiBUH5rt89LKq-ylA1Lpa6-FrJns/edit)，我们可能想定期删除过时的数据。ClickHouse 的 [TTL](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-ttl) 特性正是为此而设。它要求配置一张表，并指定哪些数据、在什么时候被丢弃。假设我们要从 `hits` 表中删除一个月以前的数据：

```sql
ALTER TABLE hits
    MODIFY TTL time + INTERVAL 1 MONTH
```

这里我们要求 ClickHouse 删除所有 `time` 列值早于当前时间一个月的行。TTL 也可以[按列设置](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-column-ttl)，在过一段时间后把列值重置为默认值。按日期分区（取合适的时间粒度，比如天）可以让这个操作更高效。相应地，ClickHouse 在执行 TTL 规则时会以最高效的方式自动丢弃数据。再次强调，表**不要**用高基数的时间列（例如毫秒粒度）做分区，以免 part 数量过多。对多数 TTL 操作来说，按天或按月分区已经足够。

## 用 CollapsingMergeTree 删除与更新

如果必须频繁更新单行数据，可以用 [CollapsingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/collapsingmergetree/) 引擎来高效管理数据更新。

假设我们有一张文章统计表，用来跟踪每篇文章的阅读深度。我们希望只保留一行，显示每个用户对每篇文章读到了多深。难点在于，我们必须在用户阅读过程中不断更新实际阅读进度。先建表：


```sql
CREATE TABLE article_reads
(
    `user_id` UInt32,
    `article_id` UInt32,
    `read_to` UInt8,
    `read_start` DateTime,
    `read_end` DateTime,
    `sign` Int8
)
ENGINE = CollapsingMergeTree(sign)
ORDER BY (read_start, article_id, user_id)
```

特殊的 `sign` 列是 CollapsingMergeTree 用来告诉 ClickHouse「我们要更新某一行」的标记。如果给 `sign` 列插入 `-1`，整行会被删除；如果插入 `sign = 1` 的行，ClickHouse 会保留该行。待更新的行是依据建表 DDL 中 `ORDER BY ()` 使用的排序键来识别的：

![collapsing_merge_tree.png](https://clickhouse.com/uploads/collapsing_merge_tree_ceb2d258bb.png)

为了满足排序键上的去重条件，更新一行时必须为 `read_start, article_id, user_id` 列插入相同的值。例如，当用户开始阅读一篇文章时，我们插入如下一行：

```sql
INSERT INTO article_reads
            VALUES(1, 12, 0, now(), now(), 1);
 ```

现在表里有一行数据：

```sql
SELECT *
FROM article_reads

┌─user_id─┬─article_id─┬─read_to─┬──────────read_start─┬────────────read_end─┬─sign─┐
│       1 │         12 │       0 │ 2023-01-06 15:20:32 │ 2023-01-06 15:20:32 │    1 │
└─────────┴────────────┴─────────┴─────────────────────┴─────────────────────┴──────┘
```

一分钟之后，用户读到了文章的 70%，我们插入下面两行：

```sql
INSERT INTO article_reads
            VALUES(1, 12, 0, '2023-01-06 15:20:32', now(), -1),
                  (1, 12, 70, '2023-01-06 15:20:32', now(), 1);
```

`sign=-1` 的第一行用来告诉 ClickHouse 应当删除已存在的行（依据 ORDER BY 元组中的值——`read_start`、`article_id` 和 `user_id` 列）。插入的第二行（`sign=1`）则是新行，其 `read_to` 列被设为新值 `70`。

由于数据更新是[在后台发生](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/collapsingmergetree/#table_engine-collapsingmergetree-collapsing-algorithm)的，结果具有最终一致性，所以查询时应当按 `sign` 列过滤才能拿到正确结果：

```sql
SELECT
    article_id,
    user_id,
    max(read_end),
    max(read_to)
FROM article_reads
WHERE sign = 1
GROUP BY
    user_id,
    article_id

┌─article_id─┬─user_id─┬───────max(read_end)─┬─max(read_to)─┐
│         12 │       1 │ 2023-01-06 15:21:59 │           70 │
└────────────┴─────────┴─────────────────────┴──────────────┘

1 row in set. Elapsed: 0.004 sec.
```

之后 `CollapsingMergeTree` 引擎会在后台高效地把已取消的行从存储中清除，我们不必手动删除它们。关于 `CollapsingMergeTree` 引擎的更多示例可以看[这里](https://www.google.com/url?q=https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/collapsingmergetree/%23example-of-use&sa=D&source=docs&ust=1678440218544759&usg=AOvVaw3vOSZ1Rbl24kvzHT48kuyp)。

## 使用版本化与 ReplacingMergeTree 做 Upsert

在更复杂的场景里，我们可能希望基于 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree/) 引擎来做版本化。该引擎实现了一种高效的方式，来完成其他 DBMS 里所谓的 `UPSERT`：用一个特殊的版本列来跟踪哪些行应当被移除。如果存在多个排序键相同的行，只有版本最大的那一行会保留在存储中，其余会被移除：

![replacing_merge_tree.png](https://clickhouse.com/uploads/replacing_merge_tree_a2a573138a.png)

沿用前面文章阅读的例子，我们可以采用如下结构：

```sql
CREATE TABLE article_reads
(
    `user_id` UInt32,
    `article_id` UInt32,
    `read_to` UInt8,
    `read_time` DateTime,
    `version` Int32
)
ENGINE = ReplacingMergeTree(version)
ORDER BY (article_id, user_id)
```

注意这里特殊的 `version` 数值列，ReplacingMergeTree 引擎会用它来标记待移除的行。我们来模拟一个用户随时间推移从 0 读到 80% 的过程：

```sql
INSERT INTO article_reads
           VALUES(1, 12, 0, '2023-01-06 15:20:32', 1),
                 (1, 12, 30, '2023-01-06 15:21:42', 2),
                 (1, 12, 45, '2023-01-06 15:22:13', 3),
                 (1, 12, 80, '2023-01-06 15:23:10', 4);
```

这里随着阅读进度被跟踪，我们递增 `version` 列的值。行的移除过程同样是通过常规 merge 周期在后台执行的，所以查询时需要按最新版本过滤：

```sql
SELECT *
FROM article_reads
WHERE (user_id = 1) AND (article_id = 12)
ORDER BY version DESC
LIMIT 1

┌─user_id─┬─article_id─┬─read_to─┬───────────read_time─┬─version─┐
│       1 │         12 │      80 │ 2023-01-06 15:23:10 │       5 │
└─────────┴────────────┴─────────┴─────────────────────┴─────────┘
```

或者用 `LIMIT 1 BY` 拿到每个键最新版本的行列表：

```sql
SELECT
    user_id,
    article_id,
    read_to
FROM article_reads
ORDER BY version DESC
LIMIT 1 BY
    user_id,
    article_id

┌─user_id─┬─article_id─┬─read_to─┐
│       1 │         12 │      80 │
└─────────┴────────────┴─────────┘
```

同样地，我们不必操心旧版本怎么被移除——ClickHouse 会在后台自动完成。

> 💡 **译注**：`CollapsingMergeTree` 与 `ReplacingMergeTree` 都是「用写入成本的增加换读取路径的简化」。前者要求你成对写入 `+1/-1` 两行，把「状态变更」编码成「状态折叠」；后者要求你维护单调递增的 `version`，把「更新」编码成「追加更高版本」。两者的共同代价是查询必须自己做收尾工作（`WHERE sign = 1` 或 `LIMIT 1 BY`），因为 merge 是异步的、且不保证每次查询前都恰好完成。这也是为什么文中反复强调「结果具有最终一致性」——真正的一致性保证被转移到了查询语义里。

## 小结

在分析环境中更新和删除数据可能很棘手，而且会显著影响数据库性能。为此，ClickHouse 针对不同场景提供了多种强大而高效的更新与删除方式：

- 通过 [`DELETE FROM`](https://clickhouse.com/docs/en/sql-reference/statements/delete/#lightweight-delete-internals) 语法的 Lightweight Deletes 从 ClickHouse 移除数据。这是最高效的删除方式，前提是不需要立即回收磁盘空间，且用户可以容忍已删除数据仍然「存在」于磁盘之上。
- 需要立即回收磁盘空间时，用基于 mutation 的删除，即 [`ALTER…DELETE`](https://clickhouse.com/docs/en/sql-reference/statements/alter/delete/)。例如合规要求必须保证数据从磁盘上移除。
- 在改动不规律且不频繁时，用 [`ALTER…UPDATE`](https://clickhouse.com/docs/en/sql-reference/statements/alter/update/) 做基于 mutation 的更新。
- 需要按日期/时间定期移除（过时）数据时，用 [TTL](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-table-ttl)。
- 需要频繁更新或删除单行时，用 [CollapsingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/collapsingmergetree/)。
- 需要基于版本化实现 upsert（插入/更新）时，用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree/)。
- 需要定期移除大块数据时，[drop 分区](https://clickhouse.com/docs/en/sql-reference/statements/alter/partition/#drop-partitionpart)。
- 新建列（并 drop 旧列）也可能是一种更高效地更新整张表的方式。

---

## 总结

- **选型的第一条分界线是「要不要立刻省出磁盘空间」**。要，就用 mutation（`ALTER…DELETE`）；不要，就用 Lightweight Delete（`DELETE FROM`），它只多写一列掩码，开销小一个量级。
- **默认都是异步的**。`mutations_sync = 1` 等本地完成，`= 2` 等到所有副本完成；两者对 Lightweight Delete 同样生效，别以为 `DELETE FROM` 不受这个设置影响。
- **mutation 是重操作**：含目标行的每个 part 都要整块重写。因此「整表更新」不要靠 `WHERE true`，用 `ADD COLUMN … DEFAULT` + `RENAME` 的换列法；「大批量删除」优先 `DROP PARTITION`；「按时间过期」交给 `TTL`。
- **高频单行更新的两条正路**是 `CollapsingMergeTree(sign)`（成对写入 `+1/-1`）与 `ReplacingMergeTree(version)`（追加更高版本）。它们把成本挪到后台 merge，代价是查询必须自己收敛（`WHERE sign = 1` 或 `ORDER BY version DESC LIMIT 1 BY`）。
- **分区键是性能命门**。用高基数的列或毫秒级时间列分区会让 part 数量爆炸；按天或按月已经能覆盖绝大多数 TTL 与批量删除场景。
- 最后别忘了最省事的一条：如果数据本该不变，**版本化保存多份可能比原地更新更好**——ClickHouse 的存储效率与查询性能足以承受。
