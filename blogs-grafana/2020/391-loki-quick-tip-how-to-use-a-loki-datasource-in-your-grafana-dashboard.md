# Loki 小技巧：如何在 Grafana 仪表盘里使用 Loki 数据源

> 原文标题：Loki quick tip: How to use a Loki datasource in your Grafana dashboard
> 原文链接：https://grafana.com/blog/loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard/
> 发布日期：2020-04-16

---

## 核心要点

- Grafana v6.6 起可以**直接**把 Loki 选作 metric datasource，不必再走「把 Loki 加成一个 Prometheus 数据源」这种 hack。
- 只有 Graph、Gauge、Bar Gauge、Stat 四种可视化能消费 LogQL metric query，旧的 Single Stat 不行。
- interval 除了填固定值，还可以用 `$__interval`，好处是与面板使用同一套 range 和 step。
- 应用没有 metrics 埋点（或改不动代码）时，用日志算指标是唯一能马上做出仪表盘的路子。
- 代价是「指标」口径完全由日志和查询决定，且每次出图都要扫对应时间范围的日志。

## 导读

这篇短帖解决的是一个很具体的窘境：应用没有 metrics 埋点，代码也没法改，但老板要仪表盘。答案是把 Loki 当指标数据源用——对日志写 LogQL metric query，让 Grafana 拿到一组时间序列来画图。文章给出三步操作（选可视化、选 Loki 数据源、写 metric query），并点明哪些面板类型支持、interval 该怎么填。读完你能在五分钟内把一个纯日志应用变成有折线、有 Gauge 的仪表盘，也能判断这条路的天花板在哪里：它衡量的是日志内容，不是服务内部状态。

---

在 Grafana 里，Loki 不再只用于日志可视化了。现在有一种简单的方式，可以把 Loki 数据源当作指标数据源用在你的图表里。

以前要做到这一点得用一个小 hack——把 Loki 添加成一个 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard&plcmt=in-text) 数据源——过程非常繁琐。而 [Grafana v6.6](https://grafana.com/blog/2020/01/27/grafana-v6.6-released/?pg=loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard&plcmt=in-text) 对 Loki 的集成比以往更好。结果是：开箱即用，你就能做出非常漂亮的日志仪表盘，并把它和你的指标仪表盘混在一起。

为什么要把 Loki 当指标数据源用？一个原因是，当你的应用没有做 metrics 埋点时它特别好用。通常指标埋点需要改代码，而你不一定有改代码的权限，这时就可以直接用日志开始搭仪表盘。

开始之前，你需要先把数据送进 Loki。这段视频讲了怎么做：

## 如何把 Loki 数据源当作指标数据源

第 1 步：**选一个可视化。** Graph、Gauge、Bar Gauge 和 Stat 都可以（Single Stat 不行）。

第 2 步：**选一个查询。** 以前唯一的可能是「用 Loki 的 Prometheus 数据源」，现在你可以直接选一个 Loki 数据源。

> 💡 **译注**：v6.6 之前之所以要绕这么一圈，是因为 Graph 等面板只认 Prometheus 类型的查询编辑器与查询接口，而 Loki 的 HTTP API 恰好与 Prometheus 兼容；hack 的做法就是把一个 Prometheus 数据源指向 Loki 的地址。有了 Loki 自己的数据源类型，查询编辑器才知道这里要写的是 LogQL，面板才能直接消费查询返回的时间序列。

第 3 步：**写你的 metric query。** LogQL metric query 的指南在[这里](https://grafana.com/docs/loki/latest/logql?pg=loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard&plcmt=in-text#metric-queries)。interval 你可以选一个固定值，也可以选 Grafana 的 `$__interval` 变量。（后者的好处是使用[相同的 range 和 step](https://www.robustperception.io/step-and-query_range)。）

> 💡 **译注**：LogQL 的 metric query 是在**查询时**把日志流按时间窗口聚合（`rate()`、`count_over_time()` 之类）成时间序列，而不是写入时预聚合。这决定了它的两个特性：一是「指标」口径完全由日志内容和查询表达式决定，同一批日志换个 `|= "error"` 过滤条件就是另一条指标；二是每次出图都要扫一遍对应时间范围的日志，比查原生 metrics 重得多，面板上堆十几个这样的查询就该考虑限流了。

最终你能做出来的东西大致是这样：顶部两个图是用 Loki 当指标数据源做的，底部是典型的 Loki Log Panel。

![日志当指标用：日志推进 Loki 后，由 LogQL metric query 在查询时聚合成 (time, value) 时间序列，Grafana 面板只负责把这条序列画出来。](/images/posts/grafana/391-loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard/01-logql-metric.svg)

就这样！你现在有了一个只用日志做出来的应用仪表盘。

## 想了解更多 Loki？

---

## 总结

- **这条路的准入门槛是「有日志、没埋点」**：有 metrics 就用 metrics，Loki 当数据源是补救手段，不是替代方案。
- **面板类型先确认**：Graph / Gauge / Bar Gauge / Stat 可用，Single Stat 不可用，选错了会直接报查询类型不支持。
- **interval 优先用 `$__interval`**：写死固定值会和时间范围脱节，缩放时间轴时曲线形状会变。
- **口径要写进面板说明**：既然是「日志算出来的指标」，过滤条件就是指标定义的一部分，别人看板时看不到你藏了哪些 `|=` 条件。
- **查询成本随面板数量线性增长**：一张板上十来个 LogQL metric query 时，慢的不是 Loki 写入，而是每次刷新的全量聚合。
