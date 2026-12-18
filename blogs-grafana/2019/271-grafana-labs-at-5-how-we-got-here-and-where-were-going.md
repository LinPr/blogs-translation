# Grafana Labs 五周年：我们怎么走到这里，接下来往哪走

> 原文标题：Grafana Labs at 5: How We Got Here and Where We’re Going
> 原文链接：https://grafana.com/blog/grafana-labs-at-5-how-we-got-here-and-where-were-going/
> 发布日期：2019-10-05

---

## 核心要点

- Grafana 于 2013 年由 Torkel Ödegaard fork Kibana 而生，最初只为一个目标服务：把时序数据变得对更广泛的人群可用。
- Grafana Labs 的前身是 raintank，2014 年由 Raj Dutt（CEO）、Anthony Woods（CTO）与 Ödegaard（CGO）三人组建，明确把「开源」当作公司立身之本而非过渡手段。
- 商业化分两条腿：2016 年推出 Grafana Enterprise，2017 年推出托管 Graphite 的 Grafana Cloud，并把这种「SaaS 的便利 + 开源的自由」命名为 Open SaaS。
- 团队从 3 位联合创始人扩张到 19 个国家 88 人、以远程为主；2018 年收购 Kausal，补进 Prometheus 支持，并孵化了 Loki。
- 五周年时的关键数字是 40 万活跃实例；作者把结论押在一句话上——开源可观测性不再是「廉价替代品」，它本身就是正经方案。

## 导读

这篇是 Grafana Labs 五周年的自我复盘，回答的是「一个从个人 fork 起家的可视化项目，怎么在五年内变成一家有企业版、云服务、80 多人团队的公司」。文章按时间线讲了三个关键节点：2013 年 fork Kibana 诞生 Grafana、2014 年三人组队在纽约碰头决定创业、2015–2017 年从 v2.0 到 Enterprise 与 Cloud 的产品化。它同时给出了作者对行业的一判断：监控领域的第三条路不是纯开源也不是纯 SaaS，而是 Open SaaS。读完你能拿到 Grafana 早期的编年史、Open SaaS 的具体所指，以及 2019 年时这家公司对自身增长瓶颈的坦率描述。

---

最初，有一位开发者正在用 Graphite，他觉得它的界面不够用。

后来他发现了 Kibana 项目，喜欢上它的 UI，于是把它 fork 了。Grafana 就这样在 2013 年诞生。「我起初做 Grafana，是想做一件和 Kibana 类似的事，但专注在时序指标上。我的目标是让时序数据对更广泛的人群可用，让搭 dashboard 更容易，让图和 dashboard 更可交互，」Torkel Ödegaard 说。

这个原本属于个人的项目很快传播开来。「用这种方式呈现数据非常直观、非常有吸引力，你能一眼从中得到洞察，」他说。「只要一家公司里有那么几个人开始用它，他们就会把 dashboard 挂到电视或大屏上，路过的人自然就被吸引了。」

Raj Dutt 和 Anthony Woods 确实被吸引了。两人曾在一家刚被收购的公司共事，当时正在找新的机会。「监控领域正在发生的那些变化让我们非常兴奋，甚至在见到 Torkel 之前，我们就已经对 Grafana 这个项目有点着迷了，」Dutt 说。

## Torkel 遇见 Raj 和 Anthony

2014 年，两人联系上 Ödegaard，请他来纽约做一周的咨询。「我们处得实在太好了，」Woods 说。Dutt 补充：「事情一件接一件，最后我们决定围绕 Grafana 开一家公司。」

Ödegaard 当时刚辞掉一份咨询工作，准备全职投入 Grafana 项目，也正在思考怎么让这个项目可持续。「时机确实刚好，」Woods 说。

Grafana Labs（最初叫 raintank）就这样成立——Dutt 任 CEO，Woods 任 CTO，Ödegaard 任 CGO——使命是加速这款开源软件的采用，同时在它周围建立起一门可持续的生意。

对 Dutt 和 Woods 来说，Grafana 是开源的这一点至关重要。「很多时候，开源项目被收购或被战略性合并，然后收购方基本就把它关起来，或者把它变成一个更专有的东西，」Dutt 说。「Grafana Labs 的基本原则之一是：我们相信开源是更好的路。」Woods 补充：「我们想提供高质量的开源软件，让社区能够利用和使用它。这是我们核心策略的一部分。」

## 让指标民主化

2015 年夏天，刚成立不久的 Grafana Labs 发布了 Grafana v2.0。「新创公司和成熟企业同样依赖 Grafana，人们为它找到的用例之丰富总是让我们惊讶，」Ödegaard 说。组织和个人把它用在科研、工业和农业传感器、能源管理上。甚至有用户做了一块 dashboard，用来显示日本医院急诊室的等待时间。

用例如此分散，正好对应公司早期的一条信条：让指标民主化（Democratize metrics）。「它意味着让软件易于使用，也意味着数据归你所有，并且能从任何你需要的地方把数据带进来，」Dutt 说。「我们真心认为这件事不该只留给数据科学家或开发者。如果你在市场部门，你理解自己的指标是什么、它们之间怎么关联，你就应该能为团队做出一份很棒的可视化。当 Grafana 变得更好用，就等于让人有能力更快地用数据去创新。」

Grafana 的 dashboard 辨识度高到什么程度呢？2016 年 Falcon 9 火箭首次发射时，它们就出现在 SpaceX 控制中心的一块屏幕上。「一开始我都不敢相信，」Ödegaard 说。「但放大一看，确实是它。」

几周之后，他又补充道：「微软放了一段宣传视频，展示他们的水下数据中心。画面里有几个人站在那儿，指着一块 Grafana dashboard。」

## 提出「Open SaaS」

随着大型企业的使用越来越多，Grafana Labs 推出了两个付费产品：2016 年的 [Grafana Enterprise](https://grafana.com/products/enterprise?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text)，它[提供企业级组织所需的功能](https://grafana.com/blog/2019/09/04/how-we-differentiate-grafana-enterprise-from-open-source-grafana/?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text)；以及 2017 年的 [Grafana Cloud](https://grafana.com/cloud?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text)，一个支持 Graphite 的全托管指标平台。

「看监控这个市场，开源阵营有一堆玩家，商业侧则有一堆新的 SaaS 玩家，」Dutt 说。「我们认为还有第三种选择：它既有 SaaS 的便利——你注册、付账单，发多少数据它就替你扛多少——又有开源的灵活性。我们所有软件都是开源的，所以没有锁定。数据是你自己的。你还可以把其他数据源和这个平台组合起来。这是开源和 SaaS 各自最好的一面。我们把它叫做 Open SaaS。」

具体来说，Grafana Cloud 解决的是很多用户存储全部指标时遇到的难题：数据量。「五年前，人们每 5 分钟采一次；现在人们想要每 10 秒一次，」Woods 说。「以前每台服务器可能只测少数几个指标；现在每台服务器采集上百个不同指标。再加上云计算带来大量动态基础设施——虚拟机随时来随时走。我们提供一个托管指标平台，人们把指标发给我们，剩下的我们处理。它直接与 Grafana 集成，而 Grafana 是大家熟悉、体验很好的东西。所以我们解决的是把基础设施横向扩起来的复杂度。」

在开源侧，新功能以很快的节奏推出，并且[大量工作投在了用户体验上](https://grafana.com/blog/2019/09/03/the-mostly-complete-history-of-grafana-ux/?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text)。

插件系统是在 2016 年的 v3 中加入的。「我们在 [Grafana.com](https://grafana.com/?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text) 上有一个不断扩张的集成与 dashboard 目录，不管你在做什么——监控 MySQL、MongoDB、一台 Linux 服务器，还是家里的温度计——都有简单的方式上手，把数据接进我们的平台，」Dutt 说。「光是在『接入生态』这件事上往宽里做，机会就已经巨大。」

## 团队的成长

几年下来，Grafana Labs 从三位联合创始人扩张到 19 个国家 88 名不受地理位置限制的员工，大多数人远程工作。Dutt、Woods 和 Ödegaard 三人本身就分处三个大洲。

2018 年，Grafana Labs [收购了 Kausal](https://kausal.co/blog/grafana-labs-to-acquire-kausal/)，带来两位 VP，也强化了 Grafana Cloud 产品，增加了对 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text) 的支持，并催生了 Grafana Labs 的新开源项目 [Loki](https://grafana.com/oss/loki?pg=grafana-labs-at-5-how-we-got-here-and-where-were-going&plcmt=in-text)。

## Grafana Labs 五周年

五年过去，Dutt 认为公司兑现了创立时的使命。「此前没有别人把开源可观测性做成关键业务，并且真的把它作为服务交付出去，」他说。「现在所有前沿的东西都发生在开源里。这是客户想要的，而我们已经成为一个可信赖的顾问，把它作为服务交付。所以这看起来是一个干净、合适的契合，也是一个有依据的押注：开源可观测性不再是『真家伙』的廉价替代品。它*就是*真家伙。」

事实上，Grafana 最近的活跃实例数已经突破 40 万。「以我们现在的位置看，我们确实走了很远，」Dutt 说。「我们有一支了不起的团队。随着时间推移，我们越来越清楚地看到自己握着巨大的机会，尤其是考虑到我们做出来的东西和获得的采用度。」

当然，「如果你在 2014 年问我们，有没有预见到今天会走到这一步，我们大概会说有，」Dutt 说，然后笑着补了一句，「但我们大概不会真的相信。」

而且他们是在守住 Grafana Labs 赖以建立的几个特征的前提下走到今天的：远程优先、透明、开放。不过，随着公司增长加速，有些东西在变。比如曼哈顿的办公室已经显得有点挤了。「这是一个新的世界秩序，」Dutt 说。「每个人都会被逼着走出舒适区，进化得更快。」

在 Grafana Labs 进入下一个章节之际，Dutt 说：「在我们最在意的事情清单上，可持续和采用度排在前列。但排第一的，是造出这样一个了不起的工作环境：开源项目和开发者在这里聚到一起，做出赢得人心的项目，并且真正提供价值。」

> 💡 **译注**：为什么文章要专门造一个词「Open SaaS」？因为它同时要说服两类人。对开源社区，它必须证明「公司做托管服务」不会变成把项目关起来（所以 Dutt 反复强调 no lock-in、数据归你所有）；对企业客户，它必须证明「用开源软件」不等于自己运维一套分布式存储（所以 Woods 用采样的变化来讲数据量难题）。这里真正的产品逻辑是：软件的边界与运维的边界被切开——软件全部开源，运维的复杂度被包装成服务卖掉。看懂这一点，就能理解后面 Grafana 为什么一路往「LGTM 全栈 + 托管」的方向走：它卖的从来不是代码，而是把代码跑起来所需的那些活儿。另外注意「post-geographical」这个说法，它比「remote-first」更激进：不以地理位置来组织结构，三位创始人分处三个大洲就是这个原则的直接体现。

## 总结

- 时间线上真正决定性的不是技术选择，而是 2014 年那次一周的咨询——开源项目找到「既懂社区又能做生意」的搭档，比多写几个功能重要得多。
- 「fork Kibana 但只做时序指标」这个早期取舍解释了很多后续形态：单一职责带来的可视化优势，以及后来必须靠 Loki、Prometheus 等周边项目补齐的可观测性版图。
- Open SaaS 是一个可复用的商业叙事模板：软件开源消除锁定顾虑，托管服务卖运维复杂度。判断这类模式是否真诚，看两点——核心功能是否真在开源里，以及数据能否带走。
- 40 万活跃实例是这篇文章里最硬的数字，但它衡量的是「装机量」而非「付费转化」；五年这个节点的真实成绩单其实是 Enterprise、Cloud 和 Loki 三条产品线都立住了。
- 值得留意的隐患作者自己也点了出来：远程优先 + 快速扩张会让协作方式和办公空间同时吃紧，这是这类公司从「社区项目」转向「组织」时最常见的摩擦点。
