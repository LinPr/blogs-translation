# Grafana 2.6 Beta 发布

> 原文标题：Grafana 2.6 Beta Released
> 原文链接：https://grafana.com/blog/grafana-2-6-beta-released/
> 发布日期：2015-12-05

---

## 核心要点

- 2.6 之所以只发 beta，唯一原因是同时上线的新 InfluxDB 查询编辑器与旧版机制完全不同，需要更多反馈与测试才敢转正。
- 呼声最高的 **Table Panel** 终于落地，可消费 time series、table、annotation 与 raw JSON 四类数据。
- `To Table Transform` 决定表的形状：`Time series to rows`、`Time series to columns`、`Time series to aggregations`、`JSON Data` 四种模式同一份查询结果可长出完全不同的表。
- Column Styles 只负责日期与数值的格式化、着色，不改变行列语义；聚合准确度取决于查询侧的聚合方式与取回的数据点数。
- 破坏性变更只有一条：Elasticsearch 手写 JSON 的查询不再支持（这些查询在 2.5 里本来就几乎跑不通）。

## 导读

这篇是 Grafana 2.6 beta 的发布公告，回答的是「为什么这次只给 beta、以及新东西怎么用」。功能上的主角是拖了很久的 Table Panel：它把「查询结果」和「表格长什么样」拆成两层，中间塞进一个 `To Table Transform`，于是同一份 time series 能变成行式、列式或聚合表。另一半主角是新 InfluxDB 编辑器，用函数链替代了旧的平铺查询，顺带解开了 `group by time` 的强制约束。原文写作时官方文档还没更新，所以这篇博客本身就是当时唯一的用法说明。

---

## 版本亮点

这个版本新增了一个 panel，也就是呼声最高的 **Table Panel**。是的，它终于来了。之所以以 beta 状态发布，是因为这个版本同时包含了一个新的、更强大的 InfluxDB 查询编辑器。新编辑器的运作方式与旧版差别很大，需要更多反馈和测试才能发布稳定版。

现在就可以下载 Grafana 2.6 beta。

主要文档页面还没有补上新 table panel 与新 InfluxDB 编辑器的用法，所以暂时请以这篇博客作为指引。

### Table Panel

{{< figure src="/images/posts/grafana/018-grafana-2-6-beta-released/01-table-transform.svg" caption="Table Panel 的数据流：查询层只负责取数，To Table Transform 决定 series 落到行还是列、是否先聚合，最后 Table Panel 按定下的行列渲染；Column Styles 只影响格式，不改语义。" >}}

新 table panel 非常灵活，既支持 time series 的多种模式，也支持 table、annotation 与 raw JSON 数据。它还提供日期格式化、数值格式化以及着色选项。

#### Time series to rows

在最简单的模式下，你可以把 time series 转成行。这样你会得到 `Time`、`Metric`、`Value` 三列，其中 `Metric` 是 time series 的名字。

#### Table Transform

上面那张截图是 **Table Panel** 的 options 页。最重要的选项是 `To Table Transform`，它控制 metric/data 查询的结果如何被转成一张表。

> 💡 **译注**：2.6 之前，Grafana 的查询结果本质上是一个「series → 时间点序列」的矩阵，panel 各自决定怎么画；表格没法直接吃这种结构，因为行与列的语义完全取决于读者想怎么看。`To Table Transform` 就是把这一步显式抽出来：查询层只负责取数，panel 层只负责渲染，中间这层决定「series 落到行还是列、要不要先聚合」。抽出来的好处是同一句查询能复用出多张表，代价是多了一个必须理解的概念。

#### Column Styles

column styles 让你控制日期和数字的格式化方式。

### Time series to columns

这个 transform 让你把多条 time series 按时间对齐分组，结果是一列 `Time`，加上每条 time series 各占一列。

在上面那张截图里可以看到，同一句 time series 查询，只把 `To Table Transform` 改成 `Time series to columns`，就变成了另一张表。

### Time series to aggregations

这个 transform 的工作方式与 Graph panel 里的 legend values 非常像。每条 series 占一行。在 Options 页里，你可以用 Columns 区域的加号按钮挑选想要的聚合。

你需要考虑这些聚合能有多准。这取决于 time series 查询里用了哪种聚合、取回了多少个数据点等等。time series 聚合是在时序数据库完成聚合**之后**，再由 Grafana 计算的。

> 💡 **译注**：这句话是这一节的关键。Grafana 拿到的是数据库已经按时间窗口算好的点，它再做一次 `max`/`avg` 只是在「点」上做二次归约，不是在原始数据上重算。所以查询用 `1m` 粒度取点、panel 再求 `max`，得到的其实是「每 1 分钟最大值里的最大值」；想拿到整个区间的真实最大值，必须让数据库侧直接算（见下面 Elasticsearch 不带 `Date Histogram` 的做法）。

#### Raw logs queries

如果你想展示 Elasticsearch 里的文档，把第一个 metric 选成 `Raw Document`。

再配合 `JSON Data` 这种 table transform，你就可以挑选文档里哪些字段要显示在表中。

#### Elasticsearch aggregations

你也可以发不带 `Date Histogram` 的 Elasticsearch 聚合查询。这样就能用 Elasticsearch 的 metric 聚合，为所选时间范围拿到准确的聚合值。

> 💡 **译注**：`Date Histogram` 会强制把时间切成桶，聚合只能在桶内发生，于是「整个时间范围的最大值」只能退化成「各桶最大值再取最大」。去掉它之后，Elasticsearch 对区间内全部文档直接算一次 metric 聚合，结果才是精确的——这正是上一节那个「二次归约」问题的正解：能下推的聚合就下推。

#### Annotations

table 也可以显示你在 dashboard 里启用的任何 annotation。

### 新的 InfluxDB 编辑器

新的 InfluxDB 编辑器灵活、强大得多。它支持嵌套函数，比如 `derivative`。它沿用了 Graphite 查询编辑器的同一套做法：把嵌套函数呈现为一串函数变换。它试图简化并统一 InfluxDB 查询语言本身的复杂性。

新编辑器还允许你去掉 group by time、选择 `raw` 表数据。这一点与新 table panel 配合起来非常有用——可以展示存放在 InfluxDB 里的原始日志数据。

> 💡 **译注**：旧编辑器的输入框里躺着的是一整条 InfluxQL 字符串，函数能不能嵌套、参数有没有写错，全靠人肉读字符串。把嵌套函数摊成「链」之后，每个函数是一个可编辑的节点，前一步的输出就是后一步的输入，顺序即执行顺序；错误定位从「整句重读」变成「看是哪一环」。`group by time` 可以被去掉，意义同样重大：它原本是 InfluxDB 把点按窗口归约的开关，关掉它才能拿到逐条原始数据，表格也才可能显示原始日志行。

### 破坏性变更

- **Elasticsearch**：不再支持手动编辑 JSON 的查询（这些查询在 2.5 里本来就几乎跑不通）

### Changelog

2.6 版本包含的所有内容的详细列表与 GitHub issue 链接，请见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

现在下载 Grafana 2.6 beta

Grafana 2.6 功能演示 dashboard

---

#### 现在下载 Grafana 2.6 beta

#### 感谢项目赞助方

- [Raintank](http://raintank.io)
- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

## 总结

- **beta 是流程判断，不是功能残缺**：Table Panel 本身可用，卡住转正的是 InfluxDB 编辑器——它改的是交互范式，只能靠真实用户反馈收敛。
- **Table Panel 的价值在「多一种消费方式」，不在「多一个图表类型」**：同一份 time series 查询换个 transform 就能变成行式清单、宽表或聚合汇总表。
- **聚合准确度的责任在查询侧**：Grafana 的二次聚合只对已取回的做归约，粒度和聚合函数选错，表里数字再好看也是错的；能用 Elasticsearch / InfluxDB 侧聚合就别留给 panel。
- **`group by time` 是拿原始数据的开关**：不关掉它就拿不到逐条记录，raw log 展示、`Raw Document` + `JSON Data` 这条路都走不通。
- **升级前先确认没人依赖手写 JSON 查询**：Elasticsearch 的手动编辑查询在 2.6 被移除，2.5 里勉强能跑的配置需要在升级前迁移或删除。
