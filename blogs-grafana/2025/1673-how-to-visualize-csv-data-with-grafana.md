# 如何用 Grafana 可视化 CSV 数据

> 原文标题：How to visualize CSV data with Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-csv-data-with-grafana/
> 发布日期：2025-02-06

---


## 核心要点

- 这里我们过滤出了人口超过 100 万的城市
- 1. 创建一个数据源来连接我们的数据 2. 创建一个 Dashboard 来可视化一次查询 3. 可选地，在可视化之前用 transformation 改变 CSV 数据
- 1. 在底部的 query 区域，选择 Type：CSV
- 2. 确保 source 为 URL、method 为 GET
- 4. 在界面右上角，选择 Table 作为可视化类型

## 导读

虽然 CSV 数据常让人联想到 Google Sheets 或 Microsoft Excel 这类流行的电子表格应用，但 Grafana 提供了多种能力，可以快速可视化并分析以 CSV 格式存储的数据。（全文分 4 个小节展开。）

---

本文带你走一遍示例：如何用 Grafana 可视化网上任意位置的任意 CSV 文件。具体来说，我们会：

1. 创建一个数据源来连接我们的数据
2. 创建一个 Dashboard 来可视化一次查询
3. 可选地，在可视化之前用 transformation 改变 CSV 数据

后续你还可以把这些步骤应用到 Grafana 内的任意类型 Dashboard 构建中。

## 步骤 1：创建数据源

在 Grafana 左侧导航中，选择 **Connections > Data sources**。点击右上角的 **Add a new data source**。然后，在数据源类型中输入 **[Infinity](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)**。

*注：不要选择 CSV 插件。虽然确实有叫这个名字的插件，但 [Infinity 数据源](https://grafana.com/blog/2024/02/05/infinity-plugin-for-grafana-grafana-labs-will-now-maintain-the-versatile-data-source-plugin/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)（可让你可视化来自 JSON、CSV、XML、GraphQL 与 HTML 端点的数据）灵活得多，且仍在积极维护。此外，它还会赋予你一些"超能力"，我们会在本文后面讲到。*

> 💡 **译注**：Infinity 是社区开发者 yesoreyeram 编写、后来由 Grafana Labs 接管的通用数据源插件。之所以推荐它而不是列表里那个名字更贴切的 CSV 插件：Grafana 里一个数据源就是一个后端插件，窄用途插件每支持一种格式都要重写一遍请求与解析逻辑，很容易停止维护；Infinity 把“怎么请求”（URL、method、认证）和“怎么解析”（query editor 里的 Type）拆成两层，JSON、CSV、XML 共用同一条取数路径，这也是本文后面还能在同一面板加 transformation 的前提。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

点击 **Infinity** 卡片后，你会来到下面的界面，它会提示你为数据源命名。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

默认名称是 `yesoreyeram-infinity-datasource`，本示例中我们保留它，不过你可以随意命名。这个界面还可以配置任意在线端点的访问参数；例如，如果你需要提供 bearer token 才能访问某个端点上的 CSV，可以在 **Authentication** 区域配置。我们将使用公开数据集，所以无需进一步定制，直接继续即可。

点击 **Save & test**。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在 Grafana 中，每个数据源都自带 query editor，让你指定想要的数据。数据源是一个控制数据如何被获取的插件。

由于 Infinity 数据源让你能灵活地从任意使用 HTTP/HTTPS 的在线端点抓取任意资源，我们的"数据查询"将是一个 HTTP GET 请求。

想进一步了解在 Grafana 中使用数据源，请看[这篇博客](https://grafana.com/blog/2024/11/07/how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)。

## 步骤 2：创建 Dashboard

使用左侧导航，点击 **Dashboards**。在列表中，找到右上角的 **New** 按钮，点击 **New dashboard**。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你会落在一个空白 Dashboard 上，它会提示你添加新的可视化。我们先从一个简单的表格开始，展示 CSV 数据。点击 **Add visualization** 按钮。

### 添加可视化

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

要在 Grafana 中创建可视化，我们需要知道数据从哪里来、是什么数据。所以，选择我们刚才创建的 `yesoreyeram-infinity-datasource` 数据源。

下一张截图展示了我们将要做的全部选择。你可以跟着做这些步骤：

1. 在底部的 query 区域，选择 **Type**：`CSV`。
2. 确保 source 为 `URL`、method 为 `GET`。
3. 在 URL 中填入 [`https://raw.githubusercontent.com/grafana/developer-advocacy/refs/heads/main/projects/Visualize%20CSV/data/worldcities.csv`](https://raw.githubusercontent.com/grafana/developer-advocacy/refs/heads/main/projects/Visualize%20CSV/data/worldcities.csv)，它指向一个装满世界城市及其位置数据的 CSV 文件。
4. 在界面右上角，选择 **Table** 作为可视化类型。

就这样！你应该会看到弹出一个表格，显示数据。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

完成后，点击 **Back to dashboard** 按钮。我们会回到新 Dashboard，其中有一个可视化：CSV 数据表格。此时可以点击 **Save dashboard**，确保保存我们的进度。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 再加一个可视化：世界城市地图

世界城市通常用地图展示，而表格在视觉上没那么有趣，所以我们加个更好看的。在 Dashboard 右上角，点击 **Add > Visualization** 创建一个新 Panel。

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在出现的界面中，做以下选择来添加地图：

1. Data source：`yesoreyeram-infinity-datasource`
2. Type：`CSV`
3. Method：`GET`
4. `URL`：同上
5. 可视化类型（界面右上角）：Geomap

在 Grafana 中，[geomap 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)需要经纬度信息。幸运的是，Grafana 能在这个数据集里自动识别这些字段。这意味着我们会得到一张自动填充（但非常密集）的地图，如下图所示。世界上的城市确实很多！

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以就这样保存这个可视化，得到一张可用的地图。鼠标滚轮可以缩放，方便查看世界任意区域。但我们来看看能否聚焦到大城市，并借此探索 Grafana 的另一个关键特性。

## 步骤 3：转换并过滤数据

Grafana 中的 [Transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)让你在可视化之前改变数据。在刚才填写数据源 URL 的 query editor 中，你会看到一个名为 **Transformations** 的标签页。点进去，然后点击 **Add transformation**。

我们将添加两个 transformation：

1. **Convert field type** transformation，把 population 字段转成数字（记住，CSV 里一切都是文本！）
2. **Filter data by values** transformation，把数据集限制为人口超过某个值的城市。

这两种 transformation 类型都可以这样找到：

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

添加两个 transformation 后，你的界面应该长这样：

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

***这些 transformation 的顺序很重要***。如果不先把字段类型转成数字，那么 **Filter data by values** 里就不会出现 **Greater than** 选项，因为数值运算不适用于来自 CSV 的文本。

这里我们过滤出了人口超过 100 万的城市。注意这让地图简洁了多少！

![](https://grafana.com/media/blog/2025/02/visualize-csv/visualize-csv-12.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

最后，在右侧给 Panel 加个标题。然后点击 **Back to dashboard** 并保存你的工作。

下图归纳从 CSV 到可视化面板的数据链路：

```
  ① Data source            ② Query              ③ Transformation
 ┌──────────────────┐   ┌───────────────┐   ┌──────────────────────┐
 │ Infinity plugin  │   │ Type: CSV     │   │ Convert field type   │
 │ (yesoreyeram-    │──▶│ Method: GET   │──▶│   population → number│
 │  infinity-       │   │ URL: *.csv    │   │ Filter data by values│
 │  datasource)     │   │               │   │   population > 1e6   │
 └──────────────────┘   └───────────────┘   └──────────┬───────────┘
                                                        │
                                                        ▼
                                             ┌──────────────────────┐
                                             │ ④ Visualization      │
                                             │  Table / Geomap      │
                                             └──────────────────────┘
```

三个环节彼此解耦：换一个 URL 或换一种可视化类型，其余步骤无需改动。

## 小结

恭喜！你已经创建了一个基于公开 CSV 数据的 Grafana Dashboard。

只要你能处理其格式，上述方法适用于任意 HTTP/S URL 背后的任意类型数据。回顾一下，步骤是：

1. 定义一个数据源，让你能访问特定类型的数据。有[数以百计的 Grafana 数据源](https://grafana.com/grafana/plugins/data-source-plugins/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)可供选择，几乎覆盖所有系统。
2. 定义要访问的查询。对于 CSV，我们只是对某个 URL 发起了一次 HTTPS GET，这就是查询。然后可视化结果数据。本例中我们用了 table 与 geomap 可视化，但 Grafana 支持[数十种可视化类型](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)，并通过社区插件支持更多。
3. 可选地，定义一组 transformation 来加工数据。

如果你对这个话题还有疑问，欢迎在 [Grafana Community Site](https://community.grafana.com/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text) 提问！另外，如果你想把 Grafana 可视化的数据导出为 CSV 文件，请参阅[这篇博客](https://grafana.com/blog/2024/05/30/how-to-export-any-grafana-visualization-to-a-csv-file-microsoft-excel-or-google-sheets/?pg=how-to-visualize-csv-data-with-grafana&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Dashboard、metrics、logs、traces 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这里我们过滤出了人口超过 100 万的城市
- 1. 创建一个数据源来连接我们的数据 2. 创建一个 Dashboard 来可视化一次查询 3. 可选地，在可视化之前用 transformation 改变 CSV 数据
- 1. 在底部的 query 区域，选择 Type：CSV

**行文脉络**

- 步骤 1：创建数据源
- 步骤 2：创建 Dashboard
- 步骤 3：转换并过滤数据
- 小结

*（本段由正文结构与核心要点自动整理。）*
