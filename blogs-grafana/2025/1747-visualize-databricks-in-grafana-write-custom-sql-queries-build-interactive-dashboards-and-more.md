# 在 Grafana 中可视化 Databricks：编写自定义 SQL 查询、构建交互式 dashboard 等

> 原文标题：Visualize Databricks in Grafana: write custom SQL queries, build interactive dashboards, and more
> 原文链接：https://grafana.com/blog/visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more/
> 发布日期：2025-05-14

---


## 核心要点

- Grafana Labs 很高兴成为 Databricks Data + AI Summit 的赞助商，该大会将于 6 月 9–12 日在旧金山举行
- 欢迎到 E202 展位找我们，了解新的可观测性特性、观看关于控制成本/最大化价值的演示，并听我们讲讲如何引入 AI/ML 来增强你的可观测性实践
- SQL 编辑器：格式化并对 SQL 语句做语法着色，支持自动补全
- 时间序列支持：在查询中包含 datetime 类型字段即可可视化时间序列数据。该字段会被用作时间戳
- 宏（Macros）：使用 Grafana 宏（例如 $__timeFilter 或 $__interval_long）来简化基于时间的查询

## 导读

作为 Grafana Labs"大帐篷"（big tent）理念的一部分，我们认为你应当能够深入挖掘自己的数据、找到有意义的洞察——无论这些数据存放在哪里。（全文分 4 个小节展开。）

---

对许多用户来说，这些数据就在 Databricks 里——这是一个开放式分析平台，用于大规模构建、部署、共享与维护企业级数据、分析与 AI 解决方案。

本文中，我们将细看如何用 Grafana 的 [Databricks Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-databricks-datasource/?pg=blog&plcmt=body-txt)快速、轻松地在 Grafana dashboard 里可视化你的 Databricks 数据。你还可以通过下面的 YouTube 视频进一步了解该数据源并观看演示。

## Grafana Enterprise 数据源速览

Grafana Enterprise 数据源让你可以从 Grafana 内部连接外部系统与流行的专有平台，从而用你熟悉并喜爱的 Grafana dashboard 来可视化来自各种来源的数据。虽然许多 Grafana 数据源由我们的合作伙伴或社区成员构建，但 Enterprise 数据源由 Grafana Labs 构建与维护，且仅在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 以及所有 [Grafana Cloud 版本](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)中可用，包括我们慷慨的 [Cloud 免费版](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

Databricks 是我们当前目录中 30 多个 Enterprise 数据源之一，与 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt) 并列。

想进一步了解 Grafana Enterprise 数据源，请看我们[近期关于 Enterprise 数据源的指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)。

## 为什么要在 Grafana 中可视化 Databricks

用 [Databricks Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-databricks-datasource/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)，你可以轻松地在 Grafana Enterprise 或 Grafana Cloud 中查询并可视化 Databricks 数据。例如，你可以编写自定义 SQL 查询来访问 Databricks 的系统指标与账单数据，然后直接在 Grafana dashboard 里跟踪计算用量与成本这类信息。

Databricks 数据源的其它关键特性包括：

- **SQL 编辑器**：格式化并对 SQL 语句做语法着色，支持自动补全。
- **时间序列支持**：在查询中包含 datetime 类型字段即可可视化时间序列数据。该字段会被用作时间戳。
- **宏（Macros）**：使用 [Grafana 宏](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/query/macros/?pg=blog&plcmt=body-txt)（例如 `$__timeFilter` 或 `$__interval_long`）来简化基于时间的查询。
- **变量与模板**：把 [Grafana 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)集成进 Databricks 查询，让你的 dashboard 更具交互性与动态性。

我们一直在为 Databricks 数据源添加新特性，让它更好用。近期更新包括一个能感知 schema 的 [SQL 查询构建器](https://grafana.com/docs/grafana-cloud/whats-new/2024-02-06-databricks-sql-query-builder/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)，帮你更快地构造查询；以及对 [Azure On-behalf-of 鉴权](https://grafana.com/docs/grafana-cloud/whats-new/2024-08-13-databricks-azure-on-behalf-of-authentication/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)的支持——当你需要同时向 Azure Databricks 与其它 Azure 资源做身份验证时，推荐采用这种方式。

## Grafana Labs 在 Databricks Data + AI Summit

Grafana Labs 很高兴成为 [Databricks Data + AI Summit](https://www.databricks.com/dataaisummit?scid=701Vp000004h4bmIAA&utm_medium=paid+search&utm_source=google&utm_campaign=21064981634&utm_adgroup=163173395887&utm_content=summit&utm_offer=dataaisummit&utm_ad=736551511155&utm_term=databricks%20summit&gad_source=1&gad_campaignid=21064981634&gbraid=0AAAAABYBeAh9m6dexJMpwYXEz7Br2ruOJ&gclid=CjwKCAjwuIbBBhBvEiwAsNypvc4FMAd6cz2RkTvW68vGQN9MwgWaGN6Ki4L4HOpvHWWk_kK56jnueRoCJXMQAvD_BwE) 的赞助商，该大会将于 6 月 9–12 日在旧金山举行。

欢迎[到 **E202 展位**](https://grafana.com/events/databricks-data-ai-summit/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)找我们，了解新的可观测性特性、观看关于控制成本/最大化价值的演示，并听我们讲讲如何引入 AI/ML 来增强你的可观测性实践。你还能了解开源可观测性的最新特性、结识产品背后的技术专家，当然，还能拿点周边。

## 了解更多

想进一步了解 Databricks Enterprise 数据源，请查看我们的[技术文档](https://grafana.com/docs/plugins/grafana-databricks-datasource/latest/?pg=blog&plcmt=body-txt)。我们还有若干资源可供你总体了解 Grafana Enterprise 数据源，包括[文档](https://grafana.com/docs/plugins/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)、[插件目录](https://grafana.com/grafana/plugins/all-plugins/?enterprise=1&pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)以及[这场网络研讨会](https://grafana.com/go/webinar/grafana-plugins-overview-and-demo/?pg=visualize-databricks-in-grafana-write-custom-sql-queries-build-interactive-dashboards-and-more&plcmt=in-text)。

*上手我们 Enterprise 数据源插件最简单的方式是在 *[*Grafana Cloud*](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* 中。我们提供慷慨的永久免费额度，包含 3 个活跃用户的 Enterprise 数据源访问权限。如果你还没注册，*[*今天就免费注册吧！*](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)

---

下图示意 Databricks 数据源在 Grafana 查询路径中的位置：

```
                Grafana（Enterprise / Cloud）
 ┌──────────────────────────────────────────────────────────┐
 │  Dashboard                                               │
 │  ┌────────────────┐   ┌──────────────────────────────┐   │
 │  │ 变量 $job / $env│──▶│ Panel                        │   │
 │  └────────────────┘   │  查询编辑器（SQL）           │   │
 │                       │  宏 $__timeFilter            │   │
 │                       └──────────┬───────────────────┘   │
 └──────────────────────────────────┼───────────────────────┘
                                    │ Databricks 数据源插件
                                    ▼
 ┌──────────────────────────────────────────────────────────┐
 │  Databricks workspace                                    │
 │   SQL warehouse / cluster                                │
 │    ├─ system tables（计算用量、账单）                    │
 │    ├─ 业务表                                             │
 │    └─ 返回 datetime 字段 → 时间序列面板                  │
 └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**Enterprise 数据源 ≠ 社区插件**，这是本文最容易被忽略的前提。社区插件（比如 Infinity、各类 API 插件）人人可用；Enterprise 数据源由 Grafana Labs 自己维护，只在 Grafana Enterprise 和 Grafana Cloud 里可用。Cloud 免费版给 3 个活跃用户的额度，所以"试试看"是免费的，但落地到自建 OSS 环境就不行了。

> 💡 **译注**：要让面板画成时间序列图，查询结果里**必须有一个 datetime 类型字段**——插件会把这一列当作时间轴。这是 SQL 类数据源的通用约定：你返回的是一张表，Grafana 靠字段类型猜哪列是时间、哪列是数值。只返回数值列的话，只能画成表格或统计值，不会是折线。

> 💡 **译注**：`$__timeFilter`、`$__interval_long` 这类宏在查询发往 Databricks 前会被**替换成真实的时间条件**，例如 `WHERE ts BETWEEN '2025-05-01' AND '2025-05-02'`。好处是 dashboard 右上角的时间选择器一改，SQL 就自动跟着变；如果手写死时间范围，那 dashboard 就成了快照，失去交互性。

---

## 总结

**关键结论**

- Grafana Labs 很高兴成为 Databricks Data + AI Summit 的赞助商，该大会将于 6 月 9–12 日在旧金山举行
- 欢迎到 E202 展位找我们，了解新的可观测性特性、观看关于控制成本/最大化价值的演示，并听我们讲讲如何引入 AI/ML 来增强你的可观测性实践
- SQL 编辑器：格式化并对 SQL 语句做语法着色，支持自动补全

**行文脉络**

- Grafana Enterprise 数据源速览
- 为什么要在 Grafana 中可视化 Databricks
- Grafana Labs 在 Databricks Data + AI Summit
- 了解更多

*（本段由正文结构与核心要点自动整理。）*
