# 如何用 Grafana Cloud 监控 Microsoft SQL Server 性能

> 原文标题：How to monitor Microsoft SQL Server performance with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-microsoft-sql-server-performance-with-grafana-cloud/
> 发布日期：2023-04-12

---

## 核心要点

- Grafana Cloud 新增 Microsoft SQL Server 集成，装完后自动注入 2 张预置仪表盘（overview / pages）与一组关联告警
- 底层用开源 `sql_exporter`，且已被**内嵌进 Grafana Agent**，因此单个 agent、单份配置就能同时采集 SQL Server 的指标与日志
- 总览仪表盘盯 4 类关键指标：连接数、死锁次数、严重错误数、内存使用量，并内置日志面板用于日志与指标关联排障
- pages 仪表盘专看 pagefile 行为：pagefile 异常膨胀通常意味着工作负载的内存分配不平衡
- 告警默认阈值：死锁 5 分钟内超过 10 次；读/写 stall 超过 200ms 报 `Warning`、超过 400ms 报 `Critical`

## 导读

数据库的读写延迟几乎直接决定了用户体验的好坏，但 SQL Server 的性能问题往往不是「挂了」，而是「慢慢变慢」——死锁在累积、IO stall 在爬升、pagefile 在膨胀。这篇短文介绍 Grafana Cloud 的 Microsoft SQL Server 集成，重点是它把 `sql_exporter` 内嵌进了 Grafana Agent，于是指标和日志可以一次配好一起采。文章按「配置 → 两张面板看什么 → 五条告警阈值多少」展开，篇幅不长，胜在把默认阈值和它对应的故障场景讲清楚了。如果你手上有一台还需要自己运维的 SQL Server，可以直接照做。

---

数据库几乎是每个应用最关键的组件之一。确保它以预期的读写延迟运行至关重要。这可以决定用户是获得流畅愉快的体验，还是得到一个缓慢、满是错误的体验——后者会让客户转身离开某个产品，而且再也不回来。

Microsoft SQL Server 是一款被广泛使用、久经时间考验的数据库，常被部署用于监控应用、预防性能问题。我们很高兴地宣布 [Grafana Cloud](https://grafana.com/products/cloud/) 现在提供了专门的 [Microsoft SQL Server 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-mssql/)。

下面我会带你了解如何开始使用这个集成，让监控你的 Microsoft SQL Server 数据库变得轻而易举。

## 如何用 Grafana Cloud 配置 Microsoft SQL Server

Microsoft SQL Server 集成利用开源 [sql_exporter](https://github.com/burningalchemist/sql_exporter) 项目生成的指标。我们把它内嵌进了 [Grafana Agent](https://grafana.com/docs/agent/latest/)，这样你在自己的环境里运行它更容易，用单个 agent 与单份配置就能开始从服务器采集指标和日志。按以下简单步骤，你就可以开始用 Grafana Cloud 监控 Microsoft SQL Server 部署：

1. 使用 Microsoft SQL Server 集成需要一个 Grafana Cloud 账号。如果你还没有 Grafana Cloud 账号，可以[立即注册一个免费账号](https://grafana.com/auth/sign-up/create-user/)。
2. 安装 Microsoft SQL Server 集成，并[配置 Grafana Agent](https://grafana.com/docs/agent/latest/configuration/) 从中采集日志与指标。更多信息请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/)文档。关于为该集成配置 Grafana Agent 的细节，请参考我们的 [Microsoft SQL Server 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-mssql/)。

> 💡 **译注**：`sql_exporter` 和之前常见的 `mssql_exporter` 是两代不同的东西。老方案靠定时执行固定 SQL 拿结果，指标集合写死在 exporter 里；`sql_exporter` 的核心是**把查询本身做成配置**（collector 文件），你想看什么就写什么 SQL，结果列直接映射成 Gauge/Counter。Grafana Agent 把它内嵌之后，好处是一个进程同时承担 SQL 查询、日志抓取和 remote write，少了一个要单独部署、单独配凭据的组件——代价是 SQL 语句的维护责任回到了你这边，升级集成时注意别覆盖掉自己改过的 collector。

下图示意采集链路——`sql_exporter` 内嵌进 Agent 之后，指标与日志走同一个进程：

```
┌──────────────────────────────────────────────────┐
│ Microsoft SQL Server 实例                        │
│   ├── 指标：连接数 / 死锁 / stall / 内存         │
│   └── 日志                                       │
└──────────────────────────────────────────────────┘

          │ 内嵌采集，指标与日志同一 agent
          ▼
┌──────────────────────────────────────────────────┐
│ Grafana Agent（单个进程、单份配置）              │
│   ├── sql_exporter（已内嵌）→ 采集指标           │
│   └── logs 采集 → 采集日志                       │
└──────────────────────────────────────────────────┘

          │ remote write / push
          ▼
┌──────────────────────────────────────────────────┐
│ Grafana Cloud                                    │
│   2 张预置仪表盘：overview / pages               │
│   + 一组默认告警（死锁 / 读写 stall 两档阈值）   │
└──────────────────────────────────────────────────┘
```

## 开始用 Grafana 监控你的 Microsoft SQL Server 实例

集成安装完成后，你会看到为 Microsoft SQL Server 预置的两张仪表盘，以及一组相关告警，它们会被自动安装进你的 Grafana Cloud 账号。

### Microsoft SQL Server 总览仪表盘

这张仪表盘基于内嵌 Prometheus exporter 暴露的全部指标，给出 Microsoft SQL Server 实例的整体概览。

重点监控的指标如下：

- 连接数
- 死锁次数
- 严重错误数
- 内存使用量

Microsoft SQL Server 总览仪表盘还包含一个日志面板，方便你把日志与指标关联起来排查问题。

### Microsoft SQL Server pages 仪表盘

这张 Grafana 仪表盘深入展示 SQL Server 实例的 pagefile 行为。这一点很关键，因为 pagefile 行为可能指示数据库内存资源不足。一般而言，pagefile 很大意味着你工作负载的资源分配没有调平衡。

### Microsoft SQL Server 告警

这个集成还打包了若干实用告警。*注意：下面所有告警阈值都是默认值，可以按你环境的需求进行配置。*

**MSSQLHighNumberOfDeadlocks**

这条告警监控 `mssql_deadlocks_total` 指标，当过去 5 分钟内死锁次数超过 10 次时告警。死锁是数据库中常见的问题成因，数量不断增长很可能导致性能下降，甚至数据不一致。

**MSSQLModerateReadStallTime**

这条告警监控 `mssql_io_stall_seconds_total` 指标，当过去 5 分钟内读 stall 高于 200ms 时以 `Warning` 严重级别告警。读 stall 高会导致查询性能不佳，因此让这个数字保持低位很重要。

**MSSQLHighReadStallTime**

这条告警监控与上一条相同的条件，但阈值更高、为 400ms，严重级别为 `Critical`。

**MSSQLModerateWriteStallTime**

与前两条类似，这条告警监控同一个 `mssql_io_stall_seconds_total` 指标但过滤写操作，当过去 5 分钟内 stall 高于 200ms 时以 `Warning` 严重级别告警。数值高意味着写操作耗时过长，会导致数据库性能不佳。

**MSSQLHighWriteStallTime**

这条告警监控与上一条相同的条件，但阈值更高、为 400ms，严重级别为 `Critical`。

## 进一步了解 Grafana Cloud 的 Microsoft SQL Server 集成

我们最新的 Grafana Cloud 集成里预置的 Grafana 仪表盘与告警，可以帮助你快速把 Microsoft SQL Server 监控跑起来。

试试我们的 Microsoft SQL Server 集成，并告诉我们你的想法！你可以在 [Grafana Labs 社区 Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

*Grafana Cloud 是上手指标、日志、trace 与仪表盘最轻松的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user)！*

---

## 总结

- **两张面板是两级排查路径**：总览回答「这台实例整体健康吗」（连接、死锁、严重错误、内存），pages 回答「慢是不是因为内存不够」（pagefile 行为），后者是前者的纵深。
- **告警设计用的是「两档阈值」而不是单阈值**：读/写 stall 都是 200ms 记 `Warning`、400ms 记 `Critical`。这种设计让你在真正影响业务之前先收到预警，而不是等宕机才响。
- **死锁告警按「窗口内增量」而不是「累计值」**：`mssql_deadlocks_total` 是累计计数器，原文的阈值定义是「过去 5 分钟内超过 10 次」，说明规则比较的是时间窗口内的增量。自己改阈值时要留意这一点，直接用累计值比较会立刻误报。
- **内嵌 `sql_exporter` 是双刃剑**：部署简化了，但 SQL 查询变成你要维护的配置；升级集成注意保留自定义 collector。
- 一句话：这套集成把 SQL Server 最典型的三类退化（并发争用、IO 卡顿、内存不足）都给出了默认告警，属于「装完就比不装强」的那一档。
