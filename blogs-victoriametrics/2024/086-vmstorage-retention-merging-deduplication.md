# vmstorage 如何处理数据：retention、merge、deduplication……

> 原文标题：How vmstorage Processes Data: Retention, Merging, Deduplication,...
> 原文链接：https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/
> 发布日期：2024-12-31

---


## 核心要点

- small part 最大到 10 MB（假设磁盘空间不是问题）
- 超过 30 天的数据，系统只保留每 5 分钟区间内的最后一个 sample，其余丢弃
- 默认是 1 个月（不过最低可以设到 1 天，最高可以设到 100 年）
- 默认阈值为 10 MB（-storage.minFreeDiskSpaceBytes）
- 有 2 种情况会触发 flush

## 导读

本篇是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统不同组件各自是怎么干活的：（全文分 5 个小节展开。）

---

1. [VictoriaMetrics 的 agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. **vmstorage** 如何处理数据：retention、merge、deduplication……（就是本篇）
4. [当 metric 遇上 **vminsert**：一段数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

我们已经在[上一篇文章](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)里了解了 vmstorage 如何处理来自 vminsert 的数据写入，把数据变成内存中所谓的「raw-row shards」。然而，它们还不能被搜索。

如果你忘了细节，不必重读那篇文章——这里是摘要：

下图示意 vmstorage 如何处理数据写入：

```
   vminsert ──▶ 解析 ──▶ canonical name ──▶ TSID ──▶ raw-row shards
                                                          │
                                                     （尚不可查询）
```

为了变得可查询，vmstorage 会把 raw-row shards 中的数据 flush 到所谓的「LSM part」中，首先从 in-memory part 开始。

> 💡 **译注**：LSM（Log-Structured Merge-tree，日志结构合并树）是一种「先顺序写、后台合并」的存储结构。VictoriaMetrics 的 part 就是 LSM 思想的具体落地：写入先积攒在内存，再按时间与 TSID 排序落成不可变的 part 文件；part 越积越多时，后台通过 merge 把小的合成大的，从而控制查询时需要扫描的文件数量。merge、deduplication、downsampling 都发生在这一层。

## 数据是如何写入磁盘的

有 2 种情况会触发 flush：

1. **按大小 flush**：当 buffer 大小达到阈值，大约是 120 MB（shard 大小的 15 倍）时，pending series 会被 flush。
2. **按时间 flush**：如果距上次 flush 已经超过 2 秒，系统会自动 flush **pending series 和 raw-row shards 两者**，这是周期性发生的。

提示：有用的 metric

当前有多少行等待 flush 到 LSM part：`vm_pending_rows{type="storage"}`

flush 发生时，vmstorage 会遍历所有 raw-row shard，把这些 TSID 数据行收集进一个 buffer。这个 buffer 会按 `TSID` 和时间戳排序，归组成 block，而这些 block 是**以 TSID 分隔**的：

下图示意 LSM part 包含多个 block：

```
   ┌───────────────────────── LSM part ─────────────────────────┐
   │  block 1                 block 2                block 3    │
   │  TSID=100                TSID=100               TSID=207   │
   │  ts: 1,2,3 … (≤8192 行)  ts: 4,5,6 …            ts: …      │
   └────────────────────────────────────────────────────────────┘
        ▲                          ▲
        └── 同一 TSID 行数超过 8192 时，拆成多个 block
```

这意味着同一个 metric（例如 `http_requests_total{method="GET",status="200"}`）在不同时间戳和值下的数据会进入 part 中的同一个 block。每个 block 最多容纳 8,192 行；如果超过，即使 TSID 相同也会被拆成多个 block。

### LSM part 的类型

每个 partition（覆盖一个月的数据）把数据组织成 3 种 LSM part：

- **In-memory part**：这是 raw-row shards 在第一次 flush 之后数据落脚的地方。到这一步，你的 metric 就变得可搜索、可查询了。
- **Small part**：比 in-memory part 稍大，存放在持久化磁盘上（`{-storageDataPath}/data/small` 目录）。
- **Big part**：最大的 part，同样存放在磁盘上（通常在 `{-storageDataPath}/data/big` 目录）。

vmstorage 一次最多处理 60 个 in-memory part。它们合起来大约占用系统内存的 10%。举例来说，如果 vmstorage 的内存量是 10 GB，in-memory part 大约会占 1 GB。每个 part 大小介于 1 MB（最小）到 17 MB（最大）之间。

下图示意 vmstorage 如何在 partition 内组织数据：

```
                        partition (一个月)
   ┌──────────────────────────────────────────────────────────────┐
   │                                                              │
   │  raw-row shards ──flush#1──▶ ┌──────────────┐                │
   │  (内存, 8MB/shard)            │ in-memory    │ ≤60 个         │
   │                              │ part         │ 约占内存 10%    │
   │                              └──────┬───────┘                │
   │                                     │ flush#2 (每 5s)        │
   │                                     ▼                        │
   │                              ┌──────────────┐                │
   │                              │  small part  │  磁盘           │
   │                              └──────┬───────┘                │
   │                                     │ merge                  │
   │                                     ▼                        │
   │                              ┌──────────────┐                │
   │                              │   big part   │  磁盘           │
   │                              └──────────────┘                │
   └──────────────────────────────────────────────────────────────┘
```

随着更多数据写入，parts 越来越多，有些 part 可能只包含几行或几个 block。

当 LSM part 太多时——无论内存里还是磁盘上——每次查询都需要扫描并合并所有这些 part 才能返回结果。这会随着时间推移拖慢系统。

为了防止这种情况，vmstorage 依赖两个过程：flushing 与 merging。

- **Flushing**：把所有 in-memory part 移到磁盘上的 small part。这是我们见到的第二次 flush（第一次把数据从 raw-row shards 移到 in-memory part）。
- **Merging**：合并 part 以形成更高效的存储，正如刚才提到的。这并不意味着所有 small part 都会变成 big part；有些 small part 可能只是合并成稍大一些的 small part。

每隔 5 秒（`-inmemoryDataFlushInterval`），vmstorage 会把它的 in-memory part flush 到基于磁盘的 part。

在这个过程中，它会合并这些 part、flush 它们，并确保最近写入的数据不会丢失，即使 vmstorage 崩溃——不管是 OOM 错误、`SIGKILL`，还是别的什么原因。话虽如此，在 flush 发生之前总有一个很小的时间窗口，数据可能丢失。

### Merge 过程

与 flushing 不同，merging 不按固定时间表运行。它基于「因果」关系工作。

例如，当 in-memory part 被 flush 到磁盘上的 small part 时，small part 的数量会增长。这时 vmstorage 会为该 partition 中的 small part 触发 merge 过程，寻找机会把它们合并成更大的 part。

基本上，当任何类型的 part 开始堆积时，系统就会介入，只合并这些 part。

*「所以 small part 比 in-memory part 大，big part 又比 small part 大？」*

因为名字的关系，很容易这么想，但这并不完全正确。

small part 可能比 in-memory part 大，也可能不。同样，small part 可能比 big part 小，也可能不。这完全取决于 **merge 的时机**以及当时的可用资源（内存和磁盘空间）。这意味着，两份相同的 part 集合在不同时间合并，可能得到不同的 part 类型，因为当时可用的资源不同。

举例来说，如果某次 merge 时系统的空闲内存比另一次少，它可能创建 big part 而不是 small part，以避免使用有限的内存。但有些规则给出了大致指引：

- small part 最大到 10 MB（假设磁盘空间不是问题）。
- big part 最大可到剩余磁盘空间 / 4 左右，但不超过 1 TB。

提示：有用的 metric

- 每种 part 类型当前有多少行：`vm_blocks{type="storage/*"}`（例如 `"storage/inmemory"`、`"storage/small"`、`"storage/big"`）。
- 每种 part 类型当前有多少 block：`vm_blocks{type="storage/*"}`。
- 内存中 part 的总大小：`vm_data_size_bytes{type="storage/*"}`。
- 每种 part 类型已经完成了多少次 merge：`vm_merges_total{type="storage/*"}`。
- 每种 part 类型当前有多少 merge 正在进行：`vm_active_merges{type="storage/*"}`。

但等一下，vmstorage 怎么知道该合并哪些 part？如果它不停合并所有 part，最后不就只剩一个 in-memory part、一个 small part 和一个 big part 了吗？

*算法比下面解释的要稍微复杂一些，但思路足够了。*

vmstorage 在 partition 中维护一个同类型 part 的列表，并根据所谓的「**merge multiplier**」决定合并哪些 part——这是衡量这次合并是否值得做的指标。

merge multiplier 是**输出 part 的总大小**与**被合并的最大 part 的大小**之比（total / largest part）。

如果合并输出：

- **显著大于**被合并的最大 part，说明这次合并高效地把多个较小的 part 组合成了一个更大、更紧凑的单元。
- **只是略大于**被合并的最大 part，那么把新 part 写到磁盘的代价就不划算。你写的数据量和原 part 差不多，但总 part 数量没有减少多少。

下图示意 merge multiplier 为 3 时的合并场景：

```
   场景 A：值得合并（multiplier > 3）
   ┌────┐┌────┐┌────┐        ┌────────────────┐
   │ 4MB││ 4MB││ 2MB│  ──▶   │     10MB       │   10 / 4 = 2.5
   └────┘└────┘└────┘        └────────────────┘   （3 个变 1 个）

   场景 B：不值得合并（multiplier ≈ 1）
   ┌──────────┐┌──┐┌──┐      ┌──────────────┐
   │   9MB    ││1MB││1MB│ ──▶ │    11MB      │   11 / 9 ≈ 1.2
   └──────────┘└──┘└──┘      └──────────────┘   （写满一遍，没省几个）
```

假设 merge multiplier 是 3，意味着合并后的输出应该是最大输入 part 的 3 倍。大多数时候，vmstorage 的 merge multiplier 设为 7.5，一次最多合并 15 个 part。

merge 发生时，vmstorage 同时执行 deduplication。

### Deduplication

deduplication 是识别并移除那些几乎相同、但记录时间略有差异的数据点的过程。

这通常发生在两个（或更多）系统为冗余或可靠性目的监控同一个 metric，并把数据发送到同一个存储时。虽然数据的值和 label 完全相同，但它们的时间戳可能相差几毫秒或几秒。

deduplication 通过只保留每个重复数据点的一个版本来解决这个问题：

下图示意 deduplication 在时间分块内过滤数据：

```
   合并前（同一 TSID，时间戳有微小差异）
   t=100ms   v=5   ← 副本 A
   t=105ms   v=5   ← 副本 B
   t=200ms   v=7   ← 副本 A
   t=203ms   v=7   ← 副本 B

   合并后（每个 dedup 窗口只留一个）
   t=100ms   v=5
   t=200ms   v=7
```

*这张图并不完全等同于 VictoriaMetrics 实际的 deduplication 行为，但能让你很好地理解这个思路。*

默认情况下，deduplication 是关闭的。要启用它，需要用 `-dedup.minScrapeInterval` 配置 deduplication 窗口。配置得当的话，deduplication 能显著降低磁盘占用，同时提升查询速度与效率。

提示：有用的 metric

merge 过程中被 deduplicate 的 sample 数量：`vm_deduplicated_samples_total`。

有意思的是，deduplication 有时能起到类似 downsampling 的作用，因为两者都会减少给定时间段内存储的数据量。

如果你在做实时更新之类的事情（比如交易系统的 K 线），多个 sample 具有相同时间戳但值随时间更新，最好把这条 time series 排除在 deduplication 之外，因为它总是会选择最大的那个值。

*「如果我改了 deduplication 窗口会怎样？」*

每个 part 都有一个 header，记录它被合并时的 deduplication 窗口。VictoriaMetrics 用一个专职的 worker，叫做「**Deduplication Watcher**」，来盯着所有 partition 和 part。每小时（加一点随机性），它会检查你设置的 deduplication 窗口是否大于 part header 中记录的那个。如果更大，系统就会对这些 part 应用更新后的 deduplication 设置。

在幕后，它会为目标 partition 中的所有 part 触发一次 merge。这个 merge 过程会应用新的 deduplication 设置。

值得注意的是，当前 partition（当月）的数据不会被这一变更追溯性地 deduplicate。但任何新进来的数据都会立即遵循新的 deduplication 窗口。

## Retention、空闲磁盘空间保护与 downsampling

我们并不想永远保留所有 metric，对吧？这是相当常见的需求，VictoriaMetrics 用 **retention 策略**把它变简单了。

你可以用 `-retentionPeriod` 设置决定数据在磁盘上保留多久。默认是 1 个月（不过最低可以设到 1 天，最高可以设到 100 年）。任何从 vminsert 发来、落在 retention 期之外的 sample 都会被立即丢弃。还有一个每分钟运行一次的 retention watcher，用来清理旧的 part 和 partition。

下图示意旧 partition 在 retention 窗口之后被淘汰：

```
   时间轴 ──────────────────────────────────────────────────────▶
   [ 2 月 ][ 3 月 ][ 4 月 ][ 5 月 ][ 6 月(当前) ]
     ▲        ▲       ▲       ▲       ▲
     │        │       │       │       └─ 当前 partition，持续写入
     │        │       │       └───────── retention 窗口内，保留
     │        │       └───────────────── retention 窗口内，保留
     │        └───────────────────────── 超出窗口 → 整个 partition 删除
     └────────────────────────────────── 超出窗口 → 删除
```

话虽如此，要记住每个 part 包含很多 sample，只要 part 里哪怕有一个 sample 落在 retention 期内，整个 part 就会留下来。所以有些旧数据可能比你预期停留得更久，直到整个 part 都超出 retention 窗口。

警告：在运行时修改 retention 策略要小心。

这里有一个[已知问题 #7609：修改 -retentionPeriod 可能导致之前的 indexDB 被提前删除](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/7609)。

### Retention 过滤器与 downsampling（企业版）

如果你用的是[企业版](https://victoriametrics.com/products/enterprise/)，retention 过滤器能带来更多灵活性。它们让你根据 label 等条件，为特定类型的数据定义保留期。

```
-retentionFilter='{team="juniors"}:3d' -retentionFilter='{env=~"dev|staging"}:30d' -retentionPeriod=1y
```

举例来说：

- 带 `team="juniors"` label 的数据可以保留 3 天。
- 带 `env=~"dev|staging"` label 的数据可以保留 30 天。
- 其他所有数据保留 1 年。

这让你能非常精细地控制特定数据切片留存多久。

接着是 downsampling，它是管理大量历史数据的救星。旧数据被查询的频率不如近期数据高，所以永远保存每一个 sample 并不现实。downsampling 通过为旧数据在每个时间区间内只保留一个 sample，来减少存储的 sample 数量。

```
-downsampling.period=30d:5m
```

在这个例子里：

- 超过 30 天的数据，系统只保留每 5 分钟区间内的最后一个 sample，其余丢弃。
- 超过 180 天的数据，系统只保留每小时区间内的最后一个 sample。

你可以组合这些规则实现多级 downsampling，随着数据变老应用不同的粒度。除此之外，你甚至可以用过滤器为特定 time series 设置 downsampling，就像 retention 过滤器那样：

```
-downsampling.period='{__name__=~"(node|process)_.*"}:30d:1m'
```

这段配置告诉 VictoriaMetrics：把超过 30 天的数据点降采样到一分钟粒度，但只对名字以 `node_` 或 `process_` 前缀开头的 time series 生效。

### 空闲磁盘空间 watcher：只读模式

前面我们提到，当磁盘空间不足时，vmstorage 会进入只读模式，停止接收来自 vminsert 的新 time series。

这项保护由一个叫做「free disk space watcher」的 worker 管理。它的职责是盯着可用磁盘空间，一旦情况太紧张就自动把 vmstorage 切到只读模式。

多少算磁盘空间不足？

默认阈值为 10 MB（`-storage.minFreeDiskSpaceBytes`）。watcher 每秒在存储路径上检查一次磁盘空间。

如果可用磁盘空间低于这个阈值，vmstorage 会切换到只读模式并输出警告信息。在这个状态下，它继续服务读查询——比如搜索 metric 或选择数据，但停止接受新的数据写入。任何从 vminsert 发来的数据仍会收到 acknowledgment，但不会被存储。

提示：有用的 metric

vmstorage 是否处于只读模式：`vm_storage_is_read_only{}`

一旦释放出足够的磁盘空间（高于阈值），watcher 会自动把 vmstorage 切回读写模式。这时它会通知所有相关组件恢复正常运作，新的数据写入又开始流入。

## 附赠：partition 是如何组织的

这一节会深入一些技术细节。就当是给那些好奇系统底层如何运作的读者的附赠内容。

我们的数据被组织成 block。每个 block 包含许多同一 TSID 的行（最多 8,192 行）。用下面的图回顾一下：

下图示意 LSM part 包含多个 block：

```
   ┌────────────────────────── part ────────────────────────────┐
   │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
   │  │ block(TSID=A)│ │ block(TSID=A)│ │ block(TSID=B)│  …     │
   │  │ ≤8192 rows   │ │ ≤8192 rows   │ │ ≤8192 rows   │        │
   │  └──────────────┘ └──────────────┘ └──────────────┘        │
   └────────────────────────────────────────────────────────────┘
```

在一个 partition 内，你会看到 in-memory part、small part 和 big part。它们的存储方式完全相同：列式（columnar）格式。

这意味着我们不会把一个 block 存成单条记录，而是把 value、timestamp 和 TSID **拆分到不同文件中**。

下图示意 part 被组织成列式数据文件：

```
        part 目录
   ┌────────────────────────────────────────────────────┐
   │  index.bin        block 头：TSID/行数/数据边界        │
   │  metaindex.bin    index.bin 每行的边界与首个 TSID     │
   │  timestamps.bin   所有 block 的 timestamps 列       │
   │  values.bin       所有 block 的 values 列           │
   └────────────────────────────────────────────────────┘

   逻辑视图:                物理视图（列式）:
   block = [ (ts,v) … ]     timestamps.bin: ts ts ts ts …
                            values.bin:     v  v  v  v  …
```

这种列式方案能带来更好的压缩和更快的查找，因为每种类型的数据都可以按其特性来处理。

具体来说，`values.bin` 和 `timestamps.bin` 的每个「单元格」代表一个 block 的数据，而每个 block 包含同一 TSID 的许多行。但我们怎么知道这些文件中每个 block 的边界呢？

原来每个 block 都有一个 header 来描述它，包括该 block 的 `TSID`、block 中有多少行，以及该 block 在 `values.bin` 和 `timestamps.bin` 中的边界。这些 header 存在 `index.bin` 里。`index.bin` 的一行对应许多 block。

下图示意 block header 把 index 与数据 block 连接起来：

```
   metaindex.bin
   ┌─────────────────────────────────────────────┐
   │ row 边界 / 每行 block 数 / 首个 block 的 TSID │
   └───────────────────┬─────────────────────────┘
                       │ 定位
                       ▼
   index.bin
   ┌─────────────────────────────────────────────┐
   │ block hdr: TSID, rows, offset in values.bin │
   │ block hdr: …                                │
   └───────────┬─────────────────────┬───────────┘
               │ offset              │ offset
               ▼                     ▼
   values.bin  [ block data ][ block data ] …
   timestamps.bin [ block data ][ block data ] …
```

但同样，我们怎么知道 `index.bin` 中每一行（block 数组）的边界呢？这就轮到 `metaindex.bin` 出场了。它包含每个 `index.bin` 行里有多少 block、该行在 `index.bin` 中的 offset，以及该行第一个 block 的 `TSID`。当 vmstorage 打开一个 part 时，它只把 `metaindex.bin` 加载进内存，然后用它找到所需 metric 的正确位置。

下面是一个 big part 在目录中的样子示例，附带文件大小作为参考：

```
total 641M   
-rw-r--r--    1 root     root       12.4M Oct 21 15:11 index.bin
-rw-r--r--    1 root     root       29.7K Oct 21 15:11 metaindex.bin
-rw-r--r--    1 root     root       24.7M Oct 21 15:11 timestamps.bin
-rw-r--r--    1 root     root      604.0M Oct 21 15:11 values.bin
```

大小差异相当大，但有明显的规律。每个文件服务于特定目的，并使用不同的压缩策略来优化存储。`values.bin` 总是最大的，因为它保存原始 metric 值。其次通常是 `timestamps.bin`，然后是 `index.bin`。最后，我们加载进内存的文件是 `metaindex.bin`，它要小得多。

下一篇：[当 metric 遇上 **vminsert**：一段数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)

## 保持联系

作者的写作风格强调清晰与简洁。我们不用复杂的教科书式定义，而是用易于理解的方式解释概念，即使它并不总是与学术上的严谨完全一致。

如果你发现任何过时的内容，或者有问题想问，别客气，随时联系我。可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

## 我们是谁

如果你想监控服务、跟踪指标、了解各项表现，不妨看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**、省成本的方式来守护你的基础设施。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- small part 最大到 10 MB（假设磁盘空间不是问题）
- 超过 30 天的数据，系统只保留每 5 分钟区间内的最后一个 sample，其余丢弃
- 默认是 1 个月（不过最低可以设到 1 天，最高可以设到 100 年）

**行文脉络**

- 数据是如何写入磁盘的
- Retention、空闲磁盘空间保护与 downsampling
- 附赠：partition 是如何组织的
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
