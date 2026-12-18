# Grafana Labs Hackathon 项目：它们现在怎么样了？

> 原文标题：Grafana Labs Hackathon projects: Where are they now?
> 原文链接：https://grafana.com/blog/grafana-labs-hackathon-projects-where-are-they-now/
> 发布日期：2024-03-02

---


## 核心要点

- 事实上，在我们最近 8 次 Hackathon 中出现的所有项目里，近 50% 已经发布、在路上或正在进行中
- 以身份安全厂商 SailPoint 为例，它通过内部努力加上采用 Adaptive Metrics，把指标量削减了 33%
- 值得注意的是，LILI 项目还为用 Bloom filter优化「大海捞针式」查询铺平了道路 —— 该特性正在开发中，应会随 Grafana Loki 3.0 发布很快推出
- Aggregator 这个项目诞生于 2021 年 12 月的 Hackathon，与该目标高度一致
- 例如，正如在 ObservabilityCON 2023 上提到的，我们目前正在做 Adaptive Logs —— 敬请期待

## 导读

在 Grafana Labs，我们深知创新的力量。毕竟 Grafana 本身就是[从一位开发者的梦想起步](https://grafana.com/blog/2024/02/12/the-story-of-grafana-documentary-from-one-developers-dream-to-20-million-users-worldwide/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)，然后才成长为今天这个无处不在的数据可视化工具。（全文分 3 个小节展开。）

---

但我们也知道，在整个组织内、在任一层级培育这种创新有多么重要 —— 哪怕这意味着要暂停日常工作。这正是我们内部 [Hackathon](https://grafana.com/blog/2022/06/17/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 背后的想法。

这些为期一周、全公司范围的活动每年举办三次，是 Grafana Labs 各团队聚在一起、放下日常工作、专注探索新技术的绝佳机会。通过 Hackathon，我们希望给所有 Grafanista 自由（与时间）去实验、去跳出框框思考。

「这些 Hackathon 非常重要。」Grafana Labs 联合创始人 Anthony Woods 说。「我们要确保公司上下的人才 —— 不只是研发部门 —— 始终有创新的通道。」

一次又一次，这些 Hackathon 最终都产出了真正特别的东西 —— 不只对参与者，而是对整个 Grafana 社区。是的，每次 Hackathon 之后我们会评出决赛项目、在内部加冕优胜者。但这些项目也在塑造和推动我们的产品路线图方面扮演着重要角色。

「我们在 Grafana Labs 的创新方式绝对是独特的，是我们文化的一部分。」Woods 说。「今天我们的许多产品都始于一个人或一个小团队在某个想法上的构建。」

事实上，在我们最近 8 次 Hackathon 中出现的所有项目里，近 50% 已经发布、在路上或正在进行中。

本文中，我们想花点时间来庆祝这一点。下面看看 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 或 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 负责日志、[Grafana](https://grafana.com/oss/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 负责链路、[Mimir](https://grafana.com/oss/mimir/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 负责指标）栈中三个前沿可观测性特性 —— 它们最初都是以 Hackathon 项目的形式登场的。

## 1. Adaptive Metrics

**Hackathon 项目名：Aggregator**

**项目负责人：Mauro Stettler，资深软件工程师**

我们一直在寻找让可观测性尽可能高性价比的办法。Aggregator 这个项目诞生于 2021 年 12 月的 Hackathon，与该目标高度一致。

Aggregator 项目的想法源于 Mauro 的一个认识：把聚合应用到已摄取的时序指标上，能带来显著的成本节省。原因在于，随着[指标基数增长](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)，存储和检索数据的成本也随之增长。于是 Mauro 用开源技术原型化了一个聚合概念，帮助用户降低指标基数，从而降低成本。

最终，Aggregator 项目演化为 **[Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt)** —— Grafana Cloud 中的一项特性，让团队能把未使用或部分使用的指标聚合成基数更低的版本。Adaptive Metrics 分析使用模式，并基于这些模式推荐要聚合哪些指标，帮用户在不牺牲可观测性策略的前提下削减成本。

Adaptive Metrics 于 2023 年 11 月在 Grafana Cloud 的所有套餐中[正式可用](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text#new-grafana-cloud-cost-management-tools) —— 用户很快就看到了收益。以身份安全厂商 SailPoint 为例，它通过内部努力加上采用 Adaptive Metrics，[把指标量削减了 33%](https://grafana.com/success/sailpoint/?pg=blog&plcmt=body-txt)。

「Adaptive Metrics 确实帮我们从此高效增长，而不是让指标和成本一路飙升。」SailPoint 可观测性团队负责人 Omar Lopez 说。「它让我们对自己的指标有了更多掌控。」

鉴于 Adaptive Metrics 在帮助用户管理和降低可观测性成本上如此有效，我们计划把这个强大的概念应用到其他领域。例如，正如[在 ObservabilityCON 2023 上提到的](https://grafana.com/about/events/observabilitycon/2023/opening-keynote-event/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)，我们目前正在做 Adaptive Logs —— 敬请期待。

*想了解更多 Adaptive Metrics，请看我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt)以及网络研讨会「**[Grafana Cloud Adaptive Metrics: Reduce Prometheus high cardinality metrics](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-grafana-metrics/?pg=blog&plcmt=body-txt)**」。*

## 2. Grafana Cloud k6 中的分布式链路追踪

**Hackathon 项目名：CrocoSpans**

**项目负责人：Joe Elliott，首席工程师；Daniel González，资深技术项目经理；Mario Rodríguez，资深软件工程师**

2021 年 6 月，一组 Grafana Labs 工程师着手解决一个问题：负载测试期间缺乏系统可见性。他们本质上想打破一堵墙 —— 一堵把「性能测试工具在测试中*看到*的东西」与「被测试系统*内部*发生的事情」隔开的墙。在传统的性能测试场景中，这种断层常常让工程团队难以完整理解测试结果，尤其是难以在出问题时采取行动。

解决方案？CrocoSpans —— 一个把 trace 数据融入负载测试的 Hackathon 项目，用来提升可见性、加快失败性能测试的排障。

今天，这个特性叫做 **Grafana k6 中的分布式链路追踪（Distributed Tracing in Grafana k6）**，并于 2023 年 9 月[正式可用](https://grafana.com/blog/2023/09/19/troubleshoot-failed-performance-tests-faster-with-distributed-tracing-in-grafana-cloud-k6/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)。借助它，工程团队能把性能测试与分布式链路追踪关联起来，在出现性能问题时降低 MTTR —— 并因此主动提升可靠性。到目前为止，已有超过 5,000 次测试在启用该集成的情况下运行。

*完整实现细节与最佳实践见我们的 [Integration with Grafana Cloud Traces 文档](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)**。*

## 3. 结构化元数据

**Hackathon 项目名：LILI**

**项目负责人：Sandeep Sukhani，资深软件工程师；Ned Andreev，首席软件工程师；Salva Corts Sánchez，二级软件工程师；Vladyslav Diachenko，资深软件工程师**

2023 年 3 月，LILI 项目的 Hackathon 团队在寻找优化 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text) 中「大海捞针式」查询的办法 —— Loki 是我们的开源、可水平扩展、高可用、多租户日志聚合系统。在探索过程中，他们发现了一件大事：一种在 Loki 中管理高基数数据的更好方式，能显著提升查询性能。

有些元数据 —— 尤其是与基础设施相关的元数据 —— 很难嵌入日志行，基数又太高，若作为索引 label 存储就会损害性能。团队在 LILI 项目上的工作催生了一项新的 Loki 特性来解决这个挑战：**[结构化元数据](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)**。

结构化元数据是一种把元数据附加到日志上的方式，既不建立索引，也不写进日志行内容本身。这让用户能用低基数 label 维持长生命周期的 stream，同时又有地方存放高基数数据 —— 后者在查询时做过滤与分组是必需的。结构化元数据现已在 Grafana Loki 与 [Grafana Cloud Logs](https://grafana.com/docs/grafana-cloud/send-data/logs/?pg=blog&plcmt=body-txt) 中正式可用。

值得注意的是，LILI 项目还为用 [Bloom filter](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text#i-want-to-search-all-my-logs-for-a-unique-id)优化「大海捞针式」查询铺平了道路 —— 该特性正在开发中，应会随 Grafana Loki 3.0 发布很快推出。

*想了解更多结构化元数据，可以看我们的[技术文档](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)以及[「Loki 简明指南」博客系列](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)**。*

下图展示这三个项目的「Hackathon 原型 → 产品化」路径，以及它们在 2024 年初的状态：

```
 ┌──────────────────┬────────────────────┬──────────────────────┐
 │ 原型（Hackathon） │ 产品形态            │ 2024 年初状态         │
 ├──────────────────┼────────────────────┼──────────────────────┤
 │ Aggregator       │ Adaptive Metrics   │ 2023-11 GA，全套餐可用 │
 │ 2021-12          │ 降基数聚合推荐      │ 延伸：Adaptive Logs   │
 │ Mauro Stettler   │ (Grafana Cloud)    │ SailPoint 指标量 -33% │
 ├──────────────────┼────────────────────┼──────────────────────┤
 │ CrocoSpans       │ k6 分布式链路追踪   │ 2023-09 GA           │
 │ 2021-06          │ 负载测试结果 ↔ trace│ 已跑 5000+ 次测试     │
 │ Joe Elliott 等   │ (Grafana Cloud k6) │                      │
 ├──────────────────┼────────────────────┼──────────────────────┤
 │ LILI             │ 结构化元数据        │ Loki / Cloud Logs GA │
 │ 2023-03          │ 不进索引的元数据    │ Bloom filter 随 3.0  │
 │ Sandeep Sukhani 等│ (Grafana Loki)    │                      │
 └──────────────────┴────────────────────┴──────────────────────┘

 三次 Hackathon（每年 3 次）→ 近 50% 项目已发布 / 在路线图 / 进行中
```

三个项目的共同点很值得注意：它们都不是「再加一个功能」，而是**换了一种数据组织方式**（聚合降基数、trace 与测试结果对齐、元数据不进索引）。

> 💡 **译注**：这三个例子恰好覆盖了可观测性成本结构里的三个不同环节。Adaptive Metrics 动的是**存储前的数据**（把用不到的 label 组合聚合掉，减少 series 数）；结构化元数据动的是**索引结构**（把高基数信息从索引里挪出来，避免 index 膨胀）；而 CrocoSpans 动的是**排障时的关联**（把压测工具的结果和被压系统的 trace 用 trace ID 串起来，不用再靠时间戳猜）。理解这一点有助于判断某个「降本」特性到底省的是哪部分的钱 —— 存储、索引，还是人力。

*还有，如果你有兴趣了解 Grafana Labs 更广泛的创新文化，请看我们新的四集纪录片「**[The Story of Grafana](https://grafana.com/blog/2024/02/12/the-story-of-grafana-documentary-from-one-developers-dream-to-20-million-users-worldwide/?pg=grafana-labs-hackathon-projects-where-are-they-now&plcmt=in-text)**」。*

---

## 总结

**关键结论**

- 事实上，在我们最近 8 次 Hackathon 中出现的所有项目里，近 50% 已经发布、在路上或正在进行中
- 以身份安全厂商 SailPoint 为例，它通过内部努力加上采用 Adaptive Metrics，把指标量削减了 33%
- 值得注意的是，LILI 项目还为用 Bloom filter优化「大海捞针式」查询铺平了道路 —— 该特性正在开发中，应会随 Grafana Loki 3.0 发布很快推出

**行文脉络**

- 1. Adaptive Metrics
- 2. Grafana Cloud k6 中的分布式链路追踪
- 3. 结构化元数据

*（本段由正文结构与核心要点自动整理。）*
