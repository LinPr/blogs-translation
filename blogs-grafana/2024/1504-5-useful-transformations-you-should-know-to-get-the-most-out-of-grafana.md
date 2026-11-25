# 充分发挥 Grafana 价值的 5 个实用 transformations

> 原文标题：5 useful transformations you should know to get the most out of Grafana
> 原文链接：https://grafana.com/blog/5-useful-transformations-you-should-know-to-get-the-most-out-of-grafana/
> 发布日期：2024-06-05

---


## 核心要点

- 例如，如果你的查询返回一个名为 "col1" 的列，你可以把它改名为更具描述性的 "Sales Revenue"
- 我用 Grafana OSS 已经七年了，从 Grafana 5.0 开始
- 在下面的例子里，我按优先级把客户升级请求（customer escalation）列表拆开，以便按优先级理解周期时间的 p50 与 p99
- 前段时间我想要一种理解某个字段第 99 百分位的方式，但图例里只能做基础数学（max、min、count 等）
- 于是我加上了可计算任意百分位（1-99）的能力

## 导读

我用 Grafana OSS 已经七年了，从 Grafana 5.0 开始。天哪，这些年来变化真大。我第一次用 Grafana，是为了监控一条 Kafka 数据管道，其中有一堆 Java Spring Boot 微服务，用 Prometheus 提取指标。Grafana 与 Prometheus 结合能做这么多事情，让我惊叹，所以我一直把 Grafana 放在「最想投入精力的地方」清单上，要么做贡献者，要么直接为这家公司工作。（全文分 7 个小节展开。）

---

大约四年后，我在支撑开发团队，发现 Grafana Labs 在产品部门有一个类似的机会。我就上了车，后面的事就都是历史了。如今我是 Grafana Labs 的工程总监，最近一直在用 Grafana 了解我团队项目的进展。在这个过程中我发现，配合 [transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt) 用 Grafana 分析表格数据，实际上相当棒。

你可以在 Grafana 中用几十种 transformation，在查询返回的数据应用到可视化之前对其进行处理。这是个非常强大的功能，尤其当你需要对数据做多种视角的呈现时。本文中，我分享自己最喜欢的五个 transformation，希望它们也能帮你更好地理解自己的数据。

下图示意 transformation 在数据流中的位置：

```
  数据源
    │
    ▼
  查询（PromQL / SQL / LogQL …）
    │
    ▼
  ┌───────────────────────────────┐
  │ data frame                    │
  └───────────┬───────────────────┘
              ▼
  ┌───────────────────────────────┐
  │ Transformations（可链式串联） │
  │  group by                     │
  │  organize fields by name      │
  │  filter data by value         │
  │  sort by                      │
  │  partition by values          │
  └───────────┬───────────────────┘
              ▼
  ┌───────────────────────────────┐
  │ 可视化（Bar chart / Table …） │
  └───────────────────────────────┘
```

## 1. Group by

由于我有数据库背景，我真的很喜欢 **group by** 功能。这是基于计数创建柱状图的超实用工具。在下面的例子里，我先筛选出表格中我需要的列——status 与 title（用于计数）——然后对 status 做 group by，把 title 作为 ID 字段，这样就能统计记录数。非常简单，还能得到一个漂亮的柱状图。更多内容见[这里](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=5-useful-transformations-you-should-know-to-get-the-most-out-of-grafana&plcmt=in-text#group-by)。

## 2. Organize fields by name

**organize fields by name** transformation 是个强大的工具，让你在 Grafana 中应用任何可视化之前先处理查询返回的数据。它的主要目的是帮你有效地组织与呈现数据。这个 transformation 的关键点如下：

**列重命名**

- 你可以轻松重命名数据集中的列。当原始列名晦涩或对用户不友好时，这个功能特别有用。
- 例如，如果你的查询返回一个名为 "col1" 的列，你可以把它改名为更具描述性的 "Sales Revenue"。

**列隐藏**

- 有时某些列与可视化展示无关。这个 transformation 允许你隐藏特定列。
- 通过隐藏不必要的列，可以让可视化更简洁，聚焦于关键信息。

**列重排序**

- 按期望的顺序显示数据，重新排列列至关重要。这个 transformation 让你按需重排各列。
- 例如，如果你的表有 "Date"、"Product" 与 "Sales" 三列，你可以重排为更合逻辑的顺序（如 Date → Product → Sales）。

**自定义表头**

- 这个 transformation 还允许你为列设置自定义表头。当你想提供更多上下文或提升可读性时，这很有价值。
- 不必使用 "Column A" 这样的通用表头，你可以指定有意义的标签，例如 "Product Name" 或 "Total Units Sold"。

**简单而强大**

- 尽管用途广泛，这个 transformation 用起来依然直观。你可以在 Grafana 面板中快速配置它。
- 通过组合重命名、隐藏与重排序，你可以做出干净、信息量充足的表格，把正确的信息按正确的顺序呈现出来。

更多关于这个 transformation 的内容见[这里](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#organize-fields-by-name)。

## 3. Filter data by value

**Filter data by value** 是另一种把信息过滤到面板所需层级的绝佳方式。我很喜欢这里做 AND 运算的能力，或者用 "Match all" / "Match any" 选项做 OR 运算。对我来说，这非常适合把一堆条件串起来。在这个例子里，我筛选出状态为 In Progress 或 Deploying 的 issue。

最近我们新增了 "filter by substring value" 作为匹配类型。再结合 transformation 的变量支持（feature toggle），可以让仪表盘里的过滤变得轻而易举。更多关于 filter data by value 的内容见[这里](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#filter-data-by-values)。

## 4. Sort by

有时数据出来的顺序不是我们想可视化的顺序——甚至根本没有顺序。**sort by** transformation 对单列排序非常有用。在 group by 之后用它按计数降序排序尤其有用，这样柱状图里最大值就在最上面。更多内容见[这里](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#sort-by)。

## 5. Partition by values

**Partition by values** 是个神奇得不得了的 transformation。它的主要用例是把单个 SQL 结果（一个长/高 frame）拆成多个 series。在这个功能出现之前，你必须为每个 series 单独查询，而且还得提前知道有哪些 series！

这个 transformation 接收一张表，按一个或多个字段把它切成 N 张表。把单个数据集拆成多个，这非常方便。在下面的例子里，我按优先级把客户升级请求（customer escalation）列表拆开，以便按优先级理解周期时间的 p50 与 p99。很好用。对 XY 数据集、柱状图等非常有用。更多内容见[这里](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#partition-by-values)。

## 附赠：group by 与图例中的百分位数

前段时间我想要一种理解某个字段第 99 百分位的方式，但图例里只能做基础数学（max、min、count 等）。于是我加上了可计算任意百分位（1-99）的能力。这个能力现在已在 Grafana Cloud 中可用，并会随 Grafana 11.1 推广到本地部署环境。你既可以在 Legend 的 "value" 选项里看到它，也可以在 group by 里用它做计算。玩得开心！

## 今天就开始用 transformations

关于 transformation 能做什么，我只是浅尝辄止；Grafana 中有 30 多种不同的 transformation 函数。上面列出的只是我个人最喜欢的几个，还有更多可能更适合你的用例。前往[我们的文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)了解更多，如有疑问欢迎在社区论坛联系我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：transformation 是在浏览器（前端）里对 data frame 做的后处理，而不是把计算下推给数据源。这意味着：一，它不会增加后端查询成本；二，它只能处理已经被查询返回的数据，因此像「先聚合再过滤」这类需要下推的操作仍然要在 PromQL / SQL 里完成。另外，transformation 可以被 dashboard variable 参数化（文中提到的 feature toggle），这才让「一份面板适配多种过滤条件」成为可能。

---

## 总结

**关键结论**

- 例如，如果你的查询返回一个名为 "col1" 的列，你可以把它改名为更具描述性的 "Sales Revenue"
- 我用 Grafana OSS 已经七年了，从 Grafana 5.0 开始
- 在下面的例子里，我按优先级把客户升级请求（customer escalation）列表拆开，以便按优先级理解周期时间的 p50 与 p99

**行文脉络**

- 1. Group by
- 2. Organize fields by name
- 3. Filter data by value
- 4. Sort by
- 5. Partition by values
- 附赠：group by 与图例中的百分位数
- 今天就开始用 transformations

*（本段由正文结构与核心要点自动整理。）*
