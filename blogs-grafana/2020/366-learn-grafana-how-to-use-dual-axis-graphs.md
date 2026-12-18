# 学 Grafana：如何使用双轴图

> 原文标题：Learn Grafana: How to use dual axis graphs
> 原文链接：https://grafana.com/blog/learn-grafana-how-to-use-dual-axis-graphs/
> 发布日期：2020-03-11

---

## 核心要点

- 双轴图（dual axis graph）的唯一正当用途，是把**量级不同或单位不同**的两条序列放进同一张图比较趋势，而不是比较它们的绝对高度。
- 启用方式只需两步：点图例里的彩色线条 → `Y-Axis` 标签页 → 勾选 `Use right y-axis`，之后两个轴的单位和范围可独立配置。
- 双轴最大的坑是「造出并不存在的相关性」：两个轴的刻度和基线可以各自任意设定，同一份数据几乎能配出任何叙事。
- 降低误读有两个动作：用 series overrides 给右轴序列换视觉样式（点、线宽），以及在 `Axes` → `Y-axis` 里打开 `Align` 把两个轴对齐到 0。
- 官方在文首补了更新说明：现在加第二/第三轴的首选做法是**field override** 定制 Y 轴，而不是图例弹窗里的老开关。

## 导读

这篇文章回答一个新手常见困惑：图表面板里那个「Right Y」到底是干什么用的，为什么开了它图却毫无变化。答案是——它只对「两个量级或单位不同的序列需要同图对比趋势」这一种场景有意义，而且一旦用错，它比单轴图更容易骗人。读完你会掌握开启右轴的具体步骤、两个真实可用的场景（延迟与流量、绝对用量与百分比），以及三条把双轴图从「误导」拉回「可用」的实践约束。

---

> ***更新***：*现在为图表添加第二（或第三）个轴的首选做法，是创建一个* *[field override](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-overrides/?pg=learn-grafana-how-to-use-dual-axis-graphs&plcmt=in-text)* *来定制* *[Y-axis 设置](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=learn-grafana-how-to-use-dual-axis-graphs&plcmt=in-text#multiple-y-axes)**。可以* *[在这里](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-overrides/?pg=learn-grafana-how-to-use-dual-axis-graphs&plcmt=in-text#example-2-format-temperature-and-humidity)* *看到一个示例* *。*

你已经在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里搭好了第一批图表面板。你想再往深走一点，翻看可视化设置，发现了 X 轴和 Y 轴的配置项。然后你撞上了「Right Y」轴的配置，心里冒出一个问题：「我到底*为什么*需要一个额外的 Y 轴？」

你把它来回开关、改了几项设置，可图却毫无变化。这算怎么回事？

别慌。本文属于 *Learn Grafana* 系列——这个系列讲怎么搭[动态](https://grafana.com/blog/2020/06/09/learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/?pg=blog&plcmt=body-txt)且[高效](https://grafana.com/blog/2020/10/14/learn-grafana-share-query-results-between-panels-to-reduce-load-time/?pg=blog&plcmt=body-txt)的 dashboard——下面我们就来讲讲 Grafana 里的*双轴图*，以及什么时候该用它。

## 配置双轴图

双轴图借助第二个 Y 轴，让你比较**量级或单位不同**的时间序列之间的*趋势*。

设想你想确认一件事：某个服务的响应时间，和它所在机器的 CPU 负载之间有没有相关性。把左轴留给响应时间、右轴留给负载，你就能回答这样的问题：**每核 CPU 负载超过 1.0 时，响应时间会受影响吗？**

要创建双轴图，先把一条时间序列指派到右 Y 轴：

1. 在面板图例里，点击该时间序列名称旁边的彩色线条。
2. 在颜色弹窗里点 `Y-Axis` 标签页，启用 `Use right y-axis`。

面板会把这个序列的图例移到右侧，并画出右 Y 轴。你也可以分别配置每个轴的单位和范围。

现在你知道了怎么创建双轴图，接下来看几个它确实好用的例子。

## 寻找相关性

你正在排查性能问题，想知道流量上升是否会对延迟产生负面影响。你把图配置成左轴显示流量、右轴显示延迟。

在下图中，请求数用点表示，延迟用线填充表示。由此我们可以判断：即使流量稳定在约 **1600 请求/分钟**，仍有若干请求的耗时超过 **2 秒**。

另一个例子：你想看出 CPU 负载与内存使用之间是否存在关系。

## 资源利用率

另一个用例是把资源的**绝对用量**和它的**利用率**画在一起——比如「磁盘已用 80%」。

下面的例子在左轴显示以字节计的*绝对*内存用量，在右轴显示以百分比计的*相对*用量。

这样既能最大化绝对用量在纵向上的分辨率，又能让人一眼看出它相对于可用资源占了多少。

如果你只监控一台机器，把左轴的 Y-max 设成那台机器安装的内存总量，也能达到同样效果。但对于内存配置各不相同的集群，你可能没法给所有资源设一个统一的 Y-max。

## 使用双轴图的风险

双轴图*确实*有用，但它不太直观，而且极易被误用。图里塞进太多信息，本就有掩盖信息的风险；用双轴时这个风险更大。举例来说，你本质上是在同一块画布上叠画两张图，于是很难分辨哪条序列属于哪个轴。

虽然双轴图理解起来容易出岔子，但我们仍有几件事可以改善现状。

### 加大序列之间的对比

要让人更容易分辨哪个序列属于哪个轴，就给每个轴用不同的可视化选项。可以试试让属于右 Y 轴的序列用点表示，或者换一种线宽。

Grafana 里大多数可视化设置会作用于图中的所有序列。要针对特定序列改可视化选项，请参考 [series overrides](https://grafana.com/docs/grafana/latest/features/panels/graph/?pg=learn-grafana-how-to-use-dual-axis-graphs&plcmt=in-text#series-overrides)。

### 对齐基线

由于两个轴的刻度和基线可以各自独立变化，同一份数据集能被讲成截然不同的故事——本质上是在**凭空制造**一个原本不存在的相关性。

举个例子：只要改刻度、改基线，就能让两条序列看起来以相同的速率上升。稍作调整，这张图几乎能迎合任何叙事。

> 💡 **译注**：这就是双轴图在统计上最危险的地方——它把「视觉斜率」变成了一个可调参数。单轴图里两条线的相对高差受同一个刻度约束，读者可以信任「A 高于 B」；双轴图里每个轴的 min/max 都是人手设的，两条线的相对位置几乎不含信息。所以正确的读法是**只看形状与拐点是否同步**（趋势相关），绝不比高度和斜率——这也是后文「避免比较不同 Y 轴上序列的高度与斜率」那条建议的由来。

（关于双轴图风险的更多内容，可以看这篇博客：[Why not to use two axes, and what to use instead](https://blog.datawrapper.de/dualaxis/)。）

所以使用双轴图表时要小心。既然每个轴的量级和最小值都可以任意设定，它们很容易变得具有误导性。

减少歧义的一个办法是把两个轴都对齐到 0：在 **Visualization settings** -> **Axes** -> **Y-axis** 中启用 **Align**。

![双轴图的取舍：只有当两条序列量级或单位不同、且你只关心趋势是否同步时才用它；一旦开始比较高度与斜率，图就已经在骗人了。](/images/posts/grafana/366-learn-grafana-how-to-use-dual-axis-graphs/01-decision.svg)

## 小结

双轴图是一把双刃剑。用得不对，弊大于利。以下是负责任地使用双轴图的几条最佳实践：

- 当你要比较的序列**量级不同**或**计量单位不同**时，才使用双轴图。
- 避免比较分处不同 Y 轴的序列的**高度和斜率**，因为这些都能通过调整各轴的最小/最大值来改变。
- 用 series overrides 给不同序列设置不同的可视化选项，让人更容易看懂哪个序列属于哪个轴。

## 了解更多

想更充分地使用 Grafana，可以看我的 *Learn Grafana* 系列里更多易上手的指南：

- [如何在动态 dashboard 中自动重复 row 和 panel](https://grafana.com/blog/2020/06/09/learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/?pg=blog&plcmt=body-txt)
- [如何在 Grafana 7.0 中构建散点图插件](https://grafana.com/blog/2020/06/24/learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7.0/?pg=blog&plcmt=body-txt)
- [在面板之间共享查询结果以缩短加载时间](https://grafana.com/blog/2020/10/14/learn-grafana-share-query-results-between-panels-to-reduce-load-time/?pg=blog&plcmt=body-txt)

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 dashboard、metrics、logs 和 traces 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的付费方案。现在就开始* *[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)* *吧！*

---

## 总结

- **判断标准只有一条**：两条序列是否量级或单位不同。同量纲的两条线硬上双轴，只会让人误读相对大小。
- **只读趋势，不读高度**：双轴图上唯一可靠的信号是拐点是否同步；高度、斜率、面积比都受轴的 min/max 摆布，随时可以被「调」出来。
- **`Align` 是止损而不是解药**：把两个轴对齐到 0 能消除一部分错位错觉，但它改变不了「两个轴各自独立标定」这个根本前提。
- **注意版本差异**：文中步骤是 2020 年图表面板（Graph 面板）的路径，后续版本推荐用 field override 配多 Y 轴，按老步骤找不到入口时不要以为是 bug。
- **单机场景有更简单的解法**：如果只是要看「用量 vs 总量」，把左轴 Y-max 固定为机器总容量即可，不必引入第二根轴。
- 一句话：双轴图是「趋势比较器」，不是「大小比较器」，用错方向它立刻变成一台制造相关性的机器。
