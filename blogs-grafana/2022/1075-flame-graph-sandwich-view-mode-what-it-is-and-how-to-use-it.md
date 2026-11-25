# 火焰图 sandwich view 模式：是什么，怎么用

> 原文标题：Flame graph sandwich view mode: what it is and how to use it
> 原文链接：https://grafana.com/blog/flame-graph-sandwich-view-mode-what-it-is-and-how-to-use-it/
> 发布日期：2022-12-14

---

## 核心要点

- 标准火焰图只能回答「哪个函数占的宽度最大」，回答不了「这个函数花的时间是它自己消耗的，还是它调用的子函数消耗的」。sandwich view 就是为了补上这一刀。
- 它把目标函数拆成两半来看：**Callers**（调用它的父函数，即所有到达它的路径）和 **Callees**（它调用的子函数），中间夹着目标函数本身——三明治由此得名。
- 由此可以区分两类优化机会：一种像 `rideshare/car.OrderCar`，宽度大、但只出现在单条调用路径上，是标准视图容易发现的；另一种像 `Time.Since()`，宽度小、却在几乎每条路径的尾部反复出现，只有 sandwich view 才能暴露。
- 由 Jamie Wong 在 [Speedscope](https://jamie-wong.com/post/speedscope/) 项目中推广，该模式现已成为火焰图工具的通用交互。
- 使用方法：在 Pyroscope UI 或 [flamegraph.com](https://flamegraph.com/) 上传火焰图，点击新工具栏上的 sandwich view 图标，再选中任意函数即可展开它的上下游。

## 导读

火焰图最常被用来找优化点，但它的默认形态有个盲区：横向宽度把「函数自身耗时」和「它调用的子函数耗时」合在一起计算，于是高频出现的小函数会被埋掉。sandwich view 把视线从「最宽的那块」切换到「某个函数的上下游全景」，让你看清一次调用是被谁触发的、又花在了哪里。这篇文章用 `rideshare/car.OrderCar` 和 `Time.Since()` 这对典型对比说明两种视图各自能发现什么，并给出在 Pyroscope 和 flamegraph.com 里的操作入口。

---

> *本文最初发表于 [pyroscope.io](http://pyroscope.io)。Grafana Labs 已于 2023 年收购 Pyroscope。*

## 什么是 sandwich view？

Sandwich view 是一种查看火焰图的模式，由 [Jamie Wong](https://jamie-wong.com/) 在 [Speedscope 项目](https://jamie-wong.com/post/speedscope/#:~:text=MIT%20licensed.-,What%20can%20it%20do%3F,-speedscope%20is%20broken)中推广开来。它的原理其实不复杂：典型的火焰图按函数拆解资源占用，但你很难看出「时间究竟花在这个函数自己身上，还是花在它调用的那些函数上」。sandwich view 通过把火焰图切成两段来解决这个问题：

- **Callers**：调用该函数的那些函数（它的「父级」）
- **Callees**：该函数调用的那些函数（它的「子级」）

{{< figure src="/images/posts/grafana/1075-flame-graph-sandwich-view-mode-what-it-is-and-how-to-use-it/01-sandwich-structure.svg"
    caption="sandwich view 的三段结构：中间的聚焦函数是被观察对象，向上看是聚合后的全部调用来源，向下看是它自己调用的子函数；两者相减剩下的才是函数自身的开销。" >}}

> 💡 **译注**：为什么必须把 callers 单独拎出来？因为同一个函数可能从几十条路径被调用，标准火焰图里这些路径分散在不同的横向位置上，你得来回扫视才能拼出全貌。sandwich view 做的是「按被调函数反查调用方」——把所有指向该函数的边聚合成一张父级列表，等价于在调用图上做一次反向聚合。这也是它比标准视图更适合排查「基础设施函数被高频调用」这类问题的原因：小函数的问题不在单次耗时，而在调用次数。

## 用标准火焰图模式发现性能问题

火焰图最典型的用途就是找可优化的地方。使用标准火焰图时，最常见的工作流是先找出宽度最大的函数节点，再看它调用了哪些函数，判断其中有没有唾手可得的优化空间。例如在下图的火焰图中，`rideshare/car.OrderCar` 是宽度最大的函数，因此很适合作为寻找优化机会的起点。

## 用 sandwich view 火焰图模式发现性能问题

不过你也会注意到，`Time.Since()` 在几乎所有路径的末端都频繁出现。

sandwich view 能帮你把注意力集中到这类函数上，进而判断哪一种更容易优化：

- `Time.Since()`：**宽度较短**的节点，但通过 sandwich view 可以发现它被大量代码路径频繁调用。
- `rideshare/car.OrderCar`：**宽度较长**的节点，但通过标准火焰图视图可以发现它只在单条代码路径中被少量调用。

这组对比本身就是结论：前者优化的收益来自「调用次数 × 单次成本」，后者来自「单次调用里的那段热点」。

## 如何对火焰图使用 sandwich view

如果你想试试，直接打开你的 Pyroscope UI，或者把火焰图上传到 [flamegraph.com](https://flamegraph.com/)，然后在新版火焰图工具栏里点 sandwich view 图标。

接着选中一个函数，就能看到它的 callers 和 callees。我们后续还规划了更多视图模式，敬请期待——也欢迎告诉我们你想看到什么。

---

## 总结

- **解决的是一类特定的盲区**：标准火焰图回答「谁最宽」，sandwich view 回答「这个函数的时间从哪来、往哪去」。高频小函数的问题只有后者看得出来。
- **两类优化机会对应两种视图**：单路径热点（`rideshare/car.OrderCar`）用标准视图找；跨路径高频调用（`Time.Since()`）用 sandwich view 找。
- **self 时间的算法**：聚焦函数的总宽度减去各 callee 宽度之和，剩下的差值才是它自身的开销——这是判断「是我的代码慢还是我依赖的东西慢」的依据。
- **使用门槛很低**：Pyroscope UI 和 flamegraph.com 上都已内置，工具栏图标一键切换，不需要重新采集数据。
- **注意适用边界**：sandwich view 依赖调用栈的完整性，语言级 profiler 的栈还原完整时效果最好；栈被截断或内联优化严重的场景，callers 列表会不完整，结论要打折看。
