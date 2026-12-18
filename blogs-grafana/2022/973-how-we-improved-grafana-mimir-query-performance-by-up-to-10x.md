# 我们如何把 Grafana Mimir 的查询性能提升最多 10 倍

> 原文标题：How we improved Grafana Mimir query performance by up to 10x
> 原文链接：https://grafana.com/blog/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/
> 发布日期：2022-07-21

---

## 核心要点

- 瓶颈不在机器，在引擎：Mimir 为保持与 PromQL 100% 兼容复用了 Prometheus 的查询引擎，而该引擎**单线程**执行一条查询，CPU 核数再多也只用一个核。
- 两个分片技术解决这个问题：**时间切分**（按 `-query-frontend.split-queries-by-interval`，默认 24 小时切段）与**查询分片**（按 `-query-frontend.query-sharding-total-shards` 把一条查询拆到多个 querier）。
- 分片的判据是 series 哈希：某条 series 属于哪个 shard 由 `series.hash() mod N == (k-1)` 决定，与 split-and-merge compactor 使用同一套哈希，因此存储层的分块也能被裁剪。
- 两者叠加会相乘：3 天 × 3 shard = 9 个部分查询并行执行，由 `-query-frontend.query-sharding-max-sharded-queries` 兜住总数上限。
- 实测收益：高基数、CPU 密集型查询从约 **38 秒降到 4 秒**；Grafana Cloud 上约 **60%** 的客户查询实际被分片。
- 并非所有查询都能分片：sum/min/max/count/avg 这类可结合聚合可分片，`absent`、`absent_over_time`、`histogram_quantile` 这类函数不能，但查询内层仍可能可分。

## 导读

Grafana Mimir 承诺与 PromQL 完全兼容，做法是直接复用 Prometheus 的 PromQL 引擎——代价是继承了它单线程执行的架构：一条查询永远只跑在一个 CPU 核上，数据量一大就线性变慢。本文讲 Mimir 怎么在不换引擎的前提下绕开这个限制，答案是 query-frontend 这一层做两级拆分：先按时间切段，再按 series 哈希切分片，把一条查询摊到多台 querier 上并行跑。文中给出了切分后的 PromQL 等价改写、分片判据的具体哈希公式、与 compactor 存储分块的联动，以及 Grafana Cloud 上的真实收益数据。

---

本文的核心机制可以概括成一条链路：

![query-frontend 把一条 PromQL 按 series 哈希切成 N 份，分发给多个 querier 并行执行，最后用 concat 把部分结果合并回完整结果。](/images/posts/grafana/973-how-we-improved-grafana-mimir-query-performance-by-up-to-10x/01-query-sharding.svg)

今年早些时候，我们向世界介绍了 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——一个面向 Prometheus 的高可扩展[开源时序数据库](https://github.com/grafana/mimir)。

Mimir 的承诺之一是 100% 兼容 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt)，实现方式是复用 Prometheus 的 PromQL 引擎。但 Prometheus PromQL 引擎执行一条查询时**只用单线程**，所以无论你堆多少 CPU 核上去，单条查询永远只会占用一个核。这让引擎的实现与长期维护更简单，但不幸的是，对于那些高基数或 CPU 密集型的查询来说它很慢——通常查询求值时间会随需要处理的样本数直接增长。

> 💡 **译注**：为什么 Prometheus 的引擎坚持单线程？因为它要为每个查询构造一个稳定的、可预测的执行计划，而并行化会引入结果合并顺序、时间对齐、内存放大等一系列语义细节。Prometheus 单机场景下这个取舍是划算的：单条查询慢一点，但实现简单、bug 少。到了 Mimir 这种「一个集群服务成千上万租户、单条查询可能扫几十亿样本」的场景，这个取舍就不再成立了——所以 Mimir 没有去改引擎，而是在引擎外面做并行化，把「一条查询」拆成「多条等价子查询 + 一次合并」。这也是为什么兼容性得以保住：真正跑 PromQL 的还是那个引擎，只是被调用了更多次。

Mimir 采用[微服务架构](https://grafana.com/docs/mimir/latest/operators-guide/architecture/about-grafana-mimir-architecture/?pg=blog&plcmt=body-txt)，其所有[组件](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/?pg=blog&plcmt=body-txt)都可以水平扩展。其中一个组件是 [querier](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/querier/?pg=blog&plcmt=body-txt)，它负责求值 PromQL 查询：从 [ingester](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/ingester/?pg=blog&plcmt=body-txt) 拉取最近的时序数据，并通过 [store-gateway](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/store-gateway/?pg=blog&plcmt=body-txt) 从长期存储拉取历史数据。

随着我们不断扩展、摄入越来越多的指标，能不能高效地查询它们就变得同样重要。也就是说，不只是能承接更多查询（这是传统上增加 querier 副本数能达到的效果），还要能在不牺牲性能的前提下处理更大、基数更高的查询。

为了既绕开单线程的限制、又继续使用同一个 PromQL 引擎保住兼容性，我们在 Grafana Mimir 里引入了两种分片技术。**时间切分**（time splitting）和**查询分片**（query sharding）让我们能把一条查询拆到多个 CPU 核、多台机器上并行执行，对于高基数和 CPU 密集型查询，通常能带来**执行时间 10 倍的下降**。
## 在 Grafana Mimir 中做时间切分

时间切分相当直观，也正如其名：把一条 range 查询按时间切开，分别执行每个部分查询，从而把负载分摊到多个 querier 上；然后把结果拼回一条连续的时间序列。

切分的粒度由 `-query-frontend.split-queries-by-interval` 控制，默认是 24 小时。所以像 `sum(rate(metric[5m]))` 这样一条跨越三天的简单查询，会被放到三个不同的 querier 上执行（每天一个），结果再拼接起来。

## 查询分片在 Grafana Mimir 中的工作方式

查询分片的工作方式是把一条查询分发到多个 querier 上（每个分片一个），每个部分查询只针对一部分 series 求值。结果的合并方式取决于查询里的聚合类型。分片的拆分与合并都由 [query-frontend](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/query-frontend/?pg=blog&plcmt=body-txt) 完成，每个部分查询再被派发给一个 `querier`。

一条查询里每个可分片的部分，都可能被拆成 `-query-frontend.query-sharding-total-shards` 个部分查询。例如把这个参数设为 `3`，那么 `sum(rate(metric[1m]))` 会这样执行：

```
sum(
  concat(
    sum(rate(metric{__query_shard__="1_of_3"}[1m]))
    sum(rate(metric{__query_shard__="2_of_3"}[1m]))
    sum(rate(metric{__query_shard__="3_of_3"}[1m]))
  )
)
```

单个 querier 随后可能收到 `sum(rate(metric{__query_shard__="2_of_3"}[1m]))` 这样的部分查询。`concat()` 这个标注用来表示「此处由 query-frontend 拼接/合并部分查询结果」——它不是真实的 PromQL 函数。

当 querier 为 `metric{__query_shard__="2_of_3"}` 拉取数据时，它知道自己只需要找三个分片里的第二个。判断一条 series 是否属于某个分片的算法是：`series.hash() mod 3 == (2-1)`。于是 querier 只返回由分片规则决定的那个 series 子集。

> 💡 **译注**：`__query_shard__` 是 Mimir 内部注入的伪标签，用户不写它，也不该在告警规则里依赖它。它的存在只是为了让分片后的子查询在引擎看来仍然是一条合法的、带标签选择器的普通 PromQL——这是「不改引擎」这个约束的直接产物。真正的分片信息在 query-frontend 与 querier 之间的请求里传递，标签只是它落到 PromQL 语法层的表现形式。

所有部分查询完成后，结果会被重新合并到一起。

查询分片还能与 [split-and-merge compactor](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/?pg=blog&plcmt=body-txt) 分片生成的存储块协同工作。这个进阶版 compactor 把 series 按分片写进不同的块，从而绕过 Prometheus TSDB 格式的一些限制。

querier 知道存储里哪些块是分片的，因此能只查询包含该分片指标的那些块。这个技巧进一步加快了查询执行，因为它把负载更均匀地分摊到了各个 [store-gateway](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/store-gateway/?pg=blog&plcmt=body-txt) 上。你可以阅读我们[关于 Mimir compactor 工作原理的博客](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=blog&plcmt=body-txt)，了解它给查询分片带来的好处。

把上面的例子扩展到分片存储：当执行 `2_of_3` 这个分片的查询时，如果存储里一共有 6 个分片块，querier 只会查询块 2 和块 5——因为它能保证只有这两个块包含查询分片 `2_of_3` 的指标。

### 可分片查询的类型

并非所有查询天生就可分片。不过，即使整条查询无法分片，查询的内层部分仍可能可分片。具体来说，可结合的聚合（如 `sum`、`min`、`max`、`count`、`avg`）是可分片的，而某些查询函数（如 `absent`、`absent_over_time`、`histogram_quantile`）则不可分。

前面那个 `sum(rate(metric[5m]))` 例子是一条完全可分片的查询。下面我们看两个分片数为 3 的例子。所有包含 `__query_shard__` 标签选择器的部分查询都会并行执行。

#### 例子：内层可分片

`histogram_quantile(0.99, sum by(le) (rate(metric[1m])))`

会被这样执行：

```
histogram_quantile(0.99, sum by(le) (
  concat(
    sum by(le) (rate(metric{__query_shard__="1_of_3"}[1m]))
    sum by(le) (rate(metric{__query_shard__="2_of_3"}[1m]))
    sum by(le) (rate(metric{__query_shard__="3_of_3"}[1m]))
  )
))
```

注意这里分片发生在 `sum by(le)` 这一层，而 `histogram_quantile` 本身留在切分之外——因为它必须在完整的直方图桶上求值，先分片再算分位数会得到错误结果。这正是「内层可分片」的含义：切点在内层聚合，外层函数原样保留。

#### 例子：查询里有两个可分片的部分

`sum(rate(failed[1m])) / sum(rate(total[1m]))`

会被这样执行：

```
sum(
  concat(
    sum (rate(failed{__query_shard__="1_of_3"}[1m]))
    sum (rate(failed{__query_shard__="2_of_3"}[1m]))
    sum (rate(failed{__query_shard__="3_of_3"}[1m]))
  )
)
/
sum(
  concat(
    sum (rate(total{__query_shard__="1_of_3"}[1m]))
    sum (rate(total{__query_shard__="2_of_3"}[1m]))
    sum (rate(total{__query_shard__="3_of_3"}[1m]))
  )
)
```

两个除法两侧各自独立分片，最后才在 query-frontend 汇合做除法——分子与分母必须来自同一批 series 分片，否则比值会算错。

## Grafana Mimir 中时间切分与查询分片结合的例子

现在看一个两种技术同时作用于 `sum(rate(metric[5m]))` 的例子。

如果你在最近三天的时间范围上运行这条查询，Mimir 会把它拆成 3 条单日查询，每条查一天。每条单日查询再通过查询分片进一步加速。我们按哈希对指标分片，用的哈希函数与 split-and-merge compactor 相同，并且只在对应的分片上执行查询。

所有生成的部分查询（这个例子里是 9 个）可以在 querier 池上并行执行：

![两种分片是相乘关系：3 天的时间切分叠上每段 3 个 shard，一条查询展开成 9 个部分查询，在 querier 池里并行执行。](/images/posts/grafana/973-how-we-improved-grafana-mimir-query-performance-by-up-to-10x/02-time-splitting-x-sharding.svg)

你可能注意到，例子中 `-query-frontend.query-sharding-total-shards` 设为 3，但实际生成并执行了 9 个部分查询。这是因为该参数会与时间切分相乘，也可能再乘以查询类型与所用方法带来的倍数。因此，`-query-frontend.query-sharding-max-sharded-queries` 用来限制生成的部分查询总数（拆分顺序是先按时间、后按分片）。

## Grafana Mimir 的查询性能收益

仅靠查询分片，我们就能观察到高基数、CPU 密集型查询的执行时间下降 10 倍。

原文在此处配了一张对比截图：同一条高基数查询跑在同一个 Mimir 集群上，左侧未开启查询分片、右侧开启。在这个案例里，执行时间从约 38 秒降到了 4 秒。

在 Grafana Labs，我们用 Grafana Mimir 支撑 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=how-we-improved-grafana-mimir-query-performance-by-up-to-10x&plcmt=in-text#cloud-metrics)。尽管并非所有查询都可分片，但 Grafana Cloud 上运行的所有客户查询中，大约 60% 是被分片执行的——这带来了巨大的性能收益。

原文配的 Grafana 面板展示了 Grafana Cloud 中被分片的查询占比。这样我们就能看到平均有多少查询是可分片的，从而知道多大概率能拿到性能收益。

> 💡 **译注**：这里 60% 这个数字比「10 倍」更值得关注。它说明分片的命中率取决于查询的写法——如果用户的查询大量使用 `histogram_quantile`、`absent` 或非可结合聚合，分片就无法生效，性能仍停留在单线程水平。换句话说，查询分片的收益不是你开了开关就自动拿到的，它与业务侧 PromQL 的形态强相关。这也解释了为什么 Mimir 后续仍在持续为更多查询类型补充分片支持。

## 进一步了解 Grafana Mimir

我们期待继续改进查询性能，并让 Grafana Mimir 的查询分片支持更多查询类型。

你可以在 [Grafana Mimir 查询分片文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=blog&plcmt=body-txt)里进一步了解查询分片以及如何启用它。也可以按需观看我们的「[Grafana Mimir 入门](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)」网络研讨会，或者在 [GitHub](https://github.com/grafana/mimir)、[grafana.com](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 上了解更多关于 Mimir 的内容。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 和 dashboard 最简便的方式。我们提供慷慨的永久免费额度，以及适配各种使用场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **根因是引擎的架构选择，不是运维配置**：Mimir 为保住 PromQL 100% 兼容而复用 Prometheus 引擎，同时继承了单线程执行；加机器只能提升并发查询数，不能缩短单条查询的耗时。
- **两级拆分是正交的，且效果相乘**：时间切分按 `split-queries-by-interval`（默认 24h）切段，查询分片按 `query-sharding-total-shards` 切 series，两者组合后用 `query-sharding-max-sharded-queries` 封顶。
- **分片判据与存储布局共用一套哈希**：`series.hash() mod N` 让 querier 能跳过不含目标分片的存储块，把负载摊到多个 store-gateway，这是「查询分片」快于「纯粹多副本」的关键。
- **可分片性由 PromQL 形态决定**：可结合聚合（sum/min/max/count/avg）可分片，`histogram_quantile`、`absent` 等函数不可分，但查询内层仍可能被切开。60% 的命中率说明改写查询本身也是优化手段。
- **收益量级**：高基数查询 38s → 4s；代价是部分查询结果需要在 query-frontend 合并，返回的总数据量不变，省下的是求值时间。
