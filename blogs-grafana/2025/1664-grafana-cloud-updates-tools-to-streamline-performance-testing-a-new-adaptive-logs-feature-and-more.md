# Grafana Cloud 更新：简化性能测试的工具、Adaptive Logs 新特性等

> 原文标题：Grafana Cloud updates: tools to streamline performance testing, a new Adaptive Logs feature, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more/
> 发布日期：2025-01-23

---


## 核心要点

- Grafana Cloud k6 提供了一系列功能，帮助你最大化性能测试的价值
- 探索 Grafana Cloud k6 的其他功能，例如 Private Load Zones
- 如果你错过了，这里是 2025 年第一期月度汇总，盘点最新最棒的 Grafana Cloud 更新
- 本月，我们分享 Grafana Cloud k6 的两项更新：一个新的 API，以及一个推荐工具，让你比以往任何时候都更容易上手这个全托管性能测试平台
- 因此我们很高兴推出 Grafana Cloud k6 的 Test run 视图中的 Recommendations 标签页

## 导读

我们持续在 Grafana Cloud 这个由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）驱动的全托管可观测性平台上，推出有用的更新和有趣的功能。（全文分 7 个小节展开。）

---

如果你错过了，这里是 2025 年第一期月度汇总，盘点最新最棒的 Grafana Cloud 更新。你也可以在我们的[《Grafana Cloud 新特性》文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部功能。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！借助我们慷慨的 Cloud Free 套餐，你可以免费试用这里的任何功能（以及更多）。

## Grafana Cloud k6 更新

本月，我们分享 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 的两项更新：一个新的 API，以及一个推荐工具，让你比以往任何时候都更容易上手这个全托管性能测试平台。

### 量身定制的入门建议

Grafana Cloud k6 提供了一系列功能，帮助你最大化性能测试的价值。话虽如此，对于平台新手，我们明白一点入门帮助往往能起很大作用。

因此我们很高兴推出 Grafana Cloud k6 的 Test run 视图中的 **Recommendations** 标签页。这个智能工具会分析遥测数据——包括 metrics、logs 与 traces——给出针对你和你的团队量身定制的最佳实践。例如，它可能会建议：

- 为你的使用场景搭配其他 Grafana Cloud 产品，例如 [Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)。
- 探索 Grafana Cloud k6 的其他功能，例如 [Private Load Zones](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/private-load-zone-v2/?pg=blog&plcmt=body-txt)。
- [将结果与 Grafana Cloud Traces 关联](https://grafana.com/docs/grafana-cloud/testing/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)。

这些建议能帮你优化测试与监控工作流、扩大测试覆盖范围，并更快地找到根因。

### 新 HTTP API 正式可用

新的 Grafana Cloud k6 API 现已正式可用，其中的 endpoint 让团队更容易把 k6 集成到 CI/CD 流程中。例如，你可以：

- 启动和停止测试运行
- 用 test ID 启动一次测试运行
- 上传和下载脚本
- 管理项目限额
- 保存与取消保存测试结果
- 获取测试运行的成本估算和执行成本
- 检查测试运行的生命周期

这个新 API 还附带了 OpenAPI 规范，可作为参考，或作为导入 API 测试工具的起点，直接开始试用这些新 endpoint。

虽然你可以继续使用此前版本的 Grafana Cloud k6 API，但对于已经提供的 endpoint（如 Projects 与 Test runs），我们建议迁移到新 API 版本。

更多细节请参阅 [Grafana Cloud k6 API](https://grafana.com/docs/grafana-cloud/testing/k6/reference/cloud-rest-api/v6/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text) 文档。

## 数据可视化：自定义与分享 Panel 图片的新选项

过去一个月里，我们做了几项改动，让与同事分享 Panel 图片时更灵活。

例如，当你分享一个 Panel 链接时，现在会有一个 **Panel preview** 区域，你可以：

- 通过调整宽度、高度与缩放来自定义 Panel 图片
- 预览 Panel 图片
- 无需 URL 即可下载并分享图片

此外，我们也更新了分享流程本身。以前，你点击按钮渲染 Panel 图片，然后必须发送那个图片 URL 才能分享。现在，你点击按钮生成图片、下载它，然后直接发给其他用户。

想了解更多，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/share-dashboards-panels/?pg=blog&plcmt=body-txt/#share-an-internal-link-1)。

## 机器学习更新：指标预测的新 UI

本月，我们推出一个更动态的 UI，帮助做指标预测。

Grafana Machine Learning 现在会直接在浏览器里跑一次低分辨率训练，让你立刻看到预测结果与置信区间、按需调整预测参数，并直接设置告警，而不必等完整训练跑完（也无需深入掌握预测算法）。

这意味着，如果你过去觉得预测很难配置，现在正是再试一次的好时机。一键即可把你的预测用作自适应告警（adaptive alert）。

新的预测 UI 取代了旧 UI，并对 Grafana Cloud 中所有人正式可用。所有已有预测会照常工作，但当你需要编辑它们时，会看到这个可交互的新界面。

请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/dynamic-alerting/forecasting/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text)了解更多。

## Adaptive Logs 新增按服务推荐丢弃

[Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text) 是 Grafana Cloud 中的一项功能，它使用 AI/ML 技术大规模分析可观测性数据，识别常见的日志摄入模式，并据此生成一组定制的推荐，用来丢弃无用的遥测。最终结果？你通过减少不必要的日志量降低可观测性成本，*同时*因为专注在真正有价值的内容上而改善了日志管理体验。

从本月开始，你可以按服务（per-service）应用 Adaptive Logs 推荐。

如果多个服务产生相同模式的日志，而你希望对这些服务的日志区别对待，这个功能就很有用。它也让按服务或按团队批量应用推荐变得更简单。

想进一步了解这个目前已处于 public preview 的功能，请访问我们的[技术文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs/?pg=blog&plcmt=body-txt/#manage-recommendations)。如果你总体上想进一步了解 Grafana Cloud 中的 Adaptive Telemetry 功能，[这篇博客](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text)和下方视频是很好的起点。

下图示意 Adaptive Logs 的推荐生成与生效路径——从模式分析到按服务粒度下发丢弃规则：

```
   日志写入                     分析                      下发
  ┌──────────┐            ┌────────────────┐        ┌─────────────────┐
  │ services │──ingest───▶│ pattern 聚类   │───────▶│ recommendations │
  │ logs     │            │ + 用量统计     │        │ (per-service)   │
  └──────────┘            └────────────────┘        └────────┬────────┘
                                                             │ 用户采纳
                                                             ▼
                                                    ┌─────────────────┐
                                                    │ drop 规则生效   │
                                                    │ → 日志量下降    │
                                                    │ → 成本下降      │
                                                    └─────────────────┘
```

推荐先按模式聚类并统计用量，再由你按服务采纳具体的 drop 规则，因此可以精细控制哪些日志被丢弃。

## Grafana SLO 现支持 Grafana 托管告警规则

[Grafana 托管告警规则（Grafana-managed alert rules）](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)可以在单条告警规则中查询多个数据源的数据，是我们最灵活的[告警规则类型](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text)。现在，[Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 也支持它们了——Grafana SLO 是一个便于在 Grafana Cloud 中创建、管理并横向扩展 service level objective、SLO Dashboard 与 error budget 告警的应用。

Grafana 托管告警规则带来了若干能力，例如在 SLO Dashboard Panel 上显示告警 annotation、SLO 告警状态历史，以及 SLO 告警通知中的图片。

你的告警系统可以通过插件偏好设置来管理，并可设置为生成[数据源托管告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-data-source-managed-rule/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text)或 Grafana 托管告警规则。更多信息请查看我们的 [Grafana SLO 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/best-practices/?pg=blog&plcmt=body-txt/#slo-alerting-system-configuration-and-migration-guide)。

> 💡 **译注**：Grafana 托管告警规则与数据源托管告警规则的关键差别在于**求值位置**：前者由 Grafana 的 alerting 引擎统一求值，因此可以跨多个数据源做表达式组合；后者由数据源自身（例如 Mimir 的 ruler）求值，扩展性更好但灵活性受限。

## 事件响应与管理更新

本月我们有与 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 和 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt) 相关的更新。

### OnCall API 支持 service account token 认证

我们很高兴为 [OnCall API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/oncall/oncall-api-reference/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text) 引入 [service account token](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=grafana-cloud-updates-tools-to-streamline-performance-testing-a-new-adaptive-logs-feature-and-more&plcmt=in-text#service-account-tokens) 认证。有了这个改动，你现在可以生成 token 来调用 API，这些 token：

- 不绑定任何具体用户
- 可以按需启用或禁用
- 可选地在指定时间过期
- 可以限定到一组特定权限，实现更细粒度控制

此外，这项更新让我们能够扩展 [Terraform provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs#managing-grafana-oncall)，使其在 OnCall 客户端中支持这种认证方式。这样你就可以配置和管理 Grafana stack（包括 OnCall 资源），而无需创建 OnCall 专用的 API token，从而简化自动化并提升安全性。

更多内容见我们的 [OnCall 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/oncall/oncall-api-reference/?pg=blog&plcmt=body-txt)。

### Grafana Incident 新增 label

有时候，当你用几个简单 tag 追踪事件时，很难看清全局。因此我们彻底改造了在可观测性工作流中组织和关联 incident 的方式。

Grafana Incident 的新 label 功能用更灵活的键值对（例如 `squad:incident` 或 `service_name:mimir`）取代了传统 tag。除了描述 incident，label 现在在多个 Grafana 产品之间共享，例如 OnCall 与 SLO，把它们串联起来，形成更统一的体验。

以下是一些细节：

- 你现在可以方便地用 squad、service 或 region 标注 incident，也可以定义自己的分类。
- 借助 Incident、OnCall 与 SLO 之间一致的 label，你可以查询影响同一批服务的 incident 与告警。
- 通过对 label 命名引入一些限制，我们确保这些 label 可以顺利传入更多系统。

![](https://grafana.com/media/blog/2025/01/cloud-updates/incident-labels.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

另外不用担心：我们花了不少功夫确保你已有的 tag 会被迁移为 label，且现有公开 API 继续可用。

## 数据源插件更新

最后，来看一下 Grafana Cloud 数据源插件近期的一些更新：

- **[Elasticsearch 数据源插件](https://grafana.com/grafana/plugins/elasticsearch/?pg=blog&plcmt=body-txt)**：该数据源现在支持 Elasticsearch 的 cross-cluster search 功能。以前你需要为每个集群在 Grafana 中单独配置一个数据源，而现在可以在单个 Grafana 数据源中跨所有集群查询数据，让查询全部 Elasticsearch 日志更简单、更方便。
- **[Datadog 数据源插件](https://grafana.com/grafana/plugins/grafana-datadog-datasource/?pg=blog&plcmt=body-txt)**：该插件现在新增两项功能：

  - 面向 distribution 类型指标的 **Percentile Aggregation Function**。
  - **新的 Query Variable Syntax**，支持与某个指标关联的所有 tag。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana Cloud k6 提供了一系列功能，帮助你最大化性能测试的价值
- 探索 Grafana Cloud k6 的其他功能，例如 Private Load Zones
- 如果你错过了，这里是 2025 年第一期月度汇总，盘点最新最棒的 Grafana Cloud 更新

**行文脉络**

- Grafana Cloud k6 更新
- 数据可视化：自定义与分享 Panel 图片的新选项
- 机器学习更新：指标预测的新 UI
- Adaptive Logs 新增按服务推荐丢弃
- Grafana SLO 现支持 Grafana 托管告警规则
- 事件响应与管理更新
- 数据源插件更新

*（本段由正文结构与核心要点自动整理。）*
