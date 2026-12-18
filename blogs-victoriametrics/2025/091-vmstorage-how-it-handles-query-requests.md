# vmstorage 如何处理来自 vmselect 的查询请求

> 原文标题：How vmstorage Handles Query Requests From vmselect
> 原文链接：https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/
> 发布日期：2025-02-03

---


## 核心要点

- 这由 -search.maxConcurrentRequests 控制，默认允许最多 CPU 核数 2 倍的并发 RPC 请求
- 为了避免每次都从磁盘读，这里也有一个针对频繁访问 block 的小缓存，默认使用总内存的 25%（-storage.cacheSizeIndexDBDataBlocks）
- 默认情况下，这个缓存占 vmstorage 总内存的 10%（-storage.cacheSizeIndexDBIndexBlocks）
- 如果请求数超过这个量，它们会在队列里等最多 10 秒（-search.maxQueueDuration），然后被拒绝
- 这个 tag 过滤缓存使用 vmstorage 总内存的 3%（-storage.cacheSizeIndexDBTagFilters）

## 导读

本文是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统不同部分如何运作：（全文分 4 个小节展开。）

---

1. [VictoriaMetrics 的 agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：retention、merge、deduplication……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当 metric 遇上 **vminsert**：一段数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. **vmstorage** 如何处理来自 vmselect 的查询请求（就是本篇）
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

本篇讨论假定你已经看过前面的文章，那些文章覆盖了 vmstorage 的 IndexDB 如何工作。

> 💡 **译注**：VictoriaMetrics 集群版把「查询」拆成两段职责。`vmselect` 负责解析 MetricsQL、决定时间分片、把子查询分发出去、再做聚合；它**自己不碰数据**。真正从磁盘读出 sample 的是 `vmstorage`，它接受的不是「查询语句」，而是一串很原始的 RPC 请求——「给我这些 label 匹配的 TSID」「给我这些 TSID 在这段时间的 block」。这种分工让 vmstorage 可以做得极简（只关心存储与索引），把复杂的查询逻辑全部堆在无状态、可水平扩展的 vmselect 上。本篇讲的就是这层 RPC 边界上发生的事情。

## 接收来自 vmselect 的请求

默认情况下，**vmstorage** 在一个专用 TCP 端口 `8401` 上监听来自 `vmselect` 的连接（由 `-vmselectAddr` 配置）。

每当 `vmselect` 连上来，两者就开始握手，协商压缩算法之类的细节。除非你显式禁用了它（`-rpc.disableCompression=false`），vmstorage 会压缩发回 `vmselect` 的数据以节省带宽。

来自 `vmselect` 的请求遵循这样的通用结构：

```
<rpcName> <traceEnable?> <timeout> <request>
```

vmselect 发来的不只是查询请求——它会向 vmstorage 询问各种东西，每一种都绑定到特定的 rpcName。这里举几个例子：

- `search_v7` ——这就是我们今天要重点讲的。它处理对 time series 数据的主要搜索查询。
- `deleteSeries_v5` ——用于删除匹配特定条件的 time series 数据。它会把数据点从存储中移除。
- `seriesCount_v4` ——返回一个数字，代表存储中 series 的总数。
- `searchMetricNames_v3` ——根据特定条件搜索 metric 名称。

我们就聚焦主角：`search_v7` 的请求格式：

```
["search_v7"][traceEnable?][timeout][search-request]
```

这里有个很棒的特性是 tracing（`-traceEnable`），它恰好是我最喜欢的功能之一。tracing 让你能定位查询处理过程中的瓶颈——可以把它类比成 PostgreSQL 里的 `EXPLAIN ANALYZE`。它会展示一个查询经过了哪些确切步骤，以及每一步花了多少时间。

如果你好奇，有一篇很棒的文章深入讲了这个特性：[如何降低监控开销 - Roman Khavronenko](https://victoriametrics.com/blog/reducing-costs-p2/)。

来自 `vmselect` 的请求还有一个超时，默认设为 30 秒。我们会在 vminsert 那篇文章里进一步谈这个超时，这里先放一放。

提示：有用的 metric

- 当前来自 vmselect 的活跃连接数：`vm_vmselect_conns`
- 与 vmselect 节点的连接错误数：`vm_vmselect_conn_errors_total`
- 有多少请求是搜索查询：`vm_vmselect_rpc_requests_total{action="search"}`

和对待 vminsert 一样，vmstorage 对来自 vmselect 的 RPC 请求也施加并发限制。这由 `-search.maxConcurrentRequests` 控制，默认允许最多 CPU 核数 2 倍的并发 RPC 请求。如果请求数超过这个量，它们会在队列里等最多 10 秒（`-search.maxQueueDuration`），然后被拒绝。

如果你遇到慢网络或网络瓶颈，调高这些限制可能有帮助，因为它会把工作负载转移到 CPU 上。否则，最好保持原样。

## 查找 time series 的 metric ID 与 TSID

假设你要在 `http_request_total{status!="500"}` 这条 time series 上搜索 metric，时间范围跨两天：2024-01-01 和 2024-01-02。

IndexDB 从 vmselect 拿到过滤 tag：`__name__=http_request_total` 和 `status=500`。这个阶段的主要目标是找出所有匹配这些过滤 tag 的 time series 的 metric ID。它们可能是：

- `41: http_request_total{url="/metrics",status="500",method="GET"}`
- `124: http_request_total{url="/insert",status="500",method="POST"}`
- `495: http_request_total{url="/query",status="500",method="GET"}`
- …

为了加速，IndexDB 有一个 in-memory 缓存，用来存 tag 过滤条件对应的 metric ID。例如，它可能检查键 `2024-01-01 2024-01-02 http_request_total status=500` 是否已经在缓存里。这个 tag 过滤缓存使用 vmstorage 总内存的 3%（`-storage.cacheSizeIndexDBTagFilters`）。

如果缓存未命中，vmstorage 就搜索当前的 IndexDB。它在两种索引之间选择：

- **按天索引** `tag to metric IDs`：如果你的查询覆盖范围在 40 天以内。
- **全局索引** `tag to metric IDs`：用于更大的时间范围。

我们聚焦按天索引，因为它同时也能解释全局索引的工作方式。

对示例查询，vmstorage 确认它需要搜索的日期：2024-01-01 和 2024-01-02。然后它用前缀 `6 2024-01-01 http_request_total` 与 `6 2024-01-02 status=500` 并行搜索这些日期（或者用复合索引 `6 2024-01-01 http_request_total,status=500`，但为了简单起见我们先不展开）。

此时，它会扫描 IndexDB 中的 in-memory part、small part、big part，以便找到相关 tag 对应的 metric ID。

幸运的是，vmstorage 并不需要搜索每一个 part。它只要看每个 part 里的**最后一个 item**，就能跳过不相关的 part：

*用最后一个 item 的边界过滤 part*

之所以可行，是因为每个 part 都是按字母序排好的。通过把查询的边界与 part 中最后一个 item 作比较，vmstorage 能快速判断该 part 需要被搜索，还是可以安全忽略。

接下来，vmstorage 用预先加载的 `metaindex.bin` 文件找出它需要读的第一个 block，然后开始把 `index.bin` 中的行一行行加载进内存。

如果你还记得，`index.bin` 中的每一行都是一个 block header 数组。为了让事情更快，vmstorage 为这些索引行保留了一个小缓存，这样它不必不断从磁盘重读。默认情况下，这个缓存占 vmstorage 总内存的 10%（`-storage.cacheSizeIndexDBIndexBlocks`）。

*IndexDB 的 index.bin 文件*

一旦拿到 block header，vmstorage 就知道如何从 `items.bin` 和 `lens.bin` 中加载真正的 block。为了避免每次都从磁盘读，这里也有一个针对频繁访问 block 的小缓存，默认使用总内存的 25%（`-storage.cacheSizeIndexDBDataBlocks`）。

把目标 block 加载进内存之后，剩下的全是比较。

例如，vmstorage 只需要把前缀 `6 2024-01-01 http_request_total` 与 block 中的每一行比对（block 中的行按前缀排序，所以一旦遇到不匹配的行就可以停下）。

*用前缀匹配定位 metric ID*

当每个 tag 对应的 metric ID 都找齐后，事情就简单一些了。下一步是对这些 ID 做**交集**，找出同时满足查询中所有 tag 的那些：

*对 metric ID 求交集以匹配 tag*

但如果 tag 是 `status!=500` 而不是 `status=500` 呢？

这种情况下，vmstorage 不做交集，而是从 `http_request_total` 的 metric ID 集合中**减去** `status=500` 的 metric ID 集合。

在确定满足所有条件的 metric ID 之后，IndexDB 用这些 ID 去 `metric ID to TSID` 全局索引里查对应的 `TSID`。这个映射也有缓存，占 vmstorage 总内存的 6.25%（不可配置），并且在磁盘上持久化（`/<-storageDataPath>/cache/metricID_tsid`）。

下图示意从查询条件到 TSID 的完整解析路径：

```
   vmselect 传来的过滤 tag
   __name__=http_request_total   status=500   (status!=500 → 做差集)
            │
            ▼
   ┌──────────────────────────┐  miss  ┌────────────────────────────┐
   │ tag filter cache (3%)    │───────▶│ IndexDB 按天索引（≤40 天）  │
   │ key: 日期+series+tags    │        │ 或全局索引（范围更宽）      │
   └──────────┬───────────────┘        └───────────┬────────────────┘
              │ hit                                │
              │                     ┌──────────────┴──────────────┐
              │                     │ 跳过无关 part（看 last item）│
              │                     │ metaindex → index → items   │
              │                     │ 缓存：10% / 25%             │
              │                     └──────────────┬──────────────┘
              │                                    │ 各 tag 的 ID 集合
              │                                    ▼
              │                            intersect / subtract
              │                                    │
              ▼                                    ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ metric ID → TSID 全局索引（缓存 6.25%，磁盘持久化）           │
   └──────────────────────────────┬───────────────────────────────┘
                                  ▼
                          匹配的 TSID 列表
```

## 查找 time series 的值与 timestamp

block 中存储的所有 time series 数据共享同一个 `TSID`，它就是在 block header 中出现的唯一标识符。这个阶段的目标是定位所有相关 block，并把它们发给 vmselect。

*block 用唯一的 TSID 存储 time series 数据*

在主存储中定位 block 的过程与 IndexDB 中类似，所以这里不再重复那些步骤。

一旦找到 metric ID 匹配的 block，vmstorage 需要取回对应的 metric 名称。这是通过查询 IndexDB 的 `metric ID to metric name` 全局索引完成的。流程同样从检查缓存开始，以避免不必要的查找。这个缓存也在磁盘上持久化（`/<-storageDataPath>/cache/metricID_metricName`），占用总内存的 10%。如果 metric 名称不在缓存里，vmstorage 会搜索当前 IndexDB，必要时还会检查之前的 IndexDB。

最后，vmstorage 把 block 连同 metric 名称一起发给 vmselect 做进一步处理。

提示：有用的 metric

- 找到并发送给 vmselect 的 block 数量：`vm_vmselect_metric_blocks_read_total`
- 这些 block 中被发送的行数：`vm_vmselect_metric_rows_read_total`

下图示意 block 读出后回传 vmselect 的路径：

```
   ┌──────────────┐                          ┌───────────────────────┐
   │ vmselect     │                          │ vmstorage             │
   └──────┬───────┘                          └───────────┬───────────┘
          │  1. search_v7 [+trace][timeout]              │
          │─────────────────────────────────────────────▶│
          │                                              │ 限流 + 排队
          │                                              ▼
          │                                     IndexDB: tag → metric ID
          │                                     intersect / subtract
          │                                     metric ID → TSID
          │                                              │
          │                                              ▼
          │                                     主存储按 TSID 定位 block
          │                                     metric ID → metric name
          │  2. 返回 blocks + metric names               │
          │◀─────────────────────────────────────────────│
          ▼                                              │
   聚合、去重、计算函数                                  │
```

现在所有概念都清楚了，本文的总结也就非常直接：

*vmstorage 如何处理来自 vmselect 的查询请求*

那么……恭喜你读到这里。在等待本系列下一篇的同时，你可以多读一些[用 VictoriaMetrics 做监控](https://victoriametrics.com/categories/monitoring/)的内容。

## 我们是谁

需要监控你的服务以了解一切运行情况并排查问题吗？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一种快速、**开源**且高性价比的方式，帮你掌握基础设施的性能。

如果你发现任何过时内容或有疑问，欢迎在 [X（@func25）](https://twitter.com/func25) 上私信我。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [vmselect](https://victoriametrics.com/blog/tags/vmselect/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- 这由 -search.maxConcurrentRequests 控制，默认允许最多 CPU 核数 2 倍的并发 RPC 请求
- 为了避免每次都从磁盘读，这里也有一个针对频繁访问 block 的小缓存，默认使用总内存的 25%（-storage.cacheSizeIndexDBDataBlocks）
- 默认情况下，这个缓存占 vmstorage 总内存的 10%（-storage.cacheSizeIndexDBIndexBlocks）

**行文脉络**

- 接收来自 vmselect 的请求
- 查找 time series 的 metric ID 与 TSID
- 查找 time series 的值与 timestamp
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
