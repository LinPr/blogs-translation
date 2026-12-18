# Grafana 9 新特性：Grafana Loki 查询构建器让写 LogQL 更简单

> 原文标题：New in Grafana 9: The Grafana Loki query builder makes writing LogQL queries easier
> 原文链接：https://grafana.com/blog/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/
> 发布日期：2022-07-06

---

## 核心要点

- Grafana 9 给 Grafana Loki 和 Prometheus 双双加上了可视化查询构建器，重点照顾刚接触 LogQL 的用户——这门语言能力很强，但门槛就卡在语法上。
- 标签筛选是可搜索的级联下拉：选完标签只列出该标签实际存在的取值，并且可以直接切 `=` / `=~` / `!=` / `!~` 四种匹配算子。
- `+ Operations` 支持行过滤、解析器、函数、聚合、二元运算，每个算子都带 tooltip 讲用途和语法；点名字旁边的箭头还能换成同类算子。
- Query patterns 把常用组合固化成一键模板，例如「对日志行内的值做 metric 查询」会一次性铺开全部 7 个算子，用户只需复核和微调。
- 构建器把算子与它的参数绑在一起并给参数命名，解决纯文本查询里「算子与参数隔了几百个字符」「分不清原标签和重命名标签」的问题。
- Explain mode 逐段解释整条查询；Code / Builder / Explain 三者可随时切换且文本修改不丢——因为可视化模型是从文本经完整 LogQL parser 推导出来的。

## 导读

LogQL 的威力与它的学习曲线是同一件事：能力越强，语法越多，新手越容易被劝退。Grafana 9 上线的 Loki 查询构建器想做的是把这个门槛挪开——不是把查询变成只能点不能写，而是在文本和可视化之间建立双向映射。这篇文章逐个演示了四块能力：标签筛选、算子拼装、Query patterns 模板、Explain 解释，以及它们如何共同服务于「写、改、读懂」三件事。如果你曾在文档里翻半天也拼不出一条带解析器和聚合的 LogQL，这篇值得读完。

---

[Grafana 9](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt) 于今年 6 月在 GrafanaCONline 2022 上发布，最亮眼的功能之一就是全新的 Grafana Loki 与 Prometheus 查询构建器。🎉 我们相信这两者对 Prometheus 和 Grafana Loki 用户都会极其有用。

这篇博文我们聚焦 Grafana Loki 查询构建器，介绍它的新特性与改进。说不定还会附上一些关于如何改进查询编写、阅读与编辑的实用技巧。😉

我们相信这个查询构建器会帮到所有 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用户，但我们认为它对刚接触 Loki 查询语言 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 的人尤其有用。原因是：[LogQL 极其强大](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=blog&plcmt=body-txt)，但这份强大目前需要你先理解它的语法与能力才能拿到。[查询写得越多](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=blog&plcmt=body-txt)，你对 LogQL 就越熟练，但入门 LogQL 这件事本身是挺劝退的。

而现在不一样了。有了 Grafana Loki 查询构建器，上手的门槛被降低了：无论是简单查询还是复杂查询，都更容易开始写。

## Grafana Loki 查询构建器如何帮助编写查询

![查询构建器的三段式结构：上方是流选择器（标签-值对），中间是算子链（解析器 → 过滤 → 聚合 → 二元运算），下方是 Explain 逐段说明；Builder 与 Code 之间靠完整的 LogQL parser 双向映射，所以切换视图不会丢改动。](/images/posts/grafana/962-new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/01-query-builder-anatomy.svg)

### 标签筛选

几乎每一条 Grafana Loki 查询都从「选择哪些日志流纳入查询范围」开始。**流选择器**（stream selector）由一个或多个键值对组成，其中键是日志标签，值是该标签的取值。

要选择一个标签，只需点击**标签选择器**。标签选择器支持搜索，所以你也可以直接输入要找的标签名。选好标签之后，就可以接着选值。

在**值**下拉框里，你只会看到所选标签实际可用的取值。如果想选多个值，可以把「精确等于」算子（`=`）改成「正则匹配」（`=~`）。反过来，如果想排除某些值，可以用「不等于」（`!=`）或「正则不匹配」（`!~`）这类标签匹配算子。

要添加更多标签-值组合，用 **+ 按钮**即可。

![在 Loki 查询构建器中添加标签-值对](https://a-us.storyblok.com/f/1022730/6ac218c659/loki-query-builder-add-label-value-pair.png/m/filters:format(webp):quality(90)/)

### 算子

现在选好了日志流，我们可以开始把查询搭起来。有几种方式可以往上叠加。

#### 用 + Operations 按钮添加算子

在 Loki 查询构建器里，你可以往查询里加行过滤（line filter）、解析器（parser）、函数、聚合，甚至二元运算。要选择其中任意一项（或全部），点击 **+ Operations**，然后按算子分类浏览，或者用搜索直接找到想用的算子。

![用 + Operations 添加算子](https://a-us.storyblok.com/f/1022730/16e7e07b8c/loki-query-builder-add-operation.png/m/filters:format(webp):quality(90)/)

> *说明：Loki 查询构建器支持简单的二元运算，例如乘以或除以一个标量；甚至支持对嵌套查询表达式做二元运算。*

每个可用算子都带一个 **tooltip**，说明它的用途和查询语法。点算子名称旁边的信息按钮即可查看。

此外，如果你点击算子名称旁边的箭头，会得到一个同类别下可替换的算子列表，任你挑选。

![把算子替换成同类备选算子](https://a-us.storyblok.com/f/1022730/973445172f/loki-query-builder-replace-operation-with-alternate-operation.gif)

#### 用查询模式（query patterns）添加算子

查询模式是一份有用的算子组合清单，可以快速往查询里塞进多个算子来实现某个特定目标。当你清楚自己想要什么、但不确定语法怎么写时，它很有用；想加快写查询的速度时也一样。

要选模式，只需点击 **Query patterns** 按钮，浏览可选方案。它覆盖了日志查询和指标查询的常用组合。

![Loki 查询构建器中的查询模式](https://a-us.storyblok.com/f/1022730/28ad704dcb/loki-query-builder-query-pattern.png/m/filters:format(webp):quality(90)/)

找到想用的模式就点它。为了演示用查询模式搭一条复杂查询有多快，我们走一遍「对日志行内的值做 metric 查询」的构建过程。

从零手写这件事既劝退又困难，但用查询模式，你只需点一下 **Metric query on value inside the log line** 这个选项。组成这条查询的全部七个算子会被一次性加好。接下来你要做的只是复核这些算子、按需要微调。

在这个过程中，你可以用**算子 tooltip** 了解每个算子的细节，或者用同类算子备选列表替换掉想换的算子。就这么简单——我们很快就造出了一条复杂的 LogQL 查询，而不必太操心语法。

## Loki 查询构建器如何帮助编辑查询

Loki 可视化查询构建器在几个方面帮助编辑查询。首先，它把算子与其参数绑在一起。在纯文本查询里，算子和它的参数可能隔着很多字符；在查询构建器里，它们永远在同一个位置，于是查找和修改都容易得多。

![算子与参数被绑定到同一处](https://a-us.storyblok.com/f/1022730/f285e8e074/loki-query-builder-edit-query-parameters.png/m/filters:format(webp):quality(90)/)

其次，它为参数提供了名称。在下面这个重命名标签的例子中，你可能会困惑：哪个是原标签，哪个是重命名后的标签？

![重命名标签时两个参数被明确标识](https://a-us.storyblok.com/f/1022730/3180bbc49e/loki-query-builder-editing-parameters-labels.png/m/filters:format(webp):quality(90)/)

在查询构建器里，这一点看得清清楚楚，因为两者都被明确标识出来了，于是你能更容易地改到正确的参数。

## Loki 查询构建器如何帮助理解查询

每个算子的 tooltip 当然有助于理解查询，但它只提供关于该算子的信息。为了解整条查询的全貌，我们加了一个 **Explain 模式**，可以逐段展示所有查询片段和算子的说明。这对于学习自己的查询，或者读懂同事写的、你并不熟悉的查询，都很有帮助。

![Explain 模式逐段解释查询](https://a-us.storyblok.com/f/1022730/bdd6b41577/loki-query-builder-explain-mode.png/m/filters:format(webp):quality(90)/)

### 随时在 Code、Builder 和 Explain 之间切换

你可以在 Code（文本模式）、Builder 和 Explain 之间切换，而且文本修改会被保留。这是因为可视化构建器的模型是由文本查询经一个功能完整的 LogQL 查询解析器（parser）推导出来的。

> 💡 **译注**：这里说的「parser 推导」是整套设计成立的关键。很多可视化构建器的做法是让 UI 成为唯一事实来源，文本框只是个渲染结果，于是你一旦手写一条 UI 表达不了的查询，它就会被静默拍平。Grafana 采用的是反过来的路径：LogQL parser 先把文本解析成 AST，构建器渲染的是这棵 AST。好处是文本永远是权威，双向切换无损；代价是构建器能表达的算子集合必须严格跟 parser 的能力对齐——这也解释了为什么新算子总是先在文本层可用，再补上构建器 UI。

## 帮助我们改进 Grafana Loki 查询构建器

我们坚信 Grafana Loki 查询构建器现在只是开始。我们的目标是确保所有 Grafana Loki 用户在处理查询时都有最好的体验。如果你对如何让 Loki 查询构建器更好用有任何想法、点子或反馈，请在 [GitHub discussion](https://github.com/grafana/grafana/discussions/50785) 里告诉我们，或者到我们的 [Grafana Labs Community Slack](https://grafana.slack.com/) 上说。

如果你想亲眼看到 Prometheus 和 Grafana Loki 查询构建器怎么用，可以在 7 月 21 日 16:00 UTC 参加 [Grafana Community call](https://docs.google.com/document/d/1GpgvanMeNqf-CDegv6E0yAV1s2f7H2knUFuNouqwX3A/edit#heading=h.o5pubmw3u3so)，届时 [Grafana 的可观测性小队](https://grafana.com/blog/2022/05/13/how-the-growing-grafana-observability-team-restructured-themselves-successfully/?pg=blog&plcmt=body-txt)会就这些查询构建器特性展开讨论。最后但同样重要的是，如果你想参与 Loki 查询构建器的用户研究，可以[联系我们的团队](https://docs.google.com/forms/d/e/1FAIpQLSeRFFyv_dW5821VeYkpMOEkGclnkelkOVYeNiJEtIaJzT9-cQ/viewform)。

想了解更多 [Grafana 9 的最新特性](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt)，可以点播（免费）观看 GrafanaCONline 2022 的[「深入 Grafana 9」专场](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **构建器解决的是「起步」而非「上限」**：文章反复强调它尤其适合 LogQL 新手，目标是让人不查文档也能拼出解析器 + 聚合这类组合查询；它不替代文本模式，而是与文本模式互为视图。
- **标签值是级联的**：值下拉只列出所选标签真实存在的取值，这一条比语法高亮更有价值——它把「我记得有这么一个 label」变成了「我只能从存在的取值里选」，从源头减少空查询。
- **Query patterns 是知识固化的载体**：一键铺开 7 个算子的「日志行内取值做 metric 查询」模式，本质是把社区的最佳实践写成了可点击的模板，比文档示例更容易被消费。
- **参数名比参数位置更重要**：算子与参数绑定、参数具名这两点看似是小改进，但它们解决的是查询编辑中最常见的两类错误——改错位置、改错对象（原标签 vs 重命名标签）。
- **双向同步依赖 parser 而非 UI**：Builder / Code / Explain 之间能无损切换，是因为文本经完整 LogQL parser 得出 AST 再渲染。这个架构选择决定了后续新算子的支持顺序，也决定了构建器不会被写成「只能点不能敲」的封闭界面。
