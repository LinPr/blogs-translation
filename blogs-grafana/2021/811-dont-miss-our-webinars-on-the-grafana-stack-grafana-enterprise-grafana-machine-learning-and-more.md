# 别错过这几场网络研讨会：Grafana Stack、Grafana Enterprise、Grafana Machine Learning 等

> 原文标题：Don’t miss our webinars on the Grafana Stack, Grafana Enterprise, Grafana Machine Learning, and more!
> 原文链接：https://grafana.com/blog/dont-miss-our-webinars-on-the-grafana-stack-grafana-enterprise-grafana-machine-learning-and-more/
> 发布日期：2021-12-11

---

## 核心要点

- 2021 年 12 月 14–15 日连续排了三场网络研讨会，覆盖可观测性 TCO、Grafana Enterprise 上手、Grafana Machine Learning 自适应告警。
- 三场都带实时 demo 与现场 Q&A，报名入口在各自标题链接里，分 PST/EST/UTC 与 EMEA 两种时区档期。
- 第一场的落点是把技术讨论翻译成钱：用 Grafana Stack 加价值工程（VE）工具自建 TCO 模型，产出业务方看得懂的可量化指标。
- 第二场是 30 分钟的 live demo，从零搭起 Prometheus（metrics）+ Loki（logs）+ Tempo（traces）的监控，顺带演示数据源权限、PDF 报告等企业版特性。
- 第三场针对「不知道该把阈值设成多少」的告警：用 Grafana Machine Learning 做指标预测，再基于预测配置自适应告警。
- Grafana Machine Learning 于 2021 年 10 月在 Grafana Cloud 中发布，是这三场里唯一带产品新进展的一场。

## 导读

这是一篇会议预告，回答的是「下周有哪几场值得花一小时听的 Grafana 官方直播、分别讲什么」。三场主题互不重叠：一场讲怎么算清可观测性的钱，一场讲企业版从零上手的路径，一场讲机器学习预测驱动的自适应告警。读完之后你应该能判断哪一场与当前手上的活最相关，以及各自能带走什么——一套 TCO 建模方法、一条 Prometheus/Loki/Tempo 打通的最小链路，或者一条「阈值不再写死」的告警思路。

---

下周我们连排三场网络研讨会，都带深入的 demo 演示和实时 Q&A，主题聚焦如何在你所在的组织里有效地用起 Grafana Stack、Grafana Enterprise 和 Grafana Machine Learning。

## [用 Grafana Stack 降低可观测性 TCO（总拥有成本）](https://grafana.com/go/webinar/tco-of-observability/?pg=blog&plcmt=in-text)

**12 月 14 日，星期二 | 9:30 PST、12:30 EST、17:30 UTC**

如今企业可以选择的开源与商业技术非常丰富，这本身就说明工程师们强烈希望搭建[更贴合自身的可观测性方案](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=dont-miss-our-webinars-on-the-grafana-stack-grafana-enterprise-grafana-machine-learning-and-more&plcmt=in-text)。这些技术确实能带来正向的业务结果——降低故障停机的影响、改善客户体验、提升运营水平。但可观测性的从业者往往缺少工具，无法有效地把对话从技术细节转到「这个项目给组织带来了多少金钱收益」上。

Grafana Labs 首席解决方案工程师 Abdelkrim Hadjidj 会帮你做到这一点。在这场研讨会里，我们会讲清楚 [Grafana Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 和价值工程（value engineering，VE）工具如何帮助拆解一套可观测性栈的真实成本（以及真实节省）。你会学到如何搭建并定制一个总拥有成本（TCO）工具，产出可量化、可执行的指标供业务方决策——无论你是在为一个新的可观测性项目争取预算，还是在找数据支撑自己申请晋升。

[立即报名](https://grafana.com/go/webinar/tco-of-observability/?pg=blog&plcmt=in-text)。

## [Grafana Enterprise 与可观测性上手指南](https://grafana.com/go/webinar/getting-started-with-grafana-enterprise-and-observability-emea/?pg=blog&plcmt=in-text)（EMEA 场）

**12 月 15 日，星期三 | 10:00 CET、09:00 UTC**

这场 30 分钟的直播 demo 带你从零走到可观测性，演示如何上手 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text)。

由 Grafana Labs 首席解决方案工程师 Nabeel Anthony Saad 主讲，这场研讨会安排在 EMEA 友好的时间，会完整走一遍如何为一个 Web 服务搭建监控：指标用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text)、日志用 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)、链路追踪用 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)，同时展示 Grafana Enterprise 的几个热门能力，比如数据源权限、PDF 报告等。你还会学到如何配置并使用企业版[插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)，例如 [Splunk](https://grafana.com/blog/2020/02/18/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/?pg=dont-miss-our-webinars-on-the-grafana-stack-grafana-enterprise-grafana-machine-learning-and-more&plcmt=in-text) 和 [New Relic](https://grafana.com/blog/2020/07/22/introducing-the-new-and-improved-new-relic-plugin-for-grafana/?pg=dont-miss-our-webinars-on-the-grafana-stack-grafana-enterprise-grafana-machine-learning-and-more&plcmt=in-text)，把散落在各处数据更好地接入、采集并可视化到 Grafana 里。

[立即报名。](https://grafana.com/go/webinar/getting-started-with-grafana-enterprise-and-observability-emea/?pg=blog&plcmt=in-text)

## [Grafana Machine Learning 与自适应告警入门](https://grafana.com/go/webinar/grafana-machine-learning-adaptive-alerting/?pg=blog&plcmt=in-text)

**12 月 15 日，星期三 | 9:30 PST、12:30 EST、17:30 UTC**

你想在某个关键指标过高或过低时告警，但又不确定它到底该是多少？你为某些告警维护静态阈值而头疼？那就来深入了解一下 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/machine-learning/?pg=blog&plcmt=in-text)——它[近期](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/?pg=dont-miss-our-webinars-on-the-grafana-stack-grafana-enterprise-grafana-machine-learning-and-more&plcmt=in-text)刚在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 中发布，正是为了解决这类问题。

Grafana Labs 工程总监 Mat Ryer 与机器学习团队高级软件工程师 Chris Marchbanks 会带你过一遍基础：如何用 Grafana Machine Learning 生成指标预测并配置告警；如何查询预测结果并在 Grafana 里可视化；以及如何判断这类自适应告警在你的组织里什么时候最有效。

[立即报名。](https://grafana.com/go/webinar/grafana-machine-learning-adaptive-alerting/?pg=blog&plcmt=in-text)

*想看成体系的 demo、深度讨论和实用的 Q&A，可以翻翻我们的[网络研讨会与点播会议视频](https://grafana.com/videos/?pg=blog&plcmt=in-text)。*

> 💡 **译注**：这三场安排其实是「一笔钱、一条链路、一种告警」的互补组合，值得注意顺序：TCO 那场谈的是采购与说服，属于决策前；Enterprise 那场谈的是把 Prometheus/Loki/Tempo 拉通，属于落地；Machine Learning 那场谈的是静态阈值失效之后怎么办，属于运维成熟期的问题。之所以强调「自适应」，是因为静态阈值本质上要求人预先知道指标的合理区间——而业务指标（流量、转化、营收）本身有强烈的周期性，写死一个数字要么误报要么漏报。预测式告警把「阈值」换成「预测区间」，代价是你得先有一段足够长的历史数据喂养模型。

---

## 总结

- **三场、两天、两个时区档**：14 日讲 TCO，15 日讲 Enterprise 上手（EMEA 时间）与 Machine Learning 自适应告警，报名链接都在标题上。
- **TCO 那场的真正产出是一套可复用的模型**，不是一张报价单：把「降低停机影响」「改善客户体验」这类软收益换算成业务方能比较的数字，是这类项目立项时最常见的卡点。
- **Enterprise 场是唯一带完整技术链路 demo 的**：Prometheus + Loki + Tempo 三信号接入，加上数据源权限、PDF 报告、Splunk/New Relic 插件，适合评估企业版是否值得买的人。
- **自适应告警不是银弹**：它解决的是「阈值该设多少」的问题，前提是有足够历史数据；对突发型、无周期性的指标，预测模型本身也可能失效。
- 这是一篇纯活动预告，没有技术结论；后续若想跟进内容，可看 Grafana 的 on-demand 视频库，或直接读 Grafana Machine Learning 的发布公告。
