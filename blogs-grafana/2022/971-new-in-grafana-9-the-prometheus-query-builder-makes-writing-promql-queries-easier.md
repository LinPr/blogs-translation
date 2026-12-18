# Grafana 9 新特性：Prometheus 查询构建器让写 PromQL 更简单

> 原文标题：New in Grafana 9: The Prometheus query builder makes writing PromQL queries easier
> 原文链接：https://grafana.com/blog/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/
> 发布日期：2022-07-19

---

## 核心要点

- Grafana 9 终于给 Prometheus 数据源补上了可视化查询构建器：此前在 Grafana 里操作 Prometheus 只能手写文本，这也是 Graphite / SQL 数据源早就有的能力。
- 功能起点是 Grafana Labs 内部 hackathon 项目，demo 之后又花了六个月才做到可交付 Prometheus 的用户生产使用。
- 构建器支持 PromQL 全部函数与运算符，用 `+ Operations` 按类别浏览或搜索添加；每个算子都带 tooltip 说明用途与语法，点箭头还能换成同类备选算子。
- Query patterns 把常用算子组合固化成一键模板，适合「知道想要什么结果、但不知道怎么用算子拼出来」的场景。
- 理解查询有两层帮助：把嵌套函数摊平成从左到右的流水线（参数紧邻算子名），以及 Explain mode 逐段解释整条查询。
- Code / Builder / Explain 三种模式可随时切换且查询不丢，因为底层用 lezer-promql 解析出 AST，再在文本与可视化模型之间双向转换。

## 导读

PromQL 的强大和它的劝退是同一件事：函数嵌套、参数远离函数名、想组合出一个「95 分位」就要记住好几个算子。Grafana 9 的 Prometheus 查询构建器没有把 PromQL 藏起来，而是提供了同一棵 AST 的第二种视图——选择器加上一条从左到右的算子流水线，同时保留随时切回文本的自由。文章除了演示功能，还讲了技术设计：算子模型为什么与数据源解耦（所以 Loki 的 LogQL 构建器能复用同一套），以及双向同步靠什么保证不丢改动。如果你平时靠「抄一条查询再改改」过日子，这篇值得一读。

---

[Grafana 起步](https://grafana.com/blog/2019/09/03/the-mostly-complete-history-of-grafana-ux/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)于 2014 年，当时的主要目标是为 Graphite 做一个出色的 dashboard 方案。差不多同一时期，Prometheus 项目开始起势，但要不要把它加进 Grafana 并不明确。毕竟 Grafana 当时是 Graphite 的前端，Prometheus 会不会流行起来还不确定，而且做这件事会占用 Grafana 创立初衷的资源。

快进到今天，我们已经知道把 Prometheus 纳入 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 是个关键决定，因为它已成为指标的行业标准，也是 Grafana 及其用户使用最多的数据源。但直到不久前，在 Grafana 里与 Prometheus 交互的唯一方式还是文本输入。没错，我们加了很多让体验更好的功能——语法高亮、自动补全、metrics browser。但主要操作方式仍然是[手写 PromQL 代码](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)，而对很多人来说这门语言并不直观。这与 Graphite 或 SQL 数据源形成鲜明反差——那些数据源我们同时提供代码输入和可视化查询构建器，让用户不必知道确切语法也能构造查询。

不过，随着 [Grafana 9](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text) 在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text) 上发布，Prometheus 查询构建器终于登场了。

和我们在 Grafana Labs 发布的许多好玩功能一样，Prometheus 查询构建器起源于一个 [Grafana Labs hackathon 项目](https://grafana.com/blog/2022/06/17/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)，它为后来的构建器打下了基础。那次精彩的 demo 让 Grafana Labs 所有人当场就爱上了它，之后又花了六个月，Prometheus 查询构建器才做到可以为 Grafana 9 生产交付。这是一个很好的例子：在 Grafana Labs，创新可以由任何人启动，而好点子不会被丢在某个 Git 分支上烂掉。那就来看看 Prometheus 查询构建器实际是怎么工作的吧。

## Grafana Prometheus 查询构建器如何帮助写查询

### 指标与标签筛选

按 Prometheus 查询的常见做法，我们从选择指标和标签筛选条件开始。你可以从下拉框里选择想要的指标，该下拉框会根据 Prometheus 实例中已有的指标动态填充。任何时候把鼠标悬停在指标名上，都能看到该指标的帮助文本。

要选择标签，只需点击**标签选择器**。标签选择器带搜索功能，所以你也可以直接输入要找的标签，标签列表会从 Prometheus 动态获取。指标也是如此。选好标签后，接着选值。在**值下拉框**里，你只会看到所选标签实际存在的取值。如果想选择多个值，可以把完全相等运算符（`=`）改成正则匹配（`=~`）。反过来，如果想排除某些值，可以使用不等于（`!=`）或正则不匹配（`!~`）这类标签匹配运算符。

要添加更多标签-值组合，用 **+ 按钮**。

### 运算

选定指标和标签已经能构造出一条合法的 Prometheus 查询，但你还可以通过「运算」构造更复杂的查询。

#### 用 + Operations 按钮添加运算

Prometheus 查询构建器支持 PromQL 的[全部函数](https://prometheus.io/docs/prometheus/latest/querying/functions/)与[运算符](https://prometheus.io/docs/prometheus/latest/querying/operators/)，统一称为 operations。要从中选择任意（或全部）运算，点击 **+ Operations**，然后按不同运算类别浏览，或者用搜索找到你想用的运算。

*注意：Prometheus 查询构建器支持简单的二元运算，比如乘以或除以一个标量；也支持在嵌套查询表达式上做二元运算。*

每个可用运算都带有 tooltip，说明其使用场景与查询语法。只要点击运算名旁边的**信息按钮**即可。

此外，如果你点击运算名旁边的箭头，会看到同一类别下可替换的其他运算列表，可以直接改选。

#### 用查询模式添加运算

不是每个人都记得住所有 Prometheus 函数以及怎么用（包括我自己！），这种情况下查询模式就是新查询编辑器里非常有用的功能。Query patterns 提供一组有用的运算模式，可以快速往查询里加多个运算，从而达成某个具体目标。当你清楚想要什么结果、却不确定该用哪些运算拼出来时，这特别有用。要选择模式，点击 **Query patterns 按钮**，然后浏览可选模式。其中包含了你在 Prometheus 里常用的模式。

如果你找到了想用的模式，点它即可。为了演示用查询模式搭查询有多快，我们来走一遍「取某个指标的 95 分位」的查询创建过程。虽然这算不上最复杂的查询，但用查询模式会快得多。

在这个过程里，你可以用运算 tooltip 了解每个运算，或者通过备选运算列表换掉当前的运算。

## Prometheus 查询构建器如何帮助理解查询

Prometheus 查询构建器从几个不同角度帮助理解查询。

裸 PromQL 的一个缺点是函数是嵌套的，这意味着你要由内向外读查询，而且函数的参数可能离函数名很远。在 Grafana 的 Prometheus 查询构建器里，我们把运算从左到右摊开成一条流水线，这样读起来更自然，参数也紧挨着运算名。

其次，它为参数提供了名称，既更容易弄清单个参数的含义，也有助于理解整个运算在做什么。

虽然每个运算的 tooltip 确实有助于理解查询，但它只提供该运算本身的信息。想从整体上理解查询，还有 **Explain 模式**，它会逐步解释查询的所有部分与运算。这对学习自己的查询，或者理解同事写的、你并不熟悉的查询，都很有帮助。

## 随时在 Code、Builder 与 Explain 模式之间切换

Grafana 9 良好体验的一部分，就是你能在 Code、Builder、Explain 三种模式间随时跳转，而查询内容保持不变。所以如果你卡在 Code 模式里不知道怎么补完或扩展查询，切到 Builder 把需要的运算加上；如果你对裸 PromQL 更有把握，也可以切回 Code。

![两种视图共享同一份查询：Code 模式的文本经 lezer-promql 解析成 AST，再转换成 Builder 用的可视化查询模型；反方向则由每个运算的 renderer 把模型重新渲染回文本，因此切换模式不会丢改动。](/images/posts/grafana/971-new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/01-two-way-sync.svg)

## Prometheus 查询构建器背后的技术设计

如果你对底层实现不感兴趣，可以跳过这一节，直接用 Grafana 9 体验新交互。上手 Grafana 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，它有慷慨的免费层，也有适配各种场景的套餐。（[现在注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)吧！）

但如果你好奇，就继续读下去！或者你好奇但想自己探索，可以直接去 GitHub [读代码](https://github.com/grafana/grafana/tree/v9.0.x/public/app/plugins/datasource/prometheus/querybuilder)。

一开始，这只是个为 Prometheus 构建可视化编辑器的项目，但很快就清楚了：「选择器 + 运算」这个模式适用于更多数据源。[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 是显而易见的例子，因为 Loki 的查询语言 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text) 从设计之初就尽量贴近 PromQL。但其他数据源也有类似的模式。

所以目标之一就是让这套功能能方便地在其他工具里复用，你可以在[代码](https://github.com/grafana/grafana/blob/v9.0.x/public/app/plugins/datasource/prometheus/querybuilder/operations.ts#L20)里看到这一点。所有运算都由一个通用对象定义，不绑定具体数据源或查询语言。该模型的主要组成部分是参数（arguments）和一个 renderer 函数，后者定义该运算如何翻译成查询的实际文本。这样我们就能为 Loki 定义一套覆盖 LogQL 的不同运算，然后（几乎）就完事了。

对我们来说另一个重点是不希望 Builder 模式感觉像一套完全独立的体验。我们希望所有模式——Code、Builder、Explain——都只是同一条查询的不同视图。所以我们需要 Code 与 Builder 之间的双向同步（这里不提 Explain 模式，因为在那里不能编辑查询）。为此我们使用 [PromQL](https://github.com/prometheus/lezer-promql)（或 [LogQL](https://github.com/grafana/lezer-logql)）解析器先得到查询的 AST，然后[遍历并转换](https://github.com/grafana/grafana/blob/v9.0.x/public/app/plugins/datasource/prometheus/querybuilder/parsing.ts)成查询构建器使用的自有数据结构。于是，一个方向是解析与转换，另一个方向是可视化查询模型的对象[把自己渲染成文本查询](https://github.com/grafana/grafana/blob/v9.0.x/public/app/plugins/datasource/prometheus/querybuilder/shared/LokiAndPromQueryModellerBase.ts#L49)。

> 💡 **译注**：这里的设计取舍值得多说一句。「只做可视化」会是更省事的实现——让 Builder 自己持有一份查询状态，Code 模式只是它的一个导出视图；但那样一来，任何在 Code 模式里的手改都无法回灌到 Builder，两边就必然脱节。选择「文本是唯一真相、AST 是中间态、可视化模型是投影」，代价是要写一套双向映射，换来的是切换模式不丢改动、两种用户共用同一条查询。这也是为什么后来 LogQL 构建器能复用同一套模型——只是换了一套运算定义。

## 帮我们改进 Prometheus 查询构建器

我们坚信这只是 Prometheus 查询构建器的起点。我们的目标是确保所有 Prometheus 用户在 Grafana 里处理查询时都有最好的体验。如果你对如何让 Prometheus 查询构建器更好用有任何想法、点子或反馈，请在 [GitHub discussion](https://github.com/grafana/grafana/discussions/47693) 里告诉我们，也可以来我们的 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C0Y4TLW74)。

另外，如果你想全职参与 Prometheus 查询构建器以及 Grafana 其他出色功能的开发，[我们正在招人](https://grafana.com/about/careers/open-positions/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)！

如果你想看 Prometheus 与 Grafana Loki 查询构建器的实际效果，欢迎参加 7 月 21 日 16:00 UTC 的 [Grafana Community call](https://docs.google.com/document/d/1GpgvanMeNqf-CDegv6E0yAV1s2f7H2knUFuNouqwX3A/edit#heading=h.o5pubmw3u3so)，届时 [Grafana 的可观测性小队](https://grafana.com/blog/2022/05/13/how-the-growing-grafana-observability-team-restructured-themselves-successfully/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)将主持关于这些查询构建器及其他功能的讨论。最后但同样重要的是，如果你想参与 Prometheus 查询构建器的用户研究，可以[联系我们的团队](https://docs.google.com/forms/d/e/1FAIpQLSeB90MeiRP-FKg5IbSEICKW2UrV_akpXtlJoaNbu11zIoR4nA/viewform)。

想看 [Grafana 9 全部最新功能](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)的演示，包括 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt)、新的[命令面板](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=blog&plcmt=body-txt)、增强的[搜索与导航功能](https://grafana.com/blog/2022/07/11/new-in-grafana-9-search-grafana-panel-titles-preview-dashboards-better-navigation-and-more/?pg=new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier&plcmt=in-text)，以及改进的[基于角色的访问控制](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/?pg=blog&plcmt=body-txt)（RBAC），请观看 GrafanaCONline 2022 的[「Deep dive into Grafana 9」演讲](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace 与 dashboard 最省事的方式。我们有慷慨的永久免费层，以及适配每种场景的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **改的是输入方式，不是查询语言**：Builder 生成的始终是标准 PromQL，随时可切回 Code 手改，两者是同一棵 AST 的两种视图。
- **三个功能解决三类人**：`+ Operations` 解决「知道算子名但记不住语法」，Query patterns 解决「知道目标但不知道用哪些算子」，Explain mode 解决「读别人的查询读不懂」。
- **流水线布局是关键的可读性改进**：嵌套函数由内向外读、参数远离函数名，摊平成左到右的算子链后这两点都消失。
- **模型与数据源解耦**：运算定义只包含 arguments 与 renderer，因此同一套骨架能长出 LogQL 版本的构建器。
- **边界**：Explain 模式只读、不可编辑；Builder 与 Code 之间靠双向同步保持一致，所以两个方向都得实现对等的映射。
