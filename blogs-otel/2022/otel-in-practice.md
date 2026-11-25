# OpenTelemetry 实践：Kubernetes 与 Collector

> 原文标题：OpenTelemetry in Practice: Kubernetes & the Collector
> 原文链接：<https://opentelemetry.io/blog/2022/otel-in-practice/>
> 发布日期：文中未注明

---

## 核心要点

- 解决常见的、阻碍开发团队成功使用 OpenTelemetry 的实际问题
- 与专注于特定语言的开发者建立更紧密的联系
- 改善在生产环境中实施 OpenTelemetry 的体验
- 欢迎来到 OpenTelemetry 实践系列！
- 这是 OpenTelemetry 终端用户工作组（End User Working Group）的一些贡献者发起的一项新尝试

## 导读

解决常见的、阻碍开发团队成功使用 OpenTelemetry 的实际问题；与专注于特定语言的开发者建立更紧密的联系；改善在生产环境中实施 OpenTelemetry 的体验。全文分 4 个小节展开。

---

## 关于本系列

欢迎来到 **OpenTelemetry 实践**系列！这是 OpenTelemetry 终端用户工作组（End User Working Group）的一些贡献者发起的一项新尝试。

我们的目标是：

- 解决常见的、阻碍开发团队成功使用 OpenTelemetry 的实际问题
- 与专注于特定语言的开发者建立更紧密的联系
- 改善在生产环境中实施 OpenTelemetry 的体验

> 💡 **译注**：**End User Working Group（终端用户工作组）** 是 OpenTelemetry 社区中代表最终用户（即使用 OTel 做可观测性的公司和使用者）利益、收集反馈并推动改进的工作组。

每期 OpenTelemetry 实践活动将包含半小时的闪电演讲（lightning talks）和半小时关于该主题的开放讨论。我们正在寻找加入 OpenTelemetry 实践团队的人，以及在后续活动中做演讲的人。如果你有兴趣参与塑造这些讨论，请通过 [CNCF Slack](https://slack.cncf.io/) 的 [#otel-user-research 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ) 联系我们。

我们的第一次讨论将于 8 月 23 日上午 10 点 PDT [在 Zoom 上](https://zoom.us/j/5227112777?pwd=TXBqZ3RMWVYxenVGdlk0SFlwMkwwQT09)举行，主题是 Kubernetes 与 Collector。

## 演讲

我们的闪电演讲包括以下内容。

## Kubernetes 中的 Collector 配置与故障排查

—— [Jessica Kerr，Honeycomb](https://jessitron.com/) 主讲

让我们来谈谈如何在 Kubernetes 中运行 OpenTelemetry Collector。Jess 将使用 OpenTelemetry helm chart 运行 Collector，然后调整配置直到它正常工作。她将演示两种故障排查技巧，并提醒一些常见陷阱。然后，与大家分享你使用 Collector 的成功经验和挫折。

## Kubernetes 的可观测性数据管道

—— [Daniel Kim，New Relic](https://newrelic.com/blog/authors/daniel-kim) 主讲

在做可观测性时，我们需要从许多不同的数据源、框架和编程语言中采集信号。我们可以通过 OpenTelemetry 这样的框架，将跨越如此多不同信号的异构数据转化为可操作的洞察。在这次演讲中，Daniel 将展示如何使用 OpenTelemetry Collector 和开源插件构建可观测性数据管道，执行各种数据处理，例如向 trace 和指标注入基础设施元数据、实现基于尾部的采样（tail-based sampling），以及通过 OTLP 将数据导出到任意后端。最后，他将分享运行 Collector 的一些挑战，以便你在使用 OpenTelemetry 构建自己的可观测性管道时加以考虑。

---

## 总结

**关键结论**

- 解决常见的、阻碍开发团队成功使用 OpenTelemetry 的实际问题
- 与专注于特定语言的开发者建立更紧密的联系
- 改善在生产环境中实施 OpenTelemetry 的体验

**行文脉络**

- 关于本系列
- 演讲
- Kubernetes 中的 Collector 配置与故障排查
- Kubernetes 的可观测性数据管道

*（本段由正文结构与核心要点自动整理。）*
