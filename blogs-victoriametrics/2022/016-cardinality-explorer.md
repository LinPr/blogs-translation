# Cardinality explorer（基数分析器）

> 原文标题：Cardinality explorer
> 原文链接：https://victoriametrics.com/blog/cardinality-explorer/
> 发布日期：2022-10-04

---


## 核心要点

- 如果有 1000 个 client，cardinality 就升到 6000 = 2 path 3 instances 1000 clients
- github\_downloads\_total，2593 条唯一 series
- container\_blkio\_device\_usage\_total，1902 条唯一 series
- container\_tasks\_state，1370 条唯一 series
- 3. 存储写满 ETA（预计还需多久达到 100% 磁盘容量）上升

## 导读

在监控领域，术语 [cardinality](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#cardinality)（基数）指的是存放在时间序列数据库（TSDB）中的唯一 time series 数量。cardinality 越高，指标处理与查询通常就需要越多资源。例如 [VictoriaMetrics 单机版在 100 万条唯一 time series 时需要 850MB 内存](https://valyala.medium.com/insert-benchmarks-with-inch-influxdb-vs-victoriametrics-e31a41ae2893)、1000 万条时需要 4GB，而 [InfluxDB 在 100 万条唯一 time series 时需要 5GB 内存](https://valyala.medium.com/insert-benchmarks-with-inch-influxdb-vs-victoriametrics-e31a41ae2893)、400 万条时升到 9GB，[Prometheus 则分别从 6.5GB 起步并稳定在 14GB](https://valyala.medium.com/prometheus-vs-victoriametrics-benchmark-on-node-exporter-metrics-4ca29c75590f)。除内存之外，cardinality 还会影响 CPU 使用、查询执行延迟以及磁盘上的数据压缩率，这可能显著提高运行一个 TSDB 或监控方案的成本。（全文分 4 个小节展开。）

---

> 💡 **译注**：cardinality（基数）指 label 取值组合的数量。一条 time series 由 metric 名 + 一组 label 唯一确定，因此每新增一个取值可变的 label，series 数量就按「乘法」膨胀。比如 `http_request_total{instance, path}` 有 2 个 path、3 个 instance，就是 6 条 series；再补一个 1000 取值的 `client_id`，立刻变成 6000 条。这种乘法效应正是高基数失控的典型原因，也是本文后半段用 cardinality explorer 定位问题的核心思路。

## Time series 与 metrics

VictoriaMetrics 与 Prometheus 这类 TSDB 的数据模型非常相似，由 metric、time series 与 sample 构成。[一个 metric](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#what-is-a-metric) 是对某事物的数值度量或观测。例如我们可以用 metric **http\_request\_total** 度量用户发起了多少请求。我们用 `label` 添加附加信息，比如是哪个 `instance` 处理了该请求、请求的是哪个 `path`。metric 名与其 label 的组合就定义了一条 [time series](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#time-series)：

```
http_request_total{instance=’1’, path=’/read’}
http_request_total{instance=’1’, path=’/write’}
```

上面的例子包含同一 metric 的两条唯一 time series。time series 的数量就定义了数据集的 cardinality。

关于 VictoriaMetrics 数据模型的更多信息见 [Key Concepts](https://docs.victoriametrics.com/victoriametrics/keyconcepts/)。

## 高基数（high cardinality）

`high cardinality` 这个说法用于描述那些可能让 TSDB 性能开始出问题的唯一 time series 数量。不同 TSDB 有不同的应对方式，但把 cardinality 控制在合理范围依然非常重要。

例如我们的 metric `http_request_total` 目前 `cardinality=2`。但如果我们决定从多个 instance 采集它，假设有 `3` 个 instance，cardinality 就跳到 `6 = 2 unique path labels * 3 unique instance labels`。如果我们还想按 client 区分，就会加上 `client_id` label。如果有 `1000` 个 client，cardinality 就升到 `6000 = 2 path * 3 instances * 1000 clients`。再加一个可变的 `path` label 又会增加 `3000` 的 cardinality：

[](https://victoriametrics.com/blog/cardinality-explorer/cardinality_calculation.webp)metric 的 label 如何贡献到总 cardinality 中

这就是人们开始谈「把 cardinality 控制住」的地方——因为加上一个简单的 label 就可能让 cardinality 成倍增长。当存在大量 label 取值组合对时，cardinality 增长得非常快。如果监控方案是以服务形式提供给不同工程团队使用的，这种情况尤其值得警惕：每个团队都可以摄入任意 metric，而选错一个 label 这种小失误就可能显著影响整个监控平台。这就是必须对 cardinality 有控制力的原因。

下图示意 label 组合的乘法爆炸：

```
   http_request_total
   ┌──────────────────────────────────────────────────────────┐
   │ path ∈ {/read, /write}                          2 种取值│
   └───────────────────────────┬──────────────────────────────┘
                               │ ×
   ┌───────────────────────────▼──────────────────────────────┐
   │ instance ∈ {1, 2, 3}                            3 种取值│
   └───────────────────────────┬──────────────────────────────┘
                               │ ×
   ┌───────────────────────────▼──────────────────────────────┐
   │ client_id ∈ {c1 ... c1000}                   1000 种取值 │
   └───────────────────────────┬──────────────────────────────┘
                               │
                               ▼
                  2 × 3 × 1000 = 6000 条 series
                  ┌────────────────────────────────┐
                  │ 再加一个可变的 path label      │
                  │ → +3000 条 series              │
                  └────────────────────────────────┘

   结论：series 数量 = 各 label 取值数的乘积，
         新增一个 label 是乘法，不是加法。
```

## 如何在 VictoriaMetrics 中分析 cardinality？

VictoriaMetrics 提供了一个专门的工具，叫 [cardinality explorer](https://docs.victoriametrics.com/victoriametrics/#cardinality-explorer)。它构建在 [/api/v1/status/tsdb](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#tsdb-stats) API 之上。可以在我们的[演练场](https://play.victoriametrics.com/select/accounting/1/6a716b0f-38bc-4856-90ce-448fd713e3fe/prometheus/graph/?_gl=1*jdsbsq*_ga*MTU2NDg0Mzg4MC4xNjU2ODQxMDQ0*_ga_N9SVT8S3HK*MTY2Mzc2MDUwOC43Ni4xLjE2NjM3NjA4NzkuMC4wLjA.#/cardinality)里试用它！

本文中，我会分析我们的「Sandbox」环境，它由 VictoriaMetrics 集群监控。Sandbox 运行在 Kubernetes 集群中，包含各种内部服务、k8s exporter、[node exporter](https://github.com/prometheus/node_exporter) 等。

[](https://victoriametrics.com/blog/cardinality-explorer/cardinality-explorer-start.webp)VictoriaMetrics 中内部 Sandbox 集群的 cardinality explorer 视图

从 cardinality explorer 的截图看，按 series 数量排名前三的 metric 是：

- **github\_downloads\_total**，**2593** 条唯一 series；
- **container\_blkio\_device\_usage\_total**，**1902** 条唯一 series；
- **container\_tasks\_state**，**1370** 条唯一 series。

我们从 cardinality 最高的 metric **github\_downloads\_total** 开始分析，点击 `Action` 列的图标：

[](https://victoriametrics.com/blog/cardinality-explorer/github-with-labels.webp)`github\_downloads\_total` metric 中 series 数量最多的 label

与任何 profiling 一样，永远去找离群点。在上面的截图里，所有 label 出现在相同数量的 series 中，说明每条 series 的 label 数量从不变化。但让我们看看下一节 **「Labels with the highest number of unique values」**（唯一值最多的 label）。

[](https://victoriametrics.com/blog/cardinality-explorer/github-highest-numbers-unique-values.webp)唯一值最多的 label

大部分唯一值属于 label **asset**。让我们点击 `Action` 列的图标看看它们具体是什么：

[](https://victoriametrics.com/blog/cardinality-explorer/github-filter-asset.webp)`asset` label 中 series 数量最多的取值

上图展示了 `asset` label 中 series 数量最多的取值。series 数量越少，这个取值就越「独特」。所以如果你想降低某个 metric 的 cardinality，就去找那些数量最小的取值。

label `asset` 属于我们的 github 统计采集器。它拉取 github 下载相关信息，让我们知道哪个 release 或哪个平台最受欢迎。结果发现，`asset` 的取值里有一些 `checksum` 资源，例如 [victoria-metrics-darwin-amd64-v1.81.2-enterprise\_checksums.txt](https://github.com/VictoriaMetrics/VictoriaMetrics/releases)。checksum 资源对用户很重要，但对我们的内部统计和指标没有意义——我们在 Grafana 仪表盘或其他统计报表里都不用它们。让我们用正则 `{assets~=”.*.txt”}` 把这些资源过滤掉：

[](https://victoriametrics.com/blog/cardinality-explorer/github-asset-txt.webp)`asset` label 的取值

看起来 checksum 资源大约产生了 **1207** 条 series，约占 **github\_downloads\_total** metric 全部 time series 的 **50%**。既然它们对我们毫无用处，删掉这些 series 是正确之举。

我们的 top-3 列表中的其他 metric 也都没在用，所以我决定通过更新 [relabeling 配置](https://docs.victoriametrics.com/relabeling/)把它们一并去掉：

```
metricRelabelConfigs:
  - source_labels: [ asset ]
    regex: ".*.txt"
    action: drop
  - sourceLabels:
    - __name__
    regex: container_(blkio_device_usage_total|tasks_state)
    action: drop
  - sourceLabels:
    - __name__
    regex: kubelet_runtime_operations_duration_seconds_bucket
    action: drop
```

我们在 18:00 应用了新的 relabel 配置。它对数据的影响可以在图上看到。那么我们得到了什么：

1. 数据点摄入速率下降：

   [](https://victoriametrics.com/blog/cardinality-explorer/ingestion-rate.webp)应用 relabeling 配置后的数据点摄入速率

   应用 relabeling 配置之前摄入速率为 **2.62K**，之后降至 **2.35K**。
2. active time series 下降：

   [](https://victoriametrics.com/blog/cardinality-explorer/active-time-series.webp)应用 relabeling 配置后的 active time series

   应用 relabeling 配置之前 active time series 为 **50.5K**，之后降至 **44.1K**。
3. 存储写满 ETA（预计还需多久达到 100% 磁盘容量）上升：

   [](https://victoriametrics.com/blog/cardinality-explorer/storage-full-ETA.webp)应用 relabeling 配置后的存储容量 ETA

   插入数据量的减少帮助我们把存储容量从 **26.2 周**提升到 **28.1 周**。

下图示意从定位到治理的完整路径：

```
   ① 打开 cardinality explorer（UI）
        │  底层请求 /api/v1/status/tsdb
        ▼
   ┌──────────────────────────────────────────────┐
   │ 按 series 数排序列出 metric                   │
   │ #1 github_downloads_total        2593 series  │
   │ #2 container_blkio_..._total     1902 series  │
   │ #3 container_tasks_state         1370 series  │
   └───────────────────┬──────────────────────────┘
                       │ ② 点 Action 图标下钻
                       ▼
   ┌──────────────────────────────────────────────┐
   │ 「唯一值最多的 label」→ asset                  │
   │ 「series 数最少的取值」→ 最独特、最可能是噪声  │
   │   *.txt 校验和资源 ≈ 1207 series（占 50%）     │
   └───────────────────┬──────────────────────────┘
                       │ ③ 写 metricRelabelConfigs drop
                       ▼
   ┌──────────────────────────────────────────────┐
   │ 摄入速率  2.62K → 2.35K                       │
   │ active series 50.5K → 44.1K                   │
   │ 容量 ETA  26.2 周 → 28.1 周                   │
   └──────────────────────────────────────────────┘
```

## 小结

[Cardinality explorer](https://docs.victoriametrics.com/victoriametrics/#cardinality-explorer) 是分析 VictoriaMetrics TSDB 数据的有用工具。它帮助理解哪些 metric 贡献了 cardinality（进而贡献了资源消耗），使用户能据此采取行动。要始终关注你写入与存储的数据。根据我们的观察，超过 50% 已存储的指标从未被使用。因此，深入了解已存储数据的结构与内容，能显著提升监控方案的可靠性与资源效率。

---

## 总结

**关键结论**

- 如果有 1000 个 client，cardinality 就升到 6000 = 2 path 3 instances 1000 clients
- github\_downloads\_total，2593 条唯一 series
- container\_blkio\_device\_usage\_total，1902 条唯一 series

**行文脉络**

- Time series 与 metrics
- 高基数（high cardinality）
- 如何在 VictoriaMetrics 中分析 cardinality？
- 小结

*（本段由正文结构与核心要点自动整理。）*
