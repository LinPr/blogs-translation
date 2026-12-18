# 如何用 stat 面板轻松取出 Grafana 中某个区间的值

> 原文标题：How to easily retrieve values from a range in Grafana using a stat panel
> 原文链接：https://grafana.com/blog/how-to-easily-retrieve-values-from-a-range-in-grafana-using-a-stat-panel/
> 发布日期：2023-10-19

---


## 核心要点

- 从时间序列图到热力图再到 3D 图表，它提供了大量方式来理清复杂数据集
- 试着把时间范围调大（比如 30 天），看看数据是否落在范围之外
- 把 Standard Options No Value 设为更能描述「无数据」在你场景中含义的值。可以试试「0」「no errors」或「down」
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 如果你只想要最后一个值，可以选择更小的时间范围，返回更少数据，让查询更快、对数据源更轻量

## 导读

Grafana 是一个[开源可视化与监控方案](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)，用于关联并分析来自各种来源的数据。从时间序列图到热力图再到 3D 图表，它提供了大量方式来理清复杂数据集。虽然这对可观测性来说极其强大，但有时你想要的只是相当直截了当的东西。（全文分 4 个小节展开。）

---

例如，在许多可观测性场景中，你可能只关心某个指标的当前值（比如：当前资源用量是多少？你的服务是否在线并正常响应？）。回答这个问题在流程上相当直接。嗯，至少理论上是这样；有时候还是需要多一些解释。

事实上，Grafana 社区论坛里[最热门的帖子之一](https://community.grafana.com/t/how-to-get-the-latest-value-from-range-based-on-time/4907?pg=blog&plcmt=body-txt)就是关于如何按时间从区间中取出最新值。本文就聚焦回答那些让这个话题如此热门的问题：

- 如何从区间中取出最新的值？
- 哪些可视化支持展示指标的最新值或当前值？
- 为什么你可能会看到那个讨厌的「N/A」？

## Grafana 中的区间查询（range query）是什么？

要拿到指标的当前值，首先得理解 Grafana 中区间是怎么工作的。

[区间查询](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt)返回起止时间之间所有符合查询的数据点。当你改变时间范围时，Grafana 会自动调整间隔（interval），以便为图的宽度返回合适数量的数据点。例如，你可能注意到当你在时间序列图上放大时，图表会显示更细粒度、时间范围更小的结果。

如果你曾经意外地在可视化里看到「N/A」，那确实让人心里没底。这发生在你选定的时间范围内没有任何数据点时。也许是配置了[特殊空值映射](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-value-mappings/?pg=how-to-easily-retrieve-values-from-a-range-in-grafana-using-a-stat-panel&plcmt=in-text#map-a-special-value?pg=blog&plcmt=body-txt)，或者你把 **Standard Options** > **No Value** 设为「N/A」以对空值显示该文本。

%3Aquality(90)%2F&w=3840&q=75)

要避免这种情况：

- 用[查询检查器（query inspector）](https://grafana.com/docs/grafana/latest/panels-visualizations/panel-inspector/?pg=blog&plcmt=body-txt#inspect-query-request-and-response-data)确认查询确实返回了预期的数据。
- 试着把时间范围调大（比如 30 天），看看数据是否落在范围之外。
- 把 **Standard Options** > **No Value** 设为更能描述「无数据」在你场景中含义的值。可以试试「0」「no errors」或「down」。

## 展示区间内的最新值

如果你要的是区间内**最后**或**最新**的那个值，我们推荐用 **instant** 查询，因为它能为该时间范围返回单个值而不是多个数据点。instant 查询通常性能也更好，因为它不返回每个数据点。

如果你想把**最新**或**当前**值配上彩色背景与可选的 sparkline 来突出展示，[stat](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=how-to-easily-retrieve-values-from-a-range-in-grafana-using-a-stat-panel&plcmt=in-text) 可视化是个好选择。sparkline 只有 stat 面板才有，是显示在面板背景中的小型时间序列图。

用哪种可视化取决于你展示数据的个人偏好，以及你是否想在 sparkline 里看到该值的历史。下面是 instant 查询与 range 查询在展示上的差异。

**Instant 查询：** 为区间返回单个值（没有 sparkline）

%3Aquality(90)%2F&w=3840&q=75)

**Range 查询：** 可以返回单个值，并在背景中带有展示该区间时间序列值的 sparkline

%3Aquality(90)%2F&w=3840&q=75)

使用区间与 stat 面板时的一些注意事项：

1. 如果你只想要最后一个值，可以选择更小的时间范围，返回更少数据，让查询更快、对数据源更轻量。
2. 如果你用 stat 面板并想在 sparkline 里展示该指标的历史，图表会显示时间范围中所选的区间。这种场景下，你可能想选更宽的时间范围。

### 更多支持计算（calculation）的 Grafana 可视化

以下是其他支持 **last** 这类[计算](https://grafana.com/docs/grafana/latest/panels-visualizations/calculation-types/?pg=blog&plcmt=body-txt#calculation-types)的可视化选项。

**[Bar gauge](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-gauge/?pg=blog&plcmt=body-txt)****：** 用水平或垂直条形表示该值

%3Aquality(90)%2F&w=3840&q=75)

**[Gauge](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/gauge/?pg=how-to-easily-retrieve-values-from-a-range-in-grafana-using-a-stat-panel&plcmt=in-text)****：** 以仪表盘形式显示该值

%3Aquality(90)%2F&w=3840&q=75)

如果你想在其他可视化里显示最后一个值，可以配置 [Legend](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-legend/?pg=blog&plcmt=body-txt)，或使用 [Add field from calculation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#add-field-from-calculation) 转换来创建一个包含当前值的字段。

## 如何在 Grafana 中为当前值配置 stat 面板

下面的例子中，我将演示如何配置 stat 面板，用你工作站上的 Grafana Agent 展示最近五分钟 CPU 使用率的当前值。本例使用 Prometheus 数据源，但你也可以用自己的数据源与指标来试验。

1. 登录你的 Grafana 账号。（如果还没有，可以[注册永久免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）
2. 点击 **Add Panel** 按钮并选择 **Stat** 选项，把 stat 面板加到 Grafana dashboard 上。
3. 为该 stat 面板选择 **Prometheus** 作为数据源。
4. 指定在所需时间范围内取出目标指标的查询。本例中指标名是 `instance:node_cpu_utilisation:rate5m`，时间范围是 **Last 5 minutes**。
5. 在「Value options」中选择 **last** 计算，并选择 **Numeric fields**，让面板只显示该指标的值。
6. 保存配置，观察 stat 面板中显示的最终值。

下图示意 interval 随缩放变化以及 instant 查询取值的差别：

```
   Zoom out（范围 1h）                      Zoom in（范围 5m）
   ┌──────────────────────────────┐        ┌──────────────────┐
   │  ·    ·    ·    ·    ·    ·  │        │ ·  ·  ·  ·  ·  · │
   │  每点跨度大，点数被自动降采样 │        │  每点跨度小      │
   └──────────────────────────────┘        └──────────────────┘
   range query：一堆点 → stat 用 last 取末点
   instant query：数据源只回 1 个点 → 更轻量

                  ┌─────────────────────────────┐
   range query ──▶│ stat 面板 + sparkline       │  背景可见历史曲线
                  └─────────────────────────────┘
                  ┌─────────────────────────────┐
   instant query ▶│ stat 面板（无 sparkline）   │  只有当前值
                  └─────────────────────────────┘
```

取舍很直接：要背景曲线就留 range 查询，只要一个数字就用 instant 查询。

> 💡 **译注**：Grafana 的 `last` 计算并非简单取最后一个点，而是按序列取末值后再合并；若某条序列在区间内被降采样（downsampled），取到的可能是降采样后的近似值。对精度敏感的场景，用 instant 查询把「取末值」这件事交给数据源做更稳妥。

Grafana 中的 stat 面板是个通用工具，可用于展示区间中的单个值。理解 stat 面板的基础、逐步配置并遵循最佳实践，你就能提升 Grafana 技能，有效分析与可视化数据。试试看，让你的 Grafana dashboard 更上一层楼！

## 来 Grafana 社区论坛参与讨论

如我们前面所提，这篇博客的灵感来自 Grafana 社区论坛上的一次讨论。我们非常感激社区的支持与反馈，所以请在这个[帖子](https://community.grafana.com/t/feedback-thread-how-to-easily-retrieve-values-from-a-range-in-grafana-using-a-stat-panel/105559?pg=blog&plcmt=body-txt)里分享关于本话题的任何补充技巧、反馈与其他问题。如果你还看到其他希望在博客上探讨的话题，也欢迎告诉我们！

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户数、长期保留以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- 从时间序列图到热力图再到 3D 图表，它提供了大量方式来理清复杂数据集
- 试着把时间范围调大（比如 30 天），看看数据是否落在范围之外
- 把 Standard Options No Value 设为更能描述「无数据」在你场景中含义的值。可以试试「0」「no errors」或「down」

**行文脉络**

- Grafana 中的区间查询（range query）是什么？
- 展示区间内的最新值
- 如何在 Grafana 中为当前值配置 stat 面板
- 来 Grafana 社区论坛参与讨论

*（本段由正文结构与核心要点自动整理。）*
