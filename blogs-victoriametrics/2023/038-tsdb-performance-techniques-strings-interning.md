# time series 数据库中的性能优化技巧：字符串 interning

> 原文标题：Performance optimization techniques in time series databases: strings interning
> 原文链接：https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/
> 发布日期：2023-11-07

---


## 核心要点

- 这带来 3 倍的内存节省
- 对字符串 {version="go1.16.4"} 执行 string interning
- Log Structured Merge（LSM）数据结构——LSM 是考虑其实现所在存储介质的数据结构。它们有助于防止写放大，而写放大可能轻易打满哪怕最快的存储介质
- 为了避免多次存储同样的字符串，假如我们把每个唯一字符串只存一次、需要时引用它呢？
- 只要上述两种情况之一成立，sync.Map 相比使用普通 Go map 加 Mutex 或 RWMutex，都能减少锁竞争并提升应用性能

## 导读

本篇博客也有[演讲录像](https://www.youtube.com/watch?v=NdjuW98ep_w&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)版本，配有[幻灯片](https://docs.google.com/presentation/d/1hquMVEwuefqCefPI-A1YulitQvCaib1MVXUao9DzHxQ/edit)。（全文分 3 个小节展开。）

---

**目录**

time series 数据库中的性能优化技巧：

- 字符串 interning（你在这里）；
- [函数缓存](https://victoriametrics.com/blog/tsdb-performance-techniques-functions-caching/)；
- [为 CPU-bound 负载限制并发](https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/)；
- [用于 CPU-bound 操作的 sync.Pool](https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/)。

---

VictoriaMetrics 是一个用 Go 写的开源 [time series 数据库](https://en.wikipedia.org/wiki/Time_series_database)（TSDB），过去几年我有幸参与它的开发。TSDB 对性能有严苛要求，而在构建 VictoriaMetrics 的过程中我学到了不少关于优化的东西。本篇博客会分享我在 VictoriaMetrics 期间积累的一些性能技巧。如果你懂一点 Go，收获会最大，但你不需要 TSDB 背景！本篇的技巧应该适用于任何性能敏感的应用程序，其中很多也超出了 Go 的范畴。

> 💡 **译注**：**string interning**（字符串驻留 / 字符串集中化）是指：对每个出现过的字符串，只保留一份实例，其他地方都持有一个指向它的引用（在 Go 里就是 `string` 值，其底层是 `{指针, 长度}` 的组合）。它之所以在 TSDB 里特别有效，是因为 label 名字和 label 值这类元数据的**基数远小于它的出现次数**：`{version="go1.16.4"}` 这样的字符串会被成千上万个应用、每秒成千上万次地暴露出来，但它的**不同取值只有有限几种**。interning 同时省两件事：一是内存（3 份变 1 份），二是比较开销（字符串相等比较从「逐字节比较」退化为「比较指针 + 长度」，在 index 去重、series 匹配时反复执行）。注意它只对**低基数、高频重复**的字符串划算；如果字符串取值几乎不重复（例如用户 ID、trace ID），interning 的 map 本身反而会成为内存与锁竞争的负担。

## time series 数据库简介

在讨论 TSDB 的优化之前，我们先看看它是什么，以及它试图解决什么问题。本节会介绍 TSDB 的一些背景，以便把后面要讲的优化放在正确的语境里。

### Metrics

[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/what-is-a-metric.webp)一个你可能存入 TSDB 的示例 metric

在 VictoriaMetrics 中，[数据模型](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#data-model)围绕 [metric 这一概念](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#what-is-a-metric)展开。一个 metric 是对**某个值**在**某个时间点**的观测。上图展示了一个采集 Go 安装信息的示例 metric。metric 由以下几部分构成：

- `Name`——metric 的名字，描述这个 metric 测量什么。
- `Metadata`——以 label-value 对表示的、关于该 metric 的信息。
- `Value`——观测值本身。
- `Timestamp`——该观测被记录的时间。

metric 名字与其 metadata 的组合定义了一条 [time series](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#time-series)。在真实世界里，中等规模的负载就可能期望有数百万条唯一的 time series 在 TSDB 中被处理与存储。

VictoriaMetrics 提供了一个组件 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/)，即 metric 采集器。metric 采集器周期性从你的服务或其他 target 采集 time series，并把它们转发给 TSDB。采集器访问每个 target 的 `/metrics` 端点来收集它暴露的指标。例如访问 `http://service:port/metrics` 可能得到以下 time series：

```
go_gc_duration_seconds{quantile="0"} 7.3744e-05
go_gc_duration_seconds{quantile="0.25"} 0.000110502
go_gc_duration_seconds{quantile="0.5"} 0.000123689
go_gc_duration_seconds{quantile="0.75"} 0.00015938
go_gc_duration_seconds{quantile="1"} 0.004539404
go_goroutines 103
go_info{version="go1.16.4"} 1
go_memstats_alloc_bytes 1.0304216e+08
go_memstats_alloc_bytes_total 1.423416806112e+12
```

上面这些 metric 用的是「Prometheus exposition format」，一种由 [Prometheus 推广开来的](https://prometheus.io/docs/instrumenting/exposition_formats/)、对人类非常友好的优秀格式。

## 负载

优化一个应用之前，理解它的负载至关重要。如果你针对读做优化，而你的应用是写密集的，那你不会看到显著收益，甚至可能看到性能下降。

就 TSDB 而言，负载通常非常写密集。TSDB 需要处理每秒数百万次写并不罕见，而读通常要少几个数量级。看看下面两张图：

[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/ingestion-rate.webp)[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/read-rate.webp)

某套 VictoriaMetrics 安装的写负载（左）与读负载（右）对比。

**每秒采集 1700 万个 sample** 看起来可能已经很多，但这个例子还不是我们见过最大的安装。生产应用会产生大量数据！TSDB 所承受的巨大负载，是投入精力做优化的强大动力。

上面两张图里另一点值得注意的是，读非常不可预测且稀疏。写代表机器产生的一致负载，而读可能由人触发，这给负载曲线增加了一定程度的随机性。

我们怎样才能构建一个能应对如此巨大负载的系统？TSDB 的绝大部分性能来自它的写系统设计。VictoriaMetrics 在设计上遵循几条重要原则：

- [Log Structured Merge](https://en.wikipedia.org/wiki/Log-structured_merge-tree)（LSM）数据结构——LSM 是考虑其实现所在存储介质的数据结构。它们有助于防止[写放大](https://en.wikipedia.org/wiki/Write_amplification)，而写放大可能轻易打满哪怕最快的存储介质。
- [列式存储](https://en.wikipedia.org/wiki/Column-oriented_DBMS#Column-oriented_systems)——把数据的每一列单独存储，让你可以分别对它们排序与压缩，这两者都带来了[行式存储](https://en.wikipedia.org/wiki/Column-oriented_DBMS#Row-oriented_systems)所不具备的优化空间。
- 仅追加写——一般而言，TSDB 存储的数据在时间上已经发生过了，并且很可能永远不会改变。例如天气预报不太可能被回溯更新。这条原则让你能使用仅追加的数据结构。仅追加的数据结构用灵活性换取额外的写速度。

系统级设计不是大多数团队在优化自己的应用时能采用的。很可能你手上是一个已有的、并非 TSDB 的代码库，所以上面那些优化并不真正适用于你。

别担心！本文余下部分会介绍与设计无关的优化。这些是你在任何年龄、任何领域的代码库里都能用上的东西。

## 字符串 interning

从前面来看，metric metadata 由 label-value 对构成，在 VictoriaMetrics 中以**字符串**表示。这给用户很大灵活性，因为他们可以在 metadata 里表示任何东西，并随时引入新的 label 与值。然而在实践中，metadata 字符串并不会频繁变化，这在采集期间造成了大量重复。

以之前的 `go_info` metric 为例。它的 metadata 有一个 Go 版本 label-value 对。可能的 Go 版本就那么多种，而正在使用的 Go 版本不太可能经常变化。但我们每次从应用采集这个 metric 时，都需要解析它的 metadata 并在内存中分配，直到它被[垃圾回收](https://en.wikipedia.org/wiki/Garbage_collection_(computer_science))。考虑到这个 metric 可能不是由一个、而是由数千个应用暴露的，采集器就会一遍又一遍地解析并在内存中分配同样的字符串！

为了避免多次存储同样的字符串，假如我们把每个唯一字符串只存一次、需要时引用它呢？这叫做 [string interning](https://en.wikipedia.org/wiki/String_interning)，它可以节省大量内存：

[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/strings-without-interning.webp)[](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/strings-with-interning.webp)

对字符串 `{version="go1.16.4"}` 执行 string interning。

在上图中，`vmagent` 在多次 scrape 中看到相同的 metadata 字符串。左图里内存中存了三份同样的字符串，右图里内存中只存了一份。这带来 **3 倍**的内存节省。

string interning 的朴素实现使用一个 [map](https://go.dev/blog/maps)，看起来可能像下面的代码：

```
var internStringsMap = make(map[string]string)

func intern(s string) string {
     m := internStringsMap
     if v, ok := m[s]; ok {
         return v
     }
     m[s] = s
     return s
}
```

这个例子对单线程应用非常好用，但 `vmagent` 有很多线程并发处理许多 target。可以给 `intern` 函数加一把[锁](https://go.dev/tour/concurrency/9)，但这在多核系统上扩展性不好，因为访问这个 map 时很可能出现大量竞争。

跨多线程做 interning 的解决办法是用 [sync.Map](https://pkg.go.dev/sync#Map)，这是 Go 标准库内置的线程安全实现。

```
var internStringsMap  sync.Map

func intern(s string) string {
    m := &internStringsMap
    interned, _ := m.LoadOrStore(s, s)
    return interned.(string)
}
```

最棒的是 `sync.Map` 简化了我们原来的代码！它自带 `LoadOrStore` 方法，这意味着我们不再需要自己检查字符串是否已在 map 中。

`sync.Map` 针对两种用例做了优化：

- 某个给定 key 只被**写一次**，但被**读很多次**，即缓存有很高的命中率。
- 多个 goroutine 针对**不相交**的 key 集合读、写、覆盖条目，即每个 goroutine 使用不同的 key 集合。

只要上述两种情况之一成立，`sync.Map` 相比使用普通 Go `map` 加 `Mutex` 或 `RWMutex`，都能减少锁竞争并提升应用性能。

使用 `sync.Map` 时有几个「坑」你应该注意。

下图示意 interning 前后的内存布局：

```
   ① interning 之前：同一个 metadata 字符串存了 3 份
   ┌────────────────────────────────────────────────────────────────┐
   │                                                                │
   │   scrape #1 ──▶ Σ {version="go1.16.4"}  (24 B)                 │
   │   scrape #2 ──▶ Σ {version="go1.16.4"}  (24 B)  ← 逐字节相同   │
   │   scrape #3 ──▶ Σ {version="go1.16.4"}  (24 B)                 │
   │                                                                │
   │   内存占用 = 3 × 24 B = 72 B（且每个都要各自 GC）              │
   └────────────────────────────────────────────────────────────────┘

   ② interning 之后：只存 1 份，三个 scrape 共享同一引用
   ┌────────────────────────────────────────────────────────────────┐
   │        internStringsMap (sync.Map)                             │
   │        ┌────────────────────────────────┐                      │
   │        │  key "{version=\"go1.16.4\"}"  │                      │
   │        │        ▼                       │                      │
   │        │  value Σ {version="go1.16.4"}  │  (24 B，仅一份)      │
   │        └───────────────┬────────────────┘                      │
   │                        │                                       │
   │   scrape #1 ───────────┤                                       │
   │   scrape #2 ───────────┤  ← 三个引用指向同一块内存            │
   │   scrape #3 ───────────┘                                       │
   │                                                                │
   │   内存占用 = 24 B → 节省 3x                                    │
   └────────────────────────────────────────────────────────────────┘

   ③ sync.Map 的并发路径（避免单一全局锁）
   ┌────────────────────────────────────────────────────────────────┐
   │   goroutine A ──┐                                              │
   │   goroutine B ──┼──▶ LoadOrStore(key) ──▶ 命中 → 直接返回引用  │
   │   goroutine C ──┘                       └─ 未命中 → 写入一次   │
   │                                                                │
   │   读路径无锁；只有首次写入需要同步                             │
   │   ⇒ 符合「写一次、读多次」的高命中率场景                       │
   └────────────────────────────────────────────────────────────────┘
```

### map 会随时间增长

不受约束的内存增长是危险的。要防止 map 无限增长，你需要么偶尔通过删除并重建来轮换 map，么为 key 实现某种形式的存活时间（TTL）逻辑。

### 对 `intern` 的参数做健全性检查

`intern` 函数在传入普通字符串时表现很好，但除非你把接口锁死，否则最终总有人会传入可能弄坏你函数的东西。

例如在 Go 中，byte slice 是可变的。这意味着它们可能随时变化，因此不适合作为你 map 的 key。这通常是使用了「不安全的字符串转换」的情形，这是 Go 中常见的优化手段。同时，它也是最常见的 bug 来源。

### 小结

一般而言，实现 string interning 时，克隆传入函数的字符串是个好主意。这能帮你摆脱一些微妙的 bug。

VictoriaMetrics 使用 string interning 来降低解析 metric metadata 时的内存占用。它是一项强大的技术，在**读密集**且所见的潜在字符串**变体很少**的负载中效果最好。

敬请期待本系列的新博客！

---

## 总结

**关键结论**

- 这带来 3 倍的内存节省
- 对字符串 {version="go1.16.4"} 执行 string interning
- Log Structured Merge（LSM）数据结构——LSM 是考虑其实现所在存储介质的数据结构。它们有助于防止写放大，而写放大可能轻易打满哪怕最快的存储介质

**行文脉络**

- time series 数据库简介
- 负载
- 字符串 interning

*（本段由正文结构与核心要点自动整理。）*
