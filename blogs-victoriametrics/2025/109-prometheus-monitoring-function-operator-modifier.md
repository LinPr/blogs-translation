# Prometheus 监控：函数、子查询、运算符与修饰符

> 原文标题：Prometheus Monitoring: Functions, Subqueries, Operators, and Modifiers
> 原文链接：https://victoriametrics.com/blog/prometheus-monitoring-function-operator-modifier/
> 发布日期：2025-04-25

---


## 核心要点

- rate(http_requests_total[5m])：计算最近 5 分钟内的每秒平均增长率。最适合 counter 类型指标
- increase(http_requests_total[5m])：计算 counter 在 5 分钟窗口内的总增量。同样用于 counter
- rate(...[5m]) 是 rollup 函数。它计算最近 5 分钟内的每秒增长率
- 该函数查看过去 3 分钟收集到的所有数据点，返回其中最大的值来代表这些样本
- 上例中，max_over_time 在 00:10 到 00:30 之间以 5 分钟为步长求值

## 导读

rate(http_requests_total[5m])：计算最近 5 分钟内的每秒平均增长率。最适合 counter 类型指标；increase(http_requests_total[5m])：计算 counter 在 5 分钟窗口内的总增量。同样用于 counter；rate(...[5m]) 是 rollup 函数。它计算最近 5 分钟内的每秒增长率。全文分 4 个小节展开。

---

本文是基础监控系列的一部分，旨在为初学者和有经验的用户澄清监控概念：

1. [Counters、Gauges、Histograms 与 Summaries](https://victoriametrics.com/blog/prometheus-monitoring-metrics-counters-gauges-histogram-summaries/)
2. [Instant Query 与 Range Query 详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)
3. 函数、子查询、运算符与修饰符（我们在这里）
4. [Alerting Rules、Recording Rules 与 Alertmanager](https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/)

## 函数

我们这里看 4 大类函数：rollup 函数、聚合函数、转换函数，以及标签操作函数。

### Rollup 函数

Rollup 函数作用于 range vector。它们取一个时间窗口内的多个数据点，施加某个函数把它们归约为单个值。结果是 instant vector——每条 time series 一个值。

例如：

```
max_over_time(node_cpu_usage[3m])
step: 5m
```

该函数查看过去 3 分钟收集到的所有数据点，返回其中最大的值来代表这些样本。

对 range vector 应用 max_over_time

上例中，`max_over_time` 在 00:10 到 00:30 之间以 5 分钟为步长求值。每次它都回看之前 3 分钟，收集样本并返回该范围内找到的最大值。

PromQL 与 MetricsQL 都支持很多 rollup 函数。这里是一些常用的：

- `rate(http_requests_total[5m])`：计算最近 5 分钟内的每秒平均增长率。最适合 counter 类型指标。
- `increase(http_requests_total[5m])`：计算 counter 在 5 分钟窗口内的总增量。同样用于 counter。
- `avg_over_time(http_requests_total[5m])`：返回窗口内的平均值。适合 gauge 类型指标。
- `sum_over_time(...)`、`min_over_time(...)`、`max_over_time(...)`：与 `avg_over_time` 类似，但分别返回和、最小值、最大值。
- `delta(temperature_celsius[5m])`：测量范围内第一个值与最后一个值之差。适用于 gauge。

VictoriaMetrics 中 `rate()` 函数的行为与 Prometheus 不同。它使用数据点的实际时间戳来计算速率，而 Prometheus 可能用外推来估算。

你可以在完整文档中探索更多：<https://docs.victoriametrics.com/metricsql/#rollup-functions>

记住：rollup 函数需要一个 *range vector*。如果你忘了时间窗口（例如漏掉 `[5m]`）而传入 instant vector，PromQL 会返回错误。这基本等于在说：*“我不知道你想让我把哪段数据 rollup 起来。”*

MetricsQL 的处理方式不同。如果你忘了窗口，写成：

```
rate(http_requests_total)
```

MetricsQL 不会抛错。它会尝试为你推断合适的窗口——基于查询的 `step`、抓取间隔与其他上下文，用内部逻辑自动选一个合适的时间范围。

### 聚合函数

聚合函数与 rollup 函数不同。它们不跨时间范围工作，而是在**同一时间点**把多条 time series 合并成一条。

Rollup 沿时间方向，聚合沿 series 方向

假设你有若干服务，每个都用 `http_requests_total` 指标记录自己处理了多少 HTTP 请求。该指标包含 `service` 与 `endpoint` 等标签：

```
http_requests_total{service="auth", endpoint="/login"}       500 @ 00:10
http_requests_total{service="auth", endpoint="/logout"}      200 @ 00:10
http_requests_total{service="payments", endpoint="/checkout"} 350 @ 00:10
http_requests_total{service="payments", endpoint="/refund"}   150 @ 00:10
http_requests_total{service="inventory", endpoint="/items"}   400 @ 00:10
http_requests_total{service="inventory", endpoint="/stock"}   250 @ 00:10
```

如果你不关心单个 `endpoint` 的值，只想看每个 `service` 处理的总请求数，可以用：

```
sum(http_requests_total) by (service)
```

它按 `service` 分组并求和。`endpoint` 等其他标签被忽略。输出会是：

```
http_requests_total{service="auth"}       700 @ 00:10
http_requests_total{service="payments"}   500 @ 00:10
http_requests_total{service="inventory"}  650 @ 00:10
```

聚合函数在某个具体时刻生效，不像 rollup 函数那样跨时间范围。因此它们要求输入 instant vector（`http_requests_total`）。

别忘了[上一篇文章](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/#instant-vector)讲过的内容。当像 `http_requests_total` 这样的 instant vector 被求值时，它在内部会被转换成：

```
last_over_time(http_requests_total[lookback])
```

VictoriaMetrics 使用 default_rollup()

VictoriaMetrics 在底层不使用 `last_over_time()`。它使用一个名为 `default_rollup()` 的内置函数。该函数针对采样间隔不规则的数据做了优化，会根据数据或 step 大小自动调整 rollup 窗口。

所以完整的求值过程是：

1. 查询引擎从指标存储中拉取给定时间范围内所有名为 `http_requests_total` 的 time series
2. 把 instant vector `http_requests_total` 转换为 `last_over_time(http_requests_total[lookback])`（Prometheus）或 `default_rollup(http_requests_total[lookback])`（VictoriaMetrics）
3. 在每个时间戳上求值 `last_over_time()` 或 `default_rollup()`，生成从 `00:00:00` 到 `23:00:00` 的完整数据点集合
4. 在每个时间戳上应用聚合函数 `sum()`，按 `service` 对值分组

那么，如果你像下面这样带时间窗口跑聚合查询会怎样？

```
sum(http_requests_total[15m]) by (service)
```

Prometheus 会返回错误。因为聚合函数期望输入 instant vector，而不是 range vector：

```
bad_data: invalid parameter "query": 1:5: parse error: expected type instant vector in aggregation expression, got range vector.
```

VictoriaMetrics 处理方式不同。它允许这样的查询，并让你对回看窗口有更多控制：

```
sum(last_over_time(http_requests_total[15m])) by (service)
```

为了帮你清楚理解聚合函数与 rollup 函数的角色分工，这里有个简单模型：

```
aggregation_function(instant-vector) -> instant-vector
rollup_function(range-vector)        -> instant-vector
```

两者一起用时，通常长这样：

```
aggregation_function(rollup_function(range_vector)) -> instant-vector
```

一个真实世界的例子：

```
sum(rate(http_requests_total{job="api-server"}[5m]))
step: 1m
```

在这个查询中，系统做了这些事：

1. 从指标存储中拉取给定时间范围内所有名为 `http_requests_total` 的 time series。
2. 运行 rollup 函数 `rate(http_requests_total{job="api-server"}[5m])` 处理 range vector 并产生一个数据点。
3. 应用聚合函数 `sum()` 按标签归约。
4. 每 1 分钟重复步骤 2 和 3，在整个选定时间范围内生成完整的数据点集合。

注意步骤 2 和 3 每次只针对一个数据点发生，这个循环在整个时间范围上持续。这与子查询的工作方式不同——我们马上就会讲到。

现在，这里是一些常用的聚合函数：

- `avg`：计算所有 time series 的平均值
- `count`：返回输入中的 time series 数量
- `max`：找出当前时间戳上的最高值
- `min`：找出所有 series 中的最低值

更多内容见文档 [MetricsQL - Aggregate Functions](https://docs.victoriametrics.com/metricsql/#aggregate-functions)

### 转换函数

转换函数大概是最容易理解的。它们不改变数据的结构——也就是说，time series 数量与所有标签都保持不变。

它们只是对样本值施加某种数学运算。由于不跨时间工作，它们只接受 instant vector 作为输入，返回 instant vector 作为输出。

```
transformation_function(instant-vector) -> instant-vector
```

几个常见例子：

- `abs(v instant-vector)`：取每个样本的绝对值
- `ceil(v instant-vector)`：把每个样本向上取整到最近的整数
- `floor(v instant-vector)`：把每个样本向下取整到最近的整数
- `sqrt(v instant-vector)`：给出每个样本的平方根

完整清单与细节见 [MetricsQL - Transformation Functions](https://docs.victoriametrics.com/metricsql/#transformation-functions)。

### 标签操作函数

标签操作函数让你直接在查询里修改已有标签——甚至创建新标签。出现频率较高的两个是 `label_replace()` 与 `label_join()`。

它们的工作方式略有不同：

- `label_replace` 用 `src_label` 的值改写 `dst_label` 的值，但只有在该源标签匹配正则模式时才生效。

  ```
  label_replace(v instant-vector, dst_label string, replacement string, src_label string, regex string)
  ```
- `label_join` 用分隔符拼接若干标签的值，并存入一个新标签。

  ```
  label_join(v instant-vector, dst_label string, separator string, src_label_1, src_label_2, ...)
  ```

具体一点。假设我们有这样的数据：

```
instance              http_requests_total
10.244.2.216:3000     165212
```

我们想要的只是 `instance` 标签里的 IP 部分，不含端口。于是可以用 `label_replace()` 把它提取出来，存进名为 `ip_address` 的新标签：

```
label_replace(
    http_requests_total, // input vector
    "ip_address",        // destination label
    "$1",                // replacement string
    "instance",          // source label
    "([0-9.]+):\\d+"     // regex pattern
)
```

`label_replace` 用正则 `([0-9.]+):\d+` 匹配「IP 加端口」形式（如 `10.244.2.216:3000`），只捕获 IP 部分（`10.244.2.216`）。`$1` 替换字符串把第一个捕获组（IP）插入新标签 `ip_address`。

结果是，每条 `instance` 标签形如 `10.244.2.216:3000` 的指标现在还会带一个 `ip_address` 标签，值为 `10.244.2.216`，同时保留原始指标值（`http_requests_total = 165212`）：

```
instance              ip_address       http_requests_total
10.244.2.216:3000     10.244.2.216     165212
```

有一点要记住：`label_replace()` 不删除也不重命名原始标签，它只是新增一个。如果你确实想覆盖原始标签，把 `dst_label` 设成与 `src_label` 同名即可，旧值会被替换。

`label_join()` 则相反。它不是从一个标签提取，而是把多个标签合并成一个：

```
label_join(
    http_requests_total, // input vector
    "endpoint",        // destination/new label
    "_",               // separator
    "method",          // source label 1
    "path"             // source label 2
)
```

这里我们创建了一个新标签 `endpoint`，把 `method` 与 `path` 用下划线连接起来。

之前：

```
method   path    http_requests_total
GET      /bar    165212
GET      /foo    264472
POST     /bar    132268
POST     /foo    231344
```

之后：

```
method   path    endpoint     http_requests_total
GET      /bar    GET_/bar     165212
GET      /foo    GET_/foo     264472
POST     /bar    POST_/bar    132268
POST     /foo    POST_/foo    231344
```

MetricsQL 支持多种标签操作函数，详见 [MetricsQL - Label Manipulation Functions](https://docs.victoriametrics.com/metricsql/#label-manipulation-functions)。

## 子查询

在前面的例子里，我们对 range vector 使用了 `rate()` 这样的 rollup 函数，然后应用 `sum()` 这样的聚合函数来合并多条 series。结构如下：

```
sum(rate(http_requests_total[5m])) by (service)
step: 1m
start: 00:00:00
end: 23:00:00
```

这个过程在整个时间范围内每分钟生成一个数据点。`rate()` 与 `sum()` 都在每个 step 上对原始样本求值。

子查询把传统顺序倒过来。不是写成 `aggregation(rollup(range-vector))`，子查询让你这样做：

```
// rollup(aggregation)
rate(sum(http_requests_total) by (service)[5m])
step: 1m
start: 00:00:00
end: 23:00:00
```

在这个例子中：

- `sum(http_requests_total) by (service)` 是聚合函数。它在每个时间点上按 `service` 汇总所有匹配的 series。
- `rate(...[5m])` 是 rollup 函数。它计算最近 5 分钟内的每秒增长率。

但这里有个问题：`sum(http_requests_total by (service))` 在每个时间戳上返回的是 instant vector。比如你有两个实例：

```
http_requests_total{service="server1"} 100 @ 00:00:00
http_requests_total{service="server2"} 200 @ 00:00:00
```

那只是时间上的一个快照。但 `rate(...)` 期望 range vector——跨时间的多个样本——而不是单一时间戳。

那怎么解决？

子查询改变了求值方式。它先在**完整时间范围**上运行内层表达式（如 `sum(http_requests_total by (service))`），生成一系列值。之后外层 rollup 函数如 `rate(...)` 再处理这些结果。

这样，rollup 函数就拿到了它需要的完整范围数据——而不只是某个瞬间——可以正确计算。

这个表达式逐步求值的过程如下：

1. 系统加载选定时间范围内所有 `http_requests_total` time series 样本。
2. instant vector `http_requests_total` 被自动转换为 `last_over_time(http_requests_total[lookback])`。（如果你不确定 lookback 窗口怎么确定，见[上一篇文章](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)。）
3. 在每个 1 分钟 step 上，它针对当前时间戳分别求值 `last_over_time(http_requests_total[lookback])` 与 `sum(last_over_time(http_requests_total[lookback])) by (service)`。
4. 所有 `sum()` 结果算完之后，输出被传给 `rate()`，计算 5 分钟窗口内的每秒增长率。

乍一看这没问题。然而你可能没意识到，这种 `rate(sum())` 的子查询构造是一个常见错误。它可能产生不准确的结果。

问题与 counter 的行为有关。`rate()` 函数是为 counter 设计的——counter 随时间增长，但进程重启或崩溃时可能归零。

跟踪 counter 重置

当 `rate()` 直接作用于原始 counter 时，它能检测并正确处理重置。但如果你先跑 `sum(...)`，这个能力就丢了。聚合把不同 series 的各自重置隐藏起来了。

这意味着如果一个服务重启而另一个没有，重置就被隐藏了。结果就是，在 `sum()` 之后应用 `rate()` 可能产生不准确或有误导性的结果。

要避免这个问题，最好先应用 `rate`，再用 `sum`——就像最初的查询：

```
sum(rate(http_requests_total[5m])) by (service)
```

这样能保持 counter 行为完整。每条 time series 先被 `rate()` 单独处理，再由 `sum()` 分组。

子查询并不限于在 rollup 里跑聚合。只要 rollup 函数里用了任何非「简单指标选择器」的表达式，它就适用。

这也意味着你可以嵌套 rollup 函数，让一个 rollup 的输出喂给另一个：`max_over_time(avg_over_time())`、`max_over_time(increase())` 等。

那么下一个问题：如何控制子查询的 step？比如我们希望内层查询每 1 分钟跑一次，外层查询每 5 分钟跑一次。

要理解这一点，需要看 VictoriaMetrics 如何处理嵌套表达式中的 step 值：

- **内层 rollup 函数**继承外层 rollup 函数的 step。
- **外层 rollup 函数**的 step 来自查询输入（通常来自 Grafana 或 vmui）。

看这个例子：

```
max_over_time(rate(http_requests_total[1m])[1m:30s])
step: 1m
```

外层查询的 step 覆盖内层子查询的 step

这个例子里，尽管子查询在 `[1m:30s]` 中定义了 30 秒的 step，它会被忽略。实际使用的 step 来自外层的 `step: 1m`。

所以发生的是：

每 30 秒，`rate(http_requests_total[1m])` 用 1 分钟回看窗口计算每条 time series 的每秒变化率。

内层 rate 的结果喂给外层 max_over_time

然后每 1 分钟，`max_over_time(...)` 收集这些 rate 值，并在最近 1 分钟窗口内找出最大值。

当你想平滑掉短时尖刺、或突出某个滑动时间窗口内的最高值时，这个模式很有用。

## 运算符与修饰符

### 过滤运算符（=、!=、=~、!~）

到目前为止，我们在过滤 time series 时大多只用普通的等号运算符 `=`——类似 `http_requests_total{method="GET"}`。但查询语言其实还给了你另外几个做这类过滤的选项。

- **不等匹配器**（`!=`）过滤掉任何匹配给定值的内容。例如，如果你想忽略 `mode` 为 `"idle"` 的样本：

  ```
  node_cpu_usage{mode!="idle"}
  ```
- **正则匹配器**（`=~`）按正则表达式匹配。所以如果你只关心 `user` 与 `system` 模式：

  ```
  node_cpu_usage{mode=~"user|system"}
  ```
- **反向正则匹配器**（`!~`）排除匹配正则的标签值。假设你想同时过滤掉 `idle` 与 `iowait`：

  ```
  node_cpu_usage{mode!~"idle|iowait"}
  ```

补充一句，如果你用 `label=""` 这类条件过滤，它会匹配标签存在但值为空（`label=""`）的 time series，也会匹配标签根本不存在的 time series。

### 算术运算符（+、-、\*、/、%、^）

PromQL 提供一组算术运算符：`+` 加法、`-` 减法、`*` 乘法、`/` 除法、`%` 取模、`^` 幂运算。规则与普通数学一致——所以乘除先于加减。

如果运算一侧只是标量，事情相当直接：

```
http_requests_total / 10
```

这里 VictoriaMetrics 把 `10` 作用到左侧每条 time series 的每个值上。不需要匹配，没有额外开销。又快又高效——每个值在每个时间戳上除以 10。

但当你处理两个 vector——也就是两组 time series——就复杂一些了。

这时系统需要确定左侧哪条 time series 与右侧哪条匹配。这就是 vector matching 的用武之地。

场景如下：

```
cpu_usage{instance="server1", job="app"}
cpu_usage{instance="server2", job="app"}
cpu_limit{instance="server1", job="app"}
```

假设我们想计算 CPU 使用量占其 limit 的百分比：

```
cpu_usage / cpu_limit
```

两个指标有相同的标签键：`instance` 与 `job`。VictoriaMetrics 看这些标签并尝试配对。

- 对 `server1`，`cpu_usage` 与 `cpu_limit` 都存在且标签相同。所以那条 series 会进入结果。
- 对 `server2`，我们只有 `cpu_usage`——没有匹配的 `cpu_limit`。所以它被丢弃。

一般来说，这种配对在每个时间点上进行——所以只有两侧在该时间戳都有数据时才做除法。如果一侧在某个时间戳缺少值，那个点就被跳过。

TIP：标签保留

默认情况下，结果保留左侧 time series 的标签。所以像 `cpu_usage / cpu_limit` 这样的查询，结果形如 `{instance="server1", job="app"} = 0.5`，不含指标名。

如果你想保留原始指标名，可以用 `keep_metric_names` 修饰符。这样结果变成 `cpu_usage{instance="server1", job="app"} = 0.5`。

### 比较运算符（==、!=、>、<、>=、<=）

VictoriaMetrics 也支持比较运算符：`==`、`!=`、`>`、`<`、`>=`、`<=`。它们让你逐时间点比较 time series 之间的值。

与算术运算符一样，使用它们时系统会尝试*按标签*匹配左右两侧的 time series。

在不加任何修饰符的情况下，VictoriaMetrics 以所谓**过滤模式**运行这些比较：

- 如果条件在某个时间戳为 `true`，保留左侧的值。
- 如果为 `false`，结果变成 `NaN`（Not a Number），那个点就从图上消失。

所以如果你跑：

```
cpu_usage > cpu_requests
```

它只显示左侧 `cpu_usage` 大于右侧 `cpu_requests` 的值。只有*通过*比较的值才会出现。

再看一个：

```
cpu_limit > 4
```

只有当 `cpu_limit` 的值大于 4 时你才会看到那些实际值，其他都被过滤掉。但如果你不想过滤——只想要一个是/否信号呢？

这时 `bool` 关键字就派上用场。它翻转行为：

```
(http_requests_total >bool 100)
```

它不再保留或丢弃实际值，而是在比较为真时返回 `1`，为假时返回 `0`。

最后考虑运算符优先级——求值顺序。VictoriaMetrics 优先处理算术运算（`*`、`/`、`+`、`-`），然后是 `==`、`>` 之类的比较，之后才应用 `and`、`or`、`unless` 这类逻辑集合运算。

所以对于：

```
a + b > 10
```

它先把 `a` 与 `b` 相加，再判断结果是否大于 10。

### 集合运算符（and、or、unless）

`and`、`or`、`unless` 这类逻辑/集合运算符帮你以更结构化的方式比较两组 time series。它们不对值本身做数学或比较运算，而更像集合操作：基于**标签匹配**决定保留、丢弃或合并哪些 series。

#### `and`

该运算符只保留在表达式**两侧都存在**的 time series：

- 如果两侧在某个时间戳都有合法数值，结果保留左侧的值。
- 如果任一侧缺失或值非法（即 `NaN`），结果为 `NaN`，那个点被丢弃。

'and' 过滤掉未匹配或缺失的数据

假设你跑：

```
http_requests_total and up
```

如果只有 `{job="api", instance="1"}` 在两侧都存在，那它就是结果中唯一出现的。任何不在两侧同时存在的——比如只在 `http_requests_total` 里的 `job="web"`，或只在 `up` 里的 `job="db"`——都会被过滤掉。

#### `or`

这个更包容——只要**任一侧**有合法值，就把该 time series 纳入结果。如果两侧都匹配，结果取左侧的值。

用同样的设置：

```
http_requests_total or up
```

'or' 保留所有匹配与未匹配的 series

你会看到三个 job 都出现：`api`、`web`、`db`。如果某条 series 只存在于一侧，它仍会被包含。可以把它想成并集——尽可能宽的那个集合。

#### `unless`

这个把逻辑反过来。它保留左侧的一切，**除了**那些在右侧也存在的 series。相当于说：“把这些都给我，除非右边也有。”

```
http_requests_total unless up
```

`unless` 从左侧移除匹配的 series

这里 `api` 系列被丢弃，因为它在两个输入 vector 中都存在。剩下的是 `web`，因为它在右侧没被匹配到。

总的来说，无论用哪个运算符，结果总是保留左侧 vector 的标签。所以视觉上一切都还像是来自左侧——即便最终的集合形态是由右侧决定的。

### Vector Matching 修饰符（on、ignoring、group_left、group_right）

到目前为止讲的所有运算符都依赖标签匹配。系统正是借此确定左侧哪条 time series 该与右侧哪条配对。

默认情况下，它尝试按所有共享标签匹配。这意味着哪怕只有一个标签不同，匹配就不会发生。这时 `on(label_list)` 修饰符就有用了。

`on(...)` 修饰符告诉 VictoriaMetrics 忽略*除*你列出的那些之外的所有标签。

只有被选中的标签参与匹配。例如：

```
metric_a{job="api", instance="1", region="us"}
metric_b{job="api", instance="2", region="eu"}
```

如果你跑这样的查询：

```
metric_a + metric_b
```

你会得到空结果——没有匹配，因为标签对不上。现在如果我们写：

```
metric_a * on(job) metric_b
```

这就行了，因为我们告诉 VictoriaMetrics 匹配时只看 `job` 标签。但现实中用 `on(job)` 这样做帮助不大，因为我们完全可以用聚合函数（`avg`、`sum` 等）：

```
metric_a + avg by (job) (metric_b)
```

效果相同，复杂度更低。

`on` 的真正价值出现在更复杂的场景，特别是处理多对一或一对多匹配时。

上面所有例子都假设一对一匹配——左侧每条 series 在右侧恰好有一个匹配。但如果左侧两条 series 匹配右侧同一条 series 呢？

只用 job 标签匹配 series

这是多对一匹配。默认情况下它不被允许。要让它工作，需要加 `group_left()`——它告诉 VictoriaMetrics 保留所有左侧 series，把它们与右侧那一条匹配：

```
http_requests_total * on(job) group_left() up
```

'group_left' 允许的多对一匹配

不过你会发现一件事：右侧的 `team` 标签在结果里不见了。如果你想把它带过来，可以在 `group_left` 里写明：

```
http_requests_total * on(job) group_left(team) up
```

这就搞定了多对一。如果你面对一对多，把它翻转过来用 `group_right()` 即可。

另外，Prometheus 不允许多对多匹配——即使有 `group_left` 或 `group_right` 也不行（集合运算符 `and`、`or`、`unless` 除外）。但 VictoriaMetrics 允许，前提是一个重要条件：最终结果不能包含任何重复的 time series。每个结果都必须由其标签集唯一标识。

看这个查询：

```
http_requests_total * on(job) group_left() up
```

它会产生重复结果，因为标签集不唯一：

有歧义的结果 —— 重复的标签集

要修复，只需把右侧的某个标签包含进来——让每条结果 series 变得彼此不同：

```
http_requests_total * on(job) group_left(team) up
```

现在 `team` 标签被保留，结果仍是 4 条 series，但每一条都唯一标注。

用 team 标签消除重复

下面用一张图总结这些运算符的语义差异：

```
  左: http_requests_total          右: up
  ┌───────────────────────┐        ┌───────────────────┐
  │ job=api, instance=1   │        │ job=api,instance=1│  ← 两侧都有
  │ job=web, instance=2   │        │ job=db, instance=3│  ← 各自独有
  └───────────────────────┘        └───────────────────┘

  A and B   →  job=api            （交集：只留两侧都存在的）
  A or B    →  job=api, web, db   （并集：任一侧存在都保留）
  A unless B→  job=web            （差集：左侧排除右侧存在者）
```

> 💡 **译注**：理解 PromQL/MetricsQL 的关键，是分清「沿时间」与「沿 series」两个维度。rollup 函数（`rate`、`max_over_time`）把**一条 series 的多个时间点**压成一个值，输入必须是 range vector；聚合函数（`sum`、`avg`）把**同一时刻的多条 series** 合成一条，输入必须是 instant vector。所谓子查询 `expr[5m:1m]`，本质就是「先沿 series 维度算出一整段序列，再把这整段当作 range vector 交给外层 rollup」。也正因如此，`rate(sum(...))` 会掩盖单条 counter 的重置——聚合之后已经看不出谁归零过了。

## 关于我们

我们提供一个高性价比、可扩展的监控与日志方案，大多数用户都对它满意。更多信息请看 [VictoriaMetrics](https://docs.victoriametrics.com/)。

如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

- [go](https://victoriametrics.com/blog/tags/go/)
- [array](https://victoriametrics.com/blog/tags/array/)
- [slice](https://victoriametrics.com/blog/tags/slice/)
- [for-range](https://victoriametrics.com/blog/tags/for-range/)

---

## 总结

**关键结论**

- rate(http_requests_total[5m])：计算最近 5 分钟内的每秒平均增长率。最适合 counter 类型指标
- increase(http_requests_total[5m])：计算 counter 在 5 分钟窗口内的总增量。同样用于 counter
- rate(...[5m]) 是 rollup 函数。它计算最近 5 分钟内的每秒增长率

**行文脉络**

- 函数
- 子查询
- 运算符与修饰符
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
