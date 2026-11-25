# 在 Grafana Cloud 中监控 Microsoft Azure：简化并集中你的云厂商可观测性

> 原文标题：Monitor Microsoft Azure in Grafana Cloud: simplify and centralize your cloud provider observability
> 原文链接：https://grafana.com/blog/monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability/
> 发布日期：2025-02-27

---


## 核心要点

- 该方案也是我们在纽约 ObservabilityCON 2024 上宣布的 Cloud Provider Observability 应用的一部分
- rosoft Azure Observability 方案，为像你这样的企业提供统一、可扩展的解决方案，旨在简化监控、提升可见性并控制成本
- Cloud Provider Observability 应用为多云环境提供扩展支持，并能立即检测所有受支持的服务，省去为每个平台手工配置的工作
- 统一可观测性：把 Azure metrics 与 logs 汇聚到一个可扩展平台中，获得一致且可执行的洞察
- 无服务器直连：无需 Collector 即可开始，实现安全高效的数据摄取

## 导读

世界各地的组织都在用 Microsoft Azure 支撑业务。这个云计算平台包含数百种产品与服务，组织可以用它们构建与管理应用，但监控这些环境常常像是在由碎片化数据、工具与流程构成的迷宫中穿行。（全文分 3 个小节展开。）

---

我们在 Grafana Cloud 中构建了 **Microsoft Azure Observability** 方案，为像你这样的企业提供统一、可扩展的解决方案，旨在简化监控、提升可见性并控制成本。

我们来看看你如何用这个方案让 Azure 环境平稳高效地运行——以及如何在 Grafana Cloud 中整合所有云厂商的监控数据。

## 为什么选择 Grafana Cloud 中的 Microsoft Azure Observability？

[Microsoft Azure Observability](https://grafana.com/solutions/cloud-monitoring-microsoft-azure/?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text)方案旨在应对你最紧迫的监控挑战。

- **统一可观测性**：把 Azure metrics 与 logs 汇聚到一个可扩展平台中，获得一致且可执行的洞察。
- **无服务器直连**：无需 Collector 即可开始，实现安全高效的数据摄取。
- **灵活配置**：采用适合你需求的配置方式。如果 serverless 不合适，你也可以选择 [Grafana Alloy](https://grafana.com/docs/alloy/latest/pg=blog&plcmt=body-txt?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text)——我们对 OpenTelemetry Collector 的发行版，具备 Prometheus 原生 pipeline——来做全托管的集成。
- **成本优化**：聚焦你真正需要的指标，高效监控性能并有效管理成本。

![](https://grafana.com/media/blog/2025/02/azure-observability/azure-observability-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 帮助解决常见 Azure 监控挑战的特性

Microsoft Azure Observability 很容易上手，你[不再需要操心](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/collect-azure-serverless/pg=blog&plcmt=body-txt?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text)大量配置或搭建额外基础设施。Grafana Alloy 实现了与 Azure metrics、Azure Monitor 与 Azure Event Hubs 的全托管集成。用户也可以通过 serverless 方式直接连接以获取 [metrics](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/collect-azure-serverless/pg=blog&plcmt=body-txt?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text) 与 [logs](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/config-azure-logs-azure-function/pg=blog&plcmt=body-txt?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text)，让整个过程更简单、更灵活。

接下来看看其他一些能帮你立刻开始监控 Azure 的特性。

> 💡 **译注**：这里的"serverless"指 Grafana Cloud 侧托管的拉取/订阅机制——Grafana Cloud 直接以服务身份从 Azure 的监控 API 与 Event Hubs 拉数据，客户侧不需要部署任何采集器。它与"Azure Functions（serverless 计算）"不是一回事。

### 预构建 Dashboard，即刻获得洞察

Azure 管理员、SRE 与 DevOps 团队常常花数小时为关键服务配置 Dashboard。Azure Observability 应用消除了这部分工作，为以下服务提供预配置 Dashboard，让你立刻看到基础设施状况：

- **Azure API gateways**：监控请求、延迟与错误率，更好地管理 API。
- **Azure Queue Storage**：洞察消息存储、取出与队列性能。
- **Azure Virtual Machines**：跟踪 CPU、磁盘与网络指标，并按资源组或订阅过滤实例。
- **Azure Blob Storage**：监控存储用量与活动趋势。
- **Azure Event Hubs**：分析 API 请求、消息吞吐与错误。
- **Azure Load Balancer**：评估数据包、连接与网络流量数据，确保负载均衡顺畅。
- **Azure SQL Database**：洞察存储利用率、查询效率与连接情况。
- **Azure SQL Database elastic pools**：了解 CPU、内存与 DTU 维度的资源利用情况。
- **Azure Service Bus**：通过进出消息、活跃连接、请求成功率等指标监控消息队列与主题。

![](https://grafana.com/media/blog/2025/02/azure-observability/azure-observability-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 集中式日志视图

Azure 服务的排障常常因为日志数据分散而变得复杂。Azure Observability 方案的集中式日志视图把所有日志汇聚到一个界面，让你无需在工具之间切换就能探索、过滤并精确定位根因。

![](https://grafana.com/media/blog/2025/02/azure-observability/azure-observability-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 开箱即用的告警

从零开始配置告警既耗时又易错。通过一键安装，该方案提供基于 Azure 最佳实践的[告警](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/azure-alerts/pg=blog&plcmt=body-txt?pg=monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability&plcmt=in-text)，确保你总能收到性能异常或关键问题的通知。

![](https://grafana.com/media/blog/2025/02/azure-observability/azure-observability-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 跨云集成

Azure 常常只是一个更大的云生态的一部分。该方案把 Azure metrics 与 logs 和其他云及本地系统的数据统一起来。借助基于 PromQL 的查询语言，你可以跨服务、跨区域无缝查询，把可观测性集中到一个平台上。

该方案也是我们在纽约 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/keynote/?pg=blog&plcmt=body-txt) 上宣布的 Cloud Provider Observability 应用的一部分。Cloud Provider Observability 应用为多云环境提供扩展支持，并能立即检测所有受支持的服务，省去为每个平台手工配置的工作。

你现在可以用一个开箱即用的方案统一多云监控工作，与 [AWS](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/?pg=blog&plcmt=body-txt)、Azure 与 [Google Cloud](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/gcp/?pg=solutions-gcp-monitor&plcmt=hero-link&integration=gcp)无缝集成，并在同一个 UI 中获得同样的洞察。

![](https://grafana.com/media/blog/2025/02/azure-observability/azure-observability-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

下图示意两种数据进入 Grafana Cloud 的路径：

```
        Azure 侧                               Grafana Cloud
 ┌──────────────────────┐                ┌─────────────────────────┐
 │ Azure Monitor        │  ① serverless  │  Azure Observability    │
 │  ├ platform metrics  │────直接拉取───▶│   应用                  │
 │  └ resource logs     │                │   ├ 预构建 Dashboard    │
 ├──────────────────────┤                │   ├ 集中日志视图        │
 │ Azure Event Hubs     │  ② Alloy      │   ├ 一键告警            │
 │  └ 诊断日志流        │────采集转发───▶│   └ 跨云统一查询        │
 └──────────────────────┘                └─────────────────────────┘
    ① 零基础设施，配置最少                  Mimir（metrics）
    ② 需要跑 Alloy，但可做加工              Loki（logs）
```

两条路径落到的都是同一套 Mimir / Loki 后端，因此跨云关联查询天然成立。

## Microsoft Azure Observability 的下一步

我们正在努力让 Azure Observability 更好，加入面向规模与精度的特性：

- **Serverless 日志与指标流式传输**：直接从 Azure Monitor 与 Event Hub 流式获取实时数据，无需额外基础设施。
- **Terraform 集成**：实现准确、可重复的基础设施配置，简化管理并轻松扩展。

这些增强将给你更大的控制力与灵活性，无论你管理的是小型环境还是复杂的多区域部署。

Grafana Cloud 让集中管理 metrics、logs 与 Dashboard 变得简单。凭借非常适合入门的免费套餐，你可以在几分钟内为 Azure 环境带来清晰度与掌控力。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 该方案也是我们在纽约 ObservabilityCON 2024 上宣布的 Cloud Provider Observability 应用的一部分
- rosoft Azure Observability 方案，为像你这样的企业提供统一、可扩展的解决方案，旨在简化监控、提升可见性并控制成本
- Cloud Provider Observability 应用为多云环境提供扩展支持，并能立即检测所有受支持的服务，省去为每个平台手工配置的工作

**行文脉络**

- 为什么选择 Grafana Cloud 中的 Microsoft Azure Observability？
- 帮助解决常见 Azure 监控挑战的特性
- Microsoft Azure Observability 的下一步

*（本段由正文结构与核心要点自动整理。）*
