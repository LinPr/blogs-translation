# Grafana Cloud Synthetic Monitoring 指标告警的最佳实践

> 原文标题：Best practices for alerting on Synthetic Monitoring metrics in Grafana Cloud
> 原文链接：https://grafana.com/blog/best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud/
> 发布日期：2022-03-11

---

## 核心要点

- 全球探针已覆盖 22 个位置，并支持 private probe；但**告警不应绑定单个探针**，每个 check 至少用 3 个以上探针，否则单探针的网络抖动会直接变成误报。
- 需要同一指标配多个阈值时先建 recording rule，避免在每条告警规则里重复写完整表达式；recording rule 生成的指标会计入 active series 计费，用 `sum by` 只保留告警要用的标签以控制 cardinality。
- 低频 check（如 120 秒一次）上把 range 设得太短，会因数据缺失或延迟产生误报，range 必须与 check 频率匹配。
- 不要直接对 gauge（如 `probe_success`）告警：gauge 抖动会把 `for` 计时重置，告警永远不会 firing；必须用时改写成 `sum_over_time` / `avg_over_time`。
- 用 `for` 子句过滤瞬时故障，用 Grafana Explore 配合 `ALERTS{}` 序列回放验证表达式，能在规则上线前发现大部分误报。

## 导读

从「外向内」看应用，是 synthetic monitoring 存在的理由；但在它之上配告警，有一批 Prometheus 通用最佳实践之外的特殊坑。这篇文章把 Grafana Labs 与客户磨合中积累的经验整理成四组：recording rule 怎么用、告警表达式怎么写、探针维度为什么不能单独告警、表达式上线前怎么验证。每条都给出可直接照做的规则，其中「3 个以上探针」「range 匹配 check 频率」「不要直接对 gauge 告警」这三条踩坑率最高。读完你应该能为自己的 check 写出一组既不漏报也不天天误报的规则。

---

有没有想过你的应用从「外部」看起来是什么样子？[synthetic monitoring](https://grafana.com/blog/2020/10/05/intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text) 能从客户视角给你的应用一个全局视图，通过模拟用户体验来观察系统和应用的表现。

实现这一点的一个工具是 [Synthetic Monitoring 应用](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=blog&plcmt=body-txt)，它是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中提供的黑盒监控方案。你可以用 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 从世界各地监控你的服务。截至目前，我们在 [22 个位置都有探针](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/probes/?pg=blog&plcmt=body-txt)。我们也支持 [private probe](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/private-probes/?pg=blog&plcmt=body-txt)，让你可以从任意位置发起检查，包括在安全网络内部执行检查。

Synthetic Monitoring 的 check 会把数据发送到你的 Grafana Cloud 账号。（还没有 Grafana Cloud 账号？[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）之后你就可以像处理其他 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标一样，在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里对这些数据做查询、可视化和告警。

## Synthetic Monitoring 让告警更简单

在与客户合作的过程中，我们意识到有些痛点是 Synthetic Monitoring 指标告警所特有的。随着时间推移，我们积累了一些最佳实践，让配置 Synthetic Monitoring 告警这件事更容易、更有效。

我们也在产品上做了改动来简化指标告警。我们在 Synthetic Monitoring 应用的 Alerts 标签页下引入了一组预定义告警，只需点击一个按钮就能创建告警。更多内容请参阅我们的 [Synthetic Monitoring 告警文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/synthetic-monitoring-alerting/?pg=blog&plcmt=body-txt)。

虽然预定义告警覆盖的是一些最常见的场景，但它们未必满足所有用户。对于需要扩展告警的用户，我们还发布了一篇博客，介绍 [Grafana Cloud 中用户最常问的 5 类 synthetic monitoring 告警](https://grafana.com/blog/2022/01/11/top-5-user-requested-synthetic-monitoring-alerts-in-grafana-cloud/?pg=blog&plcmt=body-txt)，其中包含一些常用告警表达式，以及如何创建自定义告警的更多细节。

## Synthetic Monitoring 告警的最佳实践

下面是一份指南，用来改进你在 Grafana Cloud 的 Synthetic Monitoring 应用中的告警。

> 注意：Synthetic Monitoring 的指标就是 Prometheus 指标，因此本文列出的部分最佳实践同样适用于一般的 Prometheus 告警。

### Recording rule

- 当你希望针对同一个指标用不同阈值创建多条告警时，先创建一条 recording rule。recording rule 让告警更易管理，因为你不需要在每条告警规则里重复完整的查询表达式。
- 当同一个底层指标上挂了多条告警时，推荐使用 recording rule 来加快告警评估。
- recording rule 会生成指标，而这些指标会计入[用于计费的 active series](https://grafana.com/docs/grafana-cloud/fundamentals/active-series-and-dpm/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text#active-series?pg=blog&plcmt=body-txt)。为了避免 recording rule 产生[高 cardinality](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=blog&plcmt=body-txt)，请对告警中要用到的标签做 `sum by`，并把其余标签排除在 `sum by` 之外，从而丢弃它们。

### 告警表达式

- 不要在告警表达式里设置过短的 [range](https://prometheus.io/docs/prometheus/latest/querying/basics/#range-vector-selectors)。在低频 check（例如 *120 秒*）上使用短 range 做告警，会因数据缺失或迟到而产生误报。

  - 注意：[range](https://prometheus.io/docs/prometheus/latest/querying/basics/#range-vector-selectors) 定义了评估告警时回看的时间（*从现在往回看多久*）。请相应地调整告警表达式中的 range。
- 对延迟类指标告警时，我们推荐使用百分位数（percentile）。
- 在告警表达式中使用 `sum by ()` 来减少结果序列数，只对你想在告警中使用的标签做 sum。

  - 对 Synthetic Monitoring 告警，我们建议把 `Probe` 标签排除在 `sum by ()` 之外，不要针对单个探针告警。
- 在[告警规则](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/#defining-alerting-rules)中使用 `for` 子句，等待一段时间后告警才被视为 active。这有助于抑制抖动的告警，或那些因短暂、可自愈的故障（例如探针与目标之间路由异常导致的错误）而触发的告警。关于告警生命周期的详细解释，请参阅 [Prometheus: Understanding the delays on alerting](https://pracucci.com/prometheus-understanding-the-delays-on-alerting.html)。
- 不要直接对 gauge 指标告警（例如 `probe_success` 指标）。抖动的 gauge 会重置 `for` 的计时，导致告警**不会**触发。如果你确实必须这么做，请在告警规则中对指标使用 `sum_over_time` 或 `avg_over_time` 这类[查询函数](https://prometheus.io/docs/prometheus/latest/querying/functions/#aggregation_over_time)。更多内容请阅读 [Alerting on gauges in Prometheus 2.0](https://www.robustperception.io/alerting-on-gauges-in-prometheus-2-0)。

下面这条链路画出了从「探针发请求」到「通知发出去」之间，哪一步该放 recording rule、哪一步该放 `for`：

![Synthetic Monitoring 告警评估链路：探针周期性执行 check 并写入 Prometheus 指标；需要多阈值时用 recording rule 预聚合；告警规则在 `sum by` 之后配合 range 与 `for` 判定，最后交给 Alertmanager 去重路由。](/images/posts/grafana/875-best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud/01-alert-pipeline.svg)

> 💡 **译注**：为什么「短 range + 低频 check」必然误报？PromQL 的 range 是对区间内的样本求值，区间长度小于采集间隔时，区间内可能一个样本都没有，`rate()` / `avg_over_time()` 会返回空值或极小分母的结果，于是表达式一会儿有值一会儿没值，评估结果在「有数据」和「无数据」之间跳变。把 range 设成 check 间隔的 3–4 倍，才能保证每个评估点都看到足够样本。

### 针对探针告警

- 不推荐在探针级别告警。探针级别的告警可能因探针与目标之间的网络问题而产生误报。你可能会看到单个探针上间歇性报错，原因是探针到目标之间的网络有问题，而在互联网路由绕过问题网络之前，你会一直收到告警。
- 为了保证告警可靠，请在 check 中使用 **3 个或更多探针**。不推荐对只跑在单个探针上的 check 做告警。
- 我们建议不要在告警表达式里过滤单个探针。这会导致告警不可靠或频繁抖动。

### 测试告警表达式

- 用 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 测试告警表达式。这是快速回看历史数据、看看你的告警在哪些情况下本会触发的好办法。
- 你可以查看 `ALERTS{}` 这条 Prometheus 时间序列，了解哪些告警当前处于 active（pending 或 firing）状态，或者曾经处于 active 状态。

## 了解更多

希望这份指南能帮你为 Synthetic Monitoring 指标写出更好、更有效的告警，并避开那些会导致误报或告警抖动的常见陷阱。

如果你想进一步了解，可以看看我们的网络研讨会「[Introducing Synthetic Monitoring](https://grafana.com/go/webinar/introducing-synthetic-monitoring/?pg=blog&plcmt=body-txt)」，可按需免费观看。此外，下面还有一些值得一看的资源：

- [Synthetic Monitoring alerting | Synthetic Monitoring Docs](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/synthetic-monitoring-alerting/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text)
- [Grafana Cloud alerting | Grafana Cloud Docs](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text)
- [Defining alerting rules | Prometheus Docs](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/#defining-alerting-rules)
- [Recording rules | Prometheus Docs](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
- [PromQL Query functions](https://prometheus.io/docs/prometheus/latest/querying/functions/#functions)
- [PromQL Operators](https://prometheus.io/docs/prometheus/latest/querying/operators/#vector-matching)
- [Active series and DPM | Grafana Cloud Docs](https://grafana.com/docs/grafana-cloud/fundamentals/active-series-and-dpm/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text#active-series)

如果你对 Synthetic Monitoring 告警还有更多疑问，请查看 [Grafana Cloud 支持选项](https://grafana.com/docs/grafana-cloud/fundamentals/support/?pg=best-practices-for-alerting-on-synthetic-monitoring-metrics-in-grafana-cloud&plcmt=in-text)。

*如果你还没有使用 Grafana Cloud——开始上手可观测性最简便的方式——* *[立即注册，获取 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的 metrics、logs、traces 和用户，长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **隔离粒度决定误报率**：单个探针看到的是「这条网络路径」的可用性，不是「这个服务」的可用性。用 3 个以上探针并把 `Probe` 排除在 `sum by` 之外，是把「网络抖动」和「服务故障」区分开的最低成本做法。
- **recording rule 是成本与可维护性的平衡点**：它省掉重复表达式、加快评估，但产物照样计费。`sum by` 只保留告警用到的标签，是控制 cardinality 的关键动作。
- **range、`for`、check 频率三者必须一起设计**：range 要覆盖足够的样本点，`for` 要覆盖可自愈的抖动窗口，check 频率则决定了这两个值的下界。
- **gauge 是告警的陷阱**：`probe_success` 这类 0/1 值天然抖动，直接放 `for` 里更糟——抖动会重置计时。改成 `avg_over_time(probe_success[10m]) > 0.9` 这类聚合表达，语义也更接近「窗口内可用率」。
- **上线前用 Explore 回放**：把表达式贴在 Explore 里对着历史数据看一遍，必要时查 `ALERTS{}` 确认状态流转，比在规则里盲调阈值靠谱得多。
