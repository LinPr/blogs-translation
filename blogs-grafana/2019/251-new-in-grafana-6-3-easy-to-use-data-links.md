# Grafana 6.3 新特性：更易用的 Data Links

> 原文标题：New in Grafana 6.3: Easy-to-Use Data Links
> 原文链接：https://grafana.com/blog/new-in-grafana-6-3-easy-to-use-data-links/
> 发布日期：2019-08-28

---

## 核心要点

- Grafana 6.3 把原来的 Drilldown links 改名为 **Panel links**，并重做了链接编辑界面；同时新增 **Data links**，只有它能拿到 series 名与所点击数据点的时间戳。
- 两类链接的差别不在编辑形式，而在变量作用域：Panel links 只有模板变量与当前时间范围，Data links 额外拥有数据点级变量，因此才能把「你正在看的这个点」复现到外部系统。
- Data links 通过 Graph 面板上点击单个数据点弹出的上下文菜单访问，是 6.3 才有的交互入口。
- 该版本只支持 Graph panel；官方规划中的后续项包括推广到其他可视化类型、出现在图例中，以及暴露 tags/labels 等更多 series 专属变量。

## 导读

这篇文章回答一个很具体的问题：当指标在 Grafana 里、日志却在 Kibana 之类的外部系统里时，怎么把「我此刻正在看的这个数据点」的上下文带过去。Grafana 6.3 给出的答案是拆成两类链接——面向面板的 Panel links 和面向数据点的 Data links，前者管导航，后者管上下文复现。读完你能分清这两类链接各自的变量作用域、知道 Data links 从哪里点出来，也能看清 6.3 这个版本的能力边界（只有 Graph 面板支持）。

---

在 Grafana Labs，我们一直在寻找增强用户工作流的新机会。我们的使命是让 Grafana 成为你系统中缺失的那一块，成为[可观测性三大支柱](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/)之间的连接点。无论你的可观测性栈由什么组成，我们都希望 [Grafana](https://grafana.com/grafana) 是弥合 [metrics](https://github.com/grafana/metrictank/)、[logs](https://grafana.com/oss/loki) 与 traces 之间缝隙的答案。

尽管我们对自己在 [GrafanaCon 2019](https://www.grafanacon.org/) 上推出的 [LGTM 栈](https://youtu.be/ARWT9hxzDWc?t=337)有明确主张，但我们同样清楚：用户的数据可能存放在 Grafana 并不支持的外部系统里，也需要从那里访问。

在 [Grafana 6.3](https://grafana.com/blog/2019/08/06/grafana-v6.3-released/) 之前，Drilldown links 已经能在 Grafana dashboard 与外部系统之间做导航。但如果指标可视化在 Grafana 里、日志却在（比如说）Kibana 里，这两个系统之间的交互就非常有限，很多真实场景根本不被支持。真正棘手的地方在于：如何把你在 Grafana 里看到的上下文取出来，再到外部系统里重新构造出来。

得益于与 [Bloomberg](https://grafana.com/blog/2019/04/17/how-bloomberg-tracks-hundreds-of-billions-of-data-points-daily-with-metrictank-and-grafana/) 的合作以及 [Grafana 社区](https://community.grafana.com/)的反馈，我们很高兴地宣布：Grafana 6.3 带来了一种更简单、也更进阶的下钻方式。

## 两类链接：Panel links 与 Data links

首先，我们把名字从 **Drilldown links** 改成了 **Panel links**，并大幅简化和改进了链接的编辑方式：

![新的 Panel links 编辑器：链接的标题、URL 与打开方式集中在一处配置](https://a-us.storyblok.com/f/1022730/025cb46131/datalinkseditor.png)

此外，针对 Graph panel，我们引入了 **Data links**。这两类[链接](https://grafana.com/blog/2019/08/06/grafana-v6.3-released/#data-links)的差异，在于构建链接时能使用哪些变量。

**Data links** 用在真正的可视化里，它不仅能访问模板[变量](https://grafana.com/docs/reference/templating/)和当前时间范围，还能访问与「你正在交互的那条 series」相关的变量，例如 series 名称、被点击数据点的时间戳。能选中一个数据点、把它的取值与 series 名称组合起来，就足以在外部系统中重建这份上下文了。（所有可用变量见[文档](https://grafana.com/docs/features/panels/graph/#data-link)。）

![两者的分水岭是求值时机：Panel links 在渲染面板时就能拼出 URL，Data links 必须等到你点中某个数据点、拿到 series 名与时间戳之后才求值。](/images/posts/grafana/251-new-in-grafana-6-3-easy-to-use-data-links/01-flow.svg)

> 💡 **译注**：为什么非要分成两种链接？因为变量不是同一时刻可得的。Panel links 是面板级配置，渲染 panel header 时 URL 就必须确定下来，那一刻还没有「你点了哪个点」这件事，所以它只能拿到模板变量与时间范围。Data links 是数据点级的：鼠标落在某条 series 的某个时间点上，`series name`、`__value_time` 这类变量才有值。这也解释了原文那句「目前只有 Graph panel 支持」——要让链接拥有数据点粒度，可视化本身必须先有可点击的点，表格、Gauge 在当时还没有这种交互。

最后还有一点：我们为 **Data links** 引入了新的入口。你创建的所有 **Data links** 现在都可以通过 Graph panel 的上下文菜单访问，点击某个数据点即可弹出：

![点击数据点后弹出的上下文菜单，Data links 就挂在这里](https://a-us.storyblok.com/f/1022730/8b2cb7d3a5/datalinksdropdown.png)

在未来的 Grafana 版本中，我们计划让 **Data links** 支持折线图之外的其他可视化类型、把它们加到可视化图例里，并通过 Data link 变量暴露更多 series 专属变量（例如支持 tags/labels 的数据源上的那些标签）。

一如既往，Grafana Labs 在「如何从 dashboard 内部完成跨系统交互」这件事上尝试过多种方案。更多内容可以读[最初的设计文档](https://docs.google.com/document/d/16ydL-yUYUSIrNyOlBQ3Y6kcQys9u-CREcwrDk5eNSU4)。

**关注我们的[博客](https://grafana.com/blog/)和 [Twitter](https://twitter.com/grafana)，获取 Grafana Data link 改进的最新进展！**

## 总结

- 记住两条边界：Panel links = 面板级、只有模板变量与时间范围；Data links = 数据点级、额外有 series 名与点击时间戳。选错类型，链接里就会永远缺一个变量。
- 6.3 的 Data links 只覆盖 Graph panel，且入口是「点击单个数据点」的上下文菜单——不是每个可视化都能点，别在没有数据点粒度的面板上找它。
- 跨系统下钻的价值在于「上下文复现」：把用户在 Grafana 里看到的那条 series、那个时间点，原样编码进外部系统的 URL，而不是只跳一个首页。
- 变量作用域决定了迁移成本：把 Panel links 里的 `${__series_name}` 之类写进 URL 不会生效，反过来在 Data links 里用模板变量是安全的。
