# 用 Grafana 可视化 Sumo Logic 的指标与日志：Sumo Logic Enterprise 插件介绍

> 原文标题：Visualize Sumo Logic metrics and logs with Grafana: Introducing the Sumo Logic Enterprise plugin
> 原文链接：https://grafana.com/blog/visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin/
> 发布日期：2024-02-02

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 如前所述，Sumo Logic Enterprise 插件支持注解，我们来看看如何在一块 Grafana 仪表盘中实现这个功能
- 指标与监控： Sumo Logic 支持指标数据的采集与分析，帮助组织监控应用与基础设施的性能
- 现在你可以轻松把 Sumo Logic 接入你的 Grafana 实例，并在同一块统一的 Grafana 仪表盘中，把日志数据与来自所有数据源的遥测数据关联起来
- Grafana 还提供注解（annotation）与告警能力，让用户能基于指标与日志数据设置告警，从而在检测到某些条件或模式时及时通知

## 导读

我们非常高兴地宣布 Grafana 生态中新增一个强大的 Enterprise 插件：[面向 Grafana 的 Sumo Logic Enterprise 数据源插件](https://grafana.com/solutions/sumo-logic/visualize/?pg=blog&plcmt=body-txt)。现在你可以轻松把 Sumo Logic 接入你的 Grafana 实例，并在同一块统一的 Grafana 仪表盘中，把日志数据与来自所有数据源的遥测数据关联起来。（全文分 4 个小节展开。）

---

Sumo Logic 是我们 20 多个 Enterprise 插件目录中的最新一员，该目录还包括 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)、[Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)、[New Relic](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)、[Wavefront](https://grafana.com/solutions/wavefront/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。所有 Enterprise 插件都在 Grafana Enterprise 以及 Grafana Cloud 各档（包括我们慷慨的永久免费档）中提供 —— 这是我们[在 GrafanaCON 2023 上宣布的更新](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin&plcmt=in-text#more-features-added-to-grafana-clouds-free-tier)。（如果你还没有 Grafana Cloud 账号，可以[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

Sumo Logic Enterprise 插件的设计以简单为先。只需点几下配置好数据源，你就能在 Grafana 中探索并可视化 Sumo Logic 的日志与指标。Grafana 还提供注解（annotation）与告警能力，让用户能基于指标与日志数据设置告警，从而在检测到某些条件或模式时及时通知。

借助 Sumo Logic Enterprise 插件，你还能把日志数据与其他数据源的遥测数据统一起来，获得系统整体健康状况与性能的中心化视图。

「为现代云原生应用维持恰当的可观测性正变得日益复杂，各组织都面临在行星级规模上交付无缝用户体验的挑战。对于那些需要统一组织内多个可观测性工具或数据湖遥测数据的团队，尤其如此，」Sumo Logic 技术联盟高级总监 Drew Horn 说。「我们一直与 Grafana Labs 团队紧密合作，也很高兴推出 Sumo Logic Enterprise 插件，帮助这些团队让数据民主化、获取高度上下文化的实时洞察，并最终简化其应用排障流程。」

> ## 什么是 Sumo Logic？
>
> [Sumo Logic](https://www.sumologic.com/) 是一个基于云的日志管理与分析平台，帮助组织从机器生成的数据中采集、分析并提炼洞察。这些数据包括日志、指标，以及应用、基础设施与安全系统产生的其他类型数据。Sumo Logic 旨在为组织的技术栈提供实时可见性，帮助用户监控、排障并保护其系统。Sumo Logic 在实时日志监控方面同样出色，使问题一发生就更容易被发现和响应。它支持从各类环境（包括云服务、应用与基础设施）聚合日志。

## 为什么用面向 Grafana 的 Sumo Logic Enterprise 插件？

Sumo Logic Enterprise 插件具备我们现有 20 多个 Grafana Enterprise 插件的主要功能，包括变量、复杂注解、告警、访问控制与权限。

通过 Sumo Logic API，面向 Grafana 的 Sumo Logic Enterprise 插件让用户能查询并可视化指标与日志数据，以帮助：

- **日志管理：** Sumo Logic 让用户能从多种来源采集、索引并分析日志数据，为日志管理提供中心化平台。现在你可以同时获取日志列表与直方图分桶（histogram buckets），从而更好地洞察系统的行为、性能与安全状况。
- **指标与监控：** Sumo Logic 支持指标数据的采集与分析，帮助组织监控应用与基础设施的性能。

随后你可以轻松构建动态的 Grafana 仪表盘，比如下面这块监控系统状态的示例仪表盘。

## 如何把 Sumo Logic 与 Grafana 配起来

配置 Sumo Logic Enterprise 插件简单直接。先到你的 Sumo Logic 面板，创建一个新的 Access Key 与 Access ID 组合。（更多信息可参考 [Sumo 官方的 Access Key 教程](https://help.sumologic.com/docs/manage/security/access-keys/)。）记得安全地复制并保存这些 key，因为它们能访问你的 Sumo Logic 账号。

%3Aquality(90)%2F&w=3840&q=75)

key 准备好之后，你需要下载并安装面向 Grafana 的 Sumo Logic Enterprise [插件](https://grafana.com/grafana/plugins/grafana-sumologic-datasource/?pg=blog&plcmt=body-txt&tab=installation)。（关于如何安装插件，请参见我们的[数据源插件文档](https://grafana.com/docs/grafana/latest/administration/plugin-management/?pg=visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin&plcmt=in-text#data-source-plugins)。）

插件装好后，进入 **Connections > Data sources > Add data source** 把 Sumo 配置为数据源。选择 `SumoLogic`，在配置页从下拉框中选择你的 API 区域（Sumo Logic 文档会帮你确认[该用哪个端点](https://help.sumologic.com/docs/api/getting-started/#which-endpoint-should-i-should-use)），然后填入认证凭据，也就是上一步生成的 Sumo Logic Access Key 与 AccessID。

所有字段填好后，点 **Save & test** 测试新数据源；连接成功后应显示相应提示信息。

%3Aquality(90)%2F&w=3840&q=75)

下图把整条配置与查询链路画出来：

```
   Sumo Logic 侧                    Grafana 侧
  ┌──────────────────┐          ┌────────────────────────────┐
  │ Access ID        │          │ Connections > Data sources  │
  │ Access Key  ─────┼──凭据───▶│  → Add data source         │
  │ API 区域(endpoint)│          │  → 选 SumoLogic            │
  └────────┬─────────┘          │  → 填区域 + 凭据            │
           │                    │  → Save & test             │
           │                    └──────────────┬─────────────┘
           │                                   │
           │   Sumo Logic API (按区域的端点)     │
           ▼                                   ▼
  ┌───────────────────────────────────────────────────────────┐
  │  Grafana 面板                                              │
  │   ├── Metrics 查询 → 时序图                                │
  │   ├── Logs 查询（列表 + histogram buckets）                │
  │   └── Annotations（事件打点到时序图）+ Alerting（告警规则） │
  └──────────────────────────┬────────────────────────────────┘
                             ▼
              与其他数据源的遥测在同一块仪表盘上关联
```

注意端点是根据账号所在区域选的 —— 选错区域不会报「区域错误」，只会表现为认证或查询失败，这是最容易卡住的一步。

## 如何在 Grafana 中为 Sumo Logic 数据使用注解

如前所述，Sumo Logic Enterprise 插件支持[注解](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)，我们来看看如何在一块 Grafana 仪表盘中实现这个功能。只要有相关事件发生，注解图层就会在时序图上叠加可视化标记，并附带事件描述、事件标签等重要上下文。我们来试着把它加到一块新面板上。

首先创建一块面板，让它帮我们取一些 Sumo Logic 指标数据。

%3Aquality(90)%2F&w=3840&q=75)

图形满意后，进入 **Dashboard Settings > Annotations** 并添加一个 **New query**。我们将查询 Sumo Logic 日志数据，搜索系统中发生过的错误事件，并把它们画到指标直方图上。

%3Aquality(90)%2F&w=3840&q=75)

注意注解配置里的 **Enabled** 开关是勾选状态。这样我们就能在仪表盘上使用这个新建的注解。现在点 **Apply** 保存，回到仪表盘看结果。

%3Aquality(90)%2F&w=3840&q=75)

瞧！现在我们就能在每次发生错误时画出对应的标记线了。

为了将来能主动发现此类事件，我们可以使用另一项受支持的功能 —— [告警](https://grafana.com/docs/grafana/latest/alerting/?pg=visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin&plcmt=in-text)，为我们的面板配置告警。

## 进一步了解 Sumo Logic 与 Grafana

Sumo Logic Enterprise 插件由 Grafana Labs 全面支持，面向所有 Grafana Enterprise 与 Grafana Cloud 用户开放，包括永久免费档用户。想了解更多，请查阅我们的 [Sumo Logic 数据源插件文档](https://grafana.com/docs/plugins/grafana-sumologic-datasource/latest/?pg=blog&plcmt=body-txt)。你也可以[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=SumoLogic&pg=blog&plcmt=body-txt)获取更多信息。

我们希望你能为这个新数据源找到许多用例。一如既往，我们期待在社区论坛与 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin&plcmt=in-text) 中听到你的反馈。

> 💡 **译注**：Grafana 的 `annotation`（注解）与日志本身不是一回事，值得区分清楚：日志是数据，注解是把「某个时间点发生过某件事」画到任意时序图上的一个标记层。文中的做法是用 Sumo Logic 的日志查询作为注解的来源 —— 一旦某条错误日志命中，就在指标曲线上打一根竖线。这样你可以直接把「延迟抖动」和「当时的报错」在同一个时间轴上对齐，而不必在两个面板之间来回对时间。它的局限是标记数量有限，不适合用来展示高频事件。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等一切最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 如前所述，Sumo Logic Enterprise 插件支持注解，我们来看看如何在一块 Grafana 仪表盘中实现这个功能
- 指标与监控： Sumo Logic 支持指标数据的采集与分析，帮助组织监控应用与基础设施的性能

**行文脉络**

- 为什么用面向 Grafana 的 Sumo Logic Enterprise 插件？
- 如何把 Sumo Logic 与 Grafana 配起来
- 如何在 Grafana 中为 Sumo Logic 数据使用注解
- 进一步了解 Sumo Logic 与 Grafana

*（本段由正文结构与核心要点自动整理。）*
