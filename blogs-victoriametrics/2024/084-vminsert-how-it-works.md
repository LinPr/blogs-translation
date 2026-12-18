# 当 metric 遇上 vminsert：一段数据投递的故事

> 原文标题：When Metrics Meet vminsert: A Data-Delivery Story
> 原文链接：https://victoriametrics.com/blog/vminsert-how-it-works/
> 发布日期：2024-12-27

---


## 核心要点

- 有多少请求等待过久（ 1 分钟）后超时，记录在：vm_concurrent_insert_limit_timeout_total
- 如果所有节点都挂了，vminsert 会等待 200ms 后重试，直到至少有一个节点可用
- 如果进来的请求超过它能处理的数量，它们会在队列里等待最多 1 分钟（-insert.maxQueueDuration）
- 最值得注意的是第一个——带 40 个或更多 label 的 metric 会被丢弃，这也是你最可能撞上的一个
- vminsert 会从内存中划出一块给这些 buffer，大约是 12.5%

## 导读

本篇是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统不同组件各自是怎么干活的：（全文分 6 个小节展开。）

---

1. [VictoriaMetrics 的 agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：retention、merge、deduplication……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. 当 metric 遇上 **vminsert**：一段数据投递的故事（就是本篇）
5. [**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

注：有几点需要记住

- 我们提到的 flag 都以短横线（`-`）开头，例如 `-remoteWrite.url`。
- 我们引用的数字都是默认值（它们对大多数场景足够好用），但你可以通过 flag 修改。
- 如果你用 Helm chart，某些默认值可能因 chart 的配置调整而不同。
- 内部实现并不打算让人依赖，随时可能变化。

如果你有想让我们覆盖的主题，可以在 [X (@func25)](https://twitter.com/func25) 上私信我们，或在 [VictoriaMetrics 的 Slack](https://slack.victoriametrics.com/) 上与我们联系。我们一直在寻找选题，并会优先处理**呼声最高**的那些。感谢分享你的建议！

## 0. 接受连接

vminsert 在接收数据方面相当灵活，它支持多种写入协议与格式。

下图示意写入 pipeline（可选负载均衡器）：

```
   ┌─────────┐  ┌─────────┐  ┌────────────┐  ┌──────────┐
   │vmagent  │  │  OTel   │  │ InfluxDB   │  │ Datadog  │
   │remote_  │  │Collector│  │  client    │  │  agent   │
   │write    │  │         │  │            │  │          │
   └────┬────┘  └────┬────┘  └─────┬──────┘  └────┬─────┘
        │            │             │              │
        └────────────┴──────┬──────┴──────────────┘
                            ▼
                  ┌───────────────────┐
                  │ 负载均衡器（可选）  │
                  └─────────┬─────────┘
                            ▼
                  ┌───────────────────┐
                  │     vminsert      │
                  │  8480/insert/...  │
                  └─────────┬─────────┘
                            │ RPC
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │vmstorage │  │vmstorage │  │vmstorage │
        └──────────┘  └──────────┘  └──────────┘
```

通用的 URL 模式大致是：`http://<vminsert>:8480/insert/<accountID>/<suffix>`。如果你没有启用多租户（multi-tenancy），`<accountID>` 默认为 0。下面是基于 HTTP 的写入协议的一些 `<suffix>` 端点示例：

- Prometheus remote write：`prometheus`、`prometheus/api/v1/write`、`prometheus/api/v1/push`。
- Prometheus import：`prometheus/api/v1/import`、`prometheus/api/v1/import/prometheus`、`prometheus/api/v1/import/prometheus`
- InfluxDB：`influx/write`、`influx/api/v2/write`。
- OpenTelemetry：`opentelemetry/api/v1/push`、`/api/v1/otlp/v1/metrics`
- Datadog：`datadog/api/v1/series`、`datadog/api/v2/series`
- [以及更多……](https://docs.victoriametrics.com/cluster-victoriametrics/#url-format)

尽管每种协议与 vminsert 对话的方式各不相同，底层流程却是一致的。原始数据到达协议专属的端点，解析器介入把它转换成内部格式，随后数据流经共享的处理 pipeline，最终发往存储节点。

简化后的流程是：原始数据 -> 协议专属解析器 -> 转换为内部格式 -> 公共 pipeline -> 存储节点。

现在，我们深入看看 vminsert 内部的处理 pipeline 如何运作。

## 1. 握手

在此之前，vminsert 需要知道 vmstorage 节点在哪里，这通过 `-storageNodes` flag 配置。如果你用 cluster 版 Helm chart，好消息——它会替你处理好。

一旦 vminsert 弄清楚存储节点（即 vmstorage）在哪，它就会与它们建立 TCP 连接。

dial 之后就是握手过程。但这不只是简单的「hello」。在握手中，vminsert 会询问 vmstorage 偏好哪种压缩方式，然后双方在任何数据开始传输之前商定一个共同的压缩算法。你也可以完全关掉压缩（`-rpc.disableCompression`）。这有助于减轻 vminsert 的 CPU 负载，但你需要更多网络带宽来处理多出来的数据量。

下图示意 vminsert 与多个 vmstorage 节点建立连接：

```
                        ┌──────────────────────┐
                        │       vminsert       │
                        │  -storageNodes=...   │
                        └───┬───────┬───────┬──┘
             TCP+dial+握手   │       │       │
              ┌─────────────┘       │       └─────────────┐
              ▼                     ▼                     ▼
      ┌───────────────┐     ┌───────────────┐     ┌───────────────┐
      │  vmstorage-1  │     │  vmstorage-2  │     │  vmstorage-3  │
      │  商定压缩算法   │     │  商定压缩算法   │     │  商定压缩算法   │
      └───────────────┘     └───────────────┘     └───────────────┘
              长连接保持，握手同时充当健康检查
```

有一些 metric 可以帮你盯着这个过程：

- 有多少次连接（dial）尝试失败：`vm_rpc_dial_errors_total`。
- 握手失败的频率：`vm_rpc_handshake_errors_total`。

握手过程同时也起到健康检查的作用，你大概会注意到这些 metric 不只出现在启动期间，在运行过程中也会不断出现。

## 2. 解析与 relabel

数据到达 vminsert 后，第一步是解压、读取并解析它。格式取决于来源，可能是 Datadog、Graphite、Prometheus 或 remote write（后者通常用 zstd 或 snappy 压缩）。

### 2.1 解析

vminsert 同时只能处理一定数量的请求，上限是 CPU 核数的两倍（`-maxConcurrentInserts`）。如果进来的请求超过它能处理的数量，它们会在队列里等待最多 1 分钟（`-insert.maxQueueDuration`）。超过之后就被拒绝。

提示：有用的 metric

- 并发限制被触发的次数由以下指标跟踪：`vm_concurrent_insert_limit_reached_total`。
- 有多少请求等待过久（> 1 分钟）后超时，记录在：`vm_concurrent_insert_limit_timeout_total`。

这能帮你判断是否需要调整并发设置，或者为 vminsert 分配更多资源。

### 2.2 Relabeling

原始字节被解析成更有结构的形式（例如包含 metric name、label、timestamp 和 value 的行）之后，下一步就是 relabeling。这一步按照 `-relabelConfig` flag 指定的配置执行，该 flag 可以指向本地文件，也可以指向远程 URL。

下图示意从原始字节到 relabel 后数据行的流转：

```
  HTTP body (压缩: zstd/snappy)
        │
        ▼
  ┌──────────────┐    ┌────────────────────┐    ┌──────────────────┐
  │  解压 + 解析   │───▶│ 结构化 row          │───▶│   relabeling     │
  │ (协议专属)     │    │ name/labels/ts/value│    │ -relabelConfig   │
  └──────────────┘    └────────────────────┘    └────────┬─────────┘
                                                          │
                                          ┌───────────────┴──────────────┐
                                          ▼                              ▼
                                  ┌───────────────┐              ┌───────────────┐
                                  │ 保留，进入后续  │              │ 丢弃（命中 drop）│
                                  │ marshaling     │              │ 计数 dropped   │
                                  └───────────────┘              └───────────────┘
```

relabeling 过程中也可能丢弃一些 time series，所以从请求读入的行数与发往 vmstorage 的行数可能并不一致。

下面这些 metric 有助于跟踪这一步：

- 从原始数据读取的总行数记录为：`vm_protoparser_rows_read_total`。
- relabeling 过程中丢弃（discard）了多少 metric：`vm_relabel_metrics_dropped_total`。
- relabeling 之后剩下的总行数记录在：`vm_rows_inserted_total`。

### 2.3 Marshaling

relabeling 之后，数据行会被准备成 vmstorage 能处理的格式，这叫做 marshaling。

下图示意把数据行 marshal 成字节格式以便存储：

```
   ┌─────────────────────────────────────────────────┐
   │  逻辑 row                                        │
   │  ┌──────────┬────────┬───────────┬────────────┐ │
   │  │ metric   │ labels │ timestamp │   value    │ │
   │  └──────────┴────────┴───────────┴────────────┘ │
   └───────────────────────┬─────────────────────────┘
                           │ marshaling
                           ▼
   ┌─────────────────────────────────────────────────┐
   │  字节块：name + labels + accountID + projectID   │
   │  受限额约束：                                     │
   │   -maxLabelsPerTimeseries (40)                  │
   │   maxLabelNameLen (256B) / -maxLabelValueLen(4KB)│
   └───────────────────────┬─────────────────────────┘
                           │ 超限 → 丢弃该 metric
                           ▼
                    ┌──────────────┐
                    │ 发往 vmstorage│
                    └──────────────┘
```

marshaling 后的数据包含原始 metric name（包括 metric name 和 label），以及 account/project ID（如果未启用多租户，它们为 0）。在这个阶段，label 上有些限额需要注意：`-maxLabelsPerTimeseries`（默认 40）、`maxLabelNameLen`（默认 256 字节）、`-maxLabelValueLen`（默认 4 KB）。

如果违反了任何限制，该 metric 就会被丢弃。你大概会在日志里看到类似 `ignoring series with...` 的内容。另一种发现方式是盯着 `vm_rows_ignored_total` metric。最值得注意的是第一个——带 40 个或更多 label 的 metric 会被丢弃，这也是你最可能撞上的一个。

*在 v1.108.0 之前，这个限制的行为有所不同。详细信息可以查看 [CHANGELOG](https://docs.victoriametrics.com/changelog/#v11080)。*

## 3. 分片与缓冲

数据处理完之后，vminsert 会决定每一行数据该由哪个存储节点处理。也就是说，vminsert 自带分片能力（外加 replication，我们在第 4 节讨论），把数据拆分到多个 vmstorage 节点上。

每个节点承担自己那份 metric。所以，如果你配置了不止一个 vmstorage 节点（`-storageNode`），分片会自动生效，你不需要额外做什么。

*「好吧，但数据是怎么分片的？某个节点挂了会怎样？」*

在内部，vminsert 使用 [Rendezvous hashing](https://www.eecs.umich.edu/techreports/cse/96/CSE-TR-316-96.pdf)，输入是 metric name 与 label（如果你启用了多租户，还包括 account 与 project ID）。它的主要优势是：集群中增加或移除一个节点，不会导致所有输入 key 在集群节点之间的放置关系被整体重排。

举几个例子。假设字母 `a`、`b`、`c`、`d`、`e` 是节点名：

- `a,b,c -> a,e,c`：新增节点 `e` 时，它会从现有节点 `a`、`b`、`c` 接管一部分 key。但原本分配给 `a` 的数据，现在只会在 `a` 和 `e` 之间选择。
- `a,b,c -> a,b,c,d`：新增节点 `d` 会把所有现有节点（`a`、`b`、`c`）的 key 均匀重分布。包括新节点在内，每个节点大约承担 1/N 的 key。
- `a,b,c -> a,c`：移除某个节点（例如 `b`）时，它的 key 会被重新分配给剩下的节点 `a` 和 `c`。但原本流向 `a` 的数据仍然流向 `a`，`c` 同理。只有明确分配给 `b` 的数据会改变。

如果你以不同顺序指定存储节点，比如 `-storageNode=a,b,c`、`-storageNode=b,c,a` 或 `-storageNode=a,c,b`，这不会影响分片的哈希结果。

> 💡 **译注**：Rendezvous hashing（又称 highest random weight hashing）对每个 key 计算它与所有节点的权重（通常是 hash(key, node)），选权重最大的节点。它的关键优势是「最小扰动」：增删一个节点时只有约 1/N 的 key 需要迁移，而且不需要像一致性哈希那样维护虚拟节点环。对 vminsert 而言，label set 就是 key——所以同一个 label set 恒定落在同一节点，扩容时也只有一小部分 series 会换家。

现在，在决定好正确的节点后，数据会被放入该节点的 buffer，等待通过网络发送。

下图示意 vminsert 在发往存储前先做缓冲：

```
   vminsert 内存（约 12.5% 用于 buffer）
   ┌──────────────────────────────────────────────────┐
   │  ┌────────────┐ ┌────────────┐ ┌────────────┐    │
   │  │ buffer(vs1)│ │ buffer(vs2)│ │ buffer(vs3)│ …  │
   │  │  ≤ 30 MB   │ │  ≤ 30 MB   │ │  ≤ 30 MB   │    │
   │  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘    │
   └────────┼──────────────┼──────────────┼───────────┘
            │ worker       │              │
            ▼              ▼              ▼
      ┌──────────┐   ┌──────────┐   ┌──────────┐
      │ vmstorage│   │ vmstorage│   │ vmstorage│
      └──────────┘   └──────────┘   └──────────┘
```

vminsert 会从内存中划出一块给这些 buffer，大约是 12.5%。如果你有 8 个存储节点，每个节点平分这 12.5%，也就是 12.5% ÷ 8。但每个 buffer 有 30 MB 的硬上限，用来控制一次往 vmstorage 发多少数据。现在先假设每个 buffer 都到了 30 MB 的上限。

如果存储节点就绪且 buffer 有空间，数据就被成功加入，事情到此结束。很简单。

但如果 buffer 满了呢？或者更糟，节点挂了或不可达呢？为了防止丢数据，vminsert 有一套 rerouting 机制。它会将数据重定向到其他健康的存储节点，确保即使出问题一切也能继续流动。

### 3.1 Rerouting

在 vminsert 看来，一个存储节点可能处于以下几种状态之一：

- **Ready**：节点健康，可以接收数据，并且 buffer 有足够空间容纳新数据。
- **Overloaded**：进来的数据太多。当节点 buffer 中未发送数据超过 30 KB 时，就认为该节点过载。
- **Broken**：节点暂时不健康。原因可能是网络问题、vmstorage 侧的并发限制，或任何导致它拒绝数据的错误。
- **Readonly**：节点处于只读模式，通常是因为磁盘空间不足。它不会接收新数据，但会以只读响应告知 vminsert。

为应对这些情况，vminsert 有两类 rerouting：一类针对过载节点，另一类针对 broken 或 readonly 节点。

#### 过载 rerouting（Overloaded Rerouting）

[过载 rerouting](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#slowness-based-re-routing) 默认是关闭的（`-disableRerouting=true`）。原因？虽然分散负载看起来是好主意，但实际上可能适得其反，引发连锁反应。

更新：v1.149.0+

从 [v1.149.0](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/docs/victoriametrics/changelog/CHANGELOG.md#v11490) 起，过载 rerouting 默认启用。vminsert 做了若干改进以避免 rerouting 风暴——而这正是它最初被关闭的主要原因。

相反，默认情况下 vminsert 会阻塞进来的请求，直到 buffer 里有足够空间。或者，你也可以配置它直接丢弃 sample（`-dropSamplesOnOverload`）。

*「为什么不干脆把负载分散到其他节点？听起来更好啊。」*

这是个合理的问题，事实上在更早的版本里，把负载分散到其他节点曾是默认行为。

然而，这种策略会带来新的挑战，尤其是在处理全新的 time series 时。正如前面提到的，*「同一个 time series 总是会去同一个存储节点」*。但一旦 rerouting，每个节点最终都需要注册这些**新的 time series**。这个过程相当耗费资源，可能对系统造成显著压力（更多细节可以看 [vmstorage 相关讨论](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)）。

这可能导致节点不健康，甚至 OOM（Out of Memory）崩溃。当一个节点崩溃，又会给其余节点带来额外压力，可能触发多米诺效应。

不过，如果你确信存储节点能承受突发流量，可以通过设置 `-disableRerouting=false` 启用过载 rerouting。

#### 不可用 rerouting（Unavailable rerouting）

不可用 rerouting 的工作方式略有不同。它默认启用（`-disableReroutingOnUnavailable=false`），在节点 broken 或 readonly 时介入。

当 rerouting 生效且某个节点故障时，vminsert 会把该节点的数据重定向到其余健康节点。数据被均匀分配，所以如果有 `n` 个健康节点，每个节点会承担故障节点负载的 `1/n`。如果你决定关掉它，vminsert 会阻塞进来的请求，等待该节点恢复。

下图示意两种 rerouting 的取舍：

```
   正常写入                              节点 3 broken/readonly
   ─────────                            ──────────────────────
   vminsert                             vminsert
      │  ┌──▶ vs1  1/3                     │  ┌──▶ vs1  1/3 + 1/6
      ├──▶ vs2  1/3                        ├──▶ vs2  1/3 + 1/6
      └──▶ vs3  1/3                        ╳  (vs3 不可用)
                                             数据均分给健康节点

   overloaded rerouting（默认关闭，v1.149.0+ 默认开启）
      vs 缓冲 > 30KB → 把数据推给别人
      ⚠ 新 series 会在多个节点重复注册 → 资源放大 → 可能雪崩
```

提示：有用的 metric

- 成功加入 buffer 的行数：`vm_rpc_rows_pushed_total`。
- 从某个特定节点 X 被 reroute 出去的行数：`vm_rpc_rows_rerouted_from_here_total`。
- 作为 rerouted 数据从另一个节点 Y 收到的行数（X -> Y）：`vm_rpc_rows_rerouted_to_here_total`。
- 因过载丢弃的行数：`vm_rpc_rows_dropped_on_overload_total`，只有在你启用 `-dropSamplesOnOverload` flag 时才值得监控。

这些 metric 能让你很好地判断 rerouting 是否按预期工作。

## 4. replication 与向 vmstorage 发送数据

对每个存储节点，vminsert 都运行一个专职的 worker 来盯着它的 buffer。worker 取出 buffer 中的所有数据，发往存储节点。如果你设置了 replication factor（`-replicationFactor`），同一份数据副本会发给多个节点，每一份依次发给下一个节点（节点 A -> 节点 B -> 节点 C）。

如果某些存储节点不可用，流程会跳过它们并尝试其他节点：

- 检查完所有节点后，只要至少有一份数据副本发送成功，就接受部分 replication。你可以通过 `vm_rpc_rows_incompletely_replicated_total` metric 跟踪有多少行最终只完成了部分 replication。
- 如果所有节点都挂了，vminsert 会等待 200ms 后重试，直到至少有一个节点可用。

在实际数据发送之前，vminsert 会先发一个 8 字节的小 header，标明数据大小。这告诉 vmstorage 它应该期望多少字节，从而决定是拒绝还是分配足够的内存来处理。之后，真正的数据 buffer 才被发送。

下图示意数据流：size、payload 与 acknowledgment：

```
   vminsert                                     vmstorage
      │                                            │
      │──── 8 字节 header (数据长度) ───────────────▶│ 决定接受或拒绝
      │                                            │ 预分配内存
      │──── 数据 buffer ───────────────────────────▶│
      │                                            │ 立即回 ACK
      │◀─── 1 字节响应 ────────────────────────────│
      │      1 = 成功接收并处理                      │
      │      2 = 只读，无法接收新数据                 │
      │      其他 = 读取数据时出错                    │
```

数据发出后，vminsert 等待 vmstorage 的响应（或称 acknowledgment），它是一个单字节，确认发生了什么：

- 响应值为 1 表示数据已被成功接收并处理。
- 响应值为 2 表示存储节点处于只读模式，无法接收新数据。
- 其他任何值表示读取数据时出错。

vmstorage 会立即发送 ACK 表示已成功收到数据，即使它后续处理失败。如果你已经读过《vmstorage 如何把原始数据变成有序历史》，这可能听起来很熟悉。就这样，数据以数据块流的形式流入。

下图示意 vmstorage 逐块处理数据：

```
   stream  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
   ───────▶│block1│ │block2│ │block3│ │block4│ …
           └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘
              │ ACK    │ ACK    │ ACK    │ ACK
              ▼        ▼        ▼        ▼
           ┌──────────────────────────────────┐
           │           vmstorage              │
           │  逐块解析 → 内存表 → 落盘 part     │
           └──────────────────────────────────┘
```

现在，故事转到 vmstorage 这一侧——它收到数据之后会怎么处理。

下一篇：[**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)

## 我们是谁

需要监控服务、了解各项表现并排查问题？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一种快速、**开源**、高性价比的方式，帮你掌握基础设施的性能表现。

如果你发现任何过时的内容，或有疑问，欢迎在 [X (@func25)](https://twitter.com/func25) 上给我发私信。

- [vminsert](https://victoriametrics.com/blog/tags/vminsert/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [metrics](https://victoriametrics.com/blog/tags/metrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)

---

## 总结

**关键结论**

- 有多少请求等待过久（ 1 分钟）后超时，记录在：vm_concurrent_insert_limit_timeout_total
- 如果所有节点都挂了，vminsert 会等待 200ms 后重试，直到至少有一个节点可用
- 如果进来的请求超过它能处理的数量，它们会在队列里等待最多 1 分钟（-insert.maxQueueDuration）

**行文脉络**

- 0. 接受连接
- 1. 握手
- 2. 解析与 relabel
- 3. 分片与缓冲
- 4. replication 与向 vmstorage 发送数据
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
