# 高基数下的 ClickHouse 与 Prometheus（下）：ClickHouse 里的基数

> 原文标题：ClickHouse vs Prometheus for High Cardinality, Part 2: Cardinality in ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-vs-promethous-high-cardinality-part-2-cardinality-in-clickhouse
> 发布日期：2026-07-30

---

## 核心要点

- ClickHouse 用「宽事件（wide events）」替代「序列对象」：一次请求就是一行，标签放在 `Map(LowCardinality(String), String)` 里，新的标签组合只是多一行，**不产生新的结构对象**。
- 26.03 的分桶 Map（`map_serialization_version = 'with_buckets'`）让单键读取只访问对应的 bucket，官方称单键点查可提升 **2–49 倍**，这也是 Map 类型过去在读取时的最大短板。
- 物化列（`MATERIALIZED labels['host']`）可以进 `ORDER BY`，稀疏主键按 granule（约 8000 行）只记首值，于是常用维度的过滤能直接跳过无关 granule；后加物化列不用重写历史数据。
- `mapKeys` / `mapValues` 上的倒排索引让未物化的动态标签（`container_id`、`pod_id`）也能剪枝，不必为每个标签建专用列。
- 基数的代价**没有消失，只是搬到了读取时**：按 `request_path` 这类高基数列做 `GROUP BY` 会从 0.12 秒级别跳到 **9.4 秒、峰值内存 22.8 GiB**，加 `max_bytes_before_external_group_by` 后降到 9.57 GiB（耗时 13.9 秒）。
- ClickHouse 不是 Prometheus 的平替：ClickStack 目前通过更高层的查询构造器暴露 Prometheus 风格指标，PromQL 语义覆盖仍有限，中低基数、PromQL 告警、单序列精确查询仍是 Prometheus 的主场。

## 导读

上一篇拆解了 Prometheus 为什么怕高基数：每条唯一标签组合都是一个独立序列，带着自己的内存、索引和生命周期。这一篇回答「那 ClickHouse 为什么不怕」——但它给出的答案比宣传口号克制得多：ClickHouse 并没有让基数免费，只是把成本从**摄入时的写放大**挪到了**查询时的聚合与建模决策**。文章沿着宽事件模型、Map 类型与分桶序列化、物化列、稀疏主键与倒排索引一路讲到真实的 53 亿行查询，明确标出 9.4 秒那次 GROUP BY 的代价，最后划清边界：什么负载该用 ClickHouse，什么负载 Prometheus 依然更合适。

---

在[上一篇文章](https://clickhouse.com/blog/clickhouse-vs-promethous-high-cardinality-p1-understanding-the-problem)里，我们探讨了高基数为什么会给 Prometheus 以及其它面向序列的时序数据库带来挑战。我们看到，当每种唯一标签组合都创建一个独立时间序列时，底层存储模型会随着维度与 churn 的增加引入内存开销、写放大、运维复杂度和查询时的取舍。

你经常听我们说，ClickHouse 用于可观测性负载时受高基数影响不大。对我们通常所指的那类负载来说这是真的，但它需要加上限定条件。**ClickHouse 仍然要为基数付费，只是大多发生在查询时，而不是摄入时。**

本文会探讨 ClickHouse——以及更广泛的列式数据库——为什么处理高基数可观测性数据的方式与 Prometheus 这类系统如此不同。

我们也会讲到这套模型弱于 Prometheus 的地方。ClickHouse 不是 Prometheus 的即插即用替代品，这种做法要求你用另一种方式思考遥测、埋点和聚合。

## 为什么基数在 ClickHouse 里是另一回事

要理解高基数在 ClickHouse 里为什么表现不同，我们首先要重新思考可观测性数据如何建模。ClickHouse 不把遥测当作上百万条独立维护的时间序列，而是鼓励改用一种表示方式：把指标表达为表中的行，行里带着属性和测量值，之后在查询时聚合。

这通常被称为「宽事件（wide events）」方法，由 [Charity Majors 等实践者推广开来](https://charity.wtf/2022/08/15/live-your-best-life-with-structured-events/)。如果这样更好理解，你可以简单地把它想成「带指标附加信息的日志」。我们先看看它与传统 Prometheus 式指标模型有什么不同。

### 把指标当作宽事件

需要强调的是，我们并不打算在 ClickHouse 里直接建模 Prometheus 的指标、指标类型或 PromQL 语义——尽管这块[工作已经在推进](https://github.com/ClickHouse/ClickHouse/pull/102246)，而且这个模型确实有好处，后面会讲。宽事件方法提倡的是更大范围的转向：从传统 Prometheus 指标模型转向面向事件的可观测性数据模型。

在这个模型里，遥测被表示为带时间戳的事件，事件包含维度、属性和数值测量，而不是独立维护的时间序列。指标不再作为一条有自己身份和生命周期的独立序列存储；每个事件带着上下文属性，以及一个或多个数值测量。查询时再把这些事件动态聚合成所需的视图、速率、汇总或时间桶。

重要的是，这通常是一种更宽松、更自然的产生遥测的方式。应用不必预先定义严格的指标 schema，只需发出带数值的结构化事件。ClickHouse 可观测性部署里常见的一种模式，是使用宽事件 schema [比如 `otel_logs`](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas) 把指标直接和日志存在一起。

举例来说，服务不必为响应时间、请求数、状态码和主机分别定义多个独立指标，而可以简单地发出这样的事件：

```js
logger.Info("request completed",
    zap.String("host", "host-42"),
    zap.String("application", "checkout-service"),
    zap.String("request_path", "/api/payments"),
    zap.Uint16("status", responseStatus),
    zap.Uint64("response_time", responseTime),
    zap.Uint64("size", responseSize),
)
```

用宽事件，请求本身就是遥测的自然单位。所有上下文维度和测量都留在同一个事件上。而在 Prometheus 式模型里，同样的信息通常会被拆解到多个指标定义、counter、gauge、histogram 和标签组合中。一旦这样坍缩成聚合结果，各个独立信号就丢失了，无法恢复。宽事件把这个关系倒过来：聚合是从原始事件**派生**出来的，而不是取代原始事件，所以图上任何一个尖峰都能追回到产生它的那些具体请求。

---

## 立即开始

想看看 ClickHouse 在你的可观测性数据上表现如何？几分钟内就能在 ClickHouse Cloud 里上手 Managed ClickStack，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-1445-get-started-today-sign-up&utm_blogctaid=1445)

---

### 列式存储

接受宽事件模型时，我们的第一直觉可能是从传统分析型负载里取经，把每个标签建模成一个专用列。对稳定的 schema 来说这确实可行，但在可观测性里几乎不现实，而且它并不是宽事件 schema。标签往往是动态的、高基数的、不可预测的，硬性的事前 schema 定义难以维护，也不适合真实世界的遥测数据。

```sql
CREATE TABLE metrics
(
    `time` DateTime CODEC(Delta(4), ZSTD(3)),
    `host` LowCardinality(String),
    `application` LowCardinality(String),
    `request_path` String,
    `remote_addr` IPv4,
    `remote_user` LowCardinality(String),
    `request_type` LowCardinality(String),
    `request_protocol` LowCardinality(String),
    `status` UInt16,
    `domain_referer` LowCardinality(String),
    `browser` LowCardinality(String),
    `device` LowCardinality(String),
    `response_time` UInt16,
    `size` Decimal(7, 1)
)
ENGINE = MergeTree
ORDER BY (host, toStartOfMinute(time), status, application, request_path, remote_addr)
```

> 上面这个 schema 虽然为每个标签优化了一个列，但在频繁新增指标的动态环境里并不现实。**这不是推荐的宽事件 schema。**

为了处理这种动态结构，我们推荐 ClickHouse 的 [`Map`](https://clickhouse.com/docs/sql-reference/data-types/map) 类型。

> 由于[我们在文档里深入讨论过](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schema/map-vs-json)的原因，对可观测性负载我们推荐使用 Map 类型而不是 JSON 类型。

Map 类型把标签存成键值对，键表示标签名，值表示标签值。它的主要限制是所有键和值必须共享同一类型，即 `Map<String, type>`。实践中这通常意味着值以字符串存储。这虽然灵活，但如果值需要被解释成数值或其它强类型数据，就可能需要在查询时做类型转换。

历史上 Map 在读取时也有一个重要缺点：读单个标签需要读取整个 map 结构以及与之关联的所有标签，造成可观的 I/O 开销。不过，最近对[分桶 Map（sharded maps）](https://clickhouse.com/blog/clickhouse-release-26-03#sharded-map)的支持基本缓解了这个问题，因为它允许更有选择性地访问 map 内容。

对前面的例子，宽事件的表 schema 可能长这样：

```sql
CREATE TABLE events
(
    `time` DateTime CODEC(Delta(4), ZSTD(3)),
    `labels` Map(LowCardinality(String), String),
    `response_time` UInt16 MATERIALIZED toUInt16(labels['response_time']),
    `host` LowCardinality(String) MATERIALIZED labels['host'],
    `status` LowCardinality(String) MATERIALIZED labels['status'],
    `application` LowCardinality(String) MATERIALIZED labels['application'],
    INDEX idx_labels_keys mapKeys(labels) TYPE text(tokenizer = array),
    INDEX idx_labels_vals mapValues(labels) TYPE text(tokenizer = array)
)
ENGINE = MergeTree
ORDER BY (host, toStartOfMinute(time), status, application)
SETTINGS
    map_serialization_version = 'with_buckets',
    max_buckets_in_map = 32,
    map_buckets_strategy = 'sqrt';

```

*注意这里的设置强制对 map 分桶。更多细节见[这里](https://clickhouse.com/docs/sql-reference/data-types/map#bucketed-map-serialization)。*

> 原则上，这个 schema 与 [ClickStack 用于 OpenTelemetry 日志](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas#logs)的 schema 非常相似，只是大幅简化了。在 ClickStack 里，resource 和 scope 属性实际上充当了动态标签 map。

这个 schema 随后利用了下面讨论的同样技术，比如对 map 键和值建文本索引。所以 ClickHouse 不需要用「序列对象」来思考，它只是存储一行行数据，每行含一个时间戳、一个分桶的标签 map，以及若干常规数值列作为指标值。

我们还[把标签 map 里的键物化出来](https://clickhouse.com/docs/use-cases/observability/clickstack/performance_tuning#materialize-frequently-queried-attributes)——那些我们预计会被频繁过滤或访问的键——让它们作为磁盘上的专用列存在。物化在插入时自动发生，使 ClickHouse 能在查询时直接过滤、剪枝和读取这些维度，而无需访问 labels map，从而降低常见访问模式的 I/O。

同样的做法也可以用在频繁查询的数值上。在上面的例子里，`response_time` 从 map 物化成专用的强类型列，因为它预期会被经常聚合。这样在计算 `avg(response_time)` 或百分位时，就避免了反复访问 map 和查询时的类型转换。

重要的是，物化列也可以在数据已经摄入之后再加。新插入的行会物理地在磁盘上存储该物化列，而旧行在被查询时仍可从底层 map 间接解析出值。比如，如果我们后来判断 `labels['region']` 成了常用过滤条件，可以这样加：

```sql
ALTER TABLE events
ADD COLUMN region LowCardinality(String)
MATERIALIZED labels['region'];
```

新数据会立刻受益于直接列访问、剪枝和更好的压缩，而历史行依然可以通过 `region` 查询——无需全表重写。

在内部，`Map` 表示为键值对数组，并采用分桶序列化：根据标签名的哈希把键分布到多个相互独立的桶里。这意味着读取特定标签的查询只需访问包含该键的那个桶，而不是整个 map 结构。指标列本身独立存储，并与标签分开压缩。

![ClickStack 中的 Map 类型](https://clickhouse.com/uploads/map_type_clickstack_0ce07ceb2c.png)

> *① 每次插入首先用默认的 `Map` 布局创建一个 Level 0 part，此时键和值以平铺数组存储，不做分桶。② 后续插入会以相同格式创建更多 Level 0 part。由于这些 part 较小，扫描完整的键和值数组通常并不昂贵。③ 在后台 merge 时，ClickHouse 通过对键做哈希把 `Map` 重写成按桶存储。当访问 `labels['status']` 这样的键时，ClickHouse 计算键的哈希，只读取对应的桶而不是整个 map，显著减少读取时的 I/O。实践中，视 map 大小不同，这可以把单键查找性能提升 2–49 倍。*

Prometheus 做的正好相反。在 Prometheus 里，每种新的标签组合都会创建一个新的序列对象，带着自己的元数据、chunk 和索引开销。在 ClickHouse 里，新增一种标签值组合并不会创建一个新的结构对象或内存中的序列表示，它只是多了一行，这行带有另一组标签值。

行被插入时，会作为一个 part 写到磁盘，并按目标表的主键排序——在这个例子里是 host、按分钟粒度的时间戳、status 和 application。在 ZSTD 压缩之前，可以对每列施加编解码器（codec），以尽量减少未来读取时的 I/O。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/otel_compression_90762792c2_d2f785fca8.mp4" type="video/mp4" />
</video>

为了控制每张表的 part 数量，后台 merge 任务会周期性地把小 part 合并成大 part，同时保持指定的排序顺序，直到达到可配置的压缩大小（通常约 150 GB）。随着时间推移，这个过程形成一棵层次化的合并 part 结构。

![part 合并](https://clickhouse.com/uploads/part_merging_c7cdd2fb3d.png)

插入时，ClickHouse 写的是**行**，而不是**序列对象**。

### 列式存储的好处

即使标签本身存在 Map 里而不是完全独立的列中，表的列式布局和排序仍然带来几项重要好处。

* **借助数据剪枝快速过滤** —— 稀疏索引建立在表的排序键上，在这个例子里排序键由从标签 map 物化而来的常用过滤维度、以及时间戳组成。

    在上面的例子里，host、status、application 这类标签被物化成专用列并纳入排序键。数据按 part 存储，每个 part 划分成约 8000 行的 granule。对每个 granule，ClickHouse 只记录排序键列的第一个值，而不是为每一行建索引——这就是它被称为「稀疏」索引的原因。

    由于数据在物理上先按常用查询维度、再按时间排序，取值相近的行自然在磁盘上聚集在一起。这让 ClickHouse 在按 host、application、status 或时间范围等常用标签过滤时，能高效地跳过 granule。它不必扫描整个数据集，而是跳过大量无关数据区段，只读取可能包含匹配行的 granule，从而显著减少 I/O 并提升查询性能。

    `mapKeys(labels)` 和 `mapValues(labels)` 上的二级索引进一步补充了这一点。这些倒排索引让 ClickHouse 即使过滤那些没有物化成专用列的标签也能剪枝 granule，从而为高度动态的维度保留灵活性。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/primary_index_otel_267c05faa1.m4v" type="video/mp4" />
</video>

* **压缩** —— 即使标签存在 Map 里，ClickHouse 仍能为可观测性负载取得出色的压缩效果。数据物理上按 host、status、application 这类常用过滤维度、再按时间排序。这自然把标签集合相似、指标值相似、字符串重复的行聚在一起，形成很强的局部性，压缩算法可以高效利用。

    把频繁查询的标签物化成专用列会进一步提升压缩。由于相同值的行在磁盘上连续存储，字典编码和压缩编解码器会显著更有效。

    已物化的指标列，比如上面例子里的 `response_time`，仍然完全按列存储，并使用类型专用编解码器加上 ZSTD 这类通用压缩算法独立压缩。数值列还能受益于 [Delta](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 或 [Gorilla](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf) 这类编解码器。

    Map 结构本身压缩效果也很好。标签键在行之间高度重复，而许多标签值在真实负载里表现出很强的时间局部性——把常用的 map 标签放进主键有助于这种局部性。再结合分桶 map 序列化，ClickHouse 即使在标签集合高度动态的情况下也能保持很好的压缩特性。

* **减少 I/O** —— 查询只需读取满足该查询所需的 granule、列和 map 桶。频繁过滤的标签和指标，比如 `host`、`response_time` 和 `status`，被物化成专用列，使很多常见查询完全不必访问标签 map。由于这些物化列是排序键的一部分，ClickHouse 可以在读取指标数据之前高效地剪掉 granule。

    对只存在分桶 `Map` 里的标签，ClickHouse 只读取包含所请求键的那个桶，而不是整个标签结构。与早期的 map 实现相比，这显著减少了 I/O，同时保留了动态标签的灵活性。

    这个 schema 还在 `mapKeys(labels)` 和 `mapValues(labels)` 上定义了[倒排索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)。这些索引让 ClickHouse 在过滤未物化标签时能进一步剪掉 granule，避免读取那些不可能包含所请求标签名或值的 granule。这使得即使面对 `container_id` 或 `pod_id` 这类高度动态的维度，也能高效过滤，而不需要把每个标签都变成专用列。

    由于指标列在磁盘上独立且连续地存储，ClickHouse 还能高效地做向量化查询执行，把大批值连续读入内存，获得高分析吞吐。

![文本索引](https://clickhouse.com/uploads/text_indices_e6cfb586de.png)

*查询时，文本索引采用分层查找流程来高效解析匹配行而无需扫描整个数据集，它使用稀疏索引、字典块和 posting 列表。更多细节见[我们专门的这篇文章](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage)。*

[Bloom filter 索引](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types)也可以用于此目的，对很多负载可能已经够用。实践中最佳选择取决于标签分布、查询模式和所施加过滤条件的选择性。

* **分析型聚合** —— 在这个模型里，指标表示为数值列，比如 `response_time`。聚合并发变得直接且高效。如果我们要计算 `avg(response_time)` 这类结果，ClickHouse 只需读取匹配查询过滤条件的那些行的 `response_time` 列。借助稀疏索引和二级过滤，引擎能定位到满足过滤条件的具体 granule 范围，并且只从磁盘读取这些范围。这些范围可以在集群所有 CPU 核心和服务器上并行处理。这给了我们存储层面有效的谓词下推。

    因此，聚合性能不像面向序列的模型那样直接与基数挂钩，而更接近**匹配查询过滤条件的行数**。对匹配的行，只需读取相关的指标列。对高基数列的过滤往往是有利的，因为它们倾向于减少需要扫描的行数。相比之下，没有过滤条件、或只在低基数列上过滤的查询通常需要读取更多数据，这就要靠并行读取来保证性能。

{{< figure src="/images/posts/clickhouse/blog-0371-clickhouse-vs-promethous-high-cardinality-part-2-cardinality-in-clickhouse/01-flow.svg" caption="宽事件的写入与读取路径：标签以 Map 存储、后台 merge 时分桶，物化列进入排序键供稀疏索引剪枝，基数成本最终只落在读时的 GROUP BY 上。" >}}

### 示例

考虑前面那个 `metrics` 表。在我们这个例子中，它存储了应用 50 亿条响应时间和响应大小。这些数据里有些列天然高基数，在任何像 Prometheus 这样的传统时序数据库里你都会避免把它们当标签用。

```sql
SELECT count()
FROM events

┌────count()─┐
│ 5339783200 │ -- 5.34 billion
└────────────┘

1 row in set. Elapsed: 0.004 sec.

```

下面展示各列的基数，以及如果我们用时间序列模型来表示它时的总基数。

```sh
SELECT
    uniq(host),
    uniq(application),
    uniq(labels['request_path']),
    uniq(labels['remote_addr']),
    uniq(labels['remote_user']),
    uniq(labels['request_type']),
    uniq(labels['request_protocol']),
    uniq(status),
    uniq(labels['domain_referer']),
    uniq(labels['browser']),
    uniq(labels['device'])
FROM events
FORMAT Vertical

Row 1:
──────
uniq(host):               100
uniq(application):        1000
uniq(arrayEl⋯est_path')): 881432
uniq(arrayEl⋯ote_addr')): 258115
uniq(arrayEl⋯ote_user')): 995890
uniq(arrayEl⋯est_type')): 5
uniq(arrayEl⋯protocol')): 7
uniq(status):             15
uniq(arrayEl⋯_referer')): 369
uniq(arrayEl⋯'browser')): 9
uniq(arrayEl⋯ 'device')): 11



SELECT uniq(host, application, labels['request_path'], labels['remote_addr'], labels['remote_user'], labels['request_type'], labels['request_protocol'], status, labels['domain_referer'], labels['browser'], labels['device']) AS total_time_series
FROM events

┌─total_time_series─┐
│        5239274309 │ -- 5.24 billion
└───────────────────┘

```

显然，这里的时间序列数量非常可观，几乎和 52 亿这个行数一样。

> **行不等于时间序列**。你可以为已有序列追加更多数据点，从而增加行数而不增加不同序列的数量。在多数数据集里，总行数会远超时间序列数。在这个例子里，每行甚至存了两个指标——响应时间和大小——所以行、样本、序列之间的关系很少是一对一的。

现在看下面这条查询，它在 32 核机器上以毫秒级完成。它对上面的表计算响应时间的平均值，按 1 分钟间隔分组，按 status 分桶，并限定到某一天：

```sql
SELECT
    toStartOfMinute(time) AS minute,
    labels['status'] as status,
    avg(response_time)
FROM metrics
WHERE (time >= '2025-02-23 08:00:00') AND (time <= '2025-02-23 12:00:00')
GROUP BY
    minute,
    status
ORDER BY minute ASC

┌──────────────minute─┬─status─┬─avg(response_time)─┐
│ 2025-02-23 08:00:00 │ 403    │  5065.290909090909 │
│ 2025-02-23 08:00:00 │ 500    │  5327.543933054393 │
│ 2025-02-23 08:00:00 │ 302    │  5119.796687088722 │
..

3084 rows in set. Elapsed: 0.122 sec. Processed 49.21 million rows, 340.04 MB (404.24 million rows/s., 2.79 GB/s.)
Peak memory usage: 726.64 MiB.

```

这个例子在 Prometheus 里就很难执行——你得访问很多条互相独立的序列才能算出这个结果。

> 注意这条查询对事件式数据计算的是简单平均值，分组到固定的一分钟桶里。它在语义上并不等同于前面那个 `avg_over_time(...[5m])` 的例子。图上看起来可能相似，但底层计算模型不同——见下文「什么时候 Prometheus 仍然合适」。

> 💡 **译注**：这个差别值得说透，因为它决定了迁移时结果会不会对不上。`avg_over_time(...[5m])` 是**按采样点等权平均**：Prometheus 在 5 分钟窗口里按固定 step 取样，每个 step 一个值，窗口边缘还会做外推（extrapolation）。而这里的事件式平均是**按事件数加权**：每个请求贡献一次，流量大的分钟自然权重大。所以当请求速率在窗口内剧烈变化时，两者算出来的数字会明显不同——图上曲线相似只是巧合。想验证一致性，必须用相同语义的聚合方式重写查询，而不是直接对换函数名。

收窄到更少的「序列」会减少需要读取的数据量。例如：

```sql
SELECT
    toStartOfMinute(time) AS minute,
    avg(response_time)
FROM events
WHERE application = '603' AND host = '3' AND status = '200' GROUP BY minute
ORDER BY minute ASC

┌──────────────minute─┬─avg(response_time)─┐
│ 2025-01-24 00:00:00 │ 3680.4615384615386 │
│ 2025-01-24 00:01:00 │  5515.153846153846 │
..

5 rows in set. Elapsed: 0.078 sec. Processed 53.40 million rows, 479.93 MB (681.97 million rows/s., 6.13 GB/s.)
Peak memory usage: 613.54 MiB.

```

后一个例子里，得益于倒排索引，我们读的数据明显少得多，这也体现在查询执行时间上。如果要收窄到某一条特定序列，你只需给所有列都加上过滤条件。

指标也可以留在 `labels` map 里，在查询时动态访问——当它们不够常用、不值得物化时。虽然我们通常推荐把 `response_time` 这类常被聚合的指标物化，但可观测性负载里往往有大量查询频率较低的测量值。在这些情况下，直接从 map 访问指标完全合理。

例如，假设事件里还有一个 `size` 属性表示响应载荷大小。我们可能只是偶尔想算一下某段时间的总流量。这时不必再物化一个专用列，可以直接从 map 取值并转换：

```sql
SELECT
    toStartOfMinute(time) AS minute,
    sum(toDecimal32(labels['size'], 1)) AS total_traffic
FROM events
WHERE application = '603'
GROUP BY minute
ORDER BY minute ASC

┌──────────────minute─┬─total_traffic─┐
│ 2025-01-24 00:00:00 │         89167 │
│ 2025-01-24 00:01:00 │        352724 │
│ 2025-01-24 00:02:00 │        284684 │
…

4 rows in set. Elapsed: 1.138 sec. Processed 53.31 million rows, 13.60 GB (46.84 million rows/s., 11.95 GB/s.)

```

这种灵活性是宽事件模型的优势之一。频繁查询的维度和指标可以物化成优化过的列，而不太常见的属性仍可动态访问，无需僵化的事前 schema 定义。

## 高基数在 ClickHouse 里仍然有代价的地方

**ClickHouse 并没有让基数变成免费。**

**部分成本转移到了读取时，尤其是大型 GROUP BY 操作。**

假设我们想按 `request_path` 分组。此时我们**在读取时按一个高基数列分组，并且要访问 map**。

```sql
SELECT
    toStartOfMinute(time) AS minute,
    labels['request_path'] as request_path,
    avg(response_time)
FROM events
WHERE toDate(time) = '2025-01-24'
GROUP BY
    minute,
    request_path
ORDER BY minute ASC

-- we'll omit the results :)

0 rows in set. Elapsed: 9.433 sec. Processed 153.23 million rows, 63.85 GB (16.24 million rows/s., 6.77 GB/s.)
Peak memory usage: 22.82 GiB.

```

代价同时体现在内存使用和耗时上。

按极高基数列做高性能分组确实会带来内存开销，因为聚合状态必须在内存里构建。不过，ClickHouse 支持[在超过阈值时溢写到磁盘](https://clickhouse.com/docs/sql-reference/statements/select/group-by#group-by-in-external-memory)，这让这类负载变得可控而不是灾难性的。配合限制内存消耗换取性能的控制手段，它们甚至能在高基数下表现得相当不错：

```sql
SELECT
    toStartOfMinute(time) AS minute,
    labels['request_path'] as request_path,
    avg(response_time)
FROM events
WHERE toDate(time) = '2025-01-24'
GROUP BY
    minute,
    request_path
ORDER BY minute ASC
-- Start external aggregation around 10 GB
SETTINGS max_bytes_before_external_group_by = 10000000000

0 rows in set. Elapsed: 13.930 sec. Processed 153.23 million rows, 63.85 GB (11.00 million rows/s., 4.58 GB/s.)
Peak memory usage: 9.57 GiB.

```

但更实际的问题是：在一个可观测性看板上，你要怎么把将近一百万条不同的线画出来？

如果你的负载确实需要渲染上百万条独立序列，ClickHouse 可能不是理想的工具。但如果你需要在这些序列之上计算聚合，比如总量或平均值，ClickHouse 就非常合适。

## 什么时候 ClickHouse 合适

ClickHouse 特别适合**事件式可观测性数据**，比如附带指标富化的日志和链路追踪——这类数据里高基数是自然的而非意外的。它也擅长长期趋势分析、SLI、KPI，以及需要在较长时间跨度上分析的更广泛的业务指标。只要指标是从事件派生出来的，并且需要灵活的时间与维度聚合，列式模型就能发挥 ClickHouse 的长处。

重要的是，ClickHouse 在结构上不受短命的临时维度影响，比如 `container_id`、`pod_id` 或现代环境里常见的其它动态生成的标识符。它们仅仅是列值而已。

这一点的实际后果很重要。你可以把**完整保真的指标数据存在 ClickHouse 里，而不必纯粹为了控制基数去做激进采样、预聚合或剥掉标签**。你不必为了避免爆炸而设计 schema，而可以自然地建模数据，让查询模式决定读什么。

## 什么时候 Prometheus 仍然合适

Prometheus 在很多场景下绝对仍然合适，尤其因为它有广泛的生态支持、成熟的运维工具，以及与告警能力的深度集成。

它围绕「指标优先」的模型构建，样本被抓取进各自独立的时间序列；它支持多种指标类型：counter、gauge、histogram 和 summary。每种类型都编码了数据应如何被解释的假设。Counter 处理速率和重置。Histogram 和 summary 支持延迟与分布分析。这些语义深植于 PromQL 及其周边生态。

在 ClickHouse 的事件式模型里，指标通常作为事件上的数值列存储，在查询时聚合。实践中，这些值往往表现得比严格的 Prometheus 式 counter 更像 gauge。和 Prometheus 一样，ClickHouse 底层存的也是数字（histogram 除外），语义来自查询逻辑而不是存储层本身。

反过来，Prometheus 假设序列被规律采样，并为 counter、rate、histogram 和 range vector 提供一等语义。而 ClickHouse 是在带时间戳的事件上运算，因此它更适合对高基数可观测性数据做灵活的事件式聚合，而不是严格的时序语义。

对于高度定向的单序列查询和绘图，Prometheus 往往表现极好。它的倒排索引能快速解析标签交集，读取单条压缩序列也高效。当排序键与过滤条件对齐时，ClickHouse 也能达到相近性能，但在某些情况下可能扫描更多数据。差异通常并不戏剧化，但这确实是 Prometheus 非常强的一个场景。

当基数可控可预测时，Prometheus 也工作得很好。对数量适中的长期序列、实时告警和传统监控流程，它非常有效。它与 LGTM 这类技术栈无缝集成，在这些栈里 Prometheus 及其分布式对应物（如 Mimir）是一等公民。虽然分布式系统解决了可扩展性的顾虑，但它们保留了底层面向序列的模型，意味着基数仍需刻意管理。

### 用 ClickHouse 存 Prometheus 指标

ClickHouse 的开源可观测性栈 ClickStack 支持 Prometheus 风格的指标（OpenTelemetry metrics），但它不应被视为 Prometheus 或长期存在的兼容 Prometheus 系统的即插即用替代品。底层存储和查询模型根本不同，ClickStack 更倾向于面向事件的方式，而不是严格的时间序列模型。

因此，目前在 ClickStack 里查询 Prometheus 风格指标是通过更高层的查询构造器和抽象暴露的，能力比原生 PromQL 更有限。这在很大程度上是因为完整复现 Prometheus 语义很复杂，尤其是 counter、histogram、range vector 以及更广泛的 PromQL 执行模型。

如果你需要成熟、久经战阵、深度集成到看板、告警和运维流程里的 PromQL 支持，Prometheus 仍然是显而易见的选择。话虽如此，ClickHouse 里的 PromQL 支持在持续演进，[最近有一些令人鼓舞的进展](https://github.com/ClickHouse/ClickHouse/issues/57545#issuecomment-4246791048)。手动把复杂的 PromQL 查询翻译成 SQL 也可能并不轻松，尤其是 histogram 和 range-vector 函数——但在 LLM 的帮助下是可以做到的。

对于中等基数的指标、以 PromQL 为中心的告警，以及定向的序列查询，Prometheus 仍然是更合适的选择。

## 结论

高基数在 ClickHouse 里不是「免费的」，但与传统的时序系统相比，代价出现的位置非常不同。通过从面向序列的模型转向存在列式表里的宽事件，ClickHouse 避开了让基数在 Prometheus 这类系统里如此棘手的那三件事：每序列的写放大、内存开销和运维脆弱性。相反，取舍主要转移到查询时的聚合和数据建模决策上——而这正是 ClickHouse 的列式执行模型、压缩、剪枝和并行化特别强的地方。

## 总结

- **代价换了位置，不是消失了**：Prometheus 在摄入时为新序列付写放大与常驻内存，ClickHouse 把账挂在读时聚合上。所以「ClickHouse 不怕高基数」只在「你要的是聚合结果而不是逐条曲线」时成立。
- **行 vs 序列是核心差异**：新的标签组合在 ClickHouse 里只是多一行，不产生新的结构对象；这也是它能承受 `container_id`、`pod_id` 这类短命维度而不需要削标签的原因。
- **物化列是主要的调优杠杆**：把常用维度物化进 `ORDER BY`，既能剪枝又能提升压缩；后加物化列不需要重写历史数据，这让 schema 可以随查询模式演进。
- **Map 的两个历史短板都已被修补**：分桶序列化解决单键读取要扫全 map 的问题（2–49 倍），`mapKeys`/`mapValues` 上的倒排索引解决未物化标签无法剪枝的问题。
- **高基数 GROUP BY 是真成本**：53 亿行按 `request_path` 分组要 9.4 秒、22.8 GiB 峰值内存，开外部聚合后降到 9.57 GiB 但耗时升到 13.9 秒。这类查询要提前设计，别指望它免费。
- **边界要认清**：需要 PromQL 语义、中低基数实时告警、单序列精确查询时，Prometheus（或 Mimir）依然更合适；ClickStack 的 Prometheus 指标支持目前仍在演进中。
