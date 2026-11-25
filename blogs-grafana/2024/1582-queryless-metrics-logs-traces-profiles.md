# 无需写查询即可探索指标、日志、trace 与 profile：Grafana Explore apps 套件

> 原文标题：A queryless experience for exploring metrics, logs, traces, and profiles: Introducing the Explore apps suite for Grafana
> 原文链接：https://grafana.com/blog/queryless-metrics-logs-traces-profiles/
> 发布日期：2024-09-25

---


## 核心要点

- 为贯彻这一方向，今天在 ObservabilityCON 2024 上，我们宣布 Explore Profiles 与 Explore Traces 进入公开预览
- GA 版本的新增能力是：Explore Logs 现在对探索并利用 OpenTelemetry resource attributes 提供一等公民支持
- 火焰图帮助你可视化资源分配与性能瓶颈；你甚至能通过 AI 驱动的火焰图分析获得建议的推荐与性能修复方向，以及来自 GitHub 集成的行级洞察
- Explore apps 套件的理念是提供有取向、直观、免查询的用户体验，让你通过简单的点选交互快速回答问题
- 相反，这个工作流替你做繁重的工作，把最相关的属性提升到页面顶部，让你快速发现异常并定位根因

## 导读

为贯彻这一方向，今天在 ObservabilityCON 2024 上，我们宣布 Explore Profiles 与 Explore Traces 进入公开预览；GA 版本的新增能力是：Explore Logs 现在对探索并利用 OpenTelemetry resource attributes 提供一等公民支持；火焰图帮助你可视化资源分配与性能瓶颈；你甚至能通过 AI 驱动的火焰图分析获得建议的推荐与性能修复方向，以及来自 GitHub 集成的行级洞察。全文分 1 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

Grafana Labs 最大的目标之一，一直以来都是构建不仅强大、而且易获得、易使用的可观测性方案。归根结底，我们希望帮助每个人从数据中得出有意义的洞察，无论你是资深 SRE，还是刚开始可观测性之旅的应用开发者。

「我们不只是在改进工具，」Grafana Labs CTO Tom Wilkie 说。「我们在彻底改变 DevOps 团队与 SRE 和系统、数据交互的方式，简化他们的日常工作。」

为贯彻这一方向，今天在 [ObservabilityCON 2024](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=queryless-metrics-logs-traces-profiles&plcmt=in-text) 上，我们宣布 Explore Profiles 与 Explore Traces 进入公开预览。它们是我们 Explore apps 套件的最新成员，帮助你快速、轻松地从数据中提取洞察——无需学习或使用复杂的查询语言。

Explore apps 套件的理念是提供**有取向、直观、免查询的用户体验**，让你通过简单的点选交互快速回答问题。没有陡峭的学习曲线，也不必为构造一条查询翻来覆去地试。

除 [Explore Profiles](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles/?pg=blog&plcmt=body-txt) 与 [Explore Traces](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=blog&plcmt=body-txt) 之外，套件还包括 [Explore Logs](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt) 与 [Explore Metrics](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)，后两者现已在 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 中正式可用。这些 app 一起把无缝的用户体验延伸到可观测性的所有核心支柱。

「（我）用 Grafana 才几个月，（Explore Metrics）真的帮我理解了有哪些种类的指标、以及如何深入具体细节，因为我可以直接通过 UI 做到，」Notino 的 DevOps 团队负责人 Patrik Švikruha 说。

本文会进一步介绍 Explore apps 套件，以及你如何今天就开始使用它，快速、轻松地从存放在 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=queryless-metrics-logs-traces-profiles&plcmt=in-text) 存日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）与 Grafana Pyroscope 栈中的可观测性数据里挖掘洞察。

下图示意 Explore apps 如何对应四种信号与各自的存储：

```
  ┌──────────────────────────────────────────────────────────────┐
  │                      Explore apps suite                      │
  ├───────────────┬───────────────┬───────────────┬──────────────┤
  │ Explore       │ Explore       │ Explore       │ Explore      │
  │ Metrics       │ Logs          │ Traces        │ Profiles     │
  │ (GA)          │ (GA)          │ (public prev) │ (public prev)│
  └───────┬───────┴───────┬───────┴───────┬───────┴──────┬───────┘
          │               │               │              │
          ▼               ▼               ▼              ▼
  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
  │    Mimir     │ │     Loki     │ │    Tempo     │ │  Pyroscope   │
  │  (metrics)   │ │   (logs)     │ │  (traces)    │ │ (profiles)   │
  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
          all queryless：不写 PromQL / LogQL / TraceQL
```

## Explore apps 套件：跨指标、日志、trace 与 profile 的无缝可见性

### Explore Metrics

Explore Metrics 让你通过直观、免查询的体验浏览 Prometheus 兼容的指标。你可以搜索并选择一个指标名，然后立刻看到最优的可视化类型——无论你的指标是 gauge、counter 还是 histogram。你还可以查看所选指标按每个 label 拆分的结果，这让按 namespace、cluster 或任意属性发现异常变得简单。此外，你还能基于所选指标看到相关指标，从而更全面地理解你的环境。

总体而言，Explore Metrics——现已在 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 中正式可用，可可视化存放在 Prometheus 或任何 Prometheus 兼容时序数据库中的时序数据——提供了一条快速高效的路径，帮你缩小延迟、错误或其他问题的来源范围。

想进一步了解 Explore Metrics，请查看[技术文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)。

### Explore Logs

Explore Logs——现同样在 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 中正式可用——提供免查询的体验，轻松从存放在 Grafana Loki、Grafana Cloud Logs 与 Grafana Enterprise Logs 中的日志里挖掘洞察。

你不用写一条查询就能发现可疑服务，并通过点选快速添加过滤条件。Explore Logs 会生成日志量的可视化，让你轻松发现跨 label、跨时间的异常或相关变化。Patterns 帮助你在日志行内容中识别信号来源或过滤噪声来源，进一步加速排查流程。GA 版本的新增能力是：Explore Logs 现在对探索并利用 OpenTelemetry resource attributes 提供一等公民支持。

查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/logs/?pg=blog&plcmt=body-txt)进一步了解 Explore Logs。

### Explore Traces

有了 Explore Traces，理解追踪数据比以往更容易，你能更好地整体理解复杂分布式系统中的错误与延迟问题。

Explore Traces app 最重要的特性之一是**[对比工作流](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=queryless-metrics-logs-traces-profiles&plcmt=in-text#investigate-tracing-data)**，它帮助用户找出慢 trace 或错误 trace 中最有问题的属性。你不需要写查询，也不需要做深度分析。相反，这个工作流替你做繁重的工作，把最相关的属性提升到页面顶部，让你快速发现异常并定位根因。

你现在可以：

- 用高层的 Rate、Errors、Duration（RED）指标既识别问题、又聚焦到具体性能问题
- 自动对比所选 trace 集合，找出异常
- 可视化相关问题并监控随时间的变化，全程无需面对 TraceQL 的复杂度

这种精简、直观的方式帮助团队更快响应性能问题，即便他们没有查询语言的深厚功底。

Explore Traces 现已在 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 中公开预览，可可视化存放在 Grafana Tempo、Grafana Enterprise Traces 或 Grafana Cloud Traces 中的 trace 数据。更多细节见[我们的文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=blog&plcmt=body-txt)。

### Explore Profiles

profiling 数据帮助开发者识别程序里哪些部分消耗资源最多，例如 CPU 时间、内存或 I/O 操作。profiling 作为一种信号有其独特性：它让用户能主动或被动地在多个方面解决性能问题。我们常见的两类主要用例是：

- 主动：为应用削减成本、解决延迟问题或优化内存占用
- 被动：以行级精度解决事故，或调试正在发生的延迟/内存问题

Explore Profiles 提供一个直观界面，专门支撑这些用例。你既能获得所有服务及其运行状况的整体视图，也能下钻做更有针对性的根因分析。

火焰图帮助你可视化资源分配与性能瓶颈；你甚至能通过 AI 驱动的火焰图分析获得建议的推荐与性能修复方向，以及来自 GitHub 集成的行级洞察。

Explore Profiles 现已在 Grafana OSS、Grafana Enterprise 与 Grafana Cloud 中公开预览，可可视化存放在 Grafana Pyroscope 或 Grafana Cloud Profiles 中的 profiling 数据。更多信息请参考[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：文中「queryless」并不等于「背后不查询」——这些 app 仍然在生成 PromQL / LogQL / TraceQL 发往数据源，只是把「写查询」这一步换成点选与自动推断。它们的价值在于降低入门门槛、减少手写查询出错，但不替代对查询语言的理解——遇到需要精确控制聚合或采样时，你仍要回到 Explore 的原始查询编辑器。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手持续 profiling、指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度，以及适合各种用例的方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 为贯彻这一方向，今天在 ObservabilityCON 2024 上，我们宣布 Explore Profiles 与 Explore Traces 进入公开预览
- GA 版本的新增能力是：Explore Logs 现在对探索并利用 OpenTelemetry resource attributes 提供一等公民支持
- 火焰图帮助你可视化资源分配与性能瓶颈；你甚至能通过 AI 驱动的火焰图分析获得建议的推荐与性能修复方向，以及来自 GitHub 集成的行级洞察

**行文脉络**

- Explore apps 套件：跨指标、日志、trace 与 profile 的无缝可见性

*（本段由正文结构与核心要点自动整理。）*
