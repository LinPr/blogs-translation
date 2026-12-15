# 监控异步插入

> 原文标题：Monitoring Asynchronous Inserts
> 原文链接：https://clickhouse.com/blog/monitoring-asynchronous-data-inserts-in-clickhouse
> 发布日期：2023-12-28
> 原文作者：Tom Schreiber

---

## 核心要点

- 异步插入（`async_insert`）的本质是**在服务端攒批**：多条小 INSERT 先写进内存 buffer，等到 flush 时才排序并落成一个 part，从而把 part 创建频率压下来。
- buffer 的粒度不是「一张表一个」，而是**每个节点、每种 INSERT 查询形状（去掉 values 子句后的语法）、每组 query-level settings 各一个**；一个 flush 还可能因分区键产生多个 part。
- 排查异步插入只需四张表：`system.query_log`（查询与统计）、`system.metrics`（`PendingAsyncInsert` 积压数）、`system.asynchronous_insert_log`（每次 flush 及其中转瞬即逝的错误）、`system.part_log` / `system.parts`（part 创建与元信息）。
- 正常形态是「flush 与 part 写入 1:1」；一旦出现**一次 flush 对应多个 part**，说明 buffer 里的行落到了多个分区；出现**同一节点同一时刻多次 flush**，说明存在多种查询形状或 settings。
- 关键风险是 **fire-and-forget 模式下的写入错误**：客户端收到的是「已入 buffer」的成功确认，而真正写表失败发生在之后的 flush 里，事后只能靠 `system.asynchronous_insert_log` 的 `status` / `exception` 反查。
- 文中所有查询都以 parameterized view 形式给出，配合 `clusterAllReplicas` 可在集群上一次性看到所有副本的情况。

## 导读

这是《异步插入》那篇的续篇，专讲「怎么确认你配的异步插入真的按预期在跑」。作者先花一小段回顾机制：数据先进内存 buffer，flush 时才排序落盘，而 buffer 是按「节点 + 查询形状 + settings」切分的，所以「一次 flush 产生几个 part」这件事本来就没有固定答案。接着他把排查用的四张 system 表逐个点名，并给出三类现成查询——看 part 创建频率、看 buffer flush 频率、看 flush 期间发生的插入错误，再加一个看当前积压的。最后一节用四个场景（无分区键、多分区键、多查询形状、多 settings，以及它们的组合）演示结果长什么样、异常时该往哪儿看。读完你手上就有一套能直接复制到集群里跑的诊断视图。

---

## 引言

在这篇关于[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)的后续文章里，我们给出监控异步插入的指导与查询。这些内容有助于验证一切是否按照你的设置正常工作；尤其是用来发现那些在 buffer flush 期间[发生](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#insert-errors-can-occur-during-buffer-flush)的插入错误——当异步插入以 [fire and forget 模式](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#fire-and-forget-return-behavior)执行时，这些错误只会留在日志里。

## 异步插入机制速览

回顾一下：异步插入在服务端先缓冲若干（可能很小的）插入，然后才创建一个新 part，用这种方式自动把 part 的创建频率控制在合理范围内。下面的示意图展示了这一点：

![monitoring_async_inserts_02.png](https://clickhouse.com/uploads/monitoring_async_inserts_02_9956927ad0.png)

当 ClickHouse ① 收到一条异步插入查询，这条查询的数据会 ② 立即先写进内存 buffer。与 ① 异步地、且只在 ③ 下一次 buffer flush 发生时，buffer 里的数据才会被[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)并作为一个 part 写入数据库存储。在 buffer 被 flush 之前，来自同一客户端或其他客户端的其他异步插入查询的数据也可以被收集进这个 buffer。因此这次 flush 产生的 part 里，可能装着好几条异步插入查询的数据。注意，一次 flush [可能](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-parts)产生多个 part，而任意时刻[也可能](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)有多个 buffer 在同时工作。

{{< figure src="/images/posts/clickhouse/blog-0663-monitoring-asynchronous-data-inserts-in-clickhouse/01-flow.svg" caption="异步插入的三阶段：查询数据立即进入内存 buffer，buffer 按 flush 阈值批量排序落盘，一个 buffer 因分区键可能一次写出多个 part。" >}}

## 相关的 system 表

ClickHouse 提供[基于 SQL 的可观测性](https://clickhouse.com/blog/the-state-of-sql-based-observability)。每个 ClickHouse 节点都在持续监控自己，把指标、日志、trace 以及其他可观测性数据不断写入 [system 表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)。这样一来，我们只要用 SQL 和 ClickHouse 本身，就能深入到 ClickHouse 数据处理机制（比如异步插入）的内部去看。总的来说，system 表是我们的核心工程师与支持工程师排查问题时排在第一位的工具。

下面这张图列出了在 ClickHouse 接收并执行异步插入时会收集可观测性数据的那些 system 表：

![monitoring_async_inserts_03.png](https://clickhouse.com/uploads/monitoring_async_inserts_03_53edd98f35.png)

① 当 ClickHouse 接收并执行一条插入查询时，这件事会连同执行统计一起被[记录](https://clickhouse.com/blog/monitoring-troubleshooting-insert-queries-clickhouse)到 [system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 表。

② 在 [system.metrics](https://clickhouse.com/docs/en/operations/system-tables/metrics) 表里，你可以查看 [PendingAsyncInsert](https://clickhouse.com/docs/en/operations/system-tables/metrics#pendingasyncinsert) 指标，得到当前数据还在 buffer 里等待 flush 的异步插入查询数量。

③ [system.asynchronous_insert_log](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_insert_log) 表记录所有 buffer flush 事件。

④ 每当创建一个表的 part，这个事件会被记录到 [system.part_log](https://clickhouse.com/docs/en/operations/system-tables/part_log) 表。

⑤ [system.parts](https://clickhouse.com/docs/en/operations/system-tables/parts) 表包含当前所有已存在表 part 的元信息。

下面几节里，我们会给出并讲解几个针对上述 system 表的顺手查询，用来透视异步插入的各个执行阶段。

需要注意，这些查询都假定在一个[指定名称的集群](https://clickhouse.com/docs/en/engines/table-engines/special/distributed#distributed-clusters)上执行，并借助 [clusterAllReplicas](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster) 表函数。如果你用的不是集群版 ClickHouse，直接从单节点查询这些表即可。

## 透视异步插入的查询

为了方便调试，我们提供了一个简单的[脚本](https://gist.github.com/tom-clickhouse/2363ddd25ee96700ebcd66dcca8a8ba9)，把下面所有查询都创建成顺手的[参数化视图](https://clickhouse.com/docs/en/sql-reference/statements/create/view#parameterized-view)。

### Part 创建

记住，异步插入的主要目的就是在服务端缓冲若干（可能很小的）插入之后才创建一个新 part，从而把 part 创建频率控制住。

[这里](https://gist.github.com/tom-clickhouse/7596e3586b545506851635694ba4ad06)有一个针对 [system.part_log](https://clickhouse.com/docs/en/operations/system-tables/part_log) 表（为获取额外信息而 join 了 [system.parts](https://clickhouse.com/docs/en/operations/system-tables/parts)）的查询，你可以用它复核 part 的创建频率。要[记住](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-parts)：被缓冲进异步插入 buffer 的那些行，可能包含好几种不同的[分区键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)取值，因此在 flush 期间，ClickHouse [会](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)为每个表分区创建（[至少](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size)）一个新 part。

这个查询用 4 个 CTE 标识符来配置（`db_name`、`table_name`、`last_x_minutes` 和 `last_m_parts_per_node_per_partition`）。参数化视图 `monitor_parts` 用同样的标识符作为参数。

对指定的库和表，该查询列出最近 x 分钟内、按集群节点（`n`）与表分区（`ptn`）分组的、最新 m 个新创建 part 的创建时间（`write`）、包含的 `rows` 与压缩后大小 `on disk`。

为方便查看，我们还为每个 part 显示（`prev`）：在同一个集群节点、同一个表分区上，距离上一个 part 创建过去了多少时间。

下面是 `SELECT * FROM monitor_parts(db_name='default', table_name='upclick_metrics', last_x_minutes=10, last_m_parts_per_node_per_partition=4)` 视图查询的一个示例结果：

![monitoring_async_inserts_04.png](https://clickhouse.com/uploads/monitoring_async_inserts_04_b3c16c0fc3.png)

结果展示了最近 10 分钟内，在一个三节点 ClickHouse Cloud 服务上每个集群节点、每个表分区的最新 4 个已创建 part。由于我们的[示例目标表](https://github.com/ClickHouse/examples/blob/main/blog-examples/async_inserts/upclick-gcp/commands/CREATE_TABLE.sql)没有使用分区键，`ptn` 列是空的。可以看到，在三个集群节点上，每 30 秒就创建一个新 part。这正是我们在某次基准测试[运行](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#benchmark-1)中配置的 30 秒 buffer flush 时间。记住 buffer 是[每个](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)节点各一份的。

### Buffer flush

如果上一个查询的结果没能显示出异步插入应有的 part 创建频率，第一步调试就该去看看 buffer flush 的频率。

可以在[这里](https://gist.github.com/tom-clickhouse/0135b7f125c96bb42a798105653fc8aa)找到一个查询，它 join 了 [system.asynchronous_insert_log](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_insert_log) 与 [system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 表。要[记住](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)：每个集群节点、每种插入查询形状（即插入查询的语法，不含 values 子句／数据）、每组 [settings](https://clickhouse.com/docs/en/operations/settings/query-level) 都各有一个独立的 buffer。

这个查询用 4 个 CTE 标识符来配置（`db_name`、`table_name`、`last_x_minutes` 和 `last_m_flushes_per_node_per_shape_per_settings`）。参数化视图 `monitor_flushes` 用同样的标识符作为参数。

对指定的库和表，该查询列出最近 `x` 分钟内、按集群节点（`n`）、按查询形状（`q`）id、按查询 settings（`s`）id 分组的最新 `m` 次 buffer flush 信息。每次 flush 我们列出 `flush` 时间、`rows` 行数，以及刷到磁盘的未压缩 `data` 量。为方便查看，我们还为每次 flush 显示（`prev`）：在同一节点、同一查询形状与 settings 上，距离上一次 flush 过去了多少时间。此外，我们为每个插入查询形状 id 显示一条具体的 `sample_query`，并为每个 settings id 显示对应的 `sample_settings`。

下面是 `SELECT * FROM monitor_flushes(db_name='default', table_name='upclick_metrics', last_x_minutes=10, last_m_flushes_per_node_per_shape_per_settings=4)` 视图查询的一个示例结果：

![monitoring_async_inserts_05.png](https://clickhouse.com/uploads/monitoring_async_inserts_05_2c1063e0dd.png)

结果展示了最近 10 分钟内，在一个三节点 ClickHouse Cloud 服务上每个集群节点、每种查询形状与 settings 的最新 4 次 buffer flush。可以看到，三个集群节点上每 30 秒发生一次 buffer flush。这与我们某次基准测试[运行](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#benchmark-1)中设置的 30 秒 buffer flush [超时](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms)吻合。flush 时间与[上一个](blog/monitoring-asynchronous-data-inserts-in-clickhouse#part-creations)查询返回的 part 创建时间是相关的。注意，如上例结果所示，所有插入查询的形状与 settings 都相同。

### Buffer flush 期间的插入错误

插入错误可能[发生](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#insert-errors-can-occur-during-buffer-flush)在 buffer flush 期间。在[默认](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#default-return-behavior)的异步插入返回行为下，查询的发送方会收到详细的错误信息而不是确认。但在 [fire and forget 模式](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#fire-and-forget-return-behavior)下，该查询最初写进 buffer 的那一步会向发送方确认成功，无论之后 flush 时写入目标表是否真的成功。

[这里](https://gist.github.com/tom-clickhouse/9fa07e8a54acde9dfaa0a296f001ab93)有一个用于事后追查 buffer flush 期间插入错误的查询。该查询跑在 [system.asynchronous_insert_log](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_insert_log) 表上，用 3 个 CTE 标识符配置（`db_name`、`table_name` 和 `last_x_minutes`）。参数化视图 `monitor_flush_errors` 用同样的标识符作为参数。

该查询按集群节点（`n`）、错误 `status` 与 `exception` 信息，列出最近 x 分钟内发生该异常的最新 buffer `flush` 时间；同时给出其中一条查询的 `query_id`——它的被缓冲数据导致了这次 flush 期间的插入错误。你可以用这个 id 去查（或 join）[system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log) 表，获得该查询的更多信息。

下面是 `SELECT * FROM monitor_flush_errors(db_name='default', table_name='upclick_metrics', last_x_minutes=10)` 视图查询的一个示例结果：

![monitoring_async_inserts_06.png](https://clickhouse.com/uploads/monitoring_async_inserts_06_7e1fc33d80.png)

结果显示，最近 10 分钟内在该三节点 ClickHouse Cloud 服务的每个节点上，各有两次 buffer flush 期间发生了若干解析错误。

### 待 flush 的积压

最后，[这里](https://gist.github.com/tom-clickhouse/65e2fb5510c6b3f63221c79ba5f0d045)有一个查询，查看 [system.metrics](https://clickhouse.com/docs/en/operations/system-tables/metrics) 表中 [PendingAsyncInsert](https://clickhouse.com/docs/en/operations/system-tables/metrics#pendingasyncinsert) 指标的当前值，以得到每个集群节点上当前数据还在 buffer 里等待 flush 的异步插入查询数量。

这是一个示例查询结果：

![monitoring_async_inserts_07.png](https://clickhouse.com/uploads/monitoring_async_inserts_07_d8a874e7ae.png)

## 场景

这一节我们用上一节里的部分查询，来判断 buffer flush 与 part 写入频率背后的根因。

### 简单直接的情形

当目标表没有使用分区键、且每条插入查询的形状与 settings 都相同时，我们会看到 buffer 按[配置](https://clickhouse.com/docs/en/operations/settings/settings#asynchronous-insert-settings)的 flush 阈值设置被刷出，并且 buffer flush 与写入磁盘的 part 之间是 1:1 的关系。这是[按](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)节点发生的。下面 [buffer flush](/blog/monitoring-asynchronous-data-inserts-in-clickhouse#buffer-flushes) 与 [part 创建](blog/monitoring-asynchronous-data-inserts-in-clickhouse#part-creations)两个查询的示例结果说明了这一点：

![monitoring_async_inserts_08.png](https://clickhouse.com/uploads/monitoring_async_inserts_08_330f3facff.png)

在一个三节点 ClickHouse Cloud 服务上，我们在某次基准测试[运行](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#benchmark-1)中把异步插入的 buffer flush 时间配置为 30 秒。可以看到每个节点上每 30 秒发生一次 buffer flush，结果是每节点每 30 秒往磁盘写一个 part。请看上面两个查询结果中高亮的行，相互对应的 buffer flush 与 part 创建使用了相同颜色。

### 多个分区键

当目标表[使用](https://gist.github.com/tom-clickhouse/2362a0279f2159cc162e0105bc745952)了分区键时，buffer flush 与写入磁盘的 part 之间通常就不再是（每节点的）1:1 关系了。反过来，一次 buffer flush 可能创建不止一个 part。下面两个示例查询结果展示了这一点：

![monitoring_async_inserts_09.png](https://clickhouse.com/uploads/monitoring_async_inserts_09_de264230e3.png)

上面两个查询结果中高亮的行表明，某一个节点上的一次 buffer flush，导致同一节点同一时刻往磁盘写了三个 part。原因是 flush 时 buffer 里的行包含三种不同的分区键取值。

### 多种查询形状

因为[每种](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)插入查询形状（以及每个节点）都有独立的 buffer，所以在单个节点上，每个[配置](https://clickhouse.com/docs/en/operations/settings/settings#asynchronous-insert-settings)的 buffer flush 阈值周期内可能发生不止一次 buffer flush。下面两个示例查询结果勾勒了这一点：

![monitoring_async_inserts_10.png](https://clickhouse.com/uploads/monitoring_async_inserts_10_3171ae2deb.png)

我们把异步插入配置成 30 秒 buffer flush 时间。如上面 `Buffer flushes` 查询结果中两条高亮的行所示，同一个节点在下一个 buffer flush 超时点上发生了两次 buffer flush。原因是该节点收到了针对同一目标表、但语法形状不同的两种插入查询，于是节点上有两个独立的 buffer。如 `Parts written do disk` 查询结果中两条高亮的行所示，由于目标表没有使用分区键，buffer flush 与写入磁盘的 part 之间仍然是 1:1 关系。

### 多组 settings

与不同查询形状类似，每一组唯一的插入查询 [settings](https://clickhouse.com/docs/en/operations/settings/query-level) 也[各有一个](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#there-can-be-multiple-buffers)独立的 buffer。这可以用来为同一张表的数据启用不同的 flush 阈值，并控制特定数据的资源占用。我们可以在下面观察到这些交错的 buffer flush 周期：

![monitoring_async_inserts_11.png](https://clickhouse.com/uploads/monitoring_async_inserts_11_84c65f38ec.png)

上面 `Buffer flushes` 查询结果中两条高亮的行表明，同一节点上针对同一目标表存在两个独立且不同的 flush 周期。原因是该节点收到了针对同一目标表、但 settings 不同的两种插入查询，具体就是 buffer flush 的[阈值设置](https://clickhouse.com/docs/en/operations/settings/settings#asynchronous-insert-settings)不同，因此节点上存在两个各自有独立 flush 周期的 buffer。`Parts written do disk` 查询结果中两条高亮的行表明，由于目标表没有使用分区键，buffer flush 与写入磁盘的 part 之间仍然是 1:1 关系。

### 组合情形

也可能出现「目标表带分区，且针对这张表的异步插入存在多种查询形状与 settings」的组合场景。这会让每个集群节点为每种查询形状、每组 settings 各维护一个 buffer。当其中某个 buffer 被 flush 时，buffer 里那些行中存储的每个不同分区键取值都会产生（[至少](https://clickhouse.com/docs/en/operations/settings/settings#max_insert_block_size)）一个 part。我们提供的 `Buffer flushes` 与 `Parts written do disk` 透视查询会如实反映这一点。

> 💡 **译注**：理解这几个场景的关键，是把「buffer 的数量」和「part 的数量」当成两条独立的轴。buffer 由「节点 × 查询形状 × settings」决定，属于**写入侧的分片维度**；part 由「flush 时 buffer 内出现的分区键取值个数」决定，属于**数据内容的维度**。所以「一次 flush 出三个 part」并不是 bug，而是那一批数据恰好横跨三个分区——这也是为什么分区键基数过高会直接放大 part 数量、进而触到 `Too many parts`。文中把这个拆成四个场景逐一演示，就是为了让你在看到 `monitor_parts` 与 `monitor_flushes` 两条曲线对不上时，能立刻判断是分区键问题还是查询形状问题。

## 小结

在这篇博客文章中，我们给出了透视异步插入的指导与查询。你可以用这些查询复核并排查你的异步插入配置。

---

## 总结

- **异步插入的监控对象不是「插入成功率」，而是「part 创建频率」**：只要 part 按预期节奏产生，就说明攒批在生效；频率异常时才往 flush 和 buffer 层面查。
- **四张表各管一段**：`system.query_log` 记查询本身，`system.metrics` 的 `PendingAsyncInsert` 反映当前积压，`system.asynchronous_insert_log` 记每次 flush 及其错误，`system.part_log` / `system.parts` 记 part 的诞生与元信息。
- **「一次 flush 对应几个 part」没有通用答案**：无分区键时是 1:1；有分区键时按 buffer 内出现的分区取值个数拆；多种查询形状或 settings 会让同一节点上出现多条并行的 flush 周期。
- **fire-and-forget 模式必须靠日志兜底**：确认只代表「已进 buffer」，真正的写入失败会留在 `system.asynchronous_insert_log` 的 `status` / `exception` 里，需要用 `monitor_flush_errors` 这类查询事后追查。
- **文中查询以 parameterized view 形式复用**：配套脚本一次性把 `monitor_parts`、`monitor_flushes`、`monitor_flush_errors` 建好，改几个参数就能查不同库表；非集群环境把 `clusterAllReplicas` 换成直接查表即可。
