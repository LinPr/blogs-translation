# 如何用 Grafana Cloud 监控 Apache CouchDB 集群

> 原文标题：How to monitor an Apache CouchDB cluster with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-an-apache-couchdb-cluster-with-grafana-cloud/
> 发布日期：2023-06-27

---


## 核心要点

- 这条告警监控 couchdb_httpd_status_codes 指标，如果过去五分钟内入站请求中 HTTP 5xx 状态码的占比超过 0%，则告警
- 1. 使用 Apache CouchDB 集成需要一个 Grafana Cloud 账号
- 3. 安装 Apache CouchDB Infrastructure Integration，并配置 Grafana Agent 采集它的日志与指标
- 集成安装好之后，你会看到为 Apache CouchDB 预置的两张仪表盘，以及一组 10 条相关告警，它们会被自动安装进你的 Grafana Cloud 账号
- Grafana Cloud 的 Apache CouchDB 集成包含一组 10 条告警规则，用于帮助你监控 Apache CouchDB 部署

## 导读

我们很高兴推出专为 Apache CouchDB 打造的 [Grafana Cloud 集成](https://grafana.com/solutions/apache-couchdb/monitor/?pg=blog&plcmt=body-txt)——它是一个 NoSQL 文档数据库，以基于 JSON 的文档格式存储数据。（全文分 3 个小节展开。）

---

[Apache CouchDB](https://couchdb.apache.org) 以可扩展性、可用性以及跨多台服务器轻松复制数据而著称，内置的双向复制让跨多台服务器与多个数据中心的数据复制变得简单，它还带有一整套为运行弹性分布式系统而设计的功能。有了这套新方案，你可以轻松监控数据库读写状态、请求延迟、请求速率以及更多内容。

下面走一遍如何轻松创建 Grafana Cloud 账号并开始监控你的 Apache CouchDB 集群！

## 如何用 Grafana Cloud 配置 Apache CouchDB 集成

Apache CouchDB 集成利用 Apache CouchDB 内置的 Prometheus 指标端点，并使用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，让你在自己的环境中更容易运行它，并用单个 agent 与单份配置开始采集指标。要开始用 Grafana Cloud 监控你的 Apache CouchDB 集群，按以下简单步骤操作：

1. 使用 Apache CouchDB 集成需要一个 Grafana Cloud 账号。如果你还没有 Grafana Cloud 账号，可以[立即注册永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，用左侧导航进入 Connections Console（**Home** > **Connections** > **Connect data**）。
3. 安装 **Apache CouchDB Infrastructure Integration**，并配置 Grafana Agent 采集它的日志与指标。更多信息请参考我们关于[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)的文档。关于为该集成配置 Grafana Agent 的细节，请参考[相应文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-couchdb/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：CouchDB 的 `/metrics` 端点默认**不一定开启**，而且它的指标命名自成一套（很多是 `couchdb_*` 前缀的计数器，而非 Prometheus 社区惯用的 `_total`/`_bucket` 组合）。这带来两个实操上的注意点：其一，`couchdb_request_time_seconds` 是 Summary 类型，因此会有 `_sum` 与 `_count` 两条伴随序列——计算平均延迟必须用 `rate(sum)/rate(count)`，直接用 `_sum` 会得到累计值，看着像「延迟无限增长」；其二，CouchDB 的集群健康不是靠 `up` 判断的，而是靠 `couchdb_couch_replicator_cluster_is_stable` 这个布尔指标（0/1），这正是下文告警特意提到「替代典型 `up` 指标」的原因。

下图示意集成启用后的数据流与两张仪表盘的分工：

```
 ┌────────────────────────────────────────────┐
 │         Apache CouchDB 集群                │
 │  node-1        node-2        node-3        │
 │    │             │             │           │
 │    └─────────────┴─────────────┘           │
 │         /_node/_local/_prometheus          │
 │              （指标端点）                  │
 └────────────────────┬───────────────────────┘
                      │ 拉取
                      ▼
            ┌──────────────────┐
            │  Grafana Agent   │
            └────────┬─────────┘
                     │ remote_write
                     ▼
            ┌──────────────────────────────────┐
            │  Grafana Cloud                   │
            │  ┌────────────────────────────┐  │
            │  │ Overview 仪表盘            │  │
            │  │  全部集群 / 全部节点汇总   │  │
            │  └─────────────┬──────────────┘  │
            │                │ 下钻            │
            │  ┌─────────────▼──────────────┐  │
            │  │ Nodes 仪表盘               │  │
            │  │  单节点明细 + 系统日志     │  │
            │  └────────────────────────────┘  │
            └──────────────────────────────────┘
```

两张仪表盘是同一份数据的两个缩放层级：先看全局，再定位到具体节点。

## 开始监控 Apache CouchDB

集成安装好之后，你会看到为 Apache CouchDB 预置的两张仪表盘，以及一组 10 条相关告警，它们会被自动安装进你的 Grafana Cloud 账号。

### Apache CouchDB Overview 仪表盘

Apache CouchDB Overview 仪表盘为你提供某一个或全部 CouchDB 集群的高层视图。你可以查看当前有多少集群与节点正被监控，以及它们的健康状态。

除了多个用于深入请求延迟的面板，你还能看到关于打开的数据库与文件数量、以及读写吞吐的关键信息。

此外还包含若干面板专门监控集群的复制状态，可方便地获取复制队列状态、owner 与 worker 的复制连接崩溃次数，以及待处理复制任务数量。

这张仪表盘的关键指标如下：

- `couchdb_open_os_files_total`
- `couchdb_database_writes_total`
- `couchdb_database_reads_total`
- `couchdb_request_time_seconds`
- `couchdb_httpd_status_codes`
- `couchdb_couch_replicator_connection_owner_crashes_total`
- `couchdb_couch_replicator_jobs_pending`

### Apache CouchDB Nodes 仪表盘

Apache CouchDB Nodes 仪表盘以单节点为单位，提供 Overview 仪表盘上信息的下钻视图，并附带对观测集群中任一节点健康状况有帮助的节点专属指标。

这张仪表盘的关键指标如下：

- `couchdb_open_os_files_total`
- `couchdb_database_writes_total`
- `couchdb_database_reads_total`
- `couchdb_request_time_seconds`
- `couchdb_couch_log_requests_total`

最后，你可以直接从仪表盘查看 CouchDB 节点的系统日志，如下所示。

### Apache CouchDB 告警

Grafana Cloud 的 Apache CouchDB 集成包含一组 10 条告警规则，用于帮助你监控 Apache CouchDB 部署。这些告警覆盖若干不同领域，例如集群健康、入站请求状态码，以及集群中各 CouchDB 实例内部的复制状态。

下面这些告警是所包含内容的示例，完整清单见 [Apache CouchDB 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-couchdb/?pg=how-to-monitor-an-apache-couchdb-cluster-with-grafana-cloud&plcmt=in-text#alerts)。

**Apache CouchDB Unhealthy Cluster**

这条告警监控布尔指标 `couchdb_couch_replicator_cluster_is_stable`，用它替代通常用来衡量部署是否健康的 `up` 指标。如果观测到 0（不健康）持续超过五分钟，则触发 critical 告警。

**Apache CouchDB High 5xx Response Codes**

这条告警监控 `couchdb_httpd_status_codes` 指标，如果过去五分钟内入站请求中 HTTP 5xx 状态码的占比超过 0%，则告警。

**Apache CouchDB High Request Latency**

这条告警监控 `couchdb_request_time_seconds_sum` 与 `couchdb_request_time_seconds_count` 指标，以判断是否存在高请求延迟，超过 500ms 则告警。

**Apache CouchDB Replicator Jobs Crashing**

这条告警监控 `couchdb_couch_replicator_jobs_crashes_total` 指标，如果过去五分钟内有任何复制任务崩溃上报，则告警。

所有告警阈值都是默认示例，可以按你环境的需求进行配置。

## 今天就开始监控 Apache CouchDB

这些仪表盘与告警能帮你以轻松的方式把 Apache CouchDB 监控跑起来，这也是这套集成的目标。

试试我们的 Apache CouchDB 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道找到我们。

如果你想监控更多环境，请看我们的[解决方案页面](https://grafana.com/solutions/?pg=how-to-monitor-an-apache-couchdb-cluster-with-grafana-cloud&plcmt=in-text)，那里列出了你可以用 Grafana Cloud 可视化与监控的其他工具与平台。在 Grafana Labs，我们秉持[「大帐篷」理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)：在尽可能多的数据源与环境上提供一致的体验，我们也在持续扩展集成以满足社区的需求。

*Grafana Cloud 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度，以及适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 这条告警监控 couchdb_httpd_status_codes 指标，如果过去五分钟内入站请求中 HTTP 5xx 状态码的占比超过 0%，则告警
- 1. 使用 Apache CouchDB 集成需要一个 Grafana Cloud 账号
- 3. 安装 Apache CouchDB Infrastructure Integration，并配置 Grafana Agent 采集它的日志与指标

**行文脉络**

- 如何用 Grafana Cloud 配置 Apache CouchDB 集成
- 开始监控 Apache CouchDB
- 今天就开始监控 Apache CouchDB

*（本段由正文结构与核心要点自动整理。）*
