# ObservabilityCON 2023 议程：全栈可观测性、真实用户监控、Kubernetes 监控等

> 原文标题：ObservabilityCON 2023 agenda: full stack observability, real user monitoring, Kubernetes monitoring, and more
> 原文链接：https://grafana.com/blog/observabilitycon-2023-agenda-full-stack-observability-real-user-monitoring-kubernetes-monitoring-and-more/
> 发布日期：2023-10-05

---

## 核心要点

- 过程中，团队自研了一个库，用于在约 750 个微服务中引入 OpenTelemetry
- 社区案例的可信度在于「同样的工具、不同的约束」：从 750 个微服务到 2 万个 pod，规模差异本身就是最有价值的参考
- 与 Grafana Loki、服务等级目标（SLO）与 Grafana k6相关的技术实操工作坊
- 因此我们很兴奋地揭晓 ObservabilityCON 2023 完整议程，其中包含由社区主导的会议，展示业内领先专家的独特可观测性旅程与成功故事

## 导读

社区的声音是任何 Grafana Labs 活动的基石。因此我们很兴奋地揭晓 [ObservabilityCON 2023 完整议程](https://grafana.com/about/events/observabilitycon/2023/agenda/?pg=blog&plcmt=body-txt)，其中包含由社区主导的会议，展示业内领先专家的独特可观测性旅程与成功故事。（全文分 2 个小节展开。）

---

[立即注册 ObservabilityCON！](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt#register)

今年 ObservabilityCON 2023（我们首屈一指的开源可观测性活动，将于 11 月 14–15 日在伦敦举行）的阵容有太多值得期待的内容，从 Grafana Cloud 迁移中的经验教训，到用 Grafana LGTM Stack（[Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 管日志、[Grafana](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt) 管指标）支撑复杂混合云与多云环境的成功策略。

%3Aquality(90)%2F&w=3840&q=75)

务必今天就注册参加 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)！座位有限，100 英镑的早鸟价只在 10 月 20 日前有效。（全价票为 180 英镑。）

下面看看会有哪些人加入我们。

## ObservabilityCON 2023：社区成功故事

### [借助 OpenTelemetry，ComplyAdvantage 两次重构了它的可观测性](https://grafana.com/about/events/observabilitycon/2023/how-complyadvantage-overhauled-observability-with-grafana-opentelemetry/?pg=blog&plcmt=body-txt?pg=blog&plcmt=body-txt)

提供合规与风险管理工具的 ComplyAdvantage，两年内两次重构了其可观测性平台：先从 Grafana OSS 迁到 Datadog，又从 Datadog 迁到 Grafana Cloud。来听首席 SRE Adam Wilson 讲述他的团队在可观测性方法上的演进，以及 OTel 使用量的提升如何让两次迁移成为可能 —— 并充分利用 Grafana Cloud 的指标、日志、trace、Kubernetes 监控等能力。

%3Aquality(90)%2F&w=3840&q=75)

### [Maersk 如何用 Grafana LGTM Stack 在可观测性之海航行](https://grafana.com/about/events/observabilitycon/2023/how-maersk-consolidated-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)

航运与物流领域的全球领导者 Maersk 正在开辟通往更强可观测性的道路。为简化运营、让开发者能在可观测性上掌舵，Maersk 踏上了把工具整合到统一平台的旅程。来听平台工程总监 Roshith Radhakrishnan 与可观测性平台高级工程经理 Henry Kühl 揭晓：Maersk 如何借助 Grafana LGTM Stack 并辅以用于真实用户监控（RUM）的 Grafana Faro，彻底革新其可观测性。

%3Aquality(90)%2F&w=3840&q=75)

### [圆桌讨论：我们在超大规模构建可观测性中学到了什么](https://grafana.com/about/events/observabilitycon/2023/building-massive-scale-observability-panel/?pg=blog&plcmt=body-txt)

来参加这场深度对话，与来自 Just Eat [Takeaway.com](http://Takeaway.com)、Sky 和 BlackRock 的可观测性负责人交流。他们将分享各自组织在可观测性旅程中的故事、对在企业内规模化可观测性的看法，以及对当前行业趋势的观点。

%3Aquality(90)%2F&w=3840&q=75)

### [Actian 与 Grafana Cloud：寻找可定制的可观测性工具](https://grafana.com/about/events/observabilitycon/2023/how-actian-created-customizable-observability-tool-with-grafana/?pg=blog&plcmt=body-txt?pg=blog&plcmt=body-txt)

过去几年，Actian 从只提供本地部署的数据集成、管理与分析产品，转向同时支持混合云与多云环境。为跟上变化，团队需要一个可定制的可观测性工具，并在 Grafana Cloud 中找到了它。首席云运维工程师 Suleyman Kutlu 将分享团队历程：从指标与日志起步，逐步扩展到负载测试、前端可观测性、事件响应与管理（IRM）等。

%3Aquality(90)%2F&w=3840&q=75)

### [LGTM Stack 如何改变 Wise Payments 的可观测性文化](https://grafana.com/about/events/observabilitycon/2023/how-wise-payments-used-grafana-lgtm-stack-to-reduce-observability-complexity/?pg=blog&plcmt=body-txt)

作为欧洲跨境汇款领域的领导者，Wise Payments 的可观测性团队长期为公司开发者提供众多工具。但随着成本与复杂度上升，可观测性工程负责人 Ibukun Itimi 与可靠性组负责人 Andrew Brown 看到了一个改变机会 —— 不只是换工具，而是改变整体可观测性文化。本场会议中，Ibukun 与 Andrew 将重点介绍 Grafana LGTM Stack 如何让团队更聚焦产品，从「对外部工具的调参者」转变为「内部可观测性专业能力的提供者」。

%3Aquality(90)%2F&w=3840&q=75)

### [Pipedrive 如何把整套可观测性技术栈切换到 OpenTelemetry 与 LGTM](https://grafana.com/about/events/observabilitycon/2023/how-pipedrive-migrated-observability-to-opentelemetry-and-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)

云端 CRM 公司 Pipedrive 一直在不懈地现代化其可观测性技术栈，先是采用 Grafana 可视化与 Grafana Mimir 承载 Prometheus 指标。最近，他们完成了分布式追踪从第三方 SaaS 提供商迁移到 OpenTelemetry 与 Grafana Tempo，并把日志技术栈从 Graylog 迁到 Grafana Loki。过程中，团队自研了一个库，用于在约 750 个微服务中引入 OpenTelemetry。来听可观测性平台团队负责人 Karl-Martin Karlson 分享 Pipedrive 在横跨 8 个数据中心、5 个物理位置、超过 2 万个 Kubernetes pod 的基础设施上迁移到 LGTM Stack 的历程。

## ObservabilityCON 2023 议程的更多亮点

除了这些令人兴奋的社区主导会议，ObservabilityCON 2023 还将包含：

- 与 [Grafana Loki](https://grafana.com/about/events/observabilitycon/2023/workshops/introduction-to-loki/?pg=blog&plcmt=body-txt)、[服务等级目标（SLO）](https://grafana.com/about/events/observabilitycon/2023/workshops/introduction-to-slos/?pg=blog&plcmt=body-txt)与 [Grafana k6](https://grafana.com/about/events/observabilitycon/2023/workshops/introduction-to-grafana-k6/?pg=blog&plcmt=body-txt)相关的[技术实操工作坊](https://grafana.com/about/events/observabilitycon/2023/workshops/?pg=blog&plcmt=body-txt)
- 由 Grafana Labs CEO 兼联合创始人 Raj Dutt、CTO Tom Wilkie 以及 Grafana Labs 工程团队成员带来的[开幕主题演讲](https://grafana.com/about/events/observabilitycon/2023/keynote/?pg=blog&plcmt=body-txt)，他们将揭晓 Grafana「大帐篷」理念与 LGTM Stack 的一些重大更新
- 由 Grafana Labs 专家带来的[技术深度剖析会议](https://grafana.com/about/events/observabilitycon/2023/agenda/?pg=blog&plcmt=body-txt)
- 广受欢迎的「Ask the Experts」展台
- 大量（现场的！）与同行和同事交流的机会

想了解更多，请看完整的 [ObservabilityCON 2023 议程](https://grafana.com/about/events/observabilitycon/2023/agenda/?pg=blog&plcmt=body-txt)。如果无法到场，[现在就登记](https://grafana.com/about/events/observabilitycon/2023/keynote/?pg=blog&plcmt=body-txt)观看主题演讲直播！

下图示意本届议程的构成：

```
   ┌──────────────────────────────────────────────────────────────┐
   │  ObservabilityCON 2023（伦敦，11/14–15）                     │
   ├───────────────────────────┬──────────────────────────────────┤
   │ 社区案例（6 场）          │ Grafana Labs 环节                │
   │  · ComplyAdvantage        │  · 开幕 keynote（Raj/Tom）       │
   │  · Maersk                 │  · 技术深度剖析                  │
   │  · Just Eat/Sky/BlackRock │  · 工作坊：Loki / SLO / k6       │
   │  · Actian                 │  · Ask the Experts 展台          │
   │  · Wise Payments          │                                  │
   │  · Pipedrive              │                                  │
   ├───────────────────────────┴──────────────────────────────────┤
   │  早鸟 £100（截至 10/20）→ 全价 £180                          │
   └──────────────────────────────────────────────────────────────┘
```

社区案例的可信度在于「同样的工具、不同的约束」：从 750 个微服务到 2 万个 pod，规模差异本身就是最有价值的参考。

> 💡 **译注**：文中反复出现的 LGTM Stack 是 Grafana Labs 对自家四个开源项目的合称 —— **L**oki（日志）、**G**rafana（可视化/查询入口）、**T**empo（trace）、**M**imir（指标）。注意它不是「LGTM（Looks Good To Me）」的玩笑，而是刻意选的同名缩写。

> ### 我们想听听你的声音！
>
> 在 ObservabilityCON 2023 之前，我们想更多了解你的可观测性实践、挑战与目标。Grafana Labs 已启动[第二届年度可观测性调查](https://docs.google.com/forms/d/e/1FAIpQLSfEDVCT0Wax4CdZxy2t4Z_P2lg8JPZDCeW3BlcEJPeOz4e-aw/viewform)，非常希望你能参与。（我们保证只要 5 分钟！）所有回答都是匿名的 —— 另外我们是不是忘了说，还有机会获得 Grafana 周边？

*ObservabilityCON 2023 的倒计时已正式开始！如果还没注册，[今天就报名](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt#register)，在这场不容错过的开源可观测性活动上锁定你的位置。*

---

## 总结

**关键结论**

- 过程中，团队自研了一个库，用于在约 750 个微服务中引入 OpenTelemetry
- 社区案例的可信度在于「同样的工具、不同的约束」：从 750 个微服务到 2 万个 pod，规模差异本身就是最有价值的参考
- 与 Grafana Loki、服务等级目标（SLO）与 Grafana k6相关的技术实操工作坊

**行文脉络**

- ObservabilityCON 2023：社区成功故事
- ObservabilityCON 2023 议程的更多亮点

*（本段由正文结构与核心要点自动整理。）*
