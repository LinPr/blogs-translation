# Grafana Cloud 更新：Adaptive Logs 的豁免功能、AI Observability 的 GPU 监控，以及更多

> 原文标题：Grafana Cloud updates: Exemptions in Adaptive Logs, GPU monitoring in AI Observability, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more/
> 发布日期：2025-02-20

---


## 核心要点

- 在单一界面中访问 Grafana k6 性能测试结果与 Pyroscope profiling 数据，更容易把测试指标与应用性能关联起来
- 在 Grafana Cloud k6 的 Profiles 标签页中使用火焰图定位瓶颈并优化应用性能
- 在 Explore Profiles 中可视化 k6 测试数据，做更深入的分析
- 预防性能下降：对 Amazon EC2、Azure VM 与 GCP Compute Engine 的高 CPU 使用率告警
- 如果你错过了，这里是我们的月度汇总（2025 年第一期！

## 导读

我们持续在 Grafana Cloud 中推出实用更新与有趣特性——这是由开源 Grafana LGTM Stack 驱动的全托管可观测性平台（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 traces、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责 metrics）。（全文分 9 个小节展开。）

---

如果你错过了，这里是我们的月度汇总（2025 年第一期！），盘点最新最棒的 Grafana Cloud 更新。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中了解我们为 Grafana Cloud 添加的所有功能。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！你可以用我们慷慨的 Cloud Free 套餐免费试用这些功能（以及更多）。

## Adaptive Logs 的新特性

[Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)是 Grafana Cloud 中的一项功能，使用 AI/ML 技术大规模分析可观测性数据，识别常见的日志摄取模式。在此基础上，它生成一组定制化建议，用于丢弃未使用的遥测数据，让你降低可观测性成本并聚焦真正重要的信号。

这个月，我们带来两项更新，让 Adaptive Logs 的上手更容易，并帮你进一步定制日志管理体验。

### 按使用情况过滤建议

Adaptive Logs 现在允许你按查询频率过滤建议，更容易地停止摄取低使用率的日志行。只需几次点击，你就能为很少被查询或从未被查询的日志应用建议。这项 UI 增强——让上手 Adaptive Logs 并从中获得价值变得容易——现已正式可用。

> 💡 **译注**：这里的"建议（recommendation）"指的是：Adaptive Logs 识别出高频日志模式后，逐条给出"是否丢弃该模式"的决策项，并附上该方法引用（usage）数据。按 usage 过滤，就是先把"零查询"的那批拎出来批量处理，避免在长列表里逐条翻。

![](https://grafana.com/media/blog/2025/02/cloud-updates-february/cloud-updates-february-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 用 Exemptions 保留特定日志

去年我们在 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 中引入了 [Exemptions](https://grafana.com/blog/2024/08/22/how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)，该功能让你通过识别并把某些指标排除在聚合之外，主动保护关键数据。这个月，我们把这一强大能力扩展到 Adaptive Logs。

Adaptive Logs 中的 Exemptions 现已正式可用，你可以阻止某些日志被丢弃，即使它们没有被大量查询。为此，你使用 **Stream selector** 告知 Adaptive Logs 不要丢弃某些 stream 的日志行。这确保指定日志会被摄取进 Grafana Cloud，无论我们的使用建议最初怎么说，它们都不会被 Adaptive Logs 丢弃。我们的推荐引擎也会更新，以纳入你指定的豁免。

这些更新紧随上个月推出的另一项 Adaptive Logs 新特性——[按服务给出建议丢弃（per-service recommendation drops）](https://grafana.com/blog/2025/01/22/grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text#adaptive-logs-adds-per-service-recommendation-drops)。想了解更多关于 Adaptive Logs 的内容，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs/?pg=blog&plcmt=body-txt/)。

## 性能测试与 profiling 集成

性能测试的主要目标之一是确保应用在各种流量水平下表现良好。然而，大多数性能测试在运行时对系统"为何"表现如此缺乏洞察——这正是持续 profiling 的用武之地。

借助 profiling，你能无与伦比地看到代码在负载下的行为，从而快速定位 CPU 瓶颈、内存泄漏以及其他性能问题的根因。而通过我们新完成的 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 与 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 之间的集成，你可以（轻松地）做到这一点。

通过在 Grafana Cloud 中集成性能测试与 profiling 数据，你可以：

- 在单一界面中访问 [Grafana k6 性能测试结果](https://grafana.com/docs/k6/latest/get-started/results-output/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)与 [Pyroscope profiling 数据](https://grafana.com/oss/pyroscope/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)，更容易把测试指标与应用性能关联起来。
- 以最少的配置自动把测试元数据与 profiling 数据关联。
- 在 Grafana Cloud k6 的 Profiles 标签页中使用火焰图定位瓶颈并优化应用性能。
- 对比多次测试运行的 profiling 数据，评估性能随时间的变化。
- 在 Explore Profiles 中可视化 k6 测试数据，做更深入的分析。

> **更新：** 自 2025 年 2 月 20 日起，Explore apps（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）更名为 Drilldown apps（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

想了解更多关于该集成的内容，请参阅[这篇博客](https://grafana.com/blog/2025/01/30/how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)。

## AI Observability 中的 GPU 监控

[AI Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=blog&plcmt=body-txt)是我们[去年发布](https://grafana.com/blog/2024/10/21/monitor-your-generative-ai-app-with-the-ai-observability-solution-in-grafana-cloud/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)的一项 Grafana Cloud 集成，旨在提供生成式 AI 应用性能的洞察。

通过利用 [OpenLIT](https://github.com/openlit/openlit)——OpenTelemetry 原生的开源 SDK——AI Observability 简化了生成式 AI 系统的监控、诊断与优化。它还包含预构建的 Dashboard，你可以按需定制。

这些聚焦 LLM 与 VectorDB 可观测性的 Dashboard 现在包含一个令人兴奋的新特性：基于 OpenTelemetry 的 GPU 监控。

你现在可以通过利用率百分比、温度与功耗等关键指标跟踪 GPU 性能，进一步优化 AI 工作负载的效率。GPU 监控能力已正式可用。

请查看我们的 [AI Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/ai-observability/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)了解更多。

## 可视化中的一键 data links

在 Grafana Cloud 中可视化数据时，[data links](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 允许你链接到其他面板、Dashboard 与外部资源，同时保留源面板的上下文。

去年我们分别为 Canvas 可视化引入了处于 public preview 的一键 [data links](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-12-improvements-in-canvas-visualizations/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)与实验性的 [actions](https://grafana.com/docs/grafana-cloud/whats-new/2024-08-23-canvas-actions/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)。打开 **One click** 开关后，你可以一次点击就打开 data link 或触发 action——现在这两项能力都已正式可用。

随着升级为正式可用，**One click** 开关被移入你在元素级别配置 data link 或 action 的对话框中。

我们还为以下可视化的 data links 添加了 **One click** 开关：

- Time series
- Bar chart
- Candlestick
- State timeline
- Status history
- Trend
- XY chart

*注：你只能拥有一个一键 data link，所以如果你为其中一个启用了该特性，其他会自动禁用。*

了解更多关于如何使用与[添加 data links](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text#add-a-data-link) 的内容。

## Kubernetes Monitoring 中的持久化存储跟踪

我们在 Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt/) 方案让你可视化并对 Kubernetes 集群告警，从而定位根因、优化资源使用并降低成本。这个月，我们新增一项能力，帮你更深入地洞察 Kubernetes 部署：跟踪持久化存储。

该特性现已正式可用，允许你在 Cluster、Namespace、Workload、Node 与 Pod 详情页的 storage 标签页中，查看[持久卷（PV）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)在特定时间范围内的变化。你能获得的存储洞察包括 PVC 的[存储类（storage class）](https://kubernetes.io/docs/concepts/storage/storage-classes/)、[inode](https://www.redhat.com/en/blog/inodes-linux-filesystem)、[绑定（binding）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#binding)状态，以及 PVC 请求量、数据容量与用量的对比。

![](https://grafana.com/media/blog/2025/02/cloud-updates-february/cloud-updates-february-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以在我们的 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text#track-persistent-storage-metrics)中了解更多。

## Fleet Management 与 Grafana Cloud 监控方案

[Fleet Management](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)——一项让你规模化管理多个遥测采集器部署的功能——现在包含一份 [Grafana Cloud 监控方案](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)目录，让你把预配置的监控功能与远程配置的可扩展性结合起来。

从一份平台专属模板列表中选择，即可在 Fleet Management 中自动构建配置 pipeline，然后分配 attributes 把那些 pipeline 匹配到特定 Collector。有了 Fleet Management 中的这些模板，你只需几次点击就能远程配置所有 Collector。

该特性目前处于 public preview。请参阅[我们的文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/configuration-pipelines/integrations/?pg=blog&plcmt=body-txt)了解更多。

下图示意 Fleet Management 的远程配置下发路径：

```
   控制面（Grafana Cloud）                    数据面（各环境）
 ┌────────────────────────┐              ┌──────────────────────┐
 │ Fleet Management       │              │ Collector A          │
 │  ├ 集成模板目录        │  拉取配置    │  └ pipeline: 模板 X  │
 │  ├ 配置 pipeline 定义  │─────────────▶│                      │
 │  └ attributes 匹配规则 │              ├──────────────────────┤
 │                        │              │ Collector B          │
 │  匹配：env=prod → 模板X│─────────────▶│  └ pipeline: 模板 X  │
 │        team=infra → Y  │              ├──────────────────────┤
 └────────────────────────┘              │ Collector C          │
                                         │  └ pipeline: 模板 Y  │
                                         └──────────────────────┘
```

关键点是"一次定义、按 attributes 分发"，而不是给每台机器各写一份配置。

## Cloud Provider Observability 中的预置告警

为简化多云管理，去年我们[推出了 Cloud Provider Observability](https://grafana.com/blog/2024/08/22/multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text)——一个让你在 Grafana Cloud 中统一监控 AWS、Microsoft Azure 与 Google Cloud 服务的应用。

这个月，我们扩展 Cloud Provider Observability，加入开箱即用的内置告警，帮你减少排障时间。这些告警现已正式可用，让你和团队可以：

- **预防性能下降**：对 Amazon EC2、Azure VM 与 GCP Compute Engine 的高 CPU 使用率告警。
- **保持数据库平稳运行**：通过死锁、连接失败与磁盘空间上限告警避免故障。
- **优化存储与消息**：提前应对存储限制，确保消息按时投递。

你可以在我们的 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=blog&plcmt=body-txt) 文档中了解更多。

## Grafana SLO 的新特性

这个月我们宣布 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 的几项更新——该应用让你在 Grafana Cloud 中轻松创建、管理与扩展服务等级目标（SLO）、SLO Dashboard 与错误预算告警——包括面向服务的 SLO 新视图（与 IRM 资源和事故并列），以及与 Grafana Cloud 中的自动化诊断工具 [Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/sift/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 的集成。

### Grafana Service Center

Service Center 目前处于 public preview，提供对关键运维资源的单窗格视图，包括 SLO、事故与 Dashboard（更多资源即将到来）。你只需定义代表服务的 label 与 tag，Service Center 就会生成一个 service 资源与一个服务落地页。

把服务加入 Service Center 后，所有相关数据都会被收集并展示在你创建的服务中。此外，你还可以给服务定义添加其他信息属性，包括文档链接、代码仓库链接与 backlog。

未来更新将包括：

- 按周或按月衡量服务性能进展的功能。
- 查看当前谁在值班、哪个团队拥有某个服务的可见性。
- 查看与服务相关的已触发 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=grafana-cloud-updates-exemptions-in-adaptive-logs-gpu-monitoring-in-ai-observability-and-more&plcmt=in-text) 告警组的可见性。
- 查看已触发的告警通知。
- 服务依赖图。
- 面向利益相关方的服务通知。
- 依赖服务受影响时的服务告警。

### Sift 集成

为简化排障，所有 Grafana SLO Dashboard 现已原生集成 Sift 面板。Sift 会自动检查正在燃烧的 SLO 的常见问题，并通过所有自动生成的 SLO Dashboard 中的该面板回报结果。你也可以从 Grafana SLO Dashboard 手动运行 Sift 检查。

> 💡 **译注**："burning SLO" 指错误预算正在被快速消耗的 SLO。Sift 会检查这类 SLO 背后的指标是否出现常见的配置或数据问题（例如 label 缺失、查询为空），把"为什么这个 SLO 看起来不对"的判断自动化。

## 扩展的 RBAC 支持

Grafana Cloud 现在支持针对 Synthetic Monitoring、通知策略（notification policies）与告警通知的基于角色的访问控制（RBAC）。下面细看。

### Synthetic Monitoring 的 RBAC

Synthetic Monitoring 的 RBAC 目前处于 private preview，允许你在 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中细粒度调整访问与权限，从而更好地控制谁能访问特定功能。

借助 RBAC，你可以为用户与团队分配不同角色和权限，确保合适的人拥有合适的访问权。这让监控工作流的管理更安全、更灵活。

想了解如何在 Synthetic Monitoring 中分配角色，请查看我们的[文档](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/assign-rbac-roles/?pg=blog&plcmt=body-txt)。

### 通知策略的 RBAC

你现在可以通过 RBAC 管理通知策略，使用固定角色（fixed roles）选择谁可以创建、编辑与读取通知策略。

需要注意的是，你只能为整棵通知策略树授予不同访问级别，而不能针对单个通知策略。

要使用通知策略的 RBAC，请启用 `alertingApiServer` 特性开关。

### 告警通知的 RBAC

特性开关 `alertingApiServer` 现已默认启用。在 UI 中，管理员现在可以对用户能访问通知设置的哪些部分拥有更细粒度的控制。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 在单一界面中访问 Grafana k6 性能测试结果与 Pyroscope profiling 数据，更容易把测试指标与应用性能关联起来
- 在 Grafana Cloud k6 的 Profiles 标签页中使用火焰图定位瓶颈并优化应用性能
- 在 Explore Profiles 中可视化 k6 测试数据，做更深入的分析

**行文脉络**

- Adaptive Logs 的新特性
- 性能测试与 profiling 集成
- AI Observability 中的 GPU 监控
- 可视化中的一键 data links
- Kubernetes Monitoring 中的持久化存储跟踪
- Fleet Management 与 Grafana Cloud 监控方案
- Cloud Provider Observability 中的预置告警
- Grafana SLO 的新特性

*（本段由正文结构与核心要点自动整理。）*
