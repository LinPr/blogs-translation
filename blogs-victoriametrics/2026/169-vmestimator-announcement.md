# 发布 vmestimator：为 VictoriaMetrics 与 Prometheus 提供实时 cardinality 估算

> 原文标题：Announcing vmestimator: Real-time Cardinality Estimations for VictoriaMetrics and Prometheus
> 原文链接：https://victoriametrics.com/blog/vmestimator-announcement/
> 发布日期：2026-07-14

---


## 核心要点

- 例如，要以 15 分钟间隔估算 全局 cardinality
- 例如，下面的查询展示了 15 分钟 区间上的全局估算（你可以直接在 VictoriaMetrics Playground 中试一下）
- 例如，第一条告警在按 job 的 cardinality 于 30 分钟区间内超过 20,000 时触发
- 值为 1 表示活跃 series 有 100% 的 churn
- vmestimator 是 VictoriaMetrics 推出的 全新开源工具（Apache-2.0），持续跟踪 cardinality

## 导读

Cardinality 问题通常始于一个看似无害的小改动：你加了一个 label，然后突然之间一个 metric 变成了数千条 唯一的 series。cardinality 爆炸往往只有在性能已经下降之后才被发现。而到那时，你的可观测性栈可能已经 处于劣化状态，排查起来非常痛苦。（全文分 7 个小节展开。）

---

Cardinality 问题通常始于一个看似无害的小改动：你加了一个 label，然后突然之间一个 metric 变成了数千条
唯一的 series。cardinality 爆炸往往只有在性能已经下降之后才被发现。而到那时，你的可观测性栈可能已经
处于劣化状态，排查起来非常痛苦。

[vmestimator](https://docs.victoriametrics.com/victoriametrics/vmestimator/) 是一个全新项目，专门用来实时跟踪
cardinality 趋势，并在它们变成真正的问题之前给你发出告警。

## 什么时候 cardinality 会变成问题

Metric cardinality 是指你的监控系统在 metric 名称与 label 的所有组合上存储的唯一时间序列数量。例如，
`http_requests_total{path="/login"}` 与 `http_requests_total{path="/checkout"}` 是两条不同的 series，
因为 `path` label 不同。

你能由此看出，像 `user_id` 或 `pod_name` 这样高度变化的 label 会如何剧烈地增加时间序列数据库的 cardinality。
当 label 无界或频繁变化时，系统必须摄入并索引更多 series，从而加大对监控栈的压力。

> 💡 **译注**：cardinality 的本质不是「series 数量」而是「label 取值组合的数量」。一个 `status_code` label
> 只有 5 个取值时贡献 5 条 series；但如果把它和一个有 10 万用户的 `user_id` 组合，就是 50 万条。所以
> 控制 cardinality 的关键判断标准是：**这个 label 的取值集合是否有界、是否由代码固定**。

## 发布 vmestimator

[vmestimator](https://docs.victoriametrics.com/victoriametrics/vmestimator/) 是 VictoriaMetrics 推出的
**全新开源工具**（Apache-2.0），持续跟踪 cardinality。与 vmalert 配合使用时，它可以在 cardinality 出现
尖峰后的几分钟内发给你告警，并指出是哪个 job 出了问题。

获取告警是它的[主要使用场景](https://docs.victoriametrics.com/victoriametrics/vmestimator/#use-cases)，
但它对以下用途同样有用：

- 跟踪所有活跃 series 的全局 cardinality。
- 按 metric 名称测量 cardinality，看清哪些 metric 产生了最多的 series。
- 按 job 下钻 cardinality，识别 cardinality 增长背后的服务。
- 为多租户部署做用量分析时，按 tenant 测量 cardinality。
- 估算 churn rate，找出不断创建并替换 series 的工作负载。
- 跟踪长期 cardinality 趋势。
- 通过展示 cardinality 在 job、metric 或 tenant 维度上的演变，支撑容量规划。

下图示意 vmestimator 在数据流中所处的位置：它在**摄入之前**的采集点侧旁路观测，不阻塞写入路径：

```
   被监控目标                采集层                        存储 / 查询
┌──────────────┐      ┌────────────────────┐      ┌──────────────────┐
│ app / node   │      │ vmagent            │      │ VictoriaMetrics  │
│ exporter     │─────▶│  scrape            │─────▶│                  │
└──────────────┘      │   ├─ remote write  │      └────────▲─────────┘
                      │   └─ 同一份数据流  │               │
                      └─────────┬──────────┘               │
                                │ 旁路观测（不影响摄入）   │
                                ▼                          │
                      ┌────────────────────┐               │
                      │ vmestimator        │               │
                      │  streams.yaml      │               │
                      │  → /metrics        │               │
                      │  cardinality_      │               │
                      │    estimate        │               │
                      └─────────┬──────────┘               │
                                │ scrape（像普通 target）  │
                                └──────────────────────────┘
                                          │
                                          ▼
                      ┌────────────────────────────────────┐
                      │ vmalert  →  阈值/抖动告警           │
                      │ Grafana  →  cardinality dashboard   │
                      └────────────────────────────────────┘
```

## vmestimator 如何工作

vmestimator 运行在采集点，从传入的数据流中推导 cardinality 估算值，并以 Prometheus 兼容的 metric 形式暴露，
供抓取与告警使用。它通常与 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 一起部署，
在不干扰摄入路径的前提下观察摄入的数据。

vmestimator 的输出可以自然融入任何 Prometheus 兼容的可观测性系统。你可以把结果存进 VictoriaMetrics、
[用 API 查询](https://docs.victoriametrics.com/victoriametrics/url-examples/#apiv1query)、用 vmalert 触发告警，
并在 Grafana 中可视化 cardinality 估算以发现趋势。

## 上手 vmestimator

要上手 vmestimator，先取[示例配置](https://github.com/VictoriaMetrics/vmestimator/blob/main/streams.yaml)
并保存为 `streams.yaml`。然后[下载对应架构的二进制](https://github.com/VictoriaMetrics/vmestimator/releases)，
或以 Docker 镜像运行：

```
docker run --rm \
  -p 8490:8490 \
  -v /path/to/streams.yaml:/streams.yaml \
  docker.io/victoriametrics/vmestimator:latest \
  -config=/streams.yaml
```

行为在 `streams.yaml` 中控制，你在这里定义估算间隔与任意 label 维度等参数。例如，要以 15 分钟间隔估算
全局 cardinality：

```
# streams.yaml
- interval: '15m'
```

如果你想按 label 名称分组统计 cardinality，加上 `group_by`。例如：

```
# streams.yaml
- interval: '15m'
  group_by: ['__name__']
```

要查看所有选项，见[配置参考](https://docs.victoriametrics.com/victoriametrics/vmestimator/#configuration)。

配置完成后，vmestimator 会在 `/metrics` 暴露估算值与自身运行指标，vmagent 或 Prometheus 就可以像抓取
其他 target 一样抓取它们。

关键的 metric 名为 `cardinality_estimate`，它展示给定区间上的当前估算值。例如，下面的查询展示了 15 分钟
区间上的全局估算（你可以直接在
[VictoriaMetrics Playground](https://play.victoriametrics.com/select/0/vmui/?#/?g0.range_input=2d&g0.end_input=2026-07-05T13%3A52%3A53&g0.relative_time=last_2_days&g0.tab=0&g0.expr=cardinality_estimate{interval%3D%2215m0s%22%2Cgroup_by_keys%3D%22__global__%22})
中试一下）。

```
cardinality_estimate{interval="15m0s",group_by_keys="__global__"}
```

vmestimator 自带[两个 Grafana dashboard](https://github.com/VictoriaMetrics/vmestimator/tree/main/dashboards)：

1. [vmestimator metrics](https://play-grafana.victoriametrics.com/d/mkv22l4/victoriametrics-vmestimator?orgId=1&from=now-1h&to=now&timezone=utc&var-ds=P4169E866C3094E38&var-job=$__all&var-instance=$__all)：展示 vmestimator 应用自身的指标，包括 CPU、内存、摄入速率、并发插入与 group key 饱和度。
2. [Cardinality Estimations](https://play-grafana.victoriametrics.com/d/mktd5g9/victoriametrics-cardinality-estimations?orgId=1&from=now-3h&to=now&timezone=utc&var-ds=P4169E866C3094E38&var-job=$__all&var-instance=$__all&var-interval=$__all&var-group_by_keys=$__all&var-group_by_values=$__all&var-churn_short=15m0s&var-churn_long=30m0s)：展示全局 cardinality、churn rate，以及 top 10 metric 与 job。

## 用 vmalert 告警

接入 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 后，你就能在 cardinality 超过预设阈值时
收到告警。

可以从 [vmestimator 仓库中提供的示例](https://github.com/VictoriaMetrics/vmestimator/blob/main/deployment/docker/rules/alerts-cardinality.yml)开始。
例如，第一条告警在按 job 的 cardinality 于 30 分钟区间内超过 20,000 时触发：

```
groups:
  - name: 'cardinality'
    rules:
      - alert: 'JobTooHighCardinality'
        expr: 'max (cardinality_estimate{group_by_keys="job",interval="30m0s"}) without(instance) > 20000'
        for: '15m'
        labels:
          severity: 'warning'
        annotations:
          dashboard: "{{ $externalURL }}/d/mktd5g9?var-group_by_keys=job&var-interval={{ $labels.interval }}"
          summary: "High cardinality for job {{ $labels.group_by_values }}"
          description: "Job {{ $labels.group_by_values }} has {{ $value }} estimated series over the last {{ $labels.interval }}, exceeding the 20000 series threshold."

...
```

第二条告警比较两个不同区间的数据流，并在 churn rate 过高时触发。值为 1 表示活跃 series 有 100% 的 churn：

```
...
      - alert: 'JobTooHighChurnRate'
        expr: |
          (
              max(cardinality_estimate{group_by_keys="job",interval="30m0s"}) without (instance)
              -
              max(cardinality_estimate{group_by_keys="job",interval="15m0s"}) without (instance)
          )
          /
          max(cardinality_estimate{group_by_keys="job",interval="30m0s"}) without (instance) * 100 > 10
        for: '15m'
        labels:
          severity: 'warning'
        annotations:
          dashboard: "{{ $externalURL }}/d/mktd5g9?var-group_by_keys=job&var-churn_short=15m0s&var-churn_long=30m0s"
          summary: "High churn rate for job {{ $labels.group_by_values }}"
          description: 'Job {{ $labels.group_by_values }} has {{ printf "%.0f%%" $value }} of series churned between the 15m and 30m cardinality windows, exceeding the 10% threshold.'

...
```

你可以在我们的 [VictoriaMetrics Grafana Playground](https://play-grafana.victoriametrics.com/alerting/list)
中在线查看 cardinality 告警。查看 “cardinality” 与 “cardinality.recording” 两个分组。

VictoriaMetrics Grafana Playground 中的 Grafana
[datasource-managed alerts](https://docs.victoriametrics.com/guides/vmalert-datasource-managed-alerts-grafana/)。

下图示意两类告警所关注的曲线形态差异——高 cardinality 是「基线抬高」，高 churn 是「频繁替换」：

```
   高 cardinality（基线过高）            高 churn（series 快速换血）
   series 数                              series 集合
   ▲  ─────────────────────              ▲   ╱╲    ╱╲    ╱╲
   │ ─────────────────────              │  ╱  ╲  ╱  ╲  ╱  ╲
   │ ─────────────────────              │ ╱    ╲╱    ╲╱    ╲
   │ ─────────────────────              │──────────────────────▶ 时间
   └──────────────────────▶ 时间        每次替换都意味着旧 series
    稳定但一直很高 →                     停止更新、新 series 开始索引
    25k > 20k 阈值 → 告警                30m 与 15m 窗口差 >10% → 告警
```

## 结论

如果你已经在使用 Prometheus 兼容的 pipeline，vmestimator 能以极少的额外活动部件嵌入现有工作流。它对
cardinality 的增长提供早期预警，并帮助做长期容量规划。

## 常见问题

### vmestimator 与 Prometheus 兼容吗？

兼容。vmestimator 导出 Prometheus 兼容的 metric，并且兼容任何能以 Prometheus remote write v1 格式发送数据的
客户端。所以你可以像抓取其他 target 一样抓取它，并把结果用在基于 PromQL 的 dashboard 与告警中。

### 使用 vmestimator 需要 vmalert 与 VictoriaMetrics 吗？

不需要。vmestimator 可以独立运行并通过 HTTP 暴露 metric，但搭配 vmalert 与 VictoriaMetrics 会让它有用得多——
你可以存储、查询、可视化 cardinality 估算并对其告警。

### vmestimator 解决了什么问题？

它通过在源头实时估算 cardinality，帮助你跨任意 label 维度尽早发现 cardinality 增长。这使它既适合跟踪趋势，
也适合对突变触发告警。

### 我可以用 vmestimator 监控什么？

你可以跨任意 label 维度跟踪 cardinality，包括全局、按 metric 名称、按 job、按 tenant，以及通过 churn 估算
跟踪随时间的变化。

### 如何运行 vmestimator？

你可以从 GitHub [下载二进制](https://github.com/VictoriaMetrics/vmestimator/releases)、从源码构建，或以
Docker 容器运行。vmestimator 从 `streams.yaml` 文件读取配置，你在其中选择估算间隔、分组 label 与相关选项。
你可以用示例配置启动它，抓取导出的 `cardinality_estimate` metric，并与 Grafana 和 vmalert 搭配来可视化趋势、
对尖峰告警。

### vmestimator 与 VMUI 里的 Cardinality Explorer 有何区别？

VMUI 自带 [cardinality explorer](https://docs.victoriametrics.com/victoriametrics/vmestimator/#cardinality-explorer)
视图；vmestimator 是它的补充而非替代。

vmestimator 只为预定义的 label 分组估算 cardinality，但做得高效且实时，因此适合监控与告警。而 Cardinality
Explorer 可以分析任意 label 组合的 cardinality，但这些查询更昂贵，也不提供历史趋势。这使它更适合临时调查
与深入分析。

它们在 pipeline 的不同位置测量 cardinality。vmestimator 在源头、摄入之前估算，而 Cardinality Explorer 反映的
是已经存入数据库的数据的 cardinality。源头侧的 cardinality 可以聚合，而跨集群存储节点的 cardinality 无法聚合。

- [performance](https://victoriametrics.com/blog/tags/performance/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [Grafana](https://victoriametrics.com/blog/tags/grafana/)
- [VictoriaMetrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [alerting](https://victoriametrics.com/blog/tags/alerting/)
- [cardinality](https://victoriametrics.com/blog/tags/cardinality/)
- [monitoring tools](https://victoriametrics.com/blog/tags/monitoring-tools/)
- [scalability](https://victoriametrics.com/blog/tags/scalability/)
- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [vmalert](https://victoriametrics.com/blog/tags/vmalert/)

---

## 总结

**关键结论**

- 例如，要以 15 分钟间隔估算 全局 cardinality
- 例如，下面的查询展示了 15 分钟 区间上的全局估算（你可以直接在 VictoriaMetrics Playground 中试一下）
- 例如，第一条告警在按 job 的 cardinality 于 30 分钟区间内超过 20,000 时触发

**行文脉络**

- 什么时候 cardinality 会变成问题
- 发布 vmestimator
- vmestimator 如何工作
- 上手 vmestimator
- 用 vmalert 告警
- 结论
- 常见问题

*（本段由正文结构与核心要点自动整理。）*
