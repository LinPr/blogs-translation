# Grafana Cloud synthetic monitoring 中用户最常问的 5 类告警

> 原文标题：Top 5 user-requested synthetic monitoring alerts in Grafana Cloud
> 原文链接：https://grafana.com/blog/top-5-user-requested-synthetic-monitoring-alerts-in-grafana-cloud/
> 发布日期：2022-01-12

---

## 核心要点

- Grafana Cloud synthetic monitoring 已内置基于 `probe_all_success_sum` 的预置告警：用 recording rule 关联 `sm_check_info` 取出 `alert_sensitivity` 标签，再按灵敏度生成多条告警规则。
- 用户最常问的五类指标是：可用性（uptime）、可达率（reachability）、平均延迟（average latency）、错误率（error rate）、按探针拆分的错误率。
- 所有表达式统一用 `[10m]` 窗口举例，时间窗口可自行替换；`sum_over_time` / `count_over_time` 与 `delta` / `rate` 的差别决定了告警是「瞬时全挂」还是「窗口内比例」。
- 每个表达式都提供 0–1（或秒）与 0–100（或毫秒）两种量纲写法，阈值可以直接写 0.9 或 90、0.5 或 500，避免单位换算错误。
- 告警规则必须把表达式与条件（如 `> 10`）组合，`for: 5m` 让表达式先进入 pending 状态 5 分钟，持续为真才转为 firing。

## 导读

这篇是写给已经用上 Grafana Cloud synthetic monitoring、但不确定「告警表达式该怎么写」的用户的实用手册。作者先说明预置告警背后的 recording rule 机制，然后针对五个高频需求逐个给出 PromQL 表达式：可用性、可达率、平均延迟、错误率、按探针拆分的错误率。每个表达式都同时给出两种量纲版本和对应的告警示例，你几乎可以直接抄进自己的规则里。最后一部分解释告警规则的结构（`alert` / `expr` / `for` / `annotations`）以及如何用 Grafana Explore 验证阈值。

---

我们经常收到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 用户的提问，希望得到一些指导：如何针对 [synthetic monitoring](https://grafana.com/blog/2021/01/27/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/?pg=top-5-user-requested-synthetic-monitoring-alerts-in-grafana-cloud&plcmt=in-text) 的指标写出更好的告警，并在 synthetic monitoring 检测到问题时收到通知。

Grafana Cloud synthetic monitoring 已经自带一条预置告警。这条预置告警针对 *probe_all_success_sum* 指标，并利用告警灵敏度（alert sensitivity）配置生成多条 Grafana Cloud 告警规则。细节请参阅 [synthetic monitoring 告警文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/synthetic-monitoring-alerting/?pg=top-5-user-requested-synthetic-monitoring-alerts-in-grafana-cloud&plcmt=in-text)。

这条预置告警会针对 *probe_all_success_sum* 使用一条 recording rule，并与 *sm_check_info* 做关联，从而取出 *alert_sensitivity* 标签。接着我们用这条 [recording rule](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) 配合用户自定义的阈值，生成告警规则。

这些告警表达式随后可以用来构建告警规则。更多细节请参阅 [Prometheus 文档](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/#defining-alerting-rules)。

> 💡 **译注**：为什么要先做一层 recording rule？因为 `probe_all_success_sum` 这类指标本身不带「这个探针有多敏感」的信息，而灵敏度是配置在 check 上的。通过 recording rule 把 `sm_check_info` 里的 `alert_sensitivity` 标签 join 进来，同一条指标就能被不同阈值的告警规则复用——否则你得为每个 check 手写一份规则，check 一多就无法维护。

## 告警表达式

我们用 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 表达式取数据、做缩放或用 PromQL 函数做计算。

以下是 Grafana Cloud 用户最常求助的五类表达式：

1. **可用性（Uptime）** —— 目标处于 up 状态的时间占比。
2. **可达率（Reachability）** —— 所有检查中成功的百分比。
3. **平均延迟** —— 所有检查的响应时间平均值。
4. **错误率** —— 错误占比总共是多少？
5. **按探针拆分的错误率** —— 观测该目标的每个探针，各自的错误百分比是多少？

下面我们为这些最常被问到的 synthetic monitoring 指标，编写 Grafana Cloud 告警（[Alertmanager](https://grafana.com/docs/grafana/latest/alerting/unified-alerting/fundamentals/alertmanager/?pg=blog&plcmt=in-text)）表达式。

示例中我们统一使用十分钟 `[10m]` 的时间窗口，你可以换成任意时长。

### 1. 可用性（Uptime）

当目标宕机（即所有探针的检查都失败）时，这条告警会触发。

**表达式：**

```
sum_over_time(
  (
    ceil(
    sum by (instance, job) (idelta(probe_all_success_sum{}[10m]))
    /
    sum by (instance, job) (idelta(probe_all_success_count{}[10m]))
    )
  )[10m:]
)
/
count_over_time(
  (
    sum by (instance, job) (idelta(probe_all_success_count{}[10m]))
  )[10m:]
)
```

当这个表达式不等于 1（`!=1`）时，说明目标已经宕机，没有任何探针能访问到它。

只要有至少一个探针能访问并成功检查目标（即检查本身必须通过），这条告警就不会触发。

你可以把一个 check 配置成对所有探针都 100% 失败，用来测试这个表达式。做法是：使用一个会重定向的目标，并把 check 配置为不跟随重定向，这样所有探针都会 100% 失败；或者直接使用一个不存在的目标。

**告警示例：** *当目标宕机或所有探针都不可达时告警*

```
sum_over_time(
  (
    ceil(
    sum by (instance, job) (idelta(probe_all_success_sum{}[10m]))
    /
    sum by (instance, job) (idelta(probe_all_success_count{}[10m]))
    )
  )[10m:]
)
/
count_over_time(
  (
    sum by (instance, job) (idelta(probe_all_success_count{}[10m]))
  )[10m:]
) != 1
```

### 2. 可达率（Reachability）

可达率是指在该时间段内所有检查中成功的百分比。

根据你如何定义告警阈值，这里有两种可用的告警表达式。

**表达式 1：**

```
sum by (instance, job) (delta(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (delta(probe_all_success_count{}[10m]))
```

该表达式返回 0–1 范围内的可达率，其中 1 表示 100% 可达。当你想在可达率跌到 90% 时告警，阈值就用 0.9。

**告警示例：** *当可达率低于 90% 时告警*

```
sum by (instance, job) (delta(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (delta(probe_all_success_count{}[10m])) < 0.9
```

**表达式 2：**

```
100 * (sum by (instance, job) (delta(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (delta(probe_all_success_count{}[10m])))
```

该表达式返回 0–100 范围内的可达率。这里我们通过乘以 100 对指标做了缩放，因此可以直接用百分比数字作阈值。

**告警示例：** *当可达率低于 90% 时告警*

```
100 * (sum by (instance, job) (delta(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (delta(probe_all_success_count{}[10m]))) < 90
```

### 3. 平均延迟

**表达式 1：**

```
sum by (instance, job) (rate(probe_all_duration_seconds_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_duration_seconds_count{}[10m]))
```

该表达式返回以秒为单位的延迟，所以告警阈值需要用秒或其小数形式来定义。

**告警示例：** *当延迟超过 1 秒时告警*

```
sum by (instance, job) (rate(probe_all_duration_seconds_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_duration_seconds_count{}[10m])) > 1
```

**告警示例：** *当延迟超过 500 毫秒时告警*

```
sum by (instance, job) (rate(probe_all_duration_seconds_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_duration_seconds_count{}[10m])) > 0.5
```

**表达式 2：**

```
1000 * (sum by (instance, job) (rate(probe_all_duration_seconds_sum{}[10m]))
/
sum by (instance, job)(rate(probe_all_duration_seconds_count{}[10m])))
```

该表达式返回以毫秒为单位的延迟，因此可以直接用毫秒作告警阈值。这里我们把同一个表达式乘以 1000，得到毫秒结果。

**告警示例：** *当延迟超过 500 毫秒时告警*

```
1000 * (sum by (instance, job) (rate(probe_all_duration_seconds_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_duration_seconds_count{}[10m]))) > 500
```

### 4. 错误率

**表达式 1：**

```
1 - (
sum by (instance, job) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_success_count{}[10m]))
)
```

该表达式返回 0–1 范围内的错误率。做告警时，需要在 0–1 范围内定义阈值。

**告警示例：** *当错误率超过 10% 时告警*

```
1 - (
sum by (instance, job) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_success_count{}[10m]))
) > 0.1
```

**表达式 2：**

```
100 * (1 - (
sum by (instance, job) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_success_count{}[10m]))
))
```

该告警表达式乘以了 100。此时错误率位于 0–100 范围，可以直接用百分比作告警阈值。

**告警示例：** *当错误率超过 10% 时告警*

```
100 * (1 - (
sum by (instance, job) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job) (rate(probe_all_success_count{}[10m]))
)) > 10
```

### 5. 按探针拆分的错误率

按探针拆分的错误率与错误率相同，只是我们在 `sum by` 中加上了 `probe`，用来拆分数据、为每个探针各得一个指标。

**表达式 1：**

```
1 - (
sum by (instance, job, probe) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job, probe) (rate(probe_all_success_count{}[10m]))
)
```

该表达式返回 0–1 范围内的错误率，并且是每个探针各自的错误率。做告警时，需要在 0–1 范围内定义阈值。

**告警示例：** *当某个探针的错误率超过 50% 时告警*

```
1 - (
sum by (instance, job, probe) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job, probe) (rate(probe_all_success_count{}[10m]))
) > 0.5
```

**表达式 2：**

```
100 * (1 - (
sum by (instance, job, probe) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job, probe) (rate(probe_all_success_count{}[10m]))
))
```

该告警表达式乘以了 100。此时每个探针的错误率位于 0–100 范围，可以直接用百分比作告警阈值。

**告警示例：** *当某个探针的错误率超过 50% 时告警*

```
100 * (1 - (
sum by (instance, job, probe) (rate(probe_all_success_sum{}[10m]))
/
sum by (instance, job, probe) (rate(probe_all_success_count{}[10m]))
)) > 50
```

## 告警规则

要构建一条告警，我们需要在表达式中加上条件。当条件求值为真（即返回数据）时，告警就被认为处于 active 状态。

**告警规则示例：**

```
alert: SMHighErrorRateAbove10Per
expr: 100 * (1 - (sum by (instance, job) (rate(probe_all_success_sum{}[10m]))/sum by (instance, job) (rate(probe_all_success_count{}[10m])))) > 10
for: 5m
annotations:
  summary: "High error rates on SM check on {{ $labels.instance }} and {{ $labels.job }}"
  description: "SM Check {{ $labels.instance }} and {{ $labels.job }} has error rates above 10%"
```

在这个告警规则示例中，当任意 check 在最近 10 分钟内跨所有探针的错误率超过 10% 时，我们就告警。

`alert: SMHighErrorRateAbove10Per` 是告警名称。

`expr: 100 * (1 - (sum by (instance, job) (rate(probe_all_success_sum{}[10m]))/sum by (instance, job) (rate(probe_all_success_count{}[10m]))))` 是我们的 PromQL 表达式（不含条件/阈值）。

`expr: 100 * (1 - (sum by (instance, job) (rate(probe_all_success_sum{}[10m]))/sum by (instance, job) (rate(probe_all_success_count{}[10m])))) > 10` 是带条件/阈值（此处是 *> 10*）的 PromQL 表达式。一条告警规则必须是带条件的表达式。

你可以把这个表达式拿到 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=in-text) 里查询。如果加上条件后能返回数据，就说明该告警会触发。你可以借此测试告警表达式并调整阈值。

`for: 5m` 定义表达式求值为真（即返回数据）之后需要等待的时长。在此例中，表达式必须持续为真至少 5 分钟，告警才会触发。告警会先在 pending 状态等待 5 分钟，之后才转为 firing 状态。

下图是这条规则在时间上的状态流转：

![告警规则求值状态流转：表达式加上阈值条件后首次为真进入 pending，`for: 5m` 内持续为真才转为 firing；期间条件不再成立则退回 inactive，避免抖动直接触发通知。](/images/posts/grafana/832-top-5-user-requested-synthetic-monitoring-alerts-in-grafana-cloud/01-alert-states.svg)

`annotations:` 这一段可用来定义附加信息，例如告警描述、runbook 链接或仪表盘链接。你可以在这里使用模板来展示告警标签或其他细节。

**提示：** 可以查看 Prometheus 的 `ALERTS{}` 时间序列，了解哪些告警处于 active 状态（pending 或 firing）。

如果想了解更多，可以看看我们在 GrafanaCONline 2021 上关于 [Grafana Cloud 中 synthetic monitoring](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=blog&plcmt=in-text) 的场次。

*还没有 Grafana Cloud 账号？[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，体验我们慷慨的永久免费额度和适配各种用例的方案。*

---

## 总结

- **预置告警不是黑盒**：它由一条 `probe_all_success_sum` 的 recording rule 加 `sm_check_info` 标签 join 组成，理解这一层你才能写出同样可维护的自定义规则。
- **窗口函数决定告警语义**：可用性用 `sum_over_time` / `count_over_time` 包住 `idelta`，回答的是「窗口内有多少比例的时刻完全不可达」；可达率、错误率用 `delta` / `rate`，回答的是「窗口内的整体比例」。搞混这两类，告警会要么过于迟钝、要么疯狂抖动。
- **量纲统一比表达式本身更容易出错**：每个表达式都有 0–1 / 秒 与 0–100 / 毫秒 两个版本，选定一种并在所有规则里保持一致，比事后排查「阈值 0.5 到底是 50% 还是 500ms」便宜得多。
- **超时判定依赖 `for`**：告警需要「表达式 + 条件」才算完整规则，`for: 5m` 把瞬时抖动过滤成持续故障；调参时先在 Explore 里跑表达式看返回，再决定阈值和 `for`。
- **按探针拆分是定位手段**：加上 `probe` 维度后，你能区分「全局服务故障」与「某个探针所在区域网络问题」，这是单一聚合错误率无法提供的信息。
