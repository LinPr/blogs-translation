# 应对指标过载：深入解析 Adaptive Metrics

> 原文标题：Addressing metric overload: a deep dive on Adaptive Metrics
> 原文链接：https://grafana.com/blog/addressing-metric-overload-a-deep-dive-on-adaptive-metrics/
> 发布日期：2024-10-05

---


## 核心要点

- 但这可能带来时序数据的爆炸式增长，进而导致成本升高与信号被淹没
- 很多时序数据库，包括 Prometheus——以及任何想模仿 Prometheus 的数据库——都要求每条序列有唯一的 label 集合
- 也许你可以把聚合做得更激进一些，因为你从 float histogram 迁移到了 native histogram——这与 Oren 提到的 histogram 基数问题有关
- 也许在你完成迁移后，Adaptive Metrics 会注意到「嘿，那个旧的普通 histogram 现在没人用了，可以扔掉」，即便你并不控制产生这些数据的应用
- 目前我们在每个工作日早上应用最新建议，已经这么做很久了

## 导读

谈到指标，开发团队常有「宁可多收、不可遗漏」的心态，什么都采集。但这可能带来时序数据的爆炸式增长，进而导致成本升高与信号被淹没。（全文分 4 个小节展开。）

---

这是我们看到许多用户面临的挑战，因此我们开发了 [Adaptive Metrics](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——Grafana Cloud 中的一项能力，通过把未被使用或部分未被使用的指标聚合为更低基数的版本，帮助你削减成本。

Adaptive Metrics 是最近一期「Grafana's Big Tent」的主题，节目由 Grafana Labs 工程总监 Mat Ryer 主持。本周与他同席的是 Patrick Oyarzun 与 Mauro Stettler，两位都是参与 Adaptive Metrics 工作的 Principal Software Engineer。同场还有 TeleTracking 生产力工程（Productivity Engineering）软件工程总监 Oren Lion，该公司用这项能力[把 Grafana Cloud 指标开支削减了 50%](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/?pg=addressing-metric-overload-a-deep-dive-on-adaptive-metrics&plcmt=in-text)。

本文分享节目前半段的一些亮点，重点是各组织面临的问题以及 Adaptive Metrics 如何帮忙。你也能一窥 Adaptive Metrics 背后的工程师对未来的规划；不过如果你想了解更多——比如 Adaptive Metrics 源自一场 hackathon、以及 Mat 想在播客里搞软件开发的尝试——请去看完整节目。你还会听到更多关于路线图的内容，以及开发和维护这项能力所涉及的技术挑战。

*说明：以下内容摘自「Grafana's Big Tent」第二季第 4 集的亮点。为篇幅与清晰起见，下面的文字稿经过编辑。*

## 指标是怎么快速堆起来的

**Oren Lion：** 我的发现是，40% 的时序来自自定义指标，另外 60% 来自依赖项的指标。为了让你有个概念，这里举一个自定义指标的具体例子。我有 200 个微服务，每个服务产生 500 条时序，并且扩到三个 pod。所以那个集群推送 300 条时序——也就是 300,000 条。但假设我们迁移到新集群做蓝绿部署，那段时间就推送 600,000 条时序。再看依赖项，PromTail 以 daemon set 运行，所以每个节点一个 pod。在 40 节点的集群上，每个 pod 发布 275 条时序，那就是 10,000 条时序。

那么我们是怎么到一百万条时序的？又快又容易。当你和团队一起工作时，会发现他们确实在设计、在思考如何监控自己的服务和依赖项，但他们没能估好、也没能跟踪监控一个服务的成本。

**Mat Ryer：** 这是个棘手的问题，因为你并不总能知道以后会需要什么。所以肯定存在这种心态：「全录下来吧，宁可多不可少。」

**Oren：** 这是个啰嗦程度（verbosity）的问题。而控制啰嗦程度是个可观测性问题。看看日志和指标。对日志，你用日志级别来解决啰嗦程度的问题……指标也有啰嗦程度，但它以基数的形式出现。而我们用 relabel config 过滤指标的能力，通常不如给日志设日志级别那么强。确实有识别高基数的方法，但没有类似日志级别那样的东西——没有一种简单的方式把它调低。

**Mat：** 你现在正是在和几位工程师一起做播客。所以如果你有想法要向他们推销，请务必说。Mauro，你怎么看？给指标加个 label level？

**Mauro Stettler：** 是的，我同意 Oren 说的每一点。关于高基数从哪来，我想再补充一点。我觉得在某些情况下，基数纯粹是指标生产方式的产物。通常指标产生时，会有很多服务实例在生产关于自身的指标；而很多时候，有多个服务实例在做同样的事——它们本质上是同一服务的多个副本。由于生产和采集的方式，每个实例产生的每条时序都被赋予一个唯一 label。但取决于这个指标代表什么，你可能并不真的需要知道是哪个实例把计数器加上去了。

## 「零敲碎打」的问题

**Mat：** 那今天人们怎么解决这个问题？是不是只能过一遍所有代码、看所有产生指标的地方，然后尽量精简？这有用吗？

**Mauro：** 我在大型组织里经常看到的是，存在严格的发布策略，导致快速部署修复根本不可能。举个例子，某个新变更部署上线，因为加了一个高基数的 label，把基数搞爆了。维护该应用的开发团队意识到问题、想修，但把修复推到生产要花好几周。

**Patrick Oyarzun：** 是的。控制基数的既有方案已经存在一段时间了。通常有两种形式。一种是直接把一些指标整个丢掉。比如你在监控 Kubernetes，可能在某处找到一份清单，列出「按某种观点或他们奉行的某种哲学」你并不真正需要的指标，然后你决定把它们全丢掉。这仍然需要改 relabel config，而有时这很难。

另一种做法是把指标上的个别 label 去掉。你也许意识到有冗余 label，或有某个抬高基数但你并不关心的 label。问题在于，这么做往往会撞上你发往的数据库的限制。很多时序数据库，包括 Prometheus——以及任何想模仿 Prometheus 的数据库——都要求每条序列有唯一的 label 集合。比如你只想在某个指标上去掉 pod label，通常会开始收到「duplicate sample received」或「same timestamp, but a different value」之类的错误。

所以它不像「不发数据」那么简单。

## Adaptive Metrics 到底是什么？

**Mauro：** Adaptive Metrics 由两部分组成。第一部分是我们称为 recommendation engine（推荐引擎）的东西，它分析用户的序列索引：看用户当前拥有的所有序列，以及这些序列的使用情况。基于这些信息，它尝试找出用户身上那些抬高了序列基数、而用户实际上并不需要的 label——因为按照使用模式，他们没在用。于是它生成建议，说「Label X 可以丢掉」，这样你的活跃序列数会减少若干。

第二部分是我们称为 aggregator（聚合器）的东西，位于你向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=addressing-metric-overload-a-deep-dive-on-adaptive-metrics&plcmt=in-text) 发送数据的指标摄入链路中。aggregator 让用户可以通过定义规则集来应用、落实这些建议——规则集说「好，我要从指标 X 上去掉这个 label」——然后 aggregator 对该数据执行必要的聚合，按建议生成并聚合为基数更低的版本。

**Patrick：** 其实我们有个已经存在很久的工具叫 [Mimirtool](https://grafana.com/docs/mimir/latest/manage/tools/mimirtool/?pg=addressing-metric-overload-a-deep-dive-on-adaptive-metrics&plcmt=in-text)，可以把其中很多事自动化，而且它是开源的，任何人都能用。它基本上会告诉你哪些指标在被使用。

Adaptive Metrics 在此基础上更进一步：它不只告诉你「Kubernetes API server request duration seconds」这个 bucket 被用了，还会告诉你每个 label 是否被用到。它还能知道，在这些被用到的地方，它只出现在一种 sum-of-rate 的 PromQL 表达式里。由于我们一次掌握所有这些信息，就能有把握地告诉你：「嘿，如果你把它上面的 pod label 去掉，不会影响任何东西。」你所有仪表盘都照常工作，你的 SLO 也照样会告警。

它还会随时间自适应。长期以来，大家习惯维护一批公开数据集，列出 Kubernetes、Kafka、Redis 或任何流行技术里「你大概想保留」的指标。Adaptive Metrics 做的是动态发现这一切，然后随时间推移，随着你开始用得更多、或某些地方不再使用，它开始生成新的建议。

也许你可以把聚合做得更激进一些，因为你从 float histogram 迁移到了 native histogram——这与 Oren 提到的 histogram 基数问题有关。也许在你完成迁移后，Adaptive Metrics 会注意到「嘿，那个旧的普通 histogram 现在没人用了，可以扔掉」，即便你并不控制产生这些数据的应用。

所以正是这个反馈闭环让 Adaptive Metrics 开始脱颖而出。我们内部也在用：目前我们在每个工作日早上应用最新建议，已经这么做很久了。没人审查，总体效果相当不错。

下图示意 Adaptive Metrics 的两段式结构：

```
   ┌──────────────────────────────┐        ┌──────────────────────────────┐
   │ recommendation engine        │        │ aggregator                   │
   │ （离线分析，产出建议）        │        │ （摄入链路上执行）            │
   ├──────────────────────────────┤        ├──────────────────────────────┤
   │ 1. 读取 series index         │        │ 1. 按规则集匹配指标           │
   │ 2. 统计每条序列的查询使用情况 │        │ 2. 去掉指定 label             │
   │ 3. 找出抬高基数且未用的 label │──建议──▶│ 3. 聚合为低基数序列           │
   │ 4. 给出「可丢 label」+ 收益量 │        │ 4. 写入 Mimir                 │
   └──────────────────────────────┘        └──────────────────────────────┘
              ▲                                          │
              │            使用模式随时间变化             │
              └──────────────────────────────────────────┘
```

> 💡 **译注**：「drop a label」不等于「丢掉数据」。在 Prometheus 语义下直接删 label 会产生重复的时间戳与 label 组合，从而被拒收。Adaptive Metrics 的 aggregator 之所以能安全地删 label，是因为它同时做了聚合（把多条序列合并、值相加或取最大），保证每条新序列仍唯一。这也是它必须位于摄入链路、而不是在查询侧做手脚的原因。

## 接下来往哪走

**Patrick：** 想到[下一步]时我脑子里一直用的词是「just-in-time metrics（即时指标）」。我觉得我们才刚摸到皮毛，但我能想象这样一个未来状态：你平时为指标存储付的钱很少，然后一旦出问题，你就可以打开消防水管，说「我要知道一切」。而且我认为这不只是指标。Grafana 整体正在跨所有可观测性信号[发展 Adaptive Telemetry](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=addressing-metric-overload-a-deep-dive-on-adaptive-metrics&plcmt=in-text)。未来可能会出现这样的状态：当你打开那根消防水管时，它包含所有信号，你一次性说：「在这一个区域，我知道我在出问题，我要停止丢弃指标、日志、trace、profile。接下来一小时我要拿到全部数据。」然后我可以做调查、做取证，再重新开始省钱。我认为最终走到那一步是现实的。

**Mat：** 是啊，我很喜欢这个想法：你声明一起事故，然后它就自动开始。它为所有东西升级，因为在这段时间内确实有事故在发生。

**Mauro：** 顺着这个再扩展一下：我认为甚至可能走到这样一步——你不只能打开当下的消防水管，还能回溯到过去一小时。那会是我们能构建的最酷的能力。因为我认为人们最大的顾虑是害怕丢掉信息、以后会后悔。如果他们能倒退一小时或两小时，哪怕时间不长，我认为这会真正帮很多人不再担心丢掉那些我们说他们不需要的 label。

**Mat：** 是啊，这很酷。我的意思是，我不认为我们被允许做「播客驱动的路线图规划」，但感觉我们正在这么做。Mauro，说清楚一点，那个能力会用某种缓冲来存数据吧？你不会真的去解决时间旅行、把人送回一小时前吧？那太远了。

**Mauro：** 那是一种可能，但我还没有那份设计文档。不过带缓冲的那个方案我们有设计文档，因为缓冲其实已经存在了，我们只是需要把它用起来。

**Mat：** 明白了，酷。是啊，这确实说得通。先做容易的那个，时间旅行留到以后——留给另一场 hackathon。

*「Grafana's Big Tent」播客希望听到你的声音。如果你有精彩故事要分享、想参与对话，或有任何反馈，请联系 Big Tent 团队：* *[bigtent@grafana.com](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/bigtent@grafana.com?pg=addressing-metric-overload-a-deep-dive-on-adaptive-metrics&plcmt=in-text)**。你也可以在* *[Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129)* *与* *[Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615)**上补听「Grafana's Big Tent」第一季与第二季。*

---

## 总结

**关键结论**

- 但这可能带来时序数据的爆炸式增长，进而导致成本升高与信号被淹没
- 很多时序数据库，包括 Prometheus——以及任何想模仿 Prometheus 的数据库——都要求每条序列有唯一的 label 集合
- 也许你可以把聚合做得更激进一些，因为你从 float histogram 迁移到了 native histogram——这与 Oren 提到的 histogram 基数问题有关

**行文脉络**

- 指标是怎么快速堆起来的
- 「零敲碎打」的问题
- Adaptive Metrics 到底是什么？
- 接下来往哪走

*（本段由正文结构与核心要点自动整理。）*
