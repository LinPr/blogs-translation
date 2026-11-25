# 多级可观测性：应对多样化工作负载的实用方案

> 原文标题：Multi-tiered Observability: A Practical Way to Handle Diverse Workloads
> 原文链接：https://victoriametrics.com/blog/multi-tier-observability-a-practical-way-to-handle-diverse-workloads/
> 发布日期：2026-05-08

---


## 核心要点

- 业务关键系统还要求可靠的告警与高可用，往往需要好几个 9 的可靠性
- 例如，关键 tier 可以 7×24 告警，而噪声大的 tier 可以限制在业务时间段内
- 这可以降低成本、提升可靠性，并避免噪声大的工作负载影响关键监控流程
- 一个噪声大或行为异常的系统可能占满容量并引入 high cardinality 问题，进而导致 out-of-memory、查询变慢，甚至把可观测性后端拖垮
- 支持长期 retention

## 导读

**摘要**：本文介绍多级（multi-tiered）架构如何改进可观测性架构——把 metrics 分离到不同的 tier，例如默认工作负载、high cardinality 数据与业务关键监控。多个 tier 在大规模场景下带来诸多好处，包括更好的成本控制、更可靠的告警、工作负载隔离，以及更灵活的数据 retention。多级架构的主要优势在于：每一类可观测性数据都能按其真实价值与运维重要性来处理，而不是强行让所有数据走同一套基础设施。（全文分 6 个小节展开。）

---

大型企业的可观测性很少能「一招通吃」。[VictoriaMetrics 拓扑指南](https://docs.victoriametrics.com/guides/vm-architectures/index.html)说明了为什么随着规模、隔离性与可靠性要求的增长，需要不同的部署形态。不同的工作负载需要不同的取舍：有些需要长 retention 以支持审计与趋势分析，有些则需要更高分辨率以便调试。业务关键系统还要求可靠的告警与高可用，往往需要好几个 9 的可靠性。

单一的 observability 配置无法有效支撑如此宽泛的画像。更好的做法是提前识别这些差异，并设计一套与每类工作负载在 retention、分辨率、告警与成本方面的需求相匹配的架构。本文提出另一种思路：多级可观测性。借助它，负责可观测性的团队可以为公司其他团队标准化可观测性服务的「档位」。

今天展示的具体实现基于一个真实场景，由一家使用 VictoriaMetrics OSS 的*大型交易公司*慷慨分享。我们要感谢带着方案来找我们的工程师。我们非常欣赏他们为分享挑战与解法所付出的出色努力，并希望通过把他们的思路分享给更广大的开源社区来回应这份付出。

## 规模化下的共享可观测性

设有专门可观测性服务团队的公司，通常起步于一个集中式、高可用的集群，通过共享后端服务所有内部系统。

这种模式可以长期运转良好，因为：

- 使用体验简单。
- 支持长期 retention。
- 提供聚合所有系统数据的全局视图。
- 是配置 alert 与 recording rule 的中心点。

## 当单一后端不够用

随着系统增长，集中化的取舍会变得明显。超过某个临界点后，单一共享的可观测性后端就难以满足所有多样化需求。一个噪声大或行为异常的系统可能占满容量并引入 [high cardinality 问题](https://docs.victoriametrics.com/faq/index.html#what-is-high-cardinality)，进而导致 out-of-memory、查询变慢，甚至把可观测性后端拖垮。

业务关键团队受影响最大：他们的告警延迟触发，或者根本不触发。总体而言，当后端处于高负载时，可观测性体验会退化，迫使运维做出妥协，例如断开非关键系统、过滤数据或缩短 retention。

如果你正处于这种状况，而公司还期望继续增长，那么增加容量多半不是答案。这正是转向 multi-tier 开始有意义的时刻。

> 💡 **译注**：cardinality 指 **time series 的唯一 label 组合数量**。`http_requests_total{path="/a",status="200"}` 与 `{path="/b",status="200"}` 是两条不同的 series。当某个 label（例如 `user_id`、`request_id`、`pod_name`）取值极多时，series 数量会爆炸式增长，索引与内存开销随之飙升——这就是 high cardinality 成为 TSDB 首要成本来源的原因。它的破坏性不在于「数据多」，而在于「维度多」。

## 用 VictoriaMetrics 实现多级可观测性

关键问题不再是「我们能否存储和查询 metrics」，而是「我们能否以清晰的分级、可预测的成本、以及环境与工作负载之间的强隔离来做到这一点？」

我们见到过一种效果极佳的做法：三层架构，每层有不同的服务质量（Quality of Service，QoS）目标，各自运行在自己的基础设施上。每个 tier 提供不同的服务档位：

- **默认 tier**：面向不需要高可靠性或严格 SLA 的标准应用。该 tier 保持现有的 scrape、labeling 与 alerting 方式。对多数服务而言体验熟悉，同时不会为非关键需求过度供给资源。
- **High-cardinality tier**：面向带有 high cardinality metrics 的工作负载，或大规模的类遥测实验、开发环境、以及「噪声很大」的 exporter。这种隔离把资源密集型工作负载限制住，减少对其他 tier 的影响。
- **业务关键 tier**：保留给需要高可用与高性能的业务关键工作负载。它强制多可用区部署、严格的 cardinality 限制与合规要求。

我们可以用 vmagent 与 VictoriaMetrics cluster 来实现这套架构：

- [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/)：抓取 metrics 并把它们转发到合适的集群。
- [VictoriaMetrics cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)：位于 vmagent 之后，存储被拆分到多个 VictoriaMetrics cluster，每个 cluster 专属于一个 QoS tier。VictoriaMetrics 的 cluster 版本[经 benchmark 验证具备极高的资源效率](https://docs.victoriametrics.com/victoriametrics/articles/#benchmarks)，写入、存储与查询路径由独立组件构成、可水平扩展，并支持多节点、多可用区拓扑。

下图示意用多级方案来提供不同 QoS 等级的整体结构：

```
                         ┌───────────────────────────────────────────┐
                         │              vmagent                      │
                         │  scrape → relabel → stream aggregation     │
                         │  →（按 label 分片/复制）→ 多目的地        │
                         └────┬──────────────┬───────────────┬───────┘
                              │              │               │
              remote_write    │              │               │
                              ▼              ▼               ▼
                  ┌───────────────┐ ┌────────────────┐ ┌──────────────────┐
                  │ 默认 tier     │ │ High-cardinality│ │ 业务关键 tier    │
                  │               │ │     tier        │ │                  │
                  │ ┌───────────┐ │ │ ┌────────────┐  │ │ ┌──────────────┐ │
                  │ │ vminsert  │ │ │ │ vminsert   │  │ │ │ vminsert     │ │
                  │ └─────┬─────┘ │ │ └─────┬──────┘  │ │ └──────┬───────┘ │
                  │       ▼       │ │       ▼         │ │        ▼         │
                  │ ┌───────────┐ │ │ ┌────────────┐  │ │ ┌──────────────┐ │
                  │ │ vmstorage │ │ │ │ vmstorage  │  │ │ │ vmstorage    │ │
                  │ │ 3-6 月    │ │ │ │ 1 个月     │  │ │ │ 1 年+，多 AZ │ │
                  │ └─────┬─────┘ │ │ └─────┬──────┘  │ │ └──────┬───────┘ │
                  │       ▼       │ │       ▼         │ │        ▼         │
                  │ ┌───────────┐ │ │ ┌────────────┐  │ │ ┌──────────────┐ │
                  │ │ vmselect  │ │ │ │ vmselect   │  │ │ │ vmselect     │ │
                  │ └─────┬─────┘ │ │ └─────┬──────┘  │ │ └──────┬───────┘ │
                  │       ▼       │ │       ▼         │ │        ▼         │
                  │ ┌───────────┐ │ │ ┌────────────┐  │ │ ┌──────────────┐ │
                  │ │ vmalert   │ │ │ │ vmalert    │  │ │ │ vmalert      │ │
                  │ └─────┬─────┘ │ │ └─────┬──────┘  │ │ └──────┬───────┘ │
                  └───────┼───────┘ └───────┼─────────┘ └────────┼─────────┘
                          │                 │                    │
                          └─────────────────┼────────────────────┘
                                            ▼
                              ┌───────────────────────────┐
                              │  全局 vmselect（Grafana） │
                              │  全局 Alertmanager        │
                              └───────────────────────────┘
```

我们可以把 Grafana 通过[全局 vmselect](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#multi-level-cluster-setup) 接入每个 tier，从而获得全局视图。在告警规则方面，我们可以在每个 tier 中接入独立的 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 以获得更好的隔离性。告警通知随后被转发到全局的 Alertmanager 部署。

下图示意三层之上的统一 dashboard 与告警体系：

```
   用户 / SRE                    查询与告警平面                 存储平面
  ┌──────────────┐          ┌──────────────────────┐      ┌──────────────┐
  │   Grafana    │─────────▶│ 全局 vmselect        │─────▶│ 默认 tier    │
  │  （统一视图）│          │ （fan-out 到各 tier）│      └──────────────┘
  └──────────────┘          │                      │─────▶┌──────────────┐
                            │                      │      │ HC tier      │
  ┌──────────────┐          │                      │      └──────────────┘
  │ Alertmanager │◀─────────│ 各 tier 的 vmalert   │─────▶┌──────────────┐
  │  （全局）    │          └──────────────────────┘      │ 业务关键 tier│
  └──────────────┘                                        └──────────────┘
```

### 服务质量等级

设计多级方案时，为每个 tier 定义服务等级很重要。这些定义应与业务价值和运维需求一致。

下表给出每个 tier 的一些示例参数。请根据需要调整为符合你要求的取值。

| 参数 | 默认 tier | High-cardinality tier | 业务关键 tier |
| --- | --- | --- | --- |
| Retention 时长 | 够日常调试即可，通常 3-6 个月。 | 默认 1 个月 retention。 | 1 年（或更长），用于支撑审计、事故复盘与长期 SLO 分析。 |
| Scrape 间隔 | 默认值（30-60s）对日常监控足够，同时保持成本可控。 | 足够长（>60s）以控制存储成本。 | 较短（例如 15-30s），以便对关键系统实现快速异常检测与高保真 SLO 跟踪。 |
| Cardinality 限制器 | 中等限制：允许正常增长，同时针对异常尖峰告警。 | 严格限制：激进地限制 cardinality，强制清晰的 label 规范，丢弃过于细粒度的 series。 | 紧但有可预测的上限：允许 SLO 与根因分析所需的 label，但限制 label 数量。 |
| 可用性/拓扑 | 单 region 或单 AZ，简单 HA（例如带冗余但不保证严格 failover 的小集群）。 | 单 region、最小冗余；为成本与快速重建而优化，而非追求最大 uptime。 | 多 AZ 或多节点集群，带冗余与 failover，按严格的可用性与持久性要求调优。 |
| 查询限制 | 中等：为典型 dashboard 平衡查询性能，同时防止失控的临时探索占满共享资源。 | 高：允许大规模数据扫描，以便调试噪声大的遥测或实验性工作负载，不设人为上限。 | 低：强制紧而可预测的约束，保证 SLO dashboard 与告警在排障高峰负载下依然快速可靠，且不会危及系统可靠性。 |

### 运行多级 vmagent

vmagent 对**所有** metric sample（无论 scrape 得到还是 push 进来）都支持限制、relabeling、去重与 stream aggregation。这让我们能在把 metric sample 存入 VictoriaMetrics cluster 之前对其做加工、复制、路由与分片。完整流程可参考[「Life of a Sample」](https://docs.victoriametrics.com/victoriametrics/vmagent/#life-of-a-sample)。

以下是几个可以控制数据如何流经 vmagent 的 flag 示例：

| Flag | 说明 |
| --- | --- |
| **写入端的 cardinality 限制器**`remoteWrite.maxHourlySeries`、`remoteWrite.maxDailySeries` | 限制 vmagent 每小时或每天向某个 remote endpoint 发送多少个唯一 series。 |
| **Scrape 配置与分辨率**`promscrape.config`、`scrape_interval`、`scrape_timeout`、`sample_limit`、`series_limit`、`label_limit` | 让 vmagent 指向你的 Prometheus 风格 [scrape 配置](https://docs.victoriametrics.com/victoriametrics/sd_configs/#scrape_configs)。对业务关键的 job 使用更短的间隔与更紧的单目标限制。 |
| **全局与按目的地 relabeling**`remoteWrite.relabelConfig`、`remoteWrite.urlRelabelConfig` | 在发送前按 remote 目的地[应用 relabeling](https://docs.victoriametrics.com/victoriametrics/relabeling/)，从而丢弃低价值 metrics、只把特定环境路由到某个 tier，或规范化 label。 |
| **复杂度限制**`maxLabelsPerTimeseries`、`maxLabelNameLen`、`maxLabelValueLen` | 限制 [label](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#labels) 数量与长度，避免过多 label 进入系统。 |
| **Stream aggregation 与去重**`streamAggr.config`、`streamAggr.dedupInterval`、`remoteWrite.streamAggr.config`、`remoteWrite.streamAggr.dedupInterval` | 配置全局或按目的地的[聚合](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)与[去重](https://docs.victoriametrics.com/victoriametrics/vmagent/#flexible-deduplication)间隔，让 vmagent 在发送前聚合或降采样 sample。 |
| **缓冲与持久性**`remoteWrite.tmpDataPath`、`remoteWrite.maxDiskUsagePerURL`、`remoteWrite.disableOnDiskQueue` | 控制远端存储不可用时 vmagent 如何[把未发送数据缓冲到磁盘](https://docs.victoriametrics.com/victoriametrics/vmagent/#on-disk-persistence)，包括每个目的地的最大磁盘用量，以及是否禁用磁盘队列。 |
| **跨后端分片与复制**`remoteWrite.shardByURL`、`remoteWrite.shardByURLReplicas`、`remoteWrite.shardByURL.labels`、`remoteWrite.shardByURL.ignoreLabels` | 决定 vmagent 是把 metrics [复制到所有已配置的 `remoteWrite.url`](https://docs.victoriametrics.com/victoriametrics/vmagent/#replication-and-high-availability) 目标，还是按 label 在它们之间分片 series（可选 replicas）；适用于对某个 tier 做水平扩展，或把业务关键数据复制到多个 region。 |

### 运行多级 VictoriaMetrics cluster

对于 [VictoriaMetrics cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)，我们通过配置 `vmstorage`、`vmselect` 与 `vminsert`，为每个 tier 编码不同的 retention、cardinality 与可用性策略。以下是一些值得注意的参数示例：

| Flag | 说明 |
| --- | --- |
| **数据 retention**（`vmstorage`）`retentionPeriod` | 设定[数据在删除前存储多久](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#cluster-setup)。 |
| **存储端 cardinality 限制**（`vmstorage`）`storage.maxHourlySeries`、`storage.maxDailySeries` | 对每个 `vmstorage` 节点上活跃与每日唯一 time series 的数量[施加上限](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#cardinality-limiter)，共同构成集群级的 cardinality limiter。 |
| **磁盘安全与只读行为**（`vmstorage`）`storage.minFreeDiskSpaceBytes` | 控制当空闲磁盘低于阈值时 `vmstorage` 何时自动[切换到只读模式](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#readonly-mode)，这又会连带影响 vminsert 如何重新路由数据；关键 tier 通常使用更高的安全余量以降低写入中断风险。 |
| **复制与可用性**（`vmselect`）`replicationFactor`、`globalReplicationFactor` | 指定需要多少个 `vmstorage` 节点或 group 可用才能返回完整（而非被标记为 partial）的响应，以及[复制在 storage group 之间如何生效](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#replication-and-data-safety)；业务关键 tier 通常使用更高复制因子，并可能有多个 storage group。 |
| **一致性与可用性权衡**（`vmselect`）`search.denyPartialResponse` | 告诉 `vmselect`：当部分 `vmstorage` 节点不可用时，是返回部分结果，还是让查询失败。 |
| **拓扑与 tier 分离**（`vmselect`）`storageNode=groupName/addr`、`clusternativeListenAddr` | 用带 group 名称的 `storageNode` 把 storage 节点分配到[逻辑 group](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#multi-level-cluster-setup)，并为每个 group 设置不同的复制因子。`clusternativeListenAddr` 让你构建多级集群拓扑，由顶层 `vmselect` 向各 tier 专属集群 fan-out。 |

## 多 tier 的好处

最主要的好处是隔离：每个 tier 运行在独立系统中，防止互相影响。

此外，这种做法还带来其他好处，例如：

- 更好的资源分配
- 无缝迁移
- 可靠的告警

### 更好的资源分配

多级方案让我们能把每一类 metric 的价值与其真实业务价值对齐。

关键生产工作负载受益于专用的集群，这些集群配置了多 AZ 冗余以及充足的 CPU 与 IO 余量。相比之下，不那么关键的数据与 high cardinality 数据则由为成本（而非严格 SLA）优化的集群承载。这种分离大幅降低了以下风险：负载测试、实验性 label 或配置错误的 exporter 在非生产环境中影响到生产可观测性。

### 无缝迁移

用户会体验到无缝迁移：Grafana 继续通过 VictoriaMetrics 兼容 MetricsQL 的接口工作，因此既有的 PromQL dashboard 通常无需改动即可使用。VMUI 则支持直接做查询探索与排障。

label、filter 与 dashboard 可以组织起来，对用户隐藏 multi-tier 的复杂性，让他们只选择与自己相关的系统与环境。

### 可靠的告警

告警可以随你的可观测性栈一起扩展，每个 tier 可以有自己的告警策略。例如，关键 tier 可以 7×24 告警，而噪声大的 tier 可以限制在业务时间段内。

关键系统的 alert 不必只依赖写入到远端长期存储的 remote-write 路径，而是可以在数据 ingestion 的附近求值，同时 VictoriaMetrics 即使在高负载下也能提供一致的查询性能。

## 结论

对于面临类似增长与可靠性压力的可观测性团队，这种做法提供了一条切实可行的前进路径。

目标不只是采集与查询 metrics，而是对每一类工作负载都以稳定、隔离与效率之间的恰当平衡来做到这一点。这正是 VictoriaMetrics 被设计用来解决的那类可观测性问题。

*感谢开源社区与我们分享真实世界中的可观测性挑战。用户愿意记录挑战与解法，帮助整个社区构建更好的系统。*

## 常见问题

### 可观测性中的 multi-tier 架构是什么？

可观测性中的 multi-tier 架构，按监控数据的使用方式把数据分离到不同的层（tier）。例如，业务关键 metrics 可能需要高可用与强告警保证，而 high cardinality metrics 可能需要单独的限制与 retention 策略。这让每一类可观测性工作负载都能使用合适的存储、retention 与可靠性档位，而不必争抢同一份资源。

### multi-tier 架构对可观测性有哪些优势？

multi-tier 架构对可观测性的主要优势是更好的成本控制、更强的工作负载隔离、更可靠的告警，以及更灵活的数据 retention。团队可以给业务关键 metrics 提供更强的保护，把 high cardinality 工作负载放到单独的 tier，并以更具成本效益的方式存储低优先级数据。这使整个可观测性系统更容易针对不同用例做扩展与调优。

### 为什么 high cardinality metrics 很贵？

high cardinality metrics 之所以昂贵，是因为每一个唯一 label 组合都可能产生一条独立的 time series。随着服务、pod、用户、endpoint 或 tenant 数量增长，可观测性后端可能需要写入、索引、存储并查询数以百万计的唯一 series。这会增加基础设施用量、拖慢 dashboard，并让可观测性成本难以预测。

### 遥测路由如何改善可观测性？

遥测路由在数据到达长期存储或告警系统之前，让团队对数据的去向拥有更多控制权。团队不必对所有遥测一视同仁，而是可以按来源、重要性、cardinality、retention 需求或告警要求来路由数据。这可以降低成本、提升可靠性，并避免噪声大的工作负载影响关键监控流程。

### 团队什么时候应该超越单一可观测性后端？

当不同工作负载的需求差异很大时，团队就应考虑超越单一可观测性后端。常见信号包括：存储成本上升、查询变慢、噪声大的 high cardinality metrics、告警不可靠，或团队之间在 retention 与资源使用上产生冲突。multi-tier 方案让团队可以分离这些需求，而不是让单一共享系统过载。

---

## 总结

**关键结论**

- 业务关键系统还要求可靠的告警与高可用，往往需要好几个 9 的可靠性
- 例如，关键 tier 可以 7×24 告警，而噪声大的 tier 可以限制在业务时间段内
- 这可以降低成本、提升可靠性，并避免噪声大的工作负载影响关键监控流程

**行文脉络**

- 规模化下的共享可观测性
- 当单一后端不够用
- 用 VictoriaMetrics 实现多级可观测性
- 多 tier 的好处
- 结论
- 常见问题

*（本段由正文结构与核心要点自动整理。）*
