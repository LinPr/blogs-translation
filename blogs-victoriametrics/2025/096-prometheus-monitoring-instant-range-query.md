# Prometheus 监控：instant 查询与 range 查询详解

> 原文标题：Prometheus Monitoring: Instant Queries and Range Queries Explained
> 原文链接：https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/
> 发布日期：2025-02-21

---


## 核心要点

- 在 Prometheus 中，lookback delta 默认 5 分钟。你可以用 --query.lookback-delta 参数修改
- 在 00:10：系统求值表达式，往回看 5 分钟，找到最后记录的 sample 在 00:09。于是它为 00:10 记录那个值
- 默认情况下，大多数监控工具会往回看 5 分钟以寻找最近的 sample
- 现在，它不再只返回最新值，而是返回该 5 分钟窗口内记录的所有 sample
- 监控系统在 00:10、00:15、00:20、00:25 和 00:30 求值这条查询——本质上每 5 分钟拍一张快照

## 导读

在 Prometheus 中，lookback delta 默认 5 分钟。你可以用 --query.lookback-delta 参数修改；在 00:10：系统求值表达式，往回看 5 分钟，找到最后记录的 sample 在 00:09。于是它为 00:10 记录那个值；默认情况下，大多数监控工具会往回看 5 分钟以寻找最近的 sample。全文分 3 个小节展开。

---

本文是基础监控系列的一部分，旨在为初学者和有经验的用户澄清监控概念：

1. [Counter、Gauge、Histogram 与 Summary](https://victoriametrics.com/blog/prometheus-monitoring-metrics-counters-gauges-histogram-summaries/)
2. instant 查询与 range 查询详解（就是本篇）
3. [函数、子查询、操作符与修饰符](https://victoriametrics.com/blog/prometheus-monitoring-function-operator-modifier/)
4. [告警规则、记录规则与 Alertmanager](https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/)

这些年来，我们收到很多关于 MetricsQL/PromQL 的问题，甚至来自有经验的用户——尤其是关于 range 查询和 instant 查询。本文很基础，但事实证明它对解释「为什么你的查询表现得像现在这样」非常重要。

## Vector 与查询

一次查询可以返回四种不同类型的数据：instant vector、range vector、scalar 和 string。但现在，我们先只关注处理 time series 数据时最重要的两种：instant vector 与 range vector。

> 💡 **译注**：这是 PromQL/MetricsQL 里最容易混淆的一组概念，务必先建立清晰的层次感：**selector（选择器）≠ query（查询）**。`node_cpu_usage` 只是一个选择器表达式，它本身没有「时间概念」；真正决定返回一条数据还是一串数据的，是**你如何求值它**——按 instant 求值（单点）还是按 range 求值（沿时间轴以固定 step 反复求值）。再叠加 `[window]` 这个范围选择器，同一段表达式就可能返回「一个样本」或「一个窗口内的多个样本」。把这三层（表达式 / 求值方式 / 窗口）分清楚，后面所有疑惑都会自然消解。

下图示意三层关系：

```
   第一层：表达式（写什么）
   ┌────────────────────────────────────────────────┐
   │ node_cpu_usage                                 │  ← instant vector selector
   │ node_cpu_usage[5m]                             │  ← range vector selector（带窗口）
   └───────────────────────┬────────────────────────┘
                           │
   第二层：求值方式（怎么跑）│
   ┌───────────────────────▼────────────────────────┐
   │ instant query：在某个时刻求值一次               │
   │ range query  ：沿 [start,end] 每 step 求值一次  │
   └───────────────────────┬────────────────────────┘
                           │
   第三层：返回结果          │
   ┌───────────────────────▼────────────────────────┐
   │ 每个 series 1 个 sample  → instant vector      │
   │ 每个 series N 个 sample  → range vector        │
   └────────────────────────────────────────────────┘
```

从本质上说，查询就是取出 time series 数据并运行计算，从而让它变得有意义。

最简单的查询类型就是只写一个 metric 名称。例如，如果你运行：

```
query: `node_cpu_usage`
```

你会得到所有服务器的 CPU 使用率：

```
// result:
node_cpu_usage{instance="server1"} 100 @ 15:30:00
node_cpu_usage{instance="server2"} 50 @ 15:30:00
```

如果你只关心某台特定服务器，可以用 **label selector** 过滤：

```
query: `node_cpu_usage{instance="server1"}`
```

```
// result:
node_cpu_usage{instance="server1"} 100 @ 15:30:00
```

到这里都直截了当；但事情不会一直这么简单。这里还有一层：instant 查询与 range 查询。

- **Instant query**：在单个时间点求值你的表达式。
- **Range query**：在**一段时间内**反复求值你的表达式（例如每 5 分钟一次：00:00、00:05、00:10……）。它在该时间段内给你多个值，让你看到指标随时间如何变化，通常以图表形式呈现。

回看前面的例子，每条 time series 在特定 timestamp 上都只有一个值。那么这是否意味着 `node_cpu_usage` 和 `node_cpu_usage{instance="server1"}` 是 instant 查询？

并不完全如此。这些既不是 instant 查询也不是 range 查询；它们是**表达式**，只是被当作 instant 查询来求值。更准确地说，它们被称为 **instant vector selector**。

顾名思义，求值 instant vector selector 总是返回 instant vector，也就是每条 time series 一个 sample。你看到的是 instant 查询还是 range 查询，取决于它们如何被求值——通过查询编辑器还是 API。

你可以在 Grafana 里把表达式设为按 range 查询求值。

*在 metrics explorer 中选择查询类型*

现在，结果开始变得不一样了：

```
// result:
node_cpu_usage{instance="server1"} 100 @ 15:30:00
node_cpu_usage{instance="server1"} 75 @ 15:35:00
node_cpu_usage{instance="server1"} 74 @ 15:40:00
node_cpu_usage{instance="server1"} 65 @ 15:45:00
node_cpu_usage{instance="server1"} 70 @ 15:50:00
node_cpu_usage{instance="server1"} 58 @ 15:55:00
```

不再是求值时刻的单个 sample，现在有了从 15:30 到 15:55 的一段数据。因为这次是按 range 查询求值的。

所以澄清一下：像 `node_cpu_usage` 和 `node_cpu_usage{instance="server1"}` 这样的表达式本身并不是查询。它们只是选择器，可以被当作 instant 查询或 range 查询来求值。

### Instant Vector

instant vector 是一组 time series，其中每条 time series 只有一个 sample，即查询运行时最近的那个值。如果你在 15:30 运行 `node_cpu_usage`，它会返回记录时间最接近但不超过 15:30 的那个 sample。

由于 instant 查询只运行**一次**，它自然每条 time series 只返回一个 sample。这就是为什么 instant 查询通常返回 instant vector——不过我们后面会看到，并不总是如此。

例如，如果你把 `node_cpu_usage` 当作 instant 查询求值，你会得到所有服务器最近记录的值：

```
node_cpu_usage{instance="server1"} 100
node_cpu_usage{instance="server2"} 50
```

这给出了不同服务器当前的 CPU 使用率。尽管随时间记录了许多数据点，查询每条 time series 只返回一个 sample，即最新的那个：

*展示当前 CPU 使用率的 instant vector*

等等，这里少了点东西。结果里没有 `node_cpu_usage{instance="server3"}`。

这是因为如果最近没有足够新的 sample，监控系统并不总是为每条 time series 返回数据。默认情况下，大多数监控工具会往回看 5 分钟以寻找最近的 sample。这个时间窗口叫做 **lookback delta**（也叫 lookbehind window 或 lookback window）。

图中红点代表 `node_cpu_usage{instance="server3"}`，但它最后记录的 sample 距离 00:30 太远，所以没有出现在结果里。但多远算太远？

- 在 Prometheus 中，lookback delta 默认 5 分钟。你可以用 `--query.lookback-delta` 参数修改。
- 在 VictoriaMetrics 中，没有默认的 lookback delta。它会根据 sample 之间的时间间隔（range 查询）或 step 大小（instant 查询）自动决定。你可以用 `-search.maxLookback=5m` 参数覆盖。

提示：调整 lookback delta

VictoriaMetrics 允许你直接在 API 查询里设置 `max_lookback`。你也可以用 `-search.setLookbackToStep` 参数覆盖它。step 的概念会在下一节解释。

如果你不想改任何参数或配置，`last_over_time()` 函数是个好选择：

```
last_over_time(node_cpu_usage[10m])
```

在背后，像 `node_cpu_usage` 这样的 instant 查询在 Prometheus 中会被自动转换成 `last_over_time(node_cpu_usage[5m])`。在 VictoriaMetrics 中，它会变成 `default_rollup(node_cpu_usage[<autogenerated_window>])`，窗口根据你指标的特征自动生成。

下图示意 lookback delta 如何决定哪些 series 出现在结果中：

```
   时间轴 →
                     lookback delta (5m)
                  ┌──────────────────────┐
                  │                      │
   00:10   00:20  │00:25          00:30  │
     ●       ●    │  ●                    │  server1：00:25 有样本，命中 → 返回
                  │                      │
   00:05         │      00:31           │
     ●           │        ●             │  server2：00:31 是未来的点，不采用
                  │                      │
   00:18         │                      │
     ●           │                      │  server3：最近样本 00:18，超出 5m → 丢弃
                  └──────────────────────┘
       求值时刻 T = 00:30，只接受 (T-5m, T] 内的样本
```

### Range Vector

range vector 是一组 time series，其中**每条 time series 在特定时间范围内持有多个 sample**。

它不只是捕获最新值，而是提供了一个观察指标随时间变化的窗口。这让它对依赖历史数据的计算很有用，比如平均值、趋势或速率计算。

下图展示了一个 range vector：

*捕获历史数据点的 range vector*

像 `node_cpu_usage` 这样的 instant vector selector 通常每条 time series 返回一个 sample。然而，当按 range 查询求值时，它会在整个时间范围内的多个 timestamp 上求值。每次求值返回一个 instant vector，也就是说 range vector 基本上是沿时间分布的一组 instant vector：

*在多个 timestamp 上捕获的 instant vector*

```
node_cpu_usage{instance="server1"} 75 @ 00:10
node_cpu_usage{instance="server1"} 74 @ 00:15
node_cpu_usage{instance="server1"} 65 @ 00:20
node_cpu_usage{instance="server1"} 70 @ 00:25
node_cpu_usage{instance="server1"} 58 @ 00:30

node_cpu_usage{instance="server2"} 22 @ 00:10
node_cpu_usage{instance="server2"} 50 @ 00:15
node_cpu_usage{instance="server2"} 46 @ 00:20
node_cpu_usage{instance="server2"} 81 @ 00:25
node_cpu_usage{instance="server2"} 69 @ 00:30
```

监控系统在 00:10、00:15、00:20、00:25 和 00:30 求值这条查询——本质上每 5 分钟拍一张快照。

这个 5 分钟的间隔叫做 **step**，通常在 [vmui](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/app/vmui) 或 Grafana 这样的查询编辑器里可以配置。大多数情况下，step 会根据所选时间范围自动确定。

当你提交 range 查询时，查询编辑器会带上 `step` 参数发送请求：

```
GET | POST /api/v1/query_range?query=...&start=...&end=...&step=...&timeout=...
```

问题！

*「我的指标是在 00:09、00:13 和 00:16 抓取的——那为什么结果在 00:10、00:15 和 00:20 显示了数据？」*

因为 range 查询实际上只是多个 instant 查询的集合，监控系统会对每个 step 应用 lookback delta 去找最近的 sample。

*在 range 查询中应用 lookback delta*

这里发生的事情是：

- **在 00:10**：系统求值表达式，往回看 5 分钟，找到最后记录的 sample 在 00:09。于是它为 00:10 记录那个值。
- **在 00:15**：它再次往回看，找到最后记录的 sample 在 00:13。于是它为 00:15 记录那个值。
- **在 00:20**：该 step 之前最后记录的 sample 是 00:16。那就是 00:20 的值。

#### 与时间有关的因素

我们已经讲了 lookback delta 和 step，但还有一个关键概念需要熟悉——range selector 中的 **window**，也就是 `[window]`。

把 `node_cpu_usage` 当作 instant vector selector 求值，每条 time series 返回 1 个 sample。但加上窗口（例如 `[5m]`）后，它就变成了 **range vector selector**。现在，它不再只返回最新值，而是返回该 5 分钟窗口内记录的所有 sample。

当你要施加 rollup 函数来汇总一段时间的数据时，这特别有用。例如，要找出每 5 分钟（step）里的最后 3 分钟（window）内的最大 CPU 使用率，你会用这条查询：

```
query: max_over_time(node_cpu_usage[3m])
step: 5m
start: 00:00
end: 00:30
```

系统取出最近 3 分钟内的所有数据点，**找出其中的最大值**。

这个过程在整个时间范围内重复，每 5 分钟产出一个新 sample：

*对 range vector 应用 max_over_time*

注意第四个数据点缺失了。这是因为系统从 00:25 往回看 3 分钟，但该窗口内没有记录的 sample，所以它无数据可用。

range selector 也可以直接写成 `[window:step]` 来定义自己的 `step`。不过这在处理子查询时才真正派上用场，所以我们先放一放。

注意：子查询用起来可能很容易出错。

Aliaksandr Valialkin 有一篇很好的文章讲[VictoriaMetrics 中的 Prometheus 子查询](https://valyala.medium.com/prometheus-subqueries-in-victoriametrics-9b1492b720b3)。

### Range Vector Selector

到目前为止，我们还没谈过如果你把 range vector selector（例如 `http_requests_total[5m]`）当作 instant 查询或 range 查询运行会发生什么。我们之前做的是把 range selector 放进函数里，例如 `last_over_time(http_requests_total[5m])`。

我们稍微回顾一下：instant vector selector 求值为 instant vector。但如果包含 range selector `[window]`，那么每次查询运行的结果就是 range vector，也就是每条 time series 多个 sample。

这就在把 range vector selector 当作以下两类查询求值时引出了几个问题：

- **instant 查询**：没有 `step` 参数——表达式只求值一次但返回许多 sample。那么这些 sample 如何分布在整个时间范围上？
- **range 查询**：每次求值返回的是 range vector 而不是单个 sample。这在 time series 图表上如何工作？

#### 作为 instant 查询求值

把 `http_requests_total[5m]` 当作 instant 查询求值，会返回从 T-5m 到 T 的**原始 sample**。如果你在 Grafana 或任何支持 instant 查询的编辑器里运行这条查询，时间范围从 00:00 到 23:00，结果可能看起来有点奇怪——它只会包含 22:55 到 23:00 的 sample：

*instant 查询返回 range selector 的原始 sample*

所谓**原始 sample**，我的意思是 lookback delta 和 step 没有被应用——所以返回的数据点并不是等间隔的。

正常情况下，lookback delta 会在每个 step 间隔填补缺失的 sample。但由于这个表达式只求值一次，没有 step 间隔可用。结果就是，系统直接返回带有**原始抓取（或推送）timestamp** 的数据，完全按存储的样子。

下图对比「有 step」与「无 step」两种情况：

```
   有条目稀疏的原始样本
   raw:  ●        ●   ●              ●
         │        │   │              │
         │        │   │              │
   ──────┴────────┴───┴──────────────┴────▶ 时间

   instant 求值 [5m]：原样返回，间隔不规则
   ┌──────────────────────────────────────────┐
   │ ●        ●   ●              ●            │
   └──────────────────────────────────────────┘

   range 求值（有 step）：按 step 对齐、lookback 补齐
   ┌──────────────────────────────────────────┐
   │ ●   ●    ●   ●    ●   ●    ●             │  等间隔
   └──────────────────────────────────────────┘
```

#### 作为 range 查询求值

在 Prometheus 中，把 `http_requests_total[5m]` 当作 range 查询运行是不行的。这是很多人常犯的错误。你会得到一个错误：

```
query: http_requests_total[5m]

// result:
bad_data: invalid parameter "query": invalid expression type "range vector" 
for range query, must be Scalar or instant Vector
```

Prometheus 期望**每个求值 step 上每条 time series 一个 sample**。

它就是这样为绘图构建连续 time series 的。但这个表达式求值为 range vector，每个 step 返回多个 sample，不符合期望的格式——所以系统拒绝处理它。

另一方面，VictoriaMetrics 能优雅地处理这种情况而不报错。

它假定查询意在从 start 到 end 每 5 分钟取一个 sample。所以，当用在 range 查询中时，`http_requests_total[5m]` 的行为就和 `last_over_time(http_requests_total[5m])` 一样，为每个 step 取最近的值。

那么……恭喜你读到这里。在等待本系列下一篇的同时，你可以多读一些[用 VictoriaMetrics 做监控](https://victoriametrics.com/categories/monitoring/)的内容。

## 保持联系

如果你发现任何过时内容或有疑问，随时联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 或 [VictoriaMetrics 的 Slack](https://slack.victoriametrics.com/) 上私信我。

## 我们是谁

如果你想监控服务、追踪指标、了解一切运行情况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的方式，帮你盯住基础设施。

- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [promql](https://victoriametrics.com/blog/tags/promql/)
- [metricsql](https://victoriametrics.com/blog/tags/metricsql/)
- [time series database](https://victoriametrics.com/blog/tags/time-series-database/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)

---

## 总结

**关键结论**

- 在 Prometheus 中，lookback delta 默认 5 分钟。你可以用 --query.lookback-delta 参数修改
- 在 00:10：系统求值表达式，往回看 5 分钟，找到最后记录的 sample 在 00:09。于是它为 00:10 记录那个值
- 默认情况下，大多数监控工具会往回看 5 分钟以寻找最近的 sample

**行文脉络**

- Vector 与查询
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
