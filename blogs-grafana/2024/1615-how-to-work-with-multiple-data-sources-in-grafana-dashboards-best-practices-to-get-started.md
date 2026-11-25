# 如何在 Grafana 仪表盘中使用多个数据源：上手指南与最佳实践

> 原文标题：How to work with multiple data sources in Grafana dashboards: best practices to get started
> 原文链接：https://grafana.com/blog/how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started/
> 发布日期：2024-11-08

---


## 核心要点

- Grafana 的 big tent 与开源路线意味着你几乎可以拿任何东西当数据源；现在已有超过 150 个数据源插件
- 这个过程要让数据通过三道关卡：数据源插件（Grafana 生态里有超过 150 个）、查询，以及可选的转换（transformation）
- 1. 在同一个面板里使用来自同一数据源的多条查询 2. 用转换连接多个 data frame 3. 使用混合来源查询，处理不同格式与数据库
- 任何对数据源的查询在 Grafana 内部都会变成「data frame」，从而为你提供处理查询结果集的统一基础，无论它来自哪里、原本是什么格式
- 许多 Grafana 可视化支持多个 data frame 的方式，只是让你一次选择查看其中一个，正如我们上面所见

## 导读

Grafana 仪表盘让你能可视化和关联来自广泛来源的数据。用集中化的数据视图，你能更快排障、做出更好的决策、简化监控。（全文分 4 个小节展开。）

---

但对于刚开始上手 Grafana 的人，你可能会有些疑问：到底要怎么创建这种包含不同来源数据的丰富仪表盘？甚至，怎么把来自单一数据源的多条查询放进同一个可视化里？

首先，理解 Grafana 中仪表盘是如何构建的会很有帮助。Grafana 仪表盘由面板组成，面板以漂亮的图表、图形及其他可视化形式展示数据。这些面板是用组件创建的，组件把来自数据源的原始数据转换成可视化。这个过程要让数据通过三道关卡：数据源插件（Grafana 生态里[有超过 150 个](https://grafana.com/grafana/plugins/data-source-plugins/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)）、查询，以及可选的转换（transformation）。

你可以在我们的[技术文档](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)中了解更多关于数据如何从来源流入 Grafana 仪表盘的内容。

本文会走出这个基础模型，讲一讲在 Grafana 仪表盘中如何做这几件事：

1. 在同一个面板里使用来自同一数据源的多条查询
2. 用转换连接多个 data frame
3. 使用混合来源查询，处理不同格式与数据库

你可以在 [Grafana Play](https://play.grafana.org/d/ddyay9nx75gxsf/multiple-data-sources-in-one-visualization?folderUid=e04a2013-1aef-4c39-87e4-4d6c1698820a&from=now-6h&to=now&timezone=utc) 上找到本文所有示例，边读边参考。

## 如何在单个面板中使用多条查询

在 Grafana 中编辑任何可视化时，你通常会在 **Queries** 区域里写一条类似下面截图中的查询。为简单起见，这里我们用的是静态 CSV 数据，而不是 SQL 或 PromQL 查询；这里可以换成任何能得到类似数据集的查询。

我们可以点 **Add query** 按钮创建第二条查询，把两份（可能不同的）数据集注入同一个可视化。我们来加第二条。注意 Grafana 会自动把这些查询命名为「A」和「B」，但你可以改标签让它更具体。

这只是最基础的用法。你可以向任何可视化添加任意多条查询，并给它们都起自定义名字。

这里，我们这个非常基础的示例得到一个可切换的可视化；它实际上是两张表合在一处，底部有个选择器。之所以得到两张表，是因为我们给了 Grafana ***两份互不关联的数据集***。我们真正想要的是单一、统一的表格，所以下一步就是这个！

## 如何用转换连接数据

每当你在 Grafana 中查询数据，都会把数据转换成一种称为 [data frame](https://grafana.com/developers/plugin-tools/key-concepts/data-frames?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text) 的中间格式。许多 Grafana 可视化支持多个 data frame 的方式，只是让你一次选择查看其中一个，正如我们上面所见。要把它们合并，我们需要把两个 data frame 变成一个，这可以用[转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)来实现。

### Merge 转换（UNION 操作）

在上面那个 CSV 例子里，两个 data frame 有相同的 schema 和列。所以最简单的合并方式就是用 merge 转换，如下所示。进入 **Transformations** 标签，点 **Add Transformation**，选择 **Merge**，我们基本上就创建了所有数据的并集（union）。

### Join 转换：对任何 Grafana 查询做类 SQL 的连接

第二个例子里，我们会定义两份存有不同数据的 CSV 数据集（这次是 Grafana 产品及其首次发布年份）。

这种情况下，我们不能简单合并数据集，因为它们的 schema 与列不匹配。所以我们改用「Join by field」转换，并指定按 **ID** 字段做连接。

我们把两个 data frame 合并成另一个，就像 SQL join 操作连接两张表那样。你可能会注意到，新的合并 data frame 有了「限定名（qualified names）」，列名现在变成了「ProductName Dataset1」之类，以标明每列来自哪个来源。如果你不希望这种字段重命名（它有助于保持字段分离），可以再加一个转换「Organize fields by name」来重命名这些字段。

## 如何使用混合来源查询

我们再把这件事推进一步，把 JSON 数据与表格数据连接起来，以说明我们不一定非要用示例测试数据，schema 不必匹配，数据形式（JSON 还是表格）也不必匹配。

前面的例子中，我们用的是 test data 数据源。这一次我们需要选 Mixed 数据源，因为我们要定义多条指向不同来源的查询。

第一条查询取回目标国家列表。在更进一步、更完整的例子里，我们可以把它限制在 Grafana Labs 有业务的国家，但先从不加限制的所有国家开始。

***注意我们在这里给一列起了别名：我把「Code2」字段改名为「iso」，这会在一分钟后变得很重要。*** **Code2** 字段包含两字符国家代码：US 是美国、CN 是中国，以此类推。

第二条查询从 [GitHub 取回机场、直升机场及其他地点的数据](https://raw.githubusercontent.com/samayo/country-json/refs/heads/master/src/country-by-IATA-code.json)。我们使用 [Infinity 数据源插件](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)——这是一个用途广泛的插件，让你能查询并可视化来自 JSON、CSV、XML 和 GraphQL 端点的数据（可以说是处理网上可用数据的一把瑞士军刀）。

创建好这两条查询后，我们按 ***iso*** 字段再做一次 join。然后把数据进一步裁剪，只留下属于机场的大型地点，排除小型直升机场之类，好让数据量更可控。

「Join by field」要求两个 data frame 拥有同名同义的共同字段（这里是 ***iso***）。***所以，如果我之前没给那个字段起别名，就没有共同字段可供连接***，也就无法执行 join。

如果你没有我之前用来做 SQL 别名的那个选项，可以用「Organize fields by name」转换来重命名字段。例如，如果你想连接两个没有共同字段的 JSON data frame，可以在第一步先重命名其中一侧的字段，然后就有共同字段可用于连接了。

来自 GitHub 的那些数据都带有经纬度信息，所以我们只要把可视化类型改成 Geomap，就能得到一张融合了全球最大机场的地图视图，还可以交互。

> **注意**：虽然 Grafana 能执行许多类似数据库的操作，但如果你要处理大数据量，最好在数据进入 Grafana 之前，尽可能在数据库层做过滤。如果你从三个系统各查 10 万条记录，然后在 Grafana 里 join 并过滤到你真正想要的 10 条，性能可能会变慢，因为所需的工作量很大。
>
> 最好的做法是尽可能把工作「下推」到每条数据查询里。我不得不在这份来自 GitHub 的机场 JSON 上用 Grafana 做过滤，因为我无法实时查询它；但如果有办法通过某个服务端点查询，那会更好。

下图示意「多条查询 → data frame → 转换 → 可视化」的流水线：

```
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ Query A      │   │ Query B      │   │ Query C      │
  │ CSV / SQL    │   │ JSON(Infinity│   │ PromQL       │
  │              │   │  )           │   │              │
  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
         ▼                  ▼                  ▼
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ data frame 1 │   │ data frame 2 │   │ data frame 3 │
  │ code, name   │   │ iso, airport │   │ time, value  │
  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
         │                  │                  │
         └────────┬─────────┘                  │
                  ▼                            │
        ┌──────────────────────────┐           │
        │ Transformation           │           │
        │ · Merge     （同 schema） │           │
        │ · Join by field（须同名字段）│         │
        │ · Organize fields（改名） │           │
        └────────────┬─────────────┘           │
                     ▼                         │
        ┌──────────────────────────┐           │
        │ 单一合并后的 data frame   │           │
        └────────────┬─────────────┘           │
                     └─────────────┬───────────┘
                                   ▼
                    ┌──────────────────────────────┐
                    │ Visualization（Table/Geomap） │
                    └──────────────────────────────┘
```

## 小结与延伸学习

用这些技巧，你可以创建从许多不同来源借用并连接数据的丰富仪表盘。同样的技巧不限于两条查询，可以用在三条或更多查询上。

回顾一下，这些技巧之所以可行，是因为三件重要的事：

- 任何对数据源的查询在 Grafana 内部都会变成「data frame」，从而为你提供处理查询结果集的统一基础，无论它来自哪里、原本是什么格式
- Grafana 的 big tent 与开源路线意味着你几乎可以拿任何东西当数据源；[现在已有超过 150 个数据源插件](https://grafana.com/grafana/plugins/data-source-plugins/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)。
- 一套灵活的转换让你能在数据定义内部完成类似数据库的过滤与连接。

对仪表盘创建者来说，这一切意味着你不需要数据集中化，也能做出出色的集中化可视化。如果你想进一步了解 Grafana 如何工作，我们推荐[文档中的数据源章节](https://grafana.com/docs/grafana/latest/datasources/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)。我们的[转换文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=how-to-work-with-multiple-data-sources-in-grafana-dashboards-best-practices-to-get-started&plcmt=in-text)也提供了关于多数据源可用能力的更多信息。最后，你还可以看看我们丰富的[社区投稿仪表盘](https://grafana.com/grafana/dashboards/?pg=graf&plcmt=dashboard-below-text)合集。

> 💡 **译注**：这里的核心心智模型是「Grafana 不把数据源当成黑盒，而是统一成 data frame」。无论底层是 PromQL、SQL 还是 HTTP JSON，进入 Grafana 后都是一张带类型列的宽表，因此 join/merge 才能跨数据源工作。但文末那条注意事项值得反复强调：转换发生在**取回数据之后**，它不能帮你减少查询成本。跨三个系统各拉 10 万条再在 Grafana 里筛出 10 条，代价是三倍网络传输 + 三倍内存 + 一个阻塞的浏览器标签页。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana 的 big tent 与开源路线意味着你几乎可以拿任何东西当数据源；现在已有超过 150 个数据源插件
- 这个过程要让数据通过三道关卡：数据源插件（Grafana 生态里有超过 150 个）、查询，以及可选的转换（transformation）
- 1. 在同一个面板里使用来自同一数据源的多条查询 2. 用转换连接多个 data frame 3. 使用混合来源查询，处理不同格式与数据库

**行文脉络**

- 如何在单个面板中使用多条查询
- 如何用转换连接数据
- 如何使用混合来源查询
- 小结与延伸学习

*（本段由正文结构与核心要点自动整理。）*
