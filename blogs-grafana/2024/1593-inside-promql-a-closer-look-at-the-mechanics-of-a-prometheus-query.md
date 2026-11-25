# 深入 PromQL：细看一条 Prometheus 查询的内部机理

> 原文标题：Inside PromQL: A closer look at the mechanics of a Prometheus query
> 原文链接：https://grafana.com/blog/inside-promql-a-closer-look-at-the-mechanics-of-a-prometheus-query/
> 发布日期：2024-10-09

---


## 核心要点

- 它先取 HTTP 请求的 5 分钟速率，过滤出确实有请求的那些，然后按 status 求和
- 时间戳按照 step 参数处于整齐、均匀的间隔上；在这个例子里 Grafana 选了 1 分钟
- PromQL 定义了约 75 个函数，可按其工作方式分组
- 下图展示 Prometheus 在 30 秒内执行一批混合查询的情况，所以它无法直接映射到单条查询，但你仍能看出调用是如何分解的
- 虽然我希望这篇博客和我的演讲是有用的资源——完整幻灯片在[这里（3.4MB）]——但我清楚你还可以往这个主题里钻得深得多

## 导读

虽然我是 Prometheus 的 maintainer，工作就在 Prometheus 代码里面，但我发现 PromQL（Prometheus 查询语言）的许多细节依然晦涩。很多时候我会去查、或者深挖代码搞清它究竟做了什么，结果下个月又忘掉了。（全文分 9 个小节展开。）

---

于是，为了不辜负我在 Grafana Labs 的 Distinguished Engineer 头衔，我决心写出一份权威指南：当我执行一条 PromQL 查询时，究竟发生了什么？

在上个月举行的 PromCon 2024 上，我在一场题为[「Inside a PromQL Query: Understanding the Mechanics」](https://www.youtube.com/watch?v=t53-7vUhbqY)的分享中，向更广大的 Prometheus 社区介绍了我的发现。

本文回顾并扩展了那次演讲中涉及的若干要点。我希望这能让你瞥见 Prometheus 的内部，更好地理解数据如何从其源头一路流到 API 这个最终目的地。继续读下去了解更多，并探索可以用来进一步深入这个（庞大）话题的其他资源。

*说明：以下描述反映的是 Prometheus 2.54 版本与 3.0 beta 版本中 PromQL 的实现。细节可能随时间变化。*

## PromQL 概览

在深入一条 PromQL 查询的机理之前，有必要重申几个基础概念。

一条 PromQL 查询的目的，是表达你想使用哪些指标、想对这些指标做哪些运算，从而计算出一个结果。

通常这些查询用来填充仪表盘，主要有一两种查询类型：

1. *instant query*（即时查询），看单个时间点：

1. *range query*（区间查询），看一段时间范围内的变化：

PromQL 在[官方文档](https://prometheus.io/docs/prometheus/latest/querying/basics/)中有极为详细的定义，这里我们不做太深的展开，只简要说明一条查询由以下部分构成：

- Selector（选择器），带指标名与 label matcher。例如 `http_requests_total{status="200"}`。
- 函数，例如取绝对值的 `abs`、计算每秒增长率的 `rate`。
- 聚合，例如 `sum` 与 `max`，可带可选维度，例如 `sum by (status)`。
- 运算符，例如 `>` 与 `+`。

一条示例查询是 `sum by (status) (rate(http_requests_total[5m]) > 0)`。

它先取 HTTP 请求的 5 分钟速率，过滤出确实有请求的那些，然后按 status 求和。

在 Prometheus 内部，承担大部分工作的模块叫「engine」（引擎）。PromQL 由 parser 解析，生成一棵 [抽象语法树（AST）](https://en.wikipedia.org/wiki/Abstract_syntax_tree)，engine 执行这棵树、从存储中拉取数据，最后输出结果。（下面我们会进一步讲 AST。）

### 解析（Parsing）

parser 把 PromQL 的文本形式转换成用于驱动 PromQL engine 的数据结构。举例来说，取这样一条查询：

```
rate(http_requests_total[5m]) > 0
```

parser 会把它转成下面这棵树：

如上所述，它的技术名称叫抽象语法树。简单说，它是一种数据结构，节点代表 selector、operator、function 等等。它有一个根（在图的顶部——计算机里的树是向下生长的），你可以沿着链接「走」下去，找到原查询中的所有内容。

下图把从文本到结果的整条链路画出来：

```
   查询文本
   "sum by (status)(rate(http_requests_total[5m]) > 0)"
        │
        ▼
   ┌─────────┐     ┌───────────────────────────┐
   │ parser  │────▶│ AST                       │
   └─────────┘     │  AggregateExpr (sum by)   │
                   │    └─ BinaryExpr ( > )    │
                   │         ├─ Call (rate)    │
                   │         │    └─ Selector  │
                   │         └─ NumberLiteral │
                   └────────────┬──────────────┘
                                │ engine 遍历执行
                                ▼
                   ┌───────────────────────────┐
                   │ Select() ─▶ postings 求交  │
                   │   ─▶ iterator 逐点取值     │
                   └────────────┬──────────────┘
                                ▼
                   ┌───────────────────────────┐
                   │ web/api 包 ─▶ JSON 输出    │
                   └───────────────────────────┘
```

## PromQL 的执行

PromQL engine 做的第一件事，是遍历 AST，为每个 selector 节点调用 `Select()`。`Select()` 是一个接口，由 Prometheus 的内置存储、以及 Prometheus 配置连接的任何远程存储实现。我们这里聚焦内置存储的工作方式。

### selector 如何在索引中被查找

为说明序列是如何被查找的，我们使用一些样本数据。我们在统计发往某 HTTP 服务器的请求，按 HTTP method 与响应 status 拆分。除这些 label 之外，每条序列还有一个 ID，就是一个任意数字。

ID

序列

13

http\_requests\_total{method=“GET”,status=“200”}

42

http\_requests\_total{method=“GET”,status=“404”}

23

http\_requests\_total{method=“PUT”,status=“200”}

21

http\_requests\_total{method=“PUT”,status=“404”}

73

http\_requests\_total{method=“PUT”,status=“500”}

PromQL 中的 selector 看起来像一条序列，但不必指定所有 label。例如 `http_requests_total{status="200"}` 应该取回具有该 status 的两条序列。

索引从 label 名开始。每个名字之下是该 label 的所有取值，每个取值对应一个序列 ID 列表。传统上在数据库中，这些列表有一个不太常见的名字：「postings」。

指标名本身只是另一个 label，名字特殊一点，叫 `__name__`。

所以像 `http_requests_total{status="200"}` 这样的 selector 等价于 `{__name__="http_requests_total",status="200"}`。

要查询索引，我们取出匹配 selector 各部分的 postings 列表并求交集，得到同时匹配 selector 所有部分的全部序列。

selector 可以使用不等号，此时我们把匹配的序列排除掉。做法是先评估所有「加入结果」的 selector，再移除相应部分。

selector 也可以用正则匹配，例如 `status=~".00"`。正则会对每个可能的取值进行匹配，从而确定要包含哪些序列。

Prometheus 对 `status=~"200|404"` 这类只能匹配固定字符串集合的正则做了特殊处理。此时直接在索引中查找这些字符串取值，避免对所有可能取值做扫描。

关于 postings 索引在磁盘上如何存储的更多底层细节，见 Ganesh Vernekar 的博客文章 [TSDB: Persistent Block and its Index](https://ganeshvernekar.com/blog/prometheus-tsdb-persistent-block-and-its-index/)。

本节描述了 PromQL engine 调用 `Select()` 获取序列时发生了什么。接下来我们看单个数据点（即 sample）是如何从序列中取出的。

### sample 的时间戳

为说明序列与 sample 的概念，我们看一条简单查询，图中展示在 Grafana 里：

该查询返回了 14 条时序，每条对应对一个不同的数据源。每个 sample 有一个值（画在纵轴上）和一个时间戳（Grafana 沿横轴铺开）。每条序列用不同颜色绘制。时间戳按照 **step** 参数处于整齐、均匀的间隔上；在这个例子里 Grafana 选了 1 分钟。当你打算比较数值、或对它们做算术时，把所有点对齐正是你想要的。

然而真实世界的数据通常没这么整齐。在 Grafana 中，如果你把 **Type** 选为 **Instant**，但把整个仪表盘时间范围作为范围向量选择器 `[$__range]` 放进去，你就能看到底层的数据点。这个小技巧在使用 PromQL 时极其有用，能让你理解计算到底吃进了什么。

在我们的例子里，每个数据源提供数据的时间偏移都不同，所以整体看上去点散落在整个面板上。

当 PromQL 在同一个时间戳上各取每条时序的一个 sample，这称为 **instant vector**（瞬时向量）。另一方面，**range vector**（区间向量）是一组时序，每条序列包含一段时间范围内的多个数据点。在 PromQL 中，range vector 用方括号中的时长来指定，例如表示五分钟的 `[5m]`。

注意「range vector」与「range query」不同。range vector 出现在一条 PromQL 表达式内部，而 range query 是从起始时间到结束时间、按固定间隔反复执行整条 PromQL 表达式。

### 从序列展开到 sample

深入到 PromQL engine 的代码层面，对 `Select()` 的调用给我们一个「iterator」（迭代器）抽象；每访问一个 selector 节点，这些节点就会被转换成一组 `Series` 对象。每次我们需要一个数据点时，就 `seek` 到所请求时间减去 lookback 时间的位置，然后一个 sample 一个 sample 地向前步进，直到抵达所请求的时间。

「sample」可以是一个浮点数，也可以是（若当前仍属实验性的 [native histogram 特性](https://prometheus.io/docs/concepts/metric_types/#histogram)已启用）一个完整的 histogram。

## PromQL 函数

PromQL 定义了约 75 个[函数](https://prometheus.io/docs/prometheus/latest/querying/functions/)，可按其工作方式分组：

- 简单的函数，吃一个数据点、吐一个结果。例如 `abs` 与 `sqrt`。给定一个 instant vector，它们遍历所有序列、算出结果，输出一个 instant vector。
- 少数很相似、但接受额外参数的函数，例如 `clamp`。
- 一组日期/时间函数，例如 `month`、`year`、`timestamp`，它们要么与上面类似地工作，要么在不给参数时对 PromQL 当前所看的时间进行操作。
- 只对 native histogram sample 生效的 histogram 函数。
- 对 range vector 操作的函数，例如 `rate`、`max_over_time`、`resets`。它们对每条序列在时间窗口内的全部点计算出一个结果。
- `label_join` 与 `label_replace`，作用于序列而非 sample，有特殊处理。
- 排序函数，接受一个 instant vector，按值或按 label 排序。

对大多数函数来说，输出的序列集合与输入的序列集合一一对应，不过序列名（即 `__name__` label）会被去掉，理由是 `f(foo)` 不等于 `foo`。唯一例外是 `last_over_time`，因为它的值确实与原序列的值完全一致，只是在时间上发生了位移。

## PromQL 聚合

聚合看起来像函数，但工作方式完全不同。例如这个聚合会先评估 rate 部分，然后按 status 求和：

```
sum by (status) (rate(http_requests_total[5m]))
```

聚合有三种风格：

- `sum`、`avg`、`count`、`stdvar`、`stddev` 或 `quantile`：为表达式中指定的每个分组产出一条输出序列，只带 `by(...)` 里的 label。
- `topk`、`bottomk`、`limitk` 或 `limit_ratio`：输出与输入 label 相同，但每组只保留 k 条（k 是一个数字，作为聚合的第一个参数）。
- `count_values`：输出带 `by(...)` 的 label，外加一个额外的 label，也就是被计数的那个值。

每种情况下，我们为每条输出序列构造一个对象，然后遍历输入累加出所需结果。

## PromQL 运算符

正如你对一门丰富的语言所期待的那样，PromQL 有许多运算符：

- 算术二元运算符 `+`、`-`、`*`、`/`、`%`、`^`
- 比较二元运算符 `==`、`!=`、`>`、`&lt;`、`>=`、`&lt;=`
- 逻辑/集合二元运算符 `and`、`or`、`unless`

当二元运算符用在两个 instant vector 之间时，PromQL 会经历一个 label 匹配过程。这里有个基础例子，PromQL 会把两侧的 label 一一对应地匹配：

```
mem_total_mb - mem_free_mb
```

与函数一样，输出上没有 `__name__` label。

在 PromQL 中使用运算符的一个常见模式，是把一条带数值的序列与一条「info」序列「join」起来，后者包含更多 label，且每个值都是 1。举例说明：

```
disk_mb * on (host) group_left(team) host_info
```

在这个表达式里，`on` 给出用于匹配的 label 列表，`group_left` 表示左侧可以有多个匹配。括号里的额外字段会从另一侧加进来。

PromQL engine 先为每条序列提取仅含 `on` label 的「签名」（signature），然后在「一」侧构造一个签名映射（哈希表），再遍历「多」侧找出匹配。

最后组装出结果序列：从「多」侧取所有 label（除 `__name__` 外），从「一」侧取 `group_left` 后列出的额外 label。

二元运算符可能是 PromQL 中计算开销最大的部分之一，因为构造哈希表并查找匹配的过程在每个时间步都要重复一遍——毕竟序列可能在上一步之后启动或停止了。

下图概括这套多对一匹配的过程：

```
   左侧「多」侧                  右侧「一」侧
   disk_mb{host=a,disk=sda}      host_info{host=a,team=db}
   disk_mb{host=a,disk=sdb}      host_info{host=b,team=web}
   disk_mb{host=b,disk=sda}

        │                             │
        ▼ 提取 on(host) 签名           ▼ 提取 on(host) 签名
   a → [sda, sdb]                  a → team=db
   b → [sda]                       b → team=web

        └──────────┬──────────────────┘
                   ▼  按签名查哈希表
   disk_mb{host=a,disk=sda,team=db}
   disk_mb{host=a,disk=sdb,team=db}
   disk_mb{host=b,disk=sda,team=web}
```

## 排序

instant query 返回的数据顺序是任意的，除非你加上 `sort` 或 `sort_by_labels` 之类的函数来请求特定顺序。相反，range query 在所有查询处理之后总是按 label 字母序排序，所以在 range query 的 PromQL 里加排序函数只是在浪费时间。

## 输出

PromQL 查询最常见的方式是经 Prometheus 的 [HTTP API](https://prometheus.io/docs/prometheus/latest/querying/api/) 发送，结果以 JSON 返回。转换为 JSON 的工作由 Prometheus 的 `web/api` 包完成，位于 PromQL engine 之外。

如果执行查询时发生错误，你不会收到任何数据，而是收到一个 `error` 字符串，外加一个把错误归入某类的 `errorType`，例如 `bad_data` 或 `timeout`。在 PromQL engine 内部，错误通过 Go 的 `panic` 调用上报，用法类似 Java 或 C++ 中的异常。这避免了代码在每一步都要检查错误。

如果查询确实成功完成，那么除了你请求的数据之外，你还可能收到一组 `"infos"` 和/或 `"warnings"`。info 更温和——比如计数器名字不以 `_total` 结尾；而 warning 更严重，很可能表明你的查询有问题。warning 的一个例子是 quantile 参数超出 0…1 的范围。

你还可以在查询 URL 后加 `&stats=1` 来请求查询执行统计。这样会在 JSON 末尾多出一段计时与数据量详情，例如 `queryPreparationTime` 与 `execTotalTime`。这些测量值也会被汇总进 `prometheus_engine_query_duration_seconds` 这个 summary 指标。

## 怎样才能看到内部？

如果想比指标或查询执行统计看到更多细节，你可以用 tracing 与 profiling 来获得查询内部的可视性。

### Tracing

Prometheus 已用 OpenTelemetry tracing 埋点，所以如果你有 [Jaeger](https://www.jaegertracing.io/) 或 [Grafana Tempo](https://go2.grafana.com/tempo-on-grafana-cloud.html?pg=inside-promql-a-closer-look-at-the-mechanics-of-a-prometheus-query&plcmt=in-text) 这样的分布式追踪系统，就可以用它查看单条查询、看它是如何执行的。

这个例子是查询 `sum by(job, mode) (rate(node_cpu_seconds_total[1m])) \ / on(job) group_left sum by(job)(rate(node_cpu_seconds_total[1m]))`。

trace 由 *span* 构成，每个 span 有开始与结束时间。在查看器中，时间从左到右，流程从上到下。trace span 的缩进展示了 PromQL engine 如何执行 AST 中的每个节点。在这个例子里，一个 BinaryExpr 节点调用两个 AggregateExpr 节点，每个又调用一个代表 `rate()` 函数的 Call 节点。range vector selector 的数据拉取会出现在各 Call span 之内。

### Profiling

得益于 Go 语言运行时，Prometheus 也做了 CPU 与内存 profiling 的埋点，因此我们可以看看 CPU 使用情况。下图展示 Prometheus 在 30 秒内执行一批混合查询的情况，所以它无法直接映射到单条查询，但你仍能看出调用是如何分解的。这是一张[火焰图视图](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/flame-graph/?pg=inside-promql-a-closer-look-at-the-mechanics-of-a-prometheus-query&plcmt=in-text)，其中一个函数调用另一个函数的方向是从上到下，每根横条的宽度表示该函数占用了多少 profile 时间。

> 💡 **译注**：这里两个技巧的组合非常实用：先用 `?stats=1` 看整体耗时与数据量，如果 `execTotalTime` 高得可疑，再开 tracing 看是哪个 AST 节点在拖后腿，最后用 flame graph 定位到具体函数。注意 `prometheus_engine_query_duration_seconds` 是 summary 类型，它同时给出分位数与总和，很适合直接算「慢查询占比」。

## 如何进一步学习

正如我在 PromCon 2024 演讲中提到的，围绕 PromQL 查询执行、以及如何让自己的查询更高效，内容*非常多*。虽然我希望这篇博客和我的演讲是有用的资源——完整幻灯片在[这里（3.4MB）]——但我清楚你还可以往这个主题里钻得深得多。

如果你正在学 PromQL，Grafana 的 Prometheus 查询编辑器[builder mode](https://grafana.com/docs/grafana/latest/datasources/prometheus/query-editor/?pg=inside-promql-a-closer-look-at-the-mechanics-of-a-prometheus-query&plcmt=in-text#builder-mode) 对于看清表达式如何一步步搭起来非常有用，也能轻松看到有哪些可用操作。[PromLens](https://promlens.com/) 是一个独立工具，也是另一个 PromQL 查询构建器，它更进一步，帮你构建、理解并优化查询。[Prometheus 文档](https://prometheus.io/docs/prometheus/latest/querying/basics/)是终极参考，而这份有用的 [PromQL 速查表](https://promlabs.com/promql-cheat-sheet/)可能更容易消化。

最后，这里有一个规模很大的 [Grafana Community Slack](https://grafana.slack.com/archives/C02GM2KE6QJ) 以及若干 [Prometheus 社区渠道](https://prometheus.io/community/)，你可以用来寻求建议或交流技巧。期待在那里见到你。

---

## 总结

**关键结论**

- 它先取 HTTP 请求的 5 分钟速率，过滤出确实有请求的那些，然后按 status 求和
- 时间戳按照 step 参数处于整齐、均匀的间隔上；在这个例子里 Grafana 选了 1 分钟
- PromQL 定义了约 75 个函数，可按其工作方式分组

**行文脉络**

- PromQL 概览
- PromQL 的执行
- PromQL 函数
- PromQL 聚合
- PromQL 运算符
- 排序
- 输出
- 怎样才能看到内部？

*（本段由正文结构与核心要点自动整理。）*
