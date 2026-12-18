# 如何在 Grafana 中从 Prometheus 指标里提取标签值

> 原文标题：How to extract label values from Prometheus metrics in Grafana
> 原文链接：https://grafana.com/blog/how-to-extract-label-values-from-prometheus-metrics-in-grafana/
> 发布日期：2023-02-24

---

## 核心要点

- 当指标值恒为 `1`、全部信息都在标签里时（如 `alertmanager_build_info`），把时间序列图换成 **Table** 可视化才是有意义的做法。
- 三个关键操作：查询选项切到 **Table format**、选 **Instant** 而非 **Range**、再用 **Organize fields** transform 隐藏 `Time` 和 `Value` 列。
- 用 `max(alertmanager_build_info) by (revision, version, goversion)` 一步把需要的三列挑出来，`by` 子句直接决定表格的列。
- 面板最终只显示 revision、version、goversion 三个字段，SRE 一眼就能确认生产环境跑的是哪个 Alertmanager 构建。
- 同一套方法可推广到任意指标、任意标签；再进一步用 transform 把字符串标签转成数值，就能用上更多可视化类型。

## 导读

Prometheus 指标通常被当作数字画成折线图，但有一类指标——`*_build_info` 这种——数值永远是 1，真正有用的是它的标签。这篇教程用 `alertmanager_build_info` 做例子，一步步演示如何在 Grafana 里把标签值提取成表格面板：换可视化类型、改查询格式、切即时查询、用 PromQL 的 `by` 收列，最后靠 `Organize fields` 隐藏多余字段。跟着做完，你会得到一个「SRE 随时知道线上跑的是哪个版本」的小面板。

---

Prometheus 指标通常以数值的形式可视化成图表，并按标签分类。但当数值本身不重要、所有信息都在标签里时该怎么办？这种情况下，你可能需要把标签本身可视化出来。

这种场景会出现，是因为你并不总能控制指标是怎么上报的，但你经常需要把「那里到底有什么」呈现出来。这篇博客将展示如何在 Grafana 中可视化标签、从 Prometheus 指标里提取价值。继续往下读就能知道怎么做，也可以打开这个 [Grafana Play 上的完成版简单 dashboard](https://play.grafana.org/d/7gDLY80Vz/extract-prometheus-labels?orgId=1?pg=blog&plcmt=body-txt) 边看边动手。

## 在 Grafana 中配置 Prometheus 数据源

我们先从 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 数据源开始。进入我刚刚提到的 Grafana Play dashboard，点击 **Explore** 图标。从下拉菜单中选择「Robust Perception Sample」，搜索 `alertmanager_build_info` 指标，然后点击 **Run Query**，你会看到一条值恒为 1 的扁平曲线。

我们来看看 `alertmanager_build_info` 这个指标。你很快就会发现这张图没什么用，因为数值只有 1。但如果你看指标的名字，这里的数字 1 并不是重点。所有有用的数据都在标签里——从这里我们可以看到，当前运行的 [Alertmanager](https://grafana.com/docs/grafana/latest/datasources/alertmanager/?pg=blog&plcmt=body-txt) 是 HEAD 分支上的某个 git commit，运行在 go1.14.4 上。

> 💡 **译注**：`alertmanager_build_info` 这类指标在 Prometheus 生态里叫 info metric：它的唯一作用是携带标签，值恒为 1。之所以要用 `max(...)` 而不是直接查询，是为了在多个副本、多个 scrape target 之间存在重复序列时做一次收敛，保证表格里每个 tag 组合只出现一行。

显然我们需要换一种方式来获取所需信息，所以下面为这些 Prometheus 标签建一个简单的表格。在我们设想的用例里，可以用这个面板确保 SRE 始终清楚生产环境跑的是哪一个 Alertmanager 实例。

## 用表格展示指标标签

我做的第一件事是进入 Grafana 的 **Dashboards** 区域，新建一个 dashboard。你在 Play 上没有这个权限，但可以在自己的 Grafana 实例上跟着做。

然后我新建一个面板，命名为「Extract Prometheus Labels」。在 **Data source** 下，我选择刚才在上面探索过的示例数据源，并选择 `alertmanager_build_info` 指标。如果你有自己的 Grafana 实例，[可以挑](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-prometheus/?pg=blog&plcmt=body-txt)手边任意一个简单的 Prometheus 指标跟着做。

接下来，在面板编辑页右上角你看到 **Time series** 的位置，我们要改为选择 **Table** 可视化。这一点很重要，因为大多数 Prometheus 标签信息都不是能画成图的数字，而是分类变量或文本片段，最适合放进表格。

这样我们拿到的是原始数据，但表格很难看。它只显示时间以及所有标签拼在一起的内容，所以我们需要继续探索一些选项来清理它。

## 清理并定制表格

我们要做的第一件事是进入查询区展开选项。我们要的不是时间序列查询，而是表格查询，它会把所有值单独拆开。接着，我们要选择 **Instant** 而不是 **Range**。如果我们要做一个展示软件版本的面板，就不需要每五分钟上报一次版本，我们只想看到当前正在运行的版本。查询选项里对应的就是 **Format: Table** 与 **Type: Instant** 这两个开关。

如果我们保存面板再回来查看，已经好多了——一张按标签拆开的表格。但我们还能做得更好；下一步我们会定制选择哪些列。

## 定制列的显示

看过这个表格布局之后，回到面板编辑对话框。在查询区点击 **Code**，进入指标查询的 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt) 视图，而不是用查询构建器。

目前我们的查询代码只是拉取那一个简单指标：`alertmanager_build_info`。

我们把查询改成这样：

```
max(alertmanager_build_info) by (revision, version, goversion)
```

这做了什么？`max` 函数只取最大的时间戳值，也就是最新/最后一次观测。`by` 分组只选出我们想在表格里保留的列。

回到 dashboard，我们的新面板已经好看多了。

但由于我们只想在 dashboard 上报告版本，并不需要观测时间和数值。怎么去掉这些多余字段？编辑面板，在 **Query** 旁边你会找到一个 **Transform** 选项。

下面这张图概括了从查询到成表的整个处理链路：

![标签值提取的三步链路：PromQL 即时查询取出标签列 → Transform 的 Organize fields 隐藏 Time/Value → Table 面板只渲染标签。](/images/posts/grafana/1125-how-to-extract-label-values-from-prometheus-metrics-in-grafana/01-label-pipeline.svg)

## 用数据转换整理字段

Transform 是一种[重塑数据的强大方式](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)。我们要选择一个叫「Organize fields」的转换。

注意字段名旁边的眼睛图标。我点了 **Time** 和 **Value** 旁边的眼睛，这两个字段现在被隐藏了。如果愿意，我还可以添加一个新名字，让字段在标题中以不同的名称出现。

我们只是通过过滤掉某些列来转换 PromQL 查询的结果数据。点击 **Apply**，我们就回到了清理好的表格，只显示我们喜欢的字段。

同样的原理可以应用到任意 Prometheus 指标、任意标签！

## 下一步

在这个例子里，我们只是很简单地把标签值展示在表格中。要进一步挖掘数据，你可以用另一个数据转换，比如把字符串标签值转成整数或浮点数。这用的是同一套基本方法，只是做了扩展。

一旦你从标签值里得到了数值数据，除了文本表格之外，还可以用许多其他类型的可视化，方法还是这个基本示例。掌握一点 PromQL 和数据转换的基础，你几乎什么都能做。

---

## 总结

- **判断标准很简单**：指标值恒为常量、业务信息都在标签里时，可视化对象应该是标签，Table 面板才是正解。
- **Instant 而非 Range**：展示「当前状态」类信息（版本、构建号、配置项）时，历史数据点没有意义，即时查询既准确又省资源。
- **`by` 子句就是列定义**：`max(...) by (a, b, c)` 的括号里写什么，表格就出哪几列，这比在 Grafana 里手动挑列更可控。
- **Transform 负责收尾**：`Organize fields` 隐藏 `Time` 与 `Value`、重命名字段，是把原始查询结果变成「给人看的面板」的最后一步。
- **方法可外推**：把字符串标签转成数值后，同一个面板就能切换成统计值、仪表盘等更多可视化类型。
