# vmagent：15 分钟讲清核心功能

> 原文标题：vmagent: Key Features Explained in Under 15 Minutes
> 原文链接：https://victoriametrics.com/blog/vmagent-key-features-explained/
> 发布日期：2025-06-06

---


## 核心要点

- 只存每分钟一个值，而不是 240 个
- 例如，如果你每秒收到 100 个 CPU 使用率 sample，5 分钟就有 30,000 个 sample
- 流式聚合可以计算每个 5 分钟窗口内的平均使用率，只存这个平均值，而不是全部 30,000 个 sample
- 这个配置计算每个 1 分钟窗口内所有进入 sample 的平均值
- 这意味着你的图表会在第 60 秒处显示一个数据点，承载整分钟的平均值

## 导读

本文是[基础系列（Basic Series）](https://victoriametrics.com/blog/victoriametrics-getting-started/)的一部分，作为快速上手 VictoriaMetrics 的起点。（全文分 9 个小节展开。）

---

`vmagent` 是一个轻量的指标采集 agent，充当应用与监控存储系统（如 VictoriaMetrics）之间的桥梁。

它主要有两种工作方式：

- 主动抓取（scrape）应用暴露的 endpoint 来采集指标（和 Prometheus 一样）。
- 被动接收应用用主流协议推送给它的指标，例如 InfluxDB、Graphite、OpenTSDB、DataDog 等。

`vmagent` 采集到这些指标后，可以对它们做处理——过滤不需要的数据、修改 label、合并多个指标——然后用 remote write 协议把处理后的数据转发到一个或多个远端存储系统。

## 最小配置

让 `vmagent` 跑起来只需要一个设置：告诉它把采集到的指标发到哪里。

这个目的地叫 **remote write endpoint**。remote write 协议是一个标准，能与许多不同的监控系统配合，不只是 VictoriaMetrics。

当你有一个单机版 VictoriaMetrics 服务时，只需用下面的命令把 `vmagent` 指向你的 VictoriaMetrics 实例：

```
$ ./vmagent \
  -remoteWrite.url=https://single-node-victoriametrics:8428/api/v1/write
```

（原文配图：vmagent 向存储后端发送数据。）

如果你用的是 VictoriaMetrics 集群模式，配置略有不同。

集群模式下，数据要发给 `vminsert` 而不是直接发给数据库。你还需要指定 `accountID`，它就是一个数字，用来标识数据属于哪个租户。可以把它理解成组织不同来源或不同客户数据的方式。

刚开始用时，`accountID` 填 `0` 完全没问题：

```
$ ./vmagent \
  -remoteWrite.url=http://vminsert:8480/insert/<accountID>/prometheus/api/v1/write

$ ./vmagent \
  -remoteWrite.url=http://vminsert:8480/insert/0/prometheus/api/v1/write
```

另外，`vmagent` 可以同时把同一批指标发往多个目的地。只要在命令里增加更多 `-remoteWrite.url` 标志即可。

这会在不同的存储系统里创建所有指标的副本：

```
$ ./vmagent \
  -remoteWrite.url=http://vminsert-cluster1:8480/insert/0/prometheus/api/v1/write \
  -remoteWrite.url=http://vminsert-cluster2:8480/insert/0/prometheus/api/v1/write \
  -remoteWrite.url=http://vminsert-cluster3:8480/insert/0/prometheus/api/v1/write
```

（原文配图：指标被复制到所有远端存储目标。）

这种冗余意味着：如果某个存储系统挂了，其他系统继续工作，你不会丢失近期数据。`vmagent` 足够聪明，会自动处理故障，并持续尝试向任何暂时不可用的系统发送数据。

`vmagent` 支持两种指标采集方式：

- **Pull 模型**：`vmagent` 连接指定 target（如 `node_exporter` 或其他兼容 Prometheus 的 exporter），按固定间隔从这些 target 抓取指标。
- **Push 模型**：应用或服务自行采集指标，并按数据格式通过[特定 endpoint](https://docs.victoriametrics.com/victoriametrics/vmagent/#how-to-push-data-to-vmagent)推送给 `vmagent`。

（原文配图：vmagent 同时通过 push 与 pull 接收指标。）

默认情况下，`vmagent` 不抓取任何指标。你必须通过 `-promscrape.config` 标志提供配置文件，来定义应该抓取哪些 target。

Helm chart

使用官方 VictoriaMetrics Helm chart（或某些基于 Docker 的部署）时，`vmagent` 通常带有一份 VictoriaMetrics 团队提供的默认抓取配置。

例如，若 `vmagent` 通过 Helm 部署，它会发现 pod 并检查 `prometheus.io/scrape:true` 之类的 annotation。要抓取的端口则由 `prometheus.io/port` annotation 决定：

```
annotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "9100"
```

## 分片（Sharding）

`vmagent` 可以把你的 time series 分散到多个存储目的地，而不是把所有东西发给每个目的地。这个特性叫分片（sharding），通过 `-remoteWrite.shardByURL` 标志启用。

当你配置多个 `-remoteWrite.url` 目的地但不开分片时，`vmagent` 会把所有指标的完整副本发给每个目的地。这叫复制（replication）。开启分片后，`vmagent` 会把你的 time series 划分给各个目的地，每个目的地只拿到一部分数据。

（原文配图：time series 被拆分到多个存储目标。）

需要理解的重点是：`vmagent` 始终把**同一条 time series 的所有数据点**发往同一个目的地。

这意味着如果你有个指标 `cpu_usage{instance="server1"}`，这条特定指标的所有数据点永远会去同一个存储目的地。

你可以把分片与复制结合，同时使用 `-remoteWrite.shardByURL` 与 `-remoteWrite.shardByURLReplicas=N` 两个标志。这样做时，每条 time series 被分散到各存储目的地，同时还会被复制到 N 个不同的存储系统：

（原文配图：指标既被分片又被复制。）

这让你既获得分片的性能优势，又获得多副本的安全性。

想更精细地控制分片方式，你可以告诉 `vmagent` 决定数据流向时该用哪些 label。

`-remoteWrite.shardByURL.labels` 标志让你精确指定哪些 label 参与分片判断。例如设置 `-remoteWrite.shardByURL.labels=instance,__name__`，那么具有相同 instance 与指标名的指标会去同一个目的地。

`-remoteWrite.shardByURL.ignoreLabels` 标志则相反——它告诉 `vmagent` 在做分片决策时忽略某些 label。

## Relabeling

relabeling 让你在指标流经 `vmagent` 的过程中修改或删除 label。具体来说，你可以控制 `vmagent` 抓取哪些 target、保留或丢弃哪些 label，以及如何重命名这些 label。

`vmagent` 处理指标时会经历三个可以发生 relabeling 的阶段：

1. **服务发现 relabeling**：最先发生，在 `vmagent` 抓取任何指标之前。此时 `vmagent` 已通过 Kubernetes、Consul 或静态配置等服务发现方式找到了候选 target。这个阶段的规则决定 `vmagent` 实际应该抓取哪些 target，以及这些 target 应带有哪些 label。
2. **抓取 relabeling**：`vmagent` 从 target 采集到指标之后，这个阶段让你应用更多 relabeling 规则。这些规则作用于刚抓取到的实际指标，而不是 target 本身。
3. **remote write relabeling**：最后阶段，发生在 `vmagent` 把数据发往远端存储之前。你可以为每个已配置的远端目的地设置不同的 relabeling 规则。

（原文配图：从数据源到存储的完整 relabeling 路径。）

前两个阶段使用启动 `vmagent` 时由 `-promscrape.config` 标志指定的配置文件：

```
$ vmagent -promscrape.config=prometheus.yml
```

下面是一个简单示例，为某个抓取 job 中的所有 target 添加一个 label：

```
scrape_configs:
  - job_name: "prometheus-server"
    static_configs:
      - targets: ["localhost:9090"]
    relabel_configs:
      - target_label: "environment"
        replacement: "dev"
```

*可以在我们的 [playground](https://play.victoriametrics.com/select/0/prometheus/graph/#/relabeling?config=-+target_label%3A+%22environment%22%0A++replacement%3A+%22dev%22&labels=%7Bcontainer%3D%22redis%22%2C+namespace%3D%22cache%22%2C+pod%3D%22redis-cache-9df49c5b9-hxz6m%22%7D) 里试试上面的配置。*

这个配置告诉 `vmagent`：

- 从 `localhost:9090` 的 Prometheus 服务器抓取指标
- 给所有被发现的 target 添加名为 `environment`、值为 `dev` 的 label
- 从 `localhost:9090/metrics` 采集到的每条指标都会带上 `environment="dev"` label

第三个阶段你有两个选择。全局 remote write relabeling 作用于发往任何远端存储目的地之前的所有指标，通过 `-remoteWrite.relabelConfig` 标志配置：

```
vmagent -remoteWrite.relabelConfig=/path/to/global-relabel.yml
```

按目的地 remote write relabeling 只作用于发往某个特定远端存储目的地之前的指标。它使用 `-remoteWrite.urlRelabelConfig` 标志，你可以为每个目的地设置不同规则：

```
vmagent \
  -remoteWrite.url=http://prod-vm:8428/api/v1/write \
  -remoteWrite.urlRelabelConfig=/path/to/prod-relabel.yml \
  -remoteWrite.url=http://dev-vm:8428/api/v1/write \
  -remoteWrite.urlRelabelConfig=/path/to/dev-relabel.yml
```

更多细节请看我们的 [Relabeling Cookbook](https://docs.victoriametrics.com/victoriametrics/relabeling/)，其中包含一个带大量实用示例的 playground。

## 流式聚合（Stream Aggregation）

流式聚合实时处理进入的指标，并在**存储之前**计算汇总统计量。

当指标 sample 到达时，流式聚合会把它们按固定时间窗口合并成汇总结果。例如，如果你每秒收到 100 个 CPU 使用率 sample，5 分钟就有 30,000 个 sample。

流式聚合可以计算每个 5 分钟窗口内的平均使用率，只存这个平均值，而不是全部 30,000 个 sample。

下面是一个简单配置示例：

```
- interval: 1m
  outputs: [avg]
  match: 'your_metric_name'
```

这个配置计算每个 1 分钟窗口内所有进入 sample 的平均值。在每分钟结束时，流式聚合生成一个带平均值的单一数据点。因为 flush 时机与 interval 对齐，输出正好落在整分钟边界上。

（原文配图：多个 sample 被压缩成一个平均值。）

这意味着你的图表会在第 60 秒处显示一个数据点，承载整分钟的平均值。

为什么要用流式聚合？

流式聚合带来几个重要好处：

- 只存计算结果而不是所有原始 sample，节省**存储空间**。
- 因为数据点更少，**查询**跑得更快。平均值在写入时已算好，查询时无需再算。
- 用 `vmagent` 时减少发往远端存储的数据量，降低**网络开销**。

再看一个例子：你用 Node Exporter 采集服务器 CPU 指标，抓取间隔 15 秒。在一台 16 核机器上，你会收到这样的数据：

```
node_cpu_seconds_total{cpu="0", mode="user"} 1234.5
node_cpu_seconds_total{cpu="1", mode="user"} 1567.8
node_cpu_seconds_total{cpu="2", mode="user"} 1456.2
...
node_cpu_seconds_total{cpu="15", mode="user"} 1678.9
```

每 15 秒就有 16 个数据点。一分钟就是 64 个 sample（16 × 4），一小时累计 3,840 个 sample——而这还只是 `user` 这一种 CPU mode。

如果不需要按核的粒度，流式聚合可以跨所有核合并数值，大幅降低数据量：

```
- match: 'node_cpu_seconds_total{mode="user"}'
  interval: 1m
  without: [cpu]
  outputs: [total]
```

这个配置做的事：

- 匹配所有 `mode="user"` 的 `node_cpu_seconds_total` 指标。
- 移除 `cpu` label，把所有 CPU 核作为一组。
- 每分钟计算一次跨所有核的总值。
- 只存每分钟一个值，而不是 240 个。

然后用配置文件运行 `vmagent`：

```
$ ./vmagent \
  -remoteWrite.url=http://victoriametrics:8428/api/v1/write \
  -streamAggr.config=stream-aggr.yaml
```

这会产生这样的聚合输出：

```
node_cpu_seconds_total:1m_without_cpu_total{mode="user"} 1456
```

这样你依然能高效跟踪 CPU 总使用率，同时获得更好的存储节省与更快的查询，而无需存储或分析按核的细节。

流式聚合会给指标发送到远端存储带来一点延迟。这是因为 `vmagent` 在内存中持有进入的 sample、执行 sum 或 average 等聚合计算，并在时间窗口结束后才发送结果。如有需要，你仍可选择同时转发原始 sample。更多信息见[流式聚合](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)。

## 去重（Deduplication）

`vmagent` 可以在设定的时间窗口内，只保留每条 time series 最新的 sample，从而移除重复数据。例如设置 `-streamAggr.dedupInterval=60s`，`vmagent` 会为每条 time series 每 60 秒只保留一个 sample。

这个去重发生在数据发往远端存储之前。它不同于 VictoriaMetrics 存储层的去重——后者发生在数据已经写入之后。在 agent 层去重能减少网络流量、降低存储系统压力。

当 `vmagent` 在去重窗口内发现重复 sample 时，它保留最后到达的那个：

（原文配图：最后写入胜出，最高值优先。）

如果多个 sample 的时间戳完全相同，`vmagent` 会保留值最高的那个。但如果其中之一是 stale marker（Prometheus 使用的特殊 NaN 值），`vmagent` 永远优先保留 stale marker，而不是其他任何值。

到这里内容可能有点多，因为我们讲了不少功能。为帮助理解，下面是 `vmagent` 处理数据的典型顺序：

1. **全局 relabeling**（`-remoteWrite.relabelConfig`）——最先作用于所有进入的数据。
2. **全局去重**（`-streamAggr.dedupInterval`）——在 relabeling 之后。
3. **全局流式聚合**（`-streamAggr.config`）——在去重之后。
4. **数据复制**——处理后的数据被发往每个配置的 `-remoteWrite.url`。
5. **按目的地 relabeling**（`-remoteWrite.urlRelabelConfig`）——对每个目的地分别应用。
6. **按目的地去重**（`-remoteWrite.streamAggr.dedupInterval`）——按目的地应用。
7. **按目的地聚合**（`-remoteWrite.streamAggr.config`）——按目的地应用。

这个处理顺序确保全局设置先应用，然后按目的地配置才生效。例如，你可以先做全局去重降低整体网络流量，再针对需要不同去重间隔的特定存储系统做额外的按目的地去重。

## Remote Write 的持久化磁盘队列

`vmagent` 采集到指标后，需要把它们发往 VictoriaMetrics 之类的远端存储系统。但有时这些存储系统会暂时不可用。

当远端存储不可用时，`vmagent` 面临一个选择：

- 不做磁盘持久化，它会直接丢弃进入的数据，从而造成监控数据缺口。这些缺口意味着你丢失了故障期间发生的重要信息。
- 启用磁盘持久化，`vmagent` 会把数据保存在本地磁盘上，直到远端存储恢复可用。

这个本地存储充当安全缓冲。`vmagent` 继续采集指标并存入本地目录，同时等待连接恢复。一旦远端存储重新上线，`vmagent` 会自动开始发送所有缓冲数据：

（原文配图：持久化队列抵御连接故障。）

默认情况下，`vmagent` 创建名为 `vmagent-remotewrite-data` 的目录来存放缓冲数据。如果你用 Helm chart 部署，默认路径可能是 `/tmpData` 之类。

你可以在启动 `vmagent` 时用 `-remoteWrite.tmpDataPath` 标志改变数据存放位置：

```
$ ./vmagent \ 
  -remoteWrite.url=http://victoria-metrics:8428/api/v1/write \
  -remoteWrite.tmpDataPath=/custom/path/buffer
```

`vmagent` 会高效地组织缓冲数据。每个 remote write 目的地在内层目录里都有自己独立的文件夹。文件夹名遵循特定模式，组合了两部分信息：

1. `-remoteWrite.url` 标志的序号，从 1 开始。
2. 由 URL 本身算出的 hash 值（忽略所有 query 参数与 fragment）。

```
/path/to/buffer/
└── persistent-queue/
    ├── 1_B9EB7BE220B91E9D/    # First remote write URL
    ├── 2_A8C7D6E5F4B3A291/    # Second remote write URL
    └── 3_F2E1D9C8B7A65430/    # Third remote write URL
```

你可以控制 `vmagent` 用于缓冲数据的磁盘量。`-remoteWrite.maxDiskUsagePerURL` 标志为每个 remote write 目的地分别设置上限。

这防止任何单一目的地耗尽你的全部磁盘空间：

```
$ ./vmagent \
  -remoteWrite.url=http://storage1:8428/api/v1/write \
  -remoteWrite.url=http://storage2:8428/api/v1/write \
  -remoteWrite.maxDiskUsagePerURL=10GB
```

达到磁盘空间上限时，`vmagent` 会自动通过优先删除最旧数据来管理缓冲。这为新进入的数据腾出空间，同时保留最新信息。系统以约 500MB 为一块存储数据，所以把上限设为 500MB 的倍数效果最好。

## 扩展 `vmagent`

当你需要监控体系具备高可用性时，可以运行多个协同工作的 `vmagent` 实例。高可用意味着即使某个 `vmagent` 实例故障或因维护下线，监控仍然继续工作。

要搭建多 `vmagent` 实例，你需要把它们配置得完全一致，也就是说：

- 每个 `vmagent` 实例必须抓取相同的 target
- 把数据发往相同的远端存储系统

换言之，它们必须有相同的抓取配置文件、相同的 remote write 目的地、相同的 external label 配置。

配置必须一致的理由是：两个实例会从相同 target 采集相同指标。这会产生重复数据，但这是有意为之。如果一个实例故障，另一个继续采集并发送，你不会丢失监控信息。

不过，既然现在有重复数据被发往存储系统，你就需要在远端存储侧（而不是 `vmagent` 侧）启用去重。

你还应该为每个实例使用不同值的 `-promscrape.cluster.name` 标志。例如第一个实例用 `-promscrape.cluster.name=vmagent-1`，第二个实例用 `-promscrape.cluster.name=vmagent-2`。

这个 cluster name 设置有个重要作用：它在各 `vmagent` 实例抓取相同 target 的时刻之间制造微小的时间差：

（原文配图：只有一个 vmagent 的数据被保留。）

例如你有 `vmagent-1` 与 `vmagent-2`，去重窗口为 15 秒，只要 `vmagent-1` 健康且在发送数据，VictoriaMetrics 通常会优先保留 `vmagent-1` 的 sample，丢弃 `vmagent-2` 的重复数据。

这种行为让你的数据摄入可预测、可靠。你知道哪个实例的数据会被保留，而系统会在主实例故障时自动切换到备份实例。

Tip

`-dedup.minScrapeInterval` 的建议值应与 Prometheus 配置中的抓取间隔一致。如果你每 15 秒抓取一次指标，就在 VictoriaMetrics 实例上设置 `-dedup.minScrapeInterval=15s`。

## 监控

VictoriaMetrics 提供开箱即用的 Grafana dashboard，帮你观察 `vmagent` 的运行情况。地址：[Grafana Dashboard - VictoriaMetrics-agent](https://grafana.com/grafana/dashboards/12683-victoriametrics-vmagent/)。

这个 dashboard 展示 `vmagent` 健康与性能的关键信息。它跟踪 `vmagent` 从各 target 采集指标的效果、CPU 与内存占用，以及是否发生错误。dashboard 把信息分成不同区块，涵盖抓取活动、系统资源、错误率以及数据流：

（原文配图：监控抓取、CPU、内存与错误。）

出问题时，dashboard 让问题一目了然。数值超过安全上限时图表会变红，错误计数会显示问题发生。例如若 `vmagent` 无法连通某个 target，抓取失败图表会显示活动增加；若内存或 CPU 紧张，资源图表会显示高使用率百分比。

dashboard 还为每张图附有帮助性说明，解释数字含义以及出现问题时该采取什么动作。许多图表还直接链接到排障文档，提供常见问题的分步解决方案。

除了 dashboard，通过 [VictoriaMetrics K8s Stack](https://docs.victoriametrics.com/helm/victoriametrics-k8s-stack/) 部署时你还会得到一组告警规则。这些默认规则覆盖 VictoriaMetrics 组件健康、Kubernetes 基础设施以及常见运维场景。

例如，下面是一条针对 `vmagent` 的告警（完整清单见[这里](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/deployment/docker/rules/alerts-vmagent.yml)）：

```
groups:
  - name: vmagent
    interval: 30s
    concurrency: 2
    rules:
      - alert: PersistentQueueIsDroppingData
        expr: sum(increase(vm_persistentqueue_bytes_dropped_total[5m])) without (path) > 0
        for: 10m
        labels:
          severity: critical
        annotations:
          dashboard: "http://localhost:3000/d/G7Z9GzMGz?viewPanel=49&var-instance={{ $labels.instance }}"
          summary: "Instance {{ $labels.instance }} is dropping data from persistent queue"
          description: "Vmagent dropped {{ $value | humanize1024 }} from persistent queue
              on instance {{ $labels.instance }} for the last 10m."
```

如果你希望对 VictoriaMetrics 各组件的性能有更好的可见性，可以手动把这些告警加进你的告警系统（例如 vmalert）。

下图示意 vmagent 的完整数据流与处理顺序：

```
   pull（scrape）        push（InfluxDB/Graphite/...）
        │                        │
        └───────────┬────────────┘
                    ▼
        ┌───────────────────────┐
        │ service discovery +   │
        │ target relabeling     │
        └───────────┬───────────┘
                    ▼
        ┌───────────────────────┐
        │ 1. 全局 relabeling     │
        │ 2. 全局去重            │
        │ 3. 全局流式聚合        │
        └───────────┬───────────┘
                    ▼
        ┌───────────────────────┐        ┌──────────────────┐
        │ 4. 按 URL 分流/复制    │───────▶│ 持久化队列（磁盘）│
        │    shardByURL[N]      │        │ tmpDataPath      │
        └───────────┬───────────┘        └──────────────────┘
                    ▼
        ┌───────────────────────┐
        │ 5. 按目的地 relabeling │
        │ 6. 按目的地去重        │
        │ 7. 按目的地聚合        │
        └───────────┬───────────┘
                    ▼
        remote write → vminsert(集群) / vmsingle :8428/api/v1/write
```

关键点：relabeling / dedup / aggregation 都分「全局」与「按目的地」两层，全局先执行、按目的地后执行；开启了 `-remoteWrite.shardByURL` 后，同一条 time series 的全部 sample 恒定落在同一个目的地。

> 💡 **译注**：需要区分两层去重。agent 侧去重（`-streamAggr.dedupInterval`）是在发送前就地合并重复 sample，省网络与存储写入；存储侧去重（`-dedup.minScrapeInterval`）则发生在 VictoriaMetrics 内部，用于合并「同一时间戳、来自不同副本」的 sample，是高可用双实例抓取时的必需项。前者降低开销，后者保证数据一致性，两者的作用阶段与目的都不同。

## 我们是谁

需要监控服务、了解各项表现并排查问题？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一个快速、**开源**、高性价比的方式，帮你掌握基础设施性能。

如果你发现内容过时或有疑问，欢迎在 [X (@func25)](https://twitter.com/func25) 上给我发私信。

- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [metrics](https://victoriametrics.com/blog/tags/metrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)

---

## 总结

**关键结论**

- 只存每分钟一个值，而不是 240 个
- 例如，如果你每秒收到 100 个 CPU 使用率 sample，5 分钟就有 30,000 个 sample
- 流式聚合可以计算每个 5 分钟窗口内的平均使用率，只存这个平均值，而不是全部 30,000 个 sample

**行文脉络**

- 最小配置
- 分片（Sharding）
- Relabeling
- 流式聚合（Stream Aggregation）
- 去重（Deduplication）
- Remote Write 的持久化磁盘队列
- 扩展 `vmagent`
- 监控

*（本段由正文结构与核心要点自动整理。）*
