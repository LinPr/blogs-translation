# 使用 OpenTelemetry、Embrace 与 Grafana Cloud 实现移动应用可观测性

> 原文标题：Mobile app observability with OpenTelemetry, Embrace, and Grafana Cloud
> 原文链接：https://grafana.com/blog/mobile-app-observability-with-opentelemetry-embrace-and-grafana-cloud/
> 发布日期：2024-06-12

---


## 核心要点

- 帮助增强 Grafana 体验并支持我们不断增长的社区
- 与 Embrace 扩大合作关系，借助 OpenTelemetry 这类开放标准，把移动可观测性带给我们的用户
- 当时他们为 Grafana 开发了一个插件，让移动团队能直接在 Grafana 仪表盘中可视化与分析实时移动指标
- 端到端可观测性从用户设备一路延伸到组织复杂的云基础设施，让 SRE 与 DevOps 团队全面了解移动应用中的技术故障如何影响最终用户、底层用户体验、业务成果等等
- 随后你就可以在 Grafana Cloud 中，把上下文丰富的移动数据与其他可观测性数据一起可视化，在一处获得更完整的用户体验视图

## 导读

我们很高兴地宣布，与 [Embrace](http://embrace.io) [扩大合作关系](https://www.prnewswire.com/news-releases/embrace-and-grafana-labs-sign-go-to-market-agreement-to-bring-modern-observability-based-on-opentelemetry-to-mobile-apps-302168125.html)，借助 OpenTelemetry 这类开放标准，把移动可观测性带给我们的用户。（全文分 3 个小节展开。）

---

我们与 Embrace 的首次合作是在去年，当时他们[为 Grafana 开发了一个插件](https://grafana.com/blog/2023/02/13/visualize-real-time-mobile-app-data-with-the-embrace-data-source-plugin-for-grafana/?pg=mobile-app-observability-with-opentelemetry-embrace-and-grafana-cloud&plcmt=in-text)，让移动团队能直接在 Grafana 仪表盘中可视化与分析实时移动指标。

最近，Embrace 推出了面向 Grafana Cloud 的新集成，让 Grafana 用户能把 Embrace 的前端移动遥测数据与 Grafana Cloud 中的基础设施、应用性能数据连接起来。结果如何？端到端可观测性从用户设备一路延伸到组织复杂的云基础设施，让 SRE 与 DevOps 团队全面了解移动应用中的技术故障如何影响最终用户、底层用户体验、业务成果等等。

> ## 什么是 Embrace？
>
> [Embrace](https://embrace.io) 提供以用户为中心、基于 OpenTelemetry 的移动应用可观测性方案。通过把移动遥测数据传递给 DevOps 与移动工程团队，Embrace 让移动应用层面的客户影响变得清晰可见。
>
> Embrace 的 [OpenTelemetry SDK](https://github.com/embrace-io) 提供了团队在现代可观测性插桩中想要的透明性、可移植性与可扩展性，而 Embrace 的数据后端与分析平台则有企业级支持，可提供强大的移动性能洞察。通过把前端移动遥测与后端性能数据关联起来，Embrace 帮助企业实现可观测性实践的现代化，交付尽可能好的用户体验。

## 为什么使用 Embrace 与 Grafana Cloud？

最新的 Embrace 面向 Grafana Cloud 的集成，允许你通过 HTTP 使用 OpenTelemetry Protocol，把移动应用的指标与 trace（以及即将支持的日志）从 Embrace 直接推送到 Grafana Cloud。随后你就可以在 Grafana Cloud 中，把上下文丰富的移动数据与其他可观测性数据一起可视化，在一处获得更完整的用户体验视图。

下图示意数据流向：

```
  ┌────────────────────────┐
  │  移动应用（iOS/Android）│
  │  Embrace OTel SDK      │
  │  • metrics             │
  │  • traces (spans)      │
  │  • logs（即将支持）    │
  └───────────┬────────────┘
              │
              ▼
  ┌────────────────────────┐
  │  Embrace 数据后端      │
  │  + 分析平台            │
  └───────────┬────────────┘
              │ OTLP over HTTP
              ▼
  ┌────────────────────────────────────┐
  │  Grafana Cloud                     │
  │  ┌──────────────┐  ┌────────────┐  │
  │  │ Cloud Metrics│  │Cloud Traces│  │
  │  └──────────────┘  └────────────┘  │
  │  ┌──────────────────────────────┐  │
  │  │ Grafana 仪表盘 / 告警         │  │
  │  └──────────────────────────────┘  │
  └────────────────────────────────────┘
```

随后，团队可以把移动可观测性数据与基础设施、应用性能可观测性，以及我们这个庞大 Grafana 生态中任意数据源的遥测数据（已有 100 多个数据源，而且还在增加）关联起来，更好地理解性能问题如何影响 SLO 与用户体验。你的团队也能从被动转为更主动的实践，实时识别并解决移动应用性能问题。

## 如何把 Embrace 连接到 Grafana

SRE 与 DevOps 用户在日常工作流中，通过 Grafana 开源版与 Grafana Cloud 利用 Embrace 数据的方式有三种：

1. 在 [Grafana OSS](https://grafana.com/grafana/plugins/embraceio-metric-app/?pg=mobile-app-observability-with-opentelemetry-embrace-and-grafana-cloud&plcmt=in-text) 中直接用 PromQL 查询移动指标（默认或自定义构建的）
2. 自动把移动指标（默认或[自定义构建](https://embrace.io/docs/custom-metrics-api/custom-metrics-grafana/)）[转发](https://embrace.io/docs/data-destinations/grafana-cloud-setup/)到 Grafana Cloud Metrics，用于分析与告警
3. 自动把移动[网络请求数据](https://embrace.io/docs/product/network-spans-forwarding/)（以 span 形式）转发到 Grafana Cloud Traces，用于分析与告警

## 进一步了解 Embrace 与 Grafana Cloud

我们一直在寻找与各类组织合作的方式，帮助增强 Grafana 体验并支持我们不断增长的社区。我们很期待看到共同的用户如何利用 [Embrace 与 Grafana Cloud](https://embrace.io/partners/grafana-labs/) 的深度集成来改进移动可观测性。

要进一步了解 Embrace 面向 Grafana Cloud 的集成，请查看 [Embrace 文档](https://embrace.io/docs/data-destinations/grafana-cloud-setup/)。

有疑问或反馈？欢迎发邮件到 [integrations@grafana.com](mailto:integrations@grafana.com) 与我们交流。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：这里说的「移动可观测性」难点在于**采集端在用户手机上**：崩溃、卡顿、网络慢都发生在不可控的客户端环境。Embrace 的 OTel SDK 扮演的是一个「移动端 Collector」的角色——先在端上缓冲、聚合，再统一以 OTLP/HTTP 出站，从而让移动 trace 与后端 trace 能用同一套 trace ID 串起来。注意第 1、2 种方式的分工：前者是**查询**（数据留在 Embrace，用 Grafana 作前端），后者是**转发**（数据落进 Grafana Cloud Metrics），数据驻留位置不同，计费与保留期也不同。

---

## 总结

**关键结论**

- 帮助增强 Grafana 体验并支持我们不断增长的社区
- 与 Embrace 扩大合作关系，借助 OpenTelemetry 这类开放标准，把移动可观测性带给我们的用户
- 当时他们为 Grafana 开发了一个插件，让移动团队能直接在 Grafana 仪表盘中可视化与分析实时移动指标

**行文脉络**

- 为什么使用 Embrace 与 Grafana Cloud？
- 如何把 Embrace 连接到 Grafana
- 进一步了解 Embrace 与 Grafana Cloud

*（本段由正文结构与核心要点自动整理。）*
