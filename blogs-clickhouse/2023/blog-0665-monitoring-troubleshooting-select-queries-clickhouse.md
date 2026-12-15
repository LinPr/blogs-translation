# 必备监控查询（二）：SELECT 查询

> 原文标题：Essential Monitoring Queries - part 2 - SELECT Queries
> 原文链接：https://clickhouse.com/blog/monitoring-troubleshooting-select-queries-clickhouse
> 发布日期：2023-01-03
> 原文作者：Camilo Sierra

---

## 核心要点

- 这是「必备监控查询」系列第二篇，主题从 INSERT 转到 **SELECT**：如何读懂服务的查询行为、如何定位最贵的查询、如何验证优化确实生效。
- 最贵的查询靠 `system.query_log` 按 `query_duration_ms` 倒序取 Top 10，一次能拿到查询类型、读取行数/字节、结果集大小、异常与堆栈、客户端、用到的函数与 settings。
- 验证优化效果有两招：用两个 `query_id` 对比 `ProfileEvents` 的差异（`HAVING v1 != v2`），或用 `SET send_logs_level = 'trace'` 在客户端看到主键 marks 与读行数。
- 实测例子很直观：给 `uk_price_paid` 加 projection 后，主键 marks 从 **3401 降到 266**，读取行数从 **2784 万降到 218 万**，耗时从 **1.206 秒降到 0.028 秒**，峰值内存从 **73.20 MiB 降到 1.73 MiB**。
- 日常水位看两个查询：按小时的**平均耗时 + 请求数**，以及按 `client_name` 分组的**每分钟查询数**，后者用来找出特定客户端制造的热点。
- `TOO_MANY_SIMULTANEOUS_QUERIES` 的排查顺序是：先用 `system.processes` 的 `elapsed` 判断有没有卡住的查询，再用 `system.stack_trace` 拿完整堆栈；相关设置是 `max_concurrent_queries` 与更专用的 `max_concurrent_select_queries`。

## 导读

第一篇讲怎么盯写入，这一篇把镜头转向读取。文章开头给了七类查询的清单——集群全局概览、最贵的 SELECT、两个查询的指标对比、查询深潜、平均耗时与请求数、按客户端/用户分的查询数、以及 `TOO_MANY_SIMULTANEOUS_QUERIES` 的处理——然后逐个展开。其中最有价值的一段是「查询深潜」：作者用英国房价数据集演示了 `send_logs_level = 'trace'` 的输出怎么读，并对比了加 projection 前后主键 marks、读取行数、耗时与峰值内存四项指标的变化量级，说明为什么「看日志」比「看总耗时」更能指导优化。最后两个小节处理并发打满与卡住查询的场景。读完之后你手上会有一套从「发现慢查询」到「验证改法有效」的完整闭环。

---

## 引言

本文是我们 ClickHouse 监控系列的延续。本系列的[上一篇](https://clickhouse.com/blog/monitoring-troubleshooting-insert-queries-clickhouse)聚焦 INSERT 查询，而用户同样关心如何排查并理解自己 SELECT 查询的行为与性能。这篇文章会给你一些查询，帮你更好地理解服务正在如何表现，以及如何提升 SELECT 查询的性能。

虽然本文的示例假定你用的是 ClickHouse Cloud 实例，但它们很容易改造成适用于自管理集群——大多数情况下只需改 FROM 子句，用表名替代 [`clusterAllReplicas`](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster/) 函数。另一种做法是去 [ClickHouse Cloud](https://clickhouse.com/cloud) 几分钟内免费开一个服务，基础设施交给我们，你直接开查！

## 监控 SELECT 查询

本文的 SQL 查询分成两大类：

1. **Monitoring（监控）**——用于了解 ClickHouse 集群的形态与使用情况
2. **Troubleshooting（排查）**——定位问题根因时需要的

先快速过一遍本文会涉及的查询主题。

| 主题 | 说明 |
|------|------|
| 集群全局概览 | 主要用于 **Troubleshooting**。查看你手上有多少数据、主键有多大。这些指标很适合理解你在如何使用 ClickHouse，同时也值得 **Monitoring**。 |
| 最昂贵的 SELECT 查询 | **Troubleshooting**。找出你最贵的查询，从而确定调优优先级。 |
| 对比两个查询的指标 | **Troubleshooting** 与 **Monitoring**。把原始查询和新版本做对比，迭代地改进某个具体查询。 |
| SELECT 查询深潜 | **Troubleshooting**：查看 ClickHouse 在每次执行中到底做了什么。 |
| 平均查询耗时与请求数 | **Monitoring**。按表看、或作为整个 ClickHouse 服务的概览，都是理解查询或服务性能变化的好办法，很适合用来定义趋势。 |
| 按客户端或用户统计 SQL 查询数 | **Monitoring**。为每个客户端或用户的使用情况出报告。 |
| TOO_MANY_SIMULTANEOUS_QUERIES | **Troubleshooting** 与 **Monitoring**。用于在高负载下识别长时间运行或「卡住」的查询。第二个查询通过返回失败查询产生的错误与堆栈，协助 **Troubleshooting**。 |

## 集群全局概览

下面这个查询给出服务的概览：具体来说就是按行数、数据和主键大小排序最大的那些表。我们还能看到每张表最后一次修改的时间：

```sql
SELECT
    table,
    sum(rows) AS rows,
    max(modification_time) AS latest_modification,
    formatReadableSize(sum(bytes)) AS data_size,
    formatReadableSize(sum(primary_key_bytes_in_memory)) AS primary_keys_size,
    any(engine) AS engine,
    sum(bytes) AS bytes_size
FROM clusterAllReplicas(default, system.parts)
WHERE active
GROUP BY
    database,
    table
ORDER BY bytes_size DESC
```

![cluster-overview.png](https://clickhouse.com/uploads/cluster_overview_c04845cf4a.png)

## 最昂贵的 SELECT 查询

接下来我们要找出 ClickHouse 服务里最贵的那些查询。下面的查询按耗时倒序返回历史查询，让我们看到哪些需要关注。

这里选取了大量列，用来更好地理解每个查询慢在哪，包括：

1. 能让我们理解查询类型与其时间分布的列。
2. 服务为产生结果而读取的数据大小与行数。
3. 结果中返回的行数。
4. 发生过的任何异常，包括堆栈。
5. 发起请求的用户。
6. 用到的 format、函数、字典与 settings。

```sql
SELECT
    type,
    query_start_time,
    formatReadableTimeDelta(query_duration_ms) AS query_duration,
    query_id,
    query_kind,
    is_initial_query,
    query,
    concat(toString(read_rows), ' rows / ', formatReadableSize(read_bytes)) AS read,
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
    used_dictionaries,
    used_formats,
    used_functions,
    used_table_functions,
    ProfileEvents.Names,
    ProfileEvents.Values,
    Settings.Names,
    Settings.Values
FROM system.query_log
WHERE (type != 'QueryStart') AND (query_kind = 'Select') AND (event_date >= (today() - 1)) AND (event_time >= (now() - toIntervalDay(1)))
ORDER BY query_duration_ms DESC
LIMIT 10
```

![most-expensive-selects.png](https://clickhouse.com/uploads/most_expensive_selects_f5141df105.png)

## 对比两个查询的指标

假设你从上一步的结果里找出了一个想改进的昂贵 SELECT。为此，你可以用两个版本的查询各自的 `query_id` 来对比它们的指标。如果你用的是 `clickhouse-client`，这个信息会直接返回。

```text
clickhouse-client --host play.clickhouse.com --user play --secure
ClickHouse client version 22.13.1.160 (official build).
Connecting to play.clickhouse.com:9440 as user play.
Connected to ClickHouse server version 22.13.1 revision 54461.

play-eu :) SELECT 1

SELECT 1

Query id: 13f75255-edec-44b2-b63b-affa9d345f0f

┌─1─┐
│ 1 │
└───┘

1 row in set. Elapsed: 0.002 sec.
```

不过我们也理解，这类信息未必总能从其他客户端或应用里拿到。假设上一节的响应已经给了你基线 id，那就执行你的查询的下一个迭代版本，并用下面的方式收集 id：

```sql
SELECT
    query_id,
    query,
    formatReadableTimeDelta(query_duration_ms) AS query_duration
FROM clusterAllReplicas(default, system.query_log)
WHERE (type != 'QueryStart') AND (query_kind = 'Select') AND (event_time >= (now() - toIntervalHour(1)))
ORDER BY event_time DESC
LIMIT 10
```

如果你找不到那个查询（比如因为负载太高），可以用 `ILIKE` 函数给 table 或 query 列加一个过滤条件。

拿到两个 `query_id` 之后，运行下面的查询来对比两次执行。

```sql
WITH
    query_id = '...query_id_old_version...' AS first,
    query_id = '...query_id_new_version...' AS second
SELECT
    PE.Names AS metric,
    anyIf(PE.Values, first) AS v1,
    anyIf(PE.Values, second) AS v2
FROM clusterAllReplicas(default, system.query_log)
ARRAY JOIN ProfileEvents AS PE
WHERE (first OR second) AND (event_date = today()) AND (type = 2)
GROUP BY metric
HAVING v1 != v2
ORDER BY
    (v2 - v1) / (v1 + v2) ASC,
    v2 ASC,
    metric ASC
```

![compare-metrics.png](https://clickhouse.com/uploads/compare_metrics_e6a45b5f2f.png)

一般你要找的是任何指标上的大幅差异。这些指标的说明可以在[这里](https://github.com/ClickHouse/ClickHouse/blob/17c557648e4f01f2b5919952e2263db1cff4a52e/src/Common/ProfileEvents.cpp#L7)看到。如果你对差异的原因有任何疑问，请向 [ClickHouse Support](https://clickhouse.cloud/support) 团队提交问题。

### SELECT 查询深潜

也可能你手上只有查询的一个版本，而它需要改进。假设你的目标是理解 ClickHouse 在幕后做了什么，从而让查询更快。为此你需要用 ClickHouse Client。没装也不要紧，两分钟之内我们就能跑起来一个。

如果你还没有安装 ClickHouse Client，有两个选择：

1. 下载可执行文件，从终端启动客户端

    ```bash
    curl https://clickhouse.com/ | sh

    ./clickhouse client --host xx.aws.clickhouse.cloud --secure --user default --password your-password
    ```

2. 另一种做法是用 docker 容器启动 clickhouse-client 并连到 ClickHouse Cloud：

    ```bash
    docker run -it --entrypoint clickhouse-client clickhouse/clickhouse-server --host xx.aws.clickhouse.cloud --secure –user default --password your-password
    ```

后一种做法还有个好处：需要时测试不同客户端版本变得轻而易举，比如

```bash
docker run -it --entrypoint clickhouse-client clickhouse/clickhouse-server:22.12 --host xx.aws.clickhouse.cloud --secure –user default --password your-password
```

在客户端终端里，先把日志级别设为 `trace`：

```sql
SET send_logs_level = 'trace'
```

然后运行你想改进的查询，`clickhouse-client` shell 里就会打印出详细的日志。

我们用[英国房价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/)，以下面这个查询为例，展示这份日志内容的价值。

```sql
SELECT
  county,
  price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

Query id: 31bc412a-411d-4717-95c1-97ac0b5e22ff

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 523000000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 1.206 sec. Processed 27.84 million rows, 44.74 MB (23.08 million rows/s., 37.09 MB/s.)
```

这个查询已经很快了，但假设我们加上 projection 让它再快一点。

我们可以添加一个带新主键的 projection，从而大幅削减 ClickHouse 需要从磁盘读取的数据量。这个过程在近期这篇博客[《给你的 ClickHouse 查询加满油》](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes)里有详细说明。

```sql
ALTER TABLE uk_price_paid
    ADD PROJECTION uk_price_paid_projection
    (
        SELECT *
        ORDER BY
            town,
            price
    )

ALTER TABLE uk_price_paid MATERIALIZE PROJECTION uk_price_paid_projection

SELECT
  county,
  price
FROM uk_price_paid
WHERE town = 'LONDON'
ORDER BY price DESC
LIMIT 3

Query id: f5931796-62d1-4577-9a80-dbaf21a43049

┌─county─────────┬─────price─┐
│ GREATER LONDON │ 594300000 │
│ GREATER LONDON │ 569200000 │
│ GREATER LONDON │ 448500000 │
└────────────────┴───────────┘

3 rows in set. Elapsed: 0.028 sec. Processed 2.18 million rows, 13.09 MB (78.30 million rows/s., 470.20 MB/s.)
```

我们立刻就能看出这个查询读取的行数更少、速度也快得多。我们还可以对比加 projection 前后两次执行日志里给出的一些指标：

| 原始查询 | 加 projection 的查询 |
|------|------|
| Selected 6/6 parts by partition key, 6 parts by primary key, **3401/3401 marks by primary key, 3401 marks to read from 6 ranges** | Selected 6/6 parts by partition key, 6 parts by primary key, **266/3401 marks by primary key, 266 marks to read from 6 ranges** |
| Reading approx. **27837192** rows with 2 streams | Reading approx. **2179072** rows with 2 streams |
| **Read 27837192 rows, 42.67 MiB in 1.205915216 sec.**, 23083871 rows/sec., 35.38 MiB/sec. | **Read 2179072 rows, 12.48 MiB in 0.027350854 sec.**, 79671077 rows/sec., 456.28 MiB/sec. |
| MemoryTracker: **Peak memory usage (for query): 73.20 MiB.** | MemoryTracker: **Peak memory usage (for query): 1.73 MiB.** |
| `<Debug>` TCPHandler: **Processed in 1.209767078 sec.** | `<Debug>` TCPHandler: **Processed in 0.028087551 sec.** |

{{< figure src="/images/posts/clickhouse/blog-0665-monitoring-troubleshooting-select-queries-clickhouse/01-compare.svg" caption="同一查询加 projection 前后的代价对比：主键 marks 从 3401 降到 266，读行数与耗时随之下降一个数量级。" >}}

如你所见，`send_logs_level` 提供的日志确实很有用，能帮助你更好地理解 ClickHouse 在做什么，以及你的改动给每个查询带来了多少改善。

在日志里我们还能看到这样的 debug 消息：

```text
Used generic exclusion search over index for part 202211_719_719_0 with 1 steps
```

正如我们的[文档](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple/#generic-exclusion-search-algorithm)所述，当查询过滤的列属于复合键、但不是第一个键列时会用到通用的排除搜索（generic exclusion search）算法，而当前驱键列基数较（更）低时，它的效果最好。

同样，如果你看到任何看不懂的消息，别犹豫，联系 [ClickHouse Support](https://clickhouse.cloud/support)。

## 平均查询耗时与请求数

理解一个 ClickHouse 服务正在处理多少并发 SELECT 查询、以及这些请求平均需要多长时间处理完，是很重要的。这些数据对排查问题同样有用，因为你能看出请求数是否对响应时间造成了负面影响。虽然我们的示例统计的是所有库所有表的请求，但这个查询很容易改造成只筛选某一张或几张表、某个或某几个库。

下面这个查询在 SQL Console 里也很适合做时序可视化。

```sql
SELECT
    toStartOfHour(event_time) AS event_time_h,
    count() AS count_m,
    avg(query_duration_ms) AS avg_duration
FROM clusterAllReplicas(default, system.query_log)
WHERE (query_kind = 'Select') AND (type != 'QueryStart') AND (event_time > (now() - toIntervalDay(3)))
GROUP BY event_time_h
ORDER BY event_time_h ASC
```

![average_select_query_duration.png](https://clickhouse.com/uploads/average_select_query_duration_d67fe5ffae.png)

注意：`avg_duration` 的单位是毫秒

## 按客户端或用户统计 SQL 查询数

我们前面已经看过如何在所有客户端范围上可视化查询总数与耗时，但你经常还需要找出特定用户或客户端造成的热点。这时，做一个按客户端名分组、结构类似的查询就很有用。下面的查询聚合最近 10 分钟的数据，并按 `client_name` 分组。需要更大时间范围的同一份数据时，放心改就是。

```sql
SELECT
    toStartOfMinute(event_time) AS event_time_m,
    if(empty(client_name), 'unknow_or_http', client_name) AS client_name,
    count(),
    query_kind
FROM clusterAllReplicas(default, system.query_log)
WHERE (type = 'QueryStart') AND (event_time > (now() - toIntervalMinute(10))) AND (query_kind = 'Select')
GROUP BY
    event_time_m,
    client_name,
    query_kind
ORDER BY
    event_time_m DESC,
    count() ASC
LIMIT 100
```

![queries-by-client.png](https://clickhouse.com/uploads/queries_by_client_8b3113d890.png)

这个查询也能改成按用户看 top 查询：把 GROUP BY 里的 `client_name` 换成 `user` 列即可。

## 排查 TOO_MANY_SIMULTANEOUS_QUERIES

当你处理非常大量的并发 SELECT 查询时，可能会碰到这个错误。`max_concurrent_queries` 这个设置，以及更专用的 `max_concurrent_select_queries`，可以帮你微调它在什么条件下被触发。如果这个错误确实发生了，很重要的一点是确认没有查询「卡住」。下面这个查询的结果里有一个用 `formatReadableTimeDelta` 格式化过的 `elapsed` 列，很容易看出是否有查询卡住了。

```sql
SELECT
    formatReadableTimeDelta(elapsed) AS time_delta,
    *
FROM clusterAllReplicas(default, system.processes)
WHERE query ILIKE 'SELECT%'
ORDER BY time_delta DESC
```

![TOO_MANY_SIMULTANEOUS_QUERIES.png](https://clickhouse.com/uploads/TOO_MANY_SIMULTANEOUS_QUERIES_ea790eddd2.png)

虽然我集群里的所有查询都在一秒内完成了，但如果你的 ClickHouse 服务承载着大量重量级 SELECT 查询，这里就要仔细复核。

如果你在上一个查询里找到了卡住或失败的查询，可以查 `system.stack_trace` 表，拿到完整堆栈以了解更多细节。这个信息对排查很有帮助。

```sql
SELECT
    thread_id,
    query_id,
    arrayStringConcat(arrayMap((x, y) -> concat(x, ': ', y), arrayMap(x -> addressToLine(x), trace), arrayMap(x -> demangle(addressToSymbol(x)), trace)), '\n') AS n_trace
FROM clusterAllReplicas(default, system.stack_trace)
WHERE query_id IS NOT NULL
SETTINGS allow_introspection_functions = 1
```

![query_stack_trace.png](https://clickhouse.com/uploads/query_stack_trace_d34db7cc9b.png)

使用 ClickHouse SQL Console 时，你可以双击任意单元格，通过检查器查看完整上下文。

> 💡 **译注**：`system.stack_trace` 这个查询有两个容易踩的细节。第一，`addressToLine` 与 `addressToSymbol` 属于 introspection 函数，必须显式打开 `allow_introspection_functions = 1`，否则它们会直接报错；第二，`addressToSymbol` 返回的是符号修饰后的名字，所以要先 `demangle` 再拼成可读的 `文件: 行号` 形式——少了这两步，堆栈就只剩一串地址，排查价值几乎为零。另外要注意 `system.stack_trace` 反映的是**当前时刻**各线程的栈，不是历史快照，所以必须在问题仍复现时查。

## 结语

本文回顾了多种排查并理解 ClickHouse 中 SELECT 查询行为的方法，也提供了帮你复核改进与变更的手段。我们建议主动监控这些查询的结果，并在行为异常时告警，可以借助 Grafana 这样与 ClickHouse 有成熟集成且支持告警的工具。在本系列的下一篇文章里，我们会看看用于监控与排查分布式 ClickHouse 部署的查询。

---

## 总结

- **先定位再优化**：用 `system.query_log` 按 `query_duration_ms` 取 Top 10，一次性拿到读取量、结果量、异常、客户端与 settings，比凭直觉猜哪个查询慢要可靠。
- **验证优化要看细粒度指标，不只看总耗时**：两个 `query_id` 的 `ProfileEvents` 差异（`HAVING v1 != v2`）能指出具体是哪个事件变了；`send_logs_level = 'trace'` 则直接给出主键 marks 与读取行数。
- **projection 的收益是可以量化的**：本示例中 marks 从 3401 降到 266、读取行数降一个数量级，耗时从 1.206 秒到 0.028 秒，峰值内存从 73.20 MiB 到 1.73 MiB——四项指标同向变化才说明优化真的有效。
- **日常水位靠两条曲线**：按小时的平均耗时 + 请求数用于发现性能退化，按 `client_name` 分组的每分钟查询数用于把退化归因到具体客户端或用户。
- **并发打满要区分「慢」和「卡住」**：`TOO_MANY_SIMULTANEOUS_QUERIES` 出现时先用 `system.processes` 的 `elapsed` 看是否有长尾，再用 `system.stack_trace` 抓当前栈；调优入口是 `max_concurrent_queries` 与 `max_concurrent_select_queries`。
- **示例基于 ClickHouse Cloud 但可移植**：自管理集群只需把 `clusterAllReplicas(default, …)` 换成直接查表名即可。
