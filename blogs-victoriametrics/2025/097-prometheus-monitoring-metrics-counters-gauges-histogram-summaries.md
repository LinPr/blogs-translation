# Prometheus 指标详解：Counter、Gauge、Histogram 与 Summary

> 原文标题：Prometheus Metrics Explained: Counters, Gauges, Histograms & Summaries
> 原文链接：https://victoriametrics.com/blog/prometheus-monitoring-metrics-counters-gauges-histogram-summaries/
> 发布日期：2025-02-21

---


## 核心要点

- 应用指标衡量软件如何运行，包括请求速率、响应时间（例如 95% 的请求需要多长时间）和错误率
- 0.005s bucket：27 个请求耗时 ≤ 0.005 秒
- 0.01s bucket：33 个请求耗时大于 0.005 秒但 ≤ 0.01 秒
- 0.025s bucket：22 个请求耗时大于 0.01 秒但 ≤ 0.025 秒
- 0.05s bucket：8 个请求耗时大于 0.025 秒但 ≤ 0.05 秒

## 导读

应用指标衡量软件如何运行，包括请求速率、响应时间（例如 95% 的请求需要多长时间）和错误率；0.005s bucket：27 个请求耗时 ≤ 0.005 秒；0.01s bucket：33 个请求耗时大于 0.005 秒但 ≤ 0.01 秒。全文分 6 个小节展开。

---

本文是基础监控系列的一部分，旨在为初学者和有经验的用户澄清监控概念：

1. Counter、Gauge、Histogram 与 Summary（就是本篇）
2. [instant 查询与 range 查询详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)
3. [函数、子查询、操作符与修饰符](https://victoriametrics.com/blog/prometheus-monitoring-function-operator-modifier/)
4. [告警规则、记录规则与 Alertmanager](https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/)

## 指标

指标（metric）是在特定时刻对某个测量或计数的快照，例如：

- **资源使用指标**追踪系统性能，例如 CPU 利用率、内存使用量或磁盘 I/O 速率。
- **应用指标**衡量软件如何运行，包括请求速率、响应时间（例如 95% 的请求需要多长时间）和错误率。
- **业务指标**关注结果，例如活跃用户数、某个功能产生的收入或客户留存率。

监控系统存储指标、分析它们、发送告警（到 Slack、Telegram 等），并通过仪表盘可视化趋势。这些工具提供洞察，帮助做出有依据的决策。

采集所有这些指标固然好，但没有明确目标，很容易迷失在噪声中。有几种结构化的方式来思考哪些指标真正重要：

- [USE（Utilization, Saturation, Errors）](https://www.brendangregg.com/usemethod.html) 方法：关注系统健康——某个资源用了多少（utilization）、距离极限多近（saturation）、出现了多少问题（errors）。
- [RED（Rate, Errors, Duration）](https://grafana.com/files/grafanacon_eu_2018/Tom_Wilkie_GrafanaCon_EU_2018.pdf) 方法：完全围绕性能与可靠性。例如它关注请求打到服务的频率（rate）、其中多少失败（errors）、处理需要多久（duration，即延迟）。
- [Four Golden Signals（Latency, Traffic, Errors, Saturation）](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden-signals) 四大黄金信号：如果你只能追踪少量东西，这四个能给你系统健康的整体图景——请求处理多快（latency）、需求有多大（traffic）、发生多少失败（errors）、系统承压多大（saturation）。

## 指标如何表示

time series 是一串按 timestamp 索引的数据点，每个数据点代表在特定时刻测得的一个值。每条 time series 由 metric 名称和一组 label（键值对）标识，用来把它与其他 time series 区分开。

一个 metric 由名称、label、值和 timestamp 组成。

也就是说，一个 metric 包含四个要素：**名称**（字符串）、**label**（键值对）、**值**（浮点数）和 **timestamp**（Unix 时间）。

### Metric 名称与 Label

指标可以用 label 携带额外细节，label 就是为数据添加上下文的键值对。它们帮助以更有意义的方式拆解数据。例如：

- `http_requests_total{path="/", code="200"}` 表示在根路径 `/` 上以 `200` 状态码返回的请求总数。
- `http_requests_total{path="/admin", code="403"}` 追踪发往 `/admin` 并返回 `403`（禁止访问）的请求。

label 并不总是必需的。查看 `/metrics`——监控工具拉取数据的常见端点——时，你可能会遇到没有任何 label 的指标：

```
go_memstats_heap_alloc_bytes 1.37669232e+08
go_memstats_heap_idle_bytes 2.73235968e+08
process_open_fds 59
```

即便 label 没有显式显示，监控工具或 agent 常常会在后台附加预定义的 label。

有意思的是，metric 名称本身（例如 `http_requests_total`）被当作一个拥有特殊键 `__name__` 的 label。所以 `http_requests_total{path="/", code="200"}` 实际上等同于 `{__name__="http_requests_total", path="/", code="200"}`。

metric 名称与其 label 的唯一组合构成了所谓的 timeseries id。例如 `requests_total{path="/login", code="200"}` 和 `requests_total{path="/", code="200"}` 是两条独立的 time series，尽管它们共享同一个 metric 名称，因为 `path` label 的值不同。

> 💡 **译注**：这里埋着一个非常关键的心智模型：**label 的每一种唯一取值组合，都是一条全新的 time series**。这意味着给 metric 加一个 `user_id` label，不是「多一个字段」，而是「按用户数乘以 series 总量」。这就是 cardinality（基数）问题的根源——它直接决定索引大小、内存占用和查询速度。下文「限制你的 label」提示与整篇命名约定，本质上都在为控制 cardinality 服务。

下图示意 label 组合如何爆炸成 series：

```
   http_requests_total
        │
        ├── path="/"      code="200"   → series 1
        ├── path="/"      code="500"   → series 2
        ├── path="/login" code="200"   → series 3
        ├── path="/login" code="500"   → series 4
        │
        └── 若再加 user_id（1 万个用户）：
             路径数 × 状态码数 × 1 万 = 爆炸

   结论：label 是「维度」，维度组合数 = 基数
```

提示：限制你的 label

每一个唯一的 label 值都会创建一条新的 time series。高基数 label——例如 `IP`、`userID` 或 `phoneNumber`——会很快生成数量惊人的 time series，拖慢监控系统。

### Sample

time series 的每个 sample 基本上就是该 time series 在某一时刻的快照：

- **值**是一个浮点数，代表实际测量结果——多少请求、多少 CPU，等等。
- **timestamp** 是记录该值的时间。如果没有提供，监控工具会直接使用存储 sample 时的当前时间。

监控工具按固定间隔从目标服务器采集这些 sample，并把它们存入 time series 数据库。有些系统也允许应用主动推送指标，而不是等工具来抓取。

## 指标类型

监控系统通常并不把指标分类——一切都只是测量值。话虽如此，指标类型这个概念仍有助于理解我们在追踪什么。

### Counter

counter 做的事情正如你所料——它计数。它只增不减（或重置为零），从不会下降。

这让 counter 非常适合追踪持续增长的东西，比如打到服务器的请求数、记录的错误数或处理的总交易数。

counter 只增不减（或重置为零），从不会下降。

现在有一种常见情况会让 counter 突然掉到零——服务重启或崩溃时。

幸运的是，`increase()`（一段时间内的总增量）和 `rate()`（平均每秒增量）这类速率计算会检测 counter 意外下降（例如从 200 掉到 0）来处理这种情况。当这种情况发生时，它们假定发生了重置，并自动把最后记录的值（此例中是 200）加到后续计数中。

因此，即使你的服务器崩溃多次，数据依然平滑。你甚至不会在图上注意到这些重置。

问题！

*「系统怎么知道你的指标是 counter？你刚不是说 VictoriaMetrics 不把指标分类吗？」*

类 counter 的行为并不内建于指标本身——它取决于你如何查询数据。特定函数会告诉 VictoriaMetrics 把数据当作 counter 来处理：

- `increase`
- `irate`
- `rate`

所以，如果你只查询 `my_metric`，你拿到的是原始数据——没有 counter 重置处理，没有任何花招。但如果你查询 `rate(my_metric[5m])`，VictoriaMetrics 会应用 counter 重置检测与修正，因为 `rate` 正是那些期望 counter 行为的函数之一。

下图示意 counter 重置如何被自动修正：

```
   原始 counter 值
   240 ┤                        ●
   200 ┤        ●               │
   160 ┤    ●   │               │  ← 服务重启，counter 归零
    80 ┤  ● │   │           ●   │
     0 ┤ ●  │   │  ●    ●  │   │
       └─┴──┴───┴──┴────┴──┴───┴──▶ 时间
             ▲        ▲
             │        └── 检测到下降 → 补偿 +200
             └── 正常增长

   increase() / rate() 看到的「等价连续」曲线：
   440 ┤                        ●
   400 ┤        ●───────────────┘
   360 ┤    ●───┘
   320 ┤  ●─┘
       └──────────────────────────▶ 时间
         单调递增，重置被抹平
```

### Gauge

与只会单向移动的 counter 不同，gauge 可以增加也可以减少，反映实时变化。这让它适合追踪会上下波动的值。

*gauge 追踪实时数据波动*

如果你想看此刻有多少可用内存、或者 CPU 有多忙，gauge 给你那个快照。它不关心累计计数——它关心此刻正在发生什么。

### Histogram

histogram 衡量值如何分布在一个范围上。简单说，它展示不同值在一定区间（bucket）内出现的频率。

要感受这一点，看看这份 HTTP 请求耗时的拆解：

*可视化 HTTP 请求耗时分布*

它代表不同的响应时间区间以及各区间内有多少请求：

- **0.005s bucket**：27 个请求耗时 ≤ 0.005 秒。
- **0.01s bucket**：33 个请求耗时大于 0.005 秒但 ≤ 0.01 秒。
- **0.025s bucket**：22 个请求耗时大于 0.01 秒但 ≤ 0.025 秒。
- **0.05s bucket**：8 个请求耗时大于 0.025 秒但 ≤ 0.05 秒。
- **10s bucket**：1 个请求耗时大于 0.05 秒但 ≤ 10 秒。
- **+Inf bucket**：1 个请求耗时超过 10 秒。

在监控中，这些 bucket 通常用 `le`（less-or-equal，小于等于）label 定义。不过 bucket 的值是累计的。这意味着每个 bucket 包含之前所有 bucket 的计数。上图没有直接反映这一点，但典型的 histogram 更像这样：

*展示累计请求计数的 histogram*

例如，`http_requests_total{method="GET", le="200"}` 表示响应时间在 200 毫秒及以内的 GET 请求总数——它同时也包含之前所有 bucket（如 100ms 及以下）的内容。

在文本格式中，histogram 通常包含三种不同的 metric 后缀：

- `_bucket`：统计有多少次观测落在每个区间内。
- `_sum`：追踪所有记录值的总和。
- `_count`：统计记录的总观测次数。

```
http_request_duration_seconds_bucket{url="/",le="0.005"} 27
http_request_duration_seconds_bucket{url="/",le="0.01"} 60
http_request_duration_seconds_bucket{url="/",le="0.025"} 82
http_request_duration_seconds_bucket{url="/",le="0.05"} 90
http_request_duration_seconds_bucket{url="/",le="10"} 91
http_request_duration_seconds_bucket{url="/",le="+Inf"} 92
http_request_duration_seconds_sum{url="/"} 16.025
http_request_duration_seconds_count{url="/"} 92
```

histogram 基本上就是一组 counter。看 `_count` 可知总共记录了 92 个请求。`_sum` 告诉我们它们合计的响应时间是 16.025 秒。大多数请求在 0.05 秒内完成。

histogram 最大的优势之一是它能估算百分位。如果你想知道最近 5 分钟内服务 95% 的请求用了多久，可以用这条查询：

```
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{url="/"}[5m])) by (le))
```

它会告诉你一个响应时间，95% 的请求在该时间以内完成。这是理解性能的有用方式，尤其是当你想确保**大多数用户都能得到快速响应**时。

这条查询的工作方式，一步步来看：

- `rate(http_request_duration_seconds_bucket{url="/"}[5m])`：计算最近 5 分钟内每个 bucket 的请求平均每秒速率。
- `sum(...) by (le)`：把 `le` 值相同的所有 bucket 分组（忽略 `status`、`method` 等其他 label）并对速率求和。
- `histogram_quantile(0.95, ...)`：从 histogram 数据估算第 95 百分位。

如果你是新手，别担心。我们会在本系列后面更深入地讲函数。

经典 histogram 有几个局限。

在实践中，经典 histogram 有一些挑战：

- 你必须提前定义 bucket 区间，但预测准确区间很困难，而且可能随时间变得不再准确。
- bucket 越多，需要越多内存与磁盘空间，查询也越慢；bucket 越少，则会丢失重要细节。
- 两条具有不同 bucket 区间的 time series 不可比较，也无法聚合在一起。

为了解决这些问题，VictoriaMetrics 引入了一种新的 histogram 格式：[提升 Prometheus 与 Grafana 的 histogram 可用性 - Aliaksandr Valialkin](https://valyala.medium.com/improving-histogram-usability-for-prometheus-and-grafana-bc7e5df0e350)。此外，Prometheus 在 v2.40.0 版本中引入了[原生 histogram](https://prometheus.io/docs/specs/native_histograms/)。

下图对比经典 histogram 与原生/指数 histogram 的 bucket 布局：

```
   经典 histogram（固定边界，预先声明）
   ┌──────┬──────┬──────┬──────┬──────┬──────┐
   │ ≤5ms │ ≤10ms│ ≤25ms│ ≤50ms│ ≤10s │ +Inf │  边界写死
   └──────┴──────┴──────┴──────┴──────┴──────┘
        ▲ 精度依赖边界选得好不好；
        ▲ 不同边界的 series 无法聚合

   原生 / 指数 histogram（边界按指数增长，随数据自适应）
   ┌────┬────┬────┬────┬────┬────┬────┬────┬────┐
   │2^-9│2^-8│2^-7│2^-6│2^-5│2^-4│2^-3│2^-2│ … │  边界由公式生成
   └────┴────┴────┴────┴────┴────┴────┴────┴────┘
        ▲ 精度可调，series 可跨实例聚合
```

### Summary

summary 的工作方式与 histogram 类似，但关键区别在于**分位数在哪里估算**。

用 histogram 时，数据点被分到预定义的 bucket 中，以累计计数存储，分位数之后再通过 `histogram_quantile` 估算。而 summary 在导出数据之前就计算好了分位数——就在客户端侧：

```
go_gc_duration_seconds{quantile="0"} 0.000189744
go_gc_duration_seconds{quantile="0.25"} 0.000242796
go_gc_duration_seconds{quantile="0.5"} 0.000271349
go_gc_duration_seconds{quantile="0.75"} 0.000313472
go_gc_duration_seconds{quantile="1"} 0.0021355
go_gc_duration_seconds_sum 1.519748632
go_gc_duration_seconds_count 4695
```

这个指标追踪 Go 垃圾回收（GC）周期的耗时（秒）：

- `quantile="0"`：观测到的最短 GC 耗时：0.000189744 秒（189.7µs）。
- `quantile="0.25"`：25% 的 GC 周期耗时 ≤ 0.000242796 秒（242.8µs）。
- `quantile="0.5"`：50% 的 GC 周期耗时 ≤ 0.000271349 秒（271.3µs）。
- `quantile="0.75"`：75% 的 GC 周期耗时 ≤ 0.000313472 秒（313.5µs）。
- `quantile="1"`：记录到的最长 GC 耗时：0.0021355 秒（2.14ms）。

所以，大多数 GC 周期都非常短——只是毫秒的一小部分。

由于 summary 本身就带有分位数 label，不需要定义 bucket。当值的范围不可预测时，这让它很有用。

不过你也失去了灵活性。与 histogram 不同，summary 不允许事后计算百分位。如果你之后需要算第 95 百分位，你做不到——因为它没被预先算出来。summary 也无法跨 label 聚合，这意味着如果你有应用的多个实例，就无法合并它们的 summary 数据来获得整体视图。

下图对比两者计算分位数的时机：

```
   Histogram：客户端只记 bucket，服务端再算
   ┌──────────┐              ┌──────────────┐
   │ 客户端    │  累计 bucket  │ 服务端        │
   │ 记录观测  │─────────────▶│ histogram_    │
   │          │              │ quantile()    │
   └──────────┘              └──────────────┘
      ▲ 好处：任何分位数都能事后算；可跨实例聚合
      ▲ 代价：bucket 边界要预先猜

   Summary：客户端直接算好分位数
   ┌──────────────────────┐              ┌──────────────┐
   │ 客户端                │  quantile=…  │ 服务端        │
   │ 流式估算分位数        │─────────────▶│ 直接读，不能重算│
   └──────────────────────┘              └──────────────┘
      ▲ 好处：不需要 bucket，适合范围不可知的数据
      ▲ 代价：分位数写死，不可聚合、不可重算
```

洞见：summary 如何估算分位数

- 你可以选择 summary 要追踪哪些分位数——不必只有 0、0.25、0.5、0.75 和 1。每个分位数还带有一个关联的**误差容忍度**。
- 例如，如果你配置 summary 以 0.01 的误差幅度估算第 95 百分位（0.95 分位数），它保证报告的值在实际第 95 百分位的 ±1% 以内。
- 之所以存在这个误差幅度，是因为存储每一次观测以计算精确分位数太耗资源。summary 改用能在允许误差范围内近似分位数的算法。一个以 1% 误差估算第 95 百分位的 summary，会比允许 5% 误差的 summary 需要**更多资源**。

## 命名约定

命名指标最重要的规则是保持**可读**、**有描述性**、**清晰**。当你有数百甚至数千个指标时，你希望明智地挑选它们——而不是把时间浪费在琢磨每个指标到底代表什么上。

话虽如此，命名指标和 label 有一些约定。它们不是严格规则，但遵循它们能保持一致性：

- **使用 `snake_case`**：metric 与 label 名称应使用 `snake_case`，不含特殊字符。
- **label 值**：这里没有严格限制，但最好避免空格；优先用连字符（`-`）。例如 `env="prod-us-west"` 比 `env="prod us west"` 更好。
- **metric 名称前缀**：前缀通常描述组件或服务。常见的有 `http_`、`go_`、`node_`、`mysql_`、`redis_` 等。
- **metric 名称后缀**：后缀通常表示**指标类型**或测量的**基本单位**（通常用复数形式）。
  - **指标类型**常体现在后缀中，例如 counter 的 `_total` 和 `_count`。它可以与基本单位组合，例如 `_bytes_total`、`_seconds_total`。
  - **基本单位**常用于 gauge，例如 `_bytes`、`_errors` 和 `_seconds`。最好坚持用基本单位——优先 `seconds` 而非 `milliseconds`。
- **不要冗余的 label 名**：如果 metric 名称已经提供了上下文，就不需要在 label 里重复。不要写 `http_requests_total{http_status="200"}`，直接用 `status="200"`。
- **命名一致**：如果一个指标用 `service="auth"`，另一个就别用 `app="auth-service"`。坚持同样的结构。

更多细节请查看 Prometheus 的[指标与 label 命名](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)。

下一篇：[instant 查询与 range 查询详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)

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

- 应用指标衡量软件如何运行，包括请求速率、响应时间（例如 95% 的请求需要多长时间）和错误率
- 0.005s bucket：27 个请求耗时 ≤ 0.005 秒
- 0.01s bucket：33 个请求耗时大于 0.005 秒但 ≤ 0.01 秒

**行文脉络**

- 指标
- 指标如何表示
- 指标类型
- 命名约定
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
