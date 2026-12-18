# time series 数据库中的性能优化技巧：限制并发

> 原文标题：Performance optimization techniques in time series databases: Limiting concurrency
> 原文链接：https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/
> 发布日期：2023-11-24

---


## 核心要点

- 1. processData 尝试把一个空 struct 放进 concurrencyLimitCh
- 2. processData 执行它的 CPU 密集工作
- 3. processData 通过 defer 在完成工作后从 concurrencyLimitCh 取出一个条目
- 最大的问题是它给应用引入了复杂性，可能导致意外的死锁或低效的资源利用
- 另一种做法是实现一道闸门，worker 必须先通过它才能运行

## 导读

本篇博客也有[演讲录像](https://www.youtube.com/watch?v=NdjuW98ep_w&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)版本，配有[幻灯片](https://docs.google.com/presentation/d/1hquMVEwuefqCefPI-A1YulitQvCaib1MVXUao9DzHxQ/edit)。

---

**目录**

time series 数据库中的性能优化技巧：

- [字符串 interning](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/)；
- [函数缓存](https://victoriametrics.com/blog/tsdb-performance-techniques-functions-caching/)；
- 为 CPU-bound 负载限制并发（你在这里）。
- [用于 CPU-bound 操作的 sync.Pool](https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/)。

---

监控的本质是把服务的**状态反映在时间上**。我们监控的服务在大多数情况下会存在相当长的时间，而我们以固定间隔采集它们的 metric。因此，写入 time series 数据库的采集速率（写）可以是稳定且可预测的。

[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/ingestion-rate.webp)VictoriaMetrics 数据库中 metric sample 采集速率保持稳定的一个例子。

但在 Kubernetes 上，许多服务以[自动扩缩容模式](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)运行，其副本数可能随需求变化。于是 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 或 [VictoriaMetrics Single Server](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/) 需要 scrape 的 target 数量也会随之变化，在采集模式中造成波动。

[](https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/targets-number.webp)某应用 scrape target 数量的每日波动。

除了这些更可预测的波动之外，有时 time series 数据库还得能应对采集负载的巨大尖峰。例子包括有人部署了新应用、引入了新的 metric 名，或者存在一个 bug 生成了大量错误的 metric 名。

[](https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/ingestion-spike.webp)某应用采集速率出现尖峰的一个例子。

尖峰发生时，我们需要确保工作量的增加不会让数据库崩溃。尖峰往往与最需要监控的时刻重合——新应用上线与排查 bug 都受益于可靠的监控。

VictoriaMetrics 在这些情况下用来保证可靠性的一个技术是**限制并发**。限制并发对 **CPU** 与**内存**两方面都有好处：

- **CPU**——运行 VictoriaMetrics 的机器只有有限的核心数。通过限制并发，你减少了[线程](https://en.wikipedia.org/wiki/Thread_(computing))之间的竞争与上下文切换。线程之间的上下文切换开销很大，而尖峰发生时，你希望 CPU 尽可能高效地工作。
- **内存**——每个运行中的线程都会增加应用的内存开销。减少并发线程数，就减少了内存使用。

话虽如此，限制并发并非没有缺点。最大的问题是它给应用引入了复杂性，可能导致意外的死锁或低效的资源利用。

例如，某个线程可能在等待来自存储或网络的 [I/O](https://en.wikipedia.org/wiki/Input/output)。I/O 不可预测且常常伴随较大延迟。通过限制可并发运行的线程数，你增加了在等待 I/O 时 CPU 利用不足的风险。这就是为什么重要的是只**对不依赖 I/O 的 CPU 密集型负载限制并发**。

> 💡 **译注**：为什么「无限制的并发」在 Go 里是危险的？因为 Go 的 goroutine 非常廉价（初始栈只有几 KB），所以你几乎可以在没有成本的情况下启动几十万个。但**每个正在执行的 goroutine 都持有它处理的数据**——解码后的 sample、待排序的 block、查询的中间结果。当采集量突然翻 10 倍，goroutine 数也翻 10 倍，内存占用就会**线性甚至超线性地膨胀**，最终 OOM（Go 里表现为 `runtime: out of memory` 或被 cgroup OOM killer 干掉）。限制并发的本质是**把「资源消耗」与「请求数量」解耦**：无论来多少请求，同时占用资源的处理者永远不超过 N 个，超出的排队等候。所以它同时也是一种**背压（backpressure）**机制。后半句的限定同样关键——如果被限制的逻辑主要在等 I/O，那么把并发降到 CPU 数会浪费掉大量时间片，此时应该放大并发或用异步 I/O。

实现限制并发有多种方式，下面是两个例子。

### Worker pool 实现

限制应用并发量的经典做法是启动数量有限的 worker 线程，并在它们之间共享一个 channel 用于派发工作。代码可能像下面这样：

```
// Limit concurrency with number of available CPUs
var concurrencyLimit = runtime.NumCPU()

func main() {
    workCh := make(chan work, concurrencyLimit)
    for i := 0; i < concurrencyLimit; i++ {
        go func() {
            for {
                processData(<-workCh)
            }
        }()
    }
  putWorkToCh(workCh)
}
```

上面的代码先用 Go 的 runtime 库查清机器有多少 CPU。然后启动与 CPU 数相等的 worker 线程，每个都运行 `processData` 函数。它还创建了一个共享 channel `workCh`，用来在它们之间分发工作。

这种做法有效，但有几个缺点：

- **实现复杂**——这种做法需要为 worker 实现启动与停止流程。
- **额外的同步**——如果工作单元很小，那么通过 channel 分发工作的开销相对较大。

这种做法为限制并发提供了不错的方案，可能很适合你的应用。不过它值得与下面描述的基于 token 的实现做比较。

### 基于 token 的实现

另一种做法是实现一道**闸门**，worker 必须先通过它才能运行。这种方法的一种实现是创建一个缓冲区大小有限的 channel，让 worker 在运行前尝试往这个 channel 里放入一个占位值，即一个 **token**。worker 完成后再从 channel 里取走这个占位值。由于 channel 的缓冲区大小有限，同一时刻只能有有限个 worker 运行。看看下面的代码片段：

```
var concurrencyLimitCh = make(chan struct{}, runtime.NumCPU())

// This function is CPU-bound and may allocate a lot of memory.
// We limit the number of concurrent calls to limit memory
// usage under high load without sacrificing the performance.
func processData(src, dst []byte) error {
    concurrencyLimitCh <- struct{}{}
    defer func() {
        <-concurrencyLimitCh
    }()
    // heavy processing...
```

上面的代码创建了一个叫 `concurrencyLimitCh` 的 channel，其槽位数等于机器上的 CPU 数。`processData` 函数做一些 CPU 密集的处理，因此在运行前，它通过把占位值放进 channel 来**申请一个 token**。把正在发生的事情可视化为一串步骤可能更容易理解：

1. `processData` 尝试把一个空 struct 放进 `concurrencyLimitCh`。这充当它的许可 token，并且会阻塞直到有空槽位。
2. `processData` 执行它的 CPU 密集工作。
3. `processData` 通过 defer 在完成工作后从 `concurrencyLimitCh` 取出一个条目。从 channel 取出条目会释放一个槽位，让另一个 worker 能运行。

这种做法保证同时运行的 worker 不超过 `len(concurrencyLimitCh)` 个，因为每个 worker 在做任何密集工作之前都必须**占到一个槽位**。

这远比运行独立的 worker 简单，因为你不必为每个 worker 准备启动与停止例程。你的应用可以在任何工作单元到来时启动一个 worker goroutine，而 `concurrencyLimitCh` 负责完成「保证同时运行的 worker 不超过某个上限」这件难事。

下图示意两种实现的结构差异：

```
   ① Worker pool：固定 N 个常驻 worker，通过 workCh 派发
   ┌──────────────────────────────────────────────────────────────────┐
   │                                                                  │
   │    派发者                     workCh (buffered)                  │
   │   putWorkToCh ─────────▶ ┌──┬──┬──┬──┬──┐                        │
   │                          └──┴──┴──┴──┴──┘                        │
   │                              │  │  │                            │
   │              ┌───────────────┘  │  └──────────────┐             │
   │              ▼                  ▼                 ▼             │
   │        ┌──────────┐       ┌──────────┐      ┌──────────┐        │
   │        │ worker 1 │       │ worker 2 │ ...  │ worker N │        │
   │        │ 常驻循环 │       │ 常驻循环 │      │ 常驻循环 │        │
   │        └──────────┘       └──────────┘      └──────────┘        │
   │                                                                  │
   │  优点：职责清晰，worker 数恒等于 N                               │
   │  缺点：需要 start/stop 例程；小工作单元的 channel 开销占比高      │
   └──────────────────────────────────────────────────────────────────┘

   ② Token / 信号量：不设常驻 worker，用 buffered channel 当闸门
   ┌──────────────────────────────────────────────────────────────────┐
   │                                                                  │
   │   请求 请求 请求 请求 请求 请求  （可以随时创建 goroutine）      │
   │     │    │    │    │    │    │                                   │
   │     ▼    ▼    ▼    ▼    ▼    ▼                                   │
   │   ┌────────────────────────────────────┐                         │
   │   │ concurrencyLimitCh (cap = NumCPU)  │  ← 闸门                 │
   │   │  ┌──┐┌──┐┌──┐┌──┐                  │                         │
   │   │  │▣ ││▣ ││▣ ││▣ │  已占 4 / 4      │                         │
   │   │  └──┘└──┘└──┘└──┘                  │                         │
   │   └────────────────┬───────────────────┘                         │
   │                    │ 拿到 token 的才能进                          │
   │                    ▼                                             │
   │        ┌──────────────────────────┐                              │
   │        │ heavy processing ...     │                              │
   │        │ defer: <-ch  (归还 token)│                              │
   │        └──────────────────────────┘                              │
   │                                                                  │
   │  优点：无需 start/stop；代码只有 3 行                            │
   │  缺点：超出容量的请求会阻塞在发送处（这本身就是背压）            │
   └──────────────────────────────────────────────────────────────────┘

   关键不变式：同时进入 heavy processing 的 goroutine 数 ≤ cap(ch)
   ┌──────────────────────────────────────────────────────────────────┐
   │  负载尖峰 ▲▲▲▲▲  →  排队等待  →  内存占用被 cap 住，不 OOM      │
   └──────────────────────────────────────────────────────────────────┘
```

### 小结

限制并发有助于界定资源使用上限，并在负载尖峰期间保护应用不崩溃。它确保应用以最优方式不间断地处理负载，而不是把资源浪费在上下文切换上。

这种做法对 **CPU-bound 操作**效果最好，对 **I/O-bound 操作**则不太适用，因为它们涉及等待外部资源。

敬请期待本系列的新博客！

---

## 总结

**关键结论**

- 1. processData 尝试把一个空 struct 放进 concurrencyLimitCh
- 2. processData 执行它的 CPU 密集工作
- 3. processData 通过 defer 在完成工作后从 concurrencyLimitCh 取出一个条目

*（本段由正文结构与核心要点自动整理。）*
