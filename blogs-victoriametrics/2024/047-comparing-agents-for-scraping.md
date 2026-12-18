# 性能与资源占用对比：Grafana Agent vs. Prometheus Agent 模式 vs. VictoriaMetrics vmagent

> 原文标题：Comparing Performance and Resource Usage: Grafana Agent vs. Prometheus Agent Mode vs. VictoriaMetrics vmagent
> 原文链接：https://victoriametrics.com/blog/comparing-agents-for-scraping/
> 发布日期：2024-03-27

---


## 核心要点

- 这通过更频繁地截断 WAL 降低了最大磁盘使用，但也导致磁盘使用尖峰更频繁，尖峰最高用到 95.5MB/s 的磁盘带宽
- 磁盘：300GB SSD
- 磁盘：200GB SSD
- vmagent：4.58MB/s
- Grafana Agent：21.0MB/s

## 导读

监控与可观测性是现代 IT 基础设施的关键组成部分，让组织能够洞察其系统的性能、健康与安全。agent 在从各种来源采集遥测数据并转发到可观测性平台的过程中扮演着关键角色。本文对比了 [Grafana Agent](https://grafana.com/docs/agent/latest/about/)、[Prometheus](https://prometheus.io/) agent 模式与 VictoriaMetrics [vmagent](https://docs.victoriametrics.com/vmagent/) 在采集指标时的性能与资源占用，帮助读者在为自身监控需求选择 agent 时做出明智决策。（全文分 7 个小节展开。）

---

## Agent 概览

Agent 是遥测数据的轻量级采集器与转发器。Prometheus 在一个二进制里同时提供指标采集与时间序列数据库能力，而 agent 被认为只应负责采集指标并转发到远端 time series 数据库。
Agent 应尽可能少地占用资源，以便部署与扩展。

在进入测试与对比之前，我们先逐一了解它们。简要回顾 Grafana Agent、Prometheus Agent Mode 与 VictoriaMetrics vmagent 的历史与特性。

### VictoriaMetrics vmagent

vmagent 最初于 2020 年 2 月随 VictoriaMetrics 的 [v1.34.0](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.34.0) 版本发布。
在此之前，VictoriaMetrics 用户必须用 Prometheus 来抓取指标并转发到 VictoriaMetrics 集群安装。由于 Prometheus 不仅是 scraper，还是 time series 数据库，用于此目的时占用资源过多。
这就是 vmagent 被设计为轻量、易用、高效的指标采集与转发方案的原因。vmagent 从零编写，支持 [pull](https://docs.victoriametrics.com/keyconcepts/#pull-model) 与 [push](https://docs.victoriametrics.com/keyconcepts/#push-model) 两种采集模型，并使用 Prometheus remote write 协议发送指标。

### Grafana Agent

Grafana Agent 的[首个版本](https://github.com/grafana/agent/releases/tag/v0.1.0)可追溯到 2020 年 3 月。它诞生的目的与 vmagent 相同：做一个轻量、易用、高效的方案，把指标采集并转发到 Grafana Cloud。它基于 Prometheus 源码，但剥离了 Prometheus 中作为数据库不必要的部分，只保留指标采集与转发所必需的部分。Grafana Agent 的 WAL 实现基于 Prometheus WAL，但针对 agent 模式做了优化。

截至目前，Grafana Agent 可以采集 metrics、logs、traces 与 profiles。

### Prometheus Agent Mode

Prometheus Agent Mode 于 2021 年 11 月[发布公告](https://prometheus.io/blog/2021/11/16/agent/)，首个支持 agent 模式的版本是 [2.23.0-beta.0](https://github.com/prometheus/prometheus/releases/tag/v2.32.0-beta.0)。
这是 Prometheus server 的一种新模式，允许采集指标并转发到另一个 metrics receiver，而不写入本地存储。

Agent 模式对 Prometheus server 做了调优，使其更高效地专注于采集与转发指标这一单一目的，并关闭了此目的不需要的部分。值得注意的是，agent 模式下存储被禁用，转而使用定制的 TSDB WAL。这个对 agent 模式效率至关重要的定制 WAL 由 Grafana Labs 在 Grafana Agent 中充分测试后捐赠。

## 性能指标与基准测试

为对比 Grafana Agent、Prometheus Agent Mode 与 VictoriaMetrics vmagent 的性能和资源占用，我们在受控环境中进行了一系列测试。测试旨在衡量各种场景下的 CPU 使用、内存占用、网络带宽及其他相关指标，并对结果进行分析，以给出这些 agent 性能与资源占用的对比视图。

我们用自家的 [prometheus benchmark](https://github.com/VictoriaMetrics/prometheus-benchmark/) 作为测试的负载生成器。该工具使用 [node\_exporter](https://github.com/prometheus/node_exporter) 为类 Prometheus 系统生成贴近真实的负载。Prometheus benchmark 被配置为暴露 **5000** 台主机的指标，其中每 10 分钟有 **1%** 的主机变化，以模拟 [churn rate](https://docs.victoriametrics.com/faq/#what-is-high-churn-rate)。
所有 agent 都被配置为把指标转发到独立的远端目标——[VictoriaMetrics 的 single-server 实例](https://docs.victoriametrics.com/single-server-victoriametrics/)。
每个场景下基准测试运行 **12 小时**。

下图描述基准测试的环境搭建：

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/benchmark-setup.webp)基准测试架构图。

我们要对比的测量项：

- CPU 使用
- 内存占用
- 网络带宽
- 磁盘 I/O

测试所用组件版本：

- [Grafana Agent](https://grafana.com/docs/agent/latest/) [v0.40.2](https://github.com/grafana/agent/releases/tag/v0.40.2)
- [Prometheus](https://prometheus.io/) [v2.50.1](https://github.com/prometheus/prometheus/releases/tag/v2.50.1)
- VictoriaMetrics [single-node](https://docs.victoriametrics.com/single-server-victoriametrics/) 与 [vmagent](https://docs.victoriametrics.com/vmagent/) [v1.99.0](https://github.com/victoriaMetrics/victoriaMetrics/releases/v1.99.0)

测试的资源限制：

- Agent（每个）：
  - CPU：30 cores
  - 内存：90 GB
  - 磁盘：300GB SSD
- 远端 TSDB（每个）：
  - CPU：30 cores
  - 内存：90GB
  - 磁盘：200GB SSD

提供给各 agent 的配置项如下：

- Prometheus Agent Mode：
  - `storage.agent.retention.max-time` = `2h`
  - `storage.agent.retention.min-time` = `5m`
- Grafana Agent：
  - `wal_truncate_frequency` = `30m`
  - `max_wal_time` = `2h`
  - `min_wal_time` = `5m`
- vmagent
  - `remoteWrite.maxDiskUsagePerURL` = `50GiB`

## 测试

我们选择了两个场景：

- 常规运行——目标数据库可用。
- 模拟远端目标不可用——远端目标因维护或网络故障而宕机，这是常见情况。

## 常规运行

第一种情况模拟远端目标可用的常规运行。

第一种情况下的资源使用图如下：

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p1-combined-resource-usage.webp)CPU、内存、网络与 IO 资源使用图

仪表盘快照见[此处](https://snapshots.raintank.io/dashboard/snapshot/CM31NyeKAgYByVA31h2ak2nd3sijK9XM?orgId=0)。

我们逐项看每种资源的使用。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p1-cpu-usage.webp)CPU 使用图

正常运行时，各 agent 的 CPU 使用相当。
vmagent 的平均 CPU 使用约为 **2.69 cores**，Grafana Agent 为 **4.16 cores**，Prometheus 为 **3.69 cores**。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p1-memory-usage.webp)内存使用（RSS）图

vmagent 的内存使用（RSS）显著低于 Grafana Agent 和 Prometheus Agent（见图中底部的紫线）。
vmagent 的最大内存使用约为 **2.2GB**，而 Grafana Agent 为 **25.3GB**，Prometheus Agent 为 **19GB**。vmagent 的内存需求显著更低，很可能得益于对 [stream parsing mode](https://docs.victoriametrics.com/vmagent/#stream-parsing-mode) 的支持。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p1-network.webp)网络带宽使用图

Prometheus Agent 的网络使用略高于 Grafana Agent，分别为 **15.2MB/s** 和 **17.3MB/s**。
vmagent 的网络使用比 Grafana Agent 与 Prometheus Agent 低数倍（平均 **4.78MB/s**）。

vmagent 使用 Prometheus remote write 协议的增强版——[VictoriaMetrics remote write 协议](https://victoriametrics.com/blog/victoriametrics-remote-write/)。
该协议使用不同的压缩算法，可显著降低网络使用——约为 Prometheus Agent 与 Grafana Agent 的四分之一。目前只有 VictoriaMetrics 支持它。vmagent 会检测远端接收端是否为 VictoriaMetrics，仅在这种情况下启用压缩。这在多可用区（multi-AZ）部署中尤其有用，因为 AZ 之间的流量成本可能是运营成本的重要部分。

若其他 TSDB 与 agent 也支持该协议，整个监控栈 remote write 的网络使用都能降低。Prometheus [已在评估](https://github.com/prometheus/prometheus/issues/13105)把不同的压缩算法作为 remote write 协议增强的一部分，目标是在下一个大版本中引入。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p1-io-bandwidth.webp)IO 带宽使用图

在磁盘带宽使用方面，vmagent 完全没有用磁盘。这是因为 vmagent 的队列实现允许在目标数据库能跟上数据流入时把数据缓存在内存中。若目标数据库宕机或跟不上摄取速率，vmagent 会把数据缓冲到磁盘。

Prometheus 的磁盘使用每 2 小时出现明显尖峰，那是它执行 compaction 与 WAL 截断的时候。
Prometheus Agent 的平均磁盘带宽使用为 **7.61MB/s**，尖峰可达 **89.7MB/s**。

Grafana Agent 平均使用 **4.38MB/s**。显然，Grafana Agent 采用了与 vmagent 类似的优化：在[远端接收端能跟上负载时](https://grafana.com/docs/agent/latest/static/configuration/metrics-config/#falling-behind)不把数据刷到磁盘。

下表列出各 agent 资源使用的平均值：

| Agent | CPU (cores) | Memory (GB) | Network (MB/s) | Disk (MB/s) |
| --- | --- | --- | --- | --- |
| vmagent | 2.69 | 2.2 | 4.78 | 0 |
| Prometheus Agent | 3.69 | 19 | 15.2 | 7.61 |
| Grafana Agent | 4.16 | 25.3 | 17.3 | 4.38 |

## 模拟远端目标不可用

这个测试中我们模拟目标数据库不可用的情况。这很常见：远端目标因维护或网络故障而宕机。此时 agent 应继续采集指标并缓冲，直到远端目标恢复可用。

第一种情况下的资源使用图如下：

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p2-combined-resource-usage.webp)CPU、内存、网络与 IO 资源使用图

仪表盘快照见[此处](https://snapshots.raintank.io/dashboard/snapshot/HRFfJeQchtWYy5spUxdC2RGdwgSwJWGB?orgId=0)。

我们逐项看每种资源的使用。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p2-cpu-usage.webp)CPU 使用图

三个 agent 的 CPU 使用相近。事实上，在远端接收端不可用的测试中，Prometheus 与 Grafana Agent 的 CPU 使用比上一个接收端正常运行的测试还低。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p2-memory-usage.webp)内存使用图

Grafana Agent 的平均内存使用（RSS）比 Prometheus Agent 高 30%。vmagent 的内存占用显著更低，且与上一个测试相比没有变化。值得注意的是，Grafana Agent 与 Prometheus Agent 的内存使用每 10 分钟波动一次，而 vmagent 的内存使用是稳定的。这些波动与基准设置中的 churn rate 频率吻合。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p2-io-usage.webp)IO 使用图

各 agent 的平均磁盘带宽使用为：

- vmagent：4.58MB/s
- Prometheus Agent：10.4MB/s
- Grafana Agent：21.0MB/s

各 agent 不同的队列实现造成了不同的磁盘带宽使用模式。

Grafana Agent 允许配置 WAL 截断频率。我们的测试中设为 30 分钟。
这通过更频繁地截断 WAL 降低了最大磁盘使用，但也导致磁盘使用尖峰更频繁，尖峰最高用到 **95.5MB/s** 的磁盘带宽。

Prometheus Agent 不允许配置 WAL 截断频率，默认每 2 小时截断一次，这在图上很明显。尖峰最高用到 **100.9MB/s** 的磁盘带宽。

vmagent 的 `persistentqueue` 包把数据存储为 512MB 大小的压缩块，当块的总大小超过配置上限时删除最旧的块。这让资源使用更接近线性。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p2-disk-space-usage.webp)磁盘空间使用图

队列实现的差异在磁盘空间使用图上也很明显。Grafana Agent 与 Prometheus Agent 的磁盘使用在 WAL 截断时发生波动，而 vmagent 的磁盘使用稳定且线性。

下表列出各 agent 资源使用的平均值：

| Agent | CPU (cores) | Memory (GB) | Network (KB/s) | Disk (MB/s) |
| --- | --- | --- | --- | --- |
| vmagent | 2.68 | 1.99 | 442 | 4.58 |
| Prometheus Agent | 2.26 | 13.7 | 410 | 10.4 |
| Grafana Agent | 2.79 | 17.1 | 408 | 21.0 |

## 加餐：使用 Prometheus 与 VictoriaMetrics 整套栈

对比完 agent 的性能与资源占用后，我们还想对比使用 Prometheus 与 VictoriaMetrics 各自 TSDB + agent 整套栈时的性能与资源占用。
这一轮我们仍使用 5000 台主机产生指标的基准设置，但数据写入 Prometheus 与 VictoriaMetrics 的 TSDB。远端接收端只处理写入负载，不执行读查询。

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p3-agents-combined-resource-usage.webp)各 agent 的 CPU、内存、网络与 IO 资源使用图

各 agent 的资源使用与前面测试的结果相近。相比 Prometheus agent，vmagent 使用更少的 CPU 与内存。

以下是 TSDB 的资源使用：

[](https://victoriametrics.com/blog/comparing-agents-for-scraping/p3-tsdb-combined-resource-usage.webp)VictoriaMetrics 与 Prometheus 接收端的 CPU、内存、网络与 IO 资源使用图

VictoriaMetrics 的平均 CPU 使用比 Prometheus **低 7 倍**（分别为 **2.87** 和 **20.2** cores）。
VictoriaMetrics 的内存使用（RSS）比 Prometheus **低 4 倍**（分别为 **16.8GB** 和 **69.0GB**）。
同时可以看出 VictoriaMetrics 的资源使用模式更稳定。Prometheus 有明显的资源尖峰，由其每两小时一次的 compaction 与 WAL 截断引起。VictoriaMetrics 存储使用[不同的存储引擎](https://valyala.medium.com/how-victoriametrics-makes-instant-snapshots-for-multi-terabyte-time-series-data-e1f3fb0e0282)，使资源使用更平滑。

下图示意两种 agent 写入路径的关键差异：

```
   vmagent                                 Prometheus / Grafana Agent
   ┌──────────────────────┐                ┌──────────────────────────┐
   │ scrape 5000 targets  │                │ scrape 5000 targets      │
   └──────────┬───────────┘                └────────────┬─────────────┘
              │ stream parsing（流式解析）               │ 整块读入内存
              ▼                                         ▼
   ┌──────────────────────┐                ┌──────────────────────────┐
   │ 内存队列（正常时）    │                │ TSDB WAL（固定 2h 区间）  │
   │ 磁盘队列（落后时）    │                │ 定期截断 → 尖峰           │
   │ 512MB 压缩块          │                └────────────┬─────────────┘
   └──────────┬───────────┘                             │
              │ VictoriaMetrics remote write（压缩）      │ Prometheus remote write（snappy）
              ▼                                         ▼
   ┌──────────────────────┐                ┌──────────────────────────┐
   │ 网络 4.78MB/s         │                │ 网络 15.2 ~ 17.3MB/s     │
   │ 内存 2.2GB            │                │ 内存 19 ~ 25.3GB         │
   └──────────────────────┘                └──────────────────────────┘
```

## 结论

为你的监控需求选择合适的 agent，对监控栈的性能与资源占用至关重要。本文对比了 Grafana Agent、Prometheus Agent 与 VictoriaMetrics vmagent 的性能与资源占用。

需要注意，vmagent 兼容任何接受 Prometheus remote write 协议的数据库。
这意味着你可以用 vmagent 立即减少监控栈中抓取与 remote write 指标所需的资源。请参阅[快速开始](https://docs.victoriametrics.com/vmagent/#quick-start)指南，在你自己的负载上试用，对比 vmagent 与当前方案的性能与资源占用。

> 💡 **译注**：**stream parsing mode** 是 vmagent 低内存的关键。默认模式下，vmagent 会先把整个响应体读入内存再解析；开启 `-promscrape.streamParse` 后，它边读边解析，内存峰值只与单个 series 相关，而非整个响应体大小。这与文中的 2.2GB vs 19GB 内存差异直接相关。同时要注意，agent 之间的网络差异主要来自压缩算法，而非抓取效率——对比时需区分这两类成本。

- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [performance](https://victoriametrics.com/blog/tags/performance/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)

---

## 总结

**关键结论**

- 这通过更频繁地截断 WAL 降低了最大磁盘使用，但也导致磁盘使用尖峰更频繁，尖峰最高用到 95.5MB/s 的磁盘带宽
- 磁盘：300GB SSD
- 磁盘：200GB SSD

**行文脉络**

- Agent 概览
- 性能指标与基准测试
- 测试
- 常规运行
- 模拟远端目标不可用
- 加餐：使用 Prometheus 与 VictoriaMetrics 整套栈
- 结论

*（本段由正文结构与核心要点自动整理。）*
