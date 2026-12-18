# vmstorage 如何处理来自 vminsert 的数据写入

> 原文标题：How vmstorage Handles Data Ingestion From vminsert
> 原文链接：https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/
> 发布日期：2024-12-30

---


## 核心要点

- 例如，如果你的机器有 2 个核，最多就有 4 个读取者同时工作
- 这个大小不应该超过 100 MB
- 有意思的是，如果你还记得《VictoriaMetrics 的 agent（vmagent）如何工作》，agent 层面还有另一个限制：每个 block 32 MB
- 有个值得注意的边界情况：当 vmstorage 磁盘空间不足（低于 10MB，-storage.minFreeDiskSpaceBytes）时，它会切换到只读模式
- 这个 buffer 叫做 raw-row shards，最多容纳 8 MB 数据，大约相当于 149,796 行

## 导读

本篇是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统不同组件各自如何运作：（全文分 4 个小节展开。）

---

1. [VictoriaMetrics 的 agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. **vmstorage** 如何处理数据写入（就是本篇）
3. [**vmstorage** 如何处理数据：retention、merge、deduplication……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当 metric 遇上 **vminsert**：一段数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

**vmstorage** 是 VictoriaMetrics 中负责监控数据长期存储的组件。它从 vminsert 接收数据，把数据组织成高效的存储结构，并管理数据的保留时长。

在 vminsert 看到数据之前，agent 已经在外面采集了。这些 agent 从各种来源收集 metric，然后成批发送给 vminsert。vminsert 收到数据后，把它压缩成更小的数据包，准备发给 vmstorage：

下图示意从 agent 到 vmstorage 的数据写入 pipeline：

```
   ┌──────────┐ ┌──────────┐ ┌──────────┐
   │ vmagent  │ │ vmagent  │ │ vmagent  │   … 各种采集来源
   └────┬─────┘ └────┬─────┘ └────┬─────┘
        │            │            │   采集 + 批量
        └────────────┴─────┬──────┘
                           ▼
                  ┌─────────────────┐
                  │    vminsert     │
                  │ 解析 / relabel  │
                  │ 分片 / 压缩      │
                  └────────┬────────┘
                           │ TCP:8400（-vminsertAddr）
                           ▼
                  ┌─────────────────┐
                  │    vmstorage    │
                  │ 解析 → TSID     │
                  │ → 内存 buffer   │
                  │ → LSM part 落盘 │
                  └─────────────────┘
```

vmstorage 以一种经过优化的方式同时把数据存在磁盘和内存中，使得后续查询非常快。

它首先在 8400 端口（`-vminsertAddr`）打开一个 TCP listener。这个 listener 被设计为只接受来自 vminsert 的连接。今天我们就来讨论 vmstorage 如何处理来自 vminsert 的数据写入。

注：有几点需要记住

- 我们提到的 flag 都以短横线（`-`）开头，例如 `-remoteWrite.url`。
- 我们引用的数字都是默认值（它们对大多数场景足够好用），但你可以通过 flag 修改。
- 如果你用 Helm chart，某些默认值可能因 chart 的配置调整而不同。
- 内部实现并不打算让人依赖，随时可能变化。

如果你有想让我们覆盖的主题，可以在 [X (@func25)](https://twitter.com/func25) 上私信我们，或在 [VictoriaMetrics 的 Slack](https://slack.victoriametrics.com/) 上与我们联系。我们一直在寻找选题，并会优先处理**呼声最高**的那些。感谢分享你的建议！

## 读取与解析数据

vmstorage 收到数据时并不会立即读取，而是先向并发读取限流器（concurrency read limiter）请示。

这个限流器只允许 CPU 核数两倍（`-maxConcurrentInserts`）的读取者**同时**读数据。例如，如果你的机器有 2 个核，最多就有 4 个读取者同时工作。如果更多读取者尝试访问数据，它们就得排队——但不是无限期地排。任何在队列里卡了超过一分钟（`-insert.maxQueueDuration`）的请求都会被拒绝，以便在重负载下维持系统效率。

现在，vmstorage 从流中一次读一个 block。但 block 长什么样？

下图示意 vmstorage 向 vminsert 回送 ack：

```
   vminsert                              vmstorage
      │                                     │
      │──── [8 字节 header][block 数据] ────▶│
      │                                     │ 读 header 得到长度
      │                                     │ 读满 block（≤100MB）
      │◀─────────── ACK ────────────────────│ 收到即回，尚未处理
      │                                     │
      │         （继续发下一个 block）         │
```

每个 block 开头都有一个简单的 header（8 字节），标明 vmstorage 需要读取的 block 大小。

这个大小不应该超过 100 MB。有意思的是，如果你还记得[《VictoriaMetrics 的 agent（vmagent）如何工作》](https://victoriametrics.com/blog/vmagent-how-it-works/)，agent 层面还有另一个限制：每个 block 32 MB。成功接收（但还没处理）block 之后，vmstorage 向 vminsert 回一个 `ACK`（acknowledgement）。

提示：有用的 metric

- 当前从 vminsert 到 vmstorage 的活跃连接数：`vm_vminsert_conns`。
- vmstorage 从流中读取失败的次数：`vm_protoparser_read_errors_total`。
- 向客户端回 `ACK` 失败的次数：`vm_protoparser_write_errors_total`。
- 成功读取的 block 总数：`vm_protoparser_blocks_read_total`。

有个值得注意的边界情况：当 vmstorage 磁盘空间不足（低于 10MB，`-storage.minFreeDiskSpaceBytes`）时，它会切换到只读模式。在这个模式下，它对收到的数据返回 `read-only ack`，但忽略实际内容。vminsert 能识别这个 `ack`，稍后重发数据。

vmstorage 只是把 block 当作一串原始字节读取，这些字节对它并没有意义。它需要把它们解析成 metric：

下图示意把原始数据块解析成结构化数据行：

```
  ┌─────────────────────────────────────────────────────────┐
  │ raw block（一串字节）                                     │
  │ ├─ row 1: 24+n 字节                                      │
  │ ├─ row 2: 24+n 字节                                      │
  │ ├─ …                                                    │
  │ └─ row N                                                │
  └───────────────────────────┬─────────────────────────────┘
                              │ 解析
                              ▼
  ┌─────────────────────────────────────────────────────────┐
  │ 结构化 row                                               │
  │  metric raw name = http_requests_total{job="my_app",    │
  │                    instance="host1",path="/foo/bar"}    │
  │  timestamp (ms)  = 1731892875512                        │
  │  value           = 25.1                                 │
  └─────────────────────────────────────────────────────────┘
```

你可以看到 block 中每一行的结构，每行至少 `24+n` 字节。metric 的 raw name 同时包含 metric name 和 label，例如 `http_requests_total{job="my_app",instance="host1",path="/foo/bar"}`，但以特定格式编码。

如果 block 太大，vmstorage 会把它拆成更小的 block，每个最多包含 10,000 行，再把它们插入内部存储。它为这个解析过程暴露了一些 metric：

- 有多少 block（10,000 行一块）解析失败：`vm_protoparser_parse_errors_total`。
- 有多少行成功从大 block 解析到小块中：`vm_protoparser_rows_read_total`。

如果数据有效且存储可写，我们就可以继续了。回顾一下整体流程：

下图示意读取与解析数据的全貌：

```
   vminsert ──▶ [header|block] ──▶ 并发限流器
                                    （2×CPU，排队 >1min 则拒绝）
                                          │
                                          ▼
                                   ┌──────────────┐
                                   │ 读 block 内容  │──▶ 立刻回 ACK
                                   └──────┬───────┘
                                          ▼
                                   ┌──────────────┐
                                   │ 拆成 ≤1 万行   │
                                   └──────┬───────┘
                                          ▼
                                   ┌──────────────┐
                                   │ 解析为 row    │
                                   └──────────────┘
```

## 为每个 metric 找到 TSID

> 💡 **译注**：TSID（Time Series ID）是 VictoriaMetrics 为每个唯一 label set 分配的全局 64 位标识。写入时把「冗长的 label set」换成「8 字节数字」，后续所有数据行只需记录 TSID + 时间戳 + 值；查询时再反查 TSID → label set 还原结果。这让同一 metric 的重复 label 只存一份，是列式压缩率高的根本原因之一。

在理解 TSID 是什么之前，我们先建立背景。每一条数据（也就是每一行 metric）都带有几个元素：

- 一个 **metric name**，比如 `http_requests_total`，让你清楚知道在跟踪什么数据。
- 一组 **label**（可选），比如 `{job="my_app",instance="host1",path="/foo/bar"}`。这些 label 提供额外上下文，帮助定位数据来自哪里、监控的是什么。
- 一个毫秒级 **timestamp**，比如 `1731892875512`，表示数据被采集的时间。时间戳超过未来 2 天、或超出 retention 策略的 metric 会被丢弃。
- 一个浮点 **value**，比如 `25.1`，代表实际的数据值。

下图示意结构化 time series 数据的例子：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ metric name  http_requests_total                            │
  │ labels       instance="host1"  job="my_app"  path="/foo/bar"│
  │ timestamp    1731892875512                                  │
  │ value        25.1                                           │
  └──────────────────────────────────────────────────────────────┘
                          │
                          │ 规范化
                          ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ canonical name: http_requests_total{instance="host1",       │
  │                 job="my_app",path="/foo/bar"}  ← label 已排序 │
  └──────────────────────────────────────────────────────────────┘
```

vmstorage 会创建一个「规范化 metric name」（canonical metric name）。它把 metric name 与该 metric **排好序的 label** 组合起来。

label 排序是为了解决这个问题：两个 label 相同但顺序不同的 metric，比如 `metric_name{instance="host",job="app"}` 和 `metric_name{job="app",instance="host"}`，会被当成两条不同的 time series。一旦 VictoriaMetrics 拿到这个排好序的规范名，它就会为这条 time series 查找或创建唯一标识符，称为 **TSID**（TimeSeries ID）。

下图示意 VictoriaMetrics 从 metric name 到 TSID：

```
   metric name + labels
          │
          │ label 排序 → canonical name
          ▼
   ┌─────────────────────────────────┐
   │ 查 TSID 内存缓存                 │
   └───────────┬─────────────────────┘
        命中    │    未命中（slow insert）
        ┌──────┘             │
        ▼                    ▼
   直接拿到 TSID      ┌──────────────┐
                     │   IndexDB    │  磁盘索引
                     │ （内存缓存）   │
                     └──────┬───────┘
                     找到    │    找不到
                    ┌────────┘        │
                    ▼                 ▼
              TSID 回填缓存    注册新 TSID
                               写入 IndexDB
```

**TSID** 基本上是一个唯一数字（外加其他元数据），代表这条 time series。metric name、key、value 或 label 顺序的任何变化都会产生一个全新的 TSID。

并非每个 metric raw name 都需要构建 TSID。vmstorage 有一个内存缓存（TSID cache），把 raw name 直接映射到 TSID：

下图示意内存缓存把 raw name 映射到 TSID：

```
   raw name                                          TSID
   ────────────────────────────────────────────      ──────────
   http_requests_total{job="a",instance="h1"}  ───▶  TSID: 12345
   cpu_usage{host="h2",cpu="0"}                ───▶  TSID: 12346
   ...
        ▲
        │ 命中即走快路径，无需触碰磁盘
```

如果 metric 已经在缓存里，事情就进展得很快，无需再往下查。

但假设运气不好，这个 metric 不在缓存里。VictoriaMetrics 把它当作**慢插入**（slower insert），因为它……极其慢。于是 vmstorage 会去 **IndexDB** 里查。IndexDB 有自己的内存缓存，但说到底 IndexDB 是基于磁盘的（你会发现 IndexDB 存储在 `{storageDataPath}/index` 目录里）。在缓存未命中的情况下，从磁盘取数据并不高效。

提示：有用的 metric

- vmstorage 在缓存中找不到 metric 的次数：`vm_slow_row_inserts_total`。

一旦查找成功，结果就会被缓存起来，以便节省时间，避免以后对同一条 time series 再走一次磁盘。

下图示意回退流程：缓存 → IndexDB → 新 TSID：

```
   ┌─────────────────┐   miss   ┌─────────────────┐   miss   ┌──────────────┐
   │  TSID 内存缓存   │─────────▶│     IndexDB     │─────────▶│ 生成新 TSID   │
   │                 │◀─────────│  （磁盘 + 缓存）   │          │ 注册并写入     │
   └─────────────────┘  回填     └─────────────────┘          └──────┬───────┘
          ▲                                                          │
          └──────────────────── 写回缓存 ◀───────────────────────────┘
```

如果系统在 IndexDB 里也找不到，它就会为这条 time series 生成一个新的 `TSID`，并同时在内存缓存和 IndexDB 中注册。IndexDB 里会创建很多条目：

- 一个把 metric 的日期映射到 metric ID 的条目。
- 一个把 metric ID 映射到 TSID 的条目。
- 一个把（日期, metric）映射到 TSID 的条目。
- metric name 和 metric 中的每个 label（例如 `code="200"`、`path="/"`）也各自有条目映射到 metric ID。
- 以及更多……

更多细节可以查看 [IndexDB 简介](https://docs.victoriametrics.com/victoriametrics/#indexdb)。我们会在另一篇讲查询数据的文章里解释它，那里更适合展开 IndexDB。

你看，为一条新 time series 要做这么多工作，对吧？

这就是为什么盯着 time series 的 churn（新 time series 创建与旧 time series 丢弃的频率）如此重要。高 churn 率会显著影响性能，甚至让系统崩溃，因为它要不断生成新 TSID 并注册它们。

提示：有用的 metric

新建 time series 的总数：`vm_new_timeseries_created_total`。

同样建议把 label（键值对）控制在一个有限的集合内。一个常见错误是给某个 label 用太多不同的值，比如 `userID="X"`、`ip="Y"` 等，其中 `userID`、`ip` 这类值都是**无界的**。

好消息是，vmstorage 允许你限制每小时（`-storage.maxHourlySeries`）和每天（`-storage.maxDailySeries`）能创建多少新 time series，以保护系统。任何超出这些限额的新 time series 都会被拒绝。

提示：有用的 metric

因时间戳或 series cardinality 等原因被忽略的行数：`vm_rows_ignored_total{reason=*}`。

现在，我们把整体流程图更新一下，然后进入下一步：

下图示意为每个 metric 找到 TSID 的全貌：

```
   raw rows
      │
      ▼
   canonical name（label 排序）
      │
      ├──▶ 内存缓存命中 ──────────────┐
      │                              │
      └──▶ 未命中 → IndexDB 查找 ────┤
                  │                  │
                  ├── 找到 ──────────┤
                  │                  ▼
                  └── 找不到 → 新建 TSID + 注册
                                     │
                                     ▼
                              带 TSID 的数据行
```

## 把数据插入内存 buffer

IndexDB 阶段之后，这些 TSID 会被排序。VictoriaMetrics 取出真正的数据 sample（包含 TSID、timestamp 和 value），放进内存 buffer。

下图示意从 metric 数据行到 TSID：

```
   ┌───────────────────────────────┐
   │ metric row                    │
   │  raw name / ts / value        │
   └───────────────┬───────────────┘
                   │ 查/建 TSID
                   ▼
   ┌───────────────────────────────┐
   │ {TSID, timestamp, value}      │
   │ 按 TSID 排序                  │
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ raw-row shards（内存）          │
   └───────────────────────────────┘
```

这个 buffer 叫做 **raw-row shards**，最多容纳 8 MB 数据，大约相当于 149,796 行。每个 partition（代表一个月的数据）的 shard 数量与你拥有的 CPU 核数一致。所以，如果你的机器有 4 个核，就会有 4 个 shard，最多占用 32 MB。

这个 buffer 的名字很能说明问题：那些 TSID 会被分片并分发到不同的 raw-row shard 中。

下图示意数据进入 shard、pending rows，再到内存 part：

```
   带 TSID 的行
        │
        ▼  shard = hash(TSID) % numCPU
   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
   │ shard 0  │ │ shard 1  │ │ shard 2  │ │ shard 3  │  各 ≤8MB
   └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
        │ 满了        │            │            │
        └────────────┴─────┬──────┴────────────┘
                           ▼
                   ┌───────────────┐
                   │ pending series│
                   └───────┬───────┘
                           │ flush（>120MB 或 >2s）
                           ▼
                   ┌───────────────┐
                   │ in-memory part│  ← 此时才可被查询
                   └───────────────┘
```

如果一个 shard 写满了，这些行会被推入所谓的「**pending series**」。它们在那里等待被归组进一个「LSM part」，最终写入磁盘。

注意，这个分片 buffer 里的行**还不可被搜索**。所以如果你在写入后立刻用 Grafana 或其他工具查询它们，它们不会出现，直到被 flush 进一个 LSM part（flush 在后台进行，LSM part 会在下一篇文章里解释）。

就这样，这个 block 的数据写入流程就结束了。系统准备好接收下一批 metric 数据行，再从头开始整个过程。

提示：有用的 metric

整个流程处理完后发生了多少错误：`vm_protoparser_process_errors_total`。

如果你需要复习一下目前为止发生了什么：

下图示意 vmstorage 如何处理数据写入的全貌：

```
   vminsert
      │  block
      ▼
   ┌──────────────────┐
   │ 并发限流 + 读流    │
   └────────┬─────────┘
            ▼
   ┌──────────────────┐
   │ 解析成 row        │
   └────────┬─────────┘
            ▼
   ┌──────────────────┐   未命中   ┌──────────┐
   │ canonical → TSID │──────────▶│ IndexDB  │
   └────────┬─────────┘            └──────────┘
            ▼
   ┌──────────────────┐
   │ 按 TSID 排序      │
   └────────┬─────────┘
            ▼
   ┌──────────────────┐
   │ raw-row shards   │  ← 尚不可查询
   └────────┬─────────┘
            ▼ flush
   ┌──────────────────┐
   │ in-memory parts  │  ← 可查询
   └──────────────────┘
```

到这里，关于数据如何写入 vmstorage 并出现在 UI 中、或可通过 API 查询的讨论就完整了。想了解 vmstorage 在后台如何持久化数据，请参阅[《vmstorage 如何处理数据：retention、merge、deduplication……》](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)。

## 我们是谁

需要监控服务、了解各项表现并排查问题？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一种快速、**开源**、高性价比的方式，帮你掌握基础设施的性能表现。

如果你发现任何过时的内容，或有疑问，欢迎在 [X (@func25)](https://twitter.com/func25) 上给我发私信。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)

---

## 总结

**关键结论**

- 例如，如果你的机器有 2 个核，最多就有 4 个读取者同时工作
- 这个大小不应该超过 100 MB
- 有意思的是，如果你还记得《VictoriaMetrics 的 agent（vmagent）如何工作》，agent 层面还有另一个限制：每个 block 32 MB

**行文脉络**

- 读取与解析数据
- 为每个 metric 找到 TSID
- 把数据插入内存 buffer
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
