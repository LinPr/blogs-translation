# 更强的异常检测与更快的根因分析：Grafana Cloud Application Observability 最新特性

> 原文标题：Improved anomaly detection and faster root cause analysis: the latest features in Grafana Cloud Application Observability
> 原文链接：https://grafana.com/blog/improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability/
> 发布日期：2024-06-14

---


## 核心要点

- 现在你可以用 group-by 特性按 k8s.cluster.name 等属性拆分面板，得到承载你工作负载的每个集群的 rate、errors 与 duration
- 1. 选择启用 Grafana Cloud 指标生成（如果尚未启用）
- 2. 用 OpenTelemetry 为应用做插桩
- 作为回应，去年我们推出了 Grafana Cloud Application Observability，一套有主见、开箱即用的方案，用于提升现代应用的可靠性
- 为了帮助回答这个问题，我们新增了时间区间对比（time frame comparison）

## 导读

近年来，「客户向我们所反馈的最大需求，是更容易理解他们的可观测性数据、把可观测性延伸到应用层，并获得更深入、更有上下文的analytics」，Grafana Labs CTO Tom Wilkie 在 ObservabilityCON 2023 上说道。（全文分 5 个小节展开。）

---

作为回应，去年我们推出了 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)，一套有主见、开箱即用的方案，用于提升现代应用的可靠性。Grafana Cloud 中的 Application Observability 原生支持 OpenTelemetry 与 Prometheus，帮助开发者与 SRE 无缝统一应用与基础设施洞察——这是加速异常检测与根因分析、缩短 MTTR、推进整体可观测性战略的关键能力。

自去年秋天我们[宣布 Application Observability 正式可用](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability&plcmt=in-text)以来，我们一直在努力开发新特性，进一步增强用户体验，让 Grafana Cloud 用户能更深入地洞察应用性能。

下面介绍在 Application Observability 中处理遥测信号的几种方式，它们可以改进异常检测，并帮助你更好地理解服务的行为。

*注：要查看 Application Observability 最新特性的演示，可以看下面的 YouTube 视频。*

## 用时间区间对比分析随时间的性能变化

处理数据时，尤其是随时间变化的数据，「我看到的是正常的，还是异常值？」这个问题总是萦绕心头。

为了帮助回答这个问题，我们新增了[时间区间对比（time frame comparison）](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/service/?pg=blog&plcmt=body-txt/#time-frame-comparison)。这是对 Application Observability 用户体验的增强，允许你在不同时间段之间比较某个服务的指标，例如今天对比昨天，或本月对比前几个月。

想象一下：你的电商业务正做大促，你想知道发往 `productcatalog` 服务的请求速率是否仍在合理范围内。在 Grafana 里做这件事，你得手动创建一个使用两个不同回看周期的面板。而在 Application Observability 中，你只需勾选对比复选框，就能看到一条由期望值构成的带状区域与当前值的对比。这样你就能确信服务仍在正常运转。

## 用自动基线识别异常

但等等——季节性怎么办？接着上面的例子，如果你做电商，最忙的月份很可能在下半年。为了考虑这种季节性、确保是同类比较，我们引入了[自动基线（automatic baselining）](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/automatic-baseline/?pg=blog&plcmt=body-txt)，在时间窗对比中用基线与当前时间段做比较。

自动基线使用标准差，帮你判断所看到的是正常模式，还是偏离了预期计算值，从而快速开始排查。

下图示意对比与基线的概念：

```
   请求速率
     │
     │        ╭─╮        ← 当前值（实线）
     │   ╭────╯ ╰──╮
     │  ╱           ╲
     │ ╱  ┌───────────────────────┐
     │╱   │  期望值区间（baseline │
     │    │  ± 标准差带）         │
     │    └───────────────────────┘
     └────────────────────────────────▶ 时间
                                          │
                          超出带宽 ⇒ 判为异常
```

> #### 应用可观测性正在上升
>
> 把应用性能纳入整体可观测性工作，是组织成熟度的标志——但根据 [2024 Grafana Labs 可观测性调研](https://grafana.com/observability-survey/?pg=improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability&plcmt=in-text)，只有 41% 的组织正在这么做。不过仍有 53% 表示这比去年更重要了。

## 用 group-by 与 filter-by 缩小问题维度

一旦你（通过告警或界面）发现了异常，下一步就是缩小到问题本身：有没有某个变量可以解释这个异常？

在 Grafana Cloud Application Observability 中，你可以探索不同属性及其取值如何影响应用性能。这些属性是应用原生的特征，例如它的部署坐标，或部门名称、地理位置这类领域特定属性。

假设你通过基线对比发现了异常，想分析原因。现在你可以用 [group-by 特性](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/group-filter/?pg=application-observability&plcmt=hero-btn-2/?pg=blog&plcmt=body-txt#group-by)按 `k8s.cluster.name` 等属性拆分面板，得到承载你工作负载的每个集群的 rate、errors 与 duration。这有助于你判断是否存在某个特定位置相对其他位置出现了性能下降。

找到离群点后，你可以用 [filter-by 特性](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/group-filter/?pg=application-observability&plcmt=hero-btn-2#filter-by)按属性取值控制哪些数据可见。例如，如果你按地理区域分组后发现错误只发生在 Europe 区域，就可以过滤数据，只可视化 Europe 地理区域。然后重复该步骤进一步切分数据、定位问题。

## 用上下文内跳转加快根因分析

在面板上看到某些模式时，你常常想继续深挖，对吧？现在在 Application Observability 中就可以了。借助 [Grafana data link](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability&plcmt=in-text)，你可以从面板跳转到某一具体时间点的 trace 与日志。

再走一个例子：设想你看到服务事务的 duration 出现尖峰。你想确定哪些事务处理得这么慢，以及原因何在。只要点击图形，就能在指定的时间范围与过滤条件下直接跳转到这些事务的 trace。通过快速锁定有问题的 trace，这加速了根因分析。

## 开始使用 Application Observability

如果你还没试过 Grafana Cloud 中的 Application Observability，按下面几步就能轻松上手：

1. 选择启用 Grafana Cloud 指标生成（如果尚未启用）。
2. 用 OpenTelemetry 为应用做插桩。
3. 使用带 OpenTelemetry（OTLP）集成的 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)（推荐），或使用 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)，把遥测数据发送到 Grafana Cloud。

完整的实现细节与最佳实践，也可以参考我们的 [Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=application-observability&plcmt=resources)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手应用可观测性最简单的方式。我们提供慷慨的永久免费额度，包含每月 2232 主机小时等。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user?pg=blog-application-observability-ga&plcmt=in-txt&redirectPath=application-observability)***

> 💡 **译注**：这四项能力其实是一条「从发现到定位」的链路：**时间区间对比**回答「现在正常吗」，**自动基线**回答「考虑到季节性后正常吗」，**group-by/filter-by** 回答「问题出在哪个维度」，**data link** 回答「具体是哪一条请求」。注意 automatic baselining 用的是标准差而非固定阈值——它的「基线」是从同期的历史窗口算出来的，所以新上线、历史数据不足的服务基线会不稳定，这一点在生产上要注意。

---

## 总结

**关键结论**

- 现在你可以用 group-by 特性按 k8s.cluster.name 等属性拆分面板，得到承载你工作负载的每个集群的 rate、errors 与 duration
- 1. 选择启用 Grafana Cloud 指标生成（如果尚未启用）
- 2. 用 OpenTelemetry 为应用做插桩

**行文脉络**

- 用时间区间对比分析随时间的性能变化
- 用自动基线识别异常
- 用 group-by 与 filter-by 缩小问题维度
- 用上下文内跳转加快根因分析
- 开始使用 Application Observability

*（本段由正文结构与核心要点自动整理。）*
