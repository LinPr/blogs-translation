# 如何用 Grafana Cloud 监控你的 Apache Mesos 集群

> 原文标题：How to monitor your Apache Mesos clusters with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-your-apache-mesos-clusters-with-grafana-cloud/
> 发布日期：2023-07-25

---


## 核心要点

- 此告警规则监控 mesos_master_mem 指标，如果过去五分钟内集群报告的最低内存利用率超过 90%，将触发 warning 级别告警
- 这个方案附带五条告警与一个预构建仪表盘，集成了从你的系统采集的 20 多个不同指标
- 1. 登录你的 Grafana Cloud 账户——使用 Apache Mesos 方案需要它
- 3. 安装 Apache Mesos 集成，并配置 Grafana Agent 从它采集日志与指标
- Apache Mesos 是一个分布式系统内核，运行在集群中的每一台机器上，为集群中的每一项资源提供便捷的编排能力

## 导读

我们很高兴推出专门的 [Apache Mesos 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-apache-mesos/?pg=blog&plcmt=body-txt#apache-mesos-integration-for-grafana-cloud)——这是我们在 Grafana Cloud 中轻松监控这个用于管理数据中心与云规模集群的开源项目的方案。（全文分 3 个小节展开。）

---

[Apache Mesos](https://mesos.apache.org) 是一个分布式系统内核，运行在集群中的每一台机器上，为集群中的每一项资源提供便捷的编排能力。这让你可以把计算单元、内存与磁盘当作一个统一的资源池来对待。有了这个新方案，你可以轻松监控集群资源状态与健康状况、registrar 与 allocator 状态，以及系统日志。

这个[方案](https://grafana.com/solutions/apache-mesos/monitor/?pg=blog&plcmt=body-txt)附带五条告警与一个预构建仪表盘，集成了从你的系统采集的 20 多个不同指标。下面我们一步步看如何轻松创建 Grafana Cloud 账户，并开始监控你的 Apache Mesos 集群！

## 如何用 Grafana Cloud 配置 Apache Mesos

Apache Mesos 方案利用开源 [Prometheus Mesos Exporter](https://github.com/mesos/mesos_exporter) 项目生成的指标。这个 exporter 必须安装在集群中每一台 master 与 agent 节点上。我们提供了一份易用的 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 配置，方便你在自己的环境中运行它，并用单个 agent 开始采集指标。要开始用 Grafana Cloud 监控你的 Apache Mesos 集群，按以下简单步骤操作：

1. 登录你的 Grafana Cloud 账户——使用 Apache Mesos 方案需要它。如果你还没有 Grafana Cloud 账户，可以今天就[注册一个永久免费账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，用左侧导航进入 Connections Console（**Home** > **Connections** > **Connect data**）。
3. 安装 **Apache Mesos 集成**，并配置 Grafana Agent 从它采集日志与指标。更多信息请参考我们关于[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)的文档。关于为此方案配置 Grafana Agent 的细节，请参考[相应文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-mesos/?pg=blog&plcmt=body-txt)。

整个数据采集链路很短，各组件的位置如下：

```
  ┌─────────────────────────────────────────────────┐
  │  Mesos 集群                                     │
  │  ┌──────────┐  ┌──────────┐   ┌──────────┐      │
  │  │ master-1 │  │ master-2 │   │ master-3 │      │
  │  └────┬─────┘  └────┬─────┘   └────┬─────┘      │
  │       │             │              │            │
  │  ┌────┴─────┐  ┌────┴─────┐   ┌────┴─────┐      │
  │  │ mesos_   │  │ mesos_   │   │ mesos_   │      │
  │  │ exporter │  │ exporter │   │ exporter │      │
  │  └────┬─────┘  └────┬─────┘   └────┬─────┘      │
  │       │             │              │            │
  │  ┌────┴─────────────┴──────────────┴────┐       │
  │  │ agent 节点上同样各装一个 exporter     │       │
  │  └────────────────────┬─────────────────┘       │
  └───────────────────────┼─────────────────────────┘
                          │ 抓取 /metrics
                 ┌────────▼─────────┐
                 │  Grafana Agent   │
                 │  （metrics+logs）│
                 └────────┬─────────┘
                          │ remote_write / push
                 ┌────────▼─────────┐
                 │  Grafana Cloud   │
                 │  预置仪表盘+5 告警│
                 └──────────────────┘
```

> 💡 **译注**：Mesos 的监控对象可以按「谁在管资源 / 资源在哪」分成三类，理解这一点比记住指标名更有用：
>
> | 关注点 | 对应指标前缀 | 说明 |
> |--------|-------------|------|
> | 集群资源总账 | `mesos_master_cpus` / `_mem` / `_disk` / `_gpus` | master 视角的资源总量，是「分母」 |
> | 调度与协调状态 | `mesos_master_elected`、`mesos_master_slaves_state`、`mesos_master_task_states_current` | 集群是否还有主、agent 是否活着、任务处于什么状态 |
> | 内部流水线健康 | `mesos_master_event_queue_length`、`mesos_master_event_queue_dispatches`、allocator 相关 | Mesos 自己的事件循环有没有堵住 |
>
> 第三类常被忽略却最致命：`mesos_master_event_queue_length` 持续上涨意味着 master 处理事件的速度跟不上产生速度，随后就会表现为调度变慢、任务启动卡住——此时 CPU 和内存可能都还很健康。另外要注意 `mesos_master_elected` 是**布尔型**指标，判断「有没有 leader」要写成 `== 0` 或 `bool` 变换，而不是看它的大小。

## 开始监控 Apache Mesos 集群

方案安装完成后，你会看到一个预构建的 Apache Mesos 仪表盘，以及一组五条相关告警，它们会自动安装到你的 Grafana Cloud 账户中。

### Apache Mesos 概览仪表盘

Apache Mesos 概览仪表盘为你提供了一个易读的高层视图，覆盖单个或全部 Mesos 集群。你可以查看集群可用的资源、master 与 agent 的相关资源利用率、队列中的事件与消息，以及 registrar 状态。此外，还有若干面板描述 allocator 运行情况、耗时、延迟与事件队列状态。

仪表盘使用的关键指标示例如下，完整列表可在 [Apache Mesos 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-mesos/?pg=blog&plcmt=body-txt#metrics)中找到：

- `mesos_master_cpus`
- `mesos_master_disk`
- `mesos_master_gpus`
- `mesos_master_mem`
- `mesos_master_messages`
- `mesos_master_slaves_state`
- `mesos_master_task_states_current`
- `mesos_master_event_queue_dispatches`
- `mesos_master_event_queue_length`

最后，你还可以直接在仪表盘上查看 master 与 agent 的日志，如下面的截图所示：

### Apache Mesos 告警

Grafana Cloud 的 Apache Mesos 方案包含一组五条告警规则，旨在帮助你监控 Apache Mesos 集群。这些告警覆盖内存与磁盘使用率高、任务不可达、缺少集群协调，以及 agent 不活跃等资源使用问题。

下面列出全部告警及其相应说明。关于告警所用相关指标的更多信息，请参见 [Apache Mesos 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-mesos/?pg=how-to-monitor-your-apache-mesos-clusters-with-grafana-cloud&plcmt=in-text)。所有告警阈值都是默认示例，可以按你的环境需求配置。

**Apache Mesos 内存使用率高（High Memory Usage）**

此告警规则监控 `mesos_master_mem` 指标，如果过去五分钟内集群报告的最低内存利用率超过 90%，将触发 warning 级别告警。

**Apache Mesos 磁盘使用率高（High Disk Usage）**

此告警规则监控 `mesos_master_disk` 指标，如果过去五分钟内集群报告的最低磁盘利用率超过 90%，将触发 critical 级别告警。

**Apache Mesos 任务不可达（Unreachable Tasks）**

此告警规则监控 `mesos_master_task_states_current` 指标中的 `unreachable` 状态。如果过去五分钟内报告了超过三个不可达任务，将触发 warning 级别告警。

**Apache Mesos 无 Leader 被选出（No Leader Elected）**

此告警规则监控布尔指标 `mesos_master_elected`，用以判断 Apache Mesos 集群是否已选出集群协调者；如果该状态在过去一分钟内为 `0`（即未选出 leader），将触发 critical 级别告警。

**Apache Mesos Agent 不活跃（Inactive Agents）**

此告警规则监控 `mesos_master_slaves_state` 指标中的 `connected_inactive` 与 `disconnected_inactive` 状态。如果过去五分钟内检测到超过一个不活跃的客户端，将触发 warning 级别告警。

## 今天就开始监控 Apache Mesos

这些仪表盘与告警能帮你以简单的方式把 Apache Mesos 集群监控跑起来，这正是本方案的目标。

试试我们的 Apache Mesos 方案，告诉我们你的想法！你可以在 [Grafana Labs 社区 Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

如果你还想监控更多环境，可以到我们的[方案页面](https://grafana.com/solutions/?pg=how-to-monitor-your-apache-mesos-clusters-with-grafana-cloud&plcmt=in-text)看看其他我们可以帮你用 Grafana Cloud 可视化和监控的工具与平台。在 Grafana Labs，我们秉持[「大帐篷」（big tent）理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)：在尽可能多的数据源与环境上提供一致的体验，我们也会持续扩展方案以支持社区的需求。

*Grafana Cloud 是开始使用指标、日志、追踪与仪表盘最简便的方式。我们提供慷慨的永久免费额度以及适配各种场景的付费计划。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 此告警规则监控 mesos_master_mem 指标，如果过去五分钟内集群报告的最低内存利用率超过 90%，将触发 warning 级别告警
- 这个方案附带五条告警与一个预构建仪表盘，集成了从你的系统采集的 20 多个不同指标
- 1. 登录你的 Grafana Cloud 账户——使用 Apache Mesos 方案需要它

**行文脉络**

- 如何用 Grafana Cloud 配置 Apache Mesos
- 开始监控 Apache Mesos 集群
- 今天就开始监控 Apache Mesos

*（本段由正文结构与核心要点自动整理。）*
