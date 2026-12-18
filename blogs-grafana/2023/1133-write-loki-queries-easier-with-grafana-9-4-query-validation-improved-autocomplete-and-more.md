# 在 Grafana 9.4 中更轻松地编写 Loki 查询：查询校验、改进的自动补全等

> 原文标题：Write Loki queries easier with Grafana 9.4: Query validation, improved autocomplete, and more
> 原文链接：https://grafana.com/blog/write-loki-queries-easier-with-grafana-9-4-query-validation-improved-autocomplete-and-more/
> 发布日期：2023-03-08

---

## 核心要点

- Grafana 9.4 为 Loki 查询编辑器加入**查询表达式校验**：不运行查询就能实时看到 LogQL 的错误位置与错误字符，支持多行查询。
- 自动补全会根据当前查询推荐解析器类型（如 `logfmt`、`JSON`），并把解析器抽取出的标签纳入 `sum by()` 这类聚合的补全——此前抽取标签不被推荐。
- 代码编辑器内嵌查询历史；查询历史仍保存在 Grafana 内部数据库中，query builder 路径同样可用。
- 新增**查询数据量估算**，由 Loki 新的 TSDB index 支撑，让你在跑查询前判断它对性能与资源的冲击。
- log browser 更名为 **label browser**，位置移到 query builder 与 code editor 都能访问的中性位置，并改成 modal。
- 9.4 可在指标查询结果下展开 **Logs sample** 查看贡献该指标的样本日志，并一键以 split view 打开日志查询。

## 导读

写 LogQL 的痛点是反馈太慢：写完一条查询、跑一次、等结果、发现是某个字符写错了。Grafana 9.4 针对 Loki 的这批更新，本质上是在把反馈提前——把「跑一次才知道错」变成「边写边标红」，把「凭记忆写解析器和标签」变成「编辑器直接推荐」，把「跑完才知道扫了多少数据」变成「先给估算」。下面逐项过一遍这些改动，以及在 Explore 里具体怎么用。

---

每一段成功的数据探索之旅，都始于一条构造出来的查询。因此在[最新的 Grafana 版本](https://grafana.com/blog/2023/02/28/grafana-9.4-release/?pg=write-loki-queries-easier-with-grafana-9-4-query-validation-improved-autocomplete-and-more&plcmt=in-text)中，我们很自豪地推出若干旨在改进 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 查询体验的新功能。从查询表达式校验，到在代码编辑器中直接看查询历史等等，这些更新一定能让 Grafana 中的查询更高效、更直观，帮你省下时间和烦躁。

## 查询表达式校验

为了加快写出正确 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 查询的过程，我们加了一个新功能：查询表达式校验。或者按我们团队内部的叫法，一个「红色波浪线」功能——它用的正是你在文字处理软件里打错字时看到的那种波浪线 🙂。有了查询校验，你不必运行查询就能知道它是否正确，而是能实时得到「查询不合法」的反馈。这时红色波浪线会指出错误的确切位置，以及哪些字符不对。查询表达式校验同样支持多行查询。

## 改进的自动补全

在过去几个版本里，我们为 Loki 代码编辑器及其自动补全做了大量改进。在当前版本中，补全建议的质量进一步提升，它能更好地识别场景，给出更高质量的建议。

最大的改进之一，是能根据你的查询看到建议的解析器类型（例如 `logfmt`、`JSON`）。这与 [query builder 提示中的建议解析器](https://grafana.com/docs/grafana/latest/datasources/loki/query-editor/?pg=write-loki-queries-easier-with-grafana-9-4-query-validation-improved-autocomplete-and-more&plcmt=in-text#hints?pg=blog&plcmt=body-txt) 类似，两者都能帮你写出更贴合数据的查询。此外，如果你在查询里用了解析器，那么包括解析器抽取出的标签在内的所有标签，都会在带分组的区间聚合（例如 `sum by()`）中被建议出来。此前抽取出来的标签不会被建议。

## 代码模式下的查询历史

Loki 的[代码编辑器](https://grafana.com/docs/grafana/latest/datasources/loki/query-editor/?pg=write-loki-queries-easier-with-grafana-9-4-query-validation-improved-autocomplete-and-more&plcmt=in-text#code-mode?pg=blog&plcmt=body-txt) 现在把查询历史直接集成进来了。你之前跑过的查询，会在你开始写新查询时立即显示出来。这个功能在 Explore 里尤其有用——在那里你往往不是从零开始，而是想复用之前的工作。如果你更喜欢用 query builder 写查询，或者在代码编辑器里就是找不到上一条查询，你仍然可以使用查询历史：它通过把查询保存在 Grafana 内部数据库中来持续跟踪。

## 查询数据量估算

理解查询的影响并不容易，所以我们引入了一个新功能，让用户能预估所输入查询将处理多少数据。它会把估算值显示给用户，提供关于该查询对性能和资源潜在影响的有价值信息。这个功能不仅帮用户做出有依据的决策，还通过揭示所涉及的数据处理量来优化查询编写体验。这得益于 Loki 新的 [TSDB index](https://grafana.com/blog/2022/12/01/grafana-loki-2.7-release/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：数据量估算能做到「不执行查询就给数字」，前提是索引本身记录了足够的信息。Loki 2.7 引入的 TSDB index 会按时间窗口把 label 与 chunk 的对应关系组织成可统计的结构，因此可以在读索引阶段就推算出大致要扫多少数据，而不必真的去拉日志内容。这也是为什么这个功能依赖的是存储层改造，而不是编辑器层的技巧。

## 标签浏览器

标签浏览器（原名 log browser）在 Grafana 9.4 中做了一些调整。这个功能被移到了 UI 中更中性的位置，因此在 query builder 和 code editor 中都能访问。此外，标签浏览器被改成了 modal。这在仪表盘中组合查询时提升了效率，给展示所有相关数据留出了更多空间。

## 日志样本

我们知道，很多在 Explore 中编写指标查询的用户，希望能看到为该指标做出贡献的样本日志行。这正是我们在 Grafana 9.4 中带给你的功能！我们相信这能帮助调试过程——主要是通过让你基于日志行内容添加行过滤（line filter）或标签过滤，来收窄指标查询范围。要看日志样本，点击指标结果下方折叠的 Logs sample 面板即可。

此外，如果你想与日志行交互或修改日志查询，点击 Open logs in split view 按钮，日志查询就会在分屏视图中执行。

## 全新的日志详情

在 Grafana 9.4 中，我们给日志详情的所有字段引入了「Filter for this field instead of the message」按钮（外观是一个眼睛图标）。使用这个按钮，你就不必在 LogQL 查询里[折腾](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=blog&plcmt=body-txt/#line-format-expression) `line_format` 操作了。改用这个图标选中你关心的标签，Grafana 就只展示与该标签关联的信息。此外，你还可以使用「Filter for value」按钮（外观是带加减号的放大镜）来调整 LogQL 的 stream selector 或标签过滤操作。

进一步地，我们清理了日志详情，只显示索引标签或抽取出来的标签。以前 Grafana 会尝试探测比 Loki 实际返回更多的标签，我们也明白过去的「labels」与「detected fields」之间的差异难以理解。好消息是，Loki 数据源会在编辑器中推荐正确的解析器，让你仍然能看到所有抽取出来的标签。

> 💡 **译注**：这里清理掉的其实是两个概念的混用。Loki 的 label 是索引的一部分，基数必须很低；而 `line_format` 之后看到的字段、或者从日志内容里 JSON 解析出来的字段，只是「查询时抽取」，不参与索引。以前 UI 把两者放在同一列里，用户会以为「我看到的字段都能用来选流」。现在只展示索引标签与显式抽取的标签，界限清楚了，代价是你得先在查询里写解析器。

## 行数上限显示

最后一点：Grafana 9.4 中 Loki 数据源对查询选项做了一点小改进，现在总会显示[配置的行数上限（line limit）](https://grafana.com/docs/grafana/latest/datasources/loki/query-editor/?pg=write-loki-queries-easier-with-grafana-9-4-query-validation-improved-autocomplete-and-more&plcmt=in-text#configure-query-settings?pg=blog&plcmt=body-txt)。这让你能更清楚地知道结果中最多会看到多少行日志。

*[现在就下载最新版 Grafana 9.4](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或者在 [Grafana Cloud](https://grafana.com/get/?pg=blog&plcmt=body-txt) 上试用——它有慷慨的永久免费层，以及适配各种使用场景的套餐。[今天免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **这一批更新的共同方向是把反馈提前**：校验在你键入时给结果，补全基于上下文猜解析器，数据量估算在读索引阶段给数字，都不需要先跑一次查询。
- **抽取标签进补全是实用度最高的一项**：用了解析器之后，`sum by()` 里能直接补出 `| json` 抽出来的字段，省掉了反复查字段名的动作。
- **数据量估算依赖 Loki 2.7 的 TSDB index**，所以它是「存储层改造带来的编辑器体验」，不是纯前端功能。
- **label browser 与 log details 的清理在划清索引边界**：能被用来选流的只有索引标签和显式抽取的标签，这个区分对写对 LogQL 很关键。
- 适用版本：以上能力随 Grafana 9.4 提供，其中数据量估算还要求 Loki 侧启用新的 TSDB index。
