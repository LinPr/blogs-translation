# 可视化 Google Sheets 数据：如何把电子表格变成 Grafana Dashboard

> 原文标题：Visualize Google Sheets data: how to turn your spreadsheets into Grafana dashboards
> 原文链接：https://grafana.com/blog/visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards/
> 发布日期：2025-03-07

---


## 核心要点

- 2020 年，我们为 Grafana 推出了 Google Sheets 数据源，为组织提供对所有常用电子表格的实时数据可视化能力
- 你也可以把时间设为 0s 来完全绕过缓存
- 缓存默认开启，它提升从服务器查询数据时的性能，在处理大型表格时非常有益
- 默认的 Google Compute Engine（GCE）服务账号
- 该数据源的查询编辑器设计得易用：你只需提供电子表格 ID（或 URL）的链接

## 导读

2020 年，我们为 Grafana 推出了 Google Sheets 数据源，为组织提供对所有常用电子表格的实时数据可视化能力。（全文分 4 个小节展开。）

---

自那以后，成千上万用户安装了该数据源，快速轻松地从表格数据中获取洞察。本文中，我们探讨 [Google Sheets 数据源](https://grafana.com/docs/plugins/grafana-googlesheets-datasource/latest/?pg=blog&plcmt=body-txt)的关键特性，以及一些帮你今天就能安装并上手该数据源的实用资源。

## 为什么在 Grafana 中可视化 Google Sheets

[Google Sheets](https://workspace.google.com/products/sheets/) 是一款广泛使用的电子表格应用，几乎可为任何用例存储与管理数据——无论是销售预测、组织 KPI 还是科学研究。

然而，要从电子表格中快速获取洞察（尤其是数据量很大的表格）并不总是容易。表格函数可以辅助分析，但学起来有些复杂。这正是 Grafana 的 Google Sheets 数据源登场的场景：让你在漂亮的 Dashboard 中展示并可视化表格数据——无需学习曲线。

该数据源插件由 Grafana Labs 维护，可在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们[慷慨的永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）、[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中使用。

## 关键特性

Google Sheets 数据源提供一系列特性，帮你快速轻松地可视化表格活动，例如：

- 用户友好的查询编辑器
- 可视化时间序列与统计数据
- 多种认证方式
- 缓存
- Provisioning

我们详细看一下。

### 用户友好的查询编辑器

该数据源的查询编辑器设计得易用：你只需提供电子表格 ID（或 URL）的链接。随后它会自动提取数据并显示在 Grafana Dashboard 或 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 中。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

此外，你只要提供单元格范围，就能可视化表格中某个特定区域的数据。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

想进一步了解查询编辑器，请参考[我们的技术文档](https://grafana.com/docs/plugins/grafana-googlesheets-datasource/latest/query-editor/?pg=blog&plcmt=body-txt)。

### 可视化时间序列与统计数据

如果表格中存在时间序列列，Google Sheets 数据源可以让你可视化[时间序列](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text)数据。要查看，选择 Time series panel 即可。此外，你可以使用 Grafana 内置的[时间选择器](https://grafana.com/docs/grafana/latest/explore/get-started-with-explore/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text#time-picker)功能，它在分析复杂时间序列数据时提供过滤能力。

该数据源也支持时间序列之外的其他数据格式。你可以用各种 Grafana 可视化 panel 展示这些数据，例如[柱状图](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-chart/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text#bar-chart-options)、[仪表](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/gauge/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text)或[状态时间线](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 多种认证方式

Grafana 的 Google Sheets 数据源支持以下三种认证方式：

- API key
- 服务账号 JSON Web Token（JWT）
- 默认的 Google Compute Engine（GCE）服务账号

如果你的表格数据需要公开共享，API key 认证是上手的好选择。但如果你的数据是机密的，那么我们推荐服务账号 JWT 认证。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

同样地，如果你在 GCE 上运行 Grafana 且需要安全地可视化表格数据，可以使用 GCE 服务账号认证方式。

想了解更多认证流程，请查看[这些文档](https://grafana.com/docs/plugins/grafana-googlesheets-datasource/latest/setup/authenticate/?pg=blog&plcmt=body-txt)。

### 缓存

缓存默认开启，它提升从服务器查询数据时的性能，在处理大型表格时非常有益。默认缓存时间为五分钟。你也可以把时间设为 0s 来完全绕过缓存。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

***注意：*** *使用缓存有助于在数据未变化时避免不必要的重新加载，这一点很有价值，因为 Google 对 Google Sheets API 施加了调用限制。*

### Provisioning

你也可以基于想在环境中部署的认证方式，用可配置的 YAML 文件完成 provisioning。这帮你规模化部署该数据源，并通过预定义配置参数简化管理。

下面是用 API 认证方式 provisioning Google Sheets 数据源的示例。

```
apiVersion: 1
datasources:
  - name: ''
    type: grafana-googlesheets-datasource
    enabled: true
    jsonData:
      authenticationType: 'key'
    secureJsonData:
      apiKey: ''
    version: 1
    editable: true
```

你可以在我们的[技术文档](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=blog&plcmt=body-txt/#data-sources)中进一步了解 provisioning。

> 💡 **译注**：Provisioining 是 Grafana 的"配置即代码"机制——把数据源、Dashboard、告警规则写进 YAML 交给 Grafana 启动时加载，而不是在 UI 里手工点。它让配置可版本化、可复制到多套环境，代价是 UI 上的修改会被覆盖（`editable: false` 时更彻底）。

## 上手 Google Sheets 数据源插件

我们提供了[详细的逐步文档](https://grafana.com/docs/plugins/grafana-googlesheets-datasource/latest/setup/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text)，说明如何安装与配置 Google Sheets 数据源。此外，你可以在 Grafana Play 平台上找到[实时运行的 Dashboard 示例](https://play.grafana.org/d/ddkar8yanj56oa/visualizing-google-sheets-data)，它们展示了该插件的用法。

![](https://grafana.com/media/blog/2025/03/google-sheets/google-sheets-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

下图示意数据流转：

```
  Google Sheets（云端表格）
   ┌─────────────────────────┐
   │  sheet: KPIs            │
   │  ├ 时间列               │
   │  └ 指标列               │
   └───────────┬─────────────┘
               │ Google Sheets API（受配额限制）
               ▼
   ┌──────────────────────────────┐
   │ Grafana：Google Sheets 数据源│
   │  ├ 认证（API key / JWT / GCE）│
   │  ├ 查询编辑器（ID/URL + 范围）│
   │  └ 缓存（默认 5 分钟）        │
   └───────────┬──────────────────┘
               ▼
   Panel：Time series / Bar chart / Gauge / State timeline
```

注意缓存这一层：Google Sheets API 有配额，Dashboard 上多个 panel 同时刷同一个表时，缓存既是性能手段也是"防限流"手段。

## 想参与进来？

我们很希望听到你对 Grafana Google Sheets 数据源的反馈，以及我们后续可以如何改进。请试用它，在 [GitHub](https://github.com/grafana/google-sheets-datasource) 或我们的[社区论坛](https://community.grafana.com/?pg=visualize-google-sheets-data-how-to-turn-your-spreadsheets-into-grafana-dashboards&plcmt=in-text)告诉我们你的想法，也欢迎考虑[贡献代码](https://github.com/grafana/google-sheets-datasource/issues)！

---

## 总结

**关键结论**

- 2020 年，我们为 Grafana 推出了 Google Sheets 数据源，为组织提供对所有常用电子表格的实时数据可视化能力
- 你也可以把时间设为 0s 来完全绕过缓存
- 缓存默认开启，它提升从服务器查询数据时的性能，在处理大型表格时非常有益

**行文脉络**

- 为什么在 Grafana 中可视化 Google Sheets
- 关键特性
- 上手 Google Sheets 数据源插件
- 想参与进来？

*（本段由正文结构与核心要点自动整理。）*
