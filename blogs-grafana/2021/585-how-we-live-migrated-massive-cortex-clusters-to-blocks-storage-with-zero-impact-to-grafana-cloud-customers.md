# 我们如何把超大规模的 Cortex 集群在线迁移到 blocks 存储，且对 Grafana Cloud 客户零影响

> 原文标题：How we live-migrated massive Cortex clusters to blocks storage with zero impact to Grafana Cloud customers
> 原文链接：https://grafana.com/blog/how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers/
> 发布日期：2021-01-29

---

## 核心要点

- 2021 年 1 月 20 日 15:01 UTC，Grafana Labs 最后一个跑在 chunks 存储上的 Cortex ingester 被终止，标志着数十个 Cortex 集群全部切到 blocks 存储。
- 迁移前用「影子集群」提信心：把生产写流量用 Envoy HTTP mirroring 复制、读流量用 Cortex query-tee 复制到并行集群，比对查询结果与耗时，blocks 在响应时间上胜出。
- 在线迁移靠三件事：querier 配置双存储引擎同时读 chunks 与 blocks、查询时合并去重、ingester 滚动更新时先把 chunks 全部 flush 再以 blocks 配置重启。
- 历史数据不能等 retention 自然过期——chunks 存储成本显著更高，且「无 metric name 的查询」等特性只有 blocks 支持，所以必须全量重写。
- 为此自研 blocksconvert：scanner 产出待办计划、scheduler 分发、builder 池并发转换，水平扩展，跑了几个月才把整个长期存储转完。
- 整个 blocks 存储从 2019 年末做到 2021 年初，历时约一年半；期间为绕开对象存储限流做了 bucket index，为多租户隔离引入 shuffle sharding。

## 导读

这是一篇少见的、把「数据库换引擎」这件事完整讲透的工程复盘。它回答的问题是：当一个支撑着大量客户可观测性栈的时序数据库要换掉底层存储引擎时，怎么做到既不停机、也不丢数据、还让用户完全察觉不到。作者的答案分三层：先用影子集群把新旧两套系统放在真实流量下对打，再用 querier 双读 + ingester 滚动切换完成在线迁移，最后用 blocksconvert 把 PB 级历史数据重写一遍。读完你能拿到一套可复用的迁移方法论，也能理解 chunks 与 blocks 两种存储引擎在成本、能力上的真实差异。

---

1 月 20 日，15:01 UTC。我坐在家里的办公室，盯着屏幕，看着一个 pod 被终止，心里五味杂陈，还有点怀旧。

我们有成千上万个 pod 在不停地启停，我肯定不是天天盯着它们看，那这一个为什么特殊？正在终止的 `ingester-0` pod，是 Grafana Labs 基础设施里最后一个跑在 chunks 存储上的 Cortex ingester。它是旧与新、过去与未来之间的分水岭。

今天我想跟你分享这个故事：我们如何把几十个 Cortex 集群在两种不同的存储引擎之间在线迁移，并且对客户零影响。

## 需要一个计划

作为一名软件工程师，我对数据库既着迷又真心害怕。它们通常是复杂、承载关键业务的系统，存着海量数据，而数据丢失的阴影永远悬在头顶。

[Cortex](https://grafana.com/oss/cortex/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text) 也不例外——它是用来横向扩展 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text) 的开源项目，也是 [Grafana Cloud Hosted Metrics](https://grafana.com/products/cloud/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text) 的底座。各种规模的大量公司都把 Grafana Cloud Hosted Metrics 当作可观测性栈的核心，我们服务出一次事故，就会严重影响他们的运营。赌注很高。

作为 Cortex 的维护者，我在 2020 年的大部分时间都花在[开发新的 blocks 存储引擎](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text)上，到年中时，[进展已经成形](https://grafana.com/blog/2020/08/12/scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text)。在 Grafana Labs，我们开始规划生产环境的铺开。我们内部已经在用它了，这给了我们一些关于稳定性、正确性和性能的信心，但这还不够。在迁移生产集群之前，我们想要更高的信心。

我们需要一个计划。

## 建立信心

于是我们想到了**影子集群**（shadow cluster）这个办法。

我们挑了一个生产集群，搭起一套跑 blocks 存储的并行 Cortex 集群，把生产流量全部镜像到影子集群上。而且我们对多个集群都这么做。

我们用 [Envoy 的 HTTP 流量镜像](https://cortexmetrics.io/docs/operations/requests-mirroring-to-secondary-cluster/)功能把写请求镜像到影子集群，又搭了一个 [Cortex query-tee 服务](https://cortexmetrics.io/docs/operations/query-tee/)来镜像读请求，然后比对查询的响应时间与结果。我们基本上是让旧的 chunks 存储和新的 blocks 存储在性能上直接对打，同时确认查询结果一致。在响应时间上，blocks 存储的查询胜过 chunks。

跑影子集群是一种昂贵的测试方式，但在我看来，它是提升信任度的终极解法。影子集群跑了数周之后，我们到了转折点，有了足够的信心开始生产迁移。

![影子集群：生产集群保持原样，写请求经 Envoy mirror、读请求经 query-tee 复制到并行的 blocks 集群，两边的查询结果与耗时被逐条比对。](/images/posts/grafana/585-how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers/01-shadow-cluster.svg)

## 在线迁移

Cortex 接收由 Prometheus 或 [Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text) 推送进来的时间序列，进入一个叫 distributor 的服务，由它把序列分片、复制到一组 ingester 上。

ingester 把序列保存在内存里，并定期把这些序列刷到长期存储。查询时，querier 从 ingester 取最近的样本，从存储取更老的数据。

要把一个 Cortex 集群从 chunks 在线迁移到 blocks，我们必须让 ingester 改为写 blocks 而不是 chunks，让 querier 能同时从 chunks 和 blocks 读序列（无论数据来自 ingester 还是长期存储），并在查询时合并、去重样本。

我们[就是这么做的](https://cortexmetrics.io/docs/blocks-storage/migrate-cortex-cluster-from-chunks-to-blocks/)！我们在 Cortex 里引入了一个特性，可以配置一个用于查询的 secondary storage engine；把 querier 配成同时查 chunks 和 blocks；然后渐进地推一次配置变更，让 ingester 从 chunks 切到 blocks。在滚动更新期间，一个 ingester 会在关闭时把内存里的所有 chunks 刷到存储，然后以新配置重启，之后新收到的序列就用 blocks 存。

这套流程我们测了无数次。测试时我们注入了故障。我们还准备了一套紧急回滚流程，也同样演练了多次。

这是一个漫长但受控的过程，每个集群都要花好几天。很累，但绝对值得！

![迁移窗口期的查询路径：querier 开了 secondary storage engine 后同时读两套引擎，最近的样本来自 ingester、历史数据来自对象存储，最后在查询层合并并去重。](/images/posts/grafana/585-how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers/02-dual-read.svg)

## 大规模长期存储迁移

到这儿你可能会问：长期存储里的历史数据怎么办？

我们有两个选择：让它继续以 chunks 存在，等 retention 到期自然消失；或者把所有 chunks 转成 blocks。很遗憾，第一个选项其实不算选项。

chunks 存储比 blocks 存储贵得多，而且我们有些特性（比如不带 metric name 的查询）只有 blocks 存储支持。我们并不想留着历史遗留的 chunks，让自己没法继续在 blocks 上创新。

> 💡 **译注**：chunks 是 Cortex 早期的存储格式——ingester 把内存里的样本按时间窗口压成 chunk，直接以独立对象写进 bucket，索引放在单独的 index 存储（Bigtable、Cassandra、DynamoDB）里。blocks 则借用了 Prometheus TSDB 的格式：一个 block 覆盖两小时，内含 chunk 文件、索引和元数据，索引就躺在对象存储里。这个差别解释了「为什么贵」：chunks 的每次写入都是一堆小对象，还要额外维护外部索引；blocks 是攒够两小时再一次性上传大对象，索引跟着 block 走。也正是索引在对象存储里，才让 blocks 能做「不带 metric name 的查询」——它可以直接扫索引，而 chunks 的索引结构必须靠 metric name 定位。

唯一真正的选项，是把所有历史数据从 chunks 重写成 blocks。这是一次巨大的操作。我们说的是海量数据，而且——你猜怎么着？我们搭了一个分布式系统，去迁移另一个分布式系统里的数据。Inception（盗梦空间）！

[blocksconvert 工具](https://cortexmetrics.io/docs/blocks-storage/convert-long-term-storage-from-chunks-to-blocks/)就是这么诞生的。它本质上是一个可水平扩展的系统：scanner 产出一份待办工作计划，然后 scheduler 把工作分发给一组 builder。

![blocksconvert 的流水线：scanner 扫描 chunk 索引生成待转换清单，scheduler 按租户与时间片切分任务，builder 池并发把 chunk 转成 block 并写回同一个对象存储 bucket。](/images/posts/grafana/585-how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers/03-blocksconvert.svg)

这次转换我们跑了好几个月。从小规模开始，验证正确性，修 bug、解瓶颈，然后逐步扩容。就在上周，随着最后一个集群迁移完成，我们把整个长期存储都转成 blocks 了！

## 执行才是全部

Cortex blocks 存储的开发始于 2019 年末，差不多是一年半以前。Grafana Labs 和社区都投入了巨大的努力。

我们是迭代着做出来的。从一个概念验证开始，验证想法，然后发现并修复了无数 bug、可扩展性和性能问题。这一路上，我们不得不在对象存储之上构建 [bucket index](https://cortexmetrics.io/docs/blocks-storage/bucket-index/) 来绕开限流，又引入了 [shuffle sharding](https://cortexmetrics.io/docs/guides/shuffle-sharding/)，把一个 Cortex 集群扩展到大量租户、并隔离他们的工作负载。

回头看，这次迁移到 blocks 的过程规划得一丝不苟，执行得也很有耐心。我为社区和 Grafana Labs 完成的工作感到非常自豪，也对我们正在头脑风暴的未来工作感到兴奋。

敬请期待！blocks 存储只是一个闪亮未来的开始——大规模存储与查询 Prometheus 指标的未来！（如果这项工作让你觉得兴奋，[我们正在招人](https://grafana.com/about/careers/?pg=blog&plcmt=in-text)。）

*我们刚刚[发布了新的 Grafana Cloud 免费与付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-we-live-migrated-massive-cortex-clusters-to-blocks-storage-with-zero-impact-to-grafana-cloud-customers&plcmt=in-text)，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **迁移的上限由「信心」决定，不由「代码」决定**：blocks 引擎在内部已经用了一段时间，真正卡住上线的是「敢不敢动生产」；影子集群用真实流量对打数周，把这个心理门槛换成了可测量的比对结果。
- **在线换引擎的关键是「双读共写」的过渡态**：querier 同时读两套引擎并在查询层合并去重，ingester 关闭时先 flush 再以新配置重启——任何时刻都不存在「既读不到旧数据、也读不到新数据」的窗口。
- **历史数据不会自己消失，只会自己变成负债**：chunks 不只是贵，它还锁住了能力（如无 metric name 的查询）。等 retention 过期看似省事，实际是让技术债继续复利。
- **迁移工具本身也得能水平扩展**：PB 级数据靠单进程转是算不出来的，scanner/scheduler/builder 的三段式拆分让转换可以按租户、按时间片并行推进，也让「先小规模验证正确性，再逐步扩容」成为可能。
- **别忽略过程中长出来的基础设施**：bucket index 与 shuffle sharding 都是被这次迁移逼出来的副产品，它们后来成了 blocks 存储能承载多租户大规模负载的前提。
- 一句话：这次迁移没有魔法，只有「影子集群验证 + 双读过渡 + 分布式重写」三步，以及一年半的耐心。
