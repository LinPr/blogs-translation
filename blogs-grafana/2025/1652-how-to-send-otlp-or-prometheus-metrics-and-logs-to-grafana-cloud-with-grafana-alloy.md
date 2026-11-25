# 如何用 Grafana Alloy 把 OTLP 或 Prometheus 的 metrics 与 logs 发送到 Grafana Cloud

> 原文标题：How to send OTLP or Prometheus metrics and logs to Grafana Cloud with Grafana Alloy
> 原文链接：https://grafana.com/blog/how-to-send-otlp-or-prometheus-metrics-and-logs-to-grafana-cloud-with-grafana-alloy/
> 发布日期：2025-01-04

---


## 核心要点

- 这是必不可少的能力——根据我们的第二届年度可观测性调查，85% 的 OpenTelemetry 用户在生产中也使用 Prometheus
- 自 Alloy 在 GrafanaCON 2024 上发布以来，我们看到了大量关注，业界观察者也在留意它
- 你也可以看我们在 GrafanaCON 2024 和 ObservabilityCON 2024 上介绍这个 collector 的演讲
- otelcol.auth.basic：提供这些凭证
- 如果这一切听起来很棒，但你不知道从哪开始，请继续阅读——下面是 Grafana Labs 专家提供的实用技巧和演示，讲如何用 Alloy 收发遥测

## 导读

去年我们推出了 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)，目标是打造尽可能好的开源「大帐篷」遥测 collector。作为 Grafana Agent Flow 工作的延续，我们把 Alloy 设计成能简化规模化可观测性、并能轻松与 OpenTelemetry 和 Prometheus 生态集成。（全文分 4 个小节展开。）

---

自 Alloy [在 GrafanaCON 2024 上发布](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)以来，我们看到了大量关注，业界观察者[也在留意它](https://observability-360.com/article/ViewArticle?id=o11ys-observability-awards-2024)。这是因为 Alloy 是一个 OTLP 兼容的 collector，内置 Prometheus 优化和企业级功能，可采集 metrics、logs、traces 和 profiles——非常适合所有云原生的基础设施与应用可观测性需求。

Alloy 还能在把数据发送到 OTel 兼容的数据库或 collector（包括 Grafana Cloud）之前对数据进行处理和转换。你甚至可以用 Alloy 编写告警规则。

如果这一切听起来很棒，但你不知道从哪开始，请继续阅读——下面是 Grafana Labs 专家提供的实用技巧和演示，讲如何用 Alloy 收发遥测。

## 如何接收 OTLP metrics 并发送到 Grafana Cloud

既然 Alloy 是 OpenTelemetry Collector 的一个发行版，那么从 OTLP（OpenTelemetry protocol）metrics 开始就顺理成章了。具体来说，我们看看如何用 Alloy 接收来自 OTel 插桩应用的 metrics，再把数据发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。

为此，你会用到四个 OpenTelemetry 组件：

- `otelcol.receiver.otlp`：通过 HTTP 接收 OTLP 格式的 metrics 并转发
- `otelcol.processor.attributes`：转换与 metric 关联的属性
- `otelcol.exporter.otlphttp`：用凭证把 metrics 发送到 Grafana Cloud
- `otelcol.auth.basic`：提供这些凭证

我们还会启用 Alloy 的[实时调试（live debugging）](https://grafana.com/docs/alloy/latest/troubleshoot/debug/?pg=blog&plcmt=body-txt)功能，它有助于构建我们想要的 attributes processor 转换，并在开始把 metrics 发送到 Grafana Cloud 之前，确保我们对这些属性满意。

配置好之后，用 `run` 命令启动，你就能在 Alloy UI 里看到这四个相连的组件。点击 `otelcol.processor.attributes` 组件，可以进入实时调试，查看哪些 metrics 正流经该组件，并判断是否需要修改。

接着你可以去自己的 Grafana Cloud 实例，查找你让 Alloy 采集的那个 OTLP metric。对它跑一条查询，几秒内就应该出现在图上。

要了解这种 OTLP metrics pipeline 的更多搭建细节，请看 Alloy 团队软件工程师 William Dumont 的完整 Ask the Experts 演示。

下图示意这条 pipeline 的组件连接：

```
   应用（OTel 插桩）
        │ OTLP/HTTP  push
        ▼
 ┌──────────────────────┐
 │ otelcol.receiver.otlp│
 └──────────┬───────────┘
            ▼
 ┌──────────────────────────┐   ┌────────────────────────┐
 │ otelcol.processor.       │   │ otelcol.auth.basic     │
 │ attributes               │◀──│ 提供 Basic 凭证        │
 │ （改属性/加删标签）      │   └────────────────────────┘
 └──────────┬───────────────┘
            ▼
 ┌──────────────────────────┐
 │ otelcol.exporter.        │
 │ otlphttp                 │
 └──────────┬───────────────┘
            │ OTLP/HTTP
            ▼
    Grafana Cloud（Mimir / OTLP 端点）
```

> **注：** 正如前面提到的，如果你有 Grafana Agent Flow 的经验，用 Alloy 会非常顺手，因为它使用相同的组件、代码和概念。不过 Grafana Agent 和 Grafana Agent Operator 已被弃用。它们目前处于长期支持（LTS）阶段，预计将在 2025 年 11 月 1 日到达生命周期终点（EOL）。关于如何迁移到 Alloy 的更多信息，请看我们的 [Agent 迁移到 Alloy 的 FAQ 博文](https://grafana.com/blog/2024/04/09/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/?pg=how-to-send-otlp-or-prometheus-metrics-and-logs-to-grafana-cloud-with-grafana-alloy&plcmt=in-text)。

## 如何用 Alloy 把 Prometheus metrics 发送到 Grafana Cloud

前面已经说过，Alloy 虽然是 OpenTelemetry Collector 的一个发行版，但同样被设计成与 Prometheus 无缝协作。这是必不可少的能力——根据我们的第二届年度[可观测性调查](https://grafana.com/observability-survey/2024/?pg=blog&plcmt=body-txt#oss-is-the-de-facto-approach-to-observability)，85% 的 OpenTelemetry 用户在生产中也使用 Prometheus。

为了演示如何用 Alloy 把 Prometheus metrics 发送到 Grafana Cloud，假设你有一个在 Docker 容器里暴露 metrics 的应用。为此我们需要三个组件：

- `prometheus.scrape`：每三秒从目标采集一次 metrics
- `prometheus.relabel`：用于编辑附加在 metrics 上的标签
- `prometheus.remote_write`：用 basic authentication 传递凭证，把 metrics 发送到 Grafana Cloud

这次我们同样会用实时调试——用它是为了帮助构建 `prometheus.relabel` 的规则。在运行配置之前，我们用一个小技巧把 pipeline 断开，这样就能在数据写入数据库之前先塑形标签。具体做法是：执行 `run` 命令，跳过 config 文件路径，并把稳定性级别设为 `experimental`。然后在实时调试中检查 `prometheus.remote_write` 组件，添加想要的规则来过滤掉不需要的数据。

和上一个例子一样，pipeline 配好后，去 Grafana Cloud，你应该能找到自己的 metric 并快速跑一条查询。更多细节请看下面 William 的第二个 Ask the Expert 视频。

## 如何把 Grafana Alloy 自身的日志发送到 Grafana Cloud

讲完把 OpenTelemetry 和 Prometheus metrics 发送到 Grafana Cloud，我们来看看下一个最流行的遥测类型：logs。这个例子里，我们把数据发送到 Grafana Cloud Logs，它由 Grafana Loki 驱动。

为此我们需要三个组件：

- `logging`：例子里我们用 `debug` 级别以获取尽可能多的信息，格式用 `logfmt`（你也可以用 JSON）。这里另一个重要参数是 `write_to`，它告诉日志框架把日志发送到哪里
- `loki.process`：它本身就是一个 pipeline。你可以加任意多个 stage，不过这里我们只加 service name，值用 `alloy`，这样在前端就能识别出来
- `loki.write`：真正把数据从 Alloy 发送到 Grafana Cloud 或任何 Loki 兼容端点

配置到符合你的需求后，回到 Alloy UI 就能看到所有组件在运行。然后去 Grafana Cloud，查找 Alloy 的标签过滤条件。对该标签过滤条件跑一条查询，你应该能看到日志流过来，并按需处理数据。

想了解更多，请看下面 Alloy 团队资深软件开发工程师 Matthew Durham 的 Ask the Expert 视频。

## 更多了解 Alloy——线上或线下

如果你想要更多帮助上手 Grafana Alloy 的资料，请查看我们的[文档](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)，以及[我们一些与 Alloy 相关的博客](https://grafana.com/tags/grafana-alloy/?pg=how-to-send-otlp-or-prometheus-metrics-and-logs-to-grafana-cloud-with-grafana-alloy&plcmt=in-text)，里面讲了具体的 Alloy 用例。

你也可以看我们在 [GrafanaCON 2024](https://grafana.com/events/grafanacon/2024/introducing-otel-collector-distribution-grafana-alloy/?pg=blog&plcmt=body-txt) 和 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=blog&plcmt=body-txt) 上介绍这个 collector 的演讲。如果你打算参加今年五月在西雅图举办的 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt)，或下半年的 ObservabilityCON 2025，请记住我们会安排人手充足的 Ask the Expert 展台，帮你解答最棘手的问题。

> 💡 **译注**：文中「把 pipeline 断开」这个小技巧值得单独说明，它是 Alloy 调试体验里最实用的一个设计。做法是把输出组件（这里是 `prometheus.remote_write`）暂时指向一个不存在的端点，或干脆注释掉，然后开启实时调试——这样数据到达该组件后就被拦住，你能看到真实的、未经过滤的样本长什么样，据此写出精准的 `prometheus.relabel` 规则。如果不这么做，就必须先把可能错误的数据写进数据库，等发现不对再回头改，既污染了存储又多花一笔钱。另外注意稳定性级别 `experimental`：Alloy 用这个标记区分 API 稳定性，`prometheus.relabel` 在示例中的行为属于实验性通道，生产配置里要留意随版本升级可能需要调整。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 这是必不可少的能力——根据我们的第二届年度可观测性调查，85% 的 OpenTelemetry 用户在生产中也使用 Prometheus
- 自 Alloy 在 GrafanaCON 2024 上发布以来，我们看到了大量关注，业界观察者也在留意它
- 你也可以看我们在 GrafanaCON 2024 和 ObservabilityCON 2024 上介绍这个 collector 的演讲

**行文脉络**

- 如何接收 OTLP metrics 并发送到 Grafana Cloud
- 如何用 Alloy 把 Prometheus metrics 发送到 Grafana Cloud
- 如何把 Grafana Alloy 自身的日志发送到 Grafana Cloud
- 更多了解 Alloy——线上或线下

*（本段由正文结构与核心要点自动整理。）*
