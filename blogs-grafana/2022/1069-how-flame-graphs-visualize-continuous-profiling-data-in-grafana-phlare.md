# 火焰图如何把连续性能剖析数据可视化：Grafana Phlare 的实现

> 原文标题：How flame graphs visualize continuous profiling data in Grafana Phlare
> 原文链接：https://grafana.com/blog/how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare/
> 发布日期：2022-12-06

---

## 核心要点

- 火焰图是 Grafana 新增的一种可视化类型，直接内置在 Grafana core 里，用来呈现 Grafana Phlare 采集的连续性能剖析（continuous profiling）数据。
- 纵轴是调用栈深度、横轴是资源占比：越往下栈越深，块的宽度就是该函数及其子调用消耗的资源总量。
- 颜色只编码「该块的总值」——根块红色占满整宽，越往下按总值递减转为橙、再转为黄，不是错误状态标记。
- 点击任意块可把它放大到 100% 宽度，横轴重新归一，方便在子树内部比较占比；悬停可看 self 值与 sample 值。
- 火焰图旁边配有 top 表，三列为 symbol / self / total，默认按 self 排序，点行会把该 symbol 加入搜索并在图上高亮。
- 搜索框会把不匹配标签的块涂成中性色，只留下命中项，在 `connect-go` 这类同名函数遍布调用栈时尤其有用。

## 导读

Phlare 是 Grafana Labs 在 2022 年底开源的连续性能剖析数据库，数据采集和存储的问题解决之后，接下来要回答的是「怎么才看得懂」。这篇文章专门讲可视化那一端：Grafana 里新增的火焰图面板如何把一坨 profile 采样渲染成一棵可交互的调用树，纵轴横轴各自编码什么，点击聚焦和搜索高亮分别解决什么问题，以及为什么旁边还要放一张 top 表。篇幅不长，但把「看图读性能」这件事的规则讲清楚了。

---

我们最近发布了一个新的开源项目：[Grafana Phlare](https://grafana.com/oss/phlare/?pg=blog&plcmt=body-txt)。这个高可用的连续性能剖析数据源直接内建在 Grafana core 里，让你能无缝地监控剖析数据。

借助[连续性能剖析](https://grafana.com/blog/2022/07/08/how-continuous-profiling-can-help-track-resource-usage-reduce-latencies-and-more/?pg=how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare&plcmt=in-text)，你可以看到应用的哪些部分占用了最多资源。然后你可以用这些数据做必要的调整来降低消耗，也就等于降低成本。如果你在用 CI/CD，还可以用连续性能剖析对比不同版本，看性能有没有提升。

但这些数据在屏幕上是怎么可视化的？这篇文章会介绍我们给 Grafana 新增的一种可视化类型——火焰图，也会讲讲我们如何用火焰图查看连续性能剖析数据。

## 火焰图如何可视化连续性能剖析数据

在 Grafana Labs，我们在用户界面里用火焰图来[可视化连续性能剖析数据](https://grafana.com/blog/2022/11/02/announcing-grafana-phlare-oss-continuous-profiling-database/?pg=how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare&plcmt=in-text)。火焰图已经成为表现 profile 层级结构的事实标准，能让人一眼看出应用里的函数调用栈。

沿垂直轴往栈的更深处走，我们能看到哪些函数正在被调用，以及它们消耗了多少资源。

火焰图顶部那一块是红色的，颜色取决于块的总值。这是根块，其他所有块都是它的子块，因此它自然占据火焰图的整个宽度。随着我们往栈的更深处走，颜色会依据每个块的总值变成橙色、最终变成黄色。

![火焰图的两个轴与一套配色：纵向每下一层就是更深一帧调用，横向宽度是该帧自身开销加上全部子调用的资源量，根块铺满整宽，往下按总值由红转橙再转黄。](/images/posts/grafana/1069-how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare/01-flame-structure.svg)

## 我们的火焰图是怎么工作的？

有了火焰图，你就知道系统里哪些函数消耗资源最多。你能看到调用栈的层级结构，进而下钻到系统里执行时间最长的那些区域。

点击一个块，会聚焦到该块及其下方的所有块。这样你就能看到这个父函数正在调用哪些子函数，从而收窄观察范围。你可以按需要重复任意多次，以便更好地总览系统的资源消耗，或找出那个占用资源超出预期的函数。

做这些操作时，你依然能看到调用栈里的所有函数，只是火焰图的宽度会重新调整，让你点击的那个块占据 100% 的宽度。这样能更好地呈现该函数的规模，以及它相对于调用栈上下其他函数所消耗的资源量。

（原文在这一段之后是若干张界面截图，用于演示悬停、搜索与 top 表的实际操作；staging 抓取时未保留这些图片，以下按原文描述说明。）

你也可以把鼠标悬停在一个块上，查看它的更多细节，比如它的 self 值或 sample 值。

还有一个顺手的搜索输入框，可以用来收窄你要找的东西。原文示例里搜的是 `connect-go`。火焰图的做法是：把标签里不含搜索文本的块涂成更中性的颜色，方便我们看清结果——这样只有真正命中的块被高亮出来，供我们细看。

> 💡 **译注**：这里要区分三种数值，否则很容易读错图。**total** 是「该函数及其全部子调用」的总耗时，它决定块的宽度；**self** 是「只有这个函数自己执行、没有进入任何被调函数」的时间，也就是叶子部分的宽度；两者之差就是子调用的开销。所以一个 `total` 很大但 `self` 很小的函数，通常不是优化对象——真正该动手的是它调用的某个子函数。搜索时被降为中性色的块并非被过滤掉，只是失去了视觉权重，这也解释了为什么聚焦之后仍能看到完整的栈。

## 等等，还有更多！

我们还在火焰图旁边提供了一张 top 表。两者可以同时查看，也可以单独查看。

顾名思义，top 表让你用更简单的格式来看数据——一张表格！表里有三列：[symbol、self 和 total](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/?pg=how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare&plcmt=in-text#data-api?pg=blog&plcmt=body-txt)。默认按 self 排序，但你只要点击表里其他任意一列就能改排序。

你也可以点击 top 表里的一行，把它加入搜索，并在火焰图里高亮它的 symbol。当你想在 top 表里定位某个 symbol、又在火焰图里看清它时，这会方便很多。

## 下一步

我们一直在改进 Grafana Phlare，所以请留意后续版本。话说回来，Grafana Labs 也非常感谢收到的任何功能请求、改进建议或 bug 修复。欢迎发起 [discussion](https://github.com/grafana/grafana/discussions)，或者带着你的想法开一个 [issue](https://github.com/grafana/grafana/issues)！

另外，如果你有任何问题，可以在 [Slack](https://grafana.slack.com/?pg=blog&plcmt=body-txt) 的 #phlare 频道找到我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **火焰图回答的是「资源花在哪条调用路径上」**，它的编码规则只有两条：纵向深度表示栈深，横向宽度表示资源占比。理解这两条就能读懂任何一张火焰图，不必记住配色。
- **颜色是冗余信息，别当成告警**。红→橙→黄只映射块的总值，同一个函数在不同图里颜色可能不同，唯一稳定的读法是看宽度。
- **点击聚焦 = 横轴归一化**。它的价值不是「隐藏其他函数」，而是把子树内部的占比放大到可比较的尺度；代价是失去了与全局的绝对比例，比较时要把这一点记在心里。
- **搜索与 top 表是同一件事的两种入口**：搜索在图上做视觉降权，top 表在数值上做排序；点表格行联动高亮，是两者之间最省事的工作流。
- **这套体验依赖 Phlare 的数据模型**：symbol、self、total 三列能直接给出来，是因为 profile 本身按调用栈聚合成树；换成原始采样数据，这些列都得自己算。

一句话概括：火焰图把「性能剖析」从一堆数字变成一棵可点、可搜、可比的调用树，而读懂它的关键始终是宽度而非颜色。
