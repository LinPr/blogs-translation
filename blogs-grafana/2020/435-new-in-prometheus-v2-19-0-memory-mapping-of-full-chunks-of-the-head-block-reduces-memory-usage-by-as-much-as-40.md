# Prometheus v2.19.0 新特性：把 head block 的完整 chunk 内存映射到磁盘，内存占用最多降低 40%

> 原文标题：New in Prometheus v2.19.0: Memory-mapping of full chunks of the head block reduces memory usage by as much as 40%
> 原文链接：https://grafana.com/blog/new-in-prometheus-v2-19-0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/
> 发布日期：2020-06-11

---

## 核心要点

- Prometheus v2.19.0（PR #6679）把 head block 里「已写满」的 chunk 刷到磁盘并做 mmap，内存里只留文件索引和偏移。
- head block 保存最近 1–3 小时数据、每 2 小时落盘成持久 block；单个 chunk 最多 120 个样本，写满即不再修改，这正是可以挪走的前提。
- 真实 Prometheus 实例的基准测试显示内存降低 20–40%，降幅取决于序列 churn。
- 抓取间隔短、churn 低的场景收益最大；抓取间隔 ≥1 分钟时内存效果「非常有限」。
- 附带效果：WAL 重放时可跳过已被 mmap chunk 覆盖的时间段，重放时间减少 20–30%；Cortex、Thanos 等复用 Prometheus TSDB 的项目同样受益。

## 导读

这篇解释 Prometheus 2.19.0 里一项纯存储层优化：为什么在内存数据库里还能「把数据放到磁盘上」而不变慢。核心洞察是 head block 中的 chunk 一旦写满就不可变，因此完全没必要把它的字节留在堆上——刷到磁盘、mmap 回来、只在内存里记一个（文件, 偏移）指针即可。作者给出的边界同样清晰：收益与 churn、抓取间隔强相关，40% 是低 churn 下的上限，不是默认值。读完你能判断自己的 Prometheus 该不该按新数字缩减内存配额，以及为什么答案通常是「先别缩」。

---

刚刚发布的 [Prometheus v2.19.0](https://github.com/prometheus/prometheus/releases/tag/v2.19.0) 引入了一项新特性：[把 head（内存）block 中写满的 chunk 从磁盘内存映射出来](https://github.com/prometheus/prometheus/pull/6679/)，它既降低内存占用，也让重启更快。这篇博客就来讲这个特性。

## 内存映射

head block 是内嵌在 Prometheus 里的时序数据库（TSDB）的内存部分。它把最近 1–3 小时的数据存在内存中。数据每 2 小时刷一次盘，形成持久 block。在 head block 里，样本以压缩后的 chunk 形式存储；每个 chunk 最多包含 120 个样本，当我们创建新 chunk 时，旧的就被称为「已写满」（full）。

一旦某个序列切出了新 chunk，已写满的 chunk 就不会再被修改。我们利用这一点：chunk 一写满就刷到磁盘，内存里只保留对 chunk 的引用（文件索引和文件内偏移）。我们对磁盘上的文件做内存映射，这意味着需要时由操作系统把 chunk 载入内存。这样，取决于抓取间隔，大部分样本数据留在磁盘上，整体内存占用随之下降。

![head block 中 chunk 的生命周期：活跃 chunk 留在内存里接收样本，写满后落盘并 mmap，内存中只留文件索引与偏移。](/images/posts/grafana/435-new-in-prometheus-v2-19-0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/01-chunk-flow.svg)

> 💡 **译注**：mmap 让「磁盘上的文件」在进程地址空间里表现为一段可读内存，读它时由内核按页（通常 4KB）缺页加载，热页还会留在 page cache 里被多个进程共享。这意味着 Prometheus 的 RSS 里那部分内存从「Go 堆上不可回收的对象」变成了「内核可回收的 page cache」——容器内存压力大时内核可以把它丢掉再重新读盘，而堆上的对象不行。这也是为什么这项改动对容器环境的意义不只是「少占几十 MB」，而是把内存从硬压力变成了软压力；同理，用 `container_memory_working_set_bytes` 观察到的下降会比 `RSS` 所示的更保守。

## 基准测试结果

我们在 GitHub 上每个 PR 都会部署真实的 [Prometheus](https://grafana.com/oss/prometheus/?pg=new-in-prometheus-v2-19-0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40&plcmt=in-text) 实例跑基准测试，观察到内存占用降低 20–40%。降幅的差异取决于 churn：churn 高时，有些序列永远填不满一个 120 样本的 chunk，因此全程都要占更多内存。

最大降幅出现在抓取间隔短、churn 低的情况下，因为 chunk 填满得更快。如果你的抓取间隔很长，比如 1 分钟甚至更久，那么对内存消耗的影响会非常小，因为填满一个 chunk 需要更长时间。

作为内存映射 chunk 的附带效果：在重放 Write Ahead Log（WAL）时，我们可以丢弃那些已被内存映射 chunk 覆盖的时间区间内的所有样本。在基准测试中这带来了 20–30% 的重放时间下降。

**以下是几张图：**

高 churn 下内存有可观下降（10–20%）：

低 churn 到无 churn 下内存大幅下降（30–40%）：

这项改进不限于 Prometheus。Prometheus 生态里其他导入了 Prometheus TSDB 的项目，比如 Cortex 和 Thanos，同样从这项改动中受益。下面是 Cortex 使用 block 存储的一张图：不仅内存降低，每 2 小时一次的内存尖峰也变小了。

## 需要注意的几点

很自然会想到：既然 Prometheus 用的内存少了，现在可以调低它的资源分配了。但不能忽略一点——chunk 在被需要时会被载入内存。所以如果你跑的重查询会同时触碰大量序列最近几小时的数据，Prometheus 占用的内存会比理想降幅要多一些。规划资源时请把这个因素考虑进去。

## 进一步了解 Prometheus

这里是 [Prometheus v2.19.0 完整 changelog](https://github.com/prometheus/prometheus/releases/tag/v2.19.0) 及配套的二进制包。现在升级，就能看到 head chunk 的内存映射真正跑起来！

想了解更多 Prometheus 的新动向，可以看 Goutham Veeramachaneni 在 GrafanaCONline 演讲的点播录像：[Prometheus: What the future holds](https://grafana.com/go/grafanaconline/prometheus-what-the-future-holds/?isource=blog&pg=new-in-prometheus-v2-19-0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40&plcmt=in-text)。

## 总结

- **收益上限由 churn 决定，不由版本决定**：低 churn + 短抓取间隔才能拿到 30–40%，高 churn 只有 10–20%，抓取间隔长到 1 分钟以上基本看不到内存变化——升级前先算自己的序列周转率。
- **不要直接按降幅缩配额**：重查询会把 mmap 的 chunk 重新拉回内存，另外重启后 WAL 重放阶段的内存行为也不同于稳态，缩减过多会在查询高峰 OOM。
- **真正的附带收益是重启速度**：WAL 重放可以跳过已持久化到 chunk 的时间段，20–30% 的重放时间缩短，对频繁重启或滚动升级的部署更值钱。
- **Cortex / Thanos 用户不要忽略**：它们直接导入 Prometheus TSDB，改动对它们同样生效，而且原文的图显示 2 小时周期的内存尖峰也被压平了。
- 一句话：这是把「不可变数据」从堆里搬到 page cache 的经典操作，省的是硬内存，还的只是可回收的缓存。
