# 如何使用 AWS PrivateLink 安全地把遥测数据发送到 Grafana Cloud

> 原文标题：How to securely send your telemetry to Grafana Cloud using AWS PrivateLink
> 原文链接：https://grafana.com/blog/how-to-securely-send-your-telemetry-to-grafana-cloud-using-aws-privatelink/
> 发布日期：2023-10-06

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 ObservabilityCON 2023！
- AWS PrivateLink 可以在虚拟私有云（VPC）、受支持的 AWS 服务以及你的本地网络之间提供安全连接，而不把流量暴露到公共互联网
- 今天我们很高兴宣布：Grafana Cloud 托管的所有区域都已提供 AWS PrivateLink 服务端点
- 以下 Grafana Cloud 服务支持 AWS PrivateLink

## 导读

用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 来管理和监控你 AWS 服务中最敏感的数据，现在变得更简单了。如果你的组织工作负载托管在 AWS，而你使用的 Grafana Cloud 实例也托管在 AWS，那么你现在可以用 AWS PrivateLink 在虚拟私有云（VPC）网络与 Grafana Cloud 之间为所有数据建立安全连接。（全文分 3 个小节展开。）

---

[AWS PrivateLink](https://aws.amazon.com/privatelink/) 可以在虚拟私有云（VPC）、受支持的 AWS 服务以及你的本地网络之间提供安全连接，而不把流量暴露到公共互联网。今天我们很高兴宣布：Grafana Cloud 托管的所有区域都已提供 AWS PrivateLink 服务端点。你可以在自己的 Amazon VPC 中配置一个 interface endpoint，你本地的 Grafana Agent 或转发 agent 将用它通过 AWS 私有基础设施把数据路由到 Grafana Cloud。

以下 Grafana Cloud 服务支持 AWS PrivateLink：

- Metrics（由 Mimir 驱动）
- Logs（由 Loki 驱动）
- Traces（由 Tempo 驱动）
- Profiles（由 Pyroscope 驱动）
- Graphite

借助 AWS PrivateLink 与 Grafana Cloud 的新集成，数据将不再通过公共互联网传输，这提升了所有数据的安全性；同时消除了 AWS 收取的出口流量费用，降低了使用 Grafana Cloud 的总成本。

## Grafana Cloud 中的 AWS PrivateLink 如何工作？

我们来更深入看看 AWS PrivateLink 与 Grafana Cloud 配合的内部机制。

AWS PrivateLink 由两个主要部分组成：消费方（你这一侧）的 VPC endpoint，以及提供方（Grafana Cloud）的 VPC endpoint service。

%3Aquality(90)%2F&w=3840&q=75)

作为服务提供方，Grafana Cloud 在我们的 VPC 中有一个负载均衡器作为服务前端。该负载均衡器被指派到 VPC endpoint service 配置中。

作为服务消费方，你创建一个 interface VPC endpoint，它会在你从 VPC 中选定的子网与我们的提供方端点服务之间建立连接。提供方负载均衡器接收来自服务消费方的请求，并把它们路由到承载我们服务的目标上。

这一切都通过内部 IP 与 AWS 内部网络路由，绝不经过公共互联网。

### AWS PrivateLink 与 Grafana Cloud 的跨区域设置

AWS PrivateLink 连接只能在同区域的两个 VPC 之间建立。如果你希望从与你 Grafana Cloud stack 所在区域不同的区域发送遥测（例如你想监控的基础设施或服务在 `us-east-1`，而 Grafana Cloud stack 在 `us-east-2`），你必须先在两个区域之间建立 [VPC peering](https://docs.aws.amazon.com/vpc/latest/peering/what-is-vpc-peering.html)。

### AWS PrivateLink 与 Grafana Cloud 的本地部署设置

如果你在自己基础设施上管理部分服务，可以用 [Direct Connect](https://aws.amazon.com/directconnect/) 把流量从本地网络路由进 AWS，然后再用 AWS PrivateLink 把数据发送到 Grafana Cloud。

下图示意整条私有链路：

```
   ┌────────────────────── 你的 AWS 环境 ──────────────────────┐
   │                                                          │
   │  Grafana Agent / 转发 agent                              │
   │        │                                                 │
   │        ▼                                                 │
   │  Interface VPC Endpoint（你创建，选中子网）              │
   │        │                                                 │
   └────────┼─────────────────────────────────────────────────┘
            │  AWS 内部网络（私有 IP，不走公网）
            ▼
   ┌──────────────────── Grafana Cloud ────────────────────────┐
   │  VPC Endpoint Service                                    │
   │        │                                                 │
   │        ▼                                                 │
   │  负载均衡器（服务前端）                                  │
   │        │                                                 │
   │        ▼                                                 │
   │  Mimir / Loki / Tempo / Pyroscope / Graphite             │
   └──────────────────────────────────────────────────────────┘
```

本地数据中心则先经 Direct Connect 进入 AWS，再接入同一条私有链路。

## AWS PrivateLink 与 Grafana Cloud 中 Private Data Source Connect 的对比

今天我们同时宣布 Private Data Source Connect（PDC）正式可用 —— 该功能允许你从 Grafana Cloud 查询处于网络隔离中的数据源。

PDC 与 PrivateLink 都是把安全网络连接到 Grafana Cloud 的功能，但差别在哪？

PrivateLink 用于**发送遥测数据** —— 指标、日志、trace 与 profile —— 从你的 Amazon VPC 到同样托管在 AWS 上的 Grafana Cloud stack。

PDC 用于从 Grafana Cloud **查询你自己的数据源**，如 SQL 或 MongoDB 数据库、Elasticsearch 集群或自建 Splunk 实例，以便对这些数据做可视化与告警。

你可以把两者一起用，在 Grafana Cloud 中组合出真正统一的可观测性技术栈，无论数据位于何处，都能确保软件与基础设施的可靠性。想了解更多关于 PDC 的信息，请看我们[近期关于 Grafana Cloud 中 Private Data Source Connect 的博客](https://grafana.com/blog/2023/10/05/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/?pg=how-to-securely-send-your-telemetry-to-grafana-cloud-using-aws-privatelink&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

## 进一步了解 Grafana Cloud 中的 AWS PrivateLink

AWS PrivateLink 集成现已面向所有 Grafana Cloud 用户正式可用，包括永久免费套餐用户。要在 AWS 私有基础设施内用 AWS PrivateLink 安全地把指标、日志、trace 与 profile 发送到 Grafana Cloud，请看我们的 [AWS PrivateLink 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws-privatelink/?pg=blog&plcmt=body-txt)。我们还有一份关于如何[在 Grafana Cloud 中配置 AWS PrivateLink](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws-privatelink/configure-privatelink/?pg=blog&plcmt=body-txt) 的详细指南。

想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：PrivateLink 走的是 **AWS 私有网络**，只解决「同云同区到 SaaS」的传输路径；PDC 走的是 **Grafana Cloud 主动出站到你的网络**（通过一个轻量 agent 建立隧道），用于查询你侧的数据源。方向相反：一个是你推数据出去，一个是他拉数据进来。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们最近为慷慨的永久免费套餐增加了新功能，包括三个用户可使用全部 Enterprise 插件。此外还有面向各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 ObservabilityCON 2023！
- AWS PrivateLink 可以在虚拟私有云（VPC）、受支持的 AWS 服务以及你的本地网络之间提供安全连接，而不把流量暴露到公共互联网

**行文脉络**

- Grafana Cloud 中的 AWS PrivateLink 如何工作？
- AWS PrivateLink 与 Grafana Cloud 中 Private Data Source Connect 的对比
- 进一步了解 Grafana Cloud 中的 AWS PrivateLink

*（本段由正文结构与核心要点自动整理。）*
