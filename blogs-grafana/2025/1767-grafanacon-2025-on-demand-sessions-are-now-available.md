# GrafanaCON 2025：点播场次现已上线！

> 原文标题：GrafanaCON 2025: On-demand sessions are now available!
> 原文链接：https://grafana.com/blog/grafanacon-2025-on-demand-sessions-are-now-available/
> 发布日期：2025-06-10

---


## 核心要点

- 根据我们第三届年度可观测性调查报告，70% 的组织在某种程度上同时使用 Prometheus 与 OpenTelemetry，其中 34% 在生产环境中使用它们
- 解决方案是：一个 Grafana dashboard，客户端团队可以用它在 10 分钟内、有把握地回答 200+ 核心错误指标的这些问题
- 今天我们很高兴分享：GrafanaCON 2025 的场次现已提供点播！
- 3 月 2 日，Firefly Aerospace 成为第一家完成完全成功登月的商业公司
- GrafanaCON 2025 议程排得很满，包括技术深度分享、用户主导的场次，以及一系列互动活动，帮助你更上手地玩技术、激发创造力、建立人脉

## 导读

上个月我们举办了迄今规模最大的一届 GrafanaCON，把来自世界各地的可观测性爱好者聚到西雅图，共度三天开源讨论与社区交流。（全文分 2 个小节展开。）

---

[GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 议程排得很满，包括技术深度分享、用户主导的场次，以及一系列互动活动，帮助你更上手地玩技术、激发创造力、建立人脉。

今天我们很高兴分享：GrafanaCON 2025 的场次现已提供点播！所以如果你没能到现场，现在可以在家补上所有最新公告、开源更新与鼓舞人心的社区用例。

下面我们挑出几场你现在就能开始观看的点播场次。想看活动全部点播场次清单，可以访问 [GrafanaCON 2025 官网](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt)。

## 来自 Grafana Labs 团队

在 GrafanaCON 2025 上，Grafana Labs 团队成员分享了开源项目的最新进展，以及推进你可观测性策略的最佳实践与洞察。部分点播场次包括：

### [GrafanaCON 2025 开场主题演讲](https://grafana.com/events/grafanacon/2025/keynote-grafana-12/?pg=blog&plcmt=body-txt)

将近十几位 Grafanista 参与了开场主题演讲——这是我们一年一度最大社区大会的正式开幕。Grafana Labs CEO/联合创始人 Raj Dutt 与 Grafana 创造者 Torkel Ödegaard 回顾了过去一年的亮点，同时我们工程团队的成员围绕开源项目做了令人兴奋的发布，并揭晓了 Grafana 12 的亮点。

### [Grafana 12 深度解读](https://grafana.com/events/grafanacon/2025/grafana-12-deep-dive/?pg=blog&plcmt=body-txt)

产品高级总监 Mitch Seaman 与工程总监 Mihaela Maior 主持了这场年度深度解读，对象是你最爱的 dashboard 工具的最新大版本：Grafana 12。与他们一起的还有构建 Grafana 新特性与功能的工程师：从 dashboards as code、配置存于 git 与动态 dashboard，到告警与应用平台的更新，以及更多。

### [用 Grafana 的 Metrics Drilldown 更轻松、更快速地探索复杂指标](https://grafana.com/events/grafanacon/2025/explore-complex-metrics-with-metrics-drilldown/?pg=blog&plcmt=body-txt)

为了简化复杂指标的探索，我们把 Metrics Drilldown 应用引入 Grafana，作为一种无代码的快速洞察数据的方式。在这场闪电演讲中，高级软件工程师 Brendan O'Handley 演示了 Metrics Drilldown 的能力，包括它新颖的指标探索方式——把 OpenTelemetry resource attributes 与 Prometheus labels 整合；通过单一界面访问可配置的 OTel 体验；对 Prometheus labels 与 OTel resource attributes 做统一过滤；为复杂指标 join 提供智能查询插值；以及自动的上下文感知指标过滤与拆解。

如果你想进一步了解 Grafana Drilldown 如何简化数据探索，别忘了看我们的 [Logs Drilldown](https://grafana.com/events/grafanacon/2025/logs-drilldown-grafana-loki/?pg=blog&plcmt=body-txt)、[Traces Drilldown](https://grafana.com/events/grafanacon/2025/traces-drilldown-grafana-tempo/?pg=blog&plcmt=body-txt) 与 [Profiles Drilldown](https://grafana.com/events/grafanacon/2025/continuous-profiling-with-profiles-drilldown/?pg=blog&plcmt=body-txt) 场次。

### [k6 1.0：这个期待已久的大版本如何让测试更容易上手](https://grafana.com/events/grafanacon/2025/k6-1.0-release-performance-testing/?pg=blog&plcmt=body-txt)

Testing, testing, 1, 2, … 1.0！Grafana k6 v1.0 来了。这个对开发者友好的开源负载测试工具达成了这一重要里程碑：核心功能稳定，并带来一套让上手更容易的新工作流。在这场分享中，k6 贡献者 Théo Crevon 与 Ayush Goyal 演示了原生可扩展性（不再需要 xk6 这类变通方案）；用于简化并自动化创建 TypeScript 测试的 OpenAPI 转换器；以及 k6 Studio——一个让人人都能简化性能测试的桌面应用。

无论你是后端开发者、QA 工程师还是 DevOps 从业者，这场分享都能给你足够的知识，快速上手 k6 并利用这个已经稳定的项目。

### [Grafana Alloy：把 OpenTelemetry Collector 与高性能 Prometheus pipeline 合而为一](https://grafana.com/events/grafanacon/2025/opentelemetry-collector-distribution-with-native-prometheus-pipeline-grafana-alloy/?pg=blog&plcmt=body-txt)

根据我们[第三届年度可观测性调查报告](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt)，70% 的组织在某种程度上同时使用 Prometheus 与 OpenTelemetry，其中 34% 在生产环境中使用它们。这正是 Grafana Alloy——OpenTelemetry Collector 的开源发行版——专注于把 OTel 与 Prometheus 的长处结合起来，提供真正优化的混合体验的原因。

在这场分享中，开发者项目总监 Ted Young 与高级软件工程师 Johanna Öjeling 演示了 Alloy 如何以**单一二进制部署**同时提供 OpenTelemetry Collector 发行版与高性能 Prometheus pipeline；调试工作流；以及用户在规模化运行中看到的性能与成本收益。

### [Agent 驱动的 Grafana：超越 AI 聊天式交互](https://grafana.com/events/grafanacon/2025/ai-agent-driven-grafana/?pg=blog&plcmt=body-txt)

这场分享探讨 LLM 的使用方式如何从简单的对话式交互，演进为能在 Grafana 生态内执行任务的主动 agent。Grafana AI/ML 团队首席工程师 Yas Ekinci 演示了 agentic 工作流的新兴模式，让 AI 能直接与可观测性工具和数据交互。这场分享展示了 LLM agent 如何被使能与 Grafana 交互，并给出了这些 agent 方式在哪些场景改善可观测性工作流、减少手工操作、帮助团队更高效地驾驭监控环境的实践演示。

## 来自社区

用户的声音是任何一届 GrafanaCON 的基石。今年，社区成员分享了他们如何使用 Grafana 及其扩展开源生态，做出了不少迷人、富有创意、且（真的）堪称星际级的用例。部分 GrafanaCON 2025 点播用户故事包括：

### [Dashboard 送上月球：Grafana 在 Firefly Blue Ghost 任务运营中的角色](https://grafana.com/events/grafanacon/2025/firefly-blue-ghost-grafana-dashboards-to-the-moon/?pg=blog&plcmt=body-txt)

说到航天器运营，容不得半点差错——当你必须做出关键决策时，眼前有清晰、有洞察的实时数据真的会改变结果。3 月 2 日，Firefly Aerospace 成为第一家完成完全成功登月的商业公司。在这场分享中，Blue Ghost Mission 1 飞行主任 Jesus Charles 带你从内部视角看这次任务、运营团队，以及 Grafana 在从近地轨道到月面全程监控航天器系统中所扮演的角色。

了解团队如何快速构建可靠的 dashboard 来实时跟踪关键遥测数据，从而实现 Firefly 的月球雄心。

### [用一个可扩展、颜色编码的 Grafana dashboard 监控 EA App 的 200+ 核心错误指标](https://grafana.com/events/grafanacon/2025/electronic-arts-how-to-monitor-error-metrics/?pg=blog&plcmt=body-txt)

面对依赖众多、跨多种环境运行的复杂客户端，Electronic Arts（EA）团队需要一个现代错误监控系统，来回答关于 EA App 的关键问题：

- 应用是否健康？
- 哪个构建的哪个部分出了问题？
- 这个问题是外部的吗？

解决方案是：一个 Grafana dashboard，客户端团队可以用它在 10 分钟内、有把握地回答 200+ 核心错误指标的这些问题。在这场分享中，软件工程师 Kenny Chen 走查了这个 dashboard 结构化、可扩展的颜色编码行模式，它支持快速视觉评估并降低认知负担。Kenny 解释了团队如何为异常检测建立准确的阈值，以及用 templating 实现自动更新与告警——确保 800+ panel 与 200+ 告警始终最新，只需极少量人工干预，从而提供可靠、实时的监控。

### [Dropbox 的 Loki：可靠地做 PB 级日志的策略](https://grafana.com/events/grafanacon/2025/loki-at-dropbox-logging-at-petabyte-scale/?pg=blog&plcmt=body-txt)

你如何管理 PB 级日志？在这场分享中，基础设施软件工程师 Chris Hodges 分享了把 Grafana Loki 扩展到为 Dropbox 1000+ 服务管理数 PB 非结构化日志的来之不易的经验。了解他的团队如何把一个单体的分布式 Loki 集群演进成可靠的 PB 级日志平台，同时平衡开发者需求与运维现实。

Chris 分享了在企业规模运营 Loki 的策略，包括多租户防护栏、label 基数控制、运行时 kill switch、limit 配置与 multihoming。

*你可以在 [GrafanaCON 2025 官网](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt)查看所有这些点播场次以及更多内容。如果你想了解其它即将举行的活动——线下或线上——请查看 Grafana Labs 的[活动页面](https://grafana.com/events/?pg=blog&plcmt=body-txt)。*

---

下图按"谁在讲"梳理本文推荐的场次结构：

```
 GrafanaCON 2025 点播场次
 ┌──────────────────────────────────┬────────────────────────────────────┐
 │ Grafana Labs 团队                 │ 社区用户                            │
 ├──────────────────────────────────┼────────────────────────────────────┤
 │ 开场 keynote（Grafana 12 发布）   │ Firefly Blue Ghost 登月任务运营      │
 │ Grafana 12 deep dive              │ EA App 200+ 错误指标 dashboard       │
 │ Metrics Drilldown 探索复杂指标    │ Dropbox 的 Loki：PB 级日志策略       │
 │ k6 1.0 发布                       │                                     │
 │ Grafana Alloy（OTel+Prom）        │                                     │
 │ Agent 驱动的 Grafana              │                                     │
 └──────────────────────────────────┴────────────────────────────────────┘
            │                                        │
            ▼                                        ▼
   我能用上什么新能力？                     别人在真实规模下怎么用？
   （产品方向 + 最佳实践）                  （踩过的坑 + 架构取舍）
```

> 💡 **译注**：本文这类"点播上线"公告的实际用途是**给议程做分类导航**。理解其结构比逐条看标题更有用：Grafana Labs 团队的场次偏"能力说明"（新版本发布、产品方向），社区场次偏"落地经验"（规模、故障、取舍）。按你的目的选看，能大幅减少观看时间。

> 💡 **译注**：注意 k6 1.0 里提到"原生可扩展性（no more xk6 workarounds）"。xk6 是此前扩展 k6 的编译期方案——你需要自己编译一个包含插件的 k6 二进制。1.0 通过原生扩展机制取代这个流程，这是"1.0"作为稳定性里程碑之外更实际的改进。

> 💡 **译注**：Alloy 那段的关键词是 **single binary deployment**：它同时是 OpenTelemetry Collector 的发行版、又内置高性能 Prometheus pipeline。这意味着混合环境（一部分服务用 OTel SDK，一部分暴露 Prometheus endpoint）可以用一套 agent 采集，而不必维护两套 pipeline。

> 💡 **译注**：Dropbox 场次列的五个手段值得记住，它们是 Loki 大规模运营的标准工具箱：**多租户防护栏**（防止单租户打爆集群）、**label 基数控制**（Loki 最核心的成本与性能约束）、**运行时 kill switch**（出问题时的紧急断路）、**limit 配置**（按租户限速限流）、**multihoming**（把写入同时送往多个集群/区域）。这几乎是任何 Loki 生产部署都会碰到的清单。

---

## 总结

**关键结论**

- 根据我们第三届年度可观测性调查报告，70% 的组织在某种程度上同时使用 Prometheus 与 OpenTelemetry，其中 34% 在生产环境中使用它们
- 解决方案是：一个 Grafana dashboard，客户端团队可以用它在 10 分钟内、有把握地回答 200+ 核心错误指标的这些问题
- 今天我们很高兴分享：GrafanaCON 2025 的场次现已提供点播！

**行文脉络**

- 来自 Grafana Labs 团队
- 来自社区

*（本段由正文结构与核心要点自动整理。）*
