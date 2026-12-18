# Grafana v7.1 发布：InfluxDB 与 Elasticsearch 数据源新功能、表格面板转换，以及更多

> 原文标题：Grafana v7.1 released: New features for InfluxDB and Elasticsearch data sources, table panel transformations, and more
> 原文链接：https://grafana.com/blog/grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more/
> 发布日期：2020-07-18

---

## 核心要点

- v7.1 建立在 7.0 的大改之上，没有新的面板类型或架构变更，重心是把 7.0 的欠账补齐：新表格面板通过 merge on time 转换 + ad hoc filtering 达到与老表格面板的功能对等。
- InfluxDB 数据源同时支持 InfluxQL 与 Flux 两种查询语言，并支持 InfluxDB 2.0 beta（Flux 需要 InfluxDB 1.8+）。
- Explore 移除了查询模式选择器：面对 Loki、Elasticsearch 这类既能返回日志又能返回指标的混合数据源，由 Explore 自动判断返回类型并选择可视化。
- Query history 支持全文搜索查询语句与注释，配合时间过滤和数据源过滤才真正好用。
- Elasticsearch 新增内部链接能力：日志里的字段值（例如 `traceID`）可以点出去跳到另一个数据源，比如 Jaeger 里的 trace。
- 企业版新增两项：配置文件与 provisioning 文件中的密钥可由 HashiCorp Vault 托管；报表支持按月调度（1–31 日或「最后一天」）。其余改动包括 app 插件 provisioning、Azure Monitor 全服务多维度、时间范围选择器直接选时区、Stat 面板新增 Text mode。

## 导读

这篇是 Grafana 7.1 稳定版的发布说明，回答的是「已经上了 7.0，要不要立刻升到 7.1」。结论是：如果你的仪表盘里还有旧版表格面板没迁完，7.1 是必须升的一版——merge on time 转换补上了新表格面板最后的能力缺口；如果你重度使用 Explore 做日志与指标混查，移除查询模式选择器会直接减少一次手动选择。读完你会清楚 7.1 里哪些功能对你有效、哪些只在企业版可用，以及升级前需要留意 Flux 对 InfluxDB 版本的要求。

---

7.1 稳定版建立在 Grafana 7.0 的重大进展之上。

[获取 7.1](https://grafana.com/get/?utm_source=blog&utm_campaign=v71)

想上手 Grafana？看[这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面与配置的演示。

## 亮点

以下是 Grafana 7.1 中我们感到兴奋的一些功能：

- **Influx/Flux：** InfluxDB 数据源支持 Flux 查询语言（适用于 InfluxDB 1.8+），并支持 InfluxDB 2.0 beta。
- **表格面板：** 7.0 引入的新表格面板通过加入 merge on time 转换与 ad hoc filtering，达到了与旧表格面板的功能对等。
- **Explore：** Explore 中的查询模式选择器被移除。使用同时支持指标与日志的数据源（如 Loki 或 Elasticsearch）时，不再需要手动在两种模式之间选择。
- **Explore：** 查询历史支持搜索，可以搜索查询语句与注释。
- **Explore/Elasticsearch：** Elasticsearch 新增内部链接功能，可以从日志链接到其它数据源。
- **插件：** 支持对 app 插件做 provisioning。
- **企业版：** 支持用 HashiCorp Vault 管理 Grafana 配置文件中的密钥，方便 provisioning。
- **企业版：** 报表支持按月调度。
- **Azure Monitor 数据源：** 所有服务均支持多维度。
- **Google Cloud Monitoring 数据源：** 支持从 Grafana 面板深链到 Google Cloud Console 的 Metrics Explorer。
- **时间范围选择器：** 增加时区选择能力。
- **Stat 面板：** 新增文本模式。

## Influx 数据源

InfluxDB 数据源现在[同时支持 InfluxQL 与 Flux 查询语言](https://www.influxdata.com/blog/how-grafana-dashboard-influxdb-flux-influxql/)，并且支持 InfluxDB 2.0 beta。

> 💡 **译注**：Flux 和 InfluxQL 不是同一套语言的两个语法糖，而是两代查询引擎：InfluxQL 走的是类 SQL 的解析路径，Flux 是管道式的函数式语言（`from() |> range() |> filter()`），只有 1.8 起的存储层才支持。这就是为什么 7.1 里 Flux 的可用性被绑定在 InfluxDB 1.8+ 上——Grafana 只是把查询串发过去，能不能执行由服务端决定。选型上要留意：同一个面板里两种语言的查询可以共存，但函数与聚合语义不通用，混用会让告警规则难以复用。

## 表格面板功能对等

7.0 引入的新表格面板缺少旧表格面板的几项功能。本次发布引入了新的 merge on time 转换，它允许你把多个时序结果或表格结果合并起来，从而在新表格面板里可视化多条 series。这项功能加上 ad hoc filtering，使新表格面板与旧表格面板在功能上达到对等。对 7.0 用户来说，这本身就是立刻升级的充分理由！

## Explore 中的统一查询体验

在 7.1 里，我们从 Explore 移除了查询模式选择器。使用同时支持指标与日志的数据源（如 Loki 或 Elasticsearch）时，你不再需要手动在两种模式间选择。Explore 现在会自动检测返回的数据类型，并选择正确的可视化方式。

## 查询历史搜索

在 Grafana v7.1 中，我们为查询历史引入了搜索功能。你可以搜索查询语句和你的注释。配合时间过滤与数据源过滤尤其有用。关于查询历史的更多内容见[这里](https://grafana.com/docs/grafana/latest/features/explore/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text#query-history)。

## Elasticsearch 的内部链接

Elasticsearch 新的内部链接功能允许你从日志链接到其它数据源。你现在可以在 Elastic 配置里创建指向另一个数据源的链接（类似 Loki 已有的功能）。一个例子是用日志里的 `traceID` 字段，链接到 Jaeger 这类追踪数据源里的 trace。

> 💡 **译注**：这条功能小，但它补的是可观测性里最关键的「跳转闭环」：日志页面上看到一个 500，你得能一键跳到对应 trace 才能定位是哪一跳坏了。以前的替代做法是把 traceID 拼进 URL 手写到 dashboard link 里，字段名一变就全断；内部链接把字段到目标数据源的映射做成数据源级配置，改一次对所有仪表盘生效。

## App 插件的 provisioning

Grafana v7.1 增加了对 app 插件 provisioning 的支持。这使 app 插件可以通过配置文件来配置、启用或禁用。更多内容见[这里](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text#plugins)。

## Azure Monitor 数据源

Azure Monitor 数据源中的所有服务都增加了对多维度的支持。这意味着你现在可以在时序查询里按多个维度做分组。对于基于 Kusto 的服务——Log Analytics 与 Application Insights Analytics——你可以同时选择多个指标和多个维度。

此外，Application Insights Analytics 的「Raw Edit」模式被数据源下拉列表里一个叫「Insights Analytics」的新服务取代。新的查询编辑器行为与 Log Analytics 一致。

## Google Cloud Monitoring 的深链

Google Cloud Monitoring（原 Google Stackdriver）数据源新增了一项功能：[从 Grafana 面板深链到 Google Cloud Console 的 Metrics Explorer](https://grafana.com/docs/grafana/latest/features/datasources/cloudmonitoring/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text#deep-linking-from-grafana-panels-to-the-metrics-explorer-in-google-cloud-console)。在面板里点击一条时序，会出现右键菜单，其中有一项「View in Metrics explorer in Google Cloud Console」。点击该链接会打开 Google Cloud Console 中的 Metrics explorer，并在那里执行来自 Grafana 面板的查询。

## 时间范围选择器

仪表盘的时间范围选择器现在允许选择时区。你不再需要进入仪表盘设置去修改仪表盘时区。另一个改进是，你可以用国家或城市名、时区缩写或 UTC 偏移量来搜索时区。

## Stat 面板

[Stat 面板](https://grafana.com/docs/grafana/latest/panels/visualizations/stat-panel/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text#text-mode)新增了文本模式选项，用来控制显示什么文本。

默认情况下，Stat 面板显示：

- 单条 series 或字段时，只显示数值。
- 多条 series 或字段时，同时显示数值与名称。

你可以用文本模式选项控制面板渲染的文本。如果数值不重要——只有名称和颜色重要——那就把文本模式改成 Name。数值仍会用于决定颜色，并显示在 tooltip 里。

## Grafana Enterprise 功能

通用功能包含在 Grafana Enterprise 版软件中。

### 用 HashiCorp Vault 管理配置文件中的密钥

随着 Grafana Enterprise 近期加入对 HashiCorp Vault 的支持，你可以保护 Grafana 配置文件与 provisioning 文件中的密码和 token。

下面是一个在配置文件中配置 Grafana 数据库时，用 Vault 安全获取密钥的例子：

```
[database]
type = mysql
host = mysqlhost:3306
name = grafana
user = $__vault{database:database/creds/grafana:username}
password = $__vault{database:database/creds/grafana:password}
```

更多关于 [Vault 功能的内容见文档](https://grafana.com/docs/grafana/latest/enterprise/vault/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text)。

### 报表支持按月调度

在 Grafana Enterprise 中，报表功能得到扩展，你可以把报表调度到每月某一天发送。你选定一个月内的日期（1–31 或「最后一天」）和一天内的时刻，之后每月到达指定时间时，Grafana 会把仪表盘以 PDF 附件的形式通过邮件发出。

更多关于报表按月调度的内容见[这里](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text#monthly)。

## 升级 Grafana

[今天就下载 Grafana 7.1 或直接在云端试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v71&pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text)。

关于升级你的 Grafana 安装，请参考[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-v7-1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more&plcmt=in-text)。

想上手 Grafana？看[这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面与配置的演示。

## 感谢

感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **7.1 是一次「补齐 7.0 欠账」的版本**：新表格面板在 7.0 里功能不全，merge on time 与 ad hoc filtering 到 7.1 才把差距补上，官方给出的说法是这本身就是 7.0 用户立刻升级的充分理由。
- **Flux 支持有前置条件**：需要 InfluxDB 1.8+ 或 2.0 beta，InfluxQL 与 Flux 可以在同一数据源并存，但聚合语义不通用，混用时告警规则难以复用。
- **Explore 的自动识别省掉一次手动选择**：代价是查询返回类型不确定时，可视化由 Explore 判断而不是你决定，排查异常返回时容易误判。
- **Vault 支持只覆盖配置文件与 provisioning 文件**：它解决的是「明文密码不入代码库」，不是运行时密钥轮换，别把它当成完整的 secret 管理方案。
- **按月报表要看清「最后一天」的语义**：1–31 的固定日期与 last 是两种配置，短月份里固定日期不存在时的行为需要自己验证，别默认它会自动落到月末。
- 一句话：如果你的 7.0 仪表盘还没完全迁到新表格面板，7.1 才是迁移的可行起点。
