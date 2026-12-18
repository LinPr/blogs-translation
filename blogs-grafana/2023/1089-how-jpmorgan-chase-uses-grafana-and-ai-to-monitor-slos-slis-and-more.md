# JPMorgan Chase 如何用 Grafana 与 AI 监控 SLO、SLI 等指标

> 原文标题：How JPMorgan Chase uses Grafana and AI to monitor SLOs, SLIs, and more
> 原文链接：https://grafana.com/blog/how-jpmorgan-chase-uses-grafana-and-ai-to-monitor-slos-slis-and-more/
> 发布日期：2023-01-04

---

## 核心要点

- JPMorgan Chase 的交易平台把 Prometheus 做数据抓取、Grafana 做可视化，组合出名为 TradeMon 的监控工具，从「被动接告警」转为主动发现问题。
- 新方案解锁了 CPU、内存、成交量等实时数据，并把可读、可分享的报告开放给从高管层到交易台的所有角色。
- 与 AIOps 团队联合建模的结果是：AI 给出的 SLO 曲线与团队手工模型相差在 1 个百分点以内。
- 下一步计划用更多 AIOps 与机器学习自动识别新的 SLO 和市场波动异常，并补上非交易时段的覆盖。
- 这套改造的起点是 2020 年 3 月的市场波动 + 全员远程 + 线上业务增长三件事同时发生。

## 导读

这是一篇客户案例，讲的是 JPMorgan Chase 资产财富管理团队怎么给现有的订单执行系统重做一套监控。核心问题很具体：系统复杂、链路长、缺少集中监控，一旦成交失败就直接体现为资金损失。文章记录了他们怎么用 Prometheus + Grafana 搭出 TradeMon、怎么跟 AIOps 团队一起校验 SLO 模型，以及下一步打算把 AI 用在哪些地方。想推动组织内「从告警驱动转向数据驱动」的人，可以重点看他们如何处理「让高管也能看懂」这件事。

---

对 JPMorgan Chase 的团队来说，系统保持稳定这件事，每天的风险都很高。

「我们的业务就是确保交易被顺利执行、系统稳定运行，让客户有良好的体验，」资产财富管理（产品与集成交付）副总裁 Askari Imam 说。「但一旦出问题，就是*真的*出了大问题。」

在他们最近于 [ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt) 上的专场「[Monitoring on steroids: How JPMorgan Chase uses Grafana for their trading platform to spot issues quickly and proactively](https://grafana.com/go/observabilitycon/2022/monitoring-on-steroids-how-jpmorgan-chase-uses-grafana-for-their-trading-platform-to-spot-issues-quickly-and-proactively/?pg=blog&plcmt=body-txt)」中，Imam、产品负责人 Crystal Sorensen，以及全球技术副总裁 Rich Mirsberger 一起回顾了他们构建这套主动监控工具的历程。

Sorensen 用 Tesla 和 Meme 股票作为例子，演示了一个缺少集中监控的复杂订单执行系统可能出现哪些故障（以及因成交失败带来的财务影响）。

「我们看不到各个部分是怎么关联的、一件事怎么影响另一件事。我们需要某种可度量、可靠的东西，」Sorensen 说。他们想要的不只是能快速定位并修复问题，还要能预判问题。

把 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 纳入他们新的可观测性方案是毫不犹豫的选择。「我们喜欢从 Grafana 工具集里拿到的开放遥测数据。毕竟谁想从头再来呢？」Sorensen 说。「你已经有这些东西了，你要做的是把它们串起来，让它们能工作，而且工作得好。」

## 提升可观测性：「我们现在领先太多了」

2020 年 3 月，JPMC 团队站在一个十字路口。市场剧烈波动，团队因疫情全面远程办公，公司的线上业务又在增长。此外，他们还服务着算法复杂、需求特定的机构客户。

「以前我们是被动的，天天在应付告警。我们必须规模化，」Imam 说。团队开始寻找方法，让自己在监控技术版图时更主动。

他们的方案是：把现有那套稳健的订单管理系统与现代工具集结合。用 Prometheus 做数据抓取、Grafana 做可视化工具，「你就得到了一个我们称之为 TradeMon 的美丽产物」。

新方案解锁了 CPU、内存和成交量等实时数据，让团队对容量与潜在波动有更好的洞察。Imam 还提到，Grafana 的可视化让他们能构建一个更透明的社区 —— 因为报告易读、易分享，从高管层到交易台的任何人都能访问并看懂。

「我们现在领先太多了，」Imam 说。

## 下一步：把 AI 用起来

全球技术副总裁 Rich Mirsberger 走了一遍他们对良性事件与恶性事件的建模，并分享了与 AIOps 团队的初步合作。「当我们没达成 SLO（service level objective，服务等级目标）时，是要有人负责的，」Mirsberger 说，并补充恶性事件包括系统中断这类意外行为。两个团队一起重新审视了错误预算与阈值图表，确保他们拥有尽可能准确的动态模型。结果是成功的：AI 给出的曲线与 Mirsberger 团队的手工模型，两者相差在 1 个百分点以内。

下图是这套监控链路与 SLO 模型校验闭环：

![订单执行系统的指标由 Prometheus 抓取，经 Grafana / TradeMon 呈现给交易台与高管；AIOps 自动生成的 SLO 曲线与团队手工模型逐点对照，两者相差在 1 个百分点以内。](/images/posts/grafana/1089-how-jpmorgan-chase-uses-grafana-and-ai-to-monitor-slos-slis-and-more/01-tracemon-flow.svg)

> 💡 **译注**：这里的关键不是「AI 比人准」，而是「AI 的结论能被人的模型验证」。错误预算（error budget）是 SLO 的反面表达 —— 允许失败的额度；阈值曲线一旦画错，要么告警泛滥、要么真出事时静默。这也是他们选择用两套独立方法互相校验、而不是直接用 AI 输出替换人工判断的原因。

现在，他们正把这项努力扩展到别处。他们计划引入更多 AIOps 与机器学习，来自动识别新的 SLO 与市场波动异常。他们还希望覆盖非交易时段，并增加报告生成工具。Sorensen 说：「每个人都想要更大、更好、更快、更多。」

*想深入了解 JPMorgan Chase 这套自研可观测性工具怎么运作，* *[请观看 JPMC 团队的完整专场](https://grafana.com/go/observabilitycon/2022/monitoring-on-steroids-how-jpmorgan-chase-uses-grafana-for-their-trading-platform-to-spot-issues-quickly-and-proactively/?pg=blog&plcmt=body-txt)**。我们在 [ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt) 上的所有专场现在都可以点播。*

---

## 总结

- **先有可度量的东西，才谈得上主动**：JPMC 的第一步不是上 AI，而是把订单执行链路的实时数据（CPU、内存、成交量）集中起来，让「看不见的关联」变成可查询的指标。
- **SLO 落地的组织前提是「有人负责」**：Mirsberger 强调未达成 SLO 要有问责，这意味着 SLO 不是监控团队的技术指标，而是业务侧认可的承诺，否则错误预算就只是一张图。
- **AI 建模要有对照物**：AI 曲线与手工模型相差 1 个百分点以内，这个做法值得借鉴 —— 把 ML 输出当成可与人工模型互证的第二意见，而不是直接取代判断的黑箱。
- **可视化的受众决定它的价值**：报告能同时被高管和交易台读懂，才真正缩短了从「指标异常」到「有人做决定」的时间，这也是他们强调「透明社区」的实际含义。
- **注意覆盖面缺口**：交易平台的核心时段之外（非交易时段）目前仍是盲区，团队已把补上这段覆盖列入计划 —— 类似的「业务低谷期无人看」问题，在很多系统里都存在。
