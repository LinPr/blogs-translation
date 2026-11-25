# 监控 Google Cloud：用 Grafana Cloud 简化并集中你的云厂商可观测性

> 原文标题：Monitor Google Cloud: simplify and centralize your cloud provider observability with Grafana Cloud
> 原文链接：https://grafana.com/blog/monitor-google-cloud-simplify-and-centralize-your-cloud-provider-observability-with-grafana-cloud/
> 发布日期：2025-02-12

---


## 核心要点

- 该方案也是我们在纽约 ObservabilityCON 2024 上宣布的 Cloud Provider Observability 应用的一部分
- gle Cloud Observability，通过一个统一、可扩展的解决方案来降低复杂性与混乱——它旨在简化监控、增强可见性并优化成本
- 这样你就能在我们可扩展的平台上同时访问 logs 与 metrics，在团队着手解决问题、提升可靠性时提供可执行的洞察
- Cloud Provider Observability 应用为多云环境提供更广泛的支持，并会立即检测所有受支持的服务，消除为每个平台单独配置的人工工作
- 借助 Grafana Alloy，来自 Cloud Monitoring 的日志通过 Pub/Sub 发送到 Grafana Cloud，提供一个集中的界面

## 导读

组织越来越依赖 Google Cloud 支撑其业务的关键部分，但管理这些环境往往意味着在一片由分散数据、工具与流程构成的迷宫中穿行。（全文分 2 个小节展开。）

---

我们在 Grafana Cloud 中构建了 **Google Cloud Observability**，通过一个统一、可扩展的解决方案来降低复杂性与混乱——它旨在简化监控、增强可见性并优化成本。

我们来看看如何用这个应用确保你的 Google Cloud 环境顺畅高效地运行——以及如何在 Grafana Cloud 中整合你所有云基础设施厂商的监控数据。

## 为什么在 Grafana Cloud 中选择 Google Cloud Observability？

我们的解决方案通过为团队提供统一视图、灵活配置以及优化可观测性成本的工具，解决了 Google Cloud 监控中的关键挑战。我们逐一介绍帮助你做到这一点的部分特性。

### 快速开始监控你的 Google Cloud 环境

上手 [Google Cloud Observability](https://grafana.com/solutions/cloud-monitoring-google-cloud/?pg=blog&plcmt=body-txt)很简单。只需登录你的 Grafana Cloud 账号（如果你还没有，今天就[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个永久免费账号），然后导航到 **Cloud Provider Observability**。在那里选择 Google Cloud (GCP)，并按下面截图中列出的步骤操作。

![](https://grafana.com/media/blog/2025/02/gcp-observability/gcp-observability-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

通常，SRE、DevOps 团队与云管理员要花数小时为关键服务创建 Dashboard 与告警。但借助 Google Cloud Observability，你可以跳过所有这些工作，更快获得洞察。你将获得基于 Google Cloud 最佳实践的预配置告警，以及为 Google Cloud 量身定制的开箱即用 Dashboard，包括：

- **Cloud SQL：** 分析查询性能、CPU/内存使用与连接效率。
- **Compute Engine：** 跨项目或可用区监控 CPU、磁盘与网络指标。
- **Load Balancing：** 评估后端健康状况、流量分布与延迟趋势。
- **Pub/Sub：** 查看订阅性能、消息吞吐量与错误率。
- **Storage (GCS)：** 监控 bucket 存储用量、API 请求类型与网络流量。
- **VPC Networks：** 跟踪网络性能，确保连接处于最佳状态。

![](https://grafana.com/media/blog/2025/02/gcp-observability/gcp-observability-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 集中查看 Google Cloud 遥测及更多内容

在碎片化的 Google Cloud 生态中管理日志非常耗时。借助 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)，来自 Cloud Monitoring 的日志通过 Pub/Sub 发送到 Grafana Cloud，提供一个集中的界面。这让团队能够高效地探索、过滤并精确定位根因。

![](https://grafana.com/media/blog/2025/02/gcp-observability/gcp-observability-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Alloy 通过其内置的 stackdriver-exporter 把 Cloud Monitoring 的指标发送到 Grafana Cloud。这样你就能在我们可扩展的平台上同时访问 logs 与 metrics，在团队着手解决问题、提升可靠性时提供可执行的洞察。

> 💡 **译注**：不经 exporter 直连是不行的：Cloud Monitoring 的 API 既不输出 Prometheus 文本格式，也没有 Prometheus 那套指标名与标签模型。stackdriver-exporter 负责把 GCP 的 metric type、resource labels 映射成 Prometheus 指标名与标签，再以 remote_write 推送；Alloy 把它做成内置组件，于是不必额外部署一个独立的 exporter 进程，还能与日志采集共用同一个 agent。

当然，真正统一地查看云基础设施并不止于此，因为如今许多组织运行在多云环境中。借助 Alloy，你可以把 Google Cloud 的指标与日志同其他云以及本地系统的数据统一起来。利用基于 PromQL 的查询语言，你可以跨平台无缝查询，获得整体可观测性。

该方案也是我们在纽约 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/keynote/?pg=blog&plcmt=body-txt) 上宣布的 Cloud Provider Observability 应用的一部分。Cloud Provider Observability 应用为多云环境提供更广泛的支持，并会立即检测所有受支持的服务，消除为每个平台单独配置的人工工作。

你现在就可以用一个开箱即用的方案统一多云监控工作，它与 [AWS](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/?pg=blog&plcmt=body-txt)、[Azure](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/azure/?pg=blog&plcmt=body-txt) 与 Google Cloud 无缝集成，并在同一个 UI 中获得相同的洞察。

![](https://grafana.com/media/blog/2025/02/gcp-observability/gcp-observability-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

下图示意 Grafana Cloud 统一采集三大云厂商遥测的路径：

```
  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
  │  AWS        │   │  Azure      │   │  Google     │
  │  CloudWatch │   │  Monitor    │   │  Cloud      │
  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
         │                 │                 │
         │                 │      ┌──────────┴──────────┐
         │                 │      │ Cloud Monitoring    │
         │                 │      │  ├ stackdriver-     │
         │                 │      │  │  exporter (metrics)
         │                 │      │  └ Pub/Sub (logs)   │
         │                 │      └──────────┬──────────┘
         └─────────────────┴─────────────────┘
                           │
                    ┌──────▼───────┐
                    │ Grafana Alloy│  ← 统一采集管道
                    └──────┬───────┘
                           │ OTLP / remote_write
                    ┌──────▼───────┐
                    │Grafana Cloud │
                    │ Mimir / Loki │
                    │ + 预置 Dashboard
                    └──────────────┘
```

Alloy 在这里充当统一采集层，把不同厂商的 API 差异收敛为统一的 OTLP/Prometheus 数据模型，因此同一套 Dashboard 模板能跨云复用。

## Google Cloud Observability 的下一步

我们很高兴能帮助 Google Cloud 用户更好地监控其服务，并计划持续在我们的方案上创新。我们目前正在研究更多简化 Google Cloud 监控的方式，包括：

- **无 agent 的日志与指标流式传输：** 无需额外基础设施即可实时摄取数据。
- **Terraform 集成：** 自动化、可重复的配置，以增强可扩展性。

Grafana Cloud 让集中你的 Google Cloud 指标、日志与 Dashboard 变得简单。今天就上手，在几分钟内[掌控你的 Google Cloud 环境](https://grafana.com/solutions/cloud-monitoring-google-cloud/?pg=blog&plcmt=body-txt)！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 该方案也是我们在纽约 ObservabilityCON 2024 上宣布的 Cloud Provider Observability 应用的一部分
- gle Cloud Observability，通过一个统一、可扩展的解决方案来降低复杂性与混乱——它旨在简化监控、增强可见性并优化成本
- 这样你就能在我们可扩展的平台上同时访问 logs 与 metrics，在团队着手解决问题、提升可靠性时提供可执行的洞察

**行文脉络**

- 为什么在 Grafana Cloud 中选择 Google Cloud Observability？
- Google Cloud Observability 的下一步

*（本段由正文结构与核心要点自动整理。）*
