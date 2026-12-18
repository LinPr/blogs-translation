# 我们如何把新的 Prometheus TSDB Grafana Mimir 扩展到 10 亿活跃 series

> 原文标题：How we scaled our new Prometheus TSDB Grafana Mimir to 1 billion active series
> 原文链接：https://grafana.com/blog/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/
> 发布日期：2022-04-09

---

## 核心要点

- 2021 年，Grafana Labs 用单租户 10 亿活跃 series 对 Mimir 做了压测，集群规模为约 1,500 个副本、约 7,000 核 CPU、30 TiB 内存。
- 10 亿「活跃 series」经默认 3 副本复制后，系统内实际是 30 亿 time series，compaction 时再去重回 10 亿；按 20s 抓取间隔折算约 5,000 万样本/秒。
- hash ring over memberlist 的 CPU 占用降低 90% 以上，此前仅传播 ring 变更就吃掉约 2,500 核。
- 新的 split-and-merge compactor 让 compaction 可水平分片，所有 compaction 在 12 小时内完成，保证不会查询到未压实的 block。
- 高基数、CPU 密集型查询平均执行时间降低 10 倍（同一查询从 37.7s 降到 3.9s）；截至文章发布，Grafana Cloud 上 60% 的查询已走分片。
- 异步写 chunk + 抖动把写入 99 分位峰值从 45s 降到 3s；关闭 TSDB isolation 让 ingester 99 分位基线延迟降低 90%；按 zone 滚动发布把 50 小时缩短到 30 分钟以内。

## 导读

「真的能到 10 亿吗？」——这篇是 Grafana Labs 对上一周 Mimir 发布公告的回应，也是少见的、把压测中踩到的坑逐个摊开讲的文章。它的价值不在结论（10 亿确实做到了），而在过程：为了让数字从 2 亿涨到 10 亿，他们改了 hash ring 的消息传递、重写了 compactor、给 chunk 写入加了异步队列、关掉了 TSDB isolation、还把滚动发布从「按副本」改成「按 zone」。每一处改动都有具体的指标改善和上游 PR 链接。读完之后你会对「一个 Prometheus 兼容 TSDB 扩展到大集群时会先在哪里断掉」有一张相当具体的地图。

---

上周，我们[发布了自己的新开源 TSDB](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)——[Grafana Mimir](https://github.com/grafana/mimir/?pg=blog&plcmt=body-txt)，它让你的指标监控可以扩展到 10 亿活跃 series 乃至更多。这次发布收获了大量的关注与兴趣，也带来了一些疑问。具体来说就是：真的吗，10 亿？

是的，真的。

在 Grafana Labs，我们看到越来越多的客户抓取着数亿个活跃 time series，需要一个能可靠存储并查询如此海量数据的方案。我们希望确保运行在 Mimir 之上的 Grafana Cloud 能够从容支撑这样的规模，然后再向客户开放，所以在 2021 年，我们用 10 亿活跃 series 对 Mimir 做了大规模压测。测试过程中我们发现了若干问题，并逐一排查、修复。

这篇文章讲述我们如何把 Mimir 扩展到 10 亿活跃 series、为此付出了什么、遇到了哪些挑战，以及在公开发布 Grafana Mimir 之前取得的优化成果。

## 摘要

2021 年，我们测试了一个单租户拥有 10 亿活跃 series 的 Grafana Mimir 集群。自那次测试之后，我们对 Grafana Mimir 做了大量改进。对于商业客户，我们能够在更高规模上进行测试，并明确以事后公开结果为意图。

跨集群查询（cross-cluster querying）是 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 的一项提升整体可扩展性的功能，不在本文讨论范围内。

你可以通过在一个跨 1,500 个副本、约 7,000 核 CPU、30 TiB 内存的 Grafana Mimir 集群上运行[这个 Grafana k6 脚本](https://github.com/grafana/mimir/tree/main/operations/k6)来复现我们的结果。

## 「10 亿活跃 series」是什么意思？

我们提到用单租户 10 亿活跃 series 测试了 Grafana Mimir，但「活跃 series」到底是什么？

Grafana Mimir 使用如下命名体系：

- **value**（值）是一次测量的结果。例如，某台服务器自启动以来收到的 100 个 HTTP 请求。
- **sample**（样本）是一个值加上该值被测量时的具体时间。例如，某台服务器自启动以来收到的 100 个 HTTP 请求，测量时间为 2022-03-30 13:00 UTC。
- **metric**（指标）是被测量资源的唯一标识。它由指标族名称加上附加的标签构成。例如，`http_requests_total{pod="app-1"}` 和 `http_requests_total{pod="app-2"}` 是来自 `http_requests_total` 指标族的两个不同 metric。
- **time series**（时间序列，简称 series）是 metric 标识与任意数量相关样本的组合。例如 `http_requests_total{pod="app-1"}` 及其样本 100@13:00:00 UTC、105@13:00:15 UTC 等等。
- **active time series**（活跃时间序列，简称活跃 series）是指在最近 20 分钟内至少记录过一个样本的 metric。

对象存储能够持久化几乎任意数量的静态数据。如果你为 100 万个 metric 每 15 秒存储一个样本、持续一年，总共是 20 亿个样本，精确地说是 2,102,400,000 个。这个数字虽然大，但任何一台笔记本电脑都能做到，如果它还能访问对象存储就更是如此。

如果你有很多 churn（指标频繁出现与消失），情况也类似。大量旧 time series 安静地躺在存储里，对写入路径或整体管理没有任何影响；只有在查询时它们才会短暂地变得重要。

本文讨论的是**单个 Grafana Mimir 集群中的 10 亿个*活跃 series***：**即 10 亿个在过去 20 分钟内收到过*样本*的*时间序列***。

由于 Mimir 的冗余度可由用户配置，默认情况下每个样本会写入 3 个 ingester。对 10 亿活跃 series 而言，实际被摄取的是 30 亿 time series，随后在 compaction 时又去重回 10 亿。

在与其他系统比较时，请把这个前提记在心里。

下图是这层换算关系：

![10 亿活跃 series 经 3 副本复制后在系统中是 30 亿 time series，compaction 去重后落盘回 10 亿；按 20s 抓取间隔折算，写入侧约为 5,000 万样本/秒。](/images/posts/grafana/896-how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/01-active-series-path.svg)

## 用 Grafana k6 做压测

为了在如此高规模下运行 Mimir 时发现并修复可扩展性与性能问题，我们搭建了一个测试集群，并用 [Grafana k6](https://k6.io/) 对其持续施压。[我们的 k6 脚本](https://github.com/grafana/mimir/tree/main/operations/k6)既持续写入 series，也随机执行查询，覆盖从低基数到高基数、从短时间范围到长时间范围，以及 range query 与 instant query 两类查询。

我们从相对较小的 2 亿活跃 series 负载开始，在几周时间里逐步加码，一直加到 10 亿活跃 series。

## 在 Grafana Mimir 里扩展到 10 亿活跃 series 需要什么？

支撑 10 亿活跃 series 运行 Mimir 所需的规模……相当大。

Mimir 对收到的 series 做 3 路复制，所以 10 亿*活跃 series* 会变成系统中的 30 亿*time series*，随后在存储中再去重回 10 亿*活跃 series*。本文出现的所有仪表盘展示的都是*活跃 series* 的数量。

此外，假设抓取间隔为 20 秒，集群大约接收 10 亿 / 20s = 每秒 5,000 万个样本。

## 扩展 Grafana Mimir：挑战与改进

本节描述我们遇到的挑战，以及为提升可扩展性和性能所做的修复。

这些改进工作让我们把 Mimir 扩展到 10 亿活跃 series，并满足了测试集群中定义的 SLO：

- 99.9% 的写请求在 10 秒内成功。
- 99.9% 的读请求成功，平均查询时间小于 2 秒。

我们引入的改进包括：

- 通过 memberlist 传播 hash ring 的总 CPU 占用降低 90% 以上
- compactor 改进后，所有 compaction 在 12 小时内完成，因此不会有未压实的 block 被查询
- 高基数与 CPU 密集型查询的执行时间降低 10 倍
- 异步 chunk 写入与抖动改进，把 99 分位延迟峰值从 45s 降到 3s
- 关闭 TSDB isolation，使 ingester 99 分位基线延迟降低 90%
- 多 zone 滚动发布 ingester 与 store-gateway，把发布耗时从 50 小时降到 30 分钟以内

### Hash ring

Mimir 使用 [hash ring](https://grafana.com/docs/mimir/latest/operators-guide/architecture/hash-ring/?pg=blog&plcmt=body-txt) 在某个组件的多个副本之间分担工作。例如，集群中所有 ingester 副本共同构成一个 ingester hash ring，用于对收到的 time series 做分片与复制。

hash ring 是一个借助 key-value 存储在各 Mimir 副本之间共享的数据结构。Mimir 支持 Consul、etcd 或 memberlist（基于 Gossip 协议）。

当 hash ring 存储在 Consul 或 etcd 中时，整个 hash ring 存在单个 key 里，而 Mimir 副本更新 ring 的速率受限，因为 compare-and-swap 操作无法在 key-value 存储中并发执行——这些操作实际上被串行化了。

memberlist 克服了这一限制，也是运行 Mimir 的推荐方式。然而在如此大规模下测试 Mimir 时，我们发现 memberlist 实现中有若干问题，实际上限制了它的可扩展性。

我们发现，当运行一个总计约 1,500 个微服务组件副本的 Mimir 集群时，每个副本仅通过 memberlist 传播 ring 变更就要占用 1.6 到 1.9 个 CPU 核。这意味着总共约 2,500 个 CPU 核被用于通过 memberlist 传播消息。

我们对相关代码做了排查、性能剖析和基准测试，提出了一组大幅降低 CPU 占用的改动。这些改进包括：

- [优化接收路径，不再克隆当前 ring 状态](https://github.com/grafana/dskit/pull/76)
- [减少 Merge() 状态时的分配与拷贝](https://github.com/grafana/dskit/pull/77)
- [在 conflictingTokensExist 中为 token map 引入 sync.pool](https://github.com/grafana/dskit/pull/84)
- [放宽 memberlist 的探测间隔与超时](https://github.com/grafana/dskit/pull/90)
- [无 token 变化时跳过冲突检查](https://github.com/grafana/dskit/pull/91)
- [后续 Merge() 时不再规范化 token](https://github.com/grafana/dskit/pull/93)

例如，下面这组数据展示了我们上线其中一项优化后 distributor 与 querier 的 CPU 占用下降情况。整个优化工作持续了数周，**把通过 memberlist 传播 hash ring 的总 CPU 占用降低了 90% 以上。**

在如此大规模下通过 memberlist 运行 hash ring 时，我们还遇到了进程被随机 OOMKilled 的情况。

我们发现，当通过 memberlist 发送大量消息和/或大消息时，某些数据包会损坏。接收方在解析这类损坏数据包时错误地解码了包内容长度，导致它分配非常大的缓冲区（GB 级别）来存放解码后的内容，于是进程内存耗尽。

我们在一份 fork 出来的仓库里修复了这个 bug（<https://github.com/grafana/memberlist/pull/1>）以便测试，随后向上游提交了 <https://github.com/hashicorp/memberlist/pull/239> 和 <https://github.com/hashicorp/memberlist/pull/260> 来合入修复。

### Compactor

[Mimir compactor](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/?pg=blog&plcmt=body-txt) 负责把 ingester 上传的多个 TSDB block 压实成一个更大的 block。

在为一个拥有数亿活跃 series 的租户运行 compactor 时，我们遇到了几个严重问题。

首先，compactor 跟不上 compaction 的工作量。最初我们运行的是 Grafana Enterprise Metrics 原来的 compactor，它能并发压实覆盖不同时间范围的 block，但压实同一时间范围的 block 非常慢。与此同时，查询未压实的 block 性能极差。

其次，也是最重要的：即使 compactor 能完成 compaction，产出的 block 也是坏的。原因是 TSDB 有一些限制，比如索引最大 64GB，或某些 TSDB 索引段最大 4GB，因为每个索引段的大小是以[索引中的 32 位整数](https://github.com/prometheus/prometheus/blob/release-2.33/tsdb/docs/format/index.md#postings)存储的。

为了突破这些限制，我们构建了一套新的 compaction 算法，称为 split-and-merge compactor，它使同一租户、同一时间范围的 block 压实可以被分片并水平扩展。

下图是它的两段式流程：

![split-and-merge 先把源 block 分成多组、每组独立压实产出 N 个分片，再把同一分片的 block 归并，最终每个 shard 每个时间范围得到一个 block。](/images/posts/grafana/896-how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/02-split-and-merge.svg)

split-and-merge compactor 先把源 block 分成多个组、对每组做压实，并产出 N 个分片；随后属于同一分片的 block 再进一步合并，最终每个分片、每个时间范围得到一个 block。

对每个 split 组和每个 merge 分片，compaction 任务都可以并行执行、分布到多台机器上。例如，下面这组数据展示了 150 个 compactor 副本的 CPU 占用，它们正在为单个拥有 10 亿活跃 series 的租户处理 compaction。

运行 split-and-merge compactor 后，我们成功地为一个拥有 10 亿活跃 series 的测试租户完成了 block 的分片与压实。**所有 compaction 都在 12 小时内完成，从而保证不会有未压实的 block 被查询。**

想进一步了解 split-and-merge compactor，请参阅我们深入剖析 [Mimir compactor 如何工作](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series&plcmt=in-text)的博客，以及 [Mimir compactor 文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/?pg=blog&plcmt=body-txt)。

### 高基数查询

以 10 亿活跃 series 运行 Mimir，不只是要能摄取如此巨大的指标量，还要能有效地查询它们。

Mimir 使用 Prometheus 的 PromQL 引擎，而它是单线程的。单个查询的执行速度受限于单个 CPU 核的速度。这会负面影响高基数或 CPU 密集型查询的性能。

为了突破这一限制，Mimir 结合两种主要策略，把单个查询的执行扩展到多个 CPU 核和多台机器上：

- 按时间对查询分片（time splitting，时间切分）
- 按 series 分片对查询分片（query sharding，查询分片）

时间切分把长范围查询拆成多个查询。如果一个查询跨越数天，它会被拆成多个一天的查询，各自并行执行。

查询分片建立在时间切分之上，把 series 数据集切成更小的片段，这些片段称为分片（shard）。每个分片随后在一个 partial query 中被查询，这些 partial query 分布在多台机器上执行，结果再被聚合，最终把完整查询结果返回给客户端。

我们对查询分片做了大量测试。**我们观察到，高基数与 CPU 密集型查询的执行时间平均降低 10 倍。**

例如，下面这组数据展示了同一个高基数查询、在同一个 Mimir 集群上、分别启用与不启用查询分片的对比（每次测试都在空缓存下运行）。**执行时间从 37.7s 降到 3.9s。**

我们正在努力让更多查询类型支持分片。目前，Grafana Cloud 上运行的客户查询中有 60% 是分片的。

想了解更多，请参阅 [Mimir 查询分片文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=blog&plcmt=body-txt)。

### Ingester 磁盘 I/O 的分布

我们在写入路径上遇到的最棘手问题之一，与 TSDB head chunk 如何写入磁盘有关。

chunk 是一段数据，包含单条 time series 最多 120 个样本。chunk 在写满之前一直保存在内存中，写满后落盘。由于一个 chunk 不能跨越多个 block，在每个 block 的两小时边界处，即使 chunk 没写满也会被强制落盘。

测试环境中我们使用 20 秒的抓取间隔，因此一条 series 的 chunk 需要 40 分钟才会写满。在这种场景下，所有非 churn 的 series 几乎在同一时间填满各自的 chunk，精确地说是在一个 20 秒的窗口内。

在 TSDB 中，把 chunk 写入磁盘的 I/O 操作是同步的，因此在写完之前会阻塞对应的 series。在负载适中的集群里，得益于操作系统内核的写缓冲，这通常不是问题，但在高负载下就可能成为问题。在我们的测试中，当所有 chunk 几乎同时写入时，每个 ingester 每 40 分钟要在几秒内往磁盘写大约 7GB。

下面这组数据展示了我们遇到的写入延迟（单位：秒）。每 40 分钟，99 分位写入延迟就会从约 10ms 飙升到 20s 至 60s 之间。

我们为缓解该问题引入的第一项改动，是给 chunk 的最大容量加抖动。我们不再把它硬编码为 120 个样本，而是[让它可以配置一个抖动](https://github.com/grafana/mimir/pull/495)，以百分比方差表示。思路是通过引入方差，让每个 chunk 在略微不同的时间点写满，从而把 chunk 写入有效地分散到较长的时间段内。

这个抖动（目前仍在使用）部分解决了问题。下面的数据表明，引入抖动后（大约 10:30 上线），每 2 小时的尖峰数量从 3 个减少到 1 个。

之所以只能部分解决，是因为 chunk 不能跨越多个 block。每两小时、在每个 block 时间范围的边界处，所有 chunk 都会被强制关闭并写入磁盘。

为进一步缓解，我们着手把 TSDB 中的 chunk 写入逻辑改为基于队列的方式，由后台进程异步把 chunk 写入磁盘。我们[先在 Mimir 中](https://github.com/grafana/mimir-prometheus/pull/57)完成这项工作，随后提议上游到 [Prometheus](https://github.com/prometheus/prometheus/pull/10051)。

为了测试异步写 TSDB chunk 对写入延迟的影响，我们只把异步写队列部署到 zone-a 的 ingester，zone-b 和 zone-c 继续运行旧代码。下面的数据表明，**异步写队列把 99 分位峰值从 45s 降到 3s。**

> 💡 **译注**：这里两个手段解决的是同一件事的两面。抖动只是把「同时写满」摊平成「错峰写满」，但它治不了两小时 block 边界——因为 chunk 不能跨 block，边界一到必须强制刷盘，那一次尖峰无法靠抖动消除。异步写队列才是根治：把同步阻塞的 I/O 挪到后台队列，写请求不必等磁盘返回。这也解释了为什么作者的部署方式是「只升级 zone-a」，用同一时刻的 zone-b/zone-c 作为对照组，这样测出来的差异才排除了集群整体负载波动的影响。

### Prometheus TSDB 的增强

在把 Mimir 扩展到 10 亿活跃 series 的过程中，我们还遇到了其他一些 TSDB 性能瓶颈与问题，并做了排查与修复。

我们发现在 TSDB WAL 重放期间存在一个竞态条件，它会导致随后从 TSDB head 压实出的 block 包含乱序 chunk。在内部验证修复后，我们提交了一个[上游 PR](https://github.com/prometheus/prometheus/pull/9856) 来修复它。

我们在[这里](https://github.com/grafana/mimir-prometheus/pull/15)和[这里](https://github.com/grafana/mimir-prometheus/pull/19)引入了一些优化标签正则匹配器的技巧，**对我们在 Grafana Cloud 中见到的一些常见正则表达式降低了最多 90% 的 CPU 占用**。我们还在[这里](https://github.com/grafana/mimir-prometheus/pull/66)和[这里](https://github.com/grafana/mimir-prometheus/pull/67)引入了 compactor 打开与写入 block 的并行化支持。我们已经提议把其中一些改动上游化，目前正在讨论它们是否适合 Prometheus 的使用场景（例如[这里](https://github.com/prometheus/prometheus/pull/10116)）。

最后，我们在 Mimir ingester 中关闭了 TSDB isolation。[TSDB isolation](https://grafana.com/blog/2020/05/05/how-isolation-improves-queries-in-prometheus-2.17/?pg=blog&plcmt=body-txt) 是一项在 Mimir 中因分布式架构而未被使用的功能，但它会因 TSDB isolation 锁上的高锁竞争而对写入延迟造成显著的负面影响。**在我们的 10 亿活跃 series 测试集群中，关闭 TSDB isolation 使 ingester 的 99 分位延迟降低了 90%。**

### 多 zone 滚动发布

运行大型 Mimir 集群，即便是发布变更也会带来严峻挑战。当 Mimir 以[微服务模式](https://grafana.com/docs/mimir/latest/operators-guide/architecture/deployment-modes/?plcmt=footer&pg=how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series#microservices-mode)部署时，ingester 与 store-gateway 应当逐个滚动发布，以保证发布期间读写路径不出错。

在一个有 600 个 ingester 的 Mimir 集群中，假设每个 ingester 需要 5 分钟完成滚动（大部分时间花在重放 WAL 上），要把一项变更滚动到所有 ingester 需要 50 小时。这显然无法扩展。

为了加速发布，我们利用了 [Mimir 的 zone-aware replication](https://grafana.com/docs/mimir/latest/operators-guide/configuring/configuring-zone-aware-replication/?plcmt=footer&pg=how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series)。我们不再把 ingester 当作独立个体，而是按 zone 分组处理。在 zone 层面，发布仍然必须串行；而在 zone 内部，任意数量的 ingester 都可以并发发布。

为了协调跨多个 zone 的发布，我们构建并开源了一个通用的 [Kubernetes operator](https://github.com/grafana/rollout-operator)，它支持同一 zone 内多个 StatefulSet Pod 的并发发布，并保证不同 zone 的 Pod 不会同时发布。[Mimir jsonnet](https://github.com/grafana/mimir/tree/main/operations/mimir) 也支持配合 rollout-operator 做多 zone 部署。

用 Grafana rollout operator 在多 zone 中部署 Mimir 后，发布耗时从「副本数量的函数」变成了「zone 数量的函数」。**这把 ingester 的发布从 50 小时缩短到 30 分钟以内。**

下图对比了两种发布策略：

![逐个 ingester 滚动时发布耗时随副本数线性增长（600 × 5 分钟 ≈ 50 小时）；改为按 zone 分组后，zone 内并发、zone 间串行，耗时只与 zone 数相关。](/images/posts/grafana/896-how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/03-multi-zone-rollout.svg)

## 自己用起 Grafana Mimir

想了解更多关于 Mimir 的信息以及如何自行部署：

- [阅读我们详尽的文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)
- [跟随我们的教程上手](https://grafana.com/tutorials/play-with-grafana-mimir/?pg=blog&plcmt=body-txt)
- [报名 4 月 26 日的网络研讨会](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)
- [加入 Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt)

如果你有兴趣帮我们把 Mimir 扩展到下一个数量级，[我们正在招聘](https://grafana.com/about/careers/open-positions/?pg=how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series&plcmt=in-text)！

---

## 总结

- **先看清数字的口径再看结论**：10 亿是「去重后的活跃 series」，不是磁盘上的 series 总数，也不是写入侧的副本数（那是 30 亿）；按 20s 抓取间隔，写入侧约 5,000 万样本/秒。拿这个口径去对比其他系统，才不会被数字误导。
- **大集群最先崩的往往不是存储，而是控制面**：1,500 个副本时，仅 memberlist 传播 hash ring 就吃掉约 2,500 核。这类「元数据同步」的开销通常不在容量规划里，却会随副本数急剧放大。
- **compaction 是 10 亿规模的真实瓶颈**：TSDB 索引段长度的 32 位整数限制会让大 block 直接坏掉，所以 split-and-merge 不只是「更快」，而是让 compaction 可分片、能水平扩展的必要条件——12 小时内压完是查询正确性的前提，不是性能优化。
- **写入延迟的根因常常是「同步点」而不是「吞吐不足」**：chunk 写盘同步阻塞、两小时 block 边界强制刷盘、TSDB isolation 锁竞争，三处都是同步点。抖动只能缓解，异步队列和关掉 isolation 才是消除。
- **发布耗时要与副本数解耦**：按副本滚动是 O(副本数)，按 zone 滚动是 O(zone 数)，这是同一套 zone-aware replication 在运维层面的复用。
- 一句话概括：10 亿活跃 series 不是靠换一个更强的数据库做到的，而是靠把 hash ring、compactor、chunk 写盘、查询执行、滚动发布这五个环节各自的可扩展性瓶颈一个个拆掉。
