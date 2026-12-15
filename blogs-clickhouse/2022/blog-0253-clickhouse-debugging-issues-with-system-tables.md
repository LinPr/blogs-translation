# 系统表：窥视 ClickHouse 内部的窗口

> 原文标题：System Tables and a Window into the Internals of ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables
> 发布日期：2022-12-21
> 原文作者：Derek Chia

---

## 核心要点

- `system` 库里的表是**只读虚拟表**，不能 drop 或 alter，但可以 detach 分区、用 TTL 清理老记录；大部分存内存，`metric_log` / `query_log` / `part_log` 这类日志表默认落盘（MergeTree 引擎），重启后仍可分析。
- 排查第一步是 `SELECT * FROM system.settings WHERE changed`：先确认哪些设置偏离了默认值，再判断是否影响行为。
- `system.query_log` 里**每条成功查询会有两行**：`QueryStart` 与 `QueryFinish`；只有 `QueryFinish` 才记录耗时与资源，按 `query_duration_ms` 或 `memory_usage` 排序即可找慢查询与内存大户。
- 失败查询看 `ExceptionBeforeStart` 与 `ExceptionWhileProcessing` 两类；`system.errors` 给出错误码、触发次数、最近一次错误信息与 `last_error_trace`。
- 写入侧看 `system.part_log`（`NewPart` 是否及时产生、`MergeParts` 是否报错）与 `system.mutations`（`is_done=0` 即卡住的 mutation）；`system.merges` 与 `system.moves` 分别对应合并与跨卷搬迁的进度。
- **system 表查询只在本节点执行**：要拿全集群数据必须用 `clusterAllReplicas('default', system.processes)` 这类表函数。

## 导读

ClickHouse 出问题时，答案几乎总在 `system` 库里——但系统表有几十张，从哪张开始查是有顺序的。这篇文章按「配置 → 慢查询 → 失败查询 → 错误统计 → 写入与合并 → 磁盘占用 → 节点搬迁 → 全集群」组织了 10 个实战查询，每条都配了真实输出。它的价值不在语法，而在给出了一条可复用的排查路径，以及几个容易踩的坑：`query_log` 的双行记录、`system.merges` 里用 `(elapsed / percent) - elapsed` 估算 ETA、以及默认只在本地节点执行。文中还提到 ClickHouse Cloud 默认用 ZSTD 而非 LZ4，以及一个压缩比低到 0.038 的真实例子。

![system-tables-splash.jpg](https://clickhouse.com/uploads/large_system_tables_splash_a1fc29fa1f.jpg)

有没有想过在 ClickHouse 里怎么排查一个问题？需要一个特定统计项，或者好奇用户正在执行哪些查询、哪些查询在失败？又或者你需要确认当前生效的设置？别找了，答案就在系统表里！本文我们探索 ClickHouse 的系统表，并用实例演示我们 ClickHouse 支持团队是如何用它们排查问题、理解你的集群使用情况的。

## 系统表入门

ClickHouse 里的系统表是虚拟表，提供关于服务器状态、进程和运行环境的信息。这些系统表位于 `system` 数据库中，对用户只可读取。它们不能被 drop 或 alter，但分区可以被 detach，老记录可以用 TTL 删除。系统表让人得以深入了解 ClickHouse 的内部运作，在优化查询、监控系统性能或排查系统崩溃时，都是宝贵的信息来源。

总体而言，ClickHouse 里有几类系统表，其中一些有用的表包含与你的 [`database`](https://clickhouse.com/docs/en/operations/system-tables/databases)、[`tables`](https://clickhouse.com/docs/en/operations/system-tables/tables)、[`columns`](https://clickhouse.com/docs/en/operations/system-tables/columns) 和 [`parts`](https://clickhouse.com/docs/en/operations/system-tables/parts) 相关的系统信息。还有一些表展示实时信息，例如 [`metrics`](https://clickhouse.com/docs/en/operations/system-tables/metrics) 与 [`events`](https://clickhouse.com/docs/en/operations/system-tables/events)，提供当前系统事件的快照视图。用户也可以在系统日志表里找到历史记录，例如 [`metric_log`](https://clickhouse.com/docs/en/operations/system-tables/metric_log)、[`query_log`](https://clickhouse.com/docs/en/operations/system-tables/query_log)、[`part_log`](https://clickhouse.com/docs/en/operations/system-tables/part_log) 等。在集群中，[`distribution_queue`](https://clickhouse.com/docs/en/operations/system-tables/distribution_queue) 与 [`replication_queue`](https://clickhouse.com/docs/en/operations/system-tables/replication_queue) 可用于排查分布式部署的问题。与[设置](https://clickhouse.com/docs/en/operations/system-tables/settings)、[用户](https://clickhouse.com/docs/en/operations/system-tables/users)和[角色](https://clickhouse.com/docs/en/operations/system-tables/roles)相关的表，也提供了当前配置与用户权限的信息。

大多数系统表把数据存在内存里，但 `metric_log`、`query_log`、`part_log` 这类系统日志表使用 MergeTree 表引擎，默认把数据存到文件系统上。这种持久化存储确保服务器重启后日志仍可用于分析。

## 系统表在哪？

完整的系统表清单可以通过 `SHOW TABLES FROM system` 语句获取。你也可以在我们的[文档](https://clickhouse.com/docs/en/operations/system-tables/)里找到大多数系统表的详细说明。

```
SHOW TABLES FROM system

┌─name───────────────────────────┐
│ aggregate_function_combinators │
│ asynchronous_inserts           │
│ asynchronous_metric_log        │
│ asynchronous_metric_log_0      │
│ asynchronous_metrics           │
│ backups                        │
│ build_options                  │
│ certificates                   │
│ clusters                       │
│ collations                     │
│ columns                        │
│ contributors                   │
│ current_roles                  │
│ data_skipping_indices          │
│ data_type_families             │
│ databases                      │
```

和任何其他表一样，我们可以执行常规的 select 查询，例如 `SELECT * FROM system.databases`，从指定表里取出记录。

```
SELECT *
FROM system.databases
LIMIT 2
FORMAT Vertical

Row 1:
──────
name:          INFORMATION_SCHEMA
engine:        Memory
data_path:     /var/lib/clickhouse/
metadata_path:
uuid:          00000000-0000-0000-0000-000000000000
comment:

Row 2:
──────
name:          blogs
engine:        Replicated
data_path:     /var/lib/clickhouse/store/
metadata_path: /var/lib/clickhouse/store/912/9125f586-0e3f-48f6-85b0-ccc76380e1a2/
uuid:          9125f586-0e3f-48f6-85b0-ccc76380e1a2
comment:

2 rows in set. Elapsed: 0.001 sec.
```

在这些表上做聚合，可以让我们写出更复杂的查询，更深入地理解 ClickHouse 的状态。

```
SELECT
    engine,
    count() AS count
FROM system.databases
GROUP BY engine

┌─engine─────┬─count─┐
│ Memory     │     2 │
│ Atomic     │     1 │
│ Replicated │     8 │
└────────────┴───────┘

3 rows in set. Elapsed: 0.015 sec.
```

那么，从系统表里能获得哪些有价值的洞察？

## 查询系统表的实用技巧

这一节我们会介绍一些有用的系统表，它们能帮助回答使用 ClickHouse 时的常见问题。

### 哪些设置被改过、偏离了默认值？

首先，我们从查看（[`system.settings`](https://clickhouse.com/docs/en/operations/system-tables/settings)）列表开始，找出偏离默认值的设置。排查问题时，这是绝佳的第一步，用来分析被改动的设置是否可能影响系统行为。

```
SELECT *
FROM system.settings
WHERE changed
LIMIT 2
FORMAT Vertical

Row 1:
──────
name:        max_insert_threads
value:       4
changed:     1
description: The maximum number of threads to execute the INSERT SELECT query. Values 0 or 1 means that INSERT SELECT is not run in parallel. Higher values will lead to higher memory usage. Parallel INSERT SELECT has effect only if the SELECT part is run on parallel, see 'max_threads' setting.
min:         ᴺᵁᴸᴸ
max:         ᴺᵁᴸᴸ
readonly:    0
type:        UInt64

Row 2:
──────
name:        max_threads
value:       60
changed:     1
description: The maximum number of threads to execute the request. By default, it is determined automatically.
min:         ᴺᵁᴸᴸ
max:         ᴺᵁᴸᴸ
readonly:    0
type:        MaxThreads

2 rows in set. Elapsed: 0.003 sec.
```

### 哪些查询跑得久？哪些查询占内存最多？

接下来，我们深入查询日志表（[`system.query_log`](https://clickhouse.com/docs/en/operations/system-tables/query_log/)），它保存了关于已执行查询的大量信息。它通常是识别长耗时、内存密集或失败查询的首选表。

用下面的查询，我们可以生成一份执行时间最长的查询概览。我们还选取了 `memory_usage`、`userCPU`、`systemCPU` 等其他列，以窥见所消耗的资源。除此之外，函数 [normalizedQueryHash](https://clickhouse.com/docs/en/sql-reference/functions/string-functions/#normalizedqueryhash) 会把相似的查询哈希成相同的 64 位哈希值，让我们可以把这些值进一步聚合，监控同类查询的性能表现。

同一个查询也可以用来找占用内存最多的查询，只需把排序键换成 `memory_usage`。注意，**每条成功的查询都会在 `query_log` 里产生两条记录**：第一条的类型是 `QueryStart`，最后一条是 `QueryFinish`。我们特别关心 `QueryFinish` 的记录，因为它们会记录执行查询所花的时间和资源。

```
SELECT
    type,
    event_time,
    query_duration_ms,
    initial_query_id,
    formatReadableSize(memory_usage) AS memory,
    `ProfileEvents.Values`[indexOf(`ProfileEvents.Names`, 'UserTimeMicroseconds')] AS userCPU,
    `ProfileEvents.Values`[indexOf(`ProfileEvents.Names`, 'SystemTimeMicroseconds')] AS systemCPU,
    normalizedQueryHash(query) AS normalized_query_hash,
    substring(normalizeQuery(query) AS query, 1, 100)
FROM system.query_log
ORDER BY query_duration_ms DESC
LIMIT 2
FORMAT Vertical

Row 1:
──────
type:                                     QueryFinish
event_time:                               2022-11-26 11:50:14
query_duration_ms:                        600802
initial_query_id:                         feb4c490-b420-47d3-a7ee-8c87fc68bf45
memory:                                   631.64 MiB
userCPU:                                  27404274713
systemCPU:                                234596117
normalized_query_hash:                    17959601262672325984
substring(normalizeQuery(query), 1, 100): SELECT count() AS c FROM wikistat GROUP BY time

Row 2:
──────
type:                                     QueryFinish
event_time:                               2022-11-26 15:05:39
query_duration_ms:                        545026
initial_query_id:                         8196b460-7a6a-434e-9324-14fc765a9a76
memory:                                   690.21 MiB
userCPU:                                  28103266351
systemCPU:                                324925435
normalized_query_hash:                    8457232685578498203
substring(normalizeQuery(query), 1, 100): SELECT `time`, count() AS `c` FROM `default`.`wikistat` GROUP BY `time` ORDER BY `time` ASC WITH FIL

2 rows in set. Elapsed: 0.244 sec. Processed 8.49 million rows, 4.70 GB (34.75 million rows/s., 19.22 GB/s.)
```

### 哪些查询失败了？

并非所有查询都写得完美，有些会执行失败。`ExceptionBeforeStart` 与 `ExceptionWhileProcessing` 是查询执行时可能发生的两类异常事件。下面这个查询会筛选出这些异常，展示异常消息与堆栈，以及 `used_aggregate_functions` 等列。这些信息对排查问题很有帮助。

```
SELECT
    type,
    query_start_time,
    query_duration_ms,
    query_id,
    query_kind,
    is_initial_query,
    normalizeQuery(query) AS normalized_query,
    concat(toString(read_rows), ' rows / ', formatReadableSize(read_bytes)) AS read,
    concat(toString(written_rows), ' rows / ', formatReadableSize(written_bytes)) AS written,
    concat(toString(result_rows), ' rows / ', formatReadableSize(result_bytes)) AS result,
    formatReadableSize(memory_usage) AS `memory usage`,
    exception,
    concat('\n', stack_trace) AS stack_trace,
    user,
    initial_user,
    multiIf(empty(client_name), http_user_agent, concat(client_name, ' ', toString(client_version_major), '.', toString(client_version_minor), '.', toString(client_version_patch))) AS client,
    client_hostname,
    databases,
    tables,
    columns,
    used_aggregate_functions,
    used_aggregate_function_combinators,
    used_database_engines,
    used_data_type_families,
    used_dictionaries,
    used_formats,
    used_functions,
    used_storages,
    used_table_functions,
    thread_ids,
    ProfileEvents,
    Settings
FROM system.query_log
WHERE type IN ['3', '4']
ORDER BY query_start_time DESC
LIMIT 1
FORMAT Vertical

Row 1:
──────
type:                                ExceptionBeforeStart
query_start_time:                    2022-12-12 09:50:52
query_duration_ms:                   0
query_id:                            eec8ab27-51a6-4cde-ae3d-c306c13de5eb
query_kind:                          Select
is_initial_query:                    1
normalized_query:                    select x from taxi_zone_dictionary
read:                                0 rows / 0.00 B
written:                             0 rows / 0.00 B
result:                              0 rows / 0.00 B
memory usage:                        0.00 B
exception:                           Code: 47. DB::Exception: Missing columns: 'x' while processing query: 'SELECT x FROM taxi_zone_dictionary', required columns: 'x'. (UNKNOWN_IDENTIFIER) (version 22.11.1.1360 (official build))
stack_trace:
0. DB::Exception::Exception(std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>> const&, int, bool) @ 0xbd145e8 in /usr/bin/clickhouse
1. DB::TreeRewriterResult::collectUsedColumns(std::__1::shared_ptr<DB::IAST> const&, bool, bool) @ 0x10ad376c in /usr/bin/clickhouse
2. DB::TreeRewriter::analyzeSelect(std::__1::shared_ptr<DB::IAST>&, DB::TreeRewriterResult&&, DB::SelectQueryOptions const&, std::__1::vector<DB::TableWithColumnNamesAndTypes, std::__1::allocator<DB::TableWithColumnNamesAndTypes>> const&, std::__1::vector<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>, std::__1::allocator<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>>> const&, std::__1::shared_ptr<DB::TableJoin>) const @ 0x10ad7fac in /usr/bin/clickhouse
3. ? @ 0x1083b550 in /usr/bin/clickhouse
4. DB::InterpreterSelectQuery::InterpreterSelectQuery(std::__1::shared_ptr<DB::IAST> const&, std::__1::shared_ptr<DB::Context> const&, std::__1::optional<DB::Pipe>, std::__1::shared_ptr<DB::IStorage> const&, DB::SelectQueryOptions const&, std::__1::vector<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>, std::__1::allocator<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>>> const&, std::__1::shared_ptr<DB::StorageInMemoryMetadata const> const&, std::__1::shared_ptr<DB::PreparedSets>) @ 0x10838454 in /usr/bin/clickhouse
5. DB::InterpreterSelectWithUnionQuery::
buildCurrentChildInterpreter(std::__1::shared_ptr<DB::IAST> const&, std::__1::vector<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>, std::__1::allocator<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>>> const&) @ 0x108d1dcc in /usr/bin/clickhouse
6. DB::InterpreterSelectWithUnionQuery::
InterpreterSelectWithUnionQuery(std::__1::shared_ptr<DB::IAST> const&, std::__1::shared_ptr<DB::Context>, DB::SelectQueryOptions const&, std::__1::vector<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>, std::__1::allocator<std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>>>> const&) @ 0x108cfb68 in /usr/bin/clickhouse
7. DB::InterpreterFactory::get(std::__1::shared_ptr<DB::IAST>&, std::__1::shared_ptr<DB::Context>, DB::SelectQueryOptions const&) @ 0x107fe174 in /usr/bin/clickhouse
8. ? @ 0x10b70ab8 in /usr/bin/clickhouse
9. DB::executeQuery(std::__1::basic_string<char, std::__1::char_traits<char>, std::__1::allocator<char>> const&, std::__1::shared_ptr<DB::Context>, bool, DB::QueryProcessingStage::Enum) @ 0x10b6e684 in /usr/bin/clickhouse
10. DB::TCPHandler::runImpl() @ 0x11637db0 in /usr/bin/clickhouse
11. DB::TCPHandler::run() @ 0x11648ec4 in /usr/bin/clickhouse
12. Poco::Net::TCPServerConnection::start() @ 0x1225a98c in /usr/bin/clickhouse
13. Poco::Net::TCPServerDispatcher::run() @ 0x1225c520 in /usr/bin/clickhouse
14. Poco::PooledThread::run() @ 0x12416c5c in /usr/bin/clickhouse
15. Poco::ThreadImpl::runnableEntry(void*) @ 0x12414524 in /usr/bin/clickhouse
16. start_thread @ 0x7624 in /usr/lib/aarch64-linux-gnu/libpthread-2.31.so
17. ? @ 0xd149c in /usr/lib/aarch64-linux-gnu/libc-2.31.so

user:                                default
initial_user:                        default
client:                              ClickHouse 22.10.2
client_hostname:                     derek-clickhouse
databases:                           []
tables:                              []
columns:                             []
used_aggregate_functions:            []
used_aggregate_function_combinators: []
used_database_engines:               []
used_data_type_families:             []
used_dictionaries:                   []
used_formats:                        []
used_functions:                      []
used_storages:                       []
used_table_functions:                []
thread_ids:                          []
ProfileEvents:                       {}
Settings:                            {}

1 row in set. Elapsed: 0.019 sec.
```

### 常见的错误有哪些？

接下来我们看 [`system.errors`](https://clickhouse.com/docs/en/operations/system-tables/errors) 表。这张表包含错误码以及每个错误被触发的次数。此外，我们还能看到错误最近一次发生的时间，以及确切的错误消息。`last_error_trace` 列还包含用于调试的[堆栈](https://clickhouse.com/docs/en/operations/system-tables/stack_trace)，有助于内省服务器状态。

```
SELECT
    name,
    code,
    value,
    last_error_time,
    last_error_message,
    last_error_trace AS remote
FROM system.errors
LIMIT 1
FORMAT Vertical

Row 1:
──────
name:               CANNOT_READ_FROM_ISTREAM
code:               23
value:              1016
last_error_time:    2022-12-21 11:43:06
last_error_message: Cannot read from istream at offset 0
remote:             [228387450,270427334,306047695,310642709,310640492,
310861745,310860816,310860718,315390197,129746296,129744797,229143926,
229154103,229129110,229149953,140698656110089,140698655211827]

1 row in set. Elapsed: 0.002 sec.
```

### 插入行的时候，有没有在产生 part？

MergeTree 家族里的引擎设计上会先把数据以小 part 的形式快速写进表，随后在后台[把这些 part 合并成更大的 part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/)。要确认插入的行是否已成功作为 part 写入磁盘，我们可以查看 [`system.part_log`](https://clickhouse.com/docs/en/operations/system-tables/part_log/)，检查新 part 是否被及时创建。

```
SELECT
    event_time,
    event_time_microseconds,
    rows
FROM system.part_log
WHERE (database = 'default') AND (table = 'github_events') AND (event_type IN ['NewPart'])
ORDER BY event_time ASC
LIMIT 10

┌──────────event_time─┬────event_time_microseconds─┬───rows─┐
│ 2022-12-12 10:54:42 │ 2022-12-12 10:54:42.373583 │ 573440 │
│ 2022-12-12 10:54:45 │ 2022-12-12 10:54:45.116786 │ 507904 │
│ 2022-12-12 10:54:47 │ 2022-12-12 10:54:47.374676 │ 312032 │
│ 2022-12-12 10:54:49 │ 2022-12-12 10:54:49.598769 │ 434176 │
│ 2022-12-12 10:54:51 │ 2022-12-12 10:54:51.824833 │ 368638 │
│ 2022-12-12 10:54:53 │ 2022-12-12 10:54:53.964555 │ 548864 │
│ 2022-12-12 10:54:56 │ 2022-12-12 10:54:56.286868 │ 524288 │
│ 2022-12-12 10:54:58 │ 2022-12-12 10:54:58.892573 │ 253948 │
│ 2022-12-12 10:55:01 │ 2022-12-12 10:55:01.404872 │ 450560 │
│ 2022-12-12 10:55:03 │ 2022-12-12 10:55:03.630993 │ 328850 │
└─────────────────────┴────────────────────────────┴────────┘

10 rows in set. Elapsed: 0.012 sec. Processed 4.96 thousand rows, 292.42 KB (404.05 thousand rows/s., 23.80 MB/s.)
```

### 进行中的 merge 状态如何？

新创建的 part 会不断在后台被合并，我们可以用 [`system.merges`](https://clickhouse.com/docs/en/operations/system-tables/merges) 表观察长时间运行的 merge。耗时很长的 merge 可能意味着某些系统资源（如 CPU、磁盘 IO）已经饱和。

```
SELECT
    hostName(),
    database,
    table,
    round(elapsed, 0) AS time,
    round(progress, 4) AS percent,
    formatReadableTimeDelta((elapsed / progress) - elapsed) AS ETA,
    num_parts,
    formatReadableSize(memory_usage) AS memory_usage,
    result_part_name
FROM system.merges
ORDER BY (elapsed / percent) - elapsed ASC
FORMAT Vertical

Row 1:
──────
hostName():       c-mint-mb-85-server-0
database:         default
table:            minicrawl
time:             831
percent:          0.6428
ETA:              7 minutes and 41 seconds
num_parts:        6
memory_usage:     1.50 GiB
result_part_name: all_839_1124_4

2 rows in set. Elapsed: 0.360 sec.
```

### 有没有出错的 part？

要识别 part 合并过程中的错误，我们同样可以查看 [`system.part_log`](https://clickhouse.com/docs/en/operations/system-tables/part_log/) 表，找出某个事件类型下 data part 错误发生的次数。错误码会被[解析](https://clickhouse.com/docs/en/sql-reference/functions/other-functions/#errorcodetoname)成对应的错误名，作为一种反馈机制，帮助我们调整查询或补充资源。完整的错误码与名称列表可以在[这里](https://github.com/ClickHouse/ClickHouse/blob/master/src/Common/ErrorCodes.cpp)找到。

```
SELECT
    event_date,
    event_type,
    table,
    error AS error_code,
    errorCodeToName(error) AS error_code_name,
    count() as c
FROM system.part_log
WHERE (error_code != 0) AND (event_date > (now() - toIntervalMonth(1)))
GROUP BY
    event_date,
    event_type,
    error,
    table
ORDER BY
    event_date DESC,
    event_type ASC,
    table ASC,
    error ASC

┌─event_date─┬─event_type───┬─table──┬─error_code─┬─error_code_name─────────┬────c────┐
│ 2022-12-12 │ MergeParts   │ events │        241 │ MEMORY_LIMIT_EXCEEDED   │      77 │
│ 2022-12-06 │ MergeParts   │ events │        241 │ MEMORY_LIMIT_EXCEEDED   │      16 │
│ 2022-11-28 │ NewPart      │ x      │        389 │ INSERT_WAS_DEDUPLICATED │      38 │
│ 2022-11-28 │ NewPart      │ x      │        394 │ QUERY_WAS_CANCELLED     │       1 │
│ 2022-11-28 │ MergeParts   │ events │        236 │ ABORTED                 │      25 │
│ 2022-11-28 │ MutatePart   │ events │        236 │ ABORTED                 │      68 │
│ 2022-11-27 │ MergeParts   │ events │        236 │ ABORTED                 │       1 │
│ 2022-11-27 │ MutatePart   │ events │        236 │ ABORTED                 │       9 │
│ 2022-11-26 │ MergeParts   │ events │        236 │ ABORTED                 │      26 │
│ 2022-11-26 │ MutatePart   │ events │        236 │ ABORTED                 │     282 │
│ 2022-11-25 │ NewPart      │ x      │        394 │ QUERY_WAS_CANCELLED     │       1 │
│ 2022-11-25 │ MutatePart   │ events │        236 │ ABORTED                 │      14 │
│ 2022-11-24 │ MergeParts   │ events │        236 │ ABORTED                 │      55 │
│ 2022-11-24 │ MergeParts   │ events │        241 │ MEMORY_LIMIT_EXCEEDED   │     158 │
│ 2022-11-24 │ DownloadPart │ events │       1000 │ POCO_EXCEPTION          │       4 │
│ 2022-11-24 │ MutatePart   │ events │        236 │ ABORTED                 │     119 │
│ 2022-11-23 │ MergeParts   │ events │        241 │ MEMORY_LIMIT_EXCEEDED   │     174 │
│ 2022-11-23 │ DownloadPart │ events │       1000 │ POCO_EXCEPTION          │      12 │
│ 2022-11-22 │ MergeParts   │ events │        241 │ MEMORY_LIMIT_EXCEEDED   │      70 │
└────────────┴──────────────┴────────┴────────────┴─────────────────────────┴─────────┘

19 rows in set. Elapsed: 0.008 sec. Processed 73.25 thousand rows, 1.61 MB (8.99 million rows/s., 198.00 MB/s.)
```

### 有没有卡住的长耗时 mutation？

[ALTER](https://clickhouse.com/docs/en/sql-reference/statements/alter/) 查询也称为 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter/#mutations)，它通过重写整个 data part 来修改表数据。因此这是个资源密集的操作，如果需要修改的 part 很多，就可能花很长时间才能完成，并可能影响正常的 merge 操作。下面的查询列出进行中的 mutation，并在有失败时显示失败原因。

```
SELECT
    database,
    table,
    mutation_id,
    command,
    create_time,
    parts_to_do_names,
    parts_to_do,
    is_done,
    latest_failed_part,
    latest_fail_time,
    latest_fail_reason
FROM system.mutations
WHERE NOT is_done
ORDER BY create_time DESC


Row 1:
──────
database:           default
table:              events_wide_new
mutation_id:        0000000001
command:            DROP COLUMN col798
create_time:        2022-12-12 16:19:53
parts_to_do_names:  ['20221212_6_41_2_86','20221212_42_71_2_86','20221212_72_99_2_86','20221212_106_139_2']
parts_to_do:        4
is_done:            0
latest_failed_part:
latest_fail_time:   1970-01-01 00:00:00
latest_fail_reason:

1 row in set. Elapsed: 0.002 sec.
```

### 这些表占了多少磁盘空间？

ClickHouse 默认用 [LZ4 压缩编解码器](https://clickhouse.com/docs/en/native-protocol/compression)把数据压缩得很好（在 ClickHouse Cloud 里我们实际用的是 ZSTD——原因详见[这里](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)）。但有时我们会好奇每张表占了多少磁盘空间。下面的查询利用 [`system.parts`](https://clickhouse.com/docs/en/operations/system-tables/parts) 表，展示每张非系统表总共占用的磁盘空间（`total_bytes_on_disk`）、压缩后 data part 的总大小（`data_compressed_bytes`），以及这些 data part 未压缩时的大小（`data_uncompressed_bytes`）。在下面的例子里，从 `compression_ratio` 列可以看出压缩后的数据只占不到 40% 的磁盘空间！如果你想进一步压缩存储，可以看我们关于[用 Schema 与 Codec 优化 ClickHouse](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 的博客。

```
SELECT
    hostName(),
    database,
    table,
    sum(rows) AS rows,
    formatReadableSize(sum(bytes_on_disk)) AS total_bytes_on_disk,
    formatReadableSize(sum(data_compressed_bytes)) AS total_data_compressed_bytes,
    formatReadableSize(sum(data_uncompressed_bytes)) AS total_data_uncompressed_bytes,
    round(sum(data_compressed_bytes) / sum(data_uncompressed_bytes), 3) AS compression_ratio
FROM system.parts
WHERE database != 'system'
GROUP BY
    hostName(),
    database,
    table
ORDER BY sum(bytes_on_disk) DESC FORMAT Vertical

Row 1:
──────
hostName():                    c-mint-mb-85-server-0
database:                      default
table:                         reddit
rows:                          9946243959
total_bytes_on_disk:           718.47 GiB
total_data_compressed_bytes:   717.39 GiB
total_data_uncompressed_bytes: 2.22 TiB
compression_ratio:             0.315

Row 2:
──────
hostName():                    c-mint-mb-85-server-0
database:                      default
table:                         wikistat
rows:                          417565645200
total_bytes_on_disk:           579.44 GiB
total_data_compressed_bytes:   554.31 GiB
total_data_uncompressed_bytes: 14.12 TiB
compression_ratio:             0.038

2 rows in set. Elapsed: 0.004 sec.
```

### 正在搬迁的 part 状态如何？

除了 part 在后台合并，part 与分区还可以在磁盘与卷之间搬迁。例如常见做法是先把最近写入的 part 存在热卷（SSD）上，超过一定年龄后自动搬到冷卷（HDD）。这个操作可以用 [TTL 子句](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-ttl)完成，也可以用 [ALTER 语句](https://clickhouse.com/docs/en/sql-reference/statements/alter/partition/#move-partitionpart)触发。part 搬迁过程中，我们可以用[新近引入](https://clickhouse.com/docs/en/whats-new/changelog/#-clickhouse-release-2212-2022-12-15)的 `system.moves` 表监控状态，查看已耗时与目标磁盘。下面的查询显示一个 part（`all_1_22_2`）正搬到 s3 磁盘。

```
ALTER TABLE ontime MOVE PART 'all_1_22_2' TO VOLUME 'external';
```

```
SELECT *
FROM system.moves FORMAT Vertical

Row 1:
──────
database:                 default
table:                    ontime
elapsed:                  8.900590354
target_disk_name:         s3
target_disk_path:         /var/lib/clickhouse/disks/s3_disk/
part_name:                all_1_22_2
part_size:                1643771811
thread_id:                10071

1 row in set. Elapsed: 0.160 sec.
```

### 从集群的所有节点查询系统表

在集群里查询系统表时要注意，查询只在发出查询的本地节点上执行。要从带分片与副本的集群所有节点取到记录，我们需要用 [clusterAllReplicas](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster/) 表函数。下面的查询发往一个有两个分片、每个分片两个副本的集群。从 [hostName](https://clickhouse.com/docs/en/sql-reference/functions/other-functions/#hostname) 可以看出，结果行来自全部四个节点。

```
SELECT
    hostName(),
    is_initial_query,
    query_id,
    initial_query_id,
    query
FROM clusterAllReplicas('default', system.processes)
FORMAT Vertical

Row 1:
──────
hostName():       c-mint-mb-85-server-0
is_initial_query: 1
query_id:         c8f1cfb2-7eed-4ecd-a303-cc20ef5d9d0f
initial_query_id: c8f1cfb2-7eed-4ecd-a303-cc20ef5d9d0f
query:            SELECT
    hostName(),
    is_initial_query,
    query_id,
    initial_query_id,
    query
FROM clusterAllReplicas('default', system.processes) FORMAT Vertical

Row 2:
──────
hostName():       c-mint-mb-85-server-1
is_initial_query: 0
query_id:         e487bae2-0886-46ef-8510-87c218f45332
initial_query_id: c8f1cfb2-7eed-4ecd-a303-cc20ef5d9d0f
query:            SELECT hostName(), `is_initial_query`, `query_id`, `initial_query_id`, `query` FROM `system`.`processes`

Row 3:
──────
hostName():       c-mint-mb-85-server-2
is_initial_query: 0
query_id:         271abbde-64b9-46ea-9391-9f402cc013ef
initial_query_id: c8f1cfb2-7eed-4ecd-a303-cc20ef5d9d0f
query:            SELECT hostName(), `is_initial_query`, `query_id`, `initial_query_id`, `query` FROM `system`.`processes`

3 rows in set. Elapsed: 0.006 sec.
```

> 💡 **译注**：为什么 system 表查询默认只打本地节点？因为 `system.*` 是**节点本地的虚拟表**，它读的是该进程自己的内存结构与本地磁盘上的日志文件，分布式表机制在这里不生效。这也是 `query_log`、`part_log` 必须逐节点看的原因：副本之间的日志并不共享，要拼出全集群视图只能靠 `clusterAllReplicas`（或 `remote`/`cluster` 表函数）主动扇出。

{{< figure src="/images/posts/clickhouse/blog-0253-clickhouse-debugging-issues-with-system-tables/01-flow.svg" caption="排查 ClickHouse 问题的取数顺序：配置 → 查询日志 → 错误统计 → 写入与合并 → 全集群，每层对应不同的 system 表。" >}}

## 结论

本文介绍了如何用系统表查询 ClickHouse 的当前与历史状态，并给出了用系统表回答一些常见问题的示例。在后续文章中，我们会更详细地探索这些表，以及如何用它们监控 ClickHouse 在 INSERT 与 SELECT 查询上的常见挑战。

---

## 总结

- **先配置、再查询、后写入**：`system.settings WHERE changed` 是最便宜的起点，能排除「设置被人改过」这一类伪故障。
- **`query_log` 要按 `type` 过滤**：一次成功查询留 `QueryStart` 与 `QueryFinish` 两行，不做过滤会让耗时统计翻倍、平均值失真。
- **错误分两个维度看**：`system.errors` 给的是「哪个错误码被触发多少次」这种累计视角，`query_log` 里的 `exception` + `stack_trace` 给的是「这一次具体怎么失败的」这种个案视角，两者互补。
- **写入链路的观测点有三处**：`part_log` 的 `NewPart`（是否落盘）、`merges`（合并是否堆积）、`mutations`（`is_done=0` 是否长期不变）。
- **`system.moves` 是 22.12 才有的新表**：更早的版本只能靠 `system.parts` 里 part 的位置变化间接判断搬迁进度。
- 所有 system 表查询都是节点本地的，跨节点必须显式用 `clusterAllReplicas`，否则会得出「集群只有一台机器」的错误结论。
