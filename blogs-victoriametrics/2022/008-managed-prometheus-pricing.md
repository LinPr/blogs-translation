# Managed Prometheus 的定价对比

> 原文标题：Pricing comparison for Managed Prometheus
> 原文链接：https://victoriametrics.com/blog/managed-prometheus-pricing/
> 发布日期：2022-04-04

---


## 核心要点

- 公平地说，Google 不会对 Google Cloud 自身的指标收费；它还对空 bucket 的稀疏指标（histogram）提供折扣，并承诺可降低 20–40% 的成本
- 实际上还略高一些：211k samples/s、约 110 万条唯一 time series
- 作为欢迎礼包，我们为新注册账户提供 $200 赠金——足够免费运行一个 2vCPU、4GB RAM 的 VictoriaMetrics 实例一个月！
- 把数据分辨率降到 1 分钟，成本将降到每月 $1.6k
- AWS 底层使用 Cortex 项目，因此磁盘占用预期约为每 sample 1–2 字节

## 导读

**摘要**：本文拆解托管 Prometheus 服务的定价，对比在 Amazon Managed Service for Prometheus 与 Google Cloud Managed Service for Prometheus、以及 VictoriaMetrics 上摄入与存储指标的成本。结果：AWS 约 $13K/月，Google 高得多，而 VictoriaMetrics 的价格要低得多且更可预测。（全文分 5 个小节展开。）

---

可观测性已成为许多公司及其业务的关键组成部分。

对采集与存储关键业务指标的系统的要求也随之提高。

监控系统需要可靠、可扩展、快速，最好还具备成本效益。而监控系统的这些特性从来不是免费或开箱即用的——你需要人，需要一支能构建并管理它的专业团队。

这正是托管方案所提供的东西——降低监控系统的运维负担与复杂度，同时提供企业级保障。提供类似服务的方案很多，但问题是：这样的服务要花多少钱？

本文比较使用托管 [Prometheus](https://prometheus.io/) 服务的成本——Prometheus 事实上已成为现代监控的标准。

我们要看看在 [Amazon Managed Service for Prometheus](https://aws.amazon.com/prometheus/)、[Google Cloud Managed Service for Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus) 与 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 上承载相同工作负载的成本是多少。

## 工作负载

为了定义工作负载，我们取平均数字：**1k 主机**，每台 **1k 个唯一 time series**，**5s 分辨率**（用 Prometheus 的说法是 `scrape interval`），至少保留 **1 个月**。

做一点简单算术，以建立共同基准：

```
1 个月是 730 小时
1,000 hosts x 1,000 metrics per node
  x 3600 seconds in an hour 
  x 730 hours in a month  
  / 5 seconds collection interval 
= 525,600,000,000 total monthly samples
Average ingestion speed = 200,000 samples/s
```

通常，工作负载不只涉及数据摄入，还涉及查询。查询这部分比摄入棘手得多，因为它取决于人们到底怎么使用摄入的数据、查询有多复杂、时间范围有多长。我们会在总结中回到这个问题。

## Amazon Managed Service for Prometheus

[Managed Service for Prometheus](https://aws.amazon.com/prometheus/) 的 AWS 完整定价说明与计算器见[这里](https://aws.amazon.com/prometheus/pricing/)。AWS 会对每个摄入的 metric sample 以及它占用的磁盘空间收费。

AWS 底层使用 Cortex 项目，因此磁盘占用预期约为每 sample 1–2 字节。摄入并存储上述工作负载的成本如下：

```
First 2 billion samples  $0.90 / 10M
Next 250 billion samples $0.35 / 10M
Over 252 billion samples $0.16 / 10M
2,000,000,000   x $0.0000000900 = $180.00 
250,000,000,000 x $0.0000000350 = $8750.00
273,600,000,000 x $0.0000000160 = $4377.60

Monthly metrics ingested total costs: 
$180.00 + $8750.00 + $4377.60 = $13307.60

Storage: $0.03/GB-Mo
525,600,000,000 samples x 1 byte = 525,600,000,000 bytes

Monthly storage costs: 525.6 GB x $0.03 per GB = $15.7

Total: $13307.60 + $15.7 = $13323.3
```

对于平均 200k samples/s 的摄入速率，存储 sample 的总成本约为每月 **$13k**。把数据分辨率降到 **1 分钟**，成本将降到每月 **$1.6k**。

## Google Cloud Managed Service for Prometheus

Google 的[监控定价](https://cloud.google.com/stackdriver/pricing#monitoring-pricing-summary)同样是基于摄入的 sample 数与摄入的字节数。因此成本估算如下：

```
First 50 billion samples $0.20 / 1M
Next 200 billion samples $0.16 / 1M
Over 250 billion samples $0.12 / 1M
50,000,000,000  x $0.000000200 = $10000.00
200,000,000,000 x $0.000000160 = $32000.00
275,600,000,000 x $0.000000120 = $33072.00

Monthly metrics ingested total costs: 
$10000.00 + $32000.00 + $33072.00 = $75072.00
```

*我没有把摄入数据的成本估算计入，因为按我的计算（以及 Google 的[计算器](https://cloud.google.com/products/calculator)），那个价格高得离谱。我相信是我算错了，或是我对定价表的理解有误。如果方便，请在评论中告诉我你对这项数据定价的估算。*

对于平均 200k samples/s 的摄入速率，存储 sample 的成本约为每月 **$75k**。把数据分辨率降到 **1 分钟**，成本将降到每月 **$8.7k**。公平地说，Google 不会对 Google Cloud 自身的指标收费；它还对空 bucket 的稀疏指标（histogram）提供折扣，并承诺可降低 20–40% 的成本。把这些考虑进去，**5s 分辨率**的成本可能降到 **$45k**，**1m 分辨率**则可能降到每月 **$5.2k**。

## VictoriaMetrics Cloud

2022 年 2 月我们宣布 [VictoriaMetrics Cloud 可用](https://victoriametrics.com/blog/managed-victoriametrics-announcement/)，并估算过它在最小实例上能承载的工作负载。在 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 中，不对 sample 数或 cardinality 收费，入向流量也是免费的。客户只为三样东西付费：计算资源（vCPU 与内存）、存储容量与出向流量。

在 [VictoriaMetrics Cloud 可用性](https://victoriametrics.com/blog/managed-victoriametrics-announcement/)公告中，我们使用的工作负载与本文非常接近。实际上还略高一些：211k samples/s、约 110 万条唯一 time series。VictoriaMetrics 在 t3.medium 的 AWS 实例上轻松承载这个工作负载（外加读负载），因此成本如下：

```
Compute: $0.25/h for t3.medium instance

Monthly compute costs:
730 * $0.25 = $182.5/month for t3.medium

Storage: $0.002/h for 10GB
525,600,000,000 samples x 0.9 bytes = 473,040,000,000.00 bytes
For 1 month retention in VM we need to have enough space 
for +1 retention unit, so we multiply it by 2 
= 440 GB * 2 = 880 GB =~ 1TB

Monthly storage costs:
730 * (1000/10) * $0.002 = $146/month for 1TB disk

Monthly metrics ingested total costs: 
$182.50 + $146.00 = $328.50
```

> 💡 **译注**：这里 `retention` 相关的磁盘预留逻辑是 VictoriaMetrics 的常见容量规划经验：为了支持 `-retentionPeriod=1` 以及后台 merge 的空间放大，通常需要按「数据量 × 2」准备磁盘。上述计算把 440 GB 的样本量乘以 2 得到约 880 GB，四舍五入为 1 TB。

对于相同工作负载，[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 的价格比 [Amazon Managed Service for Prometheus](https://aws.amazon.com/prometheus/) 低 **40 倍**，比 [Google Cloud Managed Service for Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus) 低 **228 倍**。

我同意这个对比并非真正意义上的「苹果对苹果」。在 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 中，无论现有工作负载多少，你都要为计算资源付费——10k samples/s 与 100k samples/s 大约都是每月 $200。而在 [Amazon Managed Service for Prometheus](https://aws.amazon.com/prometheus/) 与 [Google Cloud Managed Service for Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus) 中，你只为实际写入的数据付费。另一方面，[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 的成本估算极其可预测且透明。

下图对比三种方案的计费模型：

```
  ┌──────────────────────────────────────────────────────────────────────┐
  │                        计费维度对比                                  │
  ├──────────────────┬─────────────────────┬─────────────────────────────┤
  │ 维度             │ AWS / Google 托管   │ VictoriaMetrics Cloud       │
  ├──────────────────┼─────────────────────┼─────────────────────────────┤
  │ 摄入 sample 数   │ 按量计费            │ 不计费                      │
  │ cardinality      │ 间接影响成本        │ 不计费                      │
  │ 入向流量         │ 计入                │ 免费                        │
  │ 计算资源         │ 隐含在按量计费中    │ 按 vCPU / 内存规格计费      │
  │ 存储             │ 按 GB-Mo 计费       │ 按磁盘容量计费              │
  │ 出向流量         │ 计入                │ 计费                        │
  │ 成本可预测性     │ 随写入量波动        │ 高（固定规格）              │
  └──────────────────┴─────────────────────┴─────────────────────────────┘

  相同工作负载（200k samples/s、保留 1 个月）月成本：

  AWS      ████████████████████████████████████████████  ~$13,323
  Google   ██████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████  ~$75,072
  VM       █  ~$328.5
```

## 总结

这次对比中我们跳过了读查询的价格，因为它与使用场景高度相关。有些公司一天只打开几次 Grafana 仪表盘看指标，有些公司则要跑相当昂贵的、覆盖一个月周期的、用于 SLO 计算的 recording rule。我建议读者自行估算读负载的成本。至于摄入成本的估算，建议使用 Google 与 AWS 提供的计算器，或使用我为本文制作的[电子表格](https://docs.google.com/spreadsheets/d/16C34YXjb64iP0gEUNwr48f_XmBujAPLM66hMUxgCP6Q/edit#gid=0)。按这些计算，sample 摄入速率与成本（不含存储成本）的关系如下：

[](https://victoriametrics.com/blog/managed-prometheus-pricing/pricing-comparison.webp)基于摄入速率的 AWS 与 Google 托管 Prometheus 定价对比

在 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 中，**100 万 samples/s** 的摄入速率可以由 m5.8xlarge 实例承载，每月大约 **$6k**；而在 AWS 与 Google 的托管 Prometheus 服务中，这分别要花 **$47k（7 倍）** 与 **$327k（54 倍）**。我相信 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 是中高工作负载的绝佳选择。

除了 VictoriaMetrics 本身提供的全部特性外，该服务还提供易于配置与运行的监控方案，没有额外的复杂度与维护负担。作为欢迎礼包，我们为[新注册账户](https://console.victoriametrics.cloud/signUp)提供 **$200** 赠金——足够免费运行一个 2vCPU、4GB RAM 的 VictoriaMetrics 实例一个月！

## 常见问题（Frequently Asked Questions）

### Amazon Managed Service for Prometheus 与 Google Cloud Managed Service for Prometheus 之间的主要定价差异是什么？

AWS 与 Google 都采用按用量计费，但它们在摄入、存储与查询/读活动上的计费模型不同。在 VictoriaMetrics，我们建议查阅各服务商当前的定价页面，因为成本会快速变化，并且高度取决于工作负载规模与使用模式。

### 是否有本文估算未包含的隐藏成本或可变费用（例如读/查询流量、网络出口）？

有。查询/读活动、网络传输、retention、scrape 频率与高基数指标都会影响最终账单。在本文中，我们把定价估算视为工作负载示例，而非固定总额。团队应基于自身架构与用量验证成本。

### 这些托管 Prometheus 方案在 SLA、性能与支持上有差异吗？

有。AWS 与 Google 在架构、区域可用性、retention、集成、SLA 与支持选项上都不同。在 VictoriaMetrics，我们建议在为生产工作负载选择托管 Prometheus 服务之前，先阅读各服务商的官方文档与支持条款。

### 托管 Prometheus 服务的定价在摄入、存储与查询用量上是怎么计算的？

托管 Prometheus 的定价通常由摄入的 sample 数、存储的数据量、retention 周期以及查询/读量决定。在 VictoriaMetrics，我们建议围绕 scrape 间隔、active series 数量、cardinality 以及仪表盘或告警的频率来建模成本。关于我们云端各套餐的最新信息，请阅读这篇博客：[https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/](https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/)

### 使用托管 Prometheus 服务是否就不再需要管理基础设施、扩缩容与维护？

它减少了基础设施方面的工作，但并没有消除全部运维责任。团队仍需管理指标量、cardinality、scrape 间隔、仪表盘、告警、访问与成本。在 VictoriaMetrics，我们认为托管服务是降低而非消除这些负担。
