# 把 Microsoft Azure 的指标与日志接入 Grafana Cloud——无需 Alloy

> 原文标题：Bring your Microsoft Azure metrics and logs to Grafana Cloud—no Alloy required
> 原文链接：https://grafana.com/blog/bring-your-microsoft-azure-metrics-and-logs-to-grafana-cloud-no-alloy-required/
> 发布日期：2025-04-09

---


## 核心要点

- 这需要 500 多行 Alloy 配置，但之后该方案就借助我们的服务发现与开箱即用体验亮了起来
- 所以，如果你准备替换那份描述了每个要采集 Azure 指标、笨重难管的 Alloy 配置，用不到 10 行 Terraform 代码就能做到
- Batch API，从而消除了可能导致你无法正确观测 Azure 环境的限流（rate limiting）错误
- 为我们的 Azure Logs function 增加 OpenTelemetry 支持，从而能把日志投递到非 Loki 后端
- 它们旨在提供低摩擦的上手体验，让你立刻就能开始观测 Azure 环境

## 导读

Grafana Alloy 是我们对 OpenTelemetry Collector 的发行版，原生支持 Prometheus，很适合各种需求，包括把 Microsoft Azure 的指标与日志发送到 Grafana Cloud。尽管在 Grafana Labs 我们非常喜欢 Alloy，但说实话，为了观测你的 Azure 环境所需的 Alloy 配置量实在太多了：（全文分 3 个小节展开。）

---

在这个例子里，我们用 Alloy 的 [`prometheus.exporter.azure`](https://grafana.com/docs/alloy/latest/reference/components/prometheus/prometheus.exporter.azure/?pg=bring-your-microsoft-azure-metrics-and-logs-to-grafana-cloud-no-alloy-required&plcmt=in-text) 与 [`loki.source.azure_event_hubs`](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.azure_event_hubs/?pg=bring-your-microsoft-azure-metrics-and-logs-to-grafana-cloud-no-alloy-required&plcmt=in-text) 组件把多个 Azure 服务接入 Grafana Cloud 中的 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=blog&plcmt=body-txt) 方案。这需要 500 多行 Alloy 配置，但之后该方案就借助我们的服务发现与开箱即用体验亮了起来。

现在，借助我们面向 Azure 指标与日志的新 serverless 特性，你可以获得同样的结果以及更多。它们旨在提供低摩擦的上手体验，让你立刻就能开始观测 Azure 环境。除此之外，我们还提供一些从 Azure Monitor 无法开箱获得洞察，帮你确保 Azure Virtual Network 里的 IP 地址永远不够用时能被发现，并在你需要扩展 Azure Event Hubs 时提醒你。

下面我们深入看看它是怎么工作的。

## 如何使用 serverless 特性采集 Azure 指标

在发布新 serverless 特性之前，标准的 Alloy 方案会使用 Azure Resource Graph API 来识别要采集指标的资源。识别出资源后，Alloy 会用 Azure Monitor API 收集指标数据，然后把这些数据写入 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)。下图有助于说明这个流程。

![](https://grafana.com/media/blog/2025/04/azure-serverless/azure-serverless-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

但现在你可以不用 Alloy，让 Grafana Cloud 替你运行！

作为开发 serverless 特性的一部分，我们构建了一个全新的 Azure Prometheus exporter。构建新 exporter 让我们得以对 Alloy 当前使用的 Azure exporter 做出一些重大改进。以下是几个主要改进：

- 我们使用 [Azure Monitor Metrics Batch API](https://learn.microsoft.com/en-us/rest/api/monitor/metrics-batch/batch?view=rest-monitor-2023-10-01&tabs=HTTP)，从而消除了可能导致你无法正确观测 Azure 环境的限流（rate limiting）错误
- 你不需要告诉我们要采集哪些资源类型与指标，我们会自动发现全部：

  - 用 Azure Resource Graph 发现所有可用的 Azure 订阅与资源类型
  - 然后用 Azure Monitor 列出这些资源的可用指标并开始拉取
- 我们会持续刷新所拉取的内容，使新资源类型与指标能被自动识别——无需修改配置
- 我们用 Azure Resource Graph 生成你无法从 Azure Monitor 获得的宝贵资源指标：

  - Virtual Networks 指标，让你知道何时可能用完地址：

    - 总 peering 数与已连接 peer 数
    - Virtual Network 的可用 IP 地址
    - 子网总数
    - 某子网的已分配与可用 IP 地址数
    - Event Hubs 指标，让你知道何时该扩容：
  - event hub 的层级

    - basic 与 standard 层级当前的吞吐单元
    - 启用 auto inflate 时的最大吞吐单元
    - premium 层级的处理单元

最终流程与你自行运行 Alloy 大体相同，只是全部发生在 Grafana Cloud 中。你不需要搭建或管理任何额外基础设施。

![](https://grafana.com/media/blog/2025/04/azure-serverless/azure-serverless-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

如果你还想继续自己用 Alloy 管理 Azure 指标，别担心，我们不会忘了你。我们计划用新的 exporter 替换 Alloy 的 Azure exporter，并将其开源。这样你就能挑选最适合自己的方式：serverless、Alloy，或自己运行 exporter。

该 serverless 特性支持 Azure Monitor 中所有可用的资源类型，你可以在我们的[支持的资源类型](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/collect-azure-serverless/supported-resource-types/?pg=blog&plcmt=body-txt)页面了解更多。所以，如果你准备替换那份描述了每个要采集 Azure 指标、笨重难管的 Alloy 配置，用不到 10 行 Terraform 代码就能做到：

```
resource "grafana_cloud_provider_azure_credential" "azurecred" {
  provider = grafana.cloud_provider
  stack_id = data.grafana_cloud_stack.current.id
  name     = var.credential_name

  client_id     = azuread_application.grafana_cloud_azure_metrics.client_id
  client_secret = azuread_application_password.grafana_cloud_azure_metrics.value
  tenant_id     = data.azurerm_client_config.grafana_cloud_azure_metrics.tenant_id
}
```

我们的[设置文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/collect-azure-serverless/config-azure-metrics-serverless/?pg=blog&plcmt=body-txt)会引导你走完以代码为中心的流程，让你很快把 Azure 指标接入 Cloud Provider Observability 方案。

![](https://grafana.com/media/blog/2025/04/azure-serverless/azure-serverless-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 如何使用 serverless 特性采集 Azure 日志

我们现在也支持以 serverless 方式把 [Azure 资源日志与活动日志](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/logs-index)导出到 Grafana Cloud。例如，你可以用这项能力，通过应用 [Sigma 规则](https://github.com/SigmaHQ/sigma/tree/master/rules/cloud/azure/activity_logs)来监控 Kubernetes 事件是否存在安全入侵。

![](https://grafana.com/media/blog/2025/04/azure-serverless/azure-serverless-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们提供了一个 [Azure Function](https://github.com/grafana/azure_eventhub_to_loki/)，它订阅一个 event hub 并把所有事件发送到 Loki 端点。这个 function 同样可以作为代码管理，便于快速上手，让你少花时间在配置上、多花时间从日志中获取洞察。更多上手信息请查看[我们的文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/config-azure-logs-azure-function/?pg=blog&plcmt=body-txt)。

此外，你可以配置 [jq](https://jqlang.org/) pipeline 来过滤与预处理事件，从而非常容易地在数据摄取进 Grafana Cloud 之前丢弃你不需要的数据。

## Cloud Provider Observability 的下一步

借助 Cloud Provider Observability 方案，我们支持全部三大云平台：AWS、Azure 与 Google Cloud。这给你统一的体验来管理所有云环境，并简化监控与排障。

团队正在努力加入对 AWS Metrics Streams 的支持，Azure 方面还有更多内容即将到来，包括：

- Cloud Provider 应用中的基于 UI 的配置
- 增加更多 Azure Monitor 中找不到的、有价值的资源生成指标
- 为我们的 Azure Logs function 增加 OpenTelemetry 支持，从而能把日志投递到非 Loki 后端
- 开源我们新的 Azure Metrics exporter，把全部好处带给社区与我们的 Alloy 用户

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图对比了 Alloy 自管与 serverless 两条 Azure 指标采集路径：

```
   ① Alloy 自管（旧路径）                     ② serverless（新路径）
 ┌───────────────────────────┐              ┌───────────────────────────┐
 │ 你的集群里跑 Alloy        │              │  Grafana Cloud 托管       │
 │  ┌─────────────────────┐  │              │  ┌─────────────────────┐  │
 │  │ prometheus.exporter │  │              │  │ 新 Azure Exporter   │  │
 │  │   .azure（500+ 行） │  │              │  │ （0 行，Terraform   │  │
 │  ├─────────────────────┤  │              │  │   10 行授凭证）     │  │
 │  │ loki.source.azure_  │  │              │  ├─────────────────────┤  │
 │  │   event_hubs        │  │              │  │ Azure Function      │  │
 │  └─────────────────────┘  │              │  │ → Loki 端点         │  │
 └───────────┬───────────────┘              └───────────┬───────────────┘
             │                                          │
             ▼                                          ▼
      Azure Resource Graph ──发现资源──┐        Azure Resource Graph
      Azure Monitor API ──拉指标──────┤        Azure Monitor Metrics Batch API
      （易触发限流）                   │        （批量，规避限流）
                                      ▼        + 资源派生指标（VNet IP / EventHub TU）
                              Grafana Cloud Metrics
```

> 💡 **译注**：**Metrics Batch API** 的价值在于"一次请求查多个资源"：Azure Monitor 的普通 metrics 查询是单资源单次调用，订阅里上千个资源就会撞上 ARM 的请求配额（rate limit），表现为 429 与数据断点。Batch API 允许一次请求携带多个 resource ID，因此大幅减少了调用次数，也就消除了此前 Alloy 用户常见的限流问题。

> 💡 **译注**：文中提到的"Azure Resource Graph 生成的正指标"属于一类特殊补充：VNet 的**可用 IP 数**、Event Hubs 的**吞吐单元上限**这类信息并不是 Azure Monitor 的指标（metric），而是资源配置属性（control plane 状态）。把它们计算成指标后，你就能用 PromQL 做"剩余 IP 少于 10% 就告警"这种数据平面式的容量预警，而这在纯 Azure Monitor 里需要另外写 Logic App。

---

## 总结

**关键结论**

- 这需要 500 多行 Alloy 配置，但之后该方案就借助我们的服务发现与开箱即用体验亮了起来
- 所以，如果你准备替换那份描述了每个要采集 Azure 指标、笨重难管的 Alloy 配置，用不到 10 行 Terraform 代码就能做到
- Batch API，从而消除了可能导致你无法正确观测 Azure 环境的限流（rate limiting）错误

**行文脉络**

- 如何使用 serverless 特性采集 Azure 指标
- 如何使用 serverless 特性采集 Azure 日志
- Cloud Provider Observability 的下一步

*（本段由正文结构与核心要点自动整理。）*
