# Grafana Mimir：维护者全盘托出

> 原文标题：Grafana Mimir: Maintainers tell all
> 原文链接：https://grafana.com/blog/grafana-mimir-maintainers-tell-all/
> 发布日期：2022-05-04

---

## 核心要点

- Mimir 是 Grafana Labs 自研的下一代时序数据库，单租户可稳定支撑 **10 亿条 active series**——单租户（而非全集群总量）是最难分片的口径。
- 突破 TSDB 天花板靠两件事：**split-and-merge compactor** 把一个时间段的 block 拆成多块，绕过 64GB 索引上限；**query sharding** 把单条 PromQL 按 series 切分到多核 / 多机，通常带来约 **10 倍**、极端查询最高 **40 倍**的提速。
- PromQL 引擎是单线程的，机器再大也只用一个核——这是 Mimir 做 query sharding 的直接动机。
- 独立成项目而非回馈 Cortex，公开的理由是「敏捷性 + 竞争」，同时把原本闭源的企业版能力开源出来。
- 项目名 Mimir 来自北欧神话中以智慧著称的智者，同时满足 LGTM 栈「以 M 开头」的命名规则。
- 路线图上是通用时序库（支持 OpenTelemetry / Graphite / Datadog 指标）与「Mimir autopilot」，目标是接近零运维。

## 导读

这是一期播客的文字整理，主角是 Mimir 的两位维护者 Marco Pracucci 和 Cyril Tovena。它不像官方发布稿那样只讲特性，而是把「为什么这么设计」摊开来说：TSDB 的索引上限在哪里、单线程 PromQL 有多憋屈、拆 block 和拆查询各解决哪一半问题。读完你能拿到一套判断标准——什么规模的租户该用 Mimir，什么情况下扩机器根本没用。文中还顺带解释了 Mimir 这个名字、k6 压测 10 亿 series 的做法，以及团队对运维自动化的野心。

---

和所有北欧神明、漫威反派一样，每个开源项目都有一个精彩的起源故事。

最新一期 [「Grafana's Big Tent」](https://bigtent.fm/) 播客就提供了这种「代码背后」的视角，讲述 Grafana Mimir 的构建历程——这是 Grafana Labs [在 3 月推出的](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=grafana-mimir-maintainers-tell-all&plcmt=in-text)水平可扩展、高性能的开源时序数据库。

在「[Grafana Mimir: Maintainers tell all](https://bigtent.fm/4)」这一期里，Big Tent 主持人 Tom Wilkie 和 Mat Ryer 请来了 Grafana Labs 的两位工程师、同时也是 Mimir 维护者的 Marco Pracucci 和 Cyril Tovena，深入探讨这个最新开源项目的规划与实现。

在这一期里，你会了解到我们为什么要做 Mimir、如何扩展到 [10 亿条 active series](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=grafana-mimir-maintainers-tell-all&plcmt=in-text)、像 [split-and-merge compactor](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=grafana-mimir-maintainers-tell-all&plcmt=in-text) 这样的新特性、团队正在做的未来功能，以及我们为什么把项目命名为 Mimir（「我个人其实一直在游说叫 Mjölnir，索尔的锤子，」Tom 说）。

*说明：本文字幕稿为篇幅与清晰度做过编辑。*

## Grafana Mimir 是什么？

**Marco：** Mimir 是一个面向 Prometheus 及更多场景的下一代时序数据库。它是我们在 Grafana Labs 打造的时序数据库，高可用、水平可扩展、支持多租户、有持久化存储……并且在长时间范围查询上有着极快的性能。

**Tom：** 你提到高扩展性。那是什么意思？它来自哪里？

**Marco：** 我们看到越来越多的客户在采集和查询指标时需要巨大的规模。整个行业对指标规模的需求都在增长，而这种量级在几年前还是不可想象的。当我们跑 Grafana Mimir 时，说的是单个租户、单个客户超过 10 亿条 active 时间序列。

**Tom：** 十亿。

**Marco：** 我以前都不知道十亿有几个零。

**Tom：** 这是美式的十亿，对吧？所以是九个零。不是英式的十亿，那是十二个零。……Cyril，Mimir「极快性能」那部分指的是什么？

**Cyril：** 现在有越来越多客户希望跨多个集群查询，比如跨集群。所以单次查询里出现高基数数据是常态，Mimir 就是为满足这种需求而设计的。你可以跨大量 series、大量集群、大量 namespace 查询，比如拿到整个集群或跨多个集群的信息。

**Tom：** 别人问我时，我总是引用一句话：我们用的这些技术让某些高基数查询快了 40 倍。

**Marco：** 每次聊到这个数字都在涨。[笑]

**Tom：** 是吗？

**Marco：** 是的，我们从 10 开始，然后 20、30、40。它一直在变大。

**Tom：** 那是几个月前的事了。在我看到的结果里，有一个查询快了 40 倍。

**Marco：** 有些边缘情况确实变得很快。但我们通常观察到的是，用 query sharding 大约快 10 倍。

**Mat：** 什么是 query sharding？这里面发生了什么？

**Cyril：** 思路是我们把一条查询并行化。到目前为止，我们其实只是按天或按时间并行化一条查询。但在 Marco 说的那种情况——一个集群里有 10 亿条 active 时间序列——按时间切分就不够了。所以你需要能按数据切分，我们把这叫做 shard。一个 shard 实际上是一组 series。我们要做的是在一组选定的 series 上执行 PromQL。比如我们用 16 个分片，每个只处理 1/16 的数据，然后在前端把数据重新合并起来，你就能把查询加速 16 倍——或者据说 40 倍。

> 「我们一直在想办法把（功能）以开源形式发布出去。所以我们做 Mimir 的原因之一，就是把我们构建的核心技术放到更多人面前。」**——Tom Wilkie**

## 扩展性上限：Mimir vs. Cortex vs. Thanos

**Marco：** 我们在扩展性上发现了不同的（瓶颈）。首先，要理解这些限制，需要先理解数据是怎么存的。Cortex、Thanos 以及 Mimir 都用 Prometheus TSDB 把指标数据存进长期存储。基本上，Prometheus TSDB 按时间对数据分区，给定时间段的数据存进一个叫 block 的数据结构。而在 block 内部，有一个用于查询这些数据的索引，以及真正的时序数据——它们是压缩过的 chunk。现在我们发现了一些限制。TSDB 索引有一些众所周知的限制，比如索引不能超过 64GB；甚至在索引内部，它分为多个 section，某些 section 不能大于 4GB。

> 💡 **译注**：这两个数字不是随手定的。Prometheus TSDB 的索引文件会被 mmap 到内存，内部用 32 位偏移量在 postings 等 section 中寻址，单个索引文件与单个 section 因而都有地址空间上的硬边界。也就是说，瓶颈不在磁盘大小，而在索引格式本身——「把块写大一点」这个方向根本走不通，只能让一个时间段对应多个块，查询时再把它们当作一个逻辑序列合并。这也是为什么 split-and-merge 被称作算法而不只是压缩策略：它把单块的格式上限，换成了查询侧的合并成本。

最终这意味着，对某个租户或某个客户能存多少指标是有限制的。在 Mimir 里，我们引入了一个新的 compactor，我们称之为 split-and-merge 压缩算法，它基本上让我们能突破这些限制。我们不再为某个客户或租户的某个时间段只保留一个 block，而是把数据分片成多个 block，想分多少块就分多少块，从而突破单 block 或单 block 索引的限制。另一个我们发现的、同样是众所周知的问题是：写入数据——即便是非常大的数据量——并不算复杂，但要让这些数据被快速查回来，事情就棘手多了。

我们遇到的一个主要扩展性瓶颈是 PromQL 是单线程的。所以如果你跑一条查询、一条复杂查询、一条要命中大量指标的查询，你的机器有多大都没用，你有多少 CPU 也没用。引擎只会用一个 CPU 核。我们其实想充分利用我们或客户手上的全部算力。于是我们做了 query sharding，它让单条查询可以跨多台机器、或多个 CPU 核执行。

**Tom：** 有了新的 split-and-merge compactor，现在的上限是什么？比如我能建多大的集群，或者一个租户能有多大？

**Marco：** 没有哪个系统能无限扩展。每个系统总有局限。目前我们跑 Grafana Mimir，单租户最高到 10 亿条 active 时间序列。「单租户」在这里是关键，因为如果你有 10 亿条时间序列、但分散在 1000 个不同租户上，那每个租户就很小了，对吧？每个租户只有 100 万条 series。我强调「单租户 10 亿条」，是因为在 Cortex、Thanos 甚至 Mimir 的语境下，这是最难拆分、最难分片的单位。

**Tom：** 所以我们测到了 10 亿，我们也不认为它是无限的。它介于 10 亿和无穷之间。

**Cyril：** 而且我们也用 [Grafana k6](https://k6.io/) 测过。我们在 k6 里做了一个扩展，用来发送 Prometheus remote write 数据。这些都是开源的，任何人都可以在家试，看看它怎么扩展。你只需要大量 CPU 才能达到发送 10 亿条 series 的算力。

**Marco：** 还有内存。[笑]

**Tom：** 这期播客里我们还没提过 Grafana k6。那是什么？

**Cyril：** Grafana k6 是我们的负载测试工具。它有两个产品。一个是 k6 CLI，你可以在里面定义一个测试计划，CLI 通过运行你的测试计划来自动对你的应用做负载测试。这个计划可以是发送指标，也可以是压测你的电商网站。另一个产品是 Grafana k6 Cloud，它用同样的计划，但在云上运行，这样你可以真正扩展负载测试的规模。

**Mat：** 顺便说一句，k6 用的是 [testify](https://github.com/stretchr/testify)，那个很流行的 Go 测试包。

**Tom：** 哦，Mat，你为什么在这里提这个。

**Mat：** 因为 Prometheus 也在用它……哦，而且它是我写的。

**Tom：** 哦，原来如此。

**Mat：** 本质上，没有我，写 Go 代码的人都没法确认自己的代码能跑。[笑]

**Tom：** 你把每个 if 语句从三行缩成了一行。

**Mat：** 我省下了好多行。想想省了多少磁盘空间。

**Tom：** 还有那些被你解放了的大括号！

## 为什么要建一个新开源项目？

**Tom：** 我们为什么选择把 Mimir 做成一个独立项目？为什么不直接把这些改进回馈给 Cortex？

**Cyril：** 我觉得有两个答案。一是指标领域竞争非常激烈，所以我们想建一个新项目。我们曾是 Cortex 最大的维护者和贡献者，有自己的项目给了我们更多敏捷性，也帮我们确保其他竞争者不会免费利用我们的工作。另一个答案是，我们有很多原本闭源的功能，我们想把它们开源出来，让其他人使用和试验。

**Marco：** 公平地说，那是一个非常艰难的决定，全是权衡。核心是找到一个模式，让我们在商业上成功的同时，保持大部分代码开源。在 Grafana Labs 推出 Mimir 这个第一方项目，我们认为它相当好地落在了这个权衡之中。

**Tom：** 我们聊到的很多要加到 Mimir 里的功能、很多我们写好的代码，我想值得说明的是，这些我们之前都为 Grafana Enterprise 产品和 Grafana Cloud 产品做过。很多想法是在闭源环境里构建的，而作为 Grafana Labs 这家公司，我们真的很希望这些东西是开源的。我们一直在寻找把它们以开源形式发布出去的办法。所以做 Mimir 的部分原因，就是把我们构建的核心技术放到更多人面前。

**Marco：** 我们发布 Mimir 时，反复被问到的一个问题是——作为 Cortex 用户或社区用户——「我能切到 Mimir 吗？能升级吗？它有多稳定？」好消息是，我们在 Mimir 里发布的这些功能，已经在 Grafana Labs 的生产环境跑了几个月，覆盖各种规模——从小集群到非常大的集群，包括前面提到的 10 亿 series 集群。这也是我们对这个系统稳定性有信心的原因。

**Cyril：** 它是经过实战检验的。

> 「我们想继续坚持自己的 big tent 理念……目前 Mimir 聚焦于 Prometheus 指标，但我们希望 Mimir 能支持 OpenTelemetry、Graphite 或 Datadog 的指标。」**——Marco Pracucci**

## Mimir 这个名字怎么来的？

**Tom：** 我们有这套 LGTM 战略，也就是 logs、graphs、traces 和 metrics。日志系统 Loki 以 L 开头，绘图系统 Grafana 以 G 开头，追踪系统 Tempo 以 T 开头……而指标系统 Cortex 以 C 开头。所以它必须以 M 开头。然后我们回溯到北欧根源，找一个以 M 开头、来自神话的词，于是就想到了 Mimir。我个人其实一直在游说叫 Mjölnir，索尔的锤子。

**Mat：** 那挺酷的。不过难拼写。

**Tom：** Mimir 是北欧神话中以知识和智慧著称的人物，他在一场战争中被斩首。Odin 随身带着 Mimir 的头，它会向他诵读秘密的知识与建言。

**Mat：** 那他最后会变成漫威里的反派吗？

**Tom：** 大概会。

## Grafana Mimir 即将到来的新功能

**Mat：** 未来有什么计划？能聊聊、给大家透露一点吗？

**Marco：** 我们有大计划。首先，我想我们会继续坚持 big tent 理念，我们希望 Mimir 成为通用时序数据库。目前 Mimir 聚焦于 Prometheus 指标，但我们希望 Mimir 能支持 OpenTelemetry、Graphite 或 Datadog 的指标。这是我们已经在做的事，很快就会在 Mimir 中提供。

**Cyril：** 我很喜欢查询性能，所以我要讲两个未来想做的改进。在 Loki 的 LogQL 里，我们在研究拆分 instant range 查询。如果你有一个时间跨度很大的 range vector，比如 30 天，那会非常慢。我们希望能够拆分 instant 查询。我们现在在 Loki 里就是这么做的，因为 30 天的数据量相比指标里能有的样本量可能是巨大的。我们肯定会[把这个功能]移植回 Mimir。

和 Marco 一起做 query sharding 时，我们发现了一些问题和实现方式，是我们想做的。我们希望让 TSDB 具备 shard 感知能力，也就是能够从索引里直接请求某个特定 shard，或者一开始就能定位某个 shard 的数据。显然，我认为把它带进 Mimir 的最好方式，是把它上游到 Prometheus，所以这是我们肯定可以尝试去做的事。

**Marco：** 另一个在不久的将来你可能期待有大改进的领域，是 Mimir 的可运维性。我们已经提到过，我们简化了大量配置，让 Mimir 很容易跑起来。但和任何分布式系统一样，长期维护仍需要一些投入——想想版本升级、扩容、为不同租户微调限额之类的事情。所以我在这个项目上的一个大梦想，是有一个 Mimir autopilot，尽可能接近「零运维」地运行和维护一个规模化 Mimir 集群。

**Mat：** 太好了，拜托了！

**Marco：** 这件事说起来很容易，做起来非常难，但我们有一些想法。Grafana Labs 内部已经在讨论，如何显著改善规模化下的运维。

**Cyril：** 这非常有意思。我们目前有 Red Hat 团队，他们实际上成了 Loki 项目的成员，正在为 Loki 做一个 operator。我觉得他们的目标和 Marco 你刚描述的一样。他们想让规模化的 Loki 运维变得超级简单，尤其是升级集群或维护集群。也许这东西也可以复用。

**Marco：** 我觉得在 Grafana Labs 工作最酷的事情之一，就是有大量的跨团队（协作）。举一个例子：Cyril 先在 Loki 里做了 query sharding，然后才在 Mimir 里做。之后他带着「如何成功构建 query sharding」这一包知识来找我和 Mimir 团队的其他人，然后我们也把它做进了 Mimir。我们互相学习，而 autopilot 会是另一个向其他团队学习的好机会。

**Cyril：** 其实我们（在 Mimir 里）把 query sharding 做得比 Loki 里更好。所以我现在有点嫉妒。

**Tom：** 那你得回去把它 backport 到 Loki。

**Cyril：** 嗯，我现在正在做。

**Tom：** 然后等你想出在 Loki 里怎么做得比 Mimir 更好，你还得回来把改进带回 Mimir。

*别错过「Grafana's Big Tent」的最新节目！你现在可以在 [Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129) 和 [Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615) 上订阅我们的新播客。*

## 总结

- **两个瓶颈、两把刀**：吃规模的上限来自「单个 block 的 64GB 索引」与「单线程 PromQL」，Mimir 分别用 split-and-merge compactor 和 query sharding 应对，缺一不可。
- **10 亿是单租户数字**：判断规模要看最大单租户而非总量，1000 个租户各 100 万条 series 与单个租户 10 亿条，是完全不同的工程问题。
- **40 倍是极端值**：日常可预期的加速约 10 倍，引用性能数字时应区分「典型」与「最佳案例」。
- **开源与商业的权衡**：独立成项目既是为敏捷性与竞争考虑，也是把原本闭源的功能开源出去的路径；Marco 强调这是个很艰难的取舍，目标是商业成功与代码开源同时成立。
- **下一步看通用性**：从「Prometheus 指标专用」走向「通用时序库」（OTel / Graphite / Datadog），以及 autopilot 降低规模化运维成本。
