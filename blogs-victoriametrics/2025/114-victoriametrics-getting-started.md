# VictoriaMetrics 各组件：入门指南

> 原文标题：VictoriaMetrics Components: Getting Started
> 原文链接：https://victoriametrics.com/blog/victoriametrics-getting-started/
> 发布日期：2025-05-09

---


## 核心要点

- 1. vmagent：15 分钟内讲清关键特性
- 2. 响应来自 vmselect 节点的查询请求
- 避免了内部组件之间的网络开销，相同负载下可降低 CPU 与内存使用
- 它依赖 -storageDataPath 标志所定义存储的持久性，而集群版支持跨多节点复制以获得更好的可用性
- 它不支持多租户——这是集群版中用于隔离用户或组织的一项功能

## 导读

本文介绍 VictoriaMetrics 的关键组件，并启动一个讲解如何高效使用这些组件的系列文章。这是一个持续更新的系列：（全文分 9 个小节展开。）

---

1. [vmagent：15 分钟内讲清关键特性](https://victoriametrics.com/blog/vmagent-key-features-explained/)

VictoriaMetrics 是顶级的监控方案，以速度快、资源占用低著称。它包含监控、告警、数据可视化、查询、增量备份等各类组件。

想更深入了解 VictoriaMetrics 各组件如何工作，请看已完结的内部实现系列：

1. [VictoriaMetrics Agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据摄取](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：保留、合并、去重……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当指标遇见 **vminsert**：一个数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [vmstorage 的 IndexDB 如何工作？](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

## VictoriaMetrics 集群

VictoriaMetrics 集群由三个主要组件构成：`vminsert`、`vmselect` 与 `vmstorage`。

VictoriaMetrics 集群组件详解

每个组件都作为独立服务运行。系统遵循 shared-nothing 架构：组件通过网络通信，但不共享内存或磁盘。例如 `vmstorage-1` 与 `vmstorage-2` 独立运行，彼此一无所知。

每个服务都可以水平扩展。你可以增加 `vmstorage` 节点存储更多数据，或增加 `vmselect` 节点处理更多查询。

### vminsert：数据摄取

`vminsert` 是 `vmstorage` 的数据摄取前端。它接受来自众多来源、多种格式的指标，包括 Prometheus remote write、InfluxDB line protocol、OpenTSDB、Graphite、Datadog、New Relic 以及 OpenTelemetry。

vminsert 接收、处理并分发数据

它按具体协议解析入向数据，并应用 relabeling 规则在存储前转换或过滤指标。指标被缓冲并分批发送到不同的 `vmstorage` 节点。

`vminsert` 的主要职责是高效分发数据。它对指标名与标签做一致性哈希，把数据分片到 `vmstorage` 节点。除分片外，它还支持数据复制以提升持久性与可用性。

如果某个 `vmstorage` 节点不可用，`vminsert` 会把数据改路由到健康节点。这样即使集群的一部分宕掉，摄取也不会中断。这类情况下它宁可选择可用性，而不是严格一致性。

为便于扩展，你可以运行多个 `vminsert` 实例。把这些实例放在 `vmauth` 之类的负载均衡器后面，就能支撑更高的摄取速率，而不影响其他组件。

### vmstorage：数据存储

`vmstorage` 有两个主要职责：

1. 接收并存储来自 `vminsert` 节点的入向数据。
2. 响应来自 `vmselect` 节点的查询请求。

`vmstorage` 用一种高度优化的格式把数据保存到磁盘。它结合内存与磁盘存储，把数据组织成大小不同的 parts，以同时提升写与读的性能。每个 `vmstorage` 节点需要一个专用数据目录，用 `-storageDataPath` 参数指定。所有 time series 数据都存在这里。

数据保留通过 `-retentionPeriod` 标志自动管理。它定义数据在删除前保留多久，帮助长期控制磁盘使用。

vmstorage 节点负责持久化的指标存储

除了存数据，`vmstorage` 还管理内部资源。它为频繁访问的数据维护内存缓存、运行后台任务，并监控磁盘空间等系统指标以保证性能稳定。

如果可用磁盘空间严重不足，`vmstorage` 会切换到只读模式。这能防止数据损坏，同时仍允许提供查询服务。

### vmselect：数据检索

`vmselect` 是 VictoriaMetrics 集群架构中的查询处理组件。它充当所有读操作的前端，处理客户端查询，并与 `vmstorage` 节点协作来检索、处理数据。

vmselect 处理所有读侧查询流量

客户端发来查询时，`vmselect` 把它拆解，识别出请求的确切指标。它把这些请求发给所有 `vmstorage` 节点，等待响应，合并结果，并应用所需的聚合、rollup 函数等。处理完成后，它向客户端返回单一、统一的响应。

`vmselect` 还包含一个名为 “vmui” 的内置 Web 界面，帮用户可视化探索数据、排查查询问题，并理解采集到的指标如何影响系统性能。

## 单机版 VictoriaMetrics

集群版把职责分散在多个组件（`vminsert`、`vmstorage`、`vmselect`）中，而单机版在一个进程内完成所有这些工作。

单机版 VictoriaMetrics 面向垂直扩展，而非水平扩展。它通过为单机增加 CPU、内存、磁盘空间与 IO 能力来扩展。性能测试显示，它几乎随这些资源线性扩展。

在许多中小型环境中，单机版可以胜过集群部署，因为它：

- 避免了内部组件之间的网络开销，相同负载下可降低 CPU 与内存使用
- 更易搭建与管理，需要更少配置与维护

不过它也有一些局限：

- 它依赖 `-storageDataPath` 标志所定义存储的持久性，而集群版支持跨多节点复制以获得更好的可用性
- 它不支持多租户——这是集群版中用于隔离用户或组织的一项功能

对比单机与集群部署方案

如果你的资源有限、且高可用不是首要目标，单机版通常更合适。

在合适的硬件上它可处理数千万活跃 time series，每秒摄取数百万样本。同样，相同负载下它通常比集群版跑得更快、用的资源更少。

单机版 VictoriaMetrics 也能实现高可用

通过在两个不同数据中心运行两个配置完全相同的 VictoriaMetrics 实例，单机版同样可以实现类似集群版的高可用。详见[高可用](https://docs.victoriametrics.com/victoriametrics/#high-availability)。

## vmagent：指标采集 Agent

`vmagent` 既是指标采集器，也是路由器。它可以主动抓取兼容 Prometheus 的目标（如各类 exporter），也可以接收通过多种协议推送来的指标，包括 Prometheus remote_write、InfluxDB line protocol、Graphite、OpenTSDB、Datadog 等。

这种灵活性意味着它能与几乎所有产生指标的系统集成：

vmagent 是一个功能丰富的独立 agent

`vmagent` 的关键优势之一是能在发送前处理指标。借助其 relabeling 系统，它可以增加、修改或删除指标上的标签。这有助于清理数据、整理元数据、过滤掉不需要的指标，并把特定指标路由到不同的存储目标。

`vmagent` 为可靠性而设计。如果远端存储不可用，它会把指标存到磁盘，等连接恢复后再发送。

为支持复制与容错，`vmagent` 可以同时把同一批指标发往多个存储系统。它也能把指标拆分到多个存储系统。

对企业场景，`vmagent` 支持与 Kafka、Google PubSub 等云消息系统集成。这让指标可以走已有的消息基础设施。

这里只是快速浏览 `vmagent` 的能力。完整细节见 [vmagent 文档](https://docs.victoriametrics.com/victoriametrics/vmagent/)。

## vmauth：带负载均衡、路由与认证的代理

`vmauth` 是 VictoriaMetrics 生态中的 HTTP 代理。它帮助处理：

- 负载均衡：`vmauth` 可以把请求分发到多个后端服务，如 VictoriaMetrics 节点或 `vminsert` 实例。它支持轮询（round-robin）、最小负载（least-loaded）、首个可用（first available）等策略。

`vmauth` 把请求分发到多个后端实例

- 认证与授权：`vmauth` 按配置文件校验用户凭证（token、basic auth、bearer token）。它控制哪些用户能访问哪些资源。
- 请求路由：它把入向 HTTP 请求路由到正确的后端服务。路由决策可以基于：
  - 认证凭证
  - 请求路径
  - HTTP 头
  - 查询参数

按 token 或认证信息路由用户请求

- 高可用代理：如果主后端不可用，`vmauth` 可以自动故障转移到备用后端。
- TLS 终止：它可以接受来自客户端的 HTTPS 连接，并以 HTTP 转发到后端。

## vmbackup：增量备份

`vmbackup` 利用即时快照为单机版或集群版 VictoriaMetrics 创建备份。

你不需要停掉存储系统就能运行备份。备份过程中数据仍可用。

vmbackup 创建并上传快照备份

它支持全量与增量备份。如果你把 `vmbackup` 指向一个已包含先前备份的目标位置，它会自动执行增量备份，只上传新增或变化的数据。

这有助于节省带宽并加快备份速度，对大数据集尤其有用。`vmbackup` 支持多种存储选项：

- Google Cloud Storage（GCS）
- Amazon S3
- Azure Blob Storage
- 任何 S3 兼容系统，如 MinIO 或 Ceph
- 本地文件系统

这让你在备份数据的存储方式与位置上拥有灵活性。

`vmbackup` 还具备容错能力。如果备份被中断，你可以用相同参数重新启动，它会从停止处继续。

要完全自动化备份流程，VictoriaMetrics 提供了一个配套工具 `vmbackupmanager`。它用类似传统备份系统的轮转模型，管理小时、每日、每周、每月备份的调度与保留策略。

## vmbackupmanager（Enterprise）：自动化备份轮转

`vmbackup` 适合创建一次性备份，而 `vmbackupmanager`（[Enterprise](https://docs.victoriametrics.com/victoriametrics/enterprise/)）解决的是 time series 数据库的完整备份生命周期。它用系统管理员与数据库团队熟悉的备份轮转模型自动化整个过程。

对管理 VictoriaMetrics 部署的团队来说，`vmbackupmanager` 免去了自己编写与维护脚本或 cron job 的需要。它负责：

- 调度备份
- 创建快照
- 执行增量备份
- 校验备份完整性
- 按保留规则清理旧备份

对于必须保留的重要备份，`vmbackupmanager` 提供锁定功能。你可以把备份标记为 “locked”，这样它们不会被保留策略删除。

轻松调度、恢复、锁定与删除备份

`vmbackupmanager` 还支持内置恢复。你可以定义一个 “restore mark” 来选择想恢复的备份，系统会自动处理恢复流程。

## vmrestore：从备份恢复

`vmrestore` 把 `vmbackup` 创建的备份恢复到 VictoriaMetrics 实例。

重要的是：只在 VictoriaMetrics 服务器已停止时运行 `vmrestore`。该工具需要对数据目录的独占访问，以确保恢复过程可靠且一致。

vmrestore 从 vmbackup 创建的快照恢复

与 `vmbackup` 一样，`vmrestore` 支持增量恢复，并能容忍中断。如果进程停止，它可以重新启动并从停止处继续。对大规模环境，`vmrestore` 支持用 `-concurrency` 参数并行处理。

## vmalert：告警与记录

`vmalert` 是 VictoriaMetrics 生态中的告警与规则求值工具。它执行两个主要任务：

- 运行 alerting rules，把通知发送到 Alertmanager、Slack、邮件或 PagerDuty 等系统
- 运行 recording rules，预计算常用指标以减轻查询负载

配置完成后，`vmalert` 连接到你的 VictoriaMetrics 存储并定时运行查询。根据结果触发告警或记录新指标：

vmalert 执行 alerting 与 recording rules

该工具轻量，且可水平扩展。你可以用不同的规则文件运行多个 `vmalert` 实例。这让规则组织更清晰，也增加了冗余。

默认情况下，`vmalert` 重启后不记得之前的告警状态。若要在重启间保留告警历史，把它配置成 `-remoteWrite.url` 与 `-remoteRead.url` 指向你的 VictoriaMetrics 实例。这样在重启后告警仍能保持活跃与一致。

## vmctl：迁移用 CLI 工具

`vmctl` 是把数据迁移进 VictoriaMetrics 的官方命令行工具。它支持多种源系统，包括 Prometheus、Thanos、Cortex、Mimir、InfluxDB、OpenTSDB、Promscale，甚至其他 VictoriaMetrics 实例。

从多种 TSDB 源统一迁移

你不需要一次迁移全部数据。`vmctl` 允许按特定过滤条件做部分迁移：

- 时间范围：选择起止时间以限制导入的数据
- 标签值：只包含匹配特定标签条件的 time series
- 指标名：按指标名过滤，指标名存放在 `__name__` 标签下

你也可以在迁移过程中为每条 time series 添加新标签。

除数据迁移外，`vmctl` 还包含校验功能。它可以检查从 VictoriaMetrics 导出的数据块的完整性，确保在导入其他位置之前它们是完整且正确的。

下面用一张图总览这些组件在数据流中的位置：

```
                       写入路径                                读路径
  ┌───────────┐   ┌──────────┐   ┌─────────────┐   ┌──────────┐   ┌───────────┐
  │ 被采集目标 │   │ vmagent  │   │  vminsert   │   │vmstorage │   │ vmselect  │
  │ exporters │──▶│ scrape / │──▶│ 解析/重标签 │──▶│ 分片+副本│◀──│ 拆解/合并 │──▶ 客户端
  │ 推送数据源 │   │ 接收+缓存│   │ 一致性哈希  │   │ 磁盘 parts│   │ 聚合/rollup│   │ (vmui/
  └───────────┘   └──────────┘   └─────────────┘   └──────────┘   └───────────┘
                        │                                  ▲              ▲
                        │ 远端不可用时落盘待重发            │              │
                        ▼                                  │              │
                  ┌───────────┐                            │        ┌─────┴─────┐
                  │  磁盘队列 │                            │        │  vmalert  │
                  └───────────┘                            │        │ 告警/record│
                                                           │        └───────────┘
  ┌────────────────────────────────────────────────────────┴───────────────────┐
  │ 运维侧：vmauth（负载均衡/认证/路由）  vmbackup + vmbackupmanager → vmrestore │
  │         vmctl（从 Prometheus/InfluxDB/Thanos 等迁移）                        │
  └────────────────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：shared-nothing 架构是集群版的关键设计——`vmstorage` 节点之间不共享任何状态，彼此也不知道对方存在。这带来两点直接后果：一是扩展只需加节点，不需要重新分片已有数据（分片由 `vminsert` 的一致性哈希决定）；二是单个节点故障只影响它自己负责的那部分数据，配合复制与 `vminsert` 的改路由可以做到摄取不中断。代价是跨节点的查询需要在 `vmselect` 侧做合并与部分失败处理。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vminsert](https://victoriametrics.com/blog/tags/vminsert/)
- [vmselect](https://victoriametrics.com/blog/tags/vmselect/)
- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [vmauth](https://victoriametrics.com/blog/tags/vmauth/)
- [vmbackup](https://victoriametrics.com/blog/tags/vmbackup/)
- [vmbackupmanager](https://victoriametrics.com/blog/tags/vmbackupmanager/)
- [vmalert](https://victoriametrics.com/blog/tags/vmalert/)
- [vmctl](https://victoriametrics.com/blog/tags/vmctl/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- 1. vmagent：15 分钟内讲清关键特性
- 2. 响应来自 vmselect 节点的查询请求
- 避免了内部组件之间的网络开销，相同负载下可降低 CPU 与内存使用

**行文脉络**

- VictoriaMetrics 集群
- 单机版 VictoriaMetrics
- vmagent：指标采集 Agent
- vmauth：带负载均衡、路由与认证的代理
- vmbackup：增量备份
- vmbackupmanager（Enterprise）：自动化备份轮转
- vmrestore：从备份恢复
- vmalert：告警与记录

*（本段由正文结构与核心要点自动整理。）*
