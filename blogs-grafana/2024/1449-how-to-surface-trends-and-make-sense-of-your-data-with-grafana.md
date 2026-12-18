# 如何用 Grafana 揭示趋势并读懂你的数据

> 原文标题：How to surface trends and make sense of your data with Grafana
> 原文链接：https://grafana.com/blog/how-to-surface-trends-and-make-sense-of-your-data-with-grafana/
> 发布日期：2024-03-26

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 你可以在线性回归与多项式模型之间选择，后者提供二次、三次、四次与五次（quadratic、cubic、quartic、quintic）阶数选项
- 用 cell override 与格式化在 table 可视化里展示 sparkline
- 用 regression analysis 转换在 time series 可视化里绘制回归线
- 在 stat 可视化里显示数据的百分比变化

## 导读

有一句波兰谚语：「Co za dużo to niezdrowo」，大致相当于「适可而止即是盛宴」。（逐字翻译则是：「什么东西太多了都不健康。」）有时候，对数据来说也是如此。（全文分 5 个小节展开。）

---

在 Grafana Labs，我们一直在推出产品与功能，帮你读懂这些海量数据 —— 无论是通过高效的可视化、自适应可观测性，还是面向特定工作流与用例的应用。最近我们又更进一步，加入了更容易揭示数据背后趋势的功能，下面就来深入看看这个话题里你可能错过的几件事：

- 用 cell override 与格式化在 table 可视化里展示 sparkline。
- 用 regression analysis 转换在 time series 可视化里绘制回归线。
- 在 stat 可视化里显示数据的百分比变化。
- 用 trend 可视化呈现非时间基准的连续数据。

## Table panel 与单元格里的 sparkline

[Table panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)非常适合展示大量数据、深入细节，以及在成千上万行原始信息中排序与过滤。它同样很适合呈现概览、把你的注意力引向重要的事。例如，你可以为你监控的服务展示 RED（rate、error、duration）指标的摘要。对这个用例来说，table 的几个能力极其宝贵。

%3Aquality(90)%2F&w=3840&q=75)

首先，你可以用 [time series-to-table](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#time-series-to-table-transform) 转换把 time series 字段显示为 [sparkline](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=how-to-surface-trends-and-make-sense-of-your-data-with-grafana&plcmt=in-text#sparkline) —— 一种微小的 time series 可视化，你也可以把它配置成折线、柱状或点。这是在不进入某个具体仪表盘的情况下，揭示指标突发尖峰或持续趋势的好办法。再配合下钻（drill down），你就能在一张表里追踪基础设施各组件的整体健康状况。

%3Aquality(90)%2F&w=3840&q=75)

此外，你还可以用其他[单元格类型（cell type）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt#cell-type)，例如用 gauge 单元格类型来做各种信息的视觉对比。你还可以把单元格类型 [override](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-overrides/?pg=blog&plcmt=body-txt) 与 [value mapping](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-value-mappings/?pg=blog&plcmt=body-txt) 结合起来，把连续数据转成分类指示（例如上/下，或用文字与图标描述某个指标值的量级）。

## Regression analysis 转换

对于波动很大的 time series 数据，解读总体趋势有时很难。毕竟作为人类，我们倾向于盯着最高的尖峰或最新的结果，更别提误报了 —— 而且有时候我们会在根本没有规律的地方看出规律。

%3Aquality(90)%2F&w=3840&q=75)

如果你想通过长期趋势、季节性与周期性的视角来理解你的 time series 数据随时间的变化，或者想通过「把极端值抹平」来比较多个序列的趋势，[regression analysis 转换](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)就是能帮上忙的转换。

%3Aquality(90)%2F&w=3840&q=75)

你可以在线性回归与多项式模型之间选择，后者提供二次、三次、四次与五次（quadratic、cubic、quartic、quintic）阶数选项。此外，你还可以尝试 [fill below to](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt#fill-below-to) 图表样式选项，用来标出指标远超趋势的时间段。

%3Aquality(90)%2F&w=3840&q=75)

## Stat panel 与百分比变化指示器

当你需要呈现关键指标或 KPI 时，[Stat panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)会很方便。但只知道那个大数字并不总是够 —— 理解最近的变化可能同样重要，甚至更重要。在这种情况下，stat panel 里的[百分比变化指示器（percentage change indicator）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)选项就派上用场了。只要一个开关，你就能加上关于指标如何变化、趋势是升是降的信息。

%3Aquality(90)%2F&w=3840&q=75)

百分比变化指示器选项，配合[已有的 sparkline 功能](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)以及独立显示/隐藏数值与标签的能力，为你最重要的指标扩展了显示选项。

## Trend panel

[Trend panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/trend/?pg=blog&plcmt=body-txt)与 time series 可视化非常相似，但它的 x 轴可以是任意连续取值范围，例如时间、温度或收入。回想一下你最近一次被拉进故障排查。收到告警时你的心率一定上升了。要理解自收到告警以来心率如何变化，我们可以用 trend 可视化，把每分钟心跳数画在 x 轴为「收到告警后的分钟数」的图上。（在这个例子里，幸运的是虚惊一场，所以升高的心率很快平复了。）

%3Aquality(90)%2F&w=3840&q=75)

你甚至可以用它处理非可观测性的用例。例如，假设你特别喜欢肌肉车。下次你想看引擎功率与扭矩随转速的变化（转速画在 x 轴，功率与扭矩画在 y 轴），用 Trend panel 就行。

下图把这四种「看趋势」的手段放在同一个坐标系里比较：

```
 ┌──────────────────┬────────────────────┬───────────────────────────────┐
 │ 功能              │ 放在哪儿            │ 回答什么问题                   │
 ├──────────────────┼────────────────────┼───────────────────────────────┤
 │ sparkline        │ table 的单元格里     │ 这一行最近有没有尖峰/趋势？     │
 │ （time series→   │ （配 time series-   │ 一张表扫完所有组件健康状况      │
 │   table 转换）    │  to-table 转换）    │                               │
 ├──────────────────┼────────────────────┼───────────────────────────────┤
 │ regression       │ time series 面板上   │ 抛开噪声，长期走向是什么？      │
 │ analysis         │ （线性 / 多项式）    │ 哪些时段显著偏离趋势？          │
 ├──────────────────┼────────────────────┼───────────────────────────────┤
 │ 百分比变化指示器   │ stat 面板的大数字旁  │ 相比之前变化了多少？升还是降？  │
 ├──────────────────┼────────────────────┼───────────────────────────────┤
 │ trend panel      │ 独立面板            │ X 轴不是时间时，两者什么关系？  │
 │                  │ （x 轴任意连续量）   │ 例如心率 vs. 告警后分钟数       │
 └──────────────────┴────────────────────┴───────────────────────────────┘

 x 轴是不是时间？
   是 ──▶ time series（+ regression 看趋势）
   否 ──▶ trend panel（x 可以是温度、转速、分钟数……）
```

四种手段的分工很清楚：**在已有视图里加信息**（sparkline）、**滤掉噪声**（regression）、**对比变化量**（percent change）、**换掉时间轴**（trend）。

> 💡 **译注**：几个要点。第一，**RED** 是 rate、errors、duration 三个词的缩写，是一套服务级监控指标的最小集合（与 USE 方法对应的是资源维度），Grafana 里很多开箱仪表盘用的都是它。第二，**regression analysis 转换**输出的是「拟合出来的趋势线」，它会作为新的字段加入数据而不是覆盖原序列 —— 所以你可以把原始序列与趋势线画在同一张图上，并用 `fill below to` 填出偏离区域。多项式阶数越高越贴合数据，但也越容易过拟合，五次的曲线在业务上往往已经没什么解释力了。第三，**trend panel** 的关键差别只在 x 轴：time series 的 x 轴固定是时间，trend 的 x 轴可以是任何数值列，因此它本质上是一张「带 Grafana 渲染能力的散点/关系图」。第四，这些功能都在 **Grafana 10.0 或更高版本**里才有，老版本看不到。

## 超越现有遥测数据

本文讨论的功能都是在 Grafana 10.0 或更高版本中发布的。我们已经看到有团队在用这些能力，也很期待随着更多组织采用最新版本的 Grafana，社区其余部分会拿它们做出什么。

虽然这些功能很擅长基于已有数据揭示趋势，但在 Grafana Cloud 里你还能走得更远。借助我们这套 [Grafana Incident & Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 方案，你可以[创建指标预测](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/set-up/tutorial/?pg=blog&plcmt=body-txt)，帮你也评估未来的趋势。所以无论你是在回望还是前瞻，Grafana Cloud 都能覆盖！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 你可以在线性回归与多项式模型之间选择，后者提供二次、三次、四次与五次（quadratic、cubic、quartic、quintic）阶数选项
- 用 cell override 与格式化在 table 可视化里展示 sparkline

**行文脉络**

- Table panel 与单元格里的 sparkline
- Regression analysis 转换
- Stat panel 与百分比变化指示器
- Trend panel
- 超越现有遥测数据

*（本段由正文结构与核心要点自动整理。）*
