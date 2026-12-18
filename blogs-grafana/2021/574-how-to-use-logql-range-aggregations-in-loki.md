# 如何在 Loki 中使用 LogQL 的区间聚合

> 原文标题：How to use LogQL range aggregations in Loki
> 原文链接：https://grafana.com/blog/how-to-use-logql-range-aggregations-in-loki/
> 发布日期：2021-01-12

---

## 核心要点

- Loki 的聚合分两类：对整条日志行做运算的 `rate` / `count_over_time` / `bytes_rate` / `bytes_over_time`，以及对 `unwrap` 出来的数值做运算的 `sum` / `avg` / `max` / `min` / `stdvar` / `stddev` / `quantile_over_time`。
- 想用第二类，查询必须以 `| unwrap <label>` 结尾（可选再加 label filter 丢掉错误行），否则没有可用于聚合的样本值。
- `quantile_over_time` 不是估算：它会把区间内所有值排序后精确取第 φ 分位（0 ≤ φ ≤ 1），和 Prometheus 的行为一致。
- 与 Prometheus 不同，Loki 的 `avg/max/min/stdvar/stddev/quantile_over_time` 允许在区间聚合上直接 `by (...)` 分组，不必再套一层 `sum by (...)`。
- 带 `logfmt` / `json` 解析器的指标查询**必须**显式分组，否则解析出来的大量隐式 label 会让结果序列爆炸。

## 导读

这篇是 Loki how-to 系列的第三篇，前面两篇讲怎么把查询写快、怎么转义特殊字符，这一篇讲怎么把日志变成指标。它回答的问题是：日志已经落到 Loki 里了，怎么在不改应用代码的前提下，算出每秒错误数、平均延迟、P99 这类数值？答案是 LogQL 的区间聚合，尤其是「解包（unwrap）」这个把 label 值当成样本值来用的机制。读完你会分清两类聚合的适用场景，知道什么时候必须补 `| unwrap`、什么时候能直接在聚合上分组，以及为什么放松分组会让查询把内存吃光。

---

在我持续更新的 [Loki](https://grafana.com/oss/loki/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text) how-to 系列里，我已经分享过写出[快速过滤查询](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text)、几秒钟过滤 TB 级数据的全部技巧，以及[如何转义特殊字符](https://grafana.com/blog/2021/01/05/how-to-escape-special-characters-with-lokis-logql/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text)。

这篇博客要讲的是：如何用 Loki 的指标查询（metric query）按时间聚合日志数据。

![一条 LogQL 指标查询的求值顺序：label matcher 选流 → line filter 逐行筛 → parser 抽 label → unwrap 把某个 label 当样本值 → 在 \[1m\] 窗口上做区间聚合。](/images/posts/grafana/574-how-to-use-logql-range-aggregations-in-loki/01-metric-query.svg)

## 现有的聚合操作

在 Loki 里，聚合操作有两类。

第一类把日志条目作为一个整体来计算值。支持的操作函数有：

- `rate(log-range)`：计算每秒的条目数
- `count_over_time(log-range)`：统计给定区间内每条日志流的条目数
- `bytes_rate(log-range)`：计算每条流每秒的字节数
- `bytes_over_time(log-range)`：统计给定区间内每条日志流占用的字节数

示例：

```
sum by (host) (rate({job="mysql"} |= "error" != "timeout" | json | duration > 10s [1m]))
```

第二类是解包区间（unwrapped range），它用抽取出来的 label 作为样本值，而不是用日志行本身。

不过，要在聚合中选择使用哪个 label，日志查询必须以 [unwrap 表达式](https://grafana.com/docs/loki/latest/logql/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text#range-vector-aggregation)结尾，并且**可选地**再加一个 label filter 表达式来丢弃错误。

支持对解包区间进行运算的函数有：

- `rate(unwrapped-range)`：计算指定区间内所有值的每秒速率
- `sum_over_time(unwrapped-range)`：指定区间内所有值之和
- `avg_over_time(unwrapped-range)`：指定区间内所有点的平均值
- `max_over_time(unwrapped-range)`：指定区间内所有点的最大值
- `min_over_time(unwrapped-range)`：指定区间内所有点的最小值
- `stdvar_over_time(unwrapped-range)`：指定区间内数值的总体方差
- `stddev_over_time(unwrapped-range)`：指定区间内数值的总体标准差
- `quantile_over_time(scalar,unwrapped-range)`：指定区间内数值的 φ 分位数（0 ≤ φ ≤ 1）

示例：

```
quantile_over_time(0.99,
  {cluster="ops-tools1",container="ingress-nginx"}
    | json
    | __error__ = ""
    | unwrap request_time [1m])) by (path)
```

需要说明的是，这里的 `quantile_over_time` 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text) 里的一样，**不是**估算。区间内的所有值都会被排序，然后精确算出第 99 百分位。

解包表达式的 `rate` 是新增的、也非常有用。比如你每次记录抓取到的字节数，就可以用 `rate` 得到系统的吞吐量。

## 关于分组

与 Prometheus **不同**，上面这些区间操作中有几个允许你在没有向量运算的情况下直接分组。它们是：`avg_over_time`、`max_over_time`、`min_over_time`、`stdvar_over_time`、`stddev_over_time`、`quantile_over_time`。

这在按特定维度聚合数据时非常好用，换成别的方式根本做不到。

比如你想按 cluster 求平均延迟，可以这样写：

```
avg_over_time({container="ingress-nginx",service="hosted-grafana"} | json | unwrap response_latency_seconds | __error__=""[1m]) by (cluster)
```

至于其他操作，你完全可以像用 Prometheus 那样，直接用 `sum by (..) (` 这样的向量操作，在区间聚合之后再削减 label 维度。

例如，按状态码对请求速率分组：

```
sum by (response_status) (
rate({container="ingress-nginx",service="hosted-grafana”} | json | __error__=""[1m])
)
```

你可能也注意到了：抽取出来的 label 可以用来分组，通过解析日志数据把新维度带进指标查询，威力很大。

用 `logfmt` 和 `json` 解析器构建指标查询时，**务必**加上分组，因为这是削减结果序列的唯一办法——而这两个解析器可能隐式地抽出成吨的 label。

![分组的两种写法：Prometheus 式必须先做向量运算再分组，Loki 的 avg/max/min/stddev/quantile_over_time 可以直接在区间聚合上 by (...)。](/images/posts/grafana/574-how-to-use-logql-range-aggregations-in-loki/02-grouping-compare.svg)

---

## 结论

区间向量操作非常适合统计日志量；但当它和 LogQL 解析器、解包表达式组合起来时，就能从日志里提炼出一整套全新的指标，让你不改一行代码也能获得对系统的可见性。

我们还没有详细讲过 LogQL 解析器和解包表达式，但你绝对应该去翻[文档](https://grafana.com/docs/loki/latest/logql/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text)，了解如何抽取新的 label 并在指标查询里使用它们。

> 💡 **译注**：为什么 Loki 能在区间聚合上直接分组，Prometheus 不行？根源在数据模型：Prometheus 的一条 series 由 label 唯一确定，区间函数必须在「同一 series 的时间序列」上求值，所以分组只能发生在向量运算这一层；而 LogQL 的 unwrap 把日志行的某个字段拉成了样本值，这个动作本身就发生在选流之后，Loki 天然知道每个样本属于哪条流、带哪些 label，于是可以在取出样本的同时按 label 归组。反过来说，这也意味着「忘记分组」在 Loki 里比在 Prometheus 里更危险：`| json` 可能一次解析出几十个 label，每个 label 组合都是一条新 series，没加 `by (...)` 就直接把基数顶穿。

如果你想试试 Loki，可以[自己安装](https://grafana.com/docs/loki/latest/installation/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text)，也可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-use-logql-range-aggregations-in-loki&plcmt=in-text) 上几分钟内跑起来。我们刚刚发布了新的 Grafana Cloud 免费版与付费版，覆盖各种使用场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **两类聚合的分界线是「样本值从哪来」**：整行计数用第一类，字段数值用第二类，后者必须以 `| unwrap` 收尾。
- **`quantile_over_time` 是精确分位**：它排序后取值，不是 t-digest 之类的近似算法，因此在大区间上更贵，但结果可以直接用于 SLO 判定。
- **分组方式要按函数选**：`avg/max/min/stdvar/stddev/quantile_over_time` 可以直接 `by (...)`，`rate` 这类还是要外面套 `sum by (...)`。
- **解析器 + 分组是必须成对出现的**：`json` / `logfmt` 隐式抽出的每个 label 都会乘出新的 series，忘了分组就是给 Loki 制造基数灾难。
- **不改代码就能拿到新指标**：这是这套能力真正的价值——日志里已经有的字段，通过 unwrap 立刻变成延迟、吞吐、错误率这类可直接告警的数值。
- 一句话：区间聚合把「日志」从只能被搜索的文本，变成了可以被计算的样本流。
