# VictoriaMetrics 以全球最具成本效益的监控削减 90% 数据存储账单

> 原文标题：VictoriaMetrics slashes data storage bills by 90% with world’s most cost-efficient monitoring
> 原文链接：https://victoriametrics.com/blog/victoriametrics-slashes-data-storage-bills-with-worlds-most-cost-efficient-monitoring/
> 发布日期：2024-05-30

---


## 核心要点

- VictoriaMetrics 优化的数据结构与高效编码的算法相结合，把数据处理与存储的能源成本降低多达 90%
- 相比其他同类技术，VictoriaMetrics 的架构把数据处理与存储所需的能源最多降低了 90%
- 使用 VictoriaMetrics 后 Grammarly 的成本降低了 10 倍
- 实践中，这可带来 10 倍的云成本节省，并最多节省 4 倍网络成本
- 在一项基准测试中，VictoriaMetrics 全面胜出 Prometheus：内存使用少 1.7 倍、磁盘空间少 2.5 倍，平均查询延迟快 16 倍

## 导读

VictoriaMetrics 优化的数据结构与高效编码的算法相结合，把数据处理与存储的能源成本降低多达 90%；相比其他同类技术，VictoriaMetrics 的架构把数据处理与存储所需的能源最多降低了 90%；使用 VictoriaMetrics 后 Grammarly 的成本降低了 10 倍。全文分 6 个小节展开。

---

## VictoriaMetrics 的查询延迟比开源标准 Prometheus 快 16 倍

今天我们很高兴分享一项客户调研，它表明 VictoriaMetrics 是全球最具成本效益的监控方案！

真实世界的成果显示，客户在技术栈中采用 VictoriaMetrics 后，可以节省能源成本，并更快达成 Net Zero 碳中和合规。

VictoriaMetrics 优化的数据结构与高效编码的算法相结合，把数据处理与[存储的能源成本降低多达 90%](https://www.grammarly.com/blog/engineering/monitoring-with-victoriametrics/)。与 InfluxDB、Prometheus 等同类方案相比，VictoriaMetrics 的客户与用户所需的中央处理器（CPU）算力与随机存取存储器（RAM）显著更少。实践中，这可带来 10 倍的云成本节省，并[最多节省 4 倍](https://victoriametrics.com/blog/victoriametrics-remote-write/)网络成本。

在 IT 预算压力加大之际，VictoriaMetrics 最小化了数据存储所需的硬件，减少了对物理服务器的依赖——物理服务器往往昂贵、不可靠且难以管理。VictoriaMetrics 运行所需的硬件与计算资源更少，却不必牺牲性能，从而在设备升级上进一步省钱。

## VictoriaMetrics 把 Prometheus 甩在身后

作为全球使用最广泛的开源监控系统 Prometheus 的 drop-in replacement（直接替换），VictoriaMetrics 提供了更高效的软件方案。在一项基准测试中，[VictoriaMetrics 全面胜出 Prometheus](https://victoriametrics.com/blog/reducing-costs-p1/)：内存使用少 1.7 倍、磁盘空间少 2.5 倍，平均查询延迟快 16 倍。这一显著的性能提升可转化为可观的成本节省。

现有监控方案价格高昂，且因架构复杂、资源消耗大而在可扩展性上受限。这些限制迫使企业要么只监控一部分数据，要么承担高额费用。VictoriaMetrics 的开源路线打破了这道成本壁垒，企业可以优化性能、减少数据搬运相关成本，并获得对整体数据图景的全面视图——避免专有软件通常伴随的高昂许可费与硬件投入。

*「企业需要一个能跟上不断增长的数据量、又不至于掏空钱包的监控方案」VictoriaMetrics 联合创始人 Roman Khavronenko 表示。「借助 VictoriaMetrics，企业既能享受开源软件的力量、聪明的数据管理技巧与可扩展性，又能获得无与伦比的成本效益。」*

## VictoriaMetrics 的实践

组织越来越被 VictoriaMetrics 的简单、可靠与高效所吸引。[CERN 的紧凑缪子线圈（CMS）实验](https://docs.victoriametrics.com/casestudies/#cern)在遇到存储与扩展性问题后转向 VictoriaMetrics。相比其他同类技术，VictoriaMetrics 的架构把数据处理与存储所需的能源最多降低了 90%。

同样，[Roblox](https://www.datanami.com/2023/05/30/why-roblox-picked-victoriametrics-for-observability-data-overhaul/) 与 [Grammarly](https://www.grammarly.com/blog/engineering/monitoring-with-victoriametrics/) 也转向 VictoriaMetrics 以满足监控需求。拥有超过 2 亿月活用户的 Roblox 现在可以把每秒 1.2 亿个数据点摄取进其 VictoriaMetrics 集群，而 Grammarly 可以保留 18 个月的数据，完全不必担心存储费用过高。使用 VictoriaMetrics 后 Grammarly 的成本降低了 10 倍。

## 剥离「依赖膨胀」

许多组织受困于依赖膨胀（dependency bloat）——软件项目携带过多不必要的依赖，导致性能变慢、体积变大、复杂度上升。通过移除这些不必要的依赖，VictoriaMetrics 不仅提升了性能，还显著增强了成本效益。VictoriaMetrics 只从库中取用必要的功能，并实现量身定制的方案，从而降低资源使用，最终降低基础设施成本。

## VictoriaLogs，即将发布……

VictoriaMetrics 即将宣布其开源、易用的日志数据库 VictoriaLogs 正式可用（general availability）。与 VictoriaMetrics 类似，VictoriaLogs 比市场上其他方案（如 Elasticsearch 与 Grafana Loki）更具成本效益、更可靠。VictoriaLogs 更高的效率意味着在相同硬件上可处理比竞争对手多达 30 倍的数据量。

## 开始使用

开始使用 [VictoriaMetrics](https://docs.victoriametrics.com/quick-start/?_gl=1*rrrckw*_ga*MTI4MTAxNDMxMC4xNzEwNzExNTM2*_ga_N9SVT8S3HK*MTcxNzAwMTk0OC43OC4xLjE3MTcwMDE5NTAuNTguMC4w)

开始使用 [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/quickstart/?_gl=1*1oxff7v*_ga*MTI4MTAxNDMxMC4xNzEwNzExNTM2*_ga_N9SVT8S3HK*MTcxNzAwMTk0OC43OC4xLjE3MTcwMDIwMzMuNTYuMC4w)

下图示意成本差异的来源：同一份指标数据在两种存储引擎下的资源消耗对比。

```
   ┌──────────────── 相同原始数据（同一 scrape 负载） ────────────────┐
   │                                                                  │
   │   Prometheus                          VictoriaMetrics            │
   │   ┌────────────────────┐              ┌────────────────────┐     │
   │   │ 内存 8.12/12 GiB   │              │ 内存 4.5/12 GiB    │     │
   │   │ 磁盘 83.5 GiB      │              │ 磁盘 33 GiB        │     │
   │   │ 读延迟 p50 70.5ms  │              │ 读延迟 p50 4.3ms   │     │
   │   └────────────────────┘              └────────────────────┘     │
   │            │                                    │                │
   │            ▼                                    ▼                │
   │   2h 固定区间 + Gorilla         改进型 Gorilla 压缩 +             │
   │   + 每 2h compaction 尖峰        更紧凑的索引 + 平滑合并           │
   └──────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
                        存储/能源成本下降最多 90%
```

> 💡 **译注**：文中「30x bigger data volumes on the same hardware」与「成本降低 10x」这类倍数都来自厂商自测或客户案例，对比基数（数据量、查询模式、硬件规格）各不相同，不能直接横向拼成一条结论。阅读这类收益数字时，重点看它比的是什么：磁盘压缩率、CPU 指令效率，还是运维人力成本。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [metrics](https://victoriametrics.com/blog/tags/metrics/)
- [cost-efficiency](https://victoriametrics.com/blog/tags/cost-efficiency/)
- [cost savings](https://victoriametrics.com/blog/tags/cost-savings/)

---

## 总结

**关键结论**

- VictoriaMetrics 优化的数据结构与高效编码的算法相结合，把数据处理与存储的能源成本降低多达 90%
- 相比其他同类技术，VictoriaMetrics 的架构把数据处理与存储所需的能源最多降低了 90%
- 使用 VictoriaMetrics 后 Grammarly 的成本降低了 10 倍

**行文脉络**

- VictoriaMetrics 的查询延迟比开源标准 Prometheus 快 16 倍
- VictoriaMetrics 把 Prometheus 甩在身后
- VictoriaMetrics 的实践
- 剥离「依赖膨胀」
- VictoriaLogs，即将发布……
- 开始使用

*（本段由正文结构与核心要点自动整理。）*
