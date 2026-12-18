# 监控基准测试：如何生成每秒 1 亿个 sample 的类生产数据

> 原文标题：Monitoring benchmark: how to generate 100 million samples/s of production-like data
> 原文链接：https://victoriametrics.com/blog/benchmark-100m/
> 发布日期：2023-01-16

---


## 核心要点

- 它可以通过配置唯一 time series 的数量（即 cardinality）从每秒几千个 sample 轻松扩展到每秒 1 亿个 sample
- 结果发现这些错误是由每 2 小时执行一次的 compaction 过程引起的
- 那么 1 亿样本的基准测试是怎么跑的？
- 为了给 10 亿条 active time series 生成 1 亿 samples/s，我们的基准测试套件使用了 16 个副本，每个副本 8 vCPU、25GB 内存
- 总的来说，基准测试能够维持一条稳定的 2 GB/s 数据流到配置的 remote storage

## 导读

我们最近做的基准测试之一是为 [OSMC 2022](https://osmc.de/) 的演讲 `VictoriaMetrics: scaling to 100 million metrics per second` 准备的——见[视频](https://www.youtube.com/watch?v=xfed9_Q0_qU)与[幻灯片](https://www.slideshare.net/NETWAYS/osmc-2022-victoriametrics-scaling-to-100-million-metrics-per-second-by-aliaksandr-valialkin)。（全文分 5 个小节展开。）

---

VictoriaMetrics 能处理每秒 1 亿个 sample 的摄入速率、支撑 10 亿条 active time series，这本身就是新闻；但用于生成这种负载的基准测试工具通常被忽视。本文解释在扩展 [prometheus-benchmark 工具](https://github.com/VictoriaMetrics/prometheus-benchmark)以生成如此负载时遇到的挑战。

[prometheus-benchmark 工具](https://github.com/VictoriaMetrics/prometheus-benchmark)已经在 [Benchmarking Prometheus-compatible time series databases](https://victoriametrics.com/blog/remote-write-benchmark/) 与 [Grafana Mimir and VictoriaMetrics: performance tests](https://victoriametrics.com/blog/mimir-benchmark/) 两篇博客中提到过。

---

## 数据为何重要

任何数据库基准测试最关键的部分都是**数据**。读查询的效率、索引、压缩、甚至 CPU 使用，都取决于测试期间所用数据的「形状」。对于公开基准测试，人们通常会挑一个中性的数据集并在其上执行所有测试。例如 [New York City Taxi](https://github.com/toddwschneider/nyc-taxi-data) 数据集被大量用于[测试与比较分析型数据库](https://tech.marksblogg.com/benchmarks.html)。

但如果公开数据集不满足你的需求呢——太大或太小、太特殊或太宽泛？答案通常是「自己生成数据」！这听起来像个简单方案，但数据生成是一项非常复杂的任务，因为数据从不脱离其业务领域而存在。

例如我们想让数据库存储电表读数。我们可以生成一个包含 N 个电表、每个有 M 个读数的数据集。但如何为每个读数选择数值？随机的吗？不行，随机数据在大多数情况下都不是好主意，因为它离生产环境中的真实数据太远。

电表不会显示随机值：每种表计都有自己固有的取值分布特性（也就是「数据形状」）。例如温度读数通常彼此相关、在一天内呈正弦形状，而电压读数则更「混乱」：

[](https://victoriametrics.com/blog/benchmark-100m/voltage.webp)[](https://victoriametrics.com/blog/benchmark-100m/temperature.webp)

[电压](https://webhome.phy.duke.edu/~qelectron/proj/BooleanChaos/results.php)与[温度](https://stats.stackexchange.com/questions/490753/time-series-analysis-of-daily-temperature-data-in-r)时间序列的图片取自公开资源作为示例。

但「混乱」的电压数据也不是随机的——它至少受最小/最大值、变化速度等约束。所以在从零编写自己的数据生成器之前，请三思。

## TSBS——Time Series Benchmark Suite

最流行的时间序列基准测试套件之一是 [TSBS](https://github.com/timescale/tsbs)。VictoriaMetrics 也[在其中有一席之地](https://github.com/timescale/tsbs/blob/master/docs/victoriametrics.md)，但我们早就不再用它了。TSBS 不满足我们的目的，原因如下：

- TSBS 把「随机」数据摄入被测系统。这类数据离大多数真实场景很远。
- TSBS 需要预生成数据才能在其上跑基准测试。这意味着 TSBS 无法用作持续运行的基准测试（连续跑很长时间那种）。
- TSBS 尝试以最大可能速度把数据摄入被测系统，而生产环境中的数据通常按某个固定速率摄入。
- TSBS 中的「读」查询测试与生产环境常用的 PromQL 或 [MetricsQL](https://docs.victoriametrics.com/metricsql/) 查询相差很远。

TSBS 的工作方式假设用户依次完成以下动作：

1. 预生成数据。
2. 以最大可能速度把生成的数据摄入被测数据库。
3. 以最大可能速度执行「读」查询。

但这并不是「真实世界」的运作方式。现实中第 2、3 步是同时进行且有速率限制的：数据库**同时**持续处理摄入负载并服务读查询。理解这两个过程如何相互影响、数据库如何管理给定资源，非常重要。

另一个重要点是测试时长：检查被测数据库在长时间持续压力下的行为。例如在 [Scaling Grafana Mimir to 500 million active series](https://grafana.com/blog/2022/05/24/scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/) 中，基准测试跑了 72 小时，作者发现查询错误率以 2 小时为间隔出现异常。结果发现这些错误是由每 2 小时执行一次的 compaction 过程引起的。这类问题只有在连续测试中才会暴露出来。

下图示意 TSBS 的串行三段式与真实生产负载的差别：

```
   TSBS 方式（串行，三个阶段互不重叠）
   ┌──────────┐   ┌────────────────────┐   ┌────────────────────┐
   │ ①预生成  │──▶│ ②最大速度摄入      │──▶│ ③最大速度读查询    │
   │   数据   │   │    (无速率限制)     │   │    (无速率限制)     │
   └──────────┘   └────────────────────┘   └────────────────────┘
   时间轴 ─────────────────────────────────────────────────────▶

   真实生产方式（并行，全程限速）
   ┌────────────────────────────────────────────────────────┐
   │ 写入：按固定速率持续摄入  ····························  │
   │ 读取：按规则间隔持续查询  ····························  │
   │       （两者同时发生，互相争抢 CPU / IO / 内存）        │
   └────────────────────────────────────────────────────────┘
   时间轴 ─────────────────────────────────────────────────────▶
                    持续数小时乃至数天
```

## 面向 Prometheus 兼容系统的基准测试

那么基准测试该如何做得更好？根据我们的经验，Prometheus 与 VictoriaMetrics 主要用于硬件监控。最流行的 Prometheus 指标 exporter 是 [node-exporter](https://github.com/prometheus/node_exporter)，因此我们构建了一个以它作为**数据源**的基准测试工具。这种做法的好处是：

- 产出的数据非常接近「生产」数据。
- 数据是无穷的——无需提前预生成。
- 扩展很容易，只需部署更多 node-exporter 实例。

我们需要一个在监控视角下既高效又透明的东西，把数据从 node-exporter 送到被测数据库，因此我们用了 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/)——指标采集领域的瑞士军刀。它为速度做了优化，并自带[监控用 Grafana 仪表盘](https://grafana.com/grafana/dashboards/12683)。

对读负载，我们使用 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/)，配以生产环境中用于 node-exporter 指标的典型告警规则。`vmalert` 会捕获所执行查询的延迟与成功率，同样提供[监控用 Grafana 仪表盘](https://grafana.com/grafana/dashboards/14950)。

这些组件合起来构成一个工具，可以按需长时间摄入类生产数据。它可以通过配置唯一 time series 的数量（即 cardinality）从每秒几千个 sample 轻松扩展到每秒 1 亿个 sample。指标来源 node-exporter 可以轻易替换为任何其他 exporter 或应用，以提供不同的指标集合。读负载同理，只需改动告警规则列表与其执行间隔。

[](https://victoriametrics.com/blog/remote-write-benchmark/benchmark-architecture.webp)Prometheus remote write 基准测试架构图。

更多细节见[这里](https://victoriametrics.com/blog/remote-write-benchmark/)。

## 1 亿样本的基准测试

那么 1 亿样本的基准测试是怎么跑的？为了给 10 亿条 active time series 生成 1 亿 samples/s，我们的基准测试套件[使用了 16 个副本](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/bm-100/bench-overrides.yaml)，每个副本 8 vCPU、25GB 内存。

[](https://victoriametrics.com/blog/benchmark-100m/dash-overview.webp)基准测试期间 VictoriaMetrics vmagent 官方 Grafana 仪表盘的截图。

对 vmagent 来说，最耗 CPU 的工作是解析抓取到的数据。每次 scrape 还会给 Nginx 与 node-exporter 进程带来额外压力。因此为了节省一些资源，我们决定利用 [VictoriaMetrics API 增强](https://docs.victoriametrics.com/victoriametrics/#prometheus-querying-api-enhancements)。在 remote write URL 中加上 `extra_label` 参数，会指示 VictoriaMetrics 给通过该 URL 接收到的所有数据加上一个额外 label。这使得引入基准测试配置项 `writeURLReplicas: N` 成为可能——它让 vmagent 把抓取到的数据扇出 `N` 份，每份 URL 中带一个唯一的 `url_replica` label。这就是为什么 vmagent 只从 node-exporter 实例抓取 3.13M samples/s，却向 remote storage 写入 `3.13 * 32 replicas = 101M samples/s` 的原因。

这算是一点「作弊」，但对 VictoriaMetrics 本身没有显著影响。由于 `url_replica` label，所有写入的数据仍是唯一的，数据库在这里无法应用任何优化。另一方面，它节省了大量基准测试套件的资源，并提供了可持续的写入负载水平。

总的来说，基准测试能够维持一条稳定的 **2 GB/s** 数据流到配置的 remote storage：

[](https://victoriametrics.com/blog/benchmark-100m/dash-network.webp)基准测试期间 VictoriaMetrics vmagent 官方 Grafana 仪表盘的截图。网络。

你可以在[这里](https://snapshots.raintank.io/dashboard/snapshot/oi1DG6s358j62LB6iVRx3RJSqVhGhoJc)找到某一轮测试期间 vmagent 仪表盘的快照。

> 💡 **译注**：`extra_label` 这个技巧值得留意——它把「生成高基数负载」的工作从客户端搬到了 URL 上。原本要让写入量翻 32 倍，需要 32 份真实的 node-exporter、32 个 scrape 目标、32 倍解析开销；加上 `extra_label=url_replica:<i>` 后，同一批抓取结果被复制成 32 条互不相同的 series，数据库无法去重、必须真实处理全部写入，而客户端只付出「多写 32 次网络请求」的成本。对被测系统是等价压力，对测试方是巨大节省。

下图示意扇出放大的路径：

```
         ① 真实抓取（只有一次）
   ┌──────────────────────────────────────────┐
   │ node-exporter 实例 x 6000                │
   │       │ scrapeInterval 15s               │
   │       ▼                                  │
   │    vmagent                               │
   │    抓取速率 ≈ 3.13M samples/s             │
   └───────────────────┬──────────────────────┘
                       │
                       │ writeURLReplicas = 32
                       │ 每条 URL 带不同 extra_label
                       ▼
   ┌──────────────────────────────────────────────────────┐
   │ URL#1  ?extra_label=url_replica=1   ┐                │
   │ URL#2  ?extra_label=url_replica=2   │  32 份并发写入 │
   │  ...                                │  ≈ 101M samples/s│
   │ URL#32 ?extra_label=url_replica=32  ┘                │
   └───────────────────────────┬──────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │  VictoriaMetrics remote storage                      │
   │  32 组 label 各不相同 → 无法去重 → 真实承受 101M/s   │
   │  网络吞吐 ≈ 2 GB/s                                   │
   └──────────────────────────────────────────────────────┘
```

## 结论

我们对 [prometheus-benchmark 工具](https://github.com/VictoriaMetrics/prometheus-benchmark) 相当满意。它不仅帮助我们完成[超大规模基准测试](https://www.slideshare.net/NETWAYS/osmc-2022-victoriametrics-scaling-to-100-million-metrics-per-second-by-aliaksandr-valialkin)，还帮助我们在内部持续测试 VictoriaMetrics 的各个版本。

得益于无穷的数据源，我们可以持续跑基准测试，并得到与各种生产环境所观察到的结果非常接近的数据。VictoriaMetrics 的所有组件都附带[告警规则](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker)与 [Grafana 仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)，因此一旦有问题我们立刻就能收到通知。良好的基准测试可观测性至关重要，我们很高兴它帮助我们把一切保持透明。

如果你在评估不同的 Prometheus 兼容监控方案，试着用 [prometheus-benchmark 工具](https://github.com/VictoriaMetrics/prometheus-benchmark) 在预期工作负载上测试它们。这会帮助你为自身需求确定最佳方案。

查看其他相关博客文章：

- [Benchmarking Prometheus-compatible time series databases](https://victoriametrics.com/blog/remote-write-benchmark/)
- [Grafana Mimir and VictoriaMetrics: performance tests](https://victoriametrics.com/blog/mimir-benchmark/)
- [VictoriaMetrics Monitoring](https://victoriametrics.com/blog/victoriametrics-monitoring/)

---

## 总结

**关键结论**

- 它可以通过配置唯一 time series 的数量（即 cardinality）从每秒几千个 sample 轻松扩展到每秒 1 亿个 sample
- 结果发现这些错误是由每 2 小时执行一次的 compaction 过程引起的
- 那么 1 亿样本的基准测试是怎么跑的？

**行文脉络**

- 数据为何重要
- TSBS——Time Series Benchmark Suite
- 面向 Prometheus 兼容系统的基准测试
- 1 亿样本的基准测试
- 结论

*（本段由正文结构与核心要点自动整理。）*
