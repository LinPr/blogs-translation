# 宣布 Grafana Cloud 的 Application Observability，原生支持 OpenTelemetry 与 Prometheus

> 原文标题：Announcing Application Observability in Grafana Cloud, with native support for OpenTelemetry and Prometheus
> 原文链接：https://grafana.com/blog/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/
> 发布日期：2023-11-15

---


## 核心要点

- 该应用由 14 个以上微服务组成，它们通过 gRPC 与 HTTP 互相通信
- %3Aquality(90)%2F&w=3840&q=75)
- 这里你能看到 oteldemo.CartService/EmptyCart 操作同时经历了错误与 P99 延迟升高
- 1. 如果尚未启用 Grafana Cloud 指标生成，请先选择开启
- 2. 用 OpenTelemetry 给你的应用插桩

## 导读

Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 管日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 管可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标）为监控应用性能提供了自由与灵活性。但我们也从许多用户与客户那里听到：你们需要一个能更简单、更快速上手应用监控的方案。（全文分 3 个小节展开。）

---

在 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 的开幕主题演讲中，我们[宣布](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text)我们正在交付的正是这样的东西：我们扩展了 Grafana Cloud 的能力，纳入 Application Observability —— 一个开箱即用的方案，用来缩短 MTTR（平均解决时间）并提升应用的可靠性。

[Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 现已面向所有 Grafana Cloud 用户正式可用，包括我们慷慨的[永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)用户 —— 它在 Grafana LGTM 栈之上提供了经过精心编排的体验，配有预配置的 dashboard 与工作流，让实施应用监控更简单、更快速。你还能设置告警与 SLO、检测异常、定位根因。

现在，随着 Application Observability 加入全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 平台，用户可以把可观测性栈延伸开来，在前端、应用与基础设施各层之间关联指标、日志与 trace —— 全部集中在一个地方。

%3Aquality(90)%2F&w=3840&q=75)

## 原生支持 OpenTelemetry 与 Prometheus 的 Application Observability

作为 OpenTelemetry 开源社区的[积极参与者](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)以及 Prometheus 项目的[第一大企业贡献者](https://prometheus.devstats.cncf.io/d/4/company-statistics-by-repository-group?orgId=1&var-period=y&var-metric=contributions&var-repogroup_name=All&var-companies=All)，Grafana Labs 致力于改善 OpenTelemetry 与 Prometheus 的互操作性。

这就是我们构建原生支持 OpenTelemetry 与 Prometheus 两者的 Application Observability 的原因 —— 给你按需组合 OpenTelemetry 与 Prometheus 插桩的灵活性。（我们推荐使用 [OpenTelemetry 自动插桩 agent 和/或 SDK](https://opentelemetry.io/docs/instrumentation/) 来给应用插桩，我们为 [Java](https://github.com/grafana/grafana-opentelemetry-java/) 和 [.NET](https://github.com/grafana/grafana-opentelemetry-dotnet/) 提供了易用的发行版。）

Grafana Cloud 中的 Application Observability 还允许你使用基于 PromQL 的查询语言，如 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text) 与 [TraceQL](https://grafana.com/blog/2023/02/07/get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text) 来解释你的数据 —— 即使数据是以 OpenTelemetry 格式摄入的。

凭借对这些开放标准的支持，Application Observability 让你可以自由使用最适合你可观测性栈的工具与平台，而没有供应商锁定，也不依赖专有的自动插桩。

下图展示了我们为 Application Observability [推荐的架构](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/architecture/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

## Grafana Cloud Application Observability 如何与 OpenTelemetry 协作

我们来实际走一遍 Application Observability 的使用。

[OpenTelemetry 社区 Demo](https://github.com/open-telemetry/opentelemetry-demo)模拟一家销售天文设备的电商商店。该应用由 14 个以上微服务组成，它们通过 gRPC 与 HTTP 互相通信。这些微服务用不同编程语言编写，并用 OpenTelemetry 插桩。

下图展示了数据流与所使用的编程语言。

设想你收到来自 Grafana Cloud Application Observability 的告警，指出业务关键的 cart 服务错误率升高。跟随告警消息，你会被无缝引导到 [Service Inventory](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/inventory/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text) 页面，它提供开箱即用的自顶向下视图，展示所有服务的聚合 RED（请求速率、错误、耗时）指标，包括有问题的 cart 服务。

%3Aquality(90)%2F&w=3840&q=75)

为了更好地感受这个电商应用的架构与 cart 服务在其中的角色，你打开 [Service Map](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/map/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text) 视图，它呈现服务及其活动的动态可视化。

%3Aquality(90)%2F&w=3840&q=75)

在确认 cart 服务正经历异常错误率后，你决定仔细看看它，找出可能发生了什么。下钻到 cart 服务后，你会看到多个标签页：**Overview**、**Traces**、**Logs**、**Service Map**、**.NET**、**Alerts**。这些信号在幕后已被关联，并被限定在 cart 服务范围内，以便为每一类信号保留上下文、方便你排查。

%3Aquality(90)%2F&w=3840&q=75)

[Service Overview](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/service/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text) 页面展示 cart 服务的详细 RED 指标，以及可能造成性能不佳的上游与下游服务的指标。耗时分布图帮你更直观地看清有多大比例的终端用户体验缓慢。服务名旁边会自动显示一组技术图标，包括 .NET 图标（表示编程语言）、Kubernetes 图标（表示该服务使用了 Kubernetes）、Cloud 图标（表示该服务部署在云环境）。由于 Application Observability 会替你自动关联应用与基础设施遥测，你可以 hover Kubernetes 图标查看环境标签，并跳转到 Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

Service Overview 里的 Operations panel 给出 cart 服务上所执行具体操作的更细粒度 RED 指标。这里你能看到 `oteldemo.CartService/EmptyCart` 操作同时经历了错误与 P99 延迟升高。

%3Aquality(90)%2F&w=3840&q=75)

点进 `oteldemo.CartService/EmptyCart` 操作并打开头部的 **Traces** 标签页，你就能立刻检查与该操作关联的分布式 trace，弄清可能是什么导致了问题。

接着你把 trace 列表过滤为仅包含错误的那些，并选择最长的一条来调查。由于这条分布式 trace 在 checkout 与 cart 服务中都包含若干错误 span，你展开 `CartService/EmptyCart` span 查看更详细的信息。

在分布式 trace 的 span 视图里，你会看到大量有用元数据，包括 **Span Attributes**、**Resource Attributes** 与 **Events**。检查 **Events** 部分，你发现这次具体调用无法连接到 Redis。

%3Aquality(90)%2F&w=3840&q=75)

要验证这一点并看到导致失败的事件序列，你只需点击 **Logs for this span** 图标，查看与该 span 关联的日志。在日志中看到同样的错误消息，确认了你的应用确实在与 Redis 建立连接时出了问题。既然导致应用错误率升高的根因已经定位，你就可以与团队一起快速解决它，避免对客户与收入造成负面影响。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

## 上手 Grafana Cloud Application Observability

Application Observability 现已面向所有 Grafana Cloud 用户正式可用，包括我们慷慨的永久免费套餐用户。

**如何配置 Application Observability**

1. 如果尚未启用 Grafana Cloud 指标生成，请先选择开启。
2. 用 OpenTelemetry 给你的应用插桩。
3. 使用带 OpenTelemetry（OTLP）集成的 Grafana Agent（推荐）或 OpenTelemetry Collector，把遥测数据发送到 Grafana Cloud。

完整的实施细节与最佳实践，请见我们的 [Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus&plcmt=in-text)。

下图示意推荐的接入架构：

```
  ┌──────────────────────────────────────────────────────────┐
  │  应用（14+ 微服务，多语言）                                │
  │  用 OpenTelemetry SDK / 自动插桩 agent 埋点                │
  │  gRPC / HTTP 互调                                         │
  └──────────────────────┬───────────────────────────────────┘
                         │ OTLP
                         ▼
  ┌──────────────────────────────────────────────────────────┐
  │  Grafana Agent（OTLP 集成，推荐）                          │
  │  或 OpenTelemetry Collector                               │
  └──────────────────────┬───────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
  ┌───────────┐   ┌────────────┐   ┌────────────┐
  │ Tempo     │   │ Loki       │   │ Mimir      │
  │ traces    │   │ logs       │   │ metrics    │
  └─────┬─────┘   └─────┬──────┘   └─────┬──────┘
        └────────────────┼────────────────┘
                         ▼
  ┌──────────────────────────────────────────────────────────┐
  │  Application Observability（Grafana Cloud）               │
  │   ├─ Service Inventory：全部服务的 RED 聚合                │
  │   ├─ Service Map：服务拓扑与活动                           │
  │   ├─ Service Overview：RED + 上下游 + 耗时分布             │
  │   ├─ Operations：按操作粒度的 RED                          │
  │   ├─ Traces：span attributes / events / 错误定位           │
  │   └─ Logs：一键「Logs for this span」关联日志               │
  └──────────────────────────────────────────────────────────┘
```

三个后端各自存一种信号，Application Observability 在其上把同一服务的 signal 按服务名与 span 关联起来，这才让「从告警一路点到日志」成为可能。

> 💡 **译注**：RED 方法指 Request rate（请求速率）、Error rate（错误率）、Duration（耗时）三个维度，适合面向请求的服务；与之相对的 USE 方法（Utilization、Saturation、Errors）更适合资源类对象。Service Inventory 用 RED 做顶层聚合，正是因为它的视角是「服务在处理请求时表现如何」。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们最近为慷慨的永久免费套餐新增了特性，包括三个用户可访问全部 Enterprise 插件。此外各种场景都有对应方案。[今天就来注册免费账号！](https://grafana.com/auth/sign-up/create-user?pg=blog-application-observability-ga&plcmt=in-txt)*

---

## 总结

**关键结论**

- 该应用由 14 个以上微服务组成，它们通过 gRPC 与 HTTP 互相通信
- %3Aquality(90)%2F&w=3840&q=75)
- 这里你能看到 oteldemo.CartService/EmptyCart 操作同时经历了错误与 P99 延迟升高

**行文脉络**

- 原生支持 OpenTelemetry 与 Prometheus 的 Application Observability
- Grafana Cloud Application Observability 如何与 OpenTelemetry 协作
- 上手 Grafana Cloud Application Observability

*（本段由正文结构与核心要点自动整理。）*
