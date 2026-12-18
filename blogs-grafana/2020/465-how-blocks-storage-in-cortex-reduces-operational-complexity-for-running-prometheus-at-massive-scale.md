# Cortex 的 blocks storage 如何降低大规模运行 Prometheus 的运维复杂度

> 原文标题：How blocks storage in Cortex reduces operational complexity for running Prometheus at massive scale
> 原文链接：https://grafana.com/blog/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/
> 发布日期：2020-07-30

---

## 核心要点

- 旧架构需要两套后端存储：对象存储放 chunk（压缩后的时间戳-值对），外加一套索引存储用于按 label matcher 查 chunk；索引存储是运维复杂度与功能缺失的根源。
- 新 blocks storage 把时间序列全部以 TSDB block 形式放进对象存储，彻底去掉索引存储依赖，同时支持按租户保留期与删除。
- 关键实现来自 Thanos 的三个组件：shipper、bucket store，以及 Prometheus TSDB 本身；最初的 PR（#1695）由 Thor Hansen 提出，之后又花了 9 个月——新增可分片的 compactor 与 store-gateway、补三层缓存（index、chunks、metadata）——才做到能稳定、能扩展。
- 写入侧默认每 2 小时生成一个 TSDB block 并上传；复制因子通常为 3，因此单个 ingester 彻底宕机不会丢数据，WAL 只是防御集群级故障的最后一道防线。
- 读取侧由 query frontend 做按天切分与时间戳对齐，querier 对 store-gateway 返回的 block ID 做一致性校验，缺失 block 会重试其他 store-gateway，全部失败则查询失败——正确性优先于可用性。
- Grafana Labs 已在数千万活跃序列的集群上运行数月，同源 10M 序列双写对比（query-tee）中 blocks storage 的性能劣势并不明显。

## 导读

这篇文章回答的是一个很具体的问题：Cortex 已经能撑住数亿活跃序列、P99 查询延迟 2.5 秒以内，为什么还要换掉后端存储？答案是索引存储带来的运维负担——它难扩、难维护，还让「按租户设置保留期」「删除数据」这类功能根本无法实现。作者是 Cortex 维护者，他完整讲了 blocks storage 的来龙去脉：从 Thanos 借来了什么、新增的 compactor 与 store-gateway 各干什么、写路径与读路径上数据如何流转、以及那个「要么查全、要么报错」的一致性校验为什么值得。读完你能判断自己的 Cortex 部署该不该迁到 blocks，以及迁移过程中哪些参数（block 周期、复制因子、缓存层）真正影响稳定性。

---

[Cortex](https://cortexmetrics.io) 是 **Prometheus 的长期分布式存储**。它提供水平扩展能力、高可用、多租户，以及在查询高基数序列或大时间范围时[极快的查询性能](https://grafana.com/blog/2019/12/18/even-more-blazin-fast-promql/?pg=how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale&plcmt=in-text)。

今天，已经有大型 Cortex 集群在存储数千万到数亿条活跃序列，99.5 分位查询延迟低于 2.5 秒。然而，支撑这种规模的架构本身可能带来可观的运维复杂度，并让「按租户设置保留期」「删除数据」这类功能的实现变得困难。

这篇博客里，我要讲讲过去一年我们在 Cortex blocks storage 上做的工作，正是为了解决这个问题。

## 背景

典型的部署方式是：一台或多台 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale&plcmt=in-text) 服务器配置为把抓取到的序列 remote-write 到 Cortex，然后把 Grafana（或你惯用的查询工具）配置为从 Cortex 查回数据。在这种场景下，Prometheus 可以设置非常短的保留期，因为所有查询实际上是由 Cortex 自己服务的。

Cortex 暴露的是 100% 兼容 Prometheus 的 API，因此任何能查询 Prometheus 的客户端工具，都能用它对着 Cortex 跑一模一样的查询。

**Cortex 历史上需要两套后端存储**：一套对象存储放压缩后的「时间戳-值」对的 chunk，一套索引存储用于按序列的 [label matchers](https://prometheus.io/docs/prometheus/latest/querying/basics/#time-series-selectors) 查找这些 chunk。

这套架构能跑，而且扩得很好。但运行一套规模大、可扩展的索引存储会带来显著的运维复杂度；而把每个序列的 chunk 存进 chunk 存储，每天会产生数百万个对象，也让「按租户设置保留期」「删除数据」这类功能难以实现。

> 💡 **译注**：为什么索引存储是「运维复杂度」的代名词，而不仅仅是「多一个组件」？因为 Cortex 的索引是分片写入、跨副本强一致（默认用 Bigtable/Cassandra/DynamoDB 一类 KV 存储）的，它的容量规划、分片再平衡、schema 版本升级都必须和 chunk 存储解耦推进；一旦索引 schema 要动，往往要双写过渡数周。更麻烦的是「删除」：chunk 是按序列+时间范围寻址的，删掉 chunk 对象很容易，但索引里那条「序列 → chunk 位置」的映射还留着，读者依然会去读一个不存在的 chunk。把数据改成「每天一批不可变的 block」，删除就退化成删除整块或按块内的 time range 做墓碑——这才是 blocks storage 顺带解锁按租户保留期的真正原因。

## 寻找解决方案

大约一年前，在 Cortex 社区里，我们开始琢磨：能不能干脆不再运行索引存储，而是把所有时间序列数据都以 block 的形式存进对象存储？

然后有一天，神奇的事情发生了：[Thor Hansen](https://github.com/thorfour) 突然提交了一个 [PR](https://github.com/cortexproject/cortex/pull/1695)，引入了一个基于 Prometheus TSDB 和几个 Thanos 核心组件（shipper 与 bucket store）的替代性 Cortex 存储引擎。

虽然那只是个概念验证，但这个 PR 看起来很有前途，它证明了：在不牺牲让 Cortex 成名的两个核心特性——可扩展性与性能——的前提下，移除索引存储依赖是可行的。

之后我们又花了 9 个月的硬仗，才把 blocks storage 稳定下来并扩展到生产规模。我们引入了两个新的 Cortex 服务——compactor 和 store-gateway——并给它们加上了分片能力；加了三层缓存（index、chunks 和 metadata 缓存）；把 Cortex 的大部分特性回移了过来，比如限流和运维工具；还做了数不清的优化和 bug 修复。

今天，Cortex blocks storage 仍被标记为 **experimental**，但在 Grafana Labs，我们已经在几个集群里大规模运行它，并且预计很快就会把它标记为 stable。

准备好钻进兔子洞，看看 Cortex blocks storage 目前的状态了吗？我们开始吧！

## 一万英尺视角

除了 blocks storage 额外使用的两个服务——compactor 和 store-gateway——之外，Cortex 在 chunks（默认）与 blocks 两种存储下的架构变化不大。

为了表述清晰，下面我会把各个 Cortex 服务当作独立微服务来讨论，但请记住 Cortex 也支持所谓的单进程模式（single binary mode），所有这些服务都藏在一个进程里，方便部署和扩展。无论你以微服务模式还是单进程模式部署 Cortex，内部各服务之间交互的架构都不会变。

### 写路径

下图是写路径的四个环节：

![Cortex blocks storage 的写路径：Prometheus 经 remote-write 推到 distributor，distributor 分片并以 3 倍复制投递给 ingester；ingester 每 2 小时产出一个 TSDB block 上传到对象存储，并多保留一段时间供 querier 与 store-gateway 发现。](/images/posts/grafana/465-how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/01-architecture.svg)

**distributor** 是写路径的入口。典型部署是在一组 distributor 前面放一个负载均衡器，你的 Prometheus 服务器通过负载均衡器 remote-write 到 distributor。

distributor 负责校验收到的序列与样本，然后对它们分片，并复制到一组 ingester 上。

最后，**ingester** 负责把收到的序列写入长期存储。为此，每个 ingester 会为每个租户打开一个专属的 TSDB，样本被追加进去。收到的样本既保存在内存中，也写入 write-ahead log（WAL），用于在 ingester 突然终止时恢复内存中的序列。

当新的 TSDB block 被创建时——默认每两小时一次——内存中的样本会被周期性地刷到磁盘，WAL 也随之截断。每个新建的 block 随后被上传到长期存储，并在 ingester 里多保留一段时间，好让 querier 和 store-gateway 有足够时间发现存储上的新 block。

考虑到收到的样本是被 distributor 复制到 ingester 上的——通常复制因子为 3——完全丢失单个 ingester 不会导致任何数据丢失，因此 WAL 并不是必需的。但 WAL 被当作最后一道防线，用于应对多个 ingester 同时失效的情况，比如整个集群范围的故障。

> 💡 **译注**：这里有个容易踩的坑：既然复制因子是 3，为什么还要留 WAL？因为复制因子防的是「单机故障」，而 WAL 防的是「同一时刻多个副本全灭」——滚动重启时如果一个一个来，永远用不上 WAL；但如果整个可用区掉电，三个副本可能同时消失，此时内存里的最后两小时样本就只能靠各自磁盘上的 WAL 恢复。所以「WAL 不重要」是错觉，它的价值恰恰在你不希望发生的那一天。

### 读路径

**query frontend** 是读路径的入口。典型部署是在两个 query frontend 前面放一个负载均衡器，Grafana（或你惯用的查询工具）通过负载均衡器对 query frontend 发起查询。

query frontend 是第一层查询优化的地方。给定一个大时间范围的查询，比如 30 天，query frontend 会把它切成 30 个查询，每个覆盖 1 天。切分后的每个查询由 querier 并发执行。

query frontend 还提供其他能力，比如对齐起止时间戳让查询可被缓存，以及支持部分结果缓存。这些特性合在一起，让周期性重复的查询快到极致。

**querier** 负责执行单个查询。它对对象存储中 TSDB block 的元数据有完整视图（例如每个 block 的 ID 与样本的 min/max 时间戳），并通过周期性扫描 bucket 保持这份视图更新。（它前面还有一层缓存。）

查询时，querier 直接从 ingester 取近期尚未刷盘的样本，通过 **store gateway** 从对象存储取更老的样本。取到的序列与样本会被去重，然后交给 PromQL 引擎执行查询。

为了从**长期存储**取样本，querier 会分析查询的起止时间范围，算出所有已知的、在该时间范围内至少包含一个样本的 block 列表。拿到这个 block 列表后，querier 再算出持有这些 block 的一组 store-gateway 实例，向每个匹配的 store-gateway 发请求，要求取回该起止时间范围内、匹配查询的所有序列的样本。

发给每个 store gateway 的请求里包含「期望被查询」的 block ID 列表，store gateway 返回给 querier 的响应里包含「实际被查询」的 block ID 列表。querier 对从各 store gateway 收到的响应做**一致性校验**，以确保所有期望的 block 都被查过了；如果没有，querier 会尝试从其他 store gateway 取缺失 block 的样本；如果所有重试之后一致性校验仍然失败，查询执行也会失败。**正确性始终是有保证的。**

> 💡 **译注**：这个「返回实际查了哪些 block」的设计，是为了解决分片后的 store-gateway 拓扑漂移问题。block 到 store-gateway 的映射会随扩缩容、副本重平衡而变化，querier 自己算出的那组实例可能刚好在它算完之后就不再持有对应 block 了。如果只回一句「查完了」，querier 无法区分「查完了且是全的」和「查完了但漏了一块」——前者返回结果，后者会静默地少一段数据，这是监控系统最不能接受的错误类型。让接收方回报自己实际覆盖的范围，是把「部分失败」显式化，代价是失败重试会拉长尾延迟。

## 总结

在 Grafana Labs，我们已经在拥有数千万活跃序列的集群里运行 blocks storage 好几个月了，信心相当高。作为工程师，我们习惯把注意力放在问题和待改进项上，但如果拉远看大图，它的状态相当不错！

举个例子：过去几个月我们做了一个实验，把完全相同的一批序列（约 10M 活跃序列）同时写进两个 Cortex 集群，一个跑 chunks 存储，一个跑 blocks 存储。所有查询都通过 [Cortex query-tee](https://cortexmetrics.io/docs/operations/query-tee/) 同时发给两个集群，让它们在性能上直接对打。blocks storage 的表现并没有差多少——你自己看吧！

后续几周的博客里我们会展开更多细节，但在收尾之前，我要说明：这些工作绝不是一个人的独角戏。它是一群人协作的成果，包括 Peter Stibrany（Cortex maintainer）、Ganesh Vernekar（Prometheus maintainer）、由 Bartek Plotka（Thanos 合著者）带领的 Thanos 社区、Cortex 社区，以及我。事实上，这项工作开启了 Thanos 与 Cortex 两个项目之间更紧密的协作，[Bartek 和我最近在 PromCon Online 上聊过这件事](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale&plcmt=in-text)。

能每天和这么优秀的人一起工作，真的很棒，我非常感激有机会站在他们身边。如果这一切听起来有意思，考虑[加入我们](https://grafana.com/about/careers/?pg=how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale&plcmt=in-text)：我们在招人！

最后提醒一句：如果你在找一个能横向扩展 Prometheus 的托管方案，Cortex 正是驱动 [Grafana Cloud Hosted Metrics for Prometheus](https://grafana.com/docs/grafana-cloud/metrics/prometheus/?pg=how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale&plcmt=in-text) 服务的底层技术。去看看！

感谢阅读，回头见！

---

## 总结

- **迁移的真正动机是功能，不只是运维**：去掉索引存储确实降低了复杂度，但更关键的是 block 这种「不可变、按时间切」的布局让按租户保留期与删除第一次变得可实现。
- **两个新服务是架构上的必然后果**：compactor 负责在对象存储侧合并 block、去重并执行保留策略；store-gateway 负责把对象存储里的 block 暴露成可查询的索引。没有它们，querier 就得自己扫全量 bucket，成本不可接受。
- **默认 2 小时 block 周期是一个权衡点**：周期短则数据更快可查、故障恢复更快，但对象数更多、compactor 压力更大；周期长则相反。这个值直接影响「数据多久之后能从对象存储被查到」。
- **一致性校验意味着可用性让步**：缺失 block 时查询会失败而不是返回部分结果。设计上这是对的，但排障时要清楚：查询报错可能不是 Prometheus 语义问题，而是 store-gateway 分片漂移或 block 上传延迟。
- **experimental 不等于不能用**：Grafana Labs 自己在数千万序列规模上跑了数月，并用 query-tee 与 chunks 存储做了同源对比；但生产采用前仍应把单进程模式与微服务模式的差异、以及缓存层的容量规划纳入评估。
- 一句话：blocks storage 把 Cortex 从一个「能扩但难维护」的 Prometheus 后端，变成了一个「按天切片、按块管理」的对象存储系统。
