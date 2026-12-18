# 从 trace 到指标：用「Aggregate by」在 Grafana Tempo 里做临时 RED 指标

> 原文标题：Traces to metrics: Ad hoc RED metrics in Grafana Tempo with ‘Aggregate by’
> 原文链接：https://grafana.com/blog/traces-to-metrics-ad-hoc-red-metrics-in-grafana-tempo-with-aggregate-by/
> 发布日期：2023-12-08

---


## 核心要点

- 用那张表，我们迅速发现了一个错误率 100% 的老 API 端点
- 例如在 Grafana Labs，我们保留时序数据 13 个月，但 trace 只保留 30 天
- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Labs 高级软件工程师 Mario Rodriquez 在 11 月的 ObsCon London 上重点介绍了这个功能
- 在那个光辉的未来，你能做各种疯狂的事，比如「为 serviceB 的所有 span（其父 span 来自 serviceA）按 namespace 计算第 99 百分位延迟」

## 导读

用那张表，我们迅速发现了一个错误率 100% 的老 API 端点；例如在 Grafana Labs，我们保留时序数据 13 个月，但 trace 只保留 30 天；%3Aquality(90)%2F&w=3840&q=75)。全文分 5 个小节展开。

---

> 注：自 Grafana 11.3 起，本文提到的 `metricsSummary` 与「Aggregate by」功能已被废弃。我们改为推荐使用 [Explore Traces](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=blog&plcmt=body-txt)，它支持按属性分组与过滤 trace，并查看请求速率、错误率与延迟。或者，你也可以自己编写 [TraceQL metrics 查询](https://grafana.com/docs/tempo/latest/traceql/metrics-queries/?pg=blog&plcmt=body-txt)。

在可观测性领域，找到问题的根因有时被比作大海捞针。考虑到问题可能只体现在数百万乃至数十亿条 trace 中的极小一部分里，逐条翻查足够多的 trace 以找到正确的那一条，这项任务令人生畏，且常常以失败告终。

更有效的策略是把这一大垛草堆切分成几个小垛。通过研究这些小草堆的形态、并识别出有问题的那些，你就能显著缩小搜索空间。那根针 —— 也就是你要找的那条具体 trace —— 现在被限制在一个小得多的草堆里。这把一项压倒性的任务变成了可管理的任务，提高了你快速找到所需信息的几率。

关键在于把你的可观测性栈搭好，让它能轻松沿不同维度切分 trace，使缩小草堆的过程尽可能快、尽可能有效。

如果你事先就知道想怎么切分 trace 数据，Grafana Tempo 的 [metrics-generator](https://grafana.com/docs/tempo/latest/metrics-generator/?pg=blog&plcmt=body-txt) 非常出色。它会查看传入的 span，从中计算出 RED 指标，然后写入 Prometheus 之类的时间序列数据库。通过查询 Prometheus，你可以看到系统的整体请求速率、出错请求速率与请求延迟分布。而利用这些指标上的 label，你可以获得按服务、按 namespace 或按操作粒度的请求速率、错误率与延迟视图。这有助于精确定位问题究竟发生在哪里。例如，错误率可能只对某个特定 HTTP API 端点升高，或者延迟可能只在某一组服务上飙升。

然而，这些指标里能实际保留的维度数量是有限的。你大概不会想为传入 span 中出现的每一个 IP 地址、浏览器类型、插桩版本、应用版本的组合都计算请求速率、错误率与延迟。那样做可能导致基数爆炸 —— 数亿条时间序列被写入你的时序数据库。这可能把数据库压垮，或让运行成本高得难以承受。

这种场景的现实很令人沮丧！在排查过程中，能够按任意属性分组计算 RED 指标可能真的很有价值。它可能让你观察到只有某个特定 IP 地址的出错 span 比例升高，或者只有针对某个特定 product ID 的请求才表现出高延迟。如果你只能按 namespace 或按操作粒度计算 RED 指标，你就看不到这些。

## 在 Grafana Tempo 中启用临时 RED 指标

那么我该怎么拿到我想要的呢？

解决方案是在查询时计算临时指标。与其持续计算并向 TSDB 存储无数条时间序列（覆盖 span 上每一个属性的每一种可能组合），不如在查询时从存储在 trace 数据库里的 span 即时计算指标。这样，你只在真正关心的时候、只计算你真正关心的东西。

这件事我们已经在 [Grafana Loki](https://grafana.com/docs/loki/latest/query/metric_queries/?pg=blog&plcmt=body-txt) 上做过了，我很高兴地说，我们在 Tempo 上达成这件事的第一座里程碑。凭借新的聚合功能，你可以看到系统过去一小时的请求速率、错误率与延迟值，这些值是从 trace 数据计算出来的。而且你可以按附加在 trace 上的任意属性、全部属性来拆解这些值。

我们已从该功能的早期采用者那里收到大量正面反馈，包括投资平台 [Sarwa](https://www.sarwa.co/)。「我们团队一直在非常有效地使用 Aggregate by 功能，」Sarwa 的 DevOps 工程师 Muhamed Saudi 说。「我们做了一个表格 panel，展示按 endpoint 聚合的 RED 指标，并把它嵌入每个应用的 dashboard。用那张表，我们迅速发现了一个错误率 100% 的老 API 端点。」

## 「Aggregate by」如何工作

作为 Grafana Cloud 客户，你会在 Tempo Explore 视图中看到一个新的 [Aggregate by](https://grafana.com/docs/tempo/latest/traceql/query-editor/traceql-search/?pg=blog&plcmt=body-txt#optional-use-aggregate-by) 按钮。（如果你还没用 Grafana Cloud，今天就可以注册一个[永久免费账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）开源 Tempo 用户也能用 —— 只需在开源 Grafana 上打开 `metricsSummary` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt#experimental-feature-toggles)，并在你的 Tempo 数据库上启用 [metrics summary API](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/traces/metrics-summary-api/?pg=blog&plcmt=body-txt)。

开始时，选择一个要聚合的属性。当你点击 **Run query**，你会得到一张表，包含按你所选属性分组的 RED 指标（span 总数、出错 span 百分比、延迟信息）。比如你选择按 `resource.cloud.region` 聚合，而你有三个区域 —— US、EU、APAC —— 你会得到一张三行的表，每行详述来自该区域 span 的 RED 指标。

%3Aquality(90)%2F&w=3840&q=75)

从这里你可能注意到，只有经过 EU 区域的 trace 表现出升高延迟，这让你可以把排查集中在 EU，而忽略来自 US 与 APAC 的一切。

%3Aquality(90)%2F&w=3840&q=75)

现在你可以回去跟团队沟通：延迟问题看起来局限在某个特定区域，而不是全系统范围。要继续调查，只需点击「eu-north」，它会打开一个分屏，专门展示来自该区域的 trace。

%3Aquality(90)%2F&w=3840&q=75)

Grafana Labs 高级软件工程师 Mario Rodriquez 在 11 月的 ObsCon London 上重点介绍了这个功能。

底层上，当你使用「Aggregate by」选项时，Grafana 会调用 Tempo 的 [metrics summary API](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/traces/metrics-summary-api/?pg=blog&plcmt=body-txt)，它基于过去一小时观察到的 `kind=server` 的 span 返回这些 RED 指标。

## 从 trace 到指标的下一步

当我们问早期采用者想对这个新功能做哪些改变时，听到的反馈基本上就是「我想要更多」。他们希望这些临时指标能覆盖超过过去一小时的 span，也希望覆盖的不只是 `kind=server` 的 span。好消息是：我们也这么想，而且正在积极推进。

我们的北极星愿景是让人能用 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=traces-to-metrics-ad-hoc-red-metrics-in-grafana-tempo-with-aggregate-by&plcmt=in-text) 查询来请求这些即时指标，就像今天用 LogQL 指标查询这样：


```
sum by (host) (rate({job="mysql"} |= "error" [1m]))
```

对每个 host，这条查询计算过去一分钟内、label 为 `job=mysql` 且内容包含「error」的日志行的速率。我们预计在 2024 年初能推出 TraceQL 中这个能力的第一版。你将可以写类似下面的东西，按 `method` 的每个取值，计算属于 serviceA 的接收 span 的速率：


```
{ service="serviceA" } | rate() by (method)
```

之后我们会加入更多功能，例如计算百分位数、最小值与最大值。

## 持久化指标 vs. 临时指标

「Aggregate by」功能是通往未来强大、灵活的「查询时从 trace 计算指标」之路上的一块垫脚石。在那个光辉的未来，你能做各种疯狂的事，比如「为 serviceB 的所有 span（其父 span 来自 serviceA）按 namespace 计算第 99 百分位延迟」。那对应的 TraceQL 大概长这样：


```
{ resource.service.name="serviceA" >> resource.service.name="serviceB" } | quantile_over_time(duration, 1m, 0.99) by (resource.namespace)
```

那为什么不干脆全部即时计算、彻底不往单独的时序数据库持久化呢？归根结底，我们认为从 trace 得到的持久化指标与临时指标都有用武之地，就像从日志得到的持久化指标（通过 [Loki recording rules](https://grafana.com/docs/loki/latest/alert/?pg=blog&plcmt=body-txt#recording-rules)）与临时指标（通过 [LogQL metrics 查询](https://grafana.com/docs/loki/latest/query/metric_queries/?pg=blog&plcmt=body-txt)）今天都有用武之地一样。

### 持久化指标

写入时序数据库的持久化指标，非常适合那些你事先就知道要记录的量。你在采集时计算并存储它们，这样查询时它们已经预先算好，通常意味着更快的查询。多数人的时序数据保留期也比原始 trace 数据更长，因此可以在更长的时间段上可视化这些指标。例如在 Grafana Labs，我们保留时序数据 13 个月，但 trace 只保留 30 天。

值得持久化的一个好例子，是按最常见属性（如 service name、namespace、k8s-cluster）切分的标准 RED 指标。基本上就是那些你开始排查时最常看、最常过滤的属性。

### 临时指标

临时指标非常适合回答关于系统的 unknown-unknown 问题。你只能回看原始 trace（或日志）保留期覆盖的那段时间，而它往往更短。然而你可以回答那些若不是因为某次故障，你根本想不到要问的问题（例如：我需要所有 `customer_id=1234` 的 span 的最大时长）。

你绝不可能事先知道要为 `customer_id=1234` 专门计算这个指标；而如果你一直为所有 customer ID 持续计算这个指标并存入 Prometheus 兼容数据库，你大概要面对一张非常可观的基础设施账单！

下图对比两种指标的取舍：

```
  ┌─────────────────────────┬──────────────────────────────┐
  │ 持久化指标               │ 临时指标                      │
  │ （metrics-generator）    │ （查询时计算）                 │
  ├─────────────────────────┼──────────────────────────────┤
  │ 采集时计算，写入 TSDB    │ 查询时从 span 即时计算         │
  │ 查询快                   │ 查询较慢                       │
  │ 可用属性：事先选定       │ 可用属性：任意                 │
  │ 保留期：13 个月          │ 保留期：trace 保留期（30 天）  │
  │ 基数风险：高（需克制）   │ 基数风险：无（不落盘）         │
  │ 适合：已知的常见切分维度 │ 适合：unknown-unknown 问题     │
  └─────────────────────────┴──────────────────────────────┘
        ▲                                    ▲
        └──── 两者互补，不是替代关系 ─────────┘
```

选择哪一边取决于问题是否在你预设的维度集合内：在集合内选持久化，在集合外选临时。

> 💡 **译注**：RED 指标指 Rate（请求速率）、Errors（错误率）、Duration（延迟分布）三个维度，是服务级监控的常见范式（与 USE 方法对应资源级）。Tempo 的 metrics-generator 在采集侧通过 `service-graphs` 与 `span-metrics` 两个 processor 计算，而「Aggregate by」走的是完全不同的路径 —— 直接从已存储的 span 上扫出来算，因此能覆盖任意属性，代价是查询期开销。这也是为什么后期的方向是把这种能力收进 TraceQL 的 `| rate() by (...)` 语法，让查询优化器统一处理。

## 进一步了解 Grafana 中从 trace 到指标的能力

我们很期待看到用户用这个新的「Aggregate by」功能做什么。同时，我们也在积极推进长期计划，让这类「从 trace 计算临时指标」能直接在 TraceQL —— Tempo 与 Grafana Cloud Traces 的查询语言 —— 中完成。

我们很想听听你的想法。通过 [Slack](https://app.slack.com/client/T05675Y01/C05675Y4F)、[GitHub](https://github.com/grafana/tempo) 或[社区论坛](https://community.grafana.com/?pg=traces-to-metrics-ad-hoc-red-metrics-in-grafana-tempo-with-aggregate-by&plcmt=in-text)联系我们！

*Grafana Cloud 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 用那张表，我们迅速发现了一个错误率 100% 的老 API 端点
- 例如在 Grafana Labs，我们保留时序数据 13 个月，但 trace 只保留 30 天
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 在 Grafana Tempo 中启用临时 RED 指标
- 「Aggregate by」如何工作
- 从 trace 到指标的下一步
- 持久化指标 vs. 临时指标
- 进一步了解 Grafana 中从 trace 到指标的能力

*（本段由正文结构与核心要点自动整理。）*
