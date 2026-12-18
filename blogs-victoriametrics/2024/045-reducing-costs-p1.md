# 如何降低监控开销：用 VictoriaMetrics 替换 Prometheus

> 原文标题：How to reduce expenses on monitoring: Swapping in VictoriaMetrics for Prometheus
> 原文链接：https://victoriametrics.com/blog/reducing-costs-p1/
> 发布日期：2024-02-13

---


## 核心要点

- 1000 个 Node Exporter 目标，用于模拟1000 个实例的监控，每个目标暴露约 1200 条唯一 time series
- 如何生成每秒 1 亿个采样点的生产级数据
- 在相同的告警规则列表与相同数据集下，VictoriaMetrics 平均比 Prometheus 快 16 倍
- 这意味着 VictoriaMetrics 服务查询所需时间的中位数，比 Prometheus 的平均时间快 16 倍
- 到 99 分位（即最慢的查询）时差距收窄，但 VictoriaMetrics 仍快 1.9 倍

## 导读

*本文另有[演讲录像](https://www.youtube.com/watch?v=lnVnF79XdoE&ab_channel=NETWAYS)与[幻灯片](https://www.slideshare.net/RomanKhavronenko/how-to-reduce-expenses-on-monitoringpdf)。*（全文分 1 个小节展开。）

---

由于需要处理的数据量巨大，监控可能变得昂贵。本文将介绍存储与处理监控指标以降低成本的最佳方式，以及 VictoriaMetrics 能提供什么帮助。

本文只涉及开源方案。VictoriaMetrics [以开源为荣](https://victoriametrics.com/blog/bsl-is-short-term-fix-why-we-choose-open-source/)。如果你熟悉 Prometheus、Thanos、Mimir 或 VictoriaMetrics，会更容易从本文获益。

本系列第二篇见——[如何降低监控开销：更聪明地对待数据](https://victoriametrics.com/blog/reducing-costs-p2/)。

---

在讨论如何降低监控开销之前，我们先要理解监控系统。下面是一个典型的监控架构：

[](https://victoriametrics.com/blog/reducing-costs-p1/pull-model.webp)[pull 模型](https://docs.victoriametrics.com/keyconcepts/#pull-model)监控示例

在上述架构中，有一个**监控系统**负责周期性地从**它已知的服务**中**抓取指标**。这种架构被称为 [pull 模型](https://docs.victoriametrics.com/keyconcepts/#pull-model)，因为监控系统主动**拉取**数据。pull 模型由 Prometheus 推广，VictoriaMetrics 同样支持。

与 pull 模型互补的是 [push 模型](https://docs.victoriametrics.com/keyconcepts/#push-model)：

[](https://victoriametrics.com/blog/reducing-costs-p1/push-model.webp)[push 模型](https://docs.victoriametrics.com/keyconcepts/#push-model)监控示例

**push 模型**是 pull 模型的逆过程。在 push 模型中，**应用知道监控系统的存在**，并负责把指标推送给它。VictoriaMetrics 从一开始就支持 push 模型，Mimir 也支持，最近 Prometheus 也[引入了支持](https://prometheus.io/docs/prometheus/latest/feature_flags/#remote-write-receiver)（通过 feature flag 开启）。

两种模型可以混用：

[](https://victoriametrics.com/blog/reducing-costs-p1/mixed-model.webp)混合模型监控示例：push 与 pull

在混合拓扑中，通常有一个 agent 负责收集指标，作用类似 pull 模型中的监控系统。agent 会尽可能部署在靠近应用的位置，理想情况下在同一集群内。收集完指标后，agent 负责把它们发送给监控系统，就像 push 模型中的应用那样。

无论选择哪种架构，月底你的基础设施账单都由四个因素构成：

- CPU
- 内存
- 磁盘
- 网络

让系统更高效，有点像想赢更多赛车比赛：你有几条通往胜利的路——**要么换一辆更快的车，要么成为更好的车手，或者两者兼得**。
在监控语境里，「更快的车」意味着使用更高效的软件，「更好的车手」意味着运用技巧减少监控系统需要做的工作。在本系列博文中，你会看到如何用这两种不同路径来**降低开销**。

下图示意 pull、push 与混合三种拓扑的差别：

```
   Pull（Prometheus / VictoriaMetrics）        Push（vmagent / OTel Collector）
   ┌──────────────┐      scrape      ┌───────┐   ┌──────────────┐  remote_write  ┌───────────┐
   │ 监控系统      │────────────────▶│ app 1 │   │ agent        │───────────────▶│ 监控系统   │
   │ (scrape 配置) │────────────────▶│ app 2 │   │ (尽量靠近应用)│                │           │
   └──────────────┘────────────────▶│ app N │   └──────────────┘                └───────────┘
        ▲ 主动拉                        └───────┘        ▲ 应用/agent 主动推
        │                                                 │
        └──────────── 混合：agent 先拉后推 ────────────────┘
```

## 用 VictoriaMetrics 替换 Prometheus

「换一辆更快的车」在监控里对应的是：把当前数据库换成更高效的那一个。本节来看用 VictoriaMetrics 替换 Prometheus。

VictoriaMetrics 是 Prometheus 的 drop-in replacement（直接替换），几乎不需要改配置。很多情况下直接换二进制就能跑。如果你想在自己的系统里试用 VictoriaMetrics，可参考[文档](https://docs.victoriametrics.com/victoriametrics/#how-to-scrape-prometheus-exporters-such-as-node-exporter)。

### 基准测试设置

为做基准测试，我们使用前面博文已多次提到的 [Remote write benchmark](https://github.com/VictoriaMetrics/prometheus-benchmark) 工具：

- [如何生成每秒 1 亿个采样点的生产级数据](https://victoriametrics.com/blog/benchmark-100m/)
- [Grafana Mimir 与 VictoriaMetrics：性能测试](https://victoriametrics.com/blog/mimir-benchmark/)

该基准测试原本是为**推送**数据的时间序列数据库设计的。虽然 Prometheus 同时支持 **push** 与 **pull** 模型，但其 pull 模型目前看起来高效得多、优化得好得多。为了让测试公平，我们把 Prometheus 和 VictoriaMetrics single-node 都配置为使用同一份配置抓取同一批目标，并执行同一批由独立 [ruler](https://docs.victoriametrics.com/victoriametrics/vmalert/) 生成的查询：

[](https://victoriametrics.com/blog/reducing-costs-p1/benchmark-architecture.webp)用于测试 VictoriaMetrics 与 Prometheus 读写负载的基准套件架构。基准仓库见[此处](https://github.com/VictoriaMetrics/prometheus-benchmark/tree/vmsingle#prometheus-benchmark)

本次基准测试的部分规格如下：

- VictoriaMetrics 与 Prometheus 运行在相同规格的实例上（**3 vCPU、12 GiB RAM**）；
- **1000 个 Node Exporter 目标**，用于[模拟](https://victoriametrics.com/blog/benchmark-100m/)**1000 个实例**的监控，每个目标暴露约 **1200** 条唯一 [time series](https://docs.victoriametrics.com/keyconcepts/#time-series)；
- **15s** 的 scrape 间隔，决定抓取目标的频率。
  对 1000 个目标、每个 1200 条 time series，摄取速率约为 `1000 * 1200 / 15s = 80K samples/s`；
- **30s** 的规则评估间隔，决定发出读查询的频率。
  对[这组规则](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)，基准测试约每秒产生 1 个读请求；
- 每 10 分钟 **5%** 的 [churn rate](https://docs.victoriametrics.com/faq/#what-is-high-churn-rate)，决定 10 分钟内有多少目标会改变标签。换句话说，每 10 分钟将产生 `1000 targets * 5% * 1200 = 60K` 条新 time series。

上面的 **churn rate** 模拟指标目标随时间变化的情况。在监控 Kubernetes 上部署的应用时，这一点尤其值得关注。Kubernetes 有 pod 的概念，pod 是应用的一种临时实例。
每当应用发布新版本或需要重启，就会创建新的 pod。
由于每个 pod 的名字都是随机生成的，重建 pod 就等于创建了一个新的指标目标，并使旧目标失效。

### 结果

本次实验运行了**七天**。Prometheus 与 VictoriaMetrics 的系统指标被记录在 Grafana 快照中，见[此处](https://snapshots.raintank.io/dashboard/snapshot/kwnklT14O2BlOcYbA12kH4S245zMgHfM?orgId=2)。

平均而言，Prometheus 与 VictoriaMetrics 的摄取速率都在 **约 80 K samples/second**：

[](https://victoriametrics.com/blog/reducing-costs-p1/ingestion-rate.webp)基准测试期间 VictoriaMetrics 与 Prometheus 的 samples/s 摄取速率

数据库最近写入或读取过数据的 time series 集合，被称为[活跃 time series](https://docs.victoriametrics.com/faq/#what-is-an-active-time-series)集合。通常，活跃 time series 的数量对内存使用影响最大。下图展示了本次基准测试期间 Prometheus 与 VictoriaMetrics 的活跃 time series 数量：

[](https://victoriametrics.com/blog/reducing-costs-p1/active-time-series.webp)基准测试期间 VictoriaMetrics 与 Prometheus 的活跃 time series

两条线看起来差别很大，但这只是因为两个数据库衡量活跃 time series 的方式不同。VictoriaMetrics 使用滑动时间窗口，而 Prometheus（Thanos 与 Mimir）使用**固定的两小时区间**来收集指标并刷写到磁盘。

在 CPU 方面，VictoriaMetrics 与 Prometheus 表现相近：

[](https://victoriametrics.com/blog/reducing-costs-p1/cpu.webp)基准测试期间 VictoriaMetrics 与 Prometheus 的 CPU 使用

上面的结果在 VictoriaMetrics 与 Prometheus 之间还算可比，但看**查询延迟**时就有意思了。在相同的告警规则列表与相同数据集下，VictoriaMetrics 平均比 Prometheus **快 16 倍**：

[](https://victoriametrics.com/blog/reducing-costs-p1/query-latency-50.webp)基准测试期间 VictoriaMetrics 与 Prometheus 读查询延迟（50 分位）

上图是 **50 分位**。这意味着 VictoriaMetrics 服务查询所需时间的中位数，比 Prometheus 的平均时间**快 16 倍**。到 **99 分位**（即最慢的查询）时差距收窄，但 VictoriaMetrics 仍**快 1.9 倍**：

[](https://victoriametrics.com/blog/reducing-costs-p1/query-latency-99.webp)基准测试期间 VictoriaMetrics 与 Prometheus 读查询延迟（99 分位）

除了读得更快，VictoriaMetrics 使用的内存也比 Prometheus **少 1.7 倍**：

[](https://victoriametrics.com/blog/reducing-costs-p1/memory.webp)基准测试期间 VictoriaMetrics 与 Prometheus 的内存使用

VictoriaMetrics 使用了 Prometheus 所用 Gorilla 压缩算法的改进版本，我们的 CTO Aliaksandr Valialkin 在[这篇博文](https://faun.pub/victoriametrics-achieving-better-compression-for-time-series-data-than-gorilla-317bc1f95932)中有详细说明。这使得 VictoriaMetrics 对相同数据使用的磁盘空间**少 2.5 倍**：

[](https://victoriametrics.com/blog/reducing-costs-p1/disk.webp)基准测试期间 VictoriaMetrics 与 Prometheus 的磁盘使用

本次实验结果汇总如下：

|  | Prometheus | VictoriaMetrics |
| --- | --- | --- |
| 平均 CPU 使用 | 0.79/3 cores | 0.76/3 cores |
| 磁盘使用 | 83.5 GiB | ✅ 33 GiB |
| 内存峰值使用 | 8.12/12 GiB | ✅ 4.5/12 GiB |
| 读延迟 50 分位 | 70.5ms | ✅ 4.3ms |
| 读延迟 99 分位 | 7s | ✅ 3.6s |

用 VictoriaMetrics 替换 Prometheus 能**以极小代价获得巨大收益**！这是降低监控开销最简单的做法之一。不过 VictoriaMetrics 还提供更多提升成本效益与性能的工具和特性，详见本系列第二篇——[如何降低监控开销：更聪明地对待数据](https://victoriametrics.com/blog/reducing-costs-p2/)。

> 💡 **译注**：**churn rate** 指单位时间内「旧 series 消失、新 series 出现」的比例。它不是数据写入速率，而是 series 身份的更替速率。churn 高意味着索引与内存中的 series 表不断增长，即使总写入量不变，内存与磁盘占用也会上升——这是 Kubernetes 环境（pod 名随机）最常见的成本陷阱。

- [performance](https://victoriametrics.com/blog/tags/performance/)
- [benchmark](https://victoriametrics.com/blog/tags/benchmark/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [cost-efficient monitoring](https://victoriametrics.com/blog/tags/cost-efficient-monitoring/)

---

## 总结

**关键结论**

- 1000 个 Node Exporter 目标，用于模拟1000 个实例的监控，每个目标暴露约 1200 条唯一 time series
- 如何生成每秒 1 亿个采样点的生产级数据
- 在相同的告警规则列表与相同数据集下，VictoriaMetrics 平均比 Prometheus 快 16 倍

**行文脉络**

- 用 VictoriaMetrics 替换 Prometheus

*（本段由正文结构与核心要点自动整理。）*
