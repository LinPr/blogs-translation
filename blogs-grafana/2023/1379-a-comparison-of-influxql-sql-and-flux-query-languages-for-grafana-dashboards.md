# 用于 Grafana dashboard 的 InfluxQL、SQL 与 Flux 查询语言对比

> 原文标题：A comparison of InfluxQL, SQL, and Flux query languages for Grafana dashboards
> 原文链接：https://grafana.com/blog/a-comparison-of-influxql-sql-and-flux-query-languages-for-grafana-dashboards/
> 发布日期：2023-12-30

---


## 核心要点

- Flux：这是一种开源函数式数据脚本语言，用于对数据进行查询、分析与响应。Flux 在标准库中提供了近 400 个函数，可检索、转换、处理并输出数据
- 这包括 13 个独立地理区域的逐小时用电需求、发电量与交换电量数据，其中发电数据还进一步细分为 8 种不同的燃料类型，例如太阳能、风能或水电
- 例如，如下所示，2023 年 8 月 23 日 19:00，13 个区域各有 3 个值被摄入 —— 也就是每小时摄入 39 条读数
- 2.0-2.7 OSS 或 Cloud（已不再向新订阅者提供）
- 3.0 Cloud（据说对 OSS 版本的支持即将推出）

## 导读

*Grant Pinkos 在密歇根州底特律附近经营两家企业。他热爱工业 IoT、Industry 4.0、吉他独奏和博美犬，拥有工程学学士学位与 MBA。Grant 是* *[Grafana Champion](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)* *，在社区讨论中* *[非常活跃](https://community.grafana.com/u/grant2/summary?pg=blog&plcmt=body-txt)* *。他也曾在* *[GrafanaCON](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=blog&plcmt=body-txt)* *上演讲，并撰写过* *[一篇教程](https://grafana.com/tutorials/create-alerts-from-flux-queries/?pg=blog&plcmt=body-txt)**。*（全文分 3 个小节展开。）

---

InfluxDB 是一个开源数据库，针对时序数据（例如物理传感器数据、网络与服务器指标、金融与交易数据）的快速、高可用存储与检索做了优化。Grafana 是 InfluxDB 的首选可视化工具，它把这些原始数据变成醒目的图表与 dashboard，为数据提供有价值的洞察，让数据分析与告警变得轻松。

InfluxDB 与 Grafana 组合在一起，是数据管理与可视化方面的强大搭档 —— 能让你的可观测性水平更上一层楼。

不过在开始之前，把数据存在 InfluxDB 里的 Grafana 用户需要从三种可能的查询语言中选择一种：

- **InfluxQL**：这是一种类 SQL 的查询语言，用于与 InfluxDB 交互。它刻意让来自其他 SQL 或类 SQL 环境的人感到熟悉，同时也针对时序数据的存储与分析提供了专门特性。
- **SQL**：随着 [InfluxDB 3.0](https://www.influxdata.com/products/influxdb-overview/) 的发布，InfluxData（InfluxDB 背后的公司）推出了一个[名为 FlightSQL 的新 Grafana 插件](https://grafana.com/grafana/plugins/influxdata-flightsql-datasource/?pg=blog&plcmt=body-txt)。这个插件通过让查询走 FlightSQL API，使你能够用 SQL 查询并可视化数据。未来，Grafana 将原生[支持基于 SQL 的查询](https://github.com/grafana/grafana/issues/72169) InfluxDB，从而轻松连接 InfluxDB 3.0 系统并简化查询编辑流程。
- **Flux**：这是一种开源函数式数据脚本语言，用于对数据进行查询、分析与响应。Flux 在标准库中提供了近 400 个函数，可检索、转换、处理并输出数据。

本文会梳理在这三种查询语言之间做选择时的首要考虑点，然后展示一些用这些语言创建的 Grafana dashboard 示例。

## InfluxQL vs. SQL vs. Flux 对比

适合你的查询语言取决于你所运行的 InfluxDB OSS 或 InfluxDB Cloud 版本、你对 SQL 的熟悉程度，以及你的需求复杂度。

下表总结了截至 2023 年 12 月，InfluxQL、SQL 和 Flux 对 Grafana 与 InfluxDB 用户的主要优缺点。

InfluxQL

SQL

Flux

优点

功能强大的语言，可对时序数据执行各种查询，包括选择与过滤数据、聚合数据，以及对数据做数学运算。

相对容易学习，尤其对已经熟悉 SQL 的人来说。

提供强大的数据分析与汇总工具。聚合函数、GROUP BY 和 HAVING 子句让用户能执行复杂分析，并从大型数据集生成有意义的报表。

被各类关系型数据库管理系统广泛采用与支持，让用户可以跨不同数据库系统复用 SQL 技能。

语法相对简单直接，初学者和有经验的开发者都容易上手。

包含一些 InfluxQL 不具备的特性，包括对用户自定义函数的支持，可用于自定义数据变换或复杂计算。聚合能力也比 InfluxQL 更强，例如支持窗口聚合与滚动聚合。

支持从多个数据源查询并关联数据，包括其他时序数据库和关系型数据库。

缺点

缺少 Flux 或 SQL 提供的数百个可定制函数，但 InfluxData 重新给予的关注应会让 InfluxQL 未来处境不错。

使用名为 FlightSQL 的新 Grafana 插件时不支持模板变量。

学习曲线可能较陡。2023 年被 InfluxData 置入「维护模式」，但正通过 FluxPipe 继续延续。

与 InfluxDB 版本的兼容性

所有 Cloud 与 OSS 版本

3.0 Cloud（据说对 OSS 版本的支持即将推出）

2.0-2.7 OSS 或 Cloud（已不再向新订阅者提供）

## 面向 InfluxDB 的 Grafana dashboard

无论你选择哪种查询语言，都可以在 Grafana 中以 InfluxDB 作为数据源，创建引人入胜且实用的 dashboard。

[play.grafana.org](https://play.grafana.org/d/000000012/grafana-play-home?orgId=1) 上有几组 InfluxDB dashboard，展示了如何用上面列出的不同查询语言得到相同的结果。这些可交互示例演示了：

- 多种可视化，包括 time series、柱状图、饼图、stat panel 和表格。
- 常用函数，包括按日/周/月聚合，以及创建一个展示 top 事件及其发生日期的列表。
- 模板变量的使用 —— 根据选中的值动态改变 panel。
- Grafana [transformations](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)，用于整理从查询得到的数据并使其更直观。

这些 dashboard 使用美国本土 48 州的电力数据，由 [eia.gov](https://www.eia.gov/electricity/gridmonitor/dashboard/electric_overview/US48/US48) 每小时发布。这包括 13 个独立地理区域的逐小时用电需求、发电量与交换电量数据，其中发电数据还进一步细分为 8 种不同的燃料类型，例如太阳能、风能或水电。

逐小时数据值带有 tag 名 **type**，用于描述该值属于 demand、net generation 还是 total interchange；tag 名 **region** 则描述这些值对应哪个区域。例如，如下所示，2023 年 8 月 23 日 19:00，13 个区域各有 3 个值被摄入 —— 也就是每小时摄入 39 条读数。

|  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- |
|  | **Time** | **Value** | **Measurement** | **Region** | **Type** |  |
| 1 | 2023-08-23T19:00:00Z | 35921 | ElectricPowerOperations | California | Demand |  |
| 2 | 2023-08-23T19:00:00Z | 32005 | ElectricPowerOperations | California | Net generation |  |
| 3 | 2023-08-23T19:00:00Z | -1824 | ElectricPowerOperations | California | Total interchange |  |
| 4 | 2023-08-23T19:00:00Z | 35607 | ElectricPowerOperations | Carolinas | Demand |  |
| 5 | 2023-08-23T19:00:00Z | 35789 | ElectricPowerOperations | Carolinas | Net generation |  |
| 6 | 2023-08-23T19:00:00Z | 179 | ElectricPowerOperations | Carolinas | Total interchange |  |
| … | … | … | … | … | … |  |
| 37 | 2023-08-23T19:00:00Z | 78786 | ElectricPowerOperations | Texas | Demand |  |
| 38 | 2023-08-23T19:00:00Z | 78286 | ElectricPowerOperations | Texas | Net generation |  |
| 39 | 2023-08-23T19:00:00Z | -499 | ElectricPowerOperations | Texas | Total interchange |  |

在 dashboard「[Bar Charts and Time Series using Mixed InfluxDB queries](https://play.grafana.org/goto/he1A0nDIg?orgId=1)」中，Florida 与 New York 区域的用电需求以逐小时 time series panel 和按日聚合（sum）柱状图的形式展示，三种 InfluxDB 查询方式都有使用。Flux 与 SQL 还有 bar gauge panel，展示一天中每个小时的平均需求（把通过时间选择器纳入查询的所有数据聚合起来）。

%3Aquality(90)%2F&w=3840&q=75)

在 dashboard「[Time Series and Pie Charts using Mixed InfluxDB queries](https://play.grafana.org/goto/4CPb0nvSR?orgId=1)」中，California 区域由水电、风电与核电产生的电力以逐小时 time series panel 和聚合（sum）饼图的形式展示（与所选时间窗口联动），三种 InfluxDB 查询方式都有使用：

%3Aquality(90)%2F&w=3840&q=75)

沿着每个页面顶部的链接，还能找到专门针对 InfluxQL、Flux 或 SQL 的其他 dashboard。

在你浏览这些 dashboard 时，以下是每种查询方式中值得注意的一些点：

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
|  | **InfluxQL** | **SQL** | **Flux** |  |
| **让查询时间范围与 Grafana 时间选择器对齐的语法** | `WHERE $timeFilter` | `WHERE $__timeRange(time)` | `> range(start: v.timeRangeStart, stop: v.timeRangeStop)` |  |
| **模板变量语法（允许多选）** | `WHERE ("region"::tag =~ /^$region$/)` | `WHERE "region" IN (${region})` | `> filter(fn: (r) => r["region"] =~ /^${region:regex}$/ )` |  |
| **有用的 Grafana transformations** | 创建某些自定义表格或列表需要 **Series to rows** | 某些 time series 图需要 **Partition by values** | 饼图需要 **Labels to fields** |  |
| **时序数据的聚合** | 目前只能做基础聚合（天、周） | 通过 `date_Bin` 函数聚合，轻松按天、周、月或年聚合、汇总或比较数据 | 轻松按天、周、月或年聚合、汇总或比较数据，同时可排除/包含特定小时、星期几、节假日等 |  |

## 使用 InfluxDB 与 Grafana 的更多资源

在可观测性领域，InfluxDB 与 Grafana 是强大的组合 —— 无论你选择哪种查询语言。

想进一步了解如何把 Grafana 与 InfluxDB 一起使用，可以看 Grafana Labs 的[技术文档](https://grafana.com/docs/grafana/latest/datasources/influxdb/?pg=blog&plcmt=body-txt)，以及这份分步[入门指南](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-influxdb/?pg=blog&plcmt=body-txt)。此外，你还可以跟着[这篇教程](https://grafana.com/tutorials/create-alerts-from-flux-queries/?pg=blog&plcmt=body-txt)学习如何用 InfluxDB 和 Flux 查询语言创建 Grafana 告警。

下图把同一份「取 Florida 与 New York 逐小时用电需求」的意图，在三种查询语言下的写法并列摆出来：

```
  ┌──────────────────┬──────────────────────┬──────────────────────┐
  │     InfluxQL     │         SQL          │         Flux         │
  ├──────────────────┼──────────────────────┼──────────────────────┤
  │ 时间对齐          │ 时间对齐              │ 时间对齐              │
  │ WHERE $timeFilter│ WHERE $__timeRange   │ range(start: v.time  │
  │                  │       (time)         │ RangeStart, stop:    │
  │                  │                      │ v.timeRangeStop)     │
  ├──────────────────┼──────────────────────┼──────────────────────┤
  │ 模板变量          │ 模板变量              │ 模板变量              │
  │ "region"::tag    │ "region" IN          │ filter(fn: (r) =>    │
  │  =~ /^$region$/  │  (${region})         │ r["region"] =~       │
  │                  │                      │ /^${region:regex}$/) │
  ├──────────────────┼──────────────────────┼──────────────────────┤
  │ 方言本质          │ 关系代数 + 标签正则   │ 函数式管道            │
  │ 字符串拼装查询    │ 标准 SQL 解析         │ 声明式数据流          │
  └──────────────────┴──────────────────────┴──────────────────────┘
```

三者能力高度重叠，真正的选择依据往往落在「你跑的是哪个 InfluxDB 版本」和「团队是否已经熟悉 SQL」这两点上。

> 💡 **译注**：文中三种语言共同的痛点是**时间范围如何与 Grafana 的时间选择器联动**：Grafana 会在发查询前把 `$timeFilter`、`$__timeRange(time)` 这类宏替换成具体时间条件，而 Flux 因为自带 `range()` 函数，是把这个区间作为数据流的第一段来处理。这也解释了为什么 InfluxQL/SQL 的时间条件写在 `WHERE` 里，而 Flux 写成独立的 `> range(...)` —— 它本质上是管道的一环。另外注意 Flux 已于 2023 年被 InfluxData 置入维护模式，新建项目应优先考虑 SQL 或 InfluxQL。

---

## 总结

**关键结论**

- Flux：这是一种开源函数式数据脚本语言，用于对数据进行查询、分析与响应。Flux 在标准库中提供了近 400 个函数，可检索、转换、处理并输出数据
- 这包括 13 个独立地理区域的逐小时用电需求、发电量与交换电量数据，其中发电数据还进一步细分为 8 种不同的燃料类型，例如太阳能、风能或水电
- 例如，如下所示，2023 年 8 月 23 日 19:00，13 个区域各有 3 个值被摄入 —— 也就是每小时摄入 39 条读数

**行文脉络**

- InfluxQL vs. SQL vs. Flux 对比
- 面向 InfluxDB 的 Grafana dashboard
- 使用 InfluxDB 与 Grafana 的更多资源

*（本段由正文结构与核心要点自动整理。）*
