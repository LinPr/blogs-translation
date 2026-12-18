# 多玩家，一套栈：走进 Roblox 的集中式可观测性平台

> 原文标题：Multiple players, one stack: Inside Roblox’s centralized observability stack
> 原文链接：https://grafana.com/blog/multiple-players-one-stack-inside-robloxs-centralized-observability-stack/
> 发布日期：2023-04-26

---

## 核心要点

- Roblox 把各团队自建的 Prometheus / InfluxDB / RCity 等零散栈收敛为「VictoriaMetrics + Grafana Cloud」一套平台，全公司共用一个 Grafana 实例。
- 收敛之后支撑了 17,000+ 个 Grafana 仪表盘，是原自研可视化工具的四倍；在每秒摄入 1.2 亿数据点的前提下，新栈前三个季度可用性达到 100%。
- 拆分栈时代的核心痛点不是性能而是「不知道去哪看」：故障时 on-call 工程师找不到入口，MTTR 被拉长；跨区域扩维度要靠对 key 做 hack 解析。
- trace 从 Lightstep 迁到 Grafana Cloud Traces，原因是工程师在真实故障中总退回 logs 和 metrics——两套 UI 来回切换的割裂感让 trace 形同虚设。
- 目标不是「存更多数据」，而是「让人从数据里拿到真正的价值」；下一步是构建根因分析引擎。

## 导读

Roblox 有 2.14 亿月活用户、3,000 万个体验，而它的可观测性团队只有一套栈。本文讲的是这家游戏平台如何用三年时间，把每个团队自建的 Prometheus、InfluxDB 和自研工具，收敛成一个托管在 Grafana Cloud 上的统一可视化平台。数字很硬：1.7 万个仪表盘、每秒 1.2 亿数据点、连续三个季度 100% 可用。但更有价值的是它给出的失败教训——为什么「让每个团队自己选栈」在真实故障面前会失灵，以及为什么 trace 只有在和 logs、metrics 落在同一个屏幕里时才有人用。如果你正在做平台收敛的论证，这篇可以直接引用。

---

登录 Roblox 平台，你会看到 3,000 万个沉浸式体验，从演唱会、时装秀，当然还有电子游戏。

但当 Roblox 的可观测性团队登录时，他们可不是在玩。Roblox 的可观测性工程师要让这个极受欢迎的游戏平台在全球范围内保持高可用，从而让 2.14 亿多月活用户保持开心与投入。

「想象一下，如果 Roblox 变慢、不可用，或者你的游戏体验很卡，你或者你的孩子会有多难过，」Roblox 工程总监 Xiaofeng Han 在最近于旧金山湾区举办的 [ObservabilityCON on the Road](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 活动上对观众说。「我们一直在非常努力地让基础设施具备可扩展性、可靠性，并且智能化。」

还别忘了集中化。在最近那场题为[「Roblox 走向统一、智能可观测性基础设施的旅程」](https://grafana.com/go/webinar/the-journey-to-unified-and-intelligent-observability-infrastructure-at-roblox/?pg=blog&plcmt=body-txt)的演讲中（现在可以点播观看），Roblox 团队概述了他们如何把公司各处相互独立的可观测性栈，汇聚成一个由 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 托管的统一可视化平台。他们还讲解了为什么最近采纳了 [Grafana Cloud Traces](https://grafana.com/traces/?pg=blog&plcmt=body-txt)，以便在 Grafana 仪表盘中关联所有遥测数据。

## 数据孤岛的游戏结束：用 Grafana Cloud 做集中式可观测性

Roblox 的可观测性之旅从个人用户开始，这很合理。

正如这个全球游戏平台鼓励创作者构建并分享自己独有的电子游戏，Roblox 内部的各团队也被允许自行选择可观测性栈来监控各自的 App。

「他们会自己起一个 Prometheus 实例或者 InfluxDB，各自配置自己的 Grafana，」Roblox 首席工程师 Ying Dai 说。其他团队则使用一条通往 Amazon DynamoDB 的指标管道，并借助一个名为 RCity 的公司自研可视化工具。然而无论选哪个数据库，指标数据最终都必须聚合成简单的键值对。这意味着数据可视化又快又简单，但查询数据远没有那么轻松。

在还没有可观测性团队的时候，「这有点像西部荒野，」Han 说。

事实证明，在关键事件中，这种「自己搭可观测性」的做法很有问题。不同应用的不同栈里部署着不同的可视化工具，on-call 工程师在处理故障时甚至不知道该去哪里看。结果就是排查缓慢、整体平均修复时间（MTTR）被拉长。跨这些栈添加全局功能也很困难。而且为了监控一个新区域或新国家的玩家行为，「我们不得不做很多 hack，对 key 做极端的解析，只为了拿到那个新区域的切分，」Dai 解释道。

总体来看，可靠性——或者说可靠性的缺失——是最大的痛点。Roblox 在过去三年里人气暴涨，[最近的报道](https://techcrunch.com/2023/02/15/in-a-boost-for-the-metaverse-roblox-stock-pops-25-after-strong-q4-earnings/)指出 2022 年日活用户同比增长 23%。随着涌入 Roblox 元宇宙的流量增加，可观测性团队经历了指标摄入量的指数级增长，以及对更多仪表盘和告警的更大需求。但公司自研的 RCity 可视化工具已经逼近极限，无法支撑所有新用例。Dai 说：「我们经常发生故障，非常痛苦。」

大约三年前，Roblox 引入了一个可观测性团队，他们很快决定：是时候开始构建自己的统一遥测管道，并把公司的数据可视化迁移到单一平台上了。「我们选择 Grafana，是因为我们认为它足够可扩展、足够灵活，也契合我们的需求，」Dai 说。

过去一年里，Roblox 构建了自己的集中式栈，其中包括 VictoriaMetrics 和用于可视化的 Grafana Cloud。通过为整个组织使用一个 Grafana 实例，可观测性团队现在支撑着超过 17,000 个 Grafana 仪表盘，是原来自研工具时期的四倍。在每秒摄入超过 1.2 亿个数据点的情况下，新栈上线后他们还在前三个季度实现了 100% 可用性。

Dai 说：「如今，我们团队处在一个舒服得多的位置，可以去打磨有用的功能了。」

下图对比了「各自为政」与「集中式平台」两种形态的差异：

![收敛前后：左侧每个团队各自维护 Prometheus/InfluxDB + Grafana + 自研 RCity，右侧全公司共用一个 Grafana 实例，前端是 VictoriaMetrics 与 Grafana Cloud。](/images/posts/grafana/1169-multiple-players-one-stack-inside-robloxs-centralized-observability-stack/01-before-after.svg)

> 💡 **译注**：为什么「一套栈」能同时解决 MTTR 和可用性两个问题？因为在拆分栈的形态下，一次故障的排查路径是「先猜哪个团队的系统出问题，再登录那个团队的工具」——这段「找入口」的时间完全是浪费。集中之后，on-call 只需要打开一个仪表盘，metrics、logs、traces 按同一个 service 维度对齐，排查路径变成「看同一个屏幕上的三块信号」。这也是后面 Roblox 一定要把 trace 迁进 Grafana 的根本原因：信号放在一起才有相关性可言。

## 用 Grafana Cloud Traces 升级 trace 能力

在 trace 方面，Roblox 原本在栈里部署了 Lightstep，但 Han 注意到工程师的工作流有些奇怪。

「有意思的是，当真正陷入危机——当人们试图调试或者恢复某些系统时——他们总是很快退回到 logs 和 metrics，」Han 说。「在两个不同的 UI 之间来回切换时，他们感到割裂。这种割裂造成了大量挫败感，尤其是在真正打故障的时候。」

为了弥合这个缺口，团队决定把 trace 数据接入 Grafana Cloud Traces。现在，Roblox 工程师不必在多个平台之间来回切换才能得到一个答案，他们可以在一块 Grafana 仪表盘上同时查看 metrics、logs 和 traces——哪怕他们自己都没意识到。

「每个微服务都有一块 Grafana 仪表盘，有时候人们并没有真正意识到这里其实是 trace 数据、logs 和 metrics，」Han 说。「他们只是觉得：我想知道的关于这个服务的一切都在 Grafana 里，我随时可以来看。」

着眼于未来构建强大的根因分析引擎，Han 表示团队对他们这次迁移以及整体集中式可观测性策略带来的收益依然「充满热情」。

「重点不在于你的系统里存了多少数据，」Han 说。「而在于人们能从这些数据里拿到多少真正的价值。」

*想了解更多关于 Roblox 如何把公司范围内相互独立的栈集中化、以及他们可观测性策略的下一步，请点播观看他们的 [ObservabilityCON on the Road 演讲](https://grafana.com/go/webinar/the-journey-to-unified-and-intelligent-observability-infrastructure-at-roblox/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **平台收敛的驱动力通常是「找入口的成本」，不是存储成本**。Roblox 最痛的环节是 on-call 不知道去哪看，这一点在任何多栈组织里都会复现。
- **规模数据可以直接引用做论证**：1.7 万仪表盘、1.2 亿数据点/秒、100% 可用性（连续三个季度）、日活同比 +23%。注意「100% 可用性」指的是可观测性栈自身，不是 Roblox 平台。
- **trace 的采纳门槛是「有没有和别的信号在一起」**。Lightstep 本身不是坏工具，坏的是它需要切 UI；迁到 Grafana Cloud Traces 之后使用率才真正起来。
- **自研可视化工具会撞到天花板**：RCity 的键值对聚合模型让查询能力受限，跨区域切分只能靠解析 key，这是典型的自研系统在维度爆炸前的征兆。
- 一句话：这套迁移的技术含量不高，难的是组织层面的取舍——把「每个团队自由选栈」换成「一套平台 + 一个团队维护」。
