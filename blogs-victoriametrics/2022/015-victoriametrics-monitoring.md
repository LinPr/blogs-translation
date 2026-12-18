# VictoriaMetrics 的监控

> 原文标题：VictoriaMetrics Monitoring
> 原文链接：https://victoriametrics.com/blog/victoriametrics-monitoring/
> 发布日期：2022-09-22

---


## 核心要点

- 例如 vmagent 默认在 http://vmagent-host:8429/metrics 页面暴露其指标
- 每个仪表盘都经过精心设计，不仅反映组件的当前状态，还向用户讲解内部细节、提供洞察与建议
- 它的设计目标是采集与处理来自许多系统的遥测数据、提供回溯视图，并为容量规划预测指标
- 在 VictoriaMetrics，我们始终努力向用户提供所有必要信息
- 希望本文的建议能为你维护一个健康、高性能的 VictoriaMetrics 部署提供足够的信息与工具

## 导读

VictoriaMetrics 是一个监控方案。它的设计目标是采集与处理来自许多系统的遥测数据、提供回溯视图，并为容量规划预测指标。但谁来监控 VictoriaMetrics 本身呢？（全文分 5 个小节展开。）

---

有一种软件开发方法叫 Observability Driven Development（ODD，可观测性驱动开发）。简而言之，它意味着开发者应始终牢记：软件需要对其使用者保持透明。你的软件会做备份吗？那就让用户知道它多久备份一次、遇到了多少错误、做一次备份需要多久，等等。如果这些问题在设计阶段没有被回答，之后再来处理可能会非常复杂。

在 VictoriaMetrics，我们始终努力向用户提供所有必要信息。首先是因为我们自己也是自家产品的用户，内部运行着数十个它的部署。因此用指标与日志来回答问题，对我们至关重要。

## 指标

VictoriaMetrics 生态的每个组件都会在 `/metrics` 页面上、以 Prometheus 兼容格式暴露指标，该页面监听由 `-httpListenAddr` 命令行 flag 设置的 TCP 端口。例如 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 默认在 `http://vmagent-host:8429/metrics` 页面暴露其指标。这些指标可以由 vmagent 自身、[单机版 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)、[Prometheus](https://prometheus.io/) 或任何其他兼容方案采集。

> 💡 **译注**：这里的关键是「用一个独立的监控实例去监控监控系统本身」。如果 VictoriaMetrics 集群既承载业务指标、又承载自己的自监控指标，那么它一旦出问题，你就失去了观察它的手段——故障与观测盲区同时发生。因此实践上应该另外部署一套（哪怕是单机版）VictoriaMetrics 或 Prometheus 专门 scrape 主集群的 `/metrics`，本文后面「排查技巧」中的第一条讲的就是这一点。

我强烈建议为你使用的每个 VictoriaMetrics 组件配置[指标采集](https://docs.victoriametrics.com/victoriametrics/#how-to-scrape-prometheus-exporters-such-as-node-exporter)。把这些数据留着，对更深入地理解你运行的软件可能极有启发，在问题不如预期时也有助于定位根因。

当然，这些指标不只是为了指标本身，而是为了仪表盘与告警。

下图示意监控自身的闭环结构：

```
   ┌──────────────────────────────────────────────────────────────────┐
   │                    被监控的 VictoriaMetrics 组件                 │
   │   ┌────────┐  ┌───────────┐  ┌──────────┐  ┌────────────┐        │
   │   │vmagent │  │vmstorage  │  │vmselect  │  │ vminsert   │  ...   │
   │   └───┬────┘  └─────┬─────┘  └────┬─────┘  └─────┬──────┘        │
   └───────┼─────────────┼─────────────┼──────────────┼───────────────┘
           │ /metrics    │             │              │
           └─────────────┴──────┬──────┴──────────────┘
                                │ scrape
                    ┌───────────▼────────────┐
                    │ 独立的监控实例         │  ← 与主实例分离，避免
                    │ (VictoriaMetrics /     │     「监控与被监控同时挂掉」
                    │  Prometheus)           │
                    └───────────┬────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
        ┌──────────┐     ┌────────────┐    ┌──────────┐
        │ Grafana  │     │  vmalert   │───▶│Alertmanager│
        │ 仪表盘   │     │ 告警规则   │    │ 通知分发  │
        └──────────┘     └────────────┘    └──────────┘
```

## Grafana 仪表盘

VictoriaMetrics 附带一套 [Grafana 仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)。每个仪表盘都经过精心设计，不仅反映组件的当前状态，还向用户讲解内部细节、提供洞察与建议。

例如，我们来看看最受欢迎的仪表盘——[VictoriaMetrics cluster](https://grafana.com/grafana/dashboards/11176-victoriametrics-cluster/)。该仪表盘由多行组成。第一行 `Stats` 用于给出集群部署、分配资源、组件运行时间的简要信息：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/stats.webp)Stats 行包含集群部署与资源的相关信息

`Stats` 行包含许多有用信息，但默认是折叠的。用户打开仪表盘时，想知道的是集群是否健康、是否在继续履行它的职责。这些信息显示在 `Overview` 行：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/overview.webp)Overview 行包含最重要的指标信息：写查询与读查询

在 `Overview` 面板中，用户可以为以下问题找到答案：

- 当前摄入速率是多少？
- 集群服务了多少查询？
- 读延迟是多少？
- 有没有错误？
- [Active time series](https://docs.victoriametrics.com/FAQ.html#what-is-an-active-time-series) 有变化吗？
- 等等。

如果 `Overview` 面板显示一切正常、没有异常，那就无需看其他行。但如果有什么不对劲，试试看 `Troubleshooting` 行：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/troubleshooting.webp)Troubleshooting 行包含有助于识别集群问题的指标

如果你不熟悉面板上显示的指标，试着把光标悬停在面板左上角的 `i` 图标上获取提示：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/panel-info.webp)面板上为用户提供的附加信息

仪表盘上的大多数面板都包含这样的提示，其中有解释、附加信息与外部链接。但有些指标本身已足够说明含义，例如 CPU 与内存使用：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/resources.webp)Resource Usage 行包含展示各集群组件资源占用的指标

`Resource usage` 行能帮助识别 VictoriaMetrics 组件的资源瓶颈，无论是 CPU、内存、磁盘速度，还是甚至[文件描述符耗尽](https://medium.com/@muhammadtriwibowo/set-permanently-ulimit-n-open-files-in-ubuntu-4d61064429a)。

该仪表盘还包含按集群组件类型分组的行：`vmstorage`、`vmselect` 与 `vminsert`。这些行中的面板用于回答以下问题：

- 组件是否有足够的资源来承载负载？
- 按当前摄入速率，磁盘空间还够用多久？
- vminsert 与 vmstorage 之间的连接状态如何？
- vmstorage 能跟上摄入速度吗？
- vmselect 服务的读查询有多密集？

仪表盘上的信息远比上面描述的更多。了解并理解它，能带来更好的 VictoriaMetrics 使用体验。但我不建议在它上面花太多时间——如果有你需要留意的事，让告警系统来通知你。

## 告警

VictoriaMetrics 组件的告警规则见[这里](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker#alerts)。要开始使用它们，你需要安装并配置 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/#quickstart)、[Prometheus](https://prometheus.io/docs/alerting/latest/overview/) 或任何其他与 [Alert Generator 规范](https://github.com/prometheus/compliance/blob/main/alert_generator/specification.md#alert-generator-compliance-specification-10)兼容的工具。

加载的规则列表会被周期性求值，检查你为 VictoriaMetrics 组件采集的指标是否一切正常：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/vmalert-groups.webp)通过 vmalert 的 UI 展示的告警规则

出问题时，`vmalert` 中对应的告警规则会变为 `firing`。每个 `firing` 告警都包含附加信息：发生了什么、受影响的组件、以及缓解建议：

[](https://victoriametrics.com/blog/victoriametrics-monitoring/vmalert-firing.webp)通过 vmalert 的 UI 展示处于 firing 状态的告警规则

随后，firing 的告警会被发送到 [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/)——这是来自 Prometheus 生态的工具，负责把通知发送到各种接收端，例如 email、slack、telegram、pagerduty、opsgenie 等。

[告警规则](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker)也与 Grafana 仪表盘做了集成。每条规则都在 `annotations` 字段中包含指向特定仪表盘面板的链接：

```
- alert: DiskRunsOutOfSpaceIn3Days
  annotations:
    dashboard: "http://localhost:3000/d/oS7Bi_0Wz?viewPanel=113&var-instance={{ $labels.instance }}"
```

*请注意，`http://localhost:3000` 需要调整为指向你的 Grafana 部署。*

这样，当用户收到由 `vmalert` 产生的告警通知时，只需点击仪表盘链接，就能获得关于发生了什么的更多细节。

## 日志

VictoriaMetrics 生态的每个组件都以一致的格式产生日志。日志行包含组件运行期间所发生事件的详细冗长信息。我们始终努力让日志消息清晰且具描述性。例如，下面这段 `vminsert` 日志展示了某个 `vmstorage` pod 停止时发生了什么：

```
2022-09-20T11:20:28.852Z    warn    cannot send 29712 bytes with 237 rows to -storageNode="vmstorage-2:8400": cannot read `ack` from vmstorage: EOF; closing the connection to storageNode and re-routing this data to healthy storage nodes
2022-09-20T11:20:29.111Z    warn    cannot dial storageNode "vmstorage-2:8400": dial tcp4: lookup vmstorage-2 on 127.0.0.11:53: no such host
```

在上面的日志中，你可以找到这些信息：哪个 vmstorage 对 vminsert 变得不可达、错误消息是什么、vminsert 针对这一情况做了什么。

## 排查技巧

始终[监控](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#monitoring)你的监控系统。经验法则是：用一个独立的 VictoriaMetrics 或任何其他监控方案部署，来 scrape VictoriaMetrics 组件的指标。这能让监控保持独立，有助于识别主监控部署自身的问题。

安装并调整[告警规则](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker#alerts)，这样一旦有事发生或将要发生，你总能立刻收到通知。

下载 [Grafana 仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)，这样你总能检查 VictoriaMetrics 部署的状态、探索其规律、回看历史并关联事件。

确认你能快速访问 VictoriaMetrics 日志。大多数情况下，仔细阅读错误消息就能获得足够的信息来理解问题并采取行动。

在 VictoriaMetrics 中调试问题的预期流程如下：

1. 收到告警通知，仔细阅读其消息；
2. 点击仪表盘链接，确认影响面并与其他事件关联；
3. 利用告警消息与仪表盘中的信息，确定是哪个组件、实例或 pod 出了问题；
4. 到该实例/pod 上阅读错误消息，获得关于发生了什么的更多上下文；
5. 按告警消息、仪表盘面板与日志消息中的建议采取行动。

作为 runbook，可使用官方文档中的 [Troubleshooting](https://docs.victoriametrics.com/troubleshooting/) 一节。

希望本文的建议能为你维护一个健康、高性能的 VictoriaMetrics 部署提供足够的信息与工具。如有疑问，请[寻求帮助](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#community-and-contributions)，我们很乐意提供帮助。对于企业版用户，我们提供 [Monitoring of Monitoring](https://victoriametrics.com/products/mom/) 服务——由 VictoriaMetrics 团队照看你的部署、通知潜在问题，并帮助构建高性能、高可靠的部署。

---

## 总结

**关键结论**

- 例如 vmagent 默认在 http://vmagent-host:8429/metrics 页面暴露其指标
- 每个仪表盘都经过精心设计，不仅反映组件的当前状态，还向用户讲解内部细节、提供洞察与建议
- 它的设计目标是采集与处理来自许多系统的遥测数据、提供回溯视图，并为容量规划预测指标

**行文脉络**

- 指标
- Grafana 仪表盘
- 告警
- 日志
- 排查技巧

*（本段由正文结构与核心要点自动整理。）*
