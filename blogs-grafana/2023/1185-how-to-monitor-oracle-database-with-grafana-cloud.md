# 如何用 Grafana Cloud 监控 Oracle Database

> 原文标题：How to monitor Oracle Database with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-oracle-database-with-grafana-cloud/
> 发布日期：2023-05-11

---


## 核心要点

- 1. 使用 Oracle Database 集成需要一个 Grafana Cloud 账号
- 3. 安装 OracleDB Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- Oracle Database 是一款企业级多模型数据库系统，能够跨多台数据库服务器处理海量数据，并支持各种各样的工作负载
- 它是一款被广泛使用且久经验证的数据库软件，因此我们非常高兴地宣布：Grafana Cloud 现在提供专门的云集成
- chingCapacity 告警进一步为这一点提供了保障

## 导读

[Oracle Database](https://www.oracle.com/database/) 是一款企业级多模型数据库系统，能够跨多台数据库服务器处理海量数据，并支持各种各样的工作负载。它是一款被广泛使用且久经验证的数据库软件，因此我们非常高兴地宣布：Grafana Cloud 现在提供专门的云集成。（全文分 3 个小节展开。）

---

借助 [Oracle Database（OracleDB）集成](https://grafana.com/solutions/oracle-database/monitor/?pg=blog&plcmt=body-txt)，你可以轻松监控数据库性能。下面我们就来走一遍如何便捷地创建 Grafana Cloud 账号，并开始监控你的 Oracle Database 实例。

## 如何为 Grafana Cloud 配置 Oracle Database 集成

OracleDB 集成利用开源项目 [oracledb_exporter](https://github.com/iamseth/oracledb_exporter) 生成的指标。我们把它内嵌进 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=how-to-monitor-oracle-database-with-grafana-cloud&plcmt=in-text)，这样在你的环境中运行会更简单，并且可以用单个 agent 与单份配置同时采集部署的指标和日志。你可以按照以下简单步骤，用 Grafana Cloud 开始监控 Oracle Database 部署：

1. 使用 Oracle Database 集成需要一个 Grafana Cloud 账号。如果你还没有，可以[立即注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，使用左侧菜单进入 Connections Console（Home > Connections > Connect data）。
3. 安装 **OracleDB Infrastructure Integration**，并配置 Grafana Agent 从中采集日志与指标。详情请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=how-to-monitor-oracle-database-with-grafana-cloud&plcmt=in-text)的文档。关于为本集成配置 Grafana Agent 的细节，请阅读[对应文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-oracledb/?pg=how-to-monitor-oracle-database-with-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：`oracledb_exporter` 是一个 Prometheus exporter：它连接 Oracle Database，定期执行内置 SQL 把会话数、进程数、表空间使用量、等待时间等信息转成 Prometheus 格式的 metrics 暴露在 `/metrics`。Grafana Agent 内嵌了它，所以不需要你单独部署一个 exporter 进程，只需在 Agent 配置中填写数据库连接信息。

## 开始监控你的 Oracle Database 实例

集成安装完成后，你会看到 Grafana Cloud 账号中自动装入了一套预置的 Oracle Database 概览仪表盘以及一组相关告警。

### OracleDB 概览仪表盘

这个仪表盘基于内嵌的 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-monitor-oracle-database-with-grafana-cloud&plcmt=in-text) exporter 暴露的所有指标，给出 Oracle Database 实例的整体概览。

监控的关键指标如下：

- oracledb\_resource\_current\_utilization
- oracledb\_wait\_time\_commit
- oracledb\_wait\_time\_concurrency
- oracledb\_tablespace\_bytes

OracleDB 概览仪表盘能让你快速洞察 Oracle Database 实例的状态。你可以立刻看到 *sessions* 与 *processes* 数量这类资源信息，以及重要的等待时间指标，例如 *commit wait time* 与 *concurrency wait time*。

此外，当前表空间大小可以方便地与 *tablespace limit* 对比，从而轻松发现存储使用量的激增。下面这个 **OracledbTablespaceReachingCapacity** 告警进一步为这一点提供了保障。

仪表盘还包含一个日志面板，帮助你在排查问题时把日志与指标关联起来。

### Oracle Database 告警

该集成还打包了一批实用告警。

下面是其中部分告警的示例。（*注意：每个告警列出的阈值是集成中的默认值，你可以按需配置。*）

**OracledbReachingSessionLimit**

该告警监控 `oracledb_resource_currenty_utilization` 指标的 `resource_name` 标签以及 `oracledb_resource_limit_value` 指标，如果过去五分钟内会话数超过数据库会话上限的 85% 就触发。

**OracledbReachingProcessLimit**

该告警监控 `oracledb_resource_currenty_utilization` 指标的 `resource_name` 标签以及 `oracledb_resource_limit_value` 指标，如果过去五分钟内进程数超过数据库进程上限的 85% 就触发。

**OracledbTablespaceReachingCapacity**

该告警监控 `oracledb_tablespace_bytes` 与 `oracledb_tablespace_max_bytes`，如果过去五分钟内表空间大小超过数据库表空间分配量的 85% 就触发。

下图示意数据从数据库到 Grafana Cloud 的完整链路：

```
   Oracle Database                 客户环境（自托管）
   ┌──────────────┐    SQL 查询    ┌─────────────────────────────┐
   │ 实例 / PDB   │◀──────────────│ Grafana Agent               │
   │ v$session    │               │  ├─ 内嵌 oracledb_exporter  │
   │ v$process    │──────────────▶│  │   （转成 Prometheus 格式）│
   │ dba_tablespace│   指标数据    │  ├─ logs 采集               │
   └──────────────┘               └──────────────┬──────────────┘
                                                 │ remote_write / push
                                                 ▼
                                    ┌───────────────────────────┐
                                    │ Grafana Cloud             │
                                    │  · 预置概览仪表盘         │
                                    │  · 预置告警规则           │
                                    │  · 日志与指标关联查询     │
                                    └───────────────────────────┘
```

采集端在客户侧、存储与告警在云端，是 Grafana Cloud 集成一贯的分工方式。

## 今天就开始使用 Oracle Database 集成

Grafana Cloud 中全新的 [OracleDB 集成](https://grafana.com/solutions/oracle-database/monitor/?pg=blog&plcmt=body-txt)所打包的仪表盘、指标与告警，可以帮你立刻把 Oracle Database 监控搭建起来并跑通。

试试我们的 Oracle Database 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 使用 Oracle Database 集成需要一个 Grafana Cloud 账号
- 3. 安装 OracleDB Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- Oracle Database 是一款企业级多模型数据库系统，能够跨多台数据库服务器处理海量数据，并支持各种各样的工作负载

**行文脉络**

- 如何为 Grafana Cloud 配置 Oracle Database 集成
- 开始监控你的 Oracle Database 实例
- 今天就开始使用 Oracle Database 集成

*（本段由正文结构与核心要点自动整理。）*
