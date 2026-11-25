# 有问必答：如何在 Grafana 的 SQL 数据源里给 dashboard 变量做别名

> 原文标题：Ask Us Anything: How to Alias Dashboard Variables in Grafana in SQL
> 原文链接：https://grafana.com/blog/ask-us-anything-how-to-alias-dashboard-variables-in-grafana-in-sql/
> 发布日期：2019-07-18

---

## 核心要点

- 问题：怎么把 `fe03-s3-x883` 这类难看的 ID / 序列号，在下拉框里显示成 `harry`、`alice` 这样的可读名字，但查询时仍用原始 ID？
- 解法：把「ID → 显示名」映射表放进 Grafana 能访问的 SQL 数据源（MariaDB/MySQL 或 Postgres 都行），用 **query variable** 一次查出两列。
- 关键是列别名：赋给 `__text` 的列决定下拉框显示什么，赋给 `__value` 的列决定 Grafana 真正发查询时代入什么值。
- 这套做法对重复行（repeat over row）、面板标题同样有效，不只是下拉框。
- 原文这组截图的 URL 已损坏，无法复原；正文按原意描述各步骤对应的界面位置。

## 导读

这篇是 Grafana 官方「Ask Us Anything」栏目里的一个具体问答：dashboard 变量怎么做到「显示友好名、查询用真实 ID」。原问题来自一个需要在行上重复面板的客户，但答案适用于任何变量。读完你会知道该建什么表、变量查询里两列别名各管什么，以及为什么这种做法比在 Grafana 里硬编码映射更可维护。

---

最近有位客户提了个问题，而我很意外我们居然没有一个现成的简单答案：

你如何把某个晦涩的 ID 或序列号（比如 `fe03-s3-x883`）翻译成用户友好的名字（比如「harry」或「alice」）？

在常规的模板语言里，用映射文件之类的做法很容易实现，但在 Grafana 里做这件事要麻烦一点。如果你用的是 SQL（Grafana 现在已支持），有一个简单的小技巧可以做到。

客户问这个问题的场景是在一行上做重复（repeat over a row），但下面的答案对任何变量都适用。

我们先假设一份刻意简化但足够说明概念的数据：

| **service\_id** | **display\_name** |
| --- | --- |
| x0032s24 | Alice |
| x123s997 | Bob |
| y83l93 | Charlie |

我们需要把这份数据存进 Grafana 能访问的数据源。我用的是 MariaDB/MySQL，Postgres 也可以。

*（图：在 Grafana 服务器上快速安装 MariaDB 并连上 test 数据库）*

在我的实验环境里，我只是在 Grafana 服务器上快速装了一下 MariaDB 的软件包，然后用了无需认证的 test 数据库。在生产环境里，你当然会以更注重安全的方式来做配置。请特别注意底部那条警告信息。

接下来把数据放进数据库。如果你有超过一小批的条目，去看看把数据导入 MySQL 表的那些现成办法。

*（图：把映射数据写入 MySQL 表）*

好，现在我们要的数据已经在里面了。

*（图：表中的映射数据）*

在你的 dashboard 里，进入 *Dashboard Settings* 菜单的 *Variables* 区域，点 *new* 新建一个变量，按下图类似的方式填写。

*（图：新建 query 类型的变量，填写数据源与查询）*

关键的部分在查询里。凡是赋值给 `__text` 的数据库列，都会在变量被展示时使用；而赋值给 `__value` 的，则是 Grafana 真正发起查询时使用的值。MySQL 数据源的[文档](/docs/features/datasources/mysql/#query-variable)里对这些用法有更多说明。

我们在一张简单的 dashboard 上试试。

*（图：下拉框显示友好名，而查询里用的是原始 ID）*

这里你可以看到，虽然下拉框显示的是我们想要的名字，但查询变量 `$service_id` 实际使用的是数据库中存的值来执行查询。

{{< figure src="/images/posts/grafana/226-ask-us-anything-how-to-alias-dashboard-variables-in-grafana-in-sql/01-flow.svg" caption="一行映射数据被拆成两条路：__text 进下拉框给人看，__value 进查询给数据源用，所以显示名换了，查询语义不变。" >}}

这招对 graph 标题也同样有效。

你甚至可以基于它做循环（loop over it）。

*（图：在重复行 / 面板标题中使用变量别名）*

> 💡 **译注**：为什么非要绕到 SQL 里做映射？因为 Grafana 的 query variable 本质是「一条返回若干行的查询」，变量系统只认 `__text` 与 `__value` 两个保留列名，并不理解业务语义。把映射关系放在数据库里，好处是增删改都只改数据、不用改 dashboard JSON，而且复用同一个数据源；代价是每次刷新变量都会多一次查询，映射表很大时要给它建索引、必要时加 `WHERE` 过滤。

**有关于监控最佳实践的问题想问我们？发邮件到** **[help@grafana.com](mailto:help@grafana.com)****。**

## 总结

- 记住两个保留列：`__text` 管显示、`__value` 管查询，别把两者搞反，否则面板查出来的数据会对不上名字。
- 映射表放 SQL 里而不是硬编码在 dashboard 里，改一个名字不用动面板配置，也不必重新导入 JSON。
- 这套机制不限于下拉框：repeat、面板标题、乃至查询模板里都能用同一个变量。
- 变量查询会随 dashboard 刷新反复执行，映射表大了记得加索引，并尽量缩小返回行数。
- 原文截图的 URL 已随站点改版失效，界面细节以你所用 Grafana 版本的 Variables 页面为准。
