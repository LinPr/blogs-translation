# Loki 简明指南：如何让查询性能最大化

> 原文标题：The concise guide to Loki: How to get the most out of your query performance
> 原文链接：https://grafana.com/blog/the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance/
> 发布日期：2023-12-29

---


## 核心要点

- 不过给你一个参考：我们的 querier 跑在 2 核 CPU 和 3 GB 内存上
- 更具体地说，我们运行在 Kubernetes 里，request 是 2 CPU 与 3 GB 内存，limit 是 5 核与 12 GB 内存
- 这类查询在每个子查询上的吞吐应该在 100 MB/s - 400 MB/s 范围内
- 100 MB/s 2048 parallel queries =~ 200 GB/s
- 400 MB/s 2048 parallel queries =~ 800 GB/s

## 导读

感谢你参加「Grafana Loki 简明指南」的第三部分。这个系列会深入探讨使用这套日志聚合系统时[各方面](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)的[最佳实践](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)。今天这篇是我送给所有运行 Loki、并希望从集群中榨出最多查询性能的同学的节日礼物。（全文分 5 个小节展开。）

---

在 [Loki 项目](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 上，我最喜欢的部分不是构建它 —— 而是运行它。我似乎天生就有发现问题的本事，也可能是问题喜欢找上我；不管怎样，我很享受调查和排查问题的过程。今天这篇文章，是我试图把运行 Loki 过程中在查询性能这个主题上学到的一切尽量提炼出来。结果会相当密集，但希望无论你的安装规模多大，都能在里面找到对你有用的东西。

## 基线最佳实践

在进入细节之前，有几条通用的最佳实践你应该遵循，它们能带来巨大差异。既然这是 Loki 的*简明*指南（嗯，相对简明），我就在这里各简单提一句：

- 你绝对应该读一读本系列的[第二部分](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)，它专门讲 labels。如果你在 labels 上做了不该做的事，现在就改掉。
- 升级！我们一直在让 Loki 更快，所以务必用最新版本！升级时永远先看[升级指南](https://grafana.com/docs/loki/latest/setup/upgrade/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)。
- 本系列第二部分也讲了自动 stream sharding。务必启用它，因为目前它默认没有开启。你可以[在这里看到怎么做](https://grafana.com/docs/loki/latest/operations/storage/tsdb/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)。Loki 在查询时的分片是在 stream 级别做的，和写入时类似。真正巨大的单个 stream 无法被拆分，这会限制查询性能。
- 在本文开头我用到了「集群」这个词。要想达到更高的查询性能，你确实需要以简单可扩展部署模式 [（SSD）](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#simple-scalable)或[微服务模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#microservices-mode)运行 Loki。如果你用的是 SSD 模式，[改成三目标模式](https://grafana.com/docs/loki/latest/setup/migrate/migrate-to-three-scalable-targets/?pg=blog&plcmt=body-txt)，这样添加 `read` 资源会容易得多，因为它们可以无状态。

> **\*注：**如果你以单一二进制形式运行 Loki（[单体模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#monolithic-mode)），你可以在一定程度上做并行化。不过，如果你是为了性能而增加实例，Loki 在 SSD 或微服务模式下表现会更好。\*

- 你应该确保自己用的是 TSDB index 类型。如果你没用，或者不确定，[看看这些切换到 TSDB index 的文档](https://grafana.com/docs/loki/latest/operations/storage/tsdb/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)。虽然本文讨论的许多概念和配置在其他 index 类型下也能生效并提升性能，但 TSDB index 类型有一些显著的额外分片能力，这使它在处理大查询和小查询时都更快。

> **\*注：**用新条目修改 schema 时，那个条目必须始终在未来。注意你当前时间与 UTC 的差异，因为切换永远发生在 UTC 00:00。\*

- 为获得最佳性能，[把](https://grafana.com/docs/loki/latest/configure/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#ingester) [`chunk_encoding`](https://grafana.com/docs/loki/latest/configure/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#ingester) [设为](https://grafana.com/docs/loki/latest/configure/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#ingester) [`snappy`](https://grafana.com/docs/loki/latest/configure/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#ingester)。与 GZIP（默认值）相比，Snappy 压缩得没那么小，但速度快得多。我们所有集群都用 Snappy 做压缩。Loki 还支持其他一些压缩算法，例如 Lz4 和 Zstd，它们产出比 Snappy 更小的输出文件、性能相近。不过我们只在基准测试中比较过它们，没有在大规模场景下验证。

> **\*注：**修改 `chunk_encoding` 任何时候都可以做，但它只向前生效；由先前设置创建的 chunk 会保持原有格式。\*

- 缓存，我认为它会在这个系列里单独成篇，但如果你等不及：你应该确保已经为 Loki 配置了 results cache 与 chunk cache。results cache 让 Loki 不必把同一份工作重复做多次，主要作用于 metric 查询。chunk cache 则能减少对存储的 I/O 操作并提升性能。
- 存储。……要想让 Loki 发挥最佳性能，你真的、真的应该使用主流云厂商的对象存储。我们一次又一次看到有人试图在自管理存储系统前面套一层 Amazon S3 兼容 API，结果只换来失望与挫败。Loki 是一个能在对象存储上完成海量工作的数据库 —— 我们最大的 Loki 集群会从 Google Cloud Storage 和 S3 拉取高达 1 Tbps 的带宽。我们常常发现，无论在小型还是大型规模下，自管理存储方案都达不到云托管对象存储的性能上限。如果这是你唯一的选择，那你可能得调低对顶级查询性能的预期。

## Loki 中的查询如何工作

既然我自称「动画专家」了（见[第二部分](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)），我想一段漂亮的动画在这里会有帮助。

Loki 执行查询的第一步，是把查询切分成更小的时间段：

接着每个时间段又通过分片过程再被切分：

分片在 Loki 中是一个动态过程：查询先按时间切分，然后每一份再被划分为 shard。shard 的数量取决于要处理的数据量，有些分段可能有很多 shard，而另一些可能只有几个。

一旦查询被切分并分片成子查询，它们会被放入队列，由一组 querier worker 处理所有子查询。

## 从哪儿开始：容量规划与配置

在开始排查性能问题之前，你需要对自己的基础设施有个大致了解，以及它如何影响你的查询。遗憾的是，CPU 与内存需求并不是完全可以预测的 —— 有很多类型的查询需求差异极大，取决于处理它们的机器。不过给你一个参考：我们的 querier 跑在 2 核 CPU 和 3 GB 内存上。更具体地说，我们运行在 Kubernetes 里，request 是 2 CPU 与 3 GB 内存，limit 是 5 核与 12 GB 内存。这对我们效果很好，因为这些资源在我们的环境中比较容易调度。

我们把 `max_concurrent` 设为 8，一般来说没问题。如果你对资源使用有更紧的要求，就降低 `max_concurrent`。如果你看到 querier 因 Out Of Memory 崩溃，也降低 `max_concurrent`（一定程度的 OOM 崩溃属于正常；Loki 在查询内部有重试机制，查询在重新调度后往往能正常成功）。

> **\*注：**一般来说，用 Loki 我们更偏好横向扩展而不是纵向扩展。我们宁愿跑更多 CPU/内存较小的小组件，而不是更少 CPU/内存较大的组件。你完全可以选择跑更少的 querier、每个给更高的 CPU/内存和更高的 max\_concurent，但这种做法有几个缺点。最大影响可能来自大查询：它们会在所有 querier 上执行，消耗大量内存和 CPU。这类查询会负面影响集群或集群的其他用户。另外 —— 说实话，这点我并不算专家 —— 我认为随着单个进程越来越大、运行的 goroutine 越来越多，Go 运行时的 goroutine 调度器可能会受到一些负面影响。\*

对于 `tsdb_max_query_parallelism`（以前叫 `max_query_parallelism`）和 `split_queries_by_interval`，我们按与摄入速率挂钩的分层来运行 Loki。租户摄入的数据越多，查询时获得的并行度越高。这对小租户和大租户其实都更好，因为过度并行是有代价的：如果你对少量数据过度并行化，你会发现 Loki 花在并行化和执行查询的机制上的时间，比真正处理数据还多。

> **\*注：**几年前我决定把单一二进制也配置成与 SSD、微服务完全一样的查询并行方式，就像那些更大的部署模式那样。回头来看，我认为这损害了单一二进制的性能，特别是因为这些默认值过于激进（例如 `max_concurrent` 默认为 10）。如果你运行单一二进制，你其实可以试着把 `max_concurrent` 降到更符合你核数的值（核数的 2 倍或更少），把 `tsdb_max_query_parallelism` 降到 32 这样更小的值（默认是 128），并把 `split_queries_by_interval` 提高到 6h 或 12h（默认是 1h）。抱歉我没什么时间在这里做测试，但我很想知道是否有人通过降低并行度让单一二进制的体验变得更好。\*

我们对这些值的用户分层，从小租户到大租户的区间是：

- `tsdb_max_query_parallelism` 128 → 2048
- `split_queries_by_interval` 1h → 15m

## 对查询性能的预期

不同类型的查询有不同的性能特征。不出意料，查询越复杂，执行越慢。Loki 执行最快的查询是[过滤查询](https://grafana.com/docs/loki/latest/query/log_queries/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#line-filter-expression)，例如：


```
{namespace=”loki-ops”,container=”querier”} |= “metrics.go” |= “org_id=233432”
```

以及简单的 metric 查询：


```
sum(count_over_time({namespace=”loki-ops”,container=”querier”} |= “metrics.go” |= “org_id=233432”[$__auto]))
sum(rate({namespace=”loki-ops”,container=”querier”} |= “metrics.go” |= “org_id=233432”[$__auto]))
```

> **\*注：**正则表达式确实会大幅推高查询的 CPU 消耗。几乎没有别的东西能像复杂正则那样吃 CPU —— 无论是在 `|~` 正则过滤匹配器里，还是在 parser 之后的 `=~` 正则匹配器里。有很多场景正则确实是必要的，但只要能避免就应该避免，并且永远优先使用 [pattern](https://grafana.com/docs/loki/latest/query/log_queries/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text#pattern) parser 而不是 `regexp` parser。\*

这类查询在每个子查询上的吞吐应该在 100 MB/s - 400 MB/s 范围内。我提到高端情况下我们用 `tsdb_max_query_parallelism` 值 2,048，那我们做个简单的口算：

100 MB/s *2048 parallel queries* =~ 200 GB/s

400 MB/s 2048 parallel queries =~ 800 GB/s

这个口算练习里还有一点值得注意：要执行单个查询，我们最少需要 256 个 querier（2048（tsdb\_max\_query\_parallelism）/ 8（max\_concurrent））。而这仅仅是完全并行地执行单个查询。现实中，往往有多个用户同时执行查询。在有数百活跃用户的大集群里，我们可能会自动扩展到 1,000 个以上 querier，以确保每个人都有足够容量。

随着你给查询增加复杂度，它会执行得更慢，但还有其他因素影响查询性能，例如：

- 查询匹配到的 stream 数量
- 你的 chunk 大小
- 查询是否可分片
- 你的对象存储速度

这里有相当多的潜在瓶颈，所以接下来我们会深入讲讲如何帮助缩小排查范围，找出可能是哪一项导致了慢。

## 如何排查性能问题

即使有了上面讨论的所有最佳实践，你还是没得到想要的性能？我们排查 Loki 查询性能时用得最多的工具是……另一个 Loki。

在任何一个规模还算合理的部署中，你都应该确保 Loki 的日志被采集到另一个 Loki 实例里（你甚至可以用一个[免费的 Grafana Cloud 账号](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)来做这件事）。当然，你也可以让 Loki 摄入自己的日志，但除非你用的是很小的实例，我不推荐这么做，因为那样你就无法排查 Loki 自身的故障了。

Loki 执行的每个查询和子查询都会输出一行我们称为「metrics.go」的日志。这一行包含来自该次查询的大量统计数据。每个子查询都会在 querier 中输出这一行（SSD 模式下是在 `component=”querier”` 的 read pod 中），而每个查询都会由 query-frontend（SSD 模式下是 component=”frontend” 的 read pod）输出一行汇总的「metrics.go」。

### query-frontend 的「metrics.go」


```
{container=”query-frontend”} |= “metrics.go”
{container=”read”} |= “component=frontend” |= “metrics.go”
```

你可以用 query-frontend 的 metrics.go 行来了解一个查询的整体性能。以下是最有用的一些统计项：

- **total\_bytes**：查询总共处理了多少字节
- **duration**：查询执行耗时
- **throughput**：total\_bytes/duration
- **total\_lines**：查询总共处理了多少行
- **length**：查询覆盖的时间范围
- **post\_filter\_lines**：有多少行匹配了查询中的过滤条件
- **cache\_chunk\_req**：为该查询拉取的 chunk 总数（每个 chunk 都会向缓存询问，所以这等价于请求的 chunk 总数）
- **splits**：查询按时间和 `split_queries_by_interval` 被切成了多少片
- **shards**：查询被切成了多少个 shard

找出那些耗时比你期望更长的查询，看看它们查询了多少数据、请求了多少 chunk、以及查询有多少并行度（也就是有多少 splits 和 shards）。我通常从类似下面这样的查询开始，它会返回所有执行超过 20 秒、吞吐低于 50 GB/s 的查询：


```
{container=”query-frontend”} |= “metrics.go” | logfmt | duration > 20s and throughput < 50GB
```

这会把结果缩小到只包含执行超过 20 秒、且处理速度低于 50 GB/s 的查询。从这里我常常取出查询的 traceID，再去 querier 中搜索那条「metrics.go」行，看看所有子查询是如何被处理的（下面马上给出示例查询）。

从 frontend 日志里有一件事你可以很快看出：如果 shard 计数为 0 或 1，说明该查询没有被分片。这是因为 Loki 里并非所有查询类型都可分片（例如 `quantile_over_time` 就不可分片）。分片的本质是把查询中的 stream 拆开、在不同 querier 上并行执行，而有些操作没法这样得出准确结果，因为它们需要在同一时刻、同一位置拿到所有日志才能计算分位数这样的东西。

我们正在积极改进这一点。例如，我们目前正在添加使用概率数据结构的能力，用在那些你不需要 100% 准确、但需要结果足够接近*且*足够快的场景。

关于这一行里与 query-frontend 相关的统计还有几点补充：**queue\_time**、**chunk\_refs\_fetch\_time**、**store\_chunks\_download\_time**，实际上所有以 \*\*\_time\*\* 结尾的统计项在 frontend 日志里都可能让人困惑。这些统计显示的是所有子查询的累计值，而由于 Loki 大量并行地做这些工作，即使整个查询耗时只有几秒，这里的值也可能显示为几分钟甚至几小时。

我最好的（也是最糟的）类比是这个：想象一场大型演唱会上有 1,000 个移动厕所并排放着，每个前面都排着队。如果每个人用 30 秒，那么 1,000 人完成一轮的总时间是 30 秒（这就是查询 duration）。但如果你把每个人经历的时间加起来，总时长会是 1000\*30=8.3 小时（这就是 query-frontend 报告的 queue\_time）。

splits 与 shards 是各自独立计数的；每一个按时间的切分都会计入 splits，每一个 shard 都会计入 shards。因此，要准确知道一个查询处理了多少个子查询需要一点推理：因为分片发生在切分之后，如果 shard 计数大于 1，那就是执行的子查询数量；如果 shards 等于 0 或 1，说明该查询没有分片，子查询数量就是「splits」的数量。

### querier 的「metrics.go」


```
{container=”querier”} |= “metrics.go”
{container=”read”} |= “component=querier” |= “metrics.go”
```

querier 输出的「metrics.go」行包含与 frontend 相同的信息，但在理解和排查查询性能方面往往更有帮助。这主要是因为，它能告诉你 querier 在执行子查询时把时间花在了哪里。

这可以帮助你理解查询执行期间到底是什么占满了时间，而这些时间大体能落到四个桶里：

- 在队列中等待被处理：`queue_time`
- 从 index 获取 chunk 信息：`chunk_refs_fetch_time`
- 从 cache/存储 获取 chunk：`store_chunks_download_time`
- 执行查询

下面这个查询可以拆解这些统计，让你更容易看出 Loki 在子查询执行上的时间分布


```
{container=”querier”}
    |= "metrics.go"
#    |= "traceID=e3574441507879932799daf0f160102a" # search for all the subqueries from a specific query
    | logfmt
#    | duration > 5s   # optionally you can filter queries here
    | query_type="metric" or query_type="filter" or query_type="limited"
    # Note: You can't use a newly created label in the same label_format as it was created, so we use a few steps to create our labels
    | label_format
        duration_s=`{{.duration | duration}}`,
        queue_time_s=`{{.queue_time | duration}}`,
        chunk_refs_s=`{{.chunk_refs_fetch_time | duration}}`,
        chunk_total_s=`{{.store_chunks_download_time | duration}}`
    | label_format total_time_s=`{{addf .queue_time_s .duration_s}}` # Queue time is in addition to query execution time
    | label_format
        queue_pct=`{{mulf (divf .queue_time_s .total_time_s) 100 }}`,
        index_pct=`{{mulf (divf (.chunk_refs_fetch_time | duration) .total_time_s) 100 }}`,
        chunks_pct=`{{mulf (divf .chunk_total_s .total_time_s) 100}}`,
        execution_pct=`{{mulf (divf (subf .duration_s .chunk_refs_s .chunk_total_s) .total_time_s) 100}}`
    | line_format `| total_time {{printf "%3.0f" (.total_time_s | float64)}}s | queued {{printf "%3.0f" (.queue_pct | float64)}}% | execution {{printf "%3.0f" (.execution_pct | float64)}}% | index {{printf "%3.0f" (.index_pct | float64)}}% | store {{printf "%3.0f" (.chunks_pct | float64)}}% |`
```

一般来说，你希望看到尽可能多的时间花在 **execution** 上。如果情况确实如此，而查询性能还是达不到你的期望，这可能出于几个原因：

- **你的查询做了大量 CPU 密集的操作，比如正则表达式处理。**也许你撞到了 CPU 限制？看看能否修改查询来减少或去除正则，或者给 querier 更多 CPU。
- **你的查询有大量很小的日志行。**通常 Loki 的瓶颈在于搬动数据，而不是逐行迭代日志，但当小行数量极其庞大时确实会出现这种情况 —— 执行速度受限于 Loki 迭代这些行本身的速度。有意思的是，这就有点像 CPU 主频瓶颈。要更快就需要更快的 CPU，或者尝试更高并行度。

如果你的时间花在 **queued** 上，说明你运行的 querier 不够。如果你没法跑更多 querier，那这里大概也做不了什么 —— 不过你可以降低并行度设置，因为如果没有足够的硬件来执行，高并行度也帮不了你。

如果你的时间花在 **index** 上，你很可能需要更多 index-gateway（或 SSD 模式下的 backend pod）。或者确保它们有足够的 CPU，因为对于匹配大量 stream 的查询，它们可能消耗相当多的 CPU。

如果你的时间花在**存储**上，那么即使是云对象存储，也可能成为查询的长杆（long tent pole）。你可以用 `total_bytes` 除以 `cache_chunk_req` 来检查平均 chunk 大小。这代表每个 chunk 的平均未压缩字节数。既然是平均值，它就不是发现 chunk 大小问题的完备方法，但如果平均值只有几百字节或几千字节，而不是几兆字节（那才是最好的），这就能提示你存在明显问题。如果你的 chunk 太小，回头看看你的 labels，检查是否把数据过度切分了，本系列的[第二部分](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance&plcmt=in-text)有大量关于 labels 的信息。

## 总结

我认为对大多数人来说，查询性能差通常源自几个常见问题：

- `max_concurrent` 与并行度设置（`tsdb_max_query_parallelism` 和 `split_queries_by_interval`）不正确。
- 运行的 querier 数量不足以充分利用已配置的并行度。
- 过度使用 labels，导致 chunk 过多且过小。
- 对象存储提供 chunk 的速度赶不上 Loki 查询它们的速度。

希望这份指南有助于揭开 Loki 执行查询方式的神秘面纱，并帮助大多数人调出更好的查询性能。下周回来继续看「Loki 简明指南」的下一篇！

下图把一次查询在集群中的流转与各类「metrics.go」日志出现的位置画在一起：

```
  客户端 (Grafana / logcli)
        │ LogQL
        ▼
  ┌──────────────────────────────────────────────┐
  │ query-frontend                               │
  │   1. 按时间切分 → splits                     │
  │   2. 再按 stream 分片 → shards（动态）       │
  │   3. 子查询入队                              │
  │   ▸ 输出：汇总 metrics.go（每查询一行）      │
  └───────┬──────────────────────────────────────┘
          │ 子查询（可并行）
          ▼
  ┌──────────────────────────────────────────────┐
  │ querier 池  (max_concurrent = 8)              │
  │   ├─ queue_time        排队等待               │
  │   ├─ chunk_refs_fetch  查 index               │
  │   ├─ store_chunks      取 chunk（cache/对象存储）│
  │   └─ execution         真正执行               │
  │   ▸ 输出：每个子查询一行 metrics.go           │
  └───────┬───────────────┬──────────────────────┘
          │               │
          ▼               ▼
  ┌───────────────┐  ┌──────────────────┐
  │ index-gateway │  │ 对象存储 (S3/GCS) │
  └───────────────┘  └──────────────────┘
```

排查的顺序通常是「先看 frontend 的汇总行定位慢查询，再用 traceID 去 querier 里看时间被哪个桶吃掉了」。

> 💡 **译注**：文中提到的 log stream 是 Loki 的基本索引单元 —— 一组共享完全相同 label 集合的日志，写入时被切分成 chunk 存进对象存储。正因为索引只建立在 label 上，Loki 的查询性能几乎完全取决于「label 选得准不准」与「chunk 够不够大能不能批量读」，而不是像 Elasticsearch 那样依赖倒排索引扫描。这也解释了文中为什么反复强调 labels 和 chunk 大小 —— 它们是 Loki 性能的两根支柱。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*
