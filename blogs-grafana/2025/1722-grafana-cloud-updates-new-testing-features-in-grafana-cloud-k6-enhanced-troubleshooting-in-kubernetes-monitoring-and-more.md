# Grafana Cloud 更新：Grafana Cloud k6 新增测试特性、Kubernetes Monitoring 增强排障能力，以及更多

> 原文标题：Grafana Cloud updates: new testing features in Grafana Cloud k6, enhanced troubleshooting in Kubernetes Monitoring, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-new-testing-features-in-grafana-cloud-k6-enhanced-troubleshooting-in-kubernetes-monitoring-and-more/
> 发布日期：2025-04-17

---


## 核心要点

- 由 k6 OSS 驱动的全托管性能测试平台——添加了几项新特性，让你更容易在 CI/CD pipeline 中运行性能测试，并通过扩展来扩充核心功能
- 在 GitHub Actions workflow 中从 Grafana Cloud k6 执行测试时，pull request 评论现在会自动展示丰富的测试摘要
- 想了解更多关于 k6 的 GitHub Actions 集成，请参阅我们的技术文档
- 本月我们宣布 Grafana Cloud k6 中的 k6 扩展进入 public preview
- k6 扩展是帮助你扩充 k6 核心功能的库

## 导读

我们会在 Grafana Cloud 中持续推出有用的更新与有趣的特性。Grafana Cloud 是我们基于开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 Trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）构建的全托管可观测性平台。（全文分 9 个小节展开。）

---

万一你错过了，这里是每月一期的 Grafana Cloud 最新更新汇总。你也可以在我们[《Grafana Cloud 新特性》文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部特性。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！你可以用我们慷慨的 Cloud Free 套餐免费试用其中任何特性（以及更多）。

## Grafana Cloud k6 的新特性

我们为 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/testing/k6/?pg=blog&plcmt=body-txt)——我们这个由 k6 OSS 驱动的全托管性能测试平台——添加了几项新特性，让你更容易在 CI/CD pipeline 中运行性能测试，并通过扩展来扩充核心功能。

### GitHub Actions 中的测试运行摘要

在 [GitHub Actions](https://github.com/features/actions) workflow 中从 Grafana Cloud k6 执行测试时，pull request 评论现在会自动展示丰富的测试摘要。这些摘要包含关键性能指标，如响应时间、请求速率、通过/失败状态，以及与基线测试运行的对比，让你直接在开发工作流里获得即时、可行动的洞察。

![](https://grafana.com/media/blog/2025/04/cloud-updates-april/cloud-updates-april-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

该特性现已正式可用。想了解更多关于 k6 的 GitHub Actions 集成，请参阅我们的[技术文档](https://github.com/grafana/run-k6-action//?pg=blog&plcmt=body-txt)。

### 支持 k6 扩展

本月我们宣布 Grafana Cloud k6 中的 k6 扩展进入 public preview。

k6 扩展是帮助你扩充 k6 核心功能的库。例如，[faker](https://github.com/grafana/xk6-faker) 扩展让你在测试中生成随机假数据，而 [SSH](https://github.com/grafana/xk6-ssh) 扩展让你使用 SSH 连接。

现在你可以在 Grafana Cloud k6 测试中无缝导入并使用[一组预先批准过的 k6 扩展](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions//?pg=blog&plcmt=body-txt/#supported-extensions-in-grafana-cloud)。我们还会展示你的测试运行所使用的 k6 与扩展版本，并附上指向源码的链接，帮你更快排查问题。

![](https://grafana.com/media/blog/2025/04/cloud-updates-april/cloud-updates-april-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

请参阅我们的[文档](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions//?pg=blog&plcmt=body-txt)了解如何利用该特性。

## Frontend Observability 的增强

### Geolocation Insights

前端应用常常服务于全球分布的用户群，这意味着你的最终用户可能分布在多个地理区域，从各种不同地点访问你的应用。在某些情况下，用户所在位置也会影响 Web 应用的性能。

这就是我们最近在 Frontend Observability 中[推出 Geolocation Insights](https://grafana.com/blog/2025/04/07/a-privacy-first-data-driven-approach-to-optimize-the-user-experience-introducing-geolocation-insights-in-frontend-observability/?pg=grafana-cloud-updates-new-testing-features-in-grafana-cloud-k6-enhanced-troubleshooting-in-kubernetes-monitoring-and-more&plcmt=in-text) 的原因。这是一项新特性，帮你判断最终用户的大致位置，并了解你的应用是否因为用户位置而出现性能下降。你可以基于位置数据对前端遥测做过滤、分段与分析，以优化 Web 性能、本地化内容并定制最终用户体验。

### 通过 Terraform 管理资源

本月还有一项新能力：你现在可以配置 Terraform provider 连接到 Frontend Observability API 并管理资源，例如应用。更多内容见[我们的文档](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/terraform/terraform-frontend-observability//?pg=blog&plcmt=body-txt)。

### RBAC 支持

Frontend Observability 中基于角色的访问控制（RBAC）现已正式可用，提供了一种标准化的方式来授予、变更与撤销与查看和修改 Grafana 资源（例如 dashboard）相关的访问权限。注意：Frontend Observability 的 RBAC 只包含一组基础角色，不包含细粒度权限。

想了解更多，请访问我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/rbac//?pg=blog&plcmt=body-txt)。

## Fleet Management 中的 pipeline 历史

[Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/introduction//?pg=blog&plcmt=body-txt)——一项让你大规模管理 collector 部署的 Grafana Cloud 特性——现在提供配置 pipeline 变更的审计轨迹，让团队能更高效协作、确保审计合规，并排查由配置变更引发的问题。

随着 Pipelines history 特性正式可用，你可以查看所有 pipeline 上的全部变更、审阅某个特定 pipeline 的变更、对比某个 pipeline 变更事件之间的差异，或复制配置语法以回滚到 pipeline 的早期版本。

你可以在我们的 [Fleet Management 文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/manage-fleet/pipelines/view-pipeline-history//?pg=blog&plcmt=body-txt)中读到更多内容。

## Kubernetes Monitoring 更新

我们在 Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt/) 方案让你能可视化并对 Kubernetes 集群告警，从而定位根因、优化资源使用并降低成本。本月我们添加了新特性来简化调试与告警。

### Debug Metrics

有了新的 Debug Metrics 特性，判断 Kubernetes Monitoring 中某个 panel 为何显示不准确（或完全没有）数据，比以往更快更容易。

你可以快速发现驱动该 panel 的所有必需指标是否可用、标签是否正确，也能轻松了解到底是哪些数据在驱动任意 panel。

最终，借助 Debug Metrics 你可以：

- 在数据看起来不对时更快发现问题
- 立刻获得恢复准确性的洞察
- 对基于数据的决策更有信心

请查看我们的 Kubernetes Monitoring [排障文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/troubleshooting//?pg=blog&plcmt=body-txt/#debug-metrics)了解更多。

### 按告警名称过滤

Kubernetes Monitoring 中的 Alerts 页面展示所有仅与你的 Kubernetes 基础设施及其内部应用相关的告警。除了按集群、命名空间与严重级别过滤，你现在还可以按告警名称过滤，快速找到需要的信息并缩短 MTTR。

想了解更多关于 Alerts 页面的内容，请访问我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/respond-to-alerts//?pg=blog&plcmt=body-txt/#start-from-alerts-page)。

## 用 Pause Adaptive Logs 实现更细粒度的日志管理

[Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs//?pg=blog&plcmt=body-txt) 是 Grafana Cloud 中的一项特性，它用 AI/ML 技术大规模分析可观测性数据，识别常见的摄取日志模式，然后据此生成丢弃未使用遥测的定制化建议，让你降低可观测性成本并聚焦真正重要的信号。

今年早些时候，我们推出了 [Exemptions](https://grafana.com/docs/grafana-cloud/whats-new/2025-01-22-exemptions-for-adaptive-logs//?pg=blog&plcmt=body-txt)，这项特性帮你进一步定制日志管理体验，主动保留关键数据并把某些指标排除在聚合之外。

本月，我们又推出一项定制日志体验的特性：Pause Adaptive Logs，它让日志的最终用户可以临时摄取他们所关心的服务、应用或集群所需的日志，而不必配置任何东西、也不必去找他们的集中团队。

有了 Pause Adaptive Logs，你能获得 Adaptive Logs 的全部成本节省收益，同时仍确保开发团队在事故期间或部署新服务时拥有他们需要的日志行。

Pause Adaptive Logs 现已进入 public preview。更多信息请访问我们的[文档](https://grafana.com/docs/grafana-cloud/whats-new/2025-04-11-pause-adaptive-logs//?pg=blog&plcmt=body-txt)。

## Synthetic Monitoring 中的新告警选项

我们很高兴宣布 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=grafana-cloud-updates-new-testing-features-in-grafana-cloud-k6-enhanced-troubleshooting-in-kubernetes-monitoring-and-more&plcmt=in-text) 的新告警能力进入 private preview。

首先，你现在可以为 Synthetic Monitoring 应用中的每个 check 创建告警。例如，你可以基于特定时间窗口内的 check 失败次数创建告警，并为每个 check 使用不同设置。

![](https://grafana.com/media/blog/2025/04/cloud-updates-april/cloud-updates-april-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

除了 check 失败，你还可以在 TLS 证书将在一定天数内过期时创建告警。

按 check 的告警规则让你对告警需求有更细粒度的控制，也更容易根据所监控的服务与 check 设置配置合适的告警阈值。基于敏感度阈值的[默认告警规则](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/configure-alerts/configure-default-alerts/?pg=grafana-cloud-updates-new-testing-features-in-grafana-cloud-k6-enhanced-troubleshooting-in-kubernetes-monitoring-and-more&plcmt=in-text)仍可与按 check 的告警规则组合使用。

想了解更多，请参阅[按 check 告警](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/configure-alerts/configure-per-check-alerts//?pg=blog&plcmt=body-txt)文档。

## Grafana IRM 移动应用的更新

我们持续为 [Grafana IRM 移动应用](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/use/irm-mobile-app//?pg=blog&plcmt=body-txt)添加更多功能，让事故管理更顺畅、更灵活——即便在移动中。

### 编辑事故详情

我们正式为 IRM 移动应用发布了许多人一直在要求的大更新：直接从手机上编辑事故！

当你发现事故标题里有个错别字、或需要更新严重级别时，不必再冲回笔记本电脑。只需打开 IRM 移动应用、进入该事故，就地修改即可。

有了这项特性，你可以：

- 修掉事故标题或描述里那个尴尬的错别字
- 随着局势演变更新状态
- 当你意识到情况比想象中更糟（或更好）时修改严重级别
- 为事故添加或移除标签

### 管理事故角色

本月 Grafana IRM 移动应用的另一项新能力是直接从手机管理事故角色。具体来说，现在可以：

- 通过搜索并选择用户快速分配与重新分配角色
- 在不再需要时轻松把用户从角色上移除
- 直接跳进 Slack 给已分配的用户发消息

要使用这些现已正式可用的新特性，只需从 [App Store](https://apps.apple.com/us/app/grafana-irm/id1669759048) 或 [Google Play](https://play.google.com/store/apps/details?id=com.grafana.oncall.prod&pli=1) 下载最新版 IRM 移动应用。

## 机器学习的进展

### LLM 插件支持 Anthropic 模型

[LLM 插件](https://grafana.com/grafana/plugins/grafana-llm-app/?pg=grafana-cloud-updates-new-testing-features-in-grafana-cloud-k6-enhanced-troubleshooting-in-kubernetes-monitoring-and-more&plcmt=in-text)是 Grafana 内部访问 GenAI 特性的入口，帮助实现 AI 驱动的火焰图解读、事故自动摘要、dashboard panel 标题生成等强大能力。

除了现有对 OpenAI API、OpenAI 兼容 API 以及自定义 API 的支持，我们现在也支持使用 [Anthropic](https://www.anthropic.com/) API。

想了解更多关于 LLM 插件的内容，请参阅[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/llm//?pg=blog&plcmt=body-txt)。

### 动态告警的 RBAC

我们的[预测（forecasting）](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/dynamic-alerting/forecasting//?pg=blog&plcmt=body-txt)与[异常值检测（outlier detection）](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/dynamic-alerting/outlier-detection//?pg=blog&plcmt=body-txt)特性所支持的动态告警，现在支持基于角色的访问控制，让你能用 RBAC 权限控制哪些用户可以查看、创建、编辑与删除动态告警预测与异常检测器。

四个具体角色包括：

**ML Editors**：

- 创建/编辑/删除预测与异常检测器
- 创建/编辑/删除节假日

**ML Viewers**：

- 查看预测与异常检测器

**Sift Editors**：

- 发起调查（investigation）
- 编辑配置

**Sift Viewers**：

- 查看调查

该特性目前处于 public preview。你可以在[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/dynamic-alerting/rbac//?pg=blog&plcmt=body-txt)中读到更多。

## Infinity 数据源：新能力

Grafana 的 [Infinity 数据源插件](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest//?pg=blog&plcmt=body-txt)让你能无缝查询并可视化来自 JSON、CSV、XML 与 GraphQL 端点的数据。本月我们分享若干新特性（均已正式可用），让这个受欢迎的数据源更加强健。

### 支持更多 HTTP 方法

Infinity 数据源现在通过 `allowDangerousHTTPMethods` 配置支持更多 HTTP 方法——PATCH、PUT 与 DELETE。这项改进在与需要这些方法的 API 交互时给你更大灵活性，让你更容易覆盖更广泛的使用场景。

![](https://grafana.com/media/blog/2025/04/cloud-updates-april/cloud-updates-april-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

注意：由于这些方法可能执行破坏性操作，它们默认被禁用。要启用该特性，请在你的数据源配置中打开 `allowDangerousHTTPMethods`。

### 出站请求支持 gzip 压缩

Infinity 数据源现在默认对出站请求支持 gzip 压缩，提升数据传输效率与 dashboard 性能。这项增强减小了负载体积，帮助处理大数据集或实时 dashboard 的用户获得更快的加载时间与更低的网络压力。

此前手动把 gzip 加为请求头会导致解析问题。有了这次更新，请求会自动包含 `Accept-Encoding: gzip` 头，确保更顺畅的数据获取与可视化。

### 默认使用后端解析器

Infinity 数据源现在在 dashboard 或 Explore 中创建新查询时默认使用后端解析器。此前默认使用前端解析器，限制了对告警、recorded queries、公开 dashboard 等后端特性的访问。这次更新从一开始就改善了与 Grafana 后端特性的兼容性。

使用前端解析器的既有查询将继续如常工作。如出现问题，我们建议在你的查询设置中把解析器切换为 Frontend。

---

下图汇总本月各项更新落在数据链路的哪一环：

```
  采集/测试        处理/成本           可视化/告警        协作/管理
┌────────────┐  ┌──────────────┐   ┌──────────────┐  ┌──────────────┐
│ k6 扩展    │  │ Adaptive Logs│   │ K8s Debug    │  │ Fleet Mgmt   │
│ GH Actions │  │  · Pause     │   │   Metrics    │  │  pipeline    │
│  摘要      │  │  · Exemptions│   │ K8s Alerts   │  │  历史审计    │
│ Synthetic  │  │ Adaptive     │   │  按名称过滤  │  │ IRM 移动端   │
│  按 check  │  │  Metrics     │   │ Synthetic    │  │  · 编辑事故  │
│  告警      │  │              │   │  按 check 告警│  │  · 角色管理  │
├────────────┤  ├──────────────┤   ├──────────────┤  ├──────────────┤
│ Frontend   │  │ Infinity     │   │ LLM 插件     │  │ RBAC         │
│  Geolocation│ │  gzip/后端   │   │ （+Anthropic）│ │  · Frontend  │
│  Terraform │  │  解析器默认  │   │ 动态告警     │  │  · ML 动态告警│
└────────────┘  └──────────────┘   └──────────────┘  └──────────────┘
```

> 💡 **译注**：Grafana 的产品发布沿用统一成熟度词：**private preview**（少量客户定向试用，可能随时变更）→ **public preview**（所有用户可开，接口仍可能变）→ **GA**（generally available，可依赖）。本文中 k6 扩展与 Pause Adaptive Logs 处于 public preview，Synthetic Monitoring 新告警处于 private preview，其余标注"generally available"的可以放心用于生产。

> 💡 **译注**：Infinity 数据源"默认后端解析器"这项改动看似琐碎，实际影响很大：Grafana 的**告警、recorded queries、公开 dashboard** 都只在后端求值，前端解析器（在浏览器里解析 JSON/CSV）无法参与这些路径。所以过去用默认设置建的 Infinity 查询会"看起来能用但一配告警就失败"，这次把默认值翻转正是为了消除这类隐性坑。

---

## 总结

**关键结论**

- 由 k6 OSS 驱动的全托管性能测试平台——添加了几项新特性，让你更容易在 CI/CD pipeline 中运行性能测试，并通过扩展来扩充核心功能
- 在 GitHub Actions workflow 中从 Grafana Cloud k6 执行测试时，pull request 评论现在会自动展示丰富的测试摘要
- 想了解更多关于 k6 的 GitHub Actions 集成，请参阅我们的技术文档

**行文脉络**

- Grafana Cloud k6 的新特性
- Frontend Observability 的增强
- Fleet Management 中的 pipeline 历史
- Kubernetes Monitoring 更新
- 用 Pause Adaptive Logs 实现更细粒度的日志管理
- Synthetic Monitoring 中的新告警选项
- Grafana IRM 移动应用的更新
- 机器学习的进展

*（本段由正文结构与核心要点自动整理。）*
