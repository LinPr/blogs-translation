# 如何用 Grafana Cloud 监控 Snowflake

> 原文标题：How to monitor Snowflake with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-snowflake-with-grafana-cloud/
> 发布日期：2023-05-25

---


## 核心要点

- 另一个告警 SnowflakeWarningHighComputeCreditUsage 会在用量超过限额的 80% 时给出警告
- 1. 使用 Snowflake 集成需要一个 Grafana Cloud 账号
- 3. 安装 Snowflake Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- 它提供了可扩展、安全且高可用的方案，并把存储资源与计算资源分离
- Snowflake 集成使用由开源项目 snowflake-prometheus-exporter 生成的指标，这个项目正是我们为支持该集成而开发的

## 导读

[Snowflake](https://www.snowflake.com/en/) 是一个基于云的数据仓库平台，让组织能够存储、管理与分析海量数据。它提供了可扩展、安全且高可用的方案，并把存储资源与计算资源分离。（全文分 3 个小节展开。）

---

我们已经提供了 [Snowflake 数据源插件](https://grafana.com/docs/plugins/grafana-snowflake-datasource/latest/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)，让你可以在 Grafana 仪表盘上查询并可视化 Snowflake Data Cloud 中的数据。现在我们很高兴地宣布，Snowflake 有了一个[专用集成](https://grafana.com/solutions/snowflake/monitor/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)，用于在 Grafana Cloud 中监控用量与计费。

下面我们来走一遍如何便捷地创建 Grafana Cloud 账号并开始监控你的 Snowflake Data Cloud！

## 如何为 Grafana Cloud 配置 Snowflake 集成

Snowflake 集成使用由开源项目 [snowflake-prometheus-exporter](https://github.com/grafana/snowflake-prometheus-exporter/) 生成的指标，这个项目正是我们为支持该集成而开发的。我们还把它嵌入了 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)，方便你在自己的环境中运行，用单个 agent 与单份配置就开始采集指标。要用 Grafana Cloud 开始监控你的 Snowflake Data Cloud，只需以下几个简单步骤：

1. 使用 Snowflake 集成需要一个 Grafana Cloud 账号。如果你还没有 Grafana Cloud 账号，可以[立即注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，使用左侧导航进入 Connections Console（Home > Connections > Connect data）。
3. 安装 **Snowflake Infrastructure Integration**，并配置 Grafana Agent 从中采集日志与指标。详情请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)文档。关于为本集成配置 Grafana Agent 的细节，请参考[对应文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-snowflake/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：Snowflake 的计费模型是**按 credit 计**：计算（virtual warehouse）消耗 compute credits，云服务层（如元数据、查询优化、无服务器特性）消耗 cloud services credits。因此「监控 Snowflake」的本质其实是**成本可观测性**：哪些 warehouse 在跑、哪些查询被阻塞、本小时烧掉多少 credit。这类指标天然是时序数据，用 Prometheus 采集、用 Grafana 出图非常合适。

## 开始监控 Snowflake

集成安装完成后，你会看到两块预置的 Snowflake 仪表盘，以及一组六个 Snowflake 相关告警，它们会自动安装到你的 Grafana Cloud 账号中。

### Snowflake 概览仪表盘

Snowflake Overview 仪表盘基于嵌入在 Grafana Agent 中的 Snowflake exporter 暴露的指标，给你一个 Snowflake Data Cloud 的高层视图。

在这里你可以一眼看清账号状态，包括 warehouse 活动、存储用量、登录尝试、每小时 credit 用量，以及按 compute credits 与 service credits 拆分的计费明细。

被监控的关键指标如下：

- `snowflake_warehouse_executed_queries`
- `snowflake_warehouse_blocked_queries`
- `snowflake_login_rate`
- `snowflake_failed_login_rate`
- `snowflake_used_compute_credits`
- `snowflake_used_cloud_services_credits`
- `snowflake_warehouse_used_cloud_service_credits`

### Snowflake 数据归属仪表盘

Snowflake Data Ownership 仪表盘专门给你一个关于 Snowflake Data Cloud 中 schema 与表所占用存储的洞察。

被监控的关键指标是：

- `snowflake_table_active_bytes`
- `snowflake_table_time_travel_bytes`
- `snowflake_table_failsafe_bytes`
- `snowflake_table_clone_bytes`

### Snowflake 告警

Grafana Cloud 的 Snowflake 集成包含一组六个告警规则，帮助你监控 Snowflake Data Cloud。下面列出的告警只是其中一部分示例，完整列表见 [Snowflake 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-snowflake/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text#alerts)。

这些告警覆盖三个不同领域，即 Snowflake 自身的可用性、compute 与 service credit 用量、以及登录失败。

**SnowflakeDown**

该告警监控 `snowflake_up` 指标，当 [Snowflake Prometheus Exporter](https://github.com/grafana/snowflake-prometheus-exporter/) 抓取 Snowflake 指标失败时触发。这通常说明 Snowflake 服务中断，或 exporter 配置不正确。

**SnowflakeCriticalHighComputeCreditUsage**

该告警监控 `snowflake_used_compute_credits` 指标，当最近五分钟区间的 compute credit 用量超过默认预算（每小时五个 credit）时触发。另一个告警 **SnowflakeWarningHighComputeCreditUsage** 会在用量超过限额的 80% 时给出警告。

**SnowflakeWarnHighLoginFailures**

该告警监控 `snowflake_failed_login_rate` 指标，当最近五分钟的登录失败率超过 30% 时触发。登录失败可能意味着有人在尝试恶意行为，需要快速响应。

所有告警阈值都是默认示例，可以按你的环境需求进行配置。

下图示意从 Snowflake 到仪表盘/告警的数据链路与两类 credits 的拆分：

```
   Snowflake Data Cloud
   ┌────────────────────────────────┐
   │ ACCOUNT_USAGE / INFORMATION_   │
   │ SCHEMA 视图                    │
   │  · warehouse 活动              │
   │  · 登录记录                    │
   │  · 存储（active/time-travel/   │
   │    failsafe/clone）            │
   └───────────────┬────────────────┘
                   │ 定期拉取
                   ▼
   ┌────────────────────────────────┐
   │ snowflake-prometheus-exporter  │
   │ （内嵌进 Grafana Agent）        │
   └───────────────┬────────────────┘
                   │ remote_write
                   ▼
   ┌───────────────────────────────────────────────────┐
   │ Grafana Cloud                                     │
   │  ┌──────────────────┐  ┌───────────────────────┐ │
   │  │ Overview 仪表盘  │  │ 六个告警规则          │ │
   │  │ · 用量/登录/额度 │  │ · SnowflakeDown       │ │
   │  ├──────────────────┤  │ · Credit 用量（严重/  │ │
   │  │ Data Ownership   │  │   警告）              │ │
   │  │ · 存储按表拆分   │  │ · 登录失败            │ │
   │  └──────────────────┘  └───────────────────────┘ │
   └───────────────────────────────────────────────────┘

   credits 拆分：compute credits（跑查询的 warehouse）
              + cloud services credits（云服务层）
```

两套仪表盘分别回答「我在花多少钱」和「空间被谁占了」，这正是数据平台成本治理的两个基本面。

## 今天就开始监控 Snowflake

这些仪表盘与告警能帮你轻松地把 Snowflake 监控搭起来跑，这正是该集成的目标。

试试我们的 Snowflake 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

如果你想监控更多环境，请看看我们的[解决方案页面](https://grafana.com/solutions/?pg=how-to-monitor-snowflake-with-grafana-cloud&plcmt=in-text)，那里列出了我们能用 Grafana Cloud 帮你可视化与监控的其他工具与平台。在 Grafana Labs，我们秉持[「大帐篷」（big tent）理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)，尽可能在更多数据源与环境之间提供一致的体验，并持续扩展集成以满足社区需求。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 另一个告警 SnowflakeWarningHighComputeCreditUsage 会在用量超过限额的 80% 时给出警告
- 1. 使用 Snowflake 集成需要一个 Grafana Cloud 账号
- 3. 安装 Snowflake Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标

**行文脉络**

- 如何为 Grafana Cloud 配置 Snowflake 集成
- 开始监控 Snowflake
- 今天就开始监控 Snowflake

*（本段由正文结构与核心要点自动整理。）*
