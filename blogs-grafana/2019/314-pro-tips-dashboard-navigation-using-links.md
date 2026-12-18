# 实战技巧：用 Links 做 dashboard 导航

> 原文标题：Pro Tips: Dashboard Navigation Using Links
> 原文链接：https://grafana.com/blog/pro-tips-dashboard-navigation-using-links/
> 发布日期：2019-12-11

---

## 核心要点

- Grafana 有三种 link：**Dashboard Links**、**Panel Links**、**Data Links**，都挂在 dashboard 上，区别只是作用范围和能携带的上下文粒度。
- Dashboard Links 在 **Dashboard settings → Links** 配置，可选「带上当前时间范围和模板变量」，点击后就落到另一张图的同一上下文；位置在 dashboard 右上角。
- Panel Links 按面板配置，出现在面板左上角，专治「高层总览图上有多个系统、不知道点哪个下钻」的问题；URL 字段里按 **Ctrl + Space** 可插入模板变量。
- Data Links 是 6.3 新增，位于 **Visualization → Data Links**，能把 series 名甚至鼠标所在点的值带进链接；当时只支持 Graph、Gauge、Bar Gauge 三种可视化。
- 选型口诀：全局跳转用 Dashboard Link、按系统下钻用 Panel Link、按具体序列/数据点下钻用 Data Link。
- 附带技巧：在任何页面按 **S** 再按 **O**，直接打开 dashboard 搜索。

## 导读

这篇文章解决的是一个很具体的体验问题：好的 dashboard 只回答一组相关问题，因此一张图讲不完整个故事，你就得在几张图之间来回跳，而每次跳过去都要重新设一遍时间范围和变量，上下文一丢，看数据的效率就没了。Grafana 的答案是三种 link，作者按「作用范围从大到小」逐一讲了配置入口和适用场景。读完你能判断自己团队的导航问题该用哪一种 link 修，也知道了两个容易被忽略的细节：Dashboard Link 能带着时间范围和变量走，以及 Panel Link 的 URL 里可以按 Ctrl + Space 插变量。

---

好的 dashboard 只回答一小组相关的问题。如果你试图在一张 dashboard 里回答太多问题，它就会变得过分复杂。结果是，单张 dashboard 往往讲不完整个故事。于是你最终要在好几张之间来回切，而每次需要某张特定 dashboard 时都要重新搜一遍，效率相当低。

幸运的是，在 dashboard 之间导航是有一些「小抄」的。

先说个入门技巧：你知道不管在哪个页面，按键盘上的 **S** 和 **O** 就能搜索 dashboard 吗？

本文我们来看看如何用 *links* 在常用的 dashboard 之间导航。Link 让你能为其它 dashboard 甚至外部网站创建快捷方式。

Grafana 支持三种 link：Dashboard Links、Panel Links 和 Data Links。它们都可以在 dashboard 里配置。

## Dashboard Links

假设你有一张展示各服务 HTTP 请求速率和错误的 dashboard。你放大了某个出现若干错误的区间，怀疑这和底层硬件有关。用 Dashboard Links，你可以创建一条指向「这些服务所在主机的资源使用情况」dashboard 的快捷方式。

创建 Dashboard Link 时，你可以选择带上当前时间范围和当前模板变量，从而直接跳到另一张 dashboard 里的同一上下文。这样你就不必担心自己看的是不是对应那段时间的数据。

它们也可以当作外部系统的快捷方式，比如[带着当前 dashboard 名去提一个 GitHub issue](https://github.com/grafana/grafana/issues/new?title=Dashboard%3A%20HTTP%20Requests)。

要添加 Dashboard Link，进 **Dashboard settings** → **Links**，点 **New**。添加之后，它会出现在 dashboard 的右上角。

想看 Dashboard Links 的实际效果，可以打开[这个 demo](https://play.grafana.org/d/rUpVRdamz/dashboard-links-with-variables?orgId=1)。

## Panel Links

多数时候，Dashboard Links 就足够满足你在 dashboard 之间跳转的需要了。但想象你有一张高层总览 dashboard，上面几个面板分别代表不同系统，而你想为每个系统跳到各自独立的 dashboard。用 Dashboard Links 时，到底该点哪个链接才能下钻到那个服务，并不总是显而易见。这时改用 Panel Links，从特定面板创建链接。这样那个系统的下钻链接就好找了。

每个面板可以有自己的链接集合，会显示在面板的左上角。要添加 Panel Link，打开面板设置里的 **General** 标签页，找到 Panel Links 区域。

你甚至可以插入可用的模板变量之一：在 **URL** 字段里按 **Ctrl + Space** 就能看到可用变量。把模板变量加进 Panel Link 后，链接会把用户送到正确的上下文，相关变量已经设好。你甚至可以[控制时间范围](https://grafana.com/docs/grafana/latest/reference/timerange/?pg=pro-tips-dashboard-navigation-using-links&plcmt=in-text#controlling-time-range-using-url)，确保用户放大到了正确的数据区间。

想看 Panel Links 的实际效果，可以打开[这个 demo](https://play.grafana.org/d/000000156/dashboard-with-panel-link?orgId=1)。

## Data Links

Data Links [是最近才加进 Grafana 的](https://grafana.com/blog/2019/08/27/new-in-grafana-6.3-easy-to-use-data-links/?pg=pro-tips-dashboard-navigation-using-links&plcmt=in-text)，它让你的链接能携带更细粒度的上下文：你可以创建包含 series 名、甚至包含光标所在数值的链接。目前 Data Links 只在 Graph、Gauge 和 Bar Gauge 三种可视化里支持。

要添加 Data Link，进面板设置里的 **Visualization** 标签页，找到 **Data Links** 区域。在图上点某个数据点就能访问 Data Links，链接会出现在右键菜单里。

> 💡 **译注**：三种 link 的本质区别是「链接在什么位置被求值」。Dashboard Link 和 Panel Link 是 dashboard JSON 里的静态字符串，渲染时就定型了，所以它们只能引用模板变量这种「整页级」的上下文；而 Data Link 挂在数据点上，点击时才求值，因此能拿到 series 名、该点的时间戳和数值——这也是它只支持 Graph / Gauge / Bar Gauge 的原因：只有这几种图形有「一个可点击的数据点」这个概念。想理解为什么 Table 面板要等到后面的版本才支持 Data Links，答案就在这里。

想看 Data Links 的实际效果，可以打开[这个 demo](https://play.grafana.org/d/ZvPm55mWk/new-features-in-v6-3?orgId=1&fullscreen&panelId=27)。Data Links 的更多信息请参考[文档](https://grafana.com/docs/grafana/latest/features/panels/graph/?pg=pro-tips-dashboard-navigation-using-links&plcmt=in-text#data-link)。

## 该用哪一种？

要弄清楚你的 Grafana 该用哪种 link，先从搞清楚自己现在是怎么在 dashboard 之间导航的开始。如果你经常在一组固定 dashboard 之间跳来跳去，又总是苦于找不到对应的上下文，link 就能帮你优化工作流。

下一步是确定哪种 link 类型适合你的工作流。尽管 Grafana 里所有 link 类型都是用来创建指向其它 dashboard 或外部网站的快捷方式，但它们工作的上下文不同：

- 如果这个链接和 dashboard 里的大多数（如果不是全部）面板都有关，用 Dashboard Link。
- 如果你想下钻到特定面板，Panel Links 是你的朋友。
- 如果你想下钻到某个特定 series、甚至某个单点数据，你会想用 Data Links。

记得常回来看看更多改进 Grafana 工作流的方法！

---

下面这张图把三种 link 的挂载位置和上下文粒度放在一起对照：

![三种 link 的作用范围：Dashboard Link 挂在整页、带时间范围与模板变量；Panel Link 挂在单个面板、可插模板变量；Data Link 挂在数据点上、能取到 series 名与该点数值。](/images/posts/grafana/314-pro-tips-dashboard-navigation-using-links/01-link-scope.svg)

## 总结

- **先诊断再选型**：如果痛点是「每次都要重新搜 dashboard」，缺的是 Dashboard Link；如果是「总览图点下去落错地方」，缺的是 Panel Link；如果是「看到某个尖峰想查那条具体序列」，缺的是 Data Link。
- **上下文能不能带过去，是这套机制的核心价值**：Dashboard Link 默认可以勾选携带时间范围和模板变量，这一条比「少点两次鼠标」重要得多——它保证下钻之后看到的是同一段时间、同一批筛选条件下的数据。
- **`Ctrl + Space` 是容易漏掉的操作**：Panel Link 的 URL 字段支持模板变量自动补全，不写变量的话下钻后会落到变量默认值上，看起来像是「链接没生效」。
- **Data Links 在 2019 年的覆盖面有限**：仅 Graph / Gauge / Bar Gauge，用 Table 或 Singlestat 做明细表的团队当时还享受不到；这是版本能力边界，不是你配置错了。
- 一句话：link 是把「多张各答一问的 dashboard」缝成一条调查路径的胶水。
