# 进阶技巧：用企业版插件把 Grafana 里的 Datadog 指标用透

> 原文标题：Pro tips for making the most of your Datadog metrics in Grafana with the enterprise plugin
> 原文链接：https://grafana.com/blog/pro-tips-for-making-the-most-of-your-datadog-metrics-in-grafana-with-the-enterprise-plugin/
> 发布日期：2020-04-14

---

## 核心要点

- Datadog 数据源插件最初于 2018 年以 Enterprise 插件形式发布，需要 Grafana Cloud 账号或 Grafana Enterprise 许可才能使用。
- 接入只填两个凭据：Datadog 的 API key 与 App key，路径是 Configuration > Data Sources > Add data source。
- 大仪表盘会撞上 Datadog API 限流，`Cache Interval` 通过缓存唯一查询来绕过，默认 60 秒，可在配置页调整。
- `Alias By` 支持五个内置变量（`$__metric`、`$__display_name`、`$__expression`、`$__aggr`、`$__scope`），用来把冗长的图例压成可读文字，并支持正则。
- 算术查询要切到 `Arithmetic` 查询类型，用 `#` 引用其他查询，例如 `#A * 2` 或 `#A / #B`。
- 模板变量既能取指标列表（`Query` 填 `*`），也能取标签（填 `tag` 或 `scope`），还支持 ad-hoc filters 当全局快速筛选器。

## 导读

这篇是 Datadog 数据源插件的实用技巧合集，回答的是「已经在 Grafana 里连上 Datadog 了，怎么把面板做得像样」。作者按使用顺序走了一遍：装插件、填 key、避开限流、写查询、起别名、做算术、配模板变量和 ad-hoc 过滤器。读完你能拿到一份可直接照抄的配置清单，尤其是 `Alias By` 的变量表与 `#A` 引用语法——这两处是让面板从「能看」变成「好读」的关键。它不讨论 Datadog 与 Prometheus 谁更好，只讲怎么把两者放进同一个 Grafana 里看。

---

> *本文已更新，以反映 Datadog 数据源插件在 Grafana Cloud 用户中可用性的变化。*

又见面了！我们是 Eldin 和 Christine——或者按我们可爱的编辑给我们起的绰号，Regis 和 Kelly——回来写新一篇了。

本周，为了呼应「大帐篷」和社区主题，我们要写的是：把 [Datadog 插件](https://grafana.com/grafana/plugins/grafana-datadog-datasource/)与其他数据源（比如 [Prometheus](https://grafana.com/oss/prometheus/) 和 [Grafana Loki](https://grafana.com/oss/loki/)）的可视化放在一起，如何帮助你在 [Grafana](https://grafana.com/oss/) 里获得更完整的运营视图。

Datadog 是一个流行的监控与分析平台，装个 agent 就能立刻开始采集指标。自从 2018 年我们发布 Enterprise 版 Datadog 数据源以来，这个插件一直在演进。这篇博客里，我们想展示几个自己最喜欢的特性，让你确实能在一个地方、用很少的时间看到全部信息。

## 快速上手

在我们的示例仪表盘里，我们用 graph panel（现已被 [time series panel](https://grafana.com/docs/grafana/latest/visualizations/time-series/) 取代）、[stat panel](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/) 和 [bar gauge panel](https://grafana.com/docs/grafana/latest/visualizations/bar-gauge-panel/) 来可视化一些基础设施指标。

要开始把 Datadog 当作数据源用，先[安装](https://grafana.com/grafana/plugins/grafana-datadog-datasource) Datadog 插件。然后在 Grafana 里进入 Configuration > Data Sources > Add data source 添加数据源，找到 Datadog 数据源并填写连接信息（你需要 API key 和 App key，更多信息见[这里](https://docs.datadoghq.com/api/?lang=bash#authentication)）：

*提示：对于会发起大量查询的大型仪表盘，有可能被 Datadog API 限流。`Cache Interval`（缓存间隔）特性通过缓存唯一查询来帮你绕过这些限制。默认是 60 秒，可在配置页调整。*

> 💡 **译注**：这里说的「缓存唯一查询」是以查询语句本身作为缓存键——同一份 PromQL 式的查询在 60 秒内重复发起时直接命中本地缓存，不再打到 Datadog。所以它对「多个面板共用一个查询」和「自动刷新间隔短于 60 秒」这两种情况最有效；反过来，如果每个面板的查询都不一样，缓存基本不命中，真正该做的是合并查询或拉长刷新间隔。另外要注意代价：缓存期内的新数据看不到，排障时把间隔调小、日常看板调大，是常见做法。

![一次面板查询的链路：插件把面板上的指标、聚合、标签与函数翻译成 Datadog 查询，60 秒的 Cache Interval 挡在 API 之前，命中就直接返回、不再消耗 Datadog 的速率配额。](/images/posts/grafana/389-pro-tips-for-making-the-most-of-your-datadog-metrics-in-grafana-with-the-enterprise-plugin/01-query-path.svg)

## 查询技巧

配好数据源后，新建一个仪表盘、加一个面板，来看看查询编辑器。

如果你熟悉我们其他的查询编辑器，会发现 Datadog 编辑器一样简单！选择指标、聚合方式，再选一个或多个标签（如果你要过滤结果）。数据源也支持你熟悉的所有高级函数：从 `Functions` 下拉框里选，用左右箭头调整函数顺序。

**我们最常用的功能之一是** **`Alias By`** **字段。**

假设你有这样一个指标：

你可以利用这个作用域变量 **$**`aggr(`**$display_name)** 来替换指标名和聚合方式：

以下是可用的变量列表：

- `$__metric` = 替换为指标名
- `$__display_name` = 替换为指标名
- `$__expression` = 替换为完整指标表达式
- `$__aggr` = 替换为指标聚合函数（例如 avg、max、min、sum）
- `$__scope` = 替换为指标作用域（例如 region、site、env、host）

我们也支持一直很有用的正则表达式！

**算术查询提示：** 在查询类型里切换到 `Arithmetic`，用井号（`#`）引用想要的查询。例如 `#A * 2` 会把查询 A 的结果翻倍。两个指标之间的算术同理——你可以在两个查询之间做运算，比如 `#A / #B`。

## 模板变量！

从[模板变量](https://grafana.com/docs/grafana/latest/variables/syntax/)取值有几种方式：指标和标签。要获取可用指标列表，在 `Query` 字段里填星号（`*`）（要返回所有标签，则填入 `tag` 或 `scope`）。

要返回某个指定标签组的标签，使用以下默认类别值之一：

- host
- device
- env
- region
- site
- status
- version

自定义标签组和过滤结果可以通过 `Regex` 字段实现。

## 最后一点

我们最后一个技巧是利用 [ad-hoc filters](https://grafana.com/docs/grafana/latest/variables/variable-types/add-ad-hoc-filters/)。这个变量会作用于仪表盘内所有使用了它的 Datadog 查询，所以你可以把它当作快速筛选器用。Datadog 的 ad-hoc 变量会从标签里取出所有键值对（例如 `region:east`、`region:west`），并把它们用作查询标签。

要创建这个变量，选择 `Ad-hoc` 过滤器类型并选好你的 Datadog 数据源。变量名你可以随便取。

## 了解更多

今天就到这里。Datadog 企业版插件面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/) 许可的客户提供。更多信息与上手方式，请看 [Datadog 解决方案页面](https://grafana.com/solutions/datadog/visualize/)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Datadog)。

欢迎在 [Twitter](https://twitter.com/grafana) 上找到我们，分享你的反馈和可视化作品。祝仪表盘愉快，下次见：Kelly 和 Regis 下线！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——**[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?cta=Datadog)**，包含不限量指标、日志、trace 和用户，长期保留，以及一个 Enterprise 插件。*

---

## 总结

- **凭据只有两个**：API key 用于读数据，App key 用于鉴权应用身份；只填一个多半会得到一个含糊的权限错误。
- **限流问题优先用缓存解决**：`Cache Interval` 默认 60 秒，对「多面板共用查询 + 高频刷新」最有效；每个面板查询都不同时，缓存救不了你。
- **图例可读性靠 `Alias By`**：善用 `$__aggr`、`$__scope`、`$__display_name`，能让 `avg:system.cpu.user{env:prod,host:i-123}` 变成 `avg prod i-123`。
- **算术查询记得切类型**：不切到 `Arithmetic` 就写 `#A`/`#B` 不会生效，这类字段在切换查询类型时容易丢，改完要回看面板。
- **模板变量有两种取数语义**：填 `*` 取指标名，填 `tag`/`scope` 取标签值，两者用途完全不同，混用会得到空列表。
- 一句话：这个插件的价值不是「再画一次 Datadog」，而是把 Datadog 的指标和 Prometheus、Loki 放进同一块面板里对照。
