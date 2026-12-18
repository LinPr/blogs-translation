# 如何用 Grafana Cloud 开始监控 ClickHouse 实例或集群

> 原文标题：How to start monitoring your ClickHouse instance or cluster with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-start-monitoring-your-clickhouse-instance-or-cluster-with-grafana-cloud/
> 发布日期：2023-05-31

---


## 核心要点

- 1. 使用 ClickHouse 集成需要一个 Grafana Cloud 账号
- 3. 安装 ClickHouse Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- 副本提供冗余与容错能力，并支持分布式查询处理
- ClickHouse 支持多种数据格式与 SQL 查询，在点击流分析以及日志处理等场景中很受欢迎
- 要在同一张仪表盘上看到相关联的信号，Agent 配置文件中 metrics 抓取配置与 logs 抓取配置的 job 与 instance 标签必须一致

## 导读

ClickHouse 是一个开源的列式数据库管理系统，专为 OLAP（分析型）负载设计。ClickHouse 支持多种数据格式与 SQL 查询，在点击流分析以及日志处理等场景中很受欢迎。（全文分 3 个小节展开。）

---

我们很高兴地宣布，ClickHouse 现在在 Grafana Cloud 中有了[专用的可观测性集成](https://grafana.com/solutions/clickhouse/monitor/?pg=blog&plcmt=body-txt)，让排查问题、跟踪潜在延迟以及防止数据丢失都变得容易。

下面我们来走一遍如何便捷地创建 Grafana Cloud 账号，并从今天开始监控 ClickHouse！

> 💡 **译注**：ClickHouse 的自监控指标分三大家，名字前缀就能区分用途——`ClickHouseMetrics_*` 是**当前值/瞬时状态**（如正在被追踪的内存字节数），`ClickHouseProfileEvents_*` 是**累计计数器**（自启动以来发生了多少次 Query、SelectQuery），`ClickHouseAsyncMetrics_*` 则是异步采集的指标（如 uptime）。做告警时要留意：计数器类指标必须先用 `rate()` 或 `increase()` 转成速率再判断，直接比较绝对值几乎总是错的。

## 如何为 Grafana Cloud 配置 ClickHouse 集成

ClickHouse 集成使用 ClickHouse 自身暴露的指标。要启用它，请确认[配置文件](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#server_configuration_parameters-prometheus)中的 Prometheus 段落已激活。

确认之后，按以下步骤操作，为用 Grafana Cloud 监控你的 ClickHouse 部署做好准备：

1. 使用 ClickHouse 集成需要一个 Grafana Cloud 账号。如果你还没有 Grafana Cloud 账号，可以[立即注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，使用左侧导航进入 **Connections Console**（Home > Connections > Connect data）。
3. 安装 **ClickHouse Infrastructure Integration**，并配置 Grafana Agent 从中采集日志与指标。详情请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)文档。关于为本集成配置 Grafana Agent 的细节，请参考 [ClickHouse 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-clickhouse/?pg=blog&plcmt=body-txt)文档。

## 开始监控你的 ClickHouse 实例或集群

集成安装完成后，你会看到三块预置的 ClickHouse 仪表盘，以及一组 ClickHouse 相关告警，它们会自动安装到你的 Grafana Cloud 账号中。

### ClickHouse 概览仪表盘

这张仪表盘基于 ClickHouse 暴露的全部指标，给出 ClickHouse 实例或集群的总体概览。

我们在这里监控若干指标，包括：

- `ClickHouseMetrics_MemoryTracking`
- `ClickHouseProfileEvents_Query`
- `ClickHouseProfileEvents_SelectQuery`
- `ClickHouseMetrics_MySQLConnection`

Overview 仪表盘还包含一个日志面板，让你能把日志与指标关联起来排障。要在同一张仪表盘上看到相关联的信号，Agent 配置文件中 `metrics` 抓取配置与 `logs` 抓取配置的 `job` 与 `instance` 标签必须一致。

要了解更多关于如何配置的内容，请参考[对应文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-clickhouse/?pg=blog&plcmt=body-txt)。

### ClickHouse 延迟仪表盘

这张仪表盘能让你很好地查看并理解当前的各种延迟，例如磁盘读写、网络延迟以及 ZooKeeper 等待时间。

你可能会问，为什么要关心 ZooKeeper 的延迟？答案很简单：当你以分布式模式使用 ClickHouse 时，ZooKeeper 用于协调集群的配置与状态。具体来说，ZooKeeper 用于管理集群中的节点列表、跟踪每个节点的状态，并把配置变更分发到整个集群。这确保集群中每个节点都知晓其他节点，并且状态与配置变更能被一致地传播。

如果 ZooKeeper 等待时间持续偏高，可能说明 ZooKeeper 集群存在性能问题，进而会给依赖它的分布式系统（包括 ClickHouse）的整体运行带来问题。

### ClickHouse 副本仪表盘

监控 ClickHouse 中的副本对于确保数据一致性、准确性、可用性与系统性能至关重要。副本提供冗余与容错能力，并支持分布式查询处理。及早发现问题，可以在问题影响系统运行之前采取纠正措施，从而保证最佳的系统性能与查询准确性。

### ClickHouse 告警

该集成还打包了若干警告与严重级别告警。我们细看其中两个：

**ClickHouseReplicationQueueBackingUp**

当 ClickHouse 复制任务的处理速度慢于预期，导致复制队列长度堆积并超过配置的阈值时，会触发这条警告。

**ClickHouseRejectedInserts**

这是一条严重级别告警！当 ClickHouse 写入被拒绝——因为写入速度超过了 ClickHouse 合并（merge）的速度——时会触发。你需要立即处理，以确保不丢数据。

当数据写入因数据类型不匹配、缺少列或超过最大插入大小等问题而失败时，被拒绝的写入会连同拒绝原因一起记录在系统中。这些被拒绝的写入可能导致数据丢失或写入延迟，进而影响下游系统以及依赖这些数据做分析与决策的用户。

一如既往，所有告警阈值都是默认示例，可以按你环境的需求进行配置。

下图示意 ClickHouse 的指标/日志采集与三类仪表盘的分工：

```
   ClickHouse 实例 / 集群
   ┌───────────────────────────────────────────────┐
   │  /metrics（需在 config 打开 prometheus 段）   │
   │   · ClickHouseMetrics_*        （当前值）     │
   │   · ClickHouseProfileEvents_*  （累计计数）   │
   │  /var/log/clickhouse-server/*.log             │
   └──────────────────┬────────────────────────────┘
                      │ Grafana Agent（metrics + logs 同一 job/instance 标签）
                      ▼
   ┌─────────────────────────────────────────────────────────────┐
   │ Grafana Cloud                                               │
   │  ┌──────────────┐ ┌──────────────┐ ┌────────────────────┐  │
   │  │ Overview     │ │ Latency      │ │ Replica            │  │
   │  │ 内存/查询数/ │ │ 磁盘、网络、 │ │ 副本状态、复制     │  │
   │  │ MySQL 连接   │ │ ZooKeeper    │ │ 队列与延迟         │  │
   │  │ + 日志面板   │ │ 等待时间     │ │                    │  │
   │  └──────────────┘ └──────────────┘ └────────────────────┘  │
   │  ┌───────────────────────────────────────────────────────┐ │
   │  │ 告警：ReplicationQueueBackingUp / RejectedInserts …   │ │
   │  └───────────────────────────────────────────────────────┘ │
   └─────────────────────────────────────────────────────────────┘
```

分布式模式下 ZooKeeper 是协调中枢，因此它的等待时间必须被当作 ClickHouse 的一等健康信号来观测。

## 今天就用 Grafana Cloud 开始监控 ClickHouse

正如本文所展示的，这些仪表盘与告警能帮你轻松把 ClickHouse 监控搭起来跑。试试我们的 ClickHouse 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

如果你想监控更多环境，请看看我们的[解决方案页面](https://grafana.com/solutions/?pg=how-to-start-monitoring-your-clickhouse-instance-or-cluster-with-grafana-cloud&plcmt=in-text)，那里列出了我们能用 Grafana Cloud 帮你可视化与监控的其他工具与平台。在 Grafana Labs，我们秉持[「大帐篷」（big tent）理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)，尽可能在更多数据源与环境之间提供一致的体验，并持续扩展集成以满足社区需求。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 使用 ClickHouse 集成需要一个 Grafana Cloud 账号
- 3. 安装 ClickHouse Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- 副本提供冗余与容错能力，并支持分布式查询处理

**行文脉络**

- 如何为 Grafana Cloud 配置 ClickHouse 集成
- 开始监控你的 ClickHouse 实例或集群
- 今天就用 Grafana Cloud 开始监控 ClickHouse

*（本段由正文结构与核心要点自动整理。）*
