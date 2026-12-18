# 我们正在让 Prometheus 用更少内存、重启更快

> 原文标题：We’re making Prometheus use less memory and restart faster
> 原文链接：https://grafana.com/blog/were-making-prometheus-use-less-memory-and-restart-faster/
> 发布日期：2020-10-16

---

## 核心要点

- Prometheus **v2.19.0** 引入的「把 head block 的完整 chunk 从磁盘 memory-map」特性，可将内存占用降低最多 **40%**，同时缩短重启时间。
- 原理是把 chunk 定期刷到磁盘、只在需要时载入内存；chunk 已在磁盘上，WAL 重放时就能跳过大量 sample。
- 第二项特性仍在开发中（PR #7229）：**关机时把剩余内存中的数据快照落盘**，启动时用快照 + mmap 的 chunk 恢复状态，完全跳过 WAL。
- 由于 WAL replay 是重启过程中最慢的一环，跳过它能把重启时间「降低一个很大的倍数」。
- 两项特性是作者 KubeCon + CloudNativeCon EU 演讲 *Make Prometheus Use Less Memory and Restart Faster* 的核心内容；快照特性细节仍可能变动。

## 导读

这篇短文回答一个运维上很实际的问题：Prometheus 重启为什么那么慢、内存为什么那么高，官方在做什么。答案是 TSDB 的两处改动——已经落地的 head chunk memory-mapping，和还在开发中的关机快照。前者省内存也顺带省重启时间，后者直接把最慢的 WAL replay 整段跳过。读完你能判断该不该为这两项特性调整 Prometheus 版本或重启策略，也能理解为什么「重启慢」的根因不在加载索引，而在重放 WAL。

---

几个月前，我写过[把 head block 的完整 chunk 从磁盘 memory-map](https://grafana.com/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/?pg=were-making-prometheus-use-less-memory-and-restart-faster&plcmt=in-text) 这件事。该特性在 Prometheus v2.19.0 中引入，降低了内存占用和重启时间。

此外，还有另一个 [Prometheus](https://grafana.com/oss/prometheus/?pg=were-making-prometheus-use-less-memory-and-restart-faster&plcmt=in-text) 特性正在开发中：[在关机时快照内存中的数据以加快重启](https://github.com/prometheus/prometheus/pull/7229)。它预计能把重启时间削减一个很大的倍数。

这两项特性构成了我在 KubeCon + CloudNativeCon EU 演讲的核心内容，题目就叫 *Make Prometheus Use Less Memory and Restart Faster*。想了解更多就去看演讲吧！

下面是这两项特性的简要回顾：

> 把 head block 的完整 chunk 从磁盘 memory-map，会定期把 chunk 卸载到磁盘，只在需要时才载入内存——因此有效降低了内存占用。而由于 chunk 已经在磁盘上，我们在重放时可以跳过 WAL 中的大量 sample，从而缩短重启时间。如果你想知道这个特性更底层的细节，可以看看[这篇博文](https://ganeshvernekar.com/blog/prometheus-tsdb-mmapping-head-chunks-from-disk/)。

在 memory mapping 之后，我们内存里还剩一些数据。借助快照（snapshotting），我们在关机期间把这部分残留的内存数据转储到磁盘。启动时，我们可以用这份快照加上 memory-mapped 的 chunk 恢复内存中的状态，同时完全跳过 WAL。这能把重启时间降低一个很大的倍数，因为 WAL replay 是重启中最慢的部分。

![重启路径的演进：v2.19.0 让 head chunk 常驻磁盘、按需映射，已有 chunk 覆盖的 sample 不再重放；快照特性进一步把剩余内存状态落盘，使 WAL 重放被整段跳过。](/images/posts/grafana/523-were-making-prometheus-use-less-memory-and-restart-faster/01-restart-path.svg)

这项工作仍在进行中，一些细节可能会变。特性一旦合入，我们就会写博客介绍，所以别忘了回来看看更新！

> 💡 **译注**：Prometheus 的 head block 是内存中最新那一段尚未压缩成持久 block 的时间序列数据，chunk 则是 TSDB 里真正存放 sample 的压缩单元。传统实现要等 head block 攒够 2 小时或被 compaction 落盘，才写入持久 block，这期间数据的唯一保障是 WAL——所以重启时必须逐条重放 WAL 才能重建 head，写得多、重启就慢。memory mapping 的意义在于让 chunk 提前有一个磁盘副本：既然数据已经在磁盘上按 chunk 组织好了，重启时就不必再从 WAL 里一条条重放覆盖它的那部分 sample，只需把文件映射回内存。而快照补上的是「还没刷成 chunk 的那部分」——两者合起来才能完全绕开 WAL，这也是为什么必须两个特性都到位收益才最大。

---

## 总结

- **省内存和快重启是同一件事的两面**：mmap 让 chunk 不再常驻内存（最多省 40%），同时因为 chunk 在磁盘上而减少了 WAL 重放量，两个收益一起来。
- **v2.19.0 已经可用，快照还没到**：前者可以直接升级获得；后者（PR #7229）仍在开发，细节可能变动，别提前按它做容量规划。
- **重启慢的根因是 WAL replay，不是索引加载**：理解这一点才能判断为什么快照 + mmap 能带来数量级的改善，而不是几十个百分点。
- **注意前置条件**：快照只在**正常关机**时产生；崩溃或 `kill -9` 之后仍然要回退到 WAL 重放，所以它不会让 WAL 变得可以丢弃。
- 一句话：Prometheus 正在把「重启必须重放 WAL」这条铁律改成「磁盘上已有状态，直接映射回来」。
