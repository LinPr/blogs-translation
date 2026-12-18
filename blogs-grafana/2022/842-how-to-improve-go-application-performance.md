# 如何提升 Go 应用的性能

> 原文标题：How to improve Go application performance
> 原文链接：https://grafana.com/blog/how-to-improve-go-application-performance/
> 发布日期：2022-01-25

---

## 核心要点

- 一个真实案例：约 1000 个剖析目标、每天 **1 TB** 原始剖析数据跑在 pull 模式下，Pyroscope server 出现性能退化，而 push 模式在同样流量下没问题。
- 架构差异是根因方向：push 模式把 pprof → 内部格式的转码分散到每个目标进程，pull 模式把转码搬到服务端，负载集中到单点。
- 自剖析显示热点竟是 `FindFunction` 和 `FindLocation` 两个「看起来很便宜」的函数，它们内部用的是 `sort.Search` 二分查找。
- 优化一（哈希表缓存）收效有限，只是把二分的成本换成了 map 查找的成本。
- 优化二才解决问题：pprof 的 `function`/`location` 数组 ID 从 1 开始连续递增，于是用 `ID - 1` 直接下标取对象，彻底消除了查找——开销归零。

## 导读

这篇文章的价值不在「Go 怎么优化」，而在于它演示了一个容易忽略的因果链：一次架构改动（把转码从客户端搬到服务端）造成了负载集中，进而把一个「理论最优」的算法（二分查找）变成了瓶颈。作者用 Pyroscope 剖析 Pyroscope 自己，先做了缓存这种「看起来对」的优化并发现收效甚微，最后靠回头看 pprof 的规格才发现数组 ID 是连续递增的，下标访问就能 O(1) 直接命中。读完你既能学到这个具体的 pprof 技巧，也能得到一个更通用的教训：算法复杂度最优不等于实际最快，先看数据分布再选结构。

---

> *本文最初发布于 [pyroscope.io](http://pyroscope.io)。Grafana Labs 于 2023 年收购了 Pyroscope。*

最近我们发布了一个新特性，用户可以用**pull 模式**运行 Pyroscope。它允许你从应用中拉取剖析数据，并且有多种发现机制，因此可以轻松地与 Kubernetes 之类的系统集成，用最少的配置就开始剖析你的所有 pod。

对 Pyroscope 来说，push 和 pull 两种模式的区别如下：

- **Push 模式**：从应用侧向 Pyroscope server 发送一个携带剖析数据的 `POST` 请求，并返回一个简单响应。
- **Pull 模式**：Pyroscope 向目标（在配置文件中指定）发送 `GET` 请求，目标在响应中返回剖析数据。

![两种模式的关键差异不是「谁发起请求」，而是 pprof 转码发生在哪一侧：push 摊到 N 个目标，pull 收敛到 1 个 server。](/images/posts/grafana/842-how-to-improve-go-application-performance/01-push-vs-pull.svg)

pull 模式的一大好处是可以生成有意义的标签。例如，在 Kubernetes 工作流中，你可以用常见的元数据字段给剖面打标签：

- **pod_name**：pod 的名称
- **container_name**：容器的名称
- **namespace**：pod 所在的 namespace
- **service_name**：服务的名称

然后使用 Pyroscope 的查询语言 [FlameQL](https://grafana.com/docs/pyroscope/latest/?pg=how-to-improve-go-application-performance&plcmt=in-text)，你就可以按这些标签在时间轴上过滤剖面，看应用把时间主要花在了哪里。

早期有一位用户用 pull 模式运行 Pyroscope，拥有大约一千个剖析目标、每天约 **1 TB 原始剖析数据**，但他们的 Pyroscope server 出现了一些性能问题。

这让我们很意外，因为在 push 模式下，我们见过 Pyroscope 处理同等规模的流量而没有问题。因此我们怀疑，性能问题与 push 模式和 pull 模式之间某个关键的架构差异有关。

`pprof` 是一种表示剖析数据的好格式，但在存储剖析数据时，它并不是最优格式。所以我们把 `pprof` 转码成我们为[自研存储引擎](https://grafana.com/docs/pyroscope/latest/?pg=how-to-improve-go-application-performance&plcmt=in-text)优化过的内部格式。

- **Push 模式**：在 push 模式下，pprof 转码在每个剖析目标上完成，所以负载分散到了许多目标上。
- **Pull 模式**：在 pull 模式下，我们把 pprof 转码移到了服务端，所以负载只分散到一个目标上。

因此，我们立刻怀疑这次性能退化可能与拉取服务端的负载增加有关。

## 用剖析来发现 Go 中的性能问题

Pyroscope server 是用 Golang 写的，并且它持续地剖析自己。所以当这类问题出现时，我们通常能很快找到它们。

在这张截图里，你可以看到占用大量时间的两个函数是 `FindFunction` 和 `FindLocation`。当 Pyroscope 把 pprof 剖面转码成内部火焰图格式时，这两个函数会作为该过程的一部分被调用。然而，如此简单的函数消耗这么多 CPU 时间，看起来有点可疑。

为了理解「找到」`Location` 和 `Function` 需要哪些元素，我们查了一下 pprof 对象的结构：

注意 `location` 和 `function` 字段实际上是数组，分别包含 locations 和 functions。这些数组中的对象通过 `ID` 标识。

`FindFunction` 和 `FindLocation` 两个函数几乎完全一样，它们都在各自的数组中按 `ID` 搜索对象。

```go
func FindFunction(x *Profile, fid uint64) (*Function, bool) {
    // 这个 sort.Search 调用就是昂贵的那部分
    idx := sort.Search(len(x.Function), func(i int) bool {
        return x.Function[i].Id >= fid
    })
    if idx < len(x.Function) {
        if f := x.Function[idx]; f.Id == fid {
            return f, true
        }
    }
    return nil, false
}
```

如果你再仔细看这些函数，会发现它们其实已经相当优化了——它们用了 `sort.Search`，也就是 Golang 对[二分查找算法](https://en.wikipedia.org/wiki/Binary_search)的实现。我们最初*假设*二分查找在这里是最快的，因为它通常是「在有序数组中查找元素」最快的方式。

然而，看火焰图就能发现，这正是拖慢整个系统的瓶颈。

## 性能优化 #1：把数据缓存到哈希表

在第一次尝试修复问题时，我们试了缓存。与其每次需要查找函数时都做二分查找，我们把数据缓存进一个哈希表。

这确实带来了一点性能提升，但我们只是把一种相对昂贵的操作（二分查找：绿色）换成了另一种（map 查找：红色）——CPU 占用略少一点，但仍然昂贵。

## 性能优化 #2：消除对二分查找的需求

正如我前面提到的，`function` 和 `location` 数组中的对象是按 `ID` 排序的。再仔细检查后，我们发现这些数组不仅有序，而且 ID 从 1 开始、按连续数字递增（`1`、`2`、`3`、`4`、`5`）。所以如果你想取 ID 为 10 的对象，去看位置 9 上的对象就行了。

因此，尽管我们最初认为二分查找是在各自数组中查找 `functions` 和 `locations` 最快的方式，结果却证明我们完全可以消除查找——只要用对象的 `ID - 1` 作为下标去引用即可。

这使得 `FindFunction` 和 `FindLocation` 带来的性能开销被彻底移除。

> 💡 **译注**：这个技巧能成立的前提是 pprof 规格里那个隐含约束——`Function` / `Location` 数组是稠密且 ID 连续的。为什么值得强调？因为它把「O(log n) 的查找」变成了「O(1) 的寻址」，并且省掉了所有比较与分支预测失败的开销；在每次转码都要查成千上万次的路径上，这点常数差异会被放大成整个 server 的吞吐差异。代价是不能依赖这个假设去处理外部任意 pprof 文件——现实中的剖面可能 ID 稀疏，所以生产实现仍需兜底。

## 剖析一个 profiler 会发生什么？

事后看来，我们大概应该*先*去看 pprof 对象的规格，而不是一开始就假设二分查找是查找对象的最佳方式。但在我们开始剖析自己的代码之前，我们甚至不会想到要去查规格。

这就是软件开发的本性：随着时间推移复杂度不断上升，越来越多的性能问题会悄悄潜入代码库。

不过，启用持续剖析之后，你就能发现代码中的这些性能问题，并理解代码的哪些部分在消耗最多资源。

如果你想了解更多关于如何上手 Pyroscope、找到自己代码瓶颈的内容，请查看 [Pyroscope 文档](https://grafana.com/docs/pyroscope/latest/?pg=how-to-improve-go-application-performance&plcmt=in-text)。

---

## 总结

- 先建立「谁承担成本」的模型，再谈优化：pull 模式把转码从 N 个目标收敛到 1 个 server，这是所有后续问题的源头，也是判断「要不要优化服务端」的依据。
- 二分查找在理论上是「有序数组查找最优解」，但当数据本身满足更强的约束（ID 连续稠密）时，直接下标寻址能让查找成本趋近于零——先把数据分布搞清楚，再挑数据结构。
- 哈希表缓存是典型的「看起来对」的优化：它没有消除工作量，只是把成本换了个形态。当火焰图上出现新热点替代旧热点时，说明优化方向而非实现有问题。
- 用 profiler 剖析 profiler 完全合法，而且往往是唯一可行的路径——先有火焰图指出 `FindFunction`，才有人去翻 pprof 规格。
- 通用教训：复杂度最优 ≠ 实际最快；在热路径上被调用上百万次的「简单函数」值得单独看一眼。
