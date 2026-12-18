# Managed VictoriaMetrics 正式发布

> 原文标题：Managed VictoriaMetrics announcement
> 原文链接：https://victoriametrics.com/blog/managed-victoriametrics-announcement/
> 发布日期：2022-02-14

---


## 核心要点

- 作为欢迎礼包，我们为新注册账户提供 $200 额度，足够免费运行一个 2vCPU、4GB RAM 的 VictoriaMetrics 实例一个月
- Active time series 数量约为 100 万
- 在已收集 1080 亿 sample 的情况下，压缩率约为每 sample 0.6 字节
- 上图中的 Query Duration 面板显示，该工作负载的查询耗时中位数为 14ms
- 2vCPU、4GB RAM 的 Managed VictoriaMetrics 实例在 benchmark 期间使用了约 50% 的可用资源

## 导读

**摘要**：VictoriaMetrics 现在提供「as-a-service」版本：Managed VictoriaMetrics。用户可以在 AWS 上运行强大的时间序列数据库，而无需手工处理 DevOps 任务。它完全托管、可升可降、实例相互隔离、自动备份，并且只为实际使用的算力付费。它面向现代数据监控方案的环境设计，能轻松与 Prometheus、Grafana 等工具集成，让团队专注于指标而不是基础设施。（全文分 5 个小节展开。）

---

## Managed VictoriaMetrics 正式发布

VictoriaMetrics 是一个快速易用的监控方案与时间序列数据库。它能很好地与 Grafana、Prometheus、Graphite、InfluxDB、OpenTSDB 和 DataDog 等现有监控系统集成——详见[这些文档](https://docs.victoriametrics.com/victoriametrics/#how-to-import-time-series-data)。VictoriaMetrics 最常见的用例是：

- 作为 Prometheus 的长期远端存储；
- 作为 Prometheus 与 Graphite 更高效的 drop-in replacement（直接替换）
- 替代 InfluxDB 与 OpenTSDB，使用更少的 RAM、CPU 与磁盘；
- 作为 DataDog 的高性价比替代方案。

我们很高兴宣布 Managed VictoriaMetrics 已经可用——[立即试用](https://console.victoriametrics.cloud/signUp)！

Managed VictoriaMetrics 让用户可以在 AWS 上运行 VictoriaMetrics，而无需执行典型的 DevOps 任务，例如正确的配置、监控、日志收集、访问保护、软件升级、备份等。

我们在自己的 AWS 环境中运行 Managed VictoriaMetrics 实例，同时提供易用的数据摄入与查询 endpoint。VictoriaMetrics 团队负责最佳配置与软件维护。

Managed VictoriaMetrics 具备以下特性：

- 可作为 Managed Prometheus 使用——只需配置 [Prometheus](https://github.com/prometheus/prometheus) 或 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 把数据写入 Managed VictoriaMetrics，然后在 [Grafana](https://github.com/grafana/grafana) 中把提供的 endpoint 当作 Prometheus 数据源即可；
- 每个 Managed VictoriaMetrics 实例都运行在隔离环境中，因此实例之间不会相互干扰；
- Managed VictoriaMetrics 实例可以通过几次点击完成升配或降配；
- 自动备份；
- 只为实际使用的计算资源付费——实例类型、磁盘与网络。

下图示意 Managed VictoriaMetrics 的接入方式：

```
   数据写入侧                                        查询侧
   ┌────────────┐                              ┌────────────┐
   │ Prometheus │──remote_write──┐             │  Grafana   │
   └────────────┘                │             └─────┬──────┘
                                 │                   │ 作为
   ┌────────────┐                │                   │ Prometheus
   │  vmagent   │──remote_write──┤                   │ 数据源
   └────────────┘                │                   │
                                 ▼                   ▼
              ┌───────────────────────────────────────────────┐
              │         Managed VictoriaMetrics (AWS)         │
              │  ┌─────────────────────────────────────────┐  │
              │  │  隔离实例  ·  可升/降配  ·  自动备份    │  │
              │  │  摄入 endpoint  │  查询 endpoint        │  │
              │  └─────────────────────────────────────────┘  │
              │        计费：实例类型 + 磁盘 + 网络出口        │
              └───────────────────────────────────────────────┘
```

## 为什么选择 Managed VictoriaMetrics？

Managed VictoriaMetrics 的成本很容易提前规划，因为它不取决于工作负载的意外变化，例如数据摄入速率飙升、active time series 数量飙升或重查询飙升。成本只取决于实际使用的计算资源——配置的实例类型、请求的磁盘大小与网络出口带宽用量。

> 💡 **译注**：active time series 指在最近一段时间内（默认约 5 分钟）有新 sample 写入的 time series。它比「历史 series 总数」更能反映真实的内存与索引压力，也是 VictoriaMetrics 计费与容量规划的核心指标之一。

得益于高度优化的 VictoriaMetrics 内核，Managed VictoriaMetrics 能以更低的成本承载比竞品更大的工作负载。我们建议从小规格实例开始——它对巨大工作负载的承载能力会让你惊讶！

## 性能预期

我们来看看一个 2vCPU、4GB RAM 的 Managed VictoriaMetrics 实例能承载怎样的负载。为这次测试，我们用 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 以 5 秒间隔 scrape 1000 台 [node-exporter](https://github.com/prometheus/node_exporter) 主机（benchmark 可在[此仓库](https://github.com/VictoriaMetrics/rw-benchmark)获取，你可以在自己的 Managed VictoriaMetrics 实例上验证下面的数字）：

[](https://victoriametrics.com/blog/dbaas-announcement/vm-stats.webp)benchmark 期间 VictoriaMetrics 官方 Grafana 仪表盘的截图。性能统计。

从截图看，Managed VictoriaMetrics 从 vmagent 接收每秒 211K samples。[Active time series](https://docs.victoriametrics.com/FAQ.html#what-is-an-active-time-series) 数量约为 100 万。在已收集 1080 亿 sample 的情况下，压缩率约为每 sample 0.6 字节。这意味着 1TB 磁盘足以在 **211K samples/sec 的摄入速率下保留 10 周以上的数据**。

该 benchmark 还通过运行 node-exporter 的真实[告警规则](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)（求值间隔 30s）产生查询负载：

[](https://victoriametrics.com/blog/dbaas-announcement/read-load.webp)benchmark 期间 VictoriaMetrics 官方 Grafana 仪表盘的截图。读负载。

上图中的 **Query Duration** 面板显示，该工作负载的查询耗时中位数为 14ms。

我们来看 Managed VictoriaMetrics 在承载这类工作负载时的内存与 CPU 资源占用：

[](https://victoriametrics.com/blog/dbaas-announcement/resources.webp)benchmark 期间 VictoriaMetrics 官方 Grafana 仪表盘的截图。资源占用。

2vCPU、4GB RAM 的 Managed VictoriaMetrics 实例在 benchmark 期间使用了约 **50% 的可用**资源。这意味着它还能承载 2 倍的工作负载。

## 结论

Managed VictoriaMetrics 是一个易于配置与运行的方案，没有额外的复杂性与维护负担。它非常适合作为以下用例的快速且高性价比方案：

- Managed Prometheus；
- Prometheus 的长期远端存储；
- 跨多个来源采集指标的全局查询视图（也就是所谓的 single pane of glass，单一窗格）。

赶快[试用 Managed VictoriaMetrics](https://console.victoriametrics.cloud/signUp)！作为欢迎礼包，我们为新注册账户提供 **$200 额度**，足够免费运行一个 2vCPU、4GB RAM 的 VictoriaMetrics 实例一个月。如果你觉得 Managed VictoriaMetrics 缺少某些特性，或想进一步了解内部架构——请通过 [info@victoriametrics.com](mailto:info@victoriametrics.com) 联系我们。

## 常见问题（Frequently Asked Questions）

### Managed VictoriaMetrics 的定价是如何构成的？

我们按实际计算资源为 Managed VictoriaMetrics 定价：实例类型、磁盘大小与网络出口。这让成本更易规划，因为定价并不直接与摄入量、active time series 或重查询的突增挂钩。

### 我可以把现有的 VictoriaMetrics 或 Prometheus 部署迁移到托管服务吗？

可以。你可以把 Managed VictoriaMetrics 当作托管 Prometheus 使用：配置 Prometheus 或 vmagent 向它写入数据，然后在 Grafana 中把提供的 endpoint 作为 Prometheus 数据源。

### 包含哪些安全与可靠性特性？

我们把每个 Managed VictoriaMetrics 实例运行在隔离环境中，并负责访问保护、监控、日志收集、软件升级、最佳配置与自动备份。

### 常见工作负载下的性能预期（摄入速率、查询延迟）如何？

在我们的 benchmark 中，一个 2 vCPU、4 GB RAM 的实例处理了每秒 211K samples、约 100 万 active series，查询耗时中位数为 14ms，同时只使用了约 50% 的可用资源。

---

## 总结

**关键结论**

- 作为欢迎礼包，我们为新注册账户提供 $200 额度，足够免费运行一个 2vCPU、4GB RAM 的 VictoriaMetrics 实例一个月
- Active time series 数量约为 100 万
- 在已收集 1080 亿 sample 的情况下，压缩率约为每 sample 0.6 字节

**行文脉络**

- Managed VictoriaMetrics 正式发布
- 为什么选择 Managed VictoriaMetrics？
- 性能预期
- 结论
- 常见问题（Frequently Asked Questions）

*（本段由正文结构与核心要点自动整理。）*
