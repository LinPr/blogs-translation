# vmalert：让你的监控发挥到极致（Tech Talk 配套文章）

> 原文标题：vmalert: Maximize Your Monitoring (Tech Talk Companion)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-tech-talk-stream-vmalert-maximize-your-monitoring/
> 发布日期：2025-05-22

---


## 核心要点

- 规则被整齐地组织进 group。每个 group 可以有自己的求值间隔和其他特定设置。比如你可以每分钟检查一次网站可用性，但用 5 分钟窗口求值应用的错误率
- 1. 开始：先在 Cloud 里创建一个 VictoriaMetrics 实例
- 2. 发送数据：指标可以来自各种地方
- 3. 配置 Notifier：在 Cloud UI 里配置 notifier（例如 Slack）
- 4. 监视你的告警：一旦告警条件成立且 for 时长过去，告警就会 firing

## 导读

受够了一直盯着仪表盘、不停寻找故障迹象？在今天这种数据量下，手工翻查 metrics 和 logs 根本无法扩展。这正是有效告警的用武之地。它是可靠可观测性策略的基石，能让团队从焦虑地盯梢问题，转为主动解决问题——而且往往在影响用户之前就解决掉。（全文分 5 个小节展开。）

---

作为最近一期 VictoriaMetrics Tech Talk [「vmalert - Maximize Your Monitoring」](https://www.youtube.com/watch?v=zpjBSZ8TkGU) 的后续，我们将深入探讨 `vmalert` 这个让主动式监控成为可能的强大工具。我们还会带你走一遍在 VictoriaMetrics Cloud 里配置告警的流程，展示我们为你所有监控冒险提供简单、可靠、高效的诚意。

有效告警是任何可靠可观测性策略的基石——除非你能让别人来操心这件事，那种情况下你也不会在读这篇文章了。它让我们从焦虑地盯仪表盘，转向主动解决问题，而且通常在影响用户之前。

## 为什么要费心做告警？

说实话，我们快被数据淹了！Metrics、logs、traces 不断涌入，蕴含**潜在**的宝藏信息。但手工筛选这些数据、或者死盯仪表盘，根本无法扩展。正如我们的解决方案工程师 Mathias 在分享中所说：仪表盘非常适合可视化，而告警让你能够「稍微从工作中抽离出来，只在出问题的时候收到通知」。VictoriaMetrics Cloud 产品负责人 [Jose Gomez-Selles](https://victoriametrics.com/authors/jose-gomez-selles/) 也有同感，他强调告警几乎是可观测性本身的支柱，因为说白了「你不会想一直盯着当前状况看」。

## vmalert 入门：Recording Rule 与 Alerting Rule

那么 vmalert 是什么？它是 VictoriaMetrics 生态中专用的 ruler 组件。可以把它想成为了你的监控查询而生的智能 cron 调度器。它主要有两个职责：

#### 1. Recording Rule

这类规则按固定间隔运行指定查询，并把结果作为全新的 time series 写回 VictoriaMetrics。

vmalert 最酷的一点是灵活性：它可以从 VictoriaMetrics 本身、任何兼容 Prometheus 的 remote read URL，甚至 VictoriaLogs 查询指标。

这在「从日志生成指标」时极为方便。例如，你可以配置 recording rule 解析 Nginx 或 Apache 的访问日志、计算错误率，并把这些存成指标。这非常高效，因为存聚合后的 time series 通常比长期保留海量原始日志数据划算得多。

#### 2. Alerting Rule

alerting rule 不只是存查询结果，而是对查询求值，检查系统与服务的健康状态。基本思路是：**如果查询返回了数据，就说明告警条件成立**。

告警会经历几个状态：

- **OK**：条件不成立（查询没有返回数据）。
- **Pending**：告警表达式已经命中（例如越过阈值），但还没有持续满足配置的 `for` 时长。如果告警里没有 `for` 参数，这个状态会被直接跳过——所以像异常登录这类紧急告警会立即触发。
- **Firing**：阈值与 `for` 时长都满足了。此时 vmalert 会向已配置的 Alertmanager 实例发送通知。告警定义里的 `for` 参数是你防止「抖动告警」（firing 与 resolved 之间来回跳）的好朋友，抖动很快就会导致告警疲劳——没人想要那个！

## 配置 vmalert（自管理方式）

正如 Tech Talk 中演示的，如果你自己运维 VictoriaMetrics，你会通过规则文件（通常是 YAML）来配置 vmalert。更多信息请见我们的[文档](https://docs.victoriametrics.com/victoriametrics/vmalert/#quickstart)以及[社区](https://victoriametrics.com/community/)。

### 配置要点：

- **规则文件与分组（Rule Files and Groups）：**
  - 规则被整齐地组织进 group。每个 group 可以有自己的求值间隔和其他特定设置。比如你可以每分钟检查一次网站可用性，但用 5 分钟窗口求值应用的错误率。
  - vmalert 支持多种规则类型，包括用于 PromQL 指标告警的 `prometheus`、用于查询 VictoriaLogs 数据的 `logsql`，以及 `graphite`。

下面是一个 blackbox 监控的经典示例，网站挂了就告警：

```
groups:
 - name: Blackbox Alerts Stream
   interval: 1m
   type: prometheus
   rules:
     - alert: HTTP Blackbox Failing Stream
       expr: 'http_response_result_code{check_type="normal"} > 0'
       for: 2m
       annotations:
         summary: '{{ $labels.server }} is not healthy'
         description: '{{ $labels.server }} is not responding properly from {{ $labels.host }}'
 - name: Blackbox SLO
   interval: 5m
   type: prometheus
   rules:
     - record: http:avg:latency:5m
       expr: 'avg(http_response_response_time[5m]) by (server)'
```

想看更复杂的告警规则示例？我们把用来监控自家 VictoriaMetrics 部署的告警[发布在 GitHub 上](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker/rules)。这些规则也正是我们为客户提供的 monitoring of monitor 服务所用的。

- **告警定义详解：**

  - `alert`：告警显示的名称。
  - `expr`：vmalert 用来检查条件的 PromQL 表达式。
  - `for`：条件需要持续为真多久，告警才真正触发。
  - `labels`：可添加的自定义 label。对告警路由与区分非常有用。
  - `annotations`：更详细、对人类友好的信息，比如 summary 与 description。它们甚至支持 Go 模板，用于生成动态消息。
- **热重载（Hot Reloading）**：vmalert 可以配置为在规则文件变更时自动重载。这意味着你无需重启服务就能更新告警——相当丝滑！
- **查看告警状态**：

  - vmalert 有自己的 UI（通常通过 vmselect 或 vmsingle 访问），你可以在那里检视 rule group 及其状态。
  - 你也可以在 Grafana 中把 VictoriaMetrics 添加为 Prometheus 数据源来查看这些告警。

- **与 Alertmanager 协作**：真正发送通知还是交给 Alertmanager 最靠谱。vmalert 把 firing 的告警发给 Alertmanager，后者负责去重、把相关告警分组、静默噪音告警，并路由到正确的渠道（Slack、PagerDuty、邮件、webhook，随你）。你可以在 Alertmanager 的 UI 中管理静默，也可以在 Grafana 里（若已配置 Alertmanager 数据源）操作。

- **关于规则命名的注意事项**：规则名不需要在整个 vmalert 部署中唯一，但在同一个 group 里，你不能有两个完全相同的规则定义（同名、同表达式等），除非用不同的 annotation 或 label 区分。Mathias 就是在直播时踩到这个坑——复制来的规则没有按预期出现！

### vmalert 加强功能：回填 Recording Rule

在 VictoriaMetrics 世界里，vmalert 一个相当强大且有点独特的功能是回填（backfill）recording rule。

- **什么是回填？** 想象你有个 SLO（Service Level Objective）recording rule，呃，有点问题，导致某几天的数据不准。回填让你可以告诉 vmalert 针对那个历史时间段重新求值这些 recording rule。
- **怎么工作**：你可以用特殊参数（`-replay.timeStart`、`-replay.timeEnd`）运行 vmalert，让它对着历史数据重新算一遍。VictoriaMetrics 在高效摄入这种回填数据方面很擅长——不管时间戳多老，都不会有性能损失。

下面是 Mathias 调用 vmalert 做回填的示例：

```
#!/bin/bash
docker run  -v ./stream.yaml:/etc/vmalert/stream.yaml \ 
quay.io/victoriametrics/vmalert:v1.118.0 /vmalert-prod \
 -rule=/rules/stream.yml \
 -datasource.url=http://victoriametrics:8428 \
 -remoteWrite.url=http://victoriametrics:8428 \
 -replay.timeFrom=2025-05-00T00:00:00Z
```

- （基于 Mathias 当时构建并解释的命令结构）确保规则文件（这里是 stream.yaml）里包含修正后的 recording rule。
- **关于数据的重要说明**：正如 VictoriaMetrics 联合创始人之一 Roman 在 Tech Talk 中澄清的，回填 recording rule 会为你指定的时间段写入一条以该 recording rule 命名的新 time series。它不会去改已有的 time series。如果过去那段时间该规则缺失或算错了，这条新 series 会承载历史准确的计算结果。如果该规则该时段已经有部分数据，VictoriaMetrics 的去重机制可能会介入。

Mathias 通过修复 `http_average_latency` 的 recording rule 演示了这一点。最初它缺少一个 by 操作，导致它错误地把延迟求和，而不是按实例求平均。

原始的（有问题的）规则大概是这样：

```
 - name: Blackbox SLO
   interval: 5m
   type: prometheus
   rules:
     - record: http:avg:latency:5m
       expr: 'avg(http_response_response_time[5m])'
```

修正后的规则（加上 `by (instance, job)`，让 SLO 按网站分别计算，而不是把所有网站混在一起）：

```
 - name: Blackbox SLO
   interval: 5m
   type: prometheus
   rules:
     - record: http:avg:latency:5m
       expr: 'avg(http_response_response_time[5m]) by (server)'
```

用修正后的规则以 replay 模式运行 `vmalert`，他成功生成了缺失但准确的历史数据。

## 用 VictoriaMetrics Cloud 轻松告警

对于偏好托管方案的人，VictoriaMetrics Cloud 提供了一条非常顺滑的告警配置路径，你不需要自己管理 vmalert 与 Alertmanager 基础设施。Jose 给我们完整演示了这个「一键搞定」的做法：

1. **开始**：先在 Cloud 里创建一个 VictoriaMetrics 实例。演示用一个小的 single-node 实例就够了。
2. **发送数据**：指标可以来自各种地方。Jose [使用了一个跑在 Kubernetes 集群里的 OpenTelemetry collector](https://github.com/jgomezselles/vm-app-stack/blob/main/helm/example-hermes/values.yaml#L47)。VictoriaMetrics Cloud 的 UI 在这里帮了大忙，它提供配置片段（含 endpoint URL 与 access token），让你的 collector 快速开始发送数据。

Jose 还展示了他的 OpenTelemetry collector 如何同时把指标发到本地 VictoriaMetrics 实例和新建的 VictoriaMetrics Cloud 实例。

Jose 使用的 OpenTelemetry collector 配置片段（Helm 的 values.yaml）：

```
# otel-collector-config.yaml (simplified example)
exporters:
  otlphttp/to_vmcloud:
    endpoint: "YOUR_VICTORIAMETRICS_CLOUD_OTLP_HTTP_ENDPOINT"
    headers:
      Authorization: "Bearer YOUR_ACCESS_TOKEN"
# ... other collector configurations ...
service:
  pipelines:
    metrics:
      receivers: [otlp] # Or your specific receiver
      processors: [batch] # Or your processors
      exporters: [otlphttp/to_vmcloud] # Add other exporters if needed
```

*（基于 Jose 对配置 OTel collector 向 VM Cloud 发送数据的描述）*

3. **配置 Notifier**：在 Cloud UI 里配置 notifier（例如 Slack）。这通常需要填 webhook URL 和 channel 信息。很棒的是，UI 还会展示底层 Alertmanager 配置 YAML——对理解其内部运作非常有帮助！

**创建告警规则：**

- 直接在 Cloud 控制台内使用 **Explorer**（也就是 VMUI - VictoriaMetrics User Interface）浏览你的指标、构建告警所需的 PromQL 查询。**Cardinality Explorer** 在这里也是一件宝物，能帮你弄清楚自己到底有哪些指标可用。
- 在演示中，Jose 想要一个「某个 Kubernetes deployment（my-server-mock）不可用」的告警。他巧妙地用了查询：`absent(kube_deployment_status_replicas_available{deployment="my-server-mock"})`。这个查询只有在指定指标不存在时才返回值（因而才能触发告警）。
- 告警规则定义在 YAML 文件里（和自管理 vmalert 一样），然后通过 Cloud UI 上传。

```
groups:
  - name: server-mock-availability
    rules:
    - alert: ServerMockUnavailable
      expr: absent(k8s.deployment.available{k8s.deployment.name="server-mock"} == 1)
      for: 10s
      labels:
        severity: critical
      annotations:
        summary: "Deployment 'server-mock' is not available"
        description: "The deployment 'server-mock' has zero or no available replicas."
```

4. **监视你的告警**：一旦告警条件成立且 `for` 时长过去，告警就会 firing。你可以在 Cloud UI 的 Explorer 里查询特殊的 `ALERTS` 指标来看它的状态（pending、firing）。当然，你配置的 notifier（Jose 演示里是 Slack）也会收到消息。

这里最大的收获是**简单**：VictoriaMetrics Cloud 处理告警栈里那些棘手的部分，让你专注于定义真正对服务有意义的告警。而且团队一直在努力让 Cloud 平台上的告警 UI 与整体体验更好。

## 最佳实践与关键要点

- **把查询逻辑写对**：告警的聪明之处来自它的查询。确保你的表达式真正捕捉到你关心的故障条件。正如 Jose 发现的，有时候 `absent()` 正是你要的。
- **善用 `for` 子句**：合理使用 `for` 时长来减少噪音与告警疲劳。让瞬时抖动自己恢复，别急着让手机响起来。
- **Recording Rule 是你的朋友**：对于复杂或高频使用的查询（尤其是从日志派生的），用 recording rule。它既提升告警和仪表盘的性能，也减轻数据库的查询压力。
- **优先用数据源侧管理的告警（配合 Grafana）**：使用 Grafana 时，一般建议用数据源管理的规则（比如 vmalert），而不是 Grafana 管理的告警。这能保持架构更简单，通常也扩展性更好，因为 vmalert 是无状态的，并把告警状态作为指标存回 VictoriaMetrics。
- **选对通知渠道**：告警并非生而平等。对于需要立刻有人看的事情，用 PagerDuty、开源项目 [Ntfy](https://ntfy.sh/)（Mathias 用的就是它）或我们的合作伙伴 [iLert](https://www.ilert.com/integrations/victoriametrics) 这类关键渠道。不太紧急的提醒，Slack 或邮件就够了。
- **监控一切，包括网络柜**：正如 Mathias 用他的家庭网络仪表盘演示的（通过 Telegraf 把 SNMP 数据送进 VictoriaMetrics），你可以、也应该把监控扩展到基础设施的所有关键部分。

无论你是在自己掌舵 VictoriaMetrics 这艘船，还是享受 VictoriaMetrics Cloud 的便利，熟练掌握 vmalert 都是通往主动、有效监控的入场券。定义精确 recording rule 与 alerting rule 的能力，帮你领先于故障，让服务保持可靠。

我们强烈建议你去看看 [vmalert 官方文档](https://docs.victoriametrics.com/victoriametrics/vmalert/)获取更多细节。

如果你对 VictoriaMetrics Cloud 好奇，何不[试试我们的免费试用](https://console.victoriametrics.cloud/signup)，看看托管告警能有多容易？

你的反馈对我们而言是金子。加入我们的社区，分享你在构建的东西，告诉我们如何让 VictoriaMetrics 更棒！

**监控愉快！**

Sources

- <https://github.com/blesswinsamuel/infra-base>

下图总结本期分享的知识结构：

```
  ┌──────────────────────────── vmalert ────────────────────────────┐
  │                                                                  │
  │  ┌──────────────────┐        ┌──────────────────┐               │
  │  │ recording rule   │        │ alerting rule    │               │
  │  │ 周期性求值 →      │        │ 求值 → OK/Pending│               │
  │  │ 结果写回 TSDB     │        │        /Firing   │               │
  │  └──────────────────┘        └────────┬─────────┘               │
  │                                       │ firing                  │
  │  datasource 可以是：                  ▼                         │
  │  · VictoriaMetrics/Prometheus  ┌──────────────┐                  │
  │  · remote read URL             │ Alertmanager │                  │
  │  · VictoriaLogs（logsql）      │ 去重/分组/    │                  │
  │                                │ 静默/路由     │                  │
  │  ┌──────────────────┐          └──────┬───────┘                  │
  │  │ replay 模式        │                ▼                         │
  │  │ -replay.timeFrom  │        ┌──────────────────┐               │
  │  │ 回填历史 recording │        │ Slack/PagerDuty/ │               │
  │  └──────────────────┘        │ Ntfy/邮件/Webhook│               │
  │                               └──────────────────┘               │
  └──────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：文中 `-replay.timeFrom` / `-replay.timeEnd` 的回填（backfill）是 vmalert 的一个特色能力：它以「历史时间点」为虚拟的 `now` 逐批求值 recording rule，把结果以原始时间戳通过 remote write 写入。因为 VictoriaMetrics 支持任意乱序时间戳的摄入与去重，所以历史数据能被无痛合入。注意它只写入新 series，不会「修改」旧数据——旧数据的修正依赖去重（相同时间戳、更晚写入者胜出）。

- [VictoriaMetrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [Video](https://victoriametrics.com/blog/tags/video/)
- [Events](https://victoriametrics.com/blog/tags/events/)
- [Tech Talk](https://victoriametrics.com/blog/tags/tech-talk/)

---

## 总结

**关键结论**

- 规则被整齐地组织进 group。每个 group 可以有自己的求值间隔和其他特定设置。比如你可以每分钟检查一次网站可用性，但用 5 分钟窗口求值应用的错误率
- 1. 开始：先在 Cloud 里创建一个 VictoriaMetrics 实例
- 2. 发送数据：指标可以来自各种地方

**行文脉络**

- 为什么要费心做告警？
- vmalert 入门：Recording Rule 与 Alerting Rule
- 配置 vmalert（自管理方式）
- 用 VictoriaMetrics Cloud 轻松告警
- 最佳实践与关键要点

*（本段由正文结构与核心要点自动整理。）*
