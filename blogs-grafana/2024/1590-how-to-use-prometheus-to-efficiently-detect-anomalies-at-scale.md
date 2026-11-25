# 如何用 Prometheus 高效地在大规模场景下做异常检测

> 原文标题：How to use Prometheus to efficiently detect anomalies at scale
> 原文链接：https://grafana.com/blog/how-to-use-prometheus-to-efficiently-detect-anomalies-at-scale/
> 发布日期：2024-10-04

---


## 核心要点

- 举例来说，如果你有每 24 小时发生一次的事情，可能会遇到边界开始收缩或扩张的奇怪模式；或者是夏令时切换，导致固有模式随之位移
- 这类事情我们通常用 24 小时，但这里选了 26，给用户多留些余量
- 例如，如果你有个每秒 10 个请求的指标，加 5 个请求就是很大的跃升；但把同样的数字加到每秒 1,000 个请求的指标上，大概微不足道
- 你也可以在这里下载幻灯片（2.8 MB）
- 典型乘数是 2 或 3，取决于用例，我们发现 2 在这里最合适

## 导读

举例来说，如果你有每 24 小时发生一次的事情，可能会遇到边界开始收缩或扩张的奇怪模式；或者是夏令时切换，导致固有模式随之位移；这类事情我们通常用 24 小时，但这里选了 26，给用户多留些余量；例如，如果你有个每秒 10 个请求的指标，加 5 个请求就是很大的跃升；但把同样的数字加到每秒 1,000 个请求的指标上，大概微不足道。全文分 4 个小节展开。

---

排查事故时，上下文就是一切。

假设你在值班，半夜被叫醒。你打开告警，它把你带到一个仪表盘，你认出某种延迟模式。但这个尖峰在一天中的这个时段算正常吗？它真的相关吗？接下来你就会发现自己在扩大时间窗口、检查其他相关指标，一边试图弄清到底发生了什么。

这并不是说你找不到答案。但在这些场景里时间至关重要，能随手拿到上下文，可能就是「快速解决」和「在事故兔子洞里越钻越深」的区别。

为解决这个问题，Grafana Labs 开发了一个完全基于 PromQL 的异常检测框架。到目前为止它对我们非常好用——既用于我们内部的调试，也作为 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/automatic-baseline/?pg=how-to-use-prometheus-to-efficiently-detect-anomalies-at-scale&plcmt=in-text) 的一部分对外提供——现在我们很高兴把它分享给你！

本文基于[我们最近在 PromCon 的演讲](https://www.youtube.com/watch?v=BTAba-Vq3xE)，会带你过一遍我们是如何开发这个[可靠、开源的框架](https://github.com/grafana/promql-anomaly-detection)的，以及你今天如何开始使用它。

## 我们是如何着手构建异常检测框架的

做异常检测有多种方式，但我们需要框架遵循以下原则：

- **不引入外部系统。** 它必须与 Prometheus 兼容才能配合 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=how-to-use-prometheus-to-efficiently-detect-anomalies-at-scale&plcmt=in-text) 工作。虽然可以用外部工具从 Prometheus 取数再写回，但我们希望仅靠 Prometheus 内建能力就能跑起来，这样任何人都能用，无需外部依赖。
- **在大规模下性能良好。** 我们所有指标数据都存在 Mimir 中，还有为 Grafana Cloud 用户提供的多租户实例，因此框架必须在很高的规模下运转。
- **不搞魔法。** 它必须是我们能互相解释、也能给其他同事解释清楚的东西，还必须是我们可以放心信任的东西。

这些是我们的约束，但我们认为这种做法会打动比 Grafana Labs 更广泛的受众。事实上，这个框架可以配合任何 Prometheus 兼容的指标后端工作。

## 建立基线：第一次尝试

我们从几乎所有人做异常检测都会用的同一个公式开始（基于 [z-score 公式](https://www.statisticshowto.com/probability-and-statistics/z-score/)）：

基线 = 平均值 ± 标准差 \* 乘数

这个公式如此流行，是因为它帮助建立一条中线——通常是跟随你趋势的移动平均——并定义行为的上下边界，从而把边界之外的一切视为异常。

为了实现它，我们用了 Prometheus 的 [recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)。下面简要看我们如何定义每个组成部分。

### 平均值

时间窗口的选择是这里最大的抉择，因为你的中线滞后于指标的程度、与必须施加的平滑程度之间存在权衡。

我们发现一小时是最佳取值，因为系统是针对短期异常检测（小时间窗内的大幅偏离）调优的。以下是我们如何应用这条 recording rule：

```
- record: avg_1h
  expr: avg_over_time(metric[1h])
```

### 标准差

Prometheus 有 `std_over_time` 函数。我们在这里选了更大的时间窗口，以便纳入尽可能多的信息，做出真正能适应指标波动的边界：

```
- record: stddev_26h
  expr: stddev_over_time(metric[26h])
```

这类事情我们通常用 24 小时，但这里选了 26，给用户多留些余量。举例来说，如果你有每 24 小时发生一次的事情，可能会遇到边界开始收缩或扩张的奇怪模式；或者是夏令时切换，导致固有模式随之位移。多出的两小时给我们缓冲，从而得到更准确的预测。

### 乘数与最终公式

乘数是调优参数的一部分：数值越大边界越宽、敏感度越低；数值越小则越敏感。典型乘数是 2 或 3，取决于用例，我们发现 2 在这里最合适。

```
- record: stddev_multiplier
  expr: 2
```

合起来，我们把最初的公式表达成这条 recording rule：

```
- record: upper_band_st
  expr: avg_1h + stddev_26h * on() group_left stddev_multiplier
```

> **说明：** 在 Prometheus 中做乘法时，它会尝试匹配左右两侧的 label。这里我们用 `group_left` 告诉 Prometheus 忽略 label，因为等式右侧没有 label。

上图就是我们第一次构建这个框架的结果。看起来相当不错：出现了一个尖峰，正如绿色阴影区域所示，我们检测到了异常，而边界（灰色区域）已经扩张，以适应数据中增大的波动性。

我们对这次初步尝试很满意，但在生产中使用这个框架时遇到了几个问题。

## 克服挑战

接下来我们逐一走过这些问题是如何被解决的。

### 极端离群值

由于标准差公式会对差值平方，它的增长速度可能远快于平均值。结果是极端尖峰会让你的边界迅速扩张，你就不再能检测到异常了，这基本上让系统失效。

我们需要控制边界扩张的速率，因此加入了一个平滑函数，在边界敏感度与误报之间做权衡。我们用这些 recording rules 实现：

```
- record: stddev_1h
  expr: stddev_over_time(metric[1h])

- record: stddev_st
  expr: avg_over_time (stddev_1h[26h])
```

### 敏感度偏低

平滑函数做了我们想要的事，但也造成了某种过度校正。边界变得太窄、不够敏感，由于边界无法涵盖正常波动，可能导致大量误报。

这同样归结到标准差。当你有一段稳定期、标准差接近零时，边界扩张得不够快。你最终会得到把高波动期与低波动期混在一起的淡化数据集，因此我们把这些低波动期过滤掉：

```
- record: stddev_1h:filtered
  expr: |
   stddev_over_time(metric[1h])
   > ?????
```

给这条 recording rule 最后一行定出阈值有点挑战。我们希望框架对任何指标都适用，但不同指标的量级不同。例如，如果你有个每秒 10 个请求的指标，加 5 个请求就是很大的跃升；但把同样的数字加到每秒 1,000 个请求的指标上，大概微不足道。为了让阈值自适应，我们用了一个统计概念——[变异系数](https://en.wikipedia.org/wiki/Coefficient_of_variation)：

```
- record: threshold_by_covar
  expr: 0.5

- record: stddev_1h:filtered
  expr: |
   stddev_over_time(metric[1h])
   > avg_1h * on() group_left threshold_by_covar
```

结果是在敏感度与平滑度之间取得了良好的折中。

### 不连续

过滤低波动期带来了另一个挑战：长时间的性能稳定窗口会基本上把一切都过滤掉。

为解决这个问题，我们引入了一条新的边界来补充刚定义的那条。它基于平均值，目的是定义我们愿意接受的最小宽度：

```
- record: margin_multiplier
  expr: 2

- record: margin_upper_band
  expr: avg_1h + avg_1h * on() group_left margin_multiplier
```

这创造出一条定义明确得多的边界，帮助设定上下边距的最小值。然后我们把两条边界合并：

```
- record: upper_band
  expr: |
   max(
     margin_upper_band or
     upper_band_st
   )
```

合并这些边界后的结果如下图所示。

### 长期周期性模式

我们必须考虑的最后一种场景是季节性，例如 cron job，或每周同一时间发生的任何尖峰。用下面这条 recording rule 修复相对容易——它用与我们之前相同的公式，但时间窗口更小：

```
- record: upper_band_lt
  expr: |
    avg_1h offset 23h30m
    + stddev_1h offset 23h30m * on() group_left stddev_multiplier
```

这条规则回看过去的行为来预测未来的行为，在尖峰到来之前就扩张边界。这是个简单的方案，但我们发现它在实践中效果很好。

下图把上述三段逻辑串起来示意：

```
           原始 metric
                │
      ┌─────────┴──────────┐
      ▼                    ▼
 ┌──────────┐        ┌──────────────────┐
 │ avg_1h   │        │ stddev_1h        │
 │ 1h 均值  │        │ → 过滤低波动期    │
 └────┬─────┘        │ → avg_over_time  │
      │              │   26h 平滑        │
      │              └────────┬─────────┘
      │                       ▼
      │              ┌──────────────────┐
      │              │ upper_band_st    │
      │              │ avg + 2*stddev   │
      │              └────────┬─────────┘
      ├──────────────┐        │
      ▼              ▼        │
 ┌────────────┐ ┌──────────┐  │
 │margin_upper│ │upper_band│  │
 │_band       │ │_lt       │  │
 │(最小宽度)  │ │(offset   │  │
 └─────┬──────┘ │ 23h30m)  │  │
       │        └────┬─────┘  │
       └────────┬────┴────────┘
                ▼
        ┌───────────────┐
        │ max(...) 取上界│
        └───────┬───────┘
                ▼
          最终 upper_band
```

合起来，我们现在定义了三条边界：

```
- record: upper_band
  expr: |
   max(
     margin_upper_band or
     upper_band_st
     upper_band_lt
   )
```

最终得到的图看起来就像上图那样。

## 你如何在自己的系统中使用这个框架

我们刚描述的这些规则，构成了一个[适用于任何指标的可复用框架](https://github.com/grafana/promql-anomaly-detection)的积木。你只需把 recording rules 与 alerting rules 加到自己的 Prometheus 实例，然后给指标打上标签：

```
- record: anomaly:request:rate5m
  expr: sum(rate(duration_milliseconds_count[5m])) by (job)
  labels:
    anomaly_name: "otel_demo_requests”
    anomaly_type: ”requests”
```

你需要把 `anomaly_name` 换成你的指标的唯一标识。你也可以从四种默认类型中挑选：`request`、`latency`、`errors` 与 `resource`。

想自己试一试，请前往 [GitHub 仓库](https://github.com/grafana/promql-anomaly-detection)，你能在那里找到所需的一切，包括 recording rules 与 alerting rules、仪表盘以及更多用法示例。你也可以在[演示环境](https://github.com/grafana/promql-anomaly-detection/tree/main/demo)里试用，那里已经全部配好了。

我们很期待看到大家怎么用它，也非常希望听到如何改进或增加你所需功能的反馈。请在 Grafana 社区 Slack 的 [#promql-anomaly-detection 频道](https://grafana.slack.com/archives/C07L168PJR5)联系我们，或在仓库里提 issue 与 PR。

如果你想进一步了解本文讨论的话题，请查看[我们在 YouTube 上的完整 PromCon 演讲](https://www.youtube.com/watch?v=BTAba-Vq3xE)。你也可以在这里下载幻灯片（2.8 MB）。

### 接下来往哪走

异常检测可以提供很好的上下文，但异常本身并不足以作为「出问题了」的强信号。因此，让数据变得可行动的下一步，是把这套框架接到你在根因分析工作流中早已建立的、基于 SLO 的告警上。

例如，你可以把这些告警链接到一个可视化工具，比如 [Grafana Cloud Asserts](https://grafana.com/products/cloud/asserts/?pg=how-to-use-prometheus-to-efficiently-detect-anomalies-at-scale&plcmt=in-text)，它会展示你系统中的所有异常。为说明这一点，我们简要看看在 Grafana Cloud 中我们是怎么做的。

如上图所示，告警触发时，我们能够对系统做追踪，理解相互依赖关系以及告警上下游的流动情况，这即时为排查补上了上下文、加速了定位。

> 💡 **译注**：这套方案的关键取舍值得记住——它全部用 recording rule 实现，好处是零外部依赖、可直接在 Mimir 上跑；代价是每条规则都要预先物化时间序列，指标基数大时 recording rule 本身会产生可观的开销。另外，`offset 23h30m` 这类写法假设了周期性稳定，遇到节假日、大促等异常日程仍需人工兜底。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等最简单的方式。我们提供慷慨的永久免费额度，以及适合各种用例的方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 举例来说，如果你有每 24 小时发生一次的事情，可能会遇到边界开始收缩或扩张的奇怪模式；或者是夏令时切换，导致固有模式随之位移
- 这类事情我们通常用 24 小时，但这里选了 26，给用户多留些余量
- 例如，如果你有个每秒 10 个请求的指标，加 5 个请求就是很大的跃升；但把同样的数字加到每秒 1,000 个请求的指标上，大概微不足道

**行文脉络**

- 我们是如何着手构建异常检测框架的
- 建立基线：第一次尝试
- 克服挑战
- 你如何在自己的系统中使用这个框架

*（本段由正文结构与核心要点自动整理。）*
