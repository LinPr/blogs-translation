# PromCon 回顾：两个家族，同样尊贵——Cortex 与 Thanos

> 原文标题：\[PromCon Recap\] Two Households, Both Alike in Dignity: Cortex and Thanos
> 原文链接：https://grafana.com/blog/promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos/
> 发布日期：2019-11-22

---

## 核心要点

- Cortex（2016 年，Julius Volz 与本文作者发起）与 Thanos（2017 年，Fabian Reinartz 与 Bartłomiej Płotka 发起）解决的是同一组三个问题：跨 Prometheus 的全局视图、无空洞的高可用、长期存储，但走了完全相反的架构路线。
- 第一个分歧是数据流向：Thanos 让 Querier 向边缘 Prometheus「fan-out」拉数据（加 sidecar），Cortex 让边缘 Prometheus 用 remote_write 把数据 push 到中心集群。
- 这个方向决定了可用性边界：Thanos 在广域网中断时，最近 2 小时的数据可能查不到；Cortex 的 push 模型下，边缘失联前推上来的数据仍可查，代价是要自己运维一套 Cortex 集群和存储。
- 第二个分歧是去重位置：Thanos 在查询侧跨两个副本读并合并结果（用启发式挑数据以避免空洞），Cortex 在写入侧去重、只存一份，靠「最近一次 push + 超时」选举主副本。
- 成本与性能的取舍很直白：Cortex 用托管 NoSQL 存索引（Bigtable / Cassandra / DynamoDB），每 GB 更贵但每 IOP 更便宜，TCO 高于 Thanos 式方案，换来查询性能与扩展性优势。

## 导读

这篇文章要回答的是「Cortex 和 Thanos 到底该选哪个」，但作者（Cortex 发起人之一 Tom Wilkie）没有给结论，而是把三个具体问题拆开，逐个对比两条路线的选择：数据往哪个方向流、去重发生在写入还是查询、长期存储把持久性责任交给谁。每个对比都能落到一句可检验的话上——比如「广域网断掉时你还能不能查最近两小时的数据」。读完你不仅能判断两个项目的差异，还能理解为什么同一批 Prometheus 代码可以被组装成两种如此不同的系统，以及为什么这两个团队后来开始互相借代码。

---

*本文是 Bartek Płotka 和我在 [PromCon 2019](https://promcon.io/2019-munich/talks/two-households-both-alike-in-dignity-cortex-and-thanos/) 上所做演讲的整理稿。*

Cortex 是一个可水平扩展、集群化的 [Prometheus](https://grafana.com/oss/prometheus/?pg=promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos&plcmt=in-text) 实现，目标是让用户在一个地方看到所有 Prometheus 指标的全局视图，并为这些指标提供长期存储。Thanos 是一个更新的项目，目标是解决同样的挑战。本文比较这两个项目，看看同一个问题如何能有两种完全不同的解法。

Cortex 项目由 Julius Volz 和我于 2016 年发起，2018 年进入 CNCF sandbox。Thanos 由 Fabian Reinartz 和 Bartłomiej Płotka 于 2017 年发起，2019 年进入 CNCF sandbox。两者都用 Go 编写，[托管在](https://github.com/thanos-io/thanos)[GitHub](https://github.com/cortexproject/cortex) 上，并且大量复用了 Prometheus 的代码库。两个项目想解决的是同一组问题：所有指标的全局视图、无空洞的高可用监控、长期存储。

## 1. 全局视图：跨多个 Prometheus 服务器查询

Prometheus 是拉取式（pull-based）监控系统；因此 Prometheus 服务器必须和它监控的任务、基础设施部署在一起。当你的应用只部署在一个区域时，这套模型工作得非常好；当你开始跨多个区域部署，就需要在每个区域都有 Prometheus 服务器。而当你想要一条覆盖两个区域数据的查询时，你做不到。这就是 Cortex 和 Thanos 要解决的第一个问题。

Thanos 复用你现有集群里现有的 Prometheus 服务器。一个新的无状态服务 Thanos Querier 把查询「fan-out」到这些已有的 Prometheus 服务器上。这些已有的 Prometheus 服务器需要额外部署一个 sidecar（Thanos Sidecar）与它们并排运行，来处理这些查询。

在 Cortex 里，请求的流向正好相反——你现有的 Prometheus 服务器用 Prometheus 内置的 remote-write 能力，把数据推送到一个中心化的、可扩展的 Cortex 集群。中心 Cortex 集群存储所有数据，并在「本地」处理查询。

这就带来第一个取舍：查询性能与可用性。用 Thanos 时，chunk 数据必须从「边缘」位置拉回中心位置，也就是你的 Thanos querier 运行的地方。如果这条广域网链路中断，你的查询性能和可用性就会受影响。最坏情况下，最近 2 小时的数据可能查不到。而 Cortex 依赖 push 模型把数据集中聚合，当某个边缘位置不可用时，截至那一刻的所有数据在中心仍然可查。反过来说，用 Cortex 你需要在 Prometheus 部署之外再管理一套独立的 Cortex 集群和存储——而 Thanos 是复用你已有的部署。

![同一个问题的两种解法：Cortex 让边缘 Prometheus 把数据 push 到中心集群，Thanos 让中心 Querier 向边缘 Prometheus 拉取查询，数据流向相反决定了各自在广域网故障下的可用性边界。](/images/posts/grafana/302-promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos/01-compare.svg)

> 💡 **译注**：这里的「最近 2 小时」不是随口给的数字，而是 Prometheus 的设计参数——本地 TSDB 的 head block 覆盖最近约 2 小时（默认 block 范围 2h），Thanos Sidecar 在块落盘上传前只能通过 remote-read 从 Prometheus 实时读这段数据。所以广域网一断，历史块在对象存储里仍然可查，恰恰是还没上传的那段「最新数据」查不到。这也解释了为什么两种架构的差异只在故障场景下才显现——正常时它们给出的图看起来一样。

## 2. 高可用 Prometheus：图上不能有空洞

Prometheus 以单进程运行在单台机器上；如果这台机器故障、操作系统要升级、或者 Prometheus 需要重启，你的图上就会出现空洞。为了绕开这一点，最佳实践是在每个区域部署一对 Prometheus 服务器；如果其中一台挂了，另一台会继续抓取你的任务并存储指标。但这没有解决空洞问题——开箱状态下，Prometheus 并不提供合并多个副本数据的方法。

而 Thanos 做到了！Thanos 的 querier 会同时从两个副本读取数据，并把这些指标合并成一个不包含空洞的结果。由于两个副本之间天然会有轻微不同步，Thanos 使用[一种启发式规则来决定展示哪些结果，以避免空洞](https://github.com/thanos-io/thanos/blob/master/pkg/query/iter.go#L458)。

Cortex 走的是另一条路。由于每个副本都在把样本推送到中心 Cortex 集群，Cortex 会对这些流去重，只存储一份。Cortex 依靠跟踪来自每个副本的最后一次 push，并用一个简单的超时来「选举」另一个副本作为 master。

两套系统最终给出的体验非常相似：Grafana 上没有空洞的图。

## 3. 长期存储：为长期分析保留数据

Prometheus 的设计目标是尽量少依赖；它用本地网络采集指标，把数据存在本地磁盘上。尽管它的存储格式几乎支持无限期保留，真正可靠的长期存储仍需要考虑磁盘故障、副本复制和恢复。

Thanos 把 Prometheus 的 TSDB 块卸载到对象存储；支持 [7 种不同的对象存储](https://github.com/thanos-io/thanos/blob/master/docs/storage.md#configuration)。2 小时长的块在本地构建完成后，由 Thanos sidecar 上传到对象存储。一个独立的微服务——Thanos Store Gateway——负责处理针对对象存储中这些块的查询。块持久性的责任被交给对象存储——这是明智的选择，因为把副本复制和修复做对非常困难。

Cortex 采用类似思路，把持久性和副本复制的责任交给托管服务。关键差异在于：Cortex 把单个 Prometheus chunk 存进对象存储，把自定义索引存进 NoSQL 存储——回想一下，一个 TSDB 块是来自多个时间序列的 chunk 集合，并附带了索引。在 Grafana Labs，我们把索引和 chunk 都存进一个 Google Bigtable 集群，同时也支持 Cassandra 和 AWS DynamoDB。

比较这些方案，归根到底就两件事：成本与性能。两套系统都用托管服务，也都能只依赖一个组件运行起来。托管 NoSQL 存储（如 Google Bigtable 或 AWS DynamoDB）每 GB 存储的成本通常高于对象存储（如 Google Cloud Storage 或 AWS S3），但每个 IOP 的成本通常更低。这确实会导致 Cortex 式系统的 TCO 高于 Thanos 式系统。另一方面，Cortex 用 NoSQL 存储做索引，在查询性能和扩展性上更有优势。

> 💡 **译注**：为什么 Cortex 绕不开 NoSQL 索引？因为它按「单个 chunk」粒度往对象存储里写，没有 TSDB 块那样的整体结构，查询时要先回答「哪些 series 在哪个时间范围、落在哪些 chunk 上」。这个映射必须能按 series + 时间范围做随机查找，对象存储的 list 操作承担不了。代价就是索引量和索引成本随 series 数量和 chunk 数量增长——这也是后来 Cortex / Loki 系项目持续在索引上做优化的根本原因。

## 未来的协作

由于 Cortex 和 Thanos 两个项目目标相同、都大量使用现有的 Prometheus 代码库，而且两位维护者都住在伦敦，过去一年我们的协作越来越多。

协作的第一个例子是：我们让 Cortex 的 query frontend——一个为 PromQL 查询加速的缓存与并行化服务——也能用于 Thanos。你可以在我们之前的博客文章[《How to Get Blazin' Fast PromQL》](https://grafana.com/blog/2019/09/19/how-to-get-blazin-fast-promql/?pg=promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos&plcmt=in-text)里读到更多。能把这类优化带给更广的用户群，我们非常兴奋，也欢迎贡献来改进对 Thanos 的支持。

协作的第二个例子是让 Cortex 能够使用 Thanos 的「块存对象存储」方案，通过复用 Thanos 现有代码来实现。感谢 [DigitalOcean 的 Thor](https://github.com/cortexproject/cortex/pull/1695) 为此付出的实际工作。虽然它还没完全准备好用于生产，但我们对它将给 Cortex 带来的 TCO 改善非常兴奋，并希望能与 Thanos 团队紧密合作改进扩展性和性能。

我总是惊讶于两组不同的工程师能为同一批问题想出完全不同（但愿也同样有效）的解法。在 Grafana Labs，我们用 Cortex 支撑 [Grafana Cloud](https://grafana.com/products/cloud/?pg=promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos&plcmt=in-text) 的 Prometheus 服务，而最近也开始在内部用 Thanos 来监控它。我很期待 Cortex 和 Thanos 的未来。

## 总结

- 判断两个项目的差异，只要记住一条主轴：数据是 push 到中心（Cortex），还是中心 pull 边缘（Thanos）。这条主轴直接决定了广域网故障时谁能查到最新数据。
- 两者都解决了 Prometheus 的三个原生缺口（无全局视图、副本不去重、无真正的长期存储），因此「图上看起来一样」；差异只在故障场景、成本和运维负担上体现。
- 去重的实现位置不同：Thanos 在查询侧跨副本合并并用启发式规则选数据，Cortex 在写入侧只留一份并用超时选举 master——前者对上层的查询成本更高，后者对写入路径的一致性要求更高。
- 成本结论要连带边界一起记：Cortex 式方案 TCO 更高是因为索引必须放托管 NoSQL，收益是查询性能与扩展性；如果你的规模不需要这个索引能力，Thanos 式方案的性价比更好。
- 这篇文章本身是个信号：两个竞争项目开始互相移植代码（query frontend 给了 Thanos，blocks 存储给了 Cortex），说明在 Prometheus 长期存储这件事上，社区当时更倾向于共享组件而非各自重造。
