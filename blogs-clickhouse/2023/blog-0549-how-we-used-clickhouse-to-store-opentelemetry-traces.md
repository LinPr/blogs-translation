# 我们如何用 ClickHouse 存 OpenTelemetry Trace，并让可观测性上一个台阶

> 原文标题：How we used ClickHouse to store OpenTelemetry Traces and up our Observability Game
> 原文链接：https://clickhouse.com/blog/how-we-used-clickhouse-to-store-opentelemetry-traces
> 发布日期：2023-04-14
> 原文作者：Mustafa Akın

---

## 核心要点

- Resmo 每天产生超过 **3 亿个 span**，且明确选择**全量采样（不采样）**——采样会在冷路径上留下盲区，恰恰是排障最需要的地方。
- 起初的方案是 fork OpenTelemetry Collector 直接写 Parquet 到 S3、再用 Athena 查询，但 Athena 有 **2–3 秒固定启动延迟**，且性能随文件数量下降，最终放弃。
- 改用 OpenTelemetry contrib 里的 **ClickHouse exporter**（当时为 alpha），三个月内没有遇到过问题。
- 单台 **c7g.xlarge**（4 核 Graviton3）+ 400 GB EBS 可存下 **40 亿+ span**：磁盘占用 **275 GiB**，未压缩为 **3.40 TiB**，压缩率约 **92%**。
- 为常用查询字段加物化列（`LowCardinality` 字符串）显著提速且不影响存储与压缩率；必须查 `system.mutations` 确认物化完成，因为 `ALTER TABLE` 返回快不代表数据已改写。
- 一整天的 `SpanAttributes` 全量扫描约 **90 秒**（3.146 亿行 / 141.35 GB）；连没有建索引的 `Events` 里搜异常消息也能在 **5 秒以内**完成。

## 导读

这是一篇很实用的落地记：一个 SaaS 配置审计平台把分布式追踪的后端换成了 ClickHouse，作者把「为什么不采样」「为什么放弃 S3+Athena」「单机到底能装多少 span」这三件事都算给你看了。文章的骨架是一串真实 SQL——从按 span 名看 P90/P95/P99，到用 `arrayJoin(SpanAttributes)` 摸清属性分布，再到用 `histogram` + `bar` 在 CLI 里画出「每条 trace 有多少 span」的直方图，最后用 `system.columns` 反查物化列的压缩比。读完你能直接抄走一份「用 SQL 做追踪卫生检查」的查询清单，也能理解为什么在这个负载上列式存储 + 物化列的收益会这么大。

---

[Resmo](http://www.resmo.com) 是一个通过 API 从云和 SaaS 工具采集配置数据的工具，用户可以用 SQL 探索这些数据、提出任何想问的问题。Resmo 自带数千条基于 SQL 的预置规则与问题，并通过过滤器、自由文本搜索或图视图提供对已采集数据的可视化探索能力。客户可以创建自己的规则，或使用自动化，在数据或规则状态发生变化时通过多种渠道接收通知。

从上千个 API 采集配置数据会产生大量网络调用，尤其是考虑到 RESTful API 往往需要多次请求才能取回完整数据。尽管这些 API 服务大多数时候都正常，但网络故障或服务端宕机等原因仍会偶发问题，可能针对某个服务，也可能针对某个客户。因此，拥有坚如磐石的可观测性来监控系统健康、发现异常并快速定位故障根因非常重要。

然而，传统的日志方式可能过于冗长且难以查询。另一方面，聚合后的指标可能提供不了足够的上下文，因此在发现和诊断具体问题时用处有限。所以，在 Resmo 我们采用 tracing，它能更好地展现请求及其对应响应的流转。这种做法让我们能高效地存储和查询 trace——这是[时序数据库](https://clickhouse.com/resources/engineering/what-is-time-series-database)类负载的常见挑战，而且考虑到每个客户每 10 分钟就有数千次 API 调用，数据量会迅速累积。今天，Resmo 的数据采集每天产生超过 3 亿个 span，并且随着客户规模增长还在快速上升。

面对 span 数量过多，通常的做法是采样。但这会造成盲区，让人难以发现那些很少发生、位于非 happy path 执行路径上的问题。为了避免这种情况，Resmo 选择用 OpenTelemetry 做**全量追踪（不采样）**，但我们仍然需要保持成本效益。许多传统可观测性厂商按写入事件数量或按用户收费，如果不做激进采样就会变得很贵。这种限制性的模式正是工程团队寻找[New Relic 等平台的低成本替代方案](https://clickhouse.com/resources/engineering/new-relic-alternatives/)的主要原因。此外，这些厂商中只有少数允许你在那些数据上跑自定义 SQL 查询。

一开始，我们想用 S3 和 Athena。我们 fork 了 OpenTelemetry collector，让它直接把 Parquet 文件写到 S3，并把非常常见的 span 属性（比如 tenant 和 user ID）加成额外列以便高效查询。但尽管 Athena 能查询海量数据，它有 2–3 秒的固定启动延迟。这对最简单的查询来说也很烦人，比如我们只按 ID 查找 trace，或者做简单的切片聚合。另外为了效率，Parquet 文件是每 60 秒生成一次的。Athena 的性能会随生成文件的数量下降，而且最终拿到的数据仍然有延迟。意识到 Athena 可能不是最佳前进方向后，我们决定试试 ClickHouse。当时 [OpenTelemetry contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter)里已经有可用的 exporter 了。虽然它还处于 alpha 状态，但自我们 3 个月前实施以来，没有遇到过任何问题。

{{< figure src="/images/posts/clickhouse/blog-0549-how-we-used-clickhouse-to-store-opentelemetry-traces/01-flow.svg" caption="为什么放弃 S3+Athena：同一批 trace 既可落成每分钟一个的 Parquet 文件再等 Athena 冷启动，也可由 ClickHouse exporter 直接写入本地表立即可查——省掉的不是存储，而是那条 2–3 秒的固定等待。" >}}

## 存储与压缩

我们自己托管 ClickHouse 实例，因为 OpenTelemetry Java Agent 的自动埋点也可能把敏感值写进 span。这也是应对该问题的一种成本有效方式。用单台 c7g.xlarge 节点（4 核，基于 Graviton3）加 400 GB 预置 EBS 磁盘，我们能存下 40 亿以上的 span。这占用了磁盘上 275 GiB，而未压缩时为 3.40 TiB——压缩率 92%，相当惊人！如果查询要扫描大量数据，计算通常受 IO 限制，无法把 CPU 全部用满。如果我们用带本地盘的实例并把 S3 作为分层存储，也许能获得更好的性能和更长的保留期。不过除非我们要扫描数十亿行，当前配置基本够用。

## 定制与经验教训

为了提升常用查询的性能，我们为查询、监控和仪表盘中高频使用的字段添加了[物化列](https://clickhouse.com/docs/en/sql-reference/statements/alter/column#materialize-column)：比如 tenant 和 user ID，以及一些 span 特有的字段如 URL。这些新列是 [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality) 字符串，显著提升了查询性能，且没有影响存储和压缩率。添加新的物化列时，一定要从 [`system.mutations`](https://clickhouse.com/docs/en/operations/system-tables/mutations) 表检查它们的状态，以避免出问题。虽然 [`ALTER TABLE`](https://clickhouse.com/docs/en/sql-reference/statements/alter/update) 命令可能很快就返回，但实际的物化过程需要读取所有数据并执行表达式。

> 💡 **译注**：物化列的代价被低估的地方正在这里——`ALTER TABLE ... ADD COLUMN ... MATERIALIZED` 返回之后，后台 mutation 才真正开始回填历史数据。此时新写入的 part 已经带上该列，而旧 part 还在排队重写，于是同一列在不同 part 上处于「有的有值、有的待算」的中间态；如果这时就依赖新列做过滤或 join，结果会静默地不完整。所以查 `system.mutations` 里的 `is_done` 不是可选的谨慎，而是正确性的前提。

为了实现分布式追踪，我们用了 [OpenTelemetry Collector 与 ClickHouse](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter) 以及 [Java agent](https://opentelemetry.io/docs/instrumentation/java/automatic/) 的开箱即用配置。尽管自动 Java 埋点在大多数情况下都能工作，我们还是以针对具体上下文的标签形式，给 span 补充了一些手动埋点，例如 tenant ID、user ID、领域特定的标签，或与我们业务功能相关的自定义度量。

## 埋点、查询与洞察

传统的分布式追踪服务往往聚焦于基于耗时的基本监控，以及用于服务发现、定位瓶颈和关键路径的简单 group by 聚合。这些都有用，但能写 SQL 给了我们前所未有的灵活性。作为 SQL 爱好者，Resmo 的我们渴望把这种灵活性开放给客户，让他们能轻松提出任意问题。

ClickHouse 另一个有用的特性是它可以很轻松地[连接到 Postgres](https://clickhouse.com/docs/en/integrations/postgresql/postgres-with-clickhouse)，让我们能在可观测性查询里用它。例如，我们可以把 span 里的 user 和 tenant ID 与实际账户名、Postgres 数据库中的账户状态 join 起来。在未来的路线图中，我们想尝试 [MateralizedPostgreSQL](https://clickhouse.com/docs/en/engines/database-engines/materialized-postgresql) 引擎以提升性能。我们还计划利用[字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)来简化一些查询。

数据可视化我们用 Grafana。[ClickHouse 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)有一个好用的查询构建器，也提供了用于时序过滤的有用宏，让我们能把 span 随时间的变化可视化。我们还用 IntelliJ IDEA 和 DataGrip 连接 ClickHouse 写查询。CLI 上的进度条正是它如此出色的原因，它清晰地告诉我们查询跑得怎么样。起初看到即使复杂的查询进度也这么快，我很惊讶，但现在我已经习惯了，无法想象用别的东西。

![resmo-query.png](https://clickhouse.com/uploads/resmo_query_337ca1670a.png)

虽然也有 SigNoz 和 Uptrace 这样的开源方案以 ClickHouse 为基础，我们还是选择直接使用 ClickHouse，以加深对它的理解，尤其是当我们开始把一些高流量数据迁到该平台时。下面我们列出一些自己最常用的查询，希望能帮到别人。

## span 的平均值与分位数耗时

这是最明显也最简单的一个，但也是最常用的。因为我们经常想找出离群点，再从那里下钻到具体的时间段、函数、tenant 或客户。记住一定要包含 Timestamp 过滤，否则查询会扫描所有数据。为了让快速探索更容易，我们创建了 **traces5m**、**traces1h**、**traces4h** 和 **traces1d** 这几个视图，避免每次都要按时间戳过滤。我们还创建了一个参数化视图，可以按任意小时数过滤，以简化即席查询：

```sql
CREATE VIEW traces AS
SELECT *
FROM otel_traces
WHERE Timestamp > (NOW() - toIntervalHour({hr:Int}))

SELECT COUNT(*) FROM traces(hr=5)
```
与我们通常的预期相比，那些确实扫描了全部数据的查询也完成得相当快，而且大多受磁盘带宽限制。目前我们用 EBS，但也计划试验把 S3 作为后端存储并搭配本地盘，以及不同的 CPU 类型和内存设置。

```sql
SELECT
    SpanName,
    COUNT(*),
    avg(DurationMs),
    quantile(0.9)(DurationMs) AS p90,
    quantile(0.95)(DurationMs) AS p95,
    quantile(0.99)(DurationMs) AS p99
FROM otel.otel_traces
WHERE Timestamp > NOW() - toIntervalHour(24)
GROUP BY 1
ORDER BY p99 DESC
LIMIT 10
```

## 把 Aurora PostgreSQL 与 ClickHouse 的数据结合起来

在 Resmo，我们主要用 Aurora Postgres 存储应用数据。span 由 ClickHouse 通过自动埋点产生。对每一个进来的 HTTP 请求或从 SQS 处理的异步消息，我们都会创建一个带 `account_id` 和 `user_id` 的新 root span。

我们产品里的限流（Rate Limiting）功能是用各种 key 手动埋点的。不过为了避免测试期间出错，E2E 测试被排除在这套埋点之外，并通过 HTTP header 传递一个共享密钥以便快速实现。为了监控使用情况，发生限流检查的那些 span 会用另一个属性标识出来。

由于内部的限流 span 缺少 account ID 属性，必须借助 SQL join 通过引用 root span 来在内部 span 中定位它。随后该 span 会与包含账户名的 Postgres 表 join，从而不必把 account ID 复制到每个 span，也不必在手动埋点里去查账户名。虽然看起来有点复杂，但这是说明我们为什么喜欢 SQL 的一个很好的例子。

```sql
SELECT a.name AS accountName,
       count(1)
FROM otel.otel_traces t
JOIN default.accounts a ON t.account_id = a.id
WHERE Timestamp > NOW() - interval 48 HOUR
  AND ParentSpanId = ''
  AND TraceId IN
    (SELECT DISTINCT TraceId
     FROM otel.otel_traces
     WHERE Timestamp > NOW() - interval 48 HOUR
       AND SpanName = 'RateLimiterService.checkLimit'
       AND SpanAttributes['rate_limiter.bypassed'] = 'true')
  AND account_id != ''
GROUP BY 1
```

## 洞察 SpanAttributes

尽管自动埋点提供了大量有价值的信息，但要在其中穿行可能很困难。[Map 函数](https://clickhouse.com/docs/en/sql-reference/functions/tuple-map-functions)可以帮助分析 SpanAttributes，方法是统计 key 的数量并评估其取值唯一性。这种做法能帮你更深入地探索数据。不过要注意，这个查询会读取整个 SpanAttributes map，而它构成了 trace 数据的大部分。因此，查询一整天数据可能要花相当长的时间——在我们的场景里大约是 90 秒。尽管如此，考虑到这个查询读取的数据量，性能依然很出色。请注意，出于隐私原因，部分输出已被移除。

```sql
WITH x AS
    (
        SELECT untuple(arrayJoin(SpanAttributes)) AS x
        FROM traces1d
    )
SELECT
    `x.1` AS key,
    uniqExact(`x.2`) AS unqiues,
    count(1) AS total
FROM x
GROUP BY 1
ORDER BY 2 DESC
LIMIT 50

┌─key──────────────────────────────────┬─unqiues─┬─────total─┐
│ poller.sqs.message_id                │ 2903676 │   2907976 │
│ thread.name                          │ 2811101 │ 312486284 │
│ http.url                             │ 1737533 │  31551967 │
│ requestId                            │   62068 │     62078 │
│ net.peer.name                        │    1352 │ 147641850 │
│ aws.bucket.name                      │    1179 │    757770 │
│ http_request.referer                 │     356 │      6904 │
│ rpc.method                           │     315 │  28193140 │
│ db.sql.table                         │      53 │  2822582  │
└──────────────────────────────────────┴─────────┴───────────┘

50 rows in set. Elapsed: 93.042 sec. Processed 314.64 million rows, 141.35 GB (3.38 million rows/s., 1.52 GB/s.)
```
很明显，最频繁的 key 是线程名，它们是自动创建的。然而我们的 Aurora 数据库一直被 SQL 查询访问，结果是 280 万次数据库调用中只访问了 53 张表。message 或 request ID 这类字段则倾向于几乎全是唯一值。

分析数据与 key 的分布能让你创建物化字段，并提供更多深入探索数据的机会。

## 追踪卫生与调试

虽然自动埋点可能极其有用，但它也可能产生数量压倒性的 span，让人难以在其中穿行。此外，如果你加上自己的 span 和属性，数据集会变得更拥挤，调试也更困难。要判断你采集的数据是否有价值，你同样可以简单地用 SQL！

一个选项是评估每条 trace 的 span 数量。这对我们尤其重要，因为我们有些 trace 包含大量网络调用。每个网络调用都表现为一个 span。理想情况下，为了可靠性，单条 trace 应尽可能只包含一个工作单元，而不包含成千上万个网络调用。下面的 SQL 查询计算每条 trace 的 span 数量并生成直方图。为了在 CLI 里可视化输出，我们可以使用内置的 [bar](https://clickhouse.com/docs/en/sql-reference/functions/other-functions#bar) 函数。此外，[log](https://clickhouse.com/docs/en/sql-reference/functions/math-functions#logx-lnx) 函数被用来画出更易理解的图形。

```sql
WITH histogram(10)(total) AS hist
SELECT
    round(arrayJoin(hist).1) AS lower,
    round(arrayJoin(hist).2) AS upper,
    arrayJoin(hist).3 AS cnt,
    bar(log(cnt), 0, 32) AS bar
FROM
(
    SELECT
        TraceId,
        COUNT(*) AS total
    FROM traces1d
    GROUP BY 1
    ORDER BY 2 ASC
)

Query id: 74363105-dc0b-4d07-a591-f4096d7302cf

┌─lower─┬─upper─┬────────cnt─┬─bar─────────────────────────────────────┐
│     1 │   144 │ 6232778.75 │ ███████████████████████████████████████ │
│   144 │   453 │    1263445 │ ███████████████████████████████████     │
│   453 │   813 │  206123.75 │ ██████████████████████████████▌         │
│   813 │  1300 │      28555 │ █████████████████████████▋              │
│  1300 │  1844 │     923.75 │ █████████████████                       │
│  1844 │  2324 │    166.125 │ ████████████▊                           │
│  2324 │  2898 │       94.5 │ ███████████▎                            │
│  2898 │  3958 │     24.625 │ ████████                                │
│  3958 │  5056 │         65 │ ██████████▍                             │
│  5056 │  5537 │       12.5 │ ██████▎                                 │
└───────┴───────┴────────────┴─────────────────────────────────────────┘

10 rows in set. Elapsed: 7.958 sec. Processed 314.47 million rows, 15.41 GB (39.52 million rows/s., 1.94 GB/s.)
```
过去 24 小时里，有超过 1000 条 trace 各自包含 1300 个以上的 span。这可能会成为问题。不过在 Resmo，我们会做大量分页调用，在某些集成里每一页都必须额外发起调用，所以这个 span 量级是可以预期的。

## 搜索 Java 异常消息

我们的后端用 Kotlin，自动埋点会把任何异常消息按预期格式放进 Span 的 Events 字段。我们可以用 ClickHouse 的[字符串函数](https://clickhouse.com/docs/en/sql-reference/functions/string-functions)搜索它们。通常我们会为重要异常创建告警并路由到 OpsGenie。但数据采集容易出间歇性错误，所以我们会把它们聚合起来。下面的查询用 `hasToken` 函数在异常消息中搜索 token。你也可以用 [multiSearchAny](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions#multisearchanyhaystack-needle1-needle2--needlen) 函数，但它会在字符串任意位置查找，可能产生大量结果。

最令人印象深刻的是，这些数据完全没有建索引（比如用[倒排索引](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/invertedindexes)），而搜索一整天的数据仍然能在 5 秒内完成。

```sql
SELECT
    SpanName,
    arrayJoin(Events.Attributes)['exception.message'] AS message,
    count(1)
FROM traces1d
WHERE (message != '') AND hasToken(lower(message), 'exceeded')
GROUP BY
    1,
    2
ORDER BY 3 DESC
LIMIT 20

10 rows in set. Elapsed: 4.583 sec. Processed 314.64 million rows, 20.67 GB (68.66 million rows/s., 4.51 GB/s.)
```

## 查看物化列的压缩统计

添加物化列会加速查询，但它们也带来额外的存储成本。在为 SpanAttributes 里的每个属性都创建物化列之前，你应该判断性能提升是否值得额外存储成本。虽然 SpanAttributes 和 ResourceAttributes 占用空间最多，但它们目前有惊人的 14–15 倍压缩比。物化列的大小也能在结果中看到，`http.url` 是个值得注意的例子。尽管未压缩大小为 59 GB，它压缩到 3.30 GB，压缩率 18 倍——因为大多数 URL 都是相似的。像 `integration_id` 这样基数更低的列，压缩率更惊人，达到 80 倍。

```sql
SELECT
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'otel_traces' AND default_expression != ''
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC

┌─name──────────────┬─compressed_size─┬─uncompressed_size─┬──ratio─┐
│ DurationMs        │ 14.64 GiB       │ 14.72 GiB         │   1.01 │
│ http.url          │ 2.57 GiB        │ 46.00 GiB         │  17.92 │
│ topDomain         │ 163.23 MiB      │ 28.19 GiB         │ 176.84 │
│ account_id        │ 96.93 MiB       │ 6.73 GiB          │  71.15 │
│ net.peer.name     │ 79.11 MiB       │ 7.36 GiB          │   95.2 │
│ db_statement      │ 67.39 MiB       │ 4.64 GiB          │  70.51 │
│ integration_id    │ 51.50 MiB       │ 7.17 GiB          │ 142.61 │
│ account_domain    │ 46.33 MiB       │ 4.55 GiB          │ 100.48 │
│ datasave_resource │ 41.01 MiB       │ 4.09 GiB          │ 102.01 │
│ user_id           │ 27.86 MiB       │ 3.74 GiB          │ 137.29 │
│ integration_type  │ 16.89 MiB       │ 3.70 GiB          │  224.5 │
│ rpc.service       │ 12.29 MiB       │ 3.70 GiB          │ 308.63 │
│ rpc.system        │ 12.21 MiB       │ 3.70 GiB          │ 310.65 │
│ account_name      │ 12.15 MiB       │ 3.70 GiB          │ 312.13 │
│ hostname          │ 12.13 MiB       │ 3.70 GiB          │ 312.76 │
└───────────────────┴─────────────────┴───────────────────┴────────┘
```

有一列特别有意思：`topDomain`，它从 `net.peer.domain` 这类自动埋点取值里提取域名，用来精确定位网络问题。虽然这不是完美的方案、看起来也很 hacky，但它给出的摘要足够好，我们之后可以再下钻。我们用下面的函数把反转后的域名按点切分，取第 1 段和第 2 段，再反转回来。

```no-code
  `topDomain` String DEFAULT reverse(concat(splitByChar('.', reverse(net.peer.name))[1], '.', splitByChar('.', reverse(net.peer.name))[2]))
```

通过在写入时计算并物化这个表达式，我们可以轻松创建下面这个 Grafana 仪表盘，用可视化的方式识别外部服务的性能：

![resmo_grafana](https://clickhouse.com/uploads/resmo_grafana_f9d7decd10.png)

## 总结

- **不采样是有意的成本交换**：Resmo 无法承受在冷路径上留盲区，于是用「全量采集 + 高压缩 + 便宜硬件」把成本压回来，而不是用采样把数据丢掉。92% 的压缩率正是这个交换成立的前提。
- **单机能力比想象中强**：4 核 c7g.xlarge + 400GB EBS 装下 40 亿 span / 275 GiB，说明追踪后端的瓶颈通常在查询模式而非存储容量。若瓶颈变成全表扫描，再考虑本地盘 + S3 分层。
- **S3+Athena 不适合交互式排障**：2–3 秒固定启动延迟加上按文件数退化的性能，正好落在「按 ID 查一条 trace」这种最常用、最该快的查询上。选择存储时要先看最常用的查询形态，而不是最大吞吐。
- **物化列是这项方案里性价比最高的优化**：把 tenant / user ID、URL 提成 `LowCardinality` 列，查询提速显著却不牺牲压缩率；但必须查 `system.mutations` 等回填完成，否则会读到不完整数据。
- **用 SQL 做「追踪卫生」检查**：统计每条 trace 的 span 数（直方图）、统计 SpanAttributes 的 key 基数，这两个查询能在几分钟内告诉你埋点是否失控——这是通用追踪 SaaS 很难提供的自由度。
- **没有索引也能快**：在未建倒排索引的 `Events` 字段里搜一天量的异常消息只要 4.6 秒，原因是列式扫描 + 高压缩 + 向量化执行把 IO 量本身压得很低；反过来说，加索引前先确认扫描成本真的构成瓶颈。
