# 必备监控查询（一）：INSERT 查询

> 原文标题：Essential Monitoring Queries - part 1 - INSERT Queries
> 原文链接：https://clickhouse.com/blog/monitoring-troubleshooting-insert-queries-clickhouse
> 发布日期：2022-12-28
> 原文作者：Camilo Sierra

---

## 核心要点

- 这是 ClickHouse 支持团队把内部排查用的 SQL 整理成公开系列的第一篇，主题是**用 SQL 监控你的 SQL**，全部针对 INSERT。
- 核心判据只有一个：**INSERT 请求数和写入行数之间必须有明显差距**。如果每条 INSERT 只写少数几行，就会走向 `DB::Exception: Too many parts`。
- 查询分两类：**Monitoring**（理解集群形态与用量，适合画时序）与 **Troubleshooting**（定位根因）；文中 9 个查询各自标注了归属。
- `async_insert` 下 part 不再随每条 INSERT 产生，而由 `async_insert_busy_timeout_ms` 或 `async_insert_max_data_size` 触发 buffer flush；此时应监控 `system.part_log` 的 `NewPart` 频率与 `system.asynchronous_insert_log` 的 flush 记录。
- 定位 part/分区热点看两个指标：`MaxPartCountForPartition`（来自 `system.asynchronous_metric_log`）先给出全局水位，再用 `system.parts` 按表、按 `partition_id` 下钻。
- 查插入侧的资源与错误：`system.part_log` 的 `peak_memory_usage` 找内存峰值，`error` + `errorCodeToName(error)` 找重复写入（deduplicated）等失败原因。

## 导读

ClickHouse Cloud 在那一年从 beta 走到 GA，支持团队要处理的客户集群越来越多，于是他们把平时最常用的 system 表查询拿出来分享。这篇文章只覆盖写入侧：先给出全局清单，说明哪 9 个查询分别解决什么问题；然后按「异步插入」「同步插入」「parts 与 partitions」「part 里的错误」四块，把每个查询的意图、能看到的列、以及结果该怎么解读讲清楚。文章反复强调的一件事是：part 的创建频率是写入健康度的核心指标，而分区键基数、小批量写入、过多的 materialized view 是把它推向失控的三个常见原因。读完你会有九段可以直接粘进 SQL Console 的查询，以及每段结果该往哪看的判断标准。

---

过去一年里，我们构建并发布了 ClickHouse Cloud，9 月推出 beta 版本，本月[正式 GA](https://clickhouse.com/blog/clickhouse-cloud-generally-available)。随着 Cloud 用量的增长，我们的支持团队越来越多地被要求监控并帮助诊断客户集群上的问题。为此，我们[经常依赖 ClickHouse 提供的 system 表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)。在这个博客系列里，我们分享其中一些常用查询，让自管理部署的社区也能受益——用 SQL 查询来监控你的 SQL 查询！第一篇聚焦于与 INSERT 语句相关的监控数据，用来尽早发现配置错误或使用方式不当。后续文章里我们会看 SELECT 查询的监控，以及如何提前发现用户正在遭遇的问题，让你能提供更好的 ClickHouse 体验。

本文所有示例都是在 ClickHouse Cloud 中创建的，你可以在那里[几分钟内免费开出一个集群](https://clickhouse.cloud/signUp)，基础设施交给我们，你直接开查！其中包括对 SQL Console 的访问权限，本文正是用它来可视化查询结果的。

## 监控 Insert 查询

本文列出了一批用于监控 INSERT 语句结果的有用 SQL 查询。这些查询分成两大类：

1. **Monitoring（监控）**——用于了解 ClickHouse 集群的形态与使用情况
2. **Troubleshooting（排查）**——定位问题根因时需要的

先快速过一遍本文会出现的查询。

| 主题 | 说明 |
|------|------|
| 监控插入指标 | **Monitoring**。用这个查询可以跟踪 ClickHouse 处理了多少次批量插入。这类数据画成时序图很好看。 |
| 总写入行数与磁盘总字节数 | **Troubleshooting**。查看最近插入查询的写入数据量。 |
| 新 part 的创建频率 | **Monitoring** 与 **Troubleshooting**。使用 `async_insert` 时需要盯着新 part 数量。这个查询的趋势能帮我们调优异步设置。 |
| INSERT 查询耗时 | **Monitoring**。定义一条插入 SLA，被突破时告警。 |
| 内存与 CPU 使用 | **Troubleshooting**。帮你找出昂贵的查询，更好地理解资源消耗。 |
| 每个分区的 part 数量 | **Monitoring** 与 **Troubleshooting**。这需要一些 ClickHouse 知识，但它是理解集群运行状况的好办法。 |
| 按表统计每个分区的 part 数 | 主要用于 **Troubleshooting**，找热点或瓶颈 |
| 按表统计 part 的内存峰值 | 主要用于 **Troubleshooting**，找热点或瓶颈 |
| part 中的错误 | **Troubleshooting**。想弄清「有没有出错、什么错、什么时候、多少次」，这个查询非常好用。 |

### 监控异步插入

通过 `async_insert` 设置进行的异步插入，是向 ClickHouse Cloud 写入数据的推荐方式。关于它的工作原理与配套最佳实践，详见[这里](https://clickhouse.com/docs/en/optimize/asynchronous-inserts/)。

使用 `async_insert` 时，新 part 不再在每条 INSERT SQL 查询之后产生，而是在 `async_insert_busy_timeout_ms` 或 `async_insert_max_data_size` 被突破时才产生——这两个设置控制 buffer 的 flush。

这个过程会往 system 库中若干有用的日志表写入记录。下图把这个插入过程可视化出来，并标注了每个阶段对应的日志表。

![insert_logs.png](https://clickhouse.com/uploads/insert_logs_c3f274c6c6.png)

我们可以用下面的查询查看最近两小时创建了多少（以及多频繁创建）新 part。

```sql
SELECT
    count() AS new_parts,
    toStartOfMinute(event_time) AS modification_time_m,
    table,
    sum(rows) AS total_written_rows,
    formatReadableSize(sum(size_in_bytes)) AS total_bytes_on_disk
FROM clusterAllReplicas(default, system.part_log)
WHERE (event_type = 'NewPart') AND (event_time > (now() - toIntervalHour(2)))
GROUP BY
    modification_time_m,
    table
ORDER BY
    modification_time_m ASC,
    table DESC
```

![part_log.png](https://clickhouse.com/uploads/part_log_3121218d57.png)

**这第一个查询同样适用于同步插入。**

我们也可以用 `system.asynchronous_insert_log` 表查看每个异步插入的状态。下面这个查询的结果按 `flush_time` 排序，借此可以判断数据是什么时候被插入的（多行可能属于同一次 flush，你可以按 `flush_query_id` 分组，让每次 flush 只剩一行）。

```sql
SELECT
    event_time,
    query,
    database,
    table,
    bytes,
    status,
    flush_time
FROM clusterAllReplicas(default, system.asynchronous_insert_log)
ORDER BY flush_time DESC
```

![async_query_log.png](https://clickhouse.com/uploads/async_query_log_f39c1dc4eb.png)

{{< figure src="/images/posts/clickhouse/blog-0664-monitoring-troubleshooting-insert-queries-clickhouse/01-flow.svg" caption="一条 INSERT 在各日志表中的落点：query_log 记查询本身，异步插入额外经过 asynchronous_insert_log 的 flush 记录，最终都体现在 part_log 的 NewPart。" >}}

### 监控同步插入

虽然在大多数场景下异步插入是最实用的写入方式，但用户如果在客户端侧已经能批量聚合请求，或者正在做批量加载，就可能不走这条路。

对同步插入来说，除了盯着新 part 的数量，还应监控**已处理的插入[批量请求](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts/)数**和**总写入行数**。这两个指标之间应当有明显差距。如果没有，就说明你在每条 INSERT SQL 请求里只写入了很少的行，这会引发 [`DB::Exception: Too many parts`](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse) 这类错误。

我们用两张不同的 system 表来收集这两个指标。

1. `system.query_logs` 表提供 ClickHouse 服务已处理多少个插入[批量请求](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts/)的指标——具体到下面的查询，就是 `nb_bulk_inserts` 的值。

    ```sql
    SELECT
        toStartOfMinute(event_time) AS event_time_m,
        count(*) AS nb_bulk_inserts
    FROM clusterAllReplicas(default, system.query_log)
    WHERE (query ILIKE '%insert%') AND (query_kind = 'Insert') AND (type = 'QueryFinish') AND (NOT (Settings['async_insert']) = '1') AND (event_time > (now() - toIntervalDay(3)))
    GROUP BY event_time_m
    ORDER BY event_time_m ASC
    ```

    ![bulk_inserts.png](https://clickhouse.com/uploads/bulk_inserts_a5f675e69a.png)

2. `system.part_log` 表提供关于写入数据量的重要统计。用这个查询我们可以算出 `total_written_rows` 与 `total_bytes_on_disk`。这个查询主要用于排查问题或调整写入策略。

    ```sql
    SELECT
        toStartOfMinute(event_time) AS modification_time_m,
        table,
        sum(rows) AS total_written_rows,
        formatReadableSize(sum(size_in_bytes)) AS total_bytes_on_disk
    FROM clusterAllReplicas(default, system.part_log)
    WHERE (event_type = 'NewPart') AND (event_time > (now() - toIntervalDay(3)))
    GROUP BY
        modification_time_m,
        table
    ORDER BY
        modification_time_m ASC,
        table DESC
    ```

    ![number_parts.png](https://clickhouse.com/uploads/number_parts_b7f73008be.png)

上面的查询展示的是最近 3 天的数据。你可以按自己的写入速率调整，比如只看最近几小时（`event_time > now() - toIntervalHour(2)`）。

#### 平均 INSERT 查询耗时

这个查询的目标是用插入批次数量和完成它们的平均耗时来衡量插入操作的性能。把这些数据画出来，就能看到 ClickHouse 服务在这些操作上的表现。两条线之间的关系能让你发现重负载期间系统里的瓶颈。如果你的所有批次大小一致，相关性会更容易看出来。

这同样只适用于同步插入，因为计时并不覆盖异步操作的全过程——它只覆盖缓冲阶段。

```sql
SELECT
    toStartOfMinute(event_time) AS event_time_m,
    count() AS count_batches,
    avg(query_duration_ms) AS avg_duration
FROM clusterAllReplicas(default, system.query_log)
WHERE (query_kind = 'Insert') AND (type != 'QueryStart') AND (event_time > (now() - toIntervalDay(2)))
GROUP BY event_time_m
ORDER BY event_time_m ASC
```

![insert_query_duration.png](https://clickhouse.com/uploads/insert_query_duration_151d34aa62.png)

作为计算均值的替代，ClickHouse 提供了通过 [quantiles](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/quantile/) 函数计算中位数的能力。查询就变成：

```sql
SELECT
    toStartOfHour(event_time) AS event_time_h,
    count() AS count_batches,
    quantile(0.25)(query_duration_ms),
    quantile(0.5)(query_duration_ms),
    quantile(0.75)(query_duration_ms),
    quantile(0.95)(query_duration_ms),
    quantile(0.99)(query_duration_ms)
FROM clusterAllReplicas(default, system.query_log)
WHERE (query_kind = 'Insert') AND (type != 'QueryStart') AND (event_time > (now() - toIntervalDay(2)))
GROUP BY event_time_h
ORDER BY event_time_h ASC
```

**局限：** 这些信息并不能准确反映 `async_insert` 或 Buffer 引擎的情况。

#### Insert 的内存与 CPU 使用

要理解插入操作的资源消耗，我们需要再深入一点。下面这个查询返回每次插入操作的内存与 CPU 使用。借此你能看到每个批次需要多少资源，用来调整服务规格或吞吐。

同样注意这只适用于同步插入。

```sql
SELECT
    event_time,
    formatReadableSize(memory_usage) AS memory,
    ProfileEvents['UserTimeMicroseconds'] AS userCPU,
    ProfileEvents['SystemTimeMicroseconds'] AS systemCPU,
    replaceRegexpAll(query, CHAR(10), ''),
    initial_query_id
FROM clusterAllReplicas(default, system.query_log)
WHERE (query_kind = 'Insert') AND (type = 'QueryFinish')
ORDER BY memory_usage DESC
LIMIT 10
```

![insert_memory_usage.png](https://clickhouse.com/uploads/insert_memory_usage_e4875e69c6.png)

**局限：** 这些信息并不能准确反映 `async_insert` 或 Buffer 引擎的情况。

### Parts 与 Partitions

现在我们对手上正在写入多少数据有了大致概念，可以往幕后走一步，进一步了解分区与 part，从而更深入地理解插入操作的行为。

先给出这两个术语的定义：

ClickHouse 中的**分区（partition）**是按照某个字段值对数据做的内部切分。每个分区单独存储，以便简化对这部分数据的操作。按月分区是个很好的例子：每个月份的数据都会落在同一个分区里。这个分区信息会被捕获进目录名，从而可以在磁盘上快速识别出属于某个分区的 part。它简化了 TTL 规则的实现，也让针对特定月份的 SELECT 查询更快（注意，如果查询横跨多个月份，也可能变慢）。

这里我们把 **VisitDate** 列的月份提取出来，用结果值对表做分区。

```sql
CREATE TABLE visits
(
   VisitDate Date,
   Hour UInt8,
   ClientID UUID
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(VisitDate)
ORDER BY Hour;
```

关于分区的更多内容可以读[这里](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key/)。

**Part** 是与每个分区关联的数据块。数据插入表时，会创建独立的数据 part，每个 part 都按主键做字典序排序。主键让 part 能被高效扫描。但如果你有太多 part，SELECT 查询就会变慢，因为需要评估更多索引、读取更多文件。

常见的 `Too many parts` 问题可能由多种原因造成，包括：

* 分区键基数过高；
* 大量小的插入；
* 过多的 materialized view。

如果你想进一步了解这个问题，请参阅博客文章[《刚上手 ClickHouse？这里有 13 个致命错误以及如何避免》](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse)。

现在假设你是一名 DevOps 工程师，想先拿到全局视角，再深入到具体库或表。这种情况下，你需要一个查询来告诉你分区与 part 上是否存在热点。

下面这个查询会产出一个 `MaxPartCountForPartition` 值，即当前每个分区的最大 part 数。如果这个关键指标开始超出你正常的趋势线，你就需要找出要负责的表并把它的 part 数降下来。

```sql
SELECT
    toStartOfMinute(event_time) AS event_time_m,
    avg(value) AS avg_MaxPartCountForPartition
FROM clusterAllReplicas(default, system.asynchronous_metric_log)
WHERE (event_time > (now() - toIntervalDay(1))) AND (metric = 'MaxPartCountForPartition')
GROUP BY event_time_m
ORDER BY event_time_m ASC
```

![max_part_count_per_partition.png](https://clickhouse.com/uploads/max_part_count_per_partition_5d07533759.png)

### 每个分区的 part 数

假设上一个查询已经指出了一个潜在问题，那么下面这个查询能让你继续下钻，确定每个库表的分区数量以及每个分区里的 part 数量。记住，ClickHouse 内部会合并 part，但 part 太多会带来更大的合并压力——系统会努力把 part 数压下来。这会消耗资源，并可能导致上面提到的那个错误。

```sql
SELECT
    concat(database, '.', table) AS table,
    count() AS parts_per_partition,
    partition_id
FROM clusterAllReplicas(default, system.parts)
WHERE active AND (database != 'system')
GROUP BY
    database,
    table,
    partition_id
HAVING parts_per_partition > 1
ORDER BY parts_per_partition DESC
```

![parts_per_partition.png](https://clickhouse.com/uploads/parts_per_partition_25638e4e8a.png)

既然知道了哪些 part 与分区有问题，接下来看看这个 part 消耗过的内存峰值会很有用。

```sql
SELECT
   event_date,
   argMax(table, peak_memory_usage) AS table,
   argMax(event_time, peak_memory_usage) AS event_time,
   formatReadableSize(MAX(peak_memory_usage)) AS max_peak_memory_usage
FROM
   clusterAllReplicas(default, system.part_log)
WHERE
   peak_memory_usage > 0
GROUP BY
   event_date
ORDER BY
   event_date DESC
```

![memory_per_part.png](https://clickhouse.com/uploads/memory_per_part_6999e55be1.png)

### 数据 part 中的错误

`system.part_log` 表以一系列事件的形式，包含了 part 生命周期上的全部信息。`event_type` 列可以把这些事件分类：

- `NEW_PART`——插入一个新的数据 part。
- `MERGE_PARTS`——合并数据 part。
- `DOWNLOAD_PART`——下载一个数据 part。
- `REMOVE_PART`——移除或通过 DETACH PARTITION 分离一个数据 part。
- `MUTATE_PART`——对一个数据 part 做变更（mutation）。
- `MOVE_PART`——把数据 part 从一个磁盘移到另一个磁盘。

`error` 列记录每个事件执行是否成功。下面的查询会过滤并只收集出错的 part 事件。从返回结果里，我们能看到尝试的动作、表名以及错误原因。

```sql
SELECT
    event_date,
    event_type,
    table,
    error,
    errorCodeToName(error) AS error_code,
    COUNT()
FROM clusterAllReplicas(default, system.part_log)
WHERE (database = 'default') AND (error > 0)
GROUP BY
    event_date,
    event_type,
    error,
    error_code,
    table
```

在下面这个具体示例里，可以看到在 `visits` 与 `visits_o` 两张表上创建 `NewPart` 时出现了去重插入（deduplicated inserts），这提示我们去检查写入代码，看看为什么会重复发送同样的数据。

你遇到的可能是别的错误、别的 `event_types`。如果对这些错误有疑问，欢迎在 ClickHouse Cloud 门户里提工单。

![insert_errors.png](https://clickhouse.com/uploads/insert_errors_38419fbb15.png)

> 💡 **译注**：这一节的查询之所以把 `errorCodeToName(error)` 单独取一列，是因为 `system.part_log` 里的 `error` 存的是数字错误码，直接看没意义；而 deduplication 这类「错误」其实不算故障——它是 ReplicatedMergeTree 在发现同一批数据被重复提交时主动丢弃的结果，通常说明客户端在重试时没有保持幂等，或者写入侧存在重复投递。把它当成 part 层错误来查，比翻服务端日志快得多。

## 结语

本文展示了监控 INSERT 操作的一些最重要的查询。我们建议主动监控这些查询的结果，并在行为异常时告警，可以借助 [Grafana 这样与 ClickHouse 有成熟集成](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)且支持告警的工具。在这个系列的下一篇文章里，我们会看看如何监控 SELECT 查询，在问题被用户升级投诉之前就发现它们。

---

## 总结

- **写入健康度的第一判据是「请求数 vs 行数」**：两条曲线如果贴得很近，说明每条 INSERT 只写很少的行，`Too many parts` 迟早会来；解决办法是客户端批量聚合，或者改用 `async_insert`。
- **异步插入改变了要看的表**：part 不再随每条 INSERT 产生，而由 `async_insert_busy_timeout_ms` / `async_insert_max_data_size` 触发 flush，所以监控重心从 `query_log` 转向 `part_log` 的 `NewPart` 事件与 `asynchronous_insert_log` 的 flush 记录。
- **分区与 part 的排查是两级下钻**：先用 `MaxPartCountForPartition`（`system.asynchronous_metric_log`）看全局水位是否突破趋势线，再用 `system.parts` 按表与 `partition_id` 定位到具体热点。
- **`Too many parts` 的三个常见成因**：分区键基数过高、大量小插入、过多的 materialized view；三者都会推高合并压力，而合并本身又消耗资源，形成恶性循环。
- **`system.part_log` 是 part 生命周期的事件流**：`event_type` 区分 NewPart / MergeParts / DownloadPart / RemovePart / MutatePart / MovePart，`error` 配合 `errorCodeToName` 才能读懂，`peak_memory_usage` 则用于评估单次 part 操作的内存开销。
- **注意局限**：耗时、内存、CPU 这几组查询只对同步插入有准确意义，`async_insert` 与 Buffer 引擎下它们只覆盖缓冲阶段。
