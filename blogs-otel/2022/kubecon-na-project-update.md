# 来自 KubeCon 的 OpenTelemetry 项目与路线图更新

> 原文标题：OpenTelemetry Project and Roadmap Update from Kubecon
> 原文链接：<https://opentelemetry.io/blog/2022/kubecon-na-project-update/>
> 发布日期：文中未注明

---

## 核心要点

- 项目已被从最大到最小、从最前沿到最保守的各类组织测试、部署或正式使用
- 前 25 个贡献组织中有 10 个是最终用户，显示项目的健康度
- 社区持续增长：GitHub 上每月活跃开发者超过 800 人，来自 150 多个组织
- Demo 应用发布（包含所有支持语言的服务）

## 导读

2022 年对 OpenTelemetry 而言是不可思议的一年。Metrics 成为一等信号类型，与 OpenTelemetry 既有的分布式追踪支持一道，被用于生产服务和基础设施，将关键性能数据发送到任意可观测性后端处理。我们放眼望去，都能看到 OpenTelemetry 在各类组织中被测试、推出或已投入使用——从最大到最小、从最前沿到历来谨慎的机构。

---

自 1 月以来，我们交付了：

- Metrics：在规范中定义，并在 Java、JS、.NET 和 Python SDK 及插桩中交付，支持贯穿 Collector 和协议。更多语言实现正在路上。
- 为所有语言提供更多插桩。
- [一个出色的 demo 应用](../announcing-opentelemetry-demo-release)，包含以每种支持语言编写的服务，均已用 OpenTelemetry 插桩。这是了解 OpenTelemetry 实践示例的绝佳方式，可供学习或实验，且 demo 也可用于测试不同的可观测性分析系统。
- C++、Erlang 等若干新语言的追踪稳定性。
- Ruby、Erlang、Swift 和 .NET 自动插桩的进展。
- logs（OpenTelemetry 第三类信号）的重大进展。
- 文档！
- 各组件的各种改进。

社区也在大幅增长。[我们目前在 GitHub 上有来自 150 个不同组织的 800 多名月活开发者](https://opentelemetry.devstats.cncf.io/d/7/companies-contributing-in-repository-groups?orgId=1&from=now-4y&to=now)。其中越来越多的贡献者是终端用户——[我们贡献排名前 25 的组织中有 10 个](https://opentelemetry.devstats.cncf.io/d/5/companies-table?orgId=1)——这对项目而言是一个非常健康的信号。人们和公司从 OpenTelemetry 中获益良多，以至于他们开始回馈，让它对每个人都更有用。

> 💡 **译注**：**Signal（信号）** 是 OpenTelemetry 用来指代一类遥测数据的概念，目前主要有四类：traces（追踪）、metrics（指标）、logs（日志）、profiles（剖析）。"一等信号类型" 意味着该信号在 API/SDK/Collector/协议各层都有完整且稳定的规范与实现，可放心用于生产。

我们正在 KubeCon 期间发布此文，届时许多社区成员和终端用户将齐聚一堂，讨论 OpenTelemetry、其使用方式、如何改进以及未来方向。今年 5 月的 KubeCon EU 上，我们[启动了创建更正式 OpenTelemetry 路线图的过程](https://docs.google.com/document/d/1jt47KPwgDG_-4kR4J5GtFSCEhQO3CHgUdAwpCKTQHO8/edit#)，并将在底特律继续这一过程。我在大会前撰写此文，无法发布完整结果，但以下是我们认为最重要的一些事项：

- 完成 logs：完成完整规范，随后在各语言中实现该规范。
- 让 OpenTelemetry 更易用，既从技术上（新功能与新能力，如 OpenTelemetry 控制平面），也通过文档、收集用户反馈等途径。
- 客户端插桩：扩展 OpenTelemetry 以从 web、移动端和桌面客户端应用采集性能数据。这可用于采集真正面向用户的 SLO 数据、在 trace 中展示端到端延迟等。
- Profiling，把服务性能（当前通过 metrics 和 traces 采集）与代码内实际函数性能关联起来。
- 改善贡献者与维护者体验。

我们今年余下时间及明年的重点，既是完善 OpenTelemetry 在所有语言、场景和集成中的现有功能，也推进上述路线图事项。如上所述，未来几周我们将发布一份纳入这些内容的更正式路线图文档，但需注意，各项的优先级与进展取决于投入的精力和参与各项的社区成员数量。

其中许多（如 logs、客户端插桩、profiling）已在推进中。我们对这些新倡议感到兴奋，因为它们不仅扩展了项目的实用性、使其更贴近最初愿景，还为社区带来了一波新成员，他们已将自己的知识、经验和热情倾注到 OpenTelemetry 中。对项目而言这是激动人心的时期，看到它如此快速地成长和被采纳，令所有参与者都倍感振奋。

---

## 总结

**关键结论**

- 项目已被从最大到最小、从最前沿到最保守的各类组织测试、部署或正式使用
- 前 25 个贡献组织中有 10 个是最终用户，显示项目的健康度
- 社区持续增长：GitHub 上每月活跃开发者超过 800 人，来自 150 多个组织

*（本段由正文结构与核心要点自动整理。）*
