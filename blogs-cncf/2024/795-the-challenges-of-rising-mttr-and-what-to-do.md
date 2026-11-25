# MTTR 不断上升的困境，以及可以做什么

> 原文标题：The challenges of rising MTTR — and what to do
> 原文链接：https://www.cncf.io/blog/2024/04/18/the-challenges-of-rising-mttr-and-what-to-do/
> 发布日期：2024-04-18
> 原文作者：Jake O'Donnell（Logz.io）

---

## 核心要点

- 2024 年 Observability Pulse 调查（500+ IT 从业者）显示：**82% 的受访者 MTTR 超过一小时**，其中 44% 需要数小时、25% 需要半天、约 10% 超过一天。
- 这是一个持续恶化的趋势：MTTR 超过一小时的比例从 2021 年的 **47%** 涨到 2022 年的 **64%**、2023 年的 **74%**，2024 年达到 **82%**。
- 首要障碍是**知识缺口**：48% 的受访者把「团队缺乏相关知识」列为云原生可观测性的最大挑战，其次是总拥有成本与数据量（42%）。
- Kubernetes 加剧了难度：约 70% 的组织已实施、正在测试或计划在半年内实施 Kubernetes，而在生产环境运行它的组织里，**40%** 把监控与排障列为头号挑战。
- 应对方向有两条：一是**收敛复杂度**（28% 计划转向可观测性与安全监控的共享模型，2023 年这一比例是 15%），二是把人工动作交给自动化、AI/ML 与增强监控。

## 导读

这篇文章讨论的是一个反直觉的现象：可观测性投入在增加、工具在变多，但生产事故的平均恢复时间却在变长。作者用 2024 年 Observability Pulse 的调查数据把这条趋势量化出来——四年间 MTTR 超一小时的比例翻了近一倍。更值得看的是数据背后的归因：主要瓶颈不是工具不够，而是团队不知道该怎么用（48% 提到知识缺口），以及环境本身太复杂（Kubernetes 的监控排障被 40% 的受访者列为头号难题）。文章后半部分是 Logz.io 的产品能力介绍，读的时候需要把它和前面的调查数据分开看：前半段的趋势判断有数据支撑，后半段是厂商方案，取舍要自己判断。

---

数据量在飙升，环境在变得越来越复杂。应用与系统出故障的风险极高，而生产事故的平均恢复时间（MTTR）正朝错误的方向移动。

服务中断不仅危及关键基础设施，还直接影响组织的利润。尽快恢复受影响的服务因此变得至关重要，因为它与业务连续性和韧性直接相关。

MTTR 是可观测性的一项关键指标，它是衡量组织在生产事故后恢复常态能力的晴雨表。事实上，解决问题所需的周转时间越短，业务运行就越顺畅。

本质上，MTTR 不仅体现了可观测性的有效性，也体现了组织整体的运营效率。

然而，尽管在可观测性方案上的投入不断加大、可用工具不断增多，MTTR 的走向却讲了一个让人清醒的故事。[2024 年 Observability Pulse 调查](https://logz.io/observability-pulse-2024/?utm_medium=referral&utm_source=cncf)访问了 500 多名 IT 从业者，结果表明他们所在组织的 MTTR 正在变长。

这引出了关于现有可观测性体系有效性、以及在复杂环境中管理运营事故策略的切实疑问。

> 💡 **译注**：MTTR 这个指标值得留意它的口径问题。它通常指从「告警触发」到「服务恢复」的时间，但起点和终点在不同团队的定义可能相差很远——有的从用户投诉算起，有的从监控发现算起；终点有的算「止血」（回滚、切流量），有的算「根因修复」。所以跨组织比较 MTTR 数字要谨慎，它更适合当作自己团队的纵向趋势指标，而不是横向 KPI。文章后面给出的四年趋势之所以有意义，正是因为同一个调查问卷的口径是一致的。

## 2024 年 MTTR 的棘手走势

我们向 Pulse 受访者提了几个关于其组织 MTTR 的问题，结果显示各组织要么进展微小，要么在退步。

近 23% 的人表示他们在缩短 MTTR 上取得了很大进展，另有 9% 表示已大幅缩短 MTTR。但近五分之一的人表示其 MTTR 仍需改善，而占比最大的一个群体——41%——表示这块进展缓慢。

最关键的是，我们请受访者描述他们在生产事故期间的当前 MTTR。略低于五分之一（18%）表示在一小时以内。44% 表示需要几个小时，四分之一表示需要半天。略多于十分之一表示从生产事故中恢复需要超过一天。还有少数 2% 表示他们的 MTTR 可能是数周甚至更长。

这仍然意味着 82% 的受访者的 MTTR 超过一小时。这延续了我们调查结果中令人不安的同比趋势：2021 年 47% 的受访者表示 MTTR 超过一小时，2022 年是 64%，2023 年增长到 74%。

这意味着，尽管对可观测性的重视在提升，尽管有大量本应帮助从生产事故中恢复的工具与流程，MTTR 依然在朝错误的方向走。

## 为什么组织的 MTTR 可能在变长？

MTTR 为何持续变长，答案可能因团队而异。不过，2024 年 Pulse 调查中的其它一些数据，为环境中的挑战以及它们如何影响 MTTR 提供了线索。

调查的另一个主要发现，是关于「在云原生环境中获得可观测性的主要挑战」这个问题。最常见的回答是团队缺乏相关知识，占 48%。如果近一半的团队在可观测性上存在[知识缺口](https://logz.io/blog/reduce-mttr-talent-gap-logzio-alert-recommendations/?utm_medium=referral&utm_source=cncf)，那么它与生产事故恢复缓慢之间的联系就不难看出。

此外，有 42% 的受访者把总拥有成本与庞大数据量列为云原生可观测性的挑战。环境的复杂度，以及环境产生的海量数据，很可能正是 MTTR 变慢的元凶。

在想 MTTR 变长的原因时，[Kubernetes](https://logz.io/blog/tracing-your-steps-toward-full-kubernetes-observability/?utm_medium=referral&utm_source=cncf) 是另一个需要考虑的方面。约 70% 的组织表示他们已经实施了 Kubernetes、正在开始测试，或者会在未来六个月内实施。而在已经运行它的组织中，40% 的受访者把监控/排障列为生产环境运行 Kubernetes 的头号挑战，安全以 37% 排在第二。

## 能做什么来降低 MTTR？

降低复杂度可能是[缩短 MTTR](https://logz.io/blog/5-tips-for-faster-troubleshooting-to-reduce-mttr/?utm_medium=referral&utm_source=cncf) 的部分答案。作为这个策略的一部分，团队可以考虑合并服务。近十分之三（28%）的 Pulse 受访者表示，他们计划转向更偏向共享模型的可观测性与安全监控方式，这一比例高于 2023 年的 15%。

MTTR 的问题也应该促使团队考虑「更聪明地工作」而不是「更努力地工作」。组织可以考虑自动化、AI/ML 与增强监控方面的技术选项，把当前许多团队需要人工完成的动作自动化。

[Logz.io 的 Open 360™ 可观测性平台](https://logz.io/platform/?utm_medium=referral&utm_source=cncf)旨在帮助组织充分释放其关键系统与应用的价值，并降低 MTTR。借助 [Kubernetes 360](https://logz.io/platform/kubernetes-360/?utm_medium=referral&utm_source=cncf) 提供的全局基础设施视图，以及 [App 360](https://logz.io/blog/how-to-implement-app-360/?utm_medium=referral&utm_source=cncf) 作为传统 APM 的高性价比替代方案，Logz.io 可以帮助你[加速云监控](https://logz.io/solutions/accelerate-cloud-monitoring/?utm_medium=referral&utm_source=cncf)，并为从生产事故中恢复争取更有利的位置。

借助 Open 360，组织可以利用这些能力降低 MTTR，在出问题时让生产环境重新回到正轨：

- [Service Overview](https://logz.io/blog/logzio-service-overview-simplify-observability/?utm_medium=referral&utm_source=cncf) 把基础设施与应用上的遥测数据和洞察统一到单一界面。
- [Service Map](https://logz.io/blog/service-map/?utm_medium=referral&utm_source=cncf) 可视化微服务架构中的数据流、依赖关系与关键性能指标，让调查与排障更容易。Service Map 会自动发现并映射服务以及服务之间的互联关系——在服务性能的语境下提供整个分布式系统的单一视图。
- 如果你在 trace 中发现 CPU 指标尖刺或延迟，可以通过我们的 [Event Correlation](https://logz.io/solutions/accelerate-cloud-monitoring/#correlate?utm_medium=referral&utm_source=cncf) 能力在 logs、metrics、traces 之间做关联，立刻获得问题上下文，追查生产问题的根因。
- [App 360 的异常检测](https://logz.io/blog/anomaly-detection-application-observability/?utm_medium=referral&utm_source=cncf)让用户能自动监控并告警那些他们认为直接影响业务或 SLO 要求的服务与微服务中发生的任何问题。
- [Alert Recommendations](https://logz.io/blog/reduce-mttr-talent-gap-logzio-alert-recommendations/?utm_medium=referral&utm_source=cncf) 通过监督式机器学习对平台用户采取的动作建模，然后在后续用户面对类似问题时给出建议。
- Logz.io 的 [Data Optimization Hub](https://logz.io/solutions/reduce-observability-costs/#noisy?utm_medium=referral&utm_source=cncf) 功能让清除噪声数据变得容易——这些噪声会掩盖快速排障所需的关键洞察。客户可以使用 Logz.io 的自助工具，或直接获得我们支持工程师的帮助来识别并清除噪声数据。

[今天就注册 Open 360 免费试用](https://logz.io/freetrial/?utm_medium=referral&utm_source=cncf)，看看它如何帮助你的组织更好地应对 MTTR。

---

## 总结

- **趋势比绝对值更值得关注**：单看 82% 这个数字意义有限，但从 47% 一路涨到 82% 的四年曲线说明问题在系统性恶化，而不是个别团队执行不力。
- **瓶颈在人，不在工具**：48% 提到知识缺口、41% 自认进展缓慢，说明继续堆工具的边际收益已经很低；先解决「会用」的问题更实际。
- **Kubernetes 是复杂度的放大器**：它既是 70% 组织的既定方向，又是 40% 组织在生产中监控排障的头号难题——两者的重叠部分就是 MTTR 恶化最严重的区域。
- **收敛比扩张更有效**：28% 的组织从独立工具转向共享的可观测性 + 安全监控模型（2023 年只有 15%），这个翻倍说明行业已经意识到工具碎片化本身在拖慢排障。
- **自动化针对的是「重复判断」而非「判断」**：告警推荐、异常检测这类能力的价值在于把过去依赖资深工程师经验的动作沉淀下来，缓解知识缺口。
- 一句话概括：**MTTR 变长不是因为看不见问题，而是因为看见之后没人知道该往哪看——解法是减少要看的系统和补上判断能力，而不是再装一块仪表盘。**
