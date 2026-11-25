# 如何把任意 Grafana 可视化导出为 CSV 文件、Microsoft Excel 或 Google Sheets

> 原文标题：How to export any Grafana visualization to a CSV file, Microsoft Excel, or Google Sheets
> 原文链接：https://grafana.com/blog/how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets/
> 发布日期：2024-05-31

---


## 核心要点

- 如果你在上一步看得仔细，可能已经注意到我们导出的数据只有第一台 Web 服务器——web_server_01——而不是全部四个 frame
- 在 Explore 视图中，我们执行一个非常简单的 PromQL 查询：aws_ec2_cpuutilization_average
- 下图示意 Grafana 内部把查询结果统一成 data frame 再绘制的链路
- 当我们按时间合并它们，就把所有数据重新统一到前面 time series 图表里的同一条时间轴上
- 适用于任何 Grafana 可视化，因为说到底，所有可视化都只是把一系列 data frame 画到屏幕上

## 导读

Grafana 仪表盘是把大量技术信息汇成一张便捷视图的好办法。有时，也需要把某个 Grafana 可视化的数据导出为其他格式，以便进一步分析并与他人分享。（全文分 4 个小节展开。）

---

本文中，我们走一遍如何为你使用的任意 Grafana 可视化导出 CSV 数据。这样一来，把这些数据放进 Microsoft Excel 或 Google Sheets 等常见表格应用就很容易了。本文的步骤在三个方面是通用的：

- 适用于任何 Grafana 可视化，因为说到底，所有可视化都只是把一系列 data frame 画到屏幕上。
- 适用于任何数据源（关系型或非关系型），因为查询结果会被转换成同样的 data frame。
- 在 Grafana 仪表盘上可用，也可用于任意 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets&plcmt=in-text) 查询。

我们会用 [Grafana Play](https://play.grafana.org/d/000000012/grafana-play-home?orgId=1) 上的 [Sample Website Monitoring Dashboard](https://play.grafana.org/d/000000003/1-graphite3a-sample-website-dashboard?orgId=1)。你可以用这个示例仪表盘跟着完成本文中的所有操作。

下图示意 Grafana 内部把查询结果统一成 data frame 再绘制的链路：

```
  数据源（JSON / rows / CSV …）
        │
        ▼
  ┌─────────────────────┐
  │ 查询 + 转换         │
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐        ┌──────────────────────┐
  │ data frame          │───────▶│ 可视化（画到屏幕上） │
  │ time | web_server | │        └──────────────────────┘
  │ ...                 │
  └──────────┬──────────┘
             │ Inspect → Data → Download CSV
             ▼
  ┌─────────────────────┐
  │ CSV → Excel / Sheets│
  └─────────────────────┘
```

## 选择你想导出的数据

我们先从仪表盘中的 server requests 数据开始，它显示在下面的 time series 面板里。注意图例中显示了四台不同 Web 服务器的堆叠曲线：01、02、03 和 04。

在可视化顶部的三点菜单中，选择 **Inspect** > **Data**。

在右侧会滑出一个抽屉，这是该可视化所展示数据的表格化版本，带有一个蓝色的 **Download CSV** 按钮。

***如果你只需要这些，那就到此为止了！*** 但这个功能远不止于此；请继续读下去，了解它的工作原理、如何配合 Grafana Explore 使用，以及还能用它做些什么。

## 选择并下载一个 data frame

从 Grafana 可视化中取出 CSV 与表格数据并不像看起来那么简单；[从数据源进入插件的](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/?pg=how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets&plcmt=in-text#plugins)数据可能是多种不同格式（如 JSON、行与列、CSV），但当它穿过后续环节走向可视化时，它总是 [data frame](https://grafana.com/developers/plugin-tools/introduction/data-frames?pg=how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets&plcmt=in-text) 形式。导出数据时，你导出的是某个查询产生的 Grafana *data frame*——你并不是在直接从底层数据源导出数据。

有了这个背景，我们展开 **Inspect** 菜单中的 **Data options** 区域，看看除了简单导出 CSV 之外还能做什么。

如果你在上一步看得仔细，可能已经注意到我们导出的数据只有第一台 Web 服务器——web_server_01——而不是全部四个 frame。在上面的对话框中可以看到，Grafana 把整个可视化拆成了四个 frame，我们可以逐个导出其中任意一个。

不过，如果你的 time series 上有多条线（就像本例），你通常希望表格里有全部数据，而不只是其中一条线。要做到这点，我们可以选择 **Series joined by time** 选项，它会导出你在可视化中看到的全部数据。

本例中的四个 series 是四份独立数据集，各自包含一个时间点与一台 Web 服务器的数据点。当我们按时间合并它们，就把所有数据重新统一到前面 time series 图表里的同一条时间轴上。

如下所示，还有一些适合 CSV 处理应用与 Excel 的选项：格式化数据、添加表头。我选择 **Download for Excel** 为数据添加表头行，然后点击 **Download CSV**。

下载得到的文件名为 `server requests-data-as-joinbyfield-2024-05-06 13_45_39.csv`，这很方便，因为它明确告诉了你导出的是什么、什么时候导出的。这意味着如果你对很多可视化做这个操作，你可以把数据分开保存并记住哪个是哪个。

最后一步是把生成的 CSV 导入 Google Sheets、Microsoft Excel 或你使用的其他应用。由于表头已经存在，数据进来后大致如下。

## 从 Grafana Explore 导出数据

如果你还没有仪表盘，可能只想用 Grafana Explore 跑一个查询并导出数据。这同样可行。

来看[这个 Play 上的 Prometheus 指标探索链接](https://play.grafana.org/explore?schemaVersion=1&panes=%7B%22agk%22:%7B%22datasource%22:%22grafanacloud-prom%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22aws_ec2_cpuutilization_average%22,%22range%22:true,%22instant%22:true,%22datasource%22:%7B%22type%22:%22prometheus%22,%22uid%22:%22grafanacloud-prom%22%7D,%22editorMode%22:%22builder%22,%22legendFormat%22:%22__auto%22,%22useBackend%22:false,%22disableTextWrap%22:false,%22fullMetaSearch%22:false,%22includeNullMetadata%22:true%7D%5D,%22range%22:%7B%22from%22:%22now-1h%22,%22to%22:%22now%22%7D%7D%7D&orgId=1)。在 Explore 视图中，我们执行一个非常简单的 PromQL 查询：`aws_ec2_cpuutilization_average`。

在这里，我们点击 **Query inspector** 按钮，查看发送到数据库的查询细节。

在下方打开的抽屉中，右侧标记为 **Data** 的标签页会显示与从面板可视化导出数据时完全相同的选项。前面所说的一切在这里同样适用：data frame 的选择、表头行，以及导出方式。

## 小结

无论数据来自何处、最初如何存储与查询，Grafana 在内部都以一系列 data frame 的形式处理数据。这意味着导出数据相当简单：我们只要把这些 data frame 转换成 CSV 文件，你就可以在任何表格应用或其他软件中使用它。

想进一步了解 Grafana 仪表盘各部分如何协同工作，请[查看我们的仪表盘概览](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/?pg=how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets&plcmt=in-text)。如果你对这个主题还有疑问，欢迎在 [Grafana 社区站点](https://community.grafana.com/?pg=how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets&plcmt=in-text)提问！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手仪表盘、指标、日志、trace 等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：data frame 是 Grafana 的通用中间表示——字段（field）+ 值，可以带时间戳。它把「不同数据源回传的不同格式」与「不同面板需要的输入」解耦，因此导出的永远是查询结果而非原始数据源的原始记录：某些在数据源侧已完成聚合的查询，导出时拿到的是聚合后的值。

---

## 总结

**关键结论**

- 如果你在上一步看得仔细，可能已经注意到我们导出的数据只有第一台 Web 服务器——web_server_01——而不是全部四个 frame
- 在 Explore 视图中，我们执行一个非常简单的 PromQL 查询：aws_ec2_cpuutilization_average
- 下图示意 Grafana 内部把查询结果统一成 data frame 再绘制的链路

**行文脉络**

- 选择你想导出的数据
- 选择并下载一个 data frame
- 从 Grafana Explore 导出数据
- 小结

*（本段由正文结构与核心要点自动整理。）*
