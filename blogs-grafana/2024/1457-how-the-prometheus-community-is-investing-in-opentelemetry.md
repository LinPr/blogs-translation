# Prometheus 社区如何投资 OpenTelemetry

> 原文标题：How the Prometheus community is investing in OpenTelemetry
> 原文链接：https://grafana.com/blog/how-the-prometheus-community-is-investing-in-opentelemetry/
> 发布日期：2024-04-04

---


## 核心要点

- 并将在 2024 年发布 Prometheus 3.0，把 OTel 支持作为其更重要的特性之一
- 这造成了不必要的割裂，我们正在通过为所有 label 与指标名加入 UTF-8 支持来移除这个限制
- 不过我们计划平稳地引入它们，使 Prometheus 3.0 没有重大破坏性变更，大多数用户都能无影响地升级
- 在 PromCon Berlin 2023 上，我们试图在其中一个演讲里总结我们的想法
- 请查看 Prometheus 3.0 公开看板与 Prometheus OTel support 里程碑来跟踪特性开发进展，并找到你可以贡献的方式

## 导读

*Goutham Veeramachaneni（Grafana Labs 产品经理）与 Carrie Edwards（Grafana Labs 高级软件工程师）都是 Prometheus 开源项目的贡献者。这篇由二人合写的文章最初于 2024 年 3 月发表在* *[Prometheus.io 博客](https://prometheus.io/blog/2024/03/14/commitment-to-opentelemetry/)* *上。*（全文分 4 个小节展开。）

---

[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=how-the-prometheus-community-is-investing-in-opentelemetry&plcmt=in-text) 项目是一套可观测性框架与工具包，用于创建与管理 trace、metric、log 等遥测数据。它正获得广泛采用，原因在于它在各信号之间保持一致规范，并承诺减少厂商锁定 —— 这一点让我们很兴奋。

本文将探索 Prometheus 社区是如何拥抱 OpenTelemetry 项目的 —— 以及前路如何。

## 回顾 2023

过去几年里，我们与 OpenTelemetry 社区协作，确保 OpenTelemetry 与 Prometheus 能双向互相支持。这促成了两套系统之间转换的官方规范草案，以及允许你把 Prometheus 指标摄入 OpenTelemetry Collector、反之亦然的实现。

此后，我们花了大量时间理解 [OpenTelemetry 用户把指标存进 Prometheus 时面临的挑战](https://docs.google.com/document/d/1epvoO_R7JhmHYsII-GJ6Yw99Ky91dKOqOtZGqX7Bk0g/edit)，并在此基础上探索了[我们如何应对它们](https://docs.google.com/document/d/1NGdKqcmDExynRXgC_u1CDtotz9IUdMrq2yyIq95hl70/edit)。其中提出的一些改动需要谨慎考量，以避免破坏任何一方的运营承诺，例如同时支持 push 与 pull。在 PromCon Berlin 2023 上，我们试图在[其中一个演讲](https://www.youtube.com/watch?v=mcabOH70FqU)里总结我们的想法。

在[柏林开发者峰会](https://docs.google.com/document/d/11LC3wJcVk00l8w5P3oLQ-m3Y37iom6INAMEu2ZAGIIE/edit#bookmark=id.9kp854ea3sv4)上，我们把大部分时间用于深入讨论这些改动，以及我们对 OpenTelemetry 的总体立场。广泛的共识是：我们希望[「成为 OpenTelemetry 指标的默认存储」](https://docs.google.com/document/d/11LC3wJcVk00l8w5P3oLQ-m3Y37iom6INAMEu2ZAGIIE/edit#bookmark=id.196i9ij1u7fs)！

我们已经组建了一个核心开发者小组来领导这项计划，并将在 2024 年发布 Prometheus 3.0，把 OTel 支持作为其更重要的特性之一。下面先剧透一下 2024 年还有什么。

## 未来一年

### OTLP 摄入 GA

在 2023 年 9 月 6 日发布的 [Prometheus v2.47.0](https://github.com/prometheus/prometheus/releases/tag/v2.47.0) 中，我们为 Prometheus 加入了 OpenTelemetry Protocol（OTLP）摄入的实验性支持。我们在持续改进它，计划加入对 staleness 的支持并把它变成稳定特性。我们也会把对乱序摄入（out-of-order ingestion）的支持标记为稳定。这还涉及把我们对原生/指数直方图（native/exponential histograms）的支持转为 GA。

### 支持 UTF-8 的指标名与 label 名

[OpenTelemetry 语义约定](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/http/http-metrics.md)提倡用「`.`」作为命名空间分隔符 —— 例如 `http.server.request.duration`。然而 Prometheus 目前要求使用[更受限的字符集](https://prometheus.io/docs/instrumenting/writing_exporters/#naming)，这意味着我们把它摄入 Prometheus 时会把指标转换成 `http_server_request_duration`。

这造成了不必要的割裂，我们正在通过为所有 label 与指标名加入 UTF-8 支持来移除这个限制。进展记录在[这里](https://github.com/prometheus/prometheus/issues/13095)。

### 原生支持 resource attribute

OpenTelemetry 区分指标属性（metric attributes，用于标识指标本身的 label，例如 `http.status_code`）与资源属性（resource attributes，用于标识指标来源的 label，例如 `k8s.pod.name`），而 Prometheus 的 label 结构更扁平。这导致了许多可用性问题，详情见[这里](https://docs.google.com/document/u/1/d/1gG-eTQ4SxmfbGwkrblnUk97fWQA93umvXHEzQn2Nv7E/edit)。

我们正从多个方向（查询、UX、存储等）[探索若干解决方案](https://docs.google.com/document/d/1FgHxOzCQ1Rom-PjHXsgujK8x5Xx3GTiwyG__U3Gd9Tw/edit)来应对这个问题，但目标是让按 resource attribute 过滤与分组变得相当容易。这仍在进行中，欢迎反馈与帮助！

### 生态中的 OTLP 导出

Prometheus remote write 已经被[大多数领先的可观测性项目与厂商](https://prometheus.io/docs/operating/integrations/#remote-endpoints-and-storage)支持。然而 OTLP 正在崛起，我们希望在整条 Prometheus 生态里支持它。

我们希望为 Prometheus server、SDK 以及各个 exporter 加入支持。这意味着任何用 Prometheus SDK 插桩的服务也将能够*推送* OTLP，同时也为 OpenTelemetry 用户解锁丰富的 Prometheus exporter 生态。

不过，我们打算保留并继续发展 OpenMetrics 暴露格式，把它作为面向 Prometheus 与拉取式用例的优化/简化格式。

### Delta temporality

OpenTelemetry 项目还支持 [Delta temporality](https://grafana.com/blog/2023/09/26/opentelemetry-metrics-a-guide-to-delta-vs.-cumulative-temporality-trade-offs/?pg=how-the-prometheus-community-is-investing-in-opentelemetry&plcmt=in-text)，它在可观测性生态里有一些用例。我们有很多 Prometheus 用户出于各种原因仍在跑 statsd，并使用 [statsd\_exporter](https://github.com/prometheus/statsd_exporter)。

我们希望在 Prometheus server 里支持 OpenTelemetry 的 Delta temporality，并正[朝着这个方向努力](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/30479)。

下图把这几项工作按「数据进 / 数据出」两条线归位：

```
                         Prometheus 3.0 的 OTel 相关工作

   数据「进来」（ingest）                          数据「出去」（expose / push）
   ─────────────────────                        ────────────────────────────

   ┌─ OTLP 摄入 GA ──────────────┐              ┌─ OTLP export ──────────────┐
   │  已实验性支持（v2.47.0 起）  │              │  server / SDK / exporter    │
   │  + staleness               │              │  都能 push OTLP             │
   │  + out-of-order 转稳定      │              │  （同时保留 OpenMetrics     │
   │  + native/exponential       │              │    作为 pull 场景的优化格式）│
   │    histogram GA            │              └────────────────────────────┘
   └────────────────────────────┘

   ┌─ UTF-8 名字 ────────────────┐              ┌─ Delta temporality ────────┐
   │  http.server.request.duration│              │  statsd / statsd_exporter   │
   │  → 不再改写成下划线          │              │  用户需要 delta 语义         │
   └────────────────────────────┘              └────────────────────────────┘

   ┌─ resource attribute 原生 ───┐
   │  区分 metric attr /         │   ← 需要动查询、UX、存储三层，
   │  resource attr              │     是这几项里最「伤筋动骨」的
   └────────────────────────────┘

   约束：Prometheus 3.0 不引入破坏性变更
```

左侧几项都在解决同一类摩擦：**OTel 的数据模型与 Prometheus 的数据模型不完全重合**，而 Prometheus 又想做 OTel 指标的默认存储 —— 所以只能在自身侧做兼容，而不是要求用户改写数据。

> 💡 **译注**：几个术语。**Staleness（陈旧性）**指一条时间序列在不再被上报后如何被标记为「消失」；在 pull 模型里 Prometheus 通过失败抓取推断，而在 push（OTLP）模型里必须由数据端显式告知，这是 OTLP 摄入迟迟不能 GA 的关键缺口之一。**Out-of-order ingestion** 指乱序到达的样本，Prometheus 的 TSDB 传统上按时间递增写入，允许乱序会显著影响压缩与查询性能。**Native / exponential histogram** 是 OTel 的指数桶直方图，与 Prometheus 经典的 `_bucket` + `le` 标签不同，直接对齐二者会改变查询语义。**Delta temporality** 指上报「这段间隔内的增量」，而 Prometheus 一贯是 cumulative（累计）语义，两种语义混用会导致计数错误。最后，`http.server.request.duration` 这类点号命名在 OTel 里是规范，在 Prometheus 里因为 label 名与指标名的字符集限制（`[a-zA-Z_:][a-zA-Z0-9_:]*`）只能改成下划线。

## 征集贡献！

如你所见，Prometheus 有很多令人兴奋的新东西要来！如果你觉得在两个可观测性领域最重要的开源项目之间工作富有挑战且有趣，我们欢迎你加入！

今年还会有一次治理层面的变动，让成为 maintainer 的流程比以往更容易！如果你一直想对 Prometheus 产生影响，现在就是开始的好时机。

我们首要关注的始终是：尽可能开放透明地组织上述所有工作，让你也能参与贡献。我们在招募贡献者支持这项计划、帮助实现这些特性。请查看 [Prometheus 3.0 公开看板](https://github.com/orgs/prometheus/projects/9)与 [Prometheus OTel support 里程碑](https://github.com/prometheus/prometheus/issues?q=is%3Aopen+is%3Aissue+milestone%3A%22OTEL+Support%22)来跟踪特性开发进展，并找到你可以[贡献](https://github.com/prometheus/prometheus/blob/main/CONTRIBUTING.md)的方式。

## 结论

提出的一些改动较大且具有侵入性，或者涉及对 Prometheus 原始数据模型的根本性偏离。不过我们计划平稳地引入它们，使 Prometheus 3.0 没有重大破坏性变更，大多数用户都能无影响地升级。

我们很兴奋能为 Prometheus 开启这一新篇章，也乐于听到你对所建议改动的反馈。

---

## 总结

**关键结论**

- 并将在 2024 年发布 Prometheus 3.0，把 OTel 支持作为其更重要的特性之一
- 这造成了不必要的割裂，我们正在通过为所有 label 与指标名加入 UTF-8 支持来移除这个限制
- 不过我们计划平稳地引入它们，使 Prometheus 3.0 没有重大破坏性变更，大多数用户都能无影响地升级

**行文脉络**

- 回顾 2023
- 未来一年
- 征集贡献！
- 结论

*（本段由正文结构与核心要点自动整理。）*
