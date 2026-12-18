# Snyk、TripAdvisor 与 Citibank 如何用 Grafana 有效扩展可观测性

> 原文标题：How Snyk, TripAdvisor, and Citibank use Grafana to effectively scale observability
> 原文链接：https://grafana.com/blog/how-snyk-tripadvisor-and-citibank-use-grafana-to-effectively-scale-observability/
> 发布日期：2021-11-23

---

## 核心要点

- 三家公司的共同结论：可观测性真正的难点不在「搭起来」，而在**在组织内推广并规模化**——工具选型只是起点。
- Snyk 用一支小团队服务 150 多名开发者，策略是只建**一个**可观测性平台而不是从多家厂商各买一套；起步于 Prometheus + Grafana，正在试 Tempo。
- TripAdvisor 靠 Grafana 摆脱了自建可复用仪表盘的高成本，并在迁往 AWS / Grafana Cloud 的过程中持续扩大 Grafana 的比重。
- Citibank 面对的是垂直分治的遗留架构与一堆小众工具，用 Grafana 把各来源数据汇聚到一处，看端到端的业务流程。
- 「大帐篷（big tent）」优于「拆掉重来（rip-and-repair）」：把数据源接进 Grafana、让数据留在原地，比把所有数据搬进 Prometheus 更省时间与存储成本。
- 可观测性反过来改变了组织协作方式：从按应用纵向画图，转为沿数据流横向看上下游。

## 导读

这是一篇 ObservabilityCON 2021 圆桌讨论的纪要。三位来自 Snyk、TripAdvisor、Citibank 的工程负责人，加上 Grafana Labs 的 Steve Mayzak，聊的不是「怎么装 Grafana」，而是组织层面更难的两件事：build 还是 buy，以及大帐篷还是推倒重来。文中给出了三个规模、起点、技术债都不同的真实案例，也点出了可观测性落地后对团队协作方式的影响。如果你正在为「要不要统一到一个平台」「遗留工具要不要全换掉」纠结，这篇的价值在于让你看到别人怎么权衡。

---

建立一套可观测性策略是一回事。但把可观测性有效地引入组织并规模化推广，又是另一回事。

在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的一场广泛交流中，来自 Snyk、TripAdvisor 和 Citibank 的三位技术专家，与 Grafana Labs 全球解决方案工程副总裁 Steve Mayzak 同台——他们加起来有超过 75 年的经验——分享了各自可观测性旅程中的成功与波折。

## Buy 还是 build

在监控系统的地基上，每位专家都是从不同的出发点开始，最终被 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 吸引。

「在条件允许的地方，我是 buy 而非 build 的坚定支持者，」开发者安全平台 Snyk 的工程总监 Crystal Hirschorn 说。她带着一支小团队支撑 150 多名开发者，因此把精力放在建**一个**可观测性平台上，而不是从多个厂商那里分别采用工具。「我们从 Prometheus 和 Grafana 起步，最近开始试 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)。」

在 TripAdvisor，Nathan Berkley 担任首席软件工程师。团队最初摆弄 Grafana，是想避开自建可复用仪表盘的高昂成本，同时换上一个图表更可交互、前端更友好的工具。

「自从接触到这套技术栈，它在我们策略中的位置就越来越核心，」Berkley 说。他目前正从本地部署转向云上，也在试 Tempo 和 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)。「我们在努力把技术栈现代化，并且不再自己运维这些东西。我们就是这样开始接触 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 的，具体是为了支持我们迁往 [AWS](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=how-snyk-tripadvisor-and-citibank-use-grafana-to-effectively-scale-observability&plcmt=in-text) 时的第一批采纳者。」

Citibank 全球支持工程与数字支付支持负责人 Michael Johnson，则从与遗留技术栈打交道的角度回顾了上云的历程。「我们的架构是按垂直条线划分的。每个应用团队只管自己那一块，但从支持组织出发，我们需要看整体业务流程，」Johnson 解释道。「我们有很多支撑不同技术的细分工具，我们正用 Grafana 把所有这些数据收集起来，在一个地方看到端到端的业务流。」

> 💡 **译注**：为什么「垂直分治的架构 + 支持组织要看端到端」这个组合特别容易催生 Grafana 这类工具？因为垂直条线意味着每个应用团队各自选监控工具，指标语义、标签、保留策略都不统一；而支持组织的问题（「用户支付失败到底是哪一环」）天然跨越多个条线。此时如果选择「把数据统一搬到同一个后端」，就要面对改造成本与历史数据迁移；选择「在后端不动的前提下做统一查询层」，则只需在 Grafana 里加数据源、写跨源的 panel 与关联查询。这也是后文「big tent」在组织层面成立的真正原因——它绕开的不是技术难题，而是跨团队的协调成本和数据搬迁成本。

## **大帐篷 vs. 拆掉重来**

有了 Grafana 的[「大帐篷」理念](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=how-snyk-tripadvisor-and-citibank-use-grafana-to-effectively-scale-observability&plcmt=in-text)，随着支撑生态的技术和各类技术栈数量增长，这三家组织扩展监控能力就变得更容易了。

「与其费力把其中每一项都做成到某个统一仓库的集成，不如直接把这个数据源加进 Grafana，让数据留在它本来该在的地方，」Berkley 说。「我们可以花精力把所有数据都导进 Prometheus，也可以省下时间、只付一次存储的钱。」

Johnson 同样更青睐大帐篷而不是拆掉重来：「我们在很多工具上已经投入了多年。迁移离开它们的代价很大，所以我们一直想把大量数据送到 Grafana。」

影响不止于数据。「[Grafana] 确实改变了团队之间协作的方式，」Johnson 说。「以前我们的应用图是按垂直条线画的。现在更多是横向的、跟着应用自身的流程走，大家会去考虑自己在上下游要关注什么。看到这么多团队横向协同工作，是个很有意思的转变。」

这种新生的协作如何推动创新？开放遥测的未来是什么？小组成员最期待探索的工具又有哪些？（两个词：[机器学习](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/?pg=how-snyk-tripadvisor-and-citibank-use-grafana-to-effectively-scale-observability&plcmt=in-text)。）[SLO](https://grafana.com/blog/2021/07/23/how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/?pg=how-snyk-tripadvisor-and-citibank-use-grafana-to-effectively-scale-observability&plcmt=in-text)、SLA 和 SLI 又将在下一步中扮演什么角色？

小组随后回答了所有这些问题，并反思他们希望自己的策略如何推动业务前进，以及如何让可观测性成为企业里的一等公民。

「我们正站在那扇门前，」Johnson 说。「我认为，通往端到端可观测性的旅程就在那里。」

*想进一步了解 Snyk、TripAdvisor 和 Citibank 的可观测性实践，以及小组成员对 shift left 可观测性趋势的真实看法，请查看完整的 [ObservabilityCON 场次](https://grafana.com/go/observabilitycon/2021/scaling-observability-panel/?pg=blog&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的所有场次现已可点播观看。*

---

## 总结

- **规模化可观测性的瓶颈是组织，不是工具。** 三个案例的共同点是：先确定「一个平台还是多个厂商」，再谈具体信号与仪表盘；工具换得再多，也解决不了团队各自为政。
- **小团队要服务大量开发者，唯一可行的路径是收敛平台数量。** Snyk 的 150+ 开发者由一支小团队支撑，靠的正是 Prometheus + Grafana 这一条主线，而不是每来一个需求就引一个新工具。
- **「大帐篷」的成本优势在于只存一次。** 让数据留在原生系统、由 Grafana 做统一查询层，省下的是数据搬迁与重复存储的钱；代价是查询体验受各后端能力约束，跨源关联不如单一后端顺畅。
- **遗留环境优先做「汇聚」而非「替换」。** Citibank 有多年投入的小众工具，直接替换的迁移成本和业务风险都过高，把数据送进 Grafana 是更现实的起点。
- **适用边界：** 这篇是圆桌纪要而非实施方案，不含具体配置与数字指标；想了解落地细节需要看对应的会议场次录像。
- **容易踩的坑：** 把「大帐篷」理解成「不需要统一规范」。数据源可以多样，但标签命名、时间语义、保留策略若不统一，跨源面板和 SLO 计算依然会失控。
