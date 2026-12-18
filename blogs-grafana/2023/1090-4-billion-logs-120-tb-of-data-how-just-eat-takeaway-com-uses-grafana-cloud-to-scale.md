# 40 亿条日志、120 TB 数据：Just Eat Takeaway.com 如何用 Grafana Cloud 撑住规模扩张

> 原文标题：4 billion logs, 120 TB of data: How Just Eat Takeaway.com uses Grafana Cloud to scale
> 原文链接：https://grafana.com/blog/4-billion-logs-120-tb-of-data-how-just-eat-takeaway-com-uses-grafana-cloud-to-scale/
> 发布日期：2023-01-05

---

## 核心要点

- JET 目前每天产生 **40 亿条日志、20 亿个数据点**，8 百万条活跃 metric series，可用数据近 **120 TB**，覆盖 700 多个微服务。
- 拐点是 2017 年从「Grafana dashboard 拼成的任务控制中心」转向 **Graphite 本地 + Grafana Cloud 的混合模式**：本地短期存储负责告警，云端负责 dashboard 与长期查询。
- 混合方案之前的真实痛点是**数据缺失或不完整**，直接后果是误报和错误告警——不是「没有图看」，而是「图在骗人」。
- 三条经验：扩可观测性系统等于扩流程（文档 + 内部 demo 换来结构化日志）；走混合路线（降低托管复杂度、保留自建/SaaS 的选择权）；以遥测数据而非工具集为标准化对象。
- 下一阶段押注 **OpenTelemetry**：先用 Grafana Tempo 做 tracing POC，目标是摆脱厂商绑定、统一可观测性语言。

## 导读

这是一则用户案例，但真正有价值的是它记录了「监控规模上来之后会发生什么」。JET 的故事里没有神奇的技术替换，只有一次务实的折中：把短期数据留在自建 Graphite 上继续供告警使用，把 dashboard 和长期查询交给 Grafana Cloud，用托管服务换回工程团队的呼吸空间。文中的数字（40 亿日志、20 亿数据点、120 TB）和三条经验，对任何正在把监控从「够用」推向「撑得住」的团队都直接可参照。读完你能判断混合部署在什么阶段值得做，以及为什么他们下一步选的是 OpenTelemetry 而不是换一套新工具。

---

2017 年，Just Eat [Takeaway.com](http://Takeaway.com)（JET）正从一家敢打敢冲的初创公司，转型为高速扩张的 scaleup。客户群和员工遍布全球之后，这家外卖市场平台的一线团队需要把平台的实时监控一起扩起来。

按高级技术经理 Alex Murray 的说法，他们最初的做法看起来像「用 Grafana dashboard 搭成的 NASA 任务控制中心」。但随着增长继续，他们开始遇到数据缺失或不完整的问题，而这些问题又导致误报和错误告警。他们要攻克的「登月级」挑战很清楚：必须重新设计自己的运维体系。

今天，他们的努力已经支撑起一个数字惊人的可观测性生态。JET 拥有 9400 万客户，一支 900 人的工程师与开发者团队管理着 700 多个微服务。折算下来是每天 40 亿条日志、20 亿个数据点、800 万条活跃 metric series，以及近 120 TB 可用数据。

在最近一场 [ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt) 上，Murray 与首席平台工程师 Andrew Marwood 做了题为[「Grafana Cloud 如何为 Just Eat Takeaway.com 平台提供近实时可见性」](https://grafana.com/go/observabilitycon/2022/how-grafana-cloud-enables-near-real-time-visibility-into-the-just-eat-takeaway-platform/?pg=blog&plcmt=body-txt)的分享，完整梳理了他们的可观测性旅程，包括如何借助 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，以及接下来为什么把重心放在 OpenTelemetry 上。

## 转向 Graphite 与 Grafana Cloud 的混合模式

JET 最初维护着好几套自建 Graphite 栈，把数据分片到多个实例上，以免单点故障拖垮全局。但这种做法逐渐变得昂贵且难以管理，于是他们改用一个混合模型：短期数据仍留在本地 Graphite 基础设施上（主要用于告警），dashboard 与长期查询则交给 Grafana Cloud。

「这给我们腾出了时间和容量，去改进面向工程团队的方案，我们终于有了喘息的空间。」Marwood 说。

团队还对新模型做了负载测试，确认它扛得住交易高峰期的流量尖峰。「这确立了 Grafana 作为我们处理遥测数据的单一窗口（single pane of glass）的地位。」Marwood 补充道，「工程团队开始围绕我们的可观测性平台构建工具，这说明他们对我们搭出来的东西有信心。一个很好的例子是那个把 dashboard 当代码管的内部项目。它提升了 dashboard 之间的一致性，也减少了应用团队自建、自维护 dashboard 的工作量。」

下图是这个混合模型的分工：

![JET 的混合可观测性模型：同一份遥测数据走两条留存路径——本地 Graphite 留短期窗口供告警求值，Grafana Cloud 承担 dashboard 与长期查询。](/images/posts/grafana/1090-4-billion-logs-120-tb-of-data-how-just-eat-takeaway-com-uses-grafana-cloud-to-scale/01-hybrid-model.svg)

这个分工的关键在于：告警要的是「快」和「我能控制」，长期查询要的是「便宜」和「不用我运维」。把两者拆开，才让团队从「既要扩容 Graphite 又要伺候它」里脱身。

> 💡 **译注**：为什么这种「本地短期 + 云端长期」的混合模式在 2023 年前后特别流行？因为时序数据的成本结构和查询模式天然是双峰的。告警只关心最近几分钟到几小时，要求低延迟、高可靠、可控；而故障复盘、容量规划和趋势分析要查几个月甚至几年，这些查询频次低但数据量大。全部自建，意味着为长期留存买单的是自己的磁盘和运维人力；全部上云，又会在告警这条对延迟敏感的路径上引入网络依赖。拆开之后，本地的 Graphite 只留一小段窗口，云端承担长尾——这是用架构换成本，而不是靠压采样率硬省。

## 如何用 Grafana Cloud 扩展：踩过的坑

在把可靠性和弹性引入监控与日志体系的过程中，Murray 和 Marwood 得到了一些洞见，并在演讲中做了分享：

1. **扩展可观测性系统，也意味着扩展流程。** 面对这样的团队规模，他们清楚不可能一对一把每个员工都培训一遍。于是他们把力气花在文档、内部演讲和 demo 上，演示如何使用这些可观测性工具的最佳实践。这些工作最终促成了结构化日志的落地，也让日志事件里携带的上下文数据变多了。
2. **走混合路线。** 混合系统降低了托管基础设施（从 Prometheus 到 Graphite）的复杂度，也能轻松接进新的遥测数据源。「（Grafana）提供了一个访问遥测数据的统一界面，减少了在工具之间来回切换。」Marwood 说，「我们保留了在 SaaS 产品和自建之间做选择的自由度。」
3. **留出成长和演进的空间。** 团队的可观测性方法鼓励创新。他们相信「完美是好的敌人」，持续根据反馈改进，同时盯着这个领域的新东西。按 Murray 的说法，团队并不追求把工具集标准化，而是把遥测数据标准化。

> 💡 **译注**：第 3 条值得多看一眼——「标准化数据而不是标准化工具」正是他们后来转向 OpenTelemetry 的伏笔。工具标准化（全公司统一用某套采集器、某个后端）在组织变大后极难维持，因为每个团队的技术债和迁移节奏不同；而数据标准化（统一的 schema、统一的语义约定）只要约定一次，后端换不换都不影响上下游。这也是为什么 OpenTelemetry 的 Semantic Conventions 比它的 SDK 更有长期价值。

## 下一步？

他们演进的下一阶段，是把重心放到 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 上。「有了它，我们拥有了一种不被特定厂商或工具绑架的通用可观测性语言。」Murray 说。他补充道，最初的 POC 聚焦在用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做 OpenTelemetry tracing，并且已经带来了性能提升。长期来看，「这会带来一致性，并把我们的工程团队解放出来」，Murray 说，「这是一个非常令人鼓舞、令人兴奋的位置。」

*想进一步了解 Just Eat Takeaway.com 用 Grafana Cloud 扩展可观测性的方法论，可以[观看他们的完整演讲](https://grafana.com/go/observabilitycon/2022/how-grafana-cloud-enables-near-real-time-visibility-into-the-just-eat-takeaway-platform/?pg=blog&plcmt=body-txt)。我们在 [ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt) 的所有场次现在都可以点播。*

---

## 总结

- **规模是真的**：40 亿条日志/天、20 亿个数据点/天、800 万活跃 series、120 TB 可用数据，700+ 微服务、900 名工程师。这个体量下，任何「加一块盘」的方案都会失效，架构必须分层。
- **混合是折中而不是过渡态**：本地 Graphite 保留短期数据供告警，Grafana Cloud 承担 dashboard 与长期查询。它的价值在于把「延迟敏感、要可控」和「数据量大、要便宜」这两种需求解耦。
- **最该抄的是流程那条**：团队规模一大，可观测性就变成培训问题。文档、内部演讲和 demo 换来了结构化日志的采纳和更丰富的日志上下文——这是工具给不了的收益。
- **选型上，标准化数据优于标准化工具**：这是他们最终走向 OpenTelemetry 的底层逻辑，也是判断一个可观测性平台是否「可替换」的关键。
- 一句话：可观测性扩到一定规模后，真正要设计的不是 dashboard，而是数据放在哪里、由谁告警、以及团队怎么学会用它。
