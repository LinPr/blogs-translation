# Loki 的 GA 之路：查询优化（一）

> 原文标题：Loki’s Path to GA: Query Optimization, Part One
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-query-optimization-part-one/
> 发布日期：2019-08-16

---

## 核心要点

- Loki 的 chunk 完全压缩后约 2.1 MB，可装 10 万行以上日志，一次查询可能涉及 1 万个 chunk（约 10 亿行），因此「怎么取、怎么解压」直接决定 CPU 与内存开销。
- 优化必须先有 `go test -bench` 基准，再用 `-benchmem -memprofile -cpuprofile` 拿到 pprof 轨迹；没有参照系的优化等于盲改。
- Go 默认在内存翻倍时触发 GC（`GOGC=100`），所以在**同一 goroutine 内**反复分配 2 KB 对象、而堆只有 20 KB 时，前 10 次调用都不会触发回收。
- 用 `sync.Pool` 复用 gzip reader 与 line buffer；变长行缓冲改用 Prometheus 的 pool——按容量分桶存 `[]byte`，2,000 字节的行能命中 1000–2000 桶并被复用。
- LogQL 的行过滤原来先把 `[]byte` 转成 string 再做正则，转换产生了一次往往会被丢弃的拷贝；改用 `regexp.Match` 直接接受 `[]byte` 后减少了这部分分配。
- 降低分配速率只是第一步，内存仍然高企说明存在泄漏：最终定位到某个 iterator 持有已处理 chunk 的引用没有释放。

## 导读

这是「Loki 走向 GA」系列里查询优化专题的第一篇，回答一个很具体的问题：Loki 在处理大 chunk 时，CPU 和内存到底被什么吃掉了，以及怎么用 Go 生态的标准工具把它找出来。作者给出的结论是，问题主要不在算法，而在两处——每处理一个 chunk 都新建 gzip reader 与行缓冲造成的海量小对象分配，以及 iterator 悄悄持有已处理 chunk 导致的泄漏。读完你会拿到一条可复用的排查路径：先立基准、再用 pprof 看 `alloc_objects`、用对象池消掉热点、最后用 `inuse_space` 追泄漏。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)为用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在为实现这一目标而开发关键特性。接下来几周，我们会陆续介绍其中一些。本篇是关于查询优化工作的多篇系列文章中的第一篇。

### 前言

Loki 把日志数据存放在我们称为 "chunk" 的东西里。完全压缩后，一个 Loki chunk 大约 2.1 MB，可以包含 10 万行以上的日志。chunk 按时间以及它所持有的 [Prometheus](https://grafana.com/oss/prometheus/) 标签的哈希做索引。要在不消耗过多资源的前提下完成这些 chunk 的拉取、过滤与处理是很有挑战的，因为一次查询可能涉及超过 1 万个 chunk（也就是 10 亿行）。

本文会介绍我们在加载与处理这些日志 chunk 时，为改善 Loki 的 CPU 与内存占用所做的改动和采用的技术。整个优化过程中我们大量使用了 pprof 工具和 Go benchmark。我推荐 Shopify 的 Julia Evans 写的[这篇 pprof 入门](https://jvns.ca/blog/2017/09/24/profiling-go-with-pprof/)，以及 Go 团队成员 Dave Cheney 关于[如何写好 Go benchmark](https://dave.cheney.net/2013/06/30/how-to-write-benchmarks-in-go)的文章。Julia 很好地解释了 pprof 到底是如何对内存做 profiler 的，当你试图理解应用行为时，这一点至关重要（而且对 Go 来说尤为特殊）。

## 与 Go 垃圾回收器打交道

在深入我们做过的优化之前，从高层视角了解 Go 垃圾回收器的工作方式会很有帮助。

来自[运行时文档](https://golang.org/pkg/runtime/#hdr-Environment_Variables)：

> 当「上一次回收之后新分配的数据」与「存活数据」的比值达到这个百分比时，就会触发一次垃圾回收。

这意味着默认情况下，每当内存规模翻倍，GC 就会启动一次回收。你可以通过调低 `GOGC` 环境变量来加快 GC 节奏，甚至用 `GOGC=off` 把它关掉。这在排查内存问题、以及用 `GODEBUG=gctraces=1` 查看 GC 轨迹时都很有用。

垃圾回收会寻找已分配但未使用的内存，先标记、再清扫。内存不会立刻归还给系统（这个过程非常慢），而是准备好被后续分配复用。

记住这些之后，应用内存占用过高只有两个原因：内存泄漏——要么是变量被一直持有，要么是 goroutine 泄漏，通常后者更常见；或者在很短的时间内发生了过多的分配。

在 Loki 里这两种情况我们都遇到了。下面谈谈怎么发现它们、怎么解决它们。

### 如何定位与解决

在寻找改进点之前，你永远应该先建立一个 Go 测试基准。这样你不会迷路，也有一个参照物。它还能在你尝试优化代码时提供更快的反馈回路。Go benchmark 的好处是，它同时会给你 CPU 和内存的 pprof 轨迹。

```
go test ./pkg/storage/ -bench=.  -benchmem -memprofile memprofile.out -cpuprofile cpuprofile.out
```

然后你可以很方便地用 go tool 打开这些轨迹：

```
go tool pprof -http :8080  memprofile.out
```

下图是这篇文章反复用到的工作回路——先立基准、再采样、再改、再回到同一个基准复测：

![每一轮优化都以同一个 benchmark 为参照物，改完必须复测，否则无法判断收益是否真实。](/images/posts/grafana/243-lokis-path-to-ga-query-optimization-part-one/01-loop.svg)

### Benchmark

在 Loki 里我们[建立了一个基准](https://github.com/grafana/loki/blob/master/pkg/storage/store_test.go#L83)，它会遍历 2 GB 的 chunk，每隔一毫秒检查一次堆大小，并在堆增长时打印出来。

你可以用 pprof 的 `alloc_space` 和 `alloc_object` 内存轨迹快速找出谁在分配内存，然后从分配率最高的地方开始削减。在 Loki 里我们发现，为每个 chunk 新建一个 gzip reader 和一个行缓冲，会分配大量对象。

这张图是 `alloc_object` 的 top 视图示例（`go tool pprof -http :8080 -sample_index=alloc_objects memprofile.out`）。分配最多的是我们 buffered iterator 的 `Next` 函数。

### 对象池

幸运的是 Go 有[对象池](https://golang.org/pkg/sync/#Pool)的概念，它帮助复用已分配的对象而不必一直持有那块内存。这对于避免「快到跑在垃圾回收前面」的密集分配非常有用。

举例来说，如果你有一个函数会分配 2 KB，而当前堆大小是 20 KB，那么只有在你调用这个函数 10 次之后，垃圾回收才会触发——即使这些调用都发生在同一个 goroutine 里。而现实中，使用这个函数时我们在任意时刻只需要 2 KB。别被误导以为对象池能保证你只占用 2 KB。它确实会显著减少分配次数，但由于池里的对象随时可能被垃圾回收（弱引用），它仍可能多次分配。

对象池还能提升 CPU 性能，因为分配本身是昂贵的操作。

给 gzip 压缩[加上对象池](https://github.com/grafana/loki/pull/713/files#diff-9b1da03231fc01f384df20501761f561)确实有帮助。不过对于行缓冲，我们还得再往前走一步。

由于行长度是可变的，我们需要一个能处理可变字节数的池。这时我们用上了 [Prometheus 的 pool](https://github.com/prometheus/prometheus/blob/master/pkg/pool/pool.go#L23)，它对这个场景非常合适。它按容量分桶存储 `[]byte`，效率更高：如果一行非常大——比如 10,000 字节——它不会落进任何桶，因此用完之后就被丢弃；而如果一行是 2,000 字节，它会落进 1000 到 2000 的桶，之后任何长度落在该桶区间内的行都能复用它。

> 💡 **译注**：这里的关键是「弱引用」这三个字。`sync.Pool` 不保证 Put 进去的对象一定还在——每次 GC 都可能清空池子，所以它优化的是「分配次数」而不是「峰值内存」，也不能当成缓存来用。Prometheus 的 pool 进一步按容量分桶，是为了让不同大小的缓冲各自复用，避免一个巨大的 slice 占据池子后把小块需求全都拖成扩容拷贝。

在查看 `alloc_object` 的 top 函数时，你可以选中某一项并切到 `source` 视图，看到你代码里总分配的细节。

我们就是这样发现：用 LogQL 通过正则过滤行时，大量分配被白白浪费了。Go 的 regex 包最常被用在[处理字符串](https://golang.org/pkg/regexp/#MatchString)的场景，但在我们这里，行缓冲是 `[]byte`。把这个缓冲转成 string 会产生一次拷贝，而如果正则不匹配，这份拷贝最终会被丢掉。后来发现还有另一个方法：[接受 `[]byte`](https://golang.org/pkg/regexp/#Match)，它帮我们减少了不必要的分配。

我个人喜欢用火焰图，因为它能给你一个快速的整体视图。这是优化之后的火焰图。可以清楚看到，现在绝大部分分配空间都来自拉取 chunk。

降低内存流量（随时间累积的分配量）是第一步，但我们仍然看到内存使用很高——这说明我们很可能在泄漏内存。

### 查找内存泄漏

用 [pprof goroutine profile](https://golang.org/doc/diagnostics.html#profiling) 找 goroutine 泄漏很容易，但要找「因为代码写错而被持有住」的内存则是另一回事。

`inuse_object` 和 `inuse_space` 这两条 pprof 轨迹通过采样分配时的调用栈，展示正在使用中的内存，正如 Go 运行时文档所解释的：

> Profile 是一组调用栈的集合，展示导致某一类事件（例如分配）发生的调用序列。各个包可以创建和维护自己的 profile；最常见的用途是跟踪那些必须显式关闭的资源，例如文件或网络连接。

这意味着你知道这块内存是谁分配的、并且它仍在使用中，但你不知道此刻是谁在用它。**这是 Go 内存 profile 的一个普遍缺陷，也很容易看错。请记住：在图视图里，每个节点代表的是「由当前函数分配、并且仍在某处被使用」的内存。**

再补充一些来自 [Go pprof 文档](https://golang.org/pkg/runtime/pprof/#Profile)的信息：

> 堆 profile 报告的是最近一次完成的垃圾回收时的统计；它会略去较新的分配，以避免让 profile 从存活数据偏向垃圾数据。如果完全没有发生过垃圾回收，堆 profile 会报告所有已知分配。这个例外主要对未启用垃圾回收运行的程序有帮助，通常用于调试目的。

这个略显含糊的定义让人很难理解内存是如何随时间被持有的：分配 profile 不会告诉你，如果某次分配发生在采样范围之外，那块内存是否还在使用；而且如上所述，它可能完全忽略较新的分配。遗憾的是这里没有银弹。你只能通过读代码、打断点、尝试新东西、反复迭代，去回溯那些分配。这正是为什么在干草堆（也就是代码库）里找针时，你需要一个快速的反馈回路。

最终我们发现，[我们的某个 iterator 一直在持有已处理 chunk 的内存](https://github.com/grafana/loki/pull/713/files#diff-b2f3512576b5e1ebb14517a5c9deccadL24)。

所有这些优化，包括我们的 benchmark，都可以在[这个 PR](https://github.com/grafana/loki/pull/713) 里看到。

在第二篇和第三篇里，我们会讨论 iterator、摄取的数据保留、label 查询，以及接下来的计划。

## 更多关于 Loki

在其他博文里，我们介绍了 Loki 的几个关键特性，包括[loki-canary 对日志缺失的早期发现](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)，以及用 [pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 给非结构化日志加上结构。欢迎回来查看更多[关于 Loki 的内容](https://grafana.com/categories/loki/)。

## 总结

- 优化的顺序是「先立基准，再采样，再改」，pprof 只是放大镜，benchmark 才是判断收益的尺子；`-benchmem` 必须和 `-memprofile` 一起开。
- Go 的 GC 按内存翻倍的节奏触发，短时间内的密集小对象分配会跑在回收前面，这才是「内存不高但 GC 压力大」的常见来源。
- 对象池能压分配次数，但池内对象是弱引用，随时可能被回收，所以它不降低峰值内存，也不能当缓存。
- 变长缓冲要按容量分桶复用，否则大 slice 会长期霸占池子，小需求反而被迫扩容。
- 先把 `[]byte` 转 string 再做正则，是典型的隐形拷贝；能用 `regexp.Match` 就别用 `MatchString`。
- `inuse_space` 能告诉你是谁分配的、还在用，但不告诉你是谁在用——追泄漏只能靠读代码加快速复测。
