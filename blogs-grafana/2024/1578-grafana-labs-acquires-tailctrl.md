# Grafana Labs 收购 TailCtrl，加速开发用于成本优化的 Adaptive Traces

> 原文标题：Grafana Labs acquires TailCtrl to accelerate development of Adaptive Traces for cost optimization
> 原文链接：https://grafana.com/blog/grafana-labs-acquires-tailctrl/
> 发布日期：2024-09-25

---


## 核心要点

- 当 Sean 在 2024 年初创办 TailCtrl 时，他心里有一个明确的目标
- 在 Grafana Labs，我们知道，随着用户的 IT 架构日益分布式与复杂，他们要获得所需的应用性能可见性也越来越困难
- 分布式追踪是应对这一挑战的强大工具，能让你拆解并深入洞察这些复杂的云原生系统
- 有了分布式追踪后端，你可以观测请求与数据在各服务之间流转的过程，从而在性能问题影响用户之前识别并解决它们
- 但随着追踪数据量增长，你的可观测性成本也可能随之增长

## 导读

在 Grafana Labs，我们知道，随着用户的 IT 架构日益分布式与复杂，他们要获得所需的应用性能可见性也越来越困难。

---

分布式追踪是应对这一挑战的强大工具，能让你拆解并深入洞察这些复杂的云原生系统。有了分布式追踪后端，你可以观测请求与数据在各服务之间流转的过程，从而在性能问题影响用户之前识别并解决它们。

但随着追踪数据量增长，你的可观测性成本也可能随之增长。同时，从大量噪声中分辨出那些关键、大海捞针般的 trace 会越来越难。

因此今天，在[纽约的 ObservabilityCON 2024](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=grafana-labs-acquires-tailctrl&plcmt=in-text) 上，我们很高兴分享：Grafana Labs 已收购 [TailCtrl](https://tailctrl.io/)，一家专注于自适应 trace 采样的早期公司。在[尾采样](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/tail-based-sampling/?pg=grafana-labs-acquires-tailctrl&plcmt=in-text)（tail-based sampling）概念的基础上，自适应 trace 采样帮助你自动识别并保留最有价值的 trace，从而在获得所需的应用性能与可用性洞察的同时，优化整体可观测性成本。

TailCtrl 由连续创业者与工程师 Sean Porter 创立，他此前联合创立了 Sensu。当 Sean 在 2024 年初创办 TailCtrl 时，他心里有一个明确的目标。

「我想解决我在『从分布式 trace 中提取价值』这件事上看到的问题，」他说。「一套良好插桩的服务可以产生海量追踪数据，而并非所有 trace 都同样有价值。trace 其实是指标与日志的完美融合——它是一种描述请求叙事（request narrative）的丰富结构化数据。我想把那股追踪数据的洪水，变成一条『值得关注的 trace』之流。要做到这一点，你需要自适应采样（adaptive sampling）。」

Sean 最早在 2014 年的 Monitorama 上结识 Grafana Labs 领导团队，他在使用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 方面经验丰富——Tempo 是我们开源、高可扩展的分布式追踪后端，也是 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt) 的底座。

认识到 Tempo 与他在 TailCtrl 所做工作之间的协同效应，Sean 给我和 Grafana Labs CEO Raj Dutt 打了电话。

Sean 回忆道:「我联系团队说，『嗨，我很想围绕 TailCtrl 摸索出一个商业化策略。这是我正在解决的问题，我需要一个一流的 trace 数据库与之搭配。你们觉得怎么样？』」

Sean 对 TailCtrl 的愿景——「每一条被存储的 trace 都值得你关注」——包括支持 OpenTelemetry 协议（OTLP），并用机器学习把海量数据转化成一条最值得关注的 trace 流，帮助发现异常、识别事故并简化根因分析。

我们很快意识到，这与我们对 Adaptive Traces 的愿景高度一致。Adaptive Traces 是一项全托管的自适应 trace 采样服务，我们正处于[研究与构建的早期阶段](https://docs.google.com/forms/d/e/1FAIpQLSeU7aX0ARrT88kkDeiPbHNTai5Jfltfutped8q5L0HWg-gFMA/viewform)。Adaptive Traces 最终将加入我们不断壮大的自适应遥测服务套件——与 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=grafana-labs-acquires-tailctrl&plcmt=in-text) 和 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-labs-acquires-tailctrl&plcmt=in-text) 并列——目标是帮助用户节省时间、减少苦力活、降低成本。

下图示意 trace 数据在自适应采样前后的差异：

```
  采样前（全量）                         采样后（adaptive）
  ┌──────────────────────────┐          ┌──────────────────────────┐
  │ trace 1  ok   ok   ok    │          │                          │
  │ trace 2  ok   ok   ok    │          │  trace 41  error         │
  │ trace 3  ok   ok   ok    │  ─────▶  │  trace 87  slow  (p99)   │
  │ ...                      │  采样    │  trace 120 retry storm   │
  │ trace N  ok   ok   ok    │          │                          │
  └──────────────────────────┘          └──────────────────────────┘
    海量、同质、成本高                    少量、异质、信号密度高
```

我们期待与 Sean 一起加速 Adaptive Traces 的进程。敬请期待更多消息！

> 💡 **译注**：尾采样（tail-based sampling）指先收完整条 trace 再决定是否保留，因此可以按「是否有 error」「是否超时」这类**结果**判断；而 head sampling 在请求开始时就得决定，看不到结果。代价是尾采样必须在 Collector 里缓冲完整 trace，内存与延迟开销更高。Adaptive Traces 在此基础上用 ML 自动调整「什么算值得保留」，免去人工写采样策略。

---

## 总结

**关键结论**

- 当 Sean 在 2024 年初创办 TailCtrl 时，他心里有一个明确的目标
- 在 Grafana Labs，我们知道，随着用户的 IT 架构日益分布式与复杂，他们要获得所需的应用性能可见性也越来越困难
- 分布式追踪是应对这一挑战的强大工具，能让你拆解并深入洞察这些复杂的云原生系统

*（本段由正文结构与核心要点自动整理。）*
