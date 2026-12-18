# Cortex 与 Thanos 如何协作，让 Prometheus 的横向扩展惠及所有人

> 原文标题：How the Cortex and Thanos projects collaborate to make scaling Prometheus better for all
> 原文链接：https://grafana.com/blog/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/
> 发布日期：2020-07-17

---

## 核心要点

- Cortex 与 Thanos 的起点几乎相反：Cortex 从第一天就为扩展性与高性能设计、只能整体部署、采用 push 模型；Thanos 先求运维简单与成本可控、可增量上线、原先只有 pull 模型。
- 一年之内两者互相靠拢：Thanos 通过新增 receiver 组件支持 push，Cortex 则推出单进程模式、移除部分外部依赖并重写文档。
- Cortex blocks storage 直接复用 Thanos 的 blocks shipper、bucket store、compactor，把时序数据连同索引一起放进对象存储，从而不必再维护 Cassandra / DynamoDB / Bigtable 这类索引库。
- 大规模 Cortex 集群已在承载数千万到上亿活跃 series 的情况下做到 p99.5 查询延迟低于 2.5s。
- 协作是双向的：Cortex 侧向 Thanos 贡献了 index / chunks / metadata 的 memcached 缓存，Thanos 侧让 Cortex 省下从零重写的成本，双方又共同压测了底层 TSDB。
- 代价是改动链路变长：改 Thanos → backport 回 Cortex → Loki 还依赖 Cortex，一次修复可能跨三层项目。

## 导读

这篇是 PromCon Online 2020 上「Sharing is caring」演讲的文字版，回答的问题是：两个都在解决 Prometheus 扩展性、路线却完全不同的 CNCF Sandbox 项目，为什么最终选择了合作而不是竞争。结论是分工收敛——Cortex 把自己最擅长的缓存与性能工程带进 Thanos，Thanos 把自己优雅的存储设计带进 Cortex，而 Cortex blocks storage 就是这种交换的产物。读完你会拿到两条路线的具体差异、blocks storage 复用了哪几个组件、以及维护者在「直接 fork 跑得更快」的诱惑面前为什么坚持 upstream first。

---

[Cortex](https://cortexmetrics.io) 和 [Thanos](https://thanos.io) 是两个非常出色的 Prometheus 横向扩展方案，现在已有许多公司在生产环境大规模运行它们。这两个项目同属 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/#)，但最初的技术路线与设计哲学并不相同：

- Cortex 从第一天起就是为可扩展性和高性能设计的，而 Thanos 最初更关注运维简单与成本效益。
- Thanos 可以增量上线——先在你的 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all&plcmt=in-text) 服务旁边跑一个 Thanos sidecar，之后按需再加别的组件；Cortex 则是全有或全无（all-or-none）的哲学。
- Cortex 基于 push 模型（Prometheus 服务 remote-write 到 Cortex），而最初的 Thanos 只有 pull 模型（Thanos querier 在查询时从 Prometheus 拉取 series）。

![两条路线的初始分歧：Cortex 以扩展性优先、走 push 与独立索引库，Thanos 以运维简单优先、走 pull 与纯对象存储。](/images/posts/grafana/456-how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/01-compare.svg)

但随着时间推移，两个项目开始互相学习、甚至互相影响，这些差异也缩小了。Thanos 现在可以通过新引入的 [receiver 组件](https://thanos.io/components/receive.md/)支持 push 模型，并在可扩展性和性能两方面做了大量改进。同样，Cortex 的运维复杂度也显著降低：我们引入了单进程模式，去掉了部分外部依赖，还花了不少力气改进文档。

在 [PromCon 2019](https://promcon.io/2019-munich/talks/two-households-both-alike-in-dignity-cortex-and-thanos/) 上，Cortex 的联合创始人 Tom Wilkie 和 Thanos 的联合创始人 Bartek Plotka 做过一场精彩的[演讲](https://grafana.com/blog/2019/11/21/promcon-recap-two-households-both-alike-in-dignity-cortex-and-thanos/?pg=how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all&plcmt=in-text)，讲的是 Cortex 与 Thanos 的异同。本周的 [PromCon Online](https://promcon.io/2020-online/talks/sharing-is-caring--leveraging-open-source-to-improve-cortex---thanos/) 上，Bartek 和我（新晋的 Cortex 与 Thanos 维护者）决定做一场续集，聊聊过去一年里这种协作是如何变得更紧密的。

以下是回顾。

## 走向更紧密协作的第一步

Cortex 过去需要两套后端存储来保存时序数据：一个对象存储，用来放压缩后的时间戳—数值对（chunk）；以及一个索引存储，用来按 series 的 [labels matchers](https://prometheus.io/docs/prometheus/latest/querying/basics/#time-series-selectors) 查回这些 chunk。

这套架构行之有效且扩展性极好；我们见过大规模的 Cortex 集群承载着数千万到上亿的活跃 series，p99.5 查询延迟低于 2.5s。然而，在本地自建一个又大又能扩展的索引存储（例如 Cassandra）会带来相当可观的运维复杂度，而放在云服务上（例如 AWS DynamoDB 或 Google Bigtable）又会带来相当可观的运维成本。

大约一年前，在 Cortex 社区里，我们开始头脑风暴：能不能干脆不跑索引存储，把所有时序数据都放进对象存储？

我们本打算独立设计，但一直很欣赏 Thanos 在 [store 组件](https://thanos.io/components/store.md/)里解决这个问题的方式。所以，**与其重复造轮子并和 Thanos 竞争，为什么不直接和他们协作**、帮他们把这个组件做得更好？

[Cortex blocks storage](https://cortexmetrics.io/docs/blocks-storage/)——Cortex 的另一种存储引擎——就是这样诞生的，与 Thanos 的更紧密协作也由此开始。

> 💡 **译注**：真正拖垮一套自建 Prometheus 长存储的往往不是对象存储，而是索引存储。chunk 可以无脑丢进 S3，但「哪条 series 的哪个时间段的 chunk 在哪个 key 上」需要低延迟的倒排查询，于是必须养一套 Cassandra 或 DynamoDB——容量规划、多副本、扩容、region 迁移，全是持续的运维负担。blocks storage 的思路是把索引和 chunk 一起写进对象存储、再由查询侧按 label 裁剪和下载，本质上是**用查询时的带宽换运维时的复杂度**；这也是它能把 Cortex 的入门门槛从「运维一支存储团队」降到「有一个 bucket」的原因。

## 协作，天啊！

与 Thanos 协作到目前为止是**一段美妙的经历**。大家友善、开放、技术过硬。其中当然有强烈的意见，但这些意见并不固执，最终决策都以 Cortex 和 Thanos 的共同利益为准。

但说实话！**协作与共享有时也很艰难**，竞争的阴影总在拐角处。

达成共识要花很长时间，你必须说服更大一群人。两个项目在策略上也有差异，所以我们向 Thanos 提的任何改动都必须对两个项目都成立，并且不能在性能或维护负担上带来任何明显的退步。

而且有些改动最终要走两步：你先向 Thanos 提 PR，合并之后再把这些改动 backport 回 Cortex。更别说对 Prometheus 的贡献了，那条链还要长一步。而你知道 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all&plcmt=in-text) 是依赖 Cortex 的吧？它的链路更长，是的，我有时能体会到他们的痛。

走最短路径的诱惑非常大。也许你不把改进或修复 upstream，事情也做完了；也许你只是把它们往后推（我们都清楚，一旦推后就永远不会做）；又或者你采取极端做法，fork 一整个包来提速。

但**我们不是为协作而协作**。我们协作与共享，是因为我们在意彼此，也因为相信每个项目得到的东西大于我们各自贡献之和。

我们不断分享想法、成功与失败的故事、生产问题、优化技巧和设计原则。我们并不一定在所有事情上意见一致，但这种围绕项目多个方面的开放对话帮我们打开思路、拓宽视野、学到东西。**分享即学习**。

你问有没有例子？我正等着你问呢！

### 缓存制胜！

Cortex 在激进缓存上有相当长的历史。在 Cortex 里，凡是计算或运维上昂贵的东西都会被缓存。Tom 的口头禅是：如果什么东西慢，那多半是因为你没在它前面放足够的缓存。

当我们开始构建 Cortex blocks storage 时，我们发现 Thanos store 不支持共享缓存，这里还有改进空间。

过去几个月里，我们在 Thanos 中为 index cache、chunks cache 和 metadata cache（bucket 对象的内容、属性与列表）引入了 memcached 支持。在大规模测试 Cortex blocks storage 时，我们从中看到了巨大的收益，无论是查询性能还是 bucket API 调用次数的下降。

### 天哪，Thanos 真优雅！

Thanos 的配置很优雅：紧凑、一致、易于上手。Cortex 的配置出自不同的设计原则，允许你对每一项做细粒度调优——这在搭建大型生产集群时非常强大，但也让入门更难。

我们从 Thanos 身上学到很多，并在 Cortex 1.0 里显著改进和简化了 Cortex 的配置，不过这项工作仍在进行中。我们在更好的默认值、[文档](https://cortexmetrics.io/docs/configuration/configuration-file/)和一致性上都下了功夫。

一个例子是 Cortex 做 DNS 服务发现（例如 memcached 集群节点）的方式。以前这里没有统一方案，不同 Cortex 组件支持的服务发现要按各自的方式逐个配置。最近我们开始迁移到 [Thanos 的 DNS 服务发现](https://thanos.io/service-discovery.md/)，它配置起来简单而有效。

### 给我速度！

优化是没有终点的过程。你可能把整个职业生涯都花在优化一段代码上，到最后一天上班还会发现新技术。所以分享经验非常重要，而我们确实分享了很多。

你知道在基数极高的 label 名上做正则匹配很慢，而像 `.*foo` 或 `foo.*` 这种正则里带字面量的常见写法可以[用简单的](https://github.com/prometheus/prometheus/pull/7453) [`strings.HasPrefix()`](https://github.com/prometheus/prometheus/pull/7453) [或](https://github.com/prometheus/prometheus/pull/7453) [`strings.HasSuffix()`](https://github.com/prometheus/prometheus/pull/7453) [大幅优化](https://github.com/prometheus/prometheus/pull/7453)吗？我们原先不知道，是从 Loki 那里学来的！

又或者你知道，如果你提前知道输入 `Reader` 的大小，常用的 `ioutil.ReadAll()` 在内存分配上其实很糟糕，但[有个简单的修法](https://github.com/thanos-io/thanos/pull/2807)？这也是从 Loki 学来的。老实说，在性能优化这件事上，Loki 团队是顶尖的。非常敬佩！

这些只是几个例子。但重点不在于某一次优化，而在于把学到的东西分享出去，并把你的发现 backport 到其它项目。

### Cortex blocks storage

最后但同样重要：Cortex blocks storage 是构建在几个核心 Thanos 组件之上的——blocks shipper、bucket store 和 compactor。

借助 Thanos，我们很快拿到了可用的概念验证，也避开了一些早期阶段的坑。如果我们从零开始造一切，我相当确定今天我就不会站在这里讲新的 Cortex blocks storage 有多酷了——很可能我们还在造它。

反过来说，Thanos 的代码也因此被跑得更多，我们顺手发现并修复了一些问题，而且——如前所述——我们把一些速度上的改进（比如缓存）回馈了过去。

另外，由于 Thanos 的存储基于 Prometheus TSDB，Cortex blocks storage 也就基于 TSDB，所以我们顺带帮着跑和压测了 TSDB。我们找到了并修复了一些 bug 和瓶颈，显然还会继续做下去，因为我们在意。非常在意！

> 💡 **译注**：这里值得留意的是「backport」在协作里的真实成本。blocks storage 用的 compactor、bucket store 都在 Thanos 仓库里，Cortex 只是消费方：任何针对 Cortex 场景的改动都必须先在 Thanos 合入，再回来适配，因为一旦在 Cortex 侧私有 fork，版本就永久分叉——Thanos 后续的 bug 修复再也进不来。维护者愿意忍受这条长链，是因为分叉的代价不是一次性的，而是每次升级都要重新付一遍。

## 收尾

**开源太棒了**。

对我来说，开源是协作最美的表达之一。一群背景各异、来自世界各地的人聚在一起，为更广大的社区构建东西。

协作不容易，但绝对值得。很难想象未来 Cortex 与 Thanos 之间的协作会变少。毕竟，**赢球的阵容不要动**。

保重，注意安全；如果你想一起做点更大的事，[加入我们](https://grafana.com/about/careers/?pg=how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all&plcmt=in-text#career-opportunities)！

---

## 总结

- **选型看的是起点而不是终点**：今天两者的能力已经高度重叠（都支持 push 与 pull、都能上对象存储、都有降低部署门槛的手段），差异更多体现在成熟度与运维习惯上，而不是「能不能做」。
- **blocks storage 的价值在 TCO 而非功能**：它把索引也放进对象存储，用查询侧的带宽与延迟换掉了索引库的运维成本，适合已经有成熟对象存储、但没有专职存储运维团队的组织。
- **共享缓存是规模化的关键补丁**：Thanos store 原生不带共享缓存，Cortex 团队补上的 memcached 支持同时降低了查询延迟和对象存储 API 调用量——大规模部署下后者常常是账单的主要来源。
- **别低估协作的链路成本**：Prometheus → Thanos → Cortex → Loki 是一条真实的依赖链，一个修复可能要跨三四个仓库、几周时间；fork 跑得快，但每次上游升级都要重付一次代价。
- 一句话：这两个项目的竞争力不在于谁取代谁，而在于把「扩展 Prometheus」这件事拆成可复用的组件，让每个下游只写自己那一段。
