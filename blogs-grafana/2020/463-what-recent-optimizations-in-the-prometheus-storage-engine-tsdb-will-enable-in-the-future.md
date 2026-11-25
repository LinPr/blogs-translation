# Prometheus 存储引擎 TSDB 近期的优化，将为未来打开什么

> 原文标题：What recent optimizations in the Prometheus storage engine, TSDB, will enable in the future
> 原文链接：https://grafana.com/blog/what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future/
> 发布日期：2020-07-28

---

## 核心要点

- 过去一年 TSDB 把内存占用压到不足原来的一半，并把重启时间缩短一半以上；head block 内存 chunk 的 memory-mapping 在其中起了关键作用（v2.19.0 单这一项就降低最多 40% 内存）。
- 一个 chunk 是 120 个样本的压缩包；mmap 之后 chunk 一写满就刷盘、内存里只留引用，因此每个 series 内存中最多只有 1 个 chunk。
- 正是 mmap 让「关闭时对内存 chunk 做快照」变得可行，两者叠加预计能把整轮重启时间再降 80% 以上。
- 批量导入数据长期缺工具，社区已就方案达成共识：支持 OpenMetrics 与一种明确定义的 CSV 格式，由 Bartek Plotka 牵头实现。
- 更远的规划包括重做 histogram、重新引入多种 chunk 编码（2.x 只用 Gorilla 压缩），以及靠 streaming index/chunks 实现常量内存与秒级 compaction。
- 目前样本值只用 float64，支持 int64/uint64 要靠多编码方案顺带解决。

## 导读

这是 PromCon Online 2020 上「TSDB: A Year in Review」演讲的补充长文，回答的是「TSDB 这一年到底改了什么，这些改动又解锁了什么」。前半部分是可验证的已完成项：内存减半、重启加速、mmap 与快照的因果关系；后半部分是作者对未来的推演：histogram 重做、多 chunk 编码、常量内存。读完之后你会理解一个关键设计杠杆——把内存里的 chunk 挪到磁盘并用 mmap 引用，既省内存，又让快照式重启成为可能；也会清楚哪些是已经落地的优化，哪些还只是「可以考虑」。

---

在最近的 [PromCon Online](https://promcon.io/2020-online/talks/tsdb--year-in-review/) 上，我回顾了 [Prometheus](/oss/prometheus/?pg=what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future&plcmt=in-text) 存储引擎 TSDB 这一领域的进展。这篇博客会复述演讲的一部分，并进一步谈谈这些发展将让我们在未来做到什么。演讲里已经包含了一些近未来的特性，而本文会往更远处看。

原文此处嵌入了演讲视频（PromCon Online 2020 的议题页）。

## 现状与近未来

TSDB 本来就已经优化得不错了——至少我们当时是这么认为的。过去一年在这块做了大量工作，包括通过一系列已加载 block 的改进以及 [head chunk 的 memory-mapping](/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/?pg=what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future&plcmt=in-text) 把内存占用降到不足原来的一半，并把重启时间缩短一半以上。我们由此意识到，仍然有很大的改进空间。

一项工作会引出另一项，有时是复用同一个思路，有时是让另一个想法变得可实现。

以[缩小 postings offset table 占用的内存](https://github.com/prometheus/prometheus/pull/6418/)为例。类似的概念被用到别处，就带来了[已加载 block 中 symbols 占用内存](https://github.com/prometheus/prometheus/pull/6461)的下降。这一项尤其有用，因为随着时间推移、数据保留期变长，Prometheus 原本会为 block 消耗越来越多的内存。有了这些优化，现在不再有这类问题。

沿着同一个主题继续：[为更快重启而对内存 chunk 做快照](https://github.com/prometheus/prometheus/pull/7229)，如果没有「把内存 chunk memory-map 到磁盘」这个前提，本来会是低效的。一个 chunk 是某个 series 上 120 个样本的压缩包。有了 memory-mapping，每个 chunk 一写满就会被刷到磁盘，内存里只保留一个引用，需要时再通过它访问 chunk，内存占用因此下降。由于这减少了内存中的 chunk 数量（即每个 series 只有 1 个 chunk），关闭时对内存数据做快照就高效得多，于是我们决定把它加进去。这必然能把整轮重启的周转时间再降低 80% 甚至更多。

{{< figure src="/images/posts/grafana/463-what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future/01-mmap-compare.svg"
    caption="mmap 同时改善内存与重启两条曲线：chunk 写满即落盘、内存只留引用，关停快照搬运的数据量随之塌缩。" >}}

> 💡 **译注**：为什么是 mmap，而不是「把 chunk 读成字节数组缓存起来」？因为后者实实在在占堆内存，还要被 GC 反复扫描；而 mmap 把数据留在内核的 page cache 里，进程地址空间只是一个映射，Go 的堆大小（和 GC 停顿）与实际数据量解耦。这对 Prometheus 尤其关键——它的内存大头从来不是元数据结构，而正是这些 chunk 数据本身。

另一个重要话题是缺少批量导入数据的工具。没错，你没听错。虽然[这项工作](https://github.com/prometheus/prometheus/pull/5887)由 [Dipack Panjabi](https://github.com/dipack95) 在一年前启动，期间也迭代了很多次，但我们直到最近的 dev summit 才就「如何支持批量导入」以及「支持哪些格式」达成共识。Prometheus 维护者 [Bartek Plotka](https://github.com/bwplotka) [已经接手](https://github.com/prometheus/prometheus/pull/7586)把工具做完，它将支持 [OpenMetrics](https://openmetrics.io/) 和一种明确定义的 CSV 格式。

你能看出这里的趋势：TSDB 的工作正在全速推进，没有放缓的迹象。随着 TSDB 在优化和特性上积累了势头，我们开始做更多实验。「为更快重启而对内存 chunk 做快照」就是一个例子。

## 更远的未来

现在我们往更远处看，看看 TSDB 所有可能的成长方向。

**Histogram。** 虽然 Prometheus 支持 histogram，但离「好用」还差得远。每个 bucket 的代价太高，用户必须提前仔细挑选合适的 bucket 布局。即便如此，分位数估算的精度也常常不够，而按某些 label 维度切分 histogram 又会迅速变得昂贵到不可接受。由于 [Björn Rabenstein](https://github.com/beorn7/) 最喜欢的话题就是 histogram，他正在制定一份大幅改进 Prometheus histogram 的总体方案。

说到 chunk 编码，Prometheus 1.x 支持过多种针对不同数据模式定制的编码。到了 Prometheus 2.x，所有编码都被移除，只运行在多种 [Facebook Gorilla 压缩](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf)之上。既然一种压缩方式不可能对所有数据模式都最优，那么现在该开始在 Prometheus 2.x 里试验更多 chunk 编码了。虽然这一点还没有与社区或 Prometheus 团队广泛讨论过，但确实在考虑之中。chunk 编码会打开一整套磁盘空间优化的空间，并进而传导到查询优化。有意思的是，[Ben Kochie](https://github.com/superq) 提到过要支持 int64/uint64 的样本值（TSDB 目前只用 float64），而支持多种 chunk 编码会让这件事变得容易。

再往未来走一点，如何？

让 TSDB 使用常量内存怎么样？让 compaction 在几秒内完成怎么样？

常量内存是有技术路径的：例如 head block 增长到某个 X MB 之后就做 compaction。但在现有的 compaction 与索引方式下这不可行——合并多个 block 时，需要从头重新计算整个索引。如果我们有 streaming index 和 streaming chunks，那么合并两个 block 就简单到像把两个索引文件和两个 chunk 文件拼接起来，几乎不需要计算。但这件事并不像看起来那么简单，需要一些研究。这是未来可以考虑去攻的方向。

{{< figure src="/images/posts/grafana/463-what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future/02-streaming-index.svg"
    caption="常量内存的瓶颈在索引结构：静态索引逼着 compaction 重算整个索引，streaming index 才让「拼文件」式合并成立。" >}}

> 💡 **译注**：这里的关键矛盾在索引而不是数据本身。现在的索引是「按 block 建好后一次性算完」的静态结构，所以 block 是不可变的，合并时只能把两段索引读出来重新排一遍，代价随 block 大小上升。而「常量内存」要求任何时候都能就地追加和合并，这只有在索引本身可增量写入（streaming）时才成立。换句话说，前面那些优化是在现有结构里省资源，而这一条要动的是结构本身——所以作者把它放在「需要研究」而不是「下一步就做」。

## 结语

过去一年取得的改进只是开始，TSDB 以及整个 Prometheus 还有更多东西要来。在 PromCon Online 之前，Prometheus 团队开了一次 dev summit，Richard "RichiH" Hartmann [写了博客记录讨论与决定的内容](/blog/2020/07/23/the-future-of-prometheus-and-its-ecosystem/?pg=what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future&plcmt=in-text)。所以在不远的将来，我们会有其他各种增强和特性可以分享。

我还会在 [KubeCon EU (Virtual) 2020](https://kccnceu20.sched.com/event/Zeih/make-prometheus-use-less-memory-and-restart-faster-ganesh-vernekar-grafana-labs) 上讲「把内存 chunk memory-map 到磁盘」以及「为更快重启而对 chunk 做快照」这两个话题，记得来听！

## 总结

- **省内存和加速重启是同一件事的两面**：mmap 把写满的 chunk 移出内存，既降低了常驻内存，也让关闭快照不再需要搬运大量 chunk，所以两项优化能叠加出 80% 以上的重启时间下降。
- **数字要看清口径**：40% 是 v2.19.0 中 mmap 单这一项的效果，内存「减半」是整个年度多项改进的合计，重启时间的「一半以上」也是年度口径，不能互相套用。
- **批量导入还没做完**：2020 年时只到「格式已达成共识（OpenMetrics + 一种 CSV）、有人牵头」的阶段，别把它当作已经可用的功能。
- **histogram 与多编码都还是计划**：文中所有「未来」项目（histogram 重做、多 chunk 编码、int64/uint64 样本、常量内存、秒级 compaction）都不是当时的既有能力。
- **常量内存的真正门槛在索引**：只要 compaction 还需要重建整个索引，就没法做到常量内存；streaming index 是前提，而不是可选优化。
- 一句话：这一年的 TSDB 是在既有结构里挤出性能，下一阶段要动的是结构本身。
