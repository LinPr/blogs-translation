# Grafana 4.5 发布

> 原文标题：Grafana 4.5 Released
> 原文链接：https://grafana.com/blog/grafana-4-5-released/
> 发布日期：2017-09-14

---

## 核心要点

- **Prometheus 查询编辑器**重写：语法高亮、指标/函数/range vector 自动补全，并且把函数文档直接嵌进了编辑器，写 PromQL 不用再开一个浏览器标签。
- **Table 面板支持单元格链接**：用当前行的列值拼出 URL 模板，表格立刻变成跨 dashboard、跨系统的钻取入口。
- **Query Inspector** 首次把查询请求与响应原文暴露给使用者，图不出来或画得不对劲时，可以直接看后端到底返回了什么。
- **MySQL** 拿到同一套富查询编辑器；**Elasticsearch** 支持点击表格里的值直接添加 ad-hoc filter，且这类 filter 改用 phrase match，在非 keyword 字段上也能生效。
- 破坏性变更：InfluxDB/Elasticsearch 的 “Group by time interval” 更名为 **“Min time interval”**，且从此恒为自动分组时间的**下限**——原本用作硬区间的配置会失去约束力。
- **Graphite 1.0** 的三十余个新函数（`mapSeries`、`groupByNodes`、`movingMin` 等）只有在数据源设置里把版本切到 `1.0.x` 之后才会出现。

## 导读

这是 Grafana 4.5 的发布公告，回答的是「这一版把日常查数据的体验改到了什么程度」。结论可以概括成三件事：查询从「盲写」变成「有高亮的编辑器」（Prometheus、MySQL），排障从「猜」变成「看」（Query Inspector），取数从「看一眼」变成「点进去」（Table 单元格链接）。同时它夹带了一条容易被漏读的破坏性变更——`Group by time interval` 改名并改成下限语义，升级后原本用来锁死聚合粒度的时间区间会悄悄松掉。读完你会知道这四组改动各自解决什么问题、Graphite 的 30 多个新函数为什么「装了也看不到」，以及升级前该先翻哪一段 changelog。

---

Grafana v4.5 现在[可以下载了](/grafana/download?pg=grafana-4-5-released&plcmt=in-text)。这个版本对 Prometheus、Elasticsearch、MySQL 以及 Table 面板都做了相当重要的改进。

## [Prometheus](/oss/prometheus/?pg=grafana-4-5-released&plcmt=in-text) 查询编辑器

新的查询编辑器带有完整的语法高亮，并对指标、函数和 range vector 提供自动补全。除此之外，函数文档也直接集成进了查询编辑器里！

> 💡 **译注**：内置函数文档这件事的价值不在「省一次搜索」，而在「写出合法 PromQL 的反馈环变短了」。4.5 之前，PromQL 是一段纯文本：`rate(http_requests_total[5m])` 里的窗口写错、函数参数顺序写错，编辑器都不会提示，只有等查询发出去、图空着回来才知道有问题。补全把「可用的指标名、可用的函数签名」变成了编辑器已知的信息，range vector 补全还顺带提醒你「这个函数要的是区间而不是瞬时值」。对新手来说，这直接把「照抄别人的查询」和「自己写出查询」之间的台阶削掉了一截。

下图是一次面板查询经过的链路，也是这一版新增的 Query Inspector 所观测的位置：

{{< figure src="/images/posts/grafana/049-grafana-4-5-released/01-query-path.svg" caption="面板只负责把「要什么」表达成 query model，翻译成后端语法和网络往返都发生在 DataSource 插件这一层；Query Inspector 截获的正是插件层的 request/response 原文。" >}}

面板只负责把「要什么」表达成 query model，真正翻译成后端语法的是 DataSource 插件，网络往返也发生在插件这一层。Query Inspector 截获的正是插件层的 request/response 原文，所以它看到的东西和面板最终渲染出的图形之间还隔着一步数据处理——这正是它能用来区分「后端没返回」和「返回了但画错了」的原因。

### Elasticsearch：从 Table 面板直接添加 ad-hoc filter

原文这一节只有标题、没有展开正文（发布时漏掉了段落），对应内容见下方 changelog 中的「新特性」与「增强」两条：点击表格里的值即可添加 ad-hoc filter，并且这类 filter 已从 term filter 改为 query phrase match filter。

{{< figure src="/images/posts/grafana/049-grafana-4-5-released/02-term-vs-phrase.svg" caption="同一个「点击表格里的值」动作，前后走的是两条不同的查询路径：term filter 要求字段未被分词，phrase match 走分词后的查询路径，所以 4.5 之后在默认 text 字段上才真的能筛出结果。" >}}

> 💡 **译注**：从 term 换成 phrase match 不是措辞问题，而是「点了没反应」这类 bug 的根因修复。term filter 要求字段是 keyword/raw（未分词的精确值），而 Elasticsearch 默认把字符串字段做成 `text`（分词后存进倒排索引），对着 `text` 字段发 term 查询，命中率基本为零。phrase match 走的是分词后的查询路径，于是「在表格里点一下 `error` 加过滤」在普通 `text` 字段上才真的能筛出东西。

### Table 单元格链接！

可以创建列样式，把单元格变成链接：链接用单元格里的值（或这一行的其他值）生成指向另一个 dashboard 或另一个系统的 URL。比如把 Table 面板当作入口，钻取到更详细的 dashboard，或者跳到工单系统。

### Query Inspector

Query Inspector 是一个新特性，用来展示查询的请求与响应。当一个图没有显示出来、或者显示的东西和你预期的完全不一样时，它会很有帮助。更多信息见[这里](https://community.grafana.com/t/using-grafanas-query-inspector-to-troubleshoot-issues/2630?pg=grafana-4-5-released&plcmt=in-text)。

## 变更日志

### 新特性

- **Table 面板**：把单元格的值渲染成链接，链接的 URL 模板可以引用当前表格行的变量。[#3754](https://github.com/grafana/grafana/issues/3754)
- **Elasticsearch**：在 Table 面板里点击值即可直接添加 ad hoc filter [#8052](https://github.com/grafana/grafana/issues/8052)。
- **MySQL**：新的富查询编辑器，带语法高亮。
- **Prometheus**：新的富查询编辑器，带语法高亮、指标与 range 自动补全，以及内置函数文档。[#5117](https://github.com/grafana/grafana/issues/5117)

### 增强

- **GitHub OAuth**：支持拥有 100+ 个团队的 GitHub organization。[#8846](https://github.com/grafana/grafana/issues/8846)，感谢 [@skwashd](https://github.com/skwashd)
- **Graphite**：对 Graphite API `/metrics/find` 的调用，现在大多数情况下会带上面板或 dashboard 的时间范围（`from` 与 `until`），[#8055](https://github.com/grafana/grafana/issues/8055)
- **Graphite**：新增 Graphite 1.0 函数，只有把数据源设置里的版本设为 `1.0.x` 才可用。新增函数：`mapSeries`、`reduceSeries`、`isNonNull`、`groupByNodes`、`offsetToZero`、`grep`、`weightedAverage`、`removeEmptySeries`、`aggregateLine`、`averageOutsidePercentile`、`delay`、`exponentialMovingAverage`、`fallbackSeries`、`integralByInterval`、`interpolate`、`invert`、`linearRegression`、`movingMin`、`movingMax`、`movingSum`、`multiplySeriesWithWildcards`、`pow`、`powSeries`、`removeBetweenPercentile`、`squareRoot`、`timeSlice`，关闭 [#8261](https://github.com/grafana/grafana/issues/8261)
- **Elasticsearch**：ad-hoc filter 现在使用 query phrase match filter 而不是 term filter，因此在非 keyword/raw 字段上也能工作 [#9095](https://github.com/grafana/grafana/issues/9095)。

### 破坏性变更

- **InfluxDB/Elasticsearch**：名为 “Group by time interval” 的面板与数据源选项，现在更名为 “Min time interval”，并且它现在始终为自动分组时间定义一个**下限**，不再需要写 `>` 前缀（该前缀仍然可用）。理论上，这对已有 dashboard 的实际影响接近于零。但它确实意味着：如果你曾用这个设置来硬性指定一个分组时间区间，比如 “1d”，那么当你把时间范围缩放到足够宽时，实际的分组区间可以超过 “1d”——因为这个设置现在始终被当作下限来考虑。

这个选项现在已被重命名（并挪到了查询上方的 Options 子区域）：

数据源选择、选项与帮助现在都位于你的指标查询上方。

{{< figure src="/images/posts/grafana/049-grafana-4-5-released/03-min-time-interval.svg" caption="旧语义下设定值是「钉子」，新语义下是「地板」：窄时间范围仍取设定值，时间范围拉宽后自动步长可以超过它，于是同一块面板在两个时间窗下的点密度不再一致。" >}}

> 💡 **译注**：这条改动真正会咬人的地方在于「理论上零影响」这个判断的成立条件。旧语义下 `1d` 是一个钉子：不管时间范围多宽，一小时一个点就是一小时一个点。新语义下它是一个地板：查询 30 天时，Grafana 会为了不超过面板像素数而自动把区间放大到 `1d` 以上。结果是同一块 dashboard 在「最近 6 小时」和「最近 30 天」两个视图下，点的密度不再一致——依赖「点数恒等于时间跨度 / 1d」的告警表达式或容量估算，会在拉长时间范围后悄悄失真。

### 次要变更

- **InfluxDB**：绝对时间范围的时间过滤改为闭区间（inclusive）而不是开区间（exclusive），[#8319](https://github.com/grafana/grafana/issues/8319)，感谢 [@Oxydros](https://github.com/Oxydros)
- **InfluxDB**：查询中的 tag filter 现在会用括号包起来 [#9131](https://github.com/grafana/grafana/pull/9131)

## Bug 修复

- **Modal 弹窗**：打开/离开弹窗后保持滚动位置 [#8800](https://github.com/grafana/grafana/issues/8800)
- **Templating**：不能再把数据源变量选作其他模板变量的数据源 [#7510](https://github.com/grafana/grafana/issues/7510)
- **安全**：修复了一个 API 漏洞（影响多 org 部署场景）。

## 下载

前往 [v4.5 下载页](/grafana/download?pg=grafana-4-5-released&plcmt=in-text)获取下载链接与安装说明。

## 致谢

非常感谢所有通过提交 PR、报告 bug、在[社区站点](https://community.grafana.com/?pg=grafana-4-5-released&plcmt=in-text)上帮忙以及提供反馈来贡献 Grafana 的用户！

## 总结

- 这一版的重量级改动集中在「写查询」和「查问题」两侧：Prometheus、MySQL 的富编辑器降低写错的门槛，Query Inspector 让「图不对」从玄学变成可核对的事实。
- Table 单元格链接把面板从「只读的展示层」变成「导航层」，最小成本就能做出 drilldown 体系；URL 模板可以用行内任意列的值，跨系统跳转不必再写脚本。
- Graphite 1.0 函数是「按数据源版本开关」的，升级 Grafana 并不会解锁它们，必须到数据源设置里把版本改成 `1.0.x`——这是升级后最常见的「说好的新函数呢」。
- `Group by time interval` → `Min time interval` 的语义变化（硬区间变下限）不会报错、不会崩图，只会让长时窗下的点密度变化，属于最难被发现的那类回归，升级后值得抽查一块长期趋势面板。
- Elasticsearch 的 ad-hoc filter 从 term 改为 phrase match 之后，之前「点了没过滤」的字段会开始生效——对依赖「点了也没事」的人来说反而是行为变化，值得在升级说明里提一句。
