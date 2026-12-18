# 通过 vmalert 回填规则数据

> 原文标题：Rules backfilling via vmalert
> 原文链接：https://victoriametrics.com/blog/rules-replay/
> 发布日期：2023-01-31

---


## 核心要点

- 例如服务在 30 天区间内的错误率不应超过 1%
- 我手上有从某个 VictoriaMetrics sandbox 集群采集的 6 个月指标
- 我想把 SLO 定义为 VictoriaMetrics 集群在 30 天区间内成功服务请求的比例达到 99.9%
- 从 v1.61.0 起，VictoriaMetrics 在 vmalert 组件中获得了一个名为 replay 的特性
- 常见做法是在较长的时间窗口上度量 SLO，至少 30 天

## 导读

[Recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/#recording-rules) 是 [Prometheus](https://prometheus.io) 引入的一个巧妙概念，用于把查询表达式的结果以新的 [time series](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#time-series) 形式存储下来。它类似于[物化视图](https://www.postgresqltutorial.com/postgresql-views/postgresql-materialized-views/)，通过使用预先计算好的数据、而不是在查询时刻做全部繁重工作，来加快查询速度。（全文分 3 个小节展开。）

---

与物化视图一样，当用户明确知道哪些内容需要预先计算时，recording rules 极为有用。例如 Grafana 仪表盘上的复杂面板，或 SLO 目标。两者的查询都很少变化，因此 recording rules 可以显著简化并加速执行。

但 recording rules 没有追溯效力。预先计算的结果只有在 recording rule 配置之后才会开始出现，在此之前的数据会缺失。而且 recording rule 的结果无法在过去被修改，只能[删除或替换](https://docs.victoriametrics.com/guides/guide-delete-or-replace-metrics.html)。

从 [v1.61.0](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.61.0) 起，VictoriaMetrics 在 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 组件中获得了一个名为 [replay](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling) 的特性。它允许以特殊模式运行 vmalert，追溯式地求值 recording rules 或 alerting rules，并把结果回填进数据库。让我们看看这个特性在实践中怎么用。

> 💡 **译注**：replay / backfilling（回填）解决的是「规则上线太晚」这个历史遗留问题。规则本身只对「现在」求值，而回填是用规则表达式去**重新计算过去某段时间**本该产生的 series，再写回数据库。这里的关键难点在于规则之间存在依赖链——比如 `slo:sli_error:ratio_rate5m` 要先算出来，`slo:sli_error:ratio_rate30d` 才能基于若干 5m 结果继续算。因此 vmalert 在 replay 模式下让同一 group 内的规则**依次串行执行**，先把上游规则的历史结果写回库，下游规则才能读到它。

## SLI/SLO 计算

SLI/SLO 计算是使用 recording rules 与 alerting rules 的最佳示例之一。常见做法是在较长的时间窗口上度量 SLO，[至少 30 天](https://sre.google/workbook/alerting-on-slos/)。例如服务在 30 天区间内的错误率不应超过 1%。而由于 SLI 指标通常由 recording rules 生成，用户需要等 30 天、等规则求值之后 SLO 才有意义。看看我们如何能做得更好。

我手上有从某个 VictoriaMetrics sandbox 集群采集的 6 个月指标。我想把 SLO 定义为 VictoriaMetrics 集群在 **30 天**区间内成功服务请求的比例达到 **99.9%**。为这个目标生成规则，我决定使用最流行的 SLI/SLO 框架之一 [slok/sloth](https://github.com/slok/sloth)，配置如下：

```
version: "prometheus/v1"
service: "sandbox-vmcluster"
slos:
 # We allow failing 1 request every 1000 requests (99.9%).
 - name: "requests-availability"
   objective: 99.9
   description: "SLO based on availability for HTTP request responses."
   sli:
     events:
       error_query: sum(rate(vm_http_request_errors_total{job="vmselect-benchmark-vm-cluster"}[{{.window}}]))
       total_query: sum(rate(vm_http_requests_total{job="vmselect-benchmark-vm-cluster"}[{{.window}}]))
   alerting:
     name: VMHighErrorRate
```

要从这个配置生成 recording rules 与 alerting rules，我运行了以下命令：

```
./sloth -i slo_config.yml > slo_rules.yml
```

命令执行的结果是一组形如下面的 recording rules 与 alerting rules：

```
groups:
- name: sloth-slo-sli-recordings-sandbox-vmcluster-requests-availability
  rules:
  - record: slo:sli_error:ratio_rate5m
    expr: |
      (sum(rate(vm_http_request_errors_total{job="vmselect-benchmark-vm-cluster"}[5m])))
      /
      (sum(rate(vm_http_requests_total{job="vmselect-benchmark-vm-cluster"}[5m])))
...
```

生成的完整规则列表见[这里](https://gist.github.com/hagen1778/d560ee21be02dd9a3a4cb9d664428660)。

现在我们可以把这个配置喂给 vmalert，它会开始对这些规则求值。但为了对我已有的全部数据追溯式地求值这些规则，我准备以 [replay](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling) 模式运行 vmalert，使用同一份生成的配置文件：

```
./vmalert -rule=slo_rules.yml \               # path to the configuration file
    -datasource.url=http://localhost:8428 \   # where to read metrics from
    -remoteWrite.url=http://localhost:8428 \  # where to persist results to
    -replay.timeFrom=2022-07-21T00:00:00Z \   # when to start the evaluation 
    -replay.timeTo=2023-01-21T00:00:00Z       # when to end the evaluation
```

作为数据源与结果持久化的目标，我使用本地安装的[单机版 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)。`replay` 模式的过程如下：

[](https://victoriametrics.com/blog/rules-replay/replay-progress.gif)vmalert 的 replay 模式运行中。

在 replay 模式下，规则组以及组内的规则会一个接一个地串行执行。这对 `rules chaining`（规则链式依赖）尤其重要——即某条规则依赖前一条规则结果的做法，就像我们上面生成的 SLI 规则那样。

求值期间，vmalert 通过 [/query\_range](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#range-query) API 执行规则表达式，以尽量减少 API 调用次数。配置的时间范围会被切分成更小的区间，使 API 调用保持高效并能耐受 [time series churn](https://docs.victoriametrics.com/FAQ.html#what-is-high-churn-rate)。vmalert 会自动禁用 VictoriaMetrics 侧的缓存，以防污染缓存。但 VictoriaMetrics 可能已经缓存了此前请求的响应，因此建议在[数据回填](https://docs.victoriametrics.com/victoriametrics/#backfilling)之后遵循通用建议。

replay 完成后，我们应该能看到 recording rules 已回填、并且在整个时间范围内都可查询：

[](https://victoriametrics.com/blog/rules-replay/rules-backfilled.webp)来自 [slok/sloth](https://sloth.dev/introduction/dashboards/) 的 SLO/SLI 指标 Grafana 仪表盘截图。

如果我们放大对比所生成的 recording rule 与用于生成它的实际查询，会看到它们如何吻合：

[](https://victoriametrics.com/blog/rules-replay/rules_match.gif)在 vmui 中对比 recording rule 结果与实际查询。

下图示意 replay 模式的时间轴与规则链式求值：

```
   常规模式（只能面向未来）

   ────────────┬────────────────────────────────────────────▶ 时间
               │
          配置规则的那一刻
               │
               ▼
           ┌────────────────────────────┐
           │ 只有此后才会产生预计算结果 │
           │ 之前的数据永远是空洞        │
           └────────────────────────────┘


   replay 模式（向过去追溯）

   ┌────────────────────────────┐┌───────────────────────────┐
   │ replay.timeFrom            ││ 常规运行                   │
   │ 2022-07-21                 ││                           │
   └─────────────┬──────────────┘└───────────────────────────┘
                 │                              ▲
                 │ 逐组、组内逐条串行求值        │
                 ▼                              │
   ① slo:sli_error:ratio_rate5m   ────写入────▶ │
                 │                              │
                 │ 下游规则需要读上游结果        │
                 ▼                              │
   ② slo:sli_error:ratio_rate30m  ────写入────▶ │
                 │                              │
                 ▼                              │
   ③ 告警规则（VMHighErrorRate）   ────写入────▶ │
                                                │
   每一步都用 /query_range 分片请求，避免 API 调用过多
```

## 追溯式告警

`replay` 模式另一个很棒的地方是它支持对 alerting rules 做追溯式求值。实际上，这个模式最初就是[为了支持对过去时段求值告警](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/836)而为卫星运营方引入的。所以在「重放」SLO 规则后，我们应该能看到过去是否触发过任何告警：

[](https://victoriametrics.com/blog/rules-replay/replay_alerts.webp)`replay` 之后触发过的 alerting rule 的 vmui 截图。

从截图可以清楚看到告警确实触发过，且其状态与错误率尖峰相关。

## 小结

Replay 模式是追溯式求值规则（recording rules 与 alerting rules 皆可）的绝佳特性。`replay` 模式的优点如下：

- 同时支持 recording rules 与 alerting rules；
- 支持组内的规则链式依赖；
- 使用 [Prometheus HTTP API](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#prometheus-querying-api-usage) 与 [Remote Write 协议](https://github.com/prometheus/prometheus/blob/main/prompb/remote.proto)，因此可与许多其他 TSDB 兼容；
- 可用于针对单机与集群部署求值规则；
- 可为读与写配置不同的 endpoint，这使得通过 recording rules 从一个部署向另一个部署迁移数据成为可能。

综上所述，`replay` 模式克服了 [Prometheus 针对 recording rules 的回填限制](https://prometheus.io/docs/prometheus/latest/storage/#limitations)。但 `replay` 模式也有自己的[限制](https://docs.victoriametrics.com/victoriametrics/vmalert/#limitations-1)：

- 不支持 [Graphite 查询引擎](https://docs.victoriametrics.com/victoriametrics/vmalert/#graphite)；
- 出于性能原因，`query` [模板函数](https://docs.victoriametrics.com/victoriametrics/vmalert/#template-functions)被禁用；
- `limit` [组参数](https://docs.victoriametrics.com/victoriametrics/vmalert/#groups)在 replay 期间不生效。

---

## 总结

**关键结论**

- 例如服务在 30 天区间内的错误率不应超过 1%
- 我手上有从某个 VictoriaMetrics sandbox 集群采集的 6 个月指标
- 我想把 SLO 定义为 VictoriaMetrics 集群在 30 天区间内成功服务请求的比例达到 99.9%

**行文脉络**

- SLI/SLO 计算
- 追溯式告警
- 小结

*（本段由正文结构与核心要点自动整理。）*
