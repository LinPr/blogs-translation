# ObservabilityCON 2024：抢先看今年的议程

> 原文标题：ObservabilityCON 2024: A sneak peek at this year’s agenda
> 原文链接：https://grafana.com/blog/observabilitycon-2024-a-sneak-peek-at-this-years-agenda/
> 发布日期：2024-07-11

---


## 核心要点

- Unity 如何把其指标后端从 Thanos 迁移到 Cortex 再到 Grafana Mimir，并扩展到超过 1.5 亿活跃序列——同时节省了数百万美元
- 由 Grafana k6 驱动的 Grafana Cloud Synthetic Monitoring 的最新进展——模拟复杂事务与用户旅程，从而全面优化最终用户体验
- ObservabilityCON 2024 将于今年秋天登陆大苹果（纽约），今天我们很高兴分享今年议程的早期预览
- 一切从 9 月 24 日我们的三小时动手实践工作坊开始
- 今年，ObservabilityCON 2024 将包含多个用户成功故事，展示各行业 Grafana 用户真实世界的可观测性成果与经验教训

## 导读

ObservabilityCON 2024 将于今年秋天登陆大苹果（纽约），今天我们很高兴分享今年议程的早期预览。（全文分 2 个小节展开。）

---

[ObservabilityCON 2024](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 将于 9 月 24–25 日在纽约市举行，这是我们的旗舰可观测性大会（不容错过）。我们希望你能来参加，抢先了解 Grafana LGTM Stack 的最新特性（[Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt) 用于 trace、[Mimir](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt) 用于指标），向 Grafana Labs 专家与业界同行学习，并获取可落地的建议，用可观测性战略为组织带来真实业务影响。

去年的活动很快售罄，席位极为有限，别等了——今天就注册！

[注册 ObservabilityCON](https://grafana.com/about/events/observabilitycon/2024/?pg=blog&plcmt=body-txt)

## ObservabilityCON 2024 有什么

ObservabilityCON 2024 提供技术深度解析、用户成功故事与社交机会的独特组合，这些是你在别处得不到的。以下是你可期待的。

### 工作坊与开幕主题演讲

一切从 9 月 24 日我们的三小时[动手实践工作坊](https://grafana.com/events/observabilitycon/2024/workshops/?pg=blog&plcmt=body-txt)开始。今年的工作坊旨在帮助你[用 Grafana Cloud 监控现代应用](https://grafana.com/events/observabilitycon/2024/workshops/intro-to-observability-with-grafana-cloud/?pg=blog&plcmt=body-tx)、[探索 OpenTelemetry 的基础](https://grafana.com/events/observabilitycon/2024/workshops/intro-to-opentelemetry/?pg=blog&plcmt=body-txt)，以及[学习用 Grafana Cloud Logs 发送、查询与可视化日志数据的最佳实践](https://grafana.com/events/observabilitycon/2024/workshops/intro-to-grafana-cloud-logs-powered-by-loki/?pg=blog&plcmt=body-txt)。

> **注**：参加工作坊需要[单独购票](https://grafana.com/events/observabilitycon/2024/workshops/?pg=blog&plcmt=body-txt)，且只能与完整大会门票一同购买。

工作坊之后是[开幕主题演讲](https://grafana.com/events/observabilitycon/2024/keynote/?pg=blog&plcmt=body-txt)，由 Grafana Labs CEO 兼联合创始人 Raj Dutt、CTO Tom Wilkie 以及 Grafana Labs 工程团队成员主讲。你将了解可观测性领域的新兴趋势，以及 Grafana LGTM Stack 与 Grafana Cloud 的最新特性，其中包含可能改变你可观测性战略的近期 AI/ML 进展，让识别与解决问题变得更简单、更快速。（无法来纽约？没关系。我们会在 9 月 24 日直播主题演讲。[立即注册获取观看权限](https://grafana.com/events/observabilitycon/2024/keynote-livestream/?pg=blog&plcmt=body-txt)。）

### 来自 Grafana Labs 团队的专题分享

主题演讲之后，我们将开始一系列由 Grafana Labs 团队成员主讲的技术专题，涵盖如下主题：

- 如何把我们的开源遥测采集器 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 与我们的开源 eBPF 自动插桩工具 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 结合使用，自动捕获运行中服务的指标与 trace，并接入现有的遥测管道。
- 如何借助统一的应用与基础设施可观测性更快排查问题，以及 [Grafana Cloud Asserts](https://grafana.com/products/cloud/asserts/?pg=blog&plcmt=body-txt) 如何帮助你更深入地理解应用与服务行为。
- 由 [Grafana k6](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt) 驱动的 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 的最新进展——模拟复杂事务与用户旅程，从而全面优化最终用户体验。
- 如何利用 Grafana Cloud 中的 AI/ML 特性减少繁琐劳动、更快获得洞察并优化可观测性成本。
- 使用 Grafana Cloud 的事件响应与管理（Incident Response and Management）创建告警与 SLO、管理 on-call 体验、从事后复盘中学习的最佳实践。
- 如何在 Grafana 中关联遥测数据，以简化调试、加速事件解决，并把资源使用与延迟的理解下探到代码级。

### 用户成功故事

当然，没有社区的声音，Grafana Labs 的活动就不完整。今年，ObservabilityCON 2024 将包含多个用户成功故事，展示各行业 Grafana 用户真实世界的可观测性成果与经验教训。这些成功故事包括：

- [TeleTracking 如何扩大可观测性覆盖范围](https://grafana.com/events/observabilitycon/2024/teletracking-future-proof-observability-with-grafana-cloud/?pg=blog&plcmt=body-txt)，提升为问题补充上下文的能力，并用 Grafana Cloud Metrics、Logs、IRM 与 Frontend Observability 定义更聚焦、可量化的规划目标。
- [Unity 如何把其指标后端](https://grafana.com/events/observabilitycon/2024/how-unity-scaled-grafana-mimir-to-150-million-active-series//?pg=blog&plcmt=body-txt)从 Thanos 迁移到 Cortex 再到 Grafana Mimir，并扩展到超过 1.5 亿活跃序列——同时节省了数百万美元。
- [Planet 如何消除工具蔓延](https://grafana.com/events/observabilitycon/2024/planets-centralized-observability-with-grafana-cloud/?pg=blog&plcmt=body-txt)，用 Grafana Cloud 集中化其可观测性技术栈。
- [ASAPP 如何提升开发者生产力](https://grafana.com/events/observabilitycon/2024/asapp-increasing-developer-productivity-and-dashboard-creation-with-grafana-cloud/?pg=blog&plcmt=body-txt)——通过一套精简流程在 git 中创建仪表盘并导入 Grafana Cloud。
- [IG Group 如何简化运营](https://grafana.com/events/observabilitycon/2024/centralized-observability-with-grafana-cloud-at-ig-group/?pg=blog&plcmt=body-txt)、降低成本，并用 Grafana Cloud Metrics、Logs 与 Traces 转变其工程文化。
- [Novo Nordisk 如何以链式 OpenTelemetry collector 运行 hub-and-spoke 的 Kubernetes 集群架构](https://grafana.com/events/observabilitycon/2024/centralized-observability-with-kubernetes-and-otel-at-novo-nordisk/?pg=blog&plcmt=body-txt)，并借助 Grafana Cloud 提供集中管理、模拟多租户的平台。

下图示意今年议程的整体编排：

```
  ┌────────────────────────────────────────────────────────────┐
  │              ObservabilityCON 2024 · New York              │
  ├────────────────────────────┬───────────────────────────────┤
  │  9/24 上午                 │  9/24 下午起 ~ 9/25           │
  │  ┌──────────────────────┐  │  ┌─────────────────────────┐  │
  │  │ Hands-on workshops   │  │  │ Opening keynote         │  │
  │  │ 3 小时（需另购票）   │  │  │ Raj Dutt · Tom Wilkie   │  │
  │  │ · Cloud 可观测性     │  │  │ （9/24 线上直播）       │  │
  │  │ · OpenTelemetry      │  │  ├─────────────────────────┤  │
  │  │ · Cloud Logs/Loki    │  │  │ Grafana Labs 技术专题   │  │
  │  └──────────────────────┘  │  │ Alloy/Beyla · Asserts   │  │
  │                            │  │ Synthetic · AI/ML · IRM │  │
  │                            │  ├─────────────────────────┤  │
  │                            │  │ User success stories    │  │
  │                            │  │ TeleTracking · Unity    │  │
  │                            │  │ Planet · ASAPP · IG     │  │
  │                            │  │ Novo Nordisk            │  │
  │                            │  ├─────────────────────────┤  │
  │                            │  │ Ask the Experts · Demo  │  │
  │                            │  └─────────────────────────┘  │
  └────────────────────────────┴───────────────────────────────┘
```

## 纽约见！

除了上述专题之外，ObservabilityCON 2024 还将包含一直很受欢迎的 Ask the Experts 展台、大量现场演示以及丰富的社交机会。你不会想错过——[今天就注册](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt)！

*[ObservabilityCON 2024](https://grafana.com/about/events/observabilitycon/2024/?pg=blog&plcmt=body-txt)** 的倒计时已正式开始。我们会持续为你播报所有最新动态。如果你想了解其他即将举行的活动——线上或线下——请查看 Grafana Labs 的* *[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)**。*

> 💡 **译注**：本场议程里几个案例的**迁移路径**本身很有信息量：Unity 走的是 Thanos → Cortex → Mimir 的演进路线，最终达到 1.5 亿活跃序列，这是「指标后端替换」的典型三阶段；Novo Nordisk 的 hub-and-spoke + 链式 OpenTelemetry collector 则是在 K8s 多集群下实现「逻辑多租户」的常见做法——中心用 Grafana Cloud 统一收口，边缘各集群自建 collector 逐级汇聚。

---

## 总结

**关键结论**

- Unity 如何把其指标后端从 Thanos 迁移到 Cortex 再到 Grafana Mimir，并扩展到超过 1.5 亿活跃序列——同时节省了数百万美元
- 由 Grafana k6 驱动的 Grafana Cloud Synthetic Monitoring 的最新进展——模拟复杂事务与用户旅程，从而全面优化最终用户体验
- ObservabilityCON 2024 将于今年秋天登陆大苹果（纽约），今天我们很高兴分享今年议程的早期预览

**行文脉络**

- ObservabilityCON 2024 有什么
- 纽约见！

*（本段由正文结构与核心要点自动整理。）*
