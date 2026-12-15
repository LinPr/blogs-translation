# ClickHouse 23.3 版本发布

> 原文标题：ClickHouse Release 23.3
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-03
> 发布日期：2023-04-13
> 原文作者：ClickHouse

---

## 核心要点

- 23.3 是 **LTS 版本**，包含 22 个新功能、14 项性能优化、61 个 bug 修复。
- **Parallel Replicas（并行副本）** 让同一分片的多个副本并行处理同一查询的不同数据区间，开启方式是 `allow_experimental_parallel_reading_from_replicas = true`，并发度由 `max_parallel_replicas` 控制。
- 配合 **Dynamic Shards（动态分片）**，可用 `parallel_replicas_custom_key` 表达式在发起节点上给查询追加过滤条件，把工作拆给各副本；`parallel_replicas_custom_key_filter_type` 支持 `default`（取模）与 `range`（区间）两种拆法。
- **Lightweight Deletes 正式 GA**，`DELETE FROM ... WHERE ...` 是官方推荐的删除方式，但删除是「最终生效」——被标记的行要等 merge 后才真正从磁盘消失。
- **MySQL 兼容性增强**：新增 `parseDateTime`（MySQL 格式串）与 `parseDateTimeInJodaSyntax`（Joda 格式串），解决 `parseDateTimeBestEffort` 无法解析「年内第几天」等格式的问题。
- Grafana 插件新增 **Traces Panel / Explore** 支持，可以直接把 `system.opentelemetry_span_log` 里记录的 ClickHouse 查询 span 渲染成链路图。

## 导读

这篇文章介绍 ClickHouse 23.3 LTS 的主要变化，篇幅重心放在并行副本（Parallel Replicas）上：为什么在存算分离的对象存储集群里分片变得没有必要、多个副本如何协作处理同一个查询、以及如何用动态分片自定义切分方式。文章随后交代了 Lightweight Deletes 转 GA 后的语义边界、MySQL 方言兼容补齐的具体函数，以及 Grafana 中可视化 ClickHouse 查询 trace 的完整 SQL。读者读完能判断自己的集群是否适合打开并行副本，也能避开轻量删除在磁盘回收与合规场景上的坑。

---

## 发布概览

发布列车继续向前。我们非常高兴分享 23.3 LTS 中的更新。

另外，23.4 的发布日期已经确定，请[立即注册](https://clickhouse.com/company/events/v23-4-release-webinar)，参加 4 月 27 日上午 9:00（PST）/ 下午 6:00（CEST）的社区电话会议。

## 发布摘要

*  22 个新功能。
*  14 项性能优化。
*  61 个 bug 修复。

下面只是精选特性的一个小子集。但别错过内存中的压缩 marks、扩展的临时表，以及查看被取消查询结果的能力（还有更多）。

<iframe width="560" height="315" src="https://www.youtube.com/embed/ISaGUjvBNao" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 并行副本：把副本的算力用满（Nikita Mikhailov）

借助[并行副本](https://github.com/ClickHouse/ClickHouse/pull/29279)，同一分片的多个副本可以并行处理数据。

在 ClickHouse 集群里，当总数据量放不下单台主机、或单台主机处理数据太慢时，可以使用[分片（sharding）](https://www.youtube.com/watch?v=vBjCJtw_Ei0&t=1s)：数据以分片的形式分布在多台主机上（分片是[数据 part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)的集合）。

这样一来查询性能就能扩展，因为不同的数据子集可以由多台 ClickHouse 主机并行处理。通常用[分布式表](https://clickhouse.com/docs/en/engines/table-engines/special/distributed)把查询路由到所有分片。我们在下面画了个草图：

![](https://i.imgur.com/1Vp9tYw.png)

![0_23.3_release.png](https://clickhouse.com/uploads/0_23_3_release_b6fd3919a7.png)

但也存在一些场景，多分片要么不实用、要么没必要。例如，当 ClickHouse 跑在几乎无限容量的[共享](https://clickhouse.com/docs/en/operations/storing-data#zero-copy)[对象存储](https://en.wikipedia.org/wiki/Object_storage)[之上](https://clickhouse.com/docs/en/integrations/s3#s3-backed-mergetree)（比如 [ClickHouse Cloud](https://clickhouse.com/cloud)）时，所有 ClickHouse 实例访问的是同一份物理数据，实际上就是单个（无限）分片的多个副本。借助新的并行副本特性，你可以用这些副本来并行化数据处理。我们在下面把这件事可视化出来：

![](https://i.imgur.com/8bIeTyY.png)

![1_23.3_release.png](https://clickhouse.com/uploads/1_23_3_release_c2f39e748e.png)

上面的示意图表明，在设置 [`allow_experimental_parallel_reading_from_replicas`](https://github.com/ClickHouse/ClickHouse/pull/29279)`= true` 之后，查询会被发送到一个（随机选出的）发起者副本节点，该节点把查询转发给所有参与副本（数量通过 [max_parallel_replicas](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_parallel_replicas) 配置）。每个副本随后并行处理整个分片数据中一个不同的[数据区间](https://www.youtube.com/watch?v=hP6G2Nlz_cA)子集（由发起节点动态分配），并把本地结果发回发起节点，由发起节点把本地结果合并成最终结果。

在 ClickHouse Cloud 中，这种存算分离让我们可以动态增加（或减少）副本节点数量，从而（理想情况下）线性甚至[超线性](https://www.youtube.com/watch?v=ISaGUjvBNao&t=2035s)地调节查询处理时间——完全不需要对真实数据做物理重分片或重平衡！

并行副本特性同样适用于由多个分片、每分片多副本组成的自管理 ClickHouse 集群。此时每个分片的多个副本会并行处理该分片中不同的数据区间子集：

![](https://i.imgur.com/0hQGfVQ.png)

![2_23.3_release.png](https://clickhouse.com/uploads/2_23_3_release_110a15bc75.png)

因此，通过增加数据的额外副本（replica），就能调整数据处理速度。

## 并行副本与动态分片（Antonio Andelic）

通过处理不同的数据子集，每个并行副本都可以被想象成一个无需对数据做物理分片的分片。

动态分片现在允许用户控制这些「虚拟分片」如何形成，从而控制查询如何分布。现在可以[配置](https://github.com/ClickHouse/ClickHouse/pull/45108)并行副本，让它在发起节点上向查询自动追加一个基于 [`parallel_replicas_custom_key`](https://clickhouse.com/docs/en/operations/settings/settings#settings-parallel_replicas_custom_key) 表达式的过滤条件，从而在把查询转发给所有参与副本之前就完成工作拆分：

![](https://i.imgur.com/PbRDCxX.png)

![3_23.3_release.png](https://clickhouse.com/uploads/3_23_3_release_247091c27f.png)

这对特定查询是有益的。例如对 `GROUP BY` 查询，如果把 group by 列用作 `parallel_replicas_custom_key` 表达式，那么发起节点就不需要合并来自各参与副本的本地结果了，因为本地结果之间不会出现分组重叠（因此当设置了 `parallel_replicas_custom_key` 时，[`distributed_group_by_no_merge`](https://clickhouse.com/docs/en/operations/settings/settings#distributed-group-by-no-merge) 会被自动设为 2）。

此外，你现在还可以通过 [`parallel_replicas_custom_key_filter_type`](https://clickhouse.com/docs/en/operations/settings/settings#settings-parallel_replicas_custom_key_filter_type) 设置来配置 `parallel_replicas_custom_key` 表达式以何种方式在参与副本节点之间拆分工作。当它设为 `default` 时，会在发起节点的查询中追加一个以 NODE_COUNT 为模的「取余」SQL 谓词（我们假定参与节点的数量为 `NODE_COUNT`，每个节点都有一个不同的标识符 `NODE_NUM`，取值范围 `0 到 NODE_COUNT - 1`）：

```sql
WHERE parallel_replicas_custom_key % NODE_COUNT = NODE_NUM
```

当 `parallel_replicas_custom_key_filter_type` 设为 `range` 时，`parallel_replicas_custom_key` 表达式的整个取值空间会被均匀地分给各副本节点，做法是为每个副本向查询追加一个「区间」谓词，简化后大致如下（用于区间过滤的 `parallel_replicas_custom_key` 表达式必须是**无符号整数**类型）：

```sql
WHERE parallel_replicas_custom_key >= NODE_NUM * (MAX_OF_VALUE_SPACE / NODE_COUNT)
  AND parallel_replicas_custom_key < (NODE_NUM + 1) * (MAX_OF_VALUE_SPACE / NODE_COUNT)
```

如果数据按 `parallel_replicas_custom_key` 在本地分布（[有序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)），并且 key 的取值在其数据类型的整个定义域里均匀分布（比如使用哈希值时就是这种情况），那么这种「区间」拆分配置是一种节省 IO 时间的优化。

> 💡 **译注**：为什么 `default`（取模）和 `range`（区间）要并存？取模能把数据行均匀摊开，但每个副本读到的都是「离散、跨整个键空间」的 granule，基本等于全量顺序扫描；区间拆法让每个副本只碰键空间的一段连续区间，如果磁盘上数据本来就按这个 key 有序（典型是 `ORDER BY` 里含该列），那么每个副本只需读自己那一段，IO 量能成倍下降。代价是它要求 key 是均匀分布的无符号整数，用非均匀 key 会导致副本间严重倾斜。

想进一步了解并行副本、以及如何把基于对象存储的集群算力吃满的读者，请期待我们即将发布的深入文章。

## 轻量删除正式 GA（Jianmei Zhang、Alexander Gololobov）

在[近期的一篇博客](https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse)里，我们探讨了在 ClickHouse 中删除和更新数据的各种策略。其中我们讨论了一个让删除变成更轻量操作的新特性——名字就叫「Lightweight Deletes」。在社区的强烈需求和期待下，我们现在宣布该特性正式可用，可以用于生产环境。

这种删除数据的方式现在是官方推荐、也是最高效的从 ClickHouse 删除数据的途径。它通过 `DELETE FROM table` 语法暴露，用户可以指定条件删除特定行，如下所示：

```sql
DELETE FROM table WHERE col1 = 'Hi' AND col2 = 2
```

用户需要了解，该特性利用一个内部列来标记被删除的行。这些行随后在常规 merge 周期中被移除。这带来几个影响，主要是行只会**最终**从磁盘上消失。虽然它们会被排除在搜索结果之外，但在其所属 part 被 merge 之前，被删除的行仍驻留在磁盘上。这发生所需的时间是不确定的。这意味着：

* 空间回收不会像[通过常规 mutation](https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse) 发起删除那样即时。如果空间节省至关重要（例如磁盘空间不足），请考虑使用 mutation。
* 由于不保证删除发生的时间，有合规要求的用户可能希望使用 mutation 来确保数据确实被删除。

除了这两种用例之外，我们建议用户从今天开始就把删除负载迁移到 ClickHouse 的新方式上。

## MySQL 兼容性（Robert Schulze、Flynn）

虽然 ClickHouse 多年来一直支持 MySQL 网络协议，但方言与支持的函数并不相同。这是有意为之，因为它让用户更容易编写分析型查询。不过，随着 [Google Looker](https://cloud.google.com/looker) 这类需要大量 MySQL 兼容性的第三方工具出现，我们一直在持续改进这一块的支持。诸如 `SELECT 'ClickHouse' REGEXP 'M?ouse$';` 这类运算符的支持对完整语法兼容很重要，而另一些函数如 [parseDateTime](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#type_conversion_functions-parseDateTime) 则给 ClickHouse 带来了新能力。这个函数增强了 ClickHouse 的日期解析能力，允许用户用 [MySQL 语法](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html#function_date-format)指定日期格式，用于经典的 [parseDateTimeBestEffort](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parsedatetimebesteffort) 无法正确推断日期时间的场景。

例如，假设你遇到一种用「年内第几天」来表示具体日期的格式：

```sql
SELECT parseDateTimeBestEffort('1994-127 23:23:23')

0 rows in set. Elapsed: 0.103 sec.

Received exception from server (version 23.3.1):
Code: 41. DB::Exception: Received from localhost:9000. DB::ParsingException. DB::ParsingException: Cannot read DateTime: unexpected number of decimal digits after year: 3: While processing parseDateTimeBestEffort('1994-127 23:23:23'). (CANNOT_PARSE_DATETIME)
```

现在可以用 MySQL 格式来解析这种格式了：
```sql
SELECT parseDateTime('1994-127 23:23:23', '%Y-%j %H:%M:%S')

┌─parseDateTime('1994-127 23:23:23', '%Y-%j %H:%M:%S')─┐
│                              	1994-05-07 23:23:23    │
└──────────────────────────────────────────────────────┘
```

对 Java 用户，我们也支持 [parseDateTimeInJodaSyntax](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#type_conversion_functions-parseDateTimeInJodaSyntax)，允许使用广为人知的 [Joda 语法](https://www.joda.org/joda-time/apidocs/org/joda/time/format/DateTimeFormat.html)：
```sql
SELECT parseDateTimeInJodaSyntax('1994-127 23:23:23', 'YYYY-DDD HH:mm:ss')

┌─parseDateTimeInJodaSyntax('1994-127 23:23:23', 'YYYY-DDD HH:mm:ss')─┐
│                                             	1994-05-07 23:23:23   │
└─────────────────────────────────────────────────────────────────────┘
```

上述改进打开了大量可能性，尤其是在 BI 工具方面。

## Grafana 中的 Traces

在我们[近期那篇](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)关于在 ClickHouse 上构建可观测性方案的博客中，我们聚焦于 trace，并意识到它们在我们官方 Grafana 插件中的渲染效果还有很大改进空间。只需少量改动，最新版本现已支持在 Grafana 中通过 [Traces Panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/traces/) 和 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/)来可视化 trace。这显然有助于理解你自己的服务和应用的行为，而正如那篇博客所强调的，我们还发现它是探索 ClickHouse 查询的有效工具。

ClickHouse 可以为任意查询生成 trace 数据，只要设置 `opentelemetry_trace_processors` 和 `opentelemetry_start_trace_probability`。为查询设置这两个参数后，会在系统表 `opentelemetry_span_log` 中生成一条 trace。每条 trace 由 span 组成，表示为上表中的行。每个 span 展示代码层面的查询执行情况，让用户能定位查询中开销大的执行步骤。利用这些数据和下面的步骤，用户现在可以在 Grafana 中把这些步骤可视化出来。

开启 trace、运行查询并记下 query id。为了可视化方便，下面我们显式把 max_threads 设为 1 以限制 trace 数据量：

```sql
// enable tracing
SET opentelemetry_trace_processors=1;
SET opentelemetry_start_trace_probability=1;


// run a query
SELECT
	toStartOfMonth(upload_date) AS month,
	sum(view_count) AS `Youtube Views`,
	bar(sum(has_subtitles) / count(), 0.55, 0.7, 100) AS `% Subtitles`
FROM youtube
WHERE (month >= '2020-08-01') AND (month <= '2021-08-01')
GROUP BY month
ORDER BY month ASC
SETTINGS max_threads = 1

Query id: 77931e25-b1a0-4eb1-82dc-786d95629f89
```

为确保按该 query id 以正确格式返回 trace 数据，请从 Grafana Explore 中运行以下查询。注意要在查询编辑器中把 `Format=Trace` 设好。

```sql
WITH '<query_id>' AS my_query_id
SELECT
	toString(trace_id) AS traceID,
	toString(span_id) AS spanID,
	if(toString(parent_span_id)='0', Null, parent_span_id) AS parentSpanID,
	'ClickHouse' AS serviceName,
	operation_name AS operationName,
	start_time_us/1000 AS startTime,
	finish_time_us/1000 AS finishTime,
	(finish_time_us - start_time_us)/1000 AS duration,
	arrayMap(key -> map('key', key, 'value', attribute[key]), mapKeys(attribute)) AS serviceTags
FROM clusterAllReplicas('default', 'system', 'opentelemetry_span_log')
WHERE trace_id IN (
	SELECT trace_id
	FROM clusterAllReplicas('default', 'system', 'opentelemetry_span_log')
	WHERE (attribute['clickhouse.query_id']) = my_query_id
)
ORDER BY startTime ASC
```

注意我们使用了 [clusterAllReplicas](https://clickhouse.com/docs/en/sql-reference/table-functions/cluster) 函数，这仅适用于 ClickHouse Cloud。本地用户可以直接使用 `opentelemetry_span_log` 表。

<a href='/uploads/spans_clickhouse_grafana_a95492a88e.png' target='_blank'><img src='/uploads/spans_clickhouse_grafana_a95492a88e.png'/></a>

接下来的自然问题是如何用这些 trace 来调试查询……请期待后续内容！在此期间，想在自己的服务上使用这一新能力，请立刻安装最新的 ClickHouse Grafana 插件。刚接触 tracing、想多读一些的读者，可以看我们[近期的博客](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)。关于安装和使用 Grafana 插件的更多信息也可以在[这里](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/?tab=installation)找到。

## 实用链接

* [23.3 版本变更日志](https://clickhouse.com/docs/en/whats-new/changelog#-clickhouse-release-233-lts-2023-03-30)
* [23.3 版本演示文稿](https://presentations.clickhouse.com/release_23.3/)
* [ClickHouse 23.3 版本网络研讨会](https://www.youtube.com/watch?v=ISaGUjvBNao)

## 总结

- 并行副本是 23.3 最重的一项变化：它在存算分离的 ClickHouse Cloud 上尤其自然，因为所有副本本来就共享同一份物理数据，节点数可以直接横向扩展而无需重分片。
- 启用需要打开 `allow_experimental_parallel_reading_from_replicas`，并用 `max_parallel_replicas` 控制参与副本数；由于仍带 experimental 前缀，生产启用前应做基准对比。
- 动态分片的价值取决于 key 的选择：用 `GROUP BY` 列做 `parallel_replicas_custom_key` 可以省掉发起节点的结果合并；用 `range` 拆法则要求 key 是无符号整数且分布均匀。
- Lightweight Deletes 已 GA 并成为推荐的删除方式，但它只是「标记 + 等 merge」，磁盘空间回收和合规删除这两类需求仍应继续用 mutation。
- `parseDateTime` / `parseDateTimeInJodaSyntax` 补上的是方言兼容层，主要受益方是 BI 工具接入，而不是新写的 ClickHouse 原生查询。
