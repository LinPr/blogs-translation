# 排查时间序列数据库：我的指标去哪了？

> 原文标题：Troubleshooting Time Series Databases: Where Did My Metrics Go?
> 原文链接：https://victoriametrics.com/blog/troubleshooting-tsdb/
> 发布日期：2024-08-09

---


## 核心要点

- 如果触及 0.9 秒的阈值，那么连接饱和度超过 90%，vminsert 将无法跟上
- 官方文档提供了 7 条排查写入缓慢的常见建议，建议通读一遍
- vmagent 提供了一个非常方便的 WebUI（http://<vmagent:8429/）来协助排查
- 这些指标能反映 remote write 的网络状况，例如认证配置错误导致的 401 Unauthorized 状态码，或网络不可达
- 1. 找不到对应的 Target（无论它是 Healthy 还是 Unhealthy）； 2. 对应的 Target 处于 Unhealthy 状态

## 导读

如果触及 0.9 秒的阈值，那么连接饱和度超过 90%，vminsert 将无法跟上；官方文档提供了 7 条排查写入缓慢的常见建议，建议通读一遍；vmagent 提供了一个非常方便的 WebUI（http://<vmagent:8429/）来协助排查。全文分 6 个小节展开。

---

## 我的指标在哪里？

复杂的现代应用高度依赖可观测性，而指标监控是可观测性的关键部分。指标监控最常见的流程包括数据抓取、处理、存储与可视化，可以概括为下图：

如果出现问题，例如用户问「我已经在应用中记录了指标，为什么在 Grafana 上看不到我的指标？」，我们该如何排查？本文以 VictoriaMetrics 为例，用其内置工具来调查这个问题。当然，由于两者高度兼容，你也可以把同样的排查思路用于 Prometheus。

## 数据抓取

数据抓取问题通常出现在这几处：暴露指标的应用、抓取指标的 [vmagent](https://docs.victoriametrics.com/vmagent/)，以及两者之间的网络。

对于应用，第一步是检查监控指标是否被正确暴露。这可以通过访问指标的 HTTP endpoint 完成（例如 `curl http://IP:Port/metrics`）。如果一切正常，你应该能看到类似下面的内容：

```
test_histogram_seconds_bucket{label_1="bar",vmrange="1.896e+00...2.154e+00"} 7192
test_histogram_seconds_sum{label_1="bar"} 14384
test_histogram_seconds_count{label_1="bar"} 7192
test_histogram_seconds_bucket{label_1="foo",vmrange="8.799e-01...1.000e+00"} 7192
test_histogram_seconds_sum{label_1="foo"} 7192
test_histogram_seconds_count{label_1="foo"} 7192
go_sched_latencies_seconds_bucket{le="0"} 0
go_sched_latencies_seconds_bucket{le="2.56e-07"} 80
...
```

如果你看不到这些监控数据，就需要调试你的应用。通常可以参考 Prometheus SDK [文档](https://prometheus.io/docs/instrumenting/clientlibs/)，或其轻量替代方案 [**metrics 包**](https://github.com/VictoriaMetrics/metrics)，以及这个 [Go 语言示例](https://gist.github.com/jiekun/57114fb9552b6d180bca50cc36882be9)作为指引。

好，应用工作正常之后，我们需要检查 vmagent 是否在抓取数据。vmagent 提供了一个非常方便的 WebUI（`http://<vmagent>:8429/`）来协助排查。在 target 页面可以看到所有抓取目标，正常情况下应如下图所示：

此时，最常见的问题可能是：

1. 找不到对应的 Target（无论它是 Healthy 还是 Unhealthy）；
2. 对应的 Target 处于 Unhealthy 状态。

如果你的 target 找不到，它可能没有被服务发现识别，或者在服务发现之后被 relabeling 规则丢弃了。vmagent 内置的 [Relabel Debug](https://docs.victoriametrics.com/vmagent/index.html#relabel-debug) 功能可以有效地帮你确认问题（见下图）。

如果对应的 target 处于 Unhealthy 状态，原因可能是：

- vmagent 与应用之间的网络连通性问题。
- 应用暴露了**极其庞大**数量的指标导致超时。

通常你可以在 vmagent 的 WebUI 上看到具体的错误原因。

我建议用户从 vmagent 所在的环境（例如 vmagent 运行的 Container / Pod / Node）手动访问抓取目标，看响应是否与错误原因相符。如果相符，那就可能需要排查网络问题（用 iptables、Kubernetes Service 等）。

## Remote Write

当你在数据抓取端找不到问题时，你自然会怀疑数据是否真的送到了存储端（VictoriaMetrics Single-Node/Cluster）。

首先要考虑的是 vmagent 的 remote write 是否正常工作。我们需要观察 vmagent 暴露的一些指标来判断。下面的截图来自 VictoriaMetrics 提供的 [**Grafana Dashboard**](https://grafana.com/grafana/dashboards/12683)，它描述了每个 Remote-Write Target 的数据传输状态：

如果你还没配置 VictoriaMetrics 的 Grafana Dashboard，也可以试试下面的查询：

```
sum(rate(vmagent_remotewrite_requests_total{}[1m])) by(url, status_code) > 0
sum(rate(vmagent_remotewrite_conn_bytes_written_total{}[1m]))> 0
```

这些指标能反映 remote write 的网络状况，例如认证配置错误导致的 401 Unauthorized 状态码，或网络不可达。

关于如何监控全部 VictoriaMetrics 组件，可以在[快速开始](https://docs.victoriametrics.com/quick-start/#monitoring)的**监控章节**中找到更多建议。

我仍然建议你在搭好 VictoriaMetrics 后尽快导入 Grafana Dashboard，因为它包含 VictoriaMetrics 各组件的监控指标，能显著缩短排查问题所需的时间。本文后面提到的监控指标也将基于该 Grafana Dashboard 介绍。

vmagent 端可能出现的另一个问题是 remote write 队列阻塞。同样，这可以通过观察 `vmagent_remotewrite_pending_data_bytes` 指标来识别：

这个问题会导致 vmagent 抓取到的数据不能及时发送到 remote write 目标，从而使你无法实时查询指标。可能的原因：

1. remote write 目标支撑不了当前的数据写入量。
2. vmagent 与 remote write 目标之间的网络带宽不足。

第一种情况可以通过**存储连接饱和度**（storage connection saturation）轻松观察到，它展示了 vminsert 与 vmstorage 组件之间连接的饱和程度。

```
max(rate(vm_rpc_send_duration_seconds_total{}[1m])) by(addr)
```

如果触及 0.9 秒的阈值，那么连接饱和度超过 90%，vminsert 将无法跟上。这通常意味着 vminsert 或 vmstorage 节点正被负载压得吃力。请验证这两个组件的 CPU/内存饱和度，以及它们之间的网络饱和度。

我建议直接在 Grafana Dashboard 上可视化它，因为这些指标已经集成进 VictoriaMetrics Cluster 的 [Dashboard](https://grafana.com/grafana/dashboards/11176) 中。

连接饱和度只是排查写入问题的其中一种方法。[官方文档](https://docs.victoriametrics.com/troubleshooting/#slow-data-ingestion)提供了 7 条排查写入缓慢的常见建议，建议通读一遍。

如果在 VictoriaMetrics Cluster 的监控中没发现多少问题，那么也许要考虑第二种情况：网络带宽是否充足。

## 查询

假设前面的步骤都没发现问题，那么恭喜，数据很可能就在 TSDB 里。这种情况下，查不到结果往往是 PromQL/MetricsQL、变量等相关问题导致的。

在 VictoriaMetrics Cluster 中，建议先在最低层级通过 vmselect 查询 vmstorage，并把查询语句中的变量与函数全部去掉，例如：

```
// Original PromQL/MetricsQL
rate(vm_slow_row_inserts_total{job=~"$job_storage"}[$__rate_interval]) 

// PromQL/MetricsQL for troubleshooting
vm_slow_row_inserts_total
```

这样可以确保指标确实存在于你的 TSDB 中，然后逐步加回 label 条件、变量与聚合函数，从而定位查询过程中哪一步没有产出预期结果。

如果一切看起来都正常，问题很可能出在更高层的查询路径上，例如 `Grafana -> vmauth -> vmselect_level_1 -> ... vmselect_level_n -> vmstorage`，这种情况下你应当逐层向上排查。

## 还可能是别的原因？

有时排查会很棘手，以下这些原因也会让指标查不到：

- 写入的数据带有**太旧的时间戳**或**未来的时间戳**。检查 vmstorage 日志，看它们是否被丢弃。
- 写入的数据时间戳较旧，但仍在 retentionPeriod 内。在查询 UI 中扩大时间范围即可看到。
- cluster 版本中 tenant ID 用错了。

一个无需输入任何东西就能检查指标是否存在的好工具是[探查模式（explore mode）](https://play.victoriametrics.com/select/0/vmui/#/metrics?g0.range_input=30m&g0.end_input=2024-07-31T07%3A00%3A53&g0.step_input=4s&g0.relative_time=last_30_minutes&size=small)，它适用于类 Prometheus 指标。

同时，通过深入了解 [VictoriaMetrics Monitoring](https://victoriametrics.com/blog/victoriametrics-monitoring/)，确保你全面掌握 VictoriaMetrics 的健康状态。

## 结论

通过上面的介绍，相信你对指标监控系统的排查有了一些认识。我把这些认识总结成一张图：

由于篇幅限制，本文只触及了常见问题的表面。如果你遇到更复杂的问题，我建议：

1. 善用 VictoriaMetrics 的监控，[**Grafana Dashboard**](https://grafana.com/orgs/victoriametrics/dashboards) 是你最好的工具；
2. 到 [**VictoriaMetrics 社区**](https://github.com/VictoriaMetrics/VictoriaMetrics)来提问，我们很乐意回答用户问题并实现新特性。

下图把整条链路上的排查顺序串起来：

```
   应用 /metrics         vmagent              存储端                查询端
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
 │ curl IP:port │──▶│ target 页面   │──▶│ remote write │──▶│ vmselect     │
 │ /metrics     │   │ 有无 target?  │   │ 队列是否阻塞? │   │ 查询能否命中? │
 └──────┬───────┘   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
        │                  │                  │                  │
  有输出？             Healthy？          请求成功？         去掉变量后？
        │                  │                  │                  │
        ▼                  ▼                  ▼                  ▼
  无 → 查 SDK /     无 → 查服务发现 /   401/超时 → 查认证  查不到 → 时间戳 /
  插桩代码            relabel debug      与网络；阻塞 →     retention /
                     不健康 → 网络 /     vm_rpc_send_      tenant ID
                     指标过多超时        duration 饱和
```

> 💡 **译注**：文中建议「先把查询简化成裸指标名」是有意为之：`rate(vm_slow_row_inserts_total{job=~"$job_storage"}[$__rate_interval])` 里混了 Grafana 变量（`$job_storage`、`$__rate_interval`）与函数，任何一环出错都表现为「图是空的」。先确认裸指标存在，就能把「数据没进来」和「查询写错了」这两类问题彻底分开。

- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [time series database](https://victoriametrics.com/blog/tags/time-series-database/)
- [observability](https://victoriametrics.com/blog/tags/observability/)

---

## 总结

**关键结论**

- 如果触及 0.9 秒的阈值，那么连接饱和度超过 90%，vminsert 将无法跟上
- 官方文档提供了 7 条排查写入缓慢的常见建议，建议通读一遍
- vmagent 提供了一个非常方便的 WebUI（http://<vmagent:8429/）来协助排查

**行文脉络**

- 我的指标在哪里？
- 数据抓取
- Remote Write
- 查询
- 还可能是别的原因？
- 结论

*（本段由正文结构与核心要点自动整理。）*
