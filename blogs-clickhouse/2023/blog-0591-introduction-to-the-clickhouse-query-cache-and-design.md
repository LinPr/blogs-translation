# ClickHouse 查询缓存简介

> 原文标题：Introducing the ClickHouse Query Cache
> 原文链接：https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design
> 发布日期：2023-02-09
> 原文作者：Robert Schulze

---

## 核心要点

- 查询缓存随 **v23.1** 以实验特性（experimental preview）形式加入，位于 [PR #43797](https://github.com/ClickHouse/ClickHouse/pull/43797)，需要先 `SET allow_experimental_query_cache = true` 才能用。
- 默认 TTL 为 **60 秒**，可用 `query_cache_ttl` 在查询级或会话级覆盖；用 `use_query_cache = true` 为单条 `SELECT` 开启缓存。
- 默认单条目上限 **1048576 字节（1 MiB）**。文中示例结果有 1328640 字节，仅超出一点点就被静默跳过，只能靠 `send_logs_level = 'trace'` 才发现。
- 缓存容量、条目数、单条大小、单条记录数都在服务端配置文件的 `<query_cache>` 段里调，**改完必须重启**；示例把 `max_entry_size` 提到 1 GiB 后，同一条查询从 8.45 秒降到 **0.04 秒**。
- 设计上刻意选择**事务不一致**（transactionally inconsistent）：增删改与 merge 不会失效缓存，靠 TTL 兜底，从而避开了 MySQL query cache 在高并发下的扩展性问题。
- 缓存 key 用的是 `SELECT` 的**抽象语法树（AST）**而非查询文本，所以大小写不同的同一查询会命中同一条目。

## 导读

这篇文章回答的是「这条跑 8 秒的报表查询，能不能别每次都重算」。作者用 GitHub Events 数据集（31 亿行）现场演示：开了 `use_query_cache` 却依然跑满 8 秒，查 `system.query_cache` 空空如也，最终从 trace 日志里发现结果比默认 1 MiB 上限大了 1.26 MiB 而被静默丢弃。这段排查过程比结论更有价值——它说明缓存失效往往是**静默**的。后半篇解释 ClickHouse 为什么选择事务不一致的缓存设计，以及 future work 里压缩、落盘、LRU 淘汰等尚未实现的部分。

---

为了让性能最大化，分析型数据库会优化其内部数据存储与处理流水线的每一个环节。但数据库所做的最好的一种工作，是根本不做的工作！缓存是一种特别流行的技术，它通过存储先前计算的结果或访问成本高昂的远端数据来避免无谓的工作。ClickHouse [大量](https://clickhouse.com/docs/en/operations/caches/)使用缓存，例如缓存 DNS 记录、本地与远端（S3）数据、推断出的 schema、编译后的查询以及正则表达式。在今天的博客里，我们介绍 ClickHouse 缓存家族的最新成员——[查询缓存](https://clickhouse.com/docs/en/operations/query-cache/)，它最近随 [v23.1](https://github.com/ClickHouse/ClickHouse/pull/43797) 作为实验性预览特性加入。

## 查询缓存

查询缓存基于这样一个想法：有些场景下，把昂贵的 `SELECT` 查询结果缓存起来是可以接受的，这样后续执行同样的查询就可以直接从缓存返回。取决于查询类型，这能显著降低 ClickHouse Server 的延迟和资源消耗。举个例子，想想 Grafana 或 Apache Superset 这类数据可视化工具，它展示一份过去 24 小时聚合销售额的报表。大多数情况下，一天之内的销售数字变化很慢，我们完全可以接受每三小时才刷新一次报表。从 ClickHouse v23.1 开始，`SELECT` 查询可以带一个「存活时间」（time-to-live），在这段时间内服务器只计算查询的第一次执行，后续执行不再计算，直接从缓存返回。

简单介绍之后，我们来试试查询缓存。这里会用到 [GitHub Events](https://ghe.clickhouse.tech/) 数据集，它包含 2011 年以来 GitHub 平台上的所有事件，总计 31 亿行。如果你想跟着做，请先按[导入说明](https://ghe.clickhouse.tech/#download-the-dataset)把数据集导入 ClickHouse。

由于查询缓存仍是实验特性，我们得先启用它。等查询缓存 GA 之后，这一步就不需要了。

```sql
SET allow_experimental_query_cache = true
```

作为一条昂贵查询的例子，我们来计算[「一天内获得 star 最多的仓库」](https://ghe.clickhouse.tech/#repositories-with-the-most-stars-over-one-day)。在我的 32 核服务器上，这条查询大约要 8 秒完成：

```sql
SELECT
    repo_name,
    toDate(created_at) AS day,
    count() AS stars
FROM github_events
WHERE event_type = 'WatchEvent'
GROUP BY
    repo_name,
    day
ORDER BY count() DESC
LIMIT 1 BY repo_name
LIMIT 50

┌─repo_name──────────────────────────────────────┬────────day─┬─stars─┐
│ 996icu/996.ICU                                 │ 2019-03-28 │ 76056 │
│ M4cs/BabySploit                                │ 2019-09-08 │ 46985 │
│ x64dbg/x64dbg                                  │ 2018-01-06 │ 26459 │
│ [...]                                          │ [...]      │ [...] │
└────────────────────────────────────────────────┴────────────┴───────┘

50 rows in set. Elapsed: 8.998 sec. Processed 232.12 million rows, 2.73 GB (25.80 million rows/s., 303.90 MB/s.)
```

要为一条查询启用缓存，用 [`use_query_cache`](https://clickhouse.com/docs/en/operations/settings/settings#use-query-cache) 设置来运行它。查询缓存对查询结果使用默认 60 秒的存活时间（TTL）。这个超时对本例来说完全够用，但如有需要，可以用 [`query_cache_ttl`](https://clickhouse.com/docs/en/operations/settings/settings#query-cache-ttl) 指定不同的 TTL，既可以在查询级（`SELECT ... SETTINGS query_cache_ttl = 300`），也可以在会话级（`SET query_cache_ttl = 300`）。

```sql
SELECT
    repo_name,
    toDate(created_at) AS day,
    count() AS stars
FROM github_events
WHERE event_type = 'WatchEvent'
GROUP BY
    repo_name,
    day
ORDER BY count() DESC
LIMIT 1 BY repo_name
LIMIT 50
SETTINGS use_query_cache = true

┌─repo_name──────────────────────────────────────┬────────day─┬─stars─┐
│ 996icu/996.ICU                                 │ 2019-03-28 │ 76056 │
│ [...]                                          │ [...]      │ [...] │
└────────────────────────────────────────────────┴────────────┴───────┘

50 rows in set. Elapsed: 8.577 sec. Processed 232.12 million rows, 2.73 GB (27.06 million rows/s., 318.81 MB/s.)
```

带 `SETTINGS use_query_result_cache = true` 的第一次运行会把查询结果存入查询缓存。之后在查询 TTL 内对同一查询的后续执行（同样带 `use_query_cache = true`）会从缓存读取先前算好的结果并立即返回。我们再来跑一次：

```sql
SELECT
    repo_name,
    toDate(created_at) AS day,
    count() AS stars
FROM github_events
WHERE event_type = 'WatchEvent'
GROUP BY
    repo_name,
    day
ORDER BY count() DESC
LIMIT 1 BY repo_name
LIMIT 50
SETTINGS use_query_cache = true

┌─repo_name──────────────────────────────────────┬────────day─┬─stars─┐
│ 996icu/996.ICU                                 │ 2019-03-28 │ 76056 │
│ [...]                                          │ [...]      │ [...] │
└────────────────────────────────────────────────┴────────────┴───────┘

50 rows in set. Elapsed: 8.451 sec. Processed 232.12 million rows, 2.73 GB (27.47 million rows/s., 323.56 MB/s.)
```

出乎意料的是，第二次执行又花了 8 秒多。显然缓存没有被用上。我们深挖一下，看看到底发生了什么。为此先查系统表 `system.query_cache`，看看里面存了哪些查询结果。

```sql
SELECT *
FROM system.query_cache

Ok.

0 rows in set. Elapsed: 0.001 sec.
```

查询缓存确实是空的！执行 `SET send_logs_level = 'trace'` 之后再跑一次查询，问题很快浮出水面。

```text
2023.01.29 12:15:26.592519 [ 1371064 ] {a645c5b7-09a2-456c-bc8b-c506828d3b69} <Trace> QueryCache: Skipped insert (query result too big), new_entry_size_in_bytes: 1328640, new_entry_size_in_rows: 50, query: SELECT repo_name, toDate(created_at) AS day, count() AS stars FROM github_events WHERE event_type = 'WatchEvent' GROUP BY repo_name, day ORDER BY count() DESC LIMIT 1 BY repo_name LIMIT 50 SETTINGS
[...]
2023.01.29 12:15:40.697761 [ 1373583 ] {af02656c-e3e4-41c9-8f48-b8a1db145841} <Trace> QueryCache: No entry found for query SELECT repo_name, toDate(created_at) AS day, count() AS stars FROM github_events WHERE event_type = 'WatchEvent' GROUP BY repo_name, day ORDER BY count() DESC LIMIT 1 BY repo_name LIMIT 50 SETTINGS
```

一条缓存条目至少要 1328640 字节（约 1.26 MiB），而默认的缓存条目上限是 1048576 字节（= 1 MiB）。于是缓存认为查询结果太大了——而且只是微弱超出——就没有存。幸运的是大小阈值可以改。目前它是 ClickHouse 服务端配置文件里的一个服务级（server-level）设置：

```xml
<query_cache>
    <size>1073741824</size>
    <max_entries>1024</max_entries>
    <max_entry_size>1048576</max_entry_size>
    <max_entry_records>30000000</max_entry_records>
</query_cache>
```

为了演示，我们把缓存条目最大字节数 `max_entry_size` 从 1 MiB（= `1'048'576` 字节）改成整个查询缓存的容量 1 GiB（= `1'073'741'824` 字节）。新的设置在服务器重启后生效。可以看到，用同样的方式还可以配置缓存总字节上限、缓存条目最大数量，以及每个缓存条目的最大记录数。

再跑一次查询，就能看到第二次调用由缓存服务，立即返回。

```sql
SELECT
    repo_name,
    toDate(created_at) AS day,
    count() AS stars
FROM github_events
WHERE event_type = 'WatchEvent'
GROUP BY
    repo_name,
    day
ORDER BY count() DESC
LIMIT 1 BY repo_name
LIMIT 50
SETTINGS use_query_cache = true

┌─repo_name──────────────────────────────────────┬────────day─┬─stars─┐
│ 996icu/996.ICU                                 │ 2019-03-28 │ 76056 │
│ [...]                                          │ [...]      │ [...] │
└────────────────────────────────────────────────┴────────────┴───────┘

50 rows in set. Elapsed: 0.04 sec.
```

> 💡 **译注**：这里的关键不是「8 秒变 0.04 秒」，而是那次**静默失败**。ClickHouse 只是往 trace 日志里写一行 `Skipped insert (query result too big)`，查询照常返回正确结果，用户完全无感。所以在生产中启用查询缓存后，第一件事应该是查 `system.query_cache` 里是否真有条目、`system.query_log` 里 `ProfileEvents['QueryCacheHits']` 是否为 1，否则你以为的加速可能根本不存在。

## 查看日志与设置

我们也可以查查询日志里的缓存命中与未命中，并再看一眼 `system.query_cache`：

```sql
SELECT
    query,
    ProfileEvents['QueryCacheHits']
FROM system.query_log
WHERE (type = 'QueryFinish') AND (query LIKE '%github_events%')

[...]

Row 8:
──────
query:
SELECT
    repo_name,
    toDate(created_at) AS day,
    count() AS stars
FROM github_events
WHERE event_type = 'WatchEvent'
GROUP BY
    repo_name,
    day
ORDER BY count() DESC
LIMIT 1 BY repo_name
LIMIT 50
SETTINGS use_query_cache = true
arrayElement(ProfileEvents, 'QueryCacheHits'): 1

SELECT * FROM system.query_cache

Row 1:
──────
key_hash:    SELECT repo_name, toDate(created_at) AS day, count() AS stars FROM github_events WHERE event_type = 'WatchEvent' GROUP BY repo_name, day ORDER BY count() DESC LIMIT 1 BY repo_name LIMIT 50 SETTINGS
expires_at:  2023-01-29 17:55:29
stale:       1
shared:      0
result_size: 1328640

1 row in set. Elapsed: 0.005 sec.
```

可以看到，`system.query_log` 现在也有了我们这条查询的条目。但由于从结果被缓存到现在经过的时间超过了缓存条目的 TTL（默认 60 秒），该条目被标记为「stale」（过期）。这意味着该查询的后续运行不会使用缓存结果，而是去刷新缓存条目。另外注意，查询提供的 `SETTINGS` 子句只显示了一部分。这是因为在查询被用作缓存 key 之前，内部会剪掉所有与查询缓存相关的设置。这可能有点令人困惑，但带来了更自然的缓存行为。

如有需要，可以用下面这些配置更细致地控制缓存行为。与缓存条目大小上限不同，这些设置是查询级或会话级的：

- 有时我们希望只被动使用缓存（= 尝试从缓存读，但不写入），或只主动使用（= 尝试写入，但不从缓存读）。这可以通过 `enable_writes_to_query_cache` 和 `enable_reads_from_query_cache` 实现，两者默认都是 `true`。

- 如果只想缓存昂贵的（就运行时而言）或高频的查询，可以用 `use_query_cache_min_query_duration` 和 `use_query_cache_min_query_runs` 指定查询至少要跑多久（毫秒）和至少要跑多少次，其结果才会被缓存。

- 默认情况下，包含非确定性函数（如 `rand()` 和 `now()`）的查询结果不会被缓存。如有需要，可以用 `query_cache_store_results_of_queries_with_nondeterministic_functions` 改变这一行为。

- 最后，出于安全原因，查询缓存中的条目默认不在用户之间共享。不过可以通过 `query_cache_share_between_users` 让特定的缓存条目对其他用户可读。

## 设计

总的来说，可以把查询缓存分为事务一致（transactionally consistent）与事务不一致（transactionally inconsistent）两类。

在事务一致的缓存中，如果关联 `SELECT` 查询的结果发生变化、甚至可能发生变化，数据库就会让对应缓存条目失效。显而易见的会改变查询结果的操作包括表数据的插入、更新与删除。ClickHouse 还有一些维护性操作（例如 collapse merge）也可能修改表数据。事务一致缓存的概念对 MySQL、PostgreSQL、Oracle 这类有一致性严格预期的 OLTP 数据库尤其有意义。

相比之下，ClickHouse 作为 OLAP 数据库，其查询缓存在设计上就是**事务不一致**的。略微不精确的查询结果是可以容忍的，前提是缓存条目带一个存活时间、到期即失效，并且底层数据在这段时间内只变化一点点。插入、更新、删除以及内部维护操作都不会让缓存条目失效。因此，这一设计避开了[MySQL 的查询缓存](https://dev.mysql.com/doc/refman/5.7/en/query-cache.html)在高吞吐场景下饱受困扰的扩展性问题。

与 MySQL 查询缓存的另一个区别是，ClickHouse 的查询缓存用 `SELECT` 查询的[抽象语法树（AST）](https://en.wikipedia.org/wiki/Abstract_syntax_tree)来引用查询结果，而不是查询文本。这意味着缓存与大小写变化无关，例如 `SELECT 1` 和 `select 1` 会被当作同一条查询。

{{< figure src="/images/posts/clickhouse/blog-0591-introduction-to-the-clickhouse-query-cache-and-design/01-flow.svg" caption="查询缓存的读写路径：查询先被归一化成 AST 并剪掉缓存相关设置，再以该 key 查找条目；未命中则完整执行并把结果回填，TTL 到期的条目在下次写入时被清理。" >}}

## 未来的改进

目前缓存把条目存在一个简单的哈希表里，默认最多 1024 个元素（确切容量可配置）。如果插入新条目时缓存已满，会遍历这个 map 并移除所有过期条目。如果空间仍不够，新条目就不会被插入。用户也可以用 `SYSTEM DROP QUERY CACHE` 语句手动清空缓存内容。我们计划在未来支持更精细的淘汰策略，例如最近最少使用（LRU）或基于大小的淘汰。这将允许用户为读缓存的 `SELECT` 查询指定最低的「新鲜度等级」（与之相对的是为写缓存的查询指定最大 TTL），并在查询流高度倾斜时提供更好的处理。

查询缓存进一步计划中的改进包括：

1. 能够压缩缓存条目，例如用 ZSTD 编解码器；
2. 把缓存条目分页落盘，使其在服务器重启后仍然存活；
3. 缓存子查询与中间查询结果；
4. 更多配置项，以便针对特定用例裁剪缓存，例如按用户的缓存容量或分区缓存。

到目前为止，大家对查询缓存的反馈非常积极，前方还有让人兴奋的事情，敬请期待！

---

## 总结

- **查询缓存是「结果级」缓存，不是执行计划或数据块缓存**，它跳过的不是 I/O 而是整个查询计算过程，因此对「同一条报表查询被反复执行」的场景收益最大，对参数各异的即席查询几乎无用。
- **默认参数很容易静默失效**：60 秒 TTL + 1 MiB 单条上限，对宽表或多列聚合的结果来说 1 MiB 相当紧张。文中 50 行结果就有 1.26 MiB，排查手段是 `send_logs_level = 'trace'` 加 `system.query_cache`。
- **容量类配置必须重启**：`<query_cache>` 里的大小、条目数、单条记录数都是服务端配置，改完不重启不生效；而 `use_query_cache`、`query_cache_ttl`、读写开关、TTL 门槛这些是查询级/会话级，可以动态调。
- **事务不一致是有意的取舍**：OLAP 场景能容忍秒级到分钟级的数据陈旧，换来的是写入和 merge 不需要维护缓存失效，避免了 MySQL query cache 那样在高并发写下的锁与失效风暴。
- **AST 做 key 的好处与代价**：大小写、空白差异不影响命中率，但这也意味着任何会改变 AST 的改写都会打不中缓存——包括你在查询前面加了个注释、或者换了参数绑定方式。
- **还在演进**：压缩、落盘持久化、子查询缓存、LRU 淘汰都还没落地，默认 1024 个条目满了之后新条目直接不插入，这一点在条目多、查询模式分散的环境里要提前评估。
