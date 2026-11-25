# 如何用 Netdata Agent 配合 VictoriaMetrics 做监控

> 原文标题：How to use VictoriaMetrics for monitoring with Netdata Agent
> 原文链接：https://victoriametrics.com/blog/using-victoriametrics-and-netdata/
> 发布日期：2023-05-08

---


## 核心要点

- 默认情况下 Netdata Agent 以 1s 间隔采集指标。可以按这份关于如何优化 Netdata Agent 性能的指南来修改
- 它可以零配置地发现并采集指标，提供快速、简便的系统监控方式
- 在零配置的情况下，该 agent 就已经能够发现主机系统指标、实时可视化它们，并提供告警与异常检测
- 高效地长期存储采集到的指标
- 它易于安装与使用，并开箱提供许多有用的指标

## 导读

默认情况下 Netdata Agent 以 1s 间隔采集指标。可以按这份关于如何优化 Netdata Agent 性能的指南来修改；它可以零配置地发现并采集指标，提供快速、简便的系统监控方式；在零配置的情况下，该 agent 就已经能够发现主机系统指标、实时可视化它们，并提供告警与异常检测。全文分 7 个小节展开。

---

## 什么是 Netdata Agent？

[Netdata Agent](https://github.com/netdata/netdata) 是一个开源监控 agent，能够从多种来源采集指标并实时可视化它们。它可以零配置地发现并采集指标，提供快速、简便的系统监控方式。

## Netdata Agent 的优势是什么？

部署 Netdata Agent 并开始观察系统指标极其简单。在零配置的情况下，该 agent 就已经能够发现主机系统指标、实时可视化它们，并提供告警与异常检测。Netdata Agent 还能[发现并采集主流 Prometheus exporter 的指标](https://learn.netdata.cloud/docs/getting-started#collect-metrics-from-prometheus-endpoints)。

## 为什么应该用 VictoriaMetrics 作为 Netdata Agent 指标的长期存储？

虽然 Netdata Agent 非常适合实时监控，但用 VictoriaMetrics 作为 Netdata Agent 指标的长期存储可以：

- 高效地长期存储采集到的指标；
- 利用 VictoriaMetrics 的特性，如 [downsampling](https://docs.victoriametrics.com/victoriametrics/#downsampling) 与 [retention filters](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#retention-filters)，让长期数据的处理更轻松；
- 把 Netdata Agent 指标纳入一个集中管理的监控系统，其[告警](https://docs.victoriametrics.com/victoriametrics/vmalert/)与[认证](https://docs.victoriametrics.com/victoriametrics/vmauth/)都在同一套生态内管理；
- 用 [MetricsQL](https://docs.victoriametrics.com/metricsql/) 把 Netdata Agent 指标与其他数据源一起查询。

## 如何把 VictoriaMetrics 配置为 Netdata Agent 指标的长期存储？

前提条件是已安装并运行 Netdata Agent。安装说明请参阅 Netdata Agent [文档](https://learn.netdata.cloud/docs/agent/packaging/installer)。

VictoriaMetrics 可以通过两种方式接收来自 Netdata Agent 的指标：使用 [remote write](https://docs.victoriametrics.com/victoriametrics/#prometheus-setup)，或使用 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 从 Netdata Agent 抓取指标。

> 💡 **译注**：Netdata Agent 与 Prometheus 生态的模型差异，是理解这篇文章的关键。Netdata 的原生模型是「每秒采集一次、指标名自带 `dimension` label、按 1s 粒度实时展示」，本质上是一个面向实时可视化的 agent；而 VictoriaMetrics 是面向长期存储的 TSDB，鼓励更大的 scrape 间隔与更强的压缩。因此两者的集成重点不在于「能不能连上」，而在于「采集频率与可靠性如何取舍」——这正是原文随后讨论的两个限制（无失败缓冲、默认 1s 间隔）的由来。

### 使用 remote write

要在 Netdata Agent 中启用 remote write，请在 Netdata Agent 配置文件（可在 Netdata Agent 配置目录下用 `./edit-config exporting.conf` 访问）中加入以下内容：

对于 VictoriaMetrics 单机版：

```
[prometheus_remote_write:my_instance]
enabled = yes
destination = victoriametrics:8429
remote write URL path = /api/v1/write
```

对于 VictoriaMetrics 集群版：

```
[prometheus_remote_write:my_instance]
enabled = yes
destination = vminsert:8480
remote write URL path = /insert/0/api/v1/write
```

请注意，集群版的 URL 格式使用 `/insert/<accountID>` 前缀。`<accountID>` 用于把指标路由到 VictoriaMetrics 集群中对应的租户。细节请参阅 [VictoriaMetrics URL 格式文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#url-format)。

不要忘记把 `victoriametrics` 或 `vminsert` 替换为 VictoriaMetrics 实例的真实主机名。这会指示 Netdata Agent 使用 Prometheus remote write 协议，把指标发送到 VictoriaMetrics 的 8429 端口（单机版）或 8480 端口（集群版）。

注意使用 remote write 时存在以下限制：

- remote write 导出连接器不支持失败时缓冲。这意味着如果 VictoriaMetrics 宕机，Netdata Agent 将无法把指标发给它，而会直接丢弃。参见[失败时缓冲](https://learn.netdata.cloud/docs/exporting-data/prometheus/prometheus-remote-write#notes)的说明。
- 默认情况下 Netdata Agent 以 1s 间隔采集指标。可以按[这份](https://learn.netdata.cloud/docs/deployment-in-production/how-to-optimize-the-netdata-agent-s-performance#global)关于如何优化 Netdata Agent 性能的指南来修改。

为了提高指标投递的可靠性，可以把 vmagent 作为 remote write 的目标。细节见[如何向 vmagent 推送数据](https://docs.victoriametrics.com/victoriametrics/vmagent/#how-to-push-data-to-vmagent)文档。

### 使用 vmagent 从 Netdata Agent 抓取指标

要用 vmagent 从 Netdata Agent 抓取指标，需要在 vmagent 配置文件中加入以下内容：

```
   - job_name: 'netdata'
     metrics_path: /api/v1/allmetrics
     params:
       format: [ prometheus ]
     static_configs:
       - targets:
           - 'netdata:19999'
           - 'netdata2:19999'
           - 'netdata3:19999'
```

其中 `netdata` 是 Netdata Agent 实例的主机名。

用 vmagent 从 Netdata Agent 抓取指标，可以利用 vmagent 的[数据缓冲](https://docs.victoriametrics.com/victoriametrics/vmagent/#features)特性——也就是说，如果 VictoriaMetrics 不可达，vmagent 会缓冲指标，并在其恢复可达后把这些指标发送过去。

下图示意两种接入方式的数据流向与可靠性差异：

```
   方式一：Netdata Agent ──remote write──▶ VictoriaMetrics
   ┌────────────────┐  Prometheus remote write  ┌──────────────────────┐
   │ Netdata Agent  │──────────────────────────▶│ VictoriaMetrics      │
   │  :19999 采集   │   destination=:8429       │  :8429 (单机)        │
   │  1s 间隔       │   /api/v1/write           │  或 vminsert:8480    │
   └────────────────┘                           └──────────────────────┘
        ✗ 失败无缓冲：VictoriaMetrics 宕机 → 指标直接丢弃

   方式二：Netdata Agent ◀──scrape── vmagent ──remote write──▶ VictoriaMetrics
   ┌────────────────┐  /api/v1/allmetrics  ┌─────────────┐  ┌──────────────────┐
   │ Netdata Agent  │◀─────────────────────│   vmagent   │─▶│ VictoriaMetrics  │
   │  :19999        │  format=prometheus   │  持久化队列  │  └──────────────────┘
   └────────────────┘                      └─────────────┘
                                            ✓ 失败时缓冲在磁盘/内存
                                            ✓ 恢复后重放，不丢数据
                                            ✓ 可做 relabeling / 多副本

   两种方式都写同一个 TSDB，查询侧（Grafana / vmalert）完全一致
```

## 如何配置 Grafana 来可视化 Netdata 指标？

一旦 Netdata Agent 指标进入 VictoriaMetrics，就可以用 Grafana 来可视化它们。要做到这一点，需要在 Grafana 中添加 VictoriaMetrics 作为数据源，然后从 Grafana dashboard 仓库导入 [Netdata Agent dashboard](https://grafana.com/grafana/dashboards/12279-netdata/)。

## 用 Netdata Agent 指标做告警

来自 Netdata Agent 的指标可以通过 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 用于告警。例如，下面的 vmalert 配置可用于基于 Netdata Agent 指标的基础告警（规则来自[这份](https://learn.netdata.cloud/docs/exporting-data/prometheus/#prometheus-alerts-for-netdata-metrics)指南）：

```
groups:
  - name: nodes
    rules:
      - alert: node_high_cpu_usage_70
        expr: sum(sum_over_time(netdata_system_cpu_percentage_average{dimension=~"(user|system|softirq|irq|guest)"}[10m])) by (job) / sum(count_over_time(netdata_system_cpu_percentage_average{dimension="idle"}[10m])) by (job) > 70
        for: 1m
        annotations:
          description: '{{ $labels.job }} on ''{{ $labels.job }}'' CPU usage is at {{ humanize $value }}%.'
          summary: CPU alert for container node '{{ $labels.job }}'

      - alert: node_high_memory_usage_70
        expr: 100 / sum(netdata_system_ram_MB_average) by (job)
          * sum(netdata_system_ram_MB_average{dimension=~"free|cached"}) by (job) < 30
        for: 1m
        annotations:
          description: '{{ $labels.job }} memory usage is {{ humanize $value}}%.'
          summary: Memory alert for container node '{{ $labels.job }}'

      - alert: node_low_root_filesystem_space_20
        expr: 100 / sum(netdata_disk_space_GB_average{family="/"}) by (job)
          * sum(netdata_disk_space_GB_average{family="/",dimension=~"avail|cached"}) by (job) < 20
        for: 1m
        annotations:
          description: '{{ $labels.job }} root filesystem space is {{ humanize $value}}%.'
          summary: Root filesystem alert for container node '{{ $labels.job }}'

      - alert: node_root_filesystem_fill_rate_6h
        expr: predict_linear(netdata_disk_space_GB_average{family="/",dimension=~"avail|cached"}[1h], 6 * 3600) < 0
        for: 1h
        labels:
          severity: critical
        annotations:
          description: Container node {{ $labels.job }} root filesystem is going to fill up in 6h.
          summary: Disk fill alert for Swarm node '{{ $labels.job }}'
```

下图示意 Netdata 指标从采集到告警的完整链路：

```
   ┌──────────────────────────────────────────────────────────────────┐
   │  采集层                                                          │
   │  Netdata Agent  ──(1s / 可调)──▶  netdata_system_* 指标          │
   └───────────────────────────┬──────────────────────────────────────┘
                               │ remote write 或 vmagent scrape
                               ▼
   ┌──────────────────────────────────────────────────────────────────┐
   │  存储层                                                          │
   │  VictoriaMetrics  ── downsampling ──▶ 长期低成本保留             │
   │                   ── retention filters ──▶ 按 tenant/前缀淘汰    │
   └───────────────────────────┬──────────────────────────────────────┘
                               │ MetricsQL
              ┌────────────────┴────────────────┐
              ▼                                 ▼
   ┌────────────────────────┐      ┌────────────────────────────────┐
   │  可视化               │      │  告警                          │
   │  Grafana               │      │  vmalert                       │
   │  + Netdata dashboard   │      │  (id: 12279)                   │
   │  (id: 12279)           │      │  rules: node_high_cpu_usage_70 │
   └────────────────────────┘      │         node_high_memory_...   │
                                   │         predict_linear(...)    │
                                   └────────────────────────────────┘
```

## 结论

Netdata Agent 是基础设施与应用监控的好工具。它易于安装与使用，并开箱提供许多有用的指标。它还能自动发现大量指标，因此无需配置任何东西即可开始采集。

把它与 VictoriaMetrics 一起使用，可以把指标存储在集中位置，并用与其他来源指标相同的工具进行告警与可视化。

---

## 总结

**关键结论**

- 默认情况下 Netdata Agent 以 1s 间隔采集指标。可以按这份关于如何优化 Netdata Agent 性能的指南来修改
- 它可以零配置地发现并采集指标，提供快速、简便的系统监控方式
- 在零配置的情况下，该 agent 就已经能够发现主机系统指标、实时可视化它们，并提供告警与异常检测

**行文脉络**

- 什么是 Netdata Agent？
- Netdata Agent 的优势是什么？
- 为什么应该用 VictoriaMetrics 作为 Netdata Agent 指标的长期存储？
- 如何把 VictoriaMetrics 配置为 Netdata Agent 指标的长期存储？
- 如何配置 Grafana 来可视化 Netdata 指标？
- 用 Netdata Agent 指标做告警
- 结论

*（本段由正文结构与核心要点自动整理。）*
