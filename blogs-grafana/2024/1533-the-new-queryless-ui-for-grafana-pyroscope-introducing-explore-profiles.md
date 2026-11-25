# Grafana Pyroscope 全新的无查询 UI：推出 Explore Profiles

> 原文标题：The new, queryless UI for Grafana Pyroscope: Introducing Explore Profiles
> 原文链接：https://grafana.com/blog/the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles/
> 发布日期：2024-07-19

---


## 核心要点

- k6 性能 profile：该特性把 Pyroscope 与 Grafana k6 结合，将负载测试与其产生的性能 profile 关联起来
- a k6（用于负载测试）、AI/ML 特性，以及 Grafana 生态中已有的其他强大方案之间的集成
- 火焰图提供清晰、直观的方式来可视化资源分配与性能瓶颈，而 Explore Profiles 更进一步，利用 Grafana LLM 插件为你提供建议与性能修复方案
- Flame graph AI：该特性使用 Grafana 的大语言模型（LLM）插件对火焰图做 AI 分析，并给出修复性能问题的建议
- 服务性能的高层视图：获得所有服务及其运行状况的广角视图，同时支持下钻做更有针对性的根因分析

## 导读

k6 性能 profile：该特性把 Pyroscope 与 Grafana k6 结合，将负载测试与其产生的性能 profile 关联起来；a k6（用于负载测试）、AI/ML 特性，以及 Grafana 生态中已有的其他强大方案之间的集成；火焰图提供清晰、直观的方式来可视化资源分配与性能瓶颈，而 Explore Profiles 更进一步，利用 Grafana LLM 插件为你提供建议与性能修复方案。全文分 4 个小节展开。

---

> *说明：自 2025 年 2 月 20 日起，Explore apps（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现更名为 Drilldown apps（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。*
>
> *说明：我们更新了本文，以澄清 Explore Profiles 应用（现为 Profiles Drilldown）尚未在 Grafana Cloud 中可用。等它可用时我们会再次更新本文。*

我们很高兴向 Grafana Pyroscope 用户以及更广泛的开源社区分享一项重要更新：推出 Explore Profiles——一个全新的 OSS 应用，让你更容易、更快速地从 profiling 数据中挖掘出有意义的洞察。

[Explore Profiles](https://github.com/grafana/explore-profiles) 是一个 Grafana 应用插件，设计上与 Grafana Pyroscope（开源的持续 profiling 后端）无缝集成，提供顺滑、无需查询的体验来浏览与分析 profiling 数据。它属于我们不断壮大的 Explore 应用套件——与 [Explore Metrics](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text) 与 [Explore Logs](https://grafana.com/blog/2024/07/17/get-insights-from-logs-without-writing-a-query-explore-logs-is-in-public-preview/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text) 并列——让你无需使用复杂查询语言也能从数据中获得价值。

本文中我们将细看 [Explore Profiles](https://github.com/grafana/explore-profiles)、它的关键特性，以及今天就能如何使用这个应用来可视化服务性能、快速诊断问题等等。

## 先讲点背景

最初，Pyroscope UI 被设计成一个独立界面，很适合分析性能数据、查找根因。但当[去年 Pyroscope 加入 Grafana Labs](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text) 之后，我们的野心变大了：我们希望把 profiling 与日志、指标、trace 等其他遥测数据集成起来。我们还希望推动 Pyroscope 与 [Grafana k6](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt)（用于负载测试）、[AI/ML 特性](https://grafana.com/blog/2024/07/02/identify-anomalies-outlier-detection-forecasting-how-grafana-cloud-uses-ai/ml-to-make-observability-easier/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)，以及 Grafana 生态中已有的其他强大方案之间的集成。

过去一年里，我们发布了若干帮助用户把 profiling 与其他类型遥测数据与工具结合、以获得更深入的系统性能洞察的特性。这些更新包括：

- **[Span Profiles](https://grafana.com/blog/2024/02/06/combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)**：它代表了 profiling 方法论上的重大转变，将 tracing 与 profiling 数据结合，提供 span 级别的 profile，并支持对应用中特定执行范围做动态分析。
- **[Flame graph AI](https://grafana.com/blog/2024/05/15/ai-powered-insights-for-continuous-profiling-introducing-flame-graph-ai-in-grafana-cloud/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)**：该特性使用 [Grafana 的大语言模型（LLM）插件](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/llm/llm-plugin/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)对火焰图做 AI 分析，并给出修复性能问题的建议。
- **[k6 性能 profile](https://grafana.com/docs/k6/next/javascript-api/jslib/http-instrumentation-pyroscope/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)**：该特性把 Pyroscope 与 Grafana k6 结合，将负载测试与其产生的性能 profile 关联起来。

现在，Explore Profiles 应用标志着 Grafana Pyroscope 的最新演进，带来全新 UI，让用户能比以往更顺滑、更直观地浏览与分析 profiling 数据。

## Explore Profiles 的关键特性

借助 Explore Profiles 应用，我们为所有用户提供了更易用、更灵活的工具，让可视化、分析与管理 profiling 数据更轻松。由于 [Explore Profiles 也是开源的](https://github.com/grafana/explore-profiles)，你可以贡献代码、请求新特性，甚至针对特定用例定制这个应用。

Explore Profiles 的一些关键特性包括：

- **增强的用户体验**：更直观、更友好的界面，让你快速分析并从 profiling 数据中获取价值——同样，全程无需编写复杂查询。
- **性能优化**：轻松识别可以优化以获得更好性能的进程或服务。
- **服务性能的高层视图**：获得所有服务及其运行状况的广角视图，同时支持下钻做更有针对性的根因分析。

Explore Profiles 借助几个关键 profiling 概念帮你调查问题、判定根因，例如 *profile type*、*label* 与*火焰图*。profile type 提供应用性能不同维度的洞察，例如 CPU 使用或内存分配；label 则标识 profiling 数据中的特定组件，例如 Kubernetes pod 名称与 namespace。这些 label 帮助你分析不同应用片段在不同条件下的行为——这是识别性能异常的一项关键能力。

火焰图提供清晰、直观的方式来可视化资源分配与性能瓶颈，而 Explore Profiles 更进一步，利用 Grafana LLM 插件为你提供建议与性能修复方案。

此外，与 Span Profiles 的集成让你能看到按 trace span 分组的性能特征，从而直接在 Explore Profiles UI 中调试端点延迟与性能。

想进一步了解 Explore Profiles 的特性与 UI，请看我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles/?pg=the-new-queryless-ui-for-grafana-pyroscope-introducing-explore-profiles&plcmt=in-text)。

## 如何开始使用 Explore Profiles

Explore Profiles 以 Grafana 应用插件的形式分发，你可以在官方 [Grafana 插件目录](https://grafana.com/grafana/plugins/grafana-pyroscope-app/?pg=blog&plcmt=body-txt)中找到它。我们计划在未来几个月于 Grafana Cloud 中推出 Explore Profiles。

### 在自托管 Grafana 实例中安装

你可以用 `grafana-cli` 在自己的 Grafana 实例中安装 Explore Profiles 插件：

```bash
grafana-cli plugins install grafana-pyroscope-app
```

或者，你也可以按以下步骤通过 Grafana UI 安装：

1. 在 Grafana 中进入 **Administration** > **Plugins and data** > **Plugins**。
2. 搜索 **Explore Profiles**。
3. 点击 **Explore Profiles**。
4. 点击 **Install**。

更多信息见新的 [Explore Profiles GitHub 仓库](https://github.com/grafana/explore-profiles)。

下图示意 profiling 数据如何经由 Pyroscope 进入 Explore Profiles，并与 trace 关联：

```
  ┌───────────────────────────┐
  │ 应用进程（持续采样式）    │
  │  CPU / 内存 / goroutine   │
  └────────────┬──────────────┘
               │ ① 周期性 profile 上报
               ▼
  ┌───────────────────────────┐        ┌────────────────────────┐
  │ Grafana Pyroscope         │◀───────│ Span Profiles          │
  │  （开源持续 profiling     │  ② 按  │ 把 profile 切片关联到  │
  │    后端，存储 + 查询）    │  span   │ 具体 trace span        │
  └────────────┬──────────────┘        └────────────────────────┘
               │ ③ 无查询浏览
               ▼
  ┌───────────────────────────────────────────────────────────┐
  │ Explore Profiles（Grafana 应用插件）                      │
  │  ┌─────────────┐ ┌─────────────┐ ┌──────────────────────┐ │
  │  │ Profile type│ │ Labels 过滤 │ │ 火焰图 + Flame graph │ │
  │  │ CPU/内存…   │ │ pod / ns …  │ │ AI 给出修复建议      │ │
  │  └─────────────┘ └─────────────┘ └──────────────────────┘ │
  │  服务级总览  →  下钻到服务 / span  →  根因                 │
  └───────────────────────────────────────────────────────────┘
```

## 我们想听到你的声音！

我们邀请你加入我们不断壮大的用户与贡献者社区；你的反馈、建议与贡献对让 Grafana Pyroscope——以及现在的 Explore Profiles——变得尽可能好而言极其宝贵。请前往 [Explore Profiles GitHub 仓库](https://github.com/grafana/explore-profiles)浏览代码、参与贡献并提供反馈。

感谢你一直以来的支持。我们期待看到你用新的 Explore Profiles 应用做出的创新用法！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手持续 profiling、指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：**持续 profiling（continuous profiling）**与 trace、指标、日志并列为可观测性的第四类信号，但它采集的不是「发生了哪些请求」，而是「CPU/内存时间都花在哪些函数上」。文中 `Span Profiles` 的价值在于把这两种视角对齐：profile 本是按时间聚合的采样数据，而 span profile 通过把采样窗口与具体 span 关联，让你能问出「这 200ms 的延迟里，有多少时间花在 `json.Marshal` 上」这类问题——这是单纯看火焰图或单纯看 trace 都回答不了的。

---

## 总结

**关键结论**

- k6 性能 profile：该特性把 Pyroscope 与 Grafana k6 结合，将负载测试与其产生的性能 profile 关联起来
- a k6（用于负载测试）、AI/ML 特性，以及 Grafana 生态中已有的其他强大方案之间的集成
- 火焰图提供清晰、直观的方式来可视化资源分配与性能瓶颈，而 Explore Profiles 更进一步，利用 Grafana LLM 插件为你提供建议与性能修复方案

**行文脉络**

- 先讲点背景
- Explore Profiles 的关键特性
- 如何开始使用 Explore Profiles
- 我们想听到你的声音！

*（本段由正文结构与核心要点自动整理。）*
