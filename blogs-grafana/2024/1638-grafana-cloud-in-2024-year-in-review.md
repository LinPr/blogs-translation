# Grafana Cloud 2024 年度回顾

> 原文标题：Grafana Cloud in 2024: Year in review
> 原文链接：https://grafana.com/blog/grafana-cloud-in-2024-year-in-review/
> 发布日期：2024-12-11

---


## 核心要点

- 自那时起，Adaptive Metrics 已为 1,200 多个组织平均降低了 35% 的指标成本——这个数字本身就说明了该功能对组织财务底线的实际影响
- 今天，我们提供超过 30 个企业版数据源，帮你用现有的 Grafana Cloud dashboard 查询并可视化外部系统的数据
- 举例来说，假设你想创建一个 SLO 来确保 99.5% 的 HTTP 请求在 500ms 内成功返回，你怎么知道 99.5% 对你的服务来说是个现实的目标？
- 2023 年，我们推出了 Adaptive Metrics，这个 Grafana Cloud 功能让团队可以把未使用和部分使用的指标聚合为基数更低的版本，从而降低可观测性成本
- 例如我们引入了 Cost Overview 标签页，你可以在这里快速看到 90 天窗口内的总算力成本、每 Pod 平均成本和平均 Pod 数量

## 导读

整个 2024 年，我们对 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 做了大量更新——它是我们完全托管、云上运行的可观测性平台，由 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 管日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标）Stack 驱动。回头看，这些更新大多围绕同样三个目标：让 Grafana Cloud 更高效、更智能、更易用——包括对刚刚踏上可观测性之旅的人也是如此。（全文分 7 个小节展开。）

---

「Grafana Cloud 和 LGTM Stack 确实很吸引早期采用者——那些想亲手折腾、学习查询语言、自己搭 dashboard 的人，」Grafana Labs CTO Tom Wilkie 在 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/keynote/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 上说。「我们随着可观测性的兴起而成长，也伴随着这些实践者学习如何构建东西、如何从这些工具中获取价值。但过去几年我们发现，我们正在吸引更广泛、更主流的受众。」

本文回顾今年我们对 Grafana Cloud 做的一些重大更新，以及它们如何推进——或启动——你团队的可观测性战略。

## 把自适应遥测扩展到日志——以及更远

2023 年，[我们推出了 Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，这个 Grafana Cloud 功能让团队可以把未使用和部分使用的指标聚合为基数更低的版本，从而降低可观测性成本。

自那时起，[Adaptive Metrics 已为](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 1,200 多个组织平均降低了 35% 的指标成本——这个数字本身就说明了该功能对组织财务底线的实际影响。

今年借着这股势头，我们[推出了 Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)。Adaptive Logs 现已在所有 Grafana Cloud 套餐中正式可用，它会识别常见的日志摄入模式，并根据这些模式被查询的频繁程度生成一套定制化的采样建议。结果如何？你可以削减不必要的日志量，降低可观测性成本。

通过[收购 TailCtrl](https://grafana.com/blog/2024/09/24/grafana-labs-acquires-tailctrl/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)——一家专注自适应 trace 采样的早期公司——我们也开始加速 Adaptive Traces 的研发。此举体现了我们持续把自适应遥测这一概念扩展到整个 LGTM Stack 的努力，让你能更轻松、更经济地大规模分析可观测性数据。

## 用 Explore 应用套件简化数据分析

> **更新：** 自 2025 年 2 月 20 日起，Explore 应用（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 Drilldown 应用（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

九月，我们宣布 [Explore Traces](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 与 [Explore Profiles](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 进入公开预览，它们与[已正式可用的] [Explore Metrics](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 和 [Explore Logs](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/logs/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 一起，组成了面向 Grafana 和 Grafana Cloud 的完整 Explore 应用套件。

这些应用通过直观的点击式 UI 简化数据探索与分析，让你无需懂 PromQL、LogQL、TraceQL 这类查询语言，也能下钻并可视化数据。[Explore 应用共同确保了每个人](https://grafana.com/blog/2024/10/22/from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)——从新手到专家——都能从遥测数据中获得价值，发挥可观测性的全部潜力。

随着覆盖可观测性四大支柱的 Explore 应用全部发布，用户现在可以在 Grafana Cloud 中[从三种方式中选择](https://grafana.com/blog/2024/10/22/from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，从存放于 Prometheus（或 Mimir）、Loki、Tempo、Pyroscope 的遥测中获取洞见：

1. **写代码**：使用 PromQL、LogQL、TraceQL 这类查询语言。
2. **低代码**：使用 [builder 模式](https://grafana.com/docs/grafana/latest/datasources/prometheus/query-editor/?pg=blog&plcmt=body-txt#builder-mode)，获得更接近可视化编程的体验。
3. **零代码**：使用 Explore 应用套件，直接进入已预填好图表的界面。

下图示意这三种方式与四大支柱的关系：

```
                 ┌──────────────────────────────────────┐
                 │         Grafana Cloud 用户           │
                 └──────────────┬───────────────────────┘
            ┌───────────────────┼───────────────────┐
            ▼                   ▼                   ▼
      ┌──────────┐        ┌──────────┐        ┌──────────┐
      │ 写代码   │        │ 低代码   │        │ 零代码   │
      │ PromQL   │        │ builder  │        │ Explore  │
      │ LogQL    │        │ 模式     │        │ 应用套件 │
      │ TraceQL  │        │          │        │ 点选即可 │
      └────┬─────┘        └────┬─────┘        └────┬─────┘
           └───────────────────┼───────────────────┘
                               ▼
   ┌───────────┬───────────┬───────────┬───────────┐
   │ Mimir     │ Loki      │ Tempo     │ Pyroscope │
   │ metrics   │ logs      │ traces    │ profiles  │
   └───────────┴───────────┴───────────┴───────────┘
```

## Synthetic Monitoring 与 Application Observability 的增强

### Synthetic Monitoring

2024 年，我们推出了[全新改版的 Grafana Cloud Synthetic Monitoring](https://grafana.com/blog/2024/05/01/grafana-cloud-synthetic-monitoring-all-the-latest-features/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，帮你模拟哪怕最复杂的事务，确保尽可能好的终端用户体验。

由 Grafana k6 驱动，Synthetic Monitoring 现在包含两种新 check 类型——multiHTTP 与 k6 脚本化 check——以支持更复杂的测试场景。我们还引入了 [k6 browser check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/get-started/create-a-k6-browser-check/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)（现为公开预览），让你可以采集前端 [Web Vitals 指标](https://developers.google.com/search/docs/appearance/core-web-vitals)、捕获自定义性能指标，并执行点击按钮、填写表单这类用户操作。

### Application Observability

我们也在持续演进 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)——这是我们为提升现代应用可靠性而设计的、有明确主张的开箱即用方案。Application Observability 原生支持 OpenTelemetry 和 Prometheus，帮助开发者和 SRE 无缝统一应用与基础设施洞见，加快根因分析。

今年我们为 Application Observability 做的一些关键新增包括：

- [时间范围对比](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/service/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text#time-frame-comparison)，用于分析服务随时间的性能变化
- [自动基线](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/automatic-baseline/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，把服务与操作的 RED 指标与历史上下阈值做对比
- [filter-by 功能](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/group-filter/?pg=application-observability&plcmt=hero-btn-2#filter-by)，按属性值管理哪些数据可见
- [上下文内导航（in-context navigation）](https://grafana.com/blog/2024/06/13/improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text#faster-root-cause-analysis-with-in-context-navigation)，加快根因分析

你可以查阅我们的 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 与 [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 技术文档了解更多。

## 用 Fleet Management 大规模管控 collector

管理可观测性工作负载很容易让哪怕最有经验的运维也焦头烂额——尤其当他要负责跟踪跨不同环境的成百上千个 collector 时。因此上个月，[我们发布了 Grafana Cloud 中的 Fleet Management](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，这是一种强大且不受规模限制的高效监控与管理可观测性 collector 的新方式。

处于公开预览的 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/intro-fleet-mgmt/?pg=blog&plcmt=body-txt) 帮你高效管理数百或数千个 collector。它可以远程下发配置、监控所有部署的 collector 健康状况，并通过按需启用或停用 pipeline 来直接控制成本。

目前 Fleet Management 支持 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)——我们开源的 OpenTelemetry Collector 发行版，与 OTLP 协议完全兼容，并原生支持 OTel 与 Prometheus pipeline。作为 [Open Agent Management Protocol（OpAMP）](https://opentelemetry.io/docs/specs/opamp/)项目的主要贡献者，我们希望未来把支持扩展到传统 OTel Collector。

你可以在我们的[技术文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)中了解更多 Fleet Management 的内容。

## AI/ML 进展

整个 2024 年，AI/ML 持续重塑可观测性领域——Grafana Cloud 也不例外。如果你错过了，下面是今年我们在 AI/ML 方面的一些重要发布。

### 语境化的根因分析工作流

在 ObservabilityCON 2024 上，我们[推出了一套统一工作流](https://grafana.com/blog/2024/09/24/contextual-root-cause-analysis-grafana-cloud/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，把 [Asserts](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 与 Grafana Cloud 各方案连接起来，帮助自动关联基础设施层与应用层的异常，提供更连贯的排障体验。这些工作流覆盖广泛的监控需求，包括应用性能、Kubernetes 工作负载监控、基础设施监控、真实用户监控，以及简化的 SLO 管理。这些 AI 驱动的推断让初级工程师也能更有效地理解和诊断复杂系统中的问题。

### 面向生成式 AI 应用的可观测性

生成式 AI 已成为合成新内容的强大力量，但监控这些复杂的 AI 系统并不容易。正因如此，我们[推出了 AI Observability 方案](https://grafana.com/blog/2024/10/21/monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)——这是一个 Grafana Cloud 集成，旨在为生成式 AI 用例提供洞见。

[AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 借助 [OpenLIT](https://openlit.io/)——一个专为监控、诊断和优化生成式 AI 系统而设计的开源 SDK。这意味着你现在可以在统一的 Grafana 界面里观察 AI 模型的每个细节，从性能瓶颈到异常检测。关键特性包括性能监控、成本优化、端到端 trace，以及 prompt 与 response 跟踪。

### 用 Sift 实现更灵活强大的诊断

[Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt) 是 Grafana Cloud 中由机器学习驱动的诊断功能，它把事件调查中例行的那部分自动化了。自去年[把 Sift 推向公开预览](https://grafana.com/blog/2023/09/14/announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)以来，我们一直在[努力扩展它的能力](https://grafana.com/blog/2024/02/21/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，包括：

- 新的首页与 **Configuration** 标签页，让你自定义 Sift 的运行方式
- 一项 HTTP Error Series 检查，帮助发现调查范围内集群与 namespace 中 HTTP 错误的增长
- 一条调查时间线，帮助关联事件。

## 基础设施可观测性改进

### Kubernetes Monitoring

2024 年我们对 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)做了一系列改进，包括帮助监控成本的新可视化，以及简化排障的新工具。

例如我们引入了 [Cost Overview](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text#cost-overview) 标签页，你可以在这里快速看到 90 天窗口内的总算力成本、每 Pod 平均成本和平均 Pod 数量。

为了在 Kubernetes Monitoring 中更快更省力地排障，现在还支持：

- 查找已删除的对象，例如集群、节点、Pod、容器、工作负载和 namespace。
- 在图表上框选特定区域以缩小时间范围。
- 从首页直接跳转到集群、节点、工作负载和告警的列表。

你可以查阅我们的 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)了解更多。

### 多云监控

管理多云环境往往意味着要为每个云厂商分别摆弄不同的监控工具，复杂性随之上升。[Cloud Provider Observability](https://grafana.com/blog/2024/08/22/multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)——一个在 Grafana Cloud 中监控 AWS、Microsoft Azure 和 Google Cloud 服务的应用——正是为解决这个难题而生。现已正式可用的 Cloud Provider Observability 用一套开箱即用、易部署易扩展的方案，提供跨云服务的全面洞见。详见我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)。

## 等等……还有更多！

在收尾 2024 年之前，还有几项 Grafana Cloud 功能与里程碑想分享给你。

### Grafana SLO 中由 ML 增强的引导

[Grafana SLO](https://grafana.com/products/cloud/slo/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 让创建、管理和扩展服务等级目标（SLO）、SLO dashboard 与错误预算告警变得容易。

话虽如此，我们发现团队在设定初始的[服务等级指标（SLI）](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/introduction/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text#service-level-indicators-slis)目标百分比、或修改 SLO 上已有的目标百分比时会犯难。举例来说，假设你想创建一个 SLO 来确保 99.5% 的 HTTP 请求在 500ms 内成功返回，你怎么知道 99.5% 对你的服务来说是个现实的目标？

为解决这个问题，我们对 Grafana SLO 的引导向导做了一次重大更新：用机器学习来预测达成某个 SLI 目标百分比的风险。

定义好 SLO 之后，目标选择页面现在会基于 ML 给出引导，帮你选一个有信心达成的目标百分比。我们会查询 SLO 定义中所用指标过去 90 天的历史数据，跑模拟来预测达成给定目标的可能性。你还可以拖动目标百分比滑块，实时看到达成该目标可能性的更新预测。

想了解更多 Grafana SLO，请参阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)。

### 可接入的新企业版数据源

这一年里，我们持续扩充 Grafana Cloud 的企业版数据源阵容。今天，我们提供[超过 30 个企业版数据源](https://grafana.com/grafana/plugins/data-source-plugins/?enterprise=1&pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)，帮你用现有的 Grafana Cloud dashboard 查询并可视化外部系统的数据。[Atlassian Statuspage](https://grafana.com/grafana/plugins/grafana-atlassianstatuspage-datasource/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text)、[PagerDuty](https://grafana.com/grafana/plugins/grafana-pagerduty-datasource/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 和 [Catchpoint](https://grafana.com/grafana/plugins/grafana-catchpoint-datasource/?pg=grafana-cloud-in-2024-year-in-review&plcmt=in-text) 只是我们今年推出的众多新数据源中的几个。

我们还为 Grafana、合作伙伴和社区正在构建的数据源插件引入了新的[公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)。你可以用它跟踪我们的插件开发计划，也可以[申请新的插件](https://github.com/grafana/grafana/issues/new?assignees=&labels=area%2Fdatasource%2Ctype%2Fnew-plugin-request&projects=&template=3-data_source_request.yaml&title=%5BNew+Data+Source%5D%3A+%3Cname-of-service%3E)。

下图把 2024 年 Grafana Cloud 的主要更新按「效率 / 智能 / 易用」三个目标归了类：

```
┌──────────────────────────────────────────────────────────────┐
│ 更高效                                                       │
│  Adaptive Metrics（1,200+ 组织，平均 -35%）                  │
│  Adaptive Logs（按查询频率生成采样建议，GA）                 │
│  收购 TailCtrl → Adaptive Traces                             │
├──────────────────────────────────────────────────────────────┤
│ 更智能                                                       │
│  Asserts 驱动的语境化根因分析工作流                          │
│  AI Observability（基于 OpenLIT）                            │
│  Sift 新检查 + 调查时间线                                    │
│  Grafana SLO 目标百分比的 ML 预测                            │
├──────────────────────────────────────────────────────────────┤
│ 更易用                                                       │
│  Explore 应用套件（Metrics/Logs/Traces/Profiles）            │
│  Synthetic Monitoring（k6 驱动 + k6 browser check）          │
│  Application Observability（时间对比/自动基线/上下文导航）   │
│  Fleet Management（OpAMP，先支持 Alloy）                     │
│  Kubernetes Monitoring（Cost Overview）· 多云观测            │
└──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇年度回顾里最值得注意的一条线索是「自适应遥测（adaptive telemetry）」正在从指标扩散到日志、再到 trace——Adaptive Metrics 砍掉没人查的序列，Adaptive Logs 砍掉没人查的日志模式，Adaptive Traces 通过收购 TailCtrl 补上 trace 侧。它们的共同逻辑都是「按实际查询行为反推数据价值」，而不是按数据量统一采样。这跟传统基于固定百分比的 head sampling 有本质区别：前者是「反馈驱动」，后者是「事前假设」。另外 Explore → Drilldown 的更名容易踩坑，老博客和文档里的 Explore Metrics/Logs/Traces/Profiles 在 2025-02-20 之后都对应 Metrics/Logs/Traces/Profiles Drilldown。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 和 dashboard 的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 自那时起，Adaptive Metrics 已为 1,200 多个组织平均降低了 35% 的指标成本——这个数字本身就说明了该功能对组织财务底线的实际影响
- 今天，我们提供超过 30 个企业版数据源，帮你用现有的 Grafana Cloud dashboard 查询并可视化外部系统的数据
- 举例来说，假设你想创建一个 SLO 来确保 99.5% 的 HTTP 请求在 500ms 内成功返回，你怎么知道 99.5% 对你的服务来说是个现实的目标？

**行文脉络**

- 把自适应遥测扩展到日志——以及更远
- 用 Explore 应用套件简化数据分析
- Synthetic Monitoring 与 Application Observability 的增强
- 用 Fleet Management 大规模管控 collector
- AI/ML 进展
- 基础设施可观测性改进
- 等等……还有更多！

*（本段由正文结构与核心要点自动整理。）*
