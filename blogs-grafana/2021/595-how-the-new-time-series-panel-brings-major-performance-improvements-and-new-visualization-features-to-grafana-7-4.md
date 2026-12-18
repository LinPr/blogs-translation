# 新的 Time series 面板如何为 Grafana 7.4 带来大幅性能提升和新可视化特性

> 原文标题：How the new time series panel brings major performance improvements and new visualization features to Grafana 7.4
> 原文链接：https://grafana.com/blog/how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4/
> 发布日期：2021-02-11

---

## 核心要点

- Grafana 7.4 引入下一代图形面板 Time series panel（beta），沿用 Grafana 7.0 的面板架构，并接入了 field options、overrides 和 transformations。
- 渲染引擎从 jQuery Flot 换成 [uPlot](https://github.com/leeoniya/uPlot)，这是「大幅性能提升」的直接来源。
- 旧 Graph 面板的绝大部分功能做了自动迁移，例如把序列覆盖设成虚线的配置切到新面板后依然是虚线；目标是到年内发布的 Grafana 8.0 接近功能完整。
- 原本集中在 Panel options 的配置被移到 field options 和 overrides，因此每一项都能被逐字段覆盖定制。
- 新增能力包括：smooth/stepped 插值、按数据密度自动决定是否显示数据点、hue 与 opacity 两种渐变填充、不限数量的 y 轴（每个单位一条，可左右放置）、soft min/max、以及用 `Fill below to` 做 bands。
- y 轴刻度还能用 value mappings 自定义，解决「同一个图里不同量纲共用一个轴」的老问题。

## 导读

Grafana 里用得最多的面板一直是 Graph，而它背后的 Flot 越来越撑不住高密度时间序列。这篇官方说明讲的是 7.4 里接替它的 Time series panel：渲染换 uPlot、配置模型换 field options，同时补上社区喊了多年的几项可视化能力。读完你会知道升级后哪些配置会自动迁过来、哪些新选项值得马上用，以及为什么「soft min/max」和「不限 y 轴数量」这类细节比看起来重要。

---

在 Grafana 7.0 中，我们引入了[新的面板架构](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)，用来增强使用体验和可视化选项，并在整个 Grafana 中提供更一致的体验。

在 [Grafana 7.4](https://grafana.com/get/?utm_source=blog&utm_campaign=v74&pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text) 中，我们在这个基础上做了扩展，推出了下一代图形面板，名为 [Time series panel](https://grafana.com/docs/grafana/latest/panels/visualizations/time-series/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)，目前处于 beta 阶段。Time series 面板使用 Grafana 7.0 的面板架构，并与 field options、overrides 和 transformations 集成。

在底层，我们在 Grafana 7.4 中把渲染从 jQuery Flot 库换成了 [uPlot 库](https://github.com/leeoniya/uPlot)，以实现高性能可视化。

我们同时把现有 Graph 面板可视化中的大部分功能无缝迁移到了 Time series 面板。举个例子：如果你在现有 Graph 面板里创建了一个序列覆盖（series override），把某个序列显示为虚线，那么有一个迁移逻辑会确保你切换到 Time series 面板之后，图上的线依然是虚线。我们的计划是引入更多这类「under-the-hood」的迁移，好让今年晚些时候发布的 Grafana 8.0 具备接近完整的功能。

在 Time series beta 面板里，我们还把原本出现在 Panel options 下的配置移到了 [field options and overrides](https://grafana.com/docs/grafana/latest/panels/field-options/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)。这些改动不仅提供了更流畅的使用体验，还让这些功能可以被覆盖和按需定制。

![两代图形面板的差别：渲染引擎从 jQuery Flot 换成 uPlot，配置入口从 Panel options 移到按字段生效的 field options 与 overrides，旧面板的序列覆盖由迁移逻辑自动翻译。](/images/posts/grafana/595-how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4/01-panel-migration.svg)

除了显著的性能提升，我们还引入了新的可视化特性，回应[社区](https://github.com/grafana/grafana/issues/27848)里呼声很高的需求，包括新的 smooth/line 插值模式、按数据密度自动显示数据点、新的渐变填充模式（包括柱状）、柱状描边、不限数量的 y 轴、soft min 与 max 控制，以及 bands。下面逐个介绍。

> 💡 **译注**：为什么要换掉 Flot？Flot 是 2007 年就出现的 jQuery 绘图库，按点逐个绘制、大量状态挂在 JS 对象上，数据点一多，交互（缩放、十字线、刷选）就会掉帧。uPlot 是专为高密度时间序列重写的轻量 canvas 库，绘制路径更短、内存占用更低，Grafana 7.4 因此才能在同一套面板里做到 30 fps 的流式刷新。换引擎而不是优化旧引擎，原因是两者的绘制模型不同，性能差距不是靠调参能补上的。

## 线插值模式

这个新选项让你可以用自己选择的插值模式来渲染线条。平滑（[功能请求](https://github.com/grafana/grafana/issues/4303)）和对阶梯线的控制（[功能请求](https://github.com/grafana/grafana/issues/6986)）是图形可视化新增的能力，回应了社区中呼声很高的需求。

## 线条样式控制

易用的线条样式设置让你可以用自定义线型区分不同序列。

## 自动数据点密度

**Show points** 选项用于控制数据点是否可见。把它设为「Auto」时，Grafana 会依据可视化中的数据点数量来优化数据点的显示：如果密度过大，Grafana 默认隐藏数据点；当你把图放大时，数据点就会开始出现。

效果就是：数据点极密时图上只有连续的线，看不到点；放大到点密度降下来，数据点才逐一亮起。

## 多 y 轴与 y 轴刻度值映射

得益于新的面板架构，Time series 面板与 value mappings、unit 配置无缝集成，从而支持带位置控制的多个 y 轴（[功能请求](https://github.com/grafana/grafana/issues/7397)），以及基于序列值自定义 y 轴刻度。

**多 y 轴：** 每一种不同的单位各得一条 y 轴，轴的位置可以设为左侧或右侧。

同理，y 轴刻度上的数值也可以走 value mappings，把刻度直接画成可读的标签，而不必再靠单位后缀去猜。

## 渐变填充模式

新增了一个控制可视化数据渐变类型的选项，帮用户在 Grafana 里做出更漂亮的图。

Hue 渐变让填充色在色相上过渡，视觉上更抢眼；Opacity 渐变则保持同一个色相、只改变透明度，适合叠在多条曲线之下当背景带，不会盖住别的序列。

## Soft min 与 max 轴限制

这是一个呼声很高的[功能请求](https://github.com/grafana/grafana/issues/979)：当数据整体平坦时，这两个设置可以防止细小的抖动被放大成山峰。另外，基于标准 min 和 max 字段选项的 hard min 与 max，也可以通过把超过阈值的尖峰裁掉，避免间歇性尖刺把有用的细节压平。

> 💡 **译注**：soft 与 hard 的区别在于「是否改数据」。soft min/max 只影响坐标轴的绘制范围，数据本身不动，所以超出范围的点会被画到轴外、曲线被裁切但仍参与图例与统计；hard min/max 则是在渲染前把超出阈值的值截断，曲线会贴着阈值走。前者适合「让平坦区域看得出波动」，后者适合「别让一个尖刺把整张图压成一条线」——用错会把异常值藏起来，排障时容易误判。

## Bands 支持

新选项 **Fill below to** 以 field option override 的形式提供，让 bands 的配置变得简单。

想看到这些特性的实际效果，可以看这个[展示新 Time series 面板的 demo 仪表盘](https://play.grafana.org/d/nP8rcffGk/1-new-features-in-v7-4?orgId=1)。关于 Time series 面板配置的更多信息，请参考[文档](https://grafana.com/docs/grafana/latest/panels/visualizations/time-series/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)。

Time series 面板建立在新图形面板架构之上，这套架构将使我们能把柱状图、散点图以及更多类型的高性能可视化带到 Grafana 中。敬请期待！

*开始使用 Grafana 最简单的方式是 Grafana Cloud，它把* *[Prometheus](https://grafana.com/oss/prometheus?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)**、* *[用于日志的 Loki](https://grafana.com/oss/loki/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)**、以及* *[用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)* *放在一起，而且我们* *[最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7-4&plcmt=in-text)**。如果你还没在用 Grafana Cloud，* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)* *，看看哪个套餐适合你的场景。*

---

## 总结

- **性能问题的根在渲染引擎，不在配置**：7.4 的提速来自 Flot → uPlot 的替换，因此老面板切过去后，即便配置一模一样，缩放与刷新的手感也会明显不同。
- **迁移是渐进的，别指望一步到位**：虚线这类序列覆盖会自动翻译，但官方明确说完整功能要到 Grafana 8.0，7.4 的 Time series 仍是 beta，关键面板上线前最好先复制一份对照着看。
- **配置模型变了，思路也要跟着变**：从前在 Panel options 里一次性设好的东西，现在写进 field options 或 overrides，好处是可以只对某一条序列生效——多 y 轴就是靠「每个单位一条轴」这个字段级规则实现的。
- **soft min/max 与 hard min/max 不可混用**：前者只改坐标轴范围、不改数据，后者会裁掉超阈值的点；把 hard 用在异常检测的图上，等于把要看的尖峰主动藏起来。
- **Bands 靠 `Fill below to` 这个 override 实现**：两个序列之间的填充不需要额外插件，但要求参与填充的序列在同一个 panel 且字段名可对应。
- 一句话：这次升级换的是画布和配置语言，补的是社区攒了五六年的可视化需求。
