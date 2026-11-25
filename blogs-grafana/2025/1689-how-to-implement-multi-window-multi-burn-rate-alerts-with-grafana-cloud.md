# 如何用 Grafana Cloud 实现多窗口、多燃烧率告警

> 原文标题：How to implement multi-window, multi-burn-rate alerts with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud/
> 发布日期：2025-03-01

---


## 核心要点

- 一个常见的 SLO 是一个月 99.9% 可用性
- 一个监控 Web 服务、SLO 为每月 99.9% 可用性目标的多窗口、多燃烧率告警长这样
- 每个表达式计算某个时间跨度（1h、5m、6h、30m）内的坏事件百分比，并把结果与阈值比较——阈值由燃烧率（14.4、6）乘以错误预算（0.1%，即 0.001）计算得出
- 高燃烧率表达式分别看 1 小时与 5 分钟的指标
- 一个服务 SLO 为"每月 99.9% 的请求在 750ms 或更快完成"的多窗口、多燃烧率告警长这样

## 导读

*Andrew Dedesko 是一位有 13 年经验的后端软件工程师。在无数次夜里被值班电话叫醒之后，他对指标与告警产生了浓厚兴趣。工作之外，Andrew 喜欢骑行、露营、做 s'mores 和煎饼。*（全文分 5 个小节展开。）

---

*Adriano Mariani 是一位有三年经验的软件工程师，专攻后端软件开发。目前 Adriano 在 Kijiji 从事与 SEO 相关的项目。加入 Kijiji 之前，Adriano 是计算机专业学生，并在多家公司实习，专注全栈软件开发。*

运行任何在线服务时，可观测性策略都必不可少，而告警是这一策略的重要部分。设置告警本身相当直接，但要确保这些告警通知你的是*真实*问题、且不产生大量误报，就很难了。

本文讲解如何用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text) 监控一个 [Google Cloud Run](https://cloud.google.com/run) 服务，同时遵循 [Google 的 Site Reliability Engineering Workbook](https://sre.google/workbook/table-of-contents/) 中定义的[告警最佳实践](https://sre.google/workbook/alerting-on-slos/)——具体来说，就是使用多窗口、多燃烧率（multi-window, multi-burn-rate）告警。我们还会探讨如何用 [Grafana SLO](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/introduction/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text) 简化告警与服务等级目标（SLO）的创建。

## 多窗口、多燃烧率告警概览

Google SRE Workbook 带你走过六种不同类型的告警。每一种都是前一种的迭代，逐步构建出越来越健壮的告警，最终抵达多窗口、多燃烧率告警。

虽然我们建议阅读 SRE Workbook 以深入了解这些告警类型，但简要版是：它们帮助你在短时间内发现大问题、在更长时间跨度上发现小问题，从而更有效地过滤掉噪声。这些告警基于"坏"事件与总事件（例如失败的 HTTP 请求 vs 总 HTTP 请求）计算错误百分比，也很适合与 SLO 配合使用。

设置多窗口、多燃烧率告警的第一步是定义一个 SLO。你用 SLO 来配置告警参数，这些参数定义了它监控的时间跨度与触发阈值。一个常见的 SLO 是一个月 99.9% 可用性。SRE Workbook 提供了参数表格与[其他常见 SLO 选项](https://sre.google/workbook/implementing-slos/)。

> 💡 **译注**：燃烧率（burn rate）表示错误预算被消耗的速度。燃烧率为 1 意味着恰好在一个 SLO 周期内用完预算；14.4 意味着按这个速度约 1/14.4 个周期（对 30 天 SLO 约为 2 天）就会烧完。所谓"多窗口"，就是把长窗口（判断是否真的在烧）与短窗口（判断是否已经停止烧，用于快速恢复）配对，两者同时满足才触发或恢复。

## 选择数据源与指标

我们选一个支持 PromQL 的数据源——这是 [Prometheus](https://prometheus.io/) 的强大查询语言。它对随时间聚合指标有极佳支持，这正是写有效告警所需要的。用其他查询语言也能达成同样效果，但 PromQL 是流行选项，有大量[文档](https://prometheus.io/docs/prometheus/latest/querying/basics/)与[示例](https://prometheus.io/docs/prometheus/latest/querying/examples/)可用。

许多时间序列数据库支持 PromQL，包括 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text) 与 [Google Cloud Monitoring](https://cloud.google.com/monitoring)。很多云产品与基础设施服务（包括 Google Cloud Run）也开箱即用地输出可用 PromQL 查询的指标。得益于 Grafana 的大帐篷理念，你可以查询存储在外部 TSDB 中的指标，无需把指标复制或摄取到另一个数据库，也不必部署应用性能监控 agent。

要监控可用性（例如成功的 HTTP 请求），counter 指标很好用，因为你可以轻松跨实例聚合，并计算随时间的变化与速率。许多应用框架与基础设施都会按响应状态码输出 HTTP 请求的 counter，这些指标非常适合监控。

要监控延迟，我们使用直方图（histogram）。延迟指标常见的两种输出与存储方式是：summary 与 histogram。summary 是像预先计算好百分位的指标，而 histogram 是一组按延迟桶统计样本数的指标。百分位告诉你某个操作耗时多久，而直方图告诉你有多少次操作在某个时间或更短时间内完成。由此你可以计算满足阈值的请求百分比（或不满足的百分比）。百分位做不到这一点，这使得延迟直方图非常适合多窗口、多燃烧率告警。

与百分位不同，直方图还可以轻松聚合，当指标来自服务的众多实例时这很有用。想了解更多关于直方图的内容，请看看 Observability SRE Fred Moyer 在 YouTube 上的[这个演讲](https://www.youtube.com/watch?v=es_Ydxga_dk.)。

## 编写告警

一个监控 Web 服务、SLO 为每月 99.9% 可用性目标的多窗口、多燃烧率告警长这样：

```
(
  rate(request_count{status=”5xx”}[1h]) / rate(request_count[1h]) > (14.4 * 0.001)
  and
  rate(request_count{status=”5xx”}[5m]) / rate(request_count[5m]) > (14.4 * 0.001)
)
or
(
  rate(request_count{status=”5xx”}[6h]) / rate(request_count[6h]) > (6 * 0.001)
  and
  rate(request_count{status=”5xx”}[30m]) / rate(request_count[30m]) > (6 * 0.001)
)
```

注意这个告警由四个相似的表达式组成。每个表达式计算某个时间跨度（1h、5m、6h、30m）内的坏事件百分比，并把结果与阈值比较——阈值由燃烧率（14.4、6）乘以错误预算（0.1%，即 0.001）计算得出。

前两个表达式构成"高燃烧率"告警。它在短时间内发现大问题（事故消耗错误预算的速度必须超过 14.4）。高燃烧率表达式分别看 1 小时与 5 分钟的指标。另外两个表达式构成"低燃烧率"告警。它通过等更久才报警来发现较小的问题。把指标替换成你自己的，就基本可以开始监控了。

用直方图写延迟告警非常相似。Prometheus 延迟直方图告诉你有多少请求在小于或等于目标延迟的时间内完成。用 1 减去快请求的百分比，就得到慢请求的百分比：

```
1 - rate(request_latencies_bucket{le=”750”}) / rate(request_latencies_bucket{le=”+Inf”})
```

这个例子计算慢于 750 毫秒的请求百分比。`le` label 表示"小于等于"，取值通常是毫秒数。`le=”+Inf”` 指标记录请求总数，因为所有请求都在小于无穷大的时间内完成。

延迟桶定义在指标源头（例如应用或基础设施）。如果你需要非常特定的延迟阈值，需要在源头配置桶。本例中 `le=”750”` 已经配置好并可使用。

一个服务 SLO 为"每月 99.9% 的请求在 750ms 或更快完成"的多窗口、多燃烧率告警长这样：

```
(
  1 - rate(request_latencies_bucket{le=”750”}[1h]) / rate(request_latencies_bucket{le=”+Inf”}[1h]) > (14.4 * 0.001)
  and
  1 - rate(request_latencies_bucket{le=”750”}[5m]) / rate(request_latencies_bucket{le=”+Inf”}[5m]) > (14.4 * 0.001)
)
or
(
  1 - rate(request_latencies_bucket{le=”750”}[6h]) / rate(request_latencies_bucket{le=”+Inf”}[6h]) > (6 * 0.001)
  and
  1 - rate(request_latencies_bucket{le=”750”}[30m]) / rate(request_latencies_bucket{le=”+Inf”}[30m]) > (6 * 0.001)
)
```

现在，我们在 Grafana Cloud 中创建一个告警。我们有一个托管在 Google Cloud Run 上的服务，它把指标发到 Google Cloud Monitoring。我们还有一个连接到 Google Cloud 项目的 Grafana Cloud 环境。我们可以直接在 Grafana 中查询 Google Cloud 的指标，并用它们创建告警。有几项设置取决于你使用的数据源。

Prometheus 有 range query 与 instant query 的概念。详细解释见[这篇博客](https://grafana.com/blog/2023/07/05/how-to-run-faster-loki-metric-queries-with-more-accurate-results/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text)。对这些告警，我们要用 instant query（结果应为单个值）。但由于 Grafana Cloud 的 [Google Cloud Monitoring 数据源](https://grafana.com/docs/grafana/latest/datasources/google-cloud-monitoring/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text)不支持 instant PromQL 查询，我们可以设一个五分钟的 range，并把 **Max data points** 配置为 **1**。稍后我们会配置 Grafana reducer，从四个查询各取最后一个数据点。

![](https://grafana.com/media/blog/2025/03/multi-window-alerts/multi-window-alerts-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

注意：Grafana UI 中的时间范围不影响 PromQL 查询聚合数据的时间跨度。例如，时间范围设为五分钟，你依然可以用 PromQL 查询六小时的数据：`rate(request_count[6h])`。你希望把 UI 中的时间范围保持得较小，因为你只想要最后一个数据点。更长的时间范围会执行更多查询，而这些结果最终都会被丢弃。

另一点需要注意的是，使用非 Prometheus 的数据源时，你可能无法使用[数据源托管告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-data-source-managed-rule/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text)，所以我们改用 [Grafana 托管告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text)。使用 Grafana 托管告警时，我们需要把告警拆成更小的表达式。Grafana 通过执行查询、归约结果、再把结果与条件比较来评估告警。这意味着你不能像 Prometheus 那样把阈值与表达式写在一起。

下面展示一个 Grafana 托管的多窗口、多燃烧率告警长什么样。这是一个告警，但因为太大无法放进一张图，所以用多张截图展示。该告警有四个查询：每个窗口一个，再加一个把所有四个查询串起来并设置阈值的表达式。

首先是高燃烧率查询：

![](https://grafana.com/media/blog/2025/03/multi-window-alerts/multi-window-alerts-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

接下来是低燃烧率查询：

![](https://grafana.com/media/blog/2025/03/multi-window-alerts/multi-window-alerts-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

最后是串联四个查询的告警表达式：

![](https://grafana.com/media/blog/2025/03/multi-window-alerts/multi-window-alerts-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

注意四个查询计算的是服务在不同时间跨度上的错误百分比，而 Classic condition 节点对这四个 range 查询做归约，并把结果与配置的阈值比较。记住：高/低燃烧率的阈值由燃烧率乘以错误预算算出（就像上面 PromQL 示例中那样）。

两个高燃烧率查询分别与各自阈值比较，当两者都超过阈值（布尔 `AND`）时，高燃烧率多窗口告警触发。低燃烧率查询同理：与阈值比较，当两者都（布尔 `AND`）超过时，低燃烧率多窗口告警触发。高、低两个多窗口告警用布尔 `OR` 组合，构成多窗口、多燃烧率告警。

就是这样！我们用外部数据源在 Grafana Cloud 中创建了一个多窗口、多燃烧率告警。

下图示意告警的布尔组合结构：

```
 查询 A: 5xx 占比 [1h]  ─┐
                         ├─ AND ─▶ 高燃烧率多窗口告警 ─┐
 查询 B: 5xx 占比 [5m]  ─┘                             │
                                                        ├─ OR ─▶ 最终告警
 查询 C: 5xx 占比 [6h]  ─┐                             │
                         ├─ AND ─▶ 低燃烧率多窗口告警 ─┘
 查询 D: 5xx 占比 [30m] ─┘
```

长短窗口配对的意义：长窗口确认"确实在烧"，短窗口确保"现在还在烧"，从而既快又不误报。

## 规模化实施

如你所见，单个告警里有大量重复表达式，维护一批告警很快就会变得难以管理。告警模板是我们用来简单且一致地定义告警的方法。

告警模板是可复用的模板文件，定义了在 Grafana Cloud 中创建告警所需的全部样板代码。我们用 [Terraform](https://www.terraform.io/) 来创建告警。当开发者想创建新告警时，他们写一个 yaml 文件，只定义告警最重要的部分。当 yaml 文件被推送到 GitHub，一个工作流会运行，用 yaml 中指定的模板把该文件转换成 Terraform 代码。

下面是一个延迟告警的模板示例：

```
template: cloud_run_alert
service_name: hello-world
folder_uid: grafana_folder.my_folder.uid
slow_request_percentage: 0.01
slow_request_latency_milliseconds: 500
error_percentage: 0.001
severity: Critical
pending_period: 10m
runbook_url: https://internal-confluence.com/my-runbook
```

我们的模板系统用 bash 脚本与 sed 工具替换模板文件中的占位符，并写出可应用到基础设施的 Terraform 配置文件。

这大大减少了重复，也更易读、易管理。Grafana Cloud 也提供管理告警的 API，你可以配合自己的模板系统使用。

## 结语

多窗口、多燃烧率告警是一种强大的系统监控方法。结合 Grafana Cloud，你可以用已有的指标享受这些告警。

如果你的指标已经在 Grafana Mimir 数据源中，或者你在为新项目做调研，看看 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud&plcmt=in-text)——一项让你轻松为服务设置 SLO 与告警的 Grafana Cloud 功能，还附带 SLO Dashboard 等额外特性。

---

## 总结

**关键结论**

- 一个常见的 SLO 是一个月 99.9% 可用性
- 一个监控 Web 服务、SLO 为每月 99.9% 可用性目标的多窗口、多燃烧率告警长这样
- 每个表达式计算某个时间跨度（1h、5m、6h、30m）内的坏事件百分比，并把结果与阈值比较——阈值由燃烧率（14.4、6）乘以错误预算（0.1%，即 0.001）计算得出

**行文脉络**

- 多窗口、多燃烧率告警概览
- 选择数据源与指标
- 编写告警
- 规模化实施
- 结语

*（本段由正文结构与核心要点自动整理。）*
