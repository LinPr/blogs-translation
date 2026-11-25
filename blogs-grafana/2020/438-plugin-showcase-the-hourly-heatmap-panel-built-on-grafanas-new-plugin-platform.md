# 插件展示：基于 Grafana 新插件平台构建的 hourly heatmap 面板

> 原文标题：Plugin showcase: The hourly heatmap panel, built on Grafana’s new plugin platform
> 原文链接：https://grafana.com/blog/plugin-showcase-the-hourly-heatmap-panel-built-on-grafanas-new-plugin-platform/
> 发布日期：2020-06-17

---

## 核心要点

- 起因是 2017 年 Petr Slavotinek 的 Carpet plot 插件已停止维护，作者用 Grafana 7.0 的 React 插件平台把它重写为 Hourly heatmap 面板。
- 与内置 heatmap 的核心差别只有一条：Hourly heatmap 把「一天中的小时」放在 Y 轴，内置面板做不到。
- 数据按 1 小时（或更短）分桶，每个桶映射到色带上的一个颜色，用于看出应用在一天里哪些时段流量高、哪些时段低。
- 相比 Carpet plot 新增两项社区要求的功能：跟随 dashboard 时区、可只显示指定时间段（working hours）。
- 支持 Grafana 7.0 的字段选项，因此同一面板可放多条查询，并对每条查询单独覆盖调色板或单位。
- 定位是 Carpet plot 的 drop-in 替代，但 1.0 之前功能与配置仍可能变动，建议先并行运行一段时间再切换。

## 导读

这篇是插件作者对 Hourly heatmap 的自我介绍，回答的是「Grafana 已经有 heatmap 了，为什么还要这个插件」。答案藏在坐标轴上：内置 heatmap 的 Y 轴是分桶区间，而这个面板把 Y 轴换成一天中的 24 个小时，于是「周二凌晨三点流量低谷」这类周期性规律一眼可见。文章交代了它的来历（接替停维护的 Carpet plot）、相对原版新增的时区与工作时段支持，以及作为 drop-in 替代的迁移建议与风险。读完你能判断自己的场景是否值得换，以及替换时该注意什么。

---

自从 Petr Slavotinek 在 2017 年做出 [Carpet plot 插件](https://github.com/petrslavotinek/grafana-carpetplot)以来，它一直是 Grafana 最受欢迎的几个社区插件之一。遗憾的是，尽管 Carpet plot 插件对很多用户依然有用，它已经不再维护了。

[Grafana 7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/) 带来了全新的基于 React 的插件平台，以及一组更好用的插件构建 API。由于我之前的一些项目里接触过 React，我写了自己的第一个 Grafana 插件，把原来的 Carpet plot 适配到新的插件平台上。

我把它命名为 [Hourly heatmap](https://grafana.com/grafana/plugins/marcusolsson-hourly-heatmap-panel)，这篇文章简要介绍一下它做什么、以及在什么场景下有用。

## 功能

如果你还没用过 Carpet plot 插件，可能会问：「Grafana 不是已经有内置的 heatmap 面板了吗？」答案是：有。

主要区别在于，Hourly heatmap 面板把一天中的小时数放在 Y 轴上，而内置的 heatmap 面板目前做不到这一点。

> 💡 **译注**：为什么内置 heatmap 做不到？它的 Y 轴不是任意维度，而是**数值分桶区间**本身——横轴是时间，纵轴是「这个时间段里有多少个样本落在区间 [a, b)」，本质是一张按时间排列的直方图。要把小时放上 Y 轴，就必须改成按「日期 × 小时」两个维度做 group by，再把结果摊成矩阵；这在 7.0 时内置面板的数据模型里没有对应的表达，只能由插件自己把 data frame 重组成二维网格再画。理解了这一点，也就明白它为什么不能简单理解为「内置 heatmap 的皮肤」：它换的是聚合维度，不是配色方案。

当一个系统持续运行、一天中各个时段都有活动时，Hourly heatmap 就很好用。它把数据按 1 小时（或更短）分桶，再把每个桶映射到光谱上的一个颜色。颜色告诉你应用在哪些小时处于高流量、哪些小时处于低流量。

下图对比两种面板的坐标轴语义：

{{< figure src="/images/posts/grafana/438-plugin-showcase-the-hourly-heatmap-panel-built-on-grafanas-new-plugin-platform/01-axis-compare.svg" caption="内置 heatmap 的 Y 轴是数值分桶区间，横轴为时间；Hourly heatmap 把 Y 轴换成一天中的小时、X 轴换成日期，于是「每天几点流量高」直接成为可读的二维图。" >}}

让我展示一下具体含义。下图是一个用最近 7 天数据绘制的 hourly heatmap 示例。偏暖的颜色表示流量更高，偏冷的颜色表示流量较低。

> 原文此处为最近 7 天的 hourly heatmap 示例截图。

Hourly Heatmap 插件不只包含 Carpet plot 的全部原有功能，我还加了两个社区要求的新功能：

- **时区**：hourly heatmap 现在使用 dashboard 设置的时区。
- **工作时段**：可以把面板配置成只显示某个区间内的数据。当你的应用在夜间几乎没有活动、而你希望更有效地利用屏幕面积时，这就很有用。

该面板同样支持 Grafana 7.0 引入的新字段选项。由于支持字段选项，你现在可以在同一个面板里放多条查询。你也可以覆盖调色板、或每条查询使用的单位这类设置。

## 上手

Hourly heatmap 面板的定位是 Carpet plot 插件的 drop-in 替代。如果你已经在 Grafana 7.0 上使用 Carpet plot 插件，应该只需要很小的改动就能换过来。

话虽如此，可能仍有些残留的 bug 和问题，所以建议先让 Hourly heatmap 和 Carpet plot 并行跑一段时间，确认它的表现符合你的预期。如果不符合，请把发现的问题报到 [GitHub 项目页](https://github.com/marcusolsson/grafana-hourly-heatmap-panel)。请记住，在 1.0 版本之前，部分功能与配置仍可能变化。

我要感谢 Petr Slavotinek 做出了这个原始插件。像 Carpet plot 这样的贡献，正是社区用新的可视化和数据源集成来扩展 Grafana 的绝佳范例。

如果你想开始为 Grafana 构建自己的插件，请参阅 [Build a plugin](https://grafana.com/docs/grafana/latest/developers/plugins/) 页面，也可以观看 Dominik Prokop 在 GrafanaCONline 上关于 Plugins for Grafana 7.0 的演讲：

---

## 总结

- **差异只在坐标轴上**：这个插件不是「更好的 heatmap」，它解决的是「按一天中的小时观察周期性」这一个特定需求；Y 轴为时间桶的场景仍该用内置面板。
- **它是接替品，也是重写品**：功能对标已停维护的 Carpet plot，但代码运行在新插件平台上，旧插件的 bug 不会被带过来——也不会被继承修复。
- **迁移策略是并行观察**：作者自己建议先同时跑两个面板比对，因为 1.0 之前配置项还可能变动，直接切换有返工风险。
- **注意时区语义的变化**：面板跟随 dashboard 时区，跨时区团队看同一张图时，「凌晨 3 点」对每个人的本地含义不同，排查前先确认时区设置。
- 一句话：一个把「周期性流量」摊平在 24 小时坐标上的小插件，顺手示范了 Grafana 7.0 插件平台的上手成本有多低。
