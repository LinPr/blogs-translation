# 深入 vmselect：VictoriaMetrics 的查询处理引擎

> 原文标题：Inside vmselect: The Query Processing Engine of VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/vmselect-how-it-works/
> 发布日期：2025-03-07

---


## 核心要点

- Step（步长）：如果没提供 step 参数，vmselect 默认使用 5 分钟。通常 Grafana 或 vmui 这类查询编辑器会替你处理
- 超时：默认请求有 30 秒完成时间（-search.maxQueryDuration）。你可以用 timeout 查询参数覆盖它
- 允许内存为 60 \ 60% = 36 GiB
- 所有运行中查询合计最多使用允许内存的 25%，即 36 \ 25% = 9 GiB
- 所以，如果你的机器超过 4 核，vmselect 最多允许 8 个并发请求

## 导读

本文是我们 VictoriaMetrics 系列的一部分，该系列拆解系统各个组件如何工作：（全文分 5 个小节展开。）

---

1. [VictoriaMetrics 的 Agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：保留、合并、去重……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当指标遇上 **vminsert**：一个数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [vmstorage 的 IndexDB 如何工作？](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. 深入 vmselect：VictoriaMetrics 的查询处理引擎

## 接收请求

vmselect 会同时处理来自不同 API 的多个请求。但这里有个上限——CPU 核数的两倍，封顶 16（除非你用 `-search.maxConcurrentRequests` 另行配置）。

设这个 8 核上限的原因是：跑太多并发请求并不划算，因为每个请求在执行查询时通常会吃满所有 CPU 核。所以，如果你的机器超过 4 核，vmselect 最多允许 8 个并发请求。

当请求超过上限时，它们会在队列中最多等待 10 秒（`-search.maxQueueDuration`）。如果过了这个时间还在等，就会被丢弃。

指标：vmselect 是否过载了？

- 正在被处理的请求数：`vm_concurrent_select_current`
- 允许的固定并发数：`vm_concurrent_select_capacity`
- vmselect 触达请求上限的次数：`vm_concurrent_select_limit_reached_total`
- 在队列中超时的请求数：`vm_concurrent_select_limit_timeout_total`

vmselect 通过以下 HTTP 路径处理范围查询请求：

- 集群模式：`select/{tenantID}/prometheus/api/v1/query_range`
- 单机模式：`/api/v1/query_range`

有几个请求设置值得注意：

- **超时**：默认请求有 30 秒完成时间（`-search.maxQueryDuration`）。你可以用 `timeout` 查询参数覆盖它。
- **缓存**：查询结果可能被缓存在内存中。要绕过缓存，可用 `nocache` 参数为单个请求禁用缓存，或用 `-search.disableCache` 标志彻底禁用缓存。
- **Lookback delta（回看窗口）**：由 `-search.maxLookback` 控制，也可用 `max_lookback` 参数按请求设置。两者都没设时，vmselect 会根据数据自动决定取值。
- **Step（步长）**：如果没提供 `step` 参数，vmselect 默认使用 5 分钟。通常 Grafana 或 [vmui](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/app/vmui) 这类查询编辑器会替你处理。

不清楚 *lookback delta* 或 *step* 是什么意思？请参阅[即时查询与范围查询详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)。

## 解析查询

vmselect 把你的查询当作原始字符串接收，比如 `rate(http_requests_total{method="GET"}[10m])`。在做任何事之前，它必须先把它拆解成可供分析的结构化数据：

理解查询结构：函数、过滤器与窗口

为避免反复解析同一条查询的开销，vmselect 会把结构化查询结果缓存在内存中。

解析缓存工作得好吗？

- 命中缓存的请求数：`vm_cache_requests_total{type="promql/parse"}`
- 缓存未命中数：`vm_cache_misses_total{type="promql/parse"}`
- 当前缓存中的条目数：`vm_cache_entries{type="promql/parse"}`

如果某条查询很可能无效，vmselect 会自动调整它使之有效——无需手动改参数。例如 `avg_over_time(temperature)` 无法工作，因为 `avg_over_time` 需要范围向量。vmselect 不会直接拒绝它，而是把它重写成 `avg_over_time(temperature[1i])`。这里的 `1i` 等于 API 请求中提供的 step 参数。

这种隐式转换让查询更易写，但也可能掩盖错误。如果你偏好严格校验，设置 `-search.disableImplicitConversion` 标志，强制 vmselect 拒绝无效查询。如果你喜欢这份便利但仍想有可见性，启用 `-search.logImplicitConversion`，在发生调整时得到告警。

到这里，vmselect 对查询有了基本理解，接着从 vmstorage 拉取数据。

## 拉取数据

vmselect 首先弄清查询里有哪些类型的表达式。它可能是一个 rollup 函数如 `sum_over_time` 或 `rate`，一个变换函数如 `abs` 或 `sqrt`，或一个二元运算如 `+`、`-`、`*`、`/`。每种类型的处理方式都不同。这里不必展开所有细节——后面有单独的文章讲这个。

有些函数需要历史数据才能工作，比如 `increase` 和 `rate`。vmselect 会自动拉取更早的数据，甚至早于你查询的起始时间。例如，如果你查询从 10:00 开始的数据，它可能从 09:00 拉到 10:00。但到底需要多少历史数据？

确切数量取决于你的查询与设置：

```
period = max(step, window) + silence_interval
```

所以查询实际的 `start` 会被这个 period 前移：

```
start = requested_start - period
```

举个例子：

- silence interval 为 5 分钟（`-search.minStalenessInterval`）
- 你在 10:00 查询 `rate(http_requests_total[10m])`，所以窗口是从查询中得出的 10 分钟（`[10m]`）。
- 假设 `step` 相比窗口非常小。

实际起点是：

```
period = max(step, window) + silence_interval
       = max(step, 10m) + 5m
       = 15m

start = requested_start - period
      = 10:00 - 15m
      = 09:45
```

所以 vmselect 实际会从 09:45 开始拉数据，而不是你原先查询的 10:00。如果你的指标采集间隔不寻常——比如每 15 分钟一次而非常见的 scrape 频率——你可能需要调大 silence interval 的值，确保 vmselect 收集到足够数据。

*在本文最后一节你会看到，最新的数据点（最多 30 秒内）不会包含在结果中。*

时间范围确定后，vmselect 构造带 tag 过滤器的搜索查询，并发送给所有 vmstorage 节点：

vmselect 提取过滤器并确定时间范围

每个 vmstorage 节点以 block 的形式流式返回匹配数据。这些 block 先被存到每个 vmstorage 节点各自的内存缓冲区中：

vmselect 把到来的数据存进按节点划分的缓冲区

缓冲区大小取决于你的系统，范围从 64 KB 到 4 MB。它的计算方式是：

```
bufferSize = clamp(system memory / 1024, 64 KB, 4 MB)
```

所以，如果你的系统有 16 GB 内存，缓冲区大小本应是 16 MB，但会被截到 4 MB。

*注意，这些缓冲区不在查询之间共享。相反，每个查询都会拥有自己的一套内存缓冲区。*

要查看为这些缓冲区分配了多少内存，使用 `vm_tmp_blocks_max_inmemory_file_size_bytes`。它表示临时文件在溢写到磁盘之前能达到的最大尺寸。缓冲区使用后的实际大小记录在 `vm_tmp_blocks_inmemory_file_size_bytes`。那么这些数字告诉你什么：

- 如果实际大小远小于最大值，缓冲区可能设得过大。
- 如果经常触达最大值，查询可能过于频繁地溢写到磁盘。

你可以用 `-search.inmemoryBufSizeBytes` 标志调整缓冲区大小。

任何放不进内存的中间数据都会溢写到磁盘上的临时文件。在集群版中，通过设置 `-cacheDataPath` 启用这一点；文件写在 `-cacheDataPath/tmp/searchResults` 下。在单机版 VictoriaMetrics 中，溢写始终启用，文件写在 `-storageDataPath/tmp/searchResults` 下。

查询负载高时，你可能会注意到 vmselect 节点上的磁盘 I/O 上升。

指标：你的磁盘扛得住这份负载吗？

- 已创建的临时文件数：`vm_tmp_blocks_files_created_total`。
- 临时目录中的可用空间：`vm_tmp_blocks_files_directory_free_bytes`。

如果某些 vmstorage 节点故障、无法返回数据，vmselect 默认仍会用可用数据完成查询。这里有两种情形：

- 对于近期数据，可用数据被视为完整的，因为当一个 vmstorage 节点故障时，其他节点会收到本该属于该故障节点的数据。
- 对于较老的数据，可用数据是部分的，因为故障节点可能保留了部分数据。

第二种情况下结果可能不完整，这会带来误导。为了让错误更明显，设置 `-search.denyPartialResponse` 标志。为更好的容错与数据可用性，你可以把 vmstorage 节点组织成带副本因子的组。更多细节见此：[vmselect 中的 vmstorage 组](https://docs.victoriametrics.com/cluster-victoriametrics/#vmstorage-groups-at-vmselect)。

指标：vmstorage 节点工作正常吗？

- 向每个节点发送了多少搜索请求：`vm_requests_total{action="search", type="rpcClient", name="vmselect"}`
- 有多少搜索请求失败：`vm_request_errors_total{action="search", type="rpcClient", name="vmselect"}`

## 计算与内存使用

随着 block 从多个 vmstorage 节点到达，vmselect 会把它们合并并保持数据有序。如果 vminsert 上启用了复制，部分数据可能是重复的：

vmselect 合并并去重被复制的数据 block

为此，vmselect 应配置小间隔的去重，比如 1 毫秒（`-dedup.minScrapeInterval=1ms`）。当多个数据点拥有相同时间戳（或在 1 毫秒内），vmselect 只保留最新的那个。若不去重，`sum_over_time`、`count_over_time` 与 `quantile_over_time` 这类函数可能产出错误结果。

vmselect 最多使用系统内存的 60%（`-memory.allowedPercent`）来完成工作。它会努力保持在这个限制之下，但并不保证会用满这个额度。

在执行查询前，vmselect 会估算其内存占用并施加若干保护措施。所有运行中的查询合计最多可使用允许内存的 25%。如果某个查询会超出该限制，vmselect 会拒绝它并返回错误。

小测验：你的系统中为运行中的查询分配了多少内存？

假设你的 vmselect 内存限制为 60 GiB：

- 允许内存为 60 \* 60% = 36 GiB。
- 所有运行中查询合计最多使用允许内存的 25%，即 36 \* 25% = 9 GiB。

要更细致地监控内存使用，用 `-search.logQueryMemoryUsage` 设置阈值。如果某个查询越过该限制，vmselect 会记录告警并递增 `vm_memory_intensive_queries_total` 指标。若要更严格的控制，用 `-search.maxMemoryPerQuery` 限制单查询内存。

数据就绪后，vmselect 根据你的查询来处理它。如果查询包含 `sum`、`avg`、`min`、`max` 这类聚合函数，vmselect 会对数据分组并跨多条时间序列做计算。这可能非常吃内存，特别是高基数指标。

为降低内存占用，vmselect 在可能时应用*增量聚合*。它不会一次性加载所有数据，而是分批处理时间序列，逐步更新结果。

你的查询会应用增量聚合吗？

要确认它被使用，启用查询追踪（`trace=1`）并寻找类似“rollup … with incremental aggregation …”的追踪行；那表示优化路径执行了。

对 `quantile` 或 `histogram_quantile` 这类更复杂的函数，增量处理不是选项。这些函数需要一次性拿到所有数据点才能算出准确结果，这意味着更高的内存占用。

查询计算完成后，若未禁用缓存，vmselect 会缓存结果。这个 **rollup result cache**（聚合结果缓存）最多使用允许内存的 12.5%。

该缓存不会存储非常近的数据；从 `now-5m` 到 `now` 的任何数据都被排除（`-search.cacheTimestampOffset`），因为这 5 分钟窗口的数据被视为不完整。部分样本有延迟，尚未写入 VictoriaMetrics。

这是内存缓存，但通过设置 `-cacheDataPath` 可以让它持久化。启用该选项后，缓存结果会在 vmselect 关闭时保存到 `-cacheDataPath/rollupResult`，并在启动时若存在则重新加载。

极少数情况下，由于底层数据发生重大变化，缓存结果会变陈旧。如有需要，可以用 `-search.resetRollupResultCacheOnStartup` 标志或通过 `/internal/resetRollupResultCache` API 重置缓存。

指标：rollup 缓存是否提升了性能？

- 完全由缓存提供的请求：`vm_rollup_result_cache_full_hits_total`
- 部分由缓存提供的请求（其余数据实时拉取并处理）：`vm_rollup_result_cache_partial_hits_total`
- 不得不从头处理的请求（缓存未命中）：`vm_rollup_result_cache_miss_total`

最后但同样重要的一点：vmselect 返回的数据有 30 秒延迟（`-search.latencyOffset`）。

这意味着最新的数据点不会立刻出现在你的图表里。这份延迟是为了照顾“不完整数据”。这 30 秒窗口代表 `vmselect` 认为数据点[可能不完整](https://docs.victoriametrics.com/keyconcepts/#query-latency)、因而可能产生误导的时段。

> 💡 **译注**：把 vmselect 理解成一个「无状态的分发器 + 计算器」会更清晰：它不存时序数据，只做三件事——解析 PromQL/MetricsQL、向所有 vmstorage 并发发出 `search_v7` RPC、把回来的 block 按时间对齐合并后做 rollup 计算。所以它的内存占用主要由「并发查询数 × 每条查询的时间序列规模」决定，而不是由数据总量决定；这也解释了为什么它的保护机制都围绕「并发数」和「单查询内存」而不是「磁盘大小」来设计。

下图串起 vmselect 的一次查询生命周期：

```
                       vmselect                                vmstorage（多个）
  请求                 ┌───────────────────────────┐
  ───────────────────▶│ ① 限流：并发 ≤ 2×CPU，16 封顶│
  query_range          │    超限则排队 10s 后丢弃   │
                       ├───────────────────────────┤
                       │ ② 解析 + 解析缓存         │
                       │    rate(x[10m]) → 结构化  │
                       ├───────────────────────────┤
                       │ ③ 前移 start（补历史）    │
                       │    start -= 15m           │
                       └─────────┬─────────────────┘
                                 │ search_v7（带 tag 过滤器）
                    ┌────────────┼────────────┐
                    ▼            ▼            ▼
              ┌──────────┐ ┌──────────┐ ┌──────────┐
              │ storage1 │ │ storage2 │ │ storage3 │
              └────┬─────┘ └────┬─────┘ └────┬─────┘
                   │ block 流   │ block 流   │ block 流
                   ▼            ▼            ▼
                       ┌───────────────────────────┐
                       │ ④ 每节点独立内存缓冲区     │
                       │    满则溢写 tmp/searchResults│
                       ├───────────────────────────┤
                       │ ⑤ 合并 + 去重（1ms 间隔） │
                       ├───────────────────────────┤
                       │ ⑥ rollup 计算（可增量聚合）│
                       ├───────────────────────────┤
                       │ ⑦ 结果缓存（近 5m 不缓存） │
                       └─────────┬─────────────────┘
                                 ▼
                          返回结果（延迟 30s
                          以避开不完整数据）
```

## 关于我们

需要监控服务以观察一切表现并排查问题？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一种快速、**开源**且高性价比的方式，帮你掌握基础设施的性能。

如果你发现任何过时内容或有疑问，欢迎在 [X (@func25)](https://twitter.com/func25) 上给我发私信。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [indexdb](https://victoriametrics.com/blog/tags/indexdb/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- Step（步长）：如果没提供 step 参数，vmselect 默认使用 5 分钟。通常 Grafana 或 vmui 这类查询编辑器会替你处理
- 超时：默认请求有 30 秒完成时间（-search.maxQueryDuration）。你可以用 timeout 查询参数覆盖它
- 允许内存为 60 \ 60% = 36 GiB

**行文脉络**

- 接收请求
- 解析查询
- 拉取数据
- 计算与内存使用
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
