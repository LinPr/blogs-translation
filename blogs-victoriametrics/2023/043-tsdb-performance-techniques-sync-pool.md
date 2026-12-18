# 时间序列数据库的性能优化技巧：用 sync.Pool 优化 CPU 密集型操作

> 原文标题：Performance optimization techniques in time series databases: sync.Pool for CPU-bound operations
> 原文链接：https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/
> 发布日期：2023-12-08

---


## 核心要点

- 举例来说，某个抓取目标可能只暴露 100 个指标，另一个则可能暴露 10,000 个
- 如果你对性能感兴趣，强烈推荐 VictoriaMetrics：扩展到每秒 1 亿个指标——这是我们 CTO 在 2022 年的一场技术细节密集的演讲
- 缓存池的最大容量被限制为 2^18 字节，因为我们发现：缓存超过该上限的缓冲区，其 RAM 成本并不值得省下的那点重建开销
- 这能大幅减少「从池取对象」与「归还对象」之间的上下文切换，避免对象窃取，并减少总体分配的对象数量，进一步缓解垃圾回收器的压力
- 在内部实现上，VictoriaMetrics 大量使用 Go 标准库自带的 sync.Pool

## 导读

本文另有[演讲录像](https://www.youtube.com/watch?v=NdjuW98ep_w&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)与[幻灯片](https://docs.google.com/presentation/d/1hquMVEwuefqCefPI-A1YulitQvCaib1MVXUao9DzHxQ/edit)。

---

**目录**

时间序列数据库的性能优化技巧：

- [字符串驻留（strings interning）](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/)；
- [函数缓存](https://victoriametrics.com/blog/tsdb-performance-techniques-functions-caching/)；
- [限制 CPU 密集型负载的并发度](https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/)；
- 用 sync.Pool 优化 CPU 密集型操作（你在这里）。

---

在内部实现上，VictoriaMetrics 大量使用 Go 标准库自带的 [sync.Pool](https://pkg.go.dev/sync#Pool)。`sync.Pool` 用于存放临时的、可互换的对象以便复用，从而减轻[垃圾回收器](https://tip.golang.org/doc/gc-guide)的压力。如果你熟悉[空闲链表（free list）](https://en.wikipedia.org/wiki/Free_list)，可以把 `sync.Pool` 理解为一种让你以线程安全的方式实现它的数据结构。

`sync.Pool` 的一个典型用武之地是复用 [bytes.Buffer](https://pkg.go.dev/bytes#Buffer) 对象。`bytes.Buffer` 非常适合「读入一些原始数据、临时存放在内存里」的场景。例如，VictoriaMetrics 在从数据库解压数据时、在解析 scrape 得到的指标元数据时，都大量使用 `bytes.Buffer`。

需要强调的是，`bytes.Buffer` 不过是「一段已分配的内存 + 若干容量与可用性记录」。它们只是临时辅助对象，一个 `bytes.Buffer` 可以轻易被另一个替换——它们是可互换的（fungible）。

为了避免不必要的 `bytes.Buffer` 分配、并减轻垃圾回收器的压力，VictoriaMetrics 内部有一个数据结构，用 `sync.Pool` 维护已分配 `bytes.Buffer` 对象的生命周期：

```
type ByteBufferPool struct {
    p sync.Pool
}

func (bbp *ByteBufferPool) Get() *ByteBuffer {
    bbv := bbp.p.Get()
    if bbv == nil {
        return &ByteBuffer{}
    }
    return bbv.(*ByteBuffer)
}

func (bbp *ByteBufferPool) Put(bb *ByteBuffer) {
    bb.Reset()
    bbp.p.Put(bb)
}
```

上面的代码定义了 `ByteBufferPool` 类型，内部含一个用于存放 `bytes.Buffer` 对象的 `sync.Pool`。它为该类型定义了两个方法：

- `Get`：要么从池中返回一个 `bytes.Buffer`，要么分配并返回一个新对象。
- `Put`：重置一个 `bytes.Buffer` 后把它放回池中，以便之后通过 `Get` 复用。

`ByteBufferPool` 在 VictoriaMetrics 代码库中被大量使用，显著减少了需要执行的新分配次数。不过，以这种方式使用 `sync.Pool` 时有几点需要注意。

### 对象窃取（object stealing）

在内部，`sync.Pool` 是借助[每处理器（per-processor）的本地池](https://cs.opensource.google/go/go/+/refs/tags/go1.21.5:src/sync/pool.go;l=52)实现的。当某个 goroutine 被[调度](https://go.dev/src/runtime/proc.go)到与特定处理器绑定的特定线程上运行、并尝试从池中获取对象时，`sync.Pool` 会先查当前处理器的本地池。若在那里找不到对象，它会尝试从另一个处理器的池中「窃取」。由于需要跨 CPU 同步，从别的池窃取对象是有代价的。若窃取不到，就分配一个新对象。

由于存在这些本地池，使用 `sync.Pool` 的理想场景是**在同一 goroutine 内**获取并释放对象，这样对象就会归属于该 goroutine 所在处理器对应的本地池。
这能大幅减少「从池取对象」与「归还对象」之间的上下文切换，避免对象窃取，并减少总体分配的对象数量，进一步缓解垃圾回收器的压力。

一个不那么理想但仍可行的 `sync.Pool` 用法是：对象在任一时刻只由一个 goroutine 同步处理。例如，对象在一个 goroutine 中从池取得，然后交给另一个 goroutine 使用，用完再归还到池中。

同步处理的麻烦在于：不同 goroutine 被调度到不同线程的概率更高，这意味着对象可能从某个处理器的本地池取出、却归还到另一个处理器的池中。这会提高 `sync.Pool` 需要窃取对象的概率，从而降低性能。

### I/O 密集型任务

在 I/O 密集型任务中用 `sync.Pool` 复用对象，效率远不如在 CPU 密集型任务中复用。

I/O 可能缓慢且零星发生，意味着一次 I/O 操作耗时的随机性很高。这会导致 `Get` 与 `Put` 的调用次数失衡，对象复用效果不佳：

- 如果 I/O 操作挂起，`sync.Pool` 中的对象就只能干占内存；
- 当 I/O 操作终于返回结果时，`sync.Pool` 中的对象可能已被垃圾回收器清除，于是又要重新分配。

### `ByteBufferPool` 用法示例

VictoriaMetrics 使用 `ByteBufferPool` 的一个场景是解压已存储的数据。解压是 CPU 密集型操作，会分配一些临时内存，因此非常适合用 `ByteBufferPool`。下面的代码展示了在解压过程中使用 `ByteBufferPool` 的方式：

```
bb := bbPool.Get() // acquire buffer from pool
// perform decompressing in acquired buffer 
bb.B, err = DecompressZSTD(bb.B[:0], src) 
if err != nil {
    return nil, fmt.Errorf("cannot decompress: %w", err)
}
// unmarshal from temporary buffer to destination buffer
dst, err = unmarshalInt64NearestDelta(dst, bb.B)
bbPool.Put(bb) // release buffer to the pool, so it can be reused
```

上面的代码从 `ByteBufferPool` 类型的 `bbPool` 中取一个 `bytes.Buffer`，然后解压一个已从磁盘读出的数据块，并把结果放入取到的 `bytes.Buffer`。注意「已从磁盘读出」这一点很重要，因为它使解压操作完全是 CPU 密集型的，从而保持 `Get` 与 `Put` 调用之间的平衡。

解压完成后，代码把结果写入目标 `dst`，并把缓冲区归还到池中以便复用。切记不要返回 `bb` 或保存对它的引用——一旦归还到池中，它随时可能被另一个 goroutine 取得并修改。

### 分级（leveled）的 `bytes.Buffer` 池

到此为止，本文的例子都假设所有 `bytes.Buffer` 彼此可互换。技术上说这没错，但现实中的缓冲区尺寸差异很大。如果只需要少量内存的代码从池中得到一个大缓冲区，反之亦然，就会造成内存使用低效。

举例来说，某个抓取目标可能只暴露 100 个指标，另一个则可能暴露 10,000 个。负责抓取每个目标的 `vmagent` goroutine 需要的缓冲区大小并不相同。在上面的 `ByteBufferPool` 实现中，调用方无法控制拿到的缓冲区大小。于是抓取 goroutine 可能取到比所需更小的缓冲区，再花额外时间扩容。这会让池中的小缓冲区逐渐被大缓冲区取代，抬高整体内存占用。

你可以通过把 `ByteBufferPool` 拆成多个层级（level 或 bucket）来提升效率。

[](https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/buckets.gif)对象按大小归入不同 bucket 的示例

每个层级覆盖一段不同的缓冲区大小范围，请求方可以按预期需求申请特定大小。

```
// pools contains pools for byte slices of various capacities.
//
// pools[0] is for capacities from 0 to 8
// pools[1] is for capacities from 9 to 16
// pools[2] is for capacities from 17 to 32
// ...
// pools[n] is for capacities from 2^(n+2)+1 to 2^(n+3)
//
// Limit the maximum capacity to 2^18, since there are no performance benefits
// in caching byte slices with bigger capacities.
var pools [17]sync.Pool
```

上面的代码片段展示了这些层级在 VictoriaMetrics 的 [leveledbytebufferpool 包](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/lib/leveledbytebufferpool/pool.go)中如何表示。缓存池的最大容量被限制为 `2^18` 字节，因为我们发现：缓存超过该上限的缓冲区，其 RAM 成本[并不值得](https://github.com/VictoriaMetrics/VictoriaMetrics/commit/c14dafce43be1f8811323a13186be3d7b5a1ab70)省下的那点重建开销。

为缓冲区池加上层级后，`Get` 方法需要传入预期大小，这样池才能返回尺寸合适的缓冲区。下面看它在 `vmagent` 抓取示例中的用法：

```
func (sw *scrapeWork) scrape() {
    body := leveledbytebufferpool.Get(sw.previousResponseBodyLength)
    body.B = sw.ReadData(body.B[:0])
    sw.processScrapedData(body)
    leveledbytebufferpool.Put(body)
}
```

上面的代码根据上一次请求该抓取目标所需的大小来取缓冲区。一个抓取目标暴露的指标数量在每次 scrape 之间变化不大，所以这是一个不错的尺寸猜测。`Put` 的签名没有变化，因为函数自己就能算出缓冲区有多大。

从取到还的完整生命周期，可以这样概括：

```
   goroutine A（scrape work）             sync.Pool（每处理器本地池）
   ┌────────────────────────┐            ┌──────────────────────────┐
   │ Get(prevLen)           │───────────▶│ 按容量档位挑一个 buffer   │
   │                        │◀───────────│ 无可用则新分配            │
   │ DecompressZSTD(bb.B)   │            │                          │
   │  （纯 CPU 工作）        │            │                          │
   │ unmarshal → dst        │            │                          │
   │ Put(bb)  ← Reset 后归还 │───────────▶│ 回到同一本地池，等待复用  │
   └────────────────────────┘            └──────────────────────────┘

   ★ 关键：Get 与 Put 在同一 goroutine 内完成 → 不跨 CPU 窃取
   ✗ 若中间夹着慢 I/O → Get/Put 失衡，池中对象占内存或被 GC 清掉
```

> 💡 **译注**：`sync.Pool` 里的对象**不保证存活**——GC 在每次垃圾回收时可能清空池中的对象（尤其是新版本 Go 会在两次 GC 之间清空本地池）。因此它只适合缓存「丢了也能重建」的临时对象，绝不能用来做连接池、对象唯一性保证或需要确定生命周期的资源管理。VictoriaMetrics 把它用在 `bytes.Buffer` 这类可随时重建的缓冲区上，正是这个原因。

### 结论与其他资源

优化永远因场景而异，但我希望这一系列文章为你提供了更多可用于优化自己应用的工具。如果本文让你对时间序列数据库以及我们在 VictoriaMetrics 所做的工作产生了兴趣，欢迎访问我们的 [GitHub 组织](https://github.com/VictoriaMetrics/)。我们所有代码都自豪地开源，并欢迎贡献。

如果你对性能感兴趣，强烈推荐 [VictoriaMetrics：扩展到每秒 1 亿个指标](https://www.youtube.com/watch?v=xfed9_Q0_qU)——这是我们 CTO 在 2022 年的一场技术细节密集的演讲。你也可以在[这个 YouTube 播放列表](https://www.youtube.com/playlist?list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)中看到更多 VictoriaMetrics 团队成员的分享。

本文最初是 GopherCon Europe 2023 上的一场演讲。你可以在 YouTube 上[观看演讲](https://www.youtube.com/watch?v=NdjuW98ep_w)，或阅读[幻灯片](https://docs.google.com/presentation/d/1hquMVEwuefqCefPI-A1YulitQvCaib1MVXUao9DzHxQ/edit#slide=id.g2519af6abde_0_48)。

- [performance](https://victoriametrics.com/blog/tags/performance/)
- [go](https://victoriametrics.com/blog/tags/go/)

---

## 总结

**关键结论**

- 举例来说，某个抓取目标可能只暴露 100 个指标，另一个则可能暴露 10,000 个
- 如果你对性能感兴趣，强烈推荐 VictoriaMetrics：扩展到每秒 1 亿个指标——这是我们 CTO 在 2022 年的一场技术细节密集的演讲
- 缓存池的最大容量被限制为 2^18 字节，因为我们发现：缓存超过该上限的缓冲区，其 RAM 成本并不值得省下的那点重建开销

*（本段由正文结构与核心要点自动整理。）*
