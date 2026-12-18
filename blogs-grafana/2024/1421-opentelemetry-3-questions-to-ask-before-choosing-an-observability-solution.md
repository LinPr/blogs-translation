# OpenTelemetry：选择可观测性方案前该问的三个问题

> 原文标题：OpenTelemetry: 3 questions to ask before choosing an observability solution
> 原文链接：https://grafana.com/blog/opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution/
> 发布日期：2024-02-17

---


## 核心要点

- 在决定把 OTel 数据托管在哪里时，重要的是记住：并非所有支持 OpenTelemetry 的方案都是平等的
- 要收获 OTel 的全部好处，你应当能够轻松地从某个商业方案迁移到开源替代方案
- 这两个项目合在一起将打破基础设施可观测性与应用可观测性之间的隔阂，为支撑可靠软件的所有组件提供统一视图
- 随着 OpenTelemetry 日益流行，越来越多组织正在实施或计划实施这个开源项目来监控自己的应用 —— 与此同时，也有越来越多厂商表示支持 OpenTelemetry
- 作为一个起点，可以看看 OpenTelemetry Vendors 页面，它不仅标明厂商对 OTel 项目的支持，还能让人一窥某些厂商带来的潜在「锁定」风险

## 导读

随着 OpenTelemetry 日益流行，越来越多组织正在实施或计划实施这个开源项目来监控自己的应用 —— 与此同时，也有越来越多厂商表示支持 OpenTelemetry。（全文分 2 个小节展开。）

---

事实上，随手在 Google 搜一下「OpenTelemetry support」，结果从传统 APM 厂商到像 Grafana Cloud 这样的较新云原生方案都有。在决定把 OTel 数据托管在哪里时，重要的是记住：**并非所有支持 OpenTelemetry 的方案都是平等的。**

基于这一点，我们来看看每个组织在[为 OpenTelemetry 挑选厂商](https://opentelemetry.io/docs/specs/otel/vendors/)之前都应该问的三个问题。

## 该问的 OpenTelemetry 问题

### 1. 厂商在 OpenTelemetry（以及更广义的开放标准）上的真实投入是什么？

衡量这种承诺的一种方式，是看该厂商[在 GitHub 上对 OpenTelemetry 项目](https://github.com/open-telemetry)做了多少贡献。不过，同样重要的是看他们在项目中扮演的其他角色。例如，问问该厂商对项目的方向性决策参与有多深：他们参与任何 roadmap 事项吗？他们参加[某个 special interest group](https://github.com/open-telemetry/community) 吗？他们有任何团队成员在 OpenTelemetry 治理委员会里吗？

同样值得考虑的，是这家公司对开源项目的整体承诺。

作为一个起点，可以看看 [OpenTelemetry Vendors 页面](https://opentelemetry.io/ecosystem/vendors/)，它不仅标明厂商对 OTel 项目的支持，还能让人一窥某些厂商带来的潜在「锁定」风险。要收获 OTel 的全部好处，你应当能够轻松地从某个商业方案迁移到开源替代方案。这意味着无需被迫使用定制的 distribution 或 SDK，并且各组件能与其他工具互操作。

在 Grafana Labs，我们以多层面的方式回馈 OTel 社区。是的，我们[为 OpenTelemetry 项目做贡献](https://opentelemetry.devstats.cncf.io/d/4/company-statistics-by-repository-group?orgId=1&var-period=w&var-metric=contributions&var-repogroup_name=All&var-companies=All&from=now-90d&to=now)，我们在行业会议上[做关于 OTel 的演讲](https://grafana.com/blog/2023/10/27/kubecon--cloudnativecon-north-america-2023-preview-it-sustainability-opentelemetry-kubernetes-cost-monitoring-and-more/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)，分享我们的[OpenTelemetry 最佳实践](https://grafana.com/blog/2023/12/18/opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)指南，并且有团队成员在 [CNCF](https://www.cncf.io/people/governing-board/) 与 [OpenTelemetry](https://github.com/open-telemetry/community/blob/main/community-members.md#governance-committee) 的治理委员会中。

但除了对 OTel 项目的直接贡献，我们持续优先关注 OTel [与 Prometheus 的互操作性](https://grafana.com/blog/2023/07/20/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)。我们相信，这两个项目合在一起[将打破](https://grafana.com/blog/2024/01/08/observability-trends-and-predictions-for-2024-ci/cd-observability-is-in.-spiking-costs-are-out./?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)基础设施可观测性与应用可观测性之间的隔阂，为支撑可靠软件的所有组件提供统一视图。当然，Grafana Labs 在更广义的 OSS 社区一直非常活跃 —— 不只是与我们自己的 [OSS 项目](https://grafana.com/oss/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)相关，也活跃于生态中的其他项目，例如 Cortex 与 Graphite。

### 2. 这个可观测性方案究竟是如何支持 OpenTelemetry 数据的？

OpenTelemetry 为数据定义了[插桩方法与语义约定](https://opentelemetry.io/docs/specs/otel/)，但并未定义如何存储和可视化这些数据。所以，一个产品能接收 OpenTelemetry 数据，并不意味着它提供了内置能力去*管理*这些数据并*从中获取价值*。

这一点很重要：一个可观测性工具可以被宣传成「支持 OpenTelemetry」，但在后端却把 OTel 指标或链路与专有 agent 发来的数据分开存储。这会对你的可观测性策略产生几点影响。

首先，这可能意味着专有 agent 可用的功能并非都能用于 OTel 数据。这有时并非一眼可见，而是藏在细则里。其次，如果某个 agent 或数据库在存储时改动了数据，之后你再导出这些数据，就可能需要大量处理才能与另一个厂商或平台共享。

在 Grafana Labs，每一个指标、日志与链路都是一等公民，你创建的每一个仪表盘、告警或工作流都可以基于 OpenTelemetry 来源的数据完成。我们支持原生接收 OpenTelemetry 协议（OTLP）数据，[Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 也支持通过 OTLP 接收指标、日志与链路。

### 3. 有哪些功能可以管理并优化成本？

OpenTelemetry 提供了一种把可观测性数据发送到后端的新方式，并能在插桩时给用户多得多的控制权。能够决定要哪些指标与链路数据、数据怎么发、发到哪里，这是团队过去可能未曾拥有的一种控制层级。例如，他们得决定是否接受自动插桩带来的全部指标，以及需要什么样的[采样率](https://opentelemetry.io/docs/concepts/sampling/)。

这种决策与控制权也伴随着责任：你要确保采集的是对你最重要的指标、日志与链路，而且要以优化过、成本高效的方式去做。

OpenTelemetry 插桩本身并没有提供很多内置手段来做这件事 —— 所以，你存储数据的后端与可视化工具应当提供这种透明度。

Grafana Cloud 内置了相应工具，可监控指标摄入量、对高基数告警，并通过 [Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text) 降低总支出。这些工具不仅带来成本节省，还让你的可观测性支出可预测，并让你清楚未来会在哪一档，便于做预算。

下图把三个问题转化成一个可执行的评估框架：

```
                       ┌─ 问题 1：投入有多真？ ─────────────────────┐
                       │  · GitHub 贡献量（不只是"支持"声明）        │
  候选厂商 ──────────▶ │  · 是否参与 SIG / roadmap / 治理委员会      │
                       │  · 能否轻松迁出：不自造 SDK/distribution    │
                       └──────────────────┬─────────────────────────┘
                                          ▼
                       ┌─ 问题 2：怎么支持 OTel 数据？ ─────────────┐
                       │  · OTel 数据是否与专有 agent 数据分开存？   │
                       │  · 功能是否对 OTel 数据打折（藏在细则里）    │
                       │  · 存储时是否改写数据 → 导出迁移代价         │
                       └──────────────────┬─────────────────────────┘
                                          ▼
                       ┌─ 问题 3：成本可控吗？ ─────────────────────┐
                       │  · 能看摄入量、能对高基数告警？             │
                       │  · 有降基数的内置手段（如 Adaptive Metrics） │
                       │  · 支出可否预测（预算需要）                 │
                       └──────────────────┬─────────────────────────┘
                                          ▼
                              三个都过 → 才谈「托管在哪」
```

三个问题其实对应三种不同的风险：**锁定风险**（能不能走）、**降级风险**（功能是否打折）、**成本风险**（账单会不会失控）。它们都不是压测能测出来的，只能靠读文档和看代码来确认。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）只规定「数据长什么样、怎么传」，不规定「后端怎么存、怎么查」。这正是问题 2 的根源：任何厂商都能说自己「支持 OTLP」，但落地方式可能差别极大 —— 有的直接以原生格式存进自己的时序库并保留全部属性（attributes），有的则把 OTel 数据转换成自家模型，丢掉部分 label 或与专有 agent 数据隔离。后者在长期使用中会逐渐显现问题：查询语义不一致、某些功能对 OTel 数据不可用、迁移时要做大量字段映射。所以「支持」二字必须追问到存储层。

## 更多 Grafana 与 OpenTelemetry 资源

想进一步了解 Grafana Labs 与 OTel？一定要看看我们[近期的博客文章](https://grafana.com/tags/opentelemetry/?pg=opentelemetry-3-questions-to-ask-before-choosing-an-observability-solution&plcmt=in-text)，以及我们的[Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)。如果你已准备好上手，最快最简单的方式是使用 [OpenTelemetry Integration for Grafana Cloud](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-opentelemetry/?pg=blog&plcmt=body-txt)。

---

## 总结

**关键结论**

- 在决定把 OTel 数据托管在哪里时，重要的是记住：并非所有支持 OpenTelemetry 的方案都是平等的
- 要收获 OTel 的全部好处，你应当能够轻松地从某个商业方案迁移到开源替代方案
- 这两个项目合在一起将打破基础设施可观测性与应用可观测性之间的隔阂，为支撑可靠软件的所有组件提供统一视图

**行文脉络**

- 该问的 OpenTelemetry 问题
- 更多 Grafana 与 OpenTelemetry 资源

*（本段由正文结构与核心要点自动整理。）*
