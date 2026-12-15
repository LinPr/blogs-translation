# 用 TTL 管理 ClickHouse 中的数据生命周期

> 原文标题：Using TTL to Manage Data Lifecycles in ClickHouse
> 原文链接：https://clickhouse.com/blog/using-ttl-to-manage-data-lifecycles-in-clickhouse
> 发布日期：2023-01-31
> 原文作者：Denys Golotiuk

---

## 核心要点

- `TTL` 是 ClickHouse 的数据生命周期管理工具，写在 DDL 里，能在后台自动完成 **DELETE（过期删除）/ GROUP BY … SET（降采样压缩）/ RECOMPRESS（换压缩算法）/ TO DISK|VOLUME（冷热迁移）** 四类动作。
- 删除是**异步**的：默认由每 4 小时一次的 off-schedule merge 执行，插入后旧数据仍可查到，直到后台合并发生；可用 `merge_with_ttl_timeout` 调整，但**不要低于 300 秒**，否则 I/O 开销会伤集群。
- 同一张表可以配多条 TTL 规则，也能在 `DELETE` 后加 `WHERE` 只删特定类型的行，例如非 `error` 事件 1 个月、`error` 事件保留 6 个月。
- 聚合压缩用 `GROUP BY … SET value = SUM(value)`，但 `GROUP BY` 的表达式**必须是指主键的前缀**；示例里因此把 `ORDER BY` 改成了 `(toDate(time), event)`。
- 单列也能有 TTL：列级 TTL 到期后该列被重置为**默认值**（若定义了 `DEFAULT` 表达式则取该值），适合存一周后就无用的 `debug` 这类大字段。
- 想要「删之前先留一份」可以用物化视图当搬运工，但**不能用 `CREATE TABLE … AS events`**——那会把 TTL 表达式一起复制过去。

## 导读

这篇文章系统梳理了 ClickHouse `TTL` 子句能干的四件事：删除、聚合压缩、重压缩和冷热分层，每一件都配了可直接跑的 DDL。作者反复强调的其实是同一件事——TTL 的落地时机由后台 merge 决定，不是由写入决定，所以「数据何时消失」只能保证「最迟在某次 off-schedule merge 之后」，不能保证即时。文章也点出了几个容易踩的坑：`merge_with_ttl_timeout` 别设太小、`GROUP BY` 要是主键前缀、列级 TTL 会重置成默认值。读完你能直接抄出一套带保留期、带降采样、带列级清理的建表语句。

---

## 引言

如果你在 ClickHouse 中分析的数据随时间增长，可能需要规划按计划移动、删除或汇总较旧的数据。通常，你的选择取决于数据保留要求，以及查询 SLA 是否随数据年龄而变化。例如，对最新数据以最高可用粒度存储所有维度通常是必需的，但对历史数据保留较低细节层级则是可选项。

管理数据生命周期有助于优化存储，也能[提升查询性能](https://clickhouse.com/resources/engineering/clickhouse-query-optimisation-definitive-guide)。ClickHouse 提供了一个简单但强大的数据生命周期管理工具，通过 DDL 语句中的 [`TTL`](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-ttl) 子句来配置。

本文探讨 `TTL` 子句，以及如何用它解决一系列数据管理任务。

**配套视频**：[Using TTL to Manage Data Lifecycles in ClickHouse](https://www.youtube.com/watch?v=tBc2xhMbzTs)

（原文以 768×432 的 YouTube `iframe` 嵌入形式给出，译文改用上面的普通链接。）

## 自动删除过期数据 {#automatically-delete-expired-data}

有时保存更早的数据已无意义，可以将其从 ClickHouse 中删除。这通常称为保留策略（retention policy）。数据的删除在后台基于 `TTL` 语句中的条件自动完成。

假设我们有 `events` 表，想删除所有超过一个月的记录：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (event, time)
TTL time + INTERVAL 1 MONTH DELETE;
```

我们加上了 `TTL` 语句并使用 `DELETE` 操作，条件是 `time + INTERVAL 1 MONTH`。当某条记录的 `time` 列值距今超过一个月时，它就会被删除。

**注意**，记录删除是异步的后台过程，过期记录可能在一段时间内仍然可查。

试着插入几条记录，包括一条已过期的：

```sql
INSERT INTO events VALUES('error', now() - interval 2 month, 123), ('error', now(), 123);
```

插入后立刻查询，两条记录都还在表里：

```sql
SELECT * FROM events;
```

```shell
┌─event─┬────────────────time─┬─value─┐
│ error │ 2022-11-24 09:34:44 │   123 │
│ error │ 2023-01-24 09:34:44 │   123 │
└───────┴─────────────────────┴───────┘
```

过期记录会在周期性调度的「计划外（off-schedule）merge」中被后台删除。稍等一段时间后：

```sql
SELECT * FROM events;
```

```shell
┌─event─┬────────────────time─┬─value─┐
│ error │ 2023-01-24 09:34:44 │   123 │
└───────┴─────────────────────┴───────┘
```

### 控制后台删除的时机 {#managing-background-removal}

后台删除默认每 4 小时发生一次，可以用 [`merge_with_ttl_timeout`](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#merge_with_ttl_timeout) 表设置项来控制：

```sql
CREATE TABLE events
...
TTL time + INTERVAL 1 MONTH DELETE
SETTINGS merge_with_ttl_timeout = 1200;
```

这个设置不要用小于 300 秒的值，否则会造成 I/O 开销并影响集群性能。一段时间之后，我们会发现过期记录已不在表里：

```sql
SELECT * FROM events;
```

```shell
┌─event─┬────────────────time─┬─value─┐
│ error │ 2023-01-24 09:34:44 │   123 │
└───────┴─────────────────────┴───────┘
```

### 过滤哪些行需要删除 {#filter-which-rows-to-delete}

假设我们只想删除某一类记录（例如 `event` 列值为 `error` 的行）。可以在 `TTL` 语句里额外加一个 `WHERE` 子句：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (event, time)
TTL time + INTERVAL 1 MONTH DELETE WHERE event = 'error';
```

现在，只有 `event='error'` 的过期行会被删除：

```sql
INSERT INTO events VALUES('not_error', now() - interval 2 month, 123), ('error', now(), 123);
```

可以确认 `not_error` 那条记录不会被删（尽管它已经超过一个月）：

```sql
SELECT * FROM events;
```

```shell
┌─event─────┬────────────────time─┬─value─┐
│ error     │ 2023-01-24 09:48:05 │   123 │
│ not_error │ 2022-11-24 09:48:05 │   123 │
└───────────┴─────────────────────┴───────┘
```

### 多条删除条件 {#multiple-delete-conditions}

ClickHouse 允许指定多条 TTL 语句，这让我们对「删什么、何时删」有更灵活的粒度。假设我们想在一个月后删除所有非 `error` 事件，而 `error` 事件保留 6 个月：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (event, time)
TTL time + INTERVAL 1 MONTH DELETE WHERE event != 'error',
    time + INTERVAL 6 MONTH DELETE WHERE event = 'error';
```

`TTL` 语句里可以配置任意条规则。

### 把数据移到历史表 {#move-data-to-historical-tables}

在需要「把过期数据从主表删除之前先挪到另一张表」的场景，可以把[物化视图](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)和 `TTL` 语句结合起来用。

假设我们想在把 `error` 事件从 `events` 表删除之前，先搬到 `errors_history` 表。首先创建一个物化视图的目标表，结构与 `events` 表相同：

```sql
CREATE TABLE errors_history (
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (event, time);
```

**注意**，我们不能用 `CREATE TABLE errors_history AS events`，因为那会把 TTL 表达式也一并复制过去，而我们并不想这样。然后创建物化视图触发器，把数据自动写入 `errors_history` 表：

```sql
CREATE MATERIALIZED VIEW errors_history_mv TO errors_history AS
SELECT * FROM events WHERE event = 'error';
```

现在，当我们往 `events` 表插入数据时，`error` 事件也会自动写入 `errors_history` 表。反过来，当 `TTL` 流程从 `events` 表删除记录时，它们仍然留在 `errors_history` 表里。

## 用聚合压缩历史数据 {#compacting-historical-data-using-aggregations}

很多情况下我们并不想删除数据，但可以接受降低细节层级以节省资源。例如，假设我们不想删除 `error` 事件，但一个月之后不再需要按秒的细节，保留按天的聚合数字就够了。

这可以用 `TTL` 语句的 `GROUP BY ... SET` 子句实现：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (toDate(time), event)
TTL time + INTERVAL 1 MONTH GROUP BY toDate(time), event SET value = SUM(value);
```

这里有几点很重要：

* `GROUP BY toDate(time), event` 表达式必须是[主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design)的前缀，所以我们把 `ORDER BY` 也改成了 `(toDate(time), event)`。
* `SET value = SUM(value)` 子句会把 `value` 列设为每组内所有值之和（与查询中 `GROUP BY` 子句的常规行为一致）。
* `time` 列的值在分组时会被随机选取（相当于使用 [`any()` 聚合函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/any/)的行为）。

确认插入如下数据：

```sql
INSERT INTO events VALUES('error', now() - interval 2 month, 123),
                         ('error', now() - interval 2 month, 321);
```

过一段时间，后台 merge 发生后，可以看到数据已被聚合：

```sql
SELECT * FROM events;
```

```shell
┌─event─┬────────────────time─┬─value─┐
│ error │ 2022-11-24 12:36:23 │   444 │
└───────┴─────────────────────┴───────┘
```

## 改变压缩算法 {#changing-compression}

如果删除或聚合数据都不可行，你可能对历史数据的查询 SLA 更宽松。这种情况下，可以考虑对较旧的数据使用更高的[压缩](https://clickhouse.com/resources/engineering/database-compression)等级以节省更多空间。例如，我们可以让 ClickHouse 对超过一个月的数据使用更高等级的 [`LZ4HC`](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#lz4hc) 压缩。为此需要用 `RECOMPRESS` 子句：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64
)
ENGINE = MergeTree
ORDER BY (toDate(time), event)
TTL time + INTERVAL 1 MONTH RECOMPRESS CODEC(LZ4HC(10));
```

注意，重压缩后的数据占用更少空间，但压缩也更耗时，因此会影响插入时间。

## 列级 TTL {#column-level-ttl}

我们也可以用 `TTL` 管理**单个列**的生命周期。假设表里有一个 `debug` 列存着额外的调试信息（例如错误堆栈）。这一列只在第一周有用，却占了很多空间。我们可以让 ClickHouse 在一周后把它重置为默认值：

```sql
CREATE TABLE events
(
    `event` String,
    `time` DateTime,
    `value` UInt64,
    `debug` String TTL time + INTERVAL 1 WEEK
)
ENGINE = MergeTree
ORDER BY (event, time);
```

现在插入一条带 `debug` 值的过期记录：

```sql
INSERT INTO events VALUES('error', now() - interval 1 month, 45, 'a lot of details');
```

一旦 TTL 处理完成，ClickHouse 会把这一列的 `debug` 值重置为空字符串：

```sql
SELECT * FROM events;
```

```shell
┌─event─┬────────────────time─┬─value─┬─debug─┐
│ error │ 2022-12-24 15:13:54 │    45 │       │
└───────┴─────────────────────┴───────┴───────┘
```

注意，ClickHouse 会使用该列的默认值来做 TTL 重置。所以如果存在 `DEFAULT` 表达式，过期列就会被赋予该表达式的值。

> 💡 **译注**：列级 TTL 之所以是「重置成默认值」而不是「删除这一列」，是因为 ClickHouse 的列存格式要求每个 part 的列数、行数严格对齐。物理上删掉旧行在这一列的数据，会破坏整个 part 的列偏移（offset）结构；而写入默认值只是一个等长的重写操作，可以和普通 merge 复用同一套路径。代价是空间要等到 merge 之后才真正释放，并且在默认值本身很大（比如 `DEFAULT` 是一个长字符串）时收益会打折。

## 在冷热存储之间移动数据 {#moving-data-between-hot-and-cold-storage}

对本地部署，可以考虑用存储管理来处理数据。用户通常需要更快但更小的磁盘（称为 hot，如 SSD）以及更大但更慢的磁盘（称为 cold，如 HDD 或 S3）。ClickHouse 支持设置数据策略，当快设备使用率达到某个阈值后，数据会被迁移到慢设备。这种存储策略分两步[配置](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-multiple-volumes_configure)——声明存储列表和策略。

另一种选择是使用 ClickHouse Cloud，它通过对象存储把存储与计算分离，从而避免了这种复杂度。配合针对常查数据（通常是你较新的「热」数据）的智能缓存，分层架构就不再必要了。

{{< figure src="/images/posts/clickhouse/blog-0901-using-ttl-to-manage-data-lifecycles-in-clickhouse/01-flow.svg" caption="TTL 驱动的数据生命周期：同一张表按时间逐级降级——先全粒度保留，到期后按天聚合、换高压缩算法，最后删除或迁往冷存储，每一步都由后台 merge 触发。" >}}

## 小结 {#summary}

ClickHouse 提供了强大的数据生命周期管理工具，能自动完成删除、压缩聚合，以及不同存储类型之间的迁移。压缩聚合与保留策略可以在表级别用 `TTL` 语句配置。用[磁盘策略](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-multiple-volumes)来管理存储，或者直接把 [ClickHouse Cloud](https://clickhouse.com/cloud) 作为可靠的扩展方案。

关于 TTL 的更多细节，见我们[最近发布的指南](https://clickhouse.com/docs/en/guides/developer/ttl/)。

---

## 总结

- **四类动作，一个子句**：`DELETE`（保留期）、`GROUP BY … SET`（降采样）、`RECOMPRESS`（换 codec）、`TO DISK/VOLUME`（冷热分层）都写在 `TTL` 里，可以按时间先后级联，让数据「越老越便宜」。
- **异步是前提不是缺陷**：TTL 只在后台 merge 时生效，默认 4 小时一次；`merge_with_ttl_timeout` 可调，但低于 300 秒会换来持续的 I/O 压力。不要把 TTL 当作「立即删除」来设计，需要即时生效只能用 `ALTER TABLE … DELETE` 这类显式操作。
- **降采样有硬约束**：`GROUP BY` 表达式必须是主键前缀，否则需要改 `ORDER BY`；分组内未被聚合的列（如 `time`）取值随机，相当于 `any()`。
- **列级 TTL 是重置而非删除**：到期后该列被写成默认值（有 `DEFAULT` 时取 `DEFAULT`），物理空间要等 merge 后才释放。
- **搬历史数据不要用 `AS` 建表**：`CREATE TABLE x AS events` 会连 TTL 一起复制，导致历史表自己也过期；手动写列定义更安全。
- 边界：如果只是想降低存储成本、又完全不需要历史明细，直接 `DELETE` 比「先聚合再删原始」简单；聚合只在「行数至少减少 10 倍」时才值得做。
