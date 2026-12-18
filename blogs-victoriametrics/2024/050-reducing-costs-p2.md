# 如何降低监控开销：更聪明地对待数据

> 原文标题：How to reduce expenses on monitoring: be smarter about data
> 原文链接：https://victoriametrics.com/blog/reducing-costs-p2/
> 发布日期：2024-06-06

---


## 核心要点

- 相比默认的 Prometheus remote_write 协议，该用户实现了 4.5 倍的网络使用降低，直接影响了其云厂商账单
- 该指标上最「昂贵」的 label 是 grpc_method，它有 63 个唯一值
- 在最近 30 天的数据上执行这条查询大约需要 4 秒
- 30 天的查询执行需要 4 秒
- 继续查看追踪结果，可以看到 91% 的时间花在 vmselect 上，用于聚合 约 9400 条 series、包含 1300 万个数据样本的数据

## 导读

*本文另有[演讲录像](https://www.youtube.com/watch?v=lnVnF79XdoE&ab_channel=NETWAYS)与[幻灯片](https://www.slideshare.net/RomanKhavronenko/how-to-reduce-expenses-on-monitoringpdf)。*（全文分 6 个小节展开。）

---

由于需要处理的数据量巨大，监控可能变得昂贵。本文将介绍存储与处理监控指标以降低成本的最佳方式，以及 VictoriaMetrics 能提供什么帮助。

本文只涉及开源方案。VictoriaMetrics [以开源为荣](https://victoriametrics.com/blog/bsl-is-short-term-fix-why-we-choose-open-source/)。如果你熟悉 Prometheus、Thanos、Mimir 或 VictoriaMetrics，会更容易从本文获益。

---

在[上一篇](https://victoriametrics.com/blog/reducing-costs-p1/)中，你看到了用 VictoriaMetrics 替换 Prometheus 如何让监控更高效。如果说那相当于换一辆更快的车来赢更多比赛，那么本篇你将学到如何成为更好的车手——通过对数据更聪明地处理。

## 用查询追踪定位瓶颈

[PostgreSQL](https://www.postgresql.org/) 的用户可能熟悉 [EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html)，这个命令用于洞察数据库将如何执行查询。`EXPLAIN ANALYZE` 提供的信息有助于弄清查询为什么慢，以及可以怎样加速。

VictoriaMetrics 有一个非常类似的工具，称为[查询追踪（query tracing）](https://docs.victoriametrics.com/victoriametrics/#query-tracing)。
查询追踪精确展示查询处理过程中时间花在哪里，让加速 VictoriaMetrics 查询不再靠猜。如果你想动手试试查询追踪，可访问 [play.victoriametrics.com](https://play.victoriametrics.com/) 亲自体验。

以下面这条查询为例：

```
sum(rate(grpc_server_handled_total[5m]))
```

在最近 **30 天**的数据上执行这条查询大约需要 **4 秒**：

[](https://victoriametrics.com/blog/reducing-costs-p2/trace-1.webp)30 天的查询执行需要 4 秒。我们能弄清原因吗？

为了弄清原因，我们可以在 UI 中打开 `Trace query` 开关后重新执行查询。这会返回 VictoriaMetrics 处理该查询所经历的各个步骤，以及每一步的耗时：

[](https://victoriametrics.com/blog/reducing-costs-p2/trace-2.webp)启用追踪后的 30 天查询。

在上面的截图中，蓝色条表示每一步所占时间的百分比。子步骤通过缩进表示，每个步骤的绝对耗时显示在步骤下方。除了在 UI 中可见，追踪信息还会以 JSON 形式发送，这意味着你也可以用程序化方式分析追踪结果。

继续查看追踪结果，可以看到 **91%** 的时间花在 `vmselect` 上，用于聚合 **约 9400 条 series**、包含 **1300 万个数据样本**的数据：

[](https://victoriametrics.com/blog/reducing-costs-p2/trace-3.webp)30 天查询：处理 9.4K 条 series，1300 万个数据样本。

`vmselect` 是 VictoriaMetrics 的[查询处理前端](https://docs.victoriametrics.com/cluster-victoriametrics/#architecture-overview)，在[演练环境](https://play.victoriametrics.com/)中它只分配了一个 CPU。可见这条查询慢的原因，是在单个 CPU 上处理了海量数据。因此要加速查询，我们有两个选择：

1. 给 `vmselect` 分配更多资源
2. **更聪明地对待数据**

下一节我们来看 [cardinality explorer](https://docs.victoriametrics.com/victoriametrics/#cardinality-explorer)——一个帮助我们了解已存储数据量、并找出可以在哪里裁剪数据的工具。

## Cardinality explorer

为什么上面那条查询会返回超过 **9000 条 [time series](https://docs.victoriametrics.com/keyconcepts/#time-series)** 以及如此多的 [samples](https://docs.victoriametrics.com/keyconcepts/#raw-samples)？
要理解我们的数据，可以使用 **cardinality explorer** 这个工具，它可通过 VictoriaMetrics UI 访问。对跟随[演练环境](https://play.victoriametrics.com/)操作的读者，可以通过「Explore」>「Explore cardinality」打开。

[](https://victoriametrics.com/blog/reducing-costs-p2/cardinality-explorer-1.webp)Cardinality explorer 视图。

Cardinality explorer 展示 VictoriaMetrics 中已存储指标的相关信息。
默认视图按 time series 数量列出排名靠前的 [metric names](https://docs.victoriametrics.com/keyconcepts/#structure-of-a-metric)，从上面的截图可以看到，`grpc_server_handled_total` 是我们存储的规模最大的指标之一。

你可能会注意到 cardinality explorer 报告它只有 **1500 条 time series**。这是因为 cardinality explorer 展示的是单日视图，而我们之前执行的查询覆盖了 **30 天**。
随着时间推移、应用不断部署与重新部署，旧的 time series 变为非活跃、新的 time series 被创建。这一效应称为 [churn rate](https://docs.victoriametrics.com/faq/#what-is-high-churn-rate)，它使随时间存储的 time series 数量不断增加。

点击指标名会进入下钻视图，展示该指标存储的标签。下面是 `grpc_server_handled_total` 的下钻结果：

[](https://victoriametrics.com/blog/reducing-costs-p2/cardinality-explorer-2.webp)Cardinality explorer：`grpc\_server\_handled\_total` 指标详情。

该指标上最「昂贵」的 [label](https://docs.victoriametrics.com/keyconcepts/#labels) 是 `grpc_method`，它有 63 个唯一值。63 听起来不算多，但一个指标需要存储的唯一 time series 数量（即 [cardinality](https://docs.victoriametrics.com/keyconcepts/#cardinality)）是由各 label 的唯一值数量**相乘**计算出来的。这意味着 `grpc_method` 让我们这条查询需要检索的 time series 数量**放大了 63 倍**。

我们最初执行的查询并不需要 `grpc_method` 提供的精度。既然不需要这个特定的 label，我们就可以去掉它，查询会显著变快。在处理 time series 数据库时，把 cardinality 控制在合理范围是一项强大的手段。更多内容见我们的 [cardinality explorer 博文](https://victoriametrics.com/blog/cardinality-explorer/)。

Cardinality explorer 可以帮你识别：

- **series 数量最多**的 **metric name**
- **series 数量最多**的 **label**
- 在选定 label 下 **series 数量最多**的 **value**
- **series 数量最多**的 **label=name 组合**
- **唯一值数量最多**的 **label**

Cardinality explorer 为「我们想分析的指标为什么昂贵」提供了有价值的洞察，并给出降低成本的线索。它在 VictoriaMetrics 中默认可用；从 VictoriaMetrics [v1.94.0](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/4320) 起，你甚至可以用 cardinality explorer 来查询 Prometheus。

## 流式聚合 vs recording rules

使用 Prometheus 时，你可能会用 [recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) 来提升查询速度。Recording rules 通过创建一组新的、time series 数量更少的指标来预聚合数据。查询预聚合后 series 更少的指标，比查询原始指标更快。

[](https://victoriametrics.com/blog/reducing-costs-p2/stream-aggregation-1.webp)Recording rules 概念：数据先落库，再由 Ruler 聚合。

Recording rules 作用于**已经写入数据库**的数据，并把聚合后的版本写回数据库。这意味着 recording rules **增加了**你需要存储的数据总量。Recording rules 需要按间隔周期执行，也会给数据库带来额外负载。

VictoriaMetrics 提供了 recording rules 的替代方案——[流式聚合（streaming aggregation）](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)。
流式聚合与 recording rules 概念相似，区别在于聚合发生在数据进入数据库**之前**。

[](https://victoriametrics.com/blog/reducing-costs-p2/stream-aggregation-2.webp)流式聚合概念：数据入库前先聚合。

在写入之前就完成聚合，你最终只存储之后会查询的数据。下面是 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 中流式聚合的配置示例：

```
- match: "grpc_server_handled_total"   # time series selector
  interval: "2m"                       # on 2m interval
  outputs: [ "total" ]                 # aggregate as counter
  without: [ "grpc_method" ]           # group without label

# Result:
#   grpc_server_handled_total:2m_without_grpc_method_total
```

上面的配置已在[演练环境](https://play.victoriametrics.com/)中可用，跟随操作的读者可以直接查询。查询这个指标而不是未聚合的指标，可把耗时从 **4 秒**降到**零点几秒**：

[](https://victoriametrics.com/blog/reducing-costs-p2/stream-aggregation-3.webp)对比查询原始指标与流式聚合产出的指标。

流式聚合既省钱又加速查询：

1. 在数据写入远端存储之前，以流式模式聚合流入的 samples
2. 既适用于来自任意[受支持的数据摄取协议](https://docs.victoriametrics.com/victoriametrics/#how-to-import-time-series-data)的指标，也适用于从 [Prometheus 兼容目标](https://docs.victoriametrics.com/victoriametrics/#how-to-scrape-prometheus-exporters-such-as-node-exporter)抓取的指标
3. 是 [statsd 的替代方案](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/#statsd-alternative)
4. 是 [recording rules 的替代方案](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/#recording-rules-alternative)
5. [减少存储的 sample 数量](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/#reducing-the-number-of-stored-samples)
6. [减少存储的 series 数量](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/#reducing-the-number-of-stored-series)
7. 兼容任何支持 Prometheus remote write 协议的工具

流式聚合可在 VictoriaMetrics 生态中的指标采集器 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 中使用。与 Prometheus 标准的兼容性意味着 vmagent 与流式聚合可以配合 Prometheus 或任何其他支持 Prometheus remote-write 协议的系统使用。

更多内容见[流式聚合文档](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)。

## 减少有效数字

涉及[浮点运算](https://en.wikipedia.org/wiki/Floating-point_arithmetic)的操作往往会产生[熵](https://en.wikipedia.org/wiki/Entropy_(information_theory))很高、带有[测量误差](https://en.wikipedia.org/wiki/Observational_error)或[虚假精度](https://en.wikipedia.org/wiki/False_precision)的结果。

例如，我们来看一条计算平均 CPU 使用率的常见 recording rule：

```
rules:
  - record: instance:cpu_utilization:ratio_avg
    expr: 100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)
```

这条 recording rule 在[演练环境](https://play.victoriametrics.com/select/accounting/1/6a716b0f-38bc-4856-90ce-448fd713e3fe/prometheus/graph/#/?g0.expr=100+-+%28avg+by+%28instance%29+%28rate%28node_cpu_seconds_total%7Bmode%3D%22idle%22%7D%5B1m%5D%29%29+*+100%29&g0.range_input=30m&g0.end_input=2024-06-05T10%3A54%3A48&g0.tab=1&g0.relative_time=last_30_minutes)上会产生如下结果：

```
{"instance":"10.71.0.8:9101"}   37.12491991997818	
{"instance":"10.142.0.48:9100"} 37.12499331333188	
```

如果问你上面的结果里哪个实例消耗的 CPU 更多，你很可能会逐位比较，在第一个不同的数字处停下。同样，如果问你实例 `10.71.0.8:9101` 的平均消耗是多少，你很可能会说 37%，而不是 37.12491991997818%。这两种情况下，我们都不需要数字的完整「长度」就能给出答案。但如果存储这样值的 sample，由于数值熵很高，会严重损害压缩率。

VictoriaMetrics 允许你配置希望保留的[有效数字](https://en.wikipedia.org/wiki/Significant_figures)位数。减少有效数字位数会减少可能的取值数量，让两个值相等的概率更高，从而提升所采集指标的压缩率。

根据[这篇博文](https://medium.com/@romanhavronenko/victoriametrics-how-to-migrate-data-from-prometheus-filtering-and-modifying-time-series-6d40cea4bf21)中描述的测试，从 13 位有效数字降到 8 位，可把每个 sample 的压缩后大小从 **1.2B** 降到 **0.8B**，为网络带宽/磁盘使用节省**三分之一**。如果把上面的第一个 sample 设为 8 位有效数字，它会从 `37.12491991997818` 变为 `37.12492`。对大多数应用而言，这点精度损失几乎察觉不到。

## 节省网络成本

网络使用也是监控开销的一部分。在同一云厂商的同一网络区域内通常免费，但跨可用区（Availability Zone）之间就要付费。

[](https://victoriametrics.com/blog/reducing-costs-p2/network-1.webp)可用区之间的网络流量。

这意味着，如果你想搭建高可用的监控平台，就必须跨区发送流量。而这类流量的价格取决于云厂商的计费，可能成为月度账单中相当大的一部分。

VictoriaMetrics [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 使用增强版 Prometheus remote-write 协议，压缩效果更好：

[](https://victoriametrics.com/blog/reducing-costs-p2/network-2.webp)切换到 VictoriaMetrics 原生 `remote\_write` 协议后的网络流量变化。

上图是一位 VictoriaMetrics 客户切换为 VictoriaMetrics 原生 `remote_write` 协议前后的网络使用截图。相比默认的 Prometheus `remote_write` 协议，该用户实现了 **4.5 倍**的网络使用降低，直接影响了其云厂商账单。

除了开箱即得的小网络占用，VictoriaMetrics 还可以通过牺牲 CPU、延迟或精度来换取更低的网络使用：

| 设置 | 取舍 |
| --- | --- |
| **remoteWrite.vmProtoCompressLevel** | 提高压缩级别，代价是更高的 CPU 使用 |
| **remoteWrite.maxBlockSize**、**remoteWrite.maxRowsPerBlock**、**remoteWrite.flushInterval** | 增大批大小以获得更好的压缩率，代价是延迟 |
| **remoteWrite.significantFigures**、**remoteWrite.roundDigits** | 降低精度/熵，获得更好的压缩率 |

更多内容，我们专门写了一篇博文讲[用 VictoriaMetrics 节省网络成本](https://victoriametrics.com/blog/victoriametrics-remote-write/)。

下图示意流式聚合相对 recording rules 在数据流位置上的关键差别：

```
   Recording rules（Prometheus / vmalert）
   ┌────────┐   scrape   ┌──────────────┐  write   ┌──────────────┐
   │ target │───────────▶│  采集端       │─────────▶│   TSDB       │
   └────────┘            └──────────────┘          │  原始 series  │
                                                   └──────┬───────┘
                                                          │ 周期评估规则
                                                   ┌──────▼───────┐
                                                   │   Ruler      │
                                                   └──────┬───────┘
                                                          │ 写回聚合结果
                                                   ┌──────▼───────┐
                                                   │   TSDB       │
                                                   │  原始 + 聚合  │ ← 数据量增加
                                                   └──────────────┘

   Streaming aggregation（vmagent）
   ┌────────┐   scrape   ┌────────────────────┐  write  ┌──────────────┐
   │ target │───────────▶│ vmagent            │────────▶│   TSDB       │
   └────────┘            │ 入库前按 2m 聚合     │         │  只有聚合结果 │ ← 数据量减少
                         │ without grpc_method │         └──────────────┘
                         └────────────────────┘
```

> 💡 **译注**：cardinality 是按 label 唯一值数量**相乘**而非相加增长的。上例中 `grpc_method` 的 63 个取值会把 series 数量放大 63 倍——这就是「加一个高基数 label，成本指数上升」的机制。因此降低 cardinality 最有效的做法往往不是删 series，而是**删掉或聚合掉那些高基数、却对查询结论没有贡献的 label**（如 `grpc_method`、`pod_name`、`request_id`）。

## 结论

监控可能成本高昂，并造成沉重的工程负担。VictoriaMetrics 帮你开箱降低监控成本，而小幅的配置调整还能进一步减少开销。更重要的是，VictoriaMetrics 完全开源，并且可以获得来自编写它的团队的支持。

本文最初是 stackconf 2023 上的一场演讲。你可以在 YouTube 上[观看演讲](https://www.youtube.com/watch?v=lnVnF79XdoE)，或[阅读幻灯片](https://www.slideshare.net/RomanKhavronenko/how-to-reduce-expenses-on-monitoringpdf)。
这个 [YouTube 播放列表](https://www.youtube.com/playlist?list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)收录了我们团队的更多分享。

- [performance](https://victoriametrics.com/blog/tags/performance/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [cost-efficient monitoring](https://victoriametrics.com/blog/tags/cost-efficient-monitoring/)

---

## 总结

**关键结论**

- 相比默认的 Prometheus remote_write 协议，该用户实现了 4.5 倍的网络使用降低，直接影响了其云厂商账单
- 该指标上最「昂贵」的 label 是 grpc_method，它有 63 个唯一值
- 在最近 30 天的数据上执行这条查询大约需要 4 秒

**行文脉络**

- 用查询追踪定位瓶颈
- Cardinality explorer
- 流式聚合 vs recording rules
- 减少有效数字
- 节省网络成本
- 结论

*（本段由正文结构与核心要点自动整理。）*
