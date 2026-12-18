# Grafana Cloud 的 2023：年度回顾

> 原文标题：Grafana Cloud 2023: Year in review
> 原文链接：https://grafana.com/blog/grafana-cloud-2023-year-in-review/
> 发布日期：2023-12-27

---


## 核心要点

- 例如身份安全厂商 SailPoint 通过内部努力加上采用 Adaptive Metrics，把指标量削减了 33%
- 根据 Grafana Labs 2023 可观测性调查，只有 28% 的组织在使用 SLI 或 SLO，另有 21% 表示已在规划中
- 但 2023 年对 Grafana Cloud 来说同样是标志性的一年：比以往更多的组织转向这套全托管技术栈，更轻松、更快速地落地自己的可观测性策略
- 」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 ObservabilityCON 2023上说
- 」Wilkie 在 ObservabilityCON 2023 上说，「这是我非常自豪的东西，在我看来，这也是你唯一应该考虑的告警方式

## 导读

开源是 Grafana Labs 一切工作的[基础](https://grafana.com/oss/?pg=blog&plcmt=body-txt)，而[这一点在今年展现得淋漓尽致](https://grafana.com/blog/2023/12/21/open-source-at-grafana-labs-in-2023-year-in-review/?pg=blog&plcmt=body-txt) —— 我们庆祝了 Grafana 十周年，并持续改进与扩展我们的 OSS 项目阵容。但 2023 年对 Grafana Cloud 来说同样是标志性的一年：比以往更多的组织转向这套全托管技术栈，更轻松、更快速地落地自己的可观测性策略。（全文分 4 个小节展开。）

---

「Grafana Cloud 正迅速成为消费整个 Grafana Stack 的首选方式、也是最有价值的方式，让企业能够实现我们作为一家公司创造的所有创新。」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)上说。

的确，2023 年是 Grafana Cloud 首次成为公司主要收入来源的一年 —— 这一里程碑是多年投入的结果，目的是让用户更快、更省力地从 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）中获得价值。正如 Grafana Labs CTO Tom Wilkie 在同一场大会上所说，这项投入恰逢可观测性市场格局发生转变。

「受众正在发生变化，越来越少的是那些愿意花几天、几周、几个月去学习如何把这些工具用到极致的早期采用者和创新者。」Wilkie 说，「现在的受众更主流。他们有本职工作，真的没有时间或专业知识去学习怎么写 PromQL、怎么构建最好的 Grafana dashboard。他们要的是开箱即用的东西。」

本文将回顾我们今年为了让用户用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 更快、更轻松地观测系统所做的一些最大改进 —— 无论你是刚起步，还是已经精通可观测性的方方面面。

## 基础设施可观测性：更多预置方案，更多省钱方式

SRE 与 DevOps 从业者需要理解自己软件基础设施的行为 —— 考虑到当今工作负载的分布式特性，这件事越来越复杂。虽然传统上可观测性被归结为日志、指标、trace 三大核心支柱，但我们相信还有第四块能把这些串起来，带来对系统健康与性能更整体的视角：持续剖析。

持续剖析提供了深入到代码层面的资源使用与延迟洞察，这也是我们非常高兴在 8 月把 [Grafana Cloud Profiles](https://grafana.com/blog/2023/08/09/grafana-cloud-profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt) 推向正式可用的原因 —— 它由开源项目 [Grafana Pyroscope](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt) 驱动。

我们也继续投入我们的「大帐篷」（big tent）策略：不要求用户把数据发送到我们的平台才能分析或理解它。相反，我们聚焦于与更广泛生态的互操作性。

「这确实创造出了一个丰富的生态，而我们有幸能够借助 Grafana 站到它的中心。」Dutt 说，「更重要的是，它让你在可观测性策略上有选择权。你的团队和公司很可能在用不同的工具、不同的厂商，我们真心想支持这一点，让你规划自己的可观测性之旅，而不被锁定在某个特定提供商或特定后端上。」

过去一年里，我们扩展了 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案的能力，包括帮助[管理成本、监控资源使用](https://grafana.com/blog/2023/11/02/new-in-kubernetes-monitoring-cost-management-resource-usage-monitoring-and-more/?pg=blog&plcmt=body-txt)的新特性。我们还新增了一大批新建或改进的集成，为流行第三方数据源提供预置 Grafana dashboard，例如 [AWS](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)、[Linux](https://grafana.com/blog/2023/05/16/monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update/?pg=blog&plcmt=body-txt)、[Oracle](https://grafana.com/blog/2023/05/10/how-to-monitor-oracle-database-with-grafana-cloud/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/blog/2023/05/24/how-to-monitor-snowflake-with-grafana-cloud/?pg=blog&plcmt=body-txt)与 [Windows](https://grafana.com/blog/2023/12/05/monitoring-microsoft-windows-with-grafana-cloud-new-updates/?pg=blog&plcmt=body-txt)。

考虑到过去一年各种规模的公司都在勒紧裤腰带，我们新增了一个专门的 hub 来帮你管理可观测性成本。其中包括 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=webinar-prometheus-cost-optimization-with-grafana-cloud-adaptive-metrics&plcmt=body-txt) —— Grafana Cloud 中的一项基数优化功能，通过定制化聚合来消除未使用和部分使用的时间序列。

我们已经看到企业从这些新特性中受益。例如身份安全厂商 SailPoint 通过内部努力加上采用 Adaptive Metrics，[把指标量削减了 33%](https://grafana.com/success/sailpoint/?pg=blog&plcmt=body-txt)。

「Adaptive Metrics 确实帮我们从现在起高效增长，而不是让指标和成本失控。」SailPoint 可观测性团队负责人 Omar Lopez 说，「它让我们对自己的指标有了更多控制。」

想进一步了解如何使用 Adaptive Metrics，今天就看看「[Grafana Cloud Adaptive Metrics: Reduce Prometheus high cardinality metrics](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-grafana-metrics/?pg=blog&plcmt=body-txt)」这场网络研讨会。

此外，我们还让[安全地查询](https://grafana.com/blog/2023/10/05/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/?pg=blog&plcmt=body-txt)你在网络内连接的数据变得更简单，也让你可以把[来自 AWS 的遥测数据](https://grafana.com/blog/2023/10/05/how-to-securely-send-your-telemetry-to-grafana-cloud-using-aws-privatelink/?pg=blog&plcmt=body-txt)安全地发送到 Grafana Cloud stack；我们还[扩展了免费套餐](https://grafana.com/blog/2023/08/01/grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier/?pg=blog&plcmt=body-txt)，让每个人都能访问我们完整的企业插件目录。

## 原生负载测试来到 Grafana Cloud

对 Grafana k6 来说这是重要的一年 —— 它是我们[于 2021 年收购](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=blog&plcmt=body-txt)的、以开发者为中心的开源负载测试工具。那次公告两年后，我们推出了 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) —— 一个全托管、可扩展的跨职能负载与性能测试方案。

测试曾经是专家的专属领域，但 Grafana Cloud k6 让开发者、运维与 QA 团队都能预防系统故障、持续交付快速可靠的应用程序。随着越来越多组织试图把测试编织进软件开发生命周期的每一步，这一点越来越重要。而在 Grafana Cloud 中原生提供这一能力，意味着用户能用上他们已经熟悉的那套观感与操作方式。

2023 年我们还继续把 k6 与 Grafana LGTM Stack 的其余部分更深度地集成。例如我们推出了 [Grafana Cloud k6 中的分布式追踪](https://www.youtube.com/watch?v=62ci4xi39Rw)，把 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt) 连到 Grafana Cloud k6，帮你更快调试失败的性能测试，并主动提升应用可靠性。

## Grafana IRM：更好的 SLO 与 on-call 管理

今年 11 月，我们宣布 [Grafana SLO 正式可用](https://grafana.com/blog/2023/11/15/set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo/?pg=blog&plcmt=body-txt) —— 这是 Grafana Cloud 中的一个方案，让创建、管理与扩展 service level objective、SLO dashboard 与错误预算告警变得容易。SLO 这件事还处在早期。根据 Grafana Labs [2023 可观测性调查](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt)，只有 28% 的组织在使用 SLI 或 SLO，另有 21% 表示已在规划中。尽管如此，我们仍把 SLO 视为任何成熟可观测性策略的关键组成部分。

「Grafana SLO 让你能轻松配置、上报并真正捍卫这些基于错误预算的复杂 SLO。」Wilkie 在 ObservabilityCON 2023 上说，「这是我非常自豪的东西，在我看来，这也是你唯一应该考虑的告警方式。」

Grafana SLO 是 Grafana Incident & Response Management（Grafana IRM）的一部分。我们持续扩展并[更紧密地集成](https://grafana.com/blog/2023/12/13/easily-page-participants-to-accelerate-incident-response-in-grafana-irm/?pg=blog&plcmt=body-txt) Grafana IRM 套件的各个部分，以帮助加速调试、让事件响应更友好。例如在 Grafana OnCall 中，我们加入了[原生移动应用、基于 Web 的排班编辑](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)、邮件通知、[RBAC、PagerDuty 迁移工具](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=blog&plcmt=body-txt)等等。

想进一步了解如何充分利用这个套件，今天就看看我们的「[Proactive incident management with Grafana IRM & SLO](https://grafana.com/go/webinar/getting-started-with-grafana-incident-response-and-management-irm-and-slo/?pg=blog&plcmt=body-txt)」网络研讨会。

## 应用可观测性

最后但同样重要：我们在整合 Grafana Cloud 的可观测性方面迈出了几大步，继续构建端到端方案，让你有一个地方可以合并基础设施洞察与应用洞察。

夏天，我们宣布 [Frontend Observability 正式可用](https://grafana.com/blog/2023/07/19/real-user-monitoring-in-grafana-cloud-get-frontend-error-tracking-faster-root-cause-analysis-and-more/?pg=blog&plcmt=body-txt) —— 这是我们面向真实用户监控（RUM）的托管服务，帮你监控前端健康度、调查并解决问题，并在 Grafana 中查询与可视化前端遥测数据。

三个月后，我们宣布 [Application Observability 正式可用](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=blog&plcmt=body-txt)。我们在让应用监控更简单、更快速这件事上获得了大量关注，而 Application Observability 提供了一套精心编排的体验，用于最小化平均解决时间（MTTR）并提升应用的可靠性。

Application Observability 构建在 Grafana LGTM Stack 之上，包含预配置的 dashboard 与工作流，让落地应用监控更容易、更快速。你也可以用它来设置告警与 SLO、检测异常，并定位根因。

想进一步了解这两项新方案，请报名「[Intro to Application and Frontend Observability with Grafana Cloud](https://grafana.com/go/webinar/intro-to-application-and-frontend-observability-with-grafana-cloud/?pg=blog&plcmt=body-txt)」网络研讨会。

下图把这一年 Grafana Cloud 的动作按能力层归位：

```
  ┌─ 应用层 ──────────────────────────────────────────────────┐
  │  Frontend Observability（7 月 GA）RUM / 前端错误追踪        │
  │  Application Observability（11 月 GA）MTTR / 告警与 SLO     │
  │        └─ 构建在 LGTM Stack 之上，预配置 dashboard 与工作流  │
  └───────────────────────────────────────────────────────────┘

  ┌─ 事件响应层：Grafana IRM ────────────────────────────────┐
  │  Grafana SLO（11 月 GA）：SLO dashboard + 错误预算告警      │
  │  Grafana OnCall：移动端 App / Web 排班 / 邮件 / RBAC        │
  │                   PagerDuty 迁移工具                       │
  │  Grafana Incident：参与者呼叫（12 月）                      │
  └───────────────────────────────────────────────────────────┘

  ┌─ 基础设施层 ─────────────────────────────────────────────┐
  │  Kubernetes Monitoring（成本与资源用量视图）                │
  │  集成：AWS / Linux / Oracle / Snowflake / Windows          │
  │  Grafana Cloud Profiles（8 月 GA，由 Pyroscope 驱动）       │
  └───────────────────────────────────────────────────────────┘

  ┌─ 成本与接入层 ───────────────────────────────────────────┐
  │  成本管理 hub：Adaptive Metrics（GA）                       │
  │  Private Data Source Connect（GA）/ AWS PrivateLink        │
  │  免费套餐扩展：全部企业插件                                  │
  └───────────────────────────────────────────────────────────┘

  ┌─ 测试 ───────────────────────────────────────────────────┐
  │  Grafana Cloud k6：全托管负载测试 + 分布式追踪集成           │
  └───────────────────────────────────────────────────────────┘
```

一条清晰的主线是：所有新能力都在往「减少你需要自己动手的配置」这个方向走，而 Adaptive Metrics、Private Data Source Connect 这些看起来偏基础设施的功能，实际作用是把数据接入与账单这两个最容易卡住落地的环节打通。

> 💡 **译注**：**Big tent**（大帐篷）是 Grafana Labs 反复强调的策略用语，指平台不要求用户把所有数据都搬进来，而是尽量兼容现有的 Prometheus、OpenTelemetry、各云厂商数据源，让用户「用什么都能接进来」。与之对应的落地机制包括 Private Data Source Connect（安全穿透查询私有网络数据）和各类 vendor-neutral 集成 —— 这也是文中 Dutt 所说「不被锁定在特定后端」的具体含义。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace 与 dashboard 最省事的方式。我们最近为慷慨的永久免费套餐加入了新特性，包括为三个用户提供全部企业插件访问权限。而且各种用例都有对应方案。* *[今天就注册免费账户！](https://grafana.com/auth/sign-up/create-user?pg=blog-application-observability-ga&plcmt=in-txt)*

---

## 总结

**关键结论**

- 例如身份安全厂商 SailPoint 通过内部努力加上采用 Adaptive Metrics，把指标量削减了 33%
- 根据 Grafana Labs 2023 可观测性调查，只有 28% 的组织在使用 SLI 或 SLO，另有 21% 表示已在规划中
- 但 2023 年对 Grafana Cloud 来说同样是标志性的一年：比以往更多的组织转向这套全托管技术栈，更轻松、更快速地落地自己的可观测性策略

**行文脉络**

- 基础设施可观测性：更多预置方案，更多省钱方式
- 原生负载测试来到 Grafana Cloud
- Grafana IRM：更好的 SLO 与 on-call 管理
- 应用可观测性

*（本段由正文结构与核心要点自动整理。）*
