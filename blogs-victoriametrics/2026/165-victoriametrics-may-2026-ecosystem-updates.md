# VictoriaMetrics 2026 年 5 月生态更新

> 原文标题：VictoriaMetrics May 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-may-2026-ecosystem-updates/
> 发布日期：2026-06-01

---


## 核心要点

- Bug 修复：本版本包含 15 个 bug 修复
- 该版本包含 15 个 bug 修复与 9 项特性改进，聚焦可靠性、可观测性与 UX
- 一如既往，VictoriaMetrics 在 5 月活跃于社区，参与了两场大型会议
- 改进 vminsert 的 slowness-rerouting：增强了 slowness-rerouting 逻辑，避免「重路由风暴」
- 修复 vmagent 重路由 bug：修复了 vmagent 在使用 -remoteWrite.shardByURL 时出现意外重路由的问题

## 导读

5 月，VictoriaMetrics Observability Stack 包含两个 VictoriaMetrics 版本发布，以及 [VictoriaMetrics Operator 的新 LTS 版本](https://victoriametrics.com/blog/operator-lts/)。（全文分 3 个小节展开。）

---

过去几周我们还发布了两篇深度文章：

- [Airbnb 如何用 OpenTelemetry 与 vmagent 构建高吞吐 metrics pipeline](https://victoriametrics.com/blog/how-airbnb-built-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent/)：深入讲解 Airbnb 如何用 vmagent 搭建大规模聚合 pipeline。
- [多级可观测性：应对多样化工作负载的实用方案](https://victoriametrics.com/blog/multi-tier-observability-a-practical-way-to-handle-diverse-workloads/)：一套实用架构，用于处理多样化工作负载，而不必把所有信号都塞进同一条存储与查询路径。

本期发布综述涵盖以下组件的更新：

- [VictoriaMetrics](#vm)

## VictoriaMetrics v1.144.0 带来大量 bugfix 与改进

该版本包含 15 个 bug 修复与 9 项特性改进，聚焦可靠性、可观测性与 UX。

- 改进 VMUI Top Queries 体验：[VMUI](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui) 中 Top Queries 特性的用户体验得到增强。
- vmagent 优雅关闭（graceful shutdown）：[vmagent](https://docs.victoriametrics.com/victoriametrics/vmalert/) 在优雅关闭时现在会先排空内存队列，再回退到持久化队列，从而减少投递延迟，帮助避免对 alert 与 recording rule 造成干扰。
- 改进 [vminsert](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#) 的 slowness-rerouting：增强了 slowness-rerouting 逻辑，避免「重路由风暴」。
- VMUI Raw Query 调试：VMUI Raw Query 现在会显示 NaN、stale marker 与 null 值，便于调试。
- 修复 vmagent 重路由 bug：修复了 vmagent 在使用 `-remoteWrite.shardByURL` 时出现意外重路由的问题。
- VMUI 图表 tooltip：图表 tooltip 现在展示精确数值而不做四舍五入，便于精确检视 metric。
- Bug 修复：本版本包含 15 个 bug 修复。
- 使用体验改进：多项小的体验优化。

阅读 [changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11440) 了解全部变更。

> 💡 **译注**：`stale marker`（staleness marker）是 Prometheus 数据模型里的一种特殊 marker：当某个 scrape target 消失或不再上报某条 time series 时，系统会写入一个 stale marker，让查询立刻返回「无数据」而不是继续返回最后一次的旧值（默认 lookback 窗口内的旧值会造成「数据还在」的假象）。VMUI 把这个 marker 显式显示出来，等于把「为什么图在这里断了」的原因直接暴露给用户。

## VictoriaMetrics v1.143.0 发布，原生支持 Prometheus histogram

- [Prometheus native histogram](https://prometheus.io/docs/specs/native_histograms/) 支持：VictoriaMetrics 现在可以在 vmagent、单机版与 cluster 部署中写入 Prometheus native histogram。写入过程中，native histogram 会被自动转换为 VictoriaMetrics 的 [histogram 格式](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#histogram)，并以经典 histogram series（`_count`、`_sum`、`_bucket`）的形式暴露，可以用 [`histogram_quantile()`](https://docs.victoriametrics.com/victoriametrics/metricsql/#histogram_quantile) 等标准函数查询。
- Bug 修复与改进：本版本包含多项 bug 修复与小的体验优化。

阅读 [changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11430) 了解更多。

下图示意 native histogram 在 VictoriaMetrics 中的转换与查询路径：

```
  应用 / SDK                vmagent / vminsert             存储与查询
┌────────────────┐      ┌──────────────────────┐      ┌────────────────────┐
│ OTLP / expo    │      │  接收 native        │      │  按 VictoriaMetrics │
│ native         │─────▶│  histogram          │─────▶│  histogram 格式存储 │
│ histogram      │      │        │             │      └─────────┬──────────┘
└────────────────┘      │        ▼             │                │
                        │  转换为经典         │                ▼
                        │  histogram series    │      ┌────────────────────┐
                        │  _count / _sum /     │      │ histogram_quantile()│
                        │  _bucket             │      │ 等 MetricsQL 函数   │
                        └──────────────────────┘      └────────────────────┘
```

## 社区动态

一如既往，VictoriaMetrics 在 5 月活跃于社区，参与了两场大型会议：

- **Observability Summit North America**：我们与工程师和从业者一起讨论可观测性的最新趋势，分享关于处理多样化工作负载与构建可扩展监控方案的见解。
- **Linux NorthWest Fest**：我们在这场区域性的盛会上与 Linux 社区交流，结识了依赖 VictoriaMetrics 满足监控需求的开发者与系统管理员。

展望未来，我们期待参与：

- **SouthEast Linux Fest (SELF)**：2026 年 6 月 12-14 日，北卡罗来纳州 Charlotte。欢迎来与东南部 Linux 社区交流，了解 VictoriaMetrics 如何在大规模下支撑可靠、高性价比的监控。
- **DevConf.cz**：6 月 18-19 日，捷克布尔诺。VictoriaMetrics 团队将在为期两天的会议中带来 4 场演讲。这些分享展示 VictoriaMetrics 在大规模数据分析、OpenTelemetry 集成、智能异常检测与社区参与方面的专业能力。

我们下个月的综述再见。感谢阅读！

---

## 总结

**关键结论**

- Bug 修复：本版本包含 15 个 bug 修复
- 该版本包含 15 个 bug 修复与 9 项特性改进，聚焦可靠性、可观测性与 UX
- 一如既往，VictoriaMetrics 在 5 月活跃于社区，参与了两场大型会议

**行文脉络**

- VictoriaMetrics v1.144.0 带来大量 bugfix 与改进
- VictoriaMetrics v1.143.0 发布，原生支持 Prometheus histogram
- 社区动态

*（本段由正文结构与核心要点自动整理。）*
