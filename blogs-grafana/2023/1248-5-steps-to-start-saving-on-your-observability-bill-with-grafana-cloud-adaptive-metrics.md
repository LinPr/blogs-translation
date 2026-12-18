# 用 Grafana Cloud Adaptive Metrics 开始省下可观测性账单的 5 个步骤

> 原文标题：5 steps to start saving on your observability bill with Grafana Cloud Adaptive Metrics
> 原文链接：https://grafana.com/blog/5-steps-to-start-saving-on-your-observability-bill-with-grafana-cloud-adaptive-metrics/
> 发布日期：2023-07-27

---


## 核心要点

- 事实上，自我们 5 月推出 Adaptive Metrics 以来，一些早期采用者已经能够砍掉多达 25% 的时间序列，在此过程中省下了数万美元
- 在我的环境中应用这些推荐后，我看到总活跃序列从 332,000 断崖式下降到 172,000——不到一小时内整体活跃序列减少了 50%
- 这不奇怪——我们最近对用户环境的分析表明，生成的指标中有 20% 到 50% 从未被使用，但用户仍然在为它们付费
- 更新：截至 8 月 25 日，Adaptive Metrics 也已在 Cloud Free 层级账户中默认可用。\
- 自 Adaptive Metrics 公开预览版发布以来，你们告诉我们：CLI 与 API 提供了很好的结果与可观的效果，但如果能把工作流程可视化，体验会更好

## 导读

在可观测性领域，似乎人人都在讨论如何降低成本、控制 [Prometheus 指标的爆炸式增长](https://grafana.com/blog/2022/10/20/how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes/?pg=blog&plcmt=body-txt)。这不奇怪——我们最近对用户环境的分析表明，**生成的指标中有 20% 到 50% 从未被使用**，但用户仍然在为它们付费。（全文分 2 个小节展开。）

---

我们对这个问题的答案是 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)——Grafana Cloud 中的一项指标管理与基数优化功能，它通过聚合来消除[未使用与部分使用的指标](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)。有了 Adaptive Metrics，你只为**你使用的**指标付费，而不是为开发团队生成的指标付费。事实上，自我们 5 月推出 Adaptive Metrics 以来，一些早期采用者已经能够砍掉多达 25% 的时间序列，在此过程中省下了数万美元。

现在我们让发现潜在节省变得更简单了：全新的 UX 引入了新的工作流程，用于查看你定制的[推荐（recommendations）](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#recommendations-service)与[聚合（aggregations）](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#aggregations-service)。本文中，我们会重点介绍这些新变化，然后演示如何在你自己的可观测性技术栈上使用它们。

### Adaptive Metrics 现在有了新的 UI

自 Adaptive Metrics 公开预览版发布以来，你们告诉我们：CLI 与 API 提供了很好的结果与可观的效果，但如果能把工作流程可视化，体验会更好。我们同意，于是创建了 Adaptive Metrics UI，它在 Grafana Cloud 的所有层级（Free、Pro 与 Advanced）中都可用。

新的 UI 让创建聚合规则的过程可见、透明。Adaptive Metrics 不再只是一项后端能力。现在你可以直接在 Grafana UI 中可视化并下载当前的规则与推荐。

## 如何用 Adaptive Metrics 降低 Prometheus 基数

为了说明新 UI 如何让上手 Adaptive Metrics 更简单，下面逐步拆解一位 Grafana Cloud 管理员如何使用它来减少时间序列（以及可观测性账单）。

### 第 1 步：导航到 Adaptive Metrics 插件

Adaptive Metrics 插件可以在 **Apps** 下找到。你也可以在导航栏中搜索 **Adaptive Metrics** 到达那里。

### 第 2 步：从推荐开始

**Recommendations** 标签页是你使用 Adaptive Metrics 的起点。进入该标签页，查看[推荐的聚合规则](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#aggregations-service:~:text=recommended_action%20denotes%20the%20recommended%20change%20from%20your%20current%20rules.%20Valid%20values%20are%20add%2C%20keep%2C%20remove%2C%20and%20update.)。推荐按规模排序，从最上面时间序列削减最多的，到最下面削减最少的。

如上所示，我们看到一条为指标 `promtail_log_entries_bytes_bucket` 添加聚合规则的建议。如果我们想看到某条建议的更多细节，可以展开该行。

展开该行后，会显示一些额外信息。我们仔细看看上面的截图中橙色框里的内容。

- **推荐信息（Recommendation information）：** 对这个指标，建议是应用 `sum:counter` 聚合函数，它会丢掉 "path" 标签，并带来约 8,500 个活跃序列的削减。
- **指标统计（Metric stats）：** 注意这个指标当前没有被任何告警与 recording rule、仪表盘或查询使用。这使它成为聚合的绝佳候选。

> 💡 **译注**：理解「聚合为什么能省钱」，关键在于**活跃序列（active series）** 是按「指标名 + 全部标签组合」计数的。任何标签的不同取值都会裂出一条新序列：
>
> ```
>   promtail_log_entries_bytes_bucket{path="/var/log/syslog",  ...}  ─┐
>   promtail_log_entries_bytes_bucket{path="/var/log/auth.log",...}  ─┤
>   promtail_log_entries_bytes_bucket{path="/var/log/nginx/a.log",..}─┤ 每台机器
>   promtail_log_entries_bytes_bucket{path="/var/log/nginx/b.log",..}─┘ × 每个路径
>                                                                   
>   → 路径数量 × 主机数量 = 序列数量（这就是基数爆炸）
>
>   应用 sum:counter 聚合（丢掉 path 标签）后：
>   promtail_log_entries_bytes_bucket{instance="h1", ...}  ← 一个主机只剩一条
> ```
>
> `sum` 是求和、`:counter` 表示「这是单调递增的计数器，聚合时保持 counter 语义」。但**丢掉标签是不可逆的**：聚合之后你再也无法按 `path` 拆分查询。所以文中那句「没有被任何告警、仪表盘、查询使用」才是判断能否聚合的唯一硬标准——不是「看起来不重要」，而是「确实没人按这个维度查」。这也解释了为什么推荐功能要先扫描使用情况，再给出建议。

### 第 3 步：复制或下载推荐，并通过 CLI / API 应用

在插件内你有两种方式以 JSON 格式生成推荐：

1. **下载全部推荐。** 点击 **download** 按钮，会下载一个包含你当前所有推荐的 recommendations.json 文件。如果你当前已经应用了任何规则，它们也会包含在文件里。在这个例子里，我是通过下载文件来应用全部推荐。
2. **复制单条规则。** 如果你想要更精准的做法，点击 **Copy rule JSON** 按钮，它会把单条规则直接复制到剪贴板。

从那里，你可以通过 CLI 或 API 应用你的推荐。如果你是第一次设置推荐，请到我们的文档页面，按 [CLI 工作流](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#cli-workflow)或 [API 工作流](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#adaptive-metrics-api)的说明应用推荐。我个人更偏好 API，因为我觉得用一条简单的 bash 命令就能应用规则。

### 第 4 步：在 Current rules 标签页验证已应用的规则

通过 CLI 或 API 应用规则后，导航到 **Current rules**。

如你所见，所有规则现在都出现在 **Current rules** 下。规则会在提交后几分钟内完全激活并生效。

### 第 5 步：在计费仪表盘中查看节省

到 Billing/Usage 仪表盘下的 **Metrics Instance Stats**，查看你刚应用的 adaptive metrics 规则带来的影响。

在我的环境中应用这些推荐后，我看到总活跃序列从 332,000 断崖式下降到 172,000——不到一小时内整体活跃序列减少了 50%。

```
  应用前                                    应用后
  ┌────────────────────────────────┐        ┌────────────────────────────────┐
  │ 活跃序列 332,000               │        │ 活跃序列 172,000               │
  │ ██████████████████████████████ │        │ ███████████████                │
  │ ██████████████████████████████ │        │ ███████████████                │
  │ ██████████████████████████████ │        │ ███████████████                │
  └────────────────────────────────┘        └────────────────────────────────┘
                    │                                     ▲
                    └────── 应用聚合规则（< 1 小时）───────┘
                                    减少 160,000 = 48%

  代价：被丢弃的标签维度再也无法用于查询与拆分，
        所以只对「确认无人使用」的指标这么做。
```

## Adaptive Metrics 的未来

Adaptive Metrics 现在对所有 Grafana Cloud Pro 与 Cloud Advanced 用户自动可用，且不额外收费，我们等不及想看到更多组织如何使用它。我们已经收到一些有价值的反馈——秉承 Grafana Labs 的一贯风格，这些反馈持续影响着我们的路线图。以下是我们正在做的一部分功能：

- Cloud Free 层级很快也会在其账户中默认启用 Adaptive Metrics。

  - 更新：截至 8 月 25 日，Adaptive Metrics 也已在 Cloud Free 层级账户中默认可用。\*
- 直接在 Adaptive Metrics UI 中应用与移除推荐和当前规则。
- 更强大的搜索与筛选能力，用于识别指标。
- 轻松识别并应用针对未使用指标的聚合规则。
- 自动应用推荐。

最后，如果你想提供反馈，或者对 Adaptive Metrics 有功能需求，请告诉我们！在 Grafana 社区论坛的 [Grafana Cloud 版块](https://community.grafana.com/c/grafanacloud/34?pg=blog&plcmt=body-txt)留下问题或评论。

*Grafana Cloud 是开始使用指标、日志、追踪与仪表盘最简便的方式。我们提供慷慨的永久免费额度以及适配各种场景的付费计划。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 事实上，自我们 5 月推出 Adaptive Metrics 以来，一些早期采用者已经能够砍掉多达 25% 的时间序列，在此过程中省下了数万美元
- 在我的环境中应用这些推荐后，我看到总活跃序列从 332,000 断崖式下降到 172,000——不到一小时内整体活跃序列减少了 50%
- 这不奇怪——我们最近对用户环境的分析表明，生成的指标中有 20% 到 50% 从未被使用，但用户仍然在为它们付费

**行文脉络**

- 如何用 Adaptive Metrics 降低 Prometheus 基数
- Adaptive Metrics 的未来

*（本段由正文结构与核心要点自动整理。）*
