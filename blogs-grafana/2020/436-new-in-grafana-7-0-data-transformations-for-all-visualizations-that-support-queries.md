# Grafana 7.0 新特性：为所有支持查询的可视化提供数据转换

> 原文标题：New in Grafana 7.0: Data transformations for all visualizations that support queries
> 原文链接：https://grafana.com/blog/new-in-grafana-7-0-data-transformations-for-all-visualizations-that-support-queries/
> 发布日期：2020-06-12

---

## 核心要点

- Grafana 7.0 把 transformations（数据转换）从「只有 Table panel 能用」放开到所有支持查询的可视化上。
- 转换发生在数据送进可视化**之前**：可过滤字段或查询、重排与合并结果集、做 reduce 计算，或对时间序列做四则运算。
- 多个转换按列表顺序串成一条链，前一个转换的输出就是后一个的输入。
- 能通用化的前提是 7.0 换了底层数据模型：用 data frames 重建了整条数据处理管线。
- 典型收益场景有三个：dashboard data source 共享查询以降负载、legacy 数据源、以及数据源本身不支持跨序列运算。
- 入口在 panel editor 底部的 **Transform** tab，与 Queries 并排。

## 导读

Grafana 从 6.x 升到 7.0 之后，很多面板上的「同一份数据要换个形状给不同图看」这类问题不再需要改查询或加中间层：transformations 被做成了可视化之前的一道通用工序。这篇文章回答的是「transformation 到底是什么、能干什么、在哪些场景真能省事」，顺带交代了它为什么到 7.0 才可能通用——因为 Grafana 换掉了数据模型，用 data frames 统一了从数据源到可视化的管道。读完你会知道该在什么场景下用哪种转换，以及为什么「链式顺序」这件事决定了转换列表不能随便排。

---

在 [Grafana 7.0 引入的众多新特性](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/)中，最令人兴奋的之一就是 transformations。数据转换这个概念对 Grafana 并不新鲜，但在 Grafana 7 之前它相当死板，而且只在 Table panel 里可用。

## 什么是 transformations？

Transformations 是一种在数据**被传给可视化之前**修改数据的方式。它让你可以[过滤数据](https://grafana.com/docs/grafana/latest/panels/transformations/#filter-by-name)或[过滤查询](https://grafana.com/docs/grafana/latest/panels/transformations/#filter-data-by-query)，以及[整理](https://grafana.com/docs/grafana/latest/panels/transformations/#organize-fields)或[合并](https://grafana.com/docs/grafana/latest/panels/transformations/#join-by-field-outer-join)数据。除此之外，你还能基于所选数据源返回的结果做[归约计算](https://grafana.com/docs/grafana/latest/panels/transformations/#reduce)，或对[时间序列做简单数学运算](https://grafana.com/docs/grafana/latest/panels/transformations/#add-field-from-calculation)。

先看下面这张表，它展示 time、temperature 和 pressure 随时间的变化（原文为表格截图，含 time / temperature / pressure / humidity 四列）。

举例来说，用 [organize fields](https://grafana.com/docs/grafana/latest/panels/transformations/#organize-fields) 转换，你可以轻松隐藏、重排或重命名结果集里的字段。在下表中，**temperature** 字段被重命名为 **Temp**，**pressure** 改为 **Pressure**，**humidity** 字段则被隐藏了。

你可以把多个转换串起来，它们会按顺序依次执行。这意味着前一个转换的结果会被传给转换列表中的下一个。比如你可以先过滤结果集，再在过滤后的数据上做计算。下图就是这个例子的演示：结果集先被过滤（**humidity** 字段被滤掉），然后应用 [reduce](https://grafana.com/docs/grafana/latest/panels/transformations/#reduce) 转换，算出 temperature 和 pressure 的均值与最大值。

> Transformations 对所有支持查询的可视化都可用。

## transformations 的使用场景

以下是几个你可能会觉得 transformations 很有用的常见场景。

### 共享查询

Grafana 有一个 [dashboard data source](https://grafana.com/docs/grafana/latest/panels/queries/#data-source-selector) 的概念，它让你在同一个 dashboard 内复用另一个 panel 的查询。对于开销大的查询，transformations 很有帮助：它能把一部分数据处理搬到客户端做，从而降低数据源的压力。你可以在一个 dashboard 里放多个 panel 去可视化同一份数据，而不必把查询发多次。

### Legacy 数据源

在使用 legacy 数据源，或不支持聚合的数据源时，transformations 会很有用。

### 对时间序列做算术运算

对于不支持跨时间序列做数学运算的数据源，[Add field from calculation](https://grafana.com/docs/grafana/latest/panels/transformations/#add-field-from-calculation) 转换可以派上用场。它允许你通过两条时间序列或归约结果之间的简单二元运算（加、减、乘、除）创建一条新的时间序列。

## 为你的数据添加 transformations

Transformations 位于 panel editor 底部面板的 **Transform** tab，就在 Queries tab 旁边。

1. 导航到你想添加转换的 panel，点击 panel 标题，然后点击 **Edit**。
2. 点击 **Transform** tab。
3. 点击一个转换即可选中它。

随后会出现一行转换配置，让你设置该转换的选项。点 **Add transformation** 可再加一个转换。请记住，下一个转换作用的是上一个转换返回的结果集。

想进一步了解 transformations，请查阅[文档](https://grafana.com/docs/grafana/latest/panels/transformations/#transformations)。

> 💡 **译注**：为什么这件事非要等到 7.0？在 6.x 里，每个 panel 自己解析数据源返回的原始结果：Graph 拿的是 `series[]`，Table 拿的是 `rows[]`，Singlestat 又是另一种形状。形状不统一，转换逻辑就只能贴着某一种 panel 写死——这就是它过去只能存在于 Table panel 的原因。7.0 用 [data frames](https://grafana.com/docs/grafana/latest/developers/plugins/data-frames/)（带名字和类型的字段列集合）把「数据源返回什么」和「可视化吃什么」拆成两件事，转换器于是变成对 data frame 做纯函数式变换的独立一层，天然可以对所有支持查询的可视化复用。代价是插件作者要按 data frame 约定重写 `query()` 返回结构，这也是 7.0 插件平台升级的一部分。

## 我们在 Grafana 7.0 中是如何实现 transformations 的

在 Grafana 6 到 7 之间，我们在标准化和统一 Grafana 的数据处理上投入了大量精力。我们引入了一条全新的数据处理管线，核心是 [data frames](https://grafana.com/docs/grafana/latest/developers/plugins/data-frames/#data-frames)。底层模型的改变支撑起了包括 transformations 在内的新架构。

整条链路的形状如下：

{{< figure src="/images/posts/grafana/436-new-in-grafana-7-0-data-transformations-for-all-visualizations-that-support-queries/01-pipeline.svg" caption="Grafana 7.0 的数据管线：查询结果以 data frames 进入转换链，逐级变换后叠加字段配置，最后交给可视化渲染。" >}}

我们希望你会喜欢 transformations！我们期待听到你的反馈，以及这个强大特性的各种创意用法。

## 更多关于 Grafana 7.0

在[这篇博客](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/)里阅读更多 Grafana 7.0 的新特性，也可以在这里观看 Torkel Ödegaard 在 GrafanaCONline 上的演示。

---

## 总结

- **转换的位置决定它的价值**：它跑在「查询之后、可视化之前」，所以既不加数据源负担，也不需要为每种图重写查询——能不改后端就换数据形状，这是它相对 PromQL/LogQL 侧处理的核心竞争力。
- **顺序即语义**：转换按列表顺序串行执行，先过滤再归约和先归约再过滤结果完全不同；改一个转换，后面全部受影响，排查面板异常时先看这条链的顺序。
- **共享查询是省钱手段，不是省事手段**：用 dashboard data source 让多个 panel 复用一次查询，再各自套不同的转换，能把昂贵查询的重复执行消掉。
- **别把它当数据源的替代品**：能下推到数据源的过滤和聚合，仍然应该下推；transformations 面向的是数据源不支持、或只在展示层才成立的加工。
- **适用边界**：它改变的是单次面板渲染时的数据，不改变存储、不影响告警求值的语义（告警有自己的求值链路）。
- 一句话：7.0 的 transformations 把「取数」和「摆形状」正式拆成了两层。
