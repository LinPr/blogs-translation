# 在 OTel Demo 中用 VictoriaMetrics 实现全栈可观测性

> 原文标题：Full-Stack Observability with VictoriaMetrics in the OTel Demo
> 原文链接：https://victoriametrics.com/blog/victoriametrics-full-stack-observability-otel-demo/
> 发布日期：2025-09-10

---


## 核心要点

- 统一的技术栈也降低了复杂度，因为不再需要为 metrics、logs 和 traces 分别维护独立系统
- 这样做，开发者不仅能加深对 OpenTelemetry 的理解，还能亲身感受用 VictoriaMetrics 实现简单而有效的统一可观测性是什么样子
- 为了展示新功能，我们在 demo 中提供了几个示例
- 如果所选服务产生日志，这些日志会与 metrics 并排显示，为排查和分析提供有价值的上下文
- OTel me more about Traces: Introducing VictoriaMetrics' Trace Analyzer

## 导读

下图示意数据从 Astronomy Shop 经 OTel Collector 分流到三种存储、再汇入 Grafana 的链路：（全文分 4 个小节展开。）

---

```
  ┌──────────────────────────────────────────────────┐
  │  Astronomy Shop 微服务                           │
  │  (OTel SDK 自动/手动插桩)                        │
  │  frontend / checkout / cart service …            │
  └─────────────────────────┬────────────────────────┘
                             │ OTLP（metrics / logs / traces）
                             ▼
  ┌──────────────────────────────────────────────────┐
  │   OpenTelemetry Collector                        │
  │   receiver → processor → exporter                │
  │   spanmetrics connector                          │
  └─────────┬─────────────┬───────────────┬──────────┘
            │             │               │
            ▼             ▼               ▼
     ┌────────────┐┌────────────┐┌────────────────┐
     │Victoria    ││Victoria    ││VictoriaTraces  │
     │Metrics     ││Logs        ││                │
     │metrics     ││logs        ││traces          │
     └──────┬─────┘└──────┬─────┘└────────┬───────┘
            │             │               │
            └─────────────┼───────────────┘
                          ▼
             ┌──────────────────────────┐
             │       Grafana            │
             │  VM / VL / Jaeger DS     │
             └──────────────────────────┘
```

## 对生态的意义

这次集成的价值不止于方便。通过把仅含 Prometheus 的环境替换为全栈 VictoriaMetrics 后端，这个 demo 现在更贴近生产就绪的可观测性架构。
[VictoriaMetrics](https://docs.victoriametrics.com/quick-start/)以可扩展性、成本效益和[性能](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/)著称，这意味着开发者在 demo 中学到的经验可以直接应用到真实环境。统一的技术栈也降低了复杂度，因为不再需要为 metrics、logs 和 traces 分别维护独立系统。

为了展示新功能，我们在 demo 中提供了几个示例。开发者可以在 Grafana 中运行 MetricsQL 查询来分析应用性能，检查结构化日志来调试服务行为，并跟踪跨微服务的分布式 traces 来理解请求流。这些功能共同营造出比以往更丰富、更整体的学习体验。

## OpenTelemetry Collector Dashboard

> 💡 **译注**：`spanmetrics` connector 是 Collector 中的一种 connector——它同时充当 exporter 与 receiver，把收到的 spans 就地聚合成 RED metrics（请求数、错误数、耗时）后再从 pipeline 前端吐出，因此不需要额外部署 Prometheus 之类的抓取端。

增强版 demo 的一个重要组成部分是 **OpenTelemetry Collector Grafana dashboard**。这个 dashboard 通过展示由 OpenTelemetry Collector 中 `spanmetrics` connector 派生的 RED metrics——rate、errors、duration——提供系统关键性能指标的统一视图。开发者可以选择感兴趣的服务，并立即查看其 RED metrics，以评估性能和可靠性。如果所选服务产生日志，这些日志会与 metrics 并排显示，为排查和分析提供有价值的上下文。此外，各个服务产生的自定义 metrics 也被整合进同一视图，进一步丰富可观测性全景。值得注意的是，由于遥测聚合的特性，首次启动 demo 后，图表 panel 可能需要几分钟才能显示有意义的数据。

因此，这个 dashboard 是开发者的关键入口，把 metrics 和 logs 汇聚到单一界面，并展示了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 与 [VictoriaMetrics 后端](https://docs.victoriametrics.com/guides/getting-started-with-opentelemetry/)配合时如何生成可行动的洞察。

## 结论

OpenTelemetry Astronomy Shop demo 的 VictoriaMetrics fork 通过整合 VictoriaMetrics、VictoriaLogs 和 VictoriaTraces，让你得以一窥 VictoriaMetrics 可观测性栈。我们邀请社区探索这个 [demo](https://github.com/VictoriaMetrics-Community/opentelemetry-demo)，体验扩展后的能力，并为后续改进做出贡献。

这样做，开发者不仅能加深对 OpenTelemetry 的理解，还能亲身感受用 VictoriaMetrics 实现**简单而有效的统一可观测性**是什么样子。

查看我们的 VictoriaMetrics、VictoriaLogs、VictoriaTraces 了解更多细节，并加入我们的[社区](https://victoriametrics.com/community/)。如果你发现任何过时内容或有疑问，欢迎联系我们。你可以在 [LinkedIn](https://www.linkedin.com/in/diana-todea-b2a79968/) 上私信我。

## 相关文章

- [OTel me more about Traces: Introducing VictoriaMetrics' Trace Analyzer](https://medium.com/@dianatodea/otel-me-more-on-traces-introducing-victoriametrics-trace-analyzer-3db76d8a2bb2)
- [I played with OTel and I liked it](https://medium.com/@dianatodea/i-played-with-otel-and-i-liked-it-a69af868568b)

---

## 总结

**关键结论**

- 统一的技术栈也降低了复杂度，因为不再需要为 metrics、logs 和 traces 分别维护独立系统
- 这样做，开发者不仅能加深对 OpenTelemetry 的理解，还能亲身感受用 VictoriaMetrics 实现简单而有效的统一可观测性是什么样子
- 为了展示新功能，我们在 demo 中提供了几个示例

**行文脉络**

- 对生态的意义
- OpenTelemetry Collector Dashboard
- 结论
- 相关文章

*（本段由正文结构与核心要点自动整理。）*
