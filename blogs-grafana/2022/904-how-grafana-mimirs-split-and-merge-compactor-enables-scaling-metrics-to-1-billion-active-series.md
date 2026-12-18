# Grafana Mimir 的 split-and-merge compactor 如何把指标扩展到 10 亿活跃 series

> 原文标题：How Grafana Mimir’s split-and-merge compactor enables scaling metrics to 1 billion active series
> 原文链接：https://grafana.com/blog/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/
> 发布日期：2022-04-20

---

## 核心要点

- 300 个 ingester 每 2 小时各产出一个 TSDB block，一天就是 3,600 个 block、约 20 TB 数据，直接压缩会需要 1.5 TB 磁盘并跑上数小时甚至数天。
- Prometheus TSDB 格式硬限制：单个 block 索引总量 64 GiB、单个索引段 4 GiB，所以 10 亿 series 永远塞不进一个 block，压缩会以 `exceeding max size of 64GiB` 失败。
- Mimir 的解法是两步：先把 300 个 block 随机分成 15 组并行压缩（split job），同时按 `series.hash() mod 32` 把 series 切成 32 个输出分片。
- 相同 shard ID 的 block 可以继续合并，且合并后 shard ID 不变，于是 3 副本的重复样本天然落在同一分片里，去重既正确又高效。
- 由于 shard ID 是确定的哈希取模，查询分片可以直接跳过无关 block：查询分 4 片、压缩分 32 片时，一个查询只需读 32 个 block 中的 8 个。
- 生产配置：600 个 ingester、48 个 block group、48 个 compactor shard，任意时刻有 10–100 个 compactor 在处理该租户的数据，block 数量保持稳定。

## 导读

这是 Grafana Mimir 系列文章的第三篇：前一篇讲清了怎么把 Prometheus TSDB 压到 10 亿活跃 series 的负载测试，这一篇回答另一个问题——压缩环节怎么跟上。答案不是"更强的单机"，而是把压缩拆成 split 与 merge 两个可并行的阶段，并用 series 哈希分片把"block 太大"和"去重需要同 series 在一起"这两个互相拉扯的需求同时满足。读完你会明白 shard ID 为什么必须带总片数、为什么改分片数是安全操作，以及为什么"每天多个 block"反而对 store-gateway 更友好。

---

[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 是我们新的[开源时序数据库](http://github.com/grafana/mimir)，它引入了可水平扩展的 split-and-merge compactor，能够轻松应对海量 series。在之前的一篇博客里，我们描述了如何通过[大规模负载测试](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)来确保在 10 亿活跃 series 下的高性能。

本文要讨论的是现有 Prometheus 与 Cortex compactor 面临的挑战，以及 Grafana Mimir compactor 的新特性。正是这些特性让我们能轻松水平扩展，从而摄入 10 亿活跃 series、在内部复制成 30 亿时间序列以保证冗余，再把它们压缩回 10 亿用于长期存储。

## 到处都是问题

怎么把 10 亿 series 摄入 Grafana Mimir？有一件事很清楚——我们需要大量 ingester！如果单个 ingester 能处理 1000 万活跃 series，而我们又用 3 副本保证容错与持久性，那就得跑 300 个 ingester。但 ingester 一多，新问题就来了：每个 ingester 每 2 小时会产出一个 TSDB block。一天就是 3,600 个新 block。按 1000 万 series 每块约 5.5 GB 计算，每天约 20 TB 数据。

当用户跑查询或在 Grafana 里打开看板时，我们没法高效地从长期存储里检索所有这些 block。Mimir 用压缩（compaction）来解决这个问题。压缩减少存储中的 block 数量，从而加速查询，同时还会对样本去重。之所以必须去重，是因为 3 副本意味着每个样本被三个不同 ingester 接收，并分别存在三个由 ingester 产出的 block 里。

Cortex 最初的 compactor 相当受限——虽然它可以跑多个实例，但每个实例只能处理不同的租户。Cortex compactor 最近的改进解决了这个问题，允许单个租户在多个实例上并行压缩。但把 300 个 ingester 产出的 block 一起压缩，仍然带来多重挑战：

问题一，下载、压缩、上传 300 个各含 1000 万 series 的 block，既费空间又费时间。这样一个覆盖 2 小时数据的 block 需要约 5.5 GB 磁盘，300 个就要 1.5 TB。压缩是单线程任务，把 300 个 block 一起压要好几个小时、甚至好几天——如果它能成功的话。我们希望压缩跑得比这快得多，尽快摆脱未压缩的 block，因为未压缩 block 会给 querier 和 store-gateway 带来压力，而且查询很慢。

另一个问题是，即使我们设法把 300 个 block 合成一个，输出 block 也会突破 Prometheus TSDB 格式的限制。TSDB block 的索引总量上限是 64 GiB，单个索引段上限是 4 GiB。于是压缩会失败，报错 `compact blocks … exceeding max size of 64GiB`。很遗憾，这些限制让 10 亿 series 无法塞进单个 TSDB block。未来也许可以通过引入新版 TSDB 索引格式来绕开限制，但那需要仔细设计，并在更广的 Prometheus 社区里讨论。

**Mimir 的 compactor 有多个特性来解决这些问题。**

## 特性 1：Grafana Mimir 如何对输入 block 分组

Mimir 的 compactor 不会一次性压缩所有 ingester 产出的 block，而是把所有 block 分成若干组，逐组独立压缩。举例来说，与其做一次包含 300 个 block 的大压缩，我们可以跑 15 次小压缩，每次合并 20 个 block。这样做轻松得多：每次压缩要下载和合并的 block 更少，而且所有组可以并行压缩！

不过，把随机 block 压在一起，对去重来说效率并不高。为了高效去重，我们需要把来自不同 block 的同一批 series 压到一起。下面看看还有哪些特性帮我们做到这点。

## 特性 2：Grafana Mimir 如何对 series 分片（切分）

Mimir compactor 用到的下一个特性是压缩期间对 series 分片。传统 compactor 接收多个输入 block，产出一个输出 block。Mimir 的 compactor 可以产出多个 block，每个只包含输入 series 的一个子集。series 依据其哈希值和配置的输出 block 数量被分片到不同输出 block。举例来说，与其把 10 亿 series 全放进一个 block，我们可以把 series 分成 32 个输出 block。每个输出 block 会被赋予一个"shard ID"，例如 "5_of_32"，表示这是 32 个分片中的第 5 片。这解决了 TSDB 格式限制的问题。

*原文的示意图以 compactor 配置 3 个分片为例；下文的数字均按 32 分片计算。*

这样切分 series 有几个好处：

1. **分片数量可配置，让我们能容纳极大数量的活跃 series**，否则它们根本装不进单个 block。
2. **我们确切知道每个 block 里有哪些 series**。例如 shard ID 为 "5_of_32" 的 block 只包含满足 `series.hash() mod 32 == 5` 的那些 series。
3. **合并具有相同 shard ID 的多个 block 会保留其 shard ID！** 下面解释这意味着什么……

下图示意每个 2 小时周期内，block 如何从 ingester 产出、被分组压缩、再按 series 哈希切成 32 个分片：

![split 阶段：300 个 ingester block 先分成 15 组并行压缩，每组按 series.hash() mod 32 产出 32 个带 shard ID 的 block，共 480 个。](/images/posts/grafana/904-how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/01-split-flow.svg)

## 特性 3：Grafana Mimir 如何合并分片

我们提到，合并具有相同 shard ID 的 block 会保留该 shard ID。举例来说，如果有一个覆盖 *"今天 6:00 到 8:00，shard ID 5_of_32"* 的 block，还有一个覆盖 *"今天 8:00 到 10:00，shard ID 5_of_32"* 的 block，我们可以把它们合并成一个更大的 block，覆盖两个时间段：*"今天 6:00 到 10:00，shard ID 5_of_32"*。对于这个 block 里的每个 series，**`series.hash() mod 32 == 5`** 这个性质依然成立！这个特性让我们能沿用传统做法把 block 合并成 12 小时或 24 小时的块——每个分片一份。

这是一个可重复的操作：对同样的数据再做一次，会得到同样的结果。还记得 3 副本吗？**这个设计保证了副本样本的去重能高效进行，因为数据最终总是落在相同的分片上。**

有一个注意事项：这个机制依赖取模运算。一旦改变模数，一切都会变。如果数据量增长到需要增加分片数，我们就无法再合并由此产生的分片。例如 `mod 32` 的分片只能和 `mod 32` 的分片合并；如果之后引入 `mod 48` 的分片，它们只能和 `mod 48` 的分片互相合并。

> 💡 **译注**：shard ID 里为什么要带总片数（`5_of_32` 而不只是 `5`）？因为分片是否"同构"是由模数决定的。`mod 32` 的第 5 片和 `mod 48` 的第 5 片包含完全不同的 series 集合，如果允许合并，去重就成了错的——两条本不该被认作同一个序列的样本会被合并。带上总片数，等于给 block 打了一个"分片世代"标记，不同世代天然不兼容，代价是改分片数的那一天会短暂出现两股 block 流。

## Grafana Mimir compactor 是如何工作的

Mimir compactor 把这些特性组合起来，从而扩展到海量 series。每个 compactor 实例运行一个 planner。planner 查看存储里所有可用 block，找出需要压缩的 block，然后计算出压缩任务。

compactor 可以执行两类任务：

- **Split 任务**：ingester 产出的 block 先被分组，每组独立压缩（特性 1）。在这次压缩中，我们还按 series 分片产出多个 block（特性 2），所以我们把这些任务叫作 "split" 任务。
- **Merge 任务**：merge 任务沿用传统的 block 合并方式，区别是只能合并 shard ID 相同的 block（特性 3）。如果某些 block 之前没有经过 split，它们的 shard ID 为空，彼此可以匹配并合并。

每个 compactor 实例都运行一个 planner，依据 planner 运行时存储中 block 的当前状态，计算出所有 split 和 merge 任务。不过，compactor 实例只会执行它基于哈希环"拥有"的任务。

**Grafana Mimir 的 split-and-merge compactor 可以轻松把 split 与 merge 任务分摊到多个 compactor 实例上，从而加速整体压缩过程！这也让我们能水平扩展 compactor：加得越多，整体压缩就跑得越快！**

更多细节超出本文范围，请参阅我们的[Grafana Mimir 压缩工作原理文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/?pg=how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series&plcmt=in-text#how-compaction-works?pg=blog&plcmt=body-txt)。

## 实际运行中的压缩过程

看看它在实践中的样子。接着 300 个 ingester、每个摄入约 1000 万 series 的例子，假设压缩 ingester block 时用 15 个组、32 个分片。

每两小时，300 个 ingester 各产出一个 block。block 被上传到存储后，compactor 开始发现这些 block，并开始压缩。第一步要执行 15 次压缩（split 任务），每组 20 个 block——300 个 block 被随机分成 15 组、每组 20 个。**如果组太大导致压缩太慢，我们只要用更多组（每组更少 block）并增加更多 compactor 即可。** 每次压缩会产出 32 个按 series 分片的输出 block。

这一步完成后：

- 我们执行了 15 次 split 压缩，产出了 shard ID 从 "1_of_32" 到 "32_of_32" 的分片 block。
- 我们一共产出了 *15* × 32 = 480 个新 block，并删除了 300 个原始 ingester block。

但 compactor 还没完。当它们发现新的分片 block 时，知道这类 block 可以合并。每个分片还需要再跑一次压缩，也就是再 32 次压缩。这一次我们还会**对样本去重**（因为我们在压缩同一批 series），每个分片产出一个输出 block。

此时：

- 我们执行了 32 次额外的 merge 压缩，每次合并某个 shard ID（例如 "5_of_32"）下的所有 block。
- 我们产出了 32 个新 block（每个 shard ID 一个），并删除了之前的 480 个 block。

这一切每两小时发生一次。所有 split 任务可以并行，给定时间范围内的所有 merge 任务同样可以并行。（如果同一时间范围还有未完成的 split 任务，merge 任务不会启动。）这让 compactor 的水平扩展性更好。

12 小时后，我们就可以轻松把同一 shard ID 的所有 block 合并成一个，为每个分片产出单个 12 小时 block。24 小时后同样再做一次。一天、几百次压缩之后，我们最终每天只有 32 个压缩后的 block，每个包含 10 亿 / 32 ≈ 3100 万 series。

下图示意 split 与 merge 两类任务在两个时间窗口之间如何衔接：

![先 split 后 merge：480 个分片 block 按 shard ID 归并成 32 个，每个 shard ID 只与同 ID 的 block 合并，去重因此总是发生在同一批 series 上。](/images/posts/grafana/904-how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/02-split-merge-jobs.svg)

## 查询分片与 compactor 分片

还有更多！前面几节我们说过，我们确切知道每个 block 里有哪些 series。Grafana Mimir 利用这一点，在查询被查询分片加速时加快 series 查找！

Grafana Mimir 可以利用 PromQL 查询的内部结构，[并行执行部分查询](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=blog&plcmt=body-txt)，从而加速许多类型的查询。举个最简单的例子，查询 *"sum(rate(metric[1m]))"* 可以这样执行：

```
sum(
  concat(
    sum(rate(metric{__query_shard__="1_of_4"}[1m]))
    sum(rate(metric{__query_shard__="2_of_4"}[1m]))
    sum(rate(metric{__query_shard__="3_of_4"}[1m]))
    sum(rate(metric{__query_shard__="4_of_4"}[1m]))
  )
)
```

（注：用 `concat` 是为了表示部分查询结果在何处被 query-frontend 拼接/合并。）

每个 `sum(rate(metric{...}))` 子查询随后被当作一次独立查询执行，这让 Mimir 能并行跑这些部分查询。

当 querier 为 `metric{__query_shard__="2_of_4"}` 取数据时，它知道只需去找四片中的第二片。判断某个 series 是否属于给定分片的算法，与 compactor 用的是同一个：**`series.hash() mod 4 == 2`**。

如果 compactor 和查询分片使用的分片数完全相同，那么 querier 直接去看对应的 block 分片即可找到它要的 series。

### compactor 分片多于查询分片

如果分片数不同，我们仍然能从 compactor 分片中获益。举例来说，假设查询分片数是 4，而 compactor 用了 32 个分片。这种情况下，querier 只需查询 32 个 block 中的 8 个，具体是 compactor shard ID 为 *2_of_32、6_of_32、10_of_32*……直到 *30_of_32* 的那些 block。其他 shard ID 的 block 不可能包含属于该查询所用 *2_of_4* 分片的任何 series。

### 查询分片多于 compactor 分片

查询分片数高于 compactor 分片数时情况类似。只有 4 个 compactor 分片时，`metric{__query_shard="5_of_8"}` 的查找必须落到 shard ID 为 "3_of_4" 的 block 上。同样，`metric{__query_shard="6_of_8"}` 的查找也必须用同一个 "3_of_4" block。

无论哪种情况，**compactor 的 series 分片都能帮我们减少需要从长期存储中查询的 block 数量**，即使查询分片数与 compactor 分片数并不完全相等。一般来说，只要查询分片数能被 compactor 分片数整除（或反过来），我们就能做这种裁剪。

下图示意两种分片数不相等时的 block 命中关系：

![同一条哈希规则贯穿压缩与查询：查询分 4 片、压缩分 32 片时，一个查询只需读 32 个 block 中的 8 个；压缩分片更少时，多个查询分片会共享同一个 block。](/images/posts/grafana/904-how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/03-shard-lookup.svg)

启用[查询分片](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series&plcmt=in-text#how-to-enable-query-sharding?pg=blog&plcmt=body-txt)后，Grafana Mimir 会根据配置项、查询范围、**以及 compactor 分片数**来计算给定查询的查询分片数，因此本节描述的优化会自动生效。

## 结论

通过上述技术再加上一些额外的 compactor 改进，Grafana Mimir 的 compactor 能够跟上所有 ingester 持续产出的、包含 30 亿 series 的 block 洪流，并把它们去重到 10 亿。在我们 600 个 ingester、48 个 block group、48 个 compactor 分片的配置下，任意时刻都有 10 到 100 个 compactor 在为该租户压缩 block，而该租户的 block 数量随时间保持稳定。

原文还附了两张曲线图，分别是一天内的活跃 compactor 数量和同一时段的 block 数量：前者在 10 到 100 之间波动，后者随时间保持平稳。

## 关于 Mimir compactor 的常见问题

**Mimir compactor 有哪些限制，未来可能有哪些改进？**

我们看到的一个可能改进点，是压缩任务在 compactor 实例之间的分配方式。目前所有 compactor 各自做规划，并依据哈希环决定跑哪些任务。这能工作，但也有问题，因为任务之间存在依赖。例如，compactor 会先规划所有 split 任务，再规划任何 merge 任务。有时多个 split 任务会因为哈希与哈希环落到同一个 compactor 上，于是这些任务需要互相等待。

一种修复方式是引入全局的 compactor 任务队列，而不是依赖哈希环。这能让任务分配更公平，并且只要有空闲的 compactor 实例，就能避免压缩任务被阻塞。

**这样一来每天会有多个 block。这对 querier 和 store-gateway 有什么影响？**

querier 和 store-gateway 现在都要处理更多 block。querier 本身工作量不大，但 store-gateway 需要下载 block 并（惰性地）加载进内存。不过，如果我们确定能及时压缩，就可以使用 store-gateway 新引入的选项，忽略尚未压缩的时间范围内的 block（例如过去 6 小时的 block）。

每天多个 block 对 store-gateway 也有好处。如果每天只有一个 block，查询某一天的数据时，这次查询只会命中一个 store-gateway。每天有多个 block 时，block 会被分片到多个 store-gateway 上，查询能命中更多个，从而分散查询负载。

**当我们重新配置 split 的组数或分片数时会发生什么？**

重新配置 split 组数可能导致某些 block 被多个压缩任务重复切分。这会暂时给 compactor 增加额外工作，但除此之外无害——所有 block 最终都会被压缩，样本也会被正确去重。

改变分片数也是安全操作。split 阶段生成的每个 block 都有自己的 "compactor shard ID"，其中也包含分片总数。当分片总数变化时（比如从 A 变成 B），使用旧值（A）的 block 不会与新 block（B）合并。这意味着对于某一天，会有两股 block 流，所有压缩完成后总共会有 A+B 个 block，而不是只有 A 个（变更前）或 B 个（变更后）。所有查询都会正常工作。

**compactor 如何处理之前未经过 split 的旧 block？**

未 split 的 block 的 "compactor shard ID" 为空，只能与其他未 split 的 block 合并。这些 block 可以照常查询。

**在我们的 Mimir 部署里怎么配置？**

split-and-merge compactor 是 Grafana Mimir 中唯一可用的 compactor。有几个新选项可以设置：

- **-compactor.split-groups**：split 阶段使用的组数
- **-compactor.split-and-merge-shards**：split 阶段产出的 series 分片数
- **-compactor.compactor-tenant-shard-size**：单个租户可以使用的 compactor 实例数，在多租户系统里有用。

这些值也都可以按租户设置，因此需求不同的租户可以使用不同的 split 组数和 series 分片数。参见 [Grafana Mimir 配置参数](https://grafana.com/docs/mimir/latest/operators-guide/configuring/reference-configuration-parameters/?pg=blog&plcmt=body-txt)文档。

**对于 split 组数和 merge 分片数，你们有推荐值吗？**

目前我们的建议是让每个 block 目标约 2500 万 series。对 1 亿 series 的租户来说，这意味着用 4 个 series 分片。split 组数取决于 ingester 数量和压缩耗时，但起步阶段我们建议让 split 组数等于 series 分片数。

**Mimir 生成的 block 能在 Prometheus 或 Thanos 里用吗，还是有兼容性问题？**

Grafana Mimir 在带 series 分片压缩期间生成的 block，与 Prometheus 或 Thanos 使用的 TSDB block 相同。Grafana Mimir 会在 meta.json 文件的 "Thanos" 部分为这类 block 加一个额外标签。Prometheus 会尝试把覆盖同一时间范围的 block 合并在一起，这可能会触及上文提到的 TSDB 索引限制。Thanos 则会把这个额外元数据当作 "external labels" 使用。

除此之外，这些 block 就是普通的 Prometheus TSDB block，所有与 TSDB 相关的工具都能正常使用。

## 自己动手用起 Grafana Mimir

想了解更多 Mimir 以及如何自行部署：

- [阅读我们详尽的 Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)
- [跟着教程上手](https://grafana.com/tutorials/play-with-grafana-mimir/?pg=blog&plcmt=body-txt)
- [报名 4 月 26 日的 "Intro to Grafana Mimir" 网络研讨会](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)
- [加入 Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series&plcmt=in-text)

如果你有兴趣帮我们把 Mimir 再扩展一个数量级，[我们正在招人](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=body-txt)！

*Grafana Cloud 是上手 metrics、logs、traces 和看板最便捷的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **限制是格式给的，不是硬件给的。** Prometheus TSDB 的 64 GiB 单 block 索引上限决定了"一个租户一天一个 block"这条路走不通，所以必须换个数据结构而不是换台更猛的机器。
- **split 解决"太快撑爆"，merge 解决"太碎难查"。** 分组让每次压缩的输入从 300 个降到 20 个、可以并行；分片让输出不再触碰格式上限；同 ID 合并再把碎片收敛回每分片一块。
- **哈希取模是压缩与查询之间的契约。** compactor 按 `mod N` 切，querier 按同样的 `mod N` 找，两边不共享任何状态却能对齐，这也是为什么改 N 必须兼容旧的 block 世代。
- **去重的正确性来自"同 series 必同分片"。** 3 副本产生的重复样本，只要哈希稳定，就永远落在同一个 shard ID 里，merge 时自然被压成一条。
- **每天多个 block 不是缺点。** 分片把查询负载摊到更多 store-gateway 上，配合"忽略未压缩时间段"的选项，反而缓解了热点。
- **调参口径**：每 block 约 2500 万 series，split 组数起步等于 series 分片数；组太大就加组、加 compactor，而不是加大单机。
