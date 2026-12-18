# 扩展 Prometheus：我们如何把 Cortex blocks storage 推到极限乃至更远

> 原文标题：Scaling Prometheus: How we’re pushing Cortex blocks storage to its limit and beyond
> 原文链接：https://grafana.com/blog/scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/
> 发布日期：2020-08-13

---

## 核心要点

- 写入路径已经很稳：部分租户 remote write 1000 万到 3000 万活跃序列（约 100 万 samples/sec），ingester 内 99 分位延迟通常低于 5ms。
- 真正的瓶颈在读路径：单租户每天产生 200GB blocks、保留 13 个月，意味着随时可能要查回 80TB 稀疏时序。
- Cortex 的解法是读路径按 12 小时切一刀：最近 12h 只查 ingester，更早的只查对象存储，让 compactor 有时间把 2h 块纵向合并；「Last 24h」查询因此从 200–300 个未压缩块降到 6 个已压缩块。
- compactor 的 blocks range period 默认取 1 天，与 query-frontend「把大范围查询切成按自然日对齐的 1 天查询」严格对齐，避免用 7 天块去答 1 天查询。
- PromQL 默认 5 分钟的 lookback delta 让「只查 1 天」实际跨到两个 24h 块，这是 1 天 range period 留下的唯一缺口，对应 issue #2652 至今未解。
- index-header 约为 index 的 2%、整个块的 0.2%，单租户 13 个月可累积到 160GB，因此 store-gateway 必须用 hash ring 做 blocks 分片（默认 RF=3）；compactor 的 TSDB 压缩器是单线程的，只能靠 per-tenant 分片横向摊开。

## 导读

这篇回答的是「blocks storage 写入那么快，为什么查不动」：写入路径可以靠 distributor/ingester 水平扩展解决，读路径却要同时面对海量小块、3 倍副本冗余和单机索引内存上限。作者 Marco Pracucci 给出的三招都指向同一个思路——用时间边界和 hash ring 把「一次查询要碰多少数据」压下来：ingester/存储按 12h 切分、block range period 与 query-frontend 的一天切片对齐、store-gateway 与 compactor 各自分片。读完你会理解 Cortex 各组件为什么长成这样，也能看懂 12h cutoff、一天 range period、index-header 这些参数背后的取舍，以及它们在什么情况下会失效（比如 lookback delta 跨块、未压缩块查询）。

---

在[最近的一篇博客](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text)里，我写了我们过去一年在 Cortex blocks storage 上做的工作。[Cortex](https://cortexmetrics.io) 是**面向 Prometheus 的长期分布式存储**，提供水平扩展、高可用、多租户能力，以及在查询高基数序列或大时间范围时[极快的查询性能](https://grafana.com/blog/2019/12/18/even-more-blazin-fast-promql/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text)。

在 Grafana Labs，我们目前以相对大的规模运行 blocks storage：有些租户 remote write 的活跃序列在 1000 万到 3000 万之间（约 100 万 samples/sec），单个租户每天在长期存储里落下多达 200GB 的 blocks。

接下来几个月，我们预计会接入比当前最大租户还要大 10 倍量级的新租户，但在横向扩展 blocks storage 的过程中，我们已经踩了不少坑。所以这篇文章想深入讲讲我们遇到的挑战，以及我们是怎么应对的。

## 快是真快……直到你试着查回来

写入路径被证明非常扎实。我们可以水平扩展 distributor 和 ingester，以每秒数百万样本的速度写入，ingester 内 99 分位延迟通常低于 5ms。

但如果一个租户每天产生 200GB 的 blocks，而你提供 13 个月的保留期，那你就得准备好随时查回 80TB 的稀疏时序数据。

问题就出在这里。

## 该死，那些没压缩的块！

我们学到的第一件事是：查询未压缩的 blocks 效率相当差。

假设你跑着一个有 100 个 ingester 的 Cortex 集群。每个 ingester 每两小时向存储上传一个 block，于是每两小时你就多出 100 个新 block。单个 block 相对很小，但执行一次查询你必须把它们全部查一遍。

理论上，在 Cortex 这样的分布式系统里，拥有可并发查询的小数据分片（就像这些未压缩的 block）应该是更优的，因为你可以更好地分散负载。

但有几个因素需要考虑：

1. 写入路径上的 **3 倍副本因子**导致 TSDB blocks 里有 3 倍冗余数据（block 的 chunks 和 index 都是），这又导致从对象存储读取的数据量翻到 3 倍。
2. 同一 2 小时时间窗内，不同 ingester 生成的 block，其 TSDB 索引里的 **symbols 和 postings 大量重复**。这意味着同样的 postings 会在不同 block 的索引里被反复查找，索引查询因此变得低效。

**compactor** 正是负责把源 blocks 合并、去重成更大 block 的服务。它同时支持纵向压缩（把相互重叠的 2h 块压到一起）和横向压缩（把相邻的块压成时间跨度更宽的块）。

然而，为一个大租户压缩 blocks 可能要花上几个小时，所以当你跑一个「Last 24h」查询时，在一个 100 ingester 的集群里，很可能最终要查 200 到 300 个未压缩的 blocks。

我们在 Cortex 里采用的方案是：**最近 12 小时只从 ingester 查询**（可配置）。也就是说，在 ingester 和长期存储之间划一条 12 小时的分界线，给 compactor 留够对 2h 块做纵向压缩的时间。时间戳晚于 12 小时的样本只从 ingester 查，更早的样本只从长期存储查。

对大型租户来说，这个简单方案效果相当好。沿用上面的例子：跑一个「Last 24h」查询时，最近的 12 小时只从 ingester 取，剩下的 12 小时则从存储里的 6 个已压缩 block 中取。

说实话，搞清楚这件事的典型过程是：花一周时间头脑风暴，最后只改几行代码就解决了。不幸的是，我们并非生来就懂一切。

![12 小时分界线：query-frontend 把查询切成一天一片，最近 12h 只落到 ingester，更早的 12h 走 store-gateway 已压缩块（副本 3 份）。](/images/posts/grafana/476-scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/01-read-path.svg)

## 与 query-frontend 的切分对齐

既然我们可以假定从存储里查到的每个 block 都已经做过纵向压缩，下一个问题就是：**横向压缩的 block range period 该配多大？**

换句话说，既然 compactor 能把相邻块横向压缩，压到多大区间最理想？一天？一周？还是两周？

要回答这个问题，得回到 query-frontend。

我们知道 query-frontend 会把一个大时间范围的查询切成多个一天的查询。这意味着打到 querier 的单个查询，覆盖的时间范围永远不会超过 24 小时，而且总是按自然日对齐（没有查询会跨两天）。

如果我们把 compactor 配成压成一周的 range period，那么每个查询——它保证只覆盖一天——都会白白浪费资源，去一个七天跨度的块里找序列。按设计我们永远不会查超过一天。

因此，Cortex compactor 默认（也是推荐）的最高 block range period 是**一天**，目的就是与 query-frontend 的切分方式对齐。

## 一天 range period 理论上完美，实践上不然

一天 range period 理论上完美，实践上却没那么好，因为我们之前的假设并非 100% 正确。

Prometheus——具体说是 PromQL 引擎——有一个可配置的 lookback delta，默认 5 分钟。（更多内容可以看[这里](https://www.slideshare.net/brianbrazil/staleness-and-isolation-in-prometheus-20-promcon-2017)，但结论是改它很少是个好主意。）这意味着当 querier 收到一个时间范围为 `2020-07-16 00:00:00 - 2020-07-16 23:59:59` 的查询时，PromQL 引擎实际会去要 `2020-07-15 23:55:00 - 2020-07-16 23:59:59` 范围内的样本，因为它要应用 5 分钟的 lookback delta。于是每个覆盖整天的查询，实际查的不是一个 24h 块，而是*两个*。

> 💡 **译注**：lookback delta 不是「多查几条数据以便凑点」，而是 Prometheus 里 staleness 语义的一部分：某个序列在最后一个样本之后的 5 分钟内仍被视为「有效」，超过才判定为 stale。所以对任意时刻 `t` 求值，引擎必须回头找 `[t-5m, t]` 内的样本，否则当天零点刚过时就会把「前一天最后一个样本仍然有效」的序列误判成无数据。这 5 分钟看似是零头，却让「一天一个块」的边界假设在每一条查询上都破了洞——这也是为什么把 delta 调到 0 会改变查询结果，不能拿它当性能开关。

我们目前还没找到好的解决办法，[issue](https://github.com/cortexproject/cortex/issues/2652) 依然开着。这不是关键问题，但它是我们最初没考虑到的，我们是从惨痛教训中学到的，将来某个时候想把它修掉。

## 打破纵向扩展的极限

store-gateway 负责从桶里的 block 中查出样本 chunk。工作流程很简单：

1. store-gateway 收到请求：在给定时间范围内按 label matcher 查序列，同时带上一个 block ID 列表。
2. 对列表里的每个 block，它并发地查索引，通过 label matcher 找到序列，再从序列拿到 chunk 引用列表。最后，它通过 GET byte range 请求从存储里加载匹配的 chunk。

不幸的是，**TSDB 索引对「外部内存」并不友好**。你无法只靠存储上的 GET byte range 请求就高效地查索引。事实上，索引里有两段——symbols 表和 postings offset 表——你必须提前把它们下载到本地，才能高效地查索引。

于是现在的做法是：store-gateway 周期性扫描桶，对发现的每个 block 下载索引的一个子集，我们称之为 **index-header**。index-header 只包含索引的 symbols 表（用于字符串 interning）和 postings offset 表（用于查找 postings）。

> 💡 **译注**：为什么不能「查到哪就 GET 到哪」？TSDB 索引是两级跳转结构：postings 表本身是一堆偏移量，要先用 postings offset 表定位到某组 label 的 postings 位置，再去读 postings 本体，而读出来的序列名、label 值又都是 symbols 表里的整数 ID，得再回表解引用。一次查询会触发成千上万次这样的随机小读，每次一个网络往返，延迟和请求数都会爆炸。把这几十 MB 的表常驻本地内存（甚至放在 page cache 里），随机读才变成内存查表——代价就是这块内存必须设备器容量来算，于是有了下面那个「160GB」的问题。

index-header 的体量并不夸张。我们大规模跑 blocks storage 的经验是：一个 24h 压缩块的 index-header 大约是其索引的 2%，或整个 block 体积的 0.2%。

回到前面那个每天产生 200GB blocks 的租户：index-header 大约是每天 400MB。看起来不多，但把它摊到 13 个月保留期，就是 160GB 必须在 store-gateway 本地下载完毕、才能开始查块的数据量。而这还只是一个租户。

index-header 显然构成了一个**纵向扩展的上限**。Cortex 采用的解法是——你猜到了——**blocks 分片**！

和写入路径上的 ingester 类似，store-gateway 会加入一个 [hash ring](https://cortexmetrics.io/docs/architecture/#the-hash-ring)，这是我们用来做分片和副本的通用分布式数据结构。每个 block ID 会被哈希并分配给某个 store-gateway 实例，同时复制到另外 RF-1 个实例上，RF 是副本因子（默认 3）。

一个 store-gateway 只负责属于自己分片的 blocks，所以周期性扫描桶时，它会把哈希不落在自己负责区间内的 block ID 过滤掉。

hash ring 的拓扑是动态的。实例可以随时增删（每次扩缩容 store-gateway 都会发生），而每当拓扑变化，blocks 会**自动重新分片**。**一致性哈希**保证：增删一个实例时，需要重新分片的 blocks 不超过 `block 总数 / store-gateway 总数`。

前面提到，**blocks 也会在 store-gateway 之间做副本**，典型是 3 份（可配置）。这不仅用于在某个实例正在重新分片、暂时缺块时兜底（记住，querier 可以重试从其他副本取缺失的块），也用于分散查询块的负载。

例如，当 store-gateway 以副本因子 3 运行时，querier 会把查某个块的请求均衡到持有该块的三个 store-gateway 上，实际上把单个块的查询负载除以了三。

## 但最糟的还在后面……

现在已经很清楚，压缩对查询性能起着关键作用。但 compactor 本身有多快、多能扩展？

TSDB 的 leveled compactor 是单线程的。无论你用什么顶级硬件，它都不会超过一个核。是的，它被 CPU 卡住了。

我们花了一些时间研究优化方案（包括一个[缓存 symbols 查找](https://github.com/prometheus/prometheus/issues/7261)的提案），但没找到什么容易的突破。

最近，[Prometheus](https://grafana.com/oss/prometheus/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text) 社区确实投入了大量精力去降低 TSDB 的内存占用，其中一些改动带来了内存与 CPU 之间的权衡。我个人认为，这些改动在 Prometheus 的语境下很有道理——那里的 compactor 就跑在 Prometheus 进程内——但在 Cortex 这类 compactor 与系统其余部分隔离运行的系统里，看起来可能适得其反。不是抱怨，只是个观点。

当然，**每个问题背后都藏着机会**。说到机会，我们的答案是……分片！

**Cortex compactor 支持按租户分片**。思路是：在某种程度上，我们并不太在意压缩一组 block 要花多久，只要我们能把它横向摊开。

到这里，再提一句 compactor 分片同样用 hash ring 似乎很多余了吧？但既然提到了，是的，我们也用。

## 接下来是什么？

还有很多可以聊。我本想讲讲我们怎么给 chunks 做 sub-object 缓存，或者查询一致性检查的所有细节，但时间不早了，一篇文章大概也不该塞这么多。

我分享两个下一步的重点：

- 进一步的**查询优化**。特别是我们正在讨论引入除时间之外的第二维度来分片单租户的 blocks（就像我们在 chunks storage 里做的那样），并让 query-frontend 利用它来并行化查询。
- **Shuffle sharding**，用来横向扩展由大量小租户组成的大集群。写入路径上我们已经支持 shuffle sharding，但在读路径上，[查询仍然会从所有 ingester 取样本](https://github.com/cortexproject/cortex/issues/2757)。

接下来几周的文章里我们会聊更多细节。不过在走之前，我得说这些工作不是一个人的独角戏，而是一群人协作的结果：Peter Stibrany（Cortex maintainer）、Ganesh Vernekar（Prometheus maintainer）、由 Bartek Plotka（Thanos 共同作者）带领的 Thanos 社区、Cortex 社区，以及我。

每天和这么优秀的人一起工作真的很棒，我很感激能有站在他们身边的机会。如果这些听起来有意思，考虑加入 Grafana Labs——[我们在招人！](https://grafana.com/about/careers/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text)

最后提醒一下，如果你在找一套能横向扩展你 Prometheus 的托管方案，[Cortex 就是底层技术](https://grafana.com/docs/grafana-cloud/metrics/prometheus/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text)，它驱动着 [Grafana Cloud Hosted Metrics for Prometheus](https://grafana.com/products/cloud/?pg=scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond&plcmt=in-text) 服务。去看看！

感谢你读到最后，回头见！

---

## 总结

- **瓶颈永远在读路径，不在写路径**：distributor 和 ingester 是无状态/可分片的，加机器就能扩；而读路径的成本是「一次查询要碰多少个块 × 每个块的开销」，只能靠减少触碰面来解。
- **12h cutoff 是一个用一致性换性能的开关**：它把「最近的数据可能尚未压缩」这个事实变成显式的时间边界，代价是 ingester 必须保留 12 小时数据（内存/磁盘成本），且两端的时间语义要严格一致，否则会出现数据空洞。
- **range period 不能孤立调**：它必须与 query-frontend 的切分粒度对齐。把 period 从 1 天改大，不会让单次查询更快，只会让每次查询多扫无用索引；改小则会制造更多块、加重 compactor 与 store-gateway 的负担。
- **lookback delta 是这套设计里最容易被忽略的坑**：PromQL 默认 5 分钟的 lookback 让「一天」实际上要跨两个块，任何按块边界做容量规划的人都会算少一半。
- **index-header 会让 store-gateway 变成有状态服务**：它必须在本地持有约 0.2% 块大小的索引子集，规模一上来就只能靠 hash ring 分片 + 副本解决，而副本又同时充当读负载均衡手段（RF=3 等于读放大能力 ÷3 的反面：负载 ÷3）。
- **compactor 是这套架构的隐性天花板**：单线程 leveled compactor 决定了单个压缩组的速度上限，Cortex 只能靠 per-tenant 分片绕过，这也是后续 query 侧优化（第二维度分片、shuffle sharding）的动因。
