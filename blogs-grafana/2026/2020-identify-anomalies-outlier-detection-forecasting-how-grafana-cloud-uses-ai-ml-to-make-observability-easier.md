# 识别异常、离群点检测、预测：Grafana Cloud 如何用 AI 让可观测性更轻松

> 原文标题：Identify anomalies, outlier detection, forecasting: How Grafana Cloud uses AI to make observability easier
> 原文链接：https://grafana.com/blog/identify-anomalies-outlier-detection-forecasting-how-grafana-cloud-uses-ai-ml-to-make-observability-easier/
> 发布日期：2026-08-27

---


## 核心要点

- 其中很大一部分是帮你更早捕获异常、更准定位根因，而不必成为每种查询语言的专家
- 技术栈越来越复杂，这意味着它们也越来越难监控
- 在 Grafana Labs，我们在构建 AI 方案，帮你以更少的苦活理解这些复杂系统，让你在有什么不对劲时更快得到答案
- AI 能在很多方面帮你更早发现 Grafana Cloud 中的潜在问题
- 以下这些能力帮你识别系统何时偏离预期——无论这个偏离是相对于你自己定义的"正常"、相对于历史模式，还是相对于相似的服务与实例

## 导读

*注：本文最初发布于 2024 年 7 月，2026 年 8 月更新，以反映 Grafana Cloud 中最新的 AI 方案与工作流。*（全文分 1 个小节展开。）

---

技术栈越来越复杂，这意味着它们也越来越难监控。在 Grafana Labs，我们在构建 AI 方案，帮你以更少的苦活理解这些复杂系统，让你在有什么不对劲时更快得到答案。

其中很大一部分是帮你更早捕获异常、更准定位根因，而不必成为每种查询语言的专家。本文会探讨 [Grafana Cloud 中的若干 AI 驱动能力](https://grafana.com/products/cloud/ai-observability/?pg=identify-anomalies-outlier-detection-forecasting-how-grafana-cloud-uses-ai-ml-to-make-observability-easier&plcmt=in-text)，它们正是为此而设计——从预测与离群点检测，到借助 Grafana Assistant、Watchers 与 Investigations 更轻松地进行数据探索与事件响应。

## 发现异常：agentic 告警、预测与离群点检测

AI 能在很多方面帮你更早发现 Grafana Cloud 中的潜在问题。以下这些能力帮你识别系统何时偏离预期——无论这个偏离是相对于你自己定义的"正常"、相对于历史模式，还是相对于相似的服务与实例。

### 为你的系统做 agentic 告警：Assistant Watchers

如果你知道自己想盯什么，但不确定到底该对哪些 metrics 或阈值告警，该怎么办？

这就是我们构建 [Assistant Watchers](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/watchers/?pg=identify-anomalies-outlier-detection-forecasting-how-grafana-cloud-uses-ai-ml-to-make-observability-easier&plcmt=in-text) 的原因。作为 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/?pg=identify-anomalies-outlier-detection-forecasting-how-grafana-cloud-uses-ai-ml-to-make-observability-easier&plcmt=in-text)（Grafana Cloud 中 AI 驱动的 agent，下文详述）的一项能力，Watchers 是**常驻（always-on）**的 agent，按计划检查你遥测中某个限定范围内的切片。你用自然语言描述"正常"长什么样——哪个服务、什么故障模式、部署期间预期会有的噪声。Assistant Watchers 会据此对你的 metrics 与 logs 校准出具体的检查，并在某次运行发现值得注意的情况时发出关注信号。

举例来说，假设你部署了一个新服务、有一些遥测，但还不确定该对什么告警。你可以用一个 watcher 监控这个服务，并在过程中逐步调优"正常"的样子。

下图示意三类异常发现路径的差异：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ ① Assistant Watchers（agentic 告警）                         │
   │   你：用自然语言描述"正常"                                   │
   │       （服务 / 故障模式 / 部署期预期噪声）                   │
   │        │                                                     │
   │        ▼                                                     │
   │   Watcher 校准出具体检查 → 按计划常驻运行                    │
   │        │                                                     │
   │        ▼                                                     │
   │   发现值得注意的情况 → 发出关注信号                          │
   │   适用：还不知道该对什么告警的新服务                         │
   └──────────────────────────────────────────────────────────────┘

   ┌──────────────────────────────────────────────────────────────┐
   │ ② 离群点检测（outlier detection）                            │
   │   参照系：相似服务 / 相似实例                                │
   │   → 找出"同类中明显不同"的那一个                             │
   │   适用：横向对比，定位单个异常实例                           │
   └──────────────────────────────────────────────────────────────┘

   ┌──────────────────────────────────────────────────────────────┐
   │ ③ 预测（forecasting）                                        │
   │   参照系：历史模式 → 预测区间                                │
   │   → 实际值偏离预测带即视为异常                               │
   │   适用：有周期性的业务指标、容量趋势                         │
   └──────────────────────────────────────────────────────────────┘

   共同目标：系统偏离预期时尽早发现
```

> 💡 **译注**：这篇是更新稿（原文 2024 年 7 月，2026 年 8 月更新），要注意"更新"这件事本身带来的信息：Grafana Cloud 的 AI 能力在这两年里从"辅助查询/预测"演进到了"常驻 agent + 自动调查"。文中三类能力的参照系值得分清，这是最容易混淆的地方：**Watchers 的参照系是"你自己用语言描述的正常"**（主观定义，适合新服务或不确定的时候）；**离群点检测的参照系是"相似对象"**（横向对比，适合有多个副本/实例的场景）；**预测的参照系是"历史模式"**（时间序列外推，适合有周期性的指标）。三者失败模式也不同：Watchers 描述不清就会误报或漏报，离群点检测在"所有实例一起变差"时完全失效（因为没有离群者），预测在有结构性变更（如业务量翻倍、促销）时会大量误报。另外注意文中对 Watchers 定位的措辞——"**you know what you want to keep an eye on, but you don't know exactly which metrics or thresholds**"，这说明它解决的不是"不知道该看什么"（那是 Assistant 探索的领域），而是"知道想看什么但写不出 PromQL/阈值"这个具体的表达鸿沟。文中特别提到的"deployment 期间预期噪声"这个参数很有意思：部署期间的指标抖动本来是正常现象，把它显式告诉 watcher 能显著降低误报，这比事后调静默规则要优雅。

---

## 总结

**关键结论**

- 其中很大一部分是帮你更早捕获异常、更准定位根因，而不必成为每种查询语言的专家
- 技术栈越来越复杂，这意味着它们也越来越难监控
- 在 Grafana Labs，我们在构建 AI 方案，帮你以更少的苦活理解这些复杂系统，让你在有什么不对劲时更快得到答案

**行文脉络**

- 发现异常：agentic 告警、预测与离群点检测

*（本段由正文结构与核心要点自动整理。）*
