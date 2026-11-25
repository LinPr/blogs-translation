# 用 Grafana Alloy 更省事地采集 Azure 指标

> 原文标题：Use Grafana Alloy to collect Azure metrics with less hassle
> 原文链接：https://grafana.com/blog/use-grafana-alloy-to-collect-azure-metrics-with-less-hassle/
> 发布日期：2024-05-09

---


## 核心要点

- 2. Azure Monitor API 的速率限制并不高，很容易遇到错误，导致你无法采集到全部指标数据
- 1. 在订阅（subscription）级别采集 Microsoft Azure 指标 2. 在单个配置中定义你需要的所有 dimension
- 1. Azure 订阅中的资源数量会大幅增加采集指标数据所需的时间
- 这让你可以运行单个或集群化的 Alloy 部署，并有可能把 API 调用次数从数千次降到不足 100 次
- 1. 如果配置中存在 resource_graph_query_filter，删除它

## 导读

你是否在用 [Azure metrics exporter](https://grafana.com/docs/alloy/latest/reference/components/prometheus.exporter.azure/?pg=blog&plcmt=body-txt) 把遥测数据发送到 Grafana Cloud？你是否被为了避免被限流（rate limit）所必需的配置量与复杂度压得喘不过气？（全文分 3 个小节展开。）

---

那么，你是否知道，借助 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)——我们对 OpenTelemetry Collector 的发行版，内置 Prometheus 管道并支持指标、日志、trace 与 profile——你现在可以：

1. 在订阅（subscription）级别采集 Microsoft Azure 指标
2. 在单个配置中定义你需要的所有 dimension

让我们看看这两个特性如何降低 Alloy 配置的复杂度。

## 订阅级指标

Azure 提供了多种用于采集指标的 API。在订阅级指标出现之前，Alloy 是逐个资源地从 Azure 采集指标，流程如下：

```
  ┌──────────────────────────────┐
  │   Azure Resource Graph       │
  │   (查询资源列表)             │
  └──────────────┬───────────────┘
                 │ 返回资源清单
                 ▼
  ┌──────────────────────────────┐
  │  对每个资源逐个调用          │
  │  Azure Monitor API           │
  │  资源 1 → 请求               │
  │  资源 2 → 请求               │
  │  ...                         │
  │  资源 N → 请求 (N 次调用)    │
  └──────────────┬───────────────┘
                 ▼
  ┌──────────────────────────────┐
  │   Alloy → Grafana Cloud      │
  └──────────────────────────────┘
```

这种做法有几个缺点：

1. Azure 订阅中的资源数量会大幅增加采集指标数据所需的时间。
2. Azure Monitor API 的[速率限制](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/request-limits-and-throttling#subscription-and-tenant-limits)并不高，很容易遇到错误，导致你无法采集到全部指标数据。

针对这些问题曾有一些变通办法：运行多个 Alloy 部署、各自使用不同的 service principal，每个都能获得自己的资源配额。最终看起来会像这样：

```
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ Alloy 部署 1 │   │ Alloy 部署 2 │   │ Alloy 部署 3 │
  │ SP-A 配额    │   │ SP-B 配额    │   │ SP-C 配额    │
  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
         │ 资源子集 1       │ 资源子集 2       │ 资源子集 3
         └──────────────────┴──────────────────┘
                            ▼
                   Grafana Cloud

  问题：多个独立部署无法使用 Alloy 集群能力
```

结果就是，你不得不管理多个彼此独立的 Alloy 部署，而它们无法利用 [Alloy clustering](https://grafana.com/docs/alloy/latest/concepts/clustering/?pg=blog&plcmt=body-txt)。

集群（clustering）让一组 Alloy 部署协同工作以保证高可用。这构建出一个可水平扩展、资源与运维开销都极小的系统，确保你至关重要的 Azure 指标始终可用。

使用订阅级指标特性，你可以用单次 API 调用采集某个区域内所有相关资源的数据。这让你可以运行单个或集群化的 Alloy 部署，并有可能把 API 调用次数从数千次降到不足 100 次。

```
  ┌──────────────────────────────┐
  │   订阅级指标 (按 region)     │
  │   一次 API 调用 → 全 region  │
  └──────────────┬───────────────┘
                 ▼
  ┌──────────────────────────────┐
  │  Alloy (单实例 或 集群)      │
  │  ·高可用 ·水平扩展           │
  └──────────────┬───────────────┘
                 ▼
  ┌──────────────────────────────┐
  │   Grafana Cloud              │
  └──────────────────────────────┘
```

启用这个特性只需修改指标配置：

1. 如果配置中存在 `resource_graph_query_filter`，删除它。
2. 加入一个 `regions` 键，包含你希望为该配置拉取的所有 region。

就这样！

> **注意：** 该 exporter 支持 Azure Monitor 能采集的所有指标，但订阅级指标特性并不适用于所有 Azure 资源类型。如果某个资源类型不被支持，你仍可使用默认的 Azure Resource Graph 来可视化你的数据。更多信息请参阅[文档](https://grafana.com/docs/agent/latest/static/configuration/integrations/azure-exporter-config/?pg=blog&plcmt=body-txt#list-of-supported-services-and-metrics)。

## 单个配置容纳所有 dimension

Azure 服务通过一组 dimension 暴露其指标。每个指标的 dimension 集合可能不同。如果我们看一个 Azure Blob Storage 指标的示例，会发现这些指标并没有彼此重叠的 dimension 集合。

```
  指标                    所需 dimension
  ┌──────────────────┬────────────────────────────────────┐
  │ Availability     │ ApiName, Authentication,           │
  │                  │ GeoType, Tier                      │
  ├──────────────────┼────────────────────────────────────┤
  │ BlobCapacity     │ BlobType, Tier                     │
  │ BlobCount        │                                    │
  │ BlobProvisioned  │                                    │
  │ Size             │                                    │
  ├──────────────────┼────────────────────────────────────┤
  │ ContainerCount   │ (无)                               │
  └──────────────────┴────────────────────────────────────┘

  → 三个指标组、三套 dimension = 曾经的 3 份配置
```

如果你想采集所有这些指标（包含 dimension），就需要三份彼此独立的配置，每份使用不同的 dimension。这管理起来极其复杂，而且你每增加一份配置，就会带来更多 API 调用，从而提高被限流的可能性。但现在，你可以在单个配置里完成这一切。这样你就能从这种写法：

```hcl
prometheus.exporter.azure "integrations_azure_exporter_1" {
    subscriptions = ["asdf1234"]
    resource_type = "Microsoft.Storage/storageAccounts/blobServices"
    resource_graph_query_filter = "where location == \"westeurope\""
    metrics = [
        "Availability",
    ]
    included_dimensions = [
"ApiName",
"Authentication",
"GeoType",
"Tier",
    ]
    timespan = "PT1H"
}

prometheus.exporter.azure "integrations_azure_exporter_2" {
    subscriptions = ["asdf1234"]
    resource_type = "Microsoft.Storage/storageAccounts/blobServices"
    resource_graph_query_filter = "where location == \"westeurope\""
    metrics = [
        "BlobCapacity",
        "BlobCount",
        "BlobProvisionedSize",
    ]
    included_dimensions = [
        "BlobType",
        "Tier",
    ]
    timespan = "PT1H"
}

prometheus.exporter.azure "integrations_azure_exporter_3" {
    subscriptions = ["asdf1234"]
    resource_type = "Microsoft.Storage/storageAccounts/blobServices"
    resource_graph_query_filter = "where location == \"westeurope\""
    metrics = [
        "ContainerCount",
    ]
    timespan = "PT1H"
}
```

变成这种写法：

```hcl
prometheus.exporter.azure "integrations_azure_exporter" {
    subscriptions = ["asdf1234"]
    resource_type = "Microsoft.Storage/storageAccounts/blobServices"
    regions = [
        "westeurope"
    ]
    metrics = [
        "Availability",
        "BlobCapacity",
        "BlobCount",
        "BlobProvisionedSize",
        "ContainerCount",
    ]
    included_dimensions = [
        "ApiName",
        "Authentication",
        "BlobType",
        "GeoType",
        "Tier",
    ]
    timespan = "PT1H"
}
```

## 现在与未来，我们都与你同在

无论你处在[可观测性之旅](https://grafana.com/blog/2024/01/29/how-to-improve-your-observability-strategy-introducing-the-observability-journey-maturity-model/?pg=use-grafana-alloy-to-collect-azure-metrics-with-less-hassle&plcmt=in-text)的哪个阶段，Grafana Labs 都与你同在。Alloy 中的这些新特性应当能显著降低观测你在 Azure 上运行的工作负载的复杂度。

如果你有任何问题或功能需求，请随时提交支持工单或联系你的 Grafana Labs 代表。我们很乐意听到你的声音，因为这只是我们帮助解决你 Azure 可观测性需求计划的一部分，敬请期待今年晚些时候的更多进展！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Azure 的 dimension 类似 Prometheus 的 label。过去要求「同一份配置里的指标必须共享同一套 dimension」，于是不同 dimension 组合的指标只能拆成多份配置、各自发请求；新版本允许一份配置里合并多组指标并取 dimension 并集，未提供的维度留空，从而把请求数从「按指标组」收敛到「按 region」。这也是为什么 `regions` 取代了 `resource_graph_query_filter`——region 才是新的批量维度。

---

## 总结

**关键结论**

- 2. Azure Monitor API 的速率限制并不高，很容易遇到错误，导致你无法采集到全部指标数据
- 1. 在订阅（subscription）级别采集 Microsoft Azure 指标 2. 在单个配置中定义你需要的所有 dimension
- 1. Azure 订阅中的资源数量会大幅增加采集指标数据所需的时间

**行文脉络**

- 订阅级指标
- 单个配置容纳所有 dimension
- 现在与未来，我们都与你同在

*（本段由正文结构与核心要点自动整理。）*
