# OpenTelemetry 指标：Delta 与 Cumulative 时间性权衡指南

> 原文标题：OpenTelemetry metrics: A guide to Delta vs. Cumulative temporality trade-offs
> 原文链接：https://grafana.com/blog/opentelemetry-metrics-a-guide-to-delta-vs-cumulative-temporality-trade-offs/
> 发布日期：2023-09-27

---


## 核心要点

- 一个无需覆盖的建议是：把 Cumulative 值的暴露延迟 60 秒
- 这样我们就有一个 60 秒的缓冲窗口来聚合 delta
- 延迟超过 60 秒的 Delta 值我们仍然处理不了，但这应该能覆盖绝大多数数据点
- 例如，我们的一个服务暴露了 32,000 个指标，看它的堆 profile 显示这些指标占用 9.58MB，平均每个指标约 300B
- 单个 pod 有 32,000 个指标已经很多了，而 10MB 对大多数应用来说不算什么

## 导读

在 OpenTelemetry 指标中，存在[两种时间性（temporality）：Delta 与 Cumulative](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#temporality)，OpenTelemetry 社区也有一份很好的指南讲[两者各自的权衡](https://opentelemetry.io/docs/specs/otel/metrics/supplementary-guidelines/#aggregation-temporality)。不过那份指南是从 SDK 端切入这个问题的。（全文分 6 个小节展开。）

---

它没有覆盖采集管道所带来的复杂性。本文把这一点纳入考量，端到端地讨论选择时间性时涉及的架构与考量。

## OpenTelemetry 中的时间性是什么？

对于数据点（data point），时间性指的是可累加测量值相对于时间如何上报。更具体地说，它关心上报的值是否包含此前的测量值。

- **Cumulative 时间性**意味着上报的值是自测量开始以来的总量值。
- **Delta 时间性**意味着上报的值是自上次上报以来的增量。

例如，一个统计已处理请求数的 Cumulative counter 看起来像：


```
[t0, 5], [t0+10, 10], [t0+20, 20], [t0+30, 40], [t0+40, 45]
```

同样的测量若用 Delta counter，则只上报相对上一个值的差值：


```
[t0, 5], [t0+10, 5], [t0+20, 10], [t0+30, 20], [t0+40, 5]
```

## 应用架构

这里针对的典型架构是：应用产生指标，以 OTLP 格式导出到 OpenTelemetry Collector，Collector 再把这些指标转发给相应的后端。

%3Aquality(90)%2F&w=3840&q=75)

我们不会讨论应用直接推送到后端的架构。这在生产环境中不推荐。

### 后端方面的考量

决定选哪种时间性的最佳指标之一，是后端支持什么。有些后端[只支持 Cumulative](https://prometheus.io/)，有些后端[用 Delta 时间性效果更好](https://docs.datadoghq.com/opentelemetry/guide/otlp_delta_temporality/#:~:text=Datadog%20works%20best%20with%20delta%20aggregation%20temporality)，还有些后端[两者都支持](https://docs.lightstep.com/docs/otel-metrics-concepts#:~:text=Lightstep%20Observability%20fully%20supports%20this%20protocol)。最好的选择是采用你所使用的指标后端所偏好的那种时间性。（例如 Prometheus 与 Grafana Mimir 支持 Cumulative 时间性。）

时间性是在应用本身配置的，如果你必须切换时间性，就得重新配置并重启应用。这未必适合你，尤其当你想把指标同时发到多个时间性偏好不同的后端，或者希望在不改动应用的前提下切换后端时。

### 可靠性方面的考量

当你推送 Delta 指标时，采样点丢失就意味着数据丢失。在 Cumulative 模式下，采样点丢失意味着时间分辨率下降 —— 所有 counter 增量和 histogram 中记录的所有观测值，在更长的时间窗口内仍然被计入。

## 转换时间性

这就是 OpenTelemetry Collector 的用武之地。你可以用一种时间性对代码做插桩，但通过 Collector 转换后以另一种时间性导出到后端。

### 把 Cumulative 转为 Delta 时间性

Collector 中有一个 [Cumulative to Delta](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/cumulativetodeltaprocessor) processor，可以接收 Cumulative 指标并转换为 Delta 时间性指标。用起来相当简单，但把这种部署扩展起来并不轻松。

从 Cumulative 转 Delta 需要知道该指标的上一个值，这要求同一批指标必须落到同一个 Collector 上。有几种策略应对：部署 side-car 容器（我认为太贵），或者部署带 [node-local service](https://kubernetes.io/docs/concepts/services-networking/service-traffic-policy/) 的 daemonset。

使用标准 Collector 部署时，做 tail-sampling 有类似的场景 —— 我们需要把同一 traceID 的 span 发到同一个 collector。[load-balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter)可以做到这点，而且[他们刚刚合并了对](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/26378)指标的支持，这样我们就能扩展 Collector 集群了！

### 把 Delta 转为 Cumulative 时间性

目前[还无法通过 Collector 中的 processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/4968)把 Delta 转成 Cumulative。不过，一些 exporter 在 exporter 自身内部就支持 Delta 到 Cumulative 的转换，例如 [Prometheus Exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusexporter)。也有把这些做成「exporter helper」的想法，这样任何需要 Cumulative 指标的 exporter 都能轻松自动地支持 Delta 指标。

不过这种转换会撞上同样的扩展问题，也需要 load-balancing exporter 的同等支持。

#### 处理乱序问题

当我写那份关于 [OTel 到 Prometheus 使用问题](https://docs.google.com/document/d/1epvoO_R7JhmHYsII-GJ6Yw99Ky91dKOqOtZGqX7Bk0g/edit#heading=h.lkrhuamm433k)的文档时，我曾天真地把 Delta 到 Cumulative 的转换描述为「直截了当」。但一旦涉及乱序写入，事情就复杂了。举例说，假设某指标在 `t=5000` 处 Cumulative 值为 `100`。如果我们在 `t=5050` 看到一个 Delta 值 `5`，就可以插入一个 `t=5050`、Cumulative 值为 `105` 的新点。但如果我们随后又看到时间戳为 `t=4950` 的 Delta 数据点，那就需要修改存储在 `t=5000` 与 `t=5050` 处的值。在 TSDB（如 Prometheus）中覆盖旧数据可能是昂贵的操作。

一个无需覆盖的建议是：把 Cumulative 值的暴露延迟 60 秒。这样我们就有一个 60 秒的缓冲窗口来聚合 delta。延迟超过 60 秒的 Delta 值我们仍然处理不了，但这应该能覆盖绝大多数数据点。

#### 处理丢点问题

现在，即使我们能解决可扩展性问题，Delta 转 Cumulative 意味着我们需要每一个 delta 数据点才能得到准确结果。如果 collector 宕了几分钟，那段时间范围内的数据就丢了。这是 Delta 时间性的固有问题。

对 Cumulative 指标而言这不是大问题，因为我们拿到的是 Cumulative 值，可以为缺失的时间段推算一个平均 Delta。

下图示意两种时间性在丢点时的表现差异：

```
   Cumulative（t=5000 值 100，t=5060 恢复为 180）
   ────●─────────────X───────────────●────▶
      100           （采集器宕）      180
       └── 丢失区间可用 180-100=80 估算平均速率 ──┘

   Delta（每 10s 上报一次增量）
   ────●────●────●───X───X───X───────●────▶
        5   10   20  丢失  丢失 丢失   5
       └── 这三个增量永久丢失，总量偏低 ──┘
```

一句话：Cumulative 丢的是分辨率，Delta 丢的是数据本身。

## 时间序列的聚合

摄取管道中一个常见操作是聚合掉不必要的 cardinality。

%3Aquality(90)%2F&w=3840&q=75)

### 在 Delta 时间性下如何工作

在 Delta 时间性下做这件事相当容易。你只需把标签剥掉、把值往下发，或者在特定时间窗口内聚合相关值即可。

### 在 Cumulative 时间性下如何工作

在 Cumulative 时间性下做这件事就棘手些，因为你需要跟踪并核算底层序列。

例如，沿用上面的例子，如果你有两个序列 `ingested_samples{instance="first", user="bar"} 1` 与 `ingested_samples{instance="second", user="bar"} 1`。聚合后的序列是：`ingested_samples{user="bar"} 2`。

现在，如果第一个指标 `ingested_samples{instance="first", user="bar"} 1` 不再被发送，我们仍需在聚合指标中输出 2。要可靠地做到这一点，就得存储我们见过和没见过的序列。

在 Grafana Cloud 的 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 功能中，我们在 Cumulative 时间性之上实现了聚合，把这份复杂性为你抽象掉。

## 应用中的内存使用

OpenTelemetry 文档指出，Cumulative 时间性可能比 Delta 占用更多内存。这只对[同步 Instrument](https://opentelemetry.io/docs/specs/otel/metrics/api/#synchronous-and-asynchronous-instruments)成立。因为我们需要记住曾经见过的每一种指标与标签组合，而在 Delta 下我们只需记住两次导出之间见过的指标。

对[异步 Instrument](https://opentelemetry.io/docs/specs/otel/metrics/api/#synchronous-and-asynchronous-instruments)而言，Cumulative 时间性占用的内存更少。在[聚合时间性补充指南](https://opentelemetry.io/docs/specs/otel/metrics/supplementary-guidelines/#aggregation-temporality)中有很好的解释。

### 清理旧指标

如果你在很长时间内统计所有可能的指标，最终会积累大量过期指标，白白占用内存。Prometheus SDK 让你只管理活跃指标并清理旧的。

例如，在 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 中，我们按租户统计并暴露活跃序列数。由于我们运营着一个带免费套餐的 SaaS 服务（看看 [Grafana Cloud 的永久免费方案](https://grafana.com/blog/2023/08/01/grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier/?pg=blog&plcmt=body-txt)），有大量用户试用我们的服务。如果我们不能清理指标，就会不断跟踪越来越多的指标，最终占用大量内存。但这并没有发生。只有活跃租户的指标会被暴露，当用户的数据从内存中移除时，我们也就停止导出该用户的指标。

Prometheus SDK 通过[自定义 collector](https://pkg.go.dev/github.com/prometheus/client_golang/prometheus#hdr-Custom_Collectors_and_constant_Metrics)提供了只管理活跃指标的机制，而且它在[大型应用中被大量使用](https://github.com/grafana/mimir/blob/6d4544bd977680ff8b558bb6135e1201cdc90fe6/pkg/ingester/metrics.go#L727-L730)。OpenTelemetry SDK 则通过[异步 Instrument](https://pkg.go.dev/go.opentelemetry.io/otel/metric#example-Meter-Asynchronous_multiple)允许这样做。

Delta 的一大优势是**它真的很难造成内存泄漏**。异步 Instrument 不允许不断增加指标，而同步 Instrument 不需要清理。

### 但到底占多少内存？

[Prometheus SDK](https://github.com/prometheus/client_golang/)内部使用 Cumulative 时间性，我们看到对大多数用例来说内存占用并不是问题。例如，我们的一个服务暴露了 32,000 个指标，看它的堆 profile 显示这些指标占用 9.58MB，平均每个指标约 300B。

单个 pod 有 32,000 个指标已经很多了，而 10MB 对大多数应用来说不算什么。我预计 OpenTelemetry SDK 的 Cumulative 指标内存消耗与之类似。

*注意：Prometheus 中的 Summary 指标确实占用大量内存。但 OpenTelemetry SDK 里没有相近的 instrument 类型。*

### SDK 的低内存模式

不过，如果你运行在内存极度受限的环境中，可以使用 SDK 的低内存模式 —— 它对同步 Instrument 使用 Delta 时间性、对异步 Instrument 使用 Cumulative 时间性。这是各类 Instrument 各自最省内存的模式。

> ### 让 Delta 时间性在 Prometheus 中可用
>
> 我[在 Prometheus 中开了一个 issue](https://github.com/prometheus/prometheus/issues/12763)，希望支持来自 OTLP 的 Delta 指标。我认为真正存储 Delta 数据点并不适合该数据模型或查询语言，但如果能在存储之前把 Delta 转成 Cumulative，就能工作（配合上面详述的 60 秒延迟）。
>
> 我确实希望在 Prometheus 中有一定程度的 Delta 支持，这有助于支撑 AWS Lambda 与 serverless 场景。当你大量启停 serverless 进程时，给每个进程分配 instance-id 会造成 cardinality 爆炸。可行的做法是让每个应用推送 Delta 指标，再在 Prometheus 中聚合成 Cumulative 指标。

## 关于 OpenTelemetry 时间性的最终想法

最后，综合考虑以上所有因素，我认为最好的时间性选择就是你的后端所支持的那种。虽然你可以在两种时间性之间转换，但扩展起来并不轻松，而且存在难以解决的根本问题。我会对「低内存」模式保持警惕，除非你的后端对 Cumulative 与 Delta 都有良好支持。对大多数用例来说，它带来的实际优势并不值得。

如果你的后端同时支持 Cumulative 与 Delta，我建议用 Cumulative，因为它对缺失/丢失的数据点更有韧性，而且摄取管道更简单。

> 💡 **译注**：Delta 与 Cumulative 的分歧本质上是「谁来保存状态」。Delta 把状态放在后端（后端累加），Cumulative 把状态放在生产者/采集侧（生产者累加）。因此 Delta 对弹性伸缩、跨实例聚合更友好，但一旦丢点就无法补；Cumulative 容错更好，但要求同一序列落在同一处才能做正确转换 —— 这正是文中反复提到 load-balancing exporter 的原因。

*感谢 David Ashpole、Josh MacDonald、Juraci Paixão Kröhling 和 Björn Rabenstein 对本文的投入与审阅。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们提供慷慨的永久免费套餐以及针对各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 一个无需覆盖的建议是：把 Cumulative 值的暴露延迟 60 秒
- 这样我们就有一个 60 秒的缓冲窗口来聚合 delta
- 延迟超过 60 秒的 Delta 值我们仍然处理不了，但这应该能覆盖绝大多数数据点

**行文脉络**

- OpenTelemetry 中的时间性是什么？
- 应用架构
- 转换时间性
- 时间序列的聚合
- 应用中的内存使用
- 关于 OpenTelemetry 时间性的最终想法

*（本段由正文结构与核心要点自动整理。）*
