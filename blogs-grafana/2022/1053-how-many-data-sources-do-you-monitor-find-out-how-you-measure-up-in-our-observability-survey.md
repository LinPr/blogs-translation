# 你监控多少个数据源？来看看你在可观测性调查中的位置

> 原文标题：How many data sources do you monitor? Find out how you measure up in our Observability Survey
> 原文链接：https://grafana.com/blog/how-many-data-sources-do-you-monitor-find-out-how-you-measure-up-in-our-observability-survey/
> 发布日期：2022-11-11

---

## 核心要点

- **工具过载是常态**：67% 的团队在 Grafana 中配置了 4 个及以上数据源，其中 30% 接了 10 个以上。
- 超过一半受访者估计，公司整体使用的 metrics / logs / traces 类可观测性技术有 6 种以上；极端个案里，有受访者称公司在用 31–75 种。
- 使用频率最高的四款工具依次是 Grafana、Prometheus、Grafana Loki、Elastic/ELK。
- 三分之二的组织采用了集中式可观测性，其中 **88% 表示省下了时间或成本**，最常见收益是诊断能力提升与 MTTR 缩短。
- 71% 正在使用或考虑 SLO/SLI，另有 42% 处在讨论或 POC 阶段。

## 导读

这是 Grafana Labs 首届可观测性调查（Observability Survey 2022）的中期结果预览，回答的是「业界真实的可观测性现状长什么样」。结论指向两件事：数据源和工具的数量远超预期，因此「大帐篷」（big tent）式的多数据源聚合不是妥协而是刚需；而一旦把这些工具集中到一个平台，收益是可量化的。读完你能拿这些分布给自己团队做一次横向对标，也能理解 Grafana 为什么把「支持尽可能多的数据源」写进产品定位。

---

在 Grafana Labs，我们坚定地奉行「大帐篷」（big tent）理念——来自不同软件厂商、不同行业、为完全不同用例而建的各色数据源，可以在同一个可组合的可观测性平台里汇聚起来。作为这一承诺的一部分，我们开始向社区了解他们的可观测性实践，以及他们希望这个领域未来变成什么样。

我们最近上线了 [Grafana Labs Observability Survey 2022](https://grafana-labs.typeform.com/to/XrMYhMhP)，用来了解社区成员各自处在可观测性旅程的哪个阶段，目前收到的反馈非常好。紧接 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt) 和[我们发布的一系列激动人心的公告](https://grafana.com/blog/2022/11/02/observabilitycon-2022-announcements/?pg=blog&plcmt=body-txt)，我们想先给大家预览一下目前从调查中学到了什么。以下是目前最让人眼前一亮的几组数据：

- **工具过载是真实存在的。** 67% 的团队在 Grafana 中配置了 4 个或更多数据源，而 52% 的受访者估计自己公司至少使用了 6 种可观测性技术。
- **可观测性 = 看得见的收益。** 在已经把可观测性集中到单一工具的组织中，88% 表示这节省了时间或金钱。
- **公司正在建立可靠性基线。** 71% 正在使用或考虑使用 SLO/SLI。

继续往下读，可以更仔细地看到我们首次 Grafana Labs 可观测性调查的初步结果。现在参与也不算晚：我们非常希望你能填写这份（超短的）[可观测性调查](https://grafana-labs.typeform.com/to/XrMYhMhP)，帮助我们更准确地理解社区内的可观测性现状。所有回答都是匿名的，最终结果会在未来几个月内公布。

## 这么多数据源，这么多工具

今天的分布式应用依赖复杂架构，而这些架构往往要从相互独立的数据源取数，我们的调查正是这一现实的反映。三分之二的受访者在 Grafana 中配置并在活跃使用 4 个或更多数据源，而 **30% 表示有 10 个以上数据源与 Grafana 保持活跃连接**。

组织内不同团队和小组使用的工具数量之多，让这种复杂性进一步加剧。当被问及整个公司在 metrics、logs 和 traces 上使用多少种可观测性技术时，超过一半的受访者回答 6 种或更多。在这个群体里还有一些惊人的离群值：**三位受访者称自己公司在用 31 到 75 种可观测性技术**，一位说超过 76 种，还有两位选择了那个半开玩笑的选项——「数不过来了」。

这样的结果进一步印证了我们的信念：大帐篷路线就是未来。指望每家公司都 all-in 单一供应商并不现实。组织要构建、部署和管理数量不定的应用，必然依赖各种各样的技术，而 Grafana Labs 的使命就是支持尽可能多的数据源和可观测性工具。

或者，正如一位受访者在被问到「最期待什么」时所说：「学习！学新工具、新技术是件很棒的事。（外面）有太多有意思的东西……多得让人不知道该聚焦在什么上。（不过）我觉得这是个好问题，总比工具太少、而且都不太好要强。」

如果你好奇受访者都在用什么技术，以下是目前出现频率最高的四款：Grafana、Prometheus、Grafana Loki 和 Elastic/ELK。

> 💡 **译注**：为什么 Grafana 要把「大帐篷」当成核心理念而不是口号？因为它的商业模型不在「卖存储和采集」这一段。Loki、Tempo、Mimir 都是开源的，Grafana 本身是查询与可视化层——它的价值随「能接多少种后端」单调增长。反过来说，一个只支持自家 TSDB 的厂商，越成功就越会把客户锁进单一数据源；而一个把所有后端都接进来的平台，客户的工具越多，它越不可替代。这也解释了后面那组数据为什么重要：工具数量越多，「集中到一个查询层」的收益就越大。

## 收获集中式可观测性的回报

要应付这么多工具，集中式可观测性成为受访者关注的主线主题一点也不奇怪。**三分之二表示其组织采用了集中式的可观测性方案**，其中 88% 表示这省下了时间或金钱。当被追问具体成果时，最常见的回答与诊断能力改善和平均恢复时间（MTTR）缩短有关。其他被提到的收益包括更好的易用性和更高的采用率。

正如一位受访者所说：「更好的可观测性给了团队学习和试验的巨大信心。」

而且预计会有更多工程师和开发者跟进。当受访者被问到最期待什么时，最常见的答案就是集中式可观测性。受访者还提到了 OpenTelemetry、数据关联、Grafana Loki 和分布式追踪。

SLO/SLI 是另一个受关注的话题，一位受访者补充说，他们期待的是「走到我们真正认真对待 SLO/SLI、拥有完整可观测性层的那一步」。除了已经在用 SLO/SLI 的人之外，另有 42% 正在讨论或构建 POC。

## 行之有效的可观测性策略

如果你想了解更多可观测性领域的最新进展，可以去看 ObservabilityCON 的全部场次。除了发布[持续剖析](https://grafana.com/blog/2022/11/02/announcing-grafana-phlare-oss-continuous-profiling-database/?pg=how-many-data-sources-do-you-monitor-find-out-how-you-measure-up-in-our-observability-survey&plcmt=in-text)和[前端应用可观测性](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability/?pg=how-many-data-sources-do-you-monitor-find-out-how-you-measure-up-in-our-observability-survey&plcmt=in-text)两个新的开源项目之外，这场年度可观测性大会还汇集了 Grafana Labs 的领导者和该领域的专家，分享他们的技巧与最佳实践。

ObservabilityCON 的各场次现在[可以点播](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)，其中包括来自 [Adobe](https://grafana.com/go/observabilitycon/2022/observability-strategy-adobe-with-open-telemetry-grafana-mimir-and-tempo/?pg=blog&plcmt=body-txt)、[Clearco](https://grafana.com/go/observabilitycon/2022/incident-response-made-easier-with-grafana-alerting-oncall-and-incident/?pg=blog&plcmt=body-txt)、[Banco Itaú](https://grafana.com/go/observabilitycon/2022/how-banco-itau-solves-infrastructure-puzzles-with-1-billion-metrics-using-grafana/?pg=blog&plcmt=body-txt)、[JPMorgan Chase](https://grafana.com/go/observabilitycon/2022/monitoring-on-steroids-how-jpmorgan-chase-uses-grafana-for-their-trading-platform-to-spot-issues-quickly-and-proactively/?pg=blog&plcmt=body-txt)、[Just Eat](https://grafana.com/go/observabilitycon/2022/how-grafana-cloud-enables-near-real-time-visibility-into-the-just-eat-takeaway-platform/?pg=blog&plcmt=body-txt) 和 [Wells Fargo](https://grafana.com/go/observabilitycon/2022/wells-fargo-observability-transformation-powered-by-grafana-enterprise-and-grafana-cloud/?pg=blog&plcmt=body-txt) 的专家。这是你了解 Grafana LGTM（Loki、Grafana、Tempo、Mimir）技术栈最新更新、以及看业界领先者如何大规模落地可观测性的机会。

*现在还有时间分享你对可观测性的看法！今天就去看一看 Grafana Labs 的* *[Observability Survey 2022](https://grafana-labs.typeform.com/to/XrMYhMhP)**。只需要四分钟就能填完，而你会帮助社区更好地理解可观测性的现状。*

---

## 总结

- **先承认现实：工具会越来越多。** 67% 的团队在 Grafana 里接了 4 个以上数据源、30% 接了 10 个以上，指望「统一到一个厂商」在可预见的未来并不成立。
- **集中化的收益是可量化的。** 三分之二的组织已走集中式路线，其中 88% 明确说出省下了时间或成本，主要来自诊断加速和 MTTR 下降，而不是「界面更好看」。
- **SLO/SLI 是下一波主线。** 71% 已在使用或考虑，但仍有 42% 停在讨论与 POC，说明「建立可靠性基线」在多数组织里还没落地成流程。
- **对标方法：** 用「数据源数量」「指标/日志/追踪技术数量」「是否集中」「是否定义 SLO」四个维度给自己的团队定位，比看单个百分比更有意义。
- 一句话：这篇调查的价值不在排名，而在于它证明了「多数据源聚合层」是被真实需求推出来的位置。
