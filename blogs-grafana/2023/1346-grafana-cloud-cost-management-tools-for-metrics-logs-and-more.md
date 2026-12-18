# 管理日志量、指标基数与月度账单：探索 Grafana Cloud 的成本管理工具

> 原文标题：Manage log volumes, metrics cardinality, monthly bills: Explore Grafana Cloud cost management tools
> 原文链接：https://grafana.com/blog/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/
> 发布日期：2023-11-15

---


## 核心要点

- 过去 12 个月里，我们一直在研究不同方案，帮用户更好地理解并管理自己的可观测性栈，更不用说随规模扩张而来的账单
- 现在你能看到，过去七天里 cartservice 占了约 2GB —— 是到目前为止最大的日志发送者
- 在最近对我们用户环境的一次分析中，我们看到大约 20% 到 50% 生成的指标从未被使用，但用户仍在为它们付费
- 只需在时间选择器里选 Last 7 days，从下拉菜单中选择 service_name 标签，点击 Submit，然后，砰
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

随着越来越多组织在大规模上采用可观测性，它们也在应对不断上升的成本。过去 12 个月里，我们一直在研究不同方案，帮用户更好地理解并管理自己的可观测性栈，更不用说随规模扩张而来的账单。（全文分 4 个小节展开。）

---

在 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 上，我们在 Grafana Cloud 中推出了新的成本管理中心，其中汇集了一整套新的与改进过的成本管理工具，帮助管理、控制并优化你的支出。

拥有[管理员角色](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/?pg=blog&plcmt=body-txt#grafana-server-administrators)的 Grafana Cloud 用户现在可以使用：

- [Log Volume Explorer](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/analyze-log-ingestion-log-volume-explorer/?pg=blog&plcmt=body-txt)（公开预览），用于调查高日志量的来源。
- [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)（正式可用），用于把未使用或部分使用的指标聚合为更低基数的版本。
- [Usage Attribution Report](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/generate-usage-attribution-report/?pg=blog&plcmt=body-txt)（公开预览），用于按团队分析月度指标用量。

Grafana Cloud 中新的成本管理中心还包含 [Usage group](https://grafana.com/blog/2022/08/11/grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud/?pg=grafana-cloud-cost-management-tools-for-metrics-logs-and-more&plcmt=in-text)（把指标用量归因到团队）等等。

下面我们将走过 Grafana Cloud 中一些最新的成本管理特性。想看这些特性与成本管理中心完整演示，请点播观看 ObservabilityCON 议程「[用 Grafana Cloud 管理不断上升的指标与日志成本](https://grafana.com/about/events/observabilitycon/2023/manage-metrics-logging-costs-with-grafana-cloud/?pg=blog&plcmt=body-txt)」。

## 找出高日志量的来源

当用户面对账单里意外或不明来源的日志成本时，最常见的问题往往是：

- 我的日志大部分是哪个团队产生的？
- 有没有机会裁掉不必要的日志？
- 最近日志摄入量激增的原因是什么？
- 是不是某个新项目带来了大量新日志？

Log Volume Explorer 目前在所有 Grafana Cloud 层级中处于公开预览阶段，正是为回答这些问题而生。它是一个点选式用户界面，帮你用与日志量相关的任意标签组合来深挖估算的日志量。要开始使用该特性，请进入 Grafana Cloud 中的 **Administration** > **Cost Management** > **Logs cost management** > **Log Volume Explorer**。

那它如何工作？假设你想看过去一周日志量主要是哪个团队产生的。你知道组织里每个团队都用 `service_name` 标签标识自己。只需在时间选择器里选 Last 7 days，从下拉菜单中选择 `service_name` 标签，点击 Submit，然后，砰：

%3Aquality(90)%2F&w=3840&q=75)

现在你能看到，过去七天里 `cartservice` 占了约 2GB —— 是到目前为止最大的日志发送者。

Log Volume Explorer 允许你按特定标签值过滤搜索，也允许混搭标签。你还可以把数据按时间序列查看，帮助判断日志量激增或下跌发生在什么时候。

如果你连从哪开始分析日志都不确定，Overview 标签页会列出环境中日志量最高的标签。

配合 Grafana Cloud 中的其他工具，比如[账单告警](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/?pg=blog&plcmt=body-txt)、[账单 dashboard](https://deploy-preview-16503-zb444pucvq-uc.a.run.app/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/?pg=blog&plcmt=body-txt#reconcile-invoices)，以及用于更精确归因的 [recording rule](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/recording-rules/?pg=blog&plcmt=body-txt)，Log Volume Explorer 是一个强大的工具，帮你看住日志成本。

自今天起，这个公开预览特性面向所有 Cloud 客户可用，包括永久免费套餐的用户。如果你在用 Grafana Cloud Advanced，请联系你的客户成功经理。如果你在用 Grafana Cloud Free 或 Pro，可以联系[客户支持](https://grafana.com/contact/?pg=blog&plcmt=body-txt)。

更多内容见我们的 [Log Volume Explorer 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/analyze-log-ingestion-log-volume-explorer/?pg=blog&plcmt=body-txt)。

## 一键管理指标基数

在最近对我们用户环境的一次分析中，我们看到大约 20% 到 50% 生成的指标从未被使用，但用户仍在为它们付费。

我们对这个问题的答案是 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) —— Grafana Cloud 中的指标管理与基数优化特性，通过聚合消除[未使用与部分使用的指标](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)。

Adaptive Metrics 给出「推荐规则」，把指标聚合掉、变成自身更低基数的版本。这些推荐每天更新，随你的指标用量而适配。

你随后可以直接在 UI 中管理这些规则，按需应用与移除，而不用担心打断 Grafana Cloud 的运行或开发者的工作流。通过 Apply all recommendations 按钮应用推荐、或临时逐条应用单条规则后，你能在 Overview 标签页立即看到时间序列总数的下降。

上手 Adaptive Metrics 很容易，它在 Grafana Cloud 所有层级中都已正式可用。只需进入 **Administration** > **Cost Management** > **Metrics cost management** > **Adaptive Metrics**，就能更有效地管理指标基数。

更多内容见我们的 [Adaptive Metrics 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt)。

## 识别各团队的可计费指标用量

Grafana Cloud 中的 Billing/Usage dashboard 是了解你指标消费与相关成本的好起点。但虽然这个 dashboard 提供了总可计费序列，却无法下钻查看更细粒度的指标用量分解。

这就是 Usage Attribution Report 登场的地方。这个成本管理特性在 Grafana Cloud 中处于公开预览，让你了解哪些团队贡献了你的月度指标成本。报告中会自动获取标签值，按月展示可计费序列的分解。你随后可以基于一个或多个标签对可计费序列分组，以执行以下工作：

- **Chargeback（成本摊派）**：一种常见做法，把账单拆分后反向向团队收取，使每个团队为自己消耗的部分付费 —— 并为之负责。
- **Showback（成本公示）**：与 chargeback 类似，归因成本并共享信息，但并不真正向团队收费。
- **财务分析**：按产品线、客户或区域归因成本，便于成本核算、预算编制与未来成本预测。

作为公开预览的一部分，我们还推出了用于访问 Usage Attribution Report 的 Attribution API。Attribution API 提供以下功能：

- 列出给定实例有哪些可用报告。
- 列出给定实例在指定年份内有哪些可用报告。
- 从给定实例获取报告，其中包含基于所配置标签的可计费用量分解。你可以检索指定月份的报告。

> ### Usage Attribution Report 与 Grafana Cloud 中 Usage group 的区别是什么？
>
> Usage Attribution Report 使用一组标签键提供**可计费序列的月度分解**。Usage Attribution Report 易于配置，且能扩展到支撑数千个下钻值，让你看到构成月度账单的全部用量。
>
> 另一方面，Usage groups 特性基于你定义的特定标签值给出**活跃序列的实时视图**。你可以看到哪些系统在向 Grafana Cloud 发送特定指标，最多支持 100 个不同的组。

Usage Attribution Report 特性目前向 Grafana Cloud Pro 与 Advanced Cloud 用户提供公开预览。请联系你的 CSM 或[客户支持](https://grafana.com/contact/?pg=blog&plcmt=body-txt)以开始使用并配置 Usage Attribution Reports。我们欢迎你反馈它如何支撑你的成本管理需求，以及在我们推进 GA 过程中如何改进它。

想进一步了解 Usage Attribution Report，请查看我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/generate-usage-attribution-report/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana Cloud 中的成本管理

观看 [ObservabilityCON 2023 开幕主题演讲](https://grafana.com/about/events/observabilitycon/2023/keynote/?pg=blog&plcmt=body-txt)，进一步了解 Grafana Cloud 中的成本管理。你也可以点播观看 ObservabilityCON 议程「[用 Grafana Cloud 管理不断上升的指标与日志成本](https://grafana.com/about/events/observabilitycon/2023/manage-metrics-logging-costs-with-grafana-cloud/?pg=blog&plcmt=body-txt)」。

下图示意成本管理中心里三个工具各自的定位：

```
  ┌───────────────────────────────────────────────────────────┐
  │  Grafana Cloud → Administration → Cost Management          │
  │                                                           │
  │  ┌─────────────────────┐  ┌────────────────────────────┐  │
  │  │ Logs cost management │  │ Metrics cost management    │  │
  │  │                     │  │                            │  │
  │  │ Log Volume Explorer │  │ Adaptive Metrics           │  │
  │  │ （公开预览）         │  │ （GA）                      │  │
  │  │ 按标签组合下钻       │  │ 聚合掉未使用指标            │  │
  │  │ 估算日志量来源       │  │ 降基数 → 降账单             │  │
  │  │                     │  │                            │  │
  │  │                     │  │ Usage Attribution Report   │  │
  │  │                     │  │ （公开预览，Pro/Advanced）   │  │
  │  │                     │  │ 按标签键拆分月度可计费序列   │  │
  │  │                     │  │ → chargeback / showback     │  │
  │  │                     │  │                            │  │
  │  │                     │  │ Usage groups（实时，≤100 组）│  │
  │  └─────────────────────┘  └────────────────────────────┘  │
  └───────────────────────────────────────────────────────────┘
```

同一页面上并列的是「查来源」（日志）与「降总量 / 摊成本」（指标）两类动作，它们回答的是不同问题。

> 💡 **译注**：基数（cardinality）指标签组合的唯一取值数量。一个 `http_request_duration` 若带 `path`、`user_id`、`pod` 三个标签，取值数相乘后可能达到百万级序列，存储与查询成本都随序列数线性增长。Adaptive Metrics 的「聚合」本质是聚合掉某些标签（如把 `pod` 去掉、只按 `path` 保留），从而用更少的序列表达同样的趋势。

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- 过去 12 个月里，我们一直在研究不同方案，帮用户更好地理解并管理自己的可观测性栈，更不用说随规模扩张而来的账单
- 现在你能看到，过去七天里 cartservice 占了约 2GB —— 是到目前为止最大的日志发送者
- 在最近对我们用户环境的一次分析中，我们看到大约 20% 到 50% 生成的指标从未被使用，但用户仍在为它们付费

**行文脉络**

- 找出高日志量的来源
- 一键管理指标基数
- 识别各团队的可计费指标用量
- 进一步了解 Grafana Cloud 中的成本管理

*（本段由正文结构与核心要点自动整理。）*
