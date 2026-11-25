# 对兼容 Prometheus 的时间序列数据库做 benchmark

> 原文标题：Benchmarking Prometheus-compatible time series databases
> 原文链接：https://victoriametrics.com/blog/remote-write-benchmark/
> 发布日期：2022-01-17

---


## 核心要点

- 通常一个 node\_exporter 会产生大约 800 个唯一指标
- 这类测试的默认配置是 targetsCount=1000 与 scrapeInterval=10s，大约产生 80k samples/s
- 800 metrics-per-target 1k targets / 10s = 80k samples/s
- 例如 Prometheus 本身、Cortex、Thanos、M3DB 以及 TimescaleDB
- 自定义协议可以提升效率，但如果其他系统不支持，就会降低可移植性

## 导读

**摘要**：VictoriaMetrics 开发了 Prometheus-benchmark 工具，用于比较不同版本以及使用 remote\_write 协议的其他系统。它用 node\_exporter 生成贴近真实的指标、用 nginx 代理管理高强度的 scrape 负载、并用 vmagent 把数据发送到多个目标端。该工具已被证明对内部测试极具价值，也能帮助社区评估各种可观测性方案的性能，不过真实环境的验证仍然必不可少。（全文分 5 个小节展开。）

---

## Prometheus remote\_write benchmark

不久前，Aliaksandr Valialkin 在 Medium 上发表了一篇文章，[比较 VictoriaMetrics 与 Prometheus 在 scrape 数千个目标时的资源占用](https://valyala.medium.com/prometheus-vs-victoriametrics-benchmark-on-node-exporter-metrics-4ca29c75590f)。他用 [node\_exporter](https://github.com/prometheus/node_exporter) 作为被 scrape 的指标源，这非常贴近大多数真实场景。但那次 benchmark 本身只是一堆脚本，每种测试都要做大量手工工作。

为了在不同 VictoriaMetrics 版本之间、或在 VictoriaMetrics 与其他支持 [Prometheus remote\_write 协议](https://docs.google.com/document/d/1LPhVRSFkGNSuU1fBd81ulhsCPR4hkSZyyBj1SZ8fWOM/edit#heading=h.n0d0vphea3fe)的解决方案之间做内部对比，我们创建了 [Prometheus-benchmark](https://github.com/VictoriaMetrics/prometheus-benchmark)。其思路非常简单：

- 用 `node_exporter` 作为类生产指标的来源；
- 用 `nginx` 作为 `node_exporter` 前面的缓存代理。当发生过多并发 scrape 时，它降低了 `node_exporter` 上的负载；
- 用 `vmagent` 抓取 `node_exporter` 的指标，并通过 Prometheus `remote_write` 协议转发到配置的目标端。如果配置了多个目标端，多个 vmagent 实例会各自独立地把抓取到的数据推送过去。

请注意，该 benchmark 并不从配置的 remote\_write 目标端采集指标。它采集的是自身内部组件——`vmagent` 与 `vmalert`——的指标，供事后检查。被测试的 Prometheus 存储系统的监控是另外单独进行的——参见[这些文档](https://github.com/VictoriaMetrics/prometheus-benchmark#monitoring)。

下图示意 benchmark 的组件拓扑：

```
                        ┌───────────────────────────────────────────────────┐
                        │              prometheus-benchmark                 │
                        │                                                   │
   ┌──────────────┐     │  ┌────────────┐      ┌────────────┐               │
   │node_exporter │◀────┼──│   nginx    │◀─────│  vmagent   │               │
   │  ×N targets  │     │  │ 缓存代理   │      │  scrape    │               │
   │ ~800 metrics │     │  └────────────┘      └──────┬─────┘               │
   └──────────────┘     │                             │ remote_write        │
                        │                             │                     │
                        │        ┌────────────────────┼────────────────┐    │
                        │        │                    │                │    │
                        │   ┌────▼─────┐        ┌─────▼────┐    ┌──────▼──┐ │
                        │   │ 目标端 1 │        │ 目标端 2 │ …  │目标端 N │ │
                        │   │ (VM A)   │        │ (VM B)   │    │         │ │
                        │   └──────────┘        └──────────┘    └─────────┘ │
                        │                                                   │
                        │  ┌────────────┐  可选：vmalert 发起读查询          │
                        │  │  vmalert   │──────────────────────────────▶   │
                        │  └────────────┘                                   │
                        └───────────────────────────────────────────────────┘
```

我们来看最重要的几个配置项。

### 目标数量

[targetsCount](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L10) 定义向 vmagent 的 scrape 配置中添加多少个 node\_exporter 目标（每个都有唯一的 `instance` label）。该参数影响抓取的指标量与 cardinality。通常一个 node\_exporter 会产生大约 800 个唯一指标。

### Scrape 间隔

[scrapeInterval](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L16) 定义每个目标的抓取频率。该参数影响数据摄入速率：间隔越短，摄入速率越高。

### 远端存储

[remoteStorages](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L50) 包含被测试系统的列表，即把抓取到的指标推往何处。如果设置了多个目标端，多个 vmagent 实例会各自把同样的数据推送到多个目标端。

### Churn rate

[scrapeConfigUpdatePercent](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L30) 与 [scrapeConfigUpdateInterval](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L38) 可用于产生非零的 [time series churn rate](https://docs.victoriametrics.com/FAQ.html#what-is-high-churn-rate)，这在 Kubernetes 监控中很典型。

> 💡 **译注**：churn rate（series 变更率）指单位时间内新增/消失的 time series 占比。Kubernetes 中 Pod 频繁创建销毁会让 `pod`、`pod_name` 之类 label 不断出现新值，导致 series 持续增长、索引与内存压力上升。这是与「静态高基数」不同的另一类 cardinality 问题。

## 我们如何使用它？

典型场景是运行多套 VictoriaMetrics 部署，并把它们的地址列在 [remoteStorages](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L50) 一节中。这类测试的默认配置是 `targetsCount=1000` 与 `scrapeInterval=10s`，大约产生 80k samples/s：

`800 metrics-per-target * 1k targets / 10s = 80k samples/s`

我们为每个 remote-write 目标端都配置了独立监控，因此事后可以通过[VictoriaMetrics 官方 Grafana 仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)比较资源占用、数据压缩与整体性能。

## 附加功能：读负载

作为附加功能，helm chart 还包含用于发起读查询的 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 配置。这些是 node\_exporter 的标准[告警规则](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)。运行 vmalert 是可选的，它能让负载更接近生产：指标存储除了接收数据摄入，还要接收类生产的读请求。[告警规则文件](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)可以很方便地替换为自定义规则集。规则求值频率由 [queryInterval](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/f6a69052413618c607758d5469e43e508792aff7/chart/values.yaml#L21) 参数控制。

## 结论

该 benchmark 已被证明对我们的内部测试很有用。我们相信社区在比较不同解决方案、或同一解决方案的不同版本（只要它们通过 Prometheus remote\_write 协议接收数据）时，也能从中受益。例如 [Prometheus 本身](https://prometheus.io/docs/prometheus/latest/storage/#overview)、[Cortex](https://cortexmetrics.io/docs/api/#remote-write)、[Thanos](https://thanos.io/tip/components/receive.md/)、[M3DB](https://github.com/m3db/m3/blob/master/site/content/reference/m3coordinator/api/remote.md) 以及 [TimescaleDB](https://docs.timescale.com/promscale/latest/send-data/prometheus/)。不过我们始终建议：不要盲目相信合成 benchmark，而要在类生产数据上验证这些数字与资源占用。

## 常见问题（Frequently Asked Questions）

### VictoriaMetrics 对 remote write 协议的实现与标准协议有哪些不同，带来了哪些优势？

我们用 vmagent 抓取指标，并通过 Prometheus remote\_write 协议转发。这让团队可以一致地测试 VictoriaMetrics 与其他兼容后端，并比较摄入、资源占用、压缩与性能。

### 在大规模部署中使用自定义 remote write 协议有哪些限制或取舍？

自定义协议可以提升效率，但如果其他系统不支持，就会降低可移植性。为了广泛兼容，我们支持 Prometheus remote\_write，这样更容易与现有的基于 Prometheus 的监控栈集成。

### 这个 Prometheus benchmark 对真实负载（例如 churn、cardinality、scrape 间隔）有多大代表性？

我们的 benchmark 使用 node\_exporter 指标、scrape 间隔、目标数量以及可选的 churn 来模拟类生产负载。尽管如此，我们仍建议用你自己的数据、cardinality、churn、查询负载与 retention 需求来验证结果。

### 优化写入性能会影响查询性能或数据保留成本吗？

会。摄入效率、压缩、scrape 间隔、cardinality 与存储设计都会影响资源占用、查询性能与 retention 成本。我们建议在生产决策之前同时测试写入与读取负载。

### 这些 benchmark 结果可以复现吗？如果可以，怎么做？

可以。我们构建了开源的 Prometheus-benchmark 项目，团队可以用 node\_exporter、nginx、vmagent、remote\_write 目标端以及可选的 vmalert 读查询来运行类似测试。调整目标数量、scrape 间隔、churn 与存储后端即可。

---

## 总结

**关键结论**

- 通常一个 node\_exporter 会产生大约 800 个唯一指标
- 这类测试的默认配置是 targetsCount=1000 与 scrapeInterval=10s，大约产生 80k samples/s
- 800 metrics-per-target 1k targets / 10s = 80k samples/s

**行文脉络**

- Prometheus remote\_write benchmark
- 我们如何使用它？
- 附加功能：读负载
- 结论
- 常见问题（Frequently Asked Questions）

*（本段由正文结构与核心要点自动整理。）*
