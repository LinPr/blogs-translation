# 扩展并现代化你的可观测性策略的最佳实践

> 原文标题：Best practices to scale and modernize your observability strategy
> 原文链接：https://grafana.com/blog/best-practices-to-scale-and-modernize-your-observability-strategy/
> 发布日期：2023-11-18

---


## 核心要点

- 在这个过程中，团队自研了一个内部库，把 OpenTelemetry 接入其约 750 个微服务
- ObservabilityCON 2023 本周在伦敦举行，展示了开源可观测性领域所有最新最热的趋势
- 所以，无论你想深入了解 AI 与机器学习在可观测性中新兴的角色，还是想找到更深入洞察终端用户体验的方法，都别忘了点播观看以下 ObservabilityCON 2023 议程
- %3Aquality(90)%2F&w=3840&q=75)
- 想查看 ObservabilityCON 2023 点播议程的完整清单，请访问活动网站

## 导读

ObservabilityCON 2023 本周在伦敦举行，展示了开源可观测性领域所有最新最热的趋势。（全文分 1 个小节展开。）

---

在[开幕主题演讲](https://grafana.com/about/events/observabilitycon/2023/opening-keynote-event/?pg=blog&plcmt=body-txt)之后，活动呈现了一系列分组议程 —— 由 Grafana Labs 专家与 Grafana OSS 社区成员共同主讲 —— 探讨可观测性最佳实践与经验教训。其中许多议程聚焦于一个特定主题：如何用开放、可组合的 LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）栈来扩展并现代化可观测性策略。

现在，这些专家主讲的议程都可点播观看。所以，无论你想深入了解 AI 与机器学习在可观测性中新兴的角色，还是想找到更深入洞察终端用户体验的方法，都别忘了点播观看以下 ObservabilityCON 2023 议程。

## 推进你的可观测性策略

### [用 Mimir、Loki、Tempo 与 Pyroscope 构建可扩展的 OSS 可观测性](https://grafana.com/about/events/observabilitycon/2023/scale-and-improve-performance-of-oss-telemetry-backends/?pg=blog&plcmt=body-txt)

在这个议程中，Grafana Labs 软件工程团队成员 —— 包括 Ryan Perry、Mario Rodriguez、Ed Welch 与 Vlad Diachenko —— 分享了构成 Grafana LGTM Stack 的开源遥测后端在可扩展性与性能方面的最新消息。收听以进一步了解我们最新的 OSS 数据库 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt)（用于持续 profiling），它能给出细到代码层面的资源使用与延迟洞察。最后，了解如何把 profile 与指标、日志、trace 关联起来，获得对系统健康与性能更完整的视图。

%3Aquality(90)%2F&w=3840&q=75)

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/scale-and-improve-performance-of-oss-telemetry-backends/?pg=blog&plcmt=body-txt)。

### [圆桌讨论：我们在构建超大规模可观测性中学到了什么](https://grafana.com/about/events/observabilitycon/2023/building-massive-scale-observability-panel/?pg=blog&plcmt=body-txt)

在这场深入的圆桌讨论中，来自 Sky、Just Eat [Takeaway.com](http://Takeaway.com) 与 BlackRock 的可观测性负责人分享了各自组织的可观测性历程、在企业范围内扩展可观测性的观点，以及对当下开源可观测性领域趋势的看法。

%3Aquality(90)%2F&w=3840&q=75)

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/building-massive-scale-observability-panel/?pg=blog&plcmt=body-txt)。

### [Pipedrive 如何把整个可观测性栈切到 OpenTelemetry 与 LGTM](https://grafana.com/about/events/observabilitycon/2023/how-pipedrive-migrated-observability-to-opentelemetry-and-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)

云 CRM 公司 Pipedrive 一直在不遗余力地现代化其可观测性栈：先采用 Grafana 做可视化、Grafana Mimir 承载 Prometheus 指标；最近又把分布式追踪从第三方 SaaS 供应商迁到 OpenTelemetry 与 Grafana Tempo，把日志栈从 Graylog 迁到 Grafana Loki。在这个过程中，团队自研了一个内部库，把 OpenTelemetry 接入其约 750 个微服务。在这个议程中，可观测性平台团队负责人 Karl-Martin Karlson 分享了 Pipedrive 在横跨 8 个数据中心、5 个物理站点、超过 2 万个 Kubernetes pod 的基础设施中迁移到 LGTM Stack 的历程。

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/how-pipedrive-migrated-observability-to-opentelemetry-and-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)。

### [LGTM Stack 如何改变了 Wise Payments 的可观测性文化](https://grafana.com/about/events/observabilitycon/2023/how-wise-payments-used-grafana-lgtm-stack-to-reduce-observability-complexity/?pg=blog&plcmt=body-txt)

Wise Payments —— 欧洲跨境汇款领域的领导者 —— 的可观测性团队长期为公司开发者提供各式工具。但随着成本与复杂度上升，可观测性工程负责人 Ibukun Itimi 与可靠性小组负责人 Andrew Brown 看到了机会：不只更换所用工具，也改变可观测性文化。在这个议程中，Ibukun 与 Andrew 强调了 Grafana LGTM Stack 如何赋能他们的团队变得更贴近产品，并从「外部工具的协调者」转变为「内部可观测性专业能力的提供者」。

%3Aquality(90)%2F&w=3840&q=75)

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/how-wise-payments-used-grafana-lgtm-stack-to-reduce-observability-complexity/?pg=blog&plcmt=body-txt)。

### [AI/ML + 开源可观测性](https://grafana.com/about/events/observabilitycon/2023/integration-ai-and-ml-in-oss-observability/?pg=blog&plcmt=body-txt)

Grafana Labs 对 AI/ML 能在「人」与「我们每天处理的超人规模可观测性数据」之间架起桥梁而感到兴奋。在这个由 Grafana Labs 高级软件工程师 Yasir Ekinci 与 Ben Sully 主讲的议程中，你将了解我们[已经发布的利用 AI/ML 的特性](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=best-practices-to-scale-and-modernize-your-observability-strategy&plcmt=in-text)、下一步计划，以及未来可能的样子。讲者还讨论了我们的「大帐篷」开源路线 —— 让社区能用 AI/ML 为你构建到 Grafana 中的各类数据源、可视化与流程提速。

%3Aquality(90)%2F&w=3840&q=75)

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/integration-ai-and-ml-in-oss-observability/?pg=blog&plcmt=body-txt)。

### [Maersk 如何用 LGTM Stack 航行在可观测性的海洋上](https://grafana.com/about/events/observabilitycon/2023/how-maersk-consolidated-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)

Maersk 是全球航运与物流领域的领导者，正在开辟通往更强可观测性的道路。为精简运维并赋能开发者掌舵可观测性，Maersk 走上把工具整合到统一平台的旅程。在这个议程中，工程总监 Roshith Radhakrishnan 与可观测性平台高级工程经理 Henry Kuehl 揭示了 Maersk 如何用 LGTM Stack、辅以 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) 做真实用户监控（RUM），彻底改造其可观测性。

%3Aquality(90)%2F&w=3840&q=75)

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/how-maersk-consolidated-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)。

### [以用户为中心的可观测性：负载测试、真实用户监控与合成监控](https://grafana.com/about/events/observabilitycon/2023/user-centered-observability/?pg=blog&plcmt=body-txt)

理解终端用户对你应用与服务的体验至关重要，有许多工具可以帮忙。但也有许多不同用例：是在开发中还是生产中？是模拟用户行为还是监控真实用户行为？你该用什么、什么时候用？在这个议程中，Grafana Labs 高级产品经理 Mark Meier 与高级软件工程师 Elliot Kirk 探讨了何时以及如何运用负载测试、合成监控与真实用户监控，来获得对关键应用终端用户体验的洞察。

点播观看该议程，请[点击这里](https://grafana.com/about/events/observabilitycon/2023/user-centered-observability/?pg=blog&plcmt=body-txt)。

想查看 ObservabilityCON 2023 点播议程的完整清单，请访问[活动网站](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)。如果你还没看，别忘了看[ObservabilityCON 2023 主题演讲](https://grafana.com/about/events/observabilitycon/2023/opening-keynote-event/?pg=blog&plcmt=body-txt)，进一步了解本次活动的[全部 Grafana Labs 重大公告](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=blog&plcmt=body-txt) —— 包括 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 正式可用、[Grafana Beyla 1.0](https://github.com/grafana/beyla) 发布，以及我们[对 Asserts.ai 的收购](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=best-practices-to-scale-and-modernize-your-observability-strategy&plcmt=in-text)。

下图示意这些议程在 LGTM 栈上覆盖的层次：

```
  ┌──────────────────────────────────────────────────────────┐
  │  用户体验层                                               │
  │  Faro（RUM）· Synthetic Monitoring · k6（负载测试）        │
  │  ← Maersk / 以用户为中心的可观测性                          │
  ├──────────────────────────────────────────────────────────┤
  │  应用层                                                   │
  │  OpenTelemetry（trace/metrics/logs）                      │
  │  ← Pipedrive（750 微服务自研库）                           │
  ├──────────────────────────────────────────────────────────┤
  │  后端层（LGTM + Pyroscope）                                │
  │  Mimir · Loki · Tempo · Pyroscope                        │
  │  ← 可扩展 OSS 后端 / 超大规模圆桌                          │
  ├──────────────────────────────────────────────────────────┤
  │  组织与文化层                                              │
  │  工具整合 → 平台化 → 开发者自助                             │
  │  ← Wise Payments 的文化转变                                │
  └──────────────────────────────────────────────────────────┘
```

同一个 LGTM 栈，在五场议程里被分别从性能、组织与体验三个角度切开来看。

> 💡 **译注**：Pyroscope 在文中被列为 LGTM 之外的新增成员，这解释了后续「LGTM + Pyroscope」的表述习惯。Pyroscope 采集的是持续 profiling 数据（CPU、内存分配、goroutine 等火焰图），它回答的是「哪一行代码在消耗资源」，而指标只能回答「哪个服务慢」，两者粒度差一个量级，因此常被并称为第四类信号（Profiles）。

*想了解更多与 Grafana Labs 互动的方式？访问我们的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)，查看即将举行的线下与线上活动。*

---

## 总结

**关键结论**

- 在这个过程中，团队自研了一个内部库，把 OpenTelemetry 接入其约 750 个微服务
- ObservabilityCON 2023 本周在伦敦举行，展示了开源可观测性领域所有最新最热的趋势
- 所以，无论你想深入了解 AI 与机器学习在可观测性中新兴的角色，还是想找到更深入洞察终端用户体验的方法，都别忘了点播观看以下 ObservabilityCON 2023 议程

**行文脉络**

- 推进你的可观测性策略

*（本段由正文结构与核心要点自动整理。）*
