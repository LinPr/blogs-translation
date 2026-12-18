# 如何用 Grafana 监控 MySQL NDB 集群

> 原文标题：How to monitor a MySQL NDB cluster with Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-a-mysql-ndb-cluster-with-grafana/
> 发布日期：2024-01-18

---


## 核心要点

- 然后把这些指标中的很多存进 InfluxDB 1.8，因为它是大多数管理员与开发者都熟悉的时间序列数据库
- %3Aquality(90)%2F&w=3840&q=75)
- 检查 servercs01ndblogs 的日志条目
- Telegraf：用于监控操作系统的各个部分，并支持对 ndb\_mgm 与 ndbd 进程做针对性进程监控
- MySQL client：用于对 API 节点执行查询

## 导读

*Jason Mallory 是一位资深 MySQL/SQL Server 数据库管理员，为航空航天行业的运维部门开发监控与告警方案。Jason 同时也是 [Grafana Champion](https://grafana.com/community/champions/?pg=how-to-monitor-a-mysql-ndb-cluster-with-grafana&plcmt=in-text)。*（全文分 9 个小节展开。）

---

MySQL Network Database（简称 [NDB](https://dev.mysql.com/doc/refman/8.0/en/mysql-cluster.html)）是一个内存内、分片的数据库平台。它由若干活动部件组成，可能属于最难监控的数据库平台之一。然而，监控 NDB 集群健康对确保可靠性与性能至关重要。

虽然可以用 MySQL Enterprise Manager 来监控 NDB，但这种方式需要大量手工维护与投入。本文我们会换一条路，探讨如何用 Grafana 更轻松地近实时监控 NDB 节点。

为了采集大部分指标，我们会用 BASH 脚本从 MySQL API 节点轮询。然后把这些指标中的很多存进 [InfluxDB 1.8](https://docs.influxdata.com/influxdb/v1/about_the_project/release-notes/)，因为它是大多数管理员与开发者都熟悉的时间序列数据库。我们会从 MGM 节点摄取日志并存进 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)；这些日志主要用于告警。之后，我们会基于 InfluxDB 与 Loki 数据源在 Grafana 中创建可视化告警。

## 先概览一下 NDB 进程

开始之前，有必要先说明 NDB 平台由三个主要组件（或称*进程*）构成。

首先是 ndb\_mgm 进程，即集群管理器。这个服务持有集群配置、管理内存内的分片与分页、执行到磁盘的快照，并管理集群内节点的法定人数（quorum）。它还把数据分区到集群内的各个节点与节点组上。

其次是 ndbd 进程，它把数据节点连接到集群，并让内存与磁盘资源可被集群用于存储数据和索引。

最后是 NDB 平台内的 MySQL 进程，也就是 API 节点。之所以这么叫，是因为它是访问 NDB 数据库引擎的入口，而该引擎在任何时刻都可能处理 SQL 与 NoSQL 查询。NDB 的表与索引信息也在这里本地存放在 InnoDB MySQL schema 中。

%3Aquality(90)%2F&w=3840&q=75)

## 前置条件

要监控 NDB，你需要几个组件：

- **MySQL client**：用于对 API 节点执行查询。
- **Telegraf**：用于监控操作系统的各个部分，并支持对 ndb\_mgm 与 ndbd 进程做针对性进程监控。
- **InfluxDB**：用于存储 NDB 平台的趋势数据以及告警数据。
- **Promtail**：用于收集 ndb\_mgmd 日志。
- **Loki**：用于监控 ndb\_mgmd 日志，以发现集群内的故障。
- **Grafana**：用于创建 dashboard 并管理告警。

我们需要创建一个叫 ndbpolls 的数据库来接收 MySQL 统计查询结果，并且需要一年的数据保留策略来存储 NDB 集群的趋势信息。

## 从 MySQL API 轮询

对 NDB 来说，有一些专门查询可以拿到节点内存使用相关的数据。这些数据对监控至关重要，而且与操作系统报告的内容无关。

我写了一个脚本来执行我们需要的查询：


```
nodemem1=`mysql -h server -ugrafmon -ppassword -N -e 'select used from ndbinfo.memoryusage where node_id = 1 LIMIT 1;'`
```

这样我们得到一个变量，然后可以把它插入 InfluxDB：


```
influx -database ndbpolls -execute "insert NDBnodeMemory,NodeID=1,host=server01 values=$nodemem1"
```

变量放在 values 里的语法很重要。在我们的场景中，我们插入的是一个 `FLOAT` 值而不是一个 `STRING`。

我们重复这个过程，直到拥有监控 NDB 这一部分所需的全部查询与变量。可以用 Influx 客户端验证 `values` 键的类型是 `FLOAT`：


```
> SHOW FIELD KEYS FROM NDBnodeMemory
name: NDBnodeMemory
fieldKey fieldType
-------- ---------
values   float
>
```

我们还可以验证进入该 measurement 的所有数据是否正确：


```
> select * from NDBnodeMemory order by time desc limit 5
name: NDBnodeMemory
time                NodeID host       values
----                ------ ----       ------
1699055880407675483 4      server04 159670272
1699055880307061679 3      server03 159662080
1699055880207231805 2      server02 159621120
1699055880107481533 1      server01 159637504
1699055820464704341 4      server04 159588352
>
```

这正是我们想看到的。但现在我们希望它每分钟都执行一次。

## 用 Telegraf 和 inputs.exec 创建轮询脚本

要按我们希望的节奏拿到数据，更好的做法是让 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) 来做轮询。我们可以创建轮询脚本 `ndbPolls.sh`，并把脚本的完整所有权给 Telegraf 用户。然后加上 `inputs.exec` 来每分钟运行该脚本：


```
[[inputs.exec]]
   interval = "60s"
   commands = [
       "/usr/local/telegraf/ndbPolls.sh",
   ]
   timeout = "50s"
```

保存并测试配置以确保一切按预期工作。重启 Telegraf 服务并检查日志有无错误。根据我的经验，权限是最大的障碍 —— 所以要留意脚本的权限与所有权。然后，通过检查 measurements 验证数据进入了 InfluxDB。每过一分钟，你应该能看到所有 measurements 中都有新数据进入。

## 用 Telegraf 做进程监控

在 ndb\_mgmd、ndbd 与 API 节点上，有大量操作需要监控。首先，ndbd、ndb\_mgmd 与 mysqld 服务及进程都需要被监控。我们可以通过在 Telegraf 配置中启用 `inputs.systemd_units` 轻松监控 mysqld 服务：


```
[[inputs.systemd_units]]
  unittype = "service"
```

这让我们能够监控特定服务器以及 mysqld 进程：


```
> select * from systemd_units where "name" = 'mysqld.service' and host =~ /dnbcs*/ limit 2
name: systemd_units
time                active active_code host       load   load_code name           sub     sub_code
----                ------ ----------- ----       ----   --------- ----           ---     --------
1697136780000000000 active 0           servercs01 loaded 0         mysqld.service running 0
1697136790000000000 active 0           servercs02 loaded 0         mysqld.service running 0
>
```

不过，ndbd 与 ndb\_mgm 并不是作为服务运行的。所以我们需要在每台服务器上为这些单独进程启用 `procstat` 与 `pgrep`：


```
[[inputs.procstat]]
  pattern = "ndb_mgmd"
```

这样一来，我们就能验证 ndb\_mgmd 进程正在运行：


```
> select "host", "pid" from procstat where "pattern" = 'ndb_mgmd' limit 2
name: procstat
time                host       pid
----                ----       ---
1698423960000000000 servercs01 1322
1698423960000000000 servercs02 1340
>
```

我们可以用同样方式验证 ndbd 进程：


```
> select "host", "pid" from procstat where "pattern" = 'ndbd' limit 2
name: procstat
time                host       pid
----                ----       ---
1698875580000000000 servercd01 9667
1698875640000000000 servercd02 9666
>
```

## 用 Loki 与 Promtail 监控日志

到这里，我们需要开始摄取 ndb\_mgmd 日志了。判断集群本身是否出故障，唯一的方式就是监控日志。按我的经验，在实施 Loki 之前，我们对集群内发生的日志与故障毫无可见性。我们只能每分钟查询一张 NDB 表来监控集群；如果查询失败，就开始找失败原因。

有了 Promtail 与 Loki，我们可以看到 NDB 可能产生的所有告警与故障。我们主要关心的是：

- `TransporterError`
- `TransporterWarning`
- `MissedHeartbeat`
- `DeadDueToHeartbeat`
- `BackupFailedToStart`
- `BackupAborted`

我们还会每六小时检查这些日志条目，以确认备份已经启动：

- `BackupStarted`
- `BackupCompleted`

要做到这点，我们可以在 ndbd 与 ndb\_mgmd 节点上运行 Promtail，并推送到 Loki 服务器。我们的场景下 Promtail 配置如下，但取决于你的 NDB 集群配置与构建方式，可能会有所不同：


```
server:
  http_listen_port: 9080
  grpc_listen_port: 0
positions:
  filename: /opt/loki/positions.yaml
clients:
  - url: http://server:3100/loki/api/v1/push
scrape_configs:
- job_name: ndb
  static_configs:
  - targets:
      - localhost
    labels:
      job: servercs01ndblogs
      __path__: /var/mysqlcluster/48/ndb_48_cluster.log
- job_name: mysql
  static_configs:
  - targets:
      - localhost
    labels:
      job: servercs01mysqllogs
      __path__: /var/lib/mysql/logs/error.log
```

这样我们就能拿到用于搜索错误的 NDB 日志，以及按需用于 API 部分额外 NDB 调试的 MySQL 日志。

## 全部汇入 Grafana

这里我们就来看看它是否奏效。

在测试来自新数据源的新查询时，我通常会用 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)。它让我能灵活地同时测试多个平台，并比较查询与返回的数据。第一次测试，我们先检查 Grafana 是否看得到我们在 Telegraf 里通过 inputs.exec 轮询到的 NDB 数据：


```
SELECT last("values") FROM "autogen"."NDBnodeMemory" WHERE $timeFilter GROUP BY time($__interval) fill(null)
```

这里我们可以看到数据每分钟进来一次，与 Telegraf 中的设置一致：

%3Aquality(90)%2F&w=3840&q=75)

现在检查每分钟的 ndb\_mgmd pid 数量，看看进程是否在运行：


```
SELECT count("pid") FROM "procstat" WHERE ("process_name"::tag = 'ndb_mgmd') AND $timeFilter GROUP BY time($__interval) fill(null)
```

同样，可以看到结果在进来：

%3Aquality(90)%2F&w=3840&q=75)

假设我们对 ndbd 做同样的操作，得到同样的结果。接下来进入 Loki 数据源，看看日志是否在进来。检查 servercs01ndblogs 的日志条目：


```
{job=”servercs01ndblogs} |=``
```

可以看到日志正在进来：

%3Aquality(90)%2F&w=3840&q=75)

然后给查询加一个过滤条件，之后会用于告警：


```
{job=”servercs01ndblogs} |=`backup`
```

同样，我们可以看到在我们想要的时间范围内有备份相关的日志进来：

%3Aquality(90)%2F&w=3840&q=75)

完美！我们知道一切都在按预期进入 InfluxDB 与 Loki。接下来是告警规则！

## 设置告警

这一切是为了什么？为了在 NDB 集群发生灾难性问题时通知我们 —— 没有这些工具就看不到的那些问题。

我们的第一条告警针对 ndbd 进程。告警如下：


```
select count("status") from procstat where "host" =~ /servercd*/ and process_name = 'ndbd' AND  $timeFilter GROUP BY "host" fill(null) ORDER BY time ASC
```

该查询显示进程在指定时间内正在运行：

%3Aquality(90)%2F&w=3840&q=75)

我们可以基于进程数量[编写表达式](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/expression-queries/?pg=blog&plcmt=body-txt)来设定告警；如果数量低于 1，就触发告警：

%3Aquality(90)%2F&w=3840&q=75)

目前一切正常。现在按我们的要求设置告警行为：

%3Aquality(90)%2F&w=3840&q=75)

把查询结果中的 labels 与 values 加进消息。这些 labels 与 values 可以在表达式中看到：

%3Aquality(90)%2F&w=3840&q=75)

然后添加自定义 labels 与键，用于决定通知发往哪里、显示什么。我们可以用 Severity 标签来加一个阈值等级（critical/warning）。在这个场景中，服务没运行无论如何都是 critical，但还是用上阈值：


```
{{ if lt $values.B.Value 1.0 }}Critical{{ else }}Warning{{ end }}
```

我们加上 Team，这里是 DBAs：

%3Aquality(90)%2F&w=3840&q=75)

保存告警后，等待告警被轮询。无论告警当前是否处于触发状态都不重要。我们要检查的是 labels 是否正常工作：

%3Aquality(90)%2F&w=3840&q=75)

一切看起来都很好。我们可以遵循同样的基本流程，为我们轮询的其他 InfluxDB 值创建告警。

接下来，我们需要配置 Loki 告警。这些对我们获取通知至关重要，因为它们让我们能快速应对节点宕机或必须恢复整个数据库的情况。

在这个例子里，我们用一个本应存在、且不属于错误状态的日志条目来测试：备份。我们的 Loki 查询如下：


```
count(rate({job=”servercs01ndblogs”} |= `backup` [6h]))
```

这是在检查六小时内是否有备份日志条目。备份每四小时运行一次，所以日志条目应当存在。结果显示任务正在运行：

%3Aquality(90)%2F&w=3840&q=75)

我们编写表达式，在低于 1 时告警。为告警消息与通知路由添加同样的信息，然后检查告警轮询是否生效：

%3Aquality(90)%2F&w=3840&q=75)

这里我们看到所有 labels 都在，动态 critical 阈值也在工作。我们还看到消息内的 labels 正常工作。完美！

## 收尾与后续步骤

希望这份指南能帮你更有效地监控 MySQL NDB。我知道有时候验证所有组件、服务与进程是否按预期工作确实是个难题，而且你不该被蒙在鼓里。最大的挑战之一，其实只是了解 NDB 会产生哪些可能引发故障的错误 —— 其中大多数可以[在这里找到](https://dev.mysql.com/doc/mysql-cluster-excerpt/8.0/en/mysql-cluster-logs-cluster-log.html)。另一个大挑战是测试。在我们的场景里，我们把 ndbd 节点上的虚拟网卡摘掉，然后等待心跳失败告警。

下图把这套监控方案的采集与告警路径画出来：

```
  ┌─ ndb_mgmd 节点 ─────────┐   ┌─ ndbd 节点 ────────────┐   ┌─ API 节点 ─────────────┐
  │ 集群日志                 │   │ 数据节点日志            │   │ mysqld / ndbinfo 查询   │
  └───────────┬─────────────┘   └───────────┬────────────┘   └───────────┬────────────┘
              │ Promtail                    │ Promtail                   │ Telegraf
              │                             │                            │ inputs.exec
              └──────────────┬──────────────┘                            │ (60s)
                             ▼                                           ▼
                    ┌─────────────────┐                        ┌──────────────────┐
                    │      Loki       │                        │    InfluxDB 1.8   │
                    │  (仅日志/告警)   │                        │  ndbpolls 库      │
                    └────────┬────────┘                        │  保留 1 年        │
                             │                                 └────────┬─────────┘
                             │  LogQL                                   │ InfluxQL
                             └──────────────┬───────────────────────────┘
                                            ▼
                             ┌──────────────────────────────┐
                             │          Grafana              │
                             │  Explore 验证 → Dashboard     │
                             │  Alert rules (表达式 + 标签)   │
                             └──────────────────────────────┘
```

注意这里两条链路的分工：InfluxDB 存的是「可测量的趋势」（内存、pid、进程数），Loki 存的是「只能从文本里看出来的事件」（心跳丢失、备份失败）。

> 💡 **译注**：NDB 平台的进程命名容易混淆 —— `ndb_mgmd` 里的 d 表示 daemon，而文中提到的 `ndb_mgm` 就指管理客户端/进程本身；`ndbd` 是数据节点守护进程。另外，Loki 告警里用的是 `count(rate(...[6h]))` 这种「先算每秒速率再累加」的写法，等价于统计窗口内的日志行数，这是 LogQL 中判断「某类事件在 N 小时内是否出现」的惯用手法。

*想和社区分享你的 Grafana 最佳实践、故事或 dashboard？给我们写信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 然后把这些指标中的很多存进 InfluxDB 1.8，因为它是大多数管理员与开发者都熟悉的时间序列数据库
- %3Aquality(90)%2F&w=3840&q=75)
- 检查 servercs01ndblogs 的日志条目

**行文脉络**

- 先概览一下 NDB 进程
- 前置条件
- 从 MySQL API 轮询
- 用 Telegraf 和 inputs.exec 创建轮询脚本
- 用 Telegraf 做进程监控
- 用 Loki 与 Promtail 监控日志
- 全部汇入 Grafana
- 设置告警

*（本段由正文结构与核心要点自动整理。）*
