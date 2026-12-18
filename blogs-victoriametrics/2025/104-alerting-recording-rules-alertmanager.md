# Prometheus 告警入门：规则、Recording Rules 与 Alertmanager

> 原文标题：Prometheus Alerting 101: Rules, Recording Rules, and Alertmanager
> 原文链接：https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/
> 发布日期：2025-03-18

---


## 核心要点

- 一条告警规则，当 CPU 使用率超过 80% 且持续 5 分钟以上时触发
- repeat_interval 的工作方式略有不同。它保证即使毫无变化，告警也会每 4 小时重发一次，从上一次发送的时间算起
- 假设你需要在某台服务器的 CPU 使用率超过 80% 且持续 5 分钟以上时告警，它长这样
- 例如，如果你有 10 个实例但只有 3 个的 CPU 使用率超过 80%，这条查询只会返回那 3 个实例
- 如果 CPU 持续超过 80% 达 5 分钟以上（for: 5m），HighCPUUsage 告警就会触发，并向 Alertmanager 发送通知

## 导读

一条告警规则，当 CPU 使用率超过 80% 且持续 5 分钟以上时触发；repeat_interval 的工作方式略有不同。它保证即使毫无变化，告警也会每 4 小时重发一次，从上一次发送的时间算起；假设你需要在某台服务器的 CPU 使用率超过 80% 且持续 5 分钟以上时告警，它长这样。全文分 5 个小节展开。

---

本文是基础监控系列的一部分，该系列致力于为初学者与有经验的用户厘清监控概念：

1. [Counter、Gauge、Histogram 与 Summary](https://victoriametrics.com/blog/prometheus-monitoring-metrics-counters-gauges-histogram-summaries/)
2. [即时查询与范围查询详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)
3. [函数、子查询、操作符与修饰符](https://victoriametrics.com/blog/prometheus-monitoring-function-operator-modifier/)
4. 告警规则、Recording Rules 与 Alertmanager（我们在这里）

## 规则（Rules）

规则是一条表达式，它以指定间隔周期性地对数据源求值。表达式用查询语言编写（如 PromQL、[MetricsQL](https://docs.victoriametrics.com/metricsql/) 或 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/)），定义要检索与分析哪些数据。

### 告警规则

告警规则帮助发现系统中的问题，并在满足特定条件时发送告警。这些告警会送到 Alertmanager，由它负责通过邮件、Slack 或其他告警通道通知你。

假设你需要在某台服务器的 CPU 使用率超过 80% 且持续 5 分钟以上时告警，它长这样：

```
alert: HighCPUUsage
expr: avg by (instance) (rate(cpu_usage[5m])) > 80
for: 5m
labels:
  severity: critical
annotations:
  summary: "High CPU usage detected"
  description: "Instance {{ $labels.instance }} has been using {{ $value }}% CPU for over 5 minutes."
```

这里发生了什么？表达式 `avg by (instance) (rate(cpu_usage[5m])) > 80` 计算每个实例在过去 5 分钟的平均 CPU 使用率，并且只返回值大于 80 的时间序列。

例如，如果你有 10 个实例但只有 3 个的 CPU 使用率超过 80%，这条查询只会返回那 3 个实例。

告警系统会为**每一条**这样的时间序列创建**独立的告警**，每条告警的 `{{ $value }}` 字段中包含实际的 CPU 使用率数值。

告警系统周期性执行这项检查。如果 CPU 持续超过 80% 达 5 分钟以上（`for: 5m`），`HighCPUUsage` 告警就会触发，并向 Alertmanager 发送通知：

到达 Alertmanager 之前的告警状态变迁

随后 Alertmanager 用标签来组织与路由告警。你可能有一个 `team` 标签来指明谁该处理这条告警——比如 `db`、`backend` 或 `security`。据此，告警可以被送到正确的 Slack 频道，例如 `#alert-db-team`。

标签也有助于其他操作，比如为某些团队静音告警。annotations 部分添加更多细节，比如哪个实例 CPU 打高、高了多少。

一旦 CPU 使用率回落到正常（表达式求值结果没有时间序列），告警系统会向 Alertmanager 发送一条已恢复消息：

Alertmanager 收到恢复状态更新

此时你会收到一条通知，告诉你一切恢复正常。但规则本身并不会停止——它继续按固定间隔求值，条件再次满足时你还会被通知。

当然，也存在实例 CPU 使用率很高却没有触发告警的场景。

假设它持续了 4 分钟，但在 4:01 时 CPU 使用率降到 80% 以下。这种情况下告警会失活，什么也不会发生：

告警生命周期的失活

### Recording Rules

Recording rules 帮助把常用计算的结果，通过 remote write 机制存进 VictoriaMetrics（或其他存储系统）。不必一次又一次跑同样的复杂查询，系统只计算一次并把结果存成一条新的时间序列。

我们在上一节已经用过一条查询来获取每个实例的平均 CPU 使用率。现在把它变成一条 recording rule：

```
record: instance:cpu_usage:avg5m
expr: avg by (instance) (rate(cpu_usage[5m]))
```

系统定期运行这条查询，生成一个即时向量，其中保存每个实例过去 5 分钟的平均 CPU 使用率。随后告警系统通过 remote write 机制把这个向量以 `instance:cpu_usage:avg5m` 为名写入监控系统。

如果向量和查询听起来陌生，请参阅[即时查询与范围查询详解](https://victoriametrics.com/blog/prometheus-monitoring-instant-range-query/)。

这条时间序列一旦被存储，就可以在需要时用于仪表盘或告警，而无需每次都重新计算原始查询。

## 模板（Templates）

模板化让动态值可以插入告警消息（annotations）。这有助于更好地格式化消息、引用标签/数值/时间戳等告警细节，甚至能在 annotation 里做基本的逻辑或计算。

与其写一条固定不变的告警消息：

```
annotations:
  description: "CPU usage is high."
```

不如用模板把有意义的值放进消息：

```
annotations:
  description: "Instance {{ $labels.instance }} has CPU usage 
  of {{ $value }}% for {{ $for }} from {{ $activeAt}}."
```

模板格式使用 `{{ $labels.instance }}` 这类占位符动态插入时间序列标签中的实例名，`{{ $value }}` 显示实际指标值，`{{ $for }}` 表示条件已持续多长时间。如果包含 `{{ $activeAt }}`，它会显示告警开始的确切时间戳。

模板支持的东西不少，甚至包括 `humanize`、`jsonEscape` 与 `toTime` 这类函数。完整列表请见 [vmalert - Templating](https://docs.victoriametrics.com/vmalert/#templating)。

## 组（Groups）

前面提到系统按固定间隔运行规则，但真正决定这个节奏的是什么？是*组*。

组是一批一起运行的相关告警规则与 recording rules 的集合。每个组有唯一名称并遵循特定间隔。把一切串起来，下面是一个 CPU 监控组的例子，它检查高 CPU 使用率并存储计算出的均值：

```
groups:
  - name: cpu-monitoring
    interval: 1m
    rules:
      - record: instance:cpu_usage:avg5m
        expr: avg by (instance) (rate(cpu_usage[5m]))

      - alert: HighCPUUsage
        expr: instance:cpu_usage:avg5m > 80
        for: 5m
        labels:
          severity: critical
        annotations:
          description: "Instance {{ $labels.instance }} has high CPU usage for over 5 minutes."

      - alert: HighCPUOffHours
        expr: (hour() >= 0 and hour() < 6) and instance:cpu_usage:avg5m > 50
        for: 15m
        labels:
            severity: warning
        annotations:
            description: "Instance {{ $labels.instance }} has CPU usage above 50% during off-hours (midnight to 6 AM). Unexpected load detected."
```

这个 `cpu-monitoring` 组每 1 分钟运行一次，包含三条规则：

- 一条 recording rule，计算并存储每个实例的平均 CPU 使用率为 `instance:cpu_usage:avg5m`。
- 一条告警规则，当 CPU 使用率超过 80% 且持续 5 分钟以上时触发。
- 另一条告警，关注在预期低负载时段（午夜到 6 点）出现异常高 CPU 使用率的情况。

那么组的用处体现在哪？

一大优势是控制规则何时运行。每个组有自己的求值间隔，决定系统多久检查一次组内规则。默认情况下，组内规则按顺序一条接一条运行。

有时这些规则串行执行耗时过长，甚至可能超过求值间隔。这种情况下，最好通过添加 `concurrency` 参数并行运行它们：

```
groups:
  - name: cpu-monitoring
    interval: 1h
    concurrency: 10
```

求值时间会与组的间隔对齐（除非 `eval_alignment: false`）。例如，如果间隔设为 1 小时，该组会在每个整点运行（如 01:00、02:00、03:00）。

但如果需要改为在半点运行，可以调整 `eval_offset` 参数：

```
groups:
  - name: cpu-monitoring
    interval: 1h
    eval_offset: 30m
```

有了这个设置，组内规则总会在每小时的 30 分执行（如 01:30、02:30、03:30，以此类推）。更多配置选项细节见 [vmalert - Groups](https://docs.victoriametrics.com/vmalert/#groups)。

## Alertmanager

Alertmanager 负责处理、加工与投递来自 vmalert 的告警。与其用每条告警的独立通知轰炸工程师，它对告警进行分组、去重、静音与路由，以维持秩序。

### 路由

当一条告警到达 Alertmanager，它会经过一个路由流程，根据标签决定该送往何处。路由树帮助决定哪个 receiver 收到该告警：

```
route:
  receiver: 'team-email'
  routes:
  - receiver: 'engineer-pager'
    matchers:
      - severity="critical" 
    continue: true
  - receiver: 'team-leader-pager'
    matchers:
      - severity="critical"
      - priority="high"
```

上面的配置包含 3 个发送告警的通道。默认 receiver 是 `team-email`，而 `engineer-pager` 与 `team-leader-pager` 处理特定情况：

- 带 `severity="critical"` 标签的告警送往值班工程师。
- 如果告警同时是 `severity="critical"` 与 `priority="high"`，它也会送到团队负责人。
- 任何不满足这些条件的告警作为兜底进入 `team-email`。

要注意的关键一点是 `continue: true` 这一行。没有它，高优先级的 critical 告警不会到达团队负责人，因为第一条规则已经把它们截获了。

### 分组与去重

告警被路由之后会被分组，以避免不必要的噪音。不是为 50 台故障服务器各发一条通知，而是把它们打包成一条消息，例如“50 台服务器 CPU 使用率过高：server-1 (99%)、server-2 (100%)、server-3 (96%)……”

共享相同分组标签的告警会被合并为一条通知：

```
route:
  group_by: ['alertname']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  receiver: operations-email
```

这条路由按名称（比如 `HighCPUUsage`）对告警分组，使它们一起发送。当新告警出现时，Alertmanager 不会立即发送通知。它会等待 30 秒（`group_wait`）以收集更多告警，再发送第一条通知。

30 秒后首条通知发出，之后 Alertmanager 每 5 分钟（`group_interval`）检查一次更新。

如果有新告警加入或已有告警恢复，会再发一条通知。如果 4 小时（`repeat_interval`）内毫无变化，它会重发上一条通知作为提醒：

Group wait、interval 与 repeat 的时间节奏

注意：`group_interval` 与 `repeat_interval` 的区别

- `group_interval` 设定 Alertmanager 在一个通知周期内多久检查一次新增或恢复的告警——即 5m30s、10m30s、15m30s 等。若有变化就发送更新。
- `repeat_interval` 的工作方式略有不同。它保证即使毫无变化，告警也会每 4 小时重发一次，*从上一次发送的时间算起*。

分组也可以通过添加子路由来微调：

```
route:
  group_by: ['alertname']
  ...
  routes:
    - matchers:
        - severity="critical"
      receiver: sre-pager
      group_by: ['environment', 'cluster']
```

这个配置进一步按 `environment` 与 `cluster` 拆分告警，更容易定位问题出在哪：

按 environment 与 cluster 分组的告警

### 抑制（Inhibition）

去重之后，告警会经历抑制。这一步根据是否存在其他更重要的告警，判断某条告警是否应被压制。

被抑制的告警并没有消失——它仍会出现在 Alertmanager UI 中——但它不会触发通知，因为它被视为更大问题的一个症状，而那个更大的问题已经被通知过了。

另一个常见例子是压制依赖服务的告警：

```
inhibit_rules:
  - source_match:
      service: 'kafka_producer'
    target_match:
      service: 'kafka_consumer'
    equal: ['environment', 'topic']
```

如果 Kafka producer 出问题，同一 environment 与 topic 下 Kafka consumer 的告警会被临时忽略。这让通知聚焦于根因，而不是用后续失败淹没工程师。

### 静音（Silencing）

静音在不改动告警规则或配置的前提下，让特定告警的通知沉默。静音通常通过 Alertmanager UI、API 或命令行工具（`amtool`）施加。

每个静音包含：

- 定义静音哪些告警的 matchers
- 开始时间与结束时间
- 说明创建原因的注释
- 设置者的名字

要在 15:00 到 17:00 之间静音所有 `HighCPUUsage` 告警，用这个：

```
curl -X POST -H "Content-Type: application/json" -d '{
  "matchers": [
    {
      "name": "alertname",
      "value": "HighCPUUsage",
      "isRegex": false,
      "isEqual": true
    }
  ],
  "startsAt": "2023-05-01T15:00:00Z",
  "endsAt": "2023-05-01T17:00:00Z",
  "createdBy": "phuong.le",
  "comment": "Silencing during scheduled maintenance"
}' http://alertmanager:9093/api/v2/silences
```

### 发送通知

这一步负责把告警投递给外部系统并处理途中的失败。

此刻 Alertmanager 已经完成告警的处理、过滤与分组。系统知道哪个 receiver 该收到通知，无论是邮件、Slack 频道还是 PagerDuty 服务。

Alertmanager 也用模板来正确格式化消息。前面模板用于告警规则中自定义 annotations。Alertmanager 配置里同样有模板来塑造最终通知：

```
receivers:
  - name: 'slack'
    slack_configs:
      - channel: '#alerts'
        title: '{{ .CommonAnnotations.summary }}'
        text: |
          {{ if .CommonAnnotations.description }}*Description:* {{ .CommonAnnotations.description }}{{ end }}
          {{ if .CommonAnnotations.runbook }}*Runbook:* {{ .CommonAnnotations.runbook }}{{ end }}
```

通知被分为 'firing' 与 'resolved' 两类告警。

发送消息时，Alertmanager 会把告警组织进这两个类别。模板随后可以用 `.Alerts.Firing` 与 `.Alerts.Resolved` 把这些信息包含进消息。

是否包含已恢复的告警取决于 receiver 的配置。每个 receiver 都有一个 `send_resolved` 设置来控制：

```
receivers:
  - name: 'slack'
    slack_configs:
      - channel: '#alerts'
        send_resolved: true
```

多数服务会在告警恢复时发送通知，但有些不会：

- **默认为 `true`**：Discord、Email、PagerDuty、Slack、Telegram
- **默认为 `false`**：Webhook、VictorOps、Jira

最后一点——当一条告警恢复时，Alertmanager 不会立即发送通知。它会等到下一个通知周期，其依据是 `group_interval`。

> 💡 **译注**：Prometheus 告警体系中「规则」与「Alertmanager」是两个独立进程：vmalert/Prometheus 只负责**求值**（expression 为真则产生 firing 状态），Alertmanager 只负责**通知编排**（路由、分组、抑制、静音）。之所以要拆开，是因为求值需要靠近数据源、可水平扩展，而通知编排需要全局唯一的视图——否则「50 台机器同时挂」就会变成 50 条重复通知，或者抑制关系无法跨实例生效。

下图串起一条告警从求值到送达的完整路径：

```
  ┌──────────────────────────── vmalert / Prometheus ───────────────────────────┐
  │  ① group（interval=1m）                                                     │
  │     ├─ recording rule: instance:cpu_usage:avg5m ──remote write──▶ 时序库    │
  │     └─ alerting rule:  expr > 80                                           │
  │            pending ──(for: 5m 持续为真)──▶ firing                          │
  │            firing  ──(expr 无结果)──────▶ resolved                         │
  └──────────────────────────────┬─────────────────────────────────────────────┘
                                 │ 推送告警（含 labels + annotations）
                                 ▼
  ┌────────────────────────── Alertmanager ────────────────────────────────────┐
  │  ② Routing    severity=critical ──▶ engineer-pager（continue: true）       │
  │               severity=critical ∧ priority=high ──▶ team-leader-pager      │
  │               其余 ──▶ team-email（兜底）                                  │
  │  ③ Grouping   group_by=[alertname] / group_wait 30s / group_interval 5m    │
  │  ④ Inhibition kafka_producer 报警时压制 kafka_consumer 的衍生告警          │
  │  ⑤ Silencing  按 matcher + 时间窗临时静音（amtool / API）                  │
  │  ⑥ Notification  模板渲染 firing / resolved ──▶ Slack、Email、PagerDuty    │
  └────────────────────────────────────────────────────────────────────────────┘
```

## 关于我们

我们提供高性价比、可扩展的监控与日志方案，大多数用户都满意。更多信息请查看 [VictoriaMetrics](https://docs.victoriametrics.com/)。

如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [indexdb](https://victoriametrics.com/blog/tags/indexdb/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- 一条告警规则，当 CPU 使用率超过 80% 且持续 5 分钟以上时触发
- repeat_interval 的工作方式略有不同。它保证即使毫无变化，告警也会每 4 小时重发一次，从上一次发送的时间算起
- 假设你需要在某台服务器的 CPU 使用率超过 80% 且持续 5 分钟以上时告警，它长这样

**行文脉络**

- 规则（Rules）
- 模板（Templates）
- 组（Groups）
- Alertmanager
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
