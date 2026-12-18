# Grafana Mimir 与 VictoriaMetrics：性能测试

> 原文标题：Grafana Mimir and VictoriaMetrics: performance tests
> 原文链接：https://victoriametrics.com/blog/mimir-benchmark/
> 发布日期：2022-09-09

---


## 核心要点

- 这个改动把唯一目标数从 6000 增加到 8000，并启动 4 个 vmagent 副本（各带唯一 label），总共把负载提升 8000 4 / 6000 =~ 5 倍
- 基准测试运行了 24 小时
- 发送给 VictoriaMetrics 与 Mimir 的样本总数约为 310 亿：360K samples/s 86400
- 基准测试期间产生的新 time series 总数约为 1360 万：5.5M initial series + 6K series/min 60min 24
- 相同工作负载下，VictoriaMetrics 少用 1.7 倍 CPU

## 导读

[Grafana Labs Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/) 是一个新的时间序列数据库，采用 [AGPLv3 许可证](https://github.com/grafana/mimir/blob/12a75c3487c05e3be607a9418d4ec967fcdcab00/LICENSE)。它的工程团队做得很出色：从 [Cortex TSDB](https://github.com/cortexproject/cortex) 中汲取了最好的部分，同时降低了复杂度、提升了可扩展性。（全文分 5 个小节展开。）

---

根据 [Grafana Labs 的测试](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/)，Mimir 可以扩展到 10 亿 active time series 与 5000 万 samples/s 的摄入速率。该基准测试需要运行一个拥有 7,000 个 CPU 核、30 TiB 内存的集群，据我所知这是最大、最昂贵的公开时间序列数据库基准测试。干得漂亮！

复现如此规模的基准测试并不容易。幸运的是，大多数情况下用户的工作负载要求要低得多，也更容易模拟。在本文中，我将尝试比较 VictoriaMetrics 与 Grafana Mimir 集群在相同硬件上、中等工作负载下的性能与资源占用。

## 方法论

比较两个不同产品时，最复杂的事情是保持透明与中立，尤其当你对其中一个产品非常熟悉、对另一个完全陌生时。关于这一点，我要特别感谢 Mimir 的工程团队——在准备这次基准测试时我们联系了他们。他们乐于回答产品相关问题、解释实现细节，这非常有帮助。

VictoriaMetrics 与 Grafana Mimir 都是时间序列数据库，支持大体相同的协议与 API。然而它们的架构与组件不同，这让比较变得更复杂。在基准测试中，我会取一组有限的资源，并尽我所能把它们分配给两个集群。

然后我会跑一轮基准测试，看看两个方案如何处理相同的工作负载，以及它们使用所分配资源的效率如何。

基准测试运行在 [Google Kubernetes Engine](https://cloud.google.com/kubernetes-engine) 上，节点类型为 `e2-standard-16`（每节点 16 vCPU、64GiB 内存），持久卷使用标准 SSD。

> 💡 **译注**：所谓 active time series（活跃时间序列），指在某个时间窗口内（VictoriaMetrics 默认为过去 1 小时，Mimir/Prometheus 默认为 5 分钟）有新 sample 写入的 series。它是衡量 TSDB 内存压力的关键指标——每个活跃 series 都需要在内存索引中占位，因此「活跃 series 数量」通常比「摄入速率」更能决定集群规模。本文后面反复对比的就是这个数字。

## Prometheus-benchmark 工具

为了生成负载，我会使用 [Prometheus-benchmark](https://github.com/VictoriaMetrics/prometheus-benchmark) 工具。它在 VictoriaMetrics 内部用于测试与基准化新版本。我认为这个工具生成的是接近生产环境的负载，原因如下：

- 它使用真实的 [node_exporter](https://github.com/prometheus/node_exporter) 目标作为指标摄入源，这与大多数生产环境的情况一致；
- 它使用推荐给 node_exporter 的[告警规则列表](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)作为读查询源；
- 非零的指标 churn rate 会带来额外压力，模拟 Kubernetes 中 pod 周期性重新部署的场景。

基准测试运行两组完全隔离、配置相同的服务。每组都被配置为 scrape 指标、通过 remote-write 转发到配置的存储、并周期性执行告警规则。基准测试的配置如下：

```
# how frequently to scrape node_exporter targets
scrapeInterval: 15s
# how often to execute configured rules
queryInterval: 15s
# defines the number of node_exporter instances to scrape
targetsCount: 6000
# percent of node_exporter targets to update 
# in order to generate series churn rate
scrapeConfigUpdatePercent: 1
# specifies how frequently to update targets 
# for generating time series churn rate
scrapeConfigUpdateInterval: 10m
```

*完整的配置参数列表见[这里](https://gist.github.com/hagen1778/a0824cde3903d6506e1b18eff7fd8b40)。*

基准测试中每个 node_exporter 目标会产生大约 **900** 条 [time series](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#time-series)（取决于 node_exporter 所在硬件）。`targetsCount=6000` 与 `scrapeInterval=15s` 会为每个配置的 remote storage 生成约 **550 万条 active series**，摄入速率为 **360k samples/s**。对配置的[告警列表](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)以 `queryInterval=15s` 执行，会通过 [instant query](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#instant-query) 产生约 **1.5 次/秒**的读负载。`scrapeConfigUpdatePercent=1` 与 `scrapeConfigUpdateInterval=10m` 会每 10 分钟产生约 60k 条新 time series，即约 60k/10m 的 [churn rate](https://docs.victoriametrics.com/FAQ.html#what-is-high-churn-rate)。

## Mimir 部署

我以前从未使用过 Cortex 或 Mimir，因此我从[这些文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/)以及[分布式安装](https://github.com/grafana/mimir/tree/main/operations/helm/charts/mimir-distributed)的 Helm chart 开始探索这个项目。它的架构如下图所示：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir_arch.webp)Mimir 分布式架构

图中有 7 个不同的组件，让 Mimir 第一印象就是个复杂的系统。好在 helm chart 让事情简单了不少，并且给出了随负载而定的资源分配建议。[大负载的建议配置](https://github.com/grafana/mimir/blob/main/operations/helm/charts/mimir-distributed/large.yaml)要求约 140 个 CPU 与 800GB 内存来支撑 1000 万条 active series。对一次简单的基准测试来说，这个要求太高了，所以我从[小负载](https://github.com/grafana/mimir/blob/main/operations/helm/charts/mimir-distributed/small.yaml)的推荐配置开始——它面向 100 万条 active series，资源需求约为 30 个 CPU 与 200GB 内存。

经过几轮测试，我意识到推荐的容量规划相当保守。[小负载](https://github.com/grafana/mimir/blob/main/operations/helm/charts/mimir-distributed/small.yaml)的配置完全能承载两倍于它的负载。再手动调整一下各组件的资源后，它能承载的负载还要多得多：

| 组件 | 副本数 | CPU | 内存（GiB） |
| --- | --- | --- | --- |
| compactor | 1 | 1.2 | 2 |
| distributor | 5 | 2 | 6 |
| ingester | 5 | 4 | 25 |
| querier | 4 | 2 | 24 |
| query-frontend | 1 | 2 | 6 |
| store-gateway | 1 | 1 | 6 |
| 各类 cache |  | 1\* | 18 |
| **合计** |  | **43.2** | **283** |

*\*1 - helm chart 中约有 7 个 cache 副本以及 `overrides_exporter`，未设置明确的 limit。我假设它们总共消耗约 1 个 CPU。*

完整的 helm chart values override 列表见[这里](https://gist.github.com/hagen1778/856fb6e99d7b1dfe284158ca8952a9fd)。

测试过程中我不得不放宽以下限制：

```
distributor:
  extraArgs:
    distributor.ingestion-rate-limit: "10000000000000"

ingester:
  extraArgs:
    ingester.max-global-series-per-user: "0"
    ingester.max-global-series-per-metric: "0"

querier:
  extraArgs:
    querier.max-fetched-chunks-per-query: "8000000"

mimir:
  structuredConfig:
    limits:
      out_of_order_time_window: 1h
```

本次基准测试使用的版本是 [grafana/mimir:2.2.0](https://github.com/grafana/mimir/releases/tag/mimir-2.2.0)。

为监控所部署的环境，我使用[这里](https://github.com/grafana/mimir/tree/main/operations/mimir-mixin-compiled)列出的仪表盘与 recording rules。仪表盘列表非常丰富且详细，但我发现它不太方便，原因如下：

- 我没找到一个能给出全局概览的仪表盘——只需显示集群是否一切正常；
- 某些仪表盘面板需要部署 [recording rules](https://github.com/grafana/mimir/blob/main/operations/mimir-mixin-compiled/rules.yaml)，这是额外一步，可能被人漏掉；
- 某些面板依赖带 `cortex_` 前缀的指标，以及像 `job=~"(query-frontend.*|cortex|mimir)"` 这样的 selector。Cortex 与 Mimir 前缀指标这样混在一起，一开始可能令人困惑。

总的来说，我认为 [Helm chart](https://github.com/grafana/mimir/tree/main/operations/helm/charts/mimir-distributed) 非常有用且易于理解。Mimir 团队在这方面做得很出色，让新人更容易安装。

### VictoriaMetrics 部署

VictoriaMetrics 的[集群架构](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#architecture-overview)如下所示：

[](https://victoriametrics.com/blog/mimir-benchmark/vmcluster_arch.webp)VictoriaMetrics 集群架构

VictoriaMetrics 有 3 种不同类型的组件，同样可以通过 [helm chart](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-cluster) 部署。VictoriaMetrics 集群的组件与 Mimir 的组件不同，资源画像也不同。Mimir 的某些组件需要更多内存，而 VictoriaMetrics 的组件需要更多 CPU。因此在资源分配上，我会尽量不超出为 Mimir 分配的资源边界：

| 组件 | 副本数 | CPU | 内存（GiB） |
| --- | --- | --- | --- |
| vminsert | 4 | 2 | 4 |
| vmselect | 2 | 8 | 16 |
| vmstorage | 10 | 2 | 16 |
| **合计** |  | **44** | **208** |

*请注意，我们[建议](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#capacity-planning)用「大量小规格的 vmstorage 节点」组成的集群，而不是「少量大规格 vmstorage 节点」组成的集群。*

VictoriaMetrics 的资源分配超出 CPU 限制约 1 核，内存使用少约 80GiB。完整的 helm chart values override 列表见[这里](https://gist.github.com/hagen1778/bf143173b5512515950f41e3a9bd6005)。

VictoriaMetrics 配置了 `-replicationFactor=2`，这与 [Mimir 的默认副本因子](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/distributor/#sharding-and-replication)不同。这是 VictoriaMetrics 的推荐值，稍后我会更详细地说明。

本次基准测试使用的版本是 [VictoriaMetrics/VictoriaMetrics:1.80.0-cluster](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.80.0)。

VictoriaMetrics 自带用于自我监控的 [Grafana 仪表盘](https://grafana.com/grafana/dashboards/11176)与[预定义告警规则](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker#alerts)。

下图示意两个方案在相同硬件上的架构差异，注意写入路径与查询路径的组件完全不同：

```
        Mimir                                    VictoriaMetrics
  ┌──────────────────┐                      ┌──────────────────┐
  │  distributor  x5 │ ← writes             │  vminsert     x4 │ ← writes
  └────────┬─────────┘                      └────────┬─────────┘
           │ replicate                               │ hash by series
           ▼                                         ▼
  ┌──────────────────┐  每 2h flush        ┌──────────────────┐
  │  ingester     x5 │ ───────────┐        │  vmstorage   x10 │
  │  (内存 + WAL)     │            │        │  (本地磁盘)       │
  └────────┬─────────┘            │        └────────▲─────────┘
           │                      │                 │
           │                      ▼                 │
           │            ┌──────────────────┐        │
           │            │ object storage   │        │
           │            │ (GCS, 149GiB)    │        │
           │            └────────▲─────────┘        │
           │                     │ compactor        │
           ▼                     │                  │
  ┌──────────────────┐           │        ┌─────────┴────────┐
  │ querier       x4 │           │        │  vmselect     x2 │
  │ query-frontend x1│           │        │  (合并部分结果)   │
  │ store-gateway x1 │───────────┘        └──────────────────┘
  └──────────────────┘
```

## 基准测试

### 快速数据

- 基准测试运行了 24 小时；
- 发送给 VictoriaMetrics 与 Mimir 的样本总数约为 **310 亿**：`360K samples/s * 86400`；
- 基准测试期间产生的新 time series 总数约为 **1360 万**：`5.5M initial series + 6K series/min * 60min * 24`。

在所用的[基准测试工具](https://github.com/VictoriaMetrics/prometheus-benchmark)中，摄入负载由 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 生成。vmagent 暴露了许多有用的指标，好奇的读者可以在 [Grafana 仪表盘快照](https://snapshots.raintank.io/dashboard/snapshot/AjF4PJvLouPB807ypreMy1XBiy377P4n)上查看它们。从这些指标看，两个 remote storage 在摄入方面都表现良好：没有返回错误、没有丢弃数据、每条指标都按预期送达。

如前所述，VictoriaMetrics 与 Mimir 都提供了用于监控的工具与仪表盘。为了在比较统计数字时保持客观，我用 Mimir 仪表盘中相同的磁盘、内存、CPU 使用查询，另编了一个新的 Grafana 仪表盘。「Ingestion rate」「Active time series」「Latency」这类面板使用不同的指标，因为它们由各方案内部组件暴露。该仪表盘的快照见[这里](https://snapshots.raintank.io/dashboard/snapshot/1lXGSoVm6xVDtKVZ8LFQvBCG1uDYKChJ)。每个所用查询的细节可以在面板左上角找到。

### 结果

Mimir 与 VictoriaMetrics 都完全能够处理 `360k samples/s` 的摄入速率：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir-vm-ingestion-rate-active-series.webp)Mimir 与 VictoriaMetrics 的摄入速率和 active time series 数量

VictoriaMetrics 与 Mimir 之间的 active time series 数量略有不同，因为两者计算方式不同。由于存在非零 churn rate，Mimir 的 active time series 数量持续增长，并且每 2 小时在新 TSDB block 创建时重置回去。

[Ingester](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/ingester/) 是 Mimir 中负责接收与处理写入的组件，它把接收到的数据存储在内存中。这种做法大幅降低了写放大，并减少了对磁盘的访问频率。但每 2 小时（可配置）ingester 需要把所有缓冲数据刷到磁盘、创建一个新的 TSDB block 并上传到对象存储。这个操作会影响磁盘使用指标：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir-vm-disk.webp)Mimir 与 VictoriaMetrics 的磁盘统计

Mimir 的磁盘 IO 在大部分时间里保持相当低，几乎只有 VictoriaMetrics 的 1/2，但每 2 小时 Mimir 开始创建 TSDB block 时会额外消耗磁盘资源。

两个方案的磁盘占用分别是 VictoriaMetrics 的 `49GiB` 与 Mimir 的 `369GiB`。请注意，这个面板只统计本地文件系统大小。Mimir 还使用 Google Cloud Storage 做长期存储，这额外占用 `149GiB`：

```
gsutil du -sh gs://mimir-bench-tsdb/
149.7 GiB    gs://mimir-bench-tsdb
```

一个重要提示是，[ingester](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/ingester/) 默认会在本地文件系统上保存 TSDB block 最长 24 小时，参见 [-blocks-storage.tsdb.retention-period](https://grafana.com/docs/mimir/v2.3.x/operators-guide/configure/reference-configuration-parameters/#blocks_storage)。因此本地文件系统上占用的磁盘大小可以显著降低。但即便如此，在本次测试中仅长期存储就占用了 **VictoriaMetrics 本地存储的 3 倍空间**。

测试完成后又发现一个细节。[compactor](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/) 会按多个时间间隔对对象存储中的数据块执行 compaction 以合并它们，默认间隔为 `2h`、`12h` 与 `24h`。由于测试只运行了 `24h`，并非所有 compaction 任务都能发生。真正公平的压缩率比较需要让基准测试跑上好几天。

VictoriaMetrics 的 CPU 使用比 Mimir 低：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir-vm-cpu.webp)Mimir 与 VictoriaMetrics 的 CPU 使用

好奇的读者可以在[快照](https://snapshots.raintank.io/dashboard/snapshot/1lXGSoVm6xVDtKVZ8LFQvBCG1uDYKChJ?viewPanel=2)中看到每个 pod 的 CPU 使用详情。这些指标再次证明两个方案在架构与组件设计上差异很大。对 Mimir 来说，CPU 消耗大户是 [ingester](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/ingester/)——仅它们就平均消耗 13 个 CPU 核，峰值达 18 核，达到其 limit 的 80%。对 VictoriaMetrics 来说，大部分 CPU 由 [vmselect](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#architecture-overview) 消耗：平均 7 个 CPU，峰值达 12 个 CPU 核，达到其 limit 的 70%。在这次基准测试中，VictoriaMetrics 平均比 Mimir 少消耗 **1.7 倍 CPU**。

内存使用在 Mimir 与 VictoriaMetrics 之间同样不同：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir-vm-memory.webp)Mimir 与 VictoriaMetrics 的内存使用

在这次基准测试中，VictoriaMetrics 使用的内存约为 Mimir 的 **1/5**。更详细的组件级对比见[快照](https://snapshots.raintank.io/dashboard/snapshot/1lXGSoVm6xVDtKVZ8LFQvBCG1uDYKChJ)。最有价值的结论是：Mimir 的 ingester 运行得非常接近 limit，利用率达 80-90%。这意味着负载再增长就可能触发 OOM。

读查询延迟数据如下：

[](https://victoriametrics.com/blog/mimir-benchmark/mimir-vm-latency.webp)Mimir 与 VictoriaMetrics 的读查询延迟

如前所述，读负载只包含 [instant query](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#instant-query)，由外部 ruler 执行针对 node_exporter 指标的[告警规则](https://github.com/VictoriaMetrics/prometheus-benchmark/blob/main/chart/files/alerts.yaml)产生。规则列表既包含轻量查询，也包含要扫描数小时数据的重查询。这会影响延迟，使两个方案的第 50 百分位落在 100 到 500ms 之间。但第 99 百分位对 Mimir 最高达到 **47 秒**，对 VictoriaMetrics 最高达到 **20 秒**。

本次基准测试中我没有测试 [range query](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#range-query)。这会是未来一个很好的测试项。

### 副本机制

两个方案对副本的处理方式不同。

在 Mimir 中，每条 series 由 [distributor](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/distributor/) 复制到各个 ingester。如果 Mimir 集群丢失一个 ingester，该 ingester 持有的内存 series 至少还存在于另一个 ingester 中，因此只要有一个副本存活，读查询就能成功。写查询需要副本形成 quorum 才能成功，所以在副本因子为 3 的情况下只能丢失一个副本。

ingester 恢复时，会通过读取 WAL 恢复其内存状态。恢复后的 ingester 可能会缺失它离线期间的最新数据，因此 querier 需要查询所有 ingester 并合并数据来填补空缺。每 2 小时，每个 ingester 会把 TSDB 数据块上传到对象存储，由 [compactor](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/compactor/) 合并这些数据块、填补空缺并去重，从而在长期存储中每个 sample 只保留一份。

Mimir 的副本机制保护的是 ingester 内存中持有的最新数据，防范计划内重启或硬件问题导致的 ingester 崩溃。ingester 层面的副本并不能防范对象存储不可达，或对象存储上的数据损坏（人为失误或压缩 bug）。对象存储的数据安全性成为存储提供方的责任。

VictoriaMetrics 的副本机制保护的是部分 `vmstorage` 节点数据丢失时的数据安全。VictoriaMetrics 集群中的 `vminsert` 会把每个传入 sample 复制到 `-replicationFactor` 个不同的 `vmstorage` 节点。例如 `-replicationFactor=2` 时，从集群中随意移除一个 `vmstorage` 是安全的、不会丢数据——对任意时间范围的查询都仍能返回完整结果。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#replication-and-data-safety)。

当部分 `vmstorage` 节点临时不可用时，VictoriaMetrics 集群会继续接收传入 sample，并按给定的 `-replicationFactor` 在其余 `vmstorage` 节点间复制。这意味着部分 `vmstorage` 节点不可用时，VictoriaMetrics 不会丢失传入 sample。

VictoriaMetrics 集群会继续通过从其余 `vmstorage` 节点取数据来服务传入查询。若某些查询依赖存放在不可用 `vmstorage` 节点上的历史数据，这些查询可能返回不完整的结果，此时响应会被标记为 `incomplete`。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#cluster-availability)。

`vmstorage` 节点是[有意](https://valyala.medium.com/wal-usage-looks-broken-in-modern-time-series-databases-b62a627ab704)不使用 WAL 的，因此它们能极快地启动并进入工作状态。

VictoriaMetrics 的集群架构允许在不中断数据摄入路径、且对查询路径仅有最小中断的前提下，升级与重新配置集群组件——即使集群级副本被禁用也是如此。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#updating--reconfiguring-cluster-nodes)。

虽然两种情况下副本机制都与数据安全相关，但它并不担保数据安全。我们在 Google Cloud 上运行基准测试，本地文件系统使用 SSD 持久盘（SSD PD），Mimir 的对象存储使用 Cloud Storage。SSD PD 的持久性为 5 个 9，底层采用 3 副本。如果我们假设 Cloud Storage 的可用性足够高、无需再为它做副本，那么我们也可以对 SSD PD 做同样假设，从而在数据可用性上打成平手。即便 Cloud Storage 的可用性承诺高于 SSD PD——但若 SSD PD 失效，无论副本因子如何，Mimir 与 VictoriaMetrics 都会遇到写入与读取问题。

副本机制无法防御资源不足或负载突增导致的内存溢出（OOM）。在 VictoriaMetrics 与 Mimir 中，摄入的 time series 被均匀分片到各组件（分别是 vmstorage 与 ingester）。因此如果某个组件因过载开始 OOM，其他组件很可能也会如此。这种情况可能因级联故障导致数据丢失——组件一个接一个崩溃。只有增加资源或降低负载才能从这种局面中恢复。

对 VictoriaMetrics，我建议使用 **副本因子 2**，它能防范维护或磁盘故障期间丢失一个 vmstorage 节点。如果需要更高可用性，我们建议把副本责任下放给 SSD PD 这类持久化存储，或为集群分配额外资源。

Mimir 在副本之后还能对数据去重，这一点很酷。它不只降低了存储成本，理论上还应提升读性能。VictoriaMetrics 从不对副本数据去重，目的是保证在某些 `vmstorage` 节点数据丢失时，数据仍可被查询。

### 小结

两个方案在处理负载方面都表现良好。没有发生故障或中断，系统在 24 小时持续写入与读取压力下保持稳定。不过两个方案不同的架构确实带来了影响。我可以肯定地说，Mimir 比 VictoriaMetrics 更「吃内存」——相同负载下它需要 **5 倍内存**。在进一步扩大工作负载时，内存就是 Mimir 的瓶颈。即使我把 ingester 的副本因子从 3 降到 2，它需要的内存仍会远多于 VictoriaMetrics。

虽然两个集群都没有触到 CPU limit，但 VictoriaMetrics 平均比 Mimir 少消耗 **约 1.7 倍 CPU**。

Mimir 的第 50 百分位延迟更好，但第 99 百分位比 VictoriaMetrics 高一倍。Mimir 延迟峰值如此之高，原因尚不清楚。不过阅读文档以及 Grafana Labs 团队所做的其他测试让我认为，在大时间范围上读取指标时，Mimir 需要扫描已经去重过的数据，因此它有可能优于 VictoriaMetrics。

VictoriaMetrics 的磁盘占用更低。如果忽略 ingester 的本地文件系统，只把 Mimir 的长期存储与 VictoriaMetrics 的磁盘使用相比——后者仍只用了 1/3 的磁盘空间。虽然对象存储比 SSD PD 便宜得多，但它也意味着额外的数据访问成本。我很想从 Mimir 与 VictoriaMetrics 用户的评论里读到指标存储成本的实际数字。

Mimir 有很好的扩展潜力，每个组件都能轻松扩缩。它还[开箱即用](https://grafana.com/docs/mimir/latest/configure/configure-zone-aware-replication/)地支持区域感知的副本、对 ingester 与 querier 的可配置 limit、高效的数据存储，以及 query sharding 等大量其他特性。文档仍需打磨，但总体来说我喜欢这个产品！

在这次基准测试中，VictoriaMetrics 在相同硬件上表现出更高的资源效率与更好的性能。在运维层面，VictoriaMetrics 的扩展稍复杂一点，因为数据存放在有状态的 vmstorage 节点上，这使得缩容 vmstorage 节点数量变得不那么简单。我建议在规划集群架构时始终预留足够数量的 vmstorage 节点。扩展的更多细节见我们的[文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#cluster-resizing-and-scalability)。

用数字来总结，基准测试结果如下：

- 相同工作负载下，VictoriaMetrics 少用 1.7 倍 CPU；
- 相同 active series 数量下，VictoriaMetrics 少用 5 倍内存；
- 对基准测试期间采集的 24 小时数据，VictoriaMetrics 少用 3 倍存储空间。

下图并排对比两个方案在相同负载下的资源画像：

```
                     Mimir                     VictoriaMetrics
              ┌─────────────────────┐    ┌─────────────────────┐
   CPU 使用   │ ████████████████    │    │ █████████           │   VM 少 1.7x
              │   ~22 cores         │    │   ~13 cores         │
              └─────────────────────┘    └─────────────────────┘
              ┌─────────────────────┐    ┌─────────────────────┐
   内存       │ ████████████████████│    │ ████                │   VM 少 5x
              │   ~283 GiB 分配     │    │   ~208 GiB 分配     │
              │   ingester 80-90%   │    │   vmstorage ~30%    │
              └─────────────────────┘    └─────────────────────┘
              ┌─────────────────────┐    ┌─────────────────────┐
   磁盘       │ ████████████████████│    │ ██████              │   VM 少 3x
              │ 369GiB + 149GiB GCS │    │   49GiB (本地)      │   （仅比长期存储）
              └─────────────────────┘    └─────────────────────┘
              ┌─────────────────────┐    ┌─────────────────────┐
   P99 延迟   │ ████████████████████│    │ ████████            │
              │   最高 47s          │    │   最高 20s          │
              └─────────────────────┘    └─────────────────────┘
```

## 附加环节：探索极限

在基准测试的附加环节中，我只测试 VictoriaMetrics，因为对 Mimir 增加负载开始导致 ingester OOM。与上一轮基准测试相比只改了两个参数：

```
# defines the number of node_exporter instances to scrape
targetsCount: 8000
# defines how many pods of writers to deploy.
# each replica will scrape targetsCount targets and will have
# its own extra label `replica` attached to written time series.
writeReplicas: 4
```

这个改动把唯一目标数从 `6000` 增加到 `8000`，并启动 4 个 vmagent 副本（各带唯一 label），总共把负载提升 `8000 * 4 / 6000 =~ 5` 倍。

完整的 helm chart values override 列表见[这里](https://gist.github.com/hagen1778/dec1d6c73fb9cd1ae8f715ec5356a88e)。

### 快速数据

- 基准测试运行了 3 小时；
- 发送给 VictoriaMetrics 的样本总数约为 **195 亿**：`1.8 million samples/s * 3 * 3600`；
- 基准测试期间产生的新 time series 总数约为 **3180 万**：`27.5 million initial series + 24K series/min * 60min * 3`。

### 结果

基准测试结果记录在上一轮所用仪表盘的[快照](https://snapshots.raintank.io/dashboard/snapshot/hoDTqThPYDoLQ6YfHeGsRVtTB80pMLG5)中：

[](https://victoriametrics.com/blog/mimir-benchmark/vm-ingestion-rate-active-series.webp)VictoriaMetrics 的摄入速率与 active time series

*我还抓取了 [VictoriaMetrics 集群仪表盘](https://snapshots.raintank.io/dashboard/snapshot/J61xIFLm5oV2Q5MDaQ2kADq3JeG18RUQ)的快照，包含各组件更详细的指标。*

VictoriaMetrics 在基准测试期间保持稳定，成功接收约 180 万 samples/s、2900 万条 active time series（计入副本则是 5800 万）。与上一轮测试相比，CPU 利用率显著上升：

[](https://victoriametrics.com/blog/mimir-benchmark/vm-cpu.webp)VictoriaMetrics 的 CPU 使用

平均使用量现在达到可用 32 核中的约 26 核。如果查看[每个 pod 的 CPU 利用率](https://snapshots.raintank.io/dashboard/snapshot/hoDTqThPYDoLQ6YfHeGsRVtTB80pMLG5?orgId=2&viewPanel=38)，会看到 vmstorage 平均运行在 80%、峰值高达 99%。这意味着进一步扩展需要给 vmstorage 节点更多 CPU。

相反，VictoriaMetrics 只用了允许内存的 1/4：

[](https://victoriametrics.com/blog/mimir-benchmark/vm-memory.webp)VictoriaMetrics 的内存使用

存储节点上的内存平均利用率约为 30%。这意味着在摄入速率不变的情况下，active time series 数量还能翻倍。

随着负载增加，查询延迟显著恶化：

[](https://victoriametrics.com/blog/mimir-benchmark/vm-latency.webp)VictoriaMetrics 的读查询延迟

仔细排查后发现是 vmselect 之间负载均衡不佳。VictoriaMetrics 集群的 helm chart 使用标准 Kubernetes service 做负载均衡，这没提供多少灵活性。基于这次基准测试的结果，我们计划通过 nginx [采用更好的均衡策略](https://github.com/VictoriaMetrics/helm-charts/issues/376)，做法与 Mimir 的 helm chart 类似。

## 总结

在这次基准测试中我跑了两轮测试。

第一轮中 Mimir 与 VictoriaMetrics 在相同硬件、相同负载下运行。基准测试结果如下：

- 相同工作负载下，VictoriaMetrics 少用 1.7 倍 CPU；
- 相同 active series 数量下，VictoriaMetrics 少用 5 倍内存；
- 对基准测试期间采集的 24 小时数据，VictoriaMetrics 少用 3 倍存储空间。

第二轮中，在相同硬件上把负载提高了 5 倍。Mimir 没有足够的资源处理这个负载，所以只有 VictoriaMetrics 的数据。

基准测试文章总是很有意思，它们写出来的目的是展示不同方案的长处与短处、给出令人印象深刻的数字与结论。但我必须提醒，没有基准测试是 100% 客观的，它们与现实的关联可能很弱。我鼓励读者始终针对自己的具体需求、硬件与数据跑自己的基准测试。只有那时你才能确定被测方案是否满足你的需求与预期。

特别感谢 [Nikolay Khramchikhin](https://github.com/f41gh7) 对本文的帮助，以及 Mimir 工程团队的咨询！

更新：基于本文的幻灯片见[这里](https://www.slideshare.net/RomanKhavronenko/grafana-mimir-and-victoriametrics-performance-testspptx)。
