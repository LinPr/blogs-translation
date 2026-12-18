# Loki 的 GA 之路：查询优化（三）

> 原文标题：Loki’s Path to GA: Query Optimization, Part Three
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-query-optimization-part-three/
> 发布日期：2019-08-21

---

## 核心要点

- Loki 与 Cortex 架构相同：querier 需要从 ingester 流式读取日志、从云存储拉取并解压 chunk，再把两者合并处理。
- ingester 把小写入压成大 chunk，把对后端的写放大降低 1000 倍；chunk 写满后定期刷到对象存储，但**此前会在内存里保留 15 分钟供 label 查询使用**。
- 15 分钟的 chunk 即使压缩过也相当可观，是单机版 Loki 内存占用高的直接原因。
- 解法是把 label 查询改为走存储：用后端数据库的 index 反查 label 名与值（cortex#1346、cortex#1337、loki#521），从而 chunk 写满即可立即 flush，不必再持有 15 分钟。
- 但「取 label 需要加载 chunk」这个根本问题仍未解决，团队正在设计一种类似 Prometheus 的新索引，把 series ID 映射到它的全部 label。
- 当时 `{app="loki"} |= "error"` 已经能对多个 Kubernetes deployment grep 24 小时日志，耗时主要花在解压 chunk block 上；换用 klauspost/compress 只提升了压缩速度，解压没变，后续方向是把压缩分散到 querier 或改用 snappy 这类「用空间换速度」的算法。

## 导读

这是查询优化三篇的收尾，把视角从「单个 querier 怎么省内存」拉到「整个读写路径怎么配合」。它回答的问题是：为什么 label 查询会逼着 ingester 把 chunk 在内存里多留 15 分钟，以及怎么把这 15 分钟取消掉。结论是把 label 的真相来源从 chunk 挪到 index。读完你会知道这次改动的三个 PR 分别动了什么、还剩什么问题（取 label 仍要加载 chunk）、以及下一步的并行化与索引设计方向。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)为用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在为实现这一目标而开发关键特性。接下来几周，我们会陆续介绍其中一些。

在[本系列关于查询优化的第一篇](https://grafana.com/blog/2019/08/15/lokis-path-to-ga-query-optimization-part-one/)里，我们聚焦于 benchmark、对象池与内存泄漏的排查；[第二篇](https://grafana.com/blog/2019/08/19/lokis-path-to-ga-query-optimization-part-two/)讲的是 iterator。这最后一篇将覆盖摄取数据的保留、label 查询，以及接下来的计划。

## 摄取保留与 label 查询

Loki 采用[与 Cortex 相同的架构](https://github.com/cortexproject/cortex/blob/master/docs/architecture.md)。querier 需要从 ingester 流式读取日志、从云存储拉取并解压 chunk，然后把它们放在一起处理。我们用 ingester 把一次次单独的写入压缩进一个大 chunk，从而把对后端的写入量降低 1000 倍。一旦 chunk 写满，ingester 会定期把它刷到对象存储。然而，这些 chunk 仍会在内存中保留 15 分钟，用于 label 查询。label 查询会返回所有的 label 名与值，这让 [Grafana Explore](https://grafana.com/docs/features/explore/) 能够提示可以搜索哪些 stream。

我们意识到，15 分钟量的 chunk 即使压缩过也可能相当可观，而这正是单机版（single binary）Loki 内存占用很高的原因。由于我们致力于让 Loki 易用，我们决定改用存储来实现 label 查询。我们开始利用后端数据库里的 index 来查询 label 名与值。实现见 [cortex#1346](https://github.com/cortexproject/cortex/pull/1346)、[cortex#1337](https://github.com/cortexproject/cortex/pull/1337) 与 [loki#521](https://github.com/grafana/loki/pull/521)。

下图对比了改动前后的两种 label 查询路径：

![把 label 的真相来源从 chunk 换成 index 之后，ingester 才敢在 chunk 写满时立刻 flush，不再为了 15 分钟内的 label 查询而常驻内存。](/images/posts/grafana/246-lokis-path-to-ga-query-optimization-part-three/01-compare.svg)

这让我们能够立即刷出 chunk，而不必为了 15 分钟而持有它们的引用。不过，正如我们前面所说，选择 label 名目前只能通过加载 chunk 来实现，这在拉取 chunk 时仍可能导致查询变慢、内存占用变高。

我们目前正在研究加入一种类似 [Prometheus](https://grafana.com/oss/prometheus/) 的新索引，把 series ID 映射到它的全部 label：[设计文档](https://docs.google.com/document/d/19gnA8vHKSnqhnly6hA2W8Hwhiib15toFGmD4nM582-s/edit#heading=h.kzgesx1c05nz)与 [PR](https://github.com/cortexproject/cortex/pull/1538)。

这样一来，我们就能直接从索引里拿到 label 名与值。

> 💡 **译注**：这三行改动值得连起来看——cortex#1345 解决「不要一次性把整块 chunk 读回来」，cortex#1346 与 #1337 解决「label 信息去 index 里查」，loki#521 是把这些能力接进 Loki。它们共同的思路是：把查询中「只需要元信息」的部分与「需要真实数据」的部分切开，前者永远不该触碰 chunk。而 cortex#1538 想做的反向索引（series ID → labels）之所以重要，是因为现有 index 是「labels → series ID」的单向映射，反查 label 值仍然要回到数据本身。

最后，我们把[官方 Go gzip 包](https://github.com/grafana/loki/pull/831)替换成了 [klauspost/compress](https://github.com/klauspost/compress)，这提升了 ingester 的压缩速度。遗憾的是解压速度没有改善，但我们有计划把压缩分散到各个 querier 上，甚至探索其他压缩算法，例如 [snappy](https://github.com/google/snappy)——它用空间换速度。

## 结论与未来

到目前为止，Loki 已经很快了，我们可以对多个 Kubernetes deployment grep 24 小时的日志（`{app=”loki”} |= “error”`）。请求时间的大部分花在解压 chunk block 上；众所周知，gzip 在解压时对 CPU 相当不友好。

未来我们计划这样改进：在 querier 前面加一个 frontend 来实现查询并行化（分布式 grep），同时利用 Loki 的索引分片，让每个查询并行地只拉取单个分片的数据。参见 [Cortex 的方案](https://docs.google.com/document/d/1Phv74bMp7MjNhlmIoxDp2kSqykOzT4YmJvng4EeBk0M/edit#heading=h.cfccghlx2r97)，它可以类似地应用到 Loki 上。

当然，我们在 Grafana Labs 的所有工作都是开源的，欢迎看看我们为改善 Loki 性能所做的全部 PR。

[Loki 的全部相关 PR 列表](https://github.com/grafana/loki/pulls?utf8=%E2%9C%93&q=is%3Apr+831+782+713+521+790+)

[Cortex 的全部相关 PR 列表](https://github.com/cortexproject/cortex/pulls?utf8=%E2%9C%93&q=is%3Apr+1538++1346+1337+1345)

感谢 Callum、Dieter、Ed、Goutham 和 Julie 帮我让这篇博文得以上线！

## 更多关于 Loki

在其他博文里，我们介绍了 Loki 的几个关键特性，包括[loki-canary 对日志缺失的早期发现](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)，以及用 [pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 给非结构化日志加上结构。

欢迎回来查看更多[关于 Loki 的内容](https://grafana.com/categories/loki/)。

## 总结

- 「chunk 在内存多留 15 分钟」不是缓存策略，而是 label 查询的唯一数据来源；所以取消这 15 分钟的前提，是先把 label 查询迁到 index。
- ingester 用大 chunk 把后端写入量降了 1000 倍，这是 Loki 成本优势的来源；任何让 chunk 变小或更频繁 flush 的改动都会直接侵蚀这个优势。
- 换压缩库能提升压缩速度，但不保证解压速度——而查询路径恰恰卡在解压上，所以选型要按读写两侧分别评估。
- 反向索引（series ID → labels）是这块最后一块拼图，在它落地之前，某些 label 查询仍会退化成加载 chunk。
- 并行化（分布式 grep 加索引分片）是当时对「解压慢」的正解：不优化单次解压，而是把解压摊到更多节点上。
- 容易被忽略的坑：`instance` 这类高频变化的标签会同时放大索引与 chunk 数量，调优查询前先看基数。
