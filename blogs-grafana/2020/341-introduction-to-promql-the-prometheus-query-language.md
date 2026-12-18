# PromQL 入门：Prometheus 的查询语言

> 原文标题：Introduction to PromQL, the Prometheus query language
> 原文链接：https://grafana.com/blog/introduction-to-promql-the-prometheus-query-language/
> 发布日期：2020-02-05

---

## 核心要点

- PromQL 只有三种数据类型：scalar（浮点标量）、instant vector（同一时刻带标签的一组值）、range vector（一段时间上的向量），**range vector 不能直接绘图**，必须先被 `rate`/`delta`/`increase` 等函数折叠成 instant vector。
- 标签取代了「把维度编码进指标名」的旧做法，`bicycle_distance_meters_total{gears="7"}` 比 `bicycle.distance.meters.monark.7` 灵活得多；代价是一个不带选择器的查询可能返回上千条序列。
- 四种指标类型中 counter 只增（重启归零）、gauge 可增可减；histogram 本质是一组 counter（`_count`/`_sum`/`_bucket`），bucket 累积计数且必须有 `+Inf`，`+Inf` 与最大桶的差值过大说明分桶配置有问题。
- summary 的分位数由客户端预先算好，**无法跨实例有意义地聚合**；要做 fleet 级别的分位数（如 SLI/SLO），只能用 histogram。
- vector 之间做二元运算按标签精确匹配，匹配不上的样本直接丢弃；用 `on`/`ignoring` 缩小匹配键，用 `group_left`/`group_right` 保留一侧的全部标签。
- Prometheus 的函数大多是近似并做外推的，需要精确值的场景（例如计费）不适合用它。

## 导读

这篇回答的是「PromQL 到底在算什么」：它不绑定任何工具，只讲语言本身的语义——三种数据类型怎么互转、标签为什么取代了指标名里的维度、四种指标类型各自的约定是什么、聚合/二元运算/函数分别在什么条件下会静默丢掉数据。结论是 PromQL 的表达力来自「按标签匹配」这一条规则，而几乎所有坑也都出在这里：匹配不上就丢样本，summary 聚合出来的分位数不是真的分位数，函数外推让结果永远是近似值。读完你会知道一条查询从原始样本到曲线中间经过了哪些折叠，以及为什么 `histogram_quantile` 前面必须跟一个 `sum(...) by (le)`。

---

PromQL 是 [Prometheus](https://prometheus.io/) 自带的查询语言。除了 PromQL，[Prometheus](https://grafana.com/oss/prometheus/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text) 还提供一个 scraper（从实例上抓取指标，任何暴露指标的应用程序都算实例）和一个时序数据库（TSDB），后者负责把这些指标随时间存下来。

这篇 PromQL 入门会尽量脱离具体工具、也脱离 Prometheus 里与 PromQL 无关的部分，专注语言本身的特性。

推荐先读 Ivana Huckova 的博客 [How to explore Prometheus with easy 'Hello World' projects](https://grafana.com/blog/2019/12/04/how-to-explore-prometheus-with-easy-hello-world-projects/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text)，里面有不少把指标源、数据库和 Grafana 串起来跑通的小技巧与链接。另外我们在 [Grafana 9](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text) 里引入了 [Prometheus query builder](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text)，简单和复杂的 Prometheus 查询都能点出来，不需要 PromQL 经验。

你也可以用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text) 在几分钟内把 Prometheus 跑起来。我们提供了新的免费与付费方案，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

作为本篇的补充材料，可以看 PromCon EU 2019 上 Ian Billett 的精彩演讲录音：[PromQL for Mere Mortals](https://www.youtube.com/watch?v=hTjHuoWxsks)。如果你想要一份 PromQL 速查表，可以看 Timber 的 [PromQL for Humans](https://timber.io/blog/promql-for-humans/) 或 PromLabs 的 [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)。

## 数据类型

![scalar、instant vector、range vector 三者的关系](/images/posts/grafana/341-introduction-to-promql-the-prometheus-query-language/02-data-types.svg)

Prometheus 用三种数据类型表示指标：scalar（标量）、instant vector（瞬时向量）和 range vector（区间向量）。Prometheus 最基础的数据类型是 scalar——它表示一个浮点值，例如 0、18.12、1000000。Prometheus 里所有计算都是浮点运算。

把 scalar 按「同一时间点」聚成一组指标，就得到 instant vector 这种数据类型。当你只查一个指标名、例如 `bicycle_distance_meters_total` 时，返回的就是一个 instant vector。因为指标既有名字又有标签（稍后细讲），一个名字下可能挂着很多值，这就是它为什么是 vector 而不只是 scalar。

把 vector 沿时间轴排开，就得到 range vector。Grafana 和 Prometheus 自带的 expression browser 都不直接拿 range vector 画图，而是对不同的时间点分别求出 instant vector 或 scalar 再连线。

也正因为如此，range vector 通常要套一层函数把它变成 instant vector 才能绘图（例如 `rate`、`delta`、`increase`）。语法上，在 instant vector 查询后面加一个时间选择器如 `[5m]`，得到的就是 range vector。最简单的 range vector 查询就是「instant vector + 时间选择器」，例如 `bicycle_distance_meters_total[1h]`。

> 💡 **译注**：这里说的「不能直接画图」不是工具懒得支持，而是因为一条曲线的每个点都必须是某个时刻的单个值。看板的 range query 实际做法是按 step 把表达式在每个时间点各求值一次，再把结果连起来——每次求值拿到的都是 instant vector。range vector 是「一个时刻到另一个时刻之间的全部原始样本」，形状和曲线对不上；更重要的是，Prometheus 抓取有间隔、样本会抖动，直接拿原始样本连线画出来是锯齿而不是趋势，所以必须先让 `rate` 一类函数在窗口内做一次折叠。

![一条查询的折叠路径：TSDB 里的原始样本先按标签选出 instant vector，加上 `\[1h\]` 变成 range vector，再被 `rate`/`delta` 折叠回单值的 instant vector 才能绘图。](/images/posts/grafana/341-introduction-to-promql-the-prometheus-query-language/02-data-types.svg)

## 标签

早期的一些监控系统只靠指标名来区分不同指标。这意味着你最后会得到 `bicycle.distance.meters.monark.7` 这样的名字，用来区分一辆 7 速 Monark 自行车和一辆 2 速 Brompton（`bicycle.distance.meters.brompton.2`）。在 Prometheus 里，我们用标签做这件事。标签写在指标名之后，格式是 `{label=value}`。

于是前面那两辆车就被改写成 `bicycle_distance_meters_total{brand="monark",gears="7"}` 和 `bicycle_distance_meters_total{brand="brompton",gears="2"}`。

按指标查询时也用同一套格式。因此，`bicycle_distance_meters_total` 会返回这个例子里所有自行车的里程；`bicycle_distance_meters_total{gears="7"}` 则把结果集限制到所有 7 速自行车。这给我们带来了大得多的灵活性，不必再像旧格式那样靠诡异的正则魔法。

把 `=` 换成 `!=`、`!~` 或 `=~`，分别表示不等于、不匹配和匹配，就支持了取反与正则（Google 的 RE2 格式）。（在 Grafana 里给变量选多个值时，它们就是以兼容 `=~` 的格式表达的。）

标签的缺点在于：看似人畜无害的 `bicycle_distance_meters_total` 实际可能返回几千个值，而且「哪些查询会给 Prometheus 服务端或客户端造成重压」往往并不直观。

## 指标类型

概念上 Prometheus 有四种指标类型。这些类型都由一个或多个 scalar 值表示，只是约定不同——怎么用、适合什么目的各有讲究。

**Counter** 和 **Gauge** 是两种基础类型，都存一个 scalar。counter 只会往上走（进程重启时可能归零），gauge 则可上可下。`bicycle_distance_meters_total` 是 counter，因为一辆车骑过的公里数不可能减少；而 `bicycle_speed_meters_per_second` 必须是 gauge，因为速度可以下降。按约定，counter 以 `_total` 结尾，方便一眼区分 counter 和 gauge。

第三种类型是 **Histogram**，它用一套接口同时测量三样东西：

1. `<metric>_count` 是 counter，存数据点的总数。
2. `<metric>_sum` 是 gauge，存所有数据点相加的值。对所有不可能出现负值的 histogram 来说，sum 可以当 counter 用。
3. `<metric>_bucket` 是一组 counter，通过一个标签来支撑对取值分布的统计。bucket 是累积的，所以插入一个样本时，所有适用于该值的 bucket 都会加一。有一个 `+Inf` bucket，它的值应该和 `_count` 相同。

以一场自行车赛为例：按完赛所用小时数统计完赛人数，可以存进一个 histogram，桶边界取 21600、25200、28800、32400、36000、39600、+Inf。（时间按约定以秒为单位，这相当于 [6, 11] 小时区间内每小时一个桶。）

如果有 2 位车手在略少于 7 小时内完赛、5 位在 8 小时内、3 位在 10 小时内，还有一位独自在两天后才到，那么 bucket 大致表示如下。（这个例子里 sum 的值是我编的，当然它可以是任何值，取决于每个桶里的实际数值。）

```
race_duration_seconds_bucket{le="21600"} 0
race_duration_seconds_bucket{le="25200"} 2
race_duration_seconds_bucket{le="28800"} 7
race_duration_seconds_bucket{le="32400"} 7
race_duration_seconds_bucket{le="36000"} 10
race_duration_seconds_bucket{le="39600"} 10
race_duration_seconds_bucket{le="+Inf"} 11
race_duration_seconds_count 11
race_duration_seconds_sum 511200
```

有了统一的 histogram 存储约定，Prometheus 才能提供 `histogram_quantile` 这样的函数（计算 histogram 的分位数——细节稍后展开），外部工具如 Grafana 也能识别这种格式并提供 histogram 相关功能。由于 histogram「只是」一组 counter，它并没有给 [Prometheus](https://grafana.com/oss/prometheus/?pg=introduction-to-promql-the-prometheus-query-language&plcmt=in-text) 整体增加多少复杂度。

使用 histogram 时，理解 bucket 的工作方式、理解「超过最大桶的值一律记作大于最大桶」这一点，有助于你判断 histogram 能给你什么精度，进而判断一次计算能得到什么精度。

举例来说，如果 `+Inf` 桶的值明显大于最大桶，可能说明你的分桶配置有问题（于是从 Prometheus 拿到的值是不可靠的）。

> 💡 **译注**：`le` 是 less than or equal 的意思，它既定义了桶边界，也是后面 `histogram_quantile` 能工作的全部依据——分位数是拿相邻两个桶做线性插值估出来的。所以「精度」这件事完全由你的桶边界决定：值落在两个桶之间时，Prometheus 只能猜一个均匀分布。这解释了为什么 `+Inf` 桶异常大就说明配置有问题——大量样本落在最后那个「什么都装」的桶里，插值出来的分位数已经没有意义了。反过来说，`+Inf` 与 `_count` 不等，就是数据本身坏了。

最后一种指标类型是 **Summary**。它和 histogram 类似，但定义成由客户端计算的分位数 gauge，目的是拿到更精确的分位数值。summary 预计算好的分位数无法以有意义的方式聚合。你可以研究服务各个实例上的分位数，但没法把它们聚成整个 fleet 的分位数。

分位数的一个常见用途是作为服务级别指标（即 SLI/SLO/SLA），用来知道到达服务器的请求中有多大比例慢于比如说 50ms。用一个「某个桶是 <0.05 秒」的 histogram，就能高精度地说出有多少请求没有在这个时间内被处理完。再加更多桶就可以算出分位数，从而对性能有个概念。用 summary 的话，这种聚合根本做不到。

总结一下：histogram 要求你对取值的分布事先有一定了解才能设出合适的桶，而 summary 则缺少可靠的聚合运算。

> 💡 **译注**：分位数不可聚合是数学性质，不是实现缺陷。P95 是一个「排名位置」而不是一个可加的数值，所以 P95(A∪B) 既不是 P95(A) 也不是两者的平均，你甚至无法从两个子集的 P95 推回整体的 P95。summary 在客户端就算掉了这一步，信息只剩下一个数，聚合的余地也就没了。这也是为什么做多实例 SLO 时必须留原始桶（histogram），让服务端去 `sum(...) by (le)` 之后再插值。

下图是 histogram 在存储层的三个组成部分：

![Histogram 不是一个新数据类型，而是一组共享前缀的 counter：`_count` 记总数、`_sum` 记总和、`_bucket{le=…}` 记累积分布，三者靠 `le` 标签串成一条可插值的分布。](/images/posts/grafana/341-introduction-to-promql-the-prometheus-query-language/01-histogram.svg)

## 函数与运算符

指标本身就有用，但要最大化其价值，总得做点加工，所以 Prometheus 提供了一批运算符和函数。

### 聚合运算符

聚合运算符把一个 instant vector 归约成另一个 instant vector，标签集要么相同、要么更少——具体是「把不同标签集的值聚合到一处」，还是「保留一个或多个互不相同的标签集」，取决于你的写法。最简单的聚合形式写作 `avg(bicycle_speed_meters_per_second)`，给出集合里所有自行车的平均速度。

如果你想按标签 brand 和齿数区分自行车，可以写成 `avg(bicycle_speed_meters_per_second) by (brand, gears)`。如果你想把某个标签从新向量里丢掉、而不是挑出想保留的，就把 `by` 换成 `without`。

可用的聚合有不少，最常用的是顾名思义的那些：`sum`、`min`、`max`、`avg`。一些更复杂的聚合还要额外参数，例如 `topk(3, bicycle_speed_meters_per_second)`，给出整体最高的三个速度。

### 二元运算符

算术二元运算符（+、-、\*、/、% [取模/按钟点计数]、^ [幂]）可以作用在 instant vector 与 scalar 的组合上，如果你想在数学上严谨一点，这里会带来一些痛苦。所以我把几种情况分别归纳一下，以及如何处理向量运算中的怪异之处。

scalar 对 scalar 的算术，本质上就是小学数学。scalar 对 vector 的算术也差不多简单：对 vector 里的每个值，用 scalar 做一次计算。（如果你有 `bicycle_speed_meters_per_second`，想换成更常用的公里每小时（km/h），就用 `bicycle_speed_meters_per_second*3.6`。）

vector 对 vector 的算术才是真正有意思的地方。这里会发生标签匹配：标签完全对得上的向量之间才互相计算，其余的值全部丢弃。例如：`bicycle_speed_meters_per_second` / `bicycle_cadence_revolutions_per_minute`。

因为这通常不是你想要的，你可以在二元运算符右边加 `on`（或 `ignoring`），在运算之前限定参与比较的标签集合。但这样一来，所有不参与比较的标签都会被丢掉。也就是 `bicycle_speed_meters_per_second / on (gears) bicycle_cadence_revolutions_per_minute`。

那如果你就是想留着这些标签呢？可以在 `on` 或 `ignoring` 关键字后面加 `group_left`，从而保留左侧的所有标签。这么做之后，右侧的值会作用到左侧每一个与 `on` 标签匹配的标签上。实际写出来是 `bicycle_speed_meters_per_second / on (gears) group_left bicycle_cadence_revolutions_per_minute`。另外还有 `group_right`，顾名思义按右侧分组。

除了算术运算符，还有比较运算符（==、!=、>、<、>=、<=）和集合运算符（and、or、unless）。

比较运算符是为 instant vector 和 scalar 定义的。两个 scalar 之间的比较，返回 0 表示假、1 表示真，并且必须在比较符后加 `bool` 关键字。instant vector 与 scalar 比较时，所有比较成立的数据点被保留，其余丢弃。

两个 instant vector 互相比较时逻辑类似，但要按标签集逐个比较：标签和值都比。当运算结果为假，或者对面没有标签集完全匹配的指标时，该值被丢弃；否则保留。如果你想要 0 或 1 而不是保留/丢弃，可以在比较符后加 `bool` 关键字。

集合运算符作用于 instant vector，工作方式是检查指标上的标签集。对 `and` 来说，如果某个标签集在左右两边都存在，就返回左边的值；否则什么都不返回。对 `or` 来说，左侧所有标签集都返回，右侧中那些左侧不存在的标签集也返回。最后，`unless` 返回左侧中「标签集在右侧不存在」的那些值。

### 函数

Prometheus 里的函数用法和一般编程里的函数很像，但被限制在一个预定义的集合内。有一点很重要：Prometheus 的大多数函数都是近似的、会对结果做外推——这偶尔会把本该是整数的计算变成浮点值，也意味着在对精确性有要求的场景（例如计费）用 Prometheus 是很糟糕的。

几个特别好用的函数是 `delta`、`increase` 和 `rate`。它们都以 range vector 为输入、返回 instant vector。`delta` 作用于 gauge，返回区间起点与终点的差值。`increase` 和 `rate` 作用于 counter，返回 counter 在指定时间内的增长量。`increase` 给的是这段时间的总增长，`rate` 给的是每秒增长。`rate(bicycle_distance_meters_total[1h])` 应该等于 `increase(bicycle_distance_meters_total[1h]) / 3600`。因为 `increase` 和 `rate` 内置了「值被重置为零时如何识别重启」的逻辑，所以务必避免把它们用在会上下波动的 gauge 上。函数可能把那种波动当成一次重启，算出毫无意义的值。

为了把 histogram 的桶变成有意义的数字，`histogram_quantile` 函数接收两个参数：第一个是要计算的分位数，第二个是桶的 instant vector。回到前面那场自行车赛的例子，再多加几个标签，可以写成 `histogram_quantile(0.95, sum(race_duration_seconds_bucket) by (le))`，返回第 95 百分位的车手完赛时间。之所以要先用 `by (le)` 求和再做分位数计算，是因为分位数是「按标签的唯一组合」分别计算的。这也让我们能画出诸如「按自行车齿数分组的中位完赛时间」这样的图：`histogram_quantile(0.5, sum(race_duration_seconds_bucket) by (le, gears))`。

## 进一步阅读 PromQL

PromQL 是一门领域特定语言，语法里藏着几个惊喜，也不总是能凭直觉理解。我最初写这篇文章的早期版本是在加入 Grafana Labs 之前，因为我想更好地理解 Prometheus 使用的语法，也因为我注意到野外很多 PromQL 查询与作者的意图并不相符。这篇文章是我实验、以及阅读 Prometheus 文档和源码的总结。推荐读下面这几页文档，它们覆盖了本文的大部分内容，还有很多别的：

- [Prometheus Querying Basics](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [Prometheus Querying Operators](https://prometheus.io/docs/prometheus/latest/querying/operators/)
- [Prometheus Metric Types](https://prometheus.io/docs/concepts/metric_types/)
- [Prometheus Histogram and Summaries](https://prometheus.io/docs/practices/histograms/)
- [Prometheus Functions](https://prometheus.io/docs/prometheus/latest/querying/functions/)

下图是三种数据类型之间的转换关系：

---

## 总结

- **先看类型再写查询**：scalar → instant vector → range vector 是一条单向的折叠链，写错类型的典型症状是「图上是锯齿」或「函数报 expects a range vector」。
- **标签匹配会静默丢数据**：vector 间运算按标签精确匹配，匹配不上就当没发生；`on`/`ignoring` 缩小匹配键之后还要用 `group_left` 把标签留住，否则结果会莫名其妙只剩几条。
- **分位数选型看聚合需求**：单实例、要高精度、只关心客户端视角 → summary；要多实例聚合、要做 SLO、要按维度切开看 → 必须 histogram，且桶边界要按实际分布设计。
- **counter 与 gauge 不能混用函数**：`rate`/`increase` 自带重启检测，喂给上下波动的 gauge 会把回落解释成重启，得出离谱的数。
- **不要向 Prometheus 要精确值**：函数近似 + 外推，结果永远带着窗口边界的估算误差，计费一类场景请换数据源。
- 一句话：PromQL 的全部表达力和全部坑，都来自「按标签匹配、按时间窗口折叠」这两条规则。
