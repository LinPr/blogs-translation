# Grafana Cloud 中的 Prometheus native histograms：让你的 Grafana 可视化更精确

> 原文标题：Prometheus native histograms in Grafana Cloud: Get more precision from your Grafana visualizations
> 原文链接：https://grafana.com/blog/get-more-precision-from-your-grafana-visualizations-with-prometheus-native-histograms-in-grafana-cloud/
> 发布日期：2025-10-30

---


## 核心要点

- 上周，在 PromCon EU 2025 上，Prometheus 开发者宣布：经过三年的密集测试与改进，native histograms 现已 stable（稳定）
- 一家金融服务客户 利用 native histograms 动态配置 histogram bucket，从而降低了与 histogram 相关的运维成本与资金成本
- 自那以后，我们看到了从金融服务公司到电商平台等各行各业的广泛采用
- 客户端不再需要预先设计 bucket 边界，Mimir 直接存储稀疏桶结构，Drilldown 再把它转成可视化
- 今天，我们很高兴地分享，Prometheus native histograms 也已在 Grafana Cloud 中正式 GA（generally available）！

## 导读

今年 5 月，我们宣布了 Grafana Cloud 中 [Prometheus native histograms 的 public preview](https://grafana.com/blog/2025/05/06/prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility/?pg=get-more-precision-from-your-grafana-visualizations-with-prometheus-native-histograms-in-grafana-cloud&plcmt=in-text)，在分析延迟、持续时间等分布数据时带来了更高的精度、更易用以及更好的兼容性。自那以后，我们看到了从金融服务公司到电商平台等各行各业的广泛采用。（全文分 2 个小节展开。）

---

上周，在 PromCon EU 2025 上，Prometheus 开发者宣布：经过三年的密集测试与改进，native histograms 现已 stable（稳定）。今天，我们很高兴地分享，Prometheus native histograms 也已在 [Grafana Cloud 中正式 GA（generally available）](https://grafana.com/docs/mimir/latest/send/native-histograms/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：Prometheus 的经典 histogram 需要在埋点时预先定义固定的 bucket 边界（例如 `le="0.1"`、`le="0.5"`），边界设错就只能重新埋点；native histogram 则用一个稀疏的指数桶结构动态覆盖整个数值范围，不需要预设 bucket，并且在 PromQL 中可以直接对 histogram 做加减乘除运算。

## 客户为什么选择 native histograms

与经典的 Prometheus histogram 相比，Prometheus native histograms（简称 native histograms）提供了更高的分辨率与精度。它们也更容易埋点，并且你可以用它们在查询中和 Grafana 里对 histogram 做合并与运算。

此外，native histograms 还与其他格式兼容，例如 OpenTelemetry exponential histograms 和 Datadog distributions。

在 public preview 期间，我们的客户把 native histograms 放到了接近生产的环境中。他们发现，传统 histogram 依赖预定义的 bucket 边界，往往难以达到合适的精度水平。native histograms 通过动态调整 bucket、高效地刻画分布，解决了这个问题。

以下是客户反馈：

- **一家金融服务客户** 利用 native histograms 动态配置 histogram bucket，从而降低了与 histogram 相关的运维成本与资金成本。
- **一个电商平台** 接入了几十个内部团队，无需每次手动配置 bucket。这大幅减少了人工接入的重复劳动，团队接入速度也快得多。该客户还通过对 histogram 的更高效使用，把 bucket 数量降低了约 30%。

> **Note：** 因为 native histograms 在 Prometheus 中已经 stable，这也意味着它们在 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 等下游项目中同样 stable。

## GA 版本有哪些新东西

自我们首次宣布支持 native histograms 以来，最大的变化是与 [Grafana Metrics Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt) 的直接集成——这是我们广受欢迎的、无需写查询即可浏览 Prometheus 兼容指标的体验。

有了对更高分辨率、更精确 histogram 数据的即时访问，该应用会自动识别 native histogram 指标类型，并生成相应的查询与可视化，让你无需编写 PromQL 即可立即查看数据。

这条精简的工作流让你能立刻可视化 native histogram 的分布，同时还能把 classic histogram 与它并排对比，理解二者在分辨率与精度上的差异。

下图示意 native histograms 从写入到在 Grafana 中呈现的链路：

```
   应用埋点                Grafana Cloud              Grafana UI
  ┌──────────────┐      ┌────────────────────┐     ┌──────────────────┐
  │ OTel SDK /   │OTLP  │  Mimir (TSDB)      │     │ Metrics Drilldown│
  │ Prom client  │─────▶│  · native hist     │────▶│ · 自动识别类型   │
  │ (不设 bucket)│      │  · 稀疏指数桶      │     │ · 无需写 PromQL  │
  └──────────────┘      └────────────────────┘     └──────────────────┘
                                                        │
                                                        ▼
                                                 并排对比 classic
                                                 vs native histogram
```

客户端不再需要预先设计 bucket 边界，Mimir 直接存储稀疏桶结构，Drilldown 再把它转成可视化。

---

## 总结

**关键结论**

- 上周，在 PromCon EU 2025 上，Prometheus 开发者宣布：经过三年的密集测试与改进，native histograms 现已 stable（稳定）
- 一家金融服务客户 利用 native histograms 动态配置 histogram bucket，从而降低了与 histogram 相关的运维成本与资金成本
- 自那以后，我们看到了从金融服务公司到电商平台等各行各业的广泛采用

**行文脉络**

- 客户为什么选择 native histograms
- GA 版本有哪些新东西

*（本段由正文结构与核心要点自动整理。）*
